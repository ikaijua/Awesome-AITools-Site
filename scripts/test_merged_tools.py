import json
from pathlib import Path
import tempfile
import unittest

import build_site


class CatalogRenameTests(unittest.TestCase):
    def test_combined_names_keep_one_page_and_previous_urls(self):
        groups = {
            "chatgpt": ("ChatGPT / Codex", "codex"),
            "claude": ("Claude / Claude Code", "claude-code"),
            "gemini": ("Gemini / Antigravity", "antigravity"),
            "yuanbao": ("WorkBuddy / 腾讯元宝", "workbuddy"),
        }
        snapshot = json.loads((build_site.ROOT / 'site/data.json').read_text())
        for lang in ('zh', 'en'):
            for combined, _ in groups.values():
                name = combined.replace("腾讯元宝", "Tencent Yuanbao") if lang == 'en' else combined
                parts = name.split(' / ')
                snapshot[lang] = [t for t in snapshot[lang] if t['name'] not in parts + [name]]
                snapshot[lang].append({'name': name})
        pelicans = build_site.load_pelicans(snapshot)
        for lang in ('zh', 'en'):
            for name, _ in list(groups.values())[:3]:
                self.assertTrue(pelicans['tools'][lang][name])
        routes, names, by_name, featured = build_site.tool_routes(snapshot)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            build_site.write_tool_redirects(root, snapshot, 'https://example.org/list/')
            for slug, (combined, previous) in groups.items():
                self.assertIn(slug, featured)
                for lang in ('zh', 'en'):
                    name = combined.replace("腾讯元宝", "Tencent Yuanbao") if lang == 'en' else combined
                    self.assertEqual(names[slug][lang], name)
                    self.assertEqual(by_name[lang][name], f'{lang}/tools/{slug}/')
                    self.assertNotIn(previous, routes)
                    old = 'workbuddy-19b632' if lang == 'en' and slug == 'yuanbao' else previous
                    text = (root / lang / 'tools' / old / 'index.html').read_text()
                    target = f'https://example.org/list/{lang}/tools/{slug}/'
                    self.assertIn(f'content="0;url={target}"', text)
                    self.assertIn(f'rel="canonical" href="{target}"', text)
            self.assertTrue((root / 'en/tools/tencent-yuanbao/index.html').exists())

    def test_unrelated_missing_tool_still_fails(self):
        data = json.loads((build_site.ROOT / 'site/data.json').read_text())
        data['zh'] = [t for t in data['zh'] if t['name'] != 'Cursor']
        with self.assertRaisesRegex(ValueError, 'zh/cursor: Cursor'):
            build_site.tool_routes(data)
