"""Palette for the generic Almaty commuter (variant C: man with newspaper).

Every material is a *role* ("coat", "pants", "accent"...), not a colour, so a
variant is a six-line swap. This build ships the variant C colourway:

    office worker A    coat #6E7178  pants #3A3E4A  hair #4A4038  accent #23252E
    grocery woman B    coat #4F6B4A  pants #3C4350  hair #5A4030  accent #B8574B
    newspaper man C    coat #7A5B42  pants #46506B  hair #3A3038  accent #C9873F  <- here
    denim girl D       coat #4A5F82  pants #33384A  hair #33292E  accent #D98BA0
    worker E           coat #D96A2B  pants #3B4250  hair #4A3B30  accent #E0C33E
    hoodie teen F      coat #8A8D93  pants #3A3F4C  hair #2E2A30  accent #B23A32
    tracksuit guy G    coat #26262C  pants #26262C  hair #3A3038  accent #E8E6E0
    hijab woman H      coat #C9B79C  pants #4A4450  hair #A98BC0  accent #8E6A86

22 colours: 16 base materials + 6 darkened-hue outline tones.
"""

from art_lib import C

# role -> hex, the six swappable slots first
COLOURWAY = {
    "coat":      "#7A5B42",   # brown jacket
    "coat_hi":   "#96714F",
    "coat_sh":   "#5E4531",
    "pants":     "#46506B",   # navy trousers
    "hair":      "#3A3038",   # short hair + mustache
    "accent":    "#C9873F",   # mustard scarf / button thread
}

PAL_C = {
    # outline tones
    "ol":       "#141420",
    "ol_skin":  "#A5794F",
    "ol_brown": "#4A3320",
    "ol_navy":  "#28304A",
    "ol_paper": "#8C8776",
    # materials
    "skin":     "#E8C39E",
    "skin_sh":  "#C9A077",
    "hair":     COLOURWAY["hair"],
    "coat":     COLOURWAY["coat"],
    "coat_hi":  COLOURWAY["coat_hi"],
    "coat_sh":  COLOURWAY["coat_sh"],
    "shirt":    "#D8D4C8",
    "pants":    COLOURWAY["pants"],
    "pants_sh": "#333A4F",
    "dark":     "#23252E",    # shoes, phone body, cap brim
    "cap":      "#5A4A3A",    # flat cap
    "cap_sh":   "#43372C",
    "paper":    "#E6E2D4",    # newspaper
    "screen":   "#9FD8F0",    # phone glow on the face
    "light":    "#FFE9A8",    # flashlight cone
    "accent":   COLOURWAY["accent"],
    "mouth":    "#8A4A46",
}

OUTLINE_C = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "hair": "ol",
    "coat": "ol_brown", "coat_hi": "ol_brown", "coat_sh": "ol_brown",
    "shirt": "ol_paper", "pants": "ol_navy", "pants_sh": "ol_navy",
    "dark": "ol", "cap": "ol_brown", "cap_sh": "ol_brown",
    "paper": "ol_paper", "screen": "ol", "light": "ol_paper",
    "accent": "ol_brown", "mouth": "ol",
}

LUM_C = {}
for _k, _v in PAL_C.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM_C[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b

# blackout: dim the whole body, the phone screen and the flashlight stay bright
DARK_C = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "hair": "hair",
    "coat": "coat_sh", "coat_hi": "coat", "coat_sh": "coat_sh",
    "shirt": "pants_sh", "pants": "ol_navy", "pants_sh": "ol_navy",
    "dark": "dark", "cap": "cap_sh", "cap_sh": "cap_sh",
    "paper": "pants_sh", "screen": "screen", "light": "light",
    "accent": "coat_sh", "mouth": "mouth", "white": "shirt",
}


def canvas():
    return C(OUTLINE_C, LUM_C, "ol")
