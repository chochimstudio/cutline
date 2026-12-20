"""Media probing with ffprobe."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any


class CutlineError(RuntimeError):
    """User-facing error with a friendly Korean message."""


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise CutlineError(
            f"{name}을(를) 찾을 수 없습니다. FFmpeg를 설치하고 PATH에 추가한 뒤 다시 실행하세요. "
            "(macOS: brew install ffmpeg, Windows: winget install Gyan.FFmpeg, "
            "Ubuntu: sudo apt install ffmpeg)"
        )
    return path


@dataclass
class MediaInfo:
    path: Path
    duration_sec: float
    fps: Fraction
    width: int = 0
    height: int = 0
    has_audio: bool = False
    has_video: bool = False
    rotation: int = 0
    warnings: list[str] = field(default_factory=list)

    def to_dict(self, sha256: str = "") -> dict[str, Any]:
        return {
            "path": str(self.path),
            "sha256": sha256,
            "duration_sec": round(self.duration_sec, 4),
            "fps": {"num": self.fps.numerator, "den": self.fps.denominator},
            "width": self.width,
            "height": self.height,
            "has_audio": self.has_audio,
            "has_video": self.has_video,
            "rotation": self.rotation,
        }


def _parse_rate(value: str | None) -> Fraction | None:
    if not value or value == "0/0":
        return None
    try:
        rate = Fraction(value)
    except (ValueError, ZeroDivisionError):
        return None
    return rate if rate > 0 else None


def probe_media(path: Path) -> MediaInfo:
    if not path.exists():
        raise CutlineError(f"입력 파일을 찾을 수 없습니다: {path}")
    ffprobe = require_tool("ffprobe")
    result = subprocess.run(
        [
            ffprobe, "-v", "error", "-show_format", "-show_streams",
            "-of", "json", str(path),
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise CutlineError(
            f"ffprobe로 파일을 읽지 못했습니다: {path}\n{result.stderr.strip()}"
        )
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})
    duration = float(fmt.get("duration") or (video or {}).get("duration") or 0)
    if duration <= 0:
        raise CutlineError(f"영상 길이를 확인할 수 없습니다: {path}")

    warnings: list[str] = []
    fps = Fraction(30, 1)
    width = height = rotation = 0
    if video:
        avg = _parse_rate(video.get("avg_frame_rate"))
        nominal = _parse_rate(video.get("r_frame_rate"))
        fps = avg or nominal or fps
        # Snap near-standard rates (e.g. 29.90 from phone VFR) to clean values.
        standards = (Fraction(24000, 1001), Fraction(24), Fraction(25),
                     Fraction(30000, 1001), Fraction(30), Fraction(50),
                     Fraction(60000, 1001), Fraction(60))
        closest = min(standards, key=lambda s: abs(float(fps) - float(s)))
        if abs(float(fps) - float(closest)) < 0.15:
            if fps != closest:
                warnings.append(
                    f"프레임레이트 {float(fps):.3f}fps를 표준값 "
                    f"{float(closest):.3f}fps로 맞춰 처리합니다."
                )
            fps = closest
        if avg and nominal and abs(float(avg) - float(nominal)) > 1.0:
            warnings.append(
                "가변 프레임레이트(VFR) 영상으로 보입니다. 컷 경계가 몇 프레임 어긋날 수 있습니다."
            )
        width = int(video.get("width") or 0)
        height = int(video.get("height") or 0)
        for side in video.get("side_data_list", []):
            if "rotation" in side:
                rotation = int(side["rotation"])
        if abs(rotation) in (90, 270):
            width, height = height, width
    if not audio:
        warnings.append("오디오 스트림이 없어 무음 탐지와 전사를 건너뜁니다.")
    return MediaInfo(
        path=path, duration_sec=duration, fps=fps, width=width, height=height,
        has_audio=audio is not None, has_video=video is not None,
        rotation=rotation, warnings=warnings,
    )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
