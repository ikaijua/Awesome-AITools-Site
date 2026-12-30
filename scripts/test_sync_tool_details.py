import unittest

import sync_tool_details


class ExtractProsConsTests(unittest.TestCase):
    def test_main_body_pros_bullets_strip_links_and_metadata(self):
        body = (
            "> 本帖持续维护\n\n**独特优势**\n\n"
            "- **成本效率**：中档模型成本约为旗舰的五分之一。[官方说明](https://example.com/a)\n"
            "- 图像生成与改图集中在一处，便于连续迭代。\n"
            "- **谁测的**：某某评测机构\n\n"
            "## 目录\n\n1. [独特优势](https://github.com/x/y/discussions/1#discussioncomment-99)\n"
        )
        pros, cons = sync_tool_details.extract_pros_cons(body, [])
        self.assertEqual(pros[0], '成本效率：中档模型成本约为旗舰的五分之一。')
        self.assertIn('图像生成与改图集中在一处，便于连续迭代。', pros)
        self.assertFalse(any('谁测的' in p or 'discussioncomment' in p or '创始人' in p for p in pros))
        self.assertEqual(cons, [])

    def test_comment_sections_and_faq_limitations(self):
        main = "ChatGPT 是 AI 助手。\n\n**独特优势**\n- 推理能力强。"
        comments = [
            "### 客观提醒：地区限制与账号风控\n\n- 中国大陆不在支持地区，直连不可用。\n- 代理 IP 不一致容易触发风控。",
            "### 常见问题 FAQ\n\n**Q：在中国大陆能用吗？**\nA：官方不支持中国大陆地区，访问和支付都有风控风险。\n\n**Q：怎么选套餐？**\nA：日常写作用标准版即可。",
        ]
        pros, cons = sync_tool_details.extract_pros_cons(main, comments)
        self.assertIn('推理能力强。', pros)
        self.assertTrue(any('中国大陆' in c and '不支持' in c or '直连不可用' in c for c in cons), cons)
        self.assertFalse(any('日常写作用标准版即可' in c for c in cons), cons)

    def test_numbered_lists_and_feature_fallback(self):
        comments = [
            "### 它能干什么\n\n1. 支持跨文件代码修改与重构\n2. 内置终端命令执行\n",
            "### 权限、数据与实际限制\n\n1. 敏感目录默认禁止写入\n2. 企业功能需付费订阅\n",
        ]
        pros, cons = sync_tool_details.extract_pros_cons("简介", comments)
        self.assertEqual(pros[:2], ['支持跨文件代码修改与重构', '内置终端命令执行'])
        self.assertEqual(cons[:2], ['敏感目录默认禁止写入', '企业功能需付费订阅'])

    def test_english_pros_and_limitations(self):
        comments = [
            "### Strengths\n\n- Fast local execution and offline mode\n- Supports plugins",
            "### Known Limitations\n\n- Requires macOS 14 or later\n- No official Linux build",
        ]
        pros, cons = sync_tool_details.extract_pros_cons("", comments, lang="en")
        self.assertIn("Fast local execution and offline mode", pros)
        self.assertIn("Requires macOS 14 or later", cons)

    def test_no_detail_data_returns_empty_lists(self):
        self.assertEqual(sync_tool_details.extract_pros_cons("", []), ([], []))

    def test_build_tool_details_keys_by_tool_name_and_keeps_detail_url(self):
        data = {
            'zh': [{'name': 'Claude', 'more': 'https://github.com/ikaijua/Awesome-AITools/discussions/1104'}, {'name': 'NoDoc', 'more': ''}],
            'en': [{'name': 'Claude', 'more': 'https://github.com/ikaijua/Awesome-AITools/discussions/2200'}],
        }
        disc = {
            1104: {'number': 1104, 'body': '**独特优势**\n- 代码能力强。'},
            2200: {'number': 2200, 'body': '**Strengths**\n- Strong coding ability.'},
        }
        out = sync_tool_details.build_tool_details(data, disc, {})
        self.assertEqual(out['zh']['Claude']['detailUrl'], 'https://github.com/ikaijua/Awesome-AITools/discussions/1104')
        self.assertIn('代码能力强。', out['zh']['Claude']['pros'])
        self.assertNotIn('NoDoc', out['zh'])
        self.assertIn('Strong coding ability.', out['en']['Claude']['pros'])

    def test_discussion_number_from_url(self):
        self.assertEqual(sync_tool_details.discussion_number_from_url('https://github.com/ikaijua/Awesome-AITools/discussions/1079'), 1079)
        self.assertIsNone(sync_tool_details.discussion_number_from_url('https://example.com/page'))


if __name__ == '__main__':
    unittest.main()
