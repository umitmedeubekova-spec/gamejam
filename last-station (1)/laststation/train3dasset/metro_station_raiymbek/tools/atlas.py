#!/usr/bin/env python3
"""Hand-painted texture atlases for the Raiymbek Batyr station level.

Two atlases, generated without any image library beyond numpy + zlib:

  architecture_atlas.png   2048 x 2048   vault, ribs, walls, floor, end wall
  props_atlas.png          1024 x 1024   benches, bins, kiosk, lamps, ...

Each atlas has four companion maps that share the same layout:
  *_basecolor.png   sRGB albedo (architecture carries an alpha channel for the
                    soft floor-reflection decals)
  *_normal.png      OpenGL-style tangent normal map derived from a height field
  *_orm.png         glTF metallic-roughness: G = roughness, B = metallic
                    (R carries baked ambient occlusion)
  *_emissive.png    only the parts that actually glow are non-black

The palette is the one already used by the project's pixel-art metro pack, so
the 3D hall and the 2D assets stay in the same world.

Run:  python tools/atlas.py  (writes into ../textures)
"""

from __future__ import annotations

import os
import struct
import zlib

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEX = os.path.join(ROOT, "textures")

# ---------------------------------------------------------------------------
# palette (matches tools/make_metro_assets.py)
# ---------------------------------------------------------------------------
PAL = {
    "cream_hi": "#FFF7E6", "cream": "#F4E7CD", "cream_sh": "#DCCBA8",
    "sand_hi": "#EBD6AE", "sand": "#D7BC90", "sand_sh": "#B99E74",
    "trav": "#B1956D", "trav_sh": "#8F7351", "trav_cream": "#CDB58C",
    "trav_light": "#F2D8B0", "trav_light_cream": "#FFF0D8",
    "trav_honey": "#EDC98F", "trav_light_warm": "#F8E4C4",
    "trav_joint": "#C2A47C",
    "gold_hi": "#D6AC62", "gold": "#B78A46", "gold_sh": "#8E6931",
    "gold_dk": "#67481F",
    "grey_hi": "#DBDBD4", "grey": "#BFBFB7", "grey_sh": "#97978F",
    "grey_dk": "#6F6F68", "white": "#FAFAF4",
    "rose_hi": "#D5A090", "rose": "#BC8172", "rose_sh": "#966054",
    "marble_hi": "#8B5445", "marble": "#6A3A31", "marble_dk": "#47241E",
    "tactile": "#57574F", "pit": "#16151A",
    "blue_glow": "#A9E8FF", "blue": "#2E8FC4", "blue_dk": "#1B5C86",
    "red": "#C8463A", "leaf": "#5E7C46", "leaf_hi": "#8FA86B",
    "leaf_dk": "#3F5A33", "soil": "#4A392C",
    "steel": "#9A9C9E", "steel_dk": "#565B5F",
    "yellow": "#DBA81A",
}


def colour(name, mul=1.0):
    h = PAL[name]
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)],
                    np.float32) / 255.0 * mul


def mix(a, b, t):
    """Blend a and b; t may be a scalar or a per-pixel map."""
    t = np.asarray(t, np.float32)
    if t.ndim == 2 and (np.ndim(a) == 3 or np.ndim(b) == 3 or
                        (np.ndim(a) == 1 and a.shape[0] == 3)):
        t = t[..., None]
    return a * (1.0 - t) + b * t


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# tileable value noise / fbm
# ---------------------------------------------------------------------------
def vnoise(w, h, cells, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((cells, cells)).astype(np.float32)
    xs = (np.arange(w, dtype=np.float32) + 0.5) / w * cells
    ys = (np.arange(h, dtype=np.float32) + 0.5) / h * cells
    x0 = np.floor(xs).astype(int) % cells
    y0 = np.floor(ys).astype(int) % cells
    x1 = (x0 + 1) % cells
    y1 = (y0 + 1) % cells
    fx = xs - np.floor(xs)
    fy = ys - np.floor(ys)
    fx = fx * fx * (3.0 - 2.0 * fx)
    fy = fy * fy * (3.0 - 2.0 * fy)
    a = g[np.ix_(y0, x0)]
    b = g[np.ix_(y0, x1)]
    c = g[np.ix_(y1, x0)]
    d = g[np.ix_(y1, x1)]
    fy = fy[:, None]
    fx = fx[None, :]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fbm(w, h, seed, cells=4, octaves=4, gain=0.5, stretch=1.0):
    out = np.zeros((h, w), np.float32)
    amp = 1.0
    norm = 0.0
    for i in range(octaves):
        c = max(2, int(cells * (2 ** i)))
        n = vnoise(max(8, int(w * 1)), h, c, seed + i * 31)
        if stretch != 1.0:
            # anisotropic noise: squash one axis
            sw = max(8, int(w * stretch))
            n = vnoise(sw, h, c, seed + i * 31)
            n = np.array([np.interp(np.linspace(0, sw - 1, w),
                                    np.arange(sw), row) for row in n])
        out += n * amp
        norm += amp
        amp *= gain
    return out / norm


def blur(a, passes=2):
    for _ in range(passes):
        a = (a * 2.0
             + np.roll(a, 1, axis=0) + np.roll(a, -1, axis=0)
             + np.roll(a, 1, axis=1) + np.roll(a, -1, axis=1)) / 6.0
    return a


def grid(w, h):
    x = (np.arange(w, dtype=np.float32) + 0.5) / w
    y = (np.arange(h, dtype=np.float32) + 0.5) / h
    return np.meshgrid(x, y)


def stamp(mask, cx, cy, r, value=1.0, wrap=True):
    h, w = mask.shape
    for ox in ((0.0, -w, w) if wrap else (0.0,)):
        for oy in ((0.0, -h, h) if wrap else (0.0,)):
            X = cx + ox
            Y = cy + oy
            x0 = max(0, int(np.floor(X - r)) - 1)
            x1 = min(w, int(np.ceil(X + r)) + 2)
            y0 = max(0, int(np.floor(Y - r)) - 1)
            y1 = min(h, int(np.ceil(Y + r)) + 2)
            if x1 <= x0 or y1 <= y0:
                continue
            yy, xx = np.mgrid[y0:y1, x0:x1]
            d = np.sqrt((xx + 0.5 - X) ** 2 + (yy + 0.5 - Y) ** 2)
            v = value * np.clip(r - d + 0.7, 0.0, 1.0)
            sub = mask[y0:y1, x0:x1]
            np.maximum(sub, v, out=sub)


def stroke(mask, pts, radius, value=1.0):
    for (x, y) in pts:
        stamp(mask, x, y, radius, value)


def polyline(points, samples=8):
    out = []
    for i in range(len(points) - 1):
        x0, y0 = points[i]
        x1, y1 = points[i + 1]
        for k in range(samples):
            t = k / samples
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
    out.append(points[-1])
    return out


def spiral(cx, cy, turns=2.2, r0=2.0, r1=42.0, samples=260, flip=1):
    pts = []
    for i in range(samples):
        t = i / (samples - 1) * turns * 2.0 * np.pi
        r = r0 + (r1 - r0) * (i / (samples - 1))
        pts.append((cx + flip * r * np.cos(t), cy + r * np.sin(t)))
    return pts


def bevel(rgb, height, strength=1.0, light=(-0.55, -0.83)):
    gy, gx = np.gradient(height)
    shade = gx * light[0] + gy * light[1]
    shade = np.clip(shade * 6.0, -1.0, 1.0)
    return rgb * (1.0 + strength * shade)[..., None]


# ---------------------------------------------------------------------------
# surface painters -- each returns a dict of maps at the given resolution
# ---------------------------------------------------------------------------
def blank(w, h, base, rough=0.85, metal=0.0):
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = base
    return {
        "rgb": rgb,
        "height": np.zeros((h, w), np.float32),
        "rough": np.full((h, w), rough, np.float32),
        "metal": np.full((h, w), metal, np.float32),
        "ao": np.ones((h, w), np.float32),
        "emit": np.zeros((h, w, 3), np.float32),
        "alpha": np.ones((h, w), np.float32),
    }


def stone(w, h, base, seed, mottle=0.10, rough=0.86, cells=5, pores=0.0,
          pores_dark=None):
    a = blank(w, h, base, rough)
    n = fbm(w, h, seed, cells=cells, octaves=4)
    a["rgb"] = a["rgb"] * (0.88 + 0.24 * n)[..., None]
    warm = fbm(w, h, seed + 7, cells=2, octaves=3)
    a["rgb"] = a["rgb"] * (1.0 + 0.05 * (warm - 0.5))[..., None]
    a["height"] = a["height"] + n * 0.25
    a["rough"] = np.clip(a["rough"] + (n - 0.5) * 0.08, 0.0, 1.0)
    if pores > 0:
        rng = np.random.default_rng(seed + 99)
        m = np.zeros((h, w), np.float32)
        for _ in range(int(pores * w * h / 4000.0)):
            stamp(m, rng.uniform(0, w), rng.uniform(0, h),
                  rng.uniform(0.6, 2.4) * max(1.0, w / 512.0), 1.0)
        a["height"] -= m * 0.22
        a["ao"] -= m * 0.25
        a["rough"] = np.clip(a["rough"] + m * 0.1, 0, 1)
        if pores_dark is not None:
            a["rgb"] = mix(a["rgb"], pores_dark, m * 0.35)
    return a


def paint_vault(w, h):
    a = stone(w, h, colour("cream"), 11, mottle=0.07, rough=0.9, cells=3)
    x, y = grid(w, h)
    # soft light from the crown, gently darker towards the springing
    light = 0.94 + 0.12 * np.sin(np.pi * x) ** 1.6
    a["rgb"] *= light[..., None]
    # slow painterly clouds
    n = fbm(w, h, 12, cells=2, octaves=3)
    a["rgb"] = a["rgb"] * (0.97 + 0.07 * n)[..., None]
    # two shallow construction joints running the length of the barrel
    for jx in (0.25, 0.75):
        d = np.abs(x - jx)
        groove = smoothstep(0.010, 0.002, d)
        hi = smoothstep(0.014, 0.008, np.abs(d - 0.007))
        a["rgb"] = mix(a["rgb"], colour("cream_sh"), groove * 0.35)
        a["rgb"] = mix(a["rgb"], colour("cream_hi"), hi * 0.5)
        a["height"] -= groove * 0.55
        a["height"] += hi * 0.18
    # subtle lime-wash brush strokes along the hall
    strokes = 0.5 + 0.5 * np.sin(y * 900.0 + n * 8.0) * (0.4 + 0.6 * x)
    a["rgb"] *= (0.985 + 0.03 * strokes)[..., None]
    # soft spill from the three long light coffers (baked into the ceiling)
    for su, sw in ((0.327, 0.085), (0.5, 0.12), (0.673, 0.085)):
        d = np.abs(x - su)
        glow = smoothstep(sw, 0.0, d)
        a["rgb"] = mix(a["rgb"], colour("cream_hi"), glow * 0.22)
        a["emit"] = a.get("emit", 0)
        a["emit"] = a["emit"] + (glow[..., None] *
                                 np.array([0.05, 0.048, 0.042], np.float32))
    a["rough"] = np.clip(a["rough"] + (n - 0.5) * 0.05, 0, 1)
    return a


def paint_rib(w, h):
    a = stone(w, h, colour("sand"), 21, mottle=0.13, rough=0.82, cells=4,
              pores=0.6)
    x, y = grid(w, h)
    # chiselled tooling marks
    tool = 0.5 + 0.5 * np.sin(y * 260.0 + vnoise(w, h, 24, 22) * 12.0)
    a["rgb"] *= (0.96 + 0.06 * tool[..., None])
    a["height"] += (tool - 0.5) * 0.05

    # carved border straps
    for ex in (0.055, 0.945):
        d = np.abs(x - ex)
        a["height"] -= smoothstep(0.016, 0.006, d) * 0.7
        a["rgb"] = mix(a["rgb"], colour("sand_sh"), smoothstep(0.020, 0.004, d) * 0.5)
        a["rgb"] = mix(a["rgb"], colour("sand_hi"),
                       smoothstep(0.030, 0.018, np.abs(d - 0.018)) * 0.6)

    # braided Kazakh band: two cords interlacing up the rib, carved in relief
    freq = 3.0
    amp = 0.042 * w
    radius = 0.017 * w

    def strand_mask(strand, r):
        m = np.zeros((h, w), np.float32)
        for i in range(1500):
            t = i / 1499.0
            ph = t * freq * 2.0 * np.pi + (0.0 if strand == 0 else np.pi)
            u = t * 2.0 * freq
            k = int(round(u))
            under = (k % 2) == (1 - strand)
            if under and abs(u - k) < 0.055:
                continue
            stamp(m, 0.5 * w + amp * np.sin(ph), t * h, r)
        return m

    edge = np.maximum(strand_mask(0, radius + 3.2),
                      strand_mask(1, radius + 3.2))
    cord = np.maximum(strand_mask(0, radius), strand_mask(1, radius))
    shine = np.maximum(strand_mask(0, radius * 0.32),
                       strand_mask(1, radius * 0.32))
    shine = np.roll(np.roll(shine, -1, axis=0), -2, axis=1)
    groove = np.clip(edge - cord, 0.0, 1.0)
    a["rgb"] = mix(a["rgb"], colour("gold_dk"), groove * 0.85)
    a["height"] -= groove * 0.5
    a["rgb"] = mix(a["rgb"], colour("gold_sh"), cord * 0.95)
    a["rgb"] = mix(a["rgb"], colour("gold"), cord * 0.7)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), shine * 0.55)
    a["height"] += cord * 1.1
    a["rough"] = mix(a["rough"], np.full_like(a["rough"], 0.52),
                     smoothstep(0.1, 0.5, cord))

    # ram-horn (koshkar muiz) motifs flanking the braid
    horns = np.zeros((h, w), np.float32)
    horn_edge = np.zeros((h, w), np.float32)
    for cx in (0.175 * w, 0.825 * w):
        for cy in (0.26 * h, 0.74 * h):
            pts = spiral(cx, cy, 2.45, 2.0, 0.060 * w, 340)
            stroke(horn_edge, pts, 0.0105 * w)
            stroke(horns, pts, 0.0058 * w)
    a["rgb"] = mix(a["rgb"], colour("gold_dk"),
                   np.clip(horn_edge - horns, 0, 1) * 0.9)
    a["height"] -= np.clip(horn_edge - horns, 0, 1) * 0.35
    a["rgb"] = mix(a["rgb"], colour("gold"), horns * 0.95)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), blur(horns, 1) * 0.45)
    a["height"] += horns * 1.0
    a["rough"] = mix(a["rough"], np.full_like(a["rough"], 0.55),
                     smoothstep(0.05, 0.3, horns))

    # little cast diamonds in the leftover panels
    studs = np.zeros((h, w), np.float32)
    for u in (0.14, 0.86):
        for t in (0.14, 0.36, 0.5, 0.64, 0.86):
            cx, cy = u * w, t * h
            stroke(studs, polyline([(cx, cy - 8), (cx + 8, cy),
                                    (cx, cy + 8), (cx - 8, cy),
                                    (cx, cy - 8)]), 3.0)
    a["rgb"] = mix(a["rgb"], colour("gold"), studs * 0.8)
    a["height"] += studs * 0.5

    a["rgb"] = bevel(a["rgb"], a["height"], strength=0.5)
    a["ao"] = np.clip(a["ao"] - (1.0 - cord) * 0.02, 0, 1)
    return a


def paint_ribstone(w, h):
    a = stone(w, h, colour("sand"), 31, mottle=0.12, rough=0.86, cells=5,
              pores=0.7)
    x, y = grid(w, h)
    vein = 0.5 + 0.5 * np.sin((y * 3.0 + fbm(w, h, 32, 4, 3) * 6.0) * np.pi)
    a["rgb"] *= (0.97 + 0.05 * vein)[..., None]
    a["height"] += vein * 0.08
    for gy in (0.0, 0.25, 0.5, 0.75):
        d = np.minimum(np.abs(y - gy), np.abs(y - gy - 1.0))
        d = np.minimum(d, np.abs(y - gy + 1.0))
        a["height"] -= smoothstep(0.005, 0.0015, d) * 0.35
        a["rgb"] = mix(a["rgb"], colour("sand_sh"),
                       smoothstep(0.007, 0.001, d) * 0.30)
    return a


def paint_wall(w, h):
    a = stone(w, h, colour("sand"), 41, mottle=0.11, rough=0.84, cells=4,
              pores=0.4)
    x, y = grid(w, h)
    # diamond lattice (rotated squares), tileable
    u = x + y * 0.62
    v = x - y * 0.62
    fu = np.abs(((u * 3.0) % 1.0) - 0.5)
    fv = np.abs(((v * 3.0) % 1.0) - 0.5)
    lat = smoothstep(0.5, 0.44, np.maximum(fu, fv))
    a["height"] += lat * 0.16
    edge = smoothstep(0.5, 0.455, np.maximum(fu, fv)) - smoothstep(0.455, 0.40, np.maximum(fu, fv))
    a["rgb"] = mix(a["rgb"], colour("sand_hi"), lat * 0.22)
    a["rgb"] = mix(a["rgb"], colour("sand_sh"), edge * 0.30)
    # inner diamond: raised plate with a shadowed outline
    inner = smoothstep(0.32, 0.24, np.maximum(fu, fv)) - smoothstep(0.24, 0.15, np.maximum(fu, fv))
    a["height"] += smoothstep(0.32, 0.24, np.maximum(fu, fv)) * 0.10
    a["rgb"] = mix(a["rgb"], colour("sand_sh"), inner * 0.35)
    a["rgb"] = mix(a["rgb"], colour("trav_cream"),
                   smoothstep(0.23, 0.10, np.maximum(fu, fv)) * 0.18)
    # small gold studs at the lattice crossings
    studs = np.zeros((h, w), np.float32)
    for iu in range(-1, 5):
        for iv in range(-1, 5):
            cx = (iu + 0.5 * 0) * w / 3.0
            # solve rotated lattice: u=k/3, v=m/3 -> x=(u+v)/2, y=(u-v)/(2*.62)
            for ku in (0, 1, 2, 3, 4):
                for kv in (0, 1, 2, 3, 4):
                    uu = ku / 3.0
                    vv = kv / 3.0
                    px = (uu + vv) * 0.5 * w
                    py = (uu - vv) * 0.5 * h / 0.62
                    stamp(studs, px, py, 3.0)
    a["rgb"] = mix(a["rgb"], colour("gold"), studs * 0.75)
    a["height"] += studs * 0.4
    # panel border: a recessed frame around the tile
    for ex in (0.006, 0.994):
        d = np.abs(x - ex)
        a["height"] -= smoothstep(0.010, 0.003, d) * 0.5
        a["rgb"] = mix(a["rgb"], colour("sand_sh"), smoothstep(0.012, 0.002, d) * 0.4)
    a["rgb"] = bevel(a["rgb"], a["height"], strength=0.55)
    a["rough"] = np.clip(a["rough"] - 0.03, 0, 1)
    return a


def paint_travertine(w, h):
    # Light Raiymbek Batyr travertine: tan, cream and honey-gold blocks with
    # quiet joints.  The atlas region is 2 m square, so one block is 0.5 m and
    # a 0.012-course joint is about 1.5 px at 512 px resolution.
    a = blank(w, h, colour("trav_light"), rough=0.55)
    x, y = grid(w, h)
    cols = 4
    rows = 4
    cx = x * cols
    cy = y * rows
    ix = np.floor(cx).astype(int)
    iy = np.floor(cy).astype(int)
    fx = cx - ix
    fy = cy - iy
    # running bond: every other course shifts by half a block
    shift = (iy % 2) * 0.5
    fx = (fx + shift) % 1.0
    block = (ix * 7 + iy * 13) % 4
    tints = [colour("trav_light"), colour("trav_light_cream"),
             colour("trav_honey"), colour("trav_light_warm")]
    base = np.zeros((h, w, 3), np.float32)
    for k, t in enumerate(tints):
        m = (block == k)
        base[m] = t
    a["rgb"] = base
    n = fbm(w, h, 51, cells=8, octaves=4)
    a["rgb"] *= (0.95 + 0.10 * n)[..., None]
    # fine travertine pores and soft horizontal bedding streaks
    streak = vnoise(w, h, 64, 52)
    streak = np.array([np.convolve(row, np.ones(9) / 9.0, mode="same")
                       for row in streak])
    a["rgb"] *= (0.99 + 0.04 * streak)[..., None]
    rng = np.random.default_rng(53)
    pores = np.zeros((h, w), np.float32)
    for _ in range(120):
        stamp(pores, rng.uniform(0, w), rng.uniform(0, h),
              rng.uniform(0.6, 2.2), 1.0)
    a["rgb"] = mix(a["rgb"], colour("trav_joint"), pores * 0.16)
    a["height"] += streak * 0.07 - pores * 0.08
    # 1.5 px joints: low-contrast warm shadow, no bright lip, tiny normal step
    seam = np.clip(
        smoothstep(0.012, 0.002, np.minimum(fx, 1.0 - fx)) +
        smoothstep(0.012, 0.002, np.minimum(fy, 1.0 - fy)), 0, 1)
    a["rgb"] = mix(a["rgb"], colour("trav_joint"), seam * 0.40)
    a["height"] -= seam * 0.10
    a["rough"] = np.clip(0.55 + (n - 0.5) * 0.04, 0.52, 0.58)
    return a


def paint_cornice(w, h):
    a = stone(w, h, colour("sand"), 61, mottle=0.08, rough=0.7, cells=4)
    x, y = grid(w, h)
    # dentils along the bottom
    dent = smoothstep(0.35, 0.28, np.abs(((x * 16.0) % 1.0) - 0.5))
    dent *= smoothstep(0.55, 0.75, y) * smoothstep(0.97, 0.90, y)
    a["height"] += dent * 0.5
    a["rgb"] = mix(a["rgb"], colour("sand_hi"), dent * 0.25)
    # carved wave band in the middle
    band = np.zeros((h, w), np.float32)
    for i in range(520):
        u = i / 519.0
        yy = h * (0.38 + 0.10 * np.sin(u * 8.0 * 2.0 * np.pi))
        stamp(band, u * w, yy, 0.022 * w, 1.0)
    band = blur(band, 2)
    a["rgb"] = mix(a["rgb"], colour("gold"), smoothstep(0.15, 0.5, band) * 0.95)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), smoothstep(0.55, 0.9, band) * 0.6)
    a["height"] += band * 0.8
    # thin gold rules above and below
    for gy in (0.14, 0.86):
        d = np.abs(y - gy)
        a["height"] += smoothstep(0.015, 0.006, d) * 0.25
        a["rgb"] = mix(a["rgb"], colour("gold"), smoothstep(0.018, 0.008, d) * 0.8)
    # small ram-horn volutes at the repeat
    hb = np.zeros((h, w), np.float32)
    for cx in (0.0, 0.5, 1.0):
        stroke(hb, spiral(cx * w, 0.50 * h, 1.6, 2.0, 0.10 * w, 200), 0.012 * w)
    a["rgb"] = mix(a["rgb"], colour("gold"), hb * 0.65)
    a["height"] += hb * 0.5
    a["rgb"] = bevel(a["rgb"], a["height"], strength=0.7)
    a["rough"] = mix(a["rough"], np.full_like(a["rough"], 0.52),
                     smoothstep(0.1, 0.45, band))
    return a


def paint_wallbase(w, h):
    a = stone(w, h, colour("trav"), 71, mottle=0.10, rough=0.78, cells=4,
              pores=0.5)
    x, y = grid(w, h)
    n = vnoise(w, h, 8, 72)
    a["rgb"] *= (0.94 + 0.12 * n)[..., None]
    seam = smoothstep(0.008, 0.002, np.abs(((x * 4.0) % 1.0) - 0.5))
    a["height"] -= seam * 0.4
    a["rgb"] = mix(a["rgb"], colour("trav_sh"), seam * 0.4)
    # brass nosing at the top of the plinth
    top = smoothstep(0.08, 0.0, y)
    a["rgb"] = mix(a["rgb"], colour("gold"), top * 0.8)
    a["height"] += top * 0.35
    a["rough"] = mix(a["rough"], np.full_like(a["rough"], 0.42), top)
    a["metal"] = mix(a["metal"], np.ones_like(a["metal"]), top * 0.8)
    return a


def paint_floor(w, h):
    a = blank(w, h, colour("grey"), rough=0.30)
    x, y = grid(w, h)
    # rotate 45 degrees, one metre cells -> 1.4 m diamonds
    u = (x + y) * 8.0
    v = (x - y) * 8.0
    iu = np.floor(u).astype(int)
    iv = np.floor(v).astype(int)
    fu = u - iu
    fv = v - iv
    checker = (iu + iv) % 2
    rose = ((iu + 2 * iv) % 7) == 0
    base = np.zeros((h, w, 3), np.float32)
    base[checker == 0] = colour("white")
    base[checker == 1] = colour("grey_hi")
    base[rose] = colour("rose")
    a["rgb"] = base
    # granite speckle
    n = fbm(w, h, 81, cells=10, octaves=4)
    a["rgb"] *= (0.93 + 0.13 * n)[..., None]
    fine = vnoise(w, h, 512, 82)
    a["rgb"] *= (0.96 + 0.08 * fine)[..., None]
    # diamond joints: every cell edge, plus a pale inlay line every 4 cells
    joint = smoothstep(0.020, 0.004, np.minimum(fu, 1.0 - fu)) + \
        smoothstep(0.020, 0.004, np.minimum(fv, 1.0 - fv))
    joint = np.clip(joint, 0, 1)
    inlay = smoothstep(0.034, 0.022, np.minimum(fu, 1.0 - fu)) * \
        (1.0 - smoothstep(0.020, 0.004, np.minimum(fu, 1.0 - fu)))
    a["rgb"] = mix(a["rgb"], colour("grey_sh"), joint * 0.55)
    a["rgb"] = mix(a["rgb"], colour("white"), inlay * 0.25)
    # reddish inlay cross-bands make the checker read from a distance
    cross = (smoothstep(0.012, 0.004, np.minimum(fu, 1.0 - fu)) *
             ((iu % 4 == 0).astype(np.float32)))
    a["rgb"] = mix(a["rgb"], colour("rose_hi"), cross * 0.55)
    a["height"] -= joint * 0.05
    # Satin granite: no baked white reflection streaks, and a flat roughness
    # in the same 0.5-0.6 band the runtime override uses.
    a["rough"] = np.clip(0.55 + (n - 0.5) * 0.04 + joint * 0.03, 0.52, 0.60)
    a["metal"] = np.zeros((h, w), np.float32)
    a["ao"] = np.clip(1.0 - joint * 0.10, 0, 1)
    return a


def paint_border(w, h):
    a = blank(w, h, colour("grey_hi"), rough=0.34)
    x, y = grid(w, h)
    # stripes run along the hall (vertical texture axis)
    a["rgb"][:] = colour("white")
    a["rgb"][(x > 0.14) & (x < 0.22)] = colour("rose")
    a["rgb"][(x > 0.22) & (x < 0.30)] = colour("grey_sh")
    a["rgb"][(x > 0.70) & (x < 0.78)] = colour("rose")
    a["rgb"][(x > 0.78) & (x < 0.86)] = colour("grey_sh")
    n = fbm(w, h, 91, cells=8, octaves=4)
    a["rgb"] *= (0.95 + 0.09 * n)[..., None]
    joint = smoothstep(0.012, 0.002, np.abs(((y * 3.0) % 1.0) - 0.5))
    a["rgb"] = mix(a["rgb"], colour("grey_sh"), joint * 0.35)
    a["height"] = -joint * 0.05
    a["rough"] = np.clip(0.26 + (n - 0.5) * 0.12, 0.12, 0.5)
    return a


def paint_mural(w, h):
    a = blank(w, h, colour("sand"), rough=0.8)
    x, y = grid(w, h)
    n = fbm(w, h, 101, cells=3, octaves=5)
    # warm lime-washed ground, deeper at the base
    top = mix(colour("gold_sh"), colour("sand_hi"), 0.25 + 0.20 * n)
    a["rgb"] = top * (0.82 + 0.16 * n)[..., None]
    a["rgb"] = mix(a["rgb"], colour("gold_sh"), smoothstep(0.35, 1.0, y) * 0.35)
    streak = 0.5 + 0.5 * np.sin(y * 520.0 + n * 9.0)
    a["rgb"] *= (0.98 + 0.035 * streak)[..., None]

    # low sun with concentric rings and short rays
    cx, cy = 0.5, 0.30
    r = np.sqrt((x - cx) ** 2 + ((y - cy) * 1.1) ** 2)
    disc = smoothstep(0.150, 0.142, r)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), disc * 0.95)
    a["rgb"] = mix(a["rgb"], colour("sand_hi"), smoothstep(0.142, 0.125, r) * 0.45)
    for rr in (0.165, 0.181, 0.199):
        ring = smoothstep(0.0045, 0.0015, np.abs(r - rr))
        a["rgb"] = mix(a["rgb"], colour("gold"), ring * 0.85)
    rays = np.zeros((h, w), np.float32)
    for i in range(24):
        ang = i / 24.0 * 2.0 * np.pi
        for t in np.linspace(0.205, 0.255, 10):
            stamp(rays, (cx + np.cos(ang) * t) * w,
                  (cy + np.sin(ang) * t) * h, 1.3)
    a["rgb"] = mix(a["rgb"], colour("gold"), rays * 0.5)

    # soft rolling steppe ridges, two layers
    h1 = 0.615 + 0.030 * np.sin(x * 5.2 + 0.9) + 0.018 * np.sin(x * 11.0 + 2.0)
    h2 = 0.705 + 0.035 * np.sin(x * 3.4 + 2.4) + 0.015 * np.sin(x * 8.0 + 0.4)
    m1 = smoothstep(h1, h1 + 0.010, y)
    m2 = smoothstep(h2, h2 + 0.008, y)
    a["rgb"] = mix(a["rgb"], colour("gold_sh"), m1 * 0.95)
    a["rgb"] = mix(a["rgb"], colour("gold_dk"), m2 * 0.88)
    ridge = np.clip(smoothstep(0.006, 0.0015, np.abs(y - h1)) +
                    smoothstep(0.005, 0.0015, np.abs(y - h2)), 0, 1)
    a["rgb"] = mix(a["rgb"], colour("gold"), ridge * 0.5)

    # three stylised metro arches in the foreground
    for ax in (0.27, 0.5, 0.73):
        aw = 0.068
        spring = 0.60
        base = 0.83
        dx = np.abs(x - ax)
        cap = np.sqrt(np.clip(aw * aw - dx * dx, 0, aw * aw))
        inside = ((dx < aw) & (y > spring) & (y < base)) | \
                 ((dx < aw) & (y <= spring) & (y > spring - cap))
        rim = ((dx < aw + 0.012) & (y > spring - cap - 0.012) &
               (y < base + 0.012)) & ~inside
        a["rgb"] = mix(a["rgb"], colour("gold_dk"), inside * 0.92)
        a["rgb"] = mix(a["rgb"], colour("gold"), rim * 0.6)
        glow = inside * smoothstep(0.80, 0.62, y) * 0.20
        a["rgb"] = np.clip(a["rgb"] + glow[..., None] * colour("gold_hi"), 0, 1)

    # ram-horn motifs flanking the sun
    horns = np.zeros((h, w), np.float32)
    for hx, flip in ((0.205, 1), (0.795, -1)):
        stroke(horns, spiral(hx * w, 0.315 * h, 2.5, 0.012 * w, 0.085 * w,
                             340, flip), 0.007 * w)
    a["rgb"] = mix(a["rgb"], colour("gold"), horns * 0.95)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), blur(horns, 1) * 0.4)

    # a few flying birds
    birds = np.zeros((h, w), np.float32)
    for bx, by, s in ((0.33, 0.15, 0.020), (0.39, 0.11, 0.015),
                      (0.62, 0.15, 0.018), (0.68, 0.12, 0.013)):
        stroke(birds, polyline([((bx - s) * w, (by - s * 0.3) * h),
                                (bx * w, (by + s * 0.2) * h),
                                ((bx + s) * w, (by - s * 0.3) * h)]), 2.0)
    a["rgb"] = mix(a["rgb"], colour("gold_dk"), birds * 0.7)

    # double gold border with a small braided line
    b = 0.030
    border = np.clip(
        smoothstep(b, b - 0.006, x) + smoothstep(1 - b, 1 - b + 0.006, x) +
        smoothstep(b, b - 0.006, y) + smoothstep(1 - b, 1 - b + 0.006, y),
        0, 1)
    a["rgb"] = mix(a["rgb"], colour("gold"), border * 0.82)
    braid = np.zeros((h, w), np.float32)
    for i in range(520):
        t = i / 519.0
        yy = 0.017 + 0.010 * np.sin(t * 60.0)
        stamp(braid, t * w, yy * h, 3.0)
        stamp(braid, t * w, (1 - yy) * h, 3.0)
        stamp(braid, yy * w, t * h, 3.0)
        stamp(braid, (1 - yy) * w, t * h, 3.0)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), braid * 0.5)
    inner = np.clip(
        smoothstep(0.045, 0.039, x) + smoothstep(0.955, 0.961, x) +
        smoothstep(0.045, 0.039, y) + smoothstep(0.955, 0.961, y), 0, 1)
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), inner * 0.35)

    a["rgb"] *= (0.94 + 0.10 * fbm(w, h, 104, 4, 4))[..., None]
    a["rgb"] = mix(a["rgb"], colour("gold_hi"), smoothstep(0.88, 1.0, y) * 0.12)
    a["height"] += (border + braid + horns + rays) * 0.08
    a["rgb"] = bevel(a["rgb"], a["height"], strength=0.22)
    a["emit"] = a["rgb"] * 0.24
    a["rough"] = np.full((h, w), 0.76, np.float32)
    return a


def paint_mural_wide(w, h):
    """Wide tile mosaic for the exit arch: pale turquoise ground, a gold
    warrior on a white horse, snowy mountains and a blue-green steppe."""
    n = fbm(w, h, 131, cells=4, octaves=4)
    x, y = grid(w, h)
    sky = np.array([0.62, 0.83, 0.78], np.float32)
    sky_hi = np.array([0.79, 0.91, 0.83], np.float32)
    teal = np.array([0.20, 0.46, 0.43], np.float32)
    teal_hi = np.array([0.34, 0.62, 0.56], np.float32)
    snow = np.array([0.93, 0.95, 0.90], np.float32)
    rock = np.array([0.42, 0.55, 0.55], np.float32)
    gold = np.array([0.82, 0.62, 0.22], np.float32)
    gold_hi = np.array([0.98, 0.84, 0.46], np.float32)
    white = np.array([0.95, 0.95, 0.90], np.float32)
    shade = np.array([0.36, 0.47, 0.45], np.float32)

    def ell(cx, cy, rx, ry, soft=0.006):
        d = np.sqrt(((x - cx) / max(rx, 1e-4)) ** 2 +
                    ((y - cy) / max(ry, 1e-4)) ** 2)
        return smoothstep(1.0 + soft, 1.0 - soft, d)

    a = blank(w, h, sky, rough=0.72)
    a["rgb"] = sky * (0.92 + 0.10 * n)[..., None]
    # pale cream upper sky behind the mountains
    a["rgb"] = mix(a["rgb"], sky_hi, smoothstep(0.30, 0.02, y) * 0.55)

    # snow-capped ridges, two ranges
    r1 = 0.46 + 0.045 * np.sin(x * 9.2 + 0.6) + 0.020 * np.sin(x * 21.0)
    r2 = 0.53 + 0.030 * np.sin(x * 6.0 + 2.0) + 0.014 * np.sin(x * 17.0 + 1.0)
    a["rgb"] = mix(a["rgb"], rock * 1.15,
                   smoothstep(r1 - 0.010, r1 + 0.014, y))
    cap1 = (y > r1 - 0.004) & (y < r1 + 0.030)
    a["rgb"] = mix(a["rgb"], snow, cap1.astype(np.float32) * 0.95)
    a["rgb"] = mix(a["rgb"], teal, smoothstep(r2 - 0.010, r2 + 0.014, y))
    cap2 = (y > r2 - 0.004) & (y < r2 + 0.020)
    a["rgb"] = mix(a["rgb"], snow, cap2.astype(np.float32) * 0.8)

    # blue-green steppe below the horizon
    steppe = smoothstep(r2 - 0.02, r2 + 0.10, y)
    a["rgb"] = mix(a["rgb"], teal, steppe * 0.55)
    a["rgb"] = mix(a["rgb"], teal_hi,
                   smoothstep(0.90, 0.62, y) * steppe * 0.22)
    grass = np.zeros((h, w), np.float32)
    for i in range(46):
        gx = (i * 0.0231 + 0.04) % 1.0
        gy = 0.66 + 0.28 * ((i * 0.137) % 1.0)
        stroke(grass, polyline((((gx - 0.010) * w, gy * h),
                                ((gx + 0.008) * w, (gy - 0.035) * h))),
               0.002 * w)
    a["rgb"] = mix(a["rgb"], gold, grass * 0.4)

    # white horse in the centre, facing right, with a dark mosaic outline
    body = ell(0.49, 0.605, 0.155, 0.072)
    neck = ell(0.585, 0.525, 0.050, 0.100)
    head = ell(0.640, 0.465, 0.055, 0.034)
    haunch = ell(0.370, 0.600, 0.058, 0.066)
    legs = np.zeros((h, w), np.float32)
    for lx in (0.405, 0.450, 0.535, 0.580):
        stroke(legs, polyline(((lx * w, 0.62 * h), (lx * w, 0.745 * h))),
               0.0065 * w)
    stroke(legs, polyline(((0.345 * w, 0.60 * h), (0.292 * w, 0.680 * h))),
           0.007 * w)
    horse = np.clip(body + neck + head + haunch + legs, 0, 1)
    halo = np.clip(ell(0.49, 0.605, 0.175, 0.086) +
                   ell(0.585, 0.525, 0.066, 0.116) +
                   ell(0.640, 0.465, 0.070, 0.048) +
                   ell(0.370, 0.600, 0.074, 0.080), 0, 1)
    a["rgb"] = mix(a["rgb"], shade * 0.55, halo * 0.85)
    a["rgb"] = mix(a["rgb"], white, horse)
    a["rgb"] = mix(a["rgb"], gold_hi, ell(0.655, 0.452, 0.024, 0.018) * 0.8)
    # gold saddle and bridle
    a["rgb"] = mix(a["rgb"], gold, ell(0.490, 0.585, 0.060, 0.024) * 0.9)
    a["rgb"] = mix(a["rgb"], gold_hi, ell(0.638, 0.475, 0.028, 0.010) * 0.9)

    # warrior: cloak, torso, head, raised spear
    cloak = ell(0.505, 0.500, 0.060, 0.082)
    torso = ell(0.505, 0.468, 0.034, 0.052)
    head = ell(0.505, 0.405, 0.027, 0.030)
    a["rgb"] = mix(a["rgb"], gold * 0.55,
                   np.clip(ell(0.505, 0.470, 0.075, 0.095) +
                           ell(0.505, 0.405, 0.036, 0.040), 0, 1) * 0.85)
    a["rgb"] = mix(a["rgb"], gold, (cloak + torso) * 0.95)
    a["rgb"] = mix(a["rgb"], gold_hi, torso * 0.55)
    a["rgb"] = mix(a["rgb"], np.array([0.86, 0.72, 0.52], np.float32), head)
    a["rgb"] = mix(a["rgb"], gold, ell(0.505, 0.378, 0.034, 0.015) * 0.95)
    spear = np.zeros((h, w), np.float32)
    stroke(spear, polyline(((0.545 * w, 0.48 * h), (0.430 * w, 0.205 * h))),
           0.005 * w)
    a["rgb"] = mix(a["rgb"], gold_hi, spear)
    a["rgb"] = mix(a["rgb"], gold_hi, ell(0.427, 0.192, 0.014, 0.026) * 0.95)
    arm = np.zeros((h, w), np.float32)
    stroke(arm, polyline(((0.450 * w, 0.50 * h), (0.555 * w, 0.440 * h))),
           0.006 * w)
    a["rgb"] = mix(a["rgb"], gold_hi, arm)

    # tile mosaic joints: 64 columns, 32 rows, slight per-tile tint
    cols, rows = 74, 36
    tx = np.floor(x * cols)
    ty = np.floor(y * rows)
    fx = x * cols - tx
    fy = y * rows - ty
    rng = np.random.default_rng(131)
    tile = rng.uniform(-0.045, 0.045, (rows, cols)).astype(np.float32)
    a["rgb"] *= (1.0 + tile[ty.astype(int) % rows, tx.astype(int) % cols])[..., None]
    joint = (smoothstep(0.055, 0.0, np.minimum(fx, 1 - fx)) +
             smoothstep(0.075, 0.0, np.minimum(fy, 1 - fy)))
    a["rgb"] = mix(a["rgb"], np.array([0.20, 0.31, 0.30], np.float32),
                   np.clip(joint, 0, 1) * 0.28)

    # stone-gold frame
    b = 0.018
    border = np.clip(smoothstep(b, b - 0.004, x) +
                     smoothstep(1 - b, 1 - b + 0.004, x) +
                     smoothstep(b, b - 0.004, y) +
                     smoothstep(1 - b, 1 - b + 0.004, y), 0, 1)
    a["rgb"] = mix(a["rgb"], gold, border * 0.9)
    a["height"] += border * 0.08 - joint * 0.02
    a["rgb"] = bevel(a["rgb"], a["height"], strength=0.18)
    a["rough"] = np.full((h, w), 0.66, np.float32)
    a["emit"] = a["rgb"] * 0.03
    return a


def paint_service(w, h):
    a = blank(w, h, np.array([0.16, 0.15, 0.12], np.float32), rough=0.5)
    x, y = grid(w, h)
    lens = ((x > 0.20) & (x < 0.80) & (y > 0.28) & (y < 0.72))
    a["rgb"][lens] = np.array([1.0, 0.83, 0.24], np.float32)
    a["emit"] = np.zeros((h, w, 3), np.float32)
    a["emit"][lens] = np.array([1.0, 0.72, 0.14], np.float32) * 2.2
    a["rough"][lens] = 0.18
    return a


def paint_green(w, h):
    a = blank(w, h, np.array([0.10, 0.42, 0.24], np.float32), rough=0.3)
    x, y = grid(w, h)
    core = smoothstep(0.48, 0.10, np.abs(y - 0.5)) * 0.9 + 0.1
    a["rgb"] = mix(a["rgb"], np.array([0.44, 1.0, 0.60], np.float32),
                   core * 0.7)
    a["emit"] = a["rgb"] * 2.6
    a["rough"] = np.full((h, w), 0.22, np.float32)
    return a


def paint_map(w, h):
    a = blank(w, h, colour("blue_dk"), rough=0.28)
    x, y = grid(w, h)
    a["rgb"][:] = colour("blue_dk")
    # inner face
    inner = (x > 0.03) & (x < 0.97) & (y > 0.06) & (y < 0.94)
    a["rgb"][inner] = colour("blue")
    # abstract route lines, no lettering anywhere
    line = np.zeros((h, w), np.float32)
    pts = [(0.08, 0.72), (0.22, 0.72), (0.30, 0.55), (0.45, 0.55),
           (0.52, 0.40), (0.66, 0.40), (0.74, 0.60), (0.90, 0.60)]
    stroke(line, polyline([(p[0] * w, p[1] * h) for p in pts], 40),
           0.007 * w)
    a["rgb"] = mix(a["rgb"], colour("blue_glow"), line * 0.9)
    dots = np.zeros((h, w), np.float32)
    for (dx, dy) in ((0.08, 0.72), (0.30, 0.55), (0.52, 0.40), (0.74, 0.60),
                     (0.90, 0.60), (0.45, 0.55), (0.66, 0.40)):
        stamp(dots, dx * w, dy * h, 0.012 * w)
    a["rgb"] = mix(a["rgb"], colour("white"), dots * 0.95)
    # frame
    frame = np.clip(smoothstep(0.03, 0.015, x) + smoothstep(0.97, 0.985, x) +
                    smoothstep(0.06, 0.03, y) + smoothstep(0.94, 0.97, y), 0, 1)
    a["rgb"] = mix(a["rgb"], colour("blue_dk"), frame)
    a["emit"] = a["rgb"] * 0.20
    a["rough"] = mix(a["rough"], np.full_like(a["rough"], 0.12),
                     smoothstep(0.05, 0.1, 1.0 - frame))
    return a


def paint_screen(w, h):
    a = blank(w, h, colour("blue_dk"), rough=0.16)
    x, y = grid(w, h)
    a["rgb"][:] = colour("blue_dk")
    inner = (x > 0.025) & (x < 0.975) & (y > 0.04) & (y < 0.96)
    a["rgb"][inner] = colour("blue") * 0.55
    glow = smoothstep(0.35, 0.0, np.abs(y - 0.5)) * 0.25
    a["rgb"] = a["rgb"] + colour("blue_glow") * glow[..., None]
    # abstract lines and bars on the screen
    line = np.zeros((h, w), np.float32)
    pts = [(0.08, 0.68), (0.20, 0.68), (0.28, 0.50), (0.40, 0.50),
           (0.48, 0.34), (0.58, 0.34), (0.66, 0.52), (0.78, 0.52),
           (0.86, 0.66), (0.94, 0.66)]
    stroke(line, polyline([(p[0] * w, p[1] * h) for p in pts], 40), 0.005 * w)
    a["rgb"] = mix(a["rgb"], colour("blue_glow"), line * 0.9)
    dots = np.zeros((h, w), np.float32)
    for (dx, dy) in pts[::2]:
        stamp(dots, dx * w, dy * h, 0.011 * w)
    a["rgb"] = mix(a["rgb"], colour("white"), dots)
    # soft reflection sheen
    sheen = smoothstep(0.5, 0.0, np.abs(x - 0.3)) * smoothstep(0.0, 0.3, y) * 0.12
    a["rgb"] = np.clip(a["rgb"] + sheen[..., None], 0, 1)
    a["emit"] = a["rgb"] * 1.3
    a["rough"] = np.full((h, w), 0.08, np.float32)
    return a


def paint_pit(w, h):
    a = stone(w, h, colour("pit") * 2.0, 111, mottle=0.16, rough=0.94,
              cells=6)
    x, y = grid(w, h)
    # formwork joints in the concrete
    for gy in (0.0, 0.5):
        d = np.minimum(np.abs(y - gy), np.abs(y - gy - 1.0))
        a["height"] -= smoothstep(0.012, 0.003, d) * 0.3
        a["rgb"] = mix(a["rgb"], colour("pit"), smoothstep(0.02, 0.004, d) * 0.6)
    # faint ballast shadow beside the rails
    shadow = smoothstep(0.35, 0.05, np.abs(y - 0.5))
    a["rgb"] *= (1.0 - shadow[..., None] * 0.25)
    a["rough"] = np.full((h, w), 0.92, np.float32)
    return a


def paint_tactile(w, h):
    a = blank(w, h, colour("tactile"), rough=0.58)
    x, y = grid(w, h)
    bars = np.zeros((h, w), np.float32)
    # longitudinal raised bars along the platform edge
    for i in range(4):
        bx = (i + 0.5) / 4.0
        d = np.abs(x - bx)
        bars = np.maximum(bars, smoothstep(0.085, 0.065, d))
    a["height"] = bars * 0.8
    top = smoothstep(0.35, 0.7, bars)
    a["rgb"] = mix(a["rgb"], colour("grey_sh"), bars * 0.55)
    a["rgb"] = mix(a["rgb"], colour("grey_dk"), top * 0.45)
    n = vnoise(w, h, 32, 121)
    a["rgb"] *= (0.94 + 0.10 * n)[..., None]
    a["rough"] = mix(np.full((h, w), 0.66, np.float32),
                     np.full((h, w), 0.40, np.float32), top)
    a["metal"] = top * 0.15
    # cast shadow in the valleys
    a["ao"] = np.clip(0.72 + 0.28 * bars, 0, 1)
    return a


def paint_light(w, h):
    a = blank(w, h, colour("white"), rough=0.4)
    x, y = grid(w, h)
    rib = 0.5 + 0.5 * np.cos(y * 52.0 * np.pi * 2.0 * 0.5)
    a["rgb"] = colour("white") * (0.92 + 0.08 * rib)[..., None]
    a["rgb"] = a["rgb"] * (0.94 + 0.10 * np.sin(x * np.pi)[..., None])
    a["emit"] = np.ones((h, w, 3), np.float32) * (0.85 + 0.15 * rib)[..., None]
    # warm ends, cool middle: a mild, expensive-looking tube
    warm = smoothstep(0.15, 0.0, x) + smoothstep(0.85, 1.0, x)
    a["emit"] = a["emit"] * (1.0 - 0.15 * warm[..., None])
    a["emit"][..., 0] *= 1.0
    a["emit"][..., 2] *= 0.94
    a["rough"] = np.full((h, w), 0.35, np.float32)
    return a


def paint_sheen(w, h):
    a = blank(w, h, colour("white"), rough=0.2)
    x, y = grid(w, h)
    grad = (np.sin(np.pi * x) ** 1.5) * 0.75
    a["rgb"][:] = colour("cream_hi")
    a["alpha"] = (grad * 0.55).astype(np.float32)
    a["emit"] = np.ones((h, w, 3), np.float32) * grad[..., None] * 0.55
    a["emit"] = a["emit"] * np.array([1.0, 0.96, 0.86], np.float32)
    a["rough"] = np.full((h, w), 0.2, np.float32)
    return a


def paint_glow(w, h):
    a = blank(w, h, colour("cream_hi"), rough=0.3)
    x, y = grid(w, h)
    d = np.sqrt(((x - 0.5) * 1.0) ** 2 + ((y - 0.5) * 0.8) ** 2)
    g = smoothstep(0.5, 0.02, d)
    a["rgb"][:] = colour("cream_hi")
    a["alpha"] = g ** 1.7 * 0.62
    a["emit"] = np.ones((h, w, 3), np.float32) * (g ** 1.7)[..., None] * 0.8
    a["emit"] = a["emit"] * np.array([1.0, 0.9, 0.72], np.float32)
    return a


def paint_steel(w, h):
    a = blank(w, h, colour("steel"), rough=0.32, metal=0.85)
    x, y = grid(w, h)
    brush = vnoise(w, h, 64, 131)
    brush = np.array([np.convolve(row, np.ones(7) / 7.0, mode="same")
                      for row in brush])
    a["rgb"] = colour("steel") * (0.82 + 0.28 * brush)[..., None]
    a["rough"] = np.clip(0.24 + 0.18 * brush, 0.12, 0.5)
    return a


def paint_marble(w, h):
    a = blank(w, h, colour("marble"), rough=0.22)
    x, y = grid(w, h)
    n = fbm(w, h, 141, cells=3, octaves=5)
    vein = np.abs(np.sin((x * 3.0 + y * 4.0 + n * 3.0) * np.pi))
    vein = smoothstep(0.20, 0.0, vein)
    a["rgb"] = mix(colour("marble"), colour("marble_hi"),
                   n * 0.55 + 0.15)
    a["rgb"] = mix(a["rgb"], colour("marble_dk"), vein * 0.45)
    a["rgb"] *= (0.94 + 0.10 * n)[..., None]
    a["rough"] = np.clip(0.18 + n * 0.12, 0.12, 0.38)
    a["height"] += n * 0.06
    return a


def paint_sand(w, h):
    return stone(w, h, colour("sand"), 151, mottle=0.10, rough=0.88,
                 pores=0.5)


def paint_red(w, h):
    a = blank(w, h, colour("red"), rough=0.30, metal=0.15)
    x, y = grid(w, h)
    n = vnoise(w, h, 8, 161)
    a["rgb"] = colour("red") * (0.88 + 0.18 * n)[..., None]
    lens = smoothstep(0.36, 0.24, np.sqrt((x - 0.5) ** 2 + (y - 0.5) ** 2))
    a["rgb"] = mix(a["rgb"], colour("red") * 1.25, lens * 0.6)
    a["emit"] = np.ones((h, w, 3), np.float32) * lens[..., None] * \
        np.array([0.9, 0.12, 0.08], np.float32)
    return a


# ---------------------------------------------------------------------------
# architecture atlas layout
# ---------------------------------------------------------------------------
class Region:
    def __init__(self, x, y, w, h, world_w, world_h):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.world_w, self.world_h = world_w, world_h

    @property
    def rect(self):
        return (self.x, self.y, self.w, self.h)

    def uv(self, u, v):
        """normalised local uv -> atlas uv"""
        return (self.x / 2048.0 + u * self.w / 2048.0,
                self.y / 2048.0 + v * self.h / 2048.0)


ARCH = {
    "vault": Region(0, 0, 1024, 512, 17.4, 6.0),
    "rib": Region(1024, 0, 512, 512, 0.62, 2.9),
    "rib_stone": Region(1536, 0, 512, 512, 2.0, 2.0),
    "wall": Region(0, 512, 512, 512, 2.0, 2.5),
    "travertine": Region(512, 512, 512, 512, 2.0, 2.0),
    "cornice": Region(1024, 512, 512, 256, 4.0, 0.5),
    "wall_base": Region(1024, 768, 256, 256, 2.0, 0.35),
    "red": Region(1280, 768, 128, 256, 0.5, 0.5),
    "glow": Region(1408, 768, 128, 256, 1.0, 1.0),
    "sand": Region(1536, 512, 512, 512, 2.0, 2.0),
    "floor": Region(0, 1024, 1024, 1024, 8.0, 8.0),
    "mural": Region(1024, 1024, 512, 512, 6.0, 3.6),
    "mural_wide": Region(1536, 1536, 448, 224, 7.0, 3.5),
    "service": Region(1984, 1536, 64, 64, 0.25, 0.25),
    "green": Region(1984, 1600, 64, 64, 0.25, 0.25),
    "map": Region(1536, 1024, 512, 256, 1.2, 0.6),
    "screen": Region(1536, 1280, 512, 256, 1.8, 0.9),
    "border": Region(1024, 1536, 512, 256, 0.5, 4.0),
    "pit": Region(1024, 1792, 256, 256, 2.0, 1.2),
    "tactile": Region(1280, 1792, 256, 256, 1.2, 0.4),
    "light": Region(1536, 1792, 128, 256, 0.5, 1.0),
    "sheen": Region(1664, 1792, 128, 256, 1.0, 1.0),
    "steel": Region(1792, 1792, 128, 256, 1.0, 1.0),
    "marble": Region(1920, 1792, 128, 256, 0.6, 0.8),
}


def build_arch_atlas():
    W = H = 2048
    rgb = np.zeros((H, W, 3), np.float32)
    height = np.zeros((H, W), np.float32)
    rough = np.ones((H, W), np.float32) * 0.8
    metal = np.zeros((H, W), np.float32)
    ao = np.ones((H, W), np.float32)
    emit = np.zeros((H, W, 3), np.float32)
    alpha = np.ones((H, W), np.float32)

    painters = {
        "vault": paint_vault, "rib": paint_rib, "rib_stone": paint_ribstone,
        "wall": paint_wall, "travertine": paint_travertine,
        "mural_wide": paint_mural_wide, "service": paint_service,
        "green": paint_green,
        "cornice": paint_cornice, "wall_base": paint_wallbase,
        "floor": paint_floor, "mural": paint_mural, "map": paint_map,
        "screen": paint_screen, "border": paint_border, "pit": paint_pit,
        "tactile": paint_tactile, "light": paint_light,
        "sheen": paint_sheen, "steel": paint_steel, "marble": paint_marble,
        "sand": paint_sand, "red": paint_red, "glow": paint_glow,
    }
    for name, fn in painters.items():
        r = ARCH[name]
        art = fn(r.w, r.h)
        sl = (slice(r.y, r.y + r.h), slice(r.x, r.x + r.w))
        rgb[sl] = np.clip(art["rgb"], 0, 1)
        height[sl] = art["height"]
        rough[sl] = art["rough"]
        metal[sl] = art["metal"]
        ao[sl] = art["ao"]
        emit[sl] = np.clip(art["emit"], 0, 1)
        alpha[sl] = np.clip(art["alpha"], 0, 1)

    # normal map at half resolution: plenty for the 1-2 m relief scale
    hh = height[::2, ::2]
    gy, gx = np.gradient(hh)
    nx = -gx * 5.0
    ny = gy * 5.0
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5
    normal = np.clip(normal, 0, 1)

    return {
        "basecolor": np.concatenate([rgb, alpha[..., None]], -1),
        "normal": normal,
        "orm": np.stack([ao, rough, metal], -1),
        "emissive": emit,
    }


# ---------------------------------------------------------------------------
# props atlas layout (4 x 4 cells of 256 px)
# ---------------------------------------------------------------------------
CELL = 256
PROPS_UV = {
    # name: (cell x, cell y)
    "bench": (0, 0), "bin": (1, 0), "kiosk": (2, 0), "info": (3, 0),
    "plant": (0, 1), "lamp": (1, 1), "ticket": (2, 1), "wetsign": (3, 1),
    "handrail": (0, 2), "grabbar": (1, 2), "escalator": (2, 2),
    "stair": (3, 2), "brass": (0, 3), "cream": (1, 3), "steel": (2, 3),
    "soot": (3, 3),
}


def cell_box(name, sub):
    """normalised atlas uv rect inside one prop cell.
    sub = (x, y, w, h) in cell pixels, origin top-left.
    """
    cx, cy = PROPS_UV[name]
    x, y, w, h = sub
    u0 = (cx * CELL + x) / 1024.0
    v0 = (cy * CELL + y) / 1024.0
    return (u0, v0, u0 + w / 1024.0, v0 + h / 1024.0)


# named sub-rects used by the mesh builders (u0, v0, u1, v1)
PU = {
    "bench_marble": cell_box("bench", (6, 6, 244, 118)),
    "bench_stone": cell_box("bench", (6, 132, 120, 116)),
    "bench_brass": cell_box("bench", (134, 132, 116, 34)),
    "bench_seat": cell_box("bench", (134, 174, 116, 74)),
    "bin_steel": cell_box("bin", (6, 6, 244, 180)),
    "bin_dark": cell_box("bin", (6, 192, 244, 56)),
    "bin_top": cell_box("bin", (6, 6, 244, 30)),
    "kiosk_cream": cell_box("kiosk", (6, 6, 132, 244)),
    "kiosk_awning": cell_box("kiosk", (146, 6, 104, 76)),
    "kiosk_glass": cell_box("kiosk", (146, 90, 104, 104)),
    "kiosk_counter": cell_box("kiosk", (146, 202, 104, 48)),
    "info_blue": cell_box("info", (6, 6, 244, 34)),
    "info_panel": cell_box("info", (6, 46, 244, 158)),
    "info_base": cell_box("info", (6, 210, 244, 40)),
    "plant_leaf": cell_box("plant", (6, 6, 244, 136)),
    "plant_leaf_dk": cell_box("plant", (6, 148, 120, 80)),
    "plant_pot": cell_box("plant", (134, 148, 116, 100)),
    "lamp_brass": cell_box("lamp", (6, 6, 96, 244)),
    "lamp_shade": cell_box("lamp", (110, 6, 140, 118)),
    "lamp_glow": cell_box("lamp", (110, 132, 140, 64)),
    "lamp_plate": cell_box("lamp", (110, 204, 140, 46)),
    "ticket_body": cell_box("ticket", (6, 6, 158, 244)),
    "ticket_screen": cell_box("ticket", (172, 6, 78, 118)),
    "ticket_steel": cell_box("ticket", (172, 132, 78, 58)),
    "ticket_button": cell_box("ticket", (172, 198, 78, 50)),
    "wetsign_yellow": cell_box("wetsign", (6, 6, 244, 244)),
    "handrail_chrome": cell_box("handrail", (6, 6, 244, 244)),
    "grabbar_black": cell_box("grabbar", (6, 6, 158, 244)),
    "grabbar_steel": cell_box("grabbar", (172, 6, 78, 244)),
    "esc_steel": cell_box("escalator", (6, 6, 158, 244)),
    "esc_brass": cell_box("escalator", (172, 6, 78, 96)),
    "esc_black": cell_box("escalator", (172, 110, 78, 138)),
    "stair_granite": cell_box("stair", (6, 6, 244, 174)),
    "stair_nose": cell_box("stair", (6, 188, 244, 62)),
    "brass": cell_box("brass", (6, 6, 244, 244)),
    "cream": cell_box("cream", (6, 6, 244, 244)),
    "steel_plain": cell_box("steel", (6, 6, 244, 244)),
    "soot_dark": cell_box("soot", (6, 6, 244, 244)),
}


def _paint_prop_bench(w, h):
    a = blank(w, h, colour("marble"), rough=0.25)
    x, y = grid(w, h)
    top = (y < 0.48)
    leg = (y > 0.52) & (x < 0.48)
    brass = (y > 0.52) & (x >= 0.52)
    n = fbm(w, h, 201, cells=4, octaves=5)
    vein = smoothstep(0.22, 0.0, np.abs(np.sin((x * 2.0 + y * 3.0 + n * 3.0) * np.pi)))
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[:] = colour("sand")
    rgb[top] = colour("marble")
    num = (n * 0.6)[..., None]
    rgb[top] = (colour("marble") * (1 - num) + colour("marble_hi") * num)[top]
    rgb[top] = (mix(colour("marble"), colour("marble_dk"), vein * 0.5))[top]
    rgb[top] *= (0.95 + 0.10 * n)[top][..., None]
    rgb[leg] = colour("trav_cream")[None, None, :] * (0.95 + 0.1 * n[leg])[..., None]
    rgb[brass] = colour("gold")
    rgb[brass] *= (0.85 + 0.3 * vnoise(w, h, 16, 202)[brass])[..., None]
    a["rgb"] = rgb
    a["height"] = np.where(top, 0.5, np.where(leg, 0.2, 0.3))
    a["rough"] = np.where(top, 0.22, np.where(brass, 0.34, 0.75))
    a["metal"] = np.where(brass, 0.8, 0.0)
    return a


def _paint_prop_bin(w, h):
    a = blank(w, h, colour("steel"), rough=0.3, metal=0.9)
    x, y = grid(w, h)
    brush = vnoise(w, h, 96, 211)
    brush = np.array([np.convolve(row, np.ones(5) / 5.0, mode="same") for row in brush])
    a["rgb"] = colour("steel") * (0.72 + 0.35 * brush)[..., None]
    a["rough"] = 0.20 + 0.16 * brush
    # dark opening and a darker base band
    opening = (y > 0.12) & (y < 0.24) & (x > 0.14) & (x < 0.86)
    a["rgb"][opening] = colour("pit")
    band = y > 0.82
    a["rgb"][band] = colour("steel_dk")
    a["rough"][band] = 0.45
    a["metal"][band] = 0.6
    a["height"] = -opening.astype(np.float32) * 0.3
    return a


def _paint_prop_kiosk(w, h):
    a = blank(w, h, colour("cream"), rough=0.55)
    x, y = grid(w, h)
    cream = x < 0.56
    awning = (x >= 0.58) & (y < 0.34)
    glass = (x >= 0.58) & (y >= 0.38) & (y < 0.80)
    counter = (x >= 0.58) & (y >= 0.82)
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[:] = colour("cream")
    n = fbm(w, h, 221, cells=4, octaves=4)
    rgb *= (0.95 + 0.10 * n)[..., None]
    # blue and cream awning stripes, slightly sagging
    stripe = (np.floor((x * 14.0 + 0.15 * np.sin(y * 14.0))) % 2).astype(bool)
    rgb[awning & stripe] = colour("blue")
    rgb[awning & ~stripe] = colour("cream_hi")
    rgb[awning & (y > 0.30)] = colour("blue_dk")
    # glass: dark, with faint reflections
    rgb[glass] = colour("blue_dk") * 0.35
    refl = smoothstep(0.30, 0.0, np.abs((x - 0.72) + (y - 0.55) * 0.3))
    rgb[glass] = (rgb[glass] * (1 - 0.35 * refl[glass][:, None]) +
                  colour("blue_glow")[None, :] * (0.35 * refl[glass][:, None]))
    rgb[counter] = colour("cream_hi")
    rgb[counter & (y > 0.94)] = colour("sand_sh")
    a["rgb"] = rgb
    a["height"] = np.where(awning, 0.25, np.where(counter, 0.15, 0.05))
    a["rough"] = np.where(glass, 0.12, np.where(awning, 0.5, 0.62))
    a["emit"][awning & stripe] = colour("blue_glow") * 0.15
    a["ao"] = np.where(glass, 0.65, 1.0)
    return a


def _paint_prop_info(w, h):
    a = blank(w, h, colour("blue"), rough=0.35)
    x, y = grid(w, h)
    a["rgb"][:] = colour("blue")
    frame = (y < 0.14) | (y > 0.88) | (x < 0.06) | (x > 0.94)
    a["rgb"][frame] = colour("blue_dk")
    panel = (y >= 0.16) & (y <= 0.84) & (x > 0.10) & (x < 0.90)
    a["rgb"][panel] = colour("blue_glow") * 0.55
    # faint abstract map lines on the panel
    line = np.zeros((h, w), np.float32)
    pts = [(0.16, 0.66), (0.30, 0.66), (0.38, 0.50), (0.52, 0.50),
           (0.60, 0.62), (0.72, 0.62), (0.80, 0.40)]
    stroke(line, polyline([(px * w, py * h) for px, py in pts], 30), 3.0)
    a["rgb"] = mix(a["rgb"], colour("blue"), line * 0.8)
    a["emit"] = np.zeros((h, w, 3), np.float32)
    a["emit"][panel] = (a["rgb"][panel] * 0.10)
    a["rough"] = np.where(panel, 0.20, 0.4)
    return a


def _paint_prop_plant(w, h):
    a = blank(w, h, colour("leaf"), rough=0.8)
    x, y = grid(w, h)
    rng = np.random.default_rng(231)
    leaves = np.zeros((h, w), np.float32)
    leaves_dk = np.zeros((h, w), np.float32)
    veins = np.zeros((h, w), np.float32)
    for i in range(15):
        cx = rng.uniform(0.12, 0.88)
        cy = rng.uniform(0.06, 0.54)
        ang = rng.uniform(0, 2.0 * np.pi)
        length = rng.uniform(0.10, 0.19)
        wid = rng.uniform(0.016, 0.030)
        for k in range(9):
            f = k / 8.0
            px = (cx + np.cos(ang) * length * (f - 0.5)) * w
            py = (cy + np.sin(ang) * length * (f - 0.5) * 1.25) * h
            rr = wid * w * (0.45 + 0.75 * np.sin(np.pi * f))
            stamp(leaves_dk, px, py, rr + 2.6)
            stamp(leaves, px, py, rr)
            if k in (4, 5):
                stamp(veins, px, py, rr * 0.26)
    leaves = blur(leaves, 1)
    leaves_dk = blur(leaves_dk, 1)
    rgb = np.zeros((h, w, 3), np.float32)
    rgb[:] = colour("leaf")
    rgb = mix(rgb, colour("leaf_hi"), np.clip(leaves, 0, 1) * 0.55)
    rgb = mix(rgb, colour("leaf_dk"), np.clip(leaves_dk, 0, 1) * 0.65)
    rgb = mix(rgb, colour("leaf_hi"), np.clip(veins, 0, 1) * 0.55)
    # sandstone pot in the lower third
    pot = y > 0.62
    n = fbm(w, h, 232, cells=6, octaves=4)
    rgb[pot] = colour("sand")[None, :] * (0.90 + 0.15 * n[pot])[:, None]
    rim = pot & (y < 0.70)
    rgb[rim] = colour("sand_hi")
    a["rgb"] = rgb
    a["height"] = np.where(pot, 0.25, np.clip(leaves, 0, 1) * 0.6)
    a["rough"] = np.where(pot, 0.8, 0.72)
    return a


def _paint_prop_lamp(w, h):
    a = blank(w, h, colour("gold"), rough=0.4, metal=0.8)
    x, y = grid(w, h)
    n = fbm(w, h, 241, cells=6, octaves=4)
    a["rgb"] = colour("gold") * (0.85 + 0.25 * n)[..., None]
    shade = x >= 0.43
    a["rgb"][shade] = colour("cream_hi")
    a["height"][shade] = 0.35
    # small brass rims top and bottom, a cream diffuser in between
    a["rgb"][shade & ((y < 0.10) | (y > 0.46))] = colour("gold")
    glow = shade & (y > 0.12) & (y < 0.44)
    a["emit"][glow] = colour("cream_hi") * 0.22
    a["rough"][shade] = 0.5
    # the bulb cell is the only strongly emissive part of the lamp
    bulb = (x >= 0.43) & (y >= 0.52) & (y <= 0.76)
    a["rgb"][bulb] = colour("cream_hi")
    a["emit"][bulb] = np.array([1.0, 0.86, 0.62], np.float32) * 0.95
    return a


def _paint_prop_ticket(w, h):
    a = blank(w, h, colour("blue_dk"), rough=0.42, metal=0.35)
    x, y = grid(w, h)
    a["rgb"][:] = colour("blue_dk") * 0.7
    screen = (x >= 0.67) & (y >= 0.05) & (y <= 0.48)
    panel = (x >= 0.67) & (y >= 0.52) & (y <= 0.72)
    buttons = (x >= 0.67) & (y > 0.76)
    a["rgb"][screen] = colour("blue")
    a["emit"][screen] = colour("blue_glow") * 0.75
    a["rgb"][panel] = colour("steel_dk")
    a["rgb"][buttons] = colour("steel")
    a["rough"][screen] = 0.1
    a["metal"][screen] = 0.1
    a["height"][screen] = 0.1
    # slot and card reader
    slot = (x > 0.22) & (x < 0.55) & (y > 0.42) & (y < 0.47)
    a["rgb"][slot] = colour("pit")
    a["height"][slot] = -0.2
    return a


def _paint_prop_wetsign(w, h):
    a = blank(w, h, colour("yellow"), rough=0.5)
    x, y = grid(w, h)
    a["rgb"][:] = np.array([0.86, 0.66, 0.08], np.float32)
    # black hazard chevrons, no lettering
    stripe = (np.floor((x * 6.0 + y * 6.0)) % 2).astype(bool)
    a["rgb"][stripe] = np.array([0.09, 0.08, 0.07], np.float32)
    band = (y < 0.09) | (y > 0.91)
    a["rgb"][band] = np.array([0.09, 0.08, 0.07], np.float32)
    a["height"] = stripe.astype(np.float32) * 0.05
    a["rough"] = np.where(stripe, 0.38, 0.55)
    return a


def _paint_prop_handrail(w, h):
    a = blank(w, h, colour("steel"), rough=0.2, metal=0.95)
    x, y = grid(w, h)
    # a vertical chrome highlight band
    grad = np.exp(-((x - 0.36) ** 2) / 0.006) * 0.55
    a["rgb"] = colour("steel") * (0.8 + 0.5 * grad)[..., None]
    a["rough"] = 0.10 + 0.20 * np.abs(x - 0.36)
    return a


def _paint_prop_grabbar(w, h):
    a = blank(w, h, colour("steel_dk"), rough=0.4, metal=0.7)
    x, y = grid(w, h)
    a["rgb"][:] = colour("steel_dk")
    strap = x < 0.6
    a["rgb"][strap] = np.array([0.08, 0.08, 0.09], np.float32)
    a["metal"][strap] = 0.2
    a["rough"][strap] = 0.55
    loop = x >= 0.68
    a["rgb"][loop] = colour("steel")
    a["metal"][loop] = 0.9
    a["rough"][loop] = 0.18
    return a


def _paint_prop_escalator(w, h):
    a = blank(w, h, colour("steel_dk"), rough=0.45, metal=0.6)
    x, y = grid(w, h)
    a["rgb"][:] = colour("steel_dk")
    # ribbed treads in the lower half, brass skirt above
    rib = (np.floor(y * 22.0) % 2).astype(bool)
    a["rgb"][rib & (y > 0.45)] = np.array([0.36, 0.37, 0.38], np.float32)
    a["rgb"][(y > 0.35) & (y <= 0.45)] = colour("gold_sh")
    a["rgb"][y <= 0.35] = colour("gold")
    a["metal"][y <= 0.45] = 0.9
    a["rough"][y <= 0.45] = 0.3
    a["rough"][y > 0.45] = 0.4
    return a


def _paint_prop_stair(w, h):
    a = blank(w, h, colour("grey_hi"), rough=0.42)
    x, y = grid(w, h)
    n = fbm(w, h, 261, cells=8, octaves=4)
    a["rgb"] = colour("grey_hi") * (0.92 + 0.12 * n)[..., None]
    a["rgb"][:, :] = mix(a["rgb"], colour("grey"),
                         (x > 0.62)[..., None] * 0.4)
    nose = y > 0.72
    a["rgb"][nose] = colour("grey_sh") * 0.85
    a["height"] = nose.astype(np.float32) * 0.25
    a["rough"] = 0.30 + 0.15 * n
    return a


def _paint_prop_brass(w, h):
    a = blank(w, h, colour("gold"), rough=0.34, metal=0.9)
    n = fbm(w, h, 271, cells=4, octaves=4)
    a["rgb"] = colour("gold") * (0.85 + 0.25 * n)[..., None]
    a["rough"] = 0.26 + 0.16 * n
    return a


def _paint_prop_cream(w, h):
    a = stone(w, h, colour("cream"), 281, mottle=0.08, rough=0.7, cells=3)
    return a


def _paint_prop_steel(w, h):
    return paint_steel(w, h)


def _paint_prop_soot(w, h):
    a = stone(w, h, colour("steel_dk"), 291, mottle=0.12, rough=0.6)
    return a


def build_props_atlas():
    W = H = 1024
    rgb = np.zeros((H, W, 3), np.float32)
    height = np.zeros((H, W), np.float32)
    rough = np.ones((H, W), np.float32) * 0.6
    metal = np.zeros((H, W), np.float32)
    ao = np.ones((H, W), np.float32)
    emit = np.zeros((H, W, 3), np.float32)
    painters = {
        "bench": _paint_prop_bench, "bin": _paint_prop_bin,
        "kiosk": _paint_prop_kiosk, "info": _paint_prop_info,
        "plant": _paint_prop_plant, "lamp": _paint_prop_lamp,
        "ticket": _paint_prop_ticket, "wetsign": _paint_prop_wetsign,
        "handrail": _paint_prop_handrail, "grabbar": _paint_prop_grabbar,
        "escalator": _paint_prop_escalator, "stair": _paint_prop_stair,
        "brass": _paint_prop_brass, "cream": _paint_prop_cream,
        "steel": _paint_prop_steel, "soot": _paint_prop_soot,
    }
    for name, fn in painters.items():
        cx, cy = PROPS_UV[name]
        art = fn(CELL, CELL)
        sl = (slice(cy * CELL, (cy + 1) * CELL),
              slice(cx * CELL, (cx + 1) * CELL))
        rgb[sl] = np.clip(art["rgb"], 0, 1)
        height[sl] = art["height"]
        rough[sl] = art["rough"]
        metal[sl] = art["metal"]
        ao[sl] = art["ao"]
        emit[sl] = np.clip(art["emit"], 0, 1)
    gy, gx = np.gradient(height)
    nx = -gx * 4.0
    ny = gy * 4.0
    nz = np.ones_like(nx)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    normal = np.stack([nx / ln, ny / ln, nz / ln], -1) * 0.5 + 0.5
    return {
        "basecolor": np.concatenate([rgb, np.ones((H, W, 1), np.float32)], -1),
        "normal": np.clip(normal, 0, 1),
        "orm": np.stack([ao, rough, metal], -1),
        "emissive": emit,
    }


# ---------------------------------------------------------------------------
# PNG output
# ---------------------------------------------------------------------------
def save_png(path, array):
    """Eight-bit RGB/RGBA PNG from a float array in 0..1."""
    a = np.clip(array * 255.0 + 0.5, 0, 255).astype(np.uint8)
    if a.ndim == 2:
        a = np.stack([a] * 3, -1)
    h, w, ch = a.shape
    color_type = {3: 2, 4: 6}[ch]
    raw = bytearray()
    for row in a:
        raw.append(0)
        raw.extend(row.tobytes())
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))
    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, color_type, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 7)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    os.makedirs(TEX, exist_ok=True)
    print("painting architecture atlas (2048^2) ...")
    arch = build_arch_atlas()
    for name, arr in arch.items():
        save_png(os.path.join(TEX, "architecture_%s.png" % name), arr)
        print("  architecture_%s.png" % name)

    print("painting props atlas (1024^2) ...")
    props = build_props_atlas()
    for name, arr in props.items():
        save_png(os.path.join(TEX, "props_%s.png" % name), arr)
        print("  props_%s.png" % name)

    # small albedo contact sheet so the atlases are easy to eyeball
    os.makedirs(os.path.join(ROOT, "previews"), exist_ok=True)
    sheet = np.zeros((512, 1024, 3), np.float32)
    sheet[:, :512] = arch["basecolor"][::4, ::4, :3]
    sheet[:, 512:] = props["basecolor"][::2, ::2, :3]
    save_png(os.path.join(ROOT, "previews", "atlas_preview.png"), sheet)

    # 1:1 details worth looking at while tuning
    for name, (x, y, w_, h_) in {
        "tex_rib": (1024, 0, 512, 512),
        "tex_wall": (0, 512, 512, 512),
        "tex_mural": (1024, 1024, 512, 512),
        "tex_floor": (0, 1024, 512, 512),
        "tex_props": (0, 0, 512, 512),
    }.items():
        crop = arch["basecolor"][y:y + h_, x:x + w_, :3]
        if name == "tex_props":
            crop = props["basecolor"][:512, :512, :3]
        save_png(os.path.join(ROOT, "previews", name + ".png"), crop)
    print("wrote previews/atlas_preview.png + detail crops")


if __name__ == "__main__":
    main()
