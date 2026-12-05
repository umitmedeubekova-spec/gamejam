# -*- coding: utf-8 -*-
"""Пересобрать мрамор и плитку Алмалы в печёные текстуры.

Процедурные ноды (noise / wave / brick) в glTF не переносятся: материал уезжает
в игру вообще без цвета и читается как белая штукатурка. Этот скрипт берёт уже
собранную сцену `almaly_station.blend`, генерирует для этих материалов картинки
тем же кодом, что и `build_station.py`, переключает материалы на них и
проектирует UV, после чего сохраняет .blend со упакованными изображениями.

Запуск:
    blender -b almaly_station.blend --python apply_baked_textures.py
"""

import os
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_station as station

station.build_material_textures()
station.apply_baked_textures()
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=station.BLEND_PATH)
print("PATCHED", station.BLEND_PATH)
