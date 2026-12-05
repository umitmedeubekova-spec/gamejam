"""Утилиты: очистка сцены, bmesh-примитивы, объекты, коллекции."""

import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler

from . import params as P

COLLS = {}


def purge_all():
    """Полная очистка файла."""
    if bpy.context.object and bpy.context.object.mode != 'OBJECT':
        try:
            bpy.ops.object.mode_set(mode='OBJECT')
        except Exception:
            pass
    for ob in list(bpy.data.objects):
        try:
            bpy.data.objects.remove(ob, do_unlink=True)
        except Exception:
            pass
    for c in list(bpy.data.collections):
        try:
            bpy.data.collections.remove(c)
        except Exception:
            pass
    for store in ('meshes', 'curves', 'materials', 'node_groups', 'cameras',
                  'lights', 'textures', 'images', 'worlds'):
        coll = getattr(bpy.data, store, None)
        if coll is None:
            continue
        for block in list(coll):
            try:
                coll.remove(block)
            except Exception:
                pass
    random.seed(P.SEED)


def new_coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    COLLS[name] = c
    return c


def coll(name):
    return COLLS.get(name) or new_coll(name)


def build_collections():
    for name in ('Canopy', 'Pit', 'Ground', 'Building',
                 'Vegetation', 'Street', 'Background', 'Snow', 'Lighting'):
        new_coll(name)


def hexcol(h, alpha=1.0):
    h = h.lstrip('#')
    srgb = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in srgb]
    return (lin[0], lin[1], lin[2], alpha)


def set_in(node, name, value):
    try:
        if name in node.inputs:
            node.inputs[name].default_value = value
            return True
    except Exception:
        pass
    return False


def add_tube(bm, p1, p2, r, segs=8, cap=True):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    if d.length < 1e-6:
        return []
    M = d.to_track_quat('Z', 'Y').to_matrix()
    rings = []
    for k in (0.0, 1.0):
        base = p1 + d * k
        ring = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            off = M @ Vector((math.cos(a) * r, math.sin(a) * r, 0.0))
            ring.append(bm.verts.new(base + off))
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    if cap:
        bm.faces.new(tuple(reversed(rings[0])))
        bm.faces.new(tuple(rings[1]))
    return rings[0] + rings[1]


def add_box(bm, center, size, rot=None):
    M = Matrix.Translation(Vector(center))
    if rot is not None:
        M = M @ Euler(rot, 'XYZ').to_matrix().to_4x4()
    M = M @ Matrix.Diagonal(Vector((size[0], size[1], size[2], 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=M)


def add_bar(bm, p1, p2, w, h):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    if d.length < 1e-6:
        return
    M = Matrix.Translation((p1 + p2) * 0.5) @ d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    M = M @ Matrix.Diagonal(Vector((w, h, d.length, 1.0)))
    bmesh.ops.create_cube(bm, size=1.0, matrix=M)


def add_sphere(bm, center, r, sub=2):
    M = Matrix.Translation(Vector(center))
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r, matrix=M)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=sub, diameter=r * 2.0, matrix=M)


def add_quad(bm, pts):
    vs = [bm.verts.new(Vector(p)) for p in pts]
    bm.faces.new(vs)
    return vs


def add_disc(bm, center, r, segs=48, axis='Y', thick=0.0, rz=None):
    """Диск/цилиндр с возможностью сжать по второй оси (овал)."""
    c = Vector(center)
    if axis == 'Y':
        a, b, n = Vector((r, 0, 0)), Vector((0, 0, r if rz is None else rz)), Vector((0, 1, 0))
    elif axis == 'Z':
        a, b, n = Vector((r, 0, 0)), Vector((0, rz if rz is not None else r, 0)), Vector((0, 0, 1))
    else:
        a, b, n = Vector((0, r, 0)), Vector((0, 0, rz if rz is not None else r)), Vector((1, 0, 0))
    lo, hi = c - n * (thick * 0.5), c + n * (thick * 0.5)
    ring_lo, ring_hi = [], []
    for i in range(segs):
        ang = 2.0 * math.pi * i / segs
        off = a * math.cos(ang) + b * math.sin(ang)
        ring_lo.append(bm.verts.new(lo + off))
        ring_hi.append(bm.verts.new(hi + off))
    if thick <= 0.0:
        bm.faces.new(ring_lo)
        return
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((ring_lo[i], ring_lo[j], ring_hi[j], ring_hi[i]))
    bm.faces.new(tuple(reversed(ring_lo)))
    bm.faces.new(tuple(ring_hi))


def add_prism_xz(bm, poly, y0, y1):
    """Плоский полигон в плоскости XZ, выдавленный по Y (буквы, таблички)."""
    front = [bm.verts.new(Vector((p[0], y0, p[1]))) for p in poly]
    back = [bm.verts.new(Vector((p[0], y1, p[1]))) for p in poly]
    n = len(poly)
    bm.faces.new(front)
    bm.faces.new(tuple(reversed(back)))
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((front[i], front[j], back[j], back[i]))
    return front, back


def obj_from_bm(name, bm, collection, mat=None, smooth=False, recalc=True):
    if recalc:
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    if mat is not None:
        me.materials.append(mat)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return ob


def make_curve(name, pts, bevel, collection, mat=None):
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = bevel
    cu.bevel_resolution = 3
    sp = cu.splines.new('POLY')
    sp.points.add(len(pts) - 1)
    for i, p in enumerate(pts):
        sp.points[i].co = (p[0], p[1], p[2], 1.0)
    ob = bpy.data.objects.new(name, cu)
    collection.objects.link(ob)
    if mat is not None:
        cu.materials.append(mat)
    return ob


def make_text(name, body, size, collection, mat=None, extrude=0.0):
    cu = bpy.data.curves.new(name, 'FONT')
    cu.body = body
    cu.size = size
    cu.extrude = extrude
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    ob = bpy.data.objects.new(name, cu)
    collection.objects.link(ob)
    if mat is not None:
        cu.materials.append(mat)
    return ob


def displace_noise(ob, strength=0.25, scale=1.0, name='T_Noise'):
    tex = bpy.data.textures.new(name, 'CLOUDS')
    tex.noise_scale = scale
    tex.noise_depth = 2
    mod = ob.modifiers.new('Displace', 'DISPLACE')
    mod.texture = tex
    mod.strength = strength
    mod.mid_level = 0.5
    return mod
