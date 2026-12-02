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

ui.page("收银", "🧾")
ui.guard()

st.title("收银台")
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
n = st.session_state.setdefault("scan_n", 0)

st.caption(f"{day}　时刻自动取当前 {now_hm()}（北京时间）　单价取商品档案，改价到设置页")

# ---------------------------------------------------------------- 扫码
raw = st.text_area("扫码区", height=100, key=f"scan_box_{n}",
                   placeholder="扫码枪连扫，一行一个码；手动输入后用回车换行",
                   label_visibility="collapsed")
c1, c2, c3, c4 = st.columns([1, 1, 1, 2.4])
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
        if codes and len(codes) > len(unknown):
            st.session_state["scan_n"] = n + 1
            st.rerun()
with c2:
    if st.button("挂单", width="stretch", disabled=not cart):
        holds = st.session_state.setdefault("pos_holds", [])
        holds.append({"at": now_hm(), "cart": dict(cart), "deal": dict(deal)})
        st.session_state["pos_holds"] = holds[-8:]
        for k in list(cart):
            st.session_state.pop(f"cq_{k}", None)
            st.session_state.pop(f"cd_{k}", None)
        st.session_state["pos_cart"] = {}
        st.session_state["pos_deal"] = {}
        st.rerun()
with c3:
    if st.button("清空本单", width="stretch", disabled=not cart):
        for k in list(cart):
            st.session_state.pop(f"cq_{k}", None)
            st.session_state.pop(f"cd_{k}", None)
        st.session_state["pos_cart"] = {}
        st.session_state["pos_deal"] = {}
        st.rerun()
with c4:
    st.caption(f"本单 {sum(cart.values())} 件" + ("" if cart else "　未结账"))
st.caption("加入本单＝把扫到的码放进这一单待结账；挂单＝顾客还没付、先把这单存着，回头能取回；"
           "清空本单＝这一单整个不要了；表格里的「移出」＝只拿掉某一款。"
           "结完账发现扫错了，用小票旁的「作废这一单」把刚写的销售删掉。")

holds = st.session_state.get("pos_holds") or []
if holds:
    with st.expander(f"挂起的单（{len(holds)} 张）"):
        pick_hold = st.selectbox("取哪一张",
                                 [f"{h['at']}　{sum(h['cart'].values())} 件" for h in holds])
        h1, h2 = st.columns([1, 3])
        if h1.button("取回", width="stretch"):
            h = holds[[f"{x['at']}　{sum(x['cart'].values())} 件" for x in holds].index(pick_hold)]
            st.session_state["pos_cart"] = dict(h["cart"])
            st.session_state["pos_deal"] = dict(h["deal"])
            st.session_state["pos_holds"] = [x for x in holds if x is not h]
            st.rerun()
        if h2.button("丢弃这张", width="stretch"):
            st.session_state["pos_holds"] = [x for x in holds
                                            if f"{x['at']}　{sum(x['cart'].values())} 件" != pick_hold]
            st.rerun()

# ---------------------------------------------------------------- 本单明细
hour_opt = list(range(OPEN_H, CLOSE_H))
hour = now_hour()

if cart:
    total = 0.0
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
        cash = c.number_input("顾客给多少", 0.0, 9999.0, round(total, 2), 0.01,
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
            st.warning(f"已作废 {rc['no']}，这几行销售已从流水里删掉")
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
        go = st.form_submit_button("标记售罄（记下此刻）", width="stretch")
sku_id = pick.split()[0]
cur = stock.get(sku_id, {})
st.caption(f"账面剩余 {cur.get('left', 0)} 件；现在 {now_hm()}，"
           "标记后从此刻起不再卖，剩余进打烊盘点。卖完点一下就行。")
if go:
    api.record_soldout(sku_id)
    st.success(f"{names[sku_id]['name']} 记为 {now_hm()} 售罄")

st.markdown("**询价**　顾客想买但没货，单独记，不算销量")
inq = api.inquiry_of(sku_id)
c1, c2, c3 = st.columns([3, 1, 1])
c1.caption(f"今日这款被问：**{inq} 件**")
if c2.button("＋1 件", key=f"inq_add_{sku_id}", width="stretch"):
    api.record_inquiry(sku_id, 1)
    st.rerun()
if c3.button("－1 件", key=f"inq_del_{sku_id}", width="stretch", disabled=inq <= 0):
    api.record_inquiry(sku_id, -1)
    st.rerun()
st.caption("询价不进流水、不动库存，只用于把「被压住的需求」补回预测。")

st.divider()

# ---------------------------------------------------------------- 到货/报损/盘点
st.markdown("**库存变动**")
st.caption("到货、报损、盘点都是给库存记一笔，不审批、不确认；记错了可以再记一笔冲掉。")
t1, t2, t3 = st.tabs(["到货登记", "报损登记", "盘点校正"])
labels = {f"{r['sku_id']} {r['name']}" + (f" {r['spec']}" if r["spec"] else ""): r["sku_id"]
          for r in [dict(x) for x in connect().execute(
              "SELECT sku_id, name, spec FROM sku ORDER BY sku_id")]}
default = st.session_state.get("sku_id")
idx = next((i for i, v in enumerate(labels.values()) if v == default), 0)

with t1:
    with st.form("arrival"):
        pick = st.selectbox("商品", list(labels.keys()), index=idx)
        c1, c2 = st.columns(2)
        qty = c1.number_input("实收数量", 0, 999, 30)
        sup = c2.text_input("供货商（手填）", placeholder="日配供应商")
        if st.form_submit_button("记一笔到货", width="stretch"):
            r = api.record_arrival(labels[pick], int(qty))
            nm = pick.split()[1]
            st.success(f"{nm} 到货 {qty} 件" + (f"　供货商 {sup}" if sup else "")
                       + (f"　（原在途 {r['expected']}，差 {r['diff']:+d}）"
                          if r["diff"] else ""))

with t2:
    with st.form("waste"):
        pick = st.selectbox("商品", list(labels.keys()), index=idx)
        qty = st.number_input("报废件数", 1, 99, 2)
        if st.form_submit_button("登记报损", width="stretch"):
            api.record_waste(labels[pick], int(qty))
            st.success(f"{pick.split()[1]} 报废 {qty} 件")

with t3:
    with st.form("count"):
        pick = st.selectbox("商品", list(labels.keys()), index=idx)
        real = st.number_input("实盘数量", 0, 999, 0)
        if st.form_submit_button("按实盘调平", width="stretch"):
            r = api.record_count(labels[pick], int(real))
            st.success(f"账面 {r['book']} → 实盘 {r['real']}，调整 {r['diff']:+d}")

with st.expander("数据校正　漏记的销量补录"):
    with st.form("sale"):
        pick = st.selectbox("商品", list(labels.keys()), index=idx, key="x_sku")
        qty = st.number_input("件数", 1, 999, 5)
        when = st.selectbox("时段", [hm(h) for h in hour_opt], index=now_hour(),
                            label_visibility="collapsed")
        if st.form_submit_button("记录", width="stretch"):
            r = api.record_sale(labels[pick], int(qty), hour_opt[[hm(h) for h in hour_opt].index(when)])
            st.success(f"{pick.split()[1]} 当日累计 {r['total']} 件")
