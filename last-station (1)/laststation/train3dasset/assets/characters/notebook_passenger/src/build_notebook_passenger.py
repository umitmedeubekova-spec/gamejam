"""Draw the seated passenger at native resolution and export the atlas and previews."""

from hashlib import md5
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
STEM = 'notebook_passenger'
RES = f'res://assets/characters/{STEM}'
SIZE = 64
VIEWS = ('front', 'back', 'left', 'right')
BACKDROP = '#454f5c'
FLOOR = '#5c6774'
LABEL = '#efdcbf'

# The purple outline, warm skin tones, and ochre knitwear come from the existing cast.
COLORS = {
    'ink': '#392b3c', 'edge': '#59404a', 'hair': '#49363b', 'hair_light': '#79503e',
    'skin_dark': '#936759', 'skin_shadow': '#b07c62', 'skin': '#ce9c75', 'skin_light': '#e9ba88',
    'glasses': '#4e3b47', 'lens': '#c5ac87', 'knit_dark': '#766047', 'knit_shadow': '#99733e',
    'knit': '#b38a47', 'knit_light': '#d0a751', 'shirt': '#ddc59e', 'shirt_shade': '#a68c78',
    'pants_shadow': '#43343f', 'pants': '#57404a', 'pants_light': '#715056',
    'shoe': '#79503e', 'sole': '#88634e', 'cover': '#2c2933', 'cover_light': '#49434e',
    'paper_shadow': '#9e8b78', 'paper': '#e5d4b6', 'pen': '#34454e',
}

# Pen tip offset while writing, followed by the degree to which the notebook is closed.
WRITING = ((0, 0), (1, 0), (2, 0), (3, 0), (2, 0), (1, 0))
CLOSING = ((0, 0), (0, 1), (0, 2), (0, 3), (0, 4))
STATES = (('write', WRITING, 6, True), ('close', CLOSING, 10, False),
          ('closed', ((0, 4),), 1, True))


class Sprite:
    def __init__(self, view):
        self.image = Image.new('RGBA', (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.image)
        self.sign = -1 if view == 'left' else 1

    def shape(self, points, fill, border=None, screen_space=False):
        sign = 1 if screen_space else self.sign
        self.draw.polygon([(32 + x * sign, y) for x, y in points],
                          fill=COLORS[fill], outline=COLORS[border] if border else None)

    def line(self, points, color, screen_space=False):
        sign = 1 if screen_space else self.sign
        self.draw.line([(32 + x * sign, y) for x, y in points], fill=COLORS[color])


def shoes(sprite, profile):
    feet = ((1, 55), (4, 57)) if profile else ((-5, 57), (5, 57))
    for index, (x, y) in enumerate(feet):
        right = x + (5 if profile else 2)
        sprite.shape([(x - 2, y - 4), (x + 1, y - 4), (right, y - 1),
                      (right, y), (x - 2, y)], 'shoe', 'ink')
        if not profile or index == 1:
            sprite.line([(x - 1, y - 1), (right - 1, y - 1)], 'sole')


def legs(sprite, view):
    if view in ('left', 'right'):
        sprite.shape([(-5, 38), (0, 39), (6, 42), (7, 45), (4, 52), (4, 54),
                      (0, 54), (0, 49), (1, 45), (-4, 44)], 'pants_shadow', 'ink')
        sprite.shape([(-6, 40), (0, 40), (7, 43), (9, 45), (8, 48), (6, 55),
                      (2, 55), (2, 51), (4, 47), (-3, 46), (-6, 44)], 'pants', 'ink')
        sprite.line([(-4, 42), (2, 43), (6, 45), (4, 49), (3, 54)], 'pants_light')
        shoes(sprite, True)
        return
    for sign in (-1, 1):
        x = sign * 5
        sprite.shape([(x - 4, 41), (x + 3, 41), (x + 3, 47), (x + 2, 54),
                      (x - 2, 54), (x - 3, 48)], 'pants', 'ink')
        sprite.line([(x - 2, 43), (x - 2, 48), (x - 1, 53)], 'pants_light')
        if view == 'front':
            sprite.line([(x - 2, 46), (x + 1, 46)], 'pants_light')
    shoes(sprite, False)


def sweater(sprite, view):
    profile = view in ('left', 'right')
    width = 6 if profile else 8
    sprite.shape([(-3, 28), (3, 28), (width - 1, 30), (width, 33),
                  (width - 1, 40), (width - 2, 43), (-width + 1, 43),
                  (-width, 41), (-width, 33), (-width + 1, 30)], 'knit', 'ink')
    sprite.shape([(-width + 1, 33), (-3, 30), (-1, 33), (-3, 41),
                  (-width + 1, 41)], 'knit_light', screen_space=True)
    sprite.shape([(2, 30), (width - 1, 32), (width - 2, 41),
                  (2, 42)], 'knit_shadow', screen_space=True)
    sprite.line([(-width + 2, 41), (width - 2, 41)], 'knit_dark')
    if profile:
        sprite.line([(1, 29), (3, 32), (3, 36)], 'shirt_shade')
    elif view == 'front':
        sprite.shape([(-4, 29), (-2, 28), (0, 30), (2, 28), (4, 29), (1, 33),
                      (-1, 33)], 'shirt', 'knit_dark')
        sprite.line([(-4, 32), (0, 35), (4, 32)], 'knit_shadow')
    else:
        sprite.line([(-3, 29), (3, 29)], 'shirt_shade')
        sprite.line([(-4, 31), (3, 31)], 'knit_shadow')


def head(sprite, view, lift):
    def at(*points):
        return [(x, y - lift) for x, y in points]

    sprite.shape([(-2, 25), (2, 25), (2, 30), (-2, 30)], 'skin_shadow', 'edge')
    if view in ('left', 'right'):
        sprite.shape(at((-5, 19), (-3, 16), (3, 16), (5, 19), (5, 22), (7, 24),
                        (5, 25), (4, 27), (1, 28), (-3, 26), (-5, 23)), 'skin', 'edge')
        sprite.shape(at((-5, 20), (-5, 18), (-3, 16), (1, 15), (4, 16), (5, 18),
                        (4, 20), (1, 19), (-1, 21), (-2, 24), (-4, 25)), 'hair', 'ink')
        sprite.line(at((-1, 22), (2, 22), (5, 23), (4, 24), (2, 24), (2, 22)), 'glasses')
        sprite.line(at((3, 23), (3, 23)), 'lens')
        sprite.line(at((3, 26), (4, 26)), 'skin_dark')
    else:
        skin = 'skin' if view == 'front' else 'hair'
        sprite.shape(at((-5, 19), (-3, 16), (3, 16), (5, 19), (5, 24), (3, 27),
                        (0, 28), (-3, 27), (-5, 24)), skin, 'edge')
        sprite.shape(at((-6, 20), (-5, 17), (-3, 16), (1, 15), (4, 16), (6, 18),
                        (5, 23 if view == 'back' else 21), (2, 20), (-1, 19), (-4, 21),
                        (-5, 23)), 'hair', 'ink')
        if view == 'front':
            sprite.line(at((-4, 22), (-1, 22), (-1, 24), (-4, 24), (-4, 22)), 'glasses')
            sprite.line(at((1, 22), (4, 22), (4, 24), (1, 24), (1, 22)), 'glasses')
            sprite.line(at((-1, 23), (1, 23)), 'glasses')
            sprite.line(at((0, 24), (0, 25)), 'skin_light')
            sprite.line(at((-1, 26), (1, 26)), 'skin_dark')
        else:
            sprite.line(at((-4, 24), (-2, 26), (2, 26), (4, 24)), 'hair')
    sprite.line(at((-4, 19), (-2, 17), (1, 16)), 'hair_light', screen_space=True)


def notebook(sprite, profile, stage):
    left, right = (3, 13) if profile else (-5, 6)
    spine = (left + right) // 2
    if stage == 4:
        sprite.shape([(spine - 3, 41), (right, 39), (right, 43), (spine - 3, 46)], 'cover', 'ink')
        sprite.line([(spine - 2, 44), (right - 1, 42)], 'cover_light')
        return
    sprite.shape([(spine, 41), (right, 39), (right, 44), (spine, 46)], 'cover', 'ink')
    sprite.shape([(spine, 41), (right - 1, 39), (right - 1, 43), (spine, 45)], 'paper')
    sprite.line([(spine + 1, 42), (right - 2, 41)], 'paper_shadow')
    if stage:
        dx, top = ((-4, 37), (-1, 35), (3, 37))[stage - 1]
        sprite.shape([(spine, 45), (spine, 40), (spine + dx, top),
                      (spine + dx, top + 4)], 'cover', 'ink')
        sprite.line([(spine + dx, top + 1), (spine, 41)], 'cover_light')
    else:
        sprite.shape([(left, 40), (spine, 41), (spine, 46), (left, 44)], 'cover', 'ink')
        sprite.shape([(left + 1, 40), (spine, 42), (spine, 45), (left + 1, 44)], 'paper_shadow')


def arms_and_book(sprite, view, stroke, stage):
    profile = view in ('left', 'right')
    if view == 'back':
        for sign in (-1, 1):
            tuck = int(sign == 1 and (stroke >= 2 or stage >= 2))
            sprite.shape([(sign * 6, 30), (sign * 8, 31), (sign * (9 - tuck), 38),
                          (sign * (7 - tuck), 41), (sign * 5, 40), (sign * 6, 36)], 'shirt_shade', 'edge')
        sprite.line([(-8, 33), (-8, 37), (-7, 39)], 'shirt')
        return

    support = 12 if profile else 5
    sleeve_edge = 2 if profile else 7
    sprite.shape([(sleeve_edge - 1, 30), (sleeve_edge + 1, 32), (sleeve_edge + 2, 37),
                  (support + 1, 41), (support - 2, 42), (sleeve_edge, 40),
                  (sleeve_edge - 2, 34)], 'shirt_shade', 'edge')
    notebook(sprite, profile, stage)
    sprite.line([(support - 1, 43), (support, 42), (support + 1, 42)], 'skin_shadow')

    shoulder = -3 if profile else -6
    hand = (6 if profile else -4) + (stage - 1 if stage else stroke)
    height = (40, 38, 37, 39, 42)[stage]
    elbow = shoulder - 2
    sprite.shape([(shoulder - 1, 30), (shoulder + 1, 31), (shoulder + 1, 36),
                  (hand - 1, height - 1), (hand - 1, height + 1), (elbow + 1, 41),
                  (elbow, 39), (elbow, 34)], 'shirt', 'edge')
    sprite.line([(elbow + 1, 37), (elbow + 2, 39)], 'shirt_shade')
    sprite.line([(hand - 1, height), (hand, height + 1), (hand + 1, height)], 'skin')
    if stage < 2:
        sprite.line([(hand, height - 2), (hand + 2, height + 2)], 'pen')
        sprite.line([(hand, height), (hand + 1, height)], 'skin_light')


def draw_frame(view, stroke, stage):
    sprite = Sprite(view)
    legs(sprite, view)
    sweater(sprite, view)
    arms_and_book(sprite, view, stroke, stage)
    head(sprite, view, int(stage >= 3))
    return sprite.image


def export(clips):
    width = max(len(frames) for _, frames, _, _ in clips)
    atlas = Image.new('RGBA', (SIZE * width, SIZE * len(clips)))
    frames_count = sum(len(frames) for _, frames, _, _ in clips)
    source = f'{RES}/{STEM}_spritesheet.png'
    sections = [f'[gd_resource type="SpriteFrames" load_steps={frames_count + 2} format=3]\n',
                f'[ext_resource type="Texture2D" path="{source}" id="1_sheet"]\n']
    entries = []
    for row, (name, frames, fps, loop) in enumerate(clips):
        textures = []
        for col, frame in enumerate(frames):
            x, y = col * SIZE, row * SIZE
            region = f'Atlas_{row}_{col}'
            atlas.paste(frame, (x, y))
            sections.append(f'[sub_resource type="AtlasTexture" id="{region}"]\n'
                            'atlas = ExtResource("1_sheet")\n'
                            f'region = Rect2({x}, {y}, {SIZE}, {SIZE})\nfilter_clip = true\n')
            textures.append(f'{{"duration": 1.0, "texture": SubResource("{region}")}}')
        entries.append('{\n"frames": [' + ',\n'.join(textures) + '],\n'
                       f'"loop": {str(loop).lower()},\n"name": &"{name}",\n"speed": {fps}.0\n}}')
    sections.append('[resource]\nanimations = [' + ',\n'.join(entries) + ']\n')
    atlas.save(ROOT / f'{STEM}_spritesheet.png', optimize=True)
    (ROOT / f'{STEM}_frames.tres').write_text('\n'.join(sections), encoding='utf-8')
    dest = f'res://.godot/imported/{STEM}_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / f'{STEM}_spritesheet.png.import').write_text(f'''[remap]

importer="texture"
type="CompressedTexture2D"
path="{dest}"
metadata={{
"vram_texture": false
}}

[deps]

source_file="{source}"
dest_files=["{dest}"]

[params]

compress/mode=0
mipmaps/generate=false
process/fix_alpha_border=false
process/premult_alpha=false
''', encoding='utf-8')


def place(canvas, tile, pos, scale):
    if scale != 1:
        tile = tile.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
    canvas.paste(tile, pos, tile)


def previews(clips):
    preview = ROOT / 'preview'
    preview.mkdir(exist_ok=True)
    (preview / '.gdignore').touch()
    font = ImageFont.truetype('DejaVuSans.ttf', 16)
    samples = {name: frames[0] for name, frames, _, _ in clips}
    titles = ('Спереди', 'Сзади', 'Слева', 'Справа')
    cell = SIZE * 6
    model = Image.new('RGB', (cell * len(VIEWS), cell + 30), BACKDROP)
    draw = ImageDraw.Draw(model)
    draw.line((0, 30 + 58 * 6, model.width - 1, 30 + 58 * 6), fill=FLOOR)
    for col, (view, title) in enumerate(zip(VIEWS, titles)):
        place(model, samples[f'write_{view}'], (col * cell, 30), 6)
        draw.text((col * cell + 12, 8), title, font=font, fill=LABEL)
    model.save(preview / 'model_sheet_x6.png')

    cell = SIZE * 4
    row_height = cell + 22
    for state in ('write', 'close'):
        rows = [clip for clip in clips if clip[0].startswith(f'{state}_')]
        sheet = Image.new('RGB', (cell * len(rows[0][1]), row_height * len(rows)), BACKDROP)
        draw = ImageDraw.Draw(sheet)
        for row, (name, frames, _, _) in enumerate(rows):
            for col, frame in enumerate(frames):
                x, y = col * cell, row * row_height
                place(sheet, frame, (x, y + 22), 4)
                draw.text((x + 8, y + 3), f'{name}  {col}', font=font, fill=LABEL)
        sheet.save(preview / f'{state}_contact_sheet_x4.png', optimize=True)

    reference = ROOT.parent / 'mysterious_passenger/preview/cast_lineup_x3.png'
    with Image.open(reference) as cast:
        lineup = Image.new('RGB', (cast.width + SIZE * 3 + 34, cast.height), BACKDROP)
        lineup.paste(cast, (0, 0))
        draw = ImageDraw.Draw(lineup)
        draw.line((cast.width, 58 * 3, lineup.width - 1, 58 * 3), fill=FLOOR)
        place(lineup, samples['write_front'], (cast.width + 17, 0), 3)
        draw.text((cast.width + 17 + SIZE * 3 // 2, SIZE * 3 + 14), 'Пассажир с тетрадью',
                  font=ImageFont.truetype('DejaVuSans.ttf', 14), fill=LABEL, anchor='mm')
        lineup.save(preview / 'cast_lineup_x3.png')

    native = Image.new('RGB', (640, 128), BACKDROP)
    draw = ImageDraw.Draw(native)
    draw.text((265, 22), 'Пишет', font=font, fill=LABEL)
    draw.text((265, 86), 'Тетрадь закрыта', font=font, fill=LABEL)
    for row, state in enumerate(('write', 'closed')):
        y = row * 64
        draw.line((0, y + 58, native.width - 1, y + 58), fill=FLOOR)
        for col, view in enumerate(VIEWS):
            place(native, samples[f'{state}_{view}'], (SIZE * col, y), 1)
    native.save(preview / 'readability_100_percent.png')


if __name__ == '__main__':
    clips = [(f'{state}_{view}', [draw_frame(view, *pose) for pose in poses], fps, loop)
             for state, poses, fps, loop in STATES for view in VIEWS]
    export(clips)
    previews(clips)
