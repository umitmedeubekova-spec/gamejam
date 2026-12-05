"""Спуск: широкие ступени, бетонные стены, тёмный проём, поручни."""

import math

import bmesh
import bpy

from . import params as P
from .materials import MATS, make_glass
from .utils import coll, add_box, add_tube, add_disc, obj_from_bm, set_in


DOOR_PREFIX = 'Entry_'


def _rail_z(y):
    """Высота поручня над ступенями."""
    t = (y - P.PIT_Y0) / (P.step_run() * P.STEP_COUNT)
    return 0.95 - P.PIT_DEPTH * min(1.0, max(0.0, t))


def build_stairs():
    c = coll('Pit')
    run = P.step_run()
    depth = P.PIT_DEPTH
    seg_w = 2.0 * P.PIT_HALF_W

    bm = bmesh.new()
    for i in range(P.STEP_COUNT):
        top = P.step_top(i)
        add_box(bm, (0.0, P.step_y(i), (top - depth) * 0.5),
                (seg_w, run, top + depth))
    y_land = P.PIT_Y0 + run * P.STEP_COUNT + P.PIT_LANDING * 0.5
    add_box(bm, (0.0, y_land, -depth + 0.10), (seg_w, P.PIT_LANDING, 0.20))
    obj_from_bm('Pit_Stairs', bm, c, MATS['stairs'])

    # тёмные противоскользящие носики
    bm = bmesh.new()
    for i in range(P.STEP_COUNT):
        add_box(bm, (0.0, P.PIT_Y0 + i * run + 0.08, P.step_top(i) + 0.012),
                (seg_w - 0.05, 0.16, 0.028))
    obj_from_bm('Pit_Nosing', bm, c, MATS['nosing'])


def build_walls():
    c = coll('Pit')
    depth = P.PIT_DEPTH
    half = P.PIT_HALF_W
    wt = P.WALL_T
    y0, y1 = P.PIT_Y0, P.PIT_Y1
    h = depth + P.PARAPET_H
    zc = (-depth + P.PARAPET_H) * 0.5

    bm = bmesh.new()
    bm_cap = bmesh.new()
    for sx in (-1.0, 1.0):
        x = sx * (half + wt * 0.5)
        add_box(bm, (x, (y0 + y1) * 0.5 - 0.07, zc), (wt, y1 - y0 + 0.15, h))
        add_box(bm_cap, (x, (y0 + y1) * 0.5 - 0.07, P.PARAPET_H + P.CAP_T * 0.5),
                (wt + 2.0 * P.CAP_OVER, y1 - y0 + 0.25, P.CAP_T))

    # дальняя стена с проёмом
    pw = P.PORTAL_W * 0.5
    portal_top = -depth + P.PORTAL_H
    for sx in (-1.0, 1.0):
        w = half + wt - pw
        add_box(bm, (sx * (pw + w * 0.5), y1 + wt * 0.5, zc),
                (w, wt, h))
    add_box(bm, (0.0, y1 + wt * 0.5, (portal_top + P.PARAPET_H) * 0.5),
            (pw * 2.0, wt, P.PARAPET_H - portal_top))
    add_box(bm_cap, (0.0, y1 + wt * 0.5, P.PARAPET_H + P.CAP_T * 0.5),
            (half * 2.0 + wt * 2.0, wt + 0.10, P.CAP_T))
    obj_from_bm('Pit_Walls', bm, c, MATS['concrete'])
    obj_from_bm('Pit_Caps', bm_cap, c, MATS['concrete_light'])

    # горизонтальные швы опалубки на внутренних гранях
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        for z in (-0.55, -1.25, -1.95, -2.65):
            add_box(bm, (sx * (half - 0.004), (y0 + y1) * 0.5 - 0.05, z),
                    (0.012, y1 - y0 - 0.20, 0.022))
    obj_from_bm('Pit_FormworkJoints', bm, c, MATS['nosing'])


def build_portal():
    """Тёмный проём: рама, тоннель, слабый свет в глубине."""
    c = coll('Pit')
    depth = P.PIT_DEPTH
    pw = P.PORTAL_W * 0.5
    portal_top = -depth + P.PORTAL_H
    y1 = P.PIT_Y1

    # пол тоннеля -- светлее стен, чтобы читалась глубина
    bm = bmesh.new()
    add_box(bm, (0.0, y1 + P.TUNNEL_L * 0.5, -depth + 0.05),
            (pw * 2.0, P.TUNNEL_L, 0.10))
    obj_from_bm('Pit_TunnelFloor', bm, c, MATS['stairs'])

    # тёмная облицовка тоннеля
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * pw, y1 + P.TUNNEL_L * 0.5, (portal_top - depth) * 0.5),
                (0.12, P.TUNNEL_L, P.PORTAL_H))
    add_box(bm, (0.0, y1 + P.TUNNEL_L * 0.5, portal_top),
            (pw * 2.0, P.TUNNEL_L, 0.10))
    add_box(bm, (0.0, y1 + P.TUNNEL_L, (portal_top - depth) * 0.5),
            (pw * 2.0, 0.12, P.PORTAL_H))
    obj_from_bm('Pit_Tunnel', bm, c, MATS['tunnel_dark'])

    # металлическая рама проёма
    bm = bmesh.new()
    for sx in (-1.0, 1.0):
        add_box(bm, (sx * (pw + 0.06), y1 - 0.04, (portal_top - depth) * 0.5),
                (0.12, 0.16, P.PORTAL_H + 0.12))
    add_box(bm, (0.0, y1 - 0.04, portal_top + 0.06),
            (pw * 2.0 + 0.24, 0.16, 0.12))
    obj_from_bm('Pit_PortalFrame', bm, c, MATS['graphite'])

    # тёплая световая полоса над проёмом -- читается с улицы
    bm = bmesh.new()
    add_box(bm, (0.0, y1 - 0.06, portal_top + 0.30), (1.90, 0.06, 0.10))
    obj_from_bm('Pit_PortalStrip', bm, c, MATS['lamp_warm'])
    bm = bmesh.new()
    add_box(bm, (0.0, y1 - 0.02, portal_top + 0.30), (2.05, 0.03, 0.19))
    obj_from_bm('Pit_PortalStripFrame', bm, c, MATS['graphite'])

    # тусклые плафоны в тоннеле
    bm = bmesh.new()
    for y in (y1 + 0.9, y1 + 1.9):
        add_box(bm, (0.0, y, portal_top - 0.06), (1.15, 0.22, 0.06))
    obj_from_bm('Pit_PortalLamps', bm, c, MATS['lamp_warm'])


def build_handrails():
    c = coll('Pit')
    bm = bmesh.new()
    y_end = P.PIT_Y0 + P.step_run() * P.STEP_COUNT

    for sx in (-1.0, 1.0):
        x = sx * (P.PIT_HALF_W - 0.10)
        add_tube(bm, (x, P.PIT_Y0 + 0.05, _rail_z(P.PIT_Y0)),
                 (x, y_end, _rail_z(y_end)), 0.024, 10)
        # стойки поручня
        for k in range(6):
            y = P.PIT_Y0 + 0.15 + k * (y_end - P.PIT_Y0 - 0.30) / 5.0
            zt = _rail_z(y)
            zs = -P.PIT_DEPTH * (y - P.PIT_Y0) / max(1e-6, y_end - P.PIT_Y0)
            add_tube(bm, (x, y, zs + 0.02), (x, y, zt), 0.018, 8)
        # ограждение на парапете у входа
        xp = sx * (P.PIT_HALF_W + P.WALL_T * 0.5)
        add_tube(bm, (xp, P.PIT_Y0 - 0.12, P.PARAPET_H + 0.42),
                 (xp, P.PIT_Y1 + 0.20, P.PARAPET_H + 0.42), 0.024, 10)
        for k in range(5):
            y = P.PIT_Y0 - 0.05 + k * (P.PIT_Y1 - P.PIT_Y0 + 0.2) / 4.0
            add_tube(bm, (xp, y, P.PARAPET_H), (xp, y, P.PARAPET_H + 0.42),
                     0.020, 8)
    # центральный поручень на широком спуске
    add_tube(bm, (0.0, P.PIT_Y0 + 0.6, _rail_z(P.PIT_Y0)),
             (0.0, y_end, _rail_z(y_end)), 0.024, 10)
    for k in range(4):
        y = P.PIT_Y0 + 0.9 + k * (y_end - P.PIT_Y0 - 1.2) / 3.0
        add_tube(bm, (0.0, y, -P.PIT_DEPTH * (y - P.PIT_Y0) / (y_end - P.PIT_Y0)),
                 (0.0, y, _rail_z(y)), 0.018, 8)
    obj_from_bm('Pit_Handrails', bm, c, MATS['rail'], smooth=True)


def build_entrance_doors():
    """Две стеклянные двери в проёме в конце спуска -- вход в станцию."""
    for ob in list(bpy.data.objects):
        if ob.name.startswith(DOOR_PREFIX):
            mesh = ob.data if ob.type == 'MESH' else None
            bpy.data.objects.remove(ob, do_unlink=True)
            if mesh is not None and mesh.users == 0:
                bpy.data.meshes.remove(mesh)

    c = bpy.data.collections.get('Pit') or coll('Pit')
    frame_mat = bpy.data.materials.get('graphite')
    handle_mat = bpy.data.materials.get('steel_light')
    glass_mat = bpy.data.materials.get('glass_side')
    if glass_mat is None:
        glass_mat = make_glass('glass_side', '#9FD8D4', transmission=0.85, alpha=0.45)
    bsdf = glass_mat.node_tree.nodes.get('Principled BSDF')
    for socket, value in (('Alpha', 0.26), ('Transmission Weight', 0.95),
                          ('Roughness', 0.03)):
        set_in(bsdf, socket, value)

    half = P.PORTAL_W * 0.5              # 2.15 -- проём в дальней стене
    door_y = P.PIT_Y1 + 0.04             # сразу за рамой проёма
    floor = -P.PIT_DEPTH                 # -2.90
    base = floor + 0.03
    top = floor + P.PORTAL_H - 0.10      # -0.75
    leaf_h = top - base                  # 2.12
    leaf_t = 0.05
    border = 0.045
    door_count = 6                       # узкие двери, как в европейском входе
    gap = 0.012
    jamb_w = 0.06
    inner_half = half - jamb_w
    leaf_w = (2.0 * inner_half - gap * (door_count - 1)) / door_count

    bm_frame = bmesh.new()
    bm_glass = bmesh.new()
    bm_handle = bmesh.new()

    # Неподвижная рама в проёме: боковые стойки и притолока.
    for sx in (-1.0, 1.0):
        add_box(bm_frame, (sx * (half - jamb_w * 0.5), door_y, (base + top) * 0.5),
                (jamb_w, 0.14, top - base))
    add_box(bm_frame, (0.0, door_y, top + 0.04), (2.0 * half, 0.14, 0.08))

    bar_y = door_y - leaf_t * 0.5 - 0.05
    for i in range(door_count):
        x0 = -inner_half + i * (leaf_w + gap)
        x1 = x0 + leaf_w
        centre_x = (x0 + x1) * 0.5

        # Рама створки.
        for z in (base + border * 0.5, top - border * 0.5):
            add_box(bm_frame, (centre_x, door_y, z), (leaf_w, leaf_t, border))
        for x in (x0 + border * 0.5, x1 - border * 0.5):
            add_box(bm_frame, (x, door_y, (base + top) * 0.5),
                    (border, leaf_t, leaf_h))

        # Стекло.
        add_box(bm_glass, (centre_x, door_y, (base + top) * 0.5),
                (leaf_w - 2.0 * border, 0.02, leaf_h - 2.0 * border))

        # Ручки парами у притвора: 1-2, 3-4, 5-6.
        handle_x = (x1 - 0.07) if i % 2 == 0 else (x0 + 0.07)
        add_tube(bm_handle, (handle_x, bar_y, floor + 0.85),
                 (handle_x, bar_y, floor + 1.40), 0.016, segs=10)
        for z in (floor + 0.90, floor + 1.35):
            add_tube(bm_handle, (handle_x, door_y - leaf_t * 0.5, z),
                     (handle_x, bar_y, z), 0.010, segs=8)

    obj_from_bm('Entry_DoorFrame', bm_frame, c, frame_mat)
    obj_from_bm('Entry_DoorGlass', bm_glass, c, glass_mat, recalc=True)
    obj_from_bm('Entry_DoorHandles', bm_handle, c, handle_mat, smooth=True)


def build_details():
    c = coll('Pit')
    # урна у входа
    bm = bmesh.new()
    cx, cy = 4.35, -1.60
    for dx in (-0.16, 0.16):
        for dy in (-0.14, 0.14):
            add_tube(bm, (cx + dx, cy + dy, 0.0), (cx + dx, cy + dy, 0.28), 0.018, 8)
    add_box(bm, (cx, cy, 0.56), (0.44, 0.38, 0.56))
    add_box(bm, (cx, cy, 0.85), (0.47, 0.41, 0.03))
    obj_from_bm('Street_TrashBin', bm, c, MATS['graphite'])

    # люк на плите
    bm = bmesh.new()
    add_disc(bm, (6.10, -4.60, P.Z_PAVER + 0.006), 0.36, 24, 'Z', 0.03)
    obj_from_bm('Ground_Manhole', bm, c, MATS['metal_dark'])


def build_pit():
    build_stairs()
    build_walls()
    build_portal()
    build_handrails()
    build_details()
    build_entrance_doors()
