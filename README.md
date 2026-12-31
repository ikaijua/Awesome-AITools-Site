# Awesome-AITools Pages

[简体中文](README.zh-CN.md)

Standalone static directory website for the [Awesome-AITools](https://github.com/ikaijua/Awesome-AITools) curated AI tools list.

- Repository: `ikaijua/Awesome-AITools-Site`
- Default GitHub Pages URL: https://ikaijua.github.io/Awesome-AITools-Site/

## Features

- **Bilingual by default**: Chinese at `/`, English at `/en/`, with cross-language navigation and `hreflang` links.
- **Rich homepage search**: keyword highlight, fee filter (`all / free / mixed / paid / unknown`), favorites-only view, one-click reset on empty results, and `/` keyboard shortcut.
- **Shareable search state**: filters are synced to the URL query (`?q=...`, `?fee=...`, `?fav=1`) so refreshing or sharing a link preserves the view.
- **Local favorites**: saved tools persist in `localStorage` and sync across open browser tabs.
- **Dedicated static tool pages for every tool**: every unique tool name in the catalog gets its own page (`/zh/tools/<slug>/`, `/en/tools/<slug>/`). Clicking a card title or card body opens that detail page; favorite, compare, and external-link buttons remain independent.
- **Pros & limitations excerpts**: tool pages and comparison pages show strengths and caveats sourced from each tool's linked Awesome-AITools GitHub Discussion write-up, with a link back to the original post (never fabricated when absent).
- **Simon Willison's "pelican on a bicycle" test**: model tools display SVG/rendered results parsed directly from `simonwillison.net` posts and linked galleries, with model name, reasoning effort, date, and source links.
- **Side-by-side comparison (up to 3 tools)**: select up to three tools from cards via "+ Compare", get a limit notice on a fourth selection, and compare pricing, category, pros/cons, links, descriptions — plus pelican test results for models — at `/zh/compare/` and `/en/compare/` (`?tools=slug1,slug2,slug3` is shareable).
- **Curated content sections**: bilingual free-allowance guides, bilingual coding-plan comparison pages, Chinese AI Weekly issues, and Chinese Best Practices long-form articles.
- **Original homepage section order**: Hot Resources and Sponsors stay at the top of `<main>` (in their original positions before the Hero), while cards and interactive controls remain responsive on desktop and mobile.
- **Static-first browsing**: homepages and category pages render real content and links without JavaScript.
- **SEO & machine readability**: unique titles/descriptions/canonicals/favicons, reciprocal `hreflang`, structured data (`WebSite`, `BreadcrumbList`, `ItemList`, `SoftwareApplication`, `FAQPage`, `NewsArticle`, `TechArticle`), Open Graph cards, `llms.txt` / `llms-full.txt`, Atom + JSON feeds, and a branded `noindex` `404.html` with bilingual search handoff.

Catalog entries come from the upstream English and Chinese READMEs and are stored separately in `site/data.json` (preserving each language's categories, order, descriptions, pricing, and links). Snapshot date and source commit live in `site/data.json` under `meta`.

## Requirements & build philosophy

- Python **3.9+** (standard library only) for all page builds and sync scripts.
- No Node build step or npm dependencies; JavaScript runs natively in the browser.
- **Offline builds**: `scripts/build_site.py` reads only committed files under `site/`. External data is fetched separately by sync scripts and saved as local snapshots before building.

## Syncing upstream catalog data

Run from the repository root:

```bash
python3 scripts/sync_upstream.py
```

The script resolves the upstream `main` commit, reads both READMEs at that commit, and updates `site/data.json` and snapshot dates. It never merges the two languages artificially, never guesses missing pricing as free, and raises an error on unparseable rows instead of silently dropping tools. It does not commit or push.

With a local upstream clone:

```bash
git -C ../Awesome-AITools fetch origin
python3 scripts/sync_upstream.py --source ../Awesome-AITools --ref origin/main
python3 scripts/sync_upstream.py --source ../Awesome-AITools --ref origin/main --check  # verify only, no writes
```

## Syncing supplementary data snapshots

All supplementary snapshots are committed to `site/` so regular builds stay offline. Tokens are only needed for fetching from external APIs (and raise rate limits where supported):

- **Pros & limitations from tool Discussions** (`site/tool_details.json`):

  ```bash
  python3 scripts/sync_tool_details.py                      # uses public REST API + local cache (.sync-cache/)
  GITHUB_TOKEN=... python3 scripts/sync_tool_details.py     # optional token for higher hourly rate limits
  ```

  Source: each tool's linked `more` (`更多介绍 / More Info`) GitHub Discussion in `Awesome-AITools` (main post body plus comment floors within rate-limit budget). Cached pages/comments allow incremental re-runs.

- **Pelican test images from Simon Willison's blog** (`site/pelicans.json`, `site/assets/pelicans/`):

  ```bash
  python3 scripts/sync_pelicans.py
  ```

  Source mapping is curated by hand in `site/pelican_sources.json` (directory tool name → exact gallery cells or post images on `simonwillison.net` / `static.simonwillison.net`). The script downloads images locally and runs an XML whitelist sanitizer on SVGs (removes scripts, event handlers, external references, `foreignObject`, and rejects DOCTYPE/ENTITY). Rendered via `<img>` tags on pages. Add new entries to `site/pelican_sources.json` and re-run to expand coverage.

- **Free allowances guide** (`site/freebies/*.json`, Discussions #1616 / #1617):

  ```bash
  GITHUB_TOKEN=... python3 scripts/sync_freebies.py          # fetch and update zh.json / en.json
  GITHUB_TOKEN=... python3 scripts/sync_freebies.py --check   # verify freshness without writing
  ```

  Skips valuation chapters, validates table column counts, and refuses AIHOT names/links.

- **Coding Plan comparison** (`site/coding-plan/*.json`, Discussions #981 / #2419):

  ```bash
  GITHUB_TOKEN=... python3 scripts/sync_coding_plan.py
  GITHUB_TOKEN=... python3 scripts/sync_coding_plan.py --check
  ```

  Extracts the main post's TL;DR block and numbered floors (skipping TOC floors), validates table widths, and rejects AIHOT references.

## Running tests

Tests are fully offline (including sync parser/sanitizer tests, which use synthetic fixtures and committed snapshots):

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
node --check site/app.js
node --check site/freebies.js
node --check site/compare.js
node --check site/coding-plan.js
node scripts/test_app_js.js
node scripts/test_compare_js.js
node scripts/test_coding_plan_js.js
```

The same checks run in `.github/workflows/pages.yml` before deployment. New Python tests for `sync_tool_details` and `sync_pelicans` are included in unittest discovery.

## Local preview

```bash
python3 scripts/build_site.py
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000. Pages use relative links so they work both at the domain root and under a GitHub Pages project subpath (`/Awesome-AITools-Site/`). Always preview `dist/` — `site/index.html` is a template.

## Deployment (GitHub Pages)

The workflow `.github/workflows/pages.yml` builds everything into `dist/` with Python and uploads it to GitHub Pages using GitHub Actions (no server or Node build dependencies). Only generated HTML, CSS, JS, JSON, and images are published; repository READMEs, scripts, and source manifests are not deployed.

1. Push to `main` (or run **Deploy GitHub Pages** manually from Actions).
2. Ensure **Settings → Pages → Build and deployment → Source** is set to **GitHub Actions**.
3. Find the live URL in Settings → Pages or the workflow's `github-pages` environment.

The base URL defaults to `site.config.json` and is overridden in Actions by `actions/configure-pages` (adapting to project subpaths or custom domains). Manual override:

```bash
python3 scripts/build_site.py --base-url https://ikaijua.github.io/Awesome-AITools-Site/
```

## Site structure, indexing & SEO notes

- **Homepages**: `/` (zh), `/en/` (en) — pre-render first batch of tool cards and full category navigation; JS enhances with search, fee filter, favorites, and compare controls.
- **Categories**: `/zh/categories/<slug>/`, `/en/categories/<slug>/` — static, JS-free full listings. Categories with an exact counterpart link to each other; Chinese-only categories never point to nonexistent English pages.
- **Tool pages**: `/zh/tools/<slug>/`, `/en/tools/<slug>/`:
  - Curated allowlist in `site/tool_pages.json` (currently 88 slugs) keeps its exact URLs, is indexable, and is included in `sitemap.xml`.
  - All other unique tool names also get static detail pages so every card has a destination, but they carry `noindex,follow` and are **excluded from `sitemap.xml`** to avoid diluting search quality with near-duplicate pages.
  - Slugs in `tool_pages.json` are validated against catalog names at build time; a typo fails the build.
- **Comparison**: `/zh/compare/`, `/en/compare/` — query-driven interactive comparison page (`?tools=...`), `noindex,follow`, canonical pointing to the clean path, with preset comparison links.
- **Freebies**: `/zh/freebies/`, `/en/freebies/` (mutual `hreflang` and language links; master table search/filter via `site/freebies.js`, full table readable without JS).
- **Coding Plan**: `/zh/coding-plan/`, `/en/coding-plan/` (TL;DR panel, TOC, pricing table search/filter via `site/coding-plan.js`).
- **AI Weekly** (zh): archive `/zh/weekly/`, issues `/zh/weekly/<slug>/`. Add `site/weekly/<YYYY-MM-DD>.json` plus banner under `site/assets/weekly/` and run `build_site.py` to generate archive/detail pages, TOC, `NewsArticle` schema, `llms.txt`, and sitemap entries.
- **Best Practices** (zh): archive `/zh/best-practices/`, articles `/zh/best-practices/<slug>/`. Add `site/best-practices/<slug>.json` plus figures under `site/assets/best-practices/` and run `build_site.py` to generate archive/detail pages, sticky TOC, diagrams, `TechArticle` schema, `llms.txt`, and sitemap entries.
- **`sitemap.xml`**: lists all indexable pages; `lastmod` uses the data snapshot date (or issue date for weekly/best-practice items).
- **`robots.txt`**: generated allowing crawlers and declaring AI-crawler policies plus `Sitemap: <base>sitemap.xml`. Note that `robots.txt` is only honored at the domain root — on a GitHub Pages project subpath it is inert for crawlers and mainly documents policy and the sitemap URL.
- **404 page**: `dist/404.html` (GitHub Pages serves it automatically for unknown paths) — `noindex,follow`, uses an absolute `<base href>` derived from the deployment base URL so links/assets work at any nesting depth, and includes a search form that hands `?q=` to the zh or en homepage.
- **Open Graph images**: per-tool/category share cards are generated in CI by `scripts/build_og.py` (Pillow + CJK fonts). Non-indexed pages fall back to the language default `og/<lang>.png` so no missing image references exist. `scripts/make_og_images.py` regenerates the default `site/og/*.png` cards locally (requires Pillow) if slogans or brand colors change.

### Submitting to Google Search Console

After deployment, add the URL-prefix property `https://ikaijua.github.io/Awesome-AITools-Site/` in [Google Search Console](https://search.google.com/search-console/) and verify ownership (either place Google's HTML verification file in `site/` — copied verbatim to `dist/` — or add the verification meta tag to `site/index.html` `<head>`). Submit `https://ikaijua.github.io/Awesome-AITools-Site/sitemap.xml` and inspect a few pages with URL Inspection. Verification and submission must be done in the site owner's own Google account.

## Web analytics (Cloudflare Web Analytics)

Cloudflare Web Analytics is supported out of the box (optional — disabled by default so no third-party script is emitted without a token):

1. Add `cloudflareWebAnalyticsToken` in `site.config.json`, or set the environment variable `CF_WEB_ANALYTICS_TOKEN` during CI builds (environment variable overrides the config file).
2. Run `python3 scripts/build_site.py`.

When a valid token is present, `build_site.py` injects Cloudflare's lightweight beacon script into **every** generated HTML page (homepages, category pages, all tool pages, weekly, best practices, freebies, coding-plan, compare pages, and `404.html`). Tokens must match `[A-Za-z0-9]{8,64}` (validated to prevent HTML injection); invalid tokens fail the build. Leave the token empty to build with zero external analytics scripts.

## Content & license

The tool directory comes from [ikaijua/Awesome-AITools](https://github.com/ikaijua/Awesome-AITools), maintained by ikaijua and contributors under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project adapts the list into a searchable bilingual website with attribution and license links. Tool features, pricing, and descriptions belong to the upstream entries — always confirm current terms on each tool's official site.
