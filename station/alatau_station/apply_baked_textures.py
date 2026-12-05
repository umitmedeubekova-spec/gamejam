# -*- coding: utf-8 -*-
"""Печём процедурные материалы Алатау прямо в готовой сцене.

Мрамор, гранитный пол и керамика были нодами Wave/Noise/Brick по объектным
координатам с нодой Mapping - glTF такое не переносит, семь материалов
уезжали без базового цвета. Скрипт генерирует четыре тайла по 1.2 м тем же
кодом, что и полная сборка (`bake_textures.py`), переподключает материалы,
раздаёт UV плоской проекцией и сохраняет .blend с упакованными картинками.

Запуск:
    blender -b alatau_station.blend --python apply_baked_textures.py
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bake_textures as bake

BLEND_PATH = os.path.join(HERE, "alatau_station.blend")

bake.save_all_textures()
bake.apply_baked_textures()
bake.assign_baked_uvs()

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print("PATCHED", BLEND_PATH)
