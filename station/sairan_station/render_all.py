#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render every camera of the "Sairan" station on the discrete GPU.

Usage:
    blender -b sairan_station.blend -P render_all.py -- [--samples=160]
            [--views=CAM_Ref01,CAM_Ref06] [--quick]

Writes renders/<name>.png, renders/render_log.txt and appends the GPU info to
renders/gpu_log.txt.  The plan view hides ceilings/lights, the section view
cuts every mesh at Y = 0 and fills the cut with a neutral grey material.
"""

import math
import os
import sys
import time

import bpy
import bmesh
from mathutils import Matrix

ROOT = os.path.dirname(os.path.abspath(__file__))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import gpu_setup
RENDER_DIR = os.path.join(ROOT, "renders")

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
QUICK = "--quick" in ARGS
SAMPLES = 40 if QUICK else 128
WANTED = []
for arg in ARGS:
    if arg.startswith("--samples="):
        SAMPLES = int(arg.split("=", 1)[1])
    if arg.startswith("--views="):
        WANTED = [v.strip() for v in arg.split("=", 1)[1].split(",") if v.strip()]

VIEWS = [
    ("CAM_Ref01", "ref_01_stair_top.png"),
    ("CAM_Ref02", "ref_02_mural_wall.png"),
    ("CAM_Ref03", "ref_03_platform_axis.png"),
    ("CAM_Ref04", "ref_04_gallery_columns.png"),
    ("CAM_Ref05", "ref_05_stairs.png"),
    ("CAM_Ref06", "ref_06_from_stairs.png"),
    ("CAM_Lift_Side", "view_10_lift_side.png"),
    ("CAM_Overview", "view_07_overview.png"),
    ("CAM_Plan_Top", "view_08_plan.png"),
    ("CAM_Section", "view_09_section.png"),
]


def section_fill_material():
    mat = bpy.data.materials.get("M_Section_Fill")
    if mat is None:
        mat = bpy.data.materials.new("M_Section_Fill")
        mat.use_nodes = True
        mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.27, 0.26, 0.24, 1)
        mat.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.88
    return mat


def build_section_cut():
    fill = section_fill_material()
    originals, cuts = [], []
    for obj in list(bpy.data.objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        data = obj.data.copy()
        data.transform(obj.matrix_world)
        bm = bmesh.new()
        bm.from_mesh(data)
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], dist=1e-5,
                               plane_co=(0.0, 0.0, 0.0), plane_no=(0.0, 1.0, 0.0),
                               clear_inner=True, clear_outer=False)
        boundary = [edge for edge in bm.edges if edge.is_boundary]
        faces = []
        if boundary:
            try:
                faces = bmesh.ops.holes_fill(bm, edges=boundary, sides=0).get("faces", [])
            except Exception:
                bmesh.ops.triangle_fill(bm, use_beauty=True, use_dissolve=False, edges=boundary)
        if faces:
            data.materials.append(fill)
            index = len(data.materials) - 1
            for face in faces:
                face.material_index = index
        bm.to_mesh(data)
        bm.free()
        cut = obj.copy()
        cut.data = data
        cut.matrix_world = Matrix.Identity(4)
        cut.name = "CUT_" + obj.name
        bpy.context.scene.collection.objects.link(cut)
        obj.hide_render = True
        originals.append(obj)
        cuts.append(cut)
    return originals, cuts


def add_section_light():
    """Soft frontal fill so the section reads like an architectural drawing."""
    data = bpy.data.lights.new("LIGHT_SectionFill", "AREA")
    data.shape = "RECTANGLE"
    data.size = 18.0
    data.size_y = 9.0
    data.energy = 2500.0
    data.color = (1.0, 0.97, 0.93)
    obj = bpy.data.objects.new("LIGHT_SectionFill", data)
    obj.location = (0.0, -9.0, 3.6)
    obj.rotation_euler = (math.radians(90.0), 0.0, 0.0)
    obj.visible_camera = False
    bpy.context.scene.collection.objects.link(obj)
    return obj


def clear_section_cut(originals, cuts):
    for cut in cuts:
        mesh = cut.data
        bpy.data.objects.remove(cut, do_unlink=True)
        if mesh.users == 0:
            bpy.data.meshes.remove(mesh)
    for obj in originals:
        obj.hide_render = False


def main():
    scene = bpy.context.scene
    os.makedirs(RENDER_DIR, exist_ok=True)
    gpu_setup.setup_gpu(scene)
    scene.cycles.samples = SAMPLES
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 960 if QUICK else 1920
    scene.render.resolution_y = 540 if QUICK else 1080
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"

    views = [v for v in VIEWS if not WANTED or v[0] in WANTED]
    log = ["Blender %s, Cycles %s, samples %d, %dx%d" % (
        bpy.app.version_string, scene.cycles.device, SAMPLES,
        scene.render.resolution_x, scene.render.resolution_y)]
    plan_light = bpy.data.objects.get("LIGHT_Plan_Top")

    for cam_name, filename in views:
        camera = bpy.data.objects.get(cam_name)
        if camera is None:
            log.append("MISSING CAMERA: %s" % cam_name)
            continue
        hidden = []
        if cam_name == "CAM_Plan_Top":
            for obj in bpy.data.objects:
                if obj.type == "MESH" and (obj.name.startswith("CEIL_") or
                                           obj.name.startswith("ROOF_SLAB") or
                                           obj.name.startswith("LIGHT_")):
                    obj.hide_render = True
                    hidden.append(obj)
            if plan_light:
                plan_light.hide_render = False
        originals, cuts = ([], [])
        section_light = None
        if cam_name == "CAM_Section":
            originals, cuts = build_section_cut()
            section_light = add_section_light()
        scene.camera = camera
        scene.render.filepath = os.path.join(RENDER_DIR, filename)
        started = time.time()
        bpy.ops.render.render(write_still=True)
        elapsed = time.time() - started
        for obj in hidden:
            obj.hide_render = False
        if plan_light:
            plan_light.hide_render = True
        if section_light is not None:
            bpy.data.objects.remove(section_light, do_unlink=True)
        if cuts:
            clear_section_cut(originals, cuts)
        entry = "%-14s -> %-28s %6.1f s" % (cam_name, filename, elapsed)
        print(entry)
        log.append(entry)

    with open(os.path.join(RENDER_DIR, "render_log.txt"), "w", encoding="utf-8") as handle:
        handle.write("\n".join(log) + "\n")


if __name__ == "__main__":
    main()
