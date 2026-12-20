# Examples

실제 사용자 영상은 커밋하지 않습니다. 대신 합성 데모 영상을 생성해 재현합니다.

```bash
python examples/make_demo.py demo.mp4
cutline roughcut demo.mp4 --no-transcribe --out demo-out
```

기대 결과 (lecture 프리셋): 컷 후보 3개, 20.0초 → 14.9초 (5.1초 절약).
`demo-out/`에 plan.json, report.html, preview.mp4,
timeline-premiere.xml, timeline-resolve.fcpxml이 생성됩니다.
