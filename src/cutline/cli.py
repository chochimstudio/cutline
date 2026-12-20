"""Command-line interface for Cutline."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .captions import build_cues, write_ass, write_srt
from .detect import build_plan, detect_silences
from .exporters.auto_editor import export_timeline
from .plan import CutPlan
from .presets import PRESETS
from .probe import CutlineError, probe_media, sha256_file
from .render import render_preview
from .report import write_report
from .transcribe import transcribe


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="cutline",
        description="한국어 말하기 영상의 검수 가능한 러프컷을 만듭니다. "
        "Reviewable rough cuts for Korean talking-head videos.",
    )
    parser.add_argument("--version", action="version", version=f"cutline {__version__}")
    subparsers = parser.add_subparsers(dest="command", required=True)

    analyze = subparsers.add_parser(
        "analyze", help="영상을 분석해 plan.json과 검수 리포트를 만듭니다"
    )
    analyze.add_argument("input", type=Path, help="입력 영상 (MP4/MOV/MKV)")
    analyze.add_argument("--preset", choices=sorted(PRESETS), default="lecture")
    analyze.add_argument("--model", default="small",
                         help="faster-whisper 모델 (tiny/base/small/large-v3-turbo)")
    analyze.add_argument("--no-transcribe", action="store_true",
                         help="전사 없이 무음 탐지만 합니다")
    analyze.add_argument("--silence-threshold", type=float, default=-35.0,
                         help="무음 판정 기준 dB (기본 -35)")
    analyze.add_argument("--out", type=Path, default=Path("out"))

    render = subparsers.add_parser("render", help="plan.json으로 미리보기 MP4를 렌더링합니다")
    render.add_argument("plan", type=Path)
    render.add_argument("--source", type=Path, default=None,
                        help="원본 영상 경로 (기본: plan.json에 기록된 경로)")
    render.add_argument("--out", type=Path, default=None,
                        help="출력 MP4 (기본: plan.json 옆 preview.mp4)")

    export = subparsers.add_parser(
        "export", help="자막(SRT/ASS)과 편집 타임라인을 내보냅니다"
    )
    export.add_argument("plan", type=Path)
    export.add_argument("--export", choices=["all", "premiere", "resolve", "captions"],
                        default="all")
    export.add_argument("--source", type=Path, default=None)
    export.add_argument("--out", type=Path, default=None,
                        help="출력 폴더 (기본: plan.json이 있는 폴더)")

    roughcut = subparsers.add_parser(
        "roughcut", help="분석부터 렌더링·내보내기까지 한 번에 실행합니다"
    )
    roughcut.add_argument("input", type=Path)
    roughcut.add_argument("--preset", choices=sorted(PRESETS), default="lecture")
    roughcut.add_argument("--model", default="small")
    roughcut.add_argument("--no-transcribe", action="store_true")
    roughcut.add_argument("--silence-threshold", type=float, default=-35.0)
    roughcut.add_argument("--export", choices=["all", "premiere", "resolve", "captions"],
                          default="all")
    roughcut.add_argument("--out", type=Path, default=Path("out"))
    return parser


def _analyze(args: argparse.Namespace) -> CutPlan:
    media = probe_media(args.input)
    print(f"입력: {args.input} ({media.duration_sec:.1f}초, "
          f"{media.width}x{media.height}, {float(media.fps):.3f}fps)")
    silences = []
    if media.has_audio:
        print("무음 구간 탐지 중...")
        silences = detect_silences(
            args.input, media.duration_sec,
            threshold_db=args.silence_threshold,
        )
    words = []
    warnings: list[str] = []
    if args.no_transcribe:
        warnings.append("전사를 건너뛰었습니다 (--no-transcribe). 자막과 추임새 후보가 없습니다.")
    elif media.has_audio:
        print(f"한국어 전사 중 (모델: {args.model}, 첫 실행 시 모델을 내려받습니다)...")
        words = transcribe(args.input, model_name=args.model)
        print(f"단어 {len(words)}개 전사 완료")
    plan = build_plan(
        media, PRESETS[args.preset], silences, words,
        source_dict=media.to_dict(sha256=sha256_file(args.input)),
        extra_warnings=warnings,
    )
    args.out.mkdir(parents=True, exist_ok=True)
    plan_path = args.out / "plan.json"
    plan.save(plan_path)
    report_path = write_report(plan, args.out / "report.html")
    summary = plan.to_dict()["summary"]
    print(f"컷 후보 {summary['remove_candidates']}개 "
          f"(적용 {summary['enabled_removals']}개), "
          f"{summary['source_duration_sec']:.1f}초 → {summary['output_duration_sec']:.1f}초 "
          f"({summary['removed_sec']:.1f}초 절약)")
    for warning in plan.warnings:
        print(f"⚠️  {warning}")
    print(f"plan.json: {plan_path}")
    print(f"검수 리포트: {report_path}")
    return plan


def _source_for(plan: CutPlan, override: Path | None) -> Path:
    if override:
        return override
    recorded = plan.source.get("path")
    if not recorded:
        raise CutlineError(
            "plan.json에 원본 경로가 없습니다. --source 옵션으로 원본 영상을 지정하세요."
        )
    return Path(recorded)


def _export(plan: CutPlan, kind: str, source: Path, out_dir: Path) -> list[Path]:
    written: list[Path] = []
    if kind in ("all", "captions"):
        cues = build_cues(plan.words, plan)
        if cues:
            written.append(write_srt(cues, out_dir / "captions.srt"))
            written.append(write_ass(
                cues, out_dir / "captions.ass",
                width=int(plan.source.get("width") or 1920),
                height=int(plan.source.get("height") or 1080),
            ))
        else:
            print("⚠️  전사 단어가 없어 자막을 만들지 않았습니다. "
                  "analyze를 전사와 함께 실행하세요.")
    for timeline_kind in ("premiere", "resolve"):
        if kind in ("all", timeline_kind):
            try:
                written.append(export_timeline(plan, source, timeline_kind, out_dir))
            except CutlineError as exc:
                if kind == "all":
                    print(f"⚠️  {exc}")
                else:
                    raise
    return written


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "analyze":
            _analyze(args)
        elif args.command == "render":
            plan = CutPlan.load(args.plan)
            out = args.out or (args.plan.parent / "preview.mp4")
            print("미리보기 렌더링 중...")
            render_preview(plan, _source_for(plan, args.source), out)
            print(f"미리보기: {out} ({plan.output_duration_sec():.1f}초)")
        elif args.command == "export":
            plan = CutPlan.load(args.plan)
            out_dir = args.out or args.plan.parent
            for path in _export(plan, args.export, _source_for(plan, args.source), out_dir):
                print(f"내보냄: {path}")
        elif args.command == "roughcut":
            plan = _analyze(args)
            preview = render_preview(plan, args.input, args.out / "preview.mp4")
            print(f"미리보기: {preview}")
            for path in _export(plan, args.export, args.input, args.out):
                print(f"내보냄: {path}")
    except CutlineError as exc:
        print(f"오류: {exc}", file=sys.stderr)
        return 1
    except FileNotFoundError as exc:
        print(f"오류: 파일을 찾을 수 없습니다: {exc.filename}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
