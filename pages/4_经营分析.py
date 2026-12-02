# -*- coding: utf-8 -*-
"""经营数据：只回答四个问题——卖得怎样、扔了多少、断货亏多少、订得准不准。"""
import datetime
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api, board, connect
from core.api import day_review, scoreboard
from core.metrics import biz_day

ui.page("经营分析", "📊")
user = ui.guard()
ui.need_owner(user, "经营数据")

st.title("经营分析")
days = st.radio("区间", [14, 28, 56], index=1, horizontal=True,
                format_func=lambda d: f"近 {d} 天")

trend = board.daily_trend(days)
if not trend:
    st.info("还没有可统计的数据。")
    st.stop()

df = pd.DataFrame(trend)
cats = board.category_loss(days)
waste_qty = sum(c["waste_qty"] for c in cats)
waste_cost = sum(c["waste_cost"] for c in cats)
in_qty = sum(c["in_qty"] for c in cats)
waste_rate = waste_qty / in_qty if in_qty else 0.0
n_sku = connect().execute("SELECT COUNT(*) FROM sku").fetchone()[0] or 1
soldout_share = df["stockouts"].sum() / (n_sku * len(df))
revenue = df["revenue"].sum()
gross = df["gross"].sum()
today = datetime.date.fromisoformat(biz_day())
start = today - datetime.timedelta(days=days - 1)
items = api.revenue_by_sku(start.isoformat(), today.isoformat())
inq = api.inquiry_totals()
inq_qty = sum(x["qty"] for x in inq)
inq_amt = sum(x["amount"] for x in inq)

# ---------------------------------------------------------------- 1 卖得怎样
with st.container(border=True):
    st.subheader("卖了多少、赚了多少")
    c1, c2, c3 = st.columns(3)
    c1.metric("销售额", f"¥{revenue:,.0f}")
    c2.metric("毛利", f"¥{gross:,.0f}")
    c3.metric("毛利率", f"{gross / revenue * 100:.1f}%" if revenue else "—")
    with st.expander("销量与进货走势"):
        line = df.set_index("day")[["sold", "ordered"]].rename(
            columns={"sold": "售出", "ordered": "进货"})
        st.line_chart(line, height=220)
    if items:
        with st.expander("按单品看（可导出）"):
            frame = pd.DataFrame(items).rename(columns={
                "sku_id": "编号", "name": "品名", "category": "品类", "sold": "销量",
                "full_qty": "正价件数", "full_amt": "正价收入", "deal_qty": "处理件数",
                "deal_amt": "处理收入", "waste": "报损件数", "gross": "毛利"})
            money = ["正价收入", "处理收入", "毛利"]
            st.dataframe(
                frame[["编号", "品名", "品类", "销量", "正价件数", "正价收入",
                       "处理件数", "处理收入", "报损件数", "毛利"]].style.format(
                    {c: "¥{:.2f}" for c in money} | {"销量": "{:.0f}", "正价件数": "{:.0f}",
                                                     "处理件数": "{:.0f}", "报损件数": "{:.0f}"}),
                width="stretch", hide_index=True, height=320)
            st.download_button(
                "导出单品营收（CSV）",
                frame.to_csv(index=False).encode("utf-8-sig"),
                f"单品营收_{start.isoformat()}_{today.isoformat()}.csv", "text/csv")

# ---------------------------------------------------------------- 2 扔了多少
with st.container(border=True):
    st.subheader("扔了多少")
    c1, c2, c3 = st.columns(3)
    c1.metric("报损件数", f"{waste_qty:,.0f}")
    c2.metric("报损金额", f"¥{waste_cost:,.0f}")
    c3.metric("报损率", f"{waste_rate * 100:.1f}%")
    with st.expander("按品类看"):
        st.bar_chart(pd.DataFrame(cats).set_index("category")[["waste_cost"]]
                     .rename(columns={"waste_cost": "报损金额（元）"}), height=180)
        st.dataframe(
            [{"品类": c["category"], "报损金额": f"¥{c['waste_cost']:,.0f}",
              "报损率": f"{c['waste_rate'] * 100:.1f}%", "卖光天数": c["soldout_days"],
              "进货件数": c["in_qty"]} for c in cats],
            width="stretch", hide_index=True)

# ---------------------------------------------------------------- 3 断货亏了多少
with st.container(border=True):
    st.subheader("断货亏了多少")
    c1, c2, c3 = st.columns(3)
    c1.metric("售罄次数（单品×天）", f"{int(df['stockouts'].sum()):,}")
    c2.metric("询价件数", f"{inq_qty:,}")
    c3.metric("约少赚", f"¥{inq_amt:,.0f}")
    st.caption(f"售罄占比 {soldout_share * 100:.0f}%（有售罄标记的单品×天 ÷ 全部单品×天）；"
               "询价这些需求已经补进预测，不是漏记。")
    if inq:
        with st.expander("询价明细"):
            st.dataframe(
                [{"编号": x["sku_id"], "品名": x["name"], "品类": x["category"],
                  "询价件数": x["qty"], "约损失": f"¥{x['amount']:,.2f}"} for x in inq],
                width="stretch", hide_index=True)
    else:
        st.caption("这几天没有询价记录。货架空了以后，收银台点「＋1 件」就能记下被压住的需求。")

# ---------------------------------------------------------------- 4 订得准不准
with st.container(border=True):
    st.subheader("订得准不准")
    sb = scoreboard(28)
    if sb["days"]:
        c1, c2, c3 = st.columns(3)
        c1.metric("实际代价", f"¥{sb['money_actual']:,.0f}")
        c2.metric("按建议", f"¥{sb['money_model']:,.0f}")
        c3.metric("省下", f"¥{sb['money_saved']:,.0f}",
                  delta=f"{sb['money_saved'] / max(sb['money_actual'], 1) * 100:.0f}%")

    with st.expander("预测误差与归因"):
        eval_csv = Path(__file__).resolve().parent.parent / "docs" / "eval_wape.csv"
        if eval_csv.exists():
            frame = pd.read_csv(eval_csv)
            body = frame[frame["口径"].str.contains("补齐|销量|干净日")]
            st.dataframe(
                [{"口径": r["口径"], "MAPE": f"{r['MAPE']:.1f}%", "WAPE": f"{r['WAPE']:.1f}%",
                  "偏差": f"{r['WPE']:+.1f}%", "样本": int(r["样本"])} for _, r in body.iterrows()],
                width="stretch", hide_index=True)
            st.caption("补齐口径是主线：把售罄后没卖出的需求补回来；另两套用来对照"
                       "「不补齐会低估多少」。")
        rows = day_review()
        kind_cn = {"model": "预测偏差", "data": "数据问题", "human": "人工调整", "none": "正常"}
        if rows:
            st.dataframe(
                [{"品类": r["name"], "预测": r["predicted"], "实际": r["actual"],
                  "误差": f"{(r['actual'] - r['predicted']) / max(r['predicted'], 1) * 100:+.0f}%",
                  "归属": kind_cn[r["kind"]]} for r in rows],
                width="stretch", hide_index=True)

    tips = board.headline(days)
    if tips:
        with st.expander(f"还能改的地方（{len(tips)} 条）"):
            for t in tips:
                st.markdown(f"- **{t['kind']}｜{t['sku']}**：{t['text']}")
    else:
        st.success("各项指标都在阈值内")

st.caption("口径：销售额＝Σ销量×成交价；毛利＝销售额−Σ销量×进价；"
           "报损率＝报损件数÷进货件数；售罄占比＝有售罄标记的(单品×天)÷(单品数×天数)。")
