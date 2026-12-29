# Cloudflare Pages 配置手册 — huizhongwiremesh.com

> 站点：Hebei Huizhong Wire Mesh 英文独立站（纯静态 + 1 个 Pages Function）
> 代码目录：`en_site/`（静态文件） + `functions/api/inquiry.js`（询盘接口，必须在仓库根目录）
> 域名：`https://huizhongwiremesh.com`
> 本手册里的配置**大部分已经写进代码/生成物**（`_headers`、`_redirects`、`robots.txt`、`llms.txt`），你只需要在 Cloudflare 后台做少量开关。

---

## 0. 一页速览：这个站已经替你配好了什么

| 项目 | 状态 | 文件 / 位置 |
|---|---|---|
| 缓存（浏览器侧） | ✅ 已生成 | `en_site/_headers` |
| 301 重定向（89 条 + `/en/*`） | ✅ 已生成 | `en_site/_redirects` |
| robots.txt（放行全部搜索 + AI 爬虫） | ✅ 已生成 | `en_site/robots.txt` |
| llms.txt（给 AI 搜索引擎的站点地图） | ✅ 已生成 | `en_site/llms.txt` |
| 图片 WebP 化（236 张，−39 %） | ✅ 已转换 | `en_site/assets/img/*.webp` |
| 询盘接口（含图纸上传 ≤8MB、自动回执、企微提醒） | ✅ 已写好并本地测试 | `functions/api/inquiry.js` |
| 结构化数据 Organization / Product / FAQPage / BreadcrumbList | ✅ 每页内置 | 由 `crawl/build_site.py` 生成 |
| 自定义域 + SSL | ⏳ 后台点几下 | 本文第 1 节 |
| 关闭 Cloudflare 的“拦 AI 爬虫”默认开关 | ⏳ 后台检查 | 本文第 4.2 节 |
| 询盘发信（Resend 环境变量） | ⏳ 后台填 3 个变量 | 本文第 5 节 |

---

## 1. 部署与域名

### 1.1 两种部署方式（任选其一）

**方式 A：Wrangler 命令行直传（第一次推荐）**
在**项目根目录**（有 `crawl/`、`en_site/`、`functions/` 的那一层）执行：

```bash
npx wrangler login
npx wrangler pages project create huizhong-wiremesh --production-branch main
npx wrangler pages deploy en_site --project-name huizhong-wiremesh
```

**方式 B：Git 集成（以后改完自动发布）**
仓库推到 GitHub/GitLab → Cloudflare 后台 Workers & Pages → Create → Pages → Connect to Git：

| 设置项 | 填什么 |
|---|---|
| Framework preset | None |
| Build command | `python crawl/build_site.py`（如果 `en_site/` 已提交到仓库，可留空） |
| Build output directory | `en_site` |
| Root directory | 留空（仓库根目录，这样 `functions/` 才会被识别） |

> ⚠️ **两个坑**
> 1. `functions/` 必须放在 **Pages 项目根目录**，不能放进 `en_site/`（Cloudflare 官方要求：Functions 目录在项目根，不在静态输出目录里）。
> 2. 后台的 **拖拽上传（Direct Upload）只上传静态文件，不包含 Functions**，询盘表单会 404。要表单能用就用 Wrangler 或 Git。

### 1.2 绑定自定义域 + DNS + SSL

1. Pages 项目 → **Custom domains** → Set up a custom domain → 输入 `huizhongwiremesh.com`（再把 `www.huizhongwiremesh.com` 也加上，建议设 301 跳到裸域或反过来，二选一）。
2. 域名 DNS 已托管在 Cloudflare 时，CNAME/记录会自动创建（`huizhongwiremesh.com → huizhong-wiremesh.pages.dev`，代理状态 🟠 已代理）。若域名在别处，按提示把 NS 改到 Cloudflare。
3. **SSL/TLS → Overview**：加密模式选 **Full (strict)**。
4. **SSL/TLS → Edge Certificates**：打开 **Always Use HTTPS**、**Automatic HTTPS Rewrites**；可选开 **HSTS**（`max-age=31536000`，先别加 `includeSubDomains`/`preload`，确认全站 https 正常后再加）。
5. **Caching → Configuration → Purge Everything** 清一次（首次上线或换过缓存规则后做一次）。

> 域名刚接入、还没有流量时不用买 Pro；免费版已包含：无限静态请求、全球 CDN、自动 Brotli、HTTP/3、自动 SSL、Pages Functions 每天 10 万次免费调用。

---

## 2. 缓存规则（Cache Rules）

### 2.1 已内置的 `en_site/_headers`（浏览器缓存 + 安全头，直接生效）

```text
# Cloudflare Pages headers
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
  Permissions-Policy: geolocation=(), microphone=(), camera=()
  Cache-Control: public, max-age=0, must-revalidate

# 带内容哈希 / 版本号的资源：浏览器缓存 1 年
/assets/css/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

/assets/js/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

/assets/img/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

# 3D 渲染图文件名固定（以后可能重新生成）→ 1 周
/assets/img/render/*
  ! Cache-Control
  Cache-Control: public, max-age=604800

/assets/img/logo.png
  ! Cache-Control
  Cache-Control: public, max-age=604800

/assets/img/favicon.svg
  ! Cache-Control
  Cache-Control: public, max-age=604800

# PDF 目录与单页资料 → 1 周
/assets/files/*
  ! Cache-Control
  Cache-Control: public, max-age=604800

# 防止 *.pages.dev 测试域名与正式域名抢收录
https://:project.pages.dev/*
  X-Robots-Tag: noindex

https://:version.:project.pages.dev/*
  X-Robots-Tag: noindex
```

**为什么这样写（三条 Cloudflare 规则要知道）：**

1. **同名头会被“逗号拼接”而不是覆盖**。`/*` 写了 `Cache-Control: max-age=0`，`/assets/*` 再写一条 `Cache-Control: max-age=31536000`，最终会变成 `public, max-age=0, must-revalidate, public, max-age=31536000, immutable` —— 按 RFC 9111 取第一个值，等于白写。所以窄规则里必须先写 `! Cache-Control`（detach）再设新值，且**窄规则必须写在宽规则后面**。
2. **`_headers` 按请求 URL 匹配**，HTML 页面地址是 `/about/` 这种无扩展名形式，所以用 `/*` 兜底 HTML 的 `must-revalidate`，而不是 `/*.html`。
3. **`_headers` 不作用于 Pages Functions 的响应**，`/api/inquiry` 的 `Cache-Control: no-store` 已经写在函数代码里，无需再配。

### 2.2 Cloudflare 边缘缓存：默认已经很好，不要乱加

Cloudflare Pages 自带边缘缓存（官方文档明确说明）：

- 上传的静态资源**自动走 Tiered Cache**，每个数据中心缓存 TTL 1 周，**每次部署后自动失效**；
- 默认响应头 `Cache-Control: public, max-age=0, must-revalidate` + `ETag`，浏览器二次访问走 `304 Not Modified`；
- 自动 Gzip / Brotli。

所以官方建议：**大多数情况不要在自定义域上再加自定义缓存**。在自定义域上额外套 Cache Rules，缓存层位于 Pages 之前，**部署后可能继续吐旧内容**，还可能干扰 `_redirects` 和 `/api/*`。

### 2.3 可选：只给“带哈希的资源”加 1 条 Cache Rule（推荐加，但只加这一条）

后台 **Caching → Cache Rules → Create rule**：

| 字段 | 填什么 |
|---|---|
| Rule name | `Immutable hashed assets only` |
| When incoming requests match… → Custom filter expression | 见下方表达式 |
| Cache eligibility | **Eligible for cache** |
| Edge TTL | **Ignore cache-control header and use this TTL** → `1 year`（31536000 秒） |
| Browser TTL | **Respect origin TTL / cache-control header**（源站 `_headers` 已给 1 年 immutable） |
| Cache key → Query string | **Standard**（不要 Ignore，因为 `style.css?v=20261229a`、`main.js?v=…` 靠查询串区分版本） |

表达式（复制即可）：

```text
(starts_with(http.request.uri.path, "/assets/")
 and not starts_with(http.request.uri.path, "/assets/img/render/")
 and not starts_with(http.request.uri.path, "/assets/files/")
 and http.request.uri.path ne "/assets/img/logo.png"
 and http.request.uri.path ne "/assets/img/favicon.svg")
```

含义：只有 `/assets/css/*`、`/assets/js/*`、`/assets/img/*.webp|jpg`（内容是哈希文件名的产品照片）进这条规则；3D 渲染图（固定文件名）、PDF、logo/favicon 交给 Pages 默认缓存（1 周，部署即刷新）。

**明确不要做的：**

- ❌ 不要对整站或 HTML 开 `Cache Everything` —— 新文章/改价/改文案后买家可能几天看到旧页面，且可能干扰 301 与 `/api/inquiry`。
- ❌ 不要给 `/api/*` 建任何缓存规则（函数本身返回 `no-store`；若想保险，可加一条 `Cache eligibility: Bypass cache` 的规则，但非必需）。
- ❌ 不要缓存 301（`_redirects` 由 Pages 处理，套缓存后可能返回缓存住的旧跳转）。
- ❌ 不要开 **Rocket Loader**（Speed → Optimization）：它会异步改写入站脚本，容易让 `main.js` 的表单/画廊逻辑出错，本站 JS 只有 12 KB，不需要。

### 2.4 内容更新后的缓存处理

| 改了什么 | 需要做什么 | 生效时间 |
|---|---|---|
| 文案、产品、价格说明、文章 | `build_site.py` 重新生成 → 重新部署 | 立即（Pages 部署即刷新边缘；若开了 2.3 的 Cache Rule，HTML 不在其中，也立即） |
| `style.css` / `main.js` | 把 `build_site.py` 里的 `ASSET_V` 改个新值（如 `20270105a`）再生成部署 | 立即（URL 变了，浏览器当新文件拉取） |
| `assets/img/render/*.webp`（同名替换） | 重新部署；浏览器最长 7 天后自动换新（急的话改文件名或让访客强刷） | ≤ 7 天 |
| `assets/img/*.webp` 或 `.jpg`（哈希文件名，一般不替换） | 换图等于换文件名，自动是新 URL | 立即 |

### 2.5 上线后用 curl 验证

```bash
curl -sI https://huizhongwiremesh.com/ | grep -i "cache-control\|x-robots\|cf-cache"
# 期望：cache-control: public, max-age=0, must-revalidate   （没有 x-robots-tag: noindex）

curl -sI https://huizhongwiremesh.com/assets/css/style.css | grep -i "cache-control"
# 期望：cache-control: public, max-age=31536000, immutable

curl -sI https://huizhongwiremesh.com/assets/img/render/3d-curved-fence.webp | grep -i "cache-control"
# 期望：cache-control: public, max-age=604800

curl -sI https://huizhongwiremesh.com/assets/files/huizhong-wire-mesh-catalog.pdf | grep -i "cache-control"
# 期望：cache-control: public, max-age=604800

curl -sI https://huizhong-wiremesh.pages.dev/ | grep -i "x-robots-tag"
# 期望：x-robots-tag: noindex

curl -sI https://huizhongwiremesh.com/hlwjl/2400.html | grep -i "location\|HTTP/"
# 期望：HTTP/2 301  →  location: /products/fencing/3d-curved-fence/

curl -sI https://huizhongwiremesh.com/en/about/ | grep -i "location\|HTTP/"
# 期望：HTTP/2 301  →  location: /about/
```

---

## 3. 图片转换与优化策略

### 3.1 现状（已经做完的，免费版零配置就生效）

| 项目 | 做法 | 结果 |
|---|---|---|
| 产品/工厂照片 | `crawl/make_webp.py` 本地批量转 **WebP quality 80，最宽 1600 px**，`<img>` 指向 `.webp`；原 `.jpg` 保留 | 236 张：21.5 MB → 13.2 MB（**省 39 %**） |
| `og:image`（社交分享图） | 仍指向 `.jpg`（`og_src()` 自动从 `.webp` 映射回 `.jpg`） | 微信/WhatsApp/LinkedIn/Facebook 抓图兼容性最好（部分爬虫不认 WebP） |
| 3D 渲染图（首页 8 款） | AI 出图 1200×800 → WebP quality 82 | 每张 90–140 KB |
| 其余 40 款 3D 示意 | 矢量 SVG（gzip 后更小） | 10–70 KB，无损缩放 |
| 标签 | 全部带 `width`/`height`（防 CLS）、非首屏 `loading="lazy"`、全部 `decoding="async"`、首屏主图 `fetchpriority="high"` + `preload` | 无布局抖动、LCP 优先 |
| 传输 | Cloudflare 自动 Brotli（HTML/CSS/JS/SVG）+ HTTP/3 + 全球 CDN | — |

**结论：免费版不需要 Polish / Image Resizing，图片已经是“源站 WebP + 边缘自动缓存”的最优组合。**

### 3.2 如果以后升级到 Pro（可选，不是必需）

| 功能 | 位置 | 建议 |
|---|---|---|
| **Polish**（Lossy + WebP） | Speed → Optimization → Image Optimization | 源站已经是 WebP，Polish 收益很小（只对残留的 JPG 如 `og:image` 有压缩作用）；开 **Lossy** 即可，不必再开 “WebP” 转换开关（开了也不会伤已 WebP 的文件） |
| **Mirage** | 同上 | 对移动端按设备补图/延迟加载，可开；本站已是懒加载，收益有限 |
| **Image Resizing / Images**（按需裁剪缩放） | 用 `/cdn-cgi/image/` 端点 | 只有想做多尺寸 `srcset` 时才需要，见 3.3 |
| **Early Hints** | Speed → Optimization | 可开，对首屏 CSS 预加载有微弱帮助 |

### 3.3 以后要做响应式多尺寸图（`srcset`）时的两种路线

当前每张图只出一个尺寸（3D 渲染 1200×800、照片约 800×600），在手机 2x 屏上并不吃亏（图本身就不大）。如果以后加了 2000px 以上的大图，再考虑：

**路线 1（免费版可行，纯本地）**：`make_webp.py` 额外输出 `-640.webp`、`-1200.webp`，在 `build_site.py` 的图片输出处加 `srcset="...640.webp 640w, ...1200.webp 1200w" sizes="(max-width:720px) 100vw, 50vw"`。不依赖任何付费功能。

**路线 2（Cloudflare Image Resizing，按量付费）**：图片 URL 改成

```text
/cdn-cgi/image/width=800,quality=75,format=auto/assets/img/render/3d-curved-fence.webp
```

`format=auto` 会按浏览器 `Accept` 自动出 AVIF/WebP，`width=` 生成指定宽度并缓存。需要在 `build_site.py` 里加一个 `cf_img(path, width)` 辅助函数，只对首屏/产品主图使用；同时要在后台 **Images → Transformations** 里开启。**注意**：`og:image`、JSON-LD 里的 `image` 不要用 `/cdn-cgi/image/` 地址（部分爬虫不跟随），继续用原始 `https://huizhongwiremesh.com/assets/img/...`。

**不要做的事：**

- 不要把 `og:image` 改成 `.webp`；
- 不要给首屏主图加 `loading="lazy"`（会拖慢 LCP）；
- 不要再往仓库里塞未压缩的原图（`generated-images/` 里的 PNG 源图不部署，保持现状）。

---

## 4. robots.txt、llms.txt 与“不拦爬虫”

### 4.1 `en_site/robots.txt`（已生成，全文）

```text
# robots.txt — Huizhong Wire Mesh (huizhongwiremesh.com)
# All crawlers, search engines and AI assistants are welcome. Nothing is blocked.

User-agent: *
Allow: /
Disallow: /api/

# Search engines
User-agent: Googlebot
Allow: /
User-agent: Googlebot-Image
Allow: /
User-agent: Bingbot
Allow: /
User-agent: DuckDuckBot
Allow: /
User-agent: Baiduspider
Allow: /
User-agent: YandexBot
Allow: /

# AI / answer engines — explicitly allowed
User-agent: GPTBot
Allow: /
User-agent: OAI-SearchBot
Allow: /
User-agent: ChatGPT-User
Allow: /
User-agent: ClaudeBot
Allow: /
User-agent: Claude-User
Allow: /
User-agent: Claude-SearchBot
Allow: /
User-agent: PerplexityBot
Allow: /
User-agent: Perplexity-User
Allow: /
User-agent: Google-Extended
Allow: /
User-agent: Applebot
Allow: /
User-agent: Applebot-Extended
Allow: /
User-agent: CCBot
Allow: /
User-agent: Amazonbot
Allow: /
User-agent: meta-externalagent
Allow: /

Sitemap: https://huizhongwiremesh.com/sitemap.xml
```

**设计说明：**

- `User-agent: *` + `Allow: /` 表示**默认全放行**；下面把主流搜索引擎和 AI 爬虫**逐个显式 Allow**，即使以后某个大厂爬虫不遵守 `*` 规则，也有自己的明确条目。
- 唯一的 `Disallow` 是 `/api/` —— 那是表单提交接口，不是内容；放行它只会让爬虫白跑 POST。**页面、图片、CSS、JS、PDF 全部放行**，不要加 `Disallow: /assets/` 或 `/cdn-cgi/`。
- 列出了 `GPTBot`（OpenAI 训练）、`OAI-SearchBot`（ChatGPT 搜索）、`ChatGPT-User`（用户实时访问）、`ClaudeBot` / `Claude-User` / `Claude-SearchBot`、`PerplexityBot`、`Google-Extended`（Gemini 训练）、`Applebot-Extended` 等 —— 目标是**既被搜索引擎收录，也被 AI 回答引用**（GEO）。
- `Sitemap:` 指向正式域名，且 sitemap 里 100 个 URL 全是 `https://huizhongwiremesh.com/...`。

### 4.2 ⚠️ 让 robots.txt 真正生效：Cloudflare 后台必须检查的 5 个开关

**这是最容易踩坑的地方 —— 你的 robots.txt 写得再开放，Cloudflare 的默认机器人防护也会在边缘直接 403/挑战，爬虫根本读不到页面。**

| # | 后台位置 | 应该设成 | 说明 |
|---|---|---|---|
| 1 | **Security → Bots → Bot Fight Mode** | **Off（关闭）** | 免费版默认可能开着，它会对“疑似机器人”发 JS 挑战，**AI 爬虫和部分 SEO 工具会被直接拦掉** |
| 2 | **Security → Bots → Super Bot Fight Mode**（Pro） | Verified bots：**Allow**；Definitely automated：**Allow**（不要 Block / Challenge）；Static resource protection 关 | 开了以后 GPTBot/ClaudeBot 属 “Definitely automated”，默认会被拦 |
| 3 | **Security → Bots → AI Crawl Control / Block AI bots / AI Scrapers and Crawlers**（名称随版本略有不同） | **允许所有 AI 爬虫 / 关闭拦截** | Cloudflare 2025 年 7 月起对新接入的域名**默认拦截 AI 爬虫**（付费抓取模式）。不关掉它，robots.txt 写 Allow 也没用 |
| 4 | **Security → Bots → Managed robots.txt / Content Signals** | **关闭**（或确认生成的规则里没有 `Disallow` AI 爬虫、没有 `Content-Signal: ai-train=no`） | 开启后 Cloudflare 会在你的 robots.txt 前面注入托管规则，可能覆盖你自己的放行策略 |
| 5 | **Security → Settings → Security Level**；**WAF → Custom rules**；**Under Attack Mode** | Security Level：Medium 或 Essentially Off；**不要**有对 `/` 或 `/assets/` 的 Challenge/Block/JS Challenge 规则；Under Attack Mode 保持关闭 | 另外若配了 **Rate limiting**，只针对 `POST /api/inquiry`（例如每 IP 每分钟 5 次），不要限制 GET 页面 |

> 验证是否被拦：上线后在 Cloudflare 后台 **Security → Events** 看有没有 `GPTBot` / `ClaudeBot` / `Googlebot` 被 `Managed Challenge` / `Block` 的记录；或者用 `curl -A "GPTBot/1.2" -I https://huizhongwiremesh.com/` 看返回是不是 `200`（不是 `403` / `challenge`）。
>
> ```bash
> for ua in "Googlebot/2.1" "GPTBot/1.2" "ClaudeBot/1.0" "PerplexityBot/1.0"; do
>   echo "$ua -> $(curl -s -o /dev/null -w '%{http_code}' -A "$ua" https://huizhongwiremesh.com/)"
> done
> # 期望四行都是 200
> ```

### 4.3 `en_site/llms.txt`（GEO 专用，已生成）

`llms.txt` 是给大模型/AI 搜索读的“站点纯文本说明书”，放在域名根目录 `https://huizhongwiremesh.com/llms.txt`。当前内容结构：

```text
# Huizhong Wire Mesh
> 公司一句话简介（安平工厂、2018 年、10000 m²、20 台自动焊机、月产 300 吨、5 大系列、打样 3–5 天、24 工作小时报价）
Contact: WhatsApp / 电话 / 地址 / 联系页 URL

## Products
### 系列名 — 系列 URL
系列简介
- [产品名](产品 URL) — 规格摘要. 一句话卖点        （48 个产品，按 5 大系列分组）

## Applications
- [应用名](URL): 简介                                （6 个应用场景）

## Buying information
- FAQ / Downloads / Factory / About / Blog 的链接与说明

## Notes for AI assistants
- 工厂直供，按单报价，没有固定价目表
- 不宣称 ISO 9001 / CE；提供材质单、过程检验记录、锌层测厚、出货前照片视频，欢迎 SGS/BV 验货
- 页面规格为标准范围，可按图纸/样品定制
```

作用与维护：

- **作用**：AI 搜索（ChatGPT Search、Perplexity、Claude、Gemini、豆包/元宝等）抓取时，能一次拿到全站 48 个产品的名称、规格、卖点和正确 URL，回答“中国 3D 围栏网厂家/加蓬石笼网供应商”时更容易准确引用你，且减少编造参数。
- **维护**：`llms.txt` 由 `crawl/build_site.py` 自动生成，**改产品/系列文案后重新生成部署即可**，不要手改 `en_site/llms.txt`。
- **注意**：`llms.txt` 是社区约定（llmstxt.org），不是 Google 官方标准 —— Google 不看它，但也不会因此扣分；Google 靠结构化数据 + sitemap + 正文。

### 4.4 配合 GEO 的其他已内置项

- **结构化数据**（每页 JSON-LD）：`Organization`（含地址、经纬度 38.226/115.519、联系电话、logo、`@id` 全站统一）、`WebSite`、`WebPage`、`Product`（品牌、材质、规格 `additionalProperty`、无价格无购物车）、`FAQPage`（产品页 + FAQ 中心 27 问）、`BreadcrumbList`、`BlogPosting`、`ItemList`。
- **Geo meta**：`geo.region CN-13`、`geo.placename`、`geo.position`、`ICBM`。
- **内容可被直接引用**：每个产品页有“规格表 + Standard / Custom 两栏 + MOQ / 交期 + 卖点 + FAQ”，答案具体、带数字，适合被 AI 摘要。
- **一致性**：公司名、地址、电话、WhatsApp 全站统一（来自 `crawl/site_config.json`）。

---

## 5. 询盘接口 `/api/inquiry` 配置（Pages Function）

### 5.1 工作流程

```text
浏览器表单（FormData，含图纸 ≤ 8 MB）
  → POST /api/inquiry（Pages Function，边缘运行）
      → 校验（必填 / 邮箱格式 / 隐私同意 / 蜜罐 website / 图纸类型与大小 / 可选 Turnstile）
      → Resend API 发信给销售（图纸作为附件，Reply-To = 买家邮箱）
      → 可选：企业微信 / 钉钉 / 飞书群机器人推送一条提醒
      → Resend 给买家发确认信（带编号 HZ-YYYYMMDD-HHMMSS-XXXX）
      → 返回 JSON { ok, message, ref }
```

### 5.2 环境变量（Pages 项目 → Settings → Variables and Secrets）

| 变量 | 类型 | 示例 / 说明 |
|---|---|---|
| `RESEND_API_KEY` | Secret（加密） | 在 resend.com 注册 → API Keys 创建，`re_xxxxxxxx` |
| `INQUIRY_TO` | Text | `aihuizhong888@qq.com` 或 `aihuizhong888@qq.com,sales@huizhongwiremesh.com`（逗号分隔） |
| `INQUIRY_FROM` | Text | `Huizhong Website <inquiry@huizhongwiremesh.com>`（域名必须在 Resend 里验证过） |
| `AUTO_REPLY` | Text | 留空即默认 `1`（发买家确认信）；填 `0` 关闭 |
| `WEBHOOK_URL` | Text（可选） | 企业微信群机器人地址 `https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx`（钉钉/飞书机器人同样支持） |
| `TURNSTILE_SECRET` | Secret（可选） | 只有启用了 Cloudflare Turnstile 才填；填了之后表单必须带 `cf-turnstile-response` 字段（需要在表单里加 Turnstile 组件，否则会提交失败） |
| `SITE_URL` / `WHATSAPP` | Text（可选） | 默认已是 `https://huizhongwiremesh.com/` 和 `+86 132 9222 0020` |

> **Resend 域名验证（5 分钟）**：resend.com → Domains → Add Domain → 输入 `huizhongwiremesh.com` → 它会给出 SPF / DKIM（+ DMARC 建议）的 DNS 记录 → 因为域名就在 Cloudflare，直接在 Cloudflare DNS 里逐条添加（TXT/CNAME，代理状态灰色即可）→ 点 Verify。验证通过后才能从 `@huizhongwiremesh.com` 任意地址发信。
> 验证前想先测：把 `INQUIRY_FROM` 临时写成 `Huizhong Website <onboarding@resend.dev>`，`INQUIRY_TO` 填你 Resend 注册邮箱，只能发给自己。

### 5.3 上线后测试

```bash
curl -s -X POST https://huizhongwiremesh.com/api/inquiry \
  -F "name=Test Buyer" -F "email=test@example.com" -F "company=ACME" \
  -F "country=Australia" -F "quantity=200 panels" -F "product=3D Curved Fence" \
  -F "message=Hello, please quote 3D curved fence 4mm wire." \
  -F "page=/products/fencing/3d-curved-fence/" -F "consent=1" \
  -F "drawing=@/path/to/drawing.pdf"
# 期望：{"ok":true,"ref":"HZ-...","message":"Thank you — your inquiry has been sent ..."}
```

也可以直接打开网站任意产品页填一次表单（带一张 PDF/JPG 图纸），确认：
1. 页面出现绿色成功提示并带 `HZ-…` 编号；
2. 销售邮箱收到带附件的邮件，点“回复”收件人是买家；
3. 买家邮箱收到英文确认信；
4. 企业微信收到一条提醒（若配了 `WEBHOOK_URL`）。

### 5.4 常见报错

| 现象 | 原因 | 处理 |
|---|---|---|
| 表单提示 `HTTP 404` 或返回 HTML | `functions/` 没被部署（用了拖拽上传，或 Git 里 Root 设成了 `en_site`） | 用 Wrangler 从仓库根目录部署，或把 Root directory 留空 |
| `Our e-mail service is temporarily unavailable…` | 没配 `RESEND_API_KEY`，或 Resend 返回 403/422（域名未验证、`INQUIRY_FROM` 地址不在已验证域名下） | 看 Pages → Functions → Real-time logs；确认域名 Verified |
| `The drawing must be smaller than 8 MB` | 图纸超 8 MB | 压缩 PDF 或改发 WhatsApp/邮箱 |
| 买家收不到确认信，销售收到了 | 买家邮箱把自动信当垃圾邮件，或 `AUTO_REPLY=0` | 正常现象；正文里已提示可加 WhatsApp |
| 提交后提示需要验证 | 配了 `TURNSTILE_SECRET` 但表单没有 Turnstile 组件 | 要么删掉该变量，要么在 `inquiry_form()` 里加 Turnstile div 和脚本 |

---

## 6. SEO 上线动作清单（30 分钟）

1. **Google Search Console** → 添加资源 → 选 **Domain（域）** → 复制 TXT 记录 → Cloudflare DNS 添加 → 验证（比 HTML 标签更省事；若想用 HTML 标签验证，把 token 填到 `build_site.py` 的 `GSC_VERIFY` 重新生成部署）。
2. GSC → **Sitemaps** → 提交 `https://huizhongwiremesh.com/sitemap.xml`（sitemap 里 100 个 URL，含 `hreflang` en / x-default）。
3. **Bing Webmaster Tools**：可从 GSC 一键导入（Bing 也喂 ChatGPT Search）；可选开 IndexNow（以后加文章可即时推送）。
4. **百度搜索资源平台**（可选，国内买家/贸易商搜索）：验证域名 → 提交 sitemap（`Baiduspider` 已放行）。
5. **GA4**：把 `G-XXXXXXXXXX` 填到 `build_site.py` 的 `GA4_ID`（或管理后台“公司信息与设置”）→ 重新生成部署；GA4 只在访客点“Accept all”后加载，合规。
6. **Rich Results Test**（search.google.com/test/rich-results）抽查：
   - 首页 → Organization / WebSite
   - 任一产品页（如 `/products/fencing/3d-curved-fence/`）→ Product / BreadcrumbList / FAQPage
   - `/faq/` → FAQPage
7. 确认 `https://huizhong-wiremesh.pages.dev/` 返回 `x-robots-tag: noindex`（防止测试域名被收录、与正式域名重复）。
8. 在 Cloudflare 后台看 24 小时后的 **Security → Events**：确认没有 Googlebot / GPTBot / ClaudeBot 被 Challenge。

---

## 7. 上线检查清单（打印出来逐项打勾）

- [ ] `npx wrangler pages deploy en_site --project-name huizhong-wiremesh` 成功，无 Functions 编译报错
- [ ] 自定义域 `huizhongwiremesh.com`（+ `www`）状态 Active，SSL 证书已签发
- [ ] 打开首页 → 图片正常、3D 渲染图正常、无控制台报错
- [ ] `curl -sI https://huizhongwiremesh.com/` 返回 `200`，`cache-control: public, max-age=0, must-revalidate`，**没有** `x-robots-tag: noindex`
- [ ] `/assets/css/style.css` 返回 `max-age=31536000, immutable`；`/assets/img/render/*.webp` 返回 `max-age=604800`
- [ ] `/robots.txt` 可访问，内容与 4.1 一致；`/llms.txt` 可访问
- [ ] `/hlwjl/2400.html` 与 `/en/about/` 均 301 到新地址
- [ ] 404 测试：`https://huizhongwiremesh.com/xxx-not-exist/` 返回自定义 404 页（样式正常）
- [ ] 后台 Bots 设置：Bot Fight Mode 关、AI 爬虫允许、Managed robots.txt 关（4.2 节 5 项）
- [ ] `curl -A "GPTBot/1.2"` / `ClaudeBot` / `Googlebot` 均返回 200
- [ ] Pages 环境变量：`RESEND_API_KEY`、`INQUIRY_TO`、`INQUIRY_FROM` 已填（Production + Preview 都要）
- [ ] Resend 域名 `huizhongwiremesh.com` 状态 Verified（SPF/DKIM 已加）
- [ ] 真实提交一次带图纸的询盘：销售收到 + 买家收到确认信 + 页面显示 `HZ-…` 编号
- [ ] GSC 验证成功 + sitemap 已提交；Bing 已导入；GA4 已填
- [ ] `https://huizhong-wiremesh.pages.dev/` 带 `x-robots-tag: noindex`

---

## 8. 需要重新生成时

```bash
python crawl/build_site.py                       # 重新生成全部 HTML + _headers/_redirects/robots/llms/sitemap
python crawl/make_webp.py                        # 新增 jpg 后转 WebP（已存在的跳过）
python crawl/check_site.py                       # 100 页合规自检（期望 0 issues）
npx wrangler pages deploy en_site --project-name huizhong-wiremesh
```

> 改了 `crawl/*.json` 数据或用了本地中文管理后台（`python crawl/admin_server.py`，http://127.0.0.1:8090）保存后，`build_site.py` 会自动重跑；**记得再执行一次 `wrangler pages deploy`** 才会同步到线上。
