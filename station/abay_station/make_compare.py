# -*- coding: utf-8 -*-
"""Сборка парных изображений "референс | рендер" в compare/.
Запуск:  python3 make_compare.py
"""

import os
from PIL import Image, ImageDraw

ROOT = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(ROOT, "ref")
REN = os.path.join(ROOT, "renders")
OUT = os.path.join(ROOT, "compare")
GUTTER = 12
BG = (24, 24, 24)
W = 900          # ширина каждой половины
H = 620          # максимальная высота


def fit(im, w, h):
    im = im.convert("RGB")
    sc = min(w / im.width, h / im.height)
    return im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))),
                     Image.LANCZOS)


def main():
    os.makedirs(OUT, exist_ok=True)
    for i in range(1, 7):
        rp = os.path.join(REF, "r%d.png" % i)
        np_ = os.path.join(REN, "r%d_match.png" % i)
        if not (os.path.exists(rp) and os.path.exists(np_)):
            print("пропуск r%d" % i)
            continue
        ref = fit(Image.open(rp), W, H)
        ren = Image.open(np_).convert("RGB")
        # кадрируем рендер под пропорции референса, затем приводим к тому же размеру
        ar = ref.width / ref.height
        if ren.width / ren.height > ar:
            nw = int(ren.height * ar)
            x0 = (ren.width - nw) // 2
            ren = ren.crop((x0, 0, x0 + nw, ren.height))
        else:
            nh = int(ren.width / ar)
            y0 = (ren.height - nh) // 2
            ren = ren.crop((0, y0, ren.width, y0 + nh))
        ren = ren.resize(ref.size, Image.LANCZOS)
        canvas = Image.new("RGB", (ref.width + GUTTER + ren.width,
                                   ref.height + 26), BG)
        canvas.paste(ref, (0, 26))
        canvas.paste(ren, (ref.width + GUTTER, 26))
        d = ImageDraw.Draw(canvas)
        d.text((8, 7), "REFERENCE r%d" % i, fill=(210, 210, 210))
        d.text((ref.width + GUTTER + 8, 7), "RENDER r%d" % i, fill=(210, 210, 210))
        d.line([(ref.width + GUTTER // 2, 0),
                (ref.width + GUTTER // 2, canvas.height)], fill=(80, 80, 80))
        p = os.path.join(OUT, "r%d_compare.png" % i)
        canvas.save(p)
        print("написано", p, canvas.size)


if __name__ == "__main__":
    main()
