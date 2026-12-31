<div align="center">
  <h1>Awesome AI Tools Site</h1>
  <p><a href="https://github.com/ikaijua/Awesome-AITools">Awesome-AITools</a> 的双语静态导航网站。</p>
  <p><b><a href="https://ikaijua.github.io/Awesome-AITools-Site/">访问网站 →</a></b></p>
  <p><a href="README.md">English</a> · 简体中文</p>
</div>

## 特性

- **双语极速浏览** — 中英文静态站点（`/` 与 `/en/`），支持实时搜索、费用筛选、可分享的查询链接与本地收藏。
- **独立详情页与评测** — 每个工具均有专属静态页，展示来自上游 Discussion 的优缺点摘录，以及模型的 Simon Willison 鹈鹕测试图。
- **同类工具对比** — 支持最多 3 款工具并排对比（`/zh/compare/`、`/en/compare/`）。
- **精选专栏** — 免费羊毛指南、编程套餐对比、AI 周刊与最佳实践精读。
- **零依赖静态构建** — 仅需 Python 3.9+ 标准库即可离线构建，原生浏览器 JS，内置 SEO、OG 分享图、`llms.txt` 与 Atom/JSON 订阅源。

## 本地预览

仅需 Python 3.9+（无需 Node 构建或 npm 依赖）：

```bash
python3 scripts/build_site.py
python3 -m http.server 8000 --directory dist
```

打开 http://localhost:8000 预览生成的 `dist/` 目录。

## 同步数据

日常构建完全离线，只读取 `site/` 下已提交的数据快照。更新上游内容时按需运行对应脚本：

| 脚本 | 用途 |
| --- | --- |
| `scripts/sync_upstream.py` | 从 `Awesome-AITools` 中英文 README 同步工具目录 |
| `scripts/sync_tool_details.py` | 从 GitHub Discussions 同步工具优缺点摘录 |
| `scripts/sync_pelicans.py` | 按 `site/pelican_sources.json` 同步鹈鹕测试图 |
| `scripts/sync_freebies.py` | 同步免费羊毛指南快照 |
| `scripts/sync_coding_plan.py` | 同步编程套餐对比快照 |

## 运行测试

```bash
python3 -m unittest discover -s scripts -p 'test_*.py'
node --check site/app.js site/freebies.js site/compare.js site/coding-plan.js
node scripts/test_app_js.js && node scripts/test_compare_js.js && node scripts/test_coding_plan_js.js
```

## 部署

推送到 `main` 后由 `.github/workflows/pages.yml` 自动运行测试、构建 `dist/`、生成 OG 卡片并发布到 GitHub Pages。

- **站点地址**：默认读取 `site.config.json`（CI 中自动适配 GitHub Pages 地址，本地可通过 `build_site.py --base-url` 覆盖）。
- **访问统计（可选）**：在 `site.config.json` 配置 `cloudflareWebAnalyticsToken` 或设置 CI 环境变量 `CF_WEB_ANALYTICS_TOKEN` 即可开启 Cloudflare Web Analytics。

## 许可

工具目录内容源自 [ikaijua/Awesome-AITools](https://github.com/ikaijua/Awesome-AITools)，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) 协议。工具功能与价格请以各官网为准。
