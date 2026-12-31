#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Local Chinese admin panel for the Huizhong Wire Mesh English site.

Run:    python crawl/admin_server.py
Open:   http://127.0.0.1:8090/
Login:  password in crawl/admin_config.json (default: huizhong2026)

Every save writes the JSON data files in crawl/, backs up the previous
version to crawl/_backup/, then runs crawl/build_site.py to regenerate en_site/.
"""
import json
import os
import re
import sys
import time
import shutil
import secrets
import threading
import subprocess
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, 'crawl')
EN_SITE = os.path.join(ROOT, 'en_site')
HOST = '127.0.0.1'
PORT = 8090
PREVIEW_URL = 'http://127.0.0.1:8080/'

ADMIN_CFG = os.path.join(CRAWL, 'admin_config.json')
BACKUP_DIR = os.path.join(CRAWL, '_backup')
DEFAULT_PASSWORD = 'huizhong2026'

FILES = {
    'content': 'en_content.json',
    'specs': 'en_specs.json',
    'products': 'en_products.json',
    'pages': 'en_pages.json',
    'articles': 'en_articles.json',
    'config': 'site_config.json',
}

SPEC_KEYS = ["Wire diameter", "Mesh opening", "Material", "Welding / weaving",
             "Surface finish", "Standard size", "Packing"]

SERIES_NAMES = {
    'wpjl': 'Welded Wire Mesh Panels 焊接网片',
    'kycp': 'Mining Products 矿用产品',
    'hlwjl': 'Fencing 围栏',
    'dlw': 'Gabion 石笼',
    'bpfhw': 'Slope Protection 边坡防护',
}

LABELS = {
    # ---- home
    'hero_kicker': '首屏眉题（小字）', 'hero_title': '首屏大标题', 'hero_text': '首屏简介',
    'hero_points': '首屏卖点列表', 'cta_primary': '主按钮文字', 'cta_secondary': '次按钮文字',
    'stats': '数据条（数字 + 说明）', 'faq_pick': '首页展示的 FAQ 问题（须与 FAQ 页的问题一致）',
    'series_title': '产品区标题', 'series_sub': '产品区副标题',
    'custom_title': '定制流程标题', 'custom_text': '定制流程说明', 'custom_steps': '定制步骤（序号/标题/说明）',
    'std_title': '标准 vs 定制 标题', 'std_sub': '标准 vs 定制 副标题', 'sample_title': '样品区标题',
    'applications_title': '应用场景区标题', 'applications_sub': '应用场景区副标题',
    'factory_title': '工厂区标题', 'factory_text': '工厂区说明',
    'trust_title': '质量文件区标题', 'trust_sub': '质量文件区说明',
    'blog_title': '博客区标题', 'faq_title': 'FAQ 区标题',
    'inquiry_title': '询盘区标题', 'inquiry_text': '询盘区说明',
    # ---- company
    'promises': '四大承诺', 'facts': '工厂事实（每行：项目 | 内容）', 'strengths': '六大优势',
    'markets': '出口市场', 'materials': '材质表（每行：材质 | 用途 | 表面处理）',
    'finishes': '表面处理表（每行：工艺 | 说明 | 适用产品）', 'documents': '质量与文件（每行：标题 | 说明）',
    'k': '图标标识（sample/quote/lead/moq）', 'title': '标题', 'text': '内容', 'no': '序号',
    'regions': '地区列表', 'note': '说明',
    # ---- specs
    'short': '规格摘要（卡片上一行字）', 'rows': '规格表', 'standard': '标准规格说明', 'moq': '起订量 MOQ',
    'lead': '交期（产品）/ 导语（页面）', 'features': '产品卖点列表', 'custom': '定制能力列表',
    'stock_note': '现货说明', 'faq': '问答',
    'Wire diameter': '丝径', 'Mesh opening': '网孔', 'Material': '材质',
    'Welding / weaving': '焊接 / 编织方式', 'Surface finish': '表面处理',
    'Standard size': '标准尺寸', 'Packing': '包装',
    # ---- faq
    'group': '分组名', 'items': '问答列表', 'q': '问题', 'a': '答案',
    # ---- guides / apps / articles
    'slug': '网址标识（勿改）', 'meta_title': 'SEO 标题', 'meta_description': 'SEO 描述',
    'date': '日期（YYYY-MM-DD）', 'category': '分类', 'excerpt': '摘要', 'image': '配图路径',
    'products': '关联产品（页面路径列表）', 'body': '正文', 'nav': '导航名', 'name': '名称',
    'h1': '页面大标题', 'intro': '简介', 'p': '段落', 'h2': '小标题', 'ul': '列表项',
    'table': '表格', 'head': '表头', 'rows2': '表格行',
    # ---- products / downloads / pages
    'summary': '产品简介', 'desc': '描述', 'file': '文件路径', 'meta': '文件信息',
    'caption': '说明文字', 'alt': '图片 ALT', 'lead_about': '导语',
    # ---- config
    'EMAIL': '邮箱（留空 = 页面不显示邮箱）', 'WHATSAPP': 'WhatsApp 号码（纯数字，如 8613292220020）',
    'WHATSAPP_LABEL': 'WhatsApp 显示号码', 'PHONE1': '电话 1（纯数字）', 'PHONE1_LABEL': '电话 1 显示',
    'PHONE2': '电话 2（纯数字）', 'PHONE2_LABEL': '电话 2 显示', 'QQ': 'QQ / 微信',
    'ADDRESS': '地址', 'ICP': '备案号', 'GEO_LAT': '纬度', 'GEO_LNG': '经度',
    'GA4_ID': 'GA4 统计 ID（G-XXXXXXXXXX）', 'GSC_VERIFY': 'Google Search Console 验证码',
    'SOCIAL': '社交链接', 'linkedin': 'LinkedIn', 'youtube': 'YouTube', 'facebook': 'Facebook',
}

MENU = [
    ('home', '/edit/home', '首页文案'),
    ('company', '/edit/company', '公司信息'),
    ('faq', '/edit/faq', 'FAQ 问答'),
    ('products', '/products', '产品规格与文案'),
    ('series', '/series', '系列页与默认值'),
    ('apps', '/apps', '应用场景'),
    ('guides', '/guides', '博客指南'),
    ('articles', '/articles', '老文章'),
    ('pages', '/pages', '案例与其他页面'),
    ('downloads', '/edit/downloads', '下载资料'),
    ('config', '/edit/config', '联系方式与设置'),
]

# ============================================================ storage helpers
SESSIONS = {}
SESSION_TTL = 12 * 3600
SAVE_LOCK = threading.Lock()


def admin_password():
    if os.path.exists(ADMIN_CFG):
        try:
            return json.load(open(ADMIN_CFG, encoding='utf-8')).get('password') or DEFAULT_PASSWORD
        except Exception:
            return DEFAULT_PASSWORD
    try:
        json.dump({'password': DEFAULT_PASSWORD}, open(ADMIN_CFG, 'w', encoding='utf-8'),
                  ensure_ascii=False, indent=1)
    except Exception:
        pass
    return DEFAULT_PASSWORD


def load_json(name):
    return json.load(open(os.path.join(CRAWL, name), encoding='utf-8'))


def set_in(obj, path, value):
    if not path:
        return value
    cur = obj
    for k in path[:-1]:
        if isinstance(cur, list):
            cur = cur[int(k)]
        else:
            if k not in cur or not isinstance(cur[k], (dict, list)):
                cur[k] = {}
            cur = cur[k]
    if isinstance(cur, list):
        cur[int(path[-1])] = value
    else:
        cur[path[-1]] = value
    return obj


def get_in(obj, path):
    cur = obj
    for k in path:
        cur = cur[int(k)] if isinstance(cur, list) else cur[k]
    return cur


def prune_backups(keep=40):
    try:
        files = sorted(os.listdir(BACKUP_DIR))
        while len(files) > keep:
            os.remove(os.path.join(BACKUP_DIR, files.pop(0)))
    except Exception:
        pass


def rebuild():
    try:
        r = subprocess.run([sys.executable, os.path.join(CRAWL, 'build_site.py')], cwd=ROOT,
                           capture_output=True, text=True, timeout=300,
                           encoding='utf-8', errors='replace')
    except Exception as ex:
        return False, str(ex)
    if r.returncode != 0:
        return False, ((r.stderr or '') + '\n' + (r.stdout or ''))[-1500:]
    out = r.stdout or ''
    m = re.search(r'pages written:\s*(\d+)', out)
    return True, ('已重新生成 %s 个页面' % m.group(1)) if m else '已重新生成页面'


def do_save(ops):
    if not isinstance(ops, list) or not ops:
        return False, '没有要保存的内容'
    with SAVE_LOCK:
        docs, originals = {}, {}
        for op in ops:
            fk = op.get('file')
            path = op.get('path') or []
            data = op.get('data')
            if fk not in FILES:
                return False, '未知数据文件: %s' % fk
            if fk not in docs:
                docs[fk] = load_json(FILES[fk])
            set_in(docs[fk], path, data)
        os.makedirs(BACKUP_DIR, exist_ok=True)
        ts = time.strftime('%Y%m%d-%H%M%S')
        for fk, doc in docs.items():
            p = os.path.join(CRAWL, FILES[fk])
            originals[fk] = open(p, 'rb').read()
            json.dump(doc, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
            try:
                shutil.copyfile(p, os.path.join(BACKUP_DIR, '%s.%s.bak' % (FILES[fk], ts)))
            except Exception:
                pass
        ok, msg = rebuild()
        if not ok:
            for fk, raw in originals.items():
                open(os.path.join(CRAWL, FILES[fk]), 'wb').write(raw)
            return False, '生成页面时出错，已恢复原文件：\n' + msg
        prune_backups()
        return True, '已保存并%s。刷新预览（Ctrl+F5）即可看到修改。' % msg.replace('已', '')


# ============================================================ data shaping
def norm_product_spec(path):
    sp = load_json('en_specs.json')
    cat = path.strip('/').split('/')[0]
    ser = sp['series'].get(cat, {})
    prod = sp['products'].get(path, {}) or {}
    srows = ser.get('rows', {}) or {}
    prows = prod.get('rows', {}) or {}
    rows = {}
    for k in SPEC_KEYS:
        rows[k] = prows.get(k) or srows.get(k, '')
    for k, v in prows.items():
        if k not in rows:
            rows[k] = v
    out = {
        'short': prod.get('short') or ser.get('short', ''),
        'rows': rows,
        'standard': prod.get('standard') or sp.get('defaults', {}).get('standard', ''),
        'moq': prod.get('moq') or sp.get('defaults', {}).get('moq', ''),
        'lead': prod.get('lead') or sp.get('defaults', {}).get('lead', ''),
        'features': prod.get('features') or [],
    }
    for k, v in prod.items():
        if k not in out:
            out[k] = v
    return out


def sec(file_key, path, label, hint='', data=None):
    if data is None:
        data = get_in(load_json(FILES[file_key]), path)
    return {'file': file_key, 'path': path, 'label': label, 'hint': hint, 'data': data}


def product_url(p):
    try:
        sys.path.insert(0, CRAWL)
        return None
    except Exception:
        return None


# ============================================================ HTML: shell
CSS = r"""
*{box-sizing:border-box}
body{margin:0;font:14px/1.6 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif;color:#0f1b2d;background:#f3f7f9}
a{color:#0e7c8a;text-decoration:none}
.top{display:flex;align-items:center;gap:16px;background:#0f1b2d;color:#fff;padding:0 20px;height:54px;position:sticky;top:0;z-index:20}
.top .brand{font-weight:700;font-size:15px;letter-spacing:.02em}
.top .right{margin-left:auto;display:flex;gap:12px;align-items:center}
.top .right a{color:#8fe3ea;font-size:13px}
.top .right button{background:rgba(255,255,255,.12);border:0;color:#fff;padding:6px 12px;border-radius:8px;cursor:pointer;font-size:13px}
.layout{display:flex;max-width:1340px;margin:0 auto;gap:22px;padding:22px}
.side{width:196px;flex:none;position:sticky;top:76px;align-self:flex-start}
.side a{display:block;padding:8px 12px;border-radius:8px;color:#33475b;font-size:13.5px;margin-bottom:2px}
.side a:hover{background:#e6f2f5}
.side a.on{background:#0e7c8a;color:#fff}
.main{flex:1;min-width:0;padding-bottom:60px}
h1{font-size:21px;margin:0 0 6px}
.hint{color:#5b6b7c;font-size:13px;margin:0 0 16px}
.sec{background:#fff;border:1px solid #dde7ec;border-radius:12px;padding:18px 20px;margin-bottom:18px}
.sec>h2{font-size:16px;margin:0 0 4px}
.sec>.shint{color:#7a8a9a;font-size:12.5px;margin-bottom:12px}
.fs{border:1px solid #e3ebf0;border-radius:10px;padding:10px 14px 12px;margin:12px 0;background:#fbfdfe}
.fs>legend{font-weight:600;font-size:13px;color:#0e7c8a;padding:0 6px}
.fs>legend .k{font-weight:400;color:#9aa8b6;font-size:11px;margin-left:6px}
.fld{margin:10px 0}
.fld>label{display:block;font-size:12.5px;font-weight:600;color:#33475b;margin-bottom:4px}
.fld>label .k{font-weight:400;color:#9aa8b6;font-size:11px;margin-left:6px}
.inp{width:100%;border:1px solid #cfdae2;border-radius:8px;padding:8px 10px;font:inherit;font-size:13.5px;background:#fff;color:#0f1b2d}
.inp:focus{outline:2px solid #9fdbe3;border-color:#0e7c8a}
.ta{resize:vertical;min-height:38px;line-height:1.55}
.row2{display:flex;gap:8px;align-items:flex-start;margin:6px 0}
.row2 .inp{flex:1}
.card{border:1px solid #dbe5ec;border-radius:10px;padding:10px 12px;margin:8px 0;background:#fff}
.card>.ch{display:flex;align-items:center;gap:8px;margin-bottom:2px}
.card>.ch b{font-size:13px;color:#0f1b2d;flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.btn{border:1px solid #cfdae2;background:#fff;border-radius:8px;padding:5px 10px;font-size:12.5px;cursor:pointer;color:#33475b;flex:none}
.btn:hover{border-color:#0e7c8a;color:#0e7c8a}
.btn.d{color:#b3261e}
.add{margin-top:8px;display:flex;gap:6px;flex-wrap:wrap}
.tag{display:inline-block;background:#e8f4f6;color:#0e7c8a;font-size:11px;font-weight:700;padding:2px 8px;border-radius:999px;flex:none}
.muted{color:#9aa8b6;font-size:12.5px}
.savebar{position:fixed;left:0;right:0;bottom:0;background:rgba(255,255,255,.95);border-top:1px solid #dde7ec;padding:10px 24px;display:flex;align-items:center;gap:14px;z-index:30;box-shadow:0 -6px 20px rgba(11,22,38,.06)}
.savebar .inner{max-width:1340px;margin:0 auto;width:100%;display:flex;align-items:center;gap:14px}
.savebar button.p{background:linear-gradient(135deg,#12a0b0,#0a606c);border:0;color:#fff;font-size:15px;font-weight:700;padding:11px 26px;border-radius:10px;cursor:pointer;box-shadow:0 8px 20px rgba(14,124,138,.25)}
.savebar button.p:disabled{opacity:.6}
#status{font-size:13.5px;color:#0e7c8a;white-space:pre-wrap}
#status.err{color:#b3261e}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.dcard{background:#fff;border:1px solid #dde7ec;border-radius:12px;padding:16px 18px;display:block;color:inherit}
.dcard:hover{border-color:#0e7c8a;box-shadow:0 10px 24px rgba(11,22,38,.08)}
.dcard b{display:block;font-size:15px;margin-bottom:3px}
.dcard small{color:#6b7c8d;font-size:12.5px}
.dcard .cnt{float:right;background:#e8f4f6;color:#0e7c8a;font-size:11.5px;font-weight:700;padding:2px 9px;border-radius:999px}
.list a.item{display:flex;align-items:center;gap:10px;background:#fff;border:1px solid #dde7ec;border-radius:10px;padding:10px 14px;margin-bottom:8px;color:inherit}
.list a.item:hover{border-color:#0e7c8a}
.list a.item b{font-size:14px}
.list a.item small{color:#7a8a9a;font-size:12px;margin-left:auto;text-align:right}
.gtitle{font-size:13px;font-weight:700;color:#0e7c8a;margin:20px 0 8px;letter-spacing:.02em}
.login{max-width:380px;margin:12vh auto;background:#fff;border:1px solid #dde7ec;border-radius:16px;padding:30px;box-shadow:0 20px 50px rgba(11,22,38,.08)}
.login h1{font-size:20px;margin-bottom:4px}
.login p{color:#6b7c8d;font-size:13px;margin:0 0 18px}
.login input{width:100%;border:1px solid #cfdae2;border-radius:10px;padding:11px 12px;font:inherit;margin-bottom:12px}
.login button{width:100%;background:linear-gradient(135deg,#12a0b0,#0a606c);border:0;color:#fff;font-size:15px;font-weight:700;padding:12px;border-radius:10px;cursor:pointer}
.login .err{color:#b3261e;font-size:13px;min-height:20px;margin-top:8px}
@media (max-width:900px){.layout{flex-direction:column}.side{width:auto;position:static;display:flex;flex-wrap:wrap;gap:4px}.grid{grid-template-columns:1fr 1fr}}
"""


def shell(title, active, content, extra=''):
    side = ''.join(
        '<a class="%s" href="%s">%s</a>' % ('on' if k == active else '', href, name)
        for k, href, name in MENU)
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>%s · 惠中英文站后台</title><style>%s</style></head><body>'
        '<div class="top"><div class="brand">惠中英文站 · 管理后台</div>'
        '<div class="right"><a href="%s" target="_blank">打开预览 ↗</a>'
        '<button type="button" onclick="doLogout()">退出</button></div></div>'
        '<div class="layout"><aside class="side">%s</aside><main class="main">%s</main></div>'
        '<script>function doLogout(){fetch("/api/logout",{method:"POST"}).then(function(){location.href="/";});}</script>'
        '%s</body></html>'
    ) % (title, CSS, PREVIEW_URL, side, content, extra)


def login_html():
    return (
        '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1">'
        '<title>登录 · 惠中英文站后台</title><style>%s</style></head><body>'
        '<div class="login"><h1>惠中英文站 · 管理后台</h1>'
        '<p>请输入管理密码。默认密码：huizhong2026（可在 crawl/admin_config.json 修改）</p>'
        '<input id="pw" type="password" placeholder="管理密码" autofocus>'
        '<button type="button" id="go">登 录</button><div class="err" id="err"></div></div>'
        '<script>'
        'function go(){var p=document.getElementById("pw").value;'
        'fetch("/api/login",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({password:p})})'
        '.then(function(r){return r.json();}).then(function(j){if(j.ok){location.href="/";}else{document.getElementById("err").textContent=j.message||"密码不正确";}});}'
        'document.getElementById("go").onclick=go;'
        'document.getElementById("pw").addEventListener("keydown",function(e){if(e.key==="Enter")go();});'
        '</script></body></html>'
    ) % CSS


# ============================================================ HTML: pages
def dashboard():
    c = load_json('en_content.json')
    s = load_json('en_specs.json')
    pr = load_json('en_products.json')
    art = load_json('en_articles.json')
    n_prod = sum(len(v['items']) for v in pr.values())
    n_faq = sum(len(g['items']) for g in c['faq_center'])
    cards = [
        ('/edit/home', '首页文案', '首屏标题、卖点、各板块标题与文案、首页 FAQ', '26 项'),
        ('/edit/company', '公司信息', '四大承诺、工厂事实、六大优势、材质/表面处理表、质量文件', '7 组'),
        ('/edit/faq', 'FAQ 问答', '首页与 FAQ 页的问答，%d 个问题' % n_faq, '%d 组' % len(c['faq_center'])),
        ('/products', '产品规格与文案', '48 款产品的规格表、MOQ、交期、卖点、简介、描述', '%d 款' % n_prod),
        ('/series', '系列页与默认值', '5 个系列页的摘要、定制能力、FAQ 与全局默认值', '5 系列'),
        ('/apps', '应用场景', '6 个应用落地页（标题、简介、正文、FAQ）', '6 页'),
        ('/guides', '博客指南', '新写的 6 篇长尾 SEO 指南', '6 篇'),
        ('/articles', '老文章', '原中文站翻译过来的 14 篇文章', '%d 篇' % len(art)),
        ('/pages', '案例与其他页面', '关于我们、工厂、联系、案例、导航与页脚文字', '6 组'),
        ('/edit/downloads', '下载资料', 'Datasheet 与目录 PDF 的名称和说明', '6 项'),
        ('/edit/config', '联系方式与设置', 'WhatsApp、电话、QQ、地址、邮箱、GA4、GSC、社交链接', '15 项'),
    ]
    html = ['<h1>内容管理</h1>',
            '<p class="hint">选择要修改的部分 → 改完点底部「保存并生成页面」→ 自动重新生成静态页，刷新预览即可看到。修改前的数据会自动备份在 crawl/_backup/。</p>',
            '<div class="grid">']
    for href, title, desc, cnt in cards:
        html.append('<a class="dcard" href="%s"><span class="cnt">%s</span><b>%s</b><small>%s</small></a>' % (href, cnt, title, desc))
    html.append('</div>')
    html.append('<div class="sec" style="margin-top:22px"><h2>数据文件（高级）</h2>'
                '<p class="shint">所有内容保存在 crawl/*.json，每次保存都会备份到 crawl/_backup/。'
                '如需重新生成页面而不改内容，点下面的按钮。</p>'
                '<button class="btn" type="button" onclick="doRebuild(this)">仅重新生成页面</button>'
                ' <span id="status"></span></div>')
    html.append('<div class="sec" style="margin-top:22px"><h2>发布到线上</h2>'
                '<p class="shint">把本地改好的内容推送到 GitHub，Cloudflare Pages 会自动重新部署，约 1 分钟生效。'
                '发布前会自动重新生成页面并做质量检查。</p>'
                '<button class="p" type="button" onclick="doPublish(this)">🚀 发布到线上</button>'
                ' <span id="pubstatus"></span>'
                '<pre id="publog" style="display:none;margin-top:12px;padding:12px;background:#f6f7f9;'
                'border:1px solid #e3e6ea;border-radius:8px;font-size:12px;line-height:1.6;'
                'white-space:pre-wrap;max-height:260px;overflow:auto"></pre></div>')
    extra = ('<script>function doRebuild(btn){btn.disabled=true;var st=document.getElementById("status");'
             'st.className="";st.textContent="正在生成…";'
             'fetch("/api/rebuild",{method:"POST"}).then(function(r){return r.json();}).then(function(j){'
             'st.className=j.ok?"":"err";st.textContent=(j.ok?"":"出错：")+j.message;btn.disabled=false;});}'
             'function doPublish(btn){btn.disabled=true;var st=document.getElementById("pubstatus");'
             'var log=document.getElementById("publog");log.style.display="block";log.textContent="";'
             'st.className="";st.textContent="正在发布，请勿关闭页面（约 1 分钟）…";'
             'fetch("/api/publish",{method:"POST"}).then(function(r){return r.json();}).then(function(j){'
             'st.className=j.ok?"":"err";st.textContent=j.message;log.textContent=j.log||"";'
             'btn.disabled=false;}).catch(function(e){st.className="err";st.textContent="发布请求失败："+e;btn.disabled=false;});}'
             '</script>')
    return shell('内容管理', '', '\n'.join(html), extra)


def list_page(active, title, hint, groups, extra=''):
    html = ['<h1>%s</h1>' % title, '<p class="hint">%s</p>' % hint, '<div class="list">']
    for gtitle, items in groups:
        html.append('<div class="gtitle">%s</div>' % gtitle)
        for label, sub, href in items:
            html.append('<a class="item" href="%s"><b>%s</b><small>%s</small></a>' % (href, label, sub))
    html.append('</div>')
    return shell(title, active, '\n'.join(html), extra)


def editor_page(active, title, hint, sections):
    parts = ['<h1>%s</h1>' % title, '<p class="hint">%s</p>' % hint, '<div id="sections"></div>']
    for i, s in enumerate(sections):
        parts.append('<div class="sec" data-sec="%d"><h2>%s</h2><div class="shint">%s</div><div class="secbody"></div></div>'
                     % (i, s['label'], s.get('hint', '')))
    parts.append('<div class="savebar"><div class="inner"><button class="p" type="button" id="save">保存并生成页面</button>'
                 '<button class="btn" type="button" id="reload">放弃修改</button>'
                 '<span id="status"></span></div></div>')
    payload = json.dumps(sections, ensure_ascii=False).replace('</', '<\\/')
    labels = json.dumps(LABELS, ensure_ascii=False).replace('</', '<\\/')
    extra = ('<script>window.__SECTIONS__ = %s; window.__LABELS__ = %s;</script>\n<script>%s</script>'
             % (payload, labels, EDITOR_JS))
    return shell(title, active, '\n'.join(parts), extra)


EDITOR_JS = r"""
(function () {
  var SECTIONS = window.__SECTIONS__ || [];
  var LABELS = window.__LABELS__ || {};
  var state = SECTIONS.map(function (s) { return JSON.parse(JSON.stringify(s.data)); });
  var LONG_KEYS = {text:1, body:1, summary:1, desc:1, excerpt:1, meta_description:1, intro:1,
    lead:1, note:1, a:1, title:1, meta_title:1, h1:1, ADDRESS:1, hero_text:1, custom_text:1,
    factory_text:1, inquiry_text:1, series_sub:1, std_sub:1, applications_sub:1, trust_sub:1,
    stock_note:1, standard:1, moq:1, hero_kicker:1};

  function label(k) { return LABELS[k] || k; }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function isObj(v) { return v && typeof v === 'object' && !Array.isArray(v); }
  function isLong(k, v) { return (typeof v === 'string' && v.length > 64) || !!LONG_KEYS[k]; }

  function getPath(si, path) {
    var o = state[si];
    for (var i = 0; i < path.length; i++) o = o[path[i]];
    return o;
  }
  function setPath(si, path, val) {
    if (!path.length) { state[si] = val; return; }
    var o = state[si];
    for (var i = 0; i < path.length - 1; i++) o = o[path[i]];
    o[path[path.length - 1]] = val;
  }
  function blankLike(o) {
    if (Array.isArray(o)) return o.map(blankLike);
    if (isObj(o)) { var r = {}; Object.keys(o).forEach(function (k) { r[k] = blankLike(o[k]); }); return r; }
    if (typeof o === 'number') return 0;
    return '';
  }

  function makeInput(val, k, onInput) {
    if (typeof val === 'number') {
      var n = el('input', 'inp'); n.type = 'number'; n.step = 'any'; n.value = val;
      n.addEventListener('input', function () { onInput(n.value === '' ? 0 : parseFloat(n.value)); });
      return n;
    }
    if (isLong(k, val)) {
      var ta = el('textarea', 'inp ta');
      ta.rows = Math.min(14, Math.max(2, Math.ceil(String(val || '').length / 72) + 1));
      ta.value = val == null ? '' : val;
      ta.addEventListener('input', function () { onInput(ta.value); });
      return ta;
    }
    var inp = el('input', 'inp'); inp.type = 'text'; inp.value = val == null ? '' : val;
    inp.addEventListener('input', function () { onInput(inp.value); });
    return inp;
  }

  function addBtn(host, text, fn) {
    var b = el('button', 'btn', text); b.type = 'button';
    b.addEventListener('click', fn);
    host.appendChild(b);
  }

  function renderSection(si) {
    var host = document.querySelector('[data-sec="' + si + '"] .secbody');
    if (!host) return;
    host.innerHTML = '';
    renderInto(host, state[si], [], null, si);
  }

  function renderField(obj, k, path, si) {
    var v = obj[k];
    var wrap = el('div', 'fld');
    if (Array.isArray(v) || isObj(v)) {
      var fs = el('fieldset', 'fs');
      var lg = el('legend');
      lg.appendChild(document.createTextNode(label(k)));
      lg.appendChild(el('span', 'k', k));
      fs.appendChild(lg);
      renderInto(fs, v, path, k, si);
      wrap.appendChild(fs);
      return wrap;
    }
    var lb = el('label');
    lb.appendChild(document.createTextNode(label(k)));
    lb.appendChild(el('span', 'k', k));
    wrap.appendChild(lb);
    wrap.appendChild(makeInput(v, k, function (nv) { obj[k] = nv; }));
    return wrap;
  }

  function renderCard(item, path, idx, si) {
    var card = el('div', 'card');
    var ch = el('div', 'ch');
    var t = item.title || item.name || item.q || item.group || item.label || item.no || '';
    ch.appendChild(el('b', null, (idx + 1) + '. ' + String(t).slice(0, 70)));
    var arr = getPath(si, path.slice(0, -1));
    var pos = path[path.length - 1];
    var up = el('button', 'btn', '↑'); up.type = 'button';
    up.addEventListener('click', function () { if (pos > 0) { var x = arr.splice(pos, 1)[0]; arr.splice(pos - 1, 0, x); renderSection(si); } });
    var dn = el('button', 'btn', '↓'); dn.type = 'button';
    dn.addEventListener('click', function () { if (pos < arr.length - 1) { var x = arr.splice(pos, 1)[0]; arr.splice(pos + 1, 0, x); renderSection(si); } });
    var del = el('button', 'btn d', '删除'); del.type = 'button';
    del.addEventListener('click', function () { if (confirm('确定删除这一项吗？')) { arr.splice(pos, 1); renderSection(si); } });
    ch.appendChild(up); ch.appendChild(dn); ch.appendChild(del);
    card.appendChild(ch);
    renderInto(card, item, path, null, si);
    return card;
  }

  var BLOCK_ADD = [
    ['+ 段落', { p: [''] }],
    ['+ 小标题 + 段落', { h2: '', p: [''] }],
    ['+ 小标题 + 列表', { h2: '', ul: [''] }],
    ['+ 小标题 + 表格', { h2: '', table: { head: ['', ''], rows: [['', '']] } }]
  ];

  function renderBlocks(host, path, si) {
    var arr = getPath(si, path);
    arr.forEach(function (b, idx) {
      var card = el('div', 'card');
      var ch = el('div', 'ch');
      var kind = b.table ? '小标题 + 表格' : b.ul ? '小标题 + 列表' : b.h2 ? '小标题 + 段落' : '段落';
      ch.appendChild(el('span', 'tag', kind));
      ch.appendChild(el('span', '', ''));
      ch.firstChild.style.flex = 'none';
      var up = el('button', 'btn', '↑'); up.type = 'button';
      up.addEventListener('click', function () { if (idx > 0) { var x = arr.splice(idx, 1)[0]; arr.splice(idx - 1, 0, x); renderSection(si); } });
      var dn = el('button', 'btn', '↓'); dn.type = 'button';
      dn.addEventListener('click', function () { if (idx < arr.length - 1) { var x = arr.splice(idx, 1)[0]; arr.splice(idx + 1, 0, x); renderSection(si); } });
      var del = el('button', 'btn d', '删除'); del.type = 'button';
      del.addEventListener('click', function () { if (confirm('确定删除这个内容块吗？')) { arr.splice(idx, 1); renderSection(si); } });
      ch.appendChild(up); ch.appendChild(dn); ch.appendChild(del);
      card.appendChild(ch);
      Object.keys(b).forEach(function (k) {
        var f = el('div', 'fld');
        if (k === 'h2') {
          f.appendChild(el('label', null, '小标题'));
          f.appendChild(makeInput(b.h2, 'h2', function (v) { b.h2 = v; }));
        } else if (k === 'p' || k === 'ul') {
          f.appendChild(el('label', null, k === 'p' ? '段落（每条一段）' : '列表项（每条一项）'));
          var sub = el('div');
          renderInto(sub, b[k], path.concat([idx, k]), k, si);
          f.appendChild(sub);
        } else if (k === 'table') {
          f.appendChild(el('label', null, '表格 — 表头一行，每行用 | 分隔'));
          var head = el('input', 'inp'); head.type = 'text';
          head.value = (b.table.head || []).join(' | ');
          head.addEventListener('input', function () {
            b.table.head = head.value.split('|').map(function (x) { return x.trim(); });
          });
          f.appendChild(head);
          (b.table.rows || []).forEach(function (row, ri) {
            var r = el('div', 'row2');
            var inp = el('input', 'inp'); inp.type = 'text'; inp.value = row.join(' | ');
            inp.addEventListener('input', function () {
              b.table.rows[ri] = inp.value.split('|').map(function (x) { return x.trim(); });
            });
            var d = el('button', 'btn d', '删除'); d.type = 'button';
            d.addEventListener('click', function () { b.table.rows.splice(ri, 1); renderSection(si); });
            r.appendChild(inp); r.appendChild(d); f.appendChild(r);
          });
          addBtn(f, '+ 添加一行', function () {
            b.table.rows = b.table.rows || [];
            b.table.rows.push((b.table.head || []).map(function () { return ''; }));
            renderSection(si);
          });
        }
        card.appendChild(f);
      });
      host.appendChild(card);
    });
    var bar = el('div', 'add');
    BLOCK_ADD.forEach(function (pair) {
      addBtn(bar, pair[0], function () {
        arr.push(JSON.parse(JSON.stringify(pair[1])));
        renderSection(si);
      });
    });
    host.appendChild(bar);
  }

  function renderInto(host, val, path, key, si) {
    if (Array.isArray(val)) {
      if (key === 'body' && val.length && val.every(isObj)) { renderBlocks(host, path, si); return; }
      if (!val.length) host.appendChild(el('div', 'muted', '（空）'));
      var isRows = val.length && val.every(Array.isArray);
      if (isRows) {
        val.forEach(function (row, idx) {
          var f = el('div', 'row2');
          var inp = el('input', 'inp'); inp.type = 'text'; inp.value = row.join(' | ');
          inp.addEventListener('input', function () {
            setPath(si, path.concat([idx]), inp.value.split('|').map(function (x) { return x.trim(); }));
          });
          var d = el('button', 'btn d', '删除'); d.type = 'button';
          d.addEventListener('click', function () { val.splice(idx, 1); renderSection(si); });
          f.appendChild(inp); f.appendChild(d);
          host.appendChild(f);
        });
        var bar1 = el('div', 'add');
        addBtn(bar1, '+ 添加一行', function () {
          val.push(val.length ? val[val.length - 1].map(function () { return ''; }) : ['']);
          renderSection(si);
        });
        host.appendChild(bar1);
      } else if (val.every(function (x) { return typeof x === 'string' || typeof x === 'number'; })) {
        val.forEach(function (item, idx) {
          var row = el('div', 'row2');
          row.appendChild(makeInput(item, key, function (v) { setPath(si, path.concat([idx]), v); }));
          var d = el('button', 'btn d', '删除'); d.type = 'button';
          d.addEventListener('click', function () { val.splice(idx, 1); renderSection(si); });
          row.appendChild(d);
          host.appendChild(row);
        });
        var bar2 = el('div', 'add');
        addBtn(bar2, '+ 添加一项', function () { val.push(''); renderSection(si); });
        host.appendChild(bar2);
      } else if (val.every(isObj)) {
        val.forEach(function (item, idx) {
          host.appendChild(renderCard(item, path.concat([idx]), idx, si));
        });
        var bar3 = el('div', 'add');
        addBtn(bar3, '+ 添加一项', function () {
          val.push(val.length ? blankLike(val[val.length - 1]) : {});
          renderSection(si);
        });
        host.appendChild(bar3);
      } else {
        var ta = el('textarea', 'inp ta'); ta.rows = 6; ta.value = JSON.stringify(val, null, 1);
        ta.addEventListener('change', function () {
          try { setPath(si, path, JSON.parse(ta.value)); } catch (e) { alert('JSON 格式错误：' + e.message); }
        });
        host.appendChild(ta);
      }
      return;
    }
    if (isObj(val)) {
      Object.keys(val).forEach(function (k) {
        host.appendChild(renderField(val, k, path.concat([k]), si));
      });
      return;
    }
    host.appendChild(makeInput(val, key, function (v) { setPath(si, path, v); }));
  }

  function init() {
    SECTIONS.forEach(function (s, si) { renderSection(si); });
    var status = document.getElementById('status');
    var saveBtn = document.getElementById('save');
    if (saveBtn) saveBtn.addEventListener('click', function () {
      saveBtn.disabled = true;
      status.className = '';
      status.textContent = '正在保存并生成页面…';
      var ops = SECTIONS.map(function (s, i) { return { file: s.file, path: s.path, data: state[i] }; });
      fetch('/api/save', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ ops: ops }) })
        .then(function (r) { return r.json(); })
        .then(function (j) {
          status.className = j.ok ? '' : 'err';
          status.textContent = (j.ok ? '' : '保存失败：') + j.message;
          saveBtn.disabled = false;
        })
        .catch(function (e) { status.className = 'err'; status.textContent = '请求失败：' + e; saveBtn.disabled = false; });
    });
    var rl = document.getElementById('reload');
    if (rl) rl.addEventListener('click', function () { location.reload(); });
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init); else init();
})();
"""

# ============================================================ page builders
def page_home():
    c = load_json('en_content.json')
    sections = [sec('content', ['home'], '首页文案（en_content.json → home）',
                    '首屏标题/卖点、产品区、定制流程、应用、工厂、质量、博客、FAQ、询盘区文字。')]
    return '首页文案', '修改后点底部「保存并生成页面」。英文文案会被浏览器自动翻译成中文显示，属正常现象。', sections


def page_company():
    c = load_json('en_content.json')
    sections = [sec('content', ['company'], '公司信息（en_content.json → company）',
                    '四大承诺、工厂事实、六大优势、出口市场、材质表、表面处理表、质量与文件。')]
    return '公司信息', '这些内容会显示在首页、关于我们、工厂页等位置。', sections


def page_faq():
    c = load_json('en_content.json')
    sections = [sec('content', ['faq_center'], 'FAQ 问答（%d 组 / %d 问）' % (
        len(c['faq_center']), sum(len(g['items']) for g in c['faq_center'])),
        '每个分组下可增删改问答。改问题文字后，首页「faq_pick」里对应的文字也要同步改，否则首页会回退为前 6 问。')]
    return 'FAQ 问答', '这些问答会显示在 FAQ 页、首页以及对应产品/应用页的结构化数据里。', sections


def page_downloads():
    return '下载资料', '编辑 Datasheet 与产品目录的名称、说明和文件信息。', [
        sec('content', ['downloads'], '下载资料（en_content.json → downloads）', '文件本身在 en_site/assets/files/，修改文件名后请同步修改「文件路径」。')]


def page_config():
    return '联系方式与设置', '修改后会同步到全站页眉、页脚、联系页、WhatsApp 按钮和结构化数据。', [
        sec('config', [], '联系方式与站点设置（crawl/site_config.json）', '邮箱留空时页面不显示邮箱；WhatsApp 号码填纯数字。')]


def page_defaults():
    return '默认规格（Standard / MOQ / 交期）', '产品未单独填写时使用的默认值。', [
        sec('specs', ['defaults'], '默认值（en_specs.json → defaults）', '')]


def page_series(c):
    sp = load_json('en_specs.json')
    if c not in sp['series']:
        return None
    sections = [sec('specs', ['series', c], '系列：%s' % SERIES_NAMES.get(c, c),
                    'short 是系列卡片上的一行规格摘要；rows 是系列默认规格表（产品没单独填时使用）；custom 是定制能力列表；faq 是系列页 FAQ。')]
    return '系列页：%s' % SERIES_NAMES.get(c, c), '修改系列默认规格会影响该系列下所有未单独设置规格的产品。', sections


def page_product(p):
    pr = load_json('en_products.json')
    cat = p.strip('/').split('/')[0]
    if cat not in pr or p not in pr[cat]['items']:
        return None
    it = pr[cat]['items'][p]
    spec = norm_product_spec(p)
    sections = [
        sec('specs', ['products', p], '产品规格（en_specs.json → products["%s"]）' % p,
            '规格表默认显示的是系列默认值 + 该产品覆盖值。修改后保存即可。', data=spec),
        sec('products', [cat, 'items', p], '产品文案：%s' % it['name'],
            'name = 产品名称（修改会改变产品网址，旧链接会失效，非必要请勿改）；summary = 卡片/列表简介；body = 产品详情段落。'),
    ]
    return '产品：%s' % it['name'], '所属系列：%s' % SERIES_NAMES.get(cat, cat), sections


def page_app(i):
    c = load_json('en_content.json')
    if i < 0 or i >= len(c['applications']):
        return None
    a = c['applications'][i]
    sections = [sec('content', ['applications', i], '应用场景：%s' % a.get('name', ''),
                    'slug 是网址标识（勿改）；body 是正文内容块；faq 是页面 FAQ。')]
    return '应用场景：%s' % a.get('name', ''), '网址：/applications/%s/' % a.get('slug', ''), sections


def page_guide(i):
    c = load_json('en_content.json')
    if i < 0 or i >= len(c['guides']):
        return None
    g = c['guides'][i]
    sections = [sec('content', ['guides', i], '博客指南：%s' % g.get('title', ''),
                    'slug 是网址标识（勿改）；body 是正文内容块（段落 / 小标题 / 列表 / 表格）。')]
    return '博客指南：%s' % g.get('title', ''), '网址：/blog/%s/' % g.get('slug', ''), sections


def page_article(p):
    art = load_json('en_articles.json')
    if p not in art:
        return None
    a = art[p]
    sections = [sec('articles', [p], '老文章：%s' % a.get('title', ''),
                    'title 是文章标题（修改会改变文章网址，旧链接会失效，非必要请勿改）；body 是段落列表。')]
    return '老文章：%s' % a.get('title', ''), '', sections


PAGE_KEYS = [
    ('about', '关于我们 About'),
    ('factory', '工厂页 Factory'),
    ('contact', '联系页 Contact'),
    ('cases', '案例页 Cases'),
    ('site', '站点信息（品牌/电话/地址）'),
    ('ui', '界面文字（导航/按钮/页脚）'),
]


def page_pages(k):
    pg = load_json('en_pages.json')
    if k not in pg:
        return None
    title = dict(PAGE_KEYS).get(k, k)
    sections = [sec('pages', [k], '页面数据：%s（en_pages.json → %s）' % (title, k), '')]
    return '页面：%s' % title, '', sections


def list_products():
    pr = load_json('en_products.json')
    sp = load_json('en_specs.json')
    groups = []
    for c in ['wpjl', 'kycp', 'hlwjl', 'dlw', 'bpfhw']:
        items = []
        for p, it in pr[c]['items'].items():
            s = sp['products'].get(p, {})
            items.append((it['name'], p, '/edit/product?p=%s' % urllib.parse.quote(p)))
        groups.append(('%s（%d 款）' % (SERIES_NAMES.get(c, c), len(items)), items))
    return list_page('products', '产品规格与文案', '点一个产品进入编辑：规格表、MOQ、交期、卖点、简介、详情段落。', groups)


def list_series():
    sp = load_json('en_specs.json')
    pr = load_json('en_products.json')
    groups = [('5 个系列', [
        (SERIES_NAMES.get(c, c), '点击编辑', '/edit/series?c=%s' % c) for c in ['wpjl', 'kycp', 'hlwjl', 'dlw', 'bpfhw']
    ]), ('全局默认值', [
        ('Standard / MOQ / 交期 默认值', '所有产品通用', '/edit/defaults')
    ])]
    return list_page('series', '系列页与默认值', '编辑系列页的摘要、默认规格、定制能力列表和 FAQ。', groups)


def list_apps():
    c = load_json('en_content.json')
    groups = [('应用场景页（6 个）', [
        (a.get('name', ''), '/applications/%s/' % a.get('slug', ''), '/edit/app?i=%d' % i)
        for i, a in enumerate(c['applications'])
    ])]
    return list_page('apps', '应用场景', '每个应用页都是长尾 SEO 落地页：标题、简介、正文、FAQ。', groups)


def list_guides():
    c = load_json('en_content.json')
    groups = [('博客指南（%d 篇）' % len(c['guides']), [
        (g.get('title', ''), g.get('date', ''), '/edit/guide?i=%d' % i)
        for i, g in enumerate(c['guides'])
    ])]
    hint = ('新写的长尾 SEO 文章（网址 /blog/文章slug/）。新文章可以先点下面按钮建一篇空白的，'
            '再把标题、摘要、正文填进去；也可以让小腾写好后你来这里微调。'
            '改完点「保存并生成页面」，再点后台首页的「发布到线上」。'
            '<br><button class="p" type="button" id="newguide" style="margin-top:10px">＋ 新建一篇空白文章</button>')
    extra = ('<script>document.getElementById("newguide").onclick=function(){'
             'var b=this;b.disabled=true;b.textContent="正在创建…";'
             'fetch("/api/new-guide",{method:"POST",headers:{"Content-Type":"application/json"},body:"{}"})'
             '.then(function(r){return r.json();}).then(function(j){'
             'if(j.ok){location.href="/edit/guide?i="+j.index;}'
             'else{alert(j.message||"创建失败");b.disabled=false;b.textContent="＋ 新建一篇空白文章";}});};</script>')
    return list_page('guides', '博客指南', hint, groups, extra)


def list_articles():
    art = load_json('en_articles.json')
    ext = {r['path']: r for r in load_json('extracted.json')}
    items = []
    for p, a in art.items():
        d = ext.get(p, {}).get('date') or ''
        items.append((a.get('title', p), d, '/edit/article?p=%s' % urllib.parse.quote(p)))
    return list_page('articles', '老文章', '从原中文站翻译的 14 篇文章，可修改标题、摘要和段落。', [('文章（14 篇）', items)])


def list_pages():
    groups = [('页面', [(name, k, '/edit/page?k=%s' % k) for k, name in PAGE_KEYS])]
    return list_page('pages', '案例与其他页面', '关于我们、工厂页、联系页、案例、站点信息与界面文字。', groups)


# ============================================================ HTTP handler
class Handler(BaseHTTPRequestHandler):
    server_version = 'HZAdmin/1.0'

    def log_message(self, fmt, *args):
        sys.stderr.write('[admin] %s\n' % (fmt % args))

    # ---- helpers
    def _send(self, code, body, ctype='text/html; charset=utf-8', headers=None):
        if isinstance(body, str):
            body = body.encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except Exception:
            pass

    def _json(self, obj, code=200, headers=None):
        self._send(code, json.dumps(obj, ensure_ascii=False), 'application/json; charset=utf-8', headers)

    def _redirect(self, loc, headers=None):
        self.send_response(302)
        self.send_header('Location', loc)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.end_headers()

    def _authed(self):
        m = re.search(r'hz_admin=([A-Za-z0-9_\-]+)', self.headers.get('Cookie', ''))
        if not m:
            return False
        exp = SESSIONS.get(m.group(1))
        if not exp or exp < time.time():
            SESSIONS.pop(m.group(1), None)
            return False
        return True

    def _body(self):
        n = int(self.headers.get('Content-Length') or 0)
        raw = self.rfile.read(n) if n else b'{}'
        try:
            return json.loads(raw.decode('utf-8'))
        except Exception:
            return {}

    def _q(self, qs, k, default=None):
        v = qs.get(k)
        return v[0] if v else default

    # ---- GET
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        path, qs = u.path, urllib.parse.parse_qs(u.query)
        try:
            if path == '/favicon.ico':
                return self._send(204, b'')
            if path == '/':
                if not self._authed():
                    return self._send(200, login_html())
                return self._send(200, dashboard())
            if not self._authed():
                return self._redirect('/')

            html = None
            if path == '/edit/home':
                t, h, s = page_home(); html = editor_page('home', t, h, s)
            elif path == '/edit/company':
                t, h, s = page_company(); html = editor_page('company', t, h, s)
            elif path == '/edit/faq':
                t, h, s = page_faq(); html = editor_page('faq', t, h, s)
            elif path == '/edit/downloads':
                t, h, s = page_downloads(); html = editor_page('downloads', t, h, s)
            elif path == '/edit/config':
                t, h, s = page_config(); html = editor_page('config', t, h, s)
            elif path == '/edit/defaults':
                t, h, s = page_defaults(); html = editor_page('series', t, h, s)
            elif path == '/edit/series':
                r = page_series(self._q(qs, 'c', ''))
                if r:
                    t, h, s = r; html = editor_page('series', t, h, s)
            elif path == '/edit/product':
                r = page_product(self._q(qs, 'p', ''))
                if r:
                    t, h, s = r; html = editor_page('products', t, h, s)
            elif path == '/edit/app':
                try:
                    r = page_app(int(self._q(qs, 'i', '-1')))
                except ValueError:
                    r = None
                if r:
                    t, h, s = r; html = editor_page('apps', t, h, s)
            elif path == '/edit/guide':
                try:
                    r = page_guide(int(self._q(qs, 'i', '-1')))
                except ValueError:
                    r = None
                if r:
                    t, h, s = r; html = editor_page('guides', t, h, s)
            elif path == '/edit/article':
                r = page_article(self._q(qs, 'p', ''))
                if r:
                    t, h, s = r; html = editor_page('articles', t, h, s)
            elif path == '/edit/page':
                r = page_pages(self._q(qs, 'k', ''))
                if r:
                    t, h, s = r; html = editor_page('pages', t, h, s)
            elif path == '/products':
                html = list_products()
            elif path == '/series':
                html = list_series()
            elif path == '/apps':
                html = list_apps()
            elif path == '/guides':
                html = list_guides()
            elif path == '/articles':
                html = list_articles()
            elif path == '/pages':
                html = list_pages()

            if html is None:
                return self._send(404, '<h1 style="font-family:sans-serif;padding:40px">404 找不到这个页面</h1>')
            return self._send(200, html)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            return self._send(500, '<pre style="padding:30px;font:13px monospace">%s</pre>' % ex)

    # ---- POST
    def do_POST(self):
        u = urllib.parse.urlparse(self.path)
        try:
            if u.path == '/api/login':
                body = self._body()
                pw = str(body.get('password') or '')
                if pw == admin_password():
                    tok = secrets.token_urlsafe(24)
                    SESSIONS[tok] = time.time() + SESSION_TTL
                    return self._json({'ok': True}, 200,
                                      {'Set-Cookie': 'hz_admin=%s; HttpOnly; Path=/; Max-Age=43200' % tok})
                return self._json({'ok': False, 'message': '密码不正确'})
            if u.path == '/api/logout':
                m = re.search(r'hz_admin=([A-Za-z0-9_\-]+)', self.headers.get('Cookie', ''))
                if m:
                    SESSIONS.pop(m.group(1), None)
                return self._json({'ok': True}, 200, {'Set-Cookie': 'hz_admin=; HttpOnly; Path=/; Max-Age=0'})
            if not self._authed():
                return self._json({'ok': False, 'message': '未登录，请刷新页面重新登录'}, 401)
            if u.path == '/api/save':
                body = self._body()
                ok, msg = do_save(body.get('ops'))
                return self._json({'ok': ok, 'message': msg})
            if u.path == '/api/rebuild':
                ok, msg = rebuild()
                return self._json({'ok': ok, 'message': msg})
            if u.path == '/api/new-guide':
                with SAVE_LOCK:
                    c = load_json('en_content.json')
                    guides = c.setdefault('guides', [])
                    existing = {g.get('slug') for g in guides}
                    base = 'new-guide-' + time.strftime('%Y%m%d')
                    slug, n = base, 2
                    while slug in existing:
                        slug = '%s-%d' % (base, n)
                        n += 1
                    guide = {
                        'slug': slug,
                        'title': 'New article title',
                        'meta_title': 'New article title | Huizhong Wire Mesh',
                        'meta_description': '',
                        'date': time.strftime('%Y-%m-%d'),
                        'category': 'Buying Guide',
                        'excerpt': '',
                        'image': '',
                        'products': [],
                        'body': [{'p': ['Write the introduction here.']}],
                    }
                    guides.insert(0, guide)
                    p = os.path.join(CRAWL, 'en_content.json')
                    raw = open(p, 'rb').read()
                    json.dump(c, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
                    ok, msg = rebuild()
                    if not ok:
                        open(p, 'wb').write(raw)
                        return self._json({'ok': False, 'message': '生成页面时出错，已恢复原文件：\n' + msg})
                    return self._json({'ok': True, 'index': 0, 'slug': slug})
            if u.path == '/api/publish':
                try:
                    r = subprocess.run([sys.executable, os.path.join(CRAWL, 'publish.py')], cwd=ROOT,
                                       capture_output=True, timeout=420,
                                       encoding='utf-8', errors='replace')
                    text = ((r.stdout or '') + '\n' + (r.stderr or '')).strip()
                    ok = r.returncode == 0
                    msg = '发布成功，线上已更新 ✓' if ok else '发布未完成，请看下方日志'
                    return self._json({'ok': ok, 'message': msg, 'log': text[-4000:]})
                except Exception as ex:
                    return self._json({'ok': False, 'message': '发布出错', 'log': str(ex)})
            return self._json({'ok': False, 'message': 'not found'}, 404)
        except Exception as ex:
            import traceback
            traceback.print_exc()
            return self._json({'ok': False, 'message': str(ex)}, 500)


def main():
    admin_password()  # make sure config exists
    srv = ThreadingHTTPServer((HOST, PORT), Handler)
    print('Huizhong admin panel:  http://%s:%d/' % (HOST, PORT))
    print('Default password: %s (stored in crawl/admin_config.json)' % DEFAULT_PASSWORD)
    print('Preview site: %s' % PREVIEW_URL)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()


if __name__ == '__main__':
    main()
