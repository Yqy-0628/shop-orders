# -*- coding: utf-8 -*-
"""画三张图：记录→建议 / 数据怎么存 / 一天怎么用。

风格：暖米色纸、单线手绘插画、宋体标题 + 拉丁小字、陶土色细线，
正文一律写人话，专业词只留小号英文注在角落。
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
OUT.mkdir(exist_ok=True)

BG = (246, 237, 224)
PAPER = (252, 247, 238)
PAPER2 = (243, 232, 216)
NOTE = (250, 240, 222)
INK = (58, 43, 32)
DEEP = (92, 66, 49)
MUTED = (137, 115, 92)
SOFT = (188, 166, 140)
LINE = (156, 132, 106)
CLAY = (176, 122, 88)
ACCENT = (158, 70, 46)
WHITE = (255, 253, 248)

F_SERIF = "C:/Windows/Fonts/STSONG.TTF"
F_HAND = "C:/Windows/Fonts/STKAITI.TTF"
F_LAT = "C:/Windows/Fonts/georgia.ttf"
F_LAT_I = "C:/Windows/Fonts/georgiai.ttf"

S = 2


def f(path, size):
    return ImageFont.truetype(path, int(size * S))


def tw(d, s, ft):
    b = d.textbbox((0, 0), s, font=ft)
    return (b[2] - b[0]) / S, (b[3] - b[1]) / S


def text(d, xy, s, ft, fill, spacing=0, anchor="la"):
    x, y = xy[0] * S, xy[1] * S
    if spacing:
        for ch in s:
            d.text((x, y), ch, font=ft, fill=fill, anchor="la")
            x += d.textlength(ch, font=ft) + spacing * S
        return
    d.text((x, y), s, font=ft, fill=fill, anchor=anchor)


def center(d, box, s, ft, fill):
    x0, y0, x1, y1 = [v * S for v in box]
    w, h = tw(d, s, ft)
    d.text(((x0 + x1) / 2, (y0 + y1) / 2 - h / 2 - 2 * S), s, font=ft, fill=fill,
           anchor="ma")


# ---------------------------------------------------------------- 纸
def paper(w, h, seed=0):
    img = Image.new("RGB", (w * S, h * S), BG)
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    for _ in range(int(w * h / 900)):
        x = rnd.uniform(0, w * S)
        y = rnd.uniform(0, h * S)
        ln = rnd.uniform(2, 7) * S
        d.line([(x, y), (x + ln, y)], fill=(242, 232, 217), width=S)
    vig = Image.new("L", (w * S, h * S), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle((0, 0, w * S - 1, h * S - 1), outline=255, width=10 * S)
    tint = Image.new("RGB", (w * S, h * S), (232, 219, 199))
    img = Image.composite(tint, img, vig.point(lambda p: int(p * 0.35)))
    return img, ImageDraw.Draw(img)


def frame(d, w, h):
    d.rectangle((26 * S, 26 * S, (w - 26) * S, (h - 26) * S),
                outline=(224, 208, 185), width=1 * S)


def squiggle(d, x, y, w, color=CLAY, amp=2.2):
    """手画的下划线。"""
    pts = []
    n = max(8, int(w // 4))
    for i in range(n + 1):
        t = i / n
        pts.append(((x + w * t) * S, (y + amp * math.sin(t * 9)) * S))
    d.line(pts, fill=color, width=int(1.2 * S))


# ---------------------------------------------------------------- 线描小图标
def ic_loaf(d, cx, cy, s=1.0, c=CLAY):
    w, h = 33 * s, 26 * s
    d.arc(((cx - w) * S, (cy - h * 1.2) * S, (cx + w) * S, (cy + h * 1.4) * S),
          180, 360, fill=c, width=int(1.5 * S))
    d.line([((cx - w) * S, (cy + h * 0.2) * S), ((cx + w) * S, (cy + h * 0.2) * S)],
           fill=c, width=int(1.5 * S))
    for k in (-0.4, 0, 0.4):
        d.line([((cx + k * w - 4 * s) * S, (cy + h * 0.05) * S),
                ((cx + k * w + 4 * s) * S, (cy - h * 0.5) * S)],
               fill=c, width=int(1.2 * S))


def ic_croissant(d, cx, cy, s=1.0, c=CLAY):
    w, h = 32 * s, 18 * s
    d.arc(((cx - w) * S, (cy - h) * S, (cx + w) * S, (cy + h) * S), 195, 345,
          fill=c, width=int(1.5 * S))
    d.arc(((cx - w * 0.55) * S, (cy - h * 1.25) * S, (cx + w * 0.55) * S,
           (cy + h * 0.55) * S), 205, 335, fill=c, width=int(1.2 * S))
    d.line([((cx - w) * S, (cy + h * 0.55) * S), ((cx + w) * S, (cy + h * 0.55) * S)],
           fill=(206, 188, 164), width=int(1 * S))


def ic_cup(d, cx, cy, s=1.0, c=CLAY):
    w, h = 18 * s, 22 * s
    d.line([((cx - w) * S, (cy - h) * S), ((cx - w * 0.8) * S, (cy + h) * S)],
           fill=c, width=int(1.5 * S))
    d.line([((cx + w) * S, (cy - h) * S), ((cx + w * 0.8) * S, (cy + h) * S)],
           fill=c, width=int(1.5 * S))
    d.line([((cx - w * 0.82) * S, (cy + h) * S), ((cx + w * 0.82) * S, (cy + h) * S)],
           fill=c, width=int(1.5 * S))
    d.arc(((cx + w * 0.5) * S, (cy - h * 0.6) * S, (cx + w * 1.9) * S,
           (cy + h * 0.5) * S), 270, 90, fill=c, width=int(1.4 * S))
    for k in (-0.4, 0.3):
        d.arc(((cx + k * w) * S, (cy - h * 1.7) * S, (cx + (k + 0.35) * w) * S,
               (cy - h * 0.8) * S), 200, 340, fill=(200, 180, 156), width=int(1 * S))


def ic_box(d, cx, cy, s=1.0, c=CLAY):
    w, h = 24 * s, 18 * s
    d.polygon([((cx - w) * S, (cy - h * 0.5) * S), ((cx + w * 0.55) * S,
               (cy - h * 0.5) * S), ((cx + w) * S, (cy + h) * S), ((cx - w * 0.55) * S,
               (cy + h) * S)], outline=c)
    d.polygon([((cx - w) * S, (cy - h * 0.5) * S), ((cx - w * 0.55) * S,
               (cy - h * 1.2) * S), ((cx + w * 0.95) * S, (cy - h * 1.2) * S),
               ((cx + w * 0.55) * S, (cy - h * 0.5) * S)], outline=c)
    d.line([((cx - w * 0.55) * S, (cy - h * 1.2) * S), ((cx - w * 0.55) * S,
           (cy + h) * S)], fill=c, width=int(1.2 * S))
    d.line([((cx - w * 0.2) * S, (cy - h * 1.05) * S), ((cx + w * 0.3) * S,
           (cy - h * 0.5) * S)], fill=(206, 188, 164), width=int(1 * S))


def ic_stack(d, cx, cy, s=1.0, c=CLAY):
    w, h = 23 * s, 13 * s
    tones = ((214, 194, 170), (198, 176, 152), c)
    for k in (2, 1, 0):
        off = k * 6 * s
        d.rectangle(((cx - w) * S, (cy - h + off) * S, (cx + w) * S,
                     (cy + h * 0.55 + off) * S), outline=tones[2 - k], width=int(1.2 * S))
    for k in (-0.3, 0.08, 0.46):
        d.line([((cx - w * 0.75) * S, (cy + h * 0.2 + k * 14 * s) * S),
                ((cx + w * 0.35) * S, (cy + h * 0.2 + k * 14 * s) * S)],
               fill=(206, 188, 164), width=int(1 * S))


def ic_ruler(d, cx, cy, s=1.0, c=CLAY):
    w = 28 * s
    d.line([((cx - w) * S, (cy) * S), ((cx + w) * S, (cy) * S)], fill=c, width=int(1.5 * S))
    for i in range(6):
        x = cx - w + i * (2 * w / 5)
        hh = 9 * s if i % 2 == 0 else 5 * s
        d.line([(x * S, (cy - hh) * S), (x * S, (cy + 2 * s) * S)], fill=c,
               width=int(1.2 * S))
    d.line([((cx - w) * S, (cy - 12 * s) * S), ((cx + w) * S, (cy - 12 * s) * S)],
           fill=(214, 194, 170), width=int(1 * S))


def ic_bubble(d, cx, cy, s=1.0, c=CLAY):
    w, h = 26 * s, 16 * s
    d.rounded_rectangle(((cx - w) * S, (cy - h) * S, (cx + w) * S, (cy + h * 0.7) * S),
                        radius=8 * s * S, outline=c, width=int(1.3 * S))
    d.polygon([((cx - w * 0.35) * S, (cy + h * 0.7) * S), ((cx - w * 0.15) * S,
               (cy + h * 1.55) * S), ((cx + w * 0.05) * S, (cy + h * 0.7) * S)],
              outline=c)
    for k in (-0.35, 0.05, 0.45):
        d.line([((cx + k * w) * S, (cy - h * 0.35) * S), ((cx + k * w + 8 * s) * S,
               (cy - h * 0.35) * S)], fill=(206, 188, 164), width=int(1 * S))


def ic_tag(d, cx, cy, s=1.0, c=CLAY):
    w, h = 26 * s, 16 * s
    d.polygon([((cx - w) * S, (cy - h * 0.6) * S), ((cx + w * 0.55) * S, (cy - h * 0.6) * S),
               ((cx + w) * S, (cy) * S), ((cx + w * 0.55) * S, (cy + h * 0.6) * S),
               ((cx - w) * S, (cy + h * 0.6) * S)], outline=c)
    d.ellipse(((cx - w * 0.8) * S, (cy - 2.5 * s) * S, (cx - w * 0.55) * S,
               (cy + 2.5 * s) * S), outline=c)
    d.arc(((cx + w * 0.6) * S, (cy - h * 1.3) * S, (cx + w * 1.5) * S,
           (cy + h * 0.4) * S), 300, 120, fill=(206, 188, 164), width=int(1 * S))


def ic_chart(d, cx, cy, s=1.0, c=CLAY):
    w, h = 24 * s, 18 * s
    d.line([((cx - w) * S, (cy - h) * S), ((cx - w) * S, (cy + h) * S)], fill=c,
           width=int(1.4 * S))
    d.line([((cx - w) * S, (cy + h) * S), ((cx + w) * S, (cy + h) * S)], fill=c,
           width=int(1.4 * S))
    for i, hh in enumerate((0.55, 0.95, 1.5)):
        x = cx - w * 0.6 + i * w * 0.6
        d.line([(x * S, (cy + h) * S), (x * S, (cy + h - hh * h) * S)],
               fill=(206, 160, 130), width=int(6 * s * S))


def ic_clock(d, cx, cy, s=1.0, c=CLAY):
    r = 18 * s
    d.ellipse(((cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S),
              outline=c, width=int(1.5 * S))
    d.line([((cx) * S, (cy) * S), ((cx) * S, (cy - r * 0.7) * S)], fill=c, width=int(1.4 * S))
    d.line([((cx) * S, (cy) * S), ((cx + r * 0.55) * S, (cy + r * 0.25) * S)], fill=c,
           width=int(1.4 * S))
    for k in range(4):
        a = math.pi / 2 * k
        d.line([((cx + r * 0.86 * math.cos(a)) * S, (cy + r * 0.86 * math.sin(a)) * S),
                ((cx + r * 1.02 * math.cos(a)) * S, (cy + r * 1.02 * math.sin(a)) * S)],
               fill=(206, 188, 164), width=int(1 * S))


def ic_basket(d, cx, cy, s=1.0, c=CLAY):
    w, h = 24 * s, 15 * s
    d.polygon([((cx - w) * S, (cy - h) * S), ((cx + w) * S, (cy - h) * S),
               ((cx + w * 0.75) * S, (cy + h) * S), ((cx - w * 0.75) * S,
               (cy + h) * S)], outline=c)
    d.arc(((cx - w * 0.55) * S, (cy - h * 2.1) * S, (cx + w * 0.55) * S,
           (cy - h * 0.9) * S), 180, 360, fill=c, width=int(1.4 * S))
    for k in (-0.5, 0, 0.5):
        d.line([((cx + k * w * 0.5) * S, (cy - h) * S), ((cx + k * w * 0.55) * S,
               (cy + h) * S)], fill=(206, 188, 164), width=int(1 * S))


def ic_receipt(d, cx, cy, s=1.0, c=CLAY):
    w, h = 20 * s, 26 * s
    d.line([((cx - w) * S, (cy - h) * S), ((cx + w) * S, (cy - h) * S)], fill=c,
           width=int(1.4 * S))
    d.line([((cx - w) * S, (cy - h) * S), ((cx - w) * S, (cy + h * 0.8) * S)], fill=c,
           width=int(1.4 * S))
    d.line([((cx + w) * S, (cy - h) * S), ((cx + w) * S, (cy + h * 0.8) * S)], fill=c,
           width=int(1.4 * S))
    pts = [(cx - w, cy + h * 0.8)]
    for i in range(4):
        pts.append((cx - w + w * 0.5 * (i + 0.5), cy + h * 1.05))
        pts.append((cx - w + w * 0.5 * (i + 1), cy + h * 0.8))
    d.line([(p[0] * S, p[1] * S) for p in pts], fill=c, width=int(1.3 * S))
    for k in (-0.3, 0.2, 0.6):
        d.line([((cx - w * 0.6) * S, (cy + k * h) * S), ((cx + w * 0.6) * S,
               (cy + k * h) * S)], fill=(200, 180, 156), width=int(1 * S))


def ic_scales(d, cx, cy, s=1.0, c=CLAY):
    w, h = 26 * s, 20 * s
    d.line([((cx) * S, (cy - h) * S), ((cx) * S, (cy + h) * S)], fill=c, width=int(1.5 * S))
    d.line([((cx - w) * S, (cy - h * 0.55) * S), ((cx + w) * S, (cy - h * 0.55) * S)],
           fill=c, width=int(1.5 * S))
    for k in (-1, 1):
        d.arc(((cx + k * w * 0.75 - 11 * s) * S, (cy - h * 0.25) * S,
               (cx + k * w * 0.75 + 11 * s) * S, (cy + h * 0.55) * S), 0, 160, fill=c,
              width=int(1.3 * S))
        d.line([((cx + k * w * 0.75) * S, (cy - h * 0.55) * S),
                ((cx + k * w * 0.75) * S, (cy + h * 0.05) * S)], fill=c, width=int(1.1 * S))
    d.line([((cx - w * 0.7) * S, (cy + h) * S), ((cx + w * 0.7) * S, (cy + h) * S)],
           fill=c, width=int(1.3 * S))


def ic_check(d, cx, cy, s=1.0, c=CLAY):
    w, h = 22 * s, 26 * s
    d.line([((cx - w) * S, (cy - h) * S), ((cx - w) * S, (cy + h) * S)], fill=c,
           width=int(1.3 * S))
    d.line([((cx - w) * S, (cy - h) * S), ((cx + w) * S, (cy - h * 0.92) * S)], fill=c,
           width=int(1.3 * S))
    for i in range(3):
        y = cy - h * 0.55 + i * h * 0.45
        d.line([((cx - w * 0.7) * S, y * S), ((cx - w * 0.3) * S, y * S)],
               fill=(206, 188, 164), width=int(1.1 * S))
        d.line([((cx + w * 0.2) * S, y * S), ((cx + w * 0.8) * S, y * S)],
               fill=(206, 188, 164), width=int(1.1 * S))
    d.line([((cx - w * 0.72) * S, (cy + h * 0.55) * S), ((cx - w * 0.45) * S,
           (cy + h * 0.75) * S)], fill=ACCENT, width=int(1.6 * S))
    d.line([((cx - w * 0.45) * S, (cy + h * 0.75) * S), ((cx + w * 0.18) * S,
           (cy + h * 0.2) * S)], fill=ACCENT, width=int(1.6 * S))


def ic_truck(d, cx, cy, s=1.0, c=CLAY):
    w, h = 28 * s, 14 * s
    d.rectangle(((cx - w) * S, (cy - h) * S, (cx + w * 0.15) * S, (cy + h) * S),
                outline=c, width=int(1.4 * S))
    d.polygon([((cx + w * 0.15) * S, (cy - h * 0.6) * S), ((cx + w * 0.8) * S,
               (cy - h * 0.6) * S), ((cx + w) * S, (cy + h) * S), ((cx + w * 0.15) * S,
               (cy + h) * S)], outline=c)
    for k in (-0.45, 0.65):
        r = 5 * s
        d.ellipse(((cx + k * w - r) * S, (cy + h - r) * S, (cx + k * w + r) * S,
                   (cy + h + r) * S), outline=c, width=int(1.2 * S))


def ic_shelf(d, cx, cy, s=1.0, c=CLAY):
    w, h = 30 * s, 22 * s
    d.line([((cx - w) * S, (cy - h) * S), ((cx + w) * S, (cy - h) * S)], fill=c,
           width=int(1.4 * S))
    d.line([((cx - w) * S, (cy + h * 0.1) * S), ((cx + w) * S, (cy + h * 0.1) * S)],
           fill=c, width=int(1.4 * S))
    d.line([((cx - w) * S, (cy - h) * S), ((cx - w) * S, (cy + h) * S)], fill=(206, 188, 164),
           width=int(1 * S))
    d.line([((cx + w) * S, (cy - h) * S), ((cx + w) * S, (cy + h) * S)], fill=(206, 188, 164),
           width=int(1 * S))
    ic_loaf(d, cx - w * 0.55, cy - h * 0.45, 0.42, c)
    ic_cup(d, cx + w * 0.1, cy - h * 0.4, 0.42, c)
    ic_box(d, cx + w * 0.6, cy - h * 0.35, 0.4, c)


def ic_person(d, cx, cy, s=1.0, c=CLAY, owner=False):
    r = 9 * s
    d.ellipse(((cx - r) * S, (cy - 26 * s) * S, (cx + r) * S, (cy - 8 * s) * S),
              outline=c, width=int(1.3 * S))
    d.arc(((cx - 18 * s) * S, (cy - 10 * s) * S, (cx + 18 * s) * S, (cy + 32 * s) * S),
          200, 340, fill=c, width=int(1.3 * S))
    if owner:
        d.line([((cx - 12 * s) * S, (cy + 12 * s) * S), ((cx + 12 * s) * S,
               (cy + 12 * s) * S)], fill=(206, 188, 164), width=int(1 * S))
    else:
        d.arc(((cx - r * 1.2) * S, (cy - 30 * s) * S, (cx + r * 1.2) * S,
               (cy - 14 * s) * S), 200, 340, fill=(206, 160, 130), width=int(1.1 * S))


ICONS = dict(loaf=ic_loaf, croissant=ic_croissant, cup=ic_cup, box=ic_box, tag=ic_tag,
             chart=ic_chart, clock=ic_clock, basket=ic_basket, receipt=ic_receipt,
             scales=ic_scales, check=ic_check, truck=ic_truck, shelf=ic_shelf,
             person=ic_person, stack=ic_stack, ruler=ic_ruler, bubble=ic_bubble)


# ---------------------------------------------------------------- 元件
def card(d, xy, fill=PAPER, outline=LINE, r=14, w=1.4, icon=None, tilt=0):
    """双线边框，像印上去的手绘卡。"""
    x0, y0, x1, y1 = [v * S for v in xy]
    d.rounded_rectangle((x0 + 2 * S, y0 + 3 * S, x1 + 2 * S, y1 + 3 * S),
                        radius=r * S, fill=(238, 227, 210))
    d.rounded_rectangle((x0, y0, x1, y1), radius=r * S, fill=fill,
                        outline=outline, width=int(w * S))
    d.rounded_rectangle((x0 + 1.2 * S, y0 + 1.2 * S, x1 - 1.2 * S, y1 - 1.2 * S),
                        radius=r * S, outline=(226, 210, 188), width=int(0.8 * S))
    if icon:
        ICONS[icon](d, xy[2] - 44, xy[1] + 44, 0.94, CLAY)


def pill(d, xy, s, ft, fill, fg, pad=12):
    x0, y0, _, y1 = xy
    w, h = tw(d, s, ft)
    x1 = x0 + w + pad * 2
    d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=(y1 - y0) / 2 * S,
                        fill=fill)
    text(d, (x0 + pad, y0 + (y1 - y0) / 2 - h / 2 - 1), s, ft, fg)
    return x1


def note(d, x, y, w, lines, tilt=0):
    """贴纸式手写注脚：淡黄底 + 楷体。"""
    h = 22 * len(lines) + 18
    d.rounded_rectangle(((x + 2) * S, (y + 3) * S, (x + w + 2) * S, (y + h + 3) * S),
                        radius=4 * S, fill=(232, 220, 200))
    d.rounded_rectangle((x * S, y * S, (x + w) * S, (y + h) * S), radius=4 * S,
                        fill=NOTE, outline=(214, 194, 166), width=int(1 * S))
    fh = f(F_HAND, 14)
    for i, ln in enumerate(lines):
        text(d, (x + 14, y + 10 + i * 22), ln, fh, DEEP)


def curve(d, p1, p2, bend=0.0, color=CLAY, w=2.5, head=11, dash=False):
    (x1, y1), (x2, y2) = p1, p2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / n * bend, my + dx / n * bend
    pts = []
    steps = 40
    for i in range(steps + 1):
        t = i / steps
        j = 0.9 * math.sin(t * math.pi * 3 + x1 * 0.05)
        x = (1 - t) ** 2 * x1 + 2 * (1 - t) * t * cx + t ** 2 * x2
        y = (1 - t) ** 2 * y1 + 2 * (1 - t) * t * cy + t ** 2 * y2 + j
        pts.append((x * S, y * S))
    if dash:
        for i in range(0, len(pts) - 1, 2):
            d.line([pts[i], pts[i + 1]], fill=color, width=int(w * S))
    else:
        d.line(pts, fill=color, width=int(w * S))
    ang = math.atan2(y2 - cy, x2 - cx)
    for s in (0.42, -0.42):
        d.line([(x2 * S, y2 * S), ((x2 - head * math.cos(ang - s)) * S,
               (y2 - head * math.sin(ang - s)) * S)], fill=color, width=int(w * S))


def poly(d, pts, color=CLAY, w=2, dash=False, head=False):
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        if dash:
            ln = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(1, int(ln // 10))
            for k in range(n):
                if k % 2:
                    continue
                t0, t1 = k / n, min(1, (k + 1) / n)
                d.line([((a[0] + (b[0] - a[0]) * t0) * S, (a[1] + (b[1] - a[1]) * t0) * S),
                        ((a[0] + (b[0] - a[0]) * t1) * S, (a[1] + (b[1] - a[1]) * t1) * S)],
                       fill=color, width=int(w * S))
        else:
            d.line([(a[0] * S, a[1] * S), (b[0] * S, b[1] * S)], fill=color,
                   width=int(w * S))
    if head:
        a, b = pts[-2], pts[-1]
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        for s in (0.45, -0.45):
            d.line([(b[0] * S, b[1] * S),
                    ((b[0] - 10 * math.cos(ang - s)) * S,
                     (b[1] - 10 * math.sin(ang - s)) * S)],
                   fill=color, width=int(w * S))


def head(d, w, kicker, title, sub, icon=None):
    text(d, (70, 50), kicker, f(F_LAT, 10.5), MUTED, spacing=2.4)
    text(d, (68, 74), title, f(F_SERIF, 44), INK)
    text(d, (70, 138), sub, f(F_SERIF, 18), MUTED)
    if icon:
        cx, cy = w - 208, 96
        d.ellipse(((cx - 62) * S, (cy - 62) * S, (cx + 62) * S, (cy + 62) * S),
                  fill=PAPER2, outline=(216, 198, 174), width=int(1.2 * S))
        ICONS[icon](d, cx, cy, 1.5, CLAY)
    for i, c in enumerate(((232, 214, 190), (176, 122, 88), (92, 66, 49))):
        cx = w - 120 + i * 26
        d.ellipse((cx * S, 58 * S, (cx + 12) * S, 70 * S), fill=c)
    d.line([(70 * S, 186 * S), ((w - 70) * S, 186 * S)], fill=(206, 188, 164),
           width=1 * S)
    squiggle(d, 72, 190, 300, (214, 196, 172))


def foot(d, w, h, page, left="该订多少　短保小店订货决策系统"):
    d.line([(70 * S, (h - 84) * S), ((w - 70) * S, (h - 84) * S)],
           fill=(206, 188, 164), width=1 * S)
    text(d, (70, h - 66), left, f(F_SERIF, 13), MUTED)
    text(d, (w - 70 - 60, h - 66), page, f(F_LAT_I, 13), MUTED)


# ================================================================ 01 记录→建议
def draw_ipo():
    W, H = 1680, 1290
    img, d = paper(W, H, seed=7)
    frame(d, W, H)
    head(d, W, "01  /  FROM RECORDS TO ORDERS",
         "记录怎么变成明天的订货建议", "左：每天记进来的　中：系统算的　右：屏幕上能看到的　小字是它落在哪一页",
         icon="loaf")
    foot(d, W, H, "01 — IPO")

    COLW, GAP = 470, 45
    xs = [70, 70 + COLW + GAP, 70 + 2 * (COLW + GAP)]
    TOP, HEADH, CH, CG = 232, 84, 122, 16

    cols = [
        dict(cn="每天记进来的", en="INPUT", note="五个入口，都是店员顺手做的",
             tag="店员", items=[
                 ("商品清单", ["有哪些货、进价售价", "保质期、谁供货"], "stack", "设置"),
                 ("扫码收银", ["扫码开单、改件数", "临期按折价卖"], "receipt", "收银"),
                 ("卖光与询价", ["卖光点一下；有人想买", "没货就点 ＋1"], "basket", "收银"),
                 ("到货 / 报损 / 盘点", ["货到点收、坏货记损", "月底点一次货"], "box", "收银"),
                 ("历史流水", ["老账一次性导进来", "只为了试算和看趋势"], "stack", "设置"),
             ]),
        dict(cn="系统在背后算的", en="PROCESS", note="打开页面时就算完，不用等",
             tag="系统", items=[
                 ("补回被卖光压住的需求", ["卖光后的时段按平时速度估", "再和询价件数取较大值"], "clock", "自动"),
                 ("估明天大概卖多少", ["看过去每个星期几卖多少", "再看近两周是涨是跌"], "chart", "自动"),
                 ("给一个范围，不只一个数", ["从历史误差里找上下限", "九成日子会落在里面"], "ruler", "自动"),
                 ("算最优订货量", ["少订少赚、多订报废", "两头折成钱，取总损失最小"], "scales", "自动"),
                 ("给三档 + 新品参考", ["省一点 / 按预测 / 宽一点", "新品没历史，用同类中位顶两周"], "check", "自动"),
             ]),
        dict(cn="屏幕上能看到的", en="OUTPUT", note="每个框都能在页面上点到",
             tag="你", items=[
                 ("今日账与待办", ["进了多少、卖了多少、剩多少", "哪几件事等你拍板"], "check", "今日"),
                 ("订货建议", ["三档 + 最优量，可手改", "就长在今日页里"], "scales", "今日"),
                 ("进货单 / 排产单", ["外购按供货商分单", "自制出后厨排产单"], "truck", "今日"),
                 ("标签工作单", ["加款、改价、改枚数", "一键出 PDF"], "tag", "标签"),
                 ("经营数据", ["单品营收、损耗、代价", "还有预测准不准"], "chart", "经营数据"),
             ]),
    ]

    f_title = f(F_SERIF, 30)
    f_item = f(F_SERIF, 20)
    f_sub = f(F_SERIF, 13.5)
    f_tag = f(F_SERIF, 12)
    f_en = f(F_LAT, 12)

    for c, x in zip(cols, xs):
        d.line([(x * S, TOP * S), ((x + 34) * S, TOP * S)], fill=CLAY, width=3 * S)
        text(d, (x, TOP + 10), c["cn"], f_title, INK)
        tw_cn, _ = tw(d, c["cn"], f_title)
        text(d, (x + tw_cn + 16, TOP + 20), c["en"], f_en, CLAY, spacing=2.2)
        text(d, (x, TOP + 58), c["note"], f(F_SERIF, 14), MUTED)
        pill(d, (x + COLW - 74, TOP + 6, 0, TOP + 30), c["tag"], f_tag, PAPER2, DEEP)

        for j, (t, subs, icon, page) in enumerate(c["items"]):
            by = TOP + HEADH + j * (CH + CG)
            card(d, (x, by, x + COLW, by + CH), icon=icon)
            text(d, (x + 22, by + 16), t, f_item, INK)
            for k, s in enumerate(subs):
                text(d, (x + 22, by + 52 + k * 22), s, f_sub, MUTED)
            text(d, (x + COLW - 22, by + 96), page, f(F_SERIF, 11.5), CLAY, anchor="ra")

    for x in (xs[0] + COLW + 6, xs[1] + COLW + 6):
        my = TOP + HEADH + 2 * (CH + CG) + CH / 2
        curve(d, (x, my), (x + GAP - 14, my), bend=-8, color=CLAY, w=2.2, head=9)

    base_y = TOP + HEADH + 5 * (CH + CG) + 8
    card(d, (70, base_y, W - 70, base_y + 96), fill=PAPER2, outline=SOFT)
    text(d, (92, base_y + 16), "数据库里的原始记录", f(F_SERIF, 18), INK)
    tables = ["销售流水 sales", "卖光记录 stockout_mark", "询价记录 lost_sale",
              "库存流水 stock_move", "订货决策 decision_log", "标签打印 label_print"]
    for i, t in enumerate(tables):
        x = 92 + (i % 3) * 500
        y = base_y + 48 + (i // 3) * 26
        d.ellipse((x * S, (y + 5) * S, (x + 5) * S, (y + 10) * S), fill=CLAY)
        text(d, (x + 12, y), t, f(F_SERIF, 13), DEEP)
    text(d, (W - 96, base_y + 20),
         "订了多少 → 卖了多少 → 回到明天的估算", f(F_HAND, 17), ACCENT, anchor="ra")

    note(d, 70, H - 158, 470,
         ["看这张图的口诀：上面记的越准，", "下面算的越敢用；框里没有虚的模块。"])
    note(d, 560, H - 158, 520,
         ["「补需求」是把卖光后没卖出去的补回来，", "不然系统会以为这款本来就只卖这么多。"])
    text(d, (1100, H - 146), "每个框都对应一段真代码，\n不是设想的功能清单。",
         f(F_SERIF, 14), MUTED)

    img.resize((W, H), Image.LANCZOS).save(OUT / "ipo.png")
    print("ipo.png")


# ================================================================ 02 数据怎么存
def draw_er():
    W, H = 1720, 1260
    img, d = paper(W, H, seed=11)
    frame(d, W, H)
    head(d, W, "02  /  DATA MODEL", "数据是怎么存的",
         "八张表：一张商品清单管所有货，其余每张只记一类事；靠商品编号串起来",
         icon="stack")
    foot(d, W, H, "02 — ER")

    text(d, (70, 200), "主键＝这一行的身份证；外键＝指回商品清单的编号，一款商品对多条记录",
         f(F_HAND, 15), MUTED, anchor="la")
    fh = f(F_SERIF, 18)
    fen = f(F_LAT, 10)
    ff = f(F_SERIF, 13.5)
    fp = f(F_SERIF, 10.5)

    tables = {
        "sales": (70, 236, 440, "销售流水", "sales", [
            ("流水号", "主键"), ("商品编号", "外键"), ("日期", ""), ("几点", ""),
            ("星期几", ""), ("件数", ""), ("卖价", "")], "receipt"),
        "stockout_mark": (70, 512, 440, "卖光记录", "stockout_mark", [
            ("记录号", "主键"), ("商品编号", "外键"), ("日期", ""),
            ("从几点", ""), ("到几点", "")], "basket"),
        "lost_sale": (70, 746, 440, "询价记录", "lost_sale", [
            ("记录号", "主键"), ("商品编号", "外键"), ("日期", ""),
            ("几点", ""), ("询价件数", "")], "basket"),
        "sku": (645, 236, 450, "商品清单", "sku", [
            ("商品编号", "主键"), ("条码", "唯一"), ("品名", ""), ("品类", ""),
            ("规格", ""), ("自制 / 外购", ""), ("供货商", ""), ("进价", ""),
            ("售价", ""), ("临期价", ""), ("保质期", ""), ("日均 / 波动", "")], "loaf"),
        "stock_move": (645, 676, 450, "库存流水", "stock_move", [
            ("流水号", "主键"), ("商品编号", "外键"), ("日期", ""),
            ("入库 / 报损 / 盘点", ""), ("件数（±）", ""), ("进价", ""),
            ("在途 / 已到", "")], "stack"),
        "label_print": (1150, 236, 420, "标签打印", "label_print", [
            ("记录号", "主键"), ("日期", ""), ("商品编号", "外键"),
            ("打印枚数", "")], "tag"),
        "decision_log": (1150, 450, 420, "订货决策", "decision_log", [
            ("记录号", "主键"), ("时间", ""), ("谁操作", "外键"), ("商品编号", "外键"),
            ("参数", ""), ("建议量", ""), ("实订量", ""), ("有没有采纳", "")], "scales"),
        "app_user": (1150, 758, 420, "账号", "app_user", [
            ("账号", "主键"), ("密码（加密）", ""), ("角色", "")], "person"),
    }

    geo = {}
    for name, (x, y, w, cn, en, fields, icon) in tables.items():
        h = 62 + 27 * len(fields) + 12
        geo[name] = (x, y, w, h)
        card(d, (x, y, x + w, y + h))
        d.rounded_rectangle((x * S, y * S, (x + w) * S, (y + 48) * S),
                            radius=14 * S, fill=CLAY)
        d.rectangle((x * S, (y + 30) * S, (x + w) * S, (y + 48) * S), fill=CLAY)
        text(d, (x + 18, y + 8), cn, fh, WHITE)
        text(d, (x + 18, y + 30), en, fen, (255, 240, 228), spacing=1.2)
        ICONS[icon](d, x + w - 38, y + 24, 0.55, (255, 240, 228))
        for i, (nm, kind) in enumerate(fields):
            yy = y + 60 + i * 27
            text(d, (x + 18, yy), nm, ff, DEEP)
            if kind:
                kw, _ = tw(d, kind, fp)
                bw = kw + 16
                d.rounded_rectangle(((x + w - bw - 14) * S, (yy - 3) * S,
                                     (x + w - 14) * S, (yy + 17) * S),
                                    radius=9 * S, fill=(236, 222, 204))
                center(d, (x + w - bw - 14, yy - 3, x + w - 14, yy + 17), kind, fp,
                       ACCENT if kind == "主键" else CLAY)

    sx, sy, sw, sh = geo["sku"]
    for name, ty in (("sales", 100), ("stockout_mark", 170), ("lost_sale", 250)):
        tx, ty2, tww, th2 = geo[name]
        curve(d, (sx - 4, sy + ty), (tx + tww + 4, ty2 + th2 / 2), bend=14, w=1.8, head=8)
    mx, my, mw, mh = geo["stock_move"]
    curve(d, (sx + sw / 2, sy + sh - 4), (mx + mw / 2, my - 4), bend=16, w=1.8, head=8)
    for name, ty in (("label_print", 60), ("decision_log", 210), ("app_user", 150)):
        tx, ty2, tww, th2 = geo[name]
        curve(d, (sx + sw + 4, sy + ty), (tx - 4, ty2 + th2 / 2), bend=-14, w=1.8, head=8)

    ny = 966
    card(d, (70, ny, W - 70, ny + 156), fill=PAPER2, outline=SOFT)
    text(d, (94, ny + 16), "三条设计取舍（答辩会被问）", f(F_SERIF, 18), INK)
    text(d, (W - 96, ny + 22), "「一款商品」对「多条记录」，所以编号做连线",
         f(F_HAND, 15), MUTED, anchor="ra")
    notes = [
        ("库存不单独存一个数", ["每次入库、报损、盘点都记一笔，", "需要时现加；账实不符查得到是哪笔"]),
        ("卖光和询价分开记", ["卖光只记几点到几点；询价只记件数，", "不进销售，避免同一份需求算两遍"]),
        ("每次订货都留底", ["谁、建议多少、实际订多少，", "第二天用实卖回灌，错了能复盘"]),
    ]
    for i, (t, ss) in enumerate(notes):
        x = 94 + i * 540
        text(d, (x, ny + 54), t, f(F_SERIF, 16), DEEP)
        squiggle(d, x, ny + 80, min(300, int(tw(d, t, f(F_SERIF, 16))[0])), (214, 196, 172))
        for k, s in enumerate(ss):
            text(d, (x, ny + 92 + k * 22), s, f(F_SERIF, 12.5), MUTED)

    img.resize((W, H), Image.LANCZOS).save(OUT / "er.png")
    print("er.png")


# ================================================================ 03 一天怎么用
def draw_flow():
    W, H = 1720, 1130
    img, d = paper(W, H, seed=13)
    frame(d, W, H)
    head(d, W, "03  /  ONE DAY", "一天怎么用这套系统",
         "上面是店里发生的事，下面是系统顺手算的；第二天拿实卖对账",
         icon="clock")
    foot(d, W, H, "03 — FLOW")

    f_t = f(F_SERIF, 18)
    f_s = f(F_SERIF, 12.5)
    f_n = f(F_LAT, 11)
    f_who = f(F_HAND, 14)

    def node(x, y, w, num, title, subs, icon, kind="rec", who="店员"):
        fill = {"rec": PAPER, "dec": (250, 240, 228), "out": (240, 231, 214)}[kind]
        edge = {"rec": LINE, "dec": ACCENT, "out": CLAY}[kind]
        card(d, (x, y, x + w, y + 124), fill=fill, outline=edge,
             w=2 if kind == "dec" else 1.4, icon=icon)
        text(d, (x + 16, y + 12), num, f_n, edge, spacing=1.2)
        text(d, (x + 16, y + 34), title, f_t, INK)
        for i, s in enumerate(subs):
            text(d, (x + 16, y + 66 + i * 20), s, f_s, MUTED)
        ICONS["person"](d, x + w - 30, y + 116, 0.62, CLAY, owner=(who == "店主"))
        text(d, (x + w - 74, y + 96), who, f_who, MUTED)

    R1, R2 = 236, 486
    NW = 305
    xs = [70, 452, 834, 1216]
    node(xs[0], R1, NW, "01", "到货确认", ["货到了按实收点一遍", "少送会自动记一笔"], "box")
    node(xs[1], R1, NW, "02", "扫码收银", ["扫码开单、改件数", "临期按折价卖"], "receipt")
    node(xs[2], R1, NW, "03", "卖光 / 询价", ["卖光点一下，记下几点", "有人想买没货就 ＋1"], "basket",
         kind="dec")
    node(xs[3], R1, NW, "04", "报损 / 盘点", ["坏了记损，月底点货", "差多少系统自动调平"], "check")

    node(xs[0], R2, NW, "05", "日结看账", ["进了多少、卖了多少", "剩多少、哪里不对"], "chart",
         who="店主")
    node(xs[1], R2, NW, "06", "订货三档", ["省 / 常规 / 稳，可改量", "新品走同类参考"], "scales",
         kind="dec", who="店主")
    node(xs[2], R2, NW, "07", "次日清单", ["外购按供货商分单", "自制出排产单"], "truck",
         kind="out", who="店主")
    node(xs[3], R2, NW, "08", "打标签 / 复盘", ["工作单：加款、改价、删款", "顺便看昨天准不准"], "tag",
         kind="out", who="店主")

    for i in range(3):
        curve(d, (xs[i] + NW + 8, R1 + 62), (xs[i + 1] - 8, R1 + 62), bend=-6, w=2, head=9)
        curve(d, (xs[i] + NW + 8, R2 + 62), (xs[i + 1] - 8, R2 + 62), bend=-6, w=2, head=9)

    poly(d, [(xs[3] + NW / 2, R1 + 128), (xs[3] + NW / 2, 440),
             (xs[0] + NW / 2, 440), (xs[0] + NW / 2, R2 - 8)],
         color=CLAY, w=1.8, head=True)
    text(d, (xs[0] + NW / 2 + 14, 410), "打烊看账", f_s, CLAY)
    poly(d, [(xs[3] + NW + 6, R2 + 62), (1648, R2 + 62), (1648, 206),
             (xs[0] + NW / 2, 206), (xs[0] + NW / 2, R1 - 8)],
         color=MUTED, w=1.4, dash=True, head=True)
    text(d, (xs[3] + 40, R2 + 132), "第二天回到 01，用实卖对账", f_who, MUTED)

    note(d, xs[2] + 30, 368, 330, ["顾客：这个还有吗？　→ 点 ＋1"])

    # 两行分工，手写标注
    note(d, 70, 640, 420, ["店员：01–04，四个动作都在收银页，", "记完就算完，不用写本子。"])
    note(d, 520, 640, 470, ["店主：05–08，先看账再定量，", "清单和标签都从这一页往下走。"])

    by = 770
    card(d, (70, by, W - 70, by + 156), fill=PAPER2, outline=SOFT)
    text(d, (94, by + 14), "系统在背后顺手做的五件事", f(F_SERIF, 18), INK)
    steps = [("① 补需求", ["卖光缺口 + 询价", "取大的那个"], "basket"),
             ("② 估销量", ["星期几均值", "× 近两周趋势"], "chart"),
             ("③ 给范围", ["历史误差的", "5% 到 95%"], "ruler"),
             ("④ 算最优", ["缺货损失 vs 报废损失", "取总损失最小"], "scales"),
             ("⑤ 出建议", ["三档 + 最优 + 新品", "自动记账留底"], "check")]
    for i, (t, ss, icon) in enumerate(steps):
        x = 94 + i * 316
        ICONS[icon](d, x + 14, by + 66, 0.68, CLAY)
        text(d, (x + 42, by + 46), t, f(F_SERIF, 16), DEEP)
        for k, s in enumerate(ss):
            text(d, (x + 42, by + 76 + k * 20), s, f(F_SERIF, 12.5), MUTED)
        if i < 4:
            curve(d, (x + 262, by + 92), (x + 296, by + 92), bend=-4, w=1.6, head=7)

    text(d, (70, H - 118),
         "一句话：店员只负责「发生什么」，店主只负责「订多少」，中间的换算系统做，谁也不多填一张表。",
         f(F_SERIF, 14), MUTED)

    img.resize((W, H), Image.LANCZOS).save(OUT / "flow.png")
    print("flow.png")


if __name__ == "__main__":
    draw_ipo()
    draw_er()
    draw_flow()
