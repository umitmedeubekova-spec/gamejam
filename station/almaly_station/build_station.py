# -*- coding: utf-8 -*-
"""Станция метро "Алмалы" (Алматы). Параметрическая сборка сцены.

Запуск: blender --background --python build_station.py
Рендер:  blender --background --python build_station.py -- --render
"""

import bpy
import bmesh
import math
import os
import sys
import struct
import zlib
import time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")
RENDER_DIR = os.path.join(HERE, "renders")
BLEND_PATH = os.path.join(HERE, "almaly_station.blend")

# ---------------------------------------------------------------- параметры

PLATFORM_LENGTH = 104.0
PLATFORM_WIDTH = 19.8
TRACK_SPACING = 25.0
TRACK_GAUGE = 1.52

HALL_WIDTH = 8.4
HALL_SPRING_Z = 5.0
HALL_CROWN_Z = 7.0
PYLON_THICKNESS = 3.0
SIDE_STRIP_WIDTH = 2.7
SIDE_HALL_WIDTH = 9.5
SIDE_SPRING_Z = 4.6
SIDE_CROWN_Z = 6.6
SHELL_THICKNESS = 0.35
VAULT_SEGMENTS = 72

N_PASSAGES_PER_SIDE = 7
MODULE_LENGTH = PLATFORM_LENGTH / N_PASSAGES_PER_SIDE
ARCH_WIDTH = 4.5
ARCH_SPRING_Z = 1.8
ARCH_CROWN_Z = 4.2
ARCH_FRAME_WIDTH = 0.4
ARCH_FRAME_DEPTH = 0.42
ARCH_FRAME_PROUD = 0.12
ARCH_SEGMENTS = 56
LINING_THICKNESS = 0.05
PASSAGE_LIGHT_Z = 4.0

DADO_H = 0.9
BAND_Z0 = 4.2
BAND_Z1 = 5.0
BAND_PROUD = 0.025

CORNICE_Z0 = 4.84
CORNICE_Z1 = 5.08
CORNICE_PROUD = 0.3

DUCT_RADIUS = 0.45
DUCT_Z = 5.42
DUCT_EMBED = 0.03

RAIL_HEAD_Z = -1.1
RAIL_HEIGHT = 0.17
RAIL_FOOT_WIDTH = 0.15
SLEEPER_TOP_Z = RAIL_HEAD_Z - RAIL_HEIGHT
SLEEPER_THICKNESS = 0.22
SLEEPER_LENGTH = 2.6
SLEEPER_PITCH = 0.65
TROUGH_Z = -1.55
BALLAST_TOP_Z = -1.50
TROUGH_OUTER_Y = 15.9
CABLE_LEDGE_Z = -0.35

CHANDELIER_COUNT = 7
CHANDELIER_SPHERE_COUNT = 14
CHANDELIER_DIAMETER = 1.5
CHANDELIER_BOTTOM_Z = 3.2
CHANDELIER_SHADE_RADIUS = 0.11

CARPET_DIAGONAL = 6.4
CARPET_Y = 0.0
CARPET_Z = 0.004
BAND_RUN_Y = 3.75
BAND_RUN_WIDTH = 0.9
BAND_RUN_Z = 0.003
TACTILE_Y = 9.6
TACTILE_WIDTH = 0.6
TACTILE_Z = 0.003

GLASS_WIDTH = 7.6
GLASS_BOTTOM_Z = 0.6
GLASS_SPRING_Z = 3.3
GLASS_CROWN_Z = 6.0
GLASS_PANEL_THICKNESS = 0.06
END_WALL_THICKNESS = 0.5
END_WALL_TOP_OVERLAP = 0.02
END_WALL_BASE_Z = -0.8
SIDE_END_WALL_BASE_Z = TROUGH_Z - 0.6
GLASS_MULLION_W = 0.045

STAIR_STEPS = 25
STAIR_RISE = 0.15
STAIR_TREAD = 0.35
STAIR_WIDTH = 8.4
STAIR_TUNNEL_LENGTH = 18.0
STAIR_TUNNEL_SPRING_Z = 4.6
STAIR_TUNNEL_CROWN_Z = 6.6
PORTAL_TUNNEL_LENGTH = 18.0
PORTAL_WIDTH = 4.6
PORTAL_SPRING_Z = 0.9
PORTAL_CROWN_Z = 3.4

MOSAIC_TEX_SPAN = 4.4
MOSAIC_RHOMBUS = 2.2
MOSAIC_TILE = 0.0195
FLOOR_TEX_SPAN = 4.8
FLOOR_TILE = 0.6
CARPET_TEX_SPAN = CARPET_DIAGONAL / math.sqrt(2.0)
BAND_TEX_U = 2.2
BAND_TEX_V = 0.9
TEX_SIZE = 2048

SAMPLES = 256
RES_X = 1920
RES_Y = 1080

CMD_RENDER = "--render" in sys.argv

# ---------------------------------------------------------------- производные

HALL_HALF = HALL_WIDTH / 2.0
PLATFORM_HALF = PLATFORM_WIDTH / 2.0
PLATFORM_HALF_LENGTH = PLATFORM_LENGTH / 2.0
PYLON_Y0 = HALL_HALF
PYLON_Y1 = HALL_HALF + PYLON_THICKNESS
SIDE_HALL_Y0 = PYLON_Y1
SIDE_HALL_Y1 = SIDE_HALL_Y0 + SIDE_HALL_WIDTH
SIDE_HALL_MID = (SIDE_HALL_Y0 + SIDE_HALL_Y1) / 2.0
SIDE_HALL_HALF = SIDE_HALL_WIDTH / 2.0
TRACK_CENTER_Y = TRACK_SPACING / 2.0
RAIL_Y_INNER = TRACK_CENTER_Y - TRACK_GAUGE / 2.0
RAIL_Y_OUTER = TRACK_CENTER_Y + TRACK_GAUGE / 2.0
ARCH_HALF = ARCH_WIDTH / 2.0
PASSAGE_CENTERS = []
for i in range(N_PASSAGES_PER_SIDE):
    PASSAGE_CENTERS.append(-PLATFORM_HALF_LENGTH + MODULE_LENGTH * (i + 0.5))
CHANDELIER_X = PASSAGE_CENTERS

# ---------------------------------------------------------------- текстуры


def write_png(path, array):
    if array.ndim == 2:
        array = np.stack([array, array, array], axis=-1)
    data = np.clip(array * 255.0 + 0.5, 0, 255).astype(np.uint8)
    height, width, _ = data.shape
    raw = np.zeros((height, 1 + width * 3), dtype=np.uint8)
    raw[:, 1:] = data.reshape(height, width * 3)

    def chunk(tag, payload):
        body = tag + payload
        return struct.pack(">I", len(payload)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw.tobytes(), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)


def smoothstep(edge0, edge1, x):
    low = np.asarray(edge0, dtype=float)
    high = np.asarray(edge1, dtype=float)
    denom = high - low
    denom = np.where(np.abs(denom) < 1e-9, 1e-9, denom)
    t = np.clip((x - low) / denom, 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def value_noise(size, freq, rng):
    grid = rng.random((freq, freq))
    pos = np.linspace(0.0, freq, size, endpoint=False)
    i0 = np.floor(pos).astype(int) % freq
    i1 = (i0 + 1) % freq
    t = pos - np.floor(pos)
    t = t * t * (3.0 - 2.0 * t)
    tx = t[None, :]
    ty = t[:, None]
    c00 = grid[np.ix_(i0, i0)]
    c10 = grid[np.ix_(i1, i0)]
    c01 = grid[np.ix_(i0, i1)]
    c11 = grid[np.ix_(i1, i1)]
    top = c00 * (1.0 - tx) + c10 * tx
    bottom = c01 * (1.0 - tx) + c11 * tx
    return top * (1.0 - ty) + bottom * ty


def fbm(size, rng, base_freq, octaves):
    total = np.zeros((size, size))
    amplitude = 1.0
    weight = 0.0
    freq = base_freq
    for _ in range(octaves):
        total += value_noise(size, freq, rng) * amplitude
        weight += amplitude
        amplitude *= 0.5
        freq *= 2
    return total / weight


def curl_mask(X, Y, cx, cy, r_out, turns, thick, clockwise, start_angle):
    dx = X - cx
    dy = Y - cy
    radius = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx) - start_angle
    if clockwise:
        angle = -angle
    angle = np.mod(angle, 2.0 * math.pi)
    r_in = thick * 1.4
    pitch = (r_out - r_in) / (turns * 2.0 * math.pi)
    if pitch <= 0.0:
        pitch = 1e-6
    t = (radius - r_in) / pitch
    residual = np.mod(t - angle + math.pi, 2.0 * math.pi) - math.pi
    distance = np.abs(residual) * pitch
    band = smoothstep(thick * 0.55, thick * 0.2, distance)
    growth = 1.0 - 0.45 * np.clip(t / (turns * 2.0 * math.pi), 0.0, 1.0)
    band = band * smoothstep(0.0, 0.35, t) * smoothstep(turns * 2.0 * math.pi, turns * 2.0 * math.pi - 1.2, t)
    head = smoothstep(thick * 1.5 * growth, thick * 0.6 * growth, radius)
    mask = np.maximum(band, head)
    inside = smoothstep(r_out + 0.02, r_out - 0.02, radius)
    return mask * inside


def mosaic_pattern(M, N, span):
    axis = (np.arange(M) + 0.5) * span / M
    axis2 = (np.arange(N) + 0.5) * span / N
    X, Y = np.meshgrid(axis, axis2)
    diamond = MOSAIC_RHOMBUS
    half = diamond / 2.0
    wx = np.mod(X + half, diamond) - half
    wy = np.mod(Y + half, diamond) - half
    center = np.abs(wx) + np.abs(wy) <= half
    sx = np.where(wx >= 0.0, 1.0, -1.0)
    sy = np.where(wy >= 0.0, 1.0, -1.0)
    dx = np.where(center, wx, wx - half * sx)
    dy = np.where(center, wy, wy - half * sy)
    rho = np.abs(dx) + np.abs(dy)
    edge = half

    cream = np.array([0.894, 0.835, 0.694])
    cream2 = np.array([0.843, 0.776, 0.631])
    gold = np.array([0.706, 0.541, 0.267])
    gold2 = np.array([0.576, 0.412, 0.188])
    sand = np.array([0.769, 0.647, 0.443])
    terracotta = np.array([0.545, 0.310, 0.204])
    dark = np.array([0.298, 0.235, 0.184])

    color = np.zeros((N, M, 3))
    color[:] = cream

    field = 0.5 + 0.5 * np.sin(dx * 9.0) * np.sin(dy * 9.0)
    color = color * (1.0 - 0.10 * field[..., None]) + cream2 * (0.10 * field[..., None])

    shade_band = smoothstep(edge - 0.135, edge - 0.090, rho)
    color = color * (1.0 - shade_band[..., None] * 0.55) + sand * (shade_band[..., None] * 0.55)

    border = smoothstep(edge - 0.062, edge - 0.044, rho)
    color = color * (1.0 - border[..., None]) + gold * border[..., None]

    frame_line = smoothstep(edge - 0.018, edge - 0.010, rho)
    color = color * (1.0 - frame_line[..., None]) + dark * frame_line[..., None]

    inner_line = smoothstep(0.058, 0.020, np.abs(rho - (edge - 0.135))) * 0.75
    color = color * (1.0 - inner_line[..., None]) + dark * inner_line[..., None]

    radius_c = np.hypot(dx, dy)
    petal_r = 0.235 + 0.070 * np.cos(np.arctan2(dy, dx) * 8.0)
    petal_fill = smoothstep(petal_r + 0.004, petal_r - 0.030, radius_c)
    color = color * (1.0 - petal_fill[..., None] * 0.9) + sand * (petal_fill[..., None] * 0.9)
    petal_line = smoothstep(0.036, 0.012, np.abs(radius_c - petal_r))
    color = color * (1.0 - petal_line[..., None]) + gold2 * petal_line[..., None]

    core = smoothstep(0.082, 0.072, radius_c)
    color = color * (1.0 - core[..., None]) + terracotta * core[..., None]
    core_dot = smoothstep(0.034, 0.026, radius_c)
    color = color * (1.0 - core_dot[..., None]) + gold * core_dot[..., None]

    curl_a = curl_mask(dx, dy, 0.52, 0.0, 0.31, 1.55, 0.070, True, math.pi)
    curl_b = curl_mask(dx, dy, -0.52, 0.0, 0.31, 1.55, 0.070, False, 0.0)
    curl_c = curl_mask(dx, dy, 0.0, 0.50, 0.23, 1.35, 0.058, False, -math.pi / 2.0)
    curl_d = curl_mask(dx, dy, 0.0, -0.50, 0.23, 1.35, 0.058, True, math.pi / 2.0)
    curls = np.clip(curl_a + curl_b + curl_c + curl_d, 0.0, 1.0)
    color = color * (1.0 - curls[..., None]) + gold * curls[..., None]

    curl_hi = np.clip(curl_mask(dx, dy, 0.52, 0.0, 0.30, 1.5, 0.020, True, math.pi), 0.0, 1.0)
    color = color * (1.0 - curl_hi[..., None] * 0.6) + dark * (curl_hi[..., None] * 0.6)

    tip_diamond = np.abs(np.abs(dy) - 0.86) + np.abs(dx) * 1.0
    accent = smoothstep(0.075, 0.060, tip_diamond) * smoothstep(0.60, 0.68, np.abs(dx))
    color = color * (1.0 - accent[..., None] * 0.9) + terracotta * (accent[..., None] * 0.9)

    corner_dot = smoothstep(0.055, 0.040, np.hypot(np.abs(dx) - 0.60, np.abs(dy) - 0.60))
    color = color * (1.0 - corner_dot[..., None]) + gold2 * corner_dot[..., None]
    return color


def build_mosaic_texture():
    size = TEX_SIZE
    cells = int(round(MOSAIC_TEX_SPAN / MOSAIC_TILE))
    low = mosaic_pattern(cells, cells, MOSAIC_TEX_SPAN)
    index = (np.arange(size) * cells // size).astype(int)
    image = low[np.ix_(index, index)]

    rng = np.random.default_rng(11)
    jitter = rng.normal(0.0, 0.035, (cells, cells))
    jitter = jitter[np.ix_(index, index)]
    image = image * (1.0 + jitter[..., None])

    coord = np.arange(size) * (MOSAIC_TEX_SPAN / size)
    cell_phase = np.mod(coord / MOSAIC_TILE, 1.0)
    gap = 0.055
    grout_u = np.logical_or(cell_phase < gap, cell_phase > 1.0 - gap)
    grout = np.logical_or(grout_u[None, :], grout_u[:, None])
    grout_color = np.array([0.400, 0.340, 0.270])
    image = np.where(grout[..., None], grout_color, image)

    height = np.where(grout, 0.15, 1.0)
    height = height * (0.9 + 0.1 * (jitter * 3.0 + 0.5))
    write_png(os.path.join(TEX_DIR, "mosaic_color.png"), np.clip(image, 0.0, 1.0))
    write_png(os.path.join(TEX_DIR, "mosaic_height.png"), np.clip(height, 0.0, 1.0))


def build_floor_texture():
    size = TEX_SIZE
    span = FLOOR_TEX_SPAN
    rng = np.random.default_rng(21)
    tiles = int(round(span / FLOOR_TILE))
    coord = (np.arange(size) + 0.5) * span / size
    tile_id = np.floor(coord / FLOOR_TILE).astype(int)
    tone = rng.normal(0.0, 0.022, (tiles, tiles))
    tone_map = tone[np.ix_(tile_id, tile_id)]

    base = np.array([0.686, 0.612, 0.561])
    warm = rng.random((tiles, tiles))
    warm_map = warm[np.ix_(tile_id, tile_id)]
    color = base[None, None, :] * (1.0 + tone_map[..., None])
    color = color + np.array([0.030, 0.012, 0.004]) * (warm_map[..., None] - 0.5)

    clouds = fbm(size, rng, 6, 4)
    fine = fbm(size, rng, 64, 3)
    color = color * (0.94 + 0.10 * clouds[..., None])
    speck = np.clip((fine - 0.62) * 4.0, 0.0, 1.0)
    color = color * (1.0 - 0.30 * speck[..., None]) + np.array([0.32, 0.27, 0.25]) * (0.30 * speck[..., None])
    light = np.clip((0.38 - fine) * 4.0, 0.0, 1.0)
    color = color * (1.0 - 0.22 * light[..., None]) + np.array([0.90, 0.87, 0.83]) * (0.22 * light[..., None])

    phase = np.mod(coord / FLOOR_TILE, 1.0)
    joint_u = np.logical_or(phase < 0.004, phase > 0.996)
    joint = np.logical_or(joint_u[None, :], joint_u[:, None])
    color = np.where(joint[..., None], np.array([0.36, 0.32, 0.30]), color)
    write_png(os.path.join(TEX_DIR, "floor_color.png"), np.clip(color, 0.0, 1.0))


def build_carpet_texture():
    size = TEX_SIZE
    span = CARPET_TEX_SPAN
    coord = (np.arange(size) + 0.5) * span / size
    X, Y = np.meshgrid(coord, coord)
    rng = np.random.default_rng(31)

    terracotta = np.array([0.443, 0.208, 0.125])
    terracotta2 = np.array([0.514, 0.259, 0.161])
    beige = np.array([0.847, 0.741, 0.573])
    sand = np.array([0.729, 0.573, 0.373])
    dark = np.array([0.216, 0.118, 0.078])

    color = np.zeros((size, size, 3))
    color[:] = terracotta
    grain = fbm(size, rng, 40, 3)
    color = color * (0.94 + 0.12 * grain[..., None])

    inner_x = np.abs(X - span / 2.0)
    inner_y = np.abs(Y - span / 2.0)
    edge = np.maximum(inner_x, inner_y)
    half = span / 2.0
    border = smoothstep(half - 0.34, half - 0.30, edge)
    color = color * (1.0 - border[..., None]) + terracotta2 * border[..., None]

    outer_line = smoothstep(0.022, 0.006, np.abs(edge - (half - 0.030)))
    color = color * (1.0 - outer_line[..., None]) + dark * outer_line[..., None]
    inner_line = smoothstep(0.026, 0.008, np.abs(edge - (half - 0.330)))
    color = color * (1.0 - inner_line[..., None]) + dark * inner_line[..., None]
    mid_line = smoothstep(0.020, 0.005, np.abs(edge - (half - 0.180)))
    color = color * (1.0 - mid_line[..., None]) + beige * mid_line[..., None]

    zig = np.mod((X + Y) / 0.28, 2.0)
    zig_line = smoothstep(0.12, 0.0, np.abs(zig - 1.0)) * smoothstep(half - 0.320, half - 0.300, edge)
    color = color * (1.0 - zig_line[..., None] * 0.85) + beige * (zig_line[..., None] * 0.85)

    for k in range(4):
        pass

    cell = 0.62
    cx = np.mod(X - span / 2.0 + cell / 2.0, cell) - cell / 2.0
    cy = np.mod(Y - span / 2.0 + cell / 2.0, cell) - cell / 2.0
    reach = smoothstep(half - 0.36, half - 0.44, edge)
    lattice = smoothstep(0.028, 0.010, np.abs(np.abs(cx) + np.abs(cy) - 0.31)) * reach
    color = color * (1.0 - lattice[..., None] * 0.9) + beige * (lattice[..., None] * 0.9)

    curl_l = curl_mask(cx, cy, 0.0, 0.0, 0.20, 1.4, 0.028, True, 0.0) * reach
    color = color * (1.0 - curl_l[..., None]) + sand * curl_l[..., None]

    rosette = smoothstep(0.030, 0.008, np.abs(np.hypot(X - span / 2.0, Y - span / 2.0) - 0.72))
    color = color * (1.0 - rosette[..., None]) + beige * rosette[..., None]
    rosette2 = smoothstep(0.026, 0.006, np.abs(np.hypot(X - span / 2.0, Y - span / 2.0) - 0.44))
    color = color * (1.0 - rosette2[..., None]) + sand * rosette2[..., None]

    angle = np.arctan2(Y - span / 2.0, X - span / 2.0)
    petal = 0.30 + 0.07 * np.cos(angle * 9.0)
    star = smoothstep(0.030, 0.006, np.abs(np.hypot(X - span / 2.0, Y - span / 2.0) - petal))
    color = color * (1.0 - star[..., None]) + beige * star[..., None]
    write_png(os.path.join(TEX_DIR, "carpet_color.png"), np.clip(color, 0.0, 1.0))


def build_band_texture():
    width = 1024
    height = 512
    span_u = BAND_TEX_U
    span_v = BAND_TEX_V
    u = (np.arange(width) + 0.5) * span_u / width
    v = (np.arange(height) + 0.5) * span_v / height
    X, Y = np.meshgrid(u, v)
    rng = np.random.default_rng(41)

    terracotta = np.array([0.435, 0.212, 0.137])
    beige = np.array([0.835, 0.729, 0.569])
    sand = np.array([0.694, 0.529, 0.333])
    dark = np.array([0.208, 0.122, 0.086])

    color = np.zeros((height, width, 3))
    color[:] = terracotta
    grain = fbm(width, rng, 30, 3)[:height, :]
    color = color * (0.93 + 0.14 * grain[..., None])

    border = smoothstep(0.05, 0.075, np.minimum(Y, span_v - Y))
    color = color * (1.0 - border[..., None]) + beige * border[..., None]
    edge_line = smoothstep(0.012, 0.003, np.abs(np.minimum(Y, span_v - Y) - 0.09))
    color = color * (1.0 - edge_line[..., None]) + dark * edge_line[..., None]
    edge_line2 = smoothstep(0.012, 0.003, np.abs(np.minimum(Y, span_v - Y) - 0.52))
    color = color * (1.0 - edge_line2[..., None] * 0.8) + beige * (edge_line2[..., None] * 0.8)

    period = span_u / 2.0
    cx = np.mod(X, period) - period / 2.0
    cy = Y - span_v / 2.0
    curl = curl_mask(cx, cy, 0.0, 0.0, 0.24, 1.5, 0.035, True, 0.0)
    curl2 = curl_mask(cx, cy, 0.0, 0.0, 0.24, 1.5, 0.035, False, 0.0)
    mask = np.clip(curl + curl2, 0.0, 1.0) * smoothstep(0.10, 0.14, np.minimum(Y, span_v - Y))
    color = color * (1.0 - mask[..., None]) + beige * mask[..., None]

    dx = np.mod(X + period / 2.0, period) - period / 2.0
    diamond = smoothstep(0.014, 0.004, np.abs(np.abs(dx) + np.abs(cy) - 0.26))
    diamond = diamond * smoothstep(0.08, 0.12, np.minimum(Y, span_v - Y))
    color = color * (1.0 - diamond[..., None]) + sand * diamond[..., None]
    write_png(os.path.join(TEX_DIR, "band_color.png"), np.clip(color, 0.0, 1.0))


def draw_segment(canvas, x0, y0, x1, y1, width, color, alpha):
    height, wimg = canvas.shape[:2]
    pad = width + 2.0
    xmin = int(max(0, math.floor(min(x0, x1) - pad)))
    xmax = int(min(wimg, math.ceil(max(x0, x1) + pad) + 1))
    ymin = int(max(0, math.floor(min(y0, y1) - pad)))
    ymax = int(min(height, math.ceil(max(y0, y1) + pad) + 1))
    if xmin >= xmax:
        return
    if ymin >= ymax:
        return
    gx = np.arange(xmin, xmax)[None, :] + 0.5
    gy = np.arange(ymin, ymax)[:, None] + 0.5
    vx = x1 - x0
    vy = y1 - y0
    length2 = vx * vx + vy * vy
    if length2 < 1e-9:
        length2 = 1e-9
    t = ((gx - x0) * vx + (gy - y0) * vy) / length2
    t = np.clip(t, 0.0, 1.0)
    px = x0 + t * vx
    py = y0 + t * vy
    distance = np.hypot(gx - px, gy - py)
    mask = np.clip(width * 0.5 + 0.8 - distance, 0.0, 1.0) * alpha
    block = canvas[ymin:ymax, xmin:xmax]
    block[:] = block * (1.0 - mask[..., None]) + np.asarray(color)[None, None, :] * mask[..., None]


def draw_blossom(canvas, cx, cy, radius, color, core):
    x0 = int(max(0, cx - radius * 2.2))
    x1 = int(min(canvas.shape[1], cx + radius * 2.2))
    y0 = int(max(0, cy - radius * 2.2))
    y1 = int(min(canvas.shape[0], cy + radius * 2.2))
    if x0 >= x1:
        return
    if y0 >= y1:
        return
    gx = np.arange(x0, x1)[None, :] + 0.5
    gy = np.arange(y0, y1)[:, None] + 0.5
    dx = gx - cx
    dy = gy - cy
    angle = np.arctan2(dy, dx)
    petal_r = radius * (0.62 + 0.38 * np.abs(np.cos(angle * 2.5)))
    distance = np.hypot(dx, dy)
    mask = np.clip(petal_r + 0.7 - distance, 0.0, 1.0)
    block = canvas[y0:y1, x0:x1]
    block[:] = block * (1.0 - mask[..., None]) + np.asarray(color)[None, None, :] * mask[..., None]
    core_mask = np.clip(radius * 0.30 + 0.7 - distance, 0.0, 1.0)
    block[:] = block * (1.0 - core_mask[..., None]) + np.asarray(core)[None, None, :] * core_mask[..., None]


def build_glass_texture():
    width = 2048
    height = 1536
    panel_w = GLASS_WIDTH
    panel_h = GLASS_CROWN_Z - GLASS_BOTTOM_Z
    rng = np.random.default_rng(77)

    u = (np.arange(width) + 0.5) * panel_w / width
    v = (np.arange(height) + 0.5) * panel_h / height
    X, Y = np.meshgrid(u, v)

    deep = np.array([0.09, 0.22, 0.50])
    middle = np.array([0.34, 0.62, 0.74])
    pale = np.array([0.86, 0.91, 0.88])
    t = np.clip(Y / panel_h, 0.0, 1.0)[..., None]
    canvas = deep * (1.0 - t) + middle * t
    canvas = canvas * 0.70 + pale * 0.30

    cell = 0.42
    iu = np.floor((X + Y) / cell).astype(int)
    iv = np.floor((X - Y) / cell).astype(int)
    hashv = np.mod(iu * 73 + iv * 151 + 17, 9979)
    palette = np.array([
        [0.15, 0.38, 0.66],
        [0.28, 0.64, 0.74],
        [0.20, 0.55, 0.48],
        [0.52, 0.70, 0.48],
        [0.86, 0.58, 0.64],
        [0.92, 0.78, 0.42],
        [0.93, 0.94, 0.90],
    ])
    pick = (hashv % len(palette)).astype(int)
    canvas = canvas * 0.62 + palette[pick] * 0.38

    pu = np.mod(X + Y, cell) / cell
    pv = np.mod(X - Y, cell) / cell
    seam = np.logical_or(np.minimum(pu, 1.0 - pu) < 0.032,
                         np.minimum(pv, 1.0 - pv) < 0.032)
    canvas = np.where(seam[..., None], np.array([0.12, 0.12, 0.14]), canvas)

    branch_colors = [
        np.array([0.30, 0.19, 0.12]),
        np.array([0.38, 0.23, 0.14]),
        np.array([0.25, 0.16, 0.11]),
    ]
    blossom_colors = [
        (np.array([1.00, 0.94, 0.95]), np.array([0.97, 0.76, 0.58])),
        (np.array([0.99, 0.86, 0.90]), np.array([0.94, 0.70, 0.52])),
        (np.array([1.00, 0.98, 0.95]), np.array([0.92, 0.72, 0.44])),
    ]

    seeds = [0.06, 0.20, 0.34, 0.48, 0.62, 0.76, 0.90]
    for sx in seeds:
        start_x = sx * width + rng.normal(0.0, width * 0.015)
        start_y = height * rng.uniform(0.99, 1.02)
        draw_branch(canvas, start_x, start_y, -math.pi / 2.0 + rng.normal(0.0, 0.17),
                    height * rng.uniform(0.17, 0.27), 11.0, 6, rng,
                    branch_colors, blossom_colors)

    canvas = canvas * (0.94 + 0.12 * t)
    canvas = np.clip(canvas, 0.0, 1.0)
    write_png(os.path.join(TEX_DIR, "glass_color.png"), canvas)


# Marble and tiles used to be procedural node trees (noise + wave + brick).
# glTF carries no procedural shaders, so those materials reached the engine
# with no colour at all and read as bare white plaster. They are baked into
# tileable images here instead, and get box-projected UVs at a fixed world
# size so the grain stays the same on every pylon, band and portal.
MARBLE_TEX_SPAN = 2.4
TILE_TEX_SPAN = 0.62
MOSAIC_BAND_TEX_SPAN = 0.19

# base material name -> (image file, roughness, world size of one image tile)
TEXTURED_PROCEDURAL = {
    "brown_marble": ("brown_marble_color.png", 0.15, MARBLE_TEX_SPAN),
    "beige_marble": ("beige_marble_color.png", 0.20, MARBLE_TEX_SPAN),
    "dark_glossy_tile": ("dark_glossy_tile_color.png", 0.24, TILE_TEX_SPAN),
    "mosaic_mesh_band": ("mosaic_mesh_band_color.png", 0.46, MOSAIC_BAND_TEX_SPAN),
}


def build_marble_texture(filename, dark_color, light_color, vein_color, seed, size=1024):
    axis = np.arange(size) / size
    X, Y = np.meshgrid(axis, axis)
    rng = np.random.default_rng(seed)
    coarse = fbm(size, rng, 4, 5)
    fine = fbm(size, rng, 12, 3)
    tone = smoothstep(0.28, 0.78, 0.62 * coarse + 0.38 * fine)
    dark_c = np.array(dark_color)
    light_c = np.array(light_color)
    vein_c = np.array(vein_color)
    color = dark_c * (1.0 - tone[..., None]) + light_c * tone[..., None]
    # Two vein families, both warped by the noise so they read as marble and not
    # as stripes. Integer frequencies keep the image seamless across the tile.
    phase_a = (X + Y) * 4.0 * 2.0 * math.pi + 9.0 * coarse
    veins = smoothstep(0.30, 0.0, np.abs(np.sin(phase_a)))
    phase_b = (X - Y) * 7.0 * 2.0 * math.pi + 7.0 * fine
    veins = np.maximum(veins, smoothstep(0.10, 0.0, np.abs(np.sin(phase_b))) * 0.45)
    color = color * (1.0 - veins[..., None] * 0.85) + vein_c * (veins[..., None] * 0.85)
    color = color * (0.97 + 0.06 * fine[..., None])
    write_png(os.path.join(TEX_DIR, filename), np.clip(color, 0.0, 1.0))


def build_tile_texture(filename, color, tiles, gap, seed, size=512):
    axis = (np.arange(size) + 0.5) / size
    X, Y = np.meshgrid(axis, axis)
    rng = np.random.default_rng(seed)
    shade = rng.uniform(0.90, 1.10, (tiles, tiles))
    ids = np.floor(axis * tiles).astype(int) % tiles
    color_arr = np.array(color)
    image = color_arr[None, None, :] * shade[np.ix_(ids, ids)][..., None]
    grain = fbm(size, rng, 16, 3)
    image = image * (0.96 + 0.08 * grain[..., None])
    cx = np.mod(X * tiles, 1.0)
    cy = np.mod(Y * tiles, 1.0)
    grout = (cx < gap) | (cx > 1.0 - gap) | (cy < gap) | (cy > 1.0 - gap)
    image = np.where(grout[..., None], color_arr * 0.55, image)
    write_png(os.path.join(TEX_DIR, filename), np.clip(image, 0.0, 1.0))


def build_material_textures():
    build_marble_texture("brown_marble_color.png", (0.052, 0.024, 0.015),
                        (0.168, 0.083, 0.048), (0.340, 0.205, 0.128), 71)
    build_marble_texture("beige_marble_color.png", (0.455, 0.352, 0.245),
                        (0.790, 0.672, 0.515), (0.905, 0.830, 0.700), 83)
    build_tile_texture("dark_glossy_tile_color.png", (0.048, 0.062, 0.068), 2, 0.035, 91)
    build_tile_texture("mosaic_mesh_band_color.png", (0.026, 0.028, 0.032), 2, 0.055, 97)


def draw_branch(canvas, x, y, angle, length, width, depth, rng, branch_colors, blossom_colors):
    if depth <= 0:
        return
    x2 = x + math.cos(angle) * length
    y2 = y + math.sin(angle) * length
    color = branch_colors[int(rng.integers(0, len(branch_colors)))]
    draw_segment(canvas, x, y, x2, y2, width, color, 1.0)
    if depth <= 2:
        count = int(rng.integers(2, 5))
        for _ in range(count):
            t = rng.uniform(0.3, 1.0)
            bx = x + (x2 - x) * t + rng.normal(0.0, 12.0)
            by = y + (y2 - y) * t + rng.normal(0.0, 12.0)
            petal, core = blossom_colors[int(rng.integers(0, len(blossom_colors)))]
            radius = rng.uniform(0.0055, 0.0115) * canvas.shape[1]
            draw_blossom(canvas, bx, by, radius, petal, core)
    branches = int(rng.integers(2, 4))
    for k in range(branches):
        spread = rng.normal(0.0, 0.42)
        if k == 0:
            spread = -abs(spread)
        new_angle = angle + spread
        draw_branch(canvas, x2, y2, new_angle, length * rng.uniform(0.62, 0.80),
                    width * 0.66, depth - 1, rng, branch_colors, blossom_colors)
    if depth >= 3 and rng.random() < 0.55:
        side = rng.uniform(0.35, 0.75)
        bx = x + (x2 - x) * side
        by = y + (y2 - y) * side
        draw_branch(canvas, bx, by, angle + rng.normal(0.0, 0.7), length * rng.uniform(0.45, 0.62),
                    width * 0.5, depth - 2, rng, branch_colors, blossom_colors)


# ---------------------------------------------------------------- материалы


def load_image(name, filename, non_color):
    path = os.path.join(TEX_DIR, filename)
    image = bpy.data.images.load(path, check_existing=True)
    if non_color:
        image.colorspace_settings.name = "Non-Color"
    else:
        image.colorspace_settings.name = "sRGB"
    image.name = name
    return image


def set_input(node, name, value):
    socket = node.inputs.get(name)
    if socket is not None:
        socket.default_value = value


def new_material(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    bsdf = nodes.get("Principled BSDF")
    return mat, nodes, bsdf


def material_basic(name, color, roughness, metallic, specular=0.5):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", (color[0], color[1], color[2], 1.0))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Specular IOR Level", specular)
    return mat


def material_emission(name, color, strength, roughness=0.35):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", (color[0], color[1], color[2], 1.0))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Emission Color", (color[0], color[1], color[2], 1.0))
    set_input(bsdf, "Emission Strength", strength)
    return mat


def material_textured(name, filename, roughness, bump_strength=0.0, bump_file=None, tint=None):
    mat, nodes, bsdf = new_material(name)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = load_image(name + "_tex", filename, False)
    tex.interpolation = "Linear"
    tex.location = (-600, 200)
    if tint is None:
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        mix = nodes.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.location = (-260, 220)
        mix.inputs["Fac"].default_value = 0.45
        mix.inputs["Color2"].default_value = (tint[0], tint[1], tint[2], 1.0)
        mat.node_tree.links.new(tex.outputs["Color"], mix.inputs["Color1"])
        mat.node_tree.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Specular IOR Level", 0.5)
    if bump_strength > 0.0:
        bump_tex = nodes.new("ShaderNodeTexImage")
        if bump_file is None:
            bump_file = filename
        bump_tex.image = load_image(name + "_bump", bump_file, True)
        bump_tex.interpolation = "Linear"
        bump_tex.location = (-600, -250)
        bump = nodes.new("ShaderNodeBump")
        bump.location = (-300, -200)
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.01
        mat.node_tree.links.new(bump_tex.outputs["Color"], bump.inputs["Height"])
        mat.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_marble(name, filename, roughness):
    # The marble itself is a baked image now; see build_material_textures().
    return material_textured(name, filename, roughness)


def material_plaster(name, color, roughness):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", (color[0], color[1], color[2], 1.0))
    set_input(bsdf, "Roughness", roughness)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-500, -100)
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 4.0
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-250, -150)
    bump.inputs["Strength"].default_value = 0.05
    mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_corrugated(name, color):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", (color[0], color[1], color[2], 1.0))
    set_input(bsdf, "Roughness", 0.42)
    set_input(bsdf, "Metallic", 0.65)
    coord = nodes.new("ShaderNodeTexCoord")
    coord.location = (-700, -100)
    wave = nodes.new("ShaderNodeTexWave")
    wave.location = (-500, -100)
    wave.inputs["Scale"].default_value = 9.0
    wave.inputs["Distortion"].default_value = 0.0
    wave.bands_direction = "X"
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-250, -150)
    bump.inputs["Strength"].default_value = 0.65
    bump.inputs["Distance"].default_value = 0.02
    mat.node_tree.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    mat.node_tree.links.new(wave.outputs["Color"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_tiles(name, filename, roughness):
    # The tile grid is a baked image now; see build_tile_texture().
    return material_textured(name, filename, roughness)


def assign_baked_uvs(span_by_material):
    """Box-projects a UV map on every mesh whose material samples a baked
    image. The projection follows the face normal, so walls, floors and
    arches all keep one texel density and the image tiles seamlessly.

    A mesh that is already unwrapped (the pylon bodies share one UV map with
    their mosaic panels) keeps its own map: the baked marble simply rides the
    same projection instead of replacing the panel layout."""
    for obj in bpy.context.scene.objects:
        if obj.type != "MESH":
            continue
        span = None
        for material in obj.data.materials:
            if material is None:
                continue
            base = material.name.split(".")[0]
            if base in span_by_material:
                span = span_by_material[base]
                break
        if span is None:
            continue
        mesh = obj.data
        layer = mesh.uv_layers.get("UVMap")
        if layer is not None and len(layer.data) == len(mesh.loops):
            continue
        if layer is None:
            layer = mesh.uv_layers.new(name="UVMap")
        to_world = obj.matrix_world
        rotation = to_world.to_3x3()
        for poly in mesh.polygons:
            normal = (rotation @ poly.normal).normalized()
            for loop_index in poly.loop_indices:
                co = to_world @ mesh.vertices[mesh.loops[loop_index].vertex_index].co
                layer.data[loop_index].uv = project_uv(co, normal, span)


def apply_baked_textures():
    """Rebuilds the marble / tile materials of an already authored scene as
    image textures and gives their meshes UVs. Used to patch a .blend that is
    newer than a full build."""
    spans = {}
    for base in TEXTURED_PROCEDURAL:
        filename, roughness, span = TEXTURED_PROCEDURAL[base]
        spans[base] = span
        image = load_image(base + "_tex", filename, False)
        for material in bpy.data.materials:
            if material.name.split(".")[0] != base:
                continue
            material.use_nodes = True
            tree = material.node_tree
            tree.nodes.clear()
            output = tree.nodes.new("ShaderNodeOutputMaterial")
            bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.image = image
            tex.extension = "REPEAT"
            tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            tree.links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
            set_input(bsdf, "Roughness", roughness)
            set_input(bsdf, "Specular IOR Level", 0.5)
    assign_baked_uvs(spans)


def build_materials():
    mats = {}
    mats["mosaic"] = material_textured("mosaic_kazakh", "mosaic_color.png", 0.38,
                                       0.55, "mosaic_height.png")
    mats["floor"] = material_textured("granite_floor", "floor_color.png", 0.10)
    mats["floor_side"] = material_textured("granite_floor_side", "floor_color.png", 0.12,
                                           0.0, None, (0.62, 0.58, 0.55))
    mats["carpet"] = material_textured("granite_carpet", "carpet_color.png", 0.52)
    mats["band"] = material_textured("granite_band", "band_color.png", 0.5)
    mats["brown_marble"] = material_marble("brown_marble", "brown_marble_color.png", 0.15)
    mats["beige_marble"] = material_marble("beige_marble", "beige_marble_color.png", 0.20)
    mats["plaster"] = material_plaster("vault_plaster", (0.962, 0.955, 0.938), 0.55)
    mats["steel"] = material_basic("stainless_steel", (0.760, 0.775, 0.790), 0.22, 1.0)
    mats["steel_dark"] = material_basic("stainless_steel_dark", (0.360, 0.368, 0.378), 0.32, 1.0)
    mats["duct"] = material_corrugated("duct_galvanized", (0.420, 0.435, 0.450))
    mats["dark_tile"] = material_tiles("dark_glossy_tile", "dark_glossy_tile_color.png", 0.24)
    mats["band_dark"] = material_tiles("mosaic_mesh_band", "mosaic_mesh_band_color.png", 0.46)
    mats["concrete"] = material_basic("concrete", (0.235, 0.228, 0.215), 0.78, 0.0)
    mats["ballast"] = material_basic("ballast", (0.180, 0.172, 0.158), 0.92, 0.0)
    mats["rail"] = material_basic("rail_steel", (0.330, 0.310, 0.295), 0.38, 1.0)
    mats["shade"] = material_emission("chandelier_shade", (1.0, 0.905, 0.795), 9.0, 0.3)
    mats["led"] = material_emission("led_strip", (1.0, 0.870, 0.710), 13.0, 0.4)
    mats["niche_led"] = material_emission("niche_led", (1.0, 0.805, 0.585), 14.0, 0.4)
    mats["stair_led"] = material_emission("stair_led", (1.0, 0.900, 0.780), 18.0, 0.4)
    mats["tactile"] = material_basic("tactile_yellow", (0.700, 0.505, 0.045), 0.62, 0.0)
    mats["edge_stone"] = material_basic("platform_edge_stone", (0.470, 0.440, 0.410), 0.35, 0.0)
    mats["glass"] = material_textured("stained_glass", "glass_color.png", 0.15)
    bsdf = mats["glass"].node_tree.nodes["Principled BSDF"]
    tex_node = None
    for node in mats["glass"].node_tree.nodes:
        if node.type == "TEX_IMAGE":
            tex_node = node
    if tex_node is not None:
        mats["glass"].node_tree.links.new(tex_node.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Emission Strength", 2.6)
    set_input(bsdf, "Base Color", (0.05, 0.06, 0.07, 1.0))
    set_input(bsdf, "Roughness", 0.18)
    mats["lead"] = material_basic("glass_lead", (0.085, 0.085, 0.095), 0.45, 0.8)
    mats["dark"] = material_basic("tunnel_dark", (0.012, 0.012, 0.014), 0.9, 0.0)
    return mats


# ---------------------------------------------------------------- геометрия


class MeshBuilder:
    def __init__(self):
        self.vertices = []
        self.faces = []
        self.smooth = []

    def add_face(self, indices, smooth):
        self.faces.append(indices)
        self.smooth.append(smooth)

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
            self.add_face(tuple(base + i for i in quad), smooth)

    def add_prism(self, profile, axis, a0, a1, smooth_sides=True, smooth_caps=False):
        base = len(self.vertices)
        count = len(profile)
        for point in profile:
            self.vertices.append(self._map(point, axis, a0))
        for point in profile:
            self.vertices.append(self._map(point, axis, a1))
        for i in range(count):
            j = (i + 1) % count
            self.add_face((base + i, base + j, base + count + j, base + count + i), smooth_sides)
        cap0 = tuple(base + i for i in range(count))
        cap1 = tuple(base + count + i for i in range(count - 1, -1, -1))
        self.add_face(cap0, smooth_caps)
        self.add_face(cap1, smooth_caps)

    def _map(self, point, axis, value):
        if axis == "x":
            return (value, point[0], point[1])
        if axis == "y":
            return (point[0], value, point[1])
        return (point[0], point[1], value)

    def add_cylinder(self, axis, a0, a1, c1, c2, radius, segments=24):
        profile = []
        for i in range(segments):
            angle = 2.0 * math.pi * i / segments
            profile.append((c1 + radius * math.cos(angle), c2 + radius * math.sin(angle)))
        self.add_prism(profile, axis, a0, a1, True, False)

    def add_cylinder_line(self, p0, p1, radius, segments=8):
        from mathutils import Vector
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
            self.add_face((base + i, base + j, base + segments + j, base + segments + i), True)
        self.add_face(tuple(base + i for i in range(segments)), False)
        self.add_face(tuple(base + segments + i for i in range(segments - 1, -1, -1)), False)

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
            self.add_face((base, base + 1 + s2, base + 1 + s), True)
        for r in range(rings - 2):
            row = base + 1 + r * segments
            row2 = row + segments
            for s in range(segments):
                s2 = (s + 1) % segments
                self.add_face((row + s, row + s2, row2 + s2, row2 + s), True)
        last_row = base + 1 + (rings - 2) * segments
        for s in range(segments):
            s2 = (s + 1) % segments
            self.add_face((last_row + s, last_row + s2, bottom), True)

    def add_arch_spandrel(self, axis, a0, a1, center, half_width, spring, crown, top, segments):
        def point(perp, z, along):
            if axis == "y":
                return (perp, along, z)
            return (along, perp, z)

        base = len(self.vertices)
        for side_index, along in enumerate((a0, a1)):
            for i in range(segments + 1):
                phi = math.pi * i / segments
                perp = center - half_width * math.cos(phi)
                z = spring + (crown - spring) * math.sin(phi)
                self.vertices.append(point(perp, z, along))
                self.vertices.append(point(perp, top, along))
        span = 2 * (segments + 1)
        for i in range(segments):
            f0 = base + 2 * i
            f1 = base + 2 * (i + 1)
            b0 = base + span + 2 * i
            b1 = base + span + 2 * (i + 1)
            self.add_face((f0, f0 + 1, f1 + 1, f1), False)
            self.add_face((b0, b1, b1 + 1, b0 + 1), False)
            self.add_face((f0, b0, b1, f1), True)
        self.add_face((base + 1, base + span + 1, base + span + 2 * segments + 1,
                       base + 2 * segments + 1), False)
        self.add_face((base, base + 1, base + span + 1, base + span), False)
        self.add_face((base + 2 * segments, base + span + 2 * segments,
                       base + span + 2 * segments + 1, base + 2 * segments + 1), False)

    def build(self, name, collection, material, uv_span=None, uv_fn=None, smooth_all=None):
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
        if uv_span is not None or uv_fn is not None:
            layer = mesh.uv_layers.new(name="UVMap")
            for poly in mesh.polygons:
                for loop_index in poly.loop_indices:
                    vert = mesh.vertices[mesh.loops[loop_index].vertex_index]
                    if uv_fn is not None:
                        layer.data[loop_index].uv = uv_fn(vert.co)
                    else:
                        layer.data[loop_index].uv = project_uv(vert.co, poly.normal, uv_span)
        if smooth_all is not None:
            for poly in mesh.polygons:
                poly.use_smooth = smooth_all
        else:
            for index, poly in enumerate(mesh.polygons):
                if index < len(self.smooth):
                    poly.use_smooth = self.smooth[index]
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


def project_uv(co, normal, span):
    nx = abs(normal.x)
    ny = abs(normal.y)
    nz = abs(normal.z)
    if nx >= ny and nx >= nz:
        return (co.y / span, co.z / span)
    if ny >= nx and ny >= nz:
        return (co.x / span, co.z / span)
    return (co.x / span, co.y / span)


def arch_profile(half_width, spring, crown, segments):
    points = []
    for i in range(segments + 1):
        phi = math.pi * i / segments
        points.append((-half_width * math.cos(phi), spring + (crown - spring) * math.sin(phi)))
    return points


def vault_shell_profile(half_width, spring, crown, thickness, segments):
    inner = arch_profile(half_width, spring, crown, segments)
    outer = arch_profile(half_width + thickness, spring, crown + thickness, segments)
    profile = list(inner)
    profile.append((half_width + thickness, spring))
    for point in reversed(outer):
        profile.append(point)
    return profile


def u_ring_profile(half_width, spring, crown, thickness, bottom, segments):
    inner = [(-half_width, bottom), (-half_width, spring)]
    inner.extend(arch_profile(half_width, spring, crown, segments)[1:])
    inner.append((half_width, bottom))
    outer_arch = arch_profile(half_width + thickness, spring, crown + thickness, segments)
    outer = [(half_width + thickness, bottom)]
    outer.extend(reversed(outer_arch))
    outer.append((-half_width - thickness, bottom))
    return inner + outer


def vault_y_at(z, half_width, spring, crown):
    rise = crown - spring
    if rise <= 0.0:
        return half_width
    ratio = (z - spring) / rise
    if ratio >= 1.0:
        return 0.0
    if ratio <= -1.0:
        return half_width
    return half_width * math.sqrt(max(0.0, 1.0 - ratio * ratio))


def end_wall_outline(half_width, spring, crown, base_z, segments, outer_extra):
    points = [(-half_width, base_z)]
    profile = arch_profile(half_width, spring, crown, segments)
    for point in profile:
        points.append((point[0], point[1] + END_WALL_TOP_OVERLAP))
    if outer_extra > 0.0:
        points.append((half_width + outer_extra, spring + END_WALL_TOP_OVERLAP))
        points.append((half_width + outer_extra, base_z))
    else:
        points.append((half_width, base_z))
    return points


def opening_outline(center_y, half_width, spring, crown, base_z, segments):
    points = [(center_y - half_width, base_z), (center_y - half_width, spring)]
    profile = arch_profile(half_width, spring, crown, segments)
    for point in profile[1:]:
        points.append((center_y + point[0], point[1]))
    points.append((center_y + half_width, base_z))
    return points


def build_end_wall(name, x0, x1, center_y, half_width, spring, crown, base_z, segments,
                   outer_extra, mirror, collection, material):
    outline = end_wall_outline(half_width, spring, crown, base_z, segments, outer_extra)
    points = []
    for point in outline:
        x = point[0]
        if mirror:
            x = -x
        points.append((center_y + x, point[1]))
    builder = MeshBuilder()
    builder.add_prism(points, "x", min(x0, x1), max(x0, x1), False, False)
    return builder.build(name, collection, material, MOSAIC_TEX_SPAN)


def cut_end_wall_opening(wall, points, x0, x1):
    builder = MeshBuilder()
    builder.add_prism(points, "x", min(x0, x1), max(x0, x1), False, False)
    cutter = builder.build("wall_cutter_tmp", wall.users_collection[0], None)
    modifier = wall.modifiers.new("opening", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    wall.select_set(True)
    bpy.context.view_layer.objects.active = wall
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def build_end_walls(collections, mats):
    shell = collections["Shell"]
    for end in (1, -1):
        label = "pos"
        if end < 0:
            label = "neg"
        x_wall = end * PLATFORM_HALF_LENGTH
        x0 = min(x_wall, x_wall + END_WALL_THICKNESS)
        x1 = max(x_wall, x_wall + END_WALL_THICKNESS)

        wall = build_end_wall("end_wall_hall_" + label, x0, x1, 0.0, HALL_HALF,
                              HALL_SPRING_Z, HALL_CROWN_Z, END_WALL_BASE_Z,
                              VAULT_SEGMENTS, 0.0, False, shell, mats["mosaic"])
        if end < 0:
            points = opening_outline(0.0, GLASS_WIDTH / 2.0, GLASS_SPRING_Z, GLASS_CROWN_Z,
                                     GLASS_BOTTOM_Z, ARCH_SEGMENTS)
        else:
            points = opening_outline(0.0, STAIR_WIDTH / 2.0, STAIR_TUNNEL_SPRING_Z,
                                     STAIR_TUNNEL_CROWN_Z, END_WALL_BASE_Z + 0.4,
                                     VAULT_SEGMENTS)
        cut_end_wall_opening(wall, points, x0 - 0.5, x1 + 0.5)

        for side in (1, -1):
            side_label = "right"
            if side < 0:
                side_label = "left"
            mirror = False
            if side < 0:
                mirror = True
            wall = build_end_wall("end_wall_side_%s_%s" % (label, side_label), x0, x1,
                                  side * SIDE_HALL_MID, SIDE_HALL_HALF, SIDE_SPRING_Z,
                                  SIDE_CROWN_Z, SIDE_END_WALL_BASE_Z, VAULT_SEGMENTS,
                                  SHELL_THICKNESS + 0.1, mirror, shell, mats["mosaic"])
            points = opening_outline(side * TRACK_CENTER_Y, PORTAL_WIDTH / 2.0,
                                     PORTAL_SPRING_Z, PORTAL_CROWN_Z,
                                     SIDE_END_WALL_BASE_Z + 0.25, 40)
            cut_end_wall_opening(wall, points, x0 - 0.5, x1 + 0.5)


def mark_passage_reveals(obj, material):
    obj.data.materials.append(material)
    index = len(obj.data.materials) - 1
    for poly in obj.data.polygons:
        if abs(poly.normal.x) < 0.9:
            continue
        if abs(poly.center.x) > PLATFORM_HALF_LENGTH - 0.01:
            continue
        poly.material_index = index


def mark_passage_soffit(obj, material):
    obj.data.materials.append(material)
    index = len(obj.data.materials) - 1
    for poly in obj.data.polygons:
        center_y = abs(poly.center.y)
        if center_y > PYLON_Y0 + 0.1 and center_y < PYLON_Y1 - 0.1:
            poly.material_index = index


# ---------------------------------------------------------------- сцена


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    return scene


def make_collection(name):
    collection = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(collection)
    return collection


def build_floor(collections, mats):
    coll = collections["Floor"]
    length_half = PLATFORM_HALF_LENGTH
    builder = MeshBuilder()
    builder.add_box(-length_half, length_half, -PLATFORM_HALF, PLATFORM_HALF, -0.35, 0.0)
    floor = builder.build("floor_platform", coll, mats["floor"], FLOOR_TEX_SPAN)

    builder = MeshBuilder()
    builder.add_box(-length_half, length_half, PLATFORM_HALF - 0.3, PLATFORM_HALF + 0.004,
                    -0.35, 0.02)
    builder.build("floor_edge_right", coll, mats["edge_stone"])
    builder = MeshBuilder()
    builder.add_box(-length_half, length_half, -PLATFORM_HALF - 0.004, -PLATFORM_HALF + 0.3,
                    -0.35, 0.02)
    builder.build("floor_edge_left", coll, mats["edge_stone"])

    side_builder = MeshBuilder()
    side_builder.add_box(-length_half, length_half, SIDE_HALL_Y0, PLATFORM_HALF, 0.0005, 0.004)
    side_floor = side_builder.build("floor_side_strip", coll, mats["floor_side"], FLOOR_TEX_SPAN)
    side_builder = MeshBuilder()
    side_builder.add_box(-length_half, length_half, -PLATFORM_HALF, -SIDE_HALL_Y0, 0.0005, 0.004)
    side_builder.build("floor_side_strip_left", coll, mats["floor_side"], FLOOR_TEX_SPAN)

    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        tactile = MeshBuilder()
        tactile.add_box(-length_half, length_half, TACTILE_Y - TACTILE_WIDTH / 2.0,
                        TACTILE_Y + TACTILE_WIDTH / 2.0, 0.005, TACTILE_Z + 0.006)
        tactile.build("tactile_strip_" + label, coll, mats["tactile"])

    carpet_half = CARPET_DIAGONAL / 2.0
    carpet_mesh = None
    for index, x_center in enumerate(CHANDELIER_X):
        builder = MeshBuilder()
        builder.vertices.extend([
            (0.0, -carpet_half, 0.0),
            (carpet_half, 0.0, 0.0),
            (0.0, carpet_half, 0.0),
            (-carpet_half, 0.0, 0.0),
        ])
        builder.add_face((0, 1, 2, 3), False)
        span = CARPET_TEX_SPAN

        def carpet_uv(co, span=span):
            u = (co.x + co.y) / math.sqrt(2.0) / span + 0.5
            v = (co.y - co.x) / math.sqrt(2.0) / span + 0.5
            return (u, v)

        name = "carpet_%02d" % (index + 1)
        if carpet_mesh is None:
            obj = builder.build(name, coll, mats["carpet"], uv_fn=carpet_uv)
            carpet_mesh = obj.data
        else:
            obj = bpy.data.objects.new(name, carpet_mesh)
            coll.objects.link(obj)
        obj.location = (x_center, CARPET_Y, CARPET_Z)

    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        y_center = side * BAND_RUN_Y
        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, y_center - BAND_RUN_WIDTH / 2.0,
                        y_center + BAND_RUN_WIDTH / 2.0, 0.0, 0.003)

        def band_uv(co, y_center=y_center, side=side):
            u = co.x / BAND_TEX_U
            v = (co.y - (y_center - BAND_RUN_WIDTH / 2.0)) / BAND_TEX_V
            return (u, v)

        builder.build("floor_band_" + label, coll, mats["band"], uv_fn=band_uv)

    return floor, side_floor


def build_shell(collections, mats):
    coll = collections["Shell"]
    roofs = []
    length_half = PLATFORM_HALF_LENGTH

    profile = vault_shell_profile(HALL_HALF, HALL_SPRING_Z, HALL_CROWN_Z, SHELL_THICKNESS, VAULT_SEGMENTS)
    builder = MeshBuilder()
    builder.add_prism(profile, "x", -length_half, length_half, True, False)
    obj = builder.build("vault_central_hall", coll, mats["plaster"])
    roofs.append(obj)

    profile = vault_shell_profile(SIDE_HALL_HALF, SIDE_SPRING_Z, SIDE_CROWN_Z, SHELL_THICKNESS, VAULT_SEGMENTS)
    for side in (1, -1):
        builder = MeshBuilder()
        shifted = [(point[0] + side * SIDE_HALL_MID, point[1]) for point in profile]
        builder.add_prism(shifted, "x", -length_half, length_half, True, False)
        label = "right"
        if side < 0:
            label = "left"
        obj = builder.build("vault_side_" + label, coll, mats["plaster"])
        roofs.append(obj)

        builder = MeshBuilder()
        y_inner = side * (HALL_HALF + SHELL_THICKNESS)
        y_outer = side * (SIDE_HALL_Y0 - SHELL_THICKNESS - 0.05)
        builder.add_box(-length_half, length_half, min(y_inner, y_outer), max(y_inner, y_outer),
                        BAND_Z1 + 0.22, BAND_Z1 + 0.45)
        builder.build("roof_pylon_strip_" + label, coll, mats["plaster"])

    side_wall_height = SIDE_SPRING_Z + SHELL_THICKNESS
    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, side * SIDE_HALL_Y1, side * (SIDE_HALL_Y1 + 0.45),
                        TROUGH_Z - 0.3, side_wall_height)
        builder.build("wall_side_outer_" + label, coll, mats["dark_tile"], 3.0)

        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, side * (SIDE_HALL_Y1 - 0.02),
                        side * (SIDE_HALL_Y1 + 0.4), CABLE_LEDGE_Z - 0.45, CABLE_LEDGE_Z)
        builder.build("cable_ledge_" + label, coll, mats["concrete"])

    return roofs


def build_pylons(collections, mats):
    coll = collections["Pylons"]
    band_coll = collections["Pylons"]
    frames = collections["Arches"]
    length_half = PLATFORM_HALF_LENGTH
    segments = []
    first = PASSAGE_CENTERS[0] - ARCH_HALF
    segments.append((-length_half, first))
    for i in range(N_PASSAGES_PER_SIDE - 1):
        segments.append((PASSAGE_CENTERS[i] + ARCH_HALF, PASSAGE_CENTERS[i + 1] - ARCH_HALF))
    segments.append((PASSAGE_CENTERS[-1] + ARCH_HALF, length_half))

    frame_mesh = None
    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        face_y = side * PYLON_Y0
        back_y = side * PYLON_Y1
        for index, segment in enumerate(segments):
            x0 = segment[0]
            x1 = segment[1]
            builder = MeshBuilder()
            builder.add_box(x0, x1, min(face_y, back_y), max(face_y, back_y), DADO_H, BAND_Z1)
            pylon_obj = builder.build("pylon_%s_%02d" % (label, index + 1), coll,
                                      mats["mosaic"], MOSAIC_TEX_SPAN)
            mark_passage_reveals(pylon_obj, mats["beige_marble"])

            dado_y0 = face_y - side * 0.024
            dado_y1 = back_y
            builder = MeshBuilder()
            builder.add_box(x0, x1, min(dado_y0, dado_y1), max(dado_y0, dado_y1), 0.0, DADO_H)
            builder.build("pylon_dado_%s_%02d" % (label, index + 1), coll, mats["brown_marble"])

            if segment[1] - segment[0] > 0.01:
                band_y0 = face_y - side * BAND_PROUD
                builder = MeshBuilder()
                builder.add_box(x0, x1, min(band_y0, face_y), max(band_y0, face_y), BAND_Z0, BAND_Z1)
                builder.build("pylon_band_%s_%02d" % (label, index + 1), band_coll, mats["band_dark"], 0.9)

        for index, x_center in enumerate(PASSAGE_CENTERS):
            builder = MeshBuilder()
            builder.add_arch_spandrel("y", min(face_y, back_y), max(face_y, back_y), x_center,
                                      ARCH_HALF, ARCH_SPRING_Z, ARCH_CROWN_Z, BAND_Z1, ARCH_SEGMENTS)
            spandrel_obj = builder.build("pylon_spandrel_%s_%02d" % (label, index + 1), coll,
                                         mats["mosaic"], MOSAIC_TEX_SPAN)
            mark_passage_soffit(spandrel_obj, mats["beige_marble"])

            band_y0 = face_y - side * BAND_PROUD
            builder = MeshBuilder()
            builder.add_box(x_center - ARCH_HALF, x_center + ARCH_HALF,
                            min(band_y0, face_y), max(band_y0, face_y),
                            ARCH_CROWN_Z + ARCH_FRAME_WIDTH + 0.01, BAND_Z1)
            builder.build("pylon_band_arch_%s_%02d" % (label, index + 1), band_coll, mats["band_dark"], 0.9)

            profile = u_ring_profile(ARCH_HALF, ARCH_SPRING_Z, ARCH_CROWN_Z, ARCH_FRAME_WIDTH, 0.0,
                                     ARCH_SEGMENTS)
            builder = MeshBuilder()
            builder.add_prism(profile, "y", -ARCH_FRAME_PROUD,
                              ARCH_FRAME_DEPTH - ARCH_FRAME_PROUD, True, False)
            if frame_mesh is None:
                obj = builder.build("arch_frame_%s_%02d" % (label, index + 1), frames,
                                    mats["brown_marble"], 2.2)
                frame_mesh = obj.data
            else:
                obj = bpy.data.objects.new("arch_frame_%s_%02d" % (label, index + 1), frame_mesh)
                frames.objects.link(obj)
            obj.location = (x_center, face_y, 0.0)
            if side < 0:
                obj.rotation_euler = (0.0, 0.0, math.pi)

            builder = MeshBuilder()
            lining = u_ring_profile(ARCH_HALF - 0.012, ARCH_SPRING_Z, ARCH_CROWN_Z - 0.012,
                                    LINING_THICKNESS, 0.0, ARCH_SEGMENTS)
            lining = [(x_center + point[0], point[1]) for point in lining]
            builder.add_prism(lining, "y", min(face_y, back_y), max(face_y, back_y), True, False)
            builder.build("passage_lining_%s_%02d" % (label, index + 1), frames, mats["beige_marble"], 2.0)

            builder = MeshBuilder()
            builder.add_box(x_center - 0.06, x_center + 0.06,
                            min(face_y + side * 0.12, face_y + side * 0.02),
                            max(face_y + side * 0.12, face_y + side * 0.02),
                            ARCH_CROWN_Z - 0.06, ARCH_CROWN_Z - 0.02)
            builder.build("passage_light_%s_%02d" % (label, index + 1), frames, mats["niche_led"])

    builder = MeshBuilder()
    builder.add_box(-length_half, length_half, PYLON_Y0, PYLON_Y1, BAND_Z1, BAND_Z1 + 0.22)
    builder.build("pylon_top_right", coll, mats["plaster"])
    builder = MeshBuilder()
    builder.add_box(-length_half, length_half, -PYLON_Y1, -PYLON_Y0, BAND_Z1, BAND_Z1 + 0.22)
    builder.build("pylon_top_left", coll, mats["plaster"])


def build_cornice(collections, mats):
    coll = collections["Ceiling_Lights"]
    length_half = PLATFORM_HALF_LENGTH
    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        face = side * PYLON_Y0
        outer = side * (PYLON_Y0 - CORNICE_PROUD)
        profile = [
            (min(face, outer), CORNICE_Z0),
            (max(face, outer), CORNICE_Z0 + 0.03),
            (max(face, outer), CORNICE_Z1 - 0.03),
            (min(face, outer), CORNICE_Z1),
        ]
        builder = MeshBuilder()
        builder.add_prism(profile, "x", -length_half, length_half, False, False)
        builder.build("cornice_" + label, coll, mats["steel"])

        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, side * (PYLON_Y0 - 0.13), side * (PYLON_Y0 - 0.07),
                        CORNICE_Z0 - 0.05, CORNICE_Z0 - 0.01)
        builder.build("cornice_led_" + label, coll, mats["led"])

        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, side * (PYLON_Y0 - 0.08), side * (PYLON_Y0 - 0.02),
                        CORNICE_Z1 + 0.005, CORNICE_Z1 + 0.05)
        builder.build("cornice_led_up_" + label, coll, mats["led"])


def build_ducts(collections, mats):
    coll = collections["Ducts"]
    length_half = PLATFORM_HALF_LENGTH
    vault_y = vault_y_at(DUCT_Z, HALL_HALF, HALL_SPRING_Z, HALL_CROWN_Z)
    duct_y = vault_y - DUCT_RADIUS + DUCT_EMBED
    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        builder = MeshBuilder()
        builder.add_cylinder("x", -length_half, length_half, side * duct_y, DUCT_Z,
                             DUCT_RADIUS, 28)
        builder.build("duct_" + label, coll, mats["duct"])

        spacing = 4.0
        count = int(PLATFORM_LENGTH / spacing)
        builder = MeshBuilder()
        for i in range(count + 1):
            x = -length_half + i * spacing
            builder.add_box(x - 0.03, x + 0.03, side * (duct_y + 0.06), side * (vault_y + 0.08),
                            DUCT_Z - 0.05, DUCT_Z + 0.05)
        builder.build("duct_hangers_" + label, coll, mats["steel_dark"])
    return duct_y


def build_chandeliers(collections, mats):
    coll = collections["Chandeliers"]
    bottom = CHANDELIER_BOTTOM_Z
    shade_radius = CHANDELIER_SHADE_RADIUS
    hub_z = bottom + 0.78
    steel = MeshBuilder()
    steel.add_cylinder("z", HALL_CROWN_Z - 0.15, hub_z + 0.1, 0.0, 0.0, 0.028, 12)
    steel.add_sphere((0.0, 0.0, hub_z), 0.17, 20, 12)
    steel.add_cylinder("z", hub_z - 0.42, hub_z, 0.0, 0.0, 0.045, 12)
    shades = MeshBuilder()
    radii = [0.60, 0.45]
    heights = [bottom + shade_radius + 0.02, bottom + 0.42]
    counts = [7, 7]
    for ring_index in range(2):
        count = counts[ring_index]
        for i in range(count):
            angle = 2.0 * math.pi * i / count + ring_index * math.pi / count
            x = radii[ring_index] * math.cos(angle)
            y = radii[ring_index] * math.sin(angle)
            z = heights[ring_index]
            shades.add_sphere((x, y, z), shade_radius, 18, 12)
            top = (x * 0.35, y * 0.35, hub_z - 0.12)
            steel.add_cylinder_line(top, (x, y, z + shade_radius * 0.9), 0.012, 8)
    steel_obj = steel.build("chandelier_steel_master", coll, mats["steel"])
    shade_obj = shades.build("chandelier_shades_master", coll, mats["shade"])
    steel_obj.location = (CHANDELIER_X[0], 0.0, 0.0)
    shade_obj.location = (CHANDELIER_X[0], 0.0, 0.0)
    chandeliers = [steel_obj, shade_obj]
    for index in range(1, len(CHANDELIER_X)):
        name_s = "chandelier_steel_%02d" % (index + 1)
        name_h = "chandelier_shades_%02d" % (index + 1)
        obj_s = bpy.data.objects.new(name_s, steel_obj.data)
        obj_h = bpy.data.objects.new(name_h, shade_obj.data)
        coll.objects.link(obj_s)
        coll.objects.link(obj_h)
        obj_s.location = (CHANDELIER_X[index], 0.0, 0.0)
        obj_h.location = (CHANDELIER_X[index], 0.0, 0.0)
        chandeliers.append(obj_s)
        chandeliers.append(obj_h)
    return chandeliers


def build_track(collections, mats):
    coll = collections["Track"]
    length_half = PLATFORM_HALF_LENGTH
    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, side * PLATFORM_HALF, side * TROUGH_OUTER_Y,
                        TROUGH_Z - 0.25, BALLAST_TOP_Z)
        builder.build("track_ballast_" + label, coll, mats["ballast"])

        builder = MeshBuilder()
        builder.add_box(-length_half, length_half, side * PLATFORM_HALF, side * (PLATFORM_HALF + 0.25),
                        TROUGH_Z - 0.3, 0.0)
        builder.build("platform_edge_wall_" + label, coll, mats["edge_stone"])

        count = int(PLATFORM_LENGTH / SLEEPER_PITCH)
        builder = MeshBuilder()
        for i in range(count + 1):
            x = -length_half + SLEEPER_PITCH * (i + 0.5)
            builder.add_box(x - 0.13, x + 0.13, side * (TRACK_CENTER_Y - SLEEPER_LENGTH / 2.0),
                            side * (TRACK_CENTER_Y + SLEEPER_LENGTH / 2.0),
                            SLEEPER_TOP_Z - SLEEPER_THICKNESS, SLEEPER_TOP_Z)
        builder.build("sleepers_" + label, coll, mats["concrete"])

        rail_profile = [
            (-RAIL_FOOT_WIDTH / 2.0, 0.0),
            (RAIL_FOOT_WIDTH / 2.0, 0.0),
            (RAIL_FOOT_WIDTH / 2.0, 0.022),
            (0.030, 0.055),
            (0.030, RAIL_HEIGHT - 0.040),
            (0.036, RAIL_HEIGHT - 0.020),
            (0.036, RAIL_HEIGHT - 0.004),
            (0.028, RAIL_HEIGHT),
            (-0.028, RAIL_HEIGHT),
            (-0.036, RAIL_HEIGHT - 0.004),
            (-0.036, RAIL_HEIGHT - 0.020),
            (-0.030, RAIL_HEIGHT - 0.040),
            (-0.030, 0.055),
            (-RAIL_FOOT_WIDTH / 2.0, 0.022),
        ]
        for rail_side in (RAIL_Y_INNER, RAIL_Y_OUTER):
            builder = MeshBuilder()
            profile = [(side * (rail_side + point[0]), SLEEPER_TOP_Z + point[1]) for point in rail_profile]
            builder.add_prism(profile, "x", -length_half, length_half, True, False)
            builder.build("rail_%s_%03d" % (label, int(rail_side * 100)), coll, mats["rail"])


def arch_height_at(y, half_width, spring, crown):
    if abs(y) >= half_width:
        return spring
    ratio = abs(y) / half_width
    return spring + (crown - spring) * math.sqrt(max(0.0, 1.0 - ratio * ratio))


def arch_half_width_at(z, half_width, spring, crown):
    if z <= spring:
        return half_width
    if z >= crown:
        return 0.0
    ratio = (z - spring) / (crown - spring)
    return half_width * math.sqrt(max(0.0, 1.0 - ratio * ratio))


def build_stained_glass_end(collections, mats):
    coll = collections["EndWall_Stained_Glass"]
    shell = collections["Shell"]
    x_wall = -PLATFORM_HALF_LENGTH
    thickness = END_WALL_THICKNESS

    builder = MeshBuilder()
    builder.add_box(x_wall, x_wall + thickness, -GLASS_WIDTH / 2.0, GLASS_WIDTH / 2.0,
                    0.0, GLASS_BOTTOM_Z)
    builder.build("end_wall_sill", coll, mats["brown_marble"])

    glass_x0 = x_wall + 0.22
    glass_x1 = glass_x0 + GLASS_PANEL_THICKNESS
    outline = [(-GLASS_WIDTH / 2.0, GLASS_BOTTOM_Z)]
    for i in range(ARCH_SEGMENTS + 1):
        phi = math.pi * i / ARCH_SEGMENTS
        outline.append((-GLASS_WIDTH / 2.0 * math.cos(phi),
                        GLASS_SPRING_Z + (GLASS_CROWN_Z - GLASS_SPRING_Z) * math.sin(phi)))
    outline.append((GLASS_WIDTH / 2.0, GLASS_BOTTOM_Z))

    def glass_uv(co):
        u = (co.y + GLASS_WIDTH / 2.0) / GLASS_WIDTH
        v = (co.z - GLASS_BOTTOM_Z) / (GLASS_CROWN_Z - GLASS_BOTTOM_Z)
        return (u, v)

    builder = MeshBuilder()
    builder.add_prism(outline, "x", glass_x0, glass_x1, False, False)
    builder.build("stained_glass_panel", coll, mats["glass"], uv_fn=glass_uv)

    frame = u_ring_profile(GLASS_WIDTH / 2.0, GLASS_SPRING_Z, GLASS_CROWN_Z, 0.16,
                           GLASS_BOTTOM_Z, ARCH_SEGMENTS)
    builder = MeshBuilder()
    builder.add_prism(frame, "x", x_wall, glass_x0 + 0.02, True, False)
    builder.build("glass_marble_frame", coll, mats["brown_marble"], 2.2)

    builder = MeshBuilder()
    spacing = 0.95
    count = int(GLASS_WIDTH / spacing)
    for i in range(1, count):
        y = -GLASS_WIDTH / 2.0 + i * spacing
        top_z = arch_height_at(y, GLASS_WIDTH / 2.0, GLASS_SPRING_Z, GLASS_CROWN_Z)
        builder.add_box(glass_x1 - 0.01, glass_x1 + 0.05,
                        y - GLASS_MULLION_W / 2.0, y + GLASS_MULLION_W / 2.0,
                        GLASS_BOTTOM_Z, top_z)
    level = GLASS_BOTTOM_Z + 0.95
    while level < GLASS_CROWN_Z:
        half = arch_half_width_at(level, GLASS_WIDTH / 2.0, GLASS_SPRING_Z, GLASS_CROWN_Z)
        builder.add_box(glass_x1 - 0.01, glass_x1 + 0.045, -half, half,
                        level - 0.022, level + 0.022)
        level += 0.95
    builder.build("glass_mullions", coll, mats["lead"])

    builder = MeshBuilder()
    builder.add_box(glass_x1 + 0.02, glass_x1 + 0.07, -GLASS_WIDTH / 2.0, GLASS_WIDTH / 2.0,
                    GLASS_BOTTOM_Z, GLASS_BOTTOM_Z + 0.06)
    builder.build("glass_sill_cap", coll, mats["steel"])


def build_stairs(collections, mats):
    coll = collections["Stairs"]
    shell = collections["Shell"]
    x_start = PLATFORM_HALF_LENGTH
    y0 = -STAIR_WIDTH / 2.0
    y1 = STAIR_WIDTH / 2.0

    builder = MeshBuilder()
    builder.add_box(x_start - 0.25, x_start + 0.25, y0, y1, -0.4, 0.02)
    builder.build("stair_threshold", coll, mats["floor"], FLOOR_TEX_SPAN)

    steps = MeshBuilder()
    for i in range(STAIR_STEPS):
        x0 = x_start + i * STAIR_TREAD
        steps.add_box(x0, x0 + STAIR_TREAD, y0, y1, -0.4, (i + 1) * STAIR_RISE)
    steps.build("stair_steps", coll, mats["beige_marble"], 2.0)

    nose = MeshBuilder()
    for i in range(STAIR_STEPS):
        x0 = x_start + i * STAIR_TREAD
        z1 = (i + 1) * STAIR_RISE
        nose.add_box(x0 - 0.012, x0 + 0.012, y0, y1, z1 - 0.02, z1 + 0.004)
    nose.build("stair_nosing", coll, mats["steel"])

    top = STAIR_STEPS * STAIR_RISE
    x_top = x_start + STAIR_STEPS * STAIR_TREAD
    x_end = x_top + STAIR_TUNNEL_LENGTH

    builder = MeshBuilder()
    builder.add_box(x_top, x_end, y0, y1, -0.4, top)
    builder.build("stair_landing", coll, mats["beige_marble"], 2.0)

    profile = vault_shell_profile(STAIR_WIDTH / 2.0, STAIR_TUNNEL_SPRING_Z,
                                  STAIR_TUNNEL_CROWN_Z, SHELL_THICKNESS, VAULT_SEGMENTS)
    builder = MeshBuilder()
    builder.add_prism(profile, "x", x_start, x_end, True, False)
    obj = builder.build("vault_stair_tunnel", shell, mats["beige_marble"], 2.4)
    ROOF_OBJECTS.append(obj)

    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        builder = MeshBuilder()
        builder.add_box(x_start, x_end, side * STAIR_WIDTH / 2.0, side * (STAIR_WIDTH / 2.0 + 0.45),
                        -1.2, STAIR_TUNNEL_SPRING_Z)
        builder.build("stair_tunnel_wall_" + label, shell, mats["beige_marble"], 2.4)
        builder = MeshBuilder()
        builder.add_box(x_top + 0.3, x_end - 1.0, side * (STAIR_WIDTH / 2.0 - 0.10),
                        side * (STAIR_WIDTH / 2.0 - 0.02), 0.9, 3.9)
        builder.build("stair_tunnel_mosaic_" + label, shell, mats["mosaic"], MOSAIC_TEX_SPAN)

    builder = MeshBuilder()
    builder.add_box(x_start, x_end, y0, y1, -0.6, -0.4)
    builder.build("stair_floor_base", coll, mats["concrete"])

    builder = MeshBuilder()
    builder.add_box(x_end, x_end + 0.4, y0, y1, -0.6, STAIR_TUNNEL_CROWN_Z + 0.4)
    builder.build("stair_tunnel_cap", coll, mats["dark"])

    lights = collections["Ceiling_Lights"]
    for i in range(5):
        x = x_start + 4.0 + i * 3.2
        builder = MeshBuilder()
        builder.add_cylinder("z", STAIR_TUNNEL_CROWN_Z - 0.05, STAIR_TUNNEL_CROWN_Z + 0.02,
                             0.0, 0.0, 0.3, 24)
        obj = builder.build("stair_ceiling_light_%02d" % (i + 1), lights, mats["stair_led"])
        obj.location = (x, 0.0, 0.0)
    return x_end


def build_end_portals(collections, mats):
    shell = collections["Shell"]
    track = collections["Track"]
    for end in (1, -1):
        end_label = "pos"
        if end < 0:
            end_label = "neg"
        x_wall = end * PLATFORM_HALF_LENGTH
        x_ring = x_wall - end * 0.09
        ring_a = min(x_wall, x_ring)
        ring_b = max(x_wall, x_ring)
        x0 = x_wall + end * END_WALL_THICKNESS
        x1 = x_wall + end * (END_WALL_THICKNESS + PORTAL_TUNNEL_LENGTH)
        tunnel_a = min(x0, x1)
        tunnel_b = max(x0, x1)

        for side in (1, -1):
            side_label = "right"
            if side < 0:
                side_label = "left"
            label = end_label + "_" + side_label
            center_y = side * TRACK_CENTER_Y
            p_left = center_y - PORTAL_WIDTH / 2.0
            p_right = center_y + PORTAL_WIDTH / 2.0

            niche_y = side * (SIDE_HALL_Y0 + 1.25)
            niche = u_ring_profile(0.55, 1.7, 2.5, 0.14, 0.15, 32)
            niche = [(niche_y + point[0], point[1]) for point in niche]
            builder = MeshBuilder()
            builder.add_prism(niche, "x", ring_a, ring_b, True, False)
            builder.build("end_niche_" + label, shell, mats["brown_marble"], 2.0)

            ring = u_ring_profile(PORTAL_WIDTH / 2.0 + 0.01, PORTAL_SPRING_Z,
                                  PORTAL_CROWN_Z + 0.01, 0.45, TROUGH_Z - 0.2, 40)
            ring = [(center_y + point[0], point[1]) for point in ring]
            builder = MeshBuilder()
            builder.add_prism(ring, "x", ring_a, ring_b, True, False)
            builder.build("portal_ring_" + label, shell, mats["brown_marble"], 2.0)

            builder = MeshBuilder()
            builder.add_box(tunnel_a, tunnel_b, p_left, p_right, TROUGH_Z - 0.2, TROUGH_Z + 0.05)
            builder.build("portal_tunnel_floor_" + label, track, mats["dark_tile"], 1.5)
            for wall_side in (1, -1):
                tag = "a"
                if wall_side < 0:
                    tag = "b"
                builder = MeshBuilder()
                builder.add_box(tunnel_a, tunnel_b,
                                center_y + wall_side * PORTAL_WIDTH / 2.0,
                                center_y + wall_side * (PORTAL_WIDTH / 2.0 + 0.35),
                                TROUGH_Z - 0.2, PORTAL_SPRING_Z)
                builder.build("portal_tunnel_wall_%s_%s" % (label, tag), track,
                              mats["dark_tile"], 1.5)

            tunnel_profile = vault_shell_profile(PORTAL_WIDTH / 2.0, PORTAL_SPRING_Z,
                                                 PORTAL_CROWN_Z, 0.3, 40)
            tunnel_profile = [(center_y + point[0], point[1]) for point in tunnel_profile]
            builder = MeshBuilder()
            builder.add_prism(tunnel_profile, "x", tunnel_a, tunnel_b, True, False)
            builder.build("portal_tunnel_vault_" + label, track, mats["dark_tile"], 1.5)

            cap_a = min(x1, x1 + end * 0.3)
            cap_b = max(x1, x1 + end * 0.3)
            builder = MeshBuilder()
            builder.add_box(cap_a, cap_b, p_left - 0.4, p_right + 0.4,
                            TROUGH_Z - 0.4, PORTAL_CROWN_Z + 0.4)
            builder.build("portal_cap_" + label, track, mats["dark"])


ROOF_OBJECTS = []


# ---------------------------------------------------------------- свет


def add_area_light(name, location, direction, size_x, size_y, energy, color, collection):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = size_x
    data.size_y = size_y
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    vector = mathutils_vector(direction)
    obj.rotation_euler = vector.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return obj


def mathutils_vector(values):
    from mathutils import Vector
    return Vector(values)


def add_point_light(name, location, energy, color, radius, collection):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    collection.objects.link(obj)
    return obj


def build_lights(collections):
    coll = collections["Ceiling_Lights"]
    length = PLATFORM_LENGTH - 4.0
    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        add_area_light("light_cornice_" + label,
                       (0.0, side * (PYLON_Y0 - 0.18), CORNICE_Z1 + 0.08),
                       (0.0, -side * 0.5, 1.0), length, 0.22, 3400.0, (1.0, 0.918, 0.828), coll)
        add_area_light("light_duct_spill_" + label,
                       (0.0, side * (PYLON_Y0 - 0.75), 4.55),
                       (0.0, -side * 0.35, -1.0), length, 0.22, 320.0, (1.0, 0.880, 0.760), coll)

    for index, x_center in enumerate(PASSAGE_CENTERS):
        for side in (1, -1):
            label = "right"
            if side < 0:
                label = "left"
            add_point_light("light_passage_%s_%02d" % (label, index + 1),
                            (x_center, side * (PYLON_Y0 + PYLON_THICKNESS * 0.5), 3.75),
                            26.0, (1.0, 0.760, 0.535), 0.35, coll)

    for index, x_center in enumerate(CHANDELIER_X):
        add_point_light("light_chandelier_%02d" % (index + 1),
                        (x_center, 0.0, CHANDELIER_BOTTOM_Z + 0.85),
                        105.0, (1.0, 0.870, 0.710), 0.55, coll)

    for side in (1, -1):
        label = "right"
        if side < 0:
            label = "left"
        add_area_light("light_side_hall_" + label,
                       (0.0, side * SIDE_HALL_MID, SIDE_CROWN_Z - 0.1),
                       (0.0, 0.0, -1.0), length - 6.0, 0.45, 1250.0, (1.0, 0.905, 0.800), coll)
        add_area_light("light_side_cornice_" + label,
                       (0.0, side * (SIDE_HALL_Y0 + 0.2), 4.55),
                       (0.0, side * 0.35, 1.0), length - 8.0, 0.18, 900.0,
                       (1.0, 0.900, 0.790), coll)
        add_area_light("light_side_edge_" + label,
                       (0.0, side * (SIDE_HALL_Y0 + 1.1), 4.35),
                       (0.0, side * 0.6, -1.0), length - 6.0, 0.25, 420.0,
                       (1.0, 0.905, 0.800), coll)

    add_area_light("light_glass_back", (-PLATFORM_HALF_LENGTH - 2.2, 0.0, 3.0),
                   (1.0, 0.0, 0.0), 8.0, 6.0, 320.0, (0.72, 0.86, 1.0), coll)

    for index in range(5):
        x = PLATFORM_HALF_LENGTH + 3.0 + index * 3.2
        add_point_light("light_stair_%02d" % (index + 1), (x, 0.0, STAIR_TUNNEL_CROWN_Z - 0.25),
                        130.0, (1.0, 0.900, 0.780), 0.3, coll)

    add_area_light("light_stair_entrance", (PLATFORM_HALF_LENGTH + 1.2, 0.0, 3.2),
                   (-1.0, 0.0, 0.15), 6.0, 3.0, 160.0, (1.0, 0.890, 0.760), coll)

    for end in (1, -1):
        label = "neg"
        if end > 0:
            label = "pos"
        add_point_light("light_portal_" + label,
                        (end * (PLATFORM_HALF_LENGTH + 5.0), TRACK_CENTER_Y, 2.2),
                        60.0, (0.55, 0.70, 1.0), 0.6, coll)
        add_point_light("light_end_hall_" + label,
                        (end * (PLATFORM_HALF_LENGTH - 1.0), 0.0, 5.2),
                        70.0, (1.0, 0.880, 0.750), 0.6, coll)

    plan_light = add_area_light("light_plan_fill", (0.0, 0.0, 11.0), (0.0, 0.0, -1.0),
                                PLATFORM_LENGTH + 12.0, PLATFORM_WIDTH + 18.0, 14000.0,
                                (1.0, 0.965, 0.930), coll)
    plan_light.visible_camera = False


# ---------------------------------------------------------------- камеры


def add_camera(name, location, target, lens, collection):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    from mathutils import Vector
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return obj


def build_cameras(collections):
    coll = collections["Cameras"]
    add_camera("cam_01", (26.0, 0.0, 1.65), (-PLATFORM_HALF_LENGTH, 0.0, 2.6), 30.0, coll)
    add_camera("cam_02", (-31.0, 0.9, 1.65), (18.0, -0.4, 4.2), 26.0, coll)
    add_camera("cam_03", (-2.0, 8.55, 1.65), (46.0, 11.6, 2.4), 24.0, coll)
    add_camera("cam_04", (12.5, -3.6, 1.72), (-6.0, 1.2, 2.6), 19.0, coll)
    add_camera("cam_05", (44.0, 0.0, 1.7), (58.0, 0.0, 3.6), 22.0, coll)
    cam = add_camera("cam_06", (0.0, 0.0, 60.0), (0.0, 0.0, 0.0), 50.0, coll)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 112.0

    add_camera("fix_01_overview", (-95.0, -55.0, 42.0), (0.0, 0.0, 2.0), 30.0, coll)
    add_camera("fix_02_end_wall_neg", (-38.0, 0.0, 1.7), (-PLATFORM_HALF_LENGTH, 0.0, 3.8), 18.0, coll)
    add_camera("fix_03_end_wall_pos", (40.0, 0.0, 1.7), (PLATFORM_HALF_LENGTH, 0.0, 3.8), 18.0, coll)
    add_camera("fix_04_end_wall_neg_out", (-76.0, -7.0, 11.0), (-PLATFORM_HALF_LENGTH, 0.0, 4.5), 30.0, coll)
    add_camera("fix_05_passage", (0.0, 1.2, 1.7), (0.0, PYLON_Y1, 2.0), 22.0, coll)
    add_camera("fix_06_side_tunnel_left", (-18.0, -12.0, 2.0), (30.0, -11.8, 3.4), 24.0, coll)
    add_camera("fix_07_end_wall_side_left", (-40.0, -TRACK_CENTER_Y, 2.2),
               (-PLATFORM_HALF_LENGTH, -TRACK_CENTER_Y, 3.4), 18.0, coll)


def setup_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.015
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 6
    scene.cycles.transparent_max_bounces = 6
    scene.cycles.sample_clamp_indirect = 8.0
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.25
    world = bpy.data.worlds.new("station_world")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.004, 0.005, 0.007, 1.0)
    background.inputs["Strength"].default_value = 0.35
    try:
        scene.cycles.device = "GPU"
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for device in prefs.devices:
            device.use = device.type == "OPTIX"
        scene.cycles.denoiser = "OPTIX"
    except Exception as error:
        print("GPU недоступен, используется CPU: " + str(error))
        scene.cycles.device = "CPU"


# ---------------------------------------------------------------- проверки


def object_dimensions(name):
    obj = bpy.data.objects.get(name)
    if obj is None:
        return (0.0, 0.0, 0.0)
    mesh = obj.data
    xs = [vertex.co.x for vertex in mesh.vertices]
    ys = [vertex.co.y for vertex in mesh.vertices]
    zs = [vertex.co.z for vertex in mesh.vertices]
    return (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))


def run_checks(report_lines):
    floor = bpy.data.objects.get("floor_platform")
    length = 0.0
    width = 0.0
    if floor is not None:
        length, width, _ = object_dimensions("floor_platform")

    rail_centers = []
    for obj in bpy.data.objects:
        if obj.name.startswith("rail_right_"):
            ys = [vertex.co.y for vertex in obj.data.vertices]
            rail_centers.append(sum(ys) / len(ys))
    track_spacing = 0.0
    rail_gauge = 0.0
    if len(rail_centers) == 2:
        track_spacing = abs(rail_centers[0] + rail_centers[1])
        rail_gauge = abs(rail_centers[0] - rail_centers[1])

    passage_count = 0
    for obj in bpy.data.objects:
        if obj.name.startswith("arch_frame_"):
            passage_count += 1

    chandelier_count = 0
    for obj in bpy.data.objects:
        if obj.name.startswith("chandelier_steel_"):
            chandelier_count += 1

    vertices = 0
    polygons = 0
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            vertices += len(obj.data.vertices)
            polygons += len(obj.data.polygons)

    vault_points = []
    for name in ("vault_central_hall", "vault_side_left", "vault_side_right"):
        obj = bpy.data.objects.get(name)
        if obj is None:
            continue
        for vertex in obj.data.vertices:
            point = obj.matrix_world @ vertex.co
            vault_points.append(point)
    vault_y_min = 0.0
    vault_y_max = 0.0
    vault_x_min = 0.0
    vault_x_max = 0.0
    if len(vault_points) > 0:
        vault_y_min = min(point.y for point in vault_points)
        vault_y_max = max(point.y for point in vault_points)
        vault_x_min = min(point.x for point in vault_points)
        vault_x_max = max(point.x for point in vault_points)

    left_vault = bpy.data.objects.get("vault_side_left")
    right_vault = bpy.data.objects.get("vault_side_right")
    left_max = 0.0
    right_min = 0.0
    if left_vault is not None:
        left_max = max((left_vault.matrix_world @ vertex.co).y for vertex in left_vault.data.vertices)
    if right_vault is not None:
        right_min = min((right_vault.matrix_world @ vertex.co).y for vertex in right_vault.data.vertices)

    mosaic_inside = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        for poly in obj.data.polygons:
            material = None
            if poly.material_index < len(obj.data.materials):
                material = obj.data.materials[poly.material_index]
            if material is None:
                continue
            if material.name != "mosaic_kazakh":
                continue
            center = obj.matrix_world @ poly.center
            if abs(center.y) < PYLON_Y0 + 0.1:
                continue
            if abs(center.y) > PYLON_Y1 - 0.1:
                continue
            if center.z > ARCH_CROWN_Z:
                continue
            inside = False
            for x_center in PASSAGE_CENTERS:
                if abs(center.x - x_center) < ARCH_HALF + 0.05:
                    inside = True
            if inside:
                mosaic_inside += 1

    open_load = 0
    open_cladding = 0
    open_details = []
    for collection_name in ("Shell", "Pylons"):
        collection = bpy.data.collections.get(collection_name)
        if collection is None:
            continue
        for obj in collection.objects:
            if obj.type != "MESH":
                continue
            mesh = bmesh.new()
            mesh.from_mesh(obj.data)
            count = 0
            for edge in mesh.edges:
                if len(edge.link_faces) != 2:
                    count += 1
            mesh.free()
            if count == 0:
                continue
            if "spandrel" in obj.name:
                open_cladding += count
            else:
                open_load += count
                open_details.append(obj.name + " " + str(count))

    shell = bpy.data.collections.get("Shell")
    shell_pos_y = 0.0
    shell_neg_y = 0.0
    shell_pos_z = 0.0
    shell_neg_z = 0.0
    if shell is not None:
        for obj in shell.objects:
            if obj.type != "MESH":
                continue
            for vertex in obj.data.vertices:
                point = obj.matrix_world @ vertex.co
                if point.y > 0.01:
                    shell_pos_y = max(shell_pos_y, point.y)
                    shell_pos_z = max(shell_pos_z, point.z)
                if point.y < -0.01:
                    shell_neg_y = min(shell_neg_y, point.y)
                    shell_neg_z = max(shell_neg_z, point.z)

    report_lines.append("ПРОВЕРКА ГАБАРИТОВ")
    report_lines.append("Длина платформы: %.3f м (норматив 104.000)" % length)
    report_lines.append("Ширина платформы: %.3f м (норматив 19.800)" % width)
    report_lines.append("Ширина зала в свету: %.3f м" % (2.0 * HALL_HALF))
    report_lines.append("Расстояние между осями путей: %.3f м (норматив 25.000)" % track_spacing)
    report_lines.append("Ширина колеи: %.3f м (норматив 1.520)" % rail_gauge)
    report_lines.append("Проходы: %d (норматив 14)" % passage_count)
    report_lines.append("Люстры: %d (норматив 7)" % chandelier_count)
    report_lines.append("Вершина свода зала: %.3f м" % HALL_CROWN_Z)
    report_lines.append("Перекрытие сводами: X %.3f ... %.3f, Y %.3f ... %.3f, ширина %.3f м (норматив %.3f)" %
                        (vault_x_min, vault_x_max, vault_y_min, vault_y_max,
                         vault_y_max - vault_y_min, 2.0 * (SIDE_HALL_Y1 + SHELL_THICKNESS)))
    report_lines.append("Боковой свод слева: Y до %.3f, справа: Y от %.3f" % (left_max, right_min))
    report_lines.append("Мозаичных граней внутри проходов: %d (норматив 0)" % mosaic_inside)
    report_lines.append("Незамкнутых рёбер в несущих мешах Shell и Pylons: %d (норматив 0)" % open_load)
    report_lines.append("Открытых кромок на накладных спандрелях: %d (скрыты стеной)" % open_cladding)
    report_lines.append("Симметрия оболочки: край +Y %.3f, край -Y %.3f, верх +Y %.3f, верх -Y %.3f" %
                        (shell_pos_y, shell_neg_y, shell_pos_z, shell_neg_z))
    for line in open_details:
        report_lines.append("  открытые рёбра: " + line)
    report_lines.append("Объектов: %d" % len(bpy.data.objects))
    report_lines.append("Полигонов: %d" % polygons)
    report_lines.append("Вершин: %d" % vertices)

    ok = True
    if abs(length - PLATFORM_LENGTH) > 0.01:
        ok = False
        report_lines.append("ОШИБКА: длина платформы не совпадает")
    if abs(width - PLATFORM_WIDTH) > 0.01:
        ok = False
        report_lines.append("ОШИБКА: ширина платформы не совпадает")
    if abs(track_spacing - TRACK_SPACING) > 0.01:
        ok = False
        report_lines.append("ОШИБКА: расстояние между осями путей не совпадает")
    if passage_count != 2 * N_PASSAGES_PER_SIDE:
        ok = False
        report_lines.append("ОШИБКА: число проходов не совпадает")
    if chandelier_count != CHANDELIER_COUNT:
        ok = False
        report_lines.append("ОШИБКА: число люстр не совпадает")
    if abs((vault_y_max - vault_y_min) - 2.0 * (SIDE_HALL_Y1 + SHELL_THICKNESS)) > 0.01:
        ok = False
        report_lines.append("ОШИБКА: своды не перекрывают всю ширину станции")
    if left_max > 0.0 or right_min < 0.0:
        ok = False
        report_lines.append("ОШИБКА: боковые своды не разнесены на разные стороны")
    if abs(vault_x_max - PLATFORM_HALF_LENGTH) > 0.01 or abs(vault_x_min + PLATFORM_HALF_LENGTH) > 0.01:
        ok = False
        report_lines.append("ОШИБКА: своды не перекрывают всю длину станции")
    if mosaic_inside != 0:
        ok = False
        report_lines.append("ОШИБКА: мозаика осталась внутри проходов")
    if open_load != 0:
        ok = False
        report_lines.append("ОШИБКА: есть незамкнутые рёбра в несущих мешах")
    if abs(shell_pos_y + shell_neg_y) > 0.01 or abs(shell_pos_z - shell_neg_z) > 0.01:
        ok = False
        report_lines.append("ОШИБКА: оболочка не симметрична относительно Y = 0")
    if ok:
        report_lines.append("ИТОГ: все проверки пройдены")
    else:
        report_lines.append("ИТОГ: есть расхождения")
    return ok


# ---------------------------------------------------------------- рендер


def render_views():
    scene = bpy.context.scene
    if not os.path.isdir(RENDER_DIR):
        os.makedirs(RENDER_DIR)
    names = ["cam_01", "cam_02", "cam_03", "cam_04", "cam_05", "cam_06"]
    hidden = []
    for index, name in enumerate(names):
        camera = bpy.data.objects.get(name)
        if camera is None:
            continue
        if name == "cam_06":
            for obj in bpy.data.objects:
                if obj.name.startswith("vault_") or obj.name.startswith("chandelier_"):
                    hidden.append(obj)
                    obj.hide_render = True
                if obj.name.startswith("pylon_spandrel"):
                    hidden.append(obj)
                    obj.hide_render = True
                if obj.name.startswith("pylon_top"):
                    hidden.append(obj)
                    obj.hide_render = True
        scene.camera = camera
        path = os.path.join(RENDER_DIR, name + ".png")
        scene.render.filepath = path
        start = time.time()
        print("Рендер: " + name)
        bpy.ops.render.render(write_still=True)
        print("  готово за %.1f с" % (time.time() - start))
        for obj in hidden:
            obj.hide_render = False
        hidden = []


def render_fix_views():
    scene = bpy.context.scene
    if not os.path.isdir(RENDER_DIR):
        os.makedirs(RENDER_DIR)
    names = ["fix_01_overview", "fix_02_end_wall_neg", "fix_03_end_wall_pos",
             "fix_04_end_wall_neg_out", "fix_05_passage", "fix_06_side_tunnel_left",
             "fix_07_end_wall_side_left"]
    prefs = bpy.context.preferences.addons["cycles"].preferences
    log_lines = ["Станция Алмалы, исправленная версия.",
                 "Устройство: " + str(prefs.compute_device_type) + " (" + str(scene.cycles.device) + ")",
                 "Сэмплов: %d, разрешение %d x %d" % (scene.cycles.samples, RES_X, RES_Y)]
    total = 0.0
    for name in names:
        camera = bpy.data.objects.get(name)
        if camera is None:
            continue
        scene.camera = camera
        scene.render.filepath = os.path.join(RENDER_DIR, name + "_fix1.png")
        start = time.time()
        print("Рендер: " + name)
        bpy.ops.render.render(write_still=True)
        elapsed = time.time() - start
        total += elapsed
        print("  готово за %.1f с" % elapsed)
        log_lines.append("%s_fix1.png: %.1f с" % (name, elapsed))
    log_lines.append("Всего: %.1f с" % total)
    path = os.path.join(RENDER_DIR, "render_fix_log.txt")
    with open(path, "w", encoding="utf-8") as handle:
        handle.write("\n".join(log_lines) + "\n")
    print("\n".join(log_lines))


# ---------------------------------------------------------------- сборка


def main():
    start_time = time.time()
    scene = reset_scene()
    if not os.path.isdir(TEX_DIR):
        os.makedirs(TEX_DIR)
    if not os.path.isdir(RENDER_DIR):
        os.makedirs(RENDER_DIR)

    print("Генерация текстур")
    build_mosaic_texture()
    build_floor_texture()
    build_carpet_texture()
    build_band_texture()
    build_glass_texture()
    build_material_textures()
    print("Текстуры готовы")

    mats = build_materials()
    collections = {}
    for name in ("Shell", "Pylons", "Arches", "Floor", "Ceiling_Lights", "Chandeliers",
                 "Ducts", "Track", "EndWall_Stained_Glass", "Stairs", "Cameras"):
        collections[name] = make_collection(name)

    build_floor(collections, mats)
    build_shell(collections, mats)
    build_pylons(collections, mats)
    build_cornice(collections, mats)
    build_ducts(collections, mats)
    build_chandeliers(collections, mats)
    build_track(collections, mats)
    build_stained_glass_end(collections, mats)
    build_stairs(collections, mats)
    build_end_portals(collections, mats)
    build_end_walls(collections, mats)
    build_lights(collections)
    build_cameras(collections)
    # Baked marble / tile images need UVs; the other textured materials get
    # theirs inside the builders, these ones are projected after the fact.
    assign_baked_uvs({base: spec[2] for base, spec in TEXTURED_PROCEDURAL.items()})
    setup_render(scene)

    scene.camera = bpy.data.objects["cam_02"]

    report_lines = []
    report_lines.append("СТАНЦИЯ АЛМАЛЫ, АЛМАТЫ. Проверка модели.")
    report_lines.append("Дата: 26.11.2026")
    report_lines.append("")
    ok = run_checks(report_lines)
    report_lines.append("")
    report_lines.append("Время сборки: %.1f с" % (time.time() - start_time))
    text = "\n".join(report_lines)
    print("")
    print(text)
    with open(os.path.join(HERE, "dimensions_check.txt"), "w", encoding="utf-8") as handle:
        handle.write(text + "\n")

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Сцена сохранена: " + BLEND_PATH)

    if CMD_RENDER:
        render_views()
        render_fix_views()
    if not ok:
        print("ВНИМАНИЕ: проверки не пройдены")


if __name__ == "__main__":
    main()
