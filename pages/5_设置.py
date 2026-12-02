# -*- coding: utf-8 -*-
"""设置：商品清单、改价、新增单品、批量导入、历史流水、账号。"""
import datetime
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api, metrics

ui.page("设置", "⚙️")
user = ui.guard()
owner = user["role"] == "owner"

SRC_CN = {"自制": "自制", "进货": "外购"}
SRC_DB = {"自制": "自制", "外购": "进货"}

st.title("设置")
rows = api.sku_rows(user["role"])


# ---------------------------------------------------------------- 商品清单
def list_block():
    view = [{"编号": r["sku_id"], "品名": r["name"], "品类": r["category"],
             "规格": r["spec"] or "", "来源": SRC_CN.get(r["source"], r["source"]),
             "供货商": r.get("supplier") or "", "售价": float(r["price"])}
            for r in rows]
    if owner:
        for v, r in zip(view, rows):
            v["进价"] = float(r["cost"])
            v["临期价"] = float(r["salvage"])
            v["保质期(天)"] = int(r["shelf_life_days"])
    st.dataframe(view, width="stretch", hide_index=True, height=360)
    if not owner:
        st.info("进价与毛利对店员不可见。")
        return

    st.markdown("**改一款**")
    st.caption("临期价＝卖不掉时每件的处理价，丢弃填 0")
    kw = st.text_input("查找", placeholder="编号或名称，如 烘焙04 / 蛋挞",
                       label_visibility="collapsed")
    pairs = [(f"{r['sku_id']}　{r['name']}" + (f"（{r['spec']}）" if r["spec"] else ""), r)
             for r in rows]
    if kw.strip():
        k = kw.strip().lower()
        pairs = [(s, r) for s, r in pairs
                 if k in r["sku_id"].lower() or k in r["name"].lower()]
    if not pairs:
        st.info("没有匹配的商品。")
        return
    pick = st.selectbox("商品", [s for s, _ in pairs])
    cur = dict(next(r for s, r in pairs if s == pick))
    with st.form("edit_sku"):
        c1, c2, c3 = st.columns(3)
        source = c1.selectbox("来源", ["自制", "外购"],
                              index=0 if cur["source"] == "自制" else 1)
        spec = c2.text_input("规格/口味", value=cur["spec"] or "")
        shelf = c3.number_input("保质期（天）", 1, 7, int(cur["shelf_life_days"]))
        c4, c5, c6 = st.columns(3)
        cost = c4.number_input("进价", 0.01, 999.0, float(cur["cost"]), 0.01, format="%.2f")
        price = c5.number_input("售价", 0.01, 999.0, float(cur["price"]), 0.01, format="%.2f")
        salv = c6.number_input("临期价", 0.0, 999.0, float(cur["salvage"]), 0.01, format="%.2f")
        supplier = st.text_input("供货商（外购填，自制留空）",
                                 value=cur.get("supplier") or "")
        if st.form_submit_button("保存", type="primary"):
            try:
                api.update_sku(cur["sku_id"], cost, price, salv, int(shelf))
                api.set_sku_meta(cur["sku_id"], SRC_DB[source], spec, supplier)
                st.success(f"{cur['name']} 已保存，收银价与临界比即时生效")
            except ValueError as e:
                st.error(f"未保存：{e}")


# ---------------------------------------------------------------- 新增单品
def add_block():
    cats = sorted({r["category"] for r in rows}) or ["面包", "饼干", "饮品"]
    with st.form("add_sku", clear_on_submit=True):
        c1, c2, c3 = st.columns([2, 1.5, 1.8])
        name = c1.text_input("品名", placeholder="海盐牛角包")
        cat_sel = c2.selectbox("品类", cats + ["＋ 新品类"])
        new_cat = c3.text_input("新品类名", placeholder="留空则用左边")
        c4, c5, c6, c7 = st.columns(4)
        cost = c4.number_input("进价", min_value=0.0, step=0.1, format="%.2f")
        price = c5.number_input("售价", min_value=0.0, step=0.1, format="%.2f")
        salvage = c6.number_input("临期价", min_value=0.0, step=0.1, format="%.2f",
                                  help="没有就填 0")
        shelf = c7.number_input("保质期（天）", min_value=1, max_value=7, value=1, step=1)
        c8, c9, c10 = st.columns([1.3, 2, 2])
        source = c8.radio("来源", ("自制", "外购"), horizontal=True)
        spec = c9.text_input("规格/口味", placeholder="原味")
        supplier = c10.text_input("供货商", placeholder="外购才填")
        go = st.form_submit_button("上架这一款", type="primary")

    if not go:
        return
    category = new_cat.strip() or cat_sel
    if category.startswith("＋"):
        st.error("选了新品类，需要填品类名")
        return
    try:
        res = api.add_sku(name, category, cost, price, int(shelf), spec=spec,
                          source=SRC_DB[source], salvage=salvage, supplier=supplier)
    except ValueError as e:
        st.error(str(e))
        return
    st.success(f"已上架「{name}」：编号 {res['sku_id']}，条码 {res['barcode']}")
    st.caption("现在就能收银与打印标签；满两周有销量后进入预测。")


# ---------------------------------------------------------------- 批量导入
def catalog_block():
    c1, c2 = st.columns([1, 3])
    with c1:
        st.download_button("下载模板", api.catalog_template(), "商品资料模板.csv",
                           "text/csv", width="stretch")
    with c2:
        st.caption("表头固定：编号,品名,品类,规格,来源,进价,售价,临期价,保质期,条码,供货商")
    up = st.file_uploader("上传商品资料 CSV", type=["csv", "txt"], key="sku_up")
    pasted = st.text_area("或粘贴内容", height=90, key="sku_paste",
                          placeholder="编号,品名,品类,规格,来源,进价,售价,临期价,保质期,条码,供货商",
                          label_visibility="collapsed")
    raw = up.read() if up is not None else (pasted.encode("utf-8") if pasted.strip() else None)
    if not raw:
        return
    try:
        parsed = api.catalog_read(raw)
    except Exception as e:
        st.error(f"文件读取失败：{e}")
        return

    checked = api.catalog_check(parsed["headers"], parsed["rows"])
    if checked["missing"]:
        names = {"sku_id": "编号", "name": "品名", "category": "品类",
                 "cost": "进价", "price": "售价", "shelf": "保质期"}
        st.error("表头缺少：" + "、".join(names.get(k, k) for k in checked["missing"]))
        return

    m1, m2 = st.columns(2)
    m1.metric("可写入", f"{len(checked['ok'])} 款")
    m2.metric("异常", f"{len(checked['bad'])} 行")
    if checked["bad"]:
        with st.expander(f"异常 {len(checked['bad'])} 行", expanded=True):
            st.dataframe([{"行号": b["line"], "原因": b["reason"], "原文": b["raw"]}
                          for b in checked["bad"][:50]], width="stretch", hide_index=True)
    if checked["ok"]:
        st.dataframe([{"编号": r["sku_id"], "品名": r["name"], "品类": r["category"],
                       "来源": r["source"], "进价": r["cost"], "售价": r["price"],
                       "临期价": r["salvage"], "保质期": r["shelf"],
                       "供货商": r["supplier"] or "—"} for r in checked["ok"][:30]],
                     width="stretch", hide_index=True)
    if st.button("写入商品清单", type="primary", disabled=not checked["ok"]):
        res = api.catalog_commit(checked["ok"])
        st.success(f"新增 {res['created']} 款，更新 {res['updated']} 款")


# ---------------------------------------------------------------- 历史流水
def sale_block():
    st.caption("仅首次迁移历史数据时用；日常销售由收银自动记录")
    c1, c2 = st.columns([1, 3])
    with c1:
        st.download_button("下载模板", api.import_template(), "销售流水模板.csv",
                           "text/csv", width="stretch")
    with c2:
        st.caption("表头固定：日期,单品,数量,单价,时段；单价与时段可留空")

    up = st.file_uploader("上传 CSV", type=["csv", "txt"], key="sale_up")
    pasted = st.text_area("或粘贴内容", height=90, key="sale_paste",
                          placeholder="日期,单品,数量\n2026-11-10,SH203,26",
                          label_visibility="collapsed")
    raw = up.read() if up is not None else (pasted.encode("utf-8") if pasted.strip() else None)
    if not raw:
        return
    try:
        parsed = api.import_read(raw)
    except Exception as e:
        st.error(f"文件读取失败：{e}")
        return

    headers, row_list = parsed["headers"], parsed["rows"]
    guess = parsed["guess"]
    missing = [n for k, n in (("day", "日期"), ("sku", "单品"), ("qty", "数量"))
               if k not in guess]
    if missing:
        st.error("表头缺少：" + "、".join(missing))
        return
    mapping = {k: guess.get(k) for k in ("day", "sku", "qty", "price", "hour")}
    checked = api.import_check(headers, row_list, mapping)
    s = checked["summary"]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("可导入", f"{s['ok']} 行")
    k2.metric("异常", f"{s['bad']} 行")
    k3.metric("单品", f"{s['skus']} 款")
    k4.metric("件数", f"{s['units']:,}")
    if checked["bad"]:
        with st.expander(f"异常 {s['bad']} 行", expanded=True):
            st.dataframe([{"行号": b["line"], "原因": b["reason"], "原文": b["raw"]}
                          for b in checked["bad"][:40]], width="stretch", hide_index=True)

    replace = st.checkbox("覆盖这段日期已有的销售记录")
    rng = None
    if replace and s["days"]:
        rng = st.date_input("覆盖区间",
                            value=(datetime.date.fromisoformat(s["days"][0]),
                                   datetime.date.fromisoformat(s["days"][-1])))
    if st.button("写入数据库", type="primary", disabled=not checked["ok"]):
        rr = (rng[0].isoformat(), rng[1].isoformat()) if replace and rng and len(rng) == 2 else None
        done = api.import_commit(checked["ok"], rr)
        st.success(f"已写入 {done['rows']} 行 / {done['units']:,} 件，"
                   f"{len(done['days'])} 天、{done['skus']} 款")

    st.divider()
    st.markdown("**对账**")
    today = datetime.date.fromisoformat(metrics.biz_day())
    d1, d2 = st.columns(2)
    with d1:
        day_from = st.date_input("起始", value=today - datetime.timedelta(days=6))
    with d2:
        day_to = st.date_input("截止", value=today)
    rec = api.import_reconcile(day_from.isoformat(), day_to.isoformat())
    r1, r2, r3 = st.columns(3)
    r1.metric("天数", f"{rec['summary']['days']}")
    r2.metric("覆盖单品", f"{rec['summary']['skus']}")
    r3.metric("不一致", f"{rec['summary']['issues']} 处")
    if rec["issues"]:
        st.dataframe([{"日期": i["day"], "单品": f"{i['sku_id']} {i['name']}",
                       "类型": i["kind"], "说明": i["detail"]} for i in rec["issues"][:40]],
                     width="stretch", hide_index=True)
    else:
        st.success("该区间账目一致")


# ---------------------------------------------------------------- 账号
def account_block():
    with st.form("reset_clerk"):
        st.markdown("**重置店员密码**")
        u = st.text_input("账号", value="clerk")
        p = st.text_input("新密码（至少 6 位）", type="password")
        if st.form_submit_button("重置"):
            try:
                api.reset_password(u.strip(), p)
                st.success("已重置")
            except ValueError as e:
                st.error(str(e))
    st.caption("店主可用全部页面；店员可用今日、收银、标签、设置（只读）。"
               "切换身份在侧栏「切换账号」。")


t1, t2, t3, t4, t5 = st.tabs(["商品清单", "新增单品", "批量导入", "历史流水", "账号"])
with t1:
    list_block()
with t2:
    add_block()
with t3:
    catalog_block()
with t4:
    sale_block()
with t5:
    if owner:
        account_block()
    else:
        st.info("店员不能改账号。")
