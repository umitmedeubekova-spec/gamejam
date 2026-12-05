#!/usr/bin/env python3
"""Build and export the editable Blender map sources.

Run with Blender (not system Python):

    blender -b --factory-startup --python maps/map_tools.py -- build both
    blender -b --factory-startup --python maps/map_tools.py -- export both

`build` imports the baked/generated GLB sources, tidies them into collections,
unpacks textures, adds a viewing camera and saves:

    maps/raiymbek_batyr_station.blend
    maps/zz_hall.blend

`export` opens those .blend files and writes the runtime GLBs:

    maps/export/raiymbek_batyr_station.glb
    maps/export/zz_hall.glb

The ZZ source geometry is baked from the Godot CSG scenes with
`tools/bake_csg_glb.gd`; run that first if ZZ_Hall.tscn changed.
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

MAPS_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(MAPS_DIR)
SOURCE_DIR = os.path.join(MAPS_DIR, "_source")
EXPORT_DIR = os.path.join(MAPS_DIR, "export")
TEXTURE_DIR = os.path.join(MAPS_DIR, "textures")

STATION_GLB = os.path.join(
    PROJECT_DIR, "metro_station_raiymbek", "raiymbek_batyr_station.glb"
)
ZZ_HALL_GLB = os.path.join(SOURCE_DIR, "zz_hall.glb")

STATION_BLEND = os.path.join(MAPS_DIR, "raiymbek_batyr_station.blend")
ZZ_HALL_BLEND = os.path.join(MAPS_DIR, "zz_hall.blend")

ZZ_BAY_OFFSETS = [-36, -30, -24, -18, -12, -6, 0, 6, 12, 18, 24, 30, 36]

# Central arcade wall: 0.9 m deep passage, with a tall elliptical arch that
# reaches the underside of the vault instead of a flat lintel below it.
ZZ_ARCADE_INNER_X = 6.0
ZZ_ARCADE_OUTER_X = 6.9
ZZ_ARCADE_WALL_TOP = 6.5
ZZ_ARCADE_CORNICE_Z = 6.06
ZZ_ARCH_SPRING = 2.4
ZZ_ARCH_HALF_WIDTH = 2.4
ZZ_ARCH_CROWN = 4.60

# Colours from ZZ_Bay_Module.tscn / ZZ_Hall.tscn (sRGB, as authored in Godot).
ZZ_PALETTE = {
    "Mat_floor": (0.50, 0.49, 0.46),
    "Mat_stone": (0.52, 0.49, 0.45),
    "Mat_cream": (0.85, 0.81, 0.73),
    "Mat_vault": (0.93, 0.92, 0.88),
    "Mat_frame": (0.055, 0.045, 0.038),
    "Mat_marble": (0.22, 0.12, 0.08),
    "Mat_lamp": (0.97, 0.95, 0.89),
    "Mat_brass": (0.32, 0.23, 0.12),
    "Mat_warm": (1.00, 0.78, 0.52),
    "Mat_pit": (0.30, 0.30, 0.31),
    "Mat_ballast": (0.11, 0.11, 0.115),
    "Mat_tactile": (0.16, 0.16, 0.17),
    "Mat_rail": (0.42, 0.42, 0.44),
    "Mat_endwall": (0.50, 0.47, 0.43),
}


def log(message):
    print("[maps] " + message)


# --- small helpers ---------------------------------------------------------


def reset_scene(world_color=(0.05, 0.06, 0.08)):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.render.engine = "BLENDER_EEVEE_NEXT"

    world = bpy.data.worlds.new("MapWorld")
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg is not None:
        bg.inputs["Color"].default_value = (*world_color, 1.0)
        bg.inputs["Strength"].default_value = 0.6
    scene.world = world
    return scene


def import_glb(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    bpy.ops.import_scene.gltf(filepath=path)
    log("imported %s" % os.path.relpath(path, PROJECT_DIR))


def move_to_collection(obj, collection):
    for current in list(obj.users_collection):
        current.objects.unlink(obj)
    collection.objects.link(obj)


def move_subtree(obj, collection):
    move_to_collection(obj, collection)
    for child in list(obj.children):
        move_subtree(child, collection)


def delete_subtree(root):
    for child in list(root.children):
        delete_subtree(child)
    bpy.data.objects.remove(root, do_unlink=True)


def descendants(root):
    result = [root]
    for child in root.children:
        result.extend(descendants(child))
    return result


def add_camera(collection, name, location, target, lens):
    data = bpy.data.cameras.new(name)
    data.lens = lens
    data.sensor_width = 36.0
    camera = bpy.data.objects.new(name, data)
    collection.objects.link(camera)
    camera.location = location
    direction = Vector(target) - Vector(location)
    camera.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = camera
    return camera


def add_notes(text):
    block = bpy.data.texts.new("README")
    block.write(text)


def save_blend(path):
    bpy.ops.wm.save_as_mainfile(
        filepath=path, compress=True, relative_remap=True
    )
    log("saved " + os.path.relpath(path, PROJECT_DIR))


# --- station ---------------------------------------------------------------


def build_station():
    reset_scene()
    scene = bpy.context.scene
    import_glb(STATION_GLB)

    map_collection = bpy.data.collections.new("Raiymbek_Batyr_Station")
    scene.collection.children.link(map_collection)

    # The glTF file has nine roots; keep one collection per root, with the
    # whole object hierarchy inside, so the map stays easy to scan.
    for obj in [o for o in scene.objects if o.parent is None]:
        group = bpy.data.collections.new(obj.name)
        map_collection.children.link(group)
        move_subtree(obj, group)

    add_camera(
        map_collection,
        "EditorView",
        (0.0, -42.0, 3.4),
        (0.0, 6.0, 2.6),
        lens=28.0,
    )

    add_notes(
        "Raiymbek Batyr station map source.\n\n"
        "Edit the geometry in the Raiymbek_Batyr_Station collection, then run:\n"
        "  blender -b --factory-startup --python maps/map_tools.py -- export station\n"
        "The GLB lands in maps/export/. Copy it over the station asset (or repoint\n"
        "game.tscn) to see the edits in Godot.\n\n"
        "Collision meshes keep their '-col' suffix; Godot rebuilds StaticBody3D\n"
        "from those names on import. Keep the suffix if you add collision.\n"
    )

    os.makedirs(TEXTURE_DIR, exist_ok=True)
    # Save once so relative texture paths resolve against maps/.
    save_blend(STATION_BLEND)

    unpacked = 0
    for image in list(bpy.data.images):
        if image.packed_file is None or image.source != "FILE":
            continue
        base = os.path.splitext(image.name)[0]
        image.name = "raiymbek_" + base
        image.file_format = "PNG"
        old_target = os.path.join(TEXTURE_DIR, image.name + ".png")
        if os.path.exists(old_target):
            os.remove(old_target)
        image.unpack(method="WRITE_LOCAL")
        unpacked += 1
    log("unpacked %d texture(s) into maps/textures/" % unpacked)

    save_blend(STATION_BLEND)

    meshes = [o for o in scene.objects if o.type == "MESH"]
    colliders = [o for o in meshes if o.name.endswith("-col")]
    log(
        "station: %d objects, %d meshes, %d colliders"
        % (len(scene.objects), len(meshes), len(colliders))
    )


# --- ZZ hall ---------------------------------------------------------------


def srgb_to_linear(channel):
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def rename_zz_materials():
    palette = {
        name: tuple(srgb_to_linear(c) for c in rgb)
        for name, rgb in ZZ_PALETTE.items()
    }
    for material in bpy.data.materials:
        if not material.use_nodes:
            continue
        bsdf = material.node_tree.nodes.get("Principled BSDF")
        if bsdf is None:
            continue
        base = bsdf.inputs["Base Color"].default_value[:3]
        best_name = None
        best_distance = 0.02
        for name, rgb in palette.items():
            distance = max(abs(base[i] - rgb[i]) for i in range(3))
            if distance < best_distance:
                best_name = name
                best_distance = distance
        if best_name is not None:
            material.name = best_name


def build_zz_hall():
    reset_scene()
    scene = bpy.context.scene
    import_glb(ZZ_HALL_GLB)

    map_collection = bpy.data.collections.new("ZZ_Hall")
    scene.collection.children.link(map_collection)

    # Everything imported starts in the scene root collection.
    for obj in [o for o in scene.objects if o.parent is None]:
        move_to_collection(obj, map_collection)

    bay_roots = sorted(
        [o for o in scene.objects if o.name.startswith("Bay_")],
        key=lambda o: o.name,
    )
    if len(bay_roots) != len(ZZ_BAY_OFFSETS):
        raise RuntimeError(
            "expected %d bay roots, found %d"
            % (len(ZZ_BAY_OFFSETS), len(bay_roots))
        )

    # The centred bay is the source module; the other twelve become linked
    # collection instances, so editing the module updates the whole hall.
    module_root = None
    for root in bay_roots:
        if root.location.length < 1e-4:
            module_root = root
            break
    if module_root is None:
        raise RuntimeError("no bay at the origin")

    module_collection = bpy.data.collections.new("ZZ_Bay_Module")
    map_collection.children.link(module_collection)
    move_subtree(module_root, module_collection)
    module_root.name = "Bay_Module"

    # The CSG source hides this floor: the hall platform and track pit replace
    # it, so keeping it would z-fight and cover the pit.
    for obj in list(module_collection.objects):
        if obj.parent == module_root and obj.name.startswith("Floor"):
            log("removed redundant bay floor: " + obj.name)
            bpy.data.objects.remove(obj, do_unlink=True)

    for root in bay_roots:
        if root is not module_root:
            delete_subtree(root)

    rename_zz_materials()
    _trim_central_vault()
    build_zz_arcade(module_collection)
    build_zz_bay_ornament(module_collection)

    bays_collection = bpy.data.collections.new("Bays")
    map_collection.children.link(bays_collection)
    path = list(module_root.users_collection)[0]
    for name, z in zip(
        ["Bay_%02d" % (i + 1) for i in range(len(ZZ_BAY_OFFSETS))],
        ZZ_BAY_OFFSETS,
    ):
        if z == 0:
            continue
        instance = bpy.data.objects.new(name, None)
        instance.instance_type = "COLLECTION"
        instance.instance_collection = module_collection
        # Godot +Z maps to Blender -Y on glTF import.
        instance.location = (0.0, -float(z), 0.0)
        bays_collection.objects.link(instance)

    build_zz_end_zone(map_collection)
    build_zz_floor(map_collection)
    build_zz_side_halls(map_collection)

    # This is now the central hall: no track runs through it. The side halls
    # and their tracks sit outside the two mirrored arcades.
    for name in (
        "Platform/Floor", "EdgeFascia", "TactileStrip",
        "PitFloor", "PitRightFooting",
    ):
        obj = bpy.data.objects.get(name.split("/")[-1])
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)
    for obj in list(bpy.data.objects):
        if obj.parent is not None and obj.parent.name in ("Track", "Platform"):
            bpy.data.objects.remove(obj, do_unlink=True)
    for name in ("Track", "Platform", "RightWall7"):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)

    # Soft overhead fill for the long hall; the bay pendants alone leave the
    # cream walls and stone floor too dark to read.
    for i, y in enumerate((-26.0, 0.0, 26.0)):
        data = bpy.data.lights.new("HallFill_%02d" % (i + 1), "AREA")
        data.energy = 650.0
        data.color = (1.0, 0.90, 0.78)
        data.shape = "RECTANGLE"
        data.size = 11.0
        data.size_y = 18.0
        light = bpy.data.objects.new("HallFill_%02d" % (i + 1), data)
        light.location = (0.0, y, 7.65)
        map_collection.objects.link(light)

    for i, y in enumerate((-26.0, 0.0, 26.0)):
        data = bpy.data.lights.new("VaultFill_%02d" % (i + 1), "POINT")
        data.energy = 220.0
        data.color = (1.0, 0.94, 0.86)
        data.shadow_soft_size = 0.5
        data.use_shadow = False
        light = bpy.data.objects.new("VaultFill_%02d" % (i + 1), data)
        light.location = (0.0, y, 7.15)
        map_collection.objects.link(light)

    stair_wash_data = bpy.data.lights.new("StairVaultWash", "AREA")
    stair_wash_data.energy = 850.0
    stair_wash_data.color = (1.0, 0.93, 0.84)
    stair_wash_data.shape = "RECTANGLE"
    stair_wash_data.size = 4.5
    stair_wash_data.size_y = 5.5
    stair_wash = bpy.data.objects.new("StairVaultWash", stair_wash_data)
    stair_wash.location = (0.0, 42.7, 8.15)
    stair_wash.rotation_euler = (Vector((0.0, 44.0, 3.0)) - stair_wash.location).to_track_quat("-Z", "Y").to_euler()
    map_collection.objects.link(stair_wash)

    add_camera(
        map_collection,
        "EditorView",
        (0.0, -43.5, 2.7),
        (0.0, 0.0, 3.0),
        lens=24.0,
    )

    add_notes(
        "ZZ Hall map source.\n\n"
        "Bay geometry lives once in the ZZ_Bay_Module collection. The twelve\n"
        "Bay_* collection instances (plus the origin module) repeat it every\n"
        "6 m. Edit the module once and the whole hall follows. To place one\n"
        "different bay, select an instance and use Object > Apply > Make\n"
        "Instances Real.\n\n"
        "Export with:\n"
        "  blender -b --factory-startup --python maps/map_tools.py -- export zz\n"
    )

    save_blend(ZZ_HALL_BLEND)
    log(
        "zz hall: %d objects, %d mesh(es), %d instance(s)"
        % (
            len(scene.objects),
            len([o for o in scene.objects if o.type == "MESH"]),
            len([o for o in scene.objects if o.instance_type == "COLLECTION"]),
        )
    )


# --- ZZ end zone -----------------------------------------------------------

ZZ_END_Y = 39.0
ZZ_WALL_T = 0.4
ZZ_WALL_FRONT = ZZ_END_Y
ZZ_TILE_TOP = 5.0
ZZ_STAIR_CX = 0.0
ZZ_STAIR_W = 6.0
ZZ_STAIR_SPRING = 1.5
ZZ_STAIR_R = 3.0
ZZ_TRACK_CX = 4.1
ZZ_TRACK_W = 3.4
ZZ_TRACK_BASE = -1.4
ZZ_TRACK_SPRING = 1.45
ZZ_TRACK_R = 1.7
ZZ_STAIR_END = 46.65
ZZ_STAIR_RISE = 2.25
ZZ_WELL_SPRING = 4.5


def _material(name, srgb, roughness, metallic=0.0):
    material = bpy.data.materials.get(name)
    if material is not None:
        return material
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (
        *[srgb_to_linear(c) for c in srgb], 1.0
    )
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return material


def _glow_material(name, srgb, strength=2.5):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    bsdf = material.node_tree.nodes.get("Principled BSDF")
    colour = tuple(srgb_to_linear(c) for c in srgb)
    bsdf.inputs["Base Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.4
    bsdf.inputs["Emission Color"].default_value = (*colour, 1.0)
    bsdf.inputs["Emission Strength"].default_value = strength
    return material


def _mesh_object(name, verts, faces, material, collection):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update()
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    if material is not None:
        mesh.materials.append(material)
    return obj


def _box(name, x0, x1, y0, y1, z0, z1, material, collection):
    verts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    ]
    return _mesh_object(name, verts, faces, material, collection)


def _prism_xz(name, points, y0, y1, material, collection):
    n = len(points)
    verts = [(x, y0, z) for x, z in points]
    verts += [(x, y1, z) for x, z in points]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, n * 2))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return _mesh_object(name, verts, faces, material, collection)


def _prism_yz(name, points, x0, x1, material, collection):
    n = len(points)
    verts = [(x0, y, z) for y, z in points]
    verts += [(x1, y, z) for y, z in points]
    faces = [tuple(range(n - 1, -1, -1)), tuple(range(n, n * 2))]
    for i in range(n):
        j = (i + 1) % n
        faces.append((i, j, n + j, n + i))
    return _mesh_object(name, verts, faces, material, collection)


def _smooth_path(points, samples=4):
    """Catmull-Rom smoothing so decorative bands read as curves, not kinks."""
    if len(points) < 3:
        return list(points)
    padded = [points[0]] + list(points) + [points[-1]]
    result = []
    for i in range(1, len(padded) - 2):
        p0, p1, p2, p3 = padded[i - 1:i + 3]
        for step in range(samples):
            t = step / float(samples)
            t2 = t * t
            t3 = t2 * t
            result.append(tuple(
                0.5 * ((2.0 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2.0 * p0[k] - 5.0 * p1[k] + 4.0 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3.0 * p1[k] - 3.0 * p2[k] + p3[k]) * t3)
                for k in (0, 1)
            ))
    result.append(points[-1])
    return result


def _ribbon_xz(name, points, y0, y1, width, material, collection):
    """Thin decorative strip on a wall parallel to XZ."""
    if len(points) < 2:
        return None
    points = _smooth_path(points)
    left = []
    right = []
    for i, (x, z) in enumerate(points):
        if i == 0:
            dx, dz = points[1][0] - x, points[1][1] - z
        elif i == len(points) - 1:
            dx, dz = x - points[-2][0], z - points[-2][1]
        else:
            dx, dz = points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1]
        length = math.hypot(dx, dz) or 1.0
        nx, nz = -dz / length, dx / length
        left.append((x + nx * width * 0.5, z + nz * width * 0.5))
        right.append((x - nx * width * 0.5, z - nz * width * 0.5))
    return _prism_xz(name, left + list(reversed(right)), y0, y1, material, collection)


def _ribbon_yz(name, points, x0, x1, width, material, collection):
    """Thin decorative strip on a wall parallel to YZ."""
    if len(points) < 2:
        return None
    points = _smooth_path(points)
    front = []
    back = []
    for i, (y, z) in enumerate(points):
        if i == 0:
            dy, dz = points[1][0] - y, points[1][1] - z
        elif i == len(points) - 1:
            dy, dz = y - points[-2][0], z - points[-2][1]
        else:
            dy, dz = points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1]
        length = math.hypot(dy, dz) or 1.0
        ny, nz = -dz / length, dy / length
        front.append((y + ny * width * 0.5, z + nz * width * 0.5))
        back.append((y - ny * width * 0.5, z - nz * width * 0.5))
    return _prism_yz(name, front + list(reversed(back)), x0, x1, material, collection)


def _ribbons_yz(name, paths, x0, x1, width, material, collection):
    """Combine many decorative YZ ribbons into one mesh."""
    verts = []
    faces = []
    for points in paths:
        if len(points) < 2:
            continue
        points = _smooth_path(points)
        front = []
        back = []
        for i, (y, z) in enumerate(points):
            if i == 0:
                dy, dz = points[1][0] - y, points[1][1] - z
            elif i == len(points) - 1:
                dy, dz = y - points[-2][0], z - points[-2][1]
            else:
                dy, dz = points[i + 1][0] - points[i - 1][0], points[i + 1][1] - points[i - 1][1]
            length = math.hypot(dy, dz) or 1.0
            ny, nz = -dz / length, dy / length
            front.append((y + ny * width * 0.5, z + nz * width * 0.5))
            back.append((y - ny * width * 0.5, z - nz * width * 0.5))
        polygon = front + list(reversed(back))
        n = len(polygon)
        base = len(verts)
        verts.extend((x0, y, z) for y, z in polygon)
        verts.extend((x1, y, z) for y, z in polygon)
        faces.append(tuple(base + i for i in range(n - 1, -1, -1)))
        faces.append(tuple(base + n + i for i in range(n)))
        for i in range(n):
            j = (i + 1) % n
            faces.append((base + i, base + j, base + n + j, base + n + i))
    return _mesh_with_materials(
        name, verts, faces, [0] * len(faces), [material], collection
    )


def _mesh_with_materials(name, verts, faces, material_indices, materials, collection):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.validate()
    mesh.update()
    for material in materials:
        mesh.materials.append(material)
    for polygon, index in zip(mesh.polygons, material_indices):
        polygon.material_index = index
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    return obj


def _round_arch_curve(cx, spring, radius, segments=32):
    points = []
    for i in range(segments + 1):
        angle = math.pi - math.pi * i / segments
        points.append((cx + radius * math.cos(angle), spring + radius * math.sin(angle)))
    return points


def _elliptic_arch_curve(cx, spring, half_width, crown, segments=40):
    """Rounded arch from jamb to jamb with a taller-than-semicircular rise."""
    rise = crown - spring
    points = []
    for i in range(segments + 1):
        angle = math.pi - math.pi * i / segments
        points.append((
            cx + half_width * math.cos(angle),
            spring + rise * math.sin(angle),
        ))
    return points


def _elliptic_arch_band_points(cx, spring, half_width, crown, band, segments=40):
    """Ring of constant width around an elliptical arch opening."""
    outer_width = half_width + band
    outer_crown = crown + band
    points = [(cx - outer_width, spring)]
    for i in range(1, segments + 1):
        angle = math.pi - math.pi * i / segments
        points.append((
            cx + outer_width * math.cos(angle),
            spring + (outer_crown - spring) * math.sin(angle),
        ))
    points.append((cx + half_width, spring))
    for i in range(1, segments + 1):
        angle = math.pi * i / segments
        points.append((
            cx + half_width * math.cos(angle),
            spring + (crown - spring) * math.sin(angle),
        ))
    return points


def _disc_xz(name, cx, cz, radius, y0, y1, material, collection, segments=64):
    points = []
    for i in range(segments):
        angle = math.tau * i / segments
        points.append((cx + radius * math.cos(angle), cz + radius * math.sin(angle)))
    return _prism_xz(name, points, y0, y1, material, collection)


def _arch_points(cx, width, base, spring, radius, reverse=False):
    half = width * 0.5
    points = [(cx - half, base), (cx - half, spring)]
    for i in range(1, 33):
        angle = math.pi - math.pi * i / 32.0
        points.append(
            (cx + radius * math.cos(angle), spring + radius * math.sin(angle))
        )
    points.append((cx + half, base))
    return list(reversed(points)) if reverse else points


def _arch_band_points(cx, spring, inner_r, band):
    outer_r = inner_r + band
    points = [(cx - outer_r, spring)]
    for i in range(1, 33):
        angle = math.pi - math.pi * i / 32.0
        points.append(
            (cx + outer_r * math.cos(angle), spring + outer_r * math.sin(angle))
        )
    points.append((cx + inner_r, spring))
    for i in range(1, 33):
        angle = math.pi * i / 32.0
        points.append(
            (cx + inner_r * math.cos(angle), spring + inner_r * math.sin(angle))
        )
    return points


def _vault_profile():
    obj = bpy.data.objects.get("Vault_baked7")
    if obj is None:
        obj = next(
            (o for o in bpy.context.scene.objects if o.name.startswith("Vault_baked")),
            None,
        )
    if obj is None:
        raise RuntimeError("no Vault_baked object to copy the cross-section from")
    matrix = obj.matrix_world
    points = [matrix @ v.co for v in obj.data.vertices]
    y_min = min(p.y for p in points)
    by_x = {}
    for p in points:
        if abs(p.y - y_min) > 1e-4:
            continue
        x = round(p.x, 6)
        by_x[x] = min(by_x.get(x, 1e9), p.z)
    return sorted(by_x.items())


def _cut(wall, points, y0, y1, collection):
    cutter = _prism_xz("_cut", points, y0, y1, None, collection)
    modifier = wall.modifiers.new("_cut", "BOOLEAN")
    modifier.operation = "DIFFERENCE"
    modifier.solver = "EXACT"
    modifier.object = cutter
    bpy.context.view_layer.objects.active = wall
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


def _loft_arch(name, y0, y1, cx, inner_r, band, spring_fn, material, collection, rings=16):
    base_profile = _arch_band_points(cx, 0.0, inner_r, band)
    verts = []
    for r in range(rings + 1):
        t = r / float(rings)
        y = y0 + (y1 - y0) * t
        spring = spring_fn(t)
        verts.extend([(x, y, z + spring) for x, z in base_profile])
    n = len(base_profile)
    faces = []
    for r in range(rings):
        a = r * n
        b = (r + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    faces.append(tuple(range(n - 1, -1, -1)))
    faces.append(tuple(range(rings * n, rings * n + n)))
    return _mesh_object(name, verts, faces, material, collection)


def _cylinder(bm, p1, p2, radius, segments=12):
    p1 = Vector(p1)
    p2 = Vector(p2)
    direction = p2 - p1
    length = direction.length
    if length < 1e-6:
        return
    rotation = direction.to_track_quat("Z", "Y").to_matrix().to_4x4()
    matrix = Matrix.Translation((p1 + p2) * 0.5) @ rotation
    bmesh.ops.create_cone(
        bm,
        cap_ends=True,
        cap_tris=False,
        segments=segments,
        radius1=radius,
        radius2=radius,
        depth=length,
        matrix=matrix,
    )


def _pendant(name, x, y, z_top, z_globe, globe_material, metal_material, collection):
    rod_bm = bmesh.new()
    _cylinder(rod_bm, (x, y, z_top), (x, y, z_globe + 0.28), 0.018, 10)
    rod_mesh = bpy.data.meshes.new(name + "_Rod")
    rod_bm.to_mesh(rod_mesh)
    rod_bm.free()
    rod = bpy.data.objects.new(name + "_Rod", rod_mesh)
    collection.objects.link(rod)
    rod_mesh.materials.append(metal_material)

    globe_bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        globe_bm, u_segments=24, v_segments=16, radius=0.34,
        matrix=Matrix.Translation((x, y, z_globe)),
    )
    globe_mesh = bpy.data.meshes.new(name + "_Globe")
    globe_bm.to_mesh(globe_mesh)
    globe_bm.free()
    globe = bpy.data.objects.new(name + "_Globe", globe_mesh)
    collection.objects.link(globe)
    globe_mesh.materials.append(globe_material)

    ring_bm = bmesh.new()
    bmesh.ops.create_cone(
        ring_bm, cap_ends=False, cap_tris=False, segments=32,
        radius1=0.365, radius2=0.365, depth=0.045,
        matrix=Matrix.Translation((x, y, z_globe)),
    )
    ring_mesh = bpy.data.meshes.new(name + "_Ring")
    ring_bm.to_mesh(ring_mesh)
    ring_bm.free()
    ring = bpy.data.objects.new(name + "_Ring", ring_mesh)
    collection.objects.link(ring)
    ring_mesh.materials.append(metal_material)


def _handrail(name, x, upper, lower, posts, material, collection):
    bm = bmesh.new()
    for points in (upper, lower):
        if points is None:
            continue
        for a, b in zip(points, points[1:]):
            _cylinder(bm, (x, a[0], a[1]), (x, b[0], b[1]), 0.024)
    for y, base_z, rail_z in posts:
        _cylinder(bm, (x, y, base_z), (x, y, rail_z), 0.018)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    collection.objects.link(obj)
    mesh.materials.append(material)
    return obj


def _archive_end_wall():
    old = bpy.data.objects.get("EndWall_baked")
    if old is None:
        return
    archive = bpy.data.collections.get("_Replaced_EndWall")
    if archive is None:
        archive = bpy.data.collections.new("_Replaced_EndWall")
        archive.use_fake_user = True
    for current in list(old.users_collection):
        current.objects.unlink(old)
    archive.objects.link(old)
    old.use_fake_user = True
    old.hide_render = True
    old.hide_viewport = True
    log("archived the placeholder EndWall_baked")


def _clear_end_zone(map_collection):
    collection = bpy.data.collections.get("EndZone")
    if collection is None:
        return None
    for obj in list(collection.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    bpy.data.collections.remove(collection)
    return None


def _add_box_geo(verts, faces, indices, x0, x1, y0, y1, z0, z1, material_index):
    start = len(verts)
    verts.extend([
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ])
    for face in (
        (0, 3, 2, 1), (4, 5, 6, 7),
        (0, 1, 5, 4), (1, 2, 6, 5),
        (2, 3, 7, 6), (3, 0, 4, 7),
    ):
        faces.append(tuple(start + i for i in face))
        indices.append(material_index)


def _add_disc_geo(verts, faces, indices, cx, cy, z, radius, material_index, segments=96):
    centre = len(verts)
    verts.append((cx, cy, z))
    ring = []
    for i in range(segments):
        angle = math.tau * i / segments
        ring.append(len(verts))
        verts.append((cx + radius * math.cos(angle), cy + radius * math.sin(angle), z))
    for i in range(segments):
        faces.append((centre, ring[i], ring[(i + 1) % segments]))
        indices.append(material_index)


def _add_annulus_geo(verts, faces, indices, cx, cy, z, inner, outer, material_index, segments=96):
    inner_ring = []
    outer_ring = []
    for i in range(segments):
        angle = math.tau * i / segments
        inner_ring.append(len(verts))
        verts.append((cx + inner * math.cos(angle), cy + inner * math.sin(angle), z))
        outer_ring.append(len(verts))
        verts.append((cx + outer * math.cos(angle), cy + outer * math.sin(angle), z))
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((inner_ring[i], outer_ring[i], outer_ring[j], inner_ring[j]))
        indices.append(material_index)


def _add_diamond_geo(verts, faces, indices, cx, cy, z, inner, outer, half_width, material_index, angle=0.0):
    ca, sa = math.cos(angle), math.sin(angle)
    local = ((0.0, outer), (-half_width, (inner + outer) * 0.5),
             (0.0, inner), (half_width, (inner + outer) * 0.5))
    start = len(verts)
    for x, y in local:
        verts.append((cx + x * ca - y * sa, cy + x * sa + y * ca, z))
    faces.append((start, start + 1, start + 2, start + 3))
    indices.append(material_index)


def build_zz_floor(map_collection):
    cream = _material("Mat_floor_cream", (0.76, 0.70, 0.58), 0.42)
    tile_dark = _material("Mat_floor_dark", (0.16, 0.115, 0.075), 0.35)
    brass = _material("Mat_floor_brass", (0.55, 0.39, 0.15), 0.3, 0.7)
    field = _material("Mat_medallion_field", (0.80, 0.74, 0.62), 0.38)
    gold = _material("Mat_medallion_gold", (0.55, 0.38, 0.14), 0.28, 0.65)
    dark = _material("Mat_medallion_dark", (0.20, 0.13, 0.07), 0.3)
    light = _material("Mat_medallion_light", (0.90, 0.85, 0.74), 0.35)

    _box(
        "HallFloorBase", -6.0, 6.0, -38.9, 38.9, -0.10, 0.00,
        _material("Mat_hall_floor_base", (0.50, 0.49, 0.46), 0.55),
        map_collection,
    )
    _box(
        "FloorInlay", -5.98, 5.98, -38.9, 38.9, 0.001, 0.003,
        cream, map_collection,
    )

    verts = []
    faces = []
    indices = []

    # Dark stone border and brass inlay around the central-hall field.
    _add_box_geo(verts, faces, indices, -5.78, -5.58, -38.9, 38.9, 0.003, 0.005, 0)
    _add_box_geo(verts, faces, indices, 5.58, 5.78, -38.9, 38.9, 0.003, 0.005, 0)
    _add_box_geo(verts, faces, indices, -5.78, 5.78, -38.9, -38.70, 0.003, 0.005, 0)
    _add_box_geo(verts, faces, indices, -5.78, 5.78, 38.70, 38.9, 0.003, 0.005, 0)
    _add_box_geo(verts, faces, indices, -5.56, -5.53, -38.7, 38.7, 0.003, 0.006, 1)
    _add_box_geo(verts, faces, indices, 5.53, 5.56, -38.7, 38.7, 0.003, 0.006, 1)

    # 45 cm stone joints and the small dark diamonds at their crossings.
    x = -5.48
    while x <= 5.48 + 1e-6:
        _add_box_geo(verts, faces, indices, x - 0.006, x + 0.006, -38.7, 38.7, 0.0028, 0.0042, 0)
        x += 0.45
    y = -38.7
    while y <= 38.7 + 1e-6:
        _add_box_geo(verts, faces, indices, -5.48, 5.48, y - 0.006, y + 0.006, 0.0028, 0.0042, 0)
        y += 0.45

    y = -37.8
    while y <= 37.8 + 1e-6:
        x = -5.2
        while x <= 5.2 + 1e-6:
            _add_diamond_geo(verts, faces, indices, x, y, 0.0046, 0.0, 0.105, 0.105, 0)
            x += 1.8
        y += 1.8

    _mesh_with_materials(
        "FloorPattern", verts, faces, indices, [tile_dark, brass], map_collection
    )

    for i, med_y in enumerate((-20.0, 0.0, 20.0)):
        verts = []
        faces = []
        indices = []
        _add_disc_geo(verts, faces, indices, 0.0, med_y, 0.0050, 2.90, 0, 96)
        _add_annulus_geo(verts, faces, indices, 0.0, med_y, 0.0058, 2.66, 2.90, 1, 96)
        _add_annulus_geo(verts, faces, indices, 0.0, med_y, 0.0062, 2.60, 2.65, 2, 96)
        _add_disc_geo(verts, faces, indices, 0.0, med_y, 0.0055, 2.60, 3, 96)
        _add_annulus_geo(verts, faces, indices, 0.0, med_y, 0.0064, 0.95, 1.05, 1, 96)
        for j in range(16):
            angle = math.tau * j / 16.0
            _add_diamond_geo(
                verts, faces, indices, 0.0, med_y, 0.0066, 1.08, 2.45,
                0.18, 1, angle,
            )
        for j in range(16):
            angle = math.tau * (j + 0.5) / 16.0
            _add_diamond_geo(
                verts, faces, indices, 0.0, med_y, 0.0063, 1.35, 2.35,
                0.065, 2, angle,
            )
        for j in range(24):
            angle = math.tau * j / 24.0
            _add_disc_geo(
                verts, faces, indices,
                2.48 * math.cos(angle), med_y + 2.48 * math.sin(angle),
                0.0068, 0.045, 1, 12,
            )
        _add_disc_geo(verts, faces, indices, 0.0, med_y, 0.0068, 0.95, 3, 64)
        for j in range(8):
            angle = math.tau * j / 8.0
            _add_diamond_geo(
                verts, faces, indices, 0.0, med_y, 0.0070, 0.18, 0.86,
                0.10, 1, angle,
            )
        _add_disc_geo(verts, faces, indices, 0.0, med_y, 0.0072, 0.34, 1, 40)
        _add_disc_geo(verts, faces, indices, 0.0, med_y, 0.0075, 0.22, 2, 32)
        _add_disc_geo(verts, faces, indices, 0.0, med_y, 0.0078, 0.10, 3, 24)
        name = "Medallion" if i == 0 else "Medallion_%02d" % (i + 1)
        _mesh_with_materials(
            name, verts, faces, indices, [field, gold, dark, light], map_collection
        )

    log("zz floor: tiled platform, borders, and three ornate medallions")


def _trim_central_vault():
    """Stop the central barrel vault at the arcade walls.

    The baked vault reaches x=+-7, but the open arcades sit at x=+-6. The
    extra metre would hang down inside the new side halls, so bisect it at
    the arcade plane. The mesh is shared by all thirteen bays.
    """
    vault = bpy.data.objects.get("Vault_baked7")
    if vault is None:
        return
    bm = bmesh.new()
    bm.from_mesh(vault.data)
    for plane_co, plane_no in (
        ((6.0, 0.0, 0.0), (1.0, 0.0, 0.0)),
        ((-6.0, 0.0, 0.0), (-1.0, 0.0, 0.0)),
    ):
        geometry = list(bm.verts) + list(bm.edges) + list(bm.faces)
        bmesh.ops.bisect_plane(
            bm, geom=geometry, plane_co=plane_co, plane_no=plane_no,
            clear_outer=True,
        )
    bm.to_mesh(vault.data)
    bm.free()
    vault.data.update()
    log("zz vault: trimmed central barrel to the arcade line")


def build_zz_side_halls(map_collection):
    """Two mirrored platform halls outside the central arcade.

    Left hall, x=-6.9..-15.5: platform 5.3 m wide, then the track pit and the
    outer stone wall. The right hall is the same geometry mirrored across
    x=0. Both are reached through the deep central arcade.
    """
    collection = bpy.data.collections.new("SideHalls")
    map_collection.children.link(collection)

    tile = _material("Mat_side_tile", (0.74, 0.69, 0.58), 0.44)
    stone = _material("Mat_side_stone", (0.47, 0.45, 0.41), 0.62)
    stone_dark = _material("Mat_side_stone_dark", (0.30, 0.29, 0.27), 0.55)
    joint = _material("Mat_side_joint", (0.10, 0.085, 0.07), 0.45)
    black = _material("Mat_side_black", (0.012, 0.012, 0.012), 0.34)
    brass = _material("Mat_side_brass", (0.58, 0.42, 0.17), 0.28, 0.75)
    brown = _material("Mat_side_brown", (0.16, 0.085, 0.045), 0.24, 0.05)
    ballast = _material("Mat_side_ballast", (0.075, 0.070, 0.065), 0.95)
    dark = _material("Mat_side_tunnel", (0.018, 0.018, 0.020), 0.95)
    ceiling = _material("Mat_side_ceiling", (0.92, 0.90, 0.85), 0.82)
    tactile = _material("Mat_side_tactile", (0.78, 0.56, 0.10), 0.55)
    door_mat = _material("Mat_side_door", (0.18, 0.085, 0.04), 0.55)
    glow = _glow_material("Mat_side_light", (1.0, 0.94, 0.82), 3.0)
    ceiling_bsdf = ceiling.node_tree.nodes.get("Principled BSDF")
    if ceiling_bsdf is not None:
        ceiling_bsdf.inputs["Emission Color"].default_value = (0.92, 0.91, 0.87, 1.0)
        ceiling_bsdf.inputs["Emission Strength"].default_value = 0.28

    def side(sign):
        return "L" if sign < 0 else "R"

    def sbox(name, sign, x0, x1, y0, y1, z0, z1, material):
        a, b = sorted((sign * x0, sign * x1))
        return _box(
            "%s_%s" % (name, side(sign)), a, b, y0, y1, z0, z1,
            material, collection,
        )

    for sign in (-1, 1):
        sfx = side(sign)

        # Platform floor: same cream stone as the central hall, with a small
        # dark border and a yellow tactile strip at the track edge. The
        # passage floor keeps the floor continuous through the deep arcade.
        sbox("SidePassageFloor", sign, ZZ_ARCADE_INNER_X, ZZ_ARCADE_OUTER_X, -38.9, 39.0, -0.10, 0.0, tile)
        sbox("SidePlatformBase", sign, ZZ_ARCADE_OUTER_X, 12.2, -38.9, 39.0, -0.10, 0.0, tile)
        sbox("SidePlatformBorder", sign, 11.55, 12.15, -38.9, 39.0, 0.002, 0.006, joint)
        sbox("SideTactileStrip", sign, 11.70, 12.10, -38.5, 38.8, 0.008, 0.016, tactile)
        sbox("SidePlatformFascia", sign, 12.18, 12.23, -39.0, 39.0, -0.58, 0.0, stone_dark)
        sbox("SidePlatformFasciaTrim", sign, 12.16, 12.24, -39.0, 39.0, -0.04, 0.02, brass)

        verts = []
        faces = []
        indices = []
        for x in (7.5, 8.5, 9.5, 10.5, 11.5):
            a, b = sorted((sign * (x - 0.006), sign * (x + 0.006)))
            _add_box_geo(verts, faces, indices, a, b, -38.9, 39.0, 0.0035, 0.0055, 0)
        y = -38.5
        while y <= 38.8:
            a, b = sorted((sign * (ZZ_ARCADE_OUTER_X + 0.15), sign * 12.05))
            _add_box_geo(verts, faces, indices, a, b, y - 0.006, y + 0.006, 0.0035, 0.0055, 0)
            y += 1.8
        _mesh_with_materials(
            "SidePlatformJoints_%s" % sfx, verts, faces, indices, [joint], collection
        )

        # Track pit, sleepers and two running rails.
        sbox("SideTrackBed", sign, 12.2, 15.4, -39.0, 39.0, -0.72, -0.55, ballast)
        verts = []
        faces = []
        indices = []
        y = -38.6
        while y <= 38.6:
            a, b = sorted((sign * 12.45, sign * 15.15))
            _add_box_geo(verts, faces, indices, a, b, y - 0.11, y + 0.11, -0.55, -0.38, 0)
            y += 1.35
        _mesh_with_materials(
            "SideSleepers_%s" % sfx, verts, faces, indices, [stone_dark], collection
        )
        for rail_x in (13.08, 14.52):
            sbox("SideRail_%s" % ("A" if rail_x < 14 else "B"), sign,
                 rail_x - 0.045, rail_x + 0.045, -49.4, 49.4, -0.38, -0.22, black)
        sbox("SideRailBase_A", sign, 12.92, 15.08, -49.4, 49.4, -0.40, -0.37, stone_dark)

        # Outer platform wall: stone panels over a dark plinth, with the
        # long panel joints and brass cornice from the reference platform.
        sbox("SideTrackWall", sign, 15.4, 15.6, -39.0, 39.0, -0.72, 4.7, stone)
        sbox("SideTrackWallPlinth", sign, 15.36, 15.6, -39.0, 39.0, -0.60, 0.42, stone_dark)
        sbox("SideTrackWallPlinthTrim", sign, 15.34, 15.58, -39.0, 39.0, 0.42, 0.48, brass)
        sbox("SideTrackWallBand", sign, 15.35, 15.58, -39.0, 39.0, 3.95, 4.12, stone_dark)
        sbox("SideTrackWallCornice", sign, 15.32, 15.58, -39.0, 39.0, 4.45, 4.63, brass)

        verts = []
        faces = []
        indices = []
        y = -36.0
        while y <= 36.0:
            a, b = sorted((sign * 15.395, sign * 15.365))
            _add_box_geo(verts, faces, indices, a, b, y - 0.008, y + 0.008, 0.55, 3.88, 0)
            y += 3.0
        a, b = sorted((sign * 15.395, sign * 15.365))
        _add_box_geo(verts, faces, indices, a, b, -38.9, 38.9, 2.18, 2.195, 0)
        _mesh_with_materials(
            "SideTrackWallJoints_%s" % sfx, verts, faces, indices, [joint], collection
        )

        # Asymmetric barrel ceiling: springs low over the track wall and
        # lifts toward the central arcade. A solid prism is enough because
        # only its underside is seen.
        profile = [
            (ZZ_ARCADE_OUTER_X, ZZ_ARCADE_CORNICE_Z), (7.8, 6.12), (9.8, 6.40),
            (11.8, 6.12), (13.3, 5.62), (15.4, 4.72),
            (15.4, 7.4), (ZZ_ARCADE_OUTER_X, 7.4),
        ]
        profile = [(sign * x, z) for x, z in profile]
        if sign > 0:
            profile.reverse()
        _prism_xz("SideCeiling_%s" % sfx, profile, -39.0, 39.0, ceiling, collection)
        sbox("SideCeilingCornice", sign, ZZ_ARCADE_OUTER_X, ZZ_ARCADE_OUTER_X + 0.20, -39.0, 39.0, 5.70, 6.02, brown)
        sbox("SideCeilingCorniceTrim", sign, ZZ_ARCADE_OUTER_X, ZZ_ARCADE_OUTER_X + 0.22, -39.0, 39.0, 5.64, 5.72, brass)
        sbox("SideCeilingOuterCornice", sign, 15.20, 15.40, -39.0, 39.0, 4.58, 4.74, stone)

        # Continuous fluorescent strip over the track and a second strip
        # over the platform, like the lit coves in the platform photograph.
        sbox("SideTrackLightHousing", sign, 13.05, 13.55, -38.8, 38.8, 5.12, 5.20, dark)
        sbox("SideTrackLightTube", sign, 13.10, 13.50, -38.7, 38.7, 5.08, 5.12, glow)
        sbox("SidePlatformLightHousing", sign, 8.95, 9.45, -38.8, 38.8, 5.92, 6.00, dark)
        sbox("SidePlatformLightTube", sign, 9.00, 9.40, -38.7, 38.7, 5.88, 5.92, glow)

        for i, y in enumerate((-36.2, -25.0, -14.0, -3.0, 8.0, 19.0, 30.0, 36.2)):
            for j, (x, z, energy) in enumerate((
                (9.2, 5.30, 235.0),
                (13.3, 4.85, 155.0),
            )):
                data = bpy.data.lights.new(
                    "SideLamp_%s_%d_%d_Data" % (sfx, i, j), "POINT"
                )
                data.energy = energy
                data.color = (1.0, 0.88, 0.72)
                data.shadow_soft_size = 0.45
                data.use_shadow = False
                light = bpy.data.objects.new(
                    "SideLamp_%s_%d_%d" % (sfx, i, j), data
                )
                light.location = (sign * x, y, z)
                collection.objects.link(light)

        # End walls at both ends. The track passes through a round tunnel
        # portal; the platform end gets the service door from the reference.
        for end, y0, y1 in (("North", 38.98, 39.38), ("South", -39.38, -38.98)):
            wall = sbox(
                "SideEndWall_%s" % end, sign, ZZ_ARCADE_OUTER_X, 15.6, y0, y1, -0.8, 7.4, tile
            )
            cut = _arch_points(13.8, 3.2, -0.8, 1.25, 1.60)
            cut = [(sign * x, z) for x, z in cut]
            _cut(wall, cut, y0 - 0.1, y1 + 0.1, collection)

            face_y0 = y0 - 0.04 if end == "North" else y1 - 0.02
            face_y1 = y0 + 0.02 if end == "North" else y1 + 0.04
            arch = _arch_band_points(sign * 13.8, 1.25, 1.60, 0.18)
            _prism_xz(
                "SidePortalFrame_%s_%s" % (end, sfx), arch,
                face_y0, face_y1, black, collection,
            )
            _prism_xz(
                "SidePortalBrass_%s_%s" % (end, sfx),
                _arch_band_points(sign * 13.8, 1.25, 1.54, 0.05),
                face_y0, face_y1, brass, collection,
            )

            door_y0 = y0 - 0.02 if end == "North" else y1 - 0.01
            door_y1 = y0 + 0.02 if end == "North" else y1 + 0.01
            sbox(
                "SideEndDoor_%s" % end, sign, 8.7, 10.5,
                door_y0, door_y1, 0.0, 2.25, door_mat,
            )
            sbox(
                "SideEndDoorFrameL_%s" % end, sign, 8.58, 8.72,
                door_y0 - 0.01, door_y1 + 0.01, 0.0, 2.37, brass,
            )
            sbox(
                "SideEndDoorFrameR_%s" % end, sign, 10.48, 10.62,
                door_y0 - 0.01, door_y1 + 0.01, 0.0, 2.37, brass,
            )
            sbox(
                "SideEndDoorFrameT_%s" % end, sign, 8.58, 10.62,
                door_y0 - 0.01, door_y1 + 0.01, 2.25, 2.39, brass,
            )
            sbox(
                "SideEndWainscot_%s" % end, sign, ZZ_ARCADE_OUTER_X, 12.0,
                face_y0, face_y1, 0.0, 0.95, brown,
            )

        # Dark tunnel stubs beyond each end, visible through the portals.
        for end, y0, y1 in (("North", 39.44, 49.4), ("South", -49.4, -39.44)):
            sbox("SideTunnelFloor_%s" % end, sign, 12.2, 15.4, y0, y1, -0.72, -0.55, dark)
            sbox("SideTunnelCeiling_%s" % end, sign, 12.0, 15.6, y0, y1, 3.0, 3.25, dark)
            sbox("SideTunnelWallInner_%s" % end, sign, 12.0, 12.2, y0, y1, -0.72, 3.25, dark)
            sbox("SideTunnelWallOuter_%s" % end, sign, 15.4, 15.6, y0, y1, -0.72, 3.25, dark)
            cap_y0 = y1 - 0.1 if end == "North" else y0
            cap_y1 = y1 if end == "North" else y0 + 0.1
            sbox("SideTunnelCap_%s" % end, sign, 12.0, 15.6, cap_y0, cap_y1, -0.72, 3.25, dark)

    log("zz side halls: mirrored platforms, tracks, tunnels, and ceiling lights")


def build_zz_arcade(module_collection):
    """Replace the baked pointed arcade with a deep, tall arched passage.

    The baked bay wall lives at y=-3..3 and was cut with a Gothic arch. The
    old wall is removed and rebuilt as a 0.9 m deep arcade whose rounded
    opening rises to the vault instead of leaving a flat panel above it.
    """
    for name in (
        "StoneBand_baked7", "CreamUpper_baked7", "StoneFrame_baked7",
        "NicheBack7", "NicheLamp7", "Bracket7", "Bulb7", "LeftWall7",
        "RightWall7", "StoneBand7", "CreamUpper7", "Light13",
    ):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)

    cream = _material("Mat_arcade_cream", (0.93, 0.89, 0.81), 0.86)
    cream_bsdf = cream.node_tree.nodes.get("Principled BSDF")
    if cream_bsdf is not None:
        cream_bsdf.inputs["Emission Color"].default_value = (
            *[srgb_to_linear(c) for c in (0.93, 0.88, 0.78)], 1.0
        )
        cream_bsdf.inputs["Emission Strength"].default_value = 0.34
    brown = _material("Mat_arcade_marble", (0.235, 0.165, 0.125), 0.38, 0.03)
    black = _material("Mat_arcade_rib", (0.012, 0.011, 0.010), 0.32)
    brass = _material("Mat_arcade_brass", (0.56, 0.40, 0.16), 0.28, 0.8)
    recess = _material("Mat_arcade_recess", (0.050, 0.030, 0.020), 0.55)
    sconce = _glow_material("Mat_arcade_sconce", (1.0, 0.89, 0.72), 2.0)

    # Photo-matching arcade: a deep dark-marble surround under a cream,
    # black-ribbed spandrel. The opening is the lower round arch in the
    # reference, while the wall above carries the branching rib motif.
    inner_x = -ZZ_ARCADE_INNER_X
    outer_x = -ZZ_ARCADE_OUTER_X
    spring = ZZ_ARCH_SPRING
    half = ZZ_ARCH_HALF_WIDTH
    crown = ZZ_ARCH_CROWN
    arc = _elliptic_arch_curve(0.0, spring, half, crown)
    spandrel = [
        (-3.0, ZZ_ARCADE_WALL_TOP), (-3.0, spring)
    ] + arc + [
        (3.0, spring), (3.0, ZZ_ARCADE_WALL_TOP)
    ]
    _prism_yz("ArcadeSpandrel", spandrel, outer_x, inner_x, cream, module_collection)
    _box(
        "ArcadePier_L", outer_x, inner_x, -3.0, -2.4, 0.0,
        ZZ_ARCADE_WALL_TOP, cream, module_collection,
    )
    _box(
        "ArcadePier_R", outer_x, inner_x, 2.4, 3.0, 0.0,
        ZZ_ARCADE_WALL_TOP, cream, module_collection,
    )
    # Dark marble lining through the full 0.9 m reveal, as in the photo.
    _prism_yz(
        "ArcadeReveal",
        _elliptic_arch_band_points(0.0, spring, half - 0.02, crown - 0.02, 0.02),
        outer_x, inner_x, brown, module_collection,
    )
    _box(
        "ArcadeRevealJamb_L", outer_x, inner_x, -2.42, -2.38, 0.0, spring,
        brown, module_collection,
    )
    _box(
        "ArcadeRevealJamb_R", outer_x, inner_x, 2.38, 2.42, 0.0, spring,
        brown, module_collection,
    )

    # Broad dark-marble archivolt and jamb on the central-hall face, with a
    # thin cream fillet and black inner edge like the reference.
    for name, layer_half, layer_crown, band, material, x0, x1 in (
        ("ArcadeArch_Marble", 2.40, crown, 0.42, brown, inner_x, inner_x + 0.10),
        ("ArcadeArch_Cream", 2.415, crown + 0.015, 0.045, cream, inner_x, inner_x + 0.11),
        ("ArcadeArch_Black", 2.40, crown, 0.015, black, inner_x, inner_x + 0.12),
        ("ArcadeArch_Brass", 2.82, crown + 0.42, 0.02, brass, inner_x, inner_x + 0.09),
    ):
        _prism_yz(
            name,
            _elliptic_arch_band_points(0.0, spring, layer_half, layer_crown, band),
            x0, x1, material, module_collection,
        )

    for sign in (-1, 1):
        inner = sign * 2.40
        for suffix, offset0, offset1, material, depth in (
            ("Black", 0.00, 0.015, black, 0.12),
            ("Cream", 0.015, 0.06, cream, 0.11),
            ("Marble", 0.06, 0.42, brown, 0.10),
        ):
            a = inner + sign * offset0
            b = inner + sign * offset1
            _box(
                "ArcadeJamb_%s_%s" % ("L" if sign < 0 else "R", suffix),
                inner_x, inner_x + depth, min(a, b), max(a, b),
                0.0, spring, material, module_collection,
            )
        _box(
            "ArcadeJambBase_%s" % ("L" if sign < 0 else "R"),
            inner_x - 0.04, inner_x + 0.13,
            min(inner + sign * 0.04, inner + sign * 0.42),
            max(inner + sign * 0.04, inner + sign * 0.42),
            0.0, 0.34, brown, module_collection,
        )
        _box(
            "ArcadeJambBaseTrim_%s" % ("L" if sign < 0 else "R"),
            inner_x - 0.05, inner_x + 0.14,
            min(inner + sign * 0.04, inner + sign * 0.42),
            max(inner + sign * 0.04, inner + sign * 0.42),
            0.34, 0.39, brass, module_collection,
        )

    # Platform-side face of the same deep wall. The side halls see the same
    # dark-marble arch and black ribs on the outer face of the passage.
    for name, layer_half, layer_crown, band, material, x0, x1 in (
        ("ArcadeFlank_Marble", 2.40, crown, 0.42, brown, outer_x - 0.10, outer_x),
        ("ArcadeFlank_Cream", 2.415, crown + 0.015, 0.045, cream, outer_x - 0.11, outer_x),
        ("ArcadeFlank_Black", 2.40, crown, 0.015, black, outer_x - 0.12, outer_x),
        ("ArcadeFlank_Brass", 2.82, crown + 0.42, 0.02, brass, outer_x - 0.09, outer_x),
    ):
        _prism_yz(
            name,
            _elliptic_arch_band_points(0.0, spring, layer_half, layer_crown, band),
            x0, x1, material, module_collection,
        )

    for sign in (-1, 1):
        inner = sign * 2.40
        for suffix, offset0, offset1, material, depth in (
            ("Black", 0.00, 0.015, black, 0.12),
            ("Cream", 0.015, 0.06, cream, 0.11),
            ("Marble", 0.06, 0.42, brown, 0.10),
        ):
            a = inner + sign * offset0
            b = inner + sign * offset1
            _box(
                "ArcadeFlankJamb_%s_%s" % ("L" if sign < 0 else "R", suffix),
                outer_x - depth, outer_x, min(a, b), max(a, b),
                0.0, spring, material, module_collection,
            )
        _box(
            "ArcadeFlankJambBase_%s" % ("L" if sign < 0 else "R"),
            outer_x - 0.13, outer_x + 0.02,
            min(inner + sign * 0.04, inner + sign * 0.42),
            max(inner + sign * 0.04, inner + sign * 0.42),
            0.0, 0.34, brown, module_collection,
        )
        _box(
            "ArcadeFlankJambBaseTrim_%s" % ("L" if sign < 0 else "R"),
            outer_x - 0.14, outer_x + 0.03,
            min(inner + sign * 0.04, inner + sign * 0.42),
            max(inner + sign * 0.04, inner + sign * 0.42),
            0.34, 0.39, brass, module_collection,
        )

    for sign in (-1, 1):
        y0, y1 = sorted((sign * 2.4, sign * 3.0))
        suffix = "L" if sign < 0 else "R"
        _box(
            "ArcadeFlankPier_%s" % suffix,
            outer_x - 0.10, outer_x, y0, y1, 0.0, 4.8, brown, module_collection,
        )
        _box(
            "ArcadeFlankPierBase_%s" % suffix,
            outer_x - 0.13, outer_x + 0.01, y0, y1, 0.0, 0.32, brass,
            module_collection,
        )
        _box(
            "ArcadeFlankPierCap_%s" % suffix,
            outer_x - 0.13, outer_x + 0.01, y0, y1, 4.68, 4.82, brass,
            module_collection,
        )

    # Curved black ribs climb from the arch surround to the dark cornice,
    # matching the branching wall pattern in the station photographs.
    outer_half = half + 0.42
    outer_rise = (crown - spring) + 0.42
    rib_paths = []
    for y in (-2.55, -1.95, -1.35, -0.70, 0.0,
              0.70, 1.35, 1.95, 2.55):
        if abs(y) < outer_half:
            z0 = spring + outer_rise * math.sqrt(
                max(0.0, 1.0 - (y / outer_half) ** 2)
            ) + 0.06
        else:
            z0 = 0.80
        top_y = max(-2.92, min(2.92, y * 1.08))
        mid_z = z0 + (5.94 - z0) * 0.46
        rib_paths.append([
            (y, z0),
            (y * 1.015, z0 + (5.94 - z0) * 0.32),
            (top_y * 0.99, z0 + (5.94 - z0) * 0.72),
            (top_y, 5.94),
        ])
        branch_y = max(-2.92, min(2.92, top_y + (0.20 if y >= 0 else -0.20)))
        rib_paths.append([
            (y * 1.015, mid_z),
            (y * 1.04, mid_z + 0.34),
            (branch_y, 5.94),
        ])
    _ribbons_yz(
        "ArcadeRibs", rib_paths, inner_x, inner_x + 0.045, 0.062,
        black, module_collection,
    )
    _ribbons_yz(
        "ArcadeFlankRibs", rib_paths, outer_x - 0.045, outer_x, 0.062,
        black, module_collection,
    )

    # Dark stone cornice under the vault, with a narrow brass edge.
    _box(
        "ArcadeCornice", inner_x, inner_x + 0.16, -3.0, 3.0,
        5.70, 6.04, brown, module_collection,
    )
    _box(
        "ArcadeCorniceBrass", inner_x, inner_x + 0.18, -3.0, 3.0,
        5.64, 5.72, brass, module_collection,
    )

    # The central hall in the reference is symmetrical: the same arcade runs
    # down both sides. Mirror the completed left-hand arcade across x=0 so
    # the right-hand wall is a true reversed copy, not a different wall.
    for obj in list(module_collection.objects):
        if not obj.name.startswith("Arcade"):
            continue
        duplicate = obj.copy()
        duplicate.name = obj.name + "_R"
        module_collection.objects.link(duplicate)
        if obj.type == "MESH":
            duplicate.data = obj.data.copy()
            for vertex in duplicate.data.vertices:
                vertex.co.x = -vertex.co.x
            duplicate.data.flip_normals()
        elif obj.type == "LIGHT":
            duplicate.data = obj.data.copy()
            duplicate.location.x = -obj.location.x
        else:
            duplicate.location.x = -obj.location.x

    log("zz arcade: mirrored deep arches with marble surrounds and ribs")


def build_zz_bay_ornament(module_collection):
    black = _material("Mat_wall_rib", (0.012, 0.012, 0.011), 0.32)
    joint = _material("Mat_wall_joint", (0.28, 0.22, 0.16), 0.42)
    brass = _material("Mat_wall_brass", (0.55, 0.40, 0.16), 0.3, 0.75)

    # The baked bay arch frame came in as "StoneFrame" and no longer matches
    # the palette after the reference colour change; darken it explicitly.
    arch_frame = bpy.data.materials.get("StoneFrame")
    if arch_frame is not None and arch_frame.use_nodes:
        bsdf = arch_frame.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Base Color"].default_value = (0.045, 0.028, 0.018, 1.0)
            bsdf.inputs["Roughness"].default_value = 0.3

    # No track-side wall remains in the central hall; both sides now use the
    # mirrored arcade instead of stone panel joints.

    # Replace the flat saucer shade with the glass globe pendant in the
    # reference hall, and give it a brass collar.
    shade = bpy.data.objects.get("Shade7")
    if shade is not None:
        bpy.data.objects.remove(shade, do_unlink=True)
    globe_material = _glow_material("Mat_bay_globe", (1.0, 0.90, 0.74), 2.4)
    globe_bm = bmesh.new()
    bmesh.ops.create_uvsphere(
        globe_bm, u_segments=28, v_segments=18, radius=0.34,
        matrix=Matrix.Translation((0.0, 0.0, 6.14)),
    )
    globe_mesh = bpy.data.meshes.new("BayPendantGlobe")
    globe_bm.to_mesh(globe_mesh)
    globe_bm.free()
    globe = bpy.data.objects.new("BayPendantGlobe", globe_mesh)
    module_collection.objects.link(globe)
    globe_mesh.materials.append(globe_material)

    ring_bm = bmesh.new()
    bmesh.ops.create_cone(
        ring_bm, cap_ends=False, cap_tris=False, segments=32,
        radius1=0.365, radius2=0.365, depth=0.045,
        matrix=Matrix.Translation((0.0, 0.0, 6.14)),
    )
    ring_mesh = bpy.data.meshes.new("BayPendantCollar")
    ring_bm.to_mesh(ring_mesh)
    ring_bm.free()
    ring = bpy.data.objects.new("BayPendantCollar", ring_mesh)
    module_collection.objects.link(ring)
    ring_mesh.materials.append(brass)

    lamp = bpy.data.materials.get("Mat_lamp")
    if lamp is not None and lamp.use_nodes:
        bsdf = lamp.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Emission Color"].default_value = (1.0, 0.86, 0.66, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 1.7

    vault = bpy.data.materials.get("Mat_vault")
    if vault is not None and vault.use_nodes:
        bsdf = vault.node_tree.nodes.get("Principled BSDF")
        if bsdf is not None:
            bsdf.inputs["Emission Color"].default_value = (0.95, 0.94, 0.91, 1.0)
            bsdf.inputs["Emission Strength"].default_value = 0.45

    # One warm pendant light per module. Because this lives in the module
    # collection, all thirteen bays inherit it.
    data = bpy.data.lights.new("BayLampLight_Data", "POINT")
    data.energy = 80.0
    data.color = (1.0, 0.82, 0.62)
    data.shadow_soft_size = 0.35
    data.use_shadow = True
    light = bpy.data.objects.new("BayLampLight", data)
    light.location = (0.0, 0.0, 6.05)
    module_collection.objects.link(light)

    log("zz bay ornament: panel joints, globe pendants, lights")


def build_zz_end_zone(map_collection):
    scene = bpy.context.scene
    _clear_end_zone(map_collection)
    _archive_end_wall()

    collection = bpy.data.collections.new("EndZone")
    map_collection.children.link(collection)

    tile = _material("Mat_end_tile", (0.80, 0.72, 0.56), 0.74)
    white = _material("Mat_end_white", (0.95, 0.94, 0.90), 0.78)
    black = _material("Mat_black_stone", (0.014, 0.013, 0.012), 0.3, 0.15)
    marble = _material("Mat_marble_white", (0.80, 0.78, 0.72), 0.28)
    brown_marble = _material("Mat_marble_brown", (0.13, 0.065, 0.035), 0.22, 0.05)
    steel = _material("Mat_steel", (0.64, 0.65, 0.67), 0.24, 1.0)
    dark = _material("Mat_tunnel_dark", (0.022, 0.022, 0.025), 0.95)
    door_mat = _material("Mat_door_brown", (0.22, 0.11, 0.05), 0.58)
    door_panel = _material("Mat_door_panel", (0.30, 0.16, 0.075), 0.5)
    stair_mat = _material("Mat_stair_stone", (0.60, 0.55, 0.47), 0.48)
    medallion_mat = _material("Mat_medallion", (0.78, 0.72, 0.60), 0.42)
    cornice_mat = _material("Mat_cornice_gold", (0.58, 0.42, 0.16), 0.32, 0.65)
    brass_trim = _material("Mat_brass_trim", (0.62, 0.45, 0.18), 0.28, 0.8)
    vault_rib = _material("Mat_vault_rib", (0.86, 0.84, 0.78), 0.8)
    globe_mat = _glow_material("Mat_lamp_globe", (1.0, 0.93, 0.80), 3.2)

    brass = bpy.data.materials.get("Mat_brass")
    frame = bpy.data.materials.get("Mat_frame") or black
    ballast = bpy.data.materials.get("Mat_ballast")
    rail_mat = bpy.data.materials.get("Mat_rail")

    # 1. End wall: cream tile below, white vault cap above.
    tile_wall = _box(
        "EndWall_Tile", -7.0, 7.0, ZZ_WALL_FRONT, ZZ_WALL_FRONT + ZZ_WALL_T,
        -1.4, ZZ_TILE_TOP, tile, collection,
    )
    curve = _vault_profile()
    x_cut = 7.0 * math.sqrt(1.0 - 0.25 ** 2)
    lens = [(-x_cut, ZZ_TILE_TOP)]
    lens += [(x, z) for x, z in curve if z > ZZ_TILE_TOP and abs(x) < x_cut]
    lens.append((x_cut, ZZ_TILE_TOP))
    _prism_xz(
        "EndWall_White", lens, ZZ_WALL_FRONT, ZZ_WALL_FRONT + ZZ_WALL_T,
        white, collection,
    )

    stair_cut = _arch_points(
        ZZ_STAIR_CX, ZZ_STAIR_W, -1.5, ZZ_STAIR_SPRING, ZZ_STAIR_R
    )
    _cut(tile_wall, stair_cut, ZZ_END_Y - 0.2, ZZ_END_Y + 0.6, collection)

    # Continuous cornice at the tile / white joint, above both arches.
    _box(
        "EndWall_Cornice", -6.95, 6.95, 38.90, 39.02,
        ZZ_TILE_TOP, ZZ_TILE_TOP + 0.16, cornice_mat, collection,
    )
    _box(
        "EndWall_Cornice_Lip", -6.95, 6.95, 38.88, 38.90,
        ZZ_TILE_TOP - 0.05, ZZ_TILE_TOP, brass_trim, collection,
    )

    # Layered portal around the stairs: brown marble, cream stone, black
    # stone and a brass sightline, as in the Zhibek-Zholy stair photograph.
    for name, inner, band, material, y0, y1 in (
        ("StairSurround_Marble", 3.38, 0.12, brown_marble, 38.90, 39.00),
        ("StairSurround_Cream", 3.28, 0.10, tile, 38.92, 39.00),
        ("StairFrame_Black", 3.04, 0.24, black, 38.94, 39.44),
        ("StairFrame_Brass", 3.00, 0.04, brass_trim, 38.96, 39.00),
    ):
        _prism_xz(
            name,
            _arch_band_points(ZZ_STAIR_CX, ZZ_STAIR_SPRING, inner, band),
            y0, y1, material, collection,
        )

    for sign in (-1, 1):
        inner = ZZ_STAIR_CX + sign * ZZ_STAIR_R
        for suffix, offset0, offset1, material, y0, y1 in (
            ("Brass", 0.00, 0.04, brass_trim, 38.96, 39.00),
            ("Black", 0.04, 0.28, black, 38.94, 39.00),
            ("Cream", 0.28, 0.38, tile, 38.92, 39.00),
            ("Marble", 0.38, 0.50, brown_marble, 38.90, 39.00),
        ):
            a = inner + sign * offset0
            b = inner + sign * offset1
            _box(
                "StairJamb_%s_%s" % ("L" if sign < 0 else "R", suffix),
                min(a, b), max(a, b), y0, y1, 0.0, ZZ_STAIR_SPRING,
                material, collection,
            )
        _box(
            "StairJambBase_%s" % ("L" if sign < 0 else "R"),
            min(inner + sign * 0.05, inner + sign * 0.55),
            max(inner + sign * 0.05, inner + sign * 0.55),
            38.90, 39.00, 0.0, 0.34, black, collection,
        )

    # Tunnel portal gets the same stone and brass hierarchy.
    for name, inner, band, material, y0, y1 in (
        ("TunnelSurround_Marble", 1.94, 0.12, brown_marble, 38.90, 39.00),
        ("TunnelSurround_Cream", 1.86, 0.08, tile, 38.92, 39.00),
        ("TunnelFrame_Black", 1.72, 0.14, frame, 38.945, 39.345),
        ("TunnelFrame_Brass", 1.70, 0.02, brass_trim, 38.96, 39.00),
    ):
        _prism_xz(
            name,
            _arch_band_points(ZZ_TRACK_CX, ZZ_TRACK_SPRING, inner, band),
            y0, y1, material, collection,
        )
    for sign in (-1, 1):
        inner = ZZ_TRACK_CX + sign * ZZ_TRACK_R
        _box(
            "TunnelJamb_%s" % ("L" if sign < 0 else "R"),
            min(inner + sign * 0.04, inner + sign * 0.34),
            max(inner + sign * 0.04, inner + sign * 0.34),
            38.94, 39.00, -1.4, ZZ_TRACK_SPRING, black, collection,
        )

    # Marble wainscot on the solid end-wall piers, with a brass top edge.
    for i, (x0, x1) in enumerate(((-6.99, -5.80), (5.80, 6.99), (1.00, 1.23), (2.07, 2.39))):
        _box(
            "EndWall_Wainscot_%d" % i, x0, x1, 38.938, 39.00,
            0.0, 1.05, brown_marble, collection,
        )
        _box(
            "EndWall_WainscotTrim_%d" % i, x0, x1, 38.932, 39.00,
            1.05, 1.10, brass_trim, collection,
        )

    # Shallow cream-stone panel joints across the remaining wall faces.
    for i, x in enumerate((-6.50, -6.05)):
        _box(
            "EndWall_Joint_L%d" % i, x - 0.007, x + 0.007, 38.936, 39.00,
            1.12, 4.94, black, collection,
        )
    for i, x in enumerate((6.50, 6.05)):
        _box(
            "EndWall_Joint_R%d" % i, x - 0.007, x + 0.007, 38.936, 39.00,
            1.12, 4.94, black, collection,
        )
    for i, z in enumerate((2.15, 3.20, 4.25)):
        _box(
            "EndWall_Joint_LH%d" % i, -6.94, -5.86, 38.936, 39.00,
            z - 0.007, z + 0.007, black, collection,
        )
        _box(
            "EndWall_Joint_RH%d" % i, 5.86, 6.94, 38.936, 39.00,
            z - 0.007, z + 0.007, black, collection,
        )


    # Branching black ribs on the piers: the signature Zhibek-Zholy motif.
    for sign in (-1, 1):
        cx = -6.40 if sign < 0 else 6.40
        paths = (
            [(cx - 0.48 * sign, 1.12), (cx - 0.30 * sign, 2.10),
             (cx - 0.12 * sign, 3.10), (cx + 0.12 * sign, 4.00),
             (cx + 0.36 * sign, 4.66), (cx + 0.62 * sign, 4.98)],
            [(cx - 0.22 * sign, 1.12), (cx - 0.04 * sign, 2.20),
             (cx + 0.14 * sign, 3.20), (cx + 0.36 * sign, 4.10),
             (cx + 0.58 * sign, 4.70)],
            [(cx + 0.04 * sign, 1.12), (cx + 0.20 * sign, 2.30),
             (cx + 0.38 * sign, 3.30), (cx + 0.56 * sign, 4.18)],
        )
        for i, path in enumerate(paths):
            _ribbon_xz(
                "EndRib_%s%d" % ("L" if sign < 0 else "R", i + 1),
                path, 38.934, 39.00, 0.055, black, collection,
            )
        _ribbon_xz(
            "EndRib_%s_Branch" % ("L" if sign < 0 else "R"),
            [(cx - 0.12 * sign, 3.10), (cx - 0.38 * sign, 3.55),
             (cx - 0.55 * sign, 3.86)],
            38.934, 39.00, 0.045, black, collection,
        )

    # 2. Track tunnel stub, 10 m from the mouth.
    _box(
        "TunnelFloor", 2.4, 5.8, 39.0, 49.0, -1.4, -1.2,
        ballast, collection,
    )
    _box("TunnelWall_L", 2.2, 2.4, 39.0, 49.0, -1.4, 1.45, dark, collection)
    _box("TunnelWall_R", 5.8, 6.0, 39.0, 49.0, -1.4, 1.45, dark, collection)
    _loft_arch(
        "TunnelVault", 39.0, 49.0, ZZ_TRACK_CX, ZZ_TRACK_R, 0.2,
        lambda t: ZZ_TRACK_SPRING, dark, collection, rings=4,
    )
    _box("TunnelBack", 2.2, 6.0, 48.99, 49.19, -1.4, 3.35, dark, collection)
    for name, x in (("TunnelRail_L", 3.338), ("TunnelRail_R", 4.862)):
        _box(
            name, x - 0.05, x + 0.05, 39.0001, 49.0, -1.2, -1.05,
            rail_mat, collection,
        )
    for i, y in enumerate((41.5, 44.0, 46.5)):
        data = bpy.data.lights.new("TunnelLight_%02d" % (i + 1), "POINT")
        data.energy = 55.0
        data.color = (1.0, 0.72, 0.46)
        data.shadow_soft_size = 0.2
        light = bpy.data.objects.new("TunnelLight_%02d" % (i + 1), data)
        light.location = (4.1, y, 0.55)
        collection.objects.link(light)

    tunnel_lamp = _glow_material("Mat_tunnel_lamp", (1.0, 0.70, 0.42), 4.0)
    for i, y in enumerate((40.5, 43.0, 45.5, 48.0)):
        _box(
            "TunnelLamp_%02d" % (i + 1), 4.02, 4.18, y - 0.06, y + 0.06,
            2.98, 3.04, tunnel_lamp, collection,
        )

    # Double door on the pier between the two arches.
    _box("DoorBlock", 1.25, 2.05, 38.94, 39.02, 0.0, 2.5, tile, collection)
    _box("Door", 1.30, 2.00, 38.925, 38.945, 0.0, 2.10, door_mat, collection)
    _box("DoorFrame_L", 1.25, 1.30, 38.918, 38.945, 0.0, 2.15, brass_trim, collection)
    _box("DoorFrame_R", 2.00, 2.05, 38.918, 38.945, 0.0, 2.15, brass_trim, collection)
    _box("DoorFrame_Top", 1.25, 2.05, 38.918, 38.945, 2.10, 2.15, brass_trim, collection)
    for i, (z0, z1) in enumerate(((0.15, 1.00), (1.16, 1.96))):
        _box(
            "DoorPanel_%d" % i, 1.40, 1.90, 38.918, 38.925, z0, z1,
            door_panel, collection,
        )

    for i, x in enumerate((1.43, 1.87)):
        knob_bm = bmesh.new()
        bmesh.ops.create_uvsphere(
            knob_bm, u_segments=12, v_segments=8, radius=0.026,
            matrix=Matrix.Translation((x, 38.915, 1.05)),
        )
        knob_mesh = bpy.data.meshes.new("DoorKnob_%d" % i)
        knob_bm.to_mesh(knob_mesh)
        knob_bm.free()
        knob = bpy.data.objects.new("DoorKnob_%d" % i, knob_mesh)
        collection.objects.link(knob)
        knob_mesh.materials.append(brass)

    # 3. Staircase entrance and rising stairwell.
    stair_profile = [(39.0, 0.0)]
    y = 39.0
    z = 0.0
    for _ in range(8):
        z += 0.15
        stair_profile.append((y, z))
        y += 0.35
        stair_profile.append((y, z))
    stair_profile.append((y + 1.2, z))
    y += 1.2
    for _ in range(7):
        z += 0.15
        stair_profile.append((y, z))
        y += 0.35
        stair_profile.append((y, z))
    stair_profile.append((y + 1.2, z))
    y += 1.2
    stair_profile.append((y, 0.0))
    _prism_yz(
        "StairSteps", stair_profile, -5.31, 0.71, stair_mat, collection
    )

    for side, x0, x1 in (("L", -5.6, -5.3), ("R", 0.7, 1.0)):
        _box(
            "StairWall_%s_Marble" % side, x0, x1, 39.0, ZZ_STAIR_END,
            0.0, 2.5, marble, collection,
        )
        top0 = ZZ_WELL_SPRING
        top1 = ZZ_WELL_SPRING + ZZ_STAIR_RISE
        _prism_yz(
            "StairWall_%s_Cream" % side,
            [(39.0, 2.5), (39.0, top0), (ZZ_STAIR_END, top1), (ZZ_STAIR_END, 2.5)],
            x0, x1, tile, collection,
        )

    inner_l, inner_r = -5.3, 0.7
    strip_x = ((inner_l - 0.002, inner_l + 0.018), (inner_r - 0.018, inner_r + 0.002))
    for i, (sx0, sx1) in enumerate(strip_x):
        _box(
            "StairTrim_%d_Band" % i, sx0, sx1, 39.0, ZZ_STAIR_END,
            2.45, 2.55, black, collection,
        )
        for j, (sy0, sy1) in enumerate(((39.0, 39.08), (ZZ_STAIR_END - 0.08, ZZ_STAIR_END))):
            _box(
                "StairTrim_%d_End%d" % (i, j), sx0, sx1, sy0, sy1,
                0.0, 2.5, black, collection,
            )

    _loft_arch(
        "StairVault", 39.0, ZZ_STAIR_END, ZZ_STAIR_CX, ZZ_STAIR_R, 0.3,
        lambda t: ZZ_WELL_SPRING + ZZ_STAIR_RISE * t, white, collection,
        rings=18,
    )
    back_wall = _box(
        "StairBackWall", -5.6, 1.0, ZZ_STAIR_END - 0.01, ZZ_STAIR_END + 0.19,
        2.24, ZZ_WELL_SPRING + ZZ_STAIR_RISE + ZZ_STAIR_R, white, collection,
    )
    _cut(
        back_wall,
        _arch_points(-2.3, 2.4, 2.23, 3.40, 1.2),
        ZZ_STAIR_END - 0.12, ZZ_STAIR_END + 0.30, collection,
    )

    # A short, warm upper landing shows through the new opening instead of a
    # blank wall at the top of the flight.
    _box(
        "UpperLanding_Floor", -3.7, -0.9, ZZ_STAIR_END, 49.0, 2.22, 2.26,
        stair_mat, collection,
    )
    _box("UpperLanding_Wall_L", -3.7, -3.5, ZZ_STAIR_END, 49.0, 2.26, 4.9, tile, collection)
    _box("UpperLanding_Wall_R", -1.1, -0.9, ZZ_STAIR_END, 49.0, 2.26, 4.9, tile, collection)
    _box("UpperLanding_Back", -3.7, -0.9, 48.9, 49.1, 2.26, 4.9, tile, collection)
    _box("UpperLanding_Ceiling", -3.7, -0.9, ZZ_STAIR_END, 49.0, 4.9, 5.04, white, collection)
    _prism_xz(
        "UpperLanding_Frame",
        _arch_band_points(-2.3, 3.40, 1.2, 0.09),
        ZZ_STAIR_END - 0.06, ZZ_STAIR_END + 0.02, brass_trim, collection,
    )
    for sign in (-1, 1):
        inner = -2.3 + sign * 1.2
        _box(
            "UpperLanding_Jamb_%s" % ("L" if sign < 0 else "R"),
            min(inner, inner + sign * 0.09), max(inner, inner + sign * 0.09),
            ZZ_STAIR_END - 0.06, ZZ_STAIR_END + 0.02, 2.23, 3.40,
            brass_trim, collection,
        )
    for i, y in enumerate((47.0, 48.1)):
        data = bpy.data.lights.new("UpperLandingLight_%02d" % (i + 1), "POINT")
        data.energy = 150.0
        data.color = (1.0, 0.90, 0.76)
        data.shadow_soft_size = 0.3
        light = bpy.data.objects.new("UpperLandingLight_%02d" % (i + 1), data)
        light.location = (-2.3, y, 4.15)
        collection.objects.link(light)

    back_wash_data = bpy.data.lights.new("StairBackWash", "POINT")
    back_wash_data.energy = 320.0
    back_wash_data.color = (1.0, 0.94, 0.86)
    back_wash_data.shadow_soft_size = 0.4
    back_wash_data.use_shadow = False
    back_wash = bpy.data.objects.new("StairBackWash", back_wash_data)
    back_wash.location = (-2.3, 45.4, 8.3)
    collection.objects.link(back_wash)

    # Clock-like medallion on the white wall above the upper opening.
    _disc_xz("BackMedallion_Gold", -2.3, 6.45, 0.92, 46.60, 46.64, cornice_mat, collection)
    _disc_xz("BackMedallion_Field", -2.3, 6.45, 0.78, 46.585, 46.60, marble, collection)
    _disc_xz("BackMedallion_Centre", -2.3, 6.45, 0.16, 46.575, 46.585, black, collection)
    for i in range(12):
        angle = math.tau * i / 12.0
        x0 = -2.3 + 0.52 * math.cos(angle)
        z0 = 6.45 + 0.52 * math.sin(angle)
        x1 = -2.3 + 0.68 * math.cos(angle)
        z1 = 6.45 + 0.68 * math.sin(angle)
        _ribbon_xz(
            "BackMedallion_Tick_%02d" % i, [(x0, z0), (x1, z1)],
            46.575, 46.585, 0.035, black, collection,
        )

    def stair_spring(y):
        return ZZ_WELL_SPRING + ZZ_STAIR_RISE * (y - 39.0) / (ZZ_STAIR_END - 39.0)

    # Transverse ribs turn the plain white stair tunnel into the segmented
    # vault seen in the reference stair photograph.
    for i, y in enumerate((40.2, 41.6, 43.0, 44.4, 45.8, 46.55)):
        _loft_arch(
            "StairVaultRib_%02d" % (i + 1), y - 0.07, y + 0.07,
            ZZ_STAIR_CX, ZZ_STAIR_R - 0.08, 0.16,
            lambda t, yy=y: stair_spring(yy), vault_rib, collection, rings=1,
        )

    # Branching black ribs on both cream stair walls.
    rib_paths = (
        [(39.15, 2.62), (40.20, 2.88), (41.30, 3.28), (42.30, 3.76),
         (43.30, 4.30), (44.30, 4.88), (45.30, 5.45), (46.30, 6.00)],
        [(39.15, 3.02), (40.20, 3.28), (41.30, 3.68), (42.30, 4.16),
         (43.30, 4.70), (44.30, 5.28), (45.30, 5.85), (46.30, 6.40)],
        [(39.15, 3.42), (40.20, 3.68), (41.30, 4.08), (42.30, 4.56),
         (43.30, 5.10), (44.30, 5.68), (45.30, 6.25), (46.30, 6.78)],
    )
    for side, x0, x1 in (("L", -5.30, -5.255), ("R", 0.655, 0.70)):
        for i, path in enumerate(rib_paths):
            _ribbon_yz(
                "StairRib_%s%d" % (side, i + 1), path, x0, x1,
                0.05, black, collection,
            )
        _ribbon_yz(
            "StairRib_%s_BranchA" % side,
            [(42.30, 3.76), (41.55, 4.42), (41.05, 4.86)],
            x0, x1, 0.045, black, collection,
        )
        _ribbon_yz(
            "StairRib_%s_BranchB" % side,
            [(43.30, 4.30), (42.55, 4.98), (42.05, 5.42)],
            x0, x1, 0.045, black, collection,
        )

    # Thin brass joints across the lower marble dado.
    for side, x0, x1 in (("L", -5.30, -5.27), ("R", 0.67, 0.70)):
        for i, y in enumerate((40.8, 42.6, 44.4, 46.2)):
            _box(
                "StairDadoJoint_%s%d" % (side, i + 1), x0, x1,
                y - 0.007, y + 0.007, 0.16, 2.45, brass_trim, collection,
            )

    def rail_z(y):
        if y <= 41.8:
            return 0.9 + (2.1 - 0.9) * (y - 39.0) / 2.8
        if y <= 43.0:
            return 2.1
        if y <= 45.45:
            return 2.1 + (3.15 - 2.1) * (y - 43.0) / 2.45
        return 3.15

    def floor_z(y):
        if y <= 41.8:
            return min(1.2, (math.floor((y - 39.0) / 0.35) + 1) * 0.15)
        if y <= 43.0:
            return 1.2
        if y <= 45.45:
            return min(2.25, 1.2 + (math.floor((y - 43.0) / 0.35) + 1) * 0.15)
        return 2.25

    upper = [
        (39.0, 0.9), (41.8, 2.1), (43.0, 2.1), (45.45, 3.15), (46.65, 3.15),
    ]
    lower = [(y, z - 0.25) for y, z in upper]
    post_y = [39.4, 40.6, 41.8, 43.0, 44.2, 45.4, 46.5]
    posts = [(y, floor_z(y), rail_z(y)) for y in post_y]
    _handrail("Handrail_L", -5.22, upper, lower, posts, steel, collection)
    _handrail("Handrail_R", 0.62, upper, lower, posts, steel, collection)
    _handrail("Handrail_M", -2.3, upper, None, posts, steel, collection)

    # Hanging globes with brass collars, and their warm light sources.
    for i, y in enumerate((40.3, 43.0, 45.7)):
        spring = stair_spring(y)
        _pendant(
            "StairPendant_%02d" % (i + 1), ZZ_STAIR_CX, y,
            spring + ZZ_STAIR_R, spring + 1.45, globe_mat, brass_trim, collection,
        )
        data = bpy.data.lights.new("StairLight_%02d" % (i + 1), "POINT")
        data.energy = 420.0
        data.color = (1.0, 0.92, 0.80)
        data.shadow_soft_size = 0.28
        light = bpy.data.objects.new("StairLight_%02d" % (i + 1), data)
        light.location = (-2.3, y, spring + 1.45)
        collection.objects.link(light)

    # A broad, soft wash makes the stonework readable from the hall.
    wash_data = bpy.data.lights.new("EndZoneWash", "AREA")
    wash_data.energy = 700.0
    wash_data.color = (1.0, 0.93, 0.82)
    wash_data.shape = "RECTANGLE"
    wash_data.size = 10.0
    wash_data.size_y = 4.0
    wash = bpy.data.objects.new("EndZoneWash", wash_data)
    wash.location = (0.0, 33.0, 6.2)
    wash.rotation_euler = (Vector((0.0, 39.0, 2.2)) - wash.location).to_track_quat("-Z", "Y").to_euler()
    collection.objects.link(wash)

    # Point-light fallback for glTF, which cannot carry Blender area lights.
    point_data = bpy.data.lights.new("EndZonePoint", "POINT")
    point_data.energy = 260.0
    point_data.color = (1.0, 0.93, 0.82)
    point_data.shadow_soft_size = 0.5
    point_data.use_shadow = False
    point = bpy.data.objects.new("EndZonePoint", point_data)
    point.location = (0.0, 34.5, 4.8)
    collection.objects.link(point)

    # The central hall's stair is centred on x=0. A few parts of the stair
    # were laid out around the old side-hall centre (-2.3); move those parts
    # across, while leaving the portal/vault cut-outs already at x=0 alone.
    shift_prefixes = (
        "StairSteps", "StairWall", "StairTrim", "StairBackWall",
        "UpperLanding", "BackMedallion", "StairRib", "StairDadoJoint",
        "Handrail", "StairLight", "StairBackWash",
    )
    keep_in_place = (
        "StairVault", "StairPendant", "StairSurround", "StairFrame",
        "StairJamb",
    )
    for obj in collection.objects:
        if obj.name.startswith(shift_prefixes) and not obj.name.startswith(keep_in_place):
            obj.location.x += 2.3

    # This is the central hall, so drop the old track tunnel and the narrow
    # door that belonged to the side-hall layout.
    for obj in list(collection.objects):
        if obj.name.startswith(("Tunnel", "Door")):
            bpy.data.objects.remove(obj, do_unlink=True)
    for name in ("EndWall_Wainscot_2", "EndWall_Wainscot_3",
                 "EndWall_WainscotTrim_2", "EndWall_WainscotTrim_3"):
        obj = bpy.data.objects.get(name)
        if obj is not None:
            bpy.data.objects.remove(obj, do_unlink=True)

    log(
        "zz end zone: %d objects (layered wall, centred stair, pendants)"
        % len(collection.objects)
    )


# --- export ----------------------------------------------------------------


def realize_collection_instances():
    """Turn live collection instances into real objects for the GLB only.

    Blender's glTF exporter writes collection instances as empty nodes, so
    the runtime file would contain a single bay. The .blend on disk keeps the
    instances; this runs after opening it and is never saved back.
    """
    scene = bpy.context.scene
    instances = [
        o
        for o in scene.objects
        if o.instance_type == "COLLECTION" and o.instance_collection is not None
    ]
    if not instances:
        return 0

    names_at = {
        (round(o.location.x, 3), round(o.location.y, 3), round(o.location.z, 3)): o.name
        for o in instances
    }
    before = set(scene.objects)

    bpy.ops.object.select_all(action="DESELECT")
    for obj in instances:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = instances[0]
    bpy.ops.object.duplicates_make_real(use_hierarchy=True)

    # The operator adds copies next to the instance empties; drop the empties
    # and give each real copy its Bay_XX name back.
    created = [o for o in scene.objects if o not in before]
    for obj in instances:
        bpy.data.objects.remove(obj, do_unlink=True)
    for obj in created:
        if obj.parent is not None:
            continue
        key = (
            round(obj.location.x, 3),
            round(obj.location.y, 3),
            round(obj.location.z, 3),
        )
        if key in names_at:
            obj.name = names_at[key]

    log("realized %d collection instance(s) for export" % len(instances))
    return len(instances)


def export_glb(blend_path, out_path):
    bpy.ops.wm.open_mainfile(filepath=blend_path)
    # Replaced shell pieces live in unlinked archive collections. The glTF
    # exporter still includes those when they have fake users, so drop them
    # from this in-memory export copy only.
    for collection in list(bpy.data.collections):
        if not collection.name.startswith("_Replaced_"):
            continue
        for obj in list(collection.objects):
            bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.collections.remove(collection)
    realize_collection_instances()
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=out_path,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=True,
        export_animations=False,
        export_extras=False,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_normals=True,
        export_texcoords=True,
    )
    size = os.path.getsize(out_path) / (1024 * 1024)
    log("exported %s (%.2f MB)" % (os.path.relpath(out_path, PROJECT_DIR), size))


def export_station():
    export_glb(STATION_BLEND, os.path.join(EXPORT_DIR, "raiymbek_batyr_station.glb"))


def export_zz_hall():
    export_glb(ZZ_HALL_BLEND, os.path.join(EXPORT_DIR, "zz_hall.glb"))


# --- entry point -----------------------------------------------------------


ACTIONS = {
    "station": (build_station, export_station),
    "zz": (build_zz_hall, export_zz_hall),
}


def main():
    argv = sys.argv
    argv = argv[argv.index("--") + 1:] if "--" in argv else []
    if len(argv) < 2 or argv[0] not in ("build", "export"):
        print(
            "usage: blender -b --factory-startup --python maps/map_tools.py -- "
            "build|export station|zz|both",
            file=sys.stderr,
        )
        sys.exit(2)

    mode, target = argv[0], argv[1]
    targets = ["station", "zz"] if target == "both" else [target]
    if mode == "build":
        os.makedirs(EXPORT_DIR, exist_ok=True)
    for name in targets:
        if name not in ACTIONS:
            raise SystemExit("unknown map: " + name)
        build, export = ACTIONS[name]
        if mode == "build":
            build()
            export()
        else:
            export()
    log("done: %s %s" % (mode, target))


if __name__ == "__main__":
    main()
