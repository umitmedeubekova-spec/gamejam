"""All 24 rows of the 56 px realistic crowd commuter (variant C).

View plan: idle and reaction rows use the front, back and profile views; the
walks cycle through all three. Seated and crouched rows keep the same head,
coat and palette so they blend into the standing set.
"""

import crowd_base_parts as P
from crowd_base_palette import canvas, dim

HEAD_X, HEAD_Y = P.HEAD_X, P.HEAD_Y

# foot trajectories for the 8-frame walk: one foot, the other is shifted by 4
STRIDE = [6, 3, 0, -4, -6, -3, 0, 4]
LIFT8 = [0, 0, 0, 0, 0, 3, 4, 3]
BOB8 = [0, 1, 1, 0, 0, 1, 1, 0]
SWING8 = [-2, -1, 0, 1, 2, 1, 0, -1]


# --------------------------------------------------------------------------
# standing figures
# --------------------------------------------------------------------------
def figure_front(c, dy=0, head_dx=0, head_dy=0, eyes="tired", mouth="flat",
                 cap="worn", lean=0, legs=None, arms="down", back=False,
                 screen_light=False, glasses=True):
    if legs is None:
        legs = [("l", 28, 27, 59, 28), ("r", 35, 36, 59, 35)]
    for _, cx, ax, ay, kx in legs:
        P.leg_front(c, cx, P.HIP_Y + dy, ax, ay, knee_x=kx, back=back)
    for _, cx, ax, ay, _k in legs:
        bottom = 63 - max(0, 59 - ay)
        P.shoe_front(c, ax, bottom, back=back)
    P.pelvis_front(c, P.HIP_Y, dy, lean)
    P.coat_front(c, P.SHOULDER_Y + dy, dy, lean)
    if isinstance(arms, str) and arms == "down":
        P.arm_front(c, "l", (22 + lean, 32 + dy), (21 + lean, 40 + dy),
                    back=back)
        P.arm_front(c, "r", (41 + lean, 32 + dy), (42 + lean, 40 + dy),
                    back=back)
    elif isinstance(arms, list):
        for spec in arms:
            side, elbow, hp = spec[:3]
            grip = len(spec) > 3 and spec[3]
            P.arm_front(c, side, (elbow[0] + lean, elbow[1] + dy),
                        (hp[0] + lean, hp[1] + dy), back=back, grip=grip)
    hx = HEAD_X + head_dx + lean
    hy = HEAD_Y + dy + head_dy
    if back:
        P.head_back(c, hx, hy, cap=cap, screen_light=screen_light)
    else:
        P.head_front(c, hx, hy, eyes=eyes, mouth=mouth, cap=cap,
                     screen_light=screen_light, glasses=glasses)
    return c


def figure_back(c, dy=0, head_dx=0, head_dy=0, cap="worn", lean=0, legs=None,
                arms="down", screen_light=False):
    return figure_front(c, dy=dy, head_dx=head_dx, head_dy=head_dy,
                        cap=cap, lean=lean, legs=legs, arms=arms, back=True,
                        screen_light=screen_light)


def figure_side(c, phase=None, dy=0, head_dy=0, eyes="tired", mouth="flat",
                arm=None, cap="worn", screen_light=False, lean=0,
                near_leg=None, far_leg=None):
    """Profile figure facing right; (ax, ay) is an ankle, knee bends forward."""
    hip_y = P.HIP_Y + dy
    if near_leg is None:
        if phase is None:
            near_leg = (33, 59)
        else:
            near_leg = (33 + STRIDE[phase], 59 - LIFT8[phase])
    if far_leg is None:
        if phase is None:
            far_leg = (29, 59)
        else:
            k = (phase + 4) % 8
            far_leg = (29 + STRIDE[k], 59 - LIFT8[k])
    for ankle, back in ((far_leg, True), (near_leg, False)):
        ax, ay = ankle
        knee = ((31 if back else 33) + ax) // 2 + 2
        ky = (hip_y + ay) // 2
        P.leg_side(c, (31 if back else 34, hip_y), (knee, ky), (ax, ay),
                   back=back)
        P.shoe_side(c, (ax, ay), 63 - max(0, 59 - ay), back=back)
    P.coat_side(c, P.SHOULDER_Y + dy, dy)
    if arm is not None:
        elbow, hp = arm
        P.arm_side(c, (35, 21 + dy), (elbow[0] + lean, elbow[1] + dy),
                   (hp[0] + lean, hp[1] + dy))
    else:
        P.arm_side(c, (35, 21 + dy), (35 + lean, 32 + dy),
                   (35 + lean, 40 + dy))
    P.head_side(c, HEAD_X + 1 + lean, HEAD_Y + dy + head_dy, eyes=eyes,
                mouth=mouth, cap=cap, screen_light=screen_light)
    return c


# --------------------------------------------------------------------------
# crouched figures
# --------------------------------------------------------------------------
def crouch_front(c, dy=0, head_dx=0, head_dy=0, eyes="tired", mouth="flat",
                 cap="worn", arms="knees", back=False):
    col = "pants_sh" if back else "pants"
    hi = "pants" if back else "pants_sh"
    # deep squat: hips at seat height, knees fold out past the coat
    P.shoe_front(c, 25, 63, back=back)
    P.shoe_front(c, 38, 63, back=back)
    for hip_x, knee_x, ankle_x in ((27, 21, 25), (36, 42, 38)):
        P.limb(c, (hip_x, 47 + dy), (knee_x, 48 + dy), 6, col,
               "pants_sh", hi)
        P.limb(c, (knee_x, 48 + dy), (ankle_x, 59), 5, col,
               "pants_sh", hi)
        c.s(knee_x, 48 + dy, "pants_sh")
        c.h(ankle_x - 2, ankle_x + 2, 58, "pants_sh")
    # squat coat, hem over the hip
    x0, x1, top = 23, 40, 30 + dy
    c.h(x0 + 2, x1 - 2, top, "coat_hi")
    c.h(x0, x1, top + 1, "coat")
    c.rect(x0, top + 2, x1, top + 15, "coat")
    c.h(x0, x1, top + 16, "coat_sh")
    c.v(x0, top + 2, top + 15, "coat_hi")
    c.v(x1, top + 2, top + 15, "coat_sh")
    if back:
        c.h(x0 + 5, x1 - 5, top, "coat_sh")
        c.v(31, top + 2, top + 15, "coat_sh")
        c.h(x0 + 2, x1 - 2, top + 2, "coat_sh")
        c.s(31, top + 7, "accent")
        c.h(x0 + 3, x1 - 3, top + 14, "coat_sh")
    else:
        c.h(x0 + 6, x0 + 10, top + 1, "shirt")
        c.s(x0 + 7, top + 2, "shirt_sh")
        c.h(x0 + 3, x0 + 5, top + 2, "coat_sh")
        c.h(x0 + 11, x1 - 1, top + 2, "coat_sh")
        c.v(x0 + 7, top + 3, top + 14, "coat_dk")
        c.s(x0 + 8, top + 5, "accent")
        c.s(x0 + 8, top + 10, "accent")
        c.h(x0 + 1, x0 + 3, top + 10, "coat_sh")
        c.h(x0 + 13, x1 - 1, top + 10, "coat_sh")
    hx, hy = HEAD_X + head_dx, 21 + dy + head_dy
    if back:
        P.head_back(c, hx, hy, cap=cap)
    else:
        P.head_front(c, hx, hy, eyes=eyes, mouth=mouth, cap=cap)
    sy = 32 + dy
    if arms == "knees":
        P.arm_front(c, "l", (18, 40 + dy), (22, 47 + dy), shoulder_y=sy)
        P.arm_front(c, "r", (45, 40 + dy), (41, 47 + dy), shoulder_y=sy)
    elif arms == "head":
        P.arm_front(c, "l", (17, 35 + dy), (25, 23 + dy), grip=True,
                    shoulder_y=sy)
        P.arm_front(c, "r", (46, 35 + dy), (37, 23 + dy), grip=True,
                    shoulder_y=sy)
    elif arms == "rummage":
        P.arm_front(c, "l", (20, 36 + dy), (24, 43 + dy), shoulder_y=sy)
        P.arm_front(c, "r", (44, 41 + dy), (40, 47 + dy), shoulder_y=sy)
    return c


# --------------------------------------------------------------------------
# seated figures
# --------------------------------------------------------------------------
def sit_front(c, dy=0, head_dx=0, head_dy=0, eyes="tired", mouth="flat",
              cap="worn", arms="lap", back=False, screen_light=False):
    col = "pants_sh" if back else "pants"
    hi = "pants" if back else "pants_sh"
    # knees fall open past the coat, shins drop to the floor
    P.shoe_front(c, 23, 63, back=back)
    P.shoe_front(c, 40, 63, back=back)
    for hip_x, knee_x, ankle_x in ((27, 22, 23), (36, 41, 40)):
        P.limb(c, (hip_x, 50 + dy), (knee_x, 50 + dy), 6, col,
               "pants_sh", hi)
        P.limb(c, (knee_x, 50 + dy), (ankle_x, 59), 5, col,
               "pants_sh", hi)
        c.s(knee_x, 50 + dy, "pants_sh")
        c.h(ankle_x - 2, ankle_x + 2, 58, "pants_sh")
    # seated coat
    x0, x1, top = 24, 39, 28 + dy
    c.h(x0 + 2, x1 - 2, top, "coat_hi")
    c.h(x0, x1, top + 1, "coat")
    c.rect(x0, top + 2, x1, top + 19, "coat")
    c.h(x0, x1, top + 20, "coat_sh")
    c.v(x0, top + 2, top + 19, "coat_hi")
    c.v(x1, top + 2, top + 19, "coat_sh")
    if back:
        c.h(x0 + 5, x1 - 5, top, "coat_sh")
        c.v(31, top + 2, top + 19, "coat_sh")
        c.h(x0 + 2, x1 - 2, top + 2, "coat_sh")
        c.s(31, top + 7, "accent")
        c.s(31, top + 14, "accent")
        c.h(x0 + 3, x1 - 3, top + 18, "coat_sh")
    else:
        c.h(x0 + 6, x0 + 10, top + 1, "shirt")
        c.s(x0 + 7, top + 2, "shirt_sh")
        c.h(x0 + 3, x0 + 5, top + 2, "coat_sh")
        c.h(x0 + 11, x1 - 1, top + 2, "coat_sh")
        c.v(x0 + 7, top + 3, top + 18, "coat_dk")
        c.s(x0 + 8, top + 5, "accent")
        c.s(x0 + 8, top + 11, "accent")
        c.s(x0 + 8, top + 16, "accent")
        c.h(x0 + 1, x0 + 3, top + 12, "coat_sh")
        c.h(x0 + 12, x1 - 1, top + 12, "coat_sh")
    hx, hy = HEAD_X + head_dx, 19 + dy + head_dy
    if back:
        P.head_back(c, hx, hy, cap=cap)
    else:
        P.head_front(c, hx, hy, eyes=eyes, mouth=mouth, cap=cap,
                     screen_light=screen_light)
    sy = 30 + dy
    if arms == "lap":
        P.arm_front(c, "l", (20, 40 + dy), (26, 48 + dy), shoulder_y=sy)
        P.arm_front(c, "r", (43, 40 + dy), (37, 48 + dy), shoulder_y=sy)
    elif arms == "chest":
        P.arm_front(c, "l", (24, 43 + dy), (29, 39 + dy), shoulder_y=sy)
        P.arm_front(c, "r", (39, 43 + dy), (35, 39 + dy), shoulder_y=sy)
    return c


def sit_side(c, dy=0, head_dy=0, eyes="tired", mouth="flat", cap="worn",
             arm=True, paper=False):
    # thigh forward at seat height, shin down under the knee
    P.limb(c, (31, 48 + dy), (42, 47 + dy), 6, "pants", "pants_sh",
           "pants_sh")
    c.rect(41, 48 + dy, 44, 59, "pants")
    c.h(41, 44, 59, "pants_sh")
    P.shoe_side(c, (43, 59))
    # seated torso with the hem above the thigh
    x0, x1, top = 27, 36, 28 + dy
    c.h(29, 35, top, "coat_hi")
    c.h(x0, x1, top + 1, "coat")
    c.rect(x0, top + 2, x1, top + 17, "coat")
    c.h(x0, x1, top + 18, "coat_sh")
    c.v(x0, top + 2, top + 17, "coat_sh")
    c.v(x1, top + 2, top + 17, "coat_hi")
    c.h(31, 35, top + 2, "coat_sh")               # collar
    c.s(35, top + 1, "shirt")
    c.h(29, 34, top + 11, "coat_sh")              # pocket
    c.s(35, top + 7, "accent")
    c.s(35, top + 14, "accent")
    c.h(29, 33, top + 16, "coat_sh")
    # newspaper resting on the lap, knee still readable past its edge
    if paper:
        P.newspaper(c, 27, 40 + dy, 12, 8)
    if arm:
        P.arm_side(c, (34, 32 + dy), (37, 38 + dy), (35, 43 + dy))
    P.head_side(c, HEAD_X + 1, HEAD_Y + 9 + dy + head_dy, eyes=eyes,
                mouth=mouth, cap=cap)
    return c


# --------------------------------------------------------------------------
# rows
# --------------------------------------------------------------------------
def row_idle_front():
    out = []
    # 0-1: thumb-scrolling the phone, screen lighting the chin
    for i in range(2):
        c = figure_front(canvas(), head_dy=1, eyes="down", mouth="flat",
                         arms="none", screen_light=True)
        P.phone(c, 31, 25)
        P.arm_front(c, "l", (25, 31), (30, 31))
        P.arm_front(c, "r", (39, 31), (36, 31))
        if i == 1:
            c.s(36, 30, "screen_hi")
        out.append(c)
    # 2: holding the handrail
    c = figure_front(canvas(), head_dx=-1, dy=0, eyes="tired",
                     arms=[("r", (41, 13), (41, 4), True),
                           ("l", (22, 32), (21, 40))])
    P.rail(c)
    P.hand(c, (41, 4), grip=True)
    out.append(c)
    # 3: a yawn, one arm stretching up
    c = figure_front(canvas(), head_dy=-1, eyes="closed", mouth="wide",
                     arms=[("l", (22, 12), (23, 5)),
                           ("r", (41, 32), (42, 40))])
    out.append(c)
    # 4: checking the watch
    c = figure_front(canvas(), head_dy=1, eyes="down", mouth="flat",
                     arms=[("l", (26, 31), (33, 29)),
                           ("r", (41, 32), (42, 40))])
    P.watch(c, 31, 30)
    out.append(c)
    # 5: tired blink
    out.append(figure_front(canvas(), eyes="closed"))
    return out


def row_idle_back():
    out = []
    for i in range(2):
        c = figure_back(canvas(), head_dx=(-1 if i == 0 else 1), dy=0)
        c.s(43 + (1 if i else 0), 33, "screen")
        c.s(43 + (1 if i else 0), 34, "screen_hi")
        out.append(c)
    c = figure_back(canvas(), head_dx=-1,
                    arms=[("r", (41, 13), (41, 4), True),
                          ("l", (22, 32), (21, 40))])
    P.rail(c)
    P.hand(c, (41, 4), back=True, grip=True)
    out.append(c)
    c = figure_back(canvas(), head_dy=-1,
                    arms=[("l", (22, 12), (23, 5)),
                          ("r", (41, 32), (42, 40))])
    out.append(c)
    c = figure_back(canvas(), head_dy=1,
                    arms=[("l", (26, 31), (33, 29)),
                          ("r", (41, 32), (42, 40))])
    P.watch(c, 31, 30)
    out.append(c)
    out.append(figure_back(canvas(), dy=-1, head_dx=1))
    return out


def row_idle_side():
    out = []
    for i in range(2):
        c = figure_side(canvas(), head_dy=1, eyes="down",
                        arm=((38, 31), (39, 27)))
        P.phone(c, 38, 24)
        P.hand(c, (39, 30))
        if i == 1:
            c.s(40, 27, "screen_hi")
        out.append(c)
    c = figure_side(canvas(), eyes="tired", arm=((38, 12), (39, 4)))
    P.rail(c)
    P.hand(c, (39, 4), grip=True)
    out.append(c)
    c = figure_side(canvas(), head_dy=-1, eyes="closed", mouth="wide")
    out.append(c)
    c = figure_side(canvas(), head_dy=1, eyes="down",
                    arm=((38, 31), (40, 30)))
    P.watch(c, 39, 31)
    out.append(c)
    out.append(figure_side(canvas(), head_dy=0, eyes="tired"))
    return out


def row_walk_front():
    out = []
    for i in range(8):
        dy = BOB8[i]
        lift_l = LIFT8[i]
        lift_r = LIFT8[(i + 4) % 8]
        legs = [("l", 28, 27 + (1 if lift_l else 0), 59 - lift_l, 28),
                ("r", 35, 36 - (1 if lift_r else 0), 59 - lift_r, 35)]
        s = SWING8[i]
        c = figure_front(canvas(), dy=dy, head_dy=1, eyes="down",
                         legs=legs,
                         arms=[("l", (22, 32 + dy), (21 + s // 2, 40 + dy)),
                               ("r", (41, 32 + dy), (42 - s // 2, 40 + dy))])
        P.rolled_paper(c, 20 + s // 2, 34 + dy)
        P.hand(c, (21 + s // 2, 40 + dy))
        out.append(c)
    return out


def row_walk_back():
    out = []
    for i in range(8):
        dy = BOB8[i]
        lift_l = LIFT8[i]
        lift_r = LIFT8[(i + 4) % 8]
        legs = [("l", 28, 27 + (1 if lift_l else 0), 59 - lift_l, 28),
                ("r", 35, 36 - (1 if lift_r else 0), 59 - lift_r, 35)]
        s = SWING8[i]
        c = figure_back(canvas(), dy=dy, head_dy=1, legs=legs,
                        arms=[("l", (22, 32 + dy), (21 + s // 2, 40 + dy)),
                              ("r", (41, 32 + dy), (42 - s // 2, 40 + dy))])
        P.rolled_paper(c, 20 + s // 2, 34 + dy)
        P.hand(c, (21 + s // 2, 40 + dy), back=True)
        out.append(c)
    return out


def row_walk_side():
    out = []
    for i in range(8):
        c = figure_side(canvas(), phase=i, dy=BOB8[i], head_dy=1,
                        eyes="down", arm=((37, 32), (38 + SWING8[i], 40)))
        P.rolled_paper(c, 37 + SWING8[i], 35)
        P.hand(c, (38 + SWING8[i], 40))
        out.append(c)
    return out


def row_push_stumble():
    out = []
    out.append(figure_front(canvas(), eyes="tired"))
    # the bump arrives
    c = figure_front(canvas(), head_dy=-1, head_dx=1, eyes="wide",
                     mouth="open",
                     arms=[("l", (18, 30), (14, 27)),
                           ("r", (44, 30), (47, 27))])
    P.mark(c, 8, 8)
    P.motion(c, 52, 24, 2)
    out.append(c)
    # losing balance backwards
    c = figure_front(canvas(), head_dy=-2, head_dx=2, dy=1, eyes="wide",
                     mouth="open",
                     legs=[("l", 28, 27, 59, 28), ("r", 35, 37, 55, 35)],
                     arms=[("l", (17, 28), (12, 22)),
                           ("r", (45, 28), (49, 22))])
    P.mark(c, 6, 6)
    P.motion(c, 53, 20, 2)
    out.append(c)
    # catches himself, arms forward
    c = figure_front(canvas(), dy=2, head_dy=1, eyes="wide", mouth="open",
                     arms=[("l", (23, 32), (28, 34)),
                           ("r", (40, 32), (37, 34))])
    P.motion(c, 24, 42, 2)
    out.append(c)
    # annoyed exhale
    c = figure_front(canvas(), dy=1, eyes="rolling", mouth="down")
    P.puff(c, 44, 15)
    P.dots(c, 44, 12)
    out.append(c)
    out.append(figure_front(canvas(), eyes="tired", mouth="down"))
    return out


def row_annoyed():
    out = []
    for i in range(3):
        c = figure_front(canvas(), head_dx=(0, 1, 1)[i],
                         head_dy=(0, 0, 1)[i], eyes="rolling", mouth="down")
        out.append(c)
    c = figure_front(canvas(), head_dx=1, head_dy=1, dy=1, eyes="rolling",
                     mouth="down")
    P.puff(c, 44, 14)
    P.puff(c, 47, 12)
    out.append(c)
    c = figure_front(canvas(), head_dx=1, dy=2, eyes="tired", mouth="down")
    P.dots(c, 44, 13)
    P.dots(c, 43, 15)
    out.append(c)
    out.append(figure_front(canvas(), eyes="tired", mouth="flat"))
    return out


def row_scared_hold():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, 1, -1, 0)[i]
        c = figure_front(canvas(), head_dx=dx, eyes="wide", mouth="open",
                         arms=[("l", (26, 30), (44, 20), True),
                               ("r", (43, 30), (44, 27), True)], lean=dx)
        P.pole(c, 44)
        P.hand(c, (44, 20), grip=True)
        P.hand(c, (44, 27), grip=True)
        P.sweat(c, 23, 9)
        if i % 2:
            P.motion(c, 14, 44, 2)
        out.append(c)
    return out


def row_flashlight():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, 1, -1, 0)[i]
        c = figure_front(canvas(), head_dx=dx, eyes="wide",
                         mouth="open" if i % 2 else "flat",
                         arms=[("r", (41, 27), (39, 20)),
                               ("l", (22, 32), (21, 40))])
        c = dim(c)
        P.phone(c, 38, 16)
        P.hand(c, (39, 21))
        P.cone(c, 42, 16, 14)
        out.append(c)
    return out


def row_earthquake():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, 1, -1, 0)[i]
        c = figure_front(canvas(), head_dx=dx, dy=abs(dx), eyes="wide",
                         mouth="open",
                         arms=[("r", (41, 12), (41, 3), True),
                               ("l", (18, 29), (13, 25))], lean=dx)
        P.rail(c)
        P.hand(c, (41, 3), grip=True)
        if i % 2:
            P.motion(c, 5, 40, 2)
            P.motion(c, 54, 22, 2)
            c.h(23, 33, 37, "coat_hi")          # coat tail flutters
        out.append(c)
    return out


def row_crouch_scared():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, 1, -1, 0)[i]
        c = crouch_front(canvas(), head_dx=dx, eyes="squeeze", mouth="open",
                         arms="head")
        if i % 2:
            P.motion(c, 5, 52, 2)
            P.motion(c, 55, 46, 2)
        out.append(c)
    return out


def row_crouch_down():
    out = []
    out.append(figure_front(canvas(), eyes="tired"))
    # bend forward, one hand reaching for the shoe
    c = figure_front(canvas(), dy=2, head_dy=3, eyes="down",
                     arms=[("l", (24, 40), (28, 46)),
                           ("r", (41, 32), (42, 40))])
    out.append(c)
    c = crouch_front(canvas(), head_dy=1, eyes="down", arms="knees")
    out.append(c)
    for i in range(3):
        c = crouch_front(canvas(), head_dx=(0, 1, 0)[i], head_dy=1,
                         eyes="down", arms="knees")
        P.hand(c, (37, 55 + (i % 2)))            # fingers on the laces
        P.arm_front(c, "r", (44, 42), (38, 55 + (i % 2)), shoulder_y=32)
        if i == 2:
            P.dots(c, 44, 30)
        out.append(c)
    return out


def row_crouch_idle_front():
    out = []
    for i in range(6):
        c = crouch_front(canvas(), head_dx=(-1, 0, 1, 1, 0, -1)[i],
                         head_dy=(1, 0, 0, 1, 0, 0)[i],
                         eyes="tired", mouth="flat", arms="rummage")
        if i in (1, 3, 5):
            P.hand(c, (24, 43 + (i % 2)))         # hand in the coat pocket
            P.arm_front(c, "l", (20, 37), (24, 43 + (i % 2)), shoulder_y=32)
        if i == 4:
            P.dots(c, 43, 33)
        out.append(c)
    return out


def row_crouch_idle_back():
    out = []
    for i in range(6):
        c = crouch_front(canvas(), head_dx=(1, 0, -1, 0, 1, 0)[i],
                         head_dy=(0, 1, 0, 1, 0, 0)[i],
                         arms="knees", back=True)
        if i in (2, 4):
            P.arm_front(c, "r", (43, 40), (34, 44), back=True, shoulder_y=32)
        out.append(c)
    return out


def row_stand_up():
    out = []
    out.append(crouch_front(canvas(), eyes="tired", arms="knees"))
    out.append(crouch_front(canvas(), head_dy=-2, eyes="tired",
                            arms="knees"))
    c = figure_front(canvas(), dy=3, head_dy=2, eyes="down",
                     arms=[("l", (23, 38), (27, 44)),
                           ("r", (40, 38), (36, 44))])
    out.append(c)
    c = figure_front(canvas(), dy=1, eyes="tired")
    out.append(c)
    c = figure_front(canvas(), eyes="tired",
                     arms=[("l", (24, 31), (29, 29)),
                           ("r", (41, 32), (42, 40))])
    out.append(c)
    out.append(figure_front(canvas(), eyes="tired"))
    return out


def row_sit_down():
    out = []
    out.append(figure_front(canvas(), eyes="tired"))
    c = figure_front(canvas(), dy=3, head_dy=1, eyes="down",
                     arms=[("l", (23, 37), (27, 42)),
                           ("r", (40, 37), (36, 42))])
    out.append(c)
    c = crouch_front(canvas(), head_dy=1, eyes="down", arms="knees")
    out.append(c)
    c = sit_front(canvas(), head_dy=1, eyes="down")
    P.puff(c, 46, 34)
    P.motion(c, 12, 44, 2)
    out.append(c)
    out.append(sit_front(canvas(), eyes="tired"))
    out.append(sit_front(canvas(), head_dx=1, eyes="tired"))
    return out


def row_sit_phone():
    out = []
    for i in range(6):
        c = sit_front(canvas(), head_dx=(0, 1, 0, -1, 0, 1)[i],
                      head_dy=(0, 0, 1, 1, 0, 0)[i],
                      eyes="down" if i != 4 else "closed", arms="none",
                      screen_light=True)
        P.phone(c, 31, 36 + (i % 2))
        P.arm_front(c, "l", (25, 44), (30, 40), shoulder_y=30)
        P.arm_front(c, "r", (39, 44), (36, 40), shoulder_y=30)
        if i == 5:
            c.s(36, 39, "screen_hi")
        out.append(c)
    return out


def row_sit_side_idle():
    out = []
    for i in range(6):
        c = sit_side(canvas(), head_dy=(0, 0, 1, 1, 0, 0)[i],
                     eyes="down" if i < 3 else "tired",
                     mouth="flat", paper=True)
        if i == 3:
            c.rect(31, 45, 33, 46, "paper")
            P.hand(c, (33, 46))
        if i == 5:
            P.dots(c, 44, 28)
        out.append(c)
    return out


def row_sit_back_idle():
    out = []
    for i in range(6):
        c = sit_front(canvas(), head_dx=(1, 0, -1, 0, 1, 0)[i],
                      head_dy=(0, 1, 0, 0, 1, 0)[i], back=True)
        if i in (3, 4):
            c.s(42, 40, "paper")                 # folded paper at the hip
            c.s(42, 41, "paper_sh")
        out.append(c)
    return out


def row_sit_sleep():
    out = []
    for i in range(8):
        dz = (0, 1, 2, 3, 1, 0, 0, 1)[i]
        c = sit_front(canvas(), head_dx=(0, 0, 1, 1, 0, 0, -1, 0)[i],
                      head_dy=dz,
                      eyes="sleepy" if i < 2 else "closed",
                      mouth="open" if 2 <= i <= 5 else "flat",
                      cap="tilt" if i >= 2 else "worn",
                      arms="lap")
        if i in (4, 5):
            c.s(35, 26 + dz, "screen")           # drool
            c.s(35, 27 + dz, "screen_hi")
        if i >= 2:
            P.zee(c, 44, 18 + (i % 2))
        out.append(c)
    return out


def row_sit_read():
    out = []
    for i in range(6):
        c = sit_front(canvas(), head_dy=(-1, 1, 1, 0, -1, 0)[i],
                      eyes=("down" if i != 3 else "wide"),
                      mouth="flat", arms="none")
        P.newspaper(c, 24, 33, 15, 9, turn=1 if i in (2, 3) else 0)
        P.hand(c, (25, 35))
        P.hand(c, (37, 35))
        P.arm_front(c, "l", (23, 41), (27, 36), shoulder_y=30)
        P.arm_front(c, "r", (40, 41), (35, 36), shoulder_y=30)
        out.append(c)
    return out


def row_sit_annoyed():
    out = []
    for i in range(6):
        c = sit_front(canvas(), head_dx=(-1, -1, -2, -2, -1, 0)[i],
                      head_dy=(0, 0, 0, 1, 0, 0)[i],
                      eyes="rolling" if i < 4 else "tired",
                      mouth="down", arms="lap")
        if i >= 2:
            # hand over the near ear, elbow out
            P.arm_front(c, "r", (44, 30), (37, 22), grip=True, shoulder_y=30)
        if i >= 3:
            P.puff(c, 44, 20)
        if i == 5:
            P.dots(c, 44, 24)
        out.append(c)
    return out


def row_sit_flashlight():
    out = []
    for i in range(6):
        dx = (-1, 0, 1, 0, -1, 0)[i]
        c = sit_front(canvas(), head_dx=dx, eyes="wide",
                      mouth="open" if i % 2 else "flat", arms="none")
        c = dim(c)
        P.phone(c, 38, 28)
        P.arm_front(c, "r", (43, 36), (39, 33), shoulder_y=30)
        P.cone(c, 42, 28, 14)
        out.append(c)
    return out


ROWS = [
    ("idle_front", 6.0, row_idle_front),
    ("idle_back", 6.0, row_idle_back),
    ("idle_side", 6.0, row_idle_side),
    ("walk_front", 8.0, row_walk_front),
    ("walk_back", 8.0, row_walk_back),
    ("walk_side", 8.0, row_walk_side),
    ("push_stumble", 8.0, row_push_stumble),
    ("annoyed", 5.0, row_annoyed),
    ("scared_hold", 7.0, row_scared_hold),
    ("flashlight", 6.0, row_flashlight),
    ("earthquake_react", 8.0, row_earthquake),
    ("crouch_scared", 6.0, row_crouch_scared),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle_front", 5.0, row_crouch_idle_front),
    ("crouch_idle_back", 5.0, row_crouch_idle_back),
    ("stand_up", 7.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_phone", 5.0, row_sit_phone),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_back_idle", 5.0, row_sit_back_idle),
    ("sit_sleep", 4.0, row_sit_sleep),
    ("sit_read", 5.0, row_sit_read),
    ("sit_annoyed", 5.0, row_sit_annoyed),
    ("sit_flashlight", 6.0, row_sit_flashlight),
]
