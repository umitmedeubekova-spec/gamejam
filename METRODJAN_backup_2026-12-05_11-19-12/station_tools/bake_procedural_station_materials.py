"""Bake the missing procedural finishes using the original Blender materials.

Run Blender in background mode with this script and pass the source station
directory and a staging directory after --. The two updated GLBs are staged
without rewriting collision, positions, normals, or topology.
"""
import json
from pathlib import Path
import struct
import sys
import zlib


STATIONS = {
    "bauyrjan": ("bauyrjan_station/metrojan_station.blend", {
        "M_Floor_Granite": (0.8, 0.8, "floor", 512, 0.22),
        "M_Column_Travertine": (1.25, 1.5, "wall", 256, 0.42),
        "M_Wall_Pearl": (1.0, 0.75, "wall", 256, 0.40),
        "M_Wall_BaseStone": (1.2, 0.6, "wall", 256, 0.44),
        "M_Bench_Wood": (0.6, 1.0, "floor", 256, 0.36),
    }),
    "qalqaman": ("qalqaman_station/qalqaman_station.blend", {
        "M_Floor_Granite": (1.2, 0.6, "floor", 512, 0.21),
        "M_Floor_Beige": (1.2, 0.6, "floor", 256, 0.24),
        "M_Floor_BlackGranite": (1.2, 0.6, "floor", 256, 0.20),
        "M_Stair_Granite": (1.0, 0.6, "floor", 256, 0.24),
        "M_Travertine": (1.1, 1.1, "wall", 256, 0.44),
        "M_Travertine_Recess": (1.1, 1.1, "wall", 256, 0.50),
        "M_Cream_Stone": (1.2, 1.0, "wall", 256, 0.43),
        "M_Cream_Panel": (1.2, 1.0, "wall", 256, 0.46),
        "M_Teal_Panel": (1.2, 1.2, "wall", 512, 0.38),
        "M_Marble_Cream": (1.6, 1.6, "wall", 256, 0.24),
        "M_Marble_Brown": (1.6, 1.6, "wall", 256, 0.24),
        "M_Perf_Ceiling": (0.60, 0.60, "floor", 256, 0.45),
    }),
}
CHUNK = struct.Struct("<I4s")


def bake(source, out, materials):
    import bpy
    import numpy as np

    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source)) as (available, target):
        target.materials = list(materials)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.cycles.samples = 4
    scene.render.bake.margin = 0
    scene.render.image_settings.file_format = "PNG"

    for name, spec in materials.items():
        width, height, plane_type, size, _ = spec
        material = bpy.data.materials[name]
        nodes = material.node_tree.nodes
        links = material.node_tree.links
        output = next(n for n in nodes if n.type == "OUTPUT_MATERIAL")
        source_bsdf = output.inputs["Surface"].links[0].from_node
        color = source_bsdf.inputs["Base Color"]
        emit = nodes.new("ShaderNodeEmission")
        if color.is_linked:
            links.new(color.links[0].from_socket, emit.inputs["Color"])
        else:
            emit.inputs["Color"].default_value = color.default_value
        links.new(emit.outputs[0], output.inputs["Surface"])

        points = [(0, 0, 0), (width, 0, 0), (width, height, 0), (0, height, 0)]
        if plane_type == "wall":
            points = [(x, 0, y) for x, y, _ in points]
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata(points, [], [(0, 1, 2, 3)])
        mesh.update()
        uv = mesh.uv_layers.new()
        for loop, coords in zip(uv.data, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            loop.uv = coords
        obj = bpy.data.objects.new(name, mesh)
        scene.collection.objects.link(obj)
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        mesh.materials.append(material)
        image = bpy.data.images.new(name, size, size, alpha=False, float_buffer=True)
        destination = nodes.new("ShaderNodeTexImage")
        destination.image = image
        nodes.active = destination
        bpy.ops.object.bake(type="EMIT")

        pixels = np.empty(size * size * 4, dtype=np.float32)
        image.pixels.foreach_get(pixels)
        pixels = pixels.reshape(size, size, 4)
        # The mirrored repeat has matching texels and gradients at tile seams.
        pair = np.concatenate((pixels, pixels[:, ::-1]), axis=1)
        tile = np.ascontiguousarray(np.concatenate((pair, pair[::-1]), axis=0))
        rgb = np.flip(tile[:, :, :3], axis=0).clip(0.0, 1.0)
        srgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
        pixels8 = np.rint(srgb * 255).astype(np.uint8)
        write_png(out / (name + ".png"), pixels8)
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.images.remove(image, do_unlink=True)
        print("BAKED", name, flush=True)


def write_png(path, rgb):
    height, width, _ = rgb.shape
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    rows = b"".join(b"\0" + row.tobytes() for row in rgb)
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows, 6)) + chunk(b"IEND", b""))


def read_glb(path):
    raw = path.read_bytes()
    size, kind = CHUNK.unpack_from(raw, 12)
    if raw[:4] != b"glTF" or kind != b"JSON":
        raise ValueError(f"Expected a GLB: {path}")
    model = json.loads(raw[20:20 + size])
    offset = 20 + size
    binary_size, binary_kind = CHUNK.unpack_from(raw, offset)
    if binary_kind != b"BIN\0":
        raise ValueError(f"Expected a BIN chunk: {path}")
    return model, bytearray(raw[offset + 8:offset + 8 + binary_size])


def write_glb(dest, model, binary):
    binary.extend(b"\0" * (-len(binary) % 4))
    model["buffers"][0]["byteLength"] = len(binary)
    meta = json.dumps(model, separators=(",", ":")).encode()
    meta += b" " * (-len(meta) % 4)
    dest.write_bytes(struct.pack("<4sII", b"glTF", 2, 28 + len(meta) + len(binary))
                     + CHUNK.pack(len(meta), b"JSON") + meta
                     + CHUNK.pack(len(binary), b"BIN\0") + binary)


def patch_glb(source, dest, tiles, materials):
    model, binary = read_glb(source)
    views = model["bufferViews"]
    accessors = model["accessors"]

    def append(blob, target=None):
        binary.extend(b"\0" * (-len(binary) % 4))
        view = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(blob)}
        if target is not None:
            view["target"] = target
        binary.extend(blob)
        views.append(view)
        return len(views) - 1

    def floats(index, item_size):
        accessor = accessors[index]
        view = views[accessor["bufferView"]]
        if accessor["componentType"] != 5126 or view["buffer"] != 0:
            raise ValueError("Expected unquantized float vertex attributes")
        item = struct.Struct("<" + "f" * item_size)
        offset = view.get("byteOffset", 0) + accessor.get("byteOffset", 0)
        stride = view.get("byteStride", item.size)
        return (item.unpack_from(binary, offset + i * stride) for i in range(accessor["count"]))

    textures = model.setdefault("textures", [])
    images = model.setdefault("images", [])
    samplers = model.setdefault("samplers", [])
    samplers.append({"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497})
    sampler = len(samplers) - 1
    baked = {}
    slots = {}
    for index, material in enumerate(model["materials"]):
        name = material.get("name", "").rsplit(".", 1)[0]
        if name not in materials:
            continue
        _, _, _, _, roughness = materials[name]
        pbr = material.setdefault("pbrMetallicRoughness", {})
        if "baseColorTexture" in pbr:
            continue
        if name not in baked:
            images.append({"name": name + "_baked", "mimeType": "image/png",
                           "bufferView": append((tiles / (name + ".png")).read_bytes())})
            textures.append({"source": len(images) - 1, "sampler": sampler})
            baked[name] = len(textures) - 1
        pbr["baseColorTexture"] = {"index": baked[name]}
        pbr["baseColorFactor"] = [1, 1, 1, 1]
        pbr["roughnessFactor"] = roughness
        slots[index] = materials[name]

    for mesh in model["meshes"]:
        for primitive in mesh["primitives"]:
            spec = slots.get(primitive.get("material"))
            if spec is None:
                continue
            width, height, _, _, _ = spec
            attrs = primitive["attributes"]
            xyz = floats(attrs["POSITION"], 3)
            normals = floats(attrs["NORMAL"], 3)
            uv = []
            for (x, y, z), (nx, ny, nz) in zip(xyz, normals):
                # glTF is Y-up. Projection uses metric space and the dominant
                # face normal, so the same finish works on floor and cladding.
                if abs(ny) >= max(abs(nx), abs(nz)):
                    pair = (x / (2 * width), z / (2 * height))
                elif abs(nx) > abs(nz):
                    pair = (-z / (2 * width), -y / (2 * height))
                else:
                    pair = (x / (2 * width), -y / (2 * height))
                uv.extend(pair)
            data = struct.pack("<" + "f" * len(uv), *uv)
            accessors.append({"bufferView": append(data, 34962), "componentType": 5126,
                              "count": len(uv) // 2, "type": "VEC2"})
            attrs["TEXCOORD_0"] = len(accessors) - 1
    write_glb(dest, model, binary)
    print("PATCHED", dest, len(slots), "materials", flush=True)


def repair_invalid_uv(source, dest):
    """Repair exported texture coordinate -1 on the identified station surfaces."""
    model, binary = read_glb(source)
    slots = set()
    for slot, material in enumerate(model["materials"]):
        pbr = material.get("pbrMetallicRoughness", {})
        for texture in (pbr.get("baseColorTexture"), pbr.get("metallicRoughnessTexture"),
                        material.get("normalTexture"), material.get("emissiveTexture"),
                        material.get("occlusionTexture")):
            if not texture:
                continue
            for ref in (texture, texture.get("extensions", {}).get("KHR_texture_transform", {})):
                if ref.get("texCoord") == -1:
                    ref["texCoord"] = 0
                    slots.add(slot)

    views = model["bufferViews"]
    accessors = model["accessors"]
    for mesh in model["meshes"]:
        for primitive in mesh["primitives"]:
            slot = primitive.get("material")
            attrs = primitive["attributes"]
            if slot not in slots or "TEXCOORD_0" in attrs:
                continue
            position = accessors[attrs["POSITION"]]
            view = views[position["bufferView"]]
            start = view.get("byteOffset", 0) + position.get("byteOffset", 0)
            stride = view.get("byteStride", 12)
            extents = [b - a for a, b in zip(position["min"], position["max"])]
            name = model["materials"][slot]["name"]
            uv = []
            for i in range(position["count"]):
                x, y, z = struct.unpack_from("<3f", binary, start + stride * i)
                if "LED_Board" in name:
                    uv.extend(((x - position["min"][0]) / extents[0],
                               (position["max"][1] - y) / extents[1]))
                elif "Shotcrete" in name:
                    u = x if extents[0] >= extents[2] else z
                    uv.extend((u / 1.5, -y / 1.5))
                else:
                    uv.extend((x, -y))
            data = struct.pack("<" + "f" * len(uv), *uv)
            binary.extend(b"\0" * (-len(binary) % 4))
            views.append({"buffer": 0, "byteOffset": len(binary),
                          "byteLength": len(data), "target": 34962})
            binary.extend(data)
            accessors.append({"bufferView": len(views) - 1, "componentType": 5126,
                              "count": position["count"], "type": "VEC2"})
            attrs["TEXCOORD_0"] = len(accessors) - 1
    write_glb(dest, model, binary)
    print("REPAIRED UV", dest, len(slots), "materials", flush=True)


def main():
    source_root, staging = map(Path, sys.argv[sys.argv.index("--") + 1:])
    project = Path(__file__).resolve().parents[1]
    for slug, (blend, materials) in STATIONS.items():
        out = staging / slug
        out.mkdir(parents=True, exist_ok=True)
        bake(source_root / blend, out, materials)
        patch_glb(project / "station_maps" / slug / (slug + ".glb"),
                  out / (slug + ".glb"), out, materials)
    for slug in ("moskva", "saryarqa"):
        out = staging / slug
        out.mkdir(parents=True, exist_ok=True)
        repair_invalid_uv(project / "station_maps" / slug / (slug + ".glb"), out / (slug + ".glb"))


if __name__ == "__main__":
    main()
