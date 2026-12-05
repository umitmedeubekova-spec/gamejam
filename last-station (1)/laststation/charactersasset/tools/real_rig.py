"""Parameterised side-view rig: one renderer, many characters.

All metrics are data (shoulder/hip/ankle heights, torso depth, head size,
stride scale), so the realistic cast stays consistent while the grandmother,
kids and commuter keep their own proportions.
"""

import human_parts as H
from human_palette import canvas_for

# One 8-frame cycle, built from a single foot's trajectory (the other leg is
# the same table shifted half a cycle), so no foot ever jumps a pose.
#           f0  f1  f2  f3  f4  f5  f6  f7
STRIDE = [   7,  4,  1, -3, -7, -3,  2,  7]
LIFT = [     0,  0,  0,  0,  0, -4, -6, -5]
KNEE = [     1,  2,  2,  1,  2,  6,  5,  3]
BOB = [      0,  2,  1, -1,  0,  2,  1, -1]
HIPSH = [    1,  2,  1,  1,  0, -1, -1,  0]
ARM = [     -6, -3, -1,  2,  6,  2, -2, -6]


def head(c, x, y, w=6, h=6, eyes="tired", mouth="flat", glasses=False):
    """Profile head facing right; (x, y) = face top-left. w/h in px."""
    dx = w - 6
    dy = h - 6
    c.rect(x + 1, y, x + w, y + h - 1, "skin")      # face
    c.h(x + 2, x + w, y + h, "skin")                # jaw
    c.s(x + w + 1, y + 2 + dy, "skin")              # nose
    c.s(x + w + 1, y + 3 + dy, "skin")
    c.s(x + w + 1, y + 4 + dy, "skin_sh")           # nostril
    c.s(x + w + 1, y + 5 + dy, "skin_sh")
    c.v(x + 1, y + 2, y + h - 1, "skin_hi")         # lit jaw edge
    c.s(x + 2, y + 4, "skin_sh")                    # cheek hollow
    c.s(x + 2, y + h, "skin_sh")                    # under the chin
    c.s(x + 5 + dx, y + h, "skin_sh")
    # ear in front of the hair
    c.s(x + 1, y + 3, "skin_sh")
    c.s(x + 2, y + 3, "skin_dk")
    c.s(x + 1, y + 4, "skin_sh")
    # eye
    c.s(x + w - 2, y + 4, "skin_hi")                # cheekbone
    c.s(x + w - 3, y + 5, "skin_sh")                # smile crease
    if eyes == "tired":
        c.s(x + 3 + dx, y + 3, "eye")
        c.s(x + 3 + dx, y + 2, "hair_sh")           # heavy lid
        c.s(x + 2 + dx, y + 4, "skin_sh")           # under-eye bag
    elif eyes == "closed":
        c.h(x + 2 + dx, x + 3 + dx, y + 3, "eye")
        c.s(x + 2 + dx, y + 2, "hair_sh")
    elif eyes == "down":
        c.h(x + 3 + dx, x + 4 + dx, y + 4, "eye")
    elif eyes == "wide":
        c.s(x + 3 + dx, y + 3, "white")
        c.s(x + 4 + dx, y + 3, "eye")
        c.s(x + 3 + dx, y + 2, "hair_sh")
    # mouth
    if mouth == "flat":
        c.h(x + 4 + dx, x + 5 + dx, y + h - 1, "mouth")
    elif mouth == "open":
        c.rect(x + 4 + dx, y + h - 2, x + 5 + dx, y + h - 1, "mouth")
    elif mouth == "smirk":
        c.s(x + 4 + dx, y + h - 1, "mouth")
        c.s(x + 5 + dx, y + h - 2, "mouth")
    if glasses:
        # thin wire lens around the eye, not a bar over the whole face
        c.h(x + 2 + dx, x + 5 + dx, y + 2, "glasses")
        c.h(x + 2 + dx, x + 5 + dx, y + 4, "glasses")
        c.s(x + 2 + dx, y + 3, "glasses")
        c.s(x + 5 + dx, y + 3, "glasses")
        c.s(x + 1 + dx, y + 2, "glasses")           # bridge
        c.h(x, x + 1, y + 2, "glasses")             # temple arm
    # hair: crown, back of the skull, one-row fringe
    c.h(x + 1, x + w, y - 3, "hair")
    c.h(x, x + w + 1, y - 2, "hair")
    c.h(x + 1, x + w, y - 1, "hair")
    c.h(x, x + w + 1, y, "hair")
    c.h(x + 2, x + w - 1, y, "hair")
    c.rect(x - 2, y, x, y + 3, "hair")
    c.s(x - 1, y + 4, "hair_sh")
    c.s(x + 1, y - 2, "hair_hi")
    c.s(x + 2, y + 1, "hair_sh")
    return c


def neck(c, x, y, w=3, h=3):
    if h <= 0:
        return c
    c.rect(x, y, x + w - 1, y + h - 1, "skin")
    c.v(x, y, y + h - 1, "skin_sh")
    c.v(x + w - 1, y, y + h - 1, "skin_dk")
    return c


def torso(c, x0, x1, top, bottom, long_coat=False, collar=True, buttons=False):
    """Hoodie/coat: sloped shoulders, deepest at the chest, taper at the waist."""
    h = bottom - top + 1
    segs = [1, 2, 5, 3, 2, 2]
    total = sum(segs)
    cut, acc = [0], 0
    for s in segs:
        acc += s
        cut.append(max(1, round(h * acc / total)))
    r_trap, r_cap, r_chest, r_ribs, r_waist = (top + cut[0], top + cut[1],
                                               top + cut[2], top + cut[3],
                                               top + cut[4])
    c.h(x0 + 3, x1 - 3, r_trap, "hoodie_hi")                 # trapezius
    c.rect(x0 + 2, r_trap, x1 - 2, r_cap - 1, "hoodie")      # shoulder cap
    c.rect(x0, r_cap, x1, min(r_chest - 1, bottom), "hoodie")  # chest
    if r_chest <= bottom:
        c.rect(x0, r_chest, x1 - 1, min(r_ribs - 1, bottom), "hoodie")
    if r_ribs <= bottom:
        if long_coat:
            c.rect(x0 + 1, r_ribs, x1 - 1, bottom, "hoodie")
        else:
            c.rect(x0 + 1, r_ribs, x1 - 2, bottom - 1, "hoodie")
            c.rect(x0 + 2, bottom, x1 - 3, bottom, "hoodie_dk")
    # form shading
    c.v(x0, r_cap + 1, min(r_ribs - 1, bottom), "hoodie_sh")
    c.v(x1, r_cap, min(r_chest - 1, bottom), "hoodie_hi")
    c.h(x0 + 3, x1 - 4, r_trap, "hoodie_hi")
    c.s(x1 - 1, r_chest, "hoodie_sh")
    c.h(x0 + 3, x1 - 4, min(r_ribs, bottom), "hoodie_sh")    # pocket / belt line
    c.s(x0 + 4, r_cap + 1, "metal")                          # zip pull
    c.h(x0 + 2, x1 - 2, r_cap - 1, "hoodie_hi")
    if long_coat:
        c.h(x0 + 1, x1 - 1, bottom, "hoodie_dk")
        c.v(x0 + 3, r_ribs + 1, bottom, "hoodie_sh")         # coat vent
    if collar:
        c.h(x0 + 2, x1 - 2, top - 1, "hoodie_sh")            # collar roll
        c.h(x0 + 3, x1 - 3, top - 2, "hoodie_dk")
        c.s(x0 + 2, top - 1, "hoodie_dk")
        c.s(x1 - 2, top - 1, "hoodie_hi")
    if buttons:
        x = x1 - 3
        for y in range(r_chest + 1, bottom, 3):              # button placket
            c.s(x, y, "metal")
        c.v(x1 - 1, r_cap, bottom - 1, "hoodie_sh")          # coat opening
    return c


def pelvis(c, x0, x1, y):
    c.rect(x0, y, x1, y + 2, "jeans")
    c.v(x0, y, y + 2, "jeans_sh")
    c.h(x0 + 1, x1 - 1, y + 2, "jeans_sh")
    return c


def leg(c, hx, hy, ax, ay, back=False, bend=2, thigh_w=5, shin_w=4):
    knee_x = (hx + ax) // 2 + bend
    knee_y = (hy + ay) // 2
    col = "jeans_sh" if back else "jeans"
    hi = "jeans" if back else "jeans_hi"
    # `limb` treats x as the left edge, so offset by half the width to keep
    # each segment centred on the hip, knee and ankle.
    H.limb(c, hx - thigh_w // 2, hy, knee_x - thigh_w // 2, knee_y,
           thigh_w, col, "jeans_sh", hi)
    H.limb(c, knee_x - shin_w // 2, knee_y, ax - shin_w // 2, ay,
           shin_w, col, "jeans_sh", hi)
    c.s(knee_x, knee_y, "jeans_sh")
    if not back:
        # one-row trouser crease down the front of the shin so the leg reads
        c.v(ax - shin_w // 2 + 1, knee_y + 2, ay - 2, "jeans_hi")
    return c


def shoe(c, ax, ay, heel_up=0, w=8, back=False, sneaker=False):
    """Boot or sneaker at the ankle, toe to the right."""
    top = ay - 1 - heel_up
    upper = "shoe_sh" if back else "shoe"
    stripe = "shoe_sh" if back or not sneaker else "white"
    c.rect(ax - 2, top, ax - 2 + w, top + 2, upper)
    c.h(ax - 2, ax - 2 + w, top, "shoe_sh")
    c.h(ax - 1, ax + 2, top + 1, stripe)
    c.h(ax - 2, ax - 1 + w, top + 3, "sole")
    c.s(ax - 1 + w, top + 3, "sole")
    c.s(ax - 1 + w, top + 1, "shoe_sh")
    c.s(ax - 2, top + 1, "shoe_sh")
    return c


def arm(c, sx, sy, swing=0, w=4, length=15):
    ex, ey = sx + swing // 2, sy + length // 2
    hx, hy = sx + swing, sy + length
    H.limb(c, sx, sy - 1, ex, ey, w, "hoodie_hi", "hoodie", "hoodie_hi")
    H.limb(c, ex, ey, hx, hy, w, "hoodie", "hoodie_sh", "hoodie_hi")
    c.v(sx - 1, sy - 1, ey, "hoodie_dk")
    c.s(ex + 1, ey, "hoodie_sh")
    c.rect(hx - 1, hy, hx, hy + 1, "skin")
    c.s(hx - 1, hy, "skin_hi")
    return c


# --------------------------------------------------------------------------
# Accessories. Each takes explicit pixel coordinates so the same hat works on
# every head size.
# --------------------------------------------------------------------------
def flat_cap(c, x, y, w, h=6):
    """Wool flat cap: rounded crown, band, brim jutting over the brow."""
    c.h(x + 1, x + w, y - 4, "hat")               # rounded crown
    c.h(x - 1, x + w + 1, y - 3, "hat")
    c.h(x - 1, x + w + 2, y - 2, "hat_sh")        # low brim
    c.h(x + 1, x + w - 1, y - 4, "hat_hi")
    c.s(x - 1, y - 3, "hat_hi")
    c.s(x - 1, y - 2, "hat_sh")
    c.s(x + w + 2, y - 2, "hat_sh")
    return c


def cap(c, x, y, w, h=6):
    """Baseball cap: dome plus a peak."""
    c.h(x, x + w, y - 4, "hat")
    c.rect(x, y - 3, x + w - 1, y - 2, "hat")
    c.h(x, x + w, y - 3, "hat_hi")
    c.h(x + 1, x + w + 3, y - 1, "hat_sh")        # peak
    c.s(x + w + 3, y - 1, "hat_sh")
    c.s(x + 1, y - 4, "hat_hi")
    return c


def headscarf(c, x, y, w, h=6):
    """Headscarf wrapped over the crown, tied under the chin, tail behind."""
    c.h(x + 1, x + w - 2, y - 5, "scarf")          # crown wrap
    c.h(x - 1, x + w, y - 4, "scarf")
    c.h(x - 1, x + w, y - 3, "scarf")
    c.h(x - 1, x + w, y - 2, "scarf")
    c.h(x - 1, x + w - 1, y - 1, "scarf")          # band above the brow
    c.h(x + 1, x + w - 3, y - 5, "scarf_hi")
    c.h(x, x + w - 4, y - 4, "scarf_hi")
    c.h(x + 1, x + w - 3, y - 2, "scarf_hi")
    c.h(x - 1, x + w - 1, y - 1, "scarf_sh")
    c.rect(x - 2, y, x - 1, y + 4, "scarf")        # wraps the back of the head
    c.v(x - 2, y, y + 4, "scarf_sh")
    c.s(x - 1, y + 5, "scarf_sh")
    c.rect(x - 3, y + 3, x - 2, y + 8, "scarf")    # tail down the back
    c.v(x - 3, y + 3, y + 8, "scarf_sh")
    c.s(x - 1, y + h + 1, "scarf")                 # knot under the chin
    c.s(x, y + h + 1, "scarf_sh")
    return c


def ushanka(c, x, y, w, h=6):
    """Padded fur hat: low crown, thick fur band, ear flaps."""
    c.h(x + 1, x + w - 2, y - 5, "hat")           # domed crown
    c.h(x - 1, x + w, y - 4, "hat")
    c.h(x - 1, x + w, y - 3, "hat")
    c.h(x + 1, x + w - 3, y - 5, "hat_hi")
    c.s(x, y - 4, "hat_hi")
    c.h(x - 2, x + w + 1, y - 2, "hat_sh")        # fur band
    c.h(x - 2, x + w + 1, y - 1, "hat_sh")
    c.s(x + w, y - 2, "hat_hi")
    c.s(x + w, y - 1, "hat_hi")
    c.rect(x - 2, y, x - 1, y + 4, "hat")         # ear flap behind the cheek
    c.v(x - 2, y, y + 4, "hat_sh")
    c.s(x - 1, y + 5, "hat_sh")
    c.rect(x + w, y, x + w, y + 3, "hat")         # flap tucked under the jaw
    c.s(x + w, y + 3, "hat_sh")
    return c


def pack(c, x, y, top, bottom):
    """Backpack on the back (left side of a right-facing figure)."""
    c.rect(x, top, x + 3, bottom, "bag")
    c.v(x, top, bottom, "bag_sh")
    c.h(x, x + 3, top, "bag_hi")
    c.h(x, x + 2, bottom, "bag_sh")
    c.s(x + 1, top + (bottom - top) // 2, "bag_sh")
    c.h(x + 3, x + 5, top, "bag_sh")              # strap over the shoulder
    c.v(x + 5, top, top + 2, "bag_sh")
    return c


def tote(c, hx, hy, w=5, h=6):
    """Shopping bag hanging from a hand at (hx, hy)."""
    c.h(hx - 1, hx + 1, hy + 1, "bag_sh")         # handles
    c.v(hx - 1, hy + 1, hy + 2, "bag_sh")
    c.v(hx + 1, hy + 1, hy + 2, "bag_sh")
    c.rect(hx - 2, hy + 2, hx - 2 + w, hy + 2 + h, "bag")
    c.v(hx - 2, hy + 2, hy + 2 + h, "bag_hi")
    c.h(hx - 2, hx - 2 + w, hy + 2, "bag_hi")
    c.h(hx - 1, hx + 1, hy + 3 + h, "bag_sh")
    return c


def newspaper(c, x, y, turn=0):
    """Folded paper held at chest height, with a page fold."""
    c.rect(x, y, x + 8, y + 6, "paper")
    c.h(x, x + 8, y, "paper_sh")
    c.v(x + 4, y, y + 6, "paper_sh")              # centre fold
    c.h(x + 1, x + 3, y + 2, "paper_sh")
    c.h(x + 5, x + 7, y + 2, "paper_sh")
    c.h(x + 1, x + 3, y + 4, "paper_sh")
    c.h(x + 5, x + 7, y + 4, "paper_sh")
    if turn:
        c.h(x + 5, x + 7, y + 1, "white")         # page being turned
        c.s(x + 8, y + 1, "white")
    c.h(x, x + 8, y + 6, "paper_sh")
    return c


class Rig:
    """One character: metrics + palette + accessories."""

    def __init__(self, palette, shoulder_y, hip_y, ankle_y, head_x, head_y,
                 head_w=6, head_h=6, hip_x=32, torso_x=(25, 38),
                 long_coat=False, neck_x=None, neck_w=3, neck_len=3,
                 thigh_w=5, shin_w=4,
                 arm_w=4, arm_len=15, shoe_w=8, stride=1.0, lift=1.0,
                 bob=1.0, arm_scale=1.0, glasses=False, collar=True,
                 buttons=False, eye_style="tired", sneaker=False,
                 hat=None, accessories=None):
        self.palette = palette
        self.shoulder_y = shoulder_y
        self.hip_y = hip_y
        self.ankle_y = ankle_y
        self.head_x, self.head_y = head_x, head_y
        self.head_w, self.head_h = head_w, head_h
        self.hip_x = hip_x
        self.torso_x = torso_x
        self.long_coat = long_coat
        self.neck_x = head_x + 1 if neck_x is None else neck_x
        self.neck_w = neck_w
        self.neck_len = neck_len
        self.thigh_w, self.shin_w = thigh_w, shin_w
        self.arm_w, self.arm_len = arm_w, arm_len
        self.shoe_w = shoe_w
        self.stride, self.lift = stride, lift
        self.bob, self.arm_scale = bob, arm_scale
        self.glasses = glasses
        self.collar = collar
        self.buttons = buttons
        self.eye_style = eye_style
        self.sneaker = sneaker
        self.hat = hat
        self.accessories = accessories or {}

    # -- one frame ---------------------------------------------------------
    def figure(self, c, near, far, body_dy=0, hip_dx=0, arm_sw=0,
               head_dy=None, eyes="tired", mouth="flat", draw_arm=True,
               ctx=None):
        if head_dy is None:
            head_dy = -(body_dy // 2)
        hy = self.hip_y + body_dy
        sy = self.shoulder_y + body_dy
        tx0, tx1 = self.torso_x
        ctx = dict(ctx or {})
        ctx.update(body_dy=body_dy, hip_dx=hip_dx, arm_sw=arm_sw)

        for fn in self.accessories.get("back", ()):
            fn(c, self, ctx)
        leg(c, self.hip_x - 1 + hip_dx, hy, far[0], far[1], back=True,
            bend=far[2], thigh_w=self.thigh_w, shin_w=self.shin_w)
        shoe(c, far[0], far[1], heel_up=ctx.get("heel", 0), w=self.shoe_w,
             back=True, sneaker=self.sneaker)
        pelvis(c, tx0 + 2, tx1 - 2, self.hip_y - 2 + body_dy)
        neck(c, self.neck_x, self.neck_y + body_dy, self.neck_w,
             self.neck_len)
        torso(c, tx0, tx1, sy, self.hip_y - 3 + body_dy,
              long_coat=self.long_coat, collar=self.collar,
              buttons=self.buttons)
        for fn in self.accessories.get("shoulder", ()):
            fn(c, self, ctx)
        leg(c, self.hip_x + 1 + hip_dx, hy, near[0], near[1], back=False,
            bend=near[2], thigh_w=self.thigh_w, shin_w=self.shin_w)
        shoe(c, near[0], near[1], w=self.shoe_w, sneaker=self.sneaker)
        if draw_arm:
            arm(c, tx1 - 3, sy + 3, swing=arm_sw, w=self.arm_w,
                length=self.arm_len)
        head(c, self.head_x, self.head_y + body_dy + head_dy,
             self.head_w, self.head_h, eyes=eyes, mouth=mouth,
             glasses=self.glasses)
        if self.hat and self.hat in ("flat_cap", "cap", "headscarf", "ushanka"):
            globals()[self.hat](c, self.head_x,
                                self.head_y + body_dy + head_dy,
                                self.head_w, self.head_h)
        for fn in self.accessories.get("head", ()):
            fn(c, self, ctx)
        for fn in self.accessories.get("front", ()):
            fn(c, self, ctx)
        return c

    @property
    def neck_y(self):
        return self.head_y + self.head_h + 1

    def canvas(self):
        return canvas_for(self.palette)

    ## -- cycles ------------------------------------------------------------
    def walk(self):
        out = []
        for i in range(8):
            k = (i + 4) % 8
            near = (self.hip_x + round(STRIDE[i] * self.stride),
                    self.ankle_y + round(LIFT[i] * self.lift), KNEE[i])
            far = (self.hip_x + round(STRIDE[k] * self.stride),
                   self.ankle_y + round(LIFT[k] * self.lift), KNEE[k])
            out.append(self.figure(
                self.canvas(), near, far,
                body_dy=round(BOB[i] * self.bob),
                hip_dx=HIPSH[i],
                arm_sw=round(ARM[i] * self.arm_scale),
                ctx={"heel": 1 if LIFT[k] < 0 else 0}))
        return out

    def idle(self, blink=5):
        out = []
        for i in range(8):
            rise = (0, 1, 1, 1, 0, 0, 0, 0)[i]
            out.append(self.figure(
                self.canvas(),
                (self.hip_x + 3, self.ankle_y, 1),
                (self.hip_x - 3, self.ankle_y, 3),
                body_dy=-1 if rise else 0,
                arm_sw=(0, 0, 1, 1, 1, 1, 0, 0)[i] * self.arm_scale,
                eyes="closed" if i == blink else self.eye_style))
        return out
