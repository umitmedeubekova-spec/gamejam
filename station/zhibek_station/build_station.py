import bpy
import bmesh
import json
import math
import os
import struct
import sys
import zlib

import numpy as np
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(ROOT, "textures")
RENDER_DIR = os.path.join(ROOT, "renders")
EXPORT_DIR = os.path.join(ROOT, "export")

with open(os.path.join(ROOT, "params.json"), "r", encoding="utf-8") as fh:
    P = json.load(fh)

ST = P["station"]
CH = P["central_hall"]
PY = P["pylons"]
SH = P["side_halls"]
CO = P["cornice"]
RB = P["ribs"]
FL = P["floor"]
EP = P["end_panel"]
STA = P["stairs"]
LMP = P["chandeliers"]
MAT = P["materials"]
LGT = P["lighting"]
RND = P["render"]
CAM = P["cameras"]

LENGTH = float(ST["length"])
HALF_L = LENGTH * 0.5
PLATFORM_W = float(ST["platform_width"])
HALF_PLATFORM = PLATFORM_W * 0.5
TRACK_SPACING = float(ST["track_spacing"])
PITCH = LENGTH / float(PY["bays_per_side"])
BAYS = int(PY["bays_per_side"])

for folder in (TEX_DIR, RENDER_DIR, EXPORT_DIR):
    os.makedirs(folder, exist_ok=True)


def tex_path(name):
    return os.path.join(TEX_DIR, name)


def write_png(path, rgb):
    arr = np.ascontiguousarray(np.clip(rgb, 0, 255).astype(np.uint8))
    h = arr.shape[0]
    w = arr.shape[1]
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)


def fbm(w, h, cell, seed, octaves):
    rng = np.random.default_rng(seed)
    total = np.zeros((h, w), np.float32)
    amp = 1.0
    norm = 0.0
    c = float(cell)
    for _ in range(octaves):
        gx = max(2, int(round(w / c)))
        gy = max(2, int(round(h / c)))
        g = rng.random((gy + 1, gx + 1)).astype(np.float32)
        g[-1, :] = g[0, :]
        g[:, -1] = g[:, 0]
        ys = np.linspace(0, gy, h, endpoint=False, dtype=np.float32)
        xs = np.linspace(0, gx, w, endpoint=False, dtype=np.float32)
        y0 = np.floor(ys).astype(np.int32)
        x0 = np.floor(xs).astype(np.int32)
        fy = ys - y0
        fx = xs - x0
        fy = fy * fy * (3 - 2 * fy)
        fx = fx * fx * (3 - 2 * fx)
        a = g[np.ix_(y0, x0)]
        b = g[np.ix_(y0, x0 + 1)]
        cc = g[np.ix_(y0 + 1, x0)]
        d = g[np.ix_(y0 + 1, x0 + 1)]
        fy2 = fy[:, None]
        fx2 = fx[None, :]
        v = a * (1 - fx2) * (1 - fy2) + b * fx2 * (1 - fy2) + cc * (1 - fx2) * fy2 + d * fx2 * fy2
        total += v * amp
        norm += amp
        amp *= 0.5
        c = max(2.0, c * 0.5)
    return total / norm


def canvas(w, h, color):
    img = np.empty((h, w, 3), np.float32)
    img[:, :] = np.array(color, np.float32)
    return img


def blend(img, region, mask, color, alpha):
    x0, y0, x1, y1 = region
    reg = img[y0:y1, x0:x1]
    c = np.array(color, np.float32)
    a = (mask * alpha)[..., None]
    reg[:] = reg * (1 - a) + c * a


def fill_poly(img, pts, color, alpha=1.0):
    h = img.shape[0]
    w = img.shape[1]
    px = np.array([p[0] for p in pts], np.float32)
    py = np.array([p[1] for p in pts], np.float32)
    x0 = max(0, int(math.floor(px.min())))
    x1 = min(w, int(math.ceil(px.max())) + 1)
    y0 = max(0, int(math.floor(py.min())))
    y1 = min(h, int(math.ceil(py.max())) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    xx = xx + 0.5
    yy = yy + 0.5
    inside = np.zeros(xx.shape, bool)
    n = len(pts)
    for i in range(n):
        xa = pts[i][0]
        ya = pts[i][1]
        xb = pts[(i + 1) % n][0]
        yb = pts[(i + 1) % n][1]
        if ya == yb:
            continue
        cond = (ya > yy) != (yb > yy)
        xint = (xb - xa) * (yy - ya) / (yb - ya) + xa
        inside ^= cond & (xx < xint)
    blend(img, (x0, y0, x1, y1), inside.astype(np.float32), color, alpha)


def ellipse_fill(img, cx, cy, rx, ry, color, alpha=1.0, n=64):
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
    fill_poly(img, pts, color, alpha)


def stroke(img, pts, width, color, alpha=1.0):
    h = img.shape[0]
    w = img.shape[1]
    r = width * 0.5 + 1.0
    for i in range(len(pts) - 1):
        xa = pts[i][0]
        ya = pts[i][1]
        xb = pts[i + 1][0]
        yb = pts[i + 1][1]
        bx0 = max(0, int(math.floor(min(xa, xb) - r)))
        bx1 = min(w, int(math.ceil(max(xa, xb) + r)) + 1)
        by0 = max(0, int(math.floor(min(ya, yb) - r)))
        by1 = min(h, int(math.ceil(max(ya, yb) + r)) + 1)
        if bx1 <= bx0 or by1 <= by0:
            continue
        yy, xx = np.mgrid[by0:by1, bx0:bx1]
        xx = xx + 0.5
        yy = yy + 0.5
        dx = xb - xa
        dy = yb - ya
        l2 = dx * dx + dy * dy
        if l2 < 1e-9:
            dist = np.hypot(xx - xa, yy - ya)
        else:
            t = ((xx - xa) * dx + (yy - ya) * dy) / l2
            t = np.clip(t, 0.0, 1.0)
            dist = np.hypot(xx - (xa + t * dx), yy - (ya + t * dy))
        cov = np.clip(width * 0.5 + 0.5 - dist, 0.0, 1.0) * alpha
        reg = img[by0:by1, bx0:bx1]
        c = np.array(color, np.float32)
        reg[:] = reg * (1 - cov[..., None]) + c * cov[..., None]


def stroke_closed(img, pts, width, color, alpha=1.0):
    stroke(img, pts + [pts[0]], width, color, alpha)


def disc(img, cx, cy, radius, color, alpha=1.0):
    h = img.shape[0]
    w = img.shape[1]
    x0 = max(0, int(cx - radius - 2))
    x1 = min(w, int(cx + radius + 2))
    y0 = max(0, int(cy - radius - 2))
    y1 = min(h, int(cy + radius + 2))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    yy = yy + 0.5
    xx = xx + 0.5
    dist = np.hypot(xx - cx, yy - cy)
    cov = np.clip(radius + 0.5 - dist, 0.0, 1.0) * alpha
    reg = img[y0:y1, x0:x1]
    c = np.array(color, np.float32)
    reg[:] = reg * (1 - cov[..., None]) + c * cov[..., None]


def ring(img, cx, cy, radius, width, color, alpha=1.0):
    h = img.shape[0]
    w = img.shape[1]
    outer = radius + width * 0.5 + 2
    x0 = max(0, int(cx - outer))
    x1 = min(w, int(cx + outer))
    y0 = max(0, int(cy - outer))
    y1 = min(h, int(cy + outer))
    if x1 <= x0 or y1 <= y0:
        return
    yy, xx = np.mgrid[y0:y1, x0:x1]
    yy = yy + 0.5
    xx = xx + 0.5
    dist = np.abs(np.hypot(xx - cx, yy - cy) - radius)
    cov = np.clip(width * 0.5 + 0.5 - dist, 0.0, 1.0) * alpha
    reg = img[y0:y1, x0:x1]
    c = np.array(color, np.float32)
    reg[:] = reg * (1 - cov[..., None]) + c * cov[..., None]


def spiral(cx, cy, r0, r1, turns, start, cw=True):
    pts = []
    n = int(turns * 30)
    for i in range(n + 1):
        t = i / n
        a = start + (1 if cw else -1) * turns * 2 * math.pi * t
        r = r0 + (r1 - r0) * t
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    return pts


def add_mosaic_grid(img, cell, alpha):
    h = img.shape[0]
    w = img.shape[1]
    ys = np.arange(h)
    xs = np.arange(w)
    gx = (xs % cell) < 1
    gy = (ys % cell) < 1
    img[:, gx, :] *= 1.0 - alpha
    img[gy, :, :] *= 1.0 - alpha
    rng = np.random.default_rng(11)
    jitter = rng.normal(0, 3.0, (h // cell + 1, w // cell + 1)).astype(np.float32)
    jitter = np.kron(jitter, np.ones((cell, cell), np.float32))[:h, :w]
    img += jitter[..., None] * 0.5


def gen_wall_tile(path):
    size = 2048
    meters = 2.0
    tile = 0.06
    n = int(round(meters / tile))
    tp = size / n
    ys, xs = np.mgrid[0:size, 0:size]
    ix = (xs / tp).astype(np.int32) % n
    iy = (ys / tp).astype(np.int32) % n
    rng = np.random.default_rng(23)
    var = rng.normal(0, 5.0, (n, n)).astype(np.float32)
    mott = (fbm(size, size, size / 6.0, 24, 3) - 0.5) * 16.0
    base = np.array(MAT["cream_tile"], np.float32)
    img = base[None, None, :] + var[iy, ix][..., None] + mott[..., None]
    jx = ((xs % tp) < 1.4) | ((ys % tp) < 1.4)
    img[jx] = img[jx] * 0.74
    img += ((fbm(size, size, 8, 25, 2) - 0.5) * 6.0)[..., None]
    write_png(path, img)


def gen_marble(path, base_color, vein_color, seed, veins=2.0, contrast=1.0):
    size = 2048
    x = np.linspace(0, 1, size, endpoint=False, dtype=np.float32)
    n1 = fbm(size, size, size / 3.0, seed, 4)
    n2 = fbm(size, size, size / 16.0, seed + 7, 3)
    y = x[:, None]
    xx = x[None, :]
    v = np.sin(2 * math.pi * (veins * xx + 1.0 * y + 1.8 * n1 + 0.4 * n2))
    core = np.clip(1.0 - np.abs(v) / 0.11, 0.0, 1.0) ** 1.6
    soft = np.clip(1.0 - np.abs(v) / 0.55, 0.0, 1.0) * 0.4
    base = np.array(base_color, np.float32)
    vein = np.array(vein_color, np.float32)
    img = base[None, None, :] + (vein - base)[None, None, :] * np.clip((core * 0.9 + soft) * contrast, 0, 1)[..., None]
    img += ((fbm(size, size, 6, seed + 12, 2) - 0.5) * 9.0)[..., None]
    write_png(path, img)


def gen_floor(path):
    size = 2048
    meters = float(FL["texture_meters"])
    tile = float(FL["tile_size"])
    x = np.linspace(0, meters, size, endpoint=False, dtype=np.float32)
    X, Y = np.meshgrid(x, x)
    u = (X + Y) / math.sqrt(2.0)
    v = (Y - X) / math.sqrt(2.0)
    du = np.abs(u / tile - np.round(u / tile)) * tile
    dv = np.abs(v / tile - np.round(v / tile)) * tile
    joint = (du < 0.0045) | (dv < 0.0045)
    s = tile * math.sqrt(2.0)
    nx = ((X + 0.5 * s) % s) - 0.5 * s
    ny = ((Y + 0.5 * s) % s) - 0.5 * s
    diamond = (np.abs(nx) + np.abs(ny)) < 0.055
    rim = ((np.abs(nx) + np.abs(ny)) >= 0.055) & ((np.abs(nx) + np.abs(ny)) < 0.07)
    base = np.array(MAT["granite_light"], np.float32)
    mott = (fbm(size, size, 12, 41, 4) - 0.5) * 34.0
    speck = (fbm(size, size, 2, 42, 2) - 0.5) * 22.0
    img = base[None, None, :] + mott[..., None] + speck[..., None]
    iu = np.round(u / tile).astype(np.int32) % 6
    iv = np.round(v / tile).astype(np.int32) % 6
    rng = np.random.default_rng(43)
    tvar = rng.normal(0, 6.0, (6, 6)).astype(np.float32)
    img += tvar[iv, iu][..., None]
    img[joint] = img[joint] * 0.55
    img[rim] = np.array([196, 180, 158], np.float32)
    img[diamond] = np.array(MAT["granite_dark"], np.float32)
    write_png(path, img)


def gen_medallion(path):
    size = 1024
    img = canvas(size, size, (221, 202, 172))
    r = size * 0.5 - 6
    cx = size * 0.5
    cy = size * 0.5
    disc(img, cx, cy, r, (214, 194, 162))
    ring(img, cx, cy, r, 12, (52, 34, 22))
    ring(img, cx, cy, r - 22, 20, (150, 84, 48))
    ring(img, cx, cy, r - 46, 6, (186, 144, 62))
    for k in range(12):
        a = 2 * math.pi * k / 12
        x = cx + math.cos(a) * (r - 70)
        y = cy + math.sin(a) * (r - 70)
        s = spiral(x, y, 8, 36, 1.7, a + math.pi, True)
        stroke(img, s, 8, (68, 42, 26))
    for k in range(12):
        a = 2 * math.pi * k / 12 + 0.26
        x = cx + math.cos(a) * (r - 118)
        y = cy + math.sin(a) * (r - 118)
        stroke(img, spiral(x, y, 4, 17, 1.2, a), 5, (186, 144, 62))
    ring(img, cx, cy, r * 0.66, 8, (186, 144, 62))
    ring(img, cx, cy, r * 0.6, 5, (68, 42, 26))
    for k in range(10):
        a = 2 * math.pi * k / 10
        x0 = cx + math.cos(a) * (r * 0.26)
        y0 = cy + math.sin(a) * (r * 0.26)
        x1 = cx + math.cos(a) * (r * 0.57)
        y1 = cy + math.sin(a) * (r * 0.57)
        stroke(img, [(x0, y0), (x1, y1)], 13, (110, 62, 36))
        xm = cx + math.cos(a + 0.3) * (r * 0.43)
        ym = cy + math.sin(a + 0.3) * (r * 0.43)
        stroke(img, spiral(xm, ym, 5, 22, 1.4, a, True), 6, (110, 62, 36))
    ring(img, cx, cy, r * 0.23, 12, (150, 84, 48))
    disc(img, cx, cy, r * 0.14, (150, 84, 48))
    disc(img, cx, cy, r * 0.07, (214, 194, 162))
    add_mosaic_grid(img, 16, 0.06)
    write_png(path, img)


def gen_border(path):
    w = 2048
    h = 320
    img = canvas(w, h, (150, 92, 62))
    img += ((fbm(w, h, 20, 51, 3) - 0.5) * 22.0)[..., None]
    for i in range(int(w / 256) + 1):
        x = i * 256 + 128
        pts = [(x - 120, h * 0.5), (x - 55, h * 0.22), (x, h * 0.5), (x + 55, h * 0.78), (x + 120, h * 0.5)]
        stroke(img, pts, 12, (232, 214, 176))
        stroke(img, pts, 5, (201, 162, 74))
        fill_poly(img, [(x, h * 0.5 - 34), (x + 34, h * 0.5), (x, h * 0.5 + 34), (x - 34, h * 0.5)], (232, 214, 176))
        fill_poly(img, [(x, h * 0.5 - 18), (x + 18, h * 0.5), (x, h * 0.5 + 18), (x - 18, h * 0.5)], (74, 47, 30))
        stroke(img, spiral(x, h * 0.5, 6, 30, 1.4, 0.0), 6, (201, 162, 74))
    stroke(img, [(0, 14), (w, 14)], 14, (74, 47, 30))
    stroke(img, [(0, h - 14), (w, h - 14)], 14, (74, 47, 30))
    write_png(path, img)


def camel(img, x, y, s, color):
    body = [(x - 0.5 * s, y - 0.12 * s), (x - 0.42 * s, y - 0.3 * s), (x - 0.16 * s, y - 0.34 * s),
            (x - 0.08 * s, y - 0.5 * s), (x + 0.04 * s, y - 0.34 * s), (x + 0.3 * s, y - 0.32 * s),
            (x + 0.42 * s, y - 0.18 * s), (x + 0.4 * s, y - 0.02 * s), (x - 0.4 * s, y - 0.0 * s)]
    fill_poly(img, body, color)
    stroke(img, [(x + 0.34 * s, y - 0.22 * s), (x + 0.55 * s, y - 0.55 * s), (x + 0.62 * s, y - 0.62 * s)], 0.08 * s, color)
    ellipse_fill(img, x + 0.66 * s, y - 0.64 * s, 0.075 * s, 0.05 * s, color)
    stroke(img, [(x + 0.72 * s, y - 0.66 * s), (x + 0.78 * s, y - 0.6 * s)], 0.03 * s, color)
    for lx in (-0.32, -0.18, 0.18, 0.3):
        stroke(img, [(x + lx * s, y - 0.1 * s), (x + lx * s, y + 0.38 * s)], 0.045 * s, color)
    stroke(img, [(x - 0.46 * s, y - 0.12 * s), (x - 0.52 * s, y + 0.06 * s)], 0.025 * s, color)


def landmark_dome(img, x, y, s, color):
    fill_poly(img, [(x - 0.5 * s, y), (x - 0.5 * s, y - 0.45 * s), (x + 0.5 * s, y - 0.45 * s), (x + 0.5 * s, y)], color)
    ellipse_fill(img, x, y - 0.45 * s, 0.28 * s, 0.3 * s, color)
    fill_poly(img, [(x - 0.035 * s, y - 0.7 * s), (x + 0.035 * s, y - 0.7 * s), (x, y - 0.88 * s)], color)
    fill_poly(img, [(x - 0.72 * s, y), (x - 0.72 * s, y - 0.62 * s), (x - 0.6 * s, y - 0.62 * s), (x - 0.6 * s, y)], color)
    fill_poly(img, [(x + 0.6 * s, y), (x + 0.6 * s, y - 0.62 * s), (x + 0.72 * s, y - 0.62 * s), (x + 0.72 * s, y)], color)
    ellipse_fill(img, x - 0.66 * s, y - 0.66 * s, 0.07 * s, 0.08 * s, color)
    ellipse_fill(img, x + 0.66 * s, y - 0.66 * s, 0.07 * s, 0.08 * s, color)


def landmark_wall(img, x, y, s, color):
    base = y
    fill_poly(img, [(x - 0.8 * s, base), (x - 0.8 * s, base - 0.4 * s), (x + 0.8 * s, base - 0.4 * s), (x + 0.8 * s, base)], color)
    for i in range(9):
        bx = x - 0.8 * s + i * 0.19 * s
        fill_poly(img, [(bx, base - 0.4 * s), (bx, base - 0.56 * s), (bx + 0.1 * s, base - 0.56 * s), (bx + 0.1 * s, base - 0.4 * s)], color)
    for i in range(3):
        ax = x - 0.55 * s + i * 0.55 * s
        fill_poly(img, [(ax, base - 0.56 * s), (ax + 0.22 * s, base - 0.72 * s), (ax + 0.44 * s, base - 0.56 * s)], color)


def landmark_pyramid(img, x, y, s, color):
    fill_poly(img, [(x - 0.7 * s, y), (x, y - 0.9 * s), (x + 0.7 * s, y)], color)
    fill_poly(img, [(x + 0.1 * s, y), (x + 0.38 * s, y - 0.5 * s), (x + 0.5 * s, y)], color)


def landmark_columns(img, x, y, s, color):
    fill_poly(img, [(x - 0.8 * s, y), (x - 0.8 * s, y - 0.16 * s), (x + 0.8 * s, y - 0.16 * s), (x + 0.8 * s, y)], color)
    for i in range(6):
        cx = x - 0.7 * s + i * 0.28 * s
        fill_poly(img, [(cx, y - 0.16 * s), (cx, y - 0.62 * s), (cx + 0.1 * s, y - 0.62 * s), (cx + 0.1 * s, y - 0.16 * s)], color)
    fill_poly(img, [(x - 0.85 * s, y - 0.62 * s), (x + 0.85 * s, y - 0.62 * s), (x + 0.7 * s, y - 0.76 * s), (x - 0.7 * s, y - 0.76 * s)], color)


def gen_end_panel(path):
    w = int(EP["texture_width_px"])
    h = int(EP["texture_height_px"])
    scale = w / float(EP["width"])
    img = canvas(w, h, (211, 191, 152))
    img += ((fbm(w, h, 30, 61, 4) - 0.5) * 26.0)[..., None]
    cream = (222, 205, 172)
    brown = (42, 27, 16)
    terracotta = (146, 80, 44)
    gold = (196, 152, 64)
    teal = (28, 58, 62)
    ochre = (146, 100, 50)
    pale = (188, 206, 200)

    fill_poly(img, [(30, 30), (w - 30, 30), (w - 30, h - 30), (30, h - 30)], brown)
    fill_poly(img, [(120, 120), (w - 120, 120), (w - 120, h - 120), (120, h - 120)], cream)
    stroke(img, [(120, 120), (w - 120, 120), (w - 120, h - 120), (120, h - 120), (120, 120)], 10, gold)
    for i in range(34):
        x = 120 + i * (w - 240) / 33.0
        fill_poly(img, [(x, 128), (x + 14, 146), (x, 164), (x - 14, 146)], gold)

    cx = w * 0.5
    cy = h * 0.455
    r = 0.5 * float(EP["medallion_diameter"]) * scale
    disc(img, cx, cy, r + 34, brown)
    disc(img, cx, cy, r, teal)
    ring(img, cx, cy, r, 22, gold)
    ring(img, cx, cy, r - 36, 10, cream)
    for i in range(12):
        a = 2 * math.pi * i / 12
        stroke(img, spiral(cx + math.cos(a) * r * 0.88, cy + math.sin(a) * r * 0.88, 4, 18, 1.3, a), 4, gold)
    landmark_dome(img, cx - r * 0.42, cy + r * 0.05, r * 0.3, cream)
    landmark_wall(img, cx + r * 0.26, cy + r * 0.08, r * 0.26, cream)
    landmark_pyramid(img, cx + r * 0.66, cy + r * 0.1, r * 0.16, pale)
    route = []
    for i in range(40):
        t = i / 39.0
        route.append((cx - r * 0.62 + t * r * 1.24, cy - r * 0.06 + math.sin(t * 5.0) * r * 0.1))
    for i in range(0, len(route), 2):
        disc(img, route[i][0], route[i][1], 5.5, gold)
    camel(img, cx - r * 0.55, cy + r * 0.26, r * 0.34, (240, 226, 196))
    camel(img, cx - r * 0.3, cy + r * 0.34, r * 0.24, (240, 226, 196))

    for sx in (w * 0.145, w * 0.855):
        sr = 0.9 * scale
        sy = h * 0.44
        disc(img, sx, sy, sr + 18, brown)
        disc(img, sx, sy, sr, (222, 205, 172))
        ring(img, sx, sy, sr, 10, terracotta)
        if sx < cx:
            landmark_dome(img, sx, sy + sr * 0.35, sr * 0.9, (120, 72, 42))
        else:
            landmark_columns(img, sx, sy + sr * 0.42, sr * 0.8, (96, 62, 40))
        for k in range(8):
            a = 2 * math.pi * k / 8
            stroke(img, spiral(sx + math.cos(a) * sr * 0.72, sy + math.sin(a) * sr * 0.72, 4, 16, 1.2, a), 3, terracotta)

    for sx in (w * 0.28, w * 0.72):
        for k in range(6):
            yy = h * 0.62 + k * 38
            stroke(img, spiral(sx, yy, 5, 22, 1.4, 0) + spiral(sx, yy, 5, 22, 1.4, math.pi), 5, terracotta)

    frieze_top = h - 300
    fill_poly(img, [(80, frieze_top), (w - 80, frieze_top), (w - 80, h - 80), (80, h - 80)], (58, 38, 24))
    n_arch = 26
    aw = (w - 200) / n_arch
    for i in range(n_arch):
        ax = 100 + i * aw
        pts = [(ax + 8, h - 96), (ax + 8, frieze_top + 150)]
        for k in range(13):
            a = math.pi - math.pi * k / 12
            pts.append((ax + aw * 0.5 + (aw * 0.5 - 12) * math.cos(a), frieze_top + 150 - (aw * 0.5 - 12) * math.sin(a) * 0.0))
        pts.append((ax + aw - 8, frieze_top + 150))
        pts.append((ax + aw - 8, h - 96))
        stroke(img, [(ax + 8, h - 96), (ax + 8, frieze_top + 100)], 7, gold)
        stroke(img, [(ax + aw - 8, h - 96), (ax + aw - 8, frieze_top + 100)], 7, gold)
        arc = []
        for k in range(15):
            a = math.pi - math.pi * k / 14
            arc.append((ax + aw * 0.5 + (aw * 0.5 - 8) * math.cos(a), frieze_top + 100 - 52 * math.sin(a)))
        stroke(img, arc, 7, gold)
        disc(img, ax + aw * 0.5, frieze_top + 60, 6, terracotta)

    add_mosaic_grid(img, 9, 0.07)
    write_png(path, img)


def gen_tunnel_tile(path):
    size = 1024
    meters = 1.5
    rows = 10
    cols = 5
    tp_x = size / cols
    tp_y = size / rows
    ys, xs = np.mgrid[0:size, 0:size]
    rng = np.random.default_rng(71)
    var = rng.normal(0, 6.0, (rows, cols)).astype(np.float32)
    img = np.array([74, 76, 78], np.float32)[None, None, :] + var[(ys / tp_y).astype(int) % rows, (xs / tp_x).astype(int) % cols][..., None]
    img += ((fbm(size, size, 20, 72, 3) - 0.5) * 18.0)[..., None]
    joint = ((xs % tp_x) < 2) | ((ys % tp_y) < 2)
    img[joint] = img[joint] * 0.55
    write_png(path, img)


def generate_textures():
    gen_wall_tile(tex_path("wall_tile.png"))
    gen_marble(tex_path("marble_dark.png"), MAT["marble_dark"], MAT["marble_vein"], 31)
    gen_marble(tex_path("marble_black.png"), MAT["marble_black"], (58, 54, 50), 33, veins=2.6, contrast=0.8)
    gen_marble(tex_path("marble_white.png"), MAT["marble_white"], (176, 171, 160), 35, veins=2.2, contrast=0.55)
    gen_floor(tex_path("floor_granite.png"))
    gen_medallion(tex_path("floor_medallion.png"))
    gen_border(tex_path("floor_border.png"))
    gen_end_panel(tex_path("end_panel.png"))
    gen_tunnel_tile(tex_path("tunnel_tile.png"))
    print("textures written to", TEX_DIR)


# ==== SECTION 2: materials and mesh helpers ====


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.unit_settings.system = "METRIC"
scene.unit_settings.scale_length = 1.0


def new_coll(name):
    coll = bpy.data.collections.new(name)
    scene.collection.children.link(coll)
    return coll


C_SHELL = new_coll("Structure")
C_PYLON = new_coll("Pylons_Arches")
C_CORNICE = new_coll("Cornice")
C_FLOOR = new_coll("Floor")
C_RIBS = new_coll("Wall_Ribs")
C_MOSAIC = new_coll("Mosaic")
C_LIGHT = new_coll("Lights")
C_TRACK = new_coll("Track")
C_STAIRS = new_coll("Stairs")
C_CAM = new_coll("Cameras")

IMAGE_CACHE = {}


def load_image(path):
    if path not in IMAGE_CACHE:
        IMAGE_CACHE[path] = bpy.data.images.load(path, check_existing=True)
    return IMAGE_CACHE[path]


def mat_solid(name, color, rough, metallic=0.0, coat=0.0, emission=0.0, emit_color=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    c = color
    if isinstance(color, int):
        c = (color / 255.0, color / 255.0, color / 255.0)
    elif len(color) == 3:
        c = (color[0] / 255.0, color[1] / 255.0, color[2] / 255.0)
    bsdf.inputs["Base Color"].default_value = (c[0], c[1], c[2], 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.05
    if emission > 0:
        ec = emit_color
        if ec is None:
            ec = color
        if len(ec) == 3:
            ec = (ec[0] / 255.0, ec[1] / 255.0, ec[2] / 255.0)
        bsdf.inputs["Emission Color"].default_value = (ec[0], ec[1], ec[2], 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def mat_image(name, filename, meters, rough, metallic=0.0, bump=0.0, coat=0.0, emission=0.0, meters_v=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for node in list(nt.nodes):
        nt.nodes.remove(node)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.location = (-150, 0)
    tex.image = load_image(tex_path(filename))
    tex.interpolation = "Cubic"
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.location = (-700, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-450, 0)
    if meters_v is None:
        meters_v = meters
    mp.inputs["Scale"].default_value = (1.0 / meters, 1.0 / meters_v, 1.0)
    nt.links.new(uvn.outputs["UV"], mp.inputs["Vector"])
    nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    if coat > 0:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.04
    if bump > 0:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.location = (40, -320)
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = 0.006
        nt.links.new(tex.outputs["Color"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    if emission > 0:
        bsdf.inputs["Emission Color"].default_value = (1.0, 0.95, 0.88, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission
    return mat


def make_materials():
    m = {}
    m["wall"] = mat_image("Wall_Cream_Mosaic", "wall_tile.png", 2.0, 0.34, bump=0.35)
    m["rib"] = mat_solid("Rib_Dark", MAT["rib_dark"], 0.72)
    m["rib"].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.2
    m["marble"] = mat_image("Marble_Emperador", "marble_dark.png", 3.0, 0.3, coat=0.0)
    m["black"] = mat_image("Marble_Black", "marble_black.png", 3.0, 0.14, coat=0.3)
    m["white"] = mat_image("Marble_White", "marble_white.png", 3.0, 0.2, coat=0.15)
    m["vault"] = mat_solid("Vault_White_Paint", MAT["vault_white"], MAT["vault_roughness"])
    m["vault"].node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.25
    m["bronze"] = mat_solid("Bronze_Cornice", (104, 78, 38), 0.52, metallic=0.8)
    m["steel"] = mat_solid("Steel_Brushed", MAT["steel"], MAT["steel_roughness"], metallic=1.0)
    m["globe"] = mat_solid("Lamp_Glass", (255, 250, 240), 0.25, emission=6.0, emit_color=(255, 244, 224))
    m["floor"] = mat_image("Floor_Granite", "floor_granite.png", FL["texture_meters"], 0.19, coat=0.12)
    m["medallion"] = mat_image("Floor_Medallion", "floor_medallion.png", FL["medallion_diameter"], 0.2, coat=0.15)
    m["border"] = mat_image("Floor_Border", "floor_border.png", 4.0, 0.12, coat=0.4, meters_v=FL["border_width"])
    m["panel"] = mat_image("End_Panel_Mosaic", "end_panel.png", EP["width"], 0.32, meters_v=EP["height"], emission=0.08)
    m["tunnel"] = mat_image("Tunnel_Tile", "tunnel_tile.png", 1.5, 0.2)
    m["concrete"] = mat_solid("Concrete", (96, 92, 86), 0.75)
    m["ballast"] = mat_solid("Ballast", (48, 45, 41), 0.92)
    m["rail"] = mat_solid("Rail_Steel", (88, 84, 80), 0.32, metallic=0.95)
    m["edge"] = mat_solid("Platform_Edge_Stone", (104, 100, 94), 0.28, coat=0.2)
    m["led"] = mat_solid("Cornice_LED", (255, 244, 222), 0.5, emission=LGT["cornice_led_strength"], emit_color=(255, 238, 208))
    m["tube"] = mat_solid("Tube_Light", (255, 250, 240), 0.4, emission=9.0, emit_color=(230, 244, 255))
    m["void"] = mat_solid("Tunnel_Plug", (8, 8, 8), 0.9)
    return m


def recalc_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def uv_project(ob):
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uvl = me.uv_layers[0]
    for poly in me.polygons:
        n = poly.normal
        ax = 0
        if abs(n.y) >= abs(n.x) and abs(n.y) >= abs(n.z):
            ax = 1
        elif abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y):
            ax = 2
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if ax == 0:
                u = co.y
                w = co.z
            elif ax == 1:
                u = co.x
                w = co.z
            else:
                u = co.x
                w = co.y
            uvl.data[li].uv = (u, w)


def make_obj(name, verts, faces, coll, mat, smooth=True, uv=True, recalc=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(verbose=False)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for poly in me.polygons:
            poly.use_smooth = True
    if recalc:
        recalc_normals(ob)
    if uv:
        uv_project(ob)
    return ob


def apply_modifier(ob, mod):
    bpy.context.view_layer.objects.active = ob
    for sel in bpy.context.selected_objects:
        sel.select_set(False)
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)


def solidify(ob, thickness, offset=1.0):
    mod = ob.modifiers.new("Solidify", "SOLIDIFY")
    mod.thickness = thickness
    mod.offset = offset
    mod.use_rim = True
    apply_modifier(ob, mod)


BOX_FACES = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]


def add_box(name, x0, x1, y0, y1, z0, z1, coll, mat, smooth=False, uv=True):
    verts = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
             (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    return make_obj(name, verts, list(BOX_FACES), coll, mat, smooth=smooth, uv=uv)


def accum_box(verts, faces, x0, x1, y0, y1, z0, z1):
    base = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    for f in BOX_FACES:
        faces.append(tuple(base + i for i in f))


def add_prism_y(name, poly, y0, y1, coll, mat, smooth=False, uv=True):
    n = len(poly)
    verts = [(p[0], y0, p[1]) for p in poly] + [(p[0], y1, p[1]) for p in poly]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return make_obj(name, verts, faces, coll, mat, smooth=smooth, uv=uv)


def add_prism_x(name, poly, x0, x1, coll, mat, smooth=False, uv=True):
    n = len(poly)
    verts = [(x0, p[0], p[1]) for p in poly] + [(x1, p[0], p[1]) for p in poly]
    faces = [tuple(range(n)), tuple(range(n, 2 * n))[::-1]]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return make_obj(name, verts, faces, coll, mat, smooth=smooth, uv=uv)


def arch_profile(u_c, half_w, spring, crown, segs):
    pts = [(u_c - half_w, 0.0), (u_c - half_w, spring)]
    for k in range(1, segs):
        a = math.pi - math.pi * k / segs
        pts.append((u_c + half_w * math.cos(a), spring + (crown - spring) * math.sin(a)))
    pts.append((u_c + half_w, spring))
    pts.append((u_c + half_w, 0.0))
    return pts


def map_axis(u, z, w, axis):
    if axis == "x":
        return (w, u, z)
    return (u, w, z)


def add_arch_ring(name, u_c, hw_in, hw_out, spring, crown_in, crown_out, w0, w1, axis, coll, mat, segs):
    p_in = arch_profile(u_c, hw_in, spring, crown_in, segs)
    p_out = arch_profile(u_c, hw_out, spring, crown_out, segs)
    n = len(p_in)
    verts = []
    for p in p_in:
        verts.append(map_axis(p[0], p[1], w0, axis))
        verts.append(map_axis(p[0], p[1], w1, axis))
    off = n * 2
    for p in p_out:
        verts.append(map_axis(p[0], p[1], w0, axis))
        verts.append(map_axis(p[0], p[1], w1, axis))
    faces = []
    for i in range(n - 1):
        ai = i * 2
        bi = off + i * 2
        faces.append((ai, ai + 2, bi + 2, bi))
        faces.append((ai + 1, bi + 1, bi + 3, ai + 3))
        faces.append((ai, ai + 1, ai + 3, ai + 2))
        faces.append((bi, bi + 2, bi + 3, bi + 1))
    faces.append((0, 1, off + 1, off))
    j = (n - 1) * 2
    faces.append((j, off + j, off + j + 1, j + 1))
    return make_obj(name, verts, faces, coll, mat, smooth=True, uv=True)


def add_arch_surface(name, u_c, half_w, spring, crown, w0, w1, axis, coll, mat, segs, thickness):
    prof = arch_profile(u_c, half_w, spring, crown, segs)
    n = len(prof)
    verts = []
    for p in prof:
        verts.append(map_axis(p[0], p[1], w0, axis))
        verts.append(map_axis(p[0], p[1], w1, axis))
    faces = []
    for i in range(n - 1):
        faces.append((i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2))
    ob = make_obj(name, verts, faces, coll, mat, smooth=True, uv=True, recalc=False)
    solidify(ob, thickness, offset=1.0)
    return ob


def add_vault(name, x0, x1, spring, crown, y0, y1, segs, thickness, coll, mat):
    cx = (x0 + x1) * 0.5
    hw = (x1 - x0) * 0.5
    prof = []
    for k in range(segs + 1):
        a = math.pi - math.pi * k / segs
        prof.append((cx + hw * math.cos(a), spring + (crown - spring) * math.sin(a)))
    verts = []
    uvs = []
    for i, p in enumerate(prof):
        verts.append((p[0], y0, p[1]))
        verts.append((p[0], y1, p[1]))
    faces = []
    for i in range(segs):
        faces.append((i * 2, i * 2 + 2, i * 2 + 3, i * 2 + 1))
    ob = make_obj(name, verts, faces, coll, mat, smooth=True, uv=False, recalc=False)
    me = ob.data
    uvl = me.uv_layers.new(name="UVMap")
    arc = 0.0
    lengths = [0.0]
    for i in range(1, len(prof)):
        arc += math.hypot(prof[i][0] - prof[i - 1][0], prof[i][1] - prof[i - 1][1])
        lengths.append(arc)
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            pi = vi // 2
            uvl.data[li].uv = (y0 if vi % 2 == 0 else y1, lengths[pi])
    solidify(ob, thickness, offset=1.0)
    return ob


def add_arch_endcap(name, y, x0, x1, spring, crown, thickness, coll, mat, segs):
    cx = (x0 + x1) * 0.5
    hw = (x1 - x0) * 0.5
    poly = [(x0, 0.0), (x0, spring)]
    for k in range(1, segs):
        a = math.pi - math.pi * k / segs
        poly.append((cx + hw * math.cos(a), spring + (crown - spring) * math.sin(a)))
    poly.append((x1, spring))
    poly.append((x1, 0.0))
    return add_prism_y(name, poly, y, y + thickness, coll, mat)


def add_tube(name, pts, radius, sides, coll, mat):
    n = len(pts)
    verts = []
    for i in range(n):
        p = Vector(pts[i])
        if i == 0:
            t = Vector(pts[1]) - p
        elif i == n - 1:
            t = p - Vector(pts[n - 2])
        else:
            t = Vector(pts[i + 1]) - Vector(pts[i - 1])
        t.normalize()
        ref = Vector((0.0, 0.0, 1.0))
        if abs(t.dot(ref)) > 0.95:
            ref = Vector((0.0, 1.0, 0.0))
        n1 = t.cross(ref).normalized()
        n2 = t.cross(n1).normalized()
        for k in range(sides):
            a = 2 * math.pi * k / sides
            verts.append(tuple(p + n1 * (math.cos(a) * radius) + n2 * (math.sin(a) * radius)))
    faces = []
    for i in range(n - 1):
        for k in range(sides):
            k2 = (k + 1) % sides
            faces.append((i * sides + k, i * sides + k2, (i + 1) * sides + k2, (i + 1) * sides + k))
    faces.append(tuple(range(sides))[::-1])
    faces.append(tuple(range((n - 1) * sides, n * sides)))
    return make_obj(name, verts, faces, coll, mat, smooth=True, uv=False)


def add_uv_sphere(name, radius, location, coll, mat, segs=32, rings=16):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=segs, v_segments=rings, radius=radius)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = location
    coll.objects.link(ob)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


def add_cylinder(name, radius, depth, location, coll, mat, segs=32, rot=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=depth)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = location
    if rot is not None:
        ob.rotation_euler = rot
    coll.objects.link(ob)
    me.materials.append(mat)
    for poly in me.polygons:
        poly.use_smooth = True
    return ob


# ==== SECTION 3: architecture ====

M = {}

PHW = CH["width"] * 0.5
PYL_OUT = PHW + PY["thickness"]
PLAT_E = PLATFORM_W * 0.5
TRACK_C = TRACK_SPACING * 0.5
SPRING = CH["spring_height"]
CROWN = CH["crown_height"]
ARCH_HW = PY["arch_width"] * 0.5
ARCH_SPRING = PY["arch_spring_height"]
ARCH_CROWN = PY["arch_crown_height"]
FRAME_W = PY["frame_width"]
BASE_H = PY["baseboard_height"]
OPENINGS = [-HALF_L + PITCH * (i + 0.5) for i in range(BAYS)]
SIDE_SPRING = SH["spring_height"]
SIDE_CROWN = SH["crown_height"]


def pier_ranges():
    ranges = [(-HALF_L, OPENINGS[0] - ARCH_HW)]
    for i in range(BAYS - 1):
        ranges.append((OPENINGS[i] + ARCH_HW, OPENINGS[i] + ARCH_HW + PY["pier_width"]))
    ranges.append((OPENINGS[-1] + ARCH_HW, HALF_L))
    return ranges


def add_quad_panel(name, x0, x1, z0, z1, y, coll, mat, flip=False):
    if flip:
        verts = [(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)]
    else:
        verts = [(x0, y, z0), (x1, y, z0), (x1, y, z1), (x0, y, z1)]
    ob = make_obj(name, verts, [(0, 1, 2, 3)], coll, mat, smooth=False, uv=False, recalc=False)
    me = ob.data
    uvl = me.uv_layers.new(name="UVMap")
    for li in range(4):
        co = me.vertices[me.loops[li].vertex_index].co
        uvl.data[li].uv = (co.x - x0, co.z - z0)
    return ob


def add_disc(name, cx, cy, radius, z, coll, mat, segs=96):
    verts = [(cx, cy, z)]
    for k in range(segs):
        a = 2 * math.pi * k / segs
        verts.append((cx + radius * math.cos(a), cy + radius * math.sin(a), z))
    faces = [(0, 1 + k, 1 + (k + 1) % segs) for k in range(segs)]
    ob = make_obj(name, verts, faces, coll, mat, smooth=False, uv=False, recalc=False)
    me = ob.data
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uvl.data[li].uv = (co.x - cx + radius, co.y - cy + radius)
    return ob


def build_floor():
    add_box("Platform_Slab", -PLAT_E, PLAT_E, -HALF_L, HALF_L, -0.45, 0.0, C_FLOOR, M["floor"])
    for sign in (-1, 1):
        add_box("Platform_Edge_Wall_" + ("L" if sign < 0 else "R"),
                sign * PLAT_E - 0.2, sign * PLAT_E, -HALF_L, HALF_L, -1.43, 0.0, C_FLOOR, M["concrete"])
        add_box("Platform_Edge_Stone_" + ("L" if sign < 0 else "R"),
                min(sign * PLAT_E, sign * (PLAT_E - 0.35)), max(sign * PLAT_E, sign * (PLAT_E - 0.35)),
                -HALF_L, HALF_L, 0.0, 0.004, C_FLOOR, M["edge"])
    for i in range(int(FL["medallion_count"])):
        y = (i - (int(FL["medallion_count"]) - 1) * 0.5) * FL["medallion_spacing"]
        add_disc("Floor_Medallion_%02d" % i, 0.0, y, FL["medallion_diameter"] * 0.5, FL["medallion_offset_z"], C_FLOOR, M["medallion"])
    for sign in (-1, 1):
        xc = sign * (PHW - FL["border_inset"])
        add_box("Floor_Border_" + ("L" if sign < 0 else "R"),
                xc - FL["border_width"] * 0.5, xc + FL["border_width"] * 0.5,
                -HALF_L, HALF_L, FL["border_offset_z"], FL["border_offset_z"] + 0.004, C_FLOOR, M["border"])


def build_vaults():
    add_vault("Vault_Central", -PHW, PHW, SPRING, CROWN, -HALF_L, HALF_L,
              CH["vault_segments"], CH["vault_thickness"], C_SHELL, M["vault"])
    for sign in (-1, 1):
        name = "Vault_Side_R"
        x0 = PYL_OUT
        x1 = SH["outer_wall"]
        if sign < 0:
            name = "Vault_Side_L"
            x0 = -SH["outer_wall"]
            x1 = -PYL_OUT
        add_vault(name, x0, x1, SIDE_SPRING, SIDE_CROWN, -HALF_L, HALF_L,
                  SH["vault_segments"], CH["vault_thickness"], C_SHELL, M["vault"])


def build_side_walls():
    for sign in (-1, 1):
        side = "L" if sign < 0 else "R"
        x_face = sign * SH["outer_wall"]
        x_out = x_face + sign * 0.3
        xa = min(x_face, x_out)
        xb = max(x_face, x_out)
        add_box("Side_Wall_Base_" + side, xa, xb, -HALF_L, HALF_L, SH["track_bed_z"], SH["track_wall_tile_height"], C_SHELL, M["tunnel"])
        add_box("Side_Wall_Upper_" + side, xa, xb, -HALF_L, HALF_L, SH["track_wall_tile_height"], SPRING, C_SHELL, M["wall"])


def build_cornice():
    zb = CO["z_bottom"]
    pr = CO["projection"]
    h = CO["height"]
    prof = [(PHW, zb), (PHW - pr, zb), (PHW - pr, zb + h * 0.34),
            (PHW - pr + 0.06, zb + h * 0.48), (PHW - pr + 0.06, zb + h * 0.9), (PHW, zb + h)]
    for sign in (-1, 1):
        side = "L" if sign < 0 else "R"
        poly = [(sign * x, z) for (x, z) in prof]
        add_prism_y("Cornice_" + side, poly, -HALF_L, HALF_L, C_CORNICE, M["bronze"])
        x_led = sign * (PHW - pr + 0.02)
        add_box("Cornice_LED_" + side, x_led - 0.015, x_led + 0.015, -HALF_L + 0.1, HALF_L - 0.1,
                zb - 0.02, zb + 0.045, C_CORNICE, M["led"])


def build_pylon_wall(sign):
    side = "L" if sign < 0 else "R"
    xi = sign * PHW
    xo = sign * PYL_OUT
    xa = min(xi, xo)
    xb = max(xi, xo)
    piers = pier_ranges()
    verts = []
    faces = []
    for (a, b) in piers:
        accum_box(verts, faces, xa, xb, a, b, 0.0, SPRING)
    make_obj("Pylon_Wall_" + side, verts, faces, C_PYLON, M["wall"], smooth=False, uv=True)
    for idx, yc in enumerate(OPENINGS):
        poly = [(yc - ARCH_HW, ARCH_SPRING)]
        for k in range(1, PY["arch_segments"]):
            a = math.pi - math.pi * k / PY["arch_segments"]
            poly.append((yc + ARCH_HW * math.cos(a), ARCH_SPRING + (ARCH_CROWN - ARCH_SPRING) * math.sin(a)))
        poly.append((yc + ARCH_HW, ARCH_SPRING))
        poly.append((yc + ARCH_HW, SPRING))
        poly.append((yc - ARCH_HW, SPRING))
        add_prism_x("Spandrel_%s_%02d" % (side, idx), poly, xa, xb, C_PYLON, M["wall"], smooth=False)
    for face_x, inward, tag in ((xi, -sign, "in"), (xo, sign, "out")):
        p0 = face_x
        p1 = face_x + inward * PY["baseboard_projection"]
        verts = []
        faces = []
        for (a, b) in piers:
            accum_box(verts, faces, min(p0, p1), max(p0, p1), a, b, 0.0, BASE_H)
        make_obj("Plinth_%s_%s" % (side, tag), verts, faces, C_PYLON, M["marble"], smooth=False, uv=True)


def build_arches(sign):
    side = "L" if sign < 0 else "R"
    xi = sign * PHW
    xo = sign * PYL_OUT
    for idx, yc in enumerate(OPENINGS):
        for face_x, inward in ((xi, -sign), (xo, sign)):
            add_arch_ring("ArchFrame_%s_%s_%02d" % (side, "in" if inward == -sign else "out", idx),
                          yc, ARCH_HW + 0.003, ARCH_HW + FRAME_W, ARCH_SPRING, ARCH_CROWN + 0.003, ARCH_CROWN + FRAME_W,
                          face_x, face_x + inward * PY["frame_projection"], "x", C_PYLON, M["marble"],
                          PY["arch_segments"])
        add_arch_ring("ArchReveal_%s_%02d" % (side, idx),
                      yc, ARCH_HW - 0.03, ARCH_HW + 0.005, ARCH_SPRING, ARCH_CROWN - 0.03, ARCH_CROWN + 0.005,
                      min(xi, xo), max(xi, xo), "x", C_PYLON, M["marble"], PY["arch_segments"])


def add_ribbon_geo(verts, faces, pts, x, depth, width):
    n = len(pts)
    base = len(verts)
    for i in range(n):
        p_prev = pts[max(0, i - 1)]
        p_next = pts[min(n - 1, i + 1)]
        ty = p_next[0] - p_prev[0]
        tz = p_next[1] - p_prev[1]
        ln = math.hypot(ty, tz)
        if ln < 1e-9:
            ln = 1.0
        ny = -tz / ln
        nz = ty / ln
        y = pts[i][0]
        z = pts[i][1]
        for xi in (0.0, depth):
            for sg in (-1.0, 1.0):
                verts.append((x + xi, y + ny * width * 0.5 * sg, z + nz * width * 0.5 * sg))
    for i in range(n - 1):
        a = base + i * 4
        b = base + (i + 1) * 4
        faces.append((a, a + 2, b + 2, b))
        faces.append((a + 1, b + 1, b + 3, a + 3))
        faces.append((a, b, b + 1, a + 1))
        faces.append((a + 2, a + 3, b + 3, b + 2))
    faces.append((base, base + 1, base + 3, base + 2))
    e = base + (n - 1) * 4
    faces.append((e, e + 2, e + 3, e + 1))


def bezier_pts(p0, p1, p2, p3, n):
    pts = []
    for i in range(n + 1):
        t = i / n
        mt = 1.0 - t
        x = mt * mt * mt * p0[0] + 3 * mt * mt * t * p1[0] + 3 * mt * t * t * p2[0] + t * t * t * p3[0]
        z = mt * mt * mt * p0[1] + 3 * mt * mt * t * p1[1] + 3 * mt * t * t * p2[1] + t * t * t * p3[1]
        pts.append((x, z))
    return pts


def build_ribs():
    piers = pier_ranges()
    for sign in (-1, 1):
        side = "L" if sign < 0 else "R"
        for face_x, inward, tag in ((sign * PHW, -sign, "in"), (sign * PYL_OUT, sign, "out")):
            verts = []
            faces = []
            for yc in OPENINGS:
                for R in RB["radii"]:
                    pts = [(yc - R, RB["base_z"]), (yc - R, ARCH_SPRING)]
                    rise = min(R * RB["vertical_rise_factor"], RB["max_rise"])
                    segs = RB["segments"]
                    for k in range(1, segs):
                        a = math.pi - math.pi * k / segs
                        pts.append((yc + R * math.cos(a), ARCH_SPRING + rise * math.sin(a)))
                    pts.append((yc + R, ARCH_SPRING))
                    pts.append((yc + R, RB["base_z"]))
                    add_ribbon_geo(verts, faces, pts, face_x + inward * 0.004, inward * RB["depth"], RB["width"])
            for (a, b) in piers:
                pc = (a + b) * 0.5
                half = (b - a) * 0.5
                for k in range(3):
                    spread = min(0.35 + 0.28 * k, half - 0.12)
                    for s in (-1, 1):
                        pts = bezier_pts((pc, RB["base_z"]), (pc + s * spread * 0.15, 1.7),
                                         (pc + s * spread * 0.55, 3.5), (pc + s * spread, 4.55), 14)
                        add_ribbon_geo(verts, faces, pts, face_x + inward * 0.004, inward * RB["depth"], RB["width"])
            make_obj("Wall_Ribs_%s_%s" % (side, tag), verts, faces, C_RIBS, M["rib"], smooth=True, uv=False)


def add_hole_panel(name, x0, x1, z0, z1, cx, hw, spring, crown, y, thickness, coll, mat, cell=0.1, flip=False):
    nx = max(4, int(round((x1 - x0) / cell)))
    nz = max(4, int(round((z1 - z0) / cell)))
    verts = []
    for j in range(nz + 1):
        for i in range(nx + 1):
            verts.append((x0 + (x1 - x0) * i / nx, y, z0 + (z1 - z0) * j / nz))
    faces = []
    for j in range(nz):
        for i in range(nx):
            xc = x0 + (x1 - x0) * (i + 0.5) / nx
            zc = z0 + (z1 - z0) * (j + 0.5) / nz
            dx = xc - cx
            inside = False
            if abs(dx) < hw:
                rise = crown - spring
                if zc < spring:
                    inside = True
                elif rise > 0.001:
                    if (dx * dx) / (hw * hw) + ((zc - spring) * (zc - spring)) / (rise * rise) < 1.0:
                        inside = True
                else:
                    inside = True
            if inside:
                continue
            a = j * (nx + 1) + i
            if flip:
                faces.append((a, a + nx + 1, a + nx + 2, a + 1))
            else:
                faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    ob = make_obj(name, verts, faces, coll, mat, smooth=False, uv=True, recalc=False)
    solidify(ob, thickness, offset=1.0)
    return ob


def add_vault_cap(name, x0, x1, spring, crown, y, thickness, coll, mat, segs):
    cx = (x0 + x1) * 0.5
    hw = (x1 - x0) * 0.5
    poly = [(x0, spring)]
    for k in range(1, segs):
        a = math.pi - math.pi * k / segs
        poly.append((cx + hw * math.cos(a), spring + (crown - spring) * math.sin(a)))
    poly.append((x1, spring))
    return add_prism_y(name, poly, y, y + thickness, coll, mat)


def build_end_wall_mosaic():
    segs = CH["vault_segments"]
    poly = [(-PHW, 0.0), (-PHW, SPRING)]
    for k in range(1, segs):
        a = math.pi - math.pi * k / segs
        poly.append((PHW * math.cos(a), SPRING + (CROWN - SPRING) * math.sin(a)))
    poly.append((PHW, SPRING))
    poly.append((PHW, 0.0))
    add_prism_y("End_Wall_Mosaic", poly, -HALF_L - 0.4, -HALF_L, C_SHELL, M["wall"])
    add_box("End_Wall_Plinth", -PHW, PHW, -HALF_L - 0.02, -HALF_L + 0.03, 0.0, 0.4, C_MOSAIC, M["marble"])
    panel = add_quad_panel("Mosaic_End_Panel", -EP["width"] * 0.5, EP["width"] * 0.5, 0.35, 0.35 + EP["height"],
                           -HALF_L + EP["offset"], C_MOSAIC, M["panel"])
    fx = EP["width"] * 0.5
    zt = 0.35 + EP["height"]
    yf = -HALF_L + EP["offset"] + 0.004
    add_box("Mosaic_Frame_L", -fx - 0.1, -fx, -HALF_L, yf, 0.25, zt + 0.1, C_MOSAIC, M["marble"], smooth=False)
    add_box("Mosaic_Frame_R", fx, fx + 0.1, -HALF_L, yf, 0.25, zt + 0.1, C_MOSAIC, M["marble"], smooth=False)
    add_box("Mosaic_Frame_T", -fx - 0.1, fx + 0.1, -HALF_L, yf, zt, zt + 0.1, C_MOSAIC, M["marble"], smooth=False)
    add_box("Mosaic_Frame_B", -fx - 0.1, fx + 0.1, -HALF_L, yf, 0.25, 0.35, C_MOSAIC, M["marble"], smooth=False)
    return panel


def build_side_end_walls():
    for sign in (-1, 1):
        side = "L" if sign < 0 else "R"
        y_end = sign * HALF_L
        if sign < 0:
            x0 = -SH["outer_wall"]
            x1 = -PYL_OUT
            cx = -TRACK_C
            y_wall = y_end
            flip = False
            y_cap = y_end - 0.4
        else:
            x0 = PYL_OUT
            x1 = SH["outer_wall"]
            cx = TRACK_C
            y_wall = y_end
            flip = True
            y_cap = y_end
        add_hole_panel("Side_EndWall_" + side, x0, x1, SH["track_bed_z"], SPRING, cx,
                       SH["tunnel_radius"], SH["tunnel_spring"], SH["tunnel_spring"] + SH["tunnel_radius"],
                       y_wall, 0.4, C_SHELL, M["wall"], cell=0.1, flip=flip)
        add_vault_cap("Side_EndWall_Vault_" + side, x0, x1, SPRING, SIDE_CROWN,
                      y_cap, 0.4, C_SHELL, M["vault"], SH["vault_segments"])
        add_arch_ring("Portal_Frame_" + side, cx, SH["tunnel_radius"], SH["tunnel_radius"] + 0.3,
                      SH["tunnel_spring"], SH["tunnel_spring"] + SH["tunnel_radius"],
                      SH["tunnel_spring"] + SH["tunnel_radius"] + 0.3,
                      y_end, y_end - sign * 0.06, "y", C_SHELL, M["marble"], 28)
        build_tunnel(sign)


def build_tunnel(sign):
    y0 = sign * HALF_L
    y1 = sign * (HALF_L + SH["tunnel_length"])
    cx = TRACK_C if sign > 0 else -TRACK_C
    r = SH["tunnel_radius"]
    spring = SH["tunnel_spring"]
    base = SH["track_bed_z"]
    segs = SH["tunnel_segments"]
    prof = [(cx - r, base), (cx - r, spring)]
    for k in range(1, segs):
        a = math.pi - math.pi * k / segs
        prof.append((cx + r * math.cos(a), spring + r * math.sin(a)))
    prof.append((cx + r, spring))
    prof.append((cx + r, base))
    verts = []
    for p in prof:
        verts.append((p[0], y0, p[1]))
        verts.append((p[0], y1, p[1]))
    faces = []
    for i in range(len(prof) - 1):
        faces.append((i * 2, i * 2 + 1, i * 2 + 3, i * 2 + 2))
    ob = make_obj("Tunnel_" + ("L" if sign < 0 else "R"), verts, faces, C_SHELL, M["tunnel"], smooth=True, uv=True, recalc=False)
    solidify(ob, 0.25, offset=1.0)
    y_far = sign * (HALF_L + SH["tunnel_length"])
    add_box("Tunnel_Plug_" + ("L" if sign < 0 else "R"), cx - r, cx + r,
            min(y_far, y_far - sign * 0.3), max(y_far, y_far - sign * 0.3),
            base, spring + r, C_SHELL, M["void"])


def build_track():
    for sign in (-1, 1):
        side = "L" if sign < 0 else "R"
        cx = sign * TRACK_C
        x0 = min(sign * PLAT_E, sign * SH["outer_wall"])
        x1 = max(sign * PLAT_E, sign * SH["outer_wall"])
        add_box("Ballast_" + side, x0, x1, -HALF_L, HALF_L, SH["track_bed_z"] - 0.25, SH["track_bed_z"], C_TRACK, M["ballast"])
        half_g = SH["gauge"] * 0.5
        rail_poly = [(-0.075, -1.27), (0.075, -1.27), (0.075, -1.24), (0.012, -1.24),
                     (0.012, -1.17), (0.0375, -1.17), (0.0375, -1.10), (-0.0375, -1.10),
                     (-0.0375, -1.17), (-0.012, -1.17), (-0.012, -1.24), (-0.075, -1.24)]
        for k, off in enumerate((-half_g, half_g)):
            poly = [(cx + off + p[0], p[1]) for p in rail_poly]
            add_prism_y("Rail_%s_%d" % (side, k), poly, -HALF_L - SH["tunnel_length"], HALF_L + SH["tunnel_length"], C_TRACK, M["rail"], smooth=False)
        add_box("Contact_Rail_" + side, cx + sign * 1.1 - 0.03, cx + sign * 1.1 + 0.03, -HALF_L, HALF_L, -0.74, -0.68, C_TRACK, M["steel"])

    sleeper = add_box("Sleeper_Proto", -SH["sleeper_length"] * 0.5, SH["sleeper_length"] * 0.5,
                      -SH["sleeper_width"] * 0.5, SH["sleeper_width"] * 0.5,
                      SH["track_bed_z"], SH["track_bed_z"] + SH["sleeper_height"], C_TRACK, M["concrete"], smooth=False)
    n_sleep = int(LENGTH / SH["sleeper_spacing"]) - 1
    for sign in (-1, 1):
        for i in range(n_sleep):
            y = -HALF_L + 0.55 + i * SH["sleeper_spacing"]
            dup = sleeper.copy()
            dup.name = "Sleeper_%s_%03d" % ("L" if sign < 0 else "R", i)
            C_TRACK.objects.link(dup)
            dup.location = (sign * TRACK_C, y, 0.0)
    sleeper.hide_render = True
    sleeper.hide_viewport = True


def build_chandeliers():
    proto_parts = []
    g = add_uv_sphere("Chandelier_Glass_Proto", LMP["globe_diameter"] * 0.5, (0, 0, LMP["globe_center_z"]), C_LIGHT, M["globe"], 32, 16)
    proto_parts.append(g)
    ring_mesh = add_cylinder("Chandelier_Ring_Proto", LMP["ring_diameter"] * 0.5, 0.045, (0, 0, LMP["globe_center_z"]), C_LIGHT, M["bronze"], 40)
    proto_parts.append(ring_mesh)
    stem = add_tube("Chandelier_Stem_Proto", [(0, 0, LMP["globe_center_z"] + 0.42), (0, 0, CROWN - 0.02)], LMP["rod_radius"], 8, C_LIGHT, M["steel"])
    proto_parts.append(stem)
    for k in range(3):
        a = 2 * math.pi * k / 3 + 0.4
        pts = [(0.42 * math.cos(a), 0.42 * math.sin(a), LMP["globe_center_z"] + 0.25),
               (0.12 * math.cos(a), 0.12 * math.sin(a), CROWN - 0.05)]
        rod = add_tube("Chandelier_Rod_%d_Proto" % k, pts, LMP["rod_radius"] * 0.8, 6, C_LIGHT, M["steel"])
        proto_parts.append(rod)
    count = int(LMP["count"])
    step = LENGTH / count
    for i in range(count):
        y = -HALF_L + step * (i + 0.5)
        for j, part in enumerate(proto_parts):
            dup = part.copy()
            dup.name = "Chandelier_%02d_Part_%d" % (i, j)
            C_LIGHT.objects.link(dup)
            dup.location = (part.location.x, y, part.location.z)
    for part in proto_parts:
        part.hide_render = True
        part.hide_viewport = True


def build_stairs():
    ys = STA["y_start"]
    steps = int(STA["steps"])
    run = steps * STA["tread"]
    top_z = steps * STA["rise"]
    width = STA["width"]
    hw = width * 0.5
    for i in range(steps):
        y0 = ys + i * STA["tread"]
        add_box("Stair_Step_%02d" % i, -hw, hw, y0, y0 + STA["tread"], 0.0, (i + 1) * STA["rise"], C_STAIRS, M["floor"], smooth=False)
    add_box("Stair_Landing", -hw, hw, ys + run, ys + run + STA["landing_length"], 0.0, top_z, C_STAIRS, M["floor"], smooth=False)
    add_box("Stair_Floor_End", -hw, hw, ys + run + STA["landing_length"], ys + STA["corridor_length"], 0.0, top_z, C_STAIRS, M["floor"], smooth=False)
    for sign in (-1, 1):
        add_box("Stair_Wall_" + ("L" if sign < 0 else "R"), sign * hw, sign * (hw + 0.35), ys, ys + STA["corridor_length"],
                0.0, SPRING, C_STAIRS, M["white"], smooth=False)
    add_vault("Stair_Vault", -hw, hw, STA["vault_spring"], STA["vault_crown"], ys, ys + STA["corridor_length"],
              CH["vault_segments"], CH["vault_thickness"], C_STAIRS, M["vault"])
    add_box("Stair_End_Plug", -hw, hw, ys + STA["corridor_length"] - 0.2, ys + STA["corridor_length"], 0.0, STA["vault_crown"], C_STAIRS, M["void"])
    add_hole_panel("End_Wall_Stairs", -PHW, PHW, 0.0, SPRING, 0.0, hw, STA["opening_spring"], STA["opening_crown"],
                   HALF_L - 0.4, 0.4, C_SHELL, M["white"], cell=0.1, flip=True)
    add_vault_cap("End_Wall_Stairs_Vault", -PHW, PHW, SPRING, CROWN, HALF_L - 0.4, 0.4, C_SHELL, M["vault"], CH["vault_segments"])
    add_arch_ring("Stair_Arch_Frame", 0.0, hw, hw + 0.3, STA["opening_spring"], STA["opening_crown"], STA["opening_crown"] + 0.3,
                  HALF_L - 0.46, HALF_L - 0.4, "y", C_STAIRS, M["black"], 32)
    for x in (-hw + 0.25, 0.0, hw - 0.25):
        pts = []
        for k in range(9):
            y = ys + 0.2 + k * (run + STA["landing_length"] - 0.4) / 8.0
            z = min(top_z, max(0.0, (y - ys) * STA["rise"] / STA["tread"])) + 0.9
            pts.append((x, y, z))
        add_tube("Handrail_%s" % ("c" if x == 0 else ("l" if x < 0 else "r")), pts, 0.022, 10, C_STAIRS, M["steel"])
        for k in range(5):
            y = ys + 0.4 + k * run / 4.0
            z = min(top_z, max(0.0, (y - ys) * STA["rise"] / STA["tread"]))
            add_tube("Post_%s_%d" % ("c" if x == 0 else ("l" if x < 0 else "r"), k),
                     [(x, y, z), (x, y, z + 0.9)], 0.016, 8, C_STAIRS, M["steel"])


def build_lights():
    count = int(LMP["count"])
    step = LENGTH / count
    for i in range(count):
        y = -HALF_L + step * (i + 0.5)
        light_data = bpy.data.lights.new("VaultFill_%02d" % i, "AREA")
        light_data.energy = LGT["vault_area_power"]
        light_data.shape = "SQUARE"
        light_data.size = LGT["vault_area_size"]
        light_data.color = (1.0, 0.965, 0.9)
        lo = bpy.data.objects.new("VaultFill_%02d" % i, light_data)
        lo.location = (0.0, y, LGT["vault_area_z"])
        C_LIGHT.objects.link(lo)
    for sign in (-1, 1):
        for i in range(10):
            y = -HALF_L + 5.2 + i * 10.4
            light_data = bpy.data.lights.new("SideFill_%s_%02d" % ("L" if sign < 0 else "R", i), "AREA")
            light_data.energy = LGT["side_area_power"]
            light_data.shape = "SQUARE"
            light_data.size = 4.0
            light_data.color = (1.0, 0.95, 0.88)
            lo = bpy.data.objects.new("SideFill_%02d_%s" % (i, "L" if sign < 0 else "R"), light_data)
            lo.location = (sign * 11.5, y, LGT["side_area_z"])
            C_LIGHT.objects.link(lo)
        for i in range(10):
            y = -HALF_L + 5.2 + i * 10.4
            add_cylinder("Side_Tube_%02d_%s" % (i, "L" if sign < 0 else "R"), LGT["side_tube_radius"],
                         LGT["side_tube_length"], (sign * 12.2, y, 5.85), C_LIGHT, M["tube"], 12, (math.pi * 0.5, 0.0, 0.0))
    for sign in (-1, 1):
        for i in range(6):
            y = -HALF_L + 8.0 + i * 16.0
            light_data = bpy.data.lights.new("Passage_%s_%d" % ("L" if sign < 0 else "R", i), "POINT")
            light_data.energy = 60.0
            light_data.color = (1.0, 0.86, 0.68)
            light_data.shadow_soft_size = 0.4
            lo = bpy.data.objects.new("Passage_%s_%d" % ("L" if sign < 0 else "R", i), light_data)
            lo.location = (sign * 6.0, y, 2.9)
            C_LIGHT.objects.link(lo)
    light_data = bpy.data.lights.new("Panel_Wash", "AREA")
    light_data.energy = LGT["panel_area_power"]
    light_data.size = 5.0
    light_data.shape = "SQUARE"
    light_data.color = (1.0, 0.93, 0.84)
    lo = bpy.data.objects.new("Panel_Wash", light_data)
    lo.location = (0.0, -HALF_L + 4.5, 3.6)
    lo.rotation_euler = (math.radians(-90), 0.0, 0.0)
    C_LIGHT.objects.link(lo)
    light_data = bpy.data.lights.new("Stair_Fill", "AREA")
    light_data.energy = LGT["stair_area_power"]
    light_data.size = 4.0
    light_data.shape = "SQUARE"
    light_data.color = (1.0, 0.93, 0.84)
    lo = bpy.data.objects.new("Stair_Fill", light_data)
    lo.location = (0.0, STA["y_start"] + 5.0, 6.3)
    C_LIGHT.objects.link(lo)
    for i, y in enumerate((STA["y_start"] + 2.5, STA["y_start"] + 8.0)):
        light_data = bpy.data.lights.new("Stair_VaultFill_%d" % i, "AREA")
        light_data.energy = 260.0
        light_data.shape = "SQUARE"
        light_data.size = 3.5
        light_data.color = (1.0, 0.94, 0.86)
        lo = bpy.data.objects.new("Stair_VaultFill_%d" % i, light_data)
        lo.location = (0.0, y, 5.8)
        lo.rotation_euler = (math.pi, 0.0, 0.0)
        C_LIGHT.objects.link(lo)
    for i, y in enumerate((STA["y_start"] + 1.0, STA["y_start"] + 5.0, STA["y_start"] + 9.0, STA["y_start"] - 1.0)):
        light_data = bpy.data.lights.new("Stair_Glow_%d" % i, "POINT")
        light_data.energy = 90.0
        light_data.color = (1.0, 0.9, 0.78)
        light_data.shadow_soft_size = 0.8
        lo = bpy.data.objects.new("Stair_Glow_%d" % i, light_data)
        lo.location = (0.0, y, 5.4)
        C_LIGHT.objects.link(lo)
    for i, y in enumerate((-HALF_L + 2.5, HALF_L - 2.0)):
        light_data = bpy.data.lights.new("End_Wash_%d" % i, "POINT")
        light_data.energy = 180.0
        light_data.color = (1.0, 0.9, 0.78)
        light_data.shadow_soft_size = 1.2
        lo = bpy.data.objects.new("End_Wash_%d" % i, light_data)
        lo.location = (0.0, y, 5.9)
        C_LIGHT.objects.link(lo)


# ==== SECTION 4: cameras, render, QA ====


def look_at(ob, target):
    direction = Vector(target) - ob.location
    ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def build_cameras():
    cams = {}
    for name in ("hall_axis", "end_wall", "side_hall", "stairs", "overview"):
        data = CAM[name]
        cd = bpy.data.cameras.new("CAM_" + name)
        cd.lens = CAM["lens"]
        cd.sensor_width = 36.0
        cd.clip_start = 0.05
        cd.clip_end = 400.0
        ob = bpy.data.objects.new("CAM_" + name, cd)
        ob.location = tuple(data["loc"])
        C_CAM.objects.link(ob)
        look_at(ob, data["target"])
        cams[name] = ob
    data = CAM["top_ortho"]
    cd = bpy.data.cameras.new("CAM_top_ortho")
    cd.type = "ORTHO"
    cd.ortho_scale = data["ortho_scale"]
    cd.clip_start = 0.05
    cd.clip_end = 300.0
    ob = bpy.data.objects.new("CAM_top_ortho", cd)
    ob.location = tuple(data["loc"])
    C_CAM.objects.link(ob)
    ob.rotation_euler = (0.0, 0.0, math.pi * 0.5)
    cams["top_ortho"] = ob
    return cams


def setup_render():
    scene.render.engine = RND["engine"]
    scene.cycles.device = RND["device"]
    scene.cycles.samples = int(RND["samples"])
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = bool(RND["denoise"])
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = int(RND["max_bounces"])
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.cycles.sample_clamp_indirect = float(RND["clamp_indirect"])
    scene.render.resolution_x = int(RND["width"])
    scene.render.resolution_y = int(RND["height"])
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = RND["view_transform"]
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = float(LGT["exposure"])
    scene.view_settings.gamma = 1.0
    world = bpy.data.worlds.new("World_Dark")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.02, 0.02, 0.024, 1.0)
    bg.inputs["Strength"].default_value = float(LGT["world_strength"])


def render_view(name, cam, preview):
    out_dir = os.path.join(RENDER_DIR, "preview") if preview else RENDER_DIR
    os.makedirs(out_dir, exist_ok=True)
    scene.camera = cam
    if preview:
        scene.cycles.samples = int(RND["preview_samples"])
        scene.render.resolution_x = int(RND["preview_width"])
        scene.render.resolution_y = int(RND["preview_height"])
    else:
        scene.cycles.samples = int(RND["samples"])
        scene.render.resolution_x = int(RND["width"])
        scene.render.resolution_y = int(RND["height"])
    scene.render.filepath = os.path.join(out_dir, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", scene.render.filepath)


def bbox_world(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def qa_report():
    slab = bpy.data.objects.get("Platform_Slab")
    if slab is None:
        print("QA: platform slab missing")
        return
    bb = bbox_world(slab)
    length = bb[3] - bb[2]
    width = bb[1] - bb[0]
    arches = len(OPENINGS) * 2
    lamps = 0
    for ob in C_LIGHT.objects:
        if ob.name.startswith("Chandelier_") and ob.name.endswith("Part_0"):
            lamps += 1
    print("")
    print("==== DIMENSION CHECK ====")
    print("platform length      %8.2f m  (params %.2f)" % (length, LENGTH))
    if abs(length - LENGTH) < 0.01:
        print("  PASS")
    else:
        print("  FAIL")
    print("platform width       %8.2f m  (params %.2f)" % (width, PLATFORM_W))
    if abs(width - PLATFORM_W) < 0.01:
        print("  PASS")
    else:
        print("  FAIL")
    print("track spacing        %8.2f m" % (TRACK_C * 2.0))
    if abs(TRACK_C * 2.0 - TRACK_SPACING) < 0.01:
        print("  PASS")
    else:
        print("  FAIL")
    print("arch openings        %8d    (per side %d)" % (arches, len(OPENINGS)))
    if arches == BAYS * 2 and len(OPENINGS) == BAYS:
        print("  PASS")
    else:
        print("  FAIL")
    print("chandeliers          %8d    (params %d)" % (lamps, int(LMP["count"])))
    if lamps == int(LMP["count"]):
        print("  PASS")
    else:
        print("  FAIL")
    print("bay pitch            %8.3f m" % PITCH)
    print("central hall width   %8.2f m" % CH["width"])
    print("central vault crown  %8.2f m" % CROWN)
    print("side vault crown     %8.2f m" % SIDE_CROWN)
    print("platform strip width %8.2f m" % (PLAT_E - PYL_OUT))
    print("pylon thickness      %8.2f m" % PY["thickness"])
    print("piers per side       %8d" % len(pier_ranges()))
    print("floor medallions     %8d" % int(FL["medallion_count"]))
    print("objects              %8d" % len(bpy.data.objects))
    print("triangles            %8d" % sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"))
    print("=========================")


def remove_protos():
    for name in ("Sleeper_Proto",):
        ob = bpy.data.objects.get(name)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)
    for ob in list(bpy.data.objects):
        if ob.name.startswith("Chandelier_") and ob.name.endswith("_Proto"):
            bpy.data.objects.remove(ob, do_unlink=True)


def main():
    global M
    if "--notextures" not in sys.argv:
        generate_textures()
    M = make_materials()
    build_floor()
    build_vaults()
    build_side_walls()
    build_cornice()
    for sign in (-1, 1):
        build_pylon_wall(sign)
    for sign in (-1, 1):
        build_arches(sign)
    build_ribs()
    build_end_wall_mosaic()
    build_side_end_walls()
    build_track()
    build_stairs()
    build_chandeliers()
    build_lights()
    remove_protos()
    cams = build_cameras()
    setup_render()
    qa_report()
    scene.camera = cams["hall_axis"]
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "zhibek_station.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(EXPORT_DIR, "zhibek_station.glb"),
                              export_format="GLB", export_apply=True,
                              export_cameras=False, export_lights=False)
    preview = "--preview" in sys.argv
    if "--norender" in sys.argv:
        print("build only, rendering skipped")
        print("done")
        return
    render_list = [("01_hall_axis", cams["hall_axis"]), ("02_end_wall", cams["end_wall"]),
                   ("03_side_hall", cams["side_hall"]), ("04_stairs", cams["stairs"]),
                   ("05_overview", cams["overview"]), ("06_top_ortho", cams["top_ortho"])]
    selection = None
    for arg in sys.argv:
        if arg.startswith("--views="):
            selection = arg.split("=", 1)[1].split(",")
    if selection is not None:
        render_list = [item for item in render_list if item[0].split("_")[0] in selection]
    sun = None
    for name, cam in render_list:
        if name.startswith("06"):
            hidden = []
            for ob in bpy.data.objects:
                if ob.name.startswith("Vault_") or ob.name == "Stair_Vault":
                    ob.hide_render = True
                    hidden.append(ob)
            if sun is None:
                sun_data = bpy.data.lights.new("QA_Sun", "SUN")
                sun_data.energy = 2.5
                sun_data.angle = math.radians(8)
                sun = bpy.data.objects.new("QA_Sun", sun_data)
                sun.location = (0.0, 0.0, 40.0)
                C_LIGHT.objects.link(sun)
            render_view(name, cam, preview)
            for ob in hidden:
                ob.hide_render = False
        else:
            render_view(name, cam, preview)
    if sun is not None:
        bpy.data.objects.remove(sun, do_unlink=True)
    print("done")


if __name__ == "__main__":
    main()
