"""Realistic 64 x 64 student, animated from the side rig in real_walk.py.

Rows are proper cycles: the idle breathes and shifts weight, the walk uses
contact/down/passing/up poses with knee bend and a swinging arm.
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import human_parts as H
import real_walk as W
import sheet_export as X
from human_palette import PAL_H, canvas

CELL = 64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def mirror(frames):
    """Flip a row left-right about the cell centre (for the other direction)."""
    out = []
    for cv in frames:
        m = canvas()
        for (x, y), col in cv.d.items():
            m.d[(CELL - 1 - x, y)] = col
        out.append(m)
    return out


def row_phone_idle():
    """Standing still, head down, phone held at chest height."""
    out = []
    for i in range(6):
        c = W.side_figure(canvas(), (34, 61, 1), (30, 61, 2),
                          body_dy=(0, 0, -1, -1, 0, 0)[i], arm=0,
                          eyes="down", mouth="flat", draw_arm=False)
        # forearm bent up in front of the chest, phone tilted to the face
        H.limb(c, 34, 29, 38, 26, 4, "hoodie", "hoodie_dk", "hoodie_hi")
        c.rect(37, 25, 40, 26, "skin")          # hand, palm up
        c.s(37, 25, "skin_hi")
        c.s(40, 26, "skin_sh")
        c.rect(38, 19, 41, 24, "dark")          # phone body
        c.rect(39, 20, 40, 23, "cyan")          # lit screen
        c.s(40, 21, "white")
        if i == 3:
            c.s(39, 23, "white")                # thumb scrolls
            c.s(38, 19, "metal")
        out.append(c)
    return out


ROWS = [
    ("idle", 6.0, W.idle_breath),
    ("walk_side", 8.0, W.walk_cycle),
    ("walk_side_left", 8.0, lambda: mirror(W.walk_cycle())),
    ("idle_phone", 6.0, row_phone_idle),
]


def render(rows):
    return [(name, fps, [f.outline() for f in fn()]) for name, fps, fn in rows]


def write_sheet(rendered, path):
    cols = max(6, max(len(f) for _, _, f in rendered))
    img = Image.new("RGBA", (cols * CELL, len(rendered) * CELL), (0, 0, 0, 0))
    px = img.load()
    for r, (_, _, frames) in enumerate(rendered):
        for cidx, cv in enumerate(frames):
            for (x, y), col in cv.d.items():
                px[cidx * CELL + x, r * CELL + y] = X.rgb_of(PAL_H, col)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return img


def write_frames(rendered, path, sheet_res):
    subs, entries = [], []
    count = 0
    for r, (name, fps, frames) in enumerate(rendered):
        dicts = []
        for i in range(len(frames)):
            rid = "AtlasTexture_%d_%d" % (r, i)
            subs.append('[sub_resource type="AtlasTexture" id="%s"]\n'
                        'atlas = ExtResource("1_sheet")\n'
                        "region = Rect2(%d, %d, %d, %d)\n"
                        % (rid, i * CELL, r * CELL, CELL, CELL))
            dicts.append('{\n"duration": 1.0,\n"texture": SubResource("%s")\n}'
                         % rid)
            count += 1
        entries.append('{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n'
                       '"speed": %.1f\n}' % (", ".join(dicts), name, fps))
    with open(path, "w") as fh:
        fh.write('[gd_resource type="SpriteFrames" load_steps=%d format=3]\n\n'
                 '[ext_resource type="Texture2D" path="%s" id="1_sheet"]\n\n'
                 "%s\n[resource]\nanimations = [%s]\n"
                 % (count + 2, sheet_res, "\n".join(subs), ",\n".join(entries)))


def main():
    rendered = render(ROWS)
    outdir = os.path.join(ROOT, "assets", "characters_real", "student")
    os.makedirs(outdir, exist_ok=True)
    sheet = write_sheet(rendered, os.path.join(outdir, "student_sheet.png"))
    write_frames(rendered, os.path.join(outdir, "student_frames.tres"),
                 "res://assets/characters_real/student/student_sheet.png")

    prev = os.path.join(ROOT, "preview_real")
    os.makedirs(prev, exist_ok=True)
    big = sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST)
    big.save(os.path.join(prev, "student_sheet@3x.png"))
    print("student_real: %d rows, %d frames, sheet %dx%d"
          % (len(rendered), sum(len(f) for _, _, f in rendered),
             sheet.width, sheet.height))


if __name__ == "__main__":
    main()
