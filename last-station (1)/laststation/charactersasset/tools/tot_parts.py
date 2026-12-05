"""Body parts of the crying toddler: gigantic head, padded snowsuit, tiny boots.

Front head is 15 x 9 px, side head 11 x 9 px, the suit is 12 px wide and the
boots are three rows tall, so the whole toddler stands ~22 px in a 40 px frame.
"""

# --------------------------------------------------------------------------
# FACE
# --------------------------------------------------------------------------
def eye_pair(c, x, y, mode="big"):
    """4 x 3 chibi eye at (x, y); the highlight sits top-left (light from TL)."""
    if mode == "big":
        c.rect(x, y, x + 3, y + 2, "eye")
        c.s(x + 1, y, "white")
        c.s(x + 1, y + 1, "white")
        c.s(x + 2, y, "white")
        c.s(x + 3, y + 2, "cyan")
    elif mode == "wide":
        c.rect(x, y - 1, x + 3, y + 2, "eye")
        c.s(x + 1, y - 1, "white")
        c.s(x + 1, y, "white")
        c.s(x + 2, y - 1, "white")
        c.s(x + 1, y + 2, "cyan")
    elif mode == "wet":
        c.rect(x, y, x + 3, y + 2, "eye")
        c.s(x + 1, y, "white")
        c.s(x + 1, y + 1, "white")
        c.s(x + 3, y + 2, "cyan")
    elif mode == "line":
        c.h(x, x + 3, y + 1, "eye")
        c.s(x + 3, y, "eye")
        c.s(x + 1, y + 2, "cyan")
    elif mode == "closed":
        c.h(x, x + 3, y + 1, "eye")
        c.s(x, y, "eye")
    elif mode == "happy":
        c.h(x, x + 3, y + 1, "eye")
        c.s(x, y, "eye")
        c.s(x + 3, y, "eye")
    elif mode == "sleepy":
        c.h(x, x + 3, y + 1, "eye")
        c.h(x + 1, x + 3, y + 2, "eye")
    elif mode == "cryline":
        c.h(x, x + 3, y + 1, "eye")
        c.h(x + 1, x + 2, y + 2, "skin_sh")
    return c


def eye_side(c, x, y, mode="big"):
    """3 x 3 profile eye facing right."""
    if mode == "big":
        c.rect(x, y, x + 2, y + 2, "eye")
        c.rect(x + 1, y, x + 1, y + 1, "white")
    elif mode == "line":
        c.h(x, x + 2, y + 1, "eye")
    elif mode == "sleepy":
        c.h(x, x + 2, y + 1, "eye")
        c.h(x + 1, x + 2, y + 2, "eye")
    elif mode == "happy":
        c.h(x, x + 2, y + 1, "eye")
        c.s(x + 2, y, "eye")
    return c


def mouth(c, x, y, mode="drool"):
    if mode == "drool":
        c.h(x, x + 2, y, "mouth")
        c.s(x + 1, y + 1, "cyan")
    elif mode == "wobble":
        c.s(x - 1, y, "mouth")
        c.s(x, y + 1, "mouth")
        c.s(x + 1, y, "mouth")
        c.s(x + 2, y + 1, "mouth")
    elif mode == "flat":
        c.h(x, x + 2, y, "mouth")
    elif mode == "oh":
        c.rect(x, y - 1, x + 2, y, "mouth")
    elif mode == "oval":
        c.rect(x - 1, y - 2, x + 3, y + 1, "mouth")
        c.h(x + 1, x + 2, y + 1, "white")
    elif mode == "shout":
        c.rect(x - 1, y - 2, x + 2, y, "mouth")
        c.h(x, x + 1, y - 1, "white")
    elif mode == "smile":
        c.h(x, x + 2, y, "mouth")
        c.s(x - 1, y - 1, "mouth")
        c.s(x + 3, y - 1, "mouth")
    elif mode == "thumb":
        c.s(x + 1, y, "mouth")
        c.rect(x, y + 1, x + 1, y + 2, "skin")
    return c


def head(c, x, y, eyes="big", mouth_mode="drool", hat="up", tears=False,
         drool_px=False):
    """Gigantic 15 x 9 face; (x, y) is the top-left of the face."""
    c.h(x + 2, x + 12, y + 0, "skin")
    c.h(x + 1, x + 13, y + 1, "skin")
    c.rect(x, y + 2, x + 14, y + 6, "skin")
    c.h(x + 1, x + 13, y + 7, "skin")
    c.h(x + 2, x + 12, y + 8, "skin")
    # one highlight cluster (top-left of the forehead) + 2 shade levels
    c.s(x + 3, y + 1, "pom")
    c.s(x + 4, y + 1, "pom")
    c.s(x, y + 6, "skin_sh")
    c.s(x + 14, y + 6, "skin_sh")
    c.h(x + 2, x + 5, y + 8, "skin_sh")
    c.h(x + 10, x + 12, y + 8, "skin_sh")
    # rosy cheeks, 2 x 2 blocks
    c.rect(x + 1, y + 6, x + 2, y + 7, "cheek")
    c.rect(x + 12, y + 6, x + 13, y + 7, "cheek")
    eye_pair(c, x + 2, y + 3, eyes)
    eye_pair(c, x + 9, y + 3, eyes)
    mouth(c, x + 6, y + 7, mouth_mode)
    if drool_px:
        c.s(x + 8, y + 8, "cyan")
    if tears:
        c.s(x + 1, y + 4, "cyan")
        c.s(x + 13, y + 4, "cyan")
    return hat_over(c, x, y, hat)


def head_side(c, x, y, eyes="big", mouth_mode="drool", hat="up"):
    """11 x 9 profile head facing right; (x, y) is the top-left."""
    c.h(x + 2, x + 9, y + 0, "skin")
    c.h(x + 1, x + 10, y + 1, "skin")
    c.rect(x + 1, y + 2, x + 10, y + 6, "skin")
    c.h(x + 2, x + 9, y + 7, "skin")
    c.h(x + 3, x + 8, y + 8, "skin")
    c.s(x + 11, y + 4, "skin")          # nose sticks out of the profile
    c.s(x + 11, y + 5, "skin")
    c.s(x + 12, y + 5, "skin_sh")
    c.s(x + 10, y + 6, "skin")
    c.s(x + 10, y + 7, "skin_sh")       # chin shade
    c.h(x + 3, x + 5, y + 1, "pom")     # forehead highlight
    c.rect(x + 7, y + 6, x + 8, y + 7, "cheek")
    eye_side(c, x + 7, y + 3, eyes)
    if mouth_mode == "drool":
        c.h(x + 8, x + 9, y + 7, "mouth")
        c.s(x + 8, y + 8, "cyan")
    elif mouth_mode == "wobble":
        c.s(x + 8, y + 7, "mouth")
        c.s(x + 9, y + 8, "mouth")
    elif mouth_mode == "oval":
        c.rect(x + 7, y + 6, x + 9, y + 8, "mouth")
    elif mouth_mode == "thumb":
        c.s(x + 8, y + 7, "mouth")
        c.rect(x + 8, y + 8, x + 9, y + 9, "skin")
    else:
        c.h(x + 8, x + 9, y + 7, "mouth")
    return hat_over(c, x, y, hat, wide=12)


# --------------------------------------------------------------------------
# USHANKA
# --------------------------------------------------------------------------
def hat_over(c, x, y, mode="up", wide=15):
    """Draws the fluffy ushanka over the face; 'down' drops the brim on the eyes."""
    dx = 1 if mode in ("tilt", "slip") else 0
    t = y - 4
    if mode == "down":
        t = y - 3
    c.h(x + 4 + dx, x + 10 + dx, t, "fur")
    c.h(x + 2 + dx, x + 12 + dx, t + 1, "fur")
    c.h(x + 1 + dx, x + 13 + dx, t + 2, "fur")
    c.h(x + dx, x + 13 + dx, t + 2, "fur_sh")
    c.h(x + dx, x + 13 + dx, t + 3, "pom")
    # fur flecks + one highlight cluster on the crown
    c.s(x + 5 + dx, t, "pom")
    c.s(x + 6 + dx, t, "pom")
    c.s(x + 3 + dx, t + 1, "fur_sh")
    c.s(x + 10 + dx, t + 2, "fur_sh")
    c.s(x + 3 + dx, t + 3, "white")
    c.s(x + 9 + dx, t + 3, "white")
    # ear flaps
    c.rect(x - 3 + dx, t + 4, x - 2 + dx, t + 5, "fur")
    c.rect(x + wide - 1 + dx, t + 4, x + wide + dx, t + 5, "fur")
    c.rect(x - 3 + dx, t + 6, x - 2 + dx, t + 6, "pom")
    c.rect(x + wide - 1 + dx, t + 6, x + wide + dx, t + 6, "pom")
    c.s(x - 2 + dx, t + 5, "fur_sh")
    c.s(x + wide + dx, t + 5, "fur_sh")
    # two pompoms on the flap ends
    c.rect(x - 3 + dx, t + 7, x - 2 + dx, t + 8, "pom")
    c.rect(x + wide - 1 + dx, t + 7, x + wide + dx, t + 8, "pom")
    if mode == "down":
        c.h(x + dx, x + wide - 2 + dx, y + 3, "fur")
        c.h(x + 1 + dx, x + wide - 3 + dx, y + 4, "fur_sh")
    elif mode == "half":
        c.h(x + dx, x + 7, y + 3, "fur")
        c.h(x + 1 + dx, x + 6, y + 4, "fur_sh")
    return c


# --------------------------------------------------------------------------
# PADDED SNOWSUIT
# --------------------------------------------------------------------------
def suit(c, x, y, h=7, arms="out", string=True):
    """Bright yellow padded snowsuit, 12 px wide."""
    if string:                                  # mitten string across the chest
        c.h(x - 4, x + 15, y + 2, "mitten")
    c.rect(x, y, x + 11, y + h - 1, "suit")
    c.h(x + 1, x + 10, y, "suit_hi")            # collar highlight
    c.h(x, x + 10, y + h - 1, "suit_sh")        # hem
    c.h(x + 1, x + 9, y + h - 2, "suit_sh")
    c.v(x + 11, y + 1, y + h - 1, "suit_sh")
    c.v(x, y + 2, y + h - 2, "suit_hi")
    for r in range(y + 3, y + h - 1, 2):        # quilting
        c.h(x + 1, x + 9, r, "suit_sh")
    c.v(x + 5, y + 1, y + h - 1, "suit_hi")     # zip
    c.s(x + 5, y + h - 3, "pom")                # zip pull
    return arm_pose(c, x, y, h, arms)


def arm_pose(c, x, y, h, mode="out"):
    if mode == "out":                            # arms stick straight out
        c.rect(x - 3, y + 1, x - 1, y + 3, "suit")
        c.rect(x + 12, y + 1, x + 14, y + 3, "suit")
        c.h(x - 3, x - 1, y + 3, "suit_sh")
        c.h(x + 12, x + 14, y + 3, "suit_sh")
        mitten(c, x - 5, y + 1)
        mitten(c, x + 15, y + 1)
    elif mode == "down":
        c.rect(x - 2, y + 3, x - 1, y + 5, "suit")
        c.rect(x + 12, y + 3, x + 13, y + 5, "suit")
        mitten(c, x - 3, y + 6)
        mitten(c, x + 14, y + 6)
    elif mode == "up":
        c.rect(x - 2, y - 2, x - 1, y + 1, "suit")
        c.rect(x + 12, y - 2, x + 13, y + 1, "suit")
        mitten(c, x - 4, y - 4)
        mitten(c, x + 14, y - 4)
    elif mode == "reach":                        # both mittens up for a lift
        c.rect(x - 1, y - 3, x, y + 1, "suit")
        c.rect(x + 11, y - 3, x + 12, y + 1, "suit")
        mitten(c, x - 2, y - 5)
        mitten(c, x + 12, y - 5)
    elif mode == "hug":                          # arms wrapped forward
        c.rect(x + 1, y + 1, x + 2, y + 4, "suit")
        c.rect(x + 9, y + 1, x + 10, y + 4, "suit")
        mitten(c, x + 2, y + 3)
        mitten(c, x + 8, y + 3)
    elif mode == "pound":                        # fists up, tantrum
        c.rect(x - 1, y - 2, x + 1, y + 1, "suit")
        c.rect(x + 10, y - 2, x + 12, y + 1, "suit")
        mitten(c, x, y - 4)
        mitten(c, x + 10, y - 4)
    return c


def mitten(c, x, y, col="mitten"):
    c.rect(x, y, x + 1, y + 1, col)
    c.s(x, y, "mitten" if col == "mitten" else col)
    return c


# --------------------------------------------------------------------------
# BOOTS
# --------------------------------------------------------------------------
def boots(c, x, y, lift_l=0, lift_r=0, spread=0, kick_l=(0, 0), kick_r=(0, 0),
          dangling=False):
    """Tiny blue boots; y is their top row, the sole lands on the frame bottom."""
    lx = x - spread + kick_l[0]
    rx = x + 9 + spread + kick_r[0]
    ly = y - lift_l + kick_l[1]
    ry = y - lift_r + kick_r[1]
    _boot(c, lx, ly, dangling)
    _boot(c, rx, ry, dangling)
    return c


def _boot(c, x, y, dangling=False):
    """4 px wide so the two boots read as a pair, not one blue bar."""
    c.rect(x, y, x + 3, y + 1, "boot")
    c.s(x, y, "boot_sh")
    c.h(x, x + 3, y + 1, "boot_sh")
    return c


# --------------------------------------------------------------------------
# EFFECTS
# --------------------------------------------------------------------------
def tear_drop(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "cyan")
    c.s(x, y + 2, "cyan")
    return c


FOUNTAIN = [(0, 0), (1, -1), (2, -2), (3, -3), (4, -3), (5, -2)]


def tear_fountain(c, x, y, side=-1, phase=0):
    """A thick arc of white-cyan spray arcing up and out from an eye corner."""
    for i, (dx, dy) in enumerate(FOUNTAIN):
        px = x + side * dx
        py = y + dy + (1 if (phase + i) % 3 == 0 else 0)
        c.s(px, py, "white" if (i + phase) % 3 else "cyan")
        c.s(px, py + 1, "cyan")
        if i % 2 == 0:
            c.s(px + side, py - 1, "cyan")
    c.s(x + side * 5, y - 4, "white")
    c.s(x + side * 6, y - 3, "cyan")
    c.s(x + side * 7, y - 1, "cyan")
    c.s(x + side * 8, y + 1, "white")
    c.rect(x + side, y + 2, x + side * 2, y + 3, "cyan")
    return c


def ring(c, x, y, col="cyan", size=2, flip=False):
    """1 px '(' or ')' sound arc: 5 rows for size 2, 6 rows for size 3."""
    if size == 2:
        pts = [(1, 0), (0, 1), (0, 2), (0, 3), (1, 4)]
        span = 2
    else:
        pts = [(2, 0), (1, 1), (0, 2), (0, 3), (1, 4), (2, 5)]
        span = 3
    for dx, dy in pts:
        c.s(x + (span - dx if flip else dx), y + dy, col)
    return c


def rings_around(c, cx, cy, phase=0, col="cyan"):
    """Sound-wave rings expanding around the head, alternating sizes."""
    big = 3 if phase % 2 else 2
    c2 = "white" if phase % 2 else col
    ring(c, cx - 7, cy, col=col, size=big, flip=True)
    ring(c, cx + 6, cy, col=c2, size=big)
    ring(c, cx - 9, cy + 2, col=c2, size=2, flip=True)
    ring(c, cx + 8, cy + 2, col=col, size=2)
    return c


def star(c, x, y, col="pom"):
    c.s(x + 1, y, col)
    c.s(x, y + 1, col)
    c.s(x + 1, y + 1, "white")
    c.s(x + 2, y + 1, col)
    c.s(x + 1, y + 2, col)
    return c


def dust(c, x, y, col="pom"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x + 1, y - 1, col)
    return c


def zee(c, x, y, col="white"):
    c.h(x, x + 4, y, col)
    c.s(x + 3, y + 1, col)
    c.s(x + 2, y + 2, col)
    c.s(x + 1, y + 3, col)
    c.h(x, x + 4, y + 4, col)
    return c


def bubble(c, x, y, r=2, col="cyan"):
    """Drool bubble: a tiny outlined blob that grows and shrinks."""
    w = 2 * r + 1
    c.rect(x, y, x + w - 1, y + w - 1, col)
    c.rect(x + 1, y + 1, x + w - 2, y + w - 2, "white")
    c.s(x + r, y - 1, col)
    return c


def pole(c, x, y0, y1, w=2):
    c.rect(x, y0, x + w - 1, y1, "boot")
    c.v(x, y0, y1, "boot_sh")
    c.v(x + w - 1, y0, y1, "boot_sh")
    return c


def tremor(c, x, y, n=2, col="white"):
    for i in range(n):
        c.h(x + i * 2, x + i * 2 + 1, y + i, col)
    return c
