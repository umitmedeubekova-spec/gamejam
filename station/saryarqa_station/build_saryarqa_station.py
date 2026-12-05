# -*- coding: utf-8 -*-
"""
build_saryarqa_station.py - параметрическая модель станции "САРЫАРҚА"
Алматинского метрополитена, линия А.

Тип станции: пилонная, глубокого заложения, три свода, островная платформа.
Единицы: 1 unit = 1 м, Metric, scale_length = 1.0.
Оси: X вдоль станции, Y поперёк, Z вверх. Верх пола платформы Z = 0.
Коллекции: STRUCTURE, VAULTS, PYLONS, FLOOR, WALLS, LIGHTS, SIGNAGE,
TRACKS, ART, FURNITURE, CAMERAS.

Запуск:
    blender -b -P build_saryarqa_station.py
    blender -b -P build_saryarqa_station.py -- --render
    blender -b -P build_saryarqa_station.py -- --render --quick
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
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if not os.path.isdir(HERE):
    HERE = os.getcwd()
TEX_DIR = os.path.join(HERE, "textures")
RENDER_DIR = os.path.join(HERE, "renders")
BLEND_PATH = os.path.join(HERE, "saryarqa_station.blend")
CHECK_PATH = os.path.join(HERE, "dimensions_check.txt")

ARGS = []
if "--" in sys.argv:
    ARGS = sys.argv[sys.argv.index("--") + 1:]
CMD_RENDER = "--render" in ARGS
CMD_QUICK = "--quick" in ARGS

# ---------------------------------------------------------------------------
# ПАРАМЕТРЫ СТАНЦИИ (метры)
# ---------------------------------------------------------------------------

PLATFORM_LENGTH = 68.4            # чистая длина зала между торцевыми стенами
PLATFORM_WIDTH = 19.8
PLATFORM_HALF_LENGTH = PLATFORM_LENGTH / 2.0
PLATFORM_HALF = PLATFORM_WIDTH / 2.0

CENTRAL_HALL_WIDTH = 9.0
HALL_HALF = CENTRAL_HALL_WIDTH / 2.0

BAY_COUNT = 11                       # пролётов на сторону: 6 стен + 5 арок
PYLON_COUNT = BAY_COUNT + 1          # 12 пилонов в ряду
PYLON_PITCH = 6.0                    # ось-ось, постоянный
PYLON_FIRST_X = -BAY_COUNT * PYLON_PITCH / 2.0
PYLON_LAST_X = BAY_COUNT * PYLON_PITCH / 2.0
PYLON_Y0 = 4.5                       # грань в сторону зала
PYLON_Y1 = 7.7                       # грань в сторону бокового зала
PYLON_LENGTH = 2.4                   # по X у основания
PYLON_FRONT_HALF = 0.7               # полуширина лобовой грани
PYLON_FRONT_Y = 4.5
PYLON_FACET_Y = 5.05                 # конец скоса лобовой грани
PYLON_TOP_Z = 3.65                   # низ карнизной полосы
CORNICE_TOP_Z = 3.90
CORNICE_PROUD = 0.05
PLINTH_HEIGHT = 0.35
PLINTH_PROUD = 0.018

# Пилоны-клинья: сечение уменьшается с высотой, лобовая грань наклонена к стене.
PIER_TOP_Z = 3.90                    # верх пилона совпадает с пятой свода
PIER_BASE_FRONT_Y = 4.02             # лобовая грань у пола, выступает в зал
PIER_TOP_FRONT_Y = 4.50              # лобовая грань у пяты свода
PIER_BASE_FRONT_HALF = 0.78          # полуширина лобовой грани у пола
PIER_TOP_FRONT_HALF = 0.34           # полуширина лобовой грани вверху
PIER_BASE_HALF = 1.22                # полуширина пилона у пола (2.44 м)
PIER_TOP_HALF = 0.62                 # полуширина пилона вверху (1.24 м)
PIER_BASE_FACET_Y = 4.95             # конец скоса лобовой грани у пола
PIER_TOP_FACET_Y = 5.25              # конец скоса лобовой грани вверху

# Ниши между пилонами: заглублённая стена, ониксовая панель, цоколь, панно моря.
BAY_WALL_Y0 = 4.55                   # лицевая грань стены в сторону зала
BAY_WALL_Y1 = 5.05                   # тыльная грань, толщина стены 0.50 м
BAY_WALL_HALF = 2.75                 # полуширина стены в пролёте, край заходит в пилон
BAY_WALL_TOP_Z = 3.95                # верх стены уходит в плиту над пилонами
BAY_PLINTH_TOP = 0.40                # высота тёмного цоколя
BAY_PLINTH_PROUD = 0.06
NICHE_HALF = 0.85                    # полуширина ниши
NICHE_BOTTOM = 0.40
NICHE_SPRING = 1.60                  # пята полуциркульного верха ниши
NICHE_CROWN = 2.45                   # замок ниши: 1.60 + 0.85
NICHE_DEPTH = 0.30                   # заглубление ниши в стену
NICHE_PANEL_GAP = 0.02
BAY_FACE_Y = BAY_WALL_Y0             # плоскость пролёта, для света

SPAN_COUNT = BAY_COUNT

CENTRAL_SPRING_Z = 3.90
CENTRAL_CROWN_Z = 6.80
ARCH_HALF = (PYLON_PITCH - PYLON_LENGTH) / 2.0   # 1.80 м в свету
ARCH_SPRING = CENTRAL_SPRING_Z - ARCH_HALF       # 2.10 м
ARCH_CROWN = CENTRAL_SPRING_Z                    # 3.90 м, пята свода
ARCHIVOLT = 0.25                                 # ширина архивольта
ARCHIVOLT_PROUD = 0.10                           # выступ в зал
CENTRAL_RIB_WIDTH = 0.22
CENTRAL_RIB_PROUD = 0.06
SIDE_SPRING_Z = 3.90
SIDE_CROWN_Z = 6.30
VAULT_THICKNESS = 0.40
VAULT_SEGMENTS = 64
VAULT_EMBED = 0.20

SIDE_HALL_Y0 = 7.7
SIDE_HALL_Y1 = 17.3
SIDE_HALL_MID = 12.5
SIDE_HALL_HALF = 4.8
SIDE_PLATFORM_Y1 = 9.9

TRACK_SPACING = 25.0
TRACK_AXIS_Y = 12.5
TRACK_GAUGE = 1.52
RAIL_HEAD_Z = -1.1
RAIL_HEIGHT = 0.15
TROUGH_FLOOR_Z = -1.90
SLEEPER_TOP_Z = RAIL_HEAD_Z - RAIL_HEIGHT
SLEEPER_PITCH = 0.62
SLEEPER_LENGTH = 2.60
CONTACT_RAIL_Y = 13.75
CONTACT_RAIL_TOP_Z = -0.82

STATION_END_X = PYLON_LAST_X + PYLON_LENGTH / 2.0   # 34.20
SIDE_END_X = STATION_END_X + 3.80                   # 38.00
TUNNEL_LENGTH = 32.0                                # не менее 30 м за станцией
TUNNEL_BORE_RADIUS = 2.90
TUNNEL_BORE_Z = 1.30

HALL_END_THICKNESS = 0.45

FLOOR_TILE = 0.8
SIDE_FLOOR_TILE = 0.8
TACTILE_WIDTH = 0.8
TACTILE_EDGE_OFFSET = 0.5
TACTILE_Y = PLATFORM_HALF - TACTILE_EDGE_OFFSET - TACTILE_WIDTH / 2.0
GUIDE_WIDTH = 0.4
DOME_PITCH = 0.20
DOME_RADIUS = 0.055
DOME_HEIGHT = 0.010

WALL_PANEL_BOTTOM = 0.70
WALL_PANEL_TOP = 3.10
WALL_PANEL_ROW = 0.60
WALL_PANEL_COL = 1.50
TRACK_WALL_PLINTH_TOP = 0.70

SIDE_RIB_PITCH = 3.0
SIDE_RIB_WIDTH = 0.26
SIDE_RIB_PROUD = 0.10

CHANDELIER_X = [-30.0 + 6.0 * i for i in range(BAY_COUNT)]   # каждые 6 м по оси
CHANDELIER_RINGS = [(0.80, 5.00), (0.55, 4.70), (0.30, 4.40)]

PANEL_WIDTH = 5.0
PANEL_BOTTOM_Z = 0.25
PANEL_SHOULDER_Z = 2.80
PANEL_APEX_Z = 3.30
PANEL_RECESS = 0.14
PANEL_SIDE_INSET = 0.30
ONYX_THICKNESS = 0.06
FIGURE_PROUD = 0.030

MURAL_X = -STATION_END_X
MURAL_WIDTH = 8.2
MURAL_HEIGHT = 4.6
MURAL_BAND_HEIGHT = 0.9
MURAL_HALF = MURAL_WIDTH / 2.0
MURAL_ARCH_SPRING = MURAL_HEIGHT - MURAL_HALF
MURAL_PLATE_DEPTH = 0.06
MURAL_ARCH_PITCH = 0.60

NAME_X = [-24.0, -8.0, 8.0, 24.0]
STATION_NAME = "САРЫАРҚА"
STATION_SUBTITLE = "БЕКЕТІ"
NAME_LETTER_H = 0.55
SUBTITLE_LETTER_H = 0.38
NAME_CENTER_Z = 2.52
SUBTITLE_CENTER_Z = 2.00

LED_X = [-24.0, -8.0, 8.0, 24.0]
LED_BOTTOM_Z = 2.60
LED_SIZE = (1.20, 0.50)
HANGING_SIGN_X = [-24.0, -12.0, 12.0, 24.0]

BENCH_SIZE = (1.6, 0.5, 0.45)        # графитовый блок по заданию

CCTV_TOP_Z = 3.15

ESCALATOR_LANES = 4
ESCALATOR_LANE_W = 1.0
ESCALATOR_ANGLE = 30.0
ESCALATOR_LENGTH = 24.0
ESCALATOR_TUNNEL_HALF = 3.2
ESCALATOR_SPRING_Z = 3.4
ESCALATOR_CROWN_Z = 5.6

FONT_PATH = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
FONT_FALLBACK = "/usr/share/fonts/noto/NotoSans-Bold.ttf"

SAMPLES = 180
QUICK_SAMPLES = 40
RES_X = 1920
RES_Y = 1080

# ---------------------------------------------------------------------------
# ПРОИЗВОДНЫЕ
# ---------------------------------------------------------------------------

PYLON_X = []
for i in range(PYLON_COUNT):
    PYLON_X.append(PYLON_FIRST_X + PYLON_PITCH * i)

SPAN_CENTERS = []
for i in range(SPAN_COUNT):
    SPAN_CENTERS.append(PYLON_FIRST_X + PYLON_PITCH * (i + 0.5))

RAIL_Y_INNER = TRACK_AXIS_Y - TRACK_GAUGE / 2.0
RAIL_Y_OUTER = TRACK_AXIS_Y + TRACK_GAUGE / 2.0
PASSAGE_HALF = (PYLON_PITCH - PYLON_LENGTH) / 2.0

COL = {}
MAT = {}
FONT = None
ROOF_OBJECTS = []

# ---------------------------------------------------------------------------
# УТИЛИТЫ
# ---------------------------------------------------------------------------


def srgb_to_linear(v):
    if v <= 0.04045:
        return v / 12.92
    return ((v + 0.055) / 1.055) ** 2.4


def hex_lin(h):
    h = h.lstrip("#")
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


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
    png += chunk(b"IDAT", zlib.compress(raw.tobytes(), 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as handle:
        handle.write(png)


def smoothstep(edge0, edge1, x):
    low = np.asarray(edge0, dtype=float)
    high = np.asarray(edge1, dtype=float)
    denom = high - low
    denom = np.where(np.abs(denom) < 1e-9, 1e-9, denom)
    t = np.clip((np.asarray(x, dtype=float) - low) / denom, 0.0, 1.0)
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
    c10 = grid[np.ix_(i0, i1)]
    c01 = grid[np.ix_(i1, i0)]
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


def spiral_mask(X, Y, cx, cy, r_out, turns, thick, clockwise):
    dx = X - cx
    dy = Y - cy
    radius = np.hypot(dx, dy)
    angle = np.arctan2(dy, dx)
    if clockwise:
        angle = -angle
    angle = np.mod(angle, 2.0 * math.pi)
    r_in = thick * 1.2
    pitch = (r_out - r_in) / (turns * 2.0 * math.pi)
    if pitch <= 0.0:
        pitch = 1e-6
    t = (radius - r_in) / pitch
    residual = np.mod(t - angle + math.pi, 2.0 * math.pi) - math.pi
    distance = np.abs(residual) * pitch
    band = smoothstep(thick * 0.55, thick * 0.15, distance)
    inside = smoothstep(r_out + 0.01, r_out - 0.02, radius)
    return band * inside


# ---------------------------------------------------------------------------
# ТЕКСТУРЫ
# ---------------------------------------------------------------------------


def build_floor_texture():
    size = 2048
    span = 4.8
    rng = np.random.default_rng(1207)
    tiles = int(round(span / FLOOR_TILE))
    coord = (np.arange(size) + 0.5) * span / size
    tile_id = np.floor(coord / FLOOR_TILE).astype(int)
    tone = rng.normal(0.0, 0.020, (tiles, tiles))
    tone_map = tone[np.ix_(tile_id, tile_id)]
    warm = rng.random((tiles, tiles))
    warm_map = warm[np.ix_(tile_id, tile_id)]

    base = np.array([0.648, 0.585, 0.572])
    color = base[None, None, :] * (1.0 + tone_map[..., None])
    color = color + np.array([0.030, 0.008, -0.004]) * (warm_map[..., None] - 0.5)

    clouds = fbm(size, rng, 5, 4)
    fine = fbm(size, rng, 90, 3)
    color = color * (0.93 + 0.12 * clouds[..., None])

    dark_speck = np.clip((fine - 0.66) * 5.0, 0.0, 1.0)
    color = color * (1.0 - 0.55 * dark_speck[..., None]) + np.array([0.20, 0.19, 0.18]) * (0.55 * dark_speck[..., None])
    light_speck = np.clip((0.34 - fine) * 5.0, 0.0, 1.0)
    color = color * (1.0 - 0.40 * light_speck[..., None]) + np.array([0.93, 0.92, 0.90]) * (0.40 * light_speck[..., None])
    mid_speck = np.clip(1.0 - np.abs(fine - 0.5) * 14.0, 0.0, 1.0)
    color = color * (1.0 - 0.25 * mid_speck[..., None]) + np.array([0.45, 0.42, 0.39]) * (0.25 * mid_speck[..., None])

    phase = np.mod(coord / FLOOR_TILE, 1.0)
    joint_u = np.logical_or(phase < 0.0035, phase > 0.9965)
    joint = np.logical_or(joint_u[None, :], joint_u[:, None])
    color = np.where(joint[..., None], np.array([0.33, 0.31, 0.29]), color)
    write_png(os.path.join(TEX_DIR, "floor_color.png"), np.clip(color, 0.0, 1.0))


def build_side_floor_texture():
    size = 1024
    span = 4.0
    rng = np.random.default_rng(1208)
    tiles = int(round(span / SIDE_FLOOR_TILE))
    coord = (np.arange(size) + 0.5) * span / size
    tile_id = np.floor(coord / SIDE_FLOOR_TILE).astype(int)
    tone = rng.normal(0.0, 0.030, (tiles, tiles))
    tone_map = tone[np.ix_(tile_id, tile_id)]
    base = np.array([0.230, 0.205, 0.190])
    color = base[None, None, :] * (1.0 + tone_map[..., None])
    fine = fbm(size, rng, 80, 3)
    speck = np.clip((fine - 0.70) * 5.0, 0.0, 1.0)
    color = color * (1.0 - 0.45 * speck[..., None]) + np.array([0.42, 0.39, 0.36]) * (0.45 * speck[..., None])
    light = np.clip((0.30 - fine) * 5.0, 0.0, 1.0)
    color = color * (1.0 - 0.30 * light[..., None]) + np.array([0.55, 0.51, 0.47]) * (0.30 * light[..., None])
    phase = np.mod(coord / SIDE_FLOOR_TILE, 1.0)
    joint_u = np.logical_or(phase < 0.004, phase > 0.996)
    joint = np.logical_or(joint_u[None, :], joint_u[:, None])
    color = np.where(joint[..., None], np.array([0.10, 0.09, 0.08]), color)
    write_png(os.path.join(TEX_DIR, "floor_side_color.png"), np.clip(color, 0.0, 1.0))


def build_cladding_texture():
    size = 1024
    span = 3.0
    rng = np.random.default_rng(1301)
    coord = (np.arange(size) + 0.5) * span / size
    rows = int(round(span / WALL_PANEL_ROW))
    cols = int(round(span / WALL_PANEL_COL))
    row_id = np.floor(coord / WALL_PANEL_ROW).astype(int)
    col_id = np.floor(coord / WALL_PANEL_COL).astype(int)
    tone = rng.normal(0.0, 0.016, (rows, cols))
    tone_map = tone[np.ix_(row_id, col_id)]

    base = np.array([0.850, 0.765, 0.628])
    color = base[None, None, :] * (1.0 + tone_map[..., None])
    honey = fbm(size, rng, 64, 2)
    color = color * (0.975 + 0.05 * honey[..., None])

    phase_u = np.mod(coord / WALL_PANEL_COL, 1.0)
    phase_v = np.mod(coord / WALL_PANEL_ROW, 1.0)
    joint_u = np.logical_or(phase_u < 0.0035, phase_u > 0.9965)
    joint_v = np.logical_or(phase_v < 0.0075, phase_v > 0.9925)
    joint = np.logical_or(joint_u[None, :], joint_v[:, None])
    joint_color = np.array([0.235, 0.200, 0.160])
    color = np.where(joint[..., None], joint_color, color)
    write_png(os.path.join(TEX_DIR, "cladding_color.png"), np.clip(color, 0.0, 1.0))


def build_concrete_texture():
    size = 1024
    span = 4.0
    rng = np.random.default_rng(1404)
    coord = (np.arange(size) + 0.5) * span / size
    X, Y = np.meshgrid(coord, coord)
    base = np.array([0.725, 0.716, 0.700])
    color = np.zeros((size, size, 3))
    color[:] = base
    coarse = fbm(size, rng, 6, 5)
    fine = fbm(size, rng, 70, 3)
    color = color * (0.90 + 0.20 * coarse[..., None])
    color = color * (0.96 + 0.08 * fine[..., None])
    pits = np.clip((fine - 0.76) * 6.0, 0.0, 1.0)
    color = color * (1.0 - 0.40 * pits[..., None]) + np.array([0.42, 0.41, 0.40]) * (0.40 * pits[..., None])
    streak = smoothstep(0.42, 0.95, fbm(size, rng, 22, 3))
    grime = streak * smoothstep(0.15, 0.95, Y / span)
    color = color * (1.0 - 0.16 * grime[..., None]) + np.array([0.44, 0.43, 0.41]) * (0.16 * grime[..., None])
    write_png(os.path.join(TEX_DIR, "concrete_color.png"), np.clip(color, 0.0, 1.0))


def build_pier_stone_texture():
    """Гладкий кремовый полированный камень пилонов: без сетки швов, только прожилки."""
    size = 1024
    span = 3.0
    rng = np.random.default_rng(1811)
    coord = (np.arange(size) + 0.5) * span / size
    X, Y = np.meshgrid(coord, coord)
    base = np.array([0.868, 0.828, 0.742])
    color = np.zeros((size, size, 3))
    color[:] = base
    clouds = fbm(size, rng, 10, 5)
    color = color * (0.962 + 0.055 * clouds[..., None])
    field = fbm(size, rng, 17, 4)
    vein = smoothstep(0.488, 0.500, field) - smoothstep(0.504, 0.528, field)
    vein = np.clip(vein, 0.0, 1.0)
    color = color * (1.0 - 0.13 * vein[..., None]) + np.array([0.700, 0.655, 0.570]) * (0.13 * vein[..., None])
    fine = fbm(size, rng, 70, 2)
    color = color * (0.985 + 0.03 * fine[..., None])
    write_png(os.path.join(TEX_DIR, "pier_stone_color.png"), np.clip(color, 0.0, 1.0))


def build_onyx_texture():
    """Тёплый кремово-янтарный подсвеченный оникс с мягкими прожилками."""
    size = 1024
    span = 2.4
    rng = np.random.default_rng(1509)
    coord = (np.arange(size) + 0.5) * span / size
    X, Y = np.meshgrid(coord, coord)
    base = np.array([0.965, 0.640, 0.270])
    color = np.zeros((size, size, 3))
    color[:] = base
    clouds = fbm(size, rng, 5, 5)
    color = color * (0.870 + 0.210 * clouds[..., None])
    warm = smoothstep(span, 0.0, Y)
    color = color * (1.0 - 0.18 * warm[..., None]) + np.array([1.000, 0.860, 0.560]) * (0.18 * warm[..., None])
    band = 0.5 + 0.5 * np.sin((X * 1.7 + Y * 0.55) * 2.1 + clouds * 2.0)
    vein = smoothstep(0.55, 0.98, band)
    color = color * (1.0 - 0.62 * vein[..., None]) + np.array([0.620, 0.320, 0.080]) * (0.62 * vein[..., None])
    band2 = 0.5 + 0.5 * np.sin((X * 0.7 - Y * 1.9) * 3.3 + clouds * 1.5)
    vein2 = smoothstep(0.72, 0.99, band2)
    color = color * (1.0 - 0.40 * vein2[..., None]) + np.array([0.720, 0.400, 0.120]) * (0.40 * vein2[..., None])
    fine = fbm(size, rng, 24, 4)
    thin = smoothstep(0.495, 0.500, fine) - smoothstep(0.500, 0.514, fine)
    thin = np.clip(thin, 0.0, 1.0)
    color = color * (1.0 - 0.25 * thin[..., None]) + np.array([0.700, 0.390, 0.110]) * (0.25 * thin[..., None])
    radius = np.hypot((X - span / 2.0) / (span / 2.0), (Y - span * 0.42) / (span * 0.65))
    glow = 1.14 - 0.24 * np.clip(radius, 0.0, 1.0) ** 2
    color = color * glow[..., None]
    write_png(os.path.join(TEX_DIR, "onyx_warm_color.png"), np.clip(color, 0.0, 1.0))


def mask_disc(X, Y, cx, cy, rx, ry):
    return smoothstep(1.02, 0.94, np.hypot((X - cx) / rx, (Y - cy) / ry))


def mask_rect(X, Y, cx, base, w, h):
    inside_x = smoothstep(w / 2.0 + 0.006, w / 2.0 - 0.006, np.abs(X - cx))
    inside_y = smoothstep(base - 0.006, base + 0.006, Y) * smoothstep(base + h + 0.006, base + h - 0.006, Y)
    return inside_x * inside_y


def mask_tent(X, Y, cx, base, w, h):
    t = np.clip((Y - base) / h, 0.0, 1.0)
    half = w / 2.0 * (1.0 - t ** 1.7)
    inside = smoothstep(half + 0.008, half - 0.008, np.abs(X - cx))
    vertical = smoothstep(base - 0.006, base + 0.006, Y) * smoothstep(base + h + 0.006, base + h - 0.006, Y)
    return inside * vertical


def mask_dome(X, Y, cx, base, w, h):
    t = (Y - base) / h
    inside = (t >= 0.0) & (t <= 1.0)
    half = w / 2.0 * np.sqrt(np.clip(1.0 - t * t, 0.0, 1.0))
    return inside * smoothstep(half + 0.008, half - 0.008, np.abs(X - cx))


def mask_triangle(X, Y, cx, base, w, h):
    t = np.clip((Y - base) / h, 0.0, 1.0)
    half = w / 2.0 * (1.0 - t)
    inside = smoothstep(half + 0.008, half - 0.008, np.abs(X - cx))
    vertical = smoothstep(base - 0.006, base + 0.006, Y) * smoothstep(base + h + 0.006, base + h - 0.006, Y)
    return inside * vertical


def paint(img, mask, color, alpha):
    img[:] = img * (1.0 - mask[..., None] * alpha) + np.asarray(color)[None, None, :] * (mask[..., None] * alpha)


def build_sea_mural_texture():
    """Тёмная полоса панно внизу ониксовой ниши: волны, парусники, чайки."""
    width = 2048
    height = 256
    rng = np.random.default_rng(1919)
    up = np.arange(width) + 0.5
    vp = np.arange(height) + 0.5
    X, Y = np.meshgrid(up, vp)

    ink = np.array([0.038, 0.120, 0.145])
    img = np.zeros((height, width, 3))
    img[:] = ink
    img = img * (0.78 + 0.30 * (Y / height)[..., None])

    for k in range(4):
        base_y = 0.40 * height + k * 24.0
        amp = 7.0 + 2.5 * k
        crest = base_y + amp * np.sin(X / 118.0 + 0.8 + 1.4 * k)
        crest = crest + 3.0 * np.sin(X / 37.0 + 2.0 + 0.7 * k)
        mask = smoothstep(1.9, 0.5, np.abs(Y - crest))
        paint(img, mask, np.array([0.100, 0.300, 0.330]), 0.90)
        foam = smoothstep(1.5, 0.4, np.abs(Y - crest + 4.0))
        paint(img, foam, np.array([0.200, 0.480, 0.480]), 0.32)

    boats = [(160, 178, 128, 84), (420, 170, 118, 74), (660, 184, 136, 92),
             (900, 174, 124, 78), (1140, 182, 132, 88), (1380, 170, 116, 72),
             (1610, 184, 130, 86), (1840, 176, 122, 78)]
    for index in range(len(boats)):
        bx = boats[index][0]
        by = boats[index][1]
        bw = boats[index][2]
        sh = boats[index][3]

        hull_h = 11.0
        t = np.clip((by - Y) / hull_h, 0.0, 1.0)
        half = bw * 0.5 * (1.0 - 0.50 * t)
        hull = (np.abs(X - bx) <= half) & (Y <= by) & (Y >= by - hull_h)
        paint(img, hull.astype(float), np.array([0.860, 0.870, 0.800]), 1.0)

        mast = (np.abs(X - bx - 2.0) <= 1.5) & (Y <= by - hull_h) & (Y >= by - sh)
        paint(img, mast.astype(float), np.array([0.890, 0.895, 0.835]), 1.0)

        f = (X - bx) / (bw * 0.52) + (by - hull_h - Y) / sh
        sail = (X >= bx) & (Y <= by - hull_h) & (Y >= by - hull_h - sh) & (f <= 1.0)
        paint(img, sail.astype(float), np.array([0.930, 0.920, 0.845]), 1.0)

    birds = [(120, 54), (318, 40), (505, 66), (690, 44), (868, 62),
             (1048, 42), (1235, 64), (1420, 46), (1608, 60), (1790, 42), (1958, 58)]
    for index in range(len(birds)):
        bx = birds[index][0]
        by = birds[index][1]
        span = 26.0
        shape = (np.abs(X - bx) <= span) & (np.abs(Y - (by - 0.42 * np.abs(X - bx))) <= 2.3)
        paint(img, shape.astype(float), np.array([0.930, 0.930, 0.875]), 0.95)

    grain = rng.normal(0.0, 0.010, (height, width, 1))
    img = img * (1.0 + grain)
    write_png(os.path.join(TEX_DIR, "sea_mural_color.png"), np.clip(img, 0.0, 1.0))


def build_niche_panel_texture():
    """Панель ниши: песчаник с чайками сверху, тёмно-бирюзовое море с парусниками снизу."""
    size = 1024
    rng = np.random.default_rng(2031)
    rows = (np.arange(size)[:, None] + 0.5) * np.ones((1, size))
    cols = np.ones((size, 1)) * (np.arange(size)[None, :] + 0.5)

    sand = np.array([0.620, 0.432, 0.238])
    img = np.zeros((size, size, 3))
    img[:] = sand
    clouds = fbm(size, rng, 7, 5)
    img = img * (0.90 + 0.20 * clouds[..., None])
    for k in range(3):
        crest = size * (0.10 + 0.22 * k) + 22.0 * np.sin(cols / 90.0 + k * 1.1)
        vein = smoothstep(8.0, 1.0, np.abs(rows - crest))
        paint(img, vein, np.array([0.760, 0.585, 0.360]), 0.45)
    grain = fbm(size, rng, 60, 3)
    img = img * (0.965 + 0.07 * grain[..., None])

    water_line = 0.70 * size
    depth = np.clip((rows - water_line) / (size - water_line), 0.0, 1.0)
    sea = np.array([0.122, 0.373, 0.400]) * (1.05 - 0.45 * depth[..., None])
    water = (rows >= water_line).astype(float)
    paint(img, water, sea, 1.0)
    paint(img, water * smoothstep(water_line + 26.0, water_line, rows),
          np.array([0.230, 0.520, 0.545]), 0.55)

    for k in range(5):
        crest = water_line + 20.0 + k * 26.0
        wave = np.abs(rows - (crest + 5.0 * np.sin(cols / 62.0 + k * 1.3)))
        paint(img, smoothstep(2.4, 0.4, wave) * water, np.array([0.470, 0.735, 0.760]), 0.60)

    boats = [(140, 52), (335, 96), (560, 48), (770, 104), (955, 62)]
    for bx, dy in boats:
        by = water_line + dy
        bw = 74.0
        hull_h = 12.0
        t = np.clip((by - rows) / hull_h, 0.0, 1.0)
        half = bw * 0.5 * (1.0 - 0.45 * t)
        hull = (np.abs(cols - bx) <= half) & (rows <= by) & (rows >= by - hull_h)
        paint(img, hull.astype(float), np.array([0.930, 0.940, 0.905]), 1.0)
        mast = (np.abs(cols - bx - 3.0) <= 1.6) & (rows <= by - hull_h) & (rows >= by - 84.0)
        paint(img, mast.astype(float), np.array([0.950, 0.955, 0.915]), 1.0)
        f = (cols - bx) / (bw * 0.52) + (by - hull_h - rows) / 84.0
        sail = (cols >= bx) & (rows <= by - hull_h) & (rows >= by - hull_h - 84.0) & (f <= 1.0)
        paint(img, sail.astype(float), np.array([0.960, 0.965, 0.930]), 1.0)

    birds = [(150, 200), (300, 148), (450, 232), (620, 165), (790, 245), (935, 185)]
    for bx, by in birds:
        span = 32.0
        shape = (np.abs(cols - bx) <= span) & (np.abs(rows - (by - 0.45 * np.abs(cols - bx))) <= 2.4)
        paint(img, shape.astype(float), np.array([0.300, 0.230, 0.140]), 0.88)

    write_png(os.path.join(TEX_DIR, "niche_panel_color.png"), np.clip(img, 0.0, 1.0))


def build_mural_texture():
    width = 4096
    height = 2048
    mw = MURAL_WIDTH
    mh = MURAL_HEIGHT
    rng = np.random.default_rng(1717)
    u = (np.arange(width) + 0.5) * mw / width
    v = (np.arange(height) + 0.5) * mh / height
    X = u - mw / 2.0
    XX, YY = np.meshgrid(X, v)

    terracotta = np.array([0.720, 0.380, 0.275])
    peach = np.array([0.880, 0.575, 0.360])
    peach_light = np.array([0.945, 0.740, 0.545])
    gold = np.array([0.850, 0.645, 0.240])
    gold_light = np.array([0.945, 0.780, 0.375])
    cream = np.array([0.965, 0.920, 0.845])
    white = np.array([0.985, 0.975, 0.950])

    img = np.zeros((height, width, 3))
    img[:] = gold
    lower = YY < MURAL_BAND_HEIGHT
    img[lower] = terracotta
    upper = YY >= MURAL_BAND_HEIGHT + 1.65
    img[upper] = peach

    # золотое поле: горизонтальные штрихи
    field = (YY >= MURAL_BAND_HEIGHT) & (YY < MURAL_BAND_HEIGHT + 1.65)
    streak = 0.5 + 0.5 * np.sin(YY * 34.0 + 3.0 * np.sin(XX * 1.3) + 1.4 * fbm(width, rng, 8, 3)[:height, :])
    streak_mask = smoothstep(0.55, 0.95, streak) * field
    paint(img, streak_mask, gold_light, 0.32)
    darker = smoothstep(0.62, 0.98, 0.5 + 0.5 * np.sin(YY * 21.0 - 2.0 * np.sin(XX * 0.9))) * field
    paint(img, darker, np.array([0.780, 0.575, 0.230]), 0.22)
    glow = smoothstep(1.65, 0.0, YY - MURAL_BAND_HEIGHT) * field
    paint(img, glow, np.array([0.945, 0.830, 0.560]), 0.30)

    # верхнее поле: завитки орнамента
    for cx, cy, radius, turns, cw in ((-2.9, 3.55, 0.52, 1.6, True),
                                      (2.9, 3.55, 0.52, 1.6, False),
                                      (-1.5, 2.85, 0.40, 1.4, False),
                                      (1.5, 2.85, 0.40, 1.4, True),
                                      (-3.3, 2.72, 0.30, 1.2, True),
                                      (3.3, 2.72, 0.30, 1.2, False)):
        mask = spiral_mask(XX, YY, cx, cy, radius, turns, 0.070, cw)
        paint(img, mask, cream, 0.80)

    # силуэты Астаны
    mb = MURAL_BAND_HEIGHT + 1.62
    paint(img, mask_tent(XX, YY, -3.05, mb, 0.92, 0.86), np.array([0.470, 0.640, 0.630]), 0.92)
    paint(img, mask_rect(XX, YY, -3.05, mb + 0.80, 0.045, 0.30), np.array([0.360, 0.520, 0.520]), 0.92)
    paint(img, mask_disc(XX, YY, -2.05, mb + 0.40, 0.34, 0.34), np.array([0.560, 0.700, 0.760]), 0.92)
    paint(img, mask_rect(XX, YY, -2.05, mb, 0.52, 0.16), np.array([0.470, 0.590, 0.650]), 0.92)
    paint(img, mask_dome(XX, YY, -1.08, mb + 0.14, 0.86, 0.44), np.array([0.850, 0.700, 0.470]), 0.92)
    paint(img, mask_rect(XX, YY, -1.08, mb, 0.92, 0.16), np.array([0.760, 0.610, 0.400]), 0.92)
    paint(img, mask_triangle(XX, YY, 0.05, mb, 0.72, 0.78), np.array([0.680, 0.560, 0.700]), 0.92)
    paint(img, mask_rect(XX, YY, 1.02, mb, 0.20, 0.66), np.array([0.400, 0.520, 0.640]), 0.92)
    paint(img, mask_rect(XX, YY, 1.34, mb, 0.16, 0.92), np.array([0.520, 0.610, 0.700]), 0.92)
    paint(img, mask_rect(XX, YY, 1.62, mb, 0.16, 0.52), np.array([0.420, 0.540, 0.660]), 0.92)
    paint(img, mask_triangle(XX, YY, 2.10, mb, 0.34, 0.44), np.array([0.600, 0.470, 0.420]), 0.92)
    paint(img, mask_rect(XX, YY, 2.55, mb, 0.26, 0.74), np.array([0.480, 0.590, 0.680]), 0.92)
    paint(img, mask_rect(XX, YY, 2.95, mb, 0.20, 0.58), np.array([0.560, 0.660, 0.720]), 0.92)
    paint(img, mask_rect(XX, YY, 3.32, mb, 0.28, 0.86), np.array([0.430, 0.550, 0.640]), 0.92)

    # солнце с лучами
    sx = 0.0
    sy = 3.80
    disc = mask_disc(XX, YY, sx, sy, 0.62, 0.62)
    paint(img, disc, np.array([0.985, 0.855, 0.560]), 1.0)
    core = mask_disc(XX, YY, sx, sy, 0.45, 0.45)
    paint(img, core, np.array([1.000, 0.930, 0.720]), 1.0)
    angle = np.arctan2(YY - sy, XX - sx)
    radius = np.hypot(XX - sx, YY - sy)
    spokes = smoothstep(0.055, 0.016, np.abs(np.mod(angle, 2.0 * math.pi / 24.0) - math.pi / 24.0) * radius)
    rays = spokes * smoothstep(0.64, 0.70, radius) * smoothstep(1.06, 0.98, radius)
    paint(img, rays, np.array([0.985, 0.855, 0.560]), 0.95)
    ring = smoothstep(0.032, 0.010, np.abs(radius - 0.63))
    paint(img, ring, np.array([0.880, 0.690, 0.320]), 0.95)

    # нижняя полоса: белый ромбовый орнамент
    band = YY < MURAL_BAND_HEIGHT
    stripe = (smoothstep(0.845, 0.860, YY) * smoothstep(0.895, 0.880, YY)) * band
    paint(img, stripe, white, 0.95)
    stripe2 = (smoothstep(0.030, 0.045, YY) * smoothstep(0.085, 0.070, YY)) * band
    paint(img, stripe2, white, 0.95)
    cell = 0.56
    lx = np.mod(XX + mw / 2.0, cell) - cell / 2.0
    ly = YY - MURAL_BAND_HEIGHT / 2.0
    dia = smoothstep(0.024, 0.010, np.abs(np.abs(lx) + np.abs(ly) * 1.35 - 0.185))
    paint(img, dia * band, white, 0.95)
    dot = smoothstep(0.050, 0.038, np.hypot(lx, ly * 1.35))
    paint(img, dot * band, white, 0.85)
    edge = smoothstep(0.020, 0.006, np.abs(lx - cell / 2.0)) * band
    paint(img, edge, np.array([0.620, 0.330, 0.250]), 0.45)

    # лёгкая зернистость
    grain = fbm(width, rng, 60, 3)[:height, :]
    img = img * (0.975 + 0.05 * grain[..., None])
    write_png(os.path.join(TEX_DIR, "mural_color.png"), np.flipud(np.clip(img, 0.0, 1.0)))


def generate_textures():
    if not os.path.isdir(TEX_DIR):
        os.makedirs(TEX_DIR)
    print("Генерация текстур")
    build_floor_texture()
    build_side_floor_texture()
    build_cladding_texture()
    build_concrete_texture()
    build_pier_stone_texture()
    build_onyx_texture()
    build_sea_mural_texture()
    build_niche_panel_texture()
    build_mural_texture()
    print("Текстуры готовы")
# ---------------------------------------------------------------------------
# МАТЕРИАЛЫ
# ---------------------------------------------------------------------------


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


def material_basic(name, color, roughness, metallic, coat=0.0):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Coat Weight", coat)
    return mat


def material_emission(name, color, strength, roughness):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Emission Color", color)
    set_input(bsdf, "Emission Strength", strength)
    return mat


def load_texture(name, filename, non_color):
    path = os.path.join(TEX_DIR, filename)
    image = bpy.data.images.load(path, check_existing=True)
    if non_color:
        image.colorspace_settings.name = "Non-Color"
    else:
        image.colorspace_settings.name = "sRGB"
    image.name = name
    return image


def material_textured(name, filename, color, roughness, metallic, bump, bump_scale, uv_map=True):
    mat, nodes, bsdf = new_material(name)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = load_texture(name + "_tex", filename, False)
    tex.interpolation = "Linear"
    tex.location = (-620, 250)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    if bump > 0.0:
        noise = nodes.new("ShaderNodeTexNoise")
        noise.location = (-620, -200)
        noise.inputs["Scale"].default_value = bump_scale
        noise.inputs["Detail"].default_value = 5.0
        bump_node = nodes.new("ShaderNodeBump")
        bump_node.location = (-300, -200)
        bump_node.inputs["Strength"].default_value = bump
        bump_node.inputs["Distance"].default_value = 0.01
        mat.node_tree.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
        mat.node_tree.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_emission_textured(name, filename, strength):
    mat, nodes, bsdf = new_material(name)
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = load_texture(name + "_tex", filename, False)
    tex.interpolation = "Linear"
    tex.location = (-620, 250)
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Roughness", 0.35)
    set_input(bsdf, "Emission Strength", strength)
    return mat


def material_stone(name, color, roughness, noise_scale, bump):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-600, -80)
    noise.inputs["Scale"].default_value = noise_scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.62
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-380, -80)
    ramp.color_ramp.elements[0].color = (color[0] * 0.72, color[1] * 0.72, color[2] * 0.72, 1.0)
    ramp.color_ramp.elements[1].color = (min(color[0] * 1.18, 1.0), min(color[1] * 1.18, 1.0), min(color[2] * 1.18, 1.0), 1.0)
    mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump_node = nodes.new("ShaderNodeBump")
    bump_node.location = (-140, -220)
    bump_node.inputs["Strength"].default_value = bump
    bump_node.inputs["Distance"].default_value = 0.004
    mat.node_tree.links.new(noise.outputs["Fac"], bump_node.inputs["Height"])
    mat.node_tree.links.new(bump_node.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_plaster(name, color, roughness):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", color)
    set_input(bsdf, "Roughness", roughness)
    noise = nodes.new("ShaderNodeTexNoise")
    noise.location = (-520, -120)
    noise.inputs["Scale"].default_value = 14.0
    noise.inputs["Detail"].default_value = 4.0
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-300, -120)
    ramp.color_ramp.elements[0].color = (color[0] * 0.955, color[1] * 0.955, color[2] * 0.94, 1.0)
    ramp.color_ramp.elements[1].color = (min(color[0] * 1.04, 1.0), min(color[1] * 1.04, 1.0), min(color[2] * 1.04, 1.0), 1.0)
    mat.node_tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    bump = nodes.new("ShaderNodeBump")
    bump.location = (-140, -260)
    bump.inputs["Strength"].default_value = 0.045
    mat.node_tree.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    mat.node_tree.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def material_wood(name):
    mat, nodes, bsdf = new_material(name)
    set_input(bsdf, "Base Color", hex_lin("#8A5A34"))
    set_input(bsdf, "Roughness", 0.45)
    coord = nodes.new("ShaderNodeTexCoord")
    coord.location = (-820, 0)
    wave = nodes.new("ShaderNodeTexWave")
    wave.location = (-600, 0)
    wave.inputs["Scale"].default_value = 22.0
    wave.inputs["Distortion"].default_value = 6.0
    wave.inputs["Detail"].default_value = 4.0
    wave.bands_direction = "Y"
    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.location = (-360, 0)
    ramp.color_ramp.elements[0].color = hex_lin("#6B4224")
    ramp.color_ramp.elements[1].color = hex_lin("#A6713F")
    mat.node_tree.links.new(coord.outputs["Object"], wave.inputs["Vector"])
    mat.node_tree.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    mat.node_tree.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    return mat


def build_materials():
    MAT["plaster"] = material_plaster("M_Vault_Cream_Plaster", hex_lin("#E6D8BC"), 0.70)
    MAT["cladding"] = material_textured("M_Cladding_Champagne", "cladding_color.png",
                                        hex_lin("#D9C3A0"), 0.34, 0.0, 0.05, 240.0)
    MAT["granite_brown"] = material_stone("M_Granite_Brown_Polished", hex_lin("#4A3228"), 0.13, 4.0, 0.06)
    MAT["granite_floor"] = material_textured("M_Granite_Floor_Grey_Pink", "floor_color.png",
                                             hex_lin("#C9C4BC"), 0.15, 0.0, 0.0, 1.0)
    MAT["granite_floor_side"] = material_textured("M_Granite_Floor_Side", "floor_side_color.png",
                                                  hex_lin("#59504A"), 0.16, 0.0, 0.0, 1.0)
    MAT["concrete"] = material_textured("M_Shotcrete_Raw", "concrete_color.png",
                                        hex_lin("#AFADA6"), 0.88, 0.0, 0.055, 80.0)
    MAT["concrete_dark"] = material_stone("M_Concrete_Dark", hex_lin("#6E6A64"), 0.9, 3.0, 0.10)
    MAT["gold"] = material_basic("M_Gold_Mirror", hex_lin("#E2BE58"), 0.26, 1.0)
    MAT["brass"] = material_basic("M_Brass_Figures", hex_lin("#9C7A46"), 0.30, 1.0)
    MAT["pier_stone"] = material_textured("M_Pier_Beige_Matte", "pier_stone_color.png",
                                          hex_lin("#DCD2BC"), 0.55, 0.0, 0.03, 300.0)
    MAT["niche_panel"] = material_emission_textured("M_Niche_Panel_Backlit",
                                                    "niche_panel_color.png", 3.0)
    MAT["bay_stone"] = material_textured("M_Bay_Cream_Stone", "pier_stone_color.png",
                                         hex_lin("#DCD2BC"), 0.28, 0.0, 0.03, 240.0)
    MAT["onyx"] = material_emission_textured("M_Onyx_Warm_Backlit", "onyx_warm_color.png", 1.00)
    MAT["sea_mural"] = material_textured("M_Bay_Sea_Mural", "sea_mural_color.png",
                                         hex_lin("#2A4A4C"), 0.42, 0.0, 0.0, 1.0)
    sea_mat = MAT["sea_mural"]
    sea_bsdf = sea_mat.node_tree.nodes.get("Principled BSDF")
    sea_tex = None
    for node in sea_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            sea_tex = node
    if sea_tex is not None:
        sea_mat.node_tree.links.new(sea_tex.outputs["Color"], sea_bsdf.inputs["Emission Color"])
        set_input(sea_bsdf, "Emission Strength", 0.55)
    MAT["basalt"] = material_stone("M_Plinth_Basalt", hex_lin("#26282B"), 0.26, 7.0, 0.03)
    MAT["tactile"] = material_basic("M_Tactile_Yellow", hex_lin("#F2B01E"), 0.55, 0.0)
    MAT["bench_body"] = material_basic("M_Bench_Black_Stone", hex_lin("#1A1A1A"), 0.32, 0.0, 0.35)
    MAT["wood"] = material_wood("M_Bench_Wood")
    MAT["steel"] = material_basic("M_Stainless", hex_lin("#C4C8CB"), 0.22, 1.0)
    MAT["steel_dark"] = material_basic("M_Steel_Dark", hex_lin("#3B3D40"), 0.36, 1.0)
    MAT["rail"] = material_basic("M_Rail_Steel", hex_lin("#4B4744"), 0.38, 1.0)
    MAT["rail_contact"] = material_basic("M_Contact_Rail", hex_lin("#7A6A4E"), 0.42, 1.0)
    MAT["ballast"] = material_stone("M_Trackbed_Concrete", hex_lin("#585450"), 0.88, 12.0, 0.10)
    MAT["sign_black"] = material_basic("M_Sign_Housing", hex_lin("#141517"), 0.30, 0.0)
    MAT["sign_white"] = material_emission("M_Sign_White", hex_lin("#F4F7FF"), 7.0, 0.4)
    MAT["sign_green"] = material_emission("M_Sign_Green", hex_lin("#25D07A"), 6.0, 0.4)
    MAT["sign_red"] = material_emission("M_Sign_Red", hex_lin("#D8322A"), 4.0, 0.4)
    MAT["stone_white"] = material_stone("M_Mural_White_Stone", hex_lin("#EFE7D8"), 0.38, 22.0, 0.05)
    MAT["copper"] = material_basic("M_Copper_Ornament", hex_lin("#9A5B3C"), 0.32, 1.0)
    MAT["ceramic"] = material_basic("M_Horse_White_Ceramic", hex_lin("#F5F2EA"), 0.12, 0.0, 0.6)
    MAT["mural"] = material_textured("M_Mural_Painting", "mural_color.png",
                                     hex_lin("#E8B375"), 0.62, 0.0, 0.03, 300.0)
    MAT["earth"] = material_stone("M_Mural_Earth", hex_lin("#4A2620"), 0.78, 9.0, 0.10)
    MAT["led_warm"] = material_emission("M_LED_Warm_3200K", (1.0, 0.800, 0.560, 1.0), 14.0, 0.4)
    MAT["chandelier"] = material_emission("M_Chandelier_Warm_3000K", (1.0, 0.840, 0.660, 1.0), 6.0, 0.35)
    MAT["lamp_white"] = material_emission("M_Lamp_White", (1.0, 0.930, 0.830, 1.0), 9.0, 0.4)
    MAT["led_cool"] = material_emission("M_LED_Cool_5000K", (0.850, 0.925, 1.0, 1.0), 14.0, 0.4)
    MAT["black_hole"] = material_basic("M_Tunnel_Black", hex_lin("#08090A"), 0.92, 0.0)
    MAT["grid"] = material_emission("M_Drawing_Grid", (0.62, 0.66, 0.72, 1.0), 1.1, 0.5)
    return MAT


# ---------------------------------------------------------------------------
# ГЕОМЕТРИЯ, ОБЩИЕ ФУНКЦИИ
# ---------------------------------------------------------------------------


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

    def add_loft(self, bottom, top, z0, z1, smooth_sides=False, smooth_caps=False):
        base = len(self.vertices)
        count = len(bottom)
        for point in bottom:
            self.vertices.append((point[0], point[1], z0))
        for point in top:
            self.vertices.append((point[0], point[1], z1))
        for i in range(count):
            j = (i + 1) % count
            self.add_face((base + i, base + j, base + count + j, base + count + i), smooth_sides)
        self.add_face(tuple(base + i for i in range(count)), smooth_caps)
        self.add_face(tuple(base + count + i for i in range(count - 1, -1, -1)), smooth_caps)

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

    def add_sphere(self, center, radius, segments=16, rings=10, scale_y=1.0):
        base = len(self.vertices)
        self.vertices.append((center[0], center[1], center[2] + radius))
        for r in range(1, rings):
            phi = math.pi * r / rings
            for s in range(segments):
                theta = 2.0 * math.pi * s / segments
                self.vertices.append((
                    center[0] + radius * math.sin(phi) * math.cos(theta),
                    center[1] + radius * math.sin(phi) * math.sin(theta) * scale_y,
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

    def add_torus(self, center, major, minor, segments=48, sides=8, tilt=0.0):
        base = len(self.vertices)
        for i in range(segments):
            theta = 2.0 * math.pi * i / segments
            for j in range(sides):
                phi = 2.0 * math.pi * j / sides
                radius = major + minor * math.cos(phi)
                self.vertices.append((
                    center[0] + radius * math.cos(theta),
                    center[1] + radius * math.sin(theta),
                    center[2] + minor * math.sin(phi) + tilt * math.cos(theta),
                ))
        for i in range(segments):
            i2 = (i + 1) % segments
            for j in range(sides):
                j2 = (j + 1) % sides
                a = base + i * sides + j
                b = base + i2 * sides + j
                c = base + i2 * sides + j2
                d = base + i * sides + j2
                self.add_face((a, b, c, d), True)

    def add_cylinder_line(self, p0, p1, radius, segments=8):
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


def segmental_arch(half_width, jamb_z, crown_z, segments):
    rise = crown_z - jamb_z
    if rise <= 1e-6:
        return [(-half_width, jamb_z), (half_width, jamb_z)]
    radius = (rise * rise + half_width * half_width) / (2.0 * rise)
    center_z = crown_z - radius
    points = []
    for i in range(segments + 1):
        x = -half_width + 2.0 * half_width * i / segments
        z = center_z + math.sqrt(max(0.0, radius * radius - x * x))
        points.append((x, z))
    return points


def vault_shell_profile(half_width, spring, crown, thickness, segments):
    points = list(arch_profile(half_width, spring, crown, segments))
    points.append((half_width, spring - VAULT_EMBED))
    points.append((half_width + thickness, spring - VAULT_EMBED))
    for i in range(segments, -1, -1):
        phi = math.pi * i / segments
        x = -(half_width + thickness) * math.cos(phi)
        z = spring + (crown - spring + thickness) * math.sin(phi)
        points.append((x, z))
    points.append((-(half_width + thickness), spring - VAULT_EMBED))
    points.append((-half_width, spring - VAULT_EMBED))
    return points


def arch_band_profile(half_width, spring, crown, inset, segments):
    outer = arch_profile(half_width, spring, crown, segments)
    inner = arch_profile(half_width - inset, spring, crown - inset, segments)
    return list(outer) + list(reversed(inner))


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


def add_relief(name, points, plane, offset, depth, mat, collection, bevel=0.008):
    """Плоский силуэт в плоскости XZ, выдавленный по Y на depth, с фаской."""
    bm = bmesh.new()
    verts = []
    for point in points:
        if plane == "xz":
            verts.append(bm.verts.new((point[0], 0.0, point[1])))
        else:
            verts.append(bm.verts.new((0.0, point[0], point[1])))
    try:
        face = bm.faces.new(verts)
    except ValueError:
        bm.free()
        return None
    ret = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = []
    for element in ret["geom"]:
        if isinstance(element, bmesh.types.BMVert):
            moved.append(element)
    if plane == "xz":
        bmesh.ops.translate(bm, vec=(0.0, depth, 0.0), verts=moved)
    else:
        bmesh.ops.translate(bm, vec=(depth, 0.0, 0.0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, offset_type="OFFSET",
                        segments=2, profile=0.5, affect="EDGES")
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if mat is not None:
        mesh.materials.append(mat)
    if plane == "xz":
        obj.location = (0.0, offset, 0.0)
    else:
        obj.location = (offset, 0.0, 0.0)
    return obj


# ---------------------------------------------------------------------------
# ПОЛ
# ---------------------------------------------------------------------------


def add_tactile_domes(builder, x0, x1, y_center, along="x"):
    rows = [-0.30, -0.10, 0.10, 0.30]
    x = x0 + DOME_PITCH * 0.5
    segments = 8
    while x < x1 - DOME_PITCH * 0.4:
        for row in rows:
            if along == "x":
                cx = x
                cy = y_center + row
            else:
                cx = y_center + row
                cy = x
            base = len(builder.vertices)
            for i in range(segments):
                angle = 2.0 * math.pi * i / segments
                builder.vertices.append((
                    cx + DOME_RADIUS * math.cos(angle),
                    cy + DOME_RADIUS * math.sin(angle),
                    0.006,
                ))
            for i in range(segments):
                angle = 2.0 * math.pi * i / segments
                builder.vertices.append((
                    cx + DOME_RADIUS * 0.62 * math.cos(angle),
                    cy + DOME_RADIUS * 0.62 * math.sin(angle),
                    0.006 + DOME_HEIGHT,
                ))
            top = len(builder.vertices)
            builder.vertices.append((cx, cy, 0.006 + DOME_HEIGHT + 0.0015))
            for i in range(segments):
                i2 = (i + 1) % segments
                builder.add_face((base + i, base + i2, base + segments + i2, base + segments + i), True)
                builder.add_face((base + segments + i, base + segments + i2, top), True)
        x = x + DOME_PITCH


def build_floor(collections):
    coll = collections["FLOOR"]
    half = PLATFORM_HALF_LENGTH

    builder = MeshBuilder()
    builder.add_box(-half, half, -SIDE_HALL_Y0, SIDE_HALL_Y0, -0.40, 0.0)
    builder.build("floor_central_slab", coll, MAT["granite_floor"], 4.8)

    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, side * SIDE_HALL_Y0, side * SIDE_PLATFORM_Y1, -0.40, 0.0)
        builder.build("floor_side_strip_" + label, coll, MAT["granite_floor_side"], 4.0)

        builder = MeshBuilder()
        builder.add_box(-half, half, side * TACTILE_Y - TACTILE_WIDTH / 2.0,
                        side * TACTILE_Y + TACTILE_WIDTH / 2.0, 0.0, 0.006)
        strip = builder.build("floor_tactile_strip_" + label, coll, MAT["tactile"])
        strip.data.materials.append(MAT["tactile"])

        domes = MeshBuilder()
        add_tactile_domes(domes, -half, half, side * TACTILE_Y)
        domes.build("floor_tactile_domes_" + label, coll, MAT["tactile"], smooth_all=True)

    builder = MeshBuilder()
    builder.add_box(-half, half, -GUIDE_WIDTH / 2.0, GUIDE_WIDTH / 2.0, 0.0, 0.004)
    builder.build("floor_guide_path_axis", coll, MAT["tactile"])

    for index in range(4):
        span = 2 + index * 3
        if span > SPAN_COUNT:
            continue
        x = SPAN_CENTERS[span - 1]
        builder = MeshBuilder()
        builder.add_box(x - GUIDE_WIDTH / 2.0, x + GUIDE_WIDTH / 2.0, -TACTILE_Y, TACTILE_Y, 0.0, 0.0045)
        builder.build("floor_guide_path_branch_%02d" % (index + 1), coll, MAT["tactile"])

    for index in range(SPAN_COUNT):
        span = index + 1
        if span % 2 != 0:
            continue
        x = SPAN_CENTERS[index]
        for side in (1, -1):
            label = "right" if side > 0 else "left"
            y_end = side * (HALL_HALF - 0.10)
            builder = MeshBuilder()
            builder.add_box(x - 0.20, x + 0.20, min(0.0, y_end), max(0.0, y_end), 0.0, 0.006)
            builder.build("floor_tactile_arch_%s_%02d" % (label, span), coll, MAT["tactile"])
            domes = MeshBuilder()
            add_tactile_domes(domes, 0.20, abs(y_end) - 0.12, x, along="y")
            domes.build("floor_tactile_arch_domes_%s_%02d" % (label, span), coll,
                        MAT["tactile"], smooth_all=True)

    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        builder = MeshBuilder()
        builder.add_box(-half, half, side * SIDE_PLATFORM_Y1, side * (SIDE_PLATFORM_Y1 + 0.10),
                        -0.30, 0.02)
        builder.build("floor_platform_edge_plate_" + label, coll, MAT["steel_dark"])


# ---------------------------------------------------------------------------
# СВОДЫ
# ---------------------------------------------------------------------------


def build_vaults(collections):
    coll = collections["VAULTS"]

    profile = vault_shell_profile(HALL_HALF, CENTRAL_SPRING_Z, CENTRAL_CROWN_Z,
                                  VAULT_THICKNESS, VAULT_SEGMENTS)
    builder = MeshBuilder()
    builder.add_prism(profile, "x", -STATION_END_X - 0.04, STATION_END_X + 0.04, True, False)
    obj = builder.build("vault_central_hall", coll, MAT["plaster"], smooth_all=True)

    rib = arch_band_profile(HALL_HALF, CENTRAL_SPRING_Z, CENTRAL_CROWN_Z,
                            CENTRAL_RIB_PROUD, VAULT_SEGMENTS)
    rib_mesh = None
    for index in range(PYLON_COUNT):
        builder = MeshBuilder()
        builder.add_prism(rib, "x", -CENTRAL_RIB_WIDTH / 2.0, CENTRAL_RIB_WIDTH / 2.0, True, False)
        name = "vault_rib_central_%02d" % (index + 1)
        if rib_mesh is None:
            rib_obj = builder.build(name, coll, MAT["plaster"], smooth_all=True)
            rib_mesh = rib_obj.data
        else:
            rib_obj = bpy.data.objects.new(name, rib_mesh)
            coll.objects.link(rib_obj)
        rib_obj.location = (PYLON_X[index], 0.0, 0.0)

    side_profile = vault_shell_profile(SIDE_HALL_HALF, SIDE_SPRING_Z, SIDE_CROWN_Z,
                                       VAULT_THICKNESS, VAULT_SEGMENTS)
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        builder = MeshBuilder()
        builder.add_prism(side_profile, "x", -SIDE_END_X - 0.04, SIDE_END_X + 0.04, True, False)
        vault_obj = builder.build("vault_side_hall_" + label, coll, MAT["concrete"], smooth_all=True)
        vault_obj.location = (0.0, side * SIDE_HALL_MID, 0.0)

    rib = arch_band_profile(SIDE_HALL_HALF, SIDE_SPRING_Z, SIDE_CROWN_Z,
                            SIDE_RIB_PROUD, VAULT_SEGMENTS)
    rib_mesh = None
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        index = 0
        x = -(SIDE_END_X - 1.0)
        while x <= (SIDE_END_X - 1.0) + 0.1:
            builder = MeshBuilder()
            builder.add_prism(rib, "x", -SIDE_RIB_WIDTH / 2.0, SIDE_RIB_WIDTH / 2.0, True, False)
            name = "vault_rib_%s_%02d" % (label, index + 1)
            if rib_mesh is None:
                obj = builder.build(name, coll, MAT["concrete"], smooth_all=True)
                rib_mesh = obj.data
            else:
                obj = bpy.data.objects.new(name, rib_mesh)
                coll.objects.link(obj)
            obj.location = (x, side * SIDE_HALL_MID, 0.0)
            index = index + 1
            x = x + SIDE_RIB_PITCH

    builder = MeshBuilder()
    builder.add_box(-STATION_END_X, STATION_END_X, PYLON_Y0, PYLON_Y1, CORNICE_TOP_Z, CORNICE_TOP_Z + 0.28)
    builder.build("structure_pylon_strip_slab_right", collections["STRUCTURE"], MAT["plaster"])
    builder = MeshBuilder()
    builder.add_box(-STATION_END_X, STATION_END_X, -PYLON_Y1, -PYLON_Y0, CORNICE_TOP_Z, CORNICE_TOP_Z + 0.28)
    builder.build("structure_pylon_strip_slab_left", collections["STRUCTURE"], MAT["plaster"])

    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        builder = MeshBuilder()
        builder.add_box(-STATION_END_X, STATION_END_X, side * PYLON_Y0, side * PYLON_Y1,
                        CORNICE_TOP_Z + 0.26, CENTRAL_CROWN_Z + VAULT_THICKNESS)
        builder.build("structure_pylon_strip_backfill_" + label, collections["STRUCTURE"], MAT["concrete_dark"])


# ---------------------------------------------------------------------------
# ПИЛОНЫ-КЛИНЬЯ И НИШИ МЕЖДУ НИМИ
# ---------------------------------------------------------------------------


def pier_front_y(side, height):
    if height <= 0.0:
        t = 0.0
    elif height >= PIER_TOP_Z:
        t = 1.0
    else:
        t = height / PIER_TOP_Z
    front = PIER_BASE_FRONT_Y + (PIER_TOP_FRONT_Y - PIER_BASE_FRONT_Y) * t
    return side * front


def pier_plan(center_x, side, top):
    if top:
        front_half = PIER_TOP_FRONT_HALF
        front_y = PIER_TOP_FRONT_Y
        back_half = PIER_TOP_HALF
        facet_y = PIER_TOP_FACET_Y
    else:
        front_half = PIER_BASE_FRONT_HALF
        front_y = PIER_BASE_FRONT_Y
        back_half = PIER_BASE_HALF
        facet_y = PIER_BASE_FACET_Y
    y_front = side * front_y
    y_facet = side * facet_y
    y_back = side * PYLON_Y1
    points = [
        (center_x - front_half, y_front),
        (center_x + front_half, y_front),
        (center_x + back_half, y_facet),
        (center_x + back_half, y_back),
        (center_x - back_half, y_back),
        (center_x - back_half, y_facet),
    ]
    return points


def build_piers(collections):
    coll = collections["PYLONS"]
    for side in (1, -1):
        label = "right" if side > 0 else "left"
        for index in range(PYLON_COUNT):
            cx = PYLON_X[index]
            builder = MeshBuilder()
            builder.add_loft(pier_plan(0.0, side, False), pier_plan(0.0, side, True),
                             0.0, PIER_TOP_Z)
            obj = builder.build("pylon_%s_%02d" % (label, index + 1), coll,
                                MAT["pier_stone"], 2.8)
            obj.location = (cx, 0.0, 0.0)

    for side in (1, -1):
        label = "right" if side > 0 else "left"
        for index in range(SPAN_COUNT):
            build_bay_span(collections, side, label, index + 1, SPAN_CENTERS[index])

def bay_wall_contour(half, height, hole_half, bottom, spring, crown, segments):
    """Контур стены пролёта: прямоугольник с нишей, открытой вниз."""
    points = [(-half, 0.0), (-half, height), (half, height), (half, 0.0),
              (hole_half, 0.0)]
    if bottom > 1e-6:
        points.append((hole_half, bottom))
    arc = arch_profile(hole_half, spring, crown, segments)
    index = len(arc) - 1
    while index >= 0:
        points.append(arc[index])
        index = index - 1
    if bottom > 1e-6:
        points.append((-hole_half, bottom))
    points.append((-hole_half, 0.0))
    return points


def build_wall_bay(collections, side, label, span, x_center):
    """Нечётный пролёт: глухая стена 0.5 м, ниша 0.3 м, подсвеченная панель, цоколь."""
    walls = collections["WALLS"]
    art = collections["ART"]
    half = BAY_WALL_HALF
    y_face = side * BAY_WALL_Y0
    y_back = side * BAY_WALL_Y1
    y_niche = side * (BAY_WALL_Y0 + NICHE_DEPTH)

    contour = bay_wall_contour(half, BAY_WALL_TOP_Z, NICHE_HALF, NICHE_BOTTOM,
                               NICHE_SPRING, NICHE_CROWN, 36)
    builder = MeshBuilder()
    builder.add_prism(contour, "y", min(y_face, y_niche), max(y_face, y_niche), False, False)
    obj = builder.build("bay_wall_%s_%02d" % (label, span), walls, MAT["plaster"], 2.6)
    obj.location = (x_center, 0.0, 0.0)

    builder = MeshBuilder()
    builder.add_box(x_center - half, x_center + half, min(y_niche, y_back),
                    max(y_niche, y_back), 0.0, BAY_WALL_TOP_Z)
    builder.build("bay_wall_core_%s_%02d" % (label, span), walls, MAT["plaster"], 2.6)

    builder = MeshBuilder()
    y_rear = side * (PYLON_Y1 - 0.25)
    builder.add_box(x_center - half, x_center + half, min(y_back, y_rear),
                    max(y_back, y_rear), 0.0, BAY_WALL_TOP_Z)
    builder.build("bay_wall_backing_%s_%02d" % (label, span), walls, MAT["plaster"], 2.6)

    y_plinth = side * (BAY_WALL_Y0 - BAY_PLINTH_PROUD)
    builder = MeshBuilder()
    builder.add_box(x_center - half + 0.09, x_center + half - 0.09, min(y_plinth, y_back),
                    max(y_plinth, y_back), 0.0, BAY_PLINTH_TOP)
    builder.build("bay_plinth_%s_%02d" % (label, span), walls, MAT["basalt"], 2.0)

    panel_half = NICHE_HALF - NICHE_PANEL_GAP
    plate = [(-panel_half, NICHE_BOTTOM), (-panel_half, NICHE_SPRING)]
    arc = arch_profile(panel_half, NICHE_SPRING, NICHE_CROWN - NICHE_PANEL_GAP, 36)
    plate.extend(arc[1:])
    plate.append((panel_half, NICHE_BOTTOM))

    def panel_uv(co):
        u = (co.x + panel_half) / (2.0 * panel_half)
        v = (co.z - NICHE_BOTTOM) / (NICHE_CROWN - NICHE_BOTTOM)
        return (u, v)

    y_out = side * (BAY_WALL_Y0 + NICHE_DEPTH - 0.005)
    y_in = side * (BAY_WALL_Y0 + NICHE_DEPTH - 0.035)
    builder = MeshBuilder()
    builder.add_prism(plate, "y", min(y_out, y_in), max(y_out, y_in), False, False)
    panel = builder.build("niche_panel_%s_%02d" % (label, span), art, MAT["niche_panel"],
                          uv_fn=panel_uv)
    panel.location = (x_center, 0.0, 0.0)


def build_arch_bay(collections, side, label, span, x_center):
    """Чётный пролёт: сквозной арочный проём из зала в путевой зал, с архивольтом."""
    walls = collections["WALLS"]
    half = BAY_WALL_HALF
    y_front = side * BAY_WALL_Y0
    y_back = side * PYLON_Y1

    contour = bay_wall_contour(half, BAY_WALL_TOP_Z, ARCH_HALF, 0.0,
                               ARCH_SPRING, ARCH_CROWN, 48)
    builder = MeshBuilder()
    builder.add_prism(contour, "y", min(y_front, y_back), max(y_front, y_back), False, False)
    obj = builder.build("arch_%s_%02d" % (label, span), walls, MAT["plaster"], 2.6)
    obj.location = (x_center, 0.0, 0.0)

    y_out = side * (BAY_WALL_Y0 - ARCHIVOLT_PROUD)
    outer = arch_profile(ARCH_HALF + ARCHIVOLT, ARCH_SPRING, ARCH_CROWN, 48)
    inner = arch_profile(ARCH_HALF, ARCH_SPRING, ARCH_CROWN, 48)
    band = list(outer)
    index = len(inner) - 1
    while index >= 0:
        band.append(inner[index])
        index = index - 1
    builder = MeshBuilder()
    builder.add_prism(band, "y", min(y_out, y_front), max(y_out, y_front), False, False)
    obj = builder.build("arch_volute_%s_%02d" % (label, span), walls, MAT["plaster"], 2.6)
    obj.location = (x_center, 0.0, 0.0)

    for leg in (-1, 1):
        x_a = x_center + leg * ARCH_HALF
        x_b = x_center + leg * (ARCH_HALF + ARCHIVOLT)
        tag = "b" if leg > 0 else "a"
        builder = MeshBuilder()
        builder.add_box(min(x_a, x_b), max(x_a, x_b), min(y_out, y_front),
                        max(y_out, y_front), 0.0, ARCH_SPRING)
        builder.build("arch_volute_leg_%s_%02d_%s" % (label, span, tag), walls, MAT["plaster"])


def build_bay_span(collections, side, label, span, x_center):
    if span % 2 == 1:
        build_wall_bay(collections, side, label, span, x_center)
    else:
        build_arch_bay(collections, side, label, span, x_center)

def build_mural(collections):
    art = collections["ART"]
    wall = collections["WALLS"]
    x_face = MURAL_X + 0.02
    y_half = MURAL_HALF

    builder = MeshBuilder()
    builder.add_box(MURAL_X - HALL_END_THICKNESS, MURAL_X, -HALL_HALF - 0.4, HALL_HALF + 0.4,
                    -0.6, CENTRAL_CROWN_Z + 0.5)
    builder.build("wall_end_central_dead", wall, MAT["plaster"])

    steps = 48
    plate = [(-y_half, 0.0)]
    for i in range(steps, -1, -1):
        phi = math.pi * i / steps
        plate.append((y_half * math.cos(phi), MURAL_ARCH_SPRING + y_half * math.sin(phi)))
    plate.append((y_half, 0.0))

    def mural_uv(co):
        u = (co.y + y_half) / MURAL_WIDTH
        v = co.z / MURAL_HEIGHT
        return (u, v)

    builder = MeshBuilder()
    builder.add_prism(plate, "x", x_face, x_face + MURAL_PLATE_DEPTH, False, False)
    builder.build("art_mural_plate", art, MAT["mural"], uv_fn=mural_uv)

    frame_half = y_half + 0.13
    frame = arch_band_profile(frame_half, MURAL_ARCH_SPRING, MURAL_ARCH_SPRING + frame_half, 0.13, steps)
    builder = MeshBuilder()
    builder.add_prism(frame, "x", x_face + MURAL_PLATE_DEPTH - 0.01, x_face + MURAL_PLATE_DEPTH + 0.05,
                      False, False)
    builder.build("art_mural_frame", art, MAT["stone_white"])

    x_surface = x_face + MURAL_PLATE_DEPTH
    count = 34
    for i in range(count):
        angle = math.pi * (i + 0.5) / count
        cy = (y_half + 0.065) * math.cos(angle)
        cz = MURAL_ARCH_SPRING + (y_half + 0.065) * math.sin(angle)
        size = 0.155
        if i % 2 == 1:
            size = 0.10
        diamond = [(cy - size, cz), (cy, cz + size * 1.45), (cy + size, cz), (cy, cz - size * 1.45)]
        add_relief("art_mural_cartouche_%02d" % (i + 1), diamond, "yz", x_surface,
                   0.055, MAT["stone_white"], art, bevel=0.006)
        inner = [(cy - size * 0.55, cz), (cy, cz + size * 0.8), (cy + size * 0.55, cz),
                 (cy, cz - size * 0.8)]
        add_relief("art_mural_cartouche_orn_%02d" % (i + 1), inner, "yz", x_surface + 0.045,
                   0.028, MAT["copper"], art, bevel=0.004)

    build_mural_tower(collections, x_surface)
    build_mural_horses(collections, x_surface)


def build_mural_tower(collections, x_surface):
    art = collections["ART"]
    builder = MeshBuilder()
    builder.add_cylinder("z", 3.28, 3.42, 0.0, 0.0, 0.20, 20)
    builder.add_cylinder("z", 3.40, 4.05, 0.0, 0.0, 0.075, 16)
    builder.add_cylinder("z", 4.05, 4.22, 0.0, 0.0, 0.045, 12)
    builder.add_cylinder("z", 3.36, 3.44, 0.0, 0.0, 0.26, 20)
    obj = builder.build("art_mural_bayterek", art, MAT["gold"])
    obj.location = (x_surface + 0.03, 0.0, 0.0)
    orb = MeshBuilder()
    orb.add_sphere((0.0, 0.0, 0.0), 0.155, 20, 12)
    obj2 = orb.build("art_mural_bayterek_orb", art, MAT["gold"])
    obj2.location = (x_surface + 0.03, 0.0, 3.62)
    rings = MeshBuilder()
    rings.add_torus((0.0, 0.0, 0.0), 0.245, 0.022, 24, 6)
    obj3 = rings.build("art_mural_bayterek_rings", art, MAT["gold"])
    obj3.location = (x_surface + 0.03, 0.0, 3.96)


def horse_outline():
    body = [(-0.44, 0.63), (-0.35, 0.72), (-0.20, 0.76), (-0.05, 0.74), (0.06, 0.76),
            (0.10, 0.85), (0.15, 0.94), (0.20, 1.00), (0.24, 1.06), (0.30, 1.02),
            (0.34, 0.96), (0.40, 0.90), (0.415, 0.855), (0.36, 0.845), (0.30, 0.83),
            (0.245, 0.80), (0.20, 0.72), (0.225, 0.63), (0.15, 0.50), (0.02, 0.47),
            (-0.10, 0.47), (-0.23, 0.49), (-0.33, 0.52), (-0.42, 0.565)]
    return body


def horse_legs():
    return [
        [(0.14, 0.62), (0.22, 0.50), (0.32, 0.38), (0.40, 0.26), (0.43, 0.15), (0.47, 0.12),
         (0.46, 0.06), (0.415, 0.06), (0.395, 0.14), (0.34, 0.24), (0.26, 0.36), (0.15, 0.47),
         (0.07, 0.58)],
        [(0.02, 0.60), (0.06, 0.48), (0.11, 0.34), (0.17, 0.22), (0.19, 0.13), (0.23, 0.10),
         (0.215, 0.04), (0.175, 0.04), (0.16, 0.12), (0.12, 0.23), (0.07, 0.34), (0.02, 0.46),
         (-0.025, 0.58)],
        [(-0.29, 0.62), (-0.33, 0.48), (-0.39, 0.32), (-0.45, 0.20), (-0.47, 0.12), (-0.505, 0.09),
         (-0.495, 0.03), (-0.455, 0.03), (-0.44, 0.11), (-0.41, 0.21), (-0.355, 0.34), (-0.295, 0.47),
         (-0.235, 0.58)],
        [(-0.39, 0.62), (-0.47, 0.50), (-0.55, 0.36), (-0.61, 0.22), (-0.635, 0.12), (-0.668, 0.09),
         (-0.655, 0.03), (-0.615, 0.04), (-0.60, 0.13), (-0.56, 0.24), (-0.50, 0.37), (-0.43, 0.50),
         (-0.345, 0.60)],
    ]


def horse_tail():
    return [(-0.40, 0.66), (-0.50, 0.60), (-0.60, 0.55), (-0.68, 0.48), (-0.61, 0.45),
            (-0.52, 0.49), (-0.44, 0.54), (-0.37, 0.58)]


def build_mural_horses(collections, x_face):
    art = collections["ART"]
    positions = [-3.30, -2.42, -1.54, -0.66, 0.22, 1.10, 1.98]
    for index in range(len(positions)):
        cx = positions[index]
        scale = 0.94
        if index % 2 == 1:
            scale = 0.86
        base_z = 1.00
        if index % 2 == 1:
            base_z = 1.11
        points = []
        for point in horse_outline():
            points.append((cx + point[0] * scale, base_z + point[1] * scale))
        add_relief("art_mural_horse_%02d" % (index + 1), points, "yz", x_face - 0.004,
                   0.062, MAT["ceramic"], art, bevel=0.010)
        legs = horse_legs()
        for leg_index in range(len(legs)):
            points = []
            for point in legs[leg_index]:
                points.append((cx + point[0] * scale, base_z + point[1] * scale))
            add_relief("art_mural_horse_%02d_leg_%d" % (index + 1, leg_index + 1), points, "yz",
                       x_face - 0.002, 0.050, MAT["ceramic"], art, bevel=0.008)
        points = []
        for point in horse_tail():
            points.append((cx + point[0] * scale, base_z + point[1] * scale))
        add_relief("art_mural_horse_%02d_tail" % (index + 1), points, "yz", x_face - 0.002,
                   0.050, MAT["ceramic"], art, bevel=0.008)

    builder = MeshBuilder()
    x = -3.95
    while x < 2.90:
        pts = []
        pts.append((x, 0.90))
        pts.append((x + 0.14, 0.99))
        pts.append((x + 0.28, 0.92))
        pts.append((x + 0.42, 1.01))
        pts.append((x + 0.42, 0.93))
        pts.append((x + 0.28, 0.85))
        pts.append((x + 0.14, 0.92))
        builder.add_prism(pts, "y", x_face + 0.004, x_face + 0.052, False, False)
        x = x + 0.42
    builder.build("art_mural_ground_waves", art, MAT["ceramic"])
# ---------------------------------------------------------------------------
# БОКОВЫЕ ЗАЛЫ, ПУТИ, ТОННЕЛИ
# ---------------------------------------------------------------------------


def build_side_halls(collections):
    walls = collections["WALLS"]
    tracks = collections["TRACKS"]
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        ymin = min(side * SIDE_HALL_Y0, side * SIDE_HALL_Y1)
        ymax = max(side * SIDE_HALL_Y0, side * SIDE_HALL_Y1)

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * SIDE_HALL_Y1, side * (SIDE_HALL_Y1 + 0.45)),
                        max(side * SIDE_HALL_Y1, side * (SIDE_HALL_Y1 + 0.45)),
                        TROUGH_FLOOR_Z - 0.45, SIDE_SPRING_Z)
        builder.build("wall_side_outer_" + label, walls, MAT["concrete"], 4.0)

        wall_face = side * (SIDE_HALL_Y1 - 0.065)
        face_a = wall_face
        face_b = side * (SIDE_HALL_Y1 - 0.005)

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(face_a, face_b), max(face_a, face_b),
                        WALL_PANEL_BOTTOM, WALL_PANEL_TOP)
        builder.build("wall_track_cladding_" + label, walls, MAT["cladding"], 3.0)

        plinth_a = side * (SIDE_HALL_Y1 - 0.071)
        plinth_b = side * (SIDE_HALL_Y1 - 0.002)
        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(plinth_a, plinth_b), max(plinth_a, plinth_b),
                        TROUGH_FLOOR_Z - 0.05, TRACK_WALL_PLINTH_TOP)
        builder.build("wall_track_plinth_" + label, walls, MAT["granite_brown"])

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * (SIDE_HALL_Y1 - 0.10), side * (SIDE_HALL_Y1 - 0.02)),
                        max(side * (SIDE_HALL_Y1 - 0.10), side * (SIDE_HALL_Y1 - 0.02)),
                        WALL_PANEL_TOP, WALL_PANEL_TOP + 0.06)
        builder.build("wall_track_cap_" + label, walls, MAT["steel_dark"])

        for end in (1, -1):
            if end > 0:
                tag = "pos"
            else:
                tag = "neg"
            builder = MeshBuilder()
            builder.add_box(end * STATION_END_X, end * SIDE_END_X, min(side * PYLON_Y0, side * PYLON_Y1),
                            max(side * PYLON_Y0, side * PYLON_Y1), TROUGH_FLOOR_Z - 0.3, SIDE_SPRING_Z)
            builder.build("wall_side_inner_end_%s_%s" % (tag, label), walls, MAT["cladding"], 3.0)

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, ymin, ymax, TROUGH_FLOOR_Z - 0.4, TROUGH_FLOOR_Z)
        builder.build("track_bed_" + label, tracks, MAT["ballast"], 4.0)

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * (SIDE_PLATFORM_Y1 + 0.35), side * SIDE_PLATFORM_Y1),
                        max(side * (SIDE_PLATFORM_Y1 + 0.35), side * SIDE_PLATFORM_Y1),
                        TROUGH_FLOOR_Z - 0.4, 0.0)
        builder.build("track_edge_wall_" + label, tracks, MAT["concrete_dark"], 4.0)

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * 10.2, side * 10.45), max(side * 10.2, side * 10.45),
                        TROUGH_FLOOR_Z, TROUGH_FLOOR_Z + 0.06)
        builder.build("track_drain_channel_" + label, tracks, MAT["steel_dark"])

        count = int((2.0 * SIDE_END_X) / SLEEPER_PITCH)
        builder = MeshBuilder()
        for i in range(count):
            x = -SIDE_END_X + SLEEPER_PITCH * (i + 0.5)
            builder.add_box(x - 0.13, x + 0.13, TRACK_AXIS_Y - SLEEPER_LENGTH / 2.0,
                            TRACK_AXIS_Y + SLEEPER_LENGTH / 2.0,
                            SLEEPER_TOP_Z - 0.20, SLEEPER_TOP_Z)
        sleeper_obj = builder.build("track_sleepers_" + label, tracks, MAT["concrete_dark"])
        sleeper_obj.location = (0.0, side * TRACK_AXIS_Y - TRACK_AXIS_Y, 0.0)

        rail_profile = [
            (-0.075, 0.0), (0.075, 0.0), (0.075, 0.022), (0.030, 0.055),
            (0.030, RAIL_HEIGHT - 0.035), (0.036, RAIL_HEIGHT - 0.018),
            (0.036, RAIL_HEIGHT - 0.004), (0.028, RAIL_HEIGHT),
            (-0.028, RAIL_HEIGHT), (-0.036, RAIL_HEIGHT - 0.004),
            (-0.036, RAIL_HEIGHT - 0.018), (-0.030, RAIL_HEIGHT - 0.035),
            (-0.030, 0.055), (-0.075, 0.022),
        ]
        for rail_side in (-1, 1):
            y_center = side * TRACK_AXIS_Y + rail_side * TRACK_GAUGE / 2.0
            builder = MeshBuilder()
            profile = []
            for point in rail_profile:
                profile.append((y_center + point[0], SLEEPER_TOP_Z + point[1]))
            builder.add_prism(profile, "x", -SIDE_END_X, SIDE_END_X, True, False)
            tag = "inner"
            if rail_side > 0:
                tag = "outer"
            builder.build("track_rail_%s_%s" % (label, tag), tracks, MAT["rail"])

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * CONTACT_RAIL_Y - 0.055, side * CONTACT_RAIL_Y + 0.055),
                        max(side * CONTACT_RAIL_Y - 0.055, side * CONTACT_RAIL_Y + 0.055),
                        CONTACT_RAIL_TOP_Z - 0.12, CONTACT_RAIL_TOP_Z)
        builder.build("track_contact_rail_" + label, tracks, MAT["rail_contact"])

        builder = MeshBuilder()
        x = -SIDE_END_X + 1.0
        while x < SIDE_END_X - 0.5:
            builder.add_box(x - 0.09, x + 0.09, side * (CONTACT_RAIL_Y - 0.24), side * (CONTACT_RAIL_Y + 0.24),
                            CONTACT_RAIL_TOP_Z - 0.30, CONTACT_RAIL_TOP_Z - 0.12)
            x = x + 3.0
        builder.build("track_contact_brackets_" + label, tracks, MAT["steel_dark"])

        builder = MeshBuilder()
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * 16.55, side * 16.95), max(side * 16.55, side * 16.95),
                        CONTACT_RAIL_TOP_Z + 0.24, CONTACT_RAIL_TOP_Z + 0.30)
        builder.add_box(-SIDE_END_X, SIDE_END_X, min(side * 16.55, side * 16.60), max(side * 16.55, side * 16.60),
                        CONTACT_RAIL_TOP_Z + 0.30, CONTACT_RAIL_TOP_Z + 0.62)
        builder.build("track_cable_tray_" + label, tracks, MAT["steel_dark"])


def add_bore_wall(builder, x0, x1, y_min, y_max, z_min, z_max, y_center, z_center, radius, segments):
    """Торцевая стена с круглым отверстием: коробка вокруг + плоское кольцо + обделка."""
    square = radius
    builder.add_box(x0, x1, y_min, y_center - square, z_min, z_max)
    builder.add_box(x0, x1, y_center + square, y_max, z_min, z_max)
    builder.add_box(x0, x1, y_center - square, y_center + square, z_min, z_center - square)
    builder.add_box(x0, x1, y_center - square, y_center + square, z_center + square, z_max)

    inner = []
    outer = []
    for i in range(segments):
        angle = 2.0 * math.pi * i / segments
        cosine = math.cos(angle)
        sine = math.sin(angle)
        inner.append((y_center + radius * cosine, z_center + radius * sine))
        if abs(cosine) < 1e-9:
            cosine = 1e-9
        if abs(sine) < 1e-9:
            sine = 1e-9
        ty = square / abs(cosine)
        tz = square / abs(sine)
        t = min(ty, tz)
        outer.append((y_center + t * cosine, z_center + t * sine))

    base = len(builder.vertices)
    for point in inner:
        builder.vertices.append((x0, point[0], point[1]))
    for point in inner:
        builder.vertices.append((x1, point[0], point[1]))
    for point in outer:
        builder.vertices.append((x0, point[0], point[1]))
    for point in outer:
        builder.vertices.append((x1, point[0], point[1]))

    n = segments
    for i in range(n):
        i2 = (i + 1) % n
        a = base + i
        b = base + i2
        c = base + n + i
        d = base + n + i2
        oa = base + 2 * n + i
        ob = base + 2 * n + i2
        builder.add_face((a, b, d, c), True)
        builder.add_face((oa, a, b, ob), False)
        builder.add_face((base + 2 * n + i, base + 3 * n + i, base + 3 * n + i2, base + 2 * n + i2), False)


def tunnel_section(radius, invert, segments, extra=0.0):
    """Сечение тоннеля: лоток, вертикальные стены, полуциркульный свод."""
    r = radius + extra
    bottom = invert - extra
    points = [(-r, bottom), (-r, 0.0)]
    for i in range(1, segments + 1):
        angle = math.pi - math.pi * i / segments
        points.append((r * math.cos(angle), r * math.sin(angle)))
    points.append((r, bottom))
    return points


def build_tunnel_mouths(collections):
    """Тоннель продолжается за станцией 32 м и уходит в тёмный портал, пути сквозные."""
    shell = collections["WALLS"]
    tracks = collections["TRACKS"]
    segments = 56
    invert = TROUGH_FLOOR_Z - TUNNEL_BORE_Z
    for end in (1, -1):
        label = "pos" if end > 0 else "neg"
        for side in (1, -1):
            side_label = "right" if side > 0 else "left"
            tag = label + "_" + side_label
            y_min = min(side * SIDE_HALL_Y0, side * SIDE_HALL_Y1)
            y_max = max(side * SIDE_HALL_Y0, side * SIDE_HALL_Y1)
            yc = side * TRACK_AXIS_Y

            builder = MeshBuilder()
            add_bore_wall(builder, end * SIDE_END_X, end * (SIDE_END_X + 0.45), y_min, y_max,
                          TROUGH_FLOOR_Z - 0.45, SIDE_CROWN_Z + VAULT_THICKNESS,
                          yc, TUNNEL_BORE_Z, TUNNEL_BORE_RADIUS, segments)
            builder.build("wall_end_side_" + tag, shell, MAT["concrete"], 4.0)

            x0 = end * (SIDE_END_X + 0.45)
            x1 = end * (SIDE_END_X + 0.45 + TUNNEL_LENGTH)
            a = min(x0, x1)
            b = max(x0, x1)

            inner = tunnel_section(TUNNEL_BORE_RADIUS, invert, segments)
            outer = tunnel_section(TUNNEL_BORE_RADIUS, invert, segments, 0.35)
            band = list(inner)
            index = len(outer) - 1
            while index >= 0:
                band.append(outer[index])
                index = index - 1
            builder = MeshBuilder()
            builder.add_prism(band, "x", a, b, True, False)
            obj = builder.build("tunnel_lining_" + tag, shell, MAT["concrete_dark"])
            obj.location = (0.0, yc, TUNNEL_BORE_Z)

            builder = MeshBuilder()
            builder.add_box(a, b, min(side * (TRACK_AXIS_Y - 1.70), side * (TRACK_AXIS_Y + 1.70)),
                            max(side * (TRACK_AXIS_Y - 1.70), side * (TRACK_AXIS_Y + 1.70)),
                            TROUGH_FLOOR_Z - 0.35, TROUGH_FLOOR_Z + 0.45)
            builder.build("tunnel_bed_" + tag, tracks, MAT["ballast"], 4.0)

            builder = MeshBuilder()
            count = int(TUNNEL_LENGTH / SLEEPER_PITCH)
            for i in range(count + 1):
                x = a + SLEEPER_PITCH * (i + 0.5)
                y0 = side * TRACK_AXIS_Y - SLEEPER_LENGTH / 2.0
                y1 = side * TRACK_AXIS_Y + SLEEPER_LENGTH / 2.0
                builder.add_box(x - 0.13, x + 0.13, min(y0, y1), max(y0, y1),
                                SLEEPER_TOP_Z - 0.20, SLEEPER_TOP_Z)
            builder.build("tunnel_sleepers_" + tag, tracks, MAT["concrete_dark"])

            for rail_side in (-1, 1):
                y_r = side * TRACK_AXIS_Y + rail_side * TRACK_GAUGE / 2.0
                builder = MeshBuilder()
                builder.add_box(a, b, y_r - 0.075, y_r + 0.075, SLEEPER_TOP_Z,
                                SLEEPER_TOP_Z + RAIL_HEIGHT)
                rail_tag = "inner" if rail_side < 0 else "outer"
                builder.build("tunnel_rail_%s_%s" % (tag, rail_tag), tracks, MAT["rail"])

            x_portal = end * (SIDE_END_X + 0.45 + TUNNEL_LENGTH)
            builder = MeshBuilder()
            add_bore_wall(builder, min(x_portal, x_portal + end * 0.40),
                          max(x_portal, x_portal + end * 0.40),
                          yc - TUNNEL_BORE_RADIUS - 0.60, yc + TUNNEL_BORE_RADIUS + 0.60,
                          TROUGH_FLOOR_Z - 0.60, TUNNEL_BORE_Z + TUNNEL_BORE_RADIUS + 0.60,
                          yc, TUNNEL_BORE_Z, TUNNEL_BORE_RADIUS, segments)
            builder.build("tunnel_portal_" + tag, shell, MAT["concrete"], 4.0)

            builder = MeshBuilder()
            x_plug = x_portal + end * 0.40
            builder.add_cylinder("x", min(x_plug, x_plug + end * 0.50),
                                 max(x_plug, x_plug + end * 0.50), yc, TUNNEL_BORE_Z,
                                 TUNNEL_BORE_RADIUS, segments)
            builder.build("tunnel_portal_dark_" + tag, shell, MAT["black_hole"])

# ---------------------------------------------------------------------------
# ХУДОЖЕСТВЕННЫЕ ПАНЕЛИ
# ---------------------------------------------------------------------------


def limb_points(p0, p1, w0, w1):
    dx = p1[0] - p0[0]
    dz = p1[1] - p0[1]
    length = math.hypot(dx, dz)
    if length < 1e-6:
        length = 1e-6
    nx = -dz / length
    nz = dx / length
    return [
        (p0[0] + nx * w0, p0[1] + nz * w0),
        (p1[0] + nx * w1, p1[1] + nz * w1),
        (p1[0] - nx * w1, p1[1] - nz * w1),
        (p0[0] - nx * w0, p0[1] - nz * w0),
    ]


def saiga_shapes():
    shapes = []
    shapes.append([(-0.78, 0.52), (-0.66, 0.70), (-0.42, 0.80), (-0.10, 0.82), (0.22, 0.80),
                   (0.42, 0.74), (0.50, 0.64), (0.44, 0.54), (0.24, 0.50), (-0.06, 0.48),
                   (-0.40, 0.48), (-0.66, 0.48)])
    shapes.append([(0.34, 0.76), (0.46, 0.94), (0.58, 1.04), (0.72, 1.06), (0.86, 0.98),
                   (0.96, 0.86), (1.00, 0.74), (0.94, 0.68), (0.84, 0.72), (0.74, 0.80),
                   (0.64, 0.80), (0.56, 0.72), (0.44, 0.66)])
    shapes.append(limb_points((-0.62, 0.50), (-0.66, 0.06), 0.075, 0.035))
    shapes.append(limb_points((-0.46, 0.50), (-0.40, 0.05), 0.070, 0.032))
    shapes.append(limb_points((0.26, 0.50), (0.30, 0.06), 0.070, 0.032))
    shapes.append(limb_points((0.40, 0.50), (0.46, 0.07), 0.065, 0.030))
    shapes.append([(0.58, 1.00), (0.58, 1.24), (0.68, 1.38), (0.79, 1.36), (0.72, 1.20),
                   (0.68, 1.00)])
    shapes.append([(0.72, 1.02), (0.76, 1.26), (0.89, 1.38), (0.97, 1.33), (0.87, 1.20),
                   (0.82, 1.00)])
    return shapes


def bustard_shapes():
    shapes = []
    shapes.append([(-0.55, 0.52), (-0.40, 0.68), (-0.16, 0.74), (0.10, 0.72), (0.30, 0.66),
                   (0.40, 0.58), (0.34, 0.48), (0.10, 0.44), (-0.18, 0.44), (-0.42, 0.46)])
    shapes.append([(-0.50, 0.60), (-0.70, 0.72), (-0.84, 0.78), (-0.86, 0.70), (-0.72, 0.60),
                   (-0.58, 0.52)])
    shapes.append([(0.30, 0.68), (0.42, 0.88), (0.50, 1.04), (0.58, 1.10), (0.66, 1.06),
                   (0.62, 0.96), (0.54, 0.88), (0.46, 0.70)])
    shapes.append([(0.58, 1.06), (0.70, 1.20), (0.80, 1.20), (0.82, 1.14), (0.72, 1.08),
                   (0.64, 1.00)])
    shapes.append(limb_points((-0.10, 0.46), (-0.12, 0.05), 0.035, 0.022))
    shapes.append(limb_points((0.12, 0.46), (0.14, 0.05), 0.035, 0.022))
    shapes.append(limb_points((-0.06, 0.44), (-0.06, 0.00), 0.026, 0.018))
    shapes.append(limb_points((0.08, 0.44), (0.08, 0.00), 0.026, 0.018))
    return shapes


def roe_deer_shapes():
    shapes = []
    shapes.append([(-0.62, 0.56), (-0.50, 0.70), (-0.26, 0.76), (0.02, 0.74), (0.24, 0.70),
                   (0.36, 0.62), (0.30, 0.52), (0.06, 0.48), (-0.20, 0.48), (-0.46, 0.50)])
    shapes.append([(0.28, 0.70), (0.36, 0.90), (0.42, 1.04), (0.50, 1.10), (0.60, 1.06),
                   (0.62, 0.98), (0.52, 0.94), (0.46, 0.84), (0.42, 0.68)])
    shapes.append(limb_points((-0.46, 0.52), (-0.48, 0.05), 0.060, 0.026))
    shapes.append(limb_points((-0.30, 0.52), (-0.26, 0.05), 0.055, 0.024))
    shapes.append(limb_points((0.18, 0.52), (0.20, 0.06), 0.055, 0.024))
    shapes.append(limb_points((0.30, 0.52), (0.34, 0.06), 0.050, 0.022))
    shapes.append([(0.52, 1.08), (0.50, 1.30), (0.44, 1.42), (0.47, 1.44), (0.56, 1.32),
                   (0.58, 1.10)])
    shapes.append([(0.58, 1.08), (0.64, 1.30), (0.72, 1.40), (0.74, 1.36), (0.68, 1.24),
                   (0.64, 1.06)])
    shapes.append([(0.50, 1.26), (0.40, 1.36), (0.36, 1.44), (0.40, 1.42), (0.50, 1.32)])
    shapes.append([(0.66, 1.24), (0.76, 1.32), (0.82, 1.40), (0.78, 1.30), (0.70, 1.20)])
    return shapes


def yurt_shapes(scale=1.0):
    shapes = []
    body = [(-0.52 * scale, 0.0), (0.52 * scale, 0.0)]
    steps = 20
    for i in range(steps + 1):
        phi = math.pi * i / steps
        body.append((0.52 * scale * math.cos(phi), (0.46 + 0.34 * math.sin(phi)) * scale))
    shapes.append(body)
    shapes.append([(-0.14 * scale, 0.0), (0.14 * scale, 0.0), (0.14 * scale, 0.34 * scale),
                   (-0.14 * scale, 0.34 * scale)])
    shapes.append([(0.0, 0.80 * scale), (0.06, 1.02 * scale), (0.0, 1.14 * scale),
                   (-0.06, 1.02 * scale)])
    return shapes


def reed_shapes():
    shapes = []
    x = -1.30
    index = 0
    while x < -0.70:
        height = 0.55 + 0.22 * ((index * 7) % 4) / 3.0
        shapes.append([(x - 0.022, 0.0), (x + 0.022, 0.0), (x + 0.012, height), (x - 0.012, height)])
        shapes.append([(x - 0.048, height - 0.12), (x + 0.048, height - 0.12),
                       (x + 0.030, height + 0.06), (x - 0.030, height + 0.06)])
        x = x + 0.14
        index = index + 1
    return shapes


def build_panel_figures(collections, side, label, span, x_center, panel_left, panel_right, figure_index):
    art = collections["ART"]
    y_face = side * (PYLON_Y0 + 0.01) - side * (0.022 + ONYX_THICKNESS)
    depth = -side * FIGURE_PROUD

    builder = MeshBuilder()
    wedge = [(panel_left + 0.10, PANEL_BOTTOM_Z + 0.02), (panel_right - 0.10, PANEL_BOTTOM_Z + 0.02),
             (panel_right - 0.55, 0.50), (panel_left + 1.05, 0.46)]
    y_a = y_face - side * 0.004
    y_b = y_face - side * 0.030
    builder.add_prism(wedge, "y", min(y_a, y_b), max(y_a, y_b), False, False)
    builder.build("panel_base_%s_%02d" % (label, span), art, MAT["earth"])

    if span == 3 and side > 0:
        shapes = panel_horse_shapes()
    elif span == 3 and side < 0:
        shapes = saiga_shapes()
    elif span == 10 and side > 0:
        shapes = bustard_shapes()
    else:
        shapes = roe_deer_shapes()

    min_x = 100.0
    max_x = -100.0
    min_z = 100.0
    max_z = -100.0
    for shape in shapes:
        for point in shape:
            min_x = min(min_x, point[0])
            max_x = max(max_x, point[0])
            min_z = min(min_z, point[1])
            max_z = max(max_z, point[1])
    span_x = max(max_x - min_x, 0.001)
    span_z = max(max_z - min_z, 0.001)
    scale = min((PANEL_WIDTH - 0.9) / span_x, 1.95 / span_z, 1.70)
    center_shift = -(min_x + max_x) / 2.0
    base_z = 0.63 - min_z * scale

    for index in range(len(shapes)):
        points = []
        for point in shapes[index]:
            points.append((x_center + (point[0] + center_shift) * scale, base_z + point[1] * scale))
        add_relief("panel_figure_%s_%02d_%02d" % (label, span, index + 1), points, "xz",
                   y_face, depth, MAT["brass"], art, bevel=0.006)


def panel_horse_shapes():
    shapes = []
    shapes.append([(-0.46, 0.66), (-0.40, 0.90), (-0.18, 1.00), (0.14, 0.99), (0.36, 0.92),
                   (0.46, 0.78), (0.42, 0.66), (0.20, 0.62), (-0.10, 0.62), (-0.34, 0.62)])
    shapes.append([(0.28, 0.88), (0.44, 1.08), (0.54, 1.18), (0.62, 1.15), (0.53, 0.98),
                   (0.46, 0.84)])
    shapes.append([(0.50, 1.12), (0.66, 1.22), (0.79, 1.16), (0.81, 1.07), (0.70, 1.04),
                   (0.58, 1.08)])
    shapes.append([(0.58, 1.17), (0.61, 1.30), (0.66, 1.18)])
    shapes.append(limb_points((0.30, 0.66), (0.32, 0.06), 0.080, 0.048))
    shapes.append(limb_points((0.18, 0.64), (0.17, 0.06), 0.076, 0.046))
    shapes.append(limb_points((-0.36, 0.64), (-0.38, 0.06), 0.082, 0.050))
    shapes.append(limb_points((-0.24, 0.64), (-0.23, 0.06), 0.078, 0.046))
    shapes.append([(-0.46, 0.88), (-0.57, 0.72), (-0.61, 0.50), (-0.54, 0.47), (-0.50, 0.68),
                   (-0.42, 0.80)])
    for shape in yurt_shapes(0.72):
        shifted = []
        for point in shape:
            shifted.append((point[0] + 1.42, point[1]))
        shapes.append(shifted)
    for shape in reed_shapes():
        shifted = []
        for point in shape:
            shifted.append((point[0] * 0.55 + 1.62, point[1] * 0.55))
        shapes.append(shifted)
    return shapes


# ---------------------------------------------------------------------------
# НАДПИСИ, ВЫВЕСКИ, МЕБЕЛЬ
# ---------------------------------------------------------------------------


def text_rotation_for_wall(side):
    if side > 0:
        return (math.pi / 2.0, 0.0, 0.0)
    return (math.pi / 2.0, 0.0, math.pi)


def rot_for_axis(axis_x, axis_y):
    if axis_x > 0.4:
        return (math.pi / 2.0, 0.0, math.pi / 2.0)
    if axis_x < -0.4:
        return (math.pi / 2.0, 0.0, -math.pi / 2.0)
    if axis_y > 0.4:
        return (math.pi / 2.0, 0.0, 0.0)
    return (math.pi / 2.0, 0.0, math.pi)


def add_text_mesh(name, body, size, location, rotation, mat, collection,
                  extrude=0.012, bevel=0.002, align_x="CENTER", align_y="CENTER"):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    if FONT is not None:
        curve.font = FONT
    curve.size = size
    curve.align_x = align_x
    curve.align_y = align_y
    curve.extrude = extrude
    curve.bevel_depth = bevel
    curve.bevel_resolution = 2
    curve.resolution_u = 4
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    obj.rotation_euler = rotation
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.location = location
    if mat is not None:
        obj.data.materials.append(mat)
    obj.data.name = name + "_mesh"
    return obj


def build_station_names(collections):
    sign = collections["SIGNAGE"]
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        rotation = text_rotation_for_wall(side)
        y = side * (SIDE_HALL_Y1 - 0.075)
        for index in range(len(NAME_X)):
            cx = NAME_X[index]
            obj = add_text_mesh("sign_name_%s_%02d" % (label, index + 1), STATION_NAME,
                                NAME_LETTER_H, (cx, y, NAME_CENTER_Z), rotation, MAT["gold"], sign,
                                extrude=0.016, bevel=0.004)
            obj.name = "sign_name_%s_%02d" % (label, index + 1)
            obj2 = add_text_mesh("sign_subtitle_%s_%02d" % (label, index + 1), STATION_SUBTITLE,
                                 SUBTITLE_LETTER_H, (cx, y, SUBTITLE_CENTER_Z), rotation,
                                 MAT["gold"], sign, extrude=0.012, bevel=0.003)
            obj2.name = "sign_subtitle_%s_%02d" % (label, index + 1)


def build_led_boards(collections):
    sign = collections["SIGNAGE"]
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        for index in range(len(LED_X)):
            cx = LED_X[index]
            cy = side * (SIDE_PLATFORM_Y1 - 0.75)
            z0 = LED_BOTTOM_Z
            z1 = LED_BOTTOM_Z + LED_SIZE[1]
            builder = MeshBuilder()
            builder.add_box(cx - 0.035, cx + 0.035, cy - LED_SIZE[0] / 2.0, cy + LED_SIZE[0] / 2.0, z0, z1)
            builder.build("sign_led_housing_%s_%02d" % (label, index + 1), sign, MAT["sign_black"])
            for rod_y in (-0.42, 0.42):
                builder = MeshBuilder()
                builder.add_cylinder("z", z1, 5.55, cx, cy + rod_y, 0.018, 8)
                obj = builder.build("sign_led_rod_%s_%02d_%s" % (label, index + 1, str(int(rod_y * 10))),
                                    sign, MAT["steel_dark"])
            for face in (1, -1):
                rotation = rot_for_axis(face, 0.0)
                fx = cx + face * 0.037
                time_text = "12:34"
                if index % 2 == 1:
                    time_text = "15:07"
                add_text_mesh("sign_led_time_%s_%02d_%s" % (label, index + 1, str(face)), time_text,
                              0.155, (fx, cy + 0.22, z0 + 0.33), rotation, MAT["sign_white"], sign,
                              extrude=0.001, bevel=0.0)
                add_text_mesh("sign_led_route_%s_%02d_%s" % (label, index + 1, str(face)), "САРЫАРҚА",
                              0.072, (fx, cy - 0.02, z0 + 0.34), rotation, MAT["sign_green"], sign,
                              extrude=0.001, bevel=0.0)
                add_text_mesh("sign_led_next_%s_%02d_%s" % (label, index + 1, str(face)), "3:00",
                              0.070, (fx, cy - 0.02, z0 + 0.17), rotation, MAT["sign_white"], sign,
                              extrude=0.001, bevel=0.0)


def build_hanging_signs(collections):
    sign = collections["SIGNAGE"]
    for index in range(len(HANGING_SIGN_X)):
        cx = HANGING_SIGN_X[index]
        builder = MeshBuilder()
        builder.add_box(cx - 0.03, cx + 0.03, -0.85, 0.85, 2.86, 3.24)
        builder.build("sign_hang_housing_%02d" % (index + 1), sign, MAT["sign_black"])
        for rod_y in (-0.6, 0.6):
            builder = MeshBuilder()
            builder.add_cylinder("z", 3.24, 3.72, cx, rod_y, 0.014, 8)
            builder.build("sign_hang_rod_%02d_%s" % (index + 1, str(int(rod_y * 10))), sign,
                          MAT["steel_dark"])
        builder = MeshBuilder()
        builder.add_box(cx - 0.008, cx + 0.008, -0.80, -0.62, 2.92, 3.18)
        builder.build("sign_hang_line_%02d" % (index + 1), sign, MAT["sign_red"])
        for face in (1, -1):
            rotation = rot_for_axis(face, 0.0)
            fx = cx + face * 0.032
            add_text_mesh("sign_hang_text_%02d_%s" % (index + 1, str(face)), "САРЫАРҚА", 0.115,
                          (fx, 0.10, 3.10), rotation, MAT["sign_white"], sign,
                          extrude=0.001, bevel=0.0)
            add_text_mesh("sign_hang_sub_%02d_%s" % (index + 1, str(face)), "БЕКЕТІ", 0.075,
                          (fx, 0.10, 2.96), rotation, MAT["sign_white"], sign,
                          extrude=0.001, bevel=0.0)
            add_text_mesh("sign_hang_arrow_%02d_%s" % (index + 1, str(face)), "→", 0.16,
                          (fx, 0.60, 3.06), rotation, MAT["sign_white"], sign,
                          extrude=0.001, bevel=0.0)


def build_cctv(collections):
    sign = collections["SIGNAGE"]
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        index = 0
        while index < PYLON_COUNT:
            cx = PYLON_X[index]
            y0 = pier_front_y(side, 3.04) + side * 0.02
            builder = MeshBuilder()
            builder.add_box(cx - 0.10, cx + 0.12, min(y0, y0 - side * 0.11), max(y0, y0 - side * 0.11),
                            2.98, 3.10)
            builder.build("cctv_bracket_%s_%02d" % (label, index + 1), sign, MAT["steel_dark"])
            builder = MeshBuilder()
            builder.add_box(cx - 0.075, cx + 0.075, min(y0 - side * 0.10, y0 - side * 0.28),
                            max(y0 - side * 0.10, y0 - side * 0.28), 2.92, 3.06)
            builder.build("cctv_body_%s_%02d" % (label, index + 1), sign, MAT["sign_black"])
            builder = MeshBuilder()
            builder.add_cylinder("y", min(y0 - side * 0.28, y0 - side * 0.34),
                                 max(y0 - side * 0.28, y0 - side * 0.34), cx, 2.99, 0.045, 12)
            builder.build("cctv_lens_%s_%02d" % (label, index + 1), sign, MAT["steel_dark"])
            index = index + 2


def build_benches(collections):
    """Графитовые блоки 1.6 x 0.5 x 0.45 м по оси зала, у арочных пролётов."""
    furniture = collections["FURNITURE"]
    width = BENCH_SIZE[0]
    depth = BENCH_SIZE[1]
    height = BENCH_SIZE[2]
    count = 0
    for index in range(SPAN_COUNT):
        span = index + 1
        if span % 2 != 0:
            continue
        cx = SPAN_CENTERS[index]
        for side in (1, -1):
            bx = cx + side * 1.90
            by = side * 1.45
            count = count + 1
            builder = MeshBuilder()
            builder.add_box(bx - width / 2.0, bx + width / 2.0, by - depth / 2.0,
                            by + depth / 2.0, 0.0, height)
            builder.build("bench_body_%02d" % count, furniture, MAT["bench_body"])

# ---------------------------------------------------------------------------
# ЭСКАЛАТОР
# ---------------------------------------------------------------------------


def build_escalator(collections):
    walls = collections["WALLS"]
    furniture = collections["FURNITURE"]
    lights = collections["LIGHTS"]
    x0 = STATION_END_X
    run = ESCALATOR_LENGTH
    rise = run * math.tan(math.radians(ESCALATOR_ANGLE))
    half_open = 2.80

    builder = MeshBuilder()
    builder.add_box(x0, x0 + HALL_END_THICKNESS, -HALL_HALF - 0.4, -half_open, -0.6, CENTRAL_CROWN_Z + 0.4)
    builder.add_box(x0, x0 + HALL_END_THICKNESS, half_open, HALL_HALF + 0.4, -0.6, CENTRAL_CROWN_Z + 0.4)
    builder.add_box(x0, x0 + HALL_END_THICKNESS, -half_open, half_open, 3.70, CENTRAL_CROWN_Z + 0.4)
    builder.build("wall_end_central_entry", walls, MAT["plaster"])

    builder = MeshBuilder()
    builder.add_box(x0, x0 + 0.02, -half_open, half_open, -0.6, 0.0)
    builder.build("escalator_threshold", walls, MAT["granite_brown"])

    step_run = 0.40
    steps = int(run / step_run) + 1
    builder = MeshBuilder()
    y_a = -ESCALATOR_LANES * ESCALATOR_LANE_W / 2.0
    y_b = ESCALATOR_LANES * ESCALATOR_LANE_W / 2.0
    for i in range(steps):
        x_start = x0 + i * step_run
        z_top = (i + 1) * step_run * math.tan(math.radians(ESCALATOR_ANGLE))
        builder.add_box(x_start, x_start + step_run, y_a, y_b, z_top - 0.45, z_top)
    builder.build("escalator_steps", furniture, MAT["steel_dark"])

    for lane in range(ESCALATOR_LANES + 1):
        y_center = y_a + lane * ESCALATOR_LANE_W
        profile = [
            (x0, -0.10), (x0 + run, -0.10 + rise), (x0 + run, -0.10 + rise + 1.05),
            (x0, 0.95),
        ]
        builder = MeshBuilder()
        builder.add_prism(profile, "y", min(y_center - 0.16, y_center + 0.16),
                          max(y_center - 0.16, y_center + 0.16), False, False)
        builder.build("escalator_balustrade_%02d" % (lane + 1), furniture, MAT["stone_white"])

        rail = [
            (x0, 0.95), (x0 + run, -0.10 + rise + 1.05),
            (x0 + run, -0.10 + rise + 1.14), (x0, 1.04),
        ]
        builder = MeshBuilder()
        builder.add_prism(rail, "y", min(y_center - 0.11, y_center + 0.11),
                          max(y_center - 0.11, y_center + 0.11), False, False)
        builder.build("escalator_handrail_%02d" % (lane + 1), furniture, MAT["steel"])

    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        y_wall = side * 2.95
        profile = [
            (x0, -0.55), (x0 + run, -0.55 + rise), (x0 + run, -0.55 + rise + 4.00),
            (x0, 3.45),
        ]
        builder = MeshBuilder()
        builder.add_prism(profile, "y", min(y_wall - 0.15, y_wall + 0.15),
                          max(y_wall - 0.15, y_wall + 0.15), False, False)
        builder.build("escalator_wall_" + label, walls, MAT["plaster"])

    ceiling = [
        (x0, 3.35), (x0 + run, 3.35 + rise), (x0 + run, 3.35 + rise + 0.37), (x0, 3.72),
    ]
    builder = MeshBuilder()
    builder.add_prism(ceiling, "y", -3.10, 3.10, False, False)
    builder.build("escalator_ceiling", walls, MAT["plaster"])

    floor_slab = [
        (x0, -0.95), (x0 + run, -0.95 + rise), (x0 + run, -0.35 + rise), (x0, -0.35),
    ]
    builder = MeshBuilder()
    builder.add_prism(floor_slab, "y", -3.10, 3.10, False, False)
    builder.build("escalator_floor", walls, MAT["concrete_dark"])

    builder = MeshBuilder()
    builder.add_box(x0 + run, x0 + run + 0.5, -3.20, 3.20, -0.6, rise + 6.0)
    builder.build("escalator_cap", walls, MAT["black_hole"])

    builder = MeshBuilder()
    for i in range(7):
        x = x0 + 2.0 + i * 3.3
        z = 3.30 + (x - x0) * math.tan(math.radians(ESCALATOR_ANGLE))
        builder.add_box(x - 0.5, x + 0.5, -0.55, 0.55, z - 0.06, z - 0.02)
    builder.build("escalator_light_strips", lights, MAT["led_warm"])


# ---------------------------------------------------------------------------
# СВЕТ
# ---------------------------------------------------------------------------


def add_area_light(name, location, target, size_x, size_y, energy, color, collection):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = size_x
    data.size_y = size_y
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return obj


def add_point_light(name, location, energy, color, radius, collection):
    data = bpy.data.lights.new(name, "POINT")
    data.energy = energy
    data.color = color
    data.shadow_soft_size = radius
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    collection.objects.link(obj)
    return obj


def add_spot_light(name, location, target, energy, color, angle, collection):
    data = bpy.data.lights.new(name, "SPOT")
    data.energy = energy
    data.color = color
    data.spot_size = math.radians(angle)
    data.spot_blend = 0.5
    data.shadow_soft_size = 0.4
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return obj


def build_lights(collections):
    coll = collections["LIGHTS"]

    for index in range(len(CHANDELIER_X)):
        cx = CHANDELIER_X[index]
        add_point_light("light_chandelier_%02d" % (index + 1), (cx, 0.0, 4.85), 190.0,
                        (1.0, 0.840, 0.680), 0.55, coll)

    segments = 4
    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        for i in range(segments):
            x = -STATION_END_X + (i + 0.5) * (2.0 * STATION_END_X / segments)
            add_area_light("light_cornice_wash_%s_%02d" % (label, i + 1),
                           (x, side * (HALL_HALF - 0.30), CORNICE_TOP_Z + 0.22),
                           (x, side * 1.4, CENTRAL_CROWN_Z), 26.0, 0.30, 440.0,
                           (1.0, 0.870, 0.715), coll)

    for side in (1, -1):
        if side > 0:
            label = "right"
        else:
            label = "left"
        for i in range(segments):
            x = -SIDE_END_X + (i + 0.5) * (2.0 * SIDE_END_X / segments)
            add_area_light("light_side_hall_%s_%02d" % (label, i + 1),
                           (x, side * SIDE_HALL_MID, SIDE_CROWN_Z - 0.35),
                           (x, side * SIDE_HALL_MID, 0.0), 27.0, 0.55, 1150.0,
                           (0.870, 0.930, 1.0), coll)
            add_area_light("light_track_wall_%s_%02d" % (label, i + 1),
                           (x, side * (SIDE_HALL_Y1 - 1.0), 5.05),
                           (x, side * SIDE_HALL_Y1, 2.2), 27.0, 0.30, 700.0,
                           (0.880, 0.940, 1.0), coll)

    for index in range(SPAN_COUNT):
        span = index + 1
        cx = SPAN_CENTERS[index]
        for side in (1, -1):
            bay_light = add_area_light("light_bay_%02d_%s" % (span, str(int(side))),
                                       (cx, side * (BAY_FACE_Y - 0.20), 1.90),
                                       (cx, 0.0, 1.90), 4.8, 2.9, 30.0,
                                       (1.0, 0.835, 0.655), coll)
            bay_light.visible_camera = False
            bay_light.visible_glossy = False

    for index in range(len(NAME_X)):
        cx = NAME_X[index]
        for side in (1, -1):
            add_area_light("light_name_%02d_%s" % (index + 1, str(int(side))),
                           (cx, side * (SIDE_HALL_Y1 - 1.9), 4.30),
                           (cx, side * SIDE_HALL_Y1, 2.10), 2.0, 0.20, 260.0,
                           (1.0, 0.930, 0.820), coll)
    for index in range(PYLON_COUNT):
        cx = PYLON_X[index]
        for side in (1, -1):
            add_point_light("light_pylon_%02d_%s" % (index + 1, str(int(side))),
                            (cx, side * (PYLON_Y0 - 0.55), 3.10), 22.0, (1.0, 0.860, 0.700),
                            0.35, coll)
    add_spot_light("light_mural_01", (-48.5, -2.2, 6.0), (MURAL_X, -1.0, 2.4), 700.0,
                   (1.0, 0.900, 0.780), 60.0, coll)
    add_spot_light("light_mural_02", (-48.5, 2.2, 6.0), (MURAL_X, 1.0, 2.4), 700.0,
                   (1.0, 0.900, 0.780), 60.0, coll)

    for end in (1, -1):
        if end > 0:
            label = "pos"
        else:
            label = "neg"
        for k in range(3):
            x = end * (SIDE_END_X + 2.5 + k * 3.6)
            add_point_light("light_tunnel_%s_%02d" % (label, k + 1),
                            (x, TRACK_AXIS_Y, 2.6), 70.0, (0.60, 0.74, 1.0), 0.5, coll)
            add_point_light("light_tunnel_%s_left_%02d" % (label, k + 1),
                            (x, -TRACK_AXIS_Y, 2.6), 70.0, (0.60, 0.74, 1.0), 0.5, coll)

    for k in range(5):
        x = STATION_END_X + 2.5 + k * 4.6
        z = 2.6 + (x - STATION_END_X) * math.tan(math.radians(ESCALATOR_ANGLE))
        add_point_light("light_escalator_%02d" % (k + 1), (x, 0.0, z), 330.0,
                        (1.0, 0.910, 0.800), 0.6, coll)

    plan = add_area_light("light_plan_fill", (0.0, 0.0, 12.0), (0.0, 0.0, 0.0),
                          PLATFORM_LENGTH + 20.0, 44.0, 26000.0, (1.0, 0.965, 0.930), coll)
    plan.data.cycles.is_caustics_light = False
    plan.visible_camera = False
    plan.visible_glossy = False

    section = add_area_light("light_section_fill", (-6.5, 0.0, 4.80), (0.0, 0.0, 2.60),
                             34.0, 16.0, 4200.0, (1.0, 0.955, 0.915), coll)
    section.visible_camera = False
    section.visible_glossy = False


def build_chandeliers(collections):
    coll = collections["LIGHTS"]
    meshes = []
    for index in range(len(CHANDELIER_RINGS)):
        radius = CHANDELIER_RINGS[index][0]
        z = CHANDELIER_RINGS[index][1]
        builder = MeshBuilder()
        builder.add_torus((0.0, 0.0, z), radius, 0.045, 48, 8)
        meshes.append(builder.build("chandelier_ring_mesh_%02d" % (index + 1), coll, MAT["chandelier"]))
    builder = MeshBuilder()
    builder.add_cylinder("z", 5.45, CHANDELIER_RINGS[0][1] + 0.05, 0.0, 0.0, 0.025, 10)
    for index in range(len(CHANDELIER_RINGS)):
        radius = CHANDELIER_RINGS[index][0]
        z = CHANDELIER_RINGS[index][1]
        for k in range(3):
            angle = 2.0 * math.pi * k / 3.0 + index * 0.4
            builder.add_cylinder_line((0.0, 0.0, z + 0.10),
                                      (radius * math.cos(angle), radius * math.sin(angle), z),
                                      0.006, 6)
    hub = builder.build("chandelier_hub_mesh", coll, MAT["steel"])
    meshes.append(hub)

    hub_index = len(meshes) - 1
    for index in range(len(CHANDELIER_X)):
        cx = CHANDELIER_X[index]
        for mesh_index in range(len(meshes)):
            source = meshes[mesh_index]
            if mesh_index == hub_index:
                base_name = "chandelier_hub"
            else:
                base_name = "chandelier_ring_%02d" % (mesh_index + 1)
            if index == 0:
                source.location = (cx, 0.0, 0.0)
                source.name = "%s_%02d" % (base_name, index + 1)
            else:
                obj = bpy.data.objects.new("%s_%02d" % (base_name, index + 1), source.data)
                coll.objects.link(obj)
                obj.location = (cx, 0.0, 0.0)


# ---------------------------------------------------------------------------
# КАМЕРЫ И СЕТКА
# ---------------------------------------------------------------------------


def add_camera(name, location, target, lens, collection):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 0.05
    data.clip_end = 400.0
    obj = bpy.data.objects.new(name, data)
    obj.location = location
    direction = Vector(target) - Vector(location)
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(obj)
    return obj


def build_grid_lines(name, collection, plane, start, end, fixed, step, thick, z_or_x):
    builder = MeshBuilder()
    x = start
    while x <= end + 0.01:
        if plane == "plan":
            builder.add_box(x - 0.012, x + 0.012, fixed[0], fixed[1], z_or_x, z_or_x + thick)
        x = x + step
    y = fixed[0]
    while y <= fixed[1] + 0.01:
        if plane == "plan":
            builder.add_box(start, end, y - 0.012, y + 0.012, z_or_x, z_or_x + thick)
        y = y + step
    return builder


def build_cameras(collections):
    coll = collections["CAMERAS"]

    add_camera("cam_01", (29.0, 0.0, 1.68), (-STATION_END_X, 0.0, 3.05), 28.0, coll)
    add_camera("cam_02", (24.0, 2.20, 1.40), (-14.0, -1.20, 4.20), 20.0, coll)
    add_camera("cam_03", (24.0, 15.60, 1.60), (-12.0, 5.30, 2.50), 22.0, coll)
    add_camera("cam_04", (-24.0, 0.55, 2.60), (MURAL_X, 0.0, 2.60), 40.0, coll)
    add_camera("cam_05", (-30.0, 1.10, 1.55), (-30.0, 5.00, 1.75), 28.0, coll)
    add_camera("cam_08", (-31.0, 0.0, 1.70), (STATION_END_X, 0.0, 2.60), 24.0, coll)
    add_camera("cam_09", (SIDE_END_X + 22.0, TRACK_AXIS_Y, 1.10), (-20.0, TRACK_AXIS_Y, 1.10), 28.0, coll)
    add_camera("cam_10", (0.0, 6.70, 1.60), (0.0, -7.00, 2.30), 15.0, coll)

    plan = add_camera("cam_06_plan", (0.0, 0.0, 48.0), (0.0, 0.0, 0.0), 50.0, coll)
    plan.data.type = "ORTHO"
    plan.data.ortho_scale = 100.0

    section = add_camera("cam_07_section", (-9.0, 0.0, 3.40), (40.0, 0.0, 3.40), 50.0, coll)
    section.data.type = "ORTHO"
    section.data.ortho_scale = 34.0

    builder = MeshBuilder()
    y = -22.0
    while y <= 22.01:
        builder.add_box(-64.0, 64.0, y - 0.018, y + 0.018, 0.045, 0.049)
        y = y + 5.0
    x = -60.0
    while x <= 60.01:
        builder.add_box(x - 0.018, x + 0.018, -22.0, 22.0, 0.045, 0.049)
        x = x + 5.0
    grid = builder.build("grid_plan_5m", coll, MAT["grid"])
    grid.hide_render = True

    builder = MeshBuilder()
    y = -22.0
    while y <= 22.01:
        builder.add_box(-64.0, 64.0, y - 0.006, y + 0.006, 0.055, 0.056)
        y = y + 1.0
    x = -60.0
    while x <= 60.01:
        builder.add_box(x - 0.006, x + 0.006, -22.0, 22.0, 0.055, 0.056)
        x = x + 1.0
    builder.vertices = []
    builder.faces = []
    builder.smooth = []
    grid2 = builder.build("grid_plan_1m", coll, MAT["grid"])
    grid2.hide_render = True

    builder = MeshBuilder()
    x0 = -4.020
    x1 = -4.006
    x2 = -3.999
    z = -4.0
    while z <= 10.01:
        builder.add_box(x0, x1, -20.0, 20.0, z - 0.03, z + 0.03)
        z = z + 5.0
    y = -20.0
    while y <= 20.01:
        builder.add_box(x0, x1, y - 0.03, y + 0.03, -4.0, 10.0)
        y = y + 5.0
    z = -4.0
    while z <= 10.01:
        builder.add_box(x1, x2, -20.0, 20.0, z - 0.010, z + 0.010)
        z = z + 1.0
    y = -20.0
    while y <= 20.01:
        builder.add_box(x1, x2, y - 0.010, y + 0.010, -4.0, 10.0)
        y = y + 1.0
    grid3 = builder.build("grid_section", coll, MAT["grid"])
    grid3.hide_render = True
# ---------------------------------------------------------------------------
# СЦЕНА, РЕНДЕР
# ---------------------------------------------------------------------------


def setup_render(scene):
    scene.render.engine = "CYCLES"
    scene.cycles.samples = SAMPLES
    if CMD_QUICK:
        scene.cycles.samples = QUICK_SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 10
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.sample_clamp_indirect = 6.0
    scene.cycles.blur_glossy = 0.6
    if CMD_QUICK:
        scene.render.resolution_x = 960
        scene.render.resolution_y = 540
    else:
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
        print("look AgX Medium High Contrast недоступен")
    scene.view_settings.exposure = 0.02

    world = bpy.data.worlds.new("saryarqa_world")
    scene.world = world
    world.use_nodes = True
    background = world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.45, 0.45, 0.48, 1.0)
    background.inputs["Strength"].default_value = 0.16

    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        found = False
        for device in prefs.devices:
            if device.type == "OPTIX":
                device.use = True
                found = True
            else:
                device.use = False
        if found:
            scene.cycles.device = "GPU"
            scene.cycles.denoiser = "OPTIX"
            print("Устройство рендера: OPTIX GPU")
        else:
            scene.cycles.device = "CPU"
            print("OPTIX недоступен, рендер на CPU")
    except Exception as error:
        scene.cycles.device = "CPU"
        print("GPU недоступен: " + str(error))


# ---------------------------------------------------------------------------
# ПРОВЕРКИ
# ---------------------------------------------------------------------------


def mesh_bounds(obj):
    if obj is None:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    xs = []
    ys = []
    zs = []
    for vertex in obj.data.vertices:
        point = obj.matrix_world @ vertex.co
        xs.append(point.x)
        ys.append(point.y)
        zs.append(point.z)
    if len(xs) == 0:
        return (0.0, 0.0, 0.0, 0.0, 0.0, 0.0)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def collect_named(prefix):
    found = []
    for obj in bpy.data.objects:
        if obj.name.startswith(prefix):
            found.append(obj)
    return found


def measure_glyph(char, collection):
    name = "glyph_probe_tmp"
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = char
    if FONT is not None:
        curve.font = FONT
    curve.size = 1.0
    curve.extrude = 0.0
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    width = 0.0
    height = 0.0
    polygons = len(obj.data.polygons)
    if polygons > 0:
        xs = []
        zs = []
        for vertex in obj.data.vertices:
            xs.append(vertex.co.x)
            zs.append(vertex.co.y)
        width = max(xs) - min(xs)
        height = max(zs) - min(zs)
    bpy.data.objects.remove(obj, do_unlink=True)
    return (width, height, polygons)


def glyph_report():
    glyphs = "ҚӘӨҮҰҒҢҺІ"
    collection = COL["SIGNAGE"]
    absent = measure_glyph("\ue000", collection)
    lines = []
    ok = True
    for index in range(len(glyphs)):
        char = glyphs[index]
        width, height, polygons = measure_glyph(char, collection)
        status = "OK"
        same = abs(width - absent[0]) < 1e-4
        if same:
            status = "НЕТ ГЛИФА"
            ok = False
        lines.append("  %s: ширина %.3f, высота %.3f, полигонов %d, %s" %
                     (char, width, height, polygons, status))
    return lines, ok


def ray_distance(origin, direction, limit=400.0):
    """Первый луч из точки: возвращает объект и расстояние до него."""
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hit, location, normal, index, obj, matrix = bpy.context.scene.ray_cast(
        depsgraph, Vector(origin), Vector(direction).normalized(), distance=limit)
    if not hit:
        return None, limit
    return obj, (Vector(location) - Vector(origin)).length


def run_checks(report):
    floor = bpy.data.objects.get("floor_central_slab")
    bounds = mesh_bounds(floor)
    length = bounds[1] - bounds[0]

    width = 0.0
    for obj in bpy.data.objects:
        if obj.name.startswith("floor_side_strip_"):
            b = mesh_bounds(obj)
            width = max(width, abs(b[2]), abs(b[3]))
    width = 2.0 * width

    rails_right = []
    rails_left = []
    for obj in bpy.data.objects:
        if obj.name.startswith("track_rail_right_"):
            b = mesh_bounds(obj)
            rails_right.append((b[2] + b[3]) / 2.0)
        if obj.name.startswith("track_rail_left_"):
            b = mesh_bounds(obj)
            rails_left.append((b[2] + b[3]) / 2.0)
    spacing = 0.0
    gauge = 0.0
    if len(rails_right) == 2:
        spacing = abs((rails_right[0] + rails_right[1]) / 2.0 - (rails_left[0] + rails_left[1]) / 2.0)
        gauge = abs(rails_right[0] - rails_right[1])

    pylons = []
    for obj in bpy.data.objects:
        if obj.name.startswith("pylon_right_"):
            pylons.append(obj)
    pylon_pitch = 0.0
    if len(pylons) > 1:
        xs = []
        for obj in pylons:
            xs.append(obj.location.x)
        xs.sort()
        pylon_pitch = xs[1] - xs[0]

    panels = collect_named("niche_panel_")
    name_sets = collect_named("sign_name_")
    subtitle_sets = collect_named("sign_subtitle_")
    benches = collect_named("bench_body_")
    cctv = collect_named("cctv_body_")
    chandeliers = collect_named("chandelier_hub")
    led_boards = collect_named("sign_led_housing_")
    ribs = collect_named("vault_rib_")

    wall_bays = []
    wall_cores = []
    arch_bays = []
    for obj in bpy.data.objects:
        if obj.name.startswith("bay_wall_right_") or obj.name.startswith("bay_wall_left_"):
            wall_bays.append(obj)
        elif obj.name.startswith("arch_right_") or obj.name.startswith("arch_left_"):
            arch_bays.append(obj)

    arch_open = 0
    wall_two_sides = 0
    for index in range(SPAN_COUNT):
        span = index + 1
        x = SPAN_CENTERS[index]
        for side in (1, -1):
            if span % 2 == 0:
                obj_a, dist_a = ray_distance((x, side * 3.0, 1.50), (0.0, side * 1.0, 0.0))
                if dist_a > 9.0:
                    arch_open = arch_open + 1
            else:
                obj_a, dist_a = ray_distance((x, side * 3.0, 1.50), (0.0, side * 1.0, 0.0))
                obj_b, dist_b = ray_distance((x, side * 15.5, 1.50), (0.0, -side * 1.0, 0.0))
                if 0.8 < dist_a < 3.0 and 6.0 < dist_b < 11.5:
                    wall_two_sides = wall_two_sides + 1
    tunnel_obj, tunnel_clear = ray_distance((SIDE_END_X + 18.0, TRACK_AXIS_Y, 0.30),
                                            (-1.0, 0.0, 0.0))

    rail_top = -9.0
    for obj in bpy.data.objects:
        if obj.name.startswith("track_rail_"):
            b = mesh_bounds(obj)
            rail_top = max(rail_top, b[5])
    floor_top = bounds[5]
    above_rail = floor_top - rail_top

    vault_top = 0.0
    vault = bpy.data.objects.get("vault_central_hall")
    if vault is not None:
        vault_top = mesh_bounds(vault)[5]

    side_vault = bpy.data.objects.get("vault_side_hall_right")
    side_top = 0.0
    side_span = 0.0
    if side_vault is not None:
        b = mesh_bounds(side_vault)
        side_top = b[5]
        side_span = b[3] - b[2]

    hotel = 0.0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if not obj.name.startswith("floor_"):
            continue
        b = mesh_bounds(obj)
        hotel = max(hotel, abs(b[0]), abs(b[1]), abs(b[2]), abs(b[3]))

    bad_scale = 0
    bad_rotation = 0
    degenerate = 0
    for obj in bpy.data.objects:
        if obj.type != "MESH":
            continue
        if abs(obj.scale[0] - 1.0) > 1e-4 or abs(obj.scale[1] - 1.0) > 1e-4 or abs(obj.scale[2] - 1.0) > 1e-4:
            bad_scale = bad_scale + 1
        if abs(obj.rotation_euler[0]) > 1e-4 or abs(obj.rotation_euler[1]) > 1e-4 or abs(obj.rotation_euler[2]) > 1e-4:
            bad_rotation = bad_rotation + 1
        for polygon in obj.data.polygons:
            if polygon.area < 1e-9:
                degenerate = degenerate + 1

    polygons = 0
    vertices = 0
    for obj in bpy.data.objects:
        if obj.type == "MESH":
            polygons = polygons + len(obj.data.polygons)
            vertices = vertices + len(obj.data.vertices)

    glyph_lines, glyph_ok = glyph_report()

    rows = []
    rows.append(("Длина платформы, м", "%.2f" % PLATFORM_LENGTH, "%.2f" % length))
    rows.append(("Ширина платформы, м", "%.2f" % PLATFORM_WIDTH, "%.2f" % width))
    rows.append(("Расстояние между осями путей, м", "%.2f" % TRACK_SPACING, "%.2f" % spacing))
    rows.append(("Ширина колеи, м", "%.2f" % TRACK_GAUGE, "%.2f" % gauge))
    rows.append(("Пилоны в сцене, шт", "%d" % (2 * PYLON_COUNT), "%d" % (2 * len(pylons))))
    rows.append(("Шаг пилонов (ось-ось), м", "%.2f" % PYLON_PITCH, "%.2f" % pylon_pitch))
    rows.append(("Пролётов на сторону, шт", "%d" % SPAN_COUNT,
                 "%d" % ((len(wall_bays) + len(arch_bays)) // 2)))
    rows.append(("Стен с нишами на сторону, шт", "%d" % (BAY_COUNT // 2 + 1),
                 "%d" % (len(wall_bays) // 2)))
    rows.append(("Сквозных арок на сторону, шт", "%d" % (BAY_COUNT // 2),
                 "%d" % (len(arch_bays) // 2)))
    rows.append(("Панелей в нишах, шт", "%d" % (2 * (BAY_COUNT // 2 + 1)), "%d" % len(panels)))
    rows.append(("Арок со свободным проходом, шт", "%d" % (2 * (BAY_COUNT // 2)),
                 "%d" % arch_open))
    rows.append(("Стен, видимых с двух сторон, шт", "%d" % (2 * (BAY_COUNT // 2 + 1)),
                 "%d" % wall_two_sides))
    rows.append(("Свободный ход по тоннелю, м", ">= %.1f" % TUNNEL_LENGTH, "%.1f" % tunnel_clear))
    rows.append(("Комплекты названия, шт", "8", "%d" % len(name_sets)))
    rows.append(("Подписи БЕКЕТІ, шт", "8", "%d" % len(subtitle_sets)))
    rows.append(("Пол над головкой рельса, м", "1.10", "%.2f" % above_rail))
    rows.append(("Головка рельса, Z", "-1.10", "%.2f" % rail_top))
    rows.append(("Верх пола, Z", "0.00", "%.2f" % floor_top))
    rows.append(("Вершина центрального свода, Z", "%.2f" % CENTRAL_CROWN_Z, "%.2f" % (vault_top - VAULT_THICKNESS)))
    rows.append(("Вершина бокового свода, Z", "%.2f" % SIDE_CROWN_Z, "%.2f" % (side_top - VAULT_THICKNESS)))
    rows.append(("Ширина бокового свода, м", "%.2f" % (2.0 * (SIDE_HALL_HALF + VAULT_THICKNESS)), "%.2f" % side_span))
    rows.append(("Скамьи, шт", "%d" % (2 * (BAY_COUNT // 2)), "%d" % len(benches)))
    rows.append(("Камеры CCTV, шт", "%d" % (2 * (PYLON_COUNT // 2)), "%d" % len(cctv)))
    rows.append(("Люстры, шт", "%d" % len(CHANDELIER_X), "%d" % len(chandeliers)))
    rows.append(("Табло времени, шт", "8", "%d" % len(led_boards)))
    rows.append(("Рёбра сводов, шт", "%d" % (2 * 25 + PYLON_COUNT), "%d" % len(ribs)))
    rows.append(("Объекты с неприменённым масштабом, шт", "0", "%d" % bad_scale))
    rows.append(("Объекты с неприменённым поворотом, шт", "0", "%d" % bad_rotation))
    rows.append(("Вырожденные полигоны, шт", "0", "%d" % degenerate))
    rows.append(("Габарит пола станции по X, м", "%.1f" % (2.0 * SIDE_END_X), "%.1f" % (2.0 * hotel)))
    rows.append(("Объекты в сцене, шт", "-", "%d" % len(bpy.data.objects)))
    rows.append(("Полигоны, шт", "-", "%d" % polygons))
    rows.append(("Вершины, шт", "-", "%d" % vertices))

    report.append("ПРОВЕРКА ГАБАРИТОВ СТАНЦИИ САРЫАРҚА")
    report.append("Дата проверки: скрипт build_saryarqa_station.py")
    report.append("")
    header = "%-42s %-16s %-16s %s" % ("Параметр", "Норматив", "Факт", "Статус")
    report.append(header)
    report.append("-" * 94)
    ok = True
    for row in rows:
        status = "OK"
        if row[1] != "-" and row[2] != "-":
            try:
                target = float(row[1])
                actual = float(row[2])
                if abs(target - actual) > 0.02:
                    status = "РАСХОЖДЕНИЕ"
                    ok = False
            except ValueError:
                pass
        if row[0].startswith("Объекты с неприменённым") or row[0].startswith("Вырожденные"):
            if row[2] != "0":
                status = "РАСХОЖДЕНИЕ"
                ok = False
        report.append("%-42s %-16s %-16s %s" % (row[0], row[1], row[2], status))
    report.append("")
    report.append("ПРОВЕРКА ГЛИФОВ ШРИФТА")
    report.append("Шрифт: " + str(FONT_PATH))
    for line in glyph_lines:
        report.append(line)
    if not glyph_ok:
        ok = False
        report.append("  ВНИМАНИЕ: часть глифов не отрисована")
    report.append("")
    report.append("СПИСОК КОЛЛЕКЦИЙ")
    for collection in bpy.data.collections:
        report.append("  %s: %d объектов" % (collection.name, len(collection.objects)))
    report.append("")
    if ok:
        report.append("ИТОГ: ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    else:
        report.append("ИТОГ: ЕСТЬ РАСХОЖДЕНИЯ")
    return ok


# ---------------------------------------------------------------------------
# РЕНДЕР
# ---------------------------------------------------------------------------

CAMERA_JOBS = [
    ("cam_01", "view_01_cam01_hall_to_mural.png", "hall"),
    ("cam_02", "view_02_cam02_hall_wide.png", "hall"),
    ("cam_03", "view_03_cam03_track_wall.png", "hall"),
    ("cam_04", "view_04_cam04_mural_close.png", "hall"),
    ("cam_05", "view_05_cam05_panel_close.png", "hall"),
    ("cam_06_plan", "view_06_plan.png", "plan"),
    ("cam_07_section", "view_07_section.png", "section"),
    ("cam_08", "view_08_cam08_hall_axis.png", "hall"),
    ("cam_09", "view_09_cam09_track_tunnel.png", "hall"),
    ("cam_10", "view_10_cam10_arch_through.png", "hall"),
]


def build_section_cut():
    """Копии мешей, обрезанные плоскостью X = 0, для честного разреза."""
    cut = bpy.data.collections.new("SECTION_CUT")
    bpy.context.scene.collection.children.link(cut)
    originals = []
    for obj in list(bpy.data.objects):
        if obj.type != "MESH":
            continue
        xs = []
        for vertex in obj.data.vertices:
            xs.append((obj.matrix_world @ vertex.co).x)
        if len(xs) == 0:
            continue
        if max(xs) <= 0.001:
            continue
        new_obj = obj.copy()
        new_obj.data = obj.data.copy()
        cut.objects.link(new_obj)
        bm = bmesh.new()
        bm.from_mesh(new_obj.data)
        geom = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(bm, geom=geom, dist=1e-5,
                               plane_co=(-obj.location.x, 0.0, 0.0),
                               plane_no=(1.0, 0.0, 0.0),
                               clear_inner=True, clear_outer=False)
        boundary = []
        for edge in bm.edges:
            if len(edge.link_faces) == 1:
                boundary.append(edge)
        if len(boundary) > 0:
            bmesh.ops.holes_fill(bm, edges=boundary, sides=0)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.to_mesh(new_obj.data)
        bm.free()
        originals.append(obj)
    for obj in originals:
        obj.hide_render = True
    return cut, originals


def clear_section_cut(cut, originals):
    for obj in originals:
        obj.hide_render = False
    meshes = []
    for obj in list(cut.objects):
        meshes.append(obj.data)
    for obj in list(cut.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    for mesh in meshes:
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    bpy.data.collections.remove(cut)


def hide_for_plan():
    hidden = []
    for obj in bpy.data.objects:
        if obj.name.startswith("vault_") or obj.name.startswith("chandelier_"):
            hidden.append(obj)
            obj.hide_render = True
        if obj.name.startswith("structure_pylon_strip"):
            hidden.append(obj)
            obj.hide_render = True
    return hidden


def show_grids(mode):
    for obj in bpy.data.objects:
        if obj.name.startswith("grid_"):
            obj.hide_render = True
    if mode == "plan":
        for obj in bpy.data.objects:
            if obj.name.startswith("grid_plan"):
                obj.hide_render = False
    if mode == "section":
        obj = bpy.data.objects.get("grid_section")
        if obj is not None:
            obj.hide_render = False


def render_views():
    scene = bpy.context.scene
    if not os.path.isdir(RENDER_DIR):
        os.makedirs(RENDER_DIR)
    plan_light = bpy.data.objects.get("light_plan_fill")
    section_light = bpy.data.objects.get("light_section_fill")
    lines = []
    lines.append("Станция САРЫАРҚА, рендеры.")
    lines.append("Сэмплов: %d, разрешение %d x %d" % (scene.cycles.samples,
                                                       scene.render.resolution_x,
                                                       scene.render.resolution_y))
    lines.append("")
    total = 0.0
    for job in CAMERA_JOBS:
        camera = bpy.data.objects.get(job[0])
        if camera is None:
            lines.append("камера не найдена: " + job[0])
            continue
        scene.camera = camera
        show_grids(job[2])
        if plan_light is not None:
            plan_light.hide_render = True
            if job[2] == "plan":
                plan_light.hide_render = False
        if section_light is not None:
            section_light.hide_render = True
            if job[2] == "section":
                section_light.hide_render = False
        hidden = []
        cut = None
        originals = []
        if job[2] == "plan":
            hidden = hide_for_plan()
        if job[2] == "section":
            cut, originals = build_section_cut()
        path = os.path.join(RENDER_DIR, job[1])
        scene.render.filepath = path
        start = time.time()
        print("Рендер: " + job[1])
        bpy.ops.render.render(write_still=True)
        seconds = time.time() - start
        total = total + seconds
        print("  готово за %.1f с" % seconds)
        lines.append("%s: %.1f с" % (job[1], seconds))
        for obj in hidden:
            obj.hide_render = False
        if cut is not None:
            clear_section_cut(cut, originals)
    lines.append("")
    lines.append("Всего: %.1f с" % total)
    with open(os.path.join(RENDER_DIR, "render_log.txt"), "w", encoding="utf-8") as handle:
        for line in lines:
            handle.write(line + "\n")
    print("\n".join(lines))


# ---------------------------------------------------------------------------
# СБОРКА
# ---------------------------------------------------------------------------


def load_font():
    global FONT
    path = FONT_PATH
    if not os.path.exists(path):
        path = FONT_FALLBACK
    if not os.path.exists(path):
        print("Шрифт не найден, используется встроенный")
        return
    FONT = bpy.data.fonts.load(path, check_existing=True)
    print("Шрифт загружен: " + path)


def build_collections():
    for name in ("STRUCTURE", "VAULTS", "PYLONS", "FLOOR", "WALLS", "LIGHTS", "SIGNAGE",
                 "TRACKS", "ART", "FURNITURE", "CAMERAS"):
        COL[name] = make_collection(name)


def main():
    start = time.time()
    scene = reset_scene()
    if not os.path.isdir(HERE):
        os.makedirs(HERE)
    if not os.path.isdir(RENDER_DIR):
        os.makedirs(RENDER_DIR)

    generate_textures()
    build_materials()
    build_collections()
    load_font()

    print("Сборка пола")
    build_floor(COL)
    print("Сборка сводов")
    build_vaults(COL)
    print("Сборка пилонов-клиньев и нишей")
    build_piers(COL)
    print("Сборка торцевой стены и панно")
    build_mural(COL)
    print("Сборка боковых залов и путей")
    build_side_halls(COL)
    print("Сборка порталов тоннелей")
    build_tunnel_mouths(COL)
    print("Сборка эскалатора")
    build_escalator(COL)
    print("Сборка надписей и вывесок")
    build_station_names(COL)
    build_led_boards(COL)
    build_hanging_signs(COL)
    build_cctv(COL)
    print("Сборка мебели")
    build_benches(COL)
    print("Сборка света")
    build_chandeliers(COL)
    build_lights(COL)
    print("Сборка камер")
    build_cameras(COL)
    setup_render(scene)

    scene.camera = bpy.data.objects["cam_01"]

    report = []
    ok = run_checks(report)
    report.append("")
    report.append("Время сборки: %.1f с" % (time.time() - start))
    text = "\n".join(report)
    print("")
    print(text)
    with open(CHECK_PATH, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Сцена сохранена: " + BLEND_PATH)

    if CMD_RENDER:
        render_views()

    if not ok:
        print("ВНИМАНИЕ: проверки не пройдены")


if __name__ == "__main__":
    main()
