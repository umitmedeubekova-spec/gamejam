# -*- coding: utf-8 -*-
"""Станция "Театр имени Мухтара Ауэзова" (Алматинский метрополитен, линия 1).

Параметрический генератор всей архитектуры станции.
Запуск:
    blender --background --python build_station.py
    blender --background --python build_station.py -- --render all
    blender --background --python build_station.py -- --render all --quick
    blender --background --python build_station.py -- --only r1

Все размеры - константы ниже. Единицы - метры, масштаб 1.0.
Ось X - вдоль станции (+X к мозаике, -X к лестнице), Y - поперек, Z - вверх.
Z=0 - уровень пола платформы.
"""

import bpy
import bmesh
import math
import os
import sys
import time

from mathutils import Vector, Matrix

ROOT = os.path.dirname(os.path.abspath(__file__))

try:
    import bake_textures
except Exception as _bake_error:  # печка нужна только для упаковки текстур
    bake_textures = None
    print("[BAKE] module unavailable: %s" % _bake_error)
TEX_DIR = os.path.join(ROOT, "textures")
REN_DIR = os.path.join(ROOT, "renders")
BLEND_PATH = os.path.join(ROOT, "auezov_station.blend")
FONT_PATH = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

ARGS = []
if "--" in sys.argv:
    ARGS = sys.argv[sys.argv.index("--") + 1:]


def arg_value(name, default=None):
    if name in ARGS:
        i = ARGS.index(name)
        if i + 1 < len(ARGS):
            return ARGS[i + 1]
    return default


def has_arg(name):
    return name in ARGS


def side_tag(side):
    if side > 0:
        return "N"
    return "S"


def end_tag(sx):
    if sx > 0:
        return "E"
    return "W"


def rail_tag(off):
    if off < 0:
        return "in"
    return "out"


# ---------------------------------------------------------------- размеры
# Подтвержденные факты
PLATFORM_LEN = 104.0          # длина платформы
PLATFORM_W = 15.2             # ширина платформы
TRACK_AXIS_DIST = 18.1        # расстояние между осями путей
RAIL_GAUGE = 1.52             # колея
PLATFORM_HALF_X = PLATFORM_LEN * 0.5
PLATFORM_HALF_Y = PLATFORM_W * 0.5

# Оценки [E]
HALL_HALF_W = 4.0             # свободная ширина центрального зала 8.0
PYLON_T = 1.8                 # толщина пилона
PYLON_Y_OUT = HALL_HALF_W + PYLON_T      # 5.8
TRACK_WALL_Y = 11.4
CORNICE_Z = 4.9               # линия карниза, пята свода
CROWN_Z = 8.0                 # замок свода зала (по фото ниже 8.4)

OPEN_PITCH = 6.0
OPEN_W = 3.6
OPEN_JAMB_Z = 3.05
OPEN_RISE = 1.10              # замок арки 4.15
OPEN_KEYS = 13                # проемов на сторону, центры 6k
N_PYLON = 12                  # промежуточных пилонов на сторону
END_MASS_X = 37.8             # от |x| = 37.8 до 52.0 - сплошная стена
SIDE_HALL_END_X = 56.0

PLINTH_H = 0.32               # черный цоколь пилона
ARCHIVOLT_W = 0.34
ARCHIVOLT_D = 0.10

TRACK_AXIS_Y = TRACK_AXIS_DIST * 0.5     # 9.05
BED_Z = -1.35
RAIL_HEAD_Z = -1.10
SLEEPER_TOP_Z = -1.25
SLEEPER_STEP = 0.65
TRACK_END_X = 58.0

TACTILE_W = 0.5
TACTILE_INSET = 0.1
TACTILE_Y0 = PLATFORM_HALF_Y - TACTILE_INSET - TACTILE_W   # 7.0
DARK_BAND_W = 0.5

ROUNDEL_D = 1.60
ROUNDEL_Z = 2.60
ROSETTE_D = 0.8
ROSETTE_Z = 3.30
SPANDREL_D = 0.38
SPANDREL_Z = 3.72

CHANDELIER_X0 = -48.0
CHANDELIER_STEP = 12.0
CHANDELIER_N = 9
CHANDELIER_BOTTOM_Z = 6.0

MOSAIC_W = 5.6
MOSAIC_BOTTOM_Z = 0.4
MOSAIC_SPRING_Z = 2.85
MOSAIC_ARCH_R = MOSAIC_W * 0.5
MOSAIC_CROWN_Z = MOSAIC_SPRING_Z + MOSAIC_ARCH_R    # 5.65
NICHE_DEPTH = 0.25
MOSAIC_BAND_W = 0.5

STAIR_OPEN_W = 5.0
STAIR_OPEN_JAMB_Z = 2.8
STAIR_OPEN_RISE = 1.4         # замок 4.2
STAIR_RISE = 0.15
STAIR_TREAD = 0.32
STAIR_FLIGHT_STEPS = 9
STAIR_LANDING_LEN = 2.2
STAIR_X0 = -PLATFORM_HALF_X - 0.35
STAIR_SHAFT_END_X = -66.4
STAIR_VAULT_SPRING_Z = 3.3
STAIR_VAULT_CROWN_Z = 4.2

FRIEZE_TILE = 2.2             # 4 мотива по 0.55

# ---------------------------------------------------------------- утилиты
SCENE = None
COLL = {}
M = {}
MESH_OBJECTS = []


def get_coll(name):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def setup_collections():
    for n in ["Structure", "Pylons", "Floor", "Vaults", "Cornices",
              "Tracks", "Stairs", "MosaicEnd", "Lighting", "Decor",
              "Cameras", "SectionCut"]:
        COLL[n] = get_coll(n)


def link_only(ob, coll):
    for c in list(ob.users_collection):
        c.objects.unlink(ob)
    coll.objects.link(ob)


def box_geo(sx, sy, sz, cx=0.0, cy=0.0, cz=0.0):
    x0 = cx - sx * 0.5
    x1 = cx + sx * 0.5
    y0 = cy - sy * 0.5
    y1 = cy + sy * 0.5
    z0 = cz - sz * 0.5
    z1 = cz + sz * 0.5
    v = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
         (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
    f = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
         (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    return v, f


def lathe_geo(profile, seg=24, closed=False):
    """Поворот профиля (r,z) вокруг Z. Замкнутый профиль - тор."""
    rings = []
    verts = []
    for (r, z) in profile:
        if abs(r) < 1e-9:
            rings.append(("pole", len(verts)))
            verts.append((0.0, 0.0, z))
        else:
            idx = len(verts)
            for i in range(seg):
                a = 2.0 * math.pi * i / seg
                verts.append((r * math.cos(a), r * math.sin(a), z))
            rings.append(("ring", idx))
    faces = []
    count = len(rings)
    if closed:
        limit = count
    else:
        limit = count - 1
    for k in range(limit):
        t0, i0 = rings[k]
        t1, i1 = rings[(k + 1) % count]
        if t0 == "ring" and t1 == "ring":
            for i in range(seg):
                j = (i + 1) % seg
                faces.append((i0 + i, i0 + j, i1 + j, i1 + i))
        elif t0 == "pole" and t1 == "ring":
            for i in range(seg):
                j = (i + 1) % seg
                faces.append((i0, i1 + j, i1 + i))
        elif t0 == "ring" and t1 == "pole":
            for i in range(seg):
                j = (i + 1) % seg
                faces.append((i0 + i, i0 + j, i1))
    if not closed:
        # заглушки на торцах, если радиус больше нуля
        for k in (0, count - 1):
            t, i = rings[k]
            if t == "ring":
                r, z = profile[k]
                c = len(verts)
                verts.append((0.0, 0.0, z))
                for i2 in range(seg):
                    j = (i2 + 1) % seg
                    faces.append((i + i2, i + j, c))
    return verts, faces


def torus_geo(R, r, smaj=48, smin=10):
    prof = []
    for i in range(smin):
        a = 2.0 * math.pi * i / smin
        prof.append((R + r * math.cos(a), r * math.sin(a)))
    return lathe_geo(prof, seg=smaj, closed=True)


class MB:
    """Простой накопитель геометрии одного объекта."""

    def __init__(self):
        self.v = []
        self.f = []
        self.m = []
        self.sm = []
        self.uv = []
        self.has_uv = False

    def add(self, verts, faces, mat=0, smooth=False, matrix=None, uvs=None):
        base = len(self.v)
        if matrix is None:
            for p in verts:
                self.v.append(Vector(p))
        else:
            for p in verts:
                self.v.append(matrix @ Vector(p))
        for fc in faces:
            self.f.append(tuple(base + i for i in fc))
            self.m.append(mat)
            self.sm.append(smooth)
        if uvs is not None:
            self.has_uv = True
            self.uv.extend(uvs)
        else:
            self.uv.extend([(0.0, 0.0)] * len(verts))
        return base

    def quad(self, a, b, c, d, mat=0, smooth=False, uvs=None):
        base = len(self.v)
        for p in (a, b, c, d):
            self.v.append(Vector(p))
        self.f.append((base, base + 1, base + 2, base + 3))
        self.m.append(mat)
        self.sm.append(smooth)
        if uvs is None:
            self.uv.extend([(0.0, 0.0)] * 4)
        else:
            self.has_uv = True
            self.uv.extend(uvs)

    def box(self, sx, sy, sz, cx=0.0, cy=0.0, cz=0.0, mat=0, matrix=None):
        v, f = box_geo(sx, sy, sz, cx, cy, cz)
        self.add(v, f, mat, matrix=matrix)

    def bar(self, p0, p1, w, h, mat=0):
        p0 = Vector(p0)
        p1 = Vector(p1)
        d = p1 - p0
        L = d.length
        if L < 1e-6:
            return
        q = d.to_track_quat('X', 'Z')
        mtx = Matrix.Translation((p0 + p1) * 0.5) @ q.to_matrix().to_4x4()
        self.box(L, w, h, mat=mat, matrix=mtx)

    def build(self, name, coll, mats, smooth_all=False):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        for i, poly in enumerate(me.polygons):
            if i < len(self.m):
                poly.material_index = self.m[i]
                poly.use_smooth = self.sm[i] or smooth_all
        me.validate(verbose=False)
        me.update()
        for m in mats:
            me.materials.append(m)
        if self.has_uv:
            layer = me.uv_layers.new(name="UVMap")
            for poly in me.polygons:
                for li in poly.loop_indices:
                    vi = me.loops[li].vertex_index
                    layer.data[li].uv = self.uv[vi]
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        MESH_OBJECTS.append(ob)
        return ob


def recalc_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()


def bevel_edges(ob, width=0.012, segments=2):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    try:
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges),
                        offset=width, offset_type='OFFSET', segments=segments,
                        profile=0.5, affect='EDGES', clamp_overlap=True)
    except TypeError:
        bmesh.ops.bevel(bm, geom=list(bm.verts) + list(bm.edges),
                        offset=width, segments=segments, affect='EDGES')
    bm.to_mesh(ob.data)
    bm.free()


def prism_x(profile, x0, x1):
    """Профиль (y,z) выдавлен вдоль X, замкнутый контур."""
    n = len(profile)
    v = []
    for (y, z) in profile:
        v.append((x0, y, z))
    for (y, z) in profile:
        v.append((x1, y, z))
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((i, j, n + j, n + i))
    f.append(tuple(range(n - 1, -1, -1)))
    f.append(tuple(range(n, 2 * n)))
    return v, f


def grid_surface(rows):
    """rows - список линий (список точек). Возвращает общие вершины и квады."""
    verts = []
    index = []
    for row in rows:
        line = []
        for p in row:
            line.append(len(verts))
            verts.append(tuple(p))
        index.append(line)
    faces = []
    for i in range(len(index) - 1):
        for j in range(len(index[i]) - 1):
            a = index[i][j]
            b = index[i][j + 1]
            c = index[i + 1][j + 1]
            d = index[i + 1][j]
            faces.append((a, b, c, d))
    return verts, faces


# ---------------------------------------------------------------- материалы
def new_material(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    return m, nt, bsdf


def mix_color(nt, color, fac=1.0):
    node = nt.nodes.new("ShaderNodeMix")
    node.data_type = 'RGBA'
    node.blend_type = 'MIX'
    node.inputs[0].default_value = fac
    node.inputs[6].default_value = (color[0], color[1], color[2], 1.0)
    node.inputs[7].default_value = (color[0], color[1], color[2], 1.0)
    return node


def mat_simple(name, color, rough=0.5, metallic=0.0, emission=None,
               emis_strength=0.0, ior=1.45, transmission=0.0):
    m, nt, b = new_material(name)
    b.inputs["Base Color"].default_value = (color[0], color[1], color[2], 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    b.inputs["IOR"].default_value = ior
    if transmission > 0.0:
        b.inputs["Transmission Weight"].default_value = transmission
    if emission is not None:
        b.inputs["Emission Color"].default_value = (emission[0], emission[1],
                                                    emission[2], 1.0)
        b.inputs["Emission Strength"].default_value = emis_strength
    return m


def mat_stone(name, color1, color2, mortar, brick_w, course_h, rough=0.55,
              bump=0.25):
    m, nt, b = new_material(name)
    coord = nt.nodes.new("ShaderNodeTexCoord")
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.offset = 0.5
    brick.offset_frequency = 1
    brick.inputs["Color1"].default_value = (color1[0], color1[1], color1[2], 1)
    brick.inputs["Color2"].default_value = (color2[0], color2[1], color2[2], 1)
    brick.inputs["Mortar"].default_value = (mortar[0], mortar[1], mortar[2], 1)
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Mortar Smooth"].default_value = 0.1
    brick.inputs["Brick Width"].default_value = brick_w
    brick.inputs["Row Height"].default_value = course_h
    nt.links.new(coord.outputs["UV"], brick.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 40.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.6
    nt.links.new(coord.outputs["UV"], noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (0.82, 0.82, 0.82, 1)
    ramp.color_ramp.elements[1].position = 0.7
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = 'RGBA'
    mul.blend_type = 'MULTIPLY'
    mul.inputs[0].default_value = 0.55
    nt.links.new(brick.outputs["Color"], mul.inputs[6])
    nt.links.new(ramp.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    bumpn = nt.nodes.new("ShaderNodeBump")
    bumpn.inputs["Strength"].default_value = bump
    bumpn.inputs["Distance"].default_value = 0.006
    try:
        nt.links.new(brick.outputs["Fac"], bumpn.inputs["Height"])
    except Exception:
        nt.links.new(noise.outputs["Fac"], bumpn.inputs["Height"])
    nt.links.new(bumpn.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_mosaic(name, filename):
    """Мозаика: фото панно плюс мелкая сетка тессер 0.02 м."""
    m = mat_image(name, filename, rough=0.18, bump=0.35, bump_dist=0.005)
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    coord = nt.nodes.new("ShaderNodeUVMap")
    coord.uv_map = "UVMap"
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Color1"].default_value = (0.8, 0.8, 0.8, 1)
    brick.inputs["Color2"].default_value = (1.0, 1.0, 1.0, 1)
    brick.inputs["Mortar"].default_value = (0.0, 0.0, 0.0, 1)
    brick.inputs["Mortar Size"].default_value = 0.0004
    brick.inputs["Brick Width"].default_value = 0.0036
    brick.inputs["Row Height"].default_value = 0.0036
    nt.links.new(coord.outputs["UV"], brick.inputs["Vector"])
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.35
    bmp.inputs["Distance"].default_value = 0.001
    nt.links.new(brick.outputs["Color"], bmp.inputs["Height"])
    if len(b.inputs["Normal"].links) > 0:
        first = b.inputs["Normal"].links[0].from_node
        nt.links.remove(b.inputs["Normal"].links[0])
        nt.links.new(first.outputs["Normal"], bmp.inputs["Normal"])
    nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_image(name, filename, rough=0.25, bump=0.3, bump_dist=0.02,
              emis=0.0, scale_uv=(1.0, 1.0)):
    m, nt, b = new_material(name)
    img = bpy.data.images.load(os.path.join(TEX_DIR, filename),
                               check_existing=True)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    tex.interpolation = 'Cubic'
    uvn = nt.nodes.new("ShaderNodeUVMap")
    uvn.uv_map = "UVMap"
    nt.links.new(uvn.outputs["UV"], tex.inputs["Vector"])
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = rough
    if emis > 0.0:
        b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emis
    if bump > 0.0:
        bmp = nt.nodes.new("ShaderNodeBump")
        bmp.inputs["Strength"].default_value = bump
        bmp.inputs["Distance"].default_value = bump_dist
        nt.links.new(tex.outputs["Color"], bmp.inputs["Height"])
        nt.links.new(bmp.outputs["Normal"], b.inputs["Normal"])
    return m


def make_materials():
    # цвета заданы в линейном пространстве (пересчет из sRGB-палитры ТЗ)
    M["wall"] = mat_stone("M_WallLimestone", (0.620, 0.515, 0.350),
                          (0.575, 0.470, 0.310), (0.300, 0.240, 0.155),
                          0.55, 0.28, rough=0.55, bump=0.32)
    M["stone_light"] = mat_stone("M_StoneLight", (0.660, 0.560, 0.395),
                                 (0.615, 0.515, 0.350), (0.350, 0.285, 0.195),
                                 0.50, 0.28, rough=0.52, bump=0.25)
    M["cornice"] = mat_simple("M_Cornice", (0.600, 0.490, 0.305), rough=0.5)
    M["plaster"] = mat_simple("M_VaultPlaster", (0.860, 0.850, 0.825),
                              rough=0.9)
    M["granite_black"] = mat_simple("M_GraniteBlack", (0.012, 0.011, 0.010),
                                    rough=0.16, metallic=0.0)
    M["granite_track"] = mat_simple("M_GraniteTrackWall",
                                    (0.070, 0.062, 0.053), rough=0.18)
    M["granite_dark"] = mat_simple("M_GraniteDarkBrown", (0.040, 0.026, 0.015),
                                   rough=0.14)
    M["floor"] = mat_stone("M_FloorGranite", (0.445, 0.345, 0.255),
                           (0.390, 0.300, 0.215), (0.060, 0.044, 0.030),
                           1.0, 1.0, rough=0.14, bump=0.8)
    bs = M["floor"].node_tree.nodes["Principled BSDF"]
    bs.inputs["Coat Weight"].default_value = 0.18
    bs.inputs["Coat Roughness"].default_value = 0.05
    M["floor_orn"] = mat_image("M_FloorOrnament", "floor_ornament.png",
                               rough=0.10, bump=0.12, bump_dist=0.002)
    bs = M["floor_orn"].node_tree.nodes["Principled BSDF"]
    bs.inputs["Coat Weight"].default_value = 0.15
    M["tactile"] = mat_simple("M_TactileYellow", (0.520, 0.400, 0.070),
                              rough=0.58)
    M["rail"] = mat_simple("M_RailSteel", (0.30, 0.29, 0.27), rough=0.30,
                           metallic=1.0)
    M["concrete"] = mat_simple("M_Concrete", (0.035, 0.033, 0.030), rough=0.92)
    M["sleeper"] = mat_simple("M_SleeperConcrete", (0.052, 0.047, 0.041),
                              rough=0.9)
    M["third_cover"] = mat_simple("M_ThirdRailCover", (0.220, 0.160, 0.020),
                                  rough=0.5)
    M["steel"] = mat_simple("M_Steel", (0.55, 0.55, 0.57), rough=0.28,
                            metallic=1.0)
    M["bronze"] = mat_simple("M_Bronze", (0.300, 0.180, 0.060), rough=0.32,
                             metallic=1.0)
    M["gold"] = mat_simple("M_Gold", (0.500, 0.300, 0.080), rough=0.25,
                           metallic=1.0)
    M["bulb"] = mat_simple("M_BulbFrosted", (1.0, 0.93, 0.80), rough=0.45,
                           emission=(1.0, 0.87, 0.70), emis_strength=28.0)
    M["crystal"] = mat_simple("M_Crystal", (1.0, 0.98, 0.94), rough=0.04,
                              transmission=0.95, ior=1.5)
    M["redglass"] = mat_simple("M_RedGlass", (0.42, 0.03, 0.02), rough=0.08,
                               transmission=0.5, emission=(0.8, 0.05, 0.02),
                               emis_strength=1.6)
    M["mosaic"] = mat_mosaic("M_Mosaic", "mosaic_r6.png")
    M["roundel3"] = mat_image("M_RoundelR3", "roundel_r3.png", rough=0.5,
                              bump=0.4, bump_dist=0.025)
    M["roundel4"] = mat_image("M_RoundelR4", "roundel_r4.png", rough=0.5,
                              bump=0.4, bump_dist=0.025)
    M["rosette"] = mat_image("M_Rosette", "rosette_r7.png", rough=0.5,
                             bump=0.45, bump_dist=0.02)
    M["frieze"] = mat_image("M_Frieze", "frieze.png", rough=0.5, bump=0.4,
                            bump_dist=0.012)
    M["sill"] = mat_simple("M_MarbleSill", (0.55, 0.48, 0.38), rough=0.25)
    M["sign_blue"] = mat_simple("M_SignBlue", (0.004, 0.020, 0.220),
                                rough=0.35, emission=(0.010, 0.060, 0.560),
                                emis_strength=1.6)
    M["sign_white"] = mat_simple("M_SignWhite", (0.70, 0.72, 0.75), rough=0.4,
                                 emission=(0.9, 0.93, 1.0), emis_strength=2.0)
    M["black"] = mat_simple("M_Black", (0.006, 0.006, 0.006), rough=0.95)
    M["lum_glass"] = mat_simple("M_LuminaireGlass", (1.0, 0.92, 0.78),
                                rough=0.4, emission=(1.0, 0.87, 0.70),
                                emis_strength=6.0)
    M["metal_dark"] = mat_simple("M_MetalDark", (0.08, 0.08, 0.08),
                                 rough=0.35, metallic=0.8)
    M["camera_body"] = mat_simple("M_CameraBody", (0.60, 0.59, 0.56),
                                  rough=0.45)


# ---------------------------------------------------------------- каркас
def build_floor():
    mb = MB()
    mb.box(PLATFORM_LEN, PLATFORM_W, 0.35, 0.0, 0.0, -0.175,
           mat=0)
    ob = mb.build("Floor_Main", COLL["Floor"], [M["floor"]])
    recalc_normals(ob)

    # темные полосы у тактильной плитки и у пилонов
    mb = MB()
    for sy in (-1, 1):
        y0 = sy * (TACTILE_Y0 - DARK_BAND_W)
        y1 = sy * TACTILE_Y0
        mb.quad((-PLATFORM_HALF_X, y0, 0.002),
                (PLATFORM_HALF_X, y0, 0.002),
                (PLATFORM_HALF_X, y1, 0.002),
                (-PLATFORM_HALF_X, y1, 0.002), mat=0)
        y2 = sy * (HALL_HALF_W - 0.35)
        y3 = sy * HALL_HALF_W
        mb.quad((-PLATFORM_HALF_X, y2, 0.002),
                (PLATFORM_HALF_X, y2, 0.002),
                (PLATFORM_HALF_X, y3, 0.002),
                (-PLATFORM_HALF_X, y3, 0.002), mat=0)
    ob = mb.build("Floor_DarkBands", COLL["Floor"], [M["granite_dark"]])
    recalc_normals(ob)

    # тактильная плитка: основа и ребра
    mb = MB()
    for sy in (-1, 1):
        ya = sy * TACTILE_Y0
        yb = sy * (TACTILE_Y0 + TACTILE_W)
        mb.quad((-PLATFORM_HALF_X, ya, 0.004),
                (PLATFORM_HALF_X, ya, 0.004),
                (PLATFORM_HALF_X, yb, 0.004),
                (-PLATFORM_HALF_X, yb, 0.004), mat=0)
        for i in range(6):
            yc = TACTILE_Y0 + 0.055 + i * 0.078
            mb.box(PLATFORM_LEN, 0.036, 0.007, 0.0, sy * yc, 0.0075, mat=0)
    ob = mb.build("Tactile_Strips", COLL["Floor"], [M["tactile"]])
    recalc_normals(ob)

    # орнаментальные панно по оси зала (крупное - у мозаики)
    mb = MB()
    uvs = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for cx in (-49.0, -25.0, -1.0, 23.0, 47.0):
        mb.quad((cx - 2.5, -2.5, 0.003), (cx + 2.5, -2.5, 0.003),
                (cx + 2.5, 2.5, 0.003), (cx - 2.5, 2.5, 0.003), mat=0,
                uvs=uvs)
    ob = mb.build("Floor_Ornament", COLL["Floor"], [M["floor_orn"]])
    recalc_normals(ob)


def pylon_face_y(side):
    return side * HALL_HALF_W


def build_arcade():
    half = OPEN_W * 0.5
    for side in (1, -1):
        tag = side_tag(side)
        y_in = side * HALL_HALF_W
        y_out = side * PYLON_Y_OUT

        # арки над проемами
        for k in range(OPEN_KEYS):
            cx = OPEN_PITCH * (k - (OPEN_KEYS - 1) * 0.5)
            n = 33
            xs = [cx - half + OPEN_W * i / (n - 1) for i in range(n)]
            zb = [OPEN_JAMB_Z + OPEN_RISE *
                  math.sqrt(max(0.0, 1.0 - ((x - cx) / half) ** 2)) for x in xs]
            z1 = CORNICE_Z
            mb = MB()
            v = []
            for i in range(n):
                v.append((xs[i], y_in, zb[i]))
            for i in range(n):
                v.append((xs[i], y_in, z1))
            for i in range(n):
                v.append((xs[i], y_out, zb[i]))
            for i in range(n):
                v.append((xs[i], y_out, z1))
            f = []
            for i in range(n - 1):
                f.append((i, i + 1, n + i + 1, n + i))
                f.append((2 * n + i, 3 * n + i, 3 * n + i + 1, 2 * n + i + 1))
                f.append((i, 2 * n + i, 2 * n + i + 1, i + 1))
                f.append((n + i, n + i + 1, 3 * n + i + 1, 3 * n + i))
            f.append((0, 2 * n, 3 * n, n))
            f.append((n - 1, 2 * n - 1, 4 * n - 1, 3 * n - 1))
            mb.add(v, f, mat=0)
            ob = mb.build("Arch_%s_%02d" % (tag, k), COLL["Pylons"],
                          [M["wall"]])
            recalc_normals(ob)

        # промежуточные пилоны и их цоколи
        for j in range(N_PYLON):
            px = -OPEN_PITCH * (OPEN_KEYS - 1) * 0.5 + OPEN_PITCH * 0.5 + \
                OPEN_PITCH * j
            mb = MB()
            mb.box(OPEN_PITCH - OPEN_W, PYLON_T, CORNICE_Z,
                   0, 0, 0)
            ob = mb.build("Pylon_%s_%02d" % (tag, j + 1), COLL["Pylons"],
                          [M["wall"]])
            ob.data.transform(Matrix.Translation((px, side * (HALL_HALF_W +
                                                              PYLON_T * 0.5),
                                                  CORNICE_Z * 0.5)))
            bevel_edges(ob, 0.014, 2)
            recalc_normals(ob)

            mb = MB()
            mb.box(OPEN_PITCH - OPEN_W + 0.06, PYLON_T + 0.06, PLINTH_H,
                   0, 0, 0)
            ob = mb.build("Plinth_%s_%02d" % (tag, j + 1), COLL["Pylons"],
                          [M["granite_black"]])
            ob.data.transform(Matrix.Translation((px, side * (HALL_HALF_W +
                                                              PYLON_T * 0.5),
                                                  PLINTH_H * 0.5)))
            bevel_edges(ob, 0.008, 2)
            recalc_normals(ob)

        # сплошные торцевые массивы
        for sx in (-1, 1):
            x0 = sx * END_MASS_X
            x1 = sx * PLATFORM_HALF_X
            cx = (x0 + x1) * 0.5
            L = abs(x1 - x0)
            name = "EndMass_%s_%s" % (tag, end_tag(sx))
            mb = MB()
            mb.box(L, PYLON_T, CORNICE_Z, 0, 0, 0)
            ob = mb.build(name, COLL["Pylons"], [M["wall"]])
            ob.data.transform(Matrix.Translation((cx, side * (HALL_HALF_W +
                                                              PYLON_T * 0.5),
                                                  CORNICE_Z * 0.5)))
            bevel_edges(ob, 0.014, 2)
            recalc_normals(ob)

            mb = MB()
            mb.box(L + 0.04, PYLON_T + 0.06, PLINTH_H, 0, 0, 0)
            ob = mb.build(name + "_Plinth", COLL["Pylons"],
                          [M["granite_black"]])
            ob.data.transform(Matrix.Translation((cx, side * (HALL_HALF_W +
                                                              PYLON_T * 0.5),
                                                  PLINTH_H * 0.5)))
            recalc_normals(ob)

        # архивольты на обеих гранях
        for k in range(OPEN_KEYS):
            cx = OPEN_PITCH * (k - (OPEN_KEYS - 1) * 0.5)
            path = []
            normals = []
            path.append((cx - half, PLINTH_H))
            normals.append((-1.0, 0.0))
            path.append((cx - half, OPEN_JAMB_Z))
            normals.append((-1.0, 0.0))
            for i in range(1, 24):
                t = math.pi - math.pi * i / 24.0
                x = cx + half * math.cos(t)
                z = OPEN_JAMB_Z + OPEN_RISE * math.sin(t)
                path.append((x, z))
                nx = math.cos(t) / half
                nz = math.sin(t) / OPEN_RISE
                ln = math.sqrt(nx * nx + nz * nz)
                normals.append((nx / ln, nz / ln))
            path.append((cx + half, OPEN_JAMB_Z))
            normals.append((1.0, 0.0))
            path.append((cx + half, PLINTH_H))
            normals.append((1.0, 0.0))

            for face in ("A", "B"):
                if face == "A":
                    y_wall = y_in
                    y_proj = y_in - side * ARCHIVOLT_D
                else:
                    y_wall = y_out
                    y_proj = y_out + side * ARCHIVOLT_D
                mb = MB()
                w = ARCHIVOLT_W
                inner = []
                outer = []
                for (p, nn) in zip(path, normals):
                    inner.append((p[0], p[1]))
                    outer.append((p[0] + nn[0] * w, p[1] + nn[1] * w))
                for i in range(len(path) - 1):
                    a = inner[i]
                    b = inner[i + 1]
                    c = outer[i + 1]
                    d = outer[i]
                    mb.quad((a[0], y_proj, a[1]), (b[0], y_proj, b[1]),
                            (c[0], y_proj, c[1]), (d[0], y_proj, d[1]))
                    mb.quad((d[0], y_wall, d[1]), (c[0], y_wall, c[1]),
                            (c[0], y_proj, c[1]), (d[0], y_proj, d[1]))
                    mb.quad((a[0], y_wall, a[1]), (b[0], y_wall, b[1]),
                            (b[0], y_proj, b[1]), (a[0], y_proj, a[1]))
                # торцы
                for idx in (0, len(path) - 1):
                    a = inner[idx]
                    d = outer[idx]
                    mb.quad((a[0], y_wall, a[1]), (d[0], y_wall, d[1]),
                            (d[0], y_proj, d[1]), (a[0], y_proj, a[1]))
                ob = mb.build("Archivolt_%s_%02d_%s" % (tag, k, face),
                              COLL["Pylons"], [M["stone_light"]])
                recalc_normals(ob)

            # замковый камень
            for face in ("A", "B"):
                if face == "A":
                    y_wall = y_in
                    y_proj = y_in - side * 0.10
                else:
                    y_wall = y_out
                    y_proj = y_out + side * 0.10
                mb = MB()
                zc = OPEN_JAMB_Z + OPEN_RISE + 0.32
                cy = (y_wall + y_proj) * 0.5
                mtx = Matrix.Translation((cx, cy, zc)) @ \
                    Matrix.Rotation(math.radians(45), 4, 'Y')
                mb.box(0.30, abs(y_proj - y_wall), 0.36, mat=0, matrix=mtx)
                ob = mb.build("Keystone_%s_%02d_%s" % (tag, k, face),
                              COLL["Pylons"], [M["stone_light"]])
                recalc_normals(ob)


def central_vault_z(y):
    t = max(0.0, 1.0 - (y / HALL_HALF_W) ** 2)
    return CORNICE_Z + (CROWN_Z - CORNICE_Z) * math.sqrt(t)


P2_A = 6.2
P2_B = -0.0893
P2_C = -0.1977


def side_vault_z(y):
    ay = abs(y) - 8.6
    return P2_A + P2_B * ay + P2_C * ay * ay


def build_vaults():
    # свод центрального зала
    ys = [-HALL_HALF_W + 2.0 * HALL_HALF_W * i / 64.0 for i in range(65)]
    xs = [-PLATFORM_HALF_X + PLATFORM_LEN * i / 52.0 for i in range(53)]
    rows = []
    for x in xs:
        rows.append([(x, y, central_vault_z(y)) for y in ys])
    v, f = grid_surface(rows)
    mb = MB()
    mb.add(v, f, mat=0, smooth=True)
    ob = mb.build("Vault_Central", COLL["Vaults"], [M["plaster"]])
    recalc_normals(ob)

    # своды боковых залов
    for side in (1, -1):
        tag = side_tag(side)
        ys = [PYLON_Y_OUT + (TRACK_WALL_Y - PYLON_Y_OUT) * i / 48.0
              for i in range(49)]
        xs = [-SIDE_HALL_END_X + 2 * SIDE_HALL_END_X * i / 56.0
              for i in range(57)]
        rows = []
        for x in xs:
            rows.append([(x, side * y, side_vault_z(y)) for y in ys])
        v, f = grid_surface(rows)
        mb = MB()
        mb.add(v, f, mat=0, smooth=True)
        ob = mb.build("Vault_%s" % tag, COLL["Vaults"], [M["plaster"]])
        recalc_normals(ob)


def build_cornices():
    # карниз и фриз вдоль рядов пилонов (со стороны зала)
    prof = [(4.00, 4.62), (3.66, 4.62), (3.60, 4.70), (3.60, 4.84),
            (3.66, 4.90), (4.00, 4.90)]
    for side in (1, -1):
        tag = side_tag(side)
        pr = [(side * y, z) for (y, z) in prof]
        v, f = prism_x(pr, -PLATFORM_HALF_X, PLATFORM_HALF_X)
        mb = MB()
        mb.add(v, f, mat=0)
        ob = mb.build("Cornice_%s" % tag, COLL["Cornices"], [M["cornice"]])
        recalc_normals(ob)

        # фриз на стене
        mb = MB()
        y = side * (HALL_HALF_W - 0.012)
        nseg = 52
        z0, z1 = 4.30, 4.62
        for i in range(nseg):
            xa = -PLATFORM_HALF_X + PLATFORM_LEN * i / nseg
            xb = -PLATFORM_HALF_X + PLATFORM_LEN * (i + 1) / nseg
            ua = xa / FRIEZE_TILE
            ub = xb / FRIEZE_TILE
            if side > 0:
                mb.quad((xa, y, z0), (xb, y, z0), (xb, y, z1), (xa, y, z1),
                        mat=0, uvs=[(ua, 0), (ub, 0), (ub, 1), (ua, 1)])
            else:
                mb.quad((xa, y, z0), (xa, y, z1), (xb, y, z1), (xb, y, z0),
                        mat=0, uvs=[(ua, 0), (ua, 1), (ub, 1), (ub, 0)])
        ob = mb.build("Frieze_%s" % tag, COLL["Cornices"], [M["frieze"]])
        recalc_normals(ob)

    # карниз и фриз путевых стен
    prof_t = [(11.40, 4.08), (11.14, 4.16), (11.14, 4.34), (11.40, 4.40)]
    for side in (1, -1):
        tag = side_tag(side)
        pr = [(side * y, z) for (y, z) in prof_t]
        v, f = prism_x(pr, -SIDE_HALL_END_X, SIDE_HALL_END_X)
        mb = MB()
        mb.add(v, f, mat=0)
        ob = mb.build("CorniceTrack_%s" % tag, COLL["Cornices"],
                      [M["cornice"]])
        recalc_normals(ob)

        mb = MB()
        y = side * (TRACK_WALL_Y - 0.015)
        nseg = 56
        z0, z1 = 3.72, 4.06
        for i in range(nseg):
            xa = -SIDE_HALL_END_X + 2 * SIDE_HALL_END_X * i / nseg
            xb = -SIDE_HALL_END_X + 2 * SIDE_HALL_END_X * (i + 1) / nseg
            ua = xa / FRIEZE_TILE
            ub = xb / FRIEZE_TILE
            if side > 0:
                mb.quad((xa, y, z0), (xb, y, z0), (xb, y, z1), (xa, y, z1),
                        mat=0, uvs=[(ua, 0), (ub, 0), (ub, 1), (ua, 1)])
            else:
                mb.quad((xa, y, z0), (xa, y, z1), (xb, y, z1), (xb, y, z0),
                        mat=0, uvs=[(ua, 0), (ua, 1), (ub, 1), (ub, 0)])
        ob = mb.build("FriezeTrack_%s" % tag, COLL["Cornices"],
                      [M["frieze"]])
        recalc_normals(ob)


def build_end_walls():
    # мозаичный торец X = +52
    x0 = PLATFORM_HALF_X
    ys = [-HALL_HALF_W + 2.0 * HALL_HALF_W * i / 64.0 for i in range(65)]

    def hole_top(y):
        if abs(y) > MOSAIC_ARCH_R:
            return -1.0
        return MOSAIC_SPRING_Z + math.sqrt(max(0.0,
                                              MOSAIC_ARCH_R ** 2 - y * y))

    mb = MB()
    # средняя часть над нишей
    cols = [-MOSAIC_ARCH_R + 2.0 * MOSAIC_ARCH_R * i / 64.0
            for i in range(65)]
    # строим по столбцам
    for i in range(len(cols) - 1):
        ya, yb = cols[i], cols[i + 1]
        mb.quad((x0, ya, hole_top(ya)), (x0, yb, hole_top(yb)),
                (x0, yb, central_vault_z(yb)), (x0, ya, central_vault_z(ya)))
    # боковые части
    for (ya, yb) in [(-HALL_HALF_W, -MOSAIC_ARCH_R),
                     (MOSAIC_ARCH_R, HALL_HALF_W)]:
        n = 12
        for i in range(n):
            a = ya + (yb - ya) * i / n
            b = ya + (yb - ya) * (i + 1) / n
            mb.quad((x0, a, 0.0), (x0, b, 0.0),
                    (x0, b, central_vault_z(b)), (x0, a, central_vault_z(a)))
    # подоконная часть под нишей
    mb.quad((x0, -MOSAIC_ARCH_R, 0.0), (x0, MOSAIC_ARCH_R, 0.0),
            (x0, MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z),
            (x0, -MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z))
    ob = mb.build("Wall_MosaicEnd", COLL["MosaicEnd"], [M["stone_light"]])
    recalc_normals(ob)

    # откос ниши, подоконник, задняя стенка
    path = []
    path.append((-MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z))
    path.append((-MOSAIC_ARCH_R, MOSAIC_SPRING_Z))
    for i in range(1, 33):
        t = math.pi - math.pi * i / 32.0
        path.append((MOSAIC_ARCH_R * math.cos(t),
                     MOSAIC_SPRING_Z + MOSAIC_ARCH_R * math.sin(t)))
    path.append((MOSAIC_ARCH_R, MOSAIC_SPRING_Z))
    path.append((MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z))
    mb = MB()
    for i in range(len(path) - 1):
        a = path[i]
        b = path[i + 1]
        mb.quad((x0, a[0], a[1]), (x0, b[0], b[1]),
                (x0 + NICHE_DEPTH, b[0], b[1]), (x0 + NICHE_DEPTH, a[0], a[1]))
    mb.quad((x0, -MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z),
            (x0, MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z),
            (x0 + NICHE_DEPTH, MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z),
            (x0 + NICHE_DEPTH, -MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z))
    ob = mb.build("Niche_Reveal", COLL["MosaicEnd"], [M["stone_light"]])
    recalc_normals(ob)

    # мраморный подоконник под нишей
    mb = MB()
    mb.box(0.16, 2.0 * MOSAIC_ARCH_R + 0.06, 0.42, x0 + 0.02, 0.0, 0.21,
           mat=0)
    ob = mb.build("Mosaic_Sill", COLL["MosaicEnd"], [M["sill"]])
    recalc_normals(ob)

    # мозаика
    mb = MB()
    xm = x0 + NICHE_DEPTH - 0.01
    y_a, y_b = -MOSAIC_ARCH_R, MOSAIC_ARCH_R
    z_a, z_b = MOSAIC_BOTTOM_Z, MOSAIC_CROWN_Z
    mb.quad((xm, y_a, z_a), (xm, y_b, z_a), (xm, y_b, z_b), (xm, y_a, z_b),
            mat=0, uvs=[(0, 0), (1, 0), (1, 1), (0, 1)])
    ob = mb.build("Mosaic_Panel", COLL["MosaicEnd"], [M["mosaic"]])
    recalc_normals(ob)

    # каменная арка вокруг ниши
    mb = MB()
    def frame(points, normals, w, depth):
        inner = []
        outer = []
        for (p, nn) in zip(points, normals):
            inner.append(p)
            outer.append((p[0] + nn[0] * w, p[1] + nn[1] * w))
        for i in range(len(points) - 1):
            a, b = inner[i], inner[i + 1]
            c, d = outer[i + 1], outer[i]
            mb.quad((x0 - depth, a[0], a[1]), (x0 - depth, b[0], b[1]),
                    (x0 - depth, c[0], c[1]), (x0 - depth, d[0], d[1]))
            mb.quad((x0, d[0], d[1]), (x0, c[0], c[1]),
                    (x0 - depth, c[0], c[1]), (x0 - depth, d[0], d[1]))
            mb.quad((x0, a[0], a[1]), (x0, b[0], b[1]),
                    (x0 - depth, b[0], b[1]), (x0 - depth, a[0], a[1]))

    pts = []
    nrm = []
    pts.append((-MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z))
    nrm.append((-1.0, 0.0))
    pts.append((-MOSAIC_ARCH_R, MOSAIC_SPRING_Z))
    nrm.append((-1.0, 0.0))
    for i in range(1, 32):
        t = math.pi - math.pi * i / 31.0
        pts.append((MOSAIC_ARCH_R * math.cos(t),
                    MOSAIC_SPRING_Z + MOSAIC_ARCH_R * math.sin(t)))
        nx = math.cos(t)
        nz = math.sin(t)
        ln = math.sqrt(nx * nx + nz * nz)
        nrm.append((nx / ln, nz / ln))
    pts.append((MOSAIC_ARCH_R, MOSAIC_SPRING_Z))
    nrm.append((1.0, 0.0))
    pts.append((MOSAIC_ARCH_R, MOSAIC_BOTTOM_Z))
    nrm.append((1.0, 0.0))
    frame(pts, nrm, MOSAIC_BAND_W, 0.12)
    ob = mb.build("Mosaic_StoneArch", COLL["MosaicEnd"], [M["stone_light"]])
    recalc_normals(ob)

    # бронзовый кант по краю ниши
    mb = MB()
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        na = nrm[i]
        nb = nrm[i + 1]
        aw = 0.045
        a2 = (a[0] - na[0] * aw, a[1] - na[1] * aw)
        b2 = (b[0] - nb[0] * aw, b[1] - nb[1] * aw)
        mb.quad((x0 - 0.055, a[0], a[1]), (x0 - 0.055, b[0], b[1]),
                (x0 - 0.055, b2[0], b2[1]), (x0 - 0.055, a2[0], a2[1]))
        mb.quad((x0 - 0.030, a2[0], a2[1]), (x0 - 0.030, b2[0], b2[1]),
                (x0 - 0.055, b2[0], b2[1]), (x0 - 0.055, a2[0], a2[1]))
    ob = mb.build("Mosaic_BronzeBead", COLL["MosaicEnd"], [M["bronze"]])
    recalc_normals(ob)

    # стенки платформы за пилонами (y 4..7.6) у торцов
    for sx in (-1, 1):
        for side in (1, -1):
            mb = MB()
            yy = [PYLON_Y_OUT + (PLATFORM_HALF_Y - PYLON_Y_OUT) * i / 8.0
                  for i in range(9)]
            for i in range(len(yy) - 1):
                ya = side * yy[i]
                yb = side * yy[i + 1]
                zt_a = side_vault_z(yy[i])
                zt_b = side_vault_z(yy[i + 1])
                mb.quad((sx * PLATFORM_HALF_X, ya, 0.0),
                        (sx * PLATFORM_HALF_X, yb, 0.0),
                        (sx * PLATFORM_HALF_X, yb, zt_b),
                        (sx * PLATFORM_HALF_X, ya, zt_a))
            ob = mb.build("PlatformEnd_%s_%s" % (end_tag(sx),
                                                side_tag(side)),
                          COLL["Structure"], [M["stone_light"]])
            recalc_normals(ob)

    # стенки за пилонами x 52..56
    for sx in (-1, 1):
        for side in (1, -1):
            mb = MB()
            mb.box(4.0, PYLON_T, CORNICE_Z, 0, 0, 0)
            ob = mb.build("TunnelStub_%s_%s" % (end_tag(sx),
                                               side_tag(side)),
                          COLL["Structure"], [M["wall"]])
            ob.data.transform(Matrix.Translation((
                sx * (PLATFORM_HALF_X + 2.0),
                side * (HALL_HALF_W + PYLON_T * 0.5), CORNICE_Z * 0.5)))
            recalc_normals(ob)

    # торцевая стена лестницы X = -52
    x0 = -PLATFORM_HALF_X
    half = STAIR_OPEN_W * 0.5

    def shole(y):
        if abs(y) > half:
            return -1.0
        return STAIR_OPEN_JAMB_Z + STAIR_OPEN_RISE * math.sqrt(
            max(0.0, 1.0 - (y / half) ** 2))

    mb = MB()
    cols = [-half + 2.0 * half * i / 64.0 for i in range(65)]
    for i in range(len(cols) - 1):
        ya, yb = cols[i], cols[i + 1]
        mb.quad((x0, ya, shole(ya)), (x0, yb, shole(yb)),
                (x0, yb, central_vault_z(yb)), (x0, ya, central_vault_z(ya)))
    for (ya, yb) in [(-HALL_HALF_W, -half), (half, HALL_HALF_W)]:
        n = 12
        for i in range(n):
            a = ya + (yb - ya) * i / n
            b = ya + (yb - ya) * (i + 1) / n
            mb.quad((x0, a, 0.0), (x0, b, 0.0),
                    (x0, b, central_vault_z(b)), (x0, a, central_vault_z(a)))
    ob = mb.build("Wall_StairEnd", COLL["Structure"], [M["wall"]])
    recalc_normals(ob)

    # откос лестничного проема
    pts = []
    pts.append((-half, 0.0))
    pts.append((-half, STAIR_OPEN_JAMB_Z))
    for i in range(1, 25):
        t = math.pi - math.pi * i / 24.0
        pts.append((half * math.cos(t),
                    STAIR_OPEN_JAMB_Z + STAIR_OPEN_RISE * math.sin(t)))
    pts.append((half, STAIR_OPEN_JAMB_Z))
    pts.append((half, 0.0))
    mb = MB()
    for i in range(len(pts) - 1):
        a = pts[i]
        b = pts[i + 1]
        mb.quad((x0, a[0], a[1]), (x0 - 0.35, a[0], a[1]),
                (x0 - 0.35, b[0], b[1]), (x0, b[0], b[1]))
    ob = mb.build("Stair_Reveal", COLL["Stairs"], [M["stone_light"]])
    recalc_normals(ob)


def build_track_walls():
    for side in (1, -1):
        tag = side_tag(side)
        y0 = side * TRACK_WALL_Y
        y1 = side * (TRACK_WALL_Y + 0.30)
        mb = MB()
        mb.box(2 * SIDE_HALL_END_X, 0.30, 2.90, 0, side * (TRACK_WALL_Y + 0.15),
               1.5 + 2.90 * 0.5)
        ob = mb.build("TrackWall_%s_Upper" % tag, COLL["Structure"],
                      [M["wall"]])
        recalc_normals(ob)
        mb = MB()
        mb.box(2 * SIDE_HALL_END_X, 0.32, 2.85, 0,
               side * (TRACK_WALL_Y + 0.15), 1.5 - 2.85 * 0.5)
        ob = mb.build("TrackWall_%s_Lower" % tag, COLL["Structure"],
                      [M["granite_track"]])
        recalc_normals(ob)
        # тонкая обвязка на стыке
        mb = MB()
        mb.box(2 * SIDE_HALL_END_X, 0.03, 0.07, 0,
               side * (TRACK_WALL_Y - 0.012), 1.5)
        ob = mb.build("TrackWall_%s_Trim" % tag, COLL["Structure"],
                      [M["bronze"]])
        recalc_normals(ob)


def build_tracks():
    # лоток с дренажной канавкой
    prof = [(7.6, BED_Z), (8.70, BED_Z), (9.05, BED_Z - 0.17),
            (9.40, BED_Z), (11.4, BED_Z), (11.4, -2.1), (7.6, -2.1)]
    for side in (1, -1):
        tag = side_tag(side)
        pr = [(side * y, z) for (y, z) in prof]
        v, f = prism_x(pr, -TRACK_END_X, TRACK_END_X)
        mb = MB()
        mb.add(v, f, mat=0)
        ob = mb.build("TrackBed_%s" % tag, COLL["Tracks"], [M["concrete"]])
        recalc_normals(ob)

        # шпалы
        mb = MB()
        n = int((2 * TRACK_END_X) / SLEEPER_STEP)
        for i in range(n):
            x = -TRACK_END_X + (i + 0.5) * SLEEPER_STEP
            mb.box(0.26, 2.5, 0.10, x, side * TRACK_AXIS_Y,
                   SLEEPER_TOP_Z - 0.05, mat=0)
        ob = mb.build("Sleepers_%s" % tag, COLL["Tracks"], [M["sleeper"]])
        recalc_normals(ob)

        # рельсы
        prof_r = [(-0.075, SLEEPER_TOP_Z), (0.075, SLEEPER_TOP_Z),
                  (0.075, SLEEPER_TOP_Z + 0.03), (0.020, SLEEPER_TOP_Z + 0.06),
                  (0.020, SLEEPER_TOP_Z + 0.12), (0.075, RAIL_HEAD_Z),
                  (-0.075, RAIL_HEAD_Z), (-0.020, SLEEPER_TOP_Z + 0.12),
                  (-0.020, SLEEPER_TOP_Z + 0.06),
                  (-0.075, SLEEPER_TOP_Z + 0.03)]
        for off in (-RAIL_GAUGE * 0.5, RAIL_GAUGE * 0.5):
            yc = side * TRACK_AXIS_Y + off
            pr = [(yc + py, pz) for (py, pz) in prof_r]
            v, f = prism_x(pr, -TRACK_END_X, TRACK_END_X)
            mb = MB()
            mb.add(v, f, mat=0)
            ob = mb.build("Rail_%s_%s" % (tag, rail_tag(off)),
                          COLL["Tracks"], [M["rail"]])
            recalc_normals(ob)

        # контактный рельс с желтым кожухом со стороны путевой стены
        yc = side * (TRACK_AXIS_Y + 0.95)
        mb = MB()
        mb.box(2 * TRACK_END_X, 0.08, 0.14, 0, yc, BED_Z + 0.10, mat=0)
        mb.box(2 * TRACK_END_X, 0.24, 0.10, 0, yc, BED_Z + 0.225, mat=1)
        ob = mb.build("ThirdRail_%s" % tag, COLL["Tracks"],
                      [M["rail"], M["third_cover"]])
        recalc_normals(ob)

        # край платформы
        mb = MB()
        mb.box(PLATFORM_LEN, 0.03, -BED_Z, 0, side * (PLATFORM_HALF_Y + 0.015),
               BED_Z * 0.5, mat=0)
        ob = mb.build("PlatformEdge_%s" % tag, COLL["Structure"],
                      [M["granite_black"]])
        recalc_normals(ob)

        # торец бокового зала с круглым порталом тоннеля
        x_end = side * SIDE_HALL_END_X
        cy = side * 8.6
        cz = 0.9
        r = 2.75
        ys = [PYLON_Y_OUT + (TRACK_WALL_Y - PYLON_Y_OUT) * i / 56.0
              for i in range(57)]
        mb = MB()
        for i in range(len(ys) - 1):
            ya = side * ys[i]
            yb = side * ys[i + 1]
            da = side * ys[i] - cy
            db = side * ys[i + 1] - cy
            ba = BED_Z
            bb = BED_Z
            if abs(da) < r:
                ba = cz + math.sqrt(r * r - da * da)
            if abs(db) < r:
                bb = cz + math.sqrt(r * r - db * db)
            ta = side_vault_z(ys[i])
            tb = side_vault_z(ys[i + 1])
            if ba < ta and bb < tb:
                mb.quad((x_end, ya, ba), (x_end, yb, bb),
                        (x_end, yb, tb), (x_end, ya, ta))
        ob = mb.build("TunnelWall_%s" % tag, COLL["Structure"],
                      [M["stone_light"]])
        recalc_normals(ob)

        # труба тоннеля
        mb = MB()
        prof_t = [(r * math.cos(2 * math.pi * i / 48.0),
                   cz + r * math.sin(2 * math.pi * i / 48.0))
                  for i in range(48)]
        v = []
        for (py, pz) in prof_t:
            v.append((side * SIDE_HALL_END_X, cy + py, pz))
        for (py, pz) in prof_t:
            v.append((side * (SIDE_HALL_END_X + 20.0), cy + py, pz))
        f = []
        n = len(prof_t)
        for i in range(n):
            j = (i + 1) % n
            f.append((i, j, n + j, n + i))
        mb.add(v, f, mat=0)
        ob = mb.build("TunnelTube_%s" % tag, COLL["Structure"], [M["black"]])
        recalc_normals(ob)
        mb = MB()
        xc = side * (SIDE_HALL_END_X + 19.7)
        v = [(xc, cy, cz)]
        for i in range(48):
            a = 2.0 * math.pi * i / 48.0
            v.append((xc, cy + r * math.cos(a), cz + r * math.sin(a)))
        f = []
        for i in range(48):
            j = (i + 1) % 48
            f.append((0, 1 + i, 1 + j))
        mb.add(v, f, mat=0)
        ob = mb.build("TunnelCap_%s" % tag, COLL["Structure"], [M["black"]])
        recalc_normals(ob)

    # закрываем пол в торцевых вставках боковых залов
    for sx in (-1, 1):
        for side in (1, -1):
            mb = MB()
            mb.quad((sx * PLATFORM_HALF_X, side * PYLON_Y_OUT, BED_Z),
                    (sx * SIDE_HALL_END_X, side * PYLON_Y_OUT, BED_Z),
                    (sx * SIDE_HALL_END_X, side * PLATFORM_HALF_Y, BED_Z),
                    (sx * PLATFORM_HALF_X, side * PLATFORM_HALF_Y, BED_Z),
                    mat=0)
            ob = mb.build("StubFloor_%s_%s" % (end_tag(sx),
                                              side_tag(side)),
                          COLL["Structure"], [M["concrete"]])
            recalc_normals(ob)
def prism_y(profile, y0, y1):
    """Профиль (x,z) выдавлен вдоль Y."""
    n = len(profile)
    v = []
    for (x, z) in profile:
        v.append((x, y0, z))
    for (x, z) in profile:
        v.append((x, y1, z))
    f = []
    for i in range(n):
        j = (i + 1) % n
        f.append((i, n + i, n + j, j))
    f.append(tuple(range(n)))
    f.append(tuple(range(n, 2 * n)))
    return v, f


def sphere_geo(r, u=16, v=10):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r)
    bm.verts.ensure_lookup_table()
    bm.verts.index_update()
    verts = [tuple(vv.co) for vv in bm.verts]
    faces = [tuple(vv.index for vv in f.verts) for f in bm.faces]
    bm.free()
    return verts, faces


def build_stairs():
    x_in = -PLATFORM_HALF_X
    x_a = STAIR_X0
    total_run = STAIR_FLIGHT_STEPS * STAIR_TREAD
    landing_start = x_a - total_run
    landing_end = landing_start - STAIR_LANDING_LEN
    upper_end = landing_end - total_run
    z_top = STAIR_FLIGHT_STEPS * STAIR_RISE

    # боковые стены шахты
    for side in (1, -1):
        mb = MB()
        mb.box(abs(STAIR_SHAFT_END_X - x_in), 0.40, 3.35,
               (x_in + STAIR_SHAFT_END_X) * 0.5,
               side * 2.70, 1.675, mat=0)
        ob = mb.build("StairWall_%s" % (side_tag(side)),
                      COLL["Stairs"], [M["stone_light"]])
        recalc_normals(ob)

    # пол шахты
    mb = MB()
    mb.box(abs(STAIR_SHAFT_END_X - x_in), 5.0, 0.3,
           (x_in + STAIR_SHAFT_END_X) * 0.5, 0.0, -0.15, mat=0)
    ob = mb.build("StairFloor", COLL["Stairs"], [M["concrete"]])
    recalc_normals(ob)

    # свод шахты
    ys = [-2.5 + 5.0 * i / 40.0 for i in range(41)]
    xs = [x_in, upper_end - 1.0, STAIR_SHAFT_END_X]
    rows = []
    for x in xs:
        rows.append([(x, y, STAIR_VAULT_SPRING_Z + 0.9 * math.sqrt(
            max(0.0, 1.0 - (y / 2.5) ** 2))) for y in ys])
    v, f = grid_surface(rows)
    mb = MB()
    mb.add(v, f, mat=0, smooth=True)
    ob = mb.build("StairVault", COLL["Stairs"], [M["plaster"]])
    recalc_normals(ob)

    # нижний марш
    prof = [(x_a, 0.0)]
    for i in range(1, STAIR_FLIGHT_STEPS + 1):
        xr = x_a - STAIR_TREAD * (i - 1)
        xt = x_a - STAIR_TREAD * i
        prof.append((xr, STAIR_RISE * i))
        prof.append((xt, STAIR_RISE * i))
    prof.append((x_a - total_run, 0.0))
    v, f = prism_y(prof, -2.5, 2.5)
    mb = MB()
    mb.add(v, f, mat=0)
    ob = mb.build("Stair_LowerFlight", COLL["Stairs"], [M["stone_light"]])
    recalc_normals(ob)

    # площадка
    mb = MB()
    mb.box(STAIR_LANDING_LEN, 5.0, z_top, (landing_start + landing_end) * 0.5,
           0.0, z_top * 0.5, mat=0)
    ob = mb.build("Stair_Landing", COLL["Stairs"], [M["stone_light"]])
    recalc_normals(ob)

    # верхний марш
    prof = [(landing_end, 0.0)]
    for i in range(1, STAIR_FLIGHT_STEPS + 1):
        xr = landing_end - STAIR_TREAD * (i - 1)
        xt = landing_end - STAIR_TREAD * i
        prof.append((xr, z_top + STAIR_RISE * i))
        prof.append((xt, z_top + STAIR_RISE * i))
    prof.append((upper_end, 0.0))
    v, f = prism_y(prof, -2.5, 2.5)
    mb = MB()
    mb.add(v, f, mat=0)
    ob = mb.build("Stair_UpperFlight", COLL["Stairs"], [M["stone_light"]])
    recalc_normals(ob)

    # портал и темный проход наверху
    z_portal = z_top
    mb = MB()
    mb.box(0.3, 5.0, STAIR_VAULT_CROWN_Z - z_portal,
           upper_end - 0.15, 0.0, (z_portal + STAIR_VAULT_CROWN_Z) * 0.5,
           mat=0)
    ob = mb.build("Stair_PortalWall", COLL["Stairs"], [M["stone_light"]])
    recalc_normals(ob)
    # проем в портальной стене: черная плоскость за ним
    mb = MB()
    mb.box(0.02, 2.4, 1.35, upper_end - 0.29, 0.0, z_portal + 0.675, mat=0)
    ob = mb.build("Stair_PortalDark", COLL["Stairs"], [M["black"]])
    recalc_normals(ob)
    mb = MB()
    mb.box(6.0, 2.4, 0.06, upper_end - 3.3, 0.0, z_portal + 0.03, mat=0)
    ob = mb.build("Stair_PassageFloor", COLL["Stairs"], [M["concrete"]])
    recalc_normals(ob)

    # поручни
    for side in (1, -1):
        y = side * 2.34
        mb = MB()
        mb.bar((x_a, y, 0.95), (landing_start, y, 0.95 + z_top),
               0.045, 0.045, mat=0)
        mb.bar((landing_start, y, z_top + 0.95),
               (landing_end, y, z_top + 0.95), 0.045, 0.045, mat=0)
        mb.bar((landing_end, y, z_top + 0.95),
               (upper_end, y, z_top + z_top + 0.95), 0.045, 0.045, mat=0)
        for k in range(9):
            x = x_a - (total_run / 8.0) * k
            z = STAIR_RISE * 9 * (k / 8.0)
            mb.box(0.035, 0.035, 0.95, x, y, z + 0.475, mat=0)
        for k in range(9):
            x = landing_end - (total_run / 8.0) * k
            z = z_top + STAIR_RISE * 9 * (k / 8.0)
            mb.box(0.035, 0.035, 0.95, x, y, z + 0.475, mat=0)
        ob = mb.build("Handrail_%s" % (side_tag(side)),
                      COLL["Stairs"], [M["steel"]])
        recalc_normals(ob)

    # табличка выхода над проемом
    mb = MB()
    mb.box(0.05, 1.30, 0.46, -PLATFORM_HALF_X + 0.025, 0.0, 4.56, mat=0)
    mb.box(0.02, 1.16, 0.34, -PLATFORM_HALF_X + 0.06, 0.0, 4.56, mat=1)
    ob = mb.build("ExitSign", COLL["Decor"], [M["sign_white"], M["sign_blue"]])
    recalc_normals(ob)


def disc_geo(cx, cy, cz, radius, seg, mirror_uv=False):
    verts = [(cx, cy, cz)]
    uvs = [(0.5, 0.5)]
    for i in range(seg):
        a = 2.0 * math.pi * i / seg
        u = 0.5 + 0.5 * math.cos(a)
        v = 0.5 + 0.5 * math.sin(a)
        if mirror_uv:
            u = 1.0 - u
        verts.append((cx + radius * math.cos(a), cy, cz + radius * math.sin(a)))
        uvs.append((u, v))
    faces = []
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((0, 1 + i, 1 + j))
    return verts, faces, uvs


def pylon_x_list():
    xs = []
    for j in range(N_PYLON):
        xs.append(-OPEN_PITCH * (OPEN_KEYS - 1) * 0.5 + OPEN_PITCH * 0.5 +
                  OPEN_PITCH * j)
    return xs


def build_decor():
    pxs = pylon_x_list()
    for side in (1, -1):
        tag = side_tag(side)
        y_face = side * (HALL_HALF_W - 0.02)
        y_side_face = side * (PYLON_Y_OUT + 0.02)
        for j, px in enumerate(pxs):
            # большой рельефный медальон со стороны зала
            parity = j
            if side < 0:
                parity = j + 1
            if parity % 2 == 0:
                mat = M["roundel3"]
            else:
                mat = M["roundel4"]
            mb = MB()
            v, f, uvs = disc_geo(px, y_face, ROUNDEL_Z, ROUNDEL_D * 0.5, 64,
                                 mirror_uv=(side < 0))
            mb.add(v, f, mat=0, uvs=uvs)
            tv, tf = torus_geo(ROUNDEL_D * 0.5 + 0.016, 0.022, 48, 8)
            mtx = Matrix.Translation((px, y_face - side * 0.02,
                                      ROUNDEL_Z)) @ \
                Matrix.Rotation(math.radians(90), 4, 'X')
            mb.add(tv, tf, mat=1, matrix=mtx, smooth=True)
            ob = mb.build("Roundel_%s_%02d" % (tag, j + 1), COLL["Decor"],
                          [mat, M["granite_dark"]])
            recalc_normals(ob)

            # розетка со стороны бокового зала
            mb = MB()
            v, f, uvs = disc_geo(px, y_side_face, ROSETTE_Z, ROSETTE_D * 0.5,
                                 48, mirror_uv=(side > 0))
            mb.add(v, f, mat=0, uvs=uvs)
            tv, tf = torus_geo(ROSETTE_D * 0.5 + 0.02, 0.025, 40, 8)
            mtx = Matrix.Translation((px, y_side_face + side * 0.015,
                                      ROSETTE_Z)) @ \
                Matrix.Rotation(math.radians(90), 4, 'X')
            mb.add(tv, tf, mat=1, matrix=mtx, smooth=True)
            v, f = sphere_geo(0.045, 12, 8)
            mb.add(v, f, mat=1, matrix=Matrix.Translation(
                (px, y_side_face + side * 0.035, ROSETTE_Z)), smooth=True)
            ob = mb.build("Rosette_%s_%02d" % (tag, j + 1), COLL["Decor"],
                          [M["rosette"], M["stone_light"]])
            recalc_normals(ob)

            # маленькая розетка в надсводной части
            mb = MB()
            v, f, uvs = disc_geo(px, y_face, SPANDREL_Z, SPANDREL_D * 0.5,
                                 40, mirror_uv=(side < 0))
            mb.add(v, f, mat=0, uvs=uvs)
            tv, tf = torus_geo(SPANDREL_D * 0.5 + 0.015, 0.02, 32, 8)
            mtx = Matrix.Translation((px, y_face - side * 0.012,
                                      SPANDREL_Z)) @ \
                Matrix.Rotation(math.radians(90), 4, 'X')
            mb.add(tv, tf, mat=1, matrix=mtx, smooth=True)
            ob = mb.build("Spandrel_%s_%02d" % (tag, j + 1), COLL["Decor"],
                          [M["rosette"], M["stone_light"]])
            recalc_normals(ob)

            # бра на грани пилона
            mb = MB()
            mb.box(1.00, 0.07, 0.20, 0.0, 0.0, 0.0, mat=0)
            mb.box(0.90, 0.05, 0.13, 0.0, -side * 0.03, 0.0, mat=1)
            ob = mb.build("Luminaire_%s_%02d" % (tag, j + 1),
                          COLL["Lighting"], [M["metal_dark"],
                                             M["lum_glass"]])
            ob.data.transform(Matrix.Translation(
                (px, side * (HALL_HALF_W - 0.035), 4.10)))
            recalc_normals(ob)

        # медальоны, розетки и бра на торцевых массивах
        for sx in (-1, 1):
            ex = sx * (END_MASS_X + PLATFORM_HALF_X) * 0.5
            if side > 0:
                mat = M["roundel4"]
            else:
                mat = M["roundel3"]
            mb = MB()
            v, f, uvs = disc_geo(ex, y_face, ROUNDEL_Z, ROUNDEL_D * 0.5, 64,
                                 mirror_uv=(side < 0))
            mb.add(v, f, mat=0, uvs=uvs)
            tv, tf = torus_geo(ROUNDEL_D * 0.5 + 0.016, 0.022, 48, 8)
            mtx = Matrix.Translation((ex, y_face - side * 0.02, ROUNDEL_Z)) @ \
                Matrix.Rotation(math.radians(90), 4, 'X')
            mb.add(tv, tf, mat=1, matrix=mtx, smooth=True)
            ob = mb.build("Roundel_%s_%s" % (tag, end_tag(sx)),
                          COLL["Decor"], [mat, M["granite_dark"]])
            recalc_normals(ob)

            mb = MB()
            mb.box(1.00, 0.07, 0.20, 0.0, 0.0, 0.0, mat=0)
            mb.box(0.90, 0.05, 0.13, 0.0, -side * 0.03, 0.0, mat=1)
            ob = mb.build("Luminaire_%s_%s" % (tag, end_tag(sx)),
                          COLL["Lighting"], [M["metal_dark"],
                                             M["lum_glass"]])
            ob.data.transform(Matrix.Translation(
                (ex, side * (HALL_HALF_W - 0.035), 4.10)))
            recalc_normals(ob)

            mb = MB()
            v, f, uvs = disc_geo(ex, y_side_face, ROSETTE_Z, ROSETTE_D * 0.5,
                                 48, mirror_uv=(side > 0))
            mb.add(v, f, mat=0, uvs=uvs)
            tv, tf = torus_geo(ROSETTE_D * 0.5 + 0.02, 0.025, 40, 8)
            mtx = Matrix.Translation((ex, y_side_face + side * 0.015,
                                      ROSETTE_Z)) @ \
                Matrix.Rotation(math.radians(90), 4, 'X')
            mb.add(tv, tf, mat=1, matrix=mtx, smooth=True)
            ob = mb.build("Rosette_%s_%s" % (tag, end_tag(sx)),
                          COLL["Decor"], [M["rosette"], M["stone_light"]])
            recalc_normals(ob)


def build_signage():
    if not os.path.exists(FONT_PATH):
        print("ВНИМАНИЕ: шрифт не найден", FONT_PATH)
        return
    font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    for side in (1, -1):
        tag = side_tag(side)
        for i, x in enumerate((-30.0, 0.0, 30.0)):
            for line, (height, zc, name_s) in enumerate((
                    (0.40, 3.18, "a"), (0.18, 2.72, "b"))):
                if line == 0:
                    body = "ӘУЕЗОВ ТЕАТРЫ"
                else:
                    body = "БЕКЕТІ"
                rot = 0.0
                if side < 0:
                    rot = math.pi
                ob = make_text_mesh(body, height,
                                    (x, side * (TRACK_WALL_Y - 0.045), zc),
                                    rot, M["bronze"])
                ob.name = "Letters_%s_%02d_%s" % (tag, i, name_s)
                link_only(ob, COLL["Decor"])


def make_text_mesh(body, height, loc, rot_z, mat):
    bpy.ops.object.text_add(location=(0, 0, 0), rotation=(math.radians(90), 0,
                                                          rot_z))
    ob = bpy.context.object
    ob.data.body = body
    ob.data.font = bpy.data.fonts.load(FONT_PATH, check_existing=True)
    ob.data.size = 1.0
    ob.data.extrude = 0.018
    ob.data.align_x = 'CENTER'
    ob.data.align_y = 'CENTER'
    bpy.ops.object.convert(target='MESH')
    ob = bpy.context.object
    me = ob.data
    me.transform(ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)
    if len(me.vertices) == 0:
        return ob
    zmin = min(v.co.z for v in me.vertices)
    zmax = max(v.co.z for v in me.vertices)
    h = max(1e-6, zmax - zmin)
    s = height / h
    cx = sum(v.co.x for v in me.vertices) / len(me.vertices)
    cy = sum(v.co.y for v in me.vertices) / len(me.vertices)
    cz = (zmin + zmax) * 0.5
    mtx = Matrix.Translation(Vector(loc)) @ Matrix.Scale(s, 4) @ \
        Matrix.Translation((-cx, -cy, -cz))
    me.transform(mtx)
    me.materials.append(mat)
    return ob


def build_chandelier_mesh():
    mb = MB()
    RR = 1.00          # радиус главного кольца
    # купол-основание и стержень
    v, f = lathe_geo([(0.0, 0.0), (0.30, 0.0), (0.28, -0.06),
                      (0.14, -0.14), (0.07, -0.18)], seg=24)
    mb.add(v, f, mat=0, smooth=True)
    v, f = lathe_geo([(0.040, -0.18), (0.040, -0.55), (0.085, -0.72),
                      (0.050, -0.95), (0.110, -1.10), (0.060, -1.28),
                      (0.035, -1.45), (0.020, -1.62)], seg=20)
    mb.add(v, f, mat=0, smooth=True)
    v, f = sphere_geo(0.095, 16, 10)
    mb.add(v, f, mat=0, matrix=Matrix.Translation((0, 0, -1.52)), smooth=True)

    # шестнадцать кронштейнов
    for i in range(16):
        a = 2.0 * math.pi * i / 16.0
        ca, sa = math.cos(a), math.sin(a)
        p0 = (0.06 * ca, 0.06 * sa, -1.16)
        p1 = (0.52 * ca, 0.52 * sa, -1.40)
        p2 = (0.84 * ca, 0.84 * sa, -1.64)
        p3 = (RR * ca, RR * sa, -1.84)
        mb.bar(p0, p1, 0.026, 0.026, mat=0)
        mb.bar(p1, p2, 0.024, 0.024, mat=0)
        mb.bar(p2, p3, 0.022, 0.022, mat=0)
        # чашечка
        v, f = lathe_geo([(0.0, 0.0), (0.085, 0.0), (0.060, 0.040),
                          (0.038, 0.062)], seg=14)
        mb.add(v, f, mat=0, smooth=True, matrix=Matrix.Translation(
            (RR * ca, RR * sa, -1.86)))
        # лампа-тюльпан
        v, f = lathe_geo([(0.0, 0.0), (0.036, 0.0), (0.060, 0.025),
                          (0.085, 0.085), (0.092, 0.155), (0.076, 0.215),
                          (0.048, 0.258), (0.0, 0.272)], seg=16)
        mb.add(v, f, mat=1, smooth=True, matrix=Matrix.Translation(
            (RR * ca, RR * sa, -1.80)))
        if i % 2 == 0:
            v, f = sphere_geo(0.032, 10, 6)
            mb.add(v, f, mat=3, smooth=True, matrix=Matrix.Translation(
                (0.80 * ca, 0.80 * sa, -1.71)))

    # второй ярус ламп на центральном стержне
    for i in range(8):
        a = 2.0 * math.pi * i / 8.0 + 0.2
        ca, sa = math.cos(a), math.sin(a)
        mb.bar((0.03 * ca, 0.03 * sa, -1.30), (0.30 * ca, 0.30 * sa, -1.42),
               0.020, 0.020, mat=0)
        v, f = lathe_geo([(0.0, 0.0), (0.070, 0.0), (0.050, 0.035)], seg=12)
        mb.add(v, f, mat=0, smooth=True, matrix=Matrix.Translation(
            (0.30 * ca, 0.30 * sa, -1.42)))
        v, f = lathe_geo([(0.0, 0.0), (0.030, 0.0), (0.050, 0.022),
                          (0.068, 0.075), (0.072, 0.130), (0.058, 0.178),
                          (0.038, 0.212), (0.0, 0.224)], seg=14)
        mb.add(v, f, mat=1, smooth=True, matrix=Matrix.Translation(
            (0.30 * ca, 0.30 * sa, -1.37)))

    # главное кольцо
    v, f = torus_geo(RR, 0.034, 64, 10)
    mb.add(v, f, mat=0, smooth=True, matrix=Matrix.Translation((0, 0, -1.84)))

    # ярусы хрусталя
    tiers = [(0.92, -1.93, 28), (0.70, -2.10, 32), (0.38, -2.26, 14)]
    for (R, z, n) in tiers:
        v, f = torus_geo(R, 0.010, 48, 8)
        mb.add(v, f, mat=2, smooth=True,
               matrix=Matrix.Translation((0, 0, z)))
        for i in range(n):
            a = 2.0 * math.pi * i / n + 0.13 * (z * -1)
            px = R * math.cos(a)
            py = R * math.sin(a)
            v, f = lathe_geo([(0.0, -0.17), (0.014, -0.150),
                              (0.031, -0.112), (0.033, -0.070),
                              (0.020, -0.028), (0.006, 0.0)], seg=8)
            mb.add(v, f, mat=2, smooth=True, matrix=Matrix.Translation(
                (px, py, z)))
    # ниспадающие хрустальные нити между ярусами
    for i in range(16):
        a = 2.0 * math.pi * i / 16.0 + 0.1
        r0 = 0.92
        r1 = 0.38
        for k in range(3):
            t = (k + 0.5) / 3.0
            rr = r0 + (r1 - r0) * t
            zz = -1.93 - 0.33 * t
            v, f = lathe_geo([(0.0, -0.10), (0.010, -0.088),
                              (0.021, -0.060), (0.022, -0.032),
                              (0.012, -0.010), (0.004, 0.0)], seg=6)
            mb.add(v, f, mat=2, smooth=True, matrix=Matrix.Translation(
                (rr * math.cos(a), rr * math.sin(a), zz)))

    # центральная подвеска
    v, f = lathe_geo([(0.0, -0.20), (0.024, -0.17), (0.060, -0.11),
                      (0.065, -0.04), (0.035, 0.02), (0.0, 0.04)], seg=16)
    mb.add(v, f, mat=2, smooth=True, matrix=Matrix.Translation((0, 0, -2.32)))
    return mb.build("Chandelier_00", COLL["Lighting"],
                    [M["gold"], M["bulb"], M["crystal"], M["redglass"]])


def build_chandeliers():
    base = build_chandelier_mesh()
    base.location = (CHANDELIER_X0, 0.0, CROWN_Z - 0.02)
    for i in range(1, CHANDELIER_N):
        ob = bpy.data.objects.new("Chandelier_%02d" % i, base.data)
        COLL["Lighting"].objects.link(ob)
        ob.location = (CHANDELIER_X0 + CHANDELIER_STEP * i, 0.0,
                       CROWN_Z - 0.02)


def build_side_lighting():
    for side in (1, -1):
        tag = side_tag(side)
        mb = MB()
        nseg = 65
        for i in range(nseg):
            x = -39.0 + 78.0 * i / (nseg - 1)
            mb.box(1.21, 0.16, 0.05, x, side * 8.6, 5.90, mat=0)
        mb.box(78.0, 0.20, 0.08, 0.0, side * 8.6, 5.95, mat=1)
        ob = mb.build("LightStrip_%s" % tag, COLL["Lighting"],
                      [M["lum_glass"], M["metal_dark"]])
        recalc_normals(ob)

        # камера видеонаблюдения
        mb = MB()
        mb.box(0.16, 0.20, 0.24, 0.0, 0.0, 0.0, mat=0)
        v, f = lathe_geo([(0.06, 0.0), (0.07, 0.02), (0.055, 0.06)], seg=16)
        mb.add(v, f, mat=1, smooth=True,
               matrix=Matrix.Translation((0, 0, -0.15)) @
               Matrix.Rotation(math.radians(90), 4, 'X'))
        mb.box(0.05, 0.05, 0.5, 0.0, 0.0, 0.32, mat=0)
        ob = mb.build("CCTV_%s" % tag, COLL["Decor"],
                      [M["camera_body"], M["black"]])
        ob.data.transform(Matrix.Translation((30.0, side * 8.6, 5.55)))
        recalc_normals(ob)


def build_lights():
    def area(name, loc, size, power, color, shape='SQUARE', size_y=None):
        la = bpy.data.lights.new(name, 'AREA')
        la.shape = shape
        la.size = size
        if size_y is not None:
            la.size_y = size_y
        la.energy = power
        la.color = color
        ob = bpy.data.objects.new(name, la)
        COLL["Lighting"].objects.link(ob)
        ob.location = loc
        return ob

    for i in range(CHANDELIER_N):
        x = CHANDELIER_X0 + CHANDELIER_STEP * i
        area("Light_Chandelier_%02d" % i, (x, 0.0, 7.30), 1.1, 470.0,
             (1.0, 0.885, 0.755), shape='DISK')
    # слабая заливка зала, чтобы не шумело
    for (x, p) in [(-32.0, 35.0), (0.0, 35.0), (32.0, 35.0)]:
        area("Light_HallFill_%d" % int(x), (x, 0.0, 5.4), 6.0, p,
             (1.0, 0.90, 0.80))
    # отраженный от пола свет - поднимает нижнюю часть арок и софиты
    for x in (-34.0, -17.0, 0.0, 17.0, 34.0):
        up = area("Light_Up_%d" % int(x), (x, 0.0, 1.1), 7.0, 22.0,
                  (1.0, 0.86, 0.72))
        up.rotation_euler = (math.radians(180.0), 0.0, 0.0)
    for side in (1, -1):
        for x in (-42.0, -21.0, 0.0, 21.0, 42.0):
            area("Light_Side_%d_%d" % (side, int(x)),
                 (x, side * 8.6, 5.00), 5.0, 330.0, (1.0, 0.89, 0.78),
                 size_y=0.4)
            # подсветка путевой стены изнутри зала
            wash = area("Light_Wash_%d_%d" % (side, int(x)),
                        (x, side * 9.9, 3.6), 6.0, 120.0,
                        (1.0, 0.88, 0.75), size_y=0.35)
            # наклон вниз на 15 градусов: светит на стену, а не в свод
            if side > 0:
                wash.rotation_euler = (math.radians(75.0), 0.0, 0.0)
            else:
                wash.rotation_euler = (math.radians(-75.0), 0.0, 0.0)
        # подсветка платформы
        for x in (-26.0, 0.0, 26.0):
            area("Light_Platform_%d_%d" % (side, int(x)),
                 (x, side * 6.9, 4.3), 3.0, 130.0, (1.0, 0.89, 0.78),
                 size_y=0.5)
    area("Light_Stairs", (-56.0, 0.0, 3.7), 1.4, 120.0,
         (1.0, 0.86, 0.70))
    area("Light_Stairs2", (-58.0, 0.0, 2.2), 1.2, 60.0,
         (1.0, 0.86, 0.70))
    for side in (1, -1):
        area("Light_SideEnd_%d_%d" % (side, 48),
             (48.0, side * 8.6, 6.0), 5.0, 200.0, (1.0, 0.89, 0.78),
             size_y=0.4)
        area("Light_PlatEnd_%d_%d" % (side, 48),
             (48.0, side * 6.9, 4.3), 4.0, 90.0, (1.0, 0.89, 0.78),
             size_y=0.5)


def setup_world():
    w = bpy.data.worlds.new("W_Underground")
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.010, 0.010, 0.012, 1.0)
    bg.inputs[1].default_value = 1.0
    bpy.context.scene.world = w
    return w


def setup_scene():
    global SCENE
    bpy.ops.wm.read_factory_settings(use_empty=True)
    SCENE = bpy.context.scene
    SCENE.unit_settings.system = 'METRIC'
    SCENE.unit_settings.scale_length = 1.0
    setup_collections()
    make_materials()
    setup_world()


def setup_cycles(quick=False, samples=128):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPTIX'
    except Exception:
        print("OptiX денойзер недоступен, включен OpenImageDenoise")
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.device = 'GPU'
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 8
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        try:
            sc.view_settings.look = 'Medium High Contrast'
        except Exception:
            pass
    sc.view_settings.exposure = -0.5
    prefs = bpy.context.preferences.addons["cycles"].preferences
    found = []
    try:
        prefs.compute_device_type = 'OPTIX'
        prefs.get_devices()
        found = [(d.name, d.type) for d in prefs.devices]
        use_ok = False
        for d in prefs.devices:
            if d.type == 'OPTIX' and '4050' in d.name.upper():
                d.use = True
                use_ok = True
            else:
                d.use = False
        if not use_ok:
            for d in prefs.devices:
                if d.type == 'OPTIX':
                    d.use = True
                    use_ok = True
        if not use_ok:
            prefs.compute_device_type = 'CUDA'
            prefs.get_devices()
            found = [(d.name, d.type) for d in prefs.devices]
            for d in prefs.devices:
                if d.type == 'CUDA':
                    d.use = True
                    use_ok = True
        print("Cycles устройства:", found)
        print("Выбрано устройство видеокарты:", use_ok, prefs.compute_device_type)
        if not use_ok:
            print("ВНИМАНИЕ: GPU NVIDIA не найден, рендер на CPU")
            sc.cycles.device = 'CPU'
    except Exception as exc:
        print("Ошибка настройки GPU:", exc)
        sc.cycles.device = 'CPU'


def make_camera(name, loc, target, lens=26.0, ortho=None, clip_end=400.0):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens
    cam.sensor_width = 36.0
    cam.clip_start = 0.02
    cam.clip_end = clip_end
    if ortho is not None:
        cam.type = 'ORTHO'
        cam.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cam)
    COLL["Cameras"].objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    if abs(d.x) < 1e-6 and abs(d.y) < 1e-6:
        ob.rotation_euler = (0.0, 0.0, 0.0)
    else:
        ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return ob


def build_cameras():
    cams = {}
    cams["r1"] = make_camera("Cam_r1", (12.0, -2.20, 1.65),
                             (-52.0, 0.9, 3.45), 24.0)
    cams["r2"] = make_camera("Cam_r2", (43.0, 0.0, 1.65), (-52.0, 0.0, 3.05),
                             24.0)
    cams["r3"] = make_camera("Cam_r3", (-33.0, 1.35, 1.9),
                             (-33.0, 4.0, 2.7), 32.0)
    cams["r4"] = make_camera("Cam_r4", (-27.0, 1.35, 1.9),
                             (-27.0, 4.0, 2.7), 32.0)
    cams["r5"] = make_camera("Cam_r5", (-6.0, 7.35, 1.65),
                             (56.0, 9.0, 3.0), 22.0)
    cams["r6"] = make_camera("Cam_r6", (38.0, 0.0, 1.65), (52.0, 0.0, 2.60),
                             26.0)
    cams["r7"] = make_camera("Cam_r7", (50.0, -2.4, 1.55),
                             (30.0, 3.2, 2.1), 24.0)
    cams["plan"] = make_camera("Cam_plan", (0.0, 0.0, 45.0),
                               (0.0, 0.0, 0.2), 35.0, ortho=118.0)
    cams["plan"].rotation_euler = (0.0, 0.0, 0.0)
    cams["section"] = make_camera("Cam_section", (0.0, 40.0, 3.4),
                                  (0.0, 0.0, 3.4), 35.0, ortho=118.0)
    return cams


def ensure_uvs():
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        me = ob.data
        if len(me.uv_layers) > 0:
            continue
        layer = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            n = poly.normal
            ax = 0
            if abs(n.y) > abs(n[ax]):
                ax = 1
            if abs(n.z) > abs(n[ax]):
                ax = 2
            for li in poly.loop_indices:
                co = me.vertices[me.loops[li].vertex_index].co
                if ax == 0:
                    u, v = co.y, co.z
                elif ax == 1:
                    u, v = co.x, co.z
                else:
                    u, v = co.x, co.y
                layer.data[li].uv = (u, v)


def render_view(cam, filename, res, samples, log_lines):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.render.resolution_percentage = 100
    sc.cycles.samples = samples
    sc.render.filepath = os.path.join(REN_DIR, filename)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    line = "%s  %.1f c  %dx%d  %d сэмплов" % (filename, dt, res[0], res[1],
                                              samples)
    print(line)
    log_lines.append(line)


def hide_collections(names, state):
    for n in names:
        c = bpy.data.collections.get(n)
        if c is not None:
            c.hide_render = state


def diagram_world(on):
    w = bpy.context.scene.world
    bg = w.node_tree.nodes["Background"]
    sun = bpy.data.objects.get("Sun_Diagram")
    if on:
        bg.inputs[0].default_value = (0.58, 0.58, 0.62, 1.0)
        bg.inputs[1].default_value = 0.55
        if sun is not None:
            sun.hide_render = False
    else:
        bg.inputs[0].default_value = (0.010, 0.010, 0.012, 1.0)
        bg.inputs[1].default_value = 1.0
        if sun is not None:
            sun.hide_render = True


def build_diagram_sun():
    la = bpy.data.lights.new("Sun_Diagram", 'SUN')
    la.energy = 4.0
    la.angle = math.radians(8.0)
    ob = bpy.data.objects.new("Sun_Diagram", la)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.radians(28.0), math.radians(-18.0), 0.0)
    ob.hide_render = True


def make_section_copies():
    cut = COLL["SectionCut"]
    plane_co = Vector((0.0, 0.0, 0.0))
    plane_no = Vector((0.0, 1.0, 0.0))
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH':
            continue
        if ob.users_collection and ob.users_collection[0] == cut:
            continue
        nb = bpy.data.objects.new(ob.name + "_SEC", ob.data.copy())
        cut.objects.link(nb)
        bm = bmesh.new()
        bm.from_mesh(nb.data)
        res = bmesh.ops.bisect_plane(
            bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
            plane_co=plane_co, plane_no=plane_no, clear_outer=True,
            clear_inner=False, dist=0.0005)
        bm.to_mesh(nb.data)
        bm.free()
        nb.matrix_world = ob.matrix_world.copy()
        ob.hide_render = True
    return cut


def remove_section_copies(cut):
    for ob in list(cut.objects):
        bpy.data.objects.remove(ob, do_unlink=True)
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            ob.hide_render = False


def measure():
    def bbox(name):
        ob = bpy.data.objects[name]
        cos = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
        xs = [c.x for c in cos]
        ys = [c.y for c in cos]
        zs = [c.z for c in cos]
        return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))

    floor = bbox("Floor_Main")
    vault = bbox("Vault_Central")
    corn = bbox("Cornice_N")
    def axis_of(tag):
        a = bbox("Rail_%s_in" % tag)
        b = bbox("Rail_%s_out" % tag)
        ca = (a[2] + a[3]) * 0.5
        cb = (b[2] + b[3]) * 0.5
        return (ca + cb) * 0.5

    axis_dist = abs(axis_of("N") - axis_of("S"))
    pxs = []
    for ob in bpy.data.objects:
        if ob.name.startswith("Pylon_N_"):
            pxs.append((bbox(ob.name)[0] + bbox(ob.name)[1]) * 0.5)
    pxs.sort()
    pitch = 0.0
    if len(pxs) > 1:
        pitch = pxs[1] - pxs[0]
    openings = len([o for o in bpy.data.objects
                    if o.name.startswith("Arch_N_")])
    chand = len([o for o in bpy.data.objects
                 if o.name.startswith("Chandelier_")])
    values = [
        ("длина платформы, м", floor[1] - floor[0], PLATFORM_LEN),
        ("ширина платформы, м", floor[3] - floor[2], PLATFORM_W),
        ("расстояние осей путей, м", axis_dist, TRACK_AXIS_DIST),
        ("проемов на сторону", openings, OPEN_KEYS),
        ("пилонов на сторону", len(pxs), N_PYLON),
        ("шаг проемов, м", pitch, OPEN_PITCH),
        ("ширина зала, м", HALL_HALF_W * 2.0, HALL_HALF_W * 2.0),
        ("карниз, м", corn[5], CORNICE_Z),
        ("замок свода, м", vault[5], CROWN_Z),
        ("люстр", chand, CHANDELIER_N),
    ]
    print("")
    print("-" * 52)
    print("ПРОВЕРКА ПОСТРОЕННОЙ МОДЕЛИ")
    print("-" * 52)
    ok = True
    for (name, got, exp) in values:
        good = abs(got - exp) < 0.002
        ok = ok and good
        status = "ok"
        if not good:
            status = "ОШИБКА"
        print("%-28s %10.4f  ожидалось %10.4f  %s" %
              (name, got, exp, status))
    print("-" * 52)
    tris = 0
    objs = 0
    for ob in bpy.data.objects:
        if ob.type == 'MESH':
            objs += 1
            me = ob.data
            me.calc_loop_triangles()
            tris += len(me.loop_triangles)
    print("объектов-мешей: %d, треугольников: %d" % (objs, tris))
    assert ok, "размеры модели не совпадают с константами"
    return objs, tris


def save_blend():
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("сохранено:", BLEND_PATH)


def main():
    t_all = time.time()
    setup_scene()
    print("построение геометрии...")
    build_floor()
    build_arcade()
    build_vaults()
    build_cornices()
    build_end_walls()
    build_track_walls()
    build_tracks()
    build_stairs()
    build_decor()
    build_signage()
    build_chandeliers()
    build_side_lighting()
    build_lights()
    build_diagram_sun()
    cams = build_cameras()
    ensure_uvs()
    if bake_textures is not None:
        # камень: ноды Brick + Noise -> тайловые PNG (glTF их не знает)
        bake_textures.save_all_textures()
        bake_textures.apply_baked_textures()
        bake_textures.assign_stone_uvs()
    objs, tris = measure()
    print("геометрия построена за %.1f с" % (time.time() - t_all))

    render_mode = arg_value("--render", "none")
    quick = has_arg("--quick")
    only = arg_value("--only", None)
    if render_mode != "none" or only is not None:
        os.makedirs(REN_DIR, exist_ok=True)
        if quick:
            samples = 24
            res = (960, 540)
        else:
            samples = 128
            res = (1920, 1080)
        setup_cycles(quick=quick, samples=samples)
        log_lines = []
        names = ["r1", "r2", "r3", "r4", "r5", "r6", "r7"]
        if only is not None:
            names = [only]
        for n in names:
            render_view(cams[n], "view_%s.png" % n, res, samples, log_lines)
        if quick:
            res_diag = (960, 210)
        else:
            res_diag = (1920, 420)
        if only is None or only == "plan":
            hide_collections(["Vaults", "Cornices", "Lighting"], True)
            diagram_world(True)
            render_view(cams["plan"], "plan.png", res_diag, samples, log_lines)
            diagram_world(False)
            hide_collections(["Vaults", "Cornices", "Lighting"], False)
        if only is None or only == "section":
            cut = make_section_copies()
            diagram_world(True)
            render_view(cams["section"], "section.png", res_diag, samples,
                        log_lines)
            diagram_world(False)
            remove_section_copies(cut)
        with open(os.path.join(REN_DIR, "render_log.txt"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(log_lines) + "\n")
    # в сохраненном файле - обычный вид 1920x1080 и камера r6
    sc = bpy.context.scene
    sc.render.resolution_x = 1920
    sc.render.resolution_y = 1080
    sc.cycles.samples = 128
    sc.camera = cams["r6"]
    save_blend()
    print("готово за %.1f с" % (time.time() - t_all))


if __name__ == "__main__":
    main()
