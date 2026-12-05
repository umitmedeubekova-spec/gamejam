"""Draw and pack the player character at native pixel resolution."""
from dataclasses import dataclass
from hashlib import md5
from pathlib import Path
import json
from math import hypot

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
PREVIEW = ROOT / 'preview'
RES = 'res://assets/characters/student'
DIRECTIONS = ('front', 'back', 'left', 'right')
SIZE = 64
SHEET_BG = (73, 83, 96)
GIF_BG = (113, 117, 124)
DASH_PHASES = ('compress', 'drive', 'travel', 'travel', 'travel', 'brake', 'plant')
PALETTE = {
    'ink': '#392b3c', 'edge': '#59404a', 'lit_edge': '#775448',
    'face_shadow': '#936759', 'skin_shadow': '#b07c62', 'skin': '#ce9c75',
    'skin_light': '#e9ba88', 'skin_hi': '#f4d2a0', 'blush': '#c68070',
    'eye': '#382e36', 'mouth': '#855348',
    'hair_dark': '#43343f', 'hair': '#49363b', 'hair_light': '#79503e',
    'orange_dark': '#743747', 'orange_shadow': '#a75048', 'orange': '#c66b50', 'orange_light': '#e99a65',
    'cream': '#efcf9d', 'cream_shadow': '#a68c78', 'cream_light': '#f4d2a0',
    'pants_dark': '#34454e', 'pants': '#405a61', 'pants_light': '#54777b',
    'sole_dark': '#766047', 'headphones_dark': '#34454e', 'headphones': '#548583', 'headphones_light': '#92b9a4',
    'bag_dark': '#4e3b47', 'bag': '#624b59', 'bag_shadow': '#57404a', 'bag_light': '#8c676e',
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
      for action, count, fps, loop in (('idle', 6, 5, True), ('walk', 8, 8, True), ('dash', 7, 20, False),
                                       ('adjust', 6, 10, False), ('brace', 4, 6, True), ('strain', 6, 6, True))
      for view in DIRECTIONS),
    Clip('victory', 'front', 8, 10, False),
    Clip('defeat', 'front', 8, 8, False),
)


@dataclass(frozen=True)
class Pose:
    bob: int = 0
    sway: int = 0
    lean: int = 0
    head_y: int = 0
    shoulders: int = 0
    step: int | None = None
    dash: int | None = None
    hands: str = 'relaxed'
    gesture: int = 0
    face: str = 'neutral'


def pose_for(clip, i):
    if clip.action == 'walk':
        return Pose(bob=(0, 1, 0, -1, 0, 1, 0, -1)[i], sway=(0, -1, -1, 0, 0, 1, 1, 0)[i],
                    lean=1, shoulders=(0, 0, -1, -1, 0, 0, 1, 1)[i], step=i)
    if clip.action == 'dash':
        return Pose(bob=(2, 1, -1, -2, -1, 1, 1)[i], sway=(0, 0, -1, 0, 1, 0, 0)[i],
                    lean=(1, 3, 5, 5, 4, 2, 1)[i], head_y=(1, 0, 0, 1, 0, 0, 0)[i],
                    shoulders=(0, 1, -1, 0, 1, 1, 0)[i], dash=i, hands='dash', face='focused')
    if clip.action == 'adjust':
        return Pose(bob=(0, 0, 1, 0, 0, 0)[i], head_y=(0, 0, 1, 1, 0, 0)[i],
                    hands='adjust', gesture=(0, 4, 9, 10, 6, 1)[i], face='blink' if i == 3 else 'neutral')
    if clip.action == 'brace':
        return Pose(bob=(2, 1, 2, 2)[i], sway=(0, -1, 0, 1)[i], lean=1, head_y=(0, 1, 0, 1)[i],
                    hands='brace', gesture=(0, 1, 0, -1)[i], face='focused')
    if clip.action == 'strain':
        return Pose(bob=(2, 2, 1, 0, 1, 2)[i], sway=(0, 1, 1, 0, -1, -1)[i],
                    lean=1, head_y=(1, 1, 0, 1, 1, 1)[i], hands='brace', gesture=1,
                    face='tired')
    if clip.action == 'victory':
        return Pose(bob=(1, 0, -1, -2, -1, 0, 0, 0)[i], sway=(0, 0, 1, 1, 1, 0, 0, 0)[i],
                    head_y=(0, -1, -1, 0, 0, 0, -1, 0)[i], hands='victory',
                    gesture=(0, 3, 7, 10, 9, 7, 8, 8)[i], face='smile')
    if clip.action == 'defeat':
        return Pose(bob=(0, 1, 2, 3, 4, 4, 3, 4)[i], sway=(0, 0, -1, -1, 0, 0, 0, 0)[i],
                    lean=1, head_y=(0, 0, 1, 1, 2, 1, 2, 2)[i], hands='defeat',
                    gesture=(0, 2, 4, 5, 6, 6, 5, 6)[i], face='tired')
    return Pose(bob=(0, 1, 1, 0, -1, 0)[i], sway=(0, 0, 1, 1, 0, 0)[i],
                head_y=(0, -1, 0, 0, 1, -1)[i], face='blink' if i == 4 else 'neutral')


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


def facing(view):
    return -1 if view == 'left' else 1


def side_view(view):
    return view in ('left', 'right')


def geometry(view, pose):
    """Return pelvis and shoulder anchors. Feet stay relative to the floor origin."""
    pelvis = (32 + pose.sway, 40 + pose.bob)
    if side_view(view):
        shoulders = (pelvis[0] + facing(view) * pose.lean, 21 + pose.bob)
    else:
        projection = pose.lean // 2 * (1 if view == 'front' else -1)
        shoulders = (pelvis[0], 21 + pose.bob + projection)
    return pelvis, shoulders


def leg(sprite, view, hip, knee, ankle, near):
    hx, hy = hip
    kx, ky = knee
    ax, sole = ankle
    sprite.shape([(hx - 2, hy), (hx + 2, hy), (kx + 2, ky), (ax + 2, sole - 3),
                  (ax - 2, sole - 3), (kx - 2, ky)], 'pants' if near else 'pants_dark', 'ink')
    if near:
        sprite.line([(hx - 1, hy + 3), (kx - 1, ky), (ax - 1, sole - 4)], 'pants_light')
    lo, hi = (-2, 2)
    if side_view(view):
        lo, hi = (-4, 2) if view == 'left' else (-2, 4)
    sprite.shape([(ax - 1, sole - 4), (ax + 1, sole - 4), (ax + hi, sole - 2),
                  (ax + hi, sole), (ax + lo, sole), (ax + lo, sole - 2)],
                 'cream' if near else 'cream_shadow', 'ink')
    stripe = 'sole_dark' if not near else 'cream_shadow'
    sprite.line([(ax + lo + 1, sole - 1), (ax + hi - 1, sole - 1)], stripe)
    if near:
        sprite.point(ax - 1, sole - 3, 'cream_light')


def legs(sprite, view, pose, pelvis):
    px, py = pelvis
    profile = side_view(view)
    direction = facing(view)
    for i, sign in enumerate((-1, 1)):
        spread = 1 if profile else 4
        if pose.hands in ('brace', 'defeat'):
            spread += 1
        hip = (px + sign * spread, py)
        foot = 32 + sign * spread
        sole = 56 if profile and i == 0 else 57
        kx = (hip[0] + foot) // 2
        knee_y = 49
        if pose.step is not None:
            phase = (pose.step + i * 4) % 8
            stride = (5, 3, 0, -4, -5, -2, 1, 4)[phase]
            if profile:
                foot += direction * stride
            else:
                foot += sign if phase in (2, 5, 6) else 0
            sole = 57 - (0, 0, 0, 0, 0, 2, 3, 2)[phase]
            kx = (hip[0] + foot) // 2 + (direction if profile and phase in (5, 6) else 0)
        if pose.dash is not None:
            frame = pose.dash
            if profile:
                track = ((-1, -4, -7, -7, -4, 0, 1), (2, 4, 6, 7, 5, 4, 2))[i]
                foot = 32 + direction * track[frame]
                kx = (hip[0] + foot) // 2 + direction * (1, 2, 2, 2, 1, 1, 0)[frame]
            else:
                foot += sign * (1, 0, -1, -1, -1, 0, 1)[frame]
                kx = (hip[0] + foot) // 2
            sole = 57 - ((0, 0, 2, 4, 3, 1, 0), (0, 2, 3, 2, 0, 0, 0))[i][frame]
            knee_y -= (0, 1, 2, 3, 2, 0, 0)[frame]
        leg(sprite, view, hip, (kx, knee_y), (foot, sole), not profile or i == 1)


def backpack(sprite, view, shoulder, pelvis):
    sx, sy = shoulder
    px, py = pelvis
    if view == 'back':
        left, right = sx - 6, sx + 6
    elif view == 'left':
        left, right = sx + 1, max(px + 8, sx + 5)
    else:
        left, right = min(px - 8, sx - 5), sx - 1
    sprite.shape([(left + 2, sy + 4), (right - 1, sy + 4), (right, sy + 7),
                  (right, py - 2), (right - 2, py), (left + 1, py), (left, py - 3), (left, sy + 7)], 'bag', 'ink')
    sprite.shape([(left + 1, sy + 8), (left + 2, sy + 6), (right - 2, sy + 6),
                  (right - 2, sy + 8), (left + 1, sy + 12)], 'bag_light')
    sprite.line([(left + 1, py - 6), (right - 1, py - 6)], 'bag_shadow')
    sprite.line([(left + 1, py - 5), (left + 1, py - 2)], 'bag_light')
    sprite.point(left + 2, py - 6, 'cream')


def jacket(sprite, view, shoulder, pelvis):
    sx, sy = shoulder
    px, py = pelvis
    width = 6 if side_view(view) else 7
    top = [(sx - 3, sy), (sx + 3, sy), (sx + width, sy + 3)]
    sprite.shape(top + [(px + 7, py - 3), (px + 6, py + 2), (px + 3, py + 4),
                        (px - 4, py + 4), (px - 7, py + 2), (px - 7, py - 3), (sx - width, sy + 4)],
                 'orange', 'ink')
    sprite.shape([(sx - width + 1, sy + 4), (sx - 3, sy + 1), (sx - 2, sy + 5),
                  (px - 4, py - 2), (px - 6, py)], 'orange_light')
    sprite.shape([(sx + width - 1, sy + 4), (sx + 3, sy + 6), (px + 2, py),
                  (px + 3, py + 2), (px + 6, py + 1)], 'orange_shadow')
    sprite.line([(px - 5, py + 2), (px + 4, py + 2)], 'orange_dark')
    if view == 'front':
        sprite.shape([(sx - 3, sy + 1), (sx, sy + 4), (sx + 3, sy + 1), (sx + 2, sy + 7),
                      (sx - 2, sy + 7)], 'cream', 'orange_dark')
        sprite.line([(sx, sy + 7), (px, py + 1)], 'orange_dark')
        sprite.point(sx, sy + 8, 'cream_light')
        sprite.line([(sx - 4, sy + 3), (sx - 4, sy + 7), (px - 4, py - 5)], 'bag_shadow')
        sprite.line([(sx + 4, sy + 3), (sx + 4, sy + 7)], 'bag_dark')
        sprite.line([(px - 5, py - 3), (px - 2, py - 5)], 'orange_shadow')
        sprite.line([(px + 2, py - 5), (px + 4, py - 4)], 'orange_shadow')
    elif view == 'back':
        sprite.shape([(sx - 4, sy + 1), (sx + 3, sy + 1), (sx + 3, sy + 5), (sx, sy + 8),
                      (sx - 3, sy + 6)], 'orange_shadow', 'orange_dark')
        sprite.line([(sx - 3, sy + 2), (sx - 2, sy + 4)], 'orange_light')
    else:
        sign = facing(view)
        sprite.line([(sx + sign * 3, sy + 1), (sx + sign * 5, sy + 4)], 'cream')
        sprite.line([(px + sign * 4, py - 5), (px + sign * 5, py - 4)], 'orange_dark')
        sprite.line([(sx - sign * 3, sy + 1), (sx - sign * 4, sy + 4), (sx - sign * 3, sy + 7)], 'orange_dark')


def headphones(sprite, view, x, y):
    # Broad ear pads and a fine headband stay readable against the hair.
    sprite.line([(x - 5, y + 6), (x - 5, y + 4), (x - 3, y + 1), (x + 2, y + 1),
                 (x + 4, y + 2), (x + 5, y + 5)], 'headphones_dark')
    sprite.line([(x - 4, y + 3), (x - 3, y + 2), (x + 1, y + 2)], 'headphones')
    if side_view(view):
        positions = (x - facing(view) * 2,)
    else:
        positions = (x - 5, x + 5)
    for center in positions:
        sprite.shape([(center - 1, y + 6), (center + 1, y + 6), (center + 2, y + 7),
                      (center + 2, y + 10), (center + 1, y + 11), (center - 1, y + 11),
                      (center - 2, y + 10), (center - 2, y + 7)], 'headphones', 'ink')
        sprite.line([(center - 1, y + 7), (center - 1, y + 9)], 'headphones_light')
        sprite.point(center + 1, y + 9, 'headphones_dark')


def head(sprite, view, x, y, face):
    sprite.box((x - 2, y + 11, x + 2, y + 15), 'skin_shadow')
    # Uneven fringe, with a light cluster at the top left.
    sprite.shape([(x - 4, y + 1), (x - 2, y), (x + 1, y), (x + 3, y + 1), (x + 5, y + 3),
                  (x + 6, y + 6), (x + 5, y + 10), (x + 3, y + 12), (x - 2, y + 12),
                  (x - 5, y + 10), (x - 6, y + 7), (x - 6, y + 4)], 'hair', 'ink')
    sprite.line([(x - 4, y + 3), (x - 3, y + 2), (x - 1, y + 1)], 'hair_light')
    sprite.line([(x - 3, y + 4), (x - 1, y + 3), (x + 2, y + 3)], 'lit_edge')
    if view == 'front':
        sprite.shape([(x - 4, y + 7), (x - 2, y + 5), (x, y + 6), (x + 2, y + 4),
                      (x + 4, y + 7), (x + 4, y + 10), (x + 2, y + 13), (x - 2, y + 13),
                      (x - 4, y + 10)], 'skin')
        sprite.line([(x - 3, y + 7), (x - 3, y + 10), (x - 2, y + 11)], 'skin_light')
        sprite.line([(x + 3, y + 8), (x + 3, y + 10), (x + 1, y + 12)], 'skin_shadow')
        if face in ('blink', 'tired'):
            sprite.line([(x - 3, y + 9), (x - 2, y + 9)], 'face_shadow')
            sprite.line([(x + 1, y + 9), (x + 2, y + 9)], 'face_shadow')
        else:
            sprite.point(x - 2, y + 8, 'eye')
            sprite.point(x + 2, y + 8, 'eye')
        if face == 'focused':
            sprite.point(x - 3, y + 7, 'face_shadow')
            sprite.point(x + 3, y + 7, 'face_shadow')
        sprite.point(x, y + 9, 'skin_hi')
        sprite.point(x - 2, y + 10, 'blush')
        sprite.line([(x - 1, y + 11), (x + 1, y + 11)], 'mouth')
        if face == 'smile':
            sprite.line([(x - 1, y + 10), (x + 1, y + 10)], 'cream_light')
        elif face == 'tired':
            sprite.point(x + 1, y + 12, 'mouth')
    elif view == 'back':
        sprite.line([(x - 3, y + 10), (x - 1, y + 11), (x + 2, y + 11)], 'hair_dark')
        sprite.line([(x - 2, y + 12), (x + 2, y + 12)], 'face_shadow')
    else:
        sign = facing(view)
        def points(*items):
            return [(x + sign * dx, y + dy) for dx, dy in items]
        sprite.shape(points((0, 7), (2, 5), (4, 5), (5, 7), (5, 8), (6, 9), (5, 10),
                            (4, 10), (4, 12), (2, 13), (0, 13), (-1, 11)), 'skin', 'edge')
        sprite.point(x + sign * 3, y + 8, 'face_shadow' if face in ('blink', 'tired') else 'eye')
        sprite.point(x + sign * 5, y + 9, 'skin_light' if sign < 0 else 'skin_shadow')
        sprite.point(x + sign * 2, y + 10, 'blush')
        sprite.line(points((2, 11), (4, 11)), 'mouth')
    headphones(sprite, view, x, y)


def sleeve(sprite, shoulder, elbow, hand, near):
    hx, hy = hand
    ex, ey = elbow
    sx, sy = shoulder
    fill = 'orange' if near else 'orange_shadow'

    def segment(start, stop, start_width, stop_width):
        ax, ay = start
        bx, by = stop
        distance = max(hypot(bx - ax, by - ay), 1)
        nx, ny = (by - ay) / distance, (ax - bx) / distance
        sprite.shape([(round(ax + nx * start_width), round(ay + ny * start_width)),
                      (round(bx + nx * stop_width), round(by + ny * stop_width)),
                      (round(bx - nx * stop_width), round(by - ny * stop_width)),
                      (round(ax - nx * start_width), round(ay - ny * start_width))], fill, 'edge')

    segment(shoulder, elbow, 2.0, 1.75)
    segment(elbow, hand, 1.75, 1.5)
    sprite.box((ex - 1, ey - 1, ex + 1, ey + 1), fill)
    sprite.line([((sx * 2 + ex) // 3 - 1, (sy * 2 + ey) // 3), (ex - 1, ey)],
                'orange_light' if near else 'orange')
    sprite.shape([(hx - 1, hy), (hx, hy - 1), (hx + 1, hy), (hx + 1, hy + 1), (hx - 1, hy + 1)], 'skin_shadow')
    sprite.point(hx - 1, hy, 'skin_light' if near else 'skin')


def arm_points(view, pose, shoulder, i):
    x, y = shoulder
    sign = -1 if i == 0 else 1
    profile = side_view(view)
    face = facing(view)
    if profile:
        joint = (x + sign, y + 4)
        elbow = (x + sign - face, y + 11)
        hand = (x + sign + face, y + 17)
    else:
        joint = (x + sign * 6, y + 3 + sign * pose.shoulders)
        elbow = (x + sign * 8, y + 10)
        hand = (x + sign * 7, y + 17)
    if pose.step is not None:
        phase = (pose.step + i * 4) % 8
        swing = (0, 2, 3, 2, 0, -2, -3, -2)[phase]
        if profile:
            elbow = (elbow[0] + face * swing, elbow[1])
            hand = (hand[0] + face * swing * 2, hand[1] - abs(swing) // 2)
        else:
            hand = (hand[0], hand[1] + swing)
    if pose.hands == 'dash':
        frame = pose.dash
        if profile:
            reach = ((0, -3, -5, -5, -3, -1, 0), (2, 5, 8, 8, 7, 4, 2))[i][frame]
            elbow = (x + face * (reach // 2 - 1), y + (11, 9, 8, 7, 8, 10, 11)[frame])
            hand = (x + face * reach, y + ((15, 13, 11, 10, 12, 14, 16), (15, 10, 6, 5, 7, 11, 15))[i][frame])
        else:
            spread = (7, 7, 6, 6, 7, 8, 7)[frame]
            elbow = (x + sign * (spread + 1), y + (10, 10, 9, 8, 9, 10, 11)[frame])
            elevation = ((15, 13, 10, 9, 10, 12, 16), (16, 16, 14, 13, 14, 15, 16))[i][frame]
            hand = (x + sign * (spread - 3), y + elevation)
    elif pose.hands == 'adjust' and (i == 1 or not profile):
        lift = pose.gesture if i == 1 or view == 'back' else max(0, pose.gesture - 3)
        reach = min(6, lift)
        if profile:
            hand = (hand[0] - face * min(4, reach), y + 17 - 2 * lift - min(2, lift))
            elbow = (x + face * reach, y + 11 - reach)
        else:
            hand = (x + sign * (7 - reach // 3), y + 17 - 2 * lift - min(2, lift))
            elbow = (x + sign * (8 + reach // 3), y + 11 - reach)
    elif pose.hands == 'brace':
        target = x + (face * (4 + i) if profile else sign * 4)
        hand = (target, y + 9 + sign * pose.gesture)
    elif pose.hands == 'victory' and i == 1:
        elbow = (x + 10, y + 12 - pose.gesture)
        hand = (x + 11, y + 15 - pose.gesture * 2)
    elif pose.hands == 'defeat':
        elbow = (x + sign * 9, y + 12)
        hand = (x + sign * (8 - pose.gesture // 2), y + 16 - pose.gesture)
    return joint, elbow, hand


def render(clip, frame):
    pose = pose_for(clip, frame)
    view = clip.direction
    sprite = Sprite()
    pelvis, shoulder = geometry(view, pose)
    legs(sprite, view, pose, pelvis)
    if side_view(view):
        backpack(sprite, view, shoulder, pelvis)
        sleeve(sprite, *arm_points(view, pose, shoulder, 0), False)
    jacket(sprite, view, shoulder, pelvis)
    hx = shoulder[0] + (int(pose.lean >= 3) * facing(view) if side_view(view) else 0)
    head(sprite, view, hx, shoulder[1] - 15 + pose.head_y, pose.face)
    for index in ((1,) if side_view(view) else (0, 1)):
        sleeve(sprite, *arm_points(view, pose, shoulder, index), index == 0 or view == 'left')
    if view == 'back':
        backpack(sprite, view, shoulder, pelvis)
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


def cast_lineup(student):
    """Compare the protagonist with the current passenger sprites on the same floor."""
    characters = ROOT.parent
    refs = [('babushka', 'Әже'), ('baby', 'Бөпе'), ('schoolboy', 'Школьник'),
            ('couple', 'Влюблённые'), ('crowd', 'Пассажир')]
    tiles = [('Студент', student)]
    for asset, label in refs:
        filename = 'babushka_atlas.png' if asset == 'babushka' else f'{asset}_spritesheet.png'
        atlas = characters / asset / filename
        if atlas.is_file():
            with Image.open(atlas) as image:
                tiles.append((label, image.crop((0, 0, SIZE, SIZE))))
    cell = SIZE * 3
    sheet = Image.new('RGB', (cell * len(tiles), cell + 38), SHEET_BG)
    draw = ImageDraw.Draw(sheet)
    font = ImageFont.truetype('DejaVuSans.ttf', 16)
    draw.line((0, 58 * 3, sheet.width - 1, 58 * 3), fill=(92, 103, 116))
    for i, (label, frame) in enumerate(tiles):
        place(sheet, frame, (i * cell, 0), 3)
        draw.text((i * cell + cell // 2, cell + 14), label, anchor='mm', font=font, fill=(239, 220, 190))
    sheet.save(PREVIEW / 'cast_lineup_x3.png')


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
    cast_lineup(frames['idle_front'][0])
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
             f'[ext_resource type="Texture2D" path="{RES}/student_spritesheet.png" id="1_sheet"]\n']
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
    atlas.save(ROOT / 'student_spritesheet.png', optimize=True)
    (ROOT / 'student_frames.tres').write_text('\n'.join(lines))
    metadata = {
        'frame_size': [SIZE, SIZE], 'atlas_size': list(atlas.size), 'anchor': [32, 58],
        'animations': {clip.name: {'row': row, 'frames': clip.frames, 'fps': clip.fps, 'loop': clip.loop}
                       for row, clip in enumerate(CLIPS)},
        'dash': {'duration_s': 0.35, 'frame_phases': DASH_PHASES},
    }
    (ROOT / 'student_atlas.json').write_text(json.dumps(metadata, indent=2) + '\n')
    source = f'{RES}/student_spritesheet.png'
    imported = f'res://.godot/imported/student_spritesheet.png-{md5(source.encode()).hexdigest()}.ctex'
    (ROOT / 'student_spritesheet.png.import').write_text(f'''[remap]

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
