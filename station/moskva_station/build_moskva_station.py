# -*- coding: utf-8 -*-
# Станция "Москва" Алматинского метрополитена.
# Параметрическая модель для Blender 5.3.
# Запуск: blender --background --python build_moskva_station.py
# Все размеры в метрах. Ось X - поперек зала, Y - вдоль, Z - вверх.
# Пол платформы находится на Z = 0.

import bpy
import bmesh
import math
import os
import sys
import random
import numpy as np
from mathutils import Vector

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
RENDER_DIR = os.path.join(BASE_DIR, "renders")
BLEND_PATH = os.path.join(BASE_DIR, "moskva_station.blend")

CONFIG = {
    "platform_length": 110.3,
    "platform_width": 15.2,
    "stair_rise": 4.0,
    "stair_steps": 27,
    "stair_tread": 0.35,
    "stair_width": 9.0,
    "stair_run": 9.1,
    "landing_depth": 7.0,
    "landing_z": 4.0,
    "hall_height": 6.6,
    "column_x": 6.6,
    "column_count_per_row": 18,
    "column_pitch": 6.0,
    "column_size_x": 0.90,
    "column_size_y": 0.60,
    "column_first_y": -51.0,
    "track_axis_x": 9.3,
    "gauge": 1.520,
    "rail_head_z": -1.10,
    "track_wall_x": 11.4,
    "track_bed_z": -1.46,
    "gallery_floor_z": 4.0,
    "gallery_slab_bottom_z": 3.5,
    "gallery_front_x": 7.4,
    "gallery_back_x": 11.4,
    "fascia_bottom_z": 2.9,
    "track_wall_red_top_z": 2.5,
    "track_wall_white_top_z": 3.5,
    "merlon_width": 0.9,
    "merlon_height": 0.75,
    "merlon_pitch": 1.5,
    "merlon_notch": 0.25,
    "ceiling_z": 6.6,
    "mirror_band_half": 1.5,
    "mirror_recess": 0.15,
    "ceiling_light_pitch": 3.0,
    "ceiling_light_count": 36,
    "tactile_x_inner": 7.0,
    "tactile_x_outer": 7.6,
    "tactile_bump_pitch": 0.3,
    "gallery_photo_count": 5,
    "gallery_photo_width": 3.2,
    "gallery_photo_height": 1.5,
    "gallery_photo_bottom": 4.9,
    "railing_height": 1.10,
    "railing_post_pitch": 1.5,
}

PLATFORM_LENGTH = CONFIG["platform_length"]
PLATFORM_WIDTH = CONFIG["platform_width"]
HALF_LENGTH = PLATFORM_LENGTH * 0.5
HALF_WIDTH = PLATFORM_WIDTH * 0.5
RISER = CONFIG["stair_rise"] / CONFIG["stair_steps"]
STAIR_RUN = (CONFIG["stair_steps"] - 1) * CONFIG["stair_tread"]
STAIR_TOP_Y = HALF_LENGTH + STAIR_RUN
LANDING_END_Y = STAIR_TOP_Y + CONFIG["landing_depth"]
TRACK_LENGTH_HALF = HALF_LENGTH + 8.0
TRACK_BED_HALF = STAIR_TOP_Y

MAT = {}
COLL = {}


# ---------------------------------------------------------------------------
# Вспомогательные функции
# ---------------------------------------------------------------------------

def srgb_to_linear(c):
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(value, alpha=1.0):
    value = value.lstrip("#")
    r = int(value[0:2], 16) / 255.0
    g = int(value[2:4], 16) / 255.0
    b = int(value[4:6], 16) / 255.0
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), alpha)


def hex_lin(value):
    c = hex_rgba(value)
    return (c[0], c[1], c[2])


def set_input(node, name, value):
    if name in node.inputs:
        node.inputs[name].default_value = value


def make_collection(name, parent=None):
    c = bpy.data.collections.new(name)
    if parent is None:
        bpy.context.scene.collection.children.link(c)
    else:
        parent.children.link(c)
    COLL[name] = c
    return c


def recalc_normals(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


class MeshBuilder:
    def __init__(self):
        self.verts = []
        self.faces = []
        self.mats = []

    def add_box(self, x0, x1, y0, y1, z0, z1, mat_index=0):
        base = len(self.verts)
        self.verts.extend([
            (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
            (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
        ])
        self.faces.extend([
            (base + 0, base + 3, base + 2, base + 1),
            (base + 4, base + 5, base + 6, base + 7),
            (base + 0, base + 1, base + 5, base + 4),
            (base + 1, base + 2, base + 6, base + 5),
            (base + 2, base + 3, base + 7, base + 6),
            (base + 3, base + 0, base + 4, base + 7),
        ])
        for _ in range(6):
            self.mats.append(mat_index)

    def add_prism_yz(self, outline, x0, x1, mat_index=0):
        n = len(outline)
        base = len(self.verts)
        for x in (x0, x1):
            for (y, z) in outline:
                self.verts.append((x, y, z))
        self.faces.append(tuple(base + i for i in range(n - 1, -1, -1)))
        self.faces.append(tuple(base + n + i for i in range(n)))
        self.mats.append(mat_index)
        self.mats.append(mat_index)
        for i in range(n):
            j = (i + 1) % n
            self.faces.append((base + i, base + j, base + n + j, base + n + i))
            self.mats.append(mat_index)

    def add_frustum_z(self, cx, cy, z0, z1, r0, r1, segments, mat_index=0):
        base = len(self.verts)
        for z, r in ((z0, r0), (z1, r1)):
            for i in range(segments):
                a = 2.0 * math.pi * i / segments
                self.verts.append((cx + r * math.cos(a), cy + r * math.sin(a), z))
        for i in range(segments):
            j = (i + 1) % segments
            self.faces.append((base + i, base + j, base + segments + j, base + segments + i))
            self.mats.append(mat_index)
        self.faces.append(tuple(base + i for i in range(segments)))
        self.mats.append(mat_index)
        self.faces.append(tuple(base + segments + i for i in range(segments)))
        self.mats.append(mat_index)

    def build(self, name, materials, collection, smooth=False):
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(self.verts, [], self.faces)
        mesh.validate(verbose=False)
        for mat in materials:
            mesh.materials.append(mat)
        for i, poly in enumerate(mesh.polygons):
            poly.material_index = self.mats[i]
            poly.use_smooth = smooth
        mesh.update()
        recalc_normals(mesh)
        obj = bpy.data.objects.new(name, mesh)
        collection.objects.link(obj)
        return obj


def add_box(name, x0, x1, y0, y1, z0, z1, mat, collection, bevel=0.0):
    if x0 > x1:
        x0, x1 = x1, x0
    if y0 > y1:
        y0, y1 = y1, y0
    if z0 > z1:
        z0, z1 = z1, z0
    mb = MeshBuilder()
    mb.add_box(x0, x1, y0, y1, z0, z1, 0)
    obj = mb.build(name, [mat], collection)
    if bevel > 0.0:
        apply_bevel(obj, bevel, 2)
    return obj


def apply_bevel(obj, width, segments):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(30.0)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.select_set(False)


def make_tube(name, p1, p2, radius, mat, collection, segments=12):
    a = Vector(p1)
    b = Vector(p2)
    axis = b - a
    length = axis.length
    if length < 1e-6:
        return None
    axis.normalize()
    if abs(axis.z) < 0.9:
        helper = Vector((0.0, 0.0, 1.0))
    else:
        helper = Vector((1.0, 0.0, 0.0))
    side = axis.cross(helper).normalized()
    up = side.cross(axis).normalized()
    verts = []
    faces = []
    for i in range(segments):
        ang = 2.0 * math.pi * i / segments
        off = side * (math.cos(ang) * radius) + up * (math.sin(ang) * radius)
        verts.append(tuple(a + off))
        verts.append(tuple(b + off))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((2 * i, 2 * j, 2 * j + 1, 2 * i + 1))
    faces.append(tuple(range(0, 2 * segments, 2)))
    faces.append(tuple(range(1, 2 * segments, 2)))
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate(verbose=False)
    mesh.materials.append(mat)
    for poly in mesh.polygons:
        poly.use_smooth = True
    mesh.update()
    recalc_normals(mesh)
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def duplicate_linked(src, name, location, rotation=(0.0, 0.0, 0.0), collection=None):
    obj = src.copy()
    obj.data = src.data
    obj.name = name
    if collection is None:
        collection = src.users_collection[0]
    collection.objects.link(obj)
    obj.location = location
    obj.rotation_euler = rotation
    return obj


def make_cylinder_template(name, radius, depth, mat, collection, segments=16):
    bpy.ops.mesh.primitive_cylinder_add(
        vertices=segments, radius=radius, depth=depth,
        end_fill_type="NGON", location=(0.0, 0.0, 0.0)
    )
    obj = bpy.context.object
    obj.name = name
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    collection.objects.link(obj)
    obj.data.materials.append(mat)
    for poly in obj.data.polygons:
        poly.use_smooth = True
    return obj


# ---------------------------------------------------------------------------
# Материалы
# ---------------------------------------------------------------------------

def make_simple_material(name, color_hex, roughness=0.5, metallic=0.0,
                         coat=0.0, emission_hex=None, emission_strength=0.0,
                         noise_scale=0.0, bump_strength=0.0, anisotropy=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    set_input(bsdf, "Base Color", hex_rgba(color_hex))
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Coat Weight", coat)
    set_input(bsdf, "Coat Roughness", 0.08)
    set_input(bsdf, "Anisotropic", anisotropy)
    if emission_hex is not None:
        set_input(bsdf, "Emission Color", hex_rgba(emission_hex))
        set_input(bsdf, "Emission Strength", emission_strength)
    if noise_scale > 0.0:
        tex = nodes.new("ShaderNodeTexCoord")
        noise = nodes.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = noise_scale
        noise.inputs["Detail"].default_value = 8.0
        noise.inputs["Roughness"].default_value = 0.6
        bump = nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = bump_strength
        bump.inputs["Distance"].default_value = 0.004
        links.new(tex.outputs["Object"], noise.inputs["Vector"])
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_stone_material(name, base_hex, alt_hex, joint_hex, roughness=0.12,
                        brick=0.6, bump_strength=0.2):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Specular IOR Level", 0.65)

    tex = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0 / brick, 1.0 / brick, 1.0 / brick)
    brick_node = nodes.new("ShaderNodeTexBrick")
    brick_node.inputs["Color1"].default_value = hex_rgba(base_hex)
    brick_node.inputs["Color2"].default_value = hex_rgba(alt_hex)
    brick_node.inputs["Mortar"].default_value = hex_rgba(joint_hex)
    brick_node.inputs["Scale"].default_value = 1.0
    brick_node.inputs["Mortar Size"].default_value = 0.005
    brick_node.inputs["Mortar Smooth"].default_value = 0.0
    brick_node.inputs["Bias"].default_value = 0.0
    brick_node.inputs["Brick Width"].default_value = 1.0
    brick_node.inputs["Row Height"].default_value = 1.0

    noise = nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 7.0
    noise.inputs["Detail"].default_value = 12.0
    noise.inputs["Roughness"].default_value = 0.62

    ramp = nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.28
    ramp.color_ramp.elements[0].color = hex_rgba(base_hex)
    ramp.color_ramp.elements[1].position = 0.72
    ramp.color_ramp.elements[1].color = hex_rgba(alt_hex)

    mix = nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 0.18

    bump1 = nodes.new("ShaderNodeBump")
    bump1.inputs["Strength"].default_value = bump_strength
    bump1.inputs["Distance"].default_value = 0.002
    bump2 = nodes.new("ShaderNodeBump")
    bump2.inputs["Strength"].default_value = 0.08
    bump2.inputs["Distance"].default_value = 0.001

    links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], brick_node.inputs["Vector"])
    links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    links.new(brick_node.outputs["Color"], mix.inputs["Color1"])
    links.new(ramp.outputs["Color"], mix.inputs["Color2"])
    links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(brick_node.outputs["Fac"], bump1.inputs["Height"])
    links.new(noise.outputs["Fac"], bump2.inputs["Height"])
    links.new(bump1.outputs["Normal"], bump2.inputs["Normal"])
    links.new(bump2.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_panel_material(name, base_hex, alt_hex, joint_hex, metallic=0.55,
                        roughness=0.32, brick=1.0, bump_strength=0.02):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    set_input(bsdf, "Metallic", metallic)
    set_input(bsdf, "Roughness", roughness)
    set_input(bsdf, "Anisotropic", 0.25)

    tex = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (1.0 / brick, 1.0 / brick, 1.0 / brick)
    brick_node = nodes.new("ShaderNodeTexBrick")
    brick_node.inputs["Color1"].default_value = hex_rgba(base_hex)
    brick_node.inputs["Color2"].default_value = hex_rgba(alt_hex)
    brick_node.inputs["Mortar"].default_value = hex_rgba(joint_hex)
    brick_node.inputs["Scale"].default_value = 1.0
    brick_node.inputs["Mortar Size"].default_value = 0.006
    brick_node.inputs["Mortar Smooth"].default_value = 0.0
    brick_node.inputs["Bias"].default_value = 0.0
    brick_node.inputs["Brick Width"].default_value = 1.0
    brick_node.inputs["Row Height"].default_value = 1.0

    bump = nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.001

    links.new(tex.outputs["Object"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], brick_node.inputs["Vector"])
    links.new(brick_node.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(brick_node.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def make_photo_material(name, image):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    bsdf = nodes.get("Principled BSDF")
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.extension = "EXTEND"
    tex.interpolation = "Linear"
    links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    set_input(bsdf, "Emission Strength", 1.0)
    set_input(bsdf, "Roughness", 0.50)
    set_input(bsdf, "Specular IOR Level", 0.25)
    return mat


def build_materials():
    MAT["red"] = make_simple_material("Red glossy panel", "#D8261C", 0.20, coat=0.3)
    MAT["red_dark"] = make_simple_material("Red wall deep", "#B51E15", 0.28, coat=0.15)
    MAT["black"] = make_simple_material("Black stone", "#111111", 0.40)
    MAT["base"] = make_simple_material("Column base dark gray", "#3E3E42", 0.40, 0.2)
    MAT["capital"] = make_simple_material("Column capital gray", "#7C7C80", 0.35, 0.3)
    MAT["cap_ring"] = make_simple_material("Capital light cap", "#B4B4B0", 0.30, 0.5)
    MAT["champagne"] = make_simple_material("Champagne strip", "#E0D4B4", 0.24, 1.0)
    MAT["steel"] = make_simple_material("Brushed stainless", "#C8C8C8", 0.30, 1.0,
                                        noise_scale=180.0, bump_strength=0.06, anisotropy=0.5)
    MAT["steel_polished"] = make_simple_material("Polished steel", "#D6D6D2", 0.12, 1.0)
    MAT["steel_railing"] = make_simple_material("Brushed railing steel", "#A8A8A8", 0.28, 1.0,
                                                noise_scale=220.0, bump_strength=0.05)
    MAT["handrail"] = make_simple_material("Gallery handrail dark", "#3A2A20", 0.35, 0.0, 0.2)
    MAT["stone_central"] = make_simple_material("Polished brown stone", "#8A6A4A", 0.12,
                                                noise_scale=6.0, bump_strength=0.02)
    MAT["granite_cream"] = make_stone_material("Granite cream platform", "#D6CBB6", "#C6BBA6",
                                               "#A89A82", 0.16, brick=1.2)
    MAT["granite_light"] = make_stone_material("Granite light gray", "#D9D6D0", "#C7C3BC",
                                               "#4A4844", 0.16)
    MAT["granite_beige"] = make_stone_material("Granite beige landing", "#C9B18A", "#B79F78",
                                               "#4A3A28", 0.18)
    MAT["inlay_dark"] = make_simple_material("Inlay dark brown", "#6B4428", 0.10)
    MAT["inlay_light"] = make_simple_material("Inlay light border", "#D9D6D0", 0.10)
    MAT["yellow"] = make_simple_material("Tactile yellow", "#F2C200", 0.50)
    MAT["cream"] = make_simple_material("Cream wall", "#E9DFA8", 0.62)
    MAT["cream_joint"] = make_simple_material("Cream joint", "#C9BF88", 0.62)
    MAT["white"] = make_simple_material("White wall", "#EFEFEA", 0.70)
    MAT["white_panel"] = make_simple_material("White panel", "#D8D8D2", 0.55)
    MAT["ceiling_panel"] = make_panel_material("Brushed ceiling panel", "#C6C3BD", "#BDBAB4",
                                               "#8A8782", metallic=0.55, roughness=0.30,
                                               brick=1.0, bump_strength=0.02)
    MAT["navy"] = make_simple_material("Navy insert", "#1B2A55", 0.50)
    MAT["mirror"] = make_simple_material("Mirror bronze ceiling", "#E0D8CC", 0.035, 1.0)
    MAT["frame_dark"] = make_simple_material("Dark ceiling frame", "#3A3A3C", 0.42, 0.2)
    MAT["concrete"] = make_simple_material("Light concrete", "#B8B6B0", 0.72,
                                           noise_scale=25.0, bump_strength=0.08)
    MAT["concrete_dark"] = make_simple_material("Dark concrete", "#5A5A5A", 0.78,
                                                noise_scale=35.0, bump_strength=0.12)
    MAT["concrete_track"] = make_simple_material("Track bed concrete", "#8E8C88", 0.82,
                                                 noise_scale=20.0, bump_strength=0.10)
    MAT["sleeper"] = make_simple_material("Sleeper concrete", "#7A7772", 0.80,
                                          noise_scale=30.0, bump_strength=0.08)
    MAT["rail"] = make_simple_material("Rail steel", "#4A4A4A", 0.38, 0.8)
    MAT["rail_head"] = make_simple_material("Rail head polished", "#9A9A96", 0.16, 1.0)
    MAT["contact"] = make_simple_material("Contact rail copper", "#B06A2A", 0.35, 0.8)
    MAT["contact_cover"] = make_simple_material("Contact rail cover", "#E0A800", 0.42)
    MAT["insulator"] = make_simple_material("Insulator dark", "#2A2A2A", 0.55)
    MAT["tunnel"] = make_simple_material("Tunnel dark", "#050505", 1.0)
    MAT["door"] = make_simple_material("Door dark brown", "#3A2418", 0.48, coat=0.15)
    MAT["door_frame"] = make_simple_material("Door frame dark", "#21160F", 0.45, 0.2)
    MAT["info_black"] = make_simple_material("Info display black", "#080808", 0.35)
    MAT["info_frame"] = make_simple_material("Info display frame", "#3A3A3A", 0.35, 0.5)
    MAT["plaque"] = make_simple_material("Information plaque white", "#F3F1E8", 0.45)
    MAT["emission_warm"] = make_simple_material("Warm LED", "#FFF0D8", 0.40,
                                                emission_hex="#FFF4E4", emission_strength=5.5)
    MAT["emission_cool"] = make_simple_material("Cool LED", "#EAF2FF", 0.40,
                                                 emission_hex="#F0F6FF", emission_strength=5.0)
    MAT["emission_strip"] = make_simple_material("LED strip", "#FFE2B0", 0.40,
                                                  emission_hex="#FFE8C4", emission_strength=7.0)
    MAT["frame_photo"] = make_simple_material("Photo frame bronze", "#5C4A32", 0.32, 0.6)


# ---------------------------------------------------------------------------
# Процедурные изображения для фотопанелей
# ---------------------------------------------------------------------------

def draw_rect(buf, x0, x1, y0, y1, color):
    h, w, _ = buf.shape
    ix0 = max(0, int(x0 * w))
    ix1 = min(w, int(x1 * w))
    iy0 = max(0, int(y0 * h))
    iy1 = min(h, int(y1 * h))
    if ix1 > ix0 and iy1 > iy0:
        buf[iy0:iy1, ix0:ix1, :] = color


def draw_ellipse(buf, cx, cy, rx, ry, color):
    h, w, _ = buf.shape
    x0 = max(0, int((cx - rx) * w))
    x1 = min(w, int((cx + rx) * w))
    y0 = max(0, int((cy - ry) * h))
    y1 = min(h, int((cy + ry) * h))
    if x1 <= x0 or y1 <= y0:
        return
    X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
    nx = (X + 0.5) / w
    ny = (Y + 0.5) / h
    mask = ((nx - cx) / rx) ** 2 + ((ny - cy) / ry) ** 2 <= 1.0
    sub = buf[y0:y1, x0:x1, :]
    sub[mask] = color


def draw_triangle(buf, p1, p2, p3, color):
    h, w, _ = buf.shape
    xs = [p1[0], p2[0], p3[0]]
    ys = [p1[1], p2[1], p3[1]]
    x0 = max(0, int(min(xs) * w))
    x1 = min(w, int(max(xs) * w) + 1)
    y0 = max(0, int(min(ys) * h))
    y1 = min(h, int(max(ys) * h) + 1)
    if x1 <= x0 or y1 <= y0:
        return
    X, Y = np.meshgrid((np.arange(x0, x1) + 0.5) / w, (np.arange(y0, y1) + 0.5) / h)
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    e0 = (X - ax) * (by - ay) - (Y - ay) * (bx - ax)
    e1 = (X - bx) * (cy - by) - (Y - by) * (cx - bx)
    e2 = (X - cx) * (ay - cy) - (Y - cy) * (ax - cx)
    mask = ((e0 >= 0) & (e1 >= 0) & (e2 >= 0)) | ((e0 <= 0) & (e1 <= 0) & (e2 <= 0))
    sub = buf[y0:y1, x0:x1, :]
    sub[mask] = color


def draw_line(buf, p1, p2, width, color):
    h, w, _ = buf.shape
    x0 = min(p1[0], p2[0])
    x1 = max(p1[0], p2[0])
    y0 = min(p1[1], p2[1])
    y1 = max(p1[1], p2[1])
    ix0 = max(0, int((x0 - width) * w))
    ix1 = min(w, int((x1 + width) * w) + 1)
    iy0 = max(0, int((y0 - width) * h))
    iy1 = min(h, int((y1 + width) * h) + 1)
    if ix1 <= ix0 or iy1 <= iy0:
        return
    X, Y = np.meshgrid((np.arange(ix0, ix1) + 0.5) / w, (np.arange(iy0, iy1) + 0.5) / h)
    dx = p2[0] - p1[0]
    dy = p2[1] - p1[1]
    denom = dx * dx + dy * dy
    if denom < 1e-9:
        return
    t = ((X - p1[0]) * dx + (Y - p1[1]) * dy) / denom
    t = np.clip(t, 0.0, 1.0)
    px = p1[0] + t * dx
    py = p1[1] + t * dy
    dist = np.sqrt((X - px) ** 2 + (Y - py) ** 2)
    mask = dist <= width
    sub = buf[iy0:iy1, ix0:ix1, :]
    sub[mask] = color


def add_sky(buf, top_color, horizon_color, glow_color):
    h, w, _ = buf.shape
    for row in range(h):
        t = row / (h - 1)
        if t < 0.62:
            f = t / 0.62
            color = (
                horizon_color[0] * (1.0 - f) + top_color[0] * f,
                horizon_color[1] * (1.0 - f) + top_color[1] * f,
                horizon_color[2] * (1.0 - f) + top_color[2] * f,
            )
        else:
            color = top_color
        buf[row, :, :] = color
    draw_ellipse(buf, 0.78, 0.28, 0.12, 0.10, glow_color)


def add_stars(buf, count, seed):
    rng = random.Random(seed)
    h, w, _ = buf.shape
    for _ in range(count):
        x = rng.randint(0, w - 1)
        y = rng.randint(int(h * 0.55), h - 1)
        buf[y, x, :] = (0.95, 0.95, 1.0)


def add_distant_skyline(buf, seed, color):
    rng = random.Random(seed)
    for _ in range(46):
        x = rng.random() * 0.98
        w = 0.008 + rng.random() * 0.035
        h = 0.015 + rng.random() * 0.09
        draw_rect(buf, x, x + w, 0.21, 0.21 + h, color)


def make_city_image(index, width=1024, height=512):
    w = width
    h = height
    buf = np.zeros((h, w, 3), dtype=np.float32)
    sky_top = (0.010, 0.025, 0.075)
    sky_horizon = (0.22, 0.34, 0.58)
    glow = (0.90, 0.55, 0.25)
    add_sky(buf, sky_top, sky_horizon, glow)
    add_stars(buf, 55, 100 + index)
    add_distant_skyline(buf, 200 + index, (0.12, 0.14, 0.20))
    ground = (0.055, 0.050, 0.048)
    draw_rect(buf, 0.0, 1.0, 0.0, 0.22, ground)

    red = (0.42, 0.055, 0.045)
    cream = (0.82, 0.78, 0.66)
    gold = (0.85, 0.62, 0.20)
    green = (0.10, 0.32, 0.18)
    blue = (0.12, 0.28, 0.52)
    brick = (0.32, 0.10, 0.07)
    stone = (0.68, 0.62, 0.50)
    dark_window = (0.055, 0.070, 0.11)

    if index == 0:
        draw_rect(buf, 0.02, 0.98, 0.16, 0.30, red)
        for i in range(38):
            x = 0.02 + i * 0.0255
            draw_rect(buf, x, x + 0.016, 0.30, 0.345, cream)
            draw_triangle(buf, (x, 0.345), (x + 0.008, 0.33), (x + 0.016, 0.345), ground)
        for tx in (0.14, 0.40, 0.72, 0.88):
            draw_rect(buf, tx - 0.045, tx + 0.045, 0.24, 0.50, cream)
            draw_rect(buf, tx - 0.030, tx + 0.030, 0.50, 0.62, cream)
            draw_triangle(buf, (tx - 0.055, 0.62), (tx, 0.78), (tx + 0.055, 0.62), red)
            draw_line(buf, (tx, 0.78), (tx, 0.90), 0.004, gold)
            draw_ellipse(buf, tx, 0.80, 0.015, 0.012, gold)
            draw_rect(buf, tx - 0.012, tx + 0.012, 0.42, 0.47, dark_window)
        bx = 0.55
        draw_rect(buf, bx - 0.07, bx + 0.07, 0.20, 0.44, brick)
        draw_triangle(buf, (bx - 0.08, 0.44), (bx, 0.62), (bx + 0.08, 0.44), red)
        dome_colors = [gold, green, blue, red, gold, green, blue]
        for i, col in enumerate(dome_colors):
            dx = bx - 0.14 + i * 0.047
            dz = 0.45 + (0.02 if i % 2 == 0 else 0.0)
            draw_rect(buf, dx - 0.018, dx + 0.018, dz - 0.10, dz, brick)
            draw_ellipse(buf, dx, dz + 0.01, 0.030, 0.055, col)
            draw_triangle(buf, (dx - 0.030, dz + 0.05), (dx, dz + 0.12), (dx + 0.030, dz + 0.05), col)
            draw_line(buf, (dx, dz + 0.12), (dx, dz + 0.16), 0.003, gold)
        draw_rect(buf, 0.0, 1.0, 0.0, 0.16, (0.035, 0.035, 0.032))
    elif index == 1:
        cx = 0.50
        draw_rect(buf, cx - 0.10, cx + 0.10, 0.18, 0.70, stone)
        draw_rect(buf, cx - 0.055, cx + 0.055, 0.70, 0.80, stone)
        draw_triangle(buf, (cx - 0.065, 0.80), (cx, 0.92), (cx + 0.065, 0.80), stone)
        draw_line(buf, (cx, 0.92), (cx, 1.02), 0.004, gold)
        draw_ellipse(buf, cx, 0.94, 0.018, 0.015, gold)
        for i in range(9):
            yy = 0.22 + i * 0.052
            draw_rect(buf, cx - 0.085, cx + 0.085, yy, yy + 0.018, dark_window)
        for side in (-1, 1):
            for k in range(4):
                wx = cx + side * (0.13 + k * 0.10)
                ww = 0.085
                wh = 0.18 + (3 - k) * 0.06
                draw_rect(buf, wx - ww * 0.5, wx + ww * 0.5, 0.18, 0.18 + wh, stone)
                for j in range(5):
                    yy = 0.22 + j * 0.045
                    if yy < 0.18 + wh - 0.02:
                        draw_rect(buf, wx - ww * 0.32, wx + ww * 0.32, yy, yy + 0.014, dark_window)
        draw_rect(buf, 0.0, 1.0, 0.0, 0.18, (0.035, 0.035, 0.032))
    elif index == 2:
        towers = [
            (0.18, 0.07, 0.42), (0.28, 0.055, 0.58), (0.37, 0.065, 0.50),
            (0.47, 0.075, 0.72), (0.58, 0.060, 0.62), (0.68, 0.070, 0.48),
            (0.78, 0.055, 0.56), (0.87, 0.080, 0.40),
        ]
        for i, (tx, tw, th) in enumerate(towers):
            shade = 0.22 + (i % 3) * 0.035
            col = (shade * 0.55, shade * 0.75, shade)
            draw_rect(buf, tx - tw * 0.5, tx + tw * 0.5, 0.18, 0.18 + th, col)
            for row in range(int(th / 0.035)):
                yy = 0.20 + row * 0.035
                for colx in range(4):
                    xx = tx - tw * 0.32 + colx * tw * 0.21
                    window_col = (0.95, 0.72, 0.35) if (row + colx + i) % 4 else (0.55, 0.68, 0.82)
                    draw_rect(buf, xx, xx + tw * 0.12, yy, yy + 0.012, window_col)
            draw_triangle(buf, (tx - tw * 0.5, 0.18 + th), (tx, 0.18 + th + 0.10), (tx + tw * 0.5, 0.18 + th), col)
        draw_rect(buf, 0.0, 1.0, 0.0, 0.18, (0.035, 0.035, 0.032))
    elif index == 3:
        draw_rect(buf, 0.12, 0.88, 0.16, 0.58, stone)
        draw_triangle(buf, (0.08, 0.58), (0.50, 0.80), (0.92, 0.58), cream)
        draw_rect(buf, 0.16, 0.84, 0.50, 0.56, cream)
        for i in range(8):
            x = 0.20 + i * 0.085
            draw_rect(buf, x - 0.012, x + 0.012, 0.22, 0.52, (0.78, 0.74, 0.62))
        draw_rect(buf, 0.30, 0.70, 0.16, 0.22, (0.10, 0.08, 0.06))
        for i in range(6):
            x = 0.30 + i * 0.08
            draw_line(buf, (x, 0.22), (x, 0.52), 0.004, (0.55, 0.50, 0.40))
        draw_rect(buf, 0.0, 1.0, 0.0, 0.16, (0.035, 0.035, 0.032))
    else:
        bx = 0.50
        draw_rect(buf, 0.16, 0.84, 0.16, 0.40, brick)
        for i in range(10):
            x = 0.17 + i * 0.068
            draw_rect(buf, x, x + 0.045, 0.16, 0.40, (0.40 + (i % 2) * 0.06, 0.14, 0.08))
        dome_specs = [
            (0.28, 0.43, 0.055, 0.11, red), (0.39, 0.48, 0.060, 0.13, green),
            (0.50, 0.52, 0.070, 0.16, gold), (0.61, 0.48, 0.060, 0.13, blue),
            (0.72, 0.43, 0.055, 0.11, red),
        ]
        for (dx, dz, rx, ry, col) in dome_specs:
            draw_rect(buf, dx - rx * 0.55, dx + rx * 0.55, dz - 0.16, dz, cream)
            draw_ellipse(buf, dx, dz + 0.02, rx, ry, col)
            draw_triangle(buf, (dx - rx, dz + 0.10), (dx, dz + 0.24), (dx + rx, dz + 0.10), col)
            draw_line(buf, (dx, dz + 0.24), (dx, dz + 0.30), 0.004, gold)
            for k in range(3):
                draw_rect(buf, dx - rx * 0.85, dx + rx * 0.85, dz - 0.02 + k * 0.035, dz + 0.005 + k * 0.035, cream)
        draw_rect(buf, 0.0, 1.0, 0.0, 0.16, (0.035, 0.035, 0.032))

    rng = np.random.default_rng(300 + index)
    noise = rng.normal(0.0, 0.006, buf.shape).astype(np.float32)
    buf = np.clip(buf + noise, 0.0, 1.0)
    X = np.linspace(-1.0, 1.0, w, dtype=np.float32)
    Y = np.linspace(-1.0, 1.0, h, dtype=np.float32)
    XX, YY = np.meshgrid(X, Y)
    vignette = np.clip(1.0 - 0.18 * (XX * XX + YY * YY), 0.7, 1.0)
    buf = buf * vignette[:, :, None]
    small = buf.reshape(h // 2, 2, w // 2, 2, 3).mean(axis=(1, 3))
    small = np.clip(small, 0.0, 1.0)
    return small


def build_photo_images():
    images = []
    for i in range(5):
        arr = make_city_image(i)
        h, w, _ = arr.shape
        img = bpy.data.images.new("MOSKVA_photo_%02d" % i, width=w, height=h, alpha=False,
                                  float_buffer=True)
        img.colorspace_settings.name = "Non-Color"
        rgba = np.ones((h, w, 4), dtype=np.float32)
        rgba[:, :, 0:3] = arr
        img.pixels.foreach_set(rgba.ravel())
        img.pack()
        images.append(img)
    return images


# ---------------------------------------------------------------------------
# Сцена и коллекции
# ---------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "GPU"
    scene.cycles.samples = 256
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.01
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.max_bounces = 8
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 4
    scene.cycles.transparent_max_bounces = 4
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 15
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.4
    world = bpy.data.worlds.new("MoskvaWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.035, 0.040, 0.050, 1.0)
    bg.inputs["Strength"].default_value = 0.50
    scene.world = world
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "OPTIX"
        prefs.get_devices()
        for dev in prefs.devices:
            if dev.type == "OPTIX":
                dev.use = True
            else:
                dev.use = False
    except Exception as exc:
        print("GPU setup warning:", exc)


def make_collections():
    make_collection("Structure")
    make_collection("Columns")
    make_collection("Ceiling")
    make_collection("Floor")
    make_collection("Track")
    make_collection("Gallery")
    make_collection("Railings")
    make_collection("Lights")
    make_collection("Art")
    make_collection("Cameras")
    make_collection("Stairs", COLL["Structure"])
    make_collection("Landings", COLL["Structure"])


# ---------------------------------------------------------------------------
# Архитектура
# ---------------------------------------------------------------------------

def build_structure():
    coll = COLL["Structure"]
    add_box("STR_ground_plane", -60.0, 60.0, -90.0, 90.0, -1.62, -1.60,
            MAT["concrete"], coll)
    add_box("STR_platform_slab", -HALF_WIDTH, HALF_WIDTH, -HALF_LENGTH, HALF_LENGTH,
            -0.25, -0.02, MAT["concrete"], coll)
    for sign in (1, -1):
        y0 = sign * HALF_LENGTH
        y1 = sign * STAIR_TOP_Y
        add_box("STR_platform_end_%d" % sign, -HALF_WIDTH, -CONFIG["stair_width"] * 0.5,
                min(y0, y1), max(y0, y1), -1.46, 0.0, MAT["concrete"], coll)
        add_box("STR_platform_end_b_%d" % sign, CONFIG["stair_width"] * 0.5, HALF_WIDTH,
                min(y0, y1), max(y0, y1), -1.46, 0.0, MAT["concrete"], coll)
        add_box("STR_stair_foundation_%d" % sign, -CONFIG["stair_width"] * 0.5,
                CONFIG["stair_width"] * 0.5, min(y0, y1), max(y0, y1),
                -0.30, 0.0, MAT["concrete_dark"], coll)


def build_floor():
    coll = COLL["Floor"]
    add_box("FLOOR_central", -2.0, 2.0, -HALF_LENGTH, HALF_LENGTH, -0.02, 0.0,
            MAT["stone_central"], coll)
    for sign in (1, -1):
        x0 = sign * 2.0
        x1 = sign * 3.6
        add_box("FLOOR_light_band_%d" % sign, min(x0, x1), max(x0, x1),
                -HALF_LENGTH, HALF_LENGTH, -0.02, 0.0, MAT["granite_light"], coll)
        x0 = sign * 3.6
        x1 = sign * 7.0
        add_box("FLOOR_outer_%d" % sign, min(x0, x1), max(x0, x1),
                -HALF_LENGTH, HALF_LENGTH, -0.02, 0.0, MAT["granite_cream"], coll)
        x0 = sign * CONFIG["tactile_x_inner"]
        x1 = sign * CONFIG["tactile_x_outer"]
        add_box("FLOOR_tactile_%d" % sign, min(x0, x1), max(x0, x1),
                -HALF_LENGTH, HALF_LENGTH, -0.02, 0.0, MAT["yellow"], coll)
        add_box("FLOOR_edge_wall_%d" % sign, sign * HALF_WIDTH, sign * (HALF_WIDTH + 0.15),
                -HALF_LENGTH, HALF_LENGTH, -1.46, 0.0, MAT["concrete"], coll)

    for i in range(9):
        yc = -48.0 + i * 12.0
        y0 = yc - 3.0
        y1 = yc + 3.0
        add_box("FLOOR_inlay_border_t_%02d" % i, -1.15, 1.15, y1 - 0.15, y1,
                0.0, 0.005, MAT["inlay_light"], coll)
        add_box("FLOOR_inlay_border_b_%02d" % i, -1.15, 1.15, y0, y0 + 0.15,
                0.0, 0.005, MAT["inlay_light"], coll)
        add_box("FLOOR_inlay_border_l_%02d" % i, -1.15, -1.0, y0 + 0.15, y1 - 0.15,
                0.0, 0.005, MAT["inlay_light"], coll)
        add_box("FLOOR_inlay_border_r_%02d" % i, 1.0, 1.15, y0 + 0.15, y1 - 0.15,
                0.0, 0.005, MAT["inlay_light"], coll)
        add_box("FLOOR_inlay_dark_%02d" % i, -1.0, 1.0, y0 + 0.15, y1 - 0.15,
                0.0, 0.004, MAT["inlay_dark"], coll)

    for sign in (1, -1):
        mb = MeshBuilder()
        for x in (sign * 7.15, sign * 7.45):
            y = -HALF_LENGTH + 0.15
            while y < HALF_LENGTH - 0.15:
                mb.add_frustum_z(x, y, 0.0, 0.006, 0.030, 0.018, 8, 0)
                y += CONFIG["tactile_bump_pitch"]
        obj = mb.build("FLOOR_tactile_bumps_%d" % sign, [MAT["yellow"]], coll)
        obj.data.materials.clear()
        obj.data.materials.append(MAT["yellow"])


def build_columns():
    coll = COLL["Columns"]
    mats = [MAT["base"], MAT["red"], MAT["champagne"], MAT["capital"], MAT["cap_ring"]]
    mb = MeshBuilder()
    mb.add_box(-0.49, 0.49, -0.34, 0.34, 0.0, 0.30, 0)
    mb.add_box(-0.45, 0.45, -0.30, 0.30, 0.30, 6.00, 1)
    mb.add_box(-0.48, 0.48, -0.33, 0.33, 6.00, 6.55, 3)
    mb.add_box(-0.49, 0.49, -0.34, 0.34, 6.55, 6.60, 4)
    main = mb.build("COLUMN_main_template", mats, coll)
    apply_bevel(main, 0.010, 2)

    strip_mats = [MAT["champagne"]]
    strips = []
    for sy in (0.300, -0.300):
        mb2 = MeshBuilder()
        if sy > 0.0:
            y0 = sy
            y1 = sy + 0.002
        else:
            y0 = sy - 0.002
            y1 = sy
        for sx in (-0.385,):
            mb2.add_box(sx, sx + 0.015, y0, y1, 0.30, 6.00, 0)
        s = mb2.build("COLUMN_strip_template_%s" % str(sy), strip_mats, coll)
        strips.append(s)
    bpy.ops.object.select_all(action="DESELECT")
    main.select_set(True)
    for s in strips:
        s.select_set(True)
    bpy.context.view_layer.objects.active = main
    bpy.ops.object.join()
    template = bpy.context.object
    template.name = "COLUMN_template"
    template.select_set(False)
    for c in list(template.users_collection):
        c.objects.unlink(template)
    coll.objects.link(template)

    positions = []
    for xi, x in enumerate((-CONFIG["column_x"], CONFIG["column_x"])):
        for j in range(CONFIG["column_count_per_row"]):
            y = CONFIG["column_first_y"] + j * CONFIG["column_pitch"]
            positions.append((x, y))
    for idx, (x, y) in enumerate(positions):
        duplicate_linked(template, "COL_%02d" % idx, (x, y, 0.0), collection=coll)
    bpy.data.objects.remove(template, do_unlink=True)
    for idx, (x, y) in enumerate(positions):
        if idx % 3 == 0:
            if x > 0.0:
                px = x - 0.455
            else:
                px = x + 0.455
            add_box("COL_plaque_%02d" % idx, px - 0.005, px + 0.005,
                    y - 0.125, y + 0.125, 1.325, 1.675, MAT["plaque"], coll)
    return positions


def stair_outline_positive():
    y_foot = HALF_LENGTH
    y_top = STAIR_TOP_Y
    pts = [(y_foot, 0.0), (y_top, 0.0), (y_top, CONFIG["stair_rise"])]
    for i in range(CONFIG["stair_steps"] - 1, 0, -1):
        y_right = y_foot + i * CONFIG["stair_tread"]
        y_left = y_foot + (i - 1) * CONFIG["stair_tread"]
        z_top = i * RISER
        pts.append((y_right, z_top))
        pts.append((y_left, z_top))
    pts.append((y_foot, 0.0))
    return pts


def stair_surface_z(y):
    if y <= HALF_LENGTH:
        return 0.0
    if y >= STAIR_TOP_Y:
        return CONFIG["stair_rise"]
    t = (y - HALF_LENGTH) / CONFIG["stair_tread"]
    step = math.ceil(t - 1e-9)
    z = step * RISER
    if z < 0.0:
        z = 0.0
    if z > CONFIG["stair_rise"]:
        z = CONFIG["stair_rise"]
    return z


def build_stairs():
    coll = COLL["Stairs"]
    outline = stair_outline_positive()
    mb = MeshBuilder()
    mb.add_prism_yz(outline, -CONFIG["stair_width"] * 0.5, CONFIG["stair_width"] * 0.5, 0)
    mats = [MAT["granite_beige"], MAT["concrete_dark"], MAT["red"], MAT["concrete_dark"]]
    stair = mb.build("STAIR_positive", mats, coll)
    mesh = stair.data
    for poly in mesh.polygons:
        n = poly.normal
        if n.z > 0.7:
            poly.material_index = 0
        elif n.z < -0.7:
            poly.material_index = 3
        elif abs(n.x) > 0.7:
            poly.material_index = 2
        else:
            poly.material_index = 1
    apply_bevel(stair, 0.003, 2)

    nosing = MeshBuilder()
    for i in range(1, CONFIG["stair_steps"]):
        y_edge = HALF_LENGTH + (i - 1) * CONFIG["stair_tread"]
        z = i * RISER
        nosing.add_box(-CONFIG["stair_width"] * 0.5 + 0.02,
                       CONFIG["stair_width"] * 0.5 - 0.02,
                       y_edge, y_edge + 0.05, z, z + 0.004, 0)
    nosing_obj = nosing.build("STAIR_nosing_positive", [MAT["yellow"]], coll)

    rail_objects = []
    for x in (-CONFIG["stair_width"] * 0.5 + 0.05, CONFIG["stair_width"] * 0.5 - 0.05):
        rail_objects.append(make_tube("STAIR_handrail_top_%s" % str(x),
                                      (x, HALF_LENGTH, 0.90), (x, STAIR_TOP_Y, 4.90),
                                      0.025, MAT["steel"], coll, 12))
        rail_objects.append(make_tube("STAIR_handrail_low_%s" % str(x),
                                      (x, HALF_LENGTH, 0.45), (x, STAIR_TOP_Y, 4.45),
                                      0.018, MAT["steel"], coll, 10))
        k = 0
        while k <= 6:
            y = HALF_LENGTH + k * 1.5
            if y > STAIR_TOP_Y:
                y = STAIR_TOP_Y
            z_surf = stair_surface_z(y)
            z_rail = 0.90 + (y - HALF_LENGTH) / STAIR_RUN * CONFIG["stair_rise"]
            rail_objects.append(make_tube("STAIR_post_%s_%02d" % (str(x), k),
                                          (x, y, z_surf), (x, y, z_rail),
                                          0.018, MAT["steel"], coll, 10))
            k += 1

    x = 0.0
    rail_objects.append(make_tube("STAIR_center_top", (x, HALF_LENGTH, 0.90),
                                  (x, STAIR_TOP_Y, 4.90), 0.025, MAT["steel"], coll, 12))
    rail_objects.append(make_tube("STAIR_center_low", (x, HALF_LENGTH, 0.45),
                                  (x, STAIR_TOP_Y, 4.45), 0.018, MAT["steel"], coll, 10))
    k = 0
    while k <= 6:
        y = HALF_LENGTH + k * 1.5
        if y > STAIR_TOP_Y:
            y = STAIR_TOP_Y
        z_surf = stair_surface_z(y)
        z_rail = 0.90 + (y - HALF_LENGTH) / STAIR_RUN * CONFIG["stair_rise"]
        rail_objects.append(make_tube("STAIR_center_post_%02d" % k,
                                      (x, y, z_surf), (x, y, z_rail),
                                      0.018, MAT["steel"], coll, 10))
        k += 1
    rail_objects.append(make_tube("STAIR_center_foot_pole", (x, HALF_LENGTH, 0.0),
                                  (x, HALF_LENGTH, 1.10), 0.025, MAT["steel"], coll, 12))
    rail_objects.append(make_tube("STAIR_center_terminal_l", (-0.35, HALF_LENGTH, 1.10),
                                  (0.0, HALF_LENGTH, 1.10), 0.020, MAT["steel"], coll, 10))
    rail_objects.append(make_tube("STAIR_center_terminal_r", (0.0, HALF_LENGTH, 1.10),
                                  (0.35, HALF_LENGTH, 1.10), 0.020, MAT["steel"], coll, 10))

    to_mirror = [stair, nosing_obj] + [o for o in rail_objects if o is not None]
    for idx, obj in enumerate(to_mirror):
        duplicate_linked(obj, obj.name + "_neg", (0.0, 0.0, 0.0),
                         (0.0, 0.0, math.pi), collection=coll)


def build_landings():
    coll = COLL["Landings"]
    for sign in (1, -1):
        y0 = sign * (STAIR_TOP_Y + 0.001)
        y1 = sign * LANDING_END_Y
        ymin = min(y0, y1)
        ymax = max(y0, y1)
        add_box("LAND_slab_%d" % sign, -CONFIG["track_wall_x"], CONFIG["track_wall_x"],
                ymin, ymax, CONFIG["gallery_slab_bottom_z"], CONFIG["landing_z"] - 0.02,
                MAT["concrete"], coll)
        add_box("LAND_floor_%d" % sign, -CONFIG["track_wall_x"], CONFIG["track_wall_x"],
                ymin, ymax, CONFIG["landing_z"] - 0.02, CONFIG["landing_z"],
                MAT["granite_beige"], coll)
        add_box("LAND_end_wall_%d" % sign, -CONFIG["track_wall_x"], CONFIG["track_wall_x"],
                sign * LANDING_END_Y, sign * (LANDING_END_Y + 0.20),
                CONFIG["landing_z"], CONFIG["hall_height"], MAT["cream"], coll)
        for j in range(16):
            jx = -CONFIG["track_wall_x"] + j * 1.5
            jy0 = sign * (LANDING_END_Y - 0.006)
            jy1 = sign * LANDING_END_Y
            add_box("LAND_wall_joint_%d_%02d" % (sign, j),
                    jx - 0.004, jx + 0.004, min(jy0, jy1), max(jy0, jy1),
                    CONFIG["landing_z"], CONFIG["hall_height"], MAT["cream_joint"], coll)
        for side in (1, -1):
            add_box("LAND_side_wall_%d_%d" % (sign, side),
                    side * CONFIG["track_wall_x"], side * (CONFIG["track_wall_x"] + 0.15),
                    ymin, ymax, CONFIG["landing_z"], CONFIG["hall_height"],
                    MAT["white_panel"], coll)
        for door_x in (-3.0, 3.0):
            add_box("LAND_door_%d_%s" % (sign, str(door_x)),
                    door_x - 0.50, door_x + 0.50,
                    sign * (LANDING_END_Y - 0.02), sign * (LANDING_END_Y + 0.03),
                    CONFIG["landing_z"], CONFIG["landing_z"] + 2.10, MAT["door"], coll)
            add_box("LAND_door_frame_l_%d_%s" % (sign, str(door_x)),
                    door_x - 0.58, door_x - 0.50,
                    sign * (LANDING_END_Y - 0.05), sign * (LANDING_END_Y + 0.04),
                    CONFIG["landing_z"], CONFIG["landing_z"] + 2.18, MAT["door_frame"], coll)
            add_box("LAND_door_frame_r_%d_%s" % (sign, str(door_x)),
                    door_x + 0.50, door_x + 0.58,
                    sign * (LANDING_END_Y - 0.05), sign * (LANDING_END_Y + 0.04),
                    CONFIG["landing_z"], CONFIG["landing_z"] + 2.18, MAT["door_frame"], coll)
            add_box("LAND_door_frame_t_%d_%s" % (sign, str(door_x)),
                    door_x - 0.58, door_x + 0.58,
                    sign * (LANDING_END_Y - 0.05), sign * (LANDING_END_Y + 0.04),
                    CONFIG["landing_z"] + 2.10, CONFIG["landing_z"] + 2.18,
                    MAT["door_frame"], coll)
        for info_x in (-5.2, 5.2):
            add_box("LAND_info_%d_%s" % (sign, str(info_x)),
                    info_x - 0.30, info_x + 0.30,
                    sign * (LANDING_END_Y - 0.06), sign * (LANDING_END_Y - 0.02),
                    5.00, 5.90, MAT["info_black"], coll)
            add_box("LAND_info_frame_%d_%s" % (sign, str(info_x)),
                    info_x - 0.35, info_x + 0.35,
                    sign * (LANDING_END_Y - 0.05), sign * (LANDING_END_Y - 0.01),
                    4.95, 5.95, MAT["info_frame"], coll)
        for seg in (1, -1):
            xa = seg * CONFIG["stair_width"] * 0.5
            xb = seg * CONFIG["track_wall_x"]
            xmin = min(xa, xb)
            xmax = max(xa, xb)
            add_box("LAND_fascia_%d_%d" % (sign, seg), xmin, xmax,
                    sign * STAIR_TOP_Y, sign * (STAIR_TOP_Y + 0.50),
                    CONFIG["fascia_bottom_z"], CONFIG["gallery_slab_bottom_z"],
                    MAT["red"], coll)
            clad_y0 = sign * (STAIR_TOP_Y - 0.01)
            clad_y1 = sign * (STAIR_TOP_Y + 0.02)
            add_box("LAND_fascia_clad_%d_%d" % (sign, seg), xmin, xmax,
                    min(clad_y0, clad_y1), max(clad_y0, clad_y1),
                    CONFIG["gallery_slab_bottom_z"], CONFIG["landing_z"],
                    MAT["red"], coll)


def build_galleries():
    coll = COLL["Gallery"]
    images = build_photo_images()
    image_for_panel = (1, 4, 0, 2, 3)
    photo_positions = (-44.0, -22.0, 0.0, 22.0, 44.0)
    for sign in (1, -1):
        x_front = sign * CONFIG["gallery_front_x"]
        x_back = sign * CONFIG["gallery_back_x"]
        xmin = min(x_front, x_back)
        xmax = max(x_front, x_back)
        add_box("GAL_slab_%d" % sign, xmin, xmax, -STAIR_TOP_Y, STAIR_TOP_Y,
                CONFIG["gallery_slab_bottom_z"], CONFIG["landing_z"] - 0.02,
                MAT["concrete"], coll)
        add_box("GAL_floor_%d" % sign, xmin, xmax, -STAIR_TOP_Y, STAIR_TOP_Y,
                CONFIG["landing_z"] - 0.02, CONFIG["landing_z"],
                MAT["granite_light"], coll)
        fx0 = sign * CONFIG["gallery_front_x"]
        fx1 = sign * (CONFIG["gallery_front_x"] + 0.50)
        add_box("GAL_fascia_beam_%d" % sign, min(fx0, fx1), max(fx0, fx1),
                -STAIR_TOP_Y, STAIR_TOP_Y, CONFIG["fascia_bottom_z"],
                CONFIG["gallery_slab_bottom_z"], MAT["red"], coll)
        add_box("GAL_fascia_clad_low_%d" % sign, sign * (CONFIG["gallery_front_x"] - 0.04),
                sign * (CONFIG["gallery_front_x"] - 0.001), -STAIR_TOP_Y, STAIR_TOP_Y,
                CONFIG["fascia_bottom_z"], 3.43, MAT["red"], coll)
        add_box("GAL_fascia_clad_high_%d" % sign, sign * (CONFIG["gallery_front_x"] - 0.04),
                sign * (CONFIG["gallery_front_x"] - 0.001), -STAIR_TOP_Y, STAIR_TOP_Y,
                3.47, CONFIG["landing_z"], MAT["red"], coll)
        add_box("GAL_led_strip_%d" % sign, sign * (CONFIG["gallery_front_x"] - 0.03),
                sign * (CONFIG["gallery_front_x"] - 0.01), -STAIR_TOP_Y, STAIR_TOP_Y,
                3.43, 3.47, MAT["emission_strip"], coll)
        add_box("GAL_back_wall_%d" % sign, sign * CONFIG["gallery_back_x"],
                sign * (CONFIG["gallery_back_x"] + 0.15), -STAIR_TOP_Y, STAIR_TOP_Y,
                CONFIG["track_wall_red_top_z"] + CONFIG["merlon_height"],
                CONFIG["hall_height"], MAT["white_panel"], coll)
        for j in range(43):
            jy = -63.0 + j * 3.0
            add_box("GAL_back_joint_v_%d_%02d" % (sign, j),
                    sign * (CONFIG["gallery_back_x"] - 0.006),
                    sign * CONFIG["gallery_back_x"], jy - 0.004, jy + 0.004,
                    CONFIG["landing_z"], CONFIG["hall_height"], MAT["frame_dark"], coll)
        add_box("GAL_back_joint_h_%d" % sign,
                sign * (CONFIG["gallery_back_x"] - 0.006),
                sign * CONFIG["gallery_back_x"], -STAIR_TOP_Y, STAIR_TOP_Y,
                5.40, 5.408, MAT["frame_dark"], coll)
        for idx, py in enumerate(photo_positions):
            px0 = sign * (CONFIG["gallery_back_x"] - 0.045)
            px1 = sign * (CONFIG["gallery_back_x"] - 0.005)
            panel = add_box("ART_photo_panel_%d_%02d" % (sign, idx), min(px0, px1), max(px0, px1),
                            py - CONFIG["gallery_photo_width"] * 0.5,
                            py + CONFIG["gallery_photo_width"] * 0.5,
                            CONFIG["gallery_photo_bottom"],
                            CONFIG["gallery_photo_bottom"] + CONFIG["gallery_photo_height"],
                            MAT["frame_photo"], COLL["Art"])
            mesh = panel.data
            mesh.materials.clear()
            mesh.materials.append(make_photo_material("PhotoMat_%d_%02d" % (sign, idx),
                                                      images[image_for_panel[idx]]))
            mesh.materials.append(MAT["frame_photo"])
            uv_layer = mesh.uv_layers.new(name="UVMap")
            y_center = py
            for poly in mesh.polygons:
                cx = poly.center.x
                if sign > 0:
                    is_front = cx < CONFIG["gallery_back_x"] - 0.02
                else:
                    is_front = cx > -CONFIG["gallery_back_x"] + 0.02
                if is_front:
                    poly.material_index = 0
                else:
                    poly.material_index = 1
            for loop in mesh.loops:
                v = mesh.vertices[loop.vertex_index].co
                u = (v.y - (y_center - CONFIG["gallery_photo_width"] * 0.5)) / CONFIG["gallery_photo_width"]
                w = (v.z - CONFIG["gallery_photo_bottom"]) / CONFIG["gallery_photo_height"]
                if sign < 0:
                    u = 1.0 - u
                uv_layer.data[loop.index].uv = (u, w)
            fx_inner = sign * (CONFIG["gallery_back_x"] - 0.055)
            fx_outer = sign * (CONFIG["gallery_back_x"] - 0.001)
            fxmin = min(fx_inner, fx_outer)
            fxmax = max(fx_inner, fx_outer)
            for f in range(4):
                if f == 0:
                    add_box("ART_photo_frame_t_%d_%02d" % (sign, idx),
                            fxmin, fxmax,
                            py - 1.66, py + 1.66, 6.42, 6.50, MAT["frame_photo"], COLL["Art"])
                elif f == 1:
                    add_box("ART_photo_frame_b_%d_%02d" % (sign, idx),
                            fxmin, fxmax,
                            py - 1.66, py + 1.66, 4.84, 4.92, MAT["frame_photo"], COLL["Art"])
                elif f == 2:
                    add_box("ART_photo_frame_l_%d_%02d" % (sign, idx),
                            fxmin, fxmax,
                            py - 1.66, py - 1.58, 4.84, 6.50, MAT["frame_photo"], COLL["Art"])
                else:
                    add_box("ART_photo_frame_r_%d_%02d" % (sign, idx),
                            fxmin, fxmax,
                            py + 1.58, py + 1.66, 4.84, 6.50, MAT["frame_photo"], COLL["Art"])


# ---------------------------------------------------------------------------
# Ограждения
# ---------------------------------------------------------------------------

def build_scroll_motif():
    coll = COLL["Railings"]
    curve = bpy.data.curves.new("RAIL_motif_curve", "CURVE")
    curve.dimensions = "3D"
    curve.bevel_depth = 0.011
    curve.bevel_resolution = 2
    curve.resolution_u = 1

    def add_poly(points):
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for i, p in enumerate(points):
            spline.points[i].co = (0.0, p[0], p[1], 1.0)

    for side in (-1, 1):
        cy = 0.75 + side * 0.38
        cz = 0.42
        pts = []
        for i in range(54):
            t = i / 53.0
            ang = t * 2.35 * math.pi
            r = 0.245 * (1.0 - 0.82 * t)
            y = cy + side * r * math.cos(ang)
            z = cz + r * math.sin(ang)
            pts.append((y, z))
        add_poly(pts)
    stem = []
    for i in range(24):
        t = i / 23.0
        y = 0.75 + 0.10 * math.sin(t * math.pi * 2.0)
        z = 0.08 + t * 0.72
        stem.append((y, z))
    add_poly(stem)
    for side in (-1, 1):
        pts = []
        for i in range(30):
            t = i / 29.0
            ang = t * 1.6 * math.pi
            r = 0.105 * (1.0 - 0.55 * t)
            y = 0.75 + side * (0.20 + r * math.cos(ang))
            z = 0.68 + r * math.sin(ang)
            pts.append((y, z))
        add_poly(pts)
    vine = []
    for i in range(40):
        t = i / 39.0
        y = 0.06 + t * 1.38
        z = 0.10 + 0.035 * math.sin(t * math.pi * 4.0)
        vine.append((y, z))
    add_poly(vine)
    diamond = [(0.75, 0.34), (0.83, 0.44), (0.75, 0.54), (0.67, 0.44), (0.75, 0.34)]
    add_poly(diamond)

    obj = bpy.data.objects.new("RAIL_motif_template", curve)
    coll.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.object
    obj.data.materials.append(MAT["steel_railing"])
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.select_set(False)
    return obj


def build_railing_run(name_prefix, orientation, fixed, start, end, z_base,
                      top_material=None, top_radius=0.025):
    coll = COLL["Railings"]
    if top_material is None:
        top_material = MAT["steel_railing"]
    post_template = make_cylinder_template("RAIL_post_template", 0.022,
                                           CONFIG["railing_height"], MAT["steel_railing"], coll, 12)
    for c in list(post_template.users_collection):
        c.objects.unlink(post_template)
    coll.objects.link(post_template)
    motif_template = build_scroll_motif()
    for c in list(motif_template.users_collection):
        c.objects.unlink(motif_template)
    coll.objects.link(motif_template)

    if orientation == "Y":
        p1 = (fixed, start, z_base + CONFIG["railing_height"])
        p2 = (fixed, end, z_base + CONFIG["railing_height"])
        p3 = (fixed, start, z_base + 0.45)
        p4 = (fixed, end, z_base + 0.45)
    else:
        p1 = (start, fixed, z_base + CONFIG["railing_height"])
        p2 = (end, fixed, z_base + CONFIG["railing_height"])
        p3 = (start, fixed, z_base + 0.45)
        p4 = (end, fixed, z_base + 0.45)
    make_tube(name_prefix + "_top", p1, p2, 0.025, MAT["steel_railing"], coll, 12)
    make_tube(name_prefix + "_low", p3, p4, 0.018, MAT["steel_railing"], coll, 10)

    length = end - start
    n_panels = int(math.floor(length / CONFIG["railing_post_pitch"] + 1e-6))
    post_positions = []
    for k in range(n_panels + 1):
        post_positions.append(start + k * CONFIG["railing_post_pitch"])
    if abs(post_positions[-1] - end) > 1e-4:
        post_positions.append(end)
    for k, pos in enumerate(post_positions):
        if orientation == "Y":
            loc = (fixed, pos, z_base + CONFIG["railing_height"] * 0.5)
        else:
            loc = (pos, fixed, z_base + CONFIG["railing_height"] * 0.5)
        duplicate_linked(post_template, name_prefix + "_post_%02d" % k, loc, collection=coll)
    for k in range(n_panels):
        panel_start = start + k * CONFIG["railing_post_pitch"]
        if panel_start + CONFIG["railing_post_pitch"] > end + 1e-4:
            continue
        if orientation == "Y":
            loc = (fixed, panel_start, z_base)
            rot = (0.0, 0.0, 0.0)
        else:
            loc = (panel_start, fixed, z_base)
            rot = (0.0, 0.0, -math.pi * 0.5)
        duplicate_linked(motif_template, name_prefix + "_motif_%02d" % k, loc, rot, coll)
    for c in list(post_template.users_collection):
        c.objects.unlink(post_template)
    bpy.data.objects.remove(post_template, do_unlink=True)
    for c in list(motif_template.users_collection):
        c.objects.unlink(motif_template)
    bpy.data.objects.remove(motif_template, do_unlink=True)


def build_railings():
    for sign in (1, -1):
        build_railing_run("RAIL_gallery_%d" % sign, "Y",
                          sign * (CONFIG["gallery_front_x"] + 0.15),
                          -STAIR_TOP_Y, STAIR_TOP_Y, CONFIG["landing_z"])
        build_railing_run("RAIL_landing_%d_pos" % sign, "X",
                          sign * (STAIR_TOP_Y + 0.25),
                          CONFIG["stair_width"] * 0.5, CONFIG["track_wall_x"],
                          CONFIG["landing_z"])
        build_railing_run("RAIL_landing_%d_neg" % sign, "X",
                          sign * (STAIR_TOP_Y + 0.25),
                          -CONFIG["track_wall_x"], -CONFIG["stair_width"] * 0.5,
                          CONFIG["landing_z"])


# ---------------------------------------------------------------------------
# Путевая зона
# ---------------------------------------------------------------------------

def build_track():
    coll = COLL["Track"]
    sleeper_count = int(round((TRACK_LENGTH_HALF * 2.0 - 1.0) / 0.6)) + 1
    for sign in (1, -1):
        x0 = sign * HALF_WIDTH
        x1 = sign * CONFIG["track_wall_x"]
        add_box("TRACK_bed_%d" % sign, min(x0, x1), max(x0, x1),
                -TRACK_BED_HALF, TRACK_BED_HALF,
                CONFIG["track_bed_z"] - 0.10, CONFIG["track_bed_z"],
                MAT["concrete_track"], coll)
        sleeper = add_box("TRACK_sleepers_%d" % sign, sign * 9.3 - 1.35, sign * 9.3 + 1.35,
                          -63.0, -62.75, CONFIG["track_bed_z"], CONFIG["track_bed_z"] + 0.18,
                          MAT["sleeper"], coll)
        mod = sleeper.modifiers.new("SleeperArray", "ARRAY")
        mod.count = sleeper_count
        mod.use_relative_offset = False
        mod.use_constant_offset = True
        mod.constant_offset_displace = (0.0, 0.6, 0.0)

        for side in (-1, 1):
            rx = sign * 9.3 + side * (CONFIG["gauge"] * 0.5)
            rail_bottom = CONFIG["track_bed_z"] + 0.18
            add_box("TRACK_rail_foot_%d_%d" % (sign, side), rx - 0.075, rx + 0.075,
                    -TRACK_LENGTH_HALF, TRACK_LENGTH_HALF, rail_bottom, rail_bottom + 0.02,
                    MAT["rail"], coll)
            add_box("TRACK_rail_web_%d_%d" % (sign, side), rx - 0.01, rx + 0.01,
                    -TRACK_LENGTH_HALF, TRACK_LENGTH_HALF, rail_bottom + 0.02,
                    rail_bottom + 0.14, MAT["rail"], coll)
            add_box("TRACK_rail_head_%d_%d" % (sign, side), rx - 0.035, rx + 0.035,
                    -TRACK_LENGTH_HALF, TRACK_LENGTH_HALF, rail_bottom + 0.14,
                    rail_bottom + 0.18, MAT["rail_head"], coll)

        cx = sign * (9.3 + 0.9)
        add_box("TRACK_contact_%d" % sign, cx - 0.035, cx + 0.035,
                -TRACK_LENGTH_HALF, TRACK_LENGTH_HALF, -0.95, -0.88,
                MAT["contact"], coll)
        add_box("TRACK_contact_cover_%d" % sign, cx - 0.08, cx + 0.08,
                -TRACK_LENGTH_HALF, TRACK_LENGTH_HALF, -0.88, -0.80,
                MAT["contact_cover"], coll)
        mb = MeshBuilder()
        y = -63.0
        while y <= 63.0:
            mb.add_box(cx - 0.04, cx + 0.04, y - 0.04, y + 0.04, -1.02, -0.95, 0)
            mb.add_box(min(cx, sign * CONFIG["track_wall_x"]), max(cx, sign * CONFIG["track_wall_x"]),
                       y - 0.03, y + 0.03, -1.03, -0.99, 0)
            y += 3.0
        mb.build("TRACK_contact_supports_%d" % sign, [MAT["insulator"]], coll)

        wall_x0 = sign * CONFIG["track_wall_x"]
        wall_x1 = sign * (CONFIG["track_wall_x"] + 0.15)
        add_box("TRACK_wall_base_%d" % sign, min(wall_x0, wall_x1), max(wall_x0, wall_x1),
                -TRACK_BED_HALF, TRACK_BED_HALF, CONFIG["track_bed_z"], 0.0,
                MAT["concrete_dark"], coll)
        add_box("TRACK_wall_red_%d" % sign, min(wall_x0, wall_x1), max(wall_x0, wall_x1),
                -TRACK_BED_HALF, TRACK_BED_HALF, 0.0,
                CONFIG["track_wall_red_top_z"], MAT["red_dark"], coll)
        add_box("TRACK_wall_white_%d" % sign, min(wall_x0, wall_x1), max(wall_x0, wall_x1),
                -TRACK_BED_HALF, TRACK_BED_HALF, CONFIG["track_wall_red_top_z"],
                CONFIG["track_wall_white_top_z"], MAT["cream"], coll)
        mb = MeshBuilder()
        y = -63.0
        while y <= 63.0:
            jx0 = sign * (CONFIG["track_wall_x"] - 0.006)
            jx1 = sign * CONFIG["track_wall_x"]
            mb.add_box(min(jx0, jx1), max(jx0, jx1), y - 0.003, y + 0.003,
                       0.0, CONFIG["track_wall_red_top_z"], 0)
            y += 0.75
        mb.build("TRACK_wall_joints_%d" % sign, [MAT["red_dark"]], coll)

        merlons = MeshBuilder()
        y = -63.0
        while y <= 63.0:
            w = CONFIG["merlon_width"] * 0.5
            notch = CONFIG["merlon_notch"]
            top = CONFIG["track_wall_red_top_z"] + CONFIG["merlon_height"]
            outline = [
                (y - w, CONFIG["track_wall_red_top_z"]),
                (y + w, CONFIG["track_wall_red_top_z"]),
                (y + w, top),
                (y + w - 0.20, top),
                (y, top - notch),
                (y - w + 0.20, top),
                (y - w, top),
            ]
            if sign > 0:
                mx0 = CONFIG["track_wall_x"] - 0.15
                mx1 = CONFIG["track_wall_x"]
            else:
                mx0 = -CONFIG["track_wall_x"]
                mx1 = -CONFIG["track_wall_x"] + 0.15
            merlons.add_prism_yz(outline, mx0, mx1, 0)
            y += CONFIG["merlon_pitch"]
        merlons.build("TRACK_merlons_%d" % sign, [MAT["red"]], coll)

        for end_sign in (1, -1):
            y_end = end_sign * TRACK_BED_HALF
            if end_sign > 0:
                recess_y0 = y_end
                recess_y1 = y_end + 2.0
            else:
                recess_y0 = y_end - 2.0
                recess_y1 = y_end
            add_box("TRACK_tunnel_recess_%d_%d" % (sign, end_sign),
                    sign * 9.5 - 3.0, sign * 9.5 + 3.0,
                    recess_y0, recess_y1, CONFIG["track_bed_z"], 3.04,
                    MAT["tunnel"], coll)
            opening_x0 = sign * 9.5 - 1.7
            opening_x1 = sign * 9.5 + 1.7
            wall_y0 = y_end
            wall_y1 = y_end + end_sign * 0.10
            add_box("TRACK_end_wall_l_%d_%d" % (sign, end_sign),
                    min(sign * HALF_WIDTH, opening_x0), max(sign * HALF_WIDTH, opening_x0),
                    min(wall_y0, wall_y1), max(wall_y0, wall_y1),
                    CONFIG["track_bed_z"], 3.5, MAT["concrete_dark"], coll)
            add_box("TRACK_end_wall_r_%d_%d" % (sign, end_sign),
                    min(opening_x1, sign * CONFIG["track_wall_x"]),
                    max(opening_x1, sign * CONFIG["track_wall_x"]),
                    min(wall_y0, wall_y1), max(wall_y0, wall_y1),
                    CONFIG["track_bed_z"], 3.5, MAT["concrete_dark"], coll)
            add_box("TRACK_end_wall_t_%d_%d" % (sign, end_sign),
                    min(opening_x0, opening_x1), max(opening_x0, opening_x1),
                    min(wall_y0, wall_y1), max(wall_y0, wall_y1),
                    3.04, 3.5, MAT["concrete_dark"], coll)
            add_box("TRACK_portal_top_%d_%d" % (sign, end_sign),
                    sign * 9.5 - 1.9, sign * 9.5 + 1.9,
                    min(wall_y0, wall_y1) - 0.02, max(wall_y0, wall_y1) + 0.02,
                    3.04, 3.24, MAT["concrete_dark"], coll)
            add_box("TRACK_portal_jamb_l_%d_%d" % (sign, end_sign),
                    sign * 9.5 - 1.9, sign * 9.5 - 1.7,
                    min(wall_y0, wall_y1) - 0.02, max(wall_y0, wall_y1) + 0.02,
                    CONFIG["track_bed_z"], 3.24, MAT["concrete_dark"], coll)
            add_box("TRACK_portal_jamb_r_%d_%d" % (sign, end_sign),
                    sign * 9.5 + 1.7, sign * 9.5 + 1.9,
                    min(wall_y0, wall_y1) - 0.02, max(wall_y0, wall_y1) + 0.02,
                    CONFIG["track_bed_z"], 3.24, MAT["concrete_dark"], coll)


# ---------------------------------------------------------------------------
# Потолок
# ---------------------------------------------------------------------------

def build_ceiling():
    coll = COLL["Ceiling"]
    z = CONFIG["ceiling_z"]
    add_box("CEIL_mirror", -CONFIG["mirror_band_half"], CONFIG["mirror_band_half"],
            -STAIR_TOP_Y, STAIR_TOP_Y, z + CONFIG["mirror_recess"],
            z + CONFIG["mirror_recess"] + 0.02, MAT["mirror"], coll)
    add_box("CEIL_mirror_recess_l", -CONFIG["mirror_band_half"] - 0.15,
            -CONFIG["mirror_band_half"], -STAIR_TOP_Y, STAIR_TOP_Y,
            z, z + CONFIG["mirror_recess"], MAT["frame_dark"], coll)
    add_box("CEIL_mirror_recess_r", CONFIG["mirror_band_half"],
            CONFIG["mirror_band_half"] + 0.15, -STAIR_TOP_Y, STAIR_TOP_Y,
            z, z + CONFIG["mirror_recess"], MAT["frame_dark"], coll)
    add_box("CEIL_mirror_recess_f", -CONFIG["mirror_band_half"] - 0.15,
            CONFIG["mirror_band_half"] + 0.15, -STAIR_TOP_Y, -STAIR_TOP_Y + 0.15,
            z, z + CONFIG["mirror_recess"], MAT["frame_dark"], coll)
    add_box("CEIL_mirror_recess_b", -CONFIG["mirror_band_half"] - 0.15,
            CONFIG["mirror_band_half"] + 0.15, STAIR_TOP_Y - 0.15, STAIR_TOP_Y,
            z, z + CONFIG["mirror_recess"], MAT["frame_dark"], coll)

    for sign in (1, -1):
        x0 = sign * (CONFIG["mirror_band_half"] + 0.15)
        x1 = sign * CONFIG["gallery_front_x"]
        add_box("CEIL_flank_back_%d" % sign, min(x0, x1), max(x0, x1),
                -STAIR_TOP_Y, STAIR_TOP_Y, z + 0.02, z + 0.05,
                MAT["frame_dark"], coll)
        mb = MeshBuilder()
        pitch = 1.0
        slat = 0.98
        count = max(1, int(round(abs(x1 - x0) / pitch)))
        for i in range(count):
            sx0 = min(x0, x1) + i * pitch
            sx1 = min(sx0 + slat, max(x0, x1))
            if sx1 > sx0 + 1e-5:
                mb.add_box(sx0, sx1, -STAIR_TOP_Y, STAIR_TOP_Y, z - 0.02, z, 0)
        mb.build("CEIL_flank_slats_%d" % sign, [MAT["ceiling_panel"]], coll)

        gx0 = sign * CONFIG["gallery_front_x"]
        gx1 = sign * CONFIG["gallery_back_x"]
        add_box("CEIL_gallery_back_%d" % sign, min(gx0, gx1), max(gx0, gx1),
                -STAIR_TOP_Y, STAIR_TOP_Y, z + 0.02, z + 0.05,
                MAT["frame_dark"], coll)
        mb = MeshBuilder()
        pitch = 1.0
        slat = 0.98
        count = max(1, int(round(abs(gx1 - gx0) / pitch)))
        for i in range(count):
            sx0 = min(gx0, gx1) + i * pitch
            sx1 = min(sx0 + slat, max(gx0, gx1))
            if sx1 > sx0 + 1e-5:
                mb.add_box(sx0, sx1, -STAIR_TOP_Y, STAIR_TOP_Y, z - 0.02, z, 0)
        mb.build("CEIL_gallery_slats_%d" % sign, [MAT["ceiling_panel"]], coll)

        for i in range(18):
            py = -51.0 + i * 6.0
            add_box("CEIL_navy_%d_%02d" % (sign, i), sign * 9.4 - 0.45,
                    sign * 9.4 + 0.45, py - 1.2, py + 1.2, z - 0.04, z - 0.02,
                    MAT["navy"], coll)
            for k, dy in enumerate((-0.7, 0.0, 0.7)):
                add_box("CEIL_navy_spot_%d_%02d_%d" % (sign, i, k),
                        sign * 9.4 - 0.035, sign * 9.4 + 0.035,
                        py + dy - 0.035, py + dy + 0.035, z - 0.045, z - 0.04,
                        MAT["emission_cool"], coll)

    for sign in (1, -1):
        y0 = sign * (STAIR_TOP_Y + 0.001)
        y1 = sign * LANDING_END_Y
        ymin = min(y0, y1)
        ymax = max(y0, y1)
        add_box("CEIL_landing_back_%d" % sign, -CONFIG["track_wall_x"],
                CONFIG["track_wall_x"], ymin, ymax, z + 0.02, z + 0.05,
                MAT["frame_dark"], coll)
        mb = MeshBuilder()
        pitch = 1.0
        slat = 0.98
        count = max(1, int(round(CONFIG["track_wall_x"] * 2.0 / pitch)))
        for i in range(count):
            sx0 = -CONFIG["track_wall_x"] + i * pitch
            sx1 = min(sx0 + slat, CONFIG["track_wall_x"])
            if sx1 > sx0 + 1e-5:
                mb.add_box(sx0, sx1, ymin, ymax, z - 0.02, z, 0)
        mb.build("CEIL_landing_slats_%d" % sign, [MAT["ceiling_panel"]], coll)
        for k, py in enumerate((ymin + 1.8, ymin + 5.2)):
            add_box("CEIL_landing_light_frame_%d_%d" % (sign, k),
                    -0.35, 0.35, py - 0.35, py + 0.35, z - 0.06, z - 0.04,
                    MAT["frame_dark"], coll)
            add_box("CEIL_landing_light_%d_%d" % (sign, k),
                    -0.30, 0.30, py - 0.30, py + 0.30, z - 0.065, z - 0.06,
                    MAT["emission_warm"], coll)


def build_ceiling_lights():
    coll = COLL["Lights"]
    for i in range(CONFIG["ceiling_light_count"]):
        y = -52.5 + i * CONFIG["ceiling_light_pitch"]
        add_box("LIGHT_square_frame_%02d" % i, -0.35, 0.35, y - 0.35, y + 0.35,
                6.70, 6.72, MAT["frame_dark"], coll)
        add_box("LIGHT_square_%02d" % i, -0.30, 0.30, y - 0.30, y + 0.30,
                6.695, 6.70, MAT["emission_warm"], coll)

    downlight = make_cylinder_template("LIGHT_downlight_template", 0.070, 0.012,
                                       MAT["emission_warm"], coll, 16)
    for c in list(downlight.users_collection):
        c.objects.unlink(downlight)
    coll.objects.link(downlight)
    idx = 0
    for i in range(36):
        y = -52.5 + i * 3.0
        for x in (-6.30, -4.75, 4.75, 6.30):
            duplicate_linked(downlight, "LIGHT_downlight_%03d" % idx,
                             (x, y, 6.575), collection=coll)
            idx += 1
    for c in list(downlight.users_collection):
        c.objects.unlink(downlight)
    bpy.data.objects.remove(downlight, do_unlink=True)


def build_lights():
    coll = COLL["Lights"]
    light_color = (1.0, 0.92, 0.85)

    def add_area(name, location, size_x, size_y, power, rotation=(0.0, 0.0, 0.0)):
        data = bpy.data.lights.new(name, "AREA")
        data.shape = "RECTANGLE"
        data.size = size_x
        data.size_y = size_y
        data.energy = power
        data.color = light_color
        obj = bpy.data.objects.new(name, data)
        coll.objects.link(obj)
        obj.location = location
        obj.rotation_euler = rotation
        return obj

    for i in range(CONFIG["ceiling_light_count"]):
        y = -52.5 + i * CONFIG["ceiling_light_pitch"]
        add_area("LGT_center_%02d" % i, (0.0, y, 6.45), 0.70, 0.70, 30.0)
    for sign in (1, -1):
        for i in range(13):
            y = -54.0 + i * 9.0
            add_area("LGT_flank_%d_%02d" % (sign, i),
                     (sign * 5.5, y, 6.50), 3.5, 0.40, 65.0)
            add_area("LGT_gallery_%d_%02d" % (sign, i),
                     (sign * 9.4, y, 6.45), 3.2, 0.40, 45.0)
    for sign in (1, -1):
        add_area("LGT_landing_%d" % sign, (0.0, sign * (STAIR_TOP_Y + 3.5), 6.40),
                 14.0, 5.0, 250.0)
        add_area("LGT_stair_%d" % sign, (0.0, sign * (HALF_LENGTH + 4.5), 6.40),
                 8.0, 8.0, 180.0)
    for sign in (1, -1):
        for py in (-44.0, -22.0, 0.0, 22.0, 44.0):
            if sign > 0:
                rot = (0.0, -math.pi * 0.5, 0.0)
            else:
                rot = (0.0, math.pi * 0.5, 0.0)
            add_area("LGT_photo_%d_%s" % (sign, str(py)),
                     (sign * (CONFIG["gallery_back_x"] - 1.20), py, 5.65),
                     0.40, 3.2, 6.0, rot)
    for sign in (1, -1):
        for i, py in enumerate((-55.0, -33.0, -11.0, 11.0, 33.0, 55.0)):
            if sign > 0:
                rot = (0.0, -math.pi * 0.5, 0.0)
            else:
                rot = (0.0, math.pi * 0.5, 0.0)
            add_area("LGT_trackwall_%d_%02d" % (sign, i),
                     (sign * (CONFIG["track_wall_x"] - 1.60), py, 1.60),
                     3.00, 22.0, 90.0, rot)

    sun_data = bpy.data.lights.new("LGT_top_sun", "SUN")
    sun_data.energy = 1.5
    sun_data.angle = math.radians(15.0)
    sun = bpy.data.objects.new("LGT_top_sun", sun_data)
    coll.objects.link(sun)
    sun.rotation_euler = (math.radians(30.0), 0.0, math.radians(25.0))
    sun.hide_render = True


# ---------------------------------------------------------------------------
# Камеры и рендер
# ---------------------------------------------------------------------------

def look_at(obj, target):
    direction = Vector(target) - obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()


def add_camera(name, location, target, lens=35.0, ortho=False, ortho_scale=130.0):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    data.clip_start = 0.05
    data.clip_end = 500.0
    if ortho:
        data.type = "ORTHO"
        data.ortho_scale = ortho_scale
    obj = bpy.data.objects.new(name, data)
    COLL["Cameras"].objects.link(obj)
    obj.location = location
    look_at(obj, target)
    return obj


def build_cameras():
    cams = {}
    cams["01"] = add_camera("CAM_01_stair_top_hall", (0.0, 63.2, 5.65),
                            (0.0, -15.0, 1.60), 24.0)
    cams["02"] = add_camera("CAM_02_mid_stair_columns", (1.8, 62.5, 3.40),
                            (0.0, 54.0, 0.60), 28.0)
    cams["03"] = add_camera("CAM_03_track_wall_swallowtail", (0.0, -30.0, 1.80),
                            (11.4, -30.0, 1.50), 24.0)
    cams["04"] = add_camera("CAM_04_side_columns_gallery", (-6.8, 12.0, 1.60),
                            (7.2, 2.0, 3.40), 24.0)
    cams["05"] = add_camera("CAM_05_gallery_photo_panel", (7.8, 0.3, 5.60),
                            (11.4, 0.0, 5.65), 28.0)
    cams["06"] = add_camera("CAM_06_gallery_railing_length", (9.2, -45.0, 5.55),
                            (10.8, 20.0, 4.90), 24.0)
    cams["07"] = add_camera("CAM_07_top_cutaway", (0.0, 0.0, 30.0),
                            (0.0, 0.0, 0.0), 50.0, ortho=True, ortho_scale=132.0)
    cams["07"].rotation_euler = (0.0, 0.0, math.pi * 0.5)
    cams["08"] = add_camera("CAM_08_general_wide", (0.0, -48.0, 1.90),
                            (0.0, 28.0, 2.60), 24.0)
    return cams


def render_all():
    os.makedirs(RENDER_DIR, exist_ok=True)
    scene = bpy.context.scene
    cams = build_cameras()
    scene.camera = cams["08"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    names = {
        "01": "01_stair_top_hall",
        "02": "02_mid_stair_columns",
        "03": "03_track_wall_swallowtail",
        "04": "04_side_columns_gallery",
        "05": "05_gallery_photo_panel",
        "06": "06_gallery_railing_length",
        "07": "07_top_cutaway",
        "08": "08_general_wide",
    }
    preview = False
    if "--preview" in sys.argv:
        preview = True
    if preview:
        scene.render.resolution_percentage = 50
        scene.cycles.samples = 64
    top_sun = bpy.data.objects.get("LGT_top_sun")
    for key in ("01", "02", "03", "04", "05", "06", "07", "08"):
        scene.camera = cams[key]
        hide_ceiling = False
        hide_gallery = False
        if key == "07":
            hide_ceiling = True
            hide_gallery = True
        if top_sun is not None:
            top_sun.hide_render = key != "07"
        COLL["Ceiling"].hide_render = hide_ceiling
        COLL["Gallery"].hide_render = hide_gallery
        scene.render.filepath = os.path.join(RENDER_DIR, names[key] + ".png")
        print("RENDER", key, scene.render.filepath)
        bpy.ops.render.render(write_still=True)
    COLL["Ceiling"].hide_render = False
    COLL["Gallery"].hide_render = False
    if top_sun is not None:
        top_sun.hide_render = True
    scene.camera = cams["08"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)


# ---------------------------------------------------------------------------
# Проверки
# ---------------------------------------------------------------------------

def verify_dimensions(column_positions):
    print("ПРОВЕРКА РАЗМЕРОВ")
    print("platform_length", PLATFORM_LENGTH)
    print("platform_width", PLATFORM_WIDTH)
    print("column_count", len(column_positions))
    print("column_pitch", CONFIG["column_pitch"])
    print("stair_rise", CONFIG["stair_rise"])
    print("stair_steps", CONFIG["stair_steps"])
    print("ceiling_lights", CONFIG["ceiling_light_count"])
    assert abs(PLATFORM_LENGTH - 110.3) < 1e-6, "platform length mismatch"
    assert abs(PLATFORM_WIDTH - 15.2) < 1e-6, "platform width mismatch"
    assert len(column_positions) == 36, "column count mismatch"
    assert abs(CONFIG["column_pitch"] - 6.0) < 1e-6, "column pitch mismatch"
    assert abs(CONFIG["stair_rise"] - 4.0) < 1e-6, "stair rise mismatch"
    assert CONFIG["stair_steps"] == 27, "stair steps mismatch"
    assert abs(CONFIG["stair_steps"] * RISER - 4.0) < 1e-6, "riser total mismatch"
    assert abs(STAIR_RUN - 9.1) < 1e-6, "stair run mismatch"
    assert CONFIG["ceiling_light_count"] == 36, "ceiling light count mismatch"
    assert abs(CONFIG["track_axis_x"] - 9.3) < 1e-6, "track axis mismatch"
    assert abs(CONFIG["gauge"] - 1.52) < 1e-6, "gauge mismatch"
    print("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")


def main():
    reset_scene()
    make_collections()
    build_materials()
    build_structure()
    build_floor()
    positions = build_columns()
    build_stairs()
    build_landings()
    build_galleries()
    build_railings()
    build_track()
    build_ceiling()
    build_ceiling_lights()
    build_lights()
    verify_dimensions(positions)
    render_all()


if __name__ == "__main__":
    main()
