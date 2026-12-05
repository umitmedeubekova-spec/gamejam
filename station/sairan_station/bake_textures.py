# -*- coding: utf-8 -*-
"""Печём процедурные «каменные» материалы Сайрана в тайловые картинки.

Девять материалов станции - бетон путей и перекрытий, полы (бежевый, чёрный,
кремовый, терракотовый, серые полосы), тактильная жёлтая линия и балка
потолка - собирались как `Noise -> Ramp -> Base Color`. glTF такой шейдер не
переносит, и они уезжали в игру вообще без цвета: пол и бетон были белыми.
Шум там задан в Generated-координатах, то есть масштаб зависел от габарита
объекта; здесь он становится метрическим: тайл 2 м, зерно в сантиметрах.

Отдельно чистится мусор экспорта: `TEX_dark_brown` был размножен на 20 копий,
`TEX_wall_cream` - на 8, `TEX_floor_cream` - на 3, все байт в байт одинаковые,
и каждая уезжала в GLB своим изображением. Скрипт сводит копии к одной.

Запуск:
    blender -b sairan_station.blend --python apply_baked_textures.py
"""

import hashlib
import os
import struct
import zlib

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")

SPAN = 2.0        # метров на один повтор картинки
PX = 512
UV_LAYER = "UV_Mottle"

# семейство -> имя файла
MOTTLE = {
    "M_Ceiling_Beam_Cream": "beam_cream.png",
    "M_Concrete_Dark": "concrete_dark.png",
    "M_Concrete_Trackbed": "concrete_trackbed.png",
    "M_Floor_Beige": "floor_beige.png",
    "M_Floor_Black": "floor_black.png",
    "M_Floor_Cream_Plain": "floor_cream_plain.png",
    "M_Floor_GreyStrip": "floor_grey_strip.png",
    "M_Floor_Terracotta": "floor_terracotta.png",
    "M_Tactile_Yellow": "tactile_yellow.png",
}


def write_png(path, arr):
    """arr: uint8 (h, w, 3)."""
    h, w, _ = arr.shape
    raw = b"".join(b"\x00" + arr[y].tobytes() for y in range(h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 6))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def to_srgb(linear):
    c = np.clip(np.asarray(linear, dtype=np.float64), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1.0 / 2.4) - 0.055)


def save_rgb(filename, rgb_linear):
    arr = np.clip(to_srgb(np.flipud(rgb_linear)) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    write_png(os.path.join(TEX_DIR, filename), arr)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def value_noise(size, freq, rng):
    """Периодический по тайлу шум."""
    grid = rng.random((freq, freq))
    pos = np.linspace(0.0, freq, size, endpoint=False)
    i0 = np.floor(pos).astype(int) % freq
    i1 = (i0 + 1) % freq
    t = pos - np.floor(pos)
    t = t * t * (3.0 - 2.0 * t)
    tx = t[None, :]
    ty = t[:, None]
    top = grid[np.ix_(i0, i0)] * (1.0 - tx) + grid[np.ix_(i0, i1)] * tx
    bottom = grid[np.ix_(i1, i0)] * (1.0 - tx) + grid[np.ix_(i1, i1)] * tx
    return top * (1.0 - ty) + bottom * ty


def fbm(size, rng, base_freq, octaves):
    total = np.zeros((size, size), dtype=np.float64)
    amplitude = 1.0
    weight = 0.0
    freq = base_freq
    for _ in range(octaves):
        total += value_noise(size, freq, rng) * amplitude
        weight += amplitude
        amplitude *= 0.5
        freq *= 2
    return total / weight


def _material(base):
    for mat in bpy.data.materials:
        if mat.name.split(".")[0] == base:
            return mat
    return None


def _first_node(mat, kind):
    if mat is None or not mat.use_nodes:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == kind), None)


def mottle_params(base):
    """Тёмный и светлый стоп рампы плюс исходный масштаб шума."""
    mat = _material(base)
    ramp = _first_node(mat, "VALTORGB")
    noise = _first_node(mat, "TEX_NOISE")
    if ramp is None:
        return None
    stops = sorted(ramp.color_ramp.elements, key=lambda e: e.position)
    colors = [tuple(e.color)[:3] for e in stops]
    return {
        "dark": colors[0],
        "light": colors[-1],
        "scale": float(noise.inputs["Scale"].default_value) if noise is not None else 8.0,
    }


def mottle_image(params, size=PX, seed=0):
    """Пятнистый камень: два стопа рампы, смешанные шумом двух порядков."""
    freq = int(max(4, min(26, round(params["scale"] * 0.7))))
    rng = np.random.default_rng(seed)
    coarse = fbm(size, rng, freq, 4)
    fine = fbm(size, rng, max(freq * 4, 32), 3)
    mix = 0.72 * coarse + 0.28 * fine
    t = smoothstep(0.34, 0.72, mix)
    dark = np.array(params["dark"])[None, None, :]
    light = np.array(params["light"])[None, None, :]
    img = dark * (1.0 - t[..., None]) + light * t[..., None]
    grain = 0.985 + 0.03 * (fine[..., None] - 0.5)
    return img * grain


def save_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    written = []
    for index, (base, filename) in enumerate(MOTTLE.items()):
        params = mottle_params(base)
        if params is None:
            continue
        save_rgb(filename, mottle_image(params, seed=index * 7 + 3))
        written.append(filename)
    print("[BAKE] images written:", ", ".join(written))
    return written


def _shader_values(mat):
    bsdf = _first_node(mat, "BSDF_PRINCIPLED")
    if bsdf is None:
        return {}
    keep = {}
    for name in ("Roughness", "Metallic", "Coat Weight", "Coat Roughness",
                 "Emission Strength", "Emission Color", "Alpha", "IOR"):
        if name in bsdf.inputs:
            value = bsdf.inputs[name].default_value
            keep[name] = tuple(value) if hasattr(value, "__len__") else float(value)
    return keep


def apply_baked_textures():
    total = 0
    for base, filename in MOTTLE.items():
        path = os.path.join(TEX_DIR, filename)
        if not os.path.exists(path):
            print("[BAKE] missing", path)
            continue
        img = bpy.data.images.load(path, check_existing=True)
        img.colorspace_settings.name = "sRGB"
        for mat in bpy.data.materials:
            if mat.name.split(".")[0] != base:
                continue
            keep = _shader_values(mat)
            mat.use_nodes = True
            tree = mat.node_tree
            for node in list(tree.nodes):
                tree.nodes.remove(node)
            out = tree.nodes.new("ShaderNodeOutputMaterial")
            out.location = (520, 0)
            bsdf = tree.nodes.new("ShaderNodeBsdfPrincipled")
            bsdf.location = (240, 0)
            uv = tree.nodes.new("ShaderNodeUVMap")
            uv.uv_map = UV_LAYER
            uv.location = (-540, 0)
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.extension = "REPEAT"
            tex.interpolation = "Linear"
            tex.location = (-260, 0)
            for name, value in keep.items():
                if name in bsdf.inputs:
                    bsdf.inputs[name].default_value = value
            tree.links.new(uv.outputs["UV"], tex.inputs["Vector"])
            tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            total += 1
    print("[BAKE] materials rewired:", total)


def _box_uv(me, span, matrix, normal_matrix):
    layer = me.uv_layers.get(UV_LAYER)
    if layer is None:
        layer = me.uv_layers.new(name=UV_LAYER)
    for poly in me.polygons:
        normal = normal_matrix @ poly.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        for li in poly.loop_indices:
            co = matrix @ me.vertices[me.loops[li].vertex_index].co
            if axis == 0:
                u, v = co.y, co.z
            elif axis == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            layer.data[li].uv = (u / span, v / span)


def assign_mottle_uvs():
    seen = set()
    done = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        if me.name in seen:
            continue
        names = {m.name.split(".")[0] for m in me.materials if m is not None}
        if not (names & set(MOTTLE)):
            continue
        seen.add(me.name)
        _box_uv(me, SPAN, ob.matrix_world, ob.matrix_world.to_3x3())
        me["baked_span"] = SPAN
        done += 1
    print("[BAKE] mottle uvs projected:", done)


## Часть мешей с уже готовыми картинками осталась без UV (в сборке им не
## передали uv_span), поэтому в игре они брали пиксель из угла картинки и
## читались плоским цветом. Раздаём им ту же проекцию, что и у соседей:
## те же span'ы, что сборка использует для этих материалов.
TEXTURED_SPANS = {
    "M_Ceiling_Cream": 1.2,
    "M_Granite_Black": 2.4,
    "M_Granite_DarkBrown": 2.4,
    "M_Granite_DarkBrown_Matte": 2.4,
    "M_Granite_Terracotta": 2.4,
}
# экран LED - одна картинка на грань, а не тайл
SCREEN_FAMILIES = {"M_LED_Board"}


def _screen_uv(ob):
    me = ob.data
    layer = me.uv_layers.get("UVMap") or me.uv_layers.new(name="UVMap")
    matrix = ob.matrix_world
    corners = [matrix @ v.co for v in me.vertices]
    if not corners:
        return
    lo = [min(co[i] for co in corners) for i in range(3)]
    hi = [max(co[i] for co in corners) for i in range(3)]
    normal_matrix = matrix.to_3x3()
    for poly in me.polygons:
        normal = normal_matrix @ poly.normal
        axis = max(range(3), key=lambda i: abs(normal[i]))
        if axis == 2:
            u_axis, v_axis = 0, 1
        elif axis == 0:
            u_axis, v_axis = 1, 2
        else:
            u_axis, v_axis = 0, 2
        du = max(hi[u_axis] - lo[u_axis], 1e-6)
        dv = max(hi[v_axis] - lo[v_axis], 1e-6)
        for li in poly.loop_indices:
            co = matrix @ me.vertices[me.loops[li].vertex_index].co
            layer.data[li].uv = ((co[u_axis] - lo[u_axis]) / du,
                                 (co[v_axis] - lo[v_axis]) / dv)


def assign_textured_uvs():
    """UV для мешей с картинками, у которых её не было совсем."""
    seen = set()
    projected = 0
    screens = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        if me.name in seen:
            continue
        if me.uv_layers and len(me.uv_layers[0].data) == len(me.loops):
            continue
        names = {m.name.split(".")[0] for m in me.materials if m is not None}
        if names & SCREEN_FAMILIES:
            seen.add(me.name)
            _screen_uv(ob)
            screens += 1
            continue
        span = next((TEXTURED_SPANS[n] for n in names if n in TEXTURED_SPANS), None)
        if span is None:
            continue
        seen.add(me.name)
        matrix = ob.matrix_world
        layer = me.uv_layers.new(name="UVMap")
        normal_matrix = matrix.to_3x3()
        for poly in me.polygons:
            normal = normal_matrix @ poly.normal
            axis = max(range(3), key=lambda i: abs(normal[i]))
            for li in poly.loop_indices:
                co = matrix @ me.vertices[me.loops[li].vertex_index].co
                if axis == 0:
                    u, v = co.y, co.z
                elif axis == 1:
                    u, v = co.x, co.z
                else:
                    u, v = co.x, co.y
                layer.data[li].uv = (u / span, v / span)
        projected += 1
    print("[BAKE] missing UVs filled: %d tiled, %d screens" % (projected, screens))


def dedupe_images():
    """Байт-в-байт одинаковые картинки -> одна; остальные копии удаляются."""
    canonical = {}
    removed = 0
    freed = 0
    for img in list(bpy.data.images):
        if img.packed_file is None:
            continue
        digest = hashlib.sha1(bytes(img.packed_file.data)).hexdigest()
        if digest in canonical:
            freed += len(img.packed_file.data)
            img.user_remap(canonical[digest])
            bpy.data.images.remove(img)
            removed += 1
        else:
            canonical[digest] = img
    print("[BAKE] duplicate images removed: %d (%.1f MB)" % (removed, freed / 1e6))
    return removed
