"""Palette for the 56 px realistic crowd base (variant C: newspaper man).

Same role-named slots as the 32 x 40 crowd sheet, redrawn at the realistic
scale: brown jacket, navy trousers, flat cap, mustard accent.  Every material
is a role, so a colourway is the six-line COLOURWAY swap.

32 colours: 26 base + 6 darkened-hue outline tones.
"""

from art_lib import C

COLOURWAY = {
    "coat":      "#7A5B42",   # brown jacket
    "coat_hi":   "#96714F",
    "coat_sh":   "#5E4531",
    "pants":     "#46506B",   # navy trousers
    "hair":      "#3A3038",   # receding hair + mustache
    "accent":    "#C9873F",   # mustard scarf / button thread
}

PAL = {
    # outline tones (darkened hue of the local colour, never pure black)
    "ol":       "#141420",
    "ol_skin":  "#5A4030",
    "ol_brown": "#3A2A1C",
    "ol_navy":  "#232A40",
    "ol_paper": "#8C8776",
    # skin, light from the top-left
    "skin":     "#D9A87C",
    "skin_sh":  "#B9875C",
    "skin_dk":  "#9A6A45",
    "skin_hi":  "#EDC8A2",
    # hair, eyes, mouth
    "hair":     COLOURWAY["hair"],
    "hair_sh":  "#241F25",
    "hair_hi":  "#4E4149",
    "eye":      "#14111A",
    "white":    "#F2EFE7",
    "mouth":    "#8F5A4F",
    # coat, 4 levels
    "coat":     COLOURWAY["coat"],
    "coat_hi":  COLOURWAY["coat_hi"],
    "coat_sh":  COLOURWAY["coat_sh"],
    "coat_dk":  "#46331F",
    # shirt + trousers
    "shirt":    "#D8D4C8",
    "shirt_sh": "#B4B0A4",
    "pants":    COLOURWAY["pants"],
    "pants_sh": "#333A50",
    # shoes, flat cap
    "shoe":     "#2E2A28",
    "shoe_sh":  "#1E1B1A",
    "sole":     "#413A32",
    "cap":      "#6B5741",
    "cap_hi":   "#81694F",
    "cap_sh":   "#4A3A2B",
    # newspaper, phone glow, flashlight cone
    "paper":    "#E6E2D4",
    "paper_sh": "#C2BDAE",
    "screen":   "#9FD8F0",
    "screen_hi": "#D8F2FF",
    "light":    "#FFE9A8",
    # hardware
    "accent":   COLOURWAY["accent"],
    "glasses":  "#A8863F",
    "metal":    "#9AA0A6",
    "bag":      "#4A4038",
    "bag_sh":   "#332C25",
    "dark":     "#23252E",
}

OUT = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "skin_dk": "ol_skin",
    "skin_hi": "ol_skin", "mouth": "ol_skin",
    "hair": "ol", "hair_sh": "ol", "hair_hi": "ol", "eye": "ol",
    "white": "ol", "metal": "ol", "glasses": "ol", "dark": "ol",
    "bag": "ol", "bag_sh": "ol",
    "coat": "ol_brown", "coat_hi": "ol_brown", "coat_sh": "ol_brown",
    "coat_dk": "ol_brown", "cap": "ol_brown", "cap_hi": "ol_brown",
    "cap_sh": "ol_brown", "accent": "ol_brown",
    "shirt": "ol_paper", "shirt_sh": "ol_paper",
    "paper": "ol_paper", "paper_sh": "ol_paper",
    "screen": "ol", "screen_hi": "ol_paper", "light": "ol_paper",
    "pants": "ol_navy", "pants_sh": "ol_navy",
    "shoe": "ol", "shoe_sh": "ol", "sole": "ol",
}

LUM = {}
for _k, _v in PAL.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b

# blackout: the whole commuter drops one step, phone and torch stay bright
DIM = {
    "skin": "skin_sh", "skin_sh": "skin_dk", "skin_dk": "skin_dk",
    "skin_hi": "skin_sh", "mouth": "mouth",
    "hair": "hair_sh", "hair_sh": "hair_sh", "hair_hi": "hair",
    "eye": "eye", "white": "shirt_sh",
    "coat": "coat_sh", "coat_hi": "coat", "coat_sh": "coat_dk",
    "coat_dk": "coat_dk",
    "shirt": "shirt_sh", "shirt_sh": "shirt_sh",
    "pants": "pants_sh", "pants_sh": "pants_sh",
    "shoe": "shoe_sh", "shoe_sh": "shoe_sh", "sole": "shoe_sh",
    "cap": "cap_sh", "cap_hi": "cap", "cap_sh": "cap_sh",
    "paper": "paper_sh", "paper_sh": "paper_sh",
    "accent": "coat_sh", "glasses": "paper_sh", "metal": "metal",
    "bag": "bag_sh", "bag_sh": "bag_sh", "dark": "dark",
    "screen": "screen", "screen_hi": "screen_hi", "light": "light",
}


def canvas():
    return C(OUT, LUM, "ol", w=64, h=64)


def dim(cv):
    return cv.remap(DIM)
