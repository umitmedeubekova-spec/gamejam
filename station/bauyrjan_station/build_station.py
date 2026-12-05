# -*- coding: utf-8 -*-
"""
build_station.py - параметрическая модель платформенного зала станции
"Бауыржан Момышулы" Алматинского метрополитена (линия А).

Запуск:
    blender -b --python build_station.py
    blender -b --python build_station.py -- --preview

Единицы: 1 unit = 1 метр, Metric, масштаб объектов применён.
Оси: X вдоль станции, Y поперёк, Z вверх. Пол платформы Z = 0.
"""

import bpy
import bmesh
import math
import os
import random
import sys
import time
import addon_utils
from mathutils import Vector

# ----------------------------------------------------------------------------
# БЛОК КОНСТАНТ
# ----------------------------------------------------------------------------

# Общие размеры зала (источники: Википедия, metroalmaty.kz)
STATION_LENGTH = 108.0
HALL_WIDTH = 20.7
HALL_HALF_WIDTH = HALL_WIDTH / 2.0
HALL_HEIGHT = 5.6

# Платформа (островная)
PLATFORM_EDGE_Y = 6.9
PLATFORM_WIDTH = 13.8
PLATFORM_SLAB_BOTTOM = -1.5
PLATFORM_FASCIA_THICK = 0.05

# Пути
TRACK_GAUGE = 1.52
TRACK_CENTER_Y = 8.55
RAIL_TOP_Z = -1.10
PLATFORM_ABOVE_RAIL = 1.10
TRACK_BED_Z = -1.45
TRACK_TUNNEL_LENGTH = 28.0
TRACK_END_X = 82.0
SLEEPER_STEP = 0.65

# Колонны (13 x 2 = 26)
COLUMN_COUNT_PER_ROW = 13
COLUMN_STEP = 8.0
COLUMN_ROW_Y = 2.85
COLUMN_SIZE_X = 1.8
COLUMN_SIZE_Y = 1.0
COLUMN_HEIGHT = 5.6
COLUMN_SPAN_HALF = 48.0
COLUMN_BASE_HEIGHT = 0.25

# Отделка
TACTILE_WIDTH = 0.6
DARK_STRIP_WIDTH = 0.4

# Потолок
CEILING_GRID_BOTTOM = 5.50
CEILING_GRID_TOP = 5.58
CEILING_SLAB_BOTTOM = 6.20
CEILING_SLAB_TOP = 6.55
GRID_SLAT_SPACING = 0.10
GRID_SLAT_WIDTH = 0.028
GRID_RIB_STEP = 0.60
LED_Z = 5.44
LED_WIDTH = 0.030
LED_LINE_COUNT = 17
LED_SEED = 20220530

# Камеры видеонаблюдения (4 шт.)
CCTV_X = [-40.0, 40.0]
CCTV_ROWS = [-1.0, 1.0]

# Скамьи: 6 шт. на центральной оси, шаг = 18 м
BENCH_COUNT = 6
BENCH_ZONE_HALF_LENGTH = 45.0
BENCH_LENGTH = 1.4
BENCH_DEPTH = 0.7
BENCH_HEIGHT = 0.45

# Экспорт
GLB_NAME = "metrojan_station.glb"

# Процедурные ноды в glTF не переносятся, поэтому на время экспорта
# в Base Color подставляется усреднённый цвет материала
GLTF_BASE_COLORS = {
    "M_Floor_Granite": "#8f8d89",
    "M_Column_Travertine": "#cfc2aa",
    "M_Wall_Pearl": "#9a9d9c",
    "M_Wall_BaseStone": "#5d564e",
    "M_Bench_Wood": "#6e4526",
}

# Выходы
ESCALATOR_OPENING_W = 12.0
ESCALATOR_WIDTH = 1.4
ESCALATOR_COUNT = 3
ESCALATOR_ANGLE = 30.0
ESCALATOR_START_X = 55.0
ESCALATOR_RUN = 9.5
STAIRS_OPENING_W = 8.0
STAIRS_STEP_COUNT = 16
STAIRS_RISE = 0.175
STAIRS_RUN = 0.31

# Надписи
STATION_NAME = "БАУЫРЖАН  МОМЫШҰЛЫ"
STATION_SUBTITLE = "БЕКЕТІ"
DESTINATION_TEXT = "Райымбек батыр"
PORTRAIT_X = [-20.0, 20.0]
PORTRAIT_BOTTOM_Z = 3.82
NAME_TEXT_Z = 3.52
SUBTITLE_Z = 3.19

# Облицовка путевых стен: плитки-параллелограммы со скошенными стыками
WALL_PANEL_BOTTOM = 1.2
WALL_PANEL_HEIGHT = HALL_HEIGHT - WALL_PANEL_BOTTOM
WALL_PANEL_CENTER_Z = WALL_PANEL_BOTTOM + WALL_PANEL_HEIGHT / 2.0
WALL_TILE_SU = 2.4
WALL_TILE_SV = 0.9
WALL_TILE_ANGLE = 30.0
WALL_TILE_OFFSET = 0.5
WALL_TILE_MORTAR = 0.0035
# сдвиг фазы сетки плиток: снят по рендеру материала M_Wall_Pearl
WALL_TILE_PHASE_U = 0.425
WALL_TILE_PHASE_V = 0.665

# Оранжевые плитки: (ряд, столбец) в сетке облицовки, разное для двух стен
ACCENT_TILES = {
    -1.0: [(11, -18), (7, -11), (3, -4), (-1, 3), (-6, 12), (8, -16)],
    1.0: [(-9, 17), (-5, 10), (-2, 4), (1, -1), (6, -13), (10, -19)],
}

# Рендер
RENDER_SAMPLES = 160
PREVIEW_SAMPLES = 24
RES_X = 1920
RES_Y = 1080
PREVIEW_X = 640
PREVIEW_Y = 360

# Камеры: имя, позиция, цель, фокусное расстояние, файл рендера
CAMERA_SPECS = [
    ("cam_stairs_view", (-42.0, 0.0, 2.10), (-55.6, 0.0, 2.40), 22.0,
     "01_cam_stairs_view.png"),
    ("cam_track_view", (36.0, -5.20, 1.90), (6.0, -8.50, 0.30), 24.0,
     "02_cam_track_view.png"),
    ("cam_bench_view", (-13.0, 5.2, 1.60), (24.0, -5.0, 2.00), 23.0,
     "03_cam_bench_view.png"),
    ("cam_center_axis", (-44.0, 0.0, 2.30), (54.0, 0.0, 1.90), 28.0,
     "04_cam_center_axis.png"),
]

FONT_PATH = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
CONDENSED_FONT_PATH = "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf"
MONO_FONT_PATH = "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf"

ARGS = []
if "--" in sys.argv:
    ARGS = sys.argv[sys.argv.index("--") + 1:]

PREVIEW = "--preview" in ARGS
DO_RENDER = "--no-render" not in ARGS

HERE = os.getcwd()
if "__file__" in globals():
    HERE = os.path.dirname(os.path.abspath(__file__))

BLEND_PATH = os.path.join(HERE, "metrojan_station.blend")
GLB_PATH = os.path.join(HERE, GLB_NAME)
RENDER_DIR = os.path.join(HERE, "renders")
PREVIEW_DIR = os.path.join(HERE, "previews")
if PREVIEW:
    OUT_DIR = PREVIEW_DIR
else:
    OUT_DIR = RENDER_DIR

if not os.path.isdir(RENDER_DIR):
    os.makedirs(RENDER_DIR)
if not os.path.isdir(PREVIEW_DIR):
    os.makedirs(PREVIEW_DIR)

COL = {}
MAT = {}
ROOT = None
FONT = None
CONDENSED_FONT = None
MONO_FONT = None


# ----------------------------------------------------------------------------
# Утилиты
# ----------------------------------------------------------------------------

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


def rgb_lin(r, g, b):
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


def new_collection(name):
    c = bpy.data.collections.new(name)
    ROOT.children.link(c)
    return c


def move_to_collection(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)


def add_mesh(name, verts, faces, mat, col, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.update()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return obj


def add_box(name, size, loc, mat, col, bevel=0.0, segments=2):
    sx = size[0] / 2.0
    sy = size[1] / 2.0
    sz = size[2] / 2.0
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx * 2.0, sy * 2.0, sz * 2.0), verts=bm.verts)
    bw = bevel
    min_dim = min(size)
    if bw > min_dim * 0.24:
        bw = min_dim * 0.24
    if bw > 0.0005:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw, offset_type='OFFSET',
                        segments=segments, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.location = loc
    if mat is not None:
        me.materials.append(mat)
    return obj


def add_boxes(name, boxes, mat, col):
    verts = []
    faces = []
    for b in boxes:
        cx = b[0][0]
        cy = b[0][1]
        cz = b[0][2]
        hx = b[1][0] / 2.0
        hy = b[1][1] / 2.0
        hz = b[1][2] / 2.0
        base = len(verts)
        verts.extend([
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
        ])
        faces.extend([
            (base + 0, base + 1, base + 2, base + 3),
            (base + 4, base + 7, base + 6, base + 5),
            (base + 0, base + 4, base + 5, base + 1),
            (base + 1, base + 5, base + 6, base + 2),
            (base + 2, base + 6, base + 7, base + 3),
            (base + 3, base + 7, base + 4, base + 0),
        ])
    return add_mesh(name, verts, faces, mat, col)


def add_cyl(name, radius, depth, loc, rot, mat, col, verts=24, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius,
                                        depth=depth, location=loc, rotation=rot)
    obj = bpy.context.object
    obj.name = name
    move_to_collection(obj, col)
    if mat is not None:
        obj.data.materials.append(mat)
    if smooth:
        for p in obj.data.polygons:
            p.use_smooth = True
    return obj


def add_sphere(name, radius, loc, mat, col, scale=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=10,
                                         radius=radius, location=loc)
    obj = bpy.context.object
    obj.name = name
    if scale is not None:
        obj.scale = scale
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    move_to_collection(obj, col)
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    return obj


def text_rot(facing):
    if facing == "south":
        return (math.pi / 2.0, 0.0, 0.0)
    if facing == "north":
        return (math.pi / 2.0, 0.0, math.pi)
    if facing == "west":
        return (math.pi / 2.0, 0.0, -math.pi / 2.0)
    return (math.pi / 2.0, 0.0, math.pi / 2.0)


def add_text(name, body, size, loc, facing, mat, col, extrude=0.01,
             spacing=1.0, use_font=None):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    if use_font is not None:
        cu.font = use_font
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.space_character = spacing
    cu.extrude = extrude
    cu.resolution_u = 3
    obj = bpy.data.objects.new(name, cu)
    col.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = text_rot(facing)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.view_layer.objects.active
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


def add_shape(name, points, extrude, loc, facing, mat, col):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '2D'
    cu.fill_mode = 'BOTH'
    cu.extrude = extrude
    sp = cu.splines.new('POLY')
    sp.points.add(len(points) - 1)
    for i in range(len(points)):
        p = points[i]
        sp.points[i].co = (p[0], p[1], 0.0, 1.0)
    sp.use_cyclic_u = True
    obj = bpy.data.objects.new(name, cu)
    col.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = text_rot(facing)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.view_layer.objects.active
    if mat is not None:
        obj.data.materials.append(mat)
    return obj


# ----------------------------------------------------------------------------
# Материалы
# ----------------------------------------------------------------------------

def base_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (380, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, bsdf


def simple_mat(name, color, rough, metal=0.0, coat=0.0):
    m, nt, b = base_material(name)
    b.inputs["Base Color"].default_value = color
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    if coat > 0.0:
        b.inputs["Coat Roughness"].default_value = 0.06
    return m


def emission_mat(name, color, strength):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = color
    em.inputs["Strength"].default_value = strength
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return m


def obj_coords(nt, scale=(1.0, 1.0, 1.0), rot=(0.0, 0.0, 0.0)):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-1100, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-900, 0)
    mp.inputs["Scale"].default_value = scale
    mp.inputs["Rotation"].default_value = rot
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def make_granite():
    m, nt, b = base_material("M_Floor_Granite")
    b.inputs["Base Color"].default_value = hex_lin("#8f8d89")
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["Specular IOR Level"].default_value = 0.6
    vec = obj_coords(nt, scale=(1.25, 1.25, 1.25))

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-650, 260)
    noise.inputs["Scale"].default_value = 140.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(vec, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-450, 260)
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = hex_lin("#6f6c67")
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = hex_lin("#a9a6a1")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-220, 180)
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 0.45
    mix.inputs["Color1"].default_value = hex_lin("#8f8d89")
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color2"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-650, -280)
    brick.offset = 0.0
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.006
    brick.inputs["Mortar Smooth"].default_value = 0.15
    brick.inputs["Bias"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    nt.links.new(vec, brick.inputs["Vector"])

    jointmix = nt.nodes.new("ShaderNodeMixRGB")
    jointmix.location = (40, 160)
    jointmix.blend_type = 'MIX'
    jointmix.inputs["Color2"].default_value = hex_lin("#4a4844")
    nt.links.new(brick.outputs["Fac"], jointmix.inputs["Fac"])
    nt.links.new(mix.outputs["Color"], jointmix.inputs["Color1"])
    nt.links.new(jointmix.outputs["Color"], b.inputs["Base Color"])

    rmath = nt.nodes.new("ShaderNodeMath")
    rmath.location = (40, -80)
    rmath.operation = 'MULTIPLY_ADD'
    rmath.inputs[1].default_value = 0.30
    rmath.inputs[2].default_value = 0.07
    nt.links.new(brick.outputs["Fac"], rmath.inputs[0])
    nt.links.new(rmath.outputs["Value"], b.inputs["Roughness"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (200, -260)
    bump.inputs["Strength"].default_value = 0.28
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_travertine():
    m, nt, b = base_material("M_Column_Travertine")
    # базовый цвет для экспорта glTF, в Cycles он перекрыт нодами
    b.inputs["Base Color"].default_value = hex_lin("#cfc2aa")
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Specular IOR Level"].default_value = 0.32
    vec = obj_coords(nt)

    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-700, 250)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'Z'
    wave.inputs["Scale"].default_value = 1.8
    wave.inputs["Distortion"].default_value = 1.2
    wave.inputs["Detail"].default_value = 1.0
    wave.inputs["Detail Scale"].default_value = 0.5
    nt.links.new(vec, wave.inputs["Vector"])

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-700, 0)
    noise.inputs["Scale"].default_value = 9.0
    noise.inputs["Detail"].default_value = 6.0
    noise.inputs["Roughness"].default_value = 0.55
    nt.links.new(vec, noise.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-470, 250)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = hex_lin("#c9bca4")
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = hex_lin("#d8ccb6")
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])

    mixer = nt.nodes.new("ShaderNodeMixRGB")
    mixer.location = (-250, 220)
    mixer.blend_type = 'MULTIPLY'
    mixer.inputs["Fac"].default_value = 0.25
    nt.links.new(ramp.outputs["Color"], mixer.inputs["Color1"])
    nt.links.new(ramp.outputs["Color"], mixer.inputs["Color2"])

    rand = nt.nodes.new("ShaderNodeObjectInfo")
    rand.location = (-700, -260)
    rramp = nt.nodes.new("ShaderNodeValToRGB")
    rramp.location = (-470, -260)
    rramp.color_ramp.elements[0].position = 0.0
    rramp.color_ramp.elements[0].color = hex_lin("#c8b99e")
    rramp.color_ramp.elements[1].position = 1.0
    rramp.color_ramp.elements[1].color = hex_lin("#ded1b8")
    nt.links.new(rand.outputs["Random"], rramp.inputs["Fac"])
    rmix = nt.nodes.new("ShaderNodeMixRGB")
    rmix.location = (0, 200)
    rmix.blend_type = 'MULTIPLY'
    rmix.inputs["Fac"].default_value = 0.18
    nt.links.new(mixer.outputs["Color"], rmix.inputs["Color1"])
    nt.links.new(rramp.outputs["Color"], rmix.inputs["Color2"])

    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    sep.location = (-700, -500)
    nt.links.new(vec, sep.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.location = (-520, -500)
    mul.operation = 'MULTIPLY'
    mul.inputs[1].default_value = 1.1
    nt.links.new(sep.outputs["Z"], mul.inputs[0])
    frac = nt.nodes.new("ShaderNodeMath")
    frac.location = (-360, -500)
    frac.operation = 'FRACT'
    nt.links.new(mul.outputs["Value"], frac.inputs[0])
    seam = nt.nodes.new("ShaderNodeMath")
    seam.location = (-200, -500)
    seam.operation = 'LESS_THAN'
    seam.inputs[1].default_value = 0.009
    nt.links.new(frac.outputs["Value"], seam.inputs[0])

    seamix = nt.nodes.new("ShaderNodeMixRGB")
    seamix.location = (180, 220)
    seamix.inputs["Color2"].default_value = hex_lin("#a89a82")
    nt.links.new(seam.outputs["Value"], seamix.inputs["Fac"])
    nt.links.new(rmix.outputs["Color"], seamix.inputs["Color1"])
    nt.links.new(seamix.outputs["Color"], b.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (340, -200)
    bump.inputs["Strength"].default_value = 0.07
    bump.inputs["Distance"].default_value = 0.0010
    nt.links.new(seam.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_pearl_wall():
    m, nt, b = base_material("M_Wall_Pearl")
    b.inputs["Base Color"].default_value = hex_lin("#9a9d9c")
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Specular IOR Level"].default_value = 0.35
    vec = obj_coords(nt, scale=(1.0 / WALL_TILE_SU, 1.0 / WALL_TILE_SU, 1.0 / WALL_TILE_SV),
                     rot=(math.pi / 2.0, 0.0, math.radians(WALL_TILE_ANGLE)))

    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-650, 260)
    noise.inputs["Scale"].default_value = 11.0
    noise.inputs["Detail"].default_value = 4.0
    nt.links.new(vec, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-450, 260)
    ramp.color_ramp.elements[0].color = hex_lin("#858988")
    ramp.color_ramp.elements[1].color = hex_lin("#aeb1af")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-650, -240)
    brick.offset = WALL_TILE_OFFSET
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = WALL_TILE_MORTAR
    brick.inputs["Mortar Smooth"].default_value = 0.25
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    nt.links.new(vec, brick.inputs["Vector"])

    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-220, 200)
    mix.inputs["Color2"].default_value = hex_lin("#6f7372")
    nt.links.new(brick.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -260)
    bump.inputs["Strength"].default_value = 0.22
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_base_stone():
    m, nt, b = base_material("M_Wall_BaseStone")
    b.inputs["Base Color"].default_value = hex_lin("#5d564e")
    b.inputs["Roughness"].default_value = 0.42
    vec = obj_coords(nt, scale=(1.0 / 1.2, 1.0, 1.0 / 0.6),
                     rot=(math.pi / 2.0, 0.0, 0.0))
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-650, 220)
    noise.inputs["Scale"].default_value = 30.0
    noise.inputs["Detail"].default_value = 5.0
    nt.links.new(vec, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-440, 220)
    ramp.color_ramp.elements[0].color = hex_lin("#49433c")
    ramp.color_ramp.elements[1].color = hex_lin("#6d665e")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])

    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-650, -220)
    brick.offset = 0.5
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.003
    nt.links.new(vec, brick.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-180, 180)
    mix.inputs["Color2"].default_value = hex_lin("#2e2b27")
    nt.links.new(brick.outputs["Fac"], mix.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])

    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -220)
    bump.inputs["Strength"].default_value = 0.3
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_tactile():
    m, nt, b = base_material("M_Floor_Tactile")
    b.inputs["Base Color"].default_value = hex_lin("#d9ad22")
    b.inputs["Roughness"].default_value = 0.45
    vec = obj_coords(nt, scale=(20.0, 20.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-650, 160)
    vor.inputs["Scale"].default_value = 1.0
    vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(vec, vor.inputs["Vector"])
    dot = nt.nodes.new("ShaderNodeMath")
    dot.location = (-420, 160)
    dot.operation = 'LESS_THAN'
    dot.inputs[1].default_value = 0.22
    nt.links.new(vor.outputs["Distance"], dot.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-180, 0)
    bump.inputs["Strength"].default_value = 0.7
    bump.inputs["Distance"].default_value = 0.004
    nt.links.new(dot.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_wood():
    m, nt, b = base_material("M_Bench_Wood")
    b.inputs["Base Color"].default_value = hex_lin("#6e4526")
    b.inputs["Roughness"].default_value = 0.34
    vec = obj_coords(nt)
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-650, 160)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'X'
    wave.inputs["Scale"].default_value = 14.0
    wave.inputs["Distortion"].default_value = 5.0
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(vec, wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-420, 160)
    ramp.color_ramp.elements[0].color = hex_lin("#59341c")
    ramp.color_ramp.elements[1].color = hex_lin("#9d6e42")
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def create_materials():
    MAT["granite"] = make_granite()
    MAT["travertine"] = make_travertine()
    MAT["pearl"] = make_pearl_wall()
    MAT["base_stone"] = make_base_stone()
    MAT["tactile"] = make_tactile()
    MAT["wood"] = make_wood()

    MAT["dark_strip"] = simple_mat("M_Floor_DarkStrip", hex_lin("#3a3a3c"), 0.35)
    MAT["fascia"] = simple_mat("M_Platform_Fascia", hex_lin("#4a4946"), 0.40)
    MAT["column_base"] = simple_mat("M_Column_Base", hex_lin("#1b1a19"), 0.35, 0.4)
    MAT["orange"] = simple_mat("M_Wall_Orange", rgb_lin(0.90, 0.25, 0.08), 0.35)
    MAT["grid"] = simple_mat("M_Ceiling_Grid", hex_lin("#41444a"), 0.50, 0.35)
    MAT["slab"] = simple_mat("M_Ceiling_Slab", hex_lin("#151719"), 0.75)
    MAT["concrete"] = simple_mat("M_Concrete_Dark", hex_lin("#4b4c4d"), 0.78)
    MAT["concrete_light"] = simple_mat("M_Concrete_Light", hex_lin("#8f8e8a"), 0.72)
    MAT["steel"] = simple_mat("M_Steel", hex_lin("#aeb2b5"), 0.22, 1.0)
    MAT["steel_dark"] = simple_mat("M_Steel_Dark", hex_lin("#45484b"), 0.38, 0.8)
    MAT["brass"] = simple_mat("M_Brass", hex_lin("#e0b771"), 0.30, 0.40)
    brass_bsdf = MAT["brass"].node_tree.nodes["Principled BSDF"]
    brass_bsdf.inputs["Emission Color"].default_value = hex_lin("#a4711f")
    brass_bsdf.inputs["Emission Strength"].default_value = 2.0
    MAT["balustrade_glass"] = simple_mat("M_Balustrade_Glass", hex_lin("#9aa3a7"), 0.06, 0.0, 0.3)
    MAT["balustrade_glass"].node_tree.nodes["Principled BSDF"].inputs["Transmission Weight"].default_value = 0.55
    MAT["map_bg"] = simple_mat("M_Map_Bg", hex_lin("#0e1a2b"), 0.28, 0.0, 0.25)
    MAT["black"] = simple_mat("M_Black", hex_lin("#151618"), 0.55, 0.2)
    MAT["bench_stone"] = simple_mat("M_Bench_Stone", hex_lin("#3e3d44"), 0.45)
    MAT["portrait"] = simple_mat("M_Portrait", hex_lin("#17141c"), 0.62)
    MAT["rail"] = simple_mat("M_Rail", hex_lin("#8b8f92"), 0.30, 0.95)
    MAT["sleeper"] = simple_mat("M_Sleeper", hex_lin("#7b7872"), 0.75)
    MAT["escalator_step"] = simple_mat("M_Escalator_Step", hex_lin("#707578"), 0.32, 0.9)
    MAT["tunnel"] = simple_mat("M_Tunnel", hex_lin("#3d3e40"), 0.82)
    MAT["sign_white"] = simple_mat("M_Sign_White", hex_lin("#f2f1ec"), 0.25)
    MAT["display_black"] = simple_mat("M_Display_Black", hex_lin("#08090a"), 0.28, 0.0, 0.25)
    MAT["camera_housing"] = simple_mat("M_Camera_Housing", hex_lin("#232426"), 0.42)

    MAT["led"] = emission_mat("M_LED_White", (1.0, 0.97, 0.92, 1.0), 22.0)
    MAT["sign_green"] = emission_mat("M_Sign_Green", (0.02, 0.55, 0.18, 1.0), 4.0)
    MAT["sign_red"] = emission_mat("M_Sign_Red", (0.85, 0.03, 0.02, 1.0), 5.0)
    MAT["display_white"] = emission_mat("M_Display_White", (0.85, 0.93, 1.0, 1.0), 4.5)
    MAT["display_cyan"] = emission_mat("M_Display_Cyan", (0.25, 0.75, 1.0, 1.0), 4.5)
    MAT["tunnel_light"] = emission_mat("M_Tunnel_Light", (0.72, 0.82, 1.0, 1.0), 6.0)
    MAT["exit_white"] = emission_mat("M_Exit_White", (0.95, 0.98, 1.0, 1.0), 3.0)


def setup_scene():
    global ROOT, FONT, CONDENSED_FONT, MONO_FONT
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = 'METERS'

    ROOT = bpy.data.collections.new("Metrojan_Station")
    sc.collection.children.link(ROOT)
    names = ["Structure", "Columns", "Ceiling", "Lighting", "Walls", "Floor",
             "Tracks", "Furniture", "Signs", "Cameras"]
    for n in names:
        COL[n] = new_collection(n)

    world = bpy.data.worlds.new("World_Station")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.012, 0.014, 0.018, 1.0)
    bg.inputs["Strength"].default_value = 0.35
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if os.path.exists(FONT_PATH):
        FONT = bpy.data.fonts.load(FONT_PATH)
    if os.path.exists(CONDENSED_FONT_PATH):
        CONDENSED_FONT = bpy.data.fonts.load(CONDENSED_FONT_PATH)
    if os.path.exists(MONO_FONT_PATH):
        MONO_FONT = bpy.data.fonts.load(MONO_FONT_PATH)
    create_materials()


# ----------------------------------------------------------------------------
# Архитектура
# ----------------------------------------------------------------------------

def add_end_wall_span(x_center, y0, y1, z0, z1, name):
    sx = 0.5
    sy = y1 - y0
    sz = z1 - z0
    return add_box(name, (sx, sy, sz),
                   (x_center, (y0 + y1) / 2.0, (z0 + z1) / 2.0),
                   MAT["pearl"], COL["Structure"])


def build_end_wall(x_side, is_east):
    xc = x_side * (STATION_LENGTH / 2.0 + 0.25)
    tag = "East"
    if is_east == False:
        tag = "West"
    if is_east:
        # нижняя часть между путевыми порталами
        add_end_wall_span(xc, -6.5, 6.5, -1.5, 0.0, "EndWall_%s_Base" % tag)
        # простенки по бокам эскалаторного проема
        add_end_wall_span(xc, -6.5, -6.0, 0.0, 3.4, "EndWall_%s_PierN" % tag)
        add_end_wall_span(xc, 6.0, 6.5, 0.0, 3.4, "EndWall_%s_PierS" % tag)
        # над путевыми порталами, по бокам проема
        add_end_wall_span(xc, -HALL_HALF_WIDTH, -6.0, 3.4, 3.6, "EndWall_%s_LintelN1" % tag)
        add_end_wall_span(xc, 6.0, HALL_HALF_WIDTH, 3.4, 3.6, "EndWall_%s_LintelS1" % tag)
        # верхняя часть
        add_end_wall_span(xc, -HALL_HALF_WIDTH, HALL_HALF_WIDTH, 3.6, HALL_HEIGHT,
                          "EndWall_%s_Upper" % tag)
    else:
        add_end_wall_span(xc, -6.5, 6.5, -1.5, 0.0, "EndWall_%s_Base" % tag)
        add_end_wall_span(xc, -6.5, -4.0, 0.0, 3.2, "EndWall_%s_PierN" % tag)
        add_end_wall_span(xc, 4.0, 6.5, 0.0, 3.2, "EndWall_%s_PierS" % tag)
        add_end_wall_span(xc, -6.5, 6.5, 3.2, 3.4, "EndWall_%s_Lintel" % tag)
        add_end_wall_span(xc, -HALL_HALF_WIDTH, HALL_HALF_WIDTH, 3.4, HALL_HEIGHT,
                          "EndWall_%s_Upper" % tag)

    # обрамление проемов
    fx = x_side * (STATION_LENGTH / 2.0 - 0.02)
    if is_east:
        ow = ESCALATOR_OPENING_W / 2.0
        oh = 3.6
        add_box("PortalFrame_%s_Top" % tag, (0.10, ow * 2.0 + 0.24, 0.12),
                (fx, 0.0, oh + 0.06), MAT["steel_dark"], COL["Structure"])
        add_box("PortalFrame_%s_N" % tag, (0.10, 0.12, oh),
                (fx, -ow - 0.06, oh / 2.0), MAT["steel_dark"], COL["Structure"])
        add_box("PortalFrame_%s_S" % tag, (0.10, 0.12, oh),
                (fx, ow + 0.06, oh / 2.0), MAT["steel_dark"], COL["Structure"])
    else:
        ow = STAIRS_OPENING_W / 2.0
        oh = 3.2
        add_box("PortalFrame_%s_Top" % tag, (0.10, ow * 2.0 + 0.24, 0.12),
                (fx, 0.0, oh + 0.06), MAT["steel_dark"], COL["Structure"])
        add_box("PortalFrame_%s_N" % tag, (0.10, 0.12, oh),
                (fx, -ow - 0.06, oh / 2.0), MAT["steel_dark"], COL["Structure"])
        add_box("PortalFrame_%s_S" % tag, (0.10, 0.12, oh),
                (fx, ow + 0.06, oh / 2.0), MAT["steel_dark"], COL["Structure"])

    # обрамление путевых порталов
    for s in (-1.0, 1.0):
        add_box("TrackPortal_%s_%s_Top" % (tag, str(int(s))),
                (0.10, 4.0, 0.10), (fx, s * 8.425, 3.40),
                MAT["steel_dark"], COL["Structure"])
        add_box("TrackPortal_%s_%s_Inner" % (tag, str(int(s))),
                (0.10, 0.10, 4.9), (fx, s * 6.45, 0.95),
                MAT["steel_dark"], COL["Structure"])
        add_box("TrackPortal_%s_%s_Outer" % (tag, str(int(s))),
                (0.10, 0.10, 4.9), (fx, s * HALL_HALF_WIDTH, 0.95),
                MAT["steel_dark"], COL["Structure"])


def build_structure():
    add_box("Platform_Slab", (STATION_LENGTH, PLATFORM_WIDTH, 1.44),
            (0.0, 0.0, PLATFORM_SLAB_BOTTOM + 0.72),
            MAT["concrete"], COL["Structure"])

    add_box("Platform_Fascia_N", (STATION_LENGTH, PLATFORM_FASCIA_THICK, 1.5),
            (0.0, -PLATFORM_EDGE_Y - PLATFORM_FASCIA_THICK / 2.0, -0.75),
            MAT["fascia"], COL["Structure"], bevel=0.008)
    add_box("Platform_Fascia_S", (STATION_LENGTH, PLATFORM_FASCIA_THICK, 1.5),
            (0.0, PLATFORM_EDGE_Y + PLATFORM_FASCIA_THICK / 2.0, -0.75),
            MAT["fascia"], COL["Structure"], bevel=0.008)

    add_box("Ceiling_Slab", (STATION_LENGTH, HALL_WIDTH,
                             CEILING_SLAB_TOP - CEILING_SLAB_BOTTOM),
            (0.0, 0.0, (CEILING_SLAB_BOTTOM + CEILING_SLAB_TOP) / 2.0),
            MAT["slab"], COL["Structure"])

    build_end_wall(1.0, True)
    build_end_wall(-1.0, False)


def build_floor():
    add_box("Floor_Granite", (STATION_LENGTH, PLATFORM_WIDTH - 2.0 * (TACTILE_WIDTH + DARK_STRIP_WIDTH), 0.06),
            (0.0, 0.0, -0.03), MAT["granite"], COL["Floor"])

    for s in (-1.0, 1.0):
        y_tact = s * (PLATFORM_EDGE_Y - TACTILE_WIDTH / 2.0)
        add_box("Floor_Tactile_%s" % str(int(s)), (STATION_LENGTH, TACTILE_WIDTH, 0.03),
                (0.0, y_tact, -0.011), MAT["tactile"], COL["Floor"])
        y_dark = s * (PLATFORM_EDGE_Y - TACTILE_WIDTH - DARK_STRIP_WIDTH / 2.0)
        add_box("Floor_DarkStrip_%s" % str(int(s)), (STATION_LENGTH, DARK_STRIP_WIDTH, 0.03),
                (0.0, y_dark, -0.014), MAT["dark_strip"], COL["Floor"])

    # деформационные швы по краям платформы
    add_box("Floor_EdgeTrim_N", (STATION_LENGTH, 0.02, 0.008),
            (0.0, -PLATFORM_EDGE_Y + 0.01, 0.004), MAT["steel"], COL["Floor"])
    add_box("Floor_EdgeTrim_S", (STATION_LENGTH, 0.02, 0.008),
            (0.0, PLATFORM_EDGE_Y - 0.01, 0.004), MAT["steel"], COL["Floor"])


def build_side_wall(side):
    y_in = side * HALL_HALF_WIDTH
    y_center = side * (HALL_HALF_WIDTH + 0.2)
    s = str(int(side))

    add_box("Wall_%s_Lower" % s, (STATION_LENGTH, 0.4, 1.5),
            (0.0, y_center, -0.75), MAT["concrete"], COL["Walls"])
    add_box("Wall_%s_BaseStone" % s, (STATION_LENGTH, 0.4, 1.22),
            (0.0, side * (HALL_HALF_WIDTH + 0.19), 0.61),
            MAT["base_stone"], COL["Walls"])
    add_box("Wall_%s_Panels" % s, (STATION_LENGTH, 0.4, WALL_PANEL_HEIGHT),
            (0.0, y_center, WALL_PANEL_CENTER_Z),
            MAT["pearl"], COL["Walls"])
    add_box("Wall_%s_Cornice" % s, (STATION_LENGTH, 0.44, 0.10),
            (0.0, side * (HALL_HALF_WIDTH + 0.18), HALL_HEIGHT - 0.05),
            MAT["steel_dark"], COL["Walls"], bevel=0.006)

    # тонкий металлический профиль на стыке цоколя и панелей
    add_box("Wall_%s_ShadowGap" % s, (STATION_LENGTH, 0.025, 0.035),
            (0.0, y_in - side * 0.012, 1.205), MAT["steel_dark"], COL["Walls"])

    # вентиляционные решетки в нижней части стены
    grille_boxes = []
    gx = -48.0
    while gx <= 48.0:
        cx = gx
        cy = y_in - side * 0.012
        grille_boxes.append(((cx, cy, 0.56), (0.60, 0.02, 0.28)))
        for k in range(5):
            gz = 0.455 + k * 0.052
            grille_boxes.append(((cx, cy - side * 0.006, gz), (0.54, 0.018, 0.016)))
        gx = gx + 12.0
    add_boxes("Wall_%s_VentGrilles" % s, grille_boxes, MAT["black"], COL["Walls"])

    # оранжевые плитки: окрашенные плитки той же облицовки, заподлицо со стеной
    build_wall_accent_tiles(side)


def wall_tile_matrix():
    # та же матрица, что в Mapping материала M_Wall_Pearl: масштаб, затем наклон
    ang = math.radians(WALL_TILE_ANGLE)
    a = math.cos(ang) / WALL_TILE_SU
    b = math.sin(ang) / WALL_TILE_SV
    c = math.sin(ang) / WALL_TILE_SU
    d = -math.cos(ang) / WALL_TILE_SV
    return (a, b, c, d)


def wall_tile_cell(row, col):
    # четыре угла плитки (ряд, столбец) в координатах стены: (x, z от центра панелей)
    a, b, c, d = wall_tile_matrix()
    det = a * d - b * c
    shift = WALL_TILE_PHASE_U + WALL_TILE_OFFSET * ((row + 1) % 2)
    inset = WALL_TILE_MORTAR / 2.0
    u0 = col + shift + inset
    u1 = col + shift + 1.0 - inset
    v0 = WALL_TILE_PHASE_V - row - 1.0 + inset
    v1 = WALL_TILE_PHASE_V - row - inset
    uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
    corners = []
    for p in uv:
        x = (d * p[0] - b * p[1]) / det
        z = (-c * p[0] + a * p[1]) / det
        corners.append((x, z))
    return corners


def build_wall_accent_tiles(side):
    s = str(int(side))
    y = side * (HALL_HALF_WIDTH - 0.001)
    verts = []
    faces = []
    for cell in ACCENT_TILES[side]:
        corners = wall_tile_cell(cell[0], cell[1])
        base = len(verts)
        for p in corners:
            verts.append((p[0], y, p[1] + WALL_PANEL_CENTER_Z))
        faces.append((base, base + 1, base + 2, base + 3))

    obj = add_mesh("Wall_%s_OrangeTiles" % s, verts, faces, MAT["orange"],
                   COL["Walls"])

    # нормали в сторону зала
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    flip = []
    for f in bm.faces:
        if f.normal.y * side > 0.0:
            flip.append(f)
    if len(flip) > 0:
        bmesh.ops.reverse_faces(bm, faces=flip)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def build_walls():
    build_side_wall(-1.0)
    build_side_wall(1.0)


# ----------------------------------------------------------------------------
# Колонны
# ----------------------------------------------------------------------------

def bm_cube(bm, size, center):
    ret = bmesh.ops.create_cube(bm, size=1.0)
    verts = ret["verts"]
    bmesh.ops.scale(bm, vec=size, verts=verts)
    bmesh.ops.translate(bm, vec=center, verts=verts)


def build_columns():
    bm = bmesh.new()
    clad_h = COLUMN_HEIGHT - COLUMN_BASE_HEIGHT
    bm_cube(bm, (COLUMN_SIZE_X, COLUMN_SIZE_Y, clad_h),
            (0.0, 0.0, COLUMN_BASE_HEIGHT + clad_h / 2.0))
    bm_cube(bm, (COLUMN_SIZE_X + 0.02, COLUMN_SIZE_Y + 0.02, COLUMN_BASE_HEIGHT),
            (0.0, 0.0, COLUMN_BASE_HEIGHT / 2.0))
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=0.008, offset_type='OFFSET',
                    segments=2, profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new("Column_Cladding_Mesh")
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT["travertine"])
    me.materials.append(MAT["column_base"])
    for p in me.polygons:
        z = 0.0
        for vi in p.vertices:
            z = z + me.vertices[vi].co.z
        z = z / len(p.vertices)
        if z < COLUMN_BASE_HEIGHT - 0.01:
            p.material_index = 1

    for i in range(COLUMN_COUNT_PER_ROW):
        x = -COLUMN_SPAN_HALF + i * COLUMN_STEP
        for s in (-1.0, 1.0):
            row = "N"
            if s > 0:
                row = "S"
            name = "Column_%s%02d" % (row, i + 1)
            obj = bpy.data.objects.new(name, me)
            COL["Columns"].objects.link(obj)
            obj.location = (x, s * COLUMN_ROW_Y, 0.0)

            if i % 2 == 0:
                build_column_accessories(x, s * COLUMN_ROW_Y, i + 1, row)


def build_column_accessories(x, y, num, row):
    panel_x = x - COLUMN_SIZE_X / 2.0 - 0.014
    panel_name = "Sign_Info_%s%02d" % (row, num)

    add_box(panel_name + "_Frame", (0.012, 0.60, 1.04),
            (panel_x - 0.006, y, 1.80), MAT["steel_dark"], COL["Signs"], bevel=0.004)
    add_box(panel_name, (0.02, 0.55, 1.00),
            (panel_x - 0.018, y, 1.80), MAT["map_bg"], COL["Signs"], bevel=0.004)

    tx = panel_x - 0.032
    add_box(panel_name + "_Line", (0.008, 0.024, 0.62),
            (tx, y - 0.12, 1.80), MAT["sign_red"], COL["Signs"])
    dots = []
    for k in range(9):
        z = 1.55 + k * 0.062
        dots.append(((tx - 0.003, y - 0.12, z), (0.008, 0.034, 0.034)))
    add_boxes(panel_name + "_Dots", dots, MAT["sign_white"], COL["Signs"])
    add_text(panel_name + "_Title", "АЛМАТЫ", 0.080,
             (tx - 0.004, y, 2.17), "west", MAT["display_white"], COL["Signs"],
             extrude=0.001, spacing=0.9)

    # зеленый знак выхода
    ex = panel_x - 0.016
    add_box("Sign_Exit_Frame_%s%02d" % (row, num), (0.012, 0.27, 0.27),
            (ex - 0.004, y + 0.33, 1.58), MAT["sign_white"], COL["Signs"], bevel=0.004)
    add_box("Sign_Exit_%s%02d" % (row, num), (0.018, 0.25, 0.25),
            (ex - 0.01, y + 0.33, 1.58), MAT["sign_green"], COL["Signs"], bevel=0.004)
    add_box("Sign_Exit_Arrow_%s%02d" % (row, num), (0.008, 0.13, 0.025),
            (ex - 0.022, y + 0.33, 1.58), MAT["exit_white"], COL["Signs"])
    add_box("Sign_Exit_Head_%s%02d" % (row, num), (0.008, 0.025, 0.09),
            (ex - 0.022, y + 0.385, 1.58), MAT["exit_white"], COL["Signs"])



def build_cctv_cameras():
    idx = 1
    for x in CCTV_X:
        for s in CCTV_ROWS:
            row = "N"
            if s > 0:
                row = "S"
            tag = "CCTV_%02d_%s" % (idx, row)
            px = x - COLUMN_SIZE_X / 2.0 - 0.014
            add_box(tag + "_Bracket", (0.14, 0.06, 0.05),
                    (px - 0.06, s * COLUMN_ROW_Y - 0.30, 2.65),
                    MAT["steel_dark"], COL["Cameras"])
            add_cyl(tag + "_Body", 0.055, 0.10,
                    (px - 0.15, s * COLUMN_ROW_Y - 0.30, 2.62),
                    (0.0, math.pi / 2.0, 0.0),
                    MAT["camera_housing"], COL["Cameras"], verts=16)
            add_sphere(tag + "_Dome", 0.078,
                       (px - 0.18, s * COLUMN_ROW_Y - 0.30, 2.59),
                       MAT["camera_housing"], COL["Cameras"])
            idx = idx + 1


# ----------------------------------------------------------------------------
# Потолок и световые линии
# ----------------------------------------------------------------------------

def build_ceiling():
    boxes = []
    y = -HALL_HALF_WIDTH + 0.15
    while y <= HALL_HALF_WIDTH - 0.15:
        boxes.append(((0.0, y, (CEILING_GRID_BOTTOM + CEILING_GRID_TOP) / 2.0),
                      (STATION_LENGTH, GRID_SLAT_WIDTH,
                       CEILING_GRID_TOP - CEILING_GRID_BOTTOM)))
        y = y + GRID_SLAT_SPACING

    x = -STATION_LENGTH / 2.0 + 0.30
    while x <= STATION_LENGTH / 2.0 - 0.30:
        boxes.append(((x, 0.0, CEILING_GRID_BOTTOM + 0.018),
                      (0.040, HALL_WIDTH - 0.3, 0.036)))
        x = x + GRID_RIB_STEP

    add_boxes("Ceiling_Grid", boxes, MAT["grid"], COL["Ceiling"])

    add_box("Ceiling_PerimeterN", (STATION_LENGTH, 0.16, CEILING_SLAB_BOTTOM - HALL_HEIGHT),
            (0.0, -HALL_HALF_WIDTH + 0.10,
             (CEILING_SLAB_BOTTOM + HALL_HEIGHT) / 2.0), MAT["slab"], COL["Ceiling"])
    add_box("Ceiling_PerimeterS", (STATION_LENGTH, 0.16, CEILING_SLAB_BOTTOM - HALL_HEIGHT),
            (0.0, HALL_HALF_WIDTH - 0.10,
             (CEILING_SLAB_BOTTOM + HALL_HEIGHT) / 2.0), MAT["slab"], COL["Ceiling"])
    add_box("Ceiling_PerimeterW", (0.16, HALL_WIDTH, CEILING_SLAB_BOTTOM - HALL_HEIGHT),
            (-STATION_LENGTH / 2.0 + 0.10, 0.0,
             (CEILING_SLAB_BOTTOM + HALL_HEIGHT) / 2.0), MAT["slab"], COL["Ceiling"])
    add_box("Ceiling_PerimeterE", (0.16, HALL_WIDTH, CEILING_SLAB_BOTTOM - HALL_HEIGHT),
            (STATION_LENGTH / 2.0 - 0.10, 0.0,
             (CEILING_SLAB_BOTTOM + HALL_HEIGHT) / 2.0), MAT["slab"], COL["Ceiling"])

    hangers = []
    x = -52.0
    while x <= 52.0:
        for y in (-9.4, -5.6, 5.6, 9.4):
            hangers.append(((x, y, (CEILING_GRID_TOP + CEILING_SLAB_BOTTOM) / 2.0),
                            (0.018, 0.018, CEILING_SLAB_BOTTOM - CEILING_GRID_TOP)))
        x = x + 4.0
    add_boxes("Ceiling_Hangers", hangers, MAT["steel_dark"], COL["Ceiling"])


def build_led_lines():
    rng = random.Random(LED_SEED)
    verts = []
    faces = []
    count = 0
    while count < LED_LINE_COUNT:
        x = rng.uniform(-50.0, 38.0)
        y = rng.uniform(-9.0, 9.0)
        total = rng.uniform(18.0, 45.0)
        angle = math.radians(rng.uniform(4.0, 24.0))
        sign = 1.0
        if rng.random() < 0.5:
            sign = -1.0
        remaining = total
        points = [(x, y)]
        ok = True
        while remaining > 0.2:
            step = rng.uniform(8.0, 17.0)
            if step > remaining:
                step = remaining
            dx = step
            dy = math.tan(angle) * step * sign
            if y + dy > 9.6:
                sign = -1.0
                dy = math.tan(angle) * step * sign
            if y + dy < -9.6:
                sign = 1.0
                dy = math.tan(angle) * step * sign
            x = x + dx
            y = y + dy
            if x > 52.0:
                x = 52.0
                points.append((x, y))
                ok = False
                break
            points.append((x, y))
            remaining = remaining - step
            angle = math.radians(rng.uniform(4.0, 24.0))
            if rng.random() < 0.5:
                sign = -sign
        if ok == False:
            continue
        if len(points) < 2:
            continue
        for k in range(len(points) - 1):
            p0 = points[k]
            p1 = points[k + 1]
            dx = p1[0] - p0[0]
            dy = p1[1] - p0[1]
            ln = math.sqrt(dx * dx + dy * dy)
            if ln < 0.05:
                continue
            nx = -dy / ln * LED_WIDTH / 2.0
            ny = dx / ln * LED_WIDTH / 2.0
            base = len(verts)
            verts.extend([
                (p0[0] - nx, p0[1] - ny, LED_Z),
                (p0[0] + nx, p0[1] + ny, LED_Z),
                (p1[0] + nx, p1[1] + ny, LED_Z),
                (p1[0] - nx, p1[1] - ny, LED_Z),
            ])
            faces.append((base + 0, base + 1, base + 2, base + 3))
        count = count + 1

    obj = add_mesh("LED_Strips", verts, faces, MAT["led"], COL["Lighting"])
    # тонкие торцевые заглушки не нужны, полосы лежат в плоскости потолка
    return obj


# ----------------------------------------------------------------------------
# Пути
# ----------------------------------------------------------------------------

def build_tracks():
    for s in (-1.0, 1.0):
        tag = str(int(s))
        add_box("TrackBed_%s" % tag, (TRACK_END_X * 2.0, 4.4, 0.10),
                (0.0, s * TRACK_CENTER_Y, -1.50),
                MAT["concrete_light"], COL["Tracks"])

    sleeper_boxes = []
    x = -TRACK_END_X + 0.4
    while x <= TRACK_END_X - 0.4:
        for s in (-1.0, 1.0):
            sleeper_boxes.append(((x, s * TRACK_CENTER_Y, -1.40),
                                  (0.24, 2.60, 0.16)))
        x = x + SLEEPER_STEP
    add_boxes("Tracks_Sleepers", sleeper_boxes, MAT["sleeper"], COL["Tracks"])

    rail_boxes = []
    for s in (-1.0, 1.0):
        for g in (-1.0, 1.0):
            y = s * TRACK_CENTER_Y + g * TRACK_GAUGE / 2.0
            rail_boxes.append(((0.0, y, -1.31), (TRACK_END_X * 2.0, 0.16, 0.02)))
            rail_boxes.append(((0.0, y, -1.235), (TRACK_END_X * 2.0, 0.024, 0.13)))
            rail_boxes.append(((0.0, y, -1.135), (TRACK_END_X * 2.0, 0.072, 0.07)))
    add_boxes("Tracks_Rails", rail_boxes, MAT["rail"], COL["Tracks"])

    contact = []
    insulators = []
    for s in (-1.0, 1.0):
        y = s * (TRACK_CENTER_Y + 1.12)
        contact.append(((0.0, y, -0.62), (TRACK_END_X * 2.0, 0.09, 0.12)))
        x = -TRACK_END_X + 2.0
        while x <= TRACK_END_X - 2.0:
            insulators.append(((x, y, -0.77), (0.16, 0.10, 0.14)))
            x = x + 3.0
    add_boxes("Tracks_ContactRail", contact, MAT["steel_dark"], COL["Tracks"])
    add_boxes("Tracks_ContactInsulators", insulators, MAT["sign_white"], COL["Tracks"])

    trays = []
    for s in (-1.0, 1.0):
        y = s * (HALL_HALF_WIDTH - 0.28)
        trays.append(((0.0, y, 0.55), (STATION_LENGTH, 0.26, 0.10)))
        trays.append(((0.0, y, 0.95), (STATION_LENGTH, 0.26, 0.10)))
        x = -52.0
        while x <= 52.0:
            trays.append(((x, y + s * 0.02, 0.75), (0.05, 0.16, 0.36)))
            x = x + 3.0
    add_boxes("Tracks_CableTrays", trays, MAT["steel_dark"], COL["Tracks"])


# ----------------------------------------------------------------------------
# Мебель
# ----------------------------------------------------------------------------

def bench_step():
    return 2.0 * BENCH_ZONE_HALF_LENGTH / (BENCH_COUNT - 1)


def bench_x(index):
    # равномерно по длине зала: -45, -27, -9, +9, +27, +45
    return -BENCH_ZONE_HALF_LENGTH + bench_step() * index


def build_bench_mesh():
    name = "Bench_01"
    parts = []
    parts.append(add_box(name + "_Base",
                         (BENCH_LENGTH - 0.05, BENCH_DEPTH - 0.02, 0.40),
                         (0.0, 0.0, 0.20), MAT["bench_stone"],
                         COL["Furniture"], bevel=0.012))
    for k in range(6):
        y = -0.25 + k * 0.10
        parts.append(add_box(name + "_Slat_%d" % (k + 1),
                             (BENCH_LENGTH, 0.088, 0.05),
                             (0.0, y, 0.425), MAT["wood"],
                             COL["Furniture"], bevel=0.004))
    for s in (-1.0, 1.0):
        for ox in (-0.42, 0.0, 0.42):
            d = add_box(name + "_Ornament_%s_%d" % (str(int(s)), int(ox * 100)),
                        (0.16, 0.014, 0.16),
                        (ox, s * 0.342, 0.165),
                        MAT["brass"], COL["Furniture"], bevel=0.002)
            d.rotation_euler[1] = math.radians(45.0)
            parts.append(d)

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts:
        p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]
    bpy.ops.object.join()
    obj = bpy.context.view_layer.objects.active
    obj.name = name
    obj.data.name = "Bench_Mesh"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.select_all(action='DESELECT')
    return obj


def build_benches():
    template = build_bench_mesh()
    for i in range(BENCH_COUNT):
        x = bench_x(i)
        if i == 0:
            bench = template
        else:
            bench = template.copy()
            bench.data = template.data
            COL["Furniture"].objects.link(bench)
        bench.name = "Bench_%02d" % (i + 1)
        bench.location = (x, 0.0, 0.0)


# ----------------------------------------------------------------------------
# Надписи и портреты
# ----------------------------------------------------------------------------

def build_portrait_points():
    pts = [
        (-0.62, 0.00), (-0.63, 0.12), (-0.58, 0.28), (-0.48, 0.42),
        (-0.36, 0.52), (-0.31, 0.62), (-0.31, 0.74), (-0.35, 0.79),
        (-0.36, 0.84), (-0.30, 0.87), (-0.24, 0.91), (-0.27, 0.96),
        (-0.21, 1.00), (-0.24, 1.04), (-0.19, 1.08), (-0.23, 1.14),
        (-0.22, 1.22), (-0.24, 1.32), (-0.22, 1.42), (-0.16, 1.50),
        (-0.06, 1.56), (0.08, 1.59), (0.22, 1.56), (0.32, 1.47),
        (0.38, 1.34), (0.41, 1.20), (0.39, 1.06), (0.34, 0.94),
        (0.35, 0.82), (0.42, 0.72), (0.55, 0.60), (0.64, 0.44),
        (0.69, 0.24), (0.70, 0.00),
    ]
    return pts


def build_wall_art():
    pts = build_portrait_points()
    for wx in PORTRAIT_X:
        for side in (-1.0, 1.0):
            if side < 0:
                facing = "north"
            else:
                facing = "south"
            wy = side * (HALL_HALF_WIDTH - 0.012)
            tag = "N"
            if side > 0:
                tag = "S"
            base = "WallArt_%s_%d" % (tag, int(wx))

            add_shape(base + "_Portrait", pts, 0.008,
                      (wx, wy, PORTRAIT_BOTTOM_Z), facing,
                      MAT["portrait"], COL["Signs"])

            add_text(base + "_Name", STATION_NAME, 0.764,
                     (wx, wy - side * 0.012, NAME_TEXT_Z), facing,
                     MAT["brass"], COL["Signs"], extrude=0.015,
                     spacing=0.92, use_font=CONDENSED_FONT)
            add_text(base + "_Subtitle", STATION_SUBTITLE, 0.393,
                     (wx, wy - side * 0.012, SUBTITLE_Z), facing,
                     MAT["brass"], COL["Signs"], extrude=0.012,
                     spacing=1.10, use_font=CONDENSED_FONT)

            # рама вокруг портрета
            fy = wy - side * 0.012
            add_box(base + "_FrameL", (0.06, 0.02, 1.70), (wx - 0.73, fy, 4.63),
                    MAT["brass"], COL["Signs"], bevel=0.004)
            add_box(base + "_FrameR", (0.06, 0.02, 1.70), (wx + 0.73, fy, 4.63),
                    MAT["brass"], COL["Signs"], bevel=0.004)
            add_box(base + "_FrameT", (1.52, 0.02, 0.06), (wx, fy, 5.45),
                    MAT["brass"], COL["Signs"], bevel=0.004)
            add_box(base + "_FrameB", (1.52, 0.02, 0.06), (wx, fy, 3.79),
                    MAT["brass"], COL["Signs"], bevel=0.004)


    # надпись на торцевой стене над эскалаторами
    add_text("WallArt_End_Name", STATION_NAME, 0.873,
             (STATION_LENGTH / 2.0 - 0.02, 0.0, 4.62), "west",
             MAT["brass"], COL["Signs"], extrude=0.015,
             spacing=0.94, use_font=CONDENSED_FONT)
    add_text("WallArt_End_Subtitle", STATION_SUBTITLE, 0.414,
             (STATION_LENGTH / 2.0 - 0.02, 0.0, 4.08), "west",
             MAT["brass"], COL["Signs"], extrude=0.012,
             spacing=1.10, use_font=CONDENSED_FONT)

    add_text("WallArt_Stairs_Name", STATION_NAME, 0.873,
             (-STATION_LENGTH / 2.0 + 0.02, 0.0, 4.62), "east",
             MAT["brass"], COL["Signs"], extrude=0.015,
             spacing=0.92, use_font=CONDENSED_FONT)
    add_text("WallArt_Stairs_Subtitle", STATION_SUBTITLE, 0.414,
             (-STATION_LENGTH / 2.0 + 0.02, 0.0, 4.08), "east",
             MAT["brass"], COL["Signs"], extrude=0.012,
             spacing=1.10, use_font=CONDENSED_FONT)


# ----------------------------------------------------------------------------
# Табло времени
# ----------------------------------------------------------------------------

def build_displays():
    xs = [-48.0, -24.0, 0.0, 24.0, 48.0]
    for x in xs:
        for s in (-1.0, 1.0):
            y = s * (PLATFORM_EDGE_Y - 1.55)
            tag = "%d_%s" % (int(x), str(int(s)))
            add_box("Display_%s_Body" % tag, (0.085, 1.32, 0.52),
                    (x, y, 3.78), MAT["display_black"], COL["Signs"], bevel=0.012)
            add_box("Display_%s_Frame" % tag, (0.060, 1.38, 0.58),
                    (x, y, 3.78), MAT["steel_dark"], COL["Signs"], bevel=0.008)
            for hy in (-0.48, 0.48):
                add_box("Display_%s_Hanger_%s" % (tag, str(int(hy * 10))),
                        (0.022, 0.022, 1.50),
                        (x, y + hy, 4.78), MAT["steel_dark"], COL["Signs"])

            text_x1 = x + 0.050
            text_x2 = x - 0.050
            add_text("Display_%s_TimeE" % tag, "17:54:01", 0.240,
                     (text_x1, y, 3.86), "east", MAT["display_white"],
                     COL["Signs"], extrude=0.001, spacing=0.9, use_font=MONO_FONT)
            add_text("Display_%s_CountE" % tag, "05:37", 0.130,
                     (text_x1, y, 3.65), "east", MAT["display_cyan"],
                     COL["Signs"], extrude=0.001, spacing=0.9, use_font=MONO_FONT)
            add_text("Display_%s_TimeW" % tag, "17:54:01", 0.240,
                     (text_x2, y, 3.86), "west", MAT["display_white"],
                     COL["Signs"], extrude=0.001, spacing=0.9, use_font=MONO_FONT)
            add_text("Display_%s_CountW" % tag, "05:37", 0.130,
                     (text_x2, y, 3.65), "west", MAT["display_cyan"],
                     COL["Signs"], extrude=0.001, spacing=0.9, use_font=MONO_FONT)


# ----------------------------------------------------------------------------
# Выходы: эскалаторы и лестница
# ----------------------------------------------------------------------------

def add_sloped_panel(name, x0, yc, z0, run, rise, height, thickness, mat, col):
    y0 = yc - thickness / 2.0
    y1 = yc + thickness / 2.0
    verts = [
        (x0, y0, z0), (x0 + run, y0, z0 + rise),
        (x0 + run, y0, z0 + rise + height), (x0, y0, z0 + height),
        (x0, y1, z0), (x0 + run, y1, z0 + rise),
        (x0 + run, y1, z0 + rise + height), (x0, y1, z0 + height),
    ]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
             (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    return add_mesh(name, verts, faces, mat, col)


def build_escalators():
    angle = math.radians(ESCALATOR_ANGLE)
    run = ESCALATOR_RUN
    rise = run * math.tan(angle)
    x0 = ESCALATOR_START_X
    step_n = 28

    for u in range(ESCALATOR_COUNT):
        yc = (u - 1) * 2.4
        name = "Escalator_%02d" % (u + 1)

        stringer = add_box(name + "_Stringer", (run + 0.9, 1.38, 0.32),
                           (x0 + run / 2.0, yc, rise / 2.0 - 0.05),
                           MAT["steel_dark"], COL["Structure"], bevel=0.02)
        stringer.rotation_euler[1] = -angle

        for i in range(step_n):
            step_run = run / step_n
            step_rise = rise / step_n
            cx = x0 + (i + 0.5) * step_run
            ztop = (i + 1) * step_rise
            add_box(name + "_Tread_%02d" % (i + 1), (step_run + 0.03, 1.0, 0.06),
                    (cx, yc, ztop - 0.03), MAT["escalator_step"], COL["Structure"])
            add_box(name + "_Riser_%02d" % (i + 1), (0.035, 1.0, step_rise),
                    (x0 + i * step_run, yc, ztop - step_rise / 2.0),
                    MAT["escalator_step"], COL["Structure"])

        for sy in (-1.0, 1.0):
            yy = yc + sy * 0.69
            add_sloped_panel(name + "_Skirt_" + str(int(sy)), x0, yy, 0.02,
                             run, rise, 0.24, 0.06, MAT["steel"], COL["Structure"])
            add_sloped_panel(name + "_Glass_" + str(int(sy)), x0, yy, 0.26,
                             run, rise, 0.92, 0.035, MAT["balustrade_glass"], COL["Structure"])
            rail_len = math.sqrt(run * run + rise * rise) + 0.5
            rail = add_cyl(name + "_Handrail_" + str(int(sy)), 0.045, rail_len,
                           (x0 + run / 2.0, yy, rise / 2.0 + 1.20),
                           (0.0, math.pi / 2.0 - angle, 0.0),
                           MAT["black"], COL["Structure"], verts=16)
            add_cyl(name + "_NewelLow_" + str(int(sy)), 0.05, 1.15,
                    (x0 - 0.15, yy, 0.58), (0.0, 0.0, 0.0),
                    MAT["steel"], COL["Structure"], verts=16)
            add_cyl(name + "_NewelHigh_" + str(int(sy)), 0.05, 1.15,
                    (x0 + run + 0.15, yy, rise + 0.58), (0.0, 0.0, 0.0),
                    MAT["steel"], COL["Structure"], verts=16)

    # шахта эскалаторов
    add_box("EscalatorShaft_WallN", (13.0, 0.4, 8.4),
            (60.5, -6.2, 4.2), MAT["pearl"], COL["Structure"])
    add_box("EscalatorShaft_WallS", (13.0, 0.4, 8.4),
            (60.5, 6.2, 4.2), MAT["pearl"], COL["Structure"])
    add_box("EscalatorShaft_Back", (0.4, 12.8, 8.4),
            (67.2, 0.0, 4.2), MAT["pearl"], COL["Structure"])
    add_box("EscalatorShaft_Ceiling", (13.6, 12.8, 0.25),
            (60.6, 0.0, 8.45), MAT["concrete"], COL["Structure"])
    add_box("EscalatorShaft_Floor", (13.6, 12.4, 0.20),
            (60.6, 0.0, -0.04), MAT["concrete"], COL["Structure"])
    add_box("EscalatorShaft_Landing", (2.4, 12.0, 0.16),
            (65.6, 0.0, rise + 0.05), MAT["granite"], COL["Structure"])

    # низкие парапеты по бокам банка эскалаторов
    for sy in (-1.0, 1.0):
        add_box("Escalator_Parapet_" + str(int(sy)), (12.6, 0.35, 1.10),
                (60.4, sy * 4.65, 0.55), MAT["pearl"], COL["Structure"], bevel=0.01)
        add_box("Escalator_ParapetCap_" + str(int(sy)), (12.7, 0.42, 0.06),
                (60.4, sy * 4.65, 1.13), MAT["steel"], COL["Structure"])

    if "shaft_light" not in MAT:
        MAT["shaft_light"] = emission_mat("M_Shaft_Light", (0.93, 0.96, 1.0, 1.0), 4.5)
    add_box("EscalatorShaft_LightPanel", (8.0, 9.0, 0.04),
            (60.8, 0.0, 8.30), MAT["shaft_light"], COL["Lighting"])
    add_box("EscalatorShaft_StripN", (11.0, 0.08, 0.03),
            (60.2, -5.95, 3.60), MAT["tunnel_light"], COL["Lighting"])
    add_box("EscalatorShaft_StripS", (11.0, 0.08, 0.03),
            (60.2, 5.95, 3.60), MAT["tunnel_light"], COL["Lighting"])


def build_stairs():
    run_seg = STAIRS_RUN
    rise_seg = STAIRS_RISE
    total_rise = STAIRS_STEP_COUNT * rise_seg
    total_run = STAIRS_STEP_COUNT * run_seg
    x0 = -STATION_LENGTH / 2.0
    width = STAIRS_OPENING_W - 0.4

    for i in range(STAIRS_STEP_COUNT):
        top_z = (i + 1) * rise_seg
        cx = x0 - (i + 0.5) * run_seg
        add_box("Stairs_Step_%02d" % (i + 1), (run_seg + 0.02, width, top_z),
                (cx, 0.0, top_z / 2.0), MAT["concrete_light"], COL["Structure"])
        add_box("Stairs_Nosing_%02d" % (i + 1), (0.04, width, 0.02),
                (x0 - i * run_seg - 0.01, 0.0, top_z + 0.01),
                MAT["steel"], COL["Structure"])

    add_box("Stairs_Landing", (4.2, width + 0.2, 0.20),
            (-60.3, 0.0, total_rise + 0.02), MAT["concrete_light"], COL["Structure"])

    # шахта лестницы
    add_box("StairsShaft_WallN", (10.8, 0.4, 4.8),
            (-59.0, -4.2, 2.4), MAT["pearl"], COL["Structure"])
    add_box("StairsShaft_WallS", (10.8, 0.4, 4.8),
            (-59.0, 4.2, 2.4), MAT["pearl"], COL["Structure"])
    add_box("StairsShaft_Back", (0.4, 8.8, 4.8),
            (-64.2, 0.0, 2.4), MAT["pearl"], COL["Structure"])
    add_box("StairsShaft_Ceiling", (10.8, 8.8, 0.25),
            (-59.0, 0.0, 4.85), MAT["concrete"], COL["Structure"])
    add_box("StairsShaft_Floor", (10.8, 8.8, 0.15),
            (-59.0, 0.0, -0.08), MAT["concrete"], COL["Structure"])
    add_box("StairsShaft_LightPanel", (3.0, 6.0, 0.03),
            (-61.5, 0.0, 4.72), MAT["shaft_light"], COL["Lighting"])

    # ограждения из нержавеющих труб
    a = math.atan2(total_rise, total_run)
    rail_len = math.sqrt(total_run * total_run + total_rise * total_rise) + 0.4
    for ry in (-3.3, 0.0, 3.3):
        add_cyl("Stairs_Handrail_%s" % str(int(ry * 10)), 0.025, rail_len,
                (x0 - total_run / 2.0, ry, total_rise / 2.0 + 1.05),
                (0.0, -(math.pi / 2.0 - a), 0.0),
                MAT["steel"], COL["Structure"], verts=12)
        for k in range(6):
            f = k / 5.0
            px = x0 - f * total_run
            pz = f * total_rise + 1.05
            add_cyl("Stairs_Post_%s_%d" % (str(int(ry * 10)), k + 1), 0.022, 0.98,
                    (px, ry, pz - 0.49), (0.0, 0.0, 0.0),
                    MAT["steel"], COL["Structure"], verts=12)


# ----------------------------------------------------------------------------
# Тоннели
# ----------------------------------------------------------------------------

def build_tunnels():
    for ex in (-1.0, 1.0):
        x_start = ex * 54.4
        x_end = ex * TRACK_END_X
        xc = (x_start + x_end) / 2.0
        length = abs(x_end - x_start)
        for ty in (-1.0, 1.0):
            yc = ty * TRACK_CENTER_Y
            tag = "%s_%s" % (str(int(ex)), str(int(ty)))
            add_box("Tunnel_%s_WallInner" % tag, (length, 0.30, 4.9),
                    (xc, yc + 2.10, 0.95), MAT["tunnel"], COL["Structure"])
            add_box("Tunnel_%s_WallOuter" % tag, (length, 0.30, 4.9),
                    (xc, yc - 2.10, 0.95), MAT["tunnel"], COL["Structure"])
            add_box("Tunnel_%s_Ceiling" % tag, (length, 4.50, 0.30),
                    (xc, yc, 3.55), MAT["tunnel"], COL["Structure"])
            add_box("Tunnel_%s_Floor" % tag, (length, 4.50, 0.20),
                    (xc, yc, -1.60), MAT["tunnel"], COL["Structure"])
            add_box("Tunnel_%s_Back" % tag, (0.30, 4.50, 5.2),
                    (x_end, yc, 0.95), MAT["tunnel"], COL["Structure"])
            add_box("Tunnel_%s_LightStrip" % tag, (length - 5.0, 0.09, 0.03),
                    (xc, yc, 3.37), MAT["tunnel_light"], COL["Lighting"])

            # сигнальный огонь в тоннеле
            add_box("Tunnel_%s_Signal" % tag, (0.12, 0.18, 0.18),
                    (ex * 58.0, yc - 1.90, 0.15), MAT["sign_red"], COL["Tracks"])


# ----------------------------------------------------------------------------
# Освещение
# ----------------------------------------------------------------------------

def add_area_light(name, loc, sx, sy, energy, color, rot=(0.0, 0.0, 0.0)):
    data = bpy.data.lights.new(name, 'AREA')
    data.shape = 'RECTANGLE'
    data.size = sx
    data.size_y = sy
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    COL["Lighting"].objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    return obj


def add_spot(name, loc, target, energy, color, angle):
    data = bpy.data.lights.new(name, 'SPOT')
    data.energy = energy
    data.spot_size = math.radians(angle)
    data.spot_blend = 0.6
    data.color = color
    data.shadow_soft_size = 0.25
    obj = bpy.data.objects.new(name, data)
    COL["Lighting"].objects.link(obj)
    obj.location = loc
    obj.visible_camera = False
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return obj


def build_lights():
    warm = (1.0, 0.95, 0.88)
    x = -45.0
    idx = 1
    while x <= 45.0:
        add_area_light("Light_Ceiling_N_%02d" % idx, (x, -3.2, 5.30),
                       8.0, 1.3, 900.0, warm)
        add_area_light("Light_Ceiling_S_%02d" % idx, (x, 3.2, 5.30),
                       8.0, 1.3, 900.0, warm)
        add_area_light("Light_Wash_N_%02d" % idx, (x, -7.9, 5.25),
                       8.0, 1.0, 380.0, warm)
        add_area_light("Light_Wash_S_%02d" % idx, (x, 7.9, 5.25),
                       8.0, 1.0, 380.0, warm)
        x = x + 15.0
        idx = idx + 1

    for x in (-30.0, 0.0, 30.0):
        add_area_light("Light_Center_%d" % int(x), (x, 0.0, 5.25),
                       8.0, 2.6, 550.0, warm)

    add_area_light("Light_EscalatorShaft", (60.5, 0.0, 7.9),
                   8.0, 8.0, 1200.0, (0.95, 0.97, 1.0))
    add_area_light("Light_StairsShaft", (-60.5, 0.0, 4.55),
                   3.0, 6.0, 900.0, (0.95, 0.97, 1.0))

    for ex in (-1.0, 1.0):
        for ty in (-1.0, 1.0):
            add_area_light("Light_Tunnel_%s_%s" % (str(int(ex)), str(int(ty))),
                           (ex * 64.0, ty * TRACK_CENTER_Y, 3.10),
                           3.0, 0.6, 220.0, (0.72, 0.82, 1.0))

    # подсветка надписей и портретов на путевых стенах
    for wx in PORTRAIT_X:
        for s in (-1.0, 1.0):
            tag = "%d_%s" % (int(wx), str(int(s)))
            add_spot("Light_Art_" + tag, (wx, s * 7.9, 4.60),
                     (wx, s * 10.30, 4.15), 260.0, (1.0, 0.92, 0.80), 95.0)
    add_spot("Light_EndNameE", (48.0, 0.0, 4.60), (54.0, 0.0, 4.45),
             900.0, (1.0, 0.92, 0.80), 70.0)
    add_spot("Light_EndNameW", (-48.0, 0.0, 4.60), (-54.0, 0.0, 4.45),
             900.0, (1.0, 0.92, 0.80), 70.0)



# ----------------------------------------------------------------------------
# Камеры
# ----------------------------------------------------------------------------

CAMERAS = []


def add_camera(name, loc, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 0.05
    data.clip_end = 300.0
    obj = bpy.data.objects.new(name, data)
    COL["Cameras"].objects.link(obj)
    obj.location = loc
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return obj


def build_cameras():
    for spec in CAMERA_SPECS:
        cam = add_camera(spec[0], spec[1], spec[2], spec[3])
        CAMERAS.append((cam, spec[4]))


# ----------------------------------------------------------------------------
# Финализация, проверки, рендер
# ----------------------------------------------------------------------------

def finalize_objects():
    to_apply = []
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            need = False
            if abs(obj.scale[0] - 1.0) > 0.00001:
                need = True
            if abs(obj.scale[1] - 1.0) > 0.00001:
                need = True
            if abs(obj.scale[2] - 1.0) > 0.00001:
                need = True
            if need:
                if obj.data.users > 1:
                    obj.data = obj.data.copy()
                to_apply.append(obj)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in to_apply:
        obj.select_set(True)
    if len(to_apply) > 0:
        bpy.context.view_layer.objects.active = to_apply[0]
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.select_all(action='DESELECT')
    print("Масштаб применён у %d объектов" % len(to_apply))


def count_columns():
    n = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            if obj.name.startswith("Column_N") or obj.name.startswith("Column_S"):
                n = n + 1
    return n


def run_checks():
    print("")
    print("=" * 62)
    print("САМОПРОВЕРКА")
    print("=" * 62)
    fails = []

    n_col = count_columns()
    print("Колонн: %d (ожидается 26)" % n_col)
    if n_col != 26:
        fails.append("column_count")

    n_cctv = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            if obj.name.startswith("CCTV_") and obj.name.endswith("_Dome"):
                n_cctv = n_cctv + 1
    print("Камер видеонаблюдения: %d (ожидается 4)" % n_cctv)
    if n_cctv != len(CCTV_X) * len(CCTV_ROWS):
        fails.append("cctv_count")

    benches = []
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            if obj.name.startswith("Bench_"):
                benches.append(obj)
    benches.sort(key=lambda o: o.location.x)
    bench_xs = []
    for obj in benches:
        bench_xs.append(obj.location.x)
    print("Скамей: %d (ожидается %d)" % (len(benches), BENCH_COUNT))
    print("Позиции скамей по X: " + ", ".join("%.1f" % v for v in bench_xs))
    if len(benches) != BENCH_COUNT:
        fails.append("bench_count")
    for i in range(BENCH_COUNT):
        if i >= len(bench_xs):
            fails.append("bench_position")
            break
        if abs(bench_xs[i] - bench_x(i)) > 0.01:
            fails.append("bench_position")
            break
    bench_data_users = []
    for obj in benches:
        bench_data_users.append(obj.data.users)
    print("Скамьи - связанные копии одного меша: общий меш у %d объектов" %
          max(bench_data_users))
    if max(bench_data_users) != BENCH_COUNT:
        fails.append("bench_linked")

    print("Шаг скамей: %.2f м (ожидается 18.00)" % bench_step())
    if abs(bench_step() - 18.0) > 0.001:
        fails.append("bench_step")
    edge_gap = STATION_LENGTH / 2.0 - BENCH_ZONE_HALF_LENGTH
    print("От крайней скамьи до торцевого проёма: %.2f м (ожидается не менее 6.00)" %
          edge_gap)
    if edge_gap < 6.0:
        fails.append("bench_edge_gap")

    for side in (-1.0, 1.0):
        s = str(int(side))
        tiles = bpy.data.objects.get("Wall_%s_OrangeTiles" % s)
        n_tiles = 0
        if tiles is not None:
            n_tiles = len(tiles.data.polygons)
        print("Оранжевых плиток на стене %s: %d (ожидается %d)" %
              (s, n_tiles, len(ACCENT_TILES[side])))
        if n_tiles != len(ACCENT_TILES[side]):
            fails.append("accent_tile_count")

    n_esc = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            if obj.name.startswith("Escalator_") and obj.name.endswith("_Stringer"):
                n_esc = n_esc + 1
    print("Эскалаторов: %d (ожидается 3)" % n_esc)
    if n_esc != ESCALATOR_COUNT:
        fails.append("escalator_count")

    tactile = bpy.data.objects.get("Floor_Tactile_1")
    tact_w = 0.0
    if tactile is not None:
        tact_w = tactile.dimensions.y
    print("Ширина тактильной полосы: %.2f м (ожидается %.2f)" % (tact_w, TACTILE_WIDTH))
    if abs(tact_w - TACTILE_WIDTH) > 0.001:
        fails.append("tactile_width")

    floor = bpy.data.objects.get("Floor_Granite")
    plat_len = 0.0
    plat_w = 0.0
    if floor is not None:
        plat_len = floor.dimensions.x
        plat_w = floor.dimensions.y + 2.0 * (TACTILE_WIDTH + DARK_STRIP_WIDTH)
    print("Длина платформы: %.2f м (ожидается %.2f)" % (plat_len, STATION_LENGTH))
    print("Ширина платформы: %.2f м (ожидается %.2f)" % (plat_w, PLATFORM_WIDTH))
    if abs(plat_len - STATION_LENGTH) > 0.01:
        fails.append("platform_length")
    if abs(plat_w - PLATFORM_WIDTH) > 0.01:
        fails.append("platform_width")

    row_gap = 2.0 * COLUMN_ROW_Y
    print("Расстояние между рядами колонн: %.2f м (ожидается 5.70)" % row_gap)
    if abs(row_gap - 5.7) > 0.001:
        fails.append("row_gap")

    col_to_wall = HALL_HALF_WIDTH - COLUMN_ROW_Y
    print("От оси колонн до стены: %.2f м (ожидается 7.50)" % col_to_wall)
    if abs(col_to_wall - 7.5) > 0.001:
        fails.append("col_to_wall")

    print("Шаг колонн: %.2f м (ожидается 8.00)" % COLUMN_STEP)
    if abs(COLUMN_STEP - 8.0) > 0.001:
        fails.append("column_step")

    print("Высота зала: %.2f м (ожидается 5.60)" % HALL_HEIGHT)
    if abs(HALL_HEIGHT - 5.6) > 0.001:
        fails.append("hall_height")

    n_train = 0
    for obj in bpy.data.objects:
        if obj.name.startswith("Train_"):
            n_train = n_train + 1
    print("Объектов поезда: %d (ожидается 0)" % n_train)
    if n_train != 0:
        fails.append("train_removed")

    platform_above_rail = 0.0 - RAIL_TOP_Z
    print("Платформа над головкой рельса: %.2f м (ожидается 1.10)" % platform_above_rail)
    if abs(platform_above_rail - PLATFORM_ABOVE_RAIL) > 0.001:
        fails.append("platform_above_rail")

    bad_scale = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            if abs(obj.scale[0] - 1.0) > 0.0001:
                bad_scale = bad_scale + 1
            if abs(obj.scale[1] - 1.0) > 0.0001:
                bad_scale = bad_scale + 1
            if abs(obj.scale[2] - 1.0) > 0.0001:
                bad_scale = bad_scale + 1
    print("Объектов с неприменённым масштабом: %d" % bad_scale)
    if bad_scale != 0:
        fails.append("scale")

    n_lights = 0
    for obj in bpy.data.objects:
        if obj.type == 'LIGHT':
            n_lights = n_lights + 1
    print("Источников света: %d" % n_lights)
    print("Объектов всего: %d" % len(bpy.data.objects))
    print("=" * 62)

    if len(fails) > 0:
        print("ОШИБКА ПРОВЕРКИ: " + ", ".join(fails))
        raise RuntimeError("Самопроверка не пройдена")
    print("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    print("")


def setup_render():
    addon_utils.enable("cycles", default_set=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_x = RES_X
    sc.render.resolution_y = RES_Y
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 20
    sc.render.filter_size = 1.3
    sc.render.use_persistent_data = True

    samples = RENDER_SAMPLES
    if PREVIEW:
        sc.render.resolution_x = PREVIEW_X
        sc.render.resolution_y = PREVIEW_Y
        samples = PREVIEW_SAMPLES

    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 5
    sc.cycles.transmission_bounces = 4
    sc.cycles.transparent_max_bounces = 4
    sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.use_light_tree = True
    sc.cycles.device = 'CPU'

    if sc.view_settings is not None:
        sc.view_settings.view_transform = 'AgX'
        sc.view_settings.look = 'AgX - Medium High Contrast'
        sc.view_settings.exposure = 0.15

    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = 'OPTIX'
    prefs.get_devices()
    gpu = False
    for d in prefs.devices:
        if d.type == 'OPTIX':
            d.use = True
            gpu = True
        else:
            d.use = False
    if gpu:
        sc.cycles.device = 'GPU'
        print("Рендер: Cycles, OptiX GPU")
    else:
        sc.cycles.device = 'CPU'
        print("Рендер: Cycles, CPU")
    print("Сэмплов: %d, разрешение: %d x %d" % (samples, sc.render.resolution_x,
                                              sc.render.resolution_y))


def render_all():
    sc = bpy.context.scene
    if not os.path.isdir(OUT_DIR):
        os.makedirs(OUT_DIR)
    total_start = time.time()
    for cam, filename in CAMERAS:
        sc.camera = cam
        filepath = os.path.join(OUT_DIR, filename)
        sc.render.filepath = filepath
        t = time.time()
        print("Рендер: " + filename)
        bpy.ops.render.render(write_still=True)
        dt = time.time() - t
        print("  готово за %.1f с" % dt)
    total = time.time() - total_start
    print("Общее время рендера: %.1f с" % total)


def save_blend():
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Сцена сохранена: " + BLEND_PATH)


def purge_orphans():
    n_obj = len(bpy.data.objects)
    n_mat = len(bpy.data.materials)
    n_mesh = len(bpy.data.meshes)
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True,
                           do_recursive=True)
    print("Очистка мусора: объектов %d -> %d, материалов %d -> %d, мешей %d -> %d" %
          (n_obj, len(bpy.data.objects), n_mat, len(bpy.data.materials),
           n_mesh, len(bpy.data.meshes)))


def flatten_gltf_inputs():
    # отключает процедурные цепочки Base Color и Roughness и ставит плоские
    # значения, иначе glTF получает белый цвет и полную шероховатость.
    # Возвращает список связей для восстановления
    saved = []
    for m in bpy.data.materials:
        if m.name not in GLTF_BASE_COLORS:
            continue
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        for sock_name in ("Base Color", "Roughness"):
            inp = bsdf.inputs[sock_name]
            if len(inp.links) > 0:
                link = inp.links[0]
                saved.append((m, link.from_socket, inp))
                m.node_tree.links.remove(link)
            if sock_name == "Base Color":
                inp.default_value = hex_lin(GLTF_BASE_COLORS[m.name])
    print("Цвета glTF: упрощено связей %d" % len(saved))
    return saved


def restore_gltf_inputs(saved):
    for item in saved:
        m = item[0]
        from_socket = item[1]
        inp = item[2]
        m.node_tree.links.new(from_socket, inp)


def export_glb():
    # только геометрия с материалами, без камер и без света, +Y вверх
    bpy.ops.object.select_all(action='DESELECT')
    saved = flatten_gltf_inputs()
    bpy.ops.export_scene.gltf(filepath=GLB_PATH, export_format='GLB',
                              use_selection=False, export_apply=True,
                              export_cameras=False, export_lights=False,
                              export_yup=True, export_materials='EXPORT',
                              export_extras=False)
    restore_gltf_inputs(saved)
    size_mb = os.path.getsize(GLB_PATH) / (1024.0 * 1024.0)
    print("Экспортировано: %s, %.1f МБ" % (GLB_PATH, size_mb))


def main():
    t0 = time.time()
    setup_scene()
    build_structure()
    build_floor()
    build_walls()
    build_columns()
    build_cctv_cameras()
    build_ceiling()
    build_led_lines()
    build_tracks()
    build_benches()
    build_displays()
    build_wall_art()
    build_escalators()
    build_stairs()
    build_tunnels()
    build_lights()
    build_cameras()
    finalize_objects()
    purge_orphans()
    run_checks()
    if DO_RENDER:
        setup_render()
    save_blend()
    export_glb()
    if DO_RENDER:
        render_all()
        save_blend()
    print("Готово. Время построения и рендера: %.1f с" % (time.time() - t0))


if __name__ == "__main__":
    main()
