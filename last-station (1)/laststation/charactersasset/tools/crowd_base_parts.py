"""Front, back and profile parts for the 56 px crowd commuter.

Metrics (64 x 64 cell, feet on row 63):
    cap 7-9 | face 10-16 | neck 17-18 | shoulders 19 | waist 35
    hips 37 | knees 48 | ankles 59 | shoes 60-63
so the figure is 57 px tall, roughly 7.4 heads, and every material uses the
role-named palette in crowd_base_palette.py.
"""

import human_parts as H

HEAD_X, HEAD_Y = 27, 10        # 8 x 7 face
SHOULDER_Y = 19
HIP_Y = 37
KNEE_Y = 48
ANKLE_Y = 59                   # shoe top
GROUND = 63
SIT_HIP = 42
CROUCH_HIP = 43


# --------------------------------------------------------------------------
# primitives
# --------------------------------------------------------------------------
def limb(c, a, b, w, base, sh, hi):
    H.limb(c, a[0] - w // 2, a[1], b[0] - w // 2, b[1], w, base, sh, hi)


def hand(c, p, back=False, grip=False):
    x, y = p
    base = "skin_sh" if back else "skin"
    if grip:
        c.rect(x - 1, y - 1, x + 1, y + 1, base)
        c.s(x - 1, y - 1, "skin_hi" if not back else "skin_sh")
        c.s(x + 1, y + 1, "skin_dk")
        return c
    c.rect(x - 1, y - 1, x + 1, y + 1, base)
    c.s(x - 1, y - 1, "skin_hi" if not back else "skin_sh")
    c.s(x + 1, y + 1, "skin_dk")
    c.s(x - 1, y + 1, "skin_sh")
    return c


def arm_front(c, side, elbow, hand_p, back=False, w=4, grip=False,
              shoulder_y=21):
    sx = 22 if side == "l" else 41
    sy = shoulder_y
    base = "coat_sh" if back else "coat"
    hi = "coat" if back else "coat_hi"
    limb(c, (sx, sy), elbow, w, base, "coat_dk", hi)
    limb(c, elbow, hand_p, w - 1, base, "coat_dk", hi)
    c.h(hand_p[0] - 1, hand_p[0] + 1, hand_p[1] - 1, "coat_dk")   # cuff
    hand(c, hand_p, back=back, grip=grip)
    return c


def arm_side(c, shoulder, elbow, hand_p, w=4, back=False):
    base = "coat_sh" if back else "coat"
    hi = "coat" if back else "coat_hi"
    limb(c, shoulder, elbow, w, base, "coat_dk", hi)
    limb(c, elbow, hand_p, w - 1, base, "coat_dk", hi)
    c.h(hand_p[0] - 1, hand_p[0] + 1, hand_p[1] - 1, "coat_dk")
    hand(c, hand_p, back=back)
    return c


# --------------------------------------------------------------------------
# heads
# --------------------------------------------------------------------------
def head_front(c, x=HEAD_X, y=HEAD_Y, eyes="tired", mouth="flat", cap="worn",
               glasses=True, stache=True, look=0, brow=0, sweat=False,
               screen_light=False, hair="thin"):
    """8 x 7 face; (x, y) is the top-left of the forehead row."""
    # neck
    c.rect(x + 2, y + 7, x + 5, y + 8, "skin")
    c.v(x + 5, y + 7, y + 8, "skin_sh")
    c.h(x + 2, x + 5, y + 8, "skin_sh")
    # skull + jaw
    c.h(x + 1, x + 6, y, "skin")
    c.rect(x, y + 1, x + 7, y + 5, "skin")
    c.h(x + 1, x + 5, y + 6, "skin")
    c.h(x + 1, x + 5, y + 6, "skin_sh")
    # light from the top-left
    c.v(x, y + 2, y + 4, "skin_hi")
    c.v(x + 7, y + 2, y + 5, "skin_sh")
    c.s(x + 1, y + 5, "skin_sh")
    # ears
    c.s(x - 1, y + 2, "skin")
    c.s(x - 1, y + 3, "skin_sh")
    c.s(x + 8, y + 2, "skin")
    c.s(x + 8, y + 3, "skin_sh")
    # receding hairline: short at the temples, bare on top
    if hair == "thin":
        c.s(x + 1, y, "hair")
        c.s(x + 2, y, "hair_sh")
        c.s(x + 5, y, "hair_sh")
        c.s(x + 6, y, "hair")
        c.s(x - 1, y + 1, "hair")
        c.s(x + 8, y + 1, "hair_sh")
    # brows
    c.h(x + 1, x + 2, y + 1 - brow, "hair_sh")
    c.h(x + 5, x + 6, y + 1 - brow, "hair_sh")
    # eyes
    if eyes == "tired":
        c.s(x + 1, y + 2, "eye")
        c.s(x + 2, y + 2, "eye")
        c.s(x + 5, y + 2, "eye")
        c.s(x + 6, y + 2, "eye")
        c.h(x + 1, x + 2, y + 3, "skin_sh")
        c.h(x + 5, x + 6, y + 3, "skin_sh")
    elif eyes == "closed":
        c.h(x + 1, x + 2, y + 2, "eye")
        c.h(x + 5, x + 6, y + 2, "eye")
        c.h(x + 1, x + 2, y + 3, "skin_sh")
    elif eyes == "sleepy":
        c.h(x + 1, x + 2, y + 2, "eye")
        c.h(x + 5, x + 6, y + 2, "eye")
        c.h(x + 1, x + 2, y + 1, "skin_sh")
        c.h(x + 5, x + 6, y + 1, "skin_sh")
    elif eyes == "wide":
        c.rect(x + 1, y + 1, x + 2, y + 2, "white")
        c.rect(x + 5, y + 1, x + 6, y + 2, "white")
        c.s(x + 2, y + 2 + look, "eye")
        c.s(x + 5, y + 2 + look, "eye")
    elif eyes == "down":
        c.h(x + 1, x + 2, y + 3, "eye")
        c.h(x + 5, x + 6, y + 3, "eye")
        c.h(x + 1, x + 2, y + 2, "skin_sh")
    elif eyes == "rolling":
        c.h(x + 1, x + 2, y + 2, "eye")
        c.h(x + 5, x + 6, y + 2, "eye")
        c.s(x + 1, y + 1, "white")
        c.s(x + 5, y + 1, "white")
    elif eyes == "squeeze":
        c.s(x + 1, y + 2, "hair_sh")
        c.s(x + 2, y + 1, "hair_sh")
        c.s(x + 6, y + 2, "hair_sh")
        c.s(x + 5, y + 1, "hair_sh")
    elif eyes == "side":
        c.s(x + 2, y + 2, "eye")
        c.s(x + 6, y + 2, "eye")
        c.h(x + 1, x + 2, y + 3, "skin_sh")
    # glasses: a thin wire rectangle around each eye, bridge left open
    if glasses:
        c.h(x, x + 3, y + 1, "glasses")
        c.h(x, x + 3, y + 3, "glasses")
        c.s(x, y + 2, "glasses")
        c.s(x + 3, y + 2, "glasses")
        c.h(x + 4, x + 7, y + 1, "glasses")
        c.h(x + 4, x + 7, y + 3, "glasses")
        c.s(x + 4, y + 2, "glasses")
        c.s(x + 7, y + 2, "glasses")
        c.s(x + 3, y + 2, "glasses")
        c.s(x - 1, y + 1, "glasses")            # temple arm
    # nose
    c.s(x + 3, y + 4, "skin_sh")
    c.s(x + 4, y + 4, "skin_sh")
    # mustache + mouth, on separate rows so the mustache never eats the mouth
    if stache and mouth != "wide":
        c.h(x + 2, x + 5, y + 5, "hair")
        c.s(x + 1, y + 6, "hair")
        c.s(x + 6, y + 6, "hair_sh")
    elif stache:
        c.s(x + 1, y + 5, "hair")
        c.s(x + 6, y + 5, "hair")
    if mouth == "flat":
        c.h(x + 3, x + 4, y + 6, "mouth")
    elif mouth == "down":
        c.h(x + 2, x + 4, y + 6, "mouth")
        c.s(x + 3, y + 5, "skin_sh")
    elif mouth == "open":
        c.rect(x + 3, y + 6, x + 5, y + 6, "mouth")
        c.s(x + 4, y + 6, "white")
    elif mouth == "wide":                      # yawn
        c.rect(x + 2, y + 5, x + 5, y + 6, "mouth")
        c.h(x + 3, x + 4, y + 5, "white")
        c.s(x + 1, y + 6, "hair")
        c.s(x + 6, y + 6, "hair_sh")
    elif mouth == "grit":
        c.h(x + 3, x + 5, y + 6, "white")
        c.s(x + 4, y + 6, "mouth")
    elif mouth == "smile":
        c.h(x + 3, x + 5, y + 6, "mouth")
        c.s(x + 5, y + 5, "mouth")
    if screen_light:                            # blue phone glow under the chin
        c.h(x + 3, x + 5, y + 6, "screen")
        c.s(x + 4, y + 6, "screen_hi")
    if sweat:
        c.s(x + 8, y + 3, "white")
        c.s(x + 8, y + 4, "screen")
    if cap:
        cap_front(c, x, y, cap)
    return c


def cap_front(c, x, y, mode="worn"):
    """Wool flat cap: low crown, band, brim jutting forward-right."""
    if mode == "off":
        return c
    dy = 1 if mode == "tilt" else 0
    c.h(x + 2, x + 5, y - 3 + dy, "cap")
    c.h(x, x + 7, y - 2 + dy, "cap")
    c.h(x - 1, x + 8, y - 1 + dy, "cap_sh")
    c.h(x - 1, x + 8, y + dy, "cap_sh")
    c.h(x + 5, x + 9, y + dy, "dark")            # brim
    c.s(x + 1, y - 2 + dy, "cap_hi")
    c.s(x + 2, y - 3 + dy, "cap_hi")
    c.s(x + 9, y + dy, "dark")
    return c


def head_back(c, x=HEAD_X, y=HEAD_Y, cap="worn", screen_light=False):
    c.rect(x + 2, y + 7, x + 5, y + 8, "skin_sh")
    c.v(x + 4, y + 7, y + 8, "skin_dk")
    c.rect(x, y, x + 7, y + 6, "hair")
    c.h(x + 1, x + 6, y - 1, "hair")
    c.h(x + 1, x + 5, y - 2, "hair_sh")
    c.h(x, x + 7, y + 3, "hair_sh")              # nape shadow
    c.h(x, x + 7, y + 4, "hair_sh")
    c.v(x + 7, y + 1, y + 5, "hair_sh")
    c.s(x + 1, y - 1, "hair_hi")
    c.s(x + 3, y + 1, "hair_sh")
    c.s(x + 5, y + 2, "hair_sh")
    c.s(x - 1, y + 2, "skin_sh")                 # ears
    c.s(x - 1, y + 3, "skin_dk")
    c.s(x + 8, y + 2, "skin_sh")
    c.s(x + 8, y + 3, "skin_dk")
    if screen_light:
        c.s(x - 2, y + 4, "screen")
        c.s(x - 2, y + 5, "screen_hi")
    if cap:
        cap_front(c, x, y, cap)
    return c


def head_side(c, x=27, y=HEAD_Y, eyes="tired", mouth="flat", cap="worn",
              glasses=True, stache=True, screen_light=False, sweat=False):
    """Profile head facing right; the nose sticks out one pixel past the face."""
    c.rect(x + 2, y + 7, x + 4, y + 8, "skin")
    c.v(x + 4, y + 7, y + 8, "skin_sh")
    # face 7 wide, jaw angled back at the chin
    c.h(x + 2, x + 7, y, "skin")
    c.rect(x + 1, y + 1, x + 7, y + 4, "skin")
    c.h(x + 1, x + 6, y + 5, "skin")
    c.h(x + 2, x + 6, y + 6, "skin")
    c.s(x + 8, y + 2, "skin")                    # nose bridge
    c.s(x + 8, y + 3, "skin")                    # nose tip
    c.s(x + 8, y + 4, "skin_sh")                 # nostril
    c.s(x + 7, y + 5, "skin_sh")                 # upper lip crease
    c.v(x + 1, y + 2, y + 4, "skin_hi")          # lit jaw edge
    c.s(x + 2, y + 5, "skin_sh")
    c.s(x + 1, y + 3, "skin_sh")                 # ear
    c.s(x + 2, y + 3, "skin_dk")
    # hair: receding crown, back mass, short sideburn
    c.h(x + 2, x + 6, y - 1, "hair")
    c.h(x + 1, x + 5, y - 1, "hair")
    c.rect(x - 1, y, x + 1, y + 4, "hair")
    c.s(x, y + 5, "hair_sh")
    c.s(x + 3, y, "hair_sh")
    c.s(x + 2, y + 1, "hair_hi")
    # brow + eye
    c.h(x + 4, x + 5, y + 1, "hair_sh")
    if eyes == "tired":
        c.s(x + 4, y + 2, "eye")
        c.s(x + 4, y + 3, "skin_sh")
    elif eyes == "closed":
        c.h(x + 3, x + 4, y + 2, "eye")
    elif eyes == "down":
        c.s(x + 4, y + 3, "eye")
    elif eyes == "wide":
        c.s(x + 3, y + 2, "white")
        c.s(x + 4, y + 2, "eye")
        c.s(x + 3, y + 3, "white")
    elif eyes == "rolling":
        c.h(x + 3, x + 4, y + 2, "eye")
        c.s(x + 3, y + 1, "white")
    elif eyes == "squeeze":
        c.s(x + 3, y + 2, "hair_sh")
        c.s(x + 4, y + 1, "hair_sh")
    elif eyes == "side":
        c.s(x + 5, y + 2, "eye")
    if glasses:
        c.h(x + 3, x + 6, y + 1, "glasses")
        c.h(x + 3, x + 6, y + 3, "glasses")
        c.s(x + 3, y + 2, "glasses")
        c.s(x + 6, y + 2, "glasses")
        c.h(x + 1, x + 2, y + 1, "glasses")
    if stache:
        c.h(x + 5, x + 7, y + 4, "hair")
        c.s(x + 5, y + 5, "hair_sh")
    if mouth == "flat":
        c.h(x + 5, x + 6, y + 5, "mouth")
    elif mouth == "open":
        c.rect(x + 5, y + 4, x + 6, y + 5, "mouth")
    elif mouth == "down":
        c.s(x + 5, y + 5, "mouth")
        c.s(x + 6, y + 4, "mouth")
    elif mouth == "wide":
        c.rect(x + 5, y + 3, x + 7, y + 5, "mouth")
    elif mouth == "smile":
        c.s(x + 5, y + 5, "mouth")
        c.s(x + 6, y + 4, "mouth")
    if screen_light:
        c.h(x + 3, x + 6, y + 5, "screen")
        c.s(x + 4, y + 4, "screen_hi")
    if sweat:
        c.s(x - 1, y + 2, "white")
        c.s(x - 1, y + 3, "screen")
    if cap:
        # crown, band, brim sticking forward over the brow
        c.h(x + 2, x + 6, y - 3, "cap")
        c.h(x, x + 7, y - 2, "cap")
        c.h(x - 1, x + 7, y - 1, "cap_sh")
        c.h(x - 1, x + 7, y, "cap_sh")
        c.h(x + 7, x + 10, y, "dark")
        c.s(x + 1, y - 2, "cap_hi")
        c.s(x + 2, y - 3, "cap_hi")
    return c


# --------------------------------------------------------------------------
# torso
# --------------------------------------------------------------------------
def coat_front(c, top=SHOULDER_Y, dy=0, lean=0, open_=False):
    x0, x1 = 24 + lean, 39 + lean
    c.h(x0 + 2, x1 - 2, top, "coat_hi")               # sloped shoulders
    c.h(x0, x1, top + 1, "coat")
    c.rect(x0, top + 2, x1, top + 7, "coat")          # chest
    c.rect(x0 + 1, top + 8, x1 - 1, 33 + dy, "coat")  # waist
    c.rect(x0, 34 + dy, x1, 36 + dy, "coat")          # flared hem
    c.h(x0, x1, 37 + dy, "coat_sh")
    c.v(x0, top + 2, 33 + dy, "coat_hi")
    c.v(x1, top + 2, 33 + dy, "coat_sh")
    c.v(x1 - 1, 34 + dy, 36 + dy, "coat_sh")
    c.h(x0 + 2, x1 - 2, 36 + dy, "coat_sh")
    # shirt + lapels
    c.h(x0 + 6, x0 + 9, top + 1, "shirt")
    c.h(x0 + 7, x0 + 8, top + 2, "shirt")
    c.s(x0 + 7, top + 3, "shirt_sh")
    c.h(x0 + 3, x0 + 5, top + 1, "coat_sh")
    c.s(x0 + 4, top + 2, "coat_sh")
    c.h(x0 + 10, x0 + 12, top + 1, "coat_sh")
    c.s(x0 + 11, top + 2, "coat_sh")
    # buttoned front, three dull buttons
    c.v(x0 + 7, top + 4, 35 + dy, "coat_dk")
    c.s(x0 + 8, top + 5, "accent")
    c.s(x0 + 8, top + 10, "accent")
    c.s(x0 + 8, top + 15, "accent")
    # pocket flaps + creases
    c.h(x0 + 1, x0 + 3, 31 + dy, "coat_sh")
    c.s(x0 + 1, 32 + dy, "coat_sh")
    c.h(x0 + 11, x0 + 13, 31 + dy, "coat_sh")
    c.s(x0 + 13, 32 + dy, "coat_sh")
    c.h(x0 + 2, x0 + 5, 27 + dy, "coat_sh")
    c.h(x0 + 10, x0 + 13, 29 + dy, "coat_sh")
    c.s(x0 + 6, 35 + dy, "coat_sh")
    return c


def coat_back(c, top=SHOULDER_Y, dy=0, lean=0):
    x0, x1 = 24 + lean, 39 + lean
    c.h(x0 + 2, x1 - 2, top, "coat_hi")
    c.h(x0, x1, top + 1, "coat")
    c.rect(x0, top + 2, x1, 36 + dy, "coat")
    c.h(x0, x1, 37 + dy, "coat_sh")
    c.v(x0, top + 2, 36 + dy, "coat_hi")
    c.v(x1, top + 2, 36 + dy, "coat_sh")
    # collar, shoulder yoke and the centre seam
    c.h(x0 + 5, x0 + 10, top, "coat_sh")
    c.h(x0 + 6, x0 + 9, top + 1, "coat_dk")
    c.h(x0 + 3, x1 - 3, top + 3, "coat_sh")
    c.v(x0 + 7, top + 3, 35 + dy, "coat_sh")
    c.h(x0 + 4, x0 + 10, 33 + dy, "coat_dk")
    c.s(x0 + 7, 34 + dy, "accent")
    c.s(x0 + 7, 36 + dy, "accent")
    # back creases
    c.h(x0 + 2, x0 + 5, 27 + dy, "coat_sh")
    c.h(x0 + 10, x0 + 12, 25 + dy, "coat_sh")
    c.s(x0 + 3, 31 + dy, "coat_dk")
    c.s(x0 + 12, 34 + dy, "coat_dk")
    c.h(x0 + 2, x1 - 2, 35 + dy, "coat_sh")
    return c


def coat_side(c, top=SHOULDER_Y, dy=0):
    c.h(29, 35, top, "coat_hi")
    c.h(27, 36, top + 1, "coat")
    c.rect(27, top + 2, 36, top + 7, "coat")
    c.rect(28, top + 8, 36, 33 + dy, "coat")
    c.rect(27, 34 + dy, 36, 36 + dy, "coat")
    c.h(27, 36, 37 + dy, "coat_sh")
    c.v(27, top + 2, 36 + dy, "coat_sh")               # back edge
    c.v(36, top + 2, 33 + dy, "coat_hi")               # chest edge
    c.h(31, 35, top + 3, "coat_sh")                    # collar
    c.s(35, top + 2, "shirt")
    c.h(29, 34, 31 + dy, "coat_sh")                    # pocket
    c.s(35, 26 + dy, "accent")
    c.s(35, 31 + dy, "accent")
    c.h(29, 33, 34 + dy, "coat_sh")
    c.s(32, top + 9, "coat_dk")
    c.s(33, top + 10, "coat_sh")
    return c


def pelvis_front(c, top=HIP_Y, dy=0, lean=0):
    x0, x1 = 26 + lean, 37 + lean
    c.rect(x0, top - 2 + dy, x1, top + 2 + dy, "pants")
    c.h(x0, x1, top - 2 + dy, "pants_sh")
    c.v(x0, top - 2 + dy, top + 2 + dy, "pants_sh")
    c.s(x0 + 5, top, "pants_sh")
    return c


# --------------------------------------------------------------------------
# legs + shoes
# --------------------------------------------------------------------------
def leg_front(c, cx, hip_y, ankle_x, ankle_y, knee_x=None, back=False,
              lifted=0):
    col = "pants_sh" if back else "pants"
    hi = "pants" if back else "pants_sh"
    kx = cx if knee_x is None else knee_x
    ky = (hip_y + ankle_y) // 2
    limb(c, (cx, hip_y), (kx, ky), 5, col, "pants_sh", hi)
    limb(c, (kx, ky), (ankle_x, ankle_y), 4, col, "pants_sh", hi)
    c.s(kx, ky, "pants_sh")
    c.h(ankle_x - 2, ankle_x + 1, ankle_y - 1, "pants_sh")
    if lifted:
        c.h(ankle_x - 2, ankle_x + 1, ankle_y - 1, "pants_sh")
    return c


def shoe_front(c, cx, bottom=GROUND, back=False):
    col = "shoe_sh" if back else "shoe"
    c.rect(cx - 3, bottom - 3, cx + 3, bottom - 1, col)
    c.h(cx - 3, cx + 3, bottom - 3, "shoe_sh")
    c.s(cx - 2, bottom - 2, "shoe_sh")
    c.s(cx + 2, bottom - 2, col)
    c.h(cx - 3, cx + 3, bottom - 1, "shoe_sh")
    c.h(cx - 3, cx + 3, bottom, "sole")
    c.s(cx - 3, bottom, "shoe_sh")
    return c


def leg_side(c, hip, knee, ankle, back=False):
    col = "pants_sh" if back else "pants"
    hi = "pants" if back else "pants_sh"
    limb(c, hip, knee, 5, col, "pants_sh", hi)
    limb(c, knee, ankle, 4, col, "pants_sh", hi)
    c.s(knee[0], knee[1], "pants_sh")
    c.h(ankle[0] - 2, ankle[0] + 1, ankle[1] - 1, "pants_sh")
    return c


def shoe_side(c, ankle, bottom=GROUND, back=False, heel_up=0):
    x = ankle[0]
    b = bottom - heel_up
    col = "shoe_sh" if back else "shoe"
    c.rect(x - 2, b - 3, x + 5, b - 1, col)
    c.h(x - 2, x + 5, b - 3, "shoe_sh")
    c.s(x + 4, b - 2, "shoe_sh")
    c.h(x - 2, x + 5, b - 1, "shoe_sh")
    c.h(x - 2, x + 5, b, "sole")
    c.s(x - 2, b, "shoe_sh")
    return c


# --------------------------------------------------------------------------
# props + effects
# --------------------------------------------------------------------------
def phone(c, x, y, glow=True, up=False):
    c.rect(x, y, x + 3, y + 5, "dark")
    c.rect(x + 1, y + 1, x + 3, y + 4, "screen" if glow else "pants_sh")
    if glow:
        c.s(x + 1, y + 1, "screen_hi")
    if up:
        c.s(x, y + 6, "skin")
    return c


def newspaper(c, x, y, w=15, h=9, turn=0):
    """Unfolded broadsheet, headline block left, text lines on both pages."""
    c.rect(x, y, x + w - 1, y + h - 1, "paper")
    c.h(x, x + w - 1, y, "paper_sh")
    c.v(x + w // 2, y + 1, y + h - 1, "paper_sh")
    for r in range(y + 3, y + h - 1, 2):
        c.h(x + 1, x + w // 2 - 1, r, "paper_sh")
        c.h(x + w // 2 + 1, x + w - 2, r, "paper_sh")
    c.h(x + 2, x + 5, y + 1, "dark")
    c.h(x + w // 2 + 1, x + w // 3 + 4, y + 1, "dark")
    c.h(x, x + w - 1, y + h - 1, "paper_sh")
    if turn:
        c.h(x + w // 2 + 1, x + w - 2, y, "white")
        c.s(x + w - 1, y + 1, "white")
    return c


def rolled_paper(c, x, y, h=11):
    """Folded newspaper rolled into a baton, one hand around the middle."""
    c.rect(x, y, x + 2, y + h - 1, "paper")
    c.v(x, y, y + h - 1, "paper_sh")
    c.h(x, x + 2, y, "paper_sh")
    c.h(x, x + 2, y + h - 1, "paper_sh")
    c.h(x, x + 2, y + 5, "paper_sh")
    c.s(x + 1, y + 2, "dark")                     # headline ink
    c.s(x + 1, y + 7, "dark")
    return c


def rail(c, x0=8, x1=55, y=2):
    c.h(x0, x1, y, "metal")
    c.h(x0, x1, y + 1, "metal")
    c.s(x0, y, "white")
    c.v(42, y + 1, y + 7, "metal")
    c.h(40, 45, y + 7, "metal")
    c.s(42, y + 7, "dark")
    return c


def pole(c, x=43, y0=2, y1=63):
    c.rect(x, y0, x + 1, y1, "metal")
    c.v(x, y0, y1, "white")
    c.v(x + 1, y0, y1, "dark")
    return c


def watch(c, x, y):
    c.rect(x, y, x + 2, y + 1, "metal")
    c.s(x + 1, y, "accent")
    return c


def cone(c, x, y, n=14):
    """Phone flashlight: a 14 px wedge opening up and to the right."""
    for i in range(n):
        left = x + i // 3
        right = x + 4 + (i * 2) // 3
        c.h(left, right, y - i, "light")
        if i % 3 == 0:
            c.s(left, y - i, "white")
    return c


def puff(c, x, y, col="white"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x + 1, y - 1, col)
    c.s(x + 1, y + 1, "shirt_sh")
    return c


def dots(c, x, y, col="white"):
    c.s(x, y, col)
    c.s(x + 2, y, col)
    c.s(x + 4, y, col)
    return c


def mark(c, x, y, col="shirt"):
    c.s(x, y, col)
    c.s(x, y + 1, col)
    c.s(x, y + 3, col)
    return c


def motion(c, x, y, n=2, col="white"):
    for i in range(n):
        c.h(x + i * 2, x + i * 2 + 1, y + i, col)
    return c


def sweat(c, x, y):
    c.s(x, y, "white")
    c.s(x, y + 1, "white")
    c.s(x, y + 2, "screen")
    return c


def zee(c, x, y, col="white"):
    c.h(x, x + 3, y, col)
    c.s(x + 3, y + 1, col)
    c.s(x + 2, y + 2, col)
    c.s(x + 1, y + 3, col)
    c.h(x, x + 3, y + 4, col)
    return c


def dust(c, x, y, col="shirt"):
    c.s(x, y, col)
    c.s(x + 2, y, "shirt_sh")
    c.s(x + 1, y - 1, col)
    return c


def sparkle(c, x, y, col="white"):
    c.s(x, y, col)
    c.s(x - 1, y, col)
    c.s(x + 1, y, col)
    c.s(x, y - 1, col)
    c.s(x, y + 1, col)
    return c
