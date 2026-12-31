<div align="center">
  <h1>Awesome AI Tools Site</h1>
  <p>Bilingual static directory for <a href="https://github.com/ikaijua/Awesome-AITools">Awesome-AITools</a>.</p>
  <p><b><a href="https://ikaijua.github.io/Awesome-AITools-Site/">Visit the Site →</a></b></p>
  <p>English · <a href="README.zh-CN.md">简体中文</a></p>
</div>

## Highlights

- **Bilingual & Fast** — Chinese (`/`) and English (`/en/`) static pages with instant search, pricing filters, URL-synced queries, and local favorites.
- **Tool Details & Benchmarks** — Dedicated pages for every tool, including pros/limitations from upstream Discussions and Simon Willison's pelican benchmarks for models.
- **Side-by-Side Comparison** — Compare up to 3 tools at `/zh/compare/` and `/en/compare/`.
- **Curated Guides** — Free AI allowances, Coding Plan comparisons, AI Weekly, and Best Practices.
- **Zero-Dependency Build** — Pure Python 3.9+ offline build with native browser JS, SEO metadata, Open Graph cards, `llms.txt`, and Atom/JSON feeds.

## Quick Start

Requires Python 3.9+ (standard library only; no Node build step).

```bash
python3 scripts/build_site.py
python3 -m http.server 8000 --directory dist
```

Open http://localhost:8000 to preview the generated `dist/` output.

## Syncing Data

Builds run completely offline against snapshots committed under `site/`. Run sync scripts when refreshing upstream content:

| Script | Purpose |
| --- | --- |
| `scripts/sync_upstream.py` | Sync tool catalog from `Awesome-AITools` READMEs |
| `scripts/sync_tool_details.py` | Sync tool pros & limitations from GitHub Discussions |
| `scripts/sync_pelicans.py` | Sync pelican benchmark images (`site/pelican_sources.json`) |
| `scripts/sync_freebies.py` | Sync free AI allowance guides |
| `scripts/sync_coding_plan.py` | Sync coding plan comparisons |

## Testing

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
node --check site/app.js site/freebies.js site/compare.js site/coding-plan.js
node scripts/test_app_js.js && node scripts/test_compare_js.js && node scripts/test_coding_plan_js.js
```

## Deployment

Pushing to `main` triggers `.github/workflows/pages.yml`, which runs tests, builds `dist/`, generates OG cards, and deploys to GitHub Pages.

- **Base URL**: Configured in `site.config.json` (auto-overridden by GitHub Pages in CI, or pass `--base-url` to `build_site.py`).
- **Analytics (optional)**: Set `cloudflareWebAnalyticsToken` in `site.config.json` or `CF_WEB_ANALYTICS_TOKEN` in CI to enable Cloudflare Web Analytics.

## License

Catalog content is sourced from [ikaijua/Awesome-AITools](https://github.com/ikaijua/Awesome-AITools) under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Tool features and pricing belong to their respective official sites.
