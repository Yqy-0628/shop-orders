# -*- coding: utf-8 -*-
"""画三张图：IPO / ER / 业务流程图，统一暖米色手绘风格。

风格取自参考稿：米色纸底、细线描边、宋体标题、拉丁小字距、圆角留白。
输出 2 倍超采样后缩到目标尺寸，保证文字锐利。
"""
import math
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs"
OUT.mkdir(exist_ok=True)

# ---------------- 色板（暖米 / 棕墨 / 陶土）
BG = (246, 237, 224)
PAPER = (252, 247, 238)
PAPER2 = (243, 232, 216)
INK = (58, 43, 32)
DEEP = (92, 66, 49)
MUTED = (137, 115, 92)
SOFT = (188, 166, 140)
LINE = (156, 132, 106)
CLAY = (176, 122, 88)
ACCENT = (158, 70, 46)
WHITE = (255, 253, 248)

F_SERIF = "C:/Windows/Fonts/STSONG.TTF"      # 华文宋体
F_SERIF_B = "C:/Windows/Fonts/STSONG.TTF"
F_HAND = "C:/Windows/Fonts/STKAITI.TTF"      # 华文楷体（手写感注脚）
F_LAT = "C:/Windows/Fonts/georgia.ttf"
F_LAT_I = "C:/Windows/Fonts/georgiai.ttf"

S = 2  # 超采样倍数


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


# ---------------------------------------------------------------- 纸面
def paper(w, h, seed=0):
    img = Image.new("RGB", (w * S, h * S), BG)
    d = ImageDraw.Draw(img)
    rnd = random.Random(seed)
    # 纸纹：极淡的横向短线，避免大面积死板
    for _ in range(int(w * h / 900)):
        x = rnd.uniform(0, w * S)
        y = rnd.uniform(0, h * S)
        ln = rnd.uniform(2, 7) * S
        d.line([(x, y), (x + ln, y)], fill=(242, 232, 217), width=S)
    # 四角轻微加深，像纸的边
    vig = Image.new("L", (w * S, h * S), 0)
    vd = ImageDraw.Draw(vig)
    vd.rectangle((0, 0, w * S - 1, h * S - 1), outline=255, width=10 * S)
    tint = Image.new("RGB", (w * S, h * S), (232, 219, 199))
    img = Image.composite(tint, img, vig.point(lambda p: int(p * 0.35)))
    return img, ImageDraw.Draw(img)


def frame(d, w, h):
    d.rectangle((26 * S, 26 * S, (w - 26) * S, (h - 26) * S), outline=(224, 208, 185),
                width=1 * S)


def doodle(d, cx, cy, color=CLAY):
    """页眉小线描：一只面包，呼应参考稿的手绘插画。"""
    d.arc(((cx - 31) * S, (cy - 18) * S, (cx + 31) * S, (cy + 40) * S),
          180, 360, fill=color, width=int(1.8 * S))
    d.line([((cx - 31) * S, (cy + 11) * S), ((cx + 31) * S, (cy + 11) * S)],
           fill=color, width=int(1.8 * S))
    for k in (-13, 0, 13):
        d.line([((cx + k) * S, (cy + 7) * S), ((cx + k + 5) * S, (cy - 8) * S)],
               fill=color, width=int(1.4 * S))
    d.line([((cx - 38) * S, (cy + 22) * S), ((cx + 38) * S, (cy + 22) * S)],
           fill=(210, 192, 168), width=int(1.2 * S))


def head(d, w, kicker, title, sub):
    text(d, (70, 52), kicker, f(F_LAT, 11), MUTED, spacing=2.4)
    text(d, (68, 78), title, f(F_SERIF, 46), INK)
    text(d, (70, 142), sub, f(F_SERIF, 19), MUTED)
    doodle(d, w - 192, 66)
    # 右侧三个色点
    for i, c in enumerate(((232, 214, 190), (176, 122, 88), (92, 66, 49))):
        cx = (w - 120 + i * 26)
        d.ellipse((cx * S, 60 * S, (cx + 12) * S, 72 * S), fill=c)
    d.line([(70 * S, 186 * S), ((w - 70) * S, 186 * S)], fill=(206, 188, 164), width=1 * S)


def foot(d, w, h, page, left="该订多少　短保小店订货决策系统"):
    d.line([(70 * S, (h - 84) * S), ((w - 70) * S, (h - 84) * S)],
           fill=(206, 188, 164), width=1 * S)
    text(d, (70, h - 66), left, f(F_SERIF, 13), MUTED)
    text(d, (w - 70 - 60, h - 66), page, f(F_LAT_I, 13), MUTED)


# ---------------------------------------------------------------- 元件
def card(d, xy, fill=PAPER, outline=LINE, r=14, w=1.5):
    x0, y0, x1, y1 = [v * S for v in xy]
    d.rounded_rectangle((x0 + 2 * S, y0 + 3 * S, x1 + 2 * S, y1 + 3 * S), radius=r * S,
                        fill=(238, 227, 210))
    d.rounded_rectangle((x0, y0, x1, y1), radius=r * S, fill=fill,
                        outline=outline, width=int(w * S))


def pill(d, xy, s, ft, fill, fg, pad=14):
    x0, y0, x1, y1 = xy
    w, h = tw(d, s, ft)
    x1 = x0 + w + pad * 2
    d.rounded_rectangle((x0 * S, y0 * S, x1 * S, y1 * S), radius=(y1 - y0) / 2 * S,
                        fill=fill)
    text(d, (x0 + pad, y0 + (y1 - y0) / 2 - h / 2 - 1), s, ft, fg)
    return x1


def curve(d, p1, p2, bend=0.0, color=CLAY, w=2.5, head=11, dash=False):
    """二次曲线 + 手绘感箭头。bend 为正向上拱。"""
    (x1, y1), (x2, y2) = p1, p2
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1
    cx, cy = mx - dy / n * bend, my + dx / n * bend
    pts = []
    steps = 40
    for i in range(steps + 1):
        t = i / steps
        # 轻微抖动，像手画的线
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
        d.line([(x2 * S, y2 * S),
                ((x2 - head * math.cos(ang - s)) * S, (y2 - head * math.sin(ang - s)) * S)],
               fill=color, width=int(w * S))


def poly(d, pts, color=CLAY, w=2, dash=False, head=False):
    """折线 / 直角连接线，可虚线；head 时在终点画箭头。"""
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


def label_line(d, x, y, s, ft, fill, max_w=None):
    text(d, (x, y), s, ft, fill)


# ================================================================ 01 IPO
def draw_ipo():
    W, H = 1680, 1210
    img, d = paper(W, H, seed=7)
    frame(d, W, H)
    head(d, W, "01  /  INFORMATION PROCESSING MODEL",
         "信息处理模型", "输入 → 处理 → 输出　三列是整体映射；框右上角标的是它落在哪一页")
    foot(d, W, H, "01 — IPO")

    COLW, GAP = 470, 45
    xs = [70, 70 + COLW + GAP, 70 + 2 * (COLW + GAP)]
    TOP, HEADH, CH, CG = 232, 78, 108, 20

    cols = [
        dict(k="INPUT", cn="输入", note="五个入口：收银、售罄询价、到货、设置、历史流水",
             tag="记录层", items=[
                 ("商品清单", "品类 / 自制或外购 / 进价售价 / 供货商", "设置 · 商品清单"),
                 ("扫码收银", "扫码入单，改件数、勾临期价、结账", "收银"),
                 ("售罄与询价", "卖光点一下；有人问就 +1，记被压住的需求", "收银"),
                 ("到货 / 报损 / 盘点", "三张卡直录，少送自动留痕", "收银"),
                 ("历史流水", "仅首次迁移用，带对账校验", "设置 · 历史流水"),
             ]),
        dict(k="PROCESS", cn="处理", note="每天重算：补齐 → μ → 区间 → 三档 → 建议",
             tag="决策层", items=[
                 ("需求补齐", "售罄时段估算与询价实录取较大者，还原真实需求", "core/pipeline"),
                 ("基线 + 趋势", "同星期几均值 × 近 14 天趋势 = μ", "core/pipeline"),
                 ("90% 区间", "残差分位，不假设正态分布", "core/pipeline"),
                 ("报童最优", "临界比 → z，Q* = μ + z·σ", "core/order"),
                 ("三档与冷启动", "省 / 常规 / 稳；新品用同类中位日销兜底", "core/api"),
             ]),
        dict(k="OUTPUT", cn="输出", note="五个界面：每个框都能在屏幕上点到",
             tag="执行层", items=[
                 ("今日账与待办", "进货 / 售出 / 报损 / 剩余；到货、数据问题、待拍板", "今日"),
                 ("订货建议", "三档卡片 + 最优量 + 手工改量，内嵌在今日", "今日"),
                 ("进货单与排产单", "按供货商分组导出；自制出排产单", "今日"),
                 ("标签工作单", "增删款、改价改枚数、出 PDF", "标签"),
                 ("经营数据", "单品营收导出、损耗、代价对比、精度", "经营数据"),
             ]),
    ]

    f_cn_h = f(F_SERIF, 22)
    f_sub = f(F_SERIF, 15)
    f_tag = f(F_SERIF, 12)
    f_k = f(F_LAT, 12)
    for c, x in zip(cols, xs):
        d.line([(x * S, TOP * S), ((x + 34) * S, TOP * S)], fill=CLAY, width=3 * S)
        text(d, (x, TOP + 12), c["cn"], f(F_SERIF, 32), INK)
        text(d, (x + 96, TOP + 20), c["k"], f_k, CLAY, spacing=2.2)
        text(d, (x, TOP + 56), c["note"], f(F_SERIF, 14), MUTED)
        # 列标签
        yy = TOP + HEADH
        pill(d, (x + COLW - 78, TOP + 8, 0, TOP + 30), c["tag"], f_tag, PAPER2, DEEP)
        for j, (t, sub, page) in enumerate(c["items"]):
            by = yy + j * (CH + CG)
            card(d, (x, by, x + COLW, by + CH))
            text(d, (x + 20, by + 16), t, f_cn_h, INK)
            # 一行说明，超长就截断换行
            text(d, (x + 20, by + 50), sub, f(F_SERIF, 14), MUTED)
            pill(d, (x + 20, by + CH - 32, 0, by + CH - 10), page, f_tag, PAPER2, CLAY)

    # 列间箭头
    for x in (xs[0] + COLW + 6, xs[1] + COLW + 6):
        my = TOP + HEADH + 2 * (CH + CG) + CH / 2
        curve(d, (x, my), (x + GAP - 14, my), bend=-8, color=CLAY, w=2.2, head=9)

    # 底部：事实表与反馈
    base_y = TOP + HEADH + 5 * (CH + CG) + 6
    card(d, (70, base_y, W - 70, base_y + 78), fill=PAPER2, outline=SOFT)
    text(d, (92, base_y + 15), "SQLite 事实表", f(F_SERIF, 18), INK)
    text(d, (240, base_y + 17),
         "sales · stockout_mark · lost_sale · stock_move · decision_log · label_print",
         f(F_SERIF, 14), DEEP)
    text(d, (92, base_y + 48),
         "反馈回边：建议多少 → 实际订多少 → 当天卖多少 → 回灌成下一天的样本；库存不落表，由流水实时重算。",
         f(F_SERIF, 14), MUTED)

    text(d, (70, H - 126),
         "读法：框里都是系统真的跑得通的一步，不是设想模块；改门店差异只动「商品清单」，其余四层不动。",
         f(F_SERIF, 14), MUTED)
    img.resize((W, H), Image.LANCZOS).save(OUT / "ipo.png")
    print("ipo.png")


# ================================================================ 02 ER
def draw_er():
    W, H = 1700, 1210
    img, d = paper(W, H, seed=11)
    frame(d, W, H)
    head(d, W, "02  /  DATA MODEL",
         "数据模型", "库存是派生量，事实是每一次增减；售罄与询价各自一张表，需求才补得回来")
    foot(d, W, H, "02 — ER")

    fh = f(F_SERIF, 21)
    ff = f(F_SERIF, 14)
    fp = f(F_LAT, 11)

    tables = {
        "sales": (70, 232, 430, [
            ("id", "PK"), ("sku_id", "FK"), ("day　日期", ""), ("hour　时段", ""),
            ("weekday　星期", ""), ("qty　数量", ""), ("unit_price　成交价", "")]),
        "stockout_mark": (70, 505, 430, [
            ("id", "PK"), ("sku_id", "FK"), ("day　日期", ""),
            ("start_hour　起始", ""), ("end_hour　结束", "")]),
        "lost_sale": (70, 728, 430, [
            ("id", "PK"), ("sku_id", "FK"), ("day　日期", ""), ("hour　时段", ""),
            ("qty　询价件数", "")]),
        "sku": (635, 232, 440, [
            ("sku_id", "PK"), ("barcode　条码", "U"), ("name　品名", ""),
            ("category　品类", ""), ("spec　规格", ""), ("source　自制/进货", ""),
            ("supplier　供货商", ""), ("cost　进价", ""), ("price　售价", ""),
            ("salvage　临期价", ""), ("shelf_life　保质期", ""), ("mu / sigma　均值方差", "")]),
        "stock_move": (635, 650, 440, [
            ("id", "PK"), ("sku_id", "FK"), ("day　日期", ""),
            ("type　入库/报损/盘点", ""), ("qty　数量(±)", ""),
            ("unit_cost　进价", ""), ("status　在途/已到货", "")]),
        "label_print": (1135, 232, 420, [
            ("id", "PK"), ("day　日期", ""), ("sku_id", "FK"), ("qty　打印量", "")]),
        "decision_log": (1135, 430, 420, [
            ("id", "PK"), ("ts　时间", ""), ("username　操作人", "FK"),
            ("sku_id", "FK"), ("params_json　参数", ""), ("q_star　建议量", ""),
            ("adopted_qty　实订", ""), ("adopted　采纳", "")]),
        "app_user": (1135, 728, 420, [
            ("username", "PK"), ("pwd_hash　密码哈希", ""), ("role　角色", "")]),
    }

    geo = {}
    for name, (x, y, w, fields) in tables.items():
        h = 58 + 25 * len(fields) + 10
        geo[name] = (x, y, w, h)
        card(d, (x, y, x + w, y + h))
        d.rounded_rectangle((x * S, y * S, (x + w) * S, (y + 46) * S),
                            radius=14 * S, fill=CLAY)
        d.rectangle((x * S, (y + 30) * S, (x + w) * S, (y + 46) * S), fill=CLAY)
        text(d, (x + 18, y + 11), name, fh, WHITE)
        if name in ("stockout_mark", "lost_sale"):
            text(d, (x + w - 84, y + 15), "需求证据", f(F_SERIF, 11), (255, 240, 228))
        for i, (nm, kind) in enumerate(fields):
            yy = y + 56 + i * 25
            text(d, (x + 18, yy), nm, ff, DEEP)
            if kind:
                d.rounded_rectangle(((x + w - 56) * S, (yy - 3) * S,
                                     (x + w - 18) * S, (yy + 15) * S),
                                    radius=9 * S,
                                    fill=(236, 222, 204) if kind != "FK" else (238, 226, 212))
                center(d, (x + w - 56, yy - 3, x + w - 18, yy + 15), kind, fp,
                       ACCENT if kind == "PK" else CLAY)

    sx, sy, sw, sh = geo["sku"]
    # sku 左侧三个字表
    for name, ty in (("sales", 95), ("stockout_mark", 160), ("lost_sale", 245)):
        tx, ty2, tww, th2 = geo[name]
        curve(d, (sx - 4, sy + ty), (tx + tww + 4, ty2 + th2 / 2), bend=14, w=1.8, head=8)
    # sku 下侧 stock_move
    mx, my, mw, mh = geo["stock_move"]
    curve(d, (sx + sw / 2, sy + sh - 4), (mx + mw / 2, my - 4), bend=16, w=1.8, head=8)
    # sku 右侧 label_print / decision_log / app_user
    for name, ty in (("label_print", 60), ("decision_log", 200), ("app_user", 150)):
        tx, ty2, tww, th2 = geo[name]
        curve(d, (sx + sw + 4, sy + ty), (tx - 4, ty2 + th2 / 2), bend=-14, w=1.8, head=8)

    # 设计取舍
    ny = 930
    card(d, (70, ny, W - 70, ny + 150), fill=PAPER2, outline=SOFT)
    text(d, (94, ny + 16), "三条设计取舍", f(F_SERIF, 19), INK)
    text(d, (W - 96, ny + 22), "所有表的 sku_id 均外键到 sku　1 : N", f(F_SERIF, 13),
         MUTED, anchor="ra")
    notes = [
        ("库存不落表", "由 stock_move 实时重算，账实不符时能查到是哪一笔"),
        ("售罄单独一张表", "只记起止时段，字段少到不会记错；询价另存 lost_sale"),
        ("决策留痕", "记谁、建议多少、实际订多少，次日用实卖回灌"),
    ]
    for i, (t, s) in enumerate(notes):
        x = 94 + i * 520
        text(d, (x, ny + 54), t, f(F_SERIF, 16), DEEP)
        text(d, (x, ny + 84), s, f(F_SERIF, 13), MUTED)

    img.resize((W, H), Image.LANCZOS).save(OUT / "er.png")
    print("er.png")


# ================================================================ 03 Flow
def draw_flow():
    W, H = 1700, 1060
    img, d = paper(W, H, seed=13)
    frame(d, W, H)
    head(d, W, "03  /  ONE DAY WORKFLOW",
         "一天怎么走", "记录层负责「真实发生」，决策层负责「明天备多少」，两套事实在次日对账")
    foot(d, W, H, "03 — FLOW")

    f_t = f(F_SERIF, 19)
    f_s = f(F_SERIF, 13)
    f_n = f(F_LAT, 11)

    def node(x, y, w, num, title, subs, kind="rec"):
        fill = {"rec": PAPER, "dec": (250, 240, 228), "out": (240, 231, 214)}[kind]
        edge = {"rec": LINE, "dec": ACCENT, "out": CLAY}[kind]
        card(d, (x, y, x + w, y + 118), fill=fill, outline=edge,
             w=2 if kind == "dec" else 1.5)
        text(d, (x + 16, y + 10), num, f_n, edge, spacing=1.2)
        text(d, (x + 16, y + 30), title, f_t, INK)
        for i, s in enumerate(subs):
            text(d, (x + 16, y + 62 + i * 20), s, f_s, MUTED)

    R1 = 236
    R2 = 480
    NW = 300
    xs = [70, 450, 830, 1210]
    node(xs[0], R1, NW, "01", "到货确认", ["实收 vs 应到，差额留痕", "在途单优先带入"])
    node(xs[1], R1, NW, "02", "扫码收银", ["扫码入单、改件数", "临期价单独记成交价"])
    node(xs[2], R1, NW, "03", "售罄 / 询价", ["卖光点一下，取当前时刻", "有人问就 +1，记被压需求"], kind="dec")
    node(xs[3], R1, NW, "04", "报损 / 盘点", ["过期损坏登记", "实盘调平，差额入流水"])

    node(xs[0], R2, NW, "05", "日结看账", ["进货 / 售出 / 报损 / 剩余", "数据问题与待办"])
    node(xs[1], R2, NW, "06", "订货三档", ["省 / 常规 / 稳，可改量", "新品走冷启动参考量"], kind="dec")
    node(xs[2], R2, NW, "07", "次日清单", ["进货按供货商分组", "自制出排产单"], kind="out")
    node(xs[3], R2, NW, "08", "打标签 / 复盘", ["工作单：增删款、改价改量", "单品营收导出与代价对比"], kind="out")

    for i in range(3):
        curve(d, (xs[i] + NW + 8, R1 + 58), (xs[i + 1] - 8, R1 + 58), bend=-6, w=2, head=9)
        curve(d, (xs[i] + NW + 8, R2 + 58), (xs[i + 1] - 8, R2 + 58), bend=-6, w=2, head=9)
    # 04 → 05 折回（走两行之间的空白，不穿卡片）
    poly(d, [(xs[3] + NW / 2, R1 + 122), (xs[3] + NW / 2, 434),
             (xs[0] + NW / 2, 434), (xs[0] + NW / 2, R2 - 8)],
         color=CLAY, w=1.8, head=True)
    text(d, (xs[0] + NW / 2 + 14, 404), "打烊看账", f_s, CLAY)
    # 08 → 次日 01（绕外侧一圈，虚线）
    poly(d, [(xs[3] + NW + 6, R2 + 58), (1632, R2 + 58), (1632, 206),
             (xs[0] + NW / 2, 206), (xs[0] + NW / 2, R1 - 8)],
         color=MUTED, w=1.4, dash=True, head=True)
    text(d, (xs[3] + 60, R2 + 128), "次日到货，回到 01", f_s, MUTED)

    # 后台一条线
    by = 700
    card(d, (70, by, W - 70, by + 128), fill=PAPER2, outline=SOFT)
    text(d, (94, by + 14), "系统在后台做的事", f(F_SERIF, 18), INK)
    steps = [("补齐", "售罄时段 × 时段率\n与询价取较大者"),
             ("预测", "同星期几均值\n× 近 14 天趋势"),
             ("区间", "残差分位\n90% 区间"),
             ("最优", "临界比 → z\nQ* = μ + z·σ"),
             ("建议", "三档 + 最优 + 冷启动\n登记 decision_log")]
    for i, (t, s) in enumerate(steps):
        x = 94 + i * 300
        text(d, (x, by + 52), t, f(F_SERIF, 17), DEEP)
        for k, line in enumerate(s.split("\n")):
            text(d, (x, by + 80 + k * 20), line, f(F_SERIF, 13), MUTED)
        if i < 4:
            curve(d, (x + 232, by + 66), (x + 268, by + 66), bend=-4, w=1.6, head=7)

    text(d, (70, H - 128),
         "分工：01–04 是店员的记录动作，05–08 是店主的决策与收尾；后台五步不占页面，跟着 05 一起算完。",
         f(F_SERIF, 14), MUTED)
    img.resize((W, H), Image.LANCZOS).save(OUT / "flow.png")
    print("flow.png")


if __name__ == "__main__":
    draw_ipo()
    draw_er()
    draw_flow()
    print(f"-> {OUT}")
