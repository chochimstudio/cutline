"""auto-editor adapter for Premiere/Resolve timeline export.

Cutline passes its reviewed cut ranges to auto-editor, which already knows
how to write Premiere FCP7 XML and DaVinci Resolve FCPXML. Verified against
auto-editor 31.x: ``--edit none --cut-out 1sec,2sec --export premiere``.
Frame accuracy inside Premiere/Resolve still needs manual verification.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from ..plan import CutPlan
from ..probe import CutlineError

EXPORTS = {
    "premiere": ("premiere", "timeline-premiere.xml"),
    "resolve": ("resolve", "timeline-resolve.fcpxml"),
}


def build_command(
    plan: CutPlan, source: Path, kind: str, out_path: Path,
    binary: str = "auto-editor",
) -> list[str]:
    if kind not in EXPORTS:
        raise CutlineError(f"지원하지 않는 내보내기 종류입니다: {kind}")
    export_name, _ = EXPORTS[kind]
    cmd = [binary, str(source), "--edit", "none"]
    for start, end in plan.removed_ranges_sec():
        cmd += ["--cut-out", f"{start:.4f}sec,{end:.4f}sec"]
    cmd += ["--export", export_name, "-o", str(out_path), "--no-open"]
    return cmd


def export_timeline(plan: CutPlan, source: Path, kind: str, out_dir: Path) -> Path:
    binary = shutil.which("auto-editor")
    if not binary:
        raise CutlineError(
            "auto-editor를 찾을 수 없어 타임라인 내보내기를 건너뜁니다.\n"
            "  pip install auto-editor\n"
            "자막(SRT/ASS) 내보내기는 auto-editor 없이도 동작합니다."
        )
    if not source.exists():
        raise CutlineError(f"원본 영상을 찾을 수 없습니다: {source}")
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / EXPORTS[kind][1]
    cmd = build_command(plan, source, kind, out_path, binary=binary)
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0 or not out_path.exists():
        raise CutlineError(
            f"{kind} 타임라인 내보내기에 실패했습니다.\n"
            f"{(result.stderr or result.stdout).strip()[-800:]}"
        )
    return out_path
