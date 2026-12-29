# -*- coding: utf-8 -*-
"""Build a single bilingual comparison document (HTML) for all translated pages."""
import json, os, html, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, 'crawl')
OUT = os.path.join(ROOT, '惠中官网中英翻译对照文档.html')

EXT = {r['path']: r for r in json.load(open(os.path.join(CRAWL, 'extracted.json'), encoding='utf-8'))}
PROD = json.load(open(os.path.join(CRAWL, 'en_products.json'), encoding='utf-8'))
ART = json.load(open(os.path.join(CRAWL, 'en_articles.json'), encoding='utf-8'))
P = json.load(open(os.path.join(CRAWL, 'en_pages.json'), encoding='utf-8'))

def e(s):
    return html.escape(str(s), quote=False)

def ps(arr, cls='p'):
    return ''.join(f'<p class="{cls}">{e(x)}</p>' for x in arr) if arr else ''

SERIES_ORDER = ['wpjl', 'kycp', 'hlwjl', 'dlw', 'bpfhw']
CAT_NAME = {'wpjl': '网片系列', 'kycp': '矿用产品', 'hlwjl': '护栏网系列', 'dlw': '石笼网', 'bpfhw': '边坡防护网',
            'jszc': '新闻中心', 'nnxd': '技术支持', 'cgal': '成功案例', 'coyl': '厂区一览'}
TYPE_CN = {'product': '产品页', 'article': '文章页', 'gallery': '图片页', 'listing': '列表页', 'page': '单页', 'home': '首页'}

entries = []   # list of dict(sec, no, title_en, type, url_zh, url_en, rows=[(field, zh, en)])

def add(sec, typ, url_zh, title_en, rows, extra=''):
    entries.append({'sec': sec, 'typ': typ, 'url_zh': url_zh, 'url_en': '/en' + ('/' if url_zh == '/' else url_zh),
                    'title_en': title_en, 'rows': rows, 'extra': extra})

# ---------------- HOME
h = P['home']
home_rows = [
    ('顶部欢迎语', '欢迎来到【惠中金属丝网】网站', 'Welcome to Huizhong Wire Mesh'),
    ('顶部热线', '24小时咨询热线：13292220020 / 15614895552', '24/7: +86 132 9222 0020 · QQ: 139967575'),
    ('主导航', '网站首页 / 企业介绍 / 产品展示 / 成功案例 / 新闻中心 / 厂区一览 / 技术支持 / 联系我们',
     'Home / About Us / Products / Case Studies / News / Factory / Technical Support / Contact Us'),
    ('首屏标题', '（原站为 4 张中文 Banner 轮播图，无文字标题）',
     h['hero_kicker'] + '｜' + h['hero_title']),
    ('首屏说明', '（原文无对应段落，由站内产品与公司信息提炼）', h['hero_text']),
    ('首屏按钮', '了解更多产品详细信息 / 立即咨询', 'View Products / Contact Us'),
    ('数据条', '（英文版新增的站内事实概览）', '5 Product series · 48 Standard products · 2 Direct sales lines · Custom sizes to sample or drawing'),
    ('产品中心', '产品中心 Product Center：网片系列 / 矿用产品 / 护栏网系列 / 石笼网 / 边坡防护网',
     'Product Center: Wire Mesh Panels / Mining Products / Fencing / Gabion / Slope Protection'),
    ('热销产品', '建筑网片 / 钢筋焊接网片 / 矿用焊接网片 / 地暖网片 / 矿用支护网 / 矿用勾花网 / 煤矿支护网 / 聚氨酯钢丝筛网',
     'Construction Welded Wire Mesh Panel / Welded Rebar Mesh Panel / Mining Welded Wire Mesh Panel / Floor Heating Wire Mesh Panel / Mining Support Mesh / Mining Chain Link Mesh / Coal Mine Support Mesh / Polyurethane-Coated Steel Wire Screen'),
    ('口号', '诚信经营 质量为本——产品合格是我们的责任，品质卓越是我们的贡献',
     'Integrity in Business, Quality First — product conformity is our responsibility; excellence in quality is our contribution.'),
    ('优势 01', '真材实料 打造行业标杆品牌——资深技术团队坐镇，可根据实际情况灵活应对各种棘手难题，独家提供解决方案。拥有多台先进机械设备具备大批量生产能力；交通便利，运输方便。',
     'Genuine Materials, Benchmark Quality — An experienced technical team is on site to respond flexibly to difficult problems and provide dedicated solutions. Multiple advanced machines support large-volume production, and our location offers convenient transport.'),
    ('优势 02', '严格品质监管流程给您品质百分之百保证——质量稳定：实行全过程质量监控，细致入微，全方位监测；价格合理：高效内部成本控制，减少了开支，让利于客户；交货便捷：先进生产流水线，充足的备货，缩短了交货期！',
     'Strict Quality Control at Every Step — Stable quality: full-process quality monitoring with detailed, all-round inspection. Fair pricing: efficient internal cost control reduces expenses and passes the savings to customers. Fast delivery: advanced production lines and ample stock shorten lead times.'),
    ('优势 03', '供货及时，拥有完善的服务体系——产品规格齐全，使用寿命长，超高性价比，材料加固，经久耐用。销售-配送-质量跟踪一条龙服务模式，专业的服务团队，第1时间响应请求。',
     'Timely Supply and a Complete Service System — A full range of specifications, long service life, high cost-performance, reinforced materials and durable construction. A one-stop service model covering sales, delivery and quality follow-up, with a professional team responding to requests at the first opportunity.'),
    ('公司简介', '河北惠中金属丝网制品有限公司位于闻名的“中国丝网之乡”－安平县……本公司主要生产网片系列、矿用网片、护栏网等产品……特殊规格可按样品、视图纸制造，产品深受新老客户好评。',
     h['about_lead'] + ' ' + h['about_text']),
    ('厂区实景 / 常见问题 / 新闻 / 页脚', '厂区实景 ×6；常见问题 ×6；新闻中心与技术支持文章列表；页脚：惠中金属丝网 / 咨询热线 / 服务热线 / 技术支持：千猫网络 / 联系地址 / 备案号 冀ICP备2020025734号-1 / 扫一扫添加微信 / 返回顶部 / 在线咨询',
     'Inside Our Factory ×6; FAQ ×6; News & Technical Support lists; footer: Huizhong Wire Mesh / hotlines / Website support: Qianmao Network / address / ICP Filing No. 冀ICP备2020025734号-1 / Scan to add us on WeChat / Back to Top / Chat Online'),
]
add('一、首页', 'home', '/', h['hero_title'], home_rows)

# ---------------- ABOUT
a = P['about']; r = EXT['/qyjs.html']
add('二、公司单页', 'page', '/qyjs.html', a['h1'], [
    ('页面标题', '企业介绍', a['h1']),
    ('导语', '（英文版新增的一句话摘要，取自原文地理位置信息）', a['lead']),
    ('正文', ps(r['body']), ps(a['body'])),
    ('要点栏', '（英文版把原文中的地理与产品信息整理为 6 条事实）', 'Location / Airport / Seaport / Railway / Main products / Custom work'),
    ('说明', '原文“公司产品**应用于”“务实进去”已分别还原为 widely used in、pragmatic and enterprising', '—'),
])
# ---------------- CONTACT
c = P['contact']; r = EXT['/ljwm.html']
add('二、公司单页', 'page', '/ljwm.html', c['h1'], [
    ('页面标题', '联系我们', c['h1']),
    ('联系方式', ps(r['body']), 'Sales – Manager Hui: +86 132 9222 0020｜Sales – Manager Wang: +86 156 1489 5552｜QQ: 139967575｜Address: ' + P['site']['address']),
    ('导语', '（原文无）', c['lead']),
    ('询盘提示', '（原文无，英文版新增）', c['enquiry_title'] + ': ' + '; '.join(c['enquiry_items'])),
])

# ---------------- PRODUCTS OVERVIEW + SERIES
add('三、产品列表与栏目页', 'listing', '/cpzs', 'All Products', [
    ('页面标题', '产品展示（原站分 4 页，每页 12 个产品）', 'All Products（48 个产品合并为 1 页，按 5 个系列分组）'),
    ('导语', '（原列表页无正文）', '48 products in five series: welded wire mesh panels, mining products, fencing, gabion and slope protection.'),
    ('说明', '/cpzs/index_2.html、index_3.html、index_4.html 为重复分页，已合并至 /en/cpzs/，未单独生成页面', '—'),
])
for cat in SERIES_ORDER:
    m = PROD[cat]
    add('三、产品列表与栏目页', 'listing', '/' + cat, m['name'], [
        ('栏目名', CAT_NAME[cat], m['name'] + '（导航名：' + m['nav'] + '）'),
        ('栏目导语', '（原栏目页只有产品列表，无正文；英文导语仅基于该系列产品名撰写，未新增事实）', m['intro']),
        ('包含产品', '、'.join(PROD[cat]['items'][p]['name'] for p in []) or '共 ' + str(len(m['items'])) + ' 个产品', '共 ' + str(len(m['items'])) + ' 个英文产品页，见下一节'),
    ])

# ---------------- PRODUCTS
for cat in SERIES_ORDER:
    for pth, it in PROD[cat]['items'].items():
        r = EXT[pth]
        add('四、产品详情页 · ' + CAT_NAME[cat], 'product', pth, it['name'], [
            ('产品名称', r['name'], it['name']),
            ('摘要', '（英文版新增的一句话摘要，取自原文首段）', it['summary']),
            ('Meta Title', '—', f"{it['name']} | Huizhong Wire Mesh"),
            ('Meta Description', '—', it['summary']),
            ('正文', ps(r['body']), ps(it['body'])),
        ])

# ---------------- NEWS / TECH
def art_entries(cat, sec):
    rows = [x for x in EXT.values() if x['type'] == 'article' and x['cat'] == cat]
    for r in rows:
        a2 = ART[r['path']]
        add(sec, 'article', r['path'], a2['title'], [
            ('文章标题', r['name'], a2['title']),
            ('日期 / 栏目', r.get('date', ''), ('News' if cat == 'jszc' else 'Technical Support') + ' · ' + r.get('date', '')),
            ('摘要', '（原文无摘要，英文版新增）', a2['excerpt']),
            ('正文', ps(r['body']), ps(a2['body'])),
        ])
add('五、新闻中心（8 篇）', 'listing', '/jszc', 'News', [
    ('栏目名', '新闻中心', 'News'),
    ('导语', '（原栏目页只有文章列表，无正文）', 'Guides and know-how from our workshop in Anping'),
    ('包含文章', '共 8 篇文章', '共 8 篇英文文章，见下'),
])
art_entries('jszc', '五、新闻中心（8 篇）')
add('六、技术支持（6 篇）', 'listing', '/nnxd', 'Technical Support', [
    ('栏目名', '技术支持', 'Technical Support'),
    ('导语', '（原栏目页只有文章列表，无正文）', 'Guides and know-how from our workshop in Anping'),
    ('包含文章', '共 6 篇文章', '共 6 篇英文文章，见下'),
])
art_entries('nnxd', '六、技术支持（6 篇）')

# ---------------- CASES / FACTORY
for key, sec, path in (('cases', '七、成功案例（9 页）', '/cgal'), ('factory', '八、厂区一览（6 页）', '/coyl')):
    meta = P[key]
    add(sec, 'listing', path, meta['h1'], [
        ('栏目名', ('成功案例' if key == 'cases' else '厂区一览'), meta['h1']),
        ('栏目导语', '（原栏目页只有图片列表，无正文）', meta['intro']),
    ])
    for pth, it in meta['items'].items():
        r = EXT[pth]
        zh_note = '（原文该页只有标题和图片，没有正文）'
        add(sec, 'gallery', pth, it['name'], [
            ('标题', r['name'], it['name']),
            ('图注', zh_note, it['caption']),
            ('图片 Alt', '（原文图片 Alt 为中文标题）', it['alt']),
            ('备注', '英文图注为看图补写，未虚构项目名称、客户、地点或数据', '—'),
        ])

# ---------------- merged pages note
merged = [
    ('/cpzs/index_2.html', '产品展示第 2 页', '已合并至英文 /en/cpzs/（全部 48 个产品一页展示）'),
    ('/cpzs/index_3.html', '产品展示第 3 页', '已合并至英文 /en/cpzs/'),
    ('/cpzs/index_4.html', '产品展示第 4 页', '已合并至英文 /en/cpzs/'),
    ('/hlwjl/index_2.html', '护栏网系列第 2 页', '已合并至英文 /en/hlwjl/（17 个护栏产品同页展示）'),
]

# ---------------- stats
n_prod = sum(len(PROD[c]['items']) for c in SERIES_ORDER)
n_art = sum(1 for x in EXT.values() if x['type'] == 'article')
n_gal = sum(1 for x in EXT.values() if x['type'] == 'gallery')
sec_order = []
for en in entries:
    if en['sec'] not in sec_order:
        sec_order.append(en['sec'])
sec_count = {s: sum(1 for x in entries if x['sec'] == s) for s in sec_order}

CSS = '''
@page { size: A4; margin: 14mm 12mm; }
* { box-sizing: border-box; }
body { font-family: "Microsoft YaHei", "PingFang SC", "Segoe UI", Arial, sans-serif; color: #1c2733; font-size: 10.5pt; line-height: 1.65; margin: 0; background: #fff; }
.wrap { max-width: 1040px; margin: 0 auto; padding: 28px 30px 60px; }
.cover { border-top: 6px solid #0e7c8a; padding: 26px 0 18px; margin-bottom: 10px; }
.cover .kicker { color: #0e7c8a; font-size: 10pt; letter-spacing: 2px; font-weight: bold; margin: 0 0 8px; }
.cover h1 { font-size: 24pt; margin: 0 0 8px; color: #0b1626; line-height: 1.3; }
.cover .sub { color: #5c6a7c; font-size: 11pt; margin: 0 0 14px; }
.cover .meta { color: #5c6a7c; font-size: 9.5pt; border-top: 1px solid #dfe6ee; padding-top: 10px; }
.stats { width: 100%; border-collapse: collapse; margin: 14px 0 6px; }
.stats td { width: 25%; border: 1px solid #dfe6ee; padding: 10px 12px; background: #f5f8fa; }
.stats b { display: block; font-size: 16pt; color: #0e7c8a; line-height: 1.2; }
.stats span { font-size: 9pt; color: #5c6a7c; }
h2.sec { font-size: 15pt; color: #0b1626; border-left: 5px solid #0e7c8a; padding: 4px 0 4px 12px; margin: 30px 0 6px; }
.sec-note { color: #5c6a7c; font-size: 9.5pt; margin: 0 0 12px 17px; }
.toc { width: 100%; border-collapse: collapse; margin: 8px 0 14px; font-size: 10pt; }
.toc td { border-bottom: 1px dotted #c9d3de; padding: 6px 4px; }
.toc td.r { text-align: right; color: #5c6a7c; width: 70px; }
.card { border: 1px solid #d9e1ea; border-radius: 4px; margin: 0 0 16px; page-break-inside: auto; }
.card-h { background: #0b1626; color: #fff; padding: 8px 12px; }
.card-h .no { display: inline-block; background: #0e7c8a; color: #fff; font-weight: bold; font-size: 9pt; padding: 1px 7px; margin-right: 8px; border-radius: 2px; }
.card-h .t { font-weight: bold; font-size: 11pt; }
.card-h .tag { float: right; font-size: 8.5pt; color: #a9c6cd; padding-top: 3px; }
.card-sub { background: #f0f5f7; color: #4b5b6b; font-size: 8.8pt; padding: 5px 12px; border-bottom: 1px solid #d9e1ea; }
.card-sub span { margin-right: 16px; }
table.cmp { width: 100%; border-collapse: collapse; table-layout: fixed; }
table.cmp th { background: #f5f8fa; font-size: 8.8pt; color: #5c6a7c; text-align: left; padding: 5px 10px; border-bottom: 1px solid #d9e1ea; font-weight: normal; }
table.cmp td { vertical-align: top; padding: 8px 10px; border-bottom: 1px solid #e8edf3; word-wrap: break-word; }
table.cmp tr:last-child td { border-bottom: 0; }
table.cmp td.f { width: 13%; color: #5c6a7c; font-size: 9pt; background: #fafcfd; }
table.cmp td.zh { width: 41%; color: #24303d; font-size: 9.8pt; }
table.cmp td.en { width: 46%; color: #102a3a; font-size: 9.8pt; background: #fbfdfe; }
table.cmp p { margin: 0 0 6px; }
table.cmp p:last-child { margin-bottom: 0; }
.note { background: #fff8ec; border: 1px solid #f1d9a8; padding: 10px 14px; font-size: 9.5pt; color: #5a4a2a; margin: 12px 0 18px; }
.note b { color: #8a5a00; }
.legend { font-size: 9.3pt; color: #5c6a7c; margin: 6px 0 0; }
.foot { margin-top: 26px; border-top: 1px solid #dfe6ee; padding-top: 10px; font-size: 9pt; color: #7b8a9a; }
.pb { page-break-before: always; }
@media print { .wrap { padding: 0; max-width: none; } }
'''

out = []
out.append('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8"><title>惠中官网中英文翻译对照文档</title><style>' + CSS + '</style></head><body><div class="wrap">')

# cover
out.append(f'''<div class="cover">
<p class="kicker">HUIZHONG WIRE MESH · TRANSLATION REFERENCE</p>
<h1>河北惠中金属丝网官网<br>中英文翻译对照文档</h1>
<p class="sub">www.aihuizhong.com 全站 94 页 · 逐页中文原文与英文译文对照 · 供审校与上传核对使用</p>
<table class="stats"><tr>
<td><b>{len(entries) + len(merged)}</b><span>原站页面（含 4 个合并页）</span></td>
<td><b>{len(entries)}</b><span>已生成英文页面（含 404 页共 91 个）</span></td>
<td><b>{n_prod}</b><span>产品详情页</span></td>
<td><b>{n_art} + {n_gal}</b><span>文章页 + 图片页</span></td>
</tr></table>
<p class="meta">公司：河北惠中金属丝网制品有限公司（Hebei Huizhong Wire Mesh Products Co., Ltd.）　|　英文站地址：https://www.aihuizhong.com/en/　|　文档生成日期：2026-12-24</p>
</div>''')

# how to read + toc
toc = ''.join(f'<tr><td>{e(s)}</td><td class="r">{sec_count[s]} 页</td></tr>' for s in sec_order)
out.append(f'''<h2 class="sec">使用说明</h2>
<p class="legend">1. 每个页面一张对照卡片：深色标题栏是英文页面标题，副栏是原中文 URL 与英文 URL；表格左列为中文字段、中列为中文原文、右列为英文译文。<br>
2. 标有“（原文无）”或“（英文版新增）”的，是原文没有、为英文站补写的摘要/导语/图注，均基于原文事实，未虚构参数、认证、客户或业绩。<br>
3. 产品名、栏目名与术语全站统一；48 个产品的英文名以本表为准。<br>
4. 第 4 个合并页（产品分页 3 页、护栏第 2 页）不单独生成英文页面，说明见文末。</p>
<h2 class="sec">目录</h2>
<table class="toc">{toc}</table>
<div class="note"><b>翻译处理记录：</b>① 原文 9 处 “**” 屏蔽词按上下文还原（广泛 / 永久 / 确保 / 最低 等）；② 修正笔误：“务实进去”→“务实进取”、“编制”→“编织”；③ 删除原文中与产品无关的 SEO 垃圾词（如“武汉家装公司”等）；④ 原文“钨丝”“pingfang”等明显笔误按上下文译为 steel wire / N/mm²；⑤ 公司英文名统一为 Hebei Huizhong Wire Mesh Products Co., Ltd.，品牌简称 Huizhong Wire Mesh。</div>
''')

cur_sec = None
for i, en in enumerate(entries, 1):
    if en['sec'] != cur_sec:
        cur_sec = en['sec']
        cls = ' class="pb"' if cur_sec.startswith(('四、', '五、', '七、')) else ''
        out.append(f'<h2 class="sec"{cls}>{e(cur_sec)}</h2>')
    rows = ''.join(
        f'<tr><td class="f">{e(f)}</td><td class="zh">{zh if zh.startswith("<p") else e(zh)}</td><td class="en">{en_ if en_.startswith("<p") else e(en_)}</td></tr>'
        for f, zh, en_ in en['rows'])
    out.append(f'''<div class="card">
<div class="card-h"><span class="tag">{e(TYPE_CN[en['typ']])}</span><span class="no">#{i:02d}</span><span class="t">{e(en['title_en'])}</span></div>
<div class="card-sub"><span>中文：{e(en['url_zh'])}</span><span>英文：{e(en['url_en'])}</span></div>
<table class="cmp"><tr><th>字段</th><th>中文原文</th><th>English translation</th></tr>{rows}</table>
</div>''')

# merged note
out.append(f'''<h2 class="sec">九、已合并页面（不单独生成英文页）</h2>
<table class="toc">
<tr><td style="font-weight:bold">原中文 URL</td><td style="font-weight:bold">原页面</td><td style="font-weight:bold">处理方式</td></tr>
{''.join(f'<tr><td>{e(u)}</td><td>{e(n)}</td><td>{e(m)}</td></tr>' for u, n, m in merged)}
</table>
<p class="legend">以上 4 页均为原站重复列表页（同一批产品的分页），合并后不影响内容完整性，且避免英文站出现重复内容。原站其余 90 个页面均已生成对应英文页（另有 404.html 与 sitemap.xml）。</p>
<div class="foot">河北惠中金属丝网制品有限公司 · 英文站翻译对照文档 · 生成于 2026-12-24 · 配套文件：en_site/（可上传英文站）、惠中英文站翻译对照表.csv（表格版）</div>
</div></body></html>''')

open(OUT, 'w', encoding='utf-8').write('\n'.join(out))
print('written', OUT, 'entries', len(entries), 'size KB', round(os.path.getsize(OUT) / 1024, 1))
print(sec_order)
