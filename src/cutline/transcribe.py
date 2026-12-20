"""faster-whisper transcription (optional dependency)."""

from __future__ import annotations

import subprocess
import tempfile
import wave
from pathlib import Path
from typing import Any

from .probe import CutlineError, require_tool

INSTALL_HINT = (
    "faster-whisper가 설치되어 있지 않습니다.\n"
    "  pip install \"cutline[transcribe]\"  (또는 pip install faster-whisper)\n"
    "전사 없이 무음 탐지만 하려면 --no-transcribe 옵션을 사용하세요."
)


def extract_audio_wav(source: Path, dest: Path) -> Path:
    ffmpeg = require_tool("ffmpeg")
    result = subprocess.run(
        [
            ffmpeg, "-y", "-hide_banner", "-nostats", "-i", str(source),
            "-vn", "-ac", "1", "-ar", "16000", str(dest),
        ],
        capture_output=True, text=True,
    )
    if result.returncode != 0:
        raise CutlineError(
            f"분석용 오디오 추출에 실패했습니다.\n{result.stderr.strip()[-500:]}"
        )
    return dest


def transcribe(
    source: Path, model_name: str = "small", language: str = "ko"
) -> list[dict[str, Any]]:
    """Transcribe with word timestamps. Returns a list of word dicts."""
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise CutlineError(INSTALL_HINT) from exc

    with tempfile.TemporaryDirectory(prefix="cutline-") as tmp:
        wav = extract_audio_wav(source, Path(tmp) / "audio.wav")
        try:
            model = WhisperModel(model_name, device="cpu", compute_type="int8")
        except Exception as exc:  # model download / load failure
            raise CutlineError(
                f"전사 모델 '{model_name}'을(를) 불러오지 못했습니다: {exc}\n"
                "인터넷 연결을 확인하거나 --model tiny 처럼 가벼운 모델을 써보세요."
            ) from exc
        # Decode the WAV ourselves and pass samples: this avoids depending on
        # faster-whisper's PyAV decoding, which breaks with some av versions.
        import numpy as np

        with wave.open(str(wav), "rb") as handle:
            frames = handle.readframes(handle.getnframes())
        audio = np.frombuffer(frames, dtype=np.int16).astype(np.float32) / 32768.0
        segments, _info = model.transcribe(
            audio, language=language, word_timestamps=True, beam_size=5,
            vad_filter=True,
        )
        words: list[dict[str, Any]] = []
        for segment in segments:
            for word in segment.words or []:
                text = word.word.strip()
                if not text:
                    continue
                words.append(
                    {
                        "text": text,
                        "start_sec": round(float(word.start), 3),
                        "end_sec": round(float(word.end), 3),
                        "probability": round(float(word.probability), 3),
                    }
                )
    return words
