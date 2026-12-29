# Huizhong Wire Mesh — English B2B Website

Static English website for **Hebei Huizhong Wire Mesh Products Co., Ltd.** (Anping County, Hebei, China) —
wire mesh manufacturer: welded wire mesh panels, mining support mesh, 3D curved fence & fencing, gabion boxes / reno mattresses, slope protection nets.

- Production domain (canonical): **https://huizhongwiremesh.com**
- GitHub Pages mirror: **https://6172142.github.io/huizhong-wiremesh/** (built from the `gh-pages` branch)
- Cloudflare Pages (with working inquiry form): `en_site/` + `functions/api/inquiry.js`

## Repository layout

| Path | What it is |
|---|---|
| `en_site/` | The generated static site (101 HTML pages, WebP images, 3D renders, PDFs, `robots.txt`, `llms.txt`, `sitemap.xml`, `_headers`, `_redirects`) |
| `functions/api/inquiry.js` | Cloudflare Pages Function `POST /api/inquiry` — inquiry form handler (validation, drawing upload ≤ 8 MB, Resend e-mail with attachment, WeCom/DingTalk/Feishu webhook, buyer auto-reply) |
| `crawl/build_site.py` | Generator: reads `crawl/*.json` and writes `en_site/` |
| `crawl/make_renders.py`, `make_webp.py`, `make_pdfs.py` | 3D vector illustrations, WebP conversion, PDF catalogue & datasheets |
| `crawl/check_site.py` | SEO / GEO / JSON-LD / form compliance audit of all 100 pages |
| `crawl/admin_server.py` | Local Chinese admin panel (127.0.0.1:8090) for editing content |
| `crawl/cloudflare/cloudflare-pages-配置.md` | Cloudflare cache rules, image strategy, robots.txt, crawler allow-list, env vars |
| `上线部署清单.md`, `英文站说明.md` | Deployment checklist and full site manual (Chinese) |

## Rebuild the site

```bash
python crawl/build_site.py     # regenerate en_site/
python crawl/check_site.py     # audit (expects 0 issues)
```

## Deploy

**GitHub Pages** — the `gh-pages` branch holds the contents of `en_site/` at its root
(`.nojekyll` included; `404.html` adapts its base path on `*.github.io`).

```bash
git push origin main
git subtree split --prefix en_site -b gh-pages-tmp && git push -f origin gh-pages-tmp:gh-pages
```

**Cloudflare Pages** — run from the repository root so `functions/` is picked up:

```bash
npx wrangler pages deploy en_site --project-name huizhong-wiremesh
```

> The inquiry form only sends e-mail where `/api/inquiry` is deployed (Cloudflare Pages). On GitHub Pages the form shows a friendly message with the WhatsApp fallback.

## SEO / GEO built in

- JSON-LD on every page: Organization, WebSite, WebPage, Product, BreadcrumbList, FAQPage, BlogPosting, ItemList, ImageObject
- `hreflang` en / x-default, canonical URLs, Open Graph + Twitter cards (JPEG `og:image`)
- `robots.txt` explicitly allows search engines and AI crawlers (Googlebot, Bingbot, GPTBot, ClaudeBot, PerplexityBot …)
- `llms.txt` — plain-text site map for AI answer engines
- 100 URLs in `sitemap.xml`, geo meta tags, WebP images with width/height, lazy loading

## Contact

- WhatsApp / Tel: +86 132 9222 0020 · +86 318 702 3465
- E-mail: aihuizhong888@qq.com
- Address: 500 m northeast of Taicheng Village, Anping County, Hengshui, Hebei, China
