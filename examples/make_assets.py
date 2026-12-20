"""Regenerate docs/assets in the Cutline visual style.

Style: near-black canvas (#08090a), one accent ("cut line" coral #ff4d2e),
large numbers, card layout, generous whitespace — the restraint pattern
shared by popular developer tools, applied to Cutline's own identity.

Usage: python examples/make_assets.py
Requires Pillow and a Korean font (Noto Sans CJK KR).
"""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BG = (8, 9, 10)
PANEL = (16, 17, 19)
PANEL2 = (22, 24, 27)
LINE = (38, 40, 44)
TEXT = (245, 245, 244)
MUTED = (156, 159, 166)
ACCENT = (255, 77, 46)
KEEP = (58, 61, 66)

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"
FONT_B = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
OUT = Path(__file__).resolve().parent.parent / "docs" / "assets"

# Synthetic demo: 20s clip, silence gaps that Cutline removes (5.1s total).
CUTS = [(4.0, 6.2), (9.5, 11.4), (15.0, 16.0)]


def font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(FONT_B if bold else FONT, size)


def rr(d: ImageDraw.ImageDraw, box, radius, **kw) -> None:
    d.rounded_rectangle(box, radius=radius, **kw)


def wordmark(d, x, y, size=26) -> None:
    d.text((x, y), "✂", font=font(size, True), fill=ACCENT)
    d.text((x + size + 8, y), "Cutline", font=font(size, True), fill=TEXT)


def timeline(d, x, y, w, h, progress=1.0, collapse=0.0) -> None:
    """Keep = neutral blocks, cuts = accent hatch; collapse squeezes cuts."""
    rr(d, (x, y, x + w, y + h), 12, fill=PANEL2)
    total = 20.0 - 5.1 * collapse
    cursor = x
    pos = 0.0
    spans = []
    for cs, ce in CUTS:
        spans.append((pos, cs, False))
        spans.append((cs, ce, True))
        pos = ce
    spans.append((pos, 20.0, False))
    for s, e, is_cut in spans:
        dur = (e - s) * (1 - collapse) if is_cut else (e - s)
        seg_w = w * dur / total
        if seg_w > 2:
            if is_cut:
                layer = Image.new("RGBA", (int(seg_w) + 2, h + 2), ACCENT + (255,))
                ld = ImageDraw.Draw(layer)
                for hx in range(-h, int(seg_w) + h, 14):
                    ld.line([(hx, h), (hx + h, 0)], fill=(190, 45, 25, 255), width=5)
                mask = Image.new("L", layer.size, 0)
                ImageDraw.Draw(mask).rounded_rectangle(
                    (0, 0, layer.width - 1, layer.height - 1), radius=6, fill=255)
                d._image.paste(layer, (int(cursor), y), mask)
            else:
                rr(d, (cursor, y, cursor + seg_w, y + h), 6, fill=KEEP)
        cursor += seg_w
    if progress < 1.0:
        px = x + w * progress
        d.line([(px, y - 8), (px, y + h + 8)], fill=TEXT, width=3)


def stat_card(d, x, y, w, label, value, accent=False) -> None:
    rr(d, (x, y, x + w, y + 118), 16, fill=PANEL, outline=LINE, width=1)
    d.text((x + 22, y + 18), label, font=font(19), fill=MUTED)
    d.text((x + 22, y + 48), value, font=font(42, True),
           fill=ACCENT if accent else TEXT)


def report_preview() -> Image.Image:
    img = Image.new("RGB", (1200, 760), BG)
    d = ImageDraw.Draw(img)
    wordmark(d, 64, 48)
    d.text((64, 116), "컷은 후보로,", font=font(52, True), fill=TEXT)
    d.text((64, 182), "결정은 ", font=font(52, True), fill=TEXT)
    w = d.textlength("결정은 ", font=font(52, True))
    d.text((64 + w, 182), "편집자", font=font(52, True), fill=ACCENT)
    w2 = d.textlength("편집자", font=font(52, True))
    d.text((64 + w + w2, 182), "가.", font=font(52, True), fill=TEXT)
    cards = [("원본 길이", "20.0초", False), ("예상 결과", "14.9초", False),
             ("줄어드는 시간", "−5.1초", True), ("적용 컷", "3/3", False)]
    for i, (label, value, acc) in enumerate(cards):
        stat_card(d, 64 + i * 272, 286, 256, label, value, acc)
    rr(d, (64, 428, 1136, 576), 16, fill=PANEL, outline=LINE, width=1)
    d.text((88, 450), "타임라인", font=font(20, True), fill=TEXT)
    d.text((176, 452), "빨간 구간이 잘려나갑니다", font=font(18), fill=MUTED)
    timeline(d, 88, 492, 1024, 48)
    d.text((88, 620), "무음  00:04.00 → 00:06.20", font=font(20), fill=MUTED)
    d.text((880, 620), "신뢰도 95%", font=font(20), fill=MUTED)
    rr(d, (64, 664, 1136, 664 + 1), 1, fill=LINE)
    d.text((64, 684), "20.0초 → 14.9초 · 25.5% 절약", font=font(20, True), fill=TEXT)
    rr(d, (830, 672, 1136, 728), 28, fill=ACCENT)
    label = "plan.json 내려받기"
    tw = d.textlength(label, font=font(20, True))
    d.text((830 + (306 - tw) / 2, 686), label, font=font(20, True), fill=(255, 255, 255))
    return img


def social_preview() -> Image.Image:
    img = Image.new("RGB", (1280, 640), BG)
    d = ImageDraw.Draw(img)
    wordmark(d, 80, 72, 30)
    d.text((80, 168), "한국어 말하기 영상의", font=font(64, True), fill=TEXT)
    d.text((80, 248), "검수 가능한 러프컷", font=font(64, True), fill=TEXT)
    d.text((80, 348), "무음·추임새 후보에 이유와 신뢰도를 붙여, 편집자가 승인합니다.",
           font=font(26), fill=MUTED)
    timeline(d, 80, 448, 1120, 56)
    d.text((80, 540), "20.0초 → 14.9초", font=font(30, True), fill=ACCENT)
    d.text((420, 546), "로컬 실행 · MIT · github.com/chochimstudio/cutline",
           font=font(22), fill=MUTED)
    return img


def demo_gif() -> list[Image.Image]:
    frames: list[Image.Image] = []
    W, H = 900, 506
    # Phase 1: playhead scans. Phase 2: cuts collapse. Phase 3: hold result.
    steps = [("scan", i / 14) for i in range(15)] + \
            [("collapse", i / 10) for i in range(11)] + \
            [("hold", 1.0)] * 8
    for phase, t in steps:
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        wordmark(d, 48, 40, 24)
        if phase == "scan":
            title, sub = "무음 구간을 찾고 있어요", "컷 후보에 이유와 신뢰도를 붙입니다"
            collapse, progress = 0.0, t
            shown = 20.0
        elif phase == "collapse":
            title, sub = "승인한 컷만 적용", "추임새는 후보로만, 자동 삭제하지 않아요"
            collapse, progress = t, 1.0
            shown = 20.0 - 5.1 * t
        else:
            title, sub = "러프컷 완성", "Premiere · Resolve 타임라인으로 내보내기"
            collapse, progress = 1.0, 1.0
            shown = 14.9
        d.text((48, 104), title, font=font(40, True), fill=TEXT)
        d.text((48, 162), sub, font=font(21), fill=MUTED)
        timeline(d, 48, 248, W - 96, 64, progress=progress, collapse=collapse)
        d.text((48, 352), f"{shown:.1f}초", font=font(54, True),
               fill=ACCENT if phase != "scan" else TEXT)
        if phase != "scan":
            d.text((48, 428), "−5.1초 · 25% 절약", font=font(22, True), fill=MUTED)
        frames.append(img)
    return frames


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    report_preview().save(OUT / "report-preview.png")
    social_preview().save(OUT / "social-preview.png")
    frames = demo_gif()
    frames[0].save(OUT / "demo.gif", save_all=True, append_images=frames[1:],
                   duration=110, loop=0, optimize=True)
    print(f"assets written to {OUT}")


if __name__ == "__main__":
    main()
