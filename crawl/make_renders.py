# -*- coding: utf-8 -*-
"""Generate isometric 3D-style SVG renders for all 48 products (no credits, deterministic).

Run: python crawl/make_renders.py
Writes: en_site/assets/img/render/<product-slug>.svg
"""
import json, os, re, math, random

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CRAWL = os.path.join(ROOT, 'crawl')
OUT = os.path.join(ROOT, 'en_site', 'assets', 'img', 'render')
PROD = json.load(open(os.path.join(CRAWL, 'en_products.json'), encoding='utf-8'))

SERIES_ORDER = ['wpjl', 'kycp', 'hlwjl', 'dlw', 'bpfhw']
SERIES_SLUG = {'wpjl': 'welded-wire-mesh-panels', 'kycp': 'mining-products', 'hlwjl': 'fencing',
               'dlw': 'gabion', 'bpfhw': 'slope-protection'}

C30, S30 = 0.8660254, 0.5
OX, OY = 400.0, 438.0

PAL = {
    'steel': ['#f8fafc', '#b3c3d3', '#5f7489', '#d6e1eb'],
    'galv': ['#ffffff', '#cfe1ee', '#7593aa', '#eaf5fb'],
    'stainless': ['#ffffff', '#dfeaf3', '#8ea4b8', '#f7fbfe'],
    'dark': ['#9db0c4', '#3d5068', '#22313f', '#63788f'],
    'teal': ['#6fd6df', '#0e7c8a', '#074a53', '#27a5b3'],
    'green': ['#7de8a8', '#1f8a4c', '#0e4a29', '#2fbf69'],
    'yellow': ['#ffe08a', '#e8a91a', '#9a6410', '#ffd166'],
    'orange': ['#ffd29a', '#ef8a1f', '#a8520a', '#ffb057'],
    'blue': ['#a9dcff', '#1f7ac0', '#0f4470', '#63b6f0'],
    'zinc': ['#ffffff', '#c9d9e6', '#849db4', '#eaf3f9'],
    'pvcgrey': ['#f1f5f9', '#a9b7c7', '#6b7b8d', '#dbe3ec'],
    'poly': ['#8fe3e1', '#12868f', '#074e54', '#45c0c7'],
    'stone': ['#d6d3cc', '#b9b4aa', '#9c968b', '#c8c3b9'],
}
STONE_FILL = ['#a89f90', '#948b7c', '#7d7567', '#bdb4a4', '#6e665a', '#9f9686', '#c9c0b0', '#8a8172']


def slugify(s):
    s = str(s).lower().replace('&', ' and ')
    s = re.sub(r"[^a-z0-9]+", "-", s).strip('-')
    return re.sub(r"-{2,}", "-", s)


def P(x, y, z):
    return (OX + (x - z) * C30, OY + (x + z) * S30 - y)


def pth(points, close=False):
    d = 'M' + ' L'.join(f"{x:.1f} {y:.1f}" for x, y in points)
    return d + (' Z' if close else '')


class Scene:
    def __init__(self, seed=0):
        self.defs = []
        self.body = []
        self.rng = random.Random(seed)
        self._uid = 0

    def uid(self, p='u'):
        self._uid += 1
        return f"{p}{self._uid}"

    def add(self, s):
        self.body.append(s)

    def line3(self, a, b, color='steel', w=4, op=1.0, cap='round'):
        (x1, y1, z1), (x2, y2, z2) = a, b
        p1, p2 = P(x1, y1, z1), P(x2, y2, z2)
        self.add(f'<path d="M{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f}" fill="none" stroke="#16323f" stroke-width="{w+1.3:.2f}" stroke-linecap="{cap}" opacity="{0.20*op:.2f}"/>')
        self.add(f'<path d="M{p1[0]:.1f} {p1[1]:.1f} L{p2[0]:.1f} {p2[1]:.1f}" fill="none" stroke="url(#g-{color})" stroke-width="{w*1.18:.2f}" stroke-linecap="{cap}" opacity="{op}"/>')

    def poly3(self, pts3, fill, op=1.0, stroke='none', sw=0):
        pts = [P(*p) for p in pts3]
        self.add(f'<path d="{pth(pts, True)}" fill="{fill}" opacity="{op}" stroke="{stroke}" stroke-width="{sw}"/>')

    def polyline3(self, pts3, color='steel', w=4, op=1.0, close=False, cap='round'):
        pts = [P(*p) for p in pts3]
        self.add(f'<path d="{pth(pts, close)}" fill="none" stroke="#16323f" stroke-width="{w+1.3:.2f}" stroke-linecap="{cap}" stroke-linejoin="round" opacity="{0.20*op:.2f}"/>')
        self.add(f'<path d="{pth(pts, close)}" fill="none" stroke="url(#g-{color})" stroke-width="{w*1.18:.2f}" stroke-linecap="{cap}" stroke-linejoin="round" opacity="{op}"/>')

    def ellipse(self, cx, cy, rx, ry, fill, op=1.0):
        self.add(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="{fill}" opacity="{op}"/>')

    def shadow(self, cx, cy, rx, ry, op=0.22):
        self.add(f'<ellipse cx="{cx:.1f}" cy="{cy:.1f}" rx="{rx:.1f}" ry="{ry:.1f}" fill="#0b2b3a" opacity="{op}" filter="url(#soft)"/>')

    # ---------- 3D box faces
    def box(self, x0, x1, z0, z1, y0, y1, color='steel', op=1.0, edge='rgba(15,40,60,.25)'):
        # right face (x = x1)
        self.poly3([(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)], f'url(#g-{color})', op, edge, 1)
        # left face (z = z1)
        self.poly3([(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)], f'url(#g-{color})', op * 0.92, edge, 1)
        # top face (y = y1)
        self.poly3([(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)], f'url(#g-{color})', op, edge, 1)

    def post(self, x, z, w=12, d=12, h=240, color='teal', cap=True):
        self.box(x, x + w, z, z + d, 0, h, color)
        if cap:
            self.poly3([(x - 1, h, z - 1), (x + w + 1, h, z - 1), (x + w + 1, h, z + d + 1), (x - 1, h, z + d + 1)], f'url(#g-{color})', 1, 'rgba(15,40,60,.3)', 1)


# ------------------------------------------------------------ pattern helpers
def clip_seg(x1, y1, x2, y2, xmin, xmax, ymin, ymax):
    """Liang-Barsky clip."""
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - xmin), (dx, xmax - x1), (-dy, y1 - ymin), (dy, ymax - y1)):
        if p == 0:
            if q < 0:
                return None
        else:
            t = q / p
            if p < 0:
                if t > t1:
                    return None
                if t > t0:
                    t0 = t
            else:
                if t < t0:
                    return None
                if t < t1:
                    t1 = t
    return (x1 + t0 * dx, y1 + t0 * dy, x1 + t1 * dx, y1 + t1 * dy)


def face_map(kind, x0, x1, z, y0, y1):
    """Return fn(u,v)->3D for a plane face. u,v in 0..1."""
    if kind == 'z':      # vertical plane at z, u along x, v up
        return lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z)
    if kind == 'x':      # vertical plane at x, u along z, v up
        return lambda u, v: (x, y0 + (y1 - y0) * v, z)
    if kind == 'y':      # horizontal plane at y, u along x, v along z
        return lambda u, v: (x, y, z)


def draw_pattern(sc, m, w_u, h_v, pattern='square', nx=5, ny=4, color='steel', wire=4, op=1.0, amp=5, rings_r=10):
    """Draw a mesh pattern mapped by m(u,v) with u in 0..1 across w_u (px) and v in 0..1 across h_v."""
    def L(p, q, col=color, w=wire, o=op):
        sc.line3(m(*p), m(*q), col, w, o)

    if pattern == 'square':
        for i in range(nx + 1):
            u = i / nx
            L((u, 0), (u, 1))
        for j in range(ny + 1):
            v = j / ny
            L((0, v), (1, v))
    elif pattern == 'field':
        cols = max(6, nx * 2)
        for i in range(cols + 1):
            L((i / cols, 0), (i / cols, 1), w=max(2.2, wire - 1.5))
        vs = [0, 0.10, 0.22, 0.36, 0.52, 0.70, 0.86, 1.0]
        for v in vs:
            L((0, v), (1, v), w=wire + 0.8)
    elif pattern == 'double':
        cols = max(6, nx * 2)
        for i in range(cols + 1):
            L((i / cols, 0), (i / cols, 1), w=max(2.2, wire - 1.2))
        for j in range(ny + 1):
            v = j / ny
            gap = 0.035
            for dv in (-gap / 2, gap / 2):
                vv = min(1, max(0, v + dv))
                L((0, vv), (1, vv), w=wire)
    elif pattern == 'chainlink':
        n = max(4, nx)
        # diagonal lines at ~60 deg in plane space
        aspect = (h_v / max(1, w_u))
        step = 1.0 / n
        k = -n * 2
        while k <= n * 2:
            # slope up-right: x = k*step + y*aspect/tan(60)
            c = aspect / 1.732
            s = clip_seg(k * step, 0, k * step + c, 1, 0, 1, 0, 1)
            if s:
                L((s[0], s[1]), (s[2], s[3]))
            s = clip_seg(k * step, 0, k * step - c, 1, 0, 1, 0, 1)
            if s:
                L((s[0], s[1]), (s[2], s[3]))
            k += 1
    elif pattern == 'hex':
        r = 1.0 / max(4, nx * 1.9)          # hex radius in u units
        # keep hexes roughly regular on screen: compute rows from aspect
        rows = max(3, ny * 2)
        dy = (h_v / max(1, w_u)) * (1.5 * r) / 0.866 / 1.0
        # simpler: iterate rows in v; compute radius in v from u radius * aspect
        rv = r * (w_u / max(1, h_v))
        row_h = 1.5 * rv
        row = -1
        v = 0.0
        while v <= 1.02:
            off = (r * 0.866) if (row % 2) else 0
            u = -off
            while u <= 1.05:
                pts = []
                for a in range(6):
                    ang = math.radians(60 * a)
                    pts.append((u + r * math.cos(ang), v + rv * math.sin(ang)))
                sc.polyline3([m(*p) for p in pts], color, max(2.2, wire - 1), op, close=True)
                u += 2 * r * 0.866
            v += row_h
            row += 1
    elif pattern == 'crimp':
        # horizontal wavy wires + straight vertical
        for j in range(ny + 1):
            v0 = j / ny
            pts = []
            for t in range(0, 41):
                u = t / 40
                v = v0 + (amp / max(1, h_v)) * math.sin(u * math.pi * 2 * nx)
                v = min(1, max(0, v))
                pts.append(m(u, v))
            sc.polyline3(pts, color, wire, op)
        for i in range(nx + 1):
            L((i / nx, 0), (i / nx, 1), w=max(2.0, wire - 1.5))
    elif pattern == 'ring':
        rv = rings_r / max(1, h_v)
        ru = rings_r / max(1, w_u)
        row = 0
        v = rv * 1.1
        while v < 1.05:
            u = ru * 1.1 + (ru * 1.15 if row % 2 else 0)
            while u < 1.05:
                pts = []
                for a in range(13):
                    ang = 2 * math.pi * a / 12
                    pts.append(m(u + ru * math.cos(ang), v + rv * math.sin(ang)))
                sc.polyline3(pts, color, wire, op)
                u += ru * 2.3
            v += rv * 1.95
            row += 1
    elif pattern == 'blades':
        n = max(6, nx * 2)
        for i in range(n + 1):
            u = i / n
            pts = []
            for t in range(0, 13):
                v = t / 12
                uu = u + (0.012) * math.sin(v * math.pi * 2)
                pts.append(m(min(1, max(0, uu)), v))
            sc.polyline3(pts, color, wire + 2.5, op)


# ------------------------------------------------------------ object builders
def mesh_panel(sc, L=300, H=200, pattern='square', nx=5, ny=4, color='steel', wire=4.0,
               posts=None, post_color=None, bend=False, hooks=False, ribs=False, double_edge=False,
               y0=0, z=0, rail=False, top_curve=0):
    x0, x1 = -L / 2, L / 2
    m = face_map('z', x0, x1, z, y0, y0 + H)

    def L3(p, q, col=color, w=wire, o=1.0):
        sc.line3(m(*p), m(*q), col, w, o)

    # thickness ghost (back face) for depth
    mb = face_map('z', x0, x1, z - 5, y0, y0 + H)
    for i in range(0, nx + 1, 1):
        u = i / nx
        sc.line3(mb(u, 0), mb(u, 1), color, max(1.5, wire - 1.5), 0.28)

    if bend:
        # 3D bent panel: vertical wires alternate in depth, horizontal wires zigzag through them
        zs = []
        for i in range(nx + 1):
            u = i / nx
            zz = z - (24 if i % 2 else 0)
            zs.append(zz)
            sc.line3((x0 + (x1 - x0) * u, y0, zz), (x0 + (x1 - x0) * u, y0 + H, zz), color, wire, 1.0)
            # ghost depth edge at bend
            sc.line3((x0 + (x1 - x0) * u, y0, zz), (x0 + (x1 - x0) * u, y0, zz + 24), color, wire * 0.9, 0.5)
        for j in range(ny + 1):
            v = j / ny
            pts = [(x0 + (x1 - x0) * (i / nx), y0 + H * v, zs[i]) for i in range(nx + 1)]
            sc.polyline3(pts, color, wire + 0.6, 1.0)
    else:
        if pattern in ('square', 'chainlink', 'hex', 'crimp', 'ring', 'field', 'double', 'blades'):
            draw_pattern(sc, m, L, H, pattern, nx, ny, color, wire, 1.0)
    if hooks:
        for i in range(1, nx):
            u = i / nx
            px, py, pz = m(u, 1)
            sc.line3((px, py, pz), (px, py + 12, pz), color, wire, 1)
            sc.line3((px, py + 12, pz), (px + 8, py + 16, pz), color, wire, 1)
    if ribs:
        # rebar ribs: small ticks on horizontal bars
        for j in range(ny + 1):
            v = j / ny
            for i in range(nx * 3):
                u = (i + 0.5) / (nx * 3)
                a = m(u - 0.008, v)
                b = m(u + 0.008, v)
                sc.line3(a, b, color, wire * 1.55, 1)
    if double_edge:
        for yy in (y0 + 2, y0 + H - 2):
            sc.line3((x0, yy, z), (x1, yy, z), color, wire + 2.4, 1)
        for xx in (x0, x1):
            sc.line3((xx, y0, z), (xx, y0 + H, z), color, wire + 2.4, 1)
    if rail:
        for yy in (y0 + 4, y0 + H - 4):
            sc.line3((x0, yy, z), (x1, yy, z), color, wire + 2.0, 1)
    if posts:
        pc = post_color or color
        for side in posts:
            px = (x0 - 16) if side == 'L' else (x1 + 4)
            sc.post(px, z - 6, 12, 12, y0 + H + 26, pc)
    if top_curve:
        # curved top rail (bridge anti-throw): arc bending backwards
        pts = []
        for i in range(13):
            t = i / 12
            ang = math.pi * t
            pts.append((x0 + (x1 - x0) * t, y0 + H + top_curve * math.sin(ang), z - 30 * math.sin(ang)))
        sc.polyline3(pts, color, wire + 2.5, 1.0)
        for i in range(1, 6):
            t = i / 6
            pts = []
            for k in range(13):
                u = k / 12
                pts.append((x0 + (x1 - x0) * u, y0 + H * (1 - 0) , z))
        # vertical wires continuing over the arc
        for i in range(nx + 1):
            u = i / nx
            xx = x0 + (x1 - x0) * u
            pts = []
            for k in range(9):
                t = k / 8
                pts.append((xx, y0 + H + top_curve * math.sin(t * math.pi / 2), z - 30 * math.sin(t * math.pi / 2)))
            sc.polyline3(pts, color, wire, 1.0)


def fence(sc, L=290, H=190, pattern='square', nx=5, ny=4, color='teal', wire=4.0, posts=('L', 'R'),
          post_color=None, bend=False, ypost=False, coil=False, post_h=None, barbs=0, rail=True, blade=False):
    x0, x1 = -L / 2, L / 2
    if pattern == 'blades':
        mesh_panel(sc, L, H, 'blades', nx, ny, color, wire, posts=None, rail=rail)
    else:
        mesh_panel(sc, L, H, pattern, nx, ny, color, wire, posts=None, bend=bend, rail=rail)
    pc = post_color or 'teal'
    ph = post_h or (H + 30)
    for side in posts:
        px = (x0 - 14) if side == 'L' else (x1 + 2)
        if ypost:
            sc.post(px, -6, 12, 12, ph, pc, cap=False)
            # Y arms
            top = ph
            sc.line3((px + 6, top, 0), (px - 14, top + 42, 0), pc, 8, 1)
            sc.line3((px + 6, top, 0), (px + 26, top + 42, 0), pc, 8, 1)
            sc.line3((px + 6, top, 0), (px + 6, top + 10, 0), pc, 8, 1)
            if coil:
                # razor coil: spiral loops between Y arms
                for k in range(7):
                    cx = px + 6 + (k - 3) * 0
                    pts = []
                    for a in range(25):
                        t = a / 24
                        ang = t * math.pi * 4
                        pts.append((px + 6 + 44 * math.sin(t * math.pi) * math.cos(ang), top + 22 + 22 * math.sin(ang), -16 * t))
                    sc.polyline3(pts, 'stainless', 3.2, 0.95)
        else:
            sc.post(px, -6, 12, 12, ph, pc)
    if barbs:
        for k in range(barbs):
            yy = 70 + k * 55
            pts = []
            for t in range(31):
                u = t / 30
                pts.append((x0 + (x1 - x0) * u, yy + 4 * math.sin(u * math.pi * 10 + k), -6))
            sc.polyline3(pts, color, 3.2, 1.0)
            for t in range(1, 14):
                u = t / 14
                bx = x0 + (x1 - x0) * u
                by = yy + 4 * math.sin(u * math.pi * 10 + k)
                sc.line3((bx - 6, by - 6, -6), (bx + 6, by + 6, -6), color, 2.4, 1)
                sc.line3((bx - 6, by + 6, -6), (bx + 6, by - 6, -6), color, 2.4, 1)


def gabion(sc, L=300, D=150, H=120, color='steel', wire=3.2, stones=True, mattress=False, lid=True):
    if mattress:
        H = 46
    x0, x1 = -L / 2, L / 2
    z0, z1 = -D / 2, D / 2
    sc.shadow(OX + 6, OY + (D * 0.5) + 22, L * 0.62, 34, 0.20)

    def draw_face(kind, fixed, a, b, y0, y1, hex_nx, hex_ny, shade=1.0):
        if kind == 'x':
            m = lambda u, v: (fixed, y0 + (y1 - y0) * v, a + (b - a) * u)
        elif kind == 'z':
            m = lambda u, v: (a + (b - a) * u, y0 + (y1 - y0) * v, fixed)
        else:
            m = lambda u, v: (a + (b - a) * u, fixed, y0 + (y1 - y0) * v)
        wu, hv = abs(b - a), abs(y1 - y0)
        corners = [P(*m(0, 0)), P(*m(1, 0)), P(*m(1, 1)), P(*m(0, 1))]
        cid = sc.uid('clip')
        sc.defs.append(f'<clipPath id="{cid}"><path d="{pth(corners, True)}"/></clipPath>')
        sc.add(f'<path d="{pth(corners, True)}" fill="#6f6a61" opacity="{0.55 * shade:.2f}"/>')
        inner = []
        if stones:
            rng = sc.rng
            n = max(6, int(wu * hv / 300))
            for _ in range(n):
                cu, cv = rng.random(), rng.random()
                ru = rng.uniform(0.055, 0.09) * (90 / max(1, wu))
                rv = rng.uniform(0.13, 0.20)
                pts = []
                for k in range(7):
                    ang = 2 * math.pi * k / 7 + rng.uniform(-0.25, 0.25)
                    rr = rng.uniform(0.75, 1.1)
                    pts.append(m(cu + ru * rr * math.cos(ang), cv + rv * rr * math.sin(ang)))
                sh = [P(*q) for q in pts]
                col = rng.choice(STONE_FILL)
                inner.append(f'<path d="{pth([(x + 2.5, y + 3) for x, y in sh], True)}" fill="#2b2620" opacity="0.28"/>')
                inner.append(f'<path d="{pth(sh, True)}" fill="{col}" stroke="#4d463d" stroke-width="1.3" opacity="1"/>')
                inner.append(f'<path d="{pth(sh[:3])}" fill="none" stroke="#ffffff" stroke-width="1.6" opacity="0.42"/>')
        sc.add(f'<g clip-path="url(#{cid})">' + ''.join(inner) + '</g>')
        # mesh on face (clipped too)
        before = len(sc.body)
        draw_pattern(sc, m, wu, hv, 'hex', nx=hex_nx, ny=hex_ny, color=color, wire=wire - 0.5, op=0.95)
        drawn = sc.body[before:]
        sc.body[before:] = [f'<g clip-path="url(#{cid})">' + ''.join(drawn) + '</g>']
        # selvedge edges on top
        for u in (0, 1):
            sc.line3(m(u, 0), m(u, 1), color, wire + 2.4, 1)
        for v in (0, 1):
            sc.line3(m(0, v), m(1, v), color, wire + 2.4, 1)

    # side faces
    draw_face('x', x1, z0, z1, 0, H, 4, 8 if not mattress else 2)
    draw_face('z', z1, x0, x1, 0, H, 4, 8 if not mattress else 2)
    if lid and not mattress:
        draw_face('y', H, x0, x1, z0, z1, 4, 8)
    # front vertical corner tie
    sc.line3((x1, 0, z1), (x1, H, z1), color, wire + 3.0, 1.0)


def gabion_mesh_panel(sc, color='steel'):
    mesh_panel(sc, L=300, H=210, pattern='hex', nx=7, ny=4, color=color, wire=4.2, double_edge=False)


def geogrid(sc):
    # flat honeycomb sheet lying on floor
    y = 16
    x0, x1, z0, z1 = -150, 150, -110, 110
    sc.shadow(OX, OY + 26, 190, 60, 0.16)
    m = lambda u, v: (x0 + (x1 - x0) * u, y, z0 + (z1 - z0) * v)
    c0, c1, c2, c3 = P(*m(0, 0)), P(*m(1, 0)), P(*m(1, 1)), P(*m(0, 1))
    sc.add(f'<path d="{pth([c0, c1, c2, c3], True)}" fill="url(#g-teal)" opacity="0.14"/>')
    # hex cells
    nx, nz = 9, 5
    for j in range(nz):
        for i in range(nx):
            u = (i + 0.5 + (0.5 if j % 2 else 0)) / nx
            v = (j + 0.5) / nz
            if u > 1:
                continue
            ru, rv = 0.5 / nx, 0.5 / nz
            pts = []
            for k in range(6):
                a = math.radians(60 * k + 30)
                pts.append(m(u + ru * 0.95 * math.cos(a), v + rv * 0.95 * math.sin(a)))
            sc.polyline3(pts, 'teal', 5.5, 1.0, close=True)
    # edge border
    sc.polyline3([m(0, 0), m(1, 0), m(1, 1), m(0, 1)], 'teal', 8, 1.0, close=True)


def ladder(sc):
    y = 34
    sc.shadow(OX, OY + 62, 200, 44, 0.18)
    # two rails along x at z=-22 and z=+22
    for zz in (-22, 22):
        sc.line3((-160, y, zz), (160, y, zz), 'steel', 11, 1.0)
        sc.line3((-160, y + 6, zz), (160, y + 6, zz), 'stainless', 3, 0.9)
        # ribs
        for i in range(-15, 16):
            xx = i * 10
            sc.line3((xx, y - 5, zz), (xx + 4, y + 5, zz), 'steel', 3.0, 0.9)
    # rungs
    for i in range(-3, 4):
        xx = i * 46
        sc.line3((xx, y, -22), (xx, y, 22), 'steel', 9, 1.0)
        sc.line3((xx, y + 5, -22), (xx, y + 5, 22), 'stainless', 2.4, 0.8)


def barbed_fence(sc):
    # post + three barbed strands
    sc.shadow(OX, OY + 64, 170, 30, 0.16)
    sc.post(-150, -4, 14, 14, 220, 'teal')
    for k in range(3):
        yy = 78 + k * 48
        pts = []
        for t in range(41):
            u = t / 40
            pts.append((-136 + 286 * u, yy + 3 * math.sin(u * math.pi * 12 + k), 0))
        sc.polyline3(pts, 'steel', 4.2, 1.0)
        for t in range(1, 16):
            u = t / 16
            bx = -136 + 286 * u
            by = yy + 3 * math.sin(u * math.pi * 12 + k)
            sc.line3((bx - 7, by - 7, 0), (bx + 7, by + 7, 0), 'steel', 2.6, 1)
            sc.line3((bx - 7, by + 7, 0), (bx + 7, by - 7, 0), 'steel', 2.6, 1)
    # coil at bottom
    pts = []
    for a in range(41):
        t = a / 40
        ang = t * math.pi * 6
        pts.append((-130 + 280 * t, 26 + 18 * math.sin(ang), 14 * math.cos(ang)))
    sc.polyline3(pts, 'steel', 3.6, 0.95)


def guardrail(sc):
    sc.shadow(OX, OY + 64, 210, 30, 0.18)
    # posts
    for xx in (-120, 0, 120):
        sc.post(xx, -6, 12, 12, 132, 'galv')
    # W-beam: two horizontal waves along x at y ~ 96..132, z=+8
    for base, col, w in ((120, 'galv', 15), (96, 'galv', 15)):
        pts = []
        for t in range(61):
            u = t / 60
            xx = -160 + 320 * u
            yy = base + 5 * math.sin(u * math.pi * 8)
            pts.append((xx, yy, 8))
        sc.polyline3(pts, col, w, 1.0)
    sc.line3((-160, 132, 4), (160, 132, 4), 'stainless', 3, 0.9)
    sc.line3((-160, 84, 4), (160, 84, 4), 'steel', 3, 0.8)


def slope_net(sc, kind='diamond', color='teal', anchors=True, barrier=False):
    if barrier:
        # passive rockfall barrier: two posts + ring net + top support rope
        sc.shadow(OX, OY + 74, 190, 32, 0.18)
        for xx in (-146, 146):
            sc.post(xx - 7, -8, 14, 14, 226, 'teal')
        m2 = lambda u, v: (-132 + 264 * u, 18 + 178 * v, 8)
        draw_pattern(sc, m2, 264, 178, 'ring', nx=5, ny=4, color=color, wire=4.0, rings_r=19)
        sc.polyline3([m2(0, 0), m2(1, 0), m2(1, 1), m2(0, 1)], color, 6, 1.0, close=True)
        # top rope + guy anchors
        sc.line3((-146, 226, 0), (-146, 150, 60), 'steel', 4, 0.9)
        sc.line3((146, 226, 0), (146, 150, 60), 'steel', 4, 0.9)
        sc.line3((0, 200, 8), (0, 120, 74), 'steel', 4, 0.9)
        return
    # slope quad: bottom front edge at z=60,y=0 ; top back edge at z=-120,y=170
    x0, x1 = -165, 165
    z_b, y_b = 70, 0
    z_t, y_t = -115, 175
    m = lambda u, v: (x0 + (x1 - x0) * u, y_b + (y_t - y_b) * v, z_b + (z_t - z_b) * v)
    sc.shadow(OX, OY + 74, 200, 34, 0.18)
    # soil / rock face
    pts = [P(*m(0, 0)), P(*m(1, 0)), P(*m(1, 1)), P(*m(0, 1))]
    sc.add(f'<path d="{pth(pts, True)}" fill="url(#g-rock)" stroke="#9a9284" stroke-width="1"/>')
    # rock speckles
    rng = sc.rng
    for _ in range(26):
        u, v = rng.random(), rng.random()
        p = P(*m(u, v))
        sc.add(f'<ellipse cx="{p[0]:.1f}" cy="{p[1]:.1f}" rx="{rng.uniform(3,8):.1f}" ry="{rng.uniform(2,4):.1f}" fill="#ffffff" opacity="0.22"/>')
    # net
    if kind == 'ring':
        draw_pattern(sc, m, 330, 210, 'ring', nx=6, ny=3, color=color, wire=3.2, rings_r=15)
    else:
        draw_pattern(sc, m, 330, 210, 'chainlink', nx=7, ny=4, color=color, wire=3.4)
    # border rope
    sc.polyline3([m(0, 0), m(1, 0), m(1, 1), m(0, 1)], color, 5, 1.0, close=True)
    if anchors:
        for i in range(4):
            for j in range(3):
                u, v = i / 3, j / 2
                p = P(*m(u, v))
                sc.add(f'<rect x="{p[0]-6:.1f}" y="{p[1]-6:.1f}" width="12" height="12" rx="2" fill="url(#g-orange)" stroke="#8a4a08" stroke-width="1"/>')
                sc.add(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="2.4" fill="#fff" opacity="0.85"/>')
    if barrier:
        # passive barrier: two posts + ring net + top rope
        for xx in (-150, 150):
            sc.post(xx - 6, -10, 14, 14, 200, 'teal')
        m2 = lambda u, v: (-138 + 276 * u, 20 + 150 * v, 8)
        draw_pattern(sc, m2, 276, 150, 'ring', nx=4, ny=3, color=color, wire=3.4, rings_r=16)
        sc.polyline3([m2(0, 0), m2(1, 0), m2(1, 1), m2(0, 1)], color, 5, 1.0, close=True)


def screen_panel(sc):
    # polyurethane-coated screen: steel upper layer + teal polyurethane lower layer
    L, H = 300, 190
    x0, x1 = -L / 2, L / 2
    m = lambda u, v: (x0 + L * u, H * v, 0)
    # lower poly layer (thick teal bars)
    for j in range(3):
        v = (j + 0.5) / 6
        sc.line3(m(0, v), m(1, v), 'poly', 11, 1.0)
    for i in range(9):
        u = i / 8
        sc.line3(m(u, 0), m(u, 0.42), 'poly', 10, 1.0)
    # upper steel welded mesh
    draw_pattern(sc, m, L, H, 'square', nx=8, ny=5, color='stainless', wire=3.4)
    for xx in (x0 - 4, x1 + 4):
        sc.line3((xx, 0, 0), (xx, H, 0), 'steel', 7, 1.0)


def anti_glare(sc):
    L, H = 300, 150
    x0, x1 = -L / 2, L / 2
    m = lambda u, v: (x0 + L * u, H * v, 0)
    for i in range(25):
        u = i / 24
        pts = []
        for t in range(9):
            v = t / 8
            pts.append(m(u, v))
        sc.polyline3(pts, 'galv', 8, 1.0, cap='butt')
    for v in (0, 1):
        sc.line3(m(0, v), m(1, v), 'steel', 6, 1.0)
    for u in (0, 1):
        sc.line3(m(u, 0), m(u, 1), 'steel', 7, 1.0)
    for side, xx in (('L', x0 - 16), ('R', x1 + 4)):
        sc.post(xx, -6, 12, 12, H + 36, 'teal')


def ring_net_panel(sc):
    L, H = 290, 200
    x0, x1 = -L / 2, L / 2
    m = lambda u, v: (x0 + L * u, H * v, 0)
    draw_pattern(sc, m, L, H, 'ring', nx=6, ny=4, color='teal', wire=4.2, rings_r=20)
    sc.polyline3([m(0, 0), m(1, 0), m(1, 1), m(0, 1)], 'teal', 7, 1.0, close=True)
    for xx in (x0 - 6, x1 + 6):
        sc.post(xx, -6, 12, 12, H + 24, 'teal')


# ------------------------------------------------------------ config per product
# kind + params for each of the 48 products
CFG = {
    # wpjl
    '/wpjl/96.html':   dict(kind='panel', color='steel', nx=5, ny=4, wire=4.6, posts=('L', 'R')),
    '/wpjl/102.html':  dict(kind='panel', color='dark', nx=4, ny=3, wire=8.0, ribs=True, posts=('L', 'R')),
    '/wpjl/2370.html': dict(kind='panel', color='steel', nx=5, ny=4, wire=5.2, posts=('L', 'R'), hooks=True),
    '/wpjl/2371.html': dict(kind='panel', color='galv', nx=8, ny=5, wire=3.2, L=300, H=170, posts=None),
    '/wpjl/2372.html': dict(kind='panel', color='galv', nx=6, ny=4, wire=4.4, posts=('L', 'R')),
    '/wpjl/2373.html': dict(kind='panel', color='green', nx=6, ny=4, wire=5.6, posts=('L', 'R')),
    '/wpjl/2374.html': dict(kind='panel', color='galv', nx=6, ny=5, wire=4.0, posts=None, rail=True),
    '/wpjl/2375.html': dict(kind='panel', color='stainless', nx=7, ny=5, wire=3.4, posts=('L', 'R')),
    # kycp
    '/kycp/2376.html': dict(kind='panel', color='dark', nx=5, ny=4, wire=6.0, posts=('L', 'R'), hooks=True),
    '/kycp/2377.html': dict(kind='panel', color='steel', nx=6, ny=4, wire=4.2, pattern='chainlink', posts=('L', 'R')),
    '/kycp/2378.html': dict(kind='panel', color='dark', nx=5, ny=4, wire=5.4, posts=('L', 'R')),
    '/kycp/2379.html': dict(kind='screen', color='poly'),
    '/kycp/2380.html': dict(kind='panel', color='steel', nx=5, ny=4, wire=5.0, pattern='crimp', double_edge=True, posts=('L', 'R')),
    '/kycp/2381.html': dict(kind='geogrid', color='teal'),
    '/kycp/2382.html': dict(kind='panel', color='steel', nx=6, ny=4, wire=5.2, pattern='hex', posts=('L', 'R')),
    '/kycp/2383.html': dict(kind='ladder', color='steel'),
    '/kycp/2421.html': dict(kind='panel', color='galv', nx=6, ny=4, wire=4.6, pattern='crimp', posts=('L', 'R')),
    '/kycp/2422.html': dict(kind='panel', color='dark', nx=6, ny=4, wire=4.8, posts=('L', 'R')),
    # hlwjl
    '/hlwjl/2393.html': dict(kind='fence', color='green', nx=6, ny=3, wire=4.4, H=120, posts=('L', 'R'), post_color='pvcgrey'),
    '/hlwjl/2394.html': dict(kind='fence', color='galv', pattern='field', nx=5, ny=4, wire=4.2, H=170, posts=('L', 'R')),
    '/hlwjl/2395.html': dict(kind='barbed', color='steel'),
    '/hlwjl/2396.html': dict(kind='fence', color='teal', nx=5, ny=3, wire=4.6, H=180, bend=True, posts=('L', 'R')),
    '/hlwjl/2397.html': dict(kind='fence', color='galv', pattern='chainlink', nx=6, ny=4, wire=3.8, H=190, posts=('L', 'R')),
    '/hlwjl/2398.html': dict(kind='fence', color='dark', nx=6, ny=4, wire=4.4, H=220, posts=('L',), ypost=True, coil=True, post_color='teal'),
    '/hlwjl/2399.html': dict(kind='fence', color='green', nx=7, ny=5, wire=4.2, H=230, posts=('L', 'R')),
    '/hlwjl/2400.html': dict(kind='fence', color='teal', nx=6, ny=4, wire=4.6, H=200, bend=True, posts=('L', 'R')),
    '/hlwjl/2384.html': dict(kind='fence', color='galv', pattern='double', nx=4, ny=3, wire=4.2, H=180, posts=('L', 'R')),
    '/hlwjl/2385.html': dict(kind='fence', color='galv', nx=6, ny=4, wire=4.4, H=190, posts=('L', 'R')),
    '/hlwjl/2386.html': dict(kind='guardrail', color='galv'),
    '/hlwjl/2387.html': dict(kind='fence', color='zinc', nx=6, ny=4, wire=4.8, H=190, posts=('L', 'R'), post_color='teal'),
    '/hlwjl/2388.html': dict(kind='fence', color='yellow', nx=6, ny=3, wire=5.0, H=150, posts=('L', 'R'), post_color='yellow'),
    '/hlwjl/2389.html': dict(kind='fence', color='steel', nx=6, ny=4, wire=4.8, H=190, posts=('L', 'R')),
    '/hlwjl/2390.html': dict(kind='fence', color='dark', nx=6, ny=4, wire=4.6, H=230, posts=('L',), ypost=True, coil=True, post_color='teal'),
    '/hlwjl/2391.html': dict(kind='fence', color='teal', nx=6, ny=3, wire=4.6, H=170, posts=('L', 'R'), rail=True, top_curve=0),
    '/hlwjl/2392.html': dict(kind='antiglare', color='galv'),
    # dlw
    '/dlw/2408.html': dict(kind='gabion_mesh', color='galv'),
    '/dlw/2409.html': dict(kind='gabion', color='galv', L=300, D=150, H=120),
    '/dlw/2410.html': dict(kind='gabion', color='steel', L=280, D=160, H=130),
    '/dlw/2411.html': dict(kind='gabion', color='zinc', L=310, D=140, H=110),
    '/dlw/2412.html': dict(kind='gabion', color='galv', L=330, D=190, H=46, mattress=True),
    '/dlw/2413.html': dict(kind='gabion', color='steel', L=290, D=150, H=125),
    '/dlw/2414.html': dict(kind='gabion', color='green', L=300, D=150, H=120),
    '/dlw/2415.html': dict(kind='gabion', color='zinc', L=300, D=155, H=118),
    # bpfhw
    '/bpfhw/2416.html': dict(kind='slope', color='teal', pattern='chainlink'),
    '/bpfhw/2417.html': dict(kind='slope', color='teal', pattern='chainlink'),
    '/bpfhw/2418.html': dict(kind='slope', color='orange', pattern='chainlink'),
    '/bpfhw/2419.html': dict(kind='slope', color='teal', pattern='ring', barrier=True),
    '/bpfhw/2420.html': dict(kind='ringnet', color='teal'),
}


def defs_svg():
    grads = ''
    for name, cols in PAL.items():
        stops = ''.join(f'<stop offset="{off}" stop-color="{c}"/>' for off, c in zip(('0', '.35', '.68', '1'), cols))
        grads += f'<linearGradient id="g-{name}" gradientUnits="userSpaceOnUse" x1="140" y1="120" x2="660" y2="500">{stops}</linearGradient>'
    grads += ('<linearGradient id="g-rock" gradientUnits="userSpaceOnUse" x1="200" y1="240" x2="560" y2="520">'
              '<stop offset="0" stop-color="#d9d2c4"/><stop offset="1" stop-color="#b9b1a1"/></linearGradient>')
    return f'''<defs>
<radialGradient id="bg" cx="50%" cy="40%" r="75%"><stop offset="0" stop-color="#ffffff"/><stop offset=".55" stop-color="#e8f3f6"/><stop offset="1" stop-color="#c9e0e7"/></radialGradient>
<radialGradient id="glow1" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#37b6c4" stop-opacity=".38"/><stop offset="1" stop-color="#37b6c4" stop-opacity="0"/></radialGradient>
<radialGradient id="glow2" cx="50%" cy="50%" r="50%"><stop offset="0" stop-color="#ef8a1f" stop-opacity=".26"/><stop offset="1" stop-color="#ef8a1f" stop-opacity="0"/></radialGradient>
<filter id="soft" x="-40%" y="-40%" width="180%" height="180%"><feGaussianBlur stdDeviation="10"/></filter>
{grads}
</defs>'''


def render(path, cfg):
    sc = Scene(seed=sum(ord(ch) for ch in path) % 9999)
    kind = cfg['kind']
    color = cfg.get('color', 'steel')
    sc.shadow(OX + 10, OY + 68, 190, 34, 0.20)

    if kind == 'panel':
        mesh_panel(sc, L=cfg.get('L', 300), H=cfg.get('H', 200), pattern=cfg.get('pattern', 'square'),
                   nx=cfg.get('nx', 5), ny=cfg.get('ny', 4), color=color, wire=cfg.get('wire', 4.0),
                   posts=cfg.get('posts'), hooks=cfg.get('hooks', False), ribs=cfg.get('ribs', False),
                   double_edge=cfg.get('double_edge', False), rail=cfg.get('rail', False))
    elif kind == 'fence':
        fence(sc, L=cfg.get('L', 290), H=cfg.get('H', 190), pattern=cfg.get('pattern', 'square'),
              nx=cfg.get('nx', 5), ny=cfg.get('ny', 4), color=color, wire=cfg.get('wire', 4.0),
              posts=cfg.get('posts', ('L', 'R')), post_color=cfg.get('post_color'), bend=cfg.get('bend', False),
              ypost=cfg.get('ypost', False), coil=cfg.get('coil', False), rail=cfg.get('rail', True))
        if path == '/hlwjl/2391.html':
            # bridge anti-throw: add curved top net over the rail
            x0, x1 = -145, 145
            for i in range(9):
                u = i / 8
                xx = x0 + (x1 - x0) * u
                pts = []
                for k in range(9):
                    t = k / 8
                    pts.append((xx, 170 + 54 * math.sin(t * math.pi / 2), -44 * math.sin(t * math.pi / 2)))
                sc.polyline3(pts, color, 4.2, 1.0)
            for k in range(4):
                t = k / 3
                yy = 170 + 54 * math.sin(t * math.pi / 2)
                zz = -44 * math.sin(t * math.pi / 2)
                sc.line3((x0, yy, zz), (x1, yy, zz), color, 4.2, 1.0)
    elif kind == 'screen':
        screen_panel(sc)
    elif kind == 'geogrid':
        geogrid(sc)
    elif kind == 'ladder':
        ladder(sc)
    elif kind == 'barbed':
        barbed_fence(sc)
    elif kind == 'guardrail':
        guardrail(sc)
    elif kind == 'antiglare':
        anti_glare(sc)
    elif kind == 'ringnet':
        ring_net_panel(sc)
    elif kind == 'gabion':
        gabion(sc, L=cfg.get('L', 300), D=cfg.get('D', 150), H=cfg.get('H', 120), color=color, mattress=cfg.get('mattress', False))
    elif kind == 'gabion_mesh':
        gabion_mesh_panel(sc, color=color)
    elif kind == 'slope':
        slope_net(sc, kind=cfg.get('pattern', 'chainlink'), color=color, barrier=cfg.get('barrier', False))

    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="96 100 608 456" width="800" height="600" role="img">
{defs_svg()}
<defs>{''.join(sc.defs)}</defs>
<rect width="800" height="600" fill="url(#bg)"/>
<ellipse cx="180" cy="150" rx="300" ry="220" fill="url(#glow1)"/>
<ellipse cx="650" cy="470" rx="300" ry="220" fill="url(#glow2)"/>
<circle cx="690" cy="120" r="5" fill="#0e7c8a" opacity=".25"/>
<circle cx="120" cy="470" r="7" fill="#ef8a1f" opacity=".22"/>
<circle cx="720" cy="330" r="3" fill="#0e7c8a" opacity=".3"/>
<circle cx="86" cy="250" r="3" fill="#0e7c8a" opacity=".2"/>
{chr(10).join(sc.body)}
</svg>'''
    return svg


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    n = 0
    for c in SERIES_ORDER:
        seen = set()
        for p, it in PROD[c]['items'].items():
            sl = slugify(it['name'])
            base, i = sl, 2
            while sl in seen:
                sl = '%s-%d' % (base, i)
                i += 1
            seen.add(sl)
            cfg = CFG.get(p)
            if not cfg:
                print('MISSING CFG', p, it['name'])
                cfg = dict(kind='panel', color='steel')
            svg = render(p, cfg)
            with open(os.path.join(OUT, sl + '.svg'), 'w', encoding='utf-8') as f:
                f.write(svg)
            n += 1
    total = sum(os.path.getsize(os.path.join(OUT, f)) for f in os.listdir(OUT))
    print('renders:', n, 'total KB:', round(total / 1024))
