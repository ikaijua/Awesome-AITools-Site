"""Sync bilingual freebies pages JSON from GitHub Discussions #1616 and #1617."""

import argparse
import json
import os
from pathlib import Path
import re
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = ROOT / "site" / "freebies"
DISCUSSIONS = {"zh": 1616, "en": 1617}
DEFAULT_TITLES = {
    "zh": "大模型薅羊毛指南：免费 Token 额度与限时福利",
    "en": "Free AI Allowances & Deals: Daily Tokens, Credits & Trials",
}
DEFAULT_DESCRIPTIONS = {
    "zh": "AI 大模型免费额度与限时福利汇总：每天、每月可领的积分 Token、新人礼包、限免模型与领取门槛，持续从社区原帖同步，领取前请以厂商当前条款为准。",
    "en": "Curated free LLM allowances and limited-time deals for global users: daily, monthly and new-user credits, free models and claim limits. Always check vendor terms before claiming.",
}
VALUATION_PATTERNS = ("怎么折算成钱", "how to value these allowances")


def split_table_row(line):
    parts = re.split(r"(?<!\\)\|", line.strip())
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1] == "":
        parts = parts[:-1]
    return [part.strip().replace(r"\|", "|") for part in parts]


def _is_separator_row(line):
    cells = split_table_row(line)
    return bool(cells) and all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells)


def _standalone_bold(text):
    match = re.fullmatch(r"\*\*([^*]+)\*\*", text.strip())
    return match.group(1).strip() if match else None


def parse_markdown_blocks(text):
    lines = text.replace("\r\n", "\n").splitlines()
    blocks = []
    i = 0

    def flush_paragraph(buf):
        if buf:
            joined = " ".join(s.strip() for s in buf).strip()
            bold = _standalone_bold(joined)
            if bold:
                blocks.append({"type": "subhead", "text": bold})
            elif joined:
                blocks.append({"type": "p", "text": joined})
            buf.clear()

    buf = []
    while i < len(lines):
        line = lines[i]
        stripped = line.strip()
        if not stripped:
            flush_paragraph(buf)
            i += 1
            continue
        if stripped.startswith("###"):
            flush_paragraph(buf)
            title = stripped.lstrip("#").strip()
            if title:
                blocks.append({"type": "subhead", "text": title})
            i += 1
            continue
        if stripped.startswith(">"):
            flush_paragraph(buf)
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                quote_lines.append(lines[i].strip().lstrip(">").strip())
                i += 1
            joined = " ".join(s for s in quote_lines if s)
            if joined:
                blocks.append({"type": "quote", "text": joined})
            continue
        if stripped.startswith("|") and i + 1 < len(lines) and _is_separator_row(lines[i + 1]):
            flush_paragraph(buf)
            headers = split_table_row(stripped)
            i += 2
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = split_table_row(lines[i])
                if any(cells):
                    rows.append(cells)
                i += 1
            blocks.append({"type": "table", "headers": headers, "rows": rows, "master": False})
            continue
        if re.match(r"^-\s+", stripped):
            flush_paragraph(buf)
            items = []
            while i < len(lines):
                cur = lines[i].strip()
                if re.match(r"^-\s+", cur):
                    items.append(re.sub(r"^-\s+", "", cur))
                    i += 1
                elif lines[i].startswith(" ") and cur and items:
                    items[-1] += " " + cur
                    i += 1
                else:
                    break
            blocks.append({"type": "ul", "items": items})
            continue
        if re.match(r"^\d+\.\s+", stripped):
            flush_paragraph(buf)
            items = []
            while i < len(lines):
                cur = lines[i].strip()
                if re.match(r"^\d+\.\s+", cur):
                    items.append(re.sub(r"^\d+\.\s+", "", cur))
                    i += 1
                elif lines[i].startswith(" ") and cur and items:
                    items[-1] += " " + cur
                    i += 1
                else:
                    break
            blocks.append({"type": "ol", "items": items})
            continue
        buf.append(stripped)
        i += 1
    flush_paragraph(buf)
    return blocks


def parse_discussion(number, body, comments, lang):
    intro_lines = []
    for line in body.replace("\r\n", "\n").splitlines():
        if line.strip().startswith("## "):
            break
        if line.strip().startswith("# "):
            continue
        intro_lines.append(line)
    self_web_url = f"ikaijua.github.io/Awesome-AITools-Site/{lang}/freebies/"
    intro = [
        b for b in parse_markdown_blocks("\n".join(intro_lines))
        if b["type"] in {"p", "quote"} and self_web_url not in b.get("text", "")
    ]

    sections = []
    ordered = sorted(comments, key=lambda c: c.get("databaseId") or 0)
    for comment in ordered:
        body_md = comment["body"].replace("\r\n", "\n")
        lines = body_md.splitlines()
        heading_idx = next((idx for idx, l in enumerate(lines) if l.startswith("## ")), None)
        if heading_idx is None:
            continue
        title = lines[heading_idx][3:].strip()
        if any(pattern in title.lower() for pattern in VALUATION_PATTERNS):
            continue
        rest = "\n".join(lines[:heading_idx] + lines[heading_idx + 1:])
        blocks = parse_markdown_blocks(rest)
        is_table_section = title.startswith("三、") if lang == "zh" else title.startswith("3.")
        if is_table_section:
            for block in blocks:
                if block["type"] == "table":
                    block["master"] = True
                    break
        sections.append({"id": f"sec-{len(sections) + 1}", "title": title, "blocks": blocks})

    doc = {
        "number": number,
        "lang": lang,
        "source_url": f"https://github.com/ikaijua/Awesome-AITools/discussions/{number}",
        "title": DEFAULT_TITLES[lang],
        "description": DEFAULT_DESCRIPTIONS[lang],
        "intro": intro,
        "sections": sections,
    }
    _validate_doc(doc)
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


def _validate_doc(doc):
    for text in _iter_strings(doc):
        if "aihot" in text.lower():
            raise ValueError("Freebies content must not mention AIHOT / aihot.news")
    if not doc.get("sections"):
        raise ValueError(f"Discussion #{doc.get('number')} produced no sections")
    for section in doc["sections"]:
        for block in section["blocks"]:
            if block["type"] == "table":
                width = len(block["headers"])
                for row in block["rows"]:
                    if len(row) != width:
                        raise ValueError(f"Table row width {len(row)} != headers {width} in {section['title']}")


def fetch_discussion(number, token):
    query = """query($num: Int!) {
      repository(owner: "ikaijua", name: "Awesome-AITools") {
        discussion(number: $num) {
          number
          body
          comments(first: 50) { nodes { databaseId body } }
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
    return data["data"]["repository"]["discussion"]


def sync(token, outdir=OUT_DIR, check=False):
    outdir = Path(outdir)
    changed = []
    for lang, number in DISCUSSIONS.items():
        remote = fetch_discussion(number, token)
        doc = parse_discussion(number, remote["body"], remote["comments"]["nodes"], lang)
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
        print(f"Updated {len(changed)} freebies JSON file(s).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
