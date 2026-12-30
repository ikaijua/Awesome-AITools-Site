#!/usr/bin/env python3
"""Sync per-tool pros/cons snapshots from Awesome-AITools GitHub Discussions.

Builds are offline: this script writes site/tool_details.json from public REST
API responses (optional GITHUB_TOKEN / GH_TOKEN raises hourly limits). Python
standard library only.
"""

import argparse
from datetime import date
import http.client
import json
import os
from pathlib import Path
import re
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
OUT_PATH = ROOT / "site" / "tool_details.json"
API = "https://api.github.com/repos/ikaijua/Awesome-AITools/discussions"

PROS_H = re.compile(r"(独特优势|核心优势|优点|优势|亮点|为什么选|它能干什么|核心能力|产品特点|主要特点|Pros\b|Strengths|Advantages|Key advantages|What it does|Core features)", re.I)
CONS_H = re.compile(r"(缺点|不足|短板|局限|实际限制|权限、数据|客观提醒|能力与边界|已知限制|Limitations|Cons\b|Drawbacks|Boundaries)", re.I)
FAQ_H = re.compile(r"(FAQ|常见问题)", re.I)
CONS_A = re.compile(r"(不支持|无法|不能|未提供|没有|额度低|限额|限制|风控|风险|收费|付费|排队|门槛|仅限|只支持|需.{0,6}(网络|订阅|付费|代理|实名)|默认.{0,8}改进|价格.{0,4}(高|贵)|not support|unsupported|not available|requires? .*(subscription|payment|network)|limitation|not free)", re.I)
META_B = re.compile(r"^(谁测的|测试条件|利益关系|评测方|来源链接|注[:：]|点击目录|展开|联合创始人|创始人|CEO\b|CEO[:：]|Who tested|Test setup|Founded by|Founder\b)")


def clean_markdown(text):
    text = text.strip()
    # Drop trailing link citations such as "官方说明" / "模型卡" / "实测原帖".
    text = re.sub(r"(?:\s*\[[^\]]*\]\([^)]*\))+\s*$", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
    text = text.replace("**", "").replace("`", "").replace("<br>", " ")
    return re.sub(r"\s+", " ", text).strip(" ：:，,;；")


def _clip_bullet(text, limit=112):
    text = text.strip()
    if len(text) > 90:
        m = re.search(r"[；。]", text[24:])
        if m:
            end = 24 + m.start() + 1
            text = text[:end]
    if len(text) > limit:
        text = text[: limit - 3].rstrip("，、, ") + "…"
    return text


def _parse_blocks(md):
    lines = md.replace("\r\n", "\n").split("\n")
    blocks, cur_title, cur = [], "intro", []
    for raw in lines:
        s = raw.strip()
        hm = re.match(r"^(#{1,5})\s+(.*)", s)
        bm = None if hm else re.match(r"^\*\*([^*]{2,36})\*\*$", s)
        if hm or bm:
            blocks.append((cur_title, cur))
            cur_title = clean_markdown(hm.group(2) if hm else bm.group(1))
            cur = []
            continue
        if "discussioncomment-" in s or not s or "点击目录" in s or s.startswith("|"):
            continue
        li = re.match(r"^(?:[-*]|\d+[.、])\s+(.+)", s)
        if li:
            cur.append(("li", clean_markdown(li.group(1))))
        else:
            is_a = s.startswith(("A：", "A:", "答："))
            txt = clean_markdown(re.sub(r"^[A答][：:]\s*", "", s) if is_a else s)
            cur.append(("a" if is_a else "p", txt))
    blocks.append((cur_title, cur))
    return blocks


def extract_pros_cons(main_body, comment_bodies=(), lang="zh"):
    full_md = (main_body or "") + "\n\n" + "\n\n".join(b or "" for b in comment_bodies)
    if not full_md.strip():
        return [], []
    blocks = _parse_blocks(full_md)
    pros, cons, seen_p, seen_c = [], [], set(), set()

    def add_pro(raw):
        t = raw.strip()
        if len(t) < 6 or META_B.match(t) or t.startswith(("Q：", "A：", "Q:", "A:")):
            return
        t = _clip_bullet(t)
        key = t[:16]
        if key not in seen_p and len(pros) < 5:
            seen_p.add(key)
            pros.append(t)

    def add_con(raw):
        t = raw.strip()
        if len(t) < 6 or META_B.match(t):
            return
        t = _clip_bullet(t)
        key = t[:16]
        if key not in seen_c and len(cons) < 5:
            seen_c.add(key)
            cons.append(t)

    for title, items in blocks:
        if PROS_H.search(title) and not re.search(r"官方数字", title):
            for kind, txt in items:
                if kind == "li" and len(txt) >= 5:
                    add_pro(txt)
    for title, items in blocks:
        if CONS_H.search(title) and "参考" not in title and "目录" not in title:
            for kind, txt in items:
                if kind == "li" and len(txt) > 8 and "http" not in txt:
                    add_con(txt)

    faq_mode, last_q = False, False
    for raw in full_md.replace("\r\n", "\n").split("\n"):
        s = raw.strip()
        hm = re.match(r"^(#{1,5})\s+(.*)", s)
        bm = None if hm else re.match(r"^\*\*([^*]{2,40})\*\*$", s)
        if hm:
            faq_mode = bool(FAQ_H.search(s))
            last_q = False
            continue
        if bm:
            txt = clean_markdown(bm.group(1))
            last_q = bool(faq_mode and re.match(r"^(Q[：:]|Question)", txt, re.I))
            continue
        if faq_mode and last_q and re.match(r"^(A[：:]|答[：:])", s):
            ans = clean_markdown(re.sub(r"^[A答][：:]\s*", "", s))
            if CONS_A.search(ans) and 10 < len(ans) < 170:
                add_con(ans)
            last_q = False

    return pros, cons


def discussion_number_from_url(url):
    m = re.search(r"github\.com/ikaijua/Awesome-AITools/discussions/(\d+)", url or "")
    return int(m.group(1)) if m else None


def build_tool_details(data, discussions_by_num, comments_by_num=None, synced_at=None):
    comments_by_num = comments_by_num or {}
    out = {
        "meta": {
            "source": "Awesome-AITools GitHub Discussions (更多介绍 / More Info)",
            "syncedAt": synced_at or date.today().isoformat(),
            "licenseNote": "Pros/cons bullets are excerpts from each tool's linked Awesome-AITools Discussion detail page.",
        },
        "zh": {},
        "en": {},
    }
    for lang in ("zh", "en"):
        for tool in data[lang]:
            num = discussion_number_from_url(tool.get("more") or "")
            if not num or num not in discussions_by_num:
                continue
            cmts = comments_by_num.get(num, [])
            pros, cons = extract_pros_cons(discussions_by_num[num].get("body") or "", [c.get("body") or "" for c in cmts], lang)
            entry = {"detailUrl": tool["more"], "pros": pros, "cons": cons}
            if cmts:
                entry["commentCount"] = len(cmts)
            out[lang][tool["name"]] = entry
    return out


def _http_get_json(url, token=None):
    headers = {"User-Agent": "Awesome-AITools-Site-Sync/1.0", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    last_err = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=35) as r:
                body = r.read()
                return json.loads(body), int(r.headers.get("x-ratelimit-remaining", "999")), int(r.headers.get("x-ratelimit-reset", "0"))
        except (urllib.error.URLError, TimeoutError, http.client.HTTPException, json.JSONDecodeError) as e:
            last_err = e
            time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"Failed to fetch {url}: {last_err}")


def fetch_discussions_list(token=None, per_page=100):
    """Fetch all discussion pages until Link rel=last is satisfied."""
    results = []
    page = 1
    remaining = 999
    while True:
        items, remaining, reset = _http_get_json(f"{API}?per_page={per_page}&page={page}", token)
        results.extend(items)
        print(f"fetched discussions page {page}: {len(items)} items (quota remaining {remaining})")
        if len(items) < per_page:
            break
        page += 1
        if page > 30:
            break
        time.sleep(0.25)
    return results, remaining, reset


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--token", default=os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or "")
    parser.add_argument("--cache-dir", default=str(ROOT / ".sync-cache" / "tool_details"), help="Raw API cache directory")
    parser.add_argument("--max-comment-requests", type=int, default=45, help="Cap comment requests per run when unauthenticated")
    args = parser.parse_args()

    cache = Path(args.cache_dir)
    cache.mkdir(parents=True, exist_ok=True)
    data = json.loads((ROOT / "site" / "data.json").read_text(encoding="utf-8"))

    # Load or fetch main bodies via paginated list endpoint (all discussion bodies in a few calls).
    discussions_by_num = {}
    list_pages = sorted(cache.glob("list-*.json"))
    if list_pages:
        for f in list_pages:
            for it in json.loads(f.read_text(encoding="utf-8")):
                discussions_by_num[it["number"]] = it
    if not discussions_by_num:
        items, remaining, reset = fetch_discussions_list(token=args.token or None)
        for i, it in enumerate(items):
            discussions_by_num[it["number"]] = it
        (cache / "list-0.json").write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
        print(f"cached {len(items)} discussions; quota remaining {remaining}, reset at {reset}")

    # Comments cache: reuse cached files, fetch more within quota budget for priority discussions.
    comments_by_num = {}
    for f in cache.glob("comments-*.json"):
        comments_by_num[int(f.stem.split("-")[1])] = json.loads(f.read_text(encoding="utf-8"))

    spec = json.loads((ROOT / "site" / "tool_pages.json").read_text(encoding="utf-8"))
    wl_zh = {v["zh"] for v in spec.values()}
    wanted = {}
    for lang in ("zh", "en"):
        for t in data[lang]:
            n = discussion_number_from_url(t.get("more") or "")
            if n:
                wanted[n] = max(wanted.get(n, 0), 100 if t["category"] in ("AI 助手与专有模型", "开源大语言模型") else (40 if t["name"] in wl_zh or t["name"] in {e["en"] for e in spec.values() if "en" in e} else 20))
    missing = sorted((n for n in wanted if n not in comments_by_num and discussions_by_num.get(n, {}).get("comments", 0) > 0), key=lambda n: -wanted[n])

    budget = args.max_comment_requests if not args.token else 10000
    fetched = 0
    for n in missing:
        if fetched >= budget:
            break
        try:
            cmts, remaining, reset = _http_get_json(f"{API}/{n}/comments?per_page=100", args.token or None)
        except Exception as e:
            print(f"Skipping remaining comment requests after error on #{n}: {e}")
            break
        (cache / f"comments-{n}.json").write_text(json.dumps(cmts, ensure_ascii=False), encoding="utf-8")
        comments_by_num[n] = cmts
        fetched += 1
        print(f"fetched comments #{n}: {len(cmts)} (remaining {remaining})")
        if not args.token and remaining <= 2:
            print("Unauthenticated quota near limit; keeping cached comments for the rest.")
            break
        time.sleep(0.2)

    out = build_tool_details(data, discussions_by_num, comments_by_num)
    tmp = OUT_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tmp, OUT_PATH)
    for lang in ("zh", "en"):
        entries = out[lang].values()
        np = sum(1 for e in entries if e["pros"])
        nc = sum(1 for e in entries if e["cons"])
        print(f"{lang}: {len(out[lang])} detail links, {np} with pros, {nc} with cons -> {OUT_PATH}")


if __name__ == "__main__":
    main()
