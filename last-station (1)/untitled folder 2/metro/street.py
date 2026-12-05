"""Улица: опора контактной сети, провода, фонарь, дорожный знак."""

import math
import bmesh

from . import params as P
from .materials import MATS
from .utils import coll, add_tube, add_box, obj_from_bm, make_curve


def _wire(groups, x, y0, y1, z, sag, n=16):
    pts = []
    for i in range(n + 1):
        t = i / n
        pts.append((x, y0 + (y1 - y0) * t, z - sag * math.sin(math.pi * t)))
    groups.append(pts)


def build_street():
    c = coll('Street')

    # бетонная опора контактной сети
    bm = bmesh.new()
    px, py = -7.60, 4.20
    add_tube(bm, (px, py, 0.0), (px, py, 3.4), 0.28, 12)
    add_tube(bm, (px, py, 3.4), (px, py, 9.8), 0.20, 12)
    add_box(bm, (px, py, 9.1), (1.70, 0.12, 0.12))
    add_box(bm, (px, py, 7.9), (1.20, 0.10, 0.10))
    obj_from_bm('Street_Pole', bm, c, MATS['concrete_pole'], smooth=True)

    # провода вдоль проспекта
    groups = []
    _wire(groups, px - 0.42, -30.0, 46.0, 9.05, 0.55)
    _wire(groups, px + 0.42, -30.0, 46.0, 8.95, 0.58)
    _wire(groups, px - 0.20, -30.0, 46.0, 8.05, 0.70)
    for k, pts in enumerate(groups):
        make_curve('Street_Wire_%d' % k, pts, 0.013, c, MATS['metal_dark'])

    # уличный фонарь у дома
    bm = bmesh.new()
    bm_glass = bmesh.new()
    lx, ly = 8.55, 14.0
    add_tube(bm, (lx, ly, 0.0), (lx, ly, 7.60), 0.075, 10)
    add_tube(bm, (lx, ly, 7.60), (lx - 1.15, ly, 7.95), 0.045, 8)
    add_box(bm, (lx - 1.40, ly, 7.92), (0.66, 0.30, 0.14))
    add_box(bm_glass, (lx - 1.40, ly, 7.83), (0.56, 0.24, 0.04))
    obj_from_bm('Street_Lamp', bm, c, MATS['metal_dark'], smooth=True)
    obj_from_bm('Street_LampGlass', bm_glass, c, MATS['steel_light'])

    # дорожный знак у перехода
    bm = bmesh.new()
    sx, sy = -6.65, -9.20
    add_tube(bm, (sx, sy, 0.0), (sx, sy, 2.55), 0.045, 8)
    obj_from_bm('Street_SignPost', bm, c, MATS['steel_light'], smooth=True)
    bm = bmesh.new()
    add_box(bm, (sx - 0.05, sy, 2.35), (0.06, 0.62, 0.62))
    obj_from_bm('Street_SignPlate', bm, c, MATS['sign_blue'])
    bm = bmesh.new()
    add_box(bm, (sx - 0.10, sy, 2.35), (0.02, 0.46, 0.10))
    add_box(bm, (sx - 0.10, sy, 2.35), (0.02, 0.10, 0.42))
    obj_from_bm('Street_SignCross', bm, c, MATS['sign_white'])
