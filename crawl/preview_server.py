# -*- coding: utf-8 -*-
"""Local preview server for en_site (http://127.0.0.1:8080/) with no-cache headers,
so the browser always shows the latest generated pages."""
import os, sys, functools
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, 'en_site')
PORT = 8080

class Handler(SimpleHTTPRequestHandler):
    extensions_map = dict(SimpleHTTPRequestHandler.extensions_map)
    extensions_map.update({'.webp': 'image/webp', '.svg': 'image/svg+xml', '.webmanifest': 'application/manifest+json'})

    def end_headers(self):
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def log_message(self, fmt, *args):
        pass

if __name__ == '__main__':
    handler = functools.partial(Handler, directory=SITE)
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), handler)
    print('Preview: http://127.0.0.1:%d/  (serving %s, no-cache)' % (PORT, SITE))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
