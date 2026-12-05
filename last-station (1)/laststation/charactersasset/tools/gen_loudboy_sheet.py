"""«Школьник с колонкой» — 64 x 64 sprite sheet, front and back views.

14 rows / 58 frames, one animation-direction per row, six columns:

    idle   front / back      4 frames each
    walk   front / back      6 frames each
    run    front / back      6 frames each
    sit    front / back      3 frames each
    volume front / back      4 frames each
    shout  front / back      3 frames each
    shove  front / back      3 frames each

The right/left rows were dropped: at 64 px the side view of this cast reads as
a frontal torso with a turned head, and the character never moves sideways in
the game.  The side builders below stay for reference but are not exported.

All frames keep the feet on the same bottom row (the 1 px outline ends on row
62), so one fixed pivot at the centre of the cell works for the whole sheet.

The realistic 64 x 64 cast parts from `real_loudboy` are reused (head, torso,
legs, sneakers, boombox, effects); this file adds the front/back standing
views, the run/shove rows and the school backpack.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import human_parts as H
import real_loudboy as LB
import real_export
from art_lib import C

CELL = 64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --------------------------------------------------------------------------
# palette: the existing loud schoolboy plus an olive school backpack
# --------------------------------------------------------------------------
PAL = dict(LB.PAL)
PAL.update({
    "bag": "#5C6138", "bag_hi": "#7C8250", "bag_sh": "#3B4023",
    "ol_bag": "#20230F", "metal": "#9AA0A6",
    # metro bench cushion under the seated rows
    "bench": "#3E5670", "bench_hi": "#567390", "bench_sh": "#28374A",
    "ol_bench": "#161F2A",
})

OUT = dict(LB.OUT)
OUT.update({"bag": "ol_bag", "bag_hi": "ol_bag", "bag_sh": "ol_bag",
            "metal": "ol", "bench": "ol_bench", "bench_hi": "ol_bench",
            "bench_sh": "ol_bench"})

LUM = {}
for _k, _v in PAL.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b


def canvas():
    return C(OUT, LUM, "ol", w=64, h=64)


# --------------------------------------------------------------------------
# shared geometry helpers
# --------------------------------------------------------------------------
def torso(c, dy=0, back=False, sy0=20, hem0=40, lean=0, flutter=0):
    """Oversized open hoodie, front or back. Light from the top-left."""
    sy = sy0 + dy
    hem = hem0 + dy
    x0, x1 = 22 + lean, 41 + lean
    c.h(x0 + 3, x1 - 3, sy, "hoodie_hi")
    c.rect(x0 + 1, sy + 1, x1 - 1, sy + 4, "hoodie")
    c.rect(x0, sy + 5, x1, hem, "hoodie")
    c.v(x0, sy + 5, hem - 2, "hoodie_sh")
    c.v(x1, sy + 5, hem - 1, "hoodie_hi")
    c.h(x0, x1, hem, "hoodie_dk")
    c.h(x0, x1, hem - 1, "hoodie_sh")
    c.h(x0 + 5, x1 - 5, hem - 7, "hoodie_sh")
    c.v(x0 + 5, hem - 6, hem - 3, "hoodie_sh")
    c.v(x1 - 5, hem - 6, hem - 3, "hoodie_sh")
    c.h(x0 + 5, x1 - 5, sy + 1, "hoodie_dk")          # collar
    if back:
        # hood bunched down between the shoulder blades
        c.rect(x0 + 5, sy - 3, x1 - 5, sy + 2, "hoodie_hi")
        c.rect(x0 + 6, sy - 2, x1 - 6, sy + 1, "hoodie")
        c.h(x0 + 7, x1 - 7, sy - 3, "hoodie_hi")
        c.h(x0 + 6, x1 - 6, sy + 2, "hoodie_dk")
        c.s(x0 + 7, sy - 3, "hoodie_hi")
    else:
        # white V-neck tee showing through the open hoodie
        c.h(x0 + 8, x1 - 8, sy + 1, "white")
        c.h(x0 + 8, x1 - 8, sy + 2, "white")
        c.h(x0 + 9, x1 - 9, sy + 3, "white")
        c.h(x0 + 9, x1 - 9, sy + 4, "white")
        c.h(x0 + 10, x1 - 10, sy + 5, "shoe")
        c.h(x0 + 10, x1 - 10, sy + 4, "shoe")
        # white drawstrings of the open hoodie
        c.v(x0 + 7, sy + 2, sy + 9, "white")
        c.v(x0 + 12, sy + 2, sy + 9, "white")
        c.s(x0 + 7, sy + 10, "shoe")
        c.s(x0 + 12, sy + 10, "shoe")
    if flutter:
        c.s(x0 - 1, hem, "hoodie")
        c.s(x1 + 1, hem - 2, "hoodie_sh")
    return c


def bag_strap(c, dy=0, lean=0, back=False, sy0=20, hem0=40):
    """Olive shoulder strap: his left shoulder -> his right hip."""
    sy = sy0 + dy
    hem = hem0 + dy
    x0, x1 = 22 + lean, 41 + lean
    if back:                                   # back view: left is screen-left
        a, b = (x0 + 3, sy + 1), (x1 - 4, hem - 3)
    else:
        a, b = (x1 - 4, sy + 1), (x0 + 3, hem - 3)
    c.thick(a[0], a[1], b[0], b[1], "bag_sh")
    c.line(a[0], a[1], b[0], b[1], "bag")
    c.s((a[0] + b[0]) // 2, (a[1] + b[1]) // 2, "metal")
    c.s((a[0] + b[0]) // 2 + 1, (a[1] + b[1]) // 2, "metal")
    return c


def bag_front_peek(c, dy=0, lean=0, sy0=20, hem0=40):
    """The pack rides his left shoulder, so a slice shows past the hoodie."""
    x1 = 41 + lean
    sy, hem = sy0 + dy, hem0 + dy
    x = x1 - 3
    c.rect(x, sy + 3, x + 5, hem - 9, "bag")
    c.v(x, sy + 3, hem - 9, "bag_sh")
    c.v(x + 5, sy + 3, hem - 9, "bag_hi")
    c.h(x + 1, x + 4, sy + 3, "bag_hi")
    c.s(x + 3, sy + 7, "warn")                 # buckle
    return c


def bag_back(c, dy=0, lean=0, sy0=20, hem0=40):
    """Full backpack on his upper back."""
    x0, x1 = 22 + lean, 41 + lean
    sy, hem = sy0 + dy, hem0 + dy
    x, y, w, h = x0 - 2, sy + 3, 9, 14
    c.rect(x, y, x + w, y + h, "bag")
    c.v(x, y, y + h, "bag_sh")
    c.v(x + w, y, y + h, "bag_hi")
    c.h(x + 1, x + w - 1, y, "bag_hi")
    c.h(x + 1, x + w - 1, y + h, "bag_sh")
    c.rect(x + 2, y + 2, x + w - 2, y + 5, "bag_hi")   # top flap
    c.h(x + 2, x + w - 2, y + 6, "bag_sh")
    c.rect(x + 2, y + 8, x + w - 2, y + h - 3, "bag_sh")  # front pocket
    c.h(x + 3, x + w - 3, y + 9, "bag")
    c.s(x + 3, y + h - 2, "warn")              # side buckle
    c.s(x + w - 3, y + h - 2, "warn")
    c.h(x + 4, x + 5, y - 1, "bag_sh")         # short shoulder strap
    return c


def bag_strap_side(c, tdy=0):
    """Backpack sling over the shoulder, visible on the side view."""
    c.thick(21, 21 + tdy, 37, 35 + tdy, "bag_sh")
    c.line(21, 21 + tdy, 37, 35 + tdy, "bag")
    c.s(29, 28 + tdy, "metal")
    c.s(30, 29 + tdy, "metal")


def bag_side(c, dy=0, lean=0):
    """The pack sits behind the torso, partly hidden by it."""
    sy, hem = 21 + dy, 37 + dy
    x = 14 + lean
    c.rect(x, sy, x + 7, hem, "bag")
    c.v(x, sy, hem, "bag_sh")
    c.v(x + 7, sy, hem, "bag_hi")
    c.h(x + 1, x + 6, sy, "bag_hi")
    c.rect(x + 1, sy + 3, x + 6, sy + 6, "bag_hi")
    c.h(x + 1, x + 6, sy + 7, "bag_sh")
    c.rect(x + 2, sy + 9, x + 5, hem - 2, "bag_sh")
    c.s(x + 6, sy + 12, "warn")
    return c


def arm(c, sh, el, hand, back=False, w=6):
    """Baggy sleeve with a lit face and an inner seam so it reads on the torso."""
    base = "hoodie_sh" if back else "hoodie_hi"
    hi = "hoodie_sh" if back else "hoodie"
    H.limb(c, sh[0], sh[1], el[0], el[1], w, base, "hoodie_sh", hi)
    H.limb(c, el[0], el[1], hand[0], hand[1], w - 1, base, "hoodie_sh", hi)
    c.line(sh[0] + w - 1, sh[1] + 1, el[0] + w - 1, el[1], "hoodie_sh")
    c.line(el[0] + w - 1, el[1] + 1, hand[0] + w - 1, hand[1], "hoodie_sh")
    c.rect(hand[0] - 1, hand[1] - 1, hand[0] + 1, hand[1], "hoodie_sh")
    c.rect(hand[0] - 1, hand[1], hand[0], hand[1] + 2, "skin")
    c.s(hand[0] - 1, hand[1], "skin_hi")
    c.s(hand[0], hand[1] + 2, "skin_sh")
    return c


def bench(c, dy=0):
    """Slice of the metro bench the schoolboy is sitting on."""
    y = 45 + dy
    # low backrest rail and its side posts, visible either side of the torso
    c.h(16, 47, 26 + dy, "bench_hi")
    c.h(16, 47, 27 + dy, "bench")
    c.h(16, 47, 28 + dy, "bench_sh")
    c.v(16, 28 + dy, 44 + dy, "bench_sh")
    c.v(47, 28 + dy, 43 + dy, "bench_hi")
    # cushion
    c.rect(17, y, 46, y + 4, "bench")
    c.h(18, 45, y, "bench_hi")
    c.h(17, 46, y + 4, "bench_sh")
    c.v(17, y + 1, y + 4, "bench_sh")
    c.v(46, y + 1, y + 3, "bench_hi")
    c.h(20, 43, y + 2, "bench_sh")             # seam between cushions
    c.s(19, y + 1, "bench_hi")
    return c


def sit_legs(c, dy=0, back=False):
    """Thighs foreshortened into a lap, shins dropping to the floor."""
    base = "jeans_sh" if back else "jeans"
    hi = "jeans" if back else "jeans_hi"
    c.rect(23, 44 + dy, 40, 48 + dy, base)
    c.h(24, 39, 44 + dy, hi)
    c.h(23, 40, 48 + dy, "jeans_sh")
    c.rect(21, 47 + dy, 28, 50 + dy, base)
    c.rect(35, 47 + dy, 42, 50 + dy, base)
    c.h(22, 27, 47 + dy, hi)
    c.h(36, 41, 47 + dy, hi)
    for x0 in (22, 36):
        c.rect(x0, 50 + dy, x0 + 5, 59, base)
        c.v(x0, 50 + dy, 59, "jeans_sh")
        c.v(x0 + 5, 50 + dy, 58, hi)
        c.h(x0 - 1, x0 + 6, 59, "jeans_sh")
    return c


def leg_f(c, hip_x, hip_y, knee, ankle, back=False):
    LB.leg_front(c, (hip_x, hip_y), knee, ankle, back=back)


def shoe_f(c, ankle, back=False):
    LB.sneaker_front(c, ankle[0], ankle[1], back=back)


def head_back(c, y=9, dy=0, nod=0, turn=0):
    """Back of the head under the backwards cap, nape and ears visible."""
    y = y + dy + nod
    x = 32 + turn
    # neck
    c.rect(x - 2, y + 9, x + 2, y + 11, "skin")
    c.h(x - 2, x + 2, y + 11, "skin_sh")
    c.v(x - 2, y + 9, y + 10, "skin_hi")
    # ears
    c.rect(x - 7, y + 4, x - 6, y + 6, "skin_sh")
    c.rect(x + 5, y + 4, x + 6, y + 6, "skin_sh")
    c.s(x - 7, y + 5, "skin_dk")
    c.s(x + 6, y + 5, "skin_dk")
    # hair mass and nape spikes
    c.rect(x - 5, y - 1, x + 4, y + 8, "hair")
    c.h(x - 6, x + 5, y + 1, "hair")
    c.h(x - 6, x + 5, y + 2, "hair_sh")
    c.h(x - 5, x + 4, y + 8, "hair_sh")
    c.s(x - 4, y + 9, "hair")
    c.s(x - 2, y + 9, "hair_sh")
    c.s(x + 1, y + 9, "hair")
    c.s(x + 3, y + 9, "hair_sh")
    c.s(x - 3, y, "hair_hi")
    # backwards cap: dome, with the brim pointing at the camera
    c.h(x - 5, x + 4, y - 6, "hat")
    c.h(x - 6, x + 5, y - 5, "hat")
    c.h(x - 6, x + 5, y - 4, "hat")
    c.h(x - 5, x + 4, y - 3, "hat")
    c.h(x - 4, x + 2, y - 6, "hat_hi")
    c.h(x - 6, x + 5, y - 3, "hat_sh")
    c.h(x - 7, x + 6, y - 2, "hat_sh")         # flattened brim
    c.h(x - 7, x + 6, y - 1, "hat")
    c.s(x - 6, y - 1, "hat_sh")
    # snapback closure and buckle
    c.h(x - 3, x + 2, y - 3, "hat_sh")
    c.s(x - 1, y - 3, "white")
    c.s(x, y - 3, "white")
    return c


# --------------------------------------------------------------------------
# front / back standing assembly
# --------------------------------------------------------------------------
FRONT_BAG = dict(x=22, y=37, level=3)
BACK_BAG = dict(x=41, y=37, level=3)


def stand_front(c=None, dy=0, lean=0, far=None, near=None, head_kw=None,
                spk=None, rings=0, phase=0, arm_near=None, arm_far=None,
                fx=None, back=False, flutter=0):
    """Front or back standing figure. Legs are ankle/knee coordinate pairs."""
    c = canvas() if c is None else c
    hip_y = 40 + dy
    far = far or ((27, 49), (27, 60))
    near = near or ((38, 49), (38, 60))
    if not back:
        bag_front_peek(c, dy, lean)
    leg_f(c, 27, hip_y, far[0], far[1], back=True)
    shoe_f(c, far[1], back=True)
    if arm_far:
        arm(c, *arm_far, back=True)
    torso(c, dy=dy, back=back, lean=lean, flutter=flutter)
    if back:
        bag_back(c, dy, lean)
    bag_strap(c, dy, lean, back=back)
    leg_f(c, 38, hip_y, near[0], near[1])
    shoe_f(c, near[1])
    if back:
        head_back(c, dy=dy, **(head_kw or {}))
    else:
        LB.head_front(c, y=9, dy=dy, **(head_kw or {}))
    if spk:
        if rings:
            LB.sound_rings(c, spk["x"] + 9, spk["y"] + 7, phase, rings)
        LB.speaker(c, **spk)
    # arms go over the boombox so the hands stay on its handle/edge
    if arm_near:
        arm(c, *arm_near)
    if fx:
        fx(c)
    return c


# --------------------------------------------------------------------------
# side assembly (right-facing; left rows mirror these)
# --------------------------------------------------------------------------
def stand_side(c=None, tdy=0, hip=38, far=None, near=None, arm_near=None,
               arm_far=None, head_kw=None, spk=None, rings=0, phase=0,
               fx=None, lean=0, flutter=0, arm_over=False):
    c = canvas() if c is None else c
    far = far or ((27, 50), (27, 59))
    near = near or ((38, 50), (38, 59))
    bag_side(c, tdy, lean)
    LB.leg(c, (29, hip), far[0], far[1], back=True)
    LB.sneaker(c, far[1][0], far[1][1], back=True)
    if arm_far:
        arm(c, *arm_far, back=True)
    LB.torso_side(c, dy=tdy, flutter=flutter, lean=lean)
    bag_strap_side(c, tdy)
    LB.leg(c, (33, hip), near[0], near[1])
    LB.sneaker(c, near[1][0], near[1][1])
    if arm_near and not arm_over:
        arm(c, *arm_near)
    LB.head_side(c, dy=tdy, **(head_kw or {}))
    if spk:
        if rings:
            LB.sound_rings(c, spk["x"] + 9, spk["y"] + 7, phase, rings)
        LB.speaker(c, **spk)
    if arm_near and arm_over:
        arm(c, *arm_near)
    if fx:
        fx(c)
    return c


# --------------------------------------------------------------------------
# rows — idle (front + back, 4 frames)
# --------------------------------------------------------------------------
def row_idle_front():
    out = []
    for i in range(4):
        dy = (0, -1, 0, 1)[i]
        spk = dict(FRONT_BAG)
        spk["y"] += dy
        spk["level"] = (2, 4, 6, 4)[i]
        out.append(stand_front(
            dy=dy,
            far=((27, 49), (27, 60)),
            near=((38, 49), (38, 60 - (1 if i == 2 else 0))),
            arm_near=((23, 22 + dy), (20, 30 + dy), (28, 36 + dy)),
            arm_far=((40, 22 + dy), (45, 30 + dy),
                     (46 + (1 if i == 1 else 0), 39 + dy)),
            head_kw=dict(nod=(-1, 0, 1, 0)[i], eyes="smug", mouth="grin"),
            spk=spk,
            fx=(lambda c: LB.note(c, 50, 12)) if i == 2 else None))
    return out


def row_idle_back():
    out = []
    for i in range(4):
        dy = (0, -1, 0, 1)[i]
        spk = dict(BACK_BAG)
        spk["y"] += dy
        spk["level"] = (2, 4, 6, 4)[i]
        out.append(stand_front(
            back=True, dy=dy,
            far=((27, 49), (27, 60)),
            near=((38, 49), (38, 60 - (1 if i == 2 else 0))),
            arm_near=((40, 22 + dy), (45, 30 + dy), (47, 36 + dy)),
            arm_far=((24, 22 + dy), (20, 30 + dy), (20, 39 + dy)),
            head_kw=dict(nod=(-1, 0, 1, 0)[i], turn=(0, 1, 0, -1)[i]),
            spk=spk,
            fx=(lambda c: LB.note(c, 52, 13)) if i == 1 else None))
    return out


def row_idle_side():
    out = []
    for i in range(4):
        dy = (0, -1, 0, 1)[i]
        spk = dict(x=41, y=37 + dy, level=(2, 4, 6, 4)[i])
        out.append(stand_side(
            tdy=dy,
            far=((27, 50), (27, 59)),
            near=((38, 50), (38, 59 - (1 if i == 2 else 0))),
            arm_near=((36, 22 + dy), (42, 30 + dy), (47, 36 + dy)),
            arm_far=((26, 22 + dy), (30, 30 + dy),
                     (33 + (1 if i == 1 else 0), 38 + dy)),
            head_kw=dict(nod=(-1, 0, 1, 0)[i], eyes="smug", mouth="grin"),
            spk=spk,
            fx=(lambda c: LB.note(c, 50, 12)) if i == 2 else None))
    return out


def row_idle_left():
    return [c.mirror() for c in row_idle_side()]


# --------------------------------------------------------------------------
# rows — walk (front + back, 6 frames)
# --------------------------------------------------------------------------
WALK_FRONT = [
    # (far knee, far ankle, near knee, near ankle)
    ((25, 49), (26, 60), (40, 48), (41, 60)),
    ((28, 48), (28, 60), (39, 47), (39, 57)),
    ((31, 49), (31, 60), (36, 48), (36, 60)),
    ((39, 48), (40, 60), (26, 49), (25, 60)),
    ((38, 47), (38, 57), (28, 49), (27, 60)),
    ((36, 48), (36, 60), (31, 49), (31, 60)),
]
WALK_SIDE = [
    ((27, 50), (27, 59), (39, 49), (38, 59)),
    ((29, 49), (30, 59), (39, 46), (38, 56)),
    ((33, 50), (33, 59), (35, 48), (36, 59)),
    ((39, 48), (39, 59), (26, 50), (26, 59)),
    ((38, 46), (38, 56), (29, 50), (27, 59)),
    ((35, 48), (37, 59), (32, 50), (33, 59)),
]


def row_walk_front():
    out = []
    for i, (fk, fa, nk, na) in enumerate(WALK_FRONT):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(FRONT_BAG)
        spk["y"] += dy
        spk["level"] = (2, 3, 5, 6, 4, 3)[i]
        swing = (1, 0, -1, 0, 1, 0)[i]
        out.append(stand_front(
            dy=dy, far=(fk, fa), near=(nk, na),
            arm_near=((23, 22 + dy), (20, 30 + dy), (28, 36 + dy)),
            arm_far=((40, 22 + dy), (45, 30 + dy), (46 + swing, 39 + dy)),
            head_kw=dict(nod=(0, 1, 0, 1, 0, 1)[i], eyes="smug",
                         mouth="grin"),
            spk=spk,
            fx=(lambda c, i=i: LB.note(c, 51, 11 + (i % 2) * 4))
            if i % 2 else None))
    return out


def row_walk_back():
    out = []
    for i, (fk, fa, nk, na) in enumerate(WALK_FRONT):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(BACK_BAG)
        spk["y"] += dy
        spk["level"] = (2, 3, 5, 6, 4, 3)[i]
        swing = (1, 0, -1, 0, 1, 0)[i]
        out.append(stand_front(
            back=True, dy=dy, far=(fk, fa), near=(nk, na),
            arm_near=((40, 22 + dy), (45, 30 + dy), (47, 36 + dy)),
            arm_far=((24, 22 + dy), (20, 30 + dy), (20 + swing, 38 + dy)),
            head_kw=dict(nod=(0, 1, 0, 1, 0, 1)[i], turn=(0, 1, 0, 1, 0, -1)[i]),
            spk=spk,
            fx=(lambda c, i=i: LB.note(c, 53, 12 + (i % 2) * 4))
            if i % 2 else None))
    return out


def row_walk_side():
    out = []
    for i, (fk, fa, nk, na) in enumerate(WALK_SIDE):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(x=41, y=37 + dy, level=(2, 3, 5, 6, 4, 3)[i])
        swing = (2, 0, -2, 0, 1, 0)[i]
        out.append(stand_side(
            tdy=dy, far=(fk, fa), near=(nk, na),
            arm_near=((36, 22 + dy), (42, 30 + dy), (47, 36 + dy)),
            arm_far=((26, 22 + dy), (30, 29 + dy), (32 + swing, 37 + dy)),
            head_kw=dict(nod=(0, 1, 0, 1, 0, 1)[i], eyes="smug",
                         mouth="grin"),
            spk=spk,
            fx=(lambda c, i=i: LB.note(c, 5, 9 + (i % 2) * 4))
            if i % 2 else None))
    return out


def row_walk_left():
    return [c.mirror() for c in row_walk_side()]


# --------------------------------------------------------------------------
# rows — run (front + back, 6 frames)
# --------------------------------------------------------------------------
RUN_FRONT = [
    ((22, 47), (23, 57), (44, 49), (44, 60)),
    ((25, 49), (25, 60), (41, 46), (41, 55)),
    ((30, 46), (31, 55), (37, 49), (37, 60)),
    ((40, 49), (42, 60), (30, 47), (29, 57)),
    ((41, 46), (41, 55), (26, 49), (26, 60)),
    ((37, 49), (37, 60), (31, 46), (32, 55)),
]
RUN_SIDE = [
    ((22, 48), (22, 58), (43, 50), (42, 59)),
    ((25, 46), (26, 55), (40, 50), (40, 59)),
    ((30, 48), (31, 59), (38, 47), (38, 57)),
    ((40, 49), (41, 59), (29, 48), (28, 58)),
    ((41, 46), (41, 55), (25, 49), (25, 59)),
    ((38, 48), (39, 59), (31, 46), (31, 56)),
]


def row_run_front():
    out = []
    for i, (fk, fa, nk, na) in enumerate(RUN_FRONT):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(x=25, y=30 + dy, level=(4, 5, 6, 5, 4, 5)[i])
        out.append(stand_front(
            dy=dy, far=(fk, fa), near=(nk, na),
            arm_near=((25, 23 + dy), (23, 28 + dy), (27, 29 + dy)),
            arm_far=((39, 23 + dy), (41, 28 + dy), (39, 29 + dy)),
            head_kw=dict(nod=1, eyes="wide", mouth="flat"),
            spk=spk,
            fx=(lambda c: LB.note(c, 51, 15)) if i in (1, 4) else None))
    return out


def row_run_back():
    out = []
    for i, (fk, fa, nk, na) in enumerate(RUN_FRONT):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(x=42, y=33 + dy, level=(4, 5, 6, 5, 4, 5)[i])
        out.append(stand_front(
            back=True, dy=dy, far=(fk, fa), near=(nk, na),
            arm_near=((40, 23 + dy), (45, 28 + dy), (43, 30 + dy)),
            arm_far=((24, 23 + dy), (20, 31 + dy), (19, 36 + dy)),
            head_kw=dict(nod=1, turn=0),
            spk=spk,
            fx=(lambda c: LB.note(c, 54, 16)) if i == 2 else None))
    return out


def row_run_side():
    out = []
    for i, (fk, fa, nk, na) in enumerate(RUN_SIDE):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(x=41, y=31 + dy, level=(4, 5, 6, 5, 4, 5)[i])
        out.append(stand_side(
            tdy=dy, lean=2, far=(fk, fa), near=(nk, na),
            arm_near=((36, 24 + dy), (42, 28 + dy), (47, 30 + dy)),
            arm_far=((26, 24 + dy), (20, 30 + dy), (18, 36 + dy)),
            head_kw=dict(nod=1, turn=2, eyes="wide", mouth="flat"),
            spk=spk, arm_over=True,
            fx=(lambda c, i=i: LB.note(c, 5, 10 + (i % 2) * 4))
            if i % 2 else None))
    return out


def row_run_left():
    return [c.mirror() for c in row_run_side()]


# --------------------------------------------------------------------------
# rows — sit (front + back, 3 frames)
# --------------------------------------------------------------------------
def sit_front(c=None, dy=0, lean=0, spk=None, rings=0, phase=0,
              head_kw=None, arm_near=None, arm_far=None, fx=None):
    c = canvas() if c is None else c
    bench(c, dy)
    sit_legs(c, dy)
    shoe_f(c, (24, 60))
    shoe_f(c, (39, 60))
    torso(c, dy=dy, lean=lean, sy0=24, hem0=44)
    bag_front_peek(c, dy, lean, sy0=24, hem0=44)
    bag_strap(c, dy, lean, sy0=24, hem0=44)
    LB.head_front(c, y=15 + dy, **(head_kw or {}))
    if spk:
        if rings:
            LB.sound_rings(c, spk["x"] + 9, spk["y"] + 7, phase, rings)
        LB.speaker(c, **spk)
    if arm_far:
        arm(c, *arm_far)
    if arm_near:
        arm(c, *arm_near)
    if fx:
        fx(c)
    return c


def sit_back(c=None, dy=0, lean=0, spk=None, head_kw=None, arm_near=None,
             fx=None):
    c = canvas() if c is None else c
    bench(c, dy)
    sit_legs(c, dy, back=True)
    shoe_f(c, (24, 60), back=True)
    shoe_f(c, (39, 60), back=True)
    torso(c, dy=dy, back=True, lean=lean, sy0=24, hem0=44)
    bag_back(c, dy, lean, sy0=24, hem0=44)
    bag_strap(c, dy, lean, back=True, sy0=24, hem0=44)
    arm(c, (25, 30 + dy), (21, 37 + dy), (24, 42 + dy), back=True)
    head_back(c, y=15 + dy, **(head_kw or {}))
    if spk:
        LB.speaker(c, **spk)
    if arm_near:
        arm(c, *arm_near)
    if fx:
        fx(c)
    return c


def row_sit_front():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=20, y=42 + dy, level=(3, 6, 4)[i])
        out.append(sit_front(
            dy=dy, lean=(0, 1, -1)[i], spk=spk,
            arm_near=((24, 30 + dy), (20, 36 + dy), (26, 41 + dy)),
            arm_far=((40, 30 + dy), (44, 36 + dy), (36, 41 + dy)),
            head_kw=dict(nod=(0, 1, 0)[i], eyes="smug", mouth="grin"),
            fx=(lambda c: LB.note(c, 52, 22)) if i == 1 else None))
    return out


def row_sit_back():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=42, y=42 + dy, level=(3, 6, 4)[i])
        out.append(sit_back(
            dy=dy, lean=(0, 1, -1)[i], spk=spk,
            arm_near=((40, 30 + dy), (45, 36 + dy), (48, 41 + dy)),
            head_kw=dict(nod=(0, 1, 0)[i], turn=(0, 1, -1)[i]),
            fx=(lambda c: LB.note(c, 10, 20)) if i == 1 else None))
    return out


# --------------------------------------------------------------------------
# rows — volume max (front + back, 4 frames)
# --------------------------------------------------------------------------
def row_volume_front():
    out = []
    for i in range(4):
        dy = (0, 1, 0, 1)[i]
        spk = dict(x=23, y=30 + dy, level=6, red=True)
        out.append(stand_front(
            dy=dy,
            far=((27, 49), (27, 60)),
            near=((38, 49), (38, 60)),
            arm_near=((23, 22 + dy), (20, 27 + dy), (30, 29 + dy)),
            arm_far=((40, 22 + dy), (40, 36 + dy), (28, 45 + dy)),
            head_kw=dict(nod=(1, 0, -1, -1)[i], eyes="wide",
                         mouth=("flat", "open", "open", "open")[i],
                         shades=2),
            spk=spk, rings=0,
            fx=lambda c, i=i: _volume_front_fx(c, i)))
    return out


def _wave_dash(c, x, y, k, i):
    c.h(x, x + 2, y, "white" if (k + i) % 3 == 0 else "cyan")


def _volume_front_fx(c, i):
    # two rings of chunky pixel arcs either side of the boombox
    for k, r in enumerate((15, 19)):
        for j, sy in enumerate((-4, 0, 4)):
            _wave_dash(c, 32 - r - k, 38 + sy, j + k, i)
            _wave_dash(c, 32 + r + k, 38 + sy, j + k + 1, i)
    LB.note(c, 12 + i, 20 - i)


def row_volume_back():
    out = []
    for i in range(4):
        dy = (0, 1, 0, 1)[i]
        spk = dict(x=42, y=34 + dy, level=6, red=True)
        out.append(stand_front(
            back=True, dy=dy,
            far=((27, 49), (27, 60)),
            near=((38, 49), (38, 60)),
            arm_near=((40, 22 + dy), (45, 29 + dy), (47, 33 + dy)),
            arm_far=((24, 22 + dy), (19, 30 + dy), (18, 37 + dy)),
            head_kw=dict(nod=(1, 0, -1, -1)[i], turn=(0, 1, 0, -1)[i]),
            spk=spk, rings=0,
            fx=lambda c, i=i: _volume_back_fx(c, i)))
    return out


def _volume_back_fx(c, i):
    # speaker hangs on his right, so the free ring opens to the left
    for k, r in enumerate((15, 19)):
        for j, sy in enumerate((-4, 0, 4)):
            _wave_dash(c, 32 - r - k, 38 + sy, j + k, i)
    for k, (x, y) in enumerate(((44, 24), (49, 21), (54, 24))):
        _wave_dash(c, x, y + k, k, i)
    LB.note(c, 11 + i, 22 - i)


def row_volume_side():
    out = []
    for i in range(4):
        dy = (0, 1, 0, 1)[i]
        spk = dict(x=41, y=31 + dy, level=6, red=True)
        out.append(stand_side(
            tdy=dy, far=((27, 50), (27, 59)),
            near=((38, 50), (38, 59)),
            arm_near=((36, 22 + dy), (42, 27 + dy), (47, 30 + dy)),
            arm_far=((26, 22 + dy), (20, 28 + dy), (22, 36 + dy)),
            head_kw=dict(nod=(1, 0, -1, -1)[i], eyes="wide",
                         mouth=("flat", "open", "open", "open")[i],
                         shades=2),
            spk=spk, rings=0,
            fx=lambda c, i=i: _volume_side_fx(c, i)))
    return out


def _volume_side_fx(c, i):
    # waves rise over the boombox and bounce off the carriage wall behind
    for k, (x, y) in enumerate(((43, 22), (47, 20), (51, 23), (55, 21))):
        _wave_dash(c, x + i, y, k, i)
    for k, (x, y) in enumerate(((29, 27), (27, 33), (30, 39))):
        _wave_dash(c, x - i, y, k, i)
    LB.note(c, 4 + i, 13)


def row_volume_left():
    return [c.mirror() for c in row_volume_side()]


# --------------------------------------------------------------------------
# rows — shout (front + back, 3 frames)
# --------------------------------------------------------------------------
def row_shout_front():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=22, y=37 + dy, level=(4, 6, 5)[i])
        out.append(stand_front(
            dy=dy,
            far=((27, 49), (27, 60)),
            near=((38, 49), (38, 60)),
            arm_near=((23, 22 + dy), (20, 30 + dy), (28, 36 + dy)),
            arm_far=((40, 22 + dy), (46, 16 + dy), (45, 8 + dy)),
            head_kw=dict(nod=(-2, -1, -2)[i], eyes="shut_grin",
                         mouth="open", shades=2),
            spk=spk,
            fx=lambda c, i=i: _shout_fx_front(c, i)))
    return out


def _shout_fx_front(c, i):
    # pixel sound waves leaving the open mouth to both sides
    for k, (x, y) in enumerate(((15, 13), (49, 12), (13, 19), (51, 18))):
        if (k + i) % 2 == 0:
            c.h(x, x + 2, y, "white")
            c.s(x + 1, y + 1, "cyan")
    LB.note_pair(c, 48, 5 + i)
    c.s(45, 8 + i, "white")                   # fist highlight
    c.s(46, 8 + i, "skin_hi")


def row_shout_back():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=41, y=37 + dy, level=(4, 6, 5)[i])
        out.append(stand_front(
            back=True, dy=dy,
            far=((27, 49), (27, 60)),
            near=((38, 49), (38, 60)),
            arm_near=((40, 22 + dy), (45, 30 + dy), (47, 36 + dy)),
            arm_far=((24, 22 + dy), (18, 16 + dy), (19, 8 + dy)),
            head_kw=dict(nod=(-1, 0, -1)[i], turn=(0, 1, 0)[i]),
            spk=spk,
            fx=lambda c, i=i: _shout_fx_back(c, i)))
    return out


def _shout_fx_back(c, i):
    for k, (x, y) in enumerate(((14, 12), (50, 13), (12, 18), (52, 19))):
        if (k + i) % 2 == 0:
            c.h(x, x + 2, y, "white")
            c.s(x + 1, y + 1, "cyan")
    LB.note_pair(c, 44, 4 + i)
    c.s(18, 8 + i, "skin_hi")


# --------------------------------------------------------------------------
# rows — shove (front + back, 3 frames)
# --------------------------------------------------------------------------
def row_shove_front():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=22 + (0, 1, 2)[i], y=37 + dy, level=(3, 5, 4)[i])
        lean = (-1, 0, 1)[i]
        out.append(stand_front(
            dy=dy, lean=lean,
            far=((24, 49), (23, 60)),
            near=((41, 49), (42, 60)),
            arm_near=((23, 22 + dy), (20, 30 + dy), (28, 36 + dy)),
            arm_far=((40, 22 + dy), (47, 26 + dy), (50, 31 + dy)),
            head_kw=dict(nod=-1, eyes="wide", mouth="flat"),
            spk=spk,
            fx=lambda c, i=i: _shove_fx(c, i, 50)))
    return out


def _shove_fx(c, i, x0):
    for k, y in enumerate((22, 28, 34)):
        c.h(x0 + 2 + i + k, x0 + 4 + i + k, y + i, "white")
    c.s(x0 + 7 + i, 27 + i, "white")
    c.s(x0 + 8 + i, 26 + i, "cyan")
    c.s(x0 + 8 + i, 28 + i, "white")


def row_shove_back():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=41 + (0, 1, 2)[i], y=37 + dy, level=(3, 5, 4)[i])
        lean = (-1, 0, 1)[i]
        out.append(stand_front(
            back=True, dy=dy, lean=lean,
            far=((24, 49), (23, 60)),
            near=((41, 49), (42, 60)),
            arm_near=((40, 22 + dy), (45, 30 + dy), (47, 36 + dy)),
            arm_far=((24, 22 + dy), (17, 26 + dy), (14, 31 + dy)),
            head_kw=dict(nod=-1, turn=(0, 1, 0)[i]),
            spk=spk,
            fx=lambda c, i=i: _shove_fx(c, i, 3)))
    return out


def row_shove_side():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=41 + (0, 1, 2)[i], y=37 + dy, level=(3, 5, 4)[i])
        out.append(stand_side(
            tdy=dy, lean=(-2, -1, 0)[i],
            far=((26, 50), (24, 59)),
            near=((40, 50), (39, 59)),
            arm_near=((36, 22 + dy), (42, 30 + dy), (47, 36 + dy)),
            arm_far=((26, 22 + dy), (40, 24 + dy), (52, 26 + dy)),
            head_kw=dict(nod=-1, eyes="wide", mouth="flat"),
            spk=spk, arm_over=True,
            fx=lambda c, i=i: _shove_side_fx(c, i)))
    return out


def _shove_side_fx(c, i):
    for k, y in enumerate((20, 26, 32)):
        c.h(54 + i + k, 56 + i + k, y + i, "white")
    c.s(59 - i, 24 + i, "white")              # impact spark
    c.s(60 - i, 23 + i, "cyan")
    c.s(60 - i, 25 + i, "white")


def row_shove_left():
    return [c.mirror() for c in row_shove_side()]


# --------------------------------------------------------------------------
# sheet rows
# --------------------------------------------------------------------------
ROWS = [
    ("idle_front", 5.0, row_idle_front),
    ("idle_back", 5.0, row_idle_back),

    ("walk_front", 10.0, row_walk_front),
    ("walk_back", 10.0, row_walk_back),

    ("run_front", 14.0, row_run_front),
    ("run_back", 14.0, row_run_back),

    ("sit_front", 4.0, row_sit_front),
    ("sit_back", 4.0, row_sit_back),

    ("volume_front", 10.0, row_volume_front),
    ("volume_back", 10.0, row_volume_back),

    ("shout_front", 8.0, row_shout_front),
    ("shout_back", 8.0, row_shout_back),

    ("shove_front", 10.0, row_shove_front),
    ("shove_back", 10.0, row_shove_back),
]


# --------------------------------------------------------------------------
# export + validation
# --------------------------------------------------------------------------
def validate(character="loudboy"):
    """Check the shipped PNG: 64 px grid, binary alpha, margins, foot row."""
    from PIL import Image
    path = os.path.join(ROOT, "assets", "characters_real", character,
                        "%s_sheet.png" % character)
    img = Image.open(path).convert("RGBA")
    cols, rows = 6, len(ROWS)
    assert img.size == (cols * CELL, rows * CELL), img.size
    px = img.load()
    problems = []
    for r in range(rows):
        n = len(ROWS[r][2]())
        for i in range(cols):
            opaque = []
            alphas = set()
            for y in range(CELL):
                for x in range(CELL):
                    a = px[i * CELL + x, r * CELL + y][3]
                    alphas.add(a)
                    if a:
                        opaque.append((x, y))
            if not alphas <= {0, 255}:
                problems.append("alpha row %d col %d: %s" % (r, i, sorted(alphas)))
            for x, y in opaque:
                if x < 1 or x > CELL - 2 or y < 1 or y > CELL - 2:
                    problems.append("margin row %d col %d px %d,%d"
                                    % (r, i, x, y))
            if i < n and opaque:
                bottom = max(y for _, y in opaque)
                if bottom != 62:
                    problems.append("row %d col %d bottom %d" % (r, i, bottom))
            if i >= n and opaque:
                problems.append("art in unused cell row %d col %d" % (r, i))
    if problems:
        raise SystemExit("validation failed:\n  " + "\n  ".join(problems[:40]))
    print("validated: %dx%d, %d rows, %d frames, alpha 0/255, foot row 62"
          % (img.width, img.height, rows, sum(len(f()) for _, _, f in ROWS)))


def main():
    sheet = real_export.export("loudboy", ROWS, PAL)
    print("sheet:", sheet.size[0], "x", sheet.size[1],
          "(%d columns x %d rows of %d px)"
          % (sheet.width // CELL, sheet.height // CELL, CELL))
    validate()


if __name__ == "__main__":
    main()
