# -*- coding: utf-8 -*-
"""同行英文站 SEO 拆解：抓首页 + robots + sitemap + 抽样 1 个产品/内页，输出 audit.json 与摘要。"""
import json, os, re, sys, time, gzip, io
import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "seo")
os.makedirs(OUT, exist_ok=True)

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
HEAD = {"User-Agent": UA, "Accept-Language": "en-US,en;q=0.9", "Accept": "text/html,application/xhtml+xml,*/*;q=0.8"}

SITES = [
    ("anyangwirecloth.com", "cn"),
    ("tuofanggabion.com", "cn"),
    ("wiremesh-fencing.com", "cn"),
    ("abxmetal.com", "cn"),
    ("bangjunmesh.com", "cn"),
    ("xgwiremesh.com", "cn"),
    ("gabiony.cn", "cn"),
    ("betafence.com", "intl"),
    ("maccaferri.com", "intl"),
    ("hesco.com", "intl"),
    ("boegger.com", "intl"),
]

S = requests.Session()
S.headers.update(HEAD)


def get(url, timeout=35, allow_redirects=True):
    t0 = time.time()
    try:
        r = S.get(url, timeout=timeout, allow_redirects=allow_redirects, verify=False)
        return r, time.time() - t0
    except Exception as e:
        return e, time.time() - t0


def text_of(soup):
    for t in soup(["script", "style", "noscript", "svg"]):
        t.decompose()
    return re.sub(r"\s+", " ", soup.get_text(" ", strip=True))


def analyze_page(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    d = {}
    t = soup.title.string.strip() if soup.title and soup.title.string else ""
    d["title"] = t
    d["title_len"] = len(t)
    md = soup.find("meta", attrs={"name": re.compile("^description$", re.I)})
    d["desc"] = (md.get("content") or "").strip() if md else ""
    d["desc_len"] = len(d["desc"])
    h1s = soup.find_all("h1")
    d["h1_count"] = len(h1s)
    d["h1"] = " | ".join(h.get_text(" ", strip=True)[:90] for h in h1s[:3])
    h2s = soup.find_all("h2")
    d["h2_count"] = len(h2s)
    d["h2_sample"] = [h.get_text(" ", strip=True)[:60] for h in h2s[:6]]
    can = soup.find("link", rel=lambda v: v and "canonical" in v)
    d["canonical"] = can.get("href") if can else ""
    alts = []
    for a in soup.find_all("link", rel=lambda v: v and "alternate" in v):
        hl = a.get("hreflang")
        if hl:
            alts.append([hl, a.get("href")])
    d["hreflang"] = alts
    d["hreflang_langs"] = sorted(set(x[0] for x in alts))
    d["og"] = sorted(set(m.get("property") for m in soup.find_all("meta", attrs={"property": re.compile("^og:")})))
    d["twitter"] = sorted(set(m.get("name") for m in soup.find_all("meta", attrs={"name": re.compile("^twitter:")})))
    ld = []
    for s in soup.find_all("script", attrs={"type": "application/ld+json"}):
        try:
            obj = json.loads(s.string or "{}")
        except Exception:
            continue
        def walk(o):
            if isinstance(o, dict):
                if "@type" in o:
                    tt = o["@type"]
                    if isinstance(tt, list):
                        ld.extend(tt)
                    else:
                        ld.append(tt)
                for v in o.values():
                    walk(v)
            elif isinstance(o, list):
                for v in o:
                    walk(v)
        walk(obj)
    d["jsonld_types"] = sorted(set(ld))
    d["has_viewport"] = bool(soup.find("meta", attrs={"name": "viewport"}))
    imgs = soup.find_all("img")
    d["img_count"] = len(imgs)
    d["img_noalt"] = sum(1 for i in imgs if not (i.get("alt") or "").strip())
    d["img_lazy"] = sum(1 for i in imgs if i.get("loading") == "lazy")
    d["video_tags"] = len(soup.find_all("video"))
    d["iframes"] = len(soup.find_all("iframe"))
    d["iframe_src"] = [i.get("src", "")[:80] for i in soup.find_all("iframe")[:6]]
    links = [a.get("href", "") for a in soup.find_all("a", href=True)]
    d["links"] = len(links)
    ext = Counter()
    for l in links:
        for k in ("youtube.", "youtu.be", "facebook.", "linkedin.", "instagram.", "twitter.", "x.com", "pinterest.", "tiktok.", "wa.me", "whatsapp."):
            if k in l:
                ext[k.rstrip(".")] += 1
    d["social"] = dict(ext)
    d["has_whatsapp"] = any(("wa.me" in l or "whatsapp" in l.lower()) for l in links) or "whatsapp" in html.lower()
    scripts = soup.find_all("script", src=True)
    d["ext_scripts"] = len(scripts)
    d["wp"] = ("wp-content" in html) or ("wp-json" in html)
    d["shopify"] = "cdn.shopify" in html
    txt = text_of(BeautifulSoup(html, "html.parser"))
    d["words"] = len(txt.split())
    d["chars"] = len(html)
    d["lang_attr"] = (soup.html.get("lang") if soup.html else "") or ""
    d["generator"] = ""
    g = soup.find("meta", attrs={"name": "generator"})
    if g:
        d["generator"] = g.get("content", "")
    # 语言切换器线索
    d["lang_links"] = sorted(set(re.findall(r'https?://([a-z]{2,3})\.' + re.escape(urlparse(base_url).netloc.replace("www.", "")), html)))[:15]
    return d, soup


def fetch_sitemap(root):
    info = {"robots": "", "sitemaps": [], "url_count": None, "hreflang_in_sitemap": 0, "child_sitemaps": 0, "sample_urls": [], "error": ""}
    r, _ = get(root + "/robots.txt", timeout=20)
    if isinstance(r, requests.Response) and r.status_code == 200:
        info["robots"] = r.text[:1500]
        info["sitemaps"] = re.findall(r"(?im)^\s*sitemap:\s*(\S+)", r.text)
    cands = list(info["sitemaps"]) or [root + "/sitemap.xml", root + "/sitemap_index.xml", root + "/wp-sitemap.xml"]
    seen = set()
    queue = list(cands)
    urls = []
    hl = 0
    kids = 0
    err = ""
    while queue and len(seen) < 14:
        u = queue.pop(0)
        if u in seen:
            continue
        seen.add(u)
        rr, _ = get(u, timeout=25)
        if not isinstance(rr, requests.Response) or rr.status_code != 200:
            err = f"{u} -> {getattr(rr, 'status_code', rr)}"
            continue
        body = rr.text
        if "<sitemapindex" in body:
            locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
            kids += len(locs)
            # 取前 6 个子 sitemap，优先 product / post / page 关键字
            locs_sorted = sorted(locs, key=lambda x: (0 if re.search(r"product|post|blog|news|page", x, re.I) else 1, x))
            queue.extend(locs_sorted[:6])
            continue
        locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", body)
        urls.extend(locs)
        hl += len(re.findall(r'hreflang=', body))
    info["child_sitemaps"] = kids
    info["url_count"] = len(urls) if urls else None
    info["hreflang_in_sitemap"] = hl
    info["sample_urls"] = urls[:400]
    info["error"] = err
    return info


def pick_inner(sample_urls, home):
    """从 sitemap 抽一个产品页和一个文章/博客页。"""
    prod = None
    blog = None
    for u in sample_urls:
        lu = u.lower()
        if not prod and re.search(r"/(product|products|shop|p)/", lu) and lu.count("/") >= 3:
            prod = u
        if not blog and re.search(r"/(blog|news|article|articles|post|case|cases|project|projects|download)/", lu):
            blog = u
        if prod and blog:
            break
    if not prod:
        for u in sample_urls:
            if u.rstrip("/") != home.rstrip("/") and u.count("/") >= 3 and not re.search(r"/(category|tag|page|author|feed|wp-|sitemap)", u.lower()):
                prod = u
                break
    return prod, blog


def main():
    results = {}
    for domain, grp in SITES:
        home = "https://www." + domain + "/"
        rec = {"domain": domain, "group": grp, "home": home}
        r, dt = get(home, timeout=40)
        if not isinstance(r, requests.Response) or r.status_code >= 400:
            r2, dt2 = get("https://" + domain + "/", timeout=40)
            if isinstance(r2, requests.Response) and r2.status_code < 400:
                r, dt = r2, dt2
        if not isinstance(r, requests.Response):
            rec["error"] = f"home failed: {r}"
            results[domain] = rec
            print(f"[FAIL] {domain}: {r}", flush=True)
            continue
        html = r.text
        rec["status"] = r.status_code
        rec["final_url"] = r.url
        rec["ttfb_s"] = round(dt, 2)
        rec["html_kb"] = round(len(r.content) / 1024, 1)
        rec["gzip"] = bool(r.headers.get("content-encoding"))
        try:
            d, soup = analyze_page(html, r.url)
        except Exception as e:
            rec["error"] = f"parse: {e}"
            results[domain] = rec
            continue
        rec["homepage"] = d
        root = "{0.scheme}://{0.netloc}".format(urlparse(r.url))
        rec["root"] = root
        sm = fetch_sitemap(root)
        rec["sitemap"] = {k: v for k, v in sm.items() if k != "sample_urls"}
        # 抽样内页
        prod, blog = pick_inner(sm["sample_urls"], home)
        rec["sample_urls"] = {"product": prod, "blog": blog}
        for key, u in (("product", prod), ("blog", blog)):
            if not u:
                continue
            rr, dd = get(u, timeout=30)
            if isinstance(rr, requests.Response) and rr.status_code < 400:
                try:
                    pd, _ = analyze_page(rr.text, rr.url)
                    rec[key] = {k: pd[k] for k in ("title", "title_len", "desc_len", "h1", "h1_count", "h2_count", "words", "jsonld_types", "img_count", "img_noalt", "hreflang_langs", "chars")}
                except Exception as e:
                    rec[key] = {"error": str(e)}
            else:
                rec[key] = {"error": str(getattr(rr, "status_code", rr))}
        results[domain] = rec
        print(f"[OK] {domain} status={rec['status']} kb={rec['html_kb']} ttfb={rec['ttfb_s']} words={d['words']} urls={sm['url_count']} ld={d['jsonld_types']}", flush=True)

    with open(os.path.join(OUT, "audit.json"), "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print("saved", os.path.join(OUT, "audit.json"))


if __name__ == "__main__":
    requests.packages.urllib3.disable_warnings()
    main()
