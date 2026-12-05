"""Draw the Witness at native resolution and export his Godot atlas and previews."""

from hashlib import md5
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


ROOT = Path(__file__).resolve().parents[1]
NAME = 'witness'
RES = f'res://assets/characters/{NAME}'
SIZE = 64
VIEWS = ('front', 'back', 'left', 'right')
BG = '#454f5c'
FLOOR = '#5c6774'
TEXT = '#efdcbf'
COLORS = {
    'ink': '#392b3c', 'edge': '#59404a', 'pants': '#43343f', 'pants_light': '#57404a',
    'shoe': '#49363b', 'sole': '#88634e', 'skin_dark': '#936759', 'skin_shadow': '#b07c62',
    'skin': '#ce9c75', 'skin_light': '#e9ba88', 'eye': '#382e36', 'mouth': '#855348',
    'hair_dark': '#5e5962', 'hair_shadow': '#7c7880', 'hair': '#a29da0', 'hair_light': '#c5baba',
    'blue_dark': '#394857', 'blue_shadow': '#465665', 'blue': '#586f7c', 'blue_light': '#778c94',
    'shirt': '#ddc59e', 'tie': '#773e4b', 'badge': '#b98a45', 'badge_light': '#e2bd71',
}
IDLE = ((0, False), (0, False), (1, False), (1, False), (0, True), (0, False))
# The hand eases out and back. Only the front view is used for the dialogue.
TALK = ((0, False), (1, True), (3, True), (4, False), (4, True),
        (3, False), (2, True), (1, True), (0, False))


class Sprite:
    def __init__(self, view):
        self.image = Image.new('RGBA', (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.image)
        self.sign = -1 if view == 'left' else 1

    def shape(self, points, color, border=None, screen_space=False):
        sign = 1 if screen_space else self.sign
        self.draw.polygon([(32 + sign * x, y) for x, y in points], fill=COLORS[color],
                          outline=COLORS[border] if border else None)

    def line(self, points, color, screen_space=False):
        sign = 1 if screen_space else self.sign
        self.draw.line([(32 + sign * x, y) for x, y in points], fill=COLORS[color])


def legs(sprite, profile):
    feet = ((-2, 56), (1, 57)) if profile else ((-4, 57), (4, 57))
    for index, (x, y) in enumerate(feet):
        far = profile and index == 0
        sprite.shape([(x - 3, 39), (x + 2, 39), (x + 2, y - 3), (x - 2, y - 3)], 'pants', 'ink')
        if not far:
            sprite.line([(x - 1, 45), (x - 1, y - 4)], 'pants_light')
        toe = x + (4 if profile else 2)
        sprite.shape([(x - 1, y - 3), (x + 1, y - 3), (toe, y - 1), (toe, y),
                      (x - 2, y)], 'shoe', 'ink')
        if not far:
            sprite.line([(x - 1, y - 1), (toe - 1, y - 1)], 'sole')


def jacket(sprite, view, shift):
    y = 23 + shift
    profile = view in ('left', 'right')
    width = 6 if profile else 8
    sprite.shape([(-3, y), (3, y), (width - 1, y + 2), (width, y + 6),
                  (width - 1, 40), (width - 3, 43), (-width + 2, 43),
                  (-width, 41), (-width + 1, 35), (-width, y + 5)], 'blue', 'ink')
    sprite.shape([(-width + 1, y + 5), (-3, y + 1), (-2, y + 6), (-3, 40),
                  (-width + 2, 40)], 'blue_light', screen_space=True)
    sprite.shape([(2, y + 2), (width - 1, y + 6), (width - 2, 40), (width - 3, 42),
                  (1, 42), (2, 37)], 'blue_shadow', screen_space=True)
    if view == 'front':
        sprite.shape([(-4, y + 1), (4, y + 1), (2, y + 5), (0, y + 9), (-2, y + 5)], 'shirt', 'blue_dark')
        sprite.shape([(-1, y + 2), (1, y + 2), (1, y + 6), (0, y + 8), (-1, y + 6)], 'tie')
        sprite.line([(-5, y + 3), (-3, y + 5), (-4, y + 6), (0, y + 10), (0, 42)], 'blue_dark')
        sprite.line([(5, y + 3), (3, y + 5), (4, y + 6), (1, y + 9)], 'blue_dark')
        sprite.line([(-6, 38), (-3, 38)], 'blue_dark')
        sprite.line([(3, 34), (5, 34)], 'badge')
        sprite.line([(3, 34), (3, 34)], 'badge_light')
        sprite.line([(1, 36), (1, 36)], 'badge')
        sprite.line([(1, 39), (1, 39)], 'badge')
    elif view == 'back':
        sprite.line([(-5, y + 4), (-3, y + 5), (3, y + 5), (5, y + 4)], 'blue_shadow')
        sprite.line([(0, y + 6), (0, 41)], 'blue_dark')
    else:
        sprite.line([(2, y + 1), (4, y + 3), (4, y + 7)], 'blue_dark')
        sprite.line([(3, y + 2), (4, y + 3)], 'shirt')
        sprite.line([(4, y + 4), (4, y + 5)], 'tie')


def arms(sprite, view, shift, gesture):
    y = 26 + shift
    if view in ('left', 'right'):
        sprite.shape([(-4, y), (-1, y), (1, y + 3), (0, 36), (-3, 41),
                      (-7, 41), (-7, 39), (-4, 35), (-5, 31)], 'blue_shadow', 'ink')
        sprite.line([(-4, y + 2), (-4, 34), (-6, 38)], 'blue_light')
        sprite.line([(-7, 40), (-6, 40)], 'skin_shadow')
        return
    for side in (-1, 1):
        if side == 1 and gesture:
            continue
        sprite.shape([(side * 6, y), (side * 8, y + 1), (side * 10, 33),
                      (side * 9, 38), (side * 7, 41), (side * 5, 40),
                      (side * 7, 35)], 'blue' if side == -1 else 'blue_shadow', 'edge')
    sprite.line([(-8, y + 2), (-9, 33), (-8, 36)], 'blue_light')
    if view == 'back':
        sprite.shape([(-8, 36), (-6, 35), (-1, 38), (4, 38), (4, 41), (-3, 41)], 'blue', 'blue_dark')
        sprite.shape([(8, 37), (6, 36), (3, 38), (-2, 39), (-2, 42), (4, 41)], 'blue_shadow', 'blue_dark')
        sprite.shape([(-2, 38), (1, 38), (2, 40), (1, 42), (-2, 41), (-3, 39)], 'skin', 'skin_dark')
    elif gesture:
        hand_x = 9 + 2 * gesture
        hand_y = 39 - gesture
        sprite.shape([(6, y), (9, y + 1), (10, 33), (hand_x, hand_y - 1),
                      (hand_x, hand_y + 2), (10, 39), (7, 38), (6, 34)], 'blue_shadow', 'edge')
        sprite.line([(9, 32), (11, 36), (hand_x, hand_y + 1)], 'blue')
        sprite.line([(hand_x, hand_y), (hand_x, hand_y + 2)], 'shirt')
        sprite.shape([(hand_x + 1, hand_y), (hand_x + 2, hand_y - 1),
                      (hand_x + 4, hand_y - 1), (hand_x + 3, hand_y + 1),
                      (hand_x + 1, hand_y + 2)], 'skin', 'skin_dark')
        sprite.line([(hand_x + 2, hand_y), (hand_x + 3, hand_y)], 'skin_light')


def face(sprite, view, shift, speaking, blink):
    y = 7 + shift

    def at(*points):
        return [(x, y + dy) for x, dy in points]

    sprite.shape(at((-2, 12), (2, 12), (2, 17), (-2, 17)), 'skin_shadow', 'edge')
    if view in ('left', 'right'):
        sprite.shape(at((-5, 5), (3, 4), (5, 7), (5, 9), (7, 10),
                        (5, 11), (4, 13), (1, 15), (-3, 13), (-5, 10)), 'skin', 'edge')
        sprite.shape(at((-6, 4), (-4, 1), (0, 0), (4, 1), (5, 4), (3, 6),
                        (1, 5), (-1, 7), (-2, 10), (-4, 11), (-6, 8)), 'hair_shadow', 'ink')
        sprite.line(at((2, 8), (4, 8)), 'hair_dark')
        sprite.line(at((3, 9), (3, 9)), 'skin_dark' if blink else 'eye')
        sprite.line(at((5, 10), (6, 10)), 'skin_light' if view == 'left' else 'skin_shadow')
        sprite.line(at((3, 12), (4, 12)), 'mouth')
    else:
        front = view == 'front'
        sprite.shape(at((-5, 5), (-3, 3), (4, 3), (5, 6), (5, 10), (3, 13),
                        (1, 15), (-2, 15), (-4, 13), (-5, 10)), 'skin' if front else 'hair_dark', 'edge')
        hair = [(-6, 5), (-5, 2), (-2, 0), (2, 0), (5, 2), (6, 4),
                (5, 9), (4, 8), (3, 5), (0, 4), (-3, 6), (-4, 9), (-5, 9)]
        if not front:
            hair = hair[:7] + [(4, 12), (2, 13), (-3, 13), (-5, 11)]
        sprite.shape(at(*hair), 'hair_shadow', 'ink')
        if front:
            sprite.line(at((-3, 8), (-2, 8)), 'hair_dark')
            sprite.line(at((2, 8), (3, 8)), 'hair_dark')
            eye = 'skin_dark' if blink else 'eye'
            sprite.line(at((-2, 9), (-2, 9)), eye)
            sprite.line(at((2, 9), (2, 9)), eye)
            sprite.line(at((-3, 10), (-3, 11)), 'skin_light')
            sprite.line(at((0, 9), (0, 11)), 'skin_light')
            sprite.line(at((3, 10), (3, 11)), 'skin_dark')
            sprite.line(at((-1, 13), (1, 13)), 'mouth')
            if speaking:
                sprite.line(at((-1, 12), (1, 12)), 'mouth')
        else:
            sprite.shape(at((0, 4), (4, 3), (5, 6), (4, 11), (2, 12), (-1, 11),
                            (1, 8)), 'hair_dark')
    sprite.shape(at((-5, 4), (-3, 2), (0, 1), (3, 2), (1, 3), (-2, 3),
                    (-4, 5)), 'hair', screen_space=True)
    sprite.line(at((-4, 4), (-2, 2), (0, 2)), 'hair_light', screen_space=True)


def render(view, shift=0, blink=False, gesture=0, speaking=False):
    sprite = Sprite(view)
    legs(sprite, view in ('left', 'right'))
    jacket(sprite, view, shift)
    arms(sprite, view, shift, gesture)
    face(sprite, view, shift, speaking, blink)
    return sprite.image


def atlas_and_resource(clips):
    width = max(len(frames) for _, frames, _, _ in clips)
    atlas = Image.new('RGBA', (width * SIZE, len(clips) * SIZE))
    total = sum(len(frames) for _, frames, _, _ in clips)
    source = f'{RES}/{NAME}_spritesheet.png'
    resources = [f'[gd_resource type="SpriteFrames" load_steps={total + 2} format=3]\n',
                 f'[ext_resource type="Texture2D" path="{source}" id="1_sheet"]\n']
    animations = []
    for row, (name, frames, fps, loop) in enumerate(clips):
        textures = []
        for col, frame in enumerate(frames):
            x, y = col * SIZE, row * SIZE
            atlas.paste(frame, (x, y))
            region = f'Atlas_{row}_{col}'
            resources.append(f'[sub_resource type="AtlasTexture" id="{region}"]\n'
                             'atlas = ExtResource("1_sheet")\n'
                             f'region = Rect2({x}, {y}, {SIZE}, {SIZE})\nfilter_clip = true\n')
            textures.append(f'{{"duration": 1.0, "texture": SubResource("{region}")}}')
        animations.append('{\n"frames": [' + ',\n'.join(textures) + '],\n'
                          f'"loop": {str(loop).lower()},\n"name": &"{name}",\n"speed": {fps}.0\n}}')
    resources.append('[resource]\nanimations = [' + ',\n'.join(animations) + ']\n')
    atlas.save(ROOT / f'{NAME}_spritesheet.png', optimize=True)
    (ROOT / f'{NAME}_frames.tres').write_text('\n'.join(resources), encoding='utf-8')
    dest = f'res://.godot/imported/{NAME}_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / f'{NAME}_spritesheet.png.import').write_text(f'''[remap]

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


def place(canvas, tile, pos, scale=1):
    if scale != 1:
        tile = tile.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
    canvas.paste(tile, pos, tile)


def previews(clips):
    preview = ROOT / 'preview'
    preview.mkdir(exist_ok=True)
    (preview / '.gdignore').touch()
    font = ImageFont.truetype('DejaVuSans.ttf', 16)
    titles = ('Спереди', 'Сзади', 'Слева', 'Справа')
    model_cell = SIZE * 6
    model = Image.new('RGB', (model_cell * len(VIEWS), model_cell + 30), BG)
    draw = ImageDraw.Draw(model)
    draw.line((0, 30 + 58 * 6, model.width - 1, 30 + 58 * 6), fill=FLOOR)
    native = Image.new('RGB', (384, SIZE), BG)
    ImageDraw.Draw(native).line((0, 58, native.width - 1, 58), fill=FLOOR)
    for col, (title, (_, frames, _, _)) in enumerate(zip(titles, clips)):
        place(model, frames[0], (col * model_cell, 30), 6)
        draw.text((col * model_cell + 12, 8), title, font=font, fill=TEXT)
        place(native, frames[0], (col * SIZE, 0))
    place(native, clips[-1][1][3], (4 * SIZE, 0))
    model.save(preview / 'model_sheet_x6.png')
    native.save(preview / 'readability_100_percent.png')

    dialogue = clips[-1][1]
    cell = SIZE * 4
    row_height = cell + 22
    columns = 5
    sheet = Image.new('RGB', (cell * columns, row_height * 2), BG)
    draw = ImageDraw.Draw(sheet)
    for index, tile in enumerate(dialogue):
        x, y = index % columns * cell, index // columns * row_height
        place(sheet, tile, (x, y + 22), 4)
        draw.text((x + 8, y + 3), f'talk_front  {index}', font=font, fill=TEXT)
    sheet.save(preview / 'dialogue_contact_sheet_x4.png', optimize=True)

    reference = ROOT.parent / 'notebook_passenger/preview/cast_lineup_x3.png'
    with Image.open(reference) as cast:
        cell = SIZE * 3
        lineup = Image.new('RGB', (cast.width + cell, cast.height), BG)
        lineup.paste(cast, (0, 0))
        draw = ImageDraw.Draw(lineup)
        draw.line((cast.width, 58 * 3, lineup.width - 1, 58 * 3), fill=FLOOR)
        place(lineup, clips[0][1][0], (cast.width, 0), 3)
        draw.text((cast.width + cell // 2, cell + 14), 'Свидетель',
                  font=ImageFont.truetype('DejaVuSans.ttf', 14), fill=TEXT, anchor='mm')
        lineup.save(preview / 'cast_lineup_x3.png')


if __name__ == '__main__':
    clips = [(f'idle_{view}', [render(view, shift, blink) for shift, blink in IDLE], 5, True)
             for view in VIEWS]
    clips.append(('talk_front', [render('front', gesture=gesture, speaking=speaking)
                                for gesture, speaking in TALK], 8, False))
    atlas_and_resource(clips)
    previews(clips)
