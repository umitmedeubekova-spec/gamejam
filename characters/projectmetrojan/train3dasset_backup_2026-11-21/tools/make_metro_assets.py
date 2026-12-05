#!/usr/bin/env python3
"""Pixel-art environment pack for the Almaty metro (Raiymbek Batyr hall).

Six assets for a 2D top-down 3/4 survival game, drawn on the integer grid with
one fixed 30-colour palette.  No anti-aliasing, no gradients: every pixel is an
exact palette colour, shading is flat in three steps plus highlights, ordered
(Bayer) dithering only on polished stone and on the glossy floor reflections.
Props and signs get a 1 px dark outline; the hall architecture does not.

Output: art/metro_assets_sheet.png (464x372, transparent background).
"""

import math
import os

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "art", "metro_assets_sheet.png")

# ---------------------------------------------------------------------------
# palette: 30 colours
#   cream  3   sand  3   travertine 2   carved gold 4   granite greys 4
#   white 1   rose 3      dark marble 3  tactile 1  pit 1  blue 3  red 1
#   foliage 1
# ---------------------------------------------------------------------------
PAL = {
    "cream_hi": "#FFF7E6",   # vault highlight / lamp glow
    "cream": "#F4E7CD",      # vault body
    "cream_sh": "#DCCBA8",   # vault springing, deep cream shadow
    "sand_hi": "#EBD6AE",    # lit stone edge
    "sand": "#D7BC90",       # sand-beige wall stone
    "sand_sh": "#B99E74",    # wall stone shadow, panel groove
    "trav": "#B1956D",       # travertine tan block
    "trav_sh": "#8F7351",    # travertine seam / shadow
    "gold_hi": "#D6AC62",    # carved ornament highlight
    "gold": "#B78A46",       # carved ornament body
    "gold_sh": "#8E6931",    # carved ornament shadow
    "gold_dk": "#67481F",    # carved ornament deep groove
    "grey_hi": "#DBDBD4",    # pale granite light
    "grey": "#BFBFB7",       # pale granite
    "grey_sh": "#97978F",    # pale granite shadow / seams
    "grey_dk": "#6F6F68",    # deep grey joints
    "white": "#FAFAF4",      # white granite, light strips
    "rose_hi": "#D5A090",    # rose-terracotta lit
    "rose": "#BC8172",       # rose-terracotta granite
    "rose_sh": "#966054",    # rose-terracotta shadow
    "marble_hi": "#8B5445",  # dark red-brown marble, lit
    "marble": "#6A3A31",     # dark red-brown marble
    "marble_dk": "#47241E",  # dark red-brown marble, shadow
    "tactile": "#57574F",    # dark grey tactile strip
    "pit": "#16151A",        # near-black track pit / outline
    "blue_glow": "#A9E8FF",  # screen and map glow
    "blue": "#2E8FC4",       # route-map blue
    "blue_dk": "#1B5C86",    # blue frame / shadow
    "red": "#C8463A",        # target flag
    "leaf": "#5E7C46",       # potted plant foliage
}

RGB = {k: tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
       for k, v in PAL.items()}

BAYER4 = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

# one step down, used to sink the far end of the perspective hall
DIM = {
    "cream_hi": "cream", "cream": "cream_sh", "cream_sh": "sand_hi",
    "sand_hi": "sand", "sand": "sand_sh", "sand_sh": "trav",
    "trav": "trav_sh", "trav_sh": "gold_dk",
    "gold_hi": "gold", "gold": "gold_sh", "gold_sh": "gold_dk",
    "gold_dk": "gold_dk",
    "white": "grey_hi", "grey_hi": "grey", "grey": "grey_sh",
    "grey_sh": "grey_dk", "grey_dk": "pit",
    "rose_hi": "rose", "rose": "rose_sh", "rose_sh": "marble",
    "marble_hi": "marble", "marble": "marble_dk", "marble_dk": "marble_dk",
    "tactile": "grey_dk", "pit": "pit",
    "blue_glow": "blue", "blue": "blue_dk", "blue_dk": "blue_dk",
    "red": "marble", "leaf": "blue_dk",
}


def bay(x, y):
    """Ordered dither threshold in [0, 1)."""
    return (BAYER4[y & 3][x & 3] + 0.5) / 16.0


# ---------------------------------------------------------------------------
# canvas
# ---------------------------------------------------------------------------
class Pic:
    """Sparse integer canvas: (x, y) -> palette key, absent is transparent."""

    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = {}

    # -- writes ------------------------------------------------------------
    def s(self, x, y, col):
        x, y = int(x), int(y)
        if col and 0 <= x < self.w and 0 <= y < self.h:
            self.px[(x, y)] = col

    def g(self, x, y):
        return self.px.get((int(x), int(y)))

    def rect(self, x0, y0, x1, y1, col):
        x0, x1 = sorted((int(x0), int(x1)))
        y0, y1 = sorted((int(y0), int(y1)))
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.s(x, y, col)

    def hline(self, x0, x1, y, col):
        self.rect(x0, y, x1, y, col)

    def vline(self, x, y0, y1, col):
        self.rect(x, y0, x, y1, col)

    def line(self, x0, y0, x1, y1, col):
        x0, y0 = int(round(x0)), int(round(y0))
        x1, y1 = int(round(x1)), int(round(y1))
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

    def poly(self, pts, col):
        """Scanline fill of a convex or simple polygon, pixel centres."""
        ys = [p[1] for p in pts]
        for y in range(int(math.floor(min(ys))), int(math.ceil(max(ys))) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                xa, ya = pts[i]
                xb, yb = pts[(i + 1) % n]
                if abs(ya - yb) < 1e-9:
                    continue
                if min(ya, yb) <= y + 0.5 < max(ya, yb):
                    t = (y + 0.5 - ya) / (yb - ya)
                    xs.append(xa + t * (xb - xa))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                lo = int(math.ceil(xs[i] - 0.5))
                hi = int(math.floor(xs[i + 1] - 0.5))
                for x in range(lo, hi + 1):
                    self.s(x, y, col)

    def disc(self, cx, cy, r, col):
        for y in range(int(cy - r), int(cy + r) + 2):
            for x in range(int(cx - r), int(cx + r) + 2):
                if (x + 0.5 - cx) ** 2 + (y + 0.5 - cy) ** 2 <= r * r:
                    self.s(x, y, col)

    # -- compose -----------------------------------------------------------
    def blit(self, src, dx, dy, clip=None):
        for (x, y), col in src.px.items():
            X, Y = x + dx, y + dy
            if clip is not None:
                cx, cy, cw, ch = clip
                if not (cx <= X < cx + cw and cy <= Y < cy + ch):
                    continue
            self.s(X, Y, col)

    def outline(self, col="pit"):
        """1 px dark outline around the silhouette (props and signs only)."""
        edge = []
        for (x, y) in list(self.px):
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1),
                           (1, 1), (1, -1), (-1, 1), (-1, -1)):
                if (x + dx, y + dy) not in self.px:
                    edge.append((x + dx, y + dy))
        for x, y in edge:
            self.s(x, y, col)

    def image(self):
        img = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        buf = []
        for y in range(self.h):
            for x in range(self.w):
                col = self.px.get((x, y))
                if col is None:
                    buf.append((0, 0, 0, 0))
                else:
                    r, g, b = RGB[col]
                    buf.append((r, g, b, 255))
        img.putdata(buf)
        return img


# ---------------------------------------------------------------------------
# A. platform backdrop, 96 px repeat, front elevation across the track
# ---------------------------------------------------------------------------
def backdrop_tile():
    p = Pic(96, 96)

    # vault edge with a recessed light strip
    p.rect(0, 0, 95, 2, "cream_sh")
    p.hline(0, 95, 3, "cream_hi")
    p.hline(0, 95, 4, "white")
    p.hline(0, 95, 5, "white")
    p.hline(0, 95, 6, "cream_hi")
    p.rect(0, 7, 95, 9, "cream")
    p.rect(0, 10, 95, 11, "cream_sh")

    # carved cornice band
    p.rect(0, 12, 95, 15, "sand_sh")
    p.hline(0, 95, 12, "sand_hi")
    for x in range(96):
        k = (x * 2 + x // 3) % 6
        p.hline(x, x, 13, ("gold", "gold_hi", "sand_sh",
                       "gold_sh", "sand_sh", "gold_hi")[k])
        p.hline(x, x, 14, "gold_sh" if k % 2 else "gold")
    p.hline(0, 95, 15, "trav_sh")
    p.hline(0, 95, 16, "sand_hi")

    # beige wall panels with a diamond lattice relief
    for y in range(17, 69):
        for x in range(96):
            cx = x % 12
            cy = (y - 17) % 17
            d = abs(cx - 5.5) / 5.5 + abs(cy - 8) / 8
            if d > 0.98:
                col = "trav_sh"
            elif d > 0.82:
                col = "sand_sh"
            elif d > 0.30:
                col = "sand"
            else:
                col = "sand_hi"
            p.s(x, y, col)
    p.hline(0, 95, 17, "sand_hi")
    p.hline(0, 95, 68, "trav_sh")

    # skirting
    p.rect(0, 69, 95, 71, "trav_sh")
    p.hline(0, 95, 69, "sand_hi")

    # one carved arch rib per tile
    p.rect(42, 17, 51, 68, "sand")
    p.vline(42, 17, 68, "sand_hi")
    p.vline(51, 17, 68, "trav_sh")
    for y in range(17, 69):
        k = (y * 2 + y // 4) % 6
        for x in (45, 46, 47):
            p.s(x, y, ("gold", "gold_hi", "sand",
                       "gold_sh", "sand", "gold_hi")[(k + x) % 6])
    p.rect(40, 15, 53, 17, "sand_hi")
    p.hline(40, 53, 17, "sand_sh")
    p.rect(41, 66, 52, 68, "sand_sh")

    # travertine pillar fragment
    p.rect(59, 24, 90, 27, "sand_hi")
    p.hline(59, 90, 24, "cream_hi")
    p.hline(59, 90, 27, "sand_sh")
    p.rect(61, 28, 88, 66, "trav")
    for y in range(28, 67):
        band = (y - 28) // 8
        for x in range(61, 89):
            col = "trav"
            if (y - 28) % 8 == 0:
                col = "trav_sh"
            elif (x == 68 + (band % 2) * 7) or (x == 75 + (band % 2) * 6):
                col = "trav_sh"
            elif bay(x, y) < 0.09:
                col = "trav_sh"
            p.s(x, y, col)
    p.vline(61, 28, 66, "sand_hi")
    p.vline(88, 28, 66, "trav_sh")
    p.rect(60, 67, 89, 70, "sand_sh")
    p.hline(60, 89, 67, "sand_hi")

    # blank blue route-map stand on the pillar
    p.rect(63, 31, 85, 51, "blue_dk")
    p.rect(64, 32, 84, 50, "blue")
    p.hline(66, 82, 36, "blue_glow")
    p.hline(66, 76, 40, "blue_glow")
    p.hline(70, 82, 44, "blue_glow")
    p.vline(73, 34, 46, "blue_dk")
    p.s(69, 38, "white")
    p.s(78, 42, "white")
    p.s(74, 47, "white")
    p.hline(64, 66, 32, "blue_glow")
    p.vline(64, 32, 34, "blue_glow")

    # two small wall lamps on the pillar
    for lx in (60, 86):
        p.rect(lx, 43, lx + 2, 44, "cream_hi")
        p.hline(lx, lx + 2, 43, "white")
        p.rect(lx, 45, lx + 2, 47, "gold")
        p.hline(lx, lx + 2, 45, "gold_hi")
        for yy in range(41, 51):
            for xx in range(lx - 2, lx + 5):
                if p.g(xx, yy) == "trav" and bay(xx, yy) < 0.3:
                    p.s(xx, yy, "cream_hi")

    # built-in bench at the base: dark red-brown marble top
    p.rect(54, 57, 92, 59, "marble")
    p.hline(54, 92, 57, "marble_hi")
    p.hline(54, 92, 59, "marble_dk")
    p.hline(54, 92, 60, "marble_dk")
    for lx in (58, 85):
        p.rect(lx, 61, lx + 5, 70, "sand")
        p.hline(lx, lx + 5, 61, "sand_hi")
        p.vline(lx + 5, 61, 70, "sand_sh")
        p.vline(lx, 61, 70, "sand_hi")

    # glossy granite floor: diamonds and checkers, stripe borders
    for y in range(72, 89):
        for x in range(96):
            u = x + (y - 72) * 0.9
            v = x - (y - 72) * 0.9
            iu, iv = int(u // 9), int(v // 9)
            k = (iu * 3 + iv * 5) % 3
            col = ("grey_hi", "grey", "rose_hi")[k]
            fu = u / 9 % 1.0
            fv = v / 9 % 1.0
            du = min(fu, 1 - fu) * 9
            dv = min(fv, 1 - fv) * 9
            if du < 0.45 or dv < 0.45:
                col = "grey_sh"
            if iu % 4 == 0 and du < 0.45:
                col = "white"
            if iv % 4 == 0 and dv < 0.45:
                col = "white"
            p.s(x, y, col)

    # soft dithered reflections of the ceiling strip
    for y in range(74, 87):
        for x in range(96):
            if p.g(x, y) == "grey_sh":
                continue
            if (y in (75, 76, 77) and bay(x, y) < 0.34) or \
               (y in (80, 81) and bay(x, y) < 0.18):
                p.s(x, y, "white" if bay(x + 1, y) < 0.5 else "cream_hi")

    # tactile strip, dark red-brown granite edge, track pit
    p.rect(0, 89, 95, 92, "tactile")
    p.hline(0, 95, 89, "grey_sh")
    for x in range(0, 96, 3):
        for y in (91, 92):
            p.s(x, y, "grey_dk")
    p.rect(0, 93, 95, 94, "marble")
    p.hline(0, 95, 93, "marble_hi")
    p.hline(0, 95, 95, "pit")
    return p


def backdrop():
    tile = backdrop_tile()
    p = Pic(384, 96)
    for i in range(4):
        p.blit(tile, i * 96, 0)
    return p


# ---------------------------------------------------------------------------
# A2. hall perspective, 320x180, one point down the platform
# ---------------------------------------------------------------------------
CX, CY, S, EYE = 155.0, 84.0, 104.0, 0.55
NEAR, FAR = 0.36, 4.00
XL, XR = -1.05, 1.45
VY, VRX, VRY = 0.62, 1.25, 0.38
VAXC = 0.20  # vault crown: half way between the two walls
EDGE0, EDGE1 = 0.72, 0.78
TAC0, TAC1 = 0.58, 0.72
PIT_Y = -0.30
RIBS = (0.95, 2.05, 3.15, 4.12)
STRIP = 0.31


def P(x, y, z):
    """World point -> screen point."""
    return (CX + x * S / z, CY - (y - EYE) * S / z)


def shade_vault(x, y, z, px, py):
    for rz in RIBS:
        dd = z - rz
        if abs(dd) < 0.105:
            if abs(dd) > 0.088:
                return "sand_sh"
            if abs(dd) > 0.072:
                return "sand_hi"
            if abs(dd) > 0.042:
                return "sand"
            u = math.atan2((y - VY) / VRY, (x - VAXC) / VRX)
            ph = int((u * 5.0 + z * 9.0) * 1.6) % 4
            return ("gold", "gold_hi", "gold_sh", "gold")[ph]
    ax = abs(x - VAXC)
    d = abs(ax - STRIP)
    if d < 0.045:
        return "white"
    if d < 0.075:
        return "cream_hi"
    if ax / VRX > 0.88:
        return "cream_sh"
    return "cream"


def shade_wall(y, z, px, py, side="l"):
    col = _wall_colour(y, z, px, py)
    return col if side == "l" else DIM.get(col, col)


def _wall_colour(y, z, px, py):
    if y > 0.545:
        if y > 0.585:
            return "cream_sh"
        k = (int(z * 26) + int(y * 24)) % 4
        return ("gold", "sand_sh", "gold_hi", "sand_sh")[k]
    if y < 0.075:
        if y < -0.02:
            return "pit"
        return "trav_sh" if y < 0.04 else "sand_hi"
    for rz in RIBS:
        dd = z - rz
        if abs(dd) < 0.075:
            if abs(dd) > 0.055:
                return "sand_sh"
            k = (int(y * 28) + int(z * 14)) % 5
            return ("gold", "sand", "gold_hi", "gold_sh", "sand")[k]
    cz = (z + 0.11) % 0.22
    cy = (y - 0.075) % 0.13
    d = abs(cz - 0.11) / 0.11 + abs(cy - 0.065) / 0.065
    if d > 0.94:
        return "trav_sh"
    if d > 0.76:
        return "sand_sh"
    if d > 0.30:
        return "sand"
    return "sand_hi"


def shade_floor(x, z, px, py):
    if x >= TAC0:
        if x > TAC1 - 0.012:
            return "grey_dk"
        if x < TAC0 + 0.010:
            return "grey_sh"
        if z < 3.0 and int(z * 40) % 2 == 0 and int(x * 70) % 2 == 0:
            return "grey_dk"
        return "tactile"
    if x >= EDGE0:
        return "marble_hi" if x > EDGE1 - 0.012 else "marble"
    u = x + z * 0.55
    v = x - z * 0.55
    iu, iv = int(math.floor(u / 0.34)), int(math.floor(v / 0.34))
    k = (iu * 3 + iv * 5) % 3
    col = ("grey_hi", "grey", "rose_hi")[k]
    fu = (u / 0.34) % 1.0
    fv = (v / 0.34) % 1.0
    du = min(fu, 1 - fu) * 0.34
    dv = min(fv, 1 - fv) * 0.34
    seam = 0.016 if z < 2.6 else 0.030
    if du < seam or dv < seam:
        col = "grey_sh"
    if iu % 4 == 0 and du < seam:
        col = "grey_hi"
    if iv % 4 == 0 and dv < seam:
        col = "grey_hi"
    for sx in (VAXC - STRIP, VAXC + STRIP):
        d = abs(x - sx)
        if d < 0.048:
            if d < 0.013:
                return "white"
            if d < 0.027:
                return "cream_hi" if z < 3.2 else "grey_hi"
            if bay(px, py) < 0.30:
                col = "cream_hi"
    if z > 3.0 and 0.0 < x < 0.42 and bay(px, py) < 0.14:
        return "blue_glow"
    return col


def shade_pit(x, z):
    for rx in (0.93, 1.21):
        d = abs(x - rx)
        if d < 0.028:
            return "grey_hi" if d < 0.012 else "grey_sh"
    return "pit"


def shade_end(x, y, px, py):
    if y < 0.05:
        return "marble_dk"
    if y < 0.075:
        return "marble"
    if 0.02 <= x <= 0.34 and 0.30 <= y <= 0.52:
        if x < 0.035 or x > 0.325 or y < 0.315 or y > 0.505:
            return "blue_dk"
        d = max(abs(x - 0.18) / 0.13, abs(y - 0.41) / 0.09)
        if d < 0.35:
            return "white"
        if d < 0.78:
            return "blue_glow"
        return "blue"
    if 0.0 <= x <= 0.36 and 0.28 <= y <= 0.54 and bay(px, py) < 0.22:
        return "blue_glow"
    if y > 0.585:
        return "cream_sh"
    if y > 0.55:
        return ("gold", "gold_dk", "gold_hi", "gold_dk")[int(x * 26) % 4]
    step = int((x + 1.10) / 0.20)
    hg = (0.20, 0.34, 0.26, 0.40, 0.29, 0.36,
          0.22, 0.33, 0.19, 0.27, 0.24)[step % 11]
    if y < hg:
        if y < 0.10:
            return "marble_dk"
        return "gold_sh" if bay(px, py) < 0.65 else "gold_dk"
    sd = math.hypot((x + 0.40) * 1.4, (y - 0.47))
    if sd < 0.070:
        return "gold_hi"
    if sd < 0.100:
        return "gold"
    return "trav_sh" if bay(px, py) < 0.35 else "trav"


def hall():
    p = Pic(320, 180)
    for py in range(180):
        dy = -(py + 0.5 - CY) / S
        for px in range(320):
            dx = (px + 0.5 - CX) / S
            cands = []

            a = (dx / VRX) ** 2 + (dy / VRY) ** 2
            if a > 1e-9:
                b = 2.0 * ((EYE - VY) * dy / (VRY ** 2)
                           - VAXC * dx / (VRX ** 2))
                c = (VAXC / VRX) ** 2 + ((EYE - VY) / VRY) ** 2 - 1.0
                disc = b * b - 4 * a * c
                if disc > 0.0:
                    t = (-b + math.sqrt(disc)) / (2 * a)
                    if t > NEAR:
                        yy = EYE + dy * t
                        if yy >= VY and abs(dx * t - VAXC) <= VRX:
                            cands.append((t, "vault"))

            if dy < -1e-6:
                t = -EYE / dy
                if t > NEAR and XL <= dx * t <= EDGE1:
                    cands.append((t, "floor"))
                t = (PIT_Y - EYE) / dy
                if t > NEAR and EDGE1 < dx * t <= XR:
                    cands.append((t, "pit"))

            if dx < -1e-6:
                t = XL / dx
                if t > NEAR:
                    yy = EYE + dy * t
                    if 0.0 <= yy <= VY:
                        cands.append((t, "lwall"))

            if dx > 1e-6:
                t = XR / dx
                if t > NEAR:
                    yy = EYE + dy * t
                    if PIT_Y <= yy <= VY:
                        cands.append((t, "rwall"))
                t = EDGE1 / dx
                if t > NEAR:
                    yy = EYE + dy * t
                    if PIT_Y <= yy <= 0.0:
                        cands.append((t, "edge"))

            xx, yy = dx * FAR, EYE + dy * FAR
            if XL <= xx <= XR and PIT_Y <= yy <= VY:
                cands.append((FAR, "end"))

            if not cands:
                continue
            z, sid = min(cands)
            x = dx * z
            y = EYE + dy * z

            if sid == "vault":
                col = shade_vault(x, y, z, px, py)
            elif sid == "lwall":
                col = shade_wall(y, z, px, py, "l")
            elif sid == "rwall":
                col = shade_wall(y, z, px, py, "r")
            elif sid == "floor":
                col = shade_floor(x, z, px, py)
            elif sid == "pit":
                col = shade_pit(x, z)
            elif sid == "edge":
                col = "marble_hi" if y > -0.012 else "marble_dk"
            else:
                col = shade_end(x, y, px, py)

            if sid != "end":
                if z >= 3.95:
                    col = DIM.get(col, col)
                elif z > 3.35 and bay(px, py) < (z - 3.35) / 0.6:
                    col = DIM.get(col, col)
            p.s(px, py, col)
    return p


def hall_details(p):
    # small pillar by the end wall
    z0 = FAR - 0.16
    p.poly([P(-0.66, 0, z0), P(-0.56, 0, z0),
            P(-0.56, 0.56, z0), P(-0.66, 0.56, z0)], "trav")
    b = P(-0.56, 0, z0)
    c = P(-0.56, 0.56, z0)
    p.line(b[0], b[1], c[0], c[1], "trav_sh")
    a = P(-0.66, 0, z0)
    d = P(-0.66, 0.56, z0)
    p.line(a[0], a[1], d[0], d[1], "sand_hi")

    # travertine pillar on the left, tile seams
    x0, x1 = -0.99, -0.60
    z0, z1 = 1.05, 1.45
    top = 0.72
    p.poly([P(x1, 0, z0), P(x1, 0, z1), P(x1, top, z1), P(x1, top, z0)],
           "trav_sh")
    p.poly([P(x0, 0, z0), P(x1, 0, z0), P(x1, top, z0), P(x0, top, z0)],
           "trav")
    for i in range(1, 5):
        yy = top * i / 5.0
        p.line(P(x0, yy, z0)[0], P(x0, yy, z0)[1],
               P(x1, yy, z0)[0], P(x1, yy, z0)[1], "trav_sh")
    for i in range(0, 5):
        xx = x0 + (x1 - x0) * (0.5 if i % 2 else 0.66)
        y0 = top * i / 5.0
        y1 = top * (i + 1) / 5.0
        p.line(P(xx, y0, z0)[0], P(xx, y0, z0)[1],
               P(xx, y1, z0)[0], P(xx, y1, z0)[1], "trav_sh")
    p.line(P(x0, top, z0)[0], P(x0, top, z0)[1],
           P(x1, top, z0)[0], P(x1, top, z0)[1], "sand_hi")
    p.line(P(x0, 0, z0)[0], P(x0, 0, z0)[1],
           P(x1, 0, z0)[0], P(x1, 0, z0)[1], "sand_hi")

    # carved ornament band across the shaft
    for i, yy in enumerate((0.245, 0.275, 0.305)):
        col = "gold_hi" if i == 0 else "gold"
        a0 = P(x0 + 0.02, yy, z0)
        a1 = P(x1 - 0.02, yy, z0)
        p.line(a0[0], a0[1], a1[0], a1[1], col)

    # blank blue route-map stand on the front face
    ax0 = int(round(P(-0.93, 0, z0)[0]))
    ax1 = int(round(P(-0.67, 0, z0)[0]))
    ay1 = int(round(P(0, 0.52, z0)[1]))
    ay0 = int(round(P(0, 0.34, z0)[1]))
    p.rect(ax0, ay1, ax1, ay0, "blue_dk")
    p.rect(ax0 + 1, ay1 + 1, ax1 - 1, ay0 - 1, "blue")
    p.hline(ax0 + 2, ax1 - 2, ay1 + 3, "blue_glow")
    p.hline(ax0 + 2, ax0 + 6, ay1 + 5, "blue_glow")
    p.hline(ax0 + 5, ax1 - 3, ay1 + 7, "blue_glow")
    p.s(ax0 + 4, ay1 + 9, "white")
    p.s(ax1 - 4, ay1 + 9, "white")

    # two small brass wall lamps
    for lx in (-0.91, -0.69):
        lxp = int(round(P(lx, 0, z0)[0]))
        lyp = int(round(P(0, 0.60, z0)[1]))
        p.rect(lxp - 1, lyp - 2, lxp + 1, lyp, "cream_hi")
        p.hline(lxp - 1, lxp + 1, lyp - 2, "white")
        p.rect(lxp - 1, lyp + 1, lxp + 1, lyp + 2, "gold")
        for yy in range(lyp - 4, lyp + 4):
            for xx in range(lxp - 3, lxp + 4):
                if p.g(xx, yy) == "trav" and bay(xx, yy) < 0.35:
                    p.s(xx, yy, "cream_hi")

    # built-in bench: dark red-brown marble seat on a beige stone base
    bx0, bx1 = -1.04, -0.55
    bz0, bz1 = 0.86, 1.02
    seat, under = 0.210, 0.172
    for lx in (bx0 + 0.05, bx1 - 0.17):
        p.poly([P(lx, 0, bz0), P(lx + 0.12, 0, bz0),
                P(lx + 0.12, under, bz0), P(lx, under, bz0)], "sand")
        p.line(P(lx + 0.115, 0, bz0)[0], P(lx + 0.115, 0, bz0)[1],
               P(lx + 0.115, under, bz0)[0], P(lx + 0.115, under, bz0)[1],
               "sand_sh")
    p.poly([P(bx1, under, bz0), P(bx1, under, bz1),
            P(bx1, seat, bz1), P(bx1, seat, bz0)], "marble_dk")
    p.poly([P(bx0, under, bz0), P(bx1, under, bz0),
            P(bx1, seat, bz0), P(bx0, seat, bz0)], "marble")
    p.poly([P(bx0, seat, bz0), P(bx1, seat, bz0),
            P(bx1, seat, bz1), P(bx0, seat, bz1)], "marble_hi")
    p.line(P(bx0, seat, bz0)[0], P(bx0, seat, bz0)[1],
           P(bx1, seat, bz0)[0], P(bx1, seat, bz0)[1], "marble_hi")
    p.line(P(bx0, under, bz0)[0], P(bx0, under, bz0)[1],
           P(bx1, under, bz0)[0], P(bx1, under, bz0)[1], "marble_dk")


def hall_scene():
    p = hall()
    hall_details(p)
    return p


# ---------------------------------------------------------------------------
# B. station name plaque, 96x24, blank plate
# ---------------------------------------------------------------------------
def ram_horn(p, ox, oy, flip=False):
    pts = set()
    for i in range(120):
        t = i / 120.0 * 2.05 * math.pi
        r = 0.55 + 0.72 * t
        x, y = r * math.cos(t), r * math.sin(t)
        pts.add((round(x), round(y)))
        pts.add((round(x * 1.14), round(y * 1.14)))
    for x, y in pts:
        inner = abs(x) + abs(y) < 5
        p.s(ox + (-x if flip else x), oy + y,
            "gold_hi" if inner else "gold")


def plaque():
    p = Pic(96, 24)
    p.rect(0, 0, 95, 23, "pit")
    p.rect(1, 1, 94, 22, "sand")
    p.hline(1, 94, 1, "sand_hi")
    p.vline(1, 1, 22, "sand_hi")
    p.hline(1, 94, 22, "sand_sh")
    p.vline(94, 1, 22, "sand_sh")
    p.rect(4, 3, 91, 20, "gold_dk")
    for y in range(4, 20):
        for x in range(5, 91):
            if x in (5, 90) or y in (4, 19):
                p.s(x, y, ("gold", "gold_hi", "gold_sh")[(x + y) % 3])
    p.rect(7, 6, 88, 17, "cream")
    p.hline(7, 88, 17, "cream_sh")
    p.vline(88, 6, 17, "cream_sh")
    ram_horn(p, 13, 12)
    ram_horn(p, 83, 12, flip=True)
    return p


# ---------------------------------------------------------------------------
# C. HUD map icon, three 24x24 states in a row
# ---------------------------------------------------------------------------
def hud_symbol(p, ox, state):
    muted = state == "normal"
    arch = "sand_sh" if muted else "sand_hi"
    goldc = "gold_sh" if muted else "gold"
    goldhi = "gold_sh" if muted else "gold_hi"
    dia = "rose_sh" if muted else "rose_hi"
    dia_hi = "rose_sh" if muted else "rose"
    ol = "marble_dk" if muted else "pit"

    def span(y):
        if y <= 4:
            return 10, 13
        if y == 5:
            return 9, 14
        if y == 6:
            return 8, 15
        if y == 7:
            return 7, 16
        if y == 8:
            return 6, 17
        return 5, 18

    arch_cells = set()
    for y in range(4, 18):
        lo, hi = span(y)
        for x in range(lo, hi + 1):
            arch_cells.add((x, y))
    for y in range(6, 17):
        lo, hi = span(y)
        for x in range(lo + 3, hi - 2):
            arch_cells.discard((x, y))

    dia_cells = set()
    for y in range(17, 23):
        if y == 17:
            lo, hi = 11, 11
        elif y == 18:
            lo, hi = 9, 13
        elif y == 19:
            lo, hi = 7, 15
        elif y == 20:
            lo, hi = 9, 13
        elif y == 21:
            lo, hi = 10, 12
        else:
            lo, hi = 11, 11
        for x in range(lo, hi + 1):
            dia_cells.add((x, y))

    shape = arch_cells | dia_cells
    for (x, y) in arch_cells:
        edge = any((x + dx, y + dy) not in shape
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            p.s(ox + x, y, ol)
        elif y in (10, 13) or y in (7, 15):
            p.s(ox + x, y, goldc)
        elif (x, y) in ((6, 11), (6, 14), (17, 11), (17, 14)):
            p.s(ox + x, y, goldhi)
        else:
            p.s(ox + x, y, arch)

    for (x, y) in dia_cells:
        edge = any((x + dx, y + dy) not in shape
                   for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
        if edge:
            p.s(ox + x, y, ol)
        elif (x + y) % 5 == 0:
            p.s(ox + x, y, dia_hi)
        else:
            p.s(ox + x, y, dia)

    if not muted:
        for (x, y) in shape:
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if (x + dx, y + dy) not in shape:
                    p.s(ox + x + dx, y + dy, "blue_glow")
    if state == "target":
        p.rect(ox + 19, 0, ox + 20, 6, "grey_hi")
        p.rect(ox + 20, 0, ox + 23, 3, "red")
        p.hline(ox + 20, ox + 23, 4, "marble_dk")


def hud_icons():
    p = Pic(72, 24)
    p.blit(_hud_cell("normal"), 0, 0)
    p.blit(_hud_cell("current"), 24, 0)
    p.blit(_hud_cell("target"), 48, 0)
    return p


def _hud_cell(state):
    cell = Pic(24, 24)
    hud_symbol(cell, 0, state)
    return cell


# ---------------------------------------------------------------------------
# D. props, eight 32x32 cells in a row
# ---------------------------------------------------------------------------
def prop_bench():
    p = Pic(32, 32)
    p.rect(4, 13, 27, 16, "marble")
    p.hline(4, 27, 13, "marble_hi")
    p.hline(4, 27, 16, "marble_dk")
    p.hline(5, 26, 17, "trav_sh")
    p.rect(5, 18, 26, 19, "sand_sh")
    for lx in (6, 14, 22):
        p.rect(lx, 20, lx + 3, 26, "sand")
        p.vline(lx, 20, 26, "sand_hi")
        p.vline(lx + 3, 20, 26, "sand_sh")
    p.outline()
    return p


def prop_bin():
    p = Pic(32, 32)
    p.rect(8, 9, 23, 11, "sand")
    p.hline(8, 23, 9, "sand_hi")
    p.hline(8, 23, 11, "sand_sh")
    p.rect(9, 12, 22, 26, "grey")
    p.hline(9, 22, 12, "grey_hi")
    p.vline(9, 12, 26, "grey_hi")
    p.vline(22, 12, 26, "grey_sh")
    p.hline(9, 22, 26, "grey_dk")
    for x in range(10, 22):
        for y in range(13, 26):
            if x % 3 == 0:
                p.s(x, y, "grey_hi")
            elif x % 3 == 2:
                p.s(x, y, "grey_sh")
    p.rect(12, 15, 19, 16, "pit")
    p.outline()
    return p


def prop_pylon():
    p = Pic(32, 32)
    p.rect(9, 6, 22, 27, "trav")
    p.rect(9, 6, 22, 8, "sand_hi")
    p.hline(9, 22, 8, "sand_sh")
    p.vline(9, 9, 26, "sand_hi")
    p.vline(22, 9, 26, "trav_sh")
    p.rect(7, 27, 24, 28, "trav_sh")
    p.rect(12, 11, 19, 22, "gold_sh")
    p.hline(12, 19, 11, "gold_hi")
    p.hline(12, 19, 22, "gold_dk")
    for y in range(13, 22, 2):
        p.hline(12, 19, y, "gold")
        p.s(15, y, "gold_hi")
        p.s(16, y, "gold_hi")
    p.outline()
    return p


def prop_kiosk():
    p = Pic(32, 32)
    p.rect(5, 12, 26, 27, "cream")
    p.hline(5, 26, 12, "cream_hi")
    p.hline(5, 26, 26, "cream_sh")
    p.hline(5, 26, 27, "cream_sh")
    p.rect(4, 10, 27, 12, "sand")
    p.hline(4, 27, 10, "sand_hi")
    p.hline(4, 27, 12, "sand_sh")
    p.rect(3, 5, 28, 9, "blue")
    for x in range(3, 29, 4):
        p.vline(x, 5, 8, "blue_dk")
        p.vline(x + 1, 5, 8, "blue_dk")
    p.hline(3, 28, 5, "blue_glow")
    for x in range(3, 29, 2):
        p.s(x, 10, "blue")
    p.rect(9, 14, 17, 21, "blue_dk")
    p.rect(10, 15, 16, 20, "blue")
    p.hline(10, 16, 15, "blue_glow")
    p.outline()
    return p


def prop_lamp():
    p = Pic(32, 32)
    p.rect(5, 16, 11, 17, "gold")
    p.vline(5, 18, 23, "gold_sh")
    p.rect(4, 23, 6, 25, "gold_dk")
    p.rect(11, 16, 12, 17, "gold_hi")
    p.rect(13, 9, 22, 16, "cream_hi")
    p.hline(13, 22, 9, "white")
    p.hline(13, 22, 16, "cream")
    p.vline(13, 9, 16, "white")
    p.vline(22, 9, 16, "cream")
    p.rect(12, 17, 23, 18, "gold")
    p.hline(12, 23, 17, "gold_hi")
    p.outline()
    for y in range(19, 25):
        half = 5 + (y - 19) * 2
        for x in range(17 - half, 17 + half):
            if p.g(x, y) is None and (x + y) % 2 == 0:
                p.s(x, y, "cream_hi" if y % 2 else "cream")
    return p


def prop_stand():
    p = Pic(32, 32)
    p.rect(15, 13, 17, 26, "grey")
    p.vline(15, 13, 26, "grey_hi")
    p.vline(17, 13, 26, "grey_sh")
    p.rect(9, 27, 23, 28, "grey_dk")
    p.rect(4, 3, 28, 16, "blue_dk")
    p.rect(5, 4, 27, 15, "blue")
    p.hline(5, 27, 4, "blue_glow")
    p.vline(5, 4, 15, "blue_glow")
    p.hline(5, 27, 15, "blue_dk")
    p.outline()
    return p


def prop_plant():
    p = Pic(32, 32)
    for cx, cy, r in ((11, 9, 6), (17, 7, 6), (22, 10, 5), (8, 13, 5),
                      (15, 13, 6), (21, 15, 4), (12, 17, 5), (18, 18, 5)):
        p.disc(cx + 0.5, cy + 0.5, r, "leaf")
    for y in range(2, 22):
        for x in range(4, 29):
            if p.g(x, y) == "leaf" and bay(x, y) < 0.12:
                p.s(x, y, "blue_dk")
    for pt in ((10, 7), (17, 5), (23, 9)):
        p.s(pt[0], pt[1], "sand_hi")
    p.rect(9, 20, 22, 21, "sand_sh")
    p.rect(9, 21, 22, 27, "sand")
    p.hline(10, 21, 24, "sand_sh")
    p.vline(9, 21, 27, "sand_hi")
    p.vline(22, 21, 27, "sand_sh")
    p.hline(9, 22, 27, "sand_sh")
    p.outline()
    return p


def prop_pillar():
    p = Pic(32, 32)
    p.rect(8, 6, 23, 27, "trav")
    for x, y in ((8, 6), (9, 5), (10, 6), (15, 4), (16, 5),
                 (20, 6), (21, 5), (22, 6)):
        p.rect(x, y, x, 6, "trav")
    for i, y in enumerate(range(6, 28, 6)):
        p.hline(8, 23, y, "trav_sh")
        p.vline(13 + (i % 2) * 6, y, min(y + 5, 27), "trav_sh")
    p.vline(8, 6, 27, "sand_hi")
    p.vline(23, 6, 27, "trav_sh")
    p.rect(10, 13, 21, 16, "gold_sh")
    p.hline(10, 21, 13, "gold_hi")
    for x in range(11, 21, 2):
        p.vline(x, 14, 15, "gold")
    p.outline()
    return p


def props():
    p = Pic(256, 32)
    makers = (prop_bench, prop_bin, prop_pylon, prop_kiosk,
              prop_lamp, prop_stand, prop_plant, prop_pillar)
    for i, make in enumerate(makers):
        p.blit(make(), i * 32, 0)
    return p


# ---------------------------------------------------------------------------
# E. door light spill, 64x96
# ---------------------------------------------------------------------------
def door_spill():
    p = Pic(64, 96)
    for y in range(96):
        t = y / 95.0
        half = 18 + int(t * 6) * 2
        for x in range(32 - half, 32 + half):
            dx = abs(x - 31.5) / 32.0
            edge = min(x - (32 - half), (32 + half - 1) - x)
            if edge < 3 and bay(x, y) < (0.85 if edge == 0 else 0.5):
                continue
            if dx > 0.90 and bay(x, y) < 0.5:
                continue
            lvl = 1.04 - 1.05 * t
            if lvl > 0.72:
                p.s(x, y, "blue_glow" if bay(x + 1, y) < 0.10 else "white")
            elif lvl > 0.46:
                p.s(x, y, "cream_hi")
            elif lvl > 0.22:
                p.s(x, y, "cream")
            elif lvl > 0.10 and bay(x, y) < 0.5:
                p.s(x, y, "cream_sh")
    return p


# ---------------------------------------------------------------------------
# sheet
# ---------------------------------------------------------------------------
def sheet():
    p = Pic(464, 372)
    p.blit(backdrop(), 16, 16)
    p.blit(hall_scene(), 16, 128)
    p.blit(door_spill(), 352, 128)
    p.blit(plaque(), 352, 240)
    p.blit(hud_icons(), 352, 280)
    p.blit(props(), 16, 324)
    return p


def main():
    img = sheet().image()
    art = os.path.dirname(OUT)
    os.makedirs(art, exist_ok=True)
    img.save(OUT)
    print("wrote %s at %dx%d" % (OUT, img.width, img.height))
    # The game loads the pieces on their own instead of cutting the atlas at
    # runtime, so the sheet stays the reference and these are the files in use.
    pieces = (("backdrop", backdrop()), ("hall", hall_scene()),
              ("plaque", plaque()), ("hud_map", hud_icons()),
              ("props", props()), ("door_spill", door_spill()))
    for name, pic in pieces:
        path = os.path.join(art, name + ".png")
        pic.image().save(path)
        print("wrote %s at %dx%d" % (path, pic.w, pic.h))


if __name__ == "__main__":
    main()
