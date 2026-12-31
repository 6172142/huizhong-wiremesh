#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""One-command publish for the Huizhong Wire Mesh English site.

What it does:
  1. Rebuild en_site/ from crawl/*.json   (skip with --no-build)
  2. Run the site quality check           (skip with --no-check)
  3. Commit all changes to git
  4. Push to GitHub (Cloudflare Pages auto-deploys on push)
  5. Wait for the Cloudflare Pages deployment and check the live site

Usage:
  python crawl/publish.py                     # normal publish
  python crawl/publish.py -m "add blog post"  # custom commit message
  python crawl/publish.py --no-build          # admin panel already rebuilt
  python crawl/publish.py --dry-run           # show what would happen, do not push

Token: read from ~/.workbuddy-ai/.gh_token_huizhong (JSON or plain text),
       or the GH_TOKEN environment variable.
"""
import argparse
import io
import json
import os
import re
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, 'crawl')
REPO = '6172142/huizhong-wiremesh'
BRANCH = 'main'
LIVE_URL = 'https://huizhong-wiremesh.pages.dev/'
TOKEN_FILES = [
    os.path.join(os.path.expanduser('~'), '.workbuddy-ai', '.gh_token_huizhong'),
]


def out(msg):
    print(msg, flush=True)


def run(cmd, cwd=ROOT, timeout=600, env=None):
    e = dict(os.environ)
    e.setdefault('PYTHONIOENCODING', 'utf-8')
    if env:
        e.update(env)
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, timeout=timeout, env=e)
    stdout = r.stdout.decode('utf-8', 'replace') if isinstance(r.stdout, bytes) else (r.stdout or '')
    stderr = r.stderr.decode('utf-8', 'replace') if isinstance(r.stderr, bytes) else (r.stderr or '')
    return r.returncode, stdout, stderr


def git(args, timeout=180):
    # Disable any credential prompt so the script never hangs.
    return run(['git', '-c', 'credential.helper=', '-c', 'core.quotepath=false'] + args, timeout=timeout)


def read_token():
    tok = os.environ.get('GH_TOKEN') or os.environ.get('GITHUB_TOKEN')
    if tok:
        return tok.strip()
    for p in TOKEN_FILES:
        if not os.path.exists(p):
            continue
        raw = open(p, 'r', encoding='utf-8', errors='replace').read().strip()
        if not raw:
            continue
        try:
            j = json.loads(raw)
            tok = j.get('access_token') or j.get('token') or ''
            if tok:
                return tok.strip()
        except Exception:
            return raw
    return ''


def step_build():
    out('[1/4] 重新生成静态页面 …')
    code, so, se = run([sys.executable, os.path.join(CRAWL, 'build_site.py')], timeout=600)
    if code != 0:
        out('      生成失败：')
        out((se or so)[-1500:])
        return False
    m = re.search(r'pages written:\s*(\d+)', so)
    out('      完成，%s' % ('共生成 %s 个页面' % m.group(1) if m else '页面已更新'))
    return True


def step_check():
    out('[2/4] 运行站点质量检查 …')
    code, so, se = run([sys.executable, os.path.join(CRAWL, 'check_site.py')], timeout=600)
    tail = (so or se or '').strip().splitlines()
    summary = [l for l in tail if l.strip()][-4:]
    for l in summary:
        out('      ' + l)
    if code != 0:
        out('      检查未通过，已中止发布（先修好再发）。')
        return False
    return True


def step_commit(message):
    out('[3/4] 提交到 git …')
    code, so, se = git(['status', '--porcelain'])
    if code != 0:
        out('      git 状态读取失败：' + (se or so))
        return False, None
    changes = [l for l in so.splitlines() if l.strip()]
    if not changes:
        out('      没有需要发布的新修改。')
        return True, None
    for l in changes[:12]:
        out('      ' + l)
    if len(changes) > 12:
        out('      … 共 %d 项改动' % len(changes))
    code, so, se = git(['add', '-A'])
    if code != 0:
        out('      git add 失败：' + (se or so))
        return False, None
    code, so, se = git(['commit', '-m', message])
    if code != 0:
        out('      git commit 失败：' + ((se or so)[-800:]))
        return False, None
    code, so, se = git(['rev-parse', '--short', 'HEAD'])
    sha = so.strip() if code == 0 else ''
    out('      已提交 %s' % sha)
    return True, sha


def step_push():
    out('[4/4] 推送到 GitHub（Cloudflare Pages 会自动部署）…')
    tok = read_token()
    if not tok:
        out('      找不到 GitHub token（~/.workbuddy-ai/.gh_token_huizhong 或 GH_TOKEN 环境变量）。')
        out('      可以先在终端手动执行： git push origin main')
        return False, None
    url = 'https://x-access-token:%s@github.com/%s.git' % (tok, REPO)
    code, so, se = git(['push', url, 'HEAD:%s' % BRANCH], timeout=300)
    if code != 0:
        msg = (se or so).replace(tok, '***')
        out('      推送失败：' + msg[-800:])
        return False, None
    out('      已推送到 %s 的 %s 分支' % (REPO, BRANCH))
    code, so, se = git(['rev-parse', '--short', 'HEAD'])
    return True, so.strip() if code == 0 else ''


def http_get(url, timeout=20):
    req = urllib.request.Request(url, headers={'User-Agent': 'huizhong-publish-check/1.0'})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, r.read(60000).decode('utf-8', 'replace')
    except Exception as ex:
        return 0, str(ex)


def cf_check_status(sha, tok):
    """Ask GitHub for Cloudflare Pages' commit status / check run on this commit."""
    if not tok or not sha:
        return None
    headers = {'Authorization': 'Bearer ' + tok, 'Accept': 'application/vnd.github+json',
               'User-Agent': 'huizhong-publish-check'}
    for endpoint in (
        'https://api.github.com/repos/%s/commits/%s/check-runs' % (REPO, sha),
        'https://api.github.com/repos/%s/commits/%s/status' % (REPO, sha),
    ):
        try:
            req = urllib.request.Request(endpoint, headers=headers)
            with urllib.request.urlopen(req, timeout=15) as r:
                data = json.loads(r.read().decode('utf-8', 'replace'))
        except Exception:
            continue
        items = data.get('check_runs') if 'check_runs' in data else data.get('statuses', [])
        for it in items or []:
            name = (it.get('name') or it.get('context') or '').lower()
            if 'cloudflare' in name or 'pages' in name:
                st = it.get('conclusion') or it.get('state') or it.get('status') or ''
                if st in ('success',):
                    return 'success'
                if st in ('failure', 'cancelled', 'timed_out', 'error'):
                    return 'failure'
                return 'pending'
    return None


def wait_deploy(sha, tok):
    out('')
    out('等待 Cloudflare Pages 部署完成（一般 30–90 秒）…')
    start = time.time()
    last = ''
    while time.time() - start < 180:
        st = cf_check_status(sha, tok)
        if st == 'success':
            out('      Cloudflare 部署成功 ✓')
            break
        if st == 'failure':
            out('      Cloudflare 部署报告失败，请打开 Cloudflare 面板查看构建日志。')
            break
        el = int(time.time() - start)
        msg = '      已等待 %d 秒 …' % el
        if msg != last:
            out(msg)
            last = msg
        time.sleep(8)
    else:
        out('      未查到 Cloudflare 部署状态（不影响，通常已生效），继续检查线上页面。')

    time.sleep(3)
    ok = True
    for path in ('', 'blog/', 'sitemap.xml', 'robots.txt'):
        url = LIVE_URL + path
        code, body = http_get(url)
        mark = 'OK' if code == 200 else '异常 %s' % code
        if code != 200:
            ok = False
        out('      线上检查 %-55s %s' % (url.replace('https://', ''), mark))
    return ok


def main():
    ap = argparse.ArgumentParser(description='Build, check, push and verify the Huizhong English site.')
    ap.add_argument('-m', '--message', default='', help='git commit message')
    ap.add_argument('--no-build', action='store_true', help='skip rebuild (admin panel already rebuilt)')
    ap.add_argument('--no-check', action='store_true', help='skip quality check')
    ap.add_argument('--dry-run', action='store_true', help='do everything except commit and push')
    args = ap.parse_args()

    os.chdir(ROOT)
    out('=== 惠中英文站 · 一键发布 ===')
    out('项目目录：%s' % ROOT)

    if not args.no_build:
        if not step_build():
            return 1
    else:
        out('[1/4] 跳过重建（--no-build）')

    if not args.no_check:
        if not step_check():
            return 1
    else:
        out('[2/4] 跳过质量检查（--no-check）')

    if args.dry_run:
        code, so, _ = git(['status', '--porcelain'])
        out('[dry-run] 待发布改动：')
        out(so.strip() or '      （无）')
        out('[dry-run] 未提交、未推送。')
        return 0

    msg = args.message.strip() or ('Content update %s' % time.strftime('%Y-%m-%d %H:%M'))
    ok, sha = step_commit(msg)
    if not ok:
        return 1
    if sha is None:
        out('没有新改动，跳过推送。线上已是最新。')
        return 0

    ok, _ = step_push()
    if not ok:
        return 1

    tok = read_token()
    ok = wait_deploy(sha, tok)
    out('')
    if ok:
        out('发布完成 ✓  线上地址：%s' % LIVE_URL)
        out('提交：https://github.com/%s/commit/%s' % (REPO, sha))
    else:
        out('代码已推送，但线上检查有异常。可等 1 分钟再刷新，或到 Cloudflare 面板看部署日志。')
    return 0 if ok else 2


if __name__ == '__main__':
    sys.exit(main())
