#!/usr/bin/env python3
"""Sync Simon Willison's pelican-riding-a-bicycle test artifacts from his blog.

Parses galleries linked from simonwillison.net posts (data:image/svg+xml cells
labelled by model and effort) and direct images on static.simonwillison.net, then
sanitizes SVGs and stores local copies under site/assets/pelicans/. The static
site build itself stays offline and never hotlinks Simon's images at view time.

Python standard library only.
"""

import argparse
import base64
import json
from pathlib import Path
import re
from html import unescape
import time
from urllib.parse import urlsplit
import urllib.request
import xml.etree.ElementTree as ET

import build_site

ROOT = Path(__file__).resolve().parents[1]
MANIFEST_PATH = ROOT / "site" / "pelican_sources.json"
DATA_PATH = ROOT / "site" / "pelicans.json"
ASSET_DIR = ROOT / "site" / "assets" / "pelicans"
ALLOWED_HOSTS = {"simonwillison.net", "www.simonwillison.net", "static.simonwillison.net"}
TAG_URL = "https://simonwillison.net/tags/pelican-riding-a-bicycle/"
PROMPT = "Generate an SVG of a pelican riding a bicycle"

SVG_NS = "http://www.w3.org/2000/svg"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", "http://www.w3.org/1999/xlink")

FORBIDDEN_TAGS = {"script", "foreignobject", "iframe", "object", "embed", "handler", "listener", "audio", "video"}
SKIP_HEADER_LABELS = {"effort", "thinking", "thinking level", "reasoning", "level", "model"}


def _clean_text(value):
    text = re.sub(r"<[^>]+>", " ", value or "")
    text = unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _th_label(th_html):
    m = re.search(r'class="model-name"[^>]*>(.*?)</div>', th_html, re.S)
    if m:
        return _clean_text(m.group(1))
    a = re.search(r"<a\b[^>]*>(.*?)</a>", th_html, re.S)
    if a:
        return _clean_text(a.group(1))
    return _clean_text(th_html)


def parse_gallery_cells(html, gallery_url, post_url=""):
    """Extract labelled data-URI SVG cells from Simon's comparison table pages."""
    out = []
    for table in re.findall(r"<table\b.*?</table>", html or "", re.S):
        ths = re.findall(r'<th\b[^>]*scope="col"[^>]*>(.*?)</th>', table, re.S)
        labels = []
        for th in ths:
            lbl = _th_label(th)
            if lbl and lbl.lower() not in SKIP_HEADER_LABELS:
                labels.append(lbl)
        if sum(1 for x in labels if x) < 1:
            continue
        rows = re.findall(r'<tr[^>]*>\s*<th\b[^>]*scope="row"[^>]*>(.*?)</th>(.*?)</tr>', table, re.S)
        for eff_html, cells_html in rows:
            effort = _clean_text(eff_html)
            cells = re.findall(r"<td[^>]*>(.*?)</td>", cells_html, re.S)
            for idx, cell in enumerate(cells):
                if idx >= len(labels) or not labels[idx]:
                    continue
                im = re.search(r'src="data:image/svg\+xml;base64,([^"]+)"', cell)
                if not im:
                    continue
                cap = re.search(r"<figcaption[^>]*>(.*?)</figcaption>", cell, re.S)
                caption = _clean_text(cap.group(1)) if cap else ""
                out.append({
                    "model": labels[idx],
                    "effort": effort,
                    "svg_b64": im.group(1),
                    "caption": caption,
                    "gallery_url": gallery_url,
                    "post_url": post_url,
                })
    return out


def _local_name(tag):
    return tag.rsplit("}", 1)[-1].lower() if "}" in tag else tag.lower()


def _clean_attrs(el):
    for attr in list(el.attrib):
        local = _local_name(attr)
        val = el.attrib[attr]
        low = val.lower()
        if local.startswith("on"):
            del el.attrib[attr]
            continue
        if local == "href" and not val.strip().startswith("#"):
            del el.attrib[attr]
            continue
        if "javascript:" in low or "vbscript:" in low or "data:text/html" in low:
            del el.attrib[attr]
            continue
        if local == "style" and re.search(r"url\(\s*['\"]?(?!#|data:image/)", val, re.I):
            del el.attrib[attr]
            continue


def _sanitize_node(el):
    _clean_attrs(el)
    for child in list(el):
        tag = _local_name(child.tag) if isinstance(child.tag, str) else ""
        if tag in FORBIDDEN_TAGS:
            el.remove(child)
            continue
        # Only allow SVG-namespace or unnamespaced SVG elements.
        if isinstance(child.tag, str) and "}" in child.tag and not child.tag.startswith("{" + SVG_NS + "}"):
            el.remove(child)
            continue
        _sanitize_node(child)


def sanitize_svg(svg_text):
    """Whitelist-sanitize an SVG string; raises ValueError on unsafe/unparseable input."""
    low_head = svg_text[:2000].lower()
    if "<!doctype" in low_head or "<!entity" in low_head:
        raise ValueError("DOCTYPE/ENTITY declarations are not allowed in SVG")
    try:
        root = ET.fromstring(svg_text)
    except ET.ParseError as e:
        raise ValueError(f"Invalid SVG XML: {e}") from e
    if _local_name(root.tag) != "svg":
        raise ValueError("Root element is not <svg>")
    _sanitize_node(root)
    if "}" not in root.tag and "xmlns" not in root.attrib:
        root.set("xmlns", SVG_NS)
    body = ET.tostring(root, encoding="unicode")
    return '<?xml version="1.0" encoding="UTF-8"?>\n' + body


def _check_simon_url(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.netloc.lower() not in ALLOWED_HOSTS:
        raise ValueError(f"URL is not on Simon Willison's domains: {url}")


def fetch_url(url, binary=False):
    _check_simon_url(url)
    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Awesome-AITools-Site-Sync/1.0"})
            with urllib.request.urlopen(req, timeout=35) as r:
                return r.read() if binary else r.read().decode("utf-8", "replace")
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1.5 * (attempt + 1))


def find_gallery_cell(cells, model, effort=None):
    for c in cells:
        if c["model"].lower() == model.lower() and (effort is None or c["effort"].lower() == effort.lower()):
            return c
    raise ValueError(f"Gallery cell not found for model={model!r} effort={effort!r}")


def sync(sources=None):
    manifest = sources or json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    data = json.loads((ROOT / "site" / "data.json").read_text(encoding="utf-8"))
    aliases = build_site.combined_names(data)
    valid_names = {lang: {t["name"] for t in data[lang]} for lang in ("zh", "en")}

    ASSET_DIR.mkdir(parents=True, exist_ok=True)
    # Remove previously synced specimen files so stale downloads do not accumulate.
    for old in ASSET_DIR.glob("*"):
        if old.is_file():
            old.unlink()

    specimens = {}
    tool_map = {"zh": {}, "en": {}}
    gallery_cache = {}

    for entry in manifest["specimens"]:
        sid = entry["id"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", sid):
            raise ValueError(f"Invalid specimen id: {sid!r}")
        if sid in specimens:
            raise ValueError(f"Duplicate specimen id: {sid}")

        if entry["kind"] == "gallery_cell":
            gurl = entry["galleryUrl"]
            _check_simon_url(gurl)
            if gurl not in gallery_cache:
                gallery_cache[gurl] = fetch_url(gurl)
            cells = parse_gallery_cells(gallery_cache[gurl], gurl, entry.get("postUrl", ""))
            cell = find_gallery_cell(cells, entry["model"], entry.get("effort"))
            raw_svg = base64.b64decode(cell["svg_b64"]).decode("utf-8")
            clean_svg = sanitize_svg(raw_svg)
            filename = f"{sid}.svg"
            (ASSET_DIR / filename).write_text(clean_svg, encoding="utf-8")
            caption = cell["caption"] or entry.get("caption", "")
            alt = f"{entry['model']} {cell['effort']} pelican riding a bicycle (Simon Willison SVG test)".strip()
            eff_label = cell["effort"]
        elif entry["kind"] == "image":
            url = entry["url"]
            raw = fetch_url(url, binary=True)
            if url.lower().endswith(".svg"):
                clean_svg = sanitize_svg(raw.decode("utf-8"))
                filename = f"{sid}.svg"
                (ASSET_DIR / filename).write_text(clean_svg, encoding="utf-8")
            elif url.lower().endswith((".webp", ".png", ".jpg", ".jpeg")):
                ext = url.rsplit(".", 1)[-1].lower().replace("jpeg", "jpg")
                filename = f"{sid}.{ext}"
                (ASSET_DIR / filename).write_bytes(raw)
            else:
                raise ValueError(f"Unsupported image extension for {url}")
            caption = entry.get("caption", "")
            alt = entry.get("alt") or f"{entry['model']} pelican riding a bicycle (Simon Willison SVG test)"
            eff_label = entry.get("effort", "")
        else:
            raise ValueError(f"Unknown specimen kind: {entry['kind']}")

        post_url = entry.get("postUrl", "")
        if post_url:
            _check_simon_url(post_url)
        gallery_url = entry.get("galleryUrl", "") if entry["kind"] == "gallery_cell" else ""
        specimens[sid] = {
            "model": entry.get("label") or entry["model"],
            "effort": eff_label,
            "image": f"assets/pelicans/{filename}",
            "alt": alt,
            "caption": caption,
            "postUrl": post_url,
            "postDate": entry.get("postDate", ""),
            "galleryUrl": gallery_url,
        }
        for lang in ("zh", "en"):
            for tname in entry.get("tools", {}).get(lang, []):
                tname = aliases[lang].get(tname, tname)
                if tname not in valid_names[lang]:
                    raise ValueError(f"Tool {tname!r} ({lang}) in specimen {sid} not found in data.json")
                lst = tool_map[lang].setdefault(tname, [])
                if sid not in lst:
                    lst.append(sid)

    out = {
        "meta": {
            "prompt": PROMPT,
            "author": "Simon Willison",
            "blog": "https://simonwillison.net",
            "tagUrl": TAG_URL,
            "noteZh": "来源：Simon Willison 个人博客（simonwillison.net）中的鹈鹕骑自行车 SVG 测试。这是定性趣味测试，不代表模型综合能力排名。",
            "noteEn": "Source: Simon Willison's blog (simonwillison.net) — the informal pelican-on-a-bicycle SVG prompt. Qualitative fun test, not an overall model ranking.",
        },
        "specimens": specimens,
        "tools": tool_map,
    }
    tmp = DATA_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(DATA_PATH)
    print(f"synced {len(specimens)} specimens covering {len(tool_map['zh'])} zh / {len(tool_map['en'])} en tools -> {DATA_PATH}")
    return out


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    sync()


if __name__ == "__main__":
    main()
