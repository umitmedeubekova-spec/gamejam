"""Palette + canvas factory for the schoolboy with the giant speaker.

22 colours: 16 base materials + 6 darkened-hue outline tones.
"""

from art_lib import C

PAL_B = {
    # outline tones
    "ol":        "#141420",   # navy-black  (cap, hair, grill, soles)
    "ol_skin":   "#A5794F",   # warm brown  (skin)
    "ol_orange": "#7A3A10",   # burnt orange (hoodie)
    "ol_jean":   "#3A4C6B",   # slate blue  (jeans, white)
    "ol_green":  "#2E7A22",   # dark neon   (speaker, laces, rings)
    "ol_cyan":   "#176B70",   # deep cyan   (equalizer, sound arcs)
    # base
    "skin":      "#F2C9A0",
    "skin_sh":   "#D6A276",
    "cap":       "#23222E",
    "hair":      "#2A2634",
    "orange":    "#F2722B",
    "orange_hi": "#FF9A55",
    "orange_sh": "#C2521A",
    "jean":      "#9CC0E0",
    "jean_sh":   "#6E93B8",
    "white":     "#F4F4F0",
    "green":     "#5CF23C",
    "green_sh":  "#2FB81B",
    "cyan":      "#4FE7F0",
    "dark":      "#1A1A22",
    "mouth":     "#9B4A50",
    "red":       "#E23B33",
}

OUTLINE_B = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "cap": "ol", "hair": "ol",
    "orange": "ol_orange", "orange_hi": "ol_orange", "orange_sh": "ol_orange",
    "jean": "ol_jean", "jean_sh": "ol_jean", "white": "ol_jean",
    "green": "ol_green", "green_sh": "ol_green", "cyan": "ol_cyan",
    "dark": "ol", "mouth": "ol", "red": "ol",
}

LUM_B = {}
for _k, _v in PAL_B.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM_B[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b

# blackout: only the equalizer stays lit
DARK_B = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "cap": "cap", "hair": "hair",
    "orange": "orange_sh", "orange_hi": "orange", "orange_sh": "orange_sh",
    "jean": "ol_jean", "jean_sh": "ol_jean", "white": "ol_jean",
    "green": "green_sh", "green_sh": "green_sh", "cyan": "cyan",
    "dark": "dark", "mouth": "mouth", "red": "ol",
}


def canvas():
    return C(OUTLINE_B, LUM_B, "ol")
