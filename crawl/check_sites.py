import subprocess, re, sys, json
sites = sys.argv[1:]
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
for u in sites:
    try:
        r = subprocess.run(["curl","-sSLk","-m","25","-A",UA,"-H","Accept-Language: en-US,en;q=0.9",u,"-o","_s.html","-w","%{http_code} %{size_download} %{url_effective}"],capture_output=True,text=True,timeout=40)
        out = r.stdout.strip()
        raw = open('_s.html','rb').read()
        t = raw.decode('utf-8','ignore')
        low = t.lower()
        marks = []
        if re.search(r'hreflang="?(zh|zh-cn|zh-hans)', low): marks.append('hreflang-zh')
        if re.search(r'[\u4e00-\u9fff]{6,}', t): marks.append('CN-text')
        if 'youtube' in low or 'youtu.be' in low: marks.append('youtube')
        if 'vimeo' in low: marks.append('vimeo')
        if '<video' in low or '.mp4' in low: marks.append('video-tag')
        if 'sketchfab' in low: marks.append('sketchfab')
        if 'three.js' in low or 'three.min' in low or 'webgl' in low: marks.append('webgl')
        if re.search(r'3d', low): marks.append('3d-word')
        if re.search(r'360', low): marks.append('360')
        if 'weixin' in low or 'wechat' in low: marks.append('wechat')
        title = re.search(r'(?is)<title[^>]*>(.*?)</title>', t)
        print(f"== {u}\n   {out} | {' '.join(marks)}\n   title: {(title.group(1).strip()[:90] if title else '')}")
    except Exception as e:
        print("== ",u,"ERR",e)
