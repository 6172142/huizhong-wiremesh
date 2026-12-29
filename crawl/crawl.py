import urllib.request, urllib.error, re, time, json, hashlib, os
from urllib.parse import urljoin, urlparse, urldefrag
from collections import deque, Counter

BASE = "http://www.aihuizhong.com"
HDR = {"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0 Safari/537.36","Accept-Language":"zh-CN,zh;q=0.9"}
SKIP_EXT = ('.jpg','.jpeg','.png','.gif','.css','.js','.ico','.svg','.xml','.zip','.rar','.pdf','.doc','.docx','.xls','.xlsx','.mp4','.woff','.ttf')

def fetch(url):
    req = urllib.request.Request(url, headers=HDR)
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            raw = r.read()
            code = r.status
    except urllib.error.HTTPError as e:
        return e.code, b""
    except Exception as e:
        return 0, b""
    for enc in ('utf-8','gb18030'):
        try: return code, raw.decode(enc)
        except: pass
    return code, raw.decode('utf-8','ignore')

def clean(t):
    t = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', ' ', t)
    t = re.sub(r'(?s)<!--.*?-->', ' ', t)
    return t

def text_of(html):
    t = clean(html)
    t = re.sub(r'(?s)<[^>]+>', '\n', t)
    lines = [re.sub(r'\s+',' ',l).strip() for l in t.split('\n')]
    return [l for l in lines if l]

seen = set()
q = deque(["/"])
pages = []
os.makedirs("pages", exist_ok=True)
while q and len(pages) < 600:
    path = q.popleft()
    url = urljoin(BASE, path)
    url = urldefrag(url)[0]
    if url in seen: continue
    seen.add(url)
    pu = urlparse(url)
    if pu.netloc.replace('www.','') != 'aihuizhong.com': continue
    p = pu.path
    if p.lower().endswith(SKIP_EXT): continue
    code, html = fetch(url)
    if code != 200 or not html:
        pages.append({"url":url,"path":p,"code":code}); continue
    title = re.search(r'(?is)<title>(.*?)</title>', html)
    kw = re.search(r'(?is)<meta[^>]+name=["\']keywords["\'][^>]+content=["\'](.*?)["\']', html)
    ds = re.search(r'(?is)<meta[^>]+name=["\']description["\'][^>]+content=["\'](.*?)["\']', html)
    lines = text_of(html)
    cn = sum(1 for l in lines for ch in l if '\u4e00' <= ch <= '\u9fff')
    pages.append({
        "url": url, "path": p, "code": code,
        "title": (title.group(1).strip() if title else ""),
        "keywords": (kw.group(1).strip() if kw else ""),
        "description": (ds.group(1).strip() if ds else ""),
        "h1": [re.sub(r'<[^>]+>','',x).strip() for x in re.findall(r'(?is)<h1[^>]*>(.*?)</h1>', html)],
        "cn_chars": cn, "lines": len(lines),
        "text": "\n".join(lines)
    })
    fn = "pages/" + (p.strip('/').replace('/','_') or 'home') + ".txt"
    open(fn,'w',encoding='utf-8').write(url+"\n"+"\n".join(lines))
    for m in re.findall(r'href=["\']([^"\'#]+)["\']', html):
        if m.startswith(('javascript:','mailto:','tel:','http://wpa.qq','https://','http://')) and not m.startswith(BASE): continue
        nxt = urljoin(url, m)
        nxt = urldefrag(nxt)[0]
        if urlparse(nxt).netloc.replace('www.','') == 'aihuizhong.com' and nxt not in seen:
            q.append(nxt)
    time.sleep(0.05)

json.dump(pages, open("pages.json","w",encoding="utf-8"), ensure_ascii=False, indent=1)
ok = [p for p in pages if p.get("code")==200]
print("total", len(pages), "ok", len(ok))
print("non200", [(p['path'],p['code']) for p in pages if p.get('code')!=200][:20])
c = Counter(p['path'].strip('/').split('/')[0] or '(root)' for p in ok)
print(c)
print("cn chars total", sum(p['cn_chars'] for p in ok))
