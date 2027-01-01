import json
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

import build_site
import sync_freebies


ZH_BODY = """> 说明：额度来自厂商自己的页面，领之前以厂商条款为准。

## 📑 目录

- [一、最新羊毛](#discussioncomment-1)
"""

ZH_COMMENTS = [
    {
        "databaseId": 101,
        "body": "## 一、最新羊毛\n\n> 过期活动及时撤下。\n\n**AWS Quick 新用户试用（AWS）**\n\n- 福利：新用户享 30 天 Plus 试用\n- 链接：[官网](https://aws.amazon.com/quick/)\n",
    },
    {
        "databaseId": 102,
        "body": "## 二、羊毛都长什么样\n\n按节奏分几类：\n\n| 类型 | 特点 |\n| --- | --- |\n| 每天能领 | 高频 |\n\n1. 第一条规则\n2. 第二条规则\n",
    },
    {
        "databaseId": 103,
        "body": "## 三、免费额度总表（核心）\n\n汇总如下：\n\n| 产品 / 活动 | 每天 | 每月 | 限时·新人 | 门槛 / 截止 |\n| --- | --- | --- | --- | --- |\n| [WorkBuddy](https://www.workbuddy.cn/)（腾讯） | 100 积分 | — | 限时至 `2027-01-31` | 限产品内 |\n| 测试产品 | — | — | 新人 500 积分 | 支持 `A\\|B` 与 `C` |\n\n> 规律：多数要登录才发。\n",
    },
    {
        "databaseId": 104,
        "body": "## 3.1 OpenCode：免费模型\n\n- 免费模型：`DeepSeek V4.1 Flash`、**11 个**\n",
    },
    {
        "databaseId": 105,
        "body": "## 四、这些额度怎么折算成钱才有意义\n\n这一节不应该出现在网页里。\n",
    },
]


class ParseFreebiesTests(unittest.TestCase):
    def test_parse_markdown_blocks_handles_tables_quotes_lists_and_subheads(self):
        blocks = sync_freebies.parse_markdown_blocks(
            "> 引用说明\n\n**AWS Quick**\n\n- 要点一\n- 要点二\n\n1. 步骤一\n\n| 列A | 列B |\n| --- | --- |\n| 值1 | 值2 |\n"
        )
        types = [b["type"] for b in blocks]
        self.assertEqual(types, ["quote", "subhead", "ul", "ol", "table"])
        self.assertEqual(blocks[1]["text"], "AWS Quick")
        self.assertEqual(blocks[2]["items"], ["要点一", "要点二"])
        self.assertEqual(blocks[3]["items"], ["步骤一"])
        self.assertEqual(blocks[4]["headers"], ["列A", "列B"])
        self.assertEqual(blocks[4]["rows"], [["值1", "值2"]])

    def test_split_table_row_unescapes_pipes(self):
        cells = sync_freebies.split_table_row("| 支持 `A\\|B` | [官网](https://example.com) |")
        self.assertEqual(cells, ["支持 `A|B`", "[官网](https://example.com)"])

    def test_parse_discussion_skips_valuation_and_orders_sections_by_id(self):
        doc = sync_freebies.parse_discussion(1616, ZH_BODY, list(reversed(ZH_COMMENTS)), "zh")
        self.assertEqual(doc["lang"], "zh")
        self.assertEqual(doc["source_url"], "https://github.com/ikaijua/Awesome-AITools/discussions/1616")
        titles = [s["title"] for s in doc["sections"]]
        self.assertEqual(titles, [
            "一、最新羊毛",
            "二、羊毛都长什么样",
            "三、免费额度总表（核心）",
            "3.1 OpenCode：免费模型",
        ])
        self.assertTrue(any(b["type"] == "table" and b.get("master") for b in doc["sections"][2]["blocks"]))
        self.assertTrue(all(not b.get("master", False) for b in doc["sections"][1]["blocks"]))
        self.assertNotIn("折算成钱", json.dumps(doc, ensure_ascii=False))
        self.assertNotIn("AIHOT", json.dumps(doc).upper())

    def test_parse_discussion_rejects_aihot_source_mentions(self):
        bad_comments = [{"databaseId": 1, "body": "## 一、最新羊毛\n\n来源：https://aihot.news/free-tokens\n"}]
        with self.assertRaises(ValueError):
            sync_freebies.parse_discussion(1616, ZH_BODY, bad_comments, "zh")

    def test_repo_freebies_json_files_exist_and_validate(self):
        docs = build_site.load_freebies()
        self.assertEqual(set(docs), {"zh", "en"})
        for lang, doc in docs.items():
            masters = [b for s in doc["sections"] for b in s["blocks"] if b.get("type") == "table" and b.get("master")]
            self.assertEqual(len(masters), 1, lang)
            self.assertGreaterEqual(len(masters[0]["rows"]), 5)
            self.assertNotIn("aihot", json.dumps(doc, ensure_ascii=False).lower())


class FreebiesPageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / "dist"
        cls.base = "https://example.github.io/Awesome-AITools-Site/"
        build_site.build(cls.output, cls.base)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_bilingual_pages_render_with_reciprocal_hreflang_and_filter_ui(self):
        zh = (self.output / "zh/freebies/index.html").read_text(encoding="utf-8")
        en = (self.output / "en/freebies/index.html").read_text(encoding="utf-8")
        self.assertIn('hreflang="zh-CN" href="' + self.base + 'zh/freebies/"', zh)
        self.assertIn('hreflang="en" href="' + self.base + 'en/freebies/"', zh)
        self.assertIn('hreflang="zh-CN" href="' + self.base + 'zh/freebies/"', en)
        self.assertEqual(zh.count("<h1"), 1)
        self.assertEqual(en.count("<h1"), 1)
        self.assertIn("data-freebies-table", zh)
        self.assertIn("data-freebies-search", zh)
        self.assertIn('data-freebies-filter="daily"', zh)
        self.assertIn("data-freebies-count", zh)
        self.assertIn("freebies.js", zh)
        self.assertNotIn("aihot", (zh + en).lower())
        self.assertNotIn("折算成钱才有意义", zh)
        self.assertNotIn("How to value these allowances", en)

    def test_homepage_hot_freebies_links_point_to_internal_pages(self):
        zh_home = (self.output / "index.html").read_text(encoding="utf-8")
        en_home = (self.output / "en/index.html").read_text(encoding="utf-8")
        import re
        zh_tag = re.search(r"<a\b[^>]*id=\"hotFreebies\"[^>]*>", zh_home).group(0)
        en_tag = re.search(r"<a\b[^>]*id=\"hotFreebies\"[^>]*>", en_home).group(0)
        self.assertIn('href="zh/freebies/"', zh_tag)
        self.assertIn('href="freebies/"', en_tag)
        self.assertNotIn('target="_blank"', zh_tag)
        self.assertNotIn('target="_blank"', en_tag)

    def test_sitemap_and_llms_include_freebies(self):
        tree = ET.parse(self.output / "sitemap.xml")
        urls = [e.text for e in tree.findall(".//{http://www.sitemaps.org/schemas/sitemap/0.9}loc")]
        self.assertIn(self.base + "zh/freebies/", urls)
        self.assertIn(self.base + "en/freebies/", urls)
        llms = (self.output / "llms.txt").read_text(encoding="utf-8")
        self.assertIn(self.base + "zh/freebies/", llms)
        self.assertIn(self.base + "en/freebies/", llms)

    def test_freebies_pages_strip_self_referential_web_banners(self):
        zh_html = (self.output / "zh/freebies/index.html").read_text(encoding="utf-8")
        en_html = (self.output / "en/freebies/index.html").read_text(encoding="utf-8")
        self.assertNotIn("网页版更好逛", zh_html)
        self.assertNotIn("Prefer a cleaner web view?", en_html)
        parsed = sync_freebies.parse_discussion(
            1616,
            "# Title\n\n> 正常说明\n\n> 网页版更好逛：[清单](https://ikaijua.github.io/Awesome-AITools-Site/zh/freebies/)\n\n## 一、目录",
            [{"databaseId": 1, "body": "## 一、最新羊毛\n\n正文内容"}],
            "zh",
        )
        self.assertEqual(len(parsed["intro"]), 1)
        self.assertNotIn("zh/freebies/", parsed["intro"][0]["text"])


if __name__ == "__main__":
    unittest.main()
