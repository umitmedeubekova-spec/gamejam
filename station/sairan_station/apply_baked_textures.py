# -*- coding: utf-8 -*-
"""Печём процедурные материалы Сайрана прямо в готовой сцене.

Девять материалов (бетон, полы, тактильная линия, балка потолка) строились
как Noise -> Ramp -> Base Color и уезжали в GLB без цвета. Скрипт генерирует
девять тайлов по 2 м тем же кодом, что и полная сборка (`bake_textures.py`),
переключает материалы на картинки, проецирует слой `UV_Mottle` и заодно
сводит байт-в-байт одинаковые картинки (dark_brown был размножен на 20 копий).

Запуск:
    blender -b sairan_station.blend --python apply_baked_textures.py
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bake_textures as bake

BLEND_PATH = os.path.join(HERE, "sairan_station.blend")

bake.save_all_textures()
bake.apply_baked_textures()
bake.assign_mottle_uvs()
bake.assign_textured_uvs()
bake.dedupe_images()

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print("PATCHED", BLEND_PATH)
