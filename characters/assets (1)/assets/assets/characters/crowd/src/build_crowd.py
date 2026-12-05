"""Build the base commuter's original 64 px sprites, atlas, and previews."""
from dataclasses import dataclass
from hashlib import md5
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'preview'
RES = 'res://assets/characters/crowd'
DIRECTIONS = ('front', 'back', 'left', 'right')
SIZE = 64
SHEET_BG = (73, 83, 96)
GIF_BG = (113, 117, 124)
PALETTE = {
    'ink': '#392b3c', 'edge': '#59404a', 'lit_edge': '#775448',
    'skin_dark': '#936759', 'skin_shadow': '#b07c62', 'skin': '#ce9c75',
    'skin_light': '#e9ba88', 'skin_hi': '#f4d2a0', 'blush': '#c68070',
    'eye': '#382e36', 'mouth': '#855348', 'hair': '#49363b',
    'cap_dark': '#34454e', 'cap_shadow': '#405a61', 'cap': '#54777b', 'cap_light': '#74a09a',
    'coat_dark': '#766047', 'coat_shadow': '#a68c78', 'coat': '#c5ac87', 'coat_light': '#ddc59e',
    'collar_dark': '#4e3b47', 'collar': '#715056', 'zip': '#efcf9d',
    'pants_dark': '#43343f', 'pants': '#57404a', 'pants_light': '#715056',
    'shoe': '#79503e', 'sole': '#88634e',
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
    *(Clip(action, direction, count, fps, loop)
      for action, count, fps, loop in (('idle', 6, 5, True), ('walk', 8, 8, True),
                                       ('shoved', 4, 10, False))
      for direction in DIRECTIONS),
    *(Clip('sit', direction, 6, 4) for direction in ('front', 'back')),
)


@dataclass(frozen=True)
class Pose:
    sway: int = 0
    bob: int = 0
    head: int = 0
    arm_x: int = 0
    arm_y: int = 0
    step: int | None = None
    seated: bool = False
    face: str = 'neutral'


def pose_for(clip, frame):
    if clip.action == 'walk':
        return Pose(sway=(0, -1, -1, 0, 0, 1, 1, 0)[frame],
                    bob=(0, 1, 0, -1, 0, 1, 0, -1)[frame],
                    head=(0, -1, 0, 0, 0, -1, 0, 0)[frame],
                    arm_y=(0, -1, -2, -1, 0, 1, 2, 1)[frame], step=frame)
    if clip.action == 'shoved':
        return Pose(sway=(0, -2, 1, 0)[frame], bob=(0, 2, 1, 0)[frame],
                    head=(0, 1, 0, 0)[frame], arm_x=(0, 5, 3, 0)[frame],
                    arm_y=(0, -7, -5, 0)[frame], face='alert' if frame != 3 else 'neutral')
    seated = clip.action == 'sit'
    return Pose(sway=(0, 0, 1, 1, 0, 0)[frame],
                bob=(9 if seated else 0) + (0, 1, 0, 0, -1, 0)[frame],
                head=(0, -1, 0, 1, 0, 0)[frame], arm_y=(0, 0, -1, 0, 0, 1)[frame],
                seated=seated, face='blink' if frame == 4 else 'neutral')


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


def legs(sprite, direction, pose):
    profile = direction in ('left', 'right')
    facing = -1 if direction == 'left' else 1
    for index, side in enumerate((-1, 1)):
        far = profile and index == 0
        foot_x = 32 + side * (1 if profile else 4)
        hip_x = foot_x + pose.sway
        sole = 56 if far else 57
        if pose.step is not None:
            phase = (pose.step + index * 4) % 8
            if profile:
                foot_x = hip_x - pose.sway + facing * (5, 3, 0, -4, -5, -2, 1, 4)[phase]
            elif phase in (1, 2, 5, 6):
                foot_x += side
            sole = 57 - (0, 0, 0, 0, 0, 2, 3, 2)[phase]
        knee_x = (foot_x + hip_x) // 2 + (side if pose.seated else 0)
        knee_y = 52 if pose.seated else 49
        hip_y = min(knee_y - 2, 40 + pose.bob)
        sprite.shape([(hip_x - 2, hip_y), (hip_x + 2, hip_y), (knee_x + 2, knee_y),
                      (foot_x + 2, sole - 2), (foot_x - 2, sole - 2), (knee_x - 2, knee_y)],
                     'pants_dark' if far else 'pants', 'ink')
        if not far:
            sprite.line([(knee_x - 1, knee_y - 3), (foot_x - 1, sole - 3)], 'pants_light')
        left, right = ((-4, 2) if facing < 0 else (-2, 4)) if profile else (-2, 2)
        sprite.shape([(foot_x - 1, sole - 3), (foot_x + 1, sole - 3), (foot_x + right, sole - 1),
                      (foot_x + right, sole), (foot_x + left, sole), (foot_x + left, sole - 1)],
                     'hair' if far else 'shoe', 'ink')
        if not far:
            sprite.line([(foot_x + left + 1, sole - 1), (foot_x + right - 1, sole - 1)], 'sole')


def coat(sprite, direction, x, y, seated):
    side = direction in ('left', 'right')
    width = 6 if side else 7
    hem = 18 if seated else 23
    sprite.shape([(x - 3, y), (x + 3, y), (x + width, y + 3), (x + width - 1, y + 9),
                  (x + width, y + hem - 1), (x + 4, y + hem), (x - 4, y + hem),
                  (x - width, y + hem - 1), (x - width + 1, y + 8), (x - width, y + 3)], 'coat', 'ink')
    sprite.shape([(x - width + 1, y + 4), (x - 3, y + 1), (x - 2, y + 5),
                  (x - 3, y + hem - 3), (x - width + 1, y + hem - 3)], 'coat_light')
    sprite.shape([(x + width - 1, y + 4), (x + width - 2, y + 9), (x + width - 1, y + hem - 2),
                  (x + 1, y + hem - 2), (x + 3, y + hem - 5), (x + 2, y + 8)], 'coat_shadow')
    sprite.line([(x - 4, y + hem - 2), (x + 3, y + hem - 2)], 'coat_dark')
    if direction == 'front':
        sprite.shape([(x - 3, y + 1), (x, y + 3), (x + 3, y + 1), (x + 1, y + 7), (x - 1, y + 7)],
                     'collar', 'collar_dark')
        sprite.line([(x, y + 7), (x, y + hem - 2)], 'coat_dark')
        sprite.point(x, y + 8, 'zip')
        for sign in (-1, 1):
            sprite.line([(x + sign * 2, y + 15), (x + sign * 4, y + 13)], 'coat_dark')
    elif direction == 'back':
        sprite.line([(x - 3, y + 1), (x + 3, y + 1)], 'collar_dark')
        sprite.line([(x - 4, y + 5), (x + 4, y + 5)], 'coat_shadow')
        sprite.line([(x, y + hem - 4), (x, y + hem - 1)], 'coat_dark')
    else:
        facing = -1 if direction == 'left' else 1
        sprite.line([(x + facing * 3, y + 1), (x + facing * 4, y + 5)], 'collar_dark')
        sprite.line([(x + facing * 2, y + 16), (x + facing * 4, y + 13)], 'coat_dark')


def hat(sprite, x, y):
    sprite.shape([(x - 3, y), (x + 2, y), (x + 4, y + 1), (x + 5, y + 3),
                  (x + 5, y + 6), (x + 3, y + 7), (x - 4, y + 7), (x - 6, y + 6),
                  (x - 6, y + 3), (x - 5, y + 1)], 'cap_shadow', 'ink')
    sprite.shape([(x - 5, y + 3), (x - 3, y + 1), (x, y + 1), (x - 1, y + 4), (x - 4, y + 4)], 'cap')
    sprite.line([(x - 5, y + 5), (x + 4, y + 5)], 'cap_dark')
    sprite.line([(x - 5, y + 6), (x + 4, y + 6)], 'cap')
    sprite.line([(x - 4, y + 6), (x - 2, y + 6)], 'cap_light')


def head(sprite, direction, x, y, face):
    sprite.box((x - 2, y + 11, x + 1, y + 15), 'skin_shadow')
    if direction in ('front', 'back'):
        sprite.shape([(x - 4, y + 4), (x + 3, y + 4), (x + 5, y + 7), (x + 4, y + 10),
                      (x + 2, y + 13), (x - 2, y + 13), (x - 5, y + 9)],
                     'skin' if direction == 'front' else 'hair', 'edge')
        if direction == 'front':
            sprite.line([(x - 4, y + 8), (x - 3, y + 10), (x - 2, y + 11)], 'skin_light')
            sprite.line([(x + 3, y + 8), (x + 2, y + 11)], 'skin_shadow')
            for dx in (-2, 2):
                sprite.point(x + dx, y + 8, 'skin_dark' if face == 'blink' else 'eye')
            sprite.point(x, y + 9, 'skin_hi')
            sprite.point(x - 2, y + 10, 'blush')
            sprite.line([(x - 1, y + 11), (x + 1, y + 11)], 'mouth')
            if face == 'alert':
                sprite.point(x, y + 12, 'mouth')
        else:
            sprite.line([(x - 2, y + 12), (x + 2, y + 12)], 'skin_shadow')
    else:
        sign = -1 if direction == 'left' else 1
        def points(*items):
            return [(x + sign * dx, y + dy) for dx, dy in items]
        sprite.shape(points((-5, 5), (3, 4), (4, 7), (4, 8), (6, 9), (4, 10), (3, 12), (1, 13),
                            (-3, 12), (-5, 9)), 'skin', 'edge')
        sprite.shape(points((-5, 6), (-1, 7), (-1, 9), (-3, 11), (-4, 10)), 'hair')
        sprite.line(points((0, 9), (0, 10)), 'skin_shadow')
        sprite.point(x + sign * 3, y + 8, 'skin_dark' if face == 'blink' else 'eye')
        sprite.point(x + sign * 5, y + 9, 'skin_light' if sign < 0 else 'skin_shadow')
        sprite.point(x + sign * 3, y + 11, 'mouth')
    hat(sprite, x, y)


def sleeve(sprite, shoulder, elbow, hand, light):
    sx, sy = shoulder
    ex, ey = elbow
    hx, hy = hand
    sprite.shape([(sx - 2, sy), (sx + 1, sy - 1), (ex + 2, ey - 1), (hx + 1, hy - 2),
                  (hx + 1, hy + 1), (hx - 1, hy + 1), (ex - 2, ey + 1), (sx - 2, sy + 2)],
                 'coat' if light else 'coat_shadow', 'edge')
    sprite.line([(sx - 1, sy), (ex - 1, ey)], 'coat_light' if light else 'coat')
    sprite.line([(hx - 1, hy - 2), (hx + 1, hy - 2)], 'coat_dark')
    sprite.box((hx - 1, hy, hx + 1, hy + 1), 'skin_shadow')
    sprite.point(hx - 1, hy, 'skin_light' if light else 'skin')


def arm_points(direction, pose, x, y, index):
    sign = -1 if index == 0 else 1
    swing = (1 if index == 0 else -1) * pose.arm_y if pose.step is not None else pose.arm_y
    if direction in ('left', 'right'):
        facing = -1 if direction == 'left' else 1
        arm_x = (pose.arm_x if index else pose.arm_x // 2) * facing
        round_elbow = sign + facing * (swing // 2)
        return ((x + sign, y + 4), (x + round_elbow, y + 12 + swing // 3),
                (x + sign + arm_x + facing * swing, y + 18 + (swing if pose.step is None else -abs(swing) // 2)))
    shoulder = (x + sign * 6, y + 3)
    elbow = (x + sign * (8 + pose.arm_x // 2), y + 12 + swing // 3)
    hand = (x + sign * ((5 if pose.seated else 8) + pose.arm_x), y + (14 if pose.seated else 19) + swing)
    return shoulder, elbow, hand


def render(clip, frame):
    pose = pose_for(clip, frame)
    direction = clip.direction
    sprite = Sprite()
    x, y = 32 + pose.sway, 22 + pose.bob
    profile = direction in ('left', 'right')
    legs(sprite, direction, pose)
    if profile:
        sleeve(sprite, *arm_points(direction, pose, x, y, 0), False)
    coat(sprite, direction, x, y, pose.seated)
    if pose.seated and direction == 'front':
        for foot in (28, 36):
            sprite.shape([(foot - 2, 50), (foot + 2, 51), (foot + 2, 53), (foot - 2, 53)], 'pants', 'edge')
            sprite.point(foot - 1, 51, 'pants_light')
    for index in ((1,) if profile else (0, 1)):
        sleeve(sprite, *arm_points(direction, pose, x, y, index), direction == 'left' or index == 0)
    head(sprite, direction, x + (-1 if direction == 'left' else int(direction == 'right')),
         y - 14 + pose.head, pose.face)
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
        action = 'walk' if index % 3 else 'idle'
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
             f'[ext_resource type="Texture2D" path="{RES}/crowd_spritesheet.png" id="1_sheet"]\n']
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
    atlas.save(ROOT / 'crowd_spritesheet.png', optimize=True)
    (ROOT / 'crowd_frames.tres').write_text('\n'.join(lines))
    source = f'{RES}/crowd_spritesheet.png'
    imported = f'res://.godot/imported/crowd_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / 'crowd_spritesheet.png.import').write_text(f'''[remap]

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
