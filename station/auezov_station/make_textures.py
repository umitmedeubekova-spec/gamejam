"""Подготовка текстур станции "Театр имени Мухтара Ауэзова".

Запуск:  python3 make_textures.py
Результат: папка textures/ с очищенными кропами референсов r3..r7
и двумя процедурными текстурами (фриз и орнамент пола).

Референсы не изменяются, только читаются.
"""

import math
import os

from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, "references")
OUT = os.path.join(HERE, "textures")
os.makedirs(OUT, exist_ok=True)


def crop_square(name, box, size):
    """Кроп из референса, приведение к квадрату и сохранение."""
    im = Image.open(os.path.join(REF, name)).convert("RGB")
    part = im.crop(box)
    part = part.resize((size, size), Image.LANCZOS)
    # рельеф снят в сумерках зала - поднимаем контраст и светлоту
    part = ImageEnhance.Brightness(part).enhance(1.22)
    part = ImageEnhance.Contrast(part).enhance(1.22)
    part = ImageEnhance.Color(part).enhance(1.12)
    part = part.filter(ImageFilter.UnsharpMask(radius=1.8, percent=90, threshold=2))
    return part


def save(im, filename):
    path = os.path.join(OUT, filename)
    im.save(path, optimize=True)
    print("textures/%s  %dx%d" % (filename, im.width, im.height))


# --- круглые рельефные медальоны -------------------------------------------
# r3: женщина в центре и две фигуры; r4: домбрист, женщина и мальчик.
# Нижняя полоса с вотермарком "metroalmaty.kz" в кроп не попадает.
r3 = crop_square("r3.png", (106, 36, 398, 294), 900)
save(r3, "roundel_r3.png")

r4 = crop_square("r4.png", (108, 16, 392, 342), 900)
save(r4, "roundel_r4.png")

# --- мозаичное панно торца ------------------------------------------------
im6 = Image.open(os.path.join(REF, "r6.png")).convert("RGB")
mosaic = im6.crop((22, 16, 172, 160))
mosaic = mosaic.resize((1024, 983), Image.LANCZOS)
mosaic = mosaic.filter(ImageFilter.UnsharpMask(radius=1.3, percent=80, threshold=2))
mosaic = ImageEnhance.Color(mosaic).enhance(1.12)
mosaic = ImageEnhance.Brightness(mosaic).enhance(0.94)
mosaic = ImageEnhance.Contrast(mosaic).enhance(1.06)
save(mosaic, "mosaic_r6.png")

# --- малая розетка (мотив r7/r2, процедурно: crop всего 36 px, слишком мыло) -
RS = 1024
ros = Image.new("RGB", (RS, RS), (196, 176, 140))
d = ImageDraw.Draw(ros)
c = RS * 0.5
# фоновая плита с легким зерном
d.ellipse([c - RS * 0.48, c - RS * 0.48, c + RS * 0.48, c + RS * 0.48],
          fill=(201, 181, 145), outline=(120, 92, 56), width=int(RS * 0.035))
d.ellipse([c - RS * 0.44, c - RS * 0.44, c + RS * 0.44, c + RS * 0.44],
          fill=(178, 146, 98))
# восемь лепестков
for i in range(8):
    a = 2.0 * math.pi * i / 8.0
    px = c + math.cos(a) * RS * 0.24
    py = c + math.sin(a) * RS * 0.24
    rr = RS * 0.12
    petal = Image.new("RGBA", (int(rr * 2), int(rr * 2)), (0, 0, 0, 0))
    pd = ImageDraw.Draw(petal)
    pd.ellipse([0, 0, rr * 2, rr * 2], fill=(206, 178, 128, 255),
               outline=(96, 68, 40, 255), width=int(RS * 0.012))
    petal = petal.rotate(-math.degrees(a), resample=Image.BICUBIC)
    ros.paste(petal, (int(px - rr), int(py - rr)), petal)
# кольца и центральная розетка
for (rr, wd, col) in [(0.33, 0.018, (96, 68, 40)), (0.29, 0.008, (150, 114, 62)),
                     (0.14, 0.020, (96, 68, 40)), (0.10, 0.010, (206, 178, 128))]:
    d.ellipse([c - RS * rr, c - RS * rr, c + RS * rr, c + RS * rr],
              outline=col, width=int(RS * wd))
d.ellipse([c - RS * 0.055, c - RS * 0.055, c + RS * 0.055, c + RS * 0.055],
          fill=(120, 88, 50))
for i in range(8):
    a = 2.0 * math.pi * i / 8.0 + math.pi / 8.0
    q = RS * 0.028
    px = c + math.cos(a) * RS * 0.38
    py = c + math.sin(a) * RS * 0.38
    d.polygon([(px, py - q), (px + q, py), (px, py + q), (px - q, py)],
              fill=(96, 68, 40))
ros = ros.resize((512, 512), Image.LANCZOS)
ros = ros.filter(ImageFilter.GaussianBlur(0.7))
save(ros, "rosette_r7.png")

# --- фриз: кошкар-муиз (процедурно, тайлится по горизонтали) ---------------
FW, FH = 1024, 192
W2, H2 = FW * 2, FH * 2
fr = Image.new("RGB", (W2, H2), (203, 181, 140))
d = ImageDraw.Draw(fr)


def spiral(draw, cx, cy, r0, r1, turns, w0, w1, color, mirror=1):
    """Сужающаяся спираль: рог архара."""
    n = 90
    for i in range(n + 1):
        t = i / float(n)
        ang = t * turns * 2.0 * math.pi
        r = r0 + (r1 - r0) * t
        wd = w0 + (w1 - w0) * t
        x = cx + mirror * r * math.cos(ang)
        y = cy + r * math.sin(ang)
        draw.ellipse([x - wd * 0.5, y - wd * 0.5, x + wd * 0.5, y + wd * 0.5], fill=color)


def motif(x0, w):
    """Один мотив: два рога, ромб и подвеска."""
    dark = (86, 60, 36)
    mid = (148, 112, 70)
    cx = x0 + w * 0.5
    cy = H2 * 0.47
    span = w * 0.30
    # рамка ячейки
    d.rectangle([x0 + 6, 12, x0 + w - 6, H2 - 14], outline=mid, width=3)
    # два рога
    spiral(d, cx - span, cy, w * 0.20, w * 0.035, 1.45, w * 0.075, w * 0.022, dark, mirror=1)
    spiral(d, cx + span, cy, w * 0.20, w * 0.035, 1.45, w * 0.075, w * 0.022, dark, mirror=-1)
    # центральный ромб
    d.polygon([(cx, cy - H2 * 0.26), (cx + w * 0.11, cy), (cx, cy + H2 * 0.26),
               (cx - w * 0.11, cy)], fill=dark)
    d.polygon([(cx, cy - H2 * 0.17), (cx + w * 0.06, cy), (cx, cy + H2 * 0.17),
               (cx - w * 0.06, cy)], fill=(196, 172, 132))
    # подвеска внизу
    d.polygon([(cx, H2 - H2 * 0.16), (cx + w * 0.055, H2 - H2 * 0.10),
               (cx, H2 - H2 * 0.03), (cx - w * 0.055, H2 - H2 * 0.10)], fill=dark)


n_mot = 4
mw = W2 / float(n_mot)
for k in range(n_mot):
    motif(k * mw + 4, mw - 8)
# обвязка сверху и снизу, тайлится без шва
d.rectangle([0, 0, W2, H2 - 1], outline=(120, 92, 58), width=7)
d.line([(0, 26), (W2, 26)], fill=(140, 108, 70), width=2)
d.line([(0, H2 - 28), (W2, H2 - 28)], fill=(140, 108, 70), width=2)
fr = fr.resize((FW, FH), Image.LANCZOS)
fr = fr.filter(ImageFilter.GaussianBlur(0.8))
# легкая зернистость камня
px = fr.load()
import random
random.seed(7)
for yy in range(FH):
    for xx in range(0, FW, 2):
        k = random.randint(-5, 5)
        r, g, b = px[xx, yy]
        px[xx, yy] = (max(0, r + k), max(0, g + k), max(0, b + k))
save(fr, "frieze.png")

# --- орнамент пола: ромб с рогами архара (процедурно, r6 / r7) -------------
FS = 2048
S2 = FS * 2
cream = (178, 154, 118)
brown = (52, 34, 20)
ochre = (126, 90, 45)
light = (214, 196, 162)
fl = Image.new("RGB", (S2, S2), cream)
d = ImageDraw.Draw(fl)
cx = cy = S2 * 0.5

# поле: широкая коричневая кайма и двойная обвязка
fl.paste((72, 48, 29), (0, 0, S2, S2))
d.rectangle([S2 * 0.032, S2 * 0.032, S2 * 0.968, S2 * 0.968], fill=cream)
d.rectangle([S2 * 0.048, S2 * 0.048, S2 * 0.952, S2 * 0.952], outline=brown,
            width=int(S2 * 0.010))
d.rectangle([S2 * 0.066, S2 * 0.066, S2 * 0.934, S2 * 0.934], outline=ochre,
            width=int(S2 * 0.004))

# тонкий ромб по полю
m = S2 * 0.155
diamond = [(S2 * 0.5, m), (S2 - m, S2 * 0.5), (S2 * 0.5, S2 - m), (m, S2 * 0.5)]
d.line(diamond + [diamond[0]], fill=brown, width=int(S2 * 0.009), joint="curve")
d.line([(S2 * 0.5, m + S2 * 0.020), (S2 - m - S2 * 0.020, S2 * 0.5),
        (S2 * 0.5, S2 - m - S2 * 0.020), (m + S2 * 0.020, S2 * 0.5),
        (S2 * 0.5, m + S2 * 0.020)], fill=ochre,
       width=int(S2 * 0.0035), joint="curve")

# крупные рога архара у сторон ромба, загнуты к центру
scroll_pos = [(0.50, 0.245, 1, 1), (0.755, 0.50, -1, 1),
              (0.50, 0.755, -1, -1), (0.245, 0.50, 1, -1)]
for (px, py, mx, my) in scroll_pos:
    spiral(d, S2 * px, S2 * py, S2 * 0.088, S2 * 0.016, 1.62,
           S2 * 0.030, S2 * 0.009, brown, mirror=mx)

# четыре малых завитка ближе к центру
for (px, py, mx) in [(0.365, 0.365, 1), (0.635, 0.365, -1),
                     (0.635, 0.635, -1), (0.365, 0.635, 1)]:
    spiral(d, S2 * px, S2 * py, S2 * 0.048, S2 * 0.010, 1.5,
           S2 * 0.018, S2 * 0.006, ochre, mirror=mx)

# центральная розетка-звезда
rr = S2 * 0.072
d.ellipse([cx - rr * 1.28, cy - rr * 1.28, cx + rr * 1.28, cy + rr * 1.28],
          fill=cream)
d.ellipse([cx - rr * 1.28, cy - rr * 1.28, cx + rr * 1.28, cy + rr * 1.28],
          outline=brown, width=int(S2 * 0.008))
for a in range(8):
    ang = a * math.pi / 4.0
    pr = rr
    d.polygon([(cx + math.cos(ang) * pr, cy + math.sin(ang) * pr),
               (cx + math.cos(ang + 0.42) * rr * 0.36, cy + math.sin(ang + 0.42) * rr * 0.36),
               (cx + math.cos(ang - 0.42) * rr * 0.36, cy + math.sin(ang - 0.42) * rr * 0.36)],
              fill=ochre)
    d.line([(cx + math.cos(ang) * rr * 0.20, cy + math.sin(ang) * rr * 0.20),
            (cx + math.cos(ang) * rr * 0.82, cy + math.sin(ang) * rr * 0.82)],
           fill=brown, width=int(S2 * 0.004))
d.ellipse([cx - rr * 0.30, cy - rr * 0.30, cx + rr * 0.30, cy + rr * 0.30],
          fill=brown)
d.ellipse([cx - rr * 0.16, cy - rr * 0.16, cx + rr * 0.16, cy + rr * 0.16],
          fill=cream)

# малые ромбы в углах поля
for sx, sy in [(0.185, 0.185), (0.815, 0.185), (0.815, 0.815), (0.185, 0.815)]:
    q = S2 * 0.030
    d.polygon([(S2 * sx, S2 * sy - q), (S2 * sx + q, S2 * sy),
               (S2 * sx, S2 * sy + q), (S2 * sx - q, S2 * sy)], outline=ochre,
              width=int(S2 * 0.005))
    d.polygon([(S2 * sx, S2 * sy - q * 0.45), (S2 * sx + q * 0.45, S2 * sy),
               (S2 * sx, S2 * sy + q * 0.45), (S2 * sx - q * 0.45, S2 * sy)],
              fill=brown)

fl = fl.resize((FS, FS), Image.LANCZOS)
fl = fl.filter(ImageFilter.GaussianBlur(1.0))
# зерно гранита
px = fl.load()
random.seed(11)
for yy in range(0, FS, 2):
    for xx in range(0, FS, 2):
        k = random.randint(-6, 6)
        r, g, b = px[xx, yy]
        px[xx, yy] = (max(0, r + k), max(0, g + k), max(0, b + k))
fl = fl.filter(ImageFilter.GaussianBlur(0.6))
save(fl, "floor_ornament.png")

print("готово")
