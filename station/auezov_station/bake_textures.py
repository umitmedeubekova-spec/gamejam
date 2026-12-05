# -*- coding: utf-8 -*-
"""Печём процедурный камень Ауэзова в тайловые картинки.

Мозаика, фриз, розетки, панно и орнамент пола у станции уже были картинками, а
три каменных материала - известняк стен, светлый камень и гранитный пол -
строились нодами Brick + Noise по UV. glTF таких шейдеров не знает, и эти три
материала уезжали в игру вообще без базового цвета (белые стены и пол).

Кладка тут не сплошная: у известняка и светлого камня перевязка со сдвигом на
полкирпича, у пола - плиты 1 x 1 м со сдвигом. Тайл каждого семейства кратен
размеру кирпича, поэтому рисунок стыкуется сам с собой.

Отдельная сложность: 52 меша (розетки, архивольты) несут и камень, и свою
картинку с UV 0..1. Поэтому камень берёт не общую UV, а отдельный слой
`UV_Stone` с проекцией по нормали грани в мировых координатах - мозаика и
розетки при этом сохраняют свою развёртку байт в байт.

Запуск:
    blender -b auezov_station.blend --python apply_baked_textures.py
"""

import os
import struct
import zlib

import bpy
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(HERE, "textures")
STONE_LAYER = "UV_Stone"

# семейство -> (файл, размер тайла в метрах)
STONE = {
    "M_WallLimestone": ("wall_limestone.png", (1.1, 1.12)),
    "M_StoneLight": ("stone_light.png", (1.0, 1.12)),
    "M_FloorGranite": ("floor_granite.png", (2.0, 2.0)),
}
PX = 1024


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


def grain(size_y, size_x, freq, seed, amount):
    rng = np.random.default_rng(seed)
    small = rng.random((freq, freq))
    iy = (np.arange(size_y) * freq // size_y) % freq
    ix = (np.arange(size_x) * freq // size_x) % freq
    noise = small[np.ix_(iy, ix)]
    return 1.0 + amount * (noise - 0.5) * 2.0


def _material(base):
    for mat in bpy.data.materials:
        if mat.name.split(".")[0] == base:
            return mat
    return None


def _first_node(mat, kind):
    if mat is None or not mat.use_nodes:
        return None
    return next((n for n in mat.node_tree.nodes if n.type == kind), None)


def stone_params(base):
    brick = _first_node(_material(base), "TEX_BRICK")
    if brick is None:
        return None
    ramp = _first_node(_material(base), "VALTORGB")
    speckle = 1.0
    if ramp is not None:
        stops = [e.color[:3] for e in ramp.color_ramp.elements]
        lights = sorted(stops, key=lambda c: sum(c))
        speckle = lights[0][0] if lights else 0.82
    return {
        "color1": tuple(brick.inputs["Color1"].default_value)[:3],
        "color2": tuple(brick.inputs["Color2"].default_value)[:3],
        "mortar": tuple(brick.inputs["Mortar"].default_value)[:3],
        "brick_w": float(brick.inputs["Brick Width"].default_value),
        "row_h": float(brick.inputs["Row Height"].default_value),
        "mortar_size": float(brick.inputs["Mortar Size"].default_value),
        "offset": float(brick.offset),
        "speckle_dark": float(speckle),
    }


def stone_image(params, tile, size=PX, seed=0):
    """Кладка с перевязкой: brick_w x row_h на тайле tile, шов mortar_size."""
    tw, th = tile
    bw = params["brick_w"]
    bh = params["row_h"]
    cols = max(1, int(round(tw / bw)))
    rows = max(1, int(round(th / bh)))
    size_x = size
    size_y = max(64, int(round(size * th / tw)))
    ppm_x = size_x / tw
    ppm_y = size_y / th
    yy, xx = np.mgrid[0:size_y, 0:size_x].astype(np.float64)
    x = xx / ppm_x
    y = yy / ppm_y
    row = np.floor(y / bh).astype(np.int64)
    shift = (row % max(1, int(round(1.0 / max(params["offset"], 1e-6))))) * params["offset"] * bw
    u = x + shift
    col = np.floor(u / bw).astype(np.int64)
    local_u = u - col * bw
    local_v = y - row * bh
    edge = np.minimum(local_u, local_v)
    joint = edge < params["mortar_size"]
    # тон кирпича слегка гуляет между цветами материала
    h = np.sin(col * 12.9898 + row * 78.233) * 43758.5453
    t = (h - np.floor(h)) * 0.35
    c1 = np.array(params["color1"])[None, None, :]
    c2 = np.array(params["color2"])[None, None, :]
    base = c1 * (1.0 - t[..., None]) + c2 * t[..., None]
    # спикулы камня: нода Noise * Ramp, смешанные с кладкой
    speckle = grain(size_y, size_x, 220, seed + 3, 0.10)
    tone = (1.0 - 0.55 * (1.0 - params["speckle_dark"])) * speckle
    base = base * tone[..., None]
    # фаска у шва вместо Bump
    lip = np.clip(1.0 - (edge - params["mortar_size"]) / 0.012, 0.0, 1.0)
    base = base * (1.0 - 0.18 * lip[..., None])
    mortar = np.array(params["mortar"])[None, None, :]
    return base * (1.0 - joint[..., None]) + mortar * joint[..., None]


def save_all_textures():
    os.makedirs(TEX_DIR, exist_ok=True)
    written = []
    for index, (base, (filename, tile)) in enumerate(STONE.items()):
        params = stone_params(base)
        if params is None:
            continue
        save_rgb(filename, stone_image(params, tile, seed=index * 13))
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
    for base, (filename, _tile) in STONE.items():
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
            uv.uv_map = STONE_LAYER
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


def _box_uv(me, tile, matrix, normal_matrix):
    """Слой UV_Stone: проекция по нормали грани в мировых координатах / тайл."""
    layer = me.uv_layers.get(STONE_LAYER)
    if layer is None:
        layer = me.uv_layers.new(name=STONE_LAYER)
    tw, th = tile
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
            layer.data[li].uv = (u / tw, v / th)


def assign_stone_uvs():
    spans = {base: tile for base, (_f, tile) in STONE.items()}
    seen = set()
    done = 0
    for ob in bpy.context.scene.objects:
        if ob.type != "MESH":
            continue
        me = ob.data
        if me.name in seen:
            continue
        family = None
        for mat in me.materials:
            if mat is not None and mat.name.split(".")[0] in spans:
                family = mat.name.split(".")[0]
                break
        if family is None:
            continue
        seen.add(me.name)
        # разные каменные семейства на одном меше не встречаются (проверено),
        # поэтому одного слоя и одного тайла на меш достаточно
        _box_uv(me, spans[family], ob.matrix_world, ob.matrix_world.to_3x3())
        done += 1
    print("[BAKE] stone uvs projected:", done)
