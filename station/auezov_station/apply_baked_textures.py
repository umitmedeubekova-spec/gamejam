# -*- coding: utf-8 -*-
"""Печём каменные материалы Ауэзова прямо в готовой сцене.

Известняк стен, светлый камень и гранитный пол были нодами Brick + Noise и
уезжали в GLB без базового цвета. Скрипт генерирует три тайла тем же кодом,
что и полная сборка (`bake_textures.py`), переключает материалы на картинки,
проецирует отдельный слой `UV_Stone` и сохраняет .blend с упакованными
изображениями. UV мозаики, фриза, розеток и орнамента пола не трогаются.

Запуск:
    blender -b auezov_station.blend --python apply_baked_textures.py
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import bake_textures as bake

BLEND_PATH = os.path.join(HERE, "auezov_station.blend")

bake.save_all_textures()
bake.apply_baked_textures()
bake.assign_stone_uvs()

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH, compress=True)
print("PATCHED", BLEND_PATH)
