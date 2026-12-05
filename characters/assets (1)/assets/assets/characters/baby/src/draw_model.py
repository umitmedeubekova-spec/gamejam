"""Draw four original 64 px poses and a comparison to the existing Aje asset."""
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
AJE = ROOT.parent / "babushka"
VIEWS = ("front", "back", "left", "right")
ANCHOR = (32, 58)
SIZE = 64
PREVIEW = ROOT / "review"


def load_palette():
    colors = {}
    for line in (AJE / "palette.gpl").read_text().splitlines():
        channels = line.split()
        if len(channels) == 4 and channels[0].isdigit():
            r, g, b = map(int, channels[:3])
            colors[channels[3]] = (r, g, b, 255)
    return colors


PALETTE = load_palette()


class Sprite:
    def __init__(self):
        self.image = Image.new("RGBA", (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.image)

    def shape(self, points, color, outline=None):
        self.draw.polygon(points, fill=PALETTE[color], outline=PALETTE[outline] if outline else None)

    def line(self, points, color):
        self.draw.line(points, fill=PALETTE[color])

    def box(self, bounds, color):
        self.draw.rectangle(bounds, fill=PALETTE[color])

    def pixel(self, point, color):
        self.draw.point(point, fill=PALETTE[color])


def boot(sprite, x, y, direction, near=True):
    left = x - 3 if direction == "left" else x - 1
    right = x + 1 if direction == "left" else x + 3
    if direction in ("front", "back"):
        left, right = x - 2, x + 2
    sprite.shape([(left + 1, y - 3), (right - 1, y - 3), (right, y - 2),
                  (right, y), (left, y), (left, y - 2)], "leather", "leather_dark")
    if near:
        sprite.line([(left + 1, y - 2), (left + 2, y - 2)], "leather_light")


def front_or_back(sprite, front):
    for x in (29, 35):
        sprite.shape([(x - 2, 46), (x + 2, 46), (x + 2, 54), (x - 2, 54)],
                     "blouse_light" if front else "skirt_shadow", "ink")
        sprite.line([(x - 1, 49), (x - 1, 53)], "skirt_light" if front else "blouse_light")
        boot(sprite, x, 57, "front" if front else "back")
    # Padded sleeves, hands held just away from the body.
    sprite.shape([(27, 38), (24, 40), (23, 45), (24, 48), (27, 48), (28, 42)], "scarf", "ink")
    sprite.shape([(36, 38), (39, 40), (41, 45), (40, 48), (37, 48), (36, 42)], "scarf_shadow", "ink")
    sprite.line([(24, 44), (25, 41), (27, 39)], "scarf_light")
    sprite.line([(38, 41), (39, 44)], "scarf")
    sprite.box((24, 47, 26, 48), "skin_shadow")
    sprite.pixel((25, 47), "skin_light")
    sprite.box((38, 47, 40, 48), "skin_shadow")
    sprite.pixel((38, 47), "skin")
    sprite.shape([(27, 38), (36, 38), (38, 41), (37, 49), (35, 50), (28, 50), (26, 48), (26, 41)],
                 "scarf_light", "ink")
    sprite.shape([(27, 42), (28, 40), (30, 40), (29, 46), (27, 47)], "scarf_hi")
    sprite.shape([(35, 41), (37, 42), (36, 48), (34, 49), (33, 48)], "scarf")
    sprite.line([(28, 48), (30, 48)], "scarf_shadow")
    if front:
        sprite.line([(32, 39), (32, 48)], "scarf_dark")
        sprite.pixel((32, 42), "button")
        sprite.line([(28, 45), (29, 45)], "scarf_shadow")
        sprite.line([(35, 45), (36, 44)], "scarf_shadow")
        sprite.shape([(27, 31), (36, 31), (37, 34), (36, 37), (33, 39), (30, 39), (27, 37), (26, 34)],
                     "skin", "edge")
        sprite.line([(27, 34), (28, 36), (29, 37)], "skin_light")
        sprite.line([(36, 34), (35, 37), (34, 38)], "skin_shadow")
        sprite.line([(28, 33), (29, 34), (30, 33)], "eye")
        sprite.line([(33, 33), (34, 34), (35, 33)], "eye")
        sprite.line([(28, 35), (28, 36)], "hair_light")
        sprite.pixel((35, 35), "hair_light")
        sprite.pixel((29, 36), "blush")
        sprite.pixel((35, 36), "blush")
        sprite.shape([(31, 35), (33, 35), (34, 36), (33, 37), (31, 37), (30, 36)], "scarf_dark")
        sprite.pixel((32, 37), "scarf_hi")
    else:
        sprite.line([(28, 41), (31, 42), (35, 42), (36, 41)], "scarf")
        sprite.shape([(27, 31), (36, 31), (37, 34), (36, 36), (34, 37), (29, 37), (27, 36)], "knit_shadow", "edge")
        sprite.line([(28, 34), (28, 35), (30, 36)], "knit")
        sprite.line([(29, 37), (34, 37)], "skin_shadow")
    hat(sprite, 32, 26 if front else 25, front)


def hat(sprite, x, y, front, profile=0):
    points = [(-3, 0), (2, 0), (4, 1), (5, 3), (5, 5), (3, 6), (-4, 6), (-6, 5), (-6, 3), (-5, 1)]
    sprite.shape([(x + dx, y + dy) for dx, dy in points], "knit", "ink")
    sprite.line([(x - 5, y + 3), (x - 3, y + 1), (x, y + 1)], "knit_hi")
    sprite.line([(x - 4, y + 3), (x - 2, y + 2)], "knit_light")
    sprite.line([(x + 3, y + 2), (x + 4, y + 3)], "knit_shadow")
    sprite.line([(x - 5, y + 4), (x + 4, y + 4)], "knit_shadow")
    sprite.line([(x - 5, y + 5), (x - 1, y + 5)], "cream")
    sprite.line([(x, y + 5), (x + 4, y + 5)], "knit_light")
    if front and not profile:
        sprite.pixel((x + 4, y + 6), "skin_shadow")
    if profile:
        sprite.line([(x - 4 * profile, y + 5), (x - 4 * profile, y + 7)], "knit_shadow")


def profile(sprite, direction):
    sign = -1 if direction == "left" else 1

    def points(*items):
        return [(32 + sign * x, y) for x, y in items]

    sprite.shape(points((-2, 47), (2, 46), (3, 52), (2, 55), (-1, 55)), "skirt_shadow", "ink")
    boot(sprite, 32 + sign * 2, 56, direction, False)
    sprite.shape(points((-4, 47), (1, 46), (2, 50), (1, 54), (-1, 55), (-4, 54)), "blouse_light", "ink")
    sprite.line([(29, 50), (29, 53)] if sign == 1 else [(32, 49), (32, 53)], "skirt_light")
    boot(sprite, 32 - sign * 1, 57, direction)
    sprite.shape(points((1, 39), (4, 39), (6, 44), (6, 46), (4, 47), (2, 44)), "scarf_shadow", "ink")
    sprite.pixel((32 + sign * 5, 46), "skin_shadow")
    sprite.shape(points((-4, 38), (2, 38), (4, 40), (5, 45), (4, 49), (-2, 50), (-5, 48), (-5, 41)),
                 "scarf_light", "ink")
    sprite.line([(x, y) for x, y in ((29, 40), (28, 42), (28, 45))], "scarf_hi")
    sprite.line([(28, 47), (30, 48), (34, 48)], "scarf_shadow")
    sprite.shape(points((-3, 40), (0, 39), (2, 41), (2, 44), (4, 46), (3, 48), (0, 47), (-2, 44)), "scarf", "edge")
    sprite.line([(30, 41), (31, 42), (31, 44)], "scarf_hi" if sign == 1 else "scarf_light")
    sprite.line(points((1, 46), (3, 46)), "scarf_shadow")
    sprite.line(points((1, 47), (3, 47)), "skin_light")
    sprite.shape(points((-4, 31), (3, 30), (5, 32), (5, 33), (6, 34), (5, 35), (5, 37), (3, 38),
                        (0, 38), (-3, 36), (-4, 34)), "skin", "edge")
    sprite.line(points((-2, 33), (-2, 35), (-1, 35)), "skin_shadow")
    sprite.line([(33, 33), (33, 34)] if sign == 1 else [(28, 32), (27, 33)], "skin_light")
    sprite.line(points((2, 33), (3, 34), (4, 33)), "eye")
    sprite.pixel((32 + sign * 2, 35), "hair_light")
    sprite.pixel((32 + sign, 36), "blush")
    sprite.line(points((3, 36), (4, 36), (4, 37)), "scarf_dark")
    hat(sprite, 32, 25, False, sign)
    # Keep the eye readable below the cuff where it crosses the profile.
    sprite.line(points((2, 33), (3, 34), (4, 33)), "eye")


def render(view):
    sprite = Sprite()
    if view in ("front", "back"):
        front_or_back(sprite, view == "front")
    else:
        profile(sprite, view)
    return sprite.image


def comparison(models):
    atlas = Image.open(AJE / "babushka_atlas.png").convert("RGBA")
    spec = json.loads((AJE / "babushka_atlas.json").read_text())["animations"]
    scale = 4
    col_width = 220
    sheet = Image.new("RGB", (4 * col_width + 40, 424), "#495360")
    draw = ImageDraw.Draw(sheet)
    small = ImageFont.truetype("DejaVuSans.ttf", 13)
    title = ImageFont.truetype("DejaVuSans.ttf", 20)
    draw.text((20, 16), "МЕТРОДЖАН  /  Бөпе · четыре базовые стойки", fill="#f4d2a0", font=title)
    draw.text((20, 45), "Бөпе слева, әже справа · ×4 · общий уровень пола", fill="#e1dac2", font=small)
    names = ("Спереди", "Сзади", "Слева", "Справа")
    for i, (view, name) in enumerate(zip(VIEWS, names)):
        x = 20 + i * col_width
        draw.rectangle((x, 74, x + col_width - 5, 337), fill="#404b59")
        draw.text((x + 10, 83), name, fill="#f4d2a0", font=small)
        row = spec[f"idle_{view}"]["row"] * SIZE
        reference = atlas.crop((0, row, SIZE, row + SIZE))
        floor = 315
        draw.line((x + 9, floor, x + col_width - 14, floor), fill="#687382")
        for n, frame in enumerate((models[view], reference)):
            center = x + 56 + n * 100
            tile = frame.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
            sheet.paste(tile, (center - ANCHOR[0] * scale, floor - ANCHOR[1] * scale), tile)
            sheet.paste(frame, (center - ANCHOR[0], 405 - ANCHOR[1]), frame)
    draw.text((28, 344), "×1", fill="#e1dac2", font=small)
    return sheet


def main():
    PREVIEW.mkdir(exist_ok=True)
    (PREVIEW / ".gdignore").touch()
    (ROOT / "src" / ".gdignore").touch()
    frames = {view: render(view) for view in VIEWS}
    for view, frame in frames.items():
        left, top, right, bottom = frame.getbbox()
        assert frame.mode == "RGBA" and frame.size == (64, 64)
        assert 0 < left < right < 64 and 0 < top < bottom == 58
        assert set(frame.get_flattened_data() if hasattr(frame, "get_flattened_data") else frame.getdata()) <= set(PALETTE.values()) | {(0, 0, 0, 0)}
        frame.save(PREVIEW / f"pose_{view}.png")
        print(f"{view}: height {bottom - top} px, sole y={bottom - 1}, shared palette")
    comparison(frames).save(PREVIEW / "model_sheet.png")


if __name__ == "__main__":
    main()
