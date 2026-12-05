# -*- coding: utf-8 -*-
"""Печём процедурные материалы Байконыра в тайловые картинки.

Панно, облицовка проходов, своды и пол собирались нодами Brick/Checker/Noise.
glTF таких шейдеров не переносит, поэтому 20 материалов уезжали в игру без
базового цвета - белые панно, стены и своды. Здесь те же цвета и тот же шаг
швов превращаются в PNG, а существующая метрическая UV (плоская проекция в
метрах) просто делится на размер тайла.

Тайл у всех семейств один - 1.5 м, поэтому делить UV можно один раз на меш,
даже если он использует два разных семейства (своды: облицовка + потолок).
Сетка швов внутри тайла подобрана так, чтобы размер плитки остался близким к
исходному: 0.75 для синих панно (было 0.75/0.9), 0.75 x 1.5 для стен (было
0.6 x 1.2), 0.5 x 1.5 для сводов (было 0.45 x 1.8/1.2).

Экран видео-стены - отдельный случай: его UV идут в мировых координатах, они
нормализуются на габарит стены, а картинка одна на всю стену 5.0 x 2.8 м.

Запуск:
    blender -b baiqonyr_station.blend --python apply_baked_textures.py
"""

import os
import struct
import zlib

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")

TILE = 1.5            # метров на один повтор картинки
PX = 1024             # сторона тайла, пикселей
LED_PX = (1024, 576)  # пропорции видео-стены 5.0 x 2.8 м

# семейство -> (файл, колонок в тайле, рядов в тайле, сила рельефа)
PANELS = {
    "Blue_Panel": ("blue_panel.png", 2, 2, 0.10),
    "Blue_Panel_Arch": ("blue_arch.png", 2, 2, 0.0),
    "Passage_Lining": ("passage_lining.png", 2, 2, 0.0),
    "White_Vault": ("white_vault.png", 3, 1, 0.25),
    "White_Wall": ("white_wall.png", 2, 1, 0.25),
    "White_Ceiling_Track": ("ceiling_track.png", 3, 1, 0.0),
}
FLOOR_NAME = "floor_granite.png"
LED_NAME = "videowall.png"
BAKED_FAMILIES = tuple(PANELS) + ("Floor_Granite", "VideoWall_LED")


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


def srgb(linear):
    """Линейный цвет нод -> 0..1 sRGB, в котором хранится альбедо PNG."""
    c = np.clip(np.asarray(linear, dtype=np.float64), 0.0, 1.0)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1.0 / 2.4) - 0.055)


def save_rgb(filename, rgb_linear):
    arr = np.clip(srgb(rgb_linear) * 255.0 + 0.5, 0, 255).astype(np.uint8)
    write_png(os.path.join(TEX_DIR, filename), np.flipud(arr))
    return arr


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / max(edge1 - edge0, 1e-9), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def grain(size, freq, seed, amount):
    """Мелкое зерно для камня и глазури, среднее 1.0."""
    rng = np.random.default_rng(seed)
    small = rng.random((freq, freq))
    idx = (np.arange(size) * freq // size) % freq
    noise = small[np.ix_(idx, idx)]
    return 1.0 + amount * (noise - 0.5) * 2.0


# ---------------------------------------------------------------------------
#  параметры берём из самих нод, чтобы печка не расходилась с материалом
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


def _brick_params(base):
    br = _first_node(_material(base), "TEX_BRICK")
    if br is None:
        return None
    return {
        "color": tuple(br.inputs["Color1"].default_value)[:3],
        "mortar": tuple(br.inputs["Mortar"].default_value)[:3],
        "joint": float(br.inputs["Mortar Size"].default_value),
    }


def _checker_params():
    ck = _first_node(_material("Floor_Granite"), "TEX_CHECKER")
    if ck is None:
        return None
    return {
        "color1": tuple(ck.inputs["Color1"].default_value)[:3],
        "color2": tuple(ck.inputs["Color2"].default_value)[:3],
    }


def _led_params():
    ramp = _first_node(_material("VideoWall_LED"), "VALTORGB")
    if ramp is None:
        return None
    return {
        "light": tuple(ramp.color_ramp.elements[0].color)[:3],
        "dark": tuple(ramp.color_ramp.elements[1].color)[:3],
    }


# ---------------------------------------------------------------------------
#  картинки
# ---------------------------------------------------------------------------

def panel_image(color, mortar, joint, cols, rows, bevel, size=PX, seed=0):
    """Один тайл TILE x TILE: cols x rows плиток, шов joint метров."""
    ppm = size / TILE
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    cell_w = TILE / cols
    cell_h = TILE / rows
    du = np.mod(xx / ppm, cell_w)
    du = np.minimum(du, cell_w - du)
    dv = np.mod(yy / ppm, cell_h)
    dv = np.minimum(dv, cell_h - dv)
    half = joint * 0.5
    edge = np.minimum(du, dv)
    body = (edge >= half).astype(np.float64)
    # мягкая фаска по краю плитки - заменяет Bump из исходного материала
    lip = bevel * np.clip(1.0 - (edge - half) / 0.02, 0.0, 1.0)
    shade = 1.0 - lip * 0.22
    base = np.array(color)[None, None, :] * shade[..., None]
    base *= grain(size, 48, seed + 1, 0.02)[..., None]
    mortar_rgb = np.array(mortar)[None, None, :] * grain(size, 8, seed + 2, 0.06)[..., None]
    return base * body[..., None] + mortar_rgb * (1.0 - body[..., None])


def floor_image(color1, color2, size=PX):
    """Диагональная шахматка 0.53 м + гранитная крошка, тайл TILE x TILE."""
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float64)
    u = xx / size
    v = yy / size
    a = 2.0 * (u + v)
    b = 2.0 * (v - u)
    cell = (np.floor(a) + np.floor(b)).astype(np.int64) % 2
    c1 = np.array(color1)[None, None, :]
    c2 = np.array(color2)[None, None, :]
    base = np.where(cell[..., None] == 0, c1, c2)
    fa = np.mod(a, 1.0)
    fb = np.mod(b, 1.0)
    joint = (np.minimum(fa, 1.0 - fa) < 0.022) | (np.minimum(fb, 1.0 - fb) < 0.022)
    base = base * (1.0 - joint[..., None] * 0.45)
    base *= grain(size, 260, 7, 0.10)[..., None]
    base *= grain(size, 40, 9, 0.05)[..., None]
    return base


def led_image(light, dark, width=LED_PX[0], height=LED_PX[1]):
    """Мягкий сферический градиент видео-стены + строчная сетка LED."""
    yy, xx = np.mgrid[0:height, 0:width].astype(np.float64)
    u = xx / width - 0.5
    v = yy / height - 0.5
    r = np.sqrt((u * 1.75) ** 2 + (v * 1.1) ** 2)
    g = np.clip(1.0 - r, 0.0, 1.0)
    t = smoothstep(0.05, 0.75, g)
    l = np.array(light)[None, None, :]
    d = np.array(dark)[None, None, :]
    img = l * (1.0 - t[..., None]) + d * t[..., None]
    lines = np.where((yy % 3).astype(np.int64) == 0, 0.94, 1.0)
    return img * lines[..., None]


def save_all_textures():
    """Все восемь картинок в textures/. Цвета - из текущих материалов."""
    os.makedirs(TEX_DIR, exist_ok=True)
    written = []
    for index, (base, (filename, cols, rows, bevel)) in enumerate(PANELS.items()):
        params = _brick_params(base)
        if params is None:
            continue
        img = panel_image(params["color"], params["mortar"], params["joint"],
                          cols, rows, bevel, seed=index * 17)
        save_rgb(filename, img)
        written.append(filename)
    params = _checker_params()
    if params is not None:
        save_rgb(FLOOR_NAME, floor_image(params["color1"], params["color2"]))
        written.append(FLOOR_NAME)
    params = _led_params()
    if params is not None:
        save_rgb(LED_NAME, led_image(params["light"], params["dark"]))
        written.append(LED_NAME)
    print("[BAKE] images written:", ", ".join(written))
    return written


# ---------------------------------------------------------------------------
#  материалы и UV
# ---------------------------------------------------------------------------

def _bsdf_settings(mat):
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


def _rewire(base, filename, emissive=False):
    path = os.path.join(TEX_DIR, filename)
    if not os.path.exists(path):
        print("[BAKE] missing", path)
        return 0
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = "sRGB"
    count = 0
    for mat in bpy.data.materials:
        if mat.name.split(".")[0] != base:
            continue
        keep = _bsdf_settings(mat)
        mat.use_nodes = True
        nt = mat.node_tree
        for node in list(nt.nodes):
            nt.nodes.remove(node)
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        out.location = (520, 0)
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        bsdf.location = (220, 0)
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.extension = "REPEAT"
        tex.interpolation = "Linear"
        tex.location = (-200, 0)
        for name, value in keep.items():
            if name in bsdf.inputs:
                bsdf.inputs[name].default_value = value
        nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        if emissive:
            nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
        nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
        count += 1
    return count


def apply_baked_textures():
    """Все варианты семейства - на испечённую картинку."""
    total = 0
    for base, (filename, _cols, _rows, _bevel) in PANELS.items():
        total += _rewire(base, filename)
    total += _rewire("Floor_Granite", FLOOR_NAME)
    total += _rewire("VideoWall_LED", LED_NAME, emissive=True)
    print("[BAKE] materials rewired:", total)


def _planar_uv(me):
    """Плоская проекция в метрах по доминирующей оси, если UV нет совсем."""
    layer = me.uv_layers.new(name="UVMap")
    normals = [0.0, 0.0, 0.0]
    for poly in me.polygons:
        for axis in range(3):
            normals[axis] += abs(poly.normal[axis]) * poly.area
    axis = normals.index(max(normals))
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if axis == 0:
                uv = (co.y, co.z)
            elif axis == 1:
                uv = (co.x, co.z)
            else:
                uv = (co.x, co.y)
            layer.data[li].uv = uv


def rescale_uvs():
    """UV в метрах -> в тайлах по TILE; для меша считается один раз."""
    seen = set()
    scaled = 0
    families = set(PANELS) | {"Floor_Granite"}
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        if me.name in seen:
            continue
        names = {m.name.split(".")[0] for m in me.materials if m is not None}
        if not (names & families):
            continue
        seen.add(me.name)
        if "baked_tile" in me:
            continue
        if not me.uv_layers or len(me.uv_layers[0].data) != len(me.loops):
            if me.uv_layers:
                me.uv_layers.remove(me.uv_layers[0])
            _planar_uv(me)
        layer = me.uv_layers[0]
        for item in layer.data:
            item.uv = (item.uv[0] / TILE, item.uv[1] / TILE)
        me["baked_tile"] = TILE
        scaled += 1
    print("[BAKE] uv scaled:", scaled)


def normalise_led_uvs():
    """Экран видео-стены: мировые UV -> 0..1 на габарит стены."""
    meshes = []
    u0 = v0 = 1e9
    u1 = v1 = -1e9
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        if not any(m is not None and m.name.split(".")[0] == "VideoWall_LED"
                   for m in ob.data.materials):
            continue
        me = ob.data
        if "baked_led" in me:
            continue
        layer = me.uv_layers[0] if me.uv_layers else None
        if layer is None or len(layer.data) != len(me.loops):
            continue
        meshes.append(me)
        for item in layer.data:
            u0 = min(u0, item.uv[0])
            u1 = max(u1, item.uv[0])
            v0 = min(v0, item.uv[1])
            v1 = max(v1, item.uv[1])
    if not meshes:
        return
    du = max(u1 - u0, 1e-6)
    dv = max(v1 - v0, 1e-6)
    for me in meshes:
        for item in me.uv_layers[0].data:
            item.uv = ((item.uv[0] - u0) / du, (item.uv[1] - v0) / dv)
        me["baked_led"] = 1.0
    print("[BAKE] led uv normalised on %d meshes" % len(meshes))
