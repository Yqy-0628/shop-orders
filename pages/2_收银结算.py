# -*- coding: utf-8 -*-
"""收银台：扫码入单 → 加减件数 → 结账；售罄、询价、到货、报损、盘点都在这一页。"""
import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import ui
from core import api, connect
from core.hours import CLOSE_H, OPEN_H, hm, now_hour, now_hm
from core.metrics import biz_day

ui.page("收银结算", "🧾")
ui.guard()

st.title("收银结算")
day = biz_day()

skus = {r["barcode"]: dict(r) for r in connect().execute(
    "SELECT sku_id, barcode, name, spec, category, price FROM sku "
    "WHERE barcode IS NOT NULL")}
names = {r["sku_id"]: dict(r) for r in connect().execute(
    "SELECT sku_id, name, spec, price, salvage FROM sku")}

cart = st.session_state.setdefault("pos_cart", {})
cart = {k: v for k, v in cart.items() if k in names}
st.session_state["pos_cart"] = cart
deal = st.session_state.setdefault("pos_deal", {})

st.caption(f"{day}　时刻自动取当前 {now_hm()}（北京时间）　单价取商品档案，改价到设置页")

# ---------------------------------------------------------------- 扫码
n = st.session_state.setdefault("scan_n", 0)
raw = st.text_area("扫码", height=80, key=f"scan_{n}",
                   placeholder="手动输入条码后点「加入本单」：SH203 菠萝包、SH401 三明治（多个码换行写）",
                   label_visibility="collapsed")
c1, c2, c3 = st.columns([1, 1, 2.6])
with c1:
    if st.button("加入本单", type="primary", width="stretch"):
        codes = [ln.strip().upper() for ln in raw.splitlines() if ln.strip()]
        unknown = []
        for code in codes:
            row = skus.get(code)
            if row is None:
                unknown.append(code)
                continue
            cart[row["sku_id"]] = cart.get(row["sku_id"], 0) + 1
            st.session_state.pop(f"cq_{row['sku_id']}", None)
        if unknown:
            st.error("未识别：" + "、".join(unknown))
        if not codes:
            st.info("先在框里输一个条码，比如 SH203")
        elif len(codes) > len(unknown):
            st.session_state["scan_n"] = n + 1
            st.rerun()
with c2:
    if st.button("清空本单", width="stretch"):
        for k in list(cart):
            st.session_state.pop(f"cq_{k}", None)
            st.session_state.pop(f"cd_{k}", None)
        st.session_state["pos_cart"] = {}
        st.session_state["pos_deal"] = {}
        st.rerun()
with c3:
    st.caption(f"本单 {sum(cart.values())} 件" + ("　未结账" if cart else "　空"))

# ---------------------------------------------------------------- 本单明细
hour_opt = list(range(OPEN_H, CLOSE_H))
hour = now_hour()

total = 0.0
if cart:
    remove = None
    for sku_id, qty in list(cart.items()):
        row = names[sku_id]
        price = float(row["price"])
        salv = float(row["salvage"] or 0) or round(price * 0.5, 2)
        c1, c2, c3, c4, c5 = st.columns([3, 1.2, 1.2, 1.2, 0.8])
        c1.markdown(f"**{row['name']}**　{row['spec'] or ''}")
        c2.caption(f"单价 ¥{price:.2f}")
        new_qty = c3.number_input("件数", 0, 99, int(qty), key=f"cq_{sku_id}",
                                  label_visibility="collapsed")
        use_deal = c4.checkbox(f"临期 ¥{salv:.2f}", key=f"cd_{sku_id}",
                               value=bool(deal.get(sku_id)))
        if c5.button("移出", key=f"rm_{sku_id}", width="stretch"):
            remove = sku_id
        unit = salv if use_deal else price
        total += int(new_qty) * unit
        cart[sku_id] = int(new_qty)
        if use_deal:
            deal[sku_id] = True
        else:
            deal.pop(sku_id, None)

    if remove:
        cart.pop(remove, None)
        deal.pop(remove, None)
        st.session_state.pop(f"cq_{remove}", None)
        st.session_state.pop(f"cd_{remove}", None)
        st.rerun()

    cart = {k: v for k, v in cart.items() if v > 0}

a, b, c = st.columns([2, 1.2, 1.8])
a.metric("合计", f"¥{total:.2f}")
pay = b.radio("收款方式", ["扫码", "现金"], horizontal=True,
              label_visibility="collapsed")
if pay == "现金":
    cash = c.number_input("实收金额", 0.0, 9999.0, round(total, 2), 0.01,
                          format="%.2f", label_visibility="collapsed")
else:
    cash = total
if st.button("结账", type="primary", width="stretch",
             disabled=not cart or cash < total):
    lines = [(k, v, (names[k]["salvage"] if deal.get(k) else None))
             for k, v in cart.items()]
    res = api.checkout(lines, hour)
    items = []
    for k, v in cart.items():
        row = names[k]
        unit = float(row["salvage"] or 0) or round(float(row["price"]) * 0.5, 2)
        unit = unit if deal.get(k) else float(row["price"])
        items.append({"name": row["name"], "spec": row["spec"] or "",
                      "qty": int(v), "unit": unit, "sub": unit * int(v)})
    st.session_state["pos_receipt"] = {
        "no": f"{day.replace('-', '')[4:]}-{now_hm().replace(':', '')}",
        "at": f"{day} {now_hm()}", "pay": pay, "cash": float(cash),
        "change": float(cash) - res["amount"], "total": res["amount"],
        "items": items, "ids": res["ids"],
    }
    for k in list(cart):
        st.session_state.pop(f"cq_{k}", None)
        st.session_state.pop(f"cd_{k}", None)
    st.session_state["pos_cart"] = {}
    st.session_state["pos_deal"] = {}
    st.rerun()

rc = st.session_state.get("pos_receipt")
if rc:
    body = "\n".join(
        f"{it['name']}{('（' + it['spec'] + '）') if it['spec'] else ''}"
        f"　{it['qty']} × {it['unit']:.2f} = {it['sub']:.2f}"
        for it in rc["items"])
    slip = (f"该订多少 · 校园店\n单号 {rc['no']}　{rc['at']}\n"
            f"收款 {rc['pay']}\n" + "-" * 40 + "\n" + body +
            "\n" + "-" * 40 + f"\n合计 ¥{rc['total']:.2f}\n"
            f"实收 ¥{rc['cash']:.2f}　找零 ¥{max(0.0, rc['change']):.2f}\n"
            "谢谢光临，临期商品请当天吃完")
    with st.container(border=True):
        st.markdown("**小票**")
        st.text(slip)
        r1, r2 = st.columns([1, 1])
        r1.download_button("下载小票", slip.encode("utf-8"),
                           f"receipt_{rc['no']}.txt", "text/plain", width="stretch")
        if r2.button("作废这一单", width="stretch"):
            api.void_sale(rc.get("ids") or [])
            st.session_state.pop("pos_receipt", None)
            st.warning(f"已作废 {rc['no']}，对应销售记录已从流水删除")
            st.rerun()

st.divider()

# ---------------------------------------------------------------- 售罄 + 询价
st.subheader("售罄标记")
stock = {x["sku_id"]: x for x in api.day_close()["rows"]}
opts = [f"{k} {v['name']}" for k, v in sorted(names.items())]
with st.form("soldout"):
    c1, c2 = st.columns([2.5, 1])
    with c1:
        pick = st.selectbox("商品", opts, key="so_pick", label_visibility="collapsed")
    with c2:
        go = st.form_submit_button("登记售罄（记录当前时刻）", width="stretch")
sku_id = pick.split()[0]
cur = stock.get(sku_id, {})
st.caption(f"账面结存 {cur.get('left', 0)} 件；当前 {now_hm()}，"
           "登记后自该时刻起停止销售，剩余转入日终盘点。")
if go:
    api.record_soldout(sku_id)
    st.success(f"{names[sku_id]['name']} 记为 {now_hm()} 售罄")

st.markdown("**询价**　顾客有购买意愿但无货，单独登记，不计入销量")
inq = api.inquiry_of(sku_id)
c1, c2, c3 = st.columns([3, 1, 1])
c1.caption(f"今日登记询价：**{inq} 件**")
if c2.button("＋1 件", key=f"inq_add_{sku_id}", width="stretch"):
    api.record_inquiry(sku_id, 1)
    st.rerun()
if c3.button("－1 件", key=f"inq_del_{sku_id}", width="stretch", disabled=inq <= 0):
    api.record_inquiry(sku_id, -1)
    st.rerun()
st.caption("询价记录不进入销售流水、不调整库存，仅用于补全需求预测。")

st.divider()

# ---------------------------------------------------------------- 库存调整
st.markdown("**库存调整**")
st.caption("库存变动统一在此登记：到货记入库，报损记报废，盘点按实盘数量调平；无需审批，登记错误可反向登记一笔冲销。")
labels = {f"{r['sku_id']} {r['name']}" + (f" {r['spec']}" if r["spec"] else ""): r["sku_id"]
          for r in [dict(x) for x in connect().execute(
              "SELECT sku_id, name, spec FROM sku ORDER BY sku_id")]}
default = st.session_state.get("sku_id")
idx = next((i for i, v in enumerate(labels.values()) if v == default), 0)

with st.form("stock_move"):
    c0, c1 = st.columns([1.2, 2.4])
    kind = c0.selectbox("类型", ["到货", "报损", "盘点"])
    pick = c1.selectbox("商品", list(labels.keys()), index=idx)
    if kind == "到货":
        c2, c3 = st.columns(2)
        qty = c2.number_input("实收数量", 0, 999, 30)
        sup = c3.text_input("供货商（手填）", placeholder="日配供应商")
    elif kind == "报损":
        qty = st.number_input("报废件数", 1, 99, 2)
    else:
        real = st.number_input("实盘数量", 0, 999, 0)
    if st.form_submit_button(f"登记{kind}", width="stretch"):
        if kind == "到货":
            r = api.record_arrival(labels[pick], int(qty))
            st.success(f"{pick.split()[1]} 到货 {qty} 件" + (f"　供货商 {sup}" if sup else ""))
        elif kind == "报损":
            api.record_waste(labels[pick], int(qty))
            st.success(f"{pick.split()[1]} 报废 {qty} 件")
        else:
            r = api.record_count(labels[pick], int(real))
            st.success(f"账面 {r['book']} → 实盘 {r['real']}，调整 {r['diff']:+d}")

with st.expander("数据校正　补录漏记销量"):
    with st.form("sale"):
        pick = st.selectbox("商品", list(labels.keys()), index=idx, key="x_sku")
        qty = st.number_input("件数", 1, 999, 5)
        when = st.selectbox("时段", [hm(h) for h in hour_opt], index=now_hour(),
                            label_visibility="collapsed")
        if st.form_submit_button("记录", width="stretch"):
            r = api.record_sale(labels[pick], int(qty), hour_opt[[hm(h) for h in hour_opt].index(when)])
            st.success(f"{pick.split()[1]} 当日累计 {r['total']} 件")
