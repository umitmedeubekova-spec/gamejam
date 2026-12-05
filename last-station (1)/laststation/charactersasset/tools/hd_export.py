"""Second, 64 x 64 backup set of every character.

The 32 x 40 frames are upscaled with a crisp 1.6x nearest-neighbour pass (no
blending, no anti-aliasing, palette untouched), kept in proportion (51 px wide)
and centred in a 64 x 64 transparent frame so the feet stay on the bottom row.

Everything lands in assets/characters64/<name>/ next to a copy of that
character's controller, so the whole folder can be moved on its own.
"""

import os
import shutil
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sheet_export as X

SRC_W, SRC_H = X.W, X.H          # 32 x 40
CELL = 64
SCALE = CELL / SRC_H             # 1.6
ART_W = int(round(SRC_W * SCALE))   # 51
ART_X = (CELL - ART_W) // 2         # centred: 6


def frame_image(cv, palette):
    """One outlined canvas -> 64 x 64 RGBA, nearest 1.6x, centred."""
    src = Image.new("RGBA", (SRC_W, SRC_H), (0, 0, 0, 0))
    px = src.load()
    for (x, y), col in cv.d.items():
        px[x, y] = X.rgb_of(palette, col)
    art = src.resize((ART_W, CELL), Image.NEAREST)
    out = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
    out.paste(art, (ART_X, 0))
    return out


def write_sheet(rendered, palette, path):
    cols = max(6, max(len(f) for _, _, f in rendered))
    img = Image.new("RGBA", (cols * CELL, len(rendered) * CELL), (0, 0, 0, 0))
    for r, (_, _, frames) in enumerate(rendered):
        for c, cv in enumerate(frames):
            img.paste(frame_image(cv, palette), (c * CELL, r * CELL))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return img, cols


def write_sprite_frames(rendered, path, sheet_res):
    subs, entries, count = [], [], 0
    for r, (name, fps, frames) in enumerate(rendered):
        frame_dicts = []
        for i in range(len(frames)):
            res_id = "AtlasTexture_%d_%d" % (r, i)
            subs.append(
                '[sub_resource type="AtlasTexture" id="%s"]\n'
                'atlas = ExtResource("1_sheet")\n'
                "region = Rect2(%d, %d, %d, %d)\n"
                % (res_id, i * CELL, r * CELL, CELL, CELL))
            frame_dicts.append(
                '{\n"duration": 1.0,\n"texture": SubResource("%s")\n}' % res_id)
            count += 1
        entries.append(
            '{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n"speed": %.1f\n}'
            % (", ".join(frame_dicts), name, fps))
    text = (
        '[gd_resource type="SpriteFrames" load_steps=%d format=3]\n\n'
        '[ext_resource type="Texture2D" path="%s" id="1_sheet"]\n\n'
        "%s\n[resource]\nanimations = [%s]\n"
        % (count + 2, sheet_res, "\n".join(subs), ",\n".join(entries)))
    with open(path, "w") as fh:
        fh.write(text)


def write_scene(rendered, path, name, node, root):
    first = rendered[0][0]
    text = (
        '[gd_scene load_steps=4 format=3]\n\n'
        '[ext_resource type="Script" path="res://assets/characters64/%s/%s.gd"'
        ' id="1_script"]\n'
        '[ext_resource type="SpriteFrames" path="res://assets/characters64/%s/'
        '%s_frames.tres" id="2_frames"]\n\n'
        '[sub_resource type="RectangleShape2D" id="RectangleShape2D_feet"]\n'
        "size = Vector2(%d, %d)\n\n"
        '[node name="%s" type="CharacterBody2D"]\n'
        "motion_mode = 1\n"
        'script = ExtResource("1_script")\n\n'
        '[node name="AnimatedSprite2D" type="AnimatedSprite2D" parent="."]\n'
        "offset = Vector2(0, -32)\n"
        'sprite_frames = ExtResource("2_frames")\n'
        'animation = &"%s"\n\n'
        '[node name="CollisionShape2D" type="CollisionShape2D" parent="."]\n'
        "position = Vector2(0, -10)\n"
        'shape = SubResource("RectangleShape2D_feet")\n'
        % (name, name, name, name, 40, 20, node, first)
    )
    with open(path, "w") as fh:
        fh.write(text)


def export(character, palette, rows, root, node_name=None):
    """Render one character into assets/characters64/<character>/."""
    rendered = X.render_rows(rows)
    outdir = os.path.join(root, "assets", "characters64", character)
    os.makedirs(outdir, exist_ok=True)

    sheet = os.path.join(outdir, "%s_sheet.png" % character)
    img, cols = write_sheet(rendered, palette, sheet)

    tres = os.path.join(outdir, "%s_frames.tres" % character)
    write_sprite_frames(
        rendered, tres,
        "res://assets/characters64/%s/%s_sheet.png" % (character, character))

    src_gd = os.path.join(root, "assets", "characters", character,
                          "%s.gd" % character)
    dst_gd = os.path.join(outdir, "%s.gd" % character)
    shutil.copyfile(src_gd, dst_gd)

    node = node_name or (character.capitalize() + "64")
    write_scene(rendered, os.path.join(outdir, "%s.tscn" % character),
                character, node, root)

    total = sum(len(f) for _, _, f in rendered)
    print("%s: %d rows, %d frames, sheet %dx%d, %d colours"
          % (character, len(rendered), total, img.width, img.height,
             len(palette)))
    return os.path.join("assets", "characters64", character)


NODE_NAMES = {
    "student": "Student64",
    "grandmother": "Grandmother64",
    "schoolboy": "Schoolboy64",
    "toddler": "Toddler64",
    "commuter": "Commuter64",
}
