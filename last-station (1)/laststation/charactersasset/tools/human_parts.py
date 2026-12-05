"""Realistic human body parts for the 64 x 64 base.

Proportions (light from the top-left, feet on the ground row 63):
    hair top 7 | face 9-16 | neck 17-18 | shoulders 19 | waist 33
    hips 33-35 | knees 46 | ankles 57 | shoes 58-63
so the figure is 57 px tall with an 8 px face - roughly seven heads.
"""

GROUND = 63
HEAD_X, HEAD_Y = 28, 9          # 8 x 9 face
NECK_Y = 16
SHOULDER_Y = 19
WAIST_Y = 33
HIP_Y = 35
KNEE_Y = 46
ANKLE_Y = 57


# --------------------------------------------------------------------------
# HEAD
# --------------------------------------------------------------------------
def head_front(c, x, y, eyes="tired", mouth="flat", hair="short",
               stubble=False, sweat=False, brow=0):
    """8 x 9 face; (x, y) is the top-left of the face."""
    # skull + jaw
    c.h(x + 1, x + 6, y, "skin")
    c.rect(x, y + 1, x + 7, y + 6, "skin")
    c.h(x + 1, x + 6, y + 7, "skin")
    c.h(x + 1, x + 5, y + 8, "skin_sh")
    # light from the top-left: highlight down the left cheek, shadow right jaw
    c.v(x, y + 2, y + 4, "skin_hi")
    c.v(x + 7, y + 2, y + 6, "skin_sh")
    c.s(x + 1, y + 7, "skin_sh")
    if stubble:
        c.h(x + 1, x + 6, y + 8, "hair_sh")
    # ears
    c.s(x - 1, y + 4, "skin")
    c.s(x - 1, y + 5, "skin_sh")
    c.s(x + 8, y + 4, "skin")
    c.s(x + 8, y + 5, "skin_sh")
    # brow, eyes, nose, mouth
    c.h(x + 1, x + 2, y + 2 - brow, "hair_sh")
    c.h(x + 5, x + 6, y + 2 - brow, "hair_sh")
    if eyes == "tired":
        c.s(x + 2, y + 4, "eye")
        c.s(x + 5, y + 4, "eye")
        c.s(x + 2, y + 5, "skin_sh")
        c.s(x + 5, y + 5, "skin_sh")
    elif eyes == "closed":
        c.h(x + 1, x + 2, y + 4, "eye")
        c.h(x + 5, x + 6, y + 4, "eye")
    elif eyes == "wide":
        c.rect(x + 1, y + 3, x + 2, y + 4, "white")
        c.rect(x + 5, y + 3, x + 6, y + 4, "white")
        c.s(x + 2, y + 4, "eye")
        c.s(x + 5, y + 4, "eye")
    elif eyes == "down":                     # looking at a phone in hand
        c.s(x + 2, y + 5, "eye")
        c.s(x + 5, y + 5, "eye")
        c.s(x + 2, y + 4, "skin_sh")
        c.s(x + 5, y + 4, "skin_sh")
    c.s(x + 3, y + 5, "skin_sh")             # nose
    if mouth == "flat":
        c.h(x + 2, x + 3, y + 7, "mouth")
    elif mouth == "down":
        c.h(x + 2, x + 4, y + 7, "mouth")
        c.s(x + 3, y + 6, "skin_sh")
    elif mouth == "open":
        c.rect(x + 2, y + 6, x + 4, y + 7, "mouth")
        c.h(x + 3, x + 4, y + 7, "white")
    elif mouth == "grit":
        c.h(x + 2, x + 5, y + 7, "white")
        c.s(x + 3, y + 7, "mouth")
    if sweat:
        c.s(x + 8, y + 2, "white")
        c.s(x + 8, y + 3, "cyan")
    return hair_front(c, x, y, hair)


def hair_front(c, x, y, style="short"):
    # solid crown: wide at the temples, tapering to the top
    c.h(x + 2, x + 5, y - 3, "hair")
    c.h(x + 1, x + 6, y - 3, "hair")
    c.h(x, x + 7, y - 2, "hair")
    c.h(x + 1, x + 6, y - 1, "hair")
    c.h(x - 1, x + 8, y, "hair")
    c.h(x, x + 7, y + 1, "hair")
    c.s(x + 1, y - 2, "hair_sh")
    c.s(x + 4, y - 3, "hair_sh")
    c.h(x + 2, x + 3, y - 2, "hair_sh")       # dull highlight on the crown
    if style == "messy":
        c.s(x + 1, y - 4, "hair")             # two stray flicks
        c.s(x + 6, y - 4, "hair")
        c.s(x + 7, y - 3, "hair_sh")
        c.s(x - 2, y - 1, "hair")
        c.s(x + 9, y - 1, "hair_sh")
    elif style == "long":
        c.rect(x - 2, y + 1, x - 1, y + 8, "hair")
        c.rect(x + 8, y + 1, x + 9, y + 8, "hair_sh")
        c.s(x - 2, y + 9, "hair_sh")
        c.s(x + 9, y + 9, "hair_sh")
    else:
        c.v(x - 1, y + 1, y + 3, "hair")      # sideburns
        c.v(x + 8, y + 1, y + 3, "hair_sh")
    # fringe: left-parted, sweeping across the forehead
    c.h(x + 1, x + 4, y + 2, "hair")
    c.s(x + 5, y + 2, "hair_sh")
    c.s(x + 6, y + 2, "hair_sh")
    return c


def neck(c, x=30, y=NECK_Y):
    c.rect(x, y, x + 3, y + 2, "skin")
    c.v(x + 3, y, y + 2, "skin_sh")
    c.h(x, x + 3, y + 2, "skin_sh")           # shadow under the jaw
    return c


# --------------------------------------------------------------------------
# TORSO
# --------------------------------------------------------------------------
def torso(c, y=SHOULDER_Y, arms="down", hood=True):
    """Navy hoodie: 16 px shoulders tapering to a 12 px waist."""
    top = y
    c.h(24, 39, top, "hoodie")                # shoulder line
    c.rect(24, top + 1, 39, top + 6, "hoodie")
    c.rect(25, top + 7, 38, WAIST_Y - 1, "hoodie")
    # shading: highlight down the left, shadow down the right, dark hem
    c.v(24, top + 1, top + 6, "hoodie_hi")
    c.v(25, top + 7, WAIST_Y - 1, "hoodie_hi")
    c.v(39, top + 1, top + 6, "hoodie_sh")
    c.v(38, top + 7, WAIST_Y - 1, "hoodie_sh")
    c.h(25, 38, WAIST_Y - 1, "hoodie_dk")
    # chest folds
    c.s(29, top + 8, "hoodie_sh")
    c.s(30, top + 9, "hoodie_sh")
    c.s(34, top + 7, "hoodie_dk")
    # kangaroo pocket
    c.h(28, 35, top + 10, "hoodie_sh")
    c.s(28, top + 11, "hoodie_sh")
    c.s(35, top + 11, "hoodie_sh")
    # zip line + drawstrings
    c.v(32, top + 1, top + 9, "hoodie_sh")
    c.h(26, 28, top + 1, "bag_sh")             # pack straps over the chest
    c.h(35, 37, top + 1, "bag_sh")
    c.v(26, top + 1, top + 9, "bag")
    c.v(36, top + 1, top + 9, "bag")
    c.s(31, top + 2, "metal")
    c.s(33, top + 2, "metal")
    c.v(31, top + 3, top + 5, "shoe_sh")
    c.v(33, top + 3, top + 4, "shoe_sh")
    if hood:
        c.rect(27, top - 2, 36, top, "hoodie_sh")   # hood bunched behind neck
        c.h(28, 35, top - 2, "hoodie_dk")
        c.s(27, top - 2, "hoodie")
    return arms_front(c, top, arms)


def arms_front(c, top, mode="down"):
    if mode == "down":
        for ax, hi, sh in ((21, "hoodie_hi", "hoodie_sh"),
                           (40, "hoodie_hi", "hoodie_sh")):
            c.rect(ax, top + 1, ax + 2, top + 17, "hoodie")
            c.v(ax, top + 1, top + 17, hi)
            c.v(ax + 2, top + 1, top + 17, sh)
            c.h(ax, ax + 2, top + 17, "hoodie_dk")     # cuff
            c.v(ax + 2 if ax < 32 else ax, top + 1, top + 17, "hoodie_dk")
            c.rect(ax, top + 18, ax + 2, top + 20, "skin")
            c.v(ax + 2, top + 18, top + 20, "skin_sh")
            c.s(ax, top + 18, "skin_hi")
    elif mode == "phone":                     # both hands up in front
        c.rect(30, top + 2, 33, top + 12, "hoodie_sh")
        c.rect(29, top + 10, 35, top + 19, "hoodie")
        c.v(29, top + 10, top + 19, "hoodie_hi")
        c.v(35, top + 10, top + 19, "hoodie_sh")
        c.h(30, 34, top + 19, "hoodie_dk")
        c.rect(31, top + 20, 33, top + 22, "skin")
        c.v(33, top + 20, top + 22, "skin_sh")
    elif mode == "up":                        # holding a handrail
        c.rect(21, top - 12, 23, top + 8, "hoodie")
        c.v(21, top - 12, top + 8, "hoodie_hi")
        c.v(23, top - 12, top + 8, "hoodie_sh")
        c.rect(20, top - 15, 23, top - 13, "skin")
        c.rect(40, top + 1, 42, top + 17, "hoodie")
        c.v(40, top + 1, top + 17, "hoodie_hi")
        c.v(42, top + 1, top + 17, "hoodie_sh")
        c.rect(40, top + 18, 42, top + 20, "skin")
    return c


# --------------------------------------------------------------------------
# LEGS + SHOES
# --------------------------------------------------------------------------
def legs(c, y=HIP_Y, mode="stand", lift_l=0, lift_r=0, stride=0, spread=0):
    hipy = y
    if mode == "stand":
        _leg(c, 26 - spread, hipy, ANKLE_Y, lift=lift_l)
        _leg(c, 34 + spread, hipy, ANKLE_Y, lift=lift_r)
        shoes(c, 26 - spread, 34 + spread, 57, lift_l, lift_r)
    elif mode == "stride":
        back, front = 26 - stride, 33 + stride
        c.rect(back, hipy, back + 4, ANKLE_Y - 2, "jeans")
        c.rect(front, hipy, front + 4, ANKLE_Y - 2, "jeans")
        c.v(back + 4, hipy, ANKLE_Y - 2, "jeans_sh")
        c.v(front + 4, hipy, ANKLE_Y - 2, "jeans_sh")
        c.v(back, hipy, ANKLE_Y - 2, "jeans_hi")
        shoe(c, back - 2, ANKLE_Y - 2, max(0, -stride))
        shoe(c, front, ANKLE_Y - 2, max(0, stride))
    # crotch + belt line
    c.h(30, 33, hipy, "jeans_sh")
    return c


def _leg(c, x, y0, y1, lift=0):
    c.rect(x, y0, x + 3, y1 - 1, "jeans")
    c.v(x, y0, y1 - 1, "jeans_hi")
    c.v(x + 3, y0, y1 - 1, "jeans_sh")
    c.h(x, x + 3, y1 - 1, "jeans_sh")
    c.s(x + 1, KNEE_Y, "jeans_sh")            # knee shading
    c.s(x + 2, KNEE_Y + 1, "jeans_hi")
    if lift:
        c.h(x, x + 3, y1 - 1, "jeans_hi")
    return c


def shoes(c, left=26, right=33, y=57, lift_l=0, lift_r=0):
    shoe(c, left - 2, y, lift_l)
    shoe(c, right, y, lift_r)
    return c


def shoe(c, x, y, lift=0):
    """7 x 6 sneaker: white upper, grey midsole, dark outsole."""
    y -= lift
    c.rect(x, y, x + 6, y + 2, "shoe")
    c.h(x, x + 6, y, "shoe_sh")
    c.h(x + 1, x + 5, y + 1, "white")
    c.h(x + 1, x + 4, y + 2, "metal")          # laces
    c.h(x, x + 6, y + 3, "shoe_sh")            # midsole
    c.h(x, x + 6, y + 4, "sole")
    c.h(x + 1, x + 6, y + 5, "sole")
    c.s(x, y + 2, "shoe")
    return c


# --------------------------------------------------------------------------
# BAG
# --------------------------------------------------------------------------
def backpack(c, y=SHOULDER_Y):
    """Olive pack: straps over both shoulders, body peeking behind the hips."""
    c.rect(25, y, 26, y + 13, "bag")           # straps
    c.rect(37, y, 38, y + 13, "bag")
    c.v(25, y, y + 13, "bag_sh")
    c.v(37, y, y + 13, "bag_sh")
    c.rect(21, y + 8, 23, y + 16, "bag")       # bag body at the left hip
    c.h(21, 23, y + 8, "bag_sh")
    c.rect(40, y + 8, 42, y + 16, "bag_sh")
    return c


# --------------------------------------------------------------------------
# SIDE VIEW (profile, facing right) - ~7 head proportions
# --------------------------------------------------------------------------
SIDE_HEAD_X, SIDE_HEAD_Y = 29, 7     # face box top-left
SIDE_SHOULDER_Y = 18
SIDE_HIP_Y = 34
GROUND = 61                          # ankle y, shoe sole lands on row 63


def limb(c, x0, y0, x1, y1, w, col, sh, hi):
    """Thick, near-vertical two-point segment with lit left / shaded right."""
    steps = max(1, abs(y1 - y0))
    for i in range(steps + 1):
        t = i / steps
        x = round(x0 + (x1 - x0) * t)
        y = round(y0 + (y1 - y0) * t)
        c.h(x, x + w - 1, y, col)
        c.s(x, y, hi)
        c.s(x + w - 1, y, sh)
    return c


def head_side(c, x, y, eyes="tired", mouth="flat"):
    """Profile head facing right; (x, y) = top of the face box.

    Row plan: 0 forehead, 1 brow, 2 eye line, 3 cheek, 4 mouth, 5 jaw,
    6 jawline, 7 chin. Hair is a 2-row crown plus the back of the skull,
    with a 1-row fringe, so the eye never sits inside the hair mass.
    """
    c.rect(x + 2, y, x + 6, y + 5, "skin")        # face
    c.h(x + 1, x + 6, y + 2, "skin")
    c.h(x + 1, x + 6, y + 3, "skin")
    c.h(x + 1, x + 6, y + 4, "skin")
    c.h(x + 2, x + 6, y + 5, "skin")
    c.h(x + 2, x + 5, y + 6, "skin")              # jaw, angled back from the chin
    c.s(x + 7, y + 2, "skin")                     # nose bridge
    c.s(x + 7, y + 3, "skin")                     # nose tip
    c.s(x + 7, y + 4, "skin_sh")                  # nostril
    c.s(x + 7, y + 5, "skin_sh")
    c.v(x + 1, y + 2, y + 5, "skin_hi")           # lit front of the jaw
    c.s(x + 2, y + 5, "skin_sh")                  # cheek hollow
    c.s(x + 5, y + 6, "skin_sh")                  # under the chin
    c.s(x + 2, y + 6, "skin_sh")
    # ear, in front of the hair so it reads
    c.s(x + 1, y + 3, "skin_sh")
    c.s(x + 2, y + 3, "skin_dk")
    c.s(x + 1, y + 4, "skin_sh")
    # features
    if eyes == "tired":
        c.h(x + 3, x + 4, y + 3, "eye")
        c.s(x + 3, y + 2, "hair_sh")              # heavy lid
    elif eyes == "closed":
        c.h(x + 2, x + 4, y + 3, "eye")
    elif eyes == "down":
        c.h(x + 3, x + 4, y + 4, "eye")
    elif eyes == "wide":
        c.s(x + 3, y + 3, "white")
        c.s(x + 4, y + 3, "eye")
    if mouth == "flat":
        c.h(x + 4, x + 5, y + 5, "mouth")
    elif mouth == "open":
        c.rect(x + 4, y + 4, x + 5, y + 5, "mouth")
    elif mouth == "smirk":
        c.s(x + 4, y + 5, "mouth")
        c.s(x + 5, y + 4, "mouth")
    # hair: crown above the skull, back mass behind the ear, one-row fringe
    c.h(x + 1, x + 6, y - 3, "hair")
    c.h(x, x + 7, y - 2, "hair")
    c.h(x + 1, x + 6, y - 1, "hair")
    c.h(x + 1, x + 2, y - 3, "hair_hi")
    c.h(x, x + 7, y, "hair")                      # hairline
    c.h(x + 2, x + 4, y, "hair")
    c.rect(x - 2, y, x, y + 3, "hair")            # back of the skull
    c.s(x - 1, y + 4, "hair_sh")
    c.s(x + 1, y - 1, "hair_sh")
    c.s(x + 4, y, "hair_sh")                      # fringe edge
    return c


def neck_side(c, x, y):
    """Three-row neck; the throat is lit, the back of the neck is in shadow."""
    c.rect(x, y, x + 2, y + 2, "skin")
    c.v(x, y, y + 2, "skin_sh")
    c.v(x + 2, y, y + 2, "skin_dk")
    return c


def torso_side(c, y=18):
    """Hoodie in profile: sloped shoulders, 14 px chest, taper to the waist."""
    top = y
    c.h(28, 35, top, "hoodie_hi")                 # trapezius into the neck
    c.rect(27, top + 1, 36, top + 1, "hoodie")
    c.rect(26, top + 2, 37, top + 3, "hoodie")    # shoulder cap
    c.rect(25, top + 4, 38, top + 8, "hoodie")    # chest, deepest point
    c.rect(25, top + 9, 37, top + 11, "hoodie")   # ribs
    c.rect(26, top + 12, 36, top + 13, "hoodie")  # waist
    c.rect(27, top + 14, 35, top + 15, "hoodie")  # hem, pulled in
    # form shading
    c.v(25, top + 4, top + 11, "hoodie_sh")       # back edge
    c.v(26, top + 12, top + 15, "hoodie_sh")
    c.v(38, top + 4, top + 8, "hoodie_hi")        # chest front
    c.v(37, top + 9, top + 11, "hoodie_sh")
    c.h(27, 35, top + 15, "hoodie_dk")            # hem shadow
    c.s(37, top + 2, "hoodie_hi")                 # shoulder highlight
    c.h(28, 34, top + 1, "hoodie_hi")
    c.s(36, top + 9, "hoodie_sh")                 # armpit crease
    c.s(35, top + 10, "hoodie_sh")
    c.h(29, 34, top + 13, "hoodie_sh")            # pocket line
    c.h(26, 27, top + 5, "hoodie_dk")             # seam at the back of the arm
    c.s(30, top + 2, "metal")                     # zip pull
    c.rect(29, top - 1, 34, top - 1, "hoodie_sh")  # hood roll behind the neck
    c.h(28, 33, top - 1, "hoodie_dk")
    return c


def pelvis(c, y=34):
    """Hip block so the legs grow out of the body, not out of thin air."""
    c.rect(27, y, 35, y + 2, "jeans")
    c.v(27, y, y + 2, "jeans_sh")
    c.h(28, 34, y + 2, "jeans_sh")
    return c


def arm_side(c, sx, sy, swing=0, elbow_out=0, hand=None):
    """Near arm as a real mass: sleeve -> elbow -> forearm -> hand."""
    ex = sx + swing // 2 + elbow_out
    ey = sy + 8
    if hand is None:
        hx, hy = sx + swing, sy + 15
    else:
        hx, hy = hand
    limb(c, sx, sy, ex, ey, 4, "hoodie_hi", "hoodie", "hoodie_hi")
    limb(c, ex, ey, hx, hy, 4, "hoodie", "hoodie_sh", "hoodie_hi")
    c.v(sx - 1, sy, ey, "hoodie_dk")              # crease behind the sleeve
    c.v(sx + 3, sy, ey, "hoodie")
    c.s(ex + 1, ey, "hoodie_sh")                  # elbow crease
    c.h(hx - 1, hx + 1, hy, "skin")               # hand
    c.s(hx - 1, hy, "skin_hi")
    c.s(hx + 1, hy + 1, "skin_sh")
    return c


def leg_side(c, hx, hy, ax, ay, back=False, bend=2):
    """Thigh + shin with a real knee bend; (ax, ay) is the ankle."""
    knee_x = (hx + ax) // 2 + bend
    knee_y = (hy + ay) // 2
    col = "jeans_sh" if back else "jeans"
    hi = "jeans" if back else "jeans_hi"
    # `limb` treats x as the left edge, so offset by half the width to keep
    # each segment centred on the hip, knee and ankle.
    limb(c, hx - 2, hy, knee_x - 2, knee_y, 5, col, "jeans_sh", hi)
    limb(c, knee_x - 2, knee_y, ax - 2, ay, 4, col, "jeans_sh", hi)
    c.s(knee_x, knee_y, "jeans_sh")
    return c


def shoe_side(c, ax, ay, heel_up=0, toe_down=0):
    """8 px sneaker at the ankle, toe to the right; tilts for toe-off/landing.

    heel_up lifts the back of the shoe (toe-off); toe_down tips the toe.
    """
    top = ay - 1 - heel_up
    c.rect(ax - 2, top, ax + 4, top + 2 - toe_down, "shoe")   # upper
    c.h(ax - 2, ax + 4, top, "shoe_sh")                       # laces
    c.h(ax - 1, ax + 2, top + 1 - toe_down, "white")          # side stripe
    c.h(ax - 2, ax + 3, top + 3 - toe_down, "sole")           # sole
    c.s(ax + 4, top + 3 - toe_down, "sole")
    c.s(ax + 4, top + 1 - toe_down, "shoe_sh")                # toe cap
    c.s(ax - 2, top + 1 - toe_down, "shoe_sh")                # heel
    return c
