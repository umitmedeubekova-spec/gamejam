# -*- coding: utf-8 -*-
"""Печём процедурные материалы Алатау в тайловые картинки.

Белый и зелёный мрамор, гранитный пол и керамические плитки собирались нодами
Wave/Noise/Brick по **объектным** координатам с нодой Mapping. glTF не умеет ни
того, ни другого: семь материалов уезжали в игру без базового цвета (белые
стены, пол и плитки), а UV в сцене почти нет - только у двух мешей из 459.

Здесь те же цвета превращаются в PNG с периодом 1.2 м, а UV раздаются плоской
проекцией по нормали грани в мировых координатах, делённой на этот период.
Один период на все семейства - значит меш с двумя материалами (мрамор + плитка)
не требует двух UV-слоёв.

Экран тактильной жёлтой полосы не печём: у неё базовый цвет задан константой,
в glTF он уезжает нормально, а точки работали только на bump.

Запуск:
    blender -b alatau_station.blend --python apply_baked_textures.py
"""

import math
import os
import struct
import zlib

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")

SPAN = 1.2   # метров на один повтор картинки
PX = 1024

BAKED = {
    "M_Marble_Light": "marble_light.png",
    "M_Marble_Green": "marble_green.png",
    "M_Floor_Granite": "floor_granite.png",
    "M_Tile_Light_V": "tile_light.png",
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
    return arr


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def value_noise(size, freq, rng):
    """Периодический по тайлу шум: решётка freq x freq замыкается сама на себя."""
    grid = rng.random((freq, freq))
    pos = np.linspace(0.0, freq, size, endpoint=False)
    i0 = np.floor(pos).astype(int) % freq
    i1 = (i0 + 1) % freq
    t = pos - np.floor(pos)
    t = t * t * (3.0 - 2.0 * t)
    tx = t[None, :]
    ty = t[:, None]
    # rows: i0/i1 по Y, столбцы: i0/i1 по X (билинейно)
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


# ---------------------------------------------------------------------------
#  параметры берём из нод материала
# ---------------------------------------------------------------------------

def _material(base):
    for mat in bpy.data.materials:
        if mat.name.split(".")[0] == base:
            return mat
    return None


def _first_node(mat, kind):
    if mat is None or not mat.use_nodes:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == kind), None)


def _ramp_colors(base):
    ramp = _first_node(_material(base), "VALTORGB")
    if ramp is None:
        return None
    stops = sorted(ramp.color_ramp.elements, key=lambda e: e.position)
    return [tuple(e.color)[:3] for e in stops]


def _luminance(color):
    return 0.2126 * color[0] + 0.7152 * color[1] + 0.0722 * color[2]


def _light_dark(colors):
    """Самый светлый и самый тёмный стоп рампы: у светлого мрамора их три
    (белый - прожилка - белый), и брать первый/последний нельзя."""
    ordered = sorted(colors, key=_luminance)
    return ordered[-1], ordered[0]


def _brick_params(base):
    brick = _first_node(_material(base), "TEX_BRICK")
    if brick is None:
        return None
    return {
        "color1": tuple(brick.inputs["Color1"].default_value)[:3],
        "color2": tuple(brick.inputs["Color2"].default_value)[:3],
        "mortar": tuple(brick.inputs["Mortar"].default_value)[:3],
        "joint": float(brick.inputs["Mortar Size"].default_value),
        "width": float(brick.inputs["Brick Width"].default_value),
        "height": float(brick.inputs["Row Height"].default_value),
    }


# ---------------------------------------------------------------------------
#  картинки
# ---------------------------------------------------------------------------

def marble_green_image(dark_color, light_color, size=PX, seed=5):
    """Тёмно-зелёный мрамор: мелкая мраморная рябь между двумя тонами."""
    rng = np.random.default_rng(seed)
    coarse = fbm(size, rng, 9, 5)
    fine = fbm(size, rng, 26, 3)
    t = smoothstep(0.40, 0.66, 0.72 * coarse + 0.28 * fine)
    dark = np.array(dark_color)[None, None, :]
    light = np.array(light_color)[None, None, :]
    img = dark * (1.0 - t[..., None]) + light * t[..., None]
    img = img * (0.94 + 0.12 * fine[..., None])
    return img


def marble_light_image(light_color, vein_color, size=PX, seed=11):
    """Белый мрамор с серыми прожилками: полосы с шумовым смещением фазы."""
    rng = np.random.default_rng(seed)
    axis = np.arange(size) / size
    X, Y = np.meshgrid(axis, axis)
    wobble = fbm(size, rng, 5, 5)
    grain = fbm(size, rng, 24, 4)
    phase = 2.0 * math.pi * 2.0 * X + 6.5 * wobble
    band = np.sin(phase) * 0.5 + 0.5
    vein = smoothstep(0.34, 0.58, band) * (1.0 - smoothstep(0.62, 0.88, band))
    vein = vein * (0.75 + 0.25 * grain)
    white = np.array(light_color)[None, None, :]
    grey = np.array(vein_color)[None, None, :]
    img = white * (1.0 - vein[..., None] * 0.9) + grey * (vein[..., None] * 0.9)
    img = img * (0.975 + 0.05 * grain[..., None])
    return img


def slab_image(params, size=PX, seed=3):
    """Гранитный пол: плиты 0.6 x 0.6 в пределах тайла 1.2 м, шов, крошка."""
    cols = max(2, int(round(SPAN / params["width"])))
    rows = max(2, int(round(SPAN / params["height"])))
    joint = params["joint"]
    ppm = size / SPAN
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    cw = SPAN / cols
    ch = SPAN / rows
    du = np.mod(xx / ppm, cw)
    du = np.minimum(du, cw - du)
    dv = np.mod(yy / ppm, ch)
    dv = np.minimum(dv, ch - dv)
    half = joint * 0.5
    body = (np.minimum(du, dv) >= half).astype(np.float64)
    index = (np.floor(yy / ppm / ch).astype(int) * cols
             + np.floor(xx / ppm / cw).astype(int)) % 2
    c1 = np.array(params["color1"])[None, None, :]
    c2 = np.array(params["color2"])[None, None, :]
    base = np.where(index[..., None] == 0, c1, c2)
    rng = np.random.default_rng(seed)
    speckle = 0.92 + 0.16 * value_noise(size, 210, rng)[..., None]
    base = base * speckle
    mortar = np.array(params["mortar"])[None, None, :]
    return base * body[..., None] + mortar * (1.0 - body[..., None])


def tile_image(params, size=PX, seed=7):
    """Керамика 0.15 x 0.3: светлая глазурь, тонкий шов, лёгкая фаска."""
    cols = max(1, int(round(SPAN / params["width"])))
    rows = max(1, int(round(SPAN / params["height"])))
    joint = params["joint"]
    ppm = size / SPAN
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    cw = SPAN / cols
    ch = SPAN / rows
    du = np.mod(xx / ppm, cw)
    du = np.minimum(du, cw - du)
    dv = np.mod(yy / ppm, ch)
    dv = np.minimum(dv, ch - dv)
    edge = np.minimum(du, dv)
    half = joint * 0.5
    body = (edge >= half).astype(np.float64)
    lip = np.clip(1.0 - (edge - half) / 0.012, 0.0, 1.0)
    shade = 1.0 - lip * 0.10
    rng = np.random.default_rng(seed)
    jitter = 0.985 + 0.03 * value_noise(size, 6, rng)
    index = (np.floor(yy / ppm / ch).astype(int) + np.floor(xx / ppm / cw).astype(int)) % 2
    c1 = np.array(params["color1"])[None, None, :]
    c2 = np.array(params["color2"])[None, None, :]
    base = np.where(index[..., None] == 0, c1, c2)
    base = base * shade[..., None] * jitter[..., None]
    mortar = np.array(params["mortar"])[None, None, :]
    return base * body[..., None] + mortar * (1.0 - body[..., None])


def save_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    written = []
    colors = _ramp_colors("M_Marble_Light")
    if colors:
        light, vein = _light_dark(colors)
        save_rgb(BAKED["M_Marble_Light"], marble_light_image(light, vein))
        written.append(BAKED["M_Marble_Light"])
    colors = _ramp_colors("M_Marble_Green")
    if colors:
        light, dark = _light_dark(colors)
        save_rgb(BAKED["M_Marble_Green"], marble_green_image(dark, light))
        written.append(BAKED["M_Marble_Green"])
    params = _brick_params("M_Floor_Granite")
    if params:
        save_rgb(BAKED["M_Floor_Granite"], slab_image(params))
        written.append(BAKED["M_Floor_Granite"])
    params = _brick_params("M_Tile_Light_V")
    if params:
        save_rgb(BAKED["M_Tile_Light_V"], tile_image(params))
        written.append(BAKED["M_Tile_Light_V"])
    print("[BAKE] images written:", ", ".join(written))
    return written


# ---------------------------------------------------------------------------
#  материалы и UV
# ---------------------------------------------------------------------------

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
    for base, filename in BAKED.items():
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
            bsdf.location = (220, 0)
            tex = tree.nodes.new("ShaderNodeTexImage")
            tex.image = img
            tex.extension = "REPEAT"
            tex.interpolation = "Linear"
            tex.location = (-220, 0)
            for name, value in keep.items():
                if name in bsdf.inputs:
                    bsdf.inputs[name].default_value = value
            tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
            tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
            total += 1
    print("[BAKE] materials rewired:", total)


def _box_uv(ob, span):
    """Плоская проекция по нормали грани в мировых координатах / span."""
    me = ob.data
    layer = me.uv_layers.get("UVMap")
    if layer is None:
        layer = me.uv_layers.new(name="UVMap")
    matrix = ob.matrix_world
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


def assign_baked_uvs():
    seen = set()
    done = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        if me.name in seen:
            continue
        names = {m.name.split(".")[0] for m in me.materials if m is not None}
        if not (names & set(BAKED)):
            continue
        seen.add(me.name)
        _box_uv(ob, SPAN)
        me["baked_span"] = SPAN
        done += 1
    print("[BAKE] uv projected:", done)
