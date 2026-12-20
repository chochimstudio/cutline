"""Cut plan data model, JSON serialization, and time mapping."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class Segment:
    id: str
    action: str  # "keep" or "remove"
    source_start_frame: int
    source_end_frame: int
    reason: str = "speech"
    confidence: float = 1.0
    enabled: bool = True
    transcript: str = ""

    @property
    def is_removed(self) -> bool:
        return self.action == "remove" and self.enabled

    def to_dict(self, fps: Fraction) -> dict[str, Any]:
        rate = float(fps)
        return {
            "id": self.id,
            "action": self.action,
            "source_start_frame": self.source_start_frame,
            "source_end_frame": self.source_end_frame,
            "source_start_sec": round(self.source_start_frame / rate, 4),
            "source_end_sec": round(self.source_end_frame / rate, 4),
            "reason": self.reason,
            "confidence": round(self.confidence, 3),
            "enabled": self.enabled,
            "transcript": self.transcript,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Segment":
        return cls(
            id=data["id"],
            action=data["action"],
            source_start_frame=int(data["source_start_frame"]),
            source_end_frame=int(data["source_end_frame"]),
            reason=data.get("reason", "speech"),
            confidence=float(data.get("confidence", 1.0)),
            enabled=bool(data.get("enabled", True)),
            transcript=data.get("transcript", ""),
        )


@dataclass(frozen=True)
class CutPlan:
    fps: Fraction
    segments: tuple[Segment, ...]
    source: dict[str, Any] = field(default_factory=dict)
    preset: str = "lecture"
    words: tuple[dict[str, Any], ...] = ()
    warnings: tuple[str, ...] = ()
    schema_version: int = 1

    def keep_ranges_frames(self) -> list[tuple[int, int]]:
        ranges: list[tuple[int, int]] = []
        for segment in self.segments:
            if segment.is_removed:
                continue
            start, end = segment.source_start_frame, segment.source_end_frame
            if end <= start:
                continue
            if ranges and ranges[-1][1] == start:
                ranges[-1] = (ranges[-1][0], end)
            else:
                ranges.append((start, end))
        return ranges

    def keep_ranges_sec(self) -> list[tuple[float, float]]:
        rate = float(self.fps)
        return [(s / rate, e / rate) for s, e in self.keep_ranges_frames()]

    def removed_ranges_sec(self) -> list[tuple[float, float]]:
        rate = float(self.fps)
        return [
            (s.source_start_frame / rate, s.source_end_frame / rate)
            for s in self.segments
            if s.is_removed
        ]

    def output_duration_sec(self) -> float:
        frames = sum(end - start for start, end in self.keep_ranges_frames())
        return frames / float(self.fps)

    def source_duration_sec(self) -> float:
        if self.source.get("duration_sec"):
            return float(self.source["duration_sec"])
        if not self.segments:
            return 0.0
        return max(s.source_end_frame for s in self.segments) / float(self.fps)

    def map_source_time(self, source_sec: float) -> float | None:
        """Map a source timestamp to output time, or None if it was removed."""
        source_frame = source_sec * float(self.fps)
        elapsed_frames = 0
        for start, end in self.keep_ranges_frames():
            if start <= source_frame < end:
                return (elapsed_frames + (source_frame - start)) / float(self.fps)
            elapsed_frames += end - start
        return None

    def to_dict(self) -> dict[str, Any]:
        return {
            "schema_version": self.schema_version,
            "source": self.source,
            "preset": self.preset,
            "fps": {"num": self.fps.numerator, "den": self.fps.denominator},
            "segments": [s.to_dict(self.fps) for s in self.segments],
            "words": list(self.words),
            "warnings": list(self.warnings),
            "summary": {
                "source_duration_sec": round(self.source_duration_sec(), 3),
                "output_duration_sec": round(self.output_duration_sec(), 3),
                "removed_sec": round(
                    self.source_duration_sec() - self.output_duration_sec(), 3
                ),
                "remove_candidates": sum(
                    1 for s in self.segments if s.action == "remove"
                ),
                "enabled_removals": sum(1 for s in self.segments if s.is_removed),
            },
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "CutPlan":
        fps_data = data.get("fps") or (data.get("source") or {}).get("fps") or {}
        if isinstance(fps_data, dict) and fps_data.get("num"):
            fps = Fraction(int(fps_data["num"]), int(fps_data.get("den", 1)))
        elif fps_data:
            fps = Fraction(str(fps_data)).limit_denominator(1001)
        else:
            fps = Fraction(30, 1)
        return cls(
            fps=fps,
            segments=tuple(Segment.from_dict(s) for s in data.get("segments", [])),
            source=data.get("source", {}),
            preset=data.get("preset", "lecture"),
            words=tuple(data.get("words", [])),
            warnings=tuple(data.get("warnings", [])),
            schema_version=int(data.get("schema_version", 1)),
        )

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(self.to_dict(), ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: Path) -> "CutPlan":
        return cls.from_dict(json.loads(path.read_text(encoding="utf-8")))
