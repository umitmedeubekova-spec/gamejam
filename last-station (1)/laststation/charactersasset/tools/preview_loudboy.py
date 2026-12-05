#!/usr/bin/env python3
"""One looping showcase GIF of every «Школьник с колонкой» animation.

    python3 tools/preview_loudboy.py          # 4x, preview_real/loudboy_preview.gif
    python3 tools/preview_loudboy.py 6        # 6x
    python3 tools/preview_loudboy.py --clips  # one gif per animation, preview_real/loudboy/

All 14 rows play once in sheet order, each at its own fps, with a short hold on
the last frame so the clip change is readable.  The crop box is computed once
for the whole loop (so the character never jitters) and scaling is NEAREST.
`make_gif.pack_gif` indexes the exact sheet palette with index 0 transparent.
"""

import os
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import gen_loudboy_sheet as S
import make_gif as G
import sheet_export as X

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

HOLD_MS = 220          # extra pause on the last frame of every clip
MARGIN = 2             # px of empty space kept around the art


def clip_frames():
    """[(name, fps, [RGBA 64x64 frames])] straight from the sheet builders."""
    clips = []
    for name, fps, builder in S.ROWS:
        frames = []
        for cv in builder():
            o = cv.outline()
            img = Image.new("RGBA", (o.cw, o.ch), (0, 0, 0, 0))
            px = img.load()
            for (x, y), col in o.d.items():
                px[x, y] = X.rgb_of(S.PAL, col)
            frames.append(img)
        clips.append((name, fps, frames))
    return clips


def build_reel(scale=4, out_path=None):
    clips = clip_frames()
    images = [img for _, _, frames in clips for img in frames]

    # one fixed crop for the whole gif: no per-frame bounce
    box = G.crop_box(images, MARGIN)
    w, h = box[2] - box[0], box[3] - box[1]
    crops, durations = [], []
    for _name, fps, frames in clips:
        ms = int(round(1000.0 / fps))
        for i, img in enumerate(frames):
            f = img.crop(box)
            if scale != 1:
                f = f.resize((w * scale, h * scale), Image.NEAREST)
            crops.append(f)
            durations.append(ms + (HOLD_MS if i == len(frames) - 1 else 0))

    if out_path is None:
        out_path = os.path.join(ROOT, "preview_real", "loudboy_preview.gif")
    path, n, pw, ph = G.pack_gif(crops, durations, out_path)
    return path, n, pw, ph, clips


def build_clips(scale=6, out_dir=None):
    """One looping gif per animation, each with its own fixed crop box."""
    if out_dir is None:
        out_dir = os.path.join(ROOT, "preview_real", "loudboy")
    results = []
    for name, fps, frames in clip_frames():
        box = G.crop_box(frames, MARGIN)
        w, h = box[2] - box[0], box[3] - box[1]
        crops, durations = [], []
        ms = int(round(1000.0 / fps))
        for i, img in enumerate(frames):
            f = img.crop(box)
            if scale != 1:
                f = f.resize((w * scale, h * scale), Image.NEAREST)
            crops.append(f)
            durations.append(ms + (HOLD_MS if i == len(frames) - 1 else 0))
        path, n, pw, ph = G.pack_gif(
            crops, durations, os.path.join(out_dir, "%s.gif" % name))
        results.append((path, n, pw, ph, sum(durations)))
    return results


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--clips" in sys.argv[1:]:
        for path, n, w, h, ms in build_clips(int(args[0]) if args else 6):
            print("%-40s %d frames  %dx%d  %.2fs loop"
                  % (os.path.relpath(path, ROOT), n, w, h, ms / 1000.0))
        raise SystemExit(0)
    scale = int(args[0]) if args else 4
    path, n, w, h, clips = build_reel(scale)
    total = sum(int(round(1000.0 / fps)) * len(fr) + HOLD_MS
                for _, fps, fr in clips)
    print("%-40s %d frames  %dx%d  %d clips  %.1fs loop"
          % (os.path.relpath(path, ROOT), n, w, h, len(clips), total / 1000.0))
