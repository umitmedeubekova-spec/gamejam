# -*- coding: utf-8 -*-
"""Пересобрать текстуры Абая и переключить камень на печёные картинки.

Пилоны, капители, бронза и панно были процедурными нодами (Noise + Wave), а
glTF такие шейдеры не переносит: материалы уезжали в игру без цвета. Вдобавок
картинки пола, фриза и тактильной плитки в `textures/` отсутствовали, поэтому в
GLB не было вообще ни одной текстуры.

Скрипт генерирует все семь картинок тем же кодом, что и
`build_abay_station.py`, переподключает их, раздаёт UV и сохраняет .blend с
упакованными изображениями.

Запуск:
    blender -b abay_station.blend --python apply_baked_textures.py
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_abay_station as station

station.save_floor_texture()
station.save_frieze_texture()
station.save_tactile_texture()
station.save_material_textures()

# The floor, frieze and tactile images were in the .blend as broken file links,
# so they have to be read back from the freshly written PNGs.
for image in bpy.data.images:
    if image.source == "FILE" and image.packed_file is None:
        image.reload()

station.apply_baked_textures()
station.assign_baked_uvs()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=station.BLEND_PATH, compress=True)
print("PATCHED", station.BLEND_PATH)
