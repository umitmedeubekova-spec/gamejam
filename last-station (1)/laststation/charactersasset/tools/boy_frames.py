"""All 20 animation rows of the schoolboy."""

import boy_parts as B
import boy_parts
from boy_palette import canvas, DARK_B

HEAD_X, HEAD_Y = 10, 5
TY, TH = 18, 11
LEGS_Y = 29
SPK = (0, 12)         # speaker resting on the left shoulder
SPK_HIGH = (0, 1)     # held overhead
SPK_FLOOR = (0, 26)   # set down on the floor
SPK_LAP = (3, 29)     # sitting, on the lap
SPK_LAP_SIZE = (11, 10)


def waves(c, x, y, sizes=(6, 9, 12), col="cyan", a0=-100, a1=100, step=9):
    """Three nested sound arcs opening to the right, stacked outward."""
    for i, size in enumerate(sizes):
        B.wave(c, x + i * 2, y, col=("cyan", "white", "cyan")[i % 3],
               size=3 if i == 2 else 2, flip=True)


def stand(c, head_dy=0, head_dx=0, eyes="smug", mouth="grin", sun="up",
          lift=(0, 0), spread=0, torso_dy=0, torso_dx=0, spk_pos=SPK,
          spk_size=(13, 15), eq="cyan", loud=False, eq_phase=1, rings=None,
          right="down", hair=0, sweat=False, legs=True, arms_up=False,
          notes=(), flutter=False, extra=None):
    tx = torso_dx
    B.torso_front(c, 10 + tx, TY + torso_dy, TH)
    if legs:
        B.legs_front(c, 10 + tx, LEGS_Y, 7, lift[0], lift[1], spread)
    if right == "down":
        B.arm_front(c, 22 + tx, TY + 1 + torso_dy, 6)
    elif right == "snap":
        B.arm_front(c, 22 + tx, TY + 1 + torso_dy, 4, hand=False)
        c.rect(23 + tx, TY + 5 + torso_dy, 25, TY + 6 + torso_dy, "skin")
        c.s(26 + tx, TY + 4 + torso_dy, "skin")
    elif right == "thumbs":
        B.arm_front(c, 22 + tx, TY + 1 + torso_dy, 4, hand=False)
        c.rect(23 + tx, TY + 5 + torso_dy, 24, TY + 6 + torso_dy, "skin")
        c.s(25 + tx, TY + 4 + torso_dy, "skin")
    elif right == "fist":
        c.rect(22 + tx, TY - 4 + torso_dy, 23, TY + 1 + torso_dy, "orange")
        c.s(22 + tx, TY - 4 + torso_dy, "orange_hi")
        c.rect(21 + tx, TY - 6 + torso_dy, 23, TY - 5 + torso_dy, "skin")
    elif right == "phone":
        c.rect(21 + tx, TY + 2 + torso_dy, 22, TY + 4 + torso_dy, "orange")
        c.rect(20 + tx, TY + 4 + torso_dy, 22, TY + 5 + torso_dy, "skin")
        c.rect(20 + tx, TY + 2 + torso_dy, 21, TY + 4 + torso_dy, "dark")
        c.s(20 + tx, TY + 3 + torso_dy, "cyan")
    if flutter:
        c.s(9 + tx, TY + TH - 2, "orange_sh")
        c.s(21 + tx, TY + TH - 3, "orange_hi")
        c.s(8 + tx, TY + TH - 4, "orange")
    if spk_pos:
        B.speaker(c, spk_pos[0], spk_pos[1], spk_size[0], spk_size[1],
                  eq=eq, loud=loud, eq_phase=eq_phase)
        if arms_up:
            c.rect(spk_pos[0] + 1, spk_pos[1] + spk_size[1] - 1, spk_pos[0] + 2,
                   spk_pos[1] + spk_size[1] + 1, "skin")
            c.rect(spk_pos[0] + spk_size[0] - 3, spk_pos[1] + spk_size[1] - 1,
                   spk_pos[0] + spk_size[0] - 2, spk_pos[1] + spk_size[1] + 1,
                   "skin")
            c.rect(22 + tx, TY - 4 + torso_dy, 23, TY + torso_dy, "orange")
    B.head_front(c, HEAD_X + head_dx, HEAD_Y + head_dy, eyes=eyes, mouth=mouth,
                 sun=sun, hair=hair, sweat=sweat)
    # hand resting on the speaker
    if right == "down" and spk_pos:
        c.rect(spk_pos[0] + spk_size[0] - 2, spk_pos[1] + 8,
               spk_pos[0] + spk_size[0] - 1, spk_pos[1] + 9, "skin")
    if rings:
        waves(c, *rings)
    for nx, ny in notes:
        B.note(c, nx, ny)
    if extra:
        extra(c)
    return c


def crouch_boy(c, head_dy=0, head_dx=0, eyes="smug", mouth="grin", sun="down",
               spk_pos=(0, 27), spk_size=(12, 12), eq="cyan", eq_phase=1,
               kick=0, wave=False, hide=False, hands="knee", notes=(),
               sweat=False, rings=None, loud=False):
    # squat: torso low, jeans folded, sneakers planted
    if hide and spk_pos:
        B.speaker(c, spk_pos[0], spk_pos[1], 15, 15, eq=eq, eq_phase=eq_phase)
    B.torso_front(c, 10, 29, 7)
    c.rect(9, 34, 22, 36, "jean")
    c.h(9, 22, 36, "jean_sh")
    c.v(15, 35, 36, "jean_sh")
    B.shoe_front(c, 8, 36)
    B.shoe_front(c, 17, 36)
    if kick:
        c.rect(21, 34, 26, 35, "jean")
        c.rect(21, 36, 27, 36, "jean_sh")
        B.shoe_side(c, 22, 36, kick - 1)
    if spk_pos and not hide:
        B.speaker(c, spk_pos[0], spk_pos[1], spk_size[0], spk_size[1], eq=eq,
                  eq_phase=eq_phase, loud=loud)
    if hands == "knee":
        c.rect(8, 30, 9, 33, "orange"); c.rect(7, 34, 8, 35, "skin")
        c.rect(22, 30, 23, 33, "orange"); c.rect(23, 34, 24, 35, "skin")
    elif hands == "speaker":
        c.rect(8, 30, 9, 33, "orange")
        c.rect(10, 35, 12, 36, "skin")
        c.rect(22, 30, 23, 33, "orange"); c.rect(23, 34, 24, 35, "skin")
    elif hands == "wave":
        c.rect(7, 30, 8, 33, "orange")
        c.rect(6, 27, 8, 29, "skin")
        c.rect(22, 30, 23, 33, "orange"); c.rect(23, 34, 24, 35, "skin")
    B.head_front(c, 9 + head_dx, 16 + head_dy, eyes=eyes, mouth=mouth, sun=sun,
                 sweat=sweat)
    if rings:
        waves(c, *rings)
    for nx, ny in notes:
        B.note(c, nx, ny)
    return c


def sit_boy(c, head_dy=0, head_dx=0, eyes="smug", mouth="grin", sun="up",
            spk_pos=SPK_LAP, spk_size=SPK_LAP_SIZE, eq="cyan", eq_phase=1,
            spread=0, arm="lap", rings=None, notes=(), phone=False,
            sweat=False, lean=0, drum=0, loud=False):
    B.torso_front(c, 10 + lean, 28, 6)
    c.rect(9 - spread, 34, 22 + spread, 35, "jean")
    c.h(9 - spread, 22 + spread, 35, "jean_sh")
    c.v(15, 34, 35, "jean_sh")
    B.shoe_front(c, 8 - spread, 36, drum)
    B.shoe_front(c, 17 + spread, 36, 0)
    if arm == "lap":
        B.arm_front(c, 8, 28, 3)
        B.arm_front(c, 22, 28, 3)
    elif arm == "seat":
        c.rect(8, 28, 9, 30, "orange")
        c.rect(6, 30, 8, 31, "skin")
        c.rect(21, 27, 27, 28, "orange")
        c.rect(26, 26, 28, 27, "skin")
        c.h(22, 25, 27, "orange_hi")
    elif arm == "phone":
        B.arm_front(c, 8, 28, 3)
        c.rect(19, 29, 20, 31, "orange")
        c.rect(19, 32, 21, 33, "skin")
        c.rect(20, 27, 22, 30, "dark")
        c.rect(21, 28, 21, 29, "cyan")
    elif arm == "hug":
        c.rect(8, 28, 9, 31, "orange")
        c.rect(9, 32, 11, 33, "skin")
        c.rect(21, 28, 22, 31, "orange")
        c.rect(19, 32, 21, 33, "skin")
    if spk_pos:
        B.speaker(c, spk_pos[0], spk_pos[1], spk_size[0], spk_size[1], eq=eq,
                  eq_phase=eq_phase, loud=loud)
    if phone:
        B.head_side(c, 11, 14 + head_dy, eyes="smug", mouth="smirk", sun=sun)
        c.s(23, 20, "cyan")
        c.s(24, 22, "cyan")
    else:
        B.head_front(c, 9 + head_dx, 13 + head_dy, eyes=eyes, mouth=mouth,
                     sun=sun, sweat=sweat)
    if rings:
        waves(c, *rings)
    for nx, ny in notes:
        B.note(c, nx, ny)
    return c


# --------------------------------------------------------------------------
# rows
# --------------------------------------------------------------------------
def row_idle_bob():
    out = []
    for i, dy in enumerate((0, -1, 0, 1)):
        out.append(stand(canvas(), head_dy=dy, torso_dy=dy, eyes="smug",
                         mouth="grin", eq_phase=1 + i,
                         eq=("cyan", "white", "green", "cyan")[i],
                         rings=(25, 14, (5,)) if i % 2 else None))
    return out


def row_walk_dance():
    out = []
    steps = [(1, 0, -1), (0, 0, 0), (0, 1, 1), (0, 0, 0), (1, 0, -1), (0, 1, 1)]
    for i, (lf, rf, sway) in enumerate(steps):
        c = stand(canvas(), head_dy=-1 if lf or rf else 0, head_dx=sway,
                  torso_dx=sway, torso_dy=-1 if lf or rf else 0,
                  lift=(lf, rf), eyes="smug", mouth="grin", right="snap",
                  eq_phase=i % 4, rings=(25, 15, (5,))
                  if i % 3 == 0 else None,
                  notes=((23, 8),) if i == 2 else ((24, 7),) if i == 4 else ())
        out.append(c)
    return out


def row_boombox_up():
    out = []
    heights = [9, 6, 3, 1]
    for i, hy in enumerate(heights):
        c = stand(canvas(), eyes="smug", mouth="grin", spk_pos=(0, hy),
                  arms_up=True, eq="red" if i > 1 else "cyan",
                  right="fist" if i > 2 else "down", eq_phase=i)
        c.s(13, hy + 2, "red")
        c.s(13, hy + 7, "red")
        c.s(12, hy + 12, "red")
        if i >= 2:
            c.s(1, hy - 2, "red")
            c.s(11, hy - 2, "red")
        out.append(c)
    return out


def row_volume_max():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, -1, 1, 0)[i]
        c = stand(canvas(), head_dx=dx, torso_dx=dx, eyes="happy",
                  mouth="open", spk_pos=(0 + dx, 1), arms_up=True, eq="red",
                  loud=True, eq_phase=i % 4, flutter=True,
                  rings=(23 + dx, 9, (5, 8, 11))
                  if i % 2 == 0 else (23 + dx, 10, (6, 9)),
                  notes=((24, 6), (26, 10)) if i >= 2 else ())
        c.s(28, 24, "white")
        c.s(30, 21, "cyan")
        out.append(c)
    return out


def row_dance():
    out = []
    # 0-1 shimmy, 2-3 kick, 4-5 heel spin, 6 freeze, 7 fist pump
    out.append(stand(canvas(), head_dy=-1, eyes="smug", mouth="grin",
                     lift=(1, 0), eq_phase=0))
    out.append(stand(canvas(), head_dx=1, torso_dx=1, eyes="smug",
                     mouth="grin", lift=(0, 1), eq_phase=2))
    c = stand(canvas(), head_dx=-1, torso_dx=-1, eyes="smug", mouth="open",
              lift=(2, 0), eq_phase=1)
    c.rect(5, 30, 9, 31, "jean")
    c.rect(5, 32, 9, 32, "jean_sh")
    out.append(c)
    out.append(stand(canvas(), head_dx=-2, torso_dx=-2, eyes="smug",
                     mouth="grin", lift=(2, 0), spread=1, eq_phase=3))
    out.append(stand(canvas(), head_dx=2, torso_dx=2, eyes="closed",
                     mouth="grin", lift=(0, 2), spread=1, eq_phase=0))
    # freeze
    c = stand(canvas(), head_dy=-1, eyes="smug", mouth="grin", right="fist",
              eq_phase=2, spread=0)
    c.s(28, 12, "white")
    c.s(30, 16, "cyan")
    out.append(c)
    # fist pump
    out.append(stand(canvas(), head_dy=-2, eyes="happy", mouth="open",
                     right="fist", eq="white", eq_phase=3,
                     notes=((24, 6),)))
    out.append(stand(canvas(), eyes="smug", mouth="grin", eq_phase=1))
    return out


def row_startled():
    out = []
    c = stand(canvas(), head_dy=-1, eyes="wide", mouth="open",
              spk_pos=(0, 11), right="down", sweat=True)
    B.sweat(c, 25, 9)
    out.append(c)
    # the speaker slips, hands scramble
    c = stand(canvas(), head_dy=-1, eyes="wide", mouth="open",
              spk_pos=(2, 15), spk_size=(12, 12), right="down", sweat=True)
    c.rect(13, 22, 14, 24, "skin")
    c.rect(3, 24, 5, 25, "skin")
    B.sweat(c, 25, 8)
    out.append(c)
    # caught, sheepish grin
    c = stand(canvas(), eyes="smug", mouth="smirk", spk_pos=(0, 10),
              right="down")
    B.sweat(c, 24, 10)
    out.append(c)
    return out


def row_smirk():
    out = []
    suns = ["up", "up", "down", "down"]
    for i, sun in enumerate(suns):
        c = stand(canvas(), head_dy=-1 if i % 2 else 0, head_dx=1,
                  eyes="smug", mouth="smirk", sun=sun,
                  right="thumbs" if i >= 2 else "down", eq_phase=i)
        if i == 3:
            c.s(14, 15, "white")
            c.s(18, 12, "white")
        out.append(c)
    return out


def row_earthquake():
    out = []
    for i in range(4):
        dx = (-1, 1, -1, 0)[i]
        c = canvas()
        # speaker hugged in front of the chest
        B.torso_front(c, 10 + dx, TY, TH)
        B.legs_front(c, 10 + dx, LEGS_Y, 7, (1 if dx > 0 else 0), 0)
        B.speaker(c, 4 + dx, 17, 13, 12, eq="cyan", eq_phase=i)
        c.rect(11 + dx, 26, 13 + dx, 28, "skin")
        c.rect(16 + dx, 26, 18 + dx, 28, "skin")
        B.head_front(c, 10 + dx, 5, eyes="wide", mouth="open", hair=1)
        c.s(23, 9, "white")
        out.append(c)
    return out


def row_blackout():
    out = []
    for i in range(4):
        c = stand(canvas(), head_dx=(-1, 1, 0, 0)[i],
                  eyes="wide" if i < 3 else "squint",
                  mouth="flat" if i < 3 else "smirk",
                  eq="cyan", eq_phase=i, spk_size=(13, 15))
        c = c.remap(DARK_B)
        # equalizer stays lit in the dark
        B.speaker_eq_only(c, 0, 9, 13, 15, "cyan", i, (4 if i < 3 else 1))
        out.append(c)
    return out


def row_crouch_down():
    out = []
    out.append(stand(canvas(), eyes="smug", mouth="grin"))
    # speaker set down on the floor, body sinking
    c = canvas()
    B.speaker(c, 0, 30, 12, 10, eq_phase=1)
    B.torso_front(c, 10, 25, 8)
    c.rect(9, 34, 22, 36, "jean")
    B.shoe_front(c, 8, 36)
    B.shoe_front(c, 17, 36)
    c.rect(8, 26, 9, 30, "orange"); c.rect(7, 31, 8, 32, "skin")
    c.rect(22, 26, 23, 30, "orange"); c.rect(23, 31, 24, 32, "skin")
    B.head_front(c, 9, 12, eyes="smug", mouth="grin", sun="down")
    out.append(c)
    out.append(crouch_boy(canvas(), spk_pos=(0, 28), spk_size=(12, 11),
                          eyes="smug", mouth="grin", hands="knee"))
    out.append(crouch_boy(canvas(), spk_pos=(0, 28), spk_size=(12, 11),
                          eyes="smug", mouth="smirk", hands="knee", sun="down"))
    return out


def row_crouch_idle():
    out = []
    for i in range(4):
        c = crouch_boy(canvas(), head_dy=(-1, 0, 1, 0)[i], sun="down",
                       eyes="smug", mouth="grin", hands="speaker",
                       eq_phase=i, spk_pos=(0, 28), spk_size=(12, 11),
                       rings=(25, 21, (5,)) if i % 2 else None)
        out.append(c)
    return out


def row_crouch_dance():
    out = []
    for i in range(6):
        kick = (2, 0, 3, 0, 2, 0)[i]
        c = crouch_boy(canvas(), head_dy=(-1, 0, -1, 0, -1, 0)[i],
                       head_dx=(1, 0, -1, 0, 1, 0)[i], sun="down",
                       eyes="smug", mouth="open", hands="wave" if i % 2 else "knee",
                       kick=kick, eq_phase=i,
                       notes=((24, 14),) if i in (1, 4) else ())
        out.append(c)
    return out


def row_crouch_hide():
    out = []
    for i in range(4):
        c = crouch_boy(canvas(), head_dy=(1, 2, 2, 3)[i], sun="down",
                       eyes="wide", mouth="flat", hide=True,
                       spk_pos=(0, 20), eq_phase=i)
        c.s(25, 20, "white")
        if i == 3:
            c.s(26, 22, "white")
        out.append(c)
    return out


def row_stand_up():
    out = []
    out.append(crouch_boy(canvas(), spk_pos=(0, 28), spk_size=(12, 11),
                          eyes="smug", mouth="grin", hands="knee"))
    c = canvas()
    B.speaker(c, 0, 27, 12, 12, eq_phase=2)
    B.torso_front(c, 10, 24, 9)
    c.rect(9, 33, 22, 35, "jean")
    B.shoe_front(c, 8, 36)
    B.shoe_front(c, 17, 36)
    c.rect(22, 22, 23, 27, "orange")
    c.rect(21, 20, 23, 21, "skin")
    B.head_front(c, 9, 10, eyes="happy", mouth="open")
    out.append(c)
    out.append(stand(canvas(), head_dy=-1, eyes="happy", mouth="open",
                     right="fist", eq_phase=3, spk_pos=(0, 9)))
    out.append(stand(canvas(), eyes="smug", mouth="grin", right="down"))
    return out


def row_sit_down():
    out = []
    out.append(stand(canvas(), eyes="smug", mouth="grin"))
    c = sit_boy(canvas(), spk_pos=(2, 26), spk_size=(12, 12), spread=1,
                eyes="wide", mouth="open", arm="lap")
    out.append(c)
    out.append(sit_boy(canvas(), spk_pos=SPK_LAP, spread=2, eyes="smug",
                       mouth="grin", arm="lap"))
    out.append(sit_boy(canvas(), spk_pos=SPK_LAP, spread=2, eyes="smug",
                       mouth="grin", arm="seat"))
    return out


def row_sit_front_idle():
    out = []
    for i in range(4):
        c = sit_boy(canvas(), head_dy=(1, 0, -1, 0)[i], spread=2, sun="up",
                    eyes="smug", mouth="grin", eq_phase=i,
                    arm="lap", spk_pos=SPK_LAP,
                    notes=((24, 12),) if i == 2 else ())
        out.append(c)
    return out


def row_sit_side_idle():
    out = []
    for i in range(4):
        c = canvas()
        B.torso_side(c, 9, 28, 6)
        c.rect(11, 34, 24, 35, "jean")
        c.h(11, 24, 35, "jean_sh")
        B.shoe_side(c, 22, 36, (1 if i % 2 else 0))
        B.shoe_side(c, 14, 36, 0)
        B.speaker(c, 1, 26, 11, 11, eq_phase=i)
        c.rect(17, 29, 18, 31, "orange")
        c.rect(17, 32, 19, 33, "skin")
        c.rect(18, 27, 20, 30, "dark")
        c.rect(19, 28, 19, 29, "cyan")
        B.head_side(c, 11, 14, eyes="smug", mouth="smirk", sun="up")
        c.s(25, 20, "cyan")
        out.append(c)
    return out


def row_sit_volume_max():
    out = []
    for i in range(6):
        dx = (-1, 1, 0, -1, 1, 0)[i]
        c = sit_boy(canvas(), head_dx=dx, head_dy=-1, eyes="happy",
                    mouth="open", spread=2, arm="lap",
                    spk_pos=(2 + dx, 11), spk_size=(13, 13), loud=True,
                    eq="red", eq_phase=i % 4,
                    rings=(23 + dx, 14, (5, 8, 11))
                    if i % 2 == 0 else (23 + dx, 15, (6, 9)),
                    drum=(1 if i % 2 else 0), notes=((25, 9),))
        c.rect(8, 12, 9, 16, "orange")
        c.rect(21, 12, 22, 16, "orange")
        c.rect(9, 10, 10, 11, "skin")
        c.rect(21, 10, 22, 11, "skin")
        out.append(c)
    return out


def row_sit_startled():
    out = []
    c = sit_boy(canvas(), head_dy=-1, eyes="wide", mouth="open", spread=2,
                spk_pos=(3, 28), spk_size=(12, 11), arm="hug")
    B.sweat(c, 24, 11)
    out.append(c)
    c = sit_boy(canvas(), eyes="wide", mouth="open", spread=2,
                spk_pos=SPK_LAP, arm="hug")
    B.sweat(c, 24, 12)
    B.sweat(c, 22, 20)
    out.append(c)
    c = sit_boy(canvas(), eyes="squint", mouth="smirk", spread=1,
                spk_pos=SPK_LAP, arm="hug")
    out.append(c)
    return out


def row_sit_smirk():
    out = []
    for i in range(4):
        c = sit_boy(canvas(), head_dy=-1, head_dx=1, eyes="smug",
                    mouth="smirk", sun="down" if i >= 2 else "up",
                    spread=2, arm="seat", lean=0, eq_phase=i)
        if i == 3:
            c.s(15, 16, "white")
            c.s(22, 12, "white")
        out.append(c)
    return out


ROWS = [
    ("idle_bob", 6.0, row_idle_bob),
    ("walk_dance", 9.0, row_walk_dance),
    ("boombox_up", 6.0, row_boombox_up),
    ("volume_max", 12.0, row_volume_max),
    ("dance", 10.0, row_dance),
    ("startled", 8.0, row_startled),
    ("smirk", 5.0, row_smirk),
    ("earthquake_react", 8.0, row_earthquake),
    ("blackout_react", 5.0, row_blackout),
    ("crouch_down", 8.0, row_crouch_down),
    ("crouch_idle", 5.0, row_crouch_idle),
    ("crouch_dance", 9.0, row_crouch_dance),
    ("crouch_hide", 6.0, row_crouch_hide),
    ("stand_up", 7.0, row_stand_up),
    ("sit_down", 7.0, row_sit_down),
    ("sit_front_idle", 5.0, row_sit_front_idle),
    ("sit_side_idle", 5.0, row_sit_side_idle),
    ("sit_volume_max", 10.0, row_sit_volume_max),
    ("sit_startled", 8.0, row_sit_startled),
    ("sit_smirk", 5.0, row_sit_smirk),
]
