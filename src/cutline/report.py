"""Static HTML review report (single file, no server needed)."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .plan import CutPlan

REASON_LABELS = {"silence": "무음", "filler": "추임새 후보", "speech": "발화"}


def _fmt_time(seconds: float) -> str:
    minutes, secs = divmod(seconds, 60)
    return f"{int(minutes):02d}:{secs:05.2f}"


def render_report(plan: CutPlan) -> str:
    rate = float(plan.fps)
    source_dur = plan.source_duration_sec()
    output_dur = plan.output_duration_sec()
    removed = source_dur - output_dur
    ratio = (removed / source_dur * 100) if source_dur else 0.0
    plan_json = json.dumps(plan.to_dict(), ensure_ascii=False).replace(
        "</", "<\\/"
    )

    rows: list[str] = []
    for seg in plan.segments:
        if seg.action != "remove":
            continue
        start, end = seg.source_start_frame / rate, seg.source_end_frame / rate
        checked = "checked" if seg.enabled else ""
        rows.append(
            "<tr>"
            f'<td><input type="checkbox" data-seg="{html.escape(seg.id)}" {checked}></td>'
            f"<td>{_fmt_time(start)} → {_fmt_time(end)}</td>"
            f"<td>{end - start:.2f}초</td>"
            f"<td>{html.escape(REASON_LABELS.get(seg.reason, seg.reason))}</td>"
            f"<td>{seg.confidence:.0%}</td>"
            f"<td>{html.escape(seg.transcript)}</td>"
            "</tr>"
        )
    warnings_html = "".join(
        f'<li>{html.escape(w)}</li>' for w in plan.warnings
    )
    transcript_html = " ".join(
        html.escape(str(w.get("text", ""))) for w in plan.words
    )

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cutline 검수 리포트</title>
<style>
  body {{ font-family: system-ui, -apple-system, "Segoe UI", sans-serif;
         margin: 2rem auto; max-width: 880px; padding: 0 1rem; line-height: 1.55;
         color: #1a1a1a; background: #fff; }}
  h1 {{ font-size: 1.5rem; }} .sub {{ color: #555; }}
  .cards {{ display: flex; gap: 1rem; flex-wrap: wrap; margin: 1rem 0; }}
  .card {{ border: 1px solid #e2e2e2; border-radius: 12px; padding: 1rem 1.25rem; min-width: 150px; }}
  .card b {{ font-size: 1.4rem; display: block; }}
  table {{ border-collapse: collapse; width: 100%; margin: 1rem 0; }}
  th, td {{ border-bottom: 1px solid #eee; padding: .5rem .6rem; text-align: left; }}
  button {{ background: #111; color: #fff; border: 0; border-radius: 8px;
            padding: .7rem 1.2rem; font-size: 1rem; cursor: pointer; }}
  .warn {{ background: #fff7e6; border: 1px solid #f0d9a8; border-radius: 8px; padding: .5rem 1rem; }}
  details {{ margin-top: 1.5rem; }} summary {{ cursor: pointer; font-weight: 600; }}
</style>
</head>
<body>
<h1>✂️ Cutline 검수 리포트</h1>
<p class="sub">AI가 완성본을 강요하지 않습니다. 컷 후보를 확인하고, 원하지 않는 컷은 체크를 해제한 뒤
수정된 <code>plan.json</code>을 내려받아 <code>cutline render plan.json</code>을 실행하세요.</p>

<div class="cards">
  <div class="card">원본 길이<b>{source_dur:.1f}초</b></div>
  <div class="card">예상 결과<b id="out-dur">{output_dur:.1f}초</b></div>
  <div class="card">제거 예정<b id="removed">{removed:.1f}초 ({ratio:.1f}%)</b></div>
  <div class="card">컷 후보<b>{len(rows)}개</b></div>
</div>
{f'<div class="warn"><ul>{warnings_html}</ul></div>' if warnings_html else ''}

<table>
<thead><tr><th>적용</th><th>구간</th><th>길이</th><th>이유</th><th>신뢰도</th><th>내용</th></tr></thead>
<tbody>
{''.join(rows) if rows else '<tr><td colspan="6">컷 후보가 없습니다.</td></tr>'}
</tbody>
</table>

<button id="download">수정된 plan.json 내려받기</button>
<p class="sub">추임새 후보는 기본으로 꺼져 있습니다. 문맥상 의미가 있을 수 있으니 직접 확인 후 켜세요.</p>

<details><summary>전사 전문</summary><p>{transcript_html or '(전사 없음)'}</p></details>

<script>
const plan = {plan_json};
const rate = plan.fps.num / plan.fps.den;
function refresh() {{
  let removedFrames = 0;
  for (const seg of plan.segments) {{
    if (seg.action === 'remove' && seg.enabled)
      removedFrames += seg.source_end_frame - seg.source_start_frame;
  }}
  const removed = removedFrames / rate;
  const total = plan.summary.source_duration_sec;
  document.getElementById('out-dur').textContent = (total - removed).toFixed(1) + '초';
  document.getElementById('removed').textContent =
    removed.toFixed(1) + '초 (' + (total ? (removed / total * 100).toFixed(1) : 0) + '%)';
}}
document.querySelectorAll('input[data-seg]').forEach(box => {{
  box.addEventListener('change', () => {{
    const seg = plan.segments.find(s => s.id === box.dataset.seg);
    if (seg) seg.enabled = box.checked;
    refresh();
  }});
}});
document.getElementById('download').addEventListener('click', () => {{
  const blob = new Blob([JSON.stringify(plan, null, 2)], {{type: 'application/json'}});
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'plan.json';
  a.click();
  URL.revokeObjectURL(a.href);
}});
</script>
</body>
</html>
"""


def write_report(plan: CutPlan, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_report(plan), encoding="utf-8")
    return path
