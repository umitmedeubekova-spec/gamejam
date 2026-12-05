# -*- coding: utf-8 -*-
"""Interior model of the Alatau station of the Almaty metro.

The station has side platforms, two tracks in the centre and one wide shallow
vault without columns. Coordinates: X across the station, Y along the station,
Z up. Origin: station axis at X=0, Y=0 at the middle of the platforms, Z=0 at
the top of the rail head. Units are meters, scale 1.0.

Run: prime-run blender --background --python build_station.py
"""

import bpy
import bmesh
import math
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import addon_utils
from mathutils import Vector, Matrix
from gpu_setup import setup_gpu

try:
    import bake_textures
except Exception as _bake_error:  # печка нужна только для упаковки текстур
    bake_textures = None
    print("[BAKE] module unavailable: %s" % _bake_error)

# ---------------------------------------------------------------------------
# Constants (meters)
# ---------------------------------------------------------------------------

# Station box
STATION_HALF_LENGTH = 62.5          # end walls at Y = +-62.5
PLATFORM_LENGTH = 104.0             # Y from -52 to +52
PLATFORM_HALF_LENGTH = 52.0
PLATFORM_WIDTH = 5.4                # estimate
STATION_WIDTH = 17.7                # wall to wall
HALF_WIDTH = 8.85
PLATFORM_INNER_EDGE = 3.45          # platform edge toward the tracks
TRACK_ZONE_WIDTH = 6.9
PLATFORM_HEIGHT = 1.1               # platform top above the rail head
RAIL_TOP_Z = 0.0
TRACK_BED_Z = -0.2

# Track
GAUGE = 1.52
TRACK_AXIS_X = 1.85
RAIL_HALF_GAUGE = GAUGE / 2.0
RAIL_FOOT_Z = -0.16
SLEEPER_STEP = 0.65
CONTACT_COVER_WIDTH = 0.18
CONTACT_COVER_HEIGHT = 0.14
CONTACT_COVER_TOP_Z = 0.28
CONTACT_COVER_OFFSET = 0.78         # from track axis toward the station centre
BRACKET_STEP = 3.0

# Vault
WALL_TOP_Z = PLATFORM_HEIGHT + 4.4          # 5.5, vault springing
VAULT_APEX_ABOVE_PLATFORM = 7.5             # estimate from the photos
VAULT_APEX_Z = PLATFORM_HEIGHT + VAULT_APEX_ABOVE_PLATFORM   # 8.6
VAULT_RISE = VAULT_APEX_Z - WALL_TOP_Z      # 3.1
VAULT_RADIUS = (HALF_WIDTH * HALF_WIDTH + VAULT_RISE * VAULT_RISE) / (2.0 * VAULT_RISE)
VAULT_CENTER_Z = VAULT_APEX_Z - VAULT_RADIUS
VAULT_THICKNESS = 0.35
VAULT_SEGMENTS = 64
VAULT_RIBS_Y = [-39.0, -13.0, 13.0, 39.0]

# Wall finish
BAY_MODULE = 5.2
BAY_COUNT = 20                      # 20 bays, 104 m
PANEL_WIDTH = 2.3
PILASTER_WIDTH = 0.3
NICHE_WIDTH = 2.3
PLINTH_HEIGHT = 0.25
MAIN_ZONE_TOP = PLATFORM_HEIGHT + 3.3       # 4.4
CORNICE_TOP = PLATFORM_HEIGHT + 3.9         # 5.0
WALL_LIGHT_HEIGHT = PLATFORM_HEIGHT + 2.4   # 3.5
WALL_LIGHT_DIAMETER = 0.15
STATION_NAME = "АЛАТАУ БЕКЕТІ"
NAME_LETTER_HEIGHT = 0.3

# Billboards and benches
BILLBOARD_WIDTH = 2.3
BILLBOARD_HEIGHT = 1.5
BILLBOARD_BOTTOM_Z = PLATFORM_HEIGHT + 0.9  # 2.0
BILLBOARD_BAYS = 20
BENCH_LENGTH = 2.0
BENCH_DEPTH = 0.5
BENCH_SEAT_HEIGHT = 0.45
BENCH_FIRST_BAY = 1
BENCH_BAY_STEP = 3
BENCH_COUNT_PER_WALL = 7

# Platform floor details
TACTILE_WIDTH = 0.5
GRANITE_BORDER_WIDTH = 0.3
CENTER_STRIP_WIDTH = 0.9
RHOMBUS_DIAGONAL = 1.4
RHOMBUS_BORDER = 0.09

# End zones
STAIR_WIDTH = 3.0                   # estimate
STAIR_RISE_TOTAL = 4.6
STAIR_RISERS = 31
STAIR_RISE = STAIR_RISE_TOTAL / STAIR_RISERS     # 0.148
STAIR_TREAD = 0.35
STAIR_RUN = 10.5
STAIR_TOP_Z = PLATFORM_HEIGHT + STAIR_RISE_TOTAL  # 5.7
STAIR_INNER_X = HALF_WIDTH - STAIR_WIDTH          # 5.85
INNER_WALL_THICK = 0.6
END_WALL_THICK = 0.4
PORTAL_WIDTH = 6.9
PORTAL_TOP_Z = PLATFORM_HEIGHT + 3.5              # 4.6
PIER_WIDTH = 1.2
TUNNEL_LENGTH = 10.0
GALLERY_START_Y = STATION_HALF_LENGTH + END_WALL_THICK
GALLERY_DEPTH = 4.0
GALLERY_END_Y = GALLERY_START_Y + GALLERY_DEPTH
GALLERY_CEIL_Z = STAIR_TOP_Z + 3.0
GALLERY_OPENING_HALF = 4.95         # side openings in the end wall
STUB_WIDTH = 2.4
STUB_LENGTH = 3.0
STUB_HEIGHT = 2.6
STUB_CENTER_X = 4.9
MOSAIC_HALF = GALLERY_OPENING_HALF - 0.25
MOSAIC_BOTTOM_Z = WALL_TOP_Z + 0.25
STUB_HEIGHT_TOP = STAIR_TOP_Z + STUB_HEIGHT

# Lighting
LED_X = 6.4
LED_WIDTH = 0.12
VAULT_LIGHT_Y = [-45.0, -30.0, -15.0, 0.0, 15.0, 30.0, 45.0]
FILL_LIGHT_Y = [-39.0, -13.0, 13.0, 39.0]

# Render
RENDER_SAMPLES = 128
RES_X = 1920
RES_Y = 1080
EXPOSURE = 0.1
BLEND_NAME = "alatau_station.blend"
CHECK_NAME = "dimensions_check.txt"

FONT_PATH = "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf"

CAMERAS = [
    ("cam_01", (-6.10, -46.0, 2.80), (0.80, 32.0, 2.10), 24.0),
    ("cam_02", (-6.40, 38.0, 2.70), (-1.60, 62.5, 4.60), 20.0),
    ("cam_03", (0.00, -42.0, 1.70), (0.00, 62.5, 2.30), 22.0),
    ("cam_04", (6.20, -48.0, 6.00), (-0.50, 4.0, 1.20), 17.0),
    ("cam_05", (-5.85, 24.0, 1.80), (-8.20, -22.0, 2.00), 26.0),
]

# Module state
COL = {}
MAT = {}
FONT = None


# ---------------------------------------------------------------------------
# Utilities
# ---------------------------------------------------------------------------

def srgb_to_linear(value):
    if value <= 0.04045:
        return value / 12.92
    return ((value + 0.055) / 1.055) ** 2.4


def rgb(r, g, b):
    return (srgb_to_linear(r), srgb_to_linear(g), srgb_to_linear(b), 1.0)


def new_collection(name):
    collection = bpy.data.collections.new(name)
    COL["root"].children.link(collection)
    return collection


def setup_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    root = bpy.data.collections.new("Alatau_Station")
    scene.collection.children.link(root)
    COL["root"] = root
    for name in ["Shell", "Platforms", "Tracks", "Walls", "EndZones",
                 "Lighting", "Props", "Cameras"]:
        COL[name] = new_collection(name)
    global FONT
    if os.path.exists(FONT_PATH):
        FONT = bpy.data.fonts.load(FONT_PATH)


def add_mesh(name, verts, faces, mats, collection, face_mats=None, smooth=False):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for material in mats:
        mesh.materials.append(material)
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    if face_mats is not None:
        for index in range(len(face_mats)):
            mesh.polygons[index].material_index = face_mats[index]
    if smooth:
        for polygon in mesh.polygons:
            polygon.use_smooth = True
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def box_geometry(verts, faces, loc, size):
    center_x = loc[0]
    center_y = loc[1]
    center_z = loc[2]
    half_x = size[0] / 2.0
    half_y = size[1] / 2.0
    half_z = size[2] / 2.0
    base = len(verts)
    verts.extend([
        (center_x - half_x, center_y - half_y, center_z - half_z),
        (center_x + half_x, center_y - half_y, center_z - half_z),
        (center_x + half_x, center_y + half_y, center_z - half_z),
        (center_x - half_x, center_y + half_y, center_z - half_z),
        (center_x - half_x, center_y - half_y, center_z + half_z),
        (center_x + half_x, center_y - half_y, center_z + half_z),
        (center_x + half_x, center_y + half_y, center_z + half_z),
        (center_x - half_x, center_y + half_y, center_z + half_z),
    ])
    faces.extend([
        (base + 0, base + 1, base + 2, base + 3),
        (base + 4, base + 7, base + 6, base + 5),
        (base + 0, base + 4, base + 5, base + 1),
        (base + 1, base + 5, base + 6, base + 2),
        (base + 2, base + 6, base + 7, base + 3),
        (base + 3, base + 7, base + 4, base + 0),
    ])


def add_boxes(name, boxes, mats, collection, box_mats=None, smooth=False):
    verts = []
    faces = []
    face_mats = []
    for index in range(len(boxes)):
        box_geometry(verts, faces, boxes[index][0], boxes[index][1])
        material_index = 0
        if box_mats is not None:
            material_index = box_mats[index]
        for unused in range(6):
            face_mats.append(material_index)
    return add_mesh(name, verts, faces, mats, collection, face_mats, smooth)


def add_box(name, size, loc, material, collection, rotation=None):
    verts = []
    faces = []
    box_geometry(verts, faces, (0.0, 0.0, 0.0), size)
    obj = add_mesh(name, verts, faces, [material], collection)
    obj.location = loc
    if rotation is not None:
        obj.rotation_euler = rotation
    return obj


def add_cylinder_mesh(name, radius, depth, segments=24):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segments,
                          radius1=radius, radius2=radius, depth=depth)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    return mesh


def add_linked(name, source_mesh, loc, rotation, collection):
    obj = bpy.data.objects.new(name, source_mesh)
    obj.location = loc
    obj.rotation_euler = rotation
    collection.objects.link(obj)
    return obj


def add_profile_prism(name, profile, x0, x1, material, collection):
    count = len(profile)
    verts = []
    for point in profile:
        verts.append((x0, point[0], point[1]))
    for point in profile:
        verts.append((x1, point[0], point[1]))
    faces = []
    for index in range(count):
        nxt = (index + 1) % count
        faces.append((index, nxt, count + nxt, count + index))
    faces.append(tuple(range(count - 1, -1, -1)))
    faces.append(tuple(range(count, 2 * count)))
    return add_mesh(name, verts, faces, [material], collection)


def add_area_light(name, loc, rotation, size_x, size_y, energy, color):
    data = bpy.data.lights.new(name, "AREA")
    data.shape = "RECTANGLE"
    data.size = size_x
    data.size_y = size_y
    data.energy = energy
    data.color = color
    obj = bpy.data.objects.new(name, data)
    obj.location = loc
    obj.rotation_euler = rotation
    COL["Lighting"].objects.link(obj)
    return obj


def add_text(name, body, size, loc, rotation, material, collection):
    curve = bpy.data.curves.new(name, "FONT")
    curve.body = body
    if FONT is not None:
        curve.font = FONT
    curve.size = size
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.extrude = 0.015
    curve.resolution_u = 4
    obj = bpy.data.objects.new(name, curve)
    collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = rotation
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    obj.data.materials.append(material)
    return obj


def vault_z(x):
    """Inner surface height of the vault at X."""
    return VAULT_CENTER_Z + math.sqrt(VAULT_RADIUS * VAULT_RADIUS - x * x)


# ---------------------------------------------------------------------------
# Materials
# ---------------------------------------------------------------------------

def base_material(name):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (700, 0)
    shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
    shader.location = (380, 0)
    tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    return material, tree, shader


def simple_material(name, color, roughness, metallic=0.0, coat=0.0):
    material, tree, shader = base_material(name)
    shader.inputs["Base Color"].default_value = color
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metallic
    shader.inputs["Coat Weight"].default_value = coat
    MAT[name] = material
    return material


def emission_material(name, color, strength):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (400, 0)
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (100, 0)
    emission.inputs["Color"].default_value = color
    emission.inputs["Strength"].default_value = strength
    tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    MAT[name] = material
    return material


def object_coords(tree, location, scale, rotation=None):
    coords = tree.nodes.new("ShaderNodeTexCoord")
    coords.location = location
    mapping = tree.nodes.new("ShaderNodeMapping")
    mapping.location = (location[0] + 180, location[1])
    mapping.inputs["Scale"].default_value = scale
    if rotation is not None:
        mapping.inputs["Rotation"].default_value = rotation
    tree.links.new(coords.outputs["Object"], mapping.inputs["Vector"])
    return mapping


def tile_material(name, rotation, brick_width, row_height):
    material, tree, shader = base_material(name)
    mapping = object_coords(tree, (-1000, -600), (1.0, 1.0, 1.0), rotation)
    brick = tree.nodes.new("ShaderNodeTexBrick")
    brick.location = (-700, -600)
    brick.offset = 0.0
    brick.offset_frequency = 1
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = brick_width
    brick.inputs["Row Height"].default_value = row_height
    brick.inputs["Mortar Size"].default_value = 0.006
    brick.inputs["Color1"].default_value = rgb(0.86, 0.86, 0.85)
    brick.inputs["Color2"].default_value = rgb(0.84, 0.85, 0.84)
    brick.inputs["Mortar"].default_value = rgb(0.62, 0.63, 0.62)
    tree.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    tree.links.new(brick.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.32
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (100, -700)
    bump.inputs["Strength"].default_value = 0.3
    bump.inputs["Distance"].default_value = 0.004
    tree.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    MAT[name] = material


def make_materials():
    # White marble with grey veins
    material, tree, shader = base_material("M_Marble_Light")
    mapping = object_coords(tree, (-1000, 300), (1.0, 1.0, 1.4))
    wave = tree.nodes.new("ShaderNodeTexWave")
    wave.location = (-700, 300)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.wave_profile = "SIN"
    wave.inputs["Scale"].default_value = 1.3
    wave.inputs["Distortion"].default_value = 3.5
    wave.inputs["Detail"].default_value = 2.0
    wave.inputs["Detail Scale"].default_value = 1.0
    tree.links.new(mapping.outputs["Vector"], wave.inputs["Vector"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-420, 300)
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.45
    ramp.color_ramp.elements[0].color = rgb(0.94, 0.94, 0.93)
    ramp.color_ramp.elements[1].position = 0.50
    ramp.color_ramp.elements[1].color = rgb(0.66, 0.68, 0.70)
    element = ramp.color_ramp.elements.new(0.55)
    element.color = rgb(0.94, 0.94, 0.93)
    tree.links.new(wave.outputs["Color"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.24
    shader.inputs["Coat Weight"].default_value = 0.15
    MAT["M_Marble_Light"] = material

    # Dark green marble
    material, tree, shader = base_material("M_Marble_Green")
    mapping = object_coords(tree, (-1000, 0), (2.5, 2.5, 2.5))
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-700, 0)
    noise.inputs["Scale"].default_value = 6.0
    noise.inputs["Detail"].default_value = 8.0
    tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-420, 0)
    ramp.color_ramp.interpolation = "EASE"
    ramp.color_ramp.elements[0].position = 0.38
    ramp.color_ramp.elements[0].color = rgb(0.035, 0.135, 0.090)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = rgb(0.075, 0.245, 0.165)
    tree.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.18
    shader.inputs["Coat Weight"].default_value = 0.35
    MAT["M_Marble_Green"] = material

    # Platform granite floor with 0.6 x 0.6 slabs and thin joints
    material, tree, shader = base_material("M_Floor_Granite")
    mapping = object_coords(tree, (-1000, -300), (1.0, 1.0, 1.0))
    brick = tree.nodes.new("ShaderNodeTexBrick")
    brick.location = (-700, -300)
    brick.offset = 0.5
    brick.offset_frequency = 2
    brick.inputs["Scale"].default_value = 1.0
    brick.inputs["Brick Width"].default_value = 0.6
    brick.inputs["Row Height"].default_value = 0.6
    brick.inputs["Mortar Size"].default_value = 0.004
    brick.inputs["Color1"].default_value = rgb(0.67, 0.64, 0.57)
    brick.inputs["Color2"].default_value = rgb(0.62, 0.59, 0.53)
    brick.inputs["Mortar"].default_value = rgb(0.34, 0.33, 0.31)
    tree.links.new(mapping.outputs["Vector"], brick.inputs["Vector"])
    noise = tree.nodes.new("ShaderNodeTexNoise")
    noise.location = (-700, -560)
    noise.inputs["Scale"].default_value = 22.0
    noise.inputs["Detail"].default_value = 8.0
    tree.links.new(mapping.outputs["Vector"], noise.inputs["Vector"])
    mix = tree.nodes.new("ShaderNodeMix")
    mix.location = (-420, -300)
    mix.data_type = "RGBA"
    mix.inputs["Factor"].default_value = 0.18
    tree.links.new(brick.outputs["Color"], mix.inputs[6])
    tree.links.new(noise.outputs["Color"], mix.inputs[7])
    tree.links.new(mix.outputs[2], shader.inputs["Base Color"])
    shader.inputs["Roughness"].default_value = 0.1
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (100, -450)
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.004
    tree.links.new(brick.outputs["Fac"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    MAT["M_Floor_Granite"] = material

    # Grey-white ceramic tiles, flat faces and vertical faces.
    # The vertical variant rotates the coordinates, so the brick axis swaps.
    tile_material("M_Tile_Light", None, 0.3, 0.15)
    tile_material("M_Tile_Light_V", (0.0, math.pi / 2.0, 0.0), 0.15, 0.3)

    # Tactile yellow strip with raised dots
    material, tree, shader = base_material("M_Tactile_Yellow")
    mapping = object_coords(tree, (-1000, -900), (1.0, 1.0, 1.0))
    voronoi = tree.nodes.new("ShaderNodeTexVoronoi")
    voronoi.location = (-700, -900)
    voronoi.feature = "DISTANCE_TO_EDGE"
    voronoi.inputs["Scale"].default_value = 24.0
    tree.links.new(mapping.outputs["Vector"], voronoi.inputs["Vector"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-420, -900)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
    ramp.color_ramp.elements[1].position = 0.32
    ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    tree.links.new(voronoi.outputs["Distance"], ramp.inputs["Fac"])
    shader.inputs["Base Color"].default_value = rgb(1.0, 0.70, 0.0)
    shader.inputs["Roughness"].default_value = 0.45
    bump = tree.nodes.new("ShaderNodeBump")
    bump.location = (0, -1000)
    bump.inputs["Strength"].default_value = 0.55
    bump.inputs["Distance"].default_value = 0.004
    tree.links.new(ramp.outputs["Color"], bump.inputs["Height"])
    tree.links.new(bump.outputs["Normal"], shader.inputs["Normal"])
    MAT["M_Tactile_Yellow"] = material

    # Plain materials
    simple_material("M_Floor_Light", rgb(0.72, 0.69, 0.63), 0.14)
    simple_material("M_Granite_Light", rgb(0.70, 0.68, 0.63), 0.18)
    simple_material("M_Terracotta", rgb(0.54, 0.22, 0.12), 0.34)
    simple_material("M_Vault_White", rgb(0.88, 0.88, 0.86), 0.72)
    simple_material("M_Wall_White", rgb(0.88, 0.88, 0.86), 0.66)
    simple_material("M_Steel", rgb(0.72, 0.73, 0.74), 0.28, 1.0)
    simple_material("M_Bronze", rgb(0.62, 0.42, 0.17), 0.32, 1.0)
    simple_material("M_Contact_Cover", rgb(0.85, 0.80, 0.05), 0.38)
    simple_material("M_Concrete", rgb(0.32, 0.32, 0.31), 0.78)
    simple_material("M_Sleeper_Concrete", rgb(0.38, 0.37, 0.35), 0.82)
    simple_material("M_Rail_Steel", rgb(0.34, 0.33, 0.32), 0.32, 1.0)
    simple_material("M_Tunnel_Dark", rgb(0.03, 0.03, 0.035), 0.85)
    simple_material("M_Bench_Slat", rgb(0.28, 0.20, 0.13), 0.45)
    simple_material("M_Camera_Dark", rgb(0.05, 0.05, 0.06), 0.25, 0.4)
    simple_material("M_Red_Body", rgb(0.62, 0.05, 0.05), 0.35, 0.2)

    emission_material("M_LED_White", (0.88, 0.94, 1.0, 1.0), 10.0)
    emission_material("M_Wall_Light", (1.0, 0.78, 0.55, 1.0), 7.0)
    emission_material("M_Clock_Amber", (1.0, 0.52, 0.10, 1.0), 5.0)
    emission_material("M_Tunnel_Blue", (0.20, 0.45, 1.0, 1.0), 8.0)
    emission_material("M_Signal_Red", (1.0, 0.05, 0.03, 1.0), 14.0)
    emission_material("M_Exit_Green", (0.15, 0.95, 0.35, 1.0), 5.0)

    # Billboard panel with a neutral vertical gradient
    material = bpy.data.materials.new("M_Billboard_Panel")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (500, 0)
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (250, 0)
    emission.inputs["Strength"].default_value = 0.9
    coords = tree.nodes.new("ShaderNodeTexCoord")
    coords.location = (-600, 0)
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    separate.location = (-400, 0)
    tree.links.new(coords.outputs["Generated"], separate.inputs["Vector"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-150, 0)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.62, 0.70, 0.84, 1.0)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (1.0, 0.99, 0.95, 1.0)
    tree.links.new(separate.outputs["Z"], ramp.inputs["Fac"])
    tree.links.new(ramp.outputs["Color"], emission.inputs["Color"])
    tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    MAT["M_Billboard_Panel"] = material

    # Mosaic materials
    mosaic_colors = [
        ("M_Mosaic_Snow", rgb(0.93, 0.95, 0.96), 0.32),
        ("M_Mosaic_Snow_Shade", rgb(0.72, 0.78, 0.84), 0.34),
        ("M_Mosaic_Rock_Light", rgb(0.46, 0.53, 0.61), 0.36),
        ("M_Mosaic_Rock_Mid", rgb(0.30, 0.36, 0.44), 0.38),
        ("M_Mosaic_Rock_Dark", rgb(0.18, 0.22, 0.28), 0.40),
        ("M_Mosaic_Brown", rgb(0.34, 0.24, 0.17), 0.42),
        ("M_Mosaic_Brown_Light", rgb(0.50, 0.36, 0.25), 0.42),
    ]
    for entry in mosaic_colors:
        material = simple_material(entry[0], entry[1], 0.62)

    # Sky gradient of the mosaic
    material = bpy.data.materials.new("M_Mosaic_Sky")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new("ShaderNodeOutputMaterial")
    output.location = (500, 0)
    shader = tree.nodes.new("ShaderNodeBsdfPrincipled")
    shader.location = (250, 0)
    shader.inputs["Roughness"].default_value = 0.55
    tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    coords = tree.nodes.new("ShaderNodeTexCoord")
    coords.location = (-600, 0)
    separate = tree.nodes.new("ShaderNodeSeparateXYZ")
    separate.location = (-400, 0)
    tree.links.new(coords.outputs["Generated"], separate.inputs["Vector"])
    ramp = tree.nodes.new("ShaderNodeValToRGB")
    ramp.location = (-150, 0)
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = rgb(0.70, 0.84, 0.92)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = rgb(0.10, 0.28, 0.60)
    tree.links.new(separate.outputs["Z"], ramp.inputs["Fac"])
    tree.nodes.remove(shader)
    emission = tree.nodes.new("ShaderNodeEmission")
    emission.location = (250, 0)
    emission.inputs["Strength"].default_value = 0.9
    tree.links.new(ramp.outputs["Color"], emission.inputs["Color"])
    tree.links.new(emission.outputs["Emission"], output.inputs["Surface"])
    MAT["M_Mosaic_Sky"] = material


# ---------------------------------------------------------------------------
# Shell
# ---------------------------------------------------------------------------

def build_shell():
    collection = COL["Shell"]
    max_angle = math.asin(HALF_WIDTH / VAULT_RADIUS)
    steps = VAULT_SEGMENTS
    inner_verts = []
    outer_verts = []
    for index in range(steps + 1):
        angle = -max_angle + 2.0 * max_angle * index / steps
        x_in = VAULT_RADIUS * math.sin(angle)
        z_in = VAULT_CENTER_Z + VAULT_RADIUS * math.cos(angle)
        x_out = (VAULT_RADIUS + VAULT_THICKNESS) * math.sin(angle)
        z_out = VAULT_CENTER_Z + (VAULT_RADIUS + VAULT_THICKNESS) * math.cos(angle)
        inner_verts.append((x_in, z_in))
        outer_verts.append((x_out, z_out))

    y0 = -STATION_HALF_LENGTH
    y1 = STATION_HALF_LENGTH
    verts = []
    for index in range(steps + 1):
        verts.append((inner_verts[index][0], y0, inner_verts[index][1]))
        verts.append((inner_verts[index][0], y1, inner_verts[index][1]))
    offset = len(verts)
    for index in range(steps + 1):
        verts.append((outer_verts[index][0], y0, outer_verts[index][1]))
        verts.append((outer_verts[index][0], y1, outer_verts[index][1]))

    faces = []
    for index in range(steps):
        a = 2 * index
        faces.append((a, a + 1, a + 3, a + 2))
    for index in range(steps):
        a = offset + 2 * index
        faces.append((a + 2, a + 3, a + 1, a))
    for index in range(steps):
        a = 2 * index
        b = offset + 2 * index
        faces.append((a, a + 2, b + 2, b))
        faces.append((a + 1, b + 1, b + 3, a + 3))
    faces.append((0, offset, offset + 1, 1))
    last = 2 * steps
    faces.append((last, last + 1, offset + last + 1, offset + last))
    vault = add_mesh("Vault", verts, faces, [MAT["M_Vault_White"]], collection,
                     smooth=True)
    print("Vault: apex Z = %.3f, radius = %.3f" % (VAULT_APEX_Z, VAULT_RADIUS))

    # Thin transverse stainless steel rib seams on the vault
    rib_verts = []
    rib_faces = []
    rib_radius = VAULT_RADIUS - 0.006
    for rib_y in VAULT_RIBS_Y:
        base = len(rib_verts)
        for index in range(steps + 1):
            angle = -max_angle + 2.0 * max_angle * index / steps
            x = rib_radius * math.sin(angle)
            z = VAULT_CENTER_Z + rib_radius * math.cos(angle)
            rib_verts.append((x, rib_y - 0.02, z))
            rib_verts.append((x, rib_y + 0.02, z))
        for index in range(steps):
            a = base + 2 * index
            rib_faces.append((a, a + 1, a + 3, a + 2))
    ribs = add_mesh("Vault_Ribs", rib_verts, rib_faces, [MAT["M_Steel"]], collection,
                    smooth=True)
    # The ribs are almost flush, so they must not shade the vault surface
    ribs.visible_shadow = False


# ---------------------------------------------------------------------------
# Platforms
# ---------------------------------------------------------------------------

def add_rhombus(name, center_x, center_y, half_diagonal, z, material):
    verts = [
        (center_x, center_y - half_diagonal, z),
        (center_x + half_diagonal, center_y, z),
        (center_x, center_y + half_diagonal, z),
        (center_x - half_diagonal, center_y, z),
        (center_x, center_y - half_diagonal, z - 0.01),
        (center_x + half_diagonal, center_y, z - 0.01),
        (center_x, center_y + half_diagonal, z - 0.01),
        (center_x - half_diagonal, center_y, z - 0.01),
    ]
    faces = [
        (0, 1, 2, 3),
        (7, 6, 5, 4),
        (0, 4, 5, 1),
        (1, 5, 6, 2),
        (2, 6, 7, 3),
        (3, 7, 4, 0),
    ]
    return add_mesh(name, verts, faces, [material], COL["Platforms"])


def build_platforms():
    collection = COL["Platforms"]
    top = PLATFORM_HEIGHT
    for side in (-1, 1):
        if side < 0:
            label = "L"
            center_x = -(HALF_WIDTH + PLATFORM_INNER_EDGE) / 2.0
            name = "Platform_Left"
        else:
            label = "R"
            center_x = (HALF_WIDTH + PLATFORM_INNER_EDGE) / 2.0
            name = "Platform_Right"
        add_box(name, (PLATFORM_WIDTH, PLATFORM_LENGTH, PLATFORM_HEIGHT + 0.2),
                (center_x, 0.0, (PLATFORM_HEIGHT - 0.2) / 2.0),
                MAT["M_Floor_Granite"], collection)

        # Light granite strip along the platform centre
        add_box("Platform_Center_" + label,
                (CENTER_STRIP_WIDTH, PLATFORM_LENGTH, 0.006),
                (center_x, 0.0, top + 0.003),
                MAT["M_Floor_Light"], collection)

        # Tactile strip and light granite border at the platform edge
        edge_x = side * (PLATFORM_INNER_EDGE + TACTILE_WIDTH / 2.0)
        add_box("Tactile_Strip_" + label, (TACTILE_WIDTH, PLATFORM_LENGTH, 0.008),
                (edge_x, 0.0, top + 0.004), MAT["M_Tactile_Yellow"], collection)
        border_x = side * (PLATFORM_INNER_EDGE + TACTILE_WIDTH + GRANITE_BORDER_WIDTH / 2.0)
        add_box("Platform_Border_" + label,
                (GRANITE_BORDER_WIDTH, PLATFORM_LENGTH, 0.006),
                (border_x, 0.0, top + 0.003), MAT["M_Granite_Light"], collection)

        # Terracotta rhombus inlay in every bay, with a grey-white border
        border_positions = []
        terracotta_positions = []
        inlay_x = side * (HALF_WIDTH - 1.1)
        for bay in range(BAY_COUNT):
            bay_start = -PLATFORM_HALF_LENGTH + bay * BAY_MODULE
            inlay_y = bay_start + PANEL_WIDTH / 2.0
            border_positions.append((inlay_x, inlay_y))
            terracotta_positions.append((inlay_x, inlay_y))
        for index in range(len(border_positions)):
            point = border_positions[index]
            add_rhombus("Rhombus_Border_%s_%02d" % (label, index + 1),
                        point[0], point[1],
                        RHOMBUS_DIAGONAL / 2.0 + RHOMBUS_BORDER,
                        top + 0.005, MAT["M_Granite_Light"])
            point = terracotta_positions[index]
            add_rhombus("Rhombus_Terracotta_%s_%02d" % (label, index + 1),
                        point[0], point[1], RHOMBUS_DIAGONAL / 2.0,
                        top + 0.007, MAT["M_Terracotta"])

        # Platform face toward the tracks, grey-white tiles
        face_x = side * PLATFORM_INNER_EDGE
        add_box("Platform_Face_" + label, (0.03, PLATFORM_LENGTH, PLATFORM_HEIGHT + 0.2),
                (face_x, 0.0, (PLATFORM_HEIGHT - 0.2) / 2.0),
                MAT["M_Tile_Light_V"], collection)


# ---------------------------------------------------------------------------
# Tracks
# ---------------------------------------------------------------------------

def rail_profile():
    return [
        (-0.075, -0.16), (0.075, -0.16), (0.075, -0.125), (0.011, -0.105),
        (0.011, -0.045), (0.035, -0.030), (0.035, 0.0), (-0.035, 0.0),
        (-0.035, -0.030), (-0.011, -0.045), (-0.011, -0.105), (-0.075, -0.125),
    ]


def build_tracks():
    collection = COL["Tracks"]
    total_length = 2.0 * (STATION_HALF_LENGTH + TUNNEL_LENGTH)

    add_box("Track_Bed", (TRACK_ZONE_WIDTH, total_length, 0.25),
            (0.0, 0.0, TRACK_BED_Z - 0.125), MAT["M_Concrete"], collection)
    add_box("Track_Center_Strip", (2.7, total_length, 0.06),
            (0.0, 0.0, TRACK_BED_Z + 0.03), MAT["M_Concrete"], collection)

    for track in (1, 2):
        if track == 1:
            sign = -1.0
            tag = "T1"
        else:
            sign = 1.0
            tag = "T2"
        axis_x = sign * TRACK_AXIS_X

        # Concrete sleepers, built once and repeated with an Array modifier
        sleeper = add_box("Sleepers_" + tag, (2.4, 0.26, 0.12),
                          (axis_x, -STATION_HALF_LENGTH - TUNNEL_LENGTH, TRACK_BED_Z + 0.06),
                          MAT["M_Sleeper_Concrete"], collection)
        modifier = sleeper.modifiers.new("Array", "ARRAY")
        modifier.count = int(total_length / SLEEPER_STEP) + 1
        modifier.use_relative_offset = False
        modifier.use_constant_offset = True
        modifier.constant_offset_displace = (0.0, SLEEPER_STEP, 0.0)

        add_profile_prism("Rail_%s_Outer" % tag, rail_profile(),
                          axis_x + sign * RAIL_HALF_GAUGE - 0.075,
                          axis_x + sign * RAIL_HALF_GAUGE + 0.075,
                          MAT["M_Rail_Steel"], collection)
        add_profile_prism("Rail_%s_Inner" % tag, rail_profile(),
                          axis_x - sign * RAIL_HALF_GAUGE - 0.075,
                          axis_x - sign * RAIL_HALF_GAUGE + 0.075,
                          MAT["M_Rail_Steel"], collection)

        # Yellow contact rail cover on the inner side, toward the station centre
        cover_x = axis_x - sign * CONTACT_COVER_OFFSET
        add_box("ContactCover_" + tag,
                (CONTACT_COVER_WIDTH, 2.0 * STATION_HALF_LENGTH, CONTACT_COVER_HEIGHT),
                (cover_x, 0.0, CONTACT_COVER_TOP_Z - CONTACT_COVER_HEIGHT / 2.0),
                MAT["M_Contact_Cover"], collection)
        add_box("ContactRail_" + tag,
                (0.07, 2.0 * STATION_HALF_LENGTH, 0.14),
                (cover_x, 0.0, CONTACT_COVER_TOP_Z - CONTACT_COVER_HEIGHT - 0.07),
                MAT["M_Rail_Steel"], collection)
        bracket = add_box("ContactBracket_" + tag, (0.07, 0.09, 0.36),
                          (cover_x, -STATION_HALF_LENGTH, CONTACT_COVER_TOP_Z - 0.18),
                          MAT["M_Steel"], collection)
        modifier = bracket.modifiers.new("Array", "ARRAY")
        modifier.count = int(2.0 * STATION_HALF_LENGTH / BRACKET_STEP) + 1
        modifier.use_relative_offset = False
        modifier.use_constant_offset = True
        modifier.constant_offset_displace = (0.0, BRACKET_STEP, 0.0)


# ---------------------------------------------------------------------------
# Walls
# ---------------------------------------------------------------------------

def pilaster_positions():
    positions = []
    for bay in range(BAY_COUNT):
        bay_start = -PLATFORM_HALF_LENGTH + bay * BAY_MODULE
        positions.append(bay_start + PANEL_WIDTH + PILASTER_WIDTH / 2.0)
        positions.append(bay_start + PANEL_WIDTH + PILASTER_WIDTH
                         + NICHE_WIDTH + PILASTER_WIDTH / 2.0)
    return positions


def build_walls():
    collection = COL["Walls"]
    light = MAT["M_Marble_Light"]
    green = MAT["M_Marble_Green"]
    disc_mesh = add_cylinder_mesh("WallLight_Mesh", WALL_LIGHT_DIAMETER / 2.0, 0.03)
    disc_mesh.materials.append(MAT["M_Wall_Light"])

    for side in (-1, 1):
        if side < 0:
            label = "L"
        else:
            label = "R"
        wall_x = side * HALF_WIDTH
        inward = -side

        # Structural backing, light marble below the cornice, white above
        add_box("Wall_" + label + "_Body",
                (0.3, 2.0 * STATION_HALF_LENGTH, CORNICE_TOP - PLATFORM_HEIGHT),
                (wall_x + side * 0.15, 0.0, (PLATFORM_HEIGHT + CORNICE_TOP) / 2.0),
                light, collection)
        add_box("Wall_" + label + "_Upper",
                (0.3, 2.0 * STATION_HALF_LENGTH, WALL_TOP_Z - CORNICE_TOP),
                (wall_x + side * 0.15, 0.0, (CORNICE_TOP + WALL_TOP_Z) / 2.0),
                MAT["M_Wall_White"], collection)

        # Plinth
        add_box("Plinth_" + label,
                (0.06, PLATFORM_LENGTH, PLINTH_HEIGHT),
                (wall_x + inward * 0.03, 0.0, PLATFORM_HEIGHT + PLINTH_HEIGHT / 2.0),
                green, collection)

        # Marble panels and dark green pilasters
        panel_boxes = []
        pilaster_boxes = []
        niche_frames = []
        for bay in range(BAY_COUNT):
            bay_start = -PLATFORM_HALF_LENGTH + bay * BAY_MODULE
            panel_center_y = bay_start + PANEL_WIDTH / 2.0
            panel_boxes.append(((wall_x + inward * 0.02, panel_center_y,
                                 (PLATFORM_HEIGHT + PLINTH_HEIGHT + MAIN_ZONE_TOP) / 2.0),
                                (0.04, PANEL_WIDTH - 0.02,
                                 MAIN_ZONE_TOP - PLATFORM_HEIGHT - PLINTH_HEIGHT)))
            niche_center_y = bay_start + PANEL_WIDTH + PILASTER_WIDTH + NICHE_WIDTH / 2.0
            frame_height = BILLBOARD_HEIGHT + 0.18
            frame_z = BILLBOARD_BOTTOM_Z + BILLBOARD_HEIGHT / 2.0
            frame_half_y = BILLBOARD_WIDTH / 2.0 + 0.06
            niche_frames.append(((wall_x + inward * 0.06, niche_center_y,
                                  frame_z + frame_height / 2.0),
                                 (0.12, 2.0 * frame_half_y, 0.07)))
            niche_frames.append(((wall_x + inward * 0.06, niche_center_y,
                                  frame_z - frame_height / 2.0),
                                 (0.12, 2.0 * frame_half_y, 0.07)))
            niche_frames.append(((wall_x + inward * 0.06, niche_center_y - frame_half_y,
                                  frame_z),
                                 (0.12, 0.07, frame_height)))
            niche_frames.append(((wall_x + inward * 0.06, niche_center_y + frame_half_y,
                                  frame_z),
                                 (0.12, 0.07, frame_height)))
        for position in pilaster_positions():
            pilaster_boxes.append(((wall_x + inward * 0.03, position,
                                    (PLATFORM_HEIGHT + PLINTH_HEIGHT + MAIN_ZONE_TOP) / 2.0),
                                   (0.06, PILASTER_WIDTH,
                                    MAIN_ZONE_TOP - PLATFORM_HEIGHT - PLINTH_HEIGHT)))
        add_boxes("Wall_Panels_" + label, panel_boxes, [light], collection)
        add_boxes("Wall_Pilasters_" + label, pilaster_boxes, [green], collection)
        add_boxes("Billboard_Niches_" + label, niche_frames, [green], collection)

        # Cornice band with the station name
        add_box("Wall_Cornice_" + label,
                (0.1, PLATFORM_LENGTH, CORNICE_TOP - MAIN_ZONE_TOP),
                (wall_x + inward * 0.05, 0.0, (MAIN_ZONE_TOP + CORNICE_TOP) / 2.0),
                green, collection)
        if side < 0:
            text_rotation = (math.pi / 2.0, 0.0, math.pi / 2.0)
            text_x = wall_x + inward * 0.11
        else:
            text_rotation = (math.pi / 2.0, 0.0, -math.pi / 2.0)
            text_x = wall_x + inward * 0.11
        add_text("Name_" + label, STATION_NAME, NAME_LETTER_HEIGHT / 0.72,
                 (text_x, 0.0, (MAIN_ZONE_TOP + CORNICE_TOP) / 2.0),
                 text_rotation, MAT["M_Bronze"], collection)

        # Round wall lights on every pilaster
        index = 0
        for position in pilaster_positions():
            index = index + 1
            add_linked("WallLight_%s_%02d" % (label, index), disc_mesh,
                       (wall_x + inward * 0.075, position, WALL_LIGHT_HEIGHT),
                       (0.0, math.pi / 2.0, 0.0), COL["Lighting"])


# ---------------------------------------------------------------------------
# End zones
# ---------------------------------------------------------------------------

def mountain_height(x):
    peaks = [
        (-2.20, 0.95, 1.90),
        (-0.30, 0.70, 1.50),
        (1.80, 0.60, 1.40),
        (3.60, 0.68, 0.95),
        (-3.95, 0.55, 1.10),
        (4.55, 0.44, 0.60),
        (-4.55, 0.40, 0.60),
    ]
    height = 0.36 + 0.08 * math.sin(x * 1.3)
    for peak in peaks:
        distance = abs(x - peak[0])
        if distance < peak[2]:
            value = peak[1] * (1.0 - distance / peak[2]) ** 1.25
            if value > height:
                height = value
    return height


def mosaic_material_index(height_above_bottom, seed_value):
    # height is measured from the bottom of the panel, so the snow line and
    # the rock bands run parallel to the horizon, as in a real mosaic
    generator = random.Random(seed_value)
    if height_above_bottom > 1.78:
        return 0
    if height_above_bottom > 1.50:
        if generator.random() < 0.6:
            return 0
        return 1
    if height_above_bottom > 1.16:
        if generator.random() < 0.5:
            return 1
        return 2
    if height_above_bottom > 0.80:
        if generator.random() < 0.5:
            return 2
        return 3
    if height_above_bottom > 0.48:
        if generator.random() < 0.5:
            return 3
        return 6
    if generator.random() < 0.5:
        return 5
    return 6


def build_mosaic():
    collection = COL["EndZones"]
    wall_face_y = STATION_HALF_LENGTH
    mosaic_y = wall_face_y - 0.04
    sky_y = wall_face_y - 0.015
    bottom = MOSAIC_BOTTOM_Z

    # Sky panel behind the mountains, top edge follows the vault arc
    steps = 48
    verts = []
    faces = []
    for index in range(steps + 1):
        x = -MOSAIC_HALF + 2.0 * MOSAIC_HALF * index / steps
        top = vault_z(x) - 0.26
        verts.append((x, sky_y, bottom))
        verts.append((x, sky_y, top))
    for index in range(steps):
        a = 2 * index
        faces.append((a, a + 2, a + 3, a + 1))
    add_mesh("Mosaic_Sky_A", verts, faces, [MAT["M_Mosaic_Sky"]], collection)

    # Vertical strips, their top edges form the mountain silhouette
    generator = random.Random(20250501)
    boxes = []
    box_mats = []
    x = -MOSAIC_HALF
    index = 0
    while x < MOSAIC_HALF - 0.02:
        width = generator.uniform(0.08, 0.10)
        x_end = x + width
        center = x + width / 2.0
        limit = vault_z(center) - 0.26 - bottom
        height = mountain_height(center) * 0.94 * limit
        height = height + generator.uniform(-0.012, 0.012)
        if height < 0.07:
            height = 0.07
        if height > limit:
            height = limit
        relief = generator.uniform(0.0, 0.008)
        center_y = mosaic_y - relief
        # Each strip is split into short pieces, so the colour follows the height
        pieces = int(height / 0.28) + 1
        piece_height = height / pieces
        for piece in range(pieces):
            z0 = bottom + piece * piece_height
            z_center = z0 + piece_height / 2.0
            boxes.append(((center, center_y, z_center),
                          (width * 1.07, 0.05, piece_height * 1.03)))
            box_mats.append(mosaic_material_index(z_center - bottom,
                                                  (index * 31 + piece) * 7919 + 13))
        x = x_end
        index = index + 1
    materials = [
        MAT["M_Mosaic_Snow"], MAT["M_Mosaic_Snow_Shade"],
        MAT["M_Mosaic_Rock_Light"], MAT["M_Mosaic_Rock_Mid"],
        MAT["M_Mosaic_Rock_Dark"], MAT["M_Mosaic_Brown"],
        MAT["M_Mosaic_Brown_Light"],
    ]
    add_boxes("Mosaic_A", boxes, materials, collection, box_mats=box_mats)


def bird_mesh(name):
    outline = [
        (-0.55, 0.03), (-0.34, 0.22), (-0.12, 0.07), (0.0, 0.15),
        (0.12, 0.07), (0.34, 0.22), (0.55, 0.03), (0.30, 0.0),
        (0.10, -0.05), (0.0, 0.0), (-0.10, -0.05), (-0.30, 0.0),
    ]
    depth = 0.065
    verts = []
    for point in outline:
        verts.append((point[0], -depth / 2.0, point[1]))
    for point in outline:
        verts.append((point[0], depth / 2.0, point[1]))
    count = len(outline)
    faces = []
    for index in range(count):
        nxt = (index + 1) % count
        faces.append((index, nxt, count + nxt, count + index))
    faces.append(tuple(range(count - 1, -1, -1)))
    faces.append(tuple(range(count, 2 * count)))
    return add_mesh(name, verts, faces, [MAT["M_Bronze"]], COL["EndZones"])


def build_stairs():
    collection = COL["EndZones"]
    profile = [(PLATFORM_HALF_LENGTH, PLATFORM_HEIGHT)]
    for riser in range(STAIR_RISERS):
        y_riser = PLATFORM_HALF_LENGTH + riser * STAIR_TREAD
        if y_riser > STATION_HALF_LENGTH:
            y_riser = STATION_HALF_LENGTH
        z_top = PLATFORM_HEIGHT + (riser + 1) * STAIR_RISE
        profile.append((y_riser, z_top))
        y_tread = PLATFORM_HALF_LENGTH + (riser + 1) * STAIR_TREAD
        if y_tread > STATION_HALF_LENGTH:
            y_tread = STATION_HALF_LENGTH
        if y_tread > y_riser + 0.001:
            profile.append((y_tread, z_top))
    profile.append((STATION_HALF_LENGTH, PLATFORM_HEIGHT))

    for index in (1, 2):
        if index == 1:
            x_outer = -HALF_WIDTH
            x_inner = -STAIR_INNER_X
        else:
            x_outer = STAIR_INNER_X
            x_inner = HALF_WIDTH
        add_profile_prism("Stair_%02d_A" % index, profile, x_outer, x_inner,
                          MAT["M_Granite_Light"], collection)

        # Yellow nosing stripes on the first and the last step
        add_box("Stair_Stripe_%02d_A_01" % index, (STAIR_WIDTH, 0.06, 0.01),
                ((x_outer + x_inner) / 2.0, PLATFORM_HALF_LENGTH + 0.05,
                 PLATFORM_HEIGHT + STAIR_RISE + 0.004),
                MAT["M_Tactile_Yellow"], collection)
        add_box("Stair_Stripe_%02d_A_02" % index, (STAIR_WIDTH, 0.06, 0.01),
                ((x_outer + x_inner) / 2.0,
                 PLATFORM_HALF_LENGTH + STAIR_RUN - 0.12,
                 STAIR_TOP_Z + 0.004),
                MAT["M_Tactile_Yellow"], collection)

        # Steel handrail on the wall side
        angle = math.atan(STAIR_RISE / STAIR_TREAD)
        length = math.sqrt(STAIR_RUN * STAIR_RUN + STAIR_RISE_TOTAL * STAIR_RISE_TOTAL)
        rail_mesh = add_cylinder_mesh("Handrail_Mesh_%02d" % index, 0.024, length, 16)
        rail_mesh.materials.append(MAT["M_Steel"])
        if index == 1:
            rail_x = -HALF_WIDTH + 0.14
        else:
            rail_x = HALF_WIDTH - 0.14
        add_linked("Handrail_%02d_A" % index, rail_mesh,
                   (rail_x, PLATFORM_HALF_LENGTH + STAIR_RUN / 2.0,
                    PLATFORM_HEIGHT + STAIR_RISE_TOTAL / 2.0 + 0.95),
                   (-(math.pi / 2.0 - angle), 0.0, 0.0), collection)
        for post_index in (1, 2, 3):
            post_y = PLATFORM_HALF_LENGTH + STAIR_RUN * post_index / 4.0
            step = int((post_y - PLATFORM_HALF_LENGTH) / STAIR_TREAD)
            step_z = PLATFORM_HEIGHT + (step + 1) * STAIR_RISE
            post_mesh = add_cylinder_mesh("HandrailPost_Mesh_%02d_%02d" % (index, post_index),
                                          0.018, 0.85, 12)
            post_mesh.materials.append(MAT["M_Steel"])
            add_linked("HandrailPost_%02d_A_%02d" % (index, post_index), post_mesh,
                       (rail_x, post_y, step_z + 0.42), (0.0, 0.0, 0.0), collection)

        # Solid dark green marble wall between the stair and the track zone
        if index == 1:
            wall_center = -STAIR_INNER_X + INNER_WALL_THICK / 2.0
            gap_center = -(STAIR_INNER_X - INNER_WALL_THICK + PLATFORM_INNER_EDGE) / 2.0
        else:
            wall_center = STAIR_INNER_X - INNER_WALL_THICK / 2.0
            gap_center = (STAIR_INNER_X - INNER_WALL_THICK + PLATFORM_INNER_EDGE) / 2.0
        add_box("InnerWall_%02d_A" % index,
                (INNER_WALL_THICK, STAIR_RUN, WALL_TOP_Z - PLATFORM_HEIGHT),
                (wall_center, PLATFORM_HALF_LENGTH + STAIR_RUN / 2.0,
                 (PLATFORM_HEIGHT + WALL_TOP_Z) / 2.0),
                MAT["M_Marble_Green"], collection)
        # Thin stainless reveals break the long marble wall
        if index == 1:
            seam_x = wall_center + INNER_WALL_THICK / 2.0 - 0.01
        else:
            seam_x = wall_center - INNER_WALL_THICK / 2.0 + 0.01
        for seam in (1, 2, 3):
            seam_y = PLATFORM_HALF_LENGTH + STAIR_RUN * seam / 4.0
            add_box("InnerWall_Seam_%02d_A_%02d" % (index, seam),
                    (0.02, 0.03, WALL_TOP_Z - PLATFORM_HEIGHT - 0.2),
                    (seam_x, seam_y, (PLATFORM_HEIGHT + WALL_TOP_Z) / 2.0),
                    MAT["M_Steel"], collection)

        # Floor strip between the inner wall and the track zone, closes the box
        gap_width = STAIR_INNER_X - INNER_WALL_THICK - PLATFORM_INNER_EDGE
        add_box("EndZone_Floor_%02d_A" % index, (gap_width, STAIR_RUN, PLATFORM_HEIGHT),
                (gap_center, PLATFORM_HALF_LENGTH + STAIR_RUN / 2.0,
                 PLATFORM_HEIGHT / 2.0), MAT["M_Concrete"], collection)


def build_end_wall():
    collection = COL["EndZones"]
    wall_y = STATION_HALF_LENGTH + END_WALL_THICK / 2.0
    half_pier = PORTAL_WIDTH / 2.0 + PIER_WIDTH
    height = WALL_TOP_Z - TRACK_BED_Z

    # Side panels under the lunette, light marble with dark green accents
    add_box("EndWall_A_01", (HALF_WIDTH - half_pier, END_WALL_THICK, height),
            (-(HALF_WIDTH + half_pier) / 2.0, wall_y,
             (WALL_TOP_Z + TRACK_BED_Z) / 2.0), MAT["M_Marble_Light"], collection)
    add_box("EndWall_A_02", (HALF_WIDTH - half_pier, END_WALL_THICK, height),
            ((HALF_WIDTH + half_pier) / 2.0, wall_y,
             (WALL_TOP_Z + TRACK_BED_Z) / 2.0), MAT["M_Marble_Light"], collection)

    # Dark green piers on both sides of the portal
    for index in (1, 2):
        if index == 1:
            pier_x = -(PORTAL_WIDTH / 2.0 + PIER_WIDTH / 2.0)
        else:
            pier_x = PORTAL_WIDTH / 2.0 + PIER_WIDTH / 2.0
        add_box("Portal_Pier_%02d_A" % index, (PIER_WIDTH, END_WALL_THICK + 0.06, height),
                (pier_x, wall_y, (WALL_TOP_Z + TRACK_BED_Z) / 2.0),
                MAT["M_Marble_Green"], collection)

    # Lintel above the portal
    add_box("Portal_Lintel_A", (PORTAL_WIDTH + 2.0 * PIER_WIDTH,
                                END_WALL_THICK + 0.06,
                                WALL_TOP_Z - PORTAL_TOP_Z),
            (0.0, wall_y, (WALL_TOP_Z + PORTAL_TOP_Z) / 2.0),
            MAT["M_Marble_Green"], collection)

    # Plinth and dark accents on the end wall side panels
    add_box("EndWall_A_Plinth_01", (HALF_WIDTH - half_pier, 0.06, PLINTH_HEIGHT),
            (-(HALF_WIDTH + half_pier) / 2.0, STATION_HALF_LENGTH - 0.03,
             PLATFORM_HEIGHT + PLINTH_HEIGHT / 2.0), MAT["M_Marble_Green"], collection)
    add_box("EndWall_A_Plinth_02", (HALF_WIDTH - half_pier, 0.06, PLINTH_HEIGHT),
            ((HALF_WIDTH + half_pier) / 2.0, STATION_HALF_LENGTH - 0.03,
             PLATFORM_HEIGHT + PLINTH_HEIGHT / 2.0), MAT["M_Marble_Green"], collection)
    add_box("EndWall_A_Strip_01", (0.4, 0.06, CORNICE_TOP - PLATFORM_HEIGHT - PLINTH_HEIGHT),
            (-(HALF_WIDTH + half_pier) / 2.0, STATION_HALF_LENGTH - 0.03,
             (PLATFORM_HEIGHT + PLINTH_HEIGHT + CORNICE_TOP) / 2.0),
            MAT["M_Marble_Green"], collection)
    add_box("EndWall_A_Strip_02", (0.4, 0.06, CORNICE_TOP - PLATFORM_HEIGHT - PLINTH_HEIGHT),
            ((HALF_WIDTH + half_pier) / 2.0, STATION_HALF_LENGTH - 0.03,
             (PLATFORM_HEIGHT + PLINTH_HEIGHT + CORNICE_TOP) / 2.0),
            MAT["M_Marble_Green"], collection)

    # Lunette: dark green marble above the lintel, openings at the stairs
    boxes = []
    steps = 48
    for index in range(steps):
        x0 = -HALF_WIDTH + STATION_WIDTH * index / steps
        center = x0 + STATION_WIDTH / (2.0 * steps)
        top = vault_z(center) - 0.02
        if abs(center) < GALLERY_OPENING_HALF:
            bottom = WALL_TOP_Z
            if top - bottom > 0.02:
                boxes.append(((center, wall_y, (top + bottom) / 2.0),
                              (STATION_WIDTH / steps + 0.01, END_WALL_THICK, top - bottom)))
    add_boxes("EndWall_A_Lunette", boxes, [MAT["M_Marble_Green"]], collection)

    # Narrow band under the stair openings
    for index in (1, 2):
        if index == 1:
            center = -(HALF_WIDTH + GALLERY_OPENING_HALF) / 2.0
        else:
            center = (HALF_WIDTH + GALLERY_OPENING_HALF) / 2.0
        add_box("EndWall_A_Band_%02d" % index,
                (HALF_WIDTH - GALLERY_OPENING_HALF, END_WALL_THICK,
                 STAIR_TOP_Z - WALL_TOP_Z),
                (center, wall_y, (STAIR_TOP_Z + WALL_TOP_Z) / 2.0),
                MAT["M_Marble_Green"], collection)


def build_gallery():
    collection = COL["EndZones"]
    center_y = (GALLERY_START_Y + GALLERY_END_Y) / 2.0

    add_box("Gallery_Floor_A", (STATION_WIDTH, GALLERY_DEPTH, 0.15),
            (0.0, center_y, STAIR_TOP_Z - 0.075),
            MAT["M_Granite_Light"], collection)
    add_box("Gallery_Ceiling_A", (STATION_WIDTH, GALLERY_DEPTH, 0.15),
            (0.0, center_y, GALLERY_CEIL_Z + 0.075),
            MAT["M_Wall_White"], collection)
    for index in (1, 2):
        if index == 1:
            x = -HALF_WIDTH - 0.125
        else:
            x = HALF_WIDTH + 0.125
        add_box("Gallery_Side_A_%02d" % index,
                (0.25, GALLERY_DEPTH, GALLERY_CEIL_Z - STAIR_TOP_Z),
                (x, center_y, (GALLERY_CEIL_Z + STAIR_TOP_Z) / 2.0),
                MAT["M_Wall_White"], collection)

    # Rear wall with two openings to the dead-end exit stubs
    rear_y = GALLERY_END_Y + 0.125
    stub_inner = STUB_CENTER_X - STUB_WIDTH / 2.0
    stub_outer = STUB_CENTER_X + STUB_WIDTH / 2.0
    full_height = GALLERY_CEIL_Z - STAIR_TOP_Z
    add_box("Gallery_Rear_A_01", (HALF_WIDTH - stub_outer, 0.25, full_height),
            ((HALF_WIDTH + stub_outer) / 2.0, rear_y,
             (GALLERY_CEIL_Z + STAIR_TOP_Z) / 2.0), MAT["M_Wall_White"], collection)
    add_box("Gallery_Rear_A_02", (HALF_WIDTH - stub_outer, 0.25, full_height),
            (-(HALF_WIDTH + stub_outer) / 2.0, rear_y,
             (GALLERY_CEIL_Z + STAIR_TOP_Z) / 2.0), MAT["M_Wall_White"], collection)
    add_box("Gallery_Rear_A_03", (2.0 * stub_inner, 0.25, full_height),
            (0.0, rear_y, (GALLERY_CEIL_Z + STAIR_TOP_Z) / 2.0),
            MAT["M_Wall_White"], collection)
    add_box("Gallery_Rear_A_04", (2.0 * stub_outer, 0.25,
                                  GALLERY_CEIL_Z - STUB_HEIGHT_TOP),
            (0.0, rear_y, (GALLERY_CEIL_Z + STUB_HEIGHT_TOP) / 2.0),
            MAT["M_Wall_White"], collection)

    # Dead-end exit stubs toward the vestibules
    for index in (1, 2):
        if index == 1:
            center_x = -STUB_CENTER_X
        else:
            center_x = STUB_CENTER_X
        stub_center_y = GALLERY_END_Y + STUB_LENGTH / 2.0
        add_box("Gallery_Stub_%02d_A_Floor" % index, (STUB_WIDTH, STUB_LENGTH, 0.15),
                (center_x, stub_center_y, STAIR_TOP_Z - 0.075),
                MAT["M_Granite_Light"], collection)
        add_box("Gallery_Stub_%02d_A_Ceiling" % index, (STUB_WIDTH, STUB_LENGTH, 0.15),
                (center_x, stub_center_y, STUB_HEIGHT_TOP + 0.075),
                MAT["M_Wall_White"], collection)
        add_box("Gallery_Stub_%02d_A_End" % index, (STUB_WIDTH, 0.25,
                                                    STUB_HEIGHT_TOP - STAIR_TOP_Z),
                (center_x, GALLERY_END_Y + STUB_LENGTH + 0.125,
                 (STUB_HEIGHT_TOP + STAIR_TOP_Z) / 2.0),
                MAT["M_Wall_White"], collection)
        for side in (-1, 1):
            add_box("Gallery_Stub_%02d_A_Side_%d" % (index, side),
                    (0.25, STUB_LENGTH, STUB_HEIGHT_TOP - STAIR_TOP_Z),
                    (center_x + side * (STUB_WIDTH / 2.0 + 0.125), stub_center_y,
                     (STUB_HEIGHT_TOP + STAIR_TOP_Z) / 2.0),
                    MAT["M_Wall_White"], collection)
        add_box("ExitSign_%02d_A" % index, (0.5, 0.04, 0.15),
                (center_x, GALLERY_END_Y - 0.03, STUB_HEIGHT_TOP - 0.2),
                MAT["M_Exit_Green"], collection)


def build_portal_tunnel():
    collection = COL["EndZones"]
    start_y = STATION_HALF_LENGTH
    end_y = STATION_HALF_LENGTH + TUNNEL_LENGTH
    z0 = TRACK_BED_Z - 0.1
    z1 = PORTAL_TOP_Z
    half = PORTAL_WIDTH / 2.0
    verts = [
        (-half, start_y, z0), (half, start_y, z0),
        (-half, start_y, z1), (half, start_y, z1),
        (-half, end_y, z0), (half, end_y, z0),
        (-half, end_y, z1), (half, end_y, z1),
    ]
    faces = [
        (0, 4, 6, 2),
        (1, 3, 7, 5),
        (2, 6, 7, 3),
        (0, 1, 5, 4),
        (4, 5, 7, 6),
    ]
    add_mesh("Tunnel_A", verts, faces, [MAT["M_Tunnel_Dark"]], collection)

    # Blue guide lights on the tunnel walls every 4 m
    for index in range(2):
        light_y = start_y + 4.0 + 4.0 * index
        for side in (-1, 1):
            x = side * (half - 0.01)
            quad = [
                (x, light_y - 0.06, 1.1), (x, light_y + 0.06, 1.1),
                (x, light_y + 0.06, 1.22), (x, light_y - 0.06, 1.22),
            ]
            if side < 0:
                faces_quad = [(0, 1, 2, 3)]
            else:
                faces_quad = [(3, 2, 1, 0)]
            add_mesh("Tunnel_Light_%s_%d_%d" % ("A", index, side), quad,
                     faces_quad, [MAT["M_Tunnel_Blue"]], collection)

    # Red signal at the far end of the tunnel
    signal_y = end_y - 0.1
    quad = [(0.9, signal_y, 1.4), (1.06, signal_y, 1.4),
            (1.06, signal_y, 1.56), (0.9, signal_y, 1.56)]
    add_mesh("Tunnel_Signal_A", quad, [(0, 1, 2, 3)],
             [MAT["M_Signal_Red"]], collection)


def build_end_details():
    collection = COL["EndZones"]
    # Bronze birds left of centre on the lintel
    for index in (1, 2, 3):
        if index == 1:
            x = -2.75
            tilt = 0.06
        elif index == 2:
            x = -1.60
            tilt = -0.05
        else:
            x = -0.45
            tilt = 0.04
        bird = bird_mesh("Bird_A_%02d" % index)
        bird.location = (x, STATION_HALF_LENGTH - 0.05, 4.98)
        bird.rotation_euler = (0.0, 0.0, tilt)

    # Amber clocks on both sides above the lintel
    for index in (1, 2):
        if index == 1:
            x = -3.85
        else:
            x = 3.85
        add_box("Clock_%02d_A_Frame" % index, (0.66, 0.05, 0.31),
                (x, STATION_HALF_LENGTH - 0.02, 5.16), MAT["M_Marble_Green"], collection)
        add_box("Clock_%02d_A" % index, (0.6, 0.04, 0.25),
                (x, STATION_HALF_LENGTH - 0.05, 5.16), MAT["M_Clock_Amber"], collection)


def mirror_end_zones():
    collection = COL["EndZones"]
    bpy.context.view_layer.update()
    rotation = Matrix.Rotation(math.pi, 4, "Z")
    for obj in list(collection.objects):
        if "mirror" in obj:
            continue
        duplicate = obj.copy()
        collection.objects.link(duplicate)
        name = obj.name.replace("_A", "_B")
        duplicate.name = name
        duplicate.matrix_world = rotation @ obj.matrix_world
        duplicate["mirror"] = True


def build_end_zones():
    build_end_wall()
    build_stairs()
    build_gallery()
    build_portal_tunnel()
    build_mosaic()
    build_end_details()
    mirror_end_zones()


# ---------------------------------------------------------------------------
# Lighting
# ---------------------------------------------------------------------------

def build_lighting():
    collection = COL["Lighting"]
    steps = 8

    # Continuous LED lines on the vault surface
    for side in (-1, 1):
        x_center = side * LED_X
        verts = []
        faces = []
        for index in range(steps + 1):
            x = x_center - LED_WIDTH / 2.0 + LED_WIDTH * index / steps
            z = vault_z(x) - 0.015
            verts.append((x, -PLATFORM_HALF_LENGTH, z))
            verts.append((x, PLATFORM_HALF_LENGTH, z))
        for index in range(steps):
            a = 2 * index
            faces.append((a, a + 1, a + 3, a + 2))
        if side < 0:
            name = "LED_Line_L"
        else:
            name = "LED_Line_R"
        add_mesh(name, verts, faces, [MAT["M_LED_White"]], collection)

    # Area lights under the LED lines
    index = 0
    for side in (-1, 1):
        for y in VAULT_LIGHT_Y:
            index = index + 1
            if side < 0:
                name = "Light_Vault_L_%02d" % index
            else:
                name = "Light_Vault_R_%02d" % index
            add_area_light(name, (side * LED_X, y, vault_z(side * LED_X) - 0.22),
                           (0.0, 0.0, 0.0), 9.0, 0.6, 320.0, (0.86, 0.93, 1.0))
        index = 0

    # Soft general fill over the centre of the station
    for counter in range(len(FILL_LIGHT_Y)):
        y = FILL_LIGHT_Y[counter]
        add_area_light("Light_Fill_%02d" % (counter + 1), (0.0, y, VAULT_APEX_Z - 0.3),
                       (0.0, 0.0, 0.0), 12.0, 2.5, 750.0, (1.0, 0.96, 0.90))

    # Wall wash lights toward the billboards
    for side in (-1, 1):
        if side < 0:
            rotation = (0.0, math.pi / 2.0, 0.0)
            label = "L"
        else:
            rotation = (0.0, -math.pi / 2.0, 0.0)
            label = "R"
        for counter in range(3):
            y = -35.0 + 35.0 * counter
            add_area_light("Light_Wall_%s_%02d" % (label, counter + 1),
                           (side * (HALF_WIDTH - 0.35), y, 2.6), rotation,
                           1.0, 18.0, 260.0, (1.0, 0.93, 0.84))

    # End zone lighting (mirrored together with the end zone geometry)
    for index in (1, 2):
        if index == 1:
            x = -STAIR_INNER_X - STAIR_WIDTH / 2.0
        else:
            x = STAIR_INNER_X + STAIR_WIDTH / 2.0
        add_area_light("Light_Stair_%02d_A" % index,
                       (x, PLATFORM_HALF_LENGTH + 4.5, 7.4),
                       (0.0, 0.0, 0.0), 3.0, 9.0, 420.0, (1.0, 0.95, 0.88))

    gallery_center = (GALLERY_START_Y + GALLERY_END_Y) / 2.0
    for index in (1, 2):
        if index == 1:
            x = -4.2
        else:
            x = 4.2
        add_area_light("Light_Gallery_%02d_A" % index,
                       (x, gallery_center, GALLERY_CEIL_Z - 0.15),
                       (0.0, 0.0, 0.0), 8.0, 3.0, 380.0, (1.0, 0.97, 0.92))
    for index in (1, 2):
        if index == 1:
            x = -STUB_CENTER_X
        else:
            x = STUB_CENTER_X
        add_area_light("Light_Stub_%02d_A" % index,
                       (x, GALLERY_END_Y + 1.5, STUB_HEIGHT_TOP - 0.15),
                       (0.0, 0.0, 0.0), 1.8, 1.8, 120.0, (1.0, 0.97, 0.92))

    add_area_light("Light_Tunnel_A", (0.0, STATION_HALF_LENGTH + 5.0, 4.0),
                   (0.0, 0.0, 0.0), 5.0, 4.0, 90.0, (0.55, 0.72, 1.0))

    # Light on the mosaic, the bronze birds and the lintel above the portal
    add_area_light("Light_Mosaic_A", (0.0, 58.8, 5.0),
                   (math.pi / 2.0, 0.0, 0.0), 8.0, 2.2, 520.0, (1.0, 0.95, 0.86))

    # Mirror stubs and tunnel lights to the other end of the station
    bpy.context.view_layer.update()
    for obj in list(collection.objects):
        if obj.name.endswith("_A") is False:
            continue
        if "mirror" in obj:
            continue
        duplicate = obj.copy()
        collection.objects.link(duplicate)
        duplicate.name = obj.name.replace("_A", "_B")
        duplicate.matrix_world = Matrix.Rotation(math.pi, 4, "Z") @ obj.matrix_world
        duplicate["mirror"] = True


# ---------------------------------------------------------------------------
# Props
# ---------------------------------------------------------------------------

def bench_mesh():
    verts = []
    faces = []
    box_mats = []
    boxes = []
    materials = [MAT["M_Steel"], MAT["M_Bench_Slat"]]
    # Frame legs
    for y in (-0.85, 0.85):
        boxes.append(((0.11, y, 0.21), (0.05, 0.05, 0.42), 0))
        boxes.append(((0.41, y, 0.21), (0.05, 0.05, 0.42), 0))
        boxes.append(((0.26, y, 0.06), (0.36, 0.05, 0.05), 0))
    # Seat slats
    for index in range(4):
        x = 0.10 + index * 0.10
        boxes.append(((x, 0.0, 0.43), (0.085, 1.9, 0.04), 1))
    # Backrest slats
    for index in range(3):
        z = 0.56 + index * 0.13
        boxes.append(((0.025, 0.0, z), (0.045, 1.9, 0.11), 1))
    for index in range(len(boxes)):
        box_geometry(verts, faces, boxes[index][0], boxes[index][1])
        for unused in range(6):
            box_mats.append(boxes[index][2])
    return add_mesh("BenchSrc", verts, faces, materials, COL["Props"],
                    face_mats=box_mats)


def billboard_meshes():
    frame_boxes = [
        ((0.01, 0.0, 0.725), (0.10, BILLBOARD_WIDTH, 0.05)),
        ((0.01, 0.0, -0.725), (0.10, BILLBOARD_WIDTH, 0.05)),
        ((0.01, -BILLBOARD_WIDTH / 2.0 + 0.025, 0.0), (0.10, 0.05, BILLBOARD_HEIGHT)),
        ((0.01, BILLBOARD_WIDTH / 2.0 - 0.025, 0.0), (0.10, 0.05, BILLBOARD_HEIGHT)),
    ]
    verts = []
    faces = []
    for box in frame_boxes:
        box_geometry(verts, faces, box[0], box[1])
    frame = add_mesh("BillboardFrameSrc", verts, faces, [MAT["M_Steel"]],
                     COL["Props"])
    panel = add_box("BillboardPanelSrc",
                    (0.03, BILLBOARD_WIDTH - 0.14, BILLBOARD_HEIGHT - 0.14),
                    (0.0, 0.0, 0.0), MAT["M_Billboard_Panel"], COL["Props"])
    return frame, panel


def build_props():
    collection = COL["Props"]
    bench = bench_mesh()
    frame, panel = billboard_meshes()

    for side in (-1, 1):
        if side < 0:
            label = "L"
            wall_x = -HALF_WIDTH
            rotation_z = 0.0
        else:
            label = "R"
            wall_x = HALF_WIDTH
            rotation_z = math.pi
        billboard_x = wall_x - side * 0.04
        billboard_z = BILLBOARD_BOTTOM_Z + BILLBOARD_HEIGHT / 2.0
        for bay in range(BILLBOARD_BAYS):
            bay_start = -PLATFORM_HALF_LENGTH + bay * BAY_MODULE
            niche_y = bay_start + PANEL_WIDTH + PILASTER_WIDTH + NICHE_WIDTH / 2.0
            add_linked("Billboard_%s_%02d" % (label, bay + 1), frame.data,
                       (billboard_x, niche_y, billboard_z), (0.0, 0.0, rotation_z),
                       collection)
            add_linked("BillboardPanel_%s_%02d" % (label, bay + 1), panel.data,
                       (billboard_x, niche_y, billboard_z), (0.0, 0.0, rotation_z),
                       collection)

        # Benches under every third billboard
        for index in range(BENCH_COUNT_PER_WALL):
            bay = BENCH_FIRST_BAY + index * BENCH_BAY_STEP
            bay_start = -PLATFORM_HALF_LENGTH + bay * BAY_MODULE
            bench_y = bay_start + PANEL_WIDTH + PILASTER_WIDTH + NICHE_WIDTH / 2.0
            add_linked("Bench_%s_%02d" % (label, index + 1), bench.data,
                       (wall_x, bench_y, PLATFORM_HEIGHT), (0.0, 0.0, rotation_z),
                       collection)
        bench.hide_render = True
        bench.hide_viewport = True
        panel.hide_render = True
        panel.hide_viewport = True

    # Dome CCTV cameras on the vault
    dome_mesh = bpy.data.meshes.new("CCTV_Mesh")
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=8, radius=0.11)
    bm.to_mesh(dome_mesh)
    bm.free()
    dome_mesh.materials.append(MAT["M_Camera_Dark"])
    for index in range(4):
        if index == 0:
            x, y = 2.0, 26.0
        elif index == 1:
            x, y = -2.0, 26.0
        elif index == 2:
            x, y = 2.0, -26.0
        else:
            x, y = -2.0, -26.0
        add_linked("CCTV_%02d" % (index + 1), dome_mesh,
                   (x, y, vault_z(x) - 0.16), (0.0, 0.0, 0.0), collection)

    # Fire extinguishers at the stair bases
    for end in (1, -1):
        for side in (-1, 1):
            cylinder = add_cylinder_mesh("Extinguisher_Mesh", 0.075, 0.55, 16)
            cylinder.materials.append(MAT["M_Red_Body"])
            add_linked("Extinguisher_%d_%d" % (end, side), cylinder,
                       (side * 7.3, end * 50.4, PLATFORM_HEIGHT + 0.275),
                       (0.0, 0.0, 0.0), collection)


# ---------------------------------------------------------------------------
# Cameras and render settings
# ---------------------------------------------------------------------------

def setup_cameras():
    collection = COL["Cameras"]
    for spec in CAMERAS:
        data = bpy.data.cameras.new(spec[0])
        data.lens = spec[3]
        data.clip_start = 0.05
        data.clip_end = 500.0
        obj = bpy.data.objects.new(spec[0], data)
        collection.objects.link(obj)
        obj.location = spec[1]
        direction = Vector(spec[2]) - Vector(spec[1])
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    scene = bpy.context.scene
    scene.camera = bpy.data.objects["cam_01"]
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.render.use_persistent_data = True
    scene.cycles.samples = RENDER_SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.02
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 4
    scene.cycles.transmission_bounces = 2
    scene.cycles.sample_clamp_indirect = 8.0
    scene.cycles.use_light_tree = True
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        print("Look not available, default look is used")
    scene.view_settings.exposure = EXPOSURE
    scene.render.engine = "CYCLES"
    setup_gpu()


# ---------------------------------------------------------------------------
# Verification, save, main
# ---------------------------------------------------------------------------

def object_bounds(name):
    obj = bpy.data.objects[name]
    xs = []
    ys = []
    zs = []
    for corner in obj.bound_box:
        point = obj.matrix_world @ Vector(corner)
        xs.append(point.x)
        ys.append(point.y)
        zs.append(point.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def count_prefix(prefix, skip=None):
    total = 0
    for obj in bpy.data.objects:
        if obj.name.startswith(prefix) is False:
            continue
        if skip is not None:
            if skip in obj.name:
                continue
        total = total + 1
    return total


def run_checks():
    bpy.context.view_layer.update()
    left = object_bounds("Platform_Left")
    right = object_bounds("Platform_Right")
    bed = object_bounds("Track_Bed")
    rail_inner = object_bounds("Rail_T1_Inner")
    rail_outer = object_bounds("Rail_T1_Outer")
    panel = object_bounds("Billboard_L_01")
    vault = object_bounds("Vault")

    platform_length = left[3] - left[2]
    platform_width = left[1] - left[0]
    station_width = right[1] - left[0]
    track_zone = bed[1] - bed[0]
    platform_height = left[5] - rail_inner[5]
    gauge = abs((rail_inner[0] + rail_inner[1]) / 2.0
                - (rail_outer[0] + rail_outer[1]) / 2.0)
    billboards = count_prefix("BillboardPanel_")
    stairs = count_prefix("Stair_") - count_prefix("Stair_Stripe_")
    galleries = count_prefix("Gallery_Floor_")
    benches = count_prefix("Bench_")
    covers = count_prefix("ContactCover_")
    columns = count_prefix("Column")
    billboard_bottom = panel[4] - PLATFORM_HEIGHT
    right_bench = object_bounds("Bench_R_01")
    bench_walkway = right_bench[0] - PLATFORM_INNER_EDGE
    bay_count = BAY_COUNT

    rows = []
    rows.append(("Длина платформы, м", "104.00", platform_length, 104.0, 0.01))
    rows.append(("Ширина платформы, м", "5.40", platform_width, 5.4, 0.01))
    rows.append(("Ширина зала в свету, м", "17.70", station_width, 17.7, 0.01))
    rows.append(("Зона путей, м", "6.90", track_zone, 6.9, 0.01))
    rows.append(("Высота платформы над головкой рельса, м", "1.10",
                 platform_height, 1.1, 0.01))
    rows.append(("Ширина колеи, м", "1.52", gauge, 1.52, 0.005))
    rows.append(("Колонны, шт.", "0", columns, 0.0, 0.0))
    rows.append(("Билборды, шт.", "40", billboards, 40.0, 0.0))
    rows.append(("Лестницы, шт.", "4", stairs, 4.0, 0.0))
    rows.append(("Галереи, шт.", "2", galleries, 2.0, 0.0))
    rows.append(("Скамьи, шт.", "14", benches, 14.0, 0.0))
    rows.append(("Контактные рельсы, шт.", "2", covers, 2.0, 0.0))
    rows.append(("Байки на стене, шт.", "20", bay_count, 20.0, 0.0))
    rows.append(("Низ билборда над платформой, м", "0.90",
                 billboard_bottom, 0.9, 0.01))
    rows.append(("Проход от скамьи до края платформы, м", ">= 4.00",
                 bench_walkway, 4.0, 0.0))
    rows.append(("Пята свода, Z м", "5.50", vault[4], 5.5, 0.01))
    rows.append(("Вершина свода, Z м", "8.60", VAULT_APEX_Z, 8.6, 0.01))
    rows.append(("Радиус свода, м", "14.18", VAULT_RADIUS, 14.18, 0.02))

    lines = []
    lines.append("ПРОВЕРКА ГАБАРИТОВ СТАНЦИИ \"АЛАТАУ\"")
    lines.append("")
    lines.append("Параметр | Норматив | Факт | Статус")
    failed = []
    for row in rows:
        name = row[0]
        expected_text = row[1]
        actual = row[2]
        expected = row[3]
        tolerance = row[4]
        ok = False
        if tolerance == 0.0:
            if abs(actual - expected) < 0.0001:
                ok = True
        else:
            if abs(actual - expected) <= tolerance:
                ok = True
        if name.startswith("Проход"):
            if actual >= expected - 0.0001:
                ok = True
        status = "OK"
        if ok is False:
            status = "FAIL"
            failed.append(name)
        lines.append("%s | %s | %.2f | %s" % (name, expected_text, actual, status))
    lines.append("")
    polygons = 0
    for mesh in bpy.data.meshes:
        polygons = polygons + len(mesh.polygons)
    lines.append("Объектов в сцене: %d" % len(bpy.data.objects))
    lines.append("Материалов: %d" % len(bpy.data.materials))
    lines.append("Полигонов: %d" % polygons)
    lines.append("")
    lines.append("ОЦЕНКИ, ПРИНЯТЫЕ ПО ФОТОГРАФИЯМ")
    lines.append("Ширина платформы 5.40 м, шаг байки 5.20 м, ширина билборда 2.30 м,")
    lines.append("положение контактного рельса 0.78 м от оси пути, высота свода 3.10 м")
    lines.append("над пятой, ширина лестницы 3.00 м, размер проёма в галерею.")
    lines.append("Проём в торцевой стене над лестницей подрезан по своду: его")
    lines.append("видимая высота 2.00 м у внутренней грани вместо 2.40 м, так как")
    lines.append("пята свода на Z = 5.50 м ниже отметки пола галереи 5.70 м.")
    lines.append("")
    if len(failed) > 0:
        lines.append("НЕ ПРОЙДЕНЫ ПРОВЕРКИ: " + ", ".join(failed))
    else:
        lines.append("ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    text = "\n".join(lines) + "\n"
    with open(os.path.join(HERE, CHECK_NAME), "w", encoding="utf-8") as handle:
        handle.write(text)
    print(text)
    if len(failed) > 0:
        raise RuntimeError("Проверка габаритов не пройдена: " + ", ".join(failed))


def save_scene():
    path = os.path.join(HERE, BLEND_NAME)
    bpy.ops.wm.save_as_mainfile(filepath=path)
    size_mb = os.path.getsize(path) / (1024.0 * 1024.0)
    print("Сцена сохранена: %s (%.1f МБ)" % (path, size_mb))


def main():
    start = time.time()
    setup_scene()
    make_materials()
    # процедурные ноды Wave/Noise/Brick -> тайловые PNG (glTF их не знает)
    if bake_textures is not None:
        bake_textures.save_all_textures()
        bake_textures.apply_baked_textures()
    build_shell()
    build_platforms()
    build_tracks()
    build_walls()
    build_end_zones()
    build_lighting()
    build_props()
    if bake_textures is not None:
        bake_textures.assign_baked_uvs()
    setup_cameras()
    run_checks()
    save_scene()
    print("Готово за %.1f с" % (time.time() - start))


if __name__ == "__main__":
    main()
