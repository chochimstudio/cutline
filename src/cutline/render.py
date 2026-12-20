"""FFmpeg preview rendering from a cut plan."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

from .plan import CutPlan
from .probe import CutlineError, require_tool


def build_filter_script(plan: CutPlan, has_audio: bool = True) -> str:
    ranges = plan.keep_ranges_sec()
    if not ranges:
        raise CutlineError("남는 구간이 없습니다. plan.json에서 컷을 일부 해제하세요.")
    parts: list[str] = []
    labels: list[str] = []
    for i, (start, end) in enumerate(ranges):
        parts.append(
            f"[0:v]trim=start={start:.4f}:end={end:.4f},setpts=PTS-STARTPTS[v{i}]"
        )
        if has_audio:
            parts.append(
                f"[0:a]atrim=start={start:.4f}:end={end:.4f},asetpts=PTS-STARTPTS[a{i}]"
            )
            labels.append(f"[v{i}][a{i}]")
        else:
            labels.append(f"[v{i}]")
    if len(ranges) == 1:
        parts.append(f"[v0]null[outv]")
        if has_audio:
            parts.append("[a0]anull[outa]")
    else:
        concat = "".join(labels)
        if has_audio:
            parts.append(f"{concat}concat=n={len(ranges)}:v=1:a=1[outv][outa]")
        else:
            parts.append(f"{concat}concat=n={len(ranges)}:v=1:a=0[outv]")
    return ";\n".join(parts)


def render_preview(plan: CutPlan, source: Path, out: Path) -> Path:
    if not source.exists():
        raise CutlineError(f"원본 영상을 찾을 수 없습니다: {source}")
    ffmpeg = require_tool("ffmpeg")
    has_audio = bool(plan.source.get("has_audio", True))
    script = build_filter_script(plan, has_audio=has_audio)
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="cutline-") as tmp:
        script_path = Path(tmp) / "filter.txt"
        script_path.write_text(script, encoding="utf-8")
        cmd = [
            ffmpeg, "-y", "-hide_banner", "-nostats", "-i", str(source),
            "-filter_complex_script", str(script_path),
            "-map", "[outv]",
        ]
        if has_audio:
            cmd += ["-map", "[outa]", "-c:a", "aac", "-b:a", "192k"]
        cmd += [
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        raise CutlineError(
            f"미리보기 렌더링에 실패했습니다.\n{result.stderr.strip()[-800:]}"
        )
    return out
