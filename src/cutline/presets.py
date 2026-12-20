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
    # 강의·설명 영상: 호흡을 넉넉히 남긴다.
    "lecture": Preset("lecture", 0.70, 0.25, 0.12, 0.18),
    # 인터뷰·팟캐스트: 상대의 말을 끊지 않도록 가장 보수적.
    "interview": Preset("interview", 0.90, 0.35, 0.15, 0.25),
    # 유튜브 브이로그: 빠른 템포.
    "vlog": Preset("vlog", 0.45, 0.15, 0.08, 0.12),
    # 쇼츠·릴스: 가장 공격적으로 줄인다. 검수 리포트 확인 권장.
    "shorts": Preset("shorts", 0.35, 0.10, 0.05, 0.08),
}
