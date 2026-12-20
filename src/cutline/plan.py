"""Cut plan data model and source-to-output time mapping."""

from __future__ import annotations

from dataclasses import dataclass
from fractions import Fraction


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


@dataclass(frozen=True)
class CutPlan:
    fps: Fraction
    segments: tuple[Segment, ...]

    def keep_ranges_frames(self) -> list[tuple[int, int]]:
        ranges: list[tuple[int, int]] = []
        for segment in self.segments:
            if segment.is_removed:
                continue
            start, end = segment.source_start_frame, segment.source_end_frame
            if ranges and ranges[-1][1] == start:
                ranges[-1] = (ranges[-1][0], end)
            else:
                ranges.append((start, end))
        return ranges

    def output_duration_sec(self) -> float:
        frames = sum(end - start for start, end in self.keep_ranges_frames())
        return frames / float(self.fps)

    def map_source_time(self, source_sec: float) -> float | None:
        """Map a source timestamp to output time, or None if it was removed."""
        source_frame = source_sec * float(self.fps)
        elapsed_frames = 0
        for start, end in self.keep_ranges_frames():
            if start <= source_frame < end:
                return (elapsed_frames + (source_frame - start)) / float(self.fps)
            elapsed_frames += end - start
        return None
