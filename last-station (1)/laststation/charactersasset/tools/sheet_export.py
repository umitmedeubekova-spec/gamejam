"""Shared exporter: frames -> sprite sheet PNG + Godot SpriteFrames + previews.

Both characters use this so the grid, the atlas resources and the validation
are identical.
"""

import os

from PIL import Image

W, H = 32, 40
COLS = 6


def render_rows(rows):
    """[(name, fps, builder)] -> [(name, fps, [outlined canvases])]."""
    out = []
    for name, fps, builder in rows:
        frames = builder()
        if not frames:
            raise SystemExit("row %s has no frames" % name)
        out.append((name, fps, [f.outline() for f in frames]))
    return out


def rgb_of(palette, key):
    v = palette[key]
    return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5)) + (255,)


def sheet_cols(rows):
    """Sheet width = the longest animation, so 8-frame rows fit."""
    return max(COLS, max(len(f) for _, _, f in rows))


def draw_sheet(rows, palette, scale=1, cols=None):
    cols = cols or sheet_cols(rows)
    img = Image.new("RGBA", (cols * W, len(rows) * H), (0, 0, 0, 0))
    px = img.load()
    for r, (_, _, frames) in enumerate(rows):
        for c, cv in enumerate(frames):
            for (x, y), col in cv.d.items():
                px[c * W + x, r * H + y] = rgb_of(palette, col)
    if scale != 1:
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
    return img


def write_sheet(rows, palette, path, scale=1):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img = draw_sheet(rows, palette, scale)
    img.save(path)
    return img


def write_row_previews(rows, palette, outdir, scale=8):
    os.makedirs(outdir, exist_ok=True)
    cols = sheet_cols(rows)
    for r, (name, _, frames) in enumerate(rows):
        img = Image.new("RGBA", (cols * W, H), (0, 0, 0, 0))
        px = img.load()
        for c, cv in enumerate(frames):
            for (x, y), col in cv.d.items():
                px[c * W + x, y] = rgb_of(palette, col)
        img = img.resize((img.width * scale, img.height * scale), Image.NEAREST)
        img.save(os.path.join(outdir, "%02d_%s.png" % (r + 1, name)))


def write_sprite_frames(rows, path, sheet_res):
    """SpriteFrames with one AtlasTexture per frame (what Godot's exporter does)."""
    subs, entries, count = [], [], 0
    for r, (name, fps, frames) in enumerate(rows):
        frame_dicts = []
        for i in range(len(frames)):
            res_id = "AtlasTexture_%d_%d" % (r, i)
            subs.append(
                '[sub_resource type="AtlasTexture" id="%s"]\n'
                'atlas = ExtResource("1_sheet")\n'
                "region = Rect2(%d, %d, %d, %d)\n" % (res_id, i * W, r * H, W, H))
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


def validate(rows, palette, airborne=()):
    used, problems = set(), []
    for name, _, frames in rows:
        for i, cv in enumerate(frames):
            if not cv.d:
                problems.append("%s[%d]: empty frame" % (name, i))
            for (x, y), col in cv.d.items():
                used.add(col)
                if col not in palette:
                    problems.append("%s[%d]: colour %s not in palette" % (name, i, col))
                if not (0 <= x < W and 0 <= y < H):
                    problems.append("%s[%d]: out of bounds" % (name, i))
            if name not in airborne:
                bottom = max(y for _, y in cv.d)
                if bottom < H - 2:
                    problems.append("%s[%d]: floating (bottom row %d)"
                                    % (name, i, bottom))
    unknown = used - set(palette)
    print("palette colours used: %d / %d" % (len(used), len(palette)))
    if unknown:
        problems.append("unknown colours: %s" % sorted(unknown))
    for p in problems:
        print("  PROBLEM:", p)
    return problems


def export(character, palette, rows, root, airborne=()):
    """Write PNG + .tres + previews for one character folder."""
    asset_dir = os.path.join(root, "assets", "characters", character)
    os.makedirs(asset_dir, exist_ok=True)
    os.makedirs(os.path.join(root, "preview", character, "rows"), exist_ok=True)

    rendered = render_rows(rows)
    problems = validate(rendered, palette, airborne)

    sheet_path = os.path.join(asset_dir, "%s_sheet.png" % character)
    write_sheet(rendered, palette, sheet_path, 1)
    write_sheet(rendered, palette,
                os.path.join(root, "preview", character, "sheet@3x.png"), 3)
    write_row_previews(rendered, palette,
                       os.path.join(root, "preview", character, "rows"))
    write_sprite_frames(rendered, os.path.join(asset_dir, "%s_frames.tres" % character),
                        "res://assets/characters/%s/%s_sheet.png" % (character, character))

    total = sum(len(f) for _, _, f in rendered)
    print("%s: %d rows, %d frames, sheet %dx%d"
          % (character, len(rendered), total, sheet_cols(rendered) * W,
             len(rendered) * H))
    return problems
