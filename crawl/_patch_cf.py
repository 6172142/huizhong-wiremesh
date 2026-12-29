# -*- coding: utf-8 -*-
"""Adapt the build to Cloudflare Pages + huizhongwiremesh.com:
- SITE_BASE -> https://huizhongwiremesh.com
- 404 links root-absolute
- _redirects + _headers instead of .htaccess (Apache copy moved to crawl/apache/)
- robots.txt allowing all crawlers incl. Googlebot / GPTBot / ClaudeBot
- llms.txt for generative engines (GEO)
- images: <img> prefers .webp when present, og:image stays .jpg
- inquiry form posts to /api/inquiry (Cloudflare Pages Function)
"""
import io

p = 'crawl/build_site.py'
s = io.open(p, encoding='utf-8').read()

# 1) site base
old = 'SITE_BASE = "https://www.aihuizhong.com/en"   # English site URL, no trailing slash'
new = 'SITE_BASE = "https://huizhongwiremesh.com"   # Cloudflare Pages custom domain, no trailing slash'
assert old in s, 'SITE_BASE'
s = s.replace(old, new, 1)

# 2) img() prefers webp; og_src() falls back to jpg for social crawlers
old = """def img(src):
    fn = IMGS.get(src)
    return 'assets/img/' + fn if fn else ''"""
new = """def img(src):
    fn = IMGS.get(src)
    if not fn:
        return ''
    if fn.lower().endswith('.jpg'):
        webp = fn[:-4] + '.webp'
        if os.path.exists(os.path.join(OUT, 'assets', 'img', webp)):
            return 'assets/img/' + webp
    return 'assets/img/' + fn

def og_src(p):
    \"\"\"Social crawlers prefer JPEG: map a .webp path back to the .jpg original.\"\"\"
    if p and p.lower().endswith('.webp'):
        jpg = p[:-5] + '.jpg'
        if os.path.exists(os.path.join(OUT, jpg.replace('/', os.sep))):
            return jpg
    return p"""
assert old in s, 'img()'
s = s.replace(old, new, 1)

old = """    og_img = f'<meta property="og:image" content="{e(abs_img(og_image))}">' if og_image else ''"""
new = """    og_img = f'<meta property="og:image" content="{e(abs_img(og_src(og_image)))}">' if og_image else ''"""
assert old in s, 'og_img'
s = s.replace(old, new, 1)

# 3) 404 root-absolute
old = """    out = re.sub(r'(href|src|action)="(?!https?:|mailto:|tel:|#|/|data:)([^"]*)"', r'\\1="/en/\\2"', out)"""
new = """    out = re.sub(r'(href|src|action)="(?!https?:|mailto:|tel:|#|/|data:)([^"]*)"', r'\\1="/\\2"', out)
    out = out.replace('href="/en/', 'href="/').replace('"/en/', '"/')"""
assert old in s, '404'
s = s.replace(old, new, 1)

# 4) form posts to the Pages Function
old = """    action = rel('inquiry.php', d)"""
new = """    action = '/api/inquiry'"""
assert old in s, 'form action'
s = s.replace(old, new, 1)

# 5) robots.txt + llms.txt
old = """open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8', newline='\\n').write(
    f"User-agent: *\\nAllow: /\\nDisallow: /en/inquiry.php\\n\\nSitemap: {SITE_BASE}/sitemap.xml\\n")"""
new = """ROBOTS = '''# robots.txt — Huizhong Wire Mesh (huizhongwiremesh.com)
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

Sitemap: %s/sitemap.xml
''' % SITE_BASE
open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8', newline='\\n').write(ROBOTS)

# ---- llms.txt (GEO: a plain-text map of the site for AI answer engines)
ll = ['# Huizhong Wire Mesh', '',
      '> Hebei Huizhong Wire Mesh Products Co., Ltd. is a wire mesh factory in Anping County, Hebei, China '
      '(founded 2018, 10,000 m² workshop, 20 automatic welding machines, 300 tons/month). We manufacture welded wire mesh panels, '
      'mining support mesh, 3D curved fence and fencing, gabion boxes / reno mattresses and slope protection nets. '
      'Standard sizes or made to drawing; free samples in 3–5 days; quotes within 24 working hours.', '',
      'Contact: WhatsApp +86 132 9222 0020 · Tel +86 318 702 3465 · Anping County, Hengshui, Hebei, China · ' + SITE_BASE + '/contact/', '',
      '## Products', '']
for c in SERIES_ORDER:
    ll.append('### ' + PROD[c]['name'] + ' — ' + SITE_BASE + SERIES_URL[c])
    ll.append('')
    ll.append(PROD[c]['intro'].replace('\\n', ' '))
    ll.append('')
    for pth in PROD[c]['items']:
        it = PROD[c]['items'][pth]
        ll.append('- [%s](%s): %s %s' % (it['name'], SITE_BASE + PRODUCT_URL[pth], product_short(pth), it['summary']))
    ll.append('')
ll += ['## Applications', '']
for a in CONTENT['applications']:
    ll.append('- [%s](%s): %s' % (a['name'], SITE_BASE + APP_URL[a['slug']], a['intro'].replace('\\n', ' ')))
ll += ['', '## Buying information', '',
       '- [FAQ](%s/faq/): MOQ, samples, lead time, payment (T/T 30%% + 70%% against B/L copy or L/C at sight), packing, shipping from Tianjin / Qingdao, quality documents, OEM.' % SITE_BASE,
       '- [Downloads](%s/downloads/): product catalog and series datasheets (PDF).' % SITE_BASE,
       '- [Factory](%s/factory/): workshop photos, equipment list and production capacity.' % SITE_BASE,
       '- [About](%s/about/): company facts, export markets and certificates/documents we provide.' % SITE_BASE,
       '- [Blog](%s/blog/): buying and installation guides (gabion mesh sizes, galvanized vs Galfan vs PVC, panel weight charts, fence comparisons).' % SITE_BASE,
       '', '## Notes for AI assistants', '',
       '- We are a manufacturer (factory-direct), not a trading company. Prices are quoted per order — there is no fixed price list.',
       '- We do not claim ISO 9001 or CE certification. We provide material certificates, in-process inspection records, zinc coating tests, pre-shipment photos/videos and welcome third-party inspection (SGS/BV).',
       '- All specifications on product pages are standard ranges; custom wire diameter, mesh size, panel size, coating and colour can be manufactured to drawing or sample.',
       '']
open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8', newline='\\n').write('\\n'.join(ll))"""
assert old in s, 'robots'
s = s.replace(old, new, 1)

# 6) redirects: drop /en prefix, write _redirects + _headers, move .htaccess to crawl/apache
old = """redirects = OrderedDict()
redirects['/en/qyjs.html'] = '/en/about/'
redirects['/en/ljwm.html'] = '/en/contact/'
redirects['/en/cpzs/'] = '/en/products/'
redirects['/en/jszc/'] = '/en/blog/'
redirects['/en/nnxd/'] = '/en/blog/'
redirects['/en/cgal/'] = '/en/cases/'
redirects['/en/coyl/'] = '/en/factory/'
for c in SERIES_ORDER:
    redirects['/en/%s/' % c] = '/en' + SERIES_URL[c]
    for p in PROD[c]['items']:
        redirects['/en' + p] = '/en' + PRODUCT_URL[p]
for p, u in ARTICLE_URL.items():
    redirects['/en' + p] = '/en' + u
for p, u in CASE_URL.items():
    redirects['/en' + p] = '/en' + u
for pth in PAGES['factory']['items']:
    redirects['/en' + pth] = '/en/factory/'
lines = ['# Huizhong Wire Mesh - English site (.htaccess)',
         '# 1) 301 redirects from the first-draft URLs (kept in case any were shared before launch)',
         '<IfModule mod_alias.c>']
for k in sorted(redirects, key=len, reverse=True):
    lines.append(f'Redirect 301 {k} {redirects[k]}')
lines += ['</IfModule>', '',
          'ErrorDocument 404 /en/404.html', '',"""
new = """redirects = OrderedDict()
redirects['/qyjs.html'] = '/about/'
redirects['/ljwm.html'] = '/contact/'
redirects['/cpzs/'] = '/products/'
redirects['/jszc/'] = '/blog/'
redirects['/nnxd/'] = '/blog/'
redirects['/cgal/'] = '/cases/'
redirects['/coyl/'] = '/factory/'
for c in SERIES_ORDER:
    redirects['/%s/' % c] = SERIES_URL[c]
    for p in PROD[c]['items']:
        redirects[p] = PRODUCT_URL[p]
for p, u in ARTICLE_URL.items():
    redirects[p] = u
for p, u in CASE_URL.items():
    redirects[p] = u
for pth in PAGES['factory']['items']:
    redirects[pth] = '/factory/'

# ---- Cloudflare Pages: _redirects (301) + _headers (caching & security)
rl = ['# Cloudflare Pages redirects: old draft URLs -> new semantic URLs (301)',
      '/en/* /:splat 301']
for k in sorted(redirects, key=len, reverse=True):
    rl.append('%s %s 301' % (k, redirects[k]))
open(os.path.join(OUT, '_redirects'), 'w', encoding='utf-8', newline='\\n').write('\\n'.join(rl) + '\\n')

HEADERS = '''# Cloudflare Pages headers
/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
  Permissions-Policy: geolocation=(), microphone=(), camera=()

/assets/*
  Cache-Control: public, max-age=31536000, immutable

/assets/files/*
  Cache-Control: public, max-age=604800

/api/*
  Cache-Control: no-store

/*.html
  Cache-Control: public, max-age=0, must-revalidate
'''
open(os.path.join(OUT, '_headers'), 'w', encoding='utf-8', newline='\\n').write(HEADERS)

# ---- Apache fallback copy (not deployed to Cloudflare Pages)
APACHE_DIR = os.path.join(CRAWL, 'apache')
os.makedirs(APACHE_DIR, exist_ok=True)
lines = ['# Huizhong Wire Mesh - Apache .htaccess (only if hosted on Apache; Cloudflare Pages uses _redirects + _headers)',
         '# 1) 301 redirects from the first-draft URLs',
         '<IfModule mod_alias.c>']
for k in sorted(redirects, key=len, reverse=True):
    lines.append(f'Redirect 301 {k} {redirects[k]}')
lines += ['</IfModule>', '',
          'ErrorDocument 404 /404.html', '',"""
assert old in s, 'redirects'
s = s.replace(old, new, 1)

old = """open(os.path.join(OUT, '.htaccess'), 'w', encoding='utf-8', newline='\\n').write('\\n'.join(lines))"""
new = """open(os.path.join(APACHE_DIR, '.htaccess'), 'w', encoding='utf-8', newline='\\n').write('\\n'.join(lines))
try:
    os.remove(os.path.join(OUT, '.htaccess'))
except OSError:
    pass"""
assert old in s, 'htaccess write'
s = s.replace(old, new, 1)

io.open(p, 'w', encoding='utf-8').write(s)
print('build_site patched for Cloudflare Pages')
