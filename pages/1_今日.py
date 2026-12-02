# -*- coding: utf-8 -*-
"""今日：先看清楚今天要做什么，再订今天的货；昨天的账只留一行小结。

早上的今日页不该展示当天流水（那时候还没有流水），
所以这里只有三块：待办 → 订货建议 → 明天备货单，昨天的结果压成一行。
"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api
from core.api import (data_issues, today_tasks, day_close, order_list, order_csv,
                     predict, suggest, record_decision, cold_start_qty, scoreboard)
from core.readiness import readiness

ui.page("今日", "☀️")
user = ui.guard()
owner = user["role"] == "owner"

close = day_close()
st.title("今日")
st.caption(f"{close['summary']['day']}　{ui.ROLE_CN[user['role']]}　"
           "先看要做什么，再决定订多少")

# ---------------------------------------------------------------- 待办
issues = data_issues()
tasks = today_tasks()
todo = len(issues) + len(tasks)
st.subheader(f"要做的　{todo} 项" if todo else "要做的")

for it in issues:
    with st.container(border=True):
        a, b = st.columns([4, 1])
        a.markdown(f"**对不上账｜{it['name']}**　{it['message']}")
        if b.button("去核", key=f"fix_{it['sku_id']}", width="stretch"):
            st.session_state["sku_id"] = it["sku_id"]
            st.switch_page("pages/2_收银.py")

for t in tasks:
    with st.container(border=True):
        a, b = st.columns([4, 1])
        a.markdown(f"**待拍板｜{t['name']}**　{t['title']}")
        if b.button("去订货", key=f"go_{t['sku_id']}", type="primary", width="stretch"):
            st.session_state["pick_sku"] = t["sku_id"]
            st.rerun()

if not todo:
    st.success("今天没有要处理的事，按常规量走。")

# ---------------------------------------------------------------- 订货建议
st.divider()
st.subheader("今天订多少")


def order_block():
    r = readiness()
    st.caption(f"数据就绪　{r['label']}" if r["mode"] == "full"
               else f"数据就绪　{r['label']}　{r['advice']}")
    rows = api.sku_rows(user["role"])
    labels = [f"{x['sku_id']}　{x['name']}" + (f"（{x['spec']}）" if x["spec"] else "")
              for x in rows]
    default = (st.session_state.get("pick_sku") or st.session_state.get("sku_id")
               or rows[0]["sku_id"])
    idx = next((i for i, x in enumerate(rows) if x["sku_id"] == default), 0)
    pick = st.selectbox("商品", labels, index=idx)
    sku = rows[labels.index(pick)]["sku_id"]
    st.session_state["sku_id"] = sku
    st.session_state.pop("pick_sku", None)

    cold = cold_start_qty(sku)
    if cold:
        st.info(f"新品冷启动：同类 {cold['peers']} 款中位日销 {cold['median']:.0f} 件，"
                f"先备 {cold['qty']} 件；满两周有销量后转入模型预测")
        if owner and st.button(f"按参考量 {cold['qty']} 件登记", type="primary"):
            record_decision(sku, cold["qty"], "冷启动")
            st.success(f"已登记 {cold['qty']} 件")
        return

    p = predict(sku)
    a, b, c = st.columns(3)
    a.metric("次日预计", f"{p['value']} 件")
    b.metric("90% 区间", f"{p['lo']} – {p['hi']}")
    c.metric("置信度", f"{int(p['level'] * 100)}%")
    with st.expander("这个数是怎么来的"):
        for e in p["explain"]:
            st.write(f"**{e['label']}**：{e['value']}")

    s = suggest(sku)
    for col, t in zip(st.columns(3), s["tiers"]):
        with col:
            with st.container(border=True):
                st.markdown(f"**{t['name']}**")
                st.metric("订货量", f"{t['qty']} 件", label_visibility="collapsed")
                st.write(f"缺货概率 {t['stockout'] * 100:.0f}%")
                st.caption(f"报废 {t['waste']} / 缺货 {t['short']} 件，合计 ≈ "
                           f"{ui.money(t.get('cost_total', 0))}")
                if owner and st.button("选这个", key=f"pick_{t['key']}", width="stretch"):
                    record_decision(sku, t["qty"])
                    st.success(f"已登记 {t['qty']} 件")

    opt = s.get("optimum")
    if opt and owner:
        a, b = st.columns([3, 1])
        a.caption(f"最优 {opt['qty']} 件　临界比 {opt['cr']:.2f}　"
                  f"缺货少赚 ¥{opt['cu']:.2f} / 多订亏 ¥{opt['co']:.2f}")
        if b.button("按最优量", key="pick_opt", width="stretch", type="primary"):
            record_decision(sku, int(opt["qty"]))
            st.success(f"已登记 {opt['qty']} 件")

    if owner:
        with st.expander("我自己改个数"):
            qty = st.number_input("订货量", 1, 999, s["tiers"][1]["qty"])
            reason = st.selectbox("原因", ["天气", "活动", "经验", "其他"])
            if st.button("按这个数登记"):
                record_decision(sku, int(qty), reason)
                st.success(f"已登记 {qty} 件（{reason}）")
    else:
        st.caption("店员只读建议，下单要店主来。")


order_block()

# ---------------------------------------------------------------- 明天备货单
st.divider()
with st.expander("明天要备的货（外购 + 自制）"):
    lines = order_list()
    t1, t2 = st.tabs([f"外购 {lines['summary']['purchase_kinds']} 款 · "
                      f"{lines['summary']['purchase_qty']} 件",
                      f"自制 {lines['summary']['make_kinds']} 款 · "
                      f"{lines['summary']['make_qty']} 件"])
    with t1:
        for g in lines["by_supplier"]:
            with st.expander(f"{g['supplier']}　{g['kinds']} 款 · {g['qty']} 件"):
                st.dataframe([{"品名": x["name"], "规格": x["spec"] or "—", "建议量": x["qty"]}
                              for x in g["items"]], width="stretch", hide_index=True)
                st.download_button("导出这一家", order_csv("purchase", supplier=g["supplier"]),
                                   f"进货单_{g['supplier']}_{lines['day']}.csv", "text/csv",
                                   key=f"dl_{g['supplier']}")
        st.download_button("全部外购单", order_csv("purchase"),
                           f"进货单_{lines['day']}.csv", "text/csv")
    with t2:
        st.dataframe([{"品名": x["name"], "规格": x["spec"] or "—", "建议量": x["qty"]}
                      for x in lines["make"]], width="stretch", hide_index=True)
        st.download_button("导出自制排产单", order_csv("make"),
                           f"排产单_{lines['day']}.csv", "text/csv")

# ---------------------------------------------------------------- 昨天一行
st.divider()
sm = close["summary"]
sb = scoreboard(28)
st.markdown(
    f"**昨天**　卖 {sm['sold']:,} 件　扔 {sm['waste']:,} 件　"
    + ("进货没录" if sm.get("no_stock") else f"进 {sm['in']:,} 件")
    + (f"　近 28 天实际代价 ¥{sb['money_actual']:,.0f}、按建议 ¥{sb['money_model']:,.0f}"
       if sb["days"] else "")
)
for tip in close["tips"]:
    st.warning(tip)
if st.button("看完整经营数据"):
    st.switch_page("pages/4_经营数据.py")
