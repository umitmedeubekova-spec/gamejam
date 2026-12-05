"""The grandmother (әже): 31 clips, five views, 64 x 64.

Short and sturdy (about 50 px in a 64 px cell), slightly hunched.  Floral red
headscarf with a knot under the chin, round wire glasses, long burgundy coat
with big buttons, thick beige socks, black orthopedic shoes, a wooden cane and
a big checkered trolley bag with a baguette and a leek poking out.

Views are FRONT, BACK and SIDE (facing right); the engine mirrors the side
rows.  Rows follow the character sheet: idles, walks, the bag shove, scolding,
demanding a seat, offended, stumble, train reactions, crouch and sit sets.

Run:  python3 tools/real_azhe.py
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
SCARF_TOP = 15
FACE_Y = 20
SHOULDER_Y = 30
WAIST_Y = 41
HIP_Y = 44
HEM_Y = 56
ANKLE_Y = 59

# --------------------------------------------------------------------------
# palette — muted wool and skin, a few warm accents
# --------------------------------------------------------------------------
PAL = {
    "ol":       "#171019", "ol_skin": "#5A4030", "ol_cloth": "#2A1620",
    # older skin: warm, slightly pale, rosy cheeks
    "skin":     "#D9B49A", "skin_sh": "#B98F74", "skin_dk": "#97694F",
    "skin_hi":  "#EFD2B8", "cheek": "#C97F72",
    "hair":     "#9A9694", "hair_sh": "#6E6A68",            # grey strands
    "eye":      "#1A1416", "white": "#F2EFE7", "mouth": "#8E5A52",
    # floral headscarf: red ground, yellow and green flowers
    "scarf":    "#A83B3B", "scarf_hi": "#C2554F", "scarf_sh": "#7C2A2E",
    "floral_y": "#D8B44E", "floral_g": "#4E7A45", "floral_w": "#E8DCC4",
    # long burgundy coat
    "coat":     "#5E2B3A", "coat_hi": "#7A3B4C", "coat_sh": "#44202C",
    "coat_dk":  "#2E1620",
    "button":   "#241A1C", "belt": "#3A2429", "buckle": "#A98B4A",
    # thick beige socks and black orthopedic shoes
    "socks":    "#CBB58A", "socks_sh": "#A8936C",
    # dark stockings under the coat (side view legs)
    "jeans":    "#3B3338", "jeans_hi": "#4A4148", "jeans_sh": "#2A242A",
    "shoe":     "#221F21", "shoe_hi": "#3A3638", "sole": "#4A4548",
    # wooden cane
    "cane":     "#7A5230", "cane_hi": "#9A6B42", "cane_dk": "#513418",
    # checkered trolley bag, bread and leek
    "trolley_r": "#B03A38", "trolley_b": "#3E5C8A",
    "trolley_w": "#E8E2D4", "trolley_sh": "#8E8677",
    "frame":    "#6E6A66", "wheel": "#33302E",
    "baguette": "#C99A54", "baguette_sh": "#A67A3C",
    "leek":     "#6E9A4E", "leek_hi": "#8FBE6A",
    # glasses and effects
    "glass":    "#8A6B33", "cyan": "#45CFE0", "gold": "#E8B54A",
    "pink":     "#F07C97", "storm": "#7C8896", "storm_sh": "#5A6472",
    "dark":     "#17141A", "cord": "#3A3B44",
}

OUT = HP.outline_map(PAL)
OUT.update({
    "cheek": "ol_skin", "hair": "ol", "hair_sh": "ol", "white": "ol",
    "eye": "ol", "glass": "ol", "button": "ol", "belt": "ol",
    "buckle": "ol", "cane": "ol", "cane_hi": "ol", "cane_dk": "ol",
    "frame": "ol", "wheel": "ol", "baguette": "ol", "baguette_sh": "ol",
    "leek": "ol", "leek_hi": "ol", "trolley_sh": "ol", "trolley_w": "ol",
    "cyan": "ol", "gold": "ol", "pink": "ol", "storm": "ol",
    "storm_sh": "ol", "dark": "ol", "cord": "ol", "floral_y": "ol",
    "floral_g": "ol", "floral_w": "ol", "sole": "ol",
})
LUM = HP.lum_map(PAL)

DIM = {
    "skin": "skin_sh", "skin_sh": "skin_dk", "skin_dk": "skin_dk",
    "skin_hi": "skin_sh", "cheek": "skin_sh",
    "scarf": "scarf_sh", "scarf_hi": "scarf", "scarf_sh": "scarf_sh",
    "floral_y": "scarf_sh", "floral_g": "scarf_sh", "floral_w": "scarf_sh",
    "coat": "coat_sh", "coat_hi": "coat", "coat_sh": "coat_dk",
    "coat_dk": "coat_dk", "button": "button", "belt": "coat_dk",
    "buckle": "cane_dk",
    "socks": "socks_sh", "socks_sh": "socks_sh",
    "jeans": "jeans_sh", "jeans_hi": "jeans", "jeans_sh": "jeans_sh",
    "shoe": "shoe", "shoe_hi": "shoe", "sole": "sole",
    "cane": "cane_dk", "cane_hi": "cane", "cane_dk": "cane_dk",
    "trolley_r": "trolley_sh", "trolley_b": "trolley_sh",
    "trolley_w": "trolley_sh", "trolley_sh": "trolley_sh",
    "frame": "frame", "wheel": "wheel",
    "baguette": "baguette_sh", "baguette_sh": "baguette_sh",
    "leek": "leek", "leek_hi": "leek", "glass": "glass",
    "white": "glass", "hair": "hair", "hair_sh": "hair_sh",
    "eye": "eye", "mouth": "mouth", "dark": "dark", "cord": "cord",
    "cyan": "cyan", "gold": "gold", "pink": "pink", "storm": "storm",
    "storm_sh": "storm_sh",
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


def hand(c, x, y, back=False):
    base = "skin_sh" if back else "skin"
    c.rect(x - 1, y, x + 1, y + 1, base)
    c.s(x - 1, y, "skin_sh" if back else "skin_hi")
    c.s(x + 1, y + 1, "skin_dk")
    c.s(x - 1, y + 1, "skin_sh")                # knuckle wrinkles
    if not back:
        c.s(x, y + 2, "skin_sh")


def sock_shoe_front(c, ax, bottom=GROUND, lift=0, back=False):
    b = bottom - lift
    sock = "socks_sh" if back else "socks"
    c.rect(ax - 2, b - 7, ax + 1, b - 4, sock)
    c.h(ax - 2, ax + 1, b - 6, "socks_sh")      # knit wrinkle
    c.h(ax - 2, ax + 1, b - 5, sock)
    # chunky black orthopedic shoe
    c.rect(ax - 3, b - 4, ax + 2, b - 2, "shoe")
    c.h(ax - 3, ax + 2, b - 4, "shoe_hi")
    c.h(ax - 2, ax + 1, b - 3, "belt")          # strap
    c.h(ax - 3, ax + 2, b - 1, "shoe_hi")
    c.h(ax - 3, ax + 2, b, "sole")
    c.s(ax + 2, b - 2, "shoe_hi")


def sock_shoe_side(c, ax, ay, back=False, heel_up=0):
    sock = "socks_sh" if back else "socks"
    top = ay - 1
    c.rect(ax - 2, top - 4, ax + 1, top, sock)
    c.h(ax - 2, ax + 1, top - 3, "socks_sh")
    c.rect(ax - 3, top - 1 - heel_up, ax + 3, top + 1, "shoe")
    c.h(ax - 3, ax + 3, top - 1 - heel_up, "shoe_hi")
    c.h(ax - 2, ax + 2, top, "belt")
    c.h(ax - 3, ax + 4, top + 2, "sole")
    c.s(ax + 4, top + 1, "sole")


def cane_front(c, hx, hy, floor=GROUND, tilt=0):
    """Cane held at (hx, hy): curved handle, worn shaft."""
    x = hx + tilt
    c.h(x - 2, x, hy - 3, "cane")
    c.s(x - 2, hy - 2, "cane_hi")
    c.v(x, hy - 2, floor - 1, "cane")            # shaft
    c.v(x + 1, hy + 1, floor - 1, "cane_dk")     # shaded side
    c.s(x, floor, "cane_dk")                     # rubber tip


def cane_side(c, hx, hy, floor=GROUND):
    c.h(hx - 2, hx, hy - 3, "cane")
    c.s(hx - 2, hy - 2, "cane_hi")
    c.v(hx, hy - 2, floor - 1, "cane")
    c.v(hx + 1, hy + 1, floor - 1, "cane_dk")


def trolley_front(c, hand_xy, x=47, y=46, swing=0, back=False):
    """Checkered shopping trolley beside her, baguette and leek out the top."""
    hx, hy = hand_xy
    x += swing
    c.line(hx, hy, x + 1, y - 1, "frame")        # pull handle
    c.s(hx, hy, "frame")
    c.rect(x, y, x + 12, y + 11, "trolley_w")
    for row in range(0, 12, 2):
        for col in range(0, 13, 2):
            colr = ("trolley_r" if (row // 2 + col // 2) % 2 == 0
                    else "trolley_b")
            c.rect(x + col, y + row, x + col + 1, y + row + 1, colr)
    c.h(x, x + 12, y, "trolley_sh")
    c.v(x + 12, y, y + 11, "trolley_sh")
    c.h(x + 2, x + 10, y + 11, "trolley_sh")
    c.rect(x + 1, y + 12, x + 3, y + 13, "wheel")
    c.rect(x + 9, y + 12, x + 11, y + 13, "wheel")
    # shopping poking out: a baguette and a leek
    c.line(x + 3, y - 2, x + 6, y - 8, "baguette")
    c.line(x + 4, y - 2, x + 7, y - 8, "baguette_sh")
    c.s(x + 6, y - 9, "baguette")
    c.v(x + 9, y - 9, y - 2, "leek")
    c.s(x + 9, y - 10, "leek_hi")
    c.s(x + 10, y - 6, "leek")
    if not back:
        c.s(x + 2, y + 3, "white")               # checkered highlight
    return c


def trolley_side(c, hand_xy, x=14, y=45, swing=0):
    hx, hy = hand_xy
    x += swing
    c.line(hx, hy, x + 8, y - 1, "frame")
    c.s(hx, hy, "frame")
    c.rect(x, y, x + 9, y + 12, "trolley_w")
    for row in range(0, 12, 2):
        for col in range(0, 10, 2):
            colr = ("trolley_r" if (row // 2 + col // 2) % 2 == 0
                    else "trolley_b")
            c.rect(x + col, y + row, x + col + 1, y + row + 1, colr)
    c.h(x, x + 9, y, "trolley_sh")
    c.rect(x + 1, y + 13, x + 3, y + 14, "wheel")
    c.rect(x + 7, y + 13, x + 9, y + 14, "wheel")
    c.line(x + 3, y - 2, x + 6, y - 8, "baguette")
    c.line(x + 4, y - 2, x + 7, y - 8, "baguette_sh")
    c.v(x + 8, y - 9, y - 2, "leek")
    c.s(x + 8, y - 10, "leek_hi")


# --------------------------------------------------------------------------
# heads
# --------------------------------------------------------------------------
def head_front(c, x=28, y=FACE_Y, turn=0, eyes="squint", mouth="flat", brow=0,
               look=0, sniff=False, scarf_adjust=False, glint=True):
    """8 x 8 face framed by the scarf; wire glasses with a white glint."""
    x += turn
    # neck
    c.rect(x + 2, y + 8, x + 5, y + 9, "skin_sh")
    # face
    c.h(x + 1, x + 6, y, "skin")
    c.rect(x, y + 1, x + 7, y + 6, "skin")
    c.h(x + 1, x + 6, y + 7, "skin")
    c.h(x + 2, x + 5, y + 8, "skin_sh")
    c.v(x, y + 2, y + 4, "skin_hi")             # lit left cheek
    c.v(x + 7, y + 2, y + 6, "skin_sh")
    c.s(x + 1, y + 5, "cheek")                  # rosy cheeks
    c.s(x + 6, y + 5, "cheek")
    # drawn brows
    c.h(x + 1, x + 2, y + 2 + brow, "hair_sh")
    c.h(x + 5, x + 6, y + 2 + brow, "hair_sh")
    c.s(x + 2, y + 2 + brow, "skin_sh")
    # deep-set eyes
    if eyes == "squint":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.h(x + 5, x + 6, y + 4, "eye")
        c.h(x + 1, x + 2, y + 3, "skin_sh")     # heavy lid
        c.h(x + 5, x + 6, y + 3, "skin_sh")
    elif eyes == "side":
        c.s(x + 1 + look, y + 4, "eye")
        c.s(x + 5 + look, y + 4, "eye")
        c.h(x + 1, x + 2, y + 3, "skin_sh")
        c.h(x + 5, x + 6, y + 3, "skin_sh")
    elif eyes == "wide":
        c.rect(x + 1, y + 3, x + 2, y + 4, "white")
        c.rect(x + 5, y + 3, x + 6, y + 4, "white")
        c.s(x + 2, y + 4, "eye")
        c.s(x + 5, y + 4, "eye")
    elif eyes == "closed":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.h(x + 5, x + 6, y + 4, "eye")
    elif eyes == "up":
        c.s(x + 2, y + 3, "eye")
        c.s(x + 5, y + 3, "eye")
    # wrinkles by the eyes and mouth
    c.s(x, y + 4, "skin_sh")
    c.s(x + 1, y + 6, "skin_sh")
    c.s(x + 6, y + 6, "skin_sh")
    c.s(x + 1, y + 3, "skin_sh")
    # nose
    c.s(x + 3, y + 5, "skin_sh")
    c.s(x + 4, y + 5, "skin_dk")
    # mouth: a tight line, with the hint of a smile
    if mouth == "flat":
        c.h(x + 2, x + 4, y + 7, "mouth")
    elif mouth == "smile":
        c.h(x + 2, x + 4, y + 7, "mouth")
        c.s(x + 1, y + 6, "mouth")
        c.s(x + 5, y + 6, "mouth")
    elif mouth == "open":
        c.rect(x + 2, y + 6, x + 4, y + 7, "mouth")
        c.s(x + 3, y + 7, "white")
    elif mouth == "grumble":
        c.h(x + 2, x + 4, y + 7, "mouth")
        c.s(x + 2, y + 6, "mouth")
    # wire glasses: brass rings around the eyes, one white glint
    for lx in (x, x + 5):
        c.h(lx, lx + 2, y + 3, "glass")
        c.h(lx, lx + 2, y + 5, "glass")
        c.v(lx, y + 3, y + 5, "glass")
        c.v(lx + 2, y + 3, y + 5, "glass")
    c.h(x + 3, x + 4, y + 4, "glass")
    c.s(x - 1, y + 4, "glass")
    c.s(x + 8, y + 4, "glass")
    if glint:
        c.s(x + 1, y + 3, "white")
    # scarf: sits above the brow, sides frame the face
    c.h(x + 1, x + 6, y - 5, "scarf")
    c.h(x, x + 7, y - 4, "scarf")
    c.h(x - 1, x + 8, y - 3, "scarf")
    c.h(x - 1, x + 8, y - 2, "scarf_hi")
    c.h(x - 1, x + 8, y - 1, "scarf")
    c.v(x - 1, y, y + 5, "scarf")
    c.v(x + 8, y, y + 5, "scarf_sh")
    c.s(x - 1, y + 1, "scarf_sh")
    c.s(x + 8, y + 1, "scarf_hi")
    # floral dabs
    for fx, fy in ((x + 2, y - 4), (x + 5, y - 3), (x + 6, y - 2),
                   (x - 1, y + 2), (x + 8, y + 3), (x, y - 4)):
        c.s(fx, fy, "floral_y")
    c.s(x + 3, y - 3, "floral_g")
    c.s(x + 4, y - 4, "floral_w")
    c.s(x - 1, y + 3, "floral_g")
    # knot under the chin + two tails
    c.rect(x + 3, y + 9, x + 5, y + 10, "scarf")
    c.s(x + 4, y + 9, "scarf_hi")
    c.s(x + 3, y + 11, "scarf_sh")
    c.s(x + 4, y + 12, "scarf")
    c.s(x + 5, y + 11, "scarf")
    c.s(x + 5, y + 13, "scarf_sh")
    # grey strands escaping the scarf at the temples
    c.s(x - 1, y + 4, "hair")
    c.s(x + 8, y + 4, "hair_sh")
    if sniff:
        c.s(x + 8, y + 5, "skin_sh")
    if scarf_adjust:
        c.rect(x - 3, y - 2, x - 1, y + 1, "skin")
    return c


def head_back(c, x=28, y=FACE_Y, turn=0, nod=0):
    x += turn
    y += nod
    # scarf covers the whole head from behind
    c.h(x + 1, x + 6, y - 5, "scarf")
    c.h(x - 1, x + 8, y - 4, "scarf")
    c.rect(x - 2, y - 3, x + 9, y + 5, "scarf")
    c.h(x - 2, x + 9, y + 5, "scarf_sh")
    c.v(x - 2, y - 3, y + 5, "scarf_hi")
    c.v(x + 9, y - 3, y + 5, "scarf_sh")
    # floral pattern
    for fx, fy in ((x + 1, y - 2), (x + 4, y - 3), (x + 7, y - 1),
                   (x + 2, y + 2), (x + 6, y + 3)):
        c.s(fx, fy, "floral_y")
    c.s(x + 3, y, "floral_g")
    c.s(x + 5, y - 2, "floral_w")
    # grey strands at the nape
    c.s(x + 2, y + 6, "hair")
    c.s(x + 4, y + 6, "hair_sh")
    c.s(x + 5, y + 7, "hair")
    # knot tails hanging behind
    c.s(x + 3, y + 7, "scarf")
    c.v(x + 2, y + 8, y + 11, "scarf_sh")
    c.s(x + 1, y + 12, "scarf")
    c.s(x + 5, y + 8, "scarf")
    c.s(x + 6, y + 9, "scarf_sh")
    return c


def head_side(c, x=28, y=19, dy=0, eyes="squint", mouth="flat", nod=0):
    """Profile facing right: scarf crown and back, open face, wire lens."""
    y += dy + nod
    # face: forehead, brow, cheek, jaw
    c.rect(x + 2, y, x + 6, y + 6, "skin")
    c.h(x + 1, x + 6, y + 2, "skin")
    c.h(x + 1, x + 6, y + 3, "skin")
    c.h(x + 1, x + 6, y + 4, "skin")
    c.h(x + 2, x + 6, y + 5, "skin")
    c.h(x + 2, x + 6, y + 6, "skin")
    c.h(x + 3, x + 6, y + 7, "skin_sh")          # jaw
    c.s(x + 7, y + 2, "skin")                    # nose bridge
    c.s(x + 7, y + 3, "skin")                    # nose tip
    c.s(x + 7, y + 4, "skin_sh")
    c.v(x + 2, y + 2, y + 5, "skin_hi")
    c.s(x + 3, y + 5, "cheek")
    c.s(x + 2, y + 6, "skin_sh")
    # grey strands at the temple
    c.s(x + 1, y + 1, "hair")
    c.s(x + 2, y + 1, "hair_sh")
    # eye
    if eyes == "squint":
        c.h(x + 4, x + 5, y + 3, "eye")
        c.s(x + 4, y + 2, "skin_sh")
    elif eyes == "closed":
        c.h(x + 4, x + 5, y + 3, "eye")
    elif eyes == "wide":
        c.s(x + 4, y + 3, "white")
        c.s(x + 5, y + 3, "eye")
    # wrinkles and mouth
    c.s(x + 2, y + 4, "skin_sh")
    c.h(x + 4, x + 5, y + 6, "skin_sh")
    if mouth == "flat":
        c.h(x + 5, x + 6, y + 5, "mouth")
    elif mouth == "open":
        c.rect(x + 5, y + 4, x + 6, y + 5, "mouth")
    elif mouth == "smile":
        c.s(x + 5, y + 5, "mouth")
        c.s(x + 6, y + 4, "mouth")
    # wire lens in profile
    c.h(x + 3, x + 5, y + 2, "glass")
    c.h(x + 3, x + 5, y + 4, "glass")
    c.v(x + 3, y + 2, y + 4, "glass")
    c.v(x + 5, y + 2, y + 4, "glass")
    c.s(x + 3, y + 2, "white")
    c.s(x + 1, y + 3, "glass")
    # scarf: crown above the brow, mass behind the ear, tails behind
    c.h(x + 1, x + 6, y - 5, "scarf")
    c.h(x - 1, x + 7, y - 4, "scarf")
    c.h(x - 1, x + 7, y - 3, "scarf")
    c.h(x - 1, x + 7, y - 2, "scarf_hi")
    c.rect(x - 2, y - 1, x - 1, y + 5, "scarf")   # behind the ear
    c.h(x - 3, x + 4, y - 1, "scarf")
    c.v(x - 3, y, y + 4, "scarf_sh")
    c.s(x - 4, y + 1, "scarf_sh")
    c.h(x + 1, x + 4, y - 5, "scarf_hi")
    for fx, fy in ((x + 1, y - 3), (x + 4, y - 2), (x - 2, y + 2),
                   (x + 2, y - 4)):
        c.s(fx, fy, "floral_y")
    c.s(x + 3, y - 4, "floral_g")
    c.s(x - 3, y + 3, "floral_w")
    # knot under the chin and a tail down the back
    c.rect(x + 4, y + 7, x + 6, y + 8, "scarf")
    c.s(x + 4, y + 7, "scarf_hi")
    c.v(x - 2, y + 5, y + 9, "scarf")
    c.s(x - 2, y + 10, "scarf_sh")
    return c


# --------------------------------------------------------------------------
# body
# --------------------------------------------------------------------------
def coat_front(c, top=SHOULDER_Y, dy=0, lean=0, belt=True, buttons=True):
    x0, x1 = 24 + lean, 38 + lean
    hem = min(HEM_Y + dy, 58)                            # coat never eats the feet
    c.h(x0 + 2, x1 - 2, top, "coat_hi")                  # rounded shoulders
    c.rect(x0, top + 1, x1, WAIST_Y + dy, "coat")
    c.rect(x0 - 1, WAIST_Y + 1 + dy, x1 + 1, hem, "coat")
    c.h(x0 - 1, x1 + 1, hem, "coat_sh")                  # hem
    c.v(x0, top + 1, WAIST_Y + dy, "coat_hi")
    c.v(x1, top + 1, WAIST_Y + dy, "coat_sh")
    c.v(x0 - 1, WAIST_Y + 1 + dy, hem, "coat_hi")
    c.v(x1 + 1, WAIST_Y + 1 + dy, hem, "coat_sh")
    # placket and the big dark buttons
    c.v(31 + lean, top + 1, hem - 1, "coat_sh")
    if buttons:
        for by in range(top + 2, hem - 2, 4):
            c.rect(30 + lean, by, 32 + lean, by + 1, "button")
            c.s(31 + lean, by, "coat_sh")
    # crooked belt: one side rides a row higher
    if belt:
        c.h(x0 + 1, 32 + lean, WAIST_Y + dy, "belt")
        c.h(33 + lean, x1, WAIST_Y - 1 + dy, "belt")
        c.s(31 + lean, WAIST_Y + dy, "buckle")
        c.s(32 + lean, WAIST_Y - 1 + dy, "buckle")
    # worn folds
    c.s(x0 + 3, top + 6, "coat_sh")
    c.s(x1 - 4, top + 9, "coat_dk")
    c.s(x0 + 3, hem - 4, "coat_dk")
    c.h(x0 + 5, x1 - 5, hem - 2, "coat_sh")
    c.h(x0 + 2, x1 - 2, top - 1, "coat_sh")              # collar
    return c


def coat_back(c, top=SHOULDER_Y, dy=0, lean=0):
    x0, x1 = 24 + lean, 38 + lean
    hem = min(HEM_Y + dy, 58)
    c.h(x0 + 2, x1 - 2, top, "coat_hi")
    c.rect(x0, top + 1, x1, WAIST_Y + dy, "coat")
    c.rect(x0 - 1, WAIST_Y + 1 + dy, x1 + 1, hem, "coat")
    c.h(x0 - 1, x1 + 1, hem, "coat_sh")
    c.v(x0, top + 1, hem, "coat_hi")
    c.v(x1, top + 1, hem, "coat_sh")
    # centre seam, belt and shoulder yoke
    c.v(31 + lean, top + 2, hem - 2, "coat_sh")
    c.h(x0 + 1, x1, WAIST_Y + dy, "belt")
    c.h(x0 + 2, x1 - 1, WAIST_Y + 1 + dy, "belt")
    c.s(31 + lean, WAIST_Y + dy, "buckle")
    c.h(x0 + 3, x1 - 3, top + 4, "coat_sh")
    c.s(x0 + 4, top + 10, "coat_dk")
    c.s(x1 - 5, top + 12, "coat_dk")
    c.h(x0 + 2, x1 - 2, top - 1, "coat_sh")
    return c


def coat_side(c, top=29, dy=0):
    """Hunched profile: rounded back, coat to the shins."""
    hem = min(55 + dy, 58)
    c.h(26, 34, top, "coat_hi")
    c.rect(25, top + 1, 36, top + 3, "coat")
    c.rect(24, top + 4, 37, WAIST_Y + dy, "coat")
    c.rect(23, WAIST_Y + 1 + dy, 38, hem, "coat")
    c.h(23, 38, hem, "coat_sh")
    c.v(23, top + 4, hem, "coat_sh")                 # shadowed back
    c.v(37, top + 4, WAIST_Y + dy, "coat_hi")
    c.v(38, WAIST_Y + 1 + dy, hem, "coat_hi")
    c.h(25, 35, top - 1, "coat_sh")                      # collar
    # buttons down the front edge
    for by in range(top + 5, 50 + dy, 5):
        c.s(37, by, "button")
        c.s(36, by, "coat_sh")
    # crooked belt
    c.h(23, 36, WAIST_Y + dy, "belt")
    c.s(36, WAIST_Y - 1 + dy, "buckle")
    # worn folds
    c.s(27, top + 8, "coat_dk")
    c.s(34, top + 12, "coat_dk")
    c.s(26, 52 + dy, "coat_dk")
    return c


def arm_front(c, sh, el, hd, back=False, bent_up=False):
    base = "coat_dk" if back else "coat_sh"                # sleeves read darker
    hi = "coat_sh" if back else "coat_hi"
    limb(c, sh, el, 4, base, "coat_dk", hi)
    limb(c, el, hd, 4, base, "coat_dk", hi)
    c.s(el[0], el[1], "coat_dk")                          # worn elbow
    c.h(hd[0] - 1, hd[0] + 1, hd[1] - 1, "coat_dk")       # cuff
    hand(c, hd[0], hd[1], back)
    return c


def arm_side(c, sh, el, hd):
    limb(c, sh, el, 4, "coat_sh", "coat_dk", "coat_hi")
    limb(c, el, hd, 4, "coat_sh", "coat_dk", "coat_hi")
    c.s(el[0], el[1], "coat_dk")
    hand(c, hd[0], hd[1])


# --------------------------------------------------------------------------
# figures
# --------------------------------------------------------------------------
STAND_FEET = (((28, GROUND), (35, GROUND)), 0, 0)
STAND_ARMS = (((24, 32), (21, 39), (21, 45)),
              ((39, 32), (42, 39), (42, 45)))


def front_figure(c=None, *, dy=0, lean=0, head_dy=0, head_turn=0,
                 feet=((28, GROUND, 0), (35, GROUND, 0)),
                 arms=None, eyes="squint", mouth="flat", brow=0, look=0,
                 glint=True, sniff=False, cane=None, bag="right",
                 bag_swing=0, effect=None, bag_show=True, scarf_adjust=False,
                 bag_x=47, bag_y=46, knees=None):
    c = canvas() if c is None else c
    arms = arms if arms is not None else STAND_ARMS
    (lax, lay, lil), (rax, ray, ril) = feet
    near_arm, far_arm = arms

    coat_front(c, dy=dy, lean=lean)
    sock_shoe_front(c, lax, lay, lil, back=True)
    if knees is not None:
        for kx in (22, 35):
            c.rect(kx, knees, kx + 4, knees + 3, "coat")
            c.h(kx, kx + 4, knees, "coat_hi")
            c.h(kx, kx + 4, knees + 3, "coat_dk")
    if far_arm is not None:
        arm_front(c, *far_arm, back=True)
    sock_shoe_front(c, rax, ray, ril)
    if near_arm is not None:
        arm_front(c, *near_arm)
    head_front(c, y=FACE_Y + dy + head_dy, turn=head_turn + (lean // 2),
               eyes=eyes, mouth=mouth, brow=brow, look=look, glint=glint,
               sniff=sniff, scarf_adjust=scarf_adjust)
    if cane is not None:
        cane_front(c, cane[0], cane[1], GROUND + 0)
    if bag_show:
        right_hand = arms[1][2] if arms[1] else (42, 45 + dy)
        left_hand = arms[0][2] if arms[0] else (21, 45 + dy)
        if bag == "right":
            trolley_front(c, right_hand, x=bag_x, y=bag_y, swing=bag_swing)
        else:
            trolley_front(c, left_hand, x=2, y=bag_y, swing=bag_swing,
                          back=True)
    if effect:
        effect(c)
    return c


def back_figure(c=None, *, dy=0, lean=0, head_dy=0, head_turn=0,
                feet=((28, GROUND, 0), (35, GROUND, 0)),
                arms=None, cane=None, bag_swing=0, effect=None,
                bag_x=2, bag_y=46, nod=0, knees=None):
    c = canvas() if c is None else c
    arms = arms if arms is not None else STAND_ARMS
    (lax, lay, lil), (rax, ray, ril) = feet

    coat_back(c, dy=dy, lean=lean)
    if knees is not None:
        for kx in (22, 35):
            c.rect(kx, knees, kx + 4, knees + 3, "coat_sh")
            c.h(kx, kx + 4, knees, "coat")
            c.h(kx, kx + 4, knees + 3, "coat_dk")
    sock_shoe_front(c, lax, lay, lil, back=True)
    if arms[1] is not None:
        arm_front(c, *arms[1], back=True)
    sock_shoe_front(c, rax, ray, ril, back=True)
    if arms[0] is not None:
        arm_front(c, *arms[0], back=True)
    head_back(c, y=FACE_Y + dy + head_dy, turn=head_turn, nod=nod)
    if cane is not None:
        cane_front(c, cane[0], cane[1])
    trolley_front(c, arms[0][2] if arms[0] else (24, 45 + dy),
                  x=bag_x, y=bag_y, swing=bag_swing, back=True)
    if effect:
        effect(c)
    return c


def side_figure(c=None, *, dy=0, hip=HIP_Y, near=(38, 60, 1),
                far=(28, 60, 2), arm_pose=((35, 32), (38, 39), (38, 45)),
                eyes="squint", mouth="flat", head_dy=0, cane=None,
                bag_swing=0, effect=None, hand_back=False, nod=0,
                lean=0, bag_show=True):
    c = canvas() if c is None else c
    hy = hip + dy
    H.leg_side(c, 31, hy, far[0], far[1], back=True, bend=far[2])
    sock_shoe_side(c, far[0], far[1] + 2, back=True)
    coat_side(c, dy=dy)
    H.leg_side(c, 33, hy, near[0], near[1], bend=near[2])
    sock_shoe_side(c, near[0], near[1] + 2)
    if hand_back:
        arm_side(c, (35, 32 + dy), (30, 38 + dy), (26, 44 + dy))
    else:
        arm_side(c, (arm_pose[0][0], arm_pose[0][1] + dy),
                 (arm_pose[1][0], arm_pose[1][1] + dy),
                 (arm_pose[2][0], arm_pose[2][1] + dy))
    head_side(c, y=19 + dy + head_dy, dy=0, eyes=eyes, mouth=mouth, nod=nod)
    if cane is not None:
        cane_side(c, cane[0], cane[1] + dy)
    if bag_show:
        trolley_side(c, (26, 44 + dy), x=13, y=45 + dy, swing=bag_swing)
    if effect:
        effect(c)
    return c


# --------------------------------------------------------------------------
# effects
# --------------------------------------------------------------------------
def fx_sweat(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")
    c.s(x, y + 2, "cyan")


def fx_speech(c, x, y, n=3):
    for k in range(n):
        c.s(x + k * 2, y, "white")


def fx_storm(c, x, y):
    c.h(x, x + 5, y, "storm")
    c.h(x, x + 5, y + 1, "storm")
    c.h(x + 1, x + 4, y + 2, "storm_sh")
    c.s(x + 1, y + 3, "cyan")
    c.s(x + 4, y + 3, "cyan")


def fx_impact(c, x, y, n=3):
    for k in range(n):
        c.h(x + k * 3, x + k * 3 + 1, y + k, "white")
        c.h(x + k * 3, x + k * 3 + 1, y + 6 - k, "white")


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


def fx_z(c, x, y):
    c.h(x, x + 3, y, "white")
    c.s(x + 2, y + 1, "white")
    c.s(x + 1, y + 2, "white")
    c.h(x, x + 3, y + 3, "white")


def fx_motion(c, x, y, n=2):
    for k in range(n):
        c.h(x + k * 2, x + k * 2 + 1, y + k, "white")


def fx_angry(c, x, y):
    c.s(x, y + 1, "scarf_hi")
    c.s(x + 1, y, "scarf_hi")
    c.s(x + 1, y + 2, "scarf_hi")
    c.s(x + 2, y + 1, "scarf_hi")


def fx_seed_shells(c, x, y, i):
    for k in range(i % 4):
        c.s(x + k, y, "trolley_w")
        c.s(x + k, y + 1, "trolley_sh")


# --------------------------------------------------------------------------
# rows — idles
# --------------------------------------------------------------------------
def row_idle_front():
    out = []
    for i in range(6):
        dy = (1, 1, 0, 0, 1, 1)[i]
        look = (0, -1, 0, 1, 0, 0)[i]
        arms = (((24, 32 + dy), (21, 39 + dy), (21, 45 + dy)),
                ((39, 32 + dy), (42, 39 + dy), (42, 45 + dy)))
        if i == 2:                                     # adjusts the scarf
            arms = (arms[0], ((39, 32 + dy), (37, 33 + dy), (33, 29 + dy)))
        if i == 3:                                     # pushes glasses up
            arms = (arms[0], ((39, 32 + dy), (38, 29 + dy), (34, 24 + dy)))
        if i == 4:                                     # sniffs, taps cane
            arms = (((24, 32 + dy), (23, 39 + dy), (23, 44 + dy)), arms[1])
        out.append(front_figure(
            dy=dy, arms=arms, eyes="side", look=look, mouth="flat",
            cane=(21, 45 + dy) if i >= 4 else None,
            sniff=i == 4, scarf_adjust=i == 2))
    return out


def row_idle_back():
    out = []
    for i in range(6):
        dy = (1, 1, 0, 0, 1, 1)[i]
        arms = (((24, 32 + dy), (21, 39 + dy), (21, 45 + dy)),
                ((39, 32 + dy), (42, 39 + dy), (42, 45 + dy)))
        out.append(back_figure(
            dy=dy, arms=arms, head_turn=(0, 1, 0, -1, 0, 0)[i],
            bag_swing=(0, 1, 0, -1, 0, 0)[i], effect=None,
            cane=(24, 45 + dy) if i >= 4 else None))
    return out


def row_idle_side():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 0, 1, 0)[i]
        out.append(side_figure(
            dy=dy, eyes="side" if i in (1, 3) else "squint",
            mouth="flat", bag_swing=(0, 1, 0, -1, 0, 0)[i],
            cane=(38, 45) if i >= 4 else None,
            effect=(lambda c: fx_motion(c, 41, 27, 2)) if i == 2 else None))
    return out


# --------------------------------------------------------------------------
# rows — walks
# --------------------------------------------------------------------------
SHUF = (2, 1, 0, -1, -2, -1, 0, 1)
LIFT = (0, 0, 0, 0, 1, 3, 2, 1)
BOB = (0, 1, 1, 0, 0, 1, 1, 0)


def walk_feet(i):
    j = (i + 4) % 8
    return (((28 + SHUF[i], GROUND, LIFT[i]),
             (35 + SHUF[j], GROUND, LIFT[j])))


def walk_arms(i, dy, cane_side=True):
    a, b = SHUF[i], SHUF[(i + 4) % 8]
    left = ((24, 32 + dy), (21 + a // 2, 39 + dy), (21 + a, 45 + dy))
    right = ((39, 32 + dy), (42 + b // 2, 39 + dy), (42 + b, 45 + dy))
    return left, right


def row_walk_front():
    out = []
    for i in range(8):
        dy = BOB[i]
        feet = walk_feet(i)
        out.append(front_figure(
            dy=dy, lean=1, feet=((feet[0][0], GROUND, feet[0][2]),
                                 (feet[1][0], GROUND, feet[1][2])),
            arms=walk_arms(i, dy), eyes="squint", mouth="flat",
            cane=(21 + SHUF[i], 45 + dy), bag_swing=(0, 1, 0, -1, 0, 1, 0, -1)[i]))
    return out


def row_walk_back():
    out = []
    for i in range(8):
        dy = BOB[i]
        feet = walk_feet(i)
        out.append(back_figure(
            dy=dy, lean=1,
            feet=((feet[0][0], GROUND, feet[0][2]),
                  (feet[1][0], GROUND, feet[1][2])),
            arms=walk_arms(i, dy), cane=(24 + SHUF[i], 45 + dy),
            bag_swing=(0, 1, 0, -1, 0, 1, 0, -1)[i]))
    return out


def row_walk_side():
    out = []
    for i in range(8):
        j = (i + 4) % 8
        near = (38 + SHUF[i], 60 - LIFT[i], 1 + LIFT[i] // 2)
        far = (30 + SHUF[j], 60 - LIFT[j], 1 + LIFT[j] // 2)
        out.append(side_figure(
            dy=BOB[i], near=near, far=far, lean=1,
            arm_pose=((35, 32 + BOB[i]), (38 + SHUF[i] // 2, 39 + BOB[i]),
                      (38 + SHUF[i], 45 + BOB[i])),
            cane=(38 + SHUF[i], 45),
            bag_swing=(0, 1, 0, -1, 0, 1, 0, -1)[i]))
    return out


# --------------------------------------------------------------------------
# rows — bag shove
# --------------------------------------------------------------------------
def row_shove_front():
    out = []
    swing = (0, -3, -6, 2, 8, 6, 2, 0)
    for i in range(8):
        dy = (0, 0, 1, 1, 1, 0, 0, 0)[i]
        arms = (((24, 32 + dy), (20, 36 + dy), (18, 40 + dy)),
                ((39, 32 + dy), (44, 34 + dy), (47, 38 + dy)))
        out.append(front_figure(
            dy=dy, arms=arms, eyes="wide" if 2 <= i <= 5 else "squint",
            mouth="open" if i in (3, 4) else "flat",
            bag_swing=swing[i], bag_x=47, bag_y=46,
            effect=lambda c, i=i: (
                fx_impact(c, 46, 30, 3) if i == 4 else None,
                fx_speech(c, 52, 24, 2) if i in (4, 5) else None)))
    return out


def row_shove_back():
    out = []
    swing = (0, -3, -6, 2, 8, 6, 2, 0)
    for i in range(8):
        dy = (0, 0, 1, 1, 1, 0, 0, 0)[i]
        arms = (((24, 32 + dy), (20, 36 + dy), (18, 40 + dy)),
                ((39, 32 + dy), (44, 34 + dy), (47, 38 + dy)))
        out.append(back_figure(
            dy=dy, arms=arms, bag_swing=swing[i],
            effect=lambda c, i=i: fx_impact(c, 46, 30, 3) if i == 4 else None))
    return out


def row_shove_side():
    out = []
    for i in range(8):
        swing = (0, -2, -5, 3, 9, 7, 3, 0)[i]
        out.append(side_figure(
            dy=(0, 0, 1, 1, 1, 0, 0, 0)[i],
            eyes="wide" if 2 <= i <= 5 else "squint",
            mouth="open" if i in (3, 4) else "flat",
            arm_pose=((35, 32), (40, 35), (41, 40)),
            bag_swing=swing,
            effect=lambda c, i=i: (fx_impact(c, 34, 34, 3) if i == 4 else None)))
    return out


# --------------------------------------------------------------------------
# rows — scold, demand, offended, stumble, train
# --------------------------------------------------------------------------
def row_scold_front():
    out = []
    for i in range(6):
        dy = (0, 1, 1, 0, 1, 0)[i]
        arms = (((24, 32 + dy), (21, 39 + dy), (21, 45 + dy)),
                ((39, 32 + dy), (37, 31 + dy), (34 + (1 if i % 2 else 0),
                                                20 + dy)))
        out.append(front_figure(
            dy=dy, arms=arms, eyes="wide", mouth="open", brow=1,
            cane=(21, 45 + dy),
            effect=lambda c, i=i: (fx_speech(c, 44, 20, 3),
                                   fx_angry(c, 42, 14))))
    return out


def row_scold_back():
    out = []
    for i in range(6):
        dy = (0, 1, 1, 0, 1, 0)[i]
        arms = (((24, 32 + dy), (21, 39 + dy), (21, 45 + dy)),
                ((39, 32 + dy), (41, 33 + dy), (42, 22 + dy)))
        out.append(back_figure(
            dy=dy, arms=arms, cane=(24, 45 + dy),
            effect=lambda c: fx_speech(c, 44, 20, 3)))
    return out


def row_demand_seat():
    out = []
    for i in range(6):
        dy = (0, 1, 0, 0, 1, 0)[i]
        arms = (((24, 32 + dy), (21, 39 + dy), (21, 45 + dy)),
                ((39, 32 + dy), (45, 36 + dy), (49, 38 + dy)))
        if i >= 3:                                     # points at herself
            arms = (arms[0], ((39, 32 + dy), (36, 34 + dy), (35, 29 + dy)))
        out.append(front_figure(
            dy=dy, arms=arms, eyes="squint", mouth="open" if i >= 3 else "flat",
            brow=1, cane=(21, 45 + dy),
            effect=lambda c, i=i: (
                fx_motion(c, 50, 32 + (i % 2), 2) if i < 3 else None,
                c.h(41, 44, 14, "white") if i >= 3 else None)))
    return out


def row_offended():
    out = []
    for i in range(6):
        dy = (0, 1, 1, 0, 0, 1)[i]
        arms = (((24, 32 + dy), (28, 36 + dy), (33, 35 + dy)),
                ((39, 32 + dy), (35, 36 + dy), (30, 35 + dy)))
        out.append(front_figure(
            dy=dy, arms=arms, eyes="closed" if i < 4 else "side",
            look=1, mouth="grumble", brow=1, scarf_adjust=False,
            cane=None, head_turn=(0, 1, 1, 1, 1, 0)[i],
            effect=lambda c, i=i: (
                fx_storm(c, 22, 10 + (i % 2)),
                c.s(38, 21, "eye") if i >= 4 else None)))
    return out


def row_stumble():
    out = []
    for i in range(6):
        lean = (0, 2, -2, 1, 0, 0)[i]
        dy = (0, 1, 0, 1, 0, 0)[i]
        arms = (((24, 32 + dy), (19, 30 + dy), (16, 26 + dy)),
                ((39, 32 + dy), (44, 30 + dy), (47, 26 + dy)))
        if i >= 3:
            arms = (((24, 32 + dy), (23, 38 + dy), (23, 44 + dy)),
                    ((39, 32 + dy), (40, 38 + dy), (40, 44 + dy)))
        out.append(front_figure(
            dy=dy, lean=lean, arms=arms, eyes="wide", mouth="open",
            cane=(23, 44) if i >= 3 else None,
            effect=lambda c, i=i: (
                fx_sweat(c, 42, 14),
                fx_angry(c, 36, 12) if i >= 4 else None)))
    return out


def row_earthquake_front():
    out = []
    for i in range(6):
        sh = (0, 1, -1, 0, 1, -1)[i]
        arms = (((24, 32), (22, 26), (24, 18)),
                ((39, 32), (41, 26), (39, 18)))
        out.append(front_figure(
            dy=1, lean=sh, arms=arms, eyes="wide", mouth="open",
            head_turn=sh, cane=None,
            effect=lambda c, i=i: (
                c.h(41, 46, 20 + i % 2, "frame"),
                fx_motion(c, 14, 26 + i, 2),
                c.s(22, 16, "scarf_hi"), c.s(40, 16, "scarf_hi"))))
    return out


def row_earthquake_back():
    out = []
    for i in range(6):
        sh = (0, 1, -1, 0, 1, -1)[i]
        arms = (((24, 32), (22, 26), (24, 18)),
                ((39, 32), (41, 26), (39, 18)))
        out.append(back_figure(
            dy=1, lean=sh, arms=arms, head_turn=sh,
            effect=lambda c, i=i: (
                c.h(41, 46, 20 + i % 2, "frame"),
                fx_motion(c, 14, 26 + i, 2),
                c.s(22, 16, "scarf_hi"), c.s(40, 16, "scarf_hi"))))
    return out


def row_blackout_react():
    out = []
    for i in range(6):
        turn = (0, 1, 0, -1, 0, 0)[i]
        cv = front_figure(
            dy=0, head_turn=turn, eyes="wide", mouth="flat",
            arms=(((24, 32), (21, 39), (21, 45)),
                  ((39, 32), (40, 36), (42, 40))) if i >= 4 else STAND_ARMS,
            effect=lambda c, i=i: (
                c.rect(44, 34, 46, 37, "white") if i >= 4 else None,
                c.s(45, 32, "white") if i >= 5 else None))
        out.append(dim(cv))
        out[-1].s(27, 24, "white")          # glasses catch the light
        out[-1].s(36, 24, "white")
        out[-1].s(31, 24, "white")
    return out


# --------------------------------------------------------------------------
# rows — crouch
# --------------------------------------------------------------------------
CROUCH_FEET = ((28, GROUND, 0), (35, GROUND, 0))


def crouch_front(dy=12, hands="cane", knee_out=4, head_dy=0):
    hip = HIP_Y + dy
    feet = ((27 - knee_out, GROUND, 0), (36 + knee_out, GROUND, 0))
    if hands == "cane":
        arms = (((24, 32 + dy), (22, 38 + dy), (23, 44 + dy)),
                ((39, 32 + dy), (41, 38 + dy), (39, 43 + dy)))
    elif hands == "back":                       # hand on the lower back
        arms = (((24, 32 + dy), (21, 37 + dy), (24, 43 + dy)),
                ((39, 32 + dy), (36, 35 + dy), (32, 40 + dy)))
    else:                                       # reaching for the floor
        arms = (((24, 32 + dy), (20, 40 + dy), (18, 52 + dy)),
                ((39, 32 + dy), (41, 38 + dy), (39, 43 + dy)))
    return front_figure(
        dy=dy, feet=feet, arms=arms, eyes="squint", mouth="grit",
        cane=(23, 44 + dy), bag_x=48, bag_y=47)


def row_crouch_down():
    out = []
    for i in range(6):
        dy = (0, 3, 6, 9, 11, 12)[i]
        out.append(crouch_front(dy=dy, hands="cane" if i < 3 else "back",
                                knee_out=(0, 1, 2, 3, 4, 4)[i]))
    return out


def row_crouch_idle_front():
    out = []
    for i in range(6):
        dy = (12, 13, 12, 12, 11, 12)[i]
        out.append(crouch_front(dy=dy, hands="back" if i % 2 else "cane",
                                knee_out=4))
    return out


def row_crouch_idle_back():
    out = []
    for i in range(6):
        dy = (12, 13, 12, 12, 11, 12)[i]
        feet = ((27, GROUND, 0), (36, GROUND, 0))
        arms = (((24, 32 + dy), (21, 38 + dy), (24, 43 + dy)),
                ((39, 32 + dy), (41, 38 + dy), (39, 43 + dy)))
        out.append(back_figure(dy=dy, feet=feet, arms=arms,
                               cane=(24, 43 + dy), bag_y=47))
    return out


def row_crouch_pick_up():
    out = []
    for i in range(8):
        dy = (12, 13, 13, 12, 11, 10, 11, 12)[i]
        hands = "cane" if i < 2 else ("floor" if i < 6 else "back")
        cv = crouch_front(dy=dy, hands=hands, knee_out=4)
        if i in (4, 5):
            cv.rect(24, 58, 30, 61, "trolley_w")     # something on the floor
            cv.s(26, 59, "trolley_r")
            cv.s(28, 60, "trolley_b")
        out.append(cv)
    return out


def row_stand_up():
    out = []
    for i in range(6):
        dy = (12, 10, 7, 4, 1, 0)[i]
        out.append(crouch_front(dy=dy, hands="back", knee_out=(4, 3, 2, 1, 0, 0)[i]))
    return out


# --------------------------------------------------------------------------
# rows — sit
# --------------------------------------------------------------------------
def sit_front(dy=11, knee_lift=(0, 0), arm_mode="knees", drool=False):
    feet = ((28, GROUND, 0), (35, GROUND, 0))
    if arm_mode == "knees":
        arms = (((24, 32 + dy), (27, 38 + dy), (29, 44 + dy)),
                ((39, 32 + dy), (36, 38 + dy), (34, 44 + dy)))
    elif arm_mode == "offer":
        arms = (((24, 32 + dy), (20, 36 + dy), (20, 42 + dy)),
                ((39, 32 + dy), (47, 34 + dy), (51, 36 + dy)))
    elif arm_mode == "crossed":
        arms = (((24, 32 + dy), (29, 36 + dy), (33, 34 + dy)),
                ((39, 32 + dy), (34, 36 + dy), (30, 34 + dy)))
    elif arm_mode == "seeds":
        arms = (((24, 32 + dy), (28, 36 + dy), (30, 41 + dy)),
                ((39, 32 + dy), (38, 37 + dy), (35, 41 + dy)))
    else:
        arms = (((24, 32 + dy), (22, 38 + dy), (22, 43 + dy)),
                ((39, 32 + dy), (41, 38 + dy), (41, 43 + dy)))
    knees = 49 if dy >= 11 else (48 if dy >= 9 else None)
    cv = front_figure(dy=dy, feet=feet, arms=arms, eyes="squint",
                      mouth="flat", cane=(29, 44 + dy) if arm_mode == "knees"
                      else None, bag_x=48, bag_y=50, knees=knees)
    if drool:
        c = cv
        c.s(32, 30 + dy, "white")
        c.s(32, 31 + dy, "cyan")
    return cv


def row_sit_down():
    out = []
    for i in range(6):
        dy = (0, 3, 6, 8, 10, 11)[i]
        out.append(sit_front(dy=dy, arm_mode="knees"))
    return out


def row_sit_front_idle():
    out = []
    for i in range(6):
        dy = 11 + (0, 1, 1, 0, 0, 1)[i]
        out.append(sit_front(dy=dy, arm_mode="knees",
                             knee_lift=((0, 0), (0, 1), (0, 0), (1, 0),
                                        (0, 0), (0, 1))[i]))
    return out


def row_sit_side_idle():
    out = []
    for i in range(6):
        out.append(side_figure(
            dy=9, hip=48, near=(40, 62, 3), far=(33, 62, 3),
            arm_pose=((35, 40), (37, 46), (37, 52)),
            eyes="squint", mouth="flat", cane=(37, 52),
            bag_swing=(0, 1, 0, -1, 0, 0)[i]))
    return out


def row_sit_back_idle():
    out = []
    for i in range(6):
        dy = 11 + (0, 1, 0, 1, 0, 0)[i]
        feet = ((28, GROUND, 0), (35, GROUND, 0))
        arms = (((24, 32 + dy), (22, 38 + dy), (24, 43 + dy)),
                ((39, 32 + dy), (41, 38 + dy), (39, 43 + dy)))
        out.append(back_figure(
            dy=dy, feet=feet, arms=arms, cane=(24, 43 + dy), bag_y=50,
            knees=49 if dy >= 11 else 48,
            head_turn=(0, 1, 0, -1, 0, 0)[i],
            effect=lambda c, i=i: (
                fx_speech(c, 42, 26, 2) if i in (2, 3) else None)))
    return out


def row_sit_scold():
    out = []
    for i in range(6):
        dy = 11 + (0, 1, 1, 0, 1, 0)[i]
        arms = (((24, 32 + dy), (28, 38 + dy), (30, 43 + dy)),
                ((39, 32 + dy), (37, 34 + dy), (34, 26 + dy)))
        out.append(front_figure(
            dy=dy, feet=((28, GROUND, 0), (35, GROUND, 0)), arms=arms,
            eyes="wide", mouth="open", brow=1, bag_y=50, knees=49,
            effect=lambda c: (fx_speech(c, 44, 22, 3), fx_angry(c, 42, 16))))
    return out


def row_sit_eat_seeds():
    out = []
    for i in range(8):
        dy = 11
        cv = sit_front(dy=dy, arm_mode="seeds")
        cv.rect(29, 42, 33, 44, "trolley_w")           # paper cone
        cv.s(30, 43, "trolley_r")
        cv.s(32, 43, "trolley_b")
        fx_seed_shells(cv, 36, 45, i)
        if i in (2, 5):
            cv.s(31, 39, "white")                       # a shell cracked open
        out.append(cv)
    return out


def row_sit_doze():
    out = []
    for i in range(6):
        cv = sit_front(dy=11, arm_mode="knees", drool=(i % 2 == 0))
        fx_z(cv, 43, 26 + (i % 3) * 2)
        out.append(cv)
    return out


def row_sit_offended():
    out = []
    for i in range(6):
        cv = sit_front(dy=11, arm_mode="crossed")
        fx_storm(cv, 20, 14)
        cv.s(39, 30, "eye") if i >= 4 else None
        out.append(cv)
    return out


def row_sit_happy():
    out = []
    for i in range(8):
        jump = (0, 1, 1, 0, 0, 1, 1, 0)[i]
        dy = 11 - jump
        arms = (((24, 32 + dy), (20, 34 + dy), (19, 40 + dy)),
                ((39, 32 + dy), (46, 34 + dy), (48, 38 + dy)))
        cv = front_figure(
            dy=dy, arms=arms, eyes="closed", mouth="smile",
            bag_x=48, bag_y=50, knees=49,
            effect=lambda c, i=i: (
                fx_heart(c, 44, 16),
                fx_sparkle(c, 20, 20) if i % 2 else None))
        out.append(cv)
    return out


# --------------------------------------------------------------------------
# row table
# --------------------------------------------------------------------------
ROWS = [
    ("idle_front", 6.0, row_idle_front),
    ("idle_back", 6.0, row_idle_back),
    ("idle_side", 6.0, row_idle_side),
    ("walk_front", 8.0, row_walk_front),
    ("walk_back", 8.0, row_walk_back),
    ("walk_side", 8.0, row_walk_side),
    ("shove_front", 6.0, row_shove_front),
    ("shove_back", 6.0, row_shove_back),
    ("shove_side", 6.0, row_shove_side),
    ("scold_front", 5.0, row_scold_front),
    ("scold_back", 5.0, row_scold_back),
    ("demand_seat", 5.0, row_demand_seat),
    ("offended", 5.0, row_offended),
    ("stumble", 8.0, row_stumble),
    ("earthquake_react_front", 6.0, row_earthquake_front),
    ("earthquake_react_back", 6.0, row_earthquake_back),
    ("blackout_react", 5.0, row_blackout_react),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle_front", 5.0, row_crouch_idle_front),
    ("crouch_idle_back", 5.0, row_crouch_idle_back),
    ("crouch_pick_up", 8.0, row_crouch_pick_up),
    ("stand_up", 6.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_back_idle", 5.0, row_sit_back_idle),
    ("sit_scold", 5.0, row_sit_scold),
    ("sit_eat_seeds", 6.0, row_sit_eat_seeds),
    ("sit_doze", 4.0, row_sit_doze),
    ("sit_offended", 5.0, row_sit_offended),
    ("sit_happy", 6.0, row_sit_happy),
]

SIGNATURE = "shove"


def main():
    real_export.export("grandmother", ROWS, PAL)
    frames_path = os.path.join(ROOT, "assets", "characters_real", "grandmother",
                               "grandmother_frames.tres")
    import real_loudboy as LB
    LB.add_alias_animations(frames_path, {
        "idle": "idle_front",
        "walk_side_left": "walk_side",
        "shove": "shove_side",
    })
    import gen_real_scenes
    gen_real_scenes.write("grandmother", SIGNATURE)
    import make_gif
    for name, _fps, _fn in ROWS:
        make_gif.build_real("grandmother", name, 4)


if __name__ == "__main__":
    main()
