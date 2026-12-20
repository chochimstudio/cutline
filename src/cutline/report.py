"""Static HTML review report (single file, no server needed).

Design: near-black canvas, one accent colour ("cut line" coral), large
numbers first, card layout — patterns shared by popular developer tools
(Linear/Vercel/Raycast-style restraint) without copying any one of them.
Supports dark/light via prefers-color-scheme and a manual toggle.
"""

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
    candidates = [s for s in plan.segments if s.action == "remove"]
    enabled_count = sum(1 for s in candidates if s.enabled)

    # Timeline bar: keep = neutral, remove = accent (dimmed when disabled).
    blocks: list[str] = []
    for seg in plan.segments:
        start = seg.source_start_frame / rate
        end = seg.source_end_frame / rate
        if source_dur <= 0 or end <= start:
            continue
        left = start / source_dur * 100
        width = max((end - start) / source_dur * 100, 0.35)
        if seg.action == "remove":
            cls = "tl-cut" + ("" if seg.enabled else " off")
            title = (
                f"{REASON_LABELS.get(seg.reason, seg.reason)} "
                f"{_fmt_time(start)}–{_fmt_time(end)}"
            )
            blocks.append(
                f'<div class="{cls}" data-tl="{html.escape(seg.id)}" '
                f'style="left:{left:.3f}%;width:{width:.3f}%" '
                f'title="{html.escape(title)}"></div>'
            )
        else:
            blocks.append(
                f'<div class="tl-keep" style="left:{left:.3f}%;'
                f'width:{width:.3f}%"></div>'
            )
    ticks = "".join(
        f'<span style="left:{p}%">{_fmt_time(source_dur * p / 100)}</span>'
        for p in (0, 25, 50, 75, 100)
    )

    cards: list[str] = []
    for seg in candidates:
        start, end = seg.source_start_frame / rate, seg.source_end_frame / rate
        checked = "checked" if seg.enabled else ""
        reason = REASON_LABELS.get(seg.reason, seg.reason)
        transcript = (
            f'<p class="ctx">“{html.escape(seg.transcript)}”</p>'
            if seg.transcript
            else ""
        )
        cards.append(
            f'<article class="cut{" off" if not seg.enabled else ""}" '
            f'data-card="{html.escape(seg.id)}">'
            '<div class="cut-main">'
            f'<div class="cut-top"><span class="chip chip-{html.escape(seg.reason)}">'
            f"{html.escape(reason)}</span>"
            f'<span class="time">{_fmt_time(start)} → {_fmt_time(end)}</span>'
            f'<span class="dur">−{end - start:.2f}초</span></div>'
            f"{transcript}"
            '<div class="conf"><span>신뢰도</span>'
            f'<div class="bar"><i style="width:{seg.confidence * 100:.0f}%"></i></div>'
            f"<b>{seg.confidence:.0%}</b></div>"
            "</div>"
            '<label class="switch" aria-label="컷 적용">'
            f'<input type="checkbox" data-seg="{html.escape(seg.id)}" {checked}>'
            "<span></span></label>"
            "</article>"
        )
    warnings_html = "".join(f"<li>{html.escape(w)}</li>" for w in plan.warnings)
    transcript_html = " ".join(
        html.escape(str(w.get("text", ""))) for w in plan.words
    )
    source_name = html.escape(str(plan.source.get("path", "")).rsplit("/", 1)[-1])

    return f"""<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cutline 검수 리포트</title>
<style>
  :root {{
    --bg:#08090a; --panel:#101113; --panel-2:#16181b; --line:rgba(255,255,255,.08);
    --text:#f5f5f4; --muted:#9c9fa6; --accent:#ff4d2e; --accent-soft:rgba(255,77,46,.14);
    --keep:#3a3d42; --radius:16px;
  }}
  html[data-theme="light"] {{
    --bg:#fafafa; --panel:#ffffff; --panel-2:#f4f4f5; --line:rgba(0,0,0,.09);
    --text:#111113; --muted:#63666d; --accent-soft:rgba(255,77,46,.10); --keep:#d4d4d8;
  }}
  @media (prefers-color-scheme: light) {{
    html:not([data-theme="dark"]) {{
      --bg:#fafafa; --panel:#ffffff; --panel-2:#f4f4f5; --line:rgba(0,0,0,.09);
      --text:#111113; --muted:#63666d; --accent-soft:rgba(255,77,46,.10); --keep:#d4d4d8;
    }}
  }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:var(--bg); color:var(--text); line-height:1.55;
    font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Apple SD Gothic Neo",
      "Malgun Gothic","Noto Sans KR",sans-serif; letter-spacing:-.011em; }}
  .wrap {{ max-width:920px; margin:0 auto; padding:56px 24px 140px; }}
  header {{ display:flex; align-items:flex-start; justify-content:space-between; gap:16px; }}
  .wordmark {{ font-size:15px; font-weight:700; letter-spacing:.02em; }}
  .wordmark i {{ color:var(--accent); font-style:normal; }}
  h1 {{ font-size:clamp(30px,5vw,44px); line-height:1.12; letter-spacing:-.03em;
        margin:28px 0 12px; font-weight:700; }}
  h1 em {{ color:var(--accent); font-style:normal; }}
  .sub {{ color:var(--muted); font-size:16px; max-width:620px; margin:0; }}
  .sub code, .mono {{ font-family:ui-monospace,SFMono-Regular,Menlo,monospace; font-size:.92em; }}
  #theme {{ background:var(--panel); color:var(--muted); border:1px solid var(--line);
    border-radius:999px; padding:7px 14px; font-size:13px; cursor:pointer; flex:none; }}
  .stats {{ display:grid; grid-template-columns:repeat(4,1fr); gap:12px; margin:40px 0 12px; }}
  .stat {{ background:var(--panel); border:1px solid var(--line); border-radius:var(--radius);
    padding:20px; }}
  .stat span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
  .stat b {{ font-size:clamp(24px,4vw,34px); letter-spacing:-.03em; font-weight:700; }}
  .stat.hero b {{ color:var(--accent); }}
  .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:var(--radius);
    padding:22px; margin-top:12px; }}
  .panel h2 {{ font-size:14px; margin:0 0 16px; font-weight:600; }}
  .panel h2 span {{ color:var(--muted); font-weight:400; margin-left:8px; }}
  .timeline {{ position:relative; height:44px; border-radius:10px; overflow:hidden;
    background:var(--panel-2); }}
  .tl-keep,.tl-cut {{ position:absolute; top:0; bottom:0; }}
  .tl-keep {{ background:var(--keep); opacity:.55; }}
  .tl-cut {{ background:repeating-linear-gradient(-45deg,var(--accent) 0 6px,
    rgba(255,77,46,.55) 6px 12px); transition:opacity .2s; }}
  .tl-cut.off {{ opacity:.18; }}
  .ticks {{ position:relative; height:20px; margin-top:6px; color:var(--muted);
    font-size:11px; font-family:ui-monospace,Menlo,monospace; }}
  .ticks span {{ position:absolute; transform:translateX(-50%); }}
  .ticks span:first-child {{ transform:none; }} .ticks span:last-child {{ transform:translateX(-100%); }}
  .legend {{ display:flex; gap:18px; color:var(--muted); font-size:13px; margin-top:10px; flex-wrap:wrap; }}
  .legend i {{ display:inline-block; width:10px; height:10px; border-radius:3px; margin-right:6px; }}
  .legend .k i {{ background:var(--keep); }} .legend .c i {{ background:var(--accent); }}
  .warn {{ background:var(--accent-soft); border:1px solid var(--line); border-radius:var(--radius);
    padding:6px 22px; margin-top:12px; color:var(--text); }}
  .cuts {{ display:grid; gap:10px; margin-top:12px; }}
  .cut {{ display:flex; gap:16px; align-items:center; background:var(--panel);
    border:1px solid var(--line); border-radius:var(--radius); padding:18px 20px;
    transition:opacity .2s; }}
  .cut.off {{ opacity:.45; }}
  .cut-main {{ flex:1; min-width:0; }}
  .cut-top {{ display:flex; align-items:center; gap:10px; flex-wrap:wrap; }}
  .chip {{ font-size:12px; font-weight:600; padding:3px 9px; border-radius:999px;
    background:var(--accent-soft); color:var(--accent); }}
  .chip-filler {{ background:var(--panel-2); color:var(--muted); }}
  .time {{ font-family:ui-monospace,Menlo,monospace; font-size:14px; }}
  .dur {{ color:var(--accent); font-weight:700; font-size:14px; }}
  .ctx {{ color:var(--muted); margin:8px 0 0; font-size:14px; overflow-wrap:anywhere; }}
  .conf {{ display:flex; align-items:center; gap:10px; margin-top:12px;
    color:var(--muted); font-size:12px; }}
  .conf .bar {{ flex:1; max-width:220px; height:5px; border-radius:99px; background:var(--panel-2); }}
  .conf .bar i {{ display:block; height:100%; border-radius:99px; background:var(--accent); }}
  .conf b {{ color:var(--text); font-size:12px; }}
  .switch {{ position:relative; flex:none; cursor:pointer; }}
  .switch input {{ position:absolute; opacity:0; inset:0; cursor:pointer; }}
  .switch span {{ display:block; width:46px; height:27px; border-radius:99px;
    background:var(--panel-2); border:1px solid var(--line); transition:background .2s; }}
  .switch span::after {{ content:""; display:block; width:21px; height:21px; margin:2px;
    border-radius:50%; background:var(--muted); transition:transform .2s,background .2s; }}
  .switch input:checked + span {{ background:var(--accent); border-color:transparent; }}
  .switch input:checked + span::after {{ transform:translateX(19px); background:#fff; }}
  .switch input:focus-visible + span {{ outline:2px solid var(--accent); outline-offset:2px; }}
  .empty {{ color:var(--muted); text-align:center; padding:36px 0; }}
  details {{ margin-top:28px; color:var(--muted); }}
  summary {{ cursor:pointer; color:var(--text); font-weight:600; font-size:14px; }}
  footer {{ position:fixed; left:0; right:0; bottom:0; z-index:5;
    background:color-mix(in srgb, var(--bg) 82%, transparent); backdrop-filter:blur(14px);
    border-top:1px solid var(--line); }}
  .foot {{ max-width:920px; margin:0 auto; padding:14px 24px; display:flex;
    align-items:center; gap:16px; flex-wrap:wrap; }}
  .foot .sum {{ flex:1; min-width:200px; font-size:14px; color:var(--muted); }}
  .foot .sum b {{ color:var(--text); }}
  #download {{ background:var(--accent); color:#fff; border:0; border-radius:999px;
    padding:13px 24px; font-size:15px; font-weight:700; cursor:pointer; }}
  #download:hover {{ filter:brightness(1.08); }}
  @media (max-width:640px) {{
    .wrap {{ padding:36px 16px 160px; }}
    .stats {{ grid-template-columns:1fr 1fr; }}
    .stat {{ padding:16px; }} .panel {{ padding:16px; }}
    .cut {{ padding:16px; }} .conf .bar {{ max-width:none; }}
  }}
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div class="wordmark"><i>✂</i> Cutline</div>
    <button id="theme" type="button">테마 전환</button>
  </header>

  <h1>컷은 후보로,<br>결정은 <em>편집자</em>가.</h1>
  <p class="sub">{f'<span class="mono">{source_name}</span> · ' if source_name else ''}프리셋 <span class="mono">{html.escape(plan.preset)}</span>.
  원하지 않는 컷은 끄고, 수정된 <code>plan.json</code>을 내려받아
  <code>cutline render plan.json</code>을 실행하세요.</p>

  <section class="stats">
    <div class="stat"><span>원본 길이</span><b>{source_dur:.1f}초</b></div>
    <div class="stat"><span>예상 결과</span><b id="out-dur">{output_dur:.1f}초</b></div>
    <div class="stat hero"><span>줄어드는 시간</span><b id="removed">−{removed:.1f}초</b></div>
    <div class="stat"><span>적용 컷</span><b id="count">{enabled_count}/{len(candidates)}</b></div>
  </section>

  <section class="panel">
    <h2>타임라인<span>빨간 구간이 잘려나갑니다</span></h2>
    <div class="timeline">{''.join(blocks)}</div>
    <div class="ticks">{ticks}</div>
    <div class="legend"><span class="k"><i></i>유지</span><span class="c"><i></i>컷 후보</span></div>
  </section>

  {f'<div class="warn"><ul>{warnings_html}</ul></div>' if warnings_html else ''}

  <section class="cuts">
    {''.join(cards) if cards else '<div class="panel empty">컷 후보가 없습니다.</div>'}
  </section>

  <p class="sub" style="margin-top:20px;font-size:14px">추임새 후보는 기본으로 꺼져 있습니다.
  문맥상 의미가 있을 수 있으니 직접 확인 후 켜세요.</p>

  <details><summary>전사 전문</summary><p>{transcript_html or '(전사 없음)'}</p></details>
</div>

<footer><div class="foot">
  <div class="sum" id="foot-sum"></div>
  <button id="download" type="button">수정된 plan.json 내려받기</button>
</div></footer>

<script>
const plan = {plan_json};
const rate = plan.fps.num / plan.fps.den;
function refresh() {{
  let removedFrames = 0, enabled = 0, total = 0;
  for (const seg of plan.segments) {{
    if (seg.action !== 'remove') continue;
    total++;
    if (seg.enabled) {{ enabled++; removedFrames += seg.source_end_frame - seg.source_start_frame; }}
  }}
  const removed = removedFrames / rate;
  const source = plan.summary.source_duration_sec;
  document.getElementById('out-dur').textContent = (source - removed).toFixed(1) + '초';
  document.getElementById('removed').textContent = '−' + removed.toFixed(1) + '초';
  document.getElementById('count').textContent = enabled + '/' + total;
  document.getElementById('foot-sum').innerHTML =
    '<b>' + source.toFixed(1) + '초 → ' + (source - removed).toFixed(1) + '초</b> · ' +
    (source ? (removed / source * 100).toFixed(1) : 0) + '% 절약 · 컷 ' + enabled + '개 적용';
}}
document.querySelectorAll('input[data-seg]').forEach(box => {{
  box.addEventListener('change', () => {{
    const seg = plan.segments.find(s => s.id === box.dataset.seg);
    if (seg) seg.enabled = box.checked;
    document.querySelector('[data-card="' + box.dataset.seg + '"]')
      ?.classList.toggle('off', !box.checked);
    document.querySelector('[data-tl="' + box.dataset.seg + '"]')
      ?.classList.toggle('off', !box.checked);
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
document.getElementById('theme').addEventListener('click', () => {{
  const el = document.documentElement;
  const dark = el.dataset.theme
    ? el.dataset.theme === 'dark'
    : matchMedia('(prefers-color-scheme: dark)').matches;
  el.dataset.theme = dark ? 'light' : 'dark';
}});
refresh();
</script>
</body>
</html>
"""


def write_report(plan: CutPlan, path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render_report(plan), encoding="utf-8")
    return path
