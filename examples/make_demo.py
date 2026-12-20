#!/usr/bin/env python3
"""합성 데모 영상을 만듭니다 (실제 음성 없이 무음 구간만 재현).

사용법:
    python examples/make_demo.py            # demo.mp4 생성 (20초)
    cutline roughcut demo.mp4 --no-transcribe --out demo-out

데모 영상 구성: 발화 구간(톤) 사이에 2초/1초/3초 무음이 들어 있습니다.
lecture 프리셋 기준 약 5초가 줄어드는 것을 확인할 수 있습니다.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

# (시작, 끝) 발화 구간. 그 사이는 무음.
SPEECH = [(0.0, 3.0), (5.0, 8.0), (9.0, 14.0), (17.0, 20.0)]
DURATION = 20.0


def main(out: Path = Path("demo.mp4")) -> int:
    enable = "+".join(f"between(t,{s},{e})" for s, e in SPEECH)
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-nostats",
        "-f", "lavfi", "-i",
        f"color=c=0x1f2937:size=1280x720:rate=30:duration={DURATION}",
        "-f", "lavfi", "-i", f"sine=frequency=220:duration={DURATION}",
        "-filter_complex",
        f"[0:v]drawtext=text='Cutline demo':fontsize=64:fontcolor=white:"
        f"x=(w-text_w)/2:y=(h-text_h)/2[v];"
        f"[1:a]volume='if({enable},0.5,0)':eval=frame[a]",
        "-map", "[v]", "-map", "[a]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
        "-shortest", str(out),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        print(result.stderr[-800:], file=sys.stderr)
        return 1
    print(f"데모 영상 생성: {out} ({DURATION:.0f}초, 무음 구간 3개 포함)")
    print(f"다음 실행: cutline roughcut {out} --no-transcribe --out demo-out")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo.mp4")))
