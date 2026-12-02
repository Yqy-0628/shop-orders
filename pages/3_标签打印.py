# -*- coding: utf-8 -*-
"""打印标签：工作单模式。

工作单就是整张商品清单，直接填「正价枚数 / 处理枚数」；填 0 的这次不打印，不删行。
两档价都能改，处理价默认取档案临期价，打出来带红色「临期特价」。
"""
import datetime
import json
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api, labels

ui.page("标签打印", "🏷️")
user = ui.guard()

st.title("标签打印")

if not labels.FONT_OK:
    st.warning("当前环境缺少中文字体，中文会显示成方块。请在本机运行，"
               "或执行 python scripts/make_labels.py 生成 PDF。")


@st.cache_data(show_spinner="正在生成 PDF")
def render(items_json: str, paper_name: str):
    items = json.loads(items_json)
    return (labels.to_png_bytes(items, paper_name),
            labels.to_pdf_bytes(items, paper_name))


rows = api.sku_rows(user["role"])
if not rows:
    st.info("商品清单为空，先去设置页建档。")
    st.stop()

by_id = {r["sku_id"]: r for r in rows}
last = api.label_plan()
ver = int(st.session_state.get("label_ver", 0))


def deal_price_of(r):
    try:                       # 店员视角的行可能不带 salvage
        salv = float(r["salvage"] or 0)
    except (KeyError, IndexError, TypeError):
        salv = 0.0
    return salv or round(float(r["price"]) * 0.5, 2)


def seed_all(only_last=False):
    """工作单＝全部商品；枚数沿用上次，没打过就是 0（0 表示这次不打）。"""
    wo = {}
    for r in rows:
        q = int(last.get(r["sku_id"], 0))
        if only_last and q <= 0:
            continue
        wo[r["sku_id"]] = {"qty": q, "price": float(r["price"]),
                           "deal_qty": 0, "deal_price": deal_price_of(r)}
    return wo


if "label_wo" not in st.session_state:
    st.session_state["label_wo"] = seed_all()
wo = {k: v for k, v in st.session_state["label_wo"].items() if k in by_id}
for r in rows:                   # 档案新增的款，补进来先填 0 枚
    wo.setdefault(r["sku_id"], {"qty": 0, "price": float(r["price"]),
                                "deal_qty": 0, "deal_price": deal_price_of(r)})
for k, v in wo.items():          # 老会话里可能只有 qty/price，补齐两档价
    v.setdefault("deal_qty", 0)
    v.setdefault("deal_price", deal_price_of(by_id[k]))

# ---------------------------------------------------------------- 纸张与日期
cats = sorted({r["category"] for r in rows})
c1, c2, c3 = st.columns([2, 1.4, 2])
paper_name = c1.selectbox("纸张", list(labels.PAPERS.keys()),
                          index=list(labels.PAPERS).index(labels.DEFAULT_PAPER))
made = c2.date_input("生产日期", value=datetime.date.today())
show = c3.multiselect("只看这些品类", cats, default=cats)
cfg = labels.paper(paper_name)
per = cfg["cols"] * cfg["rows"]
st.caption(f"每枚 {cfg['cell_w']}×{cfg['cell_h']} 毫米，一页 {cfg['cols']}×{cfg['rows']}"
           f"＝{per} 枚")

# ---------------------------------------------------------------- 工作单
if not wo:
    st.info("商品清单为空，先去设置页建档。")
    st.stop()

st.subheader("标签工作单")
st.caption("工作单包含全部商品，直接填写两类标签枚数；两类均为 0 表示本次不打印，无需删除行。"
           "「处理枚数」生成带红色「临期特价」标识的价签，处理价默认取档案临期价。")
b1, b2, b3 = st.columns(3)
if b1.button("沿用上次枚数", width="stretch"):
    st.session_state["label_wo"] = seed_all(only_last=True)
    st.session_state["label_ver"] = ver + 1
    st.rerun()
if b2.button("每款 1 枚", width="stretch"):
    st.session_state["label_wo"] = {k: {"qty": 1, "price": v["price"], "deal_qty": 0,
                                        "deal_price": v["deal_price"]}
                                    for k, v in wo.items()}
    st.session_state["label_ver"] = ver + 1
    st.rerun()
if b3.button("全部置 0", width="stretch"):
    st.session_state["label_wo"] = {k: {"qty": 0, "price": v["price"], "deal_qty": 0,
                                        "deal_price": v["deal_price"]}
                                    for k, v in wo.items()}
    st.session_state["label_ver"] = ver + 1
    st.rerun()

frame = pd.DataFrame([{
    "商品": by_id[k]["name"],
    "品类": by_id[k]["category"],
    "规格": by_id[k]["spec"] or "",
    "正价枚数": int(v["qty"]),
    "售价": float(v["price"]),
    "处理枚数": int(v.get("deal_qty", 0)),
    "处理价": float(v.get("deal_price", deal_price_of(by_id[k]))),
    "_id": k,
} for k, v in wo.items() if by_id[k]["category"] in show])

if frame.empty:
    st.info("当前筛选条件下无商品，请调整品类筛选。")
    st.stop()

edited = st.data_editor(
    frame, hide_index=True, width="stretch", key=f"label_editor_{ver}",
    column_config={
        "商品": st.column_config.TextColumn(disabled=True, width="medium"),
        "品类": st.column_config.TextColumn(disabled=True, width="small"),
        "规格": st.column_config.TextColumn(disabled=True, width="small"),
        "售价": st.column_config.NumberColumn(min_value=0.0, max_value=999.0,
                                             step=0.01, format="%.2f", width="small"),
        "正价枚数": st.column_config.NumberColumn(min_value=0, max_value=200, step=1, width="small"),
        "处理价": st.column_config.NumberColumn(min_value=0.0, max_value=999.0,
                                               step=0.01, format="%.2f", width="small",
                                               help="默认取档案里的临期价"),
        "处理枚数": st.column_config.NumberColumn(min_value=0, max_value=200, step=1, width="small",
                                                 help="要贴「临期特价」标签的枚数；0 就是不贴"),
        "_id": None,
    },
)

for _, r in edited.iterrows():
    wo[r["_id"]] = {"qty": int(r["正价枚数"] or 0), "price": float(r["售价"]),
                    "deal_qty": int(r["处理枚数"] or 0), "deal_price": float(r["处理价"])}
st.session_state["label_wo"] = wo

qty = pd.to_numeric(edited["正价枚数"], errors="coerce").fillna(0).round().astype(int)
dqty = pd.to_numeric(edited["处理枚数"], errors="coerce").fillna(0).round().astype(int)
total = int(qty.sum()) + int(dqty.sum())
kinds = int(((qty + dqty) > 0).sum())
skip = len(edited) - kinds
pages = max(1, (total + per - 1) // per)
st.caption(f"{kinds} 款 · {total} 枚（正价 {int(qty.sum())} / 处理 {int(dqty.sum())}）"
           f"　约 {pages} 页（每页 {per} 枚）"
           + (f"　另有 {skip} 款不打印" if skip else ""))
amount = sum(int(r["正价枚数"] or 0) * float(r["售价"])
             + int(r["处理枚数"] or 0) * float(r["处理价"])
             for _, r in edited.iterrows())
st.caption(f"本批标签面值合计 ¥{amount:,.2f}（按工作单两档价，非档案价）")

if st.button("生成标签", type="primary", disabled=total == 0):
    plan = {r["_id"]: int(r["正价枚数"] or 0) + int(r["处理枚数"] or 0)
            for _, r in edited.iterrows()
            if int(r["正价枚数"] or 0) + int(r["处理枚数"] or 0) > 0}
    api.save_label_plan(plan)
    items = []
    for _, r in edited.iterrows():
        n = int(r["正价枚数"] or 0)
        m = int(r["处理枚数"] or 0)
        if n <= 0 and m <= 0:
            continue
        src = by_id[r["_id"]]
        expire = made + datetime.timedelta(days=int(src["shelf_life_days"]))
        base = {"name": src["name"], "barcode": src["barcode"],
                "shelf": int(src["shelf_life_days"]), "expire": expire.isoformat()}
        items += [dict(base, price=float(r["售价"])) for _ in range(n)]
        items += [dict(base, price=float(r["处理价"]), tag="临期特价") for _ in range(m)]
    png, pdf = render(json.dumps(items, ensure_ascii=False), paper_name)
    if png:
        st.image(png, caption="首页预览", width="stretch")
    if pdf:
        st.download_button("下载 PDF", data=pdf,
                           file_name=f"labels_{made.isoformat()}.pdf", mime="application/pdf")
    else:
        st.error("生成失败，检查字体与条码库。")
