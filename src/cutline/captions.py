"""Korean caption wrapping, remapping, and SRT/ASS export."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .plan import CutPlan


def wrap_korean(text: str, max_chars: int = 18, max_lines: int = 2) -> str:
    """Wrap Korean caption text by eojeol without splitting words."""
    # Keep common detached Korean particles with the preceding eojeol.
    particles = {"은", "는", "이", "가", "을", "를", "의", "와", "과", "도", "만", "에", "에서", "으로"}
    words: list[str] = []
    for word in text.split():
        if words and word in particles:
            words[-1] += " " + word
        else:
            words.append(word)
    if not words:
        return ""
    lines: list[str] = []
    current = ""
    for index, word in enumerate(words):
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
            continue
        lines.append(current)
        if len(lines) == max_lines - 1:
            lines.append(" ".join(words[index:]))
            return "\n".join(lines)
        current = word
    if current:
        lines.append(current)
    return "\n".join(lines[:max_lines])


def format_srt_time(seconds: float) -> str:
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    total_ms = round(seconds * 1000)
    hours, remainder = divmod(total_ms, 3_600_000)
    minutes, remainder = divmod(remainder, 60_000)
    secs, millis = divmod(remainder, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"


def format_ass_time(seconds: float) -> str:
    if seconds < 0:
        raise ValueError("seconds must be non-negative")
    total_cs = round(seconds * 100)
    hours, remainder = divmod(total_cs, 360_000)
    minutes, remainder = divmod(remainder, 6_000)
    secs, centis = divmod(remainder, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{centis:02d}"


@dataclass
class Cue:
    start_sec: float
    end_sec: float
    text: str


def build_cues(
    words: list[dict[str, Any]] | tuple[dict[str, Any], ...],
    plan: CutPlan,
    max_chars: int = 36,
    max_duration_sec: float = 4.0,
    max_gap_sec: float = 0.8,
) -> list[Cue]:
    """Group words into cues on the *output* timeline (cuts removed)."""
    cues: list[Cue] = []
    current: list[tuple[float, float, str]] = []

    def flush() -> None:
        if not current:
            return
        text = " ".join(t for _, _, t in current)
        start = current[0][0]
        end = max(current[-1][1], start + 0.4)
        cues.append(Cue(start, end, wrap_korean(text)))
        current.clear()

    for word in words:
        start = plan.map_source_time(float(word["start_sec"]))
        end = plan.map_source_time(float(word["end_sec"]))
        if start is None:
            flush()
            continue
        if end is None or end <= start:
            end = start + 0.2
        text = str(word["text"]).strip()
        if current:
            joined_len = sum(len(t) + 1 for _, _, t in current) + len(text)
            gap = start - current[-1][1]
            duration = end - current[0][0]
            if joined_len > max_chars or gap > max_gap_sec or duration > max_duration_sec:
                flush()
        current.append((start, end, text))
        if text.endswith((".", "?", "!", "…")):
            flush()
    flush()
    # Avoid overlapping cues after remapping.
    for prev, nxt in zip(cues, cues[1:]):
        if prev.end_sec > nxt.start_sec:
            prev.end_sec = max(prev.start_sec + 0.1, nxt.start_sec - 0.04)
    return cues


def write_srt(cues: list[Cue], path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    blocks = [
        f"{i}\n{format_srt_time(c.start_sec)} --> {format_srt_time(c.end_sec)}\n{c.text}\n"
        for i, c in enumerate(cues, start=1)
    ]
    path.write_text("\n".join(blocks), encoding="utf-8")
    return path


ASS_HEADER = """[Script Info]
Title: Cutline captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Pretendard,48,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,3,1,2,40,40,60,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def write_ass(cues: list[Cue], path: Path, width: int = 1920, height: int = 1080) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [ASS_HEADER.format(width=width or 1920, height=height or 1080)]
    for cue in cues:
        text = cue.text.replace("\n", "\\N")
        lines.append(
            f"Dialogue: 0,{format_ass_time(cue.start_sec)},"
            f"{format_ass_time(cue.end_sec)},Default,,0,0,0,,{text}"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path
