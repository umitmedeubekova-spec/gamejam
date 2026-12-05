"""Draw the four idle views, then export the PNG previews and Godot atlas."""

from hashlib import md5
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
STEM = 'mysterious_passenger'
RES = f'res://assets/characters/{STEM}'
SIZE = 64
FPS = 5
VIEWS = ('front', 'back', 'left', 'right')
POSES = ((0, 0), (0, 1), (1, 1), (1, 0), (0, 0), (0, -1))
BACKGROUND = '#454f5c'
TEXT = '#efdcbf'
FLOOR = '#5c6774'

# Shared contour, skin, wool, and teal shades from the existing cast.
PALETTE = {
    'ink': '#392b3c', 'edge': '#59404a', 'cloth_dark': '#43343f',
    'cloth': '#57404a', 'cloth_light': '#715056', 'thread': '#775448',
    'teal_dark': '#34454e', 'teal_shadow': '#405a61', 'teal': '#54777b',
    'hair': '#49363b', 'skin_dark': '#936759', 'skin_shadow': '#b07c62',
    'skin': '#ce9c75', 'skin_light': '#e9ba88', 'shoe': '#79503e',
    'sole': '#88634e',
}


class Sprite:
    def __init__(self):
        self.image = Image.new('RGBA', (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.image)

    def shape(self, points, fill, edge=None):
        color = PALETTE[edge] if edge else None
        self.draw.polygon([(32 + x, y) for x, y in points], fill=PALETTE[fill], outline=color)

    def line(self, points, color):
        self.draw.line([(32 + x, y) for x, y in points], fill=PALETTE[color])


def legs(sprite, facing):
    feet = ((-4, 57), (4, 57)) if not facing else ((-2, 56), (1, 57))
    for index, (x, sole) in enumerate(feet):
        far = facing and index == 0
        sprite.shape([(x - 2, 44), (x + 2, 44), (x + 2, sole - 2),
                      (x - 2, sole - 2)], 'teal_dark' if far else 'teal_shadow', 'ink')
        if not far:
            sprite.line([(x - 1, 48), (x - 1, sole - 3)], 'teal')
        left = x - (4 if facing == -1 else 2)
        right = x + (4 if facing == 1 else 2)
        sprite.shape([(x - 1, sole - 3), (x + 1, sole - 3), (right, sole - 1),
                      (right, sole), (left, sole), (left, sole - 1)], 'shoe', 'ink')
        if not far:
            sprite.line([(left + 1, sole - 1), (right - 1, sole - 1)], 'sole')


def body(sprite, view, facing, breath):
    width = 7 if facing else 9
    top = 23 + breath
    hem = 47
    sprite.shape([(-3, top - 2), (3, top - 2), (width - 1, top + 1),
                  (width, top + 6), (width - 1, 38), (width, hem - 2),
                  (width - 3, hem), (-width + 2, hem), (-width, hem - 2),
                  (-width + 1, 37), (-width, top + 5), (-width + 2, top + 1)], 'cloth', 'ink')
    sprite.shape([(-width + 1, top + 5), (-3, top), (-2, top + 3),
                  (-3, 34), (-3, 44), (-width + 2, 45), (-width + 2, 36)], 'cloth_light')
    sprite.shape([(2, top + 1), (width - 2, top + 3), (width - 2, 37),
                  (width - 1, 45), (width - 3, 46), (2, 46), (3, 37)], 'cloth_dark')
    sprite.line([(-width + 3, 45), (width - 3, 45)], 'edge')

    if view == 'front':
        sprite.line([(1, top + 7), (1, 45)], 'ink')
        sprite.line([(-1, top + 7), (-1, 43)], 'thread')
        for x in (-1, 1):
            sprite.shape([(x * 6, top + 3), (x * 9, top + 4), (x * 10, 34),
                          (x * 8, 39), (x * 5, 39), (x * 4, 36), (x * 6, 33)],
                         'cloth' if x < 0 else 'cloth_dark', 'edge')
            sprite.line([(x * 4, 36), (x * 7, 40)], 'ink')
        sprite.line([(-8, top + 6), (-9, 33), (-8, 35)], 'cloth_light')
    elif view == 'back':
        sprite.line([(-6, top + 5), (-3, top + 7), (3, top + 7), (6, top + 5)], 'edge')
        sprite.line([(0, top + 8), (0, 44), (2, 46)], 'cloth_dark')
        sprite.line([(-7, top + 7), (-7, 34), (-5, 39)], 'edge')
        sprite.line([(7, top + 7), (7, 34), (5, 39)], 'edge')
    else:
        sprite.shape([(-3, top + 2), (1, top + 1), (3, top + 4), (1, 33),
                      (facing * 5, 36), (facing * 4, 40), (-2, 38), (-4, 32)],
                     'cloth' if facing == 1 else 'cloth_light', 'edge')
        sprite.line([(-3, top + 5), (-3, 31), (-1, 35)], 'cloth_light')
        sprite.line([(facing * 3, 36), (facing * 5, 41)], 'ink')


def head(sprite, view, facing, breath, tilt):
    y = 8 + breath + tilt

    def points(*coords):
        return [((facing or 1) * x, y + dy) for x, dy in coords]

    if facing:
        sprite.shape(points((-5, 5), (3, 5), (4, 9), (6, 10), (4, 11),
                            (3, 13), (0, 14), (-4, 12), (-5, 9)), 'skin_dark', 'edge')
        sprite.shape(points((-5, 6), (-1, 7), (-1, 10), (-3, 12), (-5, 10)), 'hair')
        sprite.line(points((0, 10), (0, 11)), 'skin_shadow')
        sprite.line(points((4, 10), (5, 10)), 'skin' if facing < 0 else 'skin_shadow')
    else:
        sprite.shape(points((-4, 5), (4, 5), (5, 9), (3, 13), (1, 14),
                            (-2, 14), (-5, 10)), 'hair' if view == 'back' else 'skin_dark', 'edge')
        if view == 'front':
            sprite.line(points((-3, 10), (-2, 12), (1, 12)), 'skin_shadow')
            sprite.line(points((-1, 11), (0, 11)), 'skin')
        else:
            sprite.line(points((-2, 13), (1, 13)), 'skin_dark')

    cap = [(-6, 3), (-4, 1), (0, 0), (4, 1), (5, 3), (6, 6), (4, 8), (-5, 8), (-6, 6)]
    sprite.shape(points(*cap), 'teal_dark', 'ink')
    # Draw the highlight in screen coordinates so both profiles share the upper-left light.
    sprite.shape([(-5, y + 3), (-3, y + 2), (0, y + 1), (1, y + 2),
                  (0, y + 4), (-5, y + 5)], 'teal_shadow')
    sprite.line([(-4, y + 3), (-2, y + 2), (-1, y + 2)], 'teal')
    if facing:
        sprite.shape(points((-4, 6), (5, 6), (8, 8), (7, 9), (3, 9), (-3, 8)), 'teal_dark', 'ink')
        start = min(facing * 4, facing * 6)
        sprite.line([(start, y + 7), (start + 1, y + 7)], 'teal_shadow')
    elif view == 'front':
        sprite.shape(points((-6, 6), (5, 6), (7, 8), (5, 9), (-5, 10), (-7, 9)), 'teal_dark', 'ink')
        sprite.line(points((-5, 8), (-2, 7), (3, 7)), 'teal_shadow')
    else:
        sprite.line(points((-4, 6), (3, 6)), 'teal_shadow')
        sprite.line(points((-1, 7), (1, 7)), 'hair')


def collar(sprite, view, facing, breath):
    y = 20 + breath
    if view == 'front':
        sprite.shape([(-6, y), (-2, y + 2), (0, y + 6), (-2, y + 9),
                      (-4, y + 5), (-6, y + 4)], 'cloth_light', 'ink')
        sprite.shape([(5, y), (6, y + 3), (4, y + 6), (1, y + 9),
                      (0, y + 6), (2, y + 2)], 'cloth_dark', 'ink')
        sprite.line([(-5, y + 1), (-3, y + 3)], 'thread')
    elif view == 'back':
        sprite.shape([(-5, y), (-2, y + 1), (2, y + 1), (5, y),
                      (5, y + 4), (0, y + 6), (-5, y + 4)], 'cloth', 'ink')
        sprite.line([(-4, y + 1), (-2, y + 2), (1, y + 2)], 'cloth_light')
    else:
        sprite.shape([(-4 * facing, y + 1), (0, y + 2), (5 * facing, y),
                      (5 * facing, y + 4), (3 * facing, y + 8),
                      (-1 * facing, y + 6), (-4 * facing, y + 4)], 'cloth', 'ink')
        sprite.line([(-3, y + 2), (-1, y + 3), (1, y + 3)], 'cloth_light')


def render(view, breath, tilt):
    facing = {'left': -1, 'right': 1}.get(view, 0)
    sprite = Sprite()
    legs(sprite, facing)
    body(sprite, view, facing, breath)
    head(sprite, view, facing, breath, tilt)
    collar(sprite, view, facing, breath)
    return sprite.image


def place(canvas, sprite, xy, scale=1):
    if scale != 1:
        sprite = sprite.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
    canvas.paste(sprite, xy, sprite)


def cast_tiles(front):
    refs = [('student', 'Студент'), ('babushka', 'Әже'), ('baby', 'Бөпе'),
            ('schoolboy', 'Школьник'), ('couple', 'Влюблённые'), ('crowd', 'Пассажир')]
    tiles = []
    for asset, label in refs:
        filename = 'babushka_atlas.png' if asset == 'babushka' else f'{asset}_spritesheet.png'
        with Image.open(ROOT.parent / asset / filename) as sheet:
            tiles.append((label, sheet.crop((0, 0, SIZE, SIZE)).convert('RGBA')))
    return tiles + [('Таинственный пассажир', front)]


def previews(frames):
    preview = ROOT / 'preview'
    preview.mkdir(exist_ok=True)
    (preview / '.gdignore').touch()
    font = ImageFont.truetype('DejaVuSans.ttf', 18)
    labels = ('Спереди', 'Сзади', 'Слева', 'Справа')
    cell = SIZE * 6
    model = Image.new('RGB', (cell * len(VIEWS), cell + 32), BACKGROUND)
    draw = ImageDraw.Draw(model)
    draw.line((0, 32 + 58 * 6, model.width - 1, 32 + 58 * 6), fill=FLOOR)
    for column, (view, label) in enumerate(zip(VIEWS, labels)):
        place(model, frames[view][0], (column * cell, 32), 6)
        draw.text((column * cell + 12, 8), label, font=font, fill=TEXT)
    model.save(preview / 'model_sheet_x6.png')

    cell = SIZE * 4
    row_height = cell + 24
    contact = Image.new('RGB', (cell * len(POSES), row_height * len(VIEWS)), BACKGROUND)
    draw = ImageDraw.Draw(contact)
    small_font = ImageFont.truetype('DejaVuSans.ttf', 14)
    for row, view in enumerate(VIEWS):
        for col, tile in enumerate(frames[view]):
            x, y = col * cell, row * row_height
            place(contact, tile, (x, y + 24), 4)
            draw.text((x + 8, y + 4), f'idle_{view}  {col}', font=small_font, fill=TEXT)
    contact.save(preview / 'contact_sheet_x4.png', optimize=True)

    tiles = cast_tiles(frames['front'][0])
    cell = SIZE * 3
    lineup = Image.new('RGB', (cell * len(tiles) + 34, cell + 38), BACKGROUND)
    draw = ImageDraw.Draw(lineup)
    draw.line((0, 58 * 3, lineup.width - 1, 58 * 3), fill=FLOOR)
    for col, (label, tile) in enumerate(tiles):
        x = col * cell + (17 if col == len(tiles) - 1 else 0)
        place(lineup, tile, (x, 0), 3)
        draw.text((x + cell // 2, cell + 14), label, font=small_font, fill=TEXT, anchor='mm')
    lineup.save(preview / 'cast_lineup_x3.png')

    native = Image.new('RGB', (640, 136), BACKGROUND)
    row_tiles = [[tile for _, tile in tiles], [frames[view][0] for view in VIEWS]]
    draw = ImageDraw.Draw(native)
    for row, sprites in enumerate(row_tiles):
        y = row * 64
        draw.line((0, y + 58, native.width - 1, y + 58), fill=FLOOR)
        for col, tile in enumerate(sprites):
            place(native, tile, (8 + 64 * col, y))
    native.save(preview / 'readability_100_percent.png')


def export_atlas(frames):
    atlas = Image.new('RGBA', (SIZE * len(POSES), SIZE * len(VIEWS)))
    total = len(POSES) * len(VIEWS)
    source = f'{RES}/{STEM}_spritesheet.png'
    lines = [f'[gd_resource type="SpriteFrames" load_steps={total + 2} format=3]\n',
             f'[ext_resource type="Texture2D" path="{source}" id="1_sheet"]\n']
    animations = []
    for row, view in enumerate(VIEWS):
        textures = []
        for col, frame in enumerate(frames[view]):
            x, y = col * SIZE, row * SIZE
            region = f'Atlas_{row}_{col}'
            atlas.paste(frame, (x, y))
            lines.append(f'[sub_resource type="AtlasTexture" id="{region}"]\n'
                         'atlas = ExtResource("1_sheet")\n'
                         f'region = Rect2({x}, {y}, {SIZE}, {SIZE})\nfilter_clip = true\n')
            textures.append(f'{{"duration": 1.0, "texture": SubResource("{region}")}}')
        animations.append('{\n"frames": [' + ',\n'.join(textures) + '],\n'
                          f'"loop": true,\n"name": &"idle_{view}",\n"speed": {FPS}.0\n}}')
    lines.append('[resource]\nanimations = [' + ',\n'.join(animations) + ']\n')
    atlas.save(ROOT / f'{STEM}_spritesheet.png', optimize=True)
    (ROOT / f'{STEM}_frames.tres').write_text('\n'.join(lines), encoding='utf-8')
    imported = f'res://.godot/imported/{STEM}_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / f'{STEM}_spritesheet.png.import').write_text(f'''[remap]

importer="texture"
type="CompressedTexture2D"
path="{imported}"
metadata={{
"vram_texture": false
}}

[deps]

source_file="{source}"
dest_files=["{imported}"]

[params]

compress/mode=0
mipmaps/generate=false
process/fix_alpha_border=false
process/premult_alpha=false
''', encoding='utf-8')


if __name__ == '__main__':
    frames = {view: [render(view, *pose) for pose in POSES] for view in VIEWS}
    export_atlas(frames)
    previews(frames)
