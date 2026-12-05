"""Realistic pixel-art palette for the 64 x 64 human base.

25 colours: 4 shade levels on the big materials, small features for faces.
Muted, desaturated, light from the top-left.
"""

from art_lib import C

PAL_H = {
    # outline tones (only the silhouette is outlined; forms are shaded)
    "ol":       "#101018",
    "ol_skin":  "#5C4030",
    "ol_cloth": "#1B2338",
    # skin
    "skin":     "#DFB08A",
    "skin_sh":  "#BE8B64",
    "skin_dk":  "#9C6C4B",
    "skin_hi":  "#EFCBA8",
    # hair / eyes / mouth
    "hair":     "#2A2126",
    "hair_sh":  "#181316",
    "hair_hi":  "#3B3038",
    "eye":      "#14111A",
    "white":    "#F1EEE6",
    "mouth":    "#9A6157",
    # navy hoodie, 4 levels
    "hoodie":    "#2B3559",
    "hoodie_hi": "#3D4A75",
    "hoodie_sh": "#1E2642",
    "hoodie_dk": "#151B31",
    # jeans, 3 levels
    "jeans":    "#46536B",
    "jeans_hi": "#5A6B85",
    "jeans_sh": "#2F394B",
    # shoes
    "shoe":     "#D9D6CD",
    "shoe_sh":  "#A8A59B",
    "sole":     "#7C7972",
    # backpack
    "bag":      "#4A5233",
    "bag_sh":   "#333A22",
    "bag_hi":   "#5C6640",
    # metal + LED accents
    "metal":    "#8B939B",
    "cyan":     "#45CFE0",
    "dark":     "#1A1B22",   # phone body, deep shadow
}

OUTLINE_H = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "skin_dk": "ol_skin",
    "skin_hi": "ol_skin",
    "hair": "ol", "hair_sh": "ol", "hair_hi": "ol", "eye": "ol", "white": "ol",
    "mouth": "ol_skin",
    "hoodie": "ol_cloth", "hoodie_hi": "ol_cloth", "hoodie_sh": "ol_cloth",
    "hoodie_dk": "ol_cloth",
    "jeans": "ol_cloth", "jeans_hi": "ol_cloth", "jeans_sh": "ol_cloth",
    "shoe": "ol_cloth", "shoe_sh": "ol_cloth", "sole": "ol",
    "bag": "ol", "bag_sh": "ol", "bag_hi": "ol",
    "metal": "ol", "cyan": "ol", "dark": "ol",
}

LUM_H = {}
for _k, _v in PAL_H.items():
    _r, _g, _b = (int(_v[i:i + 2], 16) for i in (1, 3, 5))
    LUM_H[_k] = 0.299 * _r + 0.587 * _g + 0.114 * _b


def canvas():
    return C(OUTLINE_H, LUM_H, "ol", w=64, h=64)


# --------------------------------------------------------------------------
# The rest of the realistic cast reuses the same key names, so one set of
# parts draws every character; only the colours and the rig metrics change.
# --------------------------------------------------------------------------
PAL_COMMUTER = {
    "ol": "#101018", "ol_skin": "#5A4030", "ol_cloth": "#181C26",
    "skin": "#D9A276", "skin_sh": "#B87E55", "skin_dk": "#95603C",
    "skin_hi": "#EDBE96",
    "hair": "#2B2420", "hair_sh": "#181410", "hair_hi": "#3D342C",
    "eye": "#14111A", "white": "#F1EEE6", "mouth": "#8F5A4F",
    "hoodie": "#4A4232", "hoodie_hi": "#5F5540", "hoodie_sh": "#332C20",
    "hoodie_dk": "#241F16",                       # brown overcoat
    "jeans": "#4A4E55", "jeans_hi": "#5E636B", "jeans_sh": "#33363B",
    "shoe": "#6A5942", "shoe_sh": "#4C4031", "sole": "#2E2820",
    "bag": "#5A4A34", "bag_sh": "#3D3223", "bag_hi": "#6E5B40",
    "metal": "#9AA0A6", "cyan": "#45CFE0", "dark": "#1A1B22",
    "hat": "#8A7550", "hat_hi": "#A08A62", "hat_sh": "#5F5137",   # flat cap
    "scarf": "#6B3B3B", "scarf_sh": "#4E2A2A", "scarf_hi": "#855050",
    "paper": "#E6E2D6", "paper_sh": "#C2BEB2",
}

PAL_OLD = {
    "ol": "#141018", "ol_skin": "#5A4234", "ol_cloth": "#231D26",
    "skin": "#D9B49A", "skin_sh": "#BC947A", "skin_dk": "#9E7A62",
    "skin_hi": "#EFD2B8",
    "hair": "#8E8A88", "hair_sh": "#6A6664", "hair_hi": "#A9A6A3",
    "eye": "#14111A", "white": "#F1EEE6", "mouth": "#8E5A52",
    "hoodie": "#48424F", "hoodie_hi": "#5C5666", "hoodie_sh": "#332E3A",
    "hoodie_dk": "#221E27",                       # long charcoal coat
    "jeans": "#3B3446", "jeans_hi": "#4B4258", "jeans_sh": "#282232",
    "shoe": "#4A3B33", "shoe_sh": "#332822", "sole": "#211A16",
    "bag": "#6E5A3E", "bag_sh": "#4C3D28", "bag_hi": "#846C4A",
    "metal": "#9AA0A6", "cyan": "#45CFE0", "dark": "#1A1B22",
    "scarf": "#A0505C", "scarf_sh": "#7A3A44", "scarf_hi": "#B86874",
    "shawl": "#A08C70", "shawl_sh": "#7A6A52", "shawl_hi": "#BBA684",
    "glasses": "#C9A54E",
}

PAL_BOY = {
    "ol": "#101018", "ol_skin": "#5A4030", "ol_cloth": "#161B2A",
    "skin": "#E8B489", "skin_sh": "#C89066", "skin_dk": "#A7724C",
    "skin_hi": "#F6CDA4",
    "hair": "#2A2126", "hair_sh": "#181316", "hair_hi": "#3B3038",
    "eye": "#14111A", "white": "#F1EEE6", "mouth": "#9A5E52",
    "hoodie": "#3A5E86", "hoodie_hi": "#4C76A3", "hoodie_sh": "#284361",
    "hoodie_dk": "#1B2E43",                       # blue puffer jacket
    "jeans": "#333A4C", "jeans_hi": "#434C62", "jeans_sh": "#232936",
    "shoe": "#D9D6CD", "shoe_sh": "#A8A59B", "sole": "#7C7972",
    "bag": "#D8A62E", "bag_sh": "#A67C1E", "bag_hi": "#EDBD4C",  # yellow pack
    "metal": "#9AA0A6", "cyan": "#45CFE0", "dark": "#1A1B22",
    "hat": "#B4463C", "hat_hi": "#CC5A4E", "hat_sh": "#8A3029",   # red cap
}

PAL_TOT = {
    "ol": "#101018", "ol_skin": "#5A4030", "ol_cloth": "#14232A",
    "skin": "#EFC09B", "skin_sh": "#CF9C76", "skin_dk": "#AE7C58",
    "skin_hi": "#FBD9B6",
    "hair": "#4A3A2E", "hair_sh": "#2E241C", "hair_hi": "#5E4A3A",
    "eye": "#14111A", "white": "#F1EEE6", "mouth": "#A5605A",
    "hoodie": "#2F7A80", "hoodie_hi": "#3F979D", "hoodie_sh": "#215A5F",
    "hoodie_dk": "#164246",                       # teal snowsuit
    "jeans": "#B4535A", "jeans_hi": "#C96970", "jeans_sh": "#8C3D44",
    "shoe": "#6E5540", "shoe_sh": "#513E2E", "sole": "#38291E",
    "bag": "#B4535A", "bag_sh": "#8C3D44", "bag_hi": "#C96970",
    "metal": "#9AA0A6", "cyan": "#45CFE0", "dark": "#1A1B22",
    "hat": "#D8CBAE", "hat_hi": "#EADFC6", "hat_sh": "#A99C80",   # fur ushanka
}


def outline_map(pal):
    """Outline each key by material: skin under skin, hair/features under ol."""
    out = {}
    for key in pal:
        if key.startswith("ol"):
            continue
        if key.startswith("skin"):
            out[key] = "ol_skin"
        elif key == "mouth":
            out[key] = "ol_skin"
        elif key in ("hair", "hair_sh", "hair_hi", "eye", "white", "dark",
                     "metal", "glasses", "paper", "paper_sh"):
            out[key] = "ol"
        else:
            out[key] = "ol_cloth"
    return out


def lum_map(pal):
    lum = {}
    for key, val in pal.items():
        r, g, b = (int(val[i:i + 2], 16) for i in (1, 3, 5))
        lum[key] = 0.299 * r + 0.587 * g + 0.114 * b
    return lum


def canvas_for(pal):
    return C(outline_map(pal), lum_map(pal), "ol", w=64, h=64)
