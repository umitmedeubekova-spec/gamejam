"""Palette + canvas factory for the crying toddler.

22 colours: 16 base materials + 6 darkened-hue outline tones.
"""

from art_lib import C

PAL_T = {
    # outline tones
    "ol":        "#141420",   # navy-black   (eyes, pompom shade)
    "ol_skin":   "#A5794F",   # warm brown   (skin, cheeks)
    "ol_yellow": "#7A5A10",   # burnt yellow (snowsuit)
    "ol_red":    "#6E1E1E",   # dark red     (mittens, mouth)
    "ol_blue":   "#223A5E",   # deep blue    (boots, tears, pole)
    "ol_fur":    "#4A3524",   # dark brown   (ushanka fur)
    # base
    "fur":       "#A8764A",
    "fur_sh":    "#7B5330",
    "pom":       "#EDE6D8",   # pompoms + zipper pull
    "skin":      "#F6D2AE",
    "skin_sh":   "#DFAF88",
    "cheek":     "#EF8E8E",   # rosy 2x2 cheeks
    "eye":       "#2A2438",
    "suit":      "#FFD43B",   # bright yellow padded snowsuit
    "suit_hi":   "#FFE884",
    "suit_sh":   "#E0A81E",
    "mitten":    "#E23B33",
    "boot":      "#4E7FC4",
    "boot_sh":   "#2F5A94",
    "cyan":      "#8FF3FF",   # tears
    "white":     "#FFFFFF",
    "mouth":     "#7A2B33",
}

OUTLINE_T = {
    "fur": "ol_fur", "fur_sh": "ol_fur", "pom": "ol_fur",
    "skin": "ol_skin", "skin_sh": "ol_skin", "cheek": "ol_skin",
    "eye": "ol",
    "suit": "ol_yellow", "suit_hi": "ol_yellow", "suit_sh": "ol_yellow",
    "mitten": "ol_red", "mouth": "ol_red",
    "boot": "ol_blue", "boot_sh": "ol_blue",
    "cyan": "ol_blue", "white": "ol_blue",
}

LUM_T = {}
for _k, _v in PAL_T.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM_T[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b

# blackout: only the wet eyes glow and the yellow suit still catches red light
DARK_T = {
    "fur": "fur_sh", "fur_sh": "fur_sh", "pom": "fur_sh",
    "skin": "ol_skin", "skin_sh": "ol_skin", "cheek": "ol_skin",
    "eye": "white",                       # the only thing still shining
    "suit": "ol_yellow", "suit_hi": "ol_yellow", "suit_sh": "ol_yellow",
    "mitten": "ol_red", "mouth": "mouth",
    "boot": "boot_sh", "boot_sh": "boot_sh",
    "cyan": "cyan", "white": "cyan",
}


def canvas():
    return C(OUTLINE_T, LUM_T, "ol")
