# 로드맵

## v0.1 MVP

- [x] ffprobe 메타데이터와 오디오 추출
- [x] faster-whisper 전사 (캐시는 아직 없음)
- [x] 무음 탐지와 plan.json 생성
- [x] HTML 검수 리포트
- [x] 미리보기 MP4와 SRT/ASS 자막
- [x] Premiere/Resolve 타임라인 내보내기 생성 검증 (auto-editor 어댑터)
- [ ] Premiere/Resolve 실기기 프레임 정확도 검증
- [ ] 전사 캐시 (원본 해시 + 모델명 키)
- [ ] Windows 실행 패키지
- [ ] PyPI 배포

## v0.2

- [ ] 반복 발화와 다시 말한 문장 탐지
- [ ] 웃음·박수 등 비발화 구간 `review` 표시
- [ ] 쇼츠 안전영역 검사
- [ ] 간단한 GUI
- [ ] hangul-captions 라이브러리 분리 검토
