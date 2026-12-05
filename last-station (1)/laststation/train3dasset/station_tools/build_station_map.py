import bpy
import json
import os
import sys
from mathutils import Vector

# Blender helper: turns one authored station .blend into a Godot-ready GLB map.
#
#   blender -b <station>.blend --python station_tools/build_station_map.py -- <out_dir> <slug>
#
# It keeps the visual meshes, duplicates all reachable solid geometry as
# `*-col` collision meshes, adds platform-edge guards and a pit floor, and
# writes a metadata JSON with the platform spawn point.

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT_DIR = ARGS[0] if ARGS else "/tmp"
SLUG = ARGS[1] if len(ARGS) > 1 else "station"
os.makedirs(OUT_DIR, exist_ok=True)

COLLISION_MAT = bpy.data.materials.get("Collision_Invisible") or bpy.data.materials.new("Collision_Invisible")
COLLISION_MAT.use_nodes = True
COLLISION_MAT.diffuse_color = (0.0, 0.0, 0.0, 0.0)
if COLLISION_MAT.node_tree:
    for node in COLLISION_MAT.node_tree.nodes:
        if node.type == "BSDF_PRINCIPLED":
            node.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
            node.inputs["Alpha"].default_value = 0.0
COLLISION_MAT.surface_render_method = "BLENDED"

# Objects that are decorative, transparent, or above the player's reach.
SKIP_PARTS = (
    "medallion", "border", "carpet", "glass", "window", "screen", "led",
    "lamp", "light", "bulb", "sign", "text", "vault", "ceiling", "roof",
    "wire", "cable", "dust", "sprite",
)
# Solid architecture / furniture that always gets a collision copy, even if its
# name does not match the generic test below.
FORCE_PARTS = (
    "wall", "pylon", "column", "pillar", "bench", "platform", "floor",
    "stair", "step", "ramp", "escal", "rail", "slab", "edge", "plinth",
)

collision_parent = bpy.data.objects.new("Collision", None)
bpy.context.scene.collection.objects.link(collision_parent)

collision_objects = []


def world_aabb(obj):
    corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    mn = Vector((min(v.x for v in corners), min(v.y for v in corners), min(v.z for v in corners)))
    mx = Vector((max(v.x for v in corners), max(v.y for v in corners), max(v.z for v in corners)))
    return mn, mx


def make_collision_mesh(name, vertices, faces, source_material=None):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    obj.data.materials.append(COLLISION_MAT)
    obj.parent = collision_parent
    bpy.context.scene.collection.objects.link(obj)
    collision_objects.append(obj)
    return obj


def make_box(name, mn, mx):
    x0, y0, z0 = mn
    x1, y1, z1 = mx
    verts = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    faces = [
        (0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1),
        (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0),
    ]
    return make_collision_mesh(name, verts, faces)


def duplicate_for_collision(obj):
    dup = obj.copy()
    dup.data = obj.data.copy()
    dup.name = obj.name + "-col"
    dup.data.name = dup.name
    dup.data.materials.clear()
    dup.data.materials.append(COLLISION_MAT)
    dup.parent = collision_parent
    bpy.context.scene.collection.objects.link(dup)
    collision_objects.append(dup)
    return dup


# --- visual mesh collection -------------------------------------------------
mesh_objects = []
platform_slabs = []
floor_candidates = []
DECOR = (
    "edge", "border", "stone", "center", "centre", "face", "corridor",
    "tactile", "marking", "stripe", "nosing", "skirting", "stair",
    "ornament", "darkband", "medallion", "carpet", "gallery", "endzone",
)
for obj in list(bpy.context.scene.objects):
    if obj.type != "MESH" or obj.name.endswith("-col"):
        continue
    if obj.hide_render or obj.hide_get():
        continue
    name = obj.name.lower()
    mn, mx = world_aabb(obj)
    if mx.x - mn.x <= 0.0001 and mx.y - mn.y <= 0.0001:
        continue
    mesh_objects.append(obj)
    if any(part in name for part in DECOR):
        continue
    if "floor" not in name and "platform" not in name:
        continue
    top = mx.z
    thickness = mx.z - mn.z
    area = (mx.x - mn.x) * (mx.y - mn.y)
    if area < 30.0 or top < -0.5 or top > 1.3 or thickness <= 0.0:
        continue
    score = area * (1.0 + min(thickness, 1.0))
    floor_candidates.append((score, obj, mn, mx))

if floor_candidates:
    floor_candidates.sort(key=lambda item: item[0], reverse=True)
    score, obj, mn, mx = floor_candidates[0]
    platform_slabs.append((obj, mn, mx))
    primary_area = (mx.x - mn.x) * (mx.y - mn.y)
    for other_score, other, omn, omx in floor_candidates[1:]:
        oname = other.name.lower()
        oarea = (omx.x - omn.x) * (omx.y - omn.y)
        if "platform" in oname and oarea > primary_area * 0.35:
            platform_slabs.append((other, omn, omx))

# Fallback: take the largest horizontal surface near floor level.
if not platform_slabs:
    best = None
    best_area = 0.0
    for obj in mesh_objects:
        mn, mx = world_aabb(obj)
        area = (mx.x - mn.x) * (mx.y - mn.y)
        if area > best_area and abs(mx.z) < 0.3 and (mx.z - mn.z) < 1.5:
            best = (obj, mn, mx)
            best_area = area
    if best is not None:
        platform_slabs.append(best)

print("PLATFORM_SLABS", len(platform_slabs))
for obj, mn, mx in platform_slabs:
    print("  SLAB", obj.name, mn, mx)

# --- collision copies -------------------------------------------------------
for obj in mesh_objects:
    name = obj.name.lower()
    if any(part in name for part in SKIP_PARTS):
        continue
    mn, mx = world_aabb(obj)
    # Anything entirely above head height cannot be reached by the player.
    if mn.z > 2.5:
        continue
    # Only duplicate things that are clearly solid or in the force list. This
    # keeps the collision body count sane on decorative geometry.
    if not any(part in name for part in FORCE_PARTS) and (mx.z - mn.z) < 0.08:
        continue
    duplicate_for_collision(obj)

# --- platform edge guards ---------------------------------------------------
# The authored edge stones sit at floor level; add invisible 1.2 m guards so a
# player cannot walk off the platform into the track pit.
guard_count = 0
for obj, mn, mx in platform_slabs:
    dx = mx.x - mn.x
    dy = mx.y - mn.y
    long_axis_x = dx >= dy
    if long_axis_x:
        long_len = dx
        for edge_y in (mn.y, mx.y):
            gx0, gx1 = mn.x, mx.x
            gy0 = edge_y - 0.08
            gy1 = edge_y + 0.08
            gz0 = mx.z
            gz1 = mx.z + 1.2
            make_box("PlatformEdgeGuard_%d-col" % guard_count,
                     (gx0, gy0, gz0), (gx1, gy1, gz1))
            guard_count += 1
    else:
        for edge_x in (mn.x, mx.x):
            gx0 = edge_x - 0.08
            gx1 = edge_x + 0.08
            gy0, gy1 = mn.y, mx.y
            gz0 = mx.z
            gz1 = mx.z + 1.2
            make_box("PlatformEdgeGuard_%d-col" % guard_count,
                     (gx0, gy0, gz0), (gx1, gy1, gz1))
            guard_count += 1

# --- pit floor --------------------------------------------------------------
all_mn = Vector((1e9, 1e9, 1e9))
all_mx = Vector((-1e9, -1e9, -1e9))
for obj in mesh_objects:
    mn, mx = world_aabb(obj)
    all_mn = Vector((min(all_mn.x, mn.x), min(all_mn.y, mn.y), min(all_mn.z, mn.z)))
    all_mx = Vector((max(all_mx.x, mx.x), max(all_mx.y, mx.y), max(all_mx.z, mx.z)))
if all_mn.x < all_mx.x:
    make_box("TrackPitFloor-col",
             (all_mn.x, all_mn.y, all_mn.z - 0.05),
             (all_mx.x, all_mx.y, all_mn.z + 0.10))

# --- spawn marker -----------------------------------------------------------
spawn = Vector((0.0, 0.0, 0.0))
if platform_slabs:
    # Largest platform slab wins.
    best = max(platform_slabs, key=lambda item: (item[2].x - item[1].x) * (item[2].y - item[1].y))
    _, mn, mx = best
    # Sample across the short axis and keep clear of benches, pylons and other
    # low obstacles. The player capsule needs roughly half a metre of air.
    if (mx.x - mn.x) >= (mx.y - mn.y):
        long_axis_x = True
        short_min, short_max = mn.y, mx.y
        long_value = (mn.x + mx.x) * 0.5
    else:
        long_axis_x = False
        short_min, short_max = mn.x, mx.x
        long_value = (mn.y + mx.y) * 0.5
    obstacle_boxes = []
    for obj in mesh_objects:
        n = obj.name.lower()
        if any(part in n for part in ("bench", "pylon", "column", "pillar", "stair", "wall", "rail", "bin", "lift", "plinth", "core", "escal", "machine", "kiosk")):
            omn, omx = world_aabb(obj)
            if omn.z < mx.z + 1.6:
                obstacle_boxes.append((omn, omx))
    best_point = None
    best_score = 1e9
    steps = 21
    for i in range(steps):
        s = short_min + (short_max - short_min) * (i + 0.5) / steps
        px = long_value if long_axis_x else s
        py = s if long_axis_x else long_value
        px = min(max(px, mn.x + 0.8), mx.x - 0.8)
        py = min(max(py, mn.y + 0.8), mx.y - 0.8)
        blocked = False
        for omn, omx in obstacle_boxes:
            if omn.x - 0.45 <= px <= omx.x + 0.45 and omn.y - 0.45 <= py <= omx.y + 0.45:
                blocked = True
                break
        if blocked:
            continue
        score = abs(s - (short_min + short_max) * 0.5)
        if score < best_score:
            best_score = score
            best_point = (px, py)
    if best_point is None:
        best_point = ((mn.x + mx.x) * 0.5, (mn.y + mx.y) * 0.5)
    spawn = Vector((best_point[0], best_point[1], max(mx.z + 0.05, 0.05)))
spawn_obj = bpy.data.objects.new("PlayerSpawn", None)
spawn_obj.empty_display_size = 0.4
spawn_obj.location = spawn
spawn_obj.parent = collision_parent
bpy.context.scene.collection.objects.link(spawn_obj)
print("SPAWN", spawn)

# --- export -----------------------------------------------------------------
glb_path = os.path.join(OUT_DIR, SLUG + ".glb")
bpy.ops.export_scene.gltf(
    filepath=glb_path,
    export_format="GLB",
    use_selection=False,
    # Boolean helpers (Cutter_*) live in the station scene with hide_render
    # set; without these flags they ride along into the GLB as huge blocks
    # that swallow the hall (Baiqonyr had six of them).
    use_visible=True,
    use_renderable=True,
    export_cameras=False,
    export_lights=False,
    export_apply=True,
    export_extras=True,
)

# Convert Blender Z-up to Godot Y-up for the metadata spawn point.
meta = {
    "slug": SLUG,
    "source": bpy.data.filepath,
    "glb": glb_path,
    "godot_spawn": [spawn.x, spawn.z, -spawn.y],
    "bounds_blender_min": [all_mn.x, all_mn.y, all_mn.z],
    "bounds_blender_max": [all_mx.x, all_mx.y, all_mx.z],
    "platform_slabs": len(platform_slabs),
    "edge_guards": guard_count,
    "collision_meshes": len(collision_objects),
}
with open(os.path.join(OUT_DIR, SLUG + ".json"), "w", encoding="utf-8") as f:
    json.dump(meta, f, ensure_ascii=False, indent=2)
print("EXPORTED", glb_path)
print("META", json.dumps(meta, ensure_ascii=False))
