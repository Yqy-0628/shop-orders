# -*- coding: utf-8 -*-
"""商品档案导入的单元测试。"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import core
from core import api


class Case(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.db = self.dir / "shop.db"
        shutil.copy2(ROOT / "data" / "shop.db", self.db)
        self._old = core.DB_PATH
        core.DB_PATH = self.db
        self.conn = core.connect()

    def tearDown(self):
        self.conn.close()
        core.DB_PATH = self._old
        shutil.rmtree(self.dir, ignore_errors=True)

    def parse(self, head, rows):
        body = "\n".join([head] + rows).encode("utf-8")
        p = api.catalog_read(body)
        return api.catalog_check(p["headers"], p["rows"])


HEAD = "编号,品名,分类,规格,来源,进价,售价,处理价,保质期,条码"

class TestCatalog(Case):
    def test_template_is_parsable(self):
        p = api.catalog_read(api.catalog_template())
        checked = api.catalog_check(p["headers"], p["rows"])
        self.assertEqual(checked["missing"], [])
        self.assertEqual(checked["bad"], [])
        n = self.conn.execute("SELECT COUNT(*) FROM sku").fetchone()[0]
        self.assertEqual(len(checked["ok"]), n)
        names = {r["name"] for r in checked["ok"]}
        self.assertIn("牛奶", names)

    def test_rejects_bad_rows(self):
        checked = self.parse(HEAD, [
            "烘焙09,测试,烘焙,原味,自制,9,8,1,1,",   # 售价低于进价
            "烘焙10,测试,烘焙,原味,自制,5,9,6,1,",   # 处理价不低于进价
            "烘焙11,测试,烘焙,原味,自制,5,9,1,9,",   # 保质期超范围
            "烘焙12,测试,烘焙,原味,外送,5,9,1,1,",   # 来源不认识
            "烘焙13,测试,烘焙,原味,自制,5,9,1,1,",
            "烘焙13,重复,烘焙,原味,自制,5,9,1,1,",   # 文件内重复
        ])
        self.assertEqual(len(checked["ok"]), 1)
        self.assertEqual(len(checked["bad"]), 5)
        reasons = " ".join(b["reason"] for b in checked["bad"])
        self.assertIn("售价必须高于进价", reasons)
        self.assertIn("处理价", reasons)
        self.assertIn("保质期", reasons)
        self.assertIn("来源", reasons)
        self.assertIn("重复", reasons)

    def test_commit_updates_and_creates(self):
        checked = self.parse(HEAD, [
            "烘焙01,吐司,烘焙,原味,自制,5.5,12.5,2.5,1,SH201",   # 已有：改价
            "烘焙21,新品可颂,烘焙,巧克力,自制,6.0,13.0,0,1,",     # 新增：自动条码
        ])
        self.assertEqual(len(checked["ok"]), 2)
        res = api.catalog_commit(checked["ok"])
        self.assertEqual((res["created"], res["updated"]), (1, 1))

        old = self.conn.execute(
            "SELECT price, spec FROM sku WHERE sku_id='烘焙01'").fetchone()
        self.assertAlmostEqual(old["price"], 12.5, places=2)
        self.assertEqual(old["spec"], "原味")

        new = self.conn.execute(
            "SELECT barcode, mu, sigma, source FROM sku WHERE sku_id='烘焙21'").fetchone()
        self.assertTrue(new["barcode"].startswith("SH2"))
        self.assertEqual(new["mu"], 0)
        self.assertEqual(new["sigma"], 0)
        self.assertEqual(new["source"], "自制")

    def test_barcode_conflict_falls_back(self):
        checked = self.parse(HEAD, [
            "新1,占码,烘焙,原味,自制,5,9,0,1,SH201",   # SH201 已被吐司占用
        ])
        api.catalog_commit(checked["ok"])
        row = self.conn.execute(
            "SELECT barcode FROM sku WHERE sku_id='新1'").fetchone()
        self.assertNotEqual(row["barcode"], "SH201")
        n = self.conn.execute(
            "SELECT COUNT(*) FROM sku WHERE barcode=?", (row["barcode"],)).fetchone()[0]
        self.assertEqual(n, 1)


class TestAddOne(Case):
    def test_add_auto_numbers_and_reject(self):
        res = api.add_sku("海盐牛角包", "面包", 6, 13, 1, spec="海盐", source="自制")
        self.assertTrue(res["sku_id"].startswith("面包"))
        self.assertTrue(res["barcode"].startswith("SH2"))
        row = self.conn.execute(
            "SELECT name, mu, sigma, source, spec FROM sku WHERE sku_id=?",
            (res["sku_id"],)).fetchone()
        self.assertEqual(row["name"], "海盐牛角包")
        self.assertEqual((row["mu"], row["sigma"]), (0, 0))
        self.assertEqual((row["source"], row["spec"]), ("自制", "海盐"))

        with self.assertRaises(ValueError):
            api.add_sku("海盐牛角包", "烘焙", 6, 13, 1)      # 同名
        with self.assertRaises(ValueError):
            api.add_sku("倒挂款", "烘焙", 9, 8, 1)           # 售价低于进价
        with self.assertRaises(ValueError):
            api.add_sku("超期款", "烘焙", 6, 13, 9)          # 保质期超范围

    def test_new_category_gets_id_and_code(self):
        res = api.add_sku("冰乳酪", "冷藏", 8, 16, 3, source="进货", supplier="冷链")
        self.assertEqual(res["sku_id"], "冷藏01")
        self.assertTrue(res["barcode"].startswith("SH"))

    def test_template_header_uses_shop_words(self):
        head = api.catalog_template().decode("utf-8-sig").splitlines()[0]
        self.assertIn("品类", head)
        self.assertIn("临期价", head)
        self.assertNotIn("处理价", head)

    def test_source_accepts_wugou_and_rejects_other(self):
        sid = "面包01" if self.conn.execute(
            "SELECT 1 FROM sku WHERE sku_id='面包01'").fetchone() else None
        sku = sid or self.conn.execute(
            "SELECT sku_id FROM sku ORDER BY sku_id LIMIT 1").fetchone()[0]
        api.set_sku_meta(sku, "进货", None, "测试供货商")
        row = self.conn.execute("SELECT source FROM sku WHERE sku_id=?", (sku,)).fetchone()
        self.assertEqual(row[0], "进货")
        with self.assertRaises(ValueError):
            api.set_sku_meta(sku, "外购", None, None)


class TestOrder(Case):
    def test_grouped_by_supplier(self):
        data = api.order_list()
        names = {b["supplier"] for b in data["by_supplier"]}
        self.assertEqual(names, {"日配供应商", "鲜食供应商"})
        self.assertEqual(sum(b["kinds"] for b in data["by_supplier"]),
                         data["summary"]["purchase_kinds"])
        self.assertEqual(data["summary"]["suppliers"], 2)

    def test_csv_blocks_and_single(self):
        full = api.order_csv("purchase").decode("utf-8-sig")
        self.assertIn("供货商：日配供应商", full)
        self.assertIn("供货商：鲜食供应商", full)
        self.assertIn("合计", full)

        one = api.order_csv("purchase", supplier="日配供应商").decode("utf-8-sig")
        self.assertIn("供货商：日配供应商", one)
        self.assertNotIn("鲜食供应商", one)
        self.assertNotIn("合计", one)

    def test_catalog_supplier_column(self):
        head = "编号,品名,分类,规格,来源,进价,售价,处理价,保质期,条码,供货商"
        checked = self.parse(head, ["日配09,测试奶,日配,950ml,进货,3,6,1,3,SH109,晨光"])
        self.assertEqual(checked["ok"][0]["supplier"], "晨光")
        api.catalog_commit(checked["ok"])
        row = self.conn.execute(
            "SELECT supplier FROM sku WHERE sku_id='日配09'").fetchone()
        self.assertEqual(row["supplier"], "晨光")


if __name__ == "__main__":
    unittest.main()
