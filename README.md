<div align="center">

# ✂️ Cutline

**컷은 후보로, 결정은 편집자가.**

한국어 말하기 영상의 무음·추임새를 찾아 이유와 신뢰도를 붙여 보여주는<br>
검수 가능한 러프컷 도구. 전부 로컬에서 실행됩니다.

*Reviewable rough cuts for Korean talking-head videos — silence/filler candidates
with reasons and confidence, not a forced final cut.*

[![CI](https://github.com/chochimstudio/cutline/actions/workflows/ci.yml/badge.svg)](https://github.com/chochimstudio/cutline/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-ff4d2e?style=flat-square)](LICENSE)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-111113?style=flat-square)](https://www.python.org/)
[![Release](https://img.shields.io/github/v/release/chochimstudio/cutline?style=flat-square&color=111113)](https://github.com/chochimstudio/cutline/releases)

![Cutline 데모](docs/assets/demo.gif)

합성 데모(20초, 무음 3구간) 기준 **20.0초 → 14.9초 · 5.1초(25%) 절약** —
[30초 퀵스타트](#30초-퀵스타트)로 직접 재현할 수 있습니다.

</div>

## 왜 Cutline인가요?

자동 무음 제거 도구는 많습니다. 그런데 막상 쓰면 말끝이 잘리거나, 웃음 구간이 사라지거나, 왜 잘렸는지 알 수 없어 결국 타임라인을 처음부터 다시 보게 됩니다.

Cutline은 다르게 접근합니다.

1. **검수 가능성** — 모든 컷 후보에 이유(무음/추임새), 신뢰도, 전후 맥락을 붙이고 HTML 리포트에서 켜고 끌 수 있습니다.
2. **편집 프로그램 연동** — 완성 MP4만이 아니라 Premiere Pro(FCP7 XML)와 DaVinci Resolve(FCPXML) 타임라인을 내보냅니다. (auto-editor 어댑터 사용)
3. **한국어 발화 최적화** — 문장 끝 호흡을 남기는 패딩, 추임새는 자동 삭제하지 않고 후보로만 표시, 한국어 자막 줄바꿈 규칙을 적용합니다.
4. **로컬 실행** — 영상을 클라우드에 올리지 않습니다. API 키가 필요 없습니다.

![검수 리포트 미리보기](docs/assets/report-preview.png)

## 30초 퀵스타트

전제: Python 3.11+, FFmpeg/ffprobe가 PATH에 있어야 합니다.
(macOS: `brew install ffmpeg`, Windows: `winget install Gyan.FFmpeg`, Ubuntu: `sudo apt install ffmpeg`)

```bash
# 설치 (아직 PyPI 배포 전이라 GitHub에서 설치합니다)
pipx install "cutline[all] @ git+https://github.com/chochimstudio/cutline.git"
# pipx가 없으면: pip install "cutline[all] @ git+https://github.com/chochimstudio/cutline.git"

# 내 영상으로 한 번에 실행
cutline roughcut input.mp4 --preset lecture --out out/
```

결과물:

```text
out/
  plan.json               # 컷 계획 (이유·신뢰도·enabled 플래그)
  report.html             # 브라우저에서 여는 검수 리포트
  preview.mp4             # 컷 적용 미리보기
  captions.srt / .ass     # 컷 이후 시간으로 재매핑된 자막
  timeline-premiere.xml   # Premiere Pro 타임라인 (auto-editor 필요)
  timeline-resolve.fcpxml # DaVinci Resolve 타임라인 (auto-editor 필요)
```

### 합성 데모로 먼저 재현해보기

실제 영상 없이도 동작을 확인할 수 있습니다.

```bash
git clone https://github.com/chochimstudio/cutline.git
cd cutline
python examples/make_demo.py demo.mp4
cutline roughcut demo.mp4 --no-transcribe --out demo-out
# 컷 후보 3개, 20.0초 → 14.9초 (5.1초 절약)
```

### 검수 후 다시 렌더링하기

1. `cutline analyze input.mp4 --preset lecture --out out/`
2. `out/report.html`을 브라우저에서 열고, 원하지 않는 컷의 체크를 해제합니다.
3. 수정된 `plan.json`을 내려받습니다.
4. `cutline render plan.json` / `cutline export plan.json`을 실행합니다.

## 기능

| 기능 | 상태 |
|---|---|
| ffprobe 메타데이터, VFR·회전 메타데이터 처리 | ✅ |
| FFmpeg silencedetect 무음 탐지 + 호흡 패딩 | ✅ |
| faster-whisper 한국어 전사 + 단어별 타임스탬프 | ✅ (선택 의존성) |
| 한국어 추임새 후보 표시 (기본 꺼짐, 자동 삭제 안 함) | ✅ |
| `plan.json` 컷 계획 (이유·신뢰도·enabled) | ✅ |
| HTML 검수 리포트 (컷 켜기/끄기, plan.json 재다운로드) | ✅ |
| 미리보기 MP4 렌더링 | ✅ |
| 시간 재매핑 SRT/ASS 자막 | ✅ |
| Premiere/Resolve 타임라인 (auto-editor 어댑터) | ⚠️ 생성 검증 완료, 편집 프로그램 내 프레임 정확도는 확인 중 |
| 반복 발화 탐지, GUI, CapCut 내보내기 | 🔜 로드맵 |

## 프리셋

| 프리셋 | 무음 후보 기준 | 남길 호흡 | 용도 |
|---|---:|---:|---|
| `lecture` | 0.70초 이상 | 0.25초 | 강의, 설명 영상 |
| `interview` | 0.90초 이상 | 0.35초 | 인터뷰, 팟캐스트 |
| `vlog` | 0.45초 이상 | 0.15초 | 유튜브 브이로그 |
| `shorts` | 0.35초 이상 | 0.10초 | 쇼츠·릴스 (공격적, 검수 권장) |

## 자주 쓰는 옵션

```bash
cutline analyze input.mp4 --model tiny        # 가벼운 전사 모델 (기본 small)
cutline analyze input.mp4 --no-transcribe     # 전사 없이 무음 탐지만
cutline analyze input.mp4 --silence-threshold -30   # 무음 판정 기준 dB 조정
cutline export plan.json --export captions    # 자막만 내보내기
cutline render plan.json --source other.mp4   # 원본 경로가 바뀐 경우
```

전사 모델은 첫 실행 때 내려받습니다(`small` 약 500MB, `tiny` 약 75MB). 한국어 정확도는 `small` 이상을 권장합니다.

## 다른 도구와의 차이

| | Cutline | auto-editor | 일반 자동 자막/컷 서비스 |
|---|---|---|---|
| 컷 이유·신뢰도 표시 | ✅ | ❌ | 보통 ❌ |
| 컷별 켜기/끄기 검수 | ✅ HTML 리포트 | 수동 범위 지정 | 제한적 |
| 한국어 추임새 후보 | ✅ (자동 삭제 안 함) | ❌ | 일부 |
| 편집 타임라인 내보내기 | ✅ (auto-editor 어댑터) | ✅ | 보통 ❌ |
| 로컬 실행 / 영상 업로드 없음 | ✅ | ✅ | 보통 클라우드 |

Cutline은 auto-editor를 대체하기보다, 그 위에 **검수 계층**을 얹는 도구입니다. 타임라인 생성은 검증된 auto-editor에 맡기고, Cutline은 한국어 발화 규칙과 검수 경험에 집중합니다.

## FAQ

**영상이 외부로 전송되나요?**
아니요. 분석·전사·렌더링 모두 로컬에서 실행됩니다. 전사 모델 다운로드 때만 인터넷이 필요합니다.

**전사 없이 쓸 수 있나요?**
네. `--no-transcribe`로 무음 탐지와 plan 생성, 미리보기 렌더링까지 됩니다. 자막과 추임새 후보는 전사가 있어야 만들어집니다.

**추임새가 자동으로 삭제되나요?**
아니요. "그", "뭐" 같은 단어는 문맥상 의미가 있을 수 있어 후보로만 표시하고 기본값은 꺼짐입니다. 리포트에서 직접 켜야 적용됩니다.
"으으음", "그니까", "그러니깐"도 후보로 표시하지만, 뜻을 더하는 경우가 많은 "사실", "약간", "진짜"는 사전에 넣지 않았습니다.

**말끝이 잘리면 어떻게 하나요?**
프리셋 패딩을 늘리거나(`interview`), 리포트에서 해당 컷을 끄세요. `--silence-threshold`를 낮추면(예: -40) 더 조용한 구간만 무음으로 봅니다.

**Windows에서 되나요?**
CLI는 플랫폼 독립적이지만, 현재 검증은 Linux 기준입니다. Windows 실행 패키지는 로드맵에 있습니다. 문제 재현 케이스를 이슈로 알려주시면 큰 도움이 됩니다.

**Premiere/Resolve에서 타임라인이 정확히 맞나요?**
auto-editor 어댑터로 파일 생성까지는 검증했습니다. 실제 편집 프로그램에서의 프레임 정확도와 미디어 재연결은 확인 중이며, 피드백을 기다리고 있습니다.

## 개발

```bash
git clone https://github.com/chochimstudio/cutline.git
cd cutline
python -m venv .venv && source .venv/bin/activate
pip install -e ".[all]"
python -m unittest discover -s tests
```

## 문서

- [MVP 설계](docs/mvp-spec.md)
- [로드맵](docs/roadmap.md)
- [기여 가이드](CONTRIBUTING.md)
- [변경 로그](CHANGELOG.md)

## 라이선스

MIT License. 자세한 내용은 [LICENSE](LICENSE)를 확인하세요.
번들 바이너리를 배포할 경우 FFmpeg, faster-whisper, auto-editor 등 구성요소 라이선스를 별도로 표기해야 합니다.
