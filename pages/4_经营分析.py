# -*- coding: utf-8 -*-
"""经营分析：按销售与毛利、报损、缺货损失、预测准确性四块复盘。"""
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
ui.need_owner(user, "经营分析")

st.title("经营分析")
days = st.radio("统计区间", [14, 28, 56], index=1, horizontal=True,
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

# ---------------------------------------------------------------- 1 销售与毛利
with st.container(border=True):
    st.subheader("销售与毛利")
    c1, c2, c3 = st.columns(3)
    c1.metric("销售额", f"¥{revenue:,.0f}")
    c2.metric("毛利额", f"¥{gross:,.0f}")
    c3.metric("毛利率", f"{gross / revenue * 100:.1f}%" if revenue else "—")
    with st.expander("销量与进货量趋势"):
        line = df.set_index("day")[["sold", "ordered"]].rename(
            columns={"sold": "销量", "ordered": "进货量"})
        st.line_chart(line, height=220)
    if items:
        with st.expander("单品销售明细（可导出）"):
            frame = pd.DataFrame(items).rename(columns={
                "sku_id": "编号", "name": "品名", "category": "品类", "sold": "销量",
                "full_qty": "正价销量", "full_amt": "正价收入", "deal_qty": "处理销量",
                "deal_amt": "处理收入", "waste": "报损件数", "gross": "毛利额"})
            money = ["正价收入", "处理收入", "毛利额"]
            st.dataframe(
                frame[["编号", "品名", "品类", "销量", "正价销量", "正价收入",
                       "处理销量", "处理收入", "报损件数", "毛利额"]].style.format(
                    {c: "¥{:.2f}" for c in money} | {"销量": "{:.0f}", "正价销量": "{:.0f}",
                                                     "处理销量": "{:.0f}", "报损件数": "{:.0f}"}),
                width="stretch", hide_index=True, height=320)
            st.download_button(
                "导出单品销售明细（CSV）",
                frame.to_csv(index=False).encode("utf-8-sig"),
                f"单品销售明细_{start.isoformat()}_{today.isoformat()}.csv", "text/csv")

# ---------------------------------------------------------------- 2 报损
with st.container(border=True):
    st.subheader("报损分析")
    c1, c2, c3 = st.columns(3)
    c1.metric("报损件数", f"{waste_qty:,.0f}")
    c2.metric("报损金额", f"¥{waste_cost:,.0f}")
    c3.metric("报损率", f"{waste_rate * 100:.1f}%")
    with st.expander("报损品类分布"):
        st.bar_chart(pd.DataFrame(cats).set_index("category")[["waste_cost"]]
                     .rename(columns={"waste_cost": "报损金额（元）"}), height=180)
        st.dataframe(
            [{"品类": c["category"], "报损金额": f"¥{c['waste_cost']:,.0f}",
              "报损率": f"{c['waste_rate'] * 100:.1f}%", "售罄次数": c["soldout_days"],
              "入库件数": c["in_qty"]} for c in cats],
            width="stretch", hide_index=True)

# ---------------------------------------------------------------- 3 缺货损失
with st.container(border=True):
    st.subheader("缺货损失")
    c1, c2, c3 = st.columns(3)
    c1.metric("售罄次数（单品×天）", f"{int(df['stockouts'].sum()):,}")
    c2.metric("询价件数", f"{inq_qty:,}")
    c3.metric("缺货损失金额", f"¥{inq_amt:,.0f}")
    st.caption(f"售罄率 {soldout_share * 100:.0f}%（有售罄标记的单品×天 ÷ 全部单品×天）；"
               "询价件数已补入需求预测，不属于漏记销量。")
    if inq:
        with st.expander("询价记录明细"):
            st.dataframe(
                [{"编号": x["sku_id"], "品名": x["name"], "品类": x["category"],
                  "询价件数": x["qty"], "缺货损失": f"¥{x['amount']:,.2f}"} for x in inq],
                width="stretch", hide_index=True)
    else:
        st.caption("统计区间内无询价记录。商品售罄后，可在收银结算页点「＋1 件」登记未满足需求。")

# ---------------------------------------------------------------- 4 预测准确性
with st.container(border=True):
    st.subheader("预测准确性")
    sb = scoreboard(28)
    if sb["days"]:
        c1, c2, c3 = st.columns(3)
        c1.metric("实际订货成本", f"¥{sb['money_actual']:,.0f}")
        c2.metric("模型建议成本", f"¥{sb['money_model']:,.0f}")
        c3.metric("成本节约", f"¥{sb['money_saved']:,.0f}",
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
            st.caption("「补齐」为主口径：把售罄后未满足的需求补回销量；另两套口径用于对照"
                       "「不补齐会低估多少」。")
        rows = day_review()
        kind_cn = {"model": "预测偏差", "data": "数据问题", "human": "人工调整", "none": "正常"}
        if rows:
            st.dataframe(
                [{"品类": r["name"], "预测值": r["predicted"], "实际值": r["actual"],
                  "误差率": f"{(r['actual'] - r['predicted']) / max(r['predicted'], 1) * 100:+.0f}%",
                  "归因": kind_cn[r["kind"]]} for r in rows],
                width="stretch", hide_index=True)

    tips = board.headline(days)
    if tips:
        with st.expander(f"改进建议（{len(tips)} 条）"):
            for t in tips:
                st.markdown(f"- **{t['kind']}｜{t['sku']}**：{t['text']}")
    else:
        st.success("各项指标均在阈值内")

st.caption("统计口径：销售额＝Σ(销量×成交价)；毛利额＝销售额−Σ(销量×进价)；"
           "报损率＝报损件数÷入库件数；售罄率＝有售罄标记的(单品×天)÷(单品数×天数)。")
