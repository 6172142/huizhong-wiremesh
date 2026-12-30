# -*- coding: utf-8 -*-
"""Generate logo.png and the PDF datasheets / catalog for the English site.

Pure-Python PDF writer (Helvetica / WinAnsi base-14 fonts, no embedding needed).
Run: python crawl/make_pdfs.py
"""
import json, os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, 'crawl')
OUT = os.path.join(ROOT, 'en_site')
FILES = os.path.join(OUT, 'assets', 'files')

SPECS = json.load(open(os.path.join(CRAWL, 'en_specs.json'), encoding='utf-8'))
CONTENT = json.load(open(os.path.join(CRAWL, 'en_content.json'), encoding='utf-8'))
PROD = json.load(open(os.path.join(CRAWL, 'en_products.json'), encoding='utf-8'))

SERIES_ORDER = ['wpjl', 'kycp', 'hlwjl', 'dlw', 'bpfhw']
SERIES_SLUG = {'wpjl': 'welded-wire-mesh-panels', 'kycp': 'mining-products', 'hlwjl': 'fencing',
               'dlw': 'gabion', 'bpfhw': 'slope-protection'}
SPEC_KEYS = ["Wire diameter", "Mesh opening", "Material", "Welding / weaving", "Surface finish", "Standard size", "Packing"]

TEAL = (0.055, 0.486, 0.541)
TEAL_DARK = (0.039, 0.376, 0.424)
TEAL_SOFT = (0.902, 0.957, 0.961)
INK = (0.102, 0.137, 0.176)
GREY = (0.392, 0.443, 0.502)
LINE = (0.847, 0.886, 0.906)
WHITE = (1, 1, 1)
ALT = (0.957, 0.969, 0.976)

W, H = 595.28, 841.89
ML = 46
CW = W - 2 * ML

# ------------------------------------------------------------ fonts / measuring
_FONT_CACHE = {}


def _pil_font(size, bold=False):
    key = (round(size * 4), bold)
    if key not in _FONT_CACHE:
        for name in (('arialbd.ttf', 'Arial Bold.ttf') if bold else ('arial.ttf', 'Arial.ttf')):
            try:
                _FONT_CACHE[key] = ImageFont.truetype(name, key[0])
                break
            except Exception:
                continue
        else:
            _FONT_CACHE[key] = ImageFont.load_default()
    return _FONT_CACHE[key]


def text_w(s, size, bold=False):
    return _pil_font(size, bold).getlength(str(s)) / 4.0


def wrap(s, size, width, bold=False):
    s = str(s)
    lines, cur = [], ''
    for word in s.split():
        t = (cur + ' ' + word).strip()
        if text_w(t, size, bold) <= width or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines or ['']


def esc(s):
    b = str(s).encode('cp1252', 'replace')
    out = []
    for ch in b:
        c = chr(ch)
        if c in '()\\':
            out.append('\\' + c)
        elif ch < 32:
            out.append(' ')
        else:
            out.append(c)
    return ''.join(out)


class Doc:
    def __init__(self):
        self.pages = []
        self.cur = None

    def new_page(self):
        self.cur = []
        self.pages.append(self.cur)

    def text(self, x, y, s, size=10, bold=False, color=INK, align='left', width=0, spacing=0):
        s = str(s)
        if align != 'left' and width:
            w = text_w(s, size, bold)
            x = x + width - w if align == 'right' else x + (width - w) / 2.0
        font = 'F2' if bold else 'F1'
        ops = f"BT /{font} {size:.2f} Tf {color[0]:.3f} {color[1]:.3f} {color[2]:.3f} rg {spacing:.2f} Tc 1 0 0 1 {x:.2f} {H - y:.2f} Tm ({esc(s)}) Tj ET"
        self.cur.append(ops)

    def rect(self, x, y, w, h, fill=None, stroke=None, lw=0.6, r=0):
        if fill:
            self.cur.append(f"{fill[0]:.3f} {fill[1]:.3f} {fill[2]:.3f} rg")
        if stroke:
            self.cur.append(f"{stroke[0]:.3f} {stroke[1]:.3f} {stroke[2]:.3f} RG {lw:.2f} w")
        self.cur.append(f"{x:.2f} {H - y - h:.2f} {w:.2f} {h:.2f} re")
        self.cur.append('B' if (fill and stroke) else ('f' if fill else 'S'))

    def line(self, x1, y1, x2, y2, color=LINE, lw=0.6):
        self.cur.append(f"{color[0]:.3f} {color[1]:.3f} {color[2]:.3f} RG {lw:.2f} w {x1:.2f} {H - y1:.2f} m {x2:.2f} {H - y2:.2f} l S")

    def save(self, path):
        objs = {}
        n = len(self.pages)
        page_ids, content_ids = [], []
        nid = 5
        for _ in range(n):
            page_ids.append(nid)
            content_ids.append(nid + 1)
            nid += 2
        objs[1] = "<< /Type /Catalog /Pages 2 0 R >>"
        objs[2] = f"<< /Type /Pages /Count {n} /Kids [{' '.join(f'{p} 0 R' for p in page_ids)}] >>"
        objs[3] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
        objs[4] = "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"
        for i, ops in enumerate(self.pages):
            stream = '\n'.join(ops).encode('latin-1', 'replace')
            objs[content_ids[i]] = f"<< /Length {len(stream)} >>\nstream\n".encode('latin-1') + stream + b"\nendstream"
            objs[page_ids[i]] = (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {W:.2f} {H:.2f}] "
                                 f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_ids[i]} 0 R >>").encode('latin-1')
        maxid = nid - 1
        out = bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
        offsets = {}
        for i in range(1, maxid + 1):
            offsets[i] = len(out)
            body = objs[i] if isinstance(objs[i], bytes) else objs[i].encode('latin-1')
            out += f"{i} 0 obj\n".encode() + body + b"\nendobj\n"
        xref = len(out)
        out += f"xref\n0 {maxid + 1}\n".encode()
        out += b"0000000000 65535 f \n"
        for i in range(1, maxid + 1):
            out += f"{offsets[i]:010d} 00000 n \n".encode()
        out += f"trailer\n<< /Size {maxid + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(out)


# ------------------------------------------------------------ layout helpers
def header(doc, kicker, title, subtitle=None, title_size=22):
    doc.rect(0, 0, W, 108, fill=TEAL)
    doc.rect(0, 108, W, 4, fill=(0.937, 0.541, 0.122))
    doc.text(ML, 34, kicker.upper(), 8.5, True, (0.72, 0.89, 0.92), spacing=1.2)
    doc.text(ML, 68, title, title_size, True, WHITE)
    if subtitle:
        for i, ln in enumerate(wrap(subtitle, 9.5, CW - 180)[:1]):
            doc.text(ML, 88, ln, 9.5, False, (0.85, 0.94, 0.95))
    doc.text(W - ML - 170, 44, "HUIZHONG WIRE MESH", 10, True, WHITE, align='right', width=170)
    doc.text(W - ML - 170, 59, "Factory-direct manufacturer", 8.2, False, (0.82, 0.93, 0.94), align='right', width=170)
    doc.text(W - ML - 170, 71, "Anping, Hebei, China", 8.2, False, (0.82, 0.93, 0.94), align='right', width=170)


def footer(doc, n, total):
    doc.line(ML, H - 46, W - ML, H - 46, LINE, 0.7)
    doc.text(ML, H - 31, "Hebei Huizhong Wire Mesh Products Co., Ltd.  ·  huizhong-wiremesh.pages.dev  ·  WhatsApp +86 132 9222 0020", 7.6, False, GREY)
    doc.text(W - ML - 70, H - 31, f"Page {n} / {total}", 7.6, False, GREY, align='right', width=70)


def h2(doc, y, s, size=13):
    doc.text(ML, y, s, size, True, INK)
    doc.line(ML, y + 6, W - ML, y + 6, LINE, 0.8)
    return y + 22


def para(doc, y, s, size=9.3, color=GREY, width=None, lead=13.2, bold=False):
    width = width or CW
    for ln in wrap(s, size, width, bold):
        doc.text(ML, y, ln, size, bold, color)
        y += lead
    return y


def bullets(doc, y, items, size=9.3, width=None, lead=13.4, gap=2.2, color=INK, indent=12):
    width = width or CW
    for it in items:
        doc.rect(ML + 1.5, y - size + 1.4, 4.2, 4.2, fill=TEAL)
        for ln in wrap(it, size, width - indent):
            doc.text(ML + indent, y, ln, size, False, color)
            y += lead
        y += gap
    return y


def table(doc, y, headers, widths, rows, size=8.4, head_size=7.6, pad=5, zebra=True, bold_first=True):
    """Draw a table starting at top y; returns bottom y."""
    x0 = ML
    # header
    hh = 20
    doc.rect(ML, y, sum(widths), hh, fill=TEAL_SOFT)
    cx = ML
    for htxt, w in zip(headers, widths):
        doc.text(cx + pad, y + 13, htxt.upper(), head_size, True, TEAL_DARK, spacing=0.3)
        cx += w
    y += hh
    for ri, row in enumerate(rows):
        cells = []
        maxlines = 1
        for ci, (val, w) in enumerate(zip(row, widths)):
            lines = wrap(val, size, w - 2 * pad, bold_first and ci == 0)
            cells.append(lines)
            maxlines = max(maxlines, len(lines))
        rh = max(18, maxlines * 11.2 + 2 * pad - 1)
        if zebra and ri % 2 == 1:
            doc.rect(ML, y, sum(widths), rh, fill=ALT)
        cx = ML
        for ci, (lines, w) in enumerate(zip(cells, widths)):
            ty = y + pad + size - 0.6
            for ln in lines:
                doc.text(cx + pad, ty, ln, size, bold_first and ci == 0, INK if ci == 0 else (0.24, 0.29, 0.35))
                ty += 11.2
            cx += w
        doc.line(ML, y + rh, ML + sum(widths), y + rh, LINE, 0.5)
        y += rh
    # outer frame
    doc.line(ML, y, ML + sum(widths), y, LINE, 0.7)
    return y


def kv_box(doc, y, items, cols=3, box_h=None):
    """Small label/value cards across the page."""
    gap = 8
    w = (CW - gap * (cols - 1)) / cols
    rows_n = (len(items) + cols - 1) // cols
    for i, (label, val) in enumerate(items):
        r, c = divmod(i, cols)
        x = ML + c * (w + gap)
        yy = y + r * 44
        doc.rect(x, yy, w, 38, fill=TEAL_SOFT)
        doc.rect(x, yy, 2.6, 38, fill=TEAL)
        doc.text(x + 10, yy + 13, label.upper(), 6.8, True, TEAL_DARK, spacing=0.5)
        lines = wrap(val, 8.6, w - 16, True)[:2]
        ty = yy + 25
        for ln in lines:
            doc.text(x + 10, ty, ln, 8.6, True, INK)
            ty += 10.5
    return y + rows_n * 44


def contact_block(doc, y, title="Talk to our sales team"):
    doc.rect(ML, y, CW, 118, fill=(0.957, 0.973, 0.976), stroke=LINE)
    doc.text(ML + 16, y + 22, title, 11.5, True, INK)
    lines = [
        "WhatsApp / WeChat: +86 132 9222 0020   ·   Phone: +86 318 702 3465   ·   QQ: 139967575",
        "Sales: Manager Hui +86 132 9222 0020   ·   Manager Wang +86 156 1489 5552",
        "Address: 500 m northeast of Taicheng Village, Anping County, Hengshui City, Hebei Province, China",
        "Working hours: 8:30-18:00 (GMT+8), Monday to Saturday  ·  Reply within 24 working hours",
        "Inquiry form: huizhong-wiremesh.pages.dev/contact/  ·  Factory visits and live video tours welcome",
    ]
    ty = y + 40
    for ln in lines:
        doc.text(ML + 16, ty, ln, 8.3, False, (0.24, 0.29, 0.35))
        ty += 13.5
    return y + 118


def new_page(doc, n, total, kicker, title, subtitle=None, title_size=22):
    doc.new_page()
    header(doc, kicker, title, subtitle, title_size)
    footer(doc, n, total)


# ------------------------------------------------------------ datasheets
def series_name(cat):
    return PROD[cat]['name']


def product_rows(cat):
    rows = []
    for p, it in PROD[cat]['items'].items():
        sp = SPECS['products'][p]
        rows.append([it['name'], sp['short'], sp.get('moq') or SPECS['defaults']['moq'], sp.get('lead') or SPECS['defaults']['lead']])
    return rows


def build_datasheet(cat, total_pages=2):
    doc = Doc()
    ser = SPECS['series'][cat]
    name = series_name(cat)
    intro = PROD[cat]['intro']
    # ---- page 1
    doc.new_page()
    header(doc, "Product datasheet  ·  2026 edition", name, "Manufacturer standard specifications, custom options, MOQ and lead time", title_size=21)
    y = 132
    y = para(doc, y, intro, 9.6, (0.24, 0.29, 0.35), lead=14)
    y += 8
    y = h2(doc, y, "Specifications at a glance")
    rows = [[k, ser['rows'][k]] for k in SPEC_KEYS]
    y = table(doc, y, ["Item", "Specification"], [118, CW - 118], rows, size=8.5)
    y += 16
    # standard / custom two columns
    colw = (CW - 12) / 2
    custom = ser['custom']
    left_items = ["Specification as listed, produced in regular batches", SPECS['defaults']['lead'],
                  SPECS['defaults']['moq'], "Free standard samples, sent in 3-5 days (freight collect)"]
    def block(x, title, items, custom_style=False):
        # measure height
        yy = y
        lines_per = [wrap(it, 8.3, colw - 24) for it in items]
        h = 34 + sum(len(l) * 11.4 + 3 for l in lines_per) + 6
        doc.rect(x, y, colw, h, fill=(0.937, 0.98, 0.98) if custom_style else WHITE, stroke=LINE)
        doc.text(x + 12, y + 18, title, 10, True, INK)
        ty = y + 34
        for l in lines_per:
            doc.rect(x + 12, ty - 6.2, 3.6, 3.6, fill=TEAL)
            for ln in l:
                doc.text(x + 22, ty, ln, 8.3, False, (0.24, 0.29, 0.35))
                ty += 11.4
            ty += 3
        return h
    hl = block(ML, "Standard supply", left_items)
    hc = block(ML + colw + 12, "Custom to drawing or sample", custom, True)
    y += max(hl, hc) + 16
    y = para(doc, y, ser.get('stock_note', ''), 8.6, GREY, lead=12.4)
    y += 10
    # key terms strip
    y = kv_box(doc, y, [("Standard", SPECS['defaults']['standard']),
                        ("MOQ", SPECS['defaults']['moq']),
                        ("Lead time", SPECS['defaults']['lead'])], cols=3)
    y += 10
    contact_block(doc, min(y, H - 46 - 128), "Request a quotation or free samples")
    # ---- page 2
    new_page(doc, 2, total_pages, "Product list", f"{name} — standard products", "Every item can also be manufactured to your drawing or sample.", title_size=20)
    y = 132
    y = h2(doc, y, f"{len(PROD[cat]['items'])} standard products")
    y = table(doc, y, ["Product", "Key specification", "MOQ", "Lead time"], [128, 190, 90, 91], product_rows(cat), size=8.0, bold_first=True)
    y += 14
    y = para(doc, y, "Prices are quoted per order - there is no fixed list price. Send the product, wire diameter, mesh size, quantity and destination port and we reply with a quotation within 24 working hours. Standard products are also listed online at huizhong-wiremesh.pages.dev/products/", 8.4, GREY, lead=12.2)
    y += 8
    # FAQ
    y = h2(doc, y, "Frequently asked questions")
    for f in ser['faq'][:3]:
        if y > H - 46 - 128 - 40:
            break
        doc.text(ML, y, f['q'], 8.8, True, INK)
        y += 12
        y = para(doc, y, f['a'], 8.2, (0.24, 0.29, 0.35), lead=11.4)
        y += 6
    contact_block(doc, H - 46 - 128 - 4, "Send your drawing, sample or inquiry")
    doc.save(os.path.join(FILES, f"datasheet-{SERIES_SLUG[cat]}.pdf"))
    return doc


# ------------------------------------------------------------ catalog
def build_catalog():
    doc = Doc()
    total = 6
    # ---------- page 1: cover
    doc.new_page()
    doc.rect(0, 0, W, H, fill=TEAL)
    doc.rect(0, 0, 12, H, fill=(0.937, 0.541, 0.122))
    doc.text(ML + 8, 120, "HEBEI HUIZHONG WIRE MESH PRODUCTS CO., LTD.", 9, True, (0.72, 0.89, 0.92), spacing=1.6)
    doc.text(ML + 8, 210, "Wire Mesh", 46, True, WHITE)
    doc.text(ML + 8, 262, "Product Catalog", 46, True, WHITE)
    doc.text(ML + 8, 304, "2026 Edition", 17, False, (0.80, 0.93, 0.95))
    doc.line(ML + 8, 330, ML + 120, 330, (0.937, 0.541, 0.122), 2.4)
    doc.text(ML + 8, 366, "Welded wire mesh panels  ·  Mining support mesh  ·  Fencing", 11.5, False, (0.90, 0.96, 0.97))
    doc.text(ML + 8, 386, "Gabion boxes  ·  Slope protection nets", 11.5, False, (0.90, 0.96, 0.97))
    # fact chips
    chips = [("Since", "2018"), ("Workshop", "10,000 m²"), ("Monthly capacity", "300 tons"), ("Staff", "25"), ("Standard products", "48")]
    cx = ML + 8
    for lab, val in chips:
        doc.rect(cx, 440, 96, 62, fill=(1, 1, 1, 0.1) if False else (0.09, 0.53, 0.59), stroke=(0.35, 0.68, 0.72))
        doc.text(cx + 10, 462, val, 15, True, WHITE)
        doc.text(cx + 10, 480, lab, 7.6, False, (0.80, 0.93, 0.95))
        cx += 102
    doc.text(ML + 8, 560, "Factory-direct from Anping County, Hebei — the Hometown of Wire Mesh in China", 10.5, True, WHITE)
    doc.text(ML + 8, 580, "Custom sizes to drawing or sample  ·  Free samples  ·  Standard 3-7 days, custom 7-15 days", 9, False, (0.84, 0.94, 0.95))
    doc.line(ML + 8, 640, W - ML, 640, (0.30, 0.65, 0.70), 0.8)
    doc.text(ML + 8, 664, "WhatsApp / WeChat  +86 132 9222 0020", 10, True, WHITE)
    doc.text(ML + 8, 682, "Phone  +86 318 702 3465   ·   QQ  139967575", 9, False, (0.84, 0.94, 0.95))
    doc.text(ML + 8, 700, "huizhong-wiremesh.pages.dev  ·  Anping County, Hengshui City, Hebei Province, China", 9, False, (0.84, 0.94, 0.95))
    doc.text(W - ML - 120, H - 52, "01 / 06", 8, False, (0.70, 0.88, 0.91), align='right', width=120)

    # ---------- page 2: company profile
    new_page(doc, 2, total, "Company profile", "About Huizhong Wire Mesh", "A factory, not a trading company — wire drawing, welding and hot-dip galvanizing in-house.", 21)
    y = 130
    y = para(doc, y, "Hebei Huizhong Wire Mesh Products Co., Ltd. is a manufacturer of welded wire mesh, mining support mesh, fencing, gabion and slope protection nets based in Anping County, Hebei. Founded in 2018, we run 20 automatic mesh welding machines, 10 wire drawing machines and 1 hot-dip galvanizing line in a 10,000 m² workshop with 25 staff, giving a monthly capacity of 300 tons. We supply importers, distributors, contractors and project buyers in Europe, the Middle East, Southeast Asia, Central Asia, Russia and Mongolia.", 9.3, (0.24, 0.29, 0.35), lead=13.6)
    y += 8
    facts = CONTENT['company']['facts']
    # two-column fact list
    y = h2(doc, y, "Factory facts")
    half = (len(facts) + 1) // 2
    ystart = y
    for i, (lab, val) in enumerate(facts):
        col = 0 if i < half else 1
        x = ML + col * (CW / 2 + 8)
        yy = ystart + (i if col == 0 else i - half) * 30
        doc.text(x, yy, lab.upper(), 6.8, True, TEAL_DARK, spacing=0.5)
        lines = wrap(val, 8.5, CW / 2 - 16)[:2]
        for j, ln in enumerate(lines):
            doc.text(x, yy + 11 + j * 10, ln, 8.5, False, INK)
    y = ystart + half * 30 + 10
    y = h2(doc, y, "Why buyers choose us")
    y = bullets(doc, y, [f"{s['title']} — {s['text']}" for s in CONTENT['company']['strengths']], size=8.6, lead=11.8, gap=4)
    y += 6
    y = h2(doc, y, "Promises to every buyer")
    y = bullets(doc, y, [f"{p['title']} — {p['text']}" for p in CONTENT['company']['promises']], size=8.6, lead=11.8, gap=4)

    # ---------- page 3: materials & finishes + series overview
    new_page(doc, 3, total, "Materials, finishes & range", "Materials, coatings and product range", None, 21)
    y = 130
    y = h2(doc, y, "Materials")
    y = table(doc, y, ["Material", "Used for", "Finish options"], [120, 175, 208.28], [list(m) for m in CONTENT['company']['materials']], size=8.1)
    y += 14
    y = h2(doc, y, "Surface finishes")
    y = table(doc, y, ["Finish", "What it is", "Used on"], [120, 175, 208.28], [list(m) for m in CONTENT['company']['finishes']], size=8.1)
    y += 8
    y = para(doc, y, "Typical ranges for guidance. Exact coating weight, wire diameter tolerance and material grade are confirmed in your quotation.", 8.2, GREY, lead=11.6)
    y += 8
    y = h2(doc, y, "Five product series")
    rows = []
    for cat in SERIES_ORDER:
        rows.append([series_name(cat), SPECS['series'][cat]['short'], f"{len(PROD[cat]['items'])} products"])
    y = table(doc, y, ["Series", "Typical specification", "Items"], [150, 265, 88.28], rows, size=8.1)
    y += 10
    contact_block(doc, H - 46 - 128 - 4, "Ask for a quotation or a free sample")

    # ---------- pages 4-5: series details
    for idx, cats in enumerate([['wpjl', 'kycp'], ['hlwjl', 'dlw', 'bpfhw']]):
        pno = 4 + idx
        new_page(doc, pno, total, "Product range", "Series specifications", "Standard specifications per series — every item can be made to drawing or sample.", 21)
        y = 128
        for cat in cats:
            if y > H - 46 - 60:
                break
            ser = SPECS['series'][cat]
            doc.text(ML, y, series_name(cat), 13, True, TEAL_DARK)
            y += 15
            y = para(doc, y, PROD[cat]['intro'], 8.4, GREY, lead=11.6)
            y += 4
            rows = [[k, ser['rows'][k]] for k in SPEC_KEYS[:6]]
            y = table(doc, y, ["Item", "Specification"], [100, CW - 100], rows, size=7.9, head_size=7.2, pad=4)
            y += 12
        contact_block(doc, H - 46 - 128 - 4, "Send your specification for a quotation")

    # ---------- page 6: applications, quality, how to order, contact
    new_page(doc, 6, total, "Applications & ordering", "Where our mesh is used — and how to order", None, 21)
    y = 130
    y = h2(doc, y, "Applications")
    rows = []
    for a in CONTENT['applications']:
        rows.append([a['name'], a['intro']])
    y = table(doc, y, ["Application", "Typical use"], [150, CW - 150], rows, size=8.0)
    y += 12
    y = h2(doc, y, "Quality, documents and packing")
    y = bullets(doc, y, [f"{d[0]} — {d[1]}" for d in CONTENT['company']['documents']], size=8.3, lead=11.4, gap=3.5)
    y += 6
    y = h2(doc, y, "How to order")
    steps = ["Send your inquiry: product, wire diameter, mesh opening, panel or roll size, finish, quantity and destination port.",
             "We reply within 24 working hours with price, lead time and packing details (FOB / CFR / CIF Tianjin or Qingdao).",
             "Confirm the order with deposit; free standard samples or custom samples (about 7 working days) can be arranged first.",
             "Production, in-process inspection and photos or video before shipment; shipping documents include CO, Form A / E and fumigation certificate as required."]
    for i, s in enumerate(steps, 1):
        doc.text(ML, y, f"{i}.", 8.6, True, TEAL_DARK)
        for ln in wrap(s, 8.4, CW - 18):
            doc.text(ML + 16, y, ln, 8.4, False, (0.24, 0.29, 0.35))
            y += 11.6
        y += 3
    contact_block(doc, H - 46 - 128 - 4, "Contact us — reply within 24 working hours")
    doc.save(os.path.join(FILES, "huizhong-wire-mesh-catalog.pdf"))
    return doc


# ------------------------------------------------------------ logo
def build_logo():
    size = 512
    img = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, size - 1, size - 1], radius=96, fill=(14, 124, 138, 255))
    try:
        f1 = ImageFont.truetype('arialbd.ttf', 190)
        f2 = ImageFont.truetype('arialbd.ttf', 44)
    except Exception:
        f1 = f2 = ImageFont.load_default()
    # HZ
    t = 'HZ'
    bb = d.textbbox((0, 0), t, font=f1)
    d.text(((size - (bb[2] - bb[0])) / 2 - bb[0], 112 - bb[1]), t, font=f1, fill=(255, 255, 255, 255))
    # mesh grid motif
    for i in range(4):
        for j in range(4):
            d.rectangle([176 + i * 44, 330 + j * 26, 176 + i * 44 + 30, 330 + j * 26 + 16], outline=(255, 255, 255, 150), width=3)
    d.text((size / 2, 440), 'WIRE MESH', font=f2, fill=(214, 240, 243, 255), anchor='mm')
    img.save(os.path.join(OUT, 'assets', 'img', 'logo.png'))
    print('logo.png', os.path.getsize(os.path.join(OUT, 'assets', 'img', 'logo.png')))


if __name__ == '__main__':
    build_logo()
    for cat in SERIES_ORDER:
        build_datasheet(cat, 2)
    build_catalog()
    for fn in sorted(os.listdir(FILES)):
        print(fn, f"{os.path.getsize(os.path.join(FILES, fn))/1024:.0f} KB")
