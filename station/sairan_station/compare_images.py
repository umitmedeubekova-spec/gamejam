#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Build side-by-side comparison sheets: reference photo (left), render (right).

Usage:
    python3 compare_images.py
Writes renders/compare_01.png ... compare_06.png.
"""

import os

from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.join(ROOT, "references")
RENDERS = os.path.join(ROOT, "renders")

PAIRS = [
    ("compare_01.png", "ывиы.png", "ref_01_stair_top.png",
     "Фото: платформа у подошвы лестницы"),
    ("compare_02.png", "фымфм.png", "ref_02_mural_wall.png",
     "Фото: стена путей с панно"),
    ("compare_03.png", "цкрурц.png", "ref_03_platform_axis.png",
     "Фото: вид с галереи вдоль зала"),
    ("compare_04.png", "ывми.png", "ref_04_gallery_columns.png",
     "Фото: лестница с медальоном"),
    ("compare_05.png", "мыф.png", "ref_05_stairs.png",
     "Фото: зал со стороны путей"),
    ("compare_06.png", "ref_06_from_stairs_real.png", "ref_06_from_stairs.png",
     "Фото 06: с верхней площадки лестницы"),
]

HEIGHT = 620
LABEL = 34


def fit(image, height):
    scale = height / image.height
    return image.resize((max(1, int(image.width * scale)), height), Image.LANCZOS)


def main():
    for out_name, ref_name, render_name, title in PAIRS:
        ref_path = os.path.join(REFS, ref_name)
        render_path = os.path.join(RENDERS, render_name)
        if not (os.path.exists(ref_path) and os.path.exists(render_path)):
            print("skip %s (missing file)" % out_name)
            continue
        ref = fit(Image.open(ref_path).convert("RGB"), HEIGHT)
        render = fit(Image.open(render_path).convert("RGB"), HEIGHT)
        gap = 10
        sheet = Image.new("RGB", (ref.width + render.width + gap, HEIGHT + LABEL), (18, 18, 18))
        sheet.paste(ref, (0, LABEL))
        sheet.paste(render, (ref.width + gap, LABEL))
        draw = ImageDraw.Draw(sheet)
        draw.text((10, 10), "REF: " + ref_name, fill=(235, 235, 235))
        draw.text((ref.width + gap + 10, 10), "RENDER: " + render_name + "  |  " + title,
                  fill=(235, 235, 235))
        sheet.save(os.path.join(RENDERS, out_name))
        print("wrote %s (%dx%d)" % (out_name, sheet.width, sheet.height))


if __name__ == "__main__":
    main()
