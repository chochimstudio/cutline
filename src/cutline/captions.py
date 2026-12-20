"""Korean caption helpers."""

from __future__ import annotations


def wrap_korean(text: str, max_chars: int = 18, max_lines: int = 2) -> str:
    """Wrap Korean caption text by eojeol without splitting words."""
    words = text.strip().split()
    if not words:
        return ""
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) <= max_chars or not current:
            current = candidate
            continue
        lines.append(current)
        current = word
        if len(lines) == max_lines - 1:
            remaining = " ".join([current, *words[words.index(word) + 1:]])
            lines.append(remaining)
            return "\n".join(lines)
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
