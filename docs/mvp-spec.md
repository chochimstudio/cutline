# Cutline MVP 설계

작성일: 2026-12-20  
상태: MVP 설계안 v0.1

## 한 줄 정의

한국어 말하기 영상을 분석해 무음·추임새·반복 후보를 찾고, 편집자가 검수할 수 있는 컷 계획과 Premiere/DaVinci Resolve 타임라인, 시간 재매핑된 자막을 내보내는 로컬 오픈소스 도구.

핵심 문장: **AI가 완성본을 강요하지 않는다. 편집자가 승인할 수 있는 러프컷을 만든다.**

## 왜 만드는가

자동 자막과 무음 제거 도구는 이미 많다. Cutline의 차별점은 다음 세 가지다.

1. **검수 가능성**: 모든 컷에 이유, 신뢰도, 전후 문맥을 붙이고 사용자가 켜고 끌 수 있다.
2. **편집 프로그램 연동**: 완성 MP4만이 아니라 수정 가능한 타임라인을 내보낸다.
3. **한국어 발화 최적화**: 문장 끝 어미, 조사, 추임새, 호흡을 고려해 말끝이 잘리는 컷을 줄인다.

## 대상 사용자

- 강의, 인터뷰, 브이로그, 팟캐스트처럼 말하는 영상을 자주 편집하는 한국 크리에이터
- Premiere Pro 또는 DaVinci Resolve를 쓰지만 러프컷 시간을 줄이고 싶은 편집자
- 영상을 클라우드에 올리고 싶지 않은 사용자
- Windows 사용자가 1차 대상, macOS/Linux는 CLI 호환을 목표로 한다.

## MVP 범위

### 포함

- MP4/MOV/MKV 입력 1개
- faster-whisper 기반 한국어 전사와 단어별 타임스탬프
- 무음 구간 탐지와 컷 후보 생성
- 한국어 추임새 후보 표시(기본값은 자동 삭제하지 않음)
- `plan.json` 컷 계획 생성
- 브라우저에서 여는 정적 HTML 검수 리포트
- 미리보기 MP4 렌더링
- 컷 이후 시간으로 재매핑한 SRT/ASS 자막
- Premiere용 FCP7 XML 내보내기
- DaVinci Resolve용 FCPXML 내보내기
- 강의/인터뷰/브이로그 프리셋
- Windows 우선 실행, CPU만으로 동작

### 제외

- 멀티캠, 화면 녹화와 얼굴캠 동기화
- 자동 하이라이트 선정과 쇼츠 제작
- 배경음악, 효과, 색보정
- 화자 분리
- 클라우드 업로드와 계정
- 완성형 GUI 편집기
- CapCut 프로젝트 파일 내보내기

## 사용자 흐름

### 빠른 실행

```bash
cutline roughcut input.mp4 --preset lecture --export all --out out/
```

결과:

```text
out/
  plan.json
  report.html
  preview.mp4
  captions.srt
  captions.ass
  timeline-premiere.xml
  timeline-resolve.fcpxml
  chapters.txt
```

### 검수 후 재실행

1. `cutline analyze input.mp4 --preset lecture --out out/`
2. `out/report.html`에서 컷 후보를 확인하고 체크를 해제한다.
3. 수정된 `plan.json`을 내려받는다.
4. `cutline render plan.json` 또는 `cutline export plan.json --export all`을 실행한다.

## 컷 탐지 규칙

### 입력 분석

- ffprobe로 해상도, 프레임레이트, 길이, 오디오 스트림을 확인한다.
- 가변 프레임레이트 영상은 경고를 표시하고, 타임라인 내보내기에서는 가장 가까운 표준 프레임레이트를 사용한다.
- 분석용 오디오는 16kHz 모노 WAV로 추출한다.
- faster-whisper의 단어별 타임스탬프를 사용한다.
- FFmpeg `silencedetect` 결과와 단어 사이 간격을 함께 본다. 한쪽 신호만으로 자르지 않는다.

### 프리셋

| 프리셋 | 무음 후보 기준 | 남길 호흡 | 컷 앞 여유 | 컷 뒤 여유 | 용도 |
|---|---:|---:|---:|---:|---|
| lecture | 0.70초 이상 | 0.25초 | 0.12초 | 0.18초 | 강의, 설명 영상 |
| interview | 0.90초 이상 | 0.35초 | 0.15초 | 0.25초 | 인터뷰, 팟캐스트 |
| vlog | 0.45초 이상 | 0.15초 | 0.08초 | 0.12초 | 빠른 템포의 브이로그 |

### 보호 규칙

- 단어 시작 직전과 종료 직후의 여유 구간은 자르지 않는다.
- 문장 끝 어미 뒤에는 프리셋의 뒤 여유를 반드시 남긴다.
- 웃음, 박수, 효과음처럼 음량은 크지만 전사가 없는 구간은 자동 삭제하지 않고 `review`로 표시한다.
- 0.35초보다 짧은 유지 구간이 연속되면 하나로 합쳐 과도한 점프컷을 막는다.
- 추임새는 문맥상 의미가 있을 수 있으므로 MVP에서는 후보 표시만 하고 기본 비활성화한다.
- 같은 문장을 다시 말한 반복 탐지는 v0.2로 미룬다.

## plan.json 설계

시간은 초 단위 float와 프레임 단위 정수를 함께 저장한다. 렌더링과 타임라인 내보내기는 프레임 값을 우선한다.

```json
{
  "schema_version": 1,
  "source": {
    "path": "input.mp4",
    "sha256": "...",
    "duration_sec": 612.4,
    "fps": {"num": 30000, "den": 1001},
    "width": 1920,
    "height": 1080
  },
  "preset": "lecture",
  "segments": [
    {
      "id": "seg_0001",
      "action": "keep",
      "source_start_frame": 0,
      "source_end_frame": 421,
      "reason": "speech",
      "confidence": 0.98,
      "enabled": true,
      "transcript": "오늘은 세 가지를 설명하겠습니다."
    },
    {
      "id": "seg_0002",
      "action": "remove",
      "source_start_frame": 421,
      "source_end_frame": 468,
      "reason": "silence",
      "confidence": 0.94,
      "enabled": true,
      "transcript": ""
    }
  ],
  "words": [
    {"text": "오늘은", "start_sec": 0.12, "end_sec": 0.48, "probability": 0.97}
  ]
}
```

검수 리포트에서 사용자가 끈 컷은 `enabled: false`가 되며, 렌더러는 해당 구간을 유지 구간으로 취급한다.

## 자막 재매핑

줄 시작에 조사만 남지 않도록, 공백으로 떨어진 일반적인 조사는 앞 어절과 함께 줄을 나눈다. 조사 앞의 공백은 유지한다.


- 원본 단어 타임스탬프를 유지 구간 기준으로 새 타임라인 시간으로 변환한다.
- 삭제 구간에 걸친 단어는 자막에서 제외하거나, 유지 구간과 겹치는 부분만 남긴다.
- 한국어 자막은 한 줄 18자 안팎, 최대 2줄을 기본값으로 한다.
- 조사와 어미가 다음 줄 첫머리에 홀로 남지 않도록 줄바꿈한다.
- SRT는 호환성용, ASS는 스타일과 단어 강조용으로 제공한다.

## 타임라인 내보내기 전략

auto-editor는 이미 Premiere FCP7 XML, Resolve FCPXML, EDL 내보내기를 지원하고 수동 컷 범위도 받을 수 있다. 따라서 MVP에서는 내보내기기를 처음부터 다시 만들지 않고, Cutline이 만든 컷 범위를 auto-editor에 전달하는 방식을 1차로 검증한다.

검증 항목:

- 수백 개 컷 범위를 명령행 인자로 넘길 때 Windows 길이 제한에 걸리지 않는가
- 프레임 단위 컷이 Premiere와 Resolve에서 정확히 맞는가
- 원본 파일 경로와 오디오 채널이 유지되는가
- auto-editor 버전 차이에 따른 출력 변화가 있는가

명령행 길이 문제가 있으면 auto-editor 타임라인 파일을 생성하는 방식으로 전환한다. 그래도 막히면 최소 기능의 FCP7 XML 생성기를 직접 구현한다.

## 기술 구조

```text
cutline/
  cli.py              # analyze / render / export 명령
  probe.py            # ffprobe 메타데이터
  transcribe.py       # faster-whisper 실행과 캐시
  detect.py           # 무음·추임새 후보 탐지
  plan.py             # plan.json 스키마와 시간 변환
  captions.py         # 한국어 자막 분할과 SRT/ASS 생성
  render.py           # FFmpeg 미리보기 렌더링
  exporters/
    auto_editor.py    # Premiere/Resolve 내보내기 어댑터
  report.py           # 정적 HTML 검수 리포트
  presets.py          # lecture/interview/vlog
tests/
  fixtures/           # 짧은 합성 영상과 전사 JSON
  test_plan.py
  test_captions.py
  test_detect.py
```

- 언어: Python 3.11+
- 핵심 의존성: faster-whisper, FFmpeg/ffprobe, auto-editor
- 라이선스: MIT 권장. 번들 바이너리를 배포할 때는 각 구성요소 라이선스를 별도로 표기한다.
- 모델: 기본 `small`, 빠른 테스트용 `tiny/base`, 정확도용 `large-v3-turbo` 선택 가능
- 캐시: 원본 해시와 모델명을 키로 전사 결과를 재사용한다.

## 검수 리포트

정적 HTML 파일 하나로 제공한다. 서버와 계정이 필요 없다.

- 원본 길이, 예상 결과 길이, 제거 비율
- 컷 후보 목록: 시간, 이유, 신뢰도, 전후 문장
- 컷 켜기/끄기 체크박스
- 수정된 `plan.json` 내려받기
- 경고: 가변 프레임레이트, 낮은 전사 신뢰도, 웃음/박수 추정 구간

## 품질 기준

MVP 공개 전 최소 기준:

- 한국어 샘플 5종(강의, 인터뷰, 브이로그, 팟캐스트, 화면 녹화)에서 말끝 잘림이 눈에 띄지 않을 것
- 컷 경계 오차가 2프레임 이내일 것
- SRT 시간과 미리보기 영상의 발화가 어긋나지 않을 것
- Premiere와 Resolve에서 타임라인이 열리고 원본 미디어가 연결될 것
- 10분 영상 분석이 일반 노트북 CPU에서 실사용 가능한 시간 안에 끝날 것
- 실패 시 원인과 다음 조치를 한국어로 안내할 것

## 4주 개발 계획

### 1주차: 분석 코어

- 프로젝트 뼈대와 CLI
- ffprobe, 오디오 추출, faster-whisper 전사 캐시
- 무음 탐지와 plan.json 생성
- 합성 fixture와 단위 테스트

### 2주차: 결과물

- 미리보기 MP4 렌더링
- 자막 재매핑과 SRT/ASS 생성
- 프리셋 3종
- 실제 한국어 영상 3종 테스트

### 3주차: 편집 프로그램 연동

- auto-editor 어댑터로 Premiere/Resolve 내보내기 검증
- 프레임 정확도와 미디어 경로 문제 수정
- HTML 검수 리포트

### 4주차: 공개 준비

- Windows 실행 패키지 또는 설치 스크립트
- README: 30초 데모, 설치법, 사용법, 제한사항
- 샘플 영상과 예상 결과물
- GitHub Release v0.1.0
- 이슈 템플릿과 기여 가이드

## 성공 지표

초기 3개월 목표:

- 실제 사용자 피드백 10건 이상
- GitHub Release 다운로드와 이슈/PR 기록 축적
- 월 1회 이상 릴리스와 변경 로그 유지
- Premiere/Resolve 호환성 문제 재현 케이스 수집
- 다른 프로젝트가 plan.json 또는 자막 모듈을 재사용하는 사례 만들기

스타 수보다 중요한 것은 실제 사용, 다운로드, 이슈 대응, 릴리스 기록이다. 오픈소스 지원 프로그램 신청에서는 이 기록이 선정 근거가 된다.

## 주요 위험과 대응

| 위험 | 대응 |
|---|---|
| 말끝이 잘림 | 보수적 기본값, 여유 구간, 프리셋별 테스트 |
| 추임새 오탐 | 자동 삭제하지 않고 후보로만 표시 |
| 긴 명령행 인자 | 타임라인 파일 방식 검증, 필요 시 자체 XML 생성 |
| 모델 다운로드 용량 | small 기본, 모델 선택과 캐시 안내 |
| Windows 설치 난이도 | 실행 파일 패키지와 FFmpeg 자동 확인 |
| 기존 도구와 차별점 부족 | 검수 리포트, 한국어 규칙, 편집 타임라인 연동에 집중 |

## v0.2 이후

- 반복 발화와 다시 말한 문장 탐지
- 화자별 컷 프리셋
- 쇼츠 안전영역 검사
- 간단한 GUI
- CapCut 등 추가 내보내기 검토
- hangul-captions 라이브러리 분리
