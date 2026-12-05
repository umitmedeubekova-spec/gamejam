"""Realistic side-view walk cycle + breathing idle for the 64 x 64 student.

Keyframe order follows a real walk: contact -> down -> passing -> up, with
knee bend, hip rise/fall, heel lift and the near arm swinging against the
leading leg. Frames 4-7 mirror frames 0-3 with the legs swapped.
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import human_parts as H
import sheet_export as X
from human_palette import PAL_H, canvas

CELL = 64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def side_figure(c, front, back, body_dy=0, hip_dx=0, arm=0, head_dy=None,
                eyes="tired", mouth="flat", pack=True, heel=0, draw_arm=True):
    """front/back = (ankle_x, ankle_y, knee_bend)."""
    if head_dy is None:
        head_dy = -(body_dy // 2)          # head lags the hips by half a px
    hx, hy = 32 + hip_dx, 35 + body_dy
    fx, fy, fb = front
    bx, by, bb = back

    H.leg_side(c, hx - 1, hy, bx, by, back=True, bend=bb)
    H.shoe_side(c, bx, by, heel_up=heel)
    H.pelvis(c, y=H.SIDE_SHOULDER_Y + 15 + body_dy)   # hips, under the hem
    H.torso_side(c, y=H.SIDE_SHOULDER_Y + body_dy)
    if pack:
        c.rect(22, 19 + body_dy, 25, 29 + body_dy, "bag")       # body
        c.v(22, 19 + body_dy, 29 + body_dy, "bag_sh")
        c.h(22, 25, 19 + body_dy, "bag_hi")
        c.h(22, 24, 29 + body_dy, "bag_sh")
        c.s(23, 24 + body_dy, "bag_sh")                         # pocket bulge
        c.s(24, 25 + body_dy, "bag_sh")
        c.h(25, 27, 19 + body_dy, "bag_sh")                     # strap
        c.v(27, 19 + body_dy, 21 + body_dy, "bag_sh")
    H.leg_side(c, hx + 1, hy, fx, fy, back=False, bend=fb)
    H.shoe_side(c, fx, fy)
    if draw_arm:
        H.arm_side(c, 34, H.SIDE_SHOULDER_Y + 3 + body_dy, swing=arm)
    H.neck_side(c, 30, 14 + body_dy)
    H.head_side(c, H.SIDE_HEAD_X, H.SIDE_HEAD_Y + body_dy + head_dy,
                eyes=eyes, mouth=mouth)
    return c


# One 8-frame cycle, built from the trajectory of a single foot and then
# offset by four frames for the other foot - so no foot ever jumps a pose.
#            f0   f1   f2   f3   f4   f5   f6   f7
ANKLE_X  = [ 39,  36,  33,  29,  25,  29,  34,  39]
ANKLE_Y  = [ 61,  61,  61,  61,  61,  57,  55,  56]
KNEE     = [  1,   2,   2,   1,   2,   6,   5,   3]
BODY     = [  0,   2,   1,  -1,   0,   2,   1,  -1]
HIP      = [  1,   2,   1,   1,   0,  -1,  -1,   0]
ARM      = [ -6,  -3,  -1,   2,   6,   2,  -2,  -6]


def pose(i):
    """Near leg (A) and far leg (B), where B is A shifted half a cycle."""
    k = (i + 4) % 8
    return ((ANKLE_X[i], ANKLE_Y[i], KNEE[i]),
            (ANKLE_X[k], ANKLE_Y[k], KNEE[k]))


def walk_cycle():
    out = []
    for i in range(8):
        near, far = pose(i)
        out.append(side_figure(canvas(), near, far, body_dy=BODY[i],
                              hip_dx=HIP[i], arm=ARM[i],
                              heel=1 if ANKLE_Y[(i + 4) % 8] > 58 else 0))
    return out


def idle_breath():
    """8 frames: inhale, hold, exhale - plus a slow weight shift and a blink."""
    out = []
    for i in range(8):
        rise = (0, 1, 1, 1, 0, 0, 0, 0)[i]
        sw = (0, 0, 1, 1, 1, 1, 0, 0)[i]
        out.append(side_figure(canvas(), (34, 61, 1), (30, 61, 2),
                              body_dy=-1 if rise else 0, hip_dx=0,
                              arm=sw, eyes="closed" if i == 5 else "tired",
                              mouth="flat"))
    return out


def strip(rows, path, scale=4):
    img = Image.new("RGBA", (CELL * len(rows[0]), CELL * len(rows)),
                    (46, 44, 52, 255))
    px = img.load()
    for r, frames in enumerate(rows):
        for i, cv in enumerate(frames):
            cv = cv.outline()
            for (x, y), col in cv.d.items():
                px[i * CELL + x, r * CELL + y] = X.rgb_of(PAL_H, col)
    img.resize((img.width * scale, img.height * scale), Image.NEAREST).save(path)
    return img


def gif(frames, path, scale=4, ms=110):
    imgs = []
    for cv in frames:
        cv = cv.outline()
        im = Image.new("RGBA", (CELL, CELL), (46, 44, 52, 255))
        px = im.load()
        for (x, y), col in cv.d.items():
            px[x, y] = X.rgb_of(PAL_H, col)
        imgs.append(im.resize((CELL * scale, CELL * scale), Image.NEAREST))
    imgs[0].save(path, save_all=True, append_images=imgs[1:], loop=0,
                 duration=ms, disposal=2, optimize=False)
    return path


if __name__ == "__main__":
    w, b = walk_cycle(), idle_breath()
    outdir = os.path.join(ROOT, "preview_real", "_dev")
    os.makedirs(outdir, exist_ok=True)
    strip([w], os.path.join(outdir, "_walk_side.png"))
    strip([b], os.path.join(outdir, "_idle_breath.png"))
    gif(w, os.path.join(outdir, "_walk_side.gif"))
    gif(b, os.path.join(outdir, "_idle_breath.gif"), ms=140)
    print("walk %d frames, idle %d frames" % (len(w), len(b)))
