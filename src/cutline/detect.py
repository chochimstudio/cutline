"""Silence and filler candidate detection; builds the segment partition."""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass
from fractions import Fraction
from pathlib import Path
from typing import Any

from .plan import CutPlan, Segment
from .presets import Preset
from .probe import CutlineError, MediaInfo, require_tool

# Korean filler words. These are only ever *candidates* (enabled=False):
# 그/저/뭐 etc. often carry meaning, so a human decides.
FILLERS = {
    "어", "음", "으음", "으으음", "그", "저", "뭐", "있잖아", "뭐랄까",
    "그러니까", "그니까", "그러니깐", "아니",
}
# High-confidence fillers that rarely carry meaning on their own.
STRONG_FILLERS = {"어", "음", "으음", "으으음", "뭐랄까", "있잖아"}

_SILENCE_START = re.compile(r"silence_start:\s*([0-9.]+)")
_SILENCE_END = re.compile(r"silence_end:\s*([0-9.]+)")


@dataclass
class Candidate:
    start_sec: float
    end_sec: float
    reason: str
    confidence: float
    enabled: bool
    transcript: str = ""


def parse_silencedetect(stderr: str, duration_sec: float) -> list[tuple[float, float]]:
    """Parse ffmpeg silencedetect output into (start, end) silence ranges."""
    silences: list[tuple[float, float]] = []
    pending: float | None = None
    for line in stderr.splitlines():
        start_match = _SILENCE_START.search(line)
        end_match = _SILENCE_END.search(line)
        if start_match:
            pending = float(start_match.group(1))
        elif end_match and pending is not None:
            silences.append((pending, float(end_match.group(1))))
            pending = None
    if pending is not None:
        silences.append((pending, duration_sec))
    return [(max(0.0, s), min(duration_sec, e)) for s, e in silences if e > s]


def detect_silences(
    path: Path, duration_sec: float, threshold_db: float = -35.0,
    min_duration_sec: float = 0.3,
) -> list[tuple[float, float]]:
    ffmpeg = require_tool("ffmpeg")
    result = subprocess.run(
        [
            ffmpeg, "-hide_banner", "-nostats", "-i", str(path),
            "-af", f"silencedetect=noise={threshold_db}dB:d={min_duration_sec}",
            "-f", "null", "-",
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise CutlineError(
            f"무음 탐지에 실패했습니다: {path}\n{result.stderr.strip()[-500:]}"
        )
    return parse_silencedetect(result.stderr, duration_sec)


def _normalize_word(text: str) -> str:
    return text.strip().strip(".,!?…~\"'“”‘’()[]").strip()


def filler_candidates(words: list[dict[str, Any]]) -> list[Candidate]:
    candidates: list[Candidate] = []
    for word in words:
        token = _normalize_word(str(word.get("text", "")))
        if token in FILLERS:
            candidates.append(
                Candidate(
                    start_sec=float(word["start_sec"]),
                    end_sec=float(word["end_sec"]),
                    reason="filler",
                    confidence=0.75 if token in STRONG_FILLERS else 0.45,
                    enabled=False,  # never auto-delete fillers in the MVP
                    transcript=token,
                )
            )
    return candidates


def silence_candidates(
    silences: list[tuple[float, float]], duration_sec: float, preset: Preset
) -> list[Candidate]:
    candidates: list[Candidate] = []
    for start, end in silences:
        if end - start < preset.min_silence_sec:
            continue
        at_start = start <= 0.05
        at_end = end >= duration_sec - 0.05
        # Keep breathing room around speech; trim head/tail silence harder.
        keep_head = 0.0 if at_start else preset.pad_after_sec
        keep_tail = 0.05 if at_end else preset.pad_before_sec
        cut_start, cut_end = start + keep_head, end - keep_tail
        if cut_end - cut_start < 0.1:
            continue
        confidence = min(0.98, 0.82 + (end - start) * 0.04)
        candidates.append(
            Candidate(cut_start, cut_end, "silence", confidence, enabled=True)
        )
    return candidates


def build_plan(
    media: MediaInfo,
    preset: Preset,
    silences: list[tuple[float, float]],
    words: list[dict[str, Any]] | None = None,
    source_dict: dict[str, Any] | None = None,
    extra_warnings: list[str] | None = None,
) -> CutPlan:
    """Partition the timeline into keep/remove segments covering [0, duration]."""
    words = words or []
    duration = media.duration_sec
    fps: Fraction = media.fps
    rate = float(fps)
    total_frames = max(1, round(duration * rate))

    candidates = silence_candidates(silences, duration, preset)
    candidates += filler_candidates(words)
    # Silence (enabled) wins overlaps; filler candidates are clipped/skipped.
    candidates.sort(key=lambda c: (not c.enabled, c.start_sec))

    accepted: list[Candidate] = []
    for cand in candidates:
        start, end = max(0.0, cand.start_sec), min(duration, cand.end_sec)
        for other in accepted:
            if start < other.end_sec and end > other.start_sec:
                if cand.enabled:
                    start = max(start, other.end_sec)
                else:
                    end = min(end, other.start_sec)
        if end - start >= 0.05:
            accepted.append(
                Candidate(start, end, cand.reason, cand.confidence,
                          cand.enabled, cand.transcript)
            )
    accepted.sort(key=lambda c: c.start_sec)

    def transcript_between(start_sec: float, end_sec: float) -> str:
        return " ".join(
            str(w["text"]).strip()
            for w in words
            if float(w["end_sec"]) > start_sec and float(w["start_sec"]) < end_sec
        ).strip()

    segments: list[Segment] = []
    cursor_frame = 0

    def add(action: str, start_f: int, end_f: int, reason: str,
            confidence: float, enabled: bool, transcript: str = "") -> None:
        if end_f <= start_f:
            return
        segments.append(
            Segment(
                id=f"seg_{len(segments) + 1:04d}",
                action=action,
                source_start_frame=start_f,
                source_end_frame=end_f,
                reason=reason,
                confidence=confidence,
                enabled=enabled,
                transcript=transcript,
            )
        )

    for cand in accepted:
        start_f = min(total_frames, max(cursor_frame, round(cand.start_sec * rate)))
        end_f = min(total_frames, max(start_f, round(cand.end_sec * rate)))
        if start_f > cursor_frame:
            add("keep", cursor_frame, start_f, "speech", 0.98, True,
                transcript_between(cursor_frame / rate, start_f / rate))
        add("remove", start_f, end_f, cand.reason, cand.confidence,
            cand.enabled, cand.transcript)
        cursor_frame = max(cursor_frame, end_f)
    if cursor_frame < total_frames:
        add("keep", cursor_frame, total_frames, "speech", 0.98, True,
            transcript_between(cursor_frame / rate, duration))

    warnings = list(media.warnings) + list(extra_warnings or [])
    return CutPlan(
        fps=fps,
        segments=tuple(segments),
        source=source_dict or media.to_dict(),
        preset=preset.name,
        words=tuple(words),
        warnings=tuple(warnings),
    )
