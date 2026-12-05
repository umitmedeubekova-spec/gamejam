#!/usr/bin/env python3
"""Build the reusable Raiymbek Batyr pillar + ring-bench prefab asset.

The prefab is a small glTF with dedicated PBR materials:

  textures/pillar_travertine.png  0.8 x 0.6 m world tile (two 0.4 x 0.3 blocks)
  textures/pillar_marble.png      dark red-brown seat stone

Geometry is centred on the pillar; the floor is y = 0.  The Godot scene
`pillar_bench_ring.tscn` wraps this GLB with the eight collision boxes and the
twelve sit markers used by the game.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import atlas  # noqa: E402
from mesh import MeshPart, export_glb  # noqa: E402

TEX = os.path.join(ROOT, "textures")
OUT_GLB = os.path.join(ROOT, "pillar_bench_ring.glb")
OUT_SCENE = os.path.join(ROOT, "pillar_bench_ring.tscn")

# World tile: two blocks across and two down.
TILE_W = 0.8
TILE_H = 0.6
TEX_W = 512
TEX_H = 384

# Column / bench dimensions, metres.
PILLAR_HALF = 0.80
LOWER_TOP = 3.00
CAP_HALF = 0.89
TOP_Y = 6.95
PLINTH_DEPTH = 0.50
SEAT_DEPTH = 0.50
SEAT_TOP = 0.45
SEAT_THICKNESS = 0.06
SEAT_BOTTOM = SEAT_TOP - SEAT_THICKNESS
PLINTH_TOP = SEAT_BOTTOM
PLINTH_HALF = PILLAR_HALF + PLINTH_DEPTH
SEAT_OVERHANG = 0.035
SEAT_HALF = PLINTH_HALF + SEAT_OVERHANG

TAN = np.array([0xC9, 0xAE, 0x86], np.float32) / 255.0
CREAM = np.array([0xE6, 0xD6, 0xB4], np.float32) / 255.0
MARBLE = np.array([0x4A, 0x23, 0x23], np.float32) / 255.0
EDGE = np.array([0xD8, 0xC6, 0xA8], np.float32) / 255.0


# ---------------------------------------------------------------------------
# textures
# ---------------------------------------------------------------------------
def make_travertine():
    """A tileable 0.8 x 0.6 m sheet of four 0.4 x 0.3 m travertine blocks."""
    cw, ch = TEX_W // 2, TEX_H // 2
    out = np.zeros((TEX_H, TEX_W, 3), np.float32)
    bases = (TAN, CREAM, CREAM, TAN)
    for row in range(2):
        for col in range(2):
            base = bases[row * 2 + col]
            n = atlas.fbm(cw, ch, 101 + row * 2 + col, cells=4, octaves=4)
            # Fine horizontal sediment striation, then pores and soft mottle.
            yy = np.arange(ch, dtype=np.float32)[:, None] / ch
            stripe = 0.018 * np.sin(yy * math.pi * 7.0 + col * 1.3)
            rgb = base * (0.94 + 0.12 * n + stripe)[..., None]
            rng = np.random.default_rng(300 + row * 2 + col)
            pores = np.zeros((ch, cw), np.float32)
            for _ in range(90):
                atlas.stamp(pores, rng.uniform(0, cw), rng.uniform(0, ch),
                            rng.uniform(0.5, 1.7), 1.0)
            rgb *= (1.0 - pores * 0.12)[..., None]
            out[row * ch:(row + 1) * ch, col * cw:(col + 1) * cw] = rgb

    # 2 px warm-grey joints, at every 0.4 x 0.3 block and around the tile edge.
    seam_rgb = np.array([0.55, 0.48, 0.38], np.float32)
    for x in (0, 1, 2, TEX_W // 2, TEX_W - 2, TEX_W - 1):
        out[:, x % TEX_W] = seam_rgb
    for y in (0, 1, 2, TEX_H // 2, TEX_H - 2, TEX_H - 1):
        out[y % TEX_H, :] = seam_rgb
    atlas.save_png(os.path.join(TEX, "pillar_travertine.png"), out)


def make_marble():
    """Tileable dark red-brown marble with restrained lighter veining."""
    w = h = 512
    n = atlas.fbm(w, h, 707, cells=4, octaves=5)
    fine = atlas.fbm(w, h, 708, cells=9, octaves=4, gain=0.55)
    cloud = atlas.fbm(w, h, 709, cells=2, octaves=3)
    veins = np.abs(fine - 0.5)
    vein = atlas.smoothstep(0.035, 0.0, veins) * 0.28
    rgb = MARBLE * (0.88 + 0.22 * n + 0.04 * cloud)[..., None]
    rgb = atlas.mix(rgb, np.array([0.34, 0.18, 0.17], np.float32), vein)
    atlas.save_png(os.path.join(TEX, "pillar_marble.png"), rgb)


# ---------------------------------------------------------------------------
# geometry helpers
# ---------------------------------------------------------------------------
def world_uv(point, normal):
    x, y, z = point
    if abs(normal[0]) > 0.5:
        return (z / TILE_W, y / TILE_H)
    if abs(normal[2]) > 0.5:
        return (x / TILE_W, y / TILE_H)
    return (x / TILE_W, z / TILE_H)


def add_face(p, points, normal, material):
    """Add a quad with UVs from world metres and a guaranteed outward winding."""
    normal = np.asarray(normal, np.float64)
    points = [np.asarray(pt, np.float64) for pt in points]
    cross = np.cross(points[1] - points[0], points[2] - points[0])
    if np.dot(cross, normal) < 0.0:
        points = [points[0], points[3], points[2], points[1]]
    uvs = [world_uv(pt, normal) for pt in points]
    p.quad(points[0], points[1], points[2], points[3],
           uvs[0], uvs[1], uvs[2], uvs[3], material, normal=normal)


def add_box_world(p, center, size, material):
    cx, cy, cz = center
    hx, hy, hz = (v * 0.5 for v in size)
    x0, x1 = cx - hx, cx + hx
    y0, y1 = cy - hy, cy + hy
    z0, z1 = cz - hz, cz + hz
    add_face(p, [(x1, y0, z0), (x1, y0, z1), (x1, y1, z1), (x1, y1, z0)],
             (1, 0, 0), material)
    add_face(p, [(x0, y0, z1), (x0, y0, z0), (x0, y1, z0), (x0, y1, z1)],
             (-1, 0, 0), material)
    add_face(p, [(x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)],
             (0, 1, 0), material)
    add_face(p, [(x0, y0, z1), (x1, y0, z1), (x1, y0, z0), (x0, y0, z0)],
             (0, -1, 0), material)
    add_face(p, [(x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)],
             (0, 0, 1), material)
    add_face(p, [(x1, y0, z0), (x0, y0, z0), (x0, y1, z0), (x1, y1, z0)],
             (0, 0, -1), material)


def add_ring(p, outer, inner, y_top, y_bottom, material):
    """Square picture-frame slab with 45 degree mitres at the four corners."""
    O, I = outer, inner
    top_quads = (
        [(-O, y_top, -O), (-I, y_top, -I), (I, y_top, -I), (O, y_top, -O)],
        [(O, y_top, -O), (I, y_top, -I), (I, y_top, I), (O, y_top, O)],
        [(O, y_top, O), (I, y_top, I), (-I, y_top, I), (-O, y_top, O)],
        [(-O, y_top, O), (-I, y_top, I), (-I, y_top, -I), (-O, y_top, -O)],
    )
    for quad in top_quads:
        add_face(p, quad, (0, 1, 0), material)
    for quad in top_quads:
        add_face(p, list(reversed(quad)), (0, -1, 0), material)

    # Outer and inner vertical faces; the corner edges are true mitres.
    add_face(p, [(O, y_bottom, -O), (O, y_bottom, O),
                 (O, y_top, O), (O, y_top, -O)], (1, 0, 0), material)
    add_face(p, [(-O, y_bottom, O), (-O, y_bottom, -O),
                 (-O, y_top, -O), (-O, y_top, O)], (-1, 0, 0), material)
    add_face(p, [(O, y_bottom, O), (-O, y_bottom, O),
                 (-O, y_top, O), (O, y_top, O)], (0, 0, 1), material)
    add_face(p, [(-O, y_bottom, -O), (O, y_bottom, -O),
                 (O, y_top, -O), (-O, y_top, -O)], (0, 0, -1), material)

    add_face(p, [(I, y_bottom, I), (I, y_bottom, -I),
                 (I, y_top, -I), (I, y_top, I)], (-1, 0, 0), material)
    add_face(p, [(-I, y_bottom, -I), (-I, y_bottom, I),
                 (-I, y_top, I), (-I, y_top, -I)], (1, 0, 0), material)
    add_face(p, [(-I, y_bottom, I), (I, y_bottom, I),
                 (I, y_top, I), (-I, y_top, I)], (0, 0, -1), material)
    add_face(p, [(I, y_bottom, -I), (-I, y_bottom, -I),
                 (-I, y_top, -I), (I, y_top, -I)], (0, 0, 1), material)


def add_seat_edge(p, outer, y_top, material):
    """A flush 6 mm light stone line in the outer face, with no raised lip."""
    O = outer
    y0 = y_top - 0.006
    y1 = y_top
    add_face(p, [(O + 0.0004, y0, -O), (O + 0.0004, y0, O),
                 (O + 0.0004, y1, O), (O + 0.0004, y1, -O)], (1, 0, 0), material)
    add_face(p, [(-O - 0.0004, y0, O), (-O - 0.0004, y0, -O),
                 (-O - 0.0004, y1, -O), (-O - 0.0004, y1, O)], (-1, 0, 0), material)
    add_face(p, [(O, y0, O + 0.0004), (-O, y0, O + 0.0004),
                 (-O, y1, O + 0.0004), (O, y1, O + 0.0004)], (0, 0, 1), material)
    add_face(p, [(-O, y0, -O - 0.0004), (O, y0, -O - 0.0004),
                 (O, y1, -O - 0.0004), (-O, y1, -O - 0.0004)], (0, 0, -1), material)


# ---------------------------------------------------------------------------
# prefab parts
# ---------------------------------------------------------------------------
def build_pillar(parts):
    p = MeshPart("Pillar")
    add_box_world(p, (0, LOWER_TOP * 0.5, 0),
                  (PILLAR_HALF * 2, LOWER_TOP, PILLAR_HALF * 2), "trav")
    add_box_world(p, (0, (LOWER_TOP + TOP_Y) * 0.5, 0),
                  (CAP_HALF * 2, TOP_Y - LOWER_TOP, CAP_HALF * 2), "trav")
    parts["Pillar"] = p

    # Blank blue stops on the two long faces, flush with the lower shaft.
    maps = MeshPart("RouteMaps")
    for side in (-1, 1):
        z = side * (PILLAR_HALF + 0.0225)
        maps.box((0.0, 1.55, z), (1.24, 0.76, 0.045), (0, 0, 1, 1),
                 "steel_dark")
        # One blank blue face, proud of the dark surround by 4 mm.
        face_z = side * (PILLAR_HALF + 0.049)
        add_face(maps,
                 [(-0.58, 1.21, face_z), (0.58, 1.21, face_z),
                  (0.58, 1.89, face_z), (-0.58, 1.89, face_z)],
                 (0, 0, side), "map")
    parts["RouteMaps"] = maps

    # Two brass wall lamps, one on each long face of the cap.
    lamps = MeshPart("Lamps")
    for side in (-1, 1):
        z = side * (CAP_HALF + 0.025)
        lamps.box((0, 3.34, z), (0.16, 0.28, 0.05), (0, 0, 1, 1), "brass")
        lamps.box((0, 3.34, z + side * 0.075), (0.055, 0.055, 0.12),
                  (0, 0, 1, 1), "brass")
        lamps.cylinder((0, 3.35, z + side * 0.155), 0.09, 0.12, 12,
                       (0, 0, 1, 1), "brass", axis="z",
                       cap_rect=(0, 0, 1, 1), taper=1.5)
        lamps.sphere((0, 3.35, z + side * 0.225), 0.048, 4, 8,
                     (0, 0, 1, 1), "glow")
    parts["Lamps"] = lamps


def build_bench(parts):
    plinth = MeshPart("BenchPlinth")
    add_box_world(plinth, (0, PLINTH_TOP * 0.5, 0),
                  (PLINTH_HALF * 2, PLINTH_TOP, PLINTH_HALF * 2), "trav")
    parts["BenchPlinth"] = plinth

    seat = MeshPart("BenchSeat")
    add_ring(seat, SEAT_HALF, PILLAR_HALF, SEAT_TOP, SEAT_BOTTOM, "marble")
    parts["BenchSeat"] = seat

    edge = MeshPart("SeatEdge")
    add_seat_edge(edge, SEAT_HALF, SEAT_TOP, "edge")
    parts["SeatEdge"] = edge


def main():
    os.makedirs(TEX, exist_ok=True)
    make_travertine()
    make_marble()
    print("wrote pillar_travertine.png and pillar_marble.png")

    parts = {}
    build_pillar(parts)
    build_bench(parts)

    textures = [
        os.path.join(TEX, "pillar_travertine.png"),
        os.path.join(TEX, "pillar_marble.png"),
    ]
    materials = {
        "trav": {"name": "Pillar_Travertine", "base": 0,
                 "roughness": 0.5, "metallic": 0.0},
        "marble": {"name": "Bench_Marble", "base": 1,
                   "roughness": 0.45, "metallic": 0.0},
        "edge": {"name": "Bench_Edge_Stone",
                 "base_color": [0.847, 0.776, 0.659, 1.0],
                 "roughness": 0.5, "metallic": 0.0},
        "brass": {"name": "Pillar_Lamp_Brass",
                  "base_color": [0.60, 0.43, 0.20, 1.0],
                  "roughness": 0.32, "metallic": 0.8},
        "glow": {"name": "Pillar_Lamp_Glow",
                 "base_color": [1.0, 0.82, 0.52, 1.0],
                 "roughness": 0.4, "metallic": 0.0,
                 "emissive_factor": [1.0, 0.62, 0.30]},
        "map": {"name": "Route_Map_Blank",
                "base_color": [0.10, 0.46, 0.68, 1.0],
                "roughness": 0.38, "metallic": 0.0},
        "steel_dark": {"name": "Route_Map_Frame",
                       "base_color": [0.10, 0.12, 0.14, 1.0],
                       "roughness": 0.5, "metallic": 0.35},
    }

    nodes = [{
        "name": "PillarBenchRing",
        "children": [
            {"name": "Pillar", "mesh": "Pillar"},
            {"name": "BenchPlinth", "mesh": "BenchPlinth"},
            {"name": "BenchSeat", "mesh": "BenchSeat"},
            {"name": "SeatEdge", "mesh": "SeatEdge"},
            {"name": "RouteMaps", "mesh": "RouteMaps"},
            {"name": "Lamps", "mesh": "Lamps"},
        ],
    }]
    size = export_glb(OUT_GLB, parts, nodes, textures, materials, root_extras={
        "units": "metres",
        "seat_top_m": SEAT_TOP,
        "seat_depth_m": SEAT_DEPTH,
        "outer_footprint_m": SEAT_HALF * 2.0,
        "collision": "4 plinth-side boxes + 4 seat-side boxes",
        "sit_points_per_side": 3,
    })
    tris = sum(part.triangles() for part in parts.values())
    print("wrote %s (%.2f MB, %d triangles)" %
          (OUT_GLB, size / (1024 * 1024), tris))
    write_scene()


def write_scene():
    """Write the reusable Godot prefab: visual GLB, 8 collision boxes, 12 markers."""
    seat_depth = SEAT_HALF - PILLAR_HALF
    seat_center = PILLAR_HALF + seat_depth * 0.5
    seat_y = (SEAT_BOTTOM + SEAT_TOP) * 0.5
    # Just outside the slab's front edge: the sprite is a flat camera-facing
    # quad, so a sit point inside the seat lets the seat cut through its legs.
    sit_offset = SEAT_HALF + 0.025

    shapes = {
        "plinth_px": ((PLINTH_DEPTH, PLINTH_TOP, PLINTH_HALF * 2.0),
                      (PLINTH_HALF - PLINTH_DEPTH * 0.5, PLINTH_TOP * 0.5, 0.0)),
        "plinth_nx": ((PLINTH_DEPTH, PLINTH_TOP, PLINTH_HALF * 2.0),
                      (-(PLINTH_HALF - PLINTH_DEPTH * 0.5), PLINTH_TOP * 0.5, 0.0)),
        "plinth_pz": ((PLINTH_HALF * 2.0, PLINTH_TOP, PLINTH_DEPTH),
                      (0.0, PLINTH_TOP * 0.5, PLINTH_HALF - PLINTH_DEPTH * 0.5)),
        "plinth_nz": ((PLINTH_HALF * 2.0, PLINTH_TOP, PLINTH_DEPTH),
                      (0.0, PLINTH_TOP * 0.5, -(PLINTH_HALF - PLINTH_DEPTH * 0.5))),
        "seat_px": ((seat_depth, SEAT_THICKNESS, SEAT_HALF * 2.0),
                    (seat_center, seat_y, 0.0)),
        "seat_nx": ((seat_depth, SEAT_THICKNESS, SEAT_HALF * 2.0),
                    (-seat_center, seat_y, 0.0)),
        "seat_pz": ((SEAT_HALF * 2.0, SEAT_THICKNESS, seat_depth),
                    (0.0, seat_y, seat_center)),
        "seat_nz": ((SEAT_HALF * 2.0, SEAT_THICKNESS, seat_depth),
                    (0.0, seat_y, -seat_center)),
    }

    lines = [
        "[gd_scene load_steps=10 format=3]",
        "",
        '[ext_resource type="PackedScene" path="res://metro_station_raiymbek/pillar_bench_ring.glb" id="1_model"]',
        "",
    ]
    for key, (size, _centre) in shapes.items():
        lines.append('[sub_resource type="BoxShape3D" id="BoxShape3D_%s"]' % key)
        lines.append("size = Vector3(%s, %s, %s)" % size)
        lines.append("")

    lines += [
        '[node name="PillarBenchRing" type="Node3D"]',
        '[node name="Visual" parent="." instance=ExtResource("1_model")]',
        '[node name="Collision" type="StaticBody3D" parent="."]',
    ]
    for key, (_size, centre) in shapes.items():
        lines.append('[node name="%s" type="CollisionShape3D" parent="Collision"]' % key.capitalize())
        lines.append("transform = Transform3D(1, 0, 0, 0, 1, 0, 0, 0, 1, %s, %s, %s)" % centre)
        lines.append('shape = SubResource("BoxShape3D_%s")' % key)
        lines.append("")

    lines.append('[node name="SitPoints" type="Node3D" parent="."]')
    sides = (
        ("PX", (1.0, 0.0, 0.0), -90.0, 0, False),
        ("NX", (-1.0, 0.0, 0.0), 90.0, 0, True),
        ("PZ", (0.0, 0.0, 1.0), 180.0, -1, False),
        ("NZ", (0.0, 0.0, -1.0), 0.0, 1, False),
    )
    for tag, outward, yaw, sit_side, sit_back in sides:
        for index, along in enumerate((-0.6, 0.0, 0.6), start=1):
            if tag in ("PX", "NX"):
                pos = (outward[0] * sit_offset, SEAT_TOP, along)
            else:
                pos = (along, SEAT_TOP, outward[2] * sit_offset)
            lines.append(
                '[node name="Sit_%s_%02d" type="Marker3D" parent="SitPoints" groups=["station_sit"]]'
                % (tag, index))
            lines.append("position = Vector3(%s, %s, %s)" % pos)
            lines.append("rotation = Vector3(0, %s, 0)" % math.radians(yaw))
            lines.append("metadata/outward = Vector3(%s, %s, %s)" % outward)
            lines.append("metadata/sit_side = %d" % sit_side)
            lines.append("metadata/sit_back = %s" % ("true" if sit_back else "false"))
            lines.append("")

    with open(OUT_SCENE, "w", encoding="utf-8") as handle:
        handle.write("\n".join(lines))
    print("wrote %s" % OUT_SCENE)


if __name__ == "__main__":
    main()
