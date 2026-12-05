"""Body parts for the metro student. All coordinates are absolute pixels."""

from art_lib import C, fx_steam


# ==========================================================================
# HEAD
# ==========================================================================
def _tufts(c, x, y, level):
    base = ((x + 2, y - 1), (x + 5, y - 1), (x + 9, y - 1), (x + 12, y - 1),
            (x + 7, y - 2), (x + 11, y - 2))
    extra1 = ((x + 1, y - 1), (x + 4, y - 2), (x + 13, y - 1), (x + 8, y - 3),
              (x + 2, y - 3))
    extra2 = ((x + 3, y - 3), (x + 6, y - 2), (x + 12, y - 3), (x + 13, y - 2),
              (x + 0, y - 2))
    pts = list(base)
    if level >= 1:
        pts += list(extra1)
    if level >= 2:
        pts += list(extra2)
    for px, py in pts:
        c.s(px, py, "hair")


def _eye(c, cx, y, style):
    """cx = left column of a 2 px wide eye, y = top row."""
    if style == "half":            # tired, heavy lid
        c.s(cx, y, "skin_sh")
        c.s(cx + 1, y, "skin_sh")
        c.h(cx, cx + 1, y + 1, "hair")
    elif style == "closed":
        c.h(cx - 1, cx + 1, y + 1, "hair")
    elif style == "shut":          # squeezed ^ ^
        c.s(cx - 1, y + 1, "hair")
        c.s(cx, y, "hair")
        c.s(cx + 1, y + 1, "hair")
    elif style == "open":
        c.rect(cx, y, cx + 1, y + 1, "hair")
        c.s(cx, y, "white")
    elif style == "wide":          # panicked, mostly sclera
        c.rect(cx - 1, y, cx + 1, y + 1, "white")
        c.s(cx, y, "hair")
        c.s(cx, y + 1, "hair")
        c.s(cx - 1, y + 1, "mouth")
    elif style == "twitch":
        c.s(cx - 1, y + 1, "hair")
        c.s(cx, y, "hair")
        c.s(cx + 1, y + 1, "hair")
        c.s(cx + 2, y, "hair")
    elif style == "blank":         # thousand-yard stare
        c.h(cx - 1, cx + 1, y + 1, "hair")
        c.s(cx, y + 1, "hair")
    elif style == "sparkle":
        c.rect(cx, y, cx + 1, y + 1, "hair")
        c.s(cx, y, "white")
        c.s(cx + 1, y + 1, "white")
    elif style == "sleepy":
        c.h(cx, cx + 1, y + 1, "hair")
        c.s(cx + 1, y, "hair")


def _mouth(c, x, y, style):
    mx = x + 6
    if style == "flat":
        c.h(mx, mx + 1, y, "mouth")
    elif style == "small":
        c.s(mx, y, "mouth")
    elif style == "clench":
        c.h(mx - 1, mx + 2, y, "mouth")
        c.h(mx, mx + 1, y, "white")
    elif style == "smile":
        c.h(mx - 1, mx + 2, y, "mouth")
        c.h(mx, mx + 1, y, "mouth")
        c.s(mx - 2, y - 1, "mouth")
        c.s(mx + 3, y - 1, "mouth")
    elif style == "grin":
        c.h(mx - 2, mx + 3, y, "mouth")
        c.h(mx - 1, mx + 2, y, "white")
        c.h(mx, mx + 1, y + 1, "mouth")
    elif style == "open":
        c.rect(mx - 1, y, mx + 1, y + 1, "mouth")
        c.h(mx - 1, mx + 1, y, "white")
    elif style == "shout":
        c.rect(mx - 2, y - 1, mx + 2, y + 2, "mouth")
        c.h(mx - 1, mx + 1, y, "white")
        c.h(mx - 2, mx + 2, y - 1, "mouth")
    elif style == "wavy":
        c.s(mx - 1, y, "mouth")
        c.s(mx, y + 1, "mouth")
        c.s(mx + 1, y, "mouth")
        c.s(mx + 2, y + 1, "mouth")
    elif style == "bite":
        c.rect(mx - 1, y, mx + 1, y + 1, "mouth")
        c.s(mx - 1, y, "white")
    elif style == "exhale":
        c.rect(mx - 1, y, mx + 1, y + 1, "mouth")
        c.h(mx - 1, mx + 1, y + 1, "mouth")


def head_front(c, x, y, eyes=("half", "half"), mouth="flat", led="cyan",
               cups=True, hair=0, stubble=True, sweat=False, band=True,
               dfx=None):
    """14 px wide, 12 px tall face block, top-left at (x, y)."""
    hr = "hair"
    # skull + hair cap
    c.h(x + 4, x + 9, y + 0, hr)
    c.h(x + 2, x + 11, y + 1, hr)
    c.h(x + 0, x + 13, y + 2, hr)
    c.h(x + 0, x + 13, y + 3, hr)
    # face oval
    rows = {4: (2, 11), 5: (1, 12), 6: (1, 12), 7: (0, 13), 8: (1, 12),
            9: (1, 11), 10: (2, 10), 11: (4, 8)}
    for r, (a, b) in rows.items():
        c.h(x + a, x + b, y + r, "skin")
    # sideburns / back hair at the temples
    for r in (4, 5, 6):
        c.s(x + 0, y + r, hr)
        c.s(x + 13, y + r, hr)
    # ragged fringe
    c.h(x + 1, x + 3, y + 4, hr)
    c.s(x + 4, y + 4, hr)
    c.s(x + 10, y + 4, hr)
    c.s(x + 11, y + 4, hr)
    c.h(x + 9, x + 13, y + 5, hr)
    c.s(x + 12, y + 6, hr)

    # headphone band (arc over the hair) with cyan glow at the ends
    if band:
        c.h(x + 3, x + 10, y + 1, "hp")
        c.s(x + 2, y + 2, "hp")
        c.s(x + 11, y + 2, "hp")
        c.h(x + 1, x + 2, y + 3, "hp")
        c.h(x + 11, x + 12, y + 3, "hp")
        c.h(x + 1, x + 2, y + 2, "cyan")
        c.h(x + 11, x + 12, y + 2, "cyan")

    _tufts(c, x, y, hair)

    # eyes / bags / nose / mouth
    _eye(c, x + 3, y + 6, eyes[0])
    _eye(c, x + 9, y + 6, eyes[1])
    c.s(x + 3, y + 8, "bags")
    c.s(x + 4, y + 8, "bags")
    c.s(x + 9, y + 8, "bags")
    c.s(x + 10, y + 8, "bags")
    c.s(x + 6, y + 8, "skin_sh")
    _mouth(c, x, y + 9, mouth)
    if stubble:
        c.s(x + 3, y + 10, "skin_sh")
        c.s(x + 9, y + 10, "skin_sh")
        c.h(x + 6, x + 7, y + 11, "skin_sh")

    if cups:
        for cx0 in (x - 3, x + 14):
            c.rect(cx0, y + 5, cx0 + 2, y + 10, "hp")
            c.s(cx0, y + 5, "hp")
            if led:
                _led_ring(c, cx0, y + 7, led)
        c.s(x - 1, y + 4, "hp")
        c.s(x + 14, y + 4, "hp")

    if sweat:
        c.s(x - 4, y + 3, "white")
        c.s(x - 4, y + 4, "white")
        c.s(x - 3, y + 5, "white")
    if dfx:
        dfx(c, x, y)
    return c


def _led_ring(c, cx, ry, led):
    if led == "dim":                      # half-dead battery
        c.s(cx + 1, ry + 1, "cyan")
        return
    c.h(cx, cx + 2, ry, led)
    c.s(cx, ry + 1, led)
    c.s(cx + 2, ry + 1, led)
    c.h(cx, cx + 2, ry + 2, led)


def head_side(c, x, y, eye="half", mouth="flat", led="cyan", cup=True,
              hair=0, sweat=False, dfx=None):
    """12 px wide profile facing right, top-left at (x, y)."""
    hr = "hair"
    c.h(x + 3, x + 8, y + 0, hr)
    c.h(x + 1, x + 9, y + 1, hr)
    c.h(x + 0, x + 10, y + 2, hr)
    c.h(x + 0, x + 10, y + 3, hr)
    # back-of-head mass
    for r in range(4, 10):
        c.h(x + 0, x + 2, y + r, hr)
    # face
    c.h(x + 4, x + 10, y + 4, "skin")
    c.h(x + 3, x + 10, y + 5, "skin")
    c.h(x + 3, x + 11, y + 6, "skin")
    c.h(x + 3, x + 11, y + 7, "skin")
    c.h(x + 3, x + 11, y + 8, "skin")
    c.h(x + 4, x + 10, y + 9, "skin")
    c.h(x + 5, x + 9, y + 10, "skin")
    c.h(x + 6, x + 8, y + 11, "skin")
    # nose
    c.s(x + 12, y + 7, "skin")
    c.s(x + 11, y + 8, "skin_sh")
    # jaw stubble
    c.s(x + 5, y + 9, "skin_sh")
    c.s(x + 8, y + 9, "skin_sh")
    # fringe hanging over the brow
    c.h(x + 1, x + 4, y + 4, hr)
    c.h(x + 4, x + 6, y + 5, hr)
    c.s(x + 7, y + 5, hr)
    c.h(x + 0, x + 1, y + 1, hr)
    _tufts_side(c, x, y, hair)

    # eye (profile)
    if eye == "half":
        c.s(x + 7, y + 6, "skin_sh")
        c.s(x + 8, y + 6, "skin_sh")
        c.h(x + 7, x + 8, y + 7, "hair")
    elif eye == "closed":
        c.h(x + 7, x + 8, y + 7, "hair")
    elif eye == "shut":
        c.s(x + 7, y + 8, "hair")
        c.s(x + 8, y + 6, "hair")
        c.s(x + 9, y + 7, "hair")
    elif eye == "wide":
        c.rect(x + 7, y + 6, x + 8, y + 7, "white")
        c.s(x + 8, y + 7, "hair")
        c.s(x + 7, y + 6, "mouth")
    elif eye == "open":
        c.rect(x + 7, y + 6, x + 8, y + 7, "hair")
        c.s(x + 7, y + 6, "white")
    elif eye == "sparkle":
        c.rect(x + 7, y + 6, x + 8, y + 7, "hair")
        c.s(x + 7, y + 6, "white")
        c.s(x + 8, y + 7, "white")
    # bag
    c.s(x + 7, y + 8, "bags")
    c.s(x + 8, y + 8, "bags")

    _mouth_side(c, x, y + 9, mouth)

    if cup:
        c.rect(x + 1, y + 5, x + 4, y + 10, "hp")
        if led:
            c.h(x + 2, x + 4, y + 7, led)
            c.s(x + 2, y + 8, led)
            c.s(x + 2, y + 7, "hp")
        # band stub going back over the skull
        c.h(x + 1, x + 8, y + 2, "hp")
        c.h(x + 2, x + 9, y + 1, "hp")
        c.s(x + 1, y + 2, "cyan")
        c.s(x + 2, y + 1, "cyan")
    if sweat:
        c.s(x + 10, y + 3, "white")
        c.s(x + 11, y + 3, "white")
        c.s(x + 11, y + 4, "white")
    if dfx:
        dfx(c, x, y)
    return c


def _tufts_side(c, x, y, level):
    pts = [(x - 1, y + 2), (x - 1, y + 4), (x + 2, y - 1), (x + 6, y - 1),
           (x + 0, y - 1), (x - 2, y + 3)]
    if level >= 1:
        pts += [(x - 1, y + 0), (x + 5, y - 2), (x - 2, y + 5), (x + 9, y - 1)]
    if level >= 2:
        pts += [(x - 2, y - 1), (x + 3, y - 2), (x - 3, y + 4), (x + 7, y - 2)]
    for px, py in pts:
        c.s(px, py, "hair")


def _mouth_side(c, x, y, style):
    mx = x + 8
    if style == "flat":
        c.h(mx, mx + 1, y, "mouth")
    elif style == "small":
        c.s(mx, y, "mouth")
    elif style == "clench":
        c.h(mx - 1, mx + 2, y, "mouth")
        c.h(mx, mx + 1, y, "white")
    elif style == "smile":
        c.h(mx, mx + 1, y, "mouth")
        c.s(mx + 2, y - 1, "mouth")
    elif style == "grin":
        c.h(mx - 1, mx + 1, y, "mouth")
        c.h(mx, mx + 1, y, "white")
    elif style == "open":
        c.rect(mx, y, mx + 1, y + 1, "mouth")
        c.h(mx, mx + 1, y, "white")
    elif style == "shout":
        c.rect(mx - 1, y - 1, mx + 1, y + 1, "mouth")
        c.h(mx - 1, mx + 1, y - 1, "white")
    elif style == "wavy":
        c.s(mx, y, "mouth")
        c.s(mx + 1, y + 1, "mouth")
        c.s(mx + 2, y, "mouth")
    elif style == "bite":
        c.rect(mx, y, mx + 1, y + 1, "mouth")
        c.s(mx, y, "white")
    elif style == "exhale":
        c.rect(mx, y, mx + 1, y + 1, "mouth")


def head_back(c, x, y, led="cyan", hair=0, cups=True, dfx=None):
    """13 px wide back of head, top-left at (x, y)."""
    hr = "hair"
    c.h(x + 3, x + 9, y + 0, hr)
    c.h(x + 1, x + 11, y + 1, hr)
    c.h(x + 0, x + 12, y + 2, hr)
    c.h(x + 0, x + 12, y + 3, hr)
    for r in range(4, 10):
        c.h(x + 0, x + 12, y + r, hr)
    c.h(x + 1, x + 11, y + 10, hr)
    c.h(x + 3, x + 9, y + 11, hr)
    # a couple of hair strand highlights / nape
    c.h(x + 2, x + 4, y + 8, "ol")
    c.s(x + 8, y + 5, "ol")
    c.h(x + 5, x + 8, y + 9, "ol")
    # band across the crown (glows cyan when seen from above)
    c.h(x + 2, x + 10, y + 1, "hp")
    c.h(x + 4, x + 8, y + 1, "cyan")
    c.s(x + 1, y + 2, "hp")
    c.s(x + 11, y + 2, "hp")
    _tufts(c, x, y, hair)
    if cups:
        for cx0 in (x - 3, x + 13):
            c.rect(cx0, y + 5, cx0 + 2, y + 10, "hp")
            if led:
                _led_ring(c, cx0, y + 7, led)
        c.s(x - 1, y + 4, "hp")
        c.s(x + 13, y + 4, "hp")
    if dfx:
        dfx(c, x, y)
    return c


# ==========================================================================
# TORSO
# ==========================================================================
def torso_front(c, x0, y0, h=10, logo=True, straps=True, peek=True,
                loose_strap=True, keychain=True):
    c.rect(x0, y0, x0 + 11, y0 + h - 1, "hoodie")
    c.h(x0 + 1, x0 + 9, y0, "hoodie_hi")
    c.h(x0, x0 + 10, y0 + h - 1, "hoodie_sh")
    c.v(x0 + 11, y0 + 1, y0 + h - 1, "hoodie_sh")
    c.h(x0 + 3, x0 + 8, y0, "hoodie_sh")          # collar
    c.s(x0 + 1, y0 + 1, "hoodie_hi")
    c.h(x0 + 4, x0 + 6, y0 + 6, "hoodie_sh")      # fold
    c.s(x0 + 9, y0 + 5, "hoodie_sh")
    c.s(x0 + 2, y0 + 7, "hoodie_sh")
    if logo:
        c.h(x0 + 4, x0 + 7, y0 + 2, "sole")
        c.h(x0 + 5, x0 + 6, y0 + 3, "sole")
        c.s(x0 + 5, y0 + 4, "sole")
    if peek:
        c.v(x0 - 1, y0 + 1, y0 + h - 2, "olive")
        c.v(x0 + 12, y0 + 1, y0 + h - 2, "olive")
        c.s(x0 + 12, y0 + h - 2, "olive_sh")
    if straps:
        c.rect(x0 + 2, y0, x0 + 3, y0 + 6, "olive")
        c.v(x0 + 3, y0, y0 + 6, "olive_sh")
        c.rect(x0 + 8, y0, x0 + 9, y0 + 6, "olive")
        c.v(x0 + 9, y0, y0 + 6, "olive_sh")
    if loose_strap and h >= 9:
        c.s(x0 + 1, y0 + 5, "olive_sh")
        c.s(x0 + 1, y0 + 6, "olive_sh")
        c.s(x0 + 1, y0 + 7, "olive_sh")
        c.s(x0 + 2, y0 + 8, "olive_sh")
    if keychain:
        c.s(x0 + 12, y0 + h, "gold")
        c.s(x0 + 12, y0 + h + 1, "gold")
        c.s(x0 + 12, y0 + h + 2, "olive_sh")
    return c


def torso_side(c, x0, y0, h=10, logo=False, strap_hand=False):
    """11 px wide profile torso, chest facing right."""
    c.rect(x0, y0, x0 + 10, y0 + h - 1, "hoodie")
    c.h(x0 + 1, x0 + 8, y0, "hoodie_hi")
    c.h(x0, x0 + 9, y0 + h - 1, "hoodie_sh")
    c.v(x0 + 10, y0 + 1, y0 + h - 1, "hoodie_sh")
    c.h(x0 + 7, x0 + 10, y0, "hoodie_sh")
    c.h(x0 + 2, x0 + 5, y0 + 5, "hoodie_sh")
    c.s(x0 + 8, y0 + 6, "hoodie_sh")
    if logo:
        c.s(x0 + 6, y0 + 2, "sole")
        c.s(x0 + 7, y0 + 3, "sole")
    return c


def torso_back(c, x0, y0, h=10):
    c.rect(x0, y0, x0 + 11, y0 + h - 1, "hoodie")
    c.h(x0 + 1, x0 + 9, y0, "hoodie_hi")
    c.h(x0, x0 + 10, y0 + h - 1, "hoodie_sh")
    c.v(x0 + 11, y0 + 1, y0 + h - 1, "hoodie_sh")
    return c


def backpack(c, x0, y0, w=10, h=11, flip=False):
    """Overstuffed olive backpack: rounded, flat 2-tone, buckle, keychain."""
    c.rect(x0 + 1, y0, x0 + w - 2, y0 + h - 1, "olive")
    c.rect(x0, y0 + 1, x0 + w - 1, y0 + h - 2, "olive")
    # shade the lower right
    c.h(x0 + 1, x0 + w - 2, y0 + h - 1, "olive_sh")
    c.v(x0 + w - 1, y0 + 2, y0 + h - 2, "olive_sh")
    c.h(x0 + 1, x0 + w - 3, y0 + h - 2, "olive_sh")
    # bulging lid flap
    c.h(x0 + 1, x0 + w - 2, y0 + 2, "olive_sh")
    c.h(x0 + 2, x0 + w - 3, y0 + 3, "olive_sh")
    c.s(x0 + 1, y0 + 3, "olive_sh")
    # front pocket seam
    c.h(x0 + 2, x0 + w - 4, y0 + h - 3, "olive_sh")
    # top handle
    c.s(x0 + 3, y0 - 1, "olive_sh")
    c.s(x0 + 4, y0 - 1, "olive")
    c.s(x0 + 5, y0 - 1, "olive_sh")
    # buckles
    c.s(x0 + 2, y0 + 4, "gold")
    c.s(x0 + w - 3, y0 + 4, "gold")
    # dangling keychain
    kx = x0 + w if not flip else x0 - 1
    c.s(kx, y0 + h - 2, "gold")
    c.s(kx, y0 + h - 1, "gold")
    c.s(kx, y0 + h, "cyan")
    return c


# ==========================================================================
# ARMS / LEGS
# ==========================================================================
def arm_front(c, x, y, n=6, hand=True, col="hoodie", hi="hoodie_hi",
              sh="hoodie_sh"):
    c.rect(x, y, x + 1, y + n - 1, col)
    c.s(x, y, hi)
    c.v(x + 1, y + 1, y + n - 1, sh)
    if hand:
        c.rect(x, y + n, x + 1, y + n + 1, "skin")
        c.v(x + 1, y + n, y + n + 1, "skin_sh")
    return c


def shoe_front(c, x, y, lift=0):
    y -= lift
    c.h(x, x + 5, y, "red")
    c.h(x + 1, x + 2, y, "sole")          # laces
    c.h(x, x + 5, y + 1, "red")
    c.h(x, x + 5, y + 2, "red")
    c.h(x, x + 5, y + 3, "sole")
    c.h(x, x + 5, y + 4, "sole")
    c.s(x + 4, y + 2, "ol_red")
    return c


def shoe_side(c, x, y, lift=0):
    y -= lift
    c.rect(x, y, x + 5, y + 2, "red")
    c.h(x + 1, x + 2, y, "sole")
    c.h(x, x + 5, y + 3, "sole")
    return c


def legs_front(c, x0=10, y0=29, h=6, lift_l=0, lift_r=0):
    c.rect(x0 + 1, y0, x0 + 4, y0 + h - 1, "pants")
    c.rect(x0 + 6, y0, x0 + 9, y0 + h - 1, "pants")
    c.v(x0 + 4, y0, y0 + h - 1, "ol_grey")
    c.v(x0 + 9, y0, y0 + h - 1, "ol_grey")
    c.h(x0 + 1, x0 + 4, y0 + h - 1, "ol_grey")
    c.h(x0 + 6, x0 + 9, y0 + h - 1, "ol_grey")
    c.s(x0 + 1, y0, "pants")
    shoe_front(c, x0 - 1, y0 + h, lift_l)
    shoe_front(c, x0 + 6, y0 + h, lift_r)
    return c


def legs_side(c, x0=10, y0=29, h=6, phase=0, lift=0):
    """Profile legs, facing right; phase 0..5 cycles the stride."""
    stride = [0, 1, 2, 1, 0, -1][phase % 6]
    back_x = x0 - 2 + stride
    front_x = x0 + 2 - stride
    c.rect(back_x, y0, back_x + 3, y0 + h - 1, "pants")
    c.v(back_x + 3, y0, y0 + h - 1, "ol_grey")
    c.rect(front_x, y0, front_x + 3, y0 + h - 1, "pants")
    c.v(front_x + 3, y0, y0 + h - 1, "ol_grey")
    shoe_side(c, back_x, y0 + h, max(0, -stride))
    shoe_side(c, front_x, y0 + h, max(0, stride))
    return c
