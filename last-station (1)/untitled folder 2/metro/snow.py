"""Снежный покров: земля, ступени, навес, дом, фон, деревья и мелочи.

Геометрия, а не только материал: сугробы, шапки на парапетах, карнизах и
перилах.  Процедурный шум в материале при экспорте в GLB теряется, поэтому
объём снега задаётся реальными неровностями сетки.
"""

import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

from . import params as P
from . import utils
from .background import BG_LOW_PLANS, BG_PLANS
from .building import BAL_SLAB_DROP, BAL_W, _axes
from .materials import MATS, make_mat
from .utils import add_box, add_disc, obj_from_bm

PIT_CLEAR_X = P.PIT_HALF_W + P.WALL_T + 0.20   # 2.86: снег не лезет на парапет
PIT_CLEAR_Y0 = P.PIT_Y0 - 0.30
PIT_CLEAR_Y1 = P.PIT_Y1 + 0.15
SNOW_Z = 0.105


def _ensure_materials():
    for key, color_hex, rough in (('snow', '#F1F4F7', 0.74),
                                  ('snow_shade', '#E4EAF0', 0.78)):
        mat = bpy.data.materials.get(key)
        if mat is None:
            mat = make_mat(key, color_hex, rough,
                           noise=(1.8, 3.0, '#F6F8FB', '#DFE5EC'), bump=0.10)
        MATS[key] = mat


def _collection():
    c = bpy.data.collections.get('Snow')
    if c is None:
        c = utils.coll('Snow')
    utils.COLLS['Snow'] = c
    return c


def _clear(c):
    for ob in list(c.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def _ground_z(x, y):
    """Толщина покрова с мягкими заносами, 7-14 см над плиткой."""
    return (SNOW_Z
            + 0.018 * math.sin(x * 1.7 + 0.6) * math.cos(y * 1.1 + 1.3)
            + 0.010 * math.sin(x * 4.3 + y * 2.9 + 0.8)
            + 0.005 * math.cos(x * 7.1 - y * 5.3))


def _mound(bm, center, rx, ry, rz, sub=2):
    M = (Matrix.Translation(Vector(center))
         @ Matrix.Diagonal(Vector((rx, ry, rz, 1.0))))
    bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=1.0, matrix=M)


def _ground_patch(bm, x0, x1, y0, y1, step=0.55):
    nx = max(1, int(round((x1 - x0) / step)))
    ny = max(1, int(round((y1 - y0) / step)))
    grid = {}
    for i in range(nx + 1):
        for j in range(ny + 1):
            x = x0 + (x1 - x0) * i / nx
            y = y0 + (y1 - y0) * j / ny
            if 0 < i < nx and 0 < j < ny:
                x += random.uniform(-0.09, 0.09)
                y += random.uniform(-0.09, 0.09)
            grid[(i, j)] = bm.verts.new((x, y, _ground_z(x, y)))
    for i in range(nx):
        for j in range(ny):
            bm.faces.new((grid[(i, j)], grid[(i + 1, j)],
                          grid[(i + 1, j + 1)], grid[(i, j + 1)]))


def _build_ground(c):
    """Сплошной покров в обход лестницы, с бордюрами и заносами."""
    bm = bmesh.new()
    _ground_patch(bm, P.ROAD_X0, -PIT_CLEAR_X, P.PAVE_Y0, P.PAVE_Y1)
    _ground_patch(bm, PIT_CLEAR_X, P.BLD_X, P.PAVE_Y0, P.PAVE_Y1)
    _ground_patch(bm, -PIT_CLEAR_X, PIT_CLEAR_X, P.PAVE_Y0, PIT_CLEAR_Y0)
    _ground_patch(bm, -PIT_CLEAR_X, PIT_CLEAR_X, PIT_CLEAR_Y1, P.PAVE_Y1)
    ob = obj_from_bm('Snow_Ground', bm, c, MATS['snow'], smooth=True)
    mod = ob.modifiers.new('Solidify', 'SOLIDIFY')
    mod.thickness = 0.15
    mod.offset = -1.0

    # бордюры под снегом: белые полосы по верху камня
    bm = bmesh.new()
    mid_y = (P.PAVE_Y0 + P.PAVE_Y1) * 0.5
    length = P.PAVE_Y1 - P.PAVE_Y0
    for x, w in ((-4.40, 0.28), (-6.20, 0.30)):
        add_box(bm, (x, mid_y, 0.168), (w, length, 0.055))
    obj_from_bm('Snow_Curbs', bm, c, MATS['snow'], smooth=False)

    # заносы у бордюров, у стены дома и вокруг спуска: низкие, слитные
    bm = bmesh.new()
    y = P.PAVE_Y0 + 0.4
    while y < P.PAVE_Y1 - 0.3:
        for x in (-6.05, -4.55):
            _mound(bm, (x + random.uniform(-0.12, 0.12), y,
                        0.112 + random.uniform(-0.005, 0.015)),
                   random.uniform(0.24, 0.36), random.uniform(0.32, 0.48),
                   random.uniform(0.045, 0.085))
        y += 0.52

    y = P.BLD_Y0 + 0.5
    while y < P.BLD_Y1 - 0.4:
        _mound(bm, (P.BLD_X - 0.24 + random.uniform(-0.06, 0.04), y,
                    0.116 + random.uniform(0.0, 0.02)),
               random.uniform(0.24, 0.36), random.uniform(0.42, 0.70),
               random.uniform(0.05, 0.10))
        y += 0.72

    # снежный бортик по краю спуска (кроме входа)
    for x in (-PIT_CLEAR_X - 0.08, PIT_CLEAR_X + 0.08):
        y = PIT_CLEAR_Y0 + 0.2
        while y < PIT_CLEAR_Y1 - 0.1:
            _mound(bm, (x + random.uniform(-0.08, 0.08), y,
                        0.118 + random.uniform(0.0, 0.02)),
                   random.uniform(0.22, 0.32), random.uniform(0.26, 0.40),
                   random.uniform(0.05, 0.09))
            y += 0.34
    obj_from_bm('Snow_Drifts', bm, c, MATS['snow'], smooth=True)


def _build_pit(c):
    """Снег на ступенях по краям, шапки на парапетах и перилах."""
    bm = bmesh.new()
    run = P.step_run()
    for i in range(P.STEP_COUNT):
        z = P.step_top(i) + 0.022
        y = P.step_y(i) + 0.03
        for sx in (-1.0, 1.0):
            add_box(bm, (sx * 1.92, y, z),
                    (0.72, run * 0.82, 0.040),
                    rot=(random.uniform(-0.02, 0.02), 0.0, 0.0))
    # нижняя площадка: снег у стен, середина протоптана
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * 1.95, P.PIT_Y1 - 0.26, -P.PIT_DEPTH + 0.135),
                (0.62, 0.40, 0.035))
    obj_from_bm('Snow_Stairs', bm, c, MATS['snow'], smooth=False)

    # шапки на бетонных козырьках стен
    bm = bmesh.new()
    xw = P.PIT_HALF_W + P.WALL_T * 0.5
    cap_z = P.PARAPET_H + P.CAP_T + 0.022
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * xw, (P.PIT_Y0 + P.PIT_Y1) * 0.5, cap_z),
                (P.WALL_T + 0.10, P.PIT_Y1 - P.PIT_Y0 + 0.22, 0.055))
    add_box(bm, (0.0, P.PIT_Y1 + P.WALL_T * 0.5, cap_z),
            (P.PIT_HALF_W * 2.0 + P.WALL_T * 2.0, P.WALL_T + 0.14, 0.055))
    obj_from_bm('Snow_ParapetCaps', bm, c, MATS['snow'], smooth=False)

    # снег на верхних поручнях парапета
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * xw, P.PIT_Y1 * 0.5, P.PARAPET_H + 0.445),
                (0.055, P.PIT_Y1 + 0.28, 0.026))
    obj_from_bm('Snow_Rails', bm, c, MATS['snow'], smooth=False)


def _build_canopy(c):
    """Снег на стеклянной кровле не держится: только шапка на знаке."""
    bm = bmesh.new()
    sx, sy, sz = P.SIGN_POS
    _mound(bm, (sx, sy + 0.01, sz + P.SIGN_D * 0.5 - 0.015),
           0.32, 0.12, 0.075)
    obj_from_bm('Snow_Sign', bm, c, MATS['snow'], smooth=True)


def _build_building(c):
    bm = bmesh.new()
    yc = 0.5 * (P.BLD_Y0 + P.BLD_Y1)
    length = P.BLD_Y1 - P.BLD_Y0

    # крыша и парапет
    add_box(bm, (P.BLD_X + P.BLD_DEPTH * 0.5, yc, P.BLD_H + 0.08),
            (P.BLD_DEPTH - 0.25, length - 0.25, 0.16))
    add_box(bm, (P.BLD_X + P.BLD_DEPTH * 0.5, yc, P.BLD_H + 0.73),
            (P.BLD_DEPTH + 0.32, length + 0.36, 0.10))

    # снег на плитах балконов: белая кромка видна снизу
    ys, _ = _axes(P.BLD_Y0, P.BLD_Y1, P.BLD_AXES)
    for a, y in enumerate(ys):
        if a % 2:
            continue
        for f in range(1, P.BLD_FLOORS):
            top = f * P.FLOOR_H + 1.62 - BAL_SLAB_DROP + 0.07
            add_box(bm, (P.BLD_X - 0.68, y, top + 0.030),
                    (1.38, BAL_W + 0.03, 0.05))

    # снег на козырьке МАГАЗИНА; верх вывесок не трогаем, чтобы белая
    # шапка не сливалась с подоконниками над ними
    add_box(bm, (P.BLD_X - 0.55, ys[3], 3.075), (1.02, 4.10, 0.04),
            rot=(0.0, -0.16, 0.0))

    # второй дом
    ycb = 0.5 * (P.BLD2_Y0 + P.BLD2_Y1)
    add_box(bm, (P.BLD_X + 2.0 + P.BLD_DEPTH * 0.5, ycb, P.BLD2_H + 0.07),
            (P.BLD_DEPTH - 0.2, P.BLD2_Y1 - P.BLD2_Y0 - 0.2, 0.14))
    add_box(bm, (P.BLD_X + 2.0 + P.BLD_DEPTH * 0.5, ycb, P.BLD2_H + 0.64),
            (P.BLD_DEPTH + 0.30, P.BLD2_Y1 - P.BLD2_Y0 + 0.30, 0.08))
    obj_from_bm('Snow_Building', bm, c, MATS['snow'], smooth=False)


def _build_background(c):
    bm = bmesh.new()
    for x, y, w, d, h in BG_PLANS + BG_LOW_PLANS:
        add_box(bm, (x, y, h + 0.07), (w + 0.30, d + 0.30, 0.14))
        add_box(bm, (x, y, h + 0.19), (w + 0.06, d + 0.06, 0.10))
    obj_from_bm('Snow_Background', bm, c, MATS['snow'], smooth=False)


def _crown_top(name, cx, cy, reach):
    ob = bpy.data.objects.get(name)
    if ob is None or ob.type != 'MESH':
        return None
    mw = ob.matrix_world
    top = None
    for v in ob.data.vertices:
        co = mw @ v.co
        if abs(co.x - cx) <= reach and abs(co.y - cy) <= reach:
            if top is None or co.z > top:
                top = co.z
    return top


def _crown_snow(bm, top, cx, cy, spread, count, rmin, rmax):
    if top is None:
        return
    for _ in range(count):
        r = random.uniform(rmin, rmax)
        _mound(bm, (cx + random.uniform(-spread, spread),
                    cy + random.uniform(-spread, spread),
                    top - random.uniform(0.10, 0.75)),
               r, r, r * 0.55)


def _build_vegetation(c):
    bm = bmesh.new()
    for y in P.TREE_YS:
        top = _crown_top('Veg_TreeCrowns', P.TREE_X, y, 2.2)
        _crown_snow(bm, top, P.TREE_X, y, 1.25, 16, 0.16, 0.34)
    for y in P.BUSH_YS:
        top = _crown_top('Veg_Bushes', P.BUSH_X, y, 1.6)
        _crown_snow(bm, top, P.BUSH_X, y, 0.75, 5, 0.18, 0.30)
    for x, y in zip(P.BG_TREE_X, P.BG_TREE_Y):
        for dx, dy in ((0.0, 0.0), (2.6, 2.0), (-2.4, 2.4)):
            top = _crown_top('Veg_BgCrowns', x + dx, y + dy, 3.2)
            _crown_snow(bm, top, x + dx, y + dy, 2.0, 8, 0.25, 0.46)
    obj_from_bm('Snow_Trees', bm, c, MATS['snow'], smooth=True)


def _build_details(c):
    bm = bmesh.new()
    # урна, снегоочистительный знак, фонарь и верх опоры
    add_box(bm, (4.35, -1.60, 0.885), (0.50, 0.44, 0.05))
    add_box(bm, (-6.70, -9.20, 2.685), (0.09, 0.64, 0.045))
    add_box(bm, (7.15, 14.0, 8.005), (0.68, 0.32, 0.045))
    add_disc(bm, (-7.60, 4.20, 9.82), 0.235, 20, 'Z', 0.05)
    obj_from_bm('Snow_Details', bm, c, MATS['snow'], smooth=False)


def build_snow():
    random.seed(P.SEED + 31)
    _ensure_materials()
    c = _collection()
    _clear(c)
    _build_ground(c)
    _build_pit(c)
    _build_canopy(c)
    _build_building(c)
    _build_background(c)
    _build_vegetation(c)
    _build_details(c)
    bpy.context.view_layer.update()
    print('SNOW:', sorted(ob.name for ob in c.objects))
