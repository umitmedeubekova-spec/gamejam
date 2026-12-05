"""Body parts for the schoolboy and his speaker. Absolute pixel coordinates."""

import math


# --------------------------------------------------------------------------
# HEAD — 13 px wide, 13 px tall (cap 4, sunglasses band, face)
# --------------------------------------------------------------------------
def head_front(c, x, y, eyes="smug", mouth="grin", sun="up", cap=True,
               sweat=False, hair=0):
    # --- backwards baseball cap
    if cap:
        c.h(x + 2, x + 10, y + 0, "cap")
        c.h(x + 0, x + 12, y + 1, "cap")
        c.h(x + 0, x + 12, y + 2, "cap")
        c.h(x - 1, x + 0, y + 1, "cap")      # brim sticking out at the back
        c.h(x + 12, x + 13, y + 1, "cap")
        c.h(x + 12, x + 13, y + 2, "cap")
        c.h(x - 1, x + 0, y + 2, "cap")
        # headband gap + tiny white logo
        c.h(x + 5, x + 7, y + 2, "ol")
        c.s(x + 6, y + 1, "white")
        c.s(x + 5, y + 2, "white")
    # --- spiky hair escaping under the cap
    for px, py in ((x - 1, y + 3), (x + 0, y + 4), (x + 12, y + 3),
                   (x + 13, y + 4), (x + 3, y + 3), (x + 9, y + 3)):
        c.s(px, py, "hair")
    if hair:
        for px, py in ((x + 1, y + 3), (x + 7, y + 3), (x + 11, y + 3),
                       (x + 14, y + 5), (x - 2, y + 5)):
            c.s(px, py, "hair")
    # --- face
    c.h(x + 2, x + 10, y + 3, "skin")
    c.h(x + 1, x + 11, y + 4, "skin")
    for r in range(5, 12):
        c.h(x + 1, x + 11, y + r, "skin")
    c.h(x + 3, x + 9, y + 12, "skin")
    c.s(x + 1, y + 11, "skin_sh")
    c.s(x + 11, y + 11, "skin_sh")
    # --- sunglasses: pushed up on the forehead, or down over the eyes
    band = y + 4 if sun == "up" else y + 8
    if sun in ("up", "down"):
        c.h(x + 2, x + 5, band, "dark")
        c.h(x + 7, x + 10, band, "dark")
        c.h(x + 2, x + 10, band + 1, "dark")
        c.s(x + 6, band, "dark")
        c.s(x + 2, band, "white")
        c.s(x + 7, band + 1, "ol")
    # --- eyes
    ey = y + 7 if sun == "up" else y + 8
    if eyes == "smug":
        c.h(x + 3, x + 4, ey, "hair")
        c.h(x + 8, x + 9, ey, "hair")
        c.s(x + 3, ey - 1, "skin_sh")
        c.s(x + 9, ey - 1, "skin_sh")
    elif eyes == "wide":
        c.rect(x + 3, ey - 1, x + 4, ey, "white")
        c.rect(x + 8, ey - 1, x + 9, ey, "white")
        c.s(x + 3, ey, "hair")
        c.s(x + 9, ey, "hair")
    elif eyes == "closed":
        c.h(x + 3, x + 4, ey, "hair")
        c.h(x + 8, x + 9, ey, "hair")
        c.s(x + 3, ey - 1, "skin")
    elif eyes == "happy":
        c.s(x + 3, ey, "hair")
        c.s(x + 4, ey - 1, "hair")
        c.s(x + 8, ey - 1, "hair")
        c.s(x + 9, ey, "hair")
    elif eyes == "squint":
        c.h(x + 3, x + 4, ey, "hair")
        c.h(x + 8, x + 9, ey, "hair")
        c.s(x + 4, ey - 1, "skin_sh")
        c.s(x + 8, ey - 1, "skin_sh")
    # --- nose + cocky mouth
    c.s(x + 6, ey + 2, "skin_sh")
    my = y + 10
    if mouth == "grin":
        c.h(x + 5, x + 8, my, "mouth")
        c.s(x + 8, my - 1, "mouth")
        c.s(x + 6, my, "white")          # one tooth
    elif mouth == "smirk":
        c.h(x + 6, x + 8, my, "mouth")
        c.s(x + 9, my - 1, "mouth")
    elif mouth == "open":
        c.rect(x + 5, my - 1, x + 8, my + 1, "mouth")
        c.h(x + 6, x + 7, my - 1, "white")
    elif mouth == "flat":
        c.h(x + 6, x + 7, my, "mouth")
    elif mouth == "bite":
        c.h(x + 5, x + 8, my, "mouth")
        c.h(x + 6, x + 7, my, "white")
    if sweat:
        c.s(x + 13, y + 3, "white")
        c.s(x + 13, y + 4, "white")
    return c


def head_side(c, x, y, eyes="smug", mouth="smirk", sun="up"):
    """11 px wide profile facing right."""
    c.h(x + 2, x + 8, y + 0, "cap")
    c.h(x + 0, x + 10, y + 1, "cap")
    c.h(x + 0, x + 10, y + 2, "cap")
    c.h(x - 2, x - 1, y + 1, "cap")          # backwards brim behind the head
    c.h(x - 2, x - 1, y + 2, "cap")
    c.s(x + 4, y + 1, "white")
    c.h(x + 6, x + 8, y + 2, "ol")
    for px, py in ((x - 1, y + 3), (x + 5, y + 3), (x + 10, y + 3),
                   (x + 9, y + 4)):
        c.s(px, py, "hair")
    c.h(x + 3, x + 9, y + 3, "skin")
    for r in range(4, 11):
        c.h(x + 2, x + 9, y + r, "skin")
    c.h(x + 4, x + 8, y + 11, "skin")
    c.s(x + 10, y + 6, "skin")               # nose
    band = y + 4 if sun == "up" else y + 8
    if sun in ("up", "down"):
        c.h(x + 3, x + 6, band, "dark")
        c.h(x + 3, x + 9, band + 1, "dark")
        c.s(x + 3, band, "white")
    ey = y + 6 if sun == "up" else y + 7
    if eyes == "smug":
        c.h(x + 6, x + 7, ey, "hair")
    elif eyes == "wide":
        c.rect(x + 6, ey - 1, x + 7, ey, "white")
        c.s(x + 7, ey, "hair")
    elif eyes == "closed":
        c.h(x + 6, x + 7, ey, "hair")
    elif eyes == "happy":
        c.s(x + 6, ey, "hair")
        c.s(x + 7, ey - 1, "hair")
    c.s(x + 6, ey + 2, "skin_sh")
    if mouth == "smirk":
        c.h(x + 7, x + 8, y + 10, "mouth")
    elif mouth == "grin":
        c.h(x + 6, x + 8, y + 10, "mouth")
        c.s(x + 6, y + 10, "white")
    elif mouth == "open":
        c.rect(x + 6, y + 9, x + 8, y + 10, "mouth")
        c.s(x + 7, y + 9, "white")
    return c


# --------------------------------------------------------------------------
# TORSO / LEGS
# --------------------------------------------------------------------------
def torso_front(c, x, y, h=11, pocket=True, hood=True):
    """Oversized orange hoodie, 12 px wide at the shoulders, flaring at the hem."""
    c.rect(x, y, x + 11, y + h - 1, "orange")
    c.h(x + 1, x + 10, y, "orange_hi")
    c.h(x, x + 10, y + h - 1, "orange_sh")
    c.v(x + 11, y + 1, y + h - 1, "orange_sh")
    c.s(x, y + 1, "orange_hi")
    if hood:
        c.h(x + 3, x + 8, y, "orange_sh")
        c.h(x + 2, x + 9, y + 1, "orange_sh")
        c.s(x + 4, y + 2, "white")
        c.s(x + 7, y + 2, "white")
    if pocket:
        c.h(x + 3, x + 8, y + h - 3, "orange_sh")
        c.h(x + 3, x + 8, y + h - 2, "orange_sh")
        c.s(x + 3, y + h - 4, "orange_sh")
    return c


def torso_side(c, x, y, h=11):
    c.rect(x, y, x + 9, y + h - 1, "orange")
    c.h(x + 1, x + 8, y, "orange_hi")
    c.h(x, x + 8, y + h - 1, "orange_sh")
    c.v(x + 9, y + 1, y + h - 1, "orange_sh")
    c.h(x + 1, x + 5, y + 1, "orange_sh")
    c.h(x + 2, x + 7, y + h - 3, "orange_sh")
    return c


def legs_front(c, x, y, h=7, lift_l=0, lift_r=0, spread=0):
    """Baggy jeans stacked over high-tops."""
    c.rect(x + 1 - spread, y, x + 5 - spread, y + h - 1, "jean")
    c.rect(x + 6 + spread, y, x + 10 + spread, y + h - 1, "jean")
    c.v(x + 5 - spread, y, y + h - 1, "jean_sh")
    c.v(x + 10 + spread, y, y + h - 1, "jean_sh")
    c.h(x + 1 - spread, x + 5 - spread, y + h - 1, "jean_sh")
    c.h(x + 6 + spread, x + 10 + spread, y + h - 1, "jean_sh")
    c.s(x + 2 - spread, y + 2, "jean_sh")
    c.s(x + 8 + spread, y + 3, "jean_sh")
    shoe_front(c, x - 1 - spread, y + h, lift_l)
    shoe_front(c, x + 6 + spread, y + h, lift_r)
    return c


def shoe_front(c, x, y, lift=0):
    y -= lift
    c.rect(x, y, x + 5, y + 3, "white")
    c.h(x, x + 5, y, "jean_sh")             # high-top collar
    c.h(x + 1, x + 2, y + 1, "green")       # neon laces
    c.h(x + 3, x + 4, y + 2, "green")
    c.h(x, x + 5, y + 3, "jean_sh")         # sole
    c.s(x + 4, y + 1, "white")
    return c


def legs_side(c, x, y, h=7, phase=0):
    stride = [0, 1, 2, 1, 0, -1, 0, 1][phase % 8]
    back = x - 2 + stride
    front = x + 3 - stride
    c.rect(back, y, back + 3, y + h - 1, "jean")
    c.rect(front, y, front + 3, y + h - 1, "jean")
    c.v(back + 3, y, y + h - 1, "jean_sh")
    c.v(front + 3, y, y + h - 1, "jean_sh")
    shoe_side(c, back, y + h, max(0, -stride))
    shoe_side(c, front, y + h, max(0, stride))
    return c


def shoe_side(c, x, y, lift=0):
    y -= lift
    c.rect(x, y, x + 6, y + 2, "white")
    c.h(x, x + 6, y + 3, "jean_sh")
    c.h(x + 1, x + 2, y + 1, "green")
    c.s(x + 5, y + 1, "jean_sh")
    return c


def arm_front(c, x, y, n=6, hand=True, col="orange", hi="orange_hi",
              sh="orange_sh"):
    c.rect(x, y, x + 1, y + n - 1, col)
    c.s(x, y, hi)
    c.v(x + 1, y + 1, y + n - 1, sh)
    if hand:
        c.rect(x, y + n, x + 1, y + n + 1, "skin")
        c.v(x + 1, y + n, y + n + 1, "skin_sh")
    return c


# --------------------------------------------------------------------------
# SPEAKER + SOUND
# --------------------------------------------------------------------------
def speaker(c, x, y, w=13, h=15, eq="cyan", cones=True, loud=False,
             eq_phase=1):
    """Giant neon-green bluetooth speaker with a black grill and equalizer."""
    c.rect(x + 1, y, x + w - 2, y + h - 1, "green")
    c.rect(x, y + 2, x + w - 1, y + h - 3, "green")
    c.h(x + 1, x + w - 2, y + h - 1, "green_sh")
    c.v(x + w - 1, y + 3, y + h - 3, "green_sh")
    c.h(x + 2, x + w - 3, y, "green_sh")
    # handle
    c.h(x + 4, x + w - 5, y - 1, "dark")
    c.s(x + 4, y, "dark")
    c.s(x + w - 5, y, "dark")
    # knobs
    c.s(x + w - 3, y + 1, "white")
    c.s(x + w - 5, y + 1, "white")
    # black grill panel
    c.rect(x + 2, y + 3, x + w - 3, y + h - 5, "dark")
    if cones:
        for cx in (x + 3, x + 7):
            c.rect(cx, y + 4, cx + 3, y + 7, "green_sh")
            c.rect(cx + 1, y + 5, cx + 2, y + 6, "dark")
            c.s(cx, y + 5, "green")
    # equalizer strip
    bars = ("cyan", "white", "green") if not loud else ("red", "white", "red")
    for i in range(6):
        hgt = (i * 3 + eq_phase + (2 if loud else 0)) % 4 + 1
        c.v(x + 3 + i, y + h - 6 - hgt, y + h - 6, bars[i % 3])
    return c


def sound_rings(c, cx, cy, radii=(4, 7, 10), col="cyan", a0=-80, a1=80,
                step=9):
    """Concentric arcs radiating from the speaker."""
    for r in radii:
        for a in range(a0, a1 + 1, step):
            px = cx + int(round(r * math.cos(math.radians(a))))
            py = cy + int(round(r * math.sin(math.radians(a))))
            c.s(px, py, col)
    return c


def note(c, x, y, col="white"):
    c.v(x + 1, y, y + 3, col)
    c.s(x, y + 3, col)
    c.s(x + 1, y + 3, col)
    c.s(x + 2, y, col)
    c.s(x + 3, y + 1, col)
    return c


def sweat(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")
    c.s(x, y + 2, "white")
    return c


def speaker_eq_only(c, x, y, w, h, col="cyan", phase=0, nbars=4):
    """Just the lit equalizer bars (used after a blackout remap)."""
    for i in range(nbars):
        hgt = (i * 3 + phase) % 4 + 1
        c.v(x + 3 + i * 2, y + h - 6 - hgt, y + h - 6, col)
    return c


def wave(c, x, y, col="cyan", size=2, flip=False):
    """A 1 px '(' or ')' arc: 5 rows for size 2, 6 for size 3."""
    if size == 2:
        pts = [(1, 0), (0, 1), (0, 2), (0, 3), (1, 4)]
        span = 2
    else:
        pts = [(2, 0), (1, 1), (0, 2), (0, 3), (1, 4), (2, 5)]
        span = 3
    for dx, dy in pts:
        c.s(x + (span - dx if flip else dx), y + dy, col)
    return c
