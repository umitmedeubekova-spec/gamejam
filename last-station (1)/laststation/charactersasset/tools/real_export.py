"""Sheet + SpriteFrames export shared by every realistic character."""

import os

from PIL import Image

import sheet_export as X

CELL = 64
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def render(rows):
    """[(name, fps, builder)] -> [(name, fps, [outlined canvases])]."""
    return [(name, fps, [cv.outline() for cv in fn()]) for name, fps, fn in rows]


def write_sheet(rendered, path, palette):
    cols = max(6, max(len(f) for _, _, f in rendered))
    img = Image.new("RGBA", (cols * CELL, len(rendered) * CELL), (0, 0, 0, 0))
    px = img.load()
    for r, (_, _, frames) in enumerate(rendered):
        for i, cv in enumerate(frames):
            for (x, y), col in cv.d.items():
                px[i * CELL + x, r * CELL + y] = X.rgb_of(palette, col)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)
    return img


def write_frames(rendered, path, sheet_res, aliases=None):
    subs, entries, count = [], [], 0
    by_name = {}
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
        by_name[name] = (dicts, fps)
        entries.append('{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n'
                       '"speed": %.1f\n}' % (", ".join(dicts), name, fps))
    # aliases reuse an existing row's AtlasTexture cells without new art
    for alias, target in (aliases or {}).items():
        if target not in by_name:
            continue
        dicts, fps = by_name[target]
        entries.append('{\n"frames": [%s],\n"loop": true,\n"name": &"%s",\n'
                       '"speed": %.1f\n}' % (", ".join(dicts), alias, fps))
    with open(path, "w") as fh:
        fh.write('[gd_resource type="SpriteFrames" load_steps=%d format=3]\n\n'
                 '[ext_resource type="Texture2D" path="%s" id="1_sheet"]\n\n'
                 "%s\n[resource]\nanimations = [%s]\n"
                 % (count + 2, sheet_res, "\n".join(subs), ",\n".join(entries)))


def export(character, rows, palette, root=ROOT, aliases=None):
    """Write <character>_sheet.png + <character>_frames.tres under characters_real."""
    rendered = render(rows)
    outdir = os.path.join(root, "assets", "characters_real", character)
    os.makedirs(outdir, exist_ok=True)
    sheet = write_sheet(rendered, os.path.join(outdir, "%s_sheet.png" % character),
                        palette)
    write_frames(rendered,
                 os.path.join(outdir, "%s_frames.tres" % character),
                 "res://assets/characters_real/%s/%s_sheet.png"
                 % (character, character), aliases=aliases)
    prev = os.path.join(root, "preview_real")
    os.makedirs(prev, exist_ok=True)
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(
        os.path.join(prev, "%s_sheet@3x.png" % character))
    print("%-12s %d rows, %d frames, sheet %dx%d"
          % (character, len(rendered),
             sum(len(f) for _, _, f in rendered), sheet.width, sheet.height))
    return sheet
