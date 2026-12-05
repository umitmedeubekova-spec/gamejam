"""All 18 animation rows of the crying toddler."""

import tot_parts as T
from tot_palette import canvas, DARK_T

HEAD_X, HEAD_Y = 8, 22          # top-left of the 15 x 9 face when standing
TY, TH = 31, 7                  # padded snowsuit
BOOT_Y = 38                     # boots sit on the bottom two rows
SIT_Y = 24                      # hips on the invisible bench
CROUCH_Y = 34


# --------------------------------------------------------------------------
# shared builders
# --------------------------------------------------------------------------
def waves(c, phase, cy=20):
    """Sound rings expanding either side of the huge head."""
    T.ring(c, 2, cy, "cyan", 3 if phase % 2 else 2, flip=True)
    T.ring(c, 28, cy, "white" if phase % 2 else "cyan", 3 if phase % 2 else 2)


def fountains(c, phase, left=True, right=True):
    if left:
        T.tear_fountain(c, HEAD_X + 2, HEAD_Y + 3, side=-1, phase=phase)
    if right:
        T.tear_fountain(c, HEAD_X + 12, HEAD_Y + 3, side=1, phase=phase)


def stand(c, head_dx=0, head_dy=0, eyes="big", mouth="drool", hat="up",
          arms="out", lift_l=0, lift_r=0, body_dx=0, body_dy=0, spread=0,
          kick_l=(0, 0), kick_r=(0, 0), string=True):
    T.suit(c, 10 + body_dx, TY + body_dy, TH, arms=arms, string=string)
    T.boots(c, 11 + body_dx, BOOT_Y + body_dy, lift_l, lift_r, spread,
            kick_l, kick_r)
    T.head(c, HEAD_X + head_dx, HEAD_Y + head_dy, eyes=eyes,
           mouth_mode=mouth, hat=hat)
    return c


def crouch_pose(c, head_dx=0, head_dy=0, eyes="big", mouth="drool", hat="up",
                arms="out", lift_l=0, lift_r=0, hop=0):
    T.suit(c, 10, CROUCH_Y + hop, 4, arms=arms)
    c.rect(8, CROUCH_Y + 1 + hop, 23, CROUCH_Y + 3 + hop, "suit")
    c.h(9, 22, CROUCH_Y + 3 + hop, "suit_sh")
    T.boots(c, 10, 38, spread=2, lift_l=lift_l, lift_r=lift_r)
    T.head(c, HEAD_X + head_dx, 26 + head_dy + hop, eyes=eyes,
           mouth_mode=mouth, hat=hat)
    return c


def sit_pose(c, head_dx=0, head_dy=0, eyes="big", mouth="drool", hat="up",
             arms="out", swing=0, body_dy=0, lift_l=0, lift_r=0):
    T.suit(c, 10, SIT_Y + body_dy, TH, arms=arms)
    c.rect(9, SIT_Y + 6 + body_dy, 22, SIT_Y + 7 + body_dy, "suit")
    c.h(10, 21, SIT_Y + 7 + body_dy, "suit_sh")
    c.rect(12 + swing, SIT_Y + 8 + body_dy, 14 + swing,
           SIT_Y + 8 + body_dy, "suit")
    c.rect(18 - swing, SIT_Y + 8 + body_dy, 20 - swing,
           SIT_Y + 8 + body_dy, "suit")
    T.boots(c, 11, SIT_Y + 9 + body_dy, dangling=True, lift_l=lift_l,
            lift_r=lift_r, kick_l=(swing, 0), kick_r=(-swing, 0))
    T.head(c, HEAD_X + head_dx, 15 + head_dy + body_dy, eyes=eyes,
           mouth_mode=mouth, hat=hat)
    return c


# --------------------------------------------------------------------------
# rows
# --------------------------------------------------------------------------
def row_idle_sniffle():
    out = []
    c = stand(canvas(), head_dy=1, eyes="big", mouth="drool", arms="out")
    T.tear_drop(c, 23, 26)
    out.append(c)
    c = stand(canvas(), head_dy=0, eyes="wide", mouth="wobble", arms="down")
    out.append(c)
    # rubs one eye with a mitten
    c = stand(canvas(), head_dx=-1, head_dy=2, eyes="closed", mouth="wobble",
              arms="up", string=False)
    c.rect(15, 24, 16, 27, "suit")              # sleeve up to the face
    T.mitten(c, 14, 23)
    c.h(14, 15, 23, "mitten")
    out.append(c)
    c = stand(canvas(), head_dx=1, head_dy=1, eyes="big", mouth="wobble",
              arms="out")
    T.tear_drop(c, 4, 27)
    out.append(c)
    return out


def row_waddle():
    out = []
    for i in range(6):
        bob = (-1, 0, 1, 1, 0, -1)[i]
        tilt = (1, 1, 0, -1, -1, 0)[i]
        if i == 3:                               # tiny stumble
            c = stand(canvas(), head_dx=2, head_dy=1, eyes="wide",
                      mouth="oh", arms="up", body_dx=1, lift_l=1)
            T.dust(c, 5, 39)
            T.dust(c, 21, 38)
            out.append(c)
            continue
        c = stand(canvas(), head_dx=tilt, head_dy=bob, eyes="big",
                  mouth="drool" if i % 2 else "flat", arms="out",
                  lift_l=1 if i in (1, 2) else 0,
                  lift_r=1 if i in (4, 5) else 0,
                  body_dx=tilt)
        if i % 2:
            T.tear_drop(c, 24, 27)
        out.append(c)
    return out


def row_cry_loud():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, -1, 1, 0)[i]
        c = stand(canvas(), head_dx=dx, body_dx=dx, eyes="line",
                  mouth="oval", arms="up", lift_l=i % 2, lift_r=(i + 1) % 2)
        fountains(c, i)
        waves(c, i)
        T.tear_drop(c, 1, 30)
        T.tear_drop(c, 29, 33)
        out.append(c)
    return out


def row_tantrum():
    """On his back: head low-left, body along the floor, legs kicking up."""
    out = []
    for i in range(6):
        c = canvas()
        kick = (0, 2, 4, 3, 5, 2)[i]
        # fists pounding the floor, drawn first so the body sits on top
        c.rect(3, 31, 5, 34, "suit")
        T.mitten(c, 2, 34 if i % 2 else 35)
        c.rect(13, 32, 15, 35, "suit")
        T.mitten(c, 13, 35 if i % 2 else 34)
        # body lying along the floor
        c.rect(14, 27, 25, 32, "suit")
        c.h(15, 24, 27, "suit_hi")
        c.h(14, 24, 32, "suit_sh")
        c.h(15, 24, 30, "suit_sh")
        c.v(19, 28, 31, "suit_hi")
        # both legs kicking up out of the right end
        c.rect(22, 22 - kick // 2, 24, 28, "suit")
        c.rect(25, 20 - kick, 27, 27, "suit")
        c.h(22, 24, 22 - kick // 2, "suit_hi")
        c.h(25, 27, 20 - kick, "suit_hi")
        T.boots(c, 21, 18 - kick // 2)
        T.boots(c, 25, 16 - kick)
        # head on the floor, hat slipping off backwards
        T.head(c, 1, 23, eyes="line" if i % 2 else "closed",
               mouth_mode="oval", hat="slip")
        T.tear_fountain(c, 3, 26, side=-1, phase=i)
        T.tear_fountain(c, 14, 26, side=1, phase=i + 1)
        T.dust(c, 1, 38)
        T.dust(c, 28, 36)
        T.dust(c, 10, 38)
        out.append(c)
    return out


def row_hiccup():
    out = []
    for i in range(4):
        hop = (0, -2, 0, -1)[i]
        c = stand(canvas(), head_dy=hop, body_dy=hop // 2, eyes="wide",
                  mouth="oh" if i == 1 else "drool", arms="out")
        if i in (1, 3):
            T.star(c, 17 - i, 12 + hop)
        out.append(c)
    return out


def row_calm_peek():
    """Silent, peeking out from behind an adult leg at the frame edge."""
    out = []
    for i, x in enumerate((-10, -9, -10, -11)):
        c = canvas()
        T.head(c, x, 24, eyes="wide", mouth_mode="thumb", hat="up")
        # the glimpse of the suit and boots behind the leg, on the floor
        c.rect(x + 6, 33, x + 11, 37, "suit")
        c.h(x + 6, x + 11, 37, "suit_sh")
        T.boots(c, x + 5, 38, kick_l=(0, 0), kick_r=(4, 0))
        if i == 1:
            c.s(1, 26, "white")
        out.append(c)
    return out


def cling(c, hat="up", eyes="wide", tears=False, phase=0, shake=0):
    """Hugging a metro pole that runs down the right side of the frame."""
    T.pole(c, 21, 6, 39)
    T.suit(c, 7, TY, TH, arms="hug", string=False)
    c.rect(7, TY - 2, 9, TY + 1, "suit")            # arms up to the pole
    c.rect(16, TY - 2, 18, TY + 1, "suit")
    T.mitten(c, 8, TY - 3)
    T.mitten(c, 19, TY - 1)
    T.mitten(c, 20, TY + 1)
    T.boots(c, 8, 33, kick_l=(0, -1), kick_r=(4, -2))
    T.head(c, 6 + shake, HEAD_Y + 1, eyes=eyes, mouth_mode="oval" if tears
           else "wobble", hat=hat)
    if tears:
        T.tear_fountain(c, 8, 26, side=-1, phase=phase)
        T.tear_fountain(c, 18, 26, side=1, phase=phase)
    return c


def row_scared_hold():
    out = []
    for i in range(4):
        c = cling(canvas(), eyes="wide", tears=(i == 3), phase=i)
        T.tremor(c, 3, 27 + i % 2)
        T.tremor(c, 24, 30 + i % 2)
        out.append(c)
    return out


def row_earthquake_react():
    out = []
    for i in range(4):
        c = cling(canvas(), hat="down" if i >= 2 else "half", eyes="line",
                  tears=True, phase=i, shake=(-1, 1, 0, -1)[i])
        waves(c, i, cy=22)
        T.dust(c, 2, 38)
        out.append(c)
    return out


def row_blackout_react():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dy=-1 if i % 2 else 0, eyes="wide",
                  mouth="wobble", hat="up", arms="reach")
        c = c.remap(DARK_T)
        c.s(11, 25, "white")                      # wet eyes still catch light
        c.s(12, 25, "cyan")
        c.s(18, 25, "white")
        c.s(19, 25, "cyan")
        if i % 2:
            c.s(23, 24, "cyan")
            c.s(6, 24, "cyan")
        out.append(c)
    return out


def row_crouch_down():
    out = []
    out.append(stand(canvas(), eyes="big", mouth="drool", arms="out"))
    out.append(stand(canvas(), head_dy=3, body_dy=2, eyes="wide", mouth="oh",
                     arms="out", lift_l=1, lift_r=1))
    out.append(crouch_pose(canvas(), head_dy=2, eyes="wide", mouth="oh",
                           arms="out"))
    c = crouch_pose(canvas(), eyes="big", mouth="oh", arms="out")
    T.dust(c, 5, 38)
    T.dust(c, 24, 38)
    out.append(c)
    return out


def row_crouch_idle():
    out = []
    for i in range(4):
        c = crouch_pose(canvas(), head_dx=(0, 1, 0, -1)[i],
                        head_dy=(0, 1, 0, 0)[i], eyes="big",
                        mouth="wobble" if i in (2, 3) else "drool",
                        arms="down")
        # poking the floor with a mitten
        c.rect(22, 34, 23, 37, "suit")
        T.mitten(c, 22, 37)
        if i == 1:
            T.dust(c, 24, 39)
        if i == 3:
            T.tear_drop(c, 6, 33)
        out.append(c)
    return out


def row_crouch_cry():
    out = []
    for i in range(6):
        hop = (0, -1, 0, -1, 0, 1)[i]
        c = crouch_pose(canvas(), head_dy=hop, hop=hop, eyes="line",
                        mouth="oval", arms="up")
        fountains(c, i)
        waves(c, i, cy=24)
        T.tear_drop(c, 3, 32)
        out.append(c)
    return out


def row_stand_up():
    out = []
    c = crouch_pose(canvas(), eyes="big", mouth="oh", arms="down")
    T.dust(c, 6, 38)
    out.append(c)
    c = crouch_pose(canvas(), head_dy=-2, eyes="wide", mouth="flat",
                    arms="down", lift_l=1, lift_r=1)
    out.append(c)
    c = stand(canvas(), head_dy=2, body_dy=1, eyes="wide", mouth="oh",
              arms="out", lift_l=1)
    T.dust(c, 22, 39)
    out.append(c)
    out.append(stand(canvas(), head_dy=-1, eyes="happy", mouth="smile",
                     arms="out"))
    return out


def row_sit_down():
    out = []
    out.append(stand(canvas(), eyes="big", mouth="drool", arms="out"))
    c = stand(canvas(), head_dy=-2, body_dy=-2, eyes="wide", mouth="oh",
              arms="up")
    T.dust(c, 20, 39)
    out.append(c)
    out.append(sit_pose(canvas(), head_dx=1, eyes="wide", mouth="oh",
                        arms="out"))
    out.append(sit_pose(canvas(), eyes="big", mouth="drool", arms="out",
                        swing=1))
    return out


def row_sit_front_idle():
    out = []
    for i in range(4):
        c = sit_pose(canvas(), head_dx=(0, 1, 0, -1)[i],
                     head_dy=(0, 1, 0, 0)[i], eyes="big",
                     mouth="wobble" if i == 2 else "drool",
                     hat="tilt" if i >= 2 else "up", arms="out",
                     swing=(1, 0, -1, 0)[i],
                     lift_l=1 if i == 1 else 0, lift_r=1 if i == 3 else 0)
        if i == 3:
            T.tear_drop(c, 24, 20)
        out.append(c)
    return out


def row_sit_side_idle():
    out = []
    for i in range(4):
        c = canvas()
        T.suit(c, 9, SIT_Y, TH, arms="down", string=False)
        c.rect(8, SIT_Y + 6, 21, SIT_Y + 7, "suit")
        c.h(9, 20, SIT_Y + 7, "suit_sh")
        c.rect(12, SIT_Y + 8, 14, SIT_Y + 8, "suit")
        c.rect(18, SIT_Y + 8, 20, SIT_Y + 8, "suit")
        T.boots(c, 12, SIT_Y + 9 + (1 if i % 2 else 0), dangling=True,
                kick_l=(1, 0), kick_r=(3, 0))
        T.head_side(c, 6, 16 + (1 if i in (2, 3) else 0),
                    eyes="sleepy" if i >= 2 else "big",
                    mouth_mode="thumb" if i % 2 else "drool",
                    hat="tilt" if i >= 2 else "up")
        # small toy bear hugged to the chest
        c.rect(19, 27, 21, 29, "fur")
        c.s(19, 26, "fur")
        c.s(21, 26, "fur")
        c.s(20, 28, "pom")
        if i == 3:
            T.zee(c, 24, 13)
        out.append(c)
    return out


def row_sit_cry_loud():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, -1, 1, 0)[i]
        c = sit_pose(canvas(), head_dx=dx, head_dy=-1, eyes="line",
                     mouth="oval", arms="up",
                     lift_l=1 if i % 2 else 0, lift_r=1 if i % 2 == 0 else 0)
        T.tear_fountain(c, 10, 18, side=-1, phase=i)
        T.tear_fountain(c, 20, 18, side=1, phase=i + 1)
        T.ring(c, 2, 16, "cyan", 3 if i % 2 else 2, flip=True)
        T.ring(c, 28, 16, "white" if i % 2 else "cyan", 3 if i % 2 else 2)
        T.tear_drop(c, 1, 26)
        out.append(c)
    return out


def row_sit_sleep():
    out = []
    for i in range(6):
        c = sit_pose(canvas(), head_dy=(0, 1, 2, 2, 1, 0)[i],
                     eyes="sleepy" if i < 2 else "closed",
                     mouth="drool", hat="up" if i < 3 else "half", arms="down")
        r = (0, 1, 2, 2, 1, 0)[i]
        if r:
            T.bubble(c, 21, 28, r=r)
        T.zee(c, 25, 12 - (i % 2))
        out.append(c)
    return out


ROWS = [
    ("idle_sniffle", 6.0, row_idle_sniffle),
    ("waddle", 9.0, row_waddle),
    ("cry_loud", 10.0, row_cry_loud),
    ("tantrum", 11.0, row_tantrum),
    ("hiccup", 7.0, row_hiccup),
    ("calm_peek", 5.0, row_calm_peek),
    ("scared_hold", 7.0, row_scared_hold),
    ("earthquake_react", 8.0, row_earthquake_react),
    ("blackout_react", 5.0, row_blackout_react),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle", 5.0, row_crouch_idle),
    ("crouch_cry", 9.0, row_crouch_cry),
    ("stand_up", 7.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_cry_loud", 10.0, row_sit_cry_loud),
    ("sit_sleep", 4.0, row_sit_sleep),
]
