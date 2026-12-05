"""The realistic cast: commuter, grandmother, schoolboy, toddler.

Every character is a `Rig` - heights, depth, head size, stride scale and
accessories - plus the clips they ship with.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import human_parts as H
import real_rig as R
from human_palette import PAL_BOY, PAL_COMMUTER, PAL_OLD, PAL_TOT, canvas_for

CELL = 64


def mirror(frames, palette):
    """Flip a row left-right about the cell centre."""
    out = []
    for cv in frames:
        m = canvas_for(palette)
        for (x, y), col in cv.d.items():
            m.d[(CELL - 1 - x, y)] = col
        out.append(m)
    return out


def arm_to(c, sx, sy, hx, hy, w=4):
    """Near arm posed to an explicit hand position (for the signature clips)."""
    ex = (sx + hx) // 2 + 1
    ey = (sy + hy) // 2
    H.limb(c, sx, sy, ex, ey, w, "hoodie_hi", "hoodie", "hoodie_hi")
    H.limb(c, ex, ey, hx, hy, w, "hoodie", "hoodie_sh", "hoodie_hi")
    c.rect(hx - 1, hy, hx, hy + 1, "skin")
    c.s(hx - 1, hy, "skin_hi")
    return c


def hand_bag(c, rig, ctx):
    """Shopping bag hanging from the near hand (skipped when a clip poses it)."""
    if ctx.get("no_bag"):
        return
    hx = rig.torso_x[1] - 3 + ctx.get("arm_sw", 0)
    hy = rig.shoulder_y + 3 + ctx["body_dy"] + rig.arm_len
    R.tote(c, hx + 1, hy + 1, w=4, h=4)


def shoulder_scarf(c, rig, ctx):
    """Slim wool scarf around the collar, one end down the chest."""
    bd = ctx["body_dy"]
    x0, x1 = rig.torso_x
    y = rig.shoulder_y + bd
    c.h(x0 + 1, x1 - 4, y - 2, "scarf")             # wrap at the collar
    c.h(x0 + 2, x1 - 5, y - 3, "scarf_hi")
    c.h(x0 + 1, x1 - 4, y - 1, "scarf_sh")
    c.s(x0 + 1, y - 3, "scarf_sh")
    c.v(x1 - 5, y, y + 3, "scarf")                   # hanging end
    c.s(x1 - 6, y, "scarf_hi")
    c.s(x1 - 5, y + 4, "scarf_sh")
    c.s(x1 - 6, y + 3, "scarf_sh")
    return c


def shawl(c, rig, ctx):
    """Fringed shawl over the shoulders - the grandmother's silhouette."""
    bd = ctx["body_dy"]
    x0, x1 = rig.torso_x
    y = rig.shoulder_y + bd
    c.h(x0, x1 - 1, y, "shawl")                     # over the shoulders
    c.h(x0 + 1, x1 - 2, y + 1, "shawl")
    c.h(x0 + 1, x1 - 3, y + 2, "shawl")
    c.h(x0 + 2, x1 - 4, y + 3, "shawl")             # tapering drape
    c.h(x0 + 3, x1 - 5, y + 4, "shawl")
    c.h(x0 + 1, x1 - 2, y, "shawl_hi")
    c.v(x0, y, y + 2, "shawl_hi")                    # lit edge
    c.s(x1 - 1, y + 1, "shawl_sh")
    c.s(x0 + 2, y - 1, "shawl_sh")                   # collar edge
    c.h(x0 + 3, x1 - 5, y + 4, "shawl_hi")           # hem, lit
    return c


def mitten(c, rig, ctx):
    """Mitten pulled over the near hand, thumb toward the front."""
    hx = rig.torso_x[1] - 3 + ctx.get("arm_sw", 0)
    hy = rig.shoulder_y + 3 + ctx["body_dy"] + rig.arm_len
    c.rect(hx - 1, hy - 1, hx + 1, hy + 1, "hat")
    c.h(hx - 1, hx + 1, hy - 1, "hat_hi")
    c.s(hx + 2, hy, "hat")                            # thumb
    c.s(hx + 2, hy + 1, "hat_sh")
    c.s(hx - 1, hy + 1, "hat_sh")
    return c


def pack_strap(c, rig, ctx):
    """Single strap across the chest so the pack reads as worn."""
    x0, y0 = rig.torso_x[1] - 5, rig.shoulder_y + 1 + ctx["body_dy"]
    x1, y1 = rig.torso_x[1] - 9, rig.hip_y - 5 + ctx["body_dy"]
    for i in range(y1 - y0):
        t = i / max(1, y1 - y0 - 1)
        c.s(round(x0 + (x1 - x0) * t), y0 + i, "bag_sh")


# --------------------------------------------------------------------------
# Rigs
# --------------------------------------------------------------------------
COMMUTER = R.Rig(
    PAL_COMMUTER,
    shoulder_y=17, hip_y=35, ankle_y=61,
    head_x=28, head_y=7, head_w=6, head_h=6,
    torso_x=(25, 38), long_coat=True, buttons=True,
    thigh_w=5, shin_w=4, arm_w=4, arm_len=14, shoe_w=8,
    hat="flat_cap", stride=1.0, bob=1.0,
    accessories={"front": [shoulder_scarf]},
)

GRANDMOTHER = R.Rig(
    PAL_OLD,
    shoulder_y=22, hip_y=39, ankle_y=61,
    head_x=28, head_y=13, head_w=6, head_h=6,
    torso_x=(26, 37), long_coat=True, neck_w=2,
    thigh_w=4, shin_w=3, arm_w=4, arm_len=10, shoe_w=6,
    stride=0.62, lift=0.8, bob=0.8, arm_scale=0.6,
    hat="headscarf", glasses=False,
    accessories={"shoulder": [shawl], "front": [hand_bag]},
)

SCHOOLBOY = R.Rig(
    PAL_BOY,
    shoulder_y=21, hip_y=38, ankle_y=61,
    head_x=28, head_y=11, head_w=7, head_h=6,
    torso_x=(26, 37), thigh_w=5, shin_w=4, arm_w=4, arm_len=12, shoe_w=8,
    sneaker=True,
    stride=0.82, lift=0.9, bob=1.0, arm_scale=0.8,
    hat="cap",
    accessories={"back": [lambda c, r, x: R.pack(c, 22, 20 + x["body_dy"],
                                                 20 + x["body_dy"],
                                                 31 + x["body_dy"])],
                 "front": [pack_strap]},
)

TODDLER = R.Rig(
    PAL_TOT,
    shoulder_y=33, hip_y=47, ankle_y=61,
    head_x=26, head_y=24, head_w=8, head_h=8, neck_len=1,
    torso_x=(27, 38), thigh_w=5, shin_w=4, arm_w=4, arm_len=8, shoe_w=6,
    stride=0.5, lift=0.55, bob=0.7, arm_scale=0.4,
    hat="ushanka", collar=False, eye_style="wide",
    accessories={"front": [mitten]},
)


# --------------------------------------------------------------------------
# Signature clips
# --------------------------------------------------------------------------
def commuter_read_paper(rig=COMMUTER):
    """Holds a folded paper at chest height and turns a page."""
    out = []
    for i in range(6):
        bd = (0, 0, 1, 1, 0, 0)[i]
        c = rig.figure(rig.canvas(),
                       (rig.hip_x + 2, 61, 1), (rig.hip_x - 2, 61, 2),
                       body_dy=bd, eyes="down" if i != 3 else "wide",
                       draw_arm=False)
        y = 19 + bd
        arm_to(c, 36, 22 + bd, 38, y + 6)
        arm_to(c, 34, 22 + bd, 33, y + 6)
        R.newspaper(c, 33, y, turn=1 if i in (2, 3) else 0)
        out.append(c)
    return out


def grandmother_shove(rig=GRANDMOTHER):
    """Winds up and swings the shopping bag - her comedic shove."""
    out = []
    pose = [(-4, 34, 30), (-1, 40, 33), (5, 44, 28), (2, 38, 33)]
    for i, (sw, hx, hy) in enumerate(pose):
        c = rig.figure(rig.canvas(),
                       (rig.hip_x + 2, 61, 1), (rig.hip_x - 2, 61, 2),
                       body_dy=(0, 1, 1, 0)[i],
                       eyes="wide" if i in (1, 2) else "tired",
                       mouth="open" if i == 2 else "flat",
                       draw_arm=False, ctx={"no_bag": 1})
        sx, sy = rig.torso_x[1] - 3, rig.shoulder_y + 3
        arm_to(c, sx, sy, hx, hy, w=4)
        R.tote(c, hx, hy + 1, w=5, h=5)
        if i == 2:
            c.h(hx + 4, hx + 6, hy - 1, "white")      # swing streak
            c.h(hx + 5, hx + 7, hy + 1, "white")
        out.append(c)
    return out


def schoolboy_shout(rig=SCHOOLBOY):
    """Leans in and shouts - mouth open, one arm thrown out."""
    out = []
    for i in range(6):
        lean = (0, 1, 1, 1, 1, 0)[i]
        c = rig.figure(rig.canvas(),
                       (rig.hip_x + 2, 61, 1), (rig.hip_x - 2, 61, 2),
                       body_dy=0, head_dy=lean,
                       eyes="wide" if i > 0 else "tired",
                       mouth="open" if i > 0 else "flat",
                       draw_arm=False)
        sx, sy = rig.torso_x[1] - 3, rig.shoulder_y + 3
        if i > 0:
            arm_to(c, sx, sy, 42, 30, w=4)
        else:
            arm_to(c, sx, sy, 34, sy + 12, w=4)
        if i in (2, 3, 4):
            for k in range(3):                        # sound arcs
                x = 43 + k
                c.s(x, 12 + k * 2, "white")
                c.s(x, 17 - k * 2, "white")
        out.append(c)
    return out


def toddler_cry(rig=TODDLER):
    """Bawls: shoulders shake, mitts up, tears running."""
    out = []
    for i in range(6):
        sh = (0, 1, 0, 1, 0, 0)[i]
        c = rig.figure(rig.canvas(),
                       (rig.hip_x + 1, 61, 1), (rig.hip_x - 1, 61, 2),
                       body_dy=sh, eyes="closed", mouth="open",
                       draw_arm=False)
        sx, sy = rig.torso_x[1] - 2, rig.shoulder_y + 2
        arm_to(c, sx, sy, 39, 29 + sh, w=4)          # mitts up by the cheeks
        # tear streaks under the eye, alternating sides
        if i % 2 == 0:
            c.s(33, 28, "cyan")
            c.s(33, 29, "cyan")
        else:
            c.s(34, 28, "cyan")
        out.append(c)
    return out


def hand_bag(c, rig, ctx):
    """Shopping bag hanging from the near hand (skipped when a clip poses it)."""
    if ctx.get("no_bag"):
        return
    hx = rig.torso_x[1] - 3 + ctx.get("arm_sw", 0)
    hy = rig.shoulder_y + 3 + ctx["body_dy"] + rig.arm_len
    R.tote(c, hx, hy + 1, w=5, h=5)


def rows_for(rig, signature):
    """The four clips every character ships: idle, walk both ways, signature."""
    return [
        ("idle", 6.0, rig.idle),
        ("walk_side", 8.0, rig.walk),
        ("walk_side_left", 8.0, lambda: mirror(rig.walk(), rig.palette)),
        (signature[0], 6.0, signature[1]),
    ]


CAST = {
    "commuter": (COMMUTER, rows_for(COMMUTER, ("read_paper", commuter_read_paper))),
    "grandmother": (GRANDMOTHER, rows_for(GRANDMOTHER, ("shove", grandmother_shove))),
    "schoolboy": (SCHOOLBOY, rows_for(SCHOOLBOY, ("shout", schoolboy_shout))),
    "toddler": (TODDLER, rows_for(TODDLER, ("cry", toddler_cry))),
}

ROWS = {name: rows for name, (_, rows) in CAST.items()}
PALETTES = {name: rig.palette for name, (rig, _) in CAST.items()}
