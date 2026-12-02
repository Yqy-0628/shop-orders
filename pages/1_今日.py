# -*- coding: utf-8 -*-
"""今日：当天要做的事，一页走完——今日账、待办、订货、次日清单、成效摘要。"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api
from core.api import (data_issues, today_tasks, day_close, order_list, order_csv,
                     pending_arrivals, predict, suggest, record_decision,
                     cold_start_qty, scoreboard)
from core.readiness import readiness

ui.page("今日", "☀️")
user = ui.guard()
owner = user["role"] == "owner"

close = day_close()
st.title("今日")
st.caption(f"{close['summary']['day']}　{ui.ROLE_CN[user['role']]}")

# ---------------------------------------------------------------- 今日账
sm = close["summary"]
c1, c2, c3, c4 = st.columns(4)
c1.metric("进货", f"{sm['in']:,}")
c2.metric("售出", f"{sm['sold']:,}")
c3.metric("报损", f"{sm['waste']:,}")
c4.metric("剩余", "未录进货" if sm.get("no_stock") else f"{sm['left']:,}")
for tip in close["tips"]:
    st.warning(tip)

# ---------------------------------------------------------------- 待办
pend = pending_arrivals()
issues = data_issues()
tasks = today_tasks()
todo = len(pend) + len(issues) + len(tasks)
st.subheader(f"待办　{todo} 项" if todo else "待办")

if pend:
    qty_all = sum(x["qty"] for x in pend)
    with st.container(border=True):
        a, b = st.columns([4, 1])
        a.markdown(f"**到货未确认**　{len(pend)} 单 · {qty_all} 件　"
                   + "、".join(x["name"] for x in pend[:4]) + ("…" if len(pend) > 4 else ""))
        if b.button("确认到货", key="go_arrival", type="primary", width="stretch"):
            st.switch_page("pages/2_收银.py")

for it in issues:
    with st.container(border=True):
        a, b = st.columns([4, 1])
        a.markdown(f"**数据问题｜{it['name']}**　{it['message']}")
        if b.button("处理", key=f"fix_{it['sku_id']}", width="stretch"):
            st.session_state["sku_id"] = it["sku_id"]
            st.switch_page("pages/2_收银.py")

for t in tasks:
    with st.container(border=True):
        a, b = st.columns([4, 1])
        a.markdown(f"**待拍板｜{t['name']}**　{t['title']}")
        if b.button("提单", key=f"go_{t['sku_id']}", type="primary", width="stretch"):
            st.session_state["pick_sku"] = t["sku_id"]

if not todo:
    st.success("今日无待办，按常规量执行。")


# ---------------------------------------------------------------- 订货建议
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
    with st.expander("预测构成"):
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
                if owner and st.button("选定", key=f"pick_{t['key']}", width="stretch"):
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
        with st.expander("手工改量"):
            qty = st.number_input("订货量", 1, 999, s["tiers"][1]["qty"])
            reason = st.selectbox("原因", ["天气", "活动", "经验", "其他"])
            if st.button("按此数量登记"):
                record_decision(sku, int(qty), reason)
                st.success(f"已登记 {qty} 件（{reason}）")
    else:
        st.caption("店员只读建议，下单需店主操作。")


st.divider()
st.subheader("订货建议")
order_block()

# ---------------------------------------------------------------- 次日清单
st.divider()
st.subheader("次日备货清单")
lines = order_list()
t1, t2 = st.tabs([f"需进货 {lines['summary']['purchase_kinds']} 款 · "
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
    st.download_button("全部进货单", order_csv("purchase"),
                       f"进货单_{lines['day']}.csv", "text/csv")
with t2:
    st.dataframe([{"品名": x["name"], "规格": x["spec"] or "—", "建议量": x["qty"]}
                  for x in lines["make"]], width="stretch", hide_index=True)
    st.download_button("导出自制排产单", order_csv("make"),
                       f"排产单_{lines['day']}.csv", "text/csv")

# ---------------------------------------------------------------- 成效
st.divider()
sb = scoreboard(28)
a, b = st.columns([4, 1])
if sb["days"]:
    a.caption(f"近 {sb['days']} 天代价：实际 ¥{sb['money_actual']:,.0f}　"
              f"按建议 ¥{sb['money_model']:,.0f}　差 ¥{sb['money_saved']:,.0f}")
else:
    a.caption("数据不足，满两周后再看")
if b.button("看明细", key="go_board", width="stretch"):
    st.switch_page("pages/4_经营数据.py")
