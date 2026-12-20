# 기여 가이드

Cutline에 관심을 가져주셔서 감사합니다.

## 개발 환경

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev,transcribe]"
python -m unittest discover -s tests
```

## 원칙

- 컷은 검수 가능해야 합니다. 자동 삭제에는 이유와 신뢰도를 남겨주세요.
- 한국어 발화에서 말끝이 잘리지 않는 보수적인 기본값을 우선합니다.
- 실제 사용자 영상은 저장소에 올리지 마세요. 합성 fixture나 공개 라이선스 샘플만 사용합니다.
- 새 기능에는 테스트와 문서 업데이트를 함께 넣어주세요.

## Pull Request

- 변경 목적과 테스트 방법을 설명해주세요.
- Premiere/Resolve 내보내기 변경은 확인한 프로그램 버전을 적어주세요.
