import json, re, os, subprocess, time, hashlib
from urllib.parse import urljoin

BASE="http://www.aihuizhong.com"
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/131.0.0.0 Safari/537.36"
pages=[p for p in json.load(open('pages.json',encoding='utf-8')) if p.get('code')==200]
os.makedirs('raw',exist_ok=True)

def fetch(path):
    fn='raw/'+ (path.strip('/').replace('/','_') or 'home')
    if not fn.endswith('.html'): fn+='.html'
    if not os.path.exists(fn) or os.path.getsize(fn)<500:
        subprocess.run(["curl","-sSL","-m","25","-A",UA,BASE+path,"-o",fn])
        time.sleep(0.05)
    return open(fn,encoding='utf-8',errors='ignore').read()

def strip_scripts(t):
    t=re.sub(r'(?is)<script.*?</script>','',t)
    t=re.sub(r'(?is)<style.*?</style>','',t)
    t=re.sub(r'(?s)<!--.*?-->','',t)
    return t

def text_of(html):
    t=re.sub(r'(?is)<br\s*/?>','\n',html)
    t=re.sub(r'(?is)</p>','\n',t)
    t=re.sub(r'(?s)<[^>]+>',' ',t)
    t=t.replace('&nbsp;',' ').replace('&amp;','&').replace('&quot;','"').replace('&#39;',"'").replace('&lt;','<').replace('&gt;','>')
    lines=[re.sub(r'[ \t\u3000]+',' ',l).strip() for l in t.split('\n')]
    return [l for l in lines if l and l not in ('&nbsp;',)]

def imgs(html):
    out=[]
    for m in re.finditer(r'<img[^>]+>',html):
        tag=m.group(0)
        s=re.search(r'src="([^"]+)"',tag)
        if not s: continue
        src=s.group(1)
        if src.startswith('/skin/') or src.startswith('/upfile/20200914/1600048556194496'): continue
        if src not in out: out.append(src)
    return out

def right_part(t):
    i=t.find('<div class="right">'); j=t.find('<div class="f_bj">')
    return t[i:j] if i>=0 else ''

result=[]
for p in pages:
    path=p['path']; t=fetch(path); r=strip_scripts(right_part(t))
    seg=path.strip('/').split('/')
    cat=seg[0] if path!='/' else 'home'
    is_detail = len(seg)==2 and seg[1].endswith('.html') and not seg[1].startswith('index_') and path not in ('/qyjs.html','/ljwm.html')
    rec={'path':path,'cat':cat}
    # breadcrumb
    crumb=re.search(r'(?is)<div class="plccrumb">(.*?)</div>',r)
    rec['breadcrumb']=[(a,b) for a,b in re.findall(r"<a href='([^']+)'[^>]*>(.*?)</a>",crumb.group(1))] if crumb else []
    if path=='/':
        rec['type']='home'
    elif path in ('/qyjs.html','/ljwm.html'):
        rec['type']='page'
        body=re.search(r'(?is)<div class="about_page">(.*?)</div>\s*</div>',r)
        rec['body']=text_of(re.sub(r'(?is)<img[^>]+>','',body.group(1))) if body else []
        rec['images']=imgs(r)
    elif is_detail:
        h1=re.search(r'(?is)<h1[^>]*>(.*?)</h1>',r)
        rec['name']=re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',h1.group(1))).strip() if h1 else ''
        rec['images']=imgs(r)
        if cat in ('wpjl','kycp','hlwjl','dlw','bpfhw'):
            rec['type']='product'
            body=re.search(r'(?is)<div class="proinfo">(.*?)</div>\s*</div>',r)
            bodyhtml=body.group(1) if body else ''
            # remove gallery imgs (they are also in images); keep paragraph text
            rec['body']=text_of(re.sub(r'(?is)<img[^>]+>','',bodyhtml))
        elif cat in ('jszc','nnxd'):
            rec['type']='article'
            d=re.search(r'添加时间：\s*([\d-]+)',r); rec['date']=d.group(1) if d else ''
            body=re.search(r'(?is)<div class="news_page">(.*?)</div>',r)
            rec['body']=text_of(body.group(1)) if body else []
        else:
            rec['type']='gallery'
            rec['body']=[]
    else:
        # listing
        rec['type']='listing'
        items=[]
        for m in re.finditer(r'(?is)<dl class="pd_list_dl">(.*?)</dl>',r):
            blk=m.group(1)
            a=re.search(r'<a href="([^"]+)" title="([^"]*)"',blk)
            img=re.search(r'<img src="([^"]+)"',blk)
            sp=re.search(r'<span>(.*?)</span>',blk,re.S)
            if a: items.append({'url':a.group(1),'name':a.group(2),'img':img.group(1) if img else '','summary':re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',sp.group(1))).strip() if sp else ''})
        if not items:
            for m in re.finditer(r'(?is)<li>\s*<h4><b>(\d+)</b><span>([\d-]+)</span></h4>\s*<p><b><a href="([^"]+)"[^>]*>(.*?)</a></b>\s*<span>(.*?)</span>',r):
                items.append({'day':m.group(1),'ym':m.group(2),'url':m.group(3),'name':m.group(4),'summary':re.sub(r'\s+',' ',re.sub(r'<[^>]+>','',m.group(5))).strip()})
        rec['items']=items
        rec['body']=[]
    result.append(rec)

json.dump(result,open('extracted.json','w',encoding='utf-8'),ensure_ascii=False,indent=1)
from collections import Counter
print(Counter(r['type'] for r in result))
print('missing body products:',[r['path'] for r in result if r['type']=='product' and not r.get('body')])
print('listing counts:',[(r['path'],len(r.get('items',[]))) for r in result if r['type']=='listing'])
print('articles:',[(r['path'],r.get('date'),len(r.get('body',[]))) for r in result if r['type']=='article'])
print('gallery imgs:',[(r['path'],len(r.get('images',[]))) for r in result if r['type']=='gallery'])
print('sample product:',json.dumps([r for r in result if r['path']=='/wpjl/96.html'][0],ensure_ascii=False)[:900])
