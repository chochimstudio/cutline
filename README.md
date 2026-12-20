# Cutline

한국어 말하기 영상을 분석해 무음·추임새·반복 후보를 찾고, 편집자가 검수할 수 있는 컷 계획과 Premiere/DaVinci Resolve 타임라인, 시간 재매핑된 자막을 내보내는 로컬 오픈소스 도구입니다.

> AI가 완성본을 강요하지 않습니다. 편집자가 승인할 수 있는 러프컷을 만듭니다.

## 상태

MVP 개발 중입니다. 현재 저장소에는 프로젝트 구조, 컷 계획 모델, 한국어 자막 유틸리티와 테스트가 들어 있습니다. 영상 분석 파이프라인은 로드맵에 따라 구현 중입니다.

## 목표 기능

- faster-whisper 기반 한국어 전사와 단어별 타임스탬프
- 무음 구간 탐지와 이유·신뢰도가 붙은 컷 후보
- HTML 검수 리포트에서 컷 켜기/끄기
- 미리보기 MP4와 시간 재매핑된 SRT/ASS 자막
- Premiere Pro FCP7 XML, DaVinci Resolve FCPXML 내보내기
- 강의·인터뷰·브이로그 프리셋
- API 키 없이 로컬 실행

## 개발 시작

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -e ".[dev,transcribe]"
python -m unittest discover -s tests
cutline --help
```

FFmpeg와 ffprobe가 PATH에 있어야 합니다. 전사 모델은 첫 실행 때 내려받습니다.

## 문서

- [MVP 설계](docs/mvp-spec.md)
- [로드맵](docs/roadmap.md)
- [기여 가이드](CONTRIBUTING.md)

## 라이선스

MIT License. 자세한 내용은 [LICENSE](LICENSE)를 확인하세요.
