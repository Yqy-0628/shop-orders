# -*- coding: utf-8 -*-
"""订货决策：日终做一次，定下明天到货多少。

一条链路：概览 → 异常 → 需求预测与订货确认（一张表）→ 单据输出 → 决策留痕。
预测解释只讲这一次怎么算的；历史精度与误差归因留在经营分析页。
"""
import datetime
import sys
from pathlib import Path

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api
from core.api import (data_issues, decisions, predict, suggest, record_decision,
                     cold_start_qty)
from core.metrics import biz_day
from core.readiness import readiness

ui.page("订货决策", "🧮")
user = ui.guard()
owner = user["role"] == "owner"

base = biz_day()
target = (datetime.date.fromisoformat(base) + datetime.timedelta(days=1)).isoformat()

TAGS = {"进货": "外购", "自制": "自制"}


@st.cache_data(ttl=600, show_spinner="正在计算需求预测")
def build_plan(day: str) -> list[dict]:
    """一次把 20 款的预测、区间、三档都算出来；算法失败就退回档案均量。"""
    out = []
    for s in api.sku_rows("owner"):
        item = {"sku_id": s["sku_id"], "name": s["name"], "category": s["category"],
                "source": TAGS.get(s["source"], s["source"]),
                "supplier": (s.get("supplier") or "").strip(),
                "cost": float(s["cost"]), "price": float(s["price"]),
                "pv": None, "lo": None, "hi": None, "level": None,
                "tiers": [], "rec": int(round(float(s["mu"] or 0))),
                "note": "按档案均量"}
        cold = cold_start_qty(s["sku_id"])
        if cold:
            item.update({"pv": int(cold["qty"]), "lo": int(cold["qty"]),
                         "hi": int(cold["qty"]), "level": 0.0, "rec": int(cold["qty"]),
                         "note": f"新品冷启动（同类中位 {cold['median']:.0f} 件）"})
            out.append(item)
            continue
        try:
            p = predict(s["sku_id"], day)
            item.update({"pv": p["value"], "lo": p["lo"], "hi": p["hi"],
                         "level": p["level"]})
            sg = suggest(s["sku_id"], day)
            item["tiers"] = [(t["name"], int(t["qty"])) for t in sg["tiers"]]
            if sg.get("optimum"):
                item["rec"] = int(round(float(sg["optimum"]["qty"])))
                item["note"] = "报童模型最优解"
            elif sg["tiers"]:
                item["rec"] = int(sg["tiers"][1]["qty"])
                item["note"] = "三档中间值"
        except Exception:
            pass
        out.append(item)
    return out


plan = build_plan(target)
done = decisions(target)
ready = readiness()

st.title("订货决策")
st.caption(f"决策基准日 {base}（当日营业结束后）　目标到货日 {target}　"
           f"{ui.ROLE_CN[user['role']]}")

# ---------------------------------------------------------------- 概览
c1, c2, c3, c4 = st.columns(4)
c1.metric("在售款数", f"{len(plan)} 款")
c2.metric("建议订货量", f"{sum(x['rec'] for x in plan)} 件")
if owner:
    c3.metric("建议订货金额", ui.money(sum(x["rec"] * x["cost"] for x in plan)))
else:
    c3.metric("已确认款数", f"{len(done)} 款")
c4.metric("已确认", f"{len(done)} / {len(plan)} 款" if owner else "店员只读")
st.caption(f"数据就绪：{ready['label']}" +
           (f"　{ready['advice']}" if ready["mode"] != "full" else ""))

# ---------------------------------------------------------------- 异常
issues = data_issues()
if issues:
    st.subheader(f"异常事项　{len(issues)} 项")
    st.caption("以下数据问题会影响需求预测，请在确认订货前处理。")
    for it in issues:
        a, b = st.columns([4, 1])
        a.markdown(f"**{it['name']}**　{it['message']}")
        if b.button("去处理", key=f"fix_{it['sku_id']}", width="stretch"):
            st.session_state["sku_id"] = it["sku_id"]
            st.switch_page("pages/2_收银结算.py")
else:
    st.success("未发现影响订货决策的数据异常。")

# ---------------------------------------------------------------- 需求预测与订货确认
st.subheader("需求预测与订货确认")
st.caption("每行一款：预测需求量、90% 区间、三档候选量，最后一列是实订量（默认取推荐值，可直接改）。")

view = []
for x in plan:
    low, mid, high = (x["tiers"][0][1], x["tiers"][1][1], x["tiers"][2][1]) \
        if len(x["tiers"]) == 3 else (x["rec"], x["rec"], x["rec"])
    view.append({
        "编号": x["sku_id"], "品名": x["name"], "品类": x["category"],
        "来源": x["source"], "供货商": x["supplier"] or "—",
        "预测需求量": x["pv"] if x["pv"] is not None else "—",
        "90% 区间": f"{x['lo']}–{x['hi']}" if x["lo"] is not None else "—",
        "低档": low, "中档": mid, "高档": high,
        "建议订货量": x["rec"],
        "实订量": int(done[x["sku_id"]]["qty"]) if x["sku_id"] in done else x["rec"],
    })

if owner:
    edited = st.data_editor(
        pd.DataFrame(view), hide_index=True, width="stretch", height=460,
        key=f"decision_editor_{target}_{len(done)}",
        column_config={
            "编号": st.column_config.TextColumn(disabled=True, width="small"),
            "品名": st.column_config.TextColumn(disabled=True, width="medium"),
            "品类": st.column_config.TextColumn(disabled=True, width="small"),
            "来源": st.column_config.TextColumn(disabled=True, width="small"),
            "供货商": st.column_config.TextColumn(disabled=True, width="small"),
            "预测需求量": st.column_config.NumberColumn(disabled=True, width="small"),
            "90% 区间": st.column_config.TextColumn(disabled=True, width="small"),
            "低档": st.column_config.NumberColumn(disabled=True, width="small"),
            "中档": st.column_config.NumberColumn(disabled=True, width="small"),
            "高档": st.column_config.NumberColumn(disabled=True, width="small"),
            "建议订货量": st.column_config.NumberColumn(disabled=True, width="small"),
            "实订量": st.column_config.NumberColumn(min_value=0, max_value=999,
                                                  step=1, width="small"),
        },
    )
    edited = pd.DataFrame(edited)
else:
    edited = pd.DataFrame(view)
    st.dataframe(edited.drop(columns=["建议订货量"]), width="stretch", hide_index=True,
                 height=460)
    st.caption("店员仅可查看预测与确认结果，订货决策由店主执行。")

qty = pd.to_numeric(edited["实订量"], errors="coerce").fillna(0).round().astype(int)
total_qty = int(qty.sum())
total_amt = sum(int(r["实订量"]) * next(x["cost"] for x in plan if x["sku_id"] == r["编号"])
                for _, r in edited.iterrows())
k1, k2, k3 = st.columns(3)
k1.metric("合计订货量", f"{total_qty} 件")
if owner:
    k2.metric("合计金额", ui.money(total_amt))
k3.metric("涉及供货商", f"{len({x['supplier'] for x in plan if x['supplier']})} 家")

with st.expander("单品预测依据"):
    pick = st.selectbox("商品", [f"{x['sku_id']}　{x['name']}" for x in plan])
    one = plan[[f"{x['sku_id']}　{x['name']}" for x in plan].index(pick)]
    if one["pv"] is not None:
        a, b, c = st.columns(3)
        a.metric("预测需求量", f"{one['pv']} 件")
        b.metric("90% 区间", f"{one['lo']} – {one['hi']}")
        c.metric("置信度", f"{int((one['level'] or 0) * 100)}%")
        if one["tiers"]:
            st.dataframe([{"档位": n, "订货量": q} for n, q in one["tiers"]],
                         hide_index=True, width="stretch")
        st.caption(f"建议订货量 {one['rec']} 件（{one['note']}）")
    else:
        st.info(one["note"])

blocked = bool(issues) and owner
if owner:
    if st.button("确认订货", type="primary", width="stretch",
                 disabled=blocked or total_qty == 0):
        for _, r in edited.iterrows():
            n = int(r["实订量"] or 0)
            if n > 0:
                record_decision(r["编号"], n, day=target, user=user["username"])
        st.cache_data.clear()
        st.success(f"已确认 {len([1 for _, r in edited.iterrows() if int(r['实订量'] or 0) > 0])} 款、"
                   f"{total_qty} 件；单据已可按供货商导出")
        st.rerun()
    if blocked:
        st.warning("还有数据异常没处理，先处理完再确认订货。")
    if done:
        st.caption(f"上一次确认：{max(v['ts'] for v in done.values())}"
                   f"（{len(done)} 款）")

# ---------------------------------------------------------------- 订货单
st.subheader("订货单（导出给采购 / 后厨）")
st.caption("确认的实订量按供货商拆成外购采购单，自制品并成一张生产计划；导出 CSV，系统不对接供应商下单。")
confirmed = {x["sku_id"]: int(r["实订量"] or 0) for _, r in edited.iterrows()}
items = [dict(x, qty=confirmed[x["sku_id"]]) for x in plan if confirmed.get(x["sku_id"], 0) > 0]
if not items:
    st.info("实订量都是 0，没有要出的单。")
else:
    purchase = [x for x in items if x["source"] == "外购"]
    make = [x for x in items if x["source"] == "自制"]
    groups = {}
    for x in purchase:
        groups.setdefault(x["supplier"] or "未指定供货商", []).append(x)

    t1, t2 = st.tabs([f"外购采购单 {len(purchase)} 款 · {sum(x['qty'] for x in purchase)} 件",
                      f"自制生产计划 {len(make)} 款 · {sum(x['qty'] for x in make)} 件"])
    with t1:
        for sup, g in sorted(groups.items(), key=lambda kv: -sum(x["qty"] for x in kv[1])):
            with st.expander(f"{sup}　{len(g)} 款 · {sum(x['qty'] for x in g)} 件"):
                df = pd.DataFrame([{"编号": x["sku_id"], "品名": x["name"],
                                    "规格": x["category"], "订货量": x["qty"]} for x in g])
                st.dataframe(df, hide_index=True, width="stretch")
                st.download_button("导出这一家", df.to_csv(index=False).encode("utf-8-sig"),
                                   f"采购单_{sup}_{target}.csv", "text/csv",
                                   key=f"dl_{sup}")
    with t2:
        df = pd.DataFrame([{"编号": x["sku_id"], "品名": x["name"],
                            "规格": x["category"], "产量": x["qty"]} for x in make])
        st.dataframe(df, hide_index=True, width="stretch")
        st.download_button("导出生产计划", df.to_csv(index=False).encode("utf-8-sig"),
                           f"生产计划_{target}.csv", "text/csv")

# ---------------------------------------------------------------- 决策留痕
with st.expander("决策留痕（本目标日已确认）"):
    if done:
        st.dataframe([{"编号": k, "实订量": v["qty"], "建议量": v["suggested"],
                       "确认说明": v["reason"] or "采用建议值", "操作人": v["user"], "时间": v["ts"]}
                      for k, v in sorted(done.items())],
                     hide_index=True, width="stretch")
    else:
        st.caption("还没有确认记录。")
    st.caption("确认后写进 decision_log；第二天实卖回灌，误差归因在经营分析页。")
