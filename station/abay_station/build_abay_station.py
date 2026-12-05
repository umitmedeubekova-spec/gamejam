# -*- coding: utf-8 -*-
"""
Станция "Абай" (Алматинский метрополитен), линия A.
Параметрическая модель интерьера. 1 единица = 1 метр, Z вверх, ось станции - Y.

Запуск:
    blender -b -P build_abay_station.py                # только построить и сохранить
    blender -b -P build_abay_station.py -- --render    # построить + отрендерить
    blender -b -P build_abay_station.py -- --quick     # быстрый черновой рендер
"""

import bpy
import bmesh
import math
import os
import sys
import json
import zlib
import struct
import time
import numpy as np
from mathutils import Vector

# ============================================================================
#  CONFIG - все размеры станции в одном месте
# ============================================================================

# --- проверенные факты -------------------------------------------------------
PLATFORM_LEN = 104.0        # длина платформы
PLATFORM_W = 15.2           # ширина платформы в осях краёв
TRACK_AXIS = 9.05           # ось пути, |X|
INTERRAIL = 18.1            # расстояние между осями путей
GAUGE = 1.52                # ширина колеи
RAIL_HEAD_Z = -1.10         # головка рельса
TRACK_BED_Z = -1.45         # верх балластного корыта

# --- своды -------------------------------------------------------------------
VAULT_R = 4.25              # радиус трёх сводов
VAULT_CZ = 3.35             # высота центров сводов
CROWN_Z = 7.60              # шелыга свода
HALL_HW = 3.70              # половина ширины центрального зала в свету

# --- пилоны ------------------------------------------------------------------
PYLON_N = 17                # пилонов в ряду
PYLON_X = 4.50              # оси рядов
PYLON_T = 1.60              # толщина поперёк зала
PYLON_L = 3.60              # длина пилона вверху
PYLON_PITCH = 6.00
PYLON_C0 = 4.00             # центр первого пилона
SHAFT_TOP = 3.40            # высота ствола
CAP_TOP = 4.50              # верх капители
SHAFT_HALF_THICK = 0.80     # половина толщины ствола поперёк зала
SHAFT_HALF_LEN_BOT = 1.30   # половина длины ствола внизу
SHAFT_HALF_LEN_TOP = 1.80   # половина длины ствола вверху
SHAFT_FLARE_Y = 0.50        # расширение ствола кверху вдоль зала
CAPITAL_HALF_LEN = 1.80     # половина длины капитали по Y (постоянная)
CAPITAL_HALF_THICK_BOT = 0.80
CAPITAL_FLARE_X = 0.50      # расширение капитали кверху поперёк
CAPITAL_HEIGHT = 1.10
LUMINAIRE_W = 0.28
LUMINAIRE_H = 0.10
LUMINAIRE_Z = 0.45
GRILLE_W = 0.40
GRILLE_H = 0.15
GRILLE_Z = 0.35

# --- карниз ------------------------------------------------------------------
CORNICE_Y1 = 104.0          # нержавеющий карниз над колоннадой
CORNICE_LOW = 4.50          # низ карниза = верх капитали
CORNICE_HALF_W = 1.30       # половина ширины низа (2.6 м)
CORNICE_TOP = 5.60          # верх карниза (низ + 1.1 м)
CORNICE_CAP_Z = 5.60        # скрытая верхняя плоскость

# --- коридор и лестница ------------------------------------------------------
CORR_Y0 = 104.0
CORR_Y1 = 120.0             # длина коридора 16 м
CORR_WALL_Z = 3.40          # верх облицовки стены коридора под нержавейкой
CORR_BAND_Z0 = 2.90         # верх зелёных панно
STAIR_STEPS = 14
STAIR_RISER = 0.16
STAIR_TREAD = 0.32
STAIR_W = 7.40
STAIR_Y0 = 120.0
LANDING_DEPTH = 3.0
LANDING_Z = STAIR_STEPS * STAIR_RISER       # 2.24
RECESS_DEPTH = 6.0
RECESS_W = 6.0
RECESS_TOP = 5.00
RAIL_H = 0.90
RAIL_R = 0.025
RAIL_X = 1.23
PANEL_BROWN_W = 0.90        # панель коричневого мрамора
PANEL_PITCH = 2.00
PILASTER_W = 1.10           # простенок бежевого мрамора
PANEL_Z0 = 0.35
PANEL_Z1 = 3.00
SLOT_W = 0.24
SLOT_H = 0.045
SLOT_Z = (2.98, 3.16)
WALL_T = 0.50

# --- подвесные светильники ---------------------------------------------------
FRAME_Y = (108.0, 111.5, 115.0, 118.5)
FRAME_W = 3.00
FRAME_D = 0.90
FRAME_Z = 6.60
SIGN_Y = 113.25             # между рамами 2 и 3
SIGN_W = 2.40
SIGN_H = 0.45
SIGN_Z = 5.60

# --- стены, путевые стены, туннели ------------------------------------------
TRACK_WALL_MARBLE_Z = 3.00  # верх бежевой облицовки путевой стены
TRACK_WALL_X = 12.90        # низ путевой стены (вертикальная часть)
TUNNEL_D = 5.60             # диаметр отверстия ходового тоннеля
TUNNEL_CZ = 1.45            # центр отверстия (низ на уровне корыта)
TUNNEL_STUB = 12.0

# --- отделка пола ------------------------------------------------------------
TILE = 1.20
FLOOR_UV = 9.60             # 8 плит в тайле текстуры пола
TACTILE_W = 0.50
WHITE_LINE_W = 0.10
TACTILE_X = 7.00            # внутренний край тактильной полосы

# --- стены/плитка ------------------------------------------------------------
MURAL_W = 8.20              # ширина торцевой стены у Z=4.5
MURAL_T = 0.40

# --- рендер ------------------------------------------------------------------
RES_X = 1920
RES_Y = 1080
SAMPLES = 256
ADAPTIVE = 0.01
EXPOSURE = 0.0
MAX_BOUNCES = 10

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(ROOT, "textures")
RENDER_DIR = os.path.join(ROOT, "renders")
COMPARE_DIR = os.path.join(ROOT, "compare")
BLEND_PATH = os.path.join(ROOT, "abay_station.blend")

# ============================================================================
#  служебное
# ============================================================================

LOG = []


def log(msg):
    print("[ABAY] " + msg)


def srgb(hexcode):
    """#RRGGBB -> линейный RGB для нод Blender."""
    h = hexcode.lstrip("#")
    out = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255.0
        if c <= 0.04045:
            out.append(c / 12.92)
        else:
            out.append(((c + 0.055) / 1.055) ** 2.4)
    return (out[0], out[1], out[2], 1.0)


def rad(deg):
    return math.radians(deg)


# ============================================================================
#  процедурные текстуры (PNG пишется своим кодом, без внешних файлов)
# ============================================================================


def write_png(path, arr):
    """arr: uint8 (h, w, 3)."""
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def save_floor_texture():
    """Тайл 8x8 плит по 1.2 м: база #E6DAC0, шов 3 мм #C4B48C, разброс ±3%."""
    tiles = 8
    px = 320
    n = tiles * px
    os.makedirs(TEX_DIR, exist_ok=True)
    rng = np.random.default_rng(7)
    base = np.array([230, 218, 192], dtype=np.float32)
    joint = np.array([196, 180, 140], dtype=np.float32)
    a = np.zeros((n, n, 3), dtype=np.float32)
    for j in range(tiles):
        for i in range(tiles):
            v = 1.0 + rng.uniform(-0.03, 0.03)
            a[j * px:(j + 1) * px, i * px:(i + 1) * px] = base * v
    a[:, ::px] = joint
    a[::px, :] = joint
    grit = rng.normal(0.0, 1.6, (n, n, 1)).astype(np.float32)
    arr = np.clip(a + grit, 0, 255).astype(np.uint8)
    write_png(os.path.join(TEX_DIR, "floor_plan.png"), np.flipud(arr))
    log("floor texture written %dx%d" % (n, n))


def save_frieze_texture():
    """Геометрический меандр в золоте по бежевому - полоса фриза."""
    w, h = 512, 128
    a = np.zeros((h, w, 3), dtype=np.uint8)
    a[:, :] = (206, 186, 150)
    gold = np.array([136, 96, 46], dtype=np.uint8)
    dark = np.array([92, 64, 32], dtype=np.uint8)
    unit = 128

    def rect(x0, y0, x1, y1, c):
        a[max(0, y0):min(h, y1), max(0, x0):min(w, x1)] = c

    for k in range(w // unit):
        ox = k * unit
        rect(ox, 10, ox + unit, 18, gold)
        rect(ox, 110, ox + unit, 118, gold)
        for j in range(2):
            bx = ox + j * 64
            rect(bx + 8, 18, bx + 17, 110, gold)
            rect(bx + 17, 52, bx + 55, 61, gold)
            rect(bx + 46, 61, bx + 55, 102, gold)
            rect(bx + 26, 84, bx + 46, 93, gold)
            rect(bx + 26, 61, bx + 35, 84, dark)
            rect(bx + 17, 34, bx + 35, 43, gold)
        rect(ox, 46, ox + 8, 54, dark)
    rng = np.random.default_rng(3)
    noise = rng.integers(-5, 6, (h, w, 1))
    a = np.clip(a.astype(np.int32) + noise, 0, 255).astype(np.uint8)
    write_png(os.path.join(TEX_DIR, "frieze.png"), np.flipud(a))


def save_tactile_texture():
    """Тактильная плитка: светлые точки по серому."""
    n = 64
    a = np.zeros((n, n, 3), dtype=np.uint8)
    a[:, :] = (172, 168, 160)
    yy, xx = np.mgrid[0:n, 0:n]
    for cy in (8, 24, 40, 56):
        for cx in (8, 24, 40, 56):
            m = (xx - cx) ** 2 + (yy - cy) ** 2 < 12
            a[m] = (238, 235, 228)
    write_png(os.path.join(TEX_DIR, "tactile.png"), np.flipud(a))


# ----------------------------------------------------------------------------
#  печёные текстуры камня
#
# Пилоны, капители, бронза и панно строились процедурными нодами (Noise + Wave).
# glTF таких шейдеров не знает, и материал уезжает в игру вообще без цвета -
# белые капители и пилоны. Здесь те же цвета превращаются в тайловые картинки,
# а UV раздаются плоской проекцией на готовые меши.
# ----------------------------------------------------------------------------


def hex_srgb(hexcode):
    """#RRGGBB -> 0..1 sRGB: в этом пространстве пишется PNG-альбедо."""
    h = hexcode.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)], dtype=np.float32)


def smoothstep(edge0, edge1, x):
    denom = edge1 - edge0
    if abs(denom) < 1e-9:
        denom = 1e-9
    t = np.clip((x - edge0) / denom, 0.0, 1.0)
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
    top = grid[np.ix_(i0, i0)] * (1.0 - tx) + grid[np.ix_(i1, i0)] * tx
    bottom = grid[np.ix_(i0, i1)] * (1.0 - tx) + grid[np.ix_(i1, i1)] * tx
    return top * (1.0 - ty) + bottom * ty


def fbm(size, rng, base_freq, octaves):
    total = np.zeros((size, size), dtype=np.float32)
    amplitude = 1.0
    weight = 0.0
    freq = base_freq
    for _ in range(octaves):
        total += value_noise(size, freq, rng) * amplitude
        weight += amplitude
        amplitude *= 0.5
        freq *= 2
    return total / weight


def save_marble_pair_texture(filename, hex_dark, hex_light, seed, size=1024):
    """Мрамор без прожилок: два близких цвета, смешанные крупным Noise."""
    rng = np.random.default_rng(seed)
    noise = fbm(size, rng, 6, 5)
    grain = fbm(size, rng, 20, 3)
    t = smoothstep(0.44, 0.56, noise)
    dark = hex_srgb(hex_dark)
    light = hex_srgb(hex_light)
    color = dark[None, None, :] * (1.0 - t[..., None]) + light[None, None, :] * t[..., None]
    color = color * (0.97 + 0.05 * grain[..., None])
    arr = np.clip(np.flipud(color) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    write_png(os.path.join(TEX_DIR, filename), arr)


def save_stone_texture(filename, hex_base, hex_second, seed, vein=0.30, size=1024):
    """Камень с прожилками: база + диагональные волны, смещённые шумом."""
    axis = np.arange(size) / size
    X, Y = np.meshgrid(axis, axis)
    rng = np.random.default_rng(seed)
    coarse = fbm(size, rng, 4, 5)
    fine = fbm(size, rng, 14, 3)
    tone = smoothstep(0.36, 0.64, 0.7 * coarse + 0.3 * fine)
    base = hex_srgb(hex_base)
    second = hex_srgb(hex_second)
    color = base[None, None, :] * (1.0 - tone[..., None]) + second[None, None, :] * tone[..., None]
    phase = (X + Y) * 4.0 * 2.0 * math.pi + 8.0 * coarse
    bands = smoothstep(0.42, 0.52, np.sin(phase) * 0.5 + 0.5) * vein
    color = color * (1.0 - bands[..., None]) + second[None, None, :] * bands[..., None]
    color = color * (0.96 + 0.08 * fine[..., None])
    arr = np.clip(np.flipud(color) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    write_png(os.path.join(TEX_DIR, filename), arr)


# base material -> (image, roughness, world size of one image tile, metallic)
BAKED_MATERIALS = {
    "M_Pylon_Beige_Marble": ("pylon_marble.png", 0.08, 2.6, 0.0),
    "M_Capital_Brown_Marble": ("capital_marble.png", 0.10, 1.6, 0.0),
    "M_Bronze": ("bronze.png", 0.28, 1.2, 1.0),
    "M_Mural_Limestone": ("limestone.png", 0.34, 3.0, 0.0),
}


def save_material_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    save_marble_pair_texture("pylon_marble.png", "#E1D3B0", "#EBDFC4", 11)
    save_marble_pair_texture("capital_marble.png", "#6E4F3D", "#8E6C57", 23)
    save_stone_texture("bronze.png", "#C9A56B", "#B08C50", 31, 0.30)
    save_stone_texture("limestone.png", "#D9CFB8", "#CCC1A8", 41, 0.16)
    log("baked stone textures written")


def apply_baked_textures():
    """Переводит семейства камня на испечённые картинки у всех вариантов."""
    for base, spec in BAKED_MATERIALS.items():
        filename, rough, _span, metal = spec
        img = bpy.data.images.load(os.path.join(TEX_DIR, filename), check_existing=True)
        img.colorspace_settings.name = "sRGB"
        for mat in bpy.data.materials:
            if mat.name.split(".")[0] != base:
                continue
            mat.use_nodes = True
            nt = mat.node_tree
            for n in list(nt.nodes):
                nt.nodes.remove(n)
            out = nt.nodes.new("ShaderNodeOutputMaterial")
            bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
            tex = nt.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.extension = "REPEAT"
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            nt.links.new(bsdf.outputs[0], out.inputs[0])
            bsdf.inputs["Roughness"].default_value = rough
            bsdf.inputs["Metallic"].default_value = metal
    log("stone materials rewired to baked images")


def assign_baked_uvs():
    """Плоская UV-проекция для мешей с печёным камнем; уже развёрнутые
    меши (пол, фриз, тактильная плитка) сохраняют свою развёртку."""
    spans = {base: spec[2] for base, spec in BAKED_MATERIALS.items()}
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        span = None
        for mat in ob.data.materials:
            if mat is not None and mat.name.split(".")[0] in spans:
                span = spans[mat.name.split(".")[0]]
                break
        if span is None:
            continue
        me = ob.data
        if me.uv_layers and len(me.uv_layers[0].data) == len(me.loops):
            continue
        planar_uv(ob, span)


# ============================================================================
#  материалы
# ============================================================================


def new_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs[0])
    out.location = (400, 0)
    return m, nt, bsdf


def mat_simple(name, hexcol, rough, metal=0.0):
    m, nt, b = new_mat(name)
    b.inputs["Base Color"].default_value = srgb(hexcol)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    m.diffuse_color = srgb(hexcol)
    return m


def mat_stone(name, hexcol, hexvein, rough, scale=3.0, vein=0.30, bump=0.25, metal=0.0):
    """Мрамор: мягкие тона + тонкие прожилки, смещение на объект."""
    m, nt, b = new_mat(name)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    info = nt.nodes.new("ShaderNodeObjectInfo")
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    for i, k in enumerate((7.0, 11.0, 13.0)):
        mul = nt.nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = k
        nt.links.new(info.outputs["Random"], mul.inputs[0])
        nt.links.new(mul.outputs[0], comb.inputs[i])
    map_ = nt.nodes.new("ShaderNodeMapping")
    nt.links.new(coord.outputs["Object"], map_.inputs["Vector"])
    nt.links.new(comb.outputs[0], map_.inputs["Location"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55
    base_ramp = nt.nodes.new("ShaderNodeValToRGB")
    base_ramp.color_ramp.elements[0].position = 0.30
    base_ramp.color_ramp.elements[0].color = srgb(hexcol)
    base_ramp.color_ramp.elements[1].position = 0.70
    c2 = srgb(hexcol)
    base_ramp.color_ramp.elements[1].color = (c2[0] * 0.93, c2[1] * 0.93,
                                             c2[2] * 0.90, 1.0)
    nt.links.new(noise.outputs["Fac"], base_ramp.inputs[0])

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = scale * 0.55
    wave.inputs["Distortion"].default_value = 22.0
    wave.inputs["Detail"].default_value = 5.0
    wave.inputs["Detail Scale"].default_value = 2.0
    vramp = nt.nodes.new("ShaderNodeValToRGB")
    vramp.color_ramp.interpolation = "EASE"
    vramp.color_ramp.elements[0].position = 0.40
    vramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    vramp.color_ramp.elements[1].position = 0.52
    vramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(wave.outputs["Fac"], vramp.inputs[0])

    vfac = nt.nodes.new("ShaderNodeMath")
    vfac.operation = "MULTIPLY"
    vfac.inputs[1].default_value = vein
    nt.links.new(vramp.outputs[0], vfac.inputs[0])

    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs[6].default_value = (0, 0, 0, 1)
    nt.links.new(base_ramp.outputs[0], mix.inputs[6])
    mix.inputs[7].default_value = srgb(hexvein)
    nt.links.new(vfac.outputs[0], mix.inputs[0])
    nt.links.new(mix.outputs[2], b.inputs["Base Color"])

    bumpn = nt.nodes.new("ShaderNodeBump")
    bumpn.inputs["Strength"].default_value = bump
    bumpn.inputs["Distance"].default_value = 0.006
    nt.links.new(noise.outputs["Fac"], bumpn.inputs["Height"])
    nt.links.new(bumpn.outputs["Normal"], b.inputs["Normal"])
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    nt.links.new(map_.outputs[0], noise.inputs["Vector"])
    nt.links.new(map_.outputs[0], wave.inputs["Vector"])
    m.diffuse_color = srgb(hexcol)
    return m


def mat_texture(name, path, rough, bump_noise=0.0, uv_rep=(1.0, 1.0)):
    m, nt, b = new_mat(name)
    img = bpy.data.images.load(path, check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.extension = "REPEAT"
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if bump_noise > 0.0:
        n = nt.nodes.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = 900.0
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = bump_noise
        bp.inputs["Distance"].default_value = 0.002
        nt.links.new(n.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_emit(name, hexcol, strength):
    m, nt, b = new_mat(name)
    nt.nodes.remove(b)
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = srgb(hexcol)
    em.inputs["Strength"].default_value = strength
    out = nt.nodes.get("Material Output")
    nt.links.new(em.outputs[0], out.inputs[0])
    m.diffuse_color = srgb(hexcol)
    return m


MAT = {}


def add_fluting(mat, scale):
    """Вертикальные борозды на поле панно (лёгкий рельеф камня)."""
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    tex = nt.nodes.new("ShaderNodeTexWave")
    tex.wave_type = "BANDS"
    tex.bands_direction = "X"
    tex.inputs["Scale"].default_value = scale
    tex.inputs["Distortion"].default_value = 2.0
    tex.inputs["Detail"].default_value = 0.0
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])


def mat_marble_pair(name, hex_dark, hex_light, rough):
    """Мрамор без прожилок: один Noise (scale 4, detail 6) и узкий ColorRamp."""
    m, nt, b = new_mat(name)
    tex = nt.nodes.new("ShaderNodeTexNoise")
    tex.inputs["Scale"].default_value = 4.0
    tex.inputs["Detail"].default_value = 6.0
    tex.inputs["Roughness"].default_value = 0.5
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = srgb(hex_dark)
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = srgb(hex_light)
    nt.links.new(tex.outputs["Fac"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    m.diffuse_color = srgb(hex_light)
    return m


def build_materials():
    MAT["pylon"] = mat_marble_pair("M_Pylon_Beige_Marble", "#E1D3B0", "#EBDFC4", 0.08)
    MAT["capital"] = mat_marble_pair("M_Capital_Brown_Marble", "#6E4F3D", "#8E6C57", 0.10)
    MAT["vault"] = mat_simple("M_Vault_White_Plaster", "#FCFBF8", 0.85)
    MAT["marble_beige"] = MAT["pylon"]
    MAT["limestone"] = mat_stone("M_Mural_Limestone", "#D9CFB8", "#CCC1A8", 0.34, 6.0, 0.16, 0.35)
    MAT["plinth"] = mat_simple("M_Plinth_Dark_Stone", "#4A4038", 0.18)
    MAT["stainless"] = mat_simple("M_Stainless_Brushed", "#B2B6B9", 0.34, 1.0)
    MAT["steel"] = mat_simple("M_Steel_Dark", "#7C8085", 0.42, 1.0)
    MAT["bronze"] = mat_stone("M_Bronze", "#C9A56B", "#B08C50", 0.28, 5.0, 0.3, 0.45, 1.0)
    MAT["bronze_dark"] = mat_simple("M_Bronze_Dark", "#8F6E3E", 0.38, 1.0)
    MAT["white"] = mat_simple("M_White", "#F2EFE8", 0.5)
    MAT["edgeline"] = mat_simple("M_EdgeLine_White", "#DEDBD2", 0.42)
    MAT["darkmetal"] = mat_simple("M_Dark_Metal", "#2E3033", 0.55, 0.6)
    MAT["black"] = mat_simple("M_Black_Recess", "#0B0B0B", 0.9)
    MAT["trackbed"] = mat_simple("M_Track_Bed", "#5A5248", 0.85)
    MAT["rail"] = mat_simple("M_Rail_Steel", "#6E6259", 0.38, 1.0)
    MAT["sleeper"] = mat_simple("M_Sleeper_Concrete", "#6C645A", 0.85)
    MAT["blue"] = mat_simple("M_Sign_Blue", "#2F6DB5", 0.35)
    MAT["floorgranite"] = mat_texture("M_Floor_Granite", os.path.join(TEX_DIR, "floor_plan.png"), 0.05, 0.18)
    MAT["stair"] = MAT["floorgranite"]
    MAT["nosing"] = mat_simple("M_Sand_Joint", "#C4B48C", 0.40)
    MAT["accent"] = mat_simple("M_Floor_Accent", "#7A6F63", 0.06)
    MAT["frieze"] = mat_texture("M_Frieze", os.path.join(TEX_DIR, "frieze.png"), 0.25)
    MAT["tactile"] = mat_texture("M_Tactile", os.path.join(TEX_DIR, "tactile.png"), 0.55, 0.4)
    MAT["emit_warm"] = mat_emit("M_Emit_Warm", "#FFDCB0", 7.0)
    MAT["emit_white"] = mat_emit("M_Emit_Cool", "#FFE6C4", 4.2)
    MAT["emit_soft"] = mat_emit("M_Emit_Cove", "#FFDCAE", 3.2)
    MAT["emit_frame"] = mat_emit("M_Emit_Frame", "#FFE9B0", 3.4)
    MAT["newsprint"] = mat_simple("M_Frame_Newsprint", "#E6D8A8", 0.62)
    MAT["emit_green"] = mat_emit("M_Emit_Signal", "#39FF7A", 60.0)
    MAT["emit_blue"] = mat_emit("M_Emit_Sign", "#4C8BE0", 3.0)
    MAT["emit_glow"] = mat_emit("M_Emit_Arch", "#FFF0D6", 9.0)
    MAT["engrave"] = mat_simple("M_Engraved_Gold", "#A98A58", 0.34, 1.0)
    add_fluting(MAT["limestone"], 26.0)


def planar_uv(ob, scale):
    """Плоская проекция UV по доминирующей оси полигона."""
    me = ob.data
    if not me.uv_layers:
        me.uv_layers.new(name="UVMap")
    uv = me.uv_layers[0]
    for poly in me.polygons:
        n = poly.normal
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if abs(n.z) >= abs(n.x) and abs(n.z) >= abs(n.y):
                uv.data[li].uv = (co.x / scale, co.y / scale)
            elif abs(n.x) >= abs(n.y):
                uv.data[li].uv = (co.y / scale, co.z / scale)
            else:
                uv.data[li].uv = (co.x / scale, co.z / scale)


# ============================================================================
#  геометрия
# ============================================================================

COLL = {}


def make_colls():
    names = ["01_Structure", "02_Pylons", "03_Cornice", "04_Mural", "05_StairZone",
             "06_Tracks", "07_Floor", "08_Lights", "09_Details", "99_Cameras"]
    for n in names:
        c = bpy.data.collections.new(n)
        bpy.context.scene.collection.children.link(c)
        COLL[n] = c


def mesh_obj(name, verts, faces, coll, mats, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate(clean_customdata=False)
    me.update()
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def fix_normals(ob):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    me.update()


def bounds_obj(name, x0, x1, y0, y1, z0, z1, coll, mat, smooth=False):
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
         (2, 3, 7, 6), (3, 0, 4, 7)]
    return mesh_obj(name, v, f, coll, [mat], smooth)


def prism_y(name, pts_xz, y0, y1, coll, mats, smooth=False):
    """Замкнутая призма: профиль в XZ, выдавлен по Y."""
    n = len(pts_xz)
    v = []
    for (x, z) in pts_xz:
        v.append((x, y0, z))
    for (x, z) in pts_xz:
        v.append((x, y1, z))
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, j + n, i + n))
    f.append(tuple(range(n - 1, -1, -1)))
    f.append(tuple(range(n, 2 * n)))
    ob = mesh_obj(name, v, f, coll, mats, smooth)
    fix_normals(ob)
    return ob


def loft_z(name, sec0, sec1, z0, z1, coll, mat, smooth=False):
    """Секции sec = (x0,x1,y0,y1) внизу и вверху."""
    x0a, x1a, y0a, y1a = sec0
    x0b, x1b, y0b, y1b = sec1
    v = [(x0a, y0a, z0), (x1a, y0a, z0), (x1a, y1a, z0), (x0a, y1a, z0),
         (x0b, y0b, z1), (x1b, y0b, z1), (x1b, y1b, z1), (x0b, y1b, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
         (2, 3, 7, 6), (3, 0, 4, 7)]
    ob = mesh_obj(name, v, f, coll, [mat], smooth)
    return ob


def box_in_mesh(verts, faces, x0, x1, y0, y1, z0, z1):
    b = len(verts)
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    faces.extend([(b, b + 3, b + 2, b + 1), (b + 4, b + 5, b + 6, b + 7),
                  (b, b + 1, b + 5, b + 4), (b + 1, b + 2, b + 6, b + 5),
                  (b + 2, b + 3, b + 7, b + 6), (b + 3, b, b + 4, b + 7)])


def multi_boxes(name, boxes, coll, mat):
    v, f = [], []
    for (x0, x1, y0, y1, z0, z1) in boxes:
        box_in_mesh(v, f, x0, x1, y0, y1, z0, z1)
    ob = mesh_obj(name, v, f, coll, [mat])
    fix_normals(ob)
    return ob


def arc_pts(cx, cz, r, a0, a1, n):
    pts = []
    for k in range(n + 1):
        a = a0 + (a1 - a0) * k / n
        pts.append((cx + r * math.cos(a), cz + r * math.sin(a)))
    return pts


def sweep_profile(name, pts_xz, ys, coll, mat, smooth=True):
    """Поверхность: профиль XZ протянут по списку Y (открытая полоса)."""
    m = len(pts_xz)
    v = []
    for y in ys:
        for (x, z) in pts_xz:
            v.append((x, y, z))
    f = []
    for j in range(len(ys) - 1):
        for i in range(m - 1):
            a = j * m + i
            b = a + 1
            c = a + m + 1
            d = a + m
            f.append((a, b, c, d))
    return mesh_obj(name, v, f, coll, [mat], smooth)


def cyl(name, x, y, z, r, h, coll, mat, axis="Z", seg=24, smooth=True):
    v = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        ca, sa = math.cos(a) * r, math.sin(a) * r
        if axis == "Z":
            v.append((x + ca, y + sa, z))
        elif axis == "Y":
            v.append((x + ca, y, z + sa))
        else:
            v.append((x, y + ca, z + sa))
    for k in range(seg):
        a = 2 * math.pi * k / seg
        ca, sa = math.cos(a) * r, math.sin(a) * r
        if axis == "Z":
            v.append((x + ca, y + sa, z + h))
        elif axis == "Y":
            v.append((x + ca, y + h, z + sa))
        else:
            v.append((x + h, y + ca, z + sa))
    f = []
    for k in range(seg):
        k2 = (k + 1) % seg
        f.append((k, k2, k2 + seg, k + seg))
    f.append(tuple(range(seg - 1, -1, -1)))
    f.append(tuple(range(seg, 2 * seg)))
    ob = mesh_obj(name, v, f, coll, [mat], smooth)
    fix_normals(ob)
    return ob


def tube(name, p0, p1, r, coll, mat, seg=12):
    """Труба между двумя точками."""
    p0 = Vector(p0)
    p1 = Vector(p1)
    d = p1 - p0
    L = d.length
    ob = cyl(name, 0, 0, 0, r, L, coll, mat, axis="Z", seg=seg)
    q = d.to_track_quat("Z", "Y")
    ob.rotation_mode = "QUATERNION"
    ob.rotation_quaternion = q
    ob.location = p0
    return ob


def apply_all_transforms():
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        if ob.data.users > 1:
            continue
        ob.select_set(False)


# ============================================================================
#  структура: пол, своды, боковые залы, торцевые стены
# ============================================================================


def build_floor():
    coll = COLL["07_Floor"]
    # плита платформы
    nx, ny = 1, 1
    v = [(-PLATFORM_W / 2, 0.0, 0.0), (PLATFORM_W / 2, 0.0, 0.0),
         (PLATFORM_W / 2, PLATFORM_LEN, 0.0), (-PLATFORM_W / 2, PLATFORM_LEN, 0.0)]
    f = [(0, 1, 2, 3)]
    ob = mesh_obj("Floor_Platform", v, f, coll, [MAT["floorgranite"]])
    planar_uv(ob, FLOOR_UV)
    # плита под платформой (торец к путевому корыту)
    bounds_obj("Floor_Slab", -PLATFORM_W / 2, PLATFORM_W / 2, -0.1, PLATFORM_LEN,
               -0.55, 0.0, coll, MAT["plinth"])
    # коридор
    ob2 = mesh_obj("Floor_Corridor",
                   [(-3.7, CORR_Y0, 0.0), (3.7, CORR_Y0, 0.0),
                    (3.7, CORR_Y1, 0.0), (-3.7, CORR_Y1, 0.0)],
                   [(0, 1, 2, 3)], coll, [MAT["floorgranite"]])
    planar_uv(ob2, FLOOR_UV)
    # тактильные полосы и белые линии на обоих краях
    for sgn in (-1, 1):
        x_in = sgn * TACTILE_X
        x_out = sgn * (PLATFORM_W / 2 - WHITE_LINE_W)
        x_edge = sgn * (PLATFORM_W / 2)
        band = (min(x_in, x_out), max(x_in, x_out))
        ob3 = bounds_obj("Floor_Tactile_%s" % ("L" if sgn < 0 else "R"),
                         band[0], band[1], 0.0, PLATFORM_LEN, 0.0, 0.004,
                         coll, MAT["tactile"])
        uv3 = ob3.data.uv_layers.new(name="UVMap")
        for loop in ob3.data.loops:
            co = ob3.data.vertices[loop.vertex_index].co
            uv3.data[loop.index].uv = (abs(co.x - band[0]) / 0.5, co.y / 0.16)
        wl = (min(x_out, x_edge), max(x_out, x_edge))
        bounds_obj("Floor_WhiteLine_%s" % ("L" if sgn < 0 else "R"),
                   wl[0], wl[1], 0.0, PLATFORM_LEN, 0.0, 0.005,
                   coll, MAT["edgeline"])
    # шов пола у торцевой стены
    bounds_obj("Floor_WallJoint", -4.10, 4.10, 0.0, 0.012, 0.0, 0.06, coll,
               MAT["nosing"])
    add_floor_accents(coll)


def add_floor_accents(coll):
    """Тёмные акцентные плиты #7A6F63, симметрично по X."""
    rng = np.random.default_rng(21)
    nx = int(PLATFORM_W / TILE)
    n = 0
    for iy in range(int(PLATFORM_LEN / TILE)):
        for ix in range(nx // 2):
            if rng.random() > 0.022:
                continue
            for k in (ix, nx - 1 - ix):
                x0 = -PLATFORM_W / 2 + k * TILE + 0.02
                y0 = iy * TILE + 0.02
                bounds_obj("Floor_Accent_%02d_%02d_%d" % (iy, k, ix), x0,
                           x0 + TILE - 0.04, y0, y0 + TILE - 0.04, 0.0, 0.006,
                           coll, MAT["accent"])
            n += 2
    log("floor accents: %d" % n)


def build_vaults(ys0, ys1):
    coll = COLL["01_Structure"]
    a_edge = math.acos(HALL_HW / VAULT_R)
    pts = arc_pts(0.0, VAULT_CZ, VAULT_R, math.pi - a_edge, a_edge, 64)
    sweep_profile("Vault_Central", pts, [ys0, ys1], coll, MAT["vault"], True)
    for sgn in (-1, 1):
        build_side_lining(sgn, ys0, ys1)


def build_side_lining(sgn, ys0, ys1):
    """Обделка бокового зала: белый свод сверху, мрамор снизу до Z=3.0."""
    coll = COLL["01_Structure"]
    cx = sgn * TRACK_AXIS
    tag = "R" if sgn > 0 else "L"
    a_in = math.acos((TRACK_AXIS - (PYLON_X + PYLON_T / 2)) / VAULT_R)
    a_out = rad(25.0)
    a_split = math.asin((TRACK_WALL_MARBLE_Z - VAULT_CZ) / VAULT_R)
    if sgn > 0:
        white = arc_pts(cx, VAULT_CZ, VAULT_R, math.pi - a_in, a_split, 56)
        marble = arc_pts(cx, VAULT_CZ, VAULT_R, a_split, -a_out, 14)
    else:
        white = arc_pts(cx, VAULT_CZ, VAULT_R, a_in, math.pi - a_split, 56)
        marble = arc_pts(cx, VAULT_CZ, VAULT_R, math.pi - a_split,
                         math.pi + a_out, 14)
    sweep_profile("Vault_Side_%s" % tag, white, [ys0, ys1], coll, MAT["vault"], True)
    sweep_profile("TrackWall_Marble_%s" % tag, marble, [ys0, ys1], coll,
                  MAT["marble_beige"], True)
    xw = sgn * TRACK_WALL_X
    bounds_obj("TrackWall_Lower_%s" % tag, min(xw, xw + sgn * 0.4),
               max(xw, xw + sgn * 0.4), ys0, ys1, TRACK_BED_Z, 1.56, coll,
               MAT["marble_beige"])


def build_side_end_walls():
    """Торцевые стены боковых залов с круглым отверстием тоннеля."""
    coll = COLL["01_Structure"]
    for sgn in (-1, 1):
        for y, tag, direction in ((0.0, "Y0", -1.0),
                                  (PLATFORM_LEN, "Y104", 1.0)):
            tag2 = "%s_%s" % ("R" if sgn > 0 else "L", tag)
            cx = sgn * TRACK_AXIS
            rect = (HALL_HW, TRACK_WALL_X + 0.3, TRACK_BED_Z, CROWN_Z)
            if sgn < 0:
                rect = (-TRACK_WALL_X - 0.3, -HALL_HW, TRACK_BED_Z, CROWN_Z)
            end_wall_with_hole("EndWall_Side_%s" % tag2, rect,
                               (cx, TUNNEL_CZ), TUNNEL_D / 2, y, coll,
                               MAT["marble_beige"])
            tube_y("Tunnel_%s" % tag2, cx, y, y + direction * TUNNEL_STUB,
                   TUNNEL_CZ, TUNNEL_D / 2, coll, MAT["black"])
            bounds_obj("Tunnel_Cap_%s" % tag2, cx - TUNNEL_D / 2, cx + TUNNEL_D / 2,
                       min(y + direction * (TUNNEL_STUB - 0.05),
                           y + direction * TUNNEL_STUB),
                       max(y + direction * (TUNNEL_STUB - 0.05),
                           y + direction * TUNNEL_STUB),
                       TUNNEL_CZ - TUNNEL_D / 2, TUNNEL_CZ + TUNNEL_D / 2, coll,
                       MAT["black"])


def tube_y(name, cx, y0, y1, cz, r, coll, mat, seg=40):
    v = []
    for y in (y0, y1):
        for k in range(seg):
            a = 2 * math.pi * k / seg
            v.append((cx + r * math.cos(a), y, cz + r * math.sin(a)))
    f = []
    for k in range(seg):
        k2 = (k + 1) % seg
        f.append((k, k2, k2 + seg, k + seg))
    ob = mesh_obj(name, v, f, coll, [mat], True)
    fix_normals(ob)
    return ob


def end_wall_with_hole(name, rect, hole_c, r, y, coll, mat):
    x0, x1, z0, z1 = rect
    cx, cz = hole_c
    seg = 56
    rings = 7
    bound = [(x0, z0), (x1, z0), (x1, z1), (x0, z1)]

    def hit(a):
        dx = math.cos(a)
        dz = math.sin(a)
        best = 1e9
        for i in range(4):
            ax, az = bound[i]
            bx, bz = bound[(i + 1) % 4]
            ex, ez = bx - ax, bz - az
            den = dx * ez - dz * ex
            if abs(den) < 1e-9:
                continue
            tt = ((ax - cx) * ez - (az - cz) * ex) / den
            u = ((ax - cx) * dz - (az - cz) * dx) / den
            if tt > 0 and -1e-6 <= u <= 1 + 1e-6:
                best = min(best, tt)
        return best

    verts = []
    for k in range(seg):
        a = 2 * math.pi * k / seg
        R = hit(a)
        for j in range(rings + 1):
            rr = r + (R - r) * (j / rings)
            verts.append((cx + rr * math.cos(a), y, cz + rr * math.sin(a)))
    faces = []
    for k in range(seg):
        k2 = (k + 1) % seg
        for j in range(rings):
            a0 = k * (rings + 1) + j
            b0 = k2 * (rings + 1) + j
            faces.append((a0, b0, b0 + 1, a0 + 1))
    return mesh_obj(name, verts, faces, coll, [mat])


def build_outer_shell():
    coll = COLL["01_Structure"]
    me = bpy.data.meshes.new("Shell_Black")
    v = [(-24, -20, -6), (24, -20, -6), (24, 142, -6), (-24, 142, -6),
         (-24, -20, 14), (24, -20, 14), (24, 142, 14), (-24, 142, 14)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5),
         (2, 3, 7, 6), (3, 0, 4, 7)]
    me.from_pydata(v, [], f)
    me.update()
    ob = bpy.data.objects.new("Shell_Black", me)
    coll.objects.link(ob)
    me.materials.append(MAT["black"])
    ob.display_type = "WIRE"
    ob.visible_camera = False
    return ob


# ============================================================================
#  пилоны
# ============================================================================


def pylon_shaft_geometry():
    """Ствол: плоская трапеция вдоль зала, постоянная толщина поперёк."""
    hx = SHAFT_HALF_THICK
    a = SHAFT_HALF_LEN_BOT
    b = SHAFT_HALF_LEN_TOP
    z = SHAFT_TOP
    v = [(-hx, -a, 0.0), (hx, -a, 0.0), (hx, a, 0.0), (-hx, a, 0.0),
         (-hx, -b, z), (hx, -b, z), (hx, b, z), (-hx, b, z)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, f


def pylon_capital_geometry():
    """Капиталь: плоская трапеция поперёк зала, постоянная длина по Y."""
    xb = CAPITAL_HALF_THICK_BOT
    xt = CAPITAL_HALF_THICK_BOT + CAPITAL_FLARE_X
    hl = CAPITAL_HALF_LEN
    z0 = SHAFT_TOP
    z1 = SHAFT_TOP + CAPITAL_HEIGHT
    v = [(-xb, -hl, z0), (xb, -hl, z0), (xb, hl, z0), (-xb, hl, z0),
         (-xt, -hl, z1), (xt, -hl, z1), (xt, hl, z1), (-xt, hl, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, f


def build_pylons():
    coll = COLL["02_Pylons"]
    vs, fs = pylon_shaft_geometry()
    vc, fc = pylon_capital_geometry()
    shaft = mesh_obj("Pylon_Shaft_Mesh", vs, fs, coll, [MAT["pylon"]])
    cap = mesh_obj("Pylon_Capital_Mesh", vc, fc, coll, [MAT["capital"]])
    fix_normals(shaft)
    fix_normals(cap)
    for ob in (shaft, cap):
        ob.data.name = ob.name + "_Data"
        for p in ob.data.polygons:
            p.use_smooth = False
    for i in range(PYLON_N):
        cy = PYLON_C0 + PYLON_PITCH * i
        for sgn in (-1, 1):
            tag = "%s_%02d" % ("R" if sgn > 0 else "L", i + 1)
            for src, part, nm in ((shaft, "shaft", "Pylon_Shaft_"),
                                  (cap, "capital", "Pylon_Capital_")):
                ob = bpy.data.objects.new(nm + tag, src.data)
                coll.objects.link(ob)
                ob.location = (sgn * PYLON_X, cy, 0.0)
                ob["pylon"] = 1
                ob["pylon_part"] = part
                ob["row"] = sgn
                ob["index"] = i
            # светильник в основании на стороне зала
            front = sgn * (PYLON_X - SHAFT_HALF_THICK)
            fr0 = min(front, front - sgn * 0.004)
            fr1 = max(front, front - sgn * 0.004)
            lit0 = min(front, front - sgn * 0.014)
            lit1 = max(front, front - sgn * 0.014)
            bounds_obj("PylonLightFrame_%s" % tag, fr0, fr1,
                       cy - LUMINAIRE_W / 2 - 0.035, cy + LUMINAIRE_W / 2 + 0.035,
                       LUMINAIRE_Z - LUMINAIRE_H / 2 - 0.03,
                       LUMINAIRE_Z + LUMINAIRE_H / 2 + 0.03, coll, MAT["darkmetal"])
            bounds_obj("PylonLight_%s" % tag, lit0, lit1,
                       cy - LUMINAIRE_W / 2, cy + LUMINAIRE_W / 2,
                       LUMINAIRE_Z - LUMINAIRE_H / 2, LUMINAIRE_Z + LUMINAIRE_H / 2,
                       coll, MAT["emit_warm"])
            # вентрешётка на стороне бокового зала
            gx = sgn * (PYLON_X + SHAFT_HALF_THICK)
            for k in range(4):
                gz = GRILLE_Z - GRILLE_H / 2 + 0.015 + k * 0.04
                bounds_obj("PylonGrille_%s_%d" % (tag, k),
                           min(gx, gx + sgn * 0.008), max(gx, gx + sgn * 0.008),
                           cy - GRILLE_W / 2, cy + GRILLE_W / 2, gz, gz + 0.022,
                           coll, MAT["darkmetal"])
    for nm in ("Pylon_Shaft_Mesh", "Pylon_Capital_Mesh"):
        ob = bpy.data.objects.get(nm)
        if ob is not None:
            bpy.data.objects.remove(ob, do_unlink=True)




# ============================================================================
#  карниз из нержавеющей стали
# ============================================================================


def cornice_profile(sgn):
    """Сечение карниза: низ 2.6 м на Z=4.5, скруглённый верх у свода."""
    x0 = PYLON_X - CORNICE_HALF_W
    x1 = PYLON_X + CORNICE_HALF_W
    edge = VAULT_CZ + math.sqrt(VAULT_R ** 2 - HALL_HW ** 2)
    p = [(x0, CORNICE_LOW), (x1, CORNICE_LOW), (x1, 5.00),
         (x1 - 0.15, 5.42), (x1 - 0.45, CORNICE_TOP),
         (x0 + 0.75, CORNICE_TOP), (HALL_HW, edge),
         (x0, 5.56)]
    if sgn < 0:
        p = [(-x, z) for (x, z) in p]
        p = p[::-1]
    return p


def build_cornice():
    coll = COLL["03_Cornice"]
    for sgn in (-1, 1):
        tag = "R" if sgn > 0 else "L"
        prism_y("Cornice_%s" % tag, cornice_profile(sgn),
                -MURAL_T, CORNICE_Y1, coll, [MAT["stainless"]], False)
        # светодиодная линия на нижней кромке со стороны зала
        x0 = sgn * 3.22
        x1 = sgn * 3.42
        bounds_obj("Cornice_LED_%s" % tag, min(x0, x1), max(x0, x1),
                   0.2, CORNICE_Y1 - 0.2, CORNICE_LOW - 0.014,
                   CORNICE_LOW - 0.004, COLL["08_Lights"], MAT["emit_soft"])



def build_corridor_bands():
    coll = COLL["05_StairZone"]
    for sgn in (-1, 1):
        x = sgn * 3.70
        bounds_obj("Corr_PolishedBand_%s" % ("R" if sgn > 0 else "L"),
                   min(x, x + sgn * 0.04), max(x, x + sgn * 0.04),
                   CORR_Y0, CORR_Y1, CORR_WALL_Z, CORR_WALL_Z + 0.14,
                   coll, MAT["stainless"])
        # белый гипсовый галтель от ленты к своду
        y0 = CORR_Y0
        y1 = STAIR_Y0 + STAIR_TREAD * STAIR_STEPS + LANDING_DEPTH + 0.55
        prof = [(sgn * 3.70, 5.44), (sgn * 3.62, 5.15), (sgn * 3.56, 4.75),
                (sgn * 3.55, 4.30), (sgn * 3.60, 3.90), (sgn * 3.68, 3.62),
                (sgn * 3.70, 3.54)]
        sweep_profile("Corr_Cove_%s" % ("R" if sgn > 0 else "L"), prof,
                      [y0, y1], coll, MAT["vault"], True)


# ============================================================================
#  торцевое панно "Абай"
# ============================================================================


def relief_prism(name, pts, y0, depth, coll, mat, bevel=0.012, smooth=True):
    n = len(pts)
    v = [(x, y0, z) for (x, z) in pts] + [(x, y0 + depth, z) for (x, z) in pts]
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, j + n, i + n))
    f.append(tuple(range(n)))
    f.append(tuple(range(n, 2 * n)))
    ob = mesh_obj(name, v, f, coll, [mat], smooth)
    fix_normals(ob)
    if bevel > 0.0:
        bm = ob.modifiers.new("Bevel", "BEVEL")
        bm.width = bevel
        bm.segments = 2
        bm.limit_method = "ANGLE"
        bm.angle_limit = rad(40)
        bpy.context.view_layer.objects.active = ob
        ob.select_set(True)
        bpy.ops.object.modifier_apply(modifier=bm.name)
        ob.select_set(False)
    return ob


def text_mesh(name, body, size, loc, coll, mat, extrude=0.006, align="CENTER",
              rot=(math.pi / 2, 0, 0), spacing=0.92, linespace=0.9):
    cu = bpy.data.curves.new(name + "_crv", type="FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    cu.align_y = "CENTER"
    cu.extrude = extrude
    cu.space_line = linespace
    cu.space_character = spacing
    ob = bpy.data.objects.new(name, cu)
    coll.objects.link(ob)
    ob.rotation_euler = rot
    ob.location = loc
    ob.data.materials.append(mat)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.convert(target="MESH")
    ob = bpy.context.object
    ob.select_set(False)
    return ob


def add_dome(name, cx, cz, r, coll, mat, seg=18, rings=5):
    """Полусферический купол, выступающий из панно на 0.6 r."""
    v = [(cx, 0.02 + 0.02, cz + r)]
    for j in range(1, rings + 1):
        phi = (math.pi / 2.0) * j / rings
        for i in range(seg):
            th = 2 * math.pi * i / seg
            v.append((cx + r * math.sin(phi) * math.cos(th),
                      0.02 + 0.6 * r * math.sin(phi) * math.sin(th),
                      cz + r * math.cos(phi)))
    f = []
    for i in range(seg):
        f.append((0, 1 + i, 1 + (i + 1) % seg))
    for j in range(rings - 1):
        a = 1 + j * seg
        b = a + seg
        for i in range(seg):
            i2 = (i + 1) % seg
            f.append((a + i, b + i, b + i2, a + i2))
    ob = mesh_obj(name, v, f, coll, [mat], True)
    fix_normals(ob)
    return ob

def build_mural():
    coll = COLL["04_Mural"]
    # стена с аркой
    a = math.acos((MURAL_W / 2) / VAULT_R)
    prof = [(-MURAL_W / 2 - 0.01, 0.0), (MURAL_W / 2 + 0.01, 0.0),
            (MURAL_W / 2 + 0.01, 4.50)]
    prof += arc_pts(0.0, VAULT_CZ, VAULT_R, a, math.pi - a, 48)
    prof += [(-MURAL_W / 2 - 0.01, 4.50)]
    wall = prism_y("Mural_Wall", prof, 0.0, -MURAL_T, coll, [MAT["limestone"]])
    # створки/швы вертикальной фактуры: тонкие полосы на поле
    # цоколь
    bounds_obj("Mural_Plinth", -4.10, 4.10, 0.0, 0.012, 0.0, 0.45, coll, MAT["plinth"])
    bounds_obj("Mural_Band", -4.10, 4.10, 0.0, 0.012, 0.45, 0.78, coll, MAT["marble_beige"])
    fz = bounds_obj("Mural_Frieze", -4.09, 4.09, 0.0, 0.016, 0.78, 1.32, coll, MAT["frieze"])
    me = fz.data
    uv = me.uv_layers.new(name="UVMap")
    for loop in me.loops:
        co = me.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((co.x + 4.09) / 1.15, (co.z - 0.78) / 0.54)
    bounds_obj("Mural_Parapet", -4.10, 4.10, 0.0, 0.014, 1.32, 1.44, coll, MAT["marble_beige"])

    # город: две группы крупных объёмов низкого рельефа
    rng = np.random.default_rng(11)
    city_mat = [MAT["marble_beige"], MAT["white"], MAT["bronze"], MAT["bronze_dark"]]
    for cl, (xa, xb) in ((0, (-4.05, -1.95)), (1, (1.72, 4.05))):
        x = xa
        k = 0
        while x < xb - 0.24:
            w = float(rng.uniform(0.20, 0.42))
            if x + w > xb:
                w = xb - x
            if w < 0.2:
                break
            hgt = float(rng.uniform(0.34, 1.05))
            dep = float(rng.uniform(0.05, 0.16))
            mi = int(rng.integers(0, 10))
            if mi < 6:
                mat = city_mat[0]
            elif mi < 8:
                mat = city_mat[1]
            elif mi < 9:
                mat = city_mat[2]
            else:
                mat = city_mat[3]
            bounds_obj("Mural_City_%d_%02d" % (cl, k), x, x + w, 0.0, dep,
                       1.45, 1.45 + hgt, coll, mat)
            if hgt > 0.60 and rng.random() < 0.55:
                bounds_obj("Mural_CityTop_%d_%02d" % (cl, k), x + w * 0.22,
                           x + w * 0.78, 0.0, dep * 0.7, 1.45 + hgt,
                           1.45 + hgt + 0.14, coll, mat)
            x += w + float(rng.uniform(0.01, 0.035))
            k += 1
    bounds_obj("Mural_CityBase", -4.05, 4.05, 0.0, 0.06, 1.32, 1.46, coll,
               MAT["plinth"])
    bounds_obj("Mural_CityBack", -4.05, -1.95, 0.0, 0.02, 1.46, 1.62, coll,
               MAT["plinth"])
    bounds_obj("Mural_CityBackR", 1.72, 4.05, 0.0, 0.02, 1.46, 1.62, coll,
               MAT["plinth"])
    # купола
    for i, (cx, cz, r) in enumerate(((-2.55, 2.05, 0.16), (-3.35, 1.88, 0.12),
                                     (2.55, 2.02, 0.14))):
        add_dome("Mural_Dome_%d" % i, cx, cz, r, coll, MAT["bronze"])


    # тексты: две колонки стихов
    verse_left = ("Ғылым таппай мақтанба,\nОрын таппай баптанба,\n"
                  "Құмарланып шаттанба,\nОйнап босқа күлуге.\n"
                  "Бес нәрседен қашық бол,\nБес нәрсеге асық бол,\n"
                  "Адам болам десеңіз.\n"
                  "Ойлап қой, ақыл сөзін,\nҰғарсың терең сырын,\n"
                  "Асыл сөзді іздесең,\nАбайды оқы, ерінбе.\n"
                  "Адамзатқа сөз берген\nҒақылы да, ғылымы да.\n"
                  "Талап, еңбек, терең ой,\nҚанағат, рақым ойлап қой.\n"
                  "Көңіліңде сақта, ұлым,\nАдам болам десеңіз.")
    verse_right = ("Талап, еңбек, терең ой,\nҚанағат, рақым ойлап қой,\n"
                   "Бес асыл іс көнсеңіз.\n"
                   "Асыл ой, асыл сөз -\nҒасырдан ғасырға аманат.\n"
                   "Ел іші - алтын бесік,\nЕр іші - алтын қазық.\n"
                   "Асыл сөзді іздесең,\nАбайды оқы, ерінбе.\n"
                   "Ойлап қой, ақыл сөзін,\nҰғарсың терең сырын,\n"
                   "Абайдың қара сөзін.\n"
                   "Адамзатқа сөз берген\nҒақылы да, ғылымы да.\n"
                   "Көңіліңде сақта, ұлым,\nАдам болам десеңіз.\n"
                   "Асыл сөзді іздесең,\nАбайды оқы, ерінбе.")
    text_mesh("Mural_Verse_L", verse_left, 0.133, (-2.52, 0.028, 4.62), coll,
              MAT["engrave"], extrude=0.003, align="CENTER",
              rot=(rad(90), 0, rad(180)), spacing=0.95, linespace=1.03)
    text_mesh("Mural_Verse_R", verse_right, 0.133, (2.52, 0.028, 4.62), coll,
              MAT["engrave"], extrude=0.003, align="CENTER",
              rot=(rad(90), 0, rad(180)), spacing=0.95, linespace=1.03)
    # заголовок под шелыгой
    text_mesh("Mural_Title", "АБАЙ ҚҰНАНБАЙҰЛЫ", 0.185, (0.0, 0.03, 6.86), coll,
              MAT["engrave"], extrude=0.004, align="CENTER", rot=(rad(90), 0, rad(180)),
              spacing=1.0)
    text_mesh("Mural_Title2", "ҰЛЫ АҚЫН - ХАЛҚЫНЫҢ ҰЯТЫ", 0.088,
              (0.0, 0.03, 6.64), coll, MAT["engrave"], extrude=0.003,
              align="CENTER", rot=(rad(90), 0, rad(180)), spacing=1.05)

    # тёмная каменная рамка поля и вертикальные швы панелей
    for sgn in (-1, 1):
        bounds_obj("Mural_FrameSide_%s" % ("R" if sgn > 0 else "L"),
                   sgn * 3.62, sgn * 3.70, 0.0, 0.010, 1.40, 6.30, coll,
                   MAT["plinth"])
    for i, sx in enumerate((-1.62, 1.62)):
        bounds_obj("Mural_Seam_%d" % i, sx - 0.008, sx + 0.008, 0.0, 0.006,
                   1.40, 6.20, coll, MAT["plinth"])
    # фигура Абая
    build_abay_figure()
    # трава/ветви у ног
    build_grass()
    # бронзовые плакетки
    plaques = [(-1.72, 2.62, 0.62, 0.34), (-1.06, 2.48, 0.42, 0.30),
               (-0.52, 2.66, 0.36, 0.26), (0.10, 2.50, 0.46, 0.30),
               (0.66, 2.64, 0.40, 0.26), (1.20, 2.46, 0.52, 0.34),
               (1.70, 2.62, 0.34, 0.28), (-1.44, 2.20, 0.34, 0.24),
               (1.44, 2.22, 0.30, 0.22)]
    k = 0
    for (x, z, w, h) in plaques:
        bounds_obj("Mural_Plaque_%02d" % k, x - w / 2, x + w / 2, 0.0, 0.032,
                   z - h / 2, z + h / 2, coll, MAT["bronze"])
        bounds_obj("Mural_PlaqueIn_%02d" % k, x - w / 2 + 0.035, x + w / 2 - 0.035,
                   0.032, 0.040, z - h / 2 + 0.025, z + h / 2 - 0.025, coll,
                   MAT["bronze_dark"])
        k += 1

    # светящийся контур арки (тонкая полоса по внутреннему краю)
    build_arch_glow()


def build_arch_glow():
    coll = COLL["04_Mural"]
    n = 72
    a0 = math.asin((4.55 - VAULT_CZ) / (VAULT_R - 0.17))
    r_in = VAULT_R - 0.09
    r_out = VAULT_R - 0.21
    v, f = [], []
    for i in range(n + 1):
        a = a0 + (math.pi - 2 * a0) * i / n
        v.append((r_in * math.cos(a), 0.001, VAULT_CZ + r_in * math.sin(a)))
        v.append((r_out * math.cos(a), 0.001, VAULT_CZ + r_out * math.sin(a)))
        v.append((r_in * math.cos(a), 0.016, VAULT_CZ + r_in * math.sin(a)))
        v.append((r_out * math.cos(a), 0.016, VAULT_CZ + r_out * math.sin(a)))
    for i in range(n):
        a = 4 * i
        b = a + 4
        f.append((a + 2, a + 3, b + 3, b + 2))      # фронт
        f.append((a, b, b + 1, a + 1))              # тыл
        f.append((a, a + 2, b + 2, b))              # внутренняя кромка
        f.append((a + 1, b + 1, b + 3, a + 3))      # внешняя кромка
    f.append((0, 1, 3, 2))
    f.append((4 * n, 4 * n + 2, 4 * n + 3, 4 * n + 1))
    ob = mesh_obj("Mural_ArchGlow", v, f, coll, [MAT["emit_glow"]])
    fix_normals(ob)


def build_abay_figure():
    """Бронзовый горельеф Абая: многослойный рельеф по силуэту из r1."""
    coll = COLL["04_Mural"]
    Y = 0.012
    # халат (нижняя часть, широкий подол)
    coat = [(-0.36, 5.66), (-0.52, 5.48), (-0.46, 4.90), (-0.45, 4.45),
            (-0.51, 3.80), (-0.63, 3.20), (-0.66, 2.96), (0.53, 2.96),
            (0.49, 3.22), (0.45, 3.95), (0.42, 4.60), (0.46, 5.15),
            (0.40, 5.55), (0.28, 5.74), (0.02, 5.80), (-0.18, 5.76)]
    relief_prism("Abay_Coat", coat, Y, 0.075, coll, MAT["bronze"], 0.018)
    # плащ, перекинутый через плечо и спадающий слева
    cloak = [(-0.28, 5.80), (-0.50, 5.70), (-0.62, 5.30), (-0.68, 4.62),
             (-0.73, 3.85), (-0.70, 3.02), (-0.40, 3.02), (-0.35, 3.55),
             (-0.30, 4.20), (-0.22, 4.75), (-0.11, 5.12), (0.03, 5.40),
             (0.13, 5.68), (0.05, 5.82)]
    relief_prism("Abay_Cloak", cloak, Y + 0.032, 0.075, coll, MAT["bronze"], 0.022)
    # голова, шея
    head = []
    for i in range(30):
        t = 2 * math.pi * i / 30
        head.append((-0.02 + 0.175 * math.cos(t), 6.13 + 0.25 * math.sin(t)))
    relief_prism("Abay_Head", head, Y + 0.075, 0.155, coll, MAT["bronze"], 0.06)
    neck = [(-0.095, 5.78), (0.075, 5.78), (0.085, 5.98), (-0.10, 5.98)]
    relief_prism("Abay_Neck", neck, Y + 0.045, 0.085, coll, MAT["bronze"], 0.012)
    # лицо и волосы (тонкие накладки для читаемости головы)
    face = [(-0.10, 6.30), (-0.14, 6.20), (-0.13, 6.05), (-0.05, 5.95),
            (0.06, 5.97), (0.11, 6.10), (0.08, 6.24), (0.00, 6.32)]
    relief_prism("Abay_Face", face, Y + 0.185, 0.028, coll, MAT["bronze"], 0.008)
    hair = [(-0.16, 6.32), (-0.20, 6.12), (-0.16, 5.95), (-0.06, 5.90),
            (-0.02, 5.98), (-0.10, 6.10), (-0.07, 6.24), (-0.02, 6.34)]
    relief_prism("Abay_Hair", hair, Y + 0.17, 0.035, coll, MAT["bronze_dark"], 0.012)
    # правая рука (слева на изображении) опущена вдоль плаща
    arm_l = [(-0.42, 5.60), (-0.58, 5.48), (-0.66, 4.98), (-0.68, 4.44),
             (-0.58, 4.20), (-0.49, 4.32), (-0.49, 4.86), (-0.38, 5.36)]
    relief_prism("Abay_ArmLeft", arm_l, Y + 0.062, 0.07, coll, MAT["bronze"], 0.014)
    hand_l = [(-0.67, 4.38), (-0.56, 4.28), (-0.54, 4.10), (-0.62, 4.02),
              (-0.71, 4.18)]
    relief_prism("Abay_HandLeft", hand_l, Y + 0.075, 0.065, coll, MAT["bronze"], 0.012)
    # левая рука согнута к груди
    arm_r = [(0.36, 5.60), (0.50, 5.48), (0.56, 5.08), (0.62, 4.84),
             (0.52, 4.72), (0.42, 4.82), (0.40, 5.18), (0.28, 5.50)]
    relief_prism("Abay_ArmRight", arm_r, Y + 0.058, 0.07, coll, MAT["bronze"], 0.014)
    forearm = [(0.55, 4.96), (0.37, 5.00), (0.19, 5.02), (0.15, 4.88),
               (0.35, 4.82), (0.53, 4.80)]
    relief_prism("Abay_Forearm", forearm, Y + 0.068, 0.06, coll, MAT["bronze"], 0.012)
    hand_r = [(0.20, 5.04), (0.04, 5.04), (0.02, 4.90), (0.18, 4.86)]
    relief_prism("Abay_HandRight", hand_r, Y + 0.072, 0.055, coll, MAT["bronze"], 0.01)
    # книга у груди
    bounds_obj("Abay_Book", -0.03, 0.23, Y + 0.055, Y + 0.125, 4.70, 4.97, coll,
               MAT["bronze_dark"])
    bounds_obj("Abay_BookPage", -0.02, 0.22, Y + 0.125, Y + 0.132, 4.72, 4.95, coll,
               MAT["bronze"])
    # пояс
    bounds_obj("Abay_Belt", -0.47, 0.21, Y + 0.05, Y + 0.10, 4.26, 4.44, coll,
               MAT["bronze_dark"])
    # складки халата
    folds = [(-0.30, -0.24, 3.08, 4.20), (-0.10, -0.04, 3.05, 4.32),
             (0.08, 0.14, 3.04, 4.24), (0.28, 0.34, 3.07, 3.90),
             (0.44, 0.50, 3.12, 3.72)]
    for i, (xa, xb, za, zb) in enumerate(folds):
        relief_prism("Abay_Fold_%d" % i,
                     [(xa, zb), (xb, zb), ((xa + xb) / 2 + 0.02, za)],
                     Y + 0.05, 0.026, coll, MAT["bronze_dark"], 0.006)
    # ноги
    for sgn in (-1, 1):
        relief_prism("Abay_Foot_%s" % ("R" if sgn > 0 else "L"),
                     [(sgn * 0.06, 2.94), (sgn * 0.28, 2.94), (sgn * 0.26, 3.10),
                      (sgn * 0.08, 3.08)], Y + 0.045, 0.06, coll, MAT["bronze"], 0.012)
    # орнаментальные круги на плаще / плече
    for i in range(9):
        t = 2 * math.pi * i / 9
        cx = -0.46 + 0.085 * math.cos(t)
        cz = 5.32 + 0.115 * math.sin(t)
        ring = [(cx + 0.05 * math.cos(2 * math.pi * k / 10),
                 cz + 0.05 * math.sin(2 * math.pi * k / 10)) for k in range(10)]
        relief_prism("Abay_Orn_%d" % i, ring, Y + 0.108, 0.014, coll,
                     MAT["bronze_dark"], 0.004)


def build_grass():
    coll = COLL["04_Mural"]
    rng = np.random.default_rng(23)
    for i in range(8):
        x0 = float(rng.uniform(-2.05, 2.05))
        x1 = x0 + float(rng.uniform(-0.55, 0.55))
        z0 = 2.86
        z1 = 2.55 + float(rng.uniform(-0.06, 0.06))
        depth = 0.018
        w = 0.016
        pts = [(x0 - w, z0), (x0 + w, z0), (x1 + w * 0.4, z1),
               (x1 - w * 0.4, z1)]
        relief_prism("Abay_Grass_%02d" % i, pts, 0.012 + 0.01 * (i % 3), depth,
                     coll, MAT["bronze_dark"], 0.004)
    # листья
    for i in range(6):
        x0 = float(rng.uniform(-1.35, 1.35))
        z0 = 2.62 + float(rng.uniform(0, 0.16))
        ln = float(rng.uniform(0.12, 0.3))
        pts = [(x0, z0), (x0 + ln * 0.4, z0 + 0.055), (x0 + ln, z0 + 0.02),
               (x0 + ln * 0.4, z0 - 0.012)]
        relief_prism("Abay_Leaf_%02d" % i, pts, 0.024, 0.016, coll,
                     MAT["bronze_dark"], 0.004)


# ============================================================================
#  коридор, светильники, лестница
# ============================================================================


def build_corridor():
    coll = COLL["05_StairZone"]
    y0, y1 = CORR_Y0, CORR_Y1
    for sgn in (-1, 1):
        xin = sgn * HALL_HW
        xout = sgn * (HALL_HW + WALL_T)
        lo = min(xin, xout)
        hi = max(xin, xout)
        # тело стены: тот же бежевый мрамор, что на стволах пилонов
        bounds_obj("Corr_Wall_%s" % ("R" if sgn > 0 else "L"), lo, hi,
                   y0, y1, 0.0, CORR_WALL_Z, coll, MAT["pylon"])
        bounds_obj("Corr_WallUpper_%s" % ("R" if sgn > 0 else "L"), lo, hi,
                   y0, y1, CORR_WALL_Z + 0.13, 5.50, coll, MAT["vault"])
        # панели коричневого мрамора в простенках
        for k in range(8):
            py0 = y0 + PILASTER_W + k * PANEL_PITCH
            py1 = min(py0 + PANEL_BROWN_W, y1)
            px0 = xin
            px1 = xin - sgn * 0.02
            bounds_obj("Corr_Panel_%s_%d" % ("R" if sgn > 0 else "L", k),
                       min(px0, px1), max(px0, px1), py0, py1,
                       PANEL_Z0, PANEL_Z1, coll, MAT["capital"])
        # пилястры из того же бежевого мрамора
        for k in range(8):
            cy = CORR_Y0 + PILASTER_W / 2 + k * PANEL_PITCH
            px0 = xin
            px1 = xin - sgn * 0.05
            bounds_obj("Corr_Pilaster_%s_%d" % ("R" if sgn > 0 else "L", k),
                       min(px0, px1), max(px0, px1), cy - PILASTER_W / 2,
                       cy + PILASTER_W / 2, 0.0, CORR_WALL_Z, coll,
                       MAT["pylon"])
            # световые щели
            for j, z in enumerate(SLOT_Z):
                qx0 = xin - sgn * 0.05
                qx1 = xin - sgn * 0.062
                bounds_obj("Corr_Slot_%s_%d_%d" % ("R" if sgn > 0 else "L", k, j),
                           min(qx0, qx1), max(qx0, qx1),
                           cy - SLOT_W / 2, cy + SLOT_W / 2,
                           z - SLOT_H / 2, z + SLOT_H / 2, coll, MAT["emit_warm"])
        # переходный пилон у колоннады
        bounds_obj("Corr_CornerPier_%s" % ("R" if sgn > 0 else "L"),
                   min(sgn * HALL_HW, sgn * (PYLON_X + SHAFT_HALF_THICK)),
                   max(sgn * HALL_HW, sgn * (PYLON_X + SHAFT_HALF_THICK)),
                   CORR_Y0 - 0.35, CORR_Y0 + 0.55, 0.0, 4.90, coll,
                   MAT["pylon"])

    # концевая стена бокового зала у коридора
    # (боковые залы закрыты торцевыми стенами с тоннелями)

    # подвесные светильники
    for i, cy in enumerate(FRAME_Y):
        build_frame(i, cy)
    build_blue_sign()
    build_stairs()


def build_frame(idx, cy):
    coll = COLL["05_StairZone"]
    xw = FRAME_W / 2
    # две длинные шины и торцевые крышки
    for sgn in (-1, 1):
        bounds_obj("Frame_%d_Bar_%s" % (idx, "F" if sgn < 0 else "B"),
                   -xw, xw, cy + sgn * FRAME_D / 2 - 0.06,
                   cy + sgn * FRAME_D / 2 + 0.06, FRAME_Z, FRAME_Z + 0.11,
                   coll, MAT["newsprint"])
    for sgn in (-1, 1):
        bounds_obj("Frame_%d_Cap_%s" % (idx, "L" if sgn < 0 else "R"),
                   sgn * xw - 0.06, sgn * xw + 0.06, cy - FRAME_D / 2,
                   cy + FRAME_D / 2, FRAME_Z - 0.005, FRAME_Z + 0.115, coll,
                   MAT["newsprint"])
    # тёплый рассеиватель снизу
    bounds_obj("Frame_%d_Diffuser" % idx, -xw + 0.06, xw - 0.06,
               cy - FRAME_D / 2 + 0.09, cy + FRAME_D / 2 - 0.09,
               FRAME_Z + 0.004, FRAME_Z + 0.02, coll, MAT["emit_frame"])
    # четыре стальных подвеса
    for sx in (-xw + 0.25, xw - 0.25):
        for sy in (-1, 1):
            yy = cy + sy * 0.32
            ztop = VAULT_CZ + math.sqrt(max(0.01, VAULT_R ** 2 - sx ** 2)) - 0.02
            tube("Frame_%d_Wire_%s_%s" % (idx, int(sx * 10), sy),
                 (sx, yy, FRAME_Z + 0.11), (sx, yy, ztop), 0.004, coll,
                 MAT["steel"], seg=6)


def build_blue_sign():
    coll = COLL["05_StairZone"]
    y = SIGN_Y
    bounds_obj("Sign_Board", -SIGN_W / 2, SIGN_W / 2, y - 0.02, y + 0.02,
               SIGN_Z - SIGN_H / 2, SIGN_Z + SIGN_H / 2, coll, MAT["blue"])
    bounds_obj("Sign_Frame", -SIGN_W / 2 - 0.02, SIGN_W / 2 + 0.02, y - 0.025,
               y + 0.025, SIGN_Z + SIGN_H / 2, SIGN_Z + SIGN_H / 2 + 0.03,
               coll, MAT["steel"])
    text_mesh("Sign_Text_F", "ШЫҒЫС", 0.125, (0.0, y - 0.026, SIGN_Z + 0.055),
              coll, MAT["white"], extrude=0.001, align="CENTER",
              rot=(rad(90), 0, 0))
    text_mesh("Sign_Text_F2", "ВЫХОД", 0.085,
              (0.0, y - 0.026, SIGN_Z - 0.115), coll, MAT["white"], extrude=0.001,
              align="CENTER", rot=(rad(90), 0, 0))
    text_mesh("Sign_Arrow_F", "→", 0.16, (0.96, y - 0.026, SIGN_Z), coll,
              MAT["white"], extrude=0.001, align="CENTER", rot=(rad(90), 0, 0))
    text_mesh("Sign_Text_B", "ШЫҒЫС", 0.125, (0.0, y + 0.026, SIGN_Z + 0.055),
              coll, MAT["white"], extrude=0.001, align="CENTER",
              rot=(rad(90), 0, rad(180)))
    text_mesh("Sign_Text_B2", "ВЫХОД", 0.085,
              (0.0, y + 0.026, SIGN_Z - 0.115), coll, MAT["white"], extrude=0.001,
              align="CENTER", rot=(rad(90), 0, rad(180)))
    text_mesh("Sign_Arrow_B", "→", 0.16, (-0.96, y + 0.026, SIGN_Z), coll,
              MAT["white"], extrude=0.001, align="CENTER", rot=(rad(90), 0, rad(180)))
    # подвесы
    for sx in (-0.9, 0.9):
        tube("Sign_Wire_%d" % int(sx * 10), (sx, y, SIGN_Z + 0.18), (sx, y, 7.0),
             0.004, coll, MAT["steel"], seg=6)


def stair_profile_boxes():
    boxes = []
    for i in range(STAIR_STEPS):
        y0 = STAIR_Y0 + STAIR_TREAD * i
        y1 = y0 + STAIR_TREAD
        z1 = STAIR_RISER * (i + 1)
        boxes.append((y0, y1, z1))
    return boxes


def build_stairs():
    coll = COLL["05_StairZone"]
    hw = STAIR_W / 2
    for i, (y0, y1, z) in enumerate(stair_profile_boxes()):
        ob = bounds_obj("Stair_Step_%02d" % (i + 1), -hw, hw, y0, y1, 0.0, z,
                        coll, MAT["floorgranite"])
        planar_uv(ob, FLOOR_UV)
        bounds_obj("Stair_Nosing_%02d" % (i + 1), -hw, hw, y0, y0 + 0.055,
                   z, z + 0.006, coll, MAT["nosing"])
    y_land = STAIR_Y0 + STAIR_TREAD * STAIR_STEPS
    ob = bounds_obj("Stair_Landing", -hw, hw, y_land, y_land + LANDING_DEPTH, 0.0,
                   LANDING_Z, coll, MAT["floorgranite"])
    planar_uv(ob, FLOOR_UV)
    # перила
    slope = math.atan2(LANDING_Z, STAIR_TREAD * STAIR_STEPS)
    for sx in (-RAIL_X, RAIL_X, -3.58, 3.58):
        rrail = RAIL_R if abs(sx) < 2.0 else 0.032
        p0 = (sx, STAIR_Y0 + 0.10, 0.97)
        p1 = (sx, y_land, LANDING_Z + 0.90)
        tube("Stair_Handrail_%d" % int(sx * 100), p0, p1, rrail, coll,
             MAT["stainless"], seg=12)
        tube("Stair_HandrailTop_%d" % int(sx * 100),
             (sx, y_land, LANDING_Z + 0.90),
             (sx, y_land + 1.2, LANDING_Z + 0.90), rrail, coll, MAT["stainless"],
             seg=12)
        # стойки
        n = 6
        for k in range(n):
            t = (k + 0.5) / n
            yy = STAIR_Y0 + 0.10 + t * (STAIR_TREAD * STAIR_STEPS - 0.15)
            zz = 0.97 + 0.5 * (yy - STAIR_Y0 - 0.10)
            tube("Stair_Post_%d_%d" % (int(sx * 100), k), (sx, yy, zz - 0.72),
                 (sx, yy, zz), 0.016, coll, MAT["stainless"], seg=8)
    # стены лестничной зоны
    for sgn in (-1, 1):
        xin = sgn * HALL_HW
        xout = sgn * (HALL_HW + WALL_T)
        bounds_obj("Stair_Wall_%s" % ("R" if sgn > 0 else "L"),
                   min(xin, xout), max(xin, xout), CORR_Y1,
                   y_land + LANDING_DEPTH + 0.6, 0.0, 5.50, coll, MAT["marble_beige"])
        bounds_obj("Stair_WallPlinth_%s" % ("R" if sgn > 0 else "L"),
                   min(xin, xin - sgn * 0.03), max(xin, xin - sgn * 0.03),
                   CORR_Y1, y_land + LANDING_DEPTH + 0.6, 0.0,
                   LANDING_Z + 2.2, coll, MAT["marble_beige"])
    # торцевая стена с арочным проёмом
    yw = y_land + LANDING_DEPTH
    bounds_obj("Stair_EndWall_L", -HALL_HW, -RECESS_W / 2, yw, yw + 0.5,
               LANDING_Z, 5.60, coll, MAT["marble_beige"])
    bounds_obj("Stair_EndWall_R", RECESS_W / 2, HALL_HW, yw, yw + 0.5,
               LANDING_Z, 5.60, coll, MAT["marble_beige"])
    bounds_obj("Stair_EndWall_Top", -HALL_HW, HALL_HW, yw, yw + 0.5,
               RECESS_TOP, 7.65, coll, MAT["marble_beige"])
    bounds_obj("Stair_EndWall_Bottom", -RECESS_W / 2, RECESS_W / 2, yw, yw + 0.5,
               LANDING_Z, LANDING_Z + 0.02, coll, MAT["marble_beige"])
    # арочный свод проёма (полуцилиндр)
    pts = arc_pts(0.0, LANDING_Z, RECESS_W / 2, 0.0, math.pi, 20)
    # тёмный объём за проёмом
    bounds_obj("Stair_Recess_Floor", -RECESS_W / 2, RECESS_W / 2, yw + 0.4,
               yw + 0.5 + RECESS_DEPTH, LANDING_Z - 0.02, LANDING_Z,
               coll, MAT["black"])
    bounds_obj("Stair_Recess_Back", -RECESS_W / 2 - 0.1, RECESS_W / 2 + 0.1,
               yw + 0.5 + RECESS_DEPTH, yw + 0.6 + RECESS_DEPTH,
               LANDING_Z - 0.1, RECESS_TOP + 0.1, coll, MAT["black"])
    bounds_obj("Stair_Recess_L", -RECESS_W / 2 - 0.1, -RECESS_W / 2, yw + 0.5,
               yw + 0.5 + RECESS_DEPTH, LANDING_Z, RECESS_TOP, coll, MAT["black"])
    bounds_obj("Stair_Recess_R", RECESS_W / 2, RECESS_W / 2 + 0.1, yw + 0.5,
               yw + 0.5 + RECESS_DEPTH, LANDING_Z, RECESS_TOP, coll, MAT["black"])
    bounds_obj("Stair_Recess_Top", -RECESS_W / 2, RECESS_W / 2, yw + 0.5,
               yw + 0.5 + RECESS_DEPTH, RECESS_TOP, RECESS_TOP + 0.1, coll,
               MAT["black"])
    # тёплый свет в глубине проёма
    bounds_obj("Stair_Recess_Glow", -2.4, 2.4, yw + RECESS_DEPTH - 0.2,
               yw + RECESS_DEPTH - 0.14, RECESS_TOP - 0.45, RECESS_TOP - 0.38,
               COLL["08_Lights"], MAT["emit_soft"])
    add_area("L_Recess", (0.0, yw + 2.6, RECESS_TOP - 0.15), (4.0, 4.0),
             (0, 0, 0), 130.0)
    # заполнение углов над полуциркульной аркой
    n = 30
    v, f = [], []
    for i in range(n + 1):
        xx = -RECESS_W / 2 + RECESS_W * i / n
        zz = LANDING_Z + math.sqrt(max(0.0, (RECESS_W / 2) ** 2 - xx ** 2))
        v.append((xx, yw - 0.014, zz))
        v.append((xx, yw - 0.014, RECESS_TOP))
        v.append((xx, yw, zz))
        v.append((xx, yw, RECESS_TOP))
    for i in range(n):
        a = 4 * i
        b = a + 4
        f.append((a, a + 1, b + 1, b))
        f.append((a, b, b + 2, a + 2))
        f.append((a + 2, b + 2, b + 3, a + 3))
    arch = mesh_obj("Stair_Arch_Fill", v, f, coll, [MAT["marble_beige"]])
    fix_normals(arch)
    # видимая арка проёма - тёмное заполнение сверху не нужно: низ уже тёмный
    for sgn in (-1, 1):
        tube("Stair_Arch_%s" % ("R" if sgn > 0 else "L"),
             (sgn * RECESS_W / 2, yw - 0.02, LANDING_Z),
             (sgn * RECESS_W / 2, yw - 0.02, LANDING_Z + 0.02),
             0.02, coll, MAT["stainless"], seg=8)


# ============================================================================
#  пути
# ============================================================================


def build_tracks():
    coll = COLL["06_Tracks"]
    for sgn in (-1, 1):
        x_axis = sgn * TRACK_AXIS
        wall_x = sgn * TRACK_WALL_X
        pit_x0 = sgn * (PLATFORM_W / 2 + 0.12)
        # корыто
        bounds_obj("Track_Bed_%s" % ("R" if sgn > 0 else "L"),
                   min(wall_x, pit_x0), max(wall_x, pit_x0), -0.2,
                   PLATFORM_LEN + 0.2, TRACK_BED_Z - 0.2, TRACK_BED_Z, coll,
                   MAT["trackbed"])
        # торец платформы
        bounds_obj("Platform_Fascia_%s" % ("R" if sgn > 0 else "L"),
                   min(sgn * PLATFORM_W / 2, pit_x0), max(sgn * PLATFORM_W / 2, pit_x0),
                   -0.1, PLATFORM_LEN + 0.1, -1.45, 0.02, coll, MAT["plinth"])
        # шпалы
        v, f = [], []
        y = 0.3
        while y < PLATFORM_LEN - 0.2:
            box_in_mesh(v, f, x_axis - 1.30, x_axis + 1.30, y, y + 0.24,
                        TRACK_BED_Z, TRACK_BED_Z + 0.17)
            y += 0.6
        ob = mesh_obj("Track_Sleepers_%s" % ("R" if sgn > 0 else "L"), v, f, coll,
                      [MAT["sleeper"]])
        fix_normals(ob)
        # рельсы
        for k, off in ((0, -GAUGE / 2), (1, GAUGE / 2)):
            rx = x_axis + off
            prof = [(rx - 0.075, -1.27), (rx + 0.075, -1.27), (rx + 0.075, -1.25),
                    (rx + 0.015, -1.25), (rx + 0.015, -1.15), (rx + 0.036, -1.15),
                    (rx + 0.036, -1.10), (rx - 0.036, -1.10), (rx - 0.036, -1.15),
                    (rx - 0.015, -1.15), (rx - 0.015, -1.25), (rx - 0.075, -1.25)]
            prism_y("Track_Rail_%s_%d" % ("R" if sgn > 0 else "L", k), prof,
                    0.0, PLATFORM_LEN, coll, [MAT["rail"]], False)
        # скрепления
        v, f = [], []
        y = 0.3
        while y < PLATFORM_LEN - 0.2:
            for off in (-GAUGE / 2, GAUGE / 2):
                box_in_mesh(v, f, x_axis + off - 0.16, x_axis + off + 0.16,
                            y, y + 0.12, -1.27, -1.24)
            y += 0.6
        ob = mesh_obj("Track_Fastenings_%s" % ("R" if sgn > 0 else "L"), v, f,
                      coll, [MAT["darkmetal"]])
        fix_normals(ob)
        # контактный рельс с защитным коробом (со стороны стены)
        cx = x_axis + sgn * 1.10
        bounds_obj("Track_ContactRail_%s" % ("R" if sgn > 0 else "L"),
                   min(cx - 0.04, cx + 0.04), max(cx - 0.04, cx + 0.04), 0.5,
                   PLATFORM_LEN - 0.5, -0.80, -0.70, coll, MAT["rail"])
        bounds_obj("Track_ContactCover_%s" % ("R" if sgn > 0 else "L"),
                   min(cx - 0.16, cx + 0.16), max(cx - 0.16, cx + 0.16), 0.5,
                   PLATFORM_LEN - 0.5, -0.66, -0.58, coll, MAT["darkmetal"])
        # таблички с названием
        for i, cy in enumerate((14.0, 40.0, 66.0, 92.0)):
            px = sgn * (TRACK_WALL_X - 0.02)
            bounds_obj("Track_Plate_%s_%d" % ("R" if sgn > 0 else "L", i),
                       min(px, px - sgn * 0.03), max(px, px - sgn * 0.03),
                       cy - 1.5, cy + 1.5, 2.20, 2.55, coll, MAT["white"])
            bounds_obj("Track_Plate_Stripe_%s_%d" % ("R" if sgn > 0 else "L", i),
                       min(px - sgn * 0.03, px - sgn * 0.04),
                       max(px - sgn * 0.03, px - sgn * 0.04), cy - 1.5, cy - 1.1,
                       2.20, 2.55, coll, MAT["bronze_dark"])
            rot = (rad(90), 0, rad(-90 * sgn))
            text_mesh("Track_PlateText_%s_%d" % ("R" if sgn > 0 else "L", i),
                      "АБАЙ", 0.17, (px - sgn * 0.045, cy + 0.15, 2.375), coll,
                      MAT["darkmetal"], extrude=0.001, align="CENTER", rot=rot,
                      spacing=1.0)
        # зелёные сигналы у порталов
        for yy, tag in ((0.6, "Y0"), (PLATFORM_LEN - 0.6, "Y104")):
            for dz in (-0.55, 0.55):
                ob = mesh_obj("Track_Signal_%s_%s_%d" % (
                    "R" if sgn > 0 else "L", tag, int(dz * 10)), [],
                    [], coll, [MAT["emit_green"]])
                me = ob.data
                bm = bmesh.new()
                bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6,
                                          radius=0.05)
                bm.to_mesh(me)
                bm.free()
                ob.location = (x_axis + dz, yy, 2.6)


# ============================================================================
#  свет
# ============================================================================


def add_area(name, loc, size, rot, power, color=(1.0, 0.93, 0.84)):
    d = bpy.data.lights.new(name, type="AREA")
    d.shape = "RECTANGLE"
    d.size = size[0]
    d.size_y = size[1]
    d.energy = power
    d.color = color
    ob = bpy.data.objects.new(name, d)
    COLL["08_Lights"].objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def build_lights():
    # основной свет: полосы над карнизом, светят вверх на свод
    for sgn in (-1, 1):
        add_area("L_Cove_%s" % ("R" if sgn > 0 else "L"),
                 (sgn * 3.45, CORNICE_Y1 / 2, CORNICE_TOP + 0.05),
                 (0.55, CORNICE_Y1), (math.pi, rad(-8 * sgn), 0), 2200.0)
    # коридор
    for sgn in (-1, 1):
        add_area("L_CorrCove_%s" % ("R" if sgn > 0 else "L"),
                 (sgn * 3.30, 112.0, 5.10), (0.45, 16.0),
                 (math.pi, rad(-8 * sgn), 0), 70.0)
    # лестница
    add_area("L_StairFill", (0.0, 121.5, 6.6), (6.0, 6.0),
             (rad(15), 0, 0), 120.0)
    add_area("L_Landing", (0.0, 125.5, 6.8), (5.0, 4.0), (rad(20), 0, 0), 90.0)
    # подсветка панно
    add_area("L_Mural", (0.0, 3.4, 5.9), (5.0, 1.2), (rad(78), 0, 0), 40.0)
    # мягкая заливка у пола в зале, чтобы читались отражения
    for yy in (10.0, 22.0, 34.0, 46.0, 58.0, 70.0, 82.0, 94.0):
        add_area("L_HallFill_%d" % int(yy), (0.0, yy, 5.9), (7.0, 3.2),
                 (0, 0, 0), 150.0)
    # свет в боковых залах
    for sgn in (-1, 1):
        add_area("L_SideHall_%s" % ("R" if sgn > 0 else "L"),
                 (sgn * 8.2, 52.0, 5.5), (3.0, 104.0),
                 (math.pi, rad(14 * sgn), 0), 420.0)
        add_area("L_SideFloor_%s" % ("R" if sgn > 0 else "L"),
                 (sgn * 8.6, 52.0, 1.9), (1.6, 100.0), (0, 0, 0), 90.0)
        add_area("L_TrackBed_%s" % ("R" if sgn > 0 else "L"),
                 (sgn * 9.6, 52.0, 1.2), (2.4, 100.0), (rad(180), 0, 0), 80.0)
        for yy in (24.0, 70.0):
            add_area("L_TrackFill_%s_%d" % ("R" if sgn > 0 else "L", int(yy)),
                     (sgn * 10.2, yy, 4.2), (5.0, 2.0),
                     (rad(180), 0, rad(18 * sgn)), 25.0)


# ============================================================================
#  камеры
# ============================================================================


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def make_camera(name, loc, target, lens, ortho=None):
    cd = bpy.data.cameras.new(name)
    cd.lens = lens
    cd.sensor_fit = "AUTO"
    if ortho is not None:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cd)
    COLL["99_Cameras"].objects.link(ob)
    ob.location = loc
    if ortho is not None:
        ob.rotation_euler = (0, 0, 0)
    else:
        look_at(ob, target)
    return ob


def build_cameras():
    cams = {}
    cams["r1"] = make_camera("cam_r1", (0.0, 12.4, 1.72), (0.0, 0.0, 3.72), 24.0)
    cams["r2"] = make_camera("cam_r2", (0.0, 98.5, 1.65), (0.0, 30.0, 2.55), 24.0)
    cams["r3"] = make_camera("cam_r3", (0.0, 122.2, 3.10), (0.0, 104.0, 3.30), 21.0)
    cams["r4"] = make_camera("cam_r4", (-0.95, 102.6, 1.68), (0.0, 121.0, 3.05), 20.0)
    cams["r5"] = make_camera("cam_r5", (-2.36, 97.6, 1.62), (0.55, 40.0, 2.45), 24.0)
    cams["r6"] = make_camera("cam_r6", (-6.38, 95.4, 1.50), (-6.95, 20.0, 1.95), 24.0)
    cams["plan"] = make_camera("cam_plan", (0.0, 58.5, 60.0), (0, 0, 0), 50.0,
                               ortho=122.0)
    cams["overview"] = make_camera("cam_overview", (5.2, 117.0, 7.4),
                                   (0.0, 34.0, 1.1), 18.0)
    return cams


# ============================================================================
#  рендер
# ============================================================================


def setup_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = ADAPTIVE
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = "OPTIX"
    except Exception:
        sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = MAX_BOUNCES
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 0
    sc.cycles.transparent_max_bounces = 2
    sc.cycles.sample_clamp_indirect = 10.0
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.resolution_x = RES_X
    sc.render.resolution_y = RES_Y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = EXPOSURE
    try:
        sc.view_settings.look = "None"
    except Exception:
        pass
    sc.unit_settings.system = "METRIC"
    sc.unit_settings.scale_length = 1.0
    w = bpy.data.worlds.new("World_Black")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.0, 0.0, 0.0, 1.0)
    bg.inputs[1].default_value = 0.0
    sc.world = w


def setup_gpu():
    log("=== GPU ===")
    prefs = bpy.context.preferences.addons["cycles"].preferences
    ok = False
    enabled = []
    for dev_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = dev_type
            prefs.get_devices()
        except Exception as e:
            log("device type %s failed: %s" % (dev_type, e))
            continue
        enabled = []
        for d in prefs.devices:
            use = (d.type == dev_type)
            d.use = use
            if use:
                enabled.append(d.name)
        if enabled:
            ok = True
            log("device type: %s" % dev_type)
            log("enabled devices: %s" % ", ".join(enabled))
            bpy.context.scene.cycles.device = "GPU"
            break
    if not ok:
        log("WARNING: NVIDIA device not found, CPU fallback")
        bpy.context.scene.cycles.device = "CPU"
        prefs.compute_device_type = "NONE"
    return ok, enabled, prefs.compute_device_type


RENDER_LOG = []


def render_to(path, cam, samples=None, res=None):
    sc = bpy.context.scene
    t0 = time.time()
    sc.camera = cam
    if samples is not None:
        sc.cycles.samples = samples
    if res is not None:
        sc.render.resolution_x = res[0]
        sc.render.resolution_y = res[1]
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    RENDER_LOG.append((os.path.basename(path), sc.render.resolution_x,
                       sc.render.resolution_y, sc.cycles.samples, dt))
    log("render %s: %.1f s" % (os.path.basename(path), dt))


def hide_roof(hide):
    for name in list(bpy.data.objects.keys()):
        if name.startswith("Vault_") or name.startswith("Cornice_") or name == "Shell_Black":
            bpy.data.objects[name].hide_render = hide


def render_plan(cams, samples, res):
    lamp = bpy.data.lights.new("L_PlanSun", type="SUN")
    lamp.energy = 3.0
    ob = bpy.data.objects.new("L_PlanSun", lamp)
    COLL["08_Lights"].objects.link(ob)
    ob.rotation_euler = (0, 0, 0)
    hide_roof(True)
    bpy.context.scene.view_settings.exposure = 1.4
    render_to(os.path.join(RENDER_DIR, "plan.png"), cams["plan"], samples,
              (1200, 1600))
    hide_roof(False)
    bpy.data.objects.remove(ob, do_unlink=True)
    bpy.data.lights.remove(lamp)
    bpy.context.scene.view_settings.exposure = EXPOSURE


def render_overview(cams, samples, res):
    hide_roof(True)
    bpy.context.scene.view_settings.exposure = 0.9
    render_to(os.path.join(RENDER_DIR, "overview.png"), cams["overview"], samples, res)
    hide_roof(False)
    bpy.context.scene.view_settings.exposure = EXPOSURE


# ============================================================================
#  сборка сцены
# ============================================================================


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for img in list(bpy.data.images):
        bpy.data.images.remove(img)


def build_all():
    reset_scene()
    make_colls()
    save_floor_texture()
    save_frieze_texture()
    save_tactile_texture()
    save_material_textures()
    build_materials()
    apply_baked_textures()
    build_lights()
    build_floor()
    build_outer_shell()
    build_vaults(0.0, STAIR_Y0 + STAIR_TREAD * STAIR_STEPS + LANDING_DEPTH)
    build_side_end_walls()
    build_pylons()
    build_cornice()
    build_corridor_bands()
    build_corridor()
    build_mural()
    build_tracks()
    assign_baked_uvs()
    setup_render()
    setup_gpu()
    cams = build_cameras()
    return cams


def save_scene():
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
    size = os.path.getsize(BLEND_PATH) / (1024 * 1024)
    log("saved %s (%.1f MB)" % (BLEND_PATH, size))


def main():
    args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    do_render = "--render" in args
    quick = "--quick" in args
    only = None
    for a in args:
        if a.startswith("--only="):
            only = a.split("=", 1)[1].split(",")
    os.makedirs(RENDER_DIR, exist_ok=True)
    os.makedirs(COMPARE_DIR, exist_ok=True)
    cams = build_all()
    save_scene()
    if do_render:
        ok, enabled, dtype = setup_gpu()
        with open(os.path.join(RENDER_DIR, "gpu_proof.txt"), "w") as f:
            f.write("cycles compute_device_type: %s\n" % dtype)
            f.write("enabled: %s\n" % ", ".join(enabled))
            f.write("nvidia-smi:\n")
        samples = 24 if quick else SAMPLES
        res = (960, 540) if quick else (RES_X, RES_Y)
        names = ["r1", "r2", "r3", "r4", "r5", "r6"]
        if only is not None:
            names = only
        for n in names:
            render_to(os.path.join(RENDER_DIR, "%s_match.png" % n), cams[n],
                      samples, res)
            log("rendered %s" % n)
        if only is None:
            render_plan(cams, samples, res)
            render_overview(cams, samples, res)
        with open(os.path.join(RENDER_DIR, "render_log.txt"), "w") as f:
            f.write("device: %s\n" % dtype)
            f.write("gpu: %s\n" % ", ".join(enabled))
            for (name, rx, ry, sm, dt) in RENDER_LOG:
                f.write("%s  %dx%d  %d spp  %.1f s\n" % (name, rx, ry, sm, dt))
    log("done")


if __name__ == "__main__":
    main()
