#!/usr/bin/env python3
"""
Moscow metro intermediate car (81-760 "Oka" inspired) -- 4-car consist.

Procedurally builds a detailed, fully enclosed saloon with:
  * 4 cars, 19.5 m each, coupled with 0.7 m gangways (80.1 m total)
  * 4 double sliding doors per side, individually animated leaves,
    tinted windows, green door displays
  * 6 rows x 6 blue seats + 4 corner single seats per car (40 seats)
  * chrome grab poles, aisle-side overhead rails with hanging grab handles,
    LED ceiling lines
  * decorative waist rails, roof ducts/hatch, underfloor air tanks,
    tactile door strips, ceiling diffusers/speakers, bench-end handles
  * bogies, wheels, underfloor equipment
  * collision meshes with the Godot "-col" suffix

Run headless:
    blender -b --python-exit-code 1 --python metro_train_generator.py -- \
        --out metro_train_4cars.glb --blend metro_train_4cars.blend

The default export also contains three clips: Doors_Left_Open,
Doors_Right_Open and Vibration.  Optional:
    --open-doors   build a static pose with all leaves in the wall pockets
                   and the doorway collision open (no animations).

Blender axes: X = width, Y = length, Z = height.
glTF is exported Y-up, so inside Godot the consist runs along Z as requested.
"""

import argparse
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree


# --------------------------------------------------------------------------
# Dimensions, metres (1 Blender unit = 1 metre = 1 Godot unit)
# --------------------------------------------------------------------------
N_CARS = 4
CAR_LEN = 19.5
CAR_HALF = CAR_LEN / 2.0                    # 9.75
CAR_WIDTH = 2.7
HALF_W = CAR_WIDTH / 2.0                    # 1.35
WALL_T = 0.09
INNER_X = HALF_W - WALL_T                   # 1.26

FLOOR_BOTTOM = 0.95
FLOOR_Z = 1.10                              # saloon floor height above rail
CEIL_Z = FLOOR_Z + 2.30                     # 3.40, interior ceiling
ROOF_TOP = 3.62

CAR_GAP = 0.70
CAR_PITCH = CAR_LEN + CAR_GAP               # 20.20
TRAIN_LEN = N_CARS * CAR_LEN + (N_CARS - 1) * CAR_GAP  # 80.10
CAR_CENTERS = [(i - (N_CARS - 1) / 2.0) * CAR_PITCH for i in range(N_CARS)]

DOOR_W = 1.24
DOOR_HALF = DOOR_W / 2.0
DOOR_Z1 = FLOOR_Z + 1.98                    # 3.08, clear opening height
DOOR_CENTERS = [-7.35, -2.45, 2.45, 7.35]
DOOR_SPANS = [(c - DOOR_HALF, c + DOOR_HALF) for c in DOOR_CENTERS]

# Door leaves.  A leaf is 0.60 m wide and parks 0.62 m past its doorway
# edge, so the wall pocket beside every opening stays blind (no glazing
# may sit there) and the leaf never slides across a window.
LEAF_W = 0.60
LEAF_CLOSED_OFFSET = 0.305                  # leaf centre off the door centre
LEAF_OPEN_OFFSET = DOOR_HALF + 0.31
LEAF_X_CLOSED = HALF_W - 0.03               # flush with the outer skin
LEAF_X_OPEN = HALF_W + 0.075                # runs outside the body skin
POCKET_W = (LEAF_OPEN_OFFSET + LEAF_W / 2.0 + 0.02) - DOOR_HALF   # 0.63

# Solid wall pieces between the door openings.
WALL_SPANS = []
_cursor = -CAR_HALF
for _a, _b in DOOR_SPANS:
    WALL_SPANS.append((_cursor, _a))
    _cursor = _b
WALL_SPANS.append((_cursor, CAR_HALF))
SEAT_BAYS = WALL_SPANS[1:4]                 # 3 window bays between the doors

WINDOW_Z0 = FLOOR_Z + 0.95                  # 2.05
WINDOW_Z1 = FLOOR_Z + 1.90                  # 3.00
WINDOW_W = 1.30

GANGWAY_W = 1.60                            # clear width in the end walls
GANGWAY_Z1 = FLOOR_Z + 2.05                 # 3.15, clear gangway height
GANGWAY_WALL_X = 0.98

SEAT_PITCH = 0.48
SEAT_W = 0.46
SEAT_DEPTH = 0.46
SEATS_PER_BENCH = 6
SEATS_PER_CAR = 2 * len(SEAT_BAYS) * SEATS_PER_BENCH + 4
SEAT_CUSHION_Z = FLOOR_Z + 0.28
SEAT_BACK_Z = FLOOR_Z + 0.42
SEAT_BACK_TOP = SEAT_BACK_Z + 0.60

DISPLAY_Z = 3.24

STATS = {"seats": 0, "doors": 0, "door_leaves": 0,
         "displays": 0, "bogies": 0}

ANIM_FPS = 24
DOOR_POP_FRAME = 8            # leaf clears the body before it starts sliding
DOOR_OPEN_FRAME = 30          # 1.21 s from closed to fully open
VIBRATION_FRAMES = 96         # 4.0 s seamless loop


# --------------------------------------------------------------------------
# Materials
# --------------------------------------------------------------------------
MATS = {}


def make_material(name, base, metallic=0.0, roughness=0.5,
                  emission=None, emission_strength=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base, 1.0)
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Roughness"].default_value = roughness

    if emission is not None:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength

    if alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
        # Blender 4.2+ and older APIs both need a nudge so glTF writes BLEND.
        for attr, value in (("surface_render_method", "BLENDED"),
                            ("blend_method", "BLEND")):
            try:
                setattr(mat, attr, value)
            except (AttributeError, TypeError):
                pass
        mat.use_backface_culling = False
        mat.show_transparent_back = False
    else:
        bsdf.inputs["Alpha"].default_value = 1.0
        mat.use_backface_culling = True

    mat.diffuse_color = (*base, alpha)
    return mat


def build_materials():
    global MATS
    MATS = {
        "body": make_material("Body_DarkBlue", (0.018, 0.042, 0.105),
                              metallic=0.70, roughness=0.36),
        "roof": make_material("Roof_Grey", (0.16, 0.17, 0.18),
                              metallic=0.55, roughness=0.55),
        "roof_dark": make_material("Roof_Equipment", (0.075, 0.08, 0.085),
                                   metallic=0.6, roughness=0.45),
        "wall": make_material("Interior_LightGrey", (0.58, 0.60, 0.58),
                              metallic=0.15, roughness=0.62),
        "door": make_material("Door_Interior", (0.70, 0.71, 0.69),
                              metallic=0.20, roughness=0.50),
        "ceiling": make_material("Ceiling_White", (0.74, 0.75, 0.73),
                                 metallic=0.05, roughness=0.78),
        "floor": make_material("Floor_Lino", (0.30, 0.31, 0.30),
                               metallic=0.0, roughness=0.72),
        "seat": make_material("Seat_Blue", (0.008, 0.060, 0.380),
                              metallic=0.0, roughness=0.88),
        "seat_frame": make_material("Seat_Frame", (0.10, 0.10, 0.11),
                                    metallic=0.55, roughness=0.45),
        "chrome": make_material("Chrome", (0.72, 0.74, 0.78),
                                metallic=1.0, roughness=0.16),
        "steel": make_material("Steel_Dark", (0.08, 0.085, 0.09),
                               metallic=0.85, roughness=0.38),
        "under": make_material("Underframe", (0.030, 0.032, 0.035),
                               metallic=0.4, roughness=0.7),
        "trim": make_material("Black_Trim", (0.008, 0.008, 0.010),
                              metallic=0.25, roughness=0.42),
        "rubber": make_material("Gangway_Rubber", (0.016, 0.016, 0.018),
                                metallic=0.0, roughness=0.95),
        "glass": make_material("Window_Glass_Tinted", (0.025, 0.040, 0.050),
                               metallic=0.0, roughness=0.06, alpha=0.30),
        "green": make_material("Display_Green", (0.005, 0.040, 0.015),
                               metallic=0.0, roughness=0.35,
                               emission=(0.10, 1.0, 0.28),
                               emission_strength=9.0),
        "led": make_material("LED_White", (0.9, 0.9, 0.85),
                             metallic=0.0, roughness=0.4,
                             emission=(1.0, 0.96, 0.88),
                             emission_strength=6.0),
        "warning": make_material("Tactile_Yellow", (0.72, 0.52, 0.015),
                                 metallic=0.0, roughness=0.62),
        "signal_red": make_material("Signal_Red", (0.42, 0.012, 0.010),
                                    metallic=0.10, roughness=0.38),
        "collision": make_material("Collision_Invisible", (0.0, 0.0, 0.0),
                                   roughness=1.0, alpha=0.0),
    }


# --------------------------------------------------------------------------
# Mesh building
# --------------------------------------------------------------------------
class MeshBuilder:
    """Accumulates primitives into one multi-material mesh."""

    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.materials = []

    def _mat_index(self, mat):
        if mat not in self.materials:
            self.materials.append(mat)
        return self.materials.index(mat)

    def box(self, center, size, mat, mat_inner=None, inner_dir=None, rot=None):
        res = bmesh.ops.create_cube(self.bm, size=1.0)
        verts = res["verts"]
        faces = {f for v in verts for f in v.link_faces}

        mat_s = Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        mat_t = Matrix.Translation(Vector(center))
        matrix = mat_t @ (rot if rot is not None else Matrix.Identity(4)) @ mat_s
        bmesh.ops.transform(self.bm, matrix=matrix, verts=verts)

        mi = self._mat_index(mat)
        for face in faces:
            face.material_index = mi

        if mat_inner is not None and inner_dir is not None:
            mi2 = self._mat_index(mat_inner)
            self.bm.normal_update()
            direction = Vector(inner_dir).normalized()
            for face in faces:
                if face.normal.dot(direction) > 0.9:
                    face.material_index = mi2
        return faces

    def cylinder(self, center, radius, depth, axis, mat, segments=16, smooth=True):
        res = bmesh.ops.create_cone(
            self.bm, cap_ends=True, cap_tris=False, segments=segments,
            radius1=radius, radius2=radius, depth=depth,
        )
        verts = res["verts"]
        faces = {f for v in verts for f in v.link_faces}

        rot = Matrix.Identity(4)
        if axis == "X":
            rot = Matrix.Rotation(math.pi / 2.0, 4, "Y")
        elif axis == "Y":
            rot = Matrix.Rotation(math.pi / 2.0, 4, "X")

        matrix = Matrix.Translation(Vector(center)) @ rot
        bmesh.ops.transform(self.bm, matrix=matrix, verts=verts)

        mi = self._mat_index(mat)
        for face in faces:
            face.material_index = mi
            face.smooth = smooth
        return faces

    def translate(self, offset):
        bmesh.ops.translate(self.bm, verts=self.bm.verts, vec=Vector(offset))

    def finish(self, collection, parent=None, hidden=False):
        if not self.bm.faces:
            self.bm.free()
            return None
        mesh = bpy.data.meshes.new(self.name)
        self.bm.to_mesh(mesh)
        self.bm.free()
        for mat in self.materials:
            mesh.materials.append(mat)

        obj = bpy.data.objects.new(self.name, mesh)
        collection.objects.link(obj)
        if parent is not None:
            obj.parent = parent
        if hidden:
            obj.display_type = "WIRE"
        return obj


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def make_empty(name, collection, location=(0.0, 0.0, 0.0)):
    obj = bpy.data.objects.new(name, None)
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 1.0
    obj.location = location
    collection.objects.link(obj)
    return obj


def bay_free_span(y0, y1):
    """Glazing span of one side-wall bay, minus the door pockets.

    A bay that touches a doorway keeps POCKET_W of blind body panel at that
    end for the opened leaf; the car ends have no doors, so the outer bays
    keep the full width there.
    """
    free0, free1 = y0, y1
    for edge in (e for span in DOOR_SPANS for e in span):
        if abs(y0 - edge) < 1e-6:
            free0 = y0 + POCKET_W
        if abs(y1 - edge) < 1e-6:
            free1 = y1 - POCKET_W
    return free0, free1


def windows_for_span(y0, y1):
    """Return window (y0, y1) pairs for one solid side-wall bay."""
    f0, f1 = bay_free_span(y0, y1)
    length = f1 - f0
    center = (f0 + f1) / 2.0
    gap = 0.42
    w = min(WINDOW_W, (length - gap) / 2.0)
    if w >= 0.90:
        offset = (w + gap) / 2.0
        return [
            (center - offset - w / 2.0, center - offset + w / 2.0),
            (center + offset - w / 2.0, center + offset + w / 2.0),
        ]
    w = min(WINDOW_W, length - 0.16)
    return [(center - w / 2.0, center + w / 2.0)]


SEGMENTS = {
    "0": "abcdef",
    "1": "bc",
    "2": "abdeg",
    "3": "abcdg",
    "4": "bcfg",
    "5": "acdfg",
    "6": "acdefg",
    "7": "abc",
    "8": "abcdefg",
    "9": "abcdfg",
}


def add_seven_segment_digit(builder, char, x_plane, y_center, z_center,
                            side, height=0.155, width=0.085, thickness=0.006):
    """Flat 7-segment digit on the YZ plane, facing the saloon."""
    bar = height * 0.135
    segs = {
        "a": (0.0, height / 2.0, width, bar),
        "d": (0.0, -height / 2.0, width, bar),
        "g": (0.0, 0.0, width, bar),
        "b": (width / 2.0, height / 4.0, bar, height / 2.0),
        "c": (width / 2.0, -height / 4.0, bar, height / 2.0),
        "f": (-width / 2.0, height / 4.0, bar, height / 2.0),
        "e": (-width / 2.0, -height / 4.0, bar, height / 2.0),
    }
    # For the right wall the viewer looks along +X, so screen-right is -Y.
    for name in SEGMENTS[char]:
        du, dv, w, h = segs[name]
        builder.box(
            (x_plane, y_center - side * du, z_center + dv),
            (thickness, w, h),
            MATS["green"],
        )


def add_door_display(builder, trim, side, door_y, door_index):
    panel_x = side * (INNER_X - 0.014)
    trim.box((panel_x, door_y, DISPLAY_Z), (0.026, 0.68, 0.22), MATS["trim"])
    trim.box((panel_x - side * 0.002, door_y, DISPLAY_Z + 0.115),
             (0.03, 0.70, 0.018), MATS["trim"])

    plane_x = side * (INNER_X - 0.030)
    text = f"0{door_index}"
    pitch = 0.130
    first = -(len(text) - 1) * pitch / 2.0
    for i, char in enumerate(text):
        add_seven_segment_digit(
            builder, char, plane_x,
            door_y - side * (first + i * pitch),
            DISPLAY_Z, side,
        )
    STATS["displays"] += 1


# --------------------------------------------------------------------------
# Car: exterior shell
# --------------------------------------------------------------------------
def build_side_shell(ext, glass, trim, side):
    x_mid = side * (HALF_W + INNER_X) / 2.0
    inner_dir = (-side, 0.0, 0.0)

    # Lower band (below windows), interrupted by the door openings.
    for y0, y1 in WALL_SPANS:
        ext.box(
            (x_mid, (y0 + y1) / 2.0, (FLOOR_BOTTOM + WINDOW_Z0) / 2.0),
            (WALL_T, y1 - y0, WINDOW_Z0 - FLOOR_BOTTOM),
            MATS["body"], MATS["wall"], inner_dir,
        )
        ext.box(
            (x_mid, (y0 + y1) / 2.0, (WINDOW_Z1 + 3.48) / 2.0),
            (WALL_T, y1 - y0, 3.48 - WINDOW_Z1),
            MATS["body"], MATS["wall"], inner_dir,
        )

        # Window band: pillars and glass.
        windows = windows_for_span(y0, y1)
        cursor = y0
        for w0, w1 in windows:
            if w0 - cursor > 1e-4:
                ext.box(
                    (x_mid, (cursor + w0) / 2.0,
                     (WINDOW_Z0 + WINDOW_Z1) / 2.0),
                    (WALL_T, w0 - cursor, WINDOW_Z1 - WINDOW_Z0),
                    MATS["body"], MATS["wall"], inner_dir,
                )
            cy = (w0 + w1) / 2.0
            glass.box(
                (side * (HALF_W - 0.018), cy,
                 (WINDOW_Z0 + WINDOW_Z1) / 2.0),
                (0.036, w1 - w0, WINDOW_Z1 - WINDOW_Z0),
                MATS["glass"],
            )
            # Black gasket outside and a slim inner bezel.
            for xg, thick in ((side * (HALF_W + 0.003), 0.012),
                              (side * (INNER_X + 0.003), 0.012)):
                for zz in (WINDOW_Z0 + 0.025, WINDOW_Z1 - 0.025):
                    trim.box((xg, cy, zz), (thick, w1 - w0 + 0.06, 0.05),
                             MATS["trim"])
                for yy in (w0 + 0.025, w1 - 0.025):
                    trim.box((xg, yy, (WINDOW_Z0 + WINDOW_Z1) / 2.0),
                             (thick, 0.05, WINDOW_Z1 - WINDOW_Z0 - 0.05),
                             MATS["trim"])
            cursor = w1
        if y1 - cursor > 1e-4:
            ext.box(
                (x_mid, (cursor + y1) / 2.0,
                 (WINDOW_Z0 + WINDOW_Z1) / 2.0),
                (WALL_T, y1 - cursor, WINDOW_Z1 - WINDOW_Z0),
                MATS["body"], MATS["wall"], inner_dir,
            )

    # Door header band and sill below each opening.
    for c in DOOR_CENTERS:
        ext.box(
            (x_mid, c, (DOOR_Z1 + 3.48) / 2.0),
            (WALL_T, DOOR_W + 0.06, 3.48 - DOOR_Z1),
            MATS["body"], MATS["wall"], inner_dir,
        )
        ext.box(
            (x_mid, c, (FLOOR_BOTTOM + FLOOR_Z) / 2.0),
            (WALL_T, DOOR_W, FLOOR_Z - FLOOR_BOTTOM),
            MATS["body"], MATS["wall"], inner_dir,
        )

        # Door frame.
        for s in (-1.0, 1.0):
            trim.box(
                (x_mid, c + s * (DOOR_HALF + 0.03), (FLOOR_Z + 3.12) / 2.0),
                (WALL_T + 0.02, 0.06, 3.12 - FLOOR_Z),
                MATS["trim"],
            )
        trim.box((x_mid, c, (3.08 + 3.13) / 2.0),
                 (WALL_T + 0.02, DOOR_W + 0.12, 0.05), MATS["trim"])
        # Stainless threshold.
        trim.box((side * (INNER_X + 0.01), c, FLOOR_Z + 0.006),
                 (0.16, DOOR_W + 0.06, 0.012), MATS["chrome"])

    # Waist rub rails along every solid body bay.
    for y0, y1 in WALL_SPANS:
        rail_len = y1 - y0 - 0.06
        if rail_len <= 0.1:
            continue
        trim.box((side * (HALF_W + 0.002), (y0 + y1) / 2.0, 1.78),
                 (0.012, rail_len, 0.045), MATS["trim"])
        trim.box((side * (HALF_W + 0.001), (y0 + y1) / 2.0, 1.94),
                 (0.008, rail_len, 0.018), MATS["chrome"])

    # Continuous skirt below floor level, closes the body under the doors.
    ext.box(
        (x_mid, 0.0, (0.95 + FLOOR_Z) / 2.0),
        (WALL_T, CAR_LEN, FLOOR_Z - 0.95),
        MATS["body"], MATS["steel"], inner_dir,
    )
    # Interior skirting line.
    trim.box((side * (INNER_X - 0.004), 0.0, FLOOR_Z + 0.035),
             (0.012, CAR_LEN, 0.07), MATS["trim"])


def build_door_leaf(doors, side, leaf_center_y, x_center, meeting_y):
    mat_inner = (-side, 0.0, 0.0)
    z0 = FLOOR_Z
    z1 = DOOR_Z1

    # Lower panel, body colour outside / light grey inside.
    doors.box(
        (x_center, leaf_center_y, (z0 + 2.25) / 2.0),
        (0.05, 0.60, 2.25 - z0),
        MATS["body"], MATS["door"], mat_inner,
    )
    # Upper part: stiles, top rail and glazing.
    for s in (-1.0, 1.0):
        doors.box(
            (x_center, leaf_center_y + s * 0.27, (2.25 + z1) / 2.0),
            (0.05, 0.06, z1 - 2.25),
            MATS["body"], MATS["door"], mat_inner,
        )
    doors.box((x_center, leaf_center_y, z1 - 0.04),
              (0.05, 0.60, 0.08), MATS["body"], MATS["door"], mat_inner)
    doors.box((x_center, leaf_center_y, 2.29),
              (0.05, 0.60, 0.08), MATS["body"], MATS["door"], mat_inner)

    # Tinted pane.
    doors.box((x_center, leaf_center_y, (2.33 + z1 - 0.08) / 2.0),
              (0.016, 0.44, (z1 - 0.08) - 2.33), MATS["glass"])

    # Black glazing gasket, readable from both sides.
    for xg in (x_center - 0.028, x_center + 0.028):
        for zz in (2.335, z1 - 0.085):
            doors.box((xg, leaf_center_y, zz),
                      (0.012, 0.50, 0.025), MATS["trim"])
        for yy in (leaf_center_y - 0.235, leaf_center_y + 0.235):
            doors.box((xg, yy, (2.33 + z1 - 0.08) / 2.0),
                      (0.012, 0.025, (z1 - 0.08) - 2.33), MATS["trim"])

    # Recessed handle on the saloon side, near the meeting edge.
    doors.box((x_center - side * 0.042, leaf_center_y - side * 0.20, 1.86),
              (0.018, 0.035, 0.22), MATS["chrome"])

    # Half of the black meeting-edge seal; the other leaf carries the
    # opposite half, so the seal separates together with the leaves.
    doors.box((x_center + side * 0.029, meeting_y,
               (z0 + z1) / 2.0),
              (0.012, 0.008, z1 - z0), MATS["rubber"])


def build_doors(collection, parent, prefix, side, open_doors):
    """Build four door pairs on one side as individually animated leaves.

    Returns one record per leaf.  The object origin is at the leaf centre
    so the GLB animation only has to translate the leaf node along X/Y.
    """
    x_closed = side * LEAF_X_CLOSED
    x_open = side * LEAF_X_OPEN
    side_name = "Left" if side < 0.0 else "Right"
    leaves = []

    for idx, c in enumerate(DOOR_CENTERS, start=1):
        for s, tag in ((-1.0, "A"), (1.0, "B")):
            closed_y = c + s * LEAF_CLOSED_OFFSET
            open_y = c + s * LEAF_OPEN_OFFSET
            leaf_y = open_y if open_doors else closed_y
            x_center = x_open if open_doors else x_closed

            builder = MeshBuilder(
                f"{prefix}_Door{side_name}_{idx:02d}_{tag}"
            )
            build_door_leaf(builder, side, leaf_y, x_center,
                            leaf_y - s * 0.300)
            # Centre the mesh on the leaf origin; keep Z in car space.
            builder.translate((-x_center, -leaf_y, 0.0))
            obj = builder.finish(collection, parent)
            obj.location = (x_center, leaf_y, 0.0)
            obj["door_side"] = side_name
            obj["door_index"] = idx
            obj["door_leaf"] = tag

            leaves.append({
                "obj": obj,
                "side": side,
                "closed": (x_closed, closed_y, 0.0),
                "popped": (x_open, closed_y, 0.0),
                "open": (x_open, open_y, 0.0),
            })
            STATS["door_leaves"] += 1
        STATS["doors"] += 1
    return leaves


def build_end_wall(ext, trim, glass, side_end, is_open):
    y_center = side_end * (CAR_HALF - WALL_T / 2.0)
    inner_dir = (0.0, -side_end, 0.0)
    x_mid_side = (HALF_W + GANGWAY_W / 2.0) / 2.0

    if is_open:
        for sx in (-1.0, 1.0):
            ext.box(
                (sx * x_mid_side, y_center, (FLOOR_BOTTOM + CEIL_Z) / 2.0),
                (HALF_W - GANGWAY_W / 2.0, WALL_T, CEIL_Z - FLOOR_BOTTOM),
                MATS["body"], MATS["wall"], inner_dir,
            )
        ext.box(
            (0.0, y_center, (GANGWAY_Z1 + CEIL_Z) / 2.0),
            (GANGWAY_W, WALL_T, CEIL_Z - GANGWAY_Z1),
            MATS["body"], MATS["wall"], inner_dir,
        )
        ext.box(
            (0.0, y_center, (FLOOR_BOTTOM + FLOOR_Z) / 2.0),
            (GANGWAY_W, WALL_T, FLOOR_Z - FLOOR_BOTTOM),
            MATS["body"], MATS["steel"], inner_dir,
        )
        # Rubber frame around the gangway opening.
        for sx in (-1.0, 1.0):
            trim.box(
                (sx * (GANGWAY_W / 2.0 + 0.005), y_center,
                 (FLOOR_Z + GANGWAY_Z1) / 2.0),
                (0.03, WALL_T + 0.05, GANGWAY_Z1 - FLOOR_Z),
                MATS["rubber"],
            )
        trim.box((0.0, y_center, GANGWAY_Z1 + 0.01),
                 (GANGWAY_W + 0.06, WALL_T + 0.05, 0.03), MATS["rubber"])
    else:
        ext.box(
            (0.0, y_center, (FLOOR_BOTTOM + CEIL_Z) / 2.0),
            (CAR_WIDTH, WALL_T, CEIL_Z - FLOOR_BOTTOM),
            MATS["body"], MATS["wall"], inner_dir,
        )
        # End window as a recessed tinted panel on both faces.
        for xg, thick in ((side_end * (CAR_HALF + 0.004), 0.012),
                          (side_end * (CAR_HALF - WALL_T - 0.004), 0.012)):
            glass.box((0.0, xg, 2.55), (1.15, 0.016, 0.66), MATS["glass"])
            for zz in (2.22, 2.88):
                trim.box((0.0, xg, zz), (1.24, thick, 0.05), MATS["trim"])
            for xx in (-0.60, 0.60):
                trim.box((xx, xg, 2.55), (0.05, thick, 0.71), MATS["trim"])

        # Emergency intercom panel beside the end window.
        y_inner = y_center - side_end * (WALL_T / 2.0 + 0.012)
        trim.box((0.82, y_inner, 2.18), (0.20, 0.025, 0.30),
                 MATS["trim"])
        for zz, mat in ((2.26, MATS["green"]),
                        (2.08, MATS["signal_red"])):
            trim.box((0.82, y_inner - side_end * 0.015, zz),
                     (0.075, 0.012, 0.075), mat)


def build_roof(ext):
    ext.box((0.0, 0.0, (3.44 + ROOF_TOP) / 2.0),
            (CAR_WIDTH - 0.04, CAR_LEN, ROOF_TOP - 3.44), MATS["roof"])
    # Roof shoulders, slightly inset, give the body a softer silhouette.
    for sx in (-1.0, 1.0):
        ext.box((sx * (HALF_W - 0.035), 0.0, 3.455),
                (0.07, CAR_LEN, 0.08), MATS["roof"])
    # Air-conditioning / vent blocks.
    for yy in (-5.2, 5.2):
        ext.box((0.0, yy, 3.70), (1.45, 2.0, 0.16), MATS["roof_dark"])
        ext.box((0.0, yy, 3.792), (0.62, 1.5, 0.025), MATS["under"])
        for sx in (-1.0, 1.0):
            ext.box((sx * 0.55, yy, 3.785), (0.16, 1.7, 0.02), MATS["under"])

    # Cable ducts between the air-conditioning blocks.
    for sx in (-1.0, 1.0):
        for y0, y1 in ((-7.8, -6.35), (-4.05, -0.9),
                       (0.9, 4.05), (6.35, 7.8)):
            ext.box((sx * 0.95, (y0 + y1) / 2.0, 3.635),
                    (0.085, y1 - y0, 0.030), MATS["roof_dark"])

    # Low-profile antenna bases, still inside the roof envelope.
    for yy in (-6.9, 6.9):
        ext.cylinder((0.0, yy, 3.665), 0.050, 0.05, "Z",
                     MATS["roof_dark"], segments=12)
        ext.cylinder((0.0, yy, 3.705), 0.016, 0.09, "Z",
                     MATS["steel"], segments=8)

    # Recessed roof hatch between the two equipment blocks.
    ext.box((0.0, 0.0, 3.632), (0.72, 0.92, 0.024), MATS["roof_dark"])
    ext.box((0.0, 0.0, 3.647), (0.58, 0.78, 0.010), MATS["under"])


# --------------------------------------------------------------------------
# Car: interior
# --------------------------------------------------------------------------
def build_interior(interior, lights, trim):
    interior.box((0.0, 0.0, (FLOOR_BOTTOM + FLOOR_Z) / 2.0),
                 (2.0 * INNER_X, CAR_LEN, FLOOR_Z - FLOOR_BOTTOM),
                 MATS["steel"], MATS["floor"], (0.0, 0.0, 1.0))
    interior.box((0.0, 0.0, (CEIL_Z + 3.44) / 2.0),
                 (2.0 * INNER_X, CAR_LEN, 0.04),
                 MATS["ceiling"], MATS["ceiling"], (0.0, 0.0, -1.0))

    # Recessed longitudinal LED lines.
    for x in (-0.55, 0.55):
        trim.box((x, 0.0, 3.398), (0.17, CAR_LEN - 0.5, 0.03),
                 MATS["trim"])
        lights.box((x, 0.0, 3.381), (0.085, CAR_LEN - 0.6, 0.014),
                   MATS["led"])

    # Gangway end pillars / door reveal inside the saloon.
    for side_end in (-1.0, 1.0):
        for sx in (-1.0, 1.0):
            trim.box((sx * (GANGWAY_W / 2.0 + 0.03),
                      side_end * (CAR_HALF - 0.10),
                      (FLOOR_Z + GANGWAY_Z1) / 2.0),
                     (0.06, 0.02, GANGWAY_Z1 - FLOOR_Z), MATS["wall"])

    # Yellow tactile warning strip at every door threshold.
    for side in (-1.0, 1.0):
        for c in DOOR_CENTERS:
            interior.box(
                (side * (INNER_X - 0.20), c, FLOOR_Z + 0.004),
                (0.16, DOOR_W - 0.04, 0.005), MATS["warning"],
            )

    # Ceiling diffusers between the two LED lines.
    for yy in (-7.0, -3.5, 0.0, 3.5, 7.0):
        interior.box((0.0, yy, 3.382), (0.68, 0.26, 0.030),
                     MATS["trim"])
        for i in range(5):
            interior.box((0.0, yy - 0.09 + i * 0.045, 3.365),
                         (0.52, 0.012, 0.012), MATS["steel"])

    # Small ceiling speakers beside each doorway.
    for c in DOOR_CENTERS:
        for side in (-1.0, 1.0):
            interior.box((side * 0.96, c, 3.376),
                         (0.18, 0.20, 0.055), MATS["trim"])

    # Fire extinguishers on the wall next to the outer doorways.
    for side, c in ((-1.0, DOOR_CENTERS[0]), (1.0, DOOR_CENTERS[-1])):
        x_fire = side * (INNER_X - 0.09)
        y_fire = c + 0.82
        interior.cylinder((x_fire, y_fire, 1.43), 0.058, 0.46, "Z",
                          MATS["signal_red"], segments=12)
        interior.cylinder((x_fire, y_fire, 1.68), 0.030, 0.05, "Z",
                          MATS["trim"], segments=10)
        for zz in (1.28, 1.58):
            interior.box((x_fire, y_fire, zz),
                         (0.14, 0.14, 0.018), MATS["trim"])


def build_bench(seats, side, y0, y1):
    """A longitudinal 6-seat bench between two doors."""
    bay_center = (y0 + y1) / 2.0
    total = SEATS_PER_BENCH * SEAT_PITCH - (SEAT_PITCH - SEAT_W)  # 2.86
    x_wall = side * INNER_X
    x_cushion = side * (INNER_X - 0.25)
    x_back = side * (INNER_X - 0.055)

    seats.box(
        (side * (INNER_X - 0.25), bay_center,
         (FLOOR_Z + SEAT_CUSHION_Z) / 2.0),
        (0.46, total, SEAT_CUSHION_Z - FLOOR_Z),
        MATS["seat_frame"],
    )
    for i in range(SEATS_PER_BENCH):
        y = bay_center + (i - (SEATS_PER_BENCH - 1) / 2.0) * SEAT_PITCH
        seats.box((x_cushion, y, SEAT_CUSHION_Z + 0.06),
                  (SEAT_DEPTH, SEAT_W, 0.13), MATS["seat"])
        seats.box((x_cushion - side * 0.015, y, SEAT_CUSHION_Z + 0.02),
                  (SEAT_DEPTH + 0.02, SEAT_W + 0.012, 0.02),
                  MATS["seat_frame"])
        tilt = Matrix.Rotation(side * 0.10, 4, "Y")
        seats.box(
            (x_back, y, (SEAT_BACK_Z + SEAT_BACK_TOP) / 2.0),
            (0.10, SEAT_W, SEAT_BACK_TOP - SEAT_BACK_Z),
            MATS["seat"], rot=tilt,
        )
        STATS["seats"] += 1

    # End panels of the bench, each with a small chrome grab handle.
    for s in (-1.0, 1.0):
        end_y = bay_center + s * (total / 2.0 + 0.02)
        seats.box((side * (INNER_X - 0.25), end_y,
                   (FLOOR_Z + 1.55) / 2.0),
                  (0.46, 0.03, 0.45), MATS["seat_frame"])
        handle_x = side * (INNER_X - 0.47)
        seats.cylinder((handle_x, end_y, 1.36), 0.012, 0.34, "Z",
                       MATS["chrome"], segments=8)
        for zz in (1.19, 1.53):
            seats.box((handle_x, end_y, zz),
                      (0.035, 0.035, 0.024), MATS["chrome"])


def build_single_seats(seats):
    """Two single blue chairs at each car end (one per side)."""
    for side_end in (-1.0, 1.0):
        for side in (-1.0, 1.0):
            y = side_end * 9.02
            x_cushion = side * (INNER_X - 0.29)
            seats.box(
                (x_cushion, y, (FLOOR_Z + SEAT_CUSHION_Z) / 2.0),
                (0.52, 0.54, SEAT_CUSHION_Z - FLOOR_Z),
                MATS["seat_frame"],
            )
            seats.box((x_cushion, y, SEAT_CUSHION_Z + 0.06),
                      (0.52, 0.54, 0.13), MATS["seat"])
            # Backrest against the car end wall.
            tilt = Matrix.Rotation(-side_end * 0.10, 4, "X")
            seats.box(
                (x_cushion, side_end * 9.40,
                 (SEAT_BACK_Z + SEAT_BACK_TOP) / 2.0),
                (0.52, 0.10, SEAT_BACK_TOP - SEAT_BACK_Z),
                MATS["seat"], rot=tilt,
            )
            STATS["seats"] += 1


def add_grab_handle(rails, x, y, rail_z):
    """Black grab loop hanging from an overhead rail."""
    # Sleeve clamped around the tube.
    rails.cylinder((x, y, rail_z), 0.027, 0.055, "Y",
                   MATS["trim"], segments=10)
    # Flat strap down to the loop.  The loop plane faces along the aisle,
    # so passengers walking down the car see the opening, not its edge.
    rails.box((x, y, rail_z - 0.065),
              (0.042, 0.016, 0.100), MATS["trim"])
    loop_top = rail_z - 0.110
    loop_bottom = rail_z - 0.225
    for sx in (-1.0, 1.0):
        rails.cylinder(
            (x + sx * 0.055, y, (loop_top + loop_bottom) / 2.0),
            0.014, loop_top - loop_bottom, "Z", MATS["trim"], segments=10,
        )
    for zz in (loop_top, loop_bottom):
        rails.cylinder((x, y, zz), 0.014, 0.138, "X",
                       MATS["trim"], segments=10)


def build_handrails(rails):
    # Vertical poles at every doorway.
    for side in (-1.0, 1.0):
        for c in DOOR_CENTERS:
            for s in (-1.0, 1.0):
                y = c + s * 0.58
                rails.cylinder((side * 1.18, y, (FLOOR_Z + CEIL_Z) / 2.0),
                               0.021, CEIL_Z - FLOOR_Z, "Z",
                               MATS["chrome"], segments=12)
                for z in (FLOOR_Z + 0.02, CEIL_Z - 0.02):
                    rails.cylinder((side * 1.18, y, z), 0.036, 0.03, "Z",
                                   MATS["chrome"], segments=12)

    # Overhead rails run along the aisle edge, not over the benches.
    # Each bay is hung from the ceiling and carries black grab loops.
    for y0, y1 in SEAT_BAYS:
        cy = (y0 + y1) / 2.0
        for side in (-1.0, 1.0):
            rails.cylinder((side * 0.72, cy, 2.96), 0.020,
                           (y1 - y0) - 0.30, "Y", MATS["chrome"], segments=12)
            for yy in (y0 + 0.18, y1 - 0.18):
                # Ceiling hanger with a small mounting plate.
                rails.cylinder(
                    (side * 0.72, yy, (2.96 + CEIL_Z) / 2.0),
                    0.014, CEIL_Z - 2.96, "Z", MATS["chrome"], segments=10,
                )
                rails.box((side * 0.72, yy, CEIL_Z - 0.012),
                          (0.075, 0.075, 0.024), MATS["chrome"])
            # Four grab handles per bay, evenly spaced.
            for i in range(4):
                yy = y0 + (i + 0.5) * (y1 - y0) / 4.0
                add_grab_handle(rails, side * 0.72, yy, 2.96)


def build_undercarriage(under, couplers=(-1.0, 1.0)):
    # Main underframe and equipment boxes.
    under.box((0.0, 0.0, 0.91), (2.56, CAR_LEN - 0.1, 0.14), MATS["under"])
    for yy in (-3.55, 0.0, 3.55):
        under.box((0.0, yy, 0.735), (1.55, 1.55, 0.29), MATS["under"])
        under.box((0.0, yy, 0.885), (1.15, 1.2, 0.04), MATS["roof_dark"])
        for xx in (-0.58, 0.58):
            under.box((xx, yy, 0.74), (0.07, 1.3, 0.18), MATS["steel"])

    # Couplers, mostly hidden under the bellows.  The outer ends of the
    # consist stay inside the 80.1 m envelope.
    for side_end in couplers:
        under.box((0.0, side_end * 9.88, 0.68),
                  (0.46, 0.26, 0.24), MATS["steel"])
        under.box((0.0, side_end * 9.79, 0.55),
                  (0.24, 0.18, 0.16), MATS["under"])

    # Air reservoirs and their retaining straps.
    for yy in (-2.15, 2.15):
        for sx in (-1.0, 1.0):
            under.cylinder((sx * 0.78, yy, 0.52), 0.155, 1.20, "Y",
                           MATS["steel"], segments=16)
            for dy in (-0.42, 0.42):
                under.box((sx * 0.78, yy + dy, 0.52),
                          (0.34, 0.055, 0.34), MATS["under"])

    # Cable conduits under the saloon floor.
    for sx in (-1.0, 1.0):
        under.cylinder((sx * 1.06, 0.0, 0.86), 0.030, CAR_LEN - 0.6, "Y",
                       MATS["steel"], segments=8)

    for yy in (-6.4, 6.4):
        build_bogie(under, yy)
        STATS["bogies"] += 1


def build_bogie(under, y):
    for sx in (-1.0, 1.0):
        under.box((sx * 0.92, y, 0.72), (0.10, 2.20, 0.22), MATS["under"])
        under.box((sx * 0.92, y, 0.58), (0.12, 1.40, 0.10), MATS["steel"])
    under.box((0.0, y, 0.80), (1.90, 0.40, 0.18), MATS["under"])
    under.box((0.0, y, 0.60), (0.82, 1.18, 0.34), MATS["under"])

    for ay in (-0.90, 0.90):
        under.cylinder((0.0, y + ay, 0.43), 0.055, 1.70, "X",
                       MATS["steel"], segments=12)
        for sx in (-1.0, 1.0):
            under.cylinder((sx * 0.78, y + ay, 0.43), 0.43, 0.14, "X",
                           MATS["steel"], segments=24)
            under.cylinder((sx * 0.86, y + ay, 0.43), 0.16, 0.05, "X",
                           MATS["chrome"], segments=16)
            under.box((sx * 0.90, y + ay + 0.26, 0.58),
                      (0.10, 0.26, 0.22), MATS["under"])
    for sx in (-1.0, 1.0):
        for ay in (-0.55, 0.55):
            under.cylinder((sx * 0.84, y + ay, 0.70), 0.095, 0.26, "Z",
                           MATS["chrome"], segments=12)


# --------------------------------------------------------------------------
# Gangways
# --------------------------------------------------------------------------
def build_gangway(idx, y_center, collection):
    root = make_empty(f"Gangway_{idx:02d}", collection, (0.0, y_center, 0.0))
    b = MeshBuilder(f"Gangway{idx:02d}_Bellows")
    half = CAR_GAP / 2.0

    for sx in (-1.0, 1.0):
        b.box((sx * GANGWAY_WALL_X, 0.0, (1.05 + 3.22) / 2.0),
              (0.05, CAR_GAP, 2.17), MATS["rubber"])
        b.box((sx * (GANGWAY_WALL_X - 0.035), 0.0, (0.90 + 1.08) / 2.0),
              (0.10, CAR_GAP, 0.18), MATS["under"])
    b.box((0.0, 0.0, 3.25), (2.06, CAR_GAP, 0.06), MATS["rubber"])

    # Corrugated ribs outside the continuous bellows walls.
    ribs = 7
    for i in range(ribs):
        yy = -half + (i + 0.5) * (CAR_GAP / ribs)
        extra = 0.018 if i % 2 == 0 else 0.050
        for sx in (-1.0, 1.0):
            b.box((sx * (GANGWAY_WALL_X + 0.025 + extra / 2.0), yy,
                   (1.05 + 3.22) / 2.0),
                  (0.03 + extra, 0.05, 2.17), MATS["rubber"])
        b.box((0.0, yy, 3.22), (2.02 + 2.0 * extra, 0.05, 0.06),
              MATS["rubber"])

    # Walkable bridge plate and tread strips.
    b.box((0.0, 0.0, 1.08), (GANGWAY_W - 0.02, CAR_GAP + 0.12, 0.04),
          MATS["steel"])
    for yy in (-0.18, 0.0, 0.18):
        b.box((0.0, yy, 1.101), (GANGWAY_W - 0.12, 0.025, 0.004),
              MATS["steel"])

    floor_coll = MeshBuilder(f"Gangway{idx:02d}_Floor-col")
    floor_coll.box((0.0, 0.0, 1.07),
                   (GANGWAY_W - 0.02, CAR_GAP + 0.16, 0.06),
                   MATS["collision"])
    floor_obj = floor_coll.finish(collection, root, hidden=True)

    walls_coll = MeshBuilder(f"Gangway{idx:02d}_Walls-col")
    for sx in (-1.0, 1.0):
        walls_coll.box((sx * (GANGWAY_WALL_X + 0.01), 0.0,
                        (FLOOR_Z + 3.22) / 2.0),
                       (0.12, CAR_GAP, 3.22 - FLOOR_Z), MATS["collision"])
    walls_coll.box((0.0, 0.0, 3.23), (2.06, CAR_GAP, 0.10),
                   MATS["collision"])
    walls_obj = walls_coll.finish(collection, root, hidden=True)

    roof_coll = MeshBuilder(f"Gangway{idx:02d}_Roof-col")
    roof_coll.box((0.0, 0.0, 3.25), (2.06, CAR_GAP, 0.07),
                  MATS["collision"])
    roof_obj = roof_coll.finish(collection, root, hidden=True)

    bellows = b.finish(collection, root)
    return root, bellows, floor_obj, walls_obj, roof_obj


# --------------------------------------------------------------------------
# Collisions for one car
# --------------------------------------------------------------------------
def build_collisions(idx, collection, parent):
    prefix = f"Car{idx:02d}"

    floor_b = MeshBuilder(prefix + "_Floor-col")
    floor_b.box((0.0, 0.0, 1.055),
                (2.0 * INNER_X, CAR_LEN, 0.09), MATS["collision"])
    floor_obj = floor_b.finish(collection, parent, hidden=True)

    walls_b = MeshBuilder(prefix + "_Walls-col")
    # Leave the doorway clear here; the animated side collision panels
    # (Doors_Left-col / Doors_Right-col) fill these gaps while closed.
    for y0, y1 in WALL_SPANS:
        for sx in (-1.0, 1.0):
            walls_b.box((sx * (INNER_X + WALL_T / 2.0), (y0 + y1) / 2.0,
                         (FLOOR_Z + CEIL_Z) / 2.0),
                        (WALL_T, y1 - y0, CEIL_Z - FLOOR_Z),
                        MATS["collision"])
    for c in DOOR_CENTERS:
        for sx in (-1.0, 1.0):
            walls_b.box((sx * (INNER_X + WALL_T / 2.0), c,
                         (DOOR_Z1 + CEIL_Z) / 2.0),
                        (WALL_T, DOOR_W, CEIL_Z - DOOR_Z1),
                        MATS["collision"])

    # End walls (all cars): side cheeks + header, or solid for closed ends.
    for side_end in (-1.0, 1.0):
        closed = (idx == 1 and side_end < 0) or (idx == N_CARS and side_end > 0)
        y = side_end * (CAR_HALF - WALL_T / 2.0)
        if closed:
            walls_b.box((0.0, y, (FLOOR_Z + CEIL_Z) / 2.0),
                        (CAR_WIDTH, WALL_T, CEIL_Z - FLOOR_Z),
                        MATS["collision"])
        else:
            for sx in (-1.0, 1.0):
                walls_b.box((sx * (GANGWAY_W / 2.0 + (HALF_W - GANGWAY_W / 2.0) / 2.0),
                             y, (FLOOR_Z + GANGWAY_Z1) / 2.0),
                            (HALF_W - GANGWAY_W / 2.0, WALL_T,
                             GANGWAY_Z1 - FLOOR_Z), MATS["collision"])
            walls_b.box((0.0, y, (GANGWAY_Z1 + CEIL_Z) / 2.0),
                        (GANGWAY_W, WALL_T, CEIL_Z - GANGWAY_Z1),
                        MATS["collision"])
    walls_obj = walls_b.finish(collection, parent, hidden=True)

    seats_b = MeshBuilder(prefix + "_Seats-col")
    for y0, y1 in SEAT_BAYS:
        cy = (y0 + y1) / 2.0
        total = SEATS_PER_BENCH * SEAT_PITCH - (SEAT_PITCH - SEAT_W)
        for side in (-1.0, 1.0):
            seats_b.box((side * 0.98, cy, 1.58),
                        (0.54, total + 0.06, 0.96), MATS["collision"])
    for side_end in (-1.0, 1.0):
        for side in (-1.0, 1.0):
            seats_b.box((side * (INNER_X - 0.29), side_end * 9.19, 1.60),
                        (0.56, 1.10, 1.00), MATS["collision"])
    seats_obj = seats_b.finish(collection, parent, hidden=True)

    roof_b = MeshBuilder(prefix + "_Roof-col")
    roof_b.box((0.0, 0.0, 3.43), (2.0 * INNER_X, CAR_LEN, 0.06),
               MATS["collision"])
    roof_obj = roof_b.finish(collection, parent, hidden=True)

    return floor_obj, walls_obj, seats_obj, roof_obj


def build_door_collisions(collection, root, open_doors):
    """One sliding collision panel set per train side.

    Each set contains all 16 door panels of that side.  A panel is 1.24 m
    wide, so moving the whole set by 1.24 m uncovers every doorway on the
    side while the panels hide inside the adjacent wall/window bays.
    """
    panels = {}
    slide = DOOR_W if open_doors else 0.0
    for side, name in ((-1.0, "Doors_Left-col"),
                       (1.0, "Doors_Right-col")):
        b = MeshBuilder(name)
        for car_y in CAR_CENTERS:
            for c in DOOR_CENTERS:
                b.box((side * (INNER_X + WALL_T / 2.0), car_y + c,
                       (FLOOR_Z + DOOR_Z1) / 2.0),
                      (WALL_T, DOOR_W, DOOR_Z1 - FLOOR_Z),
                      MATS["collision"])
        obj = b.finish(collection, root, hidden=True)
        obj.location = (0.0, slide, 0.0)
        obj["door_side"] = "Left" if side < 0.0 else "Right"
        panels[side] = obj
    return panels


# --------------------------------------------------------------------------
# Assemble one car
# --------------------------------------------------------------------------
def build_car(idx, y_center, collection, open_doors):
    car_root = make_empty(f"Car_{idx:02d}", collection, (0.0, y_center, 0.0))
    p = f"Car{idx:02d}"

    ext = MeshBuilder(p + "_Body")
    glass = MeshBuilder(p + "_Glass")
    trim = MeshBuilder(p + "_Trim")
    interior = MeshBuilder(p + "_Interior")
    seats = MeshBuilder(p + "_Seats")
    rails = MeshBuilder(p + "_Handrails")
    lights = MeshBuilder(p + "_Lighting")
    displays = MeshBuilder(p + "_Displays")
    under = MeshBuilder(p + "_Undercarriage")

    door_leaves = []
    for side in (-1.0, 1.0):
        build_side_shell(ext, glass, trim, side)
        door_leaves.extend(
            build_doors(collection, car_root, p, side, open_doors)
        )
        for door_index, door_y in enumerate(DOOR_CENTERS, start=1):
            add_door_display(displays, trim, side, door_y, door_index)

    build_end_wall(ext, trim, glass, -1.0, is_open=not (idx == 1))
    build_end_wall(ext, trim, glass, 1.0, is_open=not (idx == N_CARS))
    build_roof(ext)
    build_interior(interior, lights, trim)

    for side in (-1.0, 1.0):
        for y0, y1 in SEAT_BAYS:
            build_bench(seats, side, y0, y1)
    build_single_seats(seats)
    build_handrails(rails)
    couplers = []
    if idx != 1:
        couplers.append(-1.0)
    if idx != N_CARS:
        couplers.append(1.0)
    build_undercarriage(under, couplers)

    visual = {}
    for builder in (ext, glass, trim, interior, seats, rails, lights,
                    displays, under):
        obj = builder.finish(collection, car_root)
        visual[builder.name] = obj

    collisions = build_collisions(idx, collection, car_root)
    return car_root, visual, collisions, door_leaves


# --------------------------------------------------------------------------
# Validation of walkability
# --------------------------------------------------------------------------
def collision_bvh(objs):
    verts = []
    polys = []
    for obj in objs:
        if obj is None or obj.type != "MESH":
            continue
        mesh = obj.data
        mw = obj.matrix_world
        base = len(verts)
        verts.extend([mw @ v.co for v in mesh.vertices])
        for poly in mesh.polygons:
            polys.append(tuple(base + i for i in poly.vertices))
    return BVHTree.FromPolygons(verts, polys, all_triangles=False)


def check_corridor(collision_objs):
    """The 1.2 m wide central aisle must be free along the whole train."""
    x0, x1 = -0.60, 0.60
    z0, z1 = 1.22, 2.94
    y0, y1 = -TRAIN_LEN / 2.0 + 0.20, TRAIN_LEN / 2.0 - 0.20
    corners = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 1, 2), (0, 2, 3), (4, 6, 5), (4, 7, 6),
        (0, 4, 5), (0, 5, 1), (1, 5, 6), (1, 6, 2),
        (2, 6, 7), (2, 7, 3), (3, 7, 4), (3, 4, 0),
    ]
    corridor = BVHTree.FromPolygons(corners, faces, all_triangles=False)
    total = 0
    for obj in collision_objs:
        if obj is None or obj.type != "MESH":
            continue
        tree = collision_bvh([obj])
        hits = tree.overlap(corridor)
        if hits:
            total += len(hits)
            print(f"  BLOCKED BY {obj.name}: {len(hits)}")
    if total:
        raise RuntimeError(
            f"Central aisle is blocked: {total} collision overlaps"
        )
    print("CORRIDOR OK: 1.20 m x 1.72 m clear along the full 80.1 m train")


# --------------------------------------------------------------------------
# Export
# --------------------------------------------------------------------------
def parse_args():
    argv = sys.argv
    if "--" in argv:
        argv = argv[argv.index("--") + 1:]
    else:
        argv = []
    parser = argparse.ArgumentParser()
    parser.add_argument("--out", default="metro_train_4cars.glb")
    parser.add_argument("--blend", default=None)
    parser.add_argument("--open-doors", action="store_true")
    args = parser.parse_args(argv)
    if args.blend is None:
        args.blend = ("metro_train_4cars_open_doors.blend"
                      if args.open_doors else "metro_train_4cars.blend")
    return args


def build_animations(root, door_leaves, door_collisions):
    """Create two one-way door clips and one seamless vibration clip.

    All leaves on one train side share a single action; each leaf owns an
    action slot, so the glTF exporter writes one animation per side instead
    of one animation per leaf.  Left/right are defined looking from Car_01
    towards Car_04: left = -X, right = +X.
    """
    scene = bpy.context.scene
    scene.render.fps = ANIM_FPS
    scene.frame_start = 1
    scene.frame_end = VIBRATION_FRAMES + 1

    by_side = {-1.0: [], 1.0: []}
    for leaf in door_leaves:
        by_side[leaf["side"]].append(leaf)
    expected = N_CARS * 4 * 2
    assert len(by_side[-1.0]) == expected, len(by_side[-1.0])
    assert len(by_side[1.0]) == expected, len(by_side[1.0])

    clips = {}
    for side, name in ((-1.0, "Doors_Left_Open"),
                       (1.0, "Doors_Right_Open")):
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        for leaf in by_side[side]:
            obj = leaf["obj"]
            slot = action.slots.new(id_type="OBJECT", name=obj.name)
            obj.animation_data_create()
            obj.animation_data.action = action
            obj.animation_data.action_slot = slot

            obj.location = leaf["closed"]
            obj.keyframe_insert("location", frame=1)
            obj.keyframe_insert("location", frame=4)
            # Plug motion: the leaf steps out of the body first, so it can
            # travel along the blind pocket panel without touching the
            # door frame, the rub rails or the window glazing.
            obj.location = leaf["popped"]
            obj.keyframe_insert("location", frame=DOOR_POP_FRAME)
            obj.location = leaf["open"]
            obj.keyframe_insert("location", frame=DOOR_OPEN_FRAME)

        # The invisible side panel set travels with the same clip, so the
        # doorway becomes physically passable only on the opened side.
        coll = door_collisions[side]
        slot = action.slots.new(id_type="OBJECT", name=coll.name)
        coll.animation_data_create()
        coll.animation_data.action = action
        coll.animation_data.action_slot = slot
        coll.location = (0.0, 0.0, 0.0)
        coll.keyframe_insert("location", frame=1)
        coll.keyframe_insert("location", frame=4)
        coll.location = (0.0, DOOR_W, 0.0)
        coll.keyframe_insert("location", frame=DOOR_OPEN_FRAME)
        clips[name] = action

    # Whole-consist vibration: vertical bounce plus a tiny roll around the
    # longitudinal axis.  Integer sine cycles make frame 97 match frame 1.
    action = bpy.data.actions.new("Vibration")
    action.use_fake_user = True
    slot = action.slots.new(id_type="OBJECT", name=root.name)
    root.animation_data_create()
    root.animation_data.action = action
    root.animation_data.action_slot = slot
    root.rotation_mode = "XYZ"

    for frame in range(1, VIBRATION_FRAMES + 2):
        t = (frame - 1) / float(VIBRATION_FRAMES)
        z = (0.006 * math.sin(2.0 * math.pi * 3.0 * t)
             + 0.0025 * math.sin(2.0 * math.pi * 7.0 * t))
        roll = (0.0030 * math.sin(2.0 * math.pi * 2.0 * t)
                + 0.0012 * math.sin(2.0 * math.pi * 5.0 * t))
        root.location = (0.0, 0.0, z)
        root.rotation_euler = (0.0, roll, 0.0)
        root.keyframe_insert("location", frame=frame)
        root.keyframe_insert("rotation_euler", frame=frame)
    clips["Vibration"] = action

    scene.frame_set(1)
    print("ANIMATIONS %s | leaves per side %d" % (list(clips), expected))
    return clips


def main():
    args = parse_args()

    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0

    build_materials()

    collection = bpy.data.collections.new("MetroTrain_4Cars")
    scene.collection.children.link(collection)

    root = make_empty("MetroTrain_4Cars", collection)
    root.empty_display_size = 2.0

    collision_objs = []
    door_leaves = []
    for i, y_center in enumerate(CAR_CENTERS):
        car_root, _, collisions, leaves = build_car(
            i + 1, y_center, collection, args.open_doors,
        )
        car_root.parent = root
        collision_objs.extend(collisions)
        door_leaves.extend(leaves)

    for i in range(N_CARS - 1):
        gap_center = (CAR_CENTERS[i] + CAR_CENTERS[i + 1]) / 2.0
        _, _, floor_c, walls_c, roof_c = build_gangway(
            i + 1, gap_center, collection,
        )
        gap_root = bpy.data.objects[f"Gangway_{i + 1:02d}"]
        gap_root.parent = root
        collision_objs.extend([floor_c, walls_c, roof_c])

    door_collisions = build_door_collisions(
        collection, root, args.open_doors,
    )
    collision_objs.extend(door_collisions.values())

    if not args.open_doors:
        build_animations(root, door_leaves, door_collisions)
    else:
        print("ANIMATIONS disabled for the static open-doors variant")

    # Expected content checks.
    assert STATS["seats"] == N_CARS * SEATS_PER_CAR, STATS
    assert STATS["doors"] == N_CARS * 8, STATS
    assert STATS["door_leaves"] == N_CARS * 8 * 2, STATS
    assert STATS["displays"] == N_CARS * 8, STATS
    assert STATS["bogies"] == N_CARS * 2, STATS

    bpy.context.view_layer.update()
    check_corridor(collision_objs)
    print(f"STATS {STATS}")
    print(f"TRAIN LENGTH {TRAIN_LEN:.2f} m, cars at {CAR_CENTERS}")

    glb_path = os.path.abspath(args.out)
    blend_path = os.path.abspath(args.blend)
    os.makedirs(os.path.dirname(glb_path), exist_ok=True)

    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        export_apply=True,
        export_cameras=False,
        export_lights=False,
        export_animations=not args.open_doors,
        export_animation_mode="ACTIONS",
        export_frame_range=False,
        export_force_sampling=True,
        export_anim_slide_to_zero=True,
        export_optimize_animation_size=False,
        export_yup=True,
        export_extras=True,
    )
    print(f"Exported {glb_path}")

    if args.blend:
        bpy.ops.wm.save_as_mainfile(filepath=blend_path)
        print(f"Saved {blend_path}")


if __name__ == "__main__":
    main()
