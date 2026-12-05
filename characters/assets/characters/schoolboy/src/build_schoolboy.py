"""Render the schoolboy, Godot resources, and previews with integer pixel art."""
from dataclasses import dataclass
from hashlib import md5
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'preview'
RES = 'res://assets/characters/schoolboy'
DIRECTIONS = ('front', 'back', 'left', 'right')
SIZE = 64
SHEET_BG = (73, 83, 96)
GIF_BG = (113, 117, 124)
PALETTE = {
    'ink': '#392b3c', 'edge': '#59404a', 'lit_edge': '#775448',
    'skin_dark': '#936759', 'skin_shadow': '#b07c62', 'skin': '#ce9c75',
    'skin_light': '#e9ba88', 'skin_hi': '#f4d2a0', 'blush': '#c68070',
    'eye': '#382e36', 'mouth': '#855348', 'cream': '#efcf9d',
    'pants_dark': '#43343f', 'pants': '#4e3b47', 'pants_mid': '#715056',
    'hair': '#49363b', 'hair_light': '#79503e', 'gold_dark': '#766047',
    'gold': '#b68b42', 'gold_light': '#d4aa53', 'gold_hi': '#e7c474',
    'sole': '#a68c78', 'shoe': '#79503e', 'metal': '#beb6a6',
    'shell': '#57404a', 'shell_hi': '#88634e',
    'jacket_dark': '#34454e', 'jacket_shadow': '#405a61',
    'jacket': '#54777b', 'jacket_light': '#74a09a',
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
                                       ('music', 8, 10, True), ('shoved', 4, 10, False))
      for view in DIRECTIONS),
    *(Clip('sit', view, 6, 4) for view in ('front', 'back')),
    Clip('smug', 'front', 6, 6),
)


@dataclass
class Pose:
    sway: int = 0
    bob: int = 0
    head_bob: int = 0
    arm_x: int = 0
    arm_y: int = 0
    speaker_x: int = 0
    speaker_y: int = 0
    step: int | None = None
    seated: bool = False
    expression: str = 'neutral'


def pose_for(clip, frame):
    if clip.action == 'walk':
        return Pose(sway=(0, -1, -1, 0, 0, 1, 1, 0)[frame],
                    bob=(0, 1, 0, -1, 0, 1, 0, -1)[frame],
                    arm_x=(0, 1, 1, 0, 0, -1, -1, 0)[frame],
                    arm_y=(0, -1, -2, -1, 0, 1, 2, 1)[frame],
                    speaker_y=(0, 0, 1, 0, 0, 0, 1, 0)[frame], step=frame)
    if clip.action == 'music':
        return Pose(sway=(0, -1, -1, 0, 1, 1, 0, 0)[frame],
                    bob=(0, 1, -1, 0, 1, 0, -1, 0)[frame],
                    head_bob=(0, 0, 1, 0, 0, 1, 0, -1)[frame],
                    arm_x=(1, 2, 3, 2, 1, 0, 1, 1)[frame],
                    arm_y=(-3, -5, -8, -7, -4, -2, -5, -4)[frame],
                    speaker_y=(0, 0, -1, -2, -1, 0, -1, 0)[frame], expression='grin')
    if clip.action == 'shoved':
        return Pose(sway=(0, -2, 2, 0)[frame], bob=(0, 2, 1, 0)[frame],
                    head_bob=(0, 1, 0, 0)[frame], arm_x=(0, 5, 3, 0)[frame],
                    arm_y=(0, -7, -4, 0)[frame], speaker_x=(0, -2, 1, 0)[frame],
                    speaker_y=(0, -3, -1, 0)[frame], expression='alert' if frame != 3 else 'neutral')
    if clip.action == 'sit':
        return Pose(sway=(0, 0, 1, 1, 0, 0)[frame], bob=8 + (0, 0, -1, 0, 0, 1)[frame],
                    head_bob=(0, -1, 0, 0, 1, 0)[frame], seated=True)
    if clip.action == 'smug':
        return Pose(sway=(0, -1, 0, 1, 1, 0)[frame], head_bob=(0, 0, -1, 0, 0, -1)[frame],
                    arm_x=(2, 2, 3, 3, 2, 2)[frame], arm_y=(-4, -4, -3, -4, -4, -3)[frame],
                    speaker_y=(0, 0, 0, 0, 1, 1)[frame], expression='grin')
    return Pose(sway=(0, 0, 1, 1, 0, 0)[frame], bob=(0, 1, 0, -1, 0, 0)[frame],
                head_bob=(0, -1, 0, 0, 1, 0)[frame], speaker_y=(0, 0, 0, 0, 0, 1)[frame],
                expression='blink' if frame == 4 else 'neutral')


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


def legs(sprite, view, pose):
    profile = view in ('left', 'right')
    facing = -1 if view == 'left' else 1
    for index, side in enumerate((-1, 1)):
        far = profile and index == 0
        hip = 32 + pose.sway + (side * (1 if profile else 4))
        y_hip = 42 + pose.bob
        foot_x = 32 + (side * (1 if profile else 4))
        sole = 56 if far else 57
        if pose.step is not None:
            phase = (pose.step + index * 4) % 8
            stride = (5, 2, -1, -4, -5, -2, 1, 4)[phase]
            lift = (0, 0, 0, 0, 0, 2, 3, 2)[phase]
            if profile:
                foot_x += facing * stride
            else:
                foot_x += side if phase in (1, 2, 5, 6) else 0
            sole = 57 - lift
        knee = (hip + foot_x) // 2
        if pose.seated:
            knee = foot_x + side
        knee_y = 51 if not pose.seated else 52
        sprite.shape([(hip - 2, y_hip), (hip + 2, y_hip), (knee + 2, knee_y),
                      (foot_x + 2, sole - 2), (foot_x - 2, sole - 2), (knee - 2, knee_y)],
                     'pants_dark' if far else 'pants', 'ink')
        if not far:
            sprite.line([(knee - 1, knee_y), (foot_x - 1, sole - 3)], 'pants_mid')
        if profile:
            lo, hi = (-4, 2) if facing < 0 else (-2, 4)
        else:
            lo, hi = -2, 2
        sprite.shape([(foot_x - 1, sole - 3), (foot_x + 1, sole - 3), (foot_x + hi, sole - 1),
                      (foot_x + hi, sole), (foot_x + lo, sole), (foot_x + lo, sole - 1)],
                     'hair' if far else 'shoe', 'ink')
        if not far:
            sprite.line([(foot_x + lo + 1, sole - 1), (foot_x + hi - 1, sole - 1)], 'sole')


def torso(sprite, view, x, y):
    front = view == 'front'
    back = view == 'back'
    profile = not (front or back)
    left = x - (5 if profile else 7)
    right = x + (5 if profile else 7)
    sprite.shape([(x - 4, y), (x + 3, y), (right, y + 3), (right - 1, y + 16),
                  (x + 4, y + 18), (x - 4, y + 18), (left, y + 16), (left, y + 3)], 'jacket', 'ink')
    sprite.shape([(left + 1, y + 3), (x - 3, y + 1), (x - 3, y + 7), (left + 1, y + 12)], 'jacket_light')
    sprite.shape([(right - 1, y + 4), (right - 1, y + 14), (x + 3, y + 16), (x + 2, y + 12)], 'jacket_shadow')
    sprite.line([(left + 1, y + 16), (right - 2, y + 16)], 'jacket_dark')
    if front:
        sprite.shape([(x - 2, y + 1), (x + 2, y + 1), (x + 1, y + 12), (x - 1, y + 12)], 'cream')
        sprite.line([(x + 2, y + 3), (x + 2, y + 11), (x + 1, y + 15)], 'jacket_dark')
        sprite.line([(x - 5, y + 2), (x - 4, y + 7), (x - 4, y + 10)], 'gold_dark')
        sprite.line([(x + 4, y + 2), (x + 4, y + 5)], 'gold_light')
        sprite.line([(x - 5, y + 13), (x - 3, y + 12)], 'jacket_dark')
    else:
        # Backpack remains behind the body in both profiles.
        bag_x = x if back else x + (5 if view == 'left' else -5)
        width = 5 if back else 3
        sprite.shape([(bag_x - width + 1, y + 3), (bag_x + width - 1, y + 3),
                      (bag_x + width, y + 6), (bag_x + width, y + 13),
                      (bag_x + width - 1, y + 15), (bag_x - width, y + 14), (bag_x - width, y + 6)],
                     'gold', 'edge')
        sprite.line([(bag_x - width + 1, y + 6), (bag_x - width + 1, y + 11)], 'gold_light')
        sprite.line([(bag_x - width + 1, y + 11), (bag_x + width - 1, y + 11)], 'gold_dark')
        sprite.point(bag_x, y + 11, 'cream')


def head(sprite, view, x, y, expression):
    sprite.box((x - 2, y + 11, x + 2, y + 13), 'skin_shadow')
    if view in ('front', 'back'):
        sprite.shape([(x - 3, y), (x + 2, y), (x + 5, y + 2), (x + 6, y + 5),
                      (x + 5, y + 9), (x + 2, y + 12), (x - 2, y + 12), (x - 5, y + 10),
                      (x - 6, y + 6), (x - 5, y + 2)], 'hair', 'ink')
        sprite.line([(x - 4, y + 3), (x - 2, y + 1), (x + 1, y + 1)], 'hair_light')
        sprite.line([(x - 4, y + 4), (x - 2, y + 3), (x, y + 3)], 'lit_edge')
        if view == 'back':
            sprite.line([(x - 4, y + 8), (x - 3, y + 10), (x - 1, y + 11)], 'edge')
            sprite.line([(x - 1, y + 11), (x + 2, y + 11)], 'skin_dark')
            return
        sprite.shape([(x - 4, y + 6), (x - 3, y + 5), (x - 1, y + 6), (x + 2, y + 4),
                      (x + 4, y + 6), (x + 5, y + 8), (x + 3, y + 11), (x + 1, y + 12),
                      (x - 2, y + 12), (x - 4, y + 10), (x - 5, y + 8)], 'skin')
        sprite.line([(x - 4, y + 7), (x - 3, y + 9), (x - 2, y + 10)], 'skin_light')
        sprite.line([(x + 4, y + 8), (x + 3, y + 10), (x + 2, y + 11)], 'skin_shadow')
        if expression == 'blink':
            sprite.line([(x - 3, y + 8), (x - 2, y + 8)], 'skin_dark')
            sprite.line([(x + 1, y + 8), (x + 2, y + 8)], 'skin_dark')
        else:
            sprite.point(x - 2, y + 8, 'eye')
            sprite.point(x + 2, y + 8, 'eye')
        sprite.point(x, y + 9, 'skin_hi')
        sprite.point(x - 2, y + 10, 'blush')
        if expression == 'grin':
            sprite.line([(x - 1, y + 10), (x + 2, y + 10)], 'mouth')
            sprite.line([(x - 1, y + 11), (x + 1, y + 11)], 'cream')
        else:
            sprite.line([(x - 1, y + 11), (x + (0 if expression == 'alert' else 1), y + 11)], 'mouth')
        return
    sign = -1 if view == 'left' else 1
    def points(*items):
        return [(x + sign * dx, y + dy) for dx, dy in items]
    sprite.shape(points((-3, 0), (2, 0), (5, 2), (5, 7), (3, 10), (-3, 11), (-5, 8), (-6, 4), (-5, 2)), 'hair', 'ink')
    sprite.line([(x - 4, y + 3), (x - 2, y + 1), (x + 1, y + 1)], 'hair_light')
    sprite.shape(points((-1, 7), (1, 5), (3, 5), (5, 7), (6, 8), (5, 9), (5, 10),
                        (3, 12), (0, 12), (-2, 10)), 'skin', 'edge')
    sprite.line(points((-1, 8), (-1, 9), (0, 10)), 'skin_shadow')
    sprite.point(x + 3 * sign, y + 7, 'skin_dark' if expression == 'blink' else 'eye')
    sprite.point(x + 3 * sign, y + 9, 'blush')
    sprite.point(x + 5 * sign, y + 8, 'skin_hi' if sign < 0 else 'skin_shadow')
    sprite.line(points((3, 10), (4, 10)), 'cream' if expression == 'grin' else 'mouth')


def arm(sprite, shoulder, elbow, hand, light):
    sx, sy = shoulder
    ex, ey = elbow
    hx, hy = hand
    sprite.shape([(sx - 2, sy), (sx + 1, sy - 1), (ex + 2, ey - 1), (hx + 2, hy - 1),
                  (hx + 1, hy + 2), (hx - 1, hy + 2), (ex - 2, ey + 1), (sx - 2, sy + 2)],
                 'jacket' if light else 'jacket_shadow', 'edge')
    sprite.line([(sx - 1, sy), (ex - 1, ey - 1)], 'jacket_light' if light else 'jacket')
    sprite.box((hx - 1, hy, hx + 1, hy + 1), 'skin_shadow')
    sprite.point(hx - 1, hy, 'skin_light' if light else 'skin')


def speaker(sprite, x, y, grille):
    # One continuous silhouette with a recessed carry handle and a horizontal grille.
    sprite.line([(x - 2, y + 1), (x - 2, y - 2), (x + 2, y - 2), (x + 2, y + 1)], 'ink')
    sprite.line([(x - 1, y - 2), (x + 1, y - 2)], 'metal')
    sprite.shape([(x - 4, y), (x + 4, y), (x + 5, y + 2), (x + 5, y + 5),
                  (x + 4, y + 7), (x - 4, y + 7), (x - 5, y + 5), (x - 5, y + 2)], 'shell', 'ink')
    sprite.line([(x - 4, y + 2), (x - 4, y + 5)], 'shell_hi')
    sprite.line([(x - 3, y + 1), (x + 2, y + 1)], 'shell_hi')
    if grille:
        for cone in (x - 2, x + 2):
            sprite.box((cone - 1, y + 3, cone + 1, y + 5), 'ink')
            sprite.point(cone - 1, y + 3, 'metal')
            sprite.point(cone, y + 4, 'pants_mid')
        sprite.point(x + 3, y + 1, 'gold_hi')
    else:
        sprite.line([(x - 2, y + 3), (x + 2, y + 3)], 'edge')
        sprite.line([(x - 2, y + 5), (x + 2, y + 5)], 'pants_dark')


def render(clip, frame):
    pose = pose_for(clip, frame)
    view = clip.direction
    sprite = Sprite()
    x = 32 + pose.sway
    y = 26 + pose.bob
    profile = view in ('left', 'right')
    sign = -1 if view == 'left' else 1
    carrier = -1 if view == 'front' else 1
    if profile:
        carrier = sign
    carry_x = x + carrier * (6 if profile else 9) + pose.speaker_x
    carry_y = y + 15 + pose.speaker_y
    if pose.seated:
        carry_x = x - 3 if view == 'front' else x + 4
        carry_y = y + 12
    carry_hand = (carry_x, carry_y - 2)
    free_shoulder = (x - carrier * (3 if profile else 6), y + 4)
    if profile:
        free_hand = (x + sign * (3 + pose.arm_x), y + 14 + pose.arm_y)
        free_elbow = (x - sign * 2, y + 10 + pose.arm_y // 3)
    else:
        free_hand = (x - carrier * (7 + pose.arm_x), y + 16 + pose.arm_y)
        free_elbow = (x - carrier * (8 + pose.arm_x // 2), y + 11 + pose.arm_y // 3)
    carry_shoulder = (x + carrier * (3 if profile else 6), y + 4)
    carry_elbow = (x + carrier * (5 if profile else 8), y + 10 + pose.speaker_y // 2)
    far_speaker = view == 'left' or (view == 'back' and pose.seated)
    legs(sprite, view, pose)
    if far_speaker:
        arm(sprite, carry_shoulder, carry_elbow, carry_hand, False)
        speaker(sprite, carry_x, carry_y, view == 'left')
    elif view == 'right':
        arm(sprite, free_shoulder, free_elbow, free_hand, False)
    torso(sprite, view, x, y)
    if pose.seated and view == 'front':
        for foot in (28, 36):
            sprite.shape([(foot - 2, 50), (foot + 2, 50), (foot + 2, 53), (foot - 2, 53)], 'pants', 'edge')
            sprite.point(foot - 1, 51, 'pants_mid')
        # Free hand rests beside the speaker on the lap.
        free_elbow = (x + 7, y + 10)
        free_hand = (x + 5, y + 12)
    if view != 'right':
        arm(sprite, free_shoulder, free_elbow, free_hand, free_shoulder[0] < x)
    if not far_speaker:
        arm(sprite, carry_shoulder, carry_elbow, carry_hand, carry_shoulder[0] < x)
        speaker(sprite, carry_x, carry_y, view != 'back')
        sprite.box((carry_x - 1, carry_y - 2, carry_x + 1, carry_y - 1), 'skin_shadow')
        sprite.point(carry_x - 1, carry_y - 2, 'skin_light')
    head(sprite, view, x + (sign if profile else 0), 13 + pose.bob + pose.head_bob, pose.expression)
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
        action = ('idle', 'walk', 'music')[index % 3]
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
             f'[ext_resource type="Texture2D" path="{RES}/schoolboy_spritesheet.png" id="1_sheet"]\n']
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
    atlas.save(ROOT / 'schoolboy_spritesheet.png', optimize=True)
    (ROOT / 'schoolboy_frames.tres').write_text('\n'.join(lines))
    source = f'{RES}/schoolboy_spritesheet.png'
    imported = f'res://.godot/imported/schoolboy_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / 'schoolboy_spritesheet.png.import').write_text(f'''[remap]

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
