"""Sync bilingual Coding Plan pages JSON from GitHub Discussions #981 and #2419."""

import argparse
import json
import os
from pathlib import Path
import sys
import urllib.request

from sync_freebies import parse_markdown_blocks

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "site" / "coding-plan"
DISCUSSIONS = {"zh": 981, "en": 2419}
DEFAULT_TITLES = {
    "zh": "全球主流 Coding Plan 价格与用量对比",
    "en": "Coding Plan Pricing & Quota Comparison: Claude, ChatGPT & Antigravity",
}
DEFAULT_DESCRIPTIONS = {
    "zh": "Coding Plan、Token Plan 与 AI 编程订阅价格与额度对比：Claude、ChatGPT、Antigravity、OpenCode Go 及国内厂商套餐档位、5h/周窗口、实测倍率与避坑指南，附关键词搜索与筛选。",
    "en": "Compare AI coding subscriptions and Coding Plans for global users: Claude, ChatGPT Codex, Antigravity, OpenCode Go, Ollama and GitHub Copilot — monthly pricing, quotas, 5-hour windows, multipliers and pitfalls, with search and filters.",
}


def parse_coding_plan_discussion(number, body, comments, lang, source_updated_at=None):
    lines = body.replace("\r\n", "\n").splitlines()

    q_start = next((i for i, l in enumerate(lines) if l.startswith("## ⚡")), None)
    if q_start is None:
        raise ValueError(f"Discussion #{number} is missing a TL;DR (## ⚡) section")
    toc_idx = next((i for i in range(q_start + 1, len(lines)) if lines[i].startswith("## 📑")), len(lines))
    intro_quotes = [
        l for l in lines[:toc_idx]
        if l.strip().startswith(">")
        and not l.startswith("> **一句话副标题**")
        and not l.startswith("> **In one line**")
        and not l.startswith("> 🚨")
        and "网页版更好逛" not in l
        and "Prefer a cleaner web view" not in l
        and "英文海外版" not in l
        and "English version" not in l
    ]
    intro_set = set(intro_quotes)
    q_lines = [
        l for l in lines[q_start + 1:toc_idx]
        if l.strip() != "---"
        and l.strip() not in intro_set
        and "网页版更好逛" not in l
        and "Prefer a cleaner web view" not in l
    ]
    quick_picks = [
        b for b in parse_markdown_blocks("\n".join(q_lines))
        if b["type"] in {"p", "quote", "ul", "ol", "subhead"}
    ]
    intro = [
        b for b in parse_markdown_blocks("\n".join(intro_quotes))
        if b["type"] == "quote"
    ]

    sections = []
    ordered = sorted(comments, key=lambda c: c.get("databaseId") or 0)
    for comment in ordered:
        body_md = comment["body"].replace("\r\n", "\n")
        clines = body_md.splitlines()
        heading_idx = next((idx for idx, l in enumerate(clines) if l.startswith("## ")), None)
        if heading_idx is None:
            continue
        title = clines[heading_idx][3:].strip()
        if "目录" in title or "Table of Contents" in title:
            continue
        rest = "\n".join(clines[:heading_idx] + clines[heading_idx + 1:])
        blocks = parse_markdown_blocks(rest)
        for b in blocks:
            if b["type"] != "table":
                continue
            if not b.get("headers") or b["headers"] == ["---"]:
                continue
            if title.startswith("三、") or title.startswith("3. Subscription"):
                if any(h in ("价格/月", "Price/mo") for h in b["headers"]):
                    b["master"] = True
                    b["filters"] = True
                    b["table_kind"] = "model"
                    break
            elif title.startswith("3.1"):
                b["filters"] = True
                b["table_kind"] = "ide"
                break
            elif title.startswith("3.2") and lang == "zh":
                b["filters"] = True
                b["table_kind"] = "china"
                break
        sections.append({"id": f"sec-{len(sections) + 1}", "title": title, "blocks": blocks})

    doc = {
        "number": number,
        "lang": lang,
        "source_url": f"https://github.com/ikaijua/Awesome-AITools/discussions/{number}",
        "source_updated_at": (source_updated_at or "")[:10],
        "title": DEFAULT_TITLES[lang],
        "description": DEFAULT_DESCRIPTIONS[lang],
        "intro": intro,
        "quick_picks": quick_picks,
        "sections": sections,
    }
    validate_coding_plan_doc(doc)
    return doc


def _iter_strings(value):
    if isinstance(value, str):
        yield value
    elif isinstance(value, dict):
        for v in value.values():
            yield from _iter_strings(v)
    elif isinstance(value, list):
        for v in value:
            yield from _iter_strings(v)


def validate_coding_plan_doc(doc):
    for text in _iter_strings(doc):
        if "aihot" in text.lower():
            raise ValueError("Coding Plan content must not mention AIHOT / aihot.news")
    if not doc.get("sections") or not doc.get("quick_picks"):
        raise ValueError(f"Discussion #{doc.get('number')} produced empty sections or quick_picks")
    filter_tables = 0
    for section in doc["sections"]:
        for block in section["blocks"]:
            if block["type"] == "table":
                width = len(block["headers"])
                if width == 0:
                    raise ValueError(f"Empty table headers in {section['title']}")
                for row in block["rows"]:
                    if len(row) != width:
                        raise ValueError(f"Table row width {len(row)} != headers {width} in {section['title']}")
                if block.get("filters"):
                    filter_tables += 1
    if filter_tables < 2:
        raise ValueError(f"Expected at least 2 filterable plan tables, got {filter_tables}")


def fetch_discussion(number, token):
    query = """query($num: Int!) {
      repository(owner: "ikaijua", name: "Awesome-AITools") {
        discussion(number: $num) {
          number
          body
          updatedAt
          comments(first: 50) { nodes { databaseId body updatedAt } }
        }
      }
    }"""
    payload = json.dumps({"query": query, "variables": {"num": number}}).encode("utf-8")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=payload,
        headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise RuntimeError(f"GitHub GraphQL errors: {data['errors']}")
    disc = data["data"]["repository"]["discussion"]
    stamps = [disc.get("updatedAt") or ""] + [c.get("updatedAt") or "" for c in disc["comments"]["nodes"]]
    disc["source_updated_at"] = max(stamps)[:10] if stamps else ""
    return disc


def sync(token, outdir=OUT_DIR, check=False):
    outdir = Path(outdir)
    changed = []
    for lang, number in DISCUSSIONS.items():
        remote = fetch_discussion(number, token)
        doc = parse_coding_plan_discussion(
            number, remote["body"], remote["comments"]["nodes"], lang,
            source_updated_at=remote.get("source_updated_at"),
        )
        content = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
        path = outdir / f"{lang}.json"
        existing = path.read_text(encoding="utf-8") if path.exists() else None
        if existing != content:
            changed.append(path)
            if not check:
                outdir.mkdir(parents=True, exist_ok=True)
                path.write_text(content, encoding="utf-8")
    return changed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token", help="GitHub PAT (defaults to GITHUB_TOKEN or GH_TOKEN env)")
    parser.add_argument("--outdir", default=str(OUT_DIR), help="Output directory for zh.json / en.json")
    parser.add_argument("--check", action="store_true", help="Verify files are up to date without writing")
    args = parser.parse_args()
    token = args.token or os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        print("A GitHub token is required (--token or GITHUB_TOKEN / GH_TOKEN env).", file=sys.stderr)
        return 2
    changed = sync(token, outdir=args.outdir, check=args.check)
    if args.check and changed:
        print("Out of date: " + ", ".join(str(p) for p in changed), file=sys.stderr)
        return 1
    if not args.check:
        print(f"Updated {len(changed)} coding-plan JSON file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
