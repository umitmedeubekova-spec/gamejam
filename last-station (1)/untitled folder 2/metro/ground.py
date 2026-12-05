"""Земля: тротуарная плитка, газон, асфальт с разметкой, бордюры."""

import bmesh

from . import params as P
from .materials import MATS
from .utils import coll, add_box, add_quad, obj_from_bm

ZP = P.Z_PAVER


def build_ground():
    c = coll('Ground')
    x0, x1 = P.SLAB_X0, P.BLD_X
    y0, y1 = P.PAVE_Y0, P.PAVE_Y1
    hx = P.PIT_HALF_W + P.WALL_T + 0.03
    hy0 = P.PIT_Y0 - 0.18
    hy1 = P.PIT_Y1

    # --- плитка с вырезом под спуск ---
    bm = bmesh.new()
    add_quad(bm, [(x0, y0, ZP), (x1, y0, ZP), (x1, hy0, ZP), (x0, hy0, ZP)])
    add_quad(bm, [(x0, hy1, ZP), (x1, hy1, ZP), (x1, y1, ZP), (x0, y1, ZP)])
    add_quad(bm, [(x0, hy0, ZP), (-hx, hy0, ZP), (-hx, hy1, ZP), (x0, hy1, ZP)])
    add_quad(bm, [(hx, hy0, ZP), (x1, hy0, ZP), (x1, hy1, ZP), (hx, hy1, ZP)])
    obj_from_bm('Ground_Pavers', bm, c, MATS['paver'], recalc=False)

    # --- газон между плиткой и дорогой ---
    bm = bmesh.new()
    add_box(bm, ((P.GRASS_X0 + x0) * 0.5, (y0 + y1) * 0.5, 0.035),
            (x0 - P.GRASS_X0, y1 - y0, 0.07))
    obj_from_bm('Ground_Grass', bm, c, MATS['grass'])

    # --- асфальт: проезжая часть и дальний фон ---
    bm = bmesh.new()
    add_quad(bm, [(P.ROAD_X0, y0, 0.0), (P.GRASS_X0, y0, 0.0),
                  (P.GRASS_X0, y1, 0.0), (P.ROAD_X0, y1, 0.0)])
    # дальний асфальт в обход площадки: иначе он закрывает спуск
    xa, xb = -90.0, 140.0
    add_quad(bm, [(xa, -60.0, -0.02), (P.ROAD_X0, -60.0, -0.02),
                  (P.ROAD_X0, 150.0, -0.02), (xa, 150.0, -0.02)])
    add_quad(bm, [(x1, -60.0, -0.02), (xb, -60.0, -0.02),
                  (xb, 150.0, -0.02), (x1, 150.0, -0.02)])
    add_quad(bm, [(P.ROAD_X0, -60.0, -0.02), (x1, -60.0, -0.02),
                  (x1, y0, -0.02), (P.ROAD_X0, y0, -0.02)])
    add_quad(bm, [(P.ROAD_X0, y1, -0.02), (x1, y1, -0.02),
                  (x1, 150.0, -0.02), (P.ROAD_X0, 150.0, -0.02)])
    obj_from_bm('Ground_Asphalt', bm, c, MATS['asphalt'], recalc=False)

    # --- бордюры ---
    bm = bmesh.new()
    add_box(bm, (x0, (y0 + y1) * 0.5, 0.075), (0.20, y1 - y0, 0.15))
    add_box(bm, (P.GRASS_X0, (y0 + y1) * 0.5, 0.075), (0.22, y1 - y0, 0.15))
    obj_from_bm('Ground_Curbs', bm, c, MATS['curb'])

    # --- разметка: прерывистая осевая ---
    bm = bmesh.new()
    y = -24.0
    while y < 30.0:
        add_box(bm, ((P.ROAD_X0 + P.GRASS_X0) * 0.5, y, 0.008),
                (0.14, 3.0, 0.012))
        y += 6.0
    # сплошные краевые линии
    for x in (P.GRASS_X0 - 0.55, P.ROAD_X0 + 0.55):
        add_box(bm, (x, (y0 + y1) * 0.5, 0.008), (0.12, y1 - y0, 0.012))
    obj_from_bm('Ground_RoadMarks', bm, c, MATS['paint'])

    # --- пешеходный переход слева от входа ---
    bm = bmesh.new()
    xx = P.GRASS_X0 - 0.9
    while xx > P.ROAD_X0 + 1.0:
        add_box(bm, (xx, -11.4, 0.009), (0.55, 3.4, 0.012))
        xx -= 1.15
    obj_from_bm('Ground_Crosswalk', bm, c, MATS['paint'])
