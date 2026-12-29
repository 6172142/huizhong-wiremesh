# -*- coding: utf-8 -*-
"""Build the English static site (v2) for Huizhong Wire Mesh.

Run:  python crawl/build_site.py
Reads: crawl/extracted.json, images.json, en_products.json, en_articles.json,
       en_pages.json, en_specs.json, en_content.json
Writes: en_site/  (HTML, sitemap.xml, robots.txt, .htaccess, url-map.json)
"""
import json, os, re, html, shutil
from datetime import date
from collections import OrderedDict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, 'crawl')
OUT = os.path.join(ROOT, 'en_site')

# ============================================================ CONFIG (edit here)
SITE_BASE = "https://huizhongwiremesh.com"   # Cloudflare Pages custom domain, no trailing slash
ZH_BASE = "http://www.aihuizhong.com"         # Chinese site origin
HREFLANG_ZH = False   # False: standalone English domain -> hreflang en + x-default (self) only
BRAND = "Huizhong Wire Mesh"
COMPANY = "Hebei Huizhong Wire Mesh Products Co., Ltd."
BUILD_DATE = "2026-12-25"
ASSET_V = "20261229b"   # cache-busting query for style.css / main.js (bump when they change)

EMAIL = ""                    # e.g. "sales@aihuizhong.com" — leave empty until the mailbox is ready
WHATSAPP = "8613292220020"    # wa.me number, digits only
WHATSAPP_LABEL = "+86 132 9222 0020"
PHONE1 = "13292220020"
PHONE1_LABEL = "+86 132 9222 0020"
PHONE2 = "15614895552"
PHONE2_LABEL = "+86 156 1489 5552"
QQ = "139967575"
ADDRESS = "500 m northeast of Taicheng Village, Anping County, Hengshui City, Hebei Province, China"
ICP = "冀ICP备2020025734号-1"
GEO_LAT, GEO_LNG = 38.226, 115.519
GA4_ID = ""                   # e.g. "G-XXXXXXXXXX" — loaded only after cookie consent
GSC_VERIFY = ""               # Google Search Console verification token
SOCIAL = {"linkedin": "", "youtube": "", "facebook": ""}

# ---- overrides from crawl/site_config.json (editable in the admin panel)
_cfg_file = os.path.join(CRAWL, 'site_config.json')
if os.path.exists(_cfg_file):
    _cfg = json.load(open(_cfg_file, encoding='utf-8'))
    for _k in ('EMAIL', 'WHATSAPP', 'WHATSAPP_LABEL', 'PHONE1', 'PHONE1_LABEL', 'PHONE2', 'PHONE2_LABEL',
               'QQ', 'ADDRESS', 'ICP', 'GEO_LAT', 'GEO_LNG', 'GA4_ID', 'GSC_VERIFY', 'SOCIAL'):
        if _k in _cfg:
            globals()[_k] = _cfg[_k]

# ============================================================ DATA
ext = json.load(open(os.path.join(CRAWL, 'extracted.json'), encoding='utf-8'))
EXT = {r['path']: r for r in ext}
IMGS = json.load(open(os.path.join(CRAWL, 'images.json'), encoding='utf-8'))
PROD = json.load(open(os.path.join(CRAWL, 'en_products.json'), encoding='utf-8'))
ART = json.load(open(os.path.join(CRAWL, 'en_articles.json'), encoding='utf-8'))
PAGES = json.load(open(os.path.join(CRAWL, 'en_pages.json'), encoding='utf-8'))
SPECS = json.load(open(os.path.join(CRAWL, 'en_specs.json'), encoding='utf-8'))
CONTENT = json.load(open(os.path.join(CRAWL, 'en_content.json'), encoding='utf-8'))
UI = PAGES['ui']

SERIES_ORDER = ['wpjl', 'kycp', 'hlwjl', 'dlw', 'bpfhw']
SERIES_SLUG = {'wpjl': 'welded-wire-mesh-panels', 'kycp': 'mining-products', 'hlwjl': 'fencing',
               'dlw': 'gabion', 'bpfhw': 'slope-protection'}
SPEC_KEYS = ["Wire diameter", "Mesh opening", "Material", "Welding / weaving", "Surface finish", "Standard size", "Packing"]

def slugify(s):
    s = str(s).lower().replace('&', ' and ')
    s = re.sub(r"[^a-z0-9]+", "-", s).strip('-')
    return re.sub(r"-{2,}", "-", s)

# ---- URL maps (old zh path -> new English path)
SERIES_URL = {c: '/products/%s/' % SERIES_SLUG[c] for c in SERIES_ORDER}
PRODUCT_URL, PRODUCT_SLUG = {}, {}
for c in SERIES_ORDER:
    seen = set()
    for p, it in PROD[c]['items'].items():
        sl = slugify(it['name'])
        base, i = sl, 2
        while sl in seen:
            sl = '%s-%d' % (base, i); i += 1
        seen.add(sl)
        PRODUCT_SLUG[p] = sl
        PRODUCT_URL[p] = '/products/%s/%s/' % (SERIES_SLUG[c], sl)

APP_URL = {a['slug']: '/applications/%s/' % a['slug'] for a in CONTENT['applications']}
APP_BY_SLUG = {a['slug']: a for a in CONTENT['applications']}

CASE_URL, CASE_SLUG = {}, {}
for p, it in PAGES['cases']['items'].items():
    sl = slugify(it['name'])
    CASE_SLUG[p] = sl
    CASE_URL[p] = '/cases/%s/' % sl

# ---- unified article list (existing 14 + new 6 guides)
ART_PROD_DEFAULT = ['/wpjl/96.html', '/wpjl/102.html', '/wpjl/2371.html', '/wpjl/2372.html']
ART_PROD = {
    '/jszc/69.html': ['/hlwjl/2400.html', '/hlwjl/2397.html', '/hlwjl/2387.html'],
    '/jszc/68.html': ['/hlwjl/2400.html', '/hlwjl/2384.html', '/hlwjl/2396.html'],
    '/jszc/67.html': ['/hlwjl/2387.html', '/hlwjl/2393.html', '/hlwjl/2400.html'],
    '/nnxd/158.html': ['/kycp/2376.html', '/kycp/2378.html', '/kycp/2377.html', '/kycp/2383.html'],
}
ARTICLES = []       # list of dicts, sorted by date desc later
ARTICLE_URL = {}
for r in ext:
    if r['type'] != 'article':
        continue
    a = ART[r['path']]
    cat = r['cat']
    sl = slugify(a['title'])
    rec = {
        'slug': sl, 'url': '/blog/%s/' % sl, 'title': a['title'],
        'meta_title': '%s | %s' % (a['title'], BRAND),
        'meta_description': a['excerpt'],
        'date': r.get('date') or '', 'category': 'Company News' if cat == 'jszc' else 'Technical Guide',
        'excerpt': a['excerpt'], 'body': [{'p': a['body']}],
        'products': ART_PROD.get(r['path'], ART_PROD_DEFAULT),
        'image': (r['images'][0] if r.get('images') else None), 'zh': r['path'], 'source': 'zh',
    }
    ARTICLES.append(rec)
    ARTICLE_URL[r['path']] = rec['url']
for g in CONTENT['guides']:
    rec = dict(g)
    rec['url'] = '/blog/%s/' % g['slug']
    rec['zh'] = None
    rec['source'] = 'new'
    ARTICLES.append(rec)
ARTICLES.sort(key=lambda x: x['date'], reverse=True)
ART_BY_SLUG = {a['slug']: a for a in ARTICLES}

# ============================================================ HELPERS
def e(s):
    return html.escape(str(s), quote=True)

def img(src):
    fn = IMGS.get(src)
    if not fn:
        return ''
    if fn.lower().endswith('.jpg'):
        webp = fn[:-4] + '.webp'
        if os.path.exists(os.path.join(OUT, 'assets', 'img', webp)):
            return 'assets/img/' + webp
    return 'assets/img/' + fn

def og_src(p):
    """Social crawlers prefer JPEG: map a .webp path back to the .jpg original."""
    if p and p.lower().endswith('.webp'):
        jpg = p[:-5] + '.jpg'
        if os.path.exists(os.path.join(OUT, jpg.replace('/', os.sep))):
            return jpg
    return p

def out_rel(path):
    if path == '/':
        return 'index.html'
    if path.endswith('.html'):
        return path.lstrip('/')
    return path.strip('/') + '/index.html'

def depth_of(path):
    return out_rel(path).count('/')

def rel(target, depth):
    return '../' * depth + target

def link(path, depth):
    return rel(out_rel(path), depth)

def fmt_date(s):
    if not s:
        return ''
    try:
        y, m, dd = s.split('-')
        months = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
        return "%s %d, %s" % (months[int(m) - 1], int(dd), y)
    except Exception:
        return s

def merged_rows(path):
    cat = path.strip('/').split('/')[0]
    rows = OrderedDict()
    for k in SPEC_KEYS:
        rows[k] = SPECS['series'][cat]['rows'][k]
    rows.update(SPECS['products'][path].get('rows', {}))
    return rows

def product_short(path):
    cat = path.strip('/').split('/')[0]
    return SPECS['products'][path].get('short') or SPECS['series'][cat]['short']

def abs_img(p):
    """p: 'assets/img/x.jpg' -> absolute URL"""
    return SITE_BASE + '/' + p.lstrip('/') if p else ''

def org_ld():
    o = {
        "@context": "https://schema.org", "@type": "Organization", "@id": SITE_BASE + "/#organization",
        "name": COMPANY, "alternateName": BRAND, "url": SITE_BASE + "/",
        "logo": {"@type": "ImageObject", "url": SITE_BASE + "/assets/img/logo.png", "width": 512, "height": 512},
        "image": SITE_BASE + "/assets/img/logo.png",
        "description": "Wire mesh manufacturer in Anping County, Hebei, China producing welded wire mesh panels, mining support mesh, fencing, gabion and slope protection nets.",
        "telephone": "+86-132-9222-0020", "faxNumber": None,
        "address": {"@type": "PostalAddress", "streetAddress": "500 m northeast of Taicheng Village, Anping County",
                    "addressLocality": "Hengshui", "addressRegion": "Hebei", "postalCode": "053600", "addressCountry": "CN"},
        "geo": {"@type": "GeoCoordinates", "latitude": GEO_LAT, "longitude": GEO_LNG},
        "areaServed": ["North America", "Europe", "Middle East", "Southeast Asia", "South America", "Africa", "Oceania"],
        "contactPoint": [{"@type": "ContactPoint", "contactType": "sales", "telephone": "+86-132-9222-0020",
                          "availableLanguage": ["English", "Chinese"], "areaServed": "Worldwide"}],
    }
    o.pop("faxNumber", None)
    if EMAIL:
        o["email"] = EMAIL
        o["contactPoint"][0]["email"] = EMAIL
    same = [v for v in SOCIAL.values() if v]
    if same:
        o["sameAs"] = same
    return o

def website_ld():
    return {"@context": "https://schema.org", "@type": "WebSite", "@id": SITE_BASE + "/#website",
            "name": BRAND, "url": SITE_BASE + "/", "inLanguage": "en",
            "publisher": {"@id": SITE_BASE + "/#organization"}}

def breadcrumb_ld(items, path):
    lst = []
    for i, (label, pth) in enumerate(items, 1):
        url = SITE_BASE + pth if pth else SITE_BASE + path
        lst.append({"@type": "ListItem", "position": i, "name": label, "item": url})
    return {"@context": "https://schema.org", "@type": "BreadcrumbList", "itemListElement": lst}

def jsonld(obj):
    return '<script type="application/ld+json">' + json.dumps(obj, ensure_ascii=False) + '</script>'

def seo_title(main, brand=BRAND, limit=65, hard=72):
    """Keep <title> short: 'main | brand' -> 'main | Huizhong' -> 'main' -> trimmed main."""
    main = re.sub(r'\s+', ' ', (main or '')).strip()
    for cand in (f"{main} | {brand}", f"{main} | Huizhong", main):
        if len(cand) <= limit:
            return cand
    if len(main) <= hard:
        return main
    cut = main[:hard - 1].rstrip()
    if ' ' in cut:
        cut = cut[:cut.rfind(' ')]
    return cut.rstrip(' ,;:—-') + '…'

# ============================================================ CHROME
def head(title, desc, path, og_type='website', extra='', noindex=False, zh=None, og_image=None, preload=None):
    d = depth_of(path)
    p = rel('', d)
    canonical = SITE_BASE + path
    robots = '<meta name="robots" content="noindex,follow">' if noindex else '<meta name="robots" content="index,follow,max-image-preview:large">'
    alt = ''
    if zh and HREFLANG_ZH:
        alt = (f'<link rel="alternate" hreflang="en" href="{e(canonical)}">\n'
               f'<link rel="alternate" hreflang="zh-CN" href="{e(ZH_BASE + zh)}">\n'
               f'<link rel="alternate" hreflang="x-default" href="{e(ZH_BASE + zh)}">')
    else:
        alt = (f'<link rel="alternate" hreflang="en" href="{e(canonical)}">\n'
               f'<link rel="alternate" hreflang="x-default" href="{e(canonical)}">')
    og_img = f'<meta property="og:image" content="{e(abs_img(og_src(og_image)))}">' if og_image else ''
    gsc = f'<meta name="google-site-verification" content="{e(GSC_VERIFY)}">' if GSC_VERIFY else ''
    pre = f'<link rel="preload" as="image" href="{e(preload)}" fetchpriority="high">' if preload else ''
    if ('"@type": "Organization", "@id": "%s/#organization"' % SITE_BASE) not in extra:
        extra = (extra + '\n' if extra else '') + jsonld(org_ld())
    return f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
{robots}
<link rel="canonical" href="{e(canonical)}">
{alt}
<meta property="og:type" content="{og_type}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:url" content="{e(canonical)}">
<meta property="og:site_name" content="{e(COMPANY)}">
<meta property="og:locale" content="en_US">
{og_img}
<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="#0e7c8a">
<script>document.documentElement.className="js";</script>
<meta name="geo.region" content="CN-13">
<meta name="geo.placename" content="Anping County, Hengshui, Hebei, China">
<meta name="geo.position" content="{GEO_LAT};{GEO_LNG}">
<meta name="ICBM" content="{GEO_LAT}, {GEO_LNG}">
{gsc}
<link rel="icon" href="{p}assets/img/favicon.svg" type="image/svg+xml">
<link rel="apple-touch-icon" href="{p}assets/img/logo.png">
<link rel="stylesheet" href="{p}assets/css/style.css?v={ASSET_V}">
{pre}
{extra}
</head>
<body data-root="{p}" data-ga4="{e(GA4_ID)}">
<a class="skip" href="#main">Skip to content</a>
'''

def header(path):
    d = depth_of(path)
    def u(x):
        return link(x, d)
    series_links = ''.join(
        f'<a href="{u(SERIES_URL[c])}"><span>{e(PROD[c]["name"])}</span><small>{len(PROD[c]["items"])} products</small></a>'
        for c in SERIES_ORDER)
    top_contact = f'<a href="mailto:{e(EMAIL)}" class="hide-sm">{e(EMAIL)}</a>' if EMAIL else ''
    return f'''<header class="site-header">
  <div class="topbar"><div class="container topbar-in">
    <span class="topbar-addr">Anping County, Hengshui, Hebei, China &middot; Hometown of Wire Mesh</span>
    <span class="topbar-links">
      <a href="https://wa.me/{WHATSAPP}?text={e("Hello Huizhong Wire Mesh, I would like a quotation.")}" target="_blank" rel="noopener">WhatsApp {e(WHATSAPP_LABEL)}</a>
      <a href="tel:+86{PHONE1}" class="hide-sm">Tel: {e(PHONE1_LABEL)}</a>
      {top_contact}
    </span>
  </div></div>
  <div class="container nav-row">
    <a class="brand" href="{u('/')}" aria-label="Huizhong Wire Mesh home">
      <span class="brand-mark">HZ</span>
      <span class="brand-name"><b>HUIZHONG</b><i>WIRE MESH</i></span>
    </a>
    <button class="nav-toggle" aria-label="Toggle menu" aria-expanded="false"><span></span><span></span><span></span></button>
    <nav class="main-nav" aria-label="Main">
      <div class="has-sub">
        <a href="{u('/products/')}">Products <svg width="10" height="6" viewBox="0 0 10 6" aria-hidden="true"><path d="M1 1l4 4 4-4" fill="none" stroke="currentColor" stroke-width="1.6"/></svg></a>
        <div class="submenu">
          {series_links}
          <a class="sub-all" href="{u('/products/')}"><span>All Products</span><small>48 products</small></a>
        </div>
      </div>
      <a href="{u('/applications/')}">Applications</a>
      <a href="{u('/cases/')}">Cases</a>
      <a href="{u('/factory/')}">Factory</a>
      <a href="{u('/blog/')}">Blog</a>
      <a href="{u('/about/')}">About</a>
      <a href="{u('/contact/')}">Contact</a>
    </nav>
    <a class="btn btn-primary btn-sm nav-cta" href="{u('/contact/')}#inquiry">Get a Quote</a>
  </div>
</header>
<main id="main">
'''

def footer(path):
    d = depth_of(path)
    def u(x):
        return link(x, d)
    series = ''.join(f'<li><a href="{u(SERIES_URL[c])}">{e(PROD[c]["name"])}</a></li>' for c in SERIES_ORDER)
    social = ''.join(f'<a href="{e(v)}" target="_blank" rel="noopener">{k.title()}</a>' for k, v in SOCIAL.items() if v)
    social_html = f'<div class="f-social">{social}</div>' if social else ''
    email_li = f'<li><span>Email</span><a href="mailto:{e(EMAIL)}">{e(EMAIL)}</a></li>' if EMAIL else ''
    wa_text = e("Hello Huizhong Wire Mesh, I would like a quotation.")
    cookie_link = u('/cookie-policy/')
    privacy_link = u('/privacy-policy/')
    return f'''</main>
<section class="cta-band">
  <div class="container cta-in">
    <div>
      <h2>Need a quotation or a custom size?</h2>
      <p>Send the product, wire diameter, mesh size, quantity and destination port. We reply with price and lead time within 24 working hours.</p>
    </div>
    <div class="cta-actions">
      <a class="btn btn-light" href="https://wa.me/{WHATSAPP}?text={wa_text}" target="_blank" rel="noopener">WhatsApp {e(WHATSAPP_LABEL)}</a>
      <a class="btn btn-outline-light" href="{u('/contact/')}#inquiry">Send an Inquiry</a>
    </div>
  </div>
</section>
<footer class="site-footer">
  <div class="container footer-grid">
    <div class="f-col f-brand">
      <a class="brand brand-light" href="{u('/')}"><span class="brand-mark">HZ</span><span class="brand-name"><b>HUIZHONG</b><i>WIRE MESH</i></span></a>
      <p>{e(UI['footer_about'])}</p>
      {social_html}
    </div>
    <div class="f-col">
      <h4>Products</h4>
      <ul>{series}<li><a href="{u('/products/')}">All Products</a></li><li><a href="{u('/applications/')}">By Application</a></li><li><a href="{u('/downloads/')}">Datasheets (PDF)</a></li></ul>
    </div>
    <div class="f-col">
      <h4>Company</h4>
      <ul>
        <li><a href="{u('/about/')}">About Us</a></li>
        <li><a href="{u('/cases/')}">Case Studies</a></li>
        <li><a href="{u('/factory/')}">Inside Our Factory</a></li>
        <li><a href="{u('/blog/')}">Blog &amp; Guides</a></li>
        <li><a href="{u('/faq/')}">FAQ</a></li>
        <li><a href="{u('/downloads/')}">Downloads</a></li>
        <li><a href="{u('/contact/')}">Contact Us</a></li>
      </ul>
    </div>
    <div class="f-col">
      <h4>Contact</h4>
      <ul class="f-contact">
        <li><span>WhatsApp / Sales</span><a href="https://wa.me/{WHATSAPP}?text={wa_text}" target="_blank" rel="noopener">{e(WHATSAPP_LABEL)}</a></li>
        <li><span>Sales &middot; Manager Wang</span><a href="tel:+86{PHONE2}">{e(PHONE2_LABEL)}</a></li>
        <li><span>QQ / WeChat</span>{e(QQ)}</li>
        {email_li}
        <li><span>Address</span>{e(ADDRESS)}</li>
      </ul>
    </div>
  </div>
  <div class="footer-bottom"><div class="container footer-bottom-in">
    <span>&copy; {BUILD_DATE[:4]} {e(COMPANY)} All rights reserved.</span>
    <span class="f-legal">ICP Filing No. {e(ICP)} &middot; <a href="{privacy_link}">Privacy Policy</a> &middot; <a href="{cookie_link}">Cookie Policy</a> &middot; <button type="button" class="linklike" data-cookie-settings>Cookie settings</button></span>
  </div></div>
</footer>
<div class="cookie-banner" id="cookieBanner" role="dialog" aria-live="polite" aria-label="Cookie consent" hidden>
  <div class="container cookie-in">
    <p><b>Cookies on this site.</b> Essential storage keeps this site working. With your consent we also use Google Analytics to see which pages are useful. Read our <a href="{privacy_link}">Privacy Policy</a> and <a href="{cookie_link}">Cookie Policy</a>.</p>
    <div class="cookie-actions">
      <button type="button" class="btn btn-sm btn-primary" data-consent="all">Accept all</button>
      <button type="button" class="btn btn-sm btn-ghost-dark" data-consent="essential">Essential only</button>
    </div>
  </div>
</div>
<div class="float-cta">
  <a class="wa-float" href="https://wa.me/{WHATSAPP}?text={wa_text}" target="_blank" rel="noopener" aria-label="Chat on WhatsApp">
    <svg width="22" height="22" viewBox="0 0 24 24" aria-hidden="true"><path fill="currentColor" d="M12 2a9.9 9.9 0 0 0-8.5 15L2 22l5.2-1.4A10 10 0 1 0 12 2Zm0 18a8 8 0 0 1-4.1-1.1l-.3-.2-3 .8.8-2.9-.2-.3A8 8 0 1 1 12 20Zm4.4-5.9c-.2-.1-1.4-.7-1.6-.8-.2-.1-.4-.1-.5.1l-.7.9c-.1.2-.3.2-.5.1a6.6 6.6 0 0 1-3.3-2.9c-.2-.4.2-.4.6-1.2.1-.1 0-.3 0-.4l-.7-1.7c-.2-.4-.4-.4-.5-.4h-.5a.9.9 0 0 0-.7.3 2.8 2.8 0 0 0-.9 2.1 4.9 4.9 0 0 0 1 2.6 11.2 11.2 0 0 0 4.3 3.8c1.6.6 2.2.7 3 .6a2.5 2.5 0 0 0 1.7-1.2 2 2 0 0 0 .1-1.2c0-.1-.2-.2-.4-.3Z"/></svg>
    <span>WhatsApp</span>
  </a>
</div>
<a class="to-top" href="#" aria-label="Back to top">&uarr;</a>
<script src="{rel('assets/js/main.js', d)}?v={ASSET_V}" defer></script>
</body>
</html>
'''

def crumbs(items, depth):
    parts = []
    for i, (label, path) in enumerate(items):
        if path and i < len(items) - 1:
            parts.append(f'<a href="{link(path, depth)}">{e(label)}</a>')
        else:
            parts.append(f'<span aria-current="page">{e(label)}</span>')
    return '<nav class="crumbs" aria-label="Breadcrumb">' + '<i>/</i>'.join(parts) + '</nav>'

def page_hero(title, sub, depth, crumb_items):
    return f'''<section class="page-hero">
  <div class="container">
    {crumbs(crumb_items, depth)}
    <h1>{e(title)}</h1>
    {f'<p class="page-hero-sub">{e(sub)}</p>' if sub else ''}
  </div>
</section>
'''

def prose(blocks):
    out = []
    for b in blocks:
        if 'h2' in b:
            out.append(f'<h2>{e(b["h2"])}</h2>')
        for p in b.get('p', []):
            out.append(f'<p>{e(p)}</p>')
        if 'ul' in b:
            out.append('<ul class="prose-list">' + ''.join(f'<li>{e(x)}</li>' for x in b['ul']) + '</ul>')
        if 'table' in b:
            t = b['table']
            out.append('<div class="table-wrap"><table class="spec-table"><thead><tr>'
                       + ''.join(f'<th>{e(h)}</th>' for h in t['head'])
                       + '</tr></thead><tbody>'
                       + ''.join('<tr>' + ''.join(f'<td>{e(c)}</td>' for c in row) + '</tr>' for row in t['rows'])
                       + '</tbody></table></div>')
    return '\n'.join(out)

def spec_table(rows, note=True):
    body = ''.join(f'<tr><th scope="row">{e(k)}</th><td>{e(v)}</td></tr>' for k, v in rows.items())
    n = '<p class="spec-note">Typical ranges shown for guidance. Final wire diameter, mesh opening, material and coating are confirmed against your drawing, sample or order specification.</p>' if note else ''
    return f'<div class="table-wrap"><table class="spec-table spec-kv"><tbody>{body}</tbody></table></div>{n}'

def faq_html(items):
    return '<div class="faq-list">' + ''.join(
        f'<details class="faq"><summary>{e(f["q"])}</summary><p>{e(f["a"])}</p></details>' for f in items) + '</div>'

def faq_ld(items):
    return {"@context": "https://schema.org", "@type": "FAQPage",
            "mainEntity": [{"@type": "Question", "name": f["q"], "acceptedAnswer": {"@type": "Answer", "text": f["a"]}} for f in items]}

def inquiry_form(path, product=""):
    d = depth_of(path)
    action = '/api/inquiry'
    privacy = link('/privacy-policy/', d)
    if product:
        prod_field = f'<label>Product of interest<input type="text" name="product" value="{e(product)}" readonly></label>'
    else:
        prod_field = '<label>Product / requirement<input type="text" name="product" placeholder="e.g. 3D curved fence, 4 mm wire, 50×200 mm" maxlength="160"></label>'
    return f'''<form class="inquiry-form" id="inquiry-form" action="{e(action)}" method="post" data-ajax>
  <input type="hidden" name="page" value="{e(path)}">
  <div class="form-row two">
    <label>Name <span class="req">*</span><input type="text" name="name" required autocomplete="name" maxlength="80"></label>
    <label>Email <span class="req">*</span><input type="email" name="email" required autocomplete="email" maxlength="120"></label>
  </div>
  <div class="form-row two">
    <label>Company<input type="text" name="company" autocomplete="organization" maxlength="120"></label>
    <label>Country<input type="text" name="country" autocomplete="country-name" maxlength="80"></label>
  </div>
  <div class="form-row two">
    <label>Phone / WhatsApp<input type="tel" name="phone" autocomplete="tel" maxlength="40"></label>
    <label>Quantity<input type="text" name="quantity" placeholder="e.g. 200 panels / 1 × 20GP" maxlength="80"></label>
  </div>
  <div class="form-row">{prod_field}</div>
  <div class="form-row">
    <label>Message <span class="req">*</span><textarea name="message" rows="4" required maxlength="3000" placeholder="Wire diameter, mesh size, panel size, finish, destination port…"></textarea></label>
  </div>
  <div class="form-row">
    <label>Drawing / reference photo <span class="opt">optional</span><input type="file" name="drawing" accept=".pdf,.jpg,.jpeg,.png,.webp,.dwg,.dxf,.zip" data-max="8388608"></label>
    <p class="form-note">Attach a drawing, sketch, spec sheet or site photo — PDF, JPG, PNG, WEBP, DWG, DXF or ZIP, max 8 MB.</p>
  </div>
  <label class="hp" aria-hidden="true">Website<input type="text" name="website" tabindex="-1" autocomplete="off"></label>
  <label class="consent"><input type="checkbox" name="consent" value="1" required> I agree to the <a href="{privacy}" target="_blank" rel="noopener">Privacy Policy</a> and consent to being contacted about this inquiry. <span class="req">*</span></label>
  <button class="btn btn-primary btn-block" type="submit">Send Inquiry</button>
  <p class="form-note">Reply within 24 working hours. Prefer chat? <a href="https://wa.me/{WHATSAPP}?text={e("Hello Huizhong Wire Mesh, I would like a quotation.")}" target="_blank" rel="noopener">WhatsApp {e(WHATSAPP_LABEL)}</a>.</p>
  <div class="form-status" role="status" aria-live="polite"></div>
</form>'''

def product_card(path, depth, lazy=True):
    it = PROD[path.strip('/').split('/')[0]]['items'][path]
    im = img(EXT[path]['images'][0])
    loading = ' loading="lazy"' if lazy else ''
    return f'''<article class="p-card">
  <a class="p-card-img" href="{link(PRODUCT_URL[path], depth)}"><img src="{rel(im, depth)}" alt="{e(it['name'])}" width="600" height="450"{loading}><span class="p-card-3d" title="3D view available on the product page">3D</span></a>
  <div class="p-card-body">
    <h3><a href="{link(PRODUCT_URL[path], depth)}">{e(it['name'])}</a></h3>
    <p class="p-card-spec">{e(product_short(path))}</p>
    <p>{e(it['summary'])}</p>
    <a class="p-card-link" href="{link(PRODUCT_URL[path], depth)}">View specifications <span>&rarr;</span></a>
  </div>
</article>'''

def article_card(a, depth):
    im = img(a['image']) if a.get('image') else ''
    thumb = f'<span class="a-card-img"><img src="{rel(im, depth)}" alt="{e(a["title"])}" loading="lazy"></span>' if im else ''
    return f'''<article class="a-card">{thumb}<div class="a-card-body"><span class="a-meta"><time datetime="{e(a['date'])}">{e(fmt_date(a['date']))}</time> &middot; {e(a['category'])}</span><h3><a href="{link(a['url'], depth)}">{e(a['title'])}</a></h3><p>{e(a['excerpt'])}</p><a class="p-card-link" href="{link(a['url'], depth)}">Read article <span>&rarr;</span></a></div></article>'''

def app_card(a, depth):
    im = img(EXT[a['image']]['images'][0])
    return f'''<a class="app-card" href="{link(APP_URL[a['slug']], depth)}">
  <span class="app-img"><img src="{rel(im, depth)}" alt="{e(a['name'])}" loading="lazy"></span>
  <span class="app-body"><b>{e(a['nav'])}</b><span>{e(a['intro'][:110])}…</span><i>View application &rarr;</i></span>
</a>'''

SM = []   # sitemap entries: dict(path, zh, pri, lastmod)

def write_page(path, content, zh=None, pri='0.7', lastmod=None, in_sitemap=True):
    fp = os.path.join(OUT, out_rel(path).replace('/', os.sep))
    os.makedirs(os.path.dirname(fp), exist_ok=True)
    content = re.sub(r'<img (?![^>]*\bdecoding=)', '<img decoding="async" ', content)
    with open(fp, 'w', encoding='utf-8', newline='\n') as f:
        f.write(content)
    if in_sitemap:
        SM.append({'path': path, 'zh': zh, 'pri': pri, 'lastmod': lastmod or BUILD_DATE})

# ============================================================ HOME
def render_img(path):
    slug = PRODUCT_SLUG[path]
    if os.path.exists(os.path.join(OUT, 'assets/img/render', slug + '.webp')):
        return 'assets/img/render/%s.webp' % slug
    return 'assets/img/render/%s.svg' % slug


def build_home():
    path = '/'
    d = 0
    h = CONTENT['home']
    hero_photo = img(EXT['/coyl/664.html']['images'][0])
    title = "Wire Mesh Manufacturer in Anping, China | Huizhong Wire Mesh"
    desc = "Factory-direct wire mesh manufacturer in Anping, China: welded panels, mining mesh, fencing, gabion and slope nets. Custom to drawing, free samples in 3–5 days."
    _all_faq = {x['q']: x for g in CONTENT['faq_center'] for x in g['items']}
    faq_home = [_all_faq[q] for q in h.get('faq_pick', []) if q in _all_faq] or [x for g in CONTENT['faq_center'] for x in g['items']][:6] or PAGES['faq']
    ld = [org_ld(), website_ld(),
          {"@context": "https://schema.org", "@type": "WebPage", "@id": SITE_BASE + "/#webpage", "url": SITE_BASE + "/",
           "name": title, "description": desc, "isPartOf": {"@id": SITE_BASE + "/#website"}, "about": {"@id": SITE_BASE + "/#organization"},
           "inLanguage": "en", "primaryImageOfPage": abs_img(hero_photo)},
          faq_ld(faq_home)]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh='/', og_image=hero_photo) + header(path)

    # ---------------------------------------------------------------- HERO (light premium)
    points = ''.join(f'<li>{e(x)}</li>' for x in h['hero_points'])
    stats = ''
    for st in h['stats']:
        m = re.match(r'^([\d,]+)(.*)$', st['num'])
        if m:
            raw = m.group(1).replace(',', '')
            stats += f'<div><dt data-count="{raw}" data-suffix="{e(m.group(2))}">{e(st["num"])}</dt><dd>{e(st["label"])}</dd></div>'
        else:
            stats += f'<div><dt>{e(st["num"])}</dt><dd>{e(st["label"])}</dd></div>'
    r1, r2, r3 = render_img('/hlwjl/2400.html'), render_img('/dlw/2409.html'), render_img('/wpjl/96.html')
    ticker_items = ['Welded Wire Mesh Panels', 'Mining Support Mesh', '3D Curved Fence', 'Gabion Boxes', 'Slope Protection Nets',
                    'Free Samples in 3–5 Days', '300 Tons / Month', 'Anping · Hebei · China']
    tick = ''.join(f'<span>{e(x)}</span><i></i>' for x in ticker_items) * 2
    out += f'''<section class="hero hero-light">
  <div class="hero-bg" aria-hidden="true"><span class="orb o1"></span><span class="orb o2"></span><span class="orb o3"></span><span class="hero-gridlines"></span></div>
  <div class="container hero-grid">
    <div class="hero-copy">
      <p class="kicker">{e(h['hero_kicker'])}</p>
      <h1>{e(h['hero_title'])}</h1>
      <p class="hero-text">{e(h['hero_text'])}</p>
      <ul class="hero-points">{points}</ul>
      <div class="hero-actions">
        <a class="btn btn-primary btn-lg" href="contact/#inquiry">{e(h['cta_primary'])}</a>
        <a class="btn btn-ghost-dark btn-lg" href="downloads/">{e(h['cta_secondary'])} &rarr;</a>
      </div>
      <div class="hero-trust">
        <span><b>Free samples</b> 3–5 days</span><span><b>24h</b> quotation</span><span><b>48</b> standard products</span><span><b>FOB / CIF</b> Tianjin · Qingdao</span>
      </div>
    </div>
    <div class="hero-visual" data-parallax>
      <span class="hv-glow" aria-hidden="true"></span>
      <figure class="hv-card hv-1" data-depth="10"><img src="{r1}" alt="3D render of a 3D curved wire mesh fence" width="800" height="600" fetchpriority="high"></figure>
      <figure class="hv-card hv-2" data-depth="20"><img src="{r2}" alt="3D render of a stone-filled gabion box" width="800" height="600" loading="lazy"></figure>
      <figure class="hv-card hv-3" data-depth="30"><img src="{r3}" alt="3D render of a welded wire mesh panel" width="800" height="600" loading="lazy"></figure>
      <div class="hv-chip chip-1"><b>300 t</b><span>per month</span></div>
      <div class="hv-chip chip-2"><b>20</b><span>welding machines</span></div>
      <div class="hv-chip chip-3"><b>Since 2018</b><span>Anping factory</span></div>
    </div>
  </div>
  <div class="container"><dl class="hero-stats">{stats}</dl></div>
  <div class="ticker" aria-hidden="true"><div class="ticker-track">{tick}</div></div>
</section>
'''
    # ---------------------------------------------------------------- promises
    _ico = {
        'sample': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 8l-9-5-9 5 9 5 9-5z"/><path d="M3 8v8l9 5 9-5V8"/><path d="M12 13v8"/></svg>',
        'quote': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12a8 8 0 0 1-8 8H5l-2 2V12a8 8 0 0 1 8-8h2a8 8 0 0 1 8 8z"/><path d="M8 11h8M8 15h5"/></svg>',
        'lead': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/></svg>',
        'moq': '<svg viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"><path d="M12 3l9 5-9 5-9-5 9-5z"/><path d="M3 13l9 5 9-5"/><path d="M3 17l9 5 9-5" opacity=".6"/></svg>',
    }
    pr = ''
    for i, p in enumerate(CONTENT['company']['promises']):
        pr += f'<div class="promise" data-reveal style="--d:{i*70}ms"><span class="promise-ico">{_ico.get(p["k"], "")}</span><h3>{e(p["title"])}</h3><p>{e(p["text"])}</p></div>'
    out += f'''<section class="promise-band"><div class="container"><div class="promise-grid">{pr}</div></div></section>
'''
    # ---------------------------------------------------------------- why us
    st = ''
    for i, x in enumerate(CONTENT['company']['strengths']):
        st += f'<div class="step" data-reveal style="--d:{i*60}ms"><span class="step-no">{e(x["no"])}</span><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p></div>'
    fx = ''.join(f'<div class="fact"><small>{e(f[0])}</small><b>{e(f[1])}</b></div>' for f in CONTENT['company']['facts'])
    mk = CONTENT['company']['markets']
    out += f'''<section class="section section-why" id="why-us">
  <div class="container">
    <div class="sec-head center" data-reveal><div><span class="eyebrow">Why buy from Huizhong</span><h2>A wire mesh factory, not a trading company</h2><p>Founded in 2018 in Anping County, Hebei — the Hometown of Wire Mesh in China. Here is what that means for your order.</p></div></div>
    <div class="steps-grid steps-6">{st}</div>
    <div class="facts-grid" data-reveal>{fx}</div>
    <p class="spec-note" data-reveal>Export markets: {e(', '.join(mk['regions']))}. {e(mk['note'])}</p>
  </div>
</section>
'''
    # ---------------------------------------------------------------- product range
    cards = ''
    for c in SERIES_ORDER:
        if c == 'hlwjl':
            # product card: 3D Curved Fence with its own render, specs and summary
            fp = '/hlwjl/2400.html'
            fit = PROD['hlwjl']['items'][fp]
            fn, fs = fit['name'], fit.get('summary', '')
            cards += f'''<a class="series-card series-card-product" href="{link(PRODUCT_URL[fp], d)}" data-reveal>
  <span class="series-img"><img src="{rel(render_img(fp), d)}" alt="3D render of {e(fn)}" loading="lazy" width="800" height="600"><span class="series-tag series-tag-3d">3D view</span></span>
  <span class="series-body"><b>{e(fn)}</b><small class="sb-spec">{e(product_short(fp))}</small><small>{e(fs)}</small><i>View product &rarr;</i></span>
</a>'''
            continue
        first = next(iter(PROD[c]['items']))
        im = img(EXT[first]['images'][0])
        cards += f'''<a class="series-card" href="{link(SERIES_URL[c], d)}" data-reveal>
  <span class="series-img"><img src="{im}" alt="{e(PROD[c]['name'])}" loading="lazy" width="800" height="600"><span class="series-tag">{len(PROD[c]['items'])} products</span></span>
  <span class="series-body"><b>{e(PROD[c]['name'])}</b><small>{e(SPECS['series'][c]['short'])}</small><i>Explore series &rarr;</i></span>
</a>'''
    out += f'''<section class="section" id="products">
  <div class="container">
    <div class="sec-head" data-reveal><div><span class="eyebrow">Product range</span><h2>{e(h['series_title'])}</h2><p>{e(h['series_sub'])}</p></div><a class="sec-link" href="products/">All 48 products &rarr;</a></div>
    <div class="series-grid">{cards}</div>
  </div>
</section>
'''
    # ---------------------------------------------------------------- 3D showcase
    featured = ['/wpjl/96.html', '/wpjl/2373.html', '/kycp/2376.html', '/hlwjl/2400.html',
                '/hlwjl/2397.html', '/dlw/2409.html', '/dlw/2412.html', '/bpfhw/2420.html']
    rcards = ''
    for i, pth in enumerate(featured):
        nm = PROD[pth.strip('/').split('/')[0]]['items'][pth]['name']
        rcards += f'''<a class="r-card" href="{link(PRODUCT_URL[pth], d)}" data-reveal style="--d:{(i % 4) * 70}ms">
  <span class="r-img"><img src="{rel(render_img(pth), d)}" alt="3D render of {e(nm)}" loading="lazy" width="800" height="600"><span class="r-badge">3D</span></span>
  <span class="r-body"><b>{e(nm)}</b><small>{e(product_short(pth))}</small><i>View 3D &amp; specifications &rarr;</i></span>
</a>'''
    out += f'''<section class="section section-render" id="3d">
  <div class="container">
    <div class="sec-head center" data-reveal><div><span class="eyebrow">3D product preview</span><h2>See the product in 3D before you inquire</h2><p>Every product has a 3D render to preview its structure, alongside real factory photos, full specifications, MOQ and lead time.</p></div></div>
    <div class="r-grid">{rcards}</div>
    <p class="center-cta" data-reveal><a class="btn btn-primary btn-lg" href="products/">Browse all 48 products &rarr;</a></p>
  </div>
</section>
'''
    # ---------------------------------------------------------------- standard vs custom
    _df = SPECS['defaults']
    std_items = ['Standard specifications as listed on each product page', 'Produced in regular batches for fast dispatch', _df['lead'], 'Free standard samples, sent in 3–5 days (freight collect)', 'Posts, clamps and accessories supplied matched']
    cus_items = [e(x) for x in SPECS['series']['wpjl']['custom'][:4]]
    cus_items += ['Custom orders typically 7–15 days, confirmed in quotation']
    steps = ''.join(f'<div class="step" data-reveal style="--d:{i*70}ms"><span class="step-no">{e(x["no"])}</span><h3>{e(x["title"])}</h3><p>{e(x["text"])}</p></div>' for i, x in enumerate(h['custom_steps']))
    out += f'''<section class="section section-alt" id="custom">
  <div class="container">
    <div class="sec-head center" data-reveal><div><span class="eyebrow">Standard or custom</span><h2>{e(h['std_title'])}</h2><p>{e(h['std_sub'])}</p></div></div>
    <div class="std-custom" data-reveal>
      <div class="std-col"><h3>Standard specifications</h3><ul class="tick">{''.join(f'<li>{e(x)}</li>' for x in std_items)}</ul></div>
      <div class="std-col std-col-custom"><h3>Custom manufacturing — to drawing or sample</h3><ul class="tick">{''.join(f'<li>{x}</li>' for x in cus_items)}</ul></div>
    </div>
    <p class="center-cta" data-reveal><a class="btn btn-primary" href="contact/#inquiry">Send your drawing or sample request</a></p>
    <div class="sec-head center" style="margin-top:64px" data-reveal><div><span class="eyebrow">How it works</span><h2>{e(h['custom_title'])}</h2><p>{e(h['custom_text'])}</p></div></div>
    <div class="steps-grid">{steps}</div>
  </div>
</section>
'''
    # ---------------------------------------------------------------- materials & finishes
    mat_rows = ''.join(f'<tr><th scope="row">{e(m[0])}</th><td>{e(m[1])}</td><td>{e(m[2])}</td></tr>' for m in CONTENT['company']['materials'])
    fin_rows = ''.join(f'<tr><th scope="row">{e(f[0])}</th><td>{e(f[1])}</td><td>{e(f[2])}</td></tr>' for f in CONTENT['company']['finishes'])
    out += f'''<section class="section" id="materials">
  <div class="container">
    <div class="sec-head" data-reveal><div><span class="eyebrow">Materials &amp; finishes</span><h2>Materials, coatings and specifications</h2><p>Tell us the material, wire diameter, mesh opening and finish — or send the standard your project requires.</p></div></div>
    <div class="two-col-tables" data-reveal>
      <div><h3 class="tbl-title">Materials</h3><div class="table-wrap"><table class="spec-table"><thead><tr><th>Material</th><th>Used for</th><th>Finish options</th></tr></thead><tbody>{mat_rows}</tbody></table></div></div>
      <div><h3 class="tbl-title">Surface finishes</h3><div class="table-wrap"><table class="spec-table"><thead><tr><th>Finish</th><th>What it is</th><th>Used on</th></tr></thead><tbody>{fin_rows}</tbody></table></div></div>
    </div>
    <p class="spec-note">Typical ranges for guidance. Exact coating weight, wire diameter tolerance and material grade are confirmed in your quotation.</p>
  </div>
</section>
'''
    # ---------------------------------------------------------------- applications
    apps = ''.join(app_card(a, d) for a in CONTENT['applications'])
    out += f'''<section class="section section-alt" id="applications">
  <div class="container">
    <div class="sec-head" data-reveal><div><span class="eyebrow">Applications</span><h2>{e(h['applications_title'])}</h2><p>{e(h['applications_sub'])}</p></div><a class="sec-link" href="applications/">All applications &rarr;</a></div>
    <div class="app-grid">{apps}</div>
  </div>
</section>
'''
    # ---------------------------------------------------------------- factory
    fac = ''
    for pth, it in PAGES['factory']['items'].items():
        fac += f'''<a class="fac-item" href="{link('/factory/', d)}#factory"><img src="{img(EXT[pth]['images'][0])}" alt="{e(it['alt'])}" loading="lazy"><span>{e(it['name'])}</span></a>'''
    out += f'''<section class="section" id="factory">
  <div class="container">
    <div class="sec-head" data-reveal><div><span class="eyebrow">Factory</span><h2>{e(h['factory_title'])}</h2><p>{e(h['factory_text'])}</p></div><a class="sec-link" href="factory/">Factory tour &rarr;</a></div>
    <div class="fac-grid">{fac}</div>
  </div>
</section>
'''
    # ---------------------------------------------------------------- documents
    docs = ''.join(f'<div class="doc-card" data-reveal style="--d:{i*70}ms"><h3>{e(d[0])}</h3><p>{e(d[1])}</p></div>' for i, d in enumerate(CONTENT['company']['documents']))
    out += f'''<section class="section section-alt" id="documents">
  <div class="container">
    <div class="sec-head" data-reveal><div><span class="eyebrow">Quality &amp; documents</span><h2>{e(h['trust_title'])}</h2><p>{e(h['trust_sub'])}</p></div><a class="sec-link" href="downloads/">Download datasheets &rarr;</a></div>
    <div class="doc-grid">{docs}</div>
  </div>
</section>
'''
    # ---------------------------------------------------------------- guides
    latest = ARTICLES[:3]
    out += f'''<section class="section" id="guides">
  <div class="container">
    <div class="sec-head" data-reveal><div><span class="eyebrow">Blog &amp; guides</span><h2>{e(h['blog_title'])}</h2><p>Practical buying and installation guides written by our sales and technical team.</p></div><a class="sec-link" href="blog/">All articles &rarr;</a></div>
    <div class="a-grid">{''.join(article_card(a, d) for a in latest)}</div>
  </div>
</section>
'''
    # ---------------------------------------------------------------- faq
    out += f'''<section class="section section-alt" id="faq">
  <div class="container narrow">
    <div class="sec-head center" data-reveal><div><span class="eyebrow">FAQ</span><h2>{e(h['faq_title'])}</h2></div></div>
    {faq_html(faq_home)}
    <p class="center-cta"><a class="sec-link" href="faq/">All frequently asked questions &rarr;</a></p>
  </div>
</section>
'''
    # ---------------------------------------------------------------- inquiry
    wa = f'<li><span>WhatsApp</span><a href="https://wa.me/{WHATSAPP}?text={e("Hello Huizhong Wire Mesh, I would like a quotation.")}" target="_blank" rel="noopener">{e(WHATSAPP_LABEL)}</a></li>'
    email_li = f'<li><span>Email</span><a href="mailto:{e(EMAIL)}">{e(EMAIL)}</a></li>' if EMAIL else ''
    out += f'''<section class="section section-inquiry" id="inquiry">
  <div class="container inquiry-split">
    <div data-reveal>
      <span class="eyebrow">Get a quote</span>
      <h2>{e(h['inquiry_title'])}</h2>
      <p class="muted">{e(h['inquiry_text'])}</p>
      <ul class="contact-list">
        {wa}
        <li><span>Sales &middot; Manager Hui</span><a href="tel:+86{PHONE1}">{e(PHONE1_LABEL)}</a></li>
        <li><span>Sales &middot; Manager Wang</span><a href="tel:+86{PHONE2}">{e(PHONE2_LABEL)}</a></li>
        {email_li}
        <li><span>QQ / WeChat</span>{e(QQ)}</li>
        <li><span>Address</span>{e(ADDRESS)}</li>
      </ul>
    </div>
    <div class="form-wrap" data-reveal style="--d:120ms">{inquiry_form(path)}</div>
  </div>
</section>
'''
    out += footer(path)
    write_page(path, out, zh='/', pri='1.0')

# ============================================================ PRODUCTS
def build_products_all():
    path = '/products/'
    d = depth_of(path)
    title = "Wire Mesh Products — 48 Products in 5 Series | " + BRAND
    desc = "Browse all 48 Huizhong wire mesh products: welded panels, mining mesh, fencing, gabion and slope protection nets from Anping, China. Custom to drawing."
    crumb_items = [('Home', '/'), ('Products', None)]
    items = [PRODUCT_URL[p] for c in SERIES_ORDER for p in PROD[c]['items']]
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "ItemList", "name": "Huizhong Wire Mesh products", "numberOfItems": len(items),
           "itemListElement": [{"@type": "ListItem", "position": i, "url": SITE_BASE + u} for i, u in enumerate(items, 1)]}]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh='/cpzs', og_image=img(EXT['/coyl/664.html']['images'][0])) + header(path)
    out += page_hero("All Products", "48 products in five series: welded wire mesh panels, mining products, fencing, gabion and slope protection. Every product can be made to your drawing or sample.", d, crumb_items)
    out += '<section class="section"><div class="container"><div class="jump-links">' + ''.join(f'<a href="#{c}">{e(PROD[c]["name"])}</a>' for c in SERIES_ORDER) + '</div>'
    for c in SERIES_ORDER:
        meta = PROD[c]
        out += f'''<div class="cat-block" id="{c}">
  <div class="cat-block-head"><h2>{e(meta['name'])}</h2><p>{e(meta['intro'])}</p><a class="sec-link" href="{link(SERIES_URL[c], d)}">Series page &rarr;</a></div>
  <div class="p-grid">{''.join(product_card(p, d) for p in meta['items'])}</div>
</div>'''
    out += '</div></section>' + footer(path)
    write_page(path, out, zh='/cpzs', pri='0.9')

def build_series(cat):
    path = SERIES_URL[cat]
    d = depth_of(path)
    meta = PROD[cat]
    items = meta['items']
    spec = SPECS['series'][cat]
    title = seo_title(f"{meta['name']} Manufacturer")
    desc = meta['intro'][:158]
    crumb_items = [('Home', '/'), ('Products', '/products/'), (meta['name'], None)]
    apps = [a for a in CONTENT['applications'] if any(p in a['products'] for p in items)]
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "ItemList", "name": meta['name'], "numberOfItems": len(items),
           "itemListElement": [{"@type": "ListItem", "position": i, "url": SITE_BASE + PRODUCT_URL[p], "name": items[p]['name']} for i, p in enumerate(items, 1)]},
          faq_ld(spec['faq'])]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh='/' + cat, og_image=img(EXT[next(iter(items))]['images'][0])) + header(path)
    out += page_hero(meta['name'], meta['intro'], d, crumb_items)
    out += f'''<section class="section">
  <div class="container">
    <div class="series-top">
      <div>
        <h2>Specifications at a glance</h2>
        {spec_table(OrderedDict((k, spec['rows'][k]) for k in SPEC_KEYS))}
      </div>
      <aside class="series-side">
        <h3>Custom manufacturing</h3>
        <ul class="tick">{''.join(f'<li>{e(x)}</li>' for x in spec['custom'])}</ul>
        <p class="muted small">{e(spec['stock_note'])}</p>
        <ul class="product-points side-facts">
          <li><b>Standard</b><span>{e(SPECS['defaults']['standard'])}</span></li>
          <li><b>MOQ</b><span>{e(SPECS['defaults']['moq'])}</span></li>
          <li><b>Lead time</b><span>{e(SPECS['defaults']['lead'])}</span></li>
          <li><b>Samples</b><span>Free standard samples, sent in 3–5 days (freight collect)</span></li>
        </ul>
        <a class="btn btn-primary btn-block" href="{link('/contact/', d)}#inquiry">Send your drawing for a quote</a>
      </aside>
    </div>
    <p class="count-line">{len(items)} products in {e(meta['name'])}</p>
    <div class="p-grid">{''.join(product_card(p, d) for p in items)}</div>
  </div>
</section>
'''
    if apps:
        out += f'''<section class="section section-alt"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Applications</span><h2>Where {e(meta['name'])} are used</h2></div><a class="sec-link" href="{link('/applications/', d)}">All applications &rarr;</a></div>
  <div class="app-grid">{''.join(app_card(a, d) for a in apps[:3])}</div>
</div></section>
'''
    out += f'''<section class="section"><div class="container narrow">
  <div class="sec-head center"><div><span class="eyebrow">FAQ</span><h2>{e(meta['name'])} — frequently asked questions</h2></div></div>
  {faq_html(spec['faq'])}
</div></section>
'''
    out += footer(path)
    write_page(path, out, zh='/' + cat, pri='0.9')

def product_faqs(path):
    cat = path.strip('/').split('/')[0]
    it = PROD[cat]['items'][path]
    ser = SPECS['series'][cat]
    rows = merged_rows(path)
    name = it['name']
    wd = rows['Wire diameter']
    if wd.lower().startswith('not applicable'):
        q1 = f"What mesh size and material is {name} supplied in?"
        a1 = f"Standard {name}: {rows['Mesh opening']} mesh, material {rows['Material']}. Other specifications can be made to your drawing or sample."
    else:
        q1 = f"What wire diameters and mesh sizes are available for {name}?"
        a1 = f"Standard {name} uses {wd} wire with {rows['Mesh opening']} mesh. Other wire diameters and mesh openings can be manufactured to your drawing or sample."
    sp = SPECS['products'][path]
    dfl = SPECS['defaults']
    moq_txt = sp.get('moq') or dfl['moq']
    lead_txt = sp.get('lead') or dfl['lead']
    std_txt = sp.get('standard') or dfl['standard']
    feats = sp.get('features') or []
    return [
        {"q": q1, "a": a1},
        {"q": f"What materials and surface finishes can you supply for {name}?", "a": f"Material options: {rows['Material']}. Surface finishes: {rows['Surface finish']}."},
        {"q": f"What is the MOQ and lead time for {name}?", "a": f"MOQ: {moq_txt}. Lead time: {lead_txt}. Free standard samples are sent in 3–5 days (freight collect); custom samples take about 7 working days."},
        {"q": f"Can you manufacture {name} to our drawing or sample?", "a": f"Yes. {ser['custom'][0]}; {ser['custom'][1]}. Send a drawing, photo or physical sample and we will confirm feasibility and lead time."},
        {"q": f"How do I get a price for {name}?", "a": "Send the wire diameter, mesh size, panel or roll size, quantity and destination port through the inquiry form or WhatsApp. We reply with a quotation within 24 working hours."},
        {"q": "Do you have ISO or CE certificates?", "a": "We do not currently hold ISO 9001 or CE certification. For every order we provide a material certificate, in-process inspection records (weld tensile strength, wire diameter, zinc coating) and photos or video before shipment, and we welcome inspection by a third-party body such as SGS or BV."},
    ]

def build_product(path):
    cat = path.strip('/').split('/')[0]
    it = PROD[cat]['items'][path]
    r = EXT[path]
    sp = SPECS['products'][path]
    ser = SPECS['series'][cat]
    url = PRODUCT_URL[path]
    d = depth_of(url)
    name = it['name']
    rows = OrderedDict(merged_rows(path))
    dfl = SPECS['defaults']
    std_txt = sp.get('standard') or dfl['standard']
    moq_txt = sp.get('moq') or dfl['moq']
    lead_txt = sp.get('lead') or dfl['lead']
    rows['Standard'] = std_txt
    rows['MOQ'] = moq_txt
    rows['Lead time'] = lead_txt
    feats = sp.get('features') or []
    title = seo_title(name)
    desc = (it['summary'] + ' Factory-direct from Anping, China; custom sizes to drawing or sample.')[:158]
    photos = [img(s) for s in r['images'] if img(s)]
    render = render_img(path)
    imgs = [render] + photos
    main = imgs[0]
    og = photos[0] if photos else render
    crumb_items = [('Home', '/'), ('Products', '/products/'), (PROD[cat]['name'], SERIES_URL[cat]), (name, None)]
    faqs = product_faqs(path)
    prod_ld = {"@context": "https://schema.org", "@type": "Product", "name": name, "description": it['summary'],
               "image": [abs_img(x) for x in (photos[:4] or [render])], "url": SITE_BASE + url, "category": PROD[cat]['name'],
               "brand": {"@type": "Brand", "name": BRAND}, "manufacturer": {"@type": "Organization", "name": COMPANY, "url": SITE_BASE + "/"},
               "material": rows['Material'], "countryOfOrigin": {"@type": "Country", "name": "China"},
               "additionalProperty": [{"@type": "PropertyValue", "name": k, "value": v} for k, v in rows.items()]}
    ld = [prod_ld, breadcrumb_ld(crumb_items, url), faq_ld(faqs)]
    out = head(title, desc, url, og_type='product', extra='\n'.join(jsonld(x) for x in ld), zh=path, og_image=og) + header(url)
    out += f'<section class="crumb-band"><div class="container">{crumbs(crumb_items, d)}</div></section>\n'
    thumbs = ''
    if len(imgs) > 1:
        thumbs = '<div class="gallery-thumbs">' + ''.join(
            f'<button type="button" class="thumb{" is-active" if i == 0 else ""}" data-src="{rel(x, d)}" aria-label="View image {i+1}"><img src="{rel(x, d)}" alt="{e(name)} — {"3D illustration" if i == 0 else "product photo " + str(i)}" loading="lazy"></button>'
            for i, x in enumerate(imgs)) + '</div>'
    datasheet = next((x for x in CONTENT['downloads'] if x['slug'] == SERIES_SLUG[cat]), None)
    ds_btn = f'<a class="btn btn-ghost-dark" href="{rel(datasheet["file"], d)}" target="_blank" rel="noopener" download>Download datasheet (PDF)</a>' if datasheet else ''
    out += f'''<section class="section product-section">
  <div class="container">
    <div class="product-layout">
      <div class="gallery">
        <div class="gallery-main"><img id="galleryMain" src="{rel(main, d)}" alt="3D render of {e(name)}" width="800" height="600" fetchpriority="high"><span class="render-badge" id="renderBadge">3D view</span></div>
        {thumbs}
        <p class="gallery-note">3D render for quick viewing — choose a thumbnail for real product photos.</p>
      </div>
      <div class="product-info">
        <span class="pill">{e(PROD[cat]['name'])}</span>
        <h1>{e(name)}</h1>
        <p class="product-lead">{e(it['summary'])}</p>
        <div class="badge-row"><span class="badge">Standard sizes</span><span class="badge">Custom to drawing</span><span class="badge">Free samples</span><span class="badge">Factory-direct</span></div>
        {'<ul class="tick feat-list">' + ''.join(f'<li>{e(x)}</li>' for x in feats) + '</ul>' if feats else ''}
        <ul class="product-points">
          <li><b>Key spec</b><span>{e(product_short(path))}</span></li>
          <li><b>Material</b><span>{e(rows['Material'])}</span></li>
          <li><b>Finish</b><span>{e(rows['Surface finish'])}</span></li>
          <li><b>MOQ</b><span>{e(moq_txt)}</span></li>
          <li><b>Lead time</b><span>{e(lead_txt)}</span></li>
          <li><b>Price</b><span>Quoted per order — no fixed list price; tell us quantity and port</span></li>
          <li><b>Origin</b><span>Anping County, Hebei, China</span></li>
        </ul>
        <div class="product-actions">
          <a class="btn btn-primary" href="#inquiry">Get a Quote</a>
          <a class="btn btn-wa" href="https://wa.me/{WHATSAPP}?text={e('Hello, I would like a quotation for ' + name + '.')}" target="_blank" rel="noopener">WhatsApp</a>
          {ds_btn}
        </div>
        <div class="contact-mini">
          <div><small>Sales</small><a href="tel:+86{PHONE1}">Manager Hui &middot; {e(PHONE1_LABEL)}</a></div>
          <div><small>Sales</small><a href="tel:+86{PHONE2}">Manager Wang &middot; {e(PHONE2_LABEL)}</a></div>
          <div><small>QQ / WeChat</small><span>{e(QQ)}</span></div>
        </div>
      </div>
    </div>
  </div>
</section>
<section class="section section-alt">
  <div class="container">
    <div class="spec-cols">
      <div>
        <span class="eyebrow">Specifications</span>
        <h2>Standard specifications — {e(name)}</h2>
        {spec_table(rows)}
      </div>
      <div class="std-custom std-custom-narrow">
        <div class="std-col"><h3>Standard</h3><ul class="tick"><li>Specification as listed — produced in batches</li><li>Lead time: {e(lead_txt)}</li><li>MOQ: {e(moq_txt)}</li><li>Free standard samples sent in 3–5 days (freight collect)</li></ul></div>
        <div class="std-col std-col-custom"><h3>Custom to drawing or sample</h3><ul class="tick">{''.join(f'<li>{e(x)}</li>' for x in ser['custom'])}</ul><p class="muted small">Custom samples in about 7 working days; custom orders typically 7–15 days, confirmed in your quotation.</p></div>
      </div>
    </div>
  </div>
</section>
<section class="section">
  <div class="container">
    <div class="product-desc">
      <span class="eyebrow">Description</span>
      <h2>About {e(name)}</h2>
      {''.join(f'<p>{e(x)}</p>' for x in it['body'])}
    </div>
  </div>
</section>
'''
    # applications linking this product
    apps = [a for a in CONTENT['applications'] if path in a['products']]
    if apps:
        out += f'''<section class="section section-alt"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Applications</span><h2>Where {e(name)} is used</h2></div><a class="sec-link" href="{link('/applications/', d)}">All applications &rarr;</a></div>
  <div class="app-grid">{''.join(app_card(a, d) for a in apps[:3])}</div>
</div></section>
'''
    out += f'''<section class="section"><div class="container narrow">
  <div class="sec-head center"><div><span class="eyebrow">FAQ</span><h2>{e(name)} — frequently asked questions</h2></div></div>
  {faq_html(faqs)}
</div></section>
<section class="section section-alt" id="inquiry">
  <div class="container inquiry-split">
    <div>
      <span class="eyebrow">Get a quote</span>
      <h2>Request a quotation for {e(name)}</h2>
      <p class="muted">Tell us the wire diameter, mesh size, panel size, quantity and destination port. We reply with price and lead time within 24 working hours.</p>
      <ul class="contact-list">
        <li><span>WhatsApp</span><a href="https://wa.me/{WHATSAPP}?text={e('Hello, I would like a quotation for ' + name + '.')}" target="_blank" rel="noopener">{e(WHATSAPP_LABEL)}</a></li>
        <li><span>Sales &middot; Manager Hui</span><a href="tel:+86{PHONE1}">{e(PHONE1_LABEL)}</a></li>
        <li><span>Sales &middot; Manager Wang</span><a href="tel:+86{PHONE2}">{e(PHONE2_LABEL)}</a></li>
        <li><span>QQ / WeChat</span>{e(QQ)}</li>
      </ul>
    </div>
    <div class="form-wrap">{inquiry_form(url, product=name)}</div>
  </div>
</section>
'''
    rel_items = [p for p in PROD[cat]['items'] if p != path][:4]
    out += f'''<section class="section">
  <div class="container">
    <div class="sec-head"><div><span class="eyebrow">{e(PROD[cat]['name'])}</span><h2>Related products</h2></div><a class="sec-link" href="{link(SERIES_URL[cat], d)}">All {e(PROD[cat]['name'])} &rarr;</a></div>
    <div class="p-grid">{''.join(product_card(p, d) for p in rel_items)}</div>
  </div>
</section>
'''
    out += footer(url)
    write_page(url, out, zh=path, pri='0.8')

# ============================================================ APPLICATIONS
def build_applications():
    path = '/applications/'
    d = depth_of(path)
    title = "Wire Mesh Applications — Construction, Mining, Garden | Huizhong"
    desc = "Find the right wire mesh by application: construction, mining support, highways and railways, airport security, residential fencing, gabion and slope engineering."
    crumb_items = [('Home', '/'), ('Applications', None)]
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "ItemList", "name": "Wire mesh applications", "numberOfItems": len(CONTENT['applications']),
           "itemListElement": [{"@type": "ListItem", "position": i, "url": SITE_BASE + APP_URL[a['slug']], "name": a['name']} for i, a in enumerate(CONTENT['applications'], 1)]}]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh=None, og_image=img(EXT['/hlwjl/2400.html']['images'][0])) + header(path)
    out += page_hero("Wire Mesh by Application", "Start from the job to be done. Each application page lists the recommended products, typical specifications, selection advice and FAQs.", d, crumb_items)
    out += f'<section class="section"><div class="container"><div class="app-grid app-grid-wide">{"".join(app_card(a, d) for a in CONTENT["applications"])}</div></div></section>'
    out += footer(path)
    write_page(path, out, zh=None, pri='0.9')

def build_application(a):
    path = APP_URL[a['slug']]
    d = depth_of(path)
    crumb_items = [('Home', '/'), ('Applications', '/applications/'), (a['nav'], None)]
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "WebPage", "name": a['meta_title'], "description": a['meta_description'], "url": SITE_BASE + path,
           "isPartOf": {"@id": SITE_BASE + "/#website"}, "about": {"@id": SITE_BASE + "/#organization"}, "inLanguage": "en"},
          faq_ld(a['faq']),
          {"@context": "https://schema.org", "@type": "ItemList", "name": "Recommended products", "numberOfItems": len(a['products']),
           "itemListElement": [{"@type": "ListItem", "position": i, "url": SITE_BASE + PRODUCT_URL[p], "name": PROD[p.strip('/').split('/')[0]]['items'][p]['name']} for i, p in enumerate(a['products'], 1)]}]
    out = head(a['meta_title'], a['meta_description'], path, extra='\n'.join(jsonld(x) for x in ld), zh=None, og_image=img(EXT[a['image']]['images'][0])) + header(path)
    out += f'''<section class="page-hero app-hero">
  <div class="container">
    {crumbs(crumb_items, d)}
    <h1>{e(a['h1'])}</h1>
    <p class="page-hero-sub">{e(a['intro'])}</p>
    <div class="hero-actions" style="margin-top:22px">
      <a class="btn btn-primary" href="{link('/contact/', d)}#inquiry">Get a Quote in 24h</a>
      <a class="btn btn-ghost-dark" href="#recommended">Recommended products &darr;</a>
    </div>
  </div>
</section>
<section class="section"><div class="container narrow prose">{prose(a['body'])}</div></section>
<section class="section section-alt" id="recommended"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Recommended products</span><h2>Products for {e(a['nav'])}</h2></div><a class="sec-link" href="{link('/products/', d)}">All products &rarr;</a></div>
  <div class="p-grid">{''.join(product_card(p, d) for p in a['products'])}</div>
</div></section>
<section class="section"><div class="container narrow">
  <div class="sec-head center"><div><span class="eyebrow">FAQ</span><h2>{e(a['nav'])} — frequently asked questions</h2></div></div>
  {faq_html(a['faq'])}
</div></section>
<section class="section section-alt"><div class="container inquiry-split">
  <div>
    <span class="eyebrow">Get a quote</span>
    <h2>Talk to our sales team about your project</h2>
    <p class="muted">Send the product, specification, quantity and destination port. We reply with price and lead time within 24 working hours.</p>
    <ul class="contact-list">
      <li><span>WhatsApp</span><a href="https://wa.me/{WHATSAPP}?text={e('Hello, I am interested in ' + a['name'] + '.')}" target="_blank" rel="noopener">{e(WHATSAPP_LABEL)}</a></li>
      <li><span>Sales &middot; Manager Hui</span><a href="tel:+86{PHONE1}">{e(PHONE1_LABEL)}</a></li>
      <li><span>Sales &middot; Manager Wang</span><a href="tel:+86{PHONE2}">{e(PHONE2_LABEL)}</a></li>
    </ul>
  </div>
  <div class="form-wrap">{inquiry_form(path)}</div>
</div></section>
'''
    out += footer(path)
    write_page(path, out, zh=None, pri='0.9')

# ============================================================ CASES
CASE_PRODUCT = {
    '/cgal/2361.html': '/kycp/2422.html', '/cgal/2362.html': '/kycp/2376.html', '/cgal/2363.html': '/kycp/2376.html',
    '/cgal/2364.html': '/kycp/2377.html', '/cgal/2365.html': '/kycp/2377.html', '/cgal/2366.html': '/kycp/2378.html',
    '/cgal/2367.html': '/kycp/2378.html', '/cgal/2368.html': '/kycp/2378.html', '/cgal/2369.html': '/kycp/2378.html',
}

def build_cases():
    path = '/cases/'
    d = depth_of(path)
    meta = PAGES['cases']
    crumb_items = [('Home', '/'), ('Case Studies', None)]
    items = list(meta['items'].items())
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "ItemList", "numberOfItems": len(items),
           "itemListElement": [{"@type": "ListItem", "position": i, "url": SITE_BASE + CASE_URL[p], "name": it['name']} for i, (p, it) in enumerate(items, 1)]}]
    out = head(meta['meta_title'], meta['meta_description'], path, extra='\n'.join(jsonld(x) for x in ld), zh='/cgal', og_image=img(EXT['/cgal/2361.html']['images'][0])) + header(path)
    out += page_hero(meta['h1'], meta['intro'], d, crumb_items)
    cards = ''
    for pth, it in items:
        im = img(EXT[pth]['images'][0])
        cards += f'''<a class="g-card" href="{link(CASE_URL[pth], d)}"><span class="g-img"><img src="{rel(im, d)}" alt="{e(it['alt'])}" loading="lazy"></span><span class="g-body"><b>{e(it['name'])}</b><small>{e(it['caption'])}</small></span></a>'''
    out += f'<section class="section"><div class="container"><div class="g-grid">{cards}</div></div></section>' + footer(path)
    write_page(path, out, zh='/cgal', pri='0.8')

def build_case(pth):
    meta = PAGES['cases']
    it = meta['items'][pth]
    r = EXT[pth]
    url = CASE_URL[pth]
    d = depth_of(url)
    prod = CASE_PRODUCT[pth]
    cat = prod.strip('/').split('/')[0]
    pinfo = PROD[cat]['items'][prod]
    rows = merged_rows(prod)
    crumb_items = [('Home', '/'), ('Case Studies', '/cases/'), (it['name'], None)]
    ld = [breadcrumb_ld(crumb_items, url),
          {"@context": "https://schema.org", "@type": "WebPage", "name": it['name'], "description": it['caption'], "url": SITE_BASE + url,
           "isPartOf": {"@id": SITE_BASE + "/#website"}, "primaryImageOfPage": abs_img(img(r['images'][0]))},
          {"@context": "https://schema.org", "@type": "ImageObject", "contentUrl": abs_img(img(r['images'][0])), "name": it['name'], "description": it['alt']}]
    cdesc = it['caption'] if len(it['caption']) >= 60 else (it['caption'].rstrip('.') + '. Wire mesh case study from Huizhong, Anping, China.')
    out = head(seo_title(f"{it['name']} — Case Study"), cdesc, url, extra='\n'.join(jsonld(x) for x in ld), zh=pth, og_image=img(r['images'][0])) + header(url)
    out += f'''<section class="section gallery-detail"><div class="container narrow">
  {crumbs(crumb_items, d)}
  <h1>{e(it['name'])}</h1>
  <figure class="g-figure"><img src="{rel(img(r['images'][0]), d)}" alt="{e(it['alt'])}" width="900" height="675"><figcaption>{e(it['caption'])}</figcaption></figure>
  <div class="prose" style="margin-top:28px">
    <h2>What this photo shows</h2>
    <p>{e(it['caption'])} The photo was taken underground during installation and shows how the mesh follows the roof and rib profile of the roadway.</p>
    <h2>Mesh used in this application</h2>
    <p>This type of roadway support uses <a href="{link(PRODUCT_URL[prod], d)}">{e(pinfo['name'])}</a> — {e(rows['Wire diameter'])} wire, {e(rows['Mesh opening'])} mesh, {e(rows['Welding / weaving']).lower()}. {e(pinfo['summary'])}</p>
    <ul class="prose-list">
      <li><b>Wire diameter:</b> {e(rows['Wire diameter'])}</li>
      <li><b>Mesh opening:</b> {e(rows['Mesh opening'])}</li>
      <li><b>Material:</b> {e(rows['Material'])}</li>
      <li><b>Surface finish:</b> {e(rows['Surface finish'])}</li>
      <li><b>Standard size:</b> {e(rows['Standard size'])}</li>
    </ul>
    <h2>Related reading</h2>
    <p>See our guide <a href="{link('/blog/mining-support-mesh-types-installation/', d)}">Mining Support Mesh: Types, Wire Diameter and Installation</a> and the <a href="{link(APP_URL['mining'], d)}">mining application page</a> for selection and installation advice.</p>
  </div>
  <div class="g-back"><a href="{link('/cases/', d)}">&larr; All case studies</a></div>
</div></section>
<section class="section section-alt"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Related product</span><h2>Product shown in this case</h2></div></div>
  <div class="p-grid">{product_card(prod, d)}</div>
</div></section>
'''
    out += footer(url)
    write_page(url, out, zh=pth, pri='0.6')

# ============================================================ FACTORY
def build_factory():
    path = '/factory/'
    d = depth_of(path)
    meta = PAGES['factory']
    crumb_items = [('Home', '/'), ('Inside Our Factory', None)]
    facts = CONTENT['company']['facts']
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "WebPage", "name": meta['meta_title'], "description": meta['meta_description'], "url": SITE_BASE + path,
           "isPartOf": {"@id": SITE_BASE + "/#website"}, "about": {"@id": SITE_BASE + "/#organization"}, "inLanguage": "en"}]
    out = head(meta['meta_title'], meta['meta_description'], path, extra='\n'.join(jsonld(x) for x in ld), zh='/coyl', og_image=img(EXT['/coyl/660.html']['images'][0])) + header(path)
    out += page_hero(meta['h1'], meta['intro'], d, crumb_items)
    out += '<section class="section" id="factory"><div class="container"><div class="fac-grid fac-grid-wide">'
    for pth, it in meta['items'].items():
        out += f'''<figure class="fac-fig"><img src="{rel(img(EXT[pth]['images'][0]), d)}" alt="{e(it['alt'])}" loading="lazy" width="600" height="450"><figcaption><b>{e(it['name'])}</b><span>{e(it['caption'])}</span></figcaption></figure>'''
    out += '</div></div></section>'
    out += f'''<section class="section section-alt"><div class="container about-grid">
  <div class="about-body">
    <h2>Where we are</h2>
    <p>Our workshop is in Anping County, Hengshui City, Hebei Province — the Hometown of Wire Mesh in China. The county is about 250 km from Beijing Capital International Airport and 200 km from Tianjin Port, close to the Beijing–Kowloon Railway, which keeps export logistics simple and predictable.</p>
    <h2>What we make</h2>
    <p>Welded wire mesh panels, mining support mesh, fencing, gabion and slope protection nets — 48 standard products across five series, plus custom specifications made to sample or drawing.</p>
    <h2>How we control quality</h2>
    <p>Incoming wire is checked before production; wire diameter, mesh opening and weld quality are checked in process; coating weight is tested where specified; and finished panels are inspected before packing. Quality documents can be supplied with your order.</p>
  </div>
  <aside class="about-side"><div class="facts">{''.join(f'<div class="fact"><small>{e(f[0])}</small><b>{e(f[1])}</b></div>' for f in facts)}</div></aside>
</div></section>
<section class="section"><div class="container narrow center-cta">
  <h2>Want to see more, or book a factory visit?</h2>
  <p class="muted">Message us on WhatsApp or send an inquiry — we can arrange a video walk-through of the workshop or welcome you in Anping.</p>
  <p><a class="btn btn-primary" href="{link('/contact/', d)}#inquiry">Contact us</a></p>
</div></section>
'''
    out += footer(path)
    write_page(path, out, zh='/coyl', pri='0.6')

# ============================================================ BLOG
def build_blog():
    path = '/blog/'
    d = depth_of(path)
    title = "Wire Mesh Blog — Buying Guides & Technical Articles | Huizhong"
    desc = "Practical guides on wire mesh, fencing, gabion and mining support mesh: how to choose, calculate weight, compare coatings and install. Written by the Huizhong team."
    crumb_items = [('Home', '/'), ('Blog', None)]
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "Blog", "name": "Huizhong Wire Mesh Blog", "url": SITE_BASE + path,
           "publisher": {"@id": SITE_BASE + "/#organization"}, "inLanguage": "en"}]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh='/jszc', og_image=img(EXT['/wpjl/96.html']['images'][0])) + header(path)
    out += page_hero("Blog — Buying Guides & Technical Articles", "How to specify, compare and install wire mesh. New guides are added regularly.", d, crumb_items)
    out += f'<section class="section"><div class="container"><div class="a-grid">{"".join(article_card(a, d) for a in ARTICLES)}</div></div></section>' + footer(path)
    write_page(path, out, zh='/jszc', pri='0.8')

def build_article(a):
    url = a['url']
    d = depth_of(url)
    crumb_items = [('Home', '/'), ('Blog', '/blog/'), (a['title'], None)]
    im = img(a['image']) if a.get('image') else ''
    art_ld = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": a['title'], "description": a['excerpt'],
              "datePublished": a['date'], "dateModified": a['date'], "inLanguage": "en",
              "author": {"@type": "Organization", "name": BRAND, "url": SITE_BASE + "/"},
              "publisher": {"@type": "Organization", "name": COMPANY, "logo": {"@type": "ImageObject", "url": SITE_BASE + "/assets/img/logo.png"}},
              "mainEntityOfPage": SITE_BASE + url, "articleSection": a['category']}
    if im:
        art_ld["image"] = [abs_img(im)]
    ld = [art_ld, breadcrumb_ld(crumb_items, url)]
    art_title = a['meta_title'] if a.get('source') == 'new' else seo_title(a['title'])
    out = head(art_title, a['meta_description'], url, og_type='article', extra='\n'.join(jsonld(x) for x in ld), zh=a.get('zh'), og_image=im or None) + header(url)
    out += f'''<section class="article-hero"><div class="container narrow">
  {crumbs(crumb_items, d)}
  <h1>{e(a['title'])}</h1>
  <p class="article-meta"><time datetime="{e(a['date'])}">{e(fmt_date(a['date']))}</time> &middot; {e(a['category'])} &middot; By Huizhong Wire Mesh</p>
</div></section>
<section class="section article-section"><div class="container narrow">
  <p class="article-excerpt">{e(a['excerpt'])}</p>
  {f'<figure class="article-fig"><img src="{rel(im, d)}" alt="{e(a["title"])}" width="800" height="450" loading="lazy"></figure>' if im else ''}
  <div class="prose">{prose(a['body'])}</div>
  <div class="article-cta">
    <h3>Need a quotation for your project?</h3>
    <p>Send the product, wire diameter, mesh size, quantity and destination port — we reply within 24 working hours.</p>
    <a class="btn btn-primary" href="{link('/contact/', d)}#inquiry">Get a Quote</a>
  </div>
</div></section>
'''
    if a.get('products'):
        out += f'''<section class="section section-alt"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Related products</span><h2>Products mentioned in this guide</h2></div></div>
  <div class="p-grid">{''.join(product_card(p, d) for p in a['products'][:4])}</div>
</div></section>
'''
    # prev / next
    idx = ARTICLES.index(a)
    newer = ARTICLES[idx - 1] if idx > 0 else None
    older = ARTICLES[idx + 1] if idx < len(ARTICLES) - 1 else None
    out += f'''<section class="section" style="padding-top:0"><div class="container narrow">
  <nav class="post-nav">
    {f'<a href="{link(newer["url"], d)}"><small>Newer article</small><b>{e(newer["title"])}</b></a>' if newer else '<span></span>'}
    {f'<a class="next" href="{link(older["url"], d)}"><small>Older article</small><b>{e(older["title"])}</b></a>' if older else '<span></span>'}
  </nav>
</div></section>
'''
    out += footer(url)
    write_page(url, out, zh=a.get('zh'), pri='0.7', lastmod=a['date'])

# ============================================================ FAQ / DOWNLOADS / LEGAL
def build_faq():
    path = '/faq/'
    d = depth_of(path)
    groups = CONTENT['faq_center']
    all_q = [it for g in groups for it in g['items']]
    title = "Wire Mesh FAQ — Products, Samples, Lead Time | Huizhong"
    desc = "Answers to common questions about Huizhong wire mesh: products and specs, samples, MOQ, lead time, payment, packing, shipping, quality documents and OEM."
    crumb_items = [('Home', '/'), ('FAQ', None)]
    ld = [breadcrumb_ld(crumb_items, path), faq_ld(all_q),
          {"@context": "https://schema.org", "@type": "WebPage", "name": title, "url": SITE_BASE + path, "isPartOf": {"@id": SITE_BASE + "/#website"}, "inLanguage": "en"}]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh=None) + header(path)
    out += page_hero("Frequently Asked Questions", "Everything buyers usually ask before ordering — products, samples, lead time, shipping and documents. Still unsure? Message us on WhatsApp.", d, crumb_items)
    out += '<section class="section"><div class="container narrow">'
    for g in groups:
        out += f'<div class="faq-group"><h2>{e(g["group"])}</h2>{faq_html(g["items"])}</div>'
    out += f'<p class="center-cta"><a class="btn btn-primary" href="{link("/contact/", d)}#inquiry">Ask us your question</a></p></div></section>' + footer(path)
    write_page(path, out, zh=None, pri='0.6')

def build_downloads():
    path = '/downloads/'
    d = depth_of(path)
    title = "Downloads — Catalog & Datasheets (PDF) | Huizhong Wire Mesh"
    desc = "Download the Huizhong Wire Mesh product catalog and series datasheets (PDF): welded wire mesh panels, mining products, fencing, gabion and slope protection."
    crumb_items = [('Home', '/'), ('Downloads', None)]
    ld = [breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "CollectionPage", "name": title, "url": SITE_BASE + path, "isPartOf": {"@id": SITE_BASE + "/#website"}, "inLanguage": "en"}]
    out = head(title, desc, path, extra='\n'.join(jsonld(x) for x in ld), zh=None) + header(path)
    out += page_hero("Downloads — Catalog & Datasheets", "Product catalog and series datasheets in PDF. Send us your specification if you need a custom datasheet or a document for your project.", d, crumb_items)
    cards = ''
    for dl in CONTENT['downloads']:
        fp = os.path.join(OUT, dl['file'].replace('/', os.sep))
        meta = dl['meta']
        if os.path.exists(fp):
            sz = os.path.getsize(fp)
            size_txt = f"{sz/1048576:.1f} MB" if sz >= 1048576 else f"{max(1, round(sz/1024))} KB"
            meta = re.sub(r'\s*·\s*[\d.]+\s*(MB|KB)\s*$', '', meta) + ' · ' + size_txt
        cards += f'''<div class="dl-card">
  <div class="dl-icon">PDF</div>
  <div class="dl-body"><h3>{e(dl['name'])}</h3><p>{e(dl['desc'])}</p><small>{e(meta)}</small></div>
  <a class="btn btn-primary btn-sm" href="{rel(dl['file'], d)}" target="_blank" rel="noopener" download>Download</a>
</div>'''
    out += f'<section class="section"><div class="container"><div class="dl-grid">{cards}</div></div></section>' + footer(path)
    write_page(path, out, zh=None, pri='0.6')

def build_legal(kind):
    if kind == 'privacy':
        path, title, h1, blocks = '/privacy-policy/', "Privacy Policy | " + BRAND, "Privacy Policy", CONTENT['legal']['privacy']
        desc = "How Hebei Huizhong Wire Mesh Products Co., Ltd. collects, uses and protects personal information submitted through this website."
    else:
        path, title, h1, blocks = '/cookie-policy/', "Cookie Policy | " + BRAND, "Cookie Policy", CONTENT['legal']['cookie']
        desc = "How this website uses cookies and similar technologies, and how you can accept or decline analytics cookies."
    d = depth_of(path)
    crumb_items = [('Home', '/'), (h1, None)]
    out = head(title, desc, path, extra=jsonld(breadcrumb_ld(crumb_items, path)), zh=None) + header(path)
    out += page_hero(h1, None, d, crumb_items)
    out += f'<section class="section"><div class="container narrow prose">{prose(blocks)}</div></section>' + footer(path)
    write_page(path, out, zh=None, pri='0.3')

# ============================================================ ABOUT / CONTACT / 404
def build_about():
    path = '/about/'
    d = depth_of(path)
    a = PAGES['about']
    crumb_items = [('Home', '/'), ('About Us', None)]
    ld = [org_ld(), breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "AboutPage", "name": a['meta_title'], "description": a['meta_description'], "url": SITE_BASE + path,
           "isPartOf": {"@id": SITE_BASE + "/#website"}, "about": {"@id": SITE_BASE + "/#organization"}, "inLanguage": "en"}]
    out = head(a['meta_title'], a['meta_description'], path, extra='\n'.join(jsonld(x) for x in ld), zh='/qyjs.html', og_image='assets/img/' + IMGS['/skin/pc/default/static/picture/aboutimg.jpg']) + header(path)
    out += page_hero(a['h1'], a['lead'], d, crumb_items)
    facts = ''.join(f'<div class="fact"><small>{e(f[0])}</small><b>{e(f[1])}</b></div>' for f in CONTENT['company']['facts'][:6])
    body = ''.join(f'<p>{e(x)}</p>' for x in a['body'])
    fac = ''.join(f'<a class="fac-item" href="{link("/factory/", d)}#factory"><img src="{rel(img(EXT[pth]["images"][0]), d)}" alt="{e(it["alt"])}" loading="lazy"><span>{e(it["name"])}</span></a>' for pth, it in PAGES['factory']['items'].items())
    out += f'''<section class="section"><div class="container about-grid">
  <div class="about-body">{body}</div>
  <aside class="about-side">
    <img src="{rel('assets/img/' + IMGS['/skin/pc/default/static/picture/aboutimg.jpg'], d)}" alt="Huizhong Wire Mesh factory building in Anping" loading="lazy">
    <div class="facts">{facts}</div>
  </aside>
</div></section>
<section class="section section-alt"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Factory</span><h2>Inside our factory</h2></div><a class="sec-link" href="{link('/factory/', d)}">Factory tour &rarr;</a></div>
  <div class="fac-grid">{fac}</div>
</div></section>
<section class="section"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Why buy from Huizhong</span><h2>What we do differently</h2></div></div>
  <div class="steps-grid steps-6">{''.join(f'<div class="step"><span class="step-no">{e(s["no"])}</span><h3>{e(s["title"])}</h3><p>{e(s["text"])}</p></div>' for s in CONTENT['company']['strengths'])}</div>
</div></section>
<section class="section"><div class="container">
  <div class="sec-head"><div><span class="eyebrow">Quality &amp; documents</span><h2>Documents and inspection</h2><p>Tell us which standard your project requires and we will confirm what we can supply.</p></div><a class="sec-link" href="{link('/downloads/', d)}">Datasheets &rarr;</a></div>
  <div class="doc-grid">{''.join(f'<div class="doc-card"><h3>{e(x[0])}</h3><p>{e(x[1])}</p></div>' for x in CONTENT['company']['documents'])}</div>
</div></section>
'''
    out += footer(path)
    write_page(path, out, zh='/qyjs.html', pri='0.6')

def build_contact():
    path = '/contact/'
    d = depth_of(path)
    c = PAGES['contact']
    crumb_items = [('Home', '/'), ('Contact Us', None)]
    ld = [org_ld(), breadcrumb_ld(crumb_items, path),
          {"@context": "https://schema.org", "@type": "ContactPage", "name": c['meta_title'], "description": c['meta_description'], "url": SITE_BASE + path,
           "isPartOf": {"@id": SITE_BASE + "/#website"}, "about": {"@id": SITE_BASE + "/#organization"}, "inLanguage": "en"}]
    out = head(c['meta_title'], c['meta_description'], path, extra='\n'.join(jsonld(x) for x in ld), zh='/ljwm.html') + header(path)
    out += page_hero(c['h1'], c['lead'], d, crumb_items)
    blocks = ''
    blocks += f'<div class="c-card"><small>WhatsApp (24/7 sales)</small><b><a href="https://wa.me/{WHATSAPP}?text={e("Hello Huizhong Wire Mesh, I would like a quotation.")}" target="_blank" rel="noopener">{e(WHATSAPP_LABEL)}</a></b></div>'
    for b in c['blocks']:
        if b.get('tel'):
            val = f'<a href="tel:+86{b["tel"]}">{e(b["value"])}</a>'
            blocks += f'<div class="c-card"><small>{e(b["label"])}</small><b>{val}</b></div>'
    if EMAIL:
        blocks += f'<div class="c-card"><small>Email</small><b><a href="mailto:{e(EMAIL)}">{e(EMAIL)}</a></b></div>'
    blocks += f'<div class="c-card"><small>QQ / WeChat</small><b>{e(QQ)}</b></div>'
    blocks += f'<div class="c-card c-card-wide"><small>Address</small><b>{e(ADDRESS)}</b></div>'
    items = ''.join(f'<li>{e(x)}</li>' for x in c['enquiry_items'])
    wa = f'<li><span>WhatsApp</span><a href="https://wa.me/{WHATSAPP}" target="_blank" rel="noopener">{e(WHATSAPP_LABEL)}</a></li>'
    email_li = f'<li><span>Email</span><a href="mailto:{e(EMAIL)}">{e(EMAIL)}</a></li>' if EMAIL else ''
    out += f'''<section class="section"><div class="container contact-grid">
  <div>
    <h2>Send an inquiry</h2>
    <p class="muted">Fill in the form and we will reply with price and lead time within 24 working hours. Fields marked * are required.</p>
    <div class="form-wrap">{inquiry_form(path)}</div>
  </div>
  <aside>
    <div class="c-cards c-cards-1">{blocks}</div>
    <div class="enquiry-box"><h2>{e(c['enquiry_title'])}</h2><ul>{items}</ul></div>
    <div class="qr-box" style="margin-top:20px">
      <img src="{rel('assets/img/' + IMGS['/skin/pc/default/static/picture/f_erweima.jpg'], d)}" alt="Huizhong Wire Mesh WeChat QR code" loading="lazy" width="260" height="260">
      <h3>{e(c['qr_title'])}</h3>
      <p>{e(c['qr_text'])}</p>
    </div>
  </aside>
</div></section>
<section class="section section-alt" id="inquiry"><div class="container">
  <div class="contact-extra">
    <div><h3>Visit our factory</h3><p>{e(ADDRESS)}</p><p class="muted small">250 km to Beijing Capital International Airport &middot; 200 km to Tianjin Port &middot; close to the Beijing–Kowloon Railway.</p><p><a href="https://www.google.com/maps/search/?api=1&amp;query=Anping+County+Hengshui+Hebei+China" target="_blank" rel="noopener">Open in Google Maps &rarr;</a></p></div>
    <div><h3>Chat directly</h3><ul class="contact-list">{wa}<li><span>Sales &middot; Manager Hui</span><a href="tel:+86{PHONE1}">{e(PHONE1_LABEL)}</a></li><li><span>Sales &middot; Manager Wang</span><a href="tel:+86{PHONE2}">{e(PHONE2_LABEL)}</a></li>{email_li}<li><span>QQ / WeChat</span>{e(QQ)}</li></ul></div>
  </div>
</div></section>
'''
    out += footer(path)
    write_page(path, out, zh='/ljwm.html', pri='0.7')

def build_404():
    path = '/404.html'
    out = head("Page Not Found | " + BRAND, "The page you are looking for does not exist.", path, noindex=True) + header(path)
    out += '''<section class="section" style="padding:96px 0"><div class="container narrow" style="text-align:center">
  <p class="eyebrow">404</p><h1>Page not found</h1>
  <p class="muted" style="margin:12px 0 28px">The page you are looking for does not exist or has been moved.</p>
  <p><a class="btn btn-primary" href="/en/">Back to Home</a> <a class="btn btn-ghost-dark" href="/en/products/">Browse Products</a></p>
</div></section>'''
    out += footer(path)
    # ErrorDocument serves this page for URLs of any depth, so make every asset/link root-absolute
    out = re.sub(r'(href|src|action)="(?!https?:|mailto:|tel:|#|/|data:)([^"]*)"', r'\1="/\2"', out)
    out = out.replace('href="/en/', 'href="/').replace('"/en/', '"/')
    # A GitHub Pages project site lives under /<repo>/, so point root-absolute links at that base there
    base_js = ("<script>(function(){var h=location.hostname,m=location.pathname.match(/^\\/[^\\/]+\\//);"
               "var b=document.createElement('base');"
               "b.href=((/(^|\\.)github\\.io$/i).test(h)&&m)?m[0]:'/';"
               "document.head.insertBefore(b,document.head.firstChild);})();</script>")
    out = out.replace('<head>', '<head>\n' + base_js, 1)
    write_page(path, out, in_sitemap=False)

# ============================================================ BUILD
build_home()
build_products_all()
for c in SERIES_ORDER:
    build_series(c)
    for p in PROD[c]['items']:
        build_product(p)
build_applications()
for a in CONTENT['applications']:
    build_application(a)
build_cases()
for pth in PAGES['cases']['items']:
    build_case(pth)
build_factory()
build_blog()
for a in ARTICLES:
    build_article(a)
build_faq()
build_downloads()
build_legal('privacy')
build_legal('cookie')
build_about()
build_contact()
build_404()

# ============================================================ SITEMAP / ROBOTS / HTACCESS / URL MAP
sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">']
for s in SM:
    loc = SITE_BASE + s['path']
    alts = f'<xhtml:link rel="alternate" hreflang="en" href="{e(loc)}"/>'
    if s['zh'] and HREFLANG_ZH:
        alts += f'<xhtml:link rel="alternate" hreflang="zh-CN" href="{e(ZH_BASE + s["zh"])}"/><xhtml:link rel="alternate" hreflang="x-default" href="{e(ZH_BASE + s["zh"])}"/>'
    else:
        alts += f'<xhtml:link rel="alternate" hreflang="x-default" href="{e(loc)}"/>'
    sm.append(f'  <url><loc>{e(loc)}</loc><lastmod>{s["lastmod"]}</lastmod>{alts}<changefreq>monthly</changefreq><priority>{s["pri"]}</priority></url>')
sm.append('</urlset>')
fp = os.path.join(OUT, 'sitemap.xml')
open(fp, 'w', encoding='utf-8', newline='\n').write('\n'.join(sm) + '\n')

ROBOTS = '''# robots.txt — Huizhong Wire Mesh (huizhongwiremesh.com)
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
open(os.path.join(OUT, 'robots.txt'), 'w', encoding='utf-8', newline='\n').write(ROBOTS)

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
    ll.append(PROD[c]['intro'].replace('\n', ' '))
    ll.append('')
    for pth in PROD[c]['items']:
        it = PROD[c]['items'][pth]
        ll.append('- [%s](%s) — %s. %s' % (it['name'], SITE_BASE + PRODUCT_URL[pth], product_short(pth), it['summary']))
    ll.append('')
ll += ['## Applications', '']
for a in CONTENT['applications']:
    ll.append('- [%s](%s): %s' % (a['name'], SITE_BASE + APP_URL[a['slug']], a['intro'].replace('\n', ' ')))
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
open(os.path.join(OUT, 'llms.txt'), 'w', encoding='utf-8', newline='\n').write('\n'.join(ll))

# ---- 301 redirect map (old v1 paths -> new paths)
redirects = OrderedDict()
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
open(os.path.join(OUT, '_redirects'), 'w', encoding='utf-8', newline='\n').write('\n'.join(rl) + '\n')

HEADERS = '''# Cloudflare Pages headers  (https://developers.cloudflare.com/pages/configuration/headers/)
# Rules are applied in file order; a repeated header is JOINED, so narrower rules
# must detach (! Cache-Control) before setting their own Cache-Control value.

/*
  X-Content-Type-Options: nosniff
  Referrer-Policy: strict-origin-when-cross-origin
  X-Frame-Options: SAMEORIGIN
  Permissions-Policy: geolocation=(), microphone=(), camera=()
  Cache-Control: public, max-age=0, must-revalidate

# Content-hashed / versioned assets: safe to cache for one year in the browser
/assets/css/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

/assets/js/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

/assets/img/*
  ! Cache-Control
  Cache-Control: public, max-age=31536000, immutable

# 3D renders have stable file names (they can be regenerated) -> one week
/assets/img/render/*
  ! Cache-Control
  Cache-Control: public, max-age=604800

# Logo / favicon -> one week
/assets/img/logo.png
  ! Cache-Control
  Cache-Control: public, max-age=604800

/assets/img/favicon.svg
  ! Cache-Control
  Cache-Control: public, max-age=604800

# PDF catalogues and datasheets -> one week
/assets/files/*
  ! Cache-Control
  Cache-Control: public, max-age=604800

# The pages.dev project domain must never compete with huizhongwiremesh.com in search
https://:project.pages.dev/*
  X-Robots-Tag: noindex

https://:version.:project.pages.dev/*
  X-Robots-Tag: noindex
'''
open(os.path.join(OUT, '_headers'), 'w', encoding='utf-8', newline='\n').write(HEADERS)

# ---- Apache fallback copy (not deployed to Cloudflare Pages)
APACHE_DIR = os.path.join(CRAWL, 'apache')
os.makedirs(APACHE_DIR, exist_ok=True)
lines = ['# Huizhong Wire Mesh - Apache .htaccess (only if hosted on Apache; Cloudflare Pages uses _redirects + _headers)',
         '# 1) 301 redirects from the first-draft URLs',
         '<IfModule mod_alias.c>']
for k in sorted(redirects, key=len, reverse=True):
    lines.append(f'Redirect 301 {k} {redirects[k]}')
lines += ['</IfModule>', '',
          'ErrorDocument 404 /404.html', '',
          '# 2) Compression',
          '<IfModule mod_deflate.c>',
          '  AddOutputFilterByType DEFLATE text/html text/css text/plain text/xml application/javascript application/json application/xml image/svg+xml',
          '</IfModule>', '',
          '# 3) Browser caching (images/fonts 1 year, css/js 1 month)',
          '<IfModule mod_expires.c>',
          '  ExpiresActive On',
          '  ExpiresByType image/jpeg "access plus 1 year"',
          '  ExpiresByType image/png "access plus 1 year"',
          '  ExpiresByType image/webp "access plus 1 year"',
          '  ExpiresByType image/svg+xml "access plus 1 year"',
          '  ExpiresByType text/css "access plus 1 month"',
          '  ExpiresByType application/javascript "access plus 1 month"',
          '  ExpiresByType application/pdf "access plus 1 month"',
          '</IfModule>', '',
          '# 4) Protect the inquiry log',
          '<Files "inquiry-log.csv">',
          '  Require all denied',
          '</Files>', '']
open(os.path.join(APACHE_DIR, '.htaccess'), 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
try:
    os.remove(os.path.join(OUT, '.htaccess'))
except OSError:
    pass

# GitHub Pages: disable Jekyll so every file is served as-is
open(os.path.join(OUT, '.nojekyll'), 'w').write('')

url_map = {
    'site_base': SITE_BASE,
    'series': {c: {'zh': '/' + c, 'en': SERIES_URL[c], 'slug': SERIES_SLUG[c]} for c in SERIES_ORDER},
    'products': {p: {'zh': p, 'en': PRODUCT_URL[p], 'slug': PRODUCT_SLUG[p]} for p in PRODUCT_URL},
    'articles': {a['zh']: {'en': a['url'], 'slug': a['slug'], 'title': a['title']} for a in ARTICLES if a.get('zh')},
    'new_guides': {a['slug']: a['url'] for a in ARTICLES if not a.get('zh')},
    'applications': {a['slug']: APP_URL[a['slug']] for a in CONTENT['applications']},
    'cases': {p: CASE_URL[p] for p in CASE_URL},
    'pages': {'about': '/about/', 'contact': '/contact/', 'factory': '/factory/', 'blog': '/blog/', 'faq': '/faq/', 'downloads': '/downloads/',
              'privacy': '/privacy-policy/', 'cookie': '/cookie-policy/', 'applications': '/applications/', 'products': '/products/'},
    'redirects_301': redirects,
}
json.dump(url_map, open(os.path.join(OUT, 'url-map.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('pages written:', len(SM) + 1)
from collections import Counter
print(Counter((s['path'].strip('/').split('/')[0] or 'home') for s in SM))
print('redirects:', len(redirects))
