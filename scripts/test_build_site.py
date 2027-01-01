from html.parser import HTMLParser
import json
from pathlib import Path
import re
import tempfile
import unittest
from urllib.parse import unquote, urljoin, urlsplit
import xml.etree.ElementTree as ET

import build_site
import build_og


class Page(HTMLParser):
    def __init__(self, text):
        super().__init__()
        self.links, self.canonicals, self.alternates, self.scripts, self.meta = [], [], {}, [], []
        self.feeds = []
        self.ids, self.names = set(), []
        self.description = ""
        self.robots = ""
        self.language = ""
        self.title = ""
        self.h1 = ""
        self.h1_count = 0
        self.active = None
        self.feed(text)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if 'id' in a:
            self.ids.add(a['id'])
        if tag == 'html':
            self.language = a.get('lang')
        if tag == 'h1':
            self.h1_count += 1
        is_feed = tag == 'link' and a.get('rel') == 'alternate' and a.get('type') in {'application/atom+xml', 'application/feed+json'}
        if tag in {'a', 'link'} and 'href' in a and not is_feed:
            self.links.append(a['href'])
        if is_feed:
            self.feeds.append(a['href'])
        if tag in {'img', 'script'} and 'src' in a:
            self.links.append(a['src'])
        if tag == 'link' and a.get('rel') == 'canonical':
            self.canonicals.append(a['href'])
        if tag == 'link' and a.get('rel') == 'alternate' and 'hreflang' in a:
            self.alternates[a['hreflang']] = a['href']
        if tag == 'meta' and a.get('name') == 'description':
            self.description = a.get('content', '')
        if tag == 'meta' and a.get('name') == 'robots':
            self.robots = a.get('content', '')
        if tag == 'meta':
            self.meta.append((a.get('name') or a.get('property'), a))
        if tag in {'title', 'h3', 'h1'} or tag == 'script' and a.get('type') in {'application/json', 'application/ld+json'}:
            self.active = [tag, a.get('type'), '']

    def handle_data(self, value):
        if self.active:
            self.active[2] += value

    def handle_endtag(self, tag):
        if self.active and self.active[0] == tag:
            if tag == 'h3':
                self.names.append(self.active[2])
            elif tag == 'title':
                self.title = self.active[2]
            elif tag == 'h1':
                self.h1 = self.active[2]
            elif tag == 'script':
                self.scripts.append(json.loads(self.active[2]))
            self.active = None


class BuiltSiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.output = Path(cls.temp.name) / 'dist'
        cls.base = 'https://example.github.io/Awesome-AITools-Site/'
        cls.summary = build_site.build(cls.output, cls.base)
        cls.data = json.loads((build_site.ROOT / 'site/data.json').read_text())
        _, redirects = build_site.curated_tools(cls.data)
        cls.pages = {}
        # Google ownership-verification HTML files are assets, not indexed pages.
        for path in cls.output.rglob('index.html'):
            relative = path.relative_to(cls.output).as_posix()
            url = cls.base + relative.removesuffix('index.html')
            if relative.removesuffix('index.html') in redirects:
                continue
            cls.pages[url] = Page(path.read_text())

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_redirects_resolve_directly_to_canonical_tool_pages(self):
        _, redirects = build_site.curated_tools(self.data)
        sitemap = (self.output / 'sitemap.xml').read_text()
        for path, target in redirects.items():
            html = (self.output / path / 'index.html').read_text()
            self.assertIn(self.base + target, self.pages)
            self.assertIn(f'http-equiv="refresh" content="0;url={self.base}{target}"', html)
            self.assertIn(f'rel="canonical" href="{self.base}{target}"', html)
            self.assertNotIn(self.base + path, sitemap)

    def test_every_tool_is_readable_without_javascript(self):
        for lang in ('zh', 'en'):
            actual = []
            for url, page in self.pages.items():
                if f'/{lang}/categories/' in url:
                    actual.extend(page.names)
            self.assertCountEqual(actual, [tool['name'] for tool in self.data[lang]])
        self.assertGreater(len(self.pages[self.base].names), 0)
        self.assertGreater(len(self.pages[self.base + 'en/'].names), 0)

    def test_all_internal_links_and_assets_resolve_on_pages_subpath(self):
        prefix = urlsplit(self.base).path
        for current, page in self.pages.items():
            for href in page.links:
                target = urlsplit(urljoin(current, href))
                if target.netloc != urlsplit(self.base).netloc:
                    continue
                self.assertTrue(target.path.startswith(prefix), (current, href))
                path = self.output / unquote(target.path.removeprefix(prefix))
                if target.path.endswith('/'):
                    path /= 'index.html'
                self.assertTrue(path.is_file(), (current, href, str(path)))
                if target.fragment and path.suffix == '.html':
                    target_page = Page(path.read_text())
                    self.assertIn(target.fragment, target_page.ids, (current, href))

    def test_sitemap_and_page_canonicals_match_exactly(self):
        tree = ET.parse(self.output / 'sitemap.xml')
        urls = [element.text for element in tree.findall('.//{http://www.sitemaps.org/schemas/sitemap/0.9}loc')]
        indexable_urls = {u for u, page in self.pages.items() if 'noindex' not in page.robots}
        noindex_urls = set(self.pages) - indexable_urls
        self.assertCountEqual(urls, indexable_urls)
        self.assertFalse(noindex_urls & set(urls))
        self.assertTrue(noindex_urls, 'Expected non-whitelist tool pages to carry noindex')
        self.assertEqual(len(set(urls)), len(urls))
        for url, page in self.pages.items():
            self.assertEqual(page.canonicals, [url])
            self.assertEqual(page.h1_count, 1)
            self.assertTrue(page.description)
        self.assertEqual(len({page.title for page in self.pages.values()}), len(self.pages))

    def test_language_alternates_are_reciprocal_and_exist(self):
        for url, page in self.pages.items():
            self.assertIn(url, page.alternates.values())
            for code, target in page.alternates.items():
                self.assertIn(target, self.pages)
                if code != 'x-default':
                    self.assertEqual(self.pages[target].language, code)
                    self.assertEqual(self.pages[target].alternates[page.language], url)

    def test_every_page_advertises_the_new_entry_feed(self):
        expected = [self.base + 'feed.xml', self.base + 'feed.json']
        for url, page in self.pages.items():
            self.assertEqual(page.feeds, expected, url)

    def test_json_payload_is_safe_in_html(self):
        self.assertNotIn('</script>', build_site.script_json({'value': '</script><script>alert(1)</script>'}))

    def test_robots_allow_ai_crawlers_and_point_at_sitemap(self):
        # Shipped on subpaths too: inert for crawlers there, but it documents the
        # policy and becomes effective the moment a custom domain is attached.
        robots = (self.output / 'robots.txt').read_text()
        for bot in ('GPTBot', 'ClaudeBot', 'PerplexityBot'):
            self.assertIn(bot, robots)
        self.assertIn(f'Sitemap: {self.base}sitemap.xml', robots)
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'dist'
            build_site.build(output, 'https://example.org/')
            self.assertIn('Sitemap: https://example.org/sitemap.xml', (output / 'robots.txt').read_text())

    def test_llms_full_catalog_lists_every_entry(self):
        text = (self.output / 'llms-full.txt').read_text()
        for language in ('zh', 'en'):
            for tool in self.data[language][:5]:
                self.assertIn(tool['name'], text)
        self.assertIn('llms-full.txt', (self.output / 'llms.txt').read_text())

    def test_category_pages_carry_faq_schema(self):
        page = (self.output / 'zh/categories/ai-coding/index.html').read_text()
        schema = json.loads(re.search(r'<script type="application/ld\+json">(\{"@context": "https://schema.org", "@type": "FAQPage".*?)</script>', page, re.S).group(1))
        self.assertGreaterEqual(len(schema['mainEntity']), 3)
        for item in schema['mainEntity']:
            self.assertTrue(item['acceptedAnswer']['text'])

    def test_open_graph_and_twitter_cards_use_existing_images(self):
        build_og.build(self.output, self.base)
        for url, page in self.pages.items():
            image = next((meta.get('content') for name, meta in page.meta if name == 'og:image'), None)
            self.assertTrue(image and image.startswith(self.base), url)
            self.assertTrue((self.output / image.removeprefix(self.base)).is_file(), image)
            card = next((meta.get('content') for name, meta in page.meta if name == 'twitter:card'), None)
            self.assertEqual(card, 'summary_large_image', url)

    def test_sitemap_carries_snapshot_lastmod(self):
        tree = ET.parse(self.output / 'sitemap.xml')
        ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
        issues = {self.base + f"zh/weekly/{item['slug']}/": item['date'] for item in build_site.load_weekly_issues()}
        latest_weekly = max(issues.values()) if issues else None
        practices = {self.base + f"zh/best-practices/{item['slug']}/": item['date'] for item in build_site.load_best_practices()}
        latest_practice = max(practices.values()) if practices else None
        urls = tree.findall(f'.//{ns}url')
        self.assertGreater(len(urls), 0)
        for url in urls:
            loc = url.find(f'{ns}loc').text
            lastmod = url.find(f'{ns}lastmod').text
            if loc in issues:
                self.assertEqual(lastmod, issues[loc], loc)
            elif loc == self.base + 'zh/weekly/' and latest_weekly:
                self.assertEqual(lastmod, latest_weekly, loc)
            elif loc in practices:
                self.assertEqual(lastmod, practices[loc], loc)
            elif loc == self.base + 'zh/best-practices/' and latest_practice:
                self.assertEqual(lastmod, latest_practice, loc)
            else:
                self.assertEqual(lastmod, self.data['meta']['updatedAt'], loc)

    def test_llms_txt_lists_every_category_once_per_language(self):
        text = (self.output / 'llms.txt').read_text()
        self.assertIn(self.data['meta']['repository'], text)
        for lang in ('zh', 'en'):
            names = {tool['category'] for tool in self.data[lang]}
            for name in names:
                self.assertIn(f'[{name}](', text)

    def test_category_pages_expose_itemlist_jsonld(self):
        for url, page in self.pages.items():
            if '/categories/' not in url:
                continue
            lists = [script for script in page.scripts if script.get('@type') == 'ItemList']
            self.assertEqual(len(lists), 1, url)
            self.assertTrue(lists[0]['itemListElement'])

    def test_allowlisted_tools_get_pages_with_application_schema(self):
        spec, _ = build_site.curated_tools(self.data)
        data_names = {lang: {tool['name'] for tool in self.data[lang]} for lang in ('zh', 'en')}
        expected = 0
        for slug, entry in spec.items():
            for lang in ('zh', 'en'):
                name = entry.get('en', entry['zh']) if lang == 'en' else entry['zh']
                if name not in data_names[lang]:
                    continue
                expected += 1
                url = self.base + f'{lang}/tools/{slug}/'
                self.assertIn(url, self.pages, slug)
                page = self.pages[url]
                self.assertIn(name, page.title, slug)
                self.assertEqual(page.h1_count, 1, slug)
                apps = [script for script in page.scripts if script.get('@type') == 'SoftwareApplication']
                self.assertEqual([app['name'] for app in apps], [name], slug)
        self.assertGreater(expected, 50)

    def test_category_and_homepage_cards_link_to_tool_pages(self):
        for tool in self.data['zh']:
            if tool['name'] == 'Cursor':
                category_url = self.base + 'zh/categories/ai-coding/'
                resolved = {urljoin(category_url, href) for href in self.pages[category_url].links}
                self.assertIn(self.base + 'zh/tools/cursor/', resolved)
        resolved = {urljoin(self.base, href) for href in self.pages[self.base].links}
        self.assertIn(self.base + 'zh/tools/chatgpt/', resolved)

    def test_new_upstream_category_gets_a_stable_link(self):
        data = {'zh': [{'category': '未来分类'}], 'en': []}
        routes = build_site.category_routes(data)
        self.assertEqual(routes, build_site.category_routes(data))
        self.assertTrue(routes['zh']['未来分类'].startswith('zh/categories/category-'))

    def test_weekly_index_and_issue_pages_render_and_link_cleanly(self):
        issues = build_site.load_weekly_issues()
        self.assertGreaterEqual(len(issues), 1)
        index_url = self.base + 'zh/weekly/'
        self.assertIn(index_url, self.pages)
        self.assertEqual(self.pages[index_url].h1_count, 1)
        home_links = {urljoin(self.base, href) for href in self.pages[self.base].links}
        self.assertIn(index_url, home_links)
        latest_url = self.base + f"zh/weekly/{issues[0]['slug']}/"
        self.assertIn(latest_url, home_links)
        for issue in issues:
            issue_url = self.base + f"zh/weekly/{issue['slug']}/"
            self.assertIn(issue_url, self.pages)
            page = self.pages[issue_url]
            self.assertEqual(page.h1_count, 1)
            self.assertIn('toc', page.ids)
            for item in issue['items']:
                self.assertIn(item['id'], page.ids)
            articles = [script for script in page.scripts if script.get('@type') == 'NewsArticle']
            self.assertEqual(len(articles), 1, issue_url)
            self.assertEqual(articles[0]['headline'], issue['title'])
        self.assertIn(index_url, (self.output / 'llms.txt').read_text())

    def test_best_practices_index_and_article_pages_render_and_link_cleanly(self):
        articles = build_site.load_best_practices()
        self.assertGreaterEqual(len(articles), 1)
        index_url = self.base + 'zh/best-practices/'
        self.assertIn(index_url, self.pages)
        self.assertEqual(self.pages[index_url].h1_count, 1)
        home_links = {urljoin(self.base, href) for href in self.pages[self.base].links}
        self.assertIn(index_url, home_links)
        latest_url = self.base + f"zh/best-practices/{articles[0]['slug']}/"
        index_links = {urljoin(index_url, href) for href in self.pages[index_url].links}
        self.assertIn(latest_url, index_links)
        for article in articles:
            article_url = self.base + f"zh/best-practices/{article['slug']}/"
            self.assertIn(article_url, self.pages)
            page = self.pages[article_url]
            self.assertEqual(page.h1_count, 1)
            self.assertIn('toc', page.ids)
            for section in article['sections']:
                self.assertIn(section['id'], page.ids)
            if article.get('transcript'):
                self.assertIn(article['transcript'].get('id', 'full-transcript'), page.ids)
                for chapter in article['transcript'].get('chapters', []):
                    self.assertIn(chapter['id'], page.ids)
            if article.get('lead_note'):
                raw_article = (self.output / f"zh/best-practices/{article['slug']}/index.html").read_text(encoding='utf-8')
                pos_lead = raw_article.index('class="bp-lead"')
                for marker in ('class="bp-speaker-box"', 'class="bp-quick-links"', 'class="bp-stats"', 'class="bp-thesis"', 'class="bp-figure bp-hero-figure"', 'class="bp-section"'):
                    if marker in raw_article:
                        self.assertLess(pos_lead, raw_article.index(marker), f"{article['slug']}: bp-lead must appear before {marker}")
            schemas = [script for script in page.scripts if script.get('@type') == 'TechArticle']
            self.assertEqual(len(schemas), 1, article_url)
            self.assertEqual(schemas[0]['headline'], article['title'])
        lauren_url = self.base + 'zh/best-practices/lauren-tan-agent-codebase-foundation/'
        lauren_page = self.pages[lauren_url]
        self.assertNotIn('full-transcript', lauren_page.ids)
        svg_assets = [href for href in lauren_page.links if href.endswith('.svg')]
        self.assertGreaterEqual(len(svg_assets), 6)
        self.assertIn(
            'https://github.com/ikaijua/Awesome-AITools/discussions/1664#discussioncomment-19643915',
            lauren_page.links,
        )
        llms = (self.output / 'llms.txt').read_text()
        self.assertIn(index_url, llms)
        self.assertIn(latest_url, llms)

    def test_format_inline_escapes_html_safely(self):
        rendered = build_site.format_inline('**加粗** `useEffect` <script>x</script> [链接](https://example.com/?a=1&b=2)')
        self.assertIn('<strong>加粗</strong>', rendered)
        self.assertIn('<code>useEffect</code>', rendered)
        self.assertIn('&lt;script&gt;x&lt;/script&gt;', rendered)
        self.assertIn('href="https://example.com/?a=1&amp;b=2"', rendered)
        self.assertNotIn('<script>', rendered)

    def test_homepage_keeps_hot_resources_and_sponsors_in_original_top_positions(self):
        for home_path in ('index.html', 'en/index.html'):
            html = (self.output / home_path).read_text()
            pos_hot = html.index('class="hot-resources"')
            pos_sponsors = html.index('class="sponsors"')
            pos_hero = html.index('<section class="hero">')
            pos_dir = html.index('id="directory"')
            self.assertLess(pos_hot, pos_sponsors, home_path)
            self.assertLess(pos_sponsors, pos_hero, home_path)
            self.assertLess(pos_hero, pos_dir, home_path)
            self.assertNotIn('>loading<', html, home_path)
            self.assertNotIn('max-height:360px', html, home_path)

    def test_all_pages_carry_favicon_and_freebies_nav(self):
        for url, page in self.pages.items():
            raw = (self.output / (url.removeprefix(self.base) or 'index.html') / 'index.html').read_text() \
                if url != self.base else (self.output / 'index.html').read_text()
            self.assertIn('rel="icon"', raw, url)
            freebies_target = self.base + ('zh/freebies/' if page.language.startswith('zh') else 'en/freebies/')
            resolved = {urljoin(url, href) for href in page.links}
            self.assertIn(freebies_target, resolved, url)

    def test_clean_description_strips_reference_tails(self):
        cases = [
            ('开源的 Python 库。 更多介绍 对比', '开源的 Python 库。'),
            ('开源工具，支持本地运行, 更多介绍', '开源工具，支持本地运行'),
            ('Well suited for ads. More Info / Skills', 'Well suited for ads.'),
            ('Open-source library. More Info Comparison', 'Open-source library.'),
            ('Runs locally. More Info', 'Runs locally.'),
            ('OpenAI model for video. Detailed introduction (Chinese)', 'OpenAI model for video.'),
        ]
        for raw, expected in cases:
            self.assertEqual(build_site.clean_description(raw), expected)

    def test_category_cards_clean_tails_labels_and_faq_alignment(self):
        cat_url = self.base + 'zh/categories/ai-assistants/'
        raw = (self.output / 'zh/categories/ai-assistants/index.html').read_text()
        self.assertNotIn('>URL ↗<', raw)
        self.assertNotIn('更多介绍</p>', raw)
        en_raw = (self.output / 'en/categories/ai-assistants/index.html').read_text() \
            if (self.output / 'en/categories/ai-assistants/index.html').exists() else ''
        self.assertNotIn('>URL ↗<', en_raw)
        self.assertLess(raw.index('class="results"'), raw.index('category-faq'))
        self.assertLess(raw.index('category-faq'), raw.index('</main>'))
        self.assertIn(cat_url, self.pages)

    def test_404_page_is_standalone_noindex_and_excluded_from_sitemap(self):
        not_found = self.output / '404.html'
        self.assertTrue(not_found.is_file())
        html = not_found.read_text()
        self.assertIn(f'<base href="{self.base}">', html)
        self.assertIn('noindex', html)
        self.assertIn('rel="icon"', html)

    def test_english_pages_never_link_to_chinese_content(self):
        data = json.loads((build_site.ROOT / 'site' / 'data.json').read_text(encoding='utf-8'))
        zh_discs = set(re.findall(r'/discussions/(\d+)\b', json.dumps(data['zh'], ensure_ascii=False)))
        en_discs = set(re.findall(r'/discussions/(\d+)\b', json.dumps(data['en'], ensure_ascii=False)))
        zh_only_discs = (zh_discs - en_discs) | build_site.ZH_ONLY_DISCUSSIONS

        # Explicit companion cross-reference intentionally labeled "Chinese companion guide"
        explicit_companions = {
            'en/coding-plan/index.html': {'981'},
        }

        for html_file in sorted((self.output / 'en').rglob('*.html')):
            rel = html_file.relative_to(self.output).as_posix()
            allowed_discs = explicit_companions.get(rel, set())
            raw = html_file.read_text(encoding='utf-8')
            # Strip explicit language switchers and hreflang metadata
            cleaned = re.sub(r'<link\b[^>]*hreflang=[^>]*>', '', raw)
            cleaned = re.sub(r'<a\b[^>]*id="language"[^>]*>.*?</a>', '', cleaned, flags=re.S)
            cleaned = re.sub(r'<a\b[^>]*>中文[^<]*</a>', '', cleaned)
            for href in re.findall(r'href="([^"]+)"', cleaned):
                for token in build_site.EN_FORBIDDEN_URL_TOKENS:
                    self.assertNotIn(token, href, f'{rel} links to Chinese target {href}')
                m = re.search(r'/discussions/(\d+)\b', href)
                if m and m.group(1) not in allowed_discs:
                    self.assertNotIn(
                        m.group(1),
                        zh_only_discs,
                        f'{rel} links to Chinese-only discussion #{m.group(1)} ({href})',
                    )

    def test_homepage_top_band_images_exist_and_are_eager(self):
        for home_rel in ('index.html', 'en/index.html'):
            home_file = self.output / home_rel
            html = home_file.read_text(encoding='utf-8')
            top_band = html.split('<section class="hero">')[0]
            imgs = re.findall(r'<img\b[^>]*>', top_band)
            self.assertGreaterEqual(len(imgs), 3, home_rel)
            for tag in imgs:
                self.assertNotIn('loading="lazy"', tag, f'Above-the-fold image should not lazy-load in {home_rel}: {tag}')
                src_match = re.search(r'src="([^"]+)"', tag)
                self.assertIsNotNone(src_match, tag)
                target = (home_file.parent / src_match.group(1)).resolve()
                self.assertTrue(target.is_file() and target.stat().st_size > 0, f'Missing/empty image {target}')
        sitemap = (self.output / 'sitemap.xml').read_text()
        self.assertNotIn('404', sitemap)
        self.assertNotIn('/404/', {u for u in self.pages if '404' in u})

    def test_static_asset_urls_share_content_hash_version(self):
        versions = set()
        for name in ('index.html', 'zh/categories/ai-assistants/index.html', 'zh/freebies/index.html'):
            html = (self.output / name).read_text()
            versions.update(re.findall(r'(?:style|app|freebies)\.(?:css|js)\?v=([0-9a-f]{12})', html))
        self.assertEqual(len(versions), 1, versions)
        self.assertNotIn('?v=best-practices', (self.output / 'index.html').read_text())

    def test_every_unique_tool_gets_a_detail_page_and_non_whitelist_cards_link_there(self):
        for lang in ('zh', 'en'):
            expected = len({t['name'] for t in self.data[lang]})
            tool_urls = [u for u in self.pages if f'/{lang}/tools/' in u]
            self.assertEqual(len(tool_urls), expected, lang)
        spec, _ = build_site.curated_tools(self.data)
        wl_zh = {v['zh'] for v in spec.values()}
        non_wl = next(t for t in self.data['zh'] if t['name'] not in wl_zh)
        cat_path = build_site.category_routes(self.data)['zh'][non_wl['category']]
        cat_url = self.base + cat_path
        cat_html = (self.output / cat_path / 'index.html').read_text()
        self.assertIn('data-tool-href', cat_html)
        resolved = {urljoin(cat_url, href) for href in self.pages[cat_url].links}
        found = [u for u in resolved if u in self.pages and self.pages[u].h1 == non_wl['name']]
        self.assertTrue(found, (non_wl['name'], cat_url))
        self.assertIn('noindex', self.pages[found[0]].robots)
        self.assertNotIn('noindex', (self.output / 'zh/tools/chatgpt/index.html').read_text())

    def test_compare_pages_render_with_payload_and_presets(self):
        for lang, path in (('zh', 'zh/compare/'), ('en', 'en/compare/')):
            url = self.base + path
            self.assertIn(url, self.pages)
            page = self.pages[url]
            self.assertEqual(page.h1_count, 1)
            self.assertIn('noindex', page.robots)
            raw = (self.output / path / 'index.html').read_text()
            self.assertIn('id="compareApp"', raw)
            payloads = [s for s in page.scripts if isinstance(s, dict) and 'tools' in s]
            self.assertEqual(len(payloads), 1)
            self.assertGreaterEqual(len(payloads[0]['tools']), 250)
        # sitemap must not include compare page (noindex)
        sm = (self.output / 'sitemap.xml').read_text()
        self.assertNotIn('compare/', sm)

    def test_invalid_base_url_is_rejected(self):
        for value in ('relative/path', 'javascript:alert(1)', 'https://example.org/?key=value'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                build_site.build(self.output, value)


class AnalyticsTagTests(unittest.TestCase):
    def test_empty_token_outputs_nothing(self):
        self.assertEqual(build_site.analytics_tag(""), "")
        self.assertEqual(build_site.analytics_tag(None), "")
        self.assertEqual(build_site.analytics_tag("   "), "")
        self.assertEqual(build_site.inject_analytics("<html><body>x</body></html>", ""), "<html><body>x</body></html>")

    def test_valid_token_renders_safe_beacon_tag(self):
        tag = build_site.analytics_tag("abc123def4567890")
        self.assertIn("https://static.cloudflareinsights.com/beacon.min.js", tag)
        self.assertIn('data-cf-beacon=\'{"token":"abc123def4567890"}\'', tag)
        page = "<html><body><p>hi</p></body></html>"
        out = build_site.inject_analytics(page, tag)
        self.assertTrue(out.endswith("</body></html>"))
        self.assertIn(tag, out)

    def test_unsafe_token_rejected(self):
        for bad in ("x'><script>alert(1)</script>", "token with spaces", "token\"quote"):
            with self.assertRaises(ValueError):
                build_site.analytics_tag(bad)

    def test_env_overrides_config(self):
        import unittest.mock as mock
        with mock.patch.dict("os.environ", {"CF_WEB_ANALYTICS_TOKEN": "envtoken123"}):
            self.assertEqual(build_site.resolve_cf_token({"cloudflareWebAnalyticsToken": "cfgtoken456"}), "envtoken123")
        with mock.patch.dict("os.environ", {}, clear=True):
            self.assertEqual(build_site.resolve_cf_token({"cloudflareWebAnalyticsToken": "cfgtoken456"}), "cfgtoken456")
            self.assertEqual(build_site.resolve_cf_token({}), "")


class BilingualGuardrailTests(unittest.TestCase):
    def test_en_url_validator_rejects_chinese_targets(self):
        bad_urls = [
            "https://github.com/ikaijua/Awesome-AITools/discussions/1664",
            "https://github.com/ikaijua/Awesome-AITools/discussions/1025",
            "https://github.com/ikaijua/Awesome-AITools/discussions/2123",
            "https://b23.tv/8VR80yb",
            "/zh/best-practices/lauren-tan-agent-codebase-foundation/",
            "https://github.com/ikaijua/Awesome-AITools/blob/main/README-CN.md",
            "https://github.com/ikaijua/Awesome-AITools/blob/main/CONTRIBUTING-CN.md",
        ]
        for url in bad_urls:
            with self.subTest(url=url), self.assertRaises(ValueError):
                build_site.validate_en_url(url)

    def test_en_url_validator_allows_english_targets(self):
        good_urls = [
            "https://ai.engineer/code/2026/talks/lauren-tan",
            "https://blog.eladgil.com/p/ai-10x-in-2027",
            "https://github.com/ikaijua/Awesome-AITools/discussions/1093",
            "/en/freebies/",
        ]
        for url in good_urls:
            build_site.validate_en_url(url)


if __name__ == '__main__':
    unittest.main()
