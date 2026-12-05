"""Проверка ключевых пропорций модели по ТЗ (печатается после сборки)."""

import math
import bpy
from mathutils import Vector

from . import params as P


def _bbox(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        return None
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return lo, hi


def _verts(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        return []
    return [ob.matrix_world @ v.co for v in ob.data.vertices]


def _glass_values():
    mat = bpy.data.materials.get('M_glass_roof') or bpy.data.materials.get('glass_roof')
    if mat is None or not mat.use_nodes:
        return {}
    bsdf = mat.node_tree.nodes.get('Principled BSDF')
    out = {}
    for key, name in (('transmission', 'Transmission Weight'), ('alpha', 'Alpha'),
                      ('rough', 'Roughness'), ('ior', 'IOR')):
        if bsdf and name in bsdf.inputs:
            out[key] = bsdf.inputs[name].default_value
    return out


def table(verbose=True):
    rows = []

    def add(label, ok, detail):
        rows.append((label, ok, detail))

    lo, hi = _bbox('Canopy_RoofGlass') or (Vector(), Vector())
    w, l = hi.x - lo.x, hi.y - lo.y
    add('кровля 12 x 6 м', abs(w - P.CANOPY_W) < 0.2 and abs(l - P.CANOPY_L) < 0.2,
        '%.2f x %.2f м' % (w, l))

    ang = P.roof_angle_deg()
    add('уклон 1:3 вдоль спуска', abs(ang - 18.43) < 0.1, '%.1f град' % ang)

    z_in, z_far = P.roof_z(P.CANOPY_Y0), P.roof_z(P.CANOPY_Y1)
    add('кровля: вход высокий, дальний конец низкий',
        abs(z_in - 5.0) < 1e-6 and abs(z_far - 1.0) < 1e-6,
        '(-3,-2)=%.2f (+3,-2)=%.2f (-3,+10)=%.2f (+3,+10)=%.2f'
        % (z_in, z_in, z_far, z_far))

    gv = _verts('Canopy_RoofGlass')
    by_y = {}
    for p in gv:
        by_y.setdefault(round(p.y, 6), []).append(p.z)
    same = max((max(v) - min(v) for v in by_y.values()), default=9.9)
    add('кровля: слева и справа одна высота', bool(by_y) and same < 1e-5,
        'перепад по X %.5f м' % same)
    dev = max((abs(p.z - (P.roof_z(p.y) + P.GLASS_MID)) for p in gv), default=9.9)
    add('стекло лежит в одной плоскости', bool(gv) and dev < 1e-5,
        'макс откл. %.5f м' % dev)

    t_min = min((p.z for p in _verts('Canopy_Truss')), default=-9.9)
    add('низ фермы >= 0.3 м над плиткой', t_min - P.Z_PAVER >= 0.3,
        '%.2f м' % (t_min - P.Z_PAVER))

    sv = _verts('Canopy_Supports')
    s_min = min((p.z for p in sv), default=-9.9)
    s_over = max((p.z - (P.roof_z(p.y) + P.GLASS_TOP) for p in sv), default=9.9)
    add('стойки не выше стекла и не под плиткой',
        bool(sv) and s_min >= P.Z_PAVER - 1e-6 and s_over <= 1e-6,
        'низ %.3f м, над стеклом %+.3f м' % (s_min, s_over))

    posts_lean = (all(P.POST_TOP_X > P.post_bot_x(y) for y in P.POST_YS)
                  and P.SEC_POST_X > P.SEC_POST_BOT_X)
    add('верхи стоек дальше от оси, чем низы', posts_lean,
        'осн %.2f > %.2f, втор. %.2f > %.2f'
        % (P.POST_TOP_X, P.POST_BOT_X, P.SEC_POST_X, P.SEC_POST_BOT_X))

    lowest = ('', 9.9)
    col = bpy.data.collections.get('Canopy')
    for ob in (col.objects if col else []):
        if ob.type != 'MESH':
            continue
        zmin = min((p.z for p in _verts(ob.name)), default=9.9)
        if zmin < lowest[1]:
            lowest = (ob.name, zmin)
    add('объекты навеса не уходят под плитку', lowest[1] >= -1e-6,
        'мин Z %.3f (%s)' % (lowest[1], lowest[0] or '-'))

    add('верхний пояс 6 см', abs(P.TRUSS_TOP_R * 2000 - 60) < 0.5,
        '%d мм' % round(P.TRUSS_TOP_R * 2000))
    add('нижний пояс 5 см', abs(P.TRUSS_BOT_R * 2000 - 50) < 0.5,
        '%d мм' % round(P.TRUSS_BOT_R * 2000))
    add('раскосы 4 см', abs(P.TRUSS_DIAG_R * 2000 - 40) < 0.5,
        '%d мм' % round(P.TRUSS_DIAG_R * 2000))
    add('узлы 12 см', abs(P.TRUSS_NODE_R * 2000 - 120) < 0.5,
        '%d мм' % round(P.TRUSS_NODE_R * 2000))
    add('опоры 15-20 см', 15.0 <= P.POST_R * 200 <= 20.0, '%d мм' % round(P.POST_R * 2000))

    slo, shi = _bbox('Sign_Rim') or (Vector((1, 0, 0)), Vector((0, 0, -1)))
    dx, dz = shi.x - slo.x, shi.z - slo.z
    add('знак круглый и небольшой',
        abs(dx - dz) < 0.02 and 0.7 <= dx <= 1.4,
        '%.2f x %.2f м' % (dx, dz))
    add('знак у кромки, не над навесом',
        (shi.z - P.ROOF_Z_HIGH) < 0.0 and abs(P.SIGN_POS[0]) > P.CANOPY_W * 0.5 - 0.2,
        'z=%.2f, x=%.2f' % (shi.z, P.SIGN_POS[0]))

    add('спуск широкий (>=4.5 м)',
        P.PIT_HALF_W * 2 >= 4.5 and P.PIT_DEPTH >= 2.5,
        '%.1f м x %.1f м' % (P.PIT_HALF_W * 2, P.PIT_DEPTH))

    g = _glass_values()
    ok_glass = (abs(g.get('transmission', 0) - 1.0) < 1e-3
                and abs(g.get('rough', 1) - 0.08) < 1e-3
                and abs(g.get('ior', 0) - 1.45) < 1e-3
                and abs(g.get('alpha', 1) - 1.0) < 1e-3)
    add('стекло: T 1.0 / R .08 / IOR 1.45 / A 1.0', ok_glass,
        'T=%.2f R=%.2f IOR=%.2f A=%.2f' % (g.get('transmission', -1),
                                           g.get('rough', -1), g.get('ior', -1),
                                           g.get('alpha', -1)))

    scene = bpy.context.scene
    add('рендер 1920x1080', (scene.render.resolution_x, scene.render.resolution_y) == (1920, 1080),
        '%dx%d' % (scene.render.resolution_x, scene.render.resolution_y))
    add('широкоугольный объектив 18-24 мм', 18.0 <= P.LENS <= 24.0, '%.0f мм' % P.LENS)

    ok_all = all(r[1] for r in rows)
    if verbose:
        for label, ok, detail in rows:
            print('CHECK %s %-38s %s' % ('OK ' if ok else 'BAD', label, detail))
        print('CHECK all_ok=%s' % ok_all)
    return 0.0, ok_all
