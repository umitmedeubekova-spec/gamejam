#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Geometry check renders (no path tracing): Workbench solid + wireframe of the
lift core / bridge zone, from CAM_Ref06 and CAM_Lift_Side.

Usage:
    blender -b sairan_station.blend -P check_solid.py

Writes renders/solid_ref06.png, solid_lift_side.png, wire_ref06.png,
wire_lift_side.png.
"""

import os

import bpy

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "renders")

VIEWS = (("CAM_Ref06", "ref06"), ("CAM_Lift_Side", "lift_side"))


def setup_workbench(shading):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "SINGLE"
    scene.display.shading.single_color = (0.78, 0.78, 0.78)
    scene.display.shading.show_shadows = True
    scene.display.shading.show_cavity = True
    scene.display.shading.cavity_type = "BOTH"
    scene.display.shading.show_object_outline = shading == "WIREFRAME"
    scene.display.shading.show_xray = shading == "WIREFRAME"
    scene.display.shading.xray_alpha = 0.35
    scene.display.shading.type = shading


def main():
    os.makedirs(OUT, exist_ok=True)
    for shading, prefix in (("SOLID", "solid"), ("WIREFRAME", "wire")):
        setup_workbench(shading)
        for cam_name, short in VIEWS:
            camera = bpy.data.objects.get(cam_name)
            if camera is None:
                print("missing camera", cam_name)
                continue
            bpy.context.scene.camera = camera
            path = os.path.join(OUT, "%s_%s.png" % (prefix, short))
            bpy.context.scene.render.filepath = path
            bpy.ops.render.render(write_still=True)
            print("wrote", path)


if __name__ == "__main__":
    main()
