#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Independent dimension check for the "Sairan" station model.

Usage:
    blender -b sairan_station.blend -P check_dimensions.py

Measures the real geometry (world bounding boxes, no modifiers) and writes a
Russian report to dimensions_check.txt next to this script.
"""

import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, "dimensions_check.txt")

lines = []
results = []


def bounds(name):
    obj = bpy.data.objects.get(name)
    if obj is None or obj.type != "MESH":
        return None
    xs, ys, zs = [], [], []
    for corner in obj.bound_box:
        point = obj.matrix_world @ Vector(corner)
        xs.append(point.x)
        ys.append(point.y)
        zs.append(point.z)
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))


def check(label, value, expected, tol, tag):
    good = abs(value - expected) <= tol
    results.append(good)
    lines.append("[%s] %-44s %9.3f м   ожидается %8.3f +-%.3f   %s" %
                 ("OK " if good else "FAIL", label, value, expected, tol, tag))


def info(text):
    lines.append(text)


def main():
    info("ПРОВЕРКА РАЗМЕРОВ - СТАНЦИЯ «САЙРАН» (Алматы)")
    info("Файл: %s" % bpy.data.filepath)
    info("Blender %s; единицы: %s; unit scale %.3f" % (
        bpy.app.version_string,
        bpy.context.scene.unit_settings.system,
        bpy.context.scene.unit_settings.scale_length))
    info("-" * 104)

    floor = bounds("FLOOR_Platform")
    if floor:
        check("Ширина платформы (X)", floor[1] - floor[0], 15.20, 0.02, "[OFFICIAL]")
        check("Длина платформы (Y)", floor[3] - floor[2], 104.00, 0.02, "[OFFICIAL]")
    else:
        results.append(False)

    wall = bounds("WALL_Track_E_Core")
    if wall:
        check("Внутренняя ширина станции (по стенам)", 2 * wall[0], 22.50, 0.02, "[OFFICIAL]")

    ceil = bounds("CEIL_Main_Finish")
    if ceil:
        check("Высота потолка среднего пролёта", ceil[5] - 0.11, 8.20, 0.03, "[OFFICIAL-ish]")

    gallery = bounds("GALLERY_Floor_E")
    if gallery:
        check("Уровень пола галереи", gallery[5] - 0.003, 4.00, 0.01, "[PHOTO]")

    cols = [o for o in bpy.data.objects
            if o.type == "MESH" and (o.name.startswith("COL_W_") or o.name.startswith("COL_E_"))]
    info("-" * 104)
    info("Колонны: всего %d (два ряда по %d)" % (len(cols), len(cols) // 2))
    results.append(len(cols) >= 20)
    if cols:
        dims = cols[0].dimensions
        check("Сечение колонны по X", dims.x, 1.30, 0.03, "[PHOTO]")
        check("Сечение колонны по Y", dims.y, 0.95, 0.03, "[PHOTO]")
        check("Высота колонны", dims.z, 8.20, 0.02, "[OFFICIAL-ish]")
        ys = sorted(set(round(o.location.y, 3) for o in cols))
        if len(ys) > 1:
            steps = [ys[i + 1] - ys[i] for i in range(len(ys) - 1)]
            check("Шаг колонн по Y", sum(steps) / len(steps), 7.50, 0.02, "[PHOTO]")
            check("Ближайшая колонна к оси мостика (|Y|)", min(abs(y) for y in ys),
                  3.75, 0.02, "[PHOTO]")

    stairs = [o for o in bpy.data.objects if o.name.startswith("STAIR_") and o.name.endswith("_Mass")]
    if stairs:
        check("Высота лестничного марша", max(o.dimensions.z for o in stairs), 4.00, 0.02, "[OFFICIAL]")

    core = bounds("LIFT_Core_Body")
    if core:
        check("Ядро лифта: размер по X", core[1] - core[0], 5.00, 0.02, "[PHOTO]")
        check("Ядро лифта: размер по Y", core[3] - core[2], 6.00, 0.02, "[PHOTO]")
        check("Шахта лифта: верх (сквозь настил мостика)", core[5], 4.20, 0.02, "[PHOTO]")
        results.append(core[5] >= 4.15)
        lines.append("[%s] Шахта выше настила мостика на %.3f м (разрыва нет)" %
                     ("OK " if core[5] >= 4.15 else "FAIL", core[5] - 4.15))
        check("Ядро лифта: центр на оси станции", (core[0] + core[1]) / 2, 0.0, 0.02, "[PHOTO]")
        check("Проход между ядром и рядом колонн", 4.65 - 0.65 - (core[1] - core[0]) / 2,
              1.50, 0.05, "[PHOTO]")

    deck = bounds("BRIDGE_Deck")
    finish = bounds("BRIDGE_Deck_Finish")
    if deck:
        check("Мостик: уровень настила", deck[5], 4.15, 0.01, "[PHOTO]")
        check("Мостик: пролёт между галереями", deck[1] - deck[0], 11.40, 0.02, "[PHOTO]")
    if finish:
        check("Мостик: ширина настила вдоль Y", finish[3] - finish[2], 6.00, 0.02, "[PHOTO]")

    lobby = bounds("LIFT_Lobby_Roof")
    if lobby:
        check("Павильон лифта: верх (ниже потолка 8.2 м)", lobby[5], 7.10, 0.02, "[ESTIMATE]")
        check("Павильон лифта: размер по X", lobby[1] - lobby[0], 4.52, 0.02, "[ESTIMATE]")

    fascia = bounds("BRIDGE_Fascia_E_N")
    if fascia:
        check("Мостик: низ тёмной фасции", fascia[4], 2.60, 0.02, "[PHOTO]")
        check("Мостик: глубина тёмной фасции", fascia[5] - fascia[4], 1.40, 0.02, "[PHOTO]")

    heads = bpy.data.objects.get("TRACK_RailHeads_E")
    if heads:
        xs = [v.co.x for v in heads.data.vertices]
        check("Ширина колеи (по головкам рельсов)", (max(xs) - min(xs)) - 0.066, 1.52, 0.02, "[OFFICIAL]")

    info("-" * 104)
    bad_scale = [o.name for o in bpy.data.objects
                 if o.type == "MESH" and any(abs(s - 1.0) > 1e-6 for s in o.scale)]
    info("Объекты с масштабом не (1,1,1): %d" % len(bad_scale))
    results.append(not bad_scale)
    meshes = [o for o in bpy.data.objects if o.type == "MESH"]
    info("Объектов в сцене: %d; мешей: %d; полигонов: %d" % (
        len(bpy.data.objects), len(meshes), sum(len(o.data.polygons) for o in meshes)))
    missing_img = [i.name for i in bpy.data.images
                   if i.source == "FILE" and not i.packed_file]
    info("Неупакованные изображения: %s" % ("нет" if not missing_img else ", ".join(missing_img)))
    results.append(not missing_img)
    info("-" * 104)
    ok = all(results)
    info("ИТОГ: %s (проверок: %d, пройдено: %d)" %
         ("все проверки пройдены" if ok else "ЕСТЬ ОТКЛОНЕНИЯ", len(results), sum(results)))

    text = "\n".join(lines) + "\n"
    print(text)
    with open(OUT, "w", encoding="utf-8") as handle:
        handle.write(text)


if __name__ == "__main__":
    main()
