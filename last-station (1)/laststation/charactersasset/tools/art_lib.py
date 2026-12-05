"""Pixel-art primitives for the Almaty-metro student sprite sheet.

Everything is drawn on a strict 32x40 integer grid with a 22-colour palette.
No anti-aliasing, no gradients, no blending: every write is an exact palette
colour, the only post-process is a 1 px darkened-hue outline.
"""

W, H = 32, 40

# --------------------------------------------------------------------------
# palette: 22 colours = 17 base + 5 darkened-hue outline tones
# --------------------------------------------------------------------------
PAL = {
    # outline tones (darkened hue of the local colour, never pure black)
    "ol":       "#141420",   # navy-black  (hair, hoodie, headphones, pants shade)
    "ol_skin":  "#8A6750",   # warm brown   (skin)
    "ol_red":   "#6E1E1E",   # dark red     (sneakers, mouth)
    "ol_olive": "#333A1C",   # dark olive   (backpack, gold)
    "ol_grey":  "#4A4F5C",   # slate        (pants, soles, white)
    # base
    "hair":     "#262436",
    "skin":     "#EFD3B0",
    "skin_sh":  "#D2A982",
    "bags":     "#8C6A96",
    "hoodie":   "#2F3C79",
    "hoodie_hi": "#45549E",
    "hoodie_sh": "#222B55",
    "pants":    "#6C7385",
    "red":      "#E23B33",
    "sole":     "#F4F1E6",
    "olive":    "#78853F",
    "olive_sh": "#545E2A",
    "hp":       "#1E202B",
    "cyan":     "#3FE9F2",
    "gold":     "#F3C24E",
    "white":    "#FFFFFF",
    "mouth":    "#8E3A44",
}

# outline colour per material -> "darkened hue of the local colour"
OUTLINE_OF = {
    "hair": "ol", "skin": "ol_skin", "skin_sh": "ol_skin", "bags": "ol",
    "mouth": "ol_red", "hoodie": "ol", "hoodie_hi": "ol", "hoodie_sh": "ol",
    "pants": "ol_grey", "red": "ol_red", "sole": "ol_grey", "olive": "ol_olive",
    "olive_sh": "ol_olive", "hp": "ol", "cyan": "ol", "gold": "ol_olive",
    "white": "ol_grey",
}

# emergency-red / blackout variant: dim every surface one step
DIM = {
    "skin": "skin_sh", "hoodie": "hoodie_sh", "hoodie_hi": "hoodie",
    "pants": "ol_grey", "sole": "pants", "olive": "olive_sh", "white": "pants",
    "red": "ol_red", "gold": "ol_olive", "bags": "bags", "mouth": "mouth",
    "hair": "hair", "olive_sh": "olive_sh", "hp": "hp", "hoodie_sh": "hoodie_sh",
    "cyan": "cyan", "skin_sh": "skin_sh",
}

# blackout variant: everything drops two steps, only the LEDs keep glowing
DARK = {
    "skin": "ol_skin", "skin_sh": "ol_skin", "hoodie": "hoodie_sh",
    "hoodie_hi": "hoodie", "hoodie_sh": "hoodie_sh", "pants": "ol_grey",
    "sole": "pants", "olive": "olive_sh", "olive_sh": "olive_sh",
    "red": "ol_red", "white": "pants", "gold": "ol_olive", "hair": "hair",
    "hp": "hp", "bags": "bags", "mouth": "mouth", "cyan": "cyan",
}

RGB = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) for k, v in PAL.items()}
LUM = {k: 0.299 * r + 0.587 * g + 0.114 * b for k, (r, g, b) in RGB.items()}


class C:
    """Pixel canvas: (x, y) -> palette key.

    The outline pass needs a per-material outline table and luminance table;
    they default to this sheet's palette but can be swapped per character.
    """

    def __init__(self, out_map=None, lum=None, fallback="ol", w=None, h=None):
        self.d = {}
        self.out_map = OUTLINE_OF if out_map is None else out_map
        self.lum = LUM if lum is None else lum
        self.fallback = fallback
        self.cw = W if w is None else w
        self.ch = H if h is None else h

    # -- writes ------------------------------------------------------------
    def s(self, x, y, col):
        x, y = int(x), int(y)
        if 0 <= x < self.cw and 0 <= y < self.ch:
            self.d[(x, y)] = col

    def g(self, x, y):
        return self.d.get((int(x), int(y)))

    def rect(self, x0, y0, x1, y1, col):
        x0, x1 = sorted((int(x0), int(x1)))
        y0, y1 = sorted((int(y0), int(y1)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.s(x, y, col)

    def h(self, x0, x1, y, col):
        self.rect(x0, y, x1, y, col)

    def v(self, x, y0, y1, col):
        self.rect(x, y0, x, y1, col)

    def line(self, x0, y0, x1, y1, col):
        x0, y0, x1, y1 = int(x0), int(y0), int(x1), int(y1)
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.s(x0, y0, col)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def thick(self, x0, y0, x1, y1, col):
        self.line(x0, y0, x1, y1, col)
        self.line(x0 + 1, y0, x1 + 1, y1, col)

    # -- transforms --------------------------------------------------------
    def blank(self):
        return C(self.out_map, self.lum, self.fallback, self.cw, self.ch)

    def shift(self, dx, dy):
        out = self.blank()
        for (x, y), c in self.d.items():
            out.s(x + dx, y + dy, c)
        return out

    def remap(self, table):
        out = self.blank()
        for (x, y), c in self.d.items():
            out.s(x, y, table.get(c, c))
        return out

    def dim(self):
        return self.remap(DIM)

    def darken(self):
        return self.remap(DARK)

    def mirror(self):
        out = self.blank()
        for (x, y), c in self.d.items():
            out.s(self.cw - 1 - x, y, c)
        return out

    # -- 1 px outline in a darkened hue of the local colour ----------------
    def outline(self):
        src = dict(self.d)
        out = self.blank()
        for (x, y), c in src.items():
            out.s(x, y, c)
        weight = {}
        for (x, y), c in src.items():
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if dx == 0 and dy == 0:
                        continue
                    nx, ny = x + dx, y + dy
                    if (nx, ny) in src or not (0 <= nx < self.cw and 0 <= ny < self.ch):
                        continue
                    w = weight.setdefault((nx, ny), {})
                    w[c] = w.get(c, 0) + (2 if (dx == 0 or dy == 0) else 1)
        for (nx, ny), cols in weight.items():
            # strongest neighbour wins; ties go to the darker material
            best = max(cols.items(), key=lambda kv: (kv[1], -self.lum[kv[0]]))[0]
            out.s(nx, ny, self.out_map.get(best, self.fallback))
        return out


# --------------------------------------------------------------------------
# effects
# --------------------------------------------------------------------------
def fx_sweat(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")
    c.s(x, y + 2, "white")


def fx_steam(c, x, y, n=2, col="white"):
    # ragged little cloud, not a square block
    c.s(x, y, col)
    c.s(x + 1, y + 1, col)
    if n > 1:
        c.s(x - 1, y + 1, col)
        c.s(x + 1, y - 1, col)
        c.s(x, y + 2, col)
    if n > 2:
        c.s(x + 2, y, col)
        c.s(x - 1, y - 1, col)
        c.s(x, y - 2, col)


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


def fx_heart(c, x, y, col="red"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x, y + 1, col)
    c.s(x + 1, y + 1, col)
    c.s(x + 2, y + 1, col)
    c.s(x + 1, y + 2, col)


def fx_z(c, x, y, col="white"):
    c.h(x, x + 4, y, col)
    c.h(x + 3, x + 4, y + 1, col)
    c.h(x + 2, x + 3, y + 2, col)
    c.h(x, x + 1, y + 3, col)
    c.h(x, x + 4, y + 4, col)


def fx_motion(c, x, y, n=2, col="white"):
    for i in range(n):
        c.h(x + i * 2, x + i * 2 + 1, y + i, col)


def fx_dust(c, x, y, col="white"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x + 1, y - 1, col)


def fx_warn(c, x, y, col="red"):
    c.s(x, y, col)
    c.s(x, y + 1, col)
    c.s(x, y + 3, col)


def fx_confetti(c, pts):
    for (x, y, col) in pts:
        c.s(x, y, col)
