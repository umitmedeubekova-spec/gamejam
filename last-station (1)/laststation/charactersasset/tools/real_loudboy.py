"""Cocky teenage schoolboy with a giant neon speaker — 64 x 64 realistic cast.

20 clips: standing routines, crouch routines and sitting (front + side).  The
character is drawn natively at 64 x 64 with feet (or hips) on the bottom rows,
matching the proportions of the rest of characters_real.
"""

import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import human_parts as H
import human_palette as HP
import real_export
from art_lib import C

CELL = 64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --------------------------------------------------------------------------
# palette — orange hoodie, ice-blue jeans, white hi-tops, black cap, neon
# --------------------------------------------------------------------------
PAL = {
    "ol": "#0C0C11", "ol_skin": "#553524", "ol_cloth": "#1E0E05",
    "ol_neon": "#26610D", "ol_cyan": "#0F5560",
    "skin": "#E9B98F", "skin_sh": "#C9926A", "skin_dk": "#A9744F",
    "skin_hi": "#F7D3AE",
    "hair": "#241E22", "hair_sh": "#141013", "hair_hi": "#3A3038",
    "eye": "#12100F", "white": "#F4F1E9", "mouth": "#9A5C50",
    "hoodie": "#F0741F", "hoodie_hi": "#FF9A45", "hoodie_sh": "#C25510",
    "hoodie_dk": "#8C3A08",
    "jeans": "#8FBEDC", "jeans_hi": "#B0D8EF", "jeans_sh": "#5D8CAE",
    "shoe": "#F2EFE7", "shoe_sh": "#C6C2B8", "sole": "#8C887F",
    "hat": "#1B1B21", "hat_hi": "#34343E", "hat_sh": "#0B0B0F",
    "neon": "#7CFF3C", "neon_hi": "#D2FFA6", "neon_dk": "#379414",
    "cyan": "#4FD8EA", "cyan_dk": "#1C8CA0",
    "spk": "#26262E", "spk_hi": "#3C3C48", "spk_dk": "#141419",
    "grill": "#3A3D47",
    "cone": "#6B707C", "cone_hi": "#8E94A0", "cone_dk": "#41454E",
    "warn": "#FF3B30",
}

OUT = HP.outline_map(PAL)
OUT.update({
    "neon": "ol_neon", "neon_hi": "ol_neon", "neon_dk": "ol_neon",
    "cyan": "ol_cyan", "cyan_dk": "ol_cyan",
    "hat": "ol", "hat_hi": "ol", "hat_sh": "ol",
    "shoe": "ol_cloth", "shoe_sh": "ol_cloth", "sole": "ol",
    "spk": "ol", "spk_hi": "ol", "spk_dk": "ol", "grill": "ol",
    "cone": "ol", "cone_hi": "ol", "cone_dk": "ol", "warn": "ol",
})
LUM = HP.lum_map(PAL)


def canvas():
    return C(OUT, LUM, "ol", w=64, h=64)


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def limb(c, a, b, w, base, sh, hi):
    H.limb(c, a[0] - w // 2, a[1], b[0] - w // 2, b[1], w, base, sh, hi)


def head_side(c, x=27, y=8, dy=0, nod=0, eyes="smug", mouth="grin",
              shades=0, turn=0, logo=True):
    """Profile head facing right. shades: 0 up on the forehead, 1 lowering, 2 down."""
    y = y + dy + nod
    x = x + turn
    # neck
    c.rect(x + 4, y + 9, x + 7, y + 11, "skin")
    c.h(x + 4, x + 7, y + 11, "skin_sh")
    # hair mass behind and on top (under the cap)
    c.rect(x - 1, y - 1, x + 2, y + 5, "hair")
    c.v(x - 1, y - 1, y + 5, "hair_sh")
    for sx, sy in ((x + 1, y - 2), (x + 3, y - 1), (x + 5, y - 2),
                   (x + 7, y - 1), (x + 2, y + 1), (x, y + 1)):
        c.s(sx, sy, "hair")
    c.s(x + 2, y - 2, "hair_hi")
    # face
    c.rect(x + 1, y, x + 9, y + 7, "skin")
    c.h(x + 2, x + 8, y + 8, "skin")
    c.h(x + 3, x + 8, y + 8, "skin_sh")
    c.v(x + 1, y + 2, y + 7, "skin_hi")
    c.s(x + 2, y + 5, "skin_sh")                # cheek hollow
    # nose
    c.s(x + 10, y + 4, "skin")
    c.s(x + 10, y + 5, "skin_sh")
    # ear
    c.rect(x, y + 3, x + 1, y + 5, "skin_sh")
    c.s(x + 1, y + 4, "skin_dk")
    # eye / brow
    if shades < 2:
        c.h(x + 6, x + 7, y + 3, "eye")
        c.s(x + 7, y + 2, "hair_sh")
        if eyes == "wide":
            c.s(x + 6, y + 2, "eye")
            c.s(x + 7, y + 3, "white")
        elif eyes == "closed":
            c.h(x + 6, x + 8, y + 3, "skin_sh")
            c.s(x + 6, y + 3, "hair_sh")
        elif eyes == "down":
            c.h(x + 6, x + 7, y + 4, "eye")
        elif eyes == "shut_grin":
            c.h(x + 6, x + 8, y + 3, "hair_sh")
            c.s(x + 8, y + 4, "skin_sh")
    # mouth
    if mouth == "grin":
        c.h(x + 6, x + 8, y + 7, "mouth")
        c.s(x + 8, y + 6, "mouth")
        c.s(x + 7, y + 7, "white")              # one tooth pixel
    elif mouth == "smirk":
        c.h(x + 6, x + 8, y + 7, "mouth")
        c.s(x + 7, y + 7, "white")
    elif mouth == "open":
        c.rect(x + 6, y + 6, x + 8, y + 7, "mouth")
        c.h(x + 6, x + 7, y + 6, "white")
    elif mouth == "flat":
        c.h(x + 6, x + 8, y + 7, "mouth")
    # backwards cap: dome, rear brim, tiny logo
    c.h(x - 3, x + 7, y - 5, "hat")
    c.h(x - 4, x + 8, y - 4, "hat")
    c.h(x - 4, x + 8, y - 3, "hat")
    c.h(x - 3, x + 8, y - 2, "hat_hi")
    c.h(x - 3, x + 8, y - 1, "hat_sh")
    c.h(x - 8, x - 2, y - 3, "hat")            # brim pointing backwards
    c.h(x - 8, x - 3, y - 2, "hat_sh")
    c.s(x - 6, y - 3, "hat_hi")
    if logo:
        c.s(x - 5, y - 2, "white")             # tiny white logo on the strap
        c.s(x - 4, y - 2, "white")
    c.rect(x - 4, y - 1, x - 3, y + 1, "hat")  # cap wraps the back of the head
    # sunglasses
    if shades == 0:
        c.h(x + 2, x + 9, y + 1, "hat")
        c.s(x + 3, y + 1, "hat_hi")
        c.s(x + 7, y + 1, "cyan")
        c.s(x + 1, y + 1, "hat_sh")
    elif shades == 1:
        c.h(x + 3, x + 10, y + 2, "hat")
        c.s(x + 8, y + 2, "cyan")
        c.s(x + 2, y + 1, "hat_sh")
    else:
        c.h(x + 2, x + 10, y + 3, "hat")
        c.s(x + 6, y + 3, "cyan")
        c.s(x + 1, y + 2, "hat_sh")
    return c


def torso_side(c, dy=0, flutter=0, lean=0, dim=False):
    sy = 20 + dy
    hem = 40 + dy
    x0, x1 = 23 + lean, 37 + lean
    base, hi, sh, dk = ("hoodie_dk", "hoodie_sh", "hoodie_dk",
                        "hoodie_dk") if dim else ("hoodie", "hoodie_hi",
                                                  "hoodie_sh", "hoodie_dk")
    c.h(x0 + 2, x1 - 1, sy, hi)                         # sloped shoulders
    c.rect(x0 + 1, sy + 1, x1, sy + 3, base)
    c.rect(x0, sy + 4, x1 + 1, hem, base)               # oversized, flaring
    c.v(x0, sy + 4, hem - 2, sh)
    c.v(x1 + 1, sy + 4, hem - 1, hi)
    c.h(x0, x1 + 1, hem, dk)                            # ribbed hem
    c.h(x0, x1 + 1, hem - 1, sh)
    c.h(x0 + 4, x1 - 1, hem - 6, sh)                    # kangaroo pocket
    c.v(x0 + 4, hem - 5, hem - 3, sh)
    c.v(x1 - 1, hem - 5, hem - 3, sh)
    if not dim:
        c.v(x0 + 8, sy + 2, sy + 5, "white")
        c.s(x0 + 8, sy + 6, "white")
        c.v(x0 + 11, sy + 2, sy + 5, "white")
    c.h(x0 + 4, x1 - 2, sy + 1, dk)                     # collar
    c.rect(x0 - 1, sy - 2, x0 + 1, sy + 1, sh)          # hood roll behind neck
    c.s(x0 - 1, sy - 2, base)
    if flutter:
        c.s(x0 - 1, hem + 1, base)
        c.s(x1 + 2, hem, base)
        c.s(x1 + 2, hem - 3, sh)
    return c


def leg(c, hip, knee, ankle, back=False, kick=0, thigh_w=8, shin_w=7,
        dim=False):
    base = "jeans_sh" if back else "jeans"
    hi = "jeans" if back else "jeans_hi"
    if dim:
        base, hi = "jeans_sh", "jeans_sh"
    limb(c, hip, knee, thigh_w, base, "jeans_sh", hi)
    limb(c, knee, ankle, shin_w, base, "jeans_sh", hi)
    c.s(knee[0], knee[1], "jeans_sh")
    c.h(ankle[0] - 4 + kick, ankle[0] + 3 + kick, ankle[1] - 2, "jeans_sh")
    c.h(ankle[0] - 3 + kick, ankle[0] + 2 + kick, ankle[1] - 3, base)
    c.v(ankle[0] - 2 + kick, ankle[1] - 6, ankle[1] - 4, hi)   # stacked denim
    return c


def sneaker(c, ax, ay, back=False, toe=0, dim=False):
    up = "shoe_sh" if (back or dim) else "shoe"
    c.rect(ax - 3, ay - 5, ax + 3, ay - 1, up)          # high-top collar
    c.rect(ax - 4 + toe, ay - 1, ax + 6 + toe, ay, up)  # foot
    c.h(ax - 4 + toe, ax + 6 + toe, ay + 1, "sole")
    c.h(ax - 4 + toe, ax + 6 + toe, ay + 2, "sole")
    c.h(ax - 3, ax + 3, ay - 5, "shoe_sh")
    c.s(ax + 5 + toe, ay - 1, "shoe_sh")
    if not dim:
        c.s(ax - 2, ay - 2, "neon")                      # neon laces
        c.s(ax, ay - 2, "neon")
        c.s(ax - 1, ay - 3, "neon")
    return c


def arm(c, sh, el, hand, back=False, w=7, dim=False, bend=0):
    base = "hoodie_sh" if (back or dim) else "hoodie"
    hi = "hoodie" if (back or dim) else "hoodie_hi"
    limb(c, sh, el, w, base, "hoodie_dk", hi)
    limb(c, el, hand, w - 1, base, "hoodie_dk", hi)
    # seam between the baggy sleeve and the body so the arm reads on its own
    c.line(sh[0] - 2, sh[1] + 2, el[0] - 2, el[1], "hoodie_dk")
    c.line(el[0] - 2, el[1] + 1, hand[0] - 2, hand[1], "hoodie_dk")
    c.rect(hand[0] - 2, hand[1] - 1, hand[0] + 1, hand[1], "hoodie_dk")
    c.rect(hand[0] - 1, hand[1] + 1, hand[0], hand[1] + 2,
           "skin_dk" if dim else "skin")
    c.s(hand[0] - 1, hand[1] + 1, "skin_sh" if dim else "skin_hi")
    return c


def speaker(c, x, y, level=3, red=False, w=18, h=14, tilt=0, dim=False):
    """The boombox. level 0..6 drives the equalizer strip."""
    body = "spk_dk" if dim else "spk"
    hi = "spk" if dim else "spk_hi"
    dark = "ol" if dim else "spk_dk"
    # handle
    c.h(x + 6, x + 11, y - 1, hi)
    c.s(x + 5, y, dark)
    c.s(x + 12, y, dark)
    # shell
    c.rect(x, y, x + w - 1, y + h - 1, body)
    c.h(x + 1, x + w - 2, y, hi)
    c.h(x + 1, x + w - 2, y + h - 1, dark)
    c.v(x, y + 2, y + h - 2, dark)
    c.s(x + w - 1, y + 1, "cyan")                        # power LED
    # grill
    c.rect(x + 2, y + 3, x + w - 3, y + 9, dark)
    for gy in range(y + 4, y + 9, 2):
        c.h(x + 3, x + w - 4, gy, "grill")
    # two cones
    for cx in (x + 6, x + 12):
        c.rect(cx - 2, y + 4, cx + 1, y + 8, "cone_dk")
        c.rect(cx - 1, y + 5, cx, y + 7, "cone")
        c.s(cx - 1, y + 5, "cone_hi")
        c.s(cx, y + 8, "cone_dk")
    # equalizer strip
    cols = ("neon", "neon_dk")
    for i in range(6):
        bx = x + 3 + i * 2
        hgt = 1 + (i * 2 + level) % 2
        col = ("warn" if red else cols[0]) if i < level else cols[1]
        if red and i >= level:
            col = "hoodie_dk"
        c.v(bx, y + h - 2 - hgt, y + h - 2, col)
    if tilt:
        c.s(x + w - 2, y + 2, "warn")
    return c


def sound_rings(c, cx, cy, phase=0, count=3, r0=10, step=4):
    """Clean dashed rings: cyan with white highlights, gaps drifting with phase."""
    for k in range(count):
        r = r0 + k * step
        for a in range(0, 360, 3):
            if (a + phase * 18 + k * 20) % 60 >= 30:
                continue
            x = int(round(cx + r * math.cos(a * math.pi / 180)))
            y = int(round(cy + r * math.sin(a * math.pi / 180)))
            c.s(x, y, "white" if (a // 6 + k) % 4 == 0 else "cyan")


def note(c, x, y, col="white"):
    c.v(x + 2, y, y + 3, col)
    c.h(x + 1, x + 2, y + 3, col)
    c.s(x + 3, y, col)
    c.s(x + 3, y + 1, col)


def note_pair(c, x, y, col="white"):
    note(c, x, y, col)
    note(c, x + 5, y + 2, col)


def sweat(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")
    c.s(x, y + 2, "cyan")
    c.s(x + 1, y + 1, "white")


def sparkle(c, x, y):
    c.s(x, y, "white")
    c.s(x - 1, y, "white")
    c.s(x + 1, y, "white")
    c.s(x, y - 1, "white")
    c.s(x, y + 1, "white")
    c.s(x + 1, y + 1, "cyan")


def warn_ring(c, x, y, w=18, h=14):
    for px, py in ((x - 2, y - 2), (x + w + 1, y - 2),
                   (x - 2, y + h + 1), (x + w + 1, y + h + 1)):
        c.s(px, py, "warn")
        c.s(px, py + 1, "warn")



# --------------------------------------------------------------------------
# assembled side figure
# --------------------------------------------------------------------------
def side(c=None, tdy=0, hip=38, far=((24, 50), (27, 59)),
         near=((39, 50), (38, 59)), arm_near=None, arm_far=None,
         head_kw=None, spk=None, rings=0, phase=0, fx=None, dim=False,
         lean=0, flutter=0, hip_x=32, arm_over=False, sit=False):
    c = canvas() if c is None else c
    leg(c, (hip_x - 3, hip), far[0], far[1], back=True, dim=dim)
    sneaker(c, far[1][0], far[1][1], back=True, dim=dim)
    if arm_far:
        arm(c, *arm_far, back=True, dim=dim)
    torso_side(c, dy=tdy, flutter=flutter, lean=lean, dim=dim)
    leg(c, (hip_x + 1, hip), near[0], near[1], dim=dim)
    sneaker(c, near[1][0], near[1][1], dim=dim)
    if arm_near and not arm_over:
        arm(c, *arm_near, dim=dim)
    head_side(c, dy=tdy, **(head_kw or {}))
    if spk:
        if rings:
            sound_rings(c, spk["x"] + 9, spk["y"] + 7, phase, rings)
        speaker(c, **spk)
    if arm_near and arm_over:
        arm(c, *arm_near, dim=dim)
    if fx:
        fx(c)
    return c


def arm_down(tdy=0, swing=0):
    return ((36, 22 + tdy), (41 + swing // 2, 29 + tdy),
            (39 + swing, 36 + tdy))


def carry_arm(tdy=0, phase=0):
    """Near arm bent up, hand under the speaker on the shoulder."""
    return ((36, 22 + tdy), (42, 29 + tdy), (42 - phase, 21 + tdy))


def arm_up_side(tdy=0, y=4):
    """Near arm raised to the speaker held overhead."""
    return ((35, 23 + tdy), (43, 21 + tdy), (44, y + 10))


def arm_up_far(tdy=0, y=4):
    return ((26, 23 + tdy), (24, 17 + tdy), (33, y + 10))


SHOULDER_SPK = dict(x=38, y=7, level=3)


# --------------------------------------------------------------------------
# rows — standing
# --------------------------------------------------------------------------
def row_idle_bob():
    out = []
    for i in range(4):
        dy = (0, -1, 0, 1)[i]
        spk = dict(SHOULDER_SPK)
        spk["y"] = 7 + dy
        spk["level"] = (2, 4, 6, 4)[i]
        out.append(side(
            tdy=dy, arm_near=carry_arm(dy, phase=(0, 1, 0, 0)[i]),
            arm_far=arm_down(dy, swing=(0, 1, 0, -1)[i]),
            head_kw=dict(nod=(0, 1, 0, -1)[i], eyes="smug", mouth="grin"),
            spk=spk))
    return out


def row_walk_dance():
    feet = [(39, 59, 27, 59), (38, 57, 29, 59), (35, 56, 32, 59),
            (32, 59, 36, 57), (29, 59, 39, 56), (32, 57, 37, 59)]
    out = []
    for i, (nx, ny, fx_, fy) in enumerate(feet):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(SHOULDER_SPK)
        spk["y"] = 7 + dy
        spk["level"] = (2, 3, 5, 6, 4, 3)[i]
        arm_n = carry_arm(dy)
        snap = 2 if i in (2, 4) else 0
        out.append(side(
            tdy=dy, near=((41, 47), (nx, ny)), far=((26, 49), (fx_, fy)),
            arm_near=arm_n, arm_far=((26, 22 + dy), (31 + snap, 28 + dy),
                                     (34 + snap, 24 + dy)),
            head_kw=dict(nod=(0, 1, 0, 1, 0, 1)[i], eyes="smug",
                         mouth="grin"),
            spk=spk,
            fx=lambda c, i=i: note_pair(c, 5, 8 + (i % 2) * 4) if i % 2 else None))
    return out


def row_boombox_up():
    out = []
    ys = (13, 8, 3, 1)
    for i in range(4):
        spk = dict(x=40 - i * 2, y=ys[i], level=3 + i, red=i >= 2)
        arm_n = ((36, 27), (45, 24), (45, ys[i] + 11))
        arm_f = ((26, 27), (23, 22), (31, ys[i] + 11))
        def fx(c, i=i):
            if i >= 2:
                warn_ring(c, 34, ys[i] - 1)
        out.append(side(
            arm_near=arm_n, arm_far=arm_f, arm_over=True,
            head_kw=dict(nod=-i, eyes="wide" if i else "smug",
                         mouth="grin"),
            spk=spk, fx=fx))
    return out


def row_volume_max():
    out = []
    for i in range(6):
        sh = (0, 1, 0, -1, 0, 1)[i]
        tdy = 6 + (0, 1, 0, 1, 0, 1)[i]
        spk = dict(x=24 + sh, y=0, level=6, red=True)
        def fx(c, i=i):
            note_pair(c, 5 + i, 16 + (i % 2) * 4, "white")
            note(c, 58, 20 + (i % 2) * 4, "cyan")
        out.append(side(
            tdy=tdy,
            arm_near=((36, 28), (45, 22), (40, 13)),
            arm_far=((26, 28), (20, 20), (24, 13)),
            arm_over=True,
            head_kw=dict(eyes="shut_grin", mouth="open",
                         nod=(0, 1, 0, 1, 0, 1)[i]),
            spk=spk, rings=3, phase=i * 2, flutter=1, fx=fx))
    return out


def row_dance():
    # breakdance footwork -> kick -> heel spin -> freeze -> fist pump
    poses = [
        ((35, 59), (30, 59), 0, "down"),
        ((43, 56), (28, 59), 1, "snap"),
        ((36, 59), (34, 59), 0, "snap"),
        ((33, 52), (31, 59), 1, "freeze"),
        ((34, 59), (30, 59), 0, "fist"),
        ((38, 59), (27, 59), 1, "fist"),
        ((34, 59), (31, 59), 0, "down"),
        ((32, 59), (33, 59), 0, "down"),
    ]
    out = []
    for i, ((nx, ny), (fx_, fy), dy, mode) in enumerate(poses):
        if mode == "fist":
            arm_n = ((36, 27 + dy), (39, 23 + dy), (38, 15 + dy))
        elif mode == "freeze":
            arm_n = ((36, 27 + dy), (42, 30 + dy), (36, 34 + dy))
        elif mode == "snap":
            arm_n = ((36, 27 + dy), (41, 32 + dy), (44, 27 + dy))
        else:
            arm_n = arm_down(dy, swing=(3, -2, 2, -1)[i % 4])
        spk = dict(SHOULDER_SPK)
        spk["y"] = 7 + dy
        spk["level"] = (3, 4, 5, 6, 5, 4, 3, 2)[i]
        out.append(side(
            tdy=dy, near=((41, 47 + dy), (nx, ny)), far=((26, 49), (fx_, fy)),
            arm_near=arm_n,
            head_kw=dict(nod=(0, 1, 0, 1, -1, 0, 1, 0)[i], eyes="smug",
                         mouth="grin"),
            spk=spk, rings=2 if i in (3, 4) else 0, phase=i,
            fx=(lambda c, i=i: note(c, 52, 10 + (i % 3) * 3)) if i in (1, 5) else None))
    return out


def row_startled():
    out = []
    for i in range(3):
        spk = dict(x=40, y=(14, 19, 17)[i], level=2, tilt=i)
        arm_n = ((36, 27), (44, 24), (46, 18)[0:2])
        out.append(side(
            tdy=(0, 1, 0)[i],
            arm_near=((36, 27), (45, 23), (47, (17, 22, 20)[i])),
            head_kw=dict(eyes="wide", mouth="open", nod=(0, 1, 0)[i]),
            spk=spk, fx=lambda c: sweat(c, 20, 12)))
    return out


def row_smirk():
    out = []
    for i in range(4):
        spk = dict(SHOULDER_SPK)
        spk["level"] = (3, 3, 4, 4)[i]
        thumb = (36, 22), (40, 27), (44, 22)
        def fx(c, i=i):
            if i >= 2:
                sparkle(c, 36, 19)
        out.append(side(
            arm_near=thumb,
            head_kw=dict(eyes="smug", mouth="smirk", shades=(0, 1, 2, 2)[i],
                         nod=(0, -1, 0, 1)[i]),
            spk=spk, fx=fx))
    return out


def row_earthquake():
    out = []
    for i in range(4):
        sh = (0, 1, -1, 0)[i]
        spk = dict(x=32 + sh, y=24, level=2)
        out.append(side(
            tdy=1, lean=sh,
            arm_near=((36, 30), (40, 34), (34, 38)),
            arm_far=((26, 30), (30, 35), (30, 38)),
            head_kw=dict(eyes="wide", mouth="open", nod=(0, 1, 0, 1)[i]),
            spk=spk,
            fx=lambda c, sh=sh: [c.s(x, 59, "jeans_sh") for x in (30 + sh, 36 + sh)]))
    return out


def row_blackout():
    out = []
    for i in range(4):
        spk = dict(x=33, y=25, level=(4, 4, 3, 1)[i], dim=True)
        out.append(side(
            tdy=0, dim=True,
            arm_near=((36, 27), (38, 32), (35, 37)),
            head_kw=dict(eyes="wide", mouth="flat", turn=(0, 1, 0, -1)[i],
                         nod=(0, 0, 1, 0)[i]),
            spk=spk))
    return out


# --------------------------------------------------------------------------
# rows — crouch
# --------------------------------------------------------------------------
def row_crouch_down():
    out = []
    steps = [(-1, 13, 40), (4, 20, 44), (7, 32, 46), (8, 47, 45)]
    for i, (tdy, spy, spx) in enumerate(steps):
        hip = 40 + tdy
        spk = dict(x=spx, y=spy, level=3)
        out.append(side(
            tdy=tdy, hip=hip,
            far=((26, 50), (30, 59)), near=((42, 49), (35, 59)),
            arm_near=((36, 27 + tdy), (43, 33 + tdy), (44, spy - 2)) if i else
            arm_down(tdy),
            head_kw=dict(eyes="smug", mouth="grin", nod=(0, 1, 1, 0)[i]),
            spk=spk))
    return out


def row_crouch_idle():
    out = []
    for i in range(4):
        dy = (0, -1, 0, 1)[i]
        hip = 48 + dy
        spk = dict(x=47, y=48, level=(2, 4, 5, 3)[i])
        out.append(side(
            tdy=6 + dy, hip=hip,
            far=((24, 52), (30, 59)), near=((44, 52), (36, 59)),
            arm_near=((36, 36), (44, 42), (48, 47)),
            head_kw=dict(eyes="smug", mouth="grin", shades=2,
                         nod=(0, 1, 0, -1)[i]),
            spk=spk, rings=1, phase=i))
    return out


def row_crouch_dance():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 1, 0, 1)[i]
        hip = 48 + dy
        kick_n = i % 2 == 0
        near = ((52, 52), (52, 56)) if kick_n else ((42, 49), (35, 59))
        far = ((26, 50), (30, 59)) if kick_n else ((20, 52), (20, 56))
        wave = i >= 3
        arm_n = ((36, 35), (44, 30), (47, 24)) if wave else \
            ((36, 35), (43, 40), (46, 42))
        spk = dict(x=45, y=47 + dy, level=(3, 4, 5, 6, 4, 2)[i])
        out.append(side(
            tdy=8 + dy, hip=hip, near=near, far=far, arm_near=arm_n,
            head_kw=dict(eyes="smug", mouth="grin",
                         nod=(0, 1, 0, 1, 0, 1)[i]),
            spk=spk, rings=1, phase=i,
            fx=(lambda c, i=i: note(c, 52, 26 + (i % 2) * 4)) if i % 2 else None))
    return out


def row_crouch_hide():
    out = []
    for i in range(4):
        dy = (0, 1, 0, 1)[i]
        spk = dict(x=26 + (0, 1, 0, -1)[i], y=34 + dy, level=2)
        out.append(side(
            tdy=10, hip=50,
            far=((24, 48), (28, 59)), near=((38, 48), (34, 59)),
            arm_near=((36, 36), (32, 40), (28, 40)),
            head_kw=dict(eyes="wide", mouth="flat", nod=(0, 1, 0, 1)[i],
                         turn=(0, 1, 0, -1)[i]),
            spk=spk,
            fx=lambda c, i=i: sweat(c, 18 + i, 24 + (i % 2))))
    return out


def row_stand_up():
    out = []
    steps = [(48, 47, 45), (44, 28, 44), (42, 17, 42), (40, 13, 40)]
    for i, (hip, spy, spx) in enumerate(steps):
        tdy = 8 if hip >= 44 else max(0, hip - 40)
        if i == 3:
            arm_n = ((36, 27), (39, 22), (38, 14))
        elif i == 0:
            arm_n = ((36, 35), (42, 40), (45, 44))
        else:
            arm_n = ((36, 27 + tdy), (41, 34 + tdy), (46, 30 + tdy))
        spk = dict(x=spx, y=spy, level=(2, 4, 5, 6)[i])
        out.append(side(
            tdy=tdy, hip=hip,
            far=((26, 50), (30, 59)), near=((42, 49), (35, 59)),
            arm_near=arm_n,
            head_kw=dict(eyes="smug", mouth="grin",
                         nod=(0, 1, -1, 0)[i]),
            spk=spk, rings=2 if i == 3 else 0, phase=i))
    return out



# --------------------------------------------------------------------------
# front view (sitting on the invisible bench)
# --------------------------------------------------------------------------
def head_front(c, y=16, dy=0, nod=0, eyes="smug", mouth="grin", shades=0,
               turn=0):
    y += dy + nod
    x = 32 + turn
    # neck
    c.rect(x - 2, y + 9, x + 2, y + 10, "skin")
    c.h(x - 2, x + 2, y + 10, "skin_sh")
    # face
    c.rect(x - 5, y, x + 4, y + 8, "skin")
    c.h(x - 4, x + 3, y + 9, "skin")
    c.h(x - 3, x + 2, y + 9, "skin_sh")
    c.v(x - 5, y + 2, y + 8, "skin_hi")
    c.s(x - 2, y + 5, "skin_sh")
    c.s(x + 1, y + 5, "skin_sh")
    # nose
    c.s(x - 1, y + 6, "skin_sh")
    c.s(x, y + 6, "skin_sh")
    # ears
    c.rect(x - 6, y + 3, x - 6, y + 5, "skin_sh")
    c.rect(x + 5, y + 3, x + 5, y + 5, "skin_sh")
    # eyes
    if shades < 2:
        c.s(x - 3, y + 3, "eye")
        c.s(x + 2, y + 3, "eye")
        c.s(x - 3, y + 2, "hair_sh")
        c.s(x + 2, y + 2, "hair_sh")
        if eyes == "wide":
            c.s(x - 4, y + 2, "white")
            c.s(x + 3, y + 2, "white")
        elif eyes == "shut_grin":
            c.h(x - 4, x - 2, y + 3, "hair_sh")
            c.h(x + 1, x + 3, y + 3, "hair_sh")
    # mouth
    if mouth in ("grin", "smirk"):
        c.h(x - 2, x + 1, y + 8, "mouth")
        c.s(x, y + 8, "white")
        c.s(x + 1, y + 7, "mouth")
    elif mouth == "open":
        c.rect(x - 2, y + 7, x + 1, y + 8, "mouth")
        c.h(x - 2, x, y + 7, "white")
    else:
        c.h(x - 2, x + 1, y + 8, "mouth")
    # spiky hair poking out round the cap
    for sx in (x - 6, x - 3, x, x + 3, x + 5):
        c.s(sx, y - 1, "hair")
    c.s(x - 5, y + 1, "hair")
    c.s(x + 4, y + 1, "hair")
    # backwards cap: the adjuster and logo face the aisle
    c.h(x - 5, x + 4, y - 5, "hat")
    c.h(x - 6, x + 5, y - 4, "hat")
    c.h(x - 6, x + 5, y - 3, "hat")
    c.h(x - 5, x + 4, y - 2, "hat_sh")
    c.h(x - 4, x + 3, y - 1, "hat")
    c.s(x - 2, y - 2, "white")
    c.s(x - 1, y - 2, "white")
    # sunglasses
    if shades == 0:
        c.h(x - 5, x + 4, y + 1, "hat")
        c.s(x + 2, y + 1, "cyan")
        c.s(x - 5, y + 2, "hat_sh")
        c.s(x + 4, y + 2, "hat_sh")
    elif shades == 1:
        c.h(x - 4, x + 4, y + 2, "hat")
        c.s(x + 2, y + 2, "cyan")
    else:
        c.h(x - 5, x + 4, y + 3, "hat")
        c.s(x + 1, y + 3, "cyan")
        c.h(x - 5, x + 4, y + 4, "hat_sh")
    return c


def torso_front(c, dy=0, dim=False, lean=0, flutter=0):
    sy = 26 + dy
    hem = 46 + dy
    x0, x1 = 22 + lean, 41 + lean
    base, hi, sh, dk = ("hoodie_dk", "hoodie_sh", "hoodie_dk",
                        "hoodie_dk") if dim else ("hoodie", "hoodie_hi",
                                                  "hoodie_sh", "hoodie_dk")
    c.h(x0 + 3, x1 - 3, sy, hi)
    c.rect(x0 + 1, sy + 1, x1 - 1, sy + 4, base)
    c.rect(x0, sy + 5, x1, hem, base)
    c.v(x0, sy + 5, hem - 2, sh)
    c.v(x1, sy + 5, hem - 1, hi)
    c.h(x0, x1, hem, dk)
    c.h(x0, x1, hem - 1, sh)
    c.h(x0 + 5, x1 - 5, hem - 7, sh)                 # pocket
    c.v(x0 + 5, hem - 6, hem - 3, sh)
    c.v(x1 - 5, hem - 6, hem - 3, sh)
    if not dim:
        c.v(29, sy + 3, sy + 7, "white")
        c.s(29, sy + 8, "white")
        c.v(34, sy + 3, sy + 7, "white")
    c.h(x0 + 5, x1 - 5, sy + 1, dk)                  # collar
    if flutter:
        c.s(x0 - 1, hem, base)
        c.s(x1 + 1, hem - 2, base)
    return c


def leg_front(c, hip, knee, ankle, back=False, dim=False):
    base = "jeans_sh" if (back or dim) else "jeans"
    hi = "jeans" if (back or dim) else "jeans_hi"
    limb(c, hip, knee, 9, base, "jeans_sh", hi)
    limb(c, knee, ankle, 8, base, "jeans_sh", hi)
    c.h(ankle[0] - 4, ankle[0] + 3, ankle[1] - 2, "jeans_sh")
    c.h(ankle[0] - 3, ankle[0] + 2, ankle[1] - 3, base)


def sneaker_front(c, ax, ay, back=False, dim=False):
    up = "shoe_sh" if (back or dim) else "shoe"
    c.rect(ax - 4, ay - 4, ax + 4, ay - 1, up)
    c.h(ax - 4, ax + 4, ay - 1, "shoe_sh")
    c.h(ax - 4, ax + 4, ay, "sole")
    c.h(ax - 4, ax + 4, ay + 1, "sole")
    if not dim:
        for lx in (ax - 2, ax, ax + 2):
            c.s(lx, ay - 3, "neon")
    c.s(ax + 3, ay - 1, "shoe_sh")


def front_sit(c=None, dy=0, hip=45, knee_out=0, knee_lift=(0, 0),
              arm_near=None, arm_far=None, head_kw=None, spk=None, rings=0,
              phase=0, fx=None, dim=False, lean=0, flutter=0):
    c = canvas() if c is None else c
    left_ankle = (22 - knee_out, 58)
    right_ankle = (42 + knee_out, 58)
    leg_front(c, (28, hip), (21 - knee_out, 49 - knee_lift[0]), left_ankle,
              back=True, dim=dim)
    sneaker_front(c, left_ankle[0], left_ankle[1], back=True, dim=dim)
    if arm_far:
        arm(c, *arm_far, back=True, dim=dim)
    torso_front(c, dy=dy, dim=dim, lean=lean, flutter=flutter)
    leg_front(c, (36, hip), (43 + knee_out, 49 - knee_lift[1]), right_ankle,
              dim=dim)
    sneaker_front(c, right_ankle[0], right_ankle[1], dim=dim)
    if arm_near:
        arm(c, *arm_near, dim=dim)
    head_front(c, dy=dy, **(head_kw or {}))
    if spk:
        if rings:
            sound_rings(c, spk["x"] + 9, spk["y"] + 7, phase, rings)
        speaker(c, **spk)
    if fx:
        fx(c)
    return c


# --------------------------------------------------------------------------
# rows — sitting (invisible bench)
# --------------------------------------------------------------------------
def row_sit_down():
    out = []
    for i in range(4):
        hip = (41, 43, 45, 45)[i]
        dy = (0, 1, 2, 3)[i]
        spk = dict(x=26, y=(18, 26, 32, 33)[i], level=(2, 3, 4, 3)[i])
        arms = (
            (24, 29), (19, 34), (22, 40),
        ), ((41, 29), (46, 34), (43, 40))
        out.append(front_sit(
            dy=dy, hip=hip, knee_out=(0, 3, 5, 6)[i],
            arm_near=arms[1], arm_far=arms[0],
            head_kw=dict(eyes="smug", mouth="grin", nod=(0, 0, 1, 1)[i]),
            spk=spk))
    return out


def row_sit_front_idle():
    out = []
    for i in range(4):
        dy = (0, 1, 0, 1)[i]
        spk = dict(x=23, y=36 + dy, level=(2, 5, 6, 3)[i])
        out.append(front_sit(
            dy=dy, hip=45, knee_out=6,
            arm_near=((40, 29 + dy), (46, 36 + dy), (42, 42 + dy)),
            arm_far=((24, 29 + dy), (18, 36 + dy), (23, 42 + dy)),
            head_kw=dict(eyes="smug", mouth="grin", nod=(0, 1, 0, 1)[i]),
            spk=spk))
    return out


def row_sit_side_idle():
    out = []
    for i in range(4):
        tap = (0, 1, 0, 1)[i]
        spk = dict(x=40, y=30, level=(3, 3, 4, 4)[i])
        phone = ((36, 30), (44, 34), (46, 28))
        out.append(side(
            tdy=2, hip=44, sit=True,
            far=((42, 45), (42, 58 - tap)),
            near=((46, 44), (46, 57)),
            arm_near=phone,
            head_kw=dict(eyes="down", mouth="smirk",
                         nod=(0, 1, 1, 0)[i]),
            spk=spk,
            fx=lambda c, i=i: c.s(46, 26 + (i % 2), "cyan")))
    return out


def row_sit_volume_max():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 1, 0, 1)[i]
        spk = dict(x=23 + (1 if i % 2 else 0), y=0, level=6, red=True)
        out.append(front_sit(
            dy=dy, hip=45, knee_out=6,
            knee_lift=((2, 0), (0, 2))[i % 2],
            arm_near=((40, 29 + dy), (47, 22 + dy), (42, 11 + dy)),
            arm_far=((24, 29 + dy), (17, 22 + dy), (22, 11 + dy)),
            head_kw=dict(eyes="shut_grin", mouth="open",
                         nod=(0, 1, 0, 1, 0, 1)[i]),
            spk=spk, rings=3, phase=i * 2, flutter=1))
    return out


def row_sit_startled():
    out = []
    for i in range(3):
        dy = (0, 1, 0)[i]
        spk = dict(x=24, y=(32, 35, 33)[i], level=2, tilt=i)
        out.append(front_sit(
            dy=dy, hip=45, knee_out=6,
            arm_near=((40, 29), (45, 33), (38, 37)),
            arm_far=((24, 29), (21, 34), (27, 37)),
            head_kw=dict(eyes="wide", mouth="open", nod=(0, 1, 0)[i]),
            spk=spk, fx=lambda c: sweat(c, 17, 20)))
    return out


def row_sit_smirk():
    out = []
    for i in range(4):
        dy = (0, 1, 0, 1)[i]
        spk = dict(x=25, y=36 + dy, level=(3, 3, 4, 4)[i])
        out.append(front_sit(
            dy=dy, hip=45, knee_out=6,
            arm_near=((40, 30 + dy), (46, 34 + dy), (50, 33 + dy)),
            arm_far=((24, 29 + dy), (19, 34 + dy), (23, 38 + dy)),
            head_kw=dict(eyes="smug", mouth="smirk",
                         shades=(0, 1, 2, 2)[i], nod=(0, 0, 1, 0)[i]),
            spk=spk,
            fx=(lambda c: sparkle(c, 33, 25)) if i >= 2 else None))
    return out


ROWS = [
    ("idle_bob", 6.0, row_idle_bob),
    ("walk_dance", 9.0, row_walk_dance),
    ("boombox_up", 6.0, row_boombox_up),
    ("volume_max", 12.0, row_volume_max),
    ("dance", 10.0, row_dance),
    ("startled", 8.0, row_startled),
    ("smirk", 5.0, row_smirk),
    ("earthquake_react", 8.0, row_earthquake),
    ("blackout_react", 5.0, row_blackout),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle", 5.0, row_crouch_idle),
    ("crouch_dance", 9.0, row_crouch_dance),
    ("crouch_hide", 6.0, row_crouch_hide),
    ("stand_up", 7.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_volume_max", 10.0, row_sit_volume_max),
    ("sit_startled", 8.0, row_sit_startled),
    ("sit_smirk", 5.0, row_sit_smirk),
]


def add_alias_animations(path, aliases):
    """Give the controller its idle/walk_side names without extra sheet rows."""
    txt = open(path).read()
    marker = "animations = ["
    head = txt[:txt.index(marker) + len(marker)]
    body = txt[txt.index(marker) + len(marker):]
    blocks, depth, start = [], 0, None
    for j, ch in enumerate(body):
        if ch == "{":
            if depth == 0:
                start = j
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                blocks.append(body[start:j + 1])
    by_name = {}
    for block in blocks:
        name = block[block.index('"name": &"') + 10:]
        by_name[name[:name.index('"')]] = block
    for alias, target in aliases.items():
        block = by_name[target]
        target_name = '"name": &"%s"' % target
        blocks.append(block.replace(target_name, '"name": &"%s"' % alias))
    open(path, "w").write(head + ",\n".join(blocks) + "]\n")


def main():
    real_export.export("schoolboy", ROWS, PAL)
    add_alias_animations(
        os.path.join(ROOT, "assets", "characters_real", "schoolboy",
                     "schoolboy_frames.tres"),
        {"idle": "idle_bob", "walk_side": "walk_dance",
         "walk_side_left": "walk_dance"})


if __name__ == "__main__":
    main()
