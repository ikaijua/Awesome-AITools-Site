import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import build_site
import sync_coding_plan


ZH_BODY = """> 说明：只比价格与用量，下单前以厂商购买页为准。

## ⚡ 直接看结论（30 秒抄作业）

> **一句话副标题**：有代理优先 Antigravity。

- **首选**：`Antigravity` **$19.99/月**
- **低价**：火山首两月 ¥9.9

> 🚨 以官网为准。

---

> 说明：所有链接均为官网原始地址。

## 📑 目录

- [一、近期变动](#discussioncomment-1)
"""

ZH_COMMENTS = [
    {
        "databaseId": 11,
        "body": "## 一、近期变动\n\n- 某套餐首月 ¥9.9 优惠\n",
    },
    {
        "databaseId": 12,
        "body": "## 二、Coding Plan 都长什么样\n\n| 类型 | 说明 |\n| --- | --- |\n| 订阅 | 固定月费 |\n",
    },
    {
        "databaseId": 13,
        "body": "## 三、套餐清单（核心总表）\n\n| 厂商 | 价格/月 | 备注 |\n| --- | --- | --- |\n| **[Claude Pro](https://claude.com/pricing)** | $20 | Fable 另算<br>易封号 |\n| **[Google AI Pro](https://antigravity.google/pricing)** | $19.99 | 无 5h 限额硬扛 |\n\n| 模型 | 输出 |\n| --- | --- |\n| DS Flash | ¥8 |\n",
    },
    {
        "databaseId": 14,
        "body": "## 3.1 AI IDE / 插件 Plan\n\n| 厂商 | 价格/月 | 备注 |\n| --- | --- | --- |\n| Qoder | $20 | 首月 $9.9 特惠 |\n",
    },
    {
        "databaseId": 15,
        "body": "## 3.2 国内厂商\n\n| 厂商 | 档位 | 模型 |\n| --- | --- | --- |\n| 智谱 | ¥118 | GLM-5.4 多模态 |\n",
    },
]


class ParseCodingPlanTests(unittest.TestCase):
    def test_parse_extracts_quick_picks_intro_sections_and_filter_tables(self):
        doc = sync_coding_plan.parse_coding_plan_discussion(981, ZH_BODY, list(reversed(ZH_COMMENTS)), "zh", "2026-12-31")
        self.assertEqual(doc["number"], 981)
        self.assertEqual(doc["source_updated_at"], "2026-12-31")
        self.assertEqual(doc["title"], "全球主流 Coding Plan 价格与用量对比")
        self.assertTrue(any("Antigravity" in item for b in doc["quick_picks"] if b["type"] == "ul" for item in b["items"]))
        self.assertTrue(doc["intro"] and "只比价格与用量" in doc["intro"][0]["text"])
        self.assertTrue(any(b["type"] == "quote" and "以官网为准" in b["text"] for b in doc["quick_picks"]))
        self.assertFalse(any("以官网为准" in str(b) and b["type"] == "quote" and b["text"].startswith("🚨") is False and "下单前以厂商购买页" in b["text"] for b in doc["quick_picks"]))
        titles = [s["title"] for s in doc["sections"]]
        self.assertEqual(titles, ["一、近期变动", "二、Coding Plan 都长什么样", "三、套餐清单（核心总表）", "3.1 AI IDE / 插件 Plan", "3.2 国内厂商"])
        filtered = [
            b for s in doc["sections"] for b in s["blocks"]
            if b["type"] == "table" and b.get("filters")
        ]
        self.assertEqual([b["table_kind"] for b in filtered], ["model", "ide", "china"])
        self.assertEqual(filtered[0]["rows"][0][2], "Fable 另算<br>易封号")

    def test_validate_rejects_row_width_mismatch_and_aihot(self):
        doc = sync_coding_plan.parse_coding_plan_discussion(981, ZH_BODY, ZH_COMMENTS, "zh")
        bad = json.loads(json.dumps(doc, ensure_ascii=False))
        for s in bad["sections"]:
            for b in s["blocks"]:
                if b.get("filters"):
                    b["rows"][0].append("extra")
                    break
            else:
                continue
            break
        with self.assertRaises(ValueError):
            sync_coding_plan.validate_coding_plan_doc(bad)
        bad2 = json.loads(json.dumps(doc, ensure_ascii=False))
        bad2["sections"][0]["title"] = "https://aihot.news"
        with self.assertRaises(ValueError):
            sync_coding_plan.validate_coding_plan_doc(bad2)

    def test_inline_renderer_handles_br_nested_bold_links_and_escapes_html(self):
        html = build_site.render_coding_plan_inline("**[Claude Pro](https://claude.com/pricing)**（$20）<br>第二行 & <b>x</b>")
        self.assertIn('<strong><a href="https://claude.com/pricing" target="_blank" rel="noopener">Claude Pro</a></strong>', html)
        self.assertIn("<br>", html)
        self.assertNotIn("**", html)
        self.assertNotIn("<b>x</b>", html)
        self.assertIn("&lt;b&gt;x&lt;/b&gt;", html)

    def test_repo_json_snapshots_are_valid(self):
        docs = build_site.load_coding_plan()
        self.assertEqual(set(docs), {"zh", "en"})
        self.assertGreaterEqual(len(docs["zh"]["sections"]), 8)
        self.assertGreaterEqual(len(docs["en"]["sections"]), 8)


class CodingPlanPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / "dist"
        cls.base = "https://example.github.io/Awesome-AITools-Site/"
        build_site.build(cls.output, cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_bilingual_pages_render_with_hreflang_and_filters(self):
        zh = (self.output / "zh/coding-plan/index.html").read_text(encoding="utf-8")
        en = (self.output / "en/coding-plan/index.html").read_text(encoding="utf-8")
        self.assertIn('hreflang="zh-CN" href="' + self.base + 'zh/coding-plan/"', zh)
        self.assertIn('hreflang="en" href="' + self.base + 'en/coding-plan/"', en)
        self.assertIn('hreflang="zh-CN" href="' + self.base + 'zh/coding-plan/"', en)
        self.assertEqual(zh.count("<h1"), 1)
        self.assertEqual(en.count("<h1"), 1)
        self.assertIn('id="top-picks"', zh)
        self.assertIn("data-cp-table", zh)
        self.assertIn("data-cp-search", zh)
        self.assertIn('data-cp-filter="no5h"', zh)
        self.assertIn("data-cp-count", zh)
        self.assertIn("coding-plan.js", zh)
        self.assertIn('hreflang="en" href="' + self.base + 'en/coding-plan/"', en)
        self.assertNotIn("data-cp-table", (self.output / "zh/freebies/index.html").read_text(encoding="utf-8"))

    def test_nav_homepage_sitemap_and_llms_include_coding_plan(self):
        zh_home = (self.output / "index.html").read_text(encoding="utf-8")
        en_home = (self.output / "en/index.html").read_text(encoding="utf-8")
        self.assertIn('href="zh/coding-plan/"', zh_home)
        self.assertIn('href="coding-plan/"', en_home)
        self.assertIn('id="hotCodingPlan"', zh_home)
        self.assertIn('id="hotCodingPlan"', en_home)

        tree = ET.parse(self.output / "sitemap.xml")
        urls = [e.text for e in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertIn(self.base + "zh/coding-plan/", urls)
        self.assertIn(self.base + "en/coding-plan/", urls)
        llms = (self.output / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(self.base + "zh/coding-plan/", llms)
        self.assertIn(self.base + "en/coding-plan/", llms)


if __name__ == "__main__":
    unittest.main()
