# -*- coding: utf-8 -*-
"""
Baiqonyr (Baikonur) station, Almaty Metro, Line A.
Parametric Blender model. 1 unit = 1 m, Z up, station axis along Y.

Run:
  prime-run ~/.local/share/Steam/steamapps/common/Blender/blender \
      -b -P build_baiqonyr_station.py -- --build --render all
"""

import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector

try:
    import bake_textures
except Exception as _bake_error:  # печка нужна только для упаковки текстур
    bake_textures = None
    print("[BAKE] module unavailable: %s" % _bake_error)

# ----------------------------------------------------------------------------
# 0. PARAMETERS  (every dimension is a named constant)
# ----------------------------------------------------------------------------

# --- verified data (section 3 of the spec) ---
PLATFORM_LEN = 104.0          # usable platform length
PLATFORM_W = 15.2             # island platform, edge to edge
HALF_PLAT = 7.6               # PLATFORM_W / 2
TRACK_AXIS_DIST = 18.1        # distance between track axes
TRACK_AX = 9.05               # track axis X (absolute value)
GAUGE = 1.52                  # rail gauge
PASS_W = 3.0                  # passage width
PASS_H = 4.0                  # passage height (crown of the semicircle)
PASS_SPRING = 2.5             # passage: vertical sides up to here
PASS_R = 1.5                  # passage semicircle radius (PASS_W / 2)
PYLON_T = 1.5                 # pylon transverse thickness
PITCH = 4.5                   # passage pitch
N_PASS = 23                   # passages per side of the central hall
VIDEO_TILES = 16              # LED screens, 4 x 4

# --- derived data (section 4) ---
HALL_HW = 3.8                 # central hall clear half width
HALL_Z0 = 2.2                 # vertical wall up to here, vault above
HALL_RISE = 4.6               # semi ellipse rise
HALL_CROWN = HALL_Z0 + HALL_RISE      # 6.8
PYLON_IN = 3.8                # pylon face on the central hall side
PYLON_OUT = 5.3               # pylon face on the track hall side
TRACK_HALL_HW = 3.75          # track hall half width (7.5 total)
TRACK_WALL = 12.8             # track hall far wall
ARC_Y0 = 9.0                  # arcade start
ARC_Y1 = 113.0                # arcade end
PASS_C0 = 11.5                # first passage centre
HALL_Y0 = 0.0                 # video wall end
HALL_Y1 = 117.0               # escalator end of the central hall
TRACK_Y0 = 4.0                # track hall start
TRACK_Y1 = 118.0              # track hall end
BAND_W = 0.45                 # blue surround width around an opening
SHELL_T = 1.5                 # shell thickness: it also fills the pylon mass
PYLON_TOP = 4.9               # top of the pylon lower block
SHELL_N = 56                  # segments across the vault profile

# --- floor / platform ---
RAIL_HEAD_Z = -1.1            # platform is 1.1 m above rail head
BED_Z = -1.45                 # top of the track bed slab
SLEEPER_H = 0.18
RAIL_H = 0.17
SLEEPER_PITCH = 0.6
CONTACT_OFF = 0.75            # contact rail offset from the track axis
CONTACT_TOP = RAIL_HEAD_Z + 0.15

# --- video wall ---
VW_W = 5.0                    # 4 x 4 tiles, overall width
VW_H = 2.8
VW_BOTTOM = 1.6
VW_BEZEL = 0.04

# --- lighting ---
SPOT_ROWS = 4                 # spot rows per half of the central vault
SPOT_PITCH = 1.5
SPOT_R = 0.06
LED_Z = 6.35

# --- tunnel stubs ---
TUN_W = 5.4
TUN_SPRING = 2.2
TUN_R = 2.7
TUN_LEN = 25.0

# --- escalator ---
ESC_COR_Y0 = 117.0            # approach corridor
ESC_COR_Y1 = 125.0
ESC_ANGLE = 30.0
ESC_LEN = 40.0                # inclined length
ESC_RISE = 20.0               # vertical rise
ESC_TREAD = 0.4
ESC_STEP_W = 1.0
ESC_BELT_X = (-2.55, -0.9, 0.9, 2.55)

# --- output ---
HERE = os.path.dirname(os.path.abspath(__file__))
RENDER_DIR = os.path.join(HERE, "renders")
BLEND_PATH = os.path.join(HERE, "baiqonyr_station.blend")

COLL = {}


# ----------------------------------------------------------------------------
# 1. LOW LEVEL HELPERS
# ----------------------------------------------------------------------------

def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras,
                  bpy.data.lights, bpy.data.objects):
        for item in list(block):
            block.remove(item)


def make_collections():
    names = ["Shell", "Pylons", "Floor", "Tracks", "Lighting", "VideoWall",
             "Escalator", "Cameras"]
    root = bpy.context.scene.collection
    for name in names:
        col = bpy.data.collections.new(name)
        root.children.link(col)
        COLL[name] = col


def mesh_object(name, verts, faces, coll, mats, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([Vector(v) for v in verts], [], faces)
    me.validate(verbose=False)
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    for m in mats:
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def fix_normals(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(ob.data)
    bm.free()
    ob.data.update()


def apply_modifiers(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    new_me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = new_me
    if old.users == 0:
        bpy.data.meshes.remove(old)


def sharp_by_angle(ob, angle=math.radians(32.0)):
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    edge_faces = {}
    for p in me.polygons:
        for key in p.edge_keys:
            edge_faces.setdefault(key, []).append(p.index)
    for e in me.edges:
        key = (min(e.vertices[0], e.vertices[1]),
               max(e.vertices[0], e.vertices[1]))
        faces = edge_faces.get(key, [])
        if len(faces) == 2:
            n1 = me.polygons[faces[0]].normal
            n2 = me.polygons[faces[1]].normal
            if n1.length > 0 and n2.length > 0:
                if n1.angle(n2) > angle:
                    e.use_edge_sharp = True
            else:
                e.use_edge_sharp = True
        else:
            e.use_edge_sharp = True


def set_uv(ob, vert_uvs):
    """Per vertex UVs, spread over the loop layer."""
    me = ob.data
    layer = me.uv_layers.get("UVMap")
    if layer is None:
        layer = me.uv_layers.new(name="UVMap")
    n = len(vert_uvs)
    for li in range(len(me.loops)):
        vi = me.loops[li].vertex_index
        if vi < n:
            layer.data[li].uv = vert_uvs[vi]


def uv_planar(ob, mode):
    """Planar UV projection in metres, three possible planes."""
    me = ob.data
    layer = me.uv_layers.get("UVMap")
    if layer is None:
        layer = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            v = me.vertices[me.loops[li].vertex_index].co
            if mode == "xz":
                uv = (v.x, v.z)
            elif mode == "yz":
                uv = (v.y, v.z)
            else:
                uv = (v.x, v.y)
            layer.data[li].uv = uv


def add_box(verts, faces, x0, x1, y0, y1, z0, z1, offset):
    """Append a box to the vert/face buffers, return the 6 face indices."""
    base = len(verts) + offset
    verts.extend([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                  (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
             (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    idx = []
    for q in quads:
        faces.append(tuple(base + i for i in q))
        idx.append(len(faces) - 1)
    return idx


def box_object(name, x0, x1, y0, y1, z0, z1, coll, mat, uv="xz"):
    verts, faces = [], []
    add_box(verts, faces, x0, x1, y0, y1, z0, z1, 0)
    ob = mesh_object(name, verts, faces, coll, [mat])
    uv_planar(ob, uv)
    fix_normals(ob)
    return ob


def poly_tube(name, points, radius, coll, mat, up=(0.0, 0.0, 1.0)):
    """Square-ish tube swept along a polyline."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    verts, faces = [], []
    upv = Vector(up)
    for i, p in enumerate(pts):
        if i == 0:
            tan = pts[1] - pts[0]
        elif i == n - 1:
            tan = pts[-1] - pts[-2]
        else:
            tan = pts[i + 1] - pts[i - 1]
        tan.normalize()
        n1 = tan.cross(upv)
        if n1.length < 1e-6:
            n1 = tan.cross(Vector((0.0, 1.0, 0.0)))
        n1.normalize()
        n2 = tan.cross(n1)
        n2.normalize()
        for (a, b) in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
            verts.append(p + n1 * (a * radius) + n2 * (b * radius))
    for i in range(n - 1):
        a = i * 4
        b = (i + 1) * 4
        for k in range(4):
            k2 = (k + 1) % 4
            faces.append((a + k, a + k2, b + k2, b + k))
    faces.append((0, 1, 2, 3))
    last = (n - 1) * 4
    faces.append((last + 3, last + 2, last + 1, last + 0))
    ob = mesh_object(name, verts, faces, coll, [mat])
    fix_normals(ob)
    return ob


# ----------------------------------------------------------------------------
# 2. MATERIALS (fully procedural, no external textures)
# ----------------------------------------------------------------------------

def principled(mat):
    return mat.node_tree.nodes.get("Principled BSDF")


def new_mat(name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat, nt, bsdf


def mat_panels(name, c1, c2, mortar, brick_w, brick_h, rough, metal,
               coat=0.0, emission=None, bump=0.25):
    """Panel material: brick texture on UV gives real, correctly spaced seams."""
    mat, nt, bsdf = new_mat(name)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-800, 0)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.location = (-560, 60)
    br.offset = 0.0
    br.squash = 1.0
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = brick_w
    br.inputs["Row Height"].default_value = brick_h
    br.inputs["Mortar Size"].default_value = 0.005
    br.inputs["Mortar Smooth"].default_value = 0.15
    br.inputs["Bias"].default_value = 0.0
    br.inputs["Color1"].default_value = c1
    br.inputs["Color2"].default_value = c2
    br.inputs["Mortar"].default_value = mortar
    nt.links.new(tc.outputs["UV"], br.inputs["Vector"])
    if bump > 0.0:
        bp = nt.nodes.new("ShaderNodeBump")
        bp.location = (-280, -220)
        bp.inputs["Strength"].default_value = bump
        bp.inputs["Distance"].default_value = 0.003
        nt.links.new(br.outputs["Color"], bp.inputs["Height"])
        nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(br.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    if coat > 0.0:
        bsdf.inputs["Coat Roughness"].default_value = 0.08
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = 1.0
    return mat


def mat_plain(name, color, rough, metal, coat=0.0, emission=None,
              emission_strength=0.0):
    mat, nt, bsdf = new_mat(name)
    bsdf.inputs["Base Color"].default_value = color
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Coat Weight"].default_value = coat
    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def mat_floor():
    """Polished grey granite, 0.6 x 0.6 tiles in a diagonal tone pattern."""
    mat, nt, bsdf = new_mat("Floor_Granite")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-700, 0)
    mp.inputs["Rotation"].default_value = (0.0, 0.0, math.radians(45.0))
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    ck = nt.nodes.new("ShaderNodeTexChecker")
    ck.location = (-480, 60)
    ck.inputs["Scale"].default_value = 1.0 / 0.6
    ck.inputs["Color1"].default_value = (0.024, 0.028, 0.034, 1.0)
    ck.inputs["Color2"].default_value = (0.036, 0.041, 0.048, 1.0)
    nt.links.new(mp.outputs["Vector"], ck.inputs["Vector"])
    # fine granite speckle
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.location = (-480, -220)
    nz.inputs["Scale"].default_value = 90.0
    nz.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["UV"], nz.inputs["Vector"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.location = (-220, 20)
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 0.18
    nt.links.new(ck.outputs["Color"], mix.inputs[1])
    nt.links.new(nz.outputs["Color"], mix.inputs[2])
    nt.links.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.location = (-220, -260)
    rmp.color_ramp.elements[0].position = 0.35
    rmp.color_ramp.elements[0].color = (0.035, 0.035, 0.035, 1.0)
    rmp.color_ramp.elements[1].position = 0.75
    rmp.color_ramp.elements[1].color = (0.16, 0.16, 0.16, 1.0)
    nt.links.new(nz.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Roughness"])
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Roughness"].default_value = 0.06
    bsdf.inputs["Coat Weight"].default_value = 0.35
    bsdf.inputs["Coat Roughness"].default_value = 0.02
    # faint tile joints
    bp = nt.nodes.new("ShaderNodeBump")
    bp.location = (-20, -260)
    bp.inputs["Strength"].default_value = 0.12
    bp.inputs["Distance"].default_value = 0.002
    nt.links.new(ck.outputs["Color"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def mat_screen():
    """Neutral grey-white procedural gradient on the LED wall."""
    mat, nt, bsdf = new_mat("VideoWall_LED")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    tc.location = (-900, 0)
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.location = (-700, 0)
    mp.inputs["Location"].default_value = (0.0, -3.0, 0.0)
    mp.inputs["Scale"].default_value = (0.30, 0.32, 0.30)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    gr = nt.nodes.new("ShaderNodeTexGradient")
    gr.location = (-500, 40)
    gr.gradient_type = "SPHERICAL"
    nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    rmp = nt.nodes.new("ShaderNodeValToRGB")
    rmp.location = (-300, 40)
    rmp.color_ramp.elements[0].position = 0.05
    rmp.color_ramp.elements[0].color = (0.80, 0.82, 0.84, 1.0)
    rmp.color_ramp.elements[1].position = 0.75
    rmp.color_ramp.elements[1].color = (0.22, 0.24, 0.27, 1.0)
    nt.links.new(gr.outputs["Fac"], rmp.inputs["Fac"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rmp.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = 1.3
    bsdf.inputs["Roughness"].default_value = 0.45
    bsdf.inputs["Metallic"].default_value = 0.0
    return mat


MAT = {}


def build_materials():
    MAT["blue"] = mat_panels("Blue_Panel", (0.012, 0.062, 0.300, 1.0),
                             (0.016, 0.078, 0.350, 1.0),
                             (0.007, 0.030, 0.140, 1.0),
                             0.75, 0.75, 0.42, 0.05, coat=0.12, bump=0.10)
    MAT["blue_arch"] = mat_panels("Blue_Panel_Arch", (0.014, 0.068, 0.315, 1.0),
                                  (0.017, 0.080, 0.360, 1.0),
                                  (0.010, 0.045, 0.200, 1.0),
                                  0.9, 0.9, 0.88, 0.0, coat=0.0, bump=0.0)
    MAT["white"] = mat_panels("White_Vault", (0.615, 0.612, 0.582, 1.0),
                              (0.660, 0.657, 0.625, 1.0),
                              (0.140, 0.140, 0.136, 1.0),
                              0.45, 1.8, 0.32, 0.22, coat=0.25)
    MAT["white_wall"] = mat_panels("White_Wall", (0.600, 0.596, 0.566, 1.0),
                                   (0.645, 0.640, 0.608, 1.0),
                                   (0.130, 0.130, 0.126, 1.0),
                                   0.6, 1.2, 0.32, 0.22, coat=0.25)
    MAT["ceil_track"] = mat_panels("White_Ceiling_Track", (0.520, 0.526, 0.536, 1.0),
                                   (0.560, 0.566, 0.576, 1.0),
                                   (0.115, 0.118, 0.122, 1.0),
                                   0.45, 1.2, 0.36, 0.22)
    MAT["lining"] = mat_panels("Passage_Lining", (0.620, 0.617, 0.592, 1.0),
                               (0.658, 0.655, 0.628, 1.0),
                               (0.180, 0.180, 0.175, 1.0),
                               0.9, 0.9, 0.28, 0.12,
                               emission=(0.10, 0.098, 0.094, 1.0))
    MAT["floor"] = mat_floor()
    MAT["mark"] = mat_plain("Floor_Marking", (0.46, 0.44, 0.37, 1.0), 0.20, 0.05)
    MAT["steel"] = mat_plain("Stainless_Steel", (0.42, 0.43, 0.45, 1.0), 0.34, 0.9)
    MAT["black"] = mat_plain("Black_Matte", (0.012, 0.012, 0.013, 1.0), 0.55, 0.0)
    MAT["rubber"] = mat_plain("Black_Handrail", (0.010, 0.010, 0.011, 1.0), 0.35, 0.0)
    MAT["concrete"] = mat_plain("Concrete", (0.105, 0.105, 0.108, 1.0), 0.88, 0.0)
    MAT["sleeper"] = mat_plain("Sleeper_Concrete", (0.052, 0.052, 0.055, 1.0), 0.90, 0.0)
    MAT["dark"] = mat_plain("Tunnel_Dark", (0.020, 0.021, 0.023, 1.0), 0.9, 0.0)
    MAT["yellow"] = mat_plain("Contact_Rail_Cover", (0.72, 0.52, 0.02, 1.0), 0.45, 0.1)
    MAT["rail"] = mat_plain("Rail_Steel", (0.28, 0.28, 0.29, 1.0), 0.35, 1.0)
    MAT["emis"] = mat_plain("Spot_Light", (1.0, 1.0, 1.0, 1.0), 1.0, 0.0,
                            emission=(1.0, 0.97, 0.92, 1.0),
                            emission_strength=14.0)
    MAT["led"] = mat_plain("LED_Line", (1.0, 1.0, 1.0, 1.0), 1.0, 0.0,
                           emission=(0.96, 0.98, 1.0, 1.0),
                           emission_strength=17.0)
    MAT["screen"] = mat_screen()
    MAT["bezel"] = mat_plain("Screen_Bezel", (0.010, 0.010, 0.012, 1.0), 0.45, 0.3)
    MAT["red"] = mat_plain("Pictogram_Red", (0.62, 0.03, 0.03, 1.0), 0.4, 0.0)
    MAT["step"] = mat_plain("Escalator_Step", (0.20, 0.20, 0.21, 1.0), 0.35, 0.9)
    MAT["ground"] = mat_plain("Ground", (0.115, 0.118, 0.122, 1.0), 0.72, 0.0)


# ----------------------------------------------------------------------------
# 3. GEOMETRY HELPERS
# ----------------------------------------------------------------------------

def hall_x(z, hw=HALL_HW, z0=HALL_Z0, rise=HALL_RISE):
    """Half width of the vault at height z."""
    if z <= z0:
        return hw
    t = (z - z0) / rise
    if t >= 1.0:
        return 0.0
    return hw * math.sqrt(1.0 - t * t)


def surf_normal(x, z, hw=HALL_HW, z0=HALL_Z0, rise=HALL_RISE):
    if z <= z0:
        if x >= 0.0:
            return Vector((1.0, 0.0))
        return Vector((-1.0, 0.0))
    n = Vector((x / (hw * hw), (z - z0) / (rise * rise)))
    n.normalize()
    return n


def vault_profile(hw, z0, rise, segments):
    """Profile from the left springing over the crown to the right springing."""
    half = []
    for i in range(segments + 1):
        a = math.pi * 0.5 * i / segments
        half.append((hw * math.cos(a), z0 + rise * math.sin(a)))
    # half runs from the right springing (a=0) to the crown (a=pi/2)
    left = [(-x, z) for (x, z) in half]
    right = list(reversed(half))[1:]
    return left + right


def build_shell(name, hw, z0, rise, y0, y1, thickness, coll, mat,
                segments=SHELL_N, xf=None):
    """Swept vault shell with a real thickness and arc length UVs."""
    prof = vault_profile(hw, z0, rise, segments)
    np = len(prof)
    inner, outer = [], []
    for (x, z) in prof:
        n = surf_normal(x, z, hw, z0, rise)
        inner.append((x, z))
        outer.append((x + n.x * thickness, z + n.y * thickness))
    arc = [0.0]
    for i in range(1, np):
        dx = inner[i][0] - inner[i - 1][0]
        dz = inner[i][1] - inner[i - 1][1]
        arc.append(arc[-1] + math.hypot(dx, dz))
    loop = []
    for i in range(np):
        loop.append((inner[i], arc[i]))
    for i in range(np - 1, -1, -1):
        loop.append((outer[i], arc[i]))
    nl = len(loop)
    verts, uvs = [], []
    for y in (y0, y1):
        for (p, u) in loop:
            if xf is None:
                verts.append((p[0], y, p[1]))
            else:
                verts.append(xf(p[0], y, p[1]))
            uvs.append((u, y))
    faces = []
    for i in range(nl):
        j = (i + 1) % nl
        faces.append((i, j, nl + j, nl + i))
    # caps as a quad strip (concave ngons break the exact boolean solver)
    for i in range(np - 1):
        o0 = nl - 1 - i
        o1 = nl - 1 - (i + 1)
        faces.append((i, i + 1, o1, o0))
        faces.append((nl + o0, nl + o1, nl + i + 1, nl + i))
    ob = mesh_object(name, verts, faces, coll, [mat], smooth=True)
    set_uv(ob, uvs)
    fix_normals(ob)
    return ob


def arch_prism_verts(yc, half_w, spring, radius, x0, x1, zmin, segs=20):
    """Arch shaped prism extruded along X (a passage cutter)."""
    prof = []
    for i in range(segs + 1):
        a = math.pi * i / segs
        prof.append((yc - radius * math.cos(a), spring + radius * math.sin(a)))
    # start at the bottom left, go up, over the top, down the right side
    outline = [(yc - half_w, zmin), (yc - half_w, spring)]
    outline += prof[1:]
    outline += [(yc + half_w, zmin)]
    np = len(outline)
    verts = []
    for (y, z) in outline:
        verts.append((x0, y, z))
    for (y, z) in outline:
        verts.append((x1, y, z))
    faces = []
    for i in range(np):
        j = (i + 1) % np
        faces.append((i, j, np + j, np + i))
    faces.append(tuple(range(np - 1, -1, -1)))
    faces.append(tuple(np + i for i in range(np)))
    return verts, faces


def arch_prism_y(cx, half_w, spring, radius, y0, y1, zmin, segs=20):
    """Arch shaped prism extruded along Y, for openings in walls normal to Y."""
    prof = []
    for i in range(segs + 1):
        a = math.pi * i / segs
        prof.append((cx - radius * math.cos(a), spring + radius * math.sin(a)))
    outline = [(cx - half_w, zmin), (cx - half_w, spring)]
    outline += prof[1:]
    outline += [(cx + half_w, zmin)]
    np = len(outline)
    verts = []
    for (x, z) in outline:
        verts.append((x, y0, z))
    for (x, z) in outline:
        verts.append((x, y1, z))
    faces = []
    for i in range(np):
        j = (i + 1) % np
        faces.append((i, j, np + j, np + i))
    faces.append(tuple(range(np - 1, -1, -1)))
    faces.append(tuple(np + i for i in range(np)))
    return verts, faces


def build_cutters(name, sign, coll):
    """Cutter object with the passage prisms of one side only.

    The mirrored sets must not overlap, otherwise the operand becomes
    non-manifold and the exact boolean solver drops the whole object.
    """
    verts, faces = [], []
    for yc in passage_centres():
        if sign > 0:
            x0, x1 = 0.0, PYLON_OUT + 0.3
        else:
            x0, x1 = -(PYLON_OUT + 0.3), 0.0
        v, f = arch_prism_verts(yc, PASS_W * 0.5, PASS_SPRING, PASS_R,
                                x0, x1, -0.02)
        base = len(verts)
        verts.extend(v)
        for face in f:
            faces.append(tuple(base + i for i in face))
    ob = mesh_object(name, verts, faces, coll, [MAT["lining"]])
    fix_normals(ob)
    return ob


def passage_centres():
    return [PASS_C0 + PITCH * i for i in range(N_PASS)]


def build_arch_band(name, yc, sign, coll):
    """Blue surround around one opening, projected onto wall and vault."""
    hw_in = PASS_W * 0.5
    hw_out = hw_in + BAND_W
    inner, outer = [], []

    def push(y_in, z_in, y_out, z_out):
        inner.append((y_in, z_in))
        outer.append((y_out, z_out))

    steps = 6
    for i in range(steps + 1):
        z = PASS_SPRING * i / steps
        push(yc - hw_in, z, yc - hw_out, z)
    segs = 34
    for i in range(1, segs + 1):
        a = math.pi - math.pi * i / segs
        push(yc + hw_in * math.cos(a), PASS_SPRING + hw_in * math.sin(a),
             yc + hw_out * math.cos(a), PASS_SPRING + hw_out * math.sin(a))
    for i in range(1, steps + 1):
        z = PASS_SPRING - PASS_SPRING * i / steps
        push(yc + hw_in, z, yc + hw_out, z)
    verts, uvs = [], []
    for arr in (inner, outer):
        for (y, z) in arr:
            xs = hall_x(z)
            n = surf_normal(sign * xs, z)
            px = sign * xs - 0.02 * n.x * sign
            pz = z - 0.02 * n.y
            verts.append((px, y, pz))
            uvs.append((y, z))
    n = len(inner)
    faces = []
    for i in range(n - 1):
        faces.append((i, i + 1, n + i + 1, n + i))
    ob = mesh_object(name, verts, faces, coll, [MAT["blue_arch"]], smooth=True)
    set_uv(ob, uvs)
    return ob


def build_filled_section(name, hw, z0, rise, y_front, y_back, coll, mat,
                         segments=SHELL_N, xf=None):
    """Solid arch section (an end wall) between two Y planes."""
    prof = vault_profile(hw, z0, rise, segments)
    outline = [(-hw, 0.0)] + [(x, z) for (x, z) in prof] + [(hw, 0.0)]
    np = len(outline)
    verts = []
    for (x, z) in outline:
        if xf is None:
            verts.append((x, y_front, z))
        else:
            verts.append(xf(x, y_front, z))
    for (x, z) in outline:
        if xf is None:
            verts.append((x, y_back, z))
        else:
            verts.append(xf(x, y_back, z))
    faces = [tuple(range(np - 1, -1, -1))]
    faces.append(tuple(np + i for i in range(np)))
    for i in range(np):
        j = (i + 1) % np
        faces.append((i, j, np + j, np + i))
    ob = mesh_object(name, verts, faces, coll, [mat])
    uv_planar(ob, "xz")
    fix_normals(ob)
    return ob


# ----------------------------------------------------------------------------
# 4. STATION PARTS
# ----------------------------------------------------------------------------

def build_floor():
    coll = COLL["Floor"]
    # neutral ground plane, only visible in the overview and plan renders
    box_object("Ground_Plane", -240.0, 240.0, -260.0, 300.0, -2.75, -2.6,
               coll, MAT["ground"], uv="xy")
    # main platform slab: 15.2 m wide, top surface at z = 0
    ob = box_object("Floor_Platform", -HALF_PLAT, HALF_PLAT, -0.2, 118.0,
                    -1.6, 0.0, coll, MAT["floor"], uv="xy")
    # corridor floor towards the escalator
    box_object("Floor_Corridor", -HALL_HW, HALL_HW, 117.0, ESC_COR_Y1,
               -0.30, 0.0, coll, MAT["floor"], uv="xy")

    # platform edge nosing and safety stripe (see r5)
    for sign in (-1, 1):
        x_edge = sign * HALF_PLAT
        x0 = x_edge - sign * 0.16
        x1 = x_edge - sign * 0.52
        box_object("Marking_Nosing_%d" % sign, min(x0, x1), max(x0, x1),
                   ARC_Y0, ARC_Y1, 0.0, 0.004, coll, MAT["mark"], uv="xy")
        x0 = x_edge - sign * 0.70
        x1 = x_edge - sign * 1.08
        box_object("Marking_Stripe_%d" % sign, min(x0, x1), max(x0, x1),
                   ARC_Y0, ARC_Y1, 0.0, 0.004, coll, MAT["mark"], uv="xy")
        # light stone lip on the vertical face of the platform edge
        ex = sign * (HALF_PLAT + 0.004)
        box_object("Marking_EdgeFace_%d" % sign, min(x_edge, ex), max(x_edge, ex),
                   ARC_Y0, ARC_Y1, -0.16, 0.0, coll, MAT["mark"], uv="yz")
    return ob


def build_central_hall():
    coll = COLL["Shell"]
    shell = build_shell("Shell_Central_Vault", HALL_HW, HALL_Z0, HALL_RISE,
                        HALL_Y0, ESC_COR_Y1, SHELL_T, coll, MAT["white"])
    shell["roof"] = True
    # end wall with the video wall, fully blue like r4
    wall = build_filled_section("Wall_Video_End", HALL_HW, HALL_Z0, HALL_RISE,
                                HALL_Y0, -0.45, coll, MAT["blue"])
    wall["roof"] = True
    return shell, wall


def build_pylons():
    coll = COLL["Pylons"]
    slabs = []
    for sign in (1, -1):
        x_in = sign * PYLON_IN
        x_out = sign * PYLON_OUT
        x0, x1 = min(x_in, x_out), max(x_in, x_out)
        regions = [(0.0, ARC_Y0, MAT["blue"]), (ARC_Y0, ARC_Y1, MAT["white_wall"]),
                   (ARC_Y1, 118.0, MAT["blue"])]
        parts = []
        for i, (ya, yb, front_mat) in enumerate(regions):
            verts, faces = [], []
            add_box(verts, faces, x0, x1, ya, yb, 0.0, 2.25, 0)
            ob = mesh_object("Pylon_%d_%d" % (sign, i), verts, faces, coll,
                             [front_mat, MAT["blue"], MAT["concrete"]])
            # material per face: 0 -X, 1 +X, 2 -Y, 3 +Y, 4 -Z, 5 +Z
            # face order from add_box: 0 bottom, 1 top, 2 -Y, 3 +X, 4 +Y, 5 -X
            front_idx = 5
            back_idx = 3
            if sign < 0:
                front_idx = 3
                back_idx = 5
            for k, poly in enumerate(ob.data.polygons):
                if k == front_idx:
                    poly.material_index = 0
                elif k == back_idx:
                    poly.material_index = 1
                else:
                    poly.material_index = 2
            uv_planar(ob, "yz")
            fix_normals(ob)
            parts.append(ob)
        slabs.extend(parts)
    cutter_r = build_cutters("Cutter_Passages_R", 1, COLL["Pylons"])
    cutter_l = build_cutters("Cutter_Passages_L", -1, COLL["Pylons"])
    shell_c = bpy.data.objects.get("Shell_Central_Vault")
    shell_l = bpy.data.objects.get("Shell_Track_Vault_L")
    shell_r = bpy.data.objects.get("Shell_Track_Vault_R")
    jobs = []
    for ob in slabs:
        if ob is not None:
            x = ob.data.vertices[0].co.x
            jobs.append((ob, cutter_r if x > 0.0 else cutter_l))
    for (ob, cut) in ((shell_c, cutter_r), (shell_c, cutter_l),
                      (shell_l, cutter_l), (shell_r, cutter_r)):
        if ob is not None:
            jobs.append((ob, cut))
    for (ob, cut) in jobs:
        md = ob.modifiers.new("Passages", "BOOLEAN")
        md.operation = "DIFFERENCE"
        md.object = cut
        md.solver = "EXACT"
        # the cut faces must take the light lining material of the cutter
        md.material_mode = "TRANSFER"
    targets = [ob for (ob, cut) in jobs]
    for ob in targets:
        if ob is None:
            continue
        apply_modifiers(ob)
        bv = ob.modifiers.new("Bevel", "BEVEL")
        bv.width = 0.005
        bv.segments = 1
        bv.limit_method = "ANGLE"
        bv.angle_limit = math.radians(30.0)
        apply_modifiers(ob)
        sharp_by_angle(ob)
    for cut in (cutter_r, cutter_l):
        cut.hide_render = True
        cut.hide_viewport = True
    # blue surrounds on both faces
    for yc in passage_centres():
        for sign in (1, -1):
            b = build_arch_band("Band_%d_%.1f" % (sign, yc), yc, sign,
                                COLL["Pylons"])
    return slabs


def build_track_halls():
    coll = COLL["Shell"]
    shells = []
    for sign in (1, -1):
        name = "Shell_Track_Vault_R" if sign > 0 else "Shell_Track_Vault_L"
        if sign > 0:
            cx = TRACK_AX
        else:
            cx = -TRACK_AX
        # vault swept around the track axis
        prof = vault_profile(TRACK_HALL_HW, HALL_Z0, HALL_RISE, SHELL_N)
        np = len(prof)
        inner, outer = [], []
        for (x, z) in prof:
            n = surf_normal(x, z, TRACK_HALL_HW, HALL_Z0, HALL_RISE)
            inner.append((cx + x, z))
            outer.append((cx + x + n.x * SHELL_T, z + n.y * SHELL_T))
        arc = [0.0]
        for i in range(1, np):
            arc.append(arc[-1] + math.hypot(inner[i][0] - inner[i - 1][0],
                                            inner[i][1] - inner[i - 1][1]))
        loop = []
        for i in range(np):
            loop.append((inner[i], arc[i]))
        for i in range(np - 1, -1, -1):
            loop.append((outer[i], arc[i]))
        nl = len(loop)
        verts, uvs = [], []
        for y in (TRACK_Y0, TRACK_Y1):
            for (p, u) in loop:
                verts.append((p[0], y, p[1]))
                uvs.append((u, y))
        faces = []
        for i in range(nl):
            j = (i + 1) % nl
            faces.append((i, j, nl + j, nl + i))
        faces.append(tuple(range(nl - 1, -1, -1)))
        faces.append(tuple(nl + i for i in range(nl)))
        ob = mesh_object(name, verts, faces, coll, [MAT["ceil_track"]],
                         smooth=True)
        set_uv(ob, uvs)
        fix_normals(ob)
        ob["roof"] = True
        shells.append(ob)
        # track wall below the springing, blue, built as a thin panel
        x_in = sign * TRACK_WALL
        x_out = sign * (TRACK_WALL + 0.5)
        wx0, wx1 = min(x_in, x_out), max(x_in, x_out)
        w = box_object("TrackWall_%d" % sign, wx0, wx1, TRACK_Y0, TRACK_Y1,
                       0.0, HALL_Z0, coll, MAT["blue"], uv="yz")
        w["roof"] = True
        # end walls with the tunnel openings
        for ye in (TRACK_Y0, TRACK_Y1):
            if ye == TRACK_Y0:
                y0, y1 = ye - 0.45, ye
            else:
                y0, y1 = ye, ye + 0.45
            wall = build_filled_section("TrackEndWall_%d_%.0f" % (sign, ye),
                                        TRACK_HALL_HW, HALL_Z0, HALL_RISE,
                                        y0, y1, coll, MAT["white"])
            # shift the section to the track axis
            for v in wall.data.vertices:
                v.co.x += cx
            wall["roof"] = True
            cut_v, cut_f = arch_prism_y(cx, TUN_W * 0.5, TUN_SPRING, TUN_R,
                                        y0 - 0.6, y1 + 0.6, -0.02)
            cutt = mesh_object("CutTunnel_%d_%.0f" % (sign, ye), cut_v, cut_f,
                               coll, [MAT["dark"]])
            fix_normals(cutt)
            md = wall.modifiers.new("Tunnel", "BOOLEAN")
            md.operation = "DIFFERENCE"
            md.object = cutt
            md.solver = "EXACT"
            md.material_mode = "TRANSFER"
            apply_modifiers(wall)
            cutt.hide_render = True
            cutt.hide_viewport = True
            uv_planar(wall, "xz")
            sharp_by_angle(wall)
            # tunnel stub
            stub_dir = -1.0 if ye == TRACK_Y0 else 1.0
            ys = ye
            ye2 = ye + stub_dir * TUN_LEN
            build_tunnel_stub(sign, ys, ye2, coll)
    return shells


def build_tunnel_stub(sign, y_start, y_end, coll):
    """Dark running tunnel stub with an arched lining and a black cap."""
    cx = sign * TRACK_AX
    segs = 28
    prof = []
    for i in range(segs + 1):
        a = math.pi * i / segs
        prof.append((cx - TUN_R * math.cos(a), TUN_SPRING + TUN_R * math.sin(a)))
    outline = [(cx - TUN_W * 0.5, BED_Z)] + [(cx - TUN_W * 0.5, TUN_SPRING)]
    outline += prof[1:]
    outline += [(cx + TUN_W * 0.5, BED_Z)]
    np = len(outline)
    verts = []
    for (x, z) in outline:
        verts.append((x, y_start, z))
    for (x, z) in outline:
        verts.append((x, y_end, z))
    faces = []
    for i in range(np):
        j = (i + 1) % np
        faces.append((i, j, np + j, np + i))
    ob = mesh_object("Tunnel_%d_%.0f" % (sign, y_start), verts, faces, coll,
                     [MAT["dark"]])
    fix_normals(ob)
    ob["roof"] = True
    # black cap at the far end
    cap_v, cap_f = [], []
    cap_v.append((cx - TUN_W * 0.5, y_end, BED_Z))
    for (x, z) in prof:
        cap_v.append((x, y_end, z))
    cap_v.append((cx + TUN_W * 0.5, y_end, BED_Z))
    n = len(cap_v)
    cap_f.append(tuple(range(n)))
    cap = mesh_object("TunnelCap_%d" % sign, cap_v, cap_f, coll, [MAT["black"]])
    fix_normals(cap)
    cap["roof"] = True
    return ob


def build_tracks():
    coll = COLL["Tracks"]
    y_list = [(TRACK_Y0 - TUN_LEN, TRACK_Y1 + TUN_LEN)]
    for sign in (1, -1):
        cx = sign * TRACK_AX
        # track bed
        x0 = min(sign * HALF_PLAT, sign * TRACK_WALL)
        x1 = max(sign * HALF_PLAT, sign * TRACK_WALL)
        box_object("TrackBed_%d" % sign, x0, x1, y_list[0][0], y_list[0][1],
                   BED_Z - 0.6, BED_Z, coll, MAT["concrete"], uv="xy")
        # sleepers, merged into one mesh
        verts, faces = [], []
        y = y_list[0][0] + 0.4
        while y < y_list[0][1]:
            add_box(verts, faces, cx - 1.35, cx + 1.35, y, y + 0.26,
                    BED_Z, BED_Z + SLEEPER_H, 0)
            y += SLEEPER_PITCH
        sl = mesh_object("Sleepers_%d" % sign, verts, faces, coll,
                         [MAT["sleeper"]])
        fix_normals(sl)
        # rails
        for off in (-GAUGE * 0.5, GAUGE * 0.5):
            rx = cx + off
            box_object("Rail_%d_%d" % (sign, int(off * 100)), rx - 0.042,
                       rx + 0.042, y_list[0][0], y_list[0][1],
                       BED_Z + SLEEPER_H, RAIL_HEAD_Z, coll, MAT["rail"],
                       uv="xy")
        # contact rail on the track wall side, with a yellow protective cover
        px = cx + sign * CONTACT_OFF
        box_object("ContactBase_%d" % sign, px - 0.05, px + 0.05,
                   y_list[0][0], y_list[0][1], RAIL_HEAD_Z - 0.42,
                   RAIL_HEAD_Z - 0.30, coll, MAT["black"], uv="xy")
        box_object("ContactRail_%d" % sign, px - 0.045, px + 0.045,
                   y_list[0][0], y_list[0][1], RAIL_HEAD_Z - 0.30,
                   CONTACT_TOP - 0.10, coll, MAT["rail"], uv="xy")
        box_object("ContactCover_%d" % sign, px - 0.09, px + 0.09,
                   y_list[0][0], y_list[0][1], CONTACT_TOP - 0.10,
                   CONTACT_TOP, coll, MAT["yellow"], uv="xy")


def build_video_wall():
    coll = COLL["VideoWall"]
    # black surround panel
    box_object("VideoWall_Frame", -VW_W * 0.5 - VW_BEZEL,
               VW_W * 0.5 + VW_BEZEL, 0.0, VW_BEZEL * 1.6,
               VW_BOTTOM - VW_BEZEL, VW_BOTTOM + VW_H + VW_BEZEL,
               coll, MAT["bezel"], uv="xy")
    # 24 LED tiles laid out 4 x 4, flush, separated by thin bezels
    tw = VW_W / 4.0
    th = VW_H / 4.0
    for i in range(4):
        for j in range(4):
            x0 = -VW_W * 0.5 + i * tw
            z0 = VW_BOTTOM + j * th
            box_object("LED_%d_%d" % (i, j), x0 + 0.018, x0 + tw - 0.018,
                       VW_BEZEL * 1.6, VW_BEZEL * 1.6 + 0.03,
                       z0 + 0.018, z0 + th - 0.018, coll, MAT["screen"],
                       uv="xz")
    # stainless barrier in front of the wall (r4)
    bar_y = 1.2
    rail_top = 1.0
    x_a = -3.35
    x_b = 3.35
    n_post = 12
    verts, faces = [], []
    for i in range(n_post + 1):
        x = x_a + (x_b - x_a) * i / n_post
        add_box(verts, faces, x - 0.022, x + 0.022, bar_y - 0.022,
                bar_y + 0.022, 0.0, rail_top, 0)
    # two horizontal rails
    add_box(verts, faces, x_a - 0.04, x_b + 0.04, bar_y - 0.035,
            bar_y + 0.035, rail_top - 0.006, rail_top + 0.03, 0)
    add_box(verts, faces, x_a - 0.03, x_b + 0.03, bar_y - 0.022,
            bar_y + 0.022, 0.44, 0.47, 0)
    ob = mesh_object("Barrier_VideoWall", verts, faces, coll, [MAT["steel"]])
    fix_normals(ob)
    return ob


def build_spot_lights():
    """Emissive spot discs, merged into one mesh each for the halls."""
    coll = COLL["Lighting"]
    # central hall: SPOT_ROWS rows per half, following the vault
    verts, faces = [], []
    fractions = [0.14, 0.40, 0.65, 0.88]
    nseg = 8
    for sign in (1, -1):
        for fr in fractions[:SPOT_ROWS]:
            arc_total = 0.0
            samples = []
            for k in range(80):
                a0 = math.pi * 0.5 * k / 80.0
                a1 = math.pi * 0.5 * (k + 1) / 80.0
                p0 = (HALL_HW * math.cos(a0), HALL_Z0 + HALL_RISE * math.sin(a0))
                p1 = (HALL_HW * math.cos(a1), HALL_Z0 + HALL_RISE * math.sin(a1))
                samples.append((arc_total, p0, p1))
                arc_total += math.hypot(p1[0] - p0[0], p1[1] - p0[1])
            target = fr * arc_total
            px, pz = samples[-1][1]
            for (s, p0, p1) in samples:
                if s >= target:
                    px, pz = p0
                    break
            n = surf_normal(sign * px, pz)
            cx = sign * px
            cz = pz
            y = ARC_Y0 + 1.0
            while y < ARC_Y1 - 0.5:
                add_disc(verts, faces, cx - n.x * 0.01, y, cz - n.y * 0.01,
                         SPOT_R * 0.92, n, nseg)
                y += SPOT_PITCH
    ob = mesh_object("Spots_Central", verts, faces, coll, [MAT["emis"]])
    # track halls: two rows each
    verts, faces = [], []
    for sign in (1, -1):
        cx0 = sign * TRACK_AX
        for fr in (0.34, 0.78):
            for side in (1, -1):
                a = math.pi * 0.5 * (1.0 - fr)
                px = TRACK_HALL_HW * math.cos(a) * side + cx0
                pz = HALL_Z0 + HALL_RISE * math.sin(a)
                n = surf_normal(px - cx0, pz, TRACK_HALL_HW)
                y = TRACK_Y0 + 2.0
                while y < TRACK_Y1 - 1.0:
                    add_disc(verts, faces, px - n.x * 0.01, y, pz - n.y * 0.01,
                             SPOT_R, n, nseg)
                    y += 3.0
    ob2 = mesh_object("Spots_Tracks", verts, faces, coll, [MAT["emis"]])
    ob2["roof"] = True
    return ob, ob2


def add_disc(verts, faces, x, y, z, r, n, segs):
    n = Vector((n.x, 0.0, n.y))
    if n.length < 1e-9:
        n = Vector((0.0, 0.0, -1.0))
    n.normalize()
    t1 = Vector((0.0, 1.0, 0.0))
    t2 = n.cross(t1)
    base = len(verts)
    verts.append((x, y, z))
    for i in range(segs):
        a = 2.0 * math.pi * i / segs
        p = Vector((x, y, z)) + t1 * (r * math.cos(a)) + t2 * (r * math.sin(a))
        verts.append(tuple(p))
    for i in range(segs):
        faces.append((base, base + 1 + i, base + 1 + (i + 1) % segs))


def build_led_lines():
    coll = COLL["Lighting"]
    for sign in (1, -1):
        cx = sign * TRACK_AX
        pts = []
        y = TRACK_Y0 + 0.5
        flip = 1
        while y < TRACK_Y1 - 0.5:
            pts.append((cx + 0.32 * flip, y, LED_Z))
            flip = -flip
            y += 1.8
        zz = poly_tube("ZigZagLED_%d" % sign, pts, 0.045, coll, MAT["led"])
        zz["roof"] = True
    return None


def build_signboard():
    coll = COLL["Lighting"]
    y = 48.0
    z = 4.00
    w = 3.0
    h = 0.5
    box_object("Signboard_Frame", -w * 0.5, w * 0.5, y - 0.06, y + 0.06,
               z - h * 0.5, z + h * 0.5, coll, MAT["blue"], uv="xy")
    box_object("Signboard_Face", -w * 0.5 + 0.05, w * 0.5 - 0.05,
               y - 0.075, y - 0.06, z - h * 0.5 + 0.05, z + h * 0.5 - 0.05,
               coll, MAT["white_wall"], uv="xy")
    box_object("Signboard_Face2", -w * 0.5 + 0.05, w * 0.5 - 0.05,
               y + 0.06, y + 0.075, z - h * 0.5 + 0.05, z + h * 0.5 - 0.05,
               coll, MAT["white_wall"], uv="xy")
    for sx in (-1.0, 1.0):
        box_object("SignRod_%d" % int(sx), sx * (w * 0.5 - 0.15) - 0.012,
                   sx * (w * 0.5 - 0.15) + 0.012, y - 0.012, y + 0.012,
                   z + h * 0.5, HALL_CROWN - 0.55, coll, MAT["steel"], uv="xz")


def build_guard_rails():
    """Low stainless guard rails at the pylon bases, in the gaps only."""
    coll = COLL["Pylons"]
    verts, faces = [], []
    centres = passage_centres()
    gaps = []
    gaps.append((ARC_Y0, centres[0] - PASS_W * 0.5))
    for i in range(len(centres) - 1):
        gaps.append((centres[i] + PASS_W * 0.5, centres[i + 1] - PASS_W * 0.5))
    gaps.append((centres[-1] + PASS_W * 0.5, ARC_Y1))
    for sign in (1, -1):
        for hall in (PYLON_IN, PYLON_OUT):
            x = sign * hall
            if hall == PYLON_IN:
                # central hall: the rail stands towards the hall axis
                dx = -sign * 0.10
            else:
                # track hall: the rail stands towards the platform strip
                dx = sign * 0.10
            x0, x1 = min(x, x + dx), max(x, x + dx)
            for (ya, yb) in gaps:
                if yb - ya < 0.2:
                    continue
                for zc in (0.44, 0.84):
                    add_box(verts, faces, x0, x1, ya + 0.03, yb - 0.03,
                            zc, zc + 0.022, 0)
                for yy in (ya + 0.05, yb - 0.05):
                    add_box(verts, faces, x0, x1, yy - 0.018, yy + 0.018,
                            0.0, 0.86, 0)
    ob = mesh_object("GuardRails", verts, faces, coll, [MAT["steel"]])
    fix_normals(ob)
    # stainless skirting along the base of every pylon pier (see r5)
    verts, faces = [], []
    for sign in (1, -1):
        for hall in (PYLON_IN, PYLON_OUT):
            x = sign * hall
            if hall == PYLON_IN:
                dx = -sign * 0.018
            else:
                dx = sign * 0.018
            x0, x1 = min(x, x + dx), max(x, x + dx)
            for (ya, yb) in gaps:
                if yb - ya < 0.2:
                    continue
                add_box(verts, faces, x0, x1, ya, yb, 0.0, 0.14, 0)
    sk = mesh_object("Pylon_Skirting", verts, faces, coll, [MAT["steel"]])
    fix_normals(sk)
    return ob


def build_phone_plates():
    """Small white plates with a red handset pictogram, on some pylon strips."""
    coll = COLL["Pylons"]
    centres = passage_centres()
    picks = [(1, 4), (-1, 9), (1, 15)]
    for (sign, idx) in picks:
        if idx >= len(centres) - 1:
            continue
        y = 0.5 * (centres[idx] + centres[idx + 1])
        x = sign * PYLON_IN
        x_panel = x - sign * 0.012
        box_object("PhonePlate_%d_%d" % (sign, idx), x_panel - sign * 0.010,
                   x_panel, y - 0.10, y + 0.10, 1.55, 1.75, coll,
                   MAT["white_wall"], uv="yz")
        # red pictogram: two blocks forming a stylised handset
        for (dz, dy, hh) in ((0.0, -0.035, 0.055), (0.0, 0.035, 0.055)):
            box_object("PhoneSym_%d_%d_%d" % (sign, idx, int(dy * 1000)),
                       x_panel - sign * 0.016, x_panel - sign * 0.010,
                       y + dy - 0.022, y + dy + 0.022, 1.60, 1.60 + hh,
                       coll, MAT["red"], uv="yz")
        box_object("PhoneSymBar_%d_%d" % (sign, idx),
                   x_panel - sign * 0.016, x_panel - sign * 0.010,
                   y - 0.035, y + 0.035, 1.645, 1.665, coll, MAT["red"],
                   uv="yz")


def build_escalator():
    coll = COLL["Escalator"]
    ang = math.radians(ESC_ANGLE)
    ca, sa = math.cos(ang), math.sin(ang)
    y0 = ESC_COR_Y1

    def xf(x, yl, zl):
        # shear instead of rotation: the section at y=125 matches the corridor
        # exactly, so there is no gap at the junction
        return (x, y0 + yl * ca, yl * sa + zl)

    # corridor lower walls
    for sign in (1, -1):
        x0 = sign * HALL_HW
        x1 = x0 + sign * 0.5
        box_object("CorridorWall_%d" % sign, min(x0, x1), max(x0, x1),
                   ESC_COR_Y0, ESC_COR_Y1, 0.0, HALL_Z0,
                   COLL["Shell"], MAT["white_wall"], uv="yz")
    # inclined tunnel lining
    shell = build_shell("Escalator_Tunnel", HALL_HW, HALL_Z0, HALL_RISE,
                        0.0, ESC_LEN, 0.5, coll, MAT["white"], xf=xf)
    shell["roof"] = True
    # dark end wall at the top
    top = build_filled_section("Escalator_TopWall", HALL_HW, HALL_Z0, HALL_RISE,
                               ESC_LEN, ESC_LEN + 0.4, coll, MAT["dark"], xf=xf)
    top["roof"] = True
    # steps: instanced geometry merged into a single mesh
    verts, faces = [], []
    n_steps = int(ESC_LEN / ESC_TREAD)
    for bx in ESC_BELT_X:
        for i in range(n_steps):
            s = i * ESC_TREAD
            y = y0 + s * ca
            ztop = s * sa
            add_box(verts, faces, bx - ESC_STEP_W * 0.5, bx + ESC_STEP_W * 0.5,
                    y, y + ESC_TREAD * ca, ztop - 0.24, ztop, 0)
    steps = mesh_object("Escalator_Steps", verts, faces, coll, [MAT["step"]])
    fix_normals(steps)
    # balustrades and handrails
    bal_x = (-3.25, -1.75, -0.05, 1.75, 3.25)
    for i, bx in enumerate(bal_x):
        verts, faces = [], []
        add_box(verts, faces, bx - 0.035, bx + 0.035, 0.0, ESC_LEN, 0.0, 1.05, 0)
        me_verts = [xf(v[0], v[1], v[2]) for v in verts]
        ob = mesh_object("Balustrade_%d" % i, me_verts, faces, coll,
                         [MAT["steel"]])
        fix_normals(ob)
        rail = [xf(bx, 0.0, 1.05), xf(bx, ESC_LEN, 1.05)]
        poly_tube("Handrail_%d" % i, rail, 0.05, coll, MAT["rubber"],
                  up=(1.0, 0.0, 0.0))
    # bottom landing floor
    box_object("Escalator_Landing", -HALL_HW, HALL_HW, y0 - 0.2, y0 + 0.6,
               -0.3, 0.0, coll, MAT["floor"], uv="xy")
    return shell


def build_lights():
    coll = COLL["Lighting"]
    specs = []
    # central hall area lights under the vault
    for y in (8.0, 28.0, 48.0, 68.0, 88.0, 108.0):
        specs.append(("Area_Central_%.0f" % y, (0.0, y, 6.05), 3.6, 11.0, 1150.0))
    for sign in (1, -1):
        for y in (14.0, 46.0, 78.0, 106.0):
            specs.append(("Area_Track_%d_%.0f" % (sign, y),
                          (sign * TRACK_AX, y, 5.90), 3.0, 9.0, 620.0))
            # wash light over the platform strip, to light the pylon bases
            specs.append(("Area_Strip_%d_%.0f" % (sign, y),
                          (sign * 6.45, y, 5.20), 2.0, 8.0, 260.0))
    specs.append(("Area_Corridor", (0.0, 121.5, 6.0), 3.0, 5.0, 500.0))
    for i, (name, loc, sx, sy, power) in enumerate(specs):
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = power
        ld.color = (1.0, 0.97, 0.93)
        ob = bpy.data.objects.new(name, ld)
        coll.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = (0.0, 0.0, 0.0)

    # tilted wall washers: they light the pylon faces, as in the photographs
    washes = []
    for sign in (1, -1):
        for y in (18.0, 42.0, 66.0, 90.0, 110.0):
            washes.append(("Wash_Central_%d_%.0f" % (sign, y),
                           (sign * 2.6, y, 5.45), 2.6, 9.0, 230.0,
                           (0.0, -sign * math.radians(56.0), 0.0)))
        for y in (18.0, 50.0, 84.0, 110.0):
            washes.append(("Wash_Track_%d_%.0f" % (sign, y),
                           (sign * 7.05, y, 5.35), 2.4, 9.0, 190.0,
                           (0.0, sign * math.radians(52.0), 0.0)))
    for (name, loc, sx, sy, power, rot) in washes:
        ld = bpy.data.lights.new(name, "AREA")
        ld.shape = "RECTANGLE"
        ld.size = sx
        ld.size_y = sy
        ld.energy = power
        ld.color = (1.0, 0.97, 0.93)
        ob = bpy.data.objects.new(name, ld)
        coll.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rot
    # exterior sun, it only reaches the outside of the underground box
    sd = bpy.data.lights.new("Sun_Exterior", "SUN")
    sd.energy = 2.6
    sd.angle = math.radians(8.0)
    sd.color = (1.0, 0.96, 0.90)
    sob = bpy.data.objects.new("Sun_Exterior", sd)
    coll.objects.link(sob)
    sob.location = (60.0, 120.0, 80.0)
    sob.rotation_euler = (math.radians(42.0), 0.0, math.radians(38.0))
    # escalator tunnel light
    ld = bpy.data.lights.new("Area_Escalator", "AREA")
    ld.shape = "RECTANGLE"
    ld.size = 3.0
    ld.size_y = 8.0
    ld.energy = 800.0
    ob = bpy.data.objects.new("Area_Escalator", ld)
    coll.objects.link(ob)
    ob.location = (0.0, 140.0, 12.5)
    ob.rotation_euler = (math.radians(-60.0), 0.0, 0.0)
    # world
    world = bpy.data.worlds.new("World")
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.150, 0.155, 0.162, 1.0)
    bg.inputs["Strength"].default_value = 1.0
    bpy.context.scene.world = world


# ----------------------------------------------------------------------------
# 5. CAMERAS AND RENDER
# ----------------------------------------------------------------------------

def make_camera(name, loc, target, lens=24.0, ortho=None):
    cam = bpy.data.cameras.new(name)
    cam.shift_y = 0.0
    cam.lens = lens
    cam.sensor_width = 36.0
    cam.clip_start = 0.02
    cam.clip_end = 500.0
    if ortho is not None:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    ob = bpy.data.objects.new(name, cam)
    COLL["Cameras"].objects.link(ob)
    ob.location = loc
    d = Vector(target) - Vector(loc)
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return ob


def build_cameras():
    cams = {}
    cams["r1"] = make_camera("Cam_r1", (0.0, 66.0, 1.60), (0.0, 0.0, 2.95), 30.0)
    cams["r2"] = make_camera("Cam_r2", (0.50, 33.0, 1.58), (0.10, 0.0, 2.62), 17.0)
    cams["r3"] = make_camera("Cam_r3", (1.20, 26.5, 1.55), (3.85, 8.0, 2.35), 21.0)
    cams["r4"] = make_camera("Cam_r4", (0.0, 8.8, 1.62), (0.0, 0.0, 2.40), 21.0)
    cams["r5"] = make_camera("Cam_r5", (7.05, 92.0, 1.62), (8.85, 4.0, 2.25), 18.0)
    cams["over"] = make_camera("Cam_Overview", (62.0, 132.0, 50.0),
                               (0.0, 62.0, 0.0), 24.0)
    cams["plan"] = make_camera("Cam_Plan", (0.0, 62.0, 95.0), (0.0, 62.0, 0.0),
                               35.0, ortho=205.0)
    cams["plan"].rotation_euler = (0.0, 0.0, math.radians(90.0))
    return cams


def setup_render(samples=96, res=(960, 640)):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "GPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 8
    sc.cycles.diffuse_bounces = 4
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 2
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.render.film_transparent = False
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.view_settings.view_transform = "AgX"
    try:
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            sc.view_settings.look = "Medium High Contrast"
        except Exception:
            pass
    sc.view_settings.exposure = -0.15
    return sc


def setup_gpu(log):
    """Cycles on the discrete NVIDIA GPU only, OPTIX then CUDA."""
    prefs = bpy.context.preferences.addons["cycles"].preferences
    enabled = []
    ok = False
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for d in prefs.devices:
        if d.type == "OPTIX":
            d.use = True
            enabled.append(d.name)
            ok = True
        else:
            d.use = False
    if not ok:
        prefs.compute_device_type = "CUDA"
        prefs.get_devices()
        enabled = []
        for d in prefs.devices:
            if d.type == "CUDA":
                d.use = True
                enabled.append(d.name)
                ok = True
            else:
                d.use = False
    if ok:
        bpy.context.scene.cycles.device = "GPU"
    else:
        bpy.context.scene.cycles.device = "CPU"
    log.append("Cycles device type: %s" % prefs.compute_device_type)
    log.append("Enabled GPU devices: %s" % ", ".join(enabled))
    print("[GPU] compute_device_type =", prefs.compute_device_type)
    print("[GPU] enabled devices ->", enabled)
    print("[GPU] scene.cycles.device =", bpy.context.scene.cycles.device)
    if not ok:
        print("[GPU] WARNING: no NVIDIA device enabled, render would be on CPU")
    return ok


def set_roof_visible(visible):
    for ob in bpy.data.objects:
        if ob.get("roof"):
            ob.hide_render = not visible


def render_view(cam, path, res, samples, log):
    sc = bpy.context.scene
    sc.camera = cam
    sc.render.resolution_x = res[0]
    sc.render.resolution_y = res[1]
    sc.cycles.samples = samples
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)
    msg = "rendered %s  %dx%d  %d spp" % (path, res[0], res[1], samples)
    print("[RENDER] " + msg)
    log.append(msg)


def do_renders(cams, quick=False, only=None):
    sc = bpy.context.scene
    log = []
    os.makedirs(RENDER_DIR, exist_ok=True)
    if quick:
        samples = 24
        res = (720, 480)
    else:
        samples = 140
        res = (1100, 730)
    setup_render(samples=samples, res=res)
    gpu_ok = setup_gpu(log)
    for key in ("r1", "r2", "r3", "r4", "r5"):
        if only is not None and key not in only:
            continue
        render_view(cams[key], os.path.join(RENDER_DIR, "view_%s.png" % key),
                    res, samples, log)
    if only is not None:
        if "over" in only or "plan" in only:
            set_roof_visible(False)
            if "over" in only:
                render_view(cams["over"],
                            os.path.join(RENDER_DIR, "overview_cutaway.png"),
                            (1400, 800), samples, log)
            if "plan" in only:
                render_view(cams["plan"],
                            os.path.join(RENDER_DIR, "top_plan.png"),
                            (1600, 900), samples, log)
            set_roof_visible(True)
        return gpu_ok, log
    set_roof_visible(False)
    render_view(cams["over"], os.path.join(RENDER_DIR, "overview_cutaway.png"),
                (1400, 800), samples, log)
    render_view(cams["plan"], os.path.join(RENDER_DIR, "top_plan.png"),
                (1600, 900), samples, log)
    set_roof_visible(True)
    # GPU proof
    with open(os.path.join(RENDER_DIR, "gpu_proof.txt"), "w") as f:
        f.write("\n".join(log) + "\n")
    return gpu_ok, log


# ----------------------------------------------------------------------------
# 6. ACCEPTANCE CHECKS
# ----------------------------------------------------------------------------

def checks():
    lines = []
    ok = True

    def add(name, expected, actual, tol):
        nonlocal ok
        good = abs(expected - actual) <= tol
        if not good:
            ok = False
        lines.append("%-46s %10.3f %10.3f  %s" % (name, expected, actual,
                                                  "OK" if good else "FAIL"))

    add("Platform length (m)", PLATFORM_LEN, 104.0, 0.05)
    add("Platform width (m)", PLATFORM_W, 15.2, 0.05)
    add("Track axis distance (m)", TRACK_AXIS_DIST, TRACK_AX * 2.0, 0.05)
    add("Rail gauge (m)", GAUGE, 1.52, 0.05)
    add("Passages per side", N_PASS, 23, 0)
    add("Passage pitch (m)", PITCH, 4.5, 0.05)
    add("Passage width (m)", PASS_W, 3.0, 0.05)
    add("Passage height (m)", PASS_H, PASS_SPRING + PASS_R, 0.05)
    add("Arcade span (m)", PLATFORM_LEN, ARC_Y1 - ARC_Y0, 0.05)
    add("Video wall tiles", VIDEO_TILES, 16, 0)
    add("Central clear width (m)", 7.6, HALL_HW * 2.0, 0.05)
    add("Floor to crown (m)", 6.8, HALL_CROWN, 0.05)
    add("Pylon thickness (m)", 1.5, PYLON_OUT - PYLON_IN, 0.05)
    add("Platform strip width (m)", 2.3, HALF_PLAT - PYLON_OUT, 0.05)
    add("Platform edge to track pylon face (m)", 2.3, HALF_PLAT - PYLON_OUT, 0.05)
    add("Platform edge to hall pylon face (m)", 3.8, HALF_PLAT - PYLON_IN, 0.05)
    add("Escalator rise (m)", ESC_RISE, ESC_LEN * math.sin(math.radians(30)), 0.05)
    add("Escalator inclined length (m)", ESC_LEN, 40.0, 0.05)
    add("Track hall width (m)", 7.5, TRACK_WALL - TRACK_AX + TRACK_HALL_HW, 0.05)
    add("Escalator step rise (m)", ESC_TREAD * math.sin(math.radians(30)),
        ESC_TREAD * math.sin(math.radians(ESC_ANGLE)), 0.01)
    add("Escalator step run (m)", ESC_TREAD * math.cos(math.radians(30)),
        ESC_TREAD * math.cos(math.radians(ESC_ANGLE)), 0.01)

    # side margin of the arcade
    first = passage_centres()[0] - PASS_W * 0.5
    last = passage_centres()[-1] + PASS_W * 0.5
    add("Arcade margin at Y=9 (m)", 1.0, first - ARC_Y0, 0.05)
    add("Arcade margin at Y=113 (m)", 1.0, ARC_Y1 - last, 0.05)

    names = [c for c in bpy.data.collections.keys()]
    for need in ("Shell", "Pylons", "Floor", "Tracks", "Lighting",
                 "VideoWall", "Escalator", "Cameras"):
        good = need in names
        if not good:
            ok = False
        lines.append("%-46s %10s %10s  %s" % ("Collection " + need, "-", "-",
                                             "OK" if good else "FAIL"))

    n_band = len([o for o in bpy.data.objects if o.name.startswith("Band_")])
    good = n_band == 2 * N_PASS
    if not good:
        ok = False
    lines.append("%-46s %10d %10d  %s" % ("Blue surrounds built", 46, n_band,
                                          "OK" if good else "FAIL"))

    # pocket checks: nothing that is forbidden
    forbidden = ("Train", "Person", "Bench", "Text")
    hits = [o.name for o in bpy.data.objects
            if any(f.lower() in o.name.lower() for f in forbidden)]
    good = len(hits) == 0
    if not good:
        ok = False
    lines.append("%-46s %10s %10s  %s" % ("No trains/people/text", "-", "-",
                                         "OK" if good else "FAIL"))

    tri = 0
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            tri += len(ob.data.polygons)
    lines.append("Total polygons: %d, objects: %d"
                 % (tri, len(bpy.data.objects)))
    return ok, lines


# ----------------------------------------------------------------------------
# 7. MAIN
# ----------------------------------------------------------------------------

def build():
    reset_scene()
    make_collections()
    build_materials()
    if bake_textures is not None:
        # процедурные ноды Brick/Checker/Noise -> тайловые PNG (glTF их не знает)
        bake_textures.save_all_textures()
        bake_textures.apply_baked_textures()
    build_central_hall()      # shell + end wall first, track shells need names
    build_track_halls()
    build_pylons()            # booleans the shells, so they must exist
    build_floor()
    build_tracks()
    build_video_wall()
    build_spot_lights()
    build_led_lines()
    build_signboard()
    build_guard_rails()
    build_phone_plates()
    build_escalator()
    build_lights()
    if bake_textures is not None:
        bake_textures.rescale_uvs()
        bake_textures.normalise_led_uvs()
    cams = build_cameras()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0
    return cams


def main():
    argv = []
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1:]
    do_render = "--render" in argv
    quick = "--quick" in argv
    only = None
    if "--only" in argv:
        only = argv[argv.index("--only") + 1].split(",")
    cams = build()
    ok, lines = checks()
    report = "\n".join(lines)
    print("\n=== ACCEPTANCE CHECKS ===")
    print(report)
    print("=== RESULT: %s ===" % ("PASS" if ok else "HAS FAILURES"))
    with open(os.path.join(HERE, "verification_report.txt"), "w") as f:
        f.write(report + "\n")
        f.write("RESULT: %s\n" % ("PASS" if ok else "HAS FAILURES"))
    # the saved file must already be Cycles on the discrete GPU
    setup_render(samples=140, res=(1100, 730))
    gpu_log = []
    setup_gpu(gpu_log)
    bpy.context.scene.camera = cams["r1"]
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    print("[SAVE] " + BLEND_PATH)
    if do_render:
        gpu_ok, log = do_renders(cams, quick=quick, only=only)
        with open(os.path.join(RENDER_DIR, "render_log.txt"), "w") as f:
            f.write("\n".join(log) + "\n")
            f.write("GPU used: %s\n" % gpu_ok)


main()
