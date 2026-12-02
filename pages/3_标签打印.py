# -*- coding: utf-8 -*-
"""打印标签：工作单模式。

工作单＝本次要打哪些款、正价几枚、处理价几枚、各按什么价。可以从商品清单里挑一款加进来，
也可以上传一份清单；行内售价、处理价和两种枚数都能直接改，不想要的删掉即可。
商品档案仍是全集，工作单只是它的一次取用。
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

# ---------------------------------------------------------------- 加一款
with st.expander("添加到工作单", expanded=not wo):
    names = {f"{r['sku_id']}　{r['name']}" + (f"（{r['spec']}）" if r["spec"] else ""): r
             for r in rows}
    a, b, c, d = st.columns([2.2, 0.9, 0.9, 0.8])
    pick = a.selectbox("商品", list(names.keys()), label_visibility="collapsed")
    src = names[pick]
    qty0 = b.number_input("枚数", 0, 200, 1, label_visibility="collapsed")
    price0 = c.number_input("售价", 0.01, 999.0, float(src["price"]), 0.01,
                            format="%.2f", label_visibility="collapsed")
    if d.button("加入", width="stretch"):
        wo[src["sku_id"]] = {"qty": int(qty0), "price": float(price0),
                             "deal_qty": 0, "deal_price": deal_price_of(src)}
        st.session_state["label_wo"] = wo
        st.session_state["label_ver"] = ver + 1
        st.rerun()
    st.caption("要打临期处理价的标，加入后在下面表格里填「处理枚数」（处理价默认取档案临期价，可改）；"
               "同一款可以正价、处理价各打几枚。")

# ---------------------------------------------------------------- 导入一份清单
with st.expander("从文件导入清单", expanded=False):
    st.caption("表头至少要有「商品」与「枚数」，可加「售价」；商品写编号或品名都认。"
               "导入的枚数算正价标，处理价标在表格里另填。")
    up = st.file_uploader("上传清单 CSV", type=["csv", "txt"], key="wo_up")
    if up is not None:
        try:
            parsed = api.import_read(up.read())
        except Exception as e:
            st.error(f"文件读取失败：{e}")
        else:
            headers, body = parsed["headers"], parsed["rows"]
            guess = parsed["guess"]
            if "sku" not in guess or "qty" not in guess:
                st.error("表头至少要有「商品」和「枚数」两列")
            else:
                name2id = {r["name"]: r for r in rows}
                full = {r["sku_id"]: {"qty": 0, "price": float(r["price"]),
                                       "deal_qty": 0, "deal_price": deal_price_of(r)}
                        for r in rows}
                added, miss = 0, []
                for r in body:
                    key = (r[guess["sku"]] or "").strip()
                    if not key:
                        continue
                    src = by_id.get(key) or name2id.get(key)
                    if src is None:
                        miss.append(key)
                        continue
                    try:
                        n = int(float((r[guess["qty"]] or "0").strip()))
                    except ValueError:
                        continue
                    if n <= 0:
                        continue
                    p = float(src["price"])
                    if "price" in guess:
                        raw_p = (r[guess["price"]] or "").strip()
                        if raw_p:
                            try:
                                p = float(raw_p.replace("¥", "").replace("￥", ""))
                            except ValueError:
                                pass
                    full[src["sku_id"]]["qty"] = n
                    full[src["sku_id"]]["price"] = p
                    added += 1
                if miss:
                    st.warning("没在档案里找到：" + "、".join(miss[:8]))
                if added:
                    st.session_state["label_wo"] = full
                    st.session_state["label_ver"] = ver + 1
                    st.success(f"清单已导入：{added} 款有枚数，其余保留在表里等 0 枚")
                    st.rerun()

# ---------------------------------------------------------------- 工作单
if not wo:
    st.info("工作单是空的，先添加一款，或从文件导入清单。")
    st.stop()

st.subheader("本次要打的款")
st.caption("全部商品都在这儿；两种枚数都填 0 就是这次不打，不用删。"
           "「处理枚数」打出来的是带红色「临期特价」的标，处理价默认取档案临期价。"
           "删掉的可以撤销，档案本身不会被删。")
b1, b2, b3, b4 = st.columns(4)
if b1.button("重置为全部商品", width="stretch"):
    st.session_state["label_wo"] = seed_all()
    st.session_state["label_ver"] = ver + 1
    st.rerun()
if b2.button("沿用上次数量", width="stretch"):
    st.session_state["label_wo"] = seed_all(only_last=True)
    st.session_state["label_ver"] = ver + 1
    st.rerun()
if b3.button("每款 1 枚", width="stretch"):
    st.session_state["label_wo"] = {k: {"qty": 1, "price": v["price"], "deal_qty": 0,
                                        "deal_price": v["deal_price"]}
                                    for k, v in wo.items()}
    st.session_state["label_ver"] = ver + 1
    st.rerun()
if b4.button("全部清零", width="stretch"):
    st.session_state["label_wo"] = {k: {"qty": 0, "price": v["price"], "deal_qty": 0,
                                        "deal_price": v["deal_price"]}
                                    for k, v in wo.items()}
    st.session_state["label_ver"] = ver + 1
    st.rerun()

undo = st.session_state.get("label_undo") or []
if undo:
    if st.button(f"撤销删除（放回 {len(undo)} 款）", type="secondary"):
        for k, v in undo:
            if k in by_id:
                wo[k] = v
        st.session_state["label_wo"] = wo
        st.session_state["label_undo"] = []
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
    "删除": False,
    "_id": k,
} for k, v in wo.items() if by_id[k]["category"] in show])

if frame.empty:
    st.info("当前筛选下没有要打的款，换个品类筛选。")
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
        "删除": st.column_config.CheckboxColumn(width="small"),
        "_id": None,
    },
)

gone = [r["_id"] for _, r in edited.iterrows() if bool(r["删除"])]
if gone:
    st.session_state["label_undo"] = [(k, dict(wo[k])) for k in gone if k in wo]
    for k in gone:
        wo.pop(k, None)
    st.session_state["label_wo"] = wo
    st.session_state["label_ver"] = ver + 1
    st.rerun()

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
           + (f"　另有 {skip} 款不打" if skip else ""))
amount = sum(int(r["正价枚数"] or 0) * float(r["售价"])
             + int(r["处理枚数"] or 0) * float(r["处理价"])
             for _, r in edited.iterrows())
st.caption(f"这批标签面值合计 ¥{amount:,.2f}（按工作单两档价，不是档案价）")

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
