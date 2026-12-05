"""Frame composer: all 27 animation rows of the metro student."""

from art_lib import (C, PAL, W, H, fx_sweat, fx_steam, fx_star, fx_sparkle,
                     fx_heart, fx_z, fx_motion, fx_dust, fx_warn, fx_confetti)
import parts as P

HEAD_X, HEAD_Y = 9, 7
TY, TH = 19, 10
LEGS_Y = 29


# --------------------------------------------------------------------------
# shared poses
# --------------------------------------------------------------------------
def arms_front(c, mode="down", ty=TY):
    if mode == "down":
        P.arm_front(c, 7, ty + 1, 6)
        P.arm_front(c, 23, ty + 1, 6)
    elif mode == "straps":
        c.rect(7, ty + 1, 8, ty + 4, "hoodie"); c.s(7, ty + 1, "hoodie_hi")
        c.v(8, ty + 2, ty + 4, "hoodie_sh")
        c.rect(8, ty + 3, 9, ty + 4, "skin"); c.s(9, ty + 4, "skin_sh")
        c.rect(23, ty + 1, 24, ty + 4, "hoodie")
        c.v(23, ty + 1, ty + 3, "hoodie_sh"); c.s(24, ty + 1, "hoodie_hi")
        c.rect(22, ty + 3, 23, ty + 4, "skin"); c.s(22, ty + 4, "skin_sh")
    elif mode == "hitch":                    # right hand up at the shoulder strap
        P.arm_front(c, 7, ty + 1, 6)
        c.rect(23, ty + 1, 24, ty + 3, "hoodie")
        c.s(24, ty + 1, "hoodie_hi"); c.v(23, ty + 2, ty + 3, "hoodie_sh")
        c.rect(21, ty, 22, ty + 1, "skin")
        c.s(21, ty + 1, "skin_sh")
    elif mode == "up":                       # both arms raised in a cheer
        c.rect(5, ty - 4, 6, ty + 2, "hoodie")
        c.s(5, ty - 4, "hoodie_hi"); c.v(6, ty - 4, ty, "hoodie_sh")
        c.rect(4, ty - 7, 7, ty - 5, "skin")
        c.rect(25, ty - 4, 26, ty + 2, "hoodie")
        c.s(26, ty - 4, "hoodie_hi"); c.v(25, ty - 4, ty, "hoodie_sh")
        c.rect(24, ty - 7, 27, ty - 5, "skin")
    elif mode == "rail":                     # gripping an unseen handrail
        c.rect(5, 10, 6, 20, "hoodie")
        c.s(5, 10, "hoodie_hi"); c.v(6, 11, 20, "hoodie_sh")
        c.rect(25, 10, 26, 20, "hoodie")
        c.s(26, 10, "hoodie_hi"); c.v(25, 11, 20, "hoodie_sh")
        c.rect(5, 7, 7, 9, "skin")
        c.rect(24, 7, 26, 9, "skin")
    elif mode == "hug":                      # arms wrapped around a front pack
        c.rect(8, ty + 2, 9, ty + 6, "hoodie")
        c.s(8, ty + 2, "hoodie_hi")
        c.rect(9, ty + 5, 10, ty + 6, "skin")
        c.rect(22, ty + 2, 23, ty + 6, "hoodie")
        c.v(22, ty + 2, ty + 6, "hoodie_sh")
        c.rect(21, ty + 5, 22, ty + 6, "skin")
    elif mode == "ears":                     # both hands pressed on the ear cups
        P.arm_front(c, 7, ty + 1, 4)
        P.arm_front(c, 23, ty + 1, 4)
        c.rect(6, ty - 6, 8, ty - 3, "skin")
        c.rect(23, ty - 6, 25, ty - 3, "skin")
    elif mode == "knees":                    # hands braced on the knees
        c.rect(8, ty + 1, 9, ty + 4, "hoodie"); c.s(8, ty + 1, "hoodie_hi")
        c.rect(23, ty + 1, 24, ty + 4, "hoodie"); c.s(24, ty + 1, "hoodie_hi")
        c.rect(8, ty + 5, 9, ty + 6, "skin")
        c.rect(23, ty + 5, 24, ty + 6, "skin")
    elif mode == "floor":                    # one hand down for balance
        c.rect(7, ty + 1, 8, ty + 7, "hoodie"); c.s(7, ty + 1, "hoodie_hi")
        c.rect(7, ty + 8, 8, ty + 9, "skin")
        P.arm_front(c, 23, ty + 1, 5)
    elif mode == "lap":
        c.rect(8, ty + 2, 9, ty + 5, "hoodie"); c.s(8, ty + 2, "hoodie_hi")
        c.rect(22, ty + 2, 23, ty + 5, "hoodie"); c.s(23, ty + 2, "hoodie_hi")
        c.rect(9, ty + 6, 10, ty + 7, "skin")
        c.rect(21, ty + 6, 22, ty + 7, "skin")
    elif mode == "phone":
        c.rect(8, ty + 2, 9, ty + 5, "hoodie"); c.s(8, ty + 2, "hoodie_hi")
        c.rect(21, ty + 2, 22, ty + 4, "hoodie")
        c.rect(20, ty + 5, 23, ty + 7, "skin")
        c.rect(21, ty + 5, 22, ty + 7, "cyan")
    elif mode == "gesture":                  # open palm toward the free seat
        P.arm_front(c, 7, ty + 1, 6)
        c.rect(22, ty + 1, 23, ty + 4, "hoodie")
        c.s(22, ty + 1, "hoodie_hi")
        c.rect(24, ty + 3, 26, ty + 4, "skin")
        c.s(26, ty + 2, "skin")
        c.s(23, ty + 4, "skin_sh")
    elif mode == "pocket":
        P.arm_front(c, 7, ty + 1, 5, hand=False)
        c.s(7, ty + 6, "skin"); c.s(8, ty + 6, "hoodie_sh")
        c.s(24, ty + 1, "hoodie_hi")
    return c


def stand_front(c, head_dy=0, head_dx=0, torso_dx=0, torso_dy=0,
                eyes=("half", "half"), mouth="flat", arms="down",
                lift=(0, 0), hair=0, led="cyan", sweat=False, logo=True,
                straps=True, peek=True, legs=True, pack=None, hat=None,
                head_tilt_cups=True):
    P.head_front(c, HEAD_X + head_dx, HEAD_Y + head_dy, eyes=eyes, mouth=mouth,
                 led=led, hair=hair, sweat=sweat)
    P.torso_front(c, 10 + torso_dx, TY + torso_dy, TH, logo=logo,
                  straps=straps, peek=peek)
    if legs:
        P.legs_front(c, 10 + torso_dx, LEGS_Y, 6, lift[0], lift[1])
    if pack == "chest":
        P.backpack(c, 10, 20, 12, 9)
    arms_front(c, arms, TY + torso_dy)
    if pack == "over_head":
        P.backpack(c, 6, HEAD_Y + head_dy - 12, 14, 10)
        c.rect(8, HEAD_Y + head_dy - 3, 9, HEAD_Y + head_dy - 2, "skin")
        c.rect(23, HEAD_Y + head_dy - 3, 24, HEAD_Y + head_dy - 2, "skin")
    return c


def crouch_front(c, head_dy=0, head_dx=0, eyes=("half", "half"),
                 mouth="flat", arms="none", led="cyan", hair=0,
                 pack="chest", sweat=False):
    hy = 16 + head_dy
    if pack == "over_head":
        P.backpack(c, 7, hy - 9, 12, 7)
    if pack == "cover":
        P.backpack(c, 7, hy - 4, 12, 9)
    P.torso_front(c, 10, 28, 7, logo=False, straps=False, peek=False,
                  keychain=False)
    # splayed knees, folded thighs, sneakers planted on the floor
    c.rect(8, 32, 10, 35, "pants")
    c.rect(21, 32, 23, 35, "pants")
    c.v(10, 32, 35, "ol_grey")
    c.v(21, 32, 35, "ol_grey")
    c.rect(10, 33, 21, 35, "pants")
    c.h(10, 21, 35, "ol_grey")
    P.shoe_front(c, 8, 35)
    P.shoe_front(c, 17, 35)
    P.head_front(c, 9 + head_dx, hy, eyes=eyes, mouth=mouth, led=led,
                 hair=hair, sweat=sweat)
    if pack == "chest":
        P.backpack(c, 10, 29, 12, 6)
    if arms == "ears":
        c.rect(8, 24, 9, 28, "hoodie"); c.s(8, 24, "hoodie_hi")
        c.rect(22, 24, 23, 28, "hoodie"); c.s(23, 24, "hoodie_hi")
        c.rect(6, 21, 7, 23, "skin")
        c.rect(24, 21, 25, 23, "skin")
        c.s(5, 22, "skin"); c.s(26, 22, "skin")
    elif arms == "knees":
        c.rect(7, 28, 8, 32, "hoodie"); c.s(7, 28, "hoodie_hi")
        c.rect(23, 28, 24, 32, "hoodie"); c.s(24, 28, "hoodie_hi")
        c.rect(7, 33, 8, 34, "skin")
        c.rect(23, 33, 24, 34, "skin")
    elif arms == "pack":
        c.rect(8, 28, 9, 31, "hoodie"); c.s(8, 28, "hoodie_hi")
        c.rect(22, 28, 23, 31, "hoodie"); c.s(23, 28, "hoodie_hi")
        c.rect(9, 32, 10, 33, "skin")
        c.rect(21, 32, 22, 33, "skin")
    elif arms == "up":
        c.rect(5, 18, 6, 28, "hoodie"); c.s(5, 18, "hoodie_hi")
        c.rect(25, 18, 26, 28, "hoodie"); c.s(26, 18, "hoodie_hi")
        c.rect(5, hy - 2, 7, hy - 1, "skin")
        c.rect(24, hy - 2, 26, hy - 1, "skin")
    return c


def sit_front(c, head_dy=0, head_dx=0, eyes=("sleepy", "sleepy"),
              mouth="small", arms="lap", led="cyan", hair=0,
              pack="lap", head_tilt=0):
    P.head_front(c, 9 + head_dx, 15 + head_dy + head_tilt, eyes=eyes,
                 mouth=mouth, led=led, hair=hair)
    P.torso_front(c, 10, 27, 6, logo=False, straps=False, peek=False,
                  keychain=False)
    # thighs toward the camera, sneakers planted on the floor
    c.rect(9, 32, 22, 34, "pants")
    c.v(15, 32, 34, "ol_grey")
    c.h(9, 22, 34, "ol_grey")
    P.shoe_front(c, 8, 35)
    P.shoe_front(c, 17, 35)
    if pack == "lap":
        P.backpack(c, 11, 28, 10, 6)
    arms_front(c, arms, 27)
    return c


def side_stand(c, head_dy=0, torso_dy=0, eyes="half", mouth="flat",
               phase=0, arms="strap", led="cyan", hair=0, hop=0,
               pack_dy=0, hunched=1):
    hx, hy = 11, 7 + head_dy
    P.torso_side(c, 10, TY + torso_dy, 10)
    P.backpack(c, 4, 18 + pack_dy, 6, 11)
    P.legs_side(c, 14, LEGS_Y, 6, phase=phase)
    P.head_side(c, hx, hy, eye=eyes, mouth=mouth, led=led, hair=hair)
    # near arm
    if arms == "strap":
        c.rect(19, 20 + torso_dy, 20, 24 + torso_dy, "hoodie")
        c.s(20, 20 + torso_dy, "hoodie_hi")
        c.rect(19, 25 + torso_dy, 20, 26 + torso_dy, "skin")
        c.rect(18, 21 + torso_dy, 18, 23 + torso_dy, "olive_sh")
    elif arms == "down":
        c.rect(17, 20 + torso_dy, 18, 25 + torso_dy, "hoodie")
        c.s(18, 20 + torso_dy, "hoodie_hi")
        c.rect(17, 26 + torso_dy, 18, 27 + torso_dy, "skin")
    elif arms == "pump":
        c.rect(19, 20 + torso_dy, 20, 22 + torso_dy, "hoodie")
        c.rect(20, 17 + torso_dy, 21, 19 + torso_dy, "skin")
    elif arms == "floor":
        c.rect(19, 21 + torso_dy, 20, 28 + torso_dy, "hoodie")
        c.rect(19, 29 + torso_dy, 20, 30 + torso_dy, "skin")
    elif arms == "ears":
        c.rect(17, 20 + torso_dy, 18, 23 + torso_dy, "hoodie")
        c.rect(16, 18 + torso_dy, 18, 20 + torso_dy, "skin")
    return c


def crouch_side(c, head_dy=0, phase=0, arms="floor", eyes="half",
                mouth="clench", led="cyan", pack="back", head_dx=0,
                step=0, lift=0):
    hx, hy = 13 + head_dx, 18 + head_dy
    if pack == "back":
        P.backpack(c, 3, 25, 6, 10)
    P.torso_side(c, 9, 27, 8)
    P.head_side(c, hx, hy, eye=eyes, mouth=mouth, led=led, hair=1)
    # thigh folded forward, sneaker planted
    c.rect(11, 34, 21, 36, "pants")
    c.h(11, 21, 36, "ol_grey")
    c.s(21, 34, "pants")
    P.shoe_side(c, 13 + step // 2, 36)              # far foot, shuffles behind
    P.shoe_side(c, 19 + step, 36, lift=lift)       # near foot, lifts mid-step
    if arms == "floor":
        c.rect(19, 29, 20, 33, "hoodie")
        c.rect(20, 34, 21, 36, "hoodie")
        c.rect(21, 37, 22, 38, "skin")
    elif arms == "knee":
        c.rect(16, 29, 17, 33, "hoodie")
        c.rect(15, 34, 16, 35, "skin")
    if pack == "head":
        P.backpack(c, 5, 9 + head_dy, 14, 8)
        c.rect(13, 16 + head_dy, 14, 18 + head_dy, "skin")
        c.rect(21, 16 + head_dy, 22, 18 + head_dy, "skin")
    return c


def sit_side(c, head_dy=0, head_tilt_px=0, eyes="half", mouth="flat",
             led="cyan", phone=True, arms="phone", pack="back", thumb=0):
    hx, hy = 11, 16 + head_dy
    P.backpack(c, 3, 26, 6, 9)
    P.torso_side(c, 9, 27, 7)
    P.head_side(c, hx, hy, eye=eyes, mouth=mouth, led=led)
    # thigh forward, shin down, sneaker on the floor
    c.rect(14, 32, 25, 34, "pants")
    c.h(14, 25, 34, "ol_grey")
    c.rect(22, 35, 25, 36, "pants")
    P.shoe_side(c, 21, 36)
    if arms == "phone":
        c.rect(17, 28, 18, 31, "hoodie")
        c.rect(18, 31, 21, 32, "skin")
        c.rect(21, 27, 23, 30, "hp")               # handset
        c.rect(22, 28, 23, 30, "cyan")             # lit screen
        c.s(22, 28 + min(thumb, 2), "white")       # thumb scrolling
        c.s(21, 27, "sole")                        # speaker slot
        # blue face light, pulsing with the scroll
        c.s(25, 22, "cyan")
        c.s(24, 24 if thumb % 2 == 0 else 23, "cyan")
        c.s(23, 25, "cyan")
    return c


def neck_cups(c, x, y):
    """headphones slid down around the neck"""
    c.rect(x - 2, y, x - 1, y + 3, "hp")
    c.rect(x + 12, y, x + 13, y + 3, "hp")
    c.h(x, x + 10, y, "hp")
    c.s(x - 2, y + 1, "cyan")
    c.s(x + 12, y + 2, "cyan")


# --------------------------------------------------------------------------
# rows
# --------------------------------------------------------------------------
def row_idle():
    out = []
    out.append(stand_front(C(), eyes=("half", "half"), mouth="flat"))
    out.append(stand_front(C(), head_dx=1, torso_dx=1, eyes=("half", "half")))
    out.append(stand_front(C(), arms="hitch", eyes=("half", "half"),
                           mouth="small"))
    out.append(stand_front(C(), head_dx=-1, torso_dx=-1,
                           eyes=("closed", "closed"), mouth="small"))
    return out


def row_idle_tense():
    out = []
    out.append(stand_front(C(), head_dy=-1, eyes=("half", "half"),
                           mouth="clench", arms="straps"))
    c = stand_front(C(), head_dy=-1, head_dx=1, eyes=("half", "half"),
                    mouth="clench", arms="straps")
    fx_sweat(c, 4, 9)
    out.append(c)
    c = stand_front(C(), head_dy=-1, eyes=("half", "open"),
                    mouth="clench", arms="straps")
    fx_sweat(c, 4, 9)
    out.append(c)
    c = stand_front(C(), head_dy=-1, head_dx=-1, eyes=("half", "half"),
                    mouth="clench", arms="straps")
    fx_sweat(c, 4, 9)
    fx_sweat(c, 28, 10)
    out.append(c)
    return out


def row_idle_panic():
    out = []
    patterns = [
        (("wide", "wide"), 0, 1),
        (("wide", "twitch"), -1, 2),
        (("wide", "wide"), 1, 1),
        (("twitch", "wide"), 0, 2),
        (("wide", "wide"), -1, 1),
        (("wide", "wide"), 0, 2),
    ]
    for eyes, dx, steam in patterns:
        c = C()
        stand_front(c, head_dx=dx, head_dy=-1, eyes=eyes, mouth="wavy",
                    arms="straps", hair=2, torso_dy=1, lift=(0, 0))
        fx_steam(c, 3 + dx, 14, steam)
        fx_steam(c, 27 + dx, 14, steam)
        fx_sweat(c, 6 + dx, 10)
        out.append(c)
    return out


def row_walk_down():
    out = []
    seq = [(1, 0, -1), (0, 0, 0), (0, 1, 1), (0, 0, 0),
           (1, 0, -1), (0, 1, 1)]
    bob = (1, 1, 1, 2, 2, 2)                     # step/settle, so the 6 frames differ
    for i, (ll, lr, sway) in enumerate(seq):
        c = C()
        stand_front(c, head_dy=bob[i], head_dx=sway, torso_dx=sway,
                    eyes=("half", "half"), mouth="small", arms="hug",
                    lift=(ll, lr), pack="chest", logo=False, straps=False,
                    peek=False)
        out.append(c)
    return out


def row_walk_up():
    out = []
    seq = [(1, 0, -1), (0, 0, 0), (0, 1, 1), (0, 0, 0),
           (1, 0, -1), (0, 1, 1)]
    bob = (0, 0, 0, 1, 1, 1)
    for i, (ll, lr, sway) in enumerate(seq):
        c = C()
        P.torso_back(c, 10, 19, 10)
        P.backpack(c, 11, 19, 9, 10)
        P.head_back(c, 9 + sway, 7 + bob[i], hair=1)
        c.rect(7, 20, 8, 26, "hoodie")
        c.rect(23, 20, 24, 26, "hoodie")
        c.rect(7, 27, 8, 28, "skin")
        c.rect(23, 27, 24, 28, "skin")
        P.legs_front(c, 10, 29, 6, ll, lr)
        out.append(c)
    return out


def row_walk_side():
    out = []
    bob = (1, 1, 1, 2, 2, 2)                     # head bob keeps all 6 frames distinct
    for i in range(6):
        c = C()
        side_stand(c, head_dy=bob[i], eyes="half", mouth="small", phase=i,
                   arms="strap")
        out.append(c)
    return out


def row_dash_squeeze():
    out = []
    for i in range(4):
        c = C()
        if i == 3:
            stand_front(c, head_dy=1, eyes=("closed", "closed"), mouth="exhale",
                        arms="down")
            fx_steam(c, 3, 16, 1)
            fx_motion(c, 1, 24, 2)
        else:
            side_stand(c, head_dy=1, eyes="half", mouth="clench", phase=i,
                       arms="down")
            # arms clamped to the body
            c.rect(18, 21, 19, 26, "hoodie")
            c.rect(18, 27, 19, 28, "skin")
            if i >= 1:
                fx_motion(c, 2, 26 + i, 2)
            if i >= 2:
                fx_motion(c, 2, 30, 2)
        out.append(c)
    return out


def row_hurt():
    out = []
    for i in range(3):
        c = C()
        stand_front(c, head_dy=-1 + i, head_dx=-1, torso_dx=-1,
                    eyes=("shut", "shut"), mouth="open", arms="straps",
                    lift=(1 if i == 1 else 0, 0))
        fx_warn(c, 26, 8)
        fx_star(c, 6, 2)
        fx_star(c, 12, 0 + i)
        out.append(c)
    return out


def row_headphones_failing():
    out = []
    for i in range(4):
        c = C()
        led = "cyan" if i == 0 else "red"
        eyes = ("half", "half") if i < 2 else ("shut", "shut")
        mouth = "wavy" if i else "flat"
        stand_front(c, eyes=eyes, mouth=mouth, arms="straps", led=led,
                    head_dx=1 if i == 2 else 0, head_dy=1 if i > 1 else 0)
        if i >= 2:
            # hand pressed over the left ear cup
            c.rect(6, 12 + (1 if i > 1 else 0), 8, 15 + (1 if i > 1 else 0), "skin")
            c.rect(17, 20, 18, 23, "hoodie")
        if i >= 1:
            fx_warn(c, 3, 9 + i)
            fx_warn(c, 27, 9 + i)
        if i == 3:
            fx_warn(c, 1, 12)
            fx_warn(c, 29, 12)
        out.append(c)
    return out


def row_eat_chocolate():
    out = []
    # 0 reach into pocket
    c = C()
    stand_front(c, eyes=("half", "half"), mouth="small", arms="pocket")
    c.s(7, 27, "gold")
    out.append(c)
    # 1 bare bar in hand
    c = C()
    stand_front(c, eyes=("open", "open"), mouth="small", arms="down",
                logo=False)
    c.rect(14, 21, 16, 25, "gold")
    c.v(15, 22, 24, "ol_olive")
    c.rect(13, 25, 17, 26, "skin")
    out.append(c)
    # 2 unwrap
    c = C()
    stand_front(c, eyes=("open", "open"), mouth="small", arms="down",
                logo=False)
    c.rect(14, 20, 16, 24, "gold")
    c.h(13, 17, 20, "sole")
    c.s(12, 19, "sole")
    c.rect(13, 25, 17, 26, "skin")
    out.append(c)
    # 3 bite
    c = C()
    stand_front(c, eyes=("sparkle", "sparkle"), mouth="bite", arms="down",
                logo=False)
    c.rect(14, 21, 16, 24, "gold")
    c.h(14, 16, 21, "sole")
    c.rect(13, 25, 17, 26, "skin")
    fx_heart(c, 20, 12)
    fx_sparkle(c, 25, 16)
    out.append(c)
    # 4 happy
    c = C()
    stand_front(c, eyes=("sparkle", "sparkle"), mouth="smile", arms="down",
                logo=False, head_dy=-1)
    c.rect(14, 22, 16, 25, "gold")
    c.rect(13, 26, 17, 27, "skin")
    fx_heart(c, 19, 11)
    fx_heart(c, 24, 8)
    fx_heart(c, 4, 12)
    fx_sparkle(c, 2, 8)
    fx_sparkle(c, 27, 14)
    out.append(c)
    return out


def row_use_powerbank():
    out = []
    # 0 pull out powerbank
    c = C()
    stand_front(c, eyes=("half", "half"), mouth="small", arms="down")
    c.rect(12, 22, 14, 25, "gold")
    c.rect(11, 26, 15, 27, "skin")
    out.append(c)
    # 1 plug cable
    c = C()
    stand_front(c, eyes=("open", "open"), mouth="small", arms="down",
                logo=False)
    c.rect(12, 22, 14, 25, "gold")
    c.h(12, 14, 22, "sole")
    c.rect(11, 26, 15, 27, "skin")
    c.line(14, 22, 20, 18, "hp")
    c.line(15, 22, 21, 18, "hp")
    out.append(c)
    # 2 charging
    c = C()
    stand_front(c, eyes=("open", "open"), mouth="small", arms="down",
                logo=False)
    c.rect(12, 22, 14, 25, "gold")
    c.rect(11, 26, 15, 27, "skin")
    c.line(14, 22, 20, 18, "hp")
    c.line(15, 22, 21, 18, "hp")
    c.rect(6, 12, 8, 14, "cyan")          # charging bar on the ear cup
    out.append(c)
    # 3 relieved
    c = C()
    stand_front(c, eyes=("sleepy", "sleepy"), mouth="smile", arms="down",
                logo=False, head_dy=-1)
    c.rect(12, 22, 14, 25, "gold")
    c.rect(11, 26, 15, 27, "skin")
    c.line(14, 22, 20, 18, "hp")
    c.line(15, 22, 21, 18, "hp")
    c.rect(6, 12, 8, 15, "cyan")
    c.rect(23, 12, 25, 15, "cyan")
    fx_sparkle(c, 2, 12)
    out.append(c)
    return out


def row_victory_exit():
    out = []
    # 0 anticipation
    c = C()
    stand_front(c, head_dy=2, eyes=("shut", "shut"), mouth="clench",
                arms="straps", torso_dy=1)
    out.append(c)
    # 1 launch
    c = C()
    c1 = stand_front(C(), head_dy=-1, eyes=("open", "open"), mouth="grin",
                     arms="up")
    out.append(c1.shift(0, -1) if False else c1)
    # 2 airborne
    c = C()
    f = stand_front(C(), head_dy=-1, eyes=("wide", "wide"), mouth="shout",
                    arms="up", lift=(1, 1))
    out.append(f.shift(0, -3))
    # 3 peak
    f = stand_front(C(), head_dy=-1, eyes=("wide", "wide"), mouth="shout",
                    arms="up", lift=(1, 1))
    out.append(f.shift(0, -5))
    # 4 land
    f = stand_front(C(), head_dy=1, eyes=("shut", "shut"), mouth="grin",
                    arms="up")
    out.append(f.shift(0, -1))
    # 5 cheer
    out.append(stand_front(C(), eyes=("open", "open"), mouth="shout",
                           arms="up", head_dy=-1))
    conf = [(2, 6, "gold"), (5, 3, "cyan"), (27, 5, "red"), (29, 10, "gold"),
            (1, 14, "sole"), (30, 17, "cyan"), (4, 20, "red"), (26, 22, "gold"),
            (8, 1, "sole"), (23, 2, "red")]
    for i, c in enumerate(out):
        if i >= 1:
            fx_confetti(c, [(x, y + i, col) for x, y, col in conf])
    return out


def row_meltdown_lose():
    out = []
    # 0 blank
    out.append(stand_front(C(), eyes=("blank", "blank"), mouth="small",
                           arms="down"))
    # 1 head drops
    out.append(stand_front(C(), head_dy=1, eyes=("blank", "blank"),
                           mouth="wavy", arms="down", torso_dy=1))
    # 2 knees buckle
    c = crouch_front(C(), head_dy=-1, eyes=("blank", "blank"), mouth="wavy",
                     arms="knees", pack="none")
    out.append(c)
    # 3 on the knees
    c = crouch_front(C(), head_dy=1, eyes=("shut", "shut"), mouth="small",
                     arms="knees", pack="none")
    out.append(c)
    # 4 ghost puff
    c = crouch_front(C(), head_dy=2, eyes=("closed", "closed"), mouth="exhale",
                     arms="knees", pack="none")
    c.h(9, 12, 26, "white")
    c.h(10, 13, 25, "white")
    c.s(11, 24, "white")
    c.s(7, 26, "white")
    c.s(14, 24, "white")
    out.append(c)
    # 5 slumped + headphones at the neck + tiny white flag
    c = crouch_front(C(), head_dy=3, eyes=("closed", "closed"), mouth="small",
                     arms="knees", pack="none", led="cyan")
    neck_cups(c, 9, 30)
    c.v(26, 18, 36, "pants")            # pole
    c.rect(27, 18, 30, 22, "white")     # flag
    c.s(30, 23, "white")
    c.rect(24, 33, 25, 34, "skin")      # hand on the pole
    out.append(c)
    return out


def row_crouch_down():
    out = []
    # 0 anticipation: slight lean back
    out.append(stand_front(C(), head_dy=-1, eyes=("open", "open"),
                           mouth="small", arms="down"))
    # 1 knees bend
    c = C()
    P.head_front(c, 9, 11, eyes=("half", "half"), mouth="small")
    P.torso_front(c, 10, 24, 8, logo=False, straps=False, peek=False,
                  keychain=False)
    c.rect(9, 32, 22, 34, "pants")
    P.shoe_front(c, 8, 35)
    P.shoe_front(c, 17, 35)
    c.rect(7, 25, 8, 30, "hoodie")
    c.rect(23, 25, 24, 30, "hoodie")
    c.rect(7, 31, 8, 32, "skin")
    c.rect(23, 31, 24, 32, "skin")
    arms_front(c, "down", 24)
    out.append(c)
    # 2 halfway down, pack sliding up over the shoulders
    c = C()
    P.backpack(c, 8, 15, 12, 8)
    P.torso_front(c, 10, 25, 8, logo=False, straps=False, peek=False,
                  keychain=False)
    P.head_front(c, 9, 13, eyes=("half", "half"), mouth="small")
    c.rect(9, 33, 22, 35, "pants")
    P.shoe_front(c, 8, 35)
    P.shoe_front(c, 17, 35)
    c.rect(7, 26, 8, 31, "hoodie")
    c.rect(23, 26, 24, 31, "hoodie")
    c.rect(7, 32, 8, 33, "skin")
    c.rect(23, 32, 24, 33, "skin")
    out.append(c)
    # 3 low squat + dust
    c = crouch_front(C(), eyes=("half", "half"), mouth="small", arms="knees")
    fx_dust(c, 12, 39)
    fx_dust(c, 18, 39)
    out.append(c)
    return out


def row_crouch_idle():
    out = []
    eyes = [("half", "half"), ("half", "half"),
            ("sleepy", "sleepy"), ("closed", "closed")]
    for i in range(4):
        breathe = (0, -1, 0, 1)[i]
        c = crouch_front(C(), head_dy=breathe, eyes=eyes[i],
                         mouth="small", arms="ears", led="cyan")
        out.append(c)
    return out


def row_crouch_walk_down():
    out = []
    seq = [(1, 0, -1), (0, 0, 0), (0, 1, 1), (0, 0, 0),
           (1, 0, -1), (0, 1, 1)]
    bob = (0, 0, 0, -1, -1, -1)                  # waddle dip on the shuffle
    for i, (ll, lr, sway) in enumerate(seq):
        c = crouch_front(C(), head_dy=bob[i], head_dx=sway,
                         eyes=("half", "half"), mouth="clench", arms="up",
                         pack="over_head")
        if sway:
            fx_motion(c, 2, 30, 1)
        out.append(c)
    return out


def row_crouch_walk_side():
    out = []
    # step = near sneaker offset, lift = toe-off, bob = head/torso dip
    seq = [(2, 1, 0), (0, 0, -1), (-2, 0, -1), (-2, 0, 0), (0, 1, 0),
           (2, 1, -1)]
    for i, (step, lift, bob) in enumerate(seq):
        c = crouch_side(C(), head_dy=bob, arms="floor", eyes="half",
                        mouth="clench", step=step, lift=lift)
        if lift:
            fx_motion(c, 2, 28 + (i % 2), 1)
        out.append(c)
    return out


def row_crouch_hurt():
    out = []
    for i in range(3):
        c = crouch_front(C(), head_dy=-1, head_dx=-1, eyes=("shut", "shut"),
                         mouth="open", arms="pack", pack="cover")
        fx_star(c, 4, 6 + i)
        fx_star(c, 26, 8 + i)
        out.append(c)
    return out


def row_stand_up():
    out = []
    # 0 squat, hands on knees
    out.append(crouch_front(C(), eyes=("half", "half"), mouth="small",
                            arms="knees", pack="none"))
    # 1 push off, straightening with a groan
    c = C()
    P.head_front(c, 9, 14, eyes=("shut", "shut"), mouth="exhale")
    P.torso_front(c, 10, 26, 8, logo=False, straps=False, peek=False,
                  keychain=False)
    c.rect(10, 34, 21, 36, "pants")
    P.shoe_front(c, 9, 35)
    P.shoe_front(c, 16, 35)
    c.rect(8, 28, 9, 31, "hoodie")
    c.rect(23, 28, 24, 31, "hoodie")
    c.rect(8, 32, 9, 33, "skin")
    c.rect(23, 32, 24, 33, "skin")
    out.append(c)
    # 2 nearly up
    out.append(stand_front(C(), head_dy=1, eyes=("sleepy", "sleepy"),
                           mouth="small", arms="down"))
    # 3 standing, hitches the strap
    out.append(stand_front(C(), eyes=("open", "open"), mouth="small",
                           arms="hitch"))
    return out


def row_sit_down():
    out = []
    # 0 standing front, sigh
    out.append(stand_front(C(), eyes=("sleepy", "sleepy"), mouth="small",
                           arms="down"))
    # 1 turns
    out.append(side_stand(C(), head_dy=1, eyes="sleepy", mouth="small",
                          arms="down", phase=0))
    # 2 drops onto the seat
    c = sit_side(C(), head_dy=-1, eyes="sleepy", mouth="small", phone=False,
                 arms="lap")
    out.append(c)
    # 3 settled, pack onto the lap
    c = sit_front(C(), eyes=("sleepy", "sleepy"), mouth="small", arms="lap")
    out.append(c)
    return out


def row_sit_front_idle():
    out = []
    out.append(sit_front(C(), eyes=("sleepy", "sleepy"), mouth="small"))
    out.append(sit_front(C(), head_dy=0, head_tilt=1, eyes=("sleepy", "sleepy"),
                         mouth="small", head_dx=1))
    out.append(sit_front(C(), head_dy=1, head_tilt=1, eyes=("closed", "closed"),
                         mouth="small", head_dx=1))
    c = sit_front(C(), head_dy=2, head_tilt=2, eyes=("closed", "closed"),
                  mouth="small", head_dx=1)
    fx_z(c, 24, 12)
    out.append(c)
    return out


def row_sit_side_idle():
    out = []
    # (head dip, eyes, thumb row) - a scrolling thumb with a subtle nod
    seq = [(0, "half", 0), (0, "half", 1), (-1, "half", 2),
           (0, "closed", 1)]
    for dy, eyes, thumb in seq:
        c = sit_side(C(), head_dy=dy, eyes=eyes, mouth="small", thumb=thumb)
        out.append(c)
    return out


def row_sit_sleep():
    out = []
    frames = [(0, "closed", 0), (1, "closed", 1), (2, "closed", 2),
              (1, "sleepy", 2), (2, "closed", 2), (0, "closed", 1)]
    lean = (1, 1, 2, 1, 0, 1)                    # nod drift, frame 4 settles
    for i, (dy, eyes, z) in enumerate(frames):
        c = sit_front(C(), head_dy=dy, head_tilt=min(dy, 2),
                      eyes=(eyes, eyes), mouth="small", head_dx=lean[i],
                      led="cyan" if i % 2 else "ol",
                      pack="lap")
        # drool
        c.s(14, 27 + dy, "white")
        c.s(14, 28 + dy, "white")
        for k in range(z + 1):
            fx_z(c, 23 + k * 2, 14 - k * 4)
        out.append(c)
    return out


def row_sit_panic():
    out = []
    for i in range(4):
        c = sit_front(C(), head_dy=-1, eyes=("wide", "twitch") if i % 2 else
                      ("twitch", "wide"), mouth="wavy", arms="lap",
                      head_dx=(1, 0, -1, 1)[i])
        if i >= 1:
            fx_steam(c, 3, 20, 1 + (i % 2))
            fx_steam(c, 27, 20, 1 + (i % 2))
        ky = 30 + (i % 2)                         # knees bounce
        c.rect(9, ky, 10, ky + 1, "skin")
        c.rect(21, ky, 22, ky + 1, "skin")
        out.append(c)
    return out


def row_sit_offer_seat():
    out = []
    out.append(sit_front(C(), eyes=("sleepy", "sleepy"), mouth="small",
                         arms="lap"))
    out.append(sit_front(C(), eyes=("wide", "wide"), mouth="open",
                         head_dx=1, arms="lap"))
    c = sit_front(C(), eyes=("open", "open"), mouth="small", head_dy=-2,
                  arms="lap")
    out.append(c)
    out.append(stand_front(C(), eyes=("open", "open"), mouth="smile",
                           arms="gesture"))
    out.append(stand_front(C(), eyes=("sleepy", "sleepy"), mouth="grin",
                           arms="gesture"))
    return out


def row_earthquake_react():
    out = []
    for i in range(4):
        dx = (-1, 1, -1, 0)[i]
        c = C()
        stand_front(c, head_dx=dx, torso_dx=dx, head_dy=-1,
                    eyes=("wide", "wide"), mouth="open", arms="rail",
                    lift=(1 if dx > 0 else 0, 0), led="cyan",
                    hair=1 if i % 2 else 0)
        fx_motion(c, 2, 12 + i, 1)
        fx_motion(c, 27, 16 - i, 1)
        if i >= 2:
            fx_sweat(c, 3, 11)
        out.append(c)
    return out


def row_blackout_react():
    out = []
    for i in range(4):
        c = stand_front(C(), head_dx=(-1, 1, 0, 0)[i], eyes=("wide", "wide"),
                        mouth="small", arms="down", led=None, hair=1,
                        torso_dx=(-1, 1, 0, 0)[i])
        c = c.darken()
        # the LEDs keep glowing cyan in the dark
        P._led_ring(c, 6, 14, "cyan")
        P._led_ring(c, 23, 14, "cyan")
        c.h(10, 11, 7, "cyan")
        if i >= 2:
            c.rect(14, 21, 17, 25, "hp")
            c.rect(15, 22, 16, 24, "cyan")
            c.rect(13, 24, 18, 25, "skin")
        if i == 3:
            # flashlight on: a widening cone of cold white light
            c.rect(16, 20, 17, 21, "sole")
            c.h(18, 21, 19, "sole")
            c.h(20, 24, 17, "sole")
            c.h(22, 26, 15, "sole")
            c.s(25, 13, "sole")
        out.append(c)
    return out


ROWS = [
    ("idle", 6.0, row_idle),
    ("idle_tense", 5.0, row_idle_tense),
    ("idle_panic", 8.0, row_idle_panic),
    ("walk_down", 10.0, row_walk_down),
    ("walk_up", 10.0, row_walk_up),
    ("walk_side", 10.0, row_walk_side),
    ("dash_squeeze", 12.0, row_dash_squeeze),
    ("hurt", 8.0, row_hurt),
    ("headphones_failing", 6.0, row_headphones_failing),
    ("eat_chocolate", 6.0, row_eat_chocolate),
    ("use_powerbank", 6.0, row_use_powerbank),
    ("victory_exit", 8.0, row_victory_exit),
    ("meltdown_lose", 6.0, row_meltdown_lose),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle", 5.0, row_crouch_idle),
    ("crouch_walk_down", 10.0, row_crouch_walk_down),
    ("crouch_walk_side", 10.0, row_crouch_walk_side),
    ("crouch_hurt", 8.0, row_crouch_hurt),
    ("stand_up", 8.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_sleep", 4.0, row_sit_sleep),
    ("sit_panic", 8.0, row_sit_panic),
    ("sit_offer_seat", 6.0, row_sit_offer_seat),
    ("earthquake_react", 8.0, row_earthquake_react),
    ("blackout_react", 5.0, row_blackout_react),
]
