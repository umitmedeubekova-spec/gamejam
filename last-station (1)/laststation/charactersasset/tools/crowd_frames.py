"""All 19 animation rows of the generic commuter (variant C: newspaper man)."""

import crowd_parts as P
from crowd_palette import canvas, DARK_C

HEAD_X, HEAD_Y = 10, 5      # top-left of the 13 x 12 face
TY, TH = 18, 11             # jacket
LEGS_Y = 29                 # 7 px legs, shoes land on row 38
SIT_Y = 22                  # hips on the invisible bench
CROUCH_Y = 24


# --------------------------------------------------------------------------
# shared builders
# --------------------------------------------------------------------------
def stand(c, head_dx=0, head_dy=0, eyes="tired", mouth="flat", cap="worn",
          arms="down", lift_l=0, lift_r=0, body_dx=0, body_dy=0, spread=0,
          phone=False, screen=False, stache=True):
    P.coat(c, 10 + body_dx, TY + body_dy, TH, arms=arms)
    P.legs(c, 10 + body_dx, LEGS_Y + body_dy, 7, lift_l, lift_r, spread)
    if phone:
        P.phone(c, 22 + body_dx, TY + 3 + body_dy, glow=screen)
        c.rect(23 + body_dx, TY + 7 + body_dy, 24 + body_dx,
               TY + 8 + body_dy, "skin")
    P.head(c, HEAD_X + head_dx, HEAD_Y + head_dy, eyes=eyes,
           mouth_mode=mouth, cap=cap, screen_light=screen, stache=stache)
    return c


def crouch_pose(c, head_dx=0, head_dy=0, eyes="tired", mouth="flat",
                arms="down", hands_head=False, lace=True):
    P.coat(c, 10, CROUCH_Y, 8, arms="down" if arms == "down" else "down")
    c.rect(9, CROUCH_Y + 8, 22, CROUCH_Y + 9, "coat_sh")   # bent back
    c.rect(9, CROUCH_Y + 9, 22, CROUCH_Y + 11, "pants")   # thighs, knees out
    c.rect(12, CROUCH_Y + 12, 14, 35, "pants")
    c.rect(18, CROUCH_Y + 12, 20, 35, "pants")
    P.shoe(c, 11, 36)
    P.shoe(c, 18, 36)
    if lace:
        c.rect(16, 33, 17, 35, "skin")                    # hand on the laces
    if hands_head:
        c.rect(8, CROUCH_Y - 1, 9, CROUCH_Y + 2, "coat")
        c.rect(20, CROUCH_Y - 1, 21, CROUCH_Y + 2, "coat")
        c.rect(9, CROUCH_Y - 2, 11, CROUCH_Y - 1, "skin")
        c.rect(18, CROUCH_Y - 2, 20, CROUCH_Y - 1, "skin")
    P.head(c, HEAD_X + head_dx, CROUCH_Y - 15 + head_dy, eyes=eyes,
           mouth_mode=mouth, cap="worn")
    return c


def sit_pose(c, head_dx=0, head_dy=0, eyes="tired", mouth="flat",
             cap="worn", phone=False, screen=False, paper=False,
             page=0, knee=0, ear_cover=False):
    P.coat(c, 10, SIT_Y, 10, arms="down")
    c.rect(9, SIT_Y + 10, 23, SIT_Y + 11, "coat_sh")      # lap
    c.rect(12, SIT_Y + 12, 15, 34, "pants")               # shins
    c.rect(18, SIT_Y + 12, 21, 34 + knee, "pants")
    P.shoe(c, 11, 36)
    P.shoe(c, 18, 36 + knee)
    if paper:
        P.newspaper(c, 3, SIT_Y - 2, 12, 8)
        c.rect(14, SIT_Y + 2, 15, SIT_Y + 3, "skin")
    if phone:
        P.phone(c, 22, SIT_Y + 1, glow=screen)
        c.rect(23, SIT_Y + 5, 24, SIT_Y + 6, "skin")
    if ear_cover:
        c.rect(21, 12, 22, 14, "skin")                    # hand over the ear
    P.head(c, HEAD_X + head_dx, SIT_Y - 13 + head_dy, eyes=eyes,
           mouth_mode=mouth, cap=cap, screen_light=screen)
    return c


def side_pose(c, phase=0, head_dy=0, eyes="tired", mouth="flat",
              paper_dx=0, coat_y=TY):
    P.legs_side(c, 11, LEGS_Y, 7, phase)
    P.coat_side(c, 10, coat_y, 11)
    P.newspaper(c, 16 + paper_dx, coat_y + 4, 8, 6)
    P.arm(c, 18, coat_y + 1, 5, "down")
    P.head_side(c, 10, HEAD_Y + head_dy, eyes=eyes, mouth_mode=mouth)
    return c


def rail(c, x0, x1, y):
    """Overhead handrail with a bracket, so the grip reads."""
    c.h(x0, x1, y, "pants")
    c.h(x0, x1, y + 1, "pants_sh")
    c.v(x0 + 1, y + 1, y + 4, "pants_sh")
    return c


def pole(c, x, y0=2, y1=39):
    c.rect(x, y0, x + 1, y1, "pants")
    c.v(x, y0, y1, "pants_sh")
    c.v(x + 1, y0, y1, "pants_sh")
    return c


def grip(c, x, y):
    c.rect(x, y, x + 1, y + 1, "skin")
    return c


# --------------------------------------------------------------------------
# rows
# --------------------------------------------------------------------------
def row_idle_phone():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dy=(-1, 0, 0, 1)[i], head_dx=(0, 1, 0, -1)[i],
                  eyes="closed" if i == 1 else "tired", mouth="flat",
                  phone=True, screen=True)
        if i == 3:
            c.h(22, 24, 24, "screen")                     # thumb swipe
        out.append(c)
    return out


def row_idle_hold():
    out = []
    for i in range(4):
        sway = (-1, 0, 1, 0)[i]
        c = stand(canvas(), head_dx=sway, body_dx=sway, eyes="tired",
                  mouth="flat", arms="down")
        rail(c, 15, 31, 0)
        c.rect(23, 2, 24, 14, "coat")                     # raised arm
        c.v(24, 3, 14, "coat_sh")
        grip(c, 24, 1)
        P.newspaper(c, 3, 20, 8, 6)                       # folded paper in hand
        out.append(c)
    return out


def row_idle_yawn():
    out = []
    c = stand(canvas(), head_dy=-1, eyes="tired", mouth="open", arms="down")
    out.append(c)
    c = stand(canvas(), head_dy=-1, eyes="closed", mouth="wide", arms="down")
    c.rect(22, 6, 23, 16, "coat")                         # arm stretches up
    c.rect(22, 4, 23, 5, "skin")
    P.sweat(c, 24, 9)
    out.append(c)
    c = stand(canvas(), head_dy=1, eyes="closed", mouth="open", arms="down")
    c.rect(20, 8, 21, 13, "coat")                         # rubs the eye
    c.rect(19, 9, 20, 10, "skin")
    out.append(c)
    out.append(stand(canvas(), head_dy=2, eyes="sleepy", mouth="flat"))
    return out


def row_walk():
    return [side_pose(canvas(), phase=i, head_dy=(0, 1, 0, 0, 1, 0)[i],
                      eyes="tired", mouth="flat",
                      paper_dx=(0, 1, 1, 0, -1, -1)[i])
            for i in range(6)]


def row_push_stumble():
    out = []
    out.append(stand(canvas(), eyes="tired", mouth="flat"))
    c = stand(canvas(), head_dx=1, body_dx=1, eyes="wide", mouth="open",
              arms="down", lift_l=1)
    P.mark(c, 3, 8)
    out.append(c)
    c = stand(canvas(), head_dx=2, body_dx=2, eyes="wide", mouth="open",
              arms="down", lift_r=1, spread=1)
    c.rect(23, 10, 24, 17, "coat")                        # flailing arm
    c.rect(23, 8, 24, 9, "skin")
    P.mark(c, 2, 6)
    out.append(c)
    c = stand(canvas(), head_dx=-1, eyes="tired", mouth="flat")
    P.dots(c, 3, 9)
    out.append(c)
    return out


def row_annoyed():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dx=(0, 1, 1, 0)[i],
                  head_dy=(0, 0, 1, 1)[i], eyes="rolling" if i < 3 else "tired",
                  mouth="down" if i else "flat")
        if i == 2:
            P.puff(c, 25, 12)
            P.puff(c, 27, 14)
        if i == 3:
            P.dots(c, 24, 8)
        out.append(c)
    return out


def row_scared_hold():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dx=(-1, 1, 0, -1)[i], eyes="wide",
                  mouth="open", arms="down")
        pole(c, 25, 6, 39)
        c.rect(22, 12, 24, 17, "coat")                    # both hands on the pole
        c.rect(22, 19, 24, 23, "coat")
        grip(c, 24, 10)
        grip(c, 24, 17)
        P.sweat(c, 5, 8)
        out.append(c)
    return out


def row_flashlight():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dx=(-1, 1, 0, 1)[i],
                  eyes="wide" if i else "tired", mouth="open" if i else "flat")
        c = c.remap(DARK_C)
        c.rect(22, 10, 23, 17, "coat")                    # arm up with the phone
        c.rect(22, 8, 24, 10, "dark")
        c.rect(22, 8, 24, 9, "screen")
        P.cone(c, 24, 7, 9, 6)
        c.s(23, 20, "skin")
        out.append(c)
    return out


def row_earthquake():
    out = []
    for i in range(4):
        dx = (-1, 1, 0, -1)[i]
        c = stand(canvas(), head_dx=dx, body_dx=dx, eyes="wide", mouth="open")
        rail(c, 15, 31, 0)
        c.rect(23, 2, 24, 14, "coat")
        grip(c, 24, 1)
        c.rect(8, 20, 9, 27, "coat")                      # other hand on the bag
        P.bag(c, 2, 24, 6, 6)
        if i % 2:
            P.motion(c, 4, 37, 2)
            c.h(21, 30, 29, "coat_hi")                    # fluttering coat tail
        out.append(c)
    return out


def row_crouch_down():
    out = []
    out.append(stand(canvas(), eyes="tired", mouth="flat"))
    c = stand(canvas(), head_dy=3, body_dy=2, eyes="tired", mouth="flat")
    P.bag(c, 12, 30, 7, 5)
    out.append(c)
    out.append(crouch_pose(canvas(), head_dy=1, eyes="tired", mouth="flat"))
    out.append(crouch_pose(canvas(), eyes="tired", mouth="flat"))
    return out


def row_crouch_idle():
    out = []
    for i in range(4):
        c = crouch_pose(canvas(), head_dx=(0, 1, 0, -1)[i],
                        head_dy=(1, 0, 0, 1)[i],
                        eyes="tired" if i < 3 else "tired",
                        mouth="flat")
        c.rect(16, 32 + (i % 2), 17, 34, "skin")          # tugging the lace
        if i == 3:
            P.dots(c, 24, 12)
        out.append(c)
    return out


def row_crouch_scared():
    out = []
    for i in range(4):
        c = crouch_pose(canvas(), head_dx=(-1, 1, 0, 1)[i], head_dy=1,
                        eyes="closed", mouth="open", hands_head=True,
                        lace=False)
        if i % 2:
            P.motion(c, 4, 37, 2)
            P.motion(c, 24, 32, 2)
        out.append(c)
    return out


def row_stand_up():
    out = []
    out.append(crouch_pose(canvas(), eyes="tired", mouth="flat"))
    c = crouch_pose(canvas(), head_dy=-2, eyes="tired", mouth="flat",
                    lace=False)
    c.rect(12, 33, 14, 35, "skin")
    out.append(c)
    out.append(stand(canvas(), head_dy=2, body_dy=1, eyes="tired",
                     mouth="flat", lift_l=1))
    c = stand(canvas(), head_dy=0, eyes="tired", mouth="flat")
    c.rect(8, 19, 9, 25, "skin")                          # adjusting the coat
    out.append(c)
    return out


def row_sit_down():
    out = []
    out.append(stand(canvas(), eyes="tired", mouth="flat"))
    c = canvas()
    P.legs(c, 10, LEGS_Y, 7)                             # feet stay planted
    P.coat(c, 10, TY - 2, TH)                            # hips lift to the seat
    c.rect(9, 30, 22, 32, "coat_sh")
    P.head(c, HEAD_X, HEAD_Y - 1, eyes="tired", mouth_mode="flat")
    out.append(c)
    out.append(sit_pose(canvas(), head_dx=1, eyes="tired", mouth="flat"))
    c = sit_pose(canvas(), eyes="tired", mouth="flat", paper=True)
    P.puff(c, 24, 16)
    out.append(c)
    return out


def row_sit_phone():
    out = []
    for i in range(4):
        c = sit_pose(canvas(), head_dy=(0, 1, 0, 0)[i], head_dx=(0, 1, 0, -1)[i],
                     eyes="closed" if i == 2 else "tired", mouth="flat",
                     phone=True, screen=True, knee=(1 if i % 2 else 0))
        if i == 3:
            c.h(22, 24, 25, "screen")
        out.append(c)
    return out


def row_sit_sleep():
    out = []
    for i in range(6):
        dy = (0, 1, 2, 3, 1, 0)[i]
        c = sit_pose(canvas(), head_dy=dy, head_dx=(0, 0, 1, 1, 0, 0)[i],
                     eyes="sleepy" if i < 2 else "closed",
                     mouth="open" if i > 2 else "flat",
                     cap="tilt" if i > 2 else "worn")
        if i in (4, 5):
            c.s(21, 15 + dy, "screen")                    # drool pixel
        if i >= 2:
            P.zee(c, 25, 8 + (i % 2))
        out.append(c)
    return out


def row_sit_read():
    out = []
    for i in range(4):
        c = sit_pose(canvas(), head_dy=(-1, 0, 0, 1)[i],
                     eyes="tired" if i != 3 else "side", mouth="flat",
                     paper=True, page=i % 2)
        if i == 2:                                        # turns the page
            c.rect(15, SIT_Y + 1, 17, SIT_Y + 2, "paper")
            c.s(16, SIT_Y, "skin")
        out.append(c)
    return out


def row_sit_annoyed():
    out = []
    for i in range(4):
        c = sit_pose(canvas(), head_dx=(-1, -2, -2, -1)[i],
                     eyes="rolling" if i < 3 else "tired", mouth="down",
                     ear_cover=i >= 2)
        if i >= 1:
            P.puff(c, 25, 13)
        if i == 3:
            P.dots(c, 23, 8)
        out.append(c)
    return out


def row_sit_flashlight():
    out = []
    for i in range(4):
        c = sit_pose(canvas(), head_dx=(-1, 1, 0, 1)[i], eyes="wide",
                     mouth="open" if i % 2 else "flat")
        c = c.remap(DARK_C)
        c.rect(22, 12, 23, 19, "coat")
        c.rect(22, 10, 24, 12, "dark")
        c.rect(22, 10, 24, 11, "screen")
        P.cone(c, 24, 9, 8, 5)
        out.append(c)
    return out


ROWS = [
    ("idle_phone", 6.0, row_idle_phone),
    ("idle_hold", 5.0, row_idle_hold),
    ("idle_yawn", 3.0, row_idle_yawn),
    ("walk", 9.0, row_walk),
    ("push_stumble", 8.0, row_push_stumble),
    ("annoyed", 5.0, row_annoyed),
    ("scared_hold", 7.0, row_scared_hold),
    ("flashlight", 6.0, row_flashlight),
    ("earthquake_react", 8.0, row_earthquake),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle", 5.0, row_crouch_idle),
    ("crouch_scared", 6.0, row_crouch_scared),
    ("stand_up", 7.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_phone", 5.0, row_sit_phone),
    ("sit_sleep", 4.0, row_sit_sleep),
    ("sit_read", 5.0, row_sit_read),
    ("sit_annoyed", 5.0, row_sit_annoyed),
    ("sit_flashlight", 6.0, row_sit_flashlight),
]
