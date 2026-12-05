"""Навес: односкатная ферма, тонкие наклонные опоры, стекло, круглый знак."""

import math

import bmesh
from mathutils import Vector

from . import params as P
from .materials import MATS
from .utils import (coll, add_tube, add_box, add_sphere, add_quad,
                    add_disc, obj_from_bm, make_text)


def _roof_normal():
    """Единичная нормаль к плоскости кровли (вверх, уклон вдоль Y)."""
    return Vector(P.roof_normal())


def _top_nodes():
    """45 верхних узлов сетки 1.5 x 1.5 м на плоскости кровли."""
    return {(i, j): Vector((x, y, P.roof_z(y)))
            for i, x in enumerate(P.TRUSS_XS)
            for j, y in enumerate(P.TRUSS_YS)}


def _bot_nodes():
    """32 нижних узла в центрах ячеек, на 0.6 м ниже по нормали."""
    n = _roof_normal()
    res = {}
    for i in range(len(P.TRUSS_XS) - 1):
        xc = 0.5 * (P.TRUSS_XS[i] + P.TRUSS_XS[i + 1])
        for j in range(len(P.TRUSS_YS) - 1):
            yc = 0.5 * (P.TRUSS_YS[j] + P.TRUSS_YS[j + 1])
            res[(i, j)] = Vector((xc, yc, P.roof_z(yc))) - n * P.TRUSS_DEPTH
    return res


def build_truss():
    """Ферма-сетка 4 x 8 ячеек: 76 верхних труб, 52 нижних, 128 раскосов."""
    c = coll('Canopy')
    top, bot = _top_nodes(), _bot_nodes()
    ni, nj = len(P.TRUSS_XS), len(P.TRUSS_YS)
    bm = bmesh.new()
    n_top = n_bot = n_diag = 0

    # верхний пояс: продольные и поперечные трубы между соседними узлами
    for j in range(nj):
        for i in range(ni - 1):
            add_tube(bm, top[(i, j)], top[(i + 1, j)], P.TRUSS_TOP_R, 10)
            n_top += 1
    for i in range(ni):
        for j in range(nj - 1):
            add_tube(bm, top[(i, j)], top[(i, j + 1)], P.TRUSS_TOP_R, 10)
            n_top += 1

    # нижний пояс: такая же сетка между нижними узлами
    for j in range(nj - 1):
        for i in range(ni - 2):
            add_tube(bm, bot[(i, j)], bot[(i + 1, j)], P.TRUSS_BOT_R, 10)
            n_bot += 1
    for i in range(ni - 1):
        for j in range(nj - 2):
            add_tube(bm, bot[(i, j)], bot[(i, j + 1)], P.TRUSS_BOT_R, 10)
            n_bot += 1

    # раскосы: каждый нижний узел к четырём верхним углам его ячейки
    for (bi, bj), p in bot.items():
        for di in (bi, bi + 1):
            for dj in (bj, bj + 1):
                add_tube(bm, p, top[(di, dj)], P.TRUSS_DIAG_R, 8)
                n_diag += 1

    n_nodes = len(top) + len(bot)
    ok = (n_top, n_bot, n_diag, n_nodes) == (76, 52, 128, 77)
    print('TRUSS top_tubes=%d bottom_tubes=%d diagonals=%d nodes=%d expected=%s'
          % (n_top, n_bot, n_diag, n_nodes, ok))

    obj_from_bm('Canopy_Truss', bm, c, MATS['truss_graphite'], smooth=True)

    bm2 = bmesh.new()
    for p in list(top.values()) + list(bot.values()):
        add_sphere(bm2, p, P.TRUSS_NODE_R, 2)
    obj_from_bm('Canopy_Nodes', bm2, c, MATS['truss_graphite'], smooth=True)


def _post_axis(y, sx):
    """Ось основной стойки: низ на плитке, верх откинут наружу."""
    bottom = Vector((sx * P.post_bot_x(y), y, 0.02))
    top = Vector((sx * P.POST_TOP_X, y, P.post_top_z(y)))
    return bottom, top


def _trim_bottom(bottom, top, r):
    """Поднять низ трубы по её оси: край косого среза не уходит под плитку."""
    d = (top - bottom).normalized()
    s = r * math.sqrt(max(0.0, 1.0 - d.z * d.z)) / max(1e-6, d.z)
    return bottom + d * s


def _post_point(y, f, sx):
    """Точка на оси основной стойки на доле f её высоты от плитки."""
    bottom, top = _post_axis(y, sx)
    return bottom + (top - bottom) * f


def _bot_node_at(sx, y):
    """Ближайший по Y нижний узел фермы на стороне sx (x = +-2.25)."""
    ys = [0.5 * (P.TRUSS_YS[j] + P.TRUSS_YS[j + 1])
          for j in range(len(P.TRUSS_YS) - 1)]
    yc = min(ys, key=lambda v: abs(v - y))
    return Vector((sx * P.BOT_NODE_DX, P.bot_node_y(yc), P.bot_z(yc)))


def build_supports():
    """Наклонные стойки (низ у спуска, верх наружу) + связи."""
    c = coll('Canopy')
    bm = bmesh.new()
    bm_base = bmesh.new()

    for y in P.POST_YS:
        for sx in (-1.0, 1.0):
            bottom, top = _post_axis(y, sx)
            add_tube(bm, _trim_bottom(bottom, top, P.POST_R), top, P.POST_R, 14)
            add_box(bm_base, (bottom.x, y, P.POST_BASE_T * 0.5),
                    (P.POST_BASE, P.POST_BASE, P.POST_BASE_T))
            # короткий столик от верха стойки к карнизу кровли
            eave = Vector((sx * P.ROOF_X1, y, P.top_z(y)))
            add_tube(bm, top, eave, 0.045, 8)
            # подкос от узла нижнего пояса фермы к стойке
            node = _bot_node_at(sx, y)
            t = (node.z - bottom.z) / max(1e-6, top.z - bottom.z)
            add_tube(bm, node, bottom.lerp(top, t), 0.045, 8)
            # фланец в узле
            add_box(bm, (top.x, y, top.z + 0.01), (0.17, 0.17, 0.025))

    # вторичные тонкие стойки: основания ближе к оси, верх наружу
    for y in P.SEC_POST_YS:
        for sx in (-1.0, 1.0):
            xb = sx * P.SEC_POST_BOT_X
            xt = sx * P.SEC_POST_X
            add_tube(bm, _trim_bottom(Vector((xb, y, 0.02)),
                                      Vector((xt, y, P.sec_post_top_z(y))),
                                      P.SEC_POST_R),
                     (xt, y, P.sec_post_top_z(y)), P.SEC_POST_R, 10)
            add_box(bm_base, (xb, y, 0.0125), (0.18, 0.18, 0.025))

    # связи вдоль навеса между основными стойками: идут по уклону
    for sx in (-1.0, 1.0):
        pts = [_post_point(y, P.TIE_FRAC, sx) for y in P.POST_YS]
        for a, b in zip(pts, pts[1:]):
            add_tube(bm, a, b, P.TIE_R, 10)

    # диагональные связи в боковых плоскостях
    for sx in (-1.0, 1.0):
        for k in range(len(P.POST_YS) - 1):
            y0, y1 = P.POST_YS[k], P.POST_YS[k + 1]
            if k % 2 == 0:
                lo, hi = P.DIAG_FRAC_LO, P.DIAG_FRAC_HI
            else:
                lo, hi = P.DIAG_FRAC_HI, P.DIAG_FRAC_LO
            add_tube(bm, _post_point(y0, lo, sx), _post_point(y1, hi, sx),
                     P.DIAG_R, 8)

    obj_from_bm('Canopy_Supports', bm, c, MATS['steel_post'], smooth=True)
    obj_from_bm('Canopy_BasePlates', bm_base, c, MATS['steel_light'])


def build_roof_glass():
    """32 панели светло-бирюзового стекла с зазорами по ферме."""
    c = coll('Canopy')
    dx = P.CANOPY_W / P.GLASS_NX
    dy = P.CANOPY_L / P.GLASS_NY
    bm = bmesh.new()
    for i in range(P.GLASS_NX):
        for j in range(P.GLASS_NY):
            x0 = P.ROOF_X0 + i * dx + P.GLASS_GAP * 0.5
            x1 = x0 + dx - P.GLASS_GAP
            y0 = P.CANOPY_Y0 + j * dy + P.GLASS_GAP * 0.5
            y1 = y0 + dy - P.GLASS_GAP
            add_quad(bm, [(x0, y0, P.roof_z(y0) + P.GLASS_MID),
                          (x1, y0, P.roof_z(y0) + P.GLASS_MID),
                          (x1, y1, P.roof_z(y1) + P.GLASS_MID),
                          (x0, y1, P.roof_z(y1) + P.GLASS_MID)])
    ob = obj_from_bm('Canopy_RoofGlass', bm, c, MATS['glass_roof'], recalc=False)
    mod = ob.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = P.GLASS_T
    mod.offset = 0.0

    # штапики по швам
    # бортовые венцы по кромкам кровли
    bm_edge = bmesh.new()
    # бортовые балки вдоль X = +-3 идут по уклону
    for x in (P.ROOF_X0 + 0.03, P.ROOF_X1 - 0.03):
        add_tube(bm_edge, (x, P.CANOPY_Y0, P.roof_z(P.CANOPY_Y0) + 0.02),
                 (x, P.CANOPY_Y1, P.roof_z(P.CANOPY_Y1) + 0.02), 0.055, 8)
    # поперечные балки на Y = -2 и Y = +10 горизонтальны
    for y in (P.CANOPY_Y0 + 0.03, P.CANOPY_Y1 - 0.03):
        add_tube(bm_edge, (P.ROOF_X0, y, P.roof_z(y) + 0.02),
                 (P.ROOF_X1, y, P.roof_z(y) + 0.02), 0.055, 8)
    obj_from_bm('Canopy_EdgeBeams', bm_edge, c, MATS['graphite'], smooth=True)

    bm = bmesh.new()
    for i in range(P.GLASS_NX + 1):
        x = P.ROOF_X0 + i * dx
        add_tube(bm, (x, P.CANOPY_Y0, P.roof_z(P.CANOPY_Y0) + 0.03),
                 (x, P.CANOPY_Y1, P.roof_z(P.CANOPY_Y1) + 0.03), 0.026, 6)
    for j in range(P.GLASS_NY + 1):
        y = P.CANOPY_Y0 + j * dy
        add_tube(bm, (P.ROOF_X0, y, P.roof_z(y) + 0.03),
                 (P.ROOF_X1, y, P.roof_z(y) + 0.03), 0.024, 6)
    obj_from_bm('Canopy_GlazingBars', bm, c, MATS['graphite'], smooth=True)


def build_sign():
    """Круглый знак: красная «М» на синем поле в красно-синем ободе."""
    c = coll('Canopy')
    cx, cy, cz = P.SIGN_POS
    r = P.SIGN_D * 0.5

    # красный обод
    bm = bmesh.new()
    add_disc(bm, (cx, cy, cz), r, 72, 'Y', P.SIGN_T)
    obj_from_bm('Sign_Rim', bm, c, MATS['sign_red'], smooth=True)

    # синее поле
    bm = bmesh.new()
    add_disc(bm, (cx, cy - 0.025, cz), r * 0.86, 72, 'Y', P.SIGN_T * 0.9)
    obj_from_bm('Sign_Blue', bm, c, MATS['sign_blue'], smooth=True)

    # красная «М» настоящей гарнитурой
    letter = make_text('Sign_Letter', 'М', 0.60, c, MATS['sign_red'], extrude=0.012)
    letter.location = (cx, cy - 0.072, cz - 0.015)
    letter.rotation_euler = (1.5707963, 0.0, 0.0)

    # тонкая стойка и кронштейн
    bm = bmesh.new()
    add_tube(bm, (cx, cy + 0.02, P.SIGN_POST_Z0),
             (cx, cy + 0.02, cz - r + 0.03), P.SIGN_POST_R, 10)
    add_tube(bm, (cx, cy + 0.02, cz), (cx, cy + 0.09, cz), 0.022, 8)
    add_box(bm, (cx, cy + 0.02, P.SIGN_POST_Z0 + 0.02), (0.24, 0.24, 0.04))
    obj_from_bm('Sign_Post', bm, c, MATS['steel_post'], smooth=True)


def build_canopy():
    build_truss()
    build_supports()
    build_roof_glass()
    build_sign()
