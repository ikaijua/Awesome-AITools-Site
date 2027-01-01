#!/usr/bin/env python3
"""Build static bilingual pages for GitHub Pages; Python standard library only."""

import argparse
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from html import escape
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
from urllib.parse import quote, urlsplit
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/ikaijua/Awesome-AITools"
TOOL_PAGES_FILE = ROOT / "site" / "tool_pages.json"
WEEKLY_DIR = ROOT / "site" / "weekly"
WEEKLY_INDEX = "zh/weekly/"
BEST_PRACTICES_DIR = ROOT / "site" / "best-practices"
BEST_PRACTICES_INDEX = "zh/best-practices/"
FREEBIES_DIR = ROOT / "site" / "freebies"
FREEBIES_PATHS = {"zh": "zh/freebies/", "en": "en/freebies/"}
CODING_PLAN_DIR = ROOT / "site" / "coding-plan"
CODING_PLAN_PATHS = {"zh": "zh/coding-plan/", "en": "en/coding-plan/"}
COMPARE_PATHS = {"zh": "zh/compare/", "en": "en/compare/"}
TOOL_DETAILS_PATH = ROOT / "site" / "tool_details.json"
PELICANS_PATH = ROOT / "site" / "pelicans.json"
HOMES = {"zh": "", "en": "en/"}
LANG_CODES = {"zh": "zh-CN", "en": "en"}
FAVICON = '<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=\'http://www.w3.org/2000/svg\' viewBox=\'0 0 100 100\'%3E%3Crect width=\'100\' height=\'100\' rx=\'25\' fill=\'%23262523\'/%3E%3Ctext x=\'22\' y=\'72\' font-size=\'70\' fill=\'%23d9fc73\'%3E✳%3C/text%3E%3C/svg%3E">'

# Stable shared slugs let corresponding category pages link to each other.
CATEGORIES = [
    ("ai-assistants", "AI 助手与专有模型", "AI Assistants & Proprietary Models"),
    ("decision-models", "决策模型", "Decision Models"),
    ("open-source-llms", "开源大语言模型", "Open Source LLMs"),
    ("llm-leaderboards", "大语言模型排行榜", "LLM Leaderboard"),
    ("ai-agents", "AI Agent", "AI Agent"),
    ("agent-skills", "Agent Skills", "Agent Skills"),
    ("ai-news", "AI 新闻与资讯", "AI News & Information"),
    ("ai-coding", "编程 Agent", "Coding Agents"),
    ("code-review-development", "代码审查与开发辅助", "Code Review & Development Utilities"),
    ("agent-workspaces", "Agent 工作台与协作", "Agent Workspaces & Collaboration"),
    ("agent-frameworks", "Agent 开发框架与运行时", "Agent Frameworks & Runtimes"),
    ("browser-computer-automation", "浏览器与计算机自动化", "Browser & Computer Automation"),
    ("agent-memory-context", "Agent 记忆与上下文", "Agent Memory & Context"),
    ("ai-security", "AI 安全与逆向工程", "AI Security & Reverse Engineering"),
    ("llm-applications", "通用 LLM 应用", "General LLM Applications"),
    ("office-cli-mcp", "办公协作 CLI / MCP", "Office Collaboration CLI / MCP"),
    ("ai-finance", "AI 金融与量化投资", "AI Finance & Quant Investment"),
    ("image-ui-design", "AI 图像创作与 UI 设计", "AI Image Creation and UI Design"),
    ("ai-video", "AI 视频创作", "Video Creation"),
    ("ai-infrastructure", "AI基础设施平台", "AI Infrastructure Platform"),
    ("gpu-programming", "GPU 编程", "GPU Programming"),
    ("llm-prompts", "LLM Prompts", "LLM Prompts"),
    ("llm-training", "大语言模型训练与评估平台", "LLM training platform"),
    ("llm-inference", "LLM 推理与部署", "LLM Inference & Deployment"),
    ("reading", "阅读", None),
    ("writing", "写作", "Writing"),
    ("translation", "翻译工具", "Translation"),
    ("speech-recognition", "语音识别与字幕", "Speech Recognition & Subtitles"),
    ("text-to-speech", "语音合成（TTS）", "Text to Speech (TTS)"),
    ("voice-cloning", "声音克隆与变声", "Voice Cloning & Conversion"),
    ("speech-processing", "语音处理与翻译", "Speech Processing & Translation"),
    ("music-sound-effects", "AI 生成音乐与音效", "AI Music & Sound Effects"),
    ("academic-research", "学术科研", "Academic research"),
    ("ocr", "OCR 图像识别", "OCR"),
    ("video-summary", "视频内容总结", "Video Content Summary"),
    ("ai-detection", "AI 检测器", "AI Detection"),
    ("humanoid-robots", "人形机器人", "Humanoid Robots"),
    ("embodied-ai", "具身智能与仿真", "Embodied AI & Simulation"),
]

INTROS = {
    "ai-assistants": ("比较日常问答、研究、写作和多模态助手。选择时关注可用地区、当前模型、免费额度，以及与现有工作应用的连接能力。", "Compare assistants for everyday questions, research, writing, and multimodal tasks. Check regional access, available models, free allowances, and integrations with your existing apps."),
    "ai-coding": ("查找代码补全、仓库理解、自动审查和开发任务执行工具。选择时关注编辑器支持、代码访问方式、模型选择，以及项目能否提供可靠的测试与构建检查。", "Explore code completion, repository understanding, review, and development agents. Compare editor support, code access, model choices, and the tests available in your project."),
    "ai-agents": ("查找能执行多步任务的 AI 智能体及其运行框架。试用前确认可连接的应用、部署方式、执行权限和任务费用，涉及重要操作时保留人工确认。", "Find AI agents and frameworks for multi-step work. Before adopting one, check its integrations, deployment options, execution permissions, and task costs."),
    "image-ui-design": ("探索图像生成、编辑和界面设计工具。根据素材来源、编辑能力、商业使用条件与费用选择；生成结果仍需核对文字、细节和使用许可。", "Explore image generation, editing, and UI design tools. Compare editing controls, source materials, commercial-use terms, and pricing; check generated text and visual details before publishing."),
    "decision-models": ("了解用于路由、选择和评分的决策模型。比较输出类型、概率含义、延迟与调用费用，并用自己的任务验证判断是否可靠。", "Explore decision models for routing, selection, and scoring. Compare output types, probability semantics, latency, and API costs, then validate decisions on your own tasks."),
    "open-source-llms": ("查找可下载权重或自行部署的语言模型。开放权重不代表许可相同；使用前确认商业条款、硬件要求、推理引擎和实际任务表现。", "Find language models with downloadable weights or self-hosting options. Check commercial terms, hardware requirements, inference support, and performance on your own workload."),
}


def relative(target, current):
    """Relative links work at localhost, a Pages subpath, or a custom domain."""
    result = posixpath.relpath(target or ".", current or ".")
    return "./" if result == "." else result + "/"


def replace_content(page, element_id, value):
    pattern = rf'(<([a-z][a-z0-9]*)\b[^>]*\bid="{re.escape(element_id)}"[^>]*>).*?(</\2>)'
    result, count = re.subn(pattern, lambda m: m[1] + value + m[3], page, flags=re.S)
    if count != 1:
        raise ValueError(f"Expected one element #{element_id}, got {count}")
    return result


def script_json(value):
    return json.dumps(value, ensure_ascii=False).replace("<", "\\u003c").replace("&", "\\u0026")


def asset_version():
    digest = sha256()
    for name in ("style.css", "app.js", "freebies.js", "coding-plan.js", "compare.js"):
        digest.update((ROOT / "site" / name).read_bytes())
    return digest.hexdigest()[:12]


def resolve_cf_token(config):
    return (os.environ.get("CF_WEB_ANALYTICS_TOKEN") or config.get("cloudflareWebAnalyticsToken") or "").strip()


def analytics_tag(token):
    token = (token or "").strip()
    if not token:
        return ""
    if not re.fullmatch(r"[A-Za-z0-9]{8,64}", token):
        raise ValueError("cloudflareWebAnalyticsToken contains invalid characters")
    payload = json.dumps({"token": token}, separators=(",", ":"))
    return (f"<script defer src=\"https://static.cloudflareinsights.com/beacon.min.js\" "
            f"data-cf-beacon='{payload}'></script>")


def inject_analytics(html_text, tag):
    if not tag:
        return html_text
    if html_text.count("</body>") != 1:
        raise ValueError("Expected exactly one </body> when injecting analytics")
    return html_text.replace("</body>", tag + "</body>", 1)


def stylesheet_tag(assets=""):
    return f'{FAVICON}<link rel="stylesheet" href="{assets}style.css?v={asset_version()}">'


def link_label(label, lang):
    return ("官网" if lang == "zh" else "Website") if label.strip().upper() == "URL" else label


@lru_cache(maxsize=1)
def site_context():
    practices = load_best_practices()
    external = practices[0]["source_url"] if practices and practices[0].get("source_url") else f"{REPO}/discussions"
    return bool(load_weekly_issues()), bool(practices), external


def site_nav(lang, path, active="", language_href="", has_weekly=None, has_practices=None, practices_external=None):
    cached_weekly, cached_practices, cached_external = site_context()
    if has_weekly is None:
        has_weekly = cached_weekly
    if has_practices is None:
        has_practices = cached_practices
    if practices_external is None:
        practices_external = cached_external
    zh = lang == "zh"
    home = relative(HOMES[lang], path)
    news_label = "AI news" if zh else "ai-news-en"
    news_query = quote(f'is:open label:"{news_label}"')
    news_url = f"{REPO}/discussions?discussions_q={news_query}"
    items = [("directory", "工具目录" if zh else "Directory", f"{home}#directory", False)]
    if zh and has_weekly:
        items.append(("weekly", "AI 周刊", relative(WEEKLY_INDEX, path), False))
    else:
        items.append(("weekly", "AI 周刊 ↗" if zh else "AI News ↗", news_url, True))
    if zh and has_practices:
        items.append(("practices", "最佳实践", relative(BEST_PRACTICES_INDEX, path), False))
    else:
        items.append(("practices", "Best Practices ↗" if not zh else "最佳实践 ↗", practices_external or f"{REPO}/discussions", True))
    items.append(("freebies", "免费羊毛" if zh else "Freebies", relative(FREEBIES_PATHS[lang], path), False))
    items.append(("coding-plan", "编程套餐" if zh else "Coding Plans", relative(CODING_PLAN_PATHS[lang], path), False))
    items.append(("compare", "对比" if zh else "Compare", relative(COMPARE_PATHS[lang], path), False))
    items.append(("github", "GitHub ↗", REPO, True))
    links = []
    for key, label, href, external in items:
        aria = ' aria-current="page"' if key == active else ""
        ext = ' target="_blank" rel="noopener"' if external else ""
        links.append(f'<a href="{escape(href)}"{ext}{aria}>{escape(label)}</a>')
    if language_href:
        other = "en" if zh else "zh"
        links.append(f'<a id="language" href="{escape(language_href)}" hreflang="{LANG_CODES[other]}">{"English" if zh else "中文"}</a>')
    aria_nav = "主导航" if zh else "Main navigation"
    return (
        f'<header class="site-header"><a class="brand" href="{escape(home)}"><span class="mark">✳</span> Awesome<span class="brand-light">AI Tools</span></a>'
        f'<nav aria-label="{aria_nav}">{"".join(links)}</nav></header>'
    )


def site_footer(lang, path):
    zh = lang == "zh"
    home = relative(HOMES[lang], path)
    return (
        f'<footer><a class="brand" href="{escape(home)}"><span class="mark">✳</span> Awesome<span class="brand-light">AI Tools</span></a>'
        f'<p>{"目录来源：" if zh else "Directory source: "}<a href="{REPO}" target="_blank" rel="noopener">Awesome-AITools</a> · '
        f'<a href="{REPO}/blob/main/LICENSE" target="_blank" rel="noopener">CC BY 4.0</a></p>'
        f'<a href="#" id="backTop">{"回到顶部 ↑" if zh else "Back to top ↑"}</a></footer>'
    )


def category_routes(data):
    known = {lang: {row[i]: row[0] for row in CATEGORIES if row[i]} for i, lang in ((1, "zh"), (2, "en"))}
    routes = {}
    for lang in HOMES:
        routes[lang] = {}
        for name in dict.fromkeys(t["category"] for t in data[lang]):
            # New upstream categories remain navigable without guessing translations.
            slug = known[lang].get(name, "category-" + sha256(name.encode()).hexdigest()[:12])
            routes[lang][name] = f"{lang}/categories/{slug}/"
    return routes


LOCALES = {"zh": "zh_CN", "en": "en_US"}


def head(title, description, path, alternates, base, lang, breadcrumb=None, image="og/zh.png", items=None):
    canonical = base + path
    lines = [f'<link rel="canonical" href="{escape(canonical)}">']
    lines.append(f'<link rel="alternate" type="application/atom+xml" title="Awesome AI Tools · 新增收录" href="{escape(base + "feed.xml")}">')
    lines.append(f'<link rel="alternate" type="application/feed+json" title="Awesome AI Tools · JSON Feed" href="{escape(base + "feed.json")}">')
    for alternate, target in alternates.items():
        lines.append(f'<link rel="alternate" hreflang="{LANG_CODES[alternate]}" href="{escape(base + target)}">')
    default = alternates.get("zh", next(iter(alternates.values())))
    lines.append(f'<link rel="alternate" hreflang="x-default" href="{escape(base + default)}">')
    for key, value in {"og:type": "website", "og:site_name": "Awesome AI Tools", "og:title": title, "og:description": description, "og:url": canonical, "og:locale": LOCALES[lang], "og:image": base + image, "og:image:width": "1200", "og:image:height": "630", "og:image:alt": title}.items():
        lines.append(f'<meta property="{key}" content="{escape(str(value))}">')
    for key, value in {"twitter:card": "summary_large_image", "twitter:title": title, "twitter:description": description, "twitter:image": base + image}.items():
        lines.append(f'<meta name="{key}" content="{escape(value)}">')
    schema = {
        "@context": "https://schema.org",
        "@type": "WebSite",
        "name": "Awesome AI Tools",
        "url": base,
        "inLanguage": ["zh-CN", "en"],
        "license": "https://creativecommons.org/licenses/by/4.0/",
        # One entity graph across every page: answer engines resolve the site to
        # the upstream repo instead of treating it as an unattributed mirror.
        "publisher": {"@type": "Organization", "name": "Awesome-AITools", "url": REPO, "sameAs": [REPO]},
    }
    if breadcrumb:
        schema = {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": [{"@type": "ListItem", "position": i, "name": name, "item": base + target} for i, (name, target) in enumerate(breadcrumb, 1)]}
    lines.append(f'<script type="application/ld+json">{script_json(schema)}</script>')
    if items:
        listing = {"@context": "https://schema.org", "@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i, "name": tool["name"], "url": tool["links"][0]["url"]} for i, tool in enumerate(items, 1)]}
        lines.append(f'<script type="application/ld+json">{script_json(listing)}</script>')
    return "\n".join(lines)


def category_navigation(data, routes, lang, current, active=""):
    counts = defaultdict(int)
    for tool in data[lang]:
        counts[tool["category"]] += 1
    all_label = "全部工具" if lang == "zh" else "All tools"
    result = [f'<a class="category-button" href="{relative(HOMES[lang], current)}#directory"><span>{all_label}</span><span>{len(data[lang])}</span></a>']
    for name, count in counts.items():
        selected = ' active' if name == active else ''
        aria = ' aria-current="page"' if selected else ''
        result.append(f'<a class="category-button{selected}"{aria} href="{relative(routes[lang][name], current)}"><span>{escape(name)}</span><span>{count}</span></a>')
    return "\n".join(result)


def slug_of(path_value, lang):
    return path_value.strip("/").split("/")[-1]


def card(tool, lang, index=None, href=None):
    zh = lang == "zh"
    title = escape(tool["name"])
    fee = escape(tool["fee"] or ("未标明" if zh else "Unspecified"))
    description = escape(clean_description(tool["description"]))
    category = escape(tool["category"])
    featured = (" · 精选" if zh else " · Featured") if tool["featured"] else ""
    icon = escape(next((c.upper() for c in tool["name"] if c.isalnum()), "✳"))
    slug = slug_of(href, lang) if href else ""
    cmp_btn = (f'<button type="button" class="compare-btn" data-compare-slug="{escape(slug)}" '
               f'data-compare-name="{title}" aria-pressed="false">{"+ 对比" if zh else "+ Compare"}</button>') if slug else ""
    top = (f'<span class="tool-icon" aria-hidden="true">{icon}</span><h3>'
           + (f'<a class="card-link" href="{escape(href)}">{title}</a>' if href else title) + '</h3>')
    if index is not None:
        top += f'<button type="button" class="favorite" data-save="{index}" aria-label="{escape(("收藏 " if zh else "Save ") + tool["name"])}" aria-pressed="false">♡</button>'
        bottom = cmp_btn + f'<a class="visit" href="{escape(tool["links"][0]["url"])}" target="_blank" rel="noopener">{"访问" if zh else "Visit"} ↗</a>'
        extra = " tool-card"
    else:
        bottom = cmp_btn + "".join(
            f'<a href="{escape(link["url"])}" target="_blank" rel="noopener">{escape(link_label(link["label"], lang))} ↗</a>'
            for link in tool["links"][:3])
        if tool["more"]:
            bottom += f'<a href="{escape(tool["more"])}" target="_blank" rel="noopener">{"详细介绍" if zh else "Read more"} ↗</a>'
        extra = " static-card tool-card"
    dh = f' data-tool-href="{escape(href)}"' if href else ''
    return (f'<article class="card{extra}"{dh}><div class="card-top">{top}</div>'
            f'<div class="card-category">{category}{featured}</div><p class="card-desc">{description}</p>'
            f'<div class="card-bottom"><span class="fee">{fee}</span>{bottom}</div></article>')


def load_weekly_issues():
    """Load curated AI Weekly JSON issues sorted newest-first."""
    if not WEEKLY_DIR.is_dir():
        return []
    issues = []
    seen_slugs = set()
    for path in sorted(WEEKLY_DIR.glob("*.json")):
        issue = json.loads(path.read_text(encoding="utf-8"))
        slug = issue.get("slug", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Invalid weekly slug in {path.name}: {slug!r}")
        if slug in seen_slugs:
            raise ValueError(f"Duplicate weekly slug: {slug!r}")
        seen_slugs.add(slug)
        for field in ("date", "period", "title", "description", "items"):
            if not issue.get(field):
                raise ValueError(f"Missing required field {field!r} in {path.name}")
        banner = issue.get("banner")
        if banner and not (ROOT / "site" / banner).is_file():
            raise ValueError(f"Weekly banner not found under site/: {banner!r}")
        seen_ids = set()
        for item in issue["items"]:
            item_id = item.get("id", "")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", item_id) or item_id in seen_ids:
                raise ValueError(f"Invalid or duplicate weekly item id {item_id!r} in {path.name}")
            seen_ids.add(item_id)
            if not item.get("title") or not item.get("paragraphs"):
                raise ValueError(f"Weekly item {item_id!r} in {path.name} requires title and paragraphs")
        issues.append(issue)
    issues.sort(key=lambda item: (item["date"], item["slug"]), reverse=True)
    return issues


_INLINE_RE = re.compile(
    r"`([^`]+)`"
    r"|\*\*([^*]+)\*\*"
    r"|\[([^\]]+)\]\((https?://[^)\s]+)\)"
)


def format_inline(text):
    """Safely format inline code, bold text, and HTTP(S) links without raw HTML."""
    parts = []
    pos = 0
    for match in _INLINE_RE.finditer(text):
        if match.start() > pos:
            parts.append(escape(text[pos:match.start()]))
        if match.group(1) is not None:
            parts.append(f"<code>{escape(match.group(1))}</code>")
        elif match.group(2) is not None:
            parts.append(f"<strong>{escape(match.group(2))}</strong>")
        else:
            parts.append(
                f'<a href="{escape(match.group(4))}" target="_blank" rel="noopener">{escape(match.group(3))} ↗</a>'
            )
        pos = match.end()
    if pos < len(text):
        parts.append(escape(text[pos:]))
    return "".join(parts)


def load_best_practices():
    """Load curated Best Practices JSON articles sorted newest-first."""
    if not BEST_PRACTICES_DIR.is_dir():
        return []
    articles = []
    seen_slugs = set()
    for path in sorted(BEST_PRACTICES_DIR.glob("*.json")):
        article = json.loads(path.read_text(encoding="utf-8"))
        slug = article.get("slug", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Invalid best-practice slug in {path.name}: {slug!r}")
        if slug in seen_slugs:
            raise ValueError(f"Duplicate best-practice slug: {slug!r}")
        seen_slugs.add(slug)
        for field in ("date", "title", "description", "sections"):
            if not article.get(field):
                raise ValueError(f"Missing required field {field!r} in {path.name}")
        banner = article.get("banner")
        if banner and not (ROOT / "site" / banner).is_file():
            raise ValueError(f"Best-practice banner not found under site/: {banner!r}")
        seen_ids = set()
        for section in article["sections"]:
            sec_id = section.get("id", "")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sec_id) or sec_id in seen_ids:
                raise ValueError(f"Invalid or duplicate section id {sec_id!r} in {path.name}")
            seen_ids.add(sec_id)
            if not section.get("title") or not section.get("blocks"):
                raise ValueError(f"Section {sec_id!r} in {path.name} requires title and blocks")
            for block in section["blocks"]:
                if block.get("type") == "figure":
                    src = block.get("src", "")
                    if not src or not (ROOT / "site" / src).is_file():
                        raise ValueError(f"Best-practice figure not found under site/: {src!r}")
                block_id = block.get("id")
                if block_id:
                    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", block_id) or block_id in seen_ids:
                        raise ValueError(f"Invalid or duplicate block id {block_id!r} in {path.name}")
                    seen_ids.add(block_id)
        transcript = article.get("transcript")
        if transcript:
            tr_id = transcript.get("id", "full-transcript")
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", tr_id) or tr_id in seen_ids:
                raise ValueError(f"Invalid or duplicate transcript id {tr_id!r} in {path.name}")
            seen_ids.add(tr_id)
            for chapter in transcript.get("chapters", []):
                ch_id = chapter.get("id", "")
                if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", ch_id) or ch_id in seen_ids:
                    raise ValueError(f"Invalid or duplicate chapter id {ch_id!r} in {path.name}")
                seen_ids.add(ch_id)
        articles.append(article)
    articles.sort(key=lambda item: (item["date"], item["slug"]), reverse=True)
    return articles


def homepage(data, labels, routes, lang, base, template, tool_links, issues=(), practices=()):
    zh = lang == "zh"
    index = 0 if zh else 1
    current = HOMES[lang]
    title = "Awesome AI Tools｜AI 工具导航与开源项目精选" if zh else "Awesome AI Tools | Curated AI Tools & Open Source Projects"
    description = (f"探索 {len(data[lang])} 个社区收录的 AI 工具与开源项目，涵盖 AI 助手、编程、图像、视频和语音。按分类、用途与费用查找工具，查看官网和详细介绍。" if zh else f"Explore {len(data[lang])} community-curated AI tools and open-source projects for chat, coding, images, video, and audio. Browse categories, pricing, official sites, and guides.")
    practices_external_url = practices[0]["source_url"] if practices and practices[0].get("source_url") else f"{REPO}/discussions"
    other = "en" if zh else "zh"
    page = template.replace('lang="zh-CN"', f'lang="{LANG_CODES[lang]}"', 1)
    page = page.replace('<body>', f'<body data-compare-lang="{lang}" data-compare-href="{relative(COMPARE_PATHS[lang], current)}">', 1)
    page = re.sub(r'<title>.*?</title>', f'<title>{escape(title)}</title>', page)
    page = re.sub(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{escape(description)}">', page)
    page = re.sub(
        r'<header class="site-header">.*?</header>',
        lambda m: site_nav(lang, current, language_href=relative(HOMES[other], current), has_weekly=bool(issues), has_practices=bool(practices), practices_external=practices_external_url),
        page,
        count=1,
        flags=re.S,
    )
    page = re.sub(r'<footer>.*?</footer>', lambda m: site_footer(lang, current), page, count=1, flags=re.S)
    for key, pair in labels.items():
        page = replace_content(page, key, pair[index])
    for key, value in {"toolcount": str(len(data[lang])), "catcount": str(len(routes[lang])), "currentCategory": "全部工具" if zh else "All tools", "resultCount": f'{len(data[lang])} 件工具' if zh else f'{len(data[lang])} tools', "categoryList": category_navigation(data, routes, lang, current), "cards": "\n".join(card(t, lang, i, relative(tool_links[t["name"]], current) if t["name"] in tool_links else None) for i, t in enumerate(data[lang][:24]))}.items():
        page = replace_content(page, key, value)
    page = page.replace('aria-label="工具分类"', 'aria-label="Tool categories"' if not zh else 'aria-label="工具分类"')
    doc_url = "https://b23.tv/8VR80yb" if zh else "https://x.com/gaven4/status/2137564084698861775"
    for anchor_id in ("docBanner", "docCta"):
        page, n = re.subn(rf'(<a\b[^>]*\bid="{anchor_id}"[^>]*\bhref=")[^"]*(")', lambda m: m[1] + doc_url + m[2], page)
        if n != 1:
            raise ValueError(f"Expected one anchor #{anchor_id}, got {n}")
    if not zh:
        page, n = re.subn(r'(<a class="sponsor-banner" id="docBanner"[^>]*><img src=")[^"]*(")', lambda m: m[1] + "assets/sponsors/earth-do-you-copy-cover.jpg" + m[2], page)
        if n != 1:
            raise ValueError(f"Expected one docBanner image, got {n}")
        page = page.replace('placeholder="搜索工具、功能或关键词…" aria-label="搜索工具"', 'placeholder="Search tools, features, or keywords…" aria-label="Search tools"')
        page = page.replace('aria-label="清除搜索"', 'aria-label="Clear search"')
        page = page.replace('aria-label="按费用筛选"', 'aria-label="Filter by pricing"')
        page = replace_content(page, "favoritesOnly", "♡ Saved tools")
        for key, value in {"all": "All pricing", "free": "Free", "mixed": "Free / Paid", "paid": "Paid", "unknown": "Unspecified"}.items():
            page = re.sub(rf'(<button\b[^>]*\bdata-filter="{key}"[^>]*>)[^<]*', lambda m: m[1] + value, page)
    if zh and issues:
        latest_path = f"{WEEKLY_INDEX}{issues[0]['slug']}/"
        page, n = re.subn(
            r'<a\b[^>]*\bid="hotWeekly"[^>]*>.*?</a>',
            f'<a class="internal" href="{relative(latest_path, current)}" id="hotWeekly">{escape(labels["hotWeekly"][index])}</a>',
            page,
            count=1,
        )
        if n != 1:
            raise ValueError("Expected one anchor #hotWeekly")
    else:
        news_label = "AI news" if zh else "ai-news-en"
        news_query = quote('is:open label:"' + news_label + '"')
        news_url = f"{REPO}/discussions?discussions_q={news_query}"
        page, n = re.subn(
            r'<a\b[^>]*\bid="hotWeekly"[^>]*>.*?</a>',
            f'<a href="{escape(news_url)}" target="_blank" rel="noopener" id="hotWeekly">{escape(labels["hotWeekly"][index])}</a>',
            page,
            count=1,
        )
        if n != 1:
            raise ValueError("Expected one anchor #hotWeekly")
    if 'id="hotBestPractices"' in page:
        if zh and practices:
            latest_practice_path = f"{BEST_PRACTICES_INDEX}{practices[0]['slug']}/"
            page, n = re.subn(
                r'<a\b[^>]*\bid="hotBestPractices"[^>]*>.*?</a>',
                f'<a class="internal" href="{relative(latest_practice_path, current)}" id="hotBestPractices">{escape(labels["hotBestPractices"][index])}</a>',
                page,
                count=1,
            )
            if n != 1:
                raise ValueError("Expected one anchor #hotBestPractices")
        else:
            page, n = re.subn(
                r'<a\b[^>]*\bid="hotBestPractices"[^>]*>.*?</a>',
                f'<a href="{escape(practices_external_url)}" target="_blank" rel="noopener" id="hotBestPractices">{escape(labels["hotBestPractices"][index])}</a>',
                page,
                count=1,
            )
            if n != 1:
                raise ValueError("Expected one anchor #hotBestPractices")
    if 'id="hotLaurenTan"' in page:
        lauren_path = f"{BEST_PRACTICES_INDEX}lauren-tan-agent-codebase-foundation/"
        lauren_en_url = f"{REPO}/discussions/1664"
        if zh:
            page, n = re.subn(
                r'<a\b[^>]*\bid="hotLaurenTan"[^>]*>.*?</a>',
                f'<a class="internal" href="{relative(lauren_path, current)}" id="hotLaurenTan">{escape(labels["hotLaurenTan"][index])}</a>',
                page,
                count=1,
            )
        else:
            page, n = re.subn(
                r'<a\b[^>]*\bid="hotLaurenTan"[^>]*>.*?</a>',
                f'<a href="{escape(lauren_en_url)}" target="_blank" rel="noopener" id="hotLaurenTan">{escape(labels["hotLaurenTan"][index])}</a>',
                page,
                count=1,
            )
        if n != 1:
            raise ValueError("Expected one anchor #hotLaurenTan")
    page, hot_count = re.subn(
        r'<a\b[^>]*\bid="hotFreebies"[^>]*>.*?</a>',
        f'<a class="internal" href="{relative(FREEBIES_PATHS[lang], current)}" id="hotFreebies">{escape(labels["hotFreebies"][index])}</a>',
        page,
        count=1,
    )
    if hot_count != 1:
        raise ValueError(f"Expected one anchor #hotFreebies, got {hot_count}")
    page, cp_count = re.subn(
        r'<a\b[^>]*\bid="hotCodingPlan"[^>]*>.*?</a>',
        f'<a class="internal" href="{relative(CODING_PLAN_PATHS[lang], current)}" id="hotCodingPlan">{escape(labels["hotCodingPlan"][index])}</a>',
        page,
        count=1,
    )
    if cp_count != 1:
        raise ValueError(f"Expected one anchor #hotCodingPlan, got {cp_count}")
    page = page.replace('CONTRIBUTING-CN.md' if not zh else 'CONTRIBUTING.md', 'CONTRIBUTING.md' if not zh else 'CONTRIBUTING-CN.md')
    page = page.replace('style.css?v=template', f'style.css?v={asset_version()}').replace('app.js?v=template', f'app.js?v={asset_version()}').replace('compare.js?v=template', f'compare.js?v={asset_version()}')
    prefix = relative("", current)
    for asset in ("style.css", "app.js", "compare.js", "assets/"):
        page = page.replace(f'="{asset}', f'="{prefix}{asset}')
    payload = {
        "data": prefix + "data.json",
        "homes": {key: relative(value, current) for key, value in HOMES.items()},
        "categories": {key: {name: relative(path, current) for name, path in group.items()} for key, group in routes.items()},
        "tools": {name: relative(path, current) for name, path in tool_links.items()},
    }
    page = page.replace('<!-- SITE_PAYLOAD -->', f'<script id="site-labels" type="application/json">{script_json(labels)}</script><script id="site-routes" type="application/json">{script_json(payload)}</script>')
    page = page.replace('<!-- SEO_HEAD -->', head(title, description, current, HOMES, base, lang, image=f"og/{lang}.png"))
    return page


def category_page(data, routes, lang, name, path, base, tool_links):
    zh = lang == "zh"
    tools = [tool for tool in data[lang] if tool["category"] == name]
    slug = path.rstrip('/').split('/')[-1]
    display = "AI 编程工具" if zh and name == "AI Coding" else name
    title = f"{display}：工具目录与费用说明 | Awesome AI Tools" if zh else f"{display}: Tools, Features & Pricing | Awesome AI Tools"
    description = f"浏览 {len(tools)} 个{display}相关工具，查看用途、费用、官网及介绍链接。由 Awesome-AITools 社区维护。" if zh else f"Browse {len(tools)} tools in {display}, with descriptions, pricing, official links, and guides from the Awesome-AITools community."
    intro = INTROS.get(slug, ("根据任务目标、部署方式和费用比较工具。以下说明来自社区维护的目录；开始使用前，请核对工具官网的可用范围、最新功能和条款。", "Compare tools by task, deployment options, and cost. Descriptions come from the community directory; check official sites for current availability, features, and terms."))[0 if zh else 1]
    alternates = {lang: path}
    for other, categories in routes.items():
        match = next((target for target in categories.values() if target.rstrip('/').split('/')[-1] == slug), None)
        if match:
            alternates[other] = match
    other = "en" if zh else "zh"
    language_href = relative(alternates[other], path) if other in alternates else relative(HOMES[other], path)
    home = relative(HOMES[lang], path)
    assets = relative("", path)

    # Category-level Q&A with numbers the directory actually knows, so the page
    # can be quoted by answer engines without inventing prices or benchmarks.
    free = sum(1 for tool in tools if (tool["fee"] or "").strip() in {"免费", "Free", "免费增值", "Free tier"})
    snapshot = data["meta"]["updatedAt"]
    first = "、".join(tool["name"] for tool in tools[:3]) if zh else ", ".join(tool["name"] for tool in tools[:3])
    faq = [
        (f"「{display}」分类收录了多少个工具？" if zh else f"How many tools are in {display}?",
         f"共 {len(tools)} 个，其中 {free} 个标注为完全免费。内容快照 {snapshot}，随上游仓库每周更新。" if zh
         else f"{len(tools)} tools, {free} of them listed as entirely free. Snapshot {snapshot}; the directory follows the upstream repo weekly."),
        (f"这个分类里包含哪些工具？" if zh else f"Which tools are listed in {display}?",
         f"目录前几条是 {first}，完整列表在本页；每条都写了差异化定位与费用档位，具体能力和条款以官网为准。" if zh
         else f"The first entries are {first}; the full list is on this page. Each entry states its differentiator and pricing tier, so check official sites for current terms."),
        ("费用和功能信息多久核对一次？" if zh else "How current is the pricing information?",
         f"费用是大致档位，取自 {snapshot} 的社区快照；下单前请以官网价格页为准。" if zh
         else f"Pricing is a broad tier taken from the {snapshot} community snapshot; confirm on the official pricing page before buying."),
    ]
    faq_html = "".join(f"<details><summary>{escape(question)}</summary><p>{escape(answer)}</p></details>" for question, answer in faq)
    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}}
        for question, answer in faq]}
    return f'''<!doctype html>
<html lang="{LANG_CODES[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
{head(title, description, path, alternates, base, lang, [("工具目录" if zh else "Directory", HOMES[lang]), (display, path)], image=f"og/{lang}/categories/{slug}.png", items=tools)}
<script type="application/ld+json">{script_json(faq_schema)}</script>
{stylesheet_tag(assets)}</head><body class="category-page" data-compare-lang="{lang}" data-compare-href="{relative(COMPARE_PATHS[lang], path)}">
{site_nav(lang, path, language_href=language_href)}
<main><section class="category-intro"><nav class="breadcrumbs" aria-label="{"当前位置" if zh else "Breadcrumb"}"><a href="{home}">{"工具目录" if zh else "Directory"}</a><span aria-hidden="true"> / </span><span aria-current="page">{escape(display)}</span></nav>
<h1>{escape(display)}</h1><p>{escape(intro)}</p><p class="category-meta">{len(tools)} {"个工具 · 内容快照：" if zh else "tools · Directory snapshot: "}{data['meta']['updatedAt']}</p></section>
<section class="directory static-directory"><aside><h2 class="aside-title">{"浏览分类" if zh else "Browse categories"}</h2><nav aria-label="{"工具分类" if zh else "Tool categories"}">{category_navigation(data, routes, lang, path, name)}</nav></aside><div class="results"><div class="cards">{''.join(card(tool, lang, None, relative(tool_links[tool["name"]], path)) for tool in tools)}</div>
<p class="data-note">{"功能、费用与使用条款请以工具官网为准。" if zh else "Check official sites for current features, pricing, and terms."}</p><a class="subtle back-search" href="{home}#directory">{"返回完整目录与搜索 →" if zh else "Search the full directory →"}</a>
<section class="tool-faq category-faq"><h2>{"常见问题" if zh else "Common questions"}</h2>{faq_html}</section></div></section></main>
{site_footer(lang, path)}<script src="{assets}compare.js?v={asset_version()}" defer></script></body></html>'''


def combined_tools(data):
    """Recognize only the documented bilingual upstream merges, never a partial match."""
    names = {lang: {tool["name"] for tool in data[lang]} for lang in HOMES}
    for slug, combined, old_slug in (
        ("chatgpt", "ChatGPT / Codex", "codex"),
        ("claude", "Claude / Claude Code", "claude-code"),
        ("gemini", "Gemini / Antigravity", "antigravity"),
        ("yuanbao", "WorkBuddy / 腾讯元宝", "workbuddy"),
    ):
        current = {"zh": combined, "en": combined.replace("腾讯元宝", "Tencent Yuanbao")}
        if not all(current[lang] in names[lang] for lang in HOMES):
            continue
        if any(set(current[lang].split(" / ")) & names[lang] for lang in HOMES):
            continue
        yield slug, current, old_slug


def combined_names(data):
    aliases = {lang: {} for lang in HOMES}
    for _, current, _ in combined_tools(data):
        for lang, name in current.items():
            for part in name.split(" / "):
                aliases[lang][part] = name
    return aliases


def curated_tools(data):
    spec = json.loads(TOOL_PAGES_FILE.read_text(encoding="utf-8"))
    redirects = {}
    for slug, current, old_slug in combined_tools(data):
        spec[slug] = current
        spec.pop(old_slug, None)
        for lang in HOMES:
            old = old_slug
            # These two English URLs previously used generated slugs.
            if lang == "en" and slug == "yuanbao":
                old = "workbuddy-19b632"
                redirects["en/tools/tencent-yuanbao/"] = "en/tools/yuanbao/"
            redirects[f"{lang}/tools/{old}/"] = f"{lang}/tools/{slug}/"
    return spec, redirects


def write_tool_redirects(output, data, base):
    """Preserve bookmarks without listing duplicate entries in the sitemap."""
    _, redirects = curated_tools(data)
    for path, target in redirects.items():
        link = escape(base + target, quote=True)
        page = output / path / "index.html"
        page.parent.mkdir(parents=True, exist_ok=True)
        # A newly assigned route must never be overwritten by an old alias.
        with page.open("x", encoding="utf-8") as f:
            f.write('<!doctype html><meta charset="utf-8"><title>Awesome AI Tools</title>'
                    f'<link rel="canonical" href="{link}">'
                    f'<meta http-equiv="refresh" content="0;url={link}">'
                    f'<a href="{link}">Awesome AI Tools</a>')


def tool_routes(data):
    """Generate detail-page routes for every unique tool name in each language.

    Curated slugs from site/tool_pages.json keep their exact URLs. Remaining
    entries get deterministic slugs and are marked noindex,follow (excluded from
    sitemap.xml) so near-duplicate template pages do not dilute search quality.
    """
    spec, _ = curated_tools(data)
    names = {lang: {tool["name"] for tool in data[lang]} for lang in HOMES}
    slug_routes, slug_names = {}, {}
    name_routes = {lang: {} for lang in HOMES}
    used_slugs = set()
    whitelist_slugs = set()
    missing = []
    for slug, entry in spec.items():
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
            raise ValueError(f"Invalid tool slug in site/tool_pages.json: {slug!r}")
        pages = {}
        for lang in HOMES:
            name = entry.get("en", entry["zh"]) if lang == "en" else entry["zh"]
            if name not in names[lang]:
                if lang == "zh":
                    missing.append(f"{lang}/{slug}: {name}")
                continue
            pages[lang] = f"{lang}/tools/{slug}/"
            name_routes[lang].setdefault(name, pages[lang])
        if pages:
            slug_routes[slug] = pages
            slug_names[slug] = {lang: entry["en"] if lang == "en" and "en" in entry else entry["zh"] for lang in pages}
            used_slugs.add(slug)
            whitelist_slugs.add(slug)
    if missing:
        raise ValueError("site/tool_pages.json 指向目录中不存在的条目: " + "; ".join(missing))

    for lang in ("zh", "en"):
        for tool in data[lang]:
            name = tool["name"]
            if name in name_routes[lang]:
                continue
            base_slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:50]
            digest = sha256(name.encode("utf-8")).hexdigest()
            if len(base_slug) < 2:
                base_slug = "tool-" + digest[:10]
            slug = base_slug
            if slug in used_slugs:
                salt = sha256(f"{lang}:{name}".encode("utf-8")).hexdigest()[:6]
                slug = f"{base_slug[:43]}-{salt}"
            counter = 2
            base_candidate = slug
            while slug in used_slugs:
                slug = f"{base_candidate[:48]}-{counter}"
                counter += 1
            used_slugs.add(slug)
            path = f"{lang}/tools/{slug}/"
            slug_routes[slug] = {lang: path}
            slug_names[slug] = {lang: name}
            name_routes[lang][name] = path
    return slug_routes, slug_names, name_routes, whitelist_slugs


def alternative_card(tool, href, lang):
    zh = lang == "zh"
    fee = escape(tool["fee"] or ("未标明" if zh else "Unspecified"))
    summary = escape(shorten(tool["description"], 90))
    inner = f'<strong>{escape(tool["name"])}</strong><span>{fee}</span><p>{summary}</p>'
    if href:
        return f'<a class="alt-card" href="{escape(href)}">{inner}</a>'
    return f'<a class="alt-card" href="{escape(tool["links"][0]["url"])}" target="_blank" rel="noopener">{inner}</a>'


def shorten(value, limit):
    text = re.sub(r"\s+", " ", value).strip()
    return text if len(text) <= limit else text[: limit - 1].rstrip("，。、,.; ") + "…"


def clean_description(value):
    """Drop README link-label remnants ("更多介绍 …", "More Info …") from descriptions.

    Their targets already appear as explicit links, so leaving the bare labels on
    cards and detail pages reads like an unfinished sentence.
    """
    text = value
    marker = text.rfind("更多介绍")
    if marker != -1:
        tail = text[marker + len("更多介绍"):].strip(" ·、,，")
        if "。" not in tail and len(tail) <= 24:
            text = text[:marker].rstrip(" ·、,，")
    marker = text.rfind("More Info")
    if marker != -1:
        tail = text[marker + len("More Info"):].strip(" ·/|")
        if "." not in tail and len(tail) <= 24:
            text = text[:marker].rstrip(" ,，、·")
    for label in ("Detailed introduction (Chinese)", "MusicGen Online Demo", "MusicGen在线Demo"):
        if text.endswith(label):
            text = text[: -len(label)].rstrip(" ,，、·")
    return text.strip()


def tool_page(data, category_routes_, slug, lang, name, path, slug_routes, name_routes, base, indexable=True, details=None, pelicans=None):
    zh = lang == "zh"
    entries = [tool for tool in data[lang] if tool["name"] == name]
    tool = entries[0]
    categories = list(dict.fromkeys(entry["category"] for entry in entries))
    category = categories[0]
    category_path = category_routes_[lang][category]
    fee = tool["fee"] or ("未标明" if zh else "Unspecified")
    count = sum(1 for item in data[lang] if item["category"] == category)
    snapshot = data["meta"]["updatedAt"].replace("-", ".") if zh else data["meta"]["updatedAt"]
    body = clean_description(tool["description"])

    title = (f"{name} 是什么？功能、费用与替代工具 | Awesome AI Tools" if zh and not re.search(r"[/()（）]", name)
             else f"{name}：功能、费用与同类工具 | Awesome AI Tools" if zh
             else f"{name}: Features, Pricing & Alternatives | Awesome AI Tools")
    description = (f"{name} 收录于「{category}」分类，费用标注为「{fee}」。查看功能介绍、官网链接、同类替代工具与收录来源。"
                   if zh else
                   f"{name} is listed under {category} with pricing “{fee}”. See its description, official links, alternatives, and directory source.")

    alternates = {lang: path}
    for other, target in slug_routes[slug].items():
        alternates[other] = target
    other = "en" if zh else "zh"
    language_href = relative(alternates[other], path) if other in alternates else relative(HOMES[other], path)
    home = relative(HOMES[lang], path)
    assets = relative("", path)

    alternatives = [item for item in data[lang] if item["category"] == category and item["name"] != name][:6]
    alt_html = "\n".join(
        alternative_card(item, relative(name_routes[lang][item["name"]], path) if item["name"] in name_routes[lang] else None, lang)
        for item in alternatives) or f'<p class="data-note">{"该分类暂无同类工具。" if zh else "No other tools in this category yet."}</p>'

    links = "".join(
        f'<a class="{"primary" if index == 0 else ""}" href="{escape(link["url"])}" target="_blank" rel="noopener">{escape(link_label(link["label"], lang))} ↗</a>'
        for index, link in enumerate(tool["links"]))
    more = (f'<a href="{escape(tool["more"])}" target="_blank" rel="noopener">'
            f'{"社区详细介绍" if zh else "Community write-up"} ↗</a>') if tool["more"] else ''
    also_cats = categories[1:]
    also_sep = "、" if zh else ", "
    also = also_sep.join(f'<a href="{escape(relative(category_routes_[lang][c], path))}">{escape(c)}</a>' for c in also_cats)
    faq = [
        (f"{name} 是免费的吗？" if zh else f"Is {name} free?",
         f"目录中标注的费用为「{fee}」，具体价格、额度与条款请以官网为准。" if zh
         else f"The directory lists pricing as “{fee}”. Check the official site for current plans, limits, and terms."),
        (f"{name} 属于什么分类？" if zh else f"Which category is {name} in?",
         f"收录于「{category}」分类，该分类下共有 {count} 个工具，可在分类页浏览全部条目。" if zh
         else f"It is listed under {category}, which has {count} tools in total. Browse them all on the category page."),
    ]
    faq_html = "".join(f"<details><summary>{escape(question)}</summary><p>{escape(answer)}</p></details>" for question, answer in faq)

    robots_meta = "" if indexable else '<meta name="robots" content="noindex,follow">'
    details = details or {}
    pros = details.get("pros") or []
    cons = details.get("cons") or []
    detail_url = details.get("detailUrl") or tool.get("more") or ""
    pros_html = '<ul class="pc-list pros-list">' + "".join("<li>" + escape(x) + "</li>" for x in pros) + "</ul>" if pros else ""
    cons_html = '<ul class="pc-list cons-list">' + "".join("<li>" + escape(x) + "</li>" for x in cons) + "</ul>" if cons else ""
    pc_inner = ""
    if pros_html or cons_html or detail_url:
        pc_cols = ""
        if pros_html:
            pc_cols += f'<div class="pc-box"><h3>{"优势与特点" if zh else "Strengths"}</h3>{pros_html}</div>'
        if cons_html:
            pc_cols += f'<div class="pc-box"><h3>{"限制与注意" if zh else "Limitations"}</h3>{cons_html}</div>'
        pc_link = (f'<p class="pc-source"><a href="{escape(detail_url)}" target="_blank" rel="noopener">'
                   + ("查看 Awesome-AITools 详细介绍原帖 ↗</a></p>" if zh else "Read the Awesome-AITools write-up ↗</a></p>")) if detail_url else ""
        pc_caption = "摘自 Awesome-AITools 工具的详细介绍页（社区维护）" if zh else "Excerpted from the Awesome-AITools Discussion write-up"
        pc_inner = (f'<section class="tool-section tool-pc"><h2>{"优缺点与详情页要点" if zh else "Pros, limitations & notes"}</h2>'
                    f'<p class="pc-caption">{pc_caption}</p><div class="pc-grid">{pc_cols}</div>{pc_link}</section>')

    pel_section = ""
    if pelicans:
        ids = pelicans.get("tools", {}).get(lang, {}).get(name, [])
        specs = [pelicans["specimens"][i] for i in ids if i in pelicans.get("specimens", {})]
        if specs:
            pel_cards = []
            for sp in specs:
                link_bits = []
                if sp.get("postUrl"):
                    link_bits.append(f'<a href="{escape(sp["postUrl"])}" target="_blank" rel="noopener">' + ("Simon 原帖 ↗</a>" if zh else "Simon post ↗</a>"))
                if sp.get("galleryUrl"):
                    link_bits.append(f'<a href="{escape(sp["galleryUrl"])}" target="_blank" rel="noopener">' + ("对比画廊 ↗</a>" if zh else "Gallery ↗</a>"))
                meta_line = " · ".join(x for x in (sp["model"], sp.get("effort") or "", sp.get("postDate") or "") if x)
                cap = f'<p class="pel-caption">{escape(sp["caption"])}</p>' if sp.get("caption") else ""
                target_url = sp.get("postUrl") or sp.get("galleryUrl") or "#"
                pel_cards.append(
                    f'<figure class="pel-card"><a class="pel-img-wrap" href="{escape(target_url)}" target="_blank" rel="noopener">'
                    f'<img src="{assets}{escape(sp["image"])}" alt="{escape(sp["alt"])}" loading="lazy"></a>'
                    f'<figcaption><div class="pel-model">{escape(meta_line)}</div>{cap}<div class="pel-links">{" · ".join(link_bits)}</div></figcaption></figure>'
                )
            other_names = [n for n in pelicans.get("tools", {}).get(lang, {}) if n != name][:2]
            cmp_slugs = [slug_of(name_routes[lang][n], lang) for n in [name] + other_names if n in name_routes[lang]]
            cmp_url = relative(COMPARE_PATHS[lang], path) + "?tools=" + ",".join(cmp_slugs)
            note = pelicans["meta"]["noteZh" if zh else "noteEn"]
            pel_title = "鹈鹕骑自行车测试" if zh else "Pelican on a bicycle test"
            pel_cta = "加入同类模型对比 ↗" if zh else "Compare with peer models ↗"
            pel_section = (f'<section class="tool-section tool-pelicans"><div class="pel-head"><h2>{pel_title}</h2>'
                           f'<a class="pel-cmp-cta" href="{escape(cmp_url)}">{pel_cta}</a></div>'
                           f'<p class="pel-note">{escape(note)}</p><div class="pel-grid">{"".join(pel_cards)}</div></section>')

    listing = {"@context": "https://schema.org", "@type": "SoftwareApplication", "name": name,
               "url": base + path, "sameAs": [link["url"] for link in tool["links"]],
               "isPartOf": {"@type": "WebSite", "name": "Awesome AI Tools", "url": base}}
    faq_schema = {"@context": "https://schema.org", "@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": question, "acceptedAnswer": {"@type": "Answer", "text": answer}}
        for question, answer in faq]}

    return f'''<!doctype html>
<html lang="{LANG_CODES[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
{head(title, description, path, alternates, base, lang, [("工具目录" if zh else "Directory", HOMES[lang]), (category, category_path), (name, path)], image=(f"og/{lang}/tools/{slug}.png" if indexable else f"og/{lang}.png"))}
<script type="application/ld+json">{script_json(listing)}</script>
<script type="application/ld+json">{script_json(faq_schema)}</script>
{robots_meta}{stylesheet_tag(assets)}</head><body class="category-page tool-page-body" data-compare-lang="{lang}" data-compare-href="{relative(COMPARE_PATHS[lang], path)}">
{site_nav(lang, path, language_href=language_href)}
<main class="tool-page"><section class="tool-hero">
<nav class="breadcrumbs" aria-label="{"当前位置" if zh else "Breadcrumb"}"><a href="{home}">{"工具目录" if zh else "Directory"}</a><span aria-hidden="true"> / </span><a href="{relative(category_path, path)}">{escape(category)}</a><span aria-hidden="true"> / </span><span aria-current="page">{escape(name)}</span></nav>
<div class="tool-head"><span class="tool-icon" aria-hidden="true">{escape(next((c.upper() for c in name if c.isalnum()), "✳"))}</span><div><h1>{escape(name)}</h1></div></div>
<p class="tool-body">{escape(body)}</p>
<div class="tool-actions">{links}{more}<button type="button" class="compare-btn tool-compare-btn" data-compare-slug="{slug}" data-compare-name="{escape(name)}" aria-pressed="false">{"+ 加入对比" if zh else "+ Add to compare"}</button></div>
</section>
<dl class="tool-facts">
<div><dt>{"分类" if zh else "Category"}</dt><dd><a href="{relative(category_path, path)}">{escape(category)}</a></dd></div>
<div><dt>{"费用" if zh else "Pricing"}</dt><dd>{escape(fee)}</dd></div>
<div><dt>{"收录快照" if zh else "Snapshot"}</dt><dd>{escape(snapshot)}</dd></div>
<div><dt>{"同时收录于" if zh else "Also listed in"}</dt><dd>{also if also_cats else "—"}</dd></div>
</dl>
{pc_inner}{pel_section}<section class="tool-section"><h2>{"「" + escape(category) + "」下的同类工具" if zh else "Alternatives in " + escape(category)}</h2><div class="alt-grid">{alt_html}</div><p class="data-note">{"查看完整分类" if zh else "Browse the full category"}：<a class="subtle" href="{relative(category_path, path)}">{escape(category)} →</a></p></section>
<section class="tool-faq"><h2>{"常见问题" if zh else "Common questions"}</h2>{faq_html}</section>
</main>
{site_footer(lang, path)}<script src="{assets}compare.js?v={asset_version()}" defer></script></body></html>'''


def weekly_index_page(issues, base):
    path = WEEKLY_INDEX
    home = relative(HOMES["zh"], path)
    assets = relative("", path)
    title = "AI 周刊｜每周全球 AI 重磅动态精选 | Awesome AI Tools"
    description = "Awesome AI Tools 社区 AI 周刊归档：以克制、高效的新闻简报形式，每周精选全球前沿模型、开源生态、资本动向与 AI 安全监管要闻。"
    image = issues[0].get("banner") if issues and issues[0].get("banner") else "og/zh.png"
    discussions_url = f"{REPO}/discussions?discussions_q=is%3Aopen+label%3A%22AI+news%22"

    cards = []
    for issue in issues:
        issue_path = f"{WEEKLY_INDEX}{issue['slug']}/"
        href = relative(issue_path, path)
        banner_html = (
            f'<a class="weekly-card-media" href="{href}">'
            f'<img src="{assets}{escape(issue["banner"])}" alt="{escape(issue.get("short_title", issue["title"]))}" loading="lazy"></a>'
            if issue.get("banner") else ""
        )
        summary_html = "".join(f"<li>{escape(line)}</li>" for line in issue.get("summary", []))
        cards.append(
            f'<article class="weekly-card">{banner_html}<div class="weekly-card-body">'
            f'<div class="weekly-badge-row"><span class="weekly-badge">AI WEEKLY</span>'
            f'<span class="weekly-meta-text">{escape(issue["period"])} · 共 {len(issue["items"])} 条精选</span></div>'
            f'<h2><a href="{href}">{escape(issue["title"])}</a></h2>'
            f'<ul class="weekly-summary">{summary_html}</ul>'
            f'<div class="weekly-card-foot"><span class="weekly-meta-text">更新于 {escape(issue["date"])}</span>'
            f'<a class="weekly-read-more" href="{href}">阅读本期全文 →</a></div>'
            f'</div></article>'
        )

    collection_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "AI 周刊",
        "url": base + path,
        "inLanguage": "zh-CN",
        "isPartOf": {"@type": "WebSite", "name": "Awesome AI Tools", "url": base},
    }
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
{head(title, description, path, {"zh": path}, base, "zh", [("工具目录", HOMES["zh"]), ("AI 周刊", path)], image=image)}
<script type="application/ld+json">{script_json(collection_schema)}</script>
{stylesheet_tag(assets)}</head><body class="category-page weekly-body">
{site_nav("zh", path, active="weekly", language_href=relative(HOMES["en"], path))}
<main class="weekly-shell"><section class="weekly-index-head"><nav class="breadcrumbs" aria-label="当前位置"><a href="{home}">工具目录</a><span aria-hidden="true"> / </span><span aria-current="page">AI 周刊</span></nav>
<h1>AI 周刊</h1><p>每周精选全球 AI 领域最值得关注的模型发布、开源项目、前沿科研、资本动向与安全监管进展，去繁就简，直击事实与口径边界。</p>
<a class="weekly-source-link" href="{discussions_url}" target="_blank" rel="noopener">查看 GitHub Discussions 原始素材与讨论区 ↗</a></section>
<section class="weekly-list" aria-label="历期周刊">{"".join(cards)}</section></main>
{site_footer("zh", path)}</body></html>'''


def weekly_issue_page(issue, issues, base):
    path = f"{WEEKLY_INDEX}{issue['slug']}/"
    home = relative(HOMES["zh"], path)
    index_href = relative(WEEKLY_INDEX, path)
    assets = relative("", path)
    short_title = issue.get("short_title") or f"AI 周刊｜{issue['period']}"
    title = f"{short_title}：{issue['title']} | Awesome AI Tools"
    description = issue["description"]
    image = issue.get("banner") or "og/zh.png"

    toc_items = "".join(
        f'<li><a href="#{escape(item["id"])}">{escape(item.get("emoji", "•"))} {escape(item["title"])}</a></li>'
        for item in issue["items"]
    )
    sections = []
    for item in issue["items"]:
        paras = "".join(f"<p>{escape(p)}</p>" for p in item["paragraphs"])
        source_link = (
            f'<a href="{escape(item["source"])}" target="_blank" rel="noopener">原素材与参考链接 ↗</a>'
            if item.get("source") else "<span></span>"
        )
        sections.append(
            f'<section class="weekly-item" id="{escape(item["id"])}">'
            f'<h3>{escape(item["title"])}</h3>'
            f'{paras}'
            f'<div class="weekly-item-meta">{source_link}<a href="#toc">↑ 返回目录</a></div>'
            f'</section>'
        )

    banner_html = (
        f'<figure class="weekly-banner"><img src="{assets}{escape(issue["banner"])}" alt="{escape(short_title)}"></figure>'
        if issue.get("banner") else ""
    )
    source_meta = (
        f'<a href="{escape(issue["source_url"])}" target="_blank" rel="noopener">GitHub Discussion 原始素材 ↗</a>'
        if issue.get("source_url") else ""
    )

    idx = next((i for i, item in enumerate(issues) if item["slug"] == issue["slug"]), -1)
    nav_links = [f'<a href="{index_href}">← 返回全部周刊</a>']
    if idx > 0:
        newer = issues[idx - 1]
        nav_links.append(f'<a href="{relative(WEEKLY_INDEX + newer["slug"] + "/", path)}">下一期：{escape(newer["period"])} →</a>')
    if 0 <= idx < len(issues) - 1:
        older = issues[idx + 1]
        nav_links.append(f'<a href="{relative(WEEKLY_INDEX + older["slug"] + "/", path)}">上一期：{escape(older["period"])} →</a>')

    article_schema = {
        "@context": "https://schema.org",
        "@type": "NewsArticle",
        "headline": issue["title"],
        "description": description,
        "datePublished": issue["date"],
        "dateModified": issue["date"],
        "inLanguage": "zh-CN",
        "url": base + path,
        "image": [base + image],
        "publisher": {"@type": "Organization", "name": "Awesome-AITools", "url": REPO},
    }
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
{head(title, description, path, {"zh": path}, base, "zh", [("工具目录", HOMES["zh"]), ("AI 周刊", WEEKLY_INDEX), (issue["period"], path)], image=image)}
<script type="application/ld+json">{script_json(article_schema)}</script>
{stylesheet_tag(assets)}</head><body class="category-page weekly-body">
{site_nav("zh", path, active="weekly", language_href=relative(HOMES["en"], path))}
<main class="weekly-shell"><article class="weekly-article"><header class="weekly-article-head" style="height:auto;display:block;padding:0;border:0">
<nav class="breadcrumbs" aria-label="当前位置"><a href="{home}">工具目录</a><span aria-hidden="true"> / </span><a href="{index_href}">AI 周刊</a><span aria-hidden="true"> / </span><span aria-current="page">{escape(issue["period"])}</span></nav>
<div class="weekly-badge-row" style="margin-top:16px"><span class="weekly-badge">AI WEEKLY</span><span class="weekly-meta-text">{escape(issue["period"])} · 共 {len(issue["items"])} 条</span></div>
<h1>{escape(issue["title"])}</h1>
<div class="weekly-article-meta"><span>发布日期：{escape(issue["date"])}</span>{source_meta}</div></header>
{banner_html}
<nav class="weekly-toc" id="toc" aria-label="本期速览目录"><p class="weekly-toc-title">本期速览 · 共 {len(issue["items"])} 条</p><ol>{toc_items}</ol></nav>
{"".join(sections)}
<div class="weekly-article-foot">{"".join(nav_links)}<a href="#">回到顶部 ↑</a></div></article></main>
{site_footer("zh", path)}</body></html>'''


def render_bp_block(block, assets=""):
    kind = block["type"]
    if kind == "figure":
        caption = f'<figcaption>{format_inline(block["caption"])}</figcaption>' if block.get("caption") else ""
        return (
            f'<figure class="bp-figure">'
            f'<img src="{assets}{escape(block["src"])}" alt="{escape(block.get("alt", ""))}" loading="lazy">'
            f'{caption}</figure>'
        )
    if kind == "highlights":
        cols = block.get("columns", 2)
        grid_cls = "bp-highlights bp-highlights-3" if cols == 3 else "bp-highlights"
        cards = []
        for item in block["items"]:
            cards.append(
                f'<div class="bp-highlight-card">'
                f'<div class="bp-highlight-label">{escape(item["label"])}</div>'
                f'<p>{format_inline(item["text"])}</p>'
                f'</div>'
            )
        return f'<div class="{grid_cls}">{"".join(cards)}</div>'
    if kind == "action_cards":
        cards = []
        for item in block["items"]:
            cls = "bp-action-card bp-action-primary" if item.get("primary") else "bp-action-card"
            badge = f'<span class="bp-action-badge">{escape(item["badge"])}</span>' if item.get("badge") else ""
            cards.append(
                f'<a class="{cls}" href="{escape(item["url"])}" target="_blank" rel="noopener">'
                f'{badge}<h4>{escape(item["title"])}</h4>'
                f'<p>{escape(item["desc"])}</p>'
                f'<span class="bp-action-cta">{escape(item["cta"])}</span>'
                f'</a>'
            )
        return f'<div class="bp-action-grid">{"".join(cards)}</div>'
    if kind == "subheading":
        id_attr = f' id="{escape(block["id"])}"' if block.get("id") else ""
        return f'<h3{id_attr} class="bp-subheading">{escape(block["text"])}</h3>'
    if kind == "paragraphs":
        return "".join(f"<p>{format_inline(p)}</p>" for p in block["items"])
    if kind == "bullets":
        items = "".join(f"<li>{format_inline(item)}</li>" for item in block["items"])
        return f'<ul class="bp-list">{items}</ul>'
    if kind == "pyramid":
        layers = []
        for idx, layer in enumerate(block["layers"]):
            tone = escape(layer.get("tone", "mid"))
            layers.append(
                f'<div class="bp-pyramid-layer bp-tier-{tone}" style="--tier:{idx}">'
                f'<div class="bp-tier-meta">{escape(layer["level"])}</div>'
                f'<div class="bp-tier-title">{escape(layer["title"])}</div>'
                f'<p class="bp-tier-detail">{format_inline(layer["detail"])}</p>'
                f'</div>'
            )
        caption = f'<figcaption>{escape(block["caption"])}</figcaption>' if block.get("caption") else ""
        return f'<figure class="bp-pyramid" aria-label="{escape(block.get("caption", "倒金字塔模型"))}"><div class="bp-pyramid-stack">{"".join(layers)}</div>{caption}</figure>'
    if kind == "cases":
        cards = []
        for item in block["items"]:
            cards.append(
                f'<article class="bp-case-card">'
                f'<div class="bp-case-tag">{escape(item["tag"])}</div>'
                f'<h4>{escape(item["title"])}</h4>'
                f'<dl class="bp-case-dl">'
                f'<div><dt>问题</dt><dd>{format_inline(item["problem"])}</dd></div>'
                f'<div><dt>解法</dt><dd>{format_inline(item["solution"])}</dd></div>'
                f'<div><dt>结果</dt><dd>{format_inline(item["outcome"])}</dd></div>'
                f'</dl></article>'
            )
        return f'<div class="bp-cases">{"".join(cards)}</div>'
    if kind == "callout":
        title = f'<div class="bp-callout-title">{escape(block["title"])}</div>' if block.get("title") else ""
        return f'<aside class="bp-callout">{title}<p>{format_inline(block["text"])}</p></aside>'
    if kind == "quotes":
        items = []
        for idx, quote in enumerate(block["items"], 1):
            ctx = f'<footer>—— {escape(quote["context"])}</footer>' if quote.get("context") else ""
            items.append(
                f'<blockquote class="bp-quote">'
                f'<span class="bp-quote-num" aria-hidden="true">{idx:02d}</span>'
                f'<div class="bp-quote-body"><p>「{format_inline(quote["text"])}」</p>{ctx}</div>'
                f'</blockquote>'
            )
        return f'<div class="bp-quotes">{"".join(items)}</div>'
    if kind == "table":
        variant = block.get("variant", "standard")
        headers = "".join(f'<th scope="col">{escape(col)}</th>' for col in block["headers"])
        rows = []
        for row in block["rows"]:
            cells = []
            for c_idx, cell in enumerate(row):
                if variant == "timeline" and c_idx == 0:
                    cells.append(f'<td><span class="bp-time-pill">{escape(cell)}</span></td>')
                elif variant == "standard" and c_idx == 1:
                    cells.append(f'<td><span class="bp-nature-pill">{escape(cell)}</span></td>')
                else:
                    cells.append(f"<td>{format_inline(cell)}</td>")
            rows.append(f'<tr>{"".join(cells)}</tr>')
        note = f'<p class="bp-table-note">{format_inline(block["note"])}</p>' if block.get("note") else ""
        return f'<div class="bp-table-wrap"><table class="bp-table bp-table-{escape(variant)}"><thead><tr>{headers}</tr></thead><tbody>{"".join(rows)}</tbody></table></div>{note}'
    if kind == "numbered":
        items = []
        for idx, item in enumerate(block["items"], 1):
            items.append(
                f'<li class="bp-numbered-card">'
                f'<span class="bp-step-num" aria-hidden="true">{idx:02d}</span>'
                f'<div><h4>{escape(item["title"])}</h4><p>{format_inline(item["body"])}</p></div>'
                f'</li>'
            )
        return f'<ol class="bp-numbered">{"".join(items)}</ol>'
    raise ValueError(f"Unsupported best-practice block type: {kind!r}")


def best_practices_index_page(articles, base):
    path = BEST_PRACTICES_INDEX
    home = relative(HOMES["zh"], path)
    assets = relative("", path)
    title = "最佳实践｜一线 AI 工程方法论与深度演讲精读 | Awesome AI Tools"
    description = "Awesome AI Tools 最佳实践板块：收录一线工程团队与实践者的 AI 研发方法论、深度演讲精读、工程案例拆解与事实核对，提供清晰易读的长文阅读体验。"
    image = "og/zh/best-practices/index.png"
    discussions_url = f"{REPO}/discussions"

    cards = []
    for article in articles:
        article_path = f"{BEST_PRACTICES_INDEX}{article['slug']}/"
        href = relative(article_path, path)
        tags_html = "".join(f'<span class="bp-tag">{escape(tag)}</span>' for tag in article.get("tags", []))
        summary_html = "".join(f"<li>{format_inline(line)}</li>" for line in article.get("summary", []))
        speaker_line = article["speaker"]["name"] if article.get("speaker") else ""
        meta_parts = [p for p in (speaker_line, article.get("read_time", "")) if p]
        stats_strip = ""
        if article.get("stats"):
            stat_items = "".join(
                f'<div><strong>{escape(s["value"])}</strong><span>{escape(s["label"])}</span></div>'
                for s in article["stats"][:4]
            )
            stats_strip = f'<div class="bp-card-stats">{stat_items}</div>'
        banner_html = (
            f'<a class="bp-card-media" href="{href}">'
            f'<img src="{assets}{escape(article["banner"])}" alt="{escape(article.get("banner_alt", article["title"]))}" loading="lazy"></a>'
            if article.get("banner") else ""
        )
        cards.append(
            f'<article class="bp-card">{banner_html}<div class="bp-card-inner">'
            f'<div class="bp-card-top"><span class="bp-badge">{escape(article.get("category", "最佳实践"))}</span>'
            f'<div class="bp-tags">{tags_html}</div></div>'
            f'<h2><a href="{href}">{escape(article["title"])}</a></h2>'
            f'<p class="bp-card-sub">{escape(article.get("subtitle", article["description"]))}</p>'
            f'{stats_strip}'
            f'<ul class="bp-card-summary">{summary_html}</ul>'
            f'<div class="bp-card-foot">'
            f'<span class="bp-meta-text">{escape(" · ".join([article["date"], *meta_parts]))}</span>'
            f'<a class="bp-read-more" href="{href}">查看图解精读 →</a>'
            f'</div></div></article>'
        )

    collection_schema = {
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": "最佳实践",
        "url": base + path,
        "inLanguage": "zh-CN",
        "isPartOf": {"@type": "WebSite", "name": "Awesome AI Tools", "url": base},
    }
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
{head(title, description, path, {"zh": path}, base, "zh", [("工具目录", HOMES["zh"]), ("最佳实践", path)], image=image)}
<script type="application/ld+json">{script_json(collection_schema)}</script>
{stylesheet_tag(assets)}</head><body class="category-page bp-body">
{site_nav("zh", path, active="practices", language_href=relative(HOMES["en"], path))}
<main class="bp-index-shell"><section class="bp-index-head"><nav class="breadcrumbs" aria-label="当前位置"><a href="{home}">工具目录</a><span aria-hidden="true"> / </span><span aria-current="page">最佳实践</span></nav>
<div class="eyebrow" style="margin-top:18px"><span></span> ENGINEERING BEST PRACTICES</div>
<h1>最佳实践</h1><p>收录一线工程团队与实践者的 AI 研发方法论、深度演讲精读与可复用工程范式。每篇均提炼核心要点、关键案例与口径核对，并保留完整阅读体验。</p>
<a class="bp-source-link" href="{discussions_url}" target="_blank" rel="noopener">前往 GitHub Discussions 参与讨论 ↗</a></section>
<section class="bp-list-grid" aria-label="最佳实践列表">{"".join(cards)}</section></main>
{site_footer("zh", path)}</body></html>'''


def best_practice_article_page(article, articles, base):
    path = f"{BEST_PRACTICES_INDEX}{article['slug']}/"
    home = relative(HOMES["zh"], path)
    index_href = relative(BEST_PRACTICES_INDEX, path)
    assets = relative("", path)
    short_title = article.get("short_title") or article["title"]
    title = f"{short_title}｜最佳实践 | Awesome AI Tools"
    description = article["description"]
    image = f"og/zh/best-practices/{article['slug']}.png"

    toc_entries = [(sec["id"], sec.get("toc") or sec["title"]) for sec in article["sections"]]
    transcript = article.get("transcript")
    if transcript:
        tr_id = transcript.get("id", "full-transcript")
        toc_entries.append((tr_id, transcript.get("toc") or transcript["title"]))
    toc_links_html = "".join(f'<li><a href="#{escape(sec_id)}">{escape(label)}</a></li>' for sec_id, label in toc_entries)

    tags_html = "".join(f'<span class="bp-tag">{escape(tag)}</span>' for tag in article.get("tags", []))
    speaker_html = ""
    if article.get("speaker"):
        sp = article["speaker"]
        speaker_html = (
            f'<div class="bp-speaker-box">'
            f'<div class="bp-speaker-row"><strong>{escape(sp["name"])}</strong><span>{escape(sp["role"])}</span></div>'
            f'<p>{escape(sp["bio"])}</p>'
            f'<p class="bp-speaker-event">{escape(sp["event"])}</p>'
            f'</div>'
        )
    quick_links_html = ""
    if article.get("links"):
        link_items = "".join(
            f'<a href="{escape(link["url"])}" target="_blank" rel="noopener">{escape(link["label"])} ↗</a>'
            for link in article["links"]
        )
        quick_links_html = f'<div class="bp-quick-links">{link_items}</div>'

    stats_html = ""
    if article.get("stats"):
        stat_cards = "".join(
            f'<div class="bp-stat-card"><strong>{escape(s["value"])}</strong><span>{escape(s["label"])}</span><small>{escape(s.get("note", ""))}</small></div>'
            for s in article["stats"]
        )
        stats_html = f'<section class="bp-stats" aria-label="核心数据">{stat_cards}</section>'

    thesis_html = ""
    if article.get("thesis"):
        thesis_html = (
            f'<section class="bp-thesis">'
            f'<div class="bp-thesis-label">{escape(article["thesis"]["label"])}</div>'
            f'<p>{escape(article["thesis"]["text"])}</p>'
            f'</section>'
        )

    lead_html = ""
    if article.get("lead_note"):
        paras = "".join(f"<p>{format_inline(p)}</p>" for p in article["lead_note"])
        lead_html = f'<section class="bp-lead" aria-label="导读">{paras}</section>'

    hero_figure_html = ""
    if article.get("banner"):
        cap = f'<figcaption>{format_inline(article["banner_caption"])}</figcaption>' if article.get("banner_caption") else ""
        hero_figure_html = (
            f'<figure class="bp-figure bp-hero-figure">'
            f'<img src="{assets}{escape(article["banner"])}" alt="{escape(article.get("banner_alt", article["title"]))}">'
            f'{cap}</figure>'
        )

    sections_html = []
    for sec in article["sections"]:
        body_html = "\n".join(render_bp_block(block, assets=assets) for block in sec["blocks"])
        sections_html.append(
            f'<section class="bp-section" id="{escape(sec["id"])}">'
            f'<h2>{escape(sec["title"])}</h2>'
            f'{body_html}'
            f'</section>'
        )

    transcript_html = ""
    if transcript:
        tr_id = transcript.get("id", "full-transcript")
        intro_html = "".join(f"<p>{format_inline(p)}</p>" for p in transcript.get("intro", []))
        chapter_pills = "".join(
            f'<a href="#{escape(ch["id"])}">{escape(ch["title"])}</a>'
            for ch in transcript.get("chapters", [])
        )
        chapters_html = []
        for ch in transcript.get("chapters", []):
            time_badge = f'<span class="bp-time-pill">{escape(ch["time"])}</span>' if ch.get("time") else ""
            paras = "".join(f"<p>{format_inline(p)}</p>" for p in ch["paragraphs"])
            chapters_html.append(
                f'<section class="bp-chapter" id="{escape(ch["id"])}">'
                f'<h3>{time_badge}<span>{escape(ch["title"])}</span></h3>'
                f'{paras}'
                f'</section>'
            )
        transcript_html = (
            f'<section class="bp-transcript-wrap" id="{escape(tr_id)}">'
            f'<details class="bp-transcript" open>'
            f'<summary><span>{escape(transcript["title"])}</span><small>点击可展开或收起全文译稿</small></summary>'
            f'<div class="bp-transcript-body">'
            f'<div class="bp-transcript-intro">{intro_html}</div>'
            f'<nav class="bp-chapter-pills" aria-label="文字稿章节跳转">{chapter_pills}</nav>'
            f'{"".join(chapters_html)}'
            f'</div></details></section>'
        )

    idx = next((i for i, item in enumerate(articles) if item["slug"] == article["slug"]), -1)
    nav_links = [f'<a href="{index_href}">← 返回全部最佳实践</a>']
    if idx > 0:
        newer = articles[idx - 1]
        nav_links.append(f'<a href="{relative(BEST_PRACTICES_INDEX + newer["slug"] + "/", path)}">下一篇：{escape(newer.get("short_title", newer["title"]))} →</a>')
    if 0 <= idx < len(articles) - 1:
        older = articles[idx + 1]
        nav_links.append(f'<a href="{relative(BEST_PRACTICES_INDEX + older["slug"] + "/", path)}">上一篇：{escape(older.get("short_title", older["title"]))} →</a>')

    article_schema = {
        "@context": "https://schema.org",
        "@type": "TechArticle",
        "headline": article["title"],
        "description": description,
        "datePublished": article["date"],
        "dateModified": article["date"],
        "inLanguage": "zh-CN",
        "url": base + path,
        "image": [base + image],
        "publisher": {"@type": "Organization", "name": "Awesome-AITools", "url": REPO},
    }
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
{head(title, description, path, {"zh": path}, base, "zh", [("工具目录", HOMES["zh"]), ("最佳实践", BEST_PRACTICES_INDEX), (short_title, path)], image=image)}
<script type="application/ld+json">{script_json(article_schema)}</script>
{stylesheet_tag(assets)}</head><body class="category-page bp-body">
{site_nav("zh", path, active="practices", language_href=relative(HOMES["en"], path))}
<main class="bp-layout">
<aside class="bp-rail" aria-label="文章目录">
<div class="bp-rail-card"><p class="bp-rail-title">阅读目录</p><ol>{toc_links_html}</ol><a class="bp-rail-top" href="#">↑ 回到顶部</a></div>
</aside>
<article class="bp-article">
<header class="bp-article-head" style="height:auto;display:block;padding:0;border:0">
<nav class="breadcrumbs" aria-label="当前位置"><a href="{home}">工具目录</a><span aria-hidden="true"> / </span><a href="{index_href}">最佳实践</a><span aria-hidden="true"> / </span><span aria-current="page">{escape(short_title)}</span></nav>
<div class="bp-card-top" style="margin-top:18px"><span class="bp-badge">{escape(article.get("category", "最佳实践"))}</span><div class="bp-tags">{tags_html}</div></div>
<h1>{escape(article["title"])}</h1>
<p class="bp-article-sub">{escape(article.get("subtitle", ""))}</p>
<div class="bp-article-meta"><span>收录日期：{escape(article["date"])}</span>{f'<span>{escape(article["read_time"])}</span>' if article.get("read_time") else ''}</div>
{speaker_html}
{quick_links_html}
</header>
{stats_html}
{thesis_html}
{hero_figure_html}
<nav class="bp-mobile-toc" id="toc" aria-label="本文目录"><p class="bp-rail-title">本文目录</p><ol>{toc_links_html}</ol></nav>
{lead_html}
{"".join(sections_html)}
{transcript_html}
<div class="bp-article-foot">{"".join(nav_links)}<a href="#">回到顶部 ↑</a></div>
</article>
</main>
{site_footer("zh", path)}</body></html>'''


def load_freebies():
    docs = {}
    for lang in ("zh", "en"):
        path = FREEBIES_DIR / f"{lang}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("lang") != lang or not doc.get("sections"):
            raise ValueError(f"Invalid freebies JSON: {path}")
        serialized = json.dumps(doc, ensure_ascii=False).lower()
        if "aihot" in serialized:
            raise ValueError(f"AIHOT reference is not allowed in freebies JSON: {path}")
        masters = 0
        for section in doc["sections"]:
            for block in section.get("blocks", []):
                if block.get("type") == "table":
                    width = len(block.get("headers", []))
                    if not width:
                        raise ValueError(f"Empty table headers in {path}")
                    for row in block.get("rows", []):
                        if len(row) != width:
                            raise ValueError(f"Table row width mismatch in {path}: {row}")
                    if block.get("master"):
                        masters += 1
        if masters != 1:
            raise ValueError(f"Expected exactly one master table in {path}, got {masters}")
        docs[lang] = doc
    return docs


def render_freebies_inline(text):
    parts = []
    pos = 0
    for match in _INLINE_RE.finditer(text):
        if match.start() > pos:
            parts.append(escape(text[pos:match.start()]))
        if match.group(1) is not None:
            parts.append(f"<code>{escape(match.group(1))}</code>")
        elif match.group(2) is not None:
            parts.append(f"<strong>{escape(match.group(2))}</strong>")
        else:
            parts.append(f'<a href="{escape(match.group(4))}" target="_blank" rel="noopener">{escape(match.group(3))}</a>')
        pos = match.end()
    if pos < len(text):
        parts.append(escape(text[pos:]))
    return "".join(parts)


def _render_freebies_table(block, lang):
    master = bool(block.get("master"))
    head_html = "<thead><tr>" + "".join(f"<th scope=\"col\">{render_freebies_inline(h)}</th>" for h in block["headers"]) + "</tr></thead>"
    rows_html = []
    for row in block["rows"]:
        cells = "".join(f"<td>{render_freebies_inline(cell)}</td>" for cell in row)
        rows_html.append(f"<tr>{cells}</tr>")
    classes = "freebies-table" + ("" if master else " freebies-table-compact")
    table_html = f'<div class="freebies-table-wrap"><table class="{classes}"{" data-freebies-table" if master else ""}>{head_html}<tbody>{"".join(rows_html)}</tbody></table></div>'
    if not master:
        return table_html
    zh = lang == "zh"
    total = len(block["rows"])
    filters = [
        ("all", "全部" if zh else "All"),
        ("daily", "每天可领" if zh else "Daily"),
        ("monthly", "每月可领" if zh else "Monthly"),
        ("new", "新人·限时" if zh else "New & limited"),
    ]
    buttons = "".join(
        f'<button type="button" data-freebies-filter="{key}" class="{"active" if key == "all" else ""}" aria-pressed="{"true" if key == "all" else "false"}">{escape(label)}</button>'
        for key, label in filters
    )
    initial_count = f"共 {total} 项" if zh else f"{total} items"
    empty_text = "没有匹配的条目，换个关键词试试。" if zh else "No matching offers. Try another keyword."
    search_label = "搜索产品、额度或门槛…" if zh else "Search product, allowance or terms…"
    tools = (
        f'<div class="freebies-table-tools"><label class="freebies-search"><span aria-hidden="true">⌕</span>'
        f'<input type="search" data-freebies-search placeholder="{escape(search_label)}" aria-label="{escape(search_label)}"></label>'
        f'<div class="freebies-filters" role="group" aria-label="{"按领取频率筛选" if zh else "Filter by cadence"}">{buttons}</div>'
        f'<span class="freebies-count" data-freebies-count aria-live="polite">{initial_count}</span></div>'
    )
    empty_html = f'<p class="freebies-empty" data-freebies-empty hidden>{escape(empty_text)}</p>'
    return f'<div class="freebies-table-box" data-freebies-box data-lang="{lang}">{tools}{table_html}{empty_html}</div>'


def render_freebies_blocks(blocks, lang):
    html = []
    for block in blocks:
        kind = block["type"]
        if kind == "p":
            html.append(f'<p>{render_freebies_inline(block["text"])}</p>')
        elif kind == "subhead":
            html.append(f'<h3>{render_freebies_inline(block["text"])}</h3>')
        elif kind == "quote":
            html.append(f'<blockquote class="freebies-note"><p>{render_freebies_inline(block["text"])}</p></blockquote>')
        elif kind in {"ul", "ol"}:
            items = "".join(f"<li>{render_freebies_inline(item)}</li>" for item in block["items"])
            tag = "ul" if kind == "ul" else "ol"
            cls = "freebies-list" if kind == "ul" else "freebies-list freebies-ol"
            html.append(f'<{tag} class="{cls}">{items}</{tag}>')
        elif kind == "table":
            html.append(_render_freebies_table(block, lang))
        else:
            raise ValueError(f"Unsupported freebies block type: {kind}")
    return "\n".join(html)


def freebies_page(doc, base):
    lang = doc["lang"]
    zh = lang == "zh"
    path = FREEBIES_PATHS[lang]
    other_lang = "en" if zh else "zh"
    other_href = relative(FREEBIES_PATHS[other_lang], path)
    home = relative(HOMES[lang], path)
    assets = relative("", path)
    title = doc["title"]
    description = doc["description"]
    seo = head(
        title, description, path, FREEBIES_PATHS, base, lang,
        breadcrumb=[("工具目录" if zh else "Directory", HOMES[lang]), ("免费羊毛" if zh else "Freebies", path)],
        image=f"og/{lang}.png",
    )
    intro_html = render_freebies_blocks(doc.get("intro", []), lang)
    sections_html = []
    toc_items = []
    for section in doc["sections"]:
        anchor = section["id"]
        toc_items.append(f'<li><a href="#{escape(anchor)}">{escape(section["title"])}</a></li>')
        sections_html.append(
            f'<section class="freebies-section" id="{escape(anchor)}"><h2>{escape(section["title"])}</h2>{render_freebies_blocks(section["blocks"], lang)}</section>'
        )
    source_url = escape(doc["source_url"])
    nav_dir = "工具目录" if zh else "Directory"
    nav_freebies = "免费羊毛" if zh else "Freebies"
    cta_text = "查看 GitHub 原帖与最新讨论 ↗" if zh else "View GitHub discussion & replies ↗"
    toc_title = "本页目录" if zh else "On this page"
    foot_note = ("内容整理自社区维护的 GitHub Discussion（CC BY 4.0），所有额度、价格与活动规则请以厂商当前页面为准。" if zh
                 else "Compiled from our community-maintained GitHub Discussion (CC BY 4.0). Allowances and terms are governed by each vendor's current page.")
    other_label = "English" if zh else "中文"
    return f'''<!doctype html><html lang="{"zh-CN" if zh else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{escape(description)}"><title>{escape(title)}</title>{stylesheet_tag(assets)}{seo}</head><body class="category-page freebies-body">
{site_nav(lang, path, active="freebies", language_href=other_href)}
<main class="freebies-shell"><nav class="breadcrumbs" aria-label="{"当前位置" if zh else "Breadcrumb"}"><a href="{home}">{nav_dir}</a><span aria-hidden="true"> / </span><span aria-current="page">{nav_freebies}</span></nav>
<section class="freebies-hero"><span class="freebies-badge">{"FREE ALLOWANCES" if zh else "FREE TOKENS & CREDITS"}</span><h1>{escape(title)}</h1>{intro_html}<div class="freebies-actions"><a class="primary" href="{source_url}" target="_blank" rel="noopener">{cta_text}</a><a class="subtle" href="{other_href}">{"English version →" if zh else "中文版本 →"}</a></div></section>
<div class="freebies-layout"><aside class="freebies-aside"><nav class="freebies-toc" aria-label="{toc_title}"><p class="aside-title">{toc_title}</p><ul>{"".join(toc_items)}</ul></nav></aside><div class="freebies-content">{"".join(sections_html)}</div></div>
<p class="freebies-foot">{escape(foot_note)} <a href="{source_url}" target="_blank" rel="noopener">GitHub Discussions ↗</a></p></main>
{site_footer(lang, path)}<script src="{assets}freebies.js?v={asset_version()}" defer></script></body></html>'''



def load_coding_plan():
    docs = {}
    for lang in ("zh", "en"):
        path = CODING_PLAN_DIR / f"{lang}.json"
        doc = json.loads(path.read_text(encoding="utf-8"))
        if doc.get("lang") != lang or not doc.get("sections") or not doc.get("quick_picks"):
            raise ValueError(f"Invalid coding-plan JSON: {path}")
        validate = False
        for section in doc["sections"]:
            for block in section.get("blocks", []):
                if block.get("type") == "table":
                    width = len(block.get("headers", []))
                    if not width:
                        raise ValueError(f"Empty table headers in {path}")
                    for row in block.get("rows", []):
                        if len(row) != width:
                            raise ValueError(f"Table row width mismatch in {path}: {row}")
                    if block.get("filters"):
                        validate = True
        if not validate:
            raise ValueError(f"No filterable tables in {path}")
        docs[lang] = doc
    return docs


def _render_cp_md_inline(text):
    pattern = re.compile(r"`([^`]+)`|\*\*([^*]+)\*\*|\[([^\]]+)\]\((https?://[^)\s]+)\)|~~([^~]+)~~")
    parts = []
    pos = 0
    for match in pattern.finditer(text):
        if match.start() > pos:
            parts.append(escape(text[pos:match.start()]))
        if match.group(1) is not None:
            parts.append(f"<code>{escape(match.group(1))}</code>")
        elif match.group(2) is not None:
            parts.append(f"<strong>{_render_cp_md_inline(match.group(2))}</strong>")
        elif match.group(3) is not None:
            parts.append(f'<a href="{escape(match.group(4))}" target="_blank" rel="noopener">{escape(match.group(3))}</a>')
        else:
            parts.append(f"<s>{escape(match.group(5))}</s>")
        pos = match.end()
    if pos < len(text):
        parts.append(escape(text[pos:]))
    return "".join(parts)


def render_coding_plan_inline(text):
    return "<br>".join(_render_cp_md_inline(seg) for seg in re.split(r"<br\s*/?>", text))


def _render_coding_plan_table(block, lang):
    filterable = bool(block.get("filters"))
    head_html = "<thead><tr>" + "".join(f'<th scope="col">{render_coding_plan_inline(h)}</th>' for h in block["headers"]) + "</tr></thead>"
    rows_html = []
    for row in block["rows"]:
        cells = "".join(f"<td>{render_coding_plan_inline(cell)}</td>" for cell in row)
        rows_html.append(f"<tr>{cells}</tr>")
    classes = "freebies-table" if filterable else "freebies-table freebies-table-compact"
    table_html = f'<div class="freebies-table-wrap"><table class="{classes}"{" data-cp-table" if filterable else ""}>{head_html}<tbody>{"".join(rows_html)}</tbody></table></div>'
    if not filterable:
        return table_html
    zh = lang == "zh"
    kind = block.get("table_kind", "")
    total = len(block["rows"])
    filters = [
        ("all", "全部" if zh else "All"),
        ("no5h", "无 5h 限额" if zh else "No 5h limit"),
        ("mm", "多模态" if zh else "Multimodal"),
        ("promo", "优惠 / 试用" if zh else "Promos & trials"),
    ]
    if kind == "ide" and zh:
        filters = [("all", "全部"), ("promo", "优惠 / 试用")]
    elif kind == "ide" and not zh:
        filters = [("all", "All"), ("promo", "Promos & trials")]
    buttons = "".join(
        f'<button type="button" data-cp-filter="{key}" class="{"active" if key == "all" else ""}" aria-pressed="{"true" if key == "all" else "false"}">{escape(label)}</button>'
        for key, label in filters
    )
    initial_count = f"共 {total} 项" if zh else f"{total} plans"
    empty_text = "没有匹配的套餐，换个关键词或重置筛选。" if zh else "No matching plans. Try another keyword or reset the filter."
    search_label = "搜索厂商、模型或额度规则…" if zh else "Search vendor, model or quota terms…"
    group_label = "按套餐特性筛选" if zh else "Filter by plan feature"
    tools = (
        f'<div class="freebies-table-tools"><label class="freebies-search"><span aria-hidden="true">⌕</span>'
        f'<input type="search" data-cp-search placeholder="{escape(search_label)}" aria-label="{escape(search_label)}"></label>'
        f'<div class="freebies-filters" role="group" aria-label="{escape(group_label)}">{buttons}</div>'
        f'<span class="freebies-count" data-cp-count aria-live="polite">{initial_count}</span></div>'
    )
    empty_html = f'<p class="freebies-empty" data-cp-empty hidden>{escape(empty_text)}</p>'
    return f'<div class="freebies-table-box" data-cp-box data-lang="{lang}">{tools}{table_html}{empty_html}</div>'


def render_coding_plan_blocks(blocks, lang):
    html = []
    for block in blocks:
        kind = block["type"]
        if kind == "p":
            html.append(f'<p>{render_coding_plan_inline(block["text"])}</p>')
        elif kind == "subhead":
            html.append(f'<h3>{render_coding_plan_inline(block["text"])}</h3>')
        elif kind == "quote":
            html.append(f'<blockquote class="freebies-note"><p>{render_coding_plan_inline(block["text"])}</p></blockquote>')
        elif kind in {"ul", "ol"}:
            items = "".join(f"<li>{render_coding_plan_inline(item)}</li>" for item in block["items"])
            tag = "ul" if kind == "ul" else "ol"
            cls = "freebies-list" if kind == "ul" else "freebies-list freebies-ol"
            html.append(f'<{tag} class="{cls}">{items}</{tag}>')
        elif kind == "table":
            html.append(_render_coding_plan_table(block, lang))
        else:
            raise ValueError(f"Unsupported coding-plan block type: {kind}")
    return "\n".join(html)


def coding_plan_page(doc, base):
    lang = doc["lang"]
    zh = lang == "zh"
    path = CODING_PLAN_PATHS[lang]
    other_lang = "en" if zh else "zh"
    other_href = relative(CODING_PLAN_PATHS[other_lang], path)
    home = relative(HOMES[lang], path)
    assets = relative("", path)
    title = doc["title"]
    description = doc["description"]
    label = "编程套餐对比" if zh else "Coding Plans"
    seo = head(
        title, description, path, CODING_PLAN_PATHS, base, lang,
        breadcrumb=[("工具目录" if zh else "Directory", HOMES[lang]), (label, path)],
        image=f"og/{lang}.png",
    )
    intro_html = render_coding_plan_blocks(doc.get("intro", []), lang)
    picks_html = render_coding_plan_blocks(doc.get("quick_picks", []), lang)
    picks_title = "⚡ 直接看结论（30 秒抄作业）" if zh else "⚡ TL;DR — 30-second picks"
    sections_html = []
    toc_items = [f'<li><a href="#top-picks">{picks_title}</a></li>']
    for section in doc["sections"]:
        anchor = section["id"]
        toc_items.append(f'<li><a href="#{escape(anchor)}">{escape(section["title"])}</a></li>')
        sections_html.append(
            f'<section class="freebies-section" id="{escape(anchor)}"><h2>{escape(section["title"])}</h2>{render_coding_plan_blocks(section["blocks"], lang)}</section>'
        )
    source_url = escape(doc["source_url"])
    nav_dir = "工具目录" if zh else "Directory"
    cta_text = "查看 GitHub 原帖与最新讨论 ↗" if zh else "View GitHub discussion & replies ↗"
    toc_title = "本页目录" if zh else "On this page"
    updated_label = f"数据快照：{escape(doc['source_updated_at'])}" if doc.get("source_updated_at") else ""
    foot_note = ("内容整理自社区维护的 GitHub Discussion（CC BY 4.0）。套餐价格、额度与活动随时变动，请以厂商当前购买页为准。" if zh
                 else "Compiled from our community-maintained GitHub Discussion (CC BY 4.0). Prices, quotas and promos change frequently — always check the vendor's live page.")
    return f'''<!doctype html><html lang="{"zh-CN" if zh else "en"}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="description" content="{escape(description)}"><title>{escape(title)}</title>{stylesheet_tag(assets)}{seo}</head><body class="category-page freebies-body cp-body">
{site_nav(lang, path, active="coding-plan", language_href=other_href)}
<main class="freebies-shell"><nav class="breadcrumbs" aria-label="{"当前位置" if zh else "Breadcrumb"}"><a href="{home}">{nav_dir}</a><span aria-hidden="true"> / </span><span aria-current="page">{label}</span></nav>
<section class="freebies-hero"><span class="freebies-badge">{"CODING PLAN & TOKEN PLAN" if zh else "AI CODING SUBSCRIPTIONS"}</span><h1>{escape(title)}</h1>{intro_html}<div class="freebies-actions"><a class="primary" href="{source_url}" target="_blank" rel="noopener">{cta_text}</a><a class="subtle" href="{other_href}">{"English version →" if zh else "中文版本 →"}</a></div></section>
<section class="freebies-section cp-picks" id="top-picks"><h2>{picks_title}</h2>{picks_html}</section>
<div class="freebies-layout"><aside class="freebies-aside"><nav class="freebies-toc" aria-label="{toc_title}"><p class="aside-title">{toc_title}</p><ul>{"".join(toc_items)}</ul></nav></aside><div class="freebies-content">{"".join(sections_html)}</div></div>
<p class="freebies-foot">{escape(foot_note)} {updated_label} · <a href="{source_url}" target="_blank" rel="noopener">GitHub Discussions ↗</a></p></main>
{site_footer(lang, path)}<script src="{assets}coding-plan.js?v={asset_version()}" defer></script></body></html>'''



def load_tool_details():
    if not TOOL_DETAILS_PATH.is_file():
        return {"zh": {}, "en": {}}
    doc = json.loads(TOOL_DETAILS_PATH.read_text(encoding="utf-8"))
    for lang in ("zh", "en"):
        if not isinstance(doc.get(lang), dict):
            raise ValueError(f"Invalid tool_details.json for {lang}")
        for name, entry in doc[lang].items():
            if not isinstance(entry.get("pros", []), list) or not isinstance(entry.get("cons", []), list):
                raise ValueError(f"Invalid pros/cons lists for {lang}:{name}")
            if entry.get("detailUrl", "") and not entry["detailUrl"].startswith("https://github.com/ikaijua/Awesome-AITools/discussions/"):
                raise ValueError(f"Unexpected detailUrl for {name}: {entry['detailUrl']}")
    return doc


def load_pelicans(data):
    if not PELICANS_PATH.is_file():
        return None
    doc = json.loads(PELICANS_PATH.read_text(encoding="utf-8"))
    specs = doc.get("specimens", {})
    for sid, sp in specs.items():
        img = sp.get("image", "")
        if not img.startswith("assets/pelicans/") or not (ROOT / "site" / img).is_file():
            raise ValueError(f"Pelican image missing for {sid}: {img}")
        for url_key in ("postUrl", "galleryUrl"):
            val = sp.get(url_key) or ""
            if val and urlsplit(val).netloc not in {"simonwillison.net", "static.simonwillison.net"}:
                raise ValueError(f"Unexpected pelican source URL for {sid}: {val}")
    names = {lang: {t["name"] for t in data[lang]} for lang in HOMES}
    aliases = combined_names(data)
    for lang in ("zh", "en"):
        tools = {}
        for tname, ids in doc.get("tools", {}).get(lang, {}).items():
            tname = aliases[lang].get(tname, tname)
            if tname not in names[lang]:
                raise ValueError(f"Pelican mapping tool not in {lang} catalog: {tname}")
            for i in ids:
                if i not in specs:
                    raise ValueError(f"Unknown pelican specimen id {i} for {tname}")
                if i not in tools.setdefault(tname, []):
                    tools[tname].append(i)
        doc.setdefault("tools", {})[lang] = tools
    return doc


def pelican_cards_static(specs, assets_prefix):
    cards = []
    for sp in specs:
        cap = f'<p class="pel-caption">{escape(sp["caption"])}</p>' if sp.get("caption") else ""
        meta_line = " · ".join(x for x in (sp["model"], sp.get("effort") or "", sp.get("postDate") or "") if x)
        cards.append(
            f'<figure class="pel-card"><div class="pel-img-wrap"><img src="{escape(assets_prefix + sp["image"])}" '
            f'alt="{escape(sp["alt"])}" loading="lazy"></div><figcaption><div class="pel-model">{escape(meta_line)}</div>{cap}</figcaption></figure>'
        )
    return "".join(cards)


def compare_page(data, routes, lang, name_routes, tool_details, pelicans, base):
    zh = lang == "zh"
    path = COMPARE_PATHS[lang]
    home = relative(HOMES[lang], path)
    assets = relative("", path)
    title = "工具对比：最多 3 款工具优缺点与模型鹈鹕测试对比 | Awesome AI Tools" if zh else "Compare AI Tools: Up to 3 tools, pros & cons, and pelican tests | Awesome AI Tools"
    description = ("并排对比最多 3 款 AI 工具的费用、特点、优缺点与链接；模型工具可同时对比 Simon Willison 鹈鹕骑自行车测试结果。"
                   if zh else "Compare up to 3 AI tools side by side on pricing, strengths, limitations, links, and Simon Willison's pelican SVG test for models.")

    payload_tools = {}
    for t in data[lang]:
        tname = t["name"]
        if tname not in name_routes[lang]:
            continue
        tpath = name_routes[lang][tname]
        slug = slug_of(tpath, lang)
        if slug in payload_tools:
            continue
        det = tool_details.get(lang, {}).get(tname, {})
        pel_list = []
        if pelicans:
            for sid in pelicans.get("tools", {}).get(lang, {}).get(tname, []):
                if sid in pelicans.get("specimens", {}):
                    sp = pelicans["specimens"][sid]
                    pel_list.append({
                        "model": sp["model"], "effort": sp.get("effort") or "", "image": assets + sp["image"],
                        "alt": sp["alt"], "caption": sp.get("caption") or "", "postUrl": sp.get("postUrl") or "",
                        "galleryUrl": sp.get("galleryUrl") or "", "postDate": sp.get("postDate") or "",
                    })
        payload_tools[slug] = {
            "slug": slug, "name": tname, "fee": t["fee"] or ("未标明" if zh else "Unspecified"),
            "category": t["category"], "featured": bool(t.get("featured")),
            "desc": clean_description(t["description"]), "pros": det.get("pros") or [], "cons": det.get("cons") or [],
            "detailUrl": det.get("detailUrl") or t.get("more") or "",
            "href": relative(tpath, path),
            "links": [{"label": link_label(l["label"], lang), "url": l["url"]} for l in t["links"][:3]],
            "pelicans": pel_list,
        }

    # Presets with slugs guaranteed to exist in this language's payload.
    preset_specs = [
        ("ChatGPT", "Claude", "Gemini"),
        ("Claude", "DeepSeek", "Gemini"),
        ("Claude Code", "Cursor", "Codex"),
    ]
    presets_html = []
    for triple in preset_specs:
        slugs = []
        names = []
        for n in triple:
            if n in name_routes[lang] and slug_of(name_routes[lang][n], lang) in payload_tools:
                slugs.append(slug_of(name_routes[lang][n], lang))
                names.append(n)
        if len(slugs) >= 2:
            presets_html.append(f'<a class="preset-chip" href="?tools={escape(",".join(slugs))}">{" vs ".join(escape(n) for n in names)}</a>')
    presets = "".join(presets_html)

    noscript_links = []
    for slug_key in list(payload_tools)[:12]:
        entry = payload_tools[slug_key]
        noscript_links.append(f'<li><a href="{escape(entry["href"])}">{escape(entry["name"])}</a></li>')

    h1 = "工具对比" if zh else "Compare tools"
    intro = ("从上方预设组合开始，或在任意工具卡片上点击「+ 对比」选择最多 3 个工具。模型工具会自动并排展示 Simon Willison 的鹈鹕测试效果。"
             if zh else "Start with a preset or click “+ Compare” on any tool card to pick up to 3 tools. Models also show Simon Willison's pelican test side by side.")
    collection_schema = {"@context": "https://schema.org", "@type": "CollectionPage", "name": h1, "url": base + path, "inLanguage": LANG_CODES[lang]}
    return f'''<!doctype html>
<html lang="{LANG_CODES[lang]}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}"><meta name="robots" content="noindex,follow">
{head(title, description, path, COMPARE_PATHS, base, lang, [("工具目录" if zh else "Directory", HOMES[lang]), (h1, path)], image=f"og/{lang}.png")}
<script type="application/ld+json">{script_json(collection_schema)}</script>
{stylesheet_tag(assets)}</head><body class="category-page compare-page-body" data-compare-lang="{lang}" data-home-href="{home}" data-compare-href="{relative(COMPARE_PATHS[lang], path)}">
{site_nav(lang, path, active="compare", language_href=relative(COMPARE_PATHS[other_lang(lang)], path))}
<main class="compare-shell"><nav class="breadcrumbs" aria-label="{"当前位置" if zh else "Breadcrumb"}"><a href="{home}">{"工具目录" if zh else "Directory"}</a><span aria-hidden="true"> / </span><span aria-current="page">{h1}</span></nav>
<div class="compare-head"><div><div class="eyebrow"><span></span> SIDE BY SIDE</div><h1>{h1}</h1><p>{escape(intro)}</p></div></div>
<div class="compare-presets"><span>{"热门对比：" if zh else "Popular comparisons:"}</span>{presets}</div>
<noscript><p class="noscript-note">对比视图需要 JavaScript；也可以直接访问各个工具详情页：</p><ul>{"".join(noscript_links)}</ul></noscript>
<div id="compareApp" data-lang="{lang}"></div>
</main>
{site_footer(lang, path)}
<script id="compare-data" type="application/json">{script_json({"tools": payload_tools})}</script>
<script src="{assets}compare.js?v={asset_version()}" defer></script></body></html>'''


def other_lang(lang):
    return "en" if lang == "zh" else "zh"


def not_found_page(base):
    home_en = relative(HOMES["en"], "")
    top_slugs = ["ai-assistants", "ai-coding", "ai-agents", "open-source-llms", "image-ui-design", "ai-video"]
    category_links = []
    for slug in top_slugs:
        label = next((row[1] for row in CATEGORIES if row[0] == slug), slug)
        category_links.append(f'<a href="zh/categories/{escape(slug)}/">{escape(label)}</a>')
    cat_links_html = "".join(category_links)
    return f'''<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<base href="{escape(base)}">
<meta name="robots" content="noindex,follow"><meta name="description" content="页面未找到，可返回 Awesome AI Tools 工具目录搜索或浏览全部分类。">
<title>页面未找到 (404) | Awesome AI Tools</title>
{stylesheet_tag("./")}</head><body class="category-page">
{site_nav("zh", "", language_href=home_en)}
<main class="nf-shell"><div class="eyebrow"><span></span> 404 · PAGE NOT FOUND</div><h1>这个页面走丢了</h1>
<p>链接可能已变动，或者地址输入有误。你可以直接搜索工具，或从下面的热门入口继续浏览。</p>
<form class="nf-search" id="nfForm"><label class="search"><span aria-hidden="true">⌕</span><input id="nfQuery" type="search" placeholder="搜索工具、功能或关键词…" aria-label="搜索工具"></label>
<div class="nf-actions"><button class="primary" type="submit">在中文目录搜索</button><button class="nf-en-btn" type="submit" data-lang="en">Search in English</button></div></form>
<div class="nf-links"><p>热门分类：</p>{cat_links_html}</div>
<div class="nf-links"><p>精选内容：</p><a href="zh/weekly/">AI 周刊</a><a href="zh/best-practices/">最佳实践</a><a href="zh/freebies/">免费羊毛指南</a><a href="zh/coding-plan/">编程套餐对比</a><a href="{home_en}">English Home</a></div>
</main>
{site_footer("zh", "")}
<script>(function(){{var f=document.getElementById('nfForm');f.addEventListener('submit',function(e){{e.preventDefault();var q=document.getElementById('nfQuery').value.trim();var lang=e.submitter&&e.submitter.dataset.lang==='en'?'./en/':'./';window.location.href=lang+(q?'?q='+encodeURIComponent(q):'');}});}})();</script>
</body></html>'''


def build(output, base):
    parsed = urlsplit(base)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc or parsed.query or parsed.fragment:
        raise ValueError("--base-url must be an absolute HTTP(S) URL without query or fragment")
    base = base.rstrip('/') + '/'
    source = ROOT / "site"
    output = output.resolve()
    # Only replace this builder's dedicated output folder, never a source directory.
    if output.name != "dist" or source.resolve() in [output, *output.parents]:
        raise ValueError("Output must be a dedicated folder named dist outside site/")
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)
    for entry in source.iterdir():
        if entry.name in {"index.html", "labels.json", "tool_pages.json", "tool_details.json", "pelicans.json", "pelican_sources.json", "weekly", "best-practices", "freebies", "coding-plan"}:
            continue
        if entry.is_dir():
            shutil.copytree(entry, output / entry.name)
        else:
            shutil.copy2(entry, output / entry.name)
    data = json.loads((source / "data.json").read_text(encoding="utf-8"))
    labels = json.loads((source / "labels.json").read_text(encoding="utf-8"))
    issues = load_weekly_issues()
    practices = load_best_practices()
    if issues:
        latest = issues[0]
        labels["hotWeekly"] = [
            f"AI 周刊 · {latest['period']}",
            labels.get("hotWeekly", ["AI 周刊", "AI Weekly News on GitHub Discussions"])[1],
        ]
    if practices and "hotBestPractices" in labels:
        latest_practice = practices[0]
        labels["hotBestPractices"] = [
            f"最佳实践：{shorten(latest_practice.get('short_title', latest_practice['title']), 24)}",
            labels.get("hotBestPractices", ["最佳实践", "Best Practices on GitHub Discussions"])[1],
        ]
    labels["dataNote"] = [f"内容来自项目 README · 收录快照：{data['meta']['updatedAt'].replace('-', '.')} · 功能与费用请以工具官网为准", f"Source: project README · Snapshot: {data['meta']['updatedAt']} · Check official sites for current features and pricing"]
    routes = category_routes(data)
    slug_routes, slug_names, name_routes, whitelist_slugs = tool_routes(data)
    tool_details = load_tool_details()
    pelicans = load_pelicans(data)
    noindex_paths = set()
    template = (source / "index.html").read_text(encoding="utf-8")
    pages = {}
    page_lastmods = {}
    snapshot = data["meta"]["updatedAt"]
    for lang, path in HOMES.items():
        pages[path] = homepage(data, labels, routes, lang, base, template, name_routes[lang], issues=issues, practices=practices)
        page_lastmods[path] = snapshot
    for lang, group in routes.items():
        for name, path in group.items():
            if path in pages:
                raise ValueError(f"Duplicate page path: {path}")
            pages[path] = category_page(data, routes, lang, name, path, base, name_routes[lang])
            page_lastmods[path] = snapshot
    for slug, targets in slug_routes.items():
        for lang, path in targets.items():
            indexable = slug in whitelist_slugs
            pages[path] = tool_page(data, routes, slug, lang, slug_names[slug][lang], path, slug_routes, name_routes, base,
                                    indexable=indexable, details=tool_details.get(lang, {}).get(slug_names[slug][lang]), pelicans=pelicans)
            page_lastmods[path] = snapshot
            if not indexable:
                noindex_paths.add(path)
    if issues:
        pages[WEEKLY_INDEX] = weekly_index_page(issues, base)
        page_lastmods[WEEKLY_INDEX] = issues[0]["date"]
        for issue in issues:
            issue_path = f"{WEEKLY_INDEX}{issue['slug']}/"
            if issue_path in pages:
                raise ValueError(f"Duplicate page path: {issue_path}")
            pages[issue_path] = weekly_issue_page(issue, issues, base)
            page_lastmods[issue_path] = issue["date"]
    if practices:
        pages[BEST_PRACTICES_INDEX] = best_practices_index_page(practices, base)
        page_lastmods[BEST_PRACTICES_INDEX] = practices[0]["date"]
        for article in practices:
            article_path = f"{BEST_PRACTICES_INDEX}{article['slug']}/"
            if article_path in pages:
                raise ValueError(f"Duplicate page path: {article_path}")
            pages[article_path] = best_practice_article_page(article, practices, base)
            page_lastmods[article_path] = article["date"]
    freebies = load_freebies()
    for lang in ("zh", "en"):
        freebies_path = FREEBIES_PATHS[lang]
        if freebies_path in pages:
            raise ValueError(f"Duplicate page path: {freebies_path}")
        pages[freebies_path] = freebies_page(freebies[lang], base)
    coding_plan = load_coding_plan()
    for lang in ("zh", "en"):
        cp_path = CODING_PLAN_PATHS[lang]
        if cp_path in pages:
            raise ValueError(f"Duplicate page path: {cp_path}")
        pages[cp_path] = coding_plan_page(coding_plan[lang], base)
    cf_analytics_tag = analytics_tag(resolve_cf_token(json.loads((ROOT / "site.config.json").read_text(encoding="utf-8"))))
    (output / "404.html").write_text(inject_analytics(not_found_page(base), cf_analytics_tag), encoding="utf-8")
    for lang in ("zh", "en"):
        cmp_path = COMPARE_PATHS[lang]
        pages[cmp_path] = compare_page(data, routes, lang, name_routes, tool_details, pelicans, base)
        page_lastmods[cmp_path] = snapshot
        noindex_paths.add(cmp_path)
    for path, body in pages.items():
        destination = output / path / "index.html"
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_text(inject_analytics(body, cf_analytics_tag), encoding="utf-8")
    write_tool_redirects(output, data, base)
    ET.register_namespace("", "http://www.sitemaps.org/schemas/sitemap/0.9")
    ns = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
    sitemap = ET.Element(ns + "urlset")
    for path in pages:
        if path in noindex_paths:
            continue
        url = ET.SubElement(sitemap, ns + "url")
        ET.SubElement(url, ns + "loc").text = base + path
        ET.SubElement(url, ns + "lastmod").text = page_lastmods.get(path, snapshot)
    ET.ElementTree(sitemap).write(output / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (output / "llms.txt").write_text(llms_txt(data, routes, base, issues, practices, freebies, coding_plan), encoding="utf-8")
    (output / "llms-full.txt").write_text(llms_full_txt(data, routes, base), encoding="utf-8")
    (output / ".nojekyll").touch()
    # robots.txt is only honoured at the origin root. On a project subpath it is
    # inert for crawlers, but it still documents the AI-crawler policy and points
    # at the sitemap, so ship it either way; a custom domain makes it effective.
    (output / "robots.txt").write_text(
        "User-agent: *\n"
        "Allow: /\n"
        "\n"
        "# AI crawlers and answer engines may read and cite this directory.\n"
        "User-agent: GPTBot\n"
        "Allow: /\n"
        "User-agent: OAI-SearchBot\n"
        "Allow: /\n"
        "User-agent: ClaudeBot\n"
        "Allow: /\n"
        "User-agent: PerplexityBot\n"
        "Allow: /\n"
        "User-agent: Google-Extended\n"
        "Allow: /\n"
        "\n"
        f"Sitemap: {base}sitemap.xml\n",
        encoding="utf-8",
    )
    return {"base_url": base, "pages": len(pages), "categories": {lang: len(group) for lang, group in routes.items()}, "weekly": len(issues), "best_practices": len(practices)}


def llms_txt(data, routes, base, issues=(), practices=(), freebies=None, coding_plan=None):
    """A concise plain-text summary for AI answer engines and their crawlers."""
    lines = ["# Awesome AI Tools", ""]
    lines.append(f"> Bilingual (Chinese/English) directory of {len(data['zh'])} curated AI tools and open-source projects, maintained by the [Awesome-AITools]({REPO}) community.")
    lines.append("")
    lines.append(f"Snapshot: {data['meta']['updatedAt']} · License: CC BY 4.0 · Search UI requires JavaScript; category pages below are static and fully readable.")
    lines.append("")
    lines.append("## Categories")
    lines.append("")
    for lang, group in routes.items():
        label = "Chinese" if lang == "zh" else "English"
        lines.append(f"### {label}")
        lines.append("")
        for name, path in group.items():
            count = sum(tool["category"] == name for tool in data[lang])
            lines.append(f"- [{name}]({base + path}) ({count} tools)")
            lines.append("")
    lines.append("## Feeds")
    lines.append("")
    lines.append(f"- Newly added tools: [Atom]({base}feed.xml) · [JSON Feed]({base}feed.json)")
    lines.append("")
    if issues:
        lines.append("## AI Weekly")
        lines.append("")
        lines.append(f"- Archive: [AI 周刊]({base}{WEEKLY_INDEX})")
        for issue in issues[:10]:
            lines.append(f"- [{issue['period']} · {issue['title']}]({base}{WEEKLY_INDEX}{issue['slug']}/)")
        lines.append("")
    if practices:
        lines.append("## Best Practices")
        lines.append("")
        lines.append(f"- Archive: [最佳实践]({base}{BEST_PRACTICES_INDEX})")
        for article in practices[:20]:
            lines.append(f"- [{article['date']} · {article['title']}]({base}{BEST_PRACTICES_INDEX}{article['slug']}/)")
        lines.append("")
    if freebies:
        lines.append("## Free allowances")
        lines.append("")
        lines.append(f"- [大模型免费额度与薅羊毛指南]({base}{FREEBIES_PATHS['zh']})")
        lines.append(f"- [Free AI Allowances & Deals]({base}{FREEBIES_PATHS['en']})")
        lines.append("")
    if coding_plan:
        lines.append("## Coding Plan pricing & comparison")
        lines.append("")
        lines.append(f"- [全球主流 Coding Plan 价格与用量对比]({base}{CODING_PLAN_PATHS['zh']})")
        lines.append(f"- [Coding Plan Pricing & Quota Comparison]({base}{CODING_PLAN_PATHS['en']})")
        lines.append("")
    lines.append("## Full catalog")
    lines.append("")
    lines.append(f"- Every entry with its description and link: [llms-full.txt]({base}llms-full.txt)")
    lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def llms_full_txt(data, routes, base):
    """The whole directory as plain markdown, grouped by category.

    Answer engines quote paragraphs, not cards; a single flat file with one
    line per tool is the cheapest way to be retrievable without JS.
    """
    lines = [
        "# Awesome AI Tools — full catalog",
        "",
        f"> {len(data['zh'])} Chinese entries, {len(data['en'])} English entries. Directory of AI tools maintained by the "
        f"[Awesome-AITools]({REPO}) community. Snapshot: {data['meta']['updatedAt']}. License: CC BY 4.0.",
        "",
        f"- Repository: {REPO}",
        f"- Site: {base}",
        f"- Pricing note: the fee column is a broad tier from the community snapshot; confirm on the official site.",
        "",
    ]
    for lang, group in routes.items():
        lines.append(f"## {'中文目录' if lang == 'zh' else 'English catalog'} ({len(data[lang])} entries)")
        lines.append("")
        for name, path in group.items():
            tools = [tool for tool in data[lang] if tool["category"] == name]
            lines.append(f"### {name} — {len(tools)} tools ({base + path})")
            lines.append("")
            for tool in tools:
                desc = shorten(clean_description(tool["description"]), 240)
                lines.append(f"- **{tool['name']}** · {tool['fee'] or '未标明'} · {desc} · {tool['links'][0]['url']}")
            lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default=json.loads((ROOT / "site.config.json").read_text())["url"])
    args = parser.parse_args()
    print(json.dumps(build(ROOT / "dist", args.base_url), ensure_ascii=False))


if __name__ == "__main__":
    main()
