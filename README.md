# Awesome-AITools Pages

[Awesome-AITools](https://github.com/ikaijua/Awesome-AITools) 项目的独立静态导航网站。

目标仓库：`ikaijua/Awesome-AITools-Site`

启用 GitHub Pages 后的默认地址：https://ikaijua.github.io/Awesome-AITools-Site/

## 功能

- 中文默认，支持切换英文
- 按分类浏览、关键词搜索（关键词高亮）和费用筛选，空结果可一键重置
- 搜索与筛选状态同步到网址参数（`?q=`、`?fee=`、`?fav=1`），刷新或分享链接不丢状态
- 收藏工具（保存在当前浏览器，跨标签页同步；弹窗内也可收藏）
- 完整说明弹窗、官网与 GitHub Discussions 链接
- 手机和电脑自适应布局
- 中英文首页与完整静态分类页，无需 JavaScript 也可浏览
- 每页独立标题、摘要、favicon、canonical、语言对应链接与站点地图
- 全站统一响应式导航（含「免费羊毛」「编程套餐」入口），移动端横向滚动不隐藏入口
- 热门资源与项目赞助商保持原有顶部位置，热门资源为紧凑胶囊标签，赞助商卡片紧凑且不裁切封面文字
- 生成品牌化 `404.html`（`noindex`、不收入站点地图，使用绝对 `<base>` 适配任意深层错误网址，支持直接跳转搜索）
- Open Graph / Twitter 大图分享卡片（中英文各一张，`site/og/`）
- 构建时输出 `llms.txt`，便于 AI 检索引擎理解站点结构
- 分类页带面包屑与 ItemList 结构化数据，首页标注 WebSite

目录内容来自上游项目的中英文 README，两个语言版本分别保存，保留各自的分类、排序、说明、费用和介绍链接。快照日期与来源提交记录在 `site/data.json` 的 `meta` 中，页面日期随数据更新；使用下方脚本按需同步上游。

## 同步上游条目

需要 Python 3.9+，无第三方依赖。在仓库根目录运行：

```bash
python3 scripts/sync_upstream.py
```

脚本先确定上游 `main` 的提交，再从该提交读取两份 README，更新 `site/data.json` 和页面的快照日期。不会把两个语言版本强行合并，也不会把缺失费用猜成免费；新增、修改、移除和分类调整均以上游为准。说明中的额外参考链接也会保留在详情中。

已有上游本地仓库时，可指定要同步的引用：

```bash
git -C ../Awesome-AITools fetch origin
python3 scripts/sync_upstream.py --source ../Awesome-AITools --ref origin/main
```

验证快照与指定源一致（不写文件）：

```bash
python3 scripts/sync_upstream.py --source ../Awesome-AITools --ref origin/main --check
python3 -m unittest discover -s scripts -p 'test_*.py'
node --check site/app.js
node scripts/test_app_js.js
node --check site/compare.js
node scripts/test_compare_js.js
```

提交这次数据更新后，现有 Pages 工作流即可发布。脚本遇到无法解析的条目会报错，避免静默漏掉工具；同步命令本身不提交、不推送，也不设置定时任务。

## 发布

1. 将本仓库文件上传至 `ikaijua/Awesome-AITools-Site` 的 `main` 分支。
2. 在仓库 **Settings → Pages → Build and deployment → Source** 选择 **GitHub Actions**。
3. 进入 **Actions → Deploy GitHub Pages → Run workflow** 运行发布，或向 `main` 推送新提交。
4. 工作流成功后，在 Settings → Pages 或工作流的 `github-pages` 环境中查看实际地址。

工作流使用 Python 标准库将 `site/` 与目录数据生成到 `dist/`，再上传 `dist/` 至 GitHub Pages。生成后的文件全部是 HTML、CSS、JavaScript、JSON 和图片，无需服务器或 Node 构建依赖。README、脚本和源模板不会发布。

## 本地预览

```bash
python3 scripts/build_site.py
python3 -m http.server 8000 --directory dist
```

打开 http://localhost:8000 。首页、分类页与资源之间使用相对路径，可在本地根路径和 GitHub Pages 项目子路径访问。`site/index.html` 是构建模板，请预览生成后的 `dist/`。

## 搜索引擎与页面结构

- 中文首页：`/`；英文首页：`/en/`。
- AI 周刊：归档页 `/zh/weekly/`、单期页 `/zh/weekly/<slug>/`。每期内容存放在 `site/weekly/<YYYY-MM-DD>.json`，配套封面图放在 `site/assets/weekly/`；新增 JSON 文件后运行 `python3 scripts/build_site.py` 即可自动生成周刊列表、详情页、锚点目录、`NewsArticle` 结构化数据与 `sitemap.xml` 收录。
- 最佳实践：归档页 `/zh/best-practices/`、单篇精读页 `/zh/best-practices/<slug>/`。每篇内容存放在 `site/best-practices/<slug>.json`，配套图解放在 `site/assets/best-practices/`；新增 JSON 文件后运行 `python3 scripts/build_site.py` 即可自动生成列表页、带目录与图解的精读页、`TechArticle` 结构化数据、`llms.txt` 与 `sitemap.xml` 收录。
- 免费羊毛页：中文 `/zh/freebies/`（对应 Discussion #1616）、英文 `/en/freebies/`（对应海外版 Discussion #1617），两页互相切换并带双向 `hreflang`。内容快照分别存放在 `site/freebies/zh.json` 与 `site/freebies/en.json`，`build_site.py` 离线生成带锚点目录的总表页；主表支持纯前端关键词搜索与「每天 / 每月 / 新人·限时」筛选（`site/freebies.js`，不执行 JS 时展示完整表格）。首页「热门资源」中的羊毛贴入口指向这两个站内页面。
- 同步羊毛贴数据：从 Discussion 更新 `site/freebies/*.json` 需要读取讨论正文的 GitHub Token（构建本身仍离线）：

  ```bash
  GITHUB_TOKEN=... python3 scripts/sync_freebies.py          # 拉取 #1616/#1617 更新 zh.json / en.json
  GITHUB_TOKEN=... python3 scripts/sync_freebies.py --check   # 校验快照是否最新，不写文件
  python3 scripts/build_site.py                               # 重新生成静态页面
  ```

  同步脚本会自动跳过估值/算价钱章节、校验表格列数，并拒绝把 AIHOT 名称或链接写入快照。
- 编程套餐对比页：中文 `/zh/coding-plan/`（对应 Discussion #981）、英文 `/en/coding-plan/`（对应海外版 Discussion #2419），两页互相切换并带双向 `hreflang`。内容快照在 `site/coding-plan/zh.json` 与 `en.json`，`build_site.py` 离线生成带「30 秒速览」面板、左侧目录与价格总表的静态页；套餐表支持纯前端关键词搜索与「无 5h 限额 / 多模态 / 优惠·试用」筛选（`site/coding-plan.js`，不执行 JS 时展示完整内容）。全站导航与首页「热门资源」中的「编程套餐」入口均指向站内对应语言页面。
- 同步编程套餐数据：读取 Discussion 正文与楼层生成 JSON 快照（构建本身离线、不需要 Token）：

  ```bash
  GITHUB_TOKEN=... python3 scripts/sync_coding_plan.py          # 拉取 #981/#2419 更新 zh.json / en.json
  GITHUB_TOKEN=... python3 scripts/sync_coding_plan.py --check   # 校验快照是否最新，不写文件
  python3 scripts/build_site.py                                  # 重新生成静态页面
  ```

  脚本会提取主贴的 TL;DR 速览块和各编号楼层，跳过目录楼层，校验表格列数，并拒绝把 AIHOT 名称或链接写入快照；表格里的 `<br>` 换行与粗体包裹链接会在网页中原生渲染。
- 分类页：`/zh/categories/<slug>/`、`/en/categories/<slug>/`。分类页直接包含该语言全部工具说明与链接，不依赖点击或执行 JavaScript。
- 工具详情页：`/zh/tools/<slug>/`、`/en/tools/<slug>/`。目录中每个唯一工具名称都有独立静态详情页，首页与分类页卡片点击（标题/卡片主体）都会进入对应详情页（收藏、对比、官网外链按钮独立点击不跳转）。`site/tool_pages.json` 白名单里的精选工具（当前 88 个 slug）保持原有 URL、允许收录（index）并写入 sitemap；其余新详情页设 `noindex,follow` 且不写入 sitemap，避免近重复模板页稀释搜索权重。白名单名称由构建器校验。
- 优缺点要点：工具详情页与对比页中的「优势与特点 / 限制与注意」摘自 `site/tool_details.json`（来自 Awesome-AITools 项目里该工具对应的 GitHub Discussion 详细介绍页正文与关联楼层，未摘录到的条目不虚构，附原帖链接）。同步命令：`python3 scripts/sync_tool_details.py`（支持 `GITHUB_TOKEN` 提升配额，本地缓存与增量拉取，离线构建不需要 Token）。
- 模型鹈鹕测试：模型类工具详情页展示 Simon Willison 的「鹈鹕骑自行车 SVG 测试」结果（直接解析 `simonwillison.net` 标签页下博文中链接的画廊表格单元格与原文图片，来自 `simonwillison.net` / `static.simonwillison.net`，SVG 经白名单净化并以 `<img>` 展示，图片下载到 `site/assets/pelicans/` 本地托管并标注原帖/画廊链接与推理档位）。来源映射在 `site/pelican_sources.json`，运行 `python3 scripts/sync_pelicans.py` 更新本地快照。
- 同类工具对比：首页、分类页和工具详情页的卡片带「+ 对比」按钮，最多选 3 个工具（选第 4 个给出提示，不自动替换），底部悬浮栏可移除/清空并进入 `/zh/compare/` 或 `/en/compare/`（也可用 `?tools=slug1,slug2,slug3` 分享组合）。对比页并排展示费用、分类、优缺点要点、链接、简介；所选工具含模型时额外并排展示鹈鹕测试结果。选择状态按语言保存在浏览器 localStorage。
- 首页预先渲染首批工具与完整分类导航；JavaScript 为首页补充搜索、费用筛选、收藏与弹窗，支持通过 `?q=关键词&fee=free` 直接打开筛选结果（`fee` 可选 `all/free/mixed/paid/unknown`，`fav=1` 表示只看收藏）。
- 未知网址由 `dist/404.html` 兜底，页面内搜索表单分别跳转到中英文首页并带上 `?q=`。
- 每页有独立标题、摘要、canonical 和可用语言的双向 hreflang；仅中文存在的分类不会指向不存在的英文页面。
- `sitemap.xml` 自动列出全部页面，`lastmod` 取 `site/data.json` 的数据快照日期（每次上游同步都会真实更新页面内容）。
- 分类页使用真实内容的面包屑与 ItemList 结构化数据，首页标注 WebSite；不添加虚构评分或排名保证。
- 分享卡片图由 `scripts/make_og_images.py`（需 Pillow，仅本机运行）生成并提交到 `site/og/`；改动标语或品牌色后重新执行即可。

本地构建默认公开网址在 `site.config.json`。Actions 使用 `actions/configure-pages` 返回的实际 Pages 网址覆盖它，因此适配项目子路径和已配置的自定义域名。也可手动指定：

```bash
python3 scripts/build_site.py --base-url https://ikaijua.github.io/Awesome-AITools-Site/
python3 -m unittest discover -s scripts -p 'test_*.py'
```

### 提交 Google Search Console

部署成功后，在 [Google Search Console](https://search.google.com/search-console/) 中添加网址前缀资源 `https://ikaijua.github.io/Awesome-AITools-Site/` 并验证所有权。验证可使用 Google 提供的 HTML 文件（放入 `site/`，构建时会复制到发布目录），或将验证 meta 标签加入 `site/index.html` 的 `<head>`。

提交 `https://ikaijua.github.io/Awesome-AITools-Site/sitemap.xml`，再用“网址检查”查看首页和分类页的实际抓取结果。所有权验证和提交需在站长自己的 Google 账号完成，代码修改不代表已提交或已被收录。

`robots.txt` 仅在域名根路径有效。GitHub Pages 项目子路径中的 `robots.txt` 不会控制该网站，所以默认构建不生成它；缺少该文件不表示禁止抓取。若部署在独立域名根路径，构建器会生成允许抓取并指向站点地图的 `robots.txt`。

## 内容与许可

工具目录来自 [ikaijua/Awesome-AITools](https://github.com/ikaijua/Awesome-AITools)，由 ikaijua 与贡献者维护，遵循 [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)。本项目将列表改编为可搜索的网页并保留来源及许可链接。工具功能、费用与介绍属于上游收录内容，当前状态请以工具官网为准。
