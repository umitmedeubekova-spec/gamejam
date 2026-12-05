# -*- coding: utf-8 -*-
"""Render the Alatau station interior views on the NVIDIA GPU.

Opens alatau_station.blend and renders five camera views into renders/.
Run: prime-run blender --background --python render_views.py
"""

import bpy
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from gpu_setup import setup_gpu

BLEND_PATH = os.path.join(HERE, "alatau_station.blend")
RENDER_DIR = os.path.join(HERE, "renders")
LOG_PATH = os.path.join(RENDER_DIR, "render_log.txt")

ENGINE = "CYCLES"          # "CYCLES" for final, "EEVEE" for a quick preview
SAMPLES = 128
RES_X = 1920
RES_Y = 1080
CAMERA_NAMES = ["cam_01", "cam_02", "cam_03", "cam_04", "cam_05"]


def open_scene():
    if not os.path.exists(BLEND_PATH):
        raise RuntimeError("Файл не найден: " + BLEND_PATH)
    bpy.ops.wm.open_mainfile(filepath=BLEND_PATH)
    print("Сцена открыта: " + BLEND_PATH)


def setup_render(compute_type):
    scene = bpy.context.scene
    if ENGINE == "CYCLES":
        scene.render.engine = "CYCLES"
        scene.cycles.device = "GPU"
        scene.cycles.samples = SAMPLES
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.02
        scene.cycles.use_denoising = True
        if compute_type == "OPTIX":
            scene.cycles.denoiser = "OPTIX"
        else:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
        settings = scene.cycles
    else:
        scene.render.engine = "BLENDER_EEVEE"
        settings = scene.eevee
        if hasattr(settings, "taa_render_samples"):
            settings.taa_render_samples = 32
    scene.render.resolution_x = RES_X
    scene.render.resolution_y = RES_Y
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    print("Движок: " + ENGINE + ", сэмплов: %d" % SAMPLES)
    print("Разрешение: %d x %d" % (RES_X, RES_Y))


def render_all(compute_type):
    scene = bpy.context.scene
    if not os.path.isdir(RENDER_DIR):
        os.makedirs(RENDER_DIR)
    lines = []
    lines.append("device: NVIDIA GeForce RTX 4050 Laptop GPU")
    lines.append("compute type: " + compute_type)
    lines.append("engine: " + ENGINE + ", samples: %d" % SAMPLES)
    lines.append("resolution: %d x %d" % (RES_X, RES_Y))
    lines.append("")
    total_start = time.time()
    for name in CAMERA_NAMES:
        camera = bpy.data.objects.get(name)
        if camera is None:
            raise RuntimeError("Камера не найдена: " + name)
        scene.camera = camera
        path = os.path.join(RENDER_DIR, name + ".png")
        scene.render.filepath = path
        start = time.time()
        print("Рендер: " + name)
        bpy.ops.render.render(write_still=True)
        seconds = time.time() - start
        print("  готово за %.1f с" % seconds)
        lines.append("%s.png %.1f s" % (name, seconds))
    total = time.time() - total_start
    lines.append("")
    lines.append("total %.1f s" % total)
    with open(LOG_PATH, "w", encoding="utf-8") as handle:
        for line in lines:
            handle.write(line + "\n")
    print("Общее время рендера: %.1f с" % total)
    print("Журнал: " + LOG_PATH)


def main():
    open_scene()
    compute_type = setup_gpu()
    setup_render(compute_type)
    render_all(compute_type)


if __name__ == "__main__":
    main()
