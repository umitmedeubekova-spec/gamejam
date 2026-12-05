"""Build the paired passenger at 64 px, including both independently drawn profiles."""
from dataclasses import dataclass
from hashlib import md5
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'preview'
RES = 'res://assets/characters/couple'
DIRECTIONS = ('front', 'back', 'left', 'right')
SIZE = 64
SHEET_BG = (73, 83, 96)
GIF_BG = (113, 117, 124)
PALETTE = {
    'ink': '#392b3c', 'edge': '#59404a', 'light_edge': '#775448',
    'skin_dark': '#936759', 'skin_shadow': '#b07c62', 'skin': '#ce9c75',
    'skin_light': '#e9ba88', 'cream': '#efcf9d', 'blush': '#c68070',
    'eye': '#382e36', 'mouth': '#855348', 'hair': '#49363b', 'hair_light': '#79503e',
    'wine_dark': '#542e48', 'wine_shadow': '#743747', 'wine': '#933f4b', 'wine_light': '#b35a58',
    'blue_dark': '#34454e', 'blue_shadow': '#405a61', 'blue': '#54777b', 'blue_light': '#74a09a',
    'pants_dark': '#43343f', 'pants': '#4e3b47', 'pants_light': '#715056',
    'denim_dark': '#34454e', 'denim': '#405a61', 'denim_light': '#54777b',
    'shoe': '#79503e', 'sole': '#a68c78', 'scarf': '#d4aa53', 'scarf_shadow': '#96733e',
}


@dataclass(frozen=True)
class Clip:
    action: str
    direction: str
    frames: int
    fps: int
    loop: bool = True

    @property
    def name(self):
        return f'{self.action}_{self.direction}'


CLIPS = (
    *(Clip(action, view, count, fps, loop)
      for action, count, fps, loop in (('idle', 6, 5, True), ('walk', 8, 8, True),
                                       ('glance', 6, 6, True), ('shoved', 4, 10, False))
      for view in DIRECTIONS),
    *(Clip('sit', view, 6, 4) for view in ('front', 'back')),
    Clip('smug', 'front', 6, 6),
)


@dataclass(frozen=True)
class Pose:
    x: int
    floor: int
    y: int
    coat: str
    lean: int = 0
    arm_y: int = 0
    arm_x: int = 0
    step: int | None = None
    seated: bool = False
    smile: bool = False
    glance: int = 0


class Sprite:
    def __init__(self):
        self.image = Image.new('RGBA', (SIZE, SIZE))
        self.draw = ImageDraw.Draw(self.image)

    def shape(self, points, fill, border=None):
        self.draw.polygon(points, fill=PALETTE[fill], outline=PALETTE[border] if border else None)

    def line(self, points, color):
        self.draw.line(points, fill=PALETTE[color])

    def point(self, x, y, color):
        self.draw.point((x, y), fill=PALETTE[color])

    def box(self, bounds, color):
        self.draw.rectangle(bounds, fill=PALETTE[color])


def pair_pose(clip, frame):
    direction = clip.direction
    side = direction in ('left', 'right')
    poses = []
    for index, coat in enumerate(('blue', 'wine')):
        if side:
            x = ((40, 24) if direction == 'left' else (24, 40))[index]
            floor = 54 if index == 0 else 57
        else:
            x = ((21, 43) if direction == 'front' else (43, 21))[index]
            floor = 57
        inward = 1 if x < 32 else -1
        y = (22, 25)[index] + floor - 57
        bob = (0, 0, -1, -1, 0, 1)[(frame + index * 2) % 6]
        lean = (0, 0, 0, inward, inward, 0)[(frame + index) % 6]
        arm_x = arm_y = glance = 0
        step = None
        seated = clip.action == 'sit'
        smile = clip.action in ('glance', 'smug', 'sit')
        if clip.action == 'walk':
            step = (frame + index * 3) % 8
            bob = (0, 1, 0, -1, 0, 1, 0, -1)[step]
            arm_x = (0, 0, 1, 1, 0, -1, -1, 0)[step]
            arm_y = (0, -1, -2, -1, 0, 1, 2, 1)[step]
            lean = 0
        elif clip.action in ('glance', 'smug'):
            lean = inward * (0, 1, 2, 2, 1, 0)[frame]
            glance = inward if frame in (1, 2, 3, 4) else 0
            arm_y = (0, -1, -2, -2, -1, 0)[frame]
        elif clip.action == 'shoved':
            # Both stagger as a pair, with the second person catching up one frame later.
            x += ((0, -2, 1, 0), (0, -1, 2, 0))[index][frame]
            bob = (0, 1, 1, 0)[frame]
            arm_x = (0, 4, 2, 0)[frame]
            arm_y = (0, -6, -3, 0)[frame]
            lean = (0, -1, 1, 0)[frame]
        if seated:
            y += 9
        poses.append(Pose(x, floor, y + bob, coat, lean, arm_y, arm_x, step, seated, smile, glance))
    return poses


def legs(sprite, view, pose):
    profile = view in ('left', 'right')
    facing = -1 if view == 'left' else 1
    denim = pose.coat == 'wine'
    for index, side in enumerate((-1, 1)):
        hip = pose.x + side * (1 if profile else 3)
        foot = hip
        sole = pose.floor - int(profile and index == 0)
        if pose.step is not None:
            phase = (pose.step + index * 4) % 8
            if profile:
                foot += facing * (4, 2, -1, -3, -4, -2, 1, 3)[phase]
            elif phase in (2, 5, 6):
                foot += side
            sole = pose.floor - (0, 0, 0, 0, 0, 1, 2, 1)[phase]
        knee = (hip + foot) // 2 + (side if pose.seated else 0)
        knee_y = pose.floor - (5 if pose.seated else 7)
        color = ('denim' if denim else 'pants')
        far = profile and index == 0
        sprite.shape([(hip - 2, pose.y + 17), (hip + 2, pose.y + 17), (knee + 2, knee_y),
                      (foot + 2, sole - 2), (foot - 2, sole - 2), (knee - 2, knee_y)],
                     f'{color}_dark' if far else color, 'ink')
        if not far:
            sprite.line([(knee - 1, knee_y), (foot - 1, sole - 3)], f'{color}_light')
        left, right = ((-3, 2) if facing < 0 else (-2, 3)) if profile else (-2, 2)
        sprite.shape([(foot - 1, sole - 3), (foot + 1, sole - 3), (foot + right, sole - 1),
                      (foot + right, sole), (foot + left, sole), (foot + left, sole - 1)],
                     'hair' if far else 'shoe', 'ink')
        if not far:
            sprite.line([(foot + left + 1, sole - 1), (foot + right - 1, sole - 1)], 'sole')


def head(sprite, view, pose):
    x, y = pose.x + pose.lean, pose.y - 14
    blue = pose.coat == 'blue'
    y += int(not blue)
    sprite.box((x - 1, y + 11, x + 1, pose.y + 1), 'skin_shadow')
    if view in ('front', 'back'):
        if not blue:
            sprite.shape([(x - 4, y + 4), (x + 4, y + 4), (x + 5, y + 12),
                          (x + 4, y + 15), (x - 4, y + 14), (x - 5, y + 12)], 'hair', 'ink')
        sprite.shape([(x - 2, y), (x + 2, y), (x + 4, y + 2), (x + 5, y + 5),
                      (x + 4, y + 10), (x + 2, y + 12), (x - 2, y + 12),
                      (x - 5, y + 8), (x - 5, y + 4)], 'hair', 'ink')
        sprite.line([(x - 4, y + 4), (x - 2, y + 2), (x + 1, y + 1)], 'hair_light')
        if view == 'back':
            if not blue:
                sprite.line([(x - 2, y + 5), (x - 2, y + 9), (x - 3, y + 13)], 'hair_light')
                sprite.line([(x - 3, y + 12), (x + 2, y + 12)], 'scarf_shadow')
            else:
                sprite.line([(x - 1, y + 11), (x + 2, y + 11)], 'skin_dark')
            return
        sprite.shape([(x - 3, y + 6), (x - 1, y + 5), (x + 2, y + 5), (x + 4, y + 7),
                      (x + 3, y + 10), (x + 1, y + 12), (x - 1, y + 12), (x - 4, y + 9)], 'skin')
        sprite.line([(x - 3, y + 7), (x - 3, y + 9), (x - 2, y + 10)], 'skin_light')
        sprite.line([(x + 3, y + 7), (x + 2, y + 10)], 'skin_shadow')
        sprite.point(x - 2 + pose.glance, y + 8, 'eye')
        sprite.point(x + 2 + pose.glance, y + 8, 'eye')
        sprite.point(x, y + 9, 'skin_light')
        if pose.smile:
            sprite.point(x - 2, y + 10, 'blush')
            sprite.line([(x - 1, y + 11), (x + 1, y + 11)], 'mouth')
            sprite.point(x + 1, y + 10, 'mouth')
        else:
            sprite.line([(x - 1, y + 11), (x, y + 11)], 'mouth')
        if not blue:
            sprite.line([(x + 3, y + 4), (x + 4, y + 6), (x + 4, y + 10)], 'hair')
            sprite.point(x - 4, y + 9, 'scarf')
        return
    sign = -1 if view == 'left' else 1
    def points(*items):
        return [(x + sign * dx, y + dy) for dx, dy in items]
    if not blue:
        sprite.shape(points((-5, 5), (-2, 7), (-2, 12), (-3, 15), (-6, 14), (-6, 10)), 'hair', 'ink')
        sprite.line(points((-5, 9), (-5, 12)), 'hair_light')
    sprite.shape(points((-2, 0), (2, 0), (4, 2), (5, 5), (4, 9), (1, 12), (-3, 11), (-5, 8), (-5, 3)),
                 'hair', 'ink')
    sprite.line([(x - 4, y + 3), (x - 2, y + 1), (x + 1, y + 1)], 'hair_light')
    sprite.shape(points((0, 6), (3, 5), (4, 7), (5, 8), (4, 9), (3, 11), (1, 12), (-1, 10)), 'skin', 'edge')
    sprite.point(x + sign * (2 if pose.glance == -sign else 3), y + 7, 'eye')
    sprite.point(x + sign * 4, y + 8, 'skin_light' if sign < 0 else 'skin_shadow')
    sprite.point(x + sign * 2, y + 10, 'mouth')
    if not blue:
        sprite.line(points((-4, 6), (-3, 9), (-3, 12), (-2, 14)), 'hair')
        sprite.point(x - sign, y + 10, 'scarf')


def coat(sprite, view, pose):
    x, y = pose.x, pose.y
    width = 5 if view in ('left', 'right') else 6
    length = 22 if pose.coat == 'wine' and not pose.seated else 19
    base = pose.coat
    sprite.shape([(x - 3, y), (x + 3, y), (x + width, y + 3), (x + width - 1, y + length - 2),
                  (x + 3, y + length), (x - 3, y + length), (x - width, y + length - 2),
                  (x - width, y + 3)], base, 'ink')
    sprite.shape([(x - width + 1, y + 3), (x - 2, y + 1), (x - 2, y + 5),
                  (x - width + 1, y + 12)], f'{base}_light')
    sprite.line([(x + width - 1, y + 5), (x + width - 2, y + length - 3)], f'{base}_shadow')
    sprite.line([(x - width + 1, y + length - 2), (x + width - 2, y + length - 2)], f'{base}_dark')
    if base == 'wine':
        # A short ochre scarf is the warm accent in all views.
        sprite.line([(x - 3, y + 1), (x, y + 2), (x + 3, y + 1)], 'scarf')
        if view != 'back':
            stripe = x - 2 if view == 'left' else x + 1
            sprite.line([(stripe, y + 2), (stripe, y + 7)], 'scarf_shadow')
            sprite.point(stripe - 1, y + 4, 'scarf')
    elif view == 'front':
        sprite.shape([(x - 2, y + 1), (x + 2, y + 1), (x + 1, y + 7), (x - 1, y + 7)], 'cream')
    if view == 'front':
        sprite.line([(x, y + 8), (x, y + length - 3)], f'{base}_dark')
        sprite.line([(x - 4, y + 13), (x - 2, y + 12)], f'{base}_shadow')
    elif view == 'back':
        sprite.line([(x - 3, y + 5), (x + 2, y + 5)], f'{base}_shadow')


def sleeve(sprite, base, shoulder, elbow, hand, light):
    sx, sy = shoulder
    ex, ey = elbow
    hx, hy = hand
    sprite.shape([(sx - 2, sy), (sx + 1, sy - 1), (ex + 2, ey - 1), (hx + 1, hy - 1),
                  (hx + 1, hy + 1), (hx - 1, hy + 1), (ex - 2, ey + 1), (sx - 2, sy + 2)],
                 base if light else f'{base}_shadow', 'edge')
    sprite.line([(sx - 1, sy), (ex - 1, ey)], f'{base}_light' if light else base)
    sprite.box((hx - 1, hy, hx + 1, hy + 1), 'skin_shadow')
    sprite.point(hx - 1, hy, 'skin_light' if light else 'skin')


def arms(sprite, view, pose, clasp):
    x, y = pose.x, pose.y
    inner = 1 if x < 32 else -1
    profile = view in ('left', 'right')
    facing = -1 if view == 'left' else 1
    if profile:
        elbow = (x - facing, y + 10)
        free = (x + facing * (2 + pose.arm_x), y + 16 + pose.arm_y)
        sleeve(sprite, pose.coat, (x - facing * 2, y + 4), elbow, free, view == 'left')
    else:
        free = (x - inner * (7 + pose.arm_x), y + 15 + pose.arm_y)
        if pose.seated:
            free = (x - inner * 3, y + 13)
        sleeve(sprite, pose.coat, (x - inner * 5, y + 3), (x - inner * 7, y + 10),
               free, inner == 1)
    if clasp is not None:
        elbow = (x + inner * (4 if profile else 6), y + 10)
        sleeve(sprite, pose.coat, (x + inner * 4, y + 4), elbow, clasp, inner == -1)


def person(sprite, view, pose, clasp=None):
    legs(sprite, view, pose)
    coat(sprite, view, pose)
    if pose.seated and view == 'front':
        for foot in (pose.x - 3, pose.x + 3):
            sprite.shape([(foot - 2, 51), (foot + 2, 51), (foot + 2, 53), (foot - 2, 53)],
                         'denim' if pose.coat == 'wine' else 'pants', 'edge')
    arms(sprite, view, pose, clasp)
    head(sprite, view, pose)


def render(clip, frame):
    sprite = Sprite()
    first, second = pair_pose(clip, frame)
    side = clip.direction in ('left', 'right')
    hold_y = (first.y + second.y) // 2 + (12 if first.seated else 14)
    hold_y += (0, 1, 1, 0, 0, -1, -1, 0)[frame] if clip.action == 'walk' else 0
    if clip.action == 'shoved':
        hold_y -= (0, 3, 2, 0)[frame]
    center = (first.x + second.x) // 2
    if side:
        # Rear partner's inner arm sits behind the nearer partner's sleeve.
        far_hand = (center, hold_y)
        person(sprite, clip.direction, first, far_hand)
        person(sprite, clip.direction, second, far_hand)
    else:
        left, right = sorted((first, second), key=lambda pose: pose.x)
        person(sprite, clip.direction, left, (center - 1, hold_y))
        person(sprite, clip.direction, right, (center + 1, hold_y))
        sprite.line([(center - 1, hold_y), (center, hold_y), (center + 1, hold_y + 1)], 'skin_light')
    return sprite.image

def place(canvas, frame, origin, scale=1):
    if scale != 1:
        frame = frame.resize((SIZE * scale, SIZE * scale), Image.Resampling.NEAREST)
    canvas.paste(frame, origin, frame)


def contact_sheet(clips, frames):
    cell = SIZE * 4
    row_height = cell + 26
    sheet = Image.new('RGB', (8 * cell, len(clips) * row_height), SHEET_BG)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('DejaVuSans.ttf', 13)
    for row, clip in enumerate(clips):
        for col, frame in enumerate(frames[clip.name]):
            x, y = col * cell, row * row_height
            place(sheet, frame, (x, y + 26), 4)
            draw.text((x + 5, y + 5), f'{clip.name}  {col}', fill=(237, 225, 200), font=font)
    return sheet


def previews(frames):
    PREVIEW.mkdir(exist_ok=True)
    (PREVIEW / '.gdignore').touch()
    cell = SIZE * 6
    model = Image.new('RGB', (cell * len(DIRECTIONS), cell + 32), SHEET_BG)
    draw = ImageDraw.Draw(model)
    font = ImageFont.truetype('DejaVuSans.ttf', 18)
    for col, view in enumerate(DIRECTIONS):
        place(model, frames[f'idle_{view}'][0], (col * cell, 32), 6)
        draw.text((col * cell + 12, 8), view, fill=(239, 220, 190), font=font)
    model.save(PREVIEW / 'model_sheet_x6.png')
    contact_sheet(CLIPS, frames).save(PREVIEW / 'contact_sheet_x4.png', optimize=True)
    contact_sheet(CLIPS[:8], frames).save(PREVIEW / 'idle_walk_contact_sheet_x4.png')
    crowd = Image.new('RGB', (640, 192), SHEET_BG)
    for index in range(25):
        view = ('back', 'left', 'front', 'right')[index % 4]
        action = ('idle', 'walk', 'glance')[index % 3]
        clip = frames[f'{action}_{view}']
        place(crowd, clip[index % len(clip)], (5 + index % 10 * 61, index // 10 * 58))
    crowd.save(PREVIEW / 'readability_100_percent.png')
    for clip in CLIPS:
        images = []
        for frame in frames[clip.name]:
            background = Image.new('RGB', (cell, cell), GIF_BG)
            place(background, frame, (0, 0), 6)
            images.append(background)
        endpoints = [round(i * 100 / clip.fps) * 10 for i in range(clip.frames + 1)]
        durations = [b - a for a, b in zip(endpoints, endpoints[1:])]
        options = {'loop': 0} if clip.loop else {}
        images[0].save(PREVIEW / f'{clip.name}.gif', save_all=True, append_images=images[1:],
                       duration=durations, disposal=2, optimize=False, **options)


def pack(frames):
    atlas = Image.new('RGBA', (8 * SIZE, len(CLIPS) * SIZE))
    frame_count = sum(c.frames for c in CLIPS)
    lines = [f'[gd_resource type="SpriteFrames" load_steps={frame_count + 2} format=3]\n',
             f'[ext_resource type="Texture2D" path="{RES}/couple_spritesheet.png" id="1_sheet"]\n']
    animations = []
    for row, clip in enumerate(CLIPS):
        textures = []
        for col, frame in enumerate(frames[clip.name]):
            x, y = col * SIZE, row * SIZE
            atlas.paste(frame, (x, y))
            region = f'Atlas_{row}_{col}'
            lines.append(f'[sub_resource type="AtlasTexture" id="{region}"]\n'
                         'atlas = ExtResource("1_sheet")\n'
                         f'region = Rect2({x}, {y}, 64, 64)\nfilter_clip = true\n')
            textures.append(f'{{"duration": 1.0, "texture": SubResource("{region}")}}')
        animations.append('{\n"frames": [' + ',\n'.join(textures) + '],\n'
                          f'"loop": {str(clip.loop).lower()},\n"name": &"{clip.name}",\n"speed": {clip.fps}.0\n}}')
    lines.append('[resource]\nanimations = [' + ',\n'.join(animations) + ']\n')
    atlas.save(ROOT / 'couple_spritesheet.png', optimize=True)
    (ROOT / 'couple_frames.tres').write_text('\n'.join(lines))
    source = f'{RES}/couple_spritesheet.png'
    imported = f'res://.godot/imported/couple_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / 'couple_spritesheet.png.import').write_text(f'''[remap]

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
''')


def build():
    frames = {clip.name: [render(clip, i) for i in range(clip.frames)] for clip in CLIPS}
    pack(frames)
    previews(frames)
    print(f'Built {len(CLIPS)} animations / {sum(len(clip) for clip in frames.values())} frames')


if __name__ == '__main__':
    build()
