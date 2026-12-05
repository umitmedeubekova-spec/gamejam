"""All 21 animation rows of the grandmother (әже)."""

from azhe_palette import canvas, PAL_A, OUTLINE_A, LUM_A
import azhe_parts as A

HEAD_X, HEAD_Y = 9, 8
COAT_X, COAT_Y, COAT_H = 8, 22, 12
BAG_X, BAG_Y = 1, 28
CANE_X = 25


# --------------------------------------------------------------------------
# helpers
# --------------------------------------------------------------------------
def check_block(c, x, y, w, h, skip_corners=True):
    for row in range(h):
        for col in range(w):
            if skip_corners and ((row, col) in ((0, 0), (0, w - 1),
                                                (h - 1, 0), (h - 1, w - 1))):
                continue
            c.s(x + col, y + row,
                ("bagR", "white", "bagB")[((col // 2) + (row // 2)) % 3])


def arms(c, mode="bag", ty=22):
    if mode == "bag":                       # one hand on the trolley handle
        A.arm_front(c, 8, ty + 1, 3)
        c.rect(7, ty + 4, 8, ty + 5, "skin")
        A.arm_front(c, 22, ty + 1, 4)
        c.rect(24, ty + 4, 25, ty + 5, "skin")
    elif mode == "cane":
        A.arm_front(c, 8, ty + 1, 3)
        A.arm_front(c, 22, ty + 1, 3)
        c.rect(24, ty + 4, 25, ty + 5, "skin")
    elif mode == "crossed":
        c.rect(9, ty + 3, 21, ty + 5, "coat")
        c.h(10, 20, ty + 3, "coat_hi")
        c.h(9, 21, ty + 5, "coat_sh")
        c.rect(19, ty + 4, 21, ty + 5, "skin")
        c.rect(8, ty + 4, 10, ty + 5, "skin")
    elif mode == "up":                      # both hands overhead on a rail
        c.rect(7, ty - 7, 8, ty + 2, "coat")
        c.rect(22, ty - 7, 23, ty + 2, "coat")
        c.rect(7, ty - 10, 8, ty - 8, "skin")
        c.rect(22, ty - 10, 23, ty - 8, "skin")
    elif mode == "wag":                     # scolding index finger
        c.rect(7, ty + 2, 8, ty + 5, "coat")
        c.rect(22, ty + 1, 23, ty + 3, "coat")
        c.rect(23, ty - 1, 25, ty + 2, "skin")
        c.s(25, ty - 2, "skin")
        c.s(24, ty - 2, "skin")
    elif mode == "back":                    # hand on the lower back
        c.rect(8, ty + 1, 9, ty + 4, "coat")
        c.rect(21, ty + 2, 22, ty + 4, "coat")
        c.rect(19, ty + 5, 21, ty + 6, "skin")
    elif mode == "point_self":
        A.arm_front(c, 8, ty + 1, 3)
        c.rect(22, ty + 1, 23, ty + 3, "coat")
        c.rect(20, ty + 3, 21, ty + 5, "skin")
    elif mode == "flail":
        c.rect(5, ty - 2, 6, ty + 3, "coat")
        c.rect(24, ty - 2, 25, ty + 3, "coat")
        c.rect(3, ty - 5, 5, ty - 3, "skin")
        c.rect(24, ty - 5, 26, ty - 3, "skin")
    return c


def stand(c, head_dy=0, head_dx=0, eyes="stern", mouth="smirk", lean=0,
          arm="bag", bag_swing=0, cane_tilt=0, scarf=0, dots=True,
          lift=0, buttons=True, cane=True, bag=True, hem=True):
    if bag:
        A.trolley_bag(c, BAG_X + bag_swing, BAG_Y)
    A.coat_front(c, COAT_X + lean, COAT_Y, COAT_H, buttons=buttons, hem=hem)
    A.socks_shoes_front(c)
    if cane:
        A.cane(c, CANE_X, 19, 39, tilt=cane_tilt)
    A.head_front(c, HEAD_X + head_dx, HEAD_Y + head_dy, eyes=eyes, mouth=mouth,
                 dots=dots, scarf_crooked=scarf)
    arms(c, arm, COAT_Y, )
    return c


def crouch(c, head_dy=0, head_dx=0, eyes="stern", mouth="smirk", arm="bag",
           bag=True, bag_pos=(1, 30), cane=False, scarf=0):
    if bag:
        A.trolley_bag(c, bag_pos[0], bag_pos[1], w=7, h=8)
    A.coat_front(c, 8, 29, 7, buttons=True, hem=True)
    # folded legs: socks and shoes tucked under the coat
    c.rect(9, 34, 22, 35, "sock")
    c.h(9, 22, 35, "coat_sh")
    c.s(13, 34, "skin_sh")
    c.s(18, 34, "skin_sh")
    A.socks_shoes_front(c)
    if cane:
        A.cane(c, CANE_X, 26, 39)
    A.head_front(c, 9 + head_dx, 15 + head_dy, eyes=eyes, mouth=mouth,
                 scarf_crooked=scarf)
    if arm == "bag":
        c.rect(8, 30, 9, 33, "coat")
        c.rect(7, 34, 8, 35, "skin")
        c.rect(22, 30, 23, 33, "coat")
        c.rect(23, 34, 24, 35, "skin")
    elif arm == "reach":
        c.rect(8, 30, 9, 33, "coat")
        c.rect(6, 33, 7, 35, "skin")
        c.rect(22, 30, 23, 33, "coat")
        c.rect(23, 34, 24, 35, "skin")
    elif arm == "floor":
        c.rect(8, 30, 9, 34, "coat")
        c.rect(8, 35, 9, 36, "skin")
        c.rect(22, 30, 23, 33, "coat")
        c.rect(23, 34, 24, 35, "skin")
    elif arm == "wag":
        c.rect(8, 30, 9, 33, "coat")
        c.rect(22, 29, 23, 31, "coat")
        c.rect(23, 27, 25, 30, "skin")
        c.s(25, 26, "skin")
    return c


def sit(c, head_dy=0, head_dx=0, eyes="stern", mouth="smirk", arm="lap",
        bag="lap", cane_between=False, scarf=0, lean=0, head_turn=None):
    A.coat_front(c, 8, 28, 8, buttons=True, hem=True)
    # thighs forward, socks and shoes on the floor
    c.rect(8, 35, 23, 36, "coat")
    c.h(8, 23, 36, "coat_sh")
    A.socks_shoes_front(c)
    if head_turn is None:
        A.head_front(c, 9 + head_dx, 14 + head_dy, eyes=eyes, mouth=mouth,
                     scarf_crooked=scarf)
    else:
        A.head_side(c, 10 + head_dx, 13 + head_dy, eyes=eyes, mouth=mouth)
        c.h(8, 10, 15 + head_dy, "coat_hi")
    if bag == "lap":
        check_block(c, 9, 30, 12, 6)
        c.h(9, 20, 30, "white")
    elif bag == "side":
        check_block(c, 1, 31, 7, 7)
    if cane_between:
        A.cane(c, 15, 26, 39)
        c.rect(13, 28, 15, 30, "skin")
        c.rect(17, 28, 19, 30, "skin")
    if arm == "lap":
        c.rect(8, 28, 9, 31, "coat")
        c.rect(7, 31, 9, 32, "skin")
        c.rect(22, 28, 23, 31, "coat")
        c.rect(22, 31, 24, 32, "skin")
    elif arm == "bag":
        c.rect(8, 28, 9, 31, "coat")
        c.rect(7, 31, 9, 32, "skin")
        c.rect(22, 28, 23, 32, "coat")
        c.rect(20, 32, 22, 33, "skin")
    elif arm == "wag":
        c.rect(8, 28, 9, 31, "coat")
        c.rect(7, 31, 9, 32, "skin")
        c.rect(22, 28, 23, 30, "coat")
        c.rect(23, 25, 25, 28, "skin")
        c.s(25, 24, "skin")
    elif arm == "crossed":
        c.rect(9, 30, 21, 32, "coat")
        c.h(10, 20, 30, "coat_hi")
        c.h(9, 21, 32, "coat_sh")
        c.rect(19, 31, 21, 32, "skin")
        c.rect(8, 31, 10, 32, "skin")
    return c


# --------------------------------------------------------------------------
# rows
# --------------------------------------------------------------------------
def row_idle_suspicious():
    out = []
    out.append(stand(canvas(), head_dx=-1, eyes="look_left", mouth="smirk"))
    out.append(stand(canvas(), head_dx=1, eyes="look_right", mouth="smirk"))
    # adjusts the headscarf, chin up
    c = stand(canvas(), head_dy=-1, eyes="stern", mouth="flat")
    c.rect(22, 13, 23, 19, "coat")
    c.rect(22, 10, 24, 12, "skin")
    out.append(c)
    # squints and sniffs
    c = stand(canvas(), head_dy=-1, eyes="squint", mouth="frown")
    c.s(24, 16, "white")
    c.s(25, 17, "white")
    out.append(c)
    return out


def row_walk():
    out = []
    steps = [(-1, 1, 1), (0, 2, 0), (1, 1, 0), (-1, 2, 0),
             (0, 1, 1), (1, 2, 0)]
    for swing, bob, lf in steps:
        c = canvas()
        stand(c, head_dy=bob, lean=(1 if swing > 0 else 0), eyes="stern",
              mouth="flat", bag_swing=swing,
              cane_tilt=(1 if swing > 0 else 0))
        # shuffling shoes: a 1 px shuffle line under the lifted foot
        if lf:
            c.h(9, 11, 37, "white")
        out.append(c)
    return out


def row_shove():
    out = []
    # 0-1 wind up
    c = canvas()
    stand(c, lean=-1, head_dx=-1, eyes="angry", mouth="shout", bag=False)
    check_block(c, 2, 17, 6, 6)
    c.rect(6, 22, 7, 25, "coat")
    c.rect(6, 19, 7, 21, "skin")
    out.append(c)
    c = canvas()
    stand(c, lean=-2, head_dx=-1, eyes="angry", mouth="shout", bag=False)
    check_block(c, 1, 13, 7, 6)
    c.rect(5, 19, 6, 24, "coat")
    c.rect(4, 16, 6, 18, "skin")
    out.append(c)
    # 2 swing through
    c = canvas()
    stand(c, lean=1, head_dx=1, eyes="angry", mouth="shout", bag=False,
          cane=False)
    check_block(c, 15, 23, 8, 5)
    c.rect(20, 24, 21, 27, "coat")
    c.rect(21, 22, 22, 23, "skin")
    c.h(3, 4, 19, "white")
    c.h(2, 3, 24, "white")
    out.append(c)
    # 3 impact
    c = canvas()
    stand(c, lean=2, head_dx=1, eyes="angry", mouth="shout", bag=False,
          cane=False)
    check_block(c, 23, 22, 7, 5)
    c.rect(21, 23, 22, 27, "coat")
    c.rect(22, 21, 23, 22, "skin")
    c.s(30, 19, "white")
    c.s(30, 24, "white")
    out.append(c)
    # 4 recover
    c = canvas()
    stand(c, lean=1, head_dx=1, eyes="stern", mouth="smirk", bag=False)
    check_block(c, 17, 27, 7, 6)
    c.rect(21, 23, 22, 26, "coat")
    out.append(c)
    # 5 smug nod
    out.append(stand(canvas(), head_dy=1, eyes="squint", mouth="smile"))
    return out


def row_scold():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dy=(-1, -1, -2, -1)[i],
                  head_dx=(1, 0, -1, 0)[i],
                  eyes=("angry", "angry", "angry", "squint")[i],
                  mouth="shout", arm="wag")
        A.speech_dots(c, 26, 11)
        if i % 2:
            c.s(25, 19 + i, "skin")           # wagging finger tip
        out.append(c)
    return out


def row_demand_seat():
    out = []
    # 0 cane jab to the right
    c = stand(canvas(), eyes="angry", mouth="shout", cane=False)
    c.rect(22, 24, 27, 25, "wood")
    c.h(27, 29, 24, "wood")
    c.rect(6, 26, 8, 27, "skin")
    out.append(c)
    # 1 points at herself
    out.append(stand(canvas(), eyes="stern", mouth="flat", arm="point_self"))
    # 2 back to the seat
    c = stand(canvas(), head_dx=1, eyes="angry", mouth="shout", cane=False)
    c.rect(23, 22, 28, 23, "wood")
    c.h(28, 30, 22, "wood")
    out.append(c)
    # 3 impatient foot tap
    c = stand(canvas(), eyes="squint", mouth="frown")
    c.rect(16, 35, 22, 38, "dark")
    c.h(16, 22, 35, "ol_grey")
    c.h(16, 18, 36, "white")
    out.append(c)
    return out


def row_offended():
    out = []
    out.append(stand(canvas(), head_dy=-1, eyes="stern", mouth="frown",
                     arm="crossed"))
    out.append(stand(canvas(), head_dy=-1, head_dx=1, eyes="look_right",
                     mouth="frown", arm="crossed"))
    # turned away
    c = canvas()
    A.trolley_bag(c, BAG_X, BAG_Y)
    A.coat_front(c, COAT_X, COAT_Y, COAT_H)
    A.socks_shoes_front(c)
    c.rect(9, 25, 21, 27, "coat")
    c.h(10, 20, 25, "coat_hi")
    A.head_side(c, 10, 8, eyes="closed", mouth="frown")
    A.storm_cloud(c, 22, 6)
    out.append(c)
    # peeking back
    c = canvas()
    A.trolley_bag(c, BAG_X, BAG_Y)
    A.coat_front(c, COAT_X, COAT_Y, COAT_H)
    A.socks_shoes_front(c)
    c.rect(9, 25, 21, 27, "coat")
    c.h(10, 20, 25, "coat_hi")
    A.head_side(c, 10, 8, eyes="peek", mouth="frown")
    A.storm_cloud(c, 22, 6)
    A.speech_dots(c, 26, 12)
    out.append(c)
    return out


def row_sit_happy():
    out = []
    # 0 lowering with a groan
    c = canvas()
    A.trolley_bag(c, 1, 30, 7, 8)
    A.coat_front(c, 8, 26, 9, hem=True)
    c.rect(9, 35, 22, 36, "coat")
    A.socks_shoes_front(c)
    A.head_front(c, 9, 12, eyes="shut", mouth="groan")
    c.rect(8, 26, 9, 30, "coat")
    c.rect(22, 26, 23, 30, "coat")
    out.append(c)
    # 1 plops down
    out.append(sit(canvas(), eyes="shut", mouth="groan", bag="lap"))
    # 2 settled
    out.append(sit(canvas(), eyes="stern", mouth="smile", bag="lap"))
    # 3 rummages for seeds
    c = sit(canvas(), head_dy=1, eyes="stern", mouth="flat", bag="lap",
            arm="bag")
    c.rect(10, 31, 12, 33, "white")
    out.append(c)
    # 4 holds the seed bag
    c = sit(canvas(), eyes="squint", mouth="smile", bag="lap", arm="lap")
    c.rect(12, 30, 15, 33, "white")
    c.s(13, 31, "dark")
    c.s(14, 32, "dark")
    out.append(c)
    # 5 cracks one, happy sparkles
    c = sit(canvas(), head_dy=1, eyes="closed", mouth="smile", bag="lap")
    c.rect(13, 30, 16, 32, "white")
    c.s(14, 31, "dark")
    for sx, sy in ((22, 26), (25, 22), (19, 23)):
        c.s(sx, sy, "scarfG")
        c.s(sx + 1, sy, "scarfG")
        c.s(sx, sy + 1, "scarfG")
    out.append(c)
    return out


def row_stumble():
    out = []
    c = stand(canvas(), lean=-2, head_dx=-1, eyes="wide", mouth="o",
              arm="flail")
    out.append(c)
    out.append(stand(canvas(), lean=2, head_dx=1, eyes="wide", mouth="shout",
                     arm="flail"))
    # grabs the cane with both hands
    c = canvas()
    A.coat_front(c, 8, 22, 12)
    A.socks_shoes_front(c)
    A.cane(c, 24, 18, 39)
    c.rect(20, 22, 21, 25, "coat")
    c.rect(22, 22, 23, 24, "skin")
    c.rect(6, 22, 7, 25, "coat")
    c.rect(23, 23, 24, 24, "skin")
    A.head_front(c, 9, 9, eyes="shut", mouth="o")
    out.append(c)
    # glare
    out.append(stand(canvas(), head_dy=-1, eyes="angry", mouth="frown",
                     arm="crossed"))
    return out


def row_earthquake():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dy=(-1, -1, 0, -1)[i],
                  head_dx=(-1, 1, -1, 0)[i],
                  eyes="closed", mouth="wavy", arm="up")
        c.rect(7, 12, 8, 13, "skin")
        c.rect(22, 12, 23, 13, "skin")
        if i % 2:
            for k, (sx, sy) in enumerate(((5, 12), (4, 11), (6, 13))):
                c.s(sx, sy, "scarf")
            for k, (sx, sy) in enumerate(((26, 11), (27, 10), (25, 12))):
                c.s(sx, sy, "scarf")
        out.append(c)
    return out


def row_blackout():
    out = []
    from azhe_palette import DARK_A
    for i in range(4):
        c = stand(canvas(), head_dx=(-1, 1, 0, 0)[i], eyes="wide", mouth="flat")
        c = c.remap(DARK_A)
        c.s(12, 15, "white")             # lens glint in the dark
        c.s(18, 15, "white")
        c.v(25, 25, 39, "wood")
        if i >= 2:
            c.rect(13, 24, 16, 28, "dark")
            c.rect(14, 25, 15, 26, "white")
        if i == 3:
            c.h(17, 20, 24, "white")
            c.h(19, 24, 22, "white")
            c.h(22, 27, 20, "white")
        out.append(c)
    return out


def row_crouch_down():
    out = []
    out.append(stand(canvas(), eyes="stern", mouth="flat"))
    # 1 bends with a hand on the lower back
    c = canvas()
    A.trolley_bag(c, 1, 29, 7, 8)
    A.coat_front(c, 8, 25, 9, hem=True)
    c.rect(9, 35, 22, 36, "coat")
    A.socks_shoes_front(c)
    A.cane(c, 25, 22, 39)
    c.rect(8, 26, 9, 29, "coat")
    c.rect(19, 28, 21, 29, "skin")
    A.head_front(c, 9, 11, eyes="shut", mouth="groan")
    out.append(c)
    # 2 lower
    out.append(crouch(canvas(), head_dy=-1, eyes="shut", mouth="groan",
                      arm="bag", cane=True))
    # 3 low squat
    out.append(crouch(canvas(), eyes="stern", mouth="flat", arm="bag",
                      cane=True))
    return out


def row_crouch_idle():
    out = []
    for i in range(4):
        c = crouch(canvas(), head_dy=(0, -1, 0, 1)[i],
                   eyes=("stern", "stern", "squint", "stern")[i],
                   mouth="flat", arm="reach", scarf=(1 if i == 3 else 0))
        if i == 3:
            c.rect(4, 32, 6, 34, "white")       # handkerchief
        out.append(c)
    return out


def row_crouch_pick_up():
    out = []
    out.append(crouch(canvas(), eyes="stern", mouth="flat", arm="reach",
                      cane=True))
    # reach for the apple
    c = crouch(canvas(), head_dy=1, eyes="squint", mouth="flat", arm="floor")
    c.rect(11, 37, 12, 38, "bagR")
    c.s(11, 36, "scarfG")
    out.append(c)
    # fingers on it
    c = crouch(canvas(), head_dy=1, eyes="squint", mouth="smirk", arm="floor")
    c.rect(12, 36, 13, 37, "bagR")
    c.s(12, 35, "scarfG")
    out.append(c)
    # wags a finger at the floor
    c = crouch(canvas(), eyes="angry", mouth="shout", arm="wag")
    c.rect(12, 37, 13, 38, "bagR")
    A.speech_dots(c, 27, 30)
    out.append(c)
    # stands with the prize
    c = stand(canvas(), eyes="squint", mouth="smile", arm="wag")
    c.rect(24, 16, 25, 18, "bagR")
    c.s(25, 15, "scarfG")
    out.append(c)
    return out


def row_stand_up():
    out = []
    out.append(crouch(canvas(), eyes="shut", mouth="groan", arm="floor",
                      cane=True))
    # pushes up on the cane, back cracks
    c = canvas()
    A.trolley_bag(c, 1, 30, 7, 8)
    A.coat_front(c, 8, 26, 9, hem=True)
    c.rect(9, 35, 22, 36, "coat")
    A.socks_shoes_front(c)
    A.cane(c, 25, 21, 39)
    c.rect(8, 27, 9, 30, "coat")
    A.head_front(c, 9, 12, eyes="shut", mouth="groan")
    c.h(20, 22, 24, "white")
    c.s(21, 23, "white")
    out.append(c)
    out.append(stand(canvas(), head_dy=1, eyes="shut", mouth="groan",
                     arm="bag", lean=1))
    # dramatic sigh
    out.append(stand(canvas(), head_dy=-1, eyes="closed", mouth="o",
                     arm="bag"))
    return out


def row_sit_down():
    out = []
    out.append(stand(canvas(), eyes="stern", mouth="flat"))
    # backs up, feels for the seat with the cane
    c = canvas()
    A.trolley_bag(c, 1, 28)
    A.coat_side(c, 7, 22, 12)
    A.socks_shoes_side(c, 34, 36, 8)
    A.head_side(c, 10, 8, eyes="stern", mouth="flat")
    c.rect(21, 24, 22, 27, "coat")
    c.rect(24, 20, 25, 24, "wood")
    c.h(24, 26, 19, "wood")
    out.append(c)
    # plops down
    c = sit(canvas(), eyes="shut", mouth="groan", bag="side", head_turn=False)
    out.append(c)
    # bag on the lap
    out.append(sit(canvas(), eyes="stern", mouth="smirk", bag="lap"))
    return out


def row_sit_front_idle():
    out = []
    for i in range(4):
        c = sit(canvas(), eyes=("look_left", "stern", "look_right", "stern")[i],
                mouth="flat", bag="side", cane_between=True, arm="lap")
        if i != 1:
            c.s(12 + (1 if i == 3 else 0), 20, "white")   # lens glint sweeps
        out.append(c)
    return out


def row_sit_side_idle():
    out = []
    for i in range(4):
        c = canvas()
        A.trolley_bag(c, 1, 30, 7, 8)
        A.coat_side(c, 8, 28, 8)
        c.rect(10, 35, 23, 36, "coat")
        A.socks_shoes_side(c, 34, 36, 16)
        A.head_side(c, 11, 14, eyes="stern", mouth="smirk")
        check_block(c, 8, 31, 8, 5)
        # hand + boiled egg, lifting and turning as she peels it
        c.rect(15, 28, 17, 30 - (i % 2), "skin")
        c.rect(16, 27 - (i % 2), 18, 28 - (i % 2), "white")
        if i % 2:
            c.s(18, 26 - (i % 2), "white")
        A.music_note(c, 24 + i // 2, 16 + (i % 2))
        out.append(c)
    return out


def row_sit_scold():
    out = []
    for i in range(4):
        c = sit(canvas(), head_dx=(1, 0, -1, 0)[i],
                head_dy=(-1, -1, -2, -1)[i], eyes="angry", mouth="shout",
                bag="lap", arm="wag")
        A.speech_dots(c, 26, 18)
        if i % 2:
            c.s(25, 19 + i, "skin")           # finger wag
        out.append(c)
    return out


def row_sit_eat_seeds():
    out = []
    for i in range(6):
        c = sit(canvas(), head_dy=(0, 1, 0, 1, 0, 1)[i],
                head_dx=(0, 1, -1, -1, 0, 1)[i],
                eyes=("squint", "closed", "squint", "stern", "closed",
                      "squint")[i],
                mouth="smirk", bag="lap", arm="lap")
        # paper cone in her lap
        c.rect(17, 31, 20, 33, "white")
        c.h(18, 19, 30, "white")
        c.s(19, 32, "dark")
        if i in (1, 3, 5):
            c.s(21, 30, "ol_burg")      # spitting a shell
        if i >= 3:
            for sx, sy in ((23, 27), (26, 24)):
                c.s(sx, sy, "scarfG")
                c.s(sx + 1, sy, "scarfG")
        out.append(c)
    return out


def row_sit_doze():
    out = []
    for i in range(4):
        c = sit(canvas(), head_dy=(1, 2, 0, 1)[i], eyes="closed", mouth="flat",
                bag="lap", arm="bag")
        if i == 3:
            c.rect(11, 20, 12, 20, "dark")
            c.rect(10, 19, 11, 19, "white")
        out.append(c)
    return out


def row_sit_offended():
    out = []
    for i in range(4):
        c = sit(canvas(), head_dy=(0, 1, 0, -1)[i], eyes="closed",
                mouth="frown", bag="lap", arm="crossed",
                head_turn=(i >= 2))
        if i >= 1:
            A.storm_cloud(c, 22, 10)
        if i == 3:
            A.speech_dots(c, 26, 16)
        out.append(c)
    return out


ROWS = [
    ("idle_suspicious", 5.0, row_idle_suspicious),
    ("walk", 9.0, row_walk),
    ("shove", 12.0, row_shove),
    ("scold", 8.0, row_scold),
    ("demand_seat", 6.0, row_demand_seat),
    ("offended", 5.0, row_offended),
    ("sit_happy", 6.0, row_sit_happy),
    ("stumble", 8.0, row_stumble),
    ("earthquake_react", 8.0, row_earthquake),
    ("blackout_react", 5.0, row_blackout),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle", 5.0, row_crouch_idle),
    ("crouch_pick_up", 7.0, row_crouch_pick_up),
    ("stand_up", 7.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_scold", 8.0, row_sit_scold),
    ("sit_eat_seeds", 6.0, row_sit_eat_seeds),
    ("sit_doze", 4.0, row_sit_doze),
    ("sit_offended", 5.0, row_sit_offended),
]
