# Awesome-AITools Pages

[English](README.md)

[Awesome-AITools](https://github.com/ikaijua/Awesome-AITools) 项目的独立静态导航网站。

- 仓库：`ikaijua/Awesome-AITools-Site`
- 默认 GitHub Pages 地址：https://ikaijua.github.io/Awesome-AITools-Site/

## 功能

- **中英文双语**：中文首页在 `/`，英文在 `/en/`，导航与 `hreflang` 互相对应。
- **丰富的首页搜索**：关键词高亮、费用筛选（`全部 / 免费 / 免费+付费 / 付费 / 未标明`）、只看收藏、空结果一键重置，以及 `/` 键聚焦搜索框。
- **可分享的搜索状态**：搜索与筛选同步到网址参数（`?q=`、`?fee=`、`?fav=1`），刷新或分享链接不丢状态。
- **本地收藏**：收藏保存在当前浏览器 `localStorage`，并在打开的多个标签页间同步。
- **每个工具都有独立静态详情页**：目录中每个唯一工具名都有 `/zh/tools/<slug>/`、`/en/tools/<slug>/` 页面。点击卡片标题或正文即进入详情页；收藏、对比、官网外链按钮各自独立不触发跳转。
- **优缺点要点摘录**：详情页与对比页展示摘自该工具在 Awesome-AITools 对应的 GitHub Discussion 详细介绍页的优势与限制说明，并附原帖链接（没有摘录到绝不编造）。
- **Simon Willison「鹈鹕骑自行车」测试**：模型工具展示直接从 `simonwillison.net` 博文及其链接的官方画廊解析出的鹈鹕图，标注模型版本、推理档位、日期与原帖/画廊链接。
- **同类工具对比（最多 3 个）**：在卡片点击「+ 对比」最多选 3 个工具（选第 4 个给出提示且不替换已选），在 `/zh/compare/`、`/en/compare/` 并排比较费用、分类、优缺点、链接、简介，模型工具额外并排展示鹈鹕测试结果；支持用 `?tools=slug1,slug2,slug3` 分享。
- **精选内容板块**：中英双语「免费羊毛」指南、中英双语「编程套餐」对比页、中文「AI 周刊」与中文「最佳实践」精读。
- **保持首页原有板块位置**：热门资源与项目赞助商保留在 `<main>` 顶部原有位置（Hero 之前），热门资源采用紧凑胶囊样式，赞助商卡片紧凑不裁字，桌面与手机端自适应。
- **无 JS 也可浏览**：首页与分类页静态预渲染真实内容与链接。
- **SEO 与机器可读**：每页独立标题、描述、canonical、favicon，双向 `hreflang`，结构化数据（`WebSite`、`BreadcrumbList`、`ItemList`、`SoftwareApplication`、`FAQPage`、`NewsArticle`、`TechArticle`），Open Graph 分享图，`llms.txt` / `llms-full.txt`，Atom + JSON Feed，以及品牌化的 `noindex` `404.html`（带中英文搜索跳转）。

目录条目来自上游中英文 README，在 `site/data.json` 中按语言分别保存（保留各自的分类、排序、说明、费用与链接）。快照日期与来源提交记录在 `site/data.json` 的 `meta` 中。

## 环境要求与构建原则

- Python **3.9+**（仅标准库）即可构建页面与运行同步脚本。
- 不需要 Node 构建步骤或 npm 依赖；浏览器直接运行原生 JavaScript。
- **离线构建**：`scripts/build_site.py` 只读取 `site/` 下已提交的本地文件。外部数据由同步脚本提前抓取并落盘，构建本身不访问网络。

## 同步上游工具目录

在仓库根目录运行：

```bash
python3 scripts/sync_upstream.py
```

脚本先确定上游 `main` 的提交，再从该提交读取两份 README，更新 `site/data.json` 与快照日期。不会强行合并两种语言，不会把缺失费用猜成免费，遇到无法解析的行会报错而不是静默漏掉。脚本不会自动提交或推送。

已有上游本地仓库时：

```bash
git -C ../Awesome-AITools fetch origin
python3 scripts/sync_upstream.py --source ../Awesome-AITools --ref origin/main
python3 scripts/sync_upstream.py --source ../Awesome-AITools --ref origin/main --check  # 只校验不写文件
```

## 同步补充数据快照

以下快照都会提交到 `site/`，日常构建完全离线。Token 只在抓取外部 API 时需要（可提高接口配额），构建不需要：

- **工具优缺点（来自工具对应的 Discussion 详情页）**（`site/tool_details.json`）：

  ```bash
  python3 scripts/sync_tool_details.py                      # 使用公开 REST API 和本地缓存（.sync-cache/）
  GITHUB_TOKEN=... python3 scripts/sync_tool_details.py     # 可选 Token，提高每小时请求配额
  ```

  来源是 `Awesome-AITools` 中每条工具 `more`（`更多介绍 / More Info`）链接对应的 GitHub Discussion 主帖与评论楼层。无认证配额有限时会优先覆盖模型与高热度讨论并保留本地缓存，支持增量补齐；未摘录到优缺点的位置在页面显示「暂未摘录」并附原帖直达链接。

- **Simon Willison 鹈鹕测试图**（`site/pelicans.json`、`site/assets/pelicans/`）：

  ```bash
  python3 scripts/sync_pelicans.py
  ```

  来源映射由人工白名单维护在 `site/pelican_sources.json`（目录工具名 → `simonwillison.net` / `static.simonwillison.net` 上的具体画廊单元格或原文图片，不使用模糊匹配以免配错模型）。脚本把图片下载到本地，并用 XML 白名单净化 SVG（去除脚本、事件属性、外部引用、`foreignObject`，拒绝 DOCTYPE/ENTITY），页面通过 `<img>` 标签渲染。扩充新模型时在清单里新增条目后重跑即可。

- **免费羊毛指南**（`site/freebies/*.json`，对应 Discussion #1616 / #1617）：

  ```bash
  GITHUB_TOKEN=... python3 scripts/sync_freebies.py          # 拉取 #1616/#1617 更新 zh.json / en.json
  GITHUB_TOKEN=... python3 scripts/sync_freebies.py --check   # 校验快照是否最新，不写文件
  ```

  自动跳过估值章节、校验表格列数，并拒绝把 AIHOT 名称或链接写入快照。

- **编程套餐对比**（`site/coding-plan/*.json`，对应 Discussion #981 / #2419）：

  ```bash
  GITHUB_TOKEN=... python3 scripts/sync_coding_plan.py
  GITHUB_TOKEN=... python3 scripts/sync_coding_plan.py --check
  ```

  提取主帖 TL;DR 速览块和各编号楼层（跳过目录楼层），校验表格列数并拒绝 AIHOT 引用。

## 运行测试

所有测试均可离线运行（同步解析与 SVG 净化测试使用构造样例与已提交快照）：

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

`.github/workflows/pages.yml` 发布前也会执行同样的校验；`sync_tool_details` 与 `sync_pelicans` 的单元测试已纳入 unittest 自动发现。

## 本地预览

```bash
python3 scripts/build_site.py
python3 -m http.server 8000 --directory dist
```

打开 http://localhost:8000。页面之间使用相对路径，在根域名或 GitHub Pages 项目子路径（`/Awesome-AITools-Site/`）下都能正常访问。请预览生成后的 `dist/`，`site/index.html` 只是构建模板。

## 发布（GitHub Pages）

`.github/workflows/pages.yml` 用 Python 把全部页面生成到 `dist/`，再通过 GitHub Actions 上传至 GitHub Pages（无需服务器或 Node 构建依赖）。只发布生成的 HTML、CSS、JS、JSON 和图片；仓库 README、脚本与源清单不会部署到网站。

1. 推送提交到 `main`（或在 Actions 里手动运行 **Deploy GitHub Pages**）。
2. 确认 **Settings → Pages → Build and deployment → Source** 选择的是 **GitHub Actions**。
3. 在 Settings → Pages 或工作流的 `github-pages` 环境中查看实际发布地址。

默认公开网址读取 `site.config.json`；Actions 会用 `actions/configure-pages` 返回的实际 Pages 网址覆盖（自动适配项目子路径或自定义域名）。手动指定方式：

```bash
python3 scripts/build_site.py --base-url https://ikaijua.github.io/Awesome-AITools-Site/
```

## 页面结构、收录与 SEO 说明

- **首页**：`/`（中文）、`/en/`（英文）——预渲染首批工具卡片和完整分类导航；JS 提供搜索、费用筛选、收藏与对比交互。顶部板块顺序保持为「热门资源 → 项目赞助商 → Hero → 数据统计 → 工具目录」。
- **分类页**：`/zh/categories/<slug>/`、`/en/categories/<slug>/`——不依赖 JS 的完整静态列表。有对应语言版本的分类互链；仅中文存在的分类不会指向不存在的英文页。
- **工具详情页**：`/zh/tools/<slug>/`、`/en/tools/<slug>/`：
  - `site/tool_pages.json` 精选白名单（当前 88 个 slug）保持原有 URL 不变，允许索引（`index`）并写入 `sitemap.xml`。
  - 其余唯一工具名也全部生成静态详情页以保证每张卡片都能点进详情，但设置 `noindex,follow` 且**不写入 `sitemap.xml`**，避免大量近重复模板页稀释搜索权重。
  - 构建时校验白名单名称必须在目录中存在，写错会让构建失败。
- **对比页**：`/zh/compare/`、`/en/compare/`——通过 `?tools=...` 驱动的交互对比页，`noindex,follow`，canonical 指向不带参数的路径，页内提供热门预设对比入口。
- **免费羊毛**：`/zh/freebies/`、`/en/freebies/`（互相切换并带双向 `hreflang`；主表支持 `site/freebies.js` 搜索筛选，无 JS 展示完整表格）。
- **编程套餐**：`/zh/coding-plan/`、`/en/coding-plan/`（30 秒速览面板、目录、价格表 `site/coding-plan.js` 搜索筛选）。
- **AI 周刊**（中文）：归档页 `/zh/weekly/`，单期 `/zh/weekly/<slug>/`。新增 `site/weekly/<YYYY-MM-DD>.json` 与 `site/assets/weekly/` 封面图后运行 `build_site.py`，自动生成列表、详情、目录锚点、`NewsArticle` 结构化数据、`llms.txt` 与 sitemap 收录。
- **最佳实践**（中文）：归档页 `/zh/best-practices/`，单篇 `/zh/best-practices/<slug>/`。新增 `site/best-practices/<slug>.json` 与 `site/assets/best-practices/` 图解后运行 `build_site.py`，自动生成列表、带目录与图解的精读页、`TechArticle` 结构化数据、`llms.txt` 与 sitemap 收录。
- **`sitemap.xml`**：只列出允许索引的页面；`lastmod` 取数据快照日期（周刊/最佳实践单篇取对应发布日期）。
- **`robots.txt`**：构建时生成，允许抓取并声明 AI 爬虫策略，同时指向 `Sitemap: <base>sitemap.xml`。注意 `robots.txt` 只在域名根路径有效——GitHub Pages 项目子路径下它对爬虫不生效，主要起声明策略和指向站点地图的作用。
- **404 页面**：`dist/404.html`（GitHub Pages 在未知路径自动返回它）——`noindex,follow`，使用由部署 base URL 生成的绝对 `<base href>`，任意深层错误路径下资源和链接都正常，内置中英文搜索表单把关键词以 `?q=` 带到对应语言首页。
- **分享卡片图**：每个工具/分类的 OG 图由 CI 中的 `scripts/build_og.py` 生成（需 Pillow 与中文字体）；非收录页回退使用 `og/<lang>.png` 默认卡片，不会出现缺失图片引用。改动默认卡标语或品牌色后可用 `scripts/make_og_images.py` 在本机（需 Pillow）重新生成 `site/og/*.png`。

### 提交 Google Search Console

部署成功后，在 [Google Search Console](https://search.google.com/search-console/) 中添加网址前缀资源 `https://ikaijua.github.io/Awesome-AITools-Site/` 并验证所有权（可以把 Google 的 HTML 验证文件放进 `site/`，构建时会原样复制到 `dist/`；或把验证 meta 标签加入 `site/index.html` 的 `<head>`）。提交 `https://ikaijua.github.io/Awesome-AITools-Site/sitemap.xml`，再用「网址检查」查看页面抓取结果。所有权验证和提交需在站长自己的 Google 账号完成。

## 访问量统计（Cloudflare Web Analytics）

内置了可选的 Cloudflare Web Analytics 支持（默认关闭：不填 Token 时页面不含任何第三方统计脚本）：

1. 在 `site.config.json` 中填写 `cloudflareWebAnalyticsToken`，或在 CI 构建时设置环境变量 `CF_WEB_ANALYTICS_TOKEN`（环境变量优先于配置文件）。
2. 运行 `python3 scripts/build_site.py`。

Token 有效时，`build_site.py` 会把 Cloudflare 轻量统计脚本注入到**全部**生成的 HTML 页面（首页、分类页、所有工具详情页、周刊、最佳实践、免费羊毛、编程套餐、对比页以及 `404.html`）。Token 仅允许 `[A-Za-z0-9]{8,64}`（防 HTML 注入校验），非法 Token 会让构建直接报错。Token 留空即恢复为完全不输出统计脚本。

## 内容与许可

工具目录来自 [ikaijua/Awesome-AITools](https://github.com/ikaijua/Awesome-AITools)，由 ikaijua 与贡献者维护，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目将列表改编为可搜索的双语网页并保留来源及许可链接。工具功能、费用与介绍属于上游收录内容，当前状态请以各工具官网为准。
