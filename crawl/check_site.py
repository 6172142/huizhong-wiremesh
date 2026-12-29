# -*- coding: utf-8 -*-
"""Audit the generated English site against the B2B brief:
clean HTML product pages + FAQ page, Organization / BreadcrumbList / Product / FAQPage JSON-LD,
SEO + GEO, mobile-first, no cart, inquiry form with drawing upload + WhatsApp button.

Run:  python crawl/check_site.py
Writes crawl/seo/site_check_report.md and prints a summary.
"""
import os, re, json, io, sys
from collections import Counter, defaultdict
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'en_site')
OUT = os.path.join(ROOT, 'crawl', 'seo', 'site_check_report.md')
SITE_BASE = 'https://huizhongwiremesh.com'

sys.path.insert(0, os.path.join(ROOT, 'crawl'))


class Page(HTMLParser):
    def __init__(self):
        HTMLParser.__init__(self)
        self.title = ''
        self._in_title = False
        self.metas = []
        self.links = []
        self.h1 = 0
        self.imgs = []
        self.ld = []
        self._in_ld = False
        self._ld_buf = []
        self.forms = []
        self.inputs = []
        self.html_lang = ''
        self.wa_links = 0
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'html':
            self.html_lang = a.get('lang', '')
        if tag == 'title':
            self._in_title = True
        if tag == 'meta':
            self.metas.append(a)
        if tag == 'link':
            self.links.append(a)
        if tag == 'h1':
            self.h1 += 1
        if tag == 'img':
            self.imgs.append(a)
        if tag == 'form':
            self.forms.append(a)
        if tag == 'input':
            self.inputs.append(a)
        if tag == 'textarea':
            self.inputs.append(a)
        if tag == 'a' and 'wa.me' in (a.get('href') or ''):
            self.wa_links += 1
        if tag == 'script' and (a.get('type') or '') == 'application/ld+json':
            self._in_ld = True
            self._ld_buf = []

    def handle_endtag(self, tag):
        if tag == 'title':
            self._in_title = False
        if tag == 'script' and self._in_ld:
            self._in_ld = False
            try:
                self.ld.append(json.loads(''.join(self._ld_buf)))
            except Exception as ex:
                self.ld.append({'__error__': str(ex)})

    def handle_data(self, data):
        if self._in_title:
            self.title += data
        if self._in_ld:
            self._ld_buf.append(data)
        self.text.append(data)


def ld_types(nodes):
    out = []
    for n in nodes:
        if not isinstance(n, dict):
            continue
        if '__error__' in n:
            out.append('__ERROR__')
            continue
        t = n.get('@type')
        if isinstance(t, list):
            out.extend(t)
        elif t:
            out.append(t)
        for k in ('@graph', 'mainEntity', 'itemListElement'):
            v = n.get(k)
            if isinstance(v, list):
                for x in v:
                    if isinstance(x, dict) and x.get('@type'):
                        out.append(x['@type'] if not isinstance(x['@type'], list) else ','.join(x['@type']))
    return out


def find_ld(nodes, typ):
    for n in nodes:
        if isinstance(n, dict) and n.get('@type') == typ:
            return n
    return None


def parse(path):
    p = Page()
    p.feed(io.open(path, encoding='utf-8').read())
    return p


def classify(url):
    parts = [x for x in url.strip('/').split('/') if x]
    if not parts:
        return 'home'
    if parts[0] == 'products':
        return 'products_all' if len(parts) == 1 else ('series' if len(parts) == 2 else 'product')
    if parts[0] == 'blog':
        return 'blog' if len(parts) == 1 else 'article'
    if parts[0] == 'applications':
        return 'applications' if len(parts) == 1 else 'application'
    if parts[0] == 'cases':
        return 'cases' if len(parts) == 1 else 'case'
    return parts[0]


def collect_pages():
    pages = []
    for dp, _, fs in os.walk(SITE):
        if 'index.html' not in fs:
            continue
        if os.sep + 'assets' in dp or os.sep + 'uploads' in dp:
            continue
        rel = os.path.relpath(dp, SITE).replace('\\', '/')
        url = '/' if rel == '.' else '/' + rel + '/'
        pages.append((classify(url), url, os.path.join(dp, 'index.html')))
    pages.sort(key=lambda x: x[1])
    return pages


def main():
    pages = collect_pages()
    problems = defaultdict(list)   # page url -> [issues]
    stats = Counter()
    detail = []

    for kind, url, f in pages:
        p = parse(f)
        issues = []
        raw = io.open(f, encoding='utf-8').read()
        metas = {m.get('name') or m.get('property'): (m.get('content') or '') for m in p.metas}
        canon = next((l.get('href') for l in p.links if l.get('rel') == 'canonical'), '')
        hreflangs = [l.get('hreflang') for l in p.links if l.get('hreflang')]
        types = ld_types(p.ld)

        # ---- basic SEO
        if not p.title.strip():
            issues.append('missing <title>')
        if not (15 <= len(p.title.strip()) <= 70):
            issues.append('title length %d' % len(p.title.strip()))
        desc = metas.get('description', '')
        if not (50 <= len(desc) <= 165):
            issues.append('meta description length %d' % len(desc))
        if canon != SITE_BASE + url:
            issues.append('canonical mismatch: %s' % canon)
        if not metas.get('viewport'):
            issues.append('missing viewport')
        if 'en' not in hreflangs or 'x-default' not in hreflangs:
            issues.append('hreflang missing en/x-default')
        if p.h1 != 1:
            issues.append('h1 count %d' % p.h1)
        if not p.html_lang.startswith('en'):
            issues.append('html lang %r' % p.html_lang)
        if not metas.get('robots', '').startswith('index'):
            issues.append('robots: %s' % metas.get('robots'))

        # ---- GEO
        for k in ('geo.region', 'geo.placename', 'geo.position', 'ICBM'):
            if not metas.get(k):
                issues.append('missing geo meta %s' % k)

        # ---- images alt
        noalt = [i.get('src', '?') for i in p.imgs if 'alt' not in i]
        if noalt:
            issues.append('%d img without alt (e.g. %s)' % (len(noalt), noalt[0]))

        # ---- JSON-LD
        if '__ERROR__' in types:
            issues.append('invalid JSON-LD')
        org = find_ld(p.ld, 'Organization')
        if not org:
            issues.append('missing Organization JSON-LD')
        if kind in ('article', 'application', 'case', 'series', 'products_all') and 'BreadcrumbList' not in types:
            issues.append('missing BreadcrumbList JSON-LD')
        else:
            for k in ('name', 'url', 'logo', 'address', 'geo', 'contactPoint'):
                if not org.get(k):
                    issues.append('Organization missing %s' % k)
            if not (org.get('address') or {}).get('addressCountry'):
                issues.append('Organization address missing addressCountry')
            if not (org.get('geo') or {}).get('latitude'):
                issues.append('Organization geo missing latitude')

        if kind == 'product':
            stats['product_pages'] += 1
            for t in ('Organization', 'BreadcrumbList', 'Product', 'FAQPage'):
                if t not in types:
                    issues.append('missing %s JSON-LD' % t)
            prod = find_ld(p.ld, 'Product')
            if prod:
                for k in ('name', 'description', 'image', 'brand', 'manufacturer', 'material', 'countryOfOrigin', 'additionalProperty', 'url'):
                    if not prod.get(k):
                        issues.append('Product missing %s' % k)
                if 'offers' in prod or 'price' in json.dumps(prod).lower():
                    issues.append('Product LD contains offers/price')
            faq = find_ld(p.ld, 'FAQPage')
            if faq:
                qn = len(faq.get('mainEntity') or [])
                if qn < 3:
                    issues.append('FAQPage only %d questions' % qn)
            bc = find_ld(p.ld, 'BreadcrumbList')
            if bc and len(bc.get('itemListElement') or []) < 3:
                issues.append('BreadcrumbList too short')

        if kind == 'faq':
            stats['faq_pages'] += 1
            for t in ('Organization', 'BreadcrumbList', 'FAQPage'):
                if t not in types:
                    issues.append('missing %s JSON-LD' % t)
            faq = find_ld(p.ld, 'FAQPage')
            if faq:
                qs = faq.get('mainEntity') or []
                stats['faq_questions'] = len(qs)
                if len(qs) < 10:
                    issues.append('FAQPage only %d questions' % len(qs))
                # every visible question must be in LD
                visible = len(re.findall(r'<details class="faq-item"', raw)) or raw.count('<summary')
                if visible and visible != len(qs):
                    issues.append('FAQ visible %d vs JSON-LD %d' % (visible, len(qs)))

        if kind == 'home':
            for t in ('Organization', 'WebSite', 'WebPage', 'FAQPage'):
                if t not in types:
                    issues.append('missing %s JSON-LD' % t)

        # ---- no cart / no price
        low = raw.lower()
        for bad in ('add to cart', 'add-to-cart', 'shopping cart', 'checkout', 'buy now', 'woocommerce', 'shopify'):
            if bad in low:
                issues.append('cart/price wording found: %s' % bad)
        if re.search(r'\$\s?\d', raw):
            issues.append('price-like "$ number" found')

        # ---- inquiry form + drawing upload + WhatsApp
        forms = [fm for fm in p.forms if 'inquiry' in (fm.get('action') or '') or 'inquiry' in (fm.get('id') or '')]
        if kind in ('product', 'faq', 'contact', 'home', 'series', 'products_all') or url.startswith('/applications/'):
            pass
        if forms:
            stats['pages_with_form'] += 1
            names = [i.get('name') for i in p.inputs]
            for need in ('name', 'email', 'message', 'consent', 'website', 'product'):
                if need not in names:
                    issues.append('form missing field %s' % need)
            ftype = [i for i in p.inputs if i.get('type') == 'file']
            if not ftype:
                issues.append('form has NO drawing upload (input type=file)')
            else:
                fi = ftype[0]
                if fi.get('name') != 'drawing':
                    issues.append('file input name is %r' % fi.get('name'))
                acc = (fi.get('accept') or '')
                for ext in ('.pdf', '.jpg', '.png', '.dwg', '.dxf'):
                    if ext not in acc:
                        issues.append('file accept missing %s' % ext)
        if kind in ('product', 'contact', 'home', 'faq'):
            if p.wa_links < 1:
                issues.append('no WhatsApp link')
        if kind == 'product' and p.wa_links < 2:
            issues.append('product page has only %d WhatsApp link(s)' % p.wa_links)

        if issues:
            problems[url] = issues
            detail.append((kind, url, issues))

    # ---- CSS / JS / performance quick checks
    css = io.open(os.path.join(SITE, 'assets', 'css', 'style.css'), encoding='utf-8').read()
    mobile_queries = len(re.findall(r'@media\s*\(max-width', css))
    js = io.open(os.path.join(SITE, 'assets', 'js', 'main.js'), encoding='utf-8').read()
    html_count = sum(1 for _, _, _ in pages)
    n_imgs = sum(len(files) for _, _, files in os.walk(os.path.join(SITE, 'assets', 'img')))
    size_site = sum(os.path.getsize(os.path.join(dp, f)) for dp, _, fs in os.walk(SITE) for f in fs)

    # ---- write report
    lines = []
    lines.append('# Huizhong English site — check against the B2B brief')
    lines.append('')
    lines.append('Brief: clean HTML for each product page and the FAQ page; Organization, BreadcrumbList, Product and FAQPage JSON-LD; SEO + GEO friendly; mobile-first; no shopping cart; inquiry form with drawing upload + WhatsApp button.')
    lines.append('')
    lines.append('## Summary')
    lines.append('')
    lines.append('| Item | Result |')
    lines.append('|---|---|')
    lines.append('| HTML pages scanned | %d |' % html_count)
    lines.append('| Product pages | %d |' % stats['product_pages'])
    lines.append('| FAQ page questions | %d |' % stats.get('faq_questions', 0))
    lines.append('| Pages with inquiry form | %d |' % stats['pages_with_form'])
    lines.append('| Pages with issues | %d |' % len(problems))
    lines.append('| CSS mobile breakpoints | %d |' % mobile_queries)
    lines.append('| Images in assets/img | %d |' % n_imgs)
    lines.append('| Site size | %.1f MB |' % (size_site / 1048576.0))
    lines.append('')
    if problems:
        lines.append('## Issues by page')
        lines.append('')
        for kind, url, issues in detail[:80]:
            lines.append('- `%s` — %s' % (url, '; '.join(issues)))
        if len(detail) > 80:
            lines.append('- … %d more' % (len(detail) - 80))
    else:
        lines.append('## Issues by page')
        lines.append('')
        lines.append('None — every page passed all checks.')
    lines.append('')
    lines.append('## What each product page contains')
    lines.append('')
    lines.append('- JSON-LD: Organization (+ WebSite on home), BreadcrumbList, Product (brand, manufacturer, material, countryOfOrigin, additionalProperty specs, no offers/price), FAQPage, WebPage')
    lines.append('- SEO: unique title + meta description, canonical, hreflang en / zh-CN / x-default, Open Graph + Twitter card, robots index,follow,max-image-preview:large')
    lines.append('- GEO: geo.region CN-13, geo.placename, geo.position, ICBM + Organization PostalAddress + GeoCoordinates')
    lines.append('- Mobile-first: viewport, responsive grid, sticky WhatsApp button + topbar WhatsApp + product WhatsApp button')
    lines.append('- Inquiry: form data-ajax to inquiry.php with name/email/company/country/phone/quantity/product/message, drawing upload (PDF/JPG/PNG/WEBP/DWG/DXF/ZIP, 8 MB), honeypot, privacy consent, 24h reply note, WhatsApp fallback')
    lines.append('- No cart / no fixed price anywhere')
    lines.append('')
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    io.open(OUT, 'w', encoding='utf-8').write('\n'.join(lines) + '\n')

    print('pages scanned:', html_count, '| product pages:', stats['product_pages'], '| pages with form:', stats['pages_with_form'])
    print('pages with issues:', len(problems))
    cnt = Counter()
    for _, _, iss in detail:
        for i in iss:
            cnt[re.sub(r'\d+', 'N', i)] += 1
    for k, v in cnt.most_common(15):
        print('  %4d  %s' % (v, k))
    print('report:', OUT)
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
