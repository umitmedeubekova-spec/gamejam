"""The player: an exhausted Kazakh university student — 36 clips, five views.

Drawn natively at 64 x 64 on the same grid as the rest of characters_real:
feet on row 63, about 57 px tall, roughly seven heads.  Views are FRONT,
FRONT-3/4, SIDE (facing right), BACK-3/4 and BACK; the engine mirrors the
side view for the other direction.

Clips follow the character sheet: standing idles and walks, dash-squeeze,
reactions, crouch and sit sets.  The headphones, red sneakers and the
overstuffed olive backpack are the silhouette; the LED ring is the accent that
stays bright even in the blackout clip.

Run:  python3 tools/real_player.py
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import human_parts as H
import human_palette as HP
import real_export
from art_lib import C

CELL = 64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

GROUND = 63
SHOULDER_Y = 19
HIP_Y = 35
ANKLE_Y = 58                 # shoe occupies 58..63

# --------------------------------------------------------------------------
# palette — 32 working colours + a few saturated accents
# --------------------------------------------------------------------------
PAL = {
    "ol":       "#101018", "ol_skin": "#5A3F2E", "ol_cloth": "#131A2C",
    # tired skin
    "skin":     "#DDB08D", "skin_sh": "#BC8A66", "skin_dk": "#996949",
    "skin_hi":  "#EFCBA8",
    # messy black hair, eyes, mouth, purple bags
    "hair":     "#241F25", "hair_sh": "#131014", "hair_hi": "#39303A",
    "eye":      "#121016", "white": "#F2EFE7", "mouth": "#965D55",
    "bags":     "#6E5478",
    # navy hoodie with a faded white logo
    "hoodie":   "#2E3A63", "hoodie_hi": "#415081", "hoodie_sh": "#202946",
    "hoodie_dk": "#151B30",
    # grey sweatpants
    "jeans":    "#6B7280", "jeans_hi": "#828997", "jeans_sh": "#494F5A",
    # bright red sneakers (the find-the-player accent)
    "shoe":     "#D93B33", "shoe_sh": "#A32722", "sole": "#EFEBDD",
    "metal":    "#8F969E",
    # olive-green overstuffed backpack
    "bag":      "#596134", "bag_hi": "#6F7845", "bag_sh": "#3D4323",
    # giant black headphones with a cyan LED ring
    "hp":       "#1C1D25", "hp_hi": "#2F313C", "hp_sh": "#0D0E13",
    "cyan":     "#4FE3F0", "cyan_dk": "#1E8E9C",
    # effects / props
    "led_red":  "#FF3B30", "green": "#7BFF6A", "gold": "#E8B54A",
    "pink":     "#F07C97", "cord": "#3A3B44", "dark": "#15161C",
}

OUT = HP.outline_map(PAL)
OUT.update({
    "bags": "ol_skin", "white": "ol", "eye": "ol", "dark": "ol",
    "hp": "ol", "hp_hi": "ol", "hp_sh": "ol", "cord": "ol", "metal": "ol",
    "cyan": "ol", "cyan_dk": "ol", "led_red": "ol", "green": "ol",
    "gold": "ol", "pink": "ol",
})
LUM = HP.lum_map(PAL)

# the blackout variant: everything drops one step, the LEDs keep glowing
DIM = {
    "skin": "skin_sh", "skin_sh": "skin_dk", "skin_dk": "skin_dk",
    "skin_hi": "skin_sh",
    "hoodie": "hoodie_sh", "hoodie_hi": "hoodie", "hoodie_sh": "hoodie_dk",
    "hoodie_dk": "hoodie_dk",
    "jeans": "jeans_sh", "jeans_hi": "jeans", "jeans_sh": "jeans_sh",
    "shoe": "shoe_sh", "shoe_sh": "shoe_sh", "sole": "metal",
    "bag": "bag_sh", "bag_hi": "bag", "bag_sh": "bag_sh",
    "white": "metal", "hair": "hair", "hair_sh": "hair_sh",
    "hair_hi": "hair", "gold": "bag_sh", "pink": "bags", "green": "cyan",
    "bags": "bags", "eye": "eye", "mouth": "mouth", "metal": "metal",
    "dark": "dark", "cord": "cord", "hp": "hp", "hp_hi": "hp_hi",
    "hp_sh": "hp_sh", "cyan": "cyan", "cyan_dk": "cyan_dk",
    "led_red": "led_red",
}


def canvas():
    return C(OUT, LUM, "ol", w=CELL, h=CELL)


def dim(cv):
    return cv.remap(DIM)


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def limb(c, a, b, w, base, sh, hi):
    H.limb(c, a[0] - w // 2, a[1], b[0] - w // 2, b[1], w, base, sh, hi)


def skin_limb(c, a, b, w):
    H.limb(c, a[0] - w // 2, a[1], b[0] - w // 2, b[1], w,
           "skin", "skin_dk", "skin_hi")


def hand(c, x, y, back=False):
    base = "skin_sh" if back else "skin"
    c.rect(x - 1, y, x + 1, y + 1, base)
    c.s(x - 1, y, "skin_sh" if back else "skin_hi")
    c.s(x + 1, y + 1, "skin_dk")
    c.s(x - 1, y + 2, "skin_sh")            # fingers, 1 px apart
    c.s(x, y + 2, "skin_dk")
    c.s(x + 1, y + 2, "skin_sh")


def arm(c, sh, el, hd, back=False, sleeves_up=True, w=4):
    base = "hoodie_sh" if back else "hoodie"
    hi = "hoodie" if back else "hoodie_hi"
    limb(c, sh, el, w, base, "hoodie_dk", hi)
    if sleeves_up:
        c.h(el[0] - w // 2, el[0] + w // 2, el[1], "hoodie_dk")
        skin_limb(c, el, hd, max(2, w - 2))
    else:
        limb(c, el, hd, w - 1, base, "hoodie_dk", hi)
    hand(c, hd[0], hd[1] + 1, back=back)


def sneaker_front(c, ax, bottom=GROUND, back=False, lift=0):
    up = "shoe_sh" if back else "shoe"
    b = bottom - lift
    c.rect(ax - 3, b - 4, ax + 3, b - 2, up)      # upper
    c.h(ax - 3, ax + 3, b - 4, "shoe_sh")         # collar
    c.h(ax - 2, ax + 2, b - 3, "white")           # laces
    c.s(ax - 3, b - 2, "shoe_sh")
    c.s(ax + 3, b - 2, "shoe_sh")
    c.h(ax - 3, ax + 3, b - 1, "white")           # white midsole
    c.h(ax - 3, ax + 3, b, "sole")
    c.s(ax + 2, b - 2, "white")                   # toe highlight


def sneaker_side(c, ax, ay, heel_up=0, back=False):
    H.shoe_side(c, ax, ay, heel_up=heel_up)
    # louder red: repaint the upper, keep the white sole and laces
    top = ay - 1 - heel_up
    up = "shoe_sh" if back else "shoe"
    for x in range(ax - 2, ax + 5):
        for y in range(top, top + 3):
            if c.g(x, y) in ("shoe", "shoe_sh"):
                c.s(x, y, up)
    c.h(ax - 1, ax + 2, top + 1, "white")
    c.s(ax + 4, top + 1, "shoe_sh")


# --------------------------------------------------------------------------
# FRONT / BACK head
# --------------------------------------------------------------------------
def head_front(c, x=28, y=9, turn=0, eyes="tired", mouth="flat", brow=0,
               look=0, sweat=False, stubble=True, messy=True):
    """8 x 9 face: nose, brow ridge, 2-3 px eyes with pupil and highlight."""
    x += turn
    # neck
    c.rect(x + 2, y + 9, x + 5, y + 10, "skin")
    c.v(x + 5, y + 9, y + 10, "skin_sh")
    # skull + jaw
    c.h(x + 1, x + 6, y, "skin")
    c.rect(x, y + 1, x + 7, y + 6, "skin")
    c.h(x + 1, x + 6, y + 7, "skin")
    c.h(x + 1, x + 5, y + 8, "skin_sh")
    # light from the top-left
    c.v(x, y + 2, y + 4, "skin_hi")
    c.v(x + 7, y + 2, y + 6, "skin_sh")
    c.s(x + 1, y + 7, "skin_sh")
    # ears
    c.s(x - 1, y + 4, "skin")
    c.s(x - 1, y + 5, "skin_sh")
    c.s(x + 8, y + 4, "skin")
    c.s(x + 8, y + 5, "skin_sh")
    # brow ridge + brows
    c.h(x + 1, x + 2, y + 2 - brow, "hair_sh")
    c.h(x + 5, x + 6, y + 2 - brow, "hair_sh")
    # eyes: pupil + highlight, deep purple bags underneath
    if eyes == "tired":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.h(x + 5, x + 6, y + 4, "eye")
        c.s(x + 2, y + 4, "white")
        c.s(x + 6, y + 4, "white")
        c.h(x + 1, x + 2, y + 5, "bags")
        c.h(x + 5, x + 6, y + 5, "bags")
        c.s(x + 2, y + 6, "bags")
    elif eyes == "sleepy":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.h(x + 5, x + 6, y + 4, "eye")
        c.h(x + 1, x + 2, y + 3, "skin_sh")
        c.h(x + 5, x + 6, y + 3, "skin_sh")
        c.h(x + 1, x + 2, y + 5, "bags")
        c.h(x + 5, x + 6, y + 5, "bags")
    elif eyes == "wide":
        c.rect(x + 1, y + 3, x + 2, y + 4, "white")
        c.rect(x + 5, y + 3, x + 6, y + 4, "white")
        c.s(x + 2, y + 4 + look, "eye")
        c.s(x + 6, y + 4 + look, "eye")
        c.s(x + 1, y + 3, "white")
        c.s(x + 5, y + 3, "white")
    elif eyes == "bloodshot":
        c.rect(x + 1, y + 3, x + 2, y + 4, "white")
        c.rect(x + 5, y + 3, x + 6, y + 4, "white")
        c.s(x + 1, y + 3, "pink")
        c.s(x + 6, y + 4, "pink")
        c.s(x + 2, y + 4, "eye")
        c.s(x + 6, y + 3, "eye")
    elif eyes == "closed":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.h(x + 5, x + 6, y + 4, "eye")
    elif eyes == "squeeze":
        c.h(x + 1, x + 2, y + 4, "hair_sh")
        c.h(x + 5, x + 6, y + 4, "hair_sh")
        c.s(x + 1, y + 3, "hair_sh")
        c.s(x + 6, y + 3, "hair_sh")
    elif eyes == "twitch":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.rect(x + 5, y + 3, x + 6, y + 4, "white")
        c.s(x + 6, y + 4, "eye")
    elif eyes == "down":
        c.h(x + 1, x + 2, y + 5, "eye")
        c.h(x + 5, x + 6, y + 5, "eye")
    elif eyes == "blank":
        c.h(x + 1, x + 2, y + 4, "white")
        c.h(x + 5, x + 6, y + 4, "white")
        c.s(x + 2, y + 4, "eye")
        c.s(x + 5, y + 4, "eye")
    # nose
    c.s(x + 3, y + 5, "skin_sh")
    c.s(x + 3, y + 6, "skin_sh")
    # mouth
    if mouth == "flat":
        c.h(x + 2, x + 4, y + 7, "mouth")
    elif mouth == "down":
        c.h(x + 2, x + 4, y + 7, "mouth")
        c.s(x + 3, y + 6, "skin_sh")
    elif mouth == "open":
        c.rect(x + 2, y + 6, x + 4, y + 7, "mouth")
        c.h(x + 3, x + 4, y + 7, "white")
    elif mouth == "grit":
        c.h(x + 2, x + 5, y + 7, "white")
        c.s(x + 3, y + 7, "mouth")
        c.s(x + 4, y + 8, "mouth")
    elif mouth == "smirk":
        c.h(x + 2, x + 4, y + 7, "mouth")
        c.s(x + 5, y + 6, "mouth")
    elif mouth == "wavy":
        c.s(x + 1, y + 7, "mouth")
        c.s(x + 2, y + 6, "mouth")
        c.s(x + 3, y + 7, "mouth")
        c.s(x + 4, y + 6, "mouth")
        c.s(x + 5, y + 7, "mouth")
    elif mouth == "yawn":
        c.rect(x + 2, y + 6, x + 4, y + 8, "mouth")
        c.h(x + 2, x + 3, y + 6, "white")
    # stubble shadow on the jaw
    if stubble:
        for sx in (x + 1, x + 3, x + 6):
            c.s(sx, y + 8, "hair_sh")
        c.s(x + 4, y + 9, "hair_sh")
    # messy black hair: short at the sides, spiky crown, one cowlick
    c.h(x + 1, x + 6, y - 2, "hair")
    c.h(x, x + 7, y - 1, "hair")
    c.h(x + 1, x + 4, y, "hair")             # uneven fringe
    c.s(x + 5, y, "hair_sh")
    c.s(x + 1, y - 1, "hair_hi")
    c.s(x + 4, y - 2, "hair_sh")
    c.s(x, y - 2, "hair")
    c.s(x + 7, y - 2, "hair_sh")
    c.s(x + 1, y + 1, "hair")                # short sideburns
    c.s(x + 7, y + 1, "hair_sh")
    if messy:
        c.s(x + 2, y - 3, "hair")            # spikes
        c.s(x + 4, y - 3, "hair")
        c.s(x + 6, y - 3, "hair_sh")
        c.s(x + 5, y - 4, "hair")            # the cowlick
        c.s(x + 6, y - 5, "hair")
        c.s(x + 6, y - 4, "hair_sh")
        c.s(x - 1, y - 1, "hair")
        c.s(x + 8, y - 1, "hair_sh")
    if sweat:
        c.s(x + 8, y + 2, "white")
        c.s(x + 8, y + 3, "cyan")
    return c


def head_back(c, x=28, y=9, turn=0, messy=True):
    """Back of the skull: hair mass, ears, neck; no face."""
    x += turn
    c.rect(x + 2, y + 9, x + 5, y + 10, "skin_sh")
    c.rect(x, y, x + 7, y + 7, "hair")
    c.h(x + 1, x + 6, y - 1, "hair")
    c.h(x + 1, x + 6, y - 2, "hair")
    c.h(x + 2, x + 5, y - 3, "hair")
    c.h(x, x + 7, y + 2, "hair_sh")          # nape shadow
    c.v(x + 7, y + 1, y + 6, "hair_sh")
    c.s(x + 1, y - 2, "hair_hi")
    c.s(x + 4, y - 3, "hair_sh")
    c.s(x + 1, y + 4, "hair_hi")
    c.s(x - 1, y + 3, "skin_sh")             # ears
    c.s(x - 1, y + 4, "skin_dk")
    c.s(x + 8, y + 3, "skin_sh")
    c.s(x + 8, y + 4, "skin_dk")
    c.h(x + 1, x + 6, y + 8, "hair_sh")      # hair over the collar
    if messy:
        c.s(x + 5, y - 4, "hair")
        c.s(x + 6, y - 5, "hair")
        c.s(x + 2, y - 4, "hair")
        c.s(x - 1, y + 1, "hair")
        c.s(x + 8, y + 1, "hair_sh")
    return c


# --------------------------------------------------------------------------
# FRONT / BACK torso and limbs
# --------------------------------------------------------------------------
def torso_front(c, top=SHOULDER_Y, dy=0, lean=0, logo=True, hood=True,
                straps="both"):
    x0, x1 = 24 + lean, 39 + lean
    c.h(x0 + 2, x1 - 2, top, "hoodie_hi")               # sloped shoulders
    c.rect(x0, top + 1, x1, top + 5, "hoodie")          # chest
    c.rect(x0 + 1, top + 6, x1 - 1, HIP_Y - 3 + dy, "hoodie")
    c.h(x0 + 2, x1 - 2, HIP_Y - 2 + dy, "hoodie_dk")    # ribbed hem
    c.v(x0, top + 1, HIP_Y - 3 + dy, "hoodie_hi")       # lit left edge
    c.v(x1, top + 1, HIP_Y - 3 + dy, "hoodie_sh")       # shaded right edge
    c.s(x0 + 3, top + 2, "hoodie_hi")
    # fabric folds at the elbows and waist
    c.h(x0 + 2, x0 + 5, top + 7, "hoodie_sh")
    c.s(x0 + 6, top + 8, "hoodie_sh")
    c.h(x1 - 6, x1 - 2, top + 9, "hoodie_dk")
    c.s(x1 - 4, top + 10, "hoodie_sh")
    # zip line and uneven drawstrings
    c.v(31 + lean, top + 1, top + 10, "hoodie_sh")
    c.v(30 + lean, top + 2, top + 6, "white")
    c.v(33 + lean, top + 2, top + 4, "white")
    c.s(30 + lean, top + 7, "metal")
    # faded white university logo on the chest
    if logo:
        c.h(x0 + 4, x0 + 7, top + 4, "white")
        c.h(x0 + 5, x0 + 6, top + 5, "white")
        c.s(x0 + 4, top + 5, "metal")
        c.s(x0 + 7, top + 5, "metal")
    # kangaroo pocket
    c.h(x0 + 4, x1 - 4, HIP_Y - 6 + dy, "hoodie_sh")
    c.v(x0 + 4, HIP_Y - 5 + dy, HIP_Y - 4 + dy, "hoodie_sh")
    c.v(x1 - 4, HIP_Y - 5 + dy, HIP_Y - 4 + dy, "hoodie_sh")
    if hood:
        c.h(x0 + 3, x1 - 3, top - 1, "hoodie_sh")       # hood roll behind neck
        c.h(x0 + 4, x1 - 4, top - 2, "hoodie_dk")
    # backpack straps over both shoulders, one hanging loose
    if straps in ("both", "loose"):
        c.v(x0 + 2, top, HIP_Y - 5 + dy, "bag")
        c.v(x0 + 3, top, HIP_Y - 5 + dy, "bag_sh")
        c.v(x1 - 2, top, HIP_Y - 5 + dy, "bag")
        if straps == "loose":
            c.v(x1 + 1, top + 2, HIP_Y + 1 + dy, "bag_sh")
            c.s(x1 + 1, HIP_Y + 2 + dy, "metal")
    return c


def torso_back(c, top=SHOULDER_Y, dy=0, lean=0):
    x0, x1 = 24 + lean, 39 + lean
    c.h(x0 + 2, x1 - 2, top, "hoodie_hi")
    c.rect(x0, top + 1, x1, HIP_Y - 3 + dy, "hoodie")
    c.h(x0 + 2, x1 - 2, HIP_Y - 2 + dy, "hoodie_dk")
    c.v(x0, top + 1, HIP_Y - 3 + dy, "hoodie_hi")
    c.v(x1, top + 1, HIP_Y - 3 + dy, "hoodie_sh")
    # hood bunched at the neck and the seam down the middle
    c.h(x0 + 3, x1 - 3, top - 2, "hoodie_dk")
    c.h(x0 + 2, x1 - 2, top - 1, "hoodie_sh")
    c.h(x0 + 3, x1 - 3, top, "hoodie_sh")
    c.v(31 + lean, top + 2, HIP_Y - 4 + dy, "hoodie_sh")
    c.h(x0 + 4, x1 - 4, top + 8, "hoodie_sh")           # back folds
    c.s(x0 + 3, top + 9, "hoodie_dk")
    c.s(x1 - 3, top + 6, "hoodie_dk")
    return c


def pelvis_front(c, lean=0, dy=0):
    """Hip block so the legs grow out of the body, not out of a gap."""
    x0, x1 = 26 + lean, 37 + lean
    c.rect(x0, HIP_Y - 2 + dy, x1, HIP_Y + 1 + dy, "jeans")
    c.h(x0, x1, HIP_Y - 2 + dy, "jeans_sh")           # waistband
    c.v(x0, HIP_Y - 2 + dy, HIP_Y + 1 + dy, "jeans_hi")
    c.v(x1, HIP_Y - 2 + dy, HIP_Y + 1 + dy, "jeans_sh")
    c.s(31 + lean, HIP_Y, "jeans_sh")
    return c


def leg_front(c, hip, knee, ankle, back=False):
    base = "jeans_sh" if back else "jeans"
    hi = "jeans" if back else "jeans_hi"
    limb(c, hip, knee, 5, base, "jeans_sh", hi)
    limb(c, knee, ankle, 4, base, "jeans_sh", hi)
    c.s(knee[0] - 1, knee[1], "jeans_sh")               # knee crease
    c.s(knee[0] + 1, knee[1] + 1, "jeans_sh")
    c.h(ankle[0] - 2, ankle[0] + 1, ankle[1] - 1, "jeans_sh")  # cuff
    return c


def leg_back(c, hip, knee, ankle):
    limb(c, hip, knee, 6, "jeans_sh", "jeans_sh", "jeans")
    limb(c, knee, ankle, 5, "jeans_sh", "jeans_sh", "jeans")
    c.h(ankle[0] - 2, ankle[0] + 1, ankle[1] - 1, "jeans_sh")
    return c


# --------------------------------------------------------------------------
# backpacks and headphones
# --------------------------------------------------------------------------
def pack_back(c, cx=31, top=17, bottom=34, dy=0, sag=1, dim_=False):
    """The overstuffed olive pack, shell-like from behind."""
    t = top + dy
    b = bottom + dy
    c.rect(cx - 8, t, cx + 8, b, "bag")
    c.h(cx - 8, cx + 8, t, "bag_hi")
    c.h(cx - 8, cx + 8, t + 1, "bag")
    c.v(cx - 8, t, b, "bag_sh")
    c.v(cx + 8, t, b, "bag_sh")
    # sagging, bulging bottom
    c.rect(cx - 7, b + 1, cx + 7, b + 1 + sag, "bag")
    c.h(cx - 7, cx + 7, b + 1 + sag, "bag_sh")
    c.h(cx - 6, cx + 6, b, "bag_sh")                    # bottom fold
    # top pocket, seams and compression straps
    c.rect(cx - 5, t + 3, cx + 5, t + 8, "bag")
    c.h(cx - 5, cx + 5, t + 3, "bag_hi")
    c.v(cx - 5, t + 3, t + 8, "bag_sh")
    c.h(cx - 8, cx - 5, t + 10, "bag_sh")
    c.h(cx + 5, cx + 8, t + 10, "bag_sh")
    c.s(cx - 2, t + 5, "bag_hi")
    c.s(cx + 3, t + 12, "bag_sh")
    # shoulder straps, one still hooked, one loose
    c.v(cx - 6, t - 2, t + 2, "bag_sh")
    c.v(cx + 6, t - 2, t + 2, "bag_sh")
    c.v(cx + 9, t + 6, b + 2, "bag_sh")
    # keychain and pin
    c.s(cx - 9, b, "metal")
    c.s(cx - 9, b + 1, "metal")
    c.s(cx - 10, b + 2, "gold")
    c.s(cx + 4, t + 2, "cyan")
    c.s(cx + 5, t + 9, "pink")
    return c


def pack_front_straps(c, top=SHOULDER_Y, dy=0):
    c.v(26, top, HIP_Y - 5 + dy, "bag")
    c.v(37, top, HIP_Y - 5 + dy, "bag_sh")
    c.s(26, top - 1, "bag_hi")
    return c


def pack_side(c, top=17, bottom=32, dy=0, sag=1):
    """Profile of the pack sticking out behind the back."""
    t, b = top + dy, bottom + dy
    c.rect(20, t + 1, 26, b, "bag")
    c.h(21, 25, t, "bag")
    c.h(20, 26, t + 1, "bag_hi")
    c.v(20, t + 1, b, "bag_sh")
    c.h(21, 25, b + 1 + sag, "bag")                     # sagging bottom
    c.h(20, 25, b + 1 + sag, "bag_sh")
    c.h(22, 26, b, "bag_sh")
    c.v(24, t + 4, b - 4, "bag_sh")                     # side seam
    c.s(22, t + 3, "bag_hi")
    c.s(26, t + 5, "bag_sh")
    c.h(25, 28, t + 2, "bag_sh")                        # strap to the shoulder
    c.s(20, b + 2, "metal")                             # keychain
    c.s(19, b + 3, "gold")
    return c


def headphones_front(c, x=28, y=9, turn=0, led="cyan"):
    x += turn
    band = "hp_hi"
    c.h(x + 1, x + 6, y - 4, band)                      # headband over the hair
    c.v(x, y - 3, y - 1, band)
    c.v(x + 7, y - 3, y - 1, band)
    c.s(x - 1, y - 1, band)
    c.s(x + 8, y - 1, band)
    ring = "hp_sh" if led == "off" else led
    for cx in (x - 4, x + 8):                           # giant ear cups
        c.rect(cx, y + 3, cx + 3, y + 8, "hp")
        c.h(cx + 1, cx + 2, y + 2, "hp_hi")
        c.h(cx, cx + 3, y + 9, "hp_sh")
        c.v(cx, y + 4, y + 7, "hp_sh")
        c.s(cx + 3, y + 4, "hp_hi")
        c.h(cx + 1, cx + 2, y + 4, ring)                # glowing LED ring
        c.h(cx + 1, cx + 2, y + 7, ring)
        c.v(cx + 1, y + 4, y + 7, ring)
        c.v(cx + 2, y + 4, y + 7, ring)
        c.s(cx + 1, y + 5, "hp")
        c.s(cx + 2, y + 6, "hp")
        if led != "off":
            c.s(cx + 2, y + 4, "white")
    return c


def headphones_back(c, x=28, y=9, turn=0, led="cyan"):
    x += turn
    c.h(x + 1, x + 6, y - 4, "hp_hi")
    c.v(x, y - 3, y - 1, "hp_hi")
    c.v(x + 7, y - 3, y - 1, "hp_hi")
    ring = "hp_sh" if led == "off" else led
    for cx in (x - 4, x + 8):
        c.rect(cx, y + 3, cx + 3, y + 8, "hp")
        c.h(cx + 1, cx + 2, y + 2, "hp_hi")
        c.h(cx, cx + 3, y + 9, "hp_sh")
        c.h(cx + 1, cx + 2, y + 4, ring)
        c.h(cx + 1, cx + 2, y + 7, ring)
        c.v(cx + 1, y + 4, y + 7, ring)
        c.v(cx + 2, y + 4, y + 7, ring)
        c.s(cx + 1, y + 5, "hp")
        c.s(cx + 2, y + 5, "hp_hi")
    return c


def headphones_side(c, x=29, y=7, led="cyan", turned=0):
    """Giant cup over the ear, band arcing over the crown."""
    c.h(x + 1, x + 6, y - 4, "hp_hi")
    c.v(x, y - 3, y - 1, "hp_hi")
    c.v(x + 7, y - 3, y - 1, "hp_hi")
    c.s(x - 1, y - 1, "hp_hi")
    c.rect(x - 2, y + 2, x + 1, y + 7, "hp")
    c.h(x - 1, x, y + 1, "hp_hi")
    c.h(x - 2, x + 1, y + 8, "hp_sh")
    ring = "hp_sh" if led == "off" else led
    c.h(x - 1, x, y + 3, ring)
    c.h(x - 1, x, y + 6, ring)
    c.v(x - 1, y + 3, y + 6, ring)
    c.v(x, y + 3, y + 6, ring)
    c.s(x - 1, y + 4, "hp")
    c.s(x, y + 5, "hp")
    if led != "off":
        c.s(x, y + 3, "white")
    return c


# --------------------------------------------------------------------------
# figure builders
# --------------------------------------------------------------------------
STAND_LEGS = (((28, HIP_Y), (27, 47), (28, ANKLE_Y)),
              ((35, HIP_Y), (36, 47), (35, ANKLE_Y)))
STAND_ARMS = (((24, 21), (21, 28), (21, 36)), ((39, 21), (42, 28), (42, 36)))


def front_figure(c=None, *, dy=0, lean=0, head_dy=0, head_turn=0,
                 legs=None, arms=None, eyes="tired", mouth="flat", brow=0,
                 look=0, sweat=False, headphones=True, hands_ear=False,
                 hands_mouth=False, pack="back", pack_dy=0, logo=True,
                 cable=False, effect=None, view="front", led="cyan",
                 straps="both", head_eyes_stubble=True):
    c = canvas() if c is None else c
    left, right = legs if legs is not None else STAND_LEGS
    near_arm, far_arm = arms if arms is not None else STAND_ARMS
    lean = lean + (1 if view == "f34" else 0)
    turn = head_turn + (2 if view == "f34" else 0)

    leg_front(c, *left, back=True)
    sneaker_front(c, left[2][0], back=True, lift=ANKLE_Y - left[2][1])
    if far_arm is not None:
        arm(c, *far_arm, back=True)
    torso_front(c, dy=dy, lean=lean, logo=logo,
                straps=straps if pack == "back" else "none")
    pelvis_front(c, lean=lean, dy=dy)
    leg_front(c, *right)
    sneaker_front(c, right[2][0], lift=ANKLE_Y - right[2][1])
    if near_arm is not None:
        arm(c, *near_arm)
    if pack == "front":                                  # hugged to the chest
        pack_back(c, cx=31 + lean, top=21 + dy, bottom=33 + dy, sag=1)
    if pack == "lap":
        pack_back(c, cx=31 + lean, top=HIP_Y - 2 + dy, bottom=HIP_Y + 5 + dy)
    head_front(c, x=28, y=9 + dy + head_dy, turn=turn, eyes=eyes, mouth=mouth,
               brow=brow, look=look, sweat=sweat, stubble=head_eyes_stubble)
    if headphones:
        headphones_front(c, y=9 + dy + head_dy, turn=turn, led=led)
    if hands_ear:
        c.rect(24 + turn, 10 + dy + head_dy, 26 + turn, 14 + dy + head_dy,
               "skin")
        c.rect(37 + turn, 10 + dy + head_dy, 39 + turn, 14 + dy + head_dy,
               "skin_sh")
    if hands_mouth:
        c.rect(29 + turn, 16 + dy + head_dy, 32 + turn, 18 + dy + head_dy,
               "skin")
    if pack == "over_head":
        pack_back(c, cx=31, top=5 + dy + head_dy - 12, bottom=6 + dy + head_dy,
                  sag=0)
    if cable:
        c.rect(33, HIP_Y - 6 + dy, 35, HIP_Y - 4 + dy, "dark")
        c.v(34, HIP_Y - 3 + dy, HIP_Y + 2 + dy, "cord")
        c.s(34, HIP_Y + 3 + dy, "white")
    if effect:
        effect(c)
    return c


def back_figure(c=None, *, dy=0, lean=0, head_dy=0, legs=None, arms=None,
                pack="back", pack_dy=0, effect=None, view="back", led="cyan",
                headphones=True, cable=False):
    c = canvas() if c is None else c
    left, right = legs if legs is not None else STAND_LEGS
    near_arm, far_arm = arms if arms is not None else STAND_ARMS
    lean = lean + (1 if view == "b34" else 0)
    turn = 2 if view == "b34" else 0

    leg_back(c, *left)
    sneaker_front(c, left[2][0], back=True, lift=ANKLE_Y - left[2][1])
    if far_arm is not None:
        arm(c, *far_arm, back=True)
    torso_back(c, dy=dy, lean=lean)
    pelvis_front(c, lean=lean, dy=dy)
    leg_back(c, *right)
    sneaker_front(c, right[2][0], back=True, lift=ANKLE_Y - right[2][1])
    if near_arm is not None:
        arm(c, *near_arm, back=True)
    if pack == "back":
        pack_back(c, cx=31 + lean, dy=dy + pack_dy)
    elif pack == "over_head":
        pack_back(c, cx=31, top=7 + dy + head_dy - 12,
                  bottom=8 + dy + head_dy, sag=0)
    head_back(c, y=9 + dy + head_dy, turn=turn)
    if headphones:
        headphones_back(c, y=9 + dy + head_dy, turn=turn, led=led)
    if cable:
        c.v(35, HIP_Y - 2 + dy, HIP_Y + 3 + dy, "cord")
    if effect:
        effect(c)
    return c


def side_figure(c=None, *, dy=0, hip=34, near=(38, 61, 1), far=(28, 61, 2),
                arm_pose=((35, 21), (38, 27), (38, 34)), eyes="tired",
                mouth="flat", head_dy=0, pack="back", headphones=True,
                logo=True, cable=False, effect=None, hand_floor=False,
                lean=0, led="cyan"):
    c = canvas() if c is None else c
    hy = hip + dy
    H.leg_side(c, 31, hy, far[0], far[1], back=True, bend=far[2])
    sneaker_side(c, far[0], far[1], back=True)
    if pack == "back":
        pack_side(c, dy=dy)
    H.pelvis(c, y=hip + dy - 1)
    H.torso_side(c, y=17 + dy)
    if logo:
        c.h(35, 36, 22 + dy, "white")                    # faded chest logo
        c.s(36, 23 + dy, "metal")
    c.v(33, 21 + dy, 23 + dy, "white")                   # drawstring
    c.s(33, 24 + dy, "metal")
    H.leg_side(c, 33, hy, near[0], near[1], bend=near[2])
    sneaker_side(c, near[0], near[1])
    if hand_floor:
        arm(c, (35, 21 + dy), (40, 30 + dy), (38, 47 + dy))
    else:
        arm(c, *((arm_pose[0][0], arm_pose[0][1] + dy),
                 (arm_pose[1][0], arm_pose[1][1] + dy),
                 (arm_pose[2][0], arm_pose[2][1] + dy)))
    H.neck_side(c, 30, 14 + dy)
    H.head_side(c, H.SIDE_HEAD_X, H.SIDE_HEAD_Y + dy + head_dy,
                eyes=eyes, mouth=mouth)
    if headphones:
        headphones_side(c, x=H.SIDE_HEAD_X, y=H.SIDE_HEAD_Y + dy + head_dy,
                        led=led)
    if cable:
        c.rect(33, 29 + dy, 35, 31 + dy, "dark")
        c.v(34, 32 + dy, 37 + dy, "cord")
        c.s(34, 38 + dy, "white")
    if effect:
        effect(c)
    return c


# --------------------------------------------------------------------------
# effects
# --------------------------------------------------------------------------
def fx_sweat(c, x=39, y=11):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")
    c.s(x, y + 2, "cyan")


def fx_steam(c, x=25, y=10, n=2):
    c.s(x, y, "white")
    c.s(x + 1, y + 1, "white")
    if n > 1:
        c.s(x - 1, y + 1, "white")
        c.s(x + 1, y - 1, "white")
        c.s(x, y + 2, "white")
    if n > 2:
        c.s(x + 2, y, "white")
        c.s(x, y - 2, "white")


def fx_star(c, x, y, col="gold"):
    c.s(x + 1, y, col)
    c.s(x, y + 1, col)
    c.s(x + 1, y + 1, "white")
    c.s(x + 2, y + 1, col)
    c.s(x + 1, y + 2, col)


def fx_sparkle(c, x, y, col="white"):
    c.s(x, y, col)
    c.s(x - 1, y, col)
    c.s(x + 1, y, col)
    c.s(x, y - 1, col)
    c.s(x, y + 1, col)


def fx_heart(c, x, y, col="pink"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.h(x, x + 2, y + 1, col)
    c.s(x + 1, y + 2, col)


def fx_motion(c, x, y, n=2, col="white"):
    for i in range(n):
        c.h(x + i * 2, x + i * 2 + 1, y + i, col)


def fx_confetti(c, pts):
    for (x, y, col) in pts:
        c.s(x, y, col)


def fx_warn(c, x, y, col="led_red"):
    c.s(x, y, col)
    c.s(x, y + 1, col)
    c.s(x, y + 3, col)


def fx_angry(c, x, y, col="led_red"):
    c.s(x, y + 1, col)
    c.s(x + 1, y, col)
    c.s(x + 1, y + 2, col)
    c.s(x + 2, y + 1, col)


def fx_z(c, x, y, col="white"):
    c.h(x, x + 3, y, col)
    c.s(x + 2, y + 1, col)
    c.s(x + 1, y + 2, col)
    c.h(x, x + 3, y + 3, col)


def fx_drool(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")


# --------------------------------------------------------------------------
# rows — standing
# --------------------------------------------------------------------------
def row_idle_front():
    out = []
    for i in range(6):
        dy = (0, 1, 1, 0, 0, -1)[i]
        sw = (0, 1, 1, 0, -1, -1)[i]
        legs = (((28, HIP_Y), (27, 47), (28 + sw, ANKLE_Y)),
                ((35, HIP_Y), (36, 47), (35 - sw, ANKLE_Y)))
        arms = (((24, 21 + dy), (21, 28 + dy), (21, 36 + dy)),
                ((39, 21 + dy), (42, 28 + dy), (42, 36 + dy)))
        if i == 2:                                    # rubs the eye
            arms = (arms[0], ((39, 21 + dy), (37, 26 + dy), (38, 19 + dy)))
        if i == 4:                                    # hitches the strap
            arms = (((24, 21 + dy), (26, 27 + dy), (27, 21 + dy)), arms[1])
        out.append(front_figure(
            dy=dy, legs=legs, arms=arms, eyes="sleepy" if i == 4 else "tired",
            mouth="flat", straps="loose" if i >= 3 else "both"))
    return out


def row_idle_back():
    out = []
    for i in range(6):
        dy = (0, 1, 1, 0, 0, -1)[i]
        sw = (0, 1, 0, -1, 0, 1)[i]
        legs = (((28, HIP_Y), (27, 47), (28, ANKLE_Y)),
                ((35, HIP_Y), (36, 47), (35, ANKLE_Y)))
        arms = (((24, 21 + dy), (21, 28 + dy), (21 + sw, 36 + dy)),
                ((39, 21 + dy), (42, 28 + dy), (42 + sw, 36 + dy)))
        if i in (2, 3):                               # scratches the head
            arms = (arms[0], ((39, 21 + dy), (40, 20 + dy), (36, 10 + dy)))
        out.append(back_figure(dy=dy, legs=legs, arms=arms,
                               effect=lambda c, i=i: (
                                   fx_motion(c, 40, 17 + i, 2, "white")
                                   if i in (2, 3) else None)))
    return out


def row_idle_side():
    out = []
    for i in range(6):
        dy = (0, 1, 1, 0, 0, -1)[i]
        led = "cyan"
        if i in (1, 3):
            led = "white"
        mouth = "open" if i in (2, 3) else "flat"
        eyes = "closed" if i in (2, 3) else "tired"
        out.append(side_figure(
            dy=dy, eyes=eyes, mouth=mouth, led=led, cable=True,
            effect=(lambda c: fx_motion(c, 46, 12, 2, "white"))
            if i == 4 else None))
    return out


def row_idle_tense():
    out = []
    for i in range(6):
        dy = (0, 0, 1, 1, 0, 0)[i]
        legs = (((28, HIP_Y), (27, 47), (28, ANKLE_Y)),
                ((35, HIP_Y), (36, 47), (35, ANKLE_Y)))
        arms = (((24, 21 + dy), (26, 28 + dy), (27, 33 + dy)),
                ((39, 21 + dy), (37, 28 + dy), (36, 33 + dy)))
        out.append(front_figure(
            dy=dy, legs=legs, arms=arms, eyes="tired", brow=1,
            mouth="grit", straps="both",
            effect=(lambda c: fx_sweat(c, 40, 10)) if i >= 3 else
            (lambda c: c.s(27, 19, "hoodie_dk"))))
    return out


def row_idle_panic():
    out = []
    for i in range(6):
        dy = (1, 0, 1, 0, 1, 0)[i]
        tremble = (0, 1, -1, 1, -1, 0)[i]
        legs = (((28, HIP_Y), (26, 48), (27, ANKLE_Y)),
                ((35, HIP_Y), (37, 48), (36, ANKLE_Y)))
        arms = (((24, 21 + dy), (22 + tremble, 27 + dy),
                 (21 + tremble, 34 + dy)),
                ((39, 21 + dy), (41 - tremble, 27 + dy),
                 (42 - tremble, 34 + dy)))
        out.append(front_figure(
            dy=dy, legs=legs, arms=arms, eyes="bloodshot", mouth="wavy",
            brow=1, sweat=True,
            effect=lambda c, i=i: (fx_steam(c, 22, 8, 3),
                                   fx_steam(c, 39, 8, 3),
                                   fx_sweat(c, 41, 12),
                                   c.s(27, 4, "hair"), c.s(29, 3, "hair"),
                                   c.s(33, 3, "hair"), c.s(36, 4, "hair"))))
    return out


# --------------------------------------------------------------------------
# rows — walks
# --------------------------------------------------------------------------
STEP = (3, 2, 0, -2, -3, -2, 0, 2)
LIFT = (0, 0, 0, 0, 2, 5, 6, 3)
BODY = (0, 1, 1, 0, 0, 1, 1, 0)
SWING = (-5, -3, 0, 3, 5, 3, 0, -3)


def walk_legs(i):
    j = (i + 4) % 8
    li, lj = LIFT[i], LIFT[j]
    return (((28, HIP_Y), (27 + STEP[i] // 2, 47 - li // 2),
             (28 + STEP[i], ANKLE_Y - li)),
            ((35, HIP_Y), (36 + STEP[j] // 2, 47 - lj // 2),
             (35 + STEP[j], ANKLE_Y - lj)))


def walk_arms(i, dy=0, back=False):
    a, b = SWING[i], SWING[(i + 4) % 8]
    if back:
        a, b = b, a
    return (((24, 21 + dy), (22 + a // 2, 28 + dy), (21 + a, 35 + dy)),
            ((39, 21 + dy), (41 + b // 2, 28 + dy), (42 + b, 35 + dy)))


def walk_rows(view="front", count=8):
    out = []
    back = view in ("back", "b34")
    for i in range(count):
        dy = BODY[i]
        eyes = "sleepy" if i in (2, 5) else "tired"
        kw = dict(dy=dy, legs=walk_legs(i), arms=walk_arms(i, dy, back))
        if back:
            out.append(back_figure(view=view, **kw))
        else:
            out.append(front_figure(view=view, eyes=eyes, mouth="flat", **kw))
    return out


def row_walk_front():
    return walk_rows("front")


def row_walk_back():
    return walk_rows("back")


def row_walk_side():
    out = []
    for i in range(8):
        j = (i + 4) % 8
        near = (38 + STEP[i], 61 - (LIFT[i] * 3) // 2, 1 + LIFT[i] // 3)
        far = (30 + STEP[j], 61 - (LIFT[j] * 3) // 2, 1 + LIFT[j] // 3)
        out.append(side_figure(
            dy=BODY[i], near=near, far=far,
            arm_pose=((35, 21 + BODY[i]),
                      (38 + SWING[i] // 2, 27 + BODY[i]),
                      (38 + SWING[i], 34 + BODY[i])),
            eyes="tired", mouth="flat", cable=True))
    return out


def row_walk_front34():
    return walk_rows("f34")


def row_walk_back34():
    return walk_rows("b34")


# --------------------------------------------------------------------------
# rows — dash, hurt, props, victory, meltdown
# --------------------------------------------------------------------------
def row_dash_squeeze_front():
    out = []
    for i in range(6):
        dy = (0, 0, 1, 1, 0, 0)[i]
        arms = (((24, 21 + dy), (29, 25 + dy), (31, 29 + dy)),
                ((39, 21 + dy), (34, 25 + dy), (32, 29 + dy)))
        legs = (((28, HIP_Y), (28, 47), (31, ANKLE_Y)),
                ((35, HIP_Y), (35, 47), (32, ANKLE_Y)))
        out.append(front_figure(
            dy=dy, legs=legs, arms=arms, eyes="squeeze" if i < 4 else "tired",
            mouth="grit" if i < 4 else "open",
            effect=lambda c, i=i: (fx_motion(c, 20, 26 + i, 2, "white"),
                                   c.h(19, 23, 43, "white") if i >= 2 else None,
                                   fx_sweat(c, 40, 12) if i == 3 else None)))
    return out


def row_dash_squeeze_back():
    out = []
    for i in range(6):
        dy = (0, 0, 1, 1, 0, 0)[i]
        arms = (((24, 21 + dy), (29, 25 + dy), (31, 29 + dy)),
                ((39, 21 + dy), (34, 25 + dy), (32, 29 + dy)))
        legs = (((28, HIP_Y), (28, 47), (31, ANKLE_Y)),
                ((35, HIP_Y), (35, 47), (32, ANKLE_Y)))
        out.append(back_figure(
            dy=dy, legs=legs, arms=arms,
            effect=lambda c, i=i: fx_motion(c, 20, 26 + i, 2, "white")))
    return out


def row_dash_squeeze_side():
    out = []
    for i in range(6):
        dy = (0, 0, 1, 1, 0, 0)[i]
        out.append(side_figure(
            dy=dy, near=(38, 61, 1), far=(31, 61, 2),
            arm_pose=((35, 21 + dy), (39, 25 + dy), (34, 30 + dy)),
            eyes="squeeze" if i < 4 else "tired",
            mouth="grit" if i < 4 else "open", cable=True,
            effect=lambda c, i=i: (
                fx_motion(c, 18, 30 + i, 2, "white"),
                fx_motion(c, 20, 41, 2, "white") if i >= 3 else None)))
    return out


def row_hurt():
    out = []
    for i in range(4):
        lean = (0, -1, -1, 0)[i]
        out.append(front_figure(
            dy=1, lean=lean, eyes="squeeze", mouth="open",
            arms=(((24, 22), (28, 20), (30, 15)),
                  ((39, 22), (35, 20), (33, 15))),
            effect=lambda c, i=i: (
                fx_angry(c, 38, 8),
                fx_star(c, 20, 6), fx_star(c, 42, 10),
                fx_motion(c, 18, 24, 2, "white") if i >= 2 else None)))
    return out


def row_headphones_failing():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 1, 0, 0)[i]
        led = ("led_red", "off", "led_red", "off", "led_red", "cyan")[i]
        arms = (((24, 21 + dy), (22, 26 + dy), (23, 20 + dy)),
                ((39, 21 + dy), (43, 25 + dy), (41, 18 + dy)))
        out.append(front_figure(
            dy=dy, arms=arms, eyes="squeeze", mouth="grit", led=led,
            hands_ear=True,
            effect=lambda c, i=i: (
                fx_warn(c, 18, 10, "led_red"),
                fx_warn(c, 44, 10, "led_red"),
                fx_sweat(c, 41, 13) if i >= 3 else None)))
    return out


def row_eat_chocolate():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 0, 1, 0)[i]
        hand = ((32, 30 + dy), (31, 28 + dy), (31, 26 + dy),
                (31, 25 + dy), (31, 25 + dy), (31, 26 + dy))[i]
        arms = (((24, 21 + dy), (22, 28 + dy), (22, 36 + dy)),
                ((39, 21 + dy), (38, 27 + dy), hand))
        cv = front_figure(dy=dy, arms=arms, eyes="tired",
                          mouth="open" if i >= 3 else "smirk")
        # gold-wrapped bar in the hand, bitten from frame 3 on
        bx, by = hand[0] - 1, hand[1] - 1
        cv.rect(bx, by, bx + 3, by + 2, "gold")
        cv.h(bx, bx + 3, by, "white")
        if i >= 3:
            cv.s(bx + 1, by, "pink")
            cv.s(bx + 1, by + 2, "metal")
        if i >= 3:
            fx_sparkle(cv, 40, 18)
        if i >= 4:
            fx_heart(cv, 42, 14)
        out.append(cv)
    return out


def row_use_powerbank():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 0, 1, 0)[i]
        arms = (((24, 21 + dy), (22, 28 + dy), (22, 36 + dy)),
                ((39, 21 + dy), (41, 26 + dy), (42, 31 + dy)))
        cv = front_figure(dy=dy, arms=arms,
                          eyes="sleepy" if i > 3 else "tired",
                          mouth="smirk" if i > 3 else "flat")
        # yellow powerbank in the near hand, cable up to the headphone cup
        cv.rect(40, 31 + dy, 44, 34 + dy, "gold")
        cv.h(40, 44, 31 + dy, "white")
        cv.s(41, 33 + dy, "metal")
        cv.v(42, 20 + dy, 30 + dy, "cord")
        # charge bar above the shoulder: one segment per frame
        for k in range(i + 1):
            cv.h(44, 46, 26 - k * 2, "green")
        out.append(cv)
    return out


def row_victory_exit_front():
    out = []
    for i in range(8):
        jump = (0, 2, 5, 7, 7, 5, 2, 0)[i]
        arms = (((24, 21 - jump), (19, 16 - jump), (17, 9 - jump)),
                ((39, 21 - jump), (44, 16 - jump), (46, 9 - jump)))
        legs = (((28, HIP_Y - jump), (27, 46 - jump),
                 (27, ANKLE_Y - jump - (1 if i in (3, 4) else 0))),
                ((35, HIP_Y - jump), (36, 46 - jump),
                 (36, ANKLE_Y - jump - (1 if i in (3, 4) else 0))))
        out.append(front_figure(
            dy=-jump, legs=legs, arms=arms, eyes="closed" if i in (3, 4)
            else "wide", mouth="open",
            effect=lambda c, i=i: (
                fx_confetti(c, [(14, 6, "cyan"), (48, 8, "pink"),
                                (20, 2, "gold"), (45, 3, "white"),
                                (10, 16, "green"), (52, 18, "gold")]),
                fx_star(c, 18, 4) if i % 2 else None,
                fx_heart(c, 46, 12) if i % 3 == 0 else None)))
    return out


def row_victory_exit_back():
    out = []
    for i in range(8):
        jump = (0, 2, 5, 7, 7, 5, 2, 0)[i]
        arms = (((24, 21 - jump), (19, 16 - jump), (17, 9 - jump)),
                ((39, 21 - jump), (44, 16 - jump), (46, 9 - jump)))
        legs = (((28, HIP_Y - jump), (27, 46 - jump),
                 (27, ANKLE_Y - jump)),
                ((35, HIP_Y - jump), (36, 46 - jump),
                 (36, ANKLE_Y - jump)))
        out.append(back_figure(
            dy=-jump, legs=legs, arms=arms,
            effect=lambda c, i=i: fx_confetti(
                c, [(14, 6, "cyan"), (48, 8, "pink"), (20, 2, "gold"),
                    (45, 3, "white"), (10, 16, "green"), (52, 18, "gold")])))
    return out


def row_meltdown_lose():
    out = []
    for i in range(8):
        dy = (0, 0, 2, 4, 7, 10, 12, 12)[i]
        legs = (((28, HIP_Y + dy), (27, 47 + dy // 2),
                 (28, ANKLE_Y)),
                ((35, HIP_Y + dy), (36, 47 + dy // 2), (35, ANKLE_Y)))
        if i >= 5:                                    # knees buckle
            legs = (((27, HIP_Y + dy), (22, 56), (27, ANKLE_Y)),
                    ((36, HIP_Y + dy), (41, 56), (36, ANKLE_Y)))
        arms = (((24, 21 + dy), (21, 28 + dy), (21, 36 + dy)),
                ((39, 21 + dy), (42, 28 + dy), (42, 36 + dy)))
        if i >= 5:
            arms = (((24, 25 + dy), (24, 33 + dy), (26, 40 + dy)),
                    ((39, 25 + dy), (38, 33 + dy), (36, 40 + dy)))
        out.append(front_figure(
            dy=dy, legs=legs, arms=arms,
            eyes=("tired", "blank", "blank", "blank", "blank",
                  "closed", "closed", "closed")[i],
            mouth=("flat", "flat", "open", "open", "open", "open",
                   "flat", "flat")[i],
            headphones=(i < 6), led="off" if i >= 6 else "cyan",
            effect=lambda c, i=i: (
                c.s(35, 24 - (i - 5) * 2, "white"),
                c.s(36, 23 - (i - 5) * 2, "white"),
                c.s(37, 22 - (i - 5) * 2, "white"),
                c.s(38, 21 - (i - 5) * 2, "white"),
                c.s(39, 20 - (i - 5) * 2, "white")) if i >= 5 else None,
            cable=True))
    # headphones slip to the neck in the last frames
    for idx in (6, 7):
        cv = out[idx]
        cv.rect(25, 30, 37, 32, "hp")
        cv.s(27, 30, "cyan")
    # tiny white flag in the final frame
    cv = out[-1]
    cv.v(43, 30, 40, "metal")
    cv.rect(44, 30, 49, 33, "white")
    return out


# --------------------------------------------------------------------------
# rows — crouch (backpack over the head)
# --------------------------------------------------------------------------
def crouch_front(i, dy, knee_out, hands="straps"):
    hip = HIP_Y + dy
    legs = (((28, hip), (25 - knee_out, 54), (27, ANKLE_Y)),
            ((35, hip), (38 + knee_out, 54), (36, ANKLE_Y)))
    if hands == "straps":
        arms = (((24, 21 + dy), (22, 28 + dy), (24, 33 + dy)),
                ((39, 21 + dy), (41, 28 + dy), (39, 33 + dy)))
    elif hands == "floor":
        arms = (((24, 21 + dy), (22, 34 + dy), (20, 52 + dy)),
                ((39, 21 + dy), (41, 28 + dy), (39, 33 + dy)))
    else:
        arms = (((24, 21 + dy), (20, 27 + dy), (18, 32 + dy)),
                ((39, 21 + dy), (43, 27 + dy), (45, 32 + dy)))
    return front_figure(
        dy=dy, legs=legs, arms=arms, pack="over_head", pack_dy=0,
        eyes="wide", mouth="grit", cable=True)


def row_crouch_down():
    out = []
    for i in range(6):
        dy = (0, 3, 6, 9, 11, 12)[i]
        out.append(crouch_front(i, dy, (0, 1, 2, 3, 4, 5)[i],
                                hands="straps" if i < 3 else "knees"))
    return out


def row_crouch_idle_front():
    out = []
    for i in range(6):
        dy = (12, 13, 12, 12, 11, 12)[i]
        out.append(crouch_front(
            i, dy, (5, 5, 6, 5, 5, 4)[i],
            hands="straps" if i % 2 else "knees"))
    return out


def row_crouch_idle_back():
    out = []
    for i in range(6):
        dy = (12, 13, 12, 12, 11, 12)[i]
        hip = HIP_Y + dy
        legs = (((28, hip), (25, 54), (27, ANKLE_Y)),
                ((35, hip), (38, 54), (36, ANKLE_Y)))
        arms = (((24, 21 + dy), (22, 28 + dy), (24, 32 + dy)),
                ((39, 21 + dy), (41, 28 + dy), (39, 32 + dy)))
        out.append(back_figure(
            dy=dy, legs=legs, arms=arms, pack="back", pack_dy=4))
    return out


def row_crouch_walk_front():
    out = []
    for i in range(8):
        dy = 12
        hip = HIP_Y + dy
        a, b = STEP[i], STEP[(i + 4) % 8]
        legs = (((28, hip), (25, 53), (27 + a, ANKLE_Y - LIFT[i] // 2)),
                ((35, hip), (38, 53), (36 + b, ANKLE_Y - LIFT[(i + 4) % 8] // 2)))
        arms = (((24, 21 + dy), (22, 28 + dy), (24, 32 + dy)),
                ((39, 21 + dy), (41, 28 + dy), (39, 32 + dy)))
        out.append(front_figure(
            dy=dy, legs=legs, arms=arms, pack="over_head",
            eyes="tired", mouth="flat", cable=True))
    return out


def row_crouch_walk_side():
    out = []
    for i in range(8):
        j = (i + 4) % 8
        near = (38 + STEP[i], 61 - LIFT[i], 3 + LIFT[i] // 2)
        far = (30 + STEP[j], 61 - LIFT[j], 3 + LIFT[j] // 2)
        out.append(side_figure(
            dy=10, hip=44, near=near, far=far, eyes="tired", mouth="flat",
            arm_pose=((35, 30), (30, 35), (27, 42)),
            effect=lambda c: pack_side(c, top=6, bottom=18, dy=0)))
    return out


def row_crouch_hurt():
    out = []
    for i in range(4):
        dy = 12 + (0, 1, 0, 0)[i]
        cv = crouch_front(i, dy, 5, hands="floor" if i == 1 else "straps")
        fx_sweat(cv, 41, 20)
        fx_angry(cv, 36, 16)
        out.append(cv)
    return out


def row_stand_up():
    out = []
    for i in range(6):
        dy = (12, 10, 7, 4, 1, 0)[i]
        out.append(crouch_front(i, dy, (5, 4, 3, 2, 1, 0)[i],
                                hands="knees"))
    return out


# --------------------------------------------------------------------------
# rows — sit
# --------------------------------------------------------------------------
def sit_front(i, dy=20, knee_lift=(0, 0), arm_mode="lap", drool=False):
    hip = HIP_Y + dy
    legs = (((28, hip), (25, 47 - knee_lift[0]), (28, ANKLE_Y)),
            ((35, hip), (38, 47 - knee_lift[1]), (35, ANKLE_Y)))
    if arm_mode == "lap":
        arms = (((24, 21 + dy), (27, 30 + dy), (30, 36 + dy)),
                ((39, 21 + dy), (36, 30 + dy), (33, 36 + dy)))
    elif arm_mode == "offer":
        arms = (((24, 21 + dy), (22, 27 + dy), (22, 34 + dy)),
                ((39, 21 + dy), (46, 25 + dy), (49, 26 + dy)))
    elif arm_mode == "panic":
        arms = (((24, 21 + dy), (20, 25 + dy), (24, 17 + dy)),
                ((39, 21 + dy), (43, 25 + dy), (39, 17 + dy)))
    else:
        arms = (((24, 21 + dy), (26, 28 + dy), (28, 34 + dy)),
                ((39, 21 + dy), (37, 28 + dy), (35, 34 + dy)))
    cv = front_figure(
        dy=dy, legs=legs, arms=arms, pack="lap", eyes="tired", mouth="flat",
        cable=True)
    if drool:
        fx_drool(cv, 32, 30)
    return cv


def row_sit_down():
    out = []
    for i in range(6):
        dy = (0, 5, 10, 14, 17, 20)[i]
        cv = sit_front(i, dy=dy, arm_mode="lap")
        if i < 3:
            fx_motion(cv, 42, 30, 2, "white")
        out.append(cv)
    return out


def row_sit_front_idle():
    out = []
    for i in range(6):
        dy = 20 + (0, 1, 1, 0, 0, 1)[i]
        out.append(sit_front(i, dy=dy, arm_mode="lap"))
    return out


def row_sit_side_idle():
    out = []
    for i in range(6):
        tap = (0, 1, 0, 1, 0, 0)[i]
        out.append(side_figure(
            dy=18, hip=52, near=(40, 61 - tap, 3), far=(33, 61, 3),
            arm_pose=((35, 39), (39, 43), (41, 48)),
            eyes="tired", mouth="flat", cable=True,
            effect=lambda c, i=i: (fx_motion(c, 46, 50 + (i % 2), 2,
                                             "white") if i % 2 else None)))
    return out


def row_sit_back_idle():
    out = []
    for i in range(6):
        dy = 17 + (0, 1, 0, 1, 0, 0)[i]
        hip = HIP_Y + dy
        legs = (((28, hip), (26, 56), (30, 59)),
                ((35, hip), (37, 56), (33, 59)))
        arms = (((24, 21 + dy), (22, 28 + dy), (26, 34 + dy)),
                ((39, 21 + dy), (41, 28 + dy), (37, 34 + dy)))
        out.append(back_figure(
            dy=dy, legs=legs, arms=arms, pack="back", pack_dy=2,
            effect=lambda c, i=i: (c.v(40, 22 + dy, 30 + dy, "white")
                                   if i % 2 else None)))
    return out


def row_sit_sleep():
    out = []
    for i in range(8):
        dy = 20
        nod = (0, 1, 2, 2, 1, 0, 1, 2)[i]
        cv = sit_front(i, dy=dy, arm_mode="lap")
        fx_z(cv, 43, 26 + (i % 3) * 2)
        fx_drool(cv, 33, 37 + nod)
        out.append(cv)
    return out


def row_sit_panic():
    out = []
    for i in range(6):
        dy = 20 + (0, 1, 0, 1, 0, 1)[i]
        cv = sit_front(i, dy=dy, arm_mode="panic", knee_lift=(1, 1))
        fx_sweat(cv, 42, 30)
        fx_sweat(cv, 20, 31)
        cv.s(28, 26, "hair")
        cv.s(34, 26, "hair")
        out.append(cv)
    return out


def row_sit_offer_seat():
    out = []
    for i in range(8):
        dy = (20, 17, 14, 11, 8, 5, 2, 0)[i]
        cv = sit_front(i, dy=dy,
                       arm_mode="offer" if i >= 4 else "lap")
        if i >= 4:
            fx_sparkle(cv, 50, 24)
        out.append(cv)
    return out


# --------------------------------------------------------------------------
# rows — train reactions
# --------------------------------------------------------------------------
def row_earthquake_react():
    out = []
    for i in range(6):
        sh = (0, 1, -1, 0, 1, -1)[i]
        arms = (((24, 21), (22, 15), (24, 8)),
                ((39, 21), (41, 15), (39, 8)))
        legs = (((28, HIP_Y), (26 + sh, 47), (28 + sh, ANKLE_Y)),
                ((35, HIP_Y), (37 + sh, 47), (35 + sh, ANKLE_Y)))
        out.append(front_figure(
            dy=1, lean=sh, legs=legs, arms=arms, eyes="wide", mouth="open",
            pack="back", straps="both",
            effect=lambda c, i=i: (
                c.h(26 + sh, 35 + sh, 17, "hp_hi"),
                c.h(26 + sh, 35 + sh, 18, "hp"),
                c.rect(32 + sh, 19 + i % 2, 35 + sh, 22 + i % 2, "hp"),
                c.s(33 + sh, 20 + i % 2, "cyan"),
                c.s(34 + sh, 21, "hp_hi"),
                fx_motion(c, 14, 22 + i, 2, "white"))))
    return out


def row_blackout_react():
    out = []
    for i in range(6):
        turn = (0, 1, 0, -1, 0, 0)[i]
        cv = front_figure(
            dy=0, head_turn=turn, eyes="wide", mouth="flat", led="cyan",
            arms=(((24, 21), (21, 28), (21, 36)),
                  ((39, 21), (42, 28), (42, 36))) if i < 4 else
            (((24, 21), (21, 28), (21, 36)),
             ((39, 21), (44, 30), (46, 33))),
            effect=lambda c, i=i: (
                c.rect(9, 2, 13, 3, "dark"),
                c.s(11, 3, "led_red"),
                c.s(52, 2, "led_red"),
                c.rect(45, 34, 47, 36, "white") if i >= 4 else None))
        out.append(dim(cv))
        out[-1].s(27, 12, "white")              # LEDs keep glowing
        out[-1].s(39, 12, "white")
    return out


# --------------------------------------------------------------------------
# row table
# --------------------------------------------------------------------------
ROWS = [
    ("idle_front", 6.0, row_idle_front),
    ("idle_back", 6.0, row_idle_back),
    ("idle_side", 6.0, row_idle_side),
    ("idle_tense", 5.0, row_idle_tense),
    ("idle_panic", 8.0, row_idle_panic),
    ("walk_front", 10.0, row_walk_front),
    ("walk_back", 10.0, row_walk_back),
    ("walk_side", 10.0, row_walk_side),
    ("walk_front34", 10.0, row_walk_front34),
    ("walk_back34", 10.0, row_walk_back34),
    ("dash_squeeze_front", 12.0, row_dash_squeeze_front),
    ("dash_squeeze_back", 12.0, row_dash_squeeze_back),
    ("dash_squeeze_side", 12.0, row_dash_squeeze_side),
    ("hurt", 8.0, row_hurt),
    ("headphones_failing", 6.0, row_headphones_failing),
    ("eat_chocolate", 6.0, row_eat_chocolate),
    ("use_powerbank", 6.0, row_use_powerbank),
    ("victory_exit_front", 8.0, row_victory_exit_front),
    ("victory_exit_back", 8.0, row_victory_exit_back),
    ("meltdown_lose", 6.0, row_meltdown_lose),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle_front", 5.0, row_crouch_idle_front),
    ("crouch_idle_back", 5.0, row_crouch_idle_back),
    ("crouch_walk_front", 10.0, row_crouch_walk_front),
    ("crouch_walk_side", 10.0, row_crouch_walk_side),
    ("crouch_hurt", 8.0, row_crouch_hurt),
    ("stand_up", 8.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_back_idle", 5.0, row_sit_back_idle),
    ("sit_sleep", 4.0, row_sit_sleep),
    ("sit_panic", 8.0, row_sit_panic),
    ("sit_offer_seat", 6.0, row_sit_offer_seat),
    ("earthquake_react", 8.0, row_earthquake_react),
    ("blackout_react", 5.0, row_blackout_react),
]

SIGNATURE = "use_powerbank"


def main():
    real_export.export("player", ROWS, PAL)
    frames_path = os.path.join(ROOT, "assets", "characters_real", "player",
                               "player_frames.tres")
    import real_loudboy as LB
    LB.add_alias_animations(frames_path, {
        "idle": "idle_front",
        "walk_side_left": "walk_side",
    })
    import gen_real_scenes
    gen_real_scenes.write("player", SIGNATURE)
    import make_gif
    for name, _fps, _fn in ROWS:
        make_gif.build_real("player", name, 4)


if __name__ == "__main__":
    main()
