# -*- coding: utf-8 -*-
"""Печём процедурные материалы Байконыра прямо в готовой сцене.

Панно, облицовка, своды, пол и видео-стена были процедурными нодами, а glTF
такие шейдеры не переносит: 20 материалов уезжали в GLB вообще без базового
цвета. Скрипт генерирует восемь тайловых PNG тем же кодом, что и полная
сборка (`bake_textures.py`), переподключает их, переводит метрические UV в
тайлы и сохраняет .blend с упакованными картинками.

Запуск:
    blender -b baiqonyr_station.blend --python apply_baked_textures.py
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bake_textures as bake

BLEND_PATH = os.path.join(HERE, "baiqonyr_station.blend")

bake.save_all_textures()
bake.apply_baked_textures()
bake.rescale_uvs()
bake.normalise_led_uvs()

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print("PATCHED", BLEND_PATH)
