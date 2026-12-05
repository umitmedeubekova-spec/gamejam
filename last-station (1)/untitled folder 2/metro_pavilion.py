"""
metro_pavilion.py  --  процедурный входной павильон метро (Blender 4.2+ / 4.5)
Постсоветский город, солнечный день. Только примитивы, bmesh, модификаторы
и процедурные материалы: никаких внешних файлов, текстур и аддонов.

Единицы -- метры. X -- вправо, Y -- вперёд (вглубь сцены), Z -- вверх.
Начало координат -- центр ближней рамы навеса на уровне земли (Y = 0).
"""

import bpy
import bmesh
import math
import random
import os
from mathutils import Vector, Matrix, Euler

# =====================================================================
# 1. PARAMS  --  всё, что нужно крутить, живёт здесь
# =====================================================================

SEED = 7

# --- навес (стальная пространственная ферма + стекло) ---
MODULE = 1.6                 # шаг поперечных осей, м
BAYS = 6                     # число пролётов по Y
CANOPY_L = MODULE * BAYS     # 9.6 м -- длина навеса
ROOF_HALF_W = 4.0            # полуширина крыши
FOOT_X = 3.1                 # X основания колонн
Z_NEAR = 5.0                 # высота крыши на ближней раме (Y=0)
Z_FAR = 3.2                  # высота крыши на дальней раме (Y=CANOPY_L)
TRUSS_D = 0.7                # строительная высота фермы
ROOF_LIFT = 0.03             # подъём стекла над поясами
GLASS_GAP = 0.012            # зазор между стеклопакетами
GLASS_T = 0.012              # толщина стекла (Solidify)

# --- ферма: радиусы и узлы ---
CHORD_R = 0.050              # верхние/нижние пояса
DIAG_R = 0.035               # раскосы
PURLIN_R = 0.042             # прогоны поперёк
NODE_R = 0.075               # узловые шары
NODE_SUB = 2                 # подразбиение икосферы узлов
TRUSS_NX = 5                 # 5 делений по X -> 6 узлов в линии (6*7=42 сверху)

# --- колонны ---
COL_R = 0.060
COL_NEAR_W = 0.26            # ближняя рама -- квадрат 0.26
PLATE = 0.30                 # опорная плита под фермой
PLATE_T = 0.02
FOOTING = 0.40               # фундамент
FOOTING_H = 0.08

# --- котлован / лестница ---
PIT_START_Y = 0.60           # кромка проёма
PIT_HALF_W = 1.90            # полуширина проёма
PIT_DEPTH = 3.20
STEP_RISE = 0.16
STEP_TREAD = 0.32
STEP_COUNT = int(round(PIT_DEPTH / STEP_RISE))      # 20
PIT_RUN = STEP_COUNT * STEP_TREAD                   # 6.4
LANDING = 1.0                # нижняя площадка # ASSUMPTION
PIT_END_Y = PIT_START_Y + PIT_RUN + LANDING         # 8.0
WALL_T = 0.20
PARAPET_H = 1.00
PARAPET_T = 0.25
CAP_T = 0.07
CAP_OVER = 0.035             # свес капы

# --- земля / улица ---
PAVER = 0.60                 # шаг плитки
PAVER_MORTAR = 0.012
SIDEWALK = (-12.0, 16.0, -8.0, 16.0)   # x0, x1, y0, y1
CURB_H = 0.14
CURB_W = 0.22

# --- знак метро ---
SIGN_POS = Vector((5.60, 2.20, 3.00))
SIGN_RX = 0.550              # 1.10 x 0.85 -> полуоси
SIGN_RZ = 0.425
SIGN_T = 0.060
POST_R = 0.030

# --- здание ---
BLD_X = 18.0                 # плоскость фасада
BLD_Y0 = 6.0
BLD_Y1 = 46.0
BLD_DEPTH = 12.0
BLD_H = 15.0
BLD_PARA = 0.55
BLD_AXES = 12
BLD_AX_STEP = 3.20
BLD_AX_Y0 = 6.8
FLOOR_H = 3.0
WIN_W = 1.45
WIN_H = 1.70

# --- растительность / фон ---
TREE_X = -7.0
TREE_STEP = 4.2
TREE_COUNT = 5
WIRE_SAG = 0.25

# --- камера / рендер ---
CAM_POS = Vector((-0.40, -4.50, 1.60))
CAM_ROT_X = math.radians(103.7)
LENS = 15.0
SENSOR = 36.0
CLIP_END = 800.0
RES_X = 1224
RES_Y = 812
SAMPLES = 96

# --- солнце ---
SUN_ENERGY = 3.5
SUN_ANGLE = math.radians(0.53)
SUN_ELEV = 48.0
SUN_AZIM = 145.0

# ---------------------------------------------------------------------
#   Геометрические функции от параметров
# ---------------------------------------------------------------------


def z_top(y):
    """Высота верхнего пояса крыши как функция Y."""
    return Z_NEAR + (Z_FAR - Z_NEAR) * y / CANOPY_L


def z_bot(y):
    """Высота нижнего пояса фермы."""
    return z_top(y) - TRUSS_D


def col_x(z, y):
    """X колонны на высоте z: наклон от FOOT_X внизу до ROOF_HALF_W вверху."""
    t = z / max(1e-6, z_top(y) - 0.10)
    return FOOT_X + (ROOF_HALF_W - FOOT_X) * t


def step_top(i):
    """Отметка проступи i-й ступени (i = 0 -- первая вниз)."""
    return -(i + 1) * STEP_RISE


def step_y(i):
    """Y середины i-й ступени."""
    return PIT_START_Y + (i + 0.5) * STEP_TREAD


# =====================================================================
# 2. Очистка сцены
# =====================================================================


def purge_all():
    """Полностью очищает файл: объекты, меши, материалы, коллекции."""
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        try:
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception:
            pass
    for ob in list(bpy.data.objects):
        try:
            bpy.data.objects.remove(ob, do_unlink=True)
        except Exception:
            pass
    for coll in list(bpy.data.collections):
        try:
            bpy.data.collections.remove(coll)
        except Exception:
            pass
    for store in ('meshes', 'curves', 'materials', 'node_groups', 'cameras',
                  'lights', 'textures', 'images', 'worlds'):
        datablocks = getattr(bpy.data, store, None)
        if datablocks is None:
            continue
        for block in list(datablocks):
            try:
                datablocks.remove(block)
            except Exception:
                pass
    random.seed(SEED)


# =====================================================================
# 3. Утилиты
# =====================================================================

COLLS = {}
MATS = {}


def new_coll(name, parent=None):
    """Создаёт коллекцию и возвращает её."""
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    COLLS[name] = c
    return c


def coll(name):
    """Коллекция по имени (создаёт при необходимости)."""
    return COLLS.get(name) or new_coll(name)


def hexcol(h, alpha=1.0):
    """'#AABBCC' -> линейный RGBA для нод."""
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = []
    for c in srgb:
        lin.append(c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4)
    return (lin[0], lin[1], lin[2], alpha)


def set_in(node, name, value):
    """Безопасно ставит вход ноды (имена входов меняются между версиями)."""
    try:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    except Exception:
        pass
    return False


def add_tube(bm, p1, p2, r, segs=8, cap=True):
    """Труба между двумя точками (вершины + квады + n-gon крышки)."""
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    if d.length < 1e-6:
        return []
    M = d.to_track_quat('Z', 'Y').to_matrix()
    rings = []
    for k in (0.0, 1.0):
        base = p1 + d * k
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            off = M @ Vector((math.cos(a) * r, math.sin(a) * r, 0.0))
            ring.append(bm.verts.new(base + off))
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    if cap:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[1]))
    return rings[0] + rings[1]


def add_box(bm, center, size, rot=None):
    """Прямоугольный параллелепипед."""
    M = Matrix.Translation(Vector(center))
    if rot is not None:
        M = M @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    M = M @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=M)


def add_bar(bm, p1, p2, w, h):
    """Брус сечением w x h между двумя точками."""
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    if d.length < 1e-6:
        return
    q = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    M = Matrix.Translation((p1 + p2) * 0.5) @ q
    M = M @ Matrix.Diagonal(Vector((w, h, d.length, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=M)


def add_sphere(bm, center, r, sub=2):
    """Икосфера."""
    M = Matrix.Translation(Vector(center))
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=M)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=sub, diameter=r * 2.0, matrix=M)


def add_quad(bm, pts):
    """Четырёхугольник по 4 точкам."""
    vs = [bm.verts.new(Vector(p)) for p in pts]
    bm.faces.new(vs)
    return vs


def add_disc(bm, center, r, segs=24, axis='Z', thick=0.0):
    """Диск (или цилиндр при thick>0), ось произвольная из {'X','Y','Z'}."""
    c = Vector(center)
    if axis == 'Z':
        a, b = Vector((r, 0, 0)), Vector((0, r, 0))
        n = Vector((0, 0, 1))
    elif axis == 'Y':
        a, b = Vector((r, 0, 0)), Vector((0, 0, r))
        n = Vector((0, 1, 0))
    else:
        a, b = Vector((0, r, 0)), Vector((0, 0, r))
        n = Vector((1, 0, 0))
    lo = c - n * (thick * 0.5)
    hi = c + n * (thick * 0.5)
    ring_lo, ring_hi = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        off = a * math.cos(ang) + b * math.sin(ang)
        ring_lo.append(bm.verts.new(lo + off))
        ring_hi.append(bm.verts.new(hi + off))
    if thick <= 0.0:
        bm.faces.new(ring_lo)
        return
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring_lo[i], ring_lo[j], ring_hi[j], ring_hi[i]))
    bm.faces.new(tuple(reversed(ring_lo)))
    bm.faces.new(tuple(ring_hi))


def obj_from_bm(name, bm, collection, mat=None, smooth=False, recalc=True):
    """Превращает bmesh в объект, кладёт в коллекцию и назначает материал."""
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def make_curve(name, pts, bevel, collection, mat=None, res=4):
    """Полилиния-проволока (провода, тросы)."""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    cu.resolution_u = 6
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    ob = bpy.data.objects.new(name, cu)
    collection.objects.link(ob)
    if mat is not None:
        cu.materials.append(mat)
    return ob


def make_text(name, body, size, collection, mat=None, extrude=0.0, align='CENTER'):
    """Текст через FONT-объект со встроенным шрифтом (без внешних файлов)."""
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    collection.objects.link(ob)
    if mat is not None:
        cu.materials.append(mat)
    return ob


# =====================================================================
# 4. Материалы
# =====================================================================


def make_mat(name, color_hex, rough=0.5, metal=0.0, spec=0.5, emis=None,
             emis_str=0.0, noise=None, bump=0.0):
    """Простой процедурный материал на Principled BSDF."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    if bsdf is None:
        bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
        out = nt.nodes.get('Material Output')
        nt.links.new(bsdf.outputs[0], out.inputs[0])
    set_in(bsdf, 'Base Color', hexcol(color_hex))
    set_in(bsdf, 'Roughness', rough)
    set_in(bsdf, 'Metallic', metal)
    set_in(bsdf, 'Specular IOR Level', spec)
    if emis is not None:
        set_in(bsdf, 'Emission Color', hexcol(emis))
        set_in(bsdf, 'Emission Strength', emis_str)
    if noise is not None:
        tex = nt.nodes.new('ShaderNodeTexNoise')
        tex.inputs['Scale'].default_value = noise[0]
        tex.inputs['Detail'].default_value = noise[1]
        if 'Roughness' in tex.inputs:
            tex.inputs['Roughness'].default_value = 0.62
        coord = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(coord.outputs['Object'], tex.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].color = hexcol(noise[2])
        ramp.color_ramp.elements[1].color = hexcol(noise[3])
        nt.links.new(tex.outputs['Fac'], ramp.inputs['Fac'])
        nt.links.new(ramp.outputs['Color'], bsdf.inputs['Base Color'])
        if bump > 0.0:
            bmp = nt.nodes.new('ShaderNodeBump')
            bmp.inputs['Strength'].default_value = bump
            nt.links.new(tex.outputs['Fac'], bmp.inputs['Height'])
            nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_glass(name, color_hex='#BFE3EA', rough=0.04, ior=1.45):
    """Обычное стекло: Transmission 1, малая шероховатость."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    set_in(bsdf, 'Base Color', hexcol(color_hex))
    set_in(bsdf, 'Roughness', rough)
    set_in(bsdf, 'IOR', ior)
    set_in(bsdf, 'Transmission Weight', 1.0)
    set_in(bsdf, 'Metallic', 0.0)
    if hasattr(mat, 'blend_method'):
        try:
            mat.blend_method = 'BLEND'
        except Exception:
            pass
    return mat


def make_roof_glass():
    """Стекло кровли: пропускает свет, но не отбрасывает тень-стену."""
    mat = make_glass('M_RoofGlass', '#A8D6E4', 0.07, 1.45)
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    out = nt.nodes.get('Material Output')
    lp = nt.nodes.new('ShaderNodeLightPath')
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs['Color'].default_value = hexcol('#CFE8EF')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(lp.outputs['Is Shadow Ray'], mix.inputs['Fac'])
    nt.links.new(bsdf.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    return mat


def make_paver_mat(name='M_Paver', color_a='#B9B4A8', color_b='#A7A296'):
    """Тротуарная плитка 0.6 м через Brick Texture в Object-координатах."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    set_in(bsdf, 'Roughness', 0.82)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    mapn = nt.nodes.new('ShaderNodeMapping')
    mapn.inputs['Scale'].default_value = (1.0 / PAVER, 1.0 / PAVER, 1.0 / PAVER)
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.5
    brick.offset_frequency = 1
    brick.inputs['Color1'].default_value = hexcol(color_a)
    brick.inputs['Color2'].default_value = hexcol(color_b)
    brick.inputs['Mortar'].default_value = hexcol('#8C8578')
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = PAVER_MORTAR / PAVER
    brick.inputs['Brick Width'].default_value = 1.0
    brick.inputs['Row Height'].default_value = 1.0
    nt.links.new(coord.outputs['Object'], mapn.inputs['Vector'])
    nt.links.new(mapn.outputs['Vector'], brick.inputs['Vector'])
    nt.links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
    bmp = nt.nodes.new('ShaderNodeBump')
    bmp.inputs['Strength'].default_value = 0.10
    nt.links.new(brick.outputs['Fac'], bmp.inputs['Height'])
    nt.links.new(bmp.outputs['Normal'], bsdf.inputs['Normal'])
    return mat


def make_window_grid_mat(name='M_WindowGrid', base='#9A968C', glass='#3B4650'):
    """Сетка окон для дальних домов: один материал вместо геометрии окон."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    set_in(bsdf, 'Roughness', 0.6)
    coord = nt.nodes.new('ShaderNodeTexCoord')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.0
    brick.inputs['Color1'].default_value = hexcol(glass)
    brick.inputs['Color2'].default_value = hexcol(base)
    brick.inputs['Mortar'].default_value = hexcol(base)
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = 0.28
    brick.inputs['Brick Width'].default_value = 1.6
    brick.inputs['Row Height'].default_value = 1.4
    nt.links.new(coord.outputs['Object'], brick.inputs['Vector'])
    nt.links.new(brick.outputs['Color'], bsdf.inputs['Base Color'])
    return mat


def build_materials():
    """Словарь всех материалов сцены."""
    MATS['asphalt'] = make_mat('M_Asphalt', '#4A4B4D', 0.88,
                               noise=(2.0, 6.0, '#4A4B4D', '#3D3E40'), bump=0.12)
    MATS['paver'] = make_paver_mat()
    MATS['curb'] = make_mat('M_Curb', '#B5AFA2', 0.75)
    MATS['concrete'] = make_mat('M_Concrete', '#C7C3B8', 0.78,
                                noise=(3.0, 8.0, '#C7C3B8', '#B3AEA2'), bump=0.08)
    MATS['granite'] = make_mat('M_Granite', '#A29A8C', 0.45,
                               noise=(9.0, 6.0, '#A29A8C', '#8B8377'), bump=0.06)
    MATS['concrete_dark'] = make_mat('M_ConcreteDark', '#8E8A80', 0.8)
    MATS['plaster'] = make_mat('M_Plaster', '#D8CBB4', 0.85,
                               noise=(4.0, 6.0, '#DCCFB8', '#CBBBA0'), bump=0.05)
    MATS['plinth'] = make_mat('M_Plinth', '#7A6F63', 0.8)
    MATS['roofing'] = make_mat('M_Roofing', '#4C4A47', 0.85)
    MATS['steel'] = make_mat('M_Steel', '#8D949B', 0.38, 0.85)
    MATS['steel_light'] = make_mat('M_SteelLight', '#B9BEC4', 0.32, 0.9)
    MATS['steel_dark'] = make_mat('M_SteelDark', '#3A4148', 0.42, 0.8)
    MATS['steel_green'] = make_mat('M_SteelGreen', '#5A6B62', 0.45, 0.75)
    MATS['rail'] = make_mat('M_Rail', '#A9AEB4', 0.25, 0.95)
    MATS['wood'] = make_mat('M_Wood', '#8A5A34', 0.7,
                            noise=(28.0, 4.0, '#8A5A34', '#6E4526'), bump=0.15)
    MATS['tile_wall'] = make_mat('M_TileWall', '#D6D2C6', 0.35)
    MATS['tile_wall_dark'] = make_mat('M_TileWallDark', '#9AA39E', 0.4)
    MATS['glass'] = make_glass('M_Glass', '#A9D8E4', 0.07)
    MATS['glass_roof'] = make_roof_glass()
    MATS['glass_dark'] = make_glass('M_GlassDark', '#54626B', 0.12)
    MATS['red'] = make_mat('M_Red', '#C0262C', 0.45)
    MATS['gold'] = make_mat('M_Gold', '#C8A24B', 0.3, 0.9)
    MATS['white'] = make_mat('M_White', '#EFEFEA', 0.42)
    MATS['blue'] = make_mat('M_Blue', '#1F3E6E', 0.45)
    MATS['black'] = make_mat('M_Black', '#22242A', 0.5)
    MATS['paint'] = make_mat('M_PaintWhite', '#E8E6DE', 0.6)
    MATS['trunk'] = make_mat('M_Trunk', '#5B4A3A', 0.85,
                             noise=(18.0, 5.0, '#5B4A3A', '#463829'), bump=0.3)
    MATS['foliage'] = make_mat('M_Foliage', '#4E6B4A', 0.75,
                               noise=(2.5, 6.0, '#55764F', '#3D5639'), bump=0.2)
    MATS['foliage_dark'] = make_mat('M_FoliageDark', '#3A5138', 0.8)
    MATS['sign_face'] = make_mat('M_SignFace', '#F2F2EE', 0.35)
    MATS['ad_panel'] = make_mat('M_AdPanel', '#D9D4C8', 0.45)
    MATS['lamp_glass'] = make_mat('M_LampGlass', '#FFF0CC', 0.2,
                                  emis='#FFE7B0', emis_str=0.6)
    MATS['ac_unit'] = make_mat('M_ACUnit', '#A8A9A4', 0.6, 0.3)
    MATS['dirt'] = make_mat('M_Dirt', '#6E6152', 0.9)
    MATS['window_grid'] = make_window_grid_mat()
    MATS['cloud'] = make_mat('M_Cloud', '#FFFFFF', 0.9, emis='#FFFFFF', emis_str=0.4)
    return MATS


def build_collections():
    """Коллекции сцены."""
    for name in ('Canopy', 'Pit', 'Ground', 'Building',
                 'Vegetation', 'Street', 'Background', 'Lighting'):
        new_coll(name)


# =====================================================================
# 5. Навес: ферма, колонны, стекло, знак
# =====================================================================


def build_truss():
    """Пространственная ферма -- ОДИН меш (трубы + брусья), узлы отдельно."""
    c = coll('Canopy')
    xs = [-ROOF_HALF_W + i * (2.0 * ROOF_HALF_W / TRUSS_NX)
          for i in range(TRUSS_NX + 1)]
    ys = [j * MODULE for j in range(BAYS + 1)]

    top, bot = {}, {}
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            top[(i, j)] = Vector((x, y, z_top(y)))
            if 0 < j < BAYS:
                bot[(i, j)] = Vector((x, y, z_bot(y)))

    bm = bmesh.new()

    # верхние пояса вдоль Y
    for i in range(TRUSS_NX + 1):
        for j in range(BAYS):
            add_tube(bm, top[(i, j)], top[(i, j + 1)], CHORD_R)
    # прогоны поперёк X
    for j in range(BAYS + 1):
        for i in range(TRUSS_NX):
            add_tube(bm, top[(i, j)], top[(i + 1, j)], PURLIN_R)
    # нижние пояса и прогоны
    for i in range(TRUSS_NX + 1):
        for j in range(1, BAYS - 1):
            add_tube(bm, bot[(i, j)], bot[(i, j + 1)], CHORD_R * 0.9)
    for j in range(1, BAYS):
        for i in range(TRUSS_NX):
            add_tube(bm, bot[(i, j)], bot[(i + 1, j)], PURLIN_R * 0.9)
    # стойки
    for i in range(TRUSS_NX + 1):
        for j in range(1, BAYS):
            add_tube(bm, bot[(i, j)], top[(i, j)], DIAG_R * 0.9)
    # раскосы: в каждом пролёте связываем нижние узлы с верхними
    for i in range(TRUSS_NX + 1):
        for j in range(BAYS):
            a, b = (i, j), (i, j + 1)
            for bnode in (a, b):
                if bnode in bot:
                    add_tube(bm, bot[bnode], top[a], DIAG_R)
                    add_tube(bm, bot[bnode], top[b], DIAG_R)
    # поперечные раскосы в торцах
    for j in (1, BAYS - 1):
        for i in range(TRUSS_NX):
            add_tube(bm, bot[(i, j)], top[(i + 1, j)], DIAG_R)

    # ближняя и дальняя балки, боковые балки по уклону
    add_box(bm, (0.0, -0.05, z_top(0.0) - 0.15),
            (2.0 * ROOF_HALF_W + 0.10, 0.30, 0.30))
    add_box(bm, (0.0, CANOPY_L + 0.05, z_top(CANOPY_L) - 0.10),
            (2.0 * ROOF_HALF_W + 0.10, 0.20, 0.20))
    for sx in (-1.0, 1.0):
        add_bar(bm, (sx * ROOF_HALF_W, 0.0, z_top(0.0)),
                (sx * ROOF_HALF_W, CANOPY_L, z_top(CANOPY_L)), 0.14, 0.14)

    obj_from_bm('Canopy_Truss', bm, c, MATS['steel'], smooth=True)

    # узловые шары -- отдельный объект, светлый металл
    bm2 = bmesh.new()
    for p in list(top.values()) + list(bot.values()):
        add_sphere(bm2, p, NODE_R, NODE_SUB)
    obj_from_bm('Canopy_TrussNodes', bm2, c, MATS['steel_light'], smooth=True)


def build_columns():
    """7 пар колонн: ближняя рама -- квадрат, остальные -- трубы."""
    c = coll('Canopy')
    bm_near = bmesh.new()
    bm_col = bmesh.new()
    bm_plate = bmesh.new()
    bm_foot = bmesh.new()

    for j in range(BAYS + 1):
        y = j * MODULE
        for sx in (-1.0, 1.0):
            base = Vector((sx * FOOT_X, y, 0.0))
            top = Vector((sx * ROOF_HALF_W, y, z_top(y) - 0.12))
            if j == 0:
                add_bar(bm_near, base, top, COL_NEAR_W, COL_NEAR_W)
            else:
                add_tube(bm_col, base, top, COL_R, segs=10)
            # опорная плита и фундамент
            add_box(bm_plate, (top.x, top.y, top.z + 0.015),
                    (PLATE, PLATE, PLATE_T))
            add_box(bm_foot, (base.x, base.y, FOOTING_H * 0.5),
                    (FOOTING, FOOTING, FOOTING_H))

    obj_from_bm('Canopy_FrameNear', bm_near, c, MATS['steel_dark'], smooth=True)
    obj_from_bm('Canopy_Columns', bm_col, c, MATS['steel_green'], smooth=True)
    obj_from_bm('Canopy_ColumnPlates', bm_plate, c, MATS['steel_light'])
    obj_from_bm('Canopy_Footings', bm_foot, c, MATS['concrete'])


def build_roof_glass():
    """30 стеклопакетов (5 x 6) по уклону кровли + Solidify."""
    c = coll('Canopy')
    nx = 5
    dx = 2.0 * ROOF_HALF_W / nx
    bm = bmesh.new()
    for i in range(nx):
        for j in range(BAYS):
            x0 = -ROOF_HALF_W + i * dx + GLASS_GAP * 0.5
            x1 = x0 + dx - GLASS_GAP
            y0 = j * MODULE + GLASS_GAP * 0.5
            y1 = y0 + MODULE - GLASS_GAP
            za = z_top(y0) + ROOF_LIFT
            zb = z_top(y1) + ROOF_LIFT
            add_quad(bm, [(x0, y0, za), (x1, y0, za), (x1, y1, zb), (x0, y1, zb)])
    ob = obj_from_bm('Canopy_RoofGlass', bm, c, MATS['glass_roof'], recalc=False)
    mod = ob.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = GLASS_T
    mod.offset = 0.0


def build_side_glazing():
    """Боковое остекление слева: 4 панели по модулю 1.6 м. # ASSUMPTION"""
    c = coll('Canopy')
    bm = bmesh.new()
    z0, z1 = 0.30, 2.30
    n = 4
    for p in range(n):
        y0 = (BAYS - n) * MODULE + p * MODULE
        y1 = y0 + MODULE
        ym = 0.5 * (y0 + y1)
        xa = -col_x(z0, ym)
        xb = -col_x(z1, ym)
        add_quad(bm, [(xa, y0 + 0.01, z0), (xa, y1 - 0.01, z0),
                      (xb, y1 - 0.01, z1), (xb, y0 + 0.01, z1)])
    ob = obj_from_bm('Canopy_SideGlass', bm, c, MATS['glass'], recalc=False)
    mod = ob.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = 0.010
    mod.offset = 0.0

    # стойки остекления
    bm2 = bmesh.new()
    for p in range(n + 1):
        y = (BAYS - n) * MODULE + p * MODULE
        xa = -col_x(z0, y)
        xb = -col_x(z1, y)
        add_tube(bm2, (xa, y, z0), (xb, y, z1), 0.030, segs=8)
    add_tube(bm2, (-col_x(z1, (BAYS - n) * MODULE), (BAYS - n) * MODULE, z1),
             (-col_x(z1, CANOPY_L), CANOPY_L, z1), 0.032, segs=8)
    obj_from_bm('Canopy_SideMullions', bm2, c, MATS['steel_dark'], smooth=True)


def build_sign():
    """Овальный знак «М» на двух стойках."""
    c = coll('Canopy')
    kz = SIGN_RZ / SIGN_RX

    # белый овал
    bm = bmesh.new()
    add_disc(bm, (0, 0, 0), SIGN_RX, 48, 'Y', SIGN_T)
    bmesh.ops.scale(bm, vec=(1.0, 1.0, kz), verts=bm.verts[:])
    ob = obj_from_bm('Sign_Oval', bm, c, MATS['white'])
    ob.location = SIGN_POS

    # красный обод (сзади, чуть больше)
    bm = bmesh.new()
    add_disc(bm, (0, 0, 0), SIGN_RX + 0.014, 48, 'Y', SIGN_T * 0.6)
    bmesh.ops.scale(bm, vec=(1.0, 1.0, kz), verts=bm.verts[:])
    ob = obj_from_bm('Sign_Rim', bm, c, MATS['red'])
    ob.location = SIGN_POS + Vector((0.0, 0.022, 0.0))

    # синий нижний кант
    bm = bmesh.new()
    add_box(bm, (0, 0, -SIGN_RZ - 0.035),
            (2.0 * SIGN_RX - 0.06, SIGN_T, 0.09))
    ob = obj_from_bm('Sign_Cant', bm, c, MATS['blue'])
    ob.location = SIGN_POS

    # буква «М»
    txt = make_text('Sign_Letter', 'М', SIGN_RX * 1.25, c, MATS['red'], extrude=0.006)
    txt.location = SIGN_POS + Vector((0.0, -SIGN_T * 0.5 - 0.006, 0.0))
    txt.rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    # стойки
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        add_tube(bm, (SIGN_POS.x + sx * 0.32, SIGN_POS.y, 0.0),
                 (SIGN_POS.x + sx * 0.32, SIGN_POS.y, SIGN_POS.z - SIGN_RZ),
                 POST_R, segs=10)
    obj_from_bm('Sign_Posts', bm, c, MATS['steel_dark'], smooth=True)


def build_canopy():
    """Весь навес целиком."""
    build_truss()
    build_columns()
    build_roof_glass()
    build_side_glazing()
    build_sign()


# =====================================================================
# 6. Котлован: лестница, стены, парапеты, поручни
# =====================================================================


def build_pit():
    c = coll('Pit')
    seg_w = 2.0 * PIT_HALF_W

    # --- ступени (сплошные тела до дна) ---
    bm = bmesh.new()
    for i in range(STEP_COUNT):
        top = step_top(i)
        h = top + PIT_DEPTH
        add_box(bm, (0.0, step_y(i), (top - PIT_DEPTH) * 0.5),
                (seg_w, STEP_TREAD, h))
    # нижняя площадка
    add_box(bm, (0.0, (PIT_START_Y + PIT_RUN + PIT_END_Y) * 0.5, -PIT_DEPTH + 0.10),
            (seg_w, LANDING + 0.02, 0.20))
    obj_from_bm('Pit_Stairs', bm, c, MATS['granite'])

    # --- носики ступеней ---
    bm = bmesh.new()
    for i in range(STEP_COUNT):
        y_edge = PIT_START_Y + i * STEP_TREAD + 0.03
        add_box(bm, (0.0, y_edge, step_top(i) + 0.010),
                (seg_w - 0.04, 0.06, 0.020))
    obj_from_bm('Pit_Nosing', bm, c, MATS['steel'])

    # --- боковые стены ---
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (PIT_HALF_W + WALL_T * 0.5),
                     (PIT_START_Y + PIT_END_Y) * 0.5, -PIT_DEPTH * 0.5),
                (WALL_T, PIT_END_Y - PIT_START_Y, PIT_DEPTH))
    obj_from_bm('Pit_Walls', bm, c, MATS['tile_wall'])

    # --- дальняя стена ---
    bm = bmesh.new()
    add_box(bm, (0.0, PIT_END_Y + WALL_T * 0.5, -PIT_DEPTH * 0.5),
            (seg_w + 2.0 * WALL_T, WALL_T, PIT_DEPTH))
    obj_from_bm('Pit_BackWall', bm, c, MATS['tile_wall'])

    # --- панель «МЕТРО» на дальней стене ---
    panel_z = -1.25
    bm = bmesh.new()
    add_box(bm, (0.0, PIT_END_Y - 0.02, panel_z), (2.60, 0.04, 0.90))
    obj_from_bm('Pit_BackPanel', bm, c, MATS['blue'])
    bm = bmesh.new()
    add_box(bm, (0.0, PIT_END_Y - 0.01, panel_z), (2.74, 0.02, 1.04))
    obj_from_bm('Pit_BackPanelFrame', bm, c, MATS['gold'])
    txt = make_text('Pit_BackText', 'МЕТРО', 0.52, c, MATS['white'], extrude=0.004)
    txt.location = (0.0, PIT_END_Y - 0.05, panel_z)
    txt.rotation_euler = (math.pi * 0.5, 0.0, 0.0)

    # --- парапеты с капой ---
    bm = bmesh.new()
    bm_cap = bmesh.new()
    length = PIT_END_Y - PIT_START_Y
    yc = 0.5 * (PIT_START_Y + PIT_END_Y)
    for sx in (-1.0, 1.0):
        x = sx * (PIT_HALF_W + WALL_T * 0.5)
        add_box(bm, (x, yc, PARAPET_H * 0.5), (PARAPET_T, length, PARAPET_H))
        add_box(bm_cap, (x, yc, PARAPET_H + CAP_T * 0.5),
                (PARAPET_T + 2.0 * CAP_OVER, length + 0.02, CAP_T))
    obj_from_bm('Pit_Parapets', bm, c, MATS['concrete'])
    obj_from_bm('Pit_ParapetCaps', bm_cap, c, MATS['concrete_dark'])

    # --- деревянные рейки на правой стене ---
    bm = bmesh.new()
    x_r = PIT_HALF_W - 0.012
    n = 14
    for i in range(n):
        y = PIT_START_Y + 0.30 + (length - 0.60) * i / (n - 1)
        add_box(bm, (x_r, y, 0.42), (0.024, 0.10, 0.86))
    obj_from_bm('Pit_WoodSlats', bm, c, MATS['wood'])

    # --- поручни по уклону (обе стены) ---
    slope_z0 = 0.95
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        x = sx * (PIT_HALF_W - 0.06)
        p0 = Vector((x, PIT_START_Y + 0.05, slope_z0))
        p1 = Vector((x, PIT_START_Y + PIT_RUN, slope_z0 - PIT_DEPTH + 0.05))
        add_tube(bm, p0, p1, 0.026, segs=10)
        # стойки к стене
        for t in (0.15, 0.5, 0.85):
            y = p0.y + (p1.y - p0.y) * t
            z = p0.z + (p1.z - p0.z) * t
            add_tube(bm, (x, y, z), (sx * (PIT_HALF_W + 0.02), y, z), 0.014, segs=8)
    obj_from_bm('Pit_Handrails', bm, c, MATS['rail'], smooth=True)

    # --- урна у входа ---
    bm = bmesh.new()
    for dx in (-0.17, 0.17):
        for dy in (-0.15, 0.15):
            add_tube(bm, (-3.60 + dx, -0.60 + dy, 0.0),
                     (-3.60 + dx, -0.60 + dy, 0.30), 0.020, segs=8)
    add_box(bm, (-3.60, -0.60, 0.30 + 0.275), (0.45, 0.40, 0.55))
    add_box(bm, (-3.60, -0.60, 0.58), (0.48, 0.43, 0.03))
    obj_from_bm('Street_TrashBin', bm, c, MATS['steel_dark'])


# =====================================================================
# 7. Земля, тротуар, улица
# =====================================================================


def build_ground():
    """Асфальт с вырезом под тротуар + плиточный тротуар с проёмом под спуск."""
    c = coll('Ground')
    x0, x1, y0, y1 = SIDEWALK
    R = 160.0
    zp = 0.02

    bm = bmesh.new()
    add_quad(bm, [(-R, -R, 0.0), (x0, -R, 0.0), (x0, R, 0.0), (-R, R, 0.0)])
    add_quad(bm, [(x1, -R, 0.0), (R, -R, 0.0), (R, R, 0.0), (x1, R, 0.0)])
    add_quad(bm, [(x0, -R, 0.0), (x1, -R, 0.0), (x1, y0, 0.0), (x0, y0, 0.0)])
    add_quad(bm, [(x0, y1, 0.0), (x1, y1, 0.0), (x1, R, 0.0), (x0, R, 0.0)])
    obj_from_bm('Ground_Asphalt', bm, c, MATS['asphalt'], recalc=False)

    hx0, hx1 = -PIT_HALF_W, PIT_HALF_W
    hy0, hy1 = PIT_START_Y, PIT_END_Y
    bm = bmesh.new()
    add_quad(bm, [(x0, y0, zp), (x1, y0, zp), (x1, hy0, zp), (x0, hy0, zp)])
    add_quad(bm, [(x0, hy1, zp), (x1, hy1, zp), (x1, y1, zp), (x0, y1, zp)])
    add_quad(bm, [(x0, hy0, zp), (hx0, hy0, zp), (hx0, hy1, zp), (x0, hy1, zp)])
    add_quad(bm, [(hx1, hy0, zp), (x1, hy0, zp), (x1, hy1, zp), (hx1, hy1, zp)])
    obj_from_bm('Ground_Pavers', bm, c, MATS['paver'], recalc=False)

    # бордюр по периметру тротуара
    bm = bmesh.new()
    add_box(bm, ((x0 + x1) * 0.5, y0, CURB_H * 0.5),
            (x1 - x0, CURB_W, CURB_H))
    add_box(bm, ((x0 + x1) * 0.5, y1, CURB_H * 0.5),
            (x1 - x0, CURB_W, CURB_H))
    add_box(bm, (x0, (y0 + y1) * 0.5, CURB_H * 0.5),
            (CURB_W, y1 - y0, CURB_H))
    add_box(bm, (x1, (y0 + y1) * 0.5, CURB_H * 0.5),
            (CURB_W, y1 - y0, CURB_H))
    obj_from_bm('Ground_Curbs', bm, c, MATS['curb'])

    # люк
    bm = bmesh.new()
    add_disc(bm, (3.10, -4.20, 0.026), 0.36, 24, 'Z', 0.03)
    obj_from_bm('Ground_Manhole', bm, c, MATS['steel_dark'])


def build_street():
    """Разметка, фонари, провода, щит, мачта."""
    c = coll('Street')

    # разметка
    bm = bmesh.new()
    x = -60.0
    while x < 60.0:
        add_box(bm, (x, -13.0, 0.008), (3.0, 0.12, 0.01))
        x += 6.0
    add_box(bm, (-0.0, -20.5, 0.008), (60.0, 0.16, 0.01))
    obj_from_bm('Street_RoadMarks', bm, c, MATS['paint'])

    # фонари
    bm = bmesh.new()
    bm_glass = bmesh.new()
    for y in (-6.0, 6.0, 18.0):
        px = -10.5
        add_tube(bm, (px, y, 0.0), (px, y, 8.2), 0.085, segs=10)
        add_tube(bm, (px, y, 8.2), (px + 1.3, y, 8.55), 0.055, segs=8)
        add_box(bm, (px + 1.55, y, 8.52), (0.70, 0.34, 0.16))
        add_box(bm_glass, (px + 1.55, y, 8.42), (0.60, 0.28, 0.04))
    obj_from_bm('Street_Lamps', bm, c, MATS['steel_dark'], smooth=True)
    obj_from_bm('Street_LampGlass', bm_glass, c, MATS['lamp_glass'])

    # провода с провисом между фонарями
    for k in range(2):
        pts = []
        y_a, y_b = (-6.0, 6.0) if k == 0 else (6.0, 18.0)
        for i in range(13):
            t = i / 12.0
            y = y_a + (y_b - y_a) * t
            z = 8.3 - WIRE_SAG * math.sin(math.pi * t)
            pts.append((-8.9, y, z))
        make_curve('Street_Wire_%d' % k, pts, 0.012, c, MATS['black'])

    # рекламный щит
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        add_tube(bm, (-10.0 + sx * 1.35, 11.0, 0.0),
                 (-10.0 + sx * 1.35, 11.0, 3.45), 0.06, segs=8)
    add_box(bm, (-10.0, 11.0, 2.75), (0.12, 3.00, 1.50))
    obj_from_bm('Street_Billboard', bm, c, MATS['steel_dark'])
    bm = bmesh.new()
    add_box(bm, (-9.93, 11.0, 2.75), (0.02, 2.86, 1.36))
    obj_from_bm('Street_BillboardFace', bm, c, MATS['ad_panel'])

    # радиомачта
    bm = bmesh.new()
    mx, my = 12.0, 26.0
    add_tube(bm, (mx, my, 0.0), (mx, my, 14.0), 0.09, segs=8)
    for z in (5.0, 9.0, 12.5):
        add_tube(bm, (mx - 0.55, my, z), (mx + 0.55, my, z), 0.035, segs=6)
        add_tube(bm, (mx, my - 0.55, z), (mx, my + 0.55, z), 0.035, segs=6)
    obj_from_bm('Street_Mast', bm, c, MATS['steel'], smooth=True)


# =====================================================================
# 8. Пятиэтажка
# =====================================================================


def build_building():
    c = coll('Building')
    x_f = BLD_X
    yc = 0.5 * (BLD_Y0 + BLD_Y1)
    length = BLD_Y1 - BLD_Y0

    # основной объём (фасад отодвинут, окна «утоплены»)
    bm = bmesh.new()
    add_box(bm, (x_f + 0.14 + BLD_DEPTH * 0.5, yc, BLD_H * 0.5),
            (BLD_DEPTH, length, BLD_H))
    obj_from_bm('Building_Volume', bm, c, MATS['plaster'])

    # цоколь
    bm = bmesh.new()
    add_box(bm, (x_f + 0.06, yc, 0.55), (0.16, length + 0.05, 1.10))
    obj_from_bm('Building_Plinth', bm, c, MATS['plinth'])

    # парапет и крыша
    bm = bmesh.new()
    add_box(bm, (x_f + 0.20 + BLD_DEPTH * 0.5 - 0.10, yc, BLD_H + BLD_PARA * 0.5),
            (BLD_DEPTH - 0.20, length + 0.30, BLD_PARA))
    obj_from_bm('Building_Parapet', bm, c, MATS['concrete'])
    bm = bmesh.new()
    add_box(bm, (x_f + 6.0, yc + 4.0, BLD_H + 1.4), (4.0, 5.0, 2.8))
    obj_from_bm('Building_RoofHouse', bm, c, MATS['concrete_dark'])

    # окна этажей 2..5
    bm_frame = bmesh.new()
    bm_glass = bmesh.new()
    bm_curt = bmesh.new()
    bm_bal = bmesh.new()
    bm_rail = bmesh.new()
    for a in range(BLD_AXES):
        y = BLD_AX_Y0 + a * BLD_AX_STEP
        for f in range(1, 5):
            z = f * FLOOR_H + 1.55
            # рама заподлицо с фасадом, стекло выступает на 1 см
            add_box(bm_frame, (x_f + 0.125, y, z),
                    (0.030, WIN_W + 0.12, WIN_H + 0.12))
            add_box(bm_glass, (x_f + 0.140, y, z), (0.020, WIN_W, WIN_H))
            if random.random() < 0.40:
                add_box(bm_curt, (x_f + 0.145, y, z),
                        (0.008, WIN_W - 0.06, WIN_H - 0.06))
        # балконы в каждой второй оси, этажи 2..4
        if a % 2 == 0:
            for f in range(1, 4):
                z = f * FLOOR_H + 1.55
                zb = z - WIN_H * 0.5 - 0.10
                add_box(bm_bal, (x_f - 0.60, y, zb), (1.30, WIN_W + 0.70, 0.12))
                add_box(bm_rail, (x_f - 1.22, y, zb + 0.50),
                        (0.06, WIN_W + 0.70, 0.90))
                add_box(bm_rail, (x_f - 0.60, y - WIN_W * 0.5 - 0.33, zb + 0.50),
                        (1.30, 0.06, 0.90))
                add_box(bm_rail, (x_f - 0.60, y + WIN_W * 0.5 + 0.33, zb + 0.50),
                        (1.30, 0.06, 0.90))
    obj_from_bm('Building_WindowFrames', bm_frame, c, MATS['white'])
    obj_from_bm('Building_WindowGlass', bm_glass, c, MATS['glass_dark'])
    obj_from_bm('Building_Curtains', bm_curt, c, MATS['ad_panel'])
    obj_from_bm('Building_Balconies', bm_bal, c, MATS['concrete'])
    obj_from_bm('Building_BalconyRails', bm_rail, c, MATS['steel_green'], smooth=True)

    # простенки и межэтажные пояса -- окна читаются как проёмы
    bm = bmesh.new()
    for a in range(BLD_AXES + 1):
        y = BLD_AX_Y0 - 0.5 * BLD_AX_STEP + a * BLD_AX_STEP
        add_box(bm, (x_f + 0.080, y, (BLD_H + 1.10) * 0.5),
                (0.120, 0.45, BLD_H - 1.10))
    for f in range(0, 5):
        z = f * FLOOR_H + 0.10
        add_box(bm, (x_f + 0.080, yc, z), (0.120, length + 0.05, 0.26))
    obj_from_bm('Building_Piers', bm, c, MATS['concrete'])

    # витрина магазина, дверь, вывеска
    bm = bmesh.new()
    add_box(bm, (x_f + 0.02, 14.8, 1.75), (0.12, 2.40, 2.60))
    obj_from_bm('Building_ShopWindow', bm, c, MATS['glass'])
    bm = bmesh.new()
    add_box(bm, (x_f + 0.02, 18.0, 1.35), (0.12, 1.80, 2.40))
    obj_from_bm('Building_ShopDoor', bm, c, MATS['glass_dark'])
    bm = bmesh.new()
    add_box(bm, (x_f - 0.06, 15.9, 3.35), (0.14, 4.50, 0.55))
    obj_from_bm('Building_ShopSign', bm, c, MATS['blue'])
    txt = make_text('Building_ShopText', 'МАГАЗИН', 0.30, c, MATS['white'], extrude=0.004)
    txt.location = (x_f - 0.14, 15.9, 3.35)
    txt.rotation_euler = (math.pi * 0.5, 0.0, math.pi * 0.5)

    # кондиционеры
    bm = bmesh.new()
    spots = [(9.0, 4.6), (16.0, 4.8), (24.0, 7.6), (30.5, 10.6),
             (38.0, 7.8), (42.0, 4.7)]
    for y, z in spots:
        add_box(bm, (x_f - 0.20, y, z), (0.38, 0.80, 0.55))
    obj_from_bm('Building_ACUnits', bm, c, MATS['ac_unit'])


# =====================================================================
# 9. Растительность
# =====================================================================


def tree(x, y, h, crown_r, mat, coll_name='Vegetation'):
    c = coll(coll_name)
    bm = bmesh.new()
    add_tube(bm, (x, y, 0.0), (x, y, h * 0.55), 0.16, segs=8)
    add_tube(bm, (x, y, h * 0.55), (x, y, h * 0.72), 0.11, segs=8)
    # ветви
    for i in range(3):
        a = 2.0 * math.pi * i / 3.0 + random.uniform(-0.4, 0.4)
        bx = x + math.cos(a) * crown_r * 0.55
        by = y + math.sin(a) * crown_r * 0.55
        add_tube(bm, (x, y, h * 0.60), (bx, by, h * 0.78), 0.055, segs=6)
    obj_from_bm('Tree_Trunk_%d_%d' % (int(x), int(y)), bm, c, MATS['trunk'], smooth=True)

    bm = bmesh.new()
    cz = h * 0.86
    for i in range(5):
        a = 2.0 * math.pi * i / 5.0 + random.uniform(-0.5, 0.5)
        rr = crown_r * random.uniform(0.52, 0.70)
        ox = math.cos(a) * crown_r * 0.52
        oy = math.sin(a) * crown_r * 0.52
        oz = cz + random.uniform(-0.55, 0.55) * crown_r
        add_sphere(bm, (x + ox, y + oy, oz), rr, 2)
    add_sphere(bm, (x, y, cz), crown_r * 0.78, 3)
    ob = obj_from_bm('Tree_Crown_%d_%d' % (int(x), int(y)), bm, c, mat, smooth=True)
    # лёгкая «шумная» деформация кроны
    tex = bpy.data.textures.new('T_Crown_%d_%d' % (int(x), int(y)), 'CLOUDS')
    tex.noise_scale = 1.1
    mod = ob.modifiers.new('Displace', 'DISPLACE')
    mod.texture = tex
    mod.strength = 0.42
    mod.mid_level = 0.5


def build_vegetation():
    """Деревья вдоль тротуара, молодые посадки с опорами."""
    for i in range(TREE_COUNT):
        y = -2.0 + i * TREE_STEP
        h = random.uniform(6.0, 8.0)
        tree(TREE_X, y, h, random.uniform(2.2, 2.9), MATS['foliage'])

    # молодые деревца с опорами справа
    c = coll('Vegetation')
    bm_t = bmesh.new()
    bm_s = bmesh.new()
    bm_c = bmesh.new()
    for i in range(3):
        x = 8.5
        y = -1.0 + i * 3.4
        add_tube(bm_t, (x, y, 0.0), (x, y, 3.2), 0.075, segs=8)
        add_sphere(bm_c, (x, y, 3.5), 0.85, 2)
        for k in range(3):
            a = 2.0 * math.pi * k / 3.0
            sx = x + math.cos(a) * 0.55
            sy = y + math.sin(a) * 0.55
            add_tube(bm_s, (sx, sy, 0.0), (sx, sy, 1.85), 0.035, segs=6)
            add_tube(bm_s, (sx, sy, 1.80), (x, y, 1.80), 0.025, segs=6)
    obj_from_bm('Veg_YoungTrunks', bm_t, c, MATS['trunk'], smooth=True)
    obj_from_bm('Veg_YoungCrowns', bm_c, c, MATS['foliage'], smooth=True)
    obj_from_bm('Veg_YoungStakes', bm_s, c, MATS['wood'], smooth=True)

    # газон у здания
    bm = bmesh.new()
    add_box(bm, (12.6, 26.0, 0.03), (4.0, 30.0, 0.06))
    obj_from_bm('Veg_Lawn', bm, c, MATS['foliage_dark'])


# =====================================================================
# 10. Фон: дальние дома и облака
# =====================================================================


def build_background():
    c = coll('Background')

    # дальние дома (сетка окон -- материалом, без геометрии окон)
    bm = bmesh.new()
    blocks = [
        (46.0, 34.0, 14.0, 26.0, 18.0),
        (78.0, 52.0, 18.0, 34.0, 22.0),
        (30.0, 96.0, 20.0, 40.0, 26.0),
        (110.0, 18.0, 16.0, 24.0, 15.0),
    ]
    for x, y, w, d, h in blocks:
        add_box(bm, (x, y, h * 0.5), (w, d, h))
    obj_from_bm('BG_Houses', bm, c, MATS['window_grid'])

    # облака: 4 скопления икосфер + Displace
    tex = bpy.data.textures.new('T_Clouds', 'CLOUDS')
    tex.noise_scale = 34.0
    tex.noise_depth = 3
    bm = bmesh.new()
    spots = [(-120.0, 330.0, 150.0), (70.0, 430.0, 170.0),
             (280.0, 270.0, 155.0), (-330.0, 130.0, 140.0)]
    for cx, cy, cz in spots:
        for i in range(9):
            ox = random.uniform(-46.0, 46.0)
            oy = random.uniform(-30.0, 30.0)
            oz = random.uniform(-10.0, 12.0)
            r = random.uniform(22.0, 34.0)
            add_sphere(bm, (cx + ox, cy + oy, cz + oz), r, 2)
    ob = obj_from_bm('BG_Clouds', bm, c, MATS['cloud'], smooth=True)
    mod = ob.modifiers.new('Displace', 'DISPLACE')
    mod.texture = tex
    mod.strength = 18.0
    mod.mid_level = 0.5


# =====================================================================
# 11. Свет и мир
# =====================================================================


def build_world():
    scene = bpy.context.scene
    world = bpy.data.worlds.new('W_Sky')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputWorld')
    bg = nt.nodes.new('ShaderNodeBackground')
    sky = nt.nodes.new('ShaderNodeTexSky')

    try:
        sky.sky_type = 'NISHITA'
    except Exception:
        pass
    # у Nishita часть параметров -- свойства ноды, часть -- входы
    for attr, val in (('sun_disc', False),
                      ('sun_elevation', math.radians(SUN_ELEV)),
                      ('sun_rotation', math.radians(SUN_AZIM)),
                      ('sun_size', math.radians(SUN_ANGLE)),
                      ('altitude', 150.0),
                      ('air_density', 1.0),
                      ('dust_density', 1.2),
                      ('ozone_density', 1.0)):
        try:
            setattr(sky, attr, val)
        except Exception:
            pass
    for name, val in (('Sun Disc', 0.0),
                      ('Sun Elevation', math.radians(SUN_ELEV)),
                      ('Sun Rotation', math.radians(SUN_AZIM)),
                      ('Altitude', 150.0),
                      ('Air', 1.0),
                      ('Dust', 1.2),
                      ('Ozone', 1.0)):
        set_in(sky, name, val)

    bg.inputs['Strength'].default_value = 1.0
    nt.links.new(sky.outputs[0], bg.inputs['Color'])
    nt.links.new(bg.outputs[0], out.inputs['Surface'])

    # Примечание: Volume Scatter в мире здесь не используется -- при
    # интегрировании вдоль бесконечного луча он гасит и небо, и солнце.
    # Для дымки правильнее ставить box с объёмом вокруг сцены.


def build_lighting():
    c = coll('Lighting')
    scene = bpy.context.scene
    build_world()

    # солнце
    empty = bpy.data.objects.new('Sun_Target', None)
    empty.location = (0.0, 4.0, 1.5)
    c.objects.link(empty)

    R = 60.0
    elev = math.radians(SUN_ELEV)
    azim = math.radians(SUN_AZIM)
    pos = Vector((R * math.cos(elev) * math.sin(azim),
                  -R * math.cos(elev) * math.cos(azim),
                  R * math.sin(elev)))
    ld = bpy.data.lights.new('L_Sun', 'SUN')
    ld.energy = SUN_ENERGY
    ld.angle = SUN_ANGLE
    ld.color = hexcol('#FFF4E0')[:3]
    sun = bpy.data.objects.new('L_Sun', ld)
    sun.location = pos
    c.objects.link(sun)
    con = sun.constraints.new('TRACK_TO')
    con.target = empty
    con.track_axis = 'TRACK_NEGATIVE_Z'
    con.up_axis = 'UP_Y'
    try:
        scene.sun = sun          # используется не всеми версиями сцены
    except Exception:
        pass

    # мягкая подсветка спуска (солнце не достаёт в котлован)
    # (светит вниз, в проём: у Area свет идёт по локальной -Z)
    ad = bpy.data.lights.new('L_PitFill', 'AREA')
    ad.energy = 60.0
    ad.size = 5.0
    ad.color = hexcol('#E6EEF3')[:3]
    fill = bpy.data.objects.new('L_PitFill', ad)
    fill.location = (0.0, 3.20, 4.20)
    fill.rotation_euler = (0.0, 0.0, 0.0)
    c.objects.link(fill)


# =====================================================================
# 12. Камера и рендер
# =====================================================================


def build_camera():
    c = coll('Lighting')
    cd = bpy.data.cameras.new('Cam_Main')
    cd.lens = LENS
    cd.sensor_width = SENSOR
    cd.sensor_fit = 'HORIZONTAL'
    cd.clip_start = 0.05
    cd.clip_end = CLIP_END
    cam = bpy.data.objects.new('Cam_Main', cd)
    cam.location = CAM_POS
    cam.rotation_euler = (CAM_ROT_X, 0.0, 0.0)
    c.objects.link(cam)
    bpy.context.scene.camera = cam
    return cam


def setup_gpu():
    try:
        prefs = bpy.context.preferences.addons['cycles'].preferences
    except Exception:
        return False
    for kind in ('OPTIX', 'CUDA', 'HIP', 'ONEAPI', 'METAL'):
        try:
            prefs.compute_device_type = kind
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type != 'CPU']
            if gpus:
                for d in prefs.devices:
                    d.use = True
                return True
        except Exception:
            continue
    return False


def setup_render():
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = 'PNG'
    scene.unit_settings.system = 'METRIC'
    scene.unit_settings.length_unit = 'METERS'

    cy = scene.cycles
    cy.samples = SAMPLES
    cy.use_denoising = True
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    cy.max_bounces = 6
    cy.glass_bounces = 8
    cy.transmission_bounces = 8
    cy.diffuse_bounces = 4
    cy.glossy_bounces = 4
    cy.transparent_max_bounces = 8
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = 0.02

    has_gpu = setup_gpu()
    cy.device = 'GPU' if has_gpu else 'CPU'
    print('RENDER DEVICE:', cy.device)

    # цветокоррекция
    try:
        scene.view_settings.view_transform = 'AgX'
    except Exception:
        pass
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        try:
            scene.view_settings.look = 'Medium High Contrast'
        except Exception:
            pass
    scene.view_settings.exposure = 0.0


# =====================================================================
# 13. main
# =====================================================================


def main():
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'

    purge_all()
    build_materials()
    build_collections()

    steps = (
        build_canopy,
        build_pit,
        build_ground,
        build_building,
        build_vegetation,
        build_street,
        build_background,
        build_lighting,
        build_camera,
    )
    for fn in steps:
        try:
            fn()
            print('OK:', fn.__name__)
        except Exception as exc:
            print('FAIL:', fn.__name__, exc)

    try:
        setup_render()
        print('OK: setup_render')
    except Exception as exc:
        print('FAIL: setup_render', exc)

    try:
        bpy.context.view_layer.update()
        print('OBJECTS:', len(bpy.data.objects))
    except Exception as exc:
        print('FAIL: update', exc)

    import os
    path = os.environ.get(
        'BLEND_PATH',
        bpy.data.filepath or os.path.join(os.path.expanduser('~'), 'metro_pavilion.blend'))
    bpy.ops.wm.save_as_mainfile(filepath=path)
    print('SAVED:', path)


main()
