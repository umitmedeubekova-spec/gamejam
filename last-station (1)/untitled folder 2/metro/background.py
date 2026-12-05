"""Фон: дальние панельные дома с окнами по фасаду."""

import bmesh

from . import params as P
from .materials import MATS
from .utils import coll, add_box, obj_from_bm


def _facade_windows(bm, x, y, w, h, face='Y'):
    """Сетка окон на фасаде, обращённом к камере (стена в плоскости Y)."""
    cols = max(3, int(w / 1.55))
    rows = max(2, int((h - 3.4) / 2.6))
    step_x = w / cols
    step_z = (h - 3.4) / rows
    for c in range(cols):
        for r in range(rows):
            cx = x - w * 0.5 + (c + 0.5) * step_x
            cz = 2.2 + (r + 0.5) * step_z
            add_box(bm, (cx, y - 0.07, cz), (0.88, 0.16, 1.16))


# Lower, denser blocks: the front row overlaps in X so no sky gaps open
# between the houses; a second row adds depth without towering over it.
BG_PLANS = [
    (-56.0, 100.0, 20.0, 16.0, 18.0),
    (-34.0, P.BG_BLOCK_Y[0], 26.0, 18.0, 19.0),
    (-17.0, 102.0, 14.0, 16.0, 15.0),
    (0.0, P.BG_BLOCK_Y[1], 22.0, 18.0, 17.0),
    (14.0, 100.0, 10.0, 16.0, 14.0),
    (30.0, P.BG_BLOCK_Y[2], 28.0, 18.0, 21.0),
    (52.0, 102.0, 18.0, 16.0, 16.0),
    (-62.0, 70.0, 18.0, 16.0, 15.0),
    (64.0, 68.0, 22.0, 16.0, 16.0),
    (12.0, 128.0, 44.0, 22.0, 20.0),
    (-24.0, 122.0, 30.0, 18.0, 18.0),
    (40.0, 120.0, 26.0, 18.0, 17.0),
]

BG_LOW_PLANS = [
    (-42.0, 44.0, 26.0, 14.0, 13.0),
    (-48.0, 20.0, 18.0, 12.0, 10.0),
]


def build_background():
    c = coll('Background')
    plans = BG_PLANS
    bm = bmesh.new()
    bwin = bmesh.new()
    btrim = bmesh.new()
    for x, y, w, d, h in plans:
        add_box(bm, (x, y, h * 0.5), (w, d, h))
        _facade_windows(bwin, x, y - d * 0.5, w, h)
        add_box(btrim, (x, y - d * 0.5 - 0.05, h - 0.35), (w + 0.16, 0.14, 0.55))
        add_box(btrim, (x, y - d * 0.5 - 0.05, 1.1), (w + 0.12, 0.12, 0.9))
    obj_from_bm('BG_PanelHouses', bm, c, MATS['bg_wall'])
    obj_from_bm('BG_PanelWindows', bwin, c, MATS['bg_glass'])
    obj_from_bm('BG_PanelTrim', btrim, c, MATS['plaster_brown'])

    # невысокие корпуса ближе к улице слева
    bm = bmesh.new()
    bwin = bmesh.new()
    for x, y, w, d, h in BG_LOW_PLANS:
        add_box(bm, (x, y, h * 0.5), (w, d, h))
        _facade_windows(bwin, x, y - d * 0.5, w, h)
    obj_from_bm('BG_LowBlocks', bm, c, MATS['plaster_brown'])
    obj_from_bm('BG_LowWindows', bwin, c, MATS['bg_glass'])
