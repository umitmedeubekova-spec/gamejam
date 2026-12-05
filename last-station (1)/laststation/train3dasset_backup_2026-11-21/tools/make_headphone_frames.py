#!/usr/bin/env python3
"""Build the "headphones off" student sheet and its animations.

The character pack only ever draws the student wearing the headphones: the cyan
LED cups sit on the ears of every frame of every clip. Painting the cups out is
what the old version of this tool did, and it cannot work: the cups are three
pixels wide on each side of the head, so filling them with hair leaves a head
that is as wide as the headphones and reads as a flat mop.

The pack itself has the bare head - its figure builders take `headphones=False`.
They are not exposed per clip, so this tool imports the pack's generator, forces
that flag on the three builders and renders the whole clip sheet again. The body,
arms and effects of every frame stay exactly as the pack drew them; only the
headphones are missing.

The result is stored under the pack's own rows:

  * rows 0..35   the pack's clips, headphones on (never touched by this tool);
  * row 36       transition poses: front mid A/B/C, side mid A/B, back mid A/B;
  * rows 37..72  the same clips without the headphones, same row and column as
                 the original, so a frame maps to `row + 37`.

Three seated rows (27, 28, 30) were patched in this project earlier: the pack
draws a jacket panel over the head there and the head was replaced with the
standing one. The patch is repeated here on the bare rows, by finding which
idle frame and vertical offset each patched cell copied and copying the bare
version of exactly that frame.

`student_frames.tres` is rewritten from the same run: it keeps the pack's clips,
adds `off_<clip>` for every one of them, and rebuilds the take-off and put-on
clips from the row 36 poses (`headphones_off_front` is on idle -> hands at the
ears -> off idle, and `headphones_on_front` runs it backwards).

The pack generator has to be next to the game project:

    charactersasset/tools/real_player.py

Run from the project folder:  python3 tools/make_headphone_frames.py
Safe to run more than once: rows 0..35 are the source and are never touched,
everything below them is rebuilt.
"""

import os
import re
import sys
from collections import Counter

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SHEET = os.path.join(ROOT, "characters", "student", "student_sheet.png")
TRES = os.path.join(ROOT, "characters", "student", "student_frames.tres")
# The character pack this sheet comes from. Its generator is the source of the
# bare head; there is no other drawing of it anywhere.
PACK_TOOLS = os.path.abspath(os.path.join(ROOT, "..", "charactersasset", "tools"))

CELL = 64
COLUMNS = 8
BASE_ROWS = 36
MID_ROW = 36
OFF_ROW = 37

CYAN = (79, 227, 240)
CYAN_DK = (30, 142, 156)
WHITE = (242, 239, 231)
TEAR = (255, 59, 48)
SKIN = (221, 176, 141)
SKIN_SH = (188, 138, 102)

## Rows of the pack whose head was replaced in this project (see the README):
## sit_down, sit_front_idle and sit_back_idle.
PATCHED_ROWS = (27, 28, 30)
## The heads those rows copy from: standing front and standing back.
PATCH_SOURCES = (0, 1)
## `headphones_failing`: the hands clamp over the cups there, so the bare render
## is already the hands-at-the-ears pose.
FAILING_ROW = 14
FRONT_MIDS = (0, 2, 4)
SIDE_MIDS = 2
BACK_MIDS = 2
NEIGHBOURS = ((-1, -1), (0, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1))
## Frames are cleaned down to this row; below it the failing clip is the idle
## body, red sneakers included, and only the head is being rebuilt.
HEAD_BOTTOM = 24


def load_pack():
    if not os.path.isdir(PACK_TOOLS):
        raise SystemExit(
            "the character pack generator is missing: %s\n"
            "This sheet is rendered from it; keep charactersasset/ next to "
            "the game project." % PACK_TOOLS)
    if PACK_TOOLS not in sys.path:
        sys.path.insert(0, PACK_TOOLS)
    import real_export
    import real_player
    import sheet_export
    return real_player, real_export, sheet_export


def render_rows(pack, bare):
    """The pack's clips as 64 px cells, optionally without the headphones."""
    player, export, sheet = pack
    builders = ("front_figure", "back_figure", "side_figure")
    originals = {name: getattr(player, name) for name in builders}
    if bare:
        for name, build in originals.items():
            def without_headphones(*args, _build=build, **kwargs):
                kwargs["headphones"] = False
                return _build(*args, **kwargs)
            setattr(player, name, without_headphones)
    try:
        rendered = export.render(player.ROWS)
    finally:
        for name, build in originals.items():
            setattr(player, name, build)

    rows = []
    for name, fps, frames in rendered:
        cells = []
        for canvas in frames:
            image = Image.new("RGBA", (CELL, CELL), (0, 0, 0, 0))
            pixel = image.load()
            for (x, y), color in canvas.d.items():
                pixel[x, y] = sheet.rgb_of(player.PAL, color)
            cells.append(image)
        rows.append(cells)
    return rows


def cell(image, row, column):
    box = (column * CELL, row * CELL, column * CELL + CELL, row * CELL + CELL)
    return image.crop(box)


def red_blobs(frame):
    """Connected red blobs: the emphasis marks and the tears."""
    pixel = frame.load()
    seen = set()
    blobs = []
    for y in range(HEAD_BOTTOM + 1):
        for x in range(CELL):
            if (x, y) in seen or pixel[x, y][:3] != TEAR:
                continue
            stack = [(x, y)]
            seen.add((x, y))
            blob = []
            while stack:
                cx, cy = stack.pop()
                blob.append((cx, cy))
                for dx, dy in NEIGHBOURS:
                    nx, ny = cx + dx, cy + dy
                    if not (0 <= nx < CELL and 0 <= ny < CELL):
                        continue
                    if (nx, ny) in seen or pixel[nx, ny][:3] != TEAR:
                        continue
                    seen.add((nx, ny))
                    stack.append((nx, ny))
            blobs.append(blob)
    return blobs


def nearest_color(frame, x, y):
    """Colour taken from the closest non-red neighbour of a tear pixel."""
    pixel = frame.load()
    for radius in (1, 2, 3):
        votes = Counter()
        for dy in range(-radius, radius + 1):
            for dx in range(-radius, radius + 1):
                nx, ny = x + dx, y + dy
                if 0 <= nx < CELL and 0 <= ny < CELL:
                    color = pixel[nx, ny]
                    if color[3] > 0 and color[:3] != TEAR:
                        votes[color[:3]] += 1
        if votes:
            return votes.most_common(1)[0][0]
    return SKIN


def clean_failing(frame):
    """Drop the emphasis marks and the tears off a `headphones_failing` frame.

    A mark stands on the drawn outline, a tear sits on the cheek. The one is
    deleted together with its outline, the other is filled with the skin
    around it - so the face stays and the red noise goes.
    """
    pixel = frame.load()
    dropped = 0
    tears = 0
    for blob in red_blobs(frame):
        cheek = any(pixel[nx, ny][3] > 0 and pixel[nx, ny][0] > 150
                    and pixel[nx, ny][1] > 90 and pixel[nx, ny][:3] != TEAR
                    for x, y in blob
                    for nx, ny in ((x + dx, y + dy) for dx, dy in NEIGHBOURS)
                    if 0 <= nx < CELL and 0 <= ny < CELL)
        if cheek:
            for x, y in blob:
                pixel[x, y] = (*nearest_color(frame, x, y), 255)
                tears += 1
            continue
        kill = set(blob)
        for x, y in blob:
            for dx, dy in NEIGHBOURS:
                nx, ny = x + dx, y + dy
                if 0 <= nx < CELL and 0 <= ny < CELL:
                    color = pixel[nx, ny]
                    # The 1 px outline the art pass draws around every shape.
                    if color[3] > 0 and max(color[:3]) < 60:
                        kill.add((nx, ny))
        for x, y in kill:
            pixel[x, y] = (0, 0, 0, 0)
            dropped += 1
    return frame, dropped, tears


def erase_cyan(frame):
    """Put out the lit ring and the sweat drop of a pose used mid-remove.

    The failing frames carry a cyan sweat drop next to the temple; at game size
    it reads as a headphone LED, so the transition frames lose it. The pixels
    are filled from the skin and hair around them.
    """
    pixel = frame.load()
    spots = {(x, y) for y in range(CELL) for x in range(CELL)
             if pixel[x, y][:3] in (CYAN, CYAN_DK)}
    for x, y in list(spots):
        for dx, dy in NEIGHBOURS:
            nx, ny = x + dx, y + dy
            if 0 <= nx < CELL and 0 <= ny < CELL and pixel[nx, ny][:3] == WHITE:
                spots.add((nx, ny))
    if not spots:
        return 0
    fills = {}
    for x, y in spots:
        votes = Counter()
        for dx, dy in NEIGHBOURS:
            nx, ny = x + dx, y + dy
            if not (0 <= nx < CELL and 0 <= ny < CELL):
                continue
            color = pixel[nx, ny]
            if (nx, ny) in spots or color[3] == 0:
                continue
            votes[color] += 1
        if votes:
            fills[(x, y)] = votes.most_common(1)[0][0]
    for (x, y), color in fills.items():
        pixel[x, y] = color
    return len(fills)


def cup_centres(frame):
    """Middle of each LED ring in a frame, i.e. where a cup sits."""
    pixel = frame.load()
    seen = set()
    centres = []
    for y in range(CELL):
        for x in range(CELL):
            if (x, y) in seen or pixel[x, y][:3] not in (CYAN, CYAN_DK):
                continue
            stack = [(x, y)]
            seen.add((x, y))
            blob = []
            while stack:
                cx, cy = stack.pop()
                blob.append((cx, cy))
                for dx, dy in NEIGHBOURS:
                    nx, ny = cx + dx, cy + dy
                    if not (0 <= nx < CELL and 0 <= ny < CELL):
                        continue
                    if (nx, ny) in seen or pixel[nx, ny][:3] not in (CYAN, CYAN_DK):
                        continue
                    seen.add((nx, ny))
                    stack.append((nx, ny))
            if len(blob) < 3:
                continue
            xs = [spot[0] for spot in blob]
            ys = [spot[1] for spot in blob]
            centres.append(((min(xs) + max(xs)) // 2, (min(ys) + max(ys)) // 2))
    return sorted(centres)


def stamp_hand(frame, cx, cy, color, lift=0, out=0):
    """The pack's 3x5 raised hand, centred on a cup centre."""
    pixel = frame.load()
    x0 = cx - 1 + out
    y0 = cy - 2 - lift
    for y in range(y0, y0 + 5):
        for x in range(x0, x0 + 3):
            if 0 <= x < CELL and 0 <= y < CELL:
                pixel[x, y] = (*color, 255)
    # A darker finger row so the block reads as a hand, not a patch.
    for x in range(x0, x0 + 3):
        if 0 <= x < CELL and 0 <= y0 + 4 < CELL:
            pixel[x, y0 + 4] = (max(color[0] - 34, 0), max(color[1] - 30, 0),
                                max(color[2] - 26, 0), 255)
    return frame


def patch_seat_head(current, raw_on, raw_off, on_rows, off_rows):
    """Repeat this project's seated-head patch on the bare row.

    The pack draws a jacket panel over the head in the seated rows; the project
    replaced it with the head of a standing frame. Which frame and how far down
    it was shifted is not written down anywhere, so it is read back: the patched
    cell matches exactly one standing cell at one offset. The bare copy of that
    same cell is pasted into the same box.
    """
    pixel = current.load()
    width, height = current.size
    changed = [(x, y) for y in range(height) for x in range(width)
               if pixel[x, y] != raw_on.getpixel((x, y))]
    if not changed:
        return raw_off
    xs = [spot[0] for spot in changed]
    ys = [spot[1] for spot in changed]
    box = (min(xs), min(ys), max(xs) + 1, max(ys) + 1)

    for source in PATCH_SOURCES:
        for column in range(len(on_rows[source])):
            against = on_rows[source][column]
            for down in range(0, 34):
                if all(pixel[x, y] == against.getpixel((x, y - down))
                       for x in range(box[0], box[2])
                       for y in range(box[1], box[3])
                       if y - down >= 0
                       and y - down < height):
                    patched = raw_off.copy()
                    out = patched.load()
                    bare = off_rows[source][column].load()
                    for x in range(box[0], box[2]):
                        for y in range(box[1], box[3]):
                            out[x, y] = (bare[x, y - down]
                                         if 0 <= y - down < height
                                         else (0, 0, 0, 0))
                    return patched
    print("  ! seated cell has no standing head to copy, left as rendered")
    return raw_off


def mid_frames(on_rows, off_rows):
    """Row 36: the hands-at-the-ears poses for the three idle views.

    The front poses are the bare `headphones_failing` frames: the hands are
    already clamped over the ears there. The side and back rows have no
    raised-arm drawing at all, so a hand is put over each cup of the bare idle
    frame; the far one takes the darker skin of the far hand.
    """
    mids = []
    for column in FRONT_MIDS:
        frame, dropped, tears = clean_failing(off_rows[FAILING_ROW][column].copy())
        rings = erase_cyan(frame)
        print("front mid %d: %d mark pixels dropped, %d tear pixels filled, "
              "%d lit pixels put out" % (column, dropped, tears, rings))
        mids.append(frame)

    for row, count in ((2, SIDE_MIDS), (1, BACK_MIDS)):
        centres = cup_centres(on_rows[row][0])
        frame = off_rows[row][0].copy()
        print("side/back row %d: %d cups to put a hand on" % (row, len(centres)))
        for step in range(count):
            lifted = frame.copy()
            for index, (cx, cy) in enumerate(centres):
                # Far hand is the left one in the back view, the only one in
                # the side view; it keeps the shadowed skin tone.
                far = len(centres) == 1 or index == 0
                out = -step if cx < 30 else step
                stamp_hand(lifted, cx, cy, SKIN_SH if far else SKIN,
                           lift=step, out=out)
            mids.append(lifted)
    return mids


def build_sheet(pack):
    on_rows = render_rows(pack, bare=False)
    off_rows = render_rows(pack, bare=True)

    sheet = Image.open(SHEET).convert("RGBA")
    if sheet.size[0] < COLUMNS * CELL or sheet.size[1] < BASE_ROWS * CELL:
        raise SystemExit("sheet is smaller than the %d base rows" % BASE_ROWS)
    base = sheet.crop((0, 0, COLUMNS * CELL, BASE_ROWS * CELL))

    mids = mid_frames(on_rows, off_rows)
    out = Image.new("RGBA", (COLUMNS * CELL, (OFF_ROW + BASE_ROWS) * CELL),
                    (0, 0, 0, 0))
    out.paste(base, (0, 0))
    for index, frame in enumerate(mids):
        out.paste(frame, (index * CELL, MID_ROW * CELL))

    for row in range(BASE_ROWS):
        for column in range(COLUMNS):
            on_cell = cell(base, row, column)
            if on_cell.getbbox() is None:
                continue
            raw_off = off_rows[row][column] if column < len(off_rows[row]) else None
            if raw_off is None:
                continue
            bare = raw_off.copy()
            if row == FAILING_ROW:
                bare, _, _ = clean_failing(bare)
            elif row in PATCHED_ROWS:
                bare = patch_seat_head(on_cell, on_rows[row][column], raw_off,
                                       on_rows, off_rows)
            out.paste(bare, (column * CELL, (OFF_ROW + row) * CELL))

    out.save(SHEET)
    print("wrote %s at %dx%d" % (SHEET, out.size[0], out.size[1]))
    return out.size


# --------------------------------------------------------------------------
# SpriteFrames
# --------------------------------------------------------------------------
ANIMATION_RE = re.compile(
    r'\{\s*"frames": \[(.*?)\],\s*"loop": (true|false),\s*'
    r'"name": &"([^"]+)",\s*"speed": ([0-9.]+)\s*\}', re.S)
FRAME_RE = re.compile(r'"duration": ([0-9.]+),\s*"texture": SubResource\("([^"]+)"\)')

# Transition table: the first frame is the idle the student is leaving, the
# middle ones are row 36 poses, the last one is the first frame of the bare idle.
TRANSITIONS = {
    "front": ((0, 0), (MID_ROW, 0), (MID_ROW, 1), (MID_ROW, 2), (OFF_ROW + 0, 0)),
    "side": ((2, 0), (MID_ROW, 3), (MID_ROW, 4), (OFF_ROW + 2, 0)),
    "back": ((1, 0), (MID_ROW, 5), (MID_ROW, 6), (OFF_ROW + 1, 0)),
}


def read_animations(text):
    animations = []
    for frames, loop, name, speed in ANIMATION_RE.findall(text):
        cells = [texture_to_cell(cell_id)
                 for _, cell_id in FRAME_RE.findall(frames)]
        animations.append({
            "name": name,
            "loop": loop == "true",
            "speed": float(speed),
            "cells": cells,
        })
    return animations


def texture_to_cell(cell_id):
    match = re.match(r"AtlasTexture_(\d+)_(\d+)$", cell_id)
    if match is None:
        raise SystemExit("unexpected texture id %s" % cell_id)
    return (int(match.group(1)), int(match.group(2)))


def write_tres(animations):
    used = []
    for anim in animations:
        for spot in anim["cells"]:
            if spot not in used:
                used.append(spot)
    subs = []
    for row, column in used:
        subs.append('[sub_resource type="AtlasTexture" id="AtlasTexture_%d_%d"]\n'
                    'atlas = ExtResource("1_sheet")\n'
                    "region = Rect2(%d, %d, %d, %d)\n"
                    % (row, column, column * CELL, row * CELL, CELL, CELL))
    entries = []
    for anim in animations:
        frames = []
        for row, column in anim["cells"]:
            frames.append('{\n"duration": 1.0,\n"texture": SubResource('
                          '"AtlasTexture_%d_%d")\n}' % (row, column))
        entries.append('{\n"frames": [%s],\n"loop": %s,\n"name": &"%s",\n'
                       '"speed": %.1f\n}'
                       % (", ".join(frames),
                          "true" if anim["loop"] else "false",
                          anim["name"], anim["speed"]))
    text = ('[gd_resource type="SpriteFrames" load_steps=%d format=3]\n\n'
            '[ext_resource type="Texture2D" path="res://characters/student/'
            'student_sheet.png" id="1_sheet"]\n\n%s\n[resource]\n'
            'animations = [%s]\n'
            % (len(used) + 2, "\n".join(subs), ",\n".join(entries)))
    with open(TRES, "w") as handle:
        handle.write(text)
    print("wrote %s: %d animations, %d atlas cells"
          % (TRES, len(animations), len(used)))


def build_animations():
    with open(TRES) as handle:
        current = read_animations(handle.read())
    if not current:
        raise SystemExit("no animations read from %s" % TRES)

    # Everything this script owns is rebuilt: the off copies and the
    # take-off/put-on clips.
    def owned(name):
        return name.startswith("off_") or name.startswith("headphones_")

    clips = [anim for anim in current if not owned(anim["name"])]
    by_name = {anim["name"]: anim for anim in clips}

    for anim in list(clips):
        off = dict(anim)
        off["name"] = "off_" + anim["name"]
        off["cells"] = [(row + OFF_ROW, column) for row, column in anim["cells"]]
        by_name[off["name"]] = off
        clips.append(off)

    # Old names the controller used before every clip got an off copy. They
    # point at the same cells, so saved scenes keep working.
    for alias, target in (("off_front_idle", "off_idle_front"),
                          ("off_side_idle", "off_idle_side"),
                          ("off_back_idle", "off_idle_back")):
        anim = dict(by_name[target])
        anim["name"] = alias
        clips.append(anim)
        by_name[alias] = anim

    for view, spots in TRANSITIONS.items():
        cells = list(spots)
        for name, frames, loop, speed in (
                ("headphones_off_%s" % view, cells, False, 9.0),
                ("headphones_on_%s" % view, list(reversed(cells)), False, 9.0)):
            if name in by_name:
                clips.remove(by_name[name])
            clips.append({"name": name, "loop": loop, "speed": speed,
                          "cells": frames})
    write_tres(clips)


def main():
    pack = load_pack()
    build_sheet(pack)
    build_animations()


if __name__ == "__main__":
    main()
