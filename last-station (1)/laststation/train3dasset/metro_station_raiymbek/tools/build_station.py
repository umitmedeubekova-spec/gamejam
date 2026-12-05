#!/usr/bin/env python3
"""Raiymbek Batyr metro station -- game-ready level generator.

Builds the whole hall as one glTF 2.0 binary with the requested named nodes:

    Floor  Vault  Ribs  Walls  Pillars  TrackPit  Props  Lights  Collision

Scale is metres, +Y up, hall along Z, platform centre at (0, 0, 0).
Geometry is modular and reusable where it makes sense (arch ribs, pillars,
props); the two hand-painted atlases in ../textures are embedded in the GLB.

Run:  python tools/build_station.py
"""

from __future__ import annotations

import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import atlas  # noqa: E402
from mesh import (MeshPart, export_glb, quat_y, rot_x, rot_y,  # noqa: E402
                  uv_rect)

TEX = os.path.join(ROOT, "textures")
OUT_GLB = os.path.join(ROOT, "raiymbek_batyr_station.glb")

# ---------------------------------------------------------------------------
# metres
# ---------------------------------------------------------------------------
Z0, Z1 = -40.0, 40.0          # 80 m hall
HALL_HALF = 7.0               # vault springs at x = +/- 7
PLATFORM_HALF = 4.2           # 8.4 m island platform
PIT_FLOOR = -1.2
SPRING = 3.2                  # wall top / vault springing
CROWN = 7.0

# The original 2.8 m pit could not hold the 2.73 m car with a real gap on
# both sides. The lower wall steps out 0.2 m (with a stone ledge under the
# vault spring), the track moves with the car, and the tunnel is sized from
# the rail head.
WALL_HALF = 7.2               # lower side walls / pit outer wall
TRACK_X = 5.665               # rail axis: 0.10 m clear of the platform edge
TUNNEL_HALF = 1.70            # 3.4 m clear tunnel bore
RAIL_TOP = -0.86              # rail head above the pit floor
TUNNEL_CROWN = RAIL_TOP + 4.2 # 4.0 m from rail head; clears the 3.59 m car
TUNNEL_FAR = 85.0             # tunnel extends 45 m past the end wall
PORTAL_HALF = 3.90            # central end wall / exit zone half width
RX, RY = HALL_HALF, CROWN - SPRING
RIB_PITCH = 4.0
PILLAR_PITCH = 8.0
TRAIN_ZONE = 70.0
TRAIN_HALF = TRAIN_ZONE / 2.0

PILLAR_Z = [z for z in (-28, -20, -12, -4, 4, 12, 20, 28)]
TRAV_TILE = 2.0                 # one atlas tile covers 2 m on every pillar face
RIB_Z = [Z0 + i * RIB_PITCH for i in range(21)]

# vault light coffers: arc-parameter ranges (three long strips)
STRIPS = [(0.985, 1.075), (1.53, 1.61), (math.pi - 1.075, math.pi - 0.985)]

EXITS = [
    {"name": "Escalator_Left", "x": -3.0, "kind": "escalator",
     "run": 6.4, "rise": 3.4},
    {"name": "Stairs_Right", "x": 3.0, "kind": "stairs",
     "run": 5.4, "rise": 3.4},
]


# ---------------------------------------------------------------------------
# atlas helpers
# ---------------------------------------------------------------------------
def A(name):
    r = atlas.ARCH[name]
    return (r.x / 2048.0, r.y / 2048.0,
            (r.x + r.w) / 2048.0, (r.y + r.h) / 2048.0)


R_VAULT = A("vault")
R_RIB = A("rib")
R_RIBSTONE = A("rib_stone")
R_WALL = A("wall")
R_TRAV = A("travertine")
R_CORNICE = A("cornice")
R_WALLBASE = A("wall_base")
R_SAND = A("sand")
R_FLOOR = A("floor")
R_MURAL = A("mural")
R_MURAL_WIDE = A("mural_wide")
R_SERVICE = A("service")
R_GREEN = A("green")
R_MAP = A("map")
R_SCREEN = A("screen")
R_BORDER = A("border")
R_PIT = A("pit")
R_TACTILE = A("tactile")
R_LIGHT = A("light")
R_SHEEN = A("sheen")
R_STEEL = A("steel")
R_MARBLE = A("marble")
R_RED = A("red")
R_GLOW = A("glow")

PU = atlas.PU


def tpair(a, b, size):
    ta = (a / size) % 1.0
    tb = (b / size) % 1.0
    if b > a and tb <= ta + 1e-9:
        tb = 1.0
    return ta, tb


def q(part, mat, rect, pts, us, vs):
    part.quad(pts[0], pts[1], pts[2], pts[3],
              uv_rect(rect, us[0], vs[0]), uv_rect(rect, us[1], vs[0]),
              uv_rect(rect, us[1], vs[1]), uv_rect(rect, us[0], vs[1]),
              mat)


def up_quad(part, mat, rect, x0, x1, z0, z1, y, u0=0.0, u1=1.0,
            v0=0.0, v1=1.0):
    part.quad((x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0),
              uv_rect(rect, u0, v0), uv_rect(rect, u0, v1),
              uv_rect(rect, u1, v1), uv_rect(rect, u1, v0), mat)


def wall_quad(part, mat, rect, x, y0, y1, z0, z1, facing,
              u0=0.0, u1=1.0, v0=0.0, v1=1.0):
    """Vertical quad on plane x=const; facing +1 means normal +X."""
    if facing > 0:
        pts = [(x, y0, z1), (x, y0, z0), (x, y1, z0), (x, y1, z1)]
        us = (u1, u0)
    else:
        pts = [(x, y0, z0), (x, y0, z1), (x, y1, z1), (x, y1, z0)]
        us = (u0, u1)
    q(part, mat, rect, pts, us, (v0, v1))


def end_quad(part, mat, rect, z, x0, x1, y0, y1, facing,
             u0=0.0, u1=1.0, v0=0.0, v1=1.0):
    """Vertical quad on plane z=const; facing +1 means normal +Z."""
    if facing > 0:
        pts = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
        us = (u0, u1)
    else:
        pts = [(x1, y0, z), (x0, y0, z), (x0, y1, z), (x1, y1, z)]
        us = (u1, u0)
    q(part, mat, rect, pts, us, (v0, v1))


def ellipse(t):
    return (RX * math.cos(t), SPRING + RY * math.sin(t))


def outward(t):
    v = np.array([math.cos(t) / RX, math.sin(t) / RY, 0.0])
    return v / np.linalg.norm(v)


# ---------------------------------------------------------------------------
# architecture
# ---------------------------------------------------------------------------
def build_floor(parts):
    p = parts["Floor"]
    # main granite field: one width repeat, 8 m tiles along the hall
    for i in range(10):
        z0 = Z0 + i * 8.0
        z1 = z0 + 8.0
        tap, tbp = tpair(z0 - Z0, z1 - Z0, 8.0)
        up_quad(p, "arch", R_FLOOR, -PLATFORM_HALF, PLATFORM_HALF, z0, z1,
                0.0, 0.0, 1.0, tap, tbp)

    # inlaid stripe borders just inside the tactile strips
    for side in (-1, 1):
        x0 = side * 3.30
        x1 = side * 3.70
        if side < 0:
            x0, x1 = x1, x0
        for i in range(20):
            z0 = Z0 + i * 4.0
            z1 = z0 + 4.0
            tap, tbp = tpair(z0 - Z0, z1 - Z0, 4.0)
            part_pts = ((min(x0, x1), 0.002, z0), (min(x0, x1), 0.002, z1),
                        (max(x0, x1), 0.002, z1), (max(x0, x1), 0.002, z0))
            if side < 0:
                pts = (part_pts[1], part_pts[0], part_pts[3], part_pts[2])
                p.quad(pts[0], pts[1], pts[2], pts[3],
                       uv_rect(R_BORDER, 0, tap), uv_rect(R_BORDER, 0, tbp),
                       uv_rect(R_BORDER, 1, tbp), uv_rect(R_BORDER, 1, tap),
                       "arch")
            else:
                p.quad(part_pts[0], part_pts[1], part_pts[2], part_pts[3],
                       uv_rect(R_BORDER, 0, tap), uv_rect(R_BORDER, 0, tbp),
                       uv_rect(R_BORDER, 1, tbp), uv_rect(R_BORDER, 1, tap),
                       "arch")

    # dark grey tactile strips, split at the 1.2 m texture repeat
    for side in (-1, 1):
        xa = side * 3.70
        xb = side * 4.10
        x0, x1 = min(xa, xb), max(xa, xb)
        z = Z0
        while z < Z1 - 1e-6:
            zn = min(z + 1.2, Z1)
            tap, tbp = tpair(z - Z0, zn - Z0, 1.2)
            up_quad(p, "arch", R_TACTILE, x0, x1, z, zn, 0.004,
                    0.0, 1.0, tap, tbp)
            z = zn

    # dark polished edge lip
    for side in (-1, 1):
        x0 = side * 4.10
        x1 = side * 4.20
        x0, x1 = min(x0, x1), max(x0, x1)
        for i in range(10):
            z0 = Z0 + i * 8.0
            up_quad(p, "arch", R_MARBLE, x0, x1, z0, z0 + 8.0, 0.003)

    # platform fascia down into the pit
    for side in (-1, 1):
        x = side * PLATFORM_HALF
        z = Z0
        while z < Z1 - 1e-6:
            zn = min(z + 2.0, Z1)
            tap, tbp = tpair(z - Z0, zn - Z0, 2.0)
            if side > 0:
                pts = [(x, PIT_FLOOR, z), (x, PIT_FLOOR, zn),
                       (x, 0.0, zn), (x, 0.0, z)]
            else:
                pts = [(x, PIT_FLOOR, zn), (x, PIT_FLOOR, z),
                       (x, 0.0, z), (x, 0.0, zn)]
            q(p, "arch", R_SAND, pts, (0, 1), (0.0, 0.6))
            z = zn

    # upper landing floors of the two exits (walkable, y = 3.4)
    for ex in EXITS:
        x = ex["x"]
        z_start = 40.0 + ex["run"]
        p.box((x, 3.30, (z_start + 48.2) / 2.0),
              (2.4, 0.20, 48.2 - z_start), R_TRAV, "arch",
              skip=("ny",))
        # a granite nosing where the ramp meets the landing
        p.box((x, 3.41, z_start + 0.10), (2.4, 0.03, 0.22), R_MARBLE,
              "arch")


def build_vault(parts, lights):
    p = parts["Vault"]
    lp = lights["CeilingStrips"]
    ts = sorted([math.pi * i / 28.0 for i in range(29)] +
                [a for s in STRIPS for a in s])
    zs = [Z0 + i * 2.0 for i in range(41)]

    # the barrel surface, with real openings where the light coffers sit
    for i in range(len(ts) - 1):
        t0, t1 = ts[i], ts[i + 1]
        tm = 0.5 * (t0 + t1)
        if any(a <= tm <= b for a, b in STRIPS):
            continue
        p0 = ellipse(t0)
        p1 = ellipse(t1)
        for j in range(len(zs) - 1):
            z0, z1 = zs[j], zs[j + 1]
            tap, tbp = tpair(z0 - Z0, z1 - Z0, 6.0)
            q(p, "arch", R_VAULT,
              [(p0[0], p0[1], z0), (p0[0], p0[1], z1),
               (p1[0], p1[1], z1), (p1[0], p1[1], z0)],
              (t0 / math.pi, t1 / math.pi), (tap, tbp))

    # recessed coffers: side reveals + a glowing diffuser set 0.13 m back
    for (t0, t1) in STRIPS:
        p0 = ellipse(t0)
        p1 = ellipse(t1)
        n0 = outward(t0)
        n1 = outward(t1)
        depth = 0.13
        b0 = (p0[0] + n0[0] * depth, p0[1] + n0[1] * depth)
        b1 = (p1[0] + n1[0] * depth, p1[1] + n1[1] * depth)
        for j in range(len(zs) - 1):
            z0, z1 = zs[j], zs[j + 1]
            tap, tbp = tpair(z0 - Z0, z1 - Z0, 1.0)
            # side reveal at t0 (faces -X, into the coffer)
            q(p, "arch", R_SAND,
              [(p0[0], p0[1], z0), (p0[0], p0[1], z1),
               (b0[0], b0[1], z1), (b0[0], b0[1], z0)],
              (0.0, 1.0), (tap, tbp))
            # side reveal at t1 (faces +X)
            q(p, "arch", R_SAND,
              [(p1[0], p1[1], z0), (b1[0], b1[1], z0),
               (b1[0], b1[1], z1), (p1[0], p1[1], z1)],
              (0.0, 1.0), (tap, tbp))
            # the diffuser itself belongs to the Lights node
            q(lp, "arch_light", R_LIGHT,
              [(b0[0], b0[1], z0), (b0[0], b0[1], z1),
               (b1[0], b1[1], z1), (b1[0], b1[1], z0)],
              (0.0, 1.0), (tap, tbp))

    # end caps above the springing (half-ellipse fans)
    for z, facing in ((Z0, 1), (Z1, -1)):
        cx, cy = 0.0, SPRING
        for i in range(24):
            t0 = math.pi * i / 24.0
            t1 = math.pi * (i + 1) / 24.0
            a = ellipse(t0)
            b = ellipse(t1)
            if facing > 0:
                pts = ((cx, cy, z), (a[0], a[1], z), (b[0], b[1], z))
                us = ((0.5, 0.0), (0.5 + 0.5 * math.cos(t0), math.sin(t0)),
                      (0.5 + 0.5 * math.cos(t1), math.sin(t1)))
            else:
                pts = ((cx, cy, z), (b[0], b[1], z), (a[0], a[1], z))
                us = ((0.5, 0.0), (0.5 + 0.5 * math.cos(t1), math.sin(t1)),
                      (0.5 + 0.5 * math.cos(t0), math.sin(t0)))
            p.tri(pts[0], pts[1], pts[2],
                  uv_rect(R_VAULT, us[0][0], us[0][1]),
                  uv_rect(R_VAULT, us[1][0], us[1][1]),
                  uv_rect(R_VAULT, us[2][0], us[2][1]), "arch")

        # gold arch band framing the end cap
        for i in range(24):
            t0 = math.pi * i / 24.0
            t1 = math.pi * (i + 1) / 24.0
            a0 = ellipse(t0)
            a1 = ellipse(t1)
            b0 = ellipse(t0 + 0.0)
            inner0 = (a0[0] * 0.955, SPRING + (a0[1] - SPRING) * 0.955)
            inner1 = (a1[0] * 0.955, SPRING + (a1[1] - SPRING) * 0.955)
            inset = 0.06 * facing
            band = [(inner0[0], inner0[1], z + inset),
                    (inner1[0], inner1[1], z + inset),
                    (a1[0], a1[1], z + inset),
                    (a0[0], a0[1], z + inset)]
            if facing < 0:
                band = band[::-1]
            q(p, "arch", R_CORNICE, band, (0.0, 0.08), (0.0, 1.0))


def build_rib_module():
    p = MeshPart("SM_Rib")
    seg = 24
    ts = [math.pi * i / seg for i in range(seg + 1)]

    def rib_zuv(i):
        t0 = (i / seg * 4.0) % 1.0
        t1 = ((i + 1) / seg * 4.0) % 1.0
        if t1 <= t0 + 1e-9:
            t1 = 1.0
        return t0, t1

    for z in (0.0,):
        for i in range(seg):
            t0, t1 = ts[i], ts[i + 1]
            p0 = np.array([*ellipse(t0), z])
            p1 = np.array([*ellipse(t1), z])
            n0 = outward(t0)
            n1 = outward(t1)
            s0 = p0 - n0 * 0.34
            s1 = p1 - n1 * 0.34
            o0 = s0 - n0 * 0.065
            o1 = s1 - n1 * 0.065
            v0, v1 = rib_zuv(i)
            half = 0.40
            bhalf = 0.21

            def pt(v, zz):
                return (v[0], v[1], zz)

            # main soffit, one repeat across the rib, four along the arch
            q(p, "arch", R_RIB,
              [pt(s0, z - half), pt(s0, z + half),
               pt(s1, z + half), pt(s1, z - half)],
              (0.0, 1.0), (v0, v1))
            # the stepped, narrower ornament band hanging below it
            q(p, "arch", R_RIB,
              [pt(o0, z - bhalf), pt(o0, z + bhalf),
               pt(o1, z + bhalf), pt(o1, z - bhalf)],
              (0.0, 1.0), (v0, v1))
            q(p, "arch", R_RIBSTONE,
              [pt(s0, z - bhalf), pt(o0, z - bhalf),
               pt(o1, z - bhalf), pt(s1, z - bhalf)],
              (0.0, 1.0), (v0, v1))
            q(p, "arch", R_RIBSTONE,
              [pt(s0, z + bhalf), pt(s1, z + bhalf),
               pt(o1, z + bhalf), pt(o0, z + bhalf)],
              (0.0, 1.0), (v0, v1))
            # outer side faces carry the braid over the edge too
            q(p, "arch", R_RIB,
              [pt(p0, z + half), pt(p1, z + half),
               pt(s1, z + half), pt(s0, z + half)],
              (0.0, 1.0), (v0, v1))
            q(p, "arch", R_RIB,
              [pt(p0, z - half), pt(s0, z - half),
               pt(s1, z - half), pt(p1, z - half)],
              (0.0, 1.0), (v0, v1))

        # keystone at the crown
        p.box((0.0, 6.54, z), (0.58, 0.40, 1.02), R_CORNICE, "arch")
        # springing corbels
        for side in (-1, 1):
            x = side * 6.80
            p.tiled_box_world((x, 2.92, z), (0.62, 0.72, 1.12), R_TRAV,
                              "arch", tile=2.0, skip=("py", "ny"))
            p.box((x, 3.30, z), (0.68, 0.10, 1.18), R_CORNICE, "arch")

    return p


def _old_build_walls(parts):
    # Kept only as a reference for the original hall; build_walls below is the
    # current end-wall / portal layout.
    p = parts["Walls"]
    # side walls: pit wall, plinth, diamond panels, carved cornice, impost
    for side in (-1, 1):
        x = side * HALL_HALF
        facing = -side
        z = Z0
        while z < Z1 - 1e-6:
            z2 = min(z + 2.0, Z1)
            tap, tbp = tpair(z - Z0, z2 - Z0, 2.0)
            wall_quad(p, "arch", R_SAND, x, PIT_FLOOR, 0.0, z, z2,
                      facing, 0.0, 1.0, 0.0, 0.6)
            wall_quad(p, "arch", R_WALLBASE, x, 0.0, 0.35, z, z2,
                      facing, 0.0, 1.0, 0.0, 1.0)
            wall_quad(p, "arch", R_WALL, x, 0.35, 2.85, z, z2,
                      facing, tap, tbp, 0.0, 1.0)
            z = z2
        z = Z0
        while z < Z1 - 1e-6:
            z2 = min(z + 4.0, Z1)
            tap, tbp = tpair(z - Z0, z2 - Z0, 4.0)
            wall_quad(p, "arch", R_CORNICE, x, 2.85, SPRING, z, z2,
                      facing, 0.0, 1.0, 0.0, 1.0)
            z = z2
        # impost shelf where the ribs spring
        p.box((x - side * 0.06, 3.235, 0.0), (0.20, 0.10, 80.0),
              R_SAND, "arch", skip=("ny",))
        # shadow reveal at the panel base; the wall-side face is skipped so it
        # can never share the wall plane and z-fight with the cladding
        p.box((x - side * 0.055, 0.355, 0.0), (0.05, 0.03, 80.0),
              R_PIT, "arch",
              skip=("ny", "py", "px" if side > 0 else "nx"))

    # near end wall (z=-40): warm mural, blue screen, stone pilasters
    z = Z0
    # base across the full width
    for x0 in np.arange(-7.0, 7.0, 2.0):
        end_quad(p, "arch", R_SAND, z, x0, x0 + 2.0, PIT_FLOOR, 0.0,
                 1, 0.0, 1.0, 0.0, 0.6)
        end_quad(p, "arch", R_WALLBASE, z, x0, x0 + 2.0, 0.0, 0.35,
                 1, 0.0, 1.0, 0.0, 1.0)
        end_quad(p, "arch", R_WALL, z, x0, x0 + 2.0, 0.35, 2.85,
                 1, 0.0, 1.0, 0.0, 1.0)
    end_quad(p, "arch", R_CORNICE, z, -7.0, 7.0, 2.85, SPRING, 1,
             0.0, 3.5, 0.0, 1.0)
    # mural, set proud of the wall
    p.box((0.0, 1.67, z + 0.035), (5.7, 2.64, 0.07), R_SAND, "arch",
          faces={"pz": R_MURAL})
    # mural frame
    for (cx, cy, sx, sy) in ((0, 3.06, 6.1, 0.16), (0, 0.28, 6.1, 0.16),
                             (-3.0, 1.67, 0.16, 2.95), (3.0, 1.67, 0.16, 2.95)):
        p.box((cx, cy, z + 0.06), (sx, sy, 0.16), R_CORNICE, "arch")
    # pilasters
    for px in (-5.9, -4.4, 4.4, 5.9):
        p.tiled_box_world((px, 1.6, z + 0.14), (0.48, 3.2, 0.28), R_TRAV,
                          "arch", tile=2.0, skip=("py", "ny"))
        p.box((px, 3.14, z + 0.16), (0.58, 0.16, 0.38), R_CORNICE, "arch")
        p.box((px, 0.10, z + 0.16), (0.56, 0.20, 0.36), R_TRAV, "arch")
    # frame for the glowing screen (the screen itself lives in Lights)
    p.box((4.35, 1.72, z + 0.03), (1.75, 0.98, 0.08), R_STEEL, "arch")
    p.box((4.35, 1.72, z + 0.075), (1.58, 0.82, 0.02), R_SCREEN, "arch")

    # far end wall (z=+40) with two exit portals
    for (x0, x1) in ((-7.0, -4.2), (-1.8, 1.8), (4.2, 7.0)):
        end_quad(p, "arch", R_SAND, Z1, x0, x1, PIT_FLOOR, 0.0, -1,
                 0.0, 1.0, 0.0, 0.6)
        end_quad(p, "arch", R_WALLBASE, Z1, x0, x1, 0.0, 0.35, -1)
        end_quad(p, "arch", R_WALL, Z1, x0, x1, 0.35, 2.85, -1,
                 0.0, 1.0, 0.0, 1.0)
        end_quad(p, "arch", R_CORNICE, Z1, x0, x1, 2.85, SPRING, -1,
                 0.0, 1.0, 0.0, 1.0)
    # header over both portals
    end_quad(p, "arch", R_WALL, Z1, -4.2, 4.2, 3.0, SPRING, -1,
             0.0, 1.0, 0.0, 0.5)
    p.box((0.0, 3.07, Z1 - 0.06), (8.6, 0.16, 0.18), R_CORNICE, "arch")
    # portal architraves
    for ex in EXITS:
        cx = ex["x"]
        for s in (-1, 1):
            p.tiled_box_world((cx + s * 1.32, 1.5, Z1 - 0.12),
                              (0.24, 3.0, 0.25), R_TRAV, "arch",
                              tile=2.0, skip=("py", "ny"))
            p.box((cx + s * 1.32, 3.02, Z1 - 0.12), (0.30, 0.14, 0.32),
                  R_CORNICE, "arch")
        p.box((cx, 3.02, Z1 - 0.12), (2.9, 0.16, 0.30), R_CORNICE, "arch")
        # a blank blue glow band over each portal, a calm wayfinding cue
        p.box((cx, 2.78, Z1 - 0.27), (1.7, 0.10, 0.03), R_LIGHT, "arch_light")

    # two exit structures beyond the far wall
    for ex in EXITS:
        build_exit(p, ex)


def build_exit(p, ex):
    cx = ex["x"]
    run = ex["run"]
    rise = ex["rise"]
    angle = math.degrees(math.atan2(rise, run))
    slope = math.hypot(run, rise)
    z_mid = Z1 + run / 2.0
    # tunnel side walls, back wall and sloped ceiling
    for s in (-1, 1):
        p.tiled_box_world((cx + s * 1.45, 2.55, Z1 + 4.0),
                          (0.50, 5.5, 8.0), R_TRAV, "arch",
                          tile=2.0, skip=("py", "ny"))
    p.box((cx, 2.5, Z1 + 8.35), (3.2, 5.2, 0.4), R_SAND, "arch")
    p.box((cx, 5.55, Z1 + 3.90), (2.95, 0.30, 8.1), R_SAND, "arch",
          rot=rot_x(-angle))
    # a dark, warm doorway at the top of the landing
    p.box((cx, 4.15, Z1 + 8.10), (1.7, 2.3, 0.10), R_PIT, "arch")
    p.box((cx, 5.35, Z1 + 8.05), (1.9, 0.12, 0.16), R_CORNICE, "arch")

    if ex["kind"] == "escalator":
        # the escalator slab, set so its top plane meets the platform at z=40
        top_off = 0.125 * math.cos(math.radians(angle))
        p.box((cx, rise / 2.0 - top_off, z_mid),
              (2.2, 0.25, slope + 0.1), R_STEEL, "props",
              rot=rot_x(-angle), faces={"py": PU["esc_steel"],
                                        "pz": PU["esc_brass"],
                                        "nz": PU["esc_brass"]})
        steps = 22
        for i in range(steps):
            f = (i + 0.5) / steps
            z = Z1 + f * run
            y = f * rise
            p.box((cx, y + 0.03, z), (1.9, 0.10, 0.26),
                  PU["esc_steel"], "props")
            p.box((cx, y + 0.09, z - 0.11), (1.9, 0.03, 0.05),
                  PU["esc_brass"], "props")
        # balustrades, brass skirt and black moving handrail
        for s in (-1, 1):
            p.box((cx + s * 0.99, rise / 2.0 + 0.55, z_mid),
                  (0.10, 0.90, slope + 0.15), PU["esc_steel"], "props",
                  rot=rot_x(-angle))
            p.box((cx + s * 0.99, rise / 2.0 + 0.22, z_mid),
                  (0.13, 0.36, slope + 0.15), PU["esc_brass"], "props",
                  rot=rot_x(-angle))
            p.box((cx + s * 0.99, rise / 2.0 + 1.02, z_mid),
                  (0.14, 0.09, slope + 0.2), PU["esc_black"], "props",
                  rot=rot_x(-angle))
        # step nosings along the balustrade base
        for i in range(steps):
            f = (i + 0.5) / steps
            z = Z1 + f * run
            y = f * rise
            for s in (-1, 1):
                p.box((cx + s * 0.90, y + 0.12, z), (0.18, 0.16, 0.30),
                      PU["esc_brass"], "props")
    else:
        # 18 stone steps with pale nosings and brass rails
        steps = 18
        for i in range(steps):
            top = (i + 1) * rise / steps
            z = Z1 + (i + 0.5) * run / steps
            p.box((cx, top - 0.095, z), (2.2, 0.19, 0.32),
                  PU["stair_granite"], "props")
            p.box((cx, top - 0.02, z - 0.13), (2.2, 0.04, 0.10),
                  PU["stair_nose"], "props")
        for s in (-1, 1):
            p.box((cx + s * 1.08, rise / 2.0 + 0.95, z_mid),
                  (0.06, 0.08, slope + 0.25), PU["handrail_chrome"], "props",
                  rot=rot_x(-angle))
            for k in range(5):
                f = (k + 0.5) / 5.0
                z = Z1 + f * run
                y = f * rise
                p.cylinder((cx + s * 1.08, y + 0.48, z), 0.025, 0.96, 8,
                           PU["handrail_chrome"], "props", axis="y")
        p.box((cx, rise + 0.02, Z1 + run + 0.20), (2.3, 0.04, 0.42),
              PU["stair_nose"], "props")


# ---------------------------------------------------------------------------
# current end walls, train tunnels and the exit zone
# ---------------------------------------------------------------------------
def build_walls(parts):
    p = parts["Walls"]
    # side walls; the lower wall sits 0.2 m outside the vault spring so the pit
    # is wide enough for the car, and a stone ledge closes the step under the
    # springing.
    for side in (-1, 1):
        x = side * WALL_HALF
        facing = -side
        z = Z0
        while z < Z1 - 1e-6:
            z2 = min(z + 2.0, Z1)
            tap, tbp = tpair(z - Z0, z2 - Z0, 2.0)
            wall_quad(p, "arch", R_SAND, x, PIT_FLOOR, 0.0, z, z2,
                      facing, 0.0, 1.0, 0.0, 0.6)
            wall_quad(p, "arch", R_WALLBASE, x, 0.0, 0.35, z, z2,
                      facing, 0.0, 1.0, 0.0, 1.0)
            wall_quad(p, "arch", R_WALL, x, 0.35, 2.85, z, z2,
                      facing, tap, tbp, 0.0, 1.0)
            z = z2
        z = Z0
        while z < Z1 - 1e-6:
            z2 = min(z + 4.0, Z1)
            tap, tbp = tpair(z - Z0, z2 - Z0, 4.0)
            wall_quad(p, "arch", R_CORNICE, x, 2.85, SPRING, z, z2,
                      facing, 0.0, 1.0, 0.0, 1.0)
            z = z2
        # impost shelf where the ribs spring
        p.box((x - side * 0.06, 3.235, 0.0), (0.20, 0.10, 80.0),
              R_SAND, "arch", skip=("ny",))
        # the 0.2 m step under the vault spring
        p.box((side * (HALL_HALF + WALL_HALF) * 0.5, SPRING - 0.04, 0.0),
              (WALL_HALF - HALL_HALF, 0.18, 80.0), R_SAND, "arch",
              skip=("ny", "py"))
        # shadow reveal at the panel base; the wall-side face is skipped so it
        # can never share the wall plane and z-fight with the cladding
        p.box((x - side * 0.055, 0.355, 0.0), (0.05, 0.03, 80.0),
              R_PIT, "arch",
              skip=("ny", "py", "px" if side > 0 else "nx"))

    # -Z end wall, only over the platform: the track openings are tunnels now
    z = Z0
    for x0 in (-PORTAL_HALF, -1.95, 0.0, 1.95):
        x1 = x0 + 1.95
        end_quad(p, "arch", R_SAND, z, x0, x1, PIT_FLOOR, 0.0,
                 1, 0.0, 1.0, 0.0, 0.6)
        end_quad(p, "arch", R_WALLBASE, z, x0, x1, 0.0, 0.35,
                 1, 0.0, 1.0, 0.0, 1.0)
        end_quad(p, "arch", R_WALL, z, x0, x1, 0.35, 2.85,
                 1, 0.0, 1.0, 0.0, 1.0)
    end_quad(p, "arch", R_CORNICE, z, -PORTAL_HALF, PORTAL_HALF,
             2.85, SPRING, 1, 0.0, 3.0, 0.0, 1.0)
    # the old end-wall mural stays at -Z, set proud of the wall
    p.box((0.0, 1.67, z + 0.035), (5.7, 2.64, 0.07), R_SAND, "arch",
          faces={"pz": R_MURAL})
    for (cx, cy, sx, sy) in ((0, 3.06, 6.1, 0.16), (0, 0.28, 6.1, 0.16),
                             (-3.0, 1.67, 0.16, 2.95), (3.0, 1.67, 0.16, 2.95)):
        p.box((cx, cy, z + 0.06), (sx, sy, 0.16), R_CORNICE, "arch")
    for px in (-3.55, 3.55):
        p.tiled_box_world((px, 1.6, z + 0.14), (0.48, 3.2, 0.28), R_TRAV,
                          "arch", tile=2.0, skip=("py", "ny"))
        p.box((px, 3.14, z + 0.16), (0.58, 0.16, 0.38), R_CORNICE, "arch")
        p.box((px, 0.10, z + 0.16), (0.56, 0.20, 0.36), R_TRAV, "arch")

    # framed stone portals around the four tunnel mouths
    for end in (-1, 1):
        for side in (-1, 1):
            build_portal(p, side * TRACK_X, end)


def build_portal(p, cx, end):
    z = Z1 if end > 0 else Z0
    zc = z - end * 0.275
    skip_back = ("pz",) if end > 0 else ("nz",)
    jamb_w = 0.44
    depth = 0.55
    h = TUNNEL_CROWN - PIT_FLOOR
    for side in (-1, 1):
        p.tiled_box_world((cx + side * (TUNNEL_HALF + jamb_w * 0.5),
                           PIT_FLOOR + h * 0.5, zc),
                          (jamb_w, h, depth), R_TRAV, "arch", tile=2.0,
                          skip=("py", "ny",) + skip_back)
        p.box((cx + side * (TUNNEL_HALF + jamb_w * 0.5), PIT_FLOOR + 0.12,
               zc), (jamb_w + 0.10, 0.24, depth + 0.10), R_CORNICE, "arch")
    p.box((cx, TUNNEL_CROWN + 0.25, zc),
          (2 * TUNNEL_HALF + 2 * jamb_w, 0.50, depth), R_SAND, "arch",
          skip=skip_back)
    p.box((cx, TUNNEL_CROWN + 0.25, zc - end * 0.01),
          (2 * TUNNEL_HALF + 2 * jamb_w + 0.18, 0.12, depth + 0.10),
          R_CORNICE, "arch", skip=skip_back)
    # keystone-ish centre block
    p.box((cx, TUNNEL_CROWN + 0.40, zc - end * 0.05),
          (0.55, 0.36, depth + 0.12), R_TRAV, "arch", skip=skip_back)


def build_tunnels(parts):
    p = parts["Tunnels"]
    pc = parts["Tunnels-col"]
    for end in (-1, 1):
        for side in (-1, 1):
            cx = side * TRACK_X
            z_near = end * Z1
            z_far = end * TUNNEL_FAR
            z0, z1 = sorted((z_near, z_far))
            x0, x1 = cx - TUNNEL_HALF, cx + TUNNEL_HALF
            length = z_far - z_near

            # hollow bore: floor, ceiling, two walls
            p.quad((x0, PIT_FLOOR, z0), (x0, PIT_FLOOR, z1),
                   (x1, PIT_FLOOR, z1), (x1, PIT_FLOOR, z0),
                   uv_rect(R_PIT, 0, 0), uv_rect(R_PIT, 0, 1),
                   uv_rect(R_PIT, 1, 1), uv_rect(R_PIT, 1, 0), "arch")
            p.quad((x0, TUNNEL_CROWN, z0), (x1, TUNNEL_CROWN, z0),
                   (x1, TUNNEL_CROWN, z1), (x0, TUNNEL_CROWN, z1),
                   uv_rect(R_PIT, 0, 0), uv_rect(R_PIT, 1, 0),
                   uv_rect(R_PIT, 1, 1), uv_rect(R_PIT, 0, 1), "arch",
                   normal=(0.0, -1.0, 0.0))
            for sx in (-1, 1):
                xw = cx + sx * TUNNEL_HALF
                tap, tbp = tpair(0.0, abs(length), 1.5)
                wall_quad(p, "arch", R_PIT, xw, PIT_FLOOR, TUNNEL_CROWN,
                          z0, z1, -sx, 0.0, 1.0, tap, tbp)

            # concrete segment rings every 1.5 m, with visible joints
            n_rings = int(abs(length) // 1.5)
            for i in range(n_rings + 1):
                rz = z_near + end * i * 1.5
                if abs(rz) > TUNNEL_FAR - 0.05:
                    continue
                ring_h = TUNNEL_CROWN - PIT_FLOOR
                for sx in (-1, 1):
                    p.box((cx + sx * (TUNNEL_HALF - 0.06),
                           PIT_FLOOR + ring_h * 0.5, rz),
                          (0.14, ring_h, 0.16), R_PIT, "arch")
                p.box((cx, TUNNEL_CROWN - 0.07, rz),
                      (2 * TUNNEL_HALF, 0.16, 0.16), R_PIT, "arch")

            # yellow service lamps every 9 m, alternating sides
            n_lamps = max(1, int(abs(length) // 9.0))
            for i in range(n_lamps):
                lz = z_near + end * (4.5 + i * 9.0)
                sx = -1 if i % 2 == 0 else 1
                p.box((cx + sx * (TUNNEL_HALF - 0.12), 2.78, lz),
                      (0.10, 0.16, 0.34), R_SERVICE, "arch_light",
                      faces={"pz": R_SERVICE, "nz": R_SERVICE})
                p.box((cx + sx * (TUNNEL_HALF - 0.16), 2.78, lz),
                      (0.06, 0.24, 0.46), R_STEEL, "arch",
                      skip=("px", "nx", "py", "ny"))

            # rails and sleepers continue into the tunnel
            for rail_off in (-0.762, 0.762):
                rx = cx + rail_off
                p.box((rx, RAIL_TOP - 0.09, (z0 + z1) * 0.5),
                      (0.045, 0.13, abs(length)), R_STEEL, "arch",
                      skip=("ny",))
                p.box((rx, RAIL_TOP - 0.02, (z0 + z1) * 0.5),
                      (0.075, 0.05, abs(length)), R_STEEL, "arch",
                      skip=("ny",))
            n_sleep = int(abs(length) // 1.5)
            for i in range(n_sleep):
                sz = z_near + end * (0.75 + i * 1.5)
                p.box((cx, PIT_FLOOR + 0.10, sz), (2.0, 0.09, 0.24),
                      R_PIT, "arch", skip=("ny",))

            # pure black far cap; the fog fades the last metres into it
            if end > 0:
                p.quad((x0, PIT_FLOOR, z_far), (x1, PIT_FLOOR, z_far),
                       (x1, TUNNEL_CROWN, z_far), (x0, TUNNEL_CROWN, z_far),
                       uv_rect(R_PIT, 0, 0), uv_rect(R_PIT, 1, 0),
                       uv_rect(R_PIT, 1, 1), uv_rect(R_PIT, 0, 1),
                       "tunnel_black", normal=(0, 0, -1))
            else:
                p.quad((x1, PIT_FLOOR, z_far), (x0, PIT_FLOOR, z_far),
                       (x0, TUNNEL_CROWN, z_far), (x1, TUNNEL_CROWN, z_far),
                       uv_rect(R_PIT, 0, 0), uv_rect(R_PIT, 1, 0),
                       uv_rect(R_PIT, 1, 1), uv_rect(R_PIT, 0, 1),
                       "tunnel_black", normal=(0, 0, 1))

            # collision: floor, walls and a ceiling so nothing can leave the bore
            pc.box((cx, PIT_FLOOR - 0.15, (z0 + z1) * 0.5),
                   (2 * TUNNEL_HALF + 0.4, 0.30, abs(length)), (0, 0, 1, 1),
                   "collision", skip=("ny",))
            for sx in (-1, 1):
                pc.box((cx + sx * (TUNNEL_HALF + 0.20), 1.4,
                        (z0 + z1) * 0.5),
                       (0.40, 5.4, abs(length)), (0, 0, 1, 1), "collision")


def build_exit_zone(parts, lights):
    """The mosaic end wall and the escalator / stair zone under it."""
    ez = parts["ExitZone"]
    lp = parts["EndScreen"]
    z = Z1
    # backing wall, proud of the vault end cap to avoid any coplanar faces
    end_quad(ez, "arch", R_SAND, z - 0.02, -PORTAL_HALF, PORTAL_HALF,
             2.2, 6.2, -1, 0.0, 2.0, 0.0, 1.0)
    # side cream panels with the diamond lattice and carved vertical bands
    for x0, x1 in ((-3.82, -2.58), (2.58, 3.82)):
        end_quad(ez, "arch", R_WALL, z - 0.05, x0, x1, 3.28, 5.58, -1,
                 0.0, 1.0, 0.0, 1.0)
    for vx in (-3.86, -2.54, 2.54, 3.86):
        ez.box((vx, 4.35, z - 0.10), (0.16, 3.1, 0.14), R_CORNICE, "arch")
        ez.box((vx, 3.08, z - 0.12), (0.24, 0.16, 0.20), R_CORNICE, "arch")

    # the mosaic itself, high above the exit opening
    end_quad(ez, "arch", R_MURAL_WIDE, z - 0.07, -2.50, 2.50, 3.28, 5.92,
             -1, 0.0, 1.0, 0.0, 1.0)
    ez.box((0.0, 6.00, z - 0.035), (5.2, 0.16, 0.14), R_CORNICE, "arch")
    ez.box((0.0, 3.20, z - 0.035), (5.2, 0.16, 0.14), R_CORNICE, "arch")

    # big barrel-arch border in sand stone
    spring = 4.30
    rx, ry = PORTAL_HALF, 1.85
    for i in range(28):
        t0 = math.pi * i / 28.0
        t1 = math.pi * (i + 1) / 28.0
        outer0 = (rx * math.cos(t0), spring + ry * math.sin(t0))
        outer1 = (rx * math.cos(t1), spring + ry * math.sin(t1))
        inner0 = ((rx - 0.42) * math.cos(t0),
                  spring + (ry - 0.30) * math.sin(t0))
        inner1 = ((rx - 0.42) * math.cos(t1),
                  spring + (ry - 0.30) * math.sin(t1))
        ez.quad((outer0[0], outer0[1], z - 0.13),
                (outer1[0], outer1[1], z - 0.13),
                (inner1[0], inner1[1], z - 0.13),
                (inner0[0], inner0[1], z - 0.13),
                uv_rect(R_SAND, t0 / math.pi, 0), uv_rect(R_SAND, t1 / math.pi, 0),
                uv_rect(R_SAND, t1 / math.pi, 1), uv_rect(R_SAND, t0 / math.pi, 1),
                "arch")
        ez.quad((inner0[0], inner0[1], z - 0.125),
                (inner1[0], inner1[1], z - 0.125),
                ((rx - 0.52) * math.cos(t1),
                 spring + (ry - 0.38) * math.sin(t1), z - 0.125),
                ((rx - 0.52) * math.cos(t0),
                 spring + (ry - 0.38) * math.sin(t0), z - 0.125),
                uv_rect(R_CORNICE, t0 / math.pi, 0), uv_rect(R_CORNICE, t1 / math.pi, 0),
                uv_rect(R_CORNICE, t1 / math.pi, 1), uv_rect(R_CORNICE, t0 / math.pi, 1),
                "arch")
    for side in (-1, 1):
        ez.tiled_box_world((side * 3.94, 3.25, z - 0.12),
                            (0.34, 2.2, 0.26), R_TRAV, "arch", tile=2.0,
                            skip=("py", "ny", "pz"))
    ez.box((0.0, 6.24, z - 0.16), (8.2, 0.18, 0.34), R_CORNICE, "arch")
    ez.box((0.0, 6.42, z - 0.20), (8.6, 0.16, 0.30), R_SAND, "arch")

    # horizontal beam under the mural: screen, frieze and two cameras
    ez.box((0.0, 3.00, z - 0.32), (7.9, 0.34, 0.62), R_SAND, "arch")
    ez.box((0.0, 3.15, z - 0.64), (7.9, 0.08, 0.07), R_CORNICE, "arch")
    ez.box((0.0, 2.84, z - 0.64), (7.9, 0.06, 0.08), R_CORNICE, "arch")
    ez.box((0.0, 3.00, z - 0.66), (1.95, 0.60, 0.07), R_STEEL, "arch")
    end_quad(lp, "arch_light", R_SCREEN, z - 0.70, -0.85, 0.85, 2.79, 3.21,
             -1, 0.0, 1.0, 0.0, 1.0)
    for sx in (-1, 1):
        ez.box((sx * 3.55, 3.26, z - 0.58), (0.20, 0.14, 0.24),
               R_STEEL, "arch")
        ez.box((sx * 3.55, 3.26, z - 0.72), (0.07, 0.07, 0.03),
               R_LIGHT, "arch_light")

    # the exit room beyond the opening
    ez.box((0.0, -0.10, 43.25), (7.8, 0.20, 6.5), R_FLOOR, "arch",
           skip=("ny",))
    for sx in (-1, 1):
        ez.box((sx * 3.90, 1.60, 43.25), (0.24, 3.2, 6.5), R_SAND, "arch",
               skip=("py", "ny"))
    ez.box((0.0, 1.60, 46.50), (8.0, 3.2, 0.24), R_SAND, "arch",
           skip=("py", "ny"))
    ez.box((0.0, 3.20, 43.25), (8.0, 0.20, 6.5), R_SAND, "arch",
           skip=("py", "ny"))
    # upper landing shared by the escalator and stair tops
    ez.box((0.0, 1.95, 45.65), (7.4, 0.20, 1.7), R_FLOOR, "arch")
    # green-lit exit doorway at the top of the stairs
    ez.box((-2.75, 2.55, 46.36), (1.5, 1.1, 0.05), R_PIT, "arch")
    ez.box((-2.75, 3.12, 46.33), (1.62, 0.05, 0.06), R_GREEN, "arch_light")
    ez.box((-2.75, 2.34, 46.33), (1.62, 0.05, 0.06), R_GREEN, "arch_light")
    for gx in (-3.52, -1.98):
        ez.box((gx, 2.73, 46.33), (0.05, 0.84, 0.06), R_GREEN,
               "arch_light")

    # two escalators side by side, run 4.6 m / rise 2.0 m
    run, rise = 4.6, 2.0
    angle = math.degrees(math.atan2(rise, run))
    slope = math.hypot(run, rise)
    z_bottom, z_mid = Z1 + 0.2, Z1 + 0.2 + run * 0.5
    y_bottom, y_mid = 0.06, rise * 0.5
    for ex in (-0.85, 0.85):
        ez.box((ex, y_mid + 0.10, z_mid), (1.16, 0.18, slope + 0.2),
               R_STEEL, "arch", rot=rot_x(-angle))
        for sx in (-1, 1):
            ez.box((ex + sx * 0.64, y_mid + 0.55, z_mid),
                   (0.10, 0.85, slope + 0.15), R_STEEL, "arch",
                   rot=rot_x(-angle))
            ez.box((ex + sx * 0.64, y_mid + 0.99, z_mid),
                   (0.12, 0.05, slope + 0.18), R_LIGHT, "arch_light",
                   rot=rot_x(-angle))
        ez.box((ex, y_mid + 0.62, z_mid), (0.06, 0.08, slope + 0.1),
               R_CORNICE, "arch", rot=rot_x(-angle))
    # central divider with a small lit sign (no text)
    ez.box((0.0, y_mid + 0.58, z_mid), (0.16, 0.90, slope + 0.1),
           R_STEEL, "arch", rot=rot_x(-angle))
    ez.box((0.0, y_mid + 1.04, z_mid), (0.09, 0.05, slope + 0.1),
           R_LIGHT, "arch_light", rot=rot_x(-angle))
    ez.box((0.0, 1.20, Z1 + 0.34), (0.20, 0.34, 0.05), R_LIGHT,
           "arch_light")
    # a small balustrade cap at the bottom of each run
    for ex in (-1.52, -0.18, 0.18, 1.52):
        ez.box((ex, 0.55, Z1 + 0.22), (0.08, 1.0, 0.10), R_STEEL, "arch")
    ez.box((0.0, 1.06, Z1 + 0.22), (3.2, 0.08, 0.12), R_STEEL, "arch")

    # right staircase (viewer's right = -X when facing +Z): 12 steps
    steps = 12
    stair_w, stair_run, stair_rise = 1.7, 4.6, 2.0
    cx = -2.75
    for i in range(steps):
        top = (i + 1) * stair_rise / steps
        zz = Z1 + 0.2 + (i + 0.5) * stair_run / steps
        ez.box((cx, top - 0.10, zz), (stair_w, 0.20, 0.34),
               R_SAND, "arch")
        ez.box((cx, top - 0.005, zz - 0.15), (stair_w, 0.035, 0.06),
               R_CORNICE, "arch")
    for px in (-3.62, -1.88):
        for i in range(0, steps, 2):
            top = (i + 1) * stair_rise / steps
            zz = Z1 + 0.2 + (i + 0.5) * stair_run / steps
            ez.cylinder((px, top + 0.45, zz), 0.025, 0.9, 8, R_STEEL,
                        "arch", axis="y", cap_rect=R_STEEL)
        ez.box((px, stair_rise * 0.5 + 0.92, Z1 + 0.2 + stair_run * 0.5),
               (0.05, 0.06, math.hypot(stair_run, stair_rise) + 0.1),
               R_STEEL, "arch", rot=rot_x(-math.degrees(math.atan2(stair_rise, stair_run))))

    # left side opening (viewer's left = +X), railings and handrail section
    # a stone-framed recess with a dark back, not a solid black block
    for jx in (2.55, 3.95):
        ez.box((jx, 1.1, Z1 + 0.10), (0.18, 2.2, 0.20), R_CORNICE, "arch")
    ez.box((3.25, 2.20, Z1 + 0.10), (1.58, 0.18, 0.20), R_CORNICE, "arch")
    ez.box((3.25, 1.0, Z1 + 1.35), (1.5, 2.0, 0.06), R_PIT, "arch")
    ez.box((3.25, 0.0, Z1 + 0.70), (1.5, 0.12, 1.3), R_PIT, "arch")
    for px in (3.78, 3.38, 2.98, 2.58):
        ez.cylinder((px, 0.55, Z1 + 0.45), 0.025, 1.1, 8, R_STEEL,
                    "arch", axis="y", cap_rect=R_STEEL)
    for yy in (0.72, 1.02):
        ez.box((3.18, yy, Z1 + 0.45), (1.28, 0.04, 0.04), R_STEEL, "arch")
    for px in (2.12,):
        for zz in (Z1 + 0.35, Z1 + 1.65):
            ez.cylinder((px, 0.55, zz), 0.025, 1.1, 8, R_STEEL, "arch",
                        axis="y", cap_rect=R_STEEL)
        ez.box((px, 1.02, Z1 + 1.0), (0.05, 0.05, 1.4), R_STEEL, "arch")

    # travertine pillar with a brass lamp between escalators and stairs
    ez.tiled_box_world((-1.80, 1.55, Z1 + 0.45), (0.46, 3.1, 0.46),
                       R_TRAV, "arch", tile=2.0, skip=("py", "ny"))
    ez.box((-1.80, 3.18, Z1 + 0.45), (0.62, 0.16, 0.62), R_CORNICE, "arch")
    ez.box((-1.80, 2.72, Z1 + 0.66), (0.16, 0.24, 0.06), R_STEEL, "arch")
    ez.box((-1.80, 2.74, Z1 + 0.72), (0.10, 0.12, 0.10), R_CORNICE, "arch")
    ez.sphere((-1.80, 2.74, Z1 + 0.80), 0.07, 4, 8, R_LIGHT, "arch_light")

    # extinguisher carts at both edges
    for ex in (3.32, -3.62):
        ez.box((ex, 0.32, Z1 + 0.55), (0.34, 0.20, 0.44), R_STEEL, "arch")
        ez.cylinder((ex, 0.62, Z1 + 0.55), 0.11, 0.46, 10, R_RED, "arch",
                    cap_rect=R_RED)
        ez.cylinder((ex, 0.88, Z1 + 0.55), 0.055, 0.10, 8, R_STEEL, "arch",
                    cap_rect=R_STEEL)
        for sx in (-1, 1):
            ez.cylinder((ex + sx * 0.22, 0.05, Z1 + 0.55), 0.07, 0.10, 8,
                        R_STEEL, "arch", axis="x", cap_rect=R_STEEL)

    # the exit marker: a soft green strip on the top landing
    ez.box((-2.75, 2.16, Z1 + 4.95), (1.5, 0.07, 0.10), R_GREEN,
           "arch_light")
    ez.box((-2.75, 2.05, Z1 + 4.95), (1.6, 0.10, 0.04), R_STEEL, "arch")


def bezel_box(p, center, size, rect, faces):
    p.box(center, size, rect, "arch", faces=faces)


def rot_z(deg):
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]],
                    np.float32)


def build_pillar_module():
    p = MeshPart("SM_Pillar")
    for z in (0.0,):
        # Travertine shaft carried down to the floor. The old plinths and the
        # built-in benches are gone, so the base meets the floor with no ledge
        # and no floating geometry underneath.
        p.tiled_box_world((0, 2.195, z), (1.60, 4.39, 1.60), R_TRAV,
                          "arch", tile=TRAV_TILE, skip=("py", "ny"))
        # course bands and gold rules
        for y in (1.28, 2.35, 3.42):
            p.box((0, y, z), (1.66, 0.10, 1.66), R_TRAV, "arch")
            p.box((0, y + 0.06, z), (1.68, 0.03, 1.68), R_CORNICE, "arch")
        # mid cornice + capital
        p.box((0, 4.42, z), (1.92, 0.16, 1.92), R_SAND, "arch")
        p.box((0, 4.56, z), (1.80, 0.14, 1.80), R_CORNICE, "arch")
        p.tiled_box_world((0, 5.50, z), (1.10, 1.72, 1.10), R_TRAV,
                          "arch", tile=TRAV_TILE, skip=("py", "ny"))
        p.box((0, 6.44, z), (1.48, 0.16, 1.48), R_SAND, "arch")
        p.box((0, 6.60, z), (1.86, 0.16, 1.86), R_TRAV, "arch")
        p.box((0, 6.81, z), (1.48, 0.26, 1.48), R_SAND, "arch")
        p.box((0, 6.95, z), (1.94, 0.12, 1.94), R_CORNICE, "arch")

        # blank blue route-map stands on both faces, no text
        for side in (-1, 1):
            zc = z + side * 0.835
            p.box((0, 1.52, zc), (1.28, 0.78, 0.06), R_STEEL, "arch")
            face = "pz" if side > 0 else "nz"
            p.box((0, 1.52, zc + side * 0.038), (1.14, 0.64, 0.02),
                  R_STEEL, "arch", faces={face: R_MAP})
            p.box((0, 1.52, zc + side * 0.052), (1.00, 0.06, 0.015),
                  R_STEEL, "arch")
    return p


def build_small_pillar():
    p = MeshPart("SM_SmallPillar")
    p.tiled_box_world((0.0, 1.20, 0.0), (0.60, 2.40, 0.60), R_TRAV,
                      "arch", tile=2.0, skip=("py", "ny"))
    p.box((0.0, 2.48, 0.0), (0.78, 0.14, 0.78), R_CORNICE, "arch")
    p.box((0.0, 0.08, 0.0), (0.76, 0.16, 0.76), R_SAND, "arch")
    return p


def build_trackpit(parts):
    p = parts["TrackPit"]
    for side in (-1, 1):
        # pit floor
        z = Z0
        while z < Z1 - 1e-6:
            z2 = min(z + 1.2, Z1)
            tap, tbp = tpair(z - Z0, z2 - Z0, 1.2)
            up_quad(p, "arch", R_PIT, side * PLATFORM_HALF,
                    side * HALL_HALF, z, z2, PIT_FLOOR, 0.0, 1.0,
                    tap, tbp) if side > 0 else None
            if side < 0:
                x0, x1 = -HALL_HALF, -PLATFORM_HALF
                p.quad((x0, PIT_FLOOR, z), (x0, PIT_FLOOR, z2),
                       (x1, PIT_FLOOR, z2), (x1, PIT_FLOOR, z),
                       uv_rect(R_PIT, 0, tap), uv_rect(R_PIT, 0, tbp),
                       uv_rect(R_PIT, 1, tbp), uv_rect(R_PIT, 1, tap),
                       "arch")
            z = z2
        # outer pit wall below the side wall cladding
        z = Z0
        while z < Z1 - 1e-6:
            z2 = min(z + 2.0, Z1)
            tap, tbp = tpair(z - Z0, z2 - Z0, 2.0)
            wall_quad(p, "arch", R_SAND, side * HALL_HALF, PIT_FLOOR, 0.0,
                      z, z2, -side, 0.0, 1.0, 0.0, 0.6)
            z = z2
        # track bed and sleepers
        track_x = side * 5.6
        p.box((track_x, PIT_FLOOR + 0.03, 0.0), (2.0, 0.06, 80.0),
              R_PIT, "arch", skip=("ny",))
        n_sleep = 110
        for i in range(n_sleep):
            z = Z0 + 0.4 + i * (79.0 / n_sleep)
            p.box((track_x, PIT_FLOOR + 0.10, z), (2.02, 0.09, 0.24),
                  R_STEEL, "arch")
        # two rails per track, a simple extruded I-profile
        for rail_off in (-0.762, 0.762):
            rx = track_x + rail_off
            p.box((rx, PIT_FLOOR + 0.17, 0.0), (0.12, 0.03, 80.0),
                  R_STEEL, "arch", skip=("ny",))
            p.box((rx, PIT_FLOOR + 0.25, 0.0), (0.045, 0.13, 80.0),
                  R_STEEL, "arch", skip=("ny",))
            p.box((rx, PIT_FLOOR + 0.34, 0.0), (0.075, 0.05, 80.0),
                  R_STEEL, "arch", skip=("ny",))
        # cable duct against the outer wall
        p.box((side * 6.70, -0.62, 0.0), (0.26, 0.26, 80.0), R_STEEL,
              "arch")
        # a dark continuous service channel between the rails
        p.box((track_x, PIT_FLOOR + 0.015, 0.0), (0.55, 0.03, 80.0),
              R_PIT, "arch", skip=("ny",))

    # pit end walls
    for (z, facing) in ((Z0, 1), (Z1, -1)):
        for side in (-1, 1):
            end_quad(p, "arch", R_SAND, z, side * PLATFORM_HALF,
                     side * HALL_HALF, PIT_FLOOR, 0.0, facing,
                     0.0, 1.0, 0.0, 0.6)
            p.box((side * 5.6, PIT_FLOOR + 0.10, z - facing * 0.08),
                  (2.2, 0.20, 0.16), R_STEEL, "arch")


# ---------------------------------------------------------------------------
# props (each returned as a reusable mesh, instanced by nodes)
# ---------------------------------------------------------------------------
def build_prop_meshes():
    props = {}

    # -- brass wall lamp (origin at the wall, shade towards +Z) -----------
    w = MeshPart("SM_WallLamp")
    w.box((0, 0.0, 0.02), (0.14, 0.26, 0.04), PU["lamp_plate"], "props")
    w.box((0, 0.0, 0.10), (0.05, 0.05, 0.13), PU["lamp_brass"], "props")
    w.cylinder((0, 0.01, 0.19), 0.085, 0.13, 12, PU["lamp_shade"], "props",
               axis="z", taper=1.55)
    w.sphere((0, 0.01, 0.27), 0.05, 4, 8, PU["lamp_glow"], "props")
    w.cylinder((0, 0.01, 0.27), 0.085, 0.02, 12, PU["lamp_brass"],
               "props", axis="z")
    props["SM_WallLamp"] = w

    # -- yellow wet-floor sign, deliberately a little crooked ------------
    s = MeshPart("SM_WetSign")
    plate_rot = np.array([[1, 0, 0], [0, 0.95, -0.31], [0, 0.31, 0.95]])
    for sx in (-1, 1):
        s.box((sx * 0.085, 0.34, 0), (0.03, 0.66, 0.46),
              PU["wetsign_yellow"], "props",
              rot=plate_rot if sx > 0 else plate_rot.T)
    s.box((0, 0.68, 0), (0.22, 0.045, 0.05), PU["wetsign_yellow"],
          "props")
    s.box((0, 0.02, 0), (0.34, 0.04, 0.50), PU["wetsign_yellow"], "props")
    props["SM_WetSign"] = s

    # -- ceiling grab bar (the train-interior prop, also used in tunnels) -
    g = MeshPart("SM_GrabBar")
    g.cylinder((0, 0, 0), 0.026, 2.10, 10, PU["grabbar_steel"], "props",
               axis="z", cap_rect=PU["grabbar_steel"])
    for dz in (-0.85, 0.0, 0.85):
        g.cylinder((0, 0.14, dz), 0.014, 0.28, 8, PU["grabbar_steel"],
                   "props", axis="y")
        g.box((0, 0.29, dz), (0.12, 0.03, 0.12), PU["grabbar_steel"],
              "props")
    for dz in (-0.52, 0.0, 0.52):
        for sx in (-1, 1):
            g.cylinder((sx * 0.075, -0.10, dz), 0.014, 0.22, 8,
                       PU["grabbar_black"], "props", axis="y")
        g.cylinder((0, -0.21, dz), 0.014, 0.18, 8, PU["grabbar_black"],
                   "props", axis="x")
    props["SM_GrabBar"] = g

    # -- escalator step (one instance per moving tread) ------------------
    st = MeshPart("SM_EscStep")
    st.box((0, 0.05, 0), (1.05, 0.10, 0.30), R_STEEL, "arch")
    st.box((0, 0.105, -0.12), (1.05, 0.022, 0.06), R_CORNICE, "arch")
    st.box((0, 0.045, 0.15), (1.05, 0.06, 0.02), R_CORNICE, "arch")
    props["SM_EscStep"] = st

    return props


def build_lights(parts, lamp_slots):
    """Fixture meshes only -- the level's lighting is baked into emissive
    materials and soft reflection decals."""
    for name in ("EndScreen", "MuralWashers", "TunnelLights",
                 "WallLampGlows"):
        parts[name] = MeshPart(name)

    # The end screen is added by build_exit_zone on the +Z beam; the -Z wall
    # now holds the old mural only.

    # soft warm wash at the base of the mural (transparent glow card)
    mw = parts["MuralWashers"]
    for x0, x1 in ((-2.7, 2.7),):
        zz = Z0 + 0.075
        mw.quad((x0, 0.20, zz), (x1, 0.20, zz),
                (x1, 0.52, zz), (x0, 0.52, zz),
                uv_rect(R_GLOW, 0, 0), uv_rect(R_GLOW, 1, 0),
                uv_rect(R_GLOW, 1, 1), uv_rect(R_GLOW, 0, 1),
                "arch_sheen")

    # wall lamp glow cards (soft haloes in front of each brass shade)
    gl = parts["WallLampGlows"]
    for slot in lamp_slots:
        x, y, z = slot["pos"]
        rot = slot["rot"]
        dz = 0.34 if rot == 0 else -0.34
        gl.quad((x - 0.08, y - 0.055, z + dz), (x + 0.08, y - 0.055, z + dz),
                (x + 0.08, y + 0.055, z + dz), (x - 0.08, y + 0.055, z + dz),
                uv_rect(R_GLOW, 0, 0), uv_rect(R_GLOW, 1, 0),
                uv_rect(R_GLOW, 1, 1), uv_rect(R_GLOW, 0, 1),
                "arch_sheen") if rot == 0 else None
        if rot != 0:
            gl.quad((x + 0.08, y - 0.055, z + dz), (x - 0.08, y - 0.055, z + dz),
                    (x - 0.08, y + 0.055, z + dz), (x + 0.08, y + 0.055, z + dz),
                    uv_rect(R_GLOW, 0, 0), uv_rect(R_GLOW, 1, 0),
                    uv_rect(R_GLOW, 1, 1), uv_rect(R_GLOW, 0, 1),
                    "arch_sheen")

    # Service lamps are now part of the tunnel meshes; this node is kept for
    # the station lighting preset group.


# ---------------------------------------------------------------------------
# collision
# ---------------------------------------------------------------------------
def build_collision(parts, lamp_slots):
    groups = {}
    for name in ("PlatformFloor", "PitFloor", "EdgeGuard", "SideWalls",
                 "EndWalls", "Pillars", "Exits"):
        groups[name] = MeshPart(name + "-col")

    R = (0, 0, 1, 1)

    groups["PlatformFloor"].box((0, -0.2, 0), (8.4, 0.4, 80.0), R,
                                "collision", skip=("ny",))
    for side in (-1, 1):
        groups["PitFloor"].box((side * (PLATFORM_HALF + WALL_HALF) * 0.5,
                                 -1.4, 0),
                                (WALL_HALF - PLATFORM_HALF + 0.2, 0.4, 80.0),
                                R, "collision", skip=("ny",))
        groups["EdgeGuard"].box((side * 4.26, 0.65, 0), (0.14, 1.3, 80.0),
                                R, "collision")
        groups["SideWalls"].box((side * (WALL_HALF + 0.15), 1.6, 0),
                                (0.40, 5.6, 80.0), R, "collision")
    # end walls stop at the tunnel/exit openings instead of spanning them
    groups["EndWalls"].box((0, 1.4, Z0 - 0.15),
                           (2 * PORTAL_HALF, 5.8, 0.4), R, "collision")
    groups["EndWalls"].box((0, 3.9, Z1 + 0.15),
                           (2 * PORTAL_HALF, 3.4, 0.4), R, "collision")
    for side in (-1, 1):
        groups["EndWalls"].box((side * 3.9, 1.1, Z1 + 0.15),
                               (0.3, 2.2, 0.4), R, "collision")

    # Main pillars and their ring benches are the reusable pillar_bench_ring
    # prefab; only the distant small end pillar stays in the station GLB.
    groups["Pillars"].box((-3.20, 1.24, -39.45), (0.70, 2.5, 0.70), R,
                          "collision")

    # the new exit zone: two escalator ramps and the right staircase ramp
    esc_run, esc_rise = 4.6, 2.0
    esc_angle = math.degrees(math.atan2(esc_rise, esc_run))
    esc_slope = math.hypot(esc_run, esc_rise)
    for ex in (-0.85, 0.85):
        groups["Exits"].box((ex, esc_rise * 0.5 - 0.05,
                             Z1 + 0.2 + esc_run * 0.5),
                            (1.3, 0.30, esc_slope + 0.2), R, "collision",
                            rot=rot_x(-esc_angle))
    stair_run, stair_rise = 4.6, 2.0
    stair_angle = math.degrees(math.atan2(stair_rise, stair_run))
    groups["Exits"].box((-2.75, stair_rise * 0.5 - 0.05,
                         Z1 + 0.2 + stair_run * 0.5),
                        (1.7, 0.30, math.hypot(stair_run, stair_rise) + 0.2),
                        R, "collision", rot=rot_x(-stair_angle))
    # exit room shell and the small landing
    groups["Exits"].box((0, -0.2, 43.25), (7.8, 0.4, 6.5), R, "collision",
                        skip=("ny",))
    for side in (-1, 1):
        groups["Exits"].box((side * 3.9, 1.6, 43.25), (0.24, 3.2, 6.5),
                            R, "collision")
    groups["Exits"].box((0, 1.6, 46.5), (8.0, 3.2, 0.24), R, "collision")
    groups["Exits"].box((0, 1.95, 45.65), (7.4, 0.20, 1.7), R, "collision")

    for name, part in groups.items():
        parts[name + "-col"] = part


# ---------------------------------------------------------------------------
# placement tables
# ---------------------------------------------------------------------------
WET_SLOTS = [
    ("WetFloorSign_02", -2.40, 7.5, -14.0),
    ("WetFloorSign_03", 1.30, -18.0, 8.0),
]
GRAB_SLOTS = [(-3.0, 2.95, 42.2), (-3.0, 3.55, 44.2),
              (3.0, 2.95, 42.0), (3.0, 3.55, 44.0)]


# ---------------------------------------------------------------------------
# scene assembly
# ---------------------------------------------------------------------------
def build_scene():
    parts = {}
    for name in ("Floor", "Vault", "Walls", "TrackPit", "Tunnels",
                 "ExitZone"):
        parts[name] = MeshPart(name)

    lamp_slots = []
    lights = {"CeilingStrips": MeshPart("CeilingStrips")}
    build_floor(parts)
    build_vault(parts, lights)
    build_walls(parts)
    build_trackpit(parts)
    parts["Tunnels-col"] = MeshPart("Tunnels-col")
    build_tunnels(parts)

    # modular architecture: ribs plus the distant small end pillar. The eight
    # platform pillars (with their lamps and maps) are a separate prefab.
    parts["SM_Rib"] = build_rib_module()
    parts["SM_SmallPillar"] = build_small_pillar()

    # four extra lamps on the near end wall, flanking the mural
    for x in (-3.5, 3.5):
        lamp_slots.append({"kind": "wall", "pos": (x, 2.42, Z0 + 0.02),
                           "rot": 0.0})

    parts["CeilingStrips"] = lights["CeilingStrips"]
    build_lights(parts, lamp_slots)
    build_exit_zone(parts, lights)

    prop_meshes = build_prop_meshes()
    for name, part in prop_meshes.items():
        parts[name] = part

    build_collision(parts, lamp_slots)

    # ---- node tree -----------------------------------------------------
    def inst(name, mesh, pos, rot=0.0):
        node = {"name": name, "mesh": mesh,
                "translation": [float(pos[0]), float(pos[1]), float(pos[2])]}
        if abs(rot) > 1e-9:
            node["rotation"] = list(quat_y(rot))
        return node

    wet_nodes = [inst(name, "SM_WetSign", (x, 0.0, z), rot)
                 for name, x, z, rot in WET_SLOTS]
    grab_nodes = [inst("CeilingGrabBar_%02d" % (i + 1), "SM_GrabBar",
                       (x, y, z), 0.0 if x < 0 else 180.0)
                  for i, (x, y, z) in enumerate(GRAB_SLOTS)]
    lamp_nodes = [inst("WallLamp_%02d" % (i + 1), "SM_WallLamp",
                       slot["pos"], slot["rot"])
                  for i, slot in enumerate(lamp_slots)]

    # moving escalator treads: level boxes placed along the incline; the
    # runtime station_escalators.gd loops them up and down
    esc_left, esc_right = [], []
    for i in range(14):
        t = (i + 0.5) / 14.0
        z = Z1 + 0.2 + t * 4.6
        y = t * 2.0 + 0.06
        esc_left.append(inst("StepLeft_%02d" % (i + 1), "SM_EscStep",
                             (0.85, y, z)))
        esc_right.append(inst("StepRight_%02d" % (i + 1), "SM_EscStep",
                              (-0.85, y, z)))

    emergency = []
    for side in (-1, 1):
        for i in range(7):
            z = -36 + i * 12
            x = side * 4.6
            y = SPRING + RY * math.sqrt(max(0.0, 1.0 - (x / RX) ** 2)) - 0.24
            emergency.append(inst("EmergencyLamp_%s%02d" %
                                  ("L" if side < 0 else "R", i + 1),
                                  "SM_EmergencyLamp", (x, y, z)))
    parts["SM_EmergencyLamp"] = emergency_mesh()

    prop_groups = [
        {"name": "WallLamps", "children": lamp_nodes},
        {"name": "WetFloorSigns", "children": wet_nodes},
        {"name": "CeilingGrabBars", "children": grab_nodes},
        {"name": "EscalatorStepsLeft", "children": esc_left},
        {"name": "EscalatorStepsRight", "children": esc_right},
    ]

    collision_nodes = []
    for name in ("PlatformFloor", "PitFloor", "EdgeGuard", "SideWalls",
                 "EndWalls", "Pillars", "Exits", "Tunnels"):
        collision_nodes.append({"name": name + "-col",
                                "mesh": name + "-col"})

    root = {"name": "RaiymbekBatyrStation", "children": [
        {"name": "Floor", "mesh": "Floor"},
        {"name": "Vault", "mesh": "Vault"},
        {"name": "Ribs", "children": [
            inst("Rib_%02d" % (i + 1), "SM_Rib", (0, 0, z))
            for i, z in enumerate(RIB_Z)]},
        {"name": "Walls", "mesh": "Walls"},
        {"name": "Pillars", "children": [
            inst("SmallEndPillar", "SM_SmallPillar", (-3.20, 0.0, -39.45))]},
        {"name": "TrackPit", "mesh": "TrackPit"},
        {"name": "Tunnels", "mesh": "Tunnels"},
        {"name": "ExitZone", "mesh": "ExitZone"},
        {"name": "Props", "children": prop_groups},
        {"name": "Lights", "children": [
            {"name": "CeilingStrips", "mesh": "CeilingStrips"},
            {"name": "EndScreen", "mesh": "EndScreen"},
            {"name": "MuralWashers", "mesh": "MuralWashers"},
            {"name": "WallLampGlows", "mesh": "WallLampGlows"},
            {"name": "EmergencyLamps", "children": emergency},
        ]},
        {"name": "Collision", "children": collision_nodes},
    ]}
    return parts, root


def emergency_mesh():
    p = MeshPart("SM_EmergencyLamp")
    p.box((0, 0.11, 0), (0.14, 0.22, 0.14), R_STEEL, "arch_light")
    p.sphere((0, -0.02, 0), 0.115, 4, 10, R_RED, "arch_emergency",
             scale=(1.0, 0.85, 1.0))
    p.cylinder((0, -0.10, 0), 0.14, 0.035, 10, R_STEEL, "arch_light")
    return p


# ---------------------------------------------------------------------------
# materials / export
# ---------------------------------------------------------------------------
def build_materials():
    return {
        "arch": {
            "name": "Architecture_Atlas",
            "base": 0, "normal": 1, "orm": 2, "emissive": 3,
            "emissive_strength": 1.0,
        },
        "arch_light": {
            "name": "Architecture_Light_Emissive",
            "base": 0, "orm": 2, "emissive": 3,
            "emissive_strength": 2.6,
        },
        "arch_sheen": {
            "name": "Floor_Reflection_Decal",
            "base": 0, "orm": 2, "emissive": 3,
            "emissive_strength": 1.1, "alpha_mode": "BLEND",
            "double_sided": True,
        },
        "arch_emergency": {
            "name": "Emergency_Red",
            "base": 0, "orm": 2, "emissive": 3,
            "emissive_strength": 0.35,
        },
        "props": {
            "name": "Props_Atlas",
            "base": 4, "normal": 5, "orm": 6, "emissive": 7,
            "emissive_strength": 1.6,
        },
        "collision": {
            "name": "Collision_Invisible",
            "base_color": [0.0, 0.0, 0.0, 0.0],
            "alpha_mode": "BLEND", "unlit": True, "double_sided": True,
        },
        "tunnel_black": {
            "name": "Tunnel_Black",
            "base_color": [0.0, 0.0, 0.0, 1.0],
            "unlit": True, "double_sided": True,
        },
    }


def main():
    parts, root = build_scene()
    textures = [
        os.path.join(TEX, "architecture_basecolor.png"),
        os.path.join(TEX, "architecture_normal.png"),
        os.path.join(TEX, "architecture_orm.png"),
        os.path.join(TEX, "architecture_emissive.png"),
        os.path.join(TEX, "props_basecolor.png"),
        os.path.join(TEX, "props_normal.png"),
        os.path.join(TEX, "props_orm.png"),
        os.path.join(TEX, "props_emissive.png"),
    ]
    missing = [t for t in textures if not os.path.exists(t)]
    if missing:
        raise SystemExit("missing textures, run tools/atlas.py first: %s" % missing)

    def inst_tris(node):
        t = 0
        if node.get("mesh") in parts:
            t += parts[node["mesh"]].triangles()
        for kid in node.get("children", []):
            t += inst_tris(kid)
        return t

    total_tris = 0
    per_part = {}
    all_pts = []
    for name, part in parts.items():
        tris = part.triangles()
        per_part[name] = tris
        total_tris += tris
        for g in part.groups.values():
            if g["pos"]:
                all_pts.append(np.array(g["pos"], np.float64))
    pts = np.concatenate(all_pts, 0)
    lo = pts.min(0)
    hi = pts.max(0)

    if not np.all(np.isfinite(pts)):
        raise SystemExit("non-finite geometry found")
    if total_tris >= 150000:
        raise SystemExit("triangle budget exceeded: %d" % total_tris)

    extras = {
        "units": "metres",
        "up_axis": "Y",
        "origin": "platform centre; floor at y=0, hall along Z",
        "hall_length_m": 80.0,
        "platform_width_m": 8.4,
        "hall_width_m": 14.0,
        "vault_crown_m": 7.0,
        "pit_depth_m": 1.2,
        "train_stop_zone_m": 70.0,
        "triangles": total_tris,
        "triangles_rendered": inst_tris(root),
        "textures": "two shared atlases (architecture + props) with normal/ORM/emissive maps",
        "lighting_presets": "normal + emergency (see station_lighting.gd)",
    }
    size = export_glb(OUT_GLB, parts, root["children"], textures, build_materials(),
                      root_extras=extras)

    required = ["Floor", "Vault", "Ribs", "Walls", "Pillars", "TrackPit",
                "Props", "Lights", "Collision"]
    missing = [n for n in required
               if n not in [c["name"] for c in root["children"]]]
    if missing:
        raise SystemExit("missing required nodes: %s" % missing)

    print("wrote %s (%.2f MB)" % (OUT_GLB, size / (1024 * 1024)))
    print("triangles (unique meshes): %d" % total_tris)
    print("triangles (drawn, instances expanded): %d" % inst_tris(root))
    for name, tris in sorted(per_part.items(), key=lambda kv: -kv[1]):
        print("  %-22s %7d" % (name, tris))
    print("bounds min  %s" % np.round(lo, 3))
    print("bounds max  %s" % np.round(hi, 3))
    print("size X %.2f m, Y %.2f m, Z %.2f m" %
          (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]))


if __name__ == "__main__":
    main()
