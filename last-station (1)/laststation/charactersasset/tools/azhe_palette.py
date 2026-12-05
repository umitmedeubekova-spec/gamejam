"""Palette + canvas factory for the grandmother (әже).

21 colours: 15 base materials + 6 darkened-hue outline tones.
"""

from art_lib import C

PAL_A = {
    # outline tones
    "ol":       "#141420",   # navy-black   (shoes, buttons, glasses, blue checks)
    "ol_burg":  "#5A1C26",   # dark burgundy (coat, headscarf, bag red)
    "ol_skin":  "#A5794F",   # warm brown    (skin)
    "ol_grey":  "#4A4F5C",   # slate         (white checks, grey hair)
    "ol_green": "#2E4A22",   # dark green    (scarf green, leek)
    "ol_gold":  "#6B4A16",   # dark ochre    (socks, cane, baguette, yellow)
    # base
    "skin":     "#F0CFA8",
    "skin_sh":  "#D2A87E",
    "blush":    "#D98A7A",
    "scarf":    "#C8353A",   # red floral headscarf
    "scarfY":   "#F2C33E",
    "scarfG":   "#3E9B4E",
    "coat":     "#7A2A38",   # burgundy wool coat
    "coat_hi":  "#94374A",
    "coat_sh":  "#551B26",
    "sock":     "#D9C49A",   # beige knitted socks
    "dark":     "#33333C",   # orthopedic shoes, buttons, glasses frames
    "bagR":     "#D64545",   # checkered trolley bag
    "bagB":     "#3D5AA8",
    "white":    "#EDEAE0",   # white checks, grey hair, lens glint, egg
    "wood":     "#A9703F",   # cane, baguette
}

OUTLINE_A = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "blush": "ol_skin",
    "scarf": "ol_burg", "scarfY": "ol_gold", "scarfG": "ol_green",
    "coat": "ol_burg", "coat_hi": "ol_burg", "coat_sh": "ol_burg",
    "sock": "ol_gold", "dark": "ol", "bagR": "ol_burg", "bagB": "ol",
    "white": "ol_grey", "wood": "ol_gold",
}

# blackout: everything sinks into shadow, only the glint stays
DARK_A = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "blush": "ol_burg",
    "scarf": "ol_burg", "scarfY": "ol_gold", "scarfG": "ol_green",
    "coat": "ol_burg", "coat_hi": "coat", "coat_sh": "coat_sh",
    "sock": "ol_gold", "dark": "ol", "bagR": "ol_burg", "bagB": "ol",
    "white": "ol_grey", "wood": "ol_gold",
}

LUM_A = {}
for _k, _v in PAL_A.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM_A[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b


def canvas():
    """A canvas that outlines with her palette."""
    return C(OUTLINE_A, LUM_A, "ol_burg")
