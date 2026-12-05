"""Растительность слева: живые деревья вдоль тротуара, кусты, дальние тополя."""

import math
import random
import bmesh

from . import params as P
from .materials import MATS
from .utils import coll, add_tube, add_sphere, obj_from_bm, displace_noise


def _crown(bm, cx, cy, cz, rx, ry, rz, count, rmin, rmax):
    for i in range(count):
        a = random.uniform(0.0, 2.0 * math.pi)
        b = math.acos(random.uniform(-1.0, 1.0))
        rr = random.uniform(0.25, 1.0) ** (1.0 / 3.0)
        x = cx + rx * rr * math.sin(b) * math.cos(a)
        y = cy + ry * rr * math.sin(b) * math.sin(a)
        z = cz + rz * rr * math.cos(b)
        add_sphere(bm, (x, y, z), random.uniform(rmin, rmax), 2)


def _tree(bm_trunk, bm_crown, x, y, h, spread):
    add_tube(bm_trunk, (x, y, 0.0), (x, y, h * 0.55), 0.14, 10)
    add_tube(bm_trunk, (x, y, h * 0.55), (x, y, h * 0.78), 0.10, 10)
    for k in range(4):
        a = 2.0 * math.pi * k / 4.0 + random.uniform(-0.35, 0.35)
        add_tube(bm_trunk, (x, y, h * 0.52),
                 (x + spread * 0.45 * math.cos(a), y + spread * 0.45 * math.sin(a),
                  h * 0.85), 0.055, 7)
        add_tube(bm_trunk, (x + spread * 0.45 * math.cos(a),
                            y + spread * 0.45 * math.sin(a), h * 0.82),
                 (x + spread * 0.80 * math.cos(a), y + spread * 0.80 * math.sin(a),
                  h * 0.98), 0.028, 6)
    _crown(bm_crown, x, y, h * 0.86, spread, spread * 0.9, h * 0.30,
           70, 0.10, 0.22)


def build_vegetation():
    c = coll('Vegetation')

    # --- деревья вдоль левой стороны тротуара ---
    bm_trunk = bmesh.new()
    bm_crown = bmesh.new()
    for y in P.TREE_YS:
        h = random.uniform(5.2, 6.6)
        _tree(bm_trunk, bm_crown, P.TREE_X, y, h, random.uniform(1.5, 1.95))
    obj_from_bm('Veg_TreeTrunks', bm_trunk, c, MATS['trunk'], smooth=True)
    obj = obj_from_bm('Veg_TreeCrowns', bm_crown, c, MATS['leaf_young'], smooth=False)
    displace_noise(obj, strength=0.16, scale=0.75, name='T_YoungCrown')

    # --- кусты в газоне ---
    bm = bmesh.new()
    for y in P.BUSH_YS:
        for k in range(5):
            dx = random.uniform(-0.45, 0.45)
            dy = random.uniform(-0.75, 0.75)
            add_sphere(bm, (P.BUSH_X + dx, y + dy, random.uniform(0.35, 0.62)),
                       random.uniform(0.35, 0.55), 2)
    obj = obj_from_bm('Veg_Bushes', bm, c, MATS['leaf_bush'], smooth=False)
    displace_noise(obj, strength=0.12, scale=0.5, name='T_Bush')

    # --- взрослые деревья за дорогой ---
    bm_trunk = bmesh.new()
    bm_crown = bmesh.new()
    for x, y in zip(P.BG_TREE_X, P.BG_TREE_Y):
        h = random.uniform(8.5, 11.0)
        _tree(bm_trunk, bm_crown, x, y, h, random.uniform(2.3, 3.0))
        for dx, dy in ((2.6, 2.0), (-2.4, 2.4)):
            hh = random.uniform(7.5, 10.0)
            _tree(bm_trunk, bm_crown, x + dx, y + dy, hh, random.uniform(2.1, 2.8))
    obj_from_bm('Veg_BgTrunks', bm_trunk, c, MATS['trunk'], smooth=True)
    obj = obj_from_bm('Veg_BgCrowns', bm_crown, c, MATS['leaf_bg'], smooth=False)
    displace_noise(obj, strength=0.40, scale=1.8, name='T_BgCrown')
