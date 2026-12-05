"""Советская жилая застройка справа: бежево-коричневые стены, балконы, вывески."""

import random
import bmesh

from . import params as P
from .materials import MATS
from .utils import coll, add_box, add_tube, obj_from_bm, make_text

XF = P.BLD_X


def _axes(y0, y1, n):
    span = (y1 - y0) - 3.2
    step = span / (max(1, n - 1))
    return [y0 + 1.6 + i * step for i in range(n)], step


BAL_W = 3.05                 # ширина балкона
BAL_SIDE = 1.48              # оси боковых стоек/панелей
BAL_WIN_W = 1.22             # окна за балконом уже обычных
BAL_WIN_Y = 0.80             # и сдвинуты к центру
BAL_SLAB_DROP = 0.86         # центр плиты ниже оси окна
RAIL_H = 1.05


def _window(bm_frame, bm_glass, bm_sill, y, z, w=1.34, h=1.78, sill=True):
    # Frame sits behind the glass, mullion in front; no coplanar faces.
    add_box(bm_frame, (XF - 0.005, y, z), (0.06, w, h))
    add_box(bm_glass, (XF - 0.06, y, z), (0.04, w - 0.18, h - 0.22))
    add_box(bm_frame, (XF - 0.10, y, z), (0.03, 0.05, h - 0.22))
    if sill:
        add_box(bm_sill, (XF - 0.10, y, z - h * 0.5 - 0.04),
                (0.22, w + 0.10, 0.07))


def _windows(c, ys, floors):
    bm_frame = bmesh.new()
    bm_glass = bmesh.new()
    bm_sill = bmesh.new()
    for a, y in enumerate(ys):
        for f in range(1, floors):
            z = f * P.FLOOR_H + 1.62
            if a % 2 == 0:
                # За балконом: два узких окна, стоящих прямо на плите.
                zs = z - BAL_SLAB_DROP + 0.07  # верх плиты
                zt = z + 0.89
                for dy in (-BAL_WIN_Y, BAL_WIN_Y):
                    _window(bm_frame, bm_glass, bm_sill, y + dy,
                            (zs + zt) * 0.5, w=BAL_WIN_W, h=zt - zs, sill=False)
            else:
                for dy in (-1.12, 1.12):
                    _window(bm_frame, bm_glass, bm_sill, y + dy, z)
    obj_from_bm('Building_WindowFrames', bm_frame, c, MATS['frame_white'])
    obj_from_bm('Building_WindowGlass', bm_glass, c, MATS['glass_win'])
    obj_from_bm('Building_WindowSills', bm_sill, c, MATS['concrete_light'])


def _balconies(c, ys, floors):
    bm_slab = bmesh.new()
    bm_bar = bmesh.new()
    bm_clad = bmesh.new()
    bm_glass = bmesh.new()
    for a, y in enumerate(ys):
        if a % 2:
            continue
        for f in range(1, floors):
            z = f * P.FLOOR_H + 1.62
            zb = z - BAL_SLAB_DROP
            top = zb + 0.07
            add_box(bm_slab, (XF - 0.68, y, zb), (1.36, BAL_W, 0.14))
            if random.random() < 0.45:
                # Остеклённый балкон: снизу и сверху коричневые панели,
                # между ними видимое стекло, а не сплошной короб.
                add_box(bm_clad, (XF - 1.30, y, top + 0.225),
                        (0.10, BAL_W, 0.45))
                add_box(bm_clad, (XF - 1.30, y, top + 1.21),
                        (0.10, BAL_W, 0.12))
                add_box(bm_glass, (XF - 1.26, y, top + 0.80),
                        (0.03, BAL_W - 0.22, 0.70))
                for k in (-1.0, 0.0, 1.0):
                    add_box(bm_clad, (XF - 1.24, y + k, top + 0.80),
                            (0.05, 0.04, 0.70))
                for sy in (-1.0, 1.0):
                    add_box(bm_clad, (XF - 0.70, y + sy * BAL_SIDE,
                                      top + 0.635), (1.22, 0.08, 1.27))
            else:
                rt = top + RAIL_H
                add_box(bm_bar, (XF - 1.33, y, rt), (0.05, BAL_W, 0.05))
                for sy in (-1.0, 1.0):
                    add_box(bm_bar, (XF - 0.70, y + sy * BAL_SIDE, rt),
                            (1.26, 0.04, 0.04))
                n = 17
                for k in range(n):
                    yy = y - BAL_W * 0.5 + 0.05 + (BAL_W - 0.10) * k / (n - 1)
                    add_box(bm_bar, (XF - 1.33, yy, top + RAIL_H * 0.5),
                            (0.035, 0.028, RAIL_H - 0.04))
    obj_from_bm('Building_BalconySlabs', bm_slab, c, MATS['concrete_light'])
    obj_from_bm('Building_BalconyBars', bm_bar, c, MATS['bars'], smooth=True)
    obj_from_bm('Building_BalconyCladding', bm_clad, c, MATS['cladding'])
    obj_from_bm('Building_BalconyGlass', bm_glass, c, MATS['glass_win'])


def _blinds(c, y, title):
    """Частично опущенные жалюзи в витрине, за рамой и перед стеклом."""
    x = XF - 0.165              # 9.035, между рамой и стеклом
    z_top = 2.60
    z_bot = 1.35
    bm = bmesh.new()

    # Короб в верхней части витрины.
    add_box(bm, (x - 0.003, y, z_top + 0.045), (0.04, 3.94, 0.09))

    # Ламели под небольшим наклоном.
    z = z_top
    while z >= z_bot:
        add_box(bm, (x, y, z), (0.026, 3.90, 0.012), rot=(0.0, 0.35, 0.0))
        z -= 0.062

    # Нижняя планка и шнуры.
    add_box(bm, (x, y, z_bot - 0.02), (0.036, 3.90, 0.03))
    for cy in (-1.52, 1.52):
        add_box(bm, (x - 0.014, y + cy, (z_top + z_bot) * 0.5),
                (0.008, 0.008, z_top - z_bot))

    obj_from_bm('Building_ShopBlinds_%s' % title, bm, c, MATS['blind'])


def _shop(c, y, title, sign_mat, awning=False):
    """Витрина первого этажа с вывеской."""
    bm = bmesh.new()
    add_box(bm, (XF - 0.09, y, 1.62), (0.10, 3.90, 2.20))
    obj_from_bm('Building_ShopGlass_%s' % title, bm, c, MATS['shop_glass'])

    # тёплый свет внутри витрины
    bm = bmesh.new()
    add_box(bm, (XF - 0.008, y, 1.70), (0.012, 3.30, 1.75))
    obj_from_bm('Building_ShopGlow_%s' % title, bm, c, MATS['shop_glow'])

    bm = bmesh.new()
    add_box(bm, (XF - 0.10, y - 1.98, 1.62), (0.16, 0.16, 2.30))
    add_box(bm, (XF - 0.10, y + 1.98, 1.62), (0.16, 0.16, 2.30))
    add_box(bm, (XF - 0.10, y, 2.76), (0.16, 4.10, 0.16))
    add_box(bm, (XF - 0.10, y, 0.48), (0.16, 4.10, 0.18))
    add_box(bm, (XF - 0.10, y - 0.7, 1.62), (0.16, 0.09, 2.30))
    add_box(bm, (XF - 0.10, y + 0.7, 1.62), (0.16, 0.09, 2.30))
    obj_from_bm('Building_ShopFrame_%s' % title, bm, c, MATS['shop_frame'])

    # вывеска: сидит в полосе между витриной и рядом окон, с зазором
    # до белых подоконников сверху -- иначе баннер с ними сливается
    bm = bmesh.new()
    add_box(bm, (XF - 0.04, y, 3.21), (0.32, 4.35, 0.50))
    obj_from_bm('Building_ShopSign_%s' % title, bm, c, sign_mat)
    txt = make_text('Building_ShopText_%s' % title, title, 0.30, c,
                    MATS['frame_white'], extrude=0.004)
    txt.location = (XF - 0.21, y, 3.21)
    txt.rotation_euler = (1.5707963, 0.0, -1.5707963)

    if awning:
        bm = bmesh.new()
        add_box(bm, (XF - 0.55, y, 3.02), (1.00, 4.10, 0.06),
                rot=(0.0, -0.16, 0.0))
        obj_from_bm('Building_Awning_%s' % title, bm, c, MATS['awning'])

    _blinds(c, y, title)


def build_building():
    c = coll('Building')
    xf = XF
    y0, y1 = P.BLD_Y0, P.BLD_Y1
    yc = 0.5 * (y0 + y1)
    length = y1 - y0
    ys, step = _axes(y0, y1, P.BLD_AXES)

    # объём и кровельный парапет
    bm = bmesh.new()
    add_box(bm, (xf + P.BLD_DEPTH * 0.5, yc, P.BLD_H * 0.5),
            (P.BLD_DEPTH, length, P.BLD_H))
    add_box(bm, (xf + P.BLD_DEPTH * 0.5, yc, P.BLD_H + 0.34),
            (P.BLD_DEPTH, length + 0.24, 0.68))
    obj_from_bm('Building_Volume', bm, c, MATS['plaster'])

    # цоколь
    bm = bmesh.new()
    add_box(bm, (xf - 0.05, yc, 0.55), (0.14, length + 0.06, 1.10))
    obj_from_bm('Building_Plinth', bm, c, MATS['plinth'])

    # коричневые пилоны и межэтажные пояса
    bm = bmesh.new()
    for y in ys:
        add_box(bm, (xf - 0.07, y - step * 0.5, (P.BLD_H + 1.0) * 0.5),
                (0.16, 0.62, P.BLD_H - 1.0))
    add_box(bm, (xf - 0.09, yc, P.BLD_H - 0.35), (0.20, length, 0.55))
    add_box(bm, (xf - 0.09, yc, P.FLOOR_H + 0.05), (0.18, length, 0.25))
    obj_from_bm('Building_Pilasters', bm, c, MATS['plaster_brown'])

    _windows(c, ys, P.BLD_FLOORS)
    _balconies(c, ys, P.BLD_FLOORS)

    # первый этаж: три вывески
    _shop(c, ys[1], 'АПТЕКА', MATS['shop_sign_c'])
    _shop(c, ys[3], 'МАГАЗИН', MATS['shop_sign_a'], awning=True)
    _shop(c, ys[6], 'КАФЕ', MATS['shop_sign_b'])

    # кондиционеры и водосточные трубы
    bm = bmesh.new()
    for y, z in ((ys[4], 4.5), (ys[7], 7.5), (ys[8], 10.6), (ys[2], 6.4)):
        add_box(bm, (xf - 0.24, y, z), (0.44, 0.86, 0.56))
    obj_from_bm('Building_ACUnits', bm, c, MATS['ac'])

    bm = bmesh.new()
    for y in (y0 + 0.35, y1 - 0.35):
        add_tube(bm, (xf - 0.10, y, 0.9), (xf - 0.10, y, P.BLD_H - 0.4), 0.055, 8)
    obj_from_bm('Building_Drainpipes', bm, c, MATS['metal_dark'], smooth=True)

    # --- второй дом в глубине квартала ---
    y0b, y1b = P.BLD2_Y0, P.BLD2_Y1
    ycb = 0.5 * (y0b + y1b)
    lb = y1b - y0b
    bm = bmesh.new()
    add_box(bm, (xf + 2.0 + P.BLD_DEPTH * 0.5, ycb, P.BLD2_H * 0.5),
            (P.BLD_DEPTH, lb, P.BLD2_H))
    add_box(bm, (xf + 2.0 + P.BLD_DEPTH * 0.5, ycb, P.BLD2_H + 0.3),
            (P.BLD_DEPTH, lb + 0.2, 0.6))
    obj_from_bm('Building_Far_Volume', bm, c, MATS['plaster_brown'])

    ysb, stepb = _axes(y0b, y1b, 7)
    bm = bmesh.new()
    bm_g = bmesh.new()
    for y in ysb:
        for f in range(P.BLD2_FLOORS):
            z = f * P.FLOOR_H + 1.8
            for dy in (-1.15, 1.15):
                add_box(bm, (xf + 1.94, y + dy, z), (0.12, 1.30, 1.70))
                add_box(bm_g, (xf + 1.90, y + dy, z), (0.06, 1.12, 1.52))
    obj_from_bm('Building_Far_Windows', bm, c, MATS['frame_white'])
    obj_from_bm('Building_Far_Glass', bm_g, c, MATS['glass_win'])
