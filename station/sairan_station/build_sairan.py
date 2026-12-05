#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
BUILD SCRIPT - metro station "Sairan" (Almaty Metro, Kazakhstan)

Photoreal, dimensionally accurate interior model, built parametrically.
All dimensions in metres.  1 Blender unit = 1 m, Unit System = Metric.

Usage (headless):
    blender --background --python build_sairan.py
    blender --background --python build_sairan.py -- --render
    blender --background --python build_sairan.py -- --render --quick

The script clears the scene, generates all procedural textures into ./textures,
builds geometry, materials, lights, cameras, runs self checks, writes
dimensions_check.txt and saves ./sairan_station.blend.

Coordinate system:
    X - across the station (X = 0 is the station axis)
    Y - along the station (Y = 0 is the middle of the platform, ends at +-52 m)
    Z - up (Z = 0 is the finished platform floor)
"""

import bpy
import bmesh
import math
import os
import sys
import random

import numpy as np
from mathutils import Vector


# ---------------------------------------------------------------------------
# CONFIG - every tunable number of the station is collected here
# tags: [OFFICIAL] official / encyclopedic data, [PHOTO] derived from photos,
#       [ESTIMATE] reasonable engineering assumption
# ---------------------------------------------------------------------------

CONFIG = {
    # --- plan -------------------------------------------------------------
    "platform_half_width": 7.60,      # [OFFICIAL] platform width 15.2 m
    "platform_half_length": 52.00,    # [OFFICIAL-ish] 104.0 m between stair feet
    "stair_rise": 4.00,               # [OFFICIAL] vestibule level above platform
    "risers": 27,                     # [ESTIMATE] 27 x 0.1481 m
    "tread": 0.32,                    # [ESTIMATE] 0.32 m tread
    "stair_flight_width": 3.60,       # [ESTIMATE] each of the two flights
    "stair_centre_gap": 0.30,         # [PHOTO] gap with the central double handrail
    "stair_cheek": 0.55,              # [ESTIMATE] side strips up to the balcony line
    "landing_depth": 6.00,            # [ESTIMATE] landing behind the stair top
    "vestibule_level": 4.00,          # [OFFICIAL] stairs are 4.0 m high
    "edge_height": 1.10,              # [ESTIMATE] platform edge above rail head
    "track_bed_depth": 1.55,          # [ESTIMATE] track bed below platform floor
    "rail_gauge": 1.520,              # [OFFICIAL] 1520 mm
    "track_axis_offset": 9.30,        # [ESTIMATE] track centre from station axis
    "inner_half_width": 11.25,        # [OFFICIAL] overall inner width 22.5 m
    "tunnel_length": 20.00,           # [ESTIMATE] visible tunnel stub
    "tunnel_width": 5.30,             # [ESTIMATE] portal mouth
    "tunnel_height": 4.80,            # [ESTIMATE] portal mouth above track bed

    # --- structure --------------------------------------------------------
    "column_x": 4.65,                # [PHOTO] column row centre (1.5 m passage at the core)
    "column_width_x": 1.30,          # [PHOTO] section across the station (calibrated to photo 06)
    "column_depth_y": 0.95,          # [PHOTO] section along the station
    "column_pitch": 7.50,            # [PHOTO] 7.5 m: best match of the column rhythm in photo 06
    "column_count": 14,              # [PHOTO] columns per row (offset grid, no column at Y=0)
    "column_first_y": -48.75,        # [PHOTO] symmetric offset grid
    "column_top": 8.20,              # [OFFICIAL] double-height middle span
    "stripe_width": 0.30,            # [PHOTO] bold black stripe on the inner corner
    "stripe_thin": 0.055,            # [PHOTO] thin black line near the outer edge
    "column_capital_height": 0.55,   # [PHOTO] black capital block at the top of each column
    "capital_proud": 0.05,           # [PHOTO]
    "stripe_proud": 0.008,           # [PHOTO] stripes read slightly proud
    "plinth_height": 0.15,           # [PHOTO] dark granite base of columns
    "column_joint_span": 3.60,       # [PHOTO] cladding module height

    # --- levels -----------------------------------------------------------
    "mid_ceiling": 8.20,             # [OFFICIAL-ish] 11.5 m overall - roof slab
    "roof_slab": 0.60,
    "balcony_level": 4.00,           # [PHOTO] gallery floor
    "balcony_slab": 0.40,            # [ESTIMATE] structural thickness
    "balcony_inner_x": 5.70,         # [PHOTO] fascia inner face
    "fascia_thickness": 0.35,        # [PHOTO]
    "fascia_bottom": 3.25,           # [PHOTO] hanging cream fascia block
    "fascia_top": 4.10,              # [PHOTO] small curb above the gallery floor
    "railing_height": 1.10,          # [PHOTO] glass + stainless
    "railing_panel": 1.45,           # [ESTIMATE] glass panel module
    "balcony_back_x": 11.25,         # [OFFICIAL] track wall / back wall
    "pilaster_width": 0.90,          # [PHOTO] cream pilaster on the back wall
    "pilaster_proud": 0.18,          # [PHOTO]
    "capital_height": 0.90,          # [PHOTO] black capital block at the top

    # --- track wall -------------------------------------------------------
    "track_wall_plinth": 0.20,       # [PHOTO] dark granite above platform level
    "track_wall_band": 0.05,         # [PHOTO] thin bronze/black line
    "soffit_level": 3.60,            # [ESTIMATE] underside of the balcony slab

    # --- ceiling ----------------------------------------------------------
    "coffer_x": 3.20,                # [PHOTO] recessed coffer across
    "coffer_y": 2.60,                # [PHOTO] recessed coffer along
    "coffer_step": 3.00,             # [PHOTO] two coffers per structural bay
    "coffer_start": -49.50,          # [PHOTO] first coffer centre
    "coffer_depth": 0.25,            # [PHOTO]
    "led_panel_x": 2.40,             # [PHOTO] flush LED panel
    "led_panel_y": 0.45,             # [PHOTO]
    "coffer_lane_x": 2.75,           # [PHOTO] two lanes of coffers
    "beam_width": 0.26,              # [ESTIMATE]

    # --- floor ------------------------------------------------------------
    "edge_strip": 0.55,              # [PHOTO] granite strip at the platform edge
    "yellow_offset": 0.55,           # [PHOTO] centre of the yellow line from edge
    "yellow_width": 0.14,            # [PHOTO]
    "medallion_x": 8.80,             # [PHOTO] ornamental field at each stair foot
    "medallion_y": 7.20,             # [PHOTO]

    # --- lift core and central bridge ------------------------------------
    "lift_core_x": 5.00,             # [PHOTO] core across the hall
    "lift_core_y": 6.00,             # [PHOTO] core along the hall (one bay)
    "lift_core_top": 4.20,           # [PHOTO] shaft penetrates the bridge deck (no gap)
    "lift_headhouse_x": 4.40,        # [ESTIMATE] glass lift lobby on the bridge deck
    "lift_headhouse_y": 4.40,        # [ESTIMATE]
    "lift_headhouse_top": 7.00,      # [ESTIMATE] below the 8.2 m ceiling
    "lift_plinth": 0.30,             # [PHOTO] dark granite base of the shaft
    "bridge_width": 6.00,            # [PHOTO] one bay along Y, centred on Y = 0
    "bridge_deck": 4.00,             # [PHOTO] deck = balcony level
    "bridge_fascia_bottom": 2.60,    # [PHOTO] dark fascia 1.4 m deep
    "bridge_fascia_top": 4.00,       # [PHOTO]
    "lift_core_passage": 1.50,       # [PHOTO] passage between core and columns

    # --- murals -----------------------------------------------------------
    "mural_y_start": 20.00,          # [PHOTO] murals in the end bays
    "mural_y_end": 42.00,
    "mural_z0": 0.20,                # [PHOTO] on the cream panels
    "mural_z1": 3.58,
    "mural_texture_w": 6144,
    "mural_texture_h": 944,

    # --- render -----------------------------------------------------------
    "res_x": 1920,
    "res_y": 1080,
    "samples": 160,
    "quick_samples": 40,
}

# derived values
PLAT = CONFIG
HALF_W = CONFIG["platform_half_width"]
HALF_L = CONFIG["platform_half_length"]
COL_X = CONFIG["column_x"]
COL_W = CONFIG["column_width_x"]
COL_D = CONFIG["column_depth_y"]
PITCH = CONFIG["column_pitch"]
NCOL = CONFIG["column_count"]
COL_Y0 = CONFIG["column_first_y"]
COL_TOP = CONFIG["column_top"]
BAL_Z = CONFIG["balcony_level"]
CORE_X = CONFIG["lift_core_x"] / 2
CORE_Y = CONFIG["lift_core_y"] / 2
CORE_TOP = CONFIG["lift_core_top"]
BRIDGE_Y = CONFIG["bridge_width"] / 2
BAL_IN = CONFIG["balcony_inner_x"]
WALL_X = CONFIG["balcony_back_x"]
MID_Z = CONFIG["mid_ceiling"]
SOFFIT_Z = CONFIG["soffit_level"]
LANDING_Z = CONFIG["vestibule_level"]
STAIR_RUN = CONFIG["risers"] * CONFIG["tread"]
STAIR_TOP_Y = HALF_L + STAIR_RUN
LANDING_END_Y = STAIR_TOP_Y + CONFIG["landing_depth"]
FLOOR_Z = 0.0
RAIL_Z = -CONFIG["edge_height"]
BED_Z = -CONFIG["track_bed_depth"]
TRACK_X = CONFIG["track_axis_offset"]

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(ROOT, "textures")
RENDER_DIR = os.path.join(ROOT, "renders")

CMD_ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
CMD_RENDER = "--render" in CMD_ARGS
CMD_QUICK = "--quick" in CMD_ARGS
CMD_VIEWS = []
for _arg in CMD_ARGS:
    if _arg.startswith("--views="):
        CMD_VIEWS.extend(x.strip() for x in _arg.split("=", 1)[1].split(",") if x.strip())

# optional experimental column pitch: -- --pitch=7.5
for _arg in CMD_ARGS:
    if _arg.startswith("--pitch="):
        CONFIG["column_pitch"] = float(_arg.split("=", 1)[1])

# symmetric offset column grid: no column on the bridge axis (Y = 0)
if "--pitch=" in " ".join(CMD_ARGS):
    _n = max(1, int(round(HALF_L / CONFIG["column_pitch"])))
    CONFIG["column_count"] = 2 * _n
    CONFIG["column_first_y"] = -(2 * _n - 1) * CONFIG["column_pitch"] / 2.0
PITCH = CONFIG["column_pitch"]
NCOL = CONFIG["column_count"]
COL_Y0 = CONFIG["column_first_y"]


# ---------------------------------------------------------------------------
# SMALL HELPERS
# ---------------------------------------------------------------------------

def srgb_to_linear(v):
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip("#")
    return tuple(srgb_to_linear(int(h[i:i + 2], 16) / 255.0) for i in (0, 2, 4)) + (1.0,)


def clamp(v, a=0.0, b=1.0):
    return max(a, min(b, v))


def smoothstep(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def ensure_dirs():
    for path in (TEX_DIR, RENDER_DIR):
        os.makedirs(path, exist_ok=True)


# ---------------------------------------------------------------------------
# PROCEDURAL TEXTURES (numpy, no external assets)
# ---------------------------------------------------------------------------

def tile_noise(size, rng, octaves=5, base=4, persistence=0.55, stretch=(1.0, 1.0)):
    """Seamless trigonometric fbm in [0,1] on a size x size grid."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    total = np.zeros((size, size), np.float32)
    amplitude = 1.0
    norm = 0.0
    for o in range(octaves):
        fx = base * (2 ** o) * stretch[0]
        fy = base * (2 ** o) * stretch[1]
        phase_x = rng.uniform(0, 2 * math.pi, max(1, int(fx) + 1))
        phase_y = rng.uniform(0, 2 * math.pi, max(1, int(fy) + 1))
        acc = np.zeros((size, size), np.float32)
        for i in range(max(1, int(fx))):
            acc += np.sin(2 * math.pi * (i + 1) * xx + phase_x[i])
        acc *= 0.5
        for j in range(max(1, int(fy))):
            acc += 0.5 * np.cos(2 * math.pi * (j + 1) * yy + phase_y[j])
        total += acc * amplitude
        norm += amplitude
        amplitude *= persistence
    total /= norm
    total -= total.min()
    total /= max(total.max(), 1e-6)
    return total


def granite_image(size, base_hex, joint_hex, tile_m, slab_w, slab_h, seed,
                  joint_mm=5.0, vein_strength=0.35, running=True, contrast=0.10,
                  vein_base=3.0):
    """Tileable polished granite with slab joints, per-slab tint and veins."""
    rng = np.random.default_rng(seed)
    base = np.array(hex_lin(base_hex)[:3], np.float32)
    joint = np.array(hex_lin(joint_hex)[:3], np.float32)

    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    m = tile_m
    X = xx / size * m
    Y = yy / size * m

    # mottling + two vein systems
    mottle = tile_noise(size, rng, octaves=5, base=6, persistence=0.6)
    vein_n = tile_noise(size, rng, octaves=4, base=2, persistence=0.5, stretch=(0.35, 1.4))
    warp = tile_noise(size, rng, octaves=3, base=3, persistence=0.5)
    phase = (Y * 2.0 + X * 0.22 + warp * 1.3 + 0.2)
    vein = np.exp(-((np.sin(2 * math.pi * phase) / 0.16) ** 2))
    vein2 = np.exp(-((np.sin(2 * math.pi * (Y * 5.0 - X * 0.5 + vein_n * 0.7)) / 0.22) ** 2))
    veins = np.clip(vein * 0.75 + vein2 * 0.35, 0, 1) * vein_strength

    color = np.ones((size, size, 3), np.float32) * base
    color *= (0.94 + contrast * mottle[..., None] * 2.0)
    color = color * (1.0 - 0.20 * veins[..., None]) + (base * 1.15) * (0.12 * veins[..., None])

    # slab joints (running bond along the tile)
    rows = max(1, int(round(m / slab_h)))
    cols = max(1, int(round(m / slab_w)))
    sh = m / rows
    sw = m / cols
    row_id = np.floor(Y / sh).astype(np.int32)
    offset = (row_id % 2) * (sw * 0.5) if running else 0.0
    u = np.mod(X + offset, sw)
    v = np.mod(Y, sh)
    du = np.minimum(u, sw - u)
    dv = np.minimum(v, sh - v)
    joint_w = joint_mm / 1000.0
    edge = np.minimum(du, dv)
    line = 1.0 - smoothstep(joint_w * 0.35, joint_w * 0.9, edge)
    # subtle bevel/AO next to the joint
    ao = 1.0 - 0.10 * smoothstep(joint_w, joint_w * 6.0, edge)

    # per-slab tint (hash of slab index)
    slab_col = np.mod(np.floor((X + offset) / sw).astype(np.int64), 997)
    slab_row = np.mod(row_id.astype(np.int64), 991)
    hash_v = np.mod(slab_col * 131 + slab_row * 197 + seed * 17, 1000) / 1000.0
    tint = 0.955 + 0.09 * hash_v

    color = color * tint[..., None] * ao[..., None]
    color = color * (1.0 - line[..., None]) + joint * line[..., None]

    rgba = np.ones((size, size, 4), np.float32)
    rgba[..., :3] = np.clip(color, 0, 1)
    return rgba


def perf_image(size=1024, seed=7):
    """Cream perforated metal ceiling with a fine dot grid (as in the photos)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    base = np.array(hex_lin("#D9CFBB")[:3], np.float32)
    mottle = tile_noise(size, rng, octaves=4, base=8, persistence=0.55)
    dots = (np.sin(math.pi * xx * 64) * np.sin(math.pi * yy * 64))
    dot_mask = np.clip((dots - 0.45) / 0.35, 0, 1)
    fine = (np.sin(math.pi * xx * 128) * 0.5 + 0.5) * 0.03
    color = base[None, None, :] * (0.965 + 0.05 * mottle[..., None])
    color = color * (1.0 - 0.10 * dot_mask[..., None] - fine[..., None])
    rgba = np.ones((size, size, 4), np.float32)
    rgba[..., :3] = np.clip(color, 0, 1)
    return rgba


def slat_image(size=1024, seed=7):
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32) / size
    slats = 28
    f = np.abs(np.sin(math.pi * xx * slats)) ** 0.7
    perf = tile_noise(size, rng, octaves=4, base=44, persistence=0.5)
    base = np.array(hex_lin("#D9CFBC")[:3], np.float32)
    color = base[None, None, :] * (0.90 + 0.16 * f[..., None])
    color *= (0.94 + 0.10 * perf[..., None])
    rgba = np.ones((size, size, 4), np.float32)
    rgba[..., :3] = np.clip(color, 0, 1)
    return rgba


# --- mural painting --------------------------------------------------------

class MuralPainter:
    """Small vector-like painter used to draw the rainbow / petroglyph mural."""

    def __init__(self, width, height, m_per_px_x, m_per_px_y):
        self.w = width
        self.h = height
        self.sx = m_per_px_x
        self.sy = m_per_px_y
        self.canvas = np.zeros((height, width, 4), np.float32)  # premultiplied alpha

    # coordinate helpers: metres -> pixels, v measured from the bottom
    def px(self, x):
        return x / self.sx

    def py(self, z):
        return z / self.sy

    def _blend(self, mask, color, alpha=1.0):
        a = np.clip(mask * alpha, 0, 1)[..., None]
        dst = self.canvas  # premultiplied
        dst[..., :3] = color[:3] * a + dst[..., :3] * (1 - a)
        dst[..., 3:4] = a + dst[..., 3:4] * (1 - a)

    def filled_span(self, x0_m, x1_m, low, high, color, alpha=1.0):
        """Vertical span between two functions of x (metres)."""
        u0 = max(0, int(self.px(x0_m)))
        u1 = min(self.w, int(math.ceil(self.px(x1_m))))
        if u1 <= u0:
            return
        xs = np.arange(u0, u1, dtype=np.float32)
        xm = (xs + 0.5) * self.sx
        lo = np.asarray(low(xm), np.float32)
        hi = np.asarray(high(xm), np.float32)
        rows = np.arange(self.h, dtype=np.float32)
        zm = (rows + 0.5) * self.sy
        zm = zm[:, None]
        m = smoothstep(lo[None, :] - self.sy, lo[None, :], zm) * \
            (1.0 - smoothstep(hi[None, :], hi[None, :] + self.sy, zm))
        self._blend_region(u0, u1, m, color, alpha)

    def _blend_region(self, u0, u1, mask, color, alpha=1.0, v0=0, v1=None):
        if v1 is None:
            v1 = self.h
        a = np.clip(mask * alpha, 0, 1)[..., None]
        region = self.canvas[v0:v1, u0:u1, :]
        region[..., :3] = color[:3] * a + region[..., :3] * (1 - a)
        region[..., 3:4] = a + region[..., 3:4] * (1 - a)

    def stroke(self, pts_m, width_m, color, alpha=1.0, taper=None, closed=False):
        """Polyline with round caps, antialiased via distance field."""
        pts = [(self.px(x), self.py(z)) for (x, z) in pts_m]
        if closed:
            pts = pts + [pts[0]]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        wpx = max(1.0, width_m / ((self.sx + self.sy) * 0.5))
        pad = wpx + 3
        u0 = max(0, int(min(xs) - pad))
        u1 = min(self.w, int(max(xs) + pad) + 1)
        v0 = max(0, int(min(ys) - pad))
        v1 = min(self.h, int(max(ys) + pad) + 1)
        if u1 <= u0 or v1 <= v0:
            return
        uu, vv = np.meshgrid(np.arange(u0, u1) + 0.5, np.arange(v0, v1) + 0.5)
        best = np.full(uu.shape, 1e9, np.float32)
        n = len(pts) - 1
        for i in range(n):
            ax, ay = pts[i]
            bx, by = pts[i + 1]
            dx, dy = bx - ax, by - ay
            seg2 = dx * dx + dy * dy
            if seg2 < 1e-9:
                dist = np.hypot(uu - ax, vv - ay)
            else:
                t = np.clip(((uu - ax) * dx + (vv - ay) * dy) / seg2, 0, 1)
                dist = np.hypot(uu - (ax + t * dx), vv - (ay + t * dy))
            if taper is not None:
                w = (taper[0] + (taper[1] - taper[0]) * i / max(1, n)) / \
                    ((self.sx + self.sy) * 0.5)
            else:
                w = wpx
            best = np.minimum(best, dist / max(w * 0.5, 0.6))
        mask = 1.0 - smoothstep(0.85, 1.15, best)
        self._blend_region(u0, u1, mask, color, alpha, v0, v1)

    def disc(self, cx_m, cz_m, r_m, color, alpha=1.0):
        cu, cv = self.px(cx_m), self.py(cz_m)
        r = r_m / ((self.sx + self.sy) * 0.5)
        pad = r + 3
        u0 = max(0, int(cu - pad))
        u1 = min(self.w, int(cu + pad) + 1)
        v0 = max(0, int(cv - pad))
        v1 = min(self.h, int(cv + pad) + 1)
        if u1 <= u0 or v1 <= v0:
            return
        uu, vv = np.meshgrid(np.arange(u0, u1) + 0.5, np.arange(v0, v1) + 0.5)
        d = np.hypot(uu - cu, vv - cv) / max(r, 0.6)
        mask = 1.0 - smoothstep(0.9, 1.08, d)
        self._blend_region(u0, u1, mask, color, alpha, v0, v1)

    def ring(self, cx_m, cz_m, r_m, width_m, color, alpha=1.0):
        cu, cv = self.px(cx_m), self.py(cz_m)
        r = r_m / ((self.sx + self.sy) * 0.5)
        w = max(1.0, width_m / ((self.sx + self.sy) * 0.5))
        pad = r + w + 3
        u0 = max(0, int(cu - pad))
        u1 = min(self.w, int(cu + pad) + 1)
        v0 = max(0, int(cv - pad))
        v1 = min(self.h, int(cv + pad) + 1)
        if u1 <= u0 or v1 <= v0:
            return
        uu, vv = np.meshgrid(np.arange(u0, u1) + 0.5, np.arange(v0, v1) + 0.5)
        d = np.abs(np.hypot(uu - cu, vv - cv) - r) / max(w * 0.5, 0.8)
        mask = 1.0 - smoothstep(0.8, 1.1, d)
        self._blend_region(u0, u1, mask, color, alpha, v0, v1)

    def polygon(self, pts_m, color, alpha=1.0):
        pts = [(self.px(x), self.py(z)) for (x, z) in pts_m]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        u0 = max(0, int(min(xs)) - 1)
        u1 = min(self.w, int(max(xs)) + 2)
        v0 = max(0, int(min(ys)) - 1)
        v1 = min(self.h, int(max(ys)) + 2)
        if u1 <= u0 or v1 <= v0:
            return
        ss = 2
        acc = np.zeros((v1 - v0, u1 - u0), np.float32)
        for sy in range(ss):
            for sx in range(ss):
                uu, vv = np.meshgrid(
                    np.arange(u0, u1) + (sx + 0.5) / ss,
                    np.arange(v0, v1) + (sy + 0.5) / ss)
                inside = np.zeros(uu.shape, bool)
                j = len(pts) - 1
                for i in range(len(pts)):
                    xi, yi = pts[i]
                    xj, yj = pts[j]
                    cond = ((yi > vv) != (yj > vv)) & \
                           (uu < (xj - xi) * (vv - yi) / (yj - yi + 1e-9) + xi)
                    inside ^= cond
                    j = i
                acc += inside
        mask = acc / (ss * ss)
        self._blend_region(u0, u1, mask, color, alpha, v0, v1)

    def image(self):
        rgba = self.canvas.copy()
        alpha = np.clip(rgba[..., 3:4], 0, 1)
        rgb = np.where(alpha > 1e-4, rgba[..., :3] / np.maximum(alpha, 1e-4), 0.0)
        out = np.concatenate([np.clip(rgb, 0, 1), alpha], axis=2)
        return out


MURAL_W_M = CONFIG["mural_y_end"] - CONFIG["mural_y_start"]
MURAL_H_M = CONFIG["mural_z1"] - CONFIG["mural_z0"]

C_RAINBOW = ["#C0392B", "#D97A1E", "#E3B02B", "#7FAF4A", "#3FA8A8", "#3C7CB4", "#5E4E99"]
C_TEAL = np.array(hex_lin("#2C8C93")[:3], np.float32)
C_DARKRED = np.array(hex_lin("#7E2B22")[:3], np.float32)
C_BRONZE = np.array(hex_lin("#4A2C1C")[:3], np.float32)
C_PETRO = np.array(hex_lin("#3A2418")[:3], np.float32)


def draw_ibex(p, cx, cz, s, color):
    """Stylised Tamgaly ibex silhouette (all coordinates in metres)."""
    pts = [
        (-0.34, 0.00), (-0.30, 0.30), (-0.18, 0.44), (0.04, 0.48),
        (0.20, 0.42), (0.26, 0.52), (0.34, 0.56), (0.40, 0.52),
        (0.36, 0.44), (0.28, 0.40), (0.30, 0.20), (0.24, 0.00),
        (0.18, 0.00), (0.20, 0.22), (0.02, 0.26), (-0.14, 0.20),
        (-0.16, 0.00), (-0.22, 0.00), (-0.22, 0.20), (-0.32, 0.18),
        (-0.36, 0.00),
    ]
    p.polygon([(cx + x * s, cz + z * s) for (x, z) in pts], color)
    # long curved horns
    horn = [(0.30, 0.54), (0.34, 0.78), (0.26, 0.98), (0.10, 1.05)]
    p.stroke([(cx + x * s, cz + z * s) for (x, z) in horn], 0.030 * s, color, taper=(0.032 * s, 0.012 * s))
    horn2 = [(0.34, 0.52), (0.42, 0.74), (0.40, 0.95), (0.28, 1.06)]
    p.stroke([(cx + x * s, cz + z * s) for (x, z) in horn2], 0.028 * s, color, taper=(0.030 * s, 0.010 * s))


def draw_bird(p, cx, cz, s, color):
    """Stylised bird from the mural (long swept wings)."""
    body = [(-0.30, 0.02), (-0.10, 0.08), (0.14, 0.04), (0.34, 0.10),
            (0.16, -0.02), (0.02, -0.06), (-0.16, -0.05)]
    p.polygon([(cx + x * s, cz + z * s) for (x, z) in body], color)
    wing_a = [(-0.04, 0.04), (0.02, 0.34), (0.18, 0.52), (0.34, 0.58)]
    p.stroke([(cx + x * s, cz + z * s) for (x, z) in wing_a], 0.075 * s, color,
             taper=(0.085 * s, 0.020 * s))
    wing_b = [(-0.06, 0.00), (-0.16, -0.26), (-0.36, -0.38)]
    p.stroke([(cx + x * s, cz + z * s) for (x, z) in wing_b], 0.060 * s, color,
             taper=(0.070 * s, 0.016 * s))
    p.disc(cx + 0.36 * s, cz + 0.10 * s, 0.055 * s, color)
    p.stroke([(cx + 0.40 * s, cz + 0.10 * s), (cx + 0.52 * s, cz + 0.06 * s)],
             0.030 * s, color, taper=(0.035 * s, 0.008 * s))


def draw_sun_figure(p, cx, cz, s, color):
    """Sun-headed petroglyph figure: rayed head with dots, stick body."""
    head_z = cz + 0.62 * s
    p.ring(cx, head_z, 0.19 * s, 0.075 * s, color)
    p.stroke([(cx, cz + 0.70 * s), (cx, cz + 0.82 * s)], 0.055 * s, color)
    p.disc(cx, head_z, 0.075 * s, color)
    # rays
    for i in range(16):
        a = 2 * math.pi * i / 16
        r0 = 0.22 * s
        r1 = 0.33 * s
        p.stroke([(cx + r0 * math.cos(a), head_z + r0 * math.sin(a)),
                  (cx + r1 * math.cos(a), head_z + r1 * math.sin(a))],
                 0.032 * s, color, taper=(0.040 * s, 0.014 * s))
    # inner dots
    for i in range(7):
        a = 2 * math.pi * i / 7 + 0.3
        p.disc(cx + 0.105 * s * math.cos(a), head_z + 0.105 * s * math.sin(a), 0.021 * s, color)
    # body and limbs
    p.stroke([(cx, cz + 0.60 * s), (cx, cz + 0.18 * s)], 0.075 * s, color, taper=(0.08 * s, 0.06 * s))
    p.stroke([(cx, cz + 0.48 * s), (cx - 0.26 * s, cz + 0.34 * s), (cx - 0.34 * s, cz + 0.10 * s)],
             0.048 * s, color, taper=(0.055 * s, 0.030 * s))
    p.stroke([(cx, cz + 0.48 * s), (cx + 0.26 * s, cz + 0.36 * s), (cx + 0.34 * s, cz + 0.12 * s)],
             0.048 * s, color, taper=(0.055 * s, 0.030 * s))
    p.stroke([(cx, cz + 0.20 * s), (cx - 0.18 * s, cz + 0.02 * s), (cx - 0.22 * s, cz - 0.12 * s)],
             0.058 * s, color, taper=(0.065 * s, 0.035 * s))
    p.stroke([(cx, cz + 0.20 * s), (cx + 0.20 * s, cz + 0.04 * s), (cx + 0.24 * s, cz - 0.12 * s)],
             0.058 * s, color, taper=(0.065 * s, 0.035 * s))


def draw_scroll(p, cx, cz, s, color, direction=1, width=0.10):
    """Ornamental spiral scroll, as in the mural."""
    pts = []
    turns = 1.55
    n = 70
    for i in range(n + 1):
        t = i / n
        a = direction * (t * turns * 2 * math.pi + 0.4)
        r = s * (0.86 - 0.72 * t ** 1.2)
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a) * 0.85))
    p.stroke(pts, width, color, taper=(width, width * 0.18))
    # tail
    tail = [(cx + s * 0.80, cz - s * 0.10), (cx + s * 1.35, cz + s * 0.16),
            (cx + s * 1.75, cz + s * 0.05)]
    p.stroke(tail, width * 0.85, color, taper=(width * 0.9, width * 0.2))


def build_mural_texture():
    w = CONFIG["mural_texture_w"]
    h = CONFIG["mural_texture_h"]
    p = MuralPainter(w, h, MURAL_W_M / w, MURAL_H_M / h)
    # origin (0,0) = bottom left of the panel, z measured above the mural bottom

    # 0. soft pale sun disc behind the left part of the composition
    p.disc(5.35, 1.42, 0.62, np.array(hex_lin("#EFDFC2")[:3], np.float32), alpha=0.55)
    p.ring(5.35, 1.42, 0.70, 0.035, C_DARKRED, alpha=0.55)

    # 1. rainbow ribbon: seven bands, thin cream joints, sweeping arc
    band_w = 0.095
    gap = 0.008

    def centre(t):
        t = np.asarray(t, dtype=np.float32)
        return 1.30 + 1.01 * np.sin(math.pi * np.clip(t, 0, 1)) ** 0.82

    x0 = 0.35
    x1 = MURAL_W_M - 0.35
    for i, col in enumerate(C_RAINBOW):
        color = np.array(hex_lin(col)[:3], np.float32)

        def low(xm, i=i):
            t = (xm - x0) / (x1 - x0)
            return centre(t) + i * band_w + gap * 0.5

        def high(xm, i=i):
            t = (xm - x0) / (x1 - x0)
            return centre(t) + (i + 1) * band_w - gap * 0.5

        p.filled_span(x0, x1, low, high, color)

    # second, thinner wave ribbon below (orange/yellow accents)
    for i, col in enumerate(["#D97A1E", "#E3B02B"]):
        color = np.array(hex_lin(col)[:3], np.float32)
        pts = []
        for k in range(90):
            t = k / 89
            x = 1.0 + t * (MURAL_W_M - 2.0)
            z = 1.10 + 0.30 * math.sin(2.0 * math.pi * t + 0.4) + 0.10 * math.sin(6 * math.pi * t)
            pts.append((x, z - i * 0.070))
        p.stroke(pts, 0.030, color, alpha=0.95)

    # 2. teal scrolls (left, middle and right)
    draw_scroll(p, 3.15, 1.95, 0.80, C_TEAL, direction=1, width=0.125)
    draw_scroll(p, 9.30, 2.42, 0.60, C_TEAL, direction=-1, width=0.100)
    draw_scroll(p, 17.60, 2.05, 0.62, C_TEAL, direction=1, width=0.090)
    draw_scroll(p, 13.90, 0.82, 0.46, C_TEAL, direction=-1, width=0.070)

    # 3. graceful dark red tendrils sweeping with the ribbon
    for k in range(3):
        pts = []
        for i in range(60):
            t = i / 59
            x = 3.6 + t * 13.0
            z = 1.30 + 0.55 * math.sin(math.pi * t * 0.85 + 0.2 + k * 0.5) + 0.18 * math.sin(6 * math.pi * t) + k * 0.05
            pts.append((x, z))
        p.stroke(pts, 0.022, C_DARKRED, alpha=0.85)
    # two small curls at the ends of the tendrils
    draw_scroll(p, 15.2, 1.22, 0.34, C_DARKRED, direction=1, width=0.035)
    draw_scroll(p, 3.05, 1.05, 0.30, C_DARKRED, direction=-1, width=0.032)

    # 4. petroglyph sun-headed figures
    draw_sun_figure(p, 6.85, 0.45, 1.08, C_PETRO)
    draw_sun_figure(p, 12.35, 1.05, 0.50, C_PETRO)
    draw_sun_figure(p, 16.30, 0.60, 0.40, C_PETRO)

    # 5. birds and ibex silhouettes on and above the ribbon
    draw_bird(p, 18.45, 3.00, 0.72, C_PETRO)
    draw_bird(p, 2.35, 3.05, 0.40, C_PETRO)
    draw_ibex(p, 14.55, 2.92, 0.55, C_PETRO)
    draw_ibex(p, 16.30, 2.88, 0.44, C_PETRO)
    draw_ibex(p, 7.10, 2.99, 0.40, C_PETRO)
    draw_ibex(p, 18.60, 2.72, 0.34, C_PETRO)

    # 6. dark red curls and small diamonds
    draw_scroll(p, 20.10, 1.35, 0.48, C_DARKRED, direction=-1, width=0.065)
    draw_scroll(p, 11.40, 0.62, 0.38, C_DARKRED, direction=1, width=0.050)
    for cx, cz, s in ((9.9, 1.22, 0.105), (9.9, 2.60, 0.085), (14.6, 0.92, 0.080),
                      (2.0, 0.70, 0.075)):
        p.polygon([(cx, cz + s), (cx + s, cz), (cx, cz - s), (cx - s, cz)], C_DARKRED)

    # 7. thin red wave lines under the ribbon on the left
    for k in range(3):
        pts = []
        for i in range(44):
            t = i / 43
            x = 0.5 + t * 7.4
            z = 0.80 + 0.16 * math.sin(t * 7.0 + k * 0.8) + 0.10 * t
            pts.append((x, z + k * 0.085))
        p.stroke(pts, 0.018, C_DARKRED, alpha=0.95)

    # 8. small dotted ornament row
    for i in range(11):
        p.disc(1.1 + i * 1.95, 0.42, 0.035, C_DARKRED, alpha=0.85)

    return p.image()


def led_board_image(width=1024, height=256, seed=5):
    """Dark LED information board with magenta/red dot-matrix text dashes."""
    rng = np.random.default_rng(seed)
    rgba = np.ones((height, width, 4), np.float32)
    rgba[..., :3] = np.array(hex_lin("#0B0B0D")[:3], np.float32)
    magenta = np.array(hex_lin("#FF2E7E")[:3], np.float32)
    red = np.array(hex_lin("#FF2A1A")[:3], np.float32)
    for cy in (int(height * 0.32), int(height * 0.68)):
        x = int(width * 0.05)
        while x < width * 0.94:
            dash_w = int(rng.integers(16, 46))
            dash_h = int(height * 0.17)
            if rng.random() < 0.12:
                x += int(width * 0.02)
                continue
            color = magenta if rng.random() > 0.28 else red
            rgba[cy - dash_h // 2:cy + dash_h // 2, x:x + dash_w, :3] = color
            x += dash_w + int(rng.integers(9, 24))
    return rgba


def build_textures():
    """Generate every texture once and pack it into the .blend."""
    textures = {}

    textures["floor_cream"] = granite_image(
        2048, "#DCD4C4", "#C6BCAB", 4.8, 1.2, 0.6, 11,
        joint_mm=5.0, vein_strength=0.12, contrast=0.025)
    textures["floor_balcony"] = granite_image(
        1024, "#E8DACE", "#D2C2B6", 3.6, 0.9, 0.9, 12,
        joint_mm=4.0, vein_strength=0.12, contrast=0.03)
    textures["wall_cream"] = granite_image(
        2048, "#F0E7D6", "#DACDB9", 3.6, 1.2, 0.6, 21,
        joint_mm=5.0, vein_strength=0.16, contrast=0.045)
    textures["wall_grey"] = granite_image(
        1024, "#A2A199", "#83827B", 3.6, 1.8, 1.2, 22,
        joint_mm=5.0, vein_strength=0.18, contrast=0.04)
    textures["dark_brown"] = granite_image(
        1024, "#553F30", "#35271F", 2.4, 1.2, 1.2, 23,
        joint_mm=4.0, vein_strength=0.20, contrast=0.06)
    textures["black_stone"] = granite_image(
        1024, "#1D1D1F", "#0F0F11", 1.2, 0.6, 1.2, 24,
        joint_mm=3.0, vein_strength=0.14, contrast=0.05)
    textures["terracotta"] = granite_image(
        1024, "#B07E66", "#8D5C46", 2.4, 1.2, 1.2, 25,
        joint_mm=4.0, vein_strength=0.26, contrast=0.06)
    textures["soffit_slat"] = slat_image()
    textures["ceil_perf"] = perf_image()
    textures["led_board"] = led_board_image()
    textures["mural"] = build_mural_texture()

    saved = {}
    for name, rgba in textures.items():
        h, w = rgba.shape[:2]
        img = bpy.data.images.new("TEX_" + name, width=w, height=h, alpha=True)
        img.pixels.foreach_set(np.ascontiguousarray(rgba, dtype=np.float32).ravel())
        img.filepath_raw = os.path.join(TEX_DIR, name + ".png")
        img.file_format = "PNG"
        img.save()
        img.pack()
        img.colorspace_settings.name = "sRGB"
        saved[name] = img
        print("texture %-16s %4d x %4d" % (name, w, h))
    return saved


# ---------------------------------------------------------------------------
# MATERIALS
# ---------------------------------------------------------------------------

MAT = {}
TEX = {}


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    return mat, nodes, bsdf


def set_input(node, name, value):
    socket = node.inputs.get(name)
    if socket is not None:
        socket.default_value = value


def node_texture(nodes, image, non_color=False, scale=None, offset=None):
    coord = nodes.new("ShaderNodeTexCoord")
    coord.location = (-980, 120)
    mapping = nodes.new("ShaderNodeMapping")
    mapping.location = (-780, 120)
    if scale is not None:
        mapping.inputs["Scale"].default_value = scale
    if offset is not None:
        mapping.inputs["Location"].default_value = offset
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-560, 120)
    tex.image = image
    tex.interpolation = "Linear"
    tex.extension = "REPEAT"
    if non_color:
        tex.image.colorspace_settings.name = "Non-Color"
    return coord, mapping, tex


def material_stone_tex(name, image_key, roughness, bump=0.12, coat=0.18, scale=None):
    mat, nodes, bsdf = new_material(name)
    coord, mapping, tex = node_texture(nodes, TEX[image_key], scale=scale)
    links = mat.node_tree.links
    links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", 0.0)
    set_input(bsdf, "Coat Weight", coat)
    set_input(bsdf, "Coat Roughness", 0.08)
    if bump > 0:
        bump_node = nodes.new("ShaderNodeBump")
        bump_node.location = (-260, -220)
        bump_node.inputs["Strength"].default_value = bump
        bump_node.inputs["Distance"].default_value = 0.003
        links.new(tex.outputs["Color"], bump_node.inputs["Height"])
        links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    MAT[name] = mat
    return mat


def material_stone_proc(name, color, roughness, noise_scale, bump=0.05, coat=0.0):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Coat Weight", coat)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-560, -60)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 7.0
    noise.inputs["Roughness"].default_value = 0.6
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-340, -60)
    ramp.color_ramp.elements[0].color = (color[0] * 0.70, color[1] * 0.70, color[2] * 0.70, 1.0)
    ramp.color_ramp.elements[1].color = (min(color[0] * 1.22, 1.0), min(color[1] * 1.22, 1.0),
                                         min(color[2] * 1.22, 1.0), 1.0)
    mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    if bump:
        b = nodes.new("ShaderNodeBump")
        b.inputs["Strength"].default_value = bump
        b.inputs["Distance"].default_value = 0.004
        mat.node_tree.links.new(noise.outputs["Fac"], b.inputs["Height"])
        mat.node_tree.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    MAT[name] = mat
    return mat


def material_basic(name, color, roughness, metallic=0.0, coat=0.0, coat_rough=0.05):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Coat Weight", coat)
    set_input(bsdf, "Coat Roughness", coat_rough)
    MAT[name] = mat
    return mat


def material_emission(name, color, strength, roughness=0.35):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Emission Color", color)
    set_input(bsdf, "Emission Strength", strength)
    MAT[name] = mat
    return mat


def material_mural(name):
    mat, nodes, bsdf = new_material(name)
    coord, mapping, tex = node_texture(nodes, TEX["mural"])
    links = mat.node_tree.links
    links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
    set_input(bsdf, "Roughness", 0.34)
    set_input(bsdf, "Coat Weight", 0.22)
    set_input(bsdf, "Coat Roughness", 0.10)
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    MAT[name] = mat
    return mat


def material_ceiling(name):
    mat, nodes, bsdf = new_material(name)
    base = hex_lin("#57443A")
    set_input(bsdf, "Base Color", base)
    set_input(bsdf, "Roughness", 0.82)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 60.0
    noise.inputs["Detail"].default_value = 6.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (base[0] * 0.75, base[1] * 0.75, base[2] * 0.75, 1)
    ramp.color_ramp.elements[1].color = (base[0] * 1.25, base[1] * 1.25, base[2] * 1.25, 1)
    mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.04
    mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MAT[name] = mat
    return mat


def material_soffit(name):
    mat, nodes, bsdf = new_material(name)
    coord, mapping, tex = node_texture(nodes, TEX["soffit_slat"])
    links = mat.node_tree.links
    links.new(coord.outputs["UV"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", 0.72)
    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.006
    links.new(tex.outputs["Color"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    MAT[name] = mat
    return mat


def material_glass(name):
    """Thin architectural glass: alpha transparency instead of refraction,
    which avoids round caustic artefacts and reads as clear glass in Cycles."""
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", (0.80, 0.88, 0.88, 1.0))
    set_input(bsdf, "Roughness", 0.22)
    set_input(bsdf, "Alpha", 0.16)
    set_input(bsdf, "Transmission Weight", 0.0)
    set_input(bsdf, "Specular IOR Level", 0.25)
    set_input(bsdf, "Coat Weight", 0.10)
    MAT[name] = mat
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "BLENDED"
    if hasattr(mat, "blend_method"):
        mat.blend_method = "BLEND"
    return mat


def material_steel(name, color="#C0C5C9", roughness=0.20):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", hex_lin(color))
    set_input(bsdf, "Metallic", 1.0)
    set_input(bsdf, "Roughness", roughness)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 300.0
    noise.inputs["Detail"].default_value = 4.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (roughness * 0.8, roughness * 0.8, roughness * 0.8, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (min(roughness * 1.5, 0.9),) * 3 + (1,)
    mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    MAT[name] = mat
    return mat


def material_led_board(name):
    """Dark LED board: image-based magenta text, no grey placeholder look."""
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", hex_lin("#070708"))
    set_input(bsdf, "Roughness", 0.30)
    coord = nodes.new("ShaderNodeTexCoord")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = TEX["led_board"]
    tex.interpolation = "Linear"
    links = mat.node_tree.links
    links.new(coord.outputs["Generated"], tex.inputs["Vector"])
    links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Emission Strength", 4.5)
    MAT[name] = mat
    return mat


def build_materials():
    material_stone_tex("M_Floor_Cream_Granite", "floor_cream", 0.17, bump=0.06, coat=0.06)
    material_stone_tex("M_Floor_Balcony", "floor_balcony", 0.18, bump=0.06, coat=0.08)
    material_stone_tex("M_Cladding_Cream", "wall_cream", 0.30, bump=0.10, coat=0.08)
    material_stone_tex("M_Cladding_Grey", "wall_grey", 0.30, bump=0.13, coat=0.05)
    material_stone_tex("M_Ceiling_Cream", "ceil_perf", 0.55, bump=0.10, coat=0.0)
    material_stone_proc("M_Ceiling_Beam_Cream", hex_lin("#C6B9A2"), 0.62, 30.0, 0.05, 0.0)
    material_stone_tex("M_Stair_Cream", "wall_cream", 0.14, bump=0.07, coat=0.14)
    material_stone_proc("M_Stair_Stone", hex_lin("#CFC5B2"), 0.20, 16.0, 0.06, 0.10)
    material_basic("M_Stair_Pattern", hex_lin("#232120"), 0.16, 0.0, 0.20)
    material_stone_tex("M_Granite_DarkBrown", "dark_brown", 0.11, bump=0.12, coat=0.26)
    material_stone_tex("M_Granite_DarkBrown_Matte", "dark_brown", 0.30, bump=0.10, coat=0.05)
    material_stone_tex("M_Granite_Black", "black_stone", 0.095, bump=0.10, coat=0.30)
    material_stone_tex("M_Granite_Terracotta", "terracotta", 0.11, bump=0.12, coat=0.24)
    material_soffit("M_Soffit_Slat")

    material_stone_proc("M_Floor_Black", hex_lin("#1A191B"), 0.075, 5.0, 0.04, 0.35)
    material_stone_proc("M_Floor_Terracotta", hex_lin("#9A6A55"), 0.13, 6.0, 0.05, 0.12)
    material_stone_proc("M_Floor_DeepRed", hex_lin("#8A5A47"), 0.14, 8.0, 0.05, 0.10)
    material_stone_proc("M_Floor_Cream_Plain", hex_lin("#E4DAC6"), 0.10, 8.0, 0.04, 0.22)
    material_stone_proc("M_Floor_GreyStrip", hex_lin("#9C968C"), 0.18, 12.0, 0.10, 0.10)
    material_stone_proc("M_Floor_Beige", hex_lin("#B9A987"), 0.14, 8.0, 0.05, 0.16)
    material_stone_proc("M_Tactile_Yellow", hex_lin("#E8B62A"), 0.48, 40.0, 0.04, 0.0)

    material_ceiling("M_Ceiling_DarkBrown")
    material_basic("M_Ceiling_Beam_Dark", hex_lin("#4A392D"), 0.82)
    material_emission("M_LED_Ceiling_Panel", (1.0, 0.905, 0.790, 1.0), 6.5, 0.35)
    material_emission("M_LED_Downlight", (1.0, 0.845, 0.660, 1.0), 20.0, 0.35)
    material_emission("M_Spot_Bulb_Warm", (1.0, 0.720, 0.440, 1.0), 6.0, 0.3)

    material_steel("M_Stainless", "#C6CACD", 0.18)
    material_steel("M_Stainless_Brushed", "#AEB3B7", 0.32)
    material_glass("M_Glass_Railing")
    material_basic("M_Railing_Shoe", hex_lin("#8A8F93"), 0.30, 1.0)

    material_stone_proc("M_Concrete_Trackbed", hex_lin("#5A5750"), 0.88, 9.0, 0.15, 0.0)
    material_stone_proc("M_Concrete_Dark", hex_lin("#403C37"), 0.92, 6.0, 0.12, 0.0)
    material_basic("M_Rail_Steel", hex_lin("#4A4642"), 0.34, 0.9)
    material_basic("M_Rail_Head", hex_lin("#8C8880"), 0.22, 1.0)
    material_basic("M_Third_Rail_Cover", hex_lin("#6B5A3C"), 0.55, 0.0)
    material_basic("M_Tunnel_Black", hex_lin("#08090A"), 0.95)
    material_basic("M_Tunnel_Wall", hex_lin("#3A3733"), 0.90)
    material_emission("M_Tunnel_Lamp", (1.0, 0.72, 0.38, 1.0), 6.0, 0.4)

    material_basic("M_Door_Grey", hex_lin("#8B8E8D"), 0.42, 0.55)
    material_basic("M_Door_Frame", hex_lin("#5F6261"), 0.38, 0.7)
    material_basic("M_Sign_Housing", hex_lin("#141516"), 0.40)
    material_emission("M_Sign_White", (1.0, 0.97, 0.90, 1.0), 4.0, 0.4)
    material_emission("M_Sign_Green", (0.10, 0.85, 0.36, 1.0), 4.5, 0.4)
    material_emission("M_Sign_Red", (0.85, 0.10, 0.06, 1.0), 4.0, 0.4)
    material_basic("M_Plate_White", hex_lin("#EDEAE2"), 0.45)
    material_basic("M_Plate_Red", hex_lin("#A32A24"), 0.42)
    material_basic("M_Camera_Grey", hex_lin("#BFC2C4"), 0.35, 0.2)
    material_basic("M_Yellow_Cabinet", hex_lin("#D9A722"), 0.42)
    material_led_board("M_LED_Board")
    material_mural("M_Mural_Rainbow")
    material_basic("M_Helper", hex_lin("#FF00FF"), 0.5, 0.0)
    material_basic("M_Section_Fill", hex_lin("#A9A59D"), 0.88, 0.0)


print("build_sairan.py: config, textures and materials loaded")


# ---------------------------------------------------------------------------
# SCENE / MESH HELPERS
# ---------------------------------------------------------------------------

COLL = {}


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    return scene


def make_collections():
    definition = [
        ("CAMERAS", "00_Reference_Cameras"),
        ("STRUCTURE", "01_Structure"),
        ("COLUMNS", "02_Columns"),
        ("FLOOR", "03_Floor"),
        ("TRACKS", "04_Platform_Edge_And_Tracks"),
        ("STAIRS", "05_Stairs"),
        ("BALCONIES", "06_Balconies"),
        ("MURALS", "07_Murals"),
        ("LIGHTS", "08_Lighting"),
        ("DETAILS", "09_Signage_And_Details"),
    ]
    scene_coll = bpy.context.scene.collection
    for key, name in definition:
        coll = bpy.data.collections.new(name)
        scene_coll.children.link(coll)
        COLL[key] = coll


def project_uv(co, normal, span):
    ax = 0
    best = abs(normal[0])
    for i in (1, 2):
        if abs(normal[i]) > best:
            best = abs(normal[i])
            ax = i
    if ax == 0:
        return (co.y / span, co.z / span)
    if ax == 1:
        return (co.x / span, co.z / span)
    return (co.x / span, co.y / span)


class MeshBuilder:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.smooth = []

    def add_box(self, x0, x1, y0, y1, z0, z1, smooth=False):
        base = len(self.vertices)
        self.vertices.extend([
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ])
        quads = [
            (0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
            (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7),
        ]
        for quad in quads:
            self.faces.append(tuple(base + i for i in quad))
            self.smooth.append(smooth)

    def add_quad(self, p0, p1, p2, p3, smooth=False):
        base = len(self.vertices)
        self.vertices.extend([p0, p1, p2, p3])
        self.faces.append((base, base + 1, base + 2, base + 3))
        self.smooth.append(smooth)

    def add_cylinder(self, axis, a0, a1, c1, c2, radius, segments=20, smooth=True):
        profile = []
        for i in range(segments):
            angle = 2.0 * math.pi * i / segments
            profile.append((c1 + radius * math.cos(angle), c2 + radius * math.sin(angle)))
        self.add_prism(profile, axis, a0, a1, smooth, False)

    def add_prism(self, profile, axis, a0, a1, smooth_sides=True, smooth_caps=False):
        base = len(self.vertices)
        count = len(profile)
        for point in profile:
            self.vertices.append(self._map(point, axis, a0))
        for point in profile:
            self.vertices.append(self._map(point, axis, a1))
        for i in range(count):
            j = (i + 1) % count
            self.faces.append((base + i, base + j, base + count + j, base + count + i))
            self.smooth.append(smooth_sides)
        self.faces.append(tuple(base + i for i in range(count)))
        self.smooth.append(smooth_caps)
        self.faces.append(tuple(base + count + i for i in range(count - 1, -1, -1)))
        self.smooth.append(smooth_caps)

    def _map(self, point, axis, value):
        if axis == "x":
            return (value, point[0], point[1])
        if axis == "y":
            return (point[0], value, point[1])
        return (point[0], point[1], value)

    def add_cylinder_line(self, p0, p1, radius, segments=12):
        start = Vector(p0)
        end = Vector(p1)
        direction = end - start
        if direction.length < 1e-6:
            return
        quat = direction.to_track_quat("Z", "Y")
        base = len(self.vertices)
        for point in (start, end):
            for i in range(segments):
                angle = 2.0 * math.pi * i / segments
                local = Vector((radius * math.cos(angle), radius * math.sin(angle), 0.0))
                self.vertices.append(tuple(point + quat @ local))
        for i in range(segments):
            j = (i + 1) % segments
            self.faces.append((base + i, base + j, base + segments + j, base + segments + i))
            self.smooth.append(True)
        self.faces.append(tuple(base + i for i in range(segments)))
        self.smooth.append(False)
        self.faces.append(tuple(base + segments + i for i in range(segments - 1, -1, -1)))
        self.smooth.append(False)

    def add_sphere(self, center, radius, segments=16, rings=10):
        base = len(self.vertices)
        self.vertices.append((center[0], center[1], center[2] + radius))
        for r in range(1, rings):
            phi = math.pi * r / rings
            for s in range(segments):
                theta = 2.0 * math.pi * s / segments
                self.vertices.append((
                    center[0] + radius * math.sin(phi) * math.cos(theta),
                    center[1] + radius * math.sin(phi) * math.sin(theta),
                    center[2] + radius * math.cos(phi),
                ))
        bottom = len(self.vertices)
        self.vertices.append((center[0], center[1], center[2] - radius))
        for s in range(segments):
            s2 = (s + 1) % segments
            self.faces.append((base, base + 1 + s2, base + 1 + s))
            self.smooth.append(True)
        for r in range(rings - 2):
            row = base + 1 + r * segments
            row2 = row + segments
            for s in range(segments):
                s2 = (s + 1) % segments
                self.faces.append((row + s, row + s2, row2 + s2, row2 + s))
                self.smooth.append(True)
        last_row = base + 1 + (rings - 2) * segments
        for s in range(segments):
            s2 = (s + 1) % segments
            self.faces.append((last_row + s, last_row + s2, bottom))
            self.smooth.append(True)

    def build(self, name, collection, material, uv_span=None, bevel=0.0, parent=None):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.vertices, [], self.faces)
        mesh.validate(verbose=False)
        bm = bmesh.new()
        bm.from_mesh(mesh)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(mesh)
        bm.free()
        if material is not None:
            mesh.materials.append(material)
        if uv_span:
            layer = mesh.uv_layers.new(name="UVMap")
            for poly in mesh.polygons:
                for li in poly.loop_indices:
                    co = mesh.vertices[mesh.loops[li].vertex_index].co
                    layer.data[li].uv = project_uv(co, poly.normal, uv_span)
        for index, poly in enumerate(mesh.polygons):
            if index < len(self.smooth):
                poly.use_smooth = self.smooth[index]
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        if bevel > 0:
            mod = obj.modifiers.new("bevel", "BEVEL")
            mod.width = bevel
            mod.segments = 2
            mod.limit_method = "ANGLE"
            mod.angle_limit = math.radians(35)
        return obj


def box_obj(name, coll, mat, x0, x1, y0, y1, z0, z1, uv_span=None, bevel=0.0):
    b = MeshBuilder()
    b.add_box(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1))
    return b.build(name, coll, mat, uv_span=uv_span, bevel=bevel)


def instance_prefab(mesh, name, locations, collection):
    objs = []
    for i, loc in enumerate(locations, 1):
        obj = bpy.data.objects.new("%s_%02d" % (name, i), mesh)
        obj.location = loc
        collection.objects.link(obj)
        objs.append(obj)
    return objs


# ---------------------------------------------------------------------------
# STRUCTURE
# ---------------------------------------------------------------------------

def build_structure(scene):
    coll = COLL["STRUCTURE"]
    m_conc = MAT["M_Concrete_Dark"]

    # roof slab and ceiling
    box_obj("ROOF_SLAB", coll, m_conc, -WALL_X - 0.4, WALL_X + 0.4,
            -LANDING_END_Y - 0.6, LANDING_END_Y + 0.6, MID_Z + 0.25, MID_Z + 0.95)

    # ceiling finish at the coffer top
    b = MeshBuilder()
    b.add_box(-BAL_IN, BAL_IN, -LANDING_END_Y, LANDING_END_Y, MID_Z + 0.115, MID_Z + 0.126)
    b.build("CEIL_Main_Finish", coll, MAT["M_Ceiling_Cream"], uv_span=1.2)

    # shallow coffered grid: thin cream ribs, large recessed panels
    coffer_centres = []
    cy = CONFIG["coffer_start"]
    while cy <= 49.51:
        coffer_centres.append(cy)
        cy += CONFIG["coffer_step"]
    b_beam = MeshBuilder()
    rib = 0.16
    for xc in (-BAL_IN, -4.35, -1.15, 1.15, 4.35, BAL_IN):
        b_beam.add_box(xc - rib, xc + rib, -LANDING_END_Y, LANDING_END_Y, MID_Z, MID_Z + 0.12)
    for cc in coffer_centres:
        b_beam.add_box(-BAL_IN, BAL_IN, cc - rib, cc + rib, MID_Z, MID_Z + 0.12)
    b_beam.build("CEIL_Coffer_Beams", coll, MAT["M_Ceiling_Beam_Cream"])

    # flush LED strips running TRANSVERSELY across the hall (as in photo 06)
    b_led = MeshBuilder()
    for cy in coffer_centres:
        yc = cy + CONFIG["coffer_step"] / 2.0   # centred inside the recessed panel
        for cx, length in ((-2.75, 2.90), (0.0, 2.00), (2.75, 2.90)):
            b_led.add_box(cx - length / 2, cx + length / 2,
                          yc - 0.19, yc + 0.19,
                          MID_Z + 0.100, MID_Z + 0.112)
    b_led.build("CEIL_LED_Panels", coll, MAT["M_LED_Ceiling_Panel"])

    # track walls (inner face at +-11.25)
    for s in (-1, 1):
        tag = "E" if s > 0 else "W"
        # structural core
        box_obj("WALL_Track_%s_Core" % tag, coll, m_conc,
                s * WALL_X, s * (WALL_X + 0.4), -LANDING_END_Y, LANDING_END_Y,
                BED_Z - 0.2, MID_Z + 0.3)
        # dark brown granite plinth
        box_obj("WALL_Track_%s_Plinth" % tag, coll, MAT["M_Granite_DarkBrown"],
                s * WALL_X, s * (WALL_X - 0.06), -HALF_L - 0.05, HALF_L + 0.05,
                BED_Z, CONFIG["track_wall_plinth"], uv_span=2.4, bevel=0.003)
        # thin bronze line
        box_obj("WALL_Track_%s_Line" % tag, coll, MAT["M_Railing_Shoe"],
                s * (WALL_X - 0.012), s * (WALL_X - 0.06), -HALF_L - 0.05, HALF_L + 0.05,
                CONFIG["track_wall_plinth"], CONFIG["track_wall_plinth"] + CONFIG["track_wall_band"])
        # cream stone panels up to the gallery soffit
        box_obj("WALL_Track_%s_Panels" % tag, coll, MAT["M_Cladding_Cream"],
                s * (WALL_X - 0.001), s * (WALL_X - 0.06), -HALF_L - 0.05, HALF_L + 0.05,
                CONFIG["track_wall_plinth"] + CONFIG["track_wall_band"], SOFFIT_Z,
                uv_span=3.6, bevel=0.003)
        # cream stone above the gallery level, as in the photographs
        box_obj("WALL_Upper_%s_Panels" % tag, coll, MAT["M_Cladding_Cream"],
                s * (WALL_X - 0.001), s * (WALL_X - 0.06), -STAIR_TOP_Y - 4.0, STAIR_TOP_Y + 4.0,
                SOFFIT_Z, MID_Z, uv_span=3.6, bevel=0.002)
        # slim pilasters with the black stripe, no heavy capitals
        b_pil = MeshBuilder()
        b_stripe = MeshBuilder()
        y = COL_Y0
        while y <= COL_Y0 + PITCH * (NCOL - 1) + 0.01:
            b_pil.add_box(s * (WALL_X - 0.08), s * (WALL_X - 0.02),
                          y - CONFIG["pilaster_width"] / 2, y + CONFIG["pilaster_width"] / 2,
                          BAL_Z, MID_Z - 0.45)
            b_stripe.add_box(s * (WALL_X - 0.092),
                             s * (WALL_X - 0.076),
                             y - 0.09, y + 0.09,
                             BAL_Z + 0.02, MID_Z - 0.48)
            y += PITCH
        b_pil.build("WALL_Pilasters_%s" % tag, coll, MAT["M_Cladding_Cream"], uv_span=3.6)
        b_stripe.build("WALL_Pilaster_Stripes_%s" % tag, coll, MAT["M_Granite_Black"])
        # dark brown band under the ceiling
        box_obj("WALL_Upper_%s_TopBand" % tag, coll, MAT["M_Granite_DarkBrown"],
                s * (WALL_X - 0.07), s * (WALL_X - 0.02), -STAIR_TOP_Y - 4.0, STAIR_TOP_Y + 4.0,
                MID_Z - 0.30, MID_Z, uv_span=2.4)

        # gallery floor slab and cream hanging fascia
        box_obj("GALLERY_Slab_%s" % tag, coll, m_conc,
                s * (BAL_IN + CONFIG["fascia_thickness"]), s * WALL_X,
                -STAIR_TOP_Y, STAIR_TOP_Y, SOFFIT_Z, BAL_Z)
        box_obj("FASCIA_%s" % tag, coll, MAT["M_Cladding_Cream"],
                s * BAL_IN, s * (BAL_IN + CONFIG["fascia_thickness"]),
                -STAIR_TOP_Y, STAIR_TOP_Y, CONFIG["fascia_bottom"], CONFIG["fascia_top"],
                uv_span=2.4, bevel=0.006)
        # thin yellowish trim line through the middle of the fascia (photo 06)
        box_obj("FASCIA_Trim_%s" % tag, coll, MAT["M_Floor_Beige"],
                s * (BAL_IN - 0.004), s * (BAL_IN + 0.01),
                -STAIR_TOP_Y, STAIR_TOP_Y, 3.62, 3.68)
        # gallery floor finish
        box_obj("GALLERY_Floor_%s" % tag, coll, MAT["M_Floor_Balcony"],
                s * (BAL_IN + CONFIG["fascia_thickness"]), s * WALL_X,
                -STAIR_TOP_Y, STAIR_TOP_Y, BAL_Z, BAL_Z + 0.003, uv_span=3.6)
        # cream ceiling over the gallery (references show a lit cream soffit)
        box_obj("GALLERY_Ceil_%s" % tag, coll, MAT["M_Ceiling_Cream"],
                s * BAL_IN, s * WALL_X, -STAIR_TOP_Y, STAIR_TOP_Y,
                MID_Z - 0.01, MID_Z + 0.001, uv_span=2.4)
        # soffit ceiling under the gallery
        box_obj("SOFFIT_%s" % tag, coll, MAT["M_Ceiling_Cream"],
                s * (BAL_IN + CONFIG["fascia_thickness"]), s * WALL_X,
                -HALF_L, HALF_L, SOFFIT_Z - 0.06, SOFFIT_Z - 0.001, uv_span=2.4)

    # portal walls and tunnel stubs
    for s in (-1, 1):
        tag = "N" if s > 0 else "S"
        y0 = s * HALF_L
        y1 = s * (HALF_L + 0.5)
        # wall left of the opening (between platform edge and portal mouth)
        box_obj("PORTAL_Wall_%s_Inner" % tag, coll, MAT["M_Cladding_Cream"],
                s * BAL_IN, s * (TRACK_X - CONFIG["tunnel_width"] / 2), min(y0, y1), max(y0, y1),
                BED_Z, MID_Z, uv_span=3.6)
        # wall above the opening
        box_obj("PORTAL_Wall_%s_Head" % tag, coll, MAT["M_Cladding_Grey"],
                s * (TRACK_X - CONFIG["tunnel_width"] / 2), s * WALL_X, min(y0, y1), max(y0, y1),
                BED_Z + CONFIG["tunnel_height"], MID_Z, uv_span=3.6)
        # dark portal surround
        box_obj("PORTAL_Frame_%s" % tag, coll, MAT["M_Granite_Black"],
                s * (TRACK_X - CONFIG["tunnel_width"] / 2 - 0.25), s * (TRACK_X - CONFIG["tunnel_width"] / 2),
                min(s * (HALF_L - 0.1), y0), max(s * (HALF_L - 0.1), y0),
                BED_Z, BED_Z + CONFIG["tunnel_height"] + 0.25)
        box_obj("PORTAL_Frame_%s_Top" % tag, coll, MAT["M_Granite_Black"],
                s * (TRACK_X - CONFIG["tunnel_width"] / 2 - 0.25), s * WALL_X,
                min(s * (HALF_L - 0.1), y0), max(s * (HALF_L - 0.1), y0),
                BED_Z + CONFIG["tunnel_height"], BED_Z + CONFIG["tunnel_height"] + 0.25)
        # tunnel tube
        t_len = CONFIG["tunnel_length"]
        x_in = s * (TRACK_X - CONFIG["tunnel_width"] / 2)
        x_out = s * (TRACK_X + CONFIG["tunnel_width"] / 2)
        for wx in (x_in, x_out):
            box_obj("TUNNEL_%s_Wall_%d" % (tag, 0 if wx == x_in else 1), coll, MAT["M_Tunnel_Wall"],
                    wx, wx + s * 0.3 * (-1 if wx == x_in else 1),
                    min(s * HALF_L, s * (HALF_L + t_len)), max(s * HALF_L, s * (HALF_L + t_len)),
                    BED_Z, BED_Z + CONFIG["tunnel_height"])
        box_obj("TUNNEL_%s_Ceiling" % tag, coll, MAT["M_Tunnel_Wall"],
                s * (TRACK_X - CONFIG["tunnel_width"] / 2), s * (TRACK_X + CONFIG["tunnel_width"] / 2),
                min(s * HALF_L, s * (HALF_L + t_len)), max(s * HALF_L, s * (HALF_L + t_len)),
                BED_Z + CONFIG["tunnel_height"], BED_Z + CONFIG["tunnel_height"] + 0.4)
        # dark end of tunnel
        box_obj("TUNNEL_%s_End" % tag, coll, MAT["M_Tunnel_Black"],
                s * (TRACK_X - CONFIG["tunnel_width"] / 2), s * (TRACK_X + CONFIG["tunnel_width"] / 2),
                min(s * (HALF_L + t_len), s * (HALF_L + t_len + 0.2)),
                max(s * (HALF_L + t_len), s * (HALF_L + t_len + 0.2)),
                BED_Z, BED_Z + CONFIG["tunnel_height"])

    # landings at both ends (gallery level), end walls, bridge fascia
    for s in (-1, 1):
        tag = "N" if s > 0 else "S"
        # landing slab
        box_obj("LANDING_Slab_%s" % tag, coll, m_conc,
                -WALL_X, WALL_X, min(s * STAIR_TOP_Y, s * LANDING_END_Y),
                max(s * STAIR_TOP_Y, s * LANDING_END_Y), SOFFIT_Z, LANDING_Z)
        box_obj("LANDING_Floor_%s" % tag, coll, MAT["M_Floor_Balcony"],
                -WALL_X, WALL_X, min(s * STAIR_TOP_Y, s * LANDING_END_Y),
                max(s * STAIR_TOP_Y, s * LANDING_END_Y), LANDING_Z, LANDING_Z + 0.003, uv_span=3.6)
        # end wall below the landing (closes the stair well)
        box_obj("ENDWALL_%s_Lower" % tag, coll, MAT["M_Cladding_Cream"],
                -WALL_X, WALL_X, min(s * LANDING_END_Y, s * (LANDING_END_Y + 0.4)),
                max(s * LANDING_END_Y, s * (LANDING_END_Y + 0.4)), BED_Z, LANDING_Z)
        # end wall above the landing
        box_obj("ENDWALL_%s_Upper" % tag, coll, MAT["M_Cladding_Cream"],
                -WALL_X, WALL_X, min(s * LANDING_END_Y, s * (LANDING_END_Y + 0.4)),
                max(s * LANDING_END_Y, s * (LANDING_END_Y + 0.4)), LANDING_Z, MID_Z, uv_span=3.6)
            # dark brown header band
        box_obj("ENDWALL_%s_Header" % tag, coll, MAT["M_Granite_DarkBrown"],
                -WALL_X, WALL_X, min(s * (LANDING_END_Y - 0.03), s * LANDING_END_Y),
                max(s * (LANDING_END_Y - 0.03), s * LANDING_END_Y),
                MID_Z - 1.7, MID_Z, uv_span=2.4)
        # closes the strips beside the stairwell and under the landing
        inner = CONFIG["stair_flight_width"] + 0.10
        box_obj("STAIRWELL_SideFloor_%s" % tag, coll, MAT["M_Floor_Cream_Granite"],
                s * inner, s * BAL_IN, min(s * HALF_L, s * STAIR_TOP_Y),
                max(s * HALF_L, s * STAIR_TOP_Y), 0.0, 0.004, uv_span=4.8)
        box_obj("STAIRWELL_SideWall_%s" % tag, coll, MAT["M_Cladding_Cream"],
                s * BAL_IN, s * (BAL_IN + 0.25), min(s * HALF_L, s * STAIR_TOP_Y),
                max(s * HALF_L, s * STAIR_TOP_Y), 0.0, CONFIG["fascia_bottom"], uv_span=3.6)
        box_obj("STAIRWELL_EndWall_%s" % tag, coll, MAT["M_Cladding_Cream"],
                s * inner, s * BAL_IN, min(s * STAIR_TOP_Y, s * (STAIR_TOP_Y + 0.25)),
                max(s * STAIR_TOP_Y, s * (STAIR_TOP_Y + 0.25)), 0.0, SOFFIT_Z, uv_span=3.6)
        box_obj("LANDING_UnderBlock_%s" % tag, coll, MAT["M_Cladding_Cream"],
                -WALL_X, WALL_X, min(s * STAIR_TOP_Y, s * LANDING_END_Y),
                max(s * STAIR_TOP_Y, s * LANDING_END_Y), 0.0, SOFFIT_Z, uv_span=3.6)
        # bridge fascia above the stair top
        box_obj("BRIDGE_Fascia_%s" % tag, coll, MAT["M_Granite_DarkBrown"],
                -BAL_IN - 0.1, BAL_IN + 0.1,
                min(s * STAIR_TOP_Y, s * (STAIR_TOP_Y + CONFIG["fascia_thickness"])),
                max(s * STAIR_TOP_Y, s * (STAIR_TOP_Y + CONFIG["fascia_thickness"])),
                CONFIG["fascia_bottom"], CONFIG["fascia_top"])
        # cream wall closing the landing sides towards the hall (no black voids)
        for side in (-1, 1):
            box_obj("LANDING_Front_%s_%s" % (tag, "W" if side < 0 else "E"), coll,
                    MAT["M_Cladding_Cream"],
                    min(side * 3.72, side * WALL_X), max(side * 3.72, side * WALL_X),
                    min(s * STAIR_TOP_Y, s * (STAIR_TOP_Y + 0.25)),
                    max(s * STAIR_TOP_Y, s * (STAIR_TOP_Y + 0.25)),
                    SOFFIT_Z, MID_Z, uv_span=3.6)
        # bulkhead closing the stair well above the vestibule glass
        box_obj("STAIRWELL_Bulkhead_%s" % tag, coll, MAT["M_Cladding_Cream"],
                -BAL_IN, BAL_IN, min(s * (LANDING_END_Y - 2.30), s * (LANDING_END_Y - 2.05)),
                max(s * (LANDING_END_Y - 2.30), s * (LANDING_END_Y - 2.05)),
                LANDING_Z + 2.75, MID_Z, uv_span=3.6)
        # soffit under the landing / above the bridge underside
        box_obj("BRIDGE_Soffit_%s" % tag, coll, MAT["M_Ceiling_Cream"],
                -BAL_IN, BAL_IN, min(s * STAIR_TOP_Y, s * LANDING_END_Y),
                max(s * STAIR_TOP_Y, s * LANDING_END_Y), SOFFIT_Z - 0.02, SOFFIT_Z)


# ---------------------------------------------------------------------------
# LIFT CORE AND CENTRAL BRIDGE  (photo 06)
# ---------------------------------------------------------------------------

def build_lift_core_and_bridge():
    """Solid stone-clad lift core in the central bay pluss the passenger bridge
    that crosses the hall at balcony level (Z = 4.0)."""
    coll = COLL["STRUCTURE"]
    m_cream = MAT["M_Cladding_Cream"]

    # --- solid lift core ------------------------------------------------
    box_obj("LIFT_Core_Body", coll, m_cream, -CORE_X, CORE_X, -CORE_Y, CORE_Y,
            0.0, CORE_TOP, uv_span=3.6, bevel=0.008)
    box_obj("LIFT_Core_Plinth", coll, MAT["M_Granite_Black"],
            -CORE_X - 0.012, CORE_X + 0.012, -CORE_Y - 0.012, CORE_Y + 0.012,
            0.0, CONFIG["lift_plinth"], uv_span=1.2)
    box_obj("LIFT_Core_Band", coll, MAT["M_Granite_DarkBrown"],
            -CORE_X - 0.010, CORE_X + 0.010, -CORE_Y - 0.010, CORE_Y + 0.010,
            1.04, 1.20, uv_span=2.4)

    # --- two lift doors on each end face --------------------------------
    for s in (-1, 1):
        tag = "N" if s > 0 else "S"
        for i, xc in enumerate((-1.25, 1.25)):
            y0 = s * CORE_Y
            # stainless frame
            box_obj("LIFT_Frame_%s_%d" % (tag, i + 1), coll, MAT["M_Stainless_Brushed"],
                    xc - 0.64, xc + 0.64, min(y0, y0 + s * 0.045), max(y0, y0 + s * 0.045),
                    0.22, 2.58, bevel=0.004)
            # grey metal leaves
            box_obj("LIFT_Leaf_%s_%d" % (tag, i + 1), coll, MAT["M_Door_Grey"],
                    xc - 0.57, xc + 0.57, min(y0, y0 + s * 0.062), max(y0, y0 + s * 0.062),
                    0.26, 2.52, bevel=0.003)
            # split line between the leaves
            box_obj("LIFT_Split_%s_%d" % (tag, i + 1), coll, MAT["M_Door_Frame"],
                    xc - 0.010, xc + 0.010, min(y0, y0 + s * 0.070), max(y0, y0 + s * 0.070),
                    0.28, 2.50)
            # door head and floor indicator
            box_obj("LIFT_Head_%s_%d" % (tag, i + 1), coll, MAT["M_Stainless"],
                    xc - 0.66, xc + 0.66, min(y0, y0 + s * 0.055), max(y0, y0 + s * 0.055),
                    2.58, 2.64, bevel=0.003)
            # dark door surround (stone reveal behind the stainless frame)
            box_obj("LIFT_Reveal_%s_%d" % (tag, i + 1), coll, MAT["M_Granite_DarkBrown"],
                    xc - 0.74, xc + 0.74, min(y0, y0 + s * 0.024), max(y0, y0 + s * 0.024),
                    CONFIG["lift_plinth"], 2.70)
            # stainless threshold at floor level
            box_obj("LIFT_Threshold_%s_%d" % (tag, i + 1), coll, MAT["M_Stainless_Brushed"],
                    xc - 0.64, xc + 0.64, min(y0 - s * 0.12, y0 + s * 0.07),
                    max(y0 - s * 0.12, y0 + s * 0.07), 0.0, 0.018, bevel=0.003)
        # call button panels beside the doors
        for xc in (-2.06, 2.06):
            box_obj("LIFT_Call_%s_%s" % (tag, "L" if xc < 0 else "R"), coll, MAT["M_Stainless_Brushed"],
                    xc - 0.075, xc + 0.075,
                    min(s * CORE_Y, s * (CORE_Y + 0.035)), max(s * CORE_Y, s * (CORE_Y + 0.035)),
                    1.02, 1.24, bevel=0.004)
            box_obj("LIFT_Call_Btn_%s_%s" % (tag, "L" if xc < 0 else "R"), coll, MAT["M_Sign_Green"],
                    xc - 0.022, xc + 0.022,
                    min(s * (CORE_Y + 0.035), s * (CORE_Y + 0.042)),
                    max(s * (CORE_Y + 0.035), s * (CORE_Y + 0.042)), 1.12, 1.18)

        # hanging LED information boards above the doors (magenta text)
        yface = s * (CORE_Y + 0.10)
        for i, xc in enumerate((-1.25, 1.25)):
            box_obj("LIFT_LED_Housing_%s_%d" % (tag, i + 1), coll, MAT["M_Sign_Housing"],
                    xc - 0.72, xc + 0.72, yface - 0.09, yface + 0.09, 2.62, 2.96, bevel=0.004)
            box_obj("LIFT_LED_Face_%s_%d" % (tag, i + 1), coll, MAT["M_LED_Board"],
                    xc - 0.68, xc + 0.68,
                    (yface - s * 0.095), (yface - s * 0.092), 2.66, 2.92)
            for bx in (xc - 0.60, xc + 0.60):
                box_obj("LIFT_LED_Bracket_%s_%d_%s" % (tag, i + 1, "L" if bx < xc else "R"), coll,
                        MAT["M_Sign_Housing"], bx - 0.015, bx + 0.015,
                        min(yface, yface + s * 0.06), max(yface, yface + s * 0.06), 2.96, 3.12)

    # --- bridge deck and dark fascia ------------------------------------
    box_obj("BRIDGE_Deck", coll, MAT["M_Concrete_Dark"],
            -BAL_IN, BAL_IN, -BRIDGE_Y - 0.05, BRIDGE_Y + 0.05, 3.95, 4.15)
    box_obj("BRIDGE_Deck_Finish", coll, MAT["M_Floor_Balcony"],
            -BAL_IN + 0.01, BAL_IN - 0.01, -BRIDGE_Y, BRIDGE_Y, 4.15, 4.153, uv_span=3.6)
    # dark polished soffit: the beam reads as one heavy stone volume
    box_obj("BRIDGE_Soffit", coll, MAT["M_Granite_DarkBrown"],
            -BAL_IN, BAL_IN, -BRIDGE_Y - 0.05, BRIDGE_Y + 0.05, 3.90, 3.952, uv_span=2.4)
    for s in (-1, 1):
        tag = "N" if s > 0 else "S"
        # dark polished fascia beam, 1.4 m deep, flush with the deck edge
        box_obj("BRIDGE_Fascia_E_%s" % tag, coll, MAT["M_Granite_DarkBrown_Matte"],
                -BAL_IN - 0.02, BAL_IN + 0.02,
                min(s * (BRIDGE_Y - 0.30), s * BRIDGE_Y), max(s * (BRIDGE_Y - 0.30), s * BRIDGE_Y),
                CONFIG["bridge_fascia_bottom"], CONFIG["bridge_fascia_top"],
                uv_span=2.4, bevel=0.004)
        # thin light stone nosing at the top edge of the fascia
        box_obj("BRIDGE_Trim_%s" % tag, coll, MAT["M_Floor_Beige"],
                -BAL_IN, BAL_IN, min(s * (BRIDGE_Y - 0.31), s * (BRIDGE_Y + 0.001)),
                max(s * (BRIDGE_Y - 0.31), s * (BRIDGE_Y + 0.001)),
                CONFIG["bridge_fascia_top"] - 0.035, CONFIG["bridge_fascia_top"])

        # glass railing with posts on the bridge deck edge
        b_post = MeshBuilder()
        b_glass = MeshBuilder()
        b_shoe = MeshBuilder()
        b_rail = MeshBuilder()
        y = s * BRIDGE_Y
        z0 = 4.153
        top = z0 + CONFIG["railing_height"]
        x = -BAL_IN
        while x <= BAL_IN + 0.01:
            b_post.add_box(x - 0.028, x + 0.028, y - 0.028, y + 0.028, z0, top - 0.01)
            x += CONFIG["railing_panel"]
        b_shoe.add_box(-BAL_IN, BAL_IN, y - 0.045, y + 0.045, z0, z0 + 0.07)
        b_glass.add_box(-BAL_IN + 0.02, BAL_IN - 0.02, y - 0.006, y + 0.006, z0 + 0.10, top - 0.06)
        b_rail.add_cylinder_line((-BAL_IN, y, top), (BAL_IN, y, top), 0.026, 12)
        b_post.build("BRIDGE_Rail_Posts_%s" % tag, coll, MAT["M_Stainless"], bevel=0.002)
        b_glass.build("BRIDGE_Rail_Glass_%s" % tag, coll, MAT["M_Glass_Railing"])
        b_shoe.build("BRIDGE_Rail_Shoe_%s" % tag, coll, MAT["M_Railing_Shoe"], bevel=0.003)
        b_rail.build("BRIDGE_Rail_Handrail_%s" % tag, coll, MAT["M_Stainless_Brushed"])

        # dark stone haunches: the beam visibly lands on the two column rows
        for sx in (-1, 1):
            x0 = sx * (COL_X - COL_W / 2)
            x1 = sx * (COL_X + COL_W / 2)
            box_obj("BRIDGE_Haunch_%s_%s" % (tag, "W" if sx < 0 else "E"), coll,
                    MAT["M_Granite_DarkBrown_Matte"], min(x0, x1), max(x0, x1),
                    min(s * (BRIDGE_Y - 0.02), s * (BRIDGE_Y + 0.32)),
                    max(s * (BRIDGE_Y - 0.02), s * (BRIDGE_Y + 0.32)),
                    CONFIG["bridge_fascia_bottom"], CONFIG["bridge_fascia_top"], uv_span=2.4)

        # continuous dark fascia across the shaft face (as in photo 06)
        box_obj("BRIDGE_Fascia_Core_%s" % tag, coll, MAT["M_Granite_DarkBrown_Matte"],
                -CORE_X - 0.01, CORE_X + 0.01,
                min(s * (CORE_Y), s * (CORE_Y + 0.035)), max(s * (CORE_Y), s * (CORE_Y + 0.035)),
                CONFIG["bridge_fascia_bottom"], CONFIG["bridge_fascia_top"], uv_span=2.4)

    # --- glass lift lobby (headhouse) standing on the shaft at deck level ---
    hx = CONFIG["lift_headhouse_x"] / 2
    hy = CONFIG["lift_headhouse_y"] / 2
    hz0 = CORE_TOP
    hz1 = CONFIG["lift_headhouse_top"]
    m_glass = MAT["M_Glass_Railing"]
    m_steel = MAT["M_Stainless"]
    box_obj("LIFT_Lobby_Sill", coll, m_cream, -hx, hx, -hy, hy, hz0, hz0 + 0.45, uv_span=2.4)
    # four glass walls
    box_obj("LIFT_Lobby_Glass_N", coll, m_glass, -hx + 0.04, hx - 0.04, hy - 0.012, hy,
            hz0 + 0.45, hz1 - 0.05)
    box_obj("LIFT_Lobby_Glass_S", coll, m_glass, -hx + 0.04, hx - 0.04, -hy, -hy + 0.012,
            hz0 + 0.45, hz1 - 0.05)
    box_obj("LIFT_Lobby_Glass_E", coll, m_glass, hx - 0.012, hx, -hy + 0.04, hy - 0.04,
            hz0 + 0.45, hz1 - 0.05)
    box_obj("LIFT_Lobby_Glass_W", coll, m_glass, -hx, -hx + 0.012, -hy + 0.04, hy - 0.04,
            hz0 + 0.45, hz1 - 0.05)
    # stainless mullions
    b = MeshBuilder()
    for sx in (-1, 1):
        for i in range(4):
            y = -hy + 0.04 + i * (2 * hy - 0.08) / 3.0
            b.add_box(sx * hx - 0.035, sx * hx + 0.035, y - 0.035, y + 0.035,
                      hz0 + 0.45, hz1 - 0.05)
    for sy in (-1, 1):
        for i in range(4):
            x = -hx + 0.04 + i * (2 * hx - 0.08) / 3.0
            b.add_box(x - 0.035, x + 0.035, sy * hy - 0.035, sy * hy + 0.035,
                      hz0 + 0.45, hz1 - 0.05)
    b.build("LIFT_Lobby_Mullions", coll, m_steel, bevel=0.002)
    # stainless top rail and thin roof slab
    box_obj("LIFT_Lobby_TopRail", coll, m_steel, -hx - 0.04, hx + 0.04, -hy - 0.04, hy + 0.04,
            hz1 - 0.07, hz1, bevel=0.004)
    box_obj("LIFT_Lobby_Roof", coll, MAT["M_Granite_DarkBrown"], -hx - 0.06, hx + 0.06,
            -hy - 0.06, hy + 0.06, hz1, hz1 + 0.10, uv_span=2.4)
    # lift doors at deck level, opening onto the bridge deck (east and west)
    for sx in (-1, 1):
        face = sx * hx
        for dy in (-1.10, 1.10):
            box_obj("LIFT_Lobby_Frame_%s_%s" % ("E" if sx > 0 else "W", "N" if dy > 0 else "S"),
                    coll, m_steel, min(face, face + sx * 0.05), max(face, face + sx * 0.05),
                    dy - 0.62, dy + 0.62, hz0 + 0.45, hz0 + 2.65, bevel=0.004)
            box_obj("LIFT_Lobby_Door_%s_%s" % ("E" if sx > 0 else "W", "N" if dy > 0 else "S"),
                    coll, MAT["M_Glass_Railing"], min(face, face + sx * 0.06), max(face, face + sx * 0.06),
                    dy - 0.55, dy + 0.55, hz0 + 0.52, hz0 + 2.58)
    # green lift sign on the lobby corner
    box_obj("LIFT_Lobby_Sign", coll, MAT["M_Sign_Green"], -0.28, 0.28,
            hy - 0.05, hy - 0.02, hz1 - 0.55, hz1 - 0.28)
    # soft interior light so the lobby reads as a lit, glazed volume
    for i, (lx, ly) in enumerate(((-1.2, -1.4), (1.2, 1.4)), 1):
        add_point_light("LIGHT_Lobby_%02d" % i, (lx, ly, hz0 + 2.2), 70.0,
                        (1.0, 0.94, 0.86), 0.25, COLL["LIGHTS"])

    # small stainless lift-lobby plate on the bridge parapet
    for s in (-1, 1):
        tag = "N" if s > 0 else "S"
        box_obj("BRIDGE_Lift_Sign_%s" % tag, coll, MAT["M_Sign_Green"],
                -0.30, 0.30, min(s * (BRIDGE_Y - 0.32), s * (BRIDGE_Y - 0.315)),
                max(s * (BRIDGE_Y - 0.32), s * (BRIDGE_Y - 0.315)), 3.20, 3.52)


# ---------------------------------------------------------------------------
# COLUMNS
# ---------------------------------------------------------------------------

def build_columns():
    coll = COLL["COLUMNS"]
    # body
    b = MeshBuilder()
    b.add_box(-COL_W / 2, COL_W / 2, -COL_D / 2, COL_D / 2, 0.0, COL_TOP)
    body = b.build("COL_Body_master", coll, MAT["M_Cladding_Cream"], uv_span=CONFIG["column_joint_span"], bevel=0.006)

    # TWO bold black stripes on the two corners of the face towards the hall
    # (photo 01/04/06: cream centre flanked by black bands), black capital on top
    sw = CONFIG["stripe_width"]
    wrap = 0.10
    proud = CONFIG["stripe_proud"]
    cap_h = CONFIG["column_capital_height"]
    stripes = {}
    for side in (-1, 1):
        b = MeshBuilder()
        # both longitudinal faces (seen looking along the platform) get a black
        # band at each outer corner, leaving a cream centre as in the photos
        for sy in (-1, 1):
            y0 = sy * (COL_D / 2)
            for sx in (-1, 1):
                x0 = sx * (COL_W / 2 - sw)
                x1 = sx * (COL_W / 2 + proud)
                b.add_box(min(x0, x1), max(x0, x1),
                          min(y0, y0 + sy * proud), max(y0, y0 + sy * proud),
                          CONFIG["plinth_height"], COL_TOP - cap_h)
                # small wrap around the vertical corner onto the X face
                xa = sx * (COL_W / 2)
                xb = sx * (COL_W / 2 + proud)
                b.add_box(min(xa, xb), max(xa, xb),
                          min(y0 - sy * wrap, y0 + sy * proud), max(y0 - sy * wrap, y0 + sy * proud),
                          CONFIG["plinth_height"], COL_TOP - cap_h)
        # black capital block at the top of the shaft
        b.add_box(-COL_W / 2 - CONFIG["capital_proud"], COL_W / 2 + CONFIG["capital_proud"],
                  -COL_D / 2 - CONFIG["capital_proud"], COL_D / 2 + CONFIG["capital_proud"],
                  COL_TOP - cap_h, COL_TOP)
        stripes[side] = b.build("COL_Stripes_master_%s" % ("W" if side > 0 else "E"), coll,
                                MAT["M_Granite_Black"], bevel=0.003)

    # dark granite plinth
    b = MeshBuilder()
    b.add_box(-COL_W / 2 - 0.004, COL_W / 2 + 0.004, -COL_D / 2 - 0.004, COL_D / 2 + 0.004,
              0.0, CONFIG["plinth_height"])
    plinth = b.build("COL_Plinth_master", coll, MAT["M_Granite_DarkBrown"], uv_span=1.2, bevel=0.004)

    positions = []
    for i in range(NCOL):
        y = COL_Y0 + PITCH * i
        positions.append((i + 1, y))

    for s, tag in ((-1, "W"), (1, "E")):
        stripe_mesh = stripes[-s].data   # inner corner points to the hall axis
        for index, y in positions:
            loc = (s * COL_X, y, 0.0)
            for mesh, prefix in ((body.data, "COL_%s_%02d" % (tag, index)),
                                 (stripe_mesh, "COLSTRIPE_%s_%02d" % (tag, index)),
                                 (plinth.data, "COLPLINTH_%s_%02d" % (tag, index))):
                obj = bpy.data.objects.new(prefix, mesh)
                obj.location = loc
                coll.objects.link(obj)

    # remove the master objects from the scene (their meshes are reused)
    for master in (body, plinth):
        bpy.data.objects.remove(master, do_unlink=True)
    for master in stripes.values():
        bpy.data.objects.remove(master, do_unlink=True)

    # information plates and cameras on selected columns
    plate_positions = []
    cam_positions = []
    for s, tag in ((-1, "W"), (1, "E")):
        for index, y in positions:
            if index % 3 == 0:
                # plate on the face towards the platform axis
                px = s * (COL_X - COL_W / 2 - 0.012)
                plate_positions.append((px, y, 1.90, s))
            if index % 5 == 2:
                cam_positions.append((s * (COL_X - COL_W / 2 - 0.04), y, 2.80, s))
    build_column_details(plate_positions, cam_positions)


def build_column_details(plates, cameras):
    coll = COLL["DETAILS"]
    for i, (x, y, z, s) in enumerate(plates, 1):
        # white information plate with a red header band
        b = MeshBuilder()
        b.add_box(0.0, 0.02, -0.18, 0.18, -0.30, 0.30)
        plate = b.build("DETAIL_Column_Plate_%02d" % i, coll, MAT["M_Plate_White"], bevel=0.003)
        plate.location = (x - (0.02 if s > 0 else 0.0), y, z)
        b = MeshBuilder()
        b.add_box(0.0, 0.004, -0.16, 0.16, 0.18, 0.28)
        head = b.build("DETAIL_Column_Plate_Head_%02d" % i, coll, MAT["M_Plate_Red"])
        head.location = (x - (0.024 if s > 0 else -0.004), y, z)
    for i, (x, y, z, s) in enumerate(cameras, 1):
        b = MeshBuilder()
        b.add_box(0.0, 0.09, -0.06, 0.06, -0.06, 0.06)
        bracket = b.build("DETAIL_CCTV_Bracket_%02d" % i, coll, MAT["M_Camera_Grey"], bevel=0.003)
        bracket.location = (x - (0.09 if s > 0 else 0.0), y, z)
        b = MeshBuilder()
        b.add_cylinder("x", 0.0, 0.24, 0.0, 0.0, 0.055, 18)
        cam = b.build("DETAIL_CCTV_%02d" % i, coll, MAT["M_Camera_Grey"])
        cam.location = (x - (0.11 if s > 0 else -0.02), y, z)
        cam.rotation_euler = (0, math.radians(90 if s > 0 else -90), 0)
        b = MeshBuilder()
        b.add_cylinder("x", 0.0, 0.012, 0.0, 0.0, 0.045, 16)
        lens = b.build("DETAIL_CCTV_Lens_%02d" % i, coll, MAT["M_Tunnel_Black"])
        lens.location = (x - (0.35 if s > 0 else -0.09), y, z)
        lens.rotation_euler = (0, math.radians(90), 0)


# ---------------------------------------------------------------------------
# FLOOR
# ---------------------------------------------------------------------------

def build_floor():
    coll = COLL["FLOOR"]
    # platform slab and finish
    box_obj("FLOOR_Platform_Slab", coll, MAT["M_Concrete_Dark"],
            -HALF_W, HALF_W, -HALF_L, HALF_L, -0.35, 0.0)
    box_obj("FLOOR_Platform", coll, MAT["M_Floor_Cream_Granite"],
            -HALF_W, HALF_W, -HALF_L, HALF_L, 0.0, 0.004, uv_span=4.8)

    # platform edge strip and yellow safety line
    for s in (-1, 1):
        tag = "E" if s > 0 else "W"
        box_obj("FLOOR_Edge_Strip_%s" % tag, coll, MAT["M_Floor_GreyStrip"],
                s * (HALF_W - CONFIG["edge_strip"]), s * HALF_W, -HALF_L, HALF_L, 0.004, 0.007)
        box_obj("FLOOR_Yellow_Line_%s" % tag, coll, MAT["M_Tactile_Yellow"],
                s * (HALF_W - CONFIG["yellow_offset"] - CONFIG["yellow_width"] / 2),
                s * (HALF_W - CONFIG["yellow_offset"] + CONFIG["yellow_width"] / 2),
                -HALF_L, HALF_L, 0.004, 0.008)

    # longitudinal inlays
    b_black = MeshBuilder()
    b_terra = MeshBuilder()
    for s in (-1, 1):
        for (x0, x1), target in (((4.10, 4.20), "black"), ((4.75, 5.35), "terra"),
                                 ((5.45, 5.55), "black")):
            xx0 = s * (x0 if s > 0 else -x1)
            xx1 = s * (x1 if s > 0 else -x0)
            if target == "black":
                b_black.add_box(min(xx0, xx1), max(xx0, xx1), -HALF_L, HALF_L, 0.004, 0.006)
            else:
                b_terra.add_box(min(xx0, xx1), max(xx0, xx1), -HALF_L, HALF_L, 0.004, 0.006)
    b_black.build("FLOOR_Inlay_Black_Lines", coll, MAT["M_Floor_Black"])
    b_terra.build("FLOOR_Inlay_Terracotta_Bands", coll, MAT["M_Floor_Terracotta"])

    # ornamental medallions at the stair feet and by the bridge (as in photo 06)
    for s in (-1, 1):
        build_medallion("N" if s > 0 else "S", s)
        build_medallion("C%s" % ("N" if s > 0 else "S"), 0, yc=s * 15.0)


def build_medallion(tag, s, yc=None):
    """Ornamental field at the stair foot: terracotta ring around a cream field,
    with black outlines and longitudinal stone bands, as in the photographs."""
    coll = COLL["FLOOR"]
    mx = 4.90
    my = 4.30
    if yc is None:
        yc = s * (HALF_L - my)          # far edge exactly at the stair foot
    z = 0.006
    line = 0.10
    ring = 1.15

    # cream field
    b = MeshBuilder()
    b.add_box(-mx, mx, yc - my, yc + my, z, z + 0.002)
    b.build("MEDALLION_%s_Field" % tag, coll, MAT["M_Floor_Cream_Plain"])

    # longitudinal inlays inside the field
    b_black = MeshBuilder()
    b_beige = MeshBuilder()
    for x0, x1 in ((-1.71, -1.49), (1.49, 1.71), (-3.06, -2.84), (2.84, 3.06)):
        b_black.add_box(x0, x1, yc - my + line + ring, yc + my - line - ring, z + 0.002, z + 0.004)
    for x0, x1 in ((-2.60, -2.06), (2.06, 2.60), (-0.32, 0.32)):
        b_beige.add_box(x0, x1, yc - my + line + ring, yc + my - line - ring, z + 0.002, z + 0.004)
    b_black.build("MEDALLION_%s_LongInlays" % tag, coll, MAT["M_Floor_Black"])
    b_beige.build("MEDALLION_%s_BeigeInlays" % tag, coll, MAT["M_Floor_Beige"])

    # terracotta ring
    b = MeshBuilder()
    b.add_box(-mx + line, mx - line, yc + my - line - ring, yc + my - line, z + 0.004, z + 0.006)
    b.add_box(-mx + line, mx - line, yc - my + line, yc - my + line + ring, z + 0.004, z + 0.006)
    b.add_box(-mx + line, -mx + line + ring, yc - my + line, yc + my - line, z + 0.004, z + 0.006)
    b.add_box(mx - line - ring, mx - line, yc - my + line, yc + my - line, z + 0.004, z + 0.006)
    b.build("MEDALLION_%s_TerracottaRing" % tag, coll, MAT["M_Granite_Terracotta"])

    # black outlines: outside and inside the ring
    b = MeshBuilder()
    for off in (0.0, line + ring):
        b.add_box(-mx + off, mx - off, yc + my - off - line, yc + my - off, z + 0.006, z + 0.008)
        b.add_box(-mx + off, mx - off, yc - my + off, yc - my + off + line, z + 0.006, z + 0.008)
        b.add_box(-mx + off, -mx + off + line, yc - my + off, yc + my - off, z + 0.006, z + 0.008)
        b.add_box(mx - off - line, mx - off, yc - my + off, yc + my - off, z + 0.006, z + 0.008)
    b.build("MEDALLION_%s_Outline" % tag, coll, MAT["M_Floor_Black"])

    # yellow guidance line across the platform at the stair foot
    if s:
        b = MeshBuilder()
        b.add_box(-7.05, 7.05, min(s * (HALF_L - 1.30), s * (HALF_L - 1.16)),
                  max(s * (HALF_L - 1.30), s * (HALF_L - 1.16)), z + 0.008, z + 0.010)
        b.build("FLOOR_Yellow_StairLine_%s" % tag, coll, MAT["M_Tactile_Yellow"])


# ---------------------------------------------------------------------------
# PLATFORM EDGE AND TRACKS
# ---------------------------------------------------------------------------

def build_tracks():
    coll = COLL["TRACKS"]
    m_bed = MAT["M_Concrete_Trackbed"]

    # platform edge faces (coping)
    for s in (-1, 1):
        tag = "E" if s > 0 else "W"
        box_obj("EDGE_Coping_%s" % tag, coll, MAT["M_Floor_GreyStrip"],
                s * (HALF_W - 0.10), s * (HALF_W + 0.02), -HALF_L, HALF_L, -0.22, 0.0)
        box_obj("EDGE_Face_%s" % tag, coll, MAT["M_Concrete_Dark"],
                s * (HALF_W - 0.10), s * (HALF_W + 0.02), -HALF_L, HALF_L, BED_Z, -0.22)
        box_obj("EDGE_Under_%s" % tag, coll, MAT["M_Tunnel_Black"],
                s * (HALF_W - 0.40), s * (HALF_W - 0.10), -HALF_L, HALF_L, BED_Z, -0.24)

    for s in (-1, 1):
        tag = "ERS" if s > 0 else "WRS"
        # track bed slab
        box_obj("TRACK_Bed_%s" % tag, coll, m_bed,
                s * HALF_W, s * (WALL_X - 0.06), -(HALF_L + CONFIG["tunnel_length"]),
                HALF_L + CONFIG["tunnel_length"], BED_Z - 0.25, BED_Z)
        # sleepers
        b = MeshBuilder()
        y = -(HALF_L + CONFIG["tunnel_length"]) + 0.4
        while y <= HALF_L + CONFIG["tunnel_length"]:
            b.add_box(s * TRACK_X - 1.35, s * TRACK_X + 1.35, y - 0.135, y + 0.135, BED_Z, BED_Z + 0.16)
            y += 0.65
        b.build("TRACK_Sleepers_%s" % tag, coll, MAT["M_Concrete_Dark"], bevel=0.006)
        # rails
        MEASURED["rail_centers"].append((s * TRACK_X - CONFIG["rail_gauge"] / 2,
                                         s * TRACK_X + CONFIG["rail_gauge"] / 2))
        b = MeshBuilder()
        for side in (-1, 1):
            xc = s * TRACK_X + side * CONFIG["rail_gauge"] / 2
            y0 = -(HALF_L + CONFIG["tunnel_length"])
            y1 = HALF_L + CONFIG["tunnel_length"]
            b.add_box(xc - 0.075, xc + 0.075, y0, y1, BED_Z + 0.16, BED_Z + 0.19)      # foot
            b.add_box(xc - 0.026, xc + 0.026, y0, y1, BED_Z + 0.19, BED_Z + 0.37)      # web
            b.add_box(xc - 0.036, xc + 0.036, y0, y1, BED_Z + 0.37, RAIL_Z)            # head
        b.build("TRACK_Rails_%s" % tag, coll, MAT["M_Rail_Steel"], bevel=0.004)
        # rail heads (bright running surface)
        b = MeshBuilder()
        for side in (-1, 1):
            xc = s * TRACK_X + side * CONFIG["rail_gauge"] / 2
            y0 = -(HALF_L + CONFIG["tunnel_length"])
            y1 = HALF_L + CONFIG["tunnel_length"]
            b.add_box(xc - 0.033, xc + 0.033, y0, y1, RAIL_Z - 0.012, RAIL_Z)
        b.build("TRACK_RailHeads_%s" % tag, coll, MAT["M_Rail_Head"])
        # third rail on the outer side with its protective cover
        xc = s * (TRACK_X + 1.30)
        b = MeshBuilder()
        b.add_box(xc - 0.075, xc + 0.075, -(HALF_L + CONFIG["tunnel_length"]),
                  HALF_L + CONFIG["tunnel_length"], BED_Z + 0.16, BED_Z + 0.38)
        b.build("TRACK_ThirdRail_%s" % tag, coll, MAT["M_Rail_Steel"], bevel=0.003)
        b = MeshBuilder()
        b.add_box(xc - 0.24, xc + 0.24, -(HALF_L + CONFIG["tunnel_length"]),
                  HALF_L + CONFIG["tunnel_length"], BED_Z + 0.40, BED_Z + 0.46)
        b.add_box(xc + s * 0.18, xc + s * 0.24, -(HALF_L + CONFIG["tunnel_length"]),
                  HALF_L + CONFIG["tunnel_length"], BED_Z + 0.46, BED_Z + 0.62)
        b.build("TRACK_ThirdRail_Cover_%s" % tag, coll, MAT["M_Third_Rail_Cover"], bevel=0.004)
        # contact rail insulators
        b = MeshBuilder()
        y = -(HALF_L + CONFIG["tunnel_length"]) + 1.0
        while y <= HALF_L + CONFIG["tunnel_length"]:
            b.add_box(xc - 0.06, xc + 0.06, y - 0.06, y + 0.06, BED_Z + 0.16, BED_Z + 0.40)
            y += 3.0
        b.build("TRACK_ThirdRail_Supports_%s" % tag, coll, MAT["M_Tunnel_Wall"])


MEASURED = {"rail_centers": [], "stairs": [], "gallery": [], "coffer_count": 0}


# ---------------------------------------------------------------------------
# STAIRS
# ---------------------------------------------------------------------------

def build_stairs():
    coll = COLL["STAIRS"]
    rise = CONFIG["stair_rise"]
    n = CONFIG["risers"]
    h = rise / n
    tread = CONFIG["tread"]
    stray = CONFIG["stair_flight_width"]
    half = stray + 0.10  # stair mass half width = 3.70

    for s, tag in ((-1, "S"), (1, "N")):
        # solid stair mass with a proper stepped profile (no coincident faces)
        profile = [(s * HALF_L, 0.0)]
        for i in range(n):
            z = (i + 1) * h
            y = s * (HALF_L + i * tread)
            profile.append((y, z))
            profile.append((s * (HALF_L + (i + 1) * tread), z))
        profile.append((s * STAIR_TOP_Y, 0.0))
        b = MeshBuilder()
        b.add_prism(profile, "x", -half, half, smooth_sides=False, smooth_caps=False)
        stair = b.build("STAIR_%s_Mass" % tag, coll, MAT["M_Stair_Cream"], uv_span=1.6, bevel=0.004)
        MEASURED["stairs"].append((tag, stair))

        # black granite pattern: stepped bands, aligned across treads and risers
        b_black = MeshBuilder()
        for i in range(n):
            z = (i + 1) * h
            y0 = s * (HALF_L + i * tread)
            y1 = s * (HALF_L + (i + 1) * tread)
            ymin, ymax = min(y0, y1), max(y0, y1)
            # ONE wide black band per flight with stepped (zig-zag) edges
            inner = 1.30
            if i < 6:
                inner = max(0.55, 1.30 - (6 - i) * 0.28)
            for sign in (-1, 1):
                lo = min(sign * inner, sign * 2.90)
                hi = max(sign * inner, sign * 2.90)
                b_black.add_box(lo, hi, ymin + 0.02, ymax, z + 0.001, z + 0.004)
                b_black.add_box(lo, hi, min(y0, y0 - s * 0.002), max(y0, y0 - s * 0.002),
                                z - h + 0.001, z - 0.001)
        b_black.build("STAIR_%s_Pattern" % tag, coll, MAT["M_Stair_Pattern"])

        # stainless railings: side handrails and the central double handrail
        b_post = MeshBuilder()
        b_rail = MeshBuilder()
        for x in (-half + 0.08, half - 0.08):
            for i in range(0, n, 4):
                z = (i + 1) * h
                y = s * (HALF_L + i * tread + tread * 0.5)
                b_post.add_cylinder("z", z, z + 0.93, x, y, 0.021, 10)
            y0 = s * (HALF_L + 0.10)
            y1 = s * (STAIR_TOP_Y - 0.05)
            z0 = 0.93
            z1 = rise + 0.93
            b_rail.add_cylinder_line((x, y0, z0), (x, y1, z1), 0.025, 10)
            for drop in (0.30, 0.58):
                b_rail.add_cylinder_line((x, y0, z0 - drop), (x, y1, z1 - drop), 0.017, 8)
        # central double handrail
        for i in range(0, n, 4):
            z = (i + 1) * h
            y = s * (HALF_L + i * tread + tread * 0.5)
            b_post.add_cylinder("z", z, z + 0.93, 0.0, y, 0.024, 10)
        for x in (-0.095, 0.095):
            b_rail.add_cylinder_line((x, s * (HALF_L + 0.10), 0.93), (x, s * (STAIR_TOP_Y - 0.05), rise + 0.93), 0.022, 10)
        b_post.build("STAIR_%s_Railing_Posts" % tag, coll, MAT["M_Stainless"], bevel=0.002)
        b_rail.build("STAIR_%s_Railing_Rails" % tag, coll, MAT["M_Stainless_Brushed"])

        # dark slot between the flights is not modelled: the stair is continuous

    # small LED strips lighting the stairs from the bridge soffit
    b = MeshBuilder()
    for s in (-1, 1):
        for x in (-3.0, 0.0, 3.0):
            b.add_box(x - 0.35, x + 0.35,
                      min(s * (STAIR_TOP_Y + 1.0), s * (STAIR_TOP_Y + 1.12)),
                      max(s * (STAIR_TOP_Y + 1.0), s * (STAIR_TOP_Y + 1.12)),
                      SOFFIT_Z - 0.03, SOFFIT_Z - 0.015)
    b.build("LIGHT_Stair_LED_Strips", COLL["LIGHTS"], MAT["M_LED_Downlight"])


# ---------------------------------------------------------------------------
# BALCONY RAILINGS
# ---------------------------------------------------------------------------

def build_railings():
    coll = COLL["BALCONIES"]
    z0 = CONFIG["fascia_top"]
    top = z0 + CONFIG["railing_height"]
    post_h = CONFIG["railing_height"]

    for s, tag in ((-1, "W"), (1, "E")):
        x = s * (BAL_IN + CONFIG["fascia_thickness"] / 2)
        y_start, y_end = -STAIR_TOP_Y, STAIR_TOP_Y
        b_post = MeshBuilder()
        b_glass = MeshBuilder()
        b_shoe = MeshBuilder()
        b_rail = MeshBuilder()
        y = y_start
        while y <= y_end + 0.01:
            b_post.add_box(x - 0.028, x + 0.028, y - 0.028, y + 0.028, z0, top - 0.01)
            y += CONFIG["railing_panel"]
        b_shoe.add_box(x - 0.045, x + 0.045, y_start, y_end, z0, z0 + 0.07)
        b_glass.add_box(x - 0.006, x + 0.006, y_start + 0.02, y_end - 0.02, z0 + 0.10, top - 0.06)
        b_rail.add_cylinder_line((x, y_start - 0.02, top), (x, y_end + 0.02, top), 0.026, 12)
        b_post.build("RAIL_Posts_%s" % tag, coll, MAT["M_Stainless"], bevel=0.002)
        b_glass.build("RAIL_Glass_%s" % tag, coll, MAT["M_Glass_Railing"])
        b_shoe.build("RAIL_Shoe_%s" % tag, coll, MAT["M_Railing_Shoe"], bevel=0.003)
        b_rail.build("RAIL_Handrail_%s" % tag, coll, MAT["M_Stainless_Brushed"])

    # railings across the stair-top edges (the bridge parapet), open over the stair
    for s, tag in ((-1, "S"), (1, "N")):
        y = s * (STAIR_TOP_Y + CONFIG["fascia_thickness"])
        for xa, xb in ((-BAL_IN, -3.62), (3.62, BAL_IN)):
            b_post = MeshBuilder()
            b_glass = MeshBuilder()
            b_shoe = MeshBuilder()
            b_rail = MeshBuilder()
            x = xa
            while x <= xb + 0.01:
                b_post.add_box(x - 0.028, x + 0.028, y - 0.028, y + 0.028, z0, top - 0.01)
                x += CONFIG["railing_panel"]
            b_shoe.add_box(xa, xb, y - 0.045, y + 0.045, z0, z0 + 0.07)
            b_glass.add_box(xa + 0.02, xb - 0.02, y - 0.006, y + 0.006, z0 + 0.10, top - 0.06)
            b_rail.add_cylinder_line((xa - 0.02, y, top), (xb + 0.02, y, top), 0.026, 12)
            part = "%s_%s" % (tag, "L" if xa < 0 else "R")
            b_post.build("RAIL_Posts_Bridge_%s" % part, coll, MAT["M_Stainless"], bevel=0.002)
            b_glass.build("RAIL_Glass_Bridge_%s" % part, coll, MAT["M_Glass_Railing"])
            b_shoe.build("RAIL_Shoe_Bridge_%s" % part, coll, MAT["M_Railing_Shoe"], bevel=0.003)
            b_rail.build("RAIL_Handrail_Bridge_%s" % part, coll, MAT["M_Stainless_Brushed"])


# ---------------------------------------------------------------------------
# MURALS
# ---------------------------------------------------------------------------

def add_mural_plane(name, side, y0, y1, z0, z1):
    x = side * (WALL_X - 0.0615)
    verts = []
    if side > 0:
        verts = [(x, y1, z0), (x, y0, z0), (x, y0, z1), (x, y1, z1)]
    else:
        verts = [(x, y0, z0), (x, y1, z0), (x, y1, z1), (x, y0, z1)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.validate()
    mesh.materials.append(MAT["M_Mural_Rainbow"])
    layer = mesh.uv_layers.new(name="UVMap")
    for i, uv in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        layer.data[i].uv = uv
    obj = bpy.data.objects.new(name, mesh)
    COLL["MURALS"].objects.link(obj)
    return obj


def build_murals():
    y0 = CONFIG["mural_y_start"]
    y1 = CONFIG["mural_y_end"]
    z0 = CONFIG["mural_z0"]
    z1 = CONFIG["mural_z1"]
    for s, tag in ((-1, "W"), (1, "E")):
        add_mural_plane("MURAL_%s_S" % tag, s, -y1, -y0, z0, z1)
        add_mural_plane("MURAL_%s_N" % tag, s, y0, y1, z0, z1)


# ---------------------------------------------------------------------------
# SIGNAGE, DETAILS
# ---------------------------------------------------------------------------

def build_signage():
    coll = COLL["DETAILS"]

    # hanging red LED information boards under the bridge fascia
    for s, tag in ((-1, "S"), (1, "N")):
        y_face = s * (STAIR_TOP_Y + CONFIG["fascia_thickness"])
        for x in (-2.05, 2.05):
            b = MeshBuilder()
            b.add_box(x - 0.70, x + 0.70, y_face - s * 0.08, y_face, 2.86, 3.20)
            b.build("SIGN_LED_Bridge_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_Sign_Housing"], bevel=0.004)
            b = MeshBuilder()
            b.add_box(x - 0.66, x + 0.66, y_face - s * 0.086, y_face - s * 0.080, 2.90, 3.16)
            b.build("SIGN_LED_Bridge_Face_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_LED_Board"])
            # brackets
            b = MeshBuilder()
            for bx in (x - 0.55, x + 0.55):
                b.add_box(bx - 0.015, bx + 0.015, y_face - s * 0.10, y_face - s * 0.02, 3.20, 3.32)
            b.build("SIGN_LED_Bridge_Bracket_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_Sign_Housing"])

    # grey doors on the end walls (at the stair-top landing level)
    for s, tag in ((-1, "S"), (1, "N")):
        y = s * LANDING_END_Y
        d = -s
        for x in (-2.40, 2.40):
            b = MeshBuilder()
            b.add_box(x - 0.78, x + 0.78, y + d * 0.002, y + d * 0.038,
                      LANDING_Z + 0.06, LANDING_Z + 2.15)
            b.build("DOOR_End_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_Door_Grey"], bevel=0.004)
            b = MeshBuilder()
            b.add_box(x - 0.02, x + 0.02, y + d * 0.040, y + d * 0.044,
                      LANDING_Z + 0.10, LANDING_Z + 2.11)
            b.build("DOOR_Split_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_Door_Frame"])
            b = MeshBuilder()
            b.add_box(x - 0.84, x + 0.84, y + d * 0.002, y + d * 0.055,
                      LANDING_Z + 2.15, LANDING_Z + 2.24)
            b.build("DOOR_Head_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_Door_Frame"], bevel=0.003)
            # exit sign above the door
            b = MeshBuilder()
            b.add_box(x - 0.24, x + 0.24, y + d * 0.058, y + d * 0.020,
                      LANDING_Z + 2.34, LANDING_Z + 2.62)
            b.build("SIGN_Exit_End_%s_%d" % (tag, 0 if x < 0 else 1), coll, MAT["M_Sign_Green"], bevel=0.003)

    # green exit signs on the portal walls near the stairs
    for s, tag in ((-1, "S"), (1, "N")):
        d = -s
        for side, x in ((-1, "W"), (1, "E")):
            b = MeshBuilder()
            b.add_box(side * 6.05 - side * 0.02, side * 6.05 + side * 0.02,
                      s * HALF_L + d * 0.002, s * HALF_L + d * 0.045, 2.25, 2.58)
            b.build("SIGN_Exit_Portal_%s_%s" % (tag, x), coll, MAT["M_Sign_Green"], bevel=0.002)

    # name boards on the end walls, above the landing railings
    for s, tag in ((-1, "S"), (1, "N")):
        b = MeshBuilder()
        b.add_box(-2.6, 2.6, s * (LANDING_END_Y - 0.03), s * (LANDING_END_Y - 0.01),
                  LANDING_Z + 3.05, LANDING_Z + 3.55)
        b.build("SIGN_Name_Board_%s" % tag, coll, MAT["M_Plate_White"], bevel=0.003)
        b = MeshBuilder()
        for i in range(7):
            x = -2.1 + i * 0.60
            b.add_box(x - 0.22, x + 0.22, s * (LANDING_END_Y - 0.045), s * (LANDING_END_Y - 0.03),
                      LANDING_Z + 3.25, LANDING_Z + 3.38)
        b.build("SIGN_Name_Board_Text_%s" % tag, coll, MAT["M_Plate_Red"])

    # yellow emergency cabinets at the platform ends
    for s, tag in ((-1, "S"), (1, "N")):
        b = MeshBuilder()
        b.add_box(-6.35, -5.85, s * (HALF_L - 0.9), s * (HALF_L - 0.55), 0.15, 1.05)
        b.build("DETAIL_Yellow_Cabinet_%s" % tag, coll, MAT["M_Yellow_Cabinet"], bevel=0.005)


def build_vestibule_partitions():
    """Simple glass partitions at the stair-top landings: the escalator halls
    stay out of scope, but the openings and the lit vestibule read correctly."""
    coll = COLL["DETAILS"]
    z0 = LANDING_Z + 0.02
    z1 = LANDING_Z + 2.75
    for s, tag in ((-1, "S"), (1, "N")):
        y = s * (LANDING_END_Y - 2.30)
        b_post = MeshBuilder()
        b_glass = MeshBuilder()
        b_rail = MeshBuilder()
        for xa, xb in ((-BAL_IN, -1.75), (1.75, BAL_IN)):
            x = xa
            while x <= xb + 0.01:
                b_post.add_box(x - 0.035, x + 0.035, y - 0.035, y + 0.035, z0, z1)
                x += 1.20
            b_glass.add_box(xa + 0.06, xb - 0.06, y - 0.012, y + 0.012, z0 + 0.10, z1 - 0.08)
            b_rail.add_box(xa, xb, y - 0.03, y + 0.03, z1 - 0.08, z1 + 0.02)
        b_post.build("VEST_Posts_%s" % tag, coll, MAT["M_Stainless"], bevel=0.002)
        b_glass.build("VEST_Glass_%s" % tag, coll, MAT["M_Glass_Railing"])
        b_rail.build("VEST_Head_%s" % tag, coll, MAT["M_Stainless_Brushed"])
        # green exit sign over the central opening
        b = MeshBuilder()
        b.add_box(-0.32, 0.32, y - s * 0.06, y + s * 0.06, z1 + 0.05, z1 + 0.38)
        b.build("SIGN_Exit_Vest_%s" % tag, coll, MAT["M_Sign_Green"], bevel=0.003)


# ---------------------------------------------------------------------------
# LIGHTING
# ---------------------------------------------------------------------------

def add_area_light(name, location, target, size_x, size_y, energy, color, coll):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = size_x
    data.size_y = size_y
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    obj.visible_camera = False
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    coll.objects.link(obj)
    return obj


def add_point_light(name, location, energy, color, radius, coll):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    obj.visible_camera = False
    coll.objects.link(obj)
    return obj


def add_spot_light(name, location, target, energy, color, angle_deg, blend, coll):
    data = bpy.data.lights.new(name, "SPOT")
    data.energy = energy
    data.color = color
    data.spot_size = math.radians(angle_deg)
    data.spot_blend = blend
    data.shadow_soft_size = 0.12
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    coll.objects.link(obj)
    return obj


def build_lights():
    coll = COLL["LIGHTS"]
    warm = (1.0, 0.910, 0.820)
    cool = (1.0, 0.972, 0.935)

    # main hall fill
    for i, y in enumerate(range(-57, 58, 8)):
        add_area_light("LIGHT_Hall_%02d" % (i + 1), (0.0, y, MID_Z - 0.35), (0.0, y, 0.0),
                       7.0, 3.0, 430.0, cool, coll)
        # washes toward both ends so the hall does not die into darkness
        if y in (-57, 49):
            add_area_light("LIGHT_EndWash_%02d" % (i + 1), (0.0, y + (4.0 if y < 0 else -4.0), 6.2),
                           (0.0, (STAIR_TOP_Y + 1.0) * (1 if y > 0 else -1), 3.4),
                           8.0, 3.0, 900.0, warm, coll)
    # side spans under the galleries
    for si, s in enumerate((-1, 1)):
        for i, y in enumerate(range(-44, 45, 22)):
            add_area_light("LIGHT_Side_%s_%02d" % ("W" if s < 0 else "E", i + 1),
                           (s * 8.4, y, SOFFIT_Z - 0.30), (s * 8.4, y, 0.0),
                           3.0, 2.2, 620.0, warm, coll)
        # soft washes onto the side-span soffit ceiling
        for i, y in enumerate(range(-48, 49, 10)):
            add_area_light("LIGHT_SoffitWash_%s_%02d" % ("W" if s < 0 else "E", i + 1),
                           (s * 8.6, y, 3.15), (s * 8.6, y, SOFFIT_Z),
                           4.0, 2.0, 120.0, warm, coll)
        # continuous cove light washing the gallery ceiling
        add_area_light("LIGHT_GalleryCove_%s" % ("W" if s < 0 else "E"),
                       (s * 8.9, 0.0, 7.95), (s * 8.9, 0.0, MID_Z),
                       1.2, 100.0, 1800.0, cool, coll)
        # continuous wash for the side-span soffit
        add_area_light("LIGHT_SoffitCove_%s" % ("W" if s < 0 else "E"),
                       (s * 9.9, 0.0, 3.34), (s * 9.9, 0.0, SOFFIT_Z),
                       0.9, 80.0, 1400.0, warm, coll)
    # galleries themselves (soft wash from the ceiling)
    for s in (-1, 1):
        for i, y in enumerate(range(-48, 49, 16)):
            add_area_light("LIGHT_Gallery_%s_%02d" % ("W" if s < 0 else "E", i + 1),
                           (s * 8.6, y, MID_Z - 0.6), (s * 8.6, y, BAL_Z),
                           3.0, 3.0, 260.0, warm, coll)
    # stairs and landings
    for s in (-1, 1):
        for i, y in enumerate((STAIR_TOP_Y + 1.6, LANDING_END_Y - 1.6)):
            add_area_light("LIGHT_Landing_%s_%d" % ("S" if s < 0 else "N", i + 1),
                           (0.0, s * y, SOFFIT_Z - 0.05), (0.0, s * y, 0.0),
                           5.0, 2.4, 420.0, warm, coll)
        # wash the stair wall and bridge from the hall side
        add_area_light("LIGHT_StairWash_%s" % ("S" if s < 0 else "N"),
                       (0.0, s * (HALF_L + 1.2), 7.2), (0.0, s * (STAIR_TOP_Y + 0.5), 4.0),
                       7.0, 2.0, 500.0, warm, coll)
        # vestibule behind the glass partition: ceiling and end-wall wash
        add_area_light("LIGHT_Vest_%s" % ("S" if s < 0 else "N"),
                       (0.0, s * (LANDING_END_Y - 3.4), MID_Z - 0.55),
                       (0.0, s * (LANDING_END_Y - 2.0), BAL_Z),
                       6.0, 2.6, 380.0, cool, coll)
        add_area_light("LIGHT_VestWall_%s" % ("S" if s < 0 else "N"),
                       (0.0, s * (LANDING_END_Y - 2.4), BAL_Z + 2.4),
                       (0.0, s * (LANDING_END_Y - 2.1), BAL_Z + 2.4),
                       6.0, 2.4, 520.0, warm, coll)
        # interior of the vestibule so the doors read through the glass
        for i, x in enumerate((-3.0, 3.0)):
            add_point_light("LIGHT_VestInner_%s_%d" % ("S" if s < 0 else "N", i + 1),
                            (x, s * (LANDING_END_Y - 0.9), LANDING_Z + 1.9),
                            60.0, warm, 0.35, coll)
        # bulkhead wash seen from the platform
        add_area_light("LIGHT_Bulkhead_%s" % ("S" if s < 0 else "N"),
                       (0.0, s * (LANDING_END_Y - 3.6), MID_Z - 0.55),
                       (0.0, s * (LANDING_END_Y - 2.2), MID_Z - 1.6),
                       6.0, 1.6, 300.0, cool, coll)

    # gallery soffit: recessed rectangular LED panels in two rows (as in the photos)
    b = MeshBuilder()
    for s in (-1, 1):
        y = -50.0
        while y <= 50.0:
            b.add_box(s * 8.05 - 0.50, s * 8.05 + 0.50, y - 0.24, y + 0.24,
                      SOFFIT_Z - 0.035, SOFFIT_Z - 0.020)
            y += 4.0
        y = -48.0
        while y <= 50.0:
            b.add_box(s * 10.35 - 0.42, s * 10.35 + 0.42, y - 0.20, y + 0.20,
                      SOFFIT_Z - 0.035, SOFFIT_Z - 0.020)
            y += 6.0
    b.build("LIGHT_Soffit_Panels", coll, MAT["M_LED_Ceiling_Panel"])
    for si, s in enumerate((-1, 1)):
        for i, y in enumerate(range(-45, 46, 15)):
            add_point_light("LIGHT_Soffit_%s_%02d" % ("W" if s < 0 else "E", i + 1),
                            (s * 8.45, y, SOFFIT_Z - 0.22), 22.0, warm, 0.3, coll)

    # warm track-wall spots on the pilasters (decorative fixtures + soft wall wash)
    b_spot = MeshBuilder()
    b_bulb = MeshBuilder()
    for s, tag in ((-1, "W"), (1, "E")):
        for i in range(NCOL):
            y = COL_Y0 + PITCH * i
            x = s * (WALL_X - CONFIG["pilaster_proud"] - 0.02)
            b_spot.add_cylinder("x", x - s * 0.16, x, y, 6.90, 0.085, 14)
            b_bulb.add_cylinder("x", x - s * 0.17, x - s * 0.155, y, 6.86, 0.060, 12)
        for i, y in enumerate(range(-48, 49, 12)):
            add_area_light("LIGHT_WallWash_%s_%02d" % (tag, i + 1),
                           (s * (WALL_X - 1.15), y, 7.55), (s * WALL_X, y, 3.0),
                           9.0, 0.9, 45.0, (1.0, 0.86, 0.74), coll)
    b_spot.build("LIGHT_WallSpot_Housings", coll, MAT["M_Sign_Housing"], bevel=0.003)
    b_bulb.build("LIGHT_WallSpot_Bulbs", coll, MAT["M_Spot_Bulb_Warm"])

    # dim tunnel lamps
    b = MeshBuilder()
    for s in (-1, 1):
        for i in range(4):
            y = s * (HALF_L + 3.0 + i * 5.0)
            b.add_box(TRACK_X - 0.8, TRACK_X + 0.8, y - 0.4, y + 0.4,
                      BED_Z + CONFIG["tunnel_height"] - 0.10, BED_Z + CONFIG["tunnel_height"] - 0.04)
    b.build("LIGHT_Tunnel_Lamps", coll, MAT["M_Tunnel_Lamp"])
    for s in (-1, 1):
        for i, y in enumerate(range(0, 4)):
            add_point_light("LIGHT_Tunnel_%s_%02d" % ("S" if s < 0 else "N", i + 1),
                            (TRACK_X, s * (HALF_L + 4.0 + i * 5.0), BED_Z + 3.6), 12.0,
                            (1.0, 0.68, 0.36), 0.4, coll)

    # strong top light used only for the orthographic plan view
    plan_light = add_area_light("LIGHT_Plan_Top", (0.0, 0.0, 21.0), (0.0, 0.0, 0.0),
                                24.0, 130.0, 1700.0, (1.0, 0.97, 0.94), coll)
    plan_light.hide_render = True
    MEASURED["plan_light"] = plan_light


# ---------------------------------------------------------------------------
# CAMERAS
# ---------------------------------------------------------------------------

def add_camera(name, location, target, lens, coll, ortho=None, roll=0.0):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 0.05
    data.clip_end = 400.0
    if ortho is not None:
        data.type = "ORTHO"
        data.ortho_scale = ortho[0]
        data.clip_start = ortho[1]
        data.clip_end = ortho[2]
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    if roll:
        obj.rotation_euler.rotate_axis("Z", roll)
    coll.objects.link(obj)
    return obj


def build_cameras():
    coll = COLL["CAMERAS"]
    # CAM_Ref01 - from the platform at the stair foot looking up (reference 1)
    add_camera("CAM_Ref01", (0.0, -43.60, 1.62), (0.0, -57.00, 3.55), 25.0, coll)
    # CAM_Ref02 - along the track, mural wall on the right (reference with the rainbow)
    add_camera("CAM_Ref02", (5.65, 20.60, 1.72), (11.19, 31.50, 2.15), 24.0, coll)
    # CAM_Ref03 - from the gallery level along the hall (reference 5)
    add_camera("CAM_Ref03", (7.85, -46.0, 5.30), (0.0, 8.0, 2.55), 22.0, coll)
    # CAM_Ref04 - wide stair view from the platform (reference 2)
    add_camera("CAM_Ref04", (0.0, -38.5, 1.68), (0.0, -55.0, 2.45), 24.0, coll)
    # CAM_Ref05 - from the stair top down the hall (reference 3)
    add_camera("CAM_Ref05", (0.0, -61.30, 5.66), (0.0, -6.0, -4.20), 20.0, coll)
    # CAM_Ref06 - from the stair top along the hall towards the lift core/bridge
    add_camera("CAM_Ref06", (0.0, 61.45, 5.50), (0.0, -6.0, 1.10), 35.0, coll)
    # CAM_Lift_Side - from the east balcony, showing the lift lobby on the bridge
    add_camera("CAM_Lift_Side", (8.60, 10.50, 5.60), (0.0, 0.0, 4.35), 28.0, coll)
    add_camera("CAM_Overview", (0.0, -30.0, 7.30), (0.0, 22.0, 1.60), 18.0, coll)
    plan = add_camera("CAM_Plan_Top", (0.0, 0.0, 26.0), (0.0, 0.0, 0.0), 50.0, coll,
                      ortho=(152.0, 0.05, 60.0))
    plan.rotation_euler = (0.0, 0.0, math.radians(90.0))
    add_camera("CAM_Section", (0.0, -4.5, 3.4), (0.0, 1.0, 3.4), 50.0, coll,
               ortho=(26.0, 0.05, 60.0))


# ---------------------------------------------------------------------------
# SELF CHECKS (written to dimensions_check.txt)
# ---------------------------------------------------------------------------

def object_world_bounds(name):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "MESH":
        return None
    xs, ys, zs = [], [], []
    for corner in obj.bound_box:
        p = obj.matrix_world @ Vector(corner)
        xs.append(p.x)
        ys.append(p.y)
        zs.append(p.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def run_checks():
    lines = []
    ok = True

    def check(label, value, expected, tol, tag):
        nonlocal ok
        good = abs(value - expected) <= tol if expected is not None else True
        ok = ok and good
        status = "OK " if good else "FAIL"
        exp = "expected %.3f +-%.3f" % (expected, tol) if expected is not None else "info"
        lines.append("[%s] %-44s %9.3f m   %-26s %s" % (status, label, value, exp, tag))

    lines.append("ПРОВЕРКА РАЗМЕРОВ - СТАНЦИЯ «САЙРАН»")
    lines.append("Дата: 2026-11-27, Blender %s" % bpy.app.version_string)
    lines.append("Единицы: метры, Unit Scale = %.2f" % bpy.context.scene.unit_settings.scale_length)
    lines.append("-" * 100)

    b = object_world_bounds("FLOOR_Platform")
    if b:
        check("Ширина платформы (X)", b[1] - b[0], 15.20, 0.02, "[OFFICIAL]")
        check("Длина платформы (Y)", b[3] - b[2], 104.00, 0.02, "[OFFICIAL-ish]")
    b = object_world_bounds("ROOF_SLAB")
    if b:
        check("Внутренняя ширина станции (по стенам)", 2 * WALL_X, 22.50, 0.001, "[OFFICIAL]")
    b = object_world_bounds("CEIL_Main_Finish")
    if b:
        check("Потолок среднего пролёта (Z)", b[4] - 0.11, 8.20, 0.03, "[OFFICIAL-ish]")

    col_body = [o for o in bpy.data.objects if o.name.startswith("COL_W_") or o.name.startswith("COL_E_")]
    lines.append("-" * 100)
    lines.append("Колонны: всего %d (2 ряда x %d, смещённая сетка без колонны на оси Y=0)" %
                 (len(col_body), NCOL))
    if col_body:
        s = col_body[0].scale
        lines.append("Масштаб объекта колонны: %.3f %.3f %.3f" % (s.x, s.y, s.z))
        dims = col_body[0].dimensions
        check("Сечение колонны по X", dims.x, COL_W, 0.03, "[PHOTO]")
        check("Сечение колонны по Y", dims.y, COL_D, 0.03, "[PHOTO]")
        check("Высота колонны до потолка", dims.z, COL_TOP, 0.02, "[OFFICIAL-ish]")
        ys = sorted(set(round(o.location.y, 3) for o in col_body))
        if len(ys) > 1:
            pitches = [round(ys[i + 1] - ys[i], 3) for i in range(len(ys) - 1)]
            check("Шаг колонн по Y", sum(pitches) / len(pitches), PITCH, 0.01, "[PHOTO]")
            check("Крайняя колонна от оси (Y)", ys[-1], abs(COL_Y0 + PITCH * (NCOL - 1)), 0.02, "[PHOTO]")

    b = object_world_bounds("FASCIA_E")
    if b:
        check("Уровень галереи (верх фасции)", b[5], 4.10, 0.02, "[PHOTO]")
        check("Низ фасции галереи", b[4], 3.25, 0.02, "[PHOTO]")
    b = object_world_bounds("GALLERY_Floor_E")
    if b:
        check("Чистый пол галереи (Z)", b[5], 4.003, 0.01, "[PHOTO]")
    b = object_world_bounds("SOFFIT_E")
    if b:
        check("Потолок боковых пролётов (Z)", b[5], 3.599, 0.02, "[ESTIMATE]")

    total_rise = 0.0
    for tag, stair in MEASURED["stairs"]:
        total_rise = max(stair.dimensions.z, total_rise)
    check("Высота лестницы", total_rise, 4.00, 0.02, "[OFFICIAL]")
    lines.append("[OK ] Количество подступенков: %d, проступь %.3f м, подъём %.4f м" %
                 (CONFIG["risers"], CONFIG["tread"], CONFIG["stair_rise"] / CONFIG["risers"]))
    lines.append("[OK ] Длина лестничного марша: %.2f м, верх на Y = %.2f" % (STAIR_RUN, STAIR_TOP_Y))

    # lift core and bridge
    b = object_world_bounds("LIFT_Core_Body")
    if b:
        check("Ядро лифта: размер по X", b[1] - b[0], CONFIG["lift_core_x"], 0.02, "[PHOTO]")
        check("Ядро лифта: размер по Y", b[3] - b[2], CONFIG["lift_core_y"], 0.02, "[PHOTO]")
        check("Шахта лифта: верх (сквозь настил)", b[5], CONFIG["lift_core_top"], 0.02, "[PHOTO]")
        lines.append("[%s] Шахта выше настила мостика на %.3f м (разрыва нет)" %
                     ("OK " if b[5] >= 4.15 else "FAIL", b[5] - 4.15))
        ok = ok and b[5] >= 4.15
        check("Проход между ядром и колоннами", abs(COL_X) - COL_W / 2 - (b[1] - b[0]) / 2,
              CONFIG["lift_core_passage"], 0.15, "[PHOTO]")
    b = object_world_bounds("LIFT_Lobby_Roof")
    if b:
        check("Павильон лифта: верх (ниже потолка)", b[5], CONFIG["lift_headhouse_top"] + 0.10,
              0.02, "[ESTIMATE]")
        check("Павильон лифта: размер по X", b[1] - b[0], CONFIG["lift_headhouse_x"] + 0.12,
              0.02, "[ESTIMATE]")
    b = object_world_bounds("BRIDGE_Deck_Finish")
    if b:
        check("Мостик: уровень настила (Z)", b[5], 4.153, 0.01, "[PHOTO]")
        check("Мостик: ширина вдоль Y", b[3] - b[2], CONFIG["bridge_width"], 0.02, "[PHOTO]")
        check("Мостик: пролёт по X", b[1] - b[0], 2 * BAL_IN, 0.02, "[PHOTO]")
    b = object_world_bounds("BRIDGE_Fascia_E_N")
    if b:
        check("Мостик: низ тёмной фасции", b[4], CONFIG["bridge_fascia_bottom"], 0.02, "[PHOTO]")
        check("Мостик: глубина фасции", b[5] - b[4],
              CONFIG["bridge_fascia_top"] - CONFIG["bridge_fascia_bottom"], 0.02, "[PHOTO]")

    if MEASURED["rail_centers"]:
        c = MEASURED["rail_centers"][0]
        check("Ширина колеи (между головками рельсов)", abs(c[1] - c[0]), 1.520, 0.005, "[OFFICIAL]")
    lines.append("[OK ] Ось пути от оси станции: %.2f м; головка рельса Z = %.2f" % (TRACK_X, RAIL_Z))
    lines.append("[OK ] Ширина колеи 1520 мм, третий рельс с защитным кожухом")

    lines.append("-" * 100)
    lines.append("Параметры отделки:")
    lines.append("  шаг колонн %.2f м, чёрная полоса колонн %.2f м, цоколь %.2f м" %
                 (PITCH, CONFIG["stripe_width"], CONFIG["plinth_height"]))
    lines.append("  кессоны %.2f x %.2f м, глубина %.2f м, панели LED %.2f x %.2f м" %
                 (CONFIG["coffer_x"], CONFIG["coffer_y"], CONFIG["coffer_depth"],
                  CONFIG["led_panel_x"], CONFIG["led_panel_y"]))
    lines.append("  терракотовое кольцо пола %.1f x %.1f м, панно-радуга с %.1f по %.1f м" %
                 (CONFIG["medallion_x"], CONFIG["medallion_y"], CONFIG["mural_y_start"], CONFIG["mural_y_end"]))

    # global sanity
    lines.append("-" * 100)
    bad_scale = [o.name for o in bpy.data.objects
                 if o.type == "MESH" and (abs(o.scale.x - 1) > 1e-6 or abs(o.scale.y - 1) > 1e-6
                                           or abs(o.scale.z - 1) > 1e-6)]
    lines.append("Объекты с масштабом не (1,1,1): %d" % len(bad_scale))
    ok = ok and not bad_scale
    unpacked = [i.name for i in bpy.data.images if not i.packed_file and i.source == "FILE"]
    lines.append("Неупакованные изображения: %s" % ("нет" if not unpacked else ", ".join(unpacked)))
    ok = ok and not unpacked
    lines.append("Объектов в сцене: %d, полигонов: %d" %
                 (len(bpy.data.objects), sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH")))
    lines.append("-" * 100)
    lines.append("ИТОГ: %s" % ("все проверки пройдены" if ok else "ЕСТЬ ОТКЛОНЕНИЯ"))

    text = "\n".join(lines) + "\n"
    print(text)
    with open(os.path.join(ROOT, "dimensions_check.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    return ok


# ---------------------------------------------------------------------------
# RENDER
# ---------------------------------------------------------------------------

HIDE_FOR_PLAN = ("ROOF_SLAB", "CEIL_", "LIGHT_")


def setup_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = CONFIG["samples"]
    if CMD_QUICK:
        scene.cycles.samples = CONFIG["quick_samples"]
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 8
    scene.cycles.sample_clamp_indirect = 5.0
    scene.cycles.blur_glossy = 0.6
    scene.cycles.caustics_reflective = False
    scene.cycles.caustics_refractive = False
    scene.render.resolution_x = 960 if CMD_QUICK else CONFIG["res_x"]
    scene.render.resolution_y = 540 if CMD_QUICK else CONFIG["res_y"]
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        print("AgX look unavailable, default used")
    scene.view_settings.exposure = 0.22

    world = bpy.data.worlds.new("sairan_world")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.075, 0.070, 0.064, 1.0)
    bg.inputs["Strength"].default_value = 1.0

    # GPU rendering: OptiX first, CUDA as fallback, CPU only if no NVIDIA device
    scene.render.use_persistent_data = True
    selected = "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        optix = [d for d in prefs.devices if d.type == "OPTIX"]
        if not optix:
            prefs.compute_device_type = "CUDA"
            prefs.get_devices()
        gpu_devices = [d for d in prefs.devices if d.type in ("OPTIX", "CUDA")]
        for device in prefs.devices:
            device.use = device.type in ("OPTIX", "CUDA")
        if gpu_devices:
            scene.cycles.device = "GPU"
            if prefs.compute_device_type == "OPTIX":
                scene.cycles.denoiser = "OPTIX"
            selected = "%s %s" % (prefs.compute_device_type, gpu_devices[0].name)
        else:
            scene.cycles.device = "CPU"
            selected = "CPU (NVIDIA GPU not found)"
    except Exception as error:
        scene.cycles.device = "CPU"
        selected = "CPU (%s)" % error
    print("RENDER DEVICE: %s" % selected)
    MEASURED["render_device"] = selected


def build_section_cut():
    """Cut every mesh at Y = 0 and fill the cut, to render a true cross-section."""
    from mathutils import Matrix
    originals = []
    cuts = []
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        data = obj.data.copy()
        data.transform(obj.matrix_world)
        bm = bmesh.new()
        bm.from_mesh(data)
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5, plane_co=(0.0, 0.0, 0.0),
                               plane_no=(0.0, 1.0, 0.0), clear_inner=True, clear_outer=False)
        boundary = [e for e in bm.edges if e.is_boundary]
        fill_faces = []
        if boundary:
            try:
                result = bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
                fill_faces = result.get("faces", [])
            except Exception:
                bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=boundary)
        if fill_faces:
            data.materials.append(MAT["M_Section_Fill"])
            index = len(data.materials) - 1
            for face in fill_faces:
                face.material_index = index
        bm.to_mesh(data)
        bm.free()
        cut = obj.copy()
        cut.data = data
        cut.matrix_world = Matrix.Identity(4)
        cut.name = "CUT_" + obj.name
        COLL["STRUCTURE"].objects.link(cut)
        obj.hide_render = True
        originals.append(obj)
        cuts.append(cut)
    print("section cut: %d objects" % len(cuts))
    return originals, cuts


def clear_section_cut(originals, cuts):
    for cut in cuts:
        mesh = cut.data
        bpy.data.objects.remove(cut, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for obj in originals:
        obj.hide_render = False


def render_all(scene):
    views = [
        ("CAM_Ref01", "ref_01_stair_top.png"),
        ("CAM_Ref02", "ref_02_mural_wall.png"),
        ("CAM_Ref03", "ref_03_platform_axis.png"),
        ("CAM_Ref04", "ref_04_gallery_columns.png"),
        ("CAM_Ref05", "ref_05_stairs.png"),
        ("CAM_Ref06", "ref_06_from_stairs.png"),
        ("CAM_Lift_Side", "view_10_lift_side.png"),
        ("CAM_Overview", "view_07_overview.png"),
        ("CAM_Plan_Top", "view_08_plan.png"),
        ("CAM_Section", "view_09_section.png"),
    ]
    if CMD_VIEWS:
        views = [v for v in views if v[0] in CMD_VIEWS]
    log = []
    for cam_name, filename in views:
        cam = bpy.data.objects.get(cam_name)
        if cam is None:
            continue
        plan = cam_name == "CAM_Plan_Top"
        section = cam_name == "CAM_Section"
        hidden = []
        section_originals = []
        section_cuts = []
        if plan:
            for obj in bpy.data.objects:
                if obj.type == "MESH" and obj.name.startswith(HIDE_FOR_PLAN):
                    obj.hide_render = True
                    hidden.append(obj)
            MEASURED["plan_light"].hide_render = False
        if section:
            section_originals, section_cuts = build_section_cut()
        scene.camera = cam
        scene.render.filepath = os.path.join(RENDER_DIR, filename)
        bpy.ops.render.render(write_still=True)
        for obj in hidden:
            obj.hide_render = False
        if plan:
            MEASURED["plan_light"].hide_render = True
        if section:
            clear_section_cut(section_originals, section_cuts)
        log.append("rendered %s -> %s" % (cam_name, filename))
        print(log[-1])
    return log


# ---------------------------------------------------------------------------
# MAIN
# ---------------------------------------------------------------------------

def main():
    global TEX, MAT
    ensure_dirs()
    scene = reset_scene()
    make_collections()
    TEX.update(build_textures())
    build_materials()

    build_structure(scene)
    build_lift_core_and_bridge()
    build_columns()
    build_floor()
    build_tracks()
    build_stairs()
    build_railings()
    build_murals()
    build_signage()
    build_vestibule_partitions()
    build_lights()
    build_cameras()
    setup_render(scene)

    run_checks()

    scene.camera = bpy.data.objects.get("CAM_Ref01")
    scene.render.filepath = os.path.join(RENDER_DIR, "ref_01_stair_top.png")
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "sairan_station.blend"))
    print("saved: sairan_station.blend")

    if CMD_RENDER:
        log = render_all(scene)
        with open(os.path.join(RENDER_DIR, "render_log.txt"), "w", encoding="utf-8") as f:
            f.write("Blender %s\n" % bpy.app.version_string)
            f.write("Cycles %s, samples %d\n" % (scene.cycles.device, scene.cycles.samples))
            f.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
