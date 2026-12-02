# -*- coding: utf-8 -*-
"""把商品品类从内部旧值（日配/烘焙/饮品/鲜食）改到门店口径（面包/饮品/轻食）。

只改 sku.category，不动 sku_id、条码与历史流水：
编号是历史编码，不再承担品类含义；条码贴在包装上，改了要重印，所以保持不变。
可重复执行。
"""
import os
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "shop.db"

MAP = {
    "烘焙01": "面包", "烘焙02": "面包", "烘焙03": "面包", "烘焙04": "面包", "烘焙05": "面包",
    "日配04": "面包",                       # 面包片
    "鲜食01": "面包", "鲜食02": "面包", "鲜食05": "面包",   # 三明治、饭团、热压卷
    "饮品01": "饮品", "饮品02": "饮品", "饮品03": "饮品", "饮品04": "饮品", "饮品05": "饮品",
    "日配01": "饮品", "日配02": "饮品",     # 牛奶、酸奶
    "鲜食03": "轻食", "鲜食04": "轻食",     # 沙拉、关东煮
    "日配03": "轻食", "日配05": "轻食",     # 鸡蛋、火腿
}


def main():
    c = sqlite3.connect(DB)
    changed = 0
    for sid, cat in MAP.items():
        row = c.execute("SELECT category FROM sku WHERE sku_id=?", (sid,)).fetchone()
        if row is None:
            print("跳过（库里没有）", sid)
            continue
        if row[0] != cat:
            c.execute("UPDATE sku SET category=? WHERE sku_id=?", (cat, sid))
            changed += 1
    c.commit()
    print("改了", changed, "款")
    for cat, n in c.execute("SELECT category, COUNT(*) FROM sku GROUP BY category ORDER BY category"):
        print(f"  {cat}: {n} 款")
    print("来源：")
    for s, n in c.execute("SELECT source, COUNT(*) FROM sku GROUP BY source"):
        print(f"  {s}: {n}")


if __name__ == "__main__":
    main()
