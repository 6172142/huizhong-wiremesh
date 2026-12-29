# -*- coding: utf-8 -*-
"""Convert en_site/assets/img/*.jpg to WebP so <img> can be served in WebP.

Run:  python crawl/make_webp.py
Keeps the .jpg originals (used by og:image for social crawlers and as fallback).
"""
import os, sys, glob
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IMG_DIR = os.path.join(ROOT, 'en_site', 'assets', 'img')
QUALITY = 80
MAX_W = 1600   # cap very large photos; product photos are <= 1200 wide normally

def main():
    jpgs = sorted(glob.glob(os.path.join(IMG_DIR, '*.jpg')))
    before = after = 0
    done = skipped = 0
    for jp in jpgs:
        wp = jp[:-4] + '.webp'
        if os.path.exists(wp) and os.path.getmtime(wp) >= os.path.getmtime(jp):
            skipped += 1
            before += os.path.getsize(jp)
            after += os.path.getsize(wp)
            continue
        try:
            im = Image.open(jp)
            im = im.convert('RGB')
            if im.width > MAX_W:
                h = int(round(im.height * MAX_W / float(im.width)))
                im = im.resize((MAX_W, h), Image.LANCZOS)
            im.save(wp, 'WEBP', quality=QUALITY, method=6)
        except Exception as ex:
            print('FAIL', os.path.basename(jp), ex)
            continue
        b = os.path.getsize(jp)
        a = os.path.getsize(wp)
        if a >= b:   # WebP bigger than the original: keep original only
            os.remove(wp)
            before += b
            after += b
            skipped += 1
            continue
        before += b
        after += a
        done += 1
    print('webp written: %d, skipped: %d, jpg total %.1f MB -> webp total %.1f MB (saved %.0f%%)' % (
        done, skipped, before / 1048576.0, after / 1048576.0, (1 - after / float(before)) * 100 if before else 0))

if __name__ == '__main__':
    main()
