"""Body parts of the generic metro commuter (variant C: newspaper man).

Adult proportions like the student: 13 x 12 head, 12 x 11 coat, 7 px legs and
flat shoes, so the whole figure stands 28 px with the feet on the frame bottom.
"""

# --------------------------------------------------------------------------
# HEAD
# --------------------------------------------------------------------------
def eye_pair(c, x, y, mode="tired"):
    """2 px eyes: no whites, a single dark pixel each, dull and everyday."""
    if mode == "tired":
        c.s(x, y, "dark")
        c.s(x + 1, y, "dark")
        c.s(x, y + 1, "skin_sh")
        c.s(x + 1, y + 1, "skin_sh")
    elif mode == "wide":
        c.rect(x, y - 1, x + 1, y, "dark")
        c.s(x, y - 1, "shirt")
        c.s(x + 1, y - 1, "shirt")
    elif mode == "closed":
        c.h(x, x + 1, y, "dark")
    elif mode == "sleepy":
        c.h(x, x + 1, y, "dark")
        c.s(x, y + 1, "skin_sh")
    elif mode == "rolling":                  # eyes rolled up: the lid wins
        c.h(x, x + 1, y, "dark")
        c.s(x, y - 1, "shirt")
    elif mode == "side":
        c.s(x + 1, y, "dark")
        c.s(x + 1, y + 1, "dark")
    elif mode == "happy":
        c.s(x, y, "dark")
        c.s(x + 1, y - 1, "dark")
    return c


def mouth(c, x, y, mode="flat"):
    if mode == "flat":
        c.h(x + 1, x + 2, y, "mouth")
    elif mode == "down":
        c.h(x, x + 2, y, "mouth")
        c.s(x + 1, y - 1, "mouth")
    elif mode == "open":
        c.rect(x, y - 1, x + 2, y, "mouth")
    elif mode == "wide":                     # yawn
        c.rect(x - 1, y - 2, x + 2, y + 1, "mouth")
        c.h(x, x + 1, y + 1, "mouth")
    elif mode == "sad":
        c.h(x + 1, x + 2, y, "mouth")
        c.s(x, y - 1, "mouth")
    elif mode == "grit":
        c.h(x, x + 3, y, "shirt")
        c.s(x + 1, y, "mouth")
        c.s(x + 3, y, "mouth")
    return c


def head(c, x, y, eyes="tired", mouth_mode="flat", cap="worn", stache=True,
         screen_light=False, sweat=False, hair_long=False):
    """13 x 12 head; (x, y) is the top-left of the face."""
    if hair_long:
        c.rect(x - 1, y + 2, x + 13, y + 11, "coat")      # long hair silhouette
    c.h(x + 2, x + 10, y, "skin")
    c.h(x + 1, x + 11, y + 1, "skin")
    c.rect(x, y + 2, x + 12, y + 8, "skin")
    c.h(x + 1, x + 11, y + 9, "skin")
    c.h(x + 2, x + 10, y + 10, "skin")
    c.h(x + 3, x + 9, y + 11, "skin")
    # ears + hair at the sides
    c.s(x - 1, y + 5, "skin")
    c.s(x + 13, y + 5, "skin")
    c.v(x - 1, y + 3, y + 6, "hair")
    c.v(x + 13, y + 3, y + 6, "hair")
    c.h(x + 2, x + 10, y + 1, "hair")                      # hairline
    c.s(x + 1, y + 2, "hair")
    c.s(x + 11, y + 2, "hair")
    # tired face: brow, eyes, nose, mouth, shadow under the eyes
    c.h(x + 2, x + 4, y + 3, "hair")
    c.h(x + 7, x + 9, y + 3, "hair")
    eye_pair(c, x + 2, y + 5, eyes)
    eye_pair(c, x + 7, y + 5, eyes)
    c.s(x + 6, y + 7, "skin_sh")
    if stache:
        c.h(x + 4, x + 7, y + 6, "hair")
        c.s(x + 4, y + 7, "hair")
        c.s(x + 7, y + 7, "hair")
        mouth(c, x + 5, y + 8, mouth_mode)
    else:
        mouth(c, x + 5, y + 8, mouth_mode)
    if screen_light:                                       # blue phone glow
        c.s(x + 6, y + 11, "screen")
    if sweat:
        c.s(x + 12, y + 2, "shirt")
        c.s(x + 12, y + 3, "shirt")
    if cap:
        flat_cap(c, x, y, cap)
    return c


def flat_cap(c, x, y, mode="worn"):
    """Flat cap: low crown + short forward brim."""
    dy = 0
    if mode == "tilt":
        dy = 1
    if mode == "off":
        return c
    c.h(x + 4, x + 9, y - 3 + dy, "cap")
    c.h(x + 2, x + 11, y - 2 + dy, "cap")
    c.h(x, x + 12, y - 1 + dy, "cap")
    c.h(x, x + 12, y + dy, "cap_sh")
    c.h(x + 7, x + 13, y + dy, "dark")        # brim sticking forward
    c.s(x + 6, y - 3 + dy, "cap_sh")
    c.s(x + 12, y + dy, "dark")
    return c


def head_side(c, x, y, eyes="tired", mouth_mode="flat", cap="worn",
              stache=True, screen_light=False):
    """11 x 12 profile head facing right."""
    c.h(x + 2, x + 9, y + 1, "skin")
    c.rect(x + 1, y + 2, x + 9, y + 8, "skin")
    c.h(x + 2, x + 8, y + 9, "skin")
    c.h(x + 3, x + 8, y + 10, "skin")
    c.s(x + 10, y + 5, "skin")               # nose
    c.s(x + 10, y + 6, "skin_sh")
    c.s(x + 9, y + 8, "skin_sh")
    c.h(x + 1, x + 8, y + 2, "hair")
    c.v(x + 1, y + 3, y + 7, "hair")
    c.h(x + 5, x + 7, y + 4, "hair")         # brow
    eye_pair(c, x + 6, y + 5, eyes)
    if stache:
        c.h(x + 7, x + 9, y + 7, "hair")
    mouth(c, x + 8, y + 8, mouth_mode)
    if screen_light:
        c.h(x + 4, x + 8, y + 3, "screen")
    if cap:
        c.h(x + 3, x + 9, y - 1, "cap")
        c.h(x + 1, x + 9, y, "cap")
        c.h(x, x + 9, y + 1, "cap_sh")
        c.h(x + 8, x + 11, y + 1, "dark")
    return c


# --------------------------------------------------------------------------
# BODY
# --------------------------------------------------------------------------
def coat(c, x, y, h=11, arms="down", collar=True, tie=False):
    """Brown jacket, 12 px wide."""
    if arms == "down":
        c.rect(x - 2, y + 1, x - 1, y + 7, "coat")        # sleeves, drawn first
        c.rect(x + 12, y + 1, x + 13, y + 7, "coat")
        c.v(x - 2, y + 2, y + 7, "coat_sh")
        c.v(x + 13, y + 2, y + 7, "coat_sh")
        c.rect(x - 2, y + 8, x - 1, y + 9, "skin")        # hands
        c.rect(x + 12, y + 8, x + 13, y + 9, "skin")
    c.rect(x, y, x + 11, y + h - 1, "coat")
    c.h(x + 1, x + 10, y, "coat_hi")
    c.h(x, x + 10, y + h - 1, "coat_sh")
    c.v(x + 11, y + 1, y + h - 1, "coat_sh")
    c.v(x, y + 2, y + h - 2, "coat_hi")
    c.h(x + 1, x + 9, y + h - 3, "coat_sh")               # hem fold
    if collar:
        c.h(x + 4, x + 7, y, "shirt")
        c.s(x + 3, y + 1, "shirt")
        c.s(x + 8, y + 1, "shirt")
        c.h(x + 3, x + 4, y + 1, "coat_sh")
        c.h(x + 7, x + 8, y + 1, "coat_sh")
    if tie:
        c.v(x + 5, y + 1, y + 4, "dark")
        c.s(x + 5, y + 5, "dark")
    c.s(x + 5, y + 5, "accent")                           # top button
    c.s(x + 5, y + 8, "accent")
    return c


def coat_side(c, x, y, h=11):
    c.rect(x, y, x + 9, y + h - 1, "coat")
    c.h(x + 1, x + 8, y, "coat_hi")
    c.h(x, x + 8, y + h - 1, "coat_sh")
    c.v(x + 9, y + 1, y + h - 1, "coat_sh")
    c.h(x + 1, x + 6, y + 2, "coat_sh")
    c.h(x + 2, x + 8, y + h - 3, "coat_sh")
    c.s(x + 7, y + 4, "accent")
    return c


def legs(c, x, y, h=7, lift_l=0, lift_r=0, spread=0):
    c.rect(x + 1 - spread, y, x + 5 - spread, y + h - 1, "pants")
    c.rect(x + 6 + spread, y, x + 10 + spread, y + h - 1, "pants")
    c.v(x + 5 - spread, y, y + h - 1, "pants_sh")
    c.v(x + 10 + spread, y, y + h - 1, "pants_sh")
    c.h(x + 2 - spread, x + 4 - spread, y + 3, "pants_sh")
    shoe(c, x - spread, y + h, lift_l)
    shoe(c, x + 7 + spread, y + h, lift_r)
    return c


def shoe(c, x, y, lift=0):
    y -= lift
    c.rect(x, y, x + 5, y + 2, "dark")
    c.h(x, x + 5, y, "pants_sh")
    c.s(x + 4, y + 1, "shirt")
    return c


def legs_side(c, x, y, h=7, phase=0):
    stride = [0, 1, 2, 1, 0, -1, 0, 1][phase % 8]
    back = x - 1 + stride
    front = x + 3 - stride
    c.rect(back, y, back + 3, y + h - 1, "pants")
    c.rect(front, y, front + 3, y + h - 1, "pants")
    c.v(back + 3, y, y + h - 1, "pants_sh")
    c.v(front + 3, y, y + h - 1, "pants_sh")
    shoe(c, back - 1, y + h, max(0, -stride))
    shoe(c, front, y + h, max(0, stride))
    return c


def arm(c, x, y, n=7, mode="down", hand=True):
    """Sleeve from (x, y) downward; mode 'down' | 'up' | 'fwd'."""
    if mode == "down":
        c.rect(x, y, x + 1, y + n - 1, "coat")
        c.v(x + 1, y + 1, y + n - 1, "coat_sh")
        if hand:
            c.rect(x, y + n, x + 1, y + n + 1, "skin")
    elif mode == "up":
        c.rect(x, y - n, x + 1, y, "coat")
        c.v(x + 1, y - n + 1, y - 1, "coat_sh")
        if hand:
            c.rect(x, y - n - 2, x + 1, y - n - 1, "skin")
    elif mode == "fwd":
        c.rect(x, y, x + 2, y + 1, "coat")
        if hand:
            c.rect(x + 3, y, x + 4, y + 1, "skin")
    return c


# --------------------------------------------------------------------------
# PROPS
# --------------------------------------------------------------------------
def phone(c, x, y, glow=True, up=False):
    """Dark phone held in one hand; glow lights the face from below."""
    c.rect(x, y, x + 2, y + 3, "dark")
    c.rect(x, y, x + 2, y + 2, "screen" if glow else "pants_sh")
    if up:
        c.s(x, y + 4, "skin")
    return c


def newspaper(c, x, y, w=13, h=8, open_=True):
    """Folded broadsheet held in both hands."""
    c.rect(x, y, x + w - 1, y + h - 1, "paper")
    c.h(x, x + w - 1, y, "shirt")
    if open_:
        c.v(x + w // 2, y + 1, y + h - 1, "pants_sh")     # centre fold
        for r in range(y + 2, y + h - 1, 2):
            c.h(x + 1, x + w // 2 - 1, r, "pants_sh")     # text lines
            c.h(x + w // 2 + 1, x + w - 2, r, "pants_sh")
        c.h(x + 2, x + 4, y + 1, "dark")                  # headline block
        c.h(x + w // 2 + 1, x + w // 3 + 3, y + 1, "dark")
    return c


def bag(c, x, y, w=6, h=6, handle=True):
    c.rect(x, y, x + w - 1, y + h - 1, "pants")
    c.h(x + 1, x + w - 2, y - 1, "pants_sh")
    if handle:
        c.s(x + 2, y - 3, "dark")
        c.s(x + 3, y - 3, "dark")
        c.v(x + 2, y - 2, y - 1, "dark")
        c.v(x + 3, y - 2, y - 1, "dark")
    return c


# --------------------------------------------------------------------------
# EFFECTS
# --------------------------------------------------------------------------
def puff(c, x, y, col="shirt"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x + 1, y + 1, col)
    return c


def mark(c, x, y, col="shirt"):
    """Small exclamation mark."""
    c.s(x, y, col)
    c.s(x, y + 1, col)
    c.s(x, y + 3, col)
    return c


def dots(c, x, y, col="shirt"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x + 4, y, col)
    return c


def zee(c, x, y, col="shirt"):
    c.h(x, x + 3, y, col)
    c.s(x + 2, y + 1, col)
    c.s(x + 1, y + 2, col)
    c.h(x, x + 3, y + 3, col)
    return c


def cone(c, x, y, n=9, spread=6, col="light"):
    """Flashlight cone from a phone screen, pointing up-right."""
    for i in range(n):
        c.h(x + i // 2, x + i // 2 + spread, y - i, col)
    return c


def motion(c, x, y, n=2, col="shirt"):
    for i in range(n):
        c.h(x + i * 2, x + i * 2 + 1, y + i, col)
    return c


def sweat(c, x, y):
    c.s(x, y, "shirt")
    c.s(x, y + 1, "shirt")
    return c
