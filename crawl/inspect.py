import subprocess, re, sys, os
UA="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
for u in sys.argv[1:]:
    if os.path.exists('_s.html'): os.remove('_s.html')
    r=subprocess.run(["curl","-sSLk","-m","30","-A",UA,"-H","Accept-Language: en-US,en;q=0.9",u,"-o","_s.html","-w","%{http_code} %{size_download}"],capture_output=True,text=True)
    print("="*70); print(u, r.stdout.strip())
    if not os.path.exists('_s.html'): continue
    t=open('_s.html','rb').read().decode('utf-8','ignore'); low=t.lower()
    # language links
    langs=set(re.findall(r'href="([^"]*(?:/zh|/cn|/chinese|/en/|lang=)[^"]*)"',low))
    print("lang-links:", list(langs)[:8])
    for kw in ['sketchfab','three.js','webgl','kuula','720yun','panorama','360°','360 view','3d model','3d view','vr ']:
        if kw in low: print("  MARK", kw, low.count(kw))
    yt=re.findall(r'(?:youtube\.com/(?:embed/|watch\?v=|@)|youtu\.be/)([\w-]{6,})',t)
    print("  youtube ids:", list(dict.fromkeys(yt))[:6])
    # nav menu links
    links=re.findall(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>',t,flags=re.S)
    seen=[]
    for h,txt in links:
        txt=re.sub(r'<[^>]+>','',txt).strip()
        txt=re.sub(r'\s+',' ',txt)
        if txt and 1<len(txt)<40 and h not in [x[0] for x in seen]:
            seen.append((h,txt))
    print("  links:", [f"{a} ({b})" for a,b in seen[:28]])
