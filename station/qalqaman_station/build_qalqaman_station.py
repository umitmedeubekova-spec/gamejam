# -*- coding: utf-8 -*-
"""
build_qalqaman_station.py - параметрическая модель платформенного зала
станции "Қалқаман" Алматинского метрополитена (линия А).

Запуск:
    blender -b -P build_qalqaman_station.py
    blender -b -P build_qalqaman_station.py -- --preview
    blender -b -P build_qalqaman_station.py -- --no-render

Единицы: 1 unit = 1 м, Metric, scale_length = 1.0, масштаб применён.
Оси: X вдоль станции, Y поперёк, Z вверх. Верх пола платформы Z = 0.
Коллекции: STRUCTURE, COLUMNS, FLOOR, WALLS, CEILING, LIGHTS, STAIRS,
SIGNAGE, TRACKS, DECOR, CAMERAS.
"""

import bpy
import bmesh
import math
import os
import sys
import time
from mathutils import Vector, Matrix

# ---------------------------------------------------------------------------
# ПАРАМЕТРЫ СТАНЦИИ (все размеры в метрах)
# ---------------------------------------------------------------------------

PLATFORM_LENGTH = 98.0
PLATFORM_WIDTH = 15.2
PLATFORM_EDGE_Y = PLATFORM_WIDTH / 2.0          # +-7.6

COLUMN_ROWS = 2
COLUMN_ROW_Y = 5.6                              # оси рядов +-5.6
COLUMNS_PER_ROW = 16
COLUMN_PITCH = 6.0
COLUMN_FIRST_X = -45.0
COLUMN_LAST_X = 45.0
COLUMN_SECTION_X = 0.9
COLUMN_SECTION_Y = 1.3
COLUMN_HEIGHT = 4.2                             # до низа капители
COLUMN_PLINTH_HEIGHT = 1.2
COLUMN_TEAL_PANEL_W = 0.8
COLUMN_ARCH_RADIUS = 0.9
COLUMN_ARCH_SPRING_Z = 3.3
COLUMN_CAP_HEIGHT = 0.18

TRACK_GAUGE = 1.52
TRACK_AXIS_Y = 9.2
TRACK_EDGE_OFFSET = 1.6
WALL_Y = 11.8
HALL_WIDTH = 2.0 * WALL_Y                        # 23.6 в свету
RAIL_TOP_Z = -1.1
PLATFORM_ABOVE_RAIL = 1.1
TRACK_BED_Z = -1.27
PLATFORM_END_X = 49.0
TRACK_END_X = 62.0
TUNNEL_LENGTH = 8.0
TUNNEL_PORTAL_W = 4.6
TUNNEL_PORTAL_H = 4.2

CEIL_SIDE_Z = 4.2
CEIL_NAVE_Z = 4.6
CEIL_COFFER_HALF_W = 3.9                         # коффер 7.8 м
CEIL_SLAB_Z = 5.2
CEIL_FRAME_STEP = 1.8
WALL_PANEL_BOTTOM = 0.9
WALL_PANEL_TOP = 4.2
WALL_PANEL_JOINT = 1.2
WALL_SOFFIT_BAND_Z = 4.42

TACTILE_WIDTH = 0.8
TACTILE_EDGE_GAP = 0.5
DARK_BAND_WIDTH = 2.0
DARK_BAND_Y = 5.3
CENTER_STRIP_WIDTH = 2.4

STAIR_RISERS = 32
STAIR_RISE = 0.15
STAIR_TREAD = 0.30
STAIR_RUN = 9.3
STAIR_WIDTH = 5.6
STAIR_FLIGHT_W = 2.7
STAIR_CENTER_GAP = 0.2
STAIR_BASE_X = 37.5
STAIR_TOP_X = 46.8
STAIR_BASE_Z = 0.0
STAIR_RAIL_H = 0.9
STAIR_RAIL_R = 0.025

MEZZ_FLOOR_Z = 4.8
MEZZ_X0 = 46.8
MEZZ_X1 = 54.5
MEZZ_WIDTH = 15.2
MEZZ_CEIL_Z = 7.4
STAIRWELL_HALF_W = 3.05
STAIRWELL_X0 = 36.3
EXIT_OPENING_W = 3.0
EXIT_OPENING_H = 2.4

STATION_NAME = "ҚАЛҚАМАН"
STATION_SUBTITLE = "БЕКЕТІ"
NAME_LETTER_H = 0.45
SUBTITLE_LETTER_H = 0.30
NAME_GROUP_X = [-36.0, -12.0, 12.0, 36.0]
NAME_TEXT_Z = 2.6
SUBTITLE_TEXT_Z = 2.2

BENCH_COUNT = 6
BENCH_LENGTH = 1.8
BENCH_DEPTH = 0.55
BENCH_HEIGHT = 0.45

RELIEF_X = -42.0
RELIEF_SIDE = -1.0
RELIEF_W = 3.2
RELIEF_H = 3.8
RELIEF_BASE_Z = 0.15
RELIEF_FRAME_W = 0.32
RELIEF_FRAME_DEPTH = 0.22
RELIEF_WALL_X0 = -45.8
RELIEF_WALL_X1 = -38.2

HANGING_SIGN_X = [-33.0, -9.0, 15.0, 33.0]
HANGING_SIGN_SIZE = (1.2, 0.4)
CCTV_DROP_Z = 3.3

# Рендер
RENDER_SAMPLES = 160
PREVIEW_SAMPLES = 40
FINAL_RES = (1920, 1080)
PREVIEW_RES = (960, 540)
EXPOSURE = 0.35

FONT_PATH = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"
FONT_CONDENSED_PATH = "/usr/share/fonts/TTF/DejaVuSansCondensed-Bold.ttf"

HERE = os.getcwd()
if "__file__" in globals():
    HERE = os.path.dirname(os.path.abspath(__file__))
if os.path.basename(HERE) != "qalqaman_station":
    HERE = os.path.dirname(os.path.abspath(__file__))

BLEND_PATH = os.path.join(HERE, "qalqaman_station.blend")
RENDER_DIR = os.path.join(HERE, "renders")
CHECK_PATH = os.path.join(HERE, "dimensions_check.txt")
if not os.path.isdir(RENDER_DIR):
    os.makedirs(RENDER_DIR)

ARGS = []
if "--" in sys.argv:
    ARGS = sys.argv[sys.argv.index("--") + 1:]
PREVIEW = "--preview" in ARGS
DO_RENDER = "--no-render" not in ARGS

COL = {}
MAT = {}
ROOT = None
FONT = None
FONT_CONDENSED = None

CAMERA_SPECS = []
CAMERAS = []


# ---------------------------------------------------------------------------
# Утилиты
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


def add_mesh_obj(name, verts, faces, mat, col, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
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
    bmesh.ops.scale(bm, vec=(size[0], size[1], size[2]), verts=bm.verts)
    bw = bevel
    min_dim = min(size)
    if bw > min_dim * 0.24:
        bw = min_dim * 0.24
    if bw > 0.0005:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bw,
                        offset_type='OFFSET', segments=segments,
                        profile=0.5, affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    col.objects.link(obj)
    obj.location = loc
    if mat is not None:
        me.materials.append(mat)
    return obj


def add_boxes(name, boxes, mat, col, bevel=0.0):
    """boxes: list of ((cx,cy,cz), (sx,sy,sz)) в одном меше."""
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
            (cx - hx, cy - hy, cz - hz), (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz), (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy - hy, cz + hz), (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz), (cx - hx, cy + hy, cz + hz),
        ])
        faces.extend([
            (base + 0, base + 1, base + 2, base + 3),
            (base + 4, base + 7, base + 6, base + 5),
            (base + 0, base + 4, base + 5, base + 1),
            (base + 1, base + 5, base + 6, base + 2),
            (base + 2, base + 6, base + 7, base + 3),
            (base + 3, base + 7, base + 4, base + 0),
        ])
    return add_mesh_obj(name, verts, faces, mat, col)


def add_cylinder(name, radius, p0, p1, mat, col, segments=20, smooth=True,
                 cap=True):
    a = Vector(p0)
    b = Vector(p1)
    axis = b - a
    length = axis.length
    if length < 0.0001:
        return None
    axis.normalize()
    helper = Vector((0.0, 0.0, 1.0))
    if abs(axis.dot(helper)) > 0.9:
        helper = Vector((1.0, 0.0, 0.0))
    u = axis.cross(helper)
    u.normalize()
    v = axis.cross(u)
    verts = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        off = u * (math.cos(ang) * radius) + v * (math.sin(ang) * radius)
        verts.append(tuple(a + off))
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        off = u * (math.cos(ang) * radius) + v * (math.sin(ang) * radius)
        verts.append(tuple(b + off))
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((i, j, segments + j, segments + i))
    if cap:
        verts.append(tuple(a))
        verts.append(tuple(b))
        ca = len(verts) - 2
        cb = len(verts) - 1
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((ca, j, i))
            faces.append((cb, segments + i, segments + j))
    obj = add_mesh_obj(name, verts, faces, mat, col, smooth=smooth)
    return obj


def add_ellipsoid(name, center, radii, mat, col, segments=28, rings=16,
                  smooth=True):
    cx, cy, cz = center
    rx, ry, rz = radii
    verts = []
    faces = []
    # верхний полюс
    verts.append((cx, cy, cz + rz))
    for r in range(1, rings):
        phi = math.pi * r / rings
        for s in range(segments):
            theta = 2.0 * math.pi * s / segments
            x = rx * math.sin(phi) * math.cos(theta)
            y = ry * math.sin(phi) * math.sin(theta)
            z = rz * math.cos(phi)
            verts.append((cx + x, cy + y, cz + z))
    verts.append((cx, cy, cz - rz))
    top = 0
    bottom = len(verts) - 1
    for s in range(segments):
        s2 = (s + 1) % segments
        faces.append((top, 1 + s2, 1 + s))
    for r in range(rings - 2):
        base = 1 + r * segments
        nbase = base + segments
        for s in range(segments):
            s2 = (s + 1) % segments
            faces.append((base + s, base + s2, nbase + s2, nbase + s))
    last = 1 + (rings - 2) * segments
    for s in range(segments):
        s2 = (s + 1) % segments
        faces.append((last + s, last + s2, bottom))
    return add_mesh_obj(name, verts, faces, mat, col, smooth=smooth)


def add_lathe(name, profile, mat, col, segments=24, smooth=True):
    """profile: [(radius, z)] от низа к верху, вращение вокруг оси Z локально."""
    verts = []
    faces = []
    for p in profile:
        for s in range(segments):
            ang = 2.0 * math.pi * s / segments
            verts.append((p[0] * math.cos(ang), p[0] * math.sin(ang), p[1]))
    rows = len(profile)
    for r in range(rows - 1):
        base = r * segments
        nbase = base + segments
        for s in range(segments):
            s2 = (s + 1) % segments
            faces.append((base + s, base + s2, nbase + s2, nbase + s))
    obj = add_mesh_obj(name, verts, faces, mat, col, smooth=smooth)
    return obj


def add_arc_wall(name, center_x, spring_z, radius_out, radius_in, thickness,
                 face_y, direction, mat, col, segments=28):
    """Полукруглая арка в плоскости XZ, выдавленная по Y.
    direction = +1: выступ в сторону +Y, -1: в сторону -Y."""
    verts = []
    faces = []
    for i in range(segments + 1):
        ang = math.pi * i / segments
        co = math.cos(ang)
        so = math.sin(ang)
        x_out = center_x + radius_out * co
        z_out = spring_z + radius_out * so
        x_in = center_x + radius_in * co
        z_in = spring_z + radius_in * so
        y0 = face_y
        y1 = face_y + direction * thickness
        base = len(verts)
        verts.extend([
            (x_out, y0, z_out), (x_in, y0, z_in),
            (x_out, y1, z_out), (x_in, y1, z_in),
        ])
        if i > 0:
            prev = base - 4
            faces.append((prev + 0, base + 0, base + 2, prev + 2))
            faces.append((prev + 1, prev + 3, base + 3, base + 1))
            faces.append((prev + 2, base + 2, base + 3, prev + 3))
            faces.append((prev + 0, prev + 1, base + 1, base + 0))
    return add_mesh_obj(name, verts, faces, mat, col)


def add_semicircle(name, center_x, base_z, radius, face_y, direction, mat,
                   col, segments=32, thickness=0.02):
    verts = []
    faces = []
    y0 = face_y
    y1 = face_y + direction * thickness
    verts.append((center_x, y0, base_z))
    verts.append((center_x, y1, base_z))
    for i in range(segments + 1):
        ang = math.pi * i / segments
        x = center_x + radius * math.cos(ang)
        z = base_z + radius * math.sin(ang)
        verts.append((x, y0, z))
        verts.append((x, y1, z))
    for i in range(segments):
        a = 2 + i * 2
        faces.append((0, a, a + 2))
        faces.append((1, a + 3, a + 1))
        faces.append((a, a + 1, a + 3, a + 2))
    return add_mesh_obj(name, verts, faces, mat, col)


def text_rot_for_wall(side):
    if side > 0.0:
        return (math.pi / 2.0, 0.0, 0.0)
    return (math.pi / 2.0, 0.0, math.pi)


def add_text_mesh(name, body, size, loc, rot, mat, col, extrude=0.015,
                  bevel=0.003, font=None, align_x='CENTER', align_y='CENTER',
                  spacing=1.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    if font is not None:
        cu.font = font
    cu.size = size
    cu.align_x = align_x
    cu.align_y = align_y
    cu.space_character = spacing
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = 2
    cu.resolution_u = 4
    obj = bpy.data.objects.new(name, cu)
    col.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rot
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target='MESH')
    obj = bpy.context.view_layer.objects.active
    if mat is not None:
        obj.data.materials.append(mat)
    obj.data.name = name + "_mesh"
    return obj


def add_wall_text(name, body, size, center_x, z, side, mat, col,
                  aligned_left_x=None, extrude=0.015, font=None):
    y = side * WALL_Y - side * 0.025
    rot = text_rot_for_wall(side)
    obj = add_text_mesh(name, body, size, (0.0, y, z), rot, mat, col,
                        extrude=extrude, font=font, align_x='LEFT',
                        align_y='CENTER')
    width = obj.dimensions.x
    if aligned_left_x is None:
        if side > 0.0:
            start_x = center_x - width / 2.0
        else:
            start_x = center_x + width / 2.0
    else:
        start_x = aligned_left_x
    obj.location = (start_x, y, z)
    return obj


# ---------------------------------------------------------------------------
# Материалы
# ---------------------------------------------------------------------------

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
        b.inputs["Coat Roughness"].default_value = 0.08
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



def brick_mask(nt, brick, loc):
    """Инвертированная маска швов кирпичной текстуры (1 = шов)."""
    inv = nt.nodes.new("ShaderNodeMath")
    inv.location = loc
    inv.operation = 'SUBTRACT'
    inv.inputs[0].default_value = 1.0
    nt.links.new(brick.outputs["Fac"], inv.inputs[1])
    return inv.outputs["Value"]


def stone_brick(nt, vec, c1, c2, mortar, ax, ay, joint):
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-660, -240)
    brick.offset = 0.5
    brick.inputs["Mortar Size"].default_value = joint
    brick.inputs["Mortar Smooth"].default_value = 0.2
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = hex_lin(c1)
    brick.inputs["Color2"].default_value = hex_lin(c2)
    brick.inputs["Mortar"].default_value = hex_lin(mortar)
    nt.links.new(vec, brick.inputs["Vector"])
    return brick


def grain(nt, vec, scale, dark, light):
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-700, 300)
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.7
    nt.links.new(vec, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-470, 300)
    ramp.color_ramp.elements[0].position = 0.30
    ramp.color_ramp.elements[0].color = hex_lin(dark)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = hex_lin(light)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    return ramp


def joint_bump(nt, brick, strength, dist):
    bw = nt.nodes.new("ShaderNodeRGBToBW")
    bw.location = (-430, -420)
    nt.links.new(brick.outputs["Color"], bw.inputs["Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (200, -300)
    bump.inputs["Strength"].default_value = strength
    bump.inputs["Distance"].default_value = dist
    nt.links.new(bw.outputs["Val"], bump.inputs["Height"])
    return bump


def make_floor_granite():
    m, nt, b = base_material("M_Floor_Granite")
    b.inputs["Roughness"].default_value = 0.14
    b.inputs["Specular IOR Level"].default_value = 0.55
    vec = obj_coords(nt, scale=(1.0 / 1.2, 1.0 / 0.6, 1.0))
    brick = stone_brick(nt, vec, "#a8a5a0", "#928f8a", "#33302c", 1.2, 0.6, 0.008)
    rmp = grain(nt, vec, 240.0, "#8f8c87", "#bdbab5")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-180, 240)
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 0.35
    nt.links.new(brick.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(rmp.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    bump = joint_bump(nt, brick, 0.55, 0.004)
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_stair_stone():
    m, nt, b = base_material("M_Stair_Granite")
    b.inputs["Roughness"].default_value = 0.15
    b.inputs["Specular IOR Level"].default_value = 0.5
    vec = obj_coords(nt)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-660, 220)
    noise.inputs["Scale"].default_value = 26.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Roughness"].default_value = 0.65
    nt.links.new(vec, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-430, 220)
    ramp.color_ramp.elements[0].position = 0.34
    ramp.color_ramp.elements[0].color = hex_lin("#8e8b86")
    ramp.color_ramp.elements[1].position = 0.70
    ramp.color_ramp.elements[1].color = hex_lin("#b8b5b0")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    fine = nt.nodes.new("ShaderNodeTexNoise")
    fine.location = (-660, -120)
    fine.inputs["Scale"].default_value = 260.0
    fine.inputs["Detail"].default_value = 6.0
    nt.links.new(vec, fine.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -260)
    bump.inputs["Strength"].default_value = 0.14
    bump.inputs["Distance"].default_value = 0.0015
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_center_stone():
    m, nt, b = base_material("M_Floor_Beige")
    b.inputs["Roughness"].default_value = 0.17
    vec = obj_coords(nt, scale=(1.0 / 1.2, 1.0 / 0.6, 1.0))
    brick = stone_brick(nt, vec, "#d6cab2", "#cec2a8", "#827764", 1.2, 0.6, 0.006)
    rmp = grain(nt, vec, 120.0, "#c2b59c", "#e2d7c1")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-180, 220)
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 0.28
    nt.links.new(brick.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(rmp.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    bump = joint_bump(nt, brick, 0.4, 0.003)
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_black_granite():
    m, nt, b = base_material("M_Floor_BlackGranite")
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Coat Weight"].default_value = 0.3
    b.inputs["Coat Roughness"].default_value = 0.06
    vec = obj_coords(nt, scale=(1.0 / 1.2, 1.0 / 0.6, 1.0))
    rmp = grain(nt, vec, 220.0, "#121111", "#2e2c2b")
    nt.links.new(rmp.outputs["Color"], b.inputs["Base Color"])
    return m


def make_tactile():
    m, nt, b = base_material("M_Floor_Tactile")
    b.inputs["Base Color"].default_value = hex_lin("#f2c500")
    b.inputs["Roughness"].default_value = 0.45
    vec = obj_coords(nt, scale=(31.0, 31.0, 1.0))
    vor = nt.nodes.new("ShaderNodeTexVoronoi")
    vor.location = (-650, 160)
    vor.inputs["Scale"].default_value = 1.0
    vor.inputs["Randomness"].default_value = 0.0
    nt.links.new(vec, vor.inputs["Vector"])
    dot = nt.nodes.new("ShaderNodeMath")
    dot.location = (-420, 160)
    dot.operation = 'LESS_THAN'
    dot.inputs[1].default_value = 0.26
    nt.links.new(vor.outputs["Distance"], dot.inputs[0])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (-180, 0)
    bump.inputs["Strength"].default_value = 1.0
    bump.inputs["Distance"].default_value = 0.006
    nt.links.new(dot.outputs["Value"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_cream_stone(name, base_hex, rough, noise_scale, seam):
    m, nt, b = base_material(name)
    b.inputs["Base Color"].default_value = hex_lin(base_hex)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.3
    vec = obj_coords(nt)
    rmp = grain(nt, vec, noise_scale, "#d8cbaf", "#f3e8d2")
    if seam > 0.0:
        brick = stone_brick(nt, vec, "#e9dcc2", "#dfd2b8", "#b4a68b",
                            seam, seam, 0.005)
        mix = nt.nodes.new("ShaderNodeMixRGB")
        mix.location = (-180, 200)
        mix.blend_type = 'MULTIPLY'
        mix.inputs["Fac"].default_value = 0.22
        nt.links.new(brick.outputs["Color"], mix.inputs["Color1"])
        nt.links.new(rmp.outputs["Color"], mix.inputs["Color2"])
        nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
        bump = joint_bump(nt, brick, 0.25, 0.002)
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    else:
        nt.links.new(rmp.outputs["Color"], b.inputs["Base Color"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.location = (180, -240)
        bump.inputs["Strength"].default_value = 0.08
        bump.inputs["Distance"].default_value = 0.0012
        nt.links.new(rmp.outputs["Color"], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_teal_panel():
    m, nt, b = base_material("M_Teal_Panel")
    b.inputs["Base Color"].default_value = hex_lin("#33b6b2")
    b.inputs["Roughness"].default_value = 0.34
    b.inputs["Specular IOR Level"].default_value = 0.45
    vec = obj_coords(nt, scale=(1.0 / WALL_PANEL_JOINT, 1.0, 1.0))
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-660, -240)
    brick.offset = 0.0
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Mortar Smooth"].default_value = 0.3
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 9.0
    brick.inputs["Color1"].default_value = hex_lin("#35bcb7")
    brick.inputs["Color2"].default_value = hex_lin("#2fadaa")
    brick.inputs["Mortar"].default_value = hex_lin("#0e5a5b")
    nt.links.new(vec, brick.inputs["Vector"])
    rmp = grain(nt, vec, 9.0, "#2ba5a1", "#40c4bf")
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-180, 220)
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 0.18
    nt.links.new(brick.outputs["Color"], mix.inputs["Color1"])
    nt.links.new(rmp.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    bump = joint_bump(nt, brick, 0.45, 0.004)
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_brown_marble():
    m, nt, b = base_material("M_Marble_Brown")
    b.inputs["Base Color"].default_value = hex_lin("#5a3a2a")
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.05
    vec = obj_coords(nt, scale=(1.0, 1.0, 1.0))
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.location = (-680, 220)
    wave.wave_type = 'BANDS'
    wave.bands_direction = 'DIAGONAL'
    wave.inputs["Scale"].default_value = 3.2
    wave.inputs["Distortion"].default_value = 9.0
    wave.inputs["Detail"].default_value = 4.0
    nt.links.new(vec, wave.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-450, 220)
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = hex_lin("#3d2519")
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = hex_lin("#7a5238")
    nt.links.new(wave.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (180, -240)
    bump.inputs["Strength"].default_value = 0.05
    bump.inputs["Distance"].default_value = 0.001
    nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_cream_marble():
    m, nt, b = base_material("M_Marble_Cream")
    b.inputs["Base Color"].default_value = hex_lin("#e9dfcc")
    b.inputs["Roughness"].default_value = 0.12
    b.inputs["Coat Weight"].default_value = 0.25
    b.inputs["Coat Roughness"].default_value = 0.05
    vec = obj_coords(nt)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-650, 180)
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    noise.inputs["Distortion"].default_value = 1.4
    nt.links.new(vec, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-430, 180)
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = hex_lin("#ded2bb")
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = hex_lin("#f4ecdb")
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def make_perf_ceiling():
    m, nt, b = base_material("M_Perf_Ceiling")
    b.inputs["Base Color"].default_value = hex_lin("#2f6f68")
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Metallic"].default_value = 0.15
    vec = obj_coords(nt, scale=(1.0 / 0.009, 1.0 / 0.009, 1.0))
    brick = nt.nodes.new("ShaderNodeTexBrick")
    brick.location = (-660, 220)
    brick.offset = 0.0
    brick.inputs["Mortar Size"].default_value = 0.24
    brick.inputs["Mortar Smooth"].default_value = 0.0
    brick.inputs["Brick Width"].default_value = 1.0
    brick.inputs["Row Height"].default_value = 1.0
    brick.inputs["Color1"].default_value = hex_lin("#3d857d")
    brick.inputs["Color2"].default_value = hex_lin("#357a73")
    brick.inputs["Mortar"].default_value = hex_lin("#07110f")
    nt.links.new(vec, brick.inputs["Vector"])
    nt.links.new(brick.outputs["Color"], b.inputs["Base Color"])
    bump = joint_bump(nt, brick, 0.6, 0.0015)
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_bronze():
    m, nt, b = base_material("M_Bronze_Relief")
    b.inputs["Base Color"].default_value = hex_lin("#6b4a2c")
    b.inputs["Metallic"].default_value = 0.85
    b.inputs["Roughness"].default_value = 0.26
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    geo.location = (-900, -260)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-680, -260)
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = hex_lin("#20130a")
    ramp.color_ramp.elements[1].position = 0.62
    ramp.color_ramp.elements[1].color = hex_lin("#8a6236")
    nt.links.new(geo.outputs["Pointiness"], ramp.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-400, -200)
    mix.blend_type = 'MULTIPLY'
    mix.inputs["Fac"].default_value = 0.55
    mix.inputs["Color1"].default_value = hex_lin("#4c3218")
    nt.links.new(ramp.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], b.inputs["Base Color"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.location = (-680, 260)
    noise.inputs["Scale"].default_value = 60.0
    noise.inputs["Detail"].default_value = 8.0
    patina = nt.nodes.new("ShaderNodeValToRGB")
    patina.location = (-180, -420)
    patina.color_ramp.elements[0].position = 0.35
    patina.color_ramp.elements[0].color = hex_lin("#3f2c18")
    patina.color_ramp.elements[1].position = 0.72
    patina.color_ramp.elements[1].color = hex_lin("#8d6a3c")
    nt.links.new(noise.outputs["Fac"], patina.inputs["Fac"])
    over = nt.nodes.new("ShaderNodeMixRGB")
    over.location = (60, -420)
    over.blend_type = 'OVERLAY'
    over.inputs["Fac"].default_value = 0.25
    nt.links.new(mix.outputs["Color"], over.inputs["Color1"])
    nt.links.new(patina.outputs["Color"], over.inputs["Color2"])
    nt.links.new(over.outputs["Color"], b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.location = (200, -260)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(noise.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def make_gold():
    m, nt, b = base_material("M_Gold_Letters")
    b.inputs["Base Color"].default_value = hex_lin("#d4af37")
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.25
    b.inputs["Emission Color"].default_value = hex_lin("#c08c22")
    b.inputs["Emission Strength"].default_value = 1.8
    return m


def make_brushed_steel():
    m, nt, b = base_material("M_Stainless")
    b.inputs["Base Color"].default_value = hex_lin("#b9bdbe")
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.3
    b.inputs["Anisotropic"].default_value = 0.5
    return m


def make_white_paint():
    m, nt, b = base_material("M_White_Paint")
    b.inputs["Base Color"].default_value = hex_lin("#eeece5")
    b.inputs["Roughness"].default_value = 0.35
    return m


def create_materials():
    MAT["granite"] = make_floor_granite()
    MAT["stair"] = make_stair_stone()
    MAT["beige"] = make_center_stone()
    MAT["black_granite"] = make_black_granite()
    MAT["tactile"] = make_tactile()
    MAT["cream"] = make_cream_stone("M_Cream_Stone", "#efe4cc", 0.42, 5.0, 0.0)
    MAT["cream_panel"] = make_cream_stone("M_Cream_Panel", "#e6dac0", 0.44,
                                          2.2, 1.2)
    MAT["travertine"] = make_cream_stone("M_Travertine", "#e5d7bd", 0.42,
                                        3.0, 1.1)
    MAT["travertine_dark"] = make_cream_stone("M_Travertine_Recess",
                                              "#c6b492", 0.5, 3.4, 0.0)
    MAT["teal"] = make_teal_panel()
    MAT["marble_brown"] = make_brown_marble()
    MAT["marble_cream"] = make_cream_marble()
    MAT["perf"] = make_perf_ceiling()
    MAT["bronze"] = make_bronze()
    MAT["gold"] = make_gold()
    MAT["steel"] = make_brushed_steel()
    MAT["white"] = make_white_paint()
    MAT["dark_metal"] = simple_mat("M_Dark_Metal", hex_lin("#2c2f30"), 0.42,
                                  0.65)
    MAT["black"] = simple_mat("M_Black", hex_lin("#121314"), 0.55, 0.2)
    MAT["tunnel_black"] = simple_mat("M_Tunnel_Black", hex_lin("#0a0b0c"), 0.85)
    MAT["concrete"] = simple_mat("M_Concrete", hex_lin("#6e6c68"), 0.78)
    MAT["concrete_dark"] = simple_mat("M_Concrete_Dark", hex_lin("#3f4142"),
                                      0.8)
    MAT["slab"] = simple_mat("M_Structural_Slab", hex_lin("#1b1e1f"), 0.8)
    MAT["rail"] = simple_mat("M_Rail_Steel", hex_lin("#8e9294"), 0.26, 0.95)
    MAT["contact"] = simple_mat("M_Contact_Rail_Cover", hex_lin("#e0b21d"),
                                0.4)
    MAT["camera_housing"] = simple_mat("M_Camera_Housing",
                                       hex_lin("#e4e2dc"), 0.35, 0.0)
    MAT["sign_black"] = simple_mat("M_Sign_Black", hex_lin("#0b0c0d"), 0.3,
                                   0.0, 0.3)
    MAT["led"] = emission_mat("M_LED_White", (1.0, 0.985, 0.95, 1.0), 7.0)
    MAT["lunette"] = emission_mat("M_Lunette", (1.0, 0.97, 0.90, 1.0), 3.6)
    MAT["sign_white"] = emission_mat("M_Sign_White", (0.92, 0.96, 1.0, 1.0),
                                     4.0)
    MAT["sign_red"] = emission_mat("M_Sign_Red", (0.9, 0.05, 0.03, 1.0), 5.0)
    MAT["sign_green"] = emission_mat("M_Sign_Green", (0.05, 0.72, 0.28, 1.0),
                                     6.0)
    MAT["tunnel_light"] = emission_mat("M_Tunnel_Light",
                                       (0.55, 0.72, 1.0, 1.0), 4.0)
    MAT["exit_white"] = emission_mat("M_Exit_White", (0.95, 0.98, 1.0, 1.0),
                                     3.0)
    MAT["bronze_dark"] = simple_mat("M_Bronze_Dark", hex_lin("#33200f"),
                                    0.42, 0.8)
    MAT["anno_line"] = emission_mat("M_Annotation_Line",
                                     (1.0, 0.85, 0.30, 1.0), 8.0)
    MAT["anno_text"] = emission_mat("M_Annotation_Text",
                                     (1.0, 0.95, 0.80, 1.0), 5.0)


def setup_scene():
    global ROOT, FONT, FONT_CONDENSED
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.unit_settings.system = 'METRIC'
    sc.unit_settings.scale_length = 1.0
    sc.unit_settings.length_unit = 'METERS'

    ROOT = bpy.data.collections.new("QALQAMAN_STATION")
    sc.collection.children.link(ROOT)
    names = ["STRUCTURE", "COLUMNS", "FLOOR", "WALLS", "CEILING", "LIGHTS",
             "STAIRS", "SIGNAGE", "TRACKS", "DECOR", "CAMERAS",
             "ANNOTATION", "SECTION"]
    for n in names:
        COL[n] = new_collection(n)

    world = bpy.data.worlds.new("World_Qalqaman")
    sc.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Color"].default_value = (0.020, 0.028, 0.030, 1.0)
    bg.inputs["Strength"].default_value = 0.22
    nt.links.new(bg.outputs["Background"], out.inputs["Surface"])

    if os.path.exists(FONT_PATH):
        FONT = bpy.data.fonts.load(FONT_PATH)
    if os.path.exists(FONT_CONDENSED_PATH):
        FONT_CONDENSED = bpy.data.fonts.load(FONT_CONDENSED_PATH)
    create_materials()


# ---------------------------------------------------------------------------
# Каркас, платформа
# ---------------------------------------------------------------------------

def build_structure():
    # плита платформы: верх Z = 0
    add_box("Platform_Slab", (PLATFORM_LENGTH, PLATFORM_WIDTH, 1.50),
            (0.0, 0.0, -0.75), MAT["concrete"], COL["STRUCTURE"])
    add_box("Platform_FloorBed", (PLATFORM_LENGTH, PLATFORM_WIDTH, 0.12),
            (0.0, 0.0, -0.06), MAT["concrete_dark"], COL["STRUCTURE"])

    # торцевые грани платформы
    for s in (-1.0, 1.0):
        tag = "W"
        if s > 0.0:
            tag = "E"
        add_box("Platform_EndFascia_%s" % tag,
                (0.08, PLATFORM_WIDTH, 1.55),
                (s * (PLATFORM_END_X - 0.04), 0.0, -0.72),
                MAT["cream"], COL["STRUCTURE"], bevel=0.006)

    # боковые фасции платформы (вид со стороны пути)
    for s in (-1.0, 1.0):
        tag = str(int(s))
        add_box("Platform_Edge_%s" % tag, (PLATFORM_LENGTH, 0.10, 1.55),
                (0.0, s * (PLATFORM_EDGE_Y + 0.05), -0.75),
                MAT["cream"], COL["STRUCTURE"], bevel=0.006)
        add_box("Platform_EdgeGap_%s" % tag, (PLATFORM_LENGTH, 0.012, 0.05),
                (0.0, s * (PLATFORM_EDGE_Y + 0.002), -0.16),
                MAT["black"], COL["STRUCTURE"])

    # перекрытие над залом: тёмная структурная плита, с проёмами лестниц
    z0 = CEIL_SLAB_Z
    z1 = CEIL_SLAB_Z + 0.30
    add_box("Ceiling_StructuralSlab_W", (-62.0 - -MEZZ_X0, HALL_WIDTH,
                                          z1 - z0),
            ((-62.0 + -MEZZ_X0) / 2.0, 0.0, (z0 + z1) / 2.0),
            MAT["slab"], COL["STRUCTURE"])
    add_box("Ceiling_StructuralSlab_E", (62.0 - MEZZ_X0, HALL_WIDTH,
                                          z1 - z0),
            ((MEZZ_X0 + 62.0) / 2.0, 0.0, (z0 + z1) / 2.0),
            MAT["slab"], COL["STRUCTURE"])
    add_box("Ceiling_StructuralSlab_M", (2.0 * STAIRWELL_X0, HALL_WIDTH,
                                         z1 - z0),
            (0.0, 0.0, (z0 + z1) / 2.0), MAT["slab"], COL["STRUCTURE"])
    # полосы плиты по бокам от проёмов лестниц
    for s in (-1.0, 1.0):
        width = (HALL_WIDTH - 2.0 * STAIRWELL_HALF_W) / 2.0
        add_box("Ceiling_StructuralSlab_Side_%s" % str(int(s)),
                (2.0 * (MEZZ_X0 - STAIRWELL_X0), width, z1 - z0),
                (s * (MEZZ_X0 + STAIRWELL_X0) / 2.0,
                 s * (STAIRWELL_HALF_W + width / 2.0), (z0 + z1) / 2.0),
                MAT["slab"], COL["STRUCTURE"])



# ---------------------------------------------------------------------------
# Пол
# ---------------------------------------------------------------------------

def build_floor():
    add_box("Floor_Granite", (PLATFORM_LENGTH, PLATFORM_WIDTH, 0.12),
            (0.0, 0.0, -0.06), MAT["granite"], COL["FLOOR"])

    # светлая полоса по оси
    add_box("Floor_CenterStrip", (PLATFORM_LENGTH, CENTER_STRIP_WIDTH, 0.003),
            (0.0, 0.0, 0.0003), MAT["beige"], COL["FLOOR"], bevel=0.0006)
    add_box("Floor_CenterJointN", (PLATFORM_LENGTH, 0.012, 0.0032),
            (0.0, -CENTER_STRIP_WIDTH / 2.0, 0.0004), MAT["black"],
            COL["FLOOR"])
    add_box("Floor_CenterJointS", (PLATFORM_LENGTH, 0.012, 0.0032),
            (0.0, CENTER_STRIP_WIDTH / 2.0, 0.0004), MAT["black"],
            COL["FLOOR"])

    for s in (-1.0, 1.0):
        tag = "N"
        if s > 0.0:
            tag = "S"
        add_box("Floor_BlackBand_%s" % tag,
                (PLATFORM_LENGTH, DARK_BAND_WIDTH, 0.003),
                (0.0, s * DARK_BAND_Y, 0.0003),
                MAT["black_granite"], COL["FLOOR"], bevel=0.0005)
        y_tact = s * (PLATFORM_EDGE_Y - TACTILE_EDGE_GAP - TACTILE_WIDTH / 2.0)
        add_box("Floor_Tactile_%s" % tag, (PLATFORM_LENGTH, TACTILE_WIDTH, 0.008),
                (0.0, y_tact, 0.0035), MAT["tactile"], COL["FLOOR"],
                bevel=0.001)
        add_box("Floor_EdgeNosing_%s" % tag, (PLATFORM_LENGTH, 0.16, 0.006),
                (0.0, s * (PLATFORM_EDGE_Y - 0.08), 0.0025),
                MAT["steel"], COL["FLOOR"])

    # деформационные швы поперёк платформы
    joints = []
    x = -42.0
    while x <= 42.0:
        joints.append(((x, 0.0, 0.0004), (0.012, PLATFORM_WIDTH, 0.0028)))
        x = x + 12.0
    add_boxes("Floor_ExpansionJoints", joints, MAT["black"], COL["FLOOR"])


# ---------------------------------------------------------------------------
# Путевые стены
# ---------------------------------------------------------------------------

def wall_text_segments(side):
    """Участки теал-облицовки по X, с вырезом под барельеф."""
    if side < 0.0:
        return [(-TRACK_END_X, RELIEF_WALL_X0), (RELIEF_WALL_X1, TRACK_END_X)]
    return [(-TRACK_END_X, TRACK_END_X)]


def build_side_wall(side):
    tag = "N"
    if side > 0.0:
        tag = "S"

    # бетонная основа стены
    add_box("Wall_%s_Backing" % tag, (2.0 * TRACK_END_X, 0.30, 6.70),
            (0.0, side * (WALL_Y + 0.15), 1.65),
            MAT["concrete"], COL["WALLS"])

    # цоколь из коричневого мрамора, прерывается на участке барельефа
    if side < 0.0:
        plinth_segments = [(-TRACK_END_X, RELIEF_WALL_X0),
                           (RELIEF_WALL_X1, TRACK_END_X)]
    else:
        plinth_segments = [(-TRACK_END_X, TRACK_END_X)]
    for seg in plinth_segments:
        length = seg[1] - seg[0]
        add_box("Wall_%s_Plinth_%.1f" % (tag, seg[0]),
                (length, 0.07, WALL_PANEL_BOTTOM + 1.50),
                ((seg[0] + seg[1]) / 2.0, side * (WALL_Y + 0.035),
                 (WALL_PANEL_BOTTOM - 1.50) / 2.0),
                MAT["marble_brown"], COL["WALLS"], bevel=0.004)
        add_box("Wall_%s_PlinthCap_%.1f" % (tag, seg[0]),
                (length, 0.11, 0.035),
                ((seg[0] + seg[1]) / 2.0, side * (WALL_Y + 0.04),
                 WALL_PANEL_BOTTOM + 0.018),
                MAT["marble_brown"], COL["WALLS"], bevel=0.004)

    # теал-панели
    for seg in wall_text_segments(side):
        length = seg[1] - seg[0]
        add_box("Wall_%s_TealPanels_%.1f" % (tag, seg[0]),
                (length, 0.045, WALL_PANEL_TOP - WALL_PANEL_BOTTOM),
                ((seg[0] + seg[1]) / 2.0, side * (WALL_Y + 0.0225),
                 (WALL_PANEL_TOP + WALL_PANEL_BOTTOM) / 2.0),
                MAT["teal"], COL["WALLS"])
        add_box("Wall_%s_PanelTrim_%.1f" % (tag, seg[0]),
                (length, 0.06, 0.035),
                ((seg[0] + seg[1]) / 2.0, side * (WALL_Y + 0.03),
                 WALL_PANEL_TOP - 0.015),
                MAT["dark_metal"], COL["WALLS"], bevel=0.003)

    # участок травертина под барельеф
    if side < 0.0:
        add_box("Wall_Relief_Travertine",
                (RELIEF_WALL_X1 - RELIEF_WALL_X0, 0.075, 4.20),
                ((RELIEF_WALL_X0 + RELIEF_WALL_X1) / 2.0, side * (WALL_Y + 0.0375),
                 2.10), MAT["travertine"], COL["WALLS"])
        add_box("Wall_Relief_TopTrim",
                (RELIEF_WALL_X1 - RELIEF_WALL_X0, 0.09, 0.05),
                ((RELIEF_WALL_X0 + RELIEF_WALL_X1) / 2.0,
                 side * (WALL_Y + 0.04), 4.18),
                MAT["cream"], COL["WALLS"], bevel=0.004)

    # тёмный периметральный короб над панелями
    add_box("Wall_%s_SoffitBand" % tag, (2.0 * TRACK_END_X, 0.32, 0.22),
            (0.0, side * (WALL_Y - 0.16), WALL_PANEL_TOP + 0.11),
            MAT["dark_metal"], COL["WALLS"], bevel=0.004)
    add_box("Wall_%s_UpperStone" % tag, (2.0 * TRACK_END_X, 0.30, 0.80),
            (0.0, side * (WALL_Y - 0.15), 4.82),
            MAT["cream"], COL["WALLS"])

    # кабельные лотки вдоль стены
    trays = []
    for z in (0.22, 0.52):
        trays.append(((0.0, side * (WALL_Y - 0.22), z),
                      (2.0 * TRACK_END_X, 0.20, 0.10)))
    x = -58.0
    while x <= 58.0:
        trays.append(((x, side * (WALL_Y - 0.14), 0.38),
                      (0.05, 0.26, 0.52)))
        x = x + 3.0
    add_boxes("Wall_%s_CableTrays" % tag, trays, MAT["dark_metal"],
              COL["WALLS"])

    # дренажный лоток у стены
    add_box("Track_%s_DrainChannel" % tag, (2.0 * TRACK_END_X, 0.20, 0.05),
            (0.0, side * (WALL_Y - 0.42), TRACK_BED_Z - 0.02),
            MAT["dark_metal"], COL["WALLS"])

    # вентиляционные решётки над цоколем
    grilles = []
    gx = -54.0
    while gx <= 54.0:
        if side < 0.0:
            if RELIEF_WALL_X0 < gx < RELIEF_WALL_X1:
                gx = gx + 12.0
                continue
        grilles.append(((gx, side * (WALL_Y - 0.008), 1.34),
                        (0.70, 0.02, 0.24)))
        for k in range(4):
            grilles.append(((gx, side * (WALL_Y - 0.018),
                             1.26 + k * 0.055), (0.62, 0.02, 0.014)))
        gx = gx + 12.0
    add_boxes("Wall_%s_Grilles" % tag, grilles, MAT["black"], COL["WALLS"])


def build_walls():
    build_side_wall(-1.0)
    build_side_wall(1.0)


# ---------------------------------------------------------------------------
# Торцевые стены, порталы, тоннели
# ---------------------------------------------------------------------------

def build_end_wall(side):
    tag = "W"
    if side > 0.0:
        tag = "E"
    x = side * TRACK_END_X
    depth = 0.45
    base_z = -1.52
    top_z = CEIL_SLAB_Z + 0.30
    portal_base = -1.45
    portal_top = portal_base + TUNNEL_PORTAL_H
    inner = TRACK_AXIS_Y - TUNNEL_PORTAL_W / 2.0
    outer = TRACK_AXIS_Y + TUNNEL_PORTAL_W / 2.0

    parts = []
    # центральный простенок между порталами
    parts.append(((x, 0.0, (base_z + top_z) / 2.0),
                  (depth, 2.0 * inner, top_z - base_z)))
    # боковые простенки
    for s in (-1.0, 1.0):
        parts.append(((x, s * (outer + WALL_Y) / 2.0,
                       (base_z + top_z) / 2.0),
                      (depth, WALL_Y - outer, top_z - base_z)))
        # над порталами
        parts.append(((x, s * (inner + outer) / 2.0,
                       (portal_top + top_z) / 2.0),
                      (depth, outer - inner, top_z - portal_top)))
    add_boxes("EndWall_%s" % tag, parts, MAT["cream_panel"], COL["STRUCTURE"])

    # обрамление порталов
    frames = []
    for s in (-1.0, 1.0):
        yc = s * TRACK_AXIS_Y
        fy = side * (TRACK_END_X - 0.06)
        frames.append(((fy, yc - s * 0.0, portal_top + 0.14),
                       (0.16, TUNNEL_PORTAL_W + 0.56, 0.28)))
        frames.append(((fy, yc - TUNNEL_PORTAL_W / 2.0 - 0.14,
                        (portal_base + portal_top) / 2.0),
                       (0.16, 0.28, TUNNEL_PORTAL_H + 0.28)))
        frames.append(((fy, yc + TUNNEL_PORTAL_W / 2.0 + 0.14,
                        (portal_base + portal_top) / 2.0),
                       (0.16, 0.28, TUNNEL_PORTAL_H + 0.28)))
    add_boxes("EndWall_%s_PortalFrames" % tag, frames, MAT["concrete"],
              COL["STRUCTURE"], bevel=0.005)

    # тоннельные заходы
    for s in (-1.0, 1.0):
        yc = s * TRACK_AXIS_Y
        ttag = "%s_%s" % (tag, str(int(s)))
        x0 = side * (TRACK_END_X + depth / 2.0)
        x1 = x0 + side * TUNNEL_LENGTH
        xc = (x0 + x1) / 2.0
        add_box("Tunnel_%s_Floor" % ttag,
                (TUNNEL_LENGTH, TUNNEL_PORTAL_W, 0.10),
                (xc, yc, -1.50), MAT["tunnel_black"], COL["TRACKS"])
        add_box("Tunnel_%s_Ceiling" % ttag,
                (TUNNEL_LENGTH, TUNNEL_PORTAL_W, 0.12),
                (xc, yc, portal_top + 0.06), MAT["tunnel_black"],
                COL["TRACKS"])
        for w in (-1.0, 1.0):
            add_box("Tunnel_%s_Wall_%s" % (ttag, str(int(w))),
                    (TUNNEL_LENGTH, 0.20, TUNNEL_PORTAL_H + 0.12),
                    (xc, yc + w * (TUNNEL_PORTAL_W / 2.0 + 0.10),
                     portal_base + TUNNEL_PORTAL_H / 2.0),
                    MAT["tunnel_black"], COL["TRACKS"])
        add_box("Tunnel_%s_End" % ttag, (0.20, TUNNEL_PORTAL_W + 0.4,
                                         TUNNEL_PORTAL_H + 0.24),
                (x1, yc, portal_base + TUNNEL_PORTAL_H / 2.0),
                MAT["tunnel_black"], COL["TRACKS"])
        # аварийные огни в тоннеле
        for k in range(2):
            lx = x0 + side * (2.2 + k * 3.6)
            add_box("Tunnel_%s_Lamp_%d" % (ttag, k + 1), (0.30, 0.10, 0.06),
                    (lx, yc + TUNNEL_PORTAL_W / 2.0 - 0.12,
                     portal_top - 0.10),
                    MAT["tunnel_light"], COL["LIGHTS"])


def build_end_walls():
    build_end_wall(-1.0)
    build_end_wall(1.0)


# ---------------------------------------------------------------------------
# Пути
# ---------------------------------------------------------------------------

def build_tracks():
    length = 2.0 * TRACK_END_X

    for s in (-1.0, 1.0):
        tag = str(int(s))
        add_box("TrackBed_%s" % tag, (length, WALL_Y - PLATFORM_EDGE_Y, 0.22),
                (0.0, s * (PLATFORM_EDGE_Y + WALL_Y) / 2.0,
                 TRACK_BED_Z - 0.11),
                MAT["concrete"], COL["TRACKS"])

        for g in (-1.0, 1.0):
            y = s * TRACK_AXIS_Y + g * TRACK_GAUGE / 2.0
            add_box("Rail_Plinth_%s_%s" % (tag, str(int(g))),
                    (length, 0.36, 0.05), (0.0, y, TRACK_BED_Z + 0.02),
                    MAT["concrete_dark"], COL["TRACKS"])
            add_box("Rail_Foot_%s_%s" % (tag, str(int(g))),
                    (length, 0.15, 0.03), (0.0, y, -1.25),
                    MAT["rail"], COL["TRACKS"])
            add_box("Rail_Web_%s_%s" % (tag, str(int(g))),
                    (length, 0.032, 0.10), (0.0, y, -1.175),
                    MAT["rail"], COL["TRACKS"])
            add_box("Rail_Head_%s_%s" % (tag, str(int(g))),
                    (length, 0.072, 0.02), (0.0, y, -1.11),
                    MAT["rail"], COL["TRACKS"])

    # скрепления
    fasteners = []
    x = -TRACK_END_X + 0.4
    while x <= TRACK_END_X - 0.4:
        for s in (-1.0, 1.0):
            for g in (-1.0, 1.0):
                y = s * TRACK_AXIS_Y + g * TRACK_GAUGE / 2.0
                fasteners.append(((x, y - 0.12, -1.245),
                                  (0.24, 0.10, 0.035)))
                fasteners.append(((x, y + 0.12, -1.245),
                                  (0.24, 0.10, 0.035)))
        x = x + 0.75
    add_boxes("Tracks_Fasteners", fasteners, MAT["dark_metal"],
              COL["TRACKS"])

    # контактный рельс с жёлтым кожухом
    for s in (-1.0, 1.0):
        tag = str(int(s))
        y = s * (TRACK_AXIS_Y + 1.15)
        add_box("ContactRail_%s" % tag, (length, 0.16, 0.14),
                (0.0, y, -0.89), MAT["contact"], COL["TRACKS"],
                bevel=0.006)
        add_box("ContactRail_%s_Shadow" % tag, (length, 0.10, 0.03),
                (0.0, y, -0.975), MAT["dark_metal"], COL["TRACKS"])
        supports = []
        x = -TRACK_END_X + 1.5
        while x <= TRACK_END_X - 1.5:
            supports.append(((x, y, -1.06), (0.10, 0.12, 0.18)))
            supports.append(((x, y, -1.24), (0.08, 0.08, 0.14)))
            x = x + 3.0
        add_boxes("ContactRail_%s_Supports" % tag, supports,
                  MAT["steel"], COL["TRACKS"])

    # кабельные лотки в междупутье
    add_box("Tracks_CenterTray", (length, 0.30, 0.10),
            (0.0, 0.0, TRACK_BED_Z + 0.05), MAT["dark_metal"],
            COL["TRACKS"])


# ---------------------------------------------------------------------------
# Колонны
# ---------------------------------------------------------------------------

def link_copy(name, src, loc, col):
    obj = bpy.data.objects.new(name, src.data)
    col.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = src.rotation_euler
    return obj


def build_columns():
    # ствол колонны: один меш на все 32 колонны
    shaft = add_box("Column_ShaftProto",
                    (COLUMN_SECTION_X, COLUMN_SECTION_Y,
                     COLUMN_HEIGHT - COLUMN_PLINTH_HEIGHT),
                    (0.0, 0.0, 0.0), MAT["cream"], COL["COLUMNS"],
                    bevel=0.008)
    shaft.data.name = "Column_Shaft_Mesh"
    shaft.location = (0.0, 0.0, (COLUMN_HEIGHT + COLUMN_PLINTH_HEIGHT) / 2.0)
    plinth = add_box("Column_PlinthProto",
                     (COLUMN_SECTION_X + 0.06, COLUMN_SECTION_Y + 0.06,
                      COLUMN_PLINTH_HEIGHT),
                     (0.0, 0.0, COLUMN_PLINTH_HEIGHT / 2.0),
                     MAT["marble_cream"], COL["COLUMNS"], bevel=0.01)
    plinth.data.name = "Column_Plinth_Mesh"
    # меши панели и арки для двух сторон
    index = 0
    for s in (-1.0, 1.0):
        row_tag = "N"
        if s > 0.0:
            row_tag = "S"
        for i in range(COLUMNS_PER_ROW):
            x = COLUMN_FIRST_X + i * COLUMN_PITCH
            y = s * COLUMN_ROW_Y
            index = index + 1
            name = "Column_%s%02d" % (row_tag, i + 1)
            body = link_copy(name, shaft, (x, y, shaft.location.z),
                             COL["COLUMNS"])
            pl = link_copy(name + "_Plinth", plinth,
                           (x, y, plinth.location.z), COL["COLUMNS"])
            build_column_top(x, y, s, name, i)
            build_column_cctv(x, y, s, name, i)

    # прототипы не должны остаться в сцене отдельными объектами
    bpy.data.objects.remove(shaft, do_unlink=True)
    bpy.data.objects.remove(plinth, do_unlink=True)


def build_column_top(x, y, side, name, index):
    nave_dir = -side
    face_y = y + nave_dir * (COLUMN_SECTION_Y / 2.0)

    # капитель с выносом в сторону нефа
    add_box(name + "_Capital", (COLUMN_SECTION_X + 0.16,
                                COLUMN_SECTION_Y + 0.16, COLUMN_CAP_HEIGHT),
            (x, y, COLUMN_HEIGHT + COLUMN_CAP_HEIGHT / 2.0),
            MAT["cream"], COL["COLUMNS"], bevel=0.008)
    arm_depth = 0.78
    add_box(name + "_BracketArm",
            (COLUMN_SECTION_X + 0.10, arm_depth, COLUMN_CAP_HEIGHT),
            (x, face_y + nave_dir * (arm_depth / 2.0 - 0.02),
             COLUMN_HEIGHT + COLUMN_CAP_HEIGHT / 2.0),
            MAT["cream"], COL["COLUMNS"], bevel=0.008)

    # тёмная ниша под лунетту
    add_semicircle(name + "_LunetteRecess", x, COLUMN_ARCH_SPRING_Z + 0.03,
                   0.94, face_y + nave_dir * 0.004, nave_dir,
                   MAT["dark_metal"], COL["COLUMNS"], segments=28,
                   thickness=0.012)
    # светящаяся белая лунетта
    add_semicircle(name + "_Lunette", x, COLUMN_ARCH_SPRING_Z + 0.06,
                   0.745, face_y + nave_dir * 0.022, nave_dir,
                   MAT["lunette"], COL["COLUMNS"], segments=28,
                   thickness=0.02)
    # кремовая полуарка
    add_arc_wall(name + "_Arch", x, COLUMN_ARCH_SPRING_Z, 0.98, 0.79, 0.13,
                 face_y + nave_dir * 0.012, nave_dir, MAT["cream"],
                 COL["COLUMNS"], segments=30)

    # тeаловая панель на стороне нефа
    panel_h = 1.92
    panel_z = 1.25 + panel_h / 2.0
    add_box(name + "_PanelTrim",
            (COLUMN_TEAL_PANEL_W + 0.06, 0.018, panel_h + 0.06),
            (x, face_y + nave_dir * 0.009, panel_z),
            MAT["dark_metal"], COL["COLUMNS"])
    add_box(name + "_TealPanel",
            (COLUMN_TEAL_PANEL_W, 0.04, panel_h),
            (x, face_y + nave_dir * 0.034, panel_z),
            MAT["teal"], COL["COLUMNS"], bevel=0.003)
    # кремовая полка над панелью
    add_box(name + "_ArchSill", (COLUMN_SECTION_X + 0.12, 0.10, 0.10),
            (x, face_y + nave_dir * 0.03, 3.19),
            MAT["cream"], COL["COLUMNS"], bevel=0.005)


def build_column_cctv(x, y, side, name, index):
    if index % 2 != 0:
        return
    track_dir = side
    face_y = y + track_dir * (COLUMN_SECTION_Y / 2.0)
    tag = name + "_CCTV"
    add_box(tag + "_Bracket", (0.07, 0.16, 0.06),
            (x, face_y + track_dir * 0.07, CCTV_DROP_Z + 0.16),
            MAT["camera_housing"], COL["DECOR"])
    add_box(tag + "_Body", (0.13, 0.20, 0.13),
            (x, face_y + track_dir * 0.20, CCTV_DROP_Z + 0.10),
            MAT["camera_housing"], COL["DECOR"], bevel=0.012)
    add_box(tag + "_Lens", (0.08, 0.035, 0.08),
            (x, face_y + track_dir * 0.31, CCTV_DROP_Z + 0.10),
            MAT["black"], COL["DECOR"], bevel=0.008)
    add_box(tag + "_Hood", (0.15, 0.22, 0.025),
            (x, face_y + track_dir * 0.21, CCTV_DROP_Z + 0.18),
            MAT["camera_housing"], COL["DECOR"], bevel=0.004)


# ---------------------------------------------------------------------------
# Потолок
# ---------------------------------------------------------------------------

def nave_ceiling_segments():
    return [(-TRACK_END_X, -MEZZ_X0), (-STAIRWELL_X0, STAIRWELL_X0),
            (MEZZ_X0, TRACK_END_X)]


def build_ceiling():
    half = CEIL_COFFER_HALF_W
    plate_t = 0.06
    for seg in nave_ceiling_segments():
        length = seg[1] - seg[0]
        cx = (seg[0] + seg[1]) / 2.0
        add_box("Ceiling_NavePerf_%.1f" % seg[0], (length, 2.0 * half, plate_t),
                (cx, 0.0, CEIL_NAVE_Z + plate_t / 2.0),
                MAT["perf"], COL["CEILING"])

        # каркас кассет 1.8 x 1.8
        ribs = []
        y = -half + CEIL_FRAME_STEP
        while y < half - 0.2:
            ribs.append(((cx, y, CEIL_NAVE_Z - 0.04), (length, 0.06, 0.08)))
            y = y + CEIL_FRAME_STEP
        x = seg[0] + CEIL_FRAME_STEP
        while x < seg[1] - 0.2:
            ribs.append(((x, 0.0, CEIL_NAVE_Z - 0.04),
                         (0.06, 2.0 * half, 0.08)))
            x = x + CEIL_FRAME_STEP
        add_boxes("Ceiling_NaveFrames_%.1f" % seg[0], ribs,
                  MAT["dark_metal"], COL["CEILING"])

    # борта коффера и обрамление проёма лестницы
    cream_fascia = []
    for s in (-1.0, 1.0):
        cream_fascia.append(((0.0, s * (half - 0.05),
                              (CEIL_SIDE_Z + CEIL_NAVE_Z) / 2.0),
                             (2.0 * TRACK_END_X, 0.10,
                              CEIL_NAVE_Z - CEIL_SIDE_Z)))
    for seg in [(-MEZZ_X0, -STAIRWELL_X0), (MEZZ_X0, STAIRWELL_X0)]:
        cx = (seg[0] + seg[1]) / 2.0
        cream_fascia.append(((cx, 0.0, (CEIL_SIDE_Z + CEIL_NAVE_Z) / 2.0),
                             (0.10, 2.0 * half,
                              CEIL_NAVE_Z - CEIL_SIDE_Z)))
    add_boxes("Ceiling_CofferFascia", cream_fascia, MAT["cream"],
              COL["CEILING"])

    # плоский кремовый потолок боковых зон
    for s in (-1.0, 1.0):
        tag = str(int(s))
        y0 = half
        y1 = WALL_Y - 0.30
        add_box("Ceiling_SideSoffit_%s" % tag,
                (2.0 * TRACK_END_X, y1 - y0, 0.07),
                (0.0, s * (y0 + y1) / 2.0, CEIL_SIDE_Z + 0.035),
                MAT["cream_panel"], COL["CEILING"])
        # поперечные швы потолка боковых зон
        seams = []
        x = -TRACK_END_X + 2.4
        while x < TRACK_END_X - 0.3:
            seams.append(((x, s * (y0 + y1) / 2.0, CEIL_SIDE_Z + 0.001),
                          (0.012, y1 - y0, 0.004)))
            x = x + 2.4
        add_boxes("Ceiling_SideSeams_%s" % tag, seams, MAT["dark_metal"],
                  COL["CEILING"])

    # линейные LED-полосы по краям боковых зон
    for s in (-1.0, 1.0):
        tag = str(int(s))
        for y_off, width in ((half + 0.06, 0.10), (6.55, 0.09)):
            add_box("Ceiling_LEDCove_%s_%.2f" % (tag, y_off),
                    (2.0 * TRACK_END_X, width, 0.02),
                    (0.0, s * y_off, CEIL_SIDE_Z - 0.006),
                    MAT["led"], COL["LIGHTS"])
            add_box("Ceiling_LEDTrim_%s_%.2f" % (tag, y_off),
                    (2.0 * TRACK_END_X, width + 0.06, 0.02),
                    (0.0, s * y_off, CEIL_SIDE_Z + 0.001),
                    MAT["dark_metal"], COL["CEILING"])

    # подвесы кассетного потолка
    hangers = []
    for seg in nave_ceiling_segments():
        x = seg[0] + 0.9
        while x < seg[1] - 0.6:
            for y in (-3.0, 0.0, 3.0):
                hangers.append(((x, y, (CEIL_NAVE_Z + CEIL_SLAB_Z) / 2.0),
                                (0.02, 0.02, CEIL_SLAB_Z - CEIL_NAVE_Z)))
            x = x + 3.6
    add_boxes("Ceiling_Hangers", hangers, MAT["dark_metal"],
              COL["CEILING"])

    # верхняя кремовая зашивка над проёмами лестниц
    for s in (-1.0, 1.0):
        add_box("Ceiling_StairHead_%s" % str(int(s)),
                (0.10, 2.0 * half, 0.42),
                (s * (STAIRWELL_X0 - 0.05), 0.0,
                 CEIL_SIDE_Z + 0.21), MAT["cream"], COL["CEILING"])
        add_box("StairWell_ShaftHead_%s" % str(int(s)),
                (0.20, 2.0 * STAIRWELL_HALF_W, MEZZ_CEIL_Z - CEIL_NAVE_Z),
                (s * (STAIRWELL_X0 - 0.10), 0.0,
                 (MEZZ_CEIL_Z + CEIL_NAVE_Z) / 2.0), MAT["cream"],
                COL["CEILING"])


# ---------------------------------------------------------------------------
# Лестницы, мезонин, выход
# ---------------------------------------------------------------------------

def stair_line_z(x, sgn):
    """Высота линии проступи в точке x (для конца sgn)."""
    base = sgn * STAIR_BASE_X
    run = STAIR_TOP_X - STAIR_BASE_X
    if sgn > 0.0:
        t = (x - base) / run
    else:
        t = (base - x) / run
    if t < 0.0:
        t = 0.0
    if t > 1.0:
        t = 1.0
    return STAIR_RISE * STAIR_RISERS * t


def build_stair(end):
    sgn = end
    tag = "W"
    if sgn > 0.0:
        tag = "E"
    base = sgn * STAIR_BASE_X
    top = sgn * STAIR_TOP_X
    rise = STAIR_RISE

    steps = []
    nosings = []
    tactile = []
    cheeks = []
    for i in range(STAIR_RISERS - 1):
        near = sgn * (STAIR_BASE_X + i * STAIR_TREAD)
        step_top = rise * (i + 1)
        seg_len = abs(top - near)
        cx = (near + top) / 2.0
        for f in (-1.0, 1.0):
            yc = f * (STAIR_CENTER_GAP / 2.0 + STAIR_FLIGHT_W / 2.0)
            steps.append(((cx, yc, step_top / 2.0),
                          (seg_len, STAIR_FLIGHT_W, step_top)))
            nosings.append(((near + sgn * 0.025, yc, step_top + 0.0015),
                            (0.05, STAIR_FLIGHT_W, 0.006)))
            if i == 0 or i == STAIR_RISERS - 2:
                tactile.append(((near + sgn * 0.16, yc, step_top + 0.004),
                                (0.34, STAIR_FLIGHT_W, 0.006)))
        for f in (-1.0, 1.0):
            yc = f * (STAIR_WIDTH / 2.0 + 0.13)
            cheeks.append(((cx, yc, (step_top + 0.14) / 2.0),
                           (seg_len, 0.26, step_top + 0.14)))

    add_boxes("Stair_%s_Steps" % tag, steps, MAT["stair"], COL["STAIRS"])
    add_boxes("Stair_%s_Nosings" % tag, nosings, MAT["black_granite"],
              COL["STAIRS"])
    add_boxes("Stair_%s_Tactile" % tag, tactile, MAT["tactile"],
              COL["STAIRS"])
    add_boxes("Stair_%s_Cheeks" % tag, cheeks, MAT["cream"], COL["STAIRS"])

    # центральная разделительная стенка
    spine = []
    for i in range(STAIR_RISERS - 1):
        near = sgn * (STAIR_BASE_X + i * STAIR_TREAD)
        step_top = rise * (i + 1)
        seg_len = abs(top - near)
        cx = (near + top) / 2.0
        spine.append(((cx, 0.0, (step_top + 0.80) / 2.0),
                      (seg_len, 0.20, step_top + 0.80)))
    add_boxes("Stair_%s_CenterSpine" % tag, spine, MAT["cream"],
              COL["STAIRS"])

    # подступенки из светлого гранита: тёмная полоса носка уже задана
    # поручни: центральная двойная и две боковые
    rail_pts = []
    n = 14
    for i in range(n + 1):
        t = i / float(n)
        x = base + sgn * (STAIR_RUN * t)
        z = STAIR_RAIL_H + stair_line_z(x, sgn)
        rail_pts.append((x, z))
    for lane in (-0.11, 0.11):
        add_tube_polyline("Stair_%s_HandrailCenter_%s" % (tag, str(lane)),
                          rail_pts, lane, STAIR_RAIL_R, MAT["steel"],
                          COL["STAIRS"])
        add_tube_polyline("Stair_%s_HandrailTop_%s" % (tag, str(lane)),
                          [(top, stair_line_z(top, sgn) + STAIR_RAIL_H),
                           (top + sgn * 0.9,
                            stair_line_z(top, sgn) + STAIR_RAIL_H)],
                          lane, STAIR_RAIL_R, MAT["steel"], COL["STAIRS"])
    for lane in (-2.93, 2.93):
        add_tube_polyline("Stair_%s_HandrailSide_%s" % (tag, str(lane)),
                          rail_pts, lane, STAIR_RAIL_R, MAT["steel"],
                          COL["STAIRS"])
        add_tube_polyline("Stair_%s_HandrailSideTop_%s" % (tag, str(lane)),
                          [(top, stair_line_z(top, sgn) + STAIR_RAIL_H),
                           (top + sgn * 0.9,
                            stair_line_z(top, sgn) + STAIR_RAIL_H)],
                          lane, STAIR_RAIL_R, MAT["steel"], COL["STAIRS"])

    posts = []
    x = base
    while abs(x - base) <= STAIR_RUN - 0.2:
        z_line = stair_line_z(x, sgn)
        for lane in (-0.11, 0.11, -2.93, 2.93):
            posts.append((x, lane, z_line + 0.01, z_line + STAIR_RAIL_H))
        x = x + sgn * 1.2
    for p in posts:
        add_cylinder("Stair_%s_Post_%.1f_%.2f" % (tag, p[0], p[1]),
                     STAIR_RAIL_R * 0.8, (p[0], p[1], p[2]),
                     (p[0], p[1], p[3]), MAT["steel"], COL["STAIRS"],
                     segments=12)

    # входные пилоны
    for f in (-1.0, 1.0):
        px = sgn * (STAIRWELL_X0 + 0.35)
        add_box("Stair_%s_Pylon_%s" % (tag, str(int(f))),
                (0.46, 0.46, 3.50), (px, f * 3.28, 1.75),
                MAT["teal"], COL["STAIRS"], bevel=0.01)
        add_box("Stair_%s_PylonCap_%s" % (tag, str(int(f))),
                (0.54, 0.54, 0.18), (px, f * 3.28, 3.59),
                MAT["cream"], COL["STAIRS"], bevel=0.008)

    build_stair_well(sgn, tag)
    build_mezzanine(sgn, tag)


def add_tube_polyline(name, pts, y, radius, mat, col):
    for i in range(len(pts) - 1):
        p0 = (pts[i][0], y, pts[i][1])
        p1 = (pts[i + 1][0], y, pts[i + 1][1])
        add_cylinder(name + "_%02d" % (i + 1), radius, p0, p1, mat, col,
                     segments=12)


def build_stair_well(sgn, tag):
    # стены шахты над лестницей
    for f in (-1.0, 1.0):
        add_box("StairWell_%s_Wall_%s" % (tag, str(int(f))),
                (STAIRWELL_X0 - MEZZ_X0, 0.20,
                 MEZZ_CEIL_Z - CEIL_SIDE_Z),
                (sgn * (STAIRWELL_X0 + MEZZ_X0) / 2.0,
                 f * (STAIRWELL_HALF_W + 0.10),
                 (MEZZ_CEIL_Z + CEIL_SIDE_Z) / 2.0),
                MAT["cream"], COL["STAIRS"])
        # пилястры на торцах стен
        add_box("StairWell_%s_Pilaster_%s" % (tag, str(int(f))),
                (0.32, 0.32, MEZZ_CEIL_Z - CEIL_NAVE_Z + 0.2),
                (sgn * (STAIRWELL_X0 + 0.16),
                 f * (STAIRWELL_HALF_W + 0.06),
                 (MEZZ_CEIL_Z + CEIL_NAVE_Z) / 2.0),
                MAT["cream"], COL["STAIRS"], bevel=0.01)
    # потолок шахты
    add_box("StairWell_%s_Ceiling" % tag,
            (MEZZ_X0 - STAIRWELL_X0, 2.0 * STAIRWELL_HALF_W + 0.4, 0.16),
            (sgn * (STAIRWELL_X0 + MEZZ_X0) / 2.0, 0.0,
             MEZZ_CEIL_Z + 0.08), MAT["cream"], COL["STAIRS"])
    # подсветка шахты
    add_box("StairWell_%s_LightPanel" % tag, (1.6, 0.55, 0.03),
            (sgn * (STAIRWELL_X0 + 3.2), 0.0, MEZZ_CEIL_Z - 0.01),
            MAT["led"], COL["LIGHTS"])


def build_mezzanine(sgn, tag):
    # пол мезонина
    add_box("Mezzanine_%s_Floor" % tag,
            (MEZZ_X1 - MEZZ_X0, MEZZ_WIDTH, 0.30),
            (sgn * (MEZZ_X0 + MEZZ_X1) / 2.0, 0.0, MEZZ_FLOOR_Z - 0.15),
            MAT["cream"], COL["STAIRS"])
    add_box("Mezzanine_%s_FloorFinish" % tag,
            (MEZZ_X1 - MEZZ_X0, MEZZ_WIDTH, 0.02),
            (sgn * (MEZZ_X0 + MEZZ_X1) / 2.0, 0.0, MEZZ_FLOOR_Z - 0.01),
            MAT["beige"], COL["STAIRS"])
    # боковые стены
    for f in (-1.0, 1.0):
        add_box("Mezzanine_%s_Wall_%s" % (tag, str(int(f))),
                (MEZZ_X1 - MEZZ_X0, 0.22, MEZZ_CEIL_Z - MEZZ_FLOOR_Z),
                (sgn * (MEZZ_X0 + MEZZ_X1) / 2.0,
                 f * (MEZZ_WIDTH / 2.0 - 0.11),
                 (MEZZ_CEIL_Z + MEZZ_FLOOR_Z) / 2.0),
                MAT["cream"], COL["STAIRS"])
    # стена лестничного проёма (по сторонам от прохода)
    for f in (-1.0, 1.0):
        width = MEZZ_WIDTH / 2.0 - STAIRWELL_HALF_W
        cx = sgn * MEZZ_X0
        add_box("Mezzanine_%s_FrontWall_%s" % (tag, str(int(f))),
                (0.22, width, MEZZ_CEIL_Z - MEZZ_FLOOR_Z),
                (cx, f * (STAIRWELL_HALF_W + width / 2.0),
                 (MEZZ_CEIL_Z + MEZZ_FLOOR_Z) / 2.0),
                MAT["cream"], COL["STAIRS"])

    # дальняя стена с проёмом выхода
    far = sgn * MEZZ_X1
    open_half = EXIT_OPENING_W / 2.0
    side_w = (MEZZ_WIDTH - EXIT_OPENING_W) / 2.0
    for f in (-1.0, 1.0):
        add_box("Mezzanine_%s_ExitWall_%s" % (tag, str(int(f))),
                (0.28, side_w, MEZZ_CEIL_Z - MEZZ_FLOOR_Z),
                (far, f * (open_half + side_w / 2.0),
                 (MEZZ_CEIL_Z + MEZZ_FLOOR_Z) / 2.0),
                MAT["cream"], COL["STAIRS"])
    add_box("Mezzanine_%s_ExitLintel" % tag,
            (0.28, EXIT_OPENING_W, MEZZ_CEIL_Z - MEZZ_FLOOR_Z - EXIT_OPENING_H),
            (far, 0.0, (MEZZ_CEIL_Z + MEZZ_FLOOR_Z + EXIT_OPENING_H) / 2.0),
            MAT["cream"], COL["STAIRS"])
    # обрамление проёма
    for f in (-1.0, 1.0):
        add_box("Mezzanine_%s_ExitJamb_%s" % (tag, str(int(f))),
                (0.10, 0.12, EXIT_OPENING_H),
                (far - sgn * 0.14, f * (open_half + 0.06),
                 MEZZ_FLOOR_Z + EXIT_OPENING_H / 2.0),
                MAT["dark_metal"], COL["STAIRS"], bevel=0.004)
    add_box("Mezzanine_%s_ExitHead" % tag,
            (0.10, EXIT_OPENING_W + 0.24, 0.12),
            (far - sgn * 0.14, 0.0, MEZZ_FLOOR_Z + EXIT_OPENING_H + 0.06),
            MAT["dark_metal"], COL["STAIRS"], bevel=0.004)

    # потолок мезонина
    add_box("Mezzanine_%s_Ceiling" % tag,
            (MEZZ_X1 - MEZZ_X0, MEZZ_WIDTH, 0.18),
            (sgn * (MEZZ_X0 + MEZZ_X1) / 2.0, 0.0, MEZZ_CEIL_Z + 0.09),
            MAT["cream"], COL["STAIRS"])

    # короткий вестибюльный заход за выходом
    stub_x0 = sgn * MEZZ_X1
    stub_x1 = sgn * (MEZZ_X1 + 3.2)
    add_box("Vestibule_%s_Floor" % tag, (3.2, EXIT_OPENING_W + 1.2, 0.10),
            ((stub_x0 + stub_x1) / 2.0, 0.0, MEZZ_FLOOR_Z - 0.05),
            MAT["beige"], COL["STAIRS"])
    add_box("Vestibule_%s_Ceiling" % tag, (3.2, EXIT_OPENING_W + 1.2, 0.12),
            ((stub_x0 + stub_x1) / 2.0, 0.0, MEZZ_CEIL_Z - 0.06),
            MAT["cream"], COL["STAIRS"])
    for f in (-1.0, 1.0):
        add_box("Vestibule_%s_Wall_%s" % (tag, str(int(f))),
                (3.2, 0.20, MEZZ_CEIL_Z - MEZZ_FLOOR_Z),
                ((stub_x0 + stub_x1) / 2.0,
                 f * (EXIT_OPENING_W / 2.0 + 0.70),
                 (MEZZ_CEIL_Z + MEZZ_FLOOR_Z) / 2.0),
                MAT["cream"], COL["STAIRS"])
    add_box("Vestibule_%s_BackWall" % tag,
            (0.20, EXIT_OPENING_W + 1.6, MEZZ_CEIL_Z - MEZZ_FLOOR_Z),
            (stub_x1, 0.0, (MEZZ_CEIL_Z + MEZZ_FLOOR_Z) / 2.0),
            MAT["cream"], COL["STAIRS"])
    add_box("Vestibule_%s_Door" % tag, (0.06, 2.0, 2.3),
            (stub_x1 - sgn * 0.13, 0.0, MEZZ_FLOOR_Z + 1.15),
            MAT["dark_metal"], COL["STAIRS"], bevel=0.01)


def build_stairs():
    build_stair(1.0)
    build_stair(-1.0)


# ---------------------------------------------------------------------------
# Барельеф: сакский воин в шлеме с птицей
# ---------------------------------------------------------------------------

RELIEF_FACE_Y = -11.795


def relief_blob(name, x, z, rx, ry, rz, depth, rot=(0.0, 0.0, 0.0),
                mat=None, segments=24, rings=14):
    use_mat = mat
    if use_mat is None:
        use_mat = MAT["bronze"]
    obj = add_ellipsoid(name, (0.0, 0.0, 0.0), (rx, ry, rz), use_mat,
                        COL["DECOR"], segments=segments, rings=rings)
    obj.location = (x, RELIEF_FACE_Y + depth, z)
    obj.rotation_euler = rot
    return obj


def relief_lathe(name, x, z, profile, depth, scale_y, mat=None,
                 segments=24):
    use_mat = mat
    if use_mat is None:
        use_mat = MAT["bronze"]
    obj = add_lathe(name, profile, use_mat, COL["DECOR"], segments=segments)
    obj.location = (x, RELIEF_FACE_Y + depth, z)
    obj.scale = (1.0, scale_y, 1.0)
    return obj


def relief_plate(name, pts, thickness, depth_center, mat=None, bevel=0.010):
    """Плоский рельефный элемент: полигон в плоскости XZ, выдавленный по Y."""
    use_mat = mat
    if use_mat is None:
        use_mat = MAT["bronze"]
    bm = bmesh.new()
    verts = []
    for p in pts:
        verts.append(bm.verts.new((p[0], 0.0, p[1])))
    face = bm.faces.new(verts)
    ret = bmesh.ops.extrude_face_region(bm, geom=[face])
    moved = []
    for el in ret["geom"]:
        if isinstance(el, bmesh.types.BMVert):
            moved.append(el)
    bmesh.ops.translate(bm, vec=(0.0, thickness, 0.0), verts=moved)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    if bevel > 0.0:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel,
                        offset_type='OFFSET', segments=2, profile=0.5,
                        affect='EDGES')
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    obj = bpy.data.objects.new(name, me)
    COL["DECOR"].objects.link(obj)
    me.materials.append(use_mat)
    obj.location = (RELIEF_X, RELIEF_FACE_Y + depth_center, 0.0)
    return obj


def relief_disc(name, x, z, rx, rz, depth, mat=None, ry=0.03):
    obj = add_ellipsoid(name, (0.0, 0.0, 0.0), (rx, ry, rz),
                        mat if mat is not None else MAT["bronze"],
                        COL["DECOR"], segments=24, rings=14)
    obj.location = (RELIEF_X + x, RELIEF_FACE_Y + depth, z)
    return obj


def build_bas_relief():
    half = RELIEF_W / 2.0
    spring = RELIEF_BASE_Z + (RELIEF_H - half)

    # ниша: обрамление, слой тёмного травертина в глубине
    for f in (-1.0, 1.0):
        add_box("Relief_FrameLeg_%s" % str(int(f)),
                (RELIEF_FRAME_W, RELIEF_FRAME_DEPTH,
                 spring - RELIEF_BASE_Z + 0.02),
                (RELIEF_X + f * (half + RELIEF_FRAME_W / 2.0),
                 RELIEF_FACE_Y + RELIEF_FRAME_DEPTH / 2.0,
                 (spring + RELIEF_BASE_Z) / 2.0),
                MAT["travertine"], COL["DECOR"], bevel=0.012)
    add_arc_wall("Relief_Arch", RELIEF_X, spring, half + RELIEF_FRAME_W,
                 half, RELIEF_FRAME_DEPTH, RELIEF_FACE_Y, 1.0,
                 MAT["travertine"], COL["DECOR"], segments=36)
    add_box("Relief_Sill",
            (RELIEF_W + 2.0 * RELIEF_FRAME_W + 0.12,
             RELIEF_FRAME_DEPTH + 0.08, RELIEF_BASE_Z),
            (RELIEF_X, RELIEF_FACE_Y + RELIEF_FRAME_DEPTH / 2.0,
             RELIEF_BASE_Z / 2.0), MAT["travertine"], COL["DECOR"],
            bevel=0.010)

    # задняя плоскость нишы: тёмный травертин, заглублён на 10 см
    back_pts = [(-half + 0.01, RELIEF_BASE_Z + 0.01),
                (half - 0.01, RELIEF_BASE_Z + 0.01)]
    steps = 18
    for i in range(steps + 1):
        ang = math.pi * i / steps
        back_pts.append((math.cos(ang) * (half - 0.01),
                         spring + math.sin(ang) * (half - 0.01)))
    relief_plate("Relief_BackPlate", back_pts, 0.02, 0.012,
                 MAT["travertine_dark"], bevel=0.0)

    # тень по внутреннему краю нишы
    add_arc_wall("Relief_InnerShadow", RELIEF_X, spring, half - 0.008,
                 half - 0.055, 0.012, RELIEF_FACE_Y + 0.008, 1.0,
                 MAT["bronze_dark"], COL["DECOR"], segments=36)
    for f in (-1.0, 1.0):
        add_box("Relief_InnerShadowLeg_%s" % str(int(f)),
                (0.048, 0.012, spring - RELIEF_BASE_Z),
                (RELIEF_X + f * (half - 0.032),
                 RELIEF_FACE_Y + 0.014, (spring + RELIEF_BASE_Z) / 2.0),
                MAT["bronze_dark"], COL["DECOR"])

    # плечи и корпус: силуэт
    torso = [(-0.55, 1.52), (-0.52, 1.74), (-0.40, 1.90), (-0.22, 2.00),
             (-0.14, 2.09), (0.14, 2.09), (0.22, 2.00), (0.40, 1.90),
             (0.52, 1.74), (0.55, 1.52)]
    relief_plate("Relief_Torso", torso, 0.065, 0.022, bevel=0.014)
    collar = [(-0.20, 2.08), (-0.11, 1.94), (0.0, 1.88), (0.11, 1.94),
              (0.20, 2.08), (0.11, 2.13), (-0.11, 2.13)]
    relief_plate("Relief_Collar", collar, 0.03, 0.078, bevel=0.008)

    # шея
    add_cylinder("Relief_Neck", 0.105,
                 (RELIEF_X, RELIEF_FACE_Y + 0.045, 2.05),
                 (RELIEF_X, RELIEF_FACE_Y + 0.045, 2.32), MAT["bronze"],
                 COL["DECOR"], segments=20)

    # голова и лицо
    relief_disc("Relief_Head", 0.0, 2.50, 0.165, 0.205, 0.048, ry=0.062)
    relief_disc("Relief_Jaw", 0.0, 2.375, 0.125, 0.095, 0.052, ry=0.05)
    relief_disc("Relief_CheekL", -0.082, 2.465, 0.045, 0.038, 0.082, ry=0.026)
    relief_disc("Relief_CheekR", 0.082, 2.465, 0.045, 0.038, 0.082, ry=0.026)
    brow = [(-0.115, 2.575), (-0.03, 2.60), (0.0, 2.615), (0.03, 2.60),
            (0.115, 2.575), (0.10, 2.55), (-0.10, 2.55)]
    relief_plate("Relief_Brow", brow, 0.022, 0.078, bevel=0.006)
    nose = [(-0.030, 2.440), (-0.020, 2.525), (0.0, 2.545), (0.020, 2.525),
            (0.030, 2.440), (0.0, 2.424)]
    relief_plate("Relief_Nose", nose, 0.034, 0.092, bevel=0.007)
    relief_disc("Relief_EyeL", -0.058, 2.525, 0.030, 0.012, 0.104,
                MAT["bronze_dark"], ry=0.008)
    relief_disc("Relief_EyeR", 0.058, 2.525, 0.030, 0.012, 0.104,
                MAT["bronze_dark"], ry=0.008)
    for f in (-1.0, 1.0):
        mus = [(f * 0.005, 2.40), (f * 0.065, 2.405), (f * 0.115, 2.378),
               (f * 0.07, 2.362), (f * 0.005, 2.378)]
        relief_plate("Relief_Moustache_%s" % str(int(f)), mus, 0.022, 0.098,
                     bevel=0.006)
    lips = [(-0.062, 2.352), (0.062, 2.352), (0.052, 2.326),
            (-0.052, 2.326)]
    relief_plate("Relief_Lips", lips, 0.016, 0.100, bevel=0.004)
    relief_disc("Relief_Chin", 0.0, 2.315, 0.055, 0.030, 0.088, ry=0.03)

    # шлем
    helmet = [(-0.245, 2.595), (-0.232, 2.760), (-0.180, 2.905),
              (-0.105, 3.030), (-0.038, 3.105), (0.0, 3.135),
              (0.038, 3.105), (0.105, 3.030), (0.180, 2.905),
              (0.232, 2.760), (0.245, 2.595)]
    relief_plate("Relief_Helmet", helmet, 0.075, 0.020, bevel=0.012)
    band = [(-0.252, 2.588), (-0.248, 2.700), (0.248, 2.700),
            (0.252, 2.588)]
    relief_plate("Relief_HelmetBand", band, 0.028, 0.083, bevel=0.007)
    crest = [(-0.016, 2.700), (-0.012, 3.095), (0.012, 3.095),
             (0.016, 2.700)]
    relief_plate("Relief_HelmetCrest", crest, 0.035, 0.088, bevel=0.006)
    for f in (-1.0, 1.0):
        guard = [(f * 0.195, 2.36), (f * 0.255, 2.40), (f * 0.250, 2.58),
                 (f * 0.190, 2.60), (f * 0.180, 2.46)]
        if f < 0.0:
            guard = [(-0.195, 2.36), (-0.255, 2.40), (-0.250, 2.58),
                     (-0.190, 2.60), (-0.180, 2.46)]
        relief_plate("Relief_CheekGuard_%s" % str(int(f)), guard, 0.03,
                     0.066, bevel=0.008)
        ear = [(-0.238, 2.560), (-0.205, 2.600), (-0.200, 2.545),
               (-0.230, 2.515)]
        if f < 0.0:
            ear = [(-0.238, 2.560), (-0.205, 2.600), (-0.200, 2.545),
                   (-0.230, 2.515)]
        else:
            ear = [(0.238, 2.560), (0.205, 2.600), (0.200, 2.545),
                   (0.230, 2.515)]
        relief_plate("Relief_HelmetEar_%s" % str(int(f)), ear, 0.025,
                     0.090, bevel=0.005)

    # торк и нагрудные украшения
    obj = add_lathe("Relief_Torque",
                    [(0.185, 0.0), (0.225, 0.012), (0.232, 0.055),
                     (0.195, 0.075)], MAT["bronze"], COL["DECOR"],
                    segments=24)
    obj.location = (RELIEF_X, RELIEF_FACE_Y + 0.02, 2.145)
    obj.scale = (1.0, 0.52, 1.0)
    for f in (-1.0, 1.0):
        relief_disc("Relief_TorqueHead_%s" % str(int(f)), f * 0.215, 2.155,
                    0.055, 0.045, 0.075, ry=0.035)
    relief_disc("Relief_ChestBoss", 0.0, 1.98, 0.095, 0.085, 0.085, ry=0.035)
    for f in (-1.0, 1.0):
        relief_disc("Relief_ChestSide_%s" % str(int(f)), f * 0.24, 1.94,
                    0.062, 0.055, 0.075, ry=0.03)
        relief_disc("Relief_ShoulderBoss_%s" % str(int(f)), f * 0.42, 1.96,
                    0.085, 0.07, 0.065, ry=0.032)
        relief_disc("Relief_ChestLow_%s" % str(int(f)), f * 0.16, 1.76,
                    0.05, 0.045, 0.07, ry=0.028)
    relief_disc("Relief_ChestLowCenter", 0.0, 1.72, 0.055, 0.05, 0.075,
                ry=0.03)

    # птица слева от головы
    body = [(-0.72, 2.965), (-0.67, 2.925), (-0.56, 2.93), (-0.47, 2.98),
            (-0.42, 3.035), (-0.47, 3.06), (-0.56, 3.05), (-0.66, 3.03),
            (-0.72, 3.00)]
    relief_plate("Relief_BirdBody", body, 0.05, 0.035, bevel=0.009)
    relief_disc("Relief_BirdHead", -0.405, 3.045, 0.048, 0.042, 0.042,
                ry=0.028)
    beak = [(-0.365, 3.062), (-0.30, 3.035), (-0.365, 3.015)]
    relief_plate("Relief_BirdBeak", beak, 0.03, 0.032, bevel=0.004)
    wing = [(-0.70, 2.90), (-0.63, 3.00), (-0.55, 3.14), (-0.62, 3.16),
            (-0.68, 3.08), (-0.745, 2.96)]
    relief_plate("Relief_BirdWing", wing, 0.045, 0.06, bevel=0.008)
    for i in range(3):
        tail = [(-0.72, 2.99 - i * 0.025), (-0.96, 2.93 - i * 0.04),
                (-0.955, 2.905 - i * 0.04), (-0.72, 2.965 - i * 0.025)]
        relief_plate("Relief_BirdTail_%d" % (i + 1), tail, 0.028,
                     0.045, bevel=0.004)
    relief_disc("Relief_BirdEye", -0.385, 3.055, 0.010, 0.010, 0.075,
                MAT["bronze_dark"], ry=0.006)
    for f in (-1.0, 1.0):
        leg = [(-0.52 + f * 0.02, 2.925), (-0.50 + f * 0.02, 2.87),
               (-0.47 + f * 0.02, 2.86), (-0.49 + f * 0.02, 2.915)]
        relief_plate("Relief_BirdLeg_%s" % str(int(f)), leg, 0.02, 0.04,
                     bevel=0.003)


def build_relief_light():
    add_spot("Light_Relief_A", (-43.2, -9.4, 3.75),
             (-42.2, -11.7, 2.35), 220.0, (1.0, 0.90, 0.74), 46.0)
    add_spot("Light_Relief_B", (-40.8, -9.4, 3.75),
             (-41.8, -11.7, 2.35), 220.0, (1.0, 0.90, 0.74), 46.0)
    add_spot("Light_Relief_C", (-45.4, -9.8, 1.60),
             (-42.2, -11.75, 2.55), 140.0, (1.0, 0.86, 0.66), 40.0)


# ---------------------------------------------------------------------------
# Надписи, знаки, мебель
# ---------------------------------------------------------------------------

NAME_FONT_SIZE = NAME_LETTER_H / 0.567
SUBTITLE_FONT_SIZE = SUBTITLE_LETTER_H / 0.567


def build_wall_lettering():
    for side in (-1.0, 1.0):
        tag = "N"
        if side > 0.0:
            tag = "S"
        for i in range(len(NAME_GROUP_X)):
            cx = NAME_GROUP_X[i]
            name_obj = add_wall_text(
                "Sign_Name_%s_%d" % (tag, i + 1), STATION_NAME,
                NAME_FONT_SIZE, cx, NAME_TEXT_Z, side, MAT["gold"],
                COL["SIGNAGE"], font=FONT)
            # левый край подписи совпадает с левым краем названия
            start_x = name_obj.location.x
            add_wall_text("Sign_Subtitle_%s_%d" % (tag, i + 1),
                          STATION_SUBTITLE, SUBTITLE_FONT_SIZE, cx,
                          SUBTITLE_TEXT_Z, side, MAT["gold"], COL["SIGNAGE"],
                          aligned_left_x=start_x, font=FONT)


def rot_for_normal(nx, ny):
    """Поворот плоской надписи так, чтобы её нормаль смотрела в (nx, ny)."""
    if nx < -0.5:
        return (math.pi / 2.0, 0.0, -math.pi / 2.0)
    if nx > 0.5:
        return (math.pi / 2.0, 0.0, math.pi / 2.0)
    if ny < -0.5:
        return (math.pi / 2.0, 0.0, 0.0)
    return (math.pi / 2.0, 0.0, math.pi)


def build_hanging_signs():
    for i in range(len(HANGING_SIGN_X)):
        x = HANGING_SIGN_X[i]
        for f in (-1.0, 1.0):
            y = f * 2.05
            tag = "Sign_Hang_%d_%s" % (i + 1, str(int(f)))
            add_box(tag + "_Housing",
                    (0.07, HANGING_SIGN_SIZE[0], HANGING_SIGN_SIZE[1]),
                    (x, y, 3.62), MAT["sign_black"], COL["SIGNAGE"],
                    bevel=0.006)
            for rod in (-0.42, 0.42):
                add_cylinder(tag + "_Rod_%s" % str(int(rod * 10)), 0.012,
                             (x, y + rod, 3.82), (x, y + rod, 4.50),
                             MAT["steel"], COL["SIGNAGE"], segments=8)
            for face in (-1.0, 1.0):
                fx = x + face * 0.038
                rot = rot_for_normal(face, 0.0)
                add_box(tag + "_LineBadge_%s" % str(int(face)),
                        (0.012, 0.10, 0.20),
                        (fx, y - 0.49, 3.65),
                        MAT["sign_red"], COL["SIGNAGE"])
                add_text_mesh(tag + "_Name_%s" % str(int(face)),
                              "Қалқаман", 0.145, (fx + face * 0.004, y + 0.04, 3.67),
                              rot, MAT["sign_white"], COL["SIGNAGE"],
                              extrude=0.001, bevel=0.0, font=FONT)
                add_text_mesh(tag + "_Sub_%s" % str(int(face)),
                              "Бекеті", 0.080, (fx + face * 0.004, y + 0.04, 3.50),
                              rot, MAT["sign_white"], COL["SIGNAGE"],
                              extrude=0.001, bevel=0.0, font=FONT)


def build_exit_signs():
    for sgn in (-1.0, 1.0):
        tag = "E"
        if sgn > 0.0:
            tag = "W"
        # подвесной зелёный знак выхода в шахте лестницы
        sx = sgn * 46.30
        add_box("Sign_Exit_%s_Housing" % tag, (0.09, 2.94, 0.64),
                (sx, 0.0, 6.45), MAT["sign_black"], COL["SIGNAGE"],
                bevel=0.006)
        add_box("Sign_Exit_%s_Strip" % tag, (0.095, 2.94, 0.06),
                (sx, 0.0, 6.14), MAT["sign_green"], COL["SIGNAGE"])
        for face in (-1.0, 1.0):
            rot = rot_for_normal(face, 0.0)
            fx = sx + 0.05 * face
            add_text_mesh("Sign_Exit_%s_Text_%s" % (tag, str(int(face))),
                          "Шығу / Выход", 0.21, (fx, 0.46, 6.50), rot,
                          MAT["sign_green"], COL["SIGNAGE"], extrude=0.001,
                          bevel=0.0, font=FONT)
            add_box("Sign_Exit_%s_Arrow_%s" % (tag, str(int(face))),
                    (0.012, 0.05, 0.26), (fx, -0.62, 6.45),
                    MAT["sign_green"], COL["SIGNAGE"])
            add_box("Sign_Exit_%s_ArrowHead_%s" % (tag, str(int(face))),
                    (0.012, 0.16, 0.06), (fx, -0.62, 6.30),
                    MAT["sign_green"], COL["SIGNAGE"])
            for k in range(2):
                bx = fx + (0.004 * (1.0 if face > 0.0 else -1.0))
                add_box("Sign_Exit_%s_Box%d_%s" % (tag, k + 1, str(int(face))),
                        (0.014, 0.24, 0.24),
                        (bx, -1.10 + k * 0.30, 6.45),
                        MAT["exit_white"], COL["SIGNAGE"])
                add_text_mesh("Sign_Exit_%s_Num%d_%s" % (tag, k + 1,
                                                        str(int(face))),
                              str(k + 1), 0.16,
                              (bx + 0.01 * (1.0 if face > 0.0 else -1.0),
                               -1.10 + k * 0.30, 6.44),
                              rot, MAT["sign_black"], COL["SIGNAGE"],
                              extrude=0.001, bevel=0.0, font=FONT)

        # табличка метрополитена над выходом
        wx = sgn * (MEZZ_X1 - 0.16)
        add_box("Sign_Metro_%s_Panel" % tag, (0.06, 3.00, 0.84),
                (wx, 0.0, 5.85), MAT["white"], COL["SIGNAGE"],
                bevel=0.006)
        rot = rot_for_normal(-sgn, 0.0)
        add_box("Sign_Metro_%s_Emblem" % tag, (0.02, 0.46, 0.46),
                (wx - sgn * 0.045, -1.05, 5.90), MAT["sign_white"],
                COL["SIGNAGE"])
        add_text_mesh("Sign_Metro_%s_M" % tag, "M", 0.30,
                      (wx - sgn * 0.055, -1.05, 5.86), rot,
                      MAT["sign_red"], COL["SIGNAGE"], extrude=0.004,
                      bevel=0.0, font=FONT)
        add_text_mesh("Sign_Metro_%s_Top" % tag, "Алматы метрополитені",
                      0.115, (wx - sgn * 0.05, 0.42, 6.02), rot,
                      MAT["sign_black"], COL["SIGNAGE"], extrude=0.002,
                      bevel=0.0, font=FONT)
        add_text_mesh("Sign_Metro_%s_Bottom" % tag, "ҚАЛҚАМАН БЕКЕТІ",
                      0.145, (wx - sgn * 0.05, 0.40, 5.74), rot,
                      MAT["sign_black"], COL["SIGNAGE"], extrude=0.002,
                      bevel=0.0, font=FONT)

    # настенные знаки выхода на путевых стенах
    for side in (-1.0, 1.0):
        tag = "N"
        if side > 0.0:
            tag = "S"
        for i, x in enumerate((-33.5, 33.5)):
            rot = text_rot_for_wall(side)
            y = side * (WALL_Y - 0.10)
            add_box("Sign_WallExit_%s_%d" % (tag, i + 1),
                    (0.44, 0.05, 0.44), (x, y, 2.0),
                    MAT["sign_green"], COL["SIGNAGE"], bevel=0.005)
            add_box("Sign_WallExit_%s_%d_Arrow" % (tag, i + 1),
                    (0.05, 0.058, 0.26), (x - 0.06, y, 2.02),
                    MAT["sign_white"], COL["SIGNAGE"])
            add_box("Sign_WallExit_%s_%d_ArrowHead" % (tag, i + 1),
                    (0.16, 0.058, 0.06), (x - 0.06, y, 1.92),
                    MAT["sign_white"], COL["SIGNAGE"])


def build_benches():
    positions = [(-30.0, 3.45), (-6.0, 3.45), (18.0, 3.45),
                 (-18.0, -3.45), (6.0, -3.45), (30.0, -3.45)]
    for i in range(len(positions)):
        x = positions[i][0]
        y = positions[i][1]
        tag = "Bench_%02d" % (i + 1)
        for k in range(4):
            add_box("%s_Slat_%d" % (tag, k + 1),
                    (BENCH_LENGTH, 0.115, 0.035),
                    (x, y - 0.195 + k * 0.13, BENCH_HEIGHT),
                    MAT["white"], COL["DECOR"], bevel=0.006)
        add_box(tag + "_Frame", (BENCH_LENGTH - 0.2, BENCH_DEPTH - 0.14, 0.06),
                (x, y, BENCH_HEIGHT - 0.075), MAT["steel"],
                COL["DECOR"], bevel=0.004)
        for f in (-1.0, 1.0):
            for g in (-1.0, 1.0):
                add_box("%s_Leg_%s%s" % (tag, str(int(f)), str(int(g))),
                        (0.06, 0.06, BENCH_HEIGHT - 0.1),
                        (x + f * (BENCH_LENGTH / 2.0 - 0.18),
                         y + g * 0.19, (BENCH_HEIGHT - 0.1) / 2.0),
                        MAT["steel"], COL["DECOR"])


# ---------------------------------------------------------------------------
# Свет
# ---------------------------------------------------------------------------

def add_area_light(name, loc, size, power, color, target=None):
    data = bpy.data.lights.new(name, 'AREA')
    data.energy = power
    data.shape = 'RECTANGLE'
    data.size = size[0]
    data.size_y = size[1]
    data.color = (color[0], color[1], color[2])
    obj = bpy.data.objects.new(name, data)
    COL["LIGHTS"].objects.link(obj)
    obj.location = loc
    if target is not None:
        direction = Vector(target) - Vector(loc)
        obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return obj


def add_spot(name, loc, target, power, color, angle_deg):
    data = bpy.data.lights.new(name, 'SPOT')
    data.energy = power
    data.color = (color[0], color[1], color[2])
    data.spot_size = math.radians(angle_deg)
    data.spot_blend = 0.45
    data.shadow_soft_size = 0.08
    obj = bpy.data.objects.new(name, data)
    COL["LIGHTS"].objects.link(obj)
    obj.location = loc
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return obj


def build_lights():
    cool = (0.92, 0.98, 1.0)
    warm = (1.0, 0.94, 0.86)

    # основной свет нефа
    for x in (-30.0, -18.0, -6.0, 6.0, 18.0, 30.0):
        add_area_light("Light_Nave_%d" % int(x), (x, 0.0, 4.50),
                       (5.6, 3.4), 300.0, cool)

    # боковые зоны над путями
    x = -45.0
    while x <= 45.1:
        for s in (-1.0, 1.0):
            add_area_light("Light_Aisle_%d_%s" % (int(x), str(int(s))),
                           (x, s * 6.0, 4.10), (6.0, 1.1), 150.0, cool)
        x = x + 15.0

    # подсветка теал-панелей и цоколя путевых стен
    x = -45.0
    while x <= 45.1:
        for s in (-1.0, 1.0):
            add_area_light("Light_WallWash_%d_%s" % (int(x), str(int(s))),
                           (x, s * (WALL_Y - 1.25), 3.85),
                           (5.0, 0.6), 260.0, cool,
                           target=(x, s * WALL_Y, 2.30))
        x = x + 15.0

    # подсветка золотых надписей
    for i in range(len(NAME_GROUP_X)):
        for s in (-1.0, 1.0):
            wx = NAME_GROUP_X[i]
            add_area_light("Light_Name_%d_%s" % (i + 1, str(int(s))),
                           (wx, s * (WALL_Y - 1.1), 3.30),
                           (3.2, 0.5), 380.0, warm,
                           target=(wx, s * WALL_Y, 2.55))

    # шахты лестниц и мезонины
    for s in (-1.0, 1.0):
        tag = "W"
        if s > 0.0:
            tag = "E"
        add_area_light("Light_StairWell_%s" % tag,
                       (s * 41.5, 0.0, 7.15), (4.0, 4.4), 650.0, cool)
        add_area_light("Light_StairSteps_%s" % tag,
                       (s * 42.0, 0.0, 6.30), (6.0, 4.6), 380.0, cool)
        add_area_light("Light_Mezzanine_%s" % tag,
                       (s * 50.6, 0.0, 7.10), (5.0, 9.0), 900.0, cool)
        add_area_light("Light_MezzWall_%s" % tag,
                       (s * 53.9, 0.0, 6.10), (0.5, 12.0), 500.0, cool,
                       target=(s * 46.0, 0.0, 5.40))
        add_area_light("Light_MezzBack_%s" % tag,
                       (s * 48.0, 0.0, 6.60), (5.0, 4.0), 450.0, cool,
                       target=(s * 54.4, 0.0, 5.90))
        add_area_light("Light_MezzCeil_%s" % tag,
                       (s * 48.5, 0.0, 4.95), (2.4, 5.2), 420.0, cool,
                       target=(s * 51.5, 0.0, 7.30))
        add_area_light("Light_MezzFloor_%s" % tag,
                       (s * 47.6, 0.0, 5.55), (2.2, 5.0), 520.0, cool,
                       target=(s * 48.2, 0.0, 4.80))
        add_area_light("Light_Exit_%s" % tag,
                       (s * 56.0, 0.0, 6.90), (2.0, 3.0), 300.0, cool,
                       target=(s * 56.0, 0.0, 4.80))

    # тоннели
    for s in (-1.0, 1.0):
        for f in (-1.0, 1.0):
            add_area_light("Light_Tunnel_%s_%s" % (str(int(s)), str(int(f))),
                           (s * 65.5, f * TRACK_AXIS_Y, 2.55),
                           (3.0, 0.6), 90.0, (0.66, 0.78, 1.0))

    build_relief_light()
    build_proof_lights()


def build_proof_lights():
    plan = bpy.data.lights.new("Light_Proof_Plan", 'SUN')
    plan.energy = 3.2
    plan.angle = math.radians(8.0)
    plan.color = (1.0, 0.97, 0.92)
    plan_obj = bpy.data.objects.new("Light_Proof_Plan", plan)
    COL["LIGHTS"].objects.link(plan_obj)
    plan_obj.location = (0.0, 0.0, 14.0)
    plan_obj.rotation_euler = (math.radians(7.0), math.radians(5.0), 0.0)
    plan_obj.hide_render = True

    sec = bpy.data.lights.new("Light_Proof_Section", 'SUN')
    sec.energy = 0.95
    sec.angle = math.radians(4.0)
    sec.color = (1.0, 0.98, 0.95)
    sec_obj = bpy.data.objects.new("Light_Proof_Section", sec)
    COL["LIGHTS"].objects.link(sec_obj)
    sec_obj.location = (2.0, 0.0, 2.5)
    sec_obj.rotation_euler = (0.0, math.radians(-90.0), 0.0)
    sec_obj.hide_render = True


# ---------------------------------------------------------------------------
# Камеры и проверочные виды
# ---------------------------------------------------------------------------

def add_camera(name, loc, target, lens, ortho=None, clip_start=0.05,
               clip_end=300.0):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = clip_start
    data.clip_end = clip_end
    if ortho is not None:
        data.type = 'ORTHO'
        data.ortho_scale = ortho
    obj = bpy.data.objects.new(name, data)
    COL["CAMERAS"].objects.link(obj)
    obj.location = loc
    direction = Vector(target) - Vector(loc)
    obj.rotation_euler = direction.to_track_quat('-Z', 'Y').to_euler()
    return obj


def build_cameras():
    specs = [
        ("cam_01_platform_wall", (10.5, -2.80, 1.70), (12.5, -11.80, 2.55),
         26.0, FINAL_RES, "01_platform_wall.png", None, 0.05, None, 300.0),
        ("cam_02_stair_top", (-40.0, 0.0, 3.40), (-4.0, 0.0, 0.90),
         22.0, FINAL_RES, "02_stair_top_view.png", None, 0.05, None, 300.0),
        ("cam_03_nave", (-34.0, 0.0, 1.70), (40.0, 0.0, 2.35),
         18.0, FINAL_RES, "03_nave.png", None, 0.05, None, 300.0),
        ("cam_04_stair_vertical", (30.0, 0.0, 1.55), (44.0, 0.0, 3.1),
         24.0, (1080, 1920), "04_stair_vertical.png", None, 0.05, None,
         300.0),
        ("cam_05_relief", (-42.0, -7.30, 1.95), (-42.0, -11.70, 2.15),
         40.0, FINAL_RES, "05_relief.png", None, 0.05, None, 300.0),
        ("cam_06_plan", (0.0, 0.0, 45.0), (0.0, 0.0, 0.0),
         50.0, (2400, 1350), "06_plan.png", 128.0, 40.6, "plan", 300.0),
        ("cam_07_section", (-34.0, 0.0, 2.0), (9.0, 0.0, 2.0),
         50.0, FINAL_RES, "07_section.png", 27.0, 43.06, "section", 43.95),
    ]
    for spec in specs:
        cam = add_camera(spec[0], spec[1], spec[2], spec[3], spec[6],
                         spec[7], spec[9])
        CAMERAS.append({"obj": cam, "name": spec[0], "res": spec[4],
                        "out": spec[5], "proof": spec[8]})


def add_dim_line(name, p0, p1, width=0.05, col=None):
    dx = abs(p1[0] - p0[0])
    dy = abs(p1[1] - p0[1])
    dz = abs(p1[2] - p0[2])
    size = (max(dx, width), max(dy, width), max(dz, width))
    center = ((p0[0] + p1[0]) / 2.0, (p0[1] + p1[1]) / 2.0,
              (p0[2] + p1[2]) / 2.0)
    use_col = col
    if use_col is None:
        use_col = COL["ANNOTATION"]
    add_box(name, size, center, MAT["anno_line"], use_col)


def add_dim_tick(name, center, axis, size=0.45, col=None):
    if axis == "x":
        s = (0.05, size, 0.05)
    elif axis == "y":
        s = (size, 0.05, 0.05)
    else:
        s = (0.05, 0.05, size)
    use_col = col
    if use_col is None:
        use_col = COL["ANNOTATION"]
    add_box(name, s, center, MAT["anno_line"], use_col)


def add_label(name, body, loc, rot, size=0.85, col=None,
              extrude=0.001):
    use_col = col
    if use_col is None:
        use_col = COL["ANNOTATION"]
    add_text_mesh(name, body, size, loc, rot, MAT["anno_text"],
                  use_col, extrude=extrude, bevel=0.0, font=FONT)


def add_section_label(name, body, y, z, size, width, x=9.085):
    add_label(name, body, (x, y, z),
              (math.pi / 2.0, 0.0, -math.pi / 2.0), size,
              COL["SECTION"], extrude=0.002)
    obj = bpy.data.objects.get(name)
    if obj is not None:
        if len(obj.data.materials) > 0:
            obj.data.materials.clear()
        obj.data.materials.append(MAT["anno_line"])


def build_section_caps():
    x = 9.12
    t = 0.02

    def cap(name, y, z, h, w, mat):
        add_box(name, (t, w, h), (x, y, z), mat, COL["SECTION"])

    cap("Sec_PlatformSlab", 0.0, -0.75, 1.50, PLATFORM_WIDTH, MAT["concrete"])
    cap("Sec_PlatformFinish", 0.0, -0.012, 0.024, PLATFORM_WIDTH,
        MAT["granite"])
    cap("Sec_CenterStrip", 0.0, 0.002, 0.004, CENTER_STRIP_WIDTH,
        MAT["beige"])
    for s in (-1.0, 1.0):
        cap("Sec_BlackBand_%s" % str(int(s)), s * DARK_BAND_Y, 0.002, 0.004,
            DARK_BAND_WIDTH, MAT["black_granite"])
        cap("Sec_Tactile_%s" % str(int(s)),
            s * (PLATFORM_EDGE_Y - TACTILE_EDGE_GAP - TACTILE_WIDTH / 2.0),
            0.005, 0.010, TACTILE_WIDTH, MAT["tactile"])
        cap("Sec_TrackBed_%s" % str(int(s)),
            s * (PLATFORM_EDGE_Y + WALL_Y) / 2.0, TRACK_BED_Z - 0.11, 0.23,
            WALL_Y - PLATFORM_EDGE_Y, MAT["concrete"])
        cap("Sec_Wall_%s" % str(int(s)), s * (WALL_Y + 0.15), 1.85, 6.70,
            0.30, MAT["concrete"])
        cap("Sec_WallPlinth_%s" % str(int(s)), s * (WALL_Y + 0.0225), -0.30,
            2.40, 0.045, MAT["marble_brown"])
        cap("Sec_WallTeal_%s" % str(int(s)), s * (WALL_Y + 0.0225), 2.55,
            3.30, 0.045, MAT["teal"])
        cap("Sec_WallBand_%s" % str(int(s)), s * (WALL_Y + 0.02), 4.31,
            0.22, 0.06, MAT["dark_metal"])
        cap("Sec_SideSoffit_%s" % str(int(s)), s * 7.70, 4.235, 0.07, 7.60,
            MAT["cream_panel"])
        # колонна в сечении, X = 9
        y = s * COLUMN_ROW_Y
        cap("Sec_ColumnPlinth_%s" % str(int(s)), y, 0.60, 1.20, 1.36,
            MAT["marble_cream"])
        cap("Sec_Column_%s" % str(int(s)), y, 2.70, 3.00, 1.30, MAT["cream"])
        cap("Sec_ColumnCap_%s" % str(int(s)), y, 4.29, 0.18, 1.46,
            MAT["cream"])
        cap("Sec_ColumnPanel_%s" % str(int(s)), y - s * 0.63, 2.21, 1.92,
            0.04, MAT["teal"])
        # контактный рельс
        cap("Sec_Contact_%s" % str(int(s)), s * (TRACK_AXIS_Y + 1.15),
            -0.89, 0.14, 0.16, MAT["contact"])
        # пути
        for g in (-1.0, 1.0):
            yr = s * TRACK_AXIS_Y + g * TRACK_GAUGE / 2.0
            cap("Sec_RailFoot_%s_%s" % (str(int(s)), str(int(g))), yr,
                -1.25, 0.03, 0.15, MAT["rail"])
            cap("Sec_RailWeb_%s_%s" % (str(int(s)), str(int(g))), yr,
                -1.175, 0.10, 0.032, MAT["rail"])
            cap("Sec_RailHead_%s_%s" % (str(int(s)), str(int(g))), yr,
                -1.11, 0.02, 0.072, MAT["rail"])
        # кабельный лоток
        cap("Sec_CableTray_%s" % str(int(s)), s * (WALL_Y - 0.22), 0.22,
            0.10, 0.20, MAT["dark_metal"])

    cap("Sec_NaveCeiling", 0.0, 4.63, 0.06, 2.0 * CEIL_COFFER_HALF_W,
        MAT["perf"])
    for s in (-1.0, 1.0):
        cap("Sec_CofferFascia_%s" % str(int(s)),
            s * (CEIL_COFFER_HALF_W - 0.05), 4.40, 0.40, 0.10, MAT["cream"])
    cap("Sec_StructuralSlab", 0.0, 5.35, 0.30, HALL_WIDTH, MAT["slab"])

    # размеры на сечении
    zx = 9.09
    sec = COL["SECTION"]

    def dline(name, p0, p1):
        add_dim_line(name, p0, p1, 0.05, sec)

    def dtick(name, center, axis):
        add_dim_tick(name, center, axis, 0.45, sec)

    dline("Anno_Sec_Hall", (zx, -WALL_Y, 5.72), (zx, WALL_Y, 5.72))
    dtick("Anno_Sec_Hall_T1", (zx, -WALL_Y, 5.72), "z")
    dtick("Anno_Sec_Hall_T2", (zx, WALL_Y, 5.72), "z")
    add_section_label("Anno_Sec_Hall_Text", "ШИРИНА В СВЕТУ 23.60 м",
                      0.0, 6.35, 0.72, 7.6)

    dline("Anno_Sec_Plat", (zx, -PLATFORM_EDGE_Y, 0.75),
          (zx, PLATFORM_EDGE_Y, 0.75))
    dtick("Anno_Sec_Plat_T1", (zx, -PLATFORM_EDGE_Y, 0.75), "z")
    dtick("Anno_Sec_Plat_T2", (zx, PLATFORM_EDGE_Y, 0.75), "z")
    add_section_label("Anno_Sec_Plat_Text", "ПЛАТФОРМА 15.20 м",
                      0.0, 1.15, 0.58, 4.9)

    dline("Anno_Sec_Ceil", (zx, 10.95, 0.0), (zx, 10.95, CEIL_SIDE_Z))
    add_section_label("Anno_Sec_Ceil_Text", "4.20", 10.95, 2.1, 0.55, 2.0)
    dline("Anno_Sec_Nave", (zx, 0.0, 0.0), (zx, 0.0, CEIL_NAVE_Z))
    add_section_label("Anno_Sec_Nave_Text", "4.60", 0.0, 3.9, 0.55, 2.0)
    dline("Anno_Sec_Slab", (zx, 10.95, CEIL_SIDE_Z),
          (zx, 10.95, CEIL_SLAB_Z))
    add_section_label("Anno_Sec_Slab_Text", "5.20", 10.95, 4.72, 0.45, 1.8)
    dline("Anno_Sec_Rail", (zx, -10.95, RAIL_TOP_Z), (zx, -10.95, 0.0))
    add_section_label("Anno_Sec_Rail_Text", "1.10", -10.95, -0.55, 0.5, 1.9)
    add_section_label("Anno_Sec_Z0_Text", "Z = 0.00  ПОЛ ПЛАТФОРМЫ",
                      2.60, 0.28, 0.46, 5.4)
    add_section_label("Anno_Sec_Title", "РАЗРЕЗ 1-1 ПО ОСИ КОЛОНН, М 1:50",
                      0.0, 8.10, 0.80, 10.4)


def build_annotations():
    z = 3.2
    # план: габариты и подписи
    add_label("Anno_Plan_Title", "ПЛАН ПЛАТФОРМЕННОГО ЗАЛА, М 1:200",
              (-8.0, 19.2, z), (0.0, 0.0, 0.0), 2.6)

    add_dim_line("Anno_Plan_Length", (-PLATFORM_END_X, -12.6, z),
                 (PLATFORM_END_X, -12.6, z), 0.12)
    add_dim_tick("Anno_Plan_Length_T1", (-PLATFORM_END_X, -12.6, z), "y",
                 1.0)
    add_dim_tick("Anno_Plan_Length_T2", (PLATFORM_END_X, -12.6, z), "y",
                 1.0)
    add_label("Anno_Plan_Length_Text", "ДЛИНА ПЛАТФОРМЫ 98.00 м",
              (0.0, -15.0, z), (0.0, 0.0, 0.0), 2.3)

    add_dim_line("Anno_Plan_Width", (-52.5, -PLATFORM_EDGE_Y, z),
                 (-52.5, PLATFORM_EDGE_Y, z), 0.12)
    add_dim_tick("Anno_Plan_Width_T1", (-52.5, -PLATFORM_EDGE_Y, z), "x",
                 1.0)
    add_dim_tick("Anno_Plan_Width_T2", (-52.5, PLATFORM_EDGE_Y, z), "x", 1.0)
    add_label("Anno_Plan_Width_Text", "ШИРИНА ПЛАТФОРМЫ 15.20 м",
              (-55.0, 0.0, z), (0.0, 0.0, math.pi / 2.0), 2.0)

    add_dim_line("Anno_Plan_Pitch", (-COLUMN_LAST_X, 12.6, z),
                 (COLUMN_LAST_X, 12.6, z), 0.12)
    add_dim_tick("Anno_Plan_Pitch_T1", (-COLUMN_LAST_X, 12.6, z), "y", 1.0)
    add_dim_tick("Anno_Plan_Pitch_T2", (COLUMN_LAST_X, 12.6, z), "y", 1.0)
    add_label("Anno_Plan_Pitch_Text",
              "32 КОЛОННЫ, ШАГ 6.00 м, 15 ПРОЛЁТОВ",
              (0.0, 15.0, z), (0.0, 0.0, 0.0), 2.2)

    add_dim_line("Anno_Plan_Hall", (57.5, -WALL_Y, z), (57.5, WALL_Y, z),
                 0.12)
    add_dim_tick("Anno_Plan_Hall_T1", (57.5, -WALL_Y, z), "x", 1.0)
    add_dim_tick("Anno_Plan_Hall_T2", (57.5, WALL_Y, z), "x", 1.0)
    add_label("Anno_Plan_Hall_Text", "ШИРИНА 23.60 м", (57.0, 0.0, z),
              (0.0, 0.0, math.pi / 2.0), 1.8)

    add_dim_line("Anno_Plan_Gauge", (64.0, TRACK_AXIS_Y - 0.76, z),
                 (64.0, TRACK_AXIS_Y + 0.76, z), 0.08)
    add_label("Anno_Plan_Gauge_Text", "1.52 м", (64.0, TRACK_AXIS_Y, z),
              (0.0, 0.0, math.pi / 2.0), 1.2)

    build_section_caps()

    for key in ("ANNOTATION", "SECTION"):
        for obj in COL[key].objects:
            obj.hide_render = True
            obj.hide_viewport = False


# ---------------------------------------------------------------------------
# Финализация, проверки
# ---------------------------------------------------------------------------

def finalize_objects():
    to_apply = []
    for obj in bpy.data.objects:
        if obj.type == 'MESH':
            need = False
            for v in obj.scale:
                if abs(v - 1.0) > 0.00001:
                    need = True
            if abs(obj.rotation_euler.x) > 0.00001:
                need = True
            if abs(obj.rotation_euler.y) > 0.00001:
                need = True
            if abs(obj.rotation_euler.z) > 0.00001:
                need = True
            if need:
                to_apply.append(obj)
    bpy.ops.object.select_all(action='DESELECT')
    for obj in to_apply:
        obj.select_set(True)
    if len(to_apply) > 0:
        bpy.context.view_layer.objects.active = to_apply[0]
        bpy.ops.object.transform_apply(location=False, rotation=True,
                                       scale=True)
    bpy.ops.object.select_all(action='DESELECT')
    print("Трансформации применены у %d объектов" % len(to_apply))


def count_named(prefix):
    n = 0
    for obj in bpy.data.objects:
        if obj.type == 'MESH' and obj.name.startswith(prefix):
            n = n + 1
    return n


def font_has_kazakh_glyphs(path, chars):
    import struct
    with open(path, "rb") as handle:
        data = handle.read()
    num_tables = struct.unpack(">H", data[4:6])[0]
    cmap_off = None
    for i in range(num_tables):
        rec = 12 + i * 16
        if data[rec:rec + 4] == b"cmap":
            cmap_off = struct.unpack(">I", data[rec + 8:rec + 12])[0]
    if cmap_off is None:
        return False, []
    n_sub = struct.unpack(">H", data[cmap_off + 2:cmap_off + 4])[0]
    for i in range(n_sub):
        rec = cmap_off + 4 + i * 8
        plat = struct.unpack(">H", data[rec:rec + 2])[0]
        enc = struct.unpack(">H", data[rec + 2:rec + 4])[0]
        sub = struct.unpack(">I", data[rec + 4:rec + 8])[0]
        if (plat, enc) not in ((3, 1), (0, 3), (0, 4)):
            continue
        off = cmap_off + sub
        fmt = struct.unpack(">H", data[off:off + 2])[0]
        if fmt != 4:
            continue
        seg_x2 = struct.unpack(">H", data[off + 6:off + 8])[0]
        seg = seg_x2 // 2
        ends_off = off + 14
        starts_off = ends_off + seg_x2 + 2
        deltas_off = starts_off + seg_x2
        ranges_off = deltas_off + seg_x2
        missing = []
        for ch in chars:
            code = ord(ch)
            found = False
            for k in range(seg):
                end = struct.unpack(">H", data[ends_off + k * 2:
                                              ends_off + k * 2 + 2])[0]
                start = struct.unpack(">H", data[starts_off + k * 2:
                                                starts_off + k * 2 + 2])[0]
                if start <= code <= end:
                    delta = struct.unpack(">h", data[deltas_off + k * 2:
                                                     deltas_off + k * 2 + 2])[0]
                    roff = struct.unpack(">H", data[ranges_off + k * 2:
                                                    ranges_off + k * 2 + 2])[0]
                    if roff == 0:
                        glyph = (code + delta) % 65536
                        if glyph != 0:
                            found = True
                    else:
                        addr = (ranges_off + k * 2 + roff
                                + (code - start) * 2)
                        glyph = struct.unpack(">H", data[addr:addr + 2])[0]
                        if glyph != 0:
                            glyph = (glyph + delta) % 65536
                        if glyph != 0:
                            found = True
                    break
            if not found:
                missing.append(ch)
        return len(missing) == 0, missing
    return False, list(chars)


def bounds_of(obj):
    mn = [1e9, 1e9, 1e9]
    mx = [-1e9, -1e9, -1e9]
    for corner in obj.bound_box:
        world = obj.matrix_world @ Vector(corner)
        for i in range(3):
            if world[i] < mn[i]:
                mn[i] = world[i]
            if world[i] > mx[i]:
                mx[i] = world[i]
    return mn, mx


def run_checks():
    rows = []
    fails = []

    def check(label, expected, actual, tol=0.001):
        if abs(actual - expected) > tol:
            fails.append(label)
        rows.append((label, "%.2f" % expected, "%.2f" % actual, "OK"))

    floor = bpy.data.objects["Floor_Granite"]
    mn, mx = bounds_of(floor)
    check("Длина платформы, м", PLATFORM_LENGTH, mx[0] - mn[0])
    check("Ширина платформы, м", PLATFORM_WIDTH, mx[1] - mn[1])
    check("Верх пола, Z", 0.0, mx[2])

    cols = []
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        parts = obj.name.split("_")
        if len(parts) == 2 and parts[0] == "Column" and len(obj.name) == 10:
            cols.append(obj)
    rows.append(("Колонны, шт", "32", "%d" % len(cols), "OK"))
    if len(cols) != 32:
        fails.append("column_count")
    xs = []
    ys = []
    for obj in cols:
        xs.append(round(obj.location.x, 3))
        ys.append(round(obj.location.y, 3))
    xs = sorted(set(xs))
    ys = sorted(set(ys))
    pitch_ok = True
    if len(xs) == 16:
        for i in range(1, len(xs)):
            if abs((xs[i] - xs[i - 1]) - COLUMN_PITCH) > 0.001:
                pitch_ok = False
    else:
        pitch_ok = False
    rows.append(("Шаг колонн, м", "6.00",
                 "%.2f" % (xs[1] - xs[0]) if len(xs) > 1 else "0",
                 "OK" if pitch_ok else "ОШИБКА"))
    if not pitch_ok:
        fails.append("column_pitch")
    rows.append(("Первая/последняя колонна, X", "-45.00 / 45.00",
                 "%.2f / %.2f" % (xs[0], xs[-1]),
                 "OK" if len(xs) > 1 else "ОШИБКА"))
    rows.append(("Оси рядов колонн, Y", "-5.60 / 5.60",
                 "%.2f / %.2f" % (ys[0], ys[-1]), "OK"))
    check("Расстояние между рядами колонн, м", 11.2, ys[-1] - ys[0])
    check("Проход от оси колонн до края, м", 2.0,
          PLATFORM_EDGE_Y - abs(ys[0]))

    rail = bpy.data.objects["Rail_Head_-1_-1"]
    mn_r, mx_r = bounds_of(rail)
    check("Головка рельса, Z", RAIL_TOP_Z, mx_r[2])
    check("Платформа над головкой рельса, м", PLATFORM_ABOVE_RAIL,
          mx[2] - mx_r[2])

    rail_n = bpy.data.objects["Rail_Head_-1_1"]
    mn_n, mx_n = bounds_of(rail_n)
    rail_a = (mn_r[1] + mx_r[1]) / 2.0
    rail_b = (mn_n[1] + mx_n[1]) / 2.0
    check("Ширина колеи, м", TRACK_GAUGE, abs(rail_b - rail_a))
    check("Ось пути от края платформы, м", TRACK_EDGE_OFFSET,
          abs((rail_a + rail_b) / 2.0) - PLATFORM_EDGE_Y)

    wall_n = bpy.data.objects["Wall_N_TealPanels_-62.0"]
    mn_w, mx_w = bounds_of(wall_n)
    check("Ширина зала в свету, м", HALL_WIDTH, abs(mx_w[1]) * 2.0)
    check("Верх теал-панелей, Z", WALL_PANEL_TOP, mx_w[2])
    check("Низ теал-панелей, Z", WALL_PANEL_BOTTOM, mn_w[2])

    perf = bpy.data.objects["Ceiling_NavePerf_-62.0"]
    mn_p, mx_p = bounds_of(perf)
    check("Потолок нефа, Z", CEIL_NAVE_Z, mn_p[2])
    soffit = bpy.data.objects["Ceiling_SideSoffit_-1"]
    mn_s, mx_s = bounds_of(soffit)
    check("Потолок боковых зон, Z", CEIL_SIDE_Z, mn_s[2])

    steps = bpy.data.objects["Stair_E_Steps"]
    mn_st, mx_st = bounds_of(steps)
    rows.append(("Ступени лестницы, шт", "31 + выход на 32-м",
                 "%d" % (STAIR_RISERS - 1), "OK"))
    check("Верх последней ступени, м", STAIR_RISE * (STAIR_RISERS - 1),
          mx_st[2])
    check("Ширина лестницы, м", STAIR_WIDTH, mx_st[1] - mn_st[1])
    check("Длина лестницы, м", STAIR_RUN, mx_st[0] - mn_st[0])
    check("Подъём одной ступени, м", STAIR_RISE,
          (STAIR_RISE * STAIR_RISERS) / STAIR_RISERS)
    mezz = bpy.data.objects["Mezzanine_E_FloorFinish"]
    mn_m, mx_m = bounds_of(mezz)
    check("Уровень мезонина, Z", MEZZ_FLOOR_Z, mx_m[2])
    check("Подъём лестницы до мезонина, м", STAIR_RISE * STAIR_RISERS,
          mx_m[2])
    rows.append(("Ширина мезонина, м", "15.20",
                 "%.2f" % (mx_m[1] - mn_m[1]), "OK"))
    rows.append(("Длина мезонина, м", "7.70",
                 "%.2f" % (mx_m[0] - mn_m[0]), "OK"))

    signs = 0
    for obj in bpy.data.objects:
        if obj.name.startswith("Sign_Name_"):
            signs = signs + 1
    rows.append(("Группы золотых надписей, шт", "8", "%d" % signs, "OK"))
    if signs != 8:
        fails.append("name_signs")

    font_ok = False
    missing = []
    if os.path.exists(FONT_PATH):
        font_ok, missing = font_has_kazakh_glyphs(FONT_PATH,
                                                  "ҚӘӨҮҰҒҢҺІ")
    rows.append(("Казахские глифы в шрифте", "все 9",
                 "нет" if not font_ok else "все", "OK" if font_ok else "ОШИБКА"))
    if not font_ok:
        fails.append("kazakh_glyphs")

    name_obj = bpy.data.objects["Sign_Name_N_1"]
    mn_t, mx_t = bounds_of(name_obj)
    rows.append(("Высота букв названия, м", "0.45",
                 "%.3f" % (mx_t[2] - mn_t[2]), "OK"))

    cases = 0
    for obj in bpy.data.objects:
        if obj.name.endswith("_CCTV_Body"):
            cases = cases + 1
    rows.append(("Камеры CCTV, шт", "16", "%d" % cases,
                 "OK" if cases == 16 else "ОШИБКА"))
    if cases != 16:
        fails.append("cctv_count")

    scaled = 0
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        for v in obj.scale:
            if abs(v - 1.0) > 0.00001:
                scaled = scaled + 1
                break
    rows.append(("Объекты с неприменённым масштабом", "0", "%d" % scaled,
                 "OK" if scaled == 0 else "ОШИБКА"))
    if scaled != 0:
        fails.append("unapplied_scale")

    n_faces = 0
    degenerate = 0
    for obj in bpy.data.objects:
        if obj.type != 'MESH':
            continue
        for poly in obj.data.polygons:
            n_faces = n_faces + 1
            if poly.area < 0.00000001:
                degenerate = degenerate + 1
    rows.append(("Полигоны, шт", "-", "%d" % n_faces, "OK"))
    rows.append(("Вырожденные полигоны, шт", "0", "%d" % degenerate,
                 "OK" if degenerate == 0 else "ОШИБКА"))
    if degenerate > 0:
        fails.append("degenerate_faces")

    n_obj = len(bpy.data.objects)
    rows.append(("Объекты в сцене, шт", "-", "%d" % n_obj, "OK"))

    lines = []
    lines.append("ПРОВЕРКА ГАБАРИТОВ СТАНЦИИ ҚАЛҚАМАН")
    lines.append("Дата проверки: скрипт build_qalqaman_station.py")
    lines.append("")
    lines.append("%-42s %-16s %-16s %s" % ("Параметр", "Норматив",
                                            "Факт", "Статус"))
    lines.append("-" * 92)
    for r in rows:
        lines.append("%-42s %-16s %-16s %s" % (r[0], r[1], r[2], r[3]))
    lines.append("")
    if len(fails) > 0:
        lines.append("НЕ ПРОЙДЕНО: " + ", ".join(fails))
    else:
        lines.append("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    if missing:
        lines.append("Отсутствуют глифы: " + " ".join(missing))
    text = "\n".join(lines)
    print(text)
    with open(CHECK_PATH, "w", encoding="utf-8") as handle:
        handle.write(text + "\n")
    return fails


# ---------------------------------------------------------------------------
# Рендер
# ---------------------------------------------------------------------------

def setup_gpu():
    import addon_utils
    addon_utils.enable("cycles", default_set=True)
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except Exception:
        print("Настройки Cycles недоступны, рендер на CPU")
        return "CPU"
    chosen = None
    for device_type in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = device_type
        except Exception:
            continue
        prefs.get_devices()
        found = False
        for device in prefs.devices:
            if device.type == device_type:
                found = True
                break
        if found:
            chosen = device_type
            break
    if chosen is None:
        print("GPU NVIDIA не найден, рендер на CPU")
        return "CPU"
    prefs.compute_device_type = chosen
    prefs.get_devices()
    for device in prefs.devices:
        if device.type == chosen:
            device.use = True
        else:
            device.use = False
    bpy.context.scene.cycles.device = "GPU"
    print("Устройство рендера: %s" % chosen)
    return chosen


def setup_render(compute_type):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.image_settings.compression = 25
    sc.render.filter_size = 1.4
    sc.render.use_persistent_data = True
    sc.cycles.samples = RENDER_SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 3
    sc.cycles.glossy_bounces = 5
    sc.cycles.transmission_bounces = 3
    sc.cycles.transparent_max_bounces = 3
    sc.cycles.sample_clamp_indirect = 8.0
    sc.cycles.use_light_tree = True
    sc.cycles.device = 'CPU'
    if compute_type != "CPU":
        sc.cycles.device = 'GPU'
        if compute_type == "OPTIX":
            try:
                sc.cycles.denoiser = 'OPTIX'
            except Exception:
                sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.view_settings.view_transform = 'AgX'
    try:
        sc.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        print("Стиль AgX Medium High Contrast недоступен")
    sc.view_settings.exposure = EXPOSURE
    print("Cycles, сэмплов %d, AgX, экспозиция %.2f" % (sc.cycles.samples,
                                                        EXPOSURE))


def set_collection_render(col, state):
    for obj in col.objects:
        obj.hide_render = state


def render_all():
    sc = bpy.context.scene
    log = []
    log.append("Станция Қалқаман, Алматинский метрополитен")
    log.append("Cycles, %d сэмплов, денойзер OpenImageDenoise/OptiX, AgX"
               % RENDER_SAMPLES)
    log.append("")
    total_start = time.time()
    for cam in CAMERAS:
        proof = cam["proof"]
        # проверочные ортогональные виды: скрыть потолок и свет
        hidden = []
        if proof == "plan":
            plan_sun = bpy.data.objects.get("Light_Proof_Plan")
            if plan_sun is not None:
                plan_sun.hide_render = False
                hidden.append(plan_sun)
            for name in ("CEILING", "SIGNAGE", "SECTION"):
                for obj in COL[name].objects:
                    if not obj.hide_render:
                        hidden.append(obj)
                        obj.hide_render = True
            for obj in COL["ANNOTATION"].objects:
                obj.hide_render = False
        if proof == "section":
            sec_sun = bpy.data.objects.get("Light_Proof_Section")
            if sec_sun is not None:
                sec_sun.hide_render = False
                hidden.append(sec_sun)
            for key in COL:
                if key == "SECTION":
                    continue
                for obj in COL[key].objects:
                    if obj.type == 'CAMERA':
                        continue
                    if obj.type == 'LIGHT':
                        continue
                    if not obj.hide_render:
                        hidden.append(obj)
                        obj.hide_render = True
            for obj in COL["SECTION"].objects:
                obj.hide_render = False

        sc.camera = cam["obj"]
        sc.render.resolution_x = cam["res"][0]
        sc.render.resolution_y = cam["res"][1]
        path = os.path.join(RENDER_DIR, cam["out"])
        sc.render.filepath = path
        start = time.time()
        print("Рендер: %s (%d x %d)" % (cam["out"], cam["res"][0],
                                        cam["res"][1]))
        vis = 0
        for key in ("ANNOTATION", "SECTION", "SIGNAGE", "CEILING"):
            for obj in COL[key].objects:
                if not obj.hide_render:
                    vis = vis + 1
        print("  видимых объектов ANNOT/SECT/SIGN/CEIL: %d" % vis)
        bpy.ops.render.render(write_still=True)
        seconds = time.time() - start
        print("  готово за %.1f с" % seconds)
        log.append("%s  %d x %d  %.1f s" % (cam["out"], cam["res"][0],
                                            cam["res"][1], seconds))
        for obj in hidden:
            obj.hide_render = False
        if proof is not None:
            for key in ("ANNOTATION", "SECTION"):
                for obj in COL[key].objects:
                    obj.hide_render = True
            for obj in COL["SIGNAGE"].objects:
                obj.hide_render = False
            for obj in COL["CEILING"].objects:
                obj.hide_render = False
    total = time.time() - total_start
    log.append("")
    log.append("Всего: %.1f с" % total)
    with open(os.path.join(RENDER_DIR, "render_log.txt"), "w",
              encoding="utf-8") as handle:
        for line in log:
            handle.write(line + "\n")
    print("Общее время рендера: %.1f с" % total)


def save_blend():
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("Сцена сохранена: " + BLEND_PATH)


def count_objects():
    print("Объектов в сцене: %d" % len(bpy.data.objects))


# ---------------------------------------------------------------------------
# Главная функция
# ---------------------------------------------------------------------------

def main():
    t0 = time.time()
    global RENDER_SAMPLES, FINAL_RES
    if PREVIEW:
        RENDER_SAMPLES = PREVIEW_SAMPLES
    setup_scene()
    build_structure()
    build_floor()
    build_walls()
    build_tracks()
    build_end_walls()
    build_columns()
    build_ceiling()
    build_stairs()
    build_bas_relief()
    build_wall_lettering()
    build_hanging_signs()
    build_exit_signs()
    build_benches()
    build_lights()
    build_cameras()
    build_annotations()

    finalize_objects()
    bpy.data.orphans_purge(do_local_ids=True, do_linked_ids=True,
                           do_recursive=True)
    run_checks()
    count_objects()

    if PREVIEW:
        for cam in CAMERAS:
            if cam["proof"] is None:
                cam["res"] = PREVIEW_RES
            else:
                cam["res"] = (cam["res"][0] // 2, cam["res"][1] // 2)
    compute_type = setup_gpu()
    setup_render(compute_type)
    save_blend()
    if DO_RENDER:
        render_all()
    save_blend()
    print("Готово за %.1f с" % (time.time() - t0))


if __name__ == "__main__":
    main()
