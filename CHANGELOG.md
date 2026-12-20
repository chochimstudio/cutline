# Changelog

모든 주요 변경 사항은 이 파일에 기록합니다.

## Unreleased

- 검수 리포트 디자인 리뉴얼: 니어블랙 캔버스 + 포인트 컬러 하나,
  타임라인 바 시각화, 컷 후보 카드, 큰 핵심 수치, 다크/라이트 테마,
  모바일 대응, 하단 고정 다운로드 바
- README 히어로와 홍보 자산(demo.gif, report-preview, social-preview)을
  같은 스타일로 통일하고 `examples/make_assets.py`로 재생성 가능하게 함

## v0.1.0 - 2026-12-20

첫 동작 프로토타입 릴리스.

- `cutline analyze`: ffprobe 메타데이터, FFmpeg silencedetect 무음 탐지,
  faster-whisper 한국어 전사(단어별 타임스탬프), 추임새 후보 표시,
  이유·신뢰도·enabled 플래그를 담은 `plan.json`과 HTML 검수 리포트 생성
- `cutline render`: enabled 컷을 적용한 미리보기 MP4 렌더링
- `cutline export`: 시간 재매핑 SRT/ASS 자막, auto-editor 어댑터로
  Premiere FCP7 XML / DaVinci Resolve FCPXML 타임라인 내보내기
- `cutline roughcut`: 분석부터 내보내기까지 한 번에 실행
- 프리셋 4종: lecture / interview / vlog / shorts
- `--no-transcribe`로 전사 없이 무음 탐지만 실행 가능
- 합성 데모 영상 생성 스크립트(`examples/make_demo.py`)와 재현 수치
  (20.0초 → 14.9초, 무음 3구간 5.1초 절약)
- 단위 테스트 15개

### 알려진 한계

- Premiere/Resolve 내 프레임 정확도는 아직 실기기 검증 전
- 전사 모델 첫 실행 시 다운로드 필요 (small 약 500MB)
- Windows 실행 패키지 없음 (CLI는 동작 목표, 검증은 Linux 기준)

## 이전

- 프로젝트 구조와 MVP 설계 추가
- 컷 계획 데이터 모델과 한국어 자막 유틸리티 추가
