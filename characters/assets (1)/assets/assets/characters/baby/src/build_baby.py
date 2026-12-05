"""Draw and pack Бөпе at native resolution using the approved model poses."""
from PIL import Image, ImageDraw, ImageFont

from draw_model import ROOT, VIEWS, Sprite, boot, render

RES_BASE = 'res://assets/characters/baby'
ANIMATIONS = (
    *((f'idle_{view}', 4, 5, True) for view in VIEWS),
    *((f'walk_{view}', 6, 8, True) for view in VIEWS),
    ('sit_front', 4, 4, True), ('sit_back', 4, 4, True),
    ('cry_stand', 8, 10, True), ('cry_sit', 8, 10, True),
    ('calm_down', 6, 6, False), ('pushed', 4, 10, False),
)
MODELS = {view: render(view) for view in VIEWS}


def layer(sprite, source, bounds, dx=0, dy=0):
    sprite.image.alpha_composite(source.crop(bounds), (bounds[0] + dx, bounds[1] + dy))


def leg(sprite, view, hip_x, foot_x, sole_y, near):
    knee_x = (hip_x + foot_x) // 2
    fill = 'blouse_light' if near else 'skirt_shadow'
    sprite.shape([(hip_x - 2, 46), (hip_x + 2, 46), (knee_x + 2, 51),
                  (foot_x + 2, sole_y - 2), (foot_x - 2, sole_y - 2), (knee_x - 2, 51)], fill, 'ink')
    sprite.line([(knee_x - 1, 51), (foot_x - 1, sole_y - 3)], 'skirt_light' if near else 'blouse_light')
    boot(sprite, foot_x, sole_y, view, near)


def walk(view, frame):
    sprite = Sprite()
    # Contact, loading, passing, then the same phases on the other foot.
    stride = [3, 0, -2, -3, -1, 1]
    lift = [0, 0, 0, 0, 2, 2]
    sway = [-1, -1, 0, 1, 1, 0][frame]
    bob = [0, 1, 0, 0, 1, 0][frame]
    if view in ('left', 'right'):
        facing = -1 if view == 'left' else 1
        for index, phase in enumerate(((frame + 3) % 6, frame)):
            leg(sprite, view, 32, 32 + facing * stride[phase], 57 - lift[phase], bool(index))
        sway = 0
    else:
        for index, phase in enumerate((frame, (frame + 3) % 6)):
            x = (29, 35)[index]
            extra = (0, 0, 1, 0, 1, 1)[phase]
            leg(sprite, view, x + sway, x + (-1 if index == 0 else 1) * extra,
                57 - lift[phase], index == 0 or view == 'front')
    layer(sprite, idle(view, 0), (0, 23, 64, 51), sway, bob)
    return sprite.image


def idle(view, frame):
    sprite = Sprite()
    model = MODELS[view]
    dx = [0, 0, 1, 0][frame]
    dy = [0, -1, -1, 0][frame]
    layer(sprite, model, (0, 38, 64, 64))
    layer(sprite, model, (0, 23, 64, 39), dx, dy)
    if view == 'front':
        paint_face(sprite, dx, dy, 'calm' if frame != 3 else 'sniff', 0)
    elif view in ('left', 'right'):
        sign = -1 if view == 'left' else 1
        sprite.line([(32 + sign * x + dx, 33 + dy) for x in (2, 3, 4)], 'skin')
        sprite.pixel((32 + sign * 3 + dx, 34 + dy), 'eye')
        sprite.pixel((32 + sign * 2 + dx, 35 + dy), 'skin')
        sprite.pixel((32 + sign * 4 + dx, 36 + dy), 'skin')
        if frame == 3:
            sprite.pixel((29, 40), 'scarf_light')
    elif frame == 3:
        sprite.line([(27, 42), (30, 43), (34, 43)], 'scarf_hi')
    return sprite.image


def seated_legs(view, sway):
    sprite = Sprite()
    front = view == 'front'
    for side in (-1, 1):
        x = 32 + side * 3
        knee = x + (side if front else 0)
        sprite.shape([(x - 2 + sway, 49), (x + 2 + sway, 49), (knee + 2, 52),
                      (x + 2, 55), (x - 2, 55), (knee - 2, 52)], 'blouse_light' if front else 'skirt_shadow', 'ink')
        sprite.line([(knee - 1, 52), (x - 1, 54)], 'skirt_light' if front else 'blouse_light')
        boot(sprite, x, 57, view)
    return sprite


def sitting_base(view, sway=0, bob=0):
    sprite = seated_legs(view, sway)
    front = view == 'front'
    layer(sprite, MODELS[view], (0, 23, 64, 50 if front else 51), sway, 5 + bob)
    if front:
        for side in (-1, 1):
            x = 32 + side * 3
            sprite.shape([(x - 2, 53), (x + 2, 52), (x + 2, 54), (x - 2, 54)], 'blouse_light', 'edge')
            sprite.pixel((x - 1, 53), 'skirt_light')
        paint_face(sprite, sway, 5 + bob, 'calm', 0)
        # Hands rest on the forward planes of the knees.
        sprite.line([(26 + sway, 50 + bob), (28 + sway, 52), (29 + sway, 52)], 'scarf')
        sprite.line([(38 + sway, 50 + bob), (36 + sway, 52), (35 + sway, 52)], 'scarf_shadow')
        sprite.box((27 + sway, 52, 29 + sway, 53), 'skin')
        sprite.box((35 + sway, 52, 37 + sway, 53), 'skin_shadow')
    return sprite


def paint_face(sprite, dx, dy, expression, tears):
    def pt(x, y):
        return x + dx, y + dy

    sprite.shape([pt(28, 33), pt(35, 33), pt(36, 35), pt(35, 37), pt(33, 38), pt(30, 38), pt(28, 37), pt(27, 35)], 'skin')
    sprite.line([pt(27, 35), pt(28, 36), pt(29, 37)], 'skin_light')
    sprite.line([pt(36, 35), pt(35, 37), pt(34, 38)], 'skin_shadow')
    if expression == 'calm':
        sprite.pixel(pt(29, 34), 'eye')
        sprite.pixel(pt(34, 34), 'eye')
        sprite.line([pt(31, 37), pt(33, 37)], 'mouth')
        return
    if expression == 'startled':
        sprite.line([pt(29, 33), pt(29, 34)], 'eye')
        sprite.line([pt(34, 33), pt(34, 34)], 'eye')
        sprite.pixel(pt(32, 36), 'scarf_dark')
        return
    sprite.line([pt(28, 33), pt(29, 34), pt(30, 33)], 'eye')
    sprite.line([pt(33, 33), pt(34, 34), pt(35, 33)], 'eye')
    sprite.pixel(pt(28, 36), 'blush')
    sprite.pixel(pt(35, 36), 'blush')
    if expression == 'wail':
        sprite.shape([pt(31, 35), pt(33, 35), pt(34, 36), pt(34, 37), pt(33, 38), pt(31, 38), pt(30, 37), pt(30, 36)], 'scarf_dark')
        sprite.line([pt(31, 38), pt(32, 38)], 'scarf_hi')
    elif expression == 'inhale':
        sprite.box((*pt(31, 36), *pt(32, 37)), 'scarf_dark')
    else:
        sprite.line([pt(31, 37), pt(32, 36), pt(33, 37)], 'mouth')
    if tears:
        sprite.line([pt(28, 35), pt(28, 34 + tears)], 'hair_light')
        sprite.pixel(pt(35, 35), 'hair_light')
        if tears > 1:
            sprite.pixel(pt(36, 36), 'hair_light')


def sleeve(sprite, shoulder, elbow, hand, left):
    x, y = shoulder
    ex, ey = elbow
    hx, hy = hand
    sprite.shape([(x - 2, y), (x + 1, y - 1), (ex + 2, ey + 1),
                  (hx + 1, hy - 1), (hx + 1, hy + 1), (ex + 1, ey + 2),
                  (ex - 2, ey + 1), (x - 2, y + 2)], 'scarf' if left else 'scarf_shadow', 'ink')
    sprite.line([(x - 1, y), (ex - 1, ey)], 'scarf_hi' if left else 'scarf_light')
    sprite.shape([(hx - 1, hy), (hx, hy - 1), (hx + 1, hy), (hx + 1, hy + 1),
                  (hx, hy + 2), (hx - 1, hy + 1)], 'skin_shadow')
    sprite.pixel((hx - 1, hy), 'skin_light')
    sprite.pixel((hx, hy), 'skin')


def gesture(frame, seated=False, calming=False):
    expressions = ('sniff', 'sniff', 'inhale', 'inhale', 'wail', 'wail', 'wail', 'sniff')
    if calming:
        expressions = ('wail', 'sniff', 'sniff', 'inhale', 'calm', 'calm')
    expression = expressions[frame]
    bob = ([0, 1, 0, -1, 0, -1, 0, 1] if not calming else [0, 1, 0, 0, -1, 0])[frame]
    dy = 5 * seated + bob
    sway = ([0, 0, -1, 0, 0, 1, 0, -1] if not calming else [0, -1, 0, 0, 0, 0])[frame]
    if seated:
        sprite = seated_legs('front', sway)
    else:
        sprite = Sprite()
        layer(sprite, MODELS['front'], (26, 48, 38, 64))
    layer(sprite, MODELS['front'], (26, 23, 38, 50), sway, dy)
    tears = ([1, 1, 0, 0, 2, 2, 2, 1] if not calming else [2, 2, 1, 0, 0, 0])[frame]
    paint_face(sprite, sway, dy, expression, tears)
    left_y = ([38, 36, 39, 40, 37, 35, 37, 38] if not calming else [37, 34, 36, 41, 46, 47])[frame]
    right_y = ([39, 37, 40, 39, 37, 36, 36, 39] if not calming else [38, 40, 35, 42, 46, 47])[frame]
    sleeve(sprite, (27 + sway, 40 + dy), (24 + sway, 43 + dy), (27 + sway, left_y + dy), True)
    sleeve(sprite, (37 + sway, 40 + dy), (40 + sway, 43 + dy), (36 + sway, right_y + dy), False)
    if calming and frame == 5:
        sprite = Sprite()
        layer(sprite, MODELS['front'], (0, 0, 64, 64))
        paint_face(sprite, 0, 0, 'calm', 0)
    return sprite.image


def pushed(frame):
    if frame in (0, 3):
        sprite = Sprite()
        layer(sprite, MODELS['front'], (0, 0, 64, 64))
        paint_face(sprite, 0, 0, 'startled' if frame == 0 else 'calm', 0)
        return sprite.image
    sprite = Sprite()
    sway = -2 if frame == 1 else 1
    leg(sprite, 'front', 29 + sway, 28, 57, True)
    leg(sprite, 'front', 35 + sway, 36, 57, False)
    layer(sprite, MODELS['front'], (26, 23, 38, 50), sway, 1)
    paint_face(sprite, sway, 1, 'startled', 0)
    left, right = (21, 40) if frame == 1 else (24, 43)
    sleeve(sprite, (27 + sway, 41), (left + 2, 43), (left, 40), True)
    sleeve(sprite, (37 + sway, 41), (right - 2, 44), (right, 42), False)
    return sprite.image


def draw_frame(name, frame):
    if name.startswith('idle_'):
        return idle(name[5:], frame)
    if name.startswith('walk_'):
        return walk(name[5:], frame)
    if name in ('sit_front', 'sit_back'):
        return sitting_base(name[4:], [0, 0, 1, 0][frame], [0, -1, 0, 1][frame]).image
    if name in ('cry_stand', 'cry_sit', 'calm_down'):
        return gesture(frame, seated=name == 'cry_sit', calming=name == 'calm_down')
    return pushed(frame)


def write_sprite_frames():
    count = sum(row[1] for row in ANIMATIONS)
    lines = [f'[gd_resource type="SpriteFrames" load_steps={count + 2} format=3]\n',
             f'[ext_resource type="Texture2D" path="{RES_BASE}/baby_spritesheet.png" id="1_sheet"]\n']
    animations = []
    for row, (name, frames, fps, loop) in enumerate(ANIMATIONS):
        clips = []
        for col in range(frames):
            resource_id = f'Atlas_{row}_{col}'
            lines.append(f'[sub_resource type="AtlasTexture" id="{resource_id}"]\n'
                         'atlas = ExtResource("1_sheet")\n'
                         f'region = Rect2({col * 64}, {row * 64}, 64, 64)\nfilter_clip = true\n')
            clips.append(f'{{"duration": 1.0, "texture": SubResource("{resource_id}")}}')
        animations.append('{\n"frames": [' + ',\n'.join(clips) + '],\n'
                          f'"loop": {str(loop).lower()},\n"name": &"{name}",\n"speed": {fps}.0\n}}')
    lines.append('[resource]\nanimations = [' + ',\n'.join(animations) + ']\n')
    (ROOT / 'baby_frames.tres').write_text('\n'.join(lines))


def build():
    atlas = Image.new('RGBA', (512, 896))
    preview = Image.new('RGB', (2048, len(ANIMATIONS) * 278), '#495360')
    labels = ImageDraw.Draw(preview)
    font = ImageFont.truetype('DejaVuSans.ttf', 14)
    for row, (name, count, _, _) in enumerate(ANIMATIONS):
        for col in range(count):
            frame = draw_frame(name, col)
            atlas.paste(frame, (col * 64, row * 64))
            enlarged = frame.resize((256, 256), Image.Resampling.NEAREST)
            x, y = col * 256, row * 278
            labels.text((x + 8, y + 3), f'{name} · {col}', font=font, fill='#f4d2a0')
            preview.paste(enlarged, (x, y + 22), enlarged)
    atlas.save(ROOT / 'baby_spritesheet.png', optimize=True)
    preview.save(ROOT / 'preview.png', optimize=True)
    write_sprite_frames()


if __name__ == '__main__':
    build()
