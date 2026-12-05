#!/usr/bin/env python3
"""Looping, pixel-perfect GIFs of any character animation.

    python3 tools/make_gif.py --all             # 32x40 set -> preview/
    python3 tools/make_gif.py --all --hd        # 64x64 set  -> preview64/
    python3 tools/make_gif.py schoolboy dance   # one clip, 6x, preview/
    python3 tools/make_gif.py toddler cry_loud 3 --hd

GIFs keep the sheet's exact palette with a hard 1-bit transparency (index 0), so
nothing is anti-aliased, and every frame shares one crop box so the loop cannot
jitter. They repeat forever.
"""

import importlib
import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import sheet_export as X

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# character -> (rows module, palette module, palette name)
CHARACTERS = {
    "student": ("frames", "art_lib", "PAL"),
    "grandmother": ("azhe_frames", "azhe_palette", "PAL_A"),
    "schoolboy": ("boy_frames", "boy_palette", "PAL_B"),
    "toddler": ("tot_frames", "tot_palette", "PAL_T"),
    "commuter": ("crowd_frames", "crowd_palette", "PAL_C"),
}

# the realistic 64 x 64 set (drawn at native resolution, not an upscale)
REAL = {
    "student": ("real_student", "human_palette", "PAL_H"),
    "commuter": ("real_commuter", "human_palette", "PAL_COMMUTER"),
    "grandmother": ("real_azhe", "real_azhe", "PAL"),
    "schoolboy": ("real_loudboy", "real_loudboy", "PAL"),
    "toddler": ("real_toddler", "human_palette", "PAL_TOT"),
    "player": ("real_player", "real_player", "PAL"),
}

# the clip that shows each character off, used by --all
SIGNATURE = {
    "student": "walk_side",
    "grandmother": "shove",
    "schoolboy": "dance",
    "toddler": "cry_loud",
    "commuter": "annoyed",
}


def load_row(character, anim_name):
    if character not in CHARACTERS:
        raise SystemExit("unknown character %r (pick: %s)"
                         % (character, ", ".join(sorted(CHARACTERS))))
    rows_mod, pal_mod, pal_name = CHARACTERS[character]
    rows = importlib.import_module(rows_mod).ROWS
    palette = getattr(importlib.import_module(pal_mod), pal_name)
    for name, fps, builder in rows:
        if name == anim_name:
            return fps, [f.outline() for f in builder()], palette
    known = ", ".join(n for n, _, _ in rows)
    raise SystemExit("%s has no animation %r (pick: %s)"
                     % (character, anim_name, known))


def real_rows(character):
    if character not in REAL:
        raise SystemExit("no realistic build for %r (have: %s)"
                         % (character, ", ".join(sorted(REAL))))
    mod, pal_mod, pal_name = REAL[character]
    rows = importlib.import_module(mod).ROWS
    palette = getattr(importlib.import_module(pal_mod), pal_name)
    return rows, palette


def frames_rgba_real(character, anim_name):
    """Native 64 x 64 frames from the realistic art (no rescale)."""
    rows, palette = real_rows(character)
    for name, fps, builder in rows:
        if name == anim_name:
            out = []
            for cv in builder():
                o = cv.outline()
                img = Image.new("RGBA", (o.cw, o.ch), (0, 0, 0, 0))
                px = img.load()
                for (x, y), col in o.d.items():
                    px[x, y] = X.rgb_of(palette, col)
                out.append(img)
            return fps, out
    raise SystemExit("%s has no realistic animation %r" % (character, anim_name))


def frames_rgba(character, anim_name, hd=False):
    """[(fps, [RGBA frames])] — either the 32x40 art or the 64x64 upscale."""
    fps, frames, palette = load_row(character, anim_name)
    if not hd:
        out = []
        for cv in frames:
            img = Image.new("RGBA", (X.W, X.H), (0, 0, 0, 0))
            px = img.load()
            for (x, y), col in cv.d.items():
                px[x, y] = X.rgb_of(palette, col)
            out.append(img)
        return fps, out
    import hd_export as H
    return fps, [H.frame_image(cv, palette) for cv in frames]


def crop_box(images, margin=1):
    xs, ys = [], []
    for img in images:
        bbox = img.getbbox()
        if bbox:
            xs += [bbox[0], bbox[2] - 1]
            ys += [bbox[1], bbox[3] - 1]
    w, h = images[0].size
    return (max(0, min(xs) - margin), max(0, min(ys) - margin),
            min(w, max(xs) + 1 + margin), min(h, max(ys) + 1 + margin))


def pack_gif(images, duration, out_path):
    """Palette-index the frames with index 0 as transparent, then save."""
    used, seen = [], set()
    for img in images:
        for r, g, b, a in img.getdata():
            if a and (r, g, b) not in seen:
                seen.add((r, g, b))
                used.append((r, g, b))
    used.sort()
    index = {c: i + 1 for i, c in enumerate(used)}
    flat = [0, 0, 0]                      # index 0 = transparent
    for c in used:
        flat.extend(c)
    flat.extend([0, 0, 0] * (255 - len(used)))

    packed = []
    for img in images:
        p = Image.new("P", img.size, 0)
        src, dst = img.load(), p.load()
        for y in range(img.height):
            for x in range(img.width):
                r, g, b, a = src[x, y]
                if a:
                    dst[x, y] = index[(r, g, b)]
        p.putpalette(flat)
        packed.append(p)
    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    packed[0].save(out_path, save_all=True, append_images=packed[1:],
                   duration=duration, loop=0, transparency=0, disposal=2,
                   optimize=False)
    return out_path, len(packed), packed[0].width, packed[0].height


def build_gif(character, anim_name, scale=6, hd=False, out_path=None):
    fps, images = frames_rgba(character, anim_name, hd)
    box = crop_box(images)
    w, h = box[2] - box[0], box[3] - box[1]
    crops = []
    for img in images:
        f = img.crop(box)
        if scale != 1:
            f = f.resize((w * scale, h * scale), Image.NEAREST)
        crops.append(f)
    if out_path is None:
        folder = "preview64" if hd else "preview"
        out_path = os.path.join(ROOT, folder, character, "%s.gif" % anim_name)
    path, n, pw, ph = pack_gif(crops, int(round(1000.0 / fps)), out_path)
    return path, n, pw, ph, fps


def build_all(scale=6, hd=False):
    if hd:
        scale = 2
    return [build_gif(character, anim, scale, hd)
            for character, anim in SIGNATURE.items()]


def build_real(character, anim_name, scale=4, out_path=None):
    fps, images = frames_rgba_real(character, anim_name)
    box = crop_box(images, margin=2)
    w, h = box[2] - box[0], box[3] - box[1]
    crops = []
    for img in images:
        f = img.crop(box)
        if scale != 1:
            f = f.resize((w * scale, h * scale), Image.NEAREST)
        crops.append(f)
    if out_path is None:
        out_path = os.path.join(ROOT, "preview_real", character,
                                "%s.gif" % anim_name)
    path, n, pw, ph = pack_gif(crops, int(round(1000.0 / fps)), out_path)
    return path, n, pw, ph, fps


def build_real_all(scale=4):
    out = []
    for character in REAL:
        rows, _ = real_rows(character)
        for name, _fps, _builder in rows:
            out.append(build_real(character, name, scale))
    return out


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a not in ("--hd", "--real")]
    hd = "--hd" in sys.argv
    real = "--real" in sys.argv
    if args and args[0] == "--all":
        scale = int(args[1]) if len(args) > 1 else (2 if hd else 6)
        if real:
            scale = int(args[1]) if len(args) > 1 else 4
            results = build_real_all(scale)
        else:
            results = build_all(scale, hd)
    elif len(args) >= 2:
        scale = int(args[2]) if len(args) > 2 else (2 if hd else 6)
        if real:
            scale = int(args[2]) if len(args) > 2 else 4
            results = [build_real(args[0], args[1], scale)]
        else:
            results = [build_gif(args[0], args[1], scale, hd)]
    else:
        raise SystemExit(__doc__)
    for path, n, w, h, fps in results:
        print("%-44s %d frames  %dx%d  %.1f fps  %.2fs loop"
              % (os.path.relpath(path, ROOT), n, w, h, fps, n / fps))
