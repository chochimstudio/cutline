"""Cut detection presets."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Preset:
    name: str
    min_silence_sec: float
    target_pause_sec: float
    pad_before_sec: float
    pad_after_sec: float


PRESETS = {
    "lecture": Preset("lecture", 0.70, 0.25, 0.12, 0.18),
    "interview": Preset("interview", 0.90, 0.35, 0.15, 0.25),
    "vlog": Preset("vlog", 0.45, 0.15, 0.08, 0.12),
}
