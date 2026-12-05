#!/usr/bin/env python3
"""Build RGB recolour masks for the original Metro character atlases.

Mask channels (one byte per channel, same resolution as the source atlas):

    R - skin
    G - upper clothes
    B - lower clothes
    black - untouched pixels (face, hair, outline, shoes, accessories)

The palettes of every asset are fixed (see ``assets/characters/*/src`` and
``assets/characters/babushka/palette.gpl``), therefore a pixel can be assigned
to a semantic group by its exact source colour.  Some colours are reused by two
different elements (for example ``#715056`` is both a coat collar and trousers
in ``crowd``).  A plain colour lookup would recolour the accessory as well, so
those colours are split with a frame-local Y rule that follows the drawing code.
Rules are evaluated in order and take precedence over the plain groups.

Usage (from the project root, Python 3.10+ and Pillow required)::

    python addons/metro_npc_generator/tools/build_character_masks.py
    python addons/metro_npc_generator/tools/build_character_masks.py --check
    python addons/metro_npc_generator/tools/build_character_masks.py --preview /tmp/mask_qa

The script never modifies the original PNG files.  It writes only
``addons/metro_npc_generator/masks/<model>_mask.png``.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

try:
    from PIL import Image, ImageDraw
except ImportError:  # pragma: no cover - explicit message for the user
    print("Pillow is required: python -m pip install Pillow", file=sys.stderr)
    raise SystemExit(2)


ADDON_ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ADDON_ROOT.parents[1]
MASK_DIR = ADDON_ROOT / "masks"
CHARACTERS_DIR = PROJECT_ROOT / "assets" / "characters"

SKIN = "#936759 #B07C62 #CE9C75 #E9BA88 #F4D2A0 #C68070"


@dataclass
class ModelMask:
    model_id: str
    source: str
    skin: str
    upper: str
    lower: str
    # (colors, region, y_min, y_max) - y is measured inside the 64 px cell
    rules: list[tuple[str, str, int, int]] = field(default_factory=list)


MODELS: dict[str, ModelMask] = {
    "mysterious_passenger": ModelMask("mysterious_passenger", "mysterious_passenger/mysterious_passenger_spritesheet.png", skin=SKIN, upper='#43343F #57404A #715056 #775448', lower='', rules=[('#34454E #405A61 #54777B', 'lower', 44, 63)]),
    "notebook_passenger": ModelMask("notebook_passenger", "notebook_passenger/notebook_passenger_spritesheet.png", skin=SKIN, upper='#766047 #99733E #B38A47 #D0A751', lower='#43343F #57404A #715056', rules=[]),
    "witness": ModelMask("witness", "witness/witness_spritesheet.png", skin=SKIN, upper='#394857 #465665 #586F7C #778C94', lower='#43343F #57404A', rules=[]),

    "baby": ModelMask(
        "baby",
        "baby/baby_spritesheet.png",
        skin=SKIN,
        # Quilted jacket: scarf_* colours of the shared palette.
        upper="#B35A58 #933F4B #CB7669 #743747 #542E48",
        # Leggings: the legs are drawn with blouse_light / skirt_* colours.
        lower="#715056 #57404A #88634E",
    ),
    "schoolboy": ModelMask(
        "schoolboy",
        "schoolboy/schoolboy_spritesheet.png",
        skin=SKIN,
        upper="#34454E #405A61 #54777B #74A09A",
        lower="#43343F #4E3B47 #715056",
    ),
    "student": ModelMask(
        "student",
        "student/student_spritesheet.png",
        skin=SKIN,
        upper="#743747 #A75048 #C66B50 #E99A65",
        # #34454E is both pants_dark and headphones_dark.
        lower="#405A61 #54777B",
        rules=[
            # skin highlight is also used for the shoe highlight
            ("#F4D2A0", "skin", 0, 32),
            ("#34454E", "lower", 36, 63),
        ],
    ),
    "crowd": ModelMask(
        "crowd",
        "crowd/crowd_spritesheet.png",
        skin=SKIN,
        upper="#766047 #A68C78 #C5AC87 #DDC59E #4E3B47",
        # #715056 is the coat collar (upper) and pants_light (lower).
        lower="#43343F #57404A",
        rules=[
            ("#715056", "upper", 0, 43),
            ("#715056", "lower", 44, 63),
        ],
    ),
    "babushka": ModelMask(
        "babushka",
        "babushka/babushka_atlas.png",
        skin=SKIN,
        # Knitted cardigan (knit_* group of palette.gpl).
        upper="#766047 #96733E #B68B42 #D4AA53 #E7C474",
        # Skirt group.  Tights, boots and the headscarf stay untouched.
        lower="#43343F #57404A #705044 #88634E",
    ),
    "couple": ModelMask(
        "couple",
        "couple/couple_spritesheet.png",
        skin=SKIN,
        # Wine coat of the first partner plus the teal coat of the second one.
        upper="#542E48 #743747 #933F4B #B35A58",
        # Trousers of the teal partner.
        lower="#43343F #4E3B47 #715056",
        rules=[
            # The teal coat and the denim trousers share the same palette.
            # Above the hem it is the coat, below it is the denim leg.
            ("#34454E #405A61 #54777B #74A09A", "upper", 0, 45),
            ("#34454E #405A61 #54777B", "lower", 46, 63),
        ],
    ),
}


def parse_colors(spec: str) -> set[tuple[int, int, int]]:
    colors: set[tuple[int, int, int]] = set()
    for token in spec.split():
        token = token.strip().lstrip("#")
        if not token:
            continue
        if len(token) != 6:
            raise ValueError(f"not a #RRGGBB colour: {token}")
        colors.add((int(token[0:2], 16), int(token[2:4], 16), int(token[4:6], 16)))
    return colors


def build_mask(model: ModelMask, cell_height: int = 64) -> tuple[Image.Image, dict]:
    source_path = CHARACTERS_DIR / model.source
    if not source_path.is_file():
        raise FileNotFoundError(source_path)
    source = Image.open(source_path).convert("RGBA")
    width, height = source.size
    mask = Image.new("RGB", (width, height), (0, 0, 0))
    mask_px = mask.load()
    src_px = source.load()

    plain = {
        "skin": parse_colors(model.skin),
        "upper": parse_colors(model.upper),
        "lower": parse_colors(model.lower),
    }
    rules = [
        (parse_colors(colors), region, y_min, y_max)
        for colors, region, y_min, y_max in model.rules
    ]
    channel = {"skin": 0, "upper": 1, "lower": 2}
    counts = {"skin": 0, "upper": 0, "lower": 0, "untouched": 0}
    conflicts = 0
    source_colors: dict[tuple[int, int, int], int] = {}

    for y in range(height):
        local_y = y % cell_height
        for x in range(width):
            r, g, b, a = src_px[x, y]
            if a == 0:
                continue
            colour = (r, g, b)
            source_colors[colour] = source_colors.get(colour, 0) + 1
            region = None
            for colors, rule_region, y_min, y_max in rules:
                if colour in colors and y_min <= local_y <= y_max:
                    region = rule_region
                    break
            if region is None:
                for name, colors in plain.items():
                    if colour in colors:
                        if region is not None:
                            conflicts += 1
                        region = name
            if region is None:
                counts["untouched"] += 1
                continue
            lum = [0, 0, 0]
            lum[channel[region]] = 255
            mask_px[x, y] = tuple(lum)
            counts[region] += 1

    # Colours that are visible in the atlas but were not classified at all.
    # They are reported so a new asset can be adapted quickly.
    classified = set(plain["skin"]) | set(plain["upper"]) | set(plain["lower"])
    for colors, _region, _y0, _y1 in rules:
        classified |= colors
    unclassified = sorted(
        (colour, count) for colour, count in source_colors.items() if colour not in classified
    )
    report = {
        "model_id": model.model_id,
        "source": model.source,
        "mask": f"masks/{model.model_id}_mask.png",
        "size": [width, height],
        "counts": counts,
        "coverage": {
            key: round(counts[key] / max(1, width * height), 5) for key in counts
        },
        "conflicting_pixels": conflicts,
        "unclassified_colors": [
            {"hex": "#%02X%02X%02X" % colour, "pixels": count}
            for colour, count in unclassified
        ],
    }
    return mask, report


def preview_sheet(model: ModelMask, source: Image.Image, mask: Image.Image, out_dir: Path) -> Path:
    """Write a x4 overlay of the first idle frame for visual QA."""
    cell = 64
    frame = source.crop((0, 0, cell, cell)).resize((cell * 6, cell * 6), Image.NEAREST)
    mask_frame = mask.crop((0, 0, cell, cell)).resize((cell * 6, cell * 6), Image.NEAREST)
    overlay = Image.new("RGBA", frame.size, (26, 28, 34, 255))
    overlay.alpha_composite(frame)
    tinted = Image.new("RGBA", frame.size, (0, 0, 0, 0))
    tp = tinted.load()
    mp = mask_frame.load()
    tint = ((255, 70, 70), (70, 255, 120), (80, 140, 255))
    for y in range(frame.size[1]):
        for x in range(frame.size[0]):
            r, g, b = mp[x, y][:3]
            if r:
                tp[x, y] = (*tint[0], 150)
            elif g:
                tp[x, y] = (*tint[1], 150)
            elif b:
                tp[x, y] = (*tint[2], 150)
    overlay.alpha_composite(tinted)
    sheet = Image.new("RGBA", (frame.size[0] * 2 + 12, frame.size[1] + 36), (26, 28, 34, 255))
    draw = ImageDraw.Draw(sheet)
    sheet.alpha_composite(frame, (0, 36))
    sheet.alpha_composite(overlay, (frame.size[0] + 12, 36))
    sheet.alpha_composite(
        Image.new("RGBA", (frame.size[0], 0)), (0, 0)
    )  # keep alpha channel simple
    draw.text((6, 10), f"{model.model_id}: original / mask overlay (R skin, G upper, B lower)", fill=(230, 230, 230, 255))
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"{model.model_id}_mask_qa.png"
    sheet.convert("RGB").save(path)
    return path


def check_mask(model: ModelMask) -> dict:
    mask_path = MASK_DIR / f"{model.model_id}_mask.png"
    source_path = CHARACTERS_DIR / model.source
    if not mask_path.is_file():
        raise FileNotFoundError(mask_path)
    mask = Image.open(mask_path).convert("RGB")
    source = Image.open(source_path).convert("RGBA")
    report = {"model_id": model.model_id, "ok": True, "errors": []}
    if mask.size != source.size:
        report["ok"] = False
        report["errors"].append(f"mask size {mask.size} != atlas size {source.size}")
    overlap = 0
    skin = upper = lower = untouched = 0
    mp = mask.load()
    sp = source.load()
    for y in range(mask.size[1]):
        for x in range(mask.size[0]):
            r, g, b = mp[x, y]
            if (1 if r else 0) + (1 if g else 0) + (1 if b else 0) > 1:
                overlap += 1
            if sp[x, y][3] == 0:
                if r or g or b:
                    report["errors"].append("mask covers a transparent pixel")
                    report["ok"] = False
                    break
            if r:
                skin += 1
            elif g:
                upper += 1
            elif b:
                lower += 1
            else:
                untouched += 1
    if overlap:
        report["ok"] = False
        report["errors"].append(f"{overlap} pixels use more than one channel")
    total_opaque = skin + upper + lower + untouched
    report["skin_pixels"] = skin
    report["upper_pixels"] = upper
    report["lower_pixels"] = lower
    report["untouched_pixels"] = untouched
    report["region_share"] = {
        "skin": round(skin / max(1, total_opaque), 4),
        "upper": round(upper / max(1, total_opaque), 4),
        "lower": round(lower / max(1, total_opaque), 4),
    }
    if skin == 0:
        report["ok"] = False
        report["errors"].append("empty skin channel")
    if upper == 0:
        report["ok"] = False
        report["errors"].append("empty upper channel")
    if lower == 0:
        report["ok"] = False
        report["errors"].append("empty lower channel")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--model", action="append", choices=sorted(MODELS), help="limit to one or more models")
    parser.add_argument("--check", action="store_true", help="validate existing masks only")
    parser.add_argument("--preview", type=Path, help="write x6 QA overlays into this directory")
    parser.add_argument("--report", type=Path, help="write a JSON report")
    args = parser.parse_args(argv)

    selected = args.model or sorted(MODELS)
    reports = []
    failures = 0
    for model_id in selected:
        model = MODELS[model_id]
        if args.check:
            report = check_mask(model)
        else:
            mask, report = build_mask(model)
            if not args.preview:
                MASK_DIR.mkdir(parents=True, exist_ok=True)
                path = MASK_DIR / f"{model.model_id}_mask.png"
                mask.save(path, optimize=True)
                report["written"] = str(path.relative_to(PROJECT_ROOT)).replace("\\", "/")
            else:
                source = Image.open(CHARACTERS_DIR / model.source).convert("RGBA")
                report["preview"] = str(
                    preview_sheet(model, source, mask, args.preview)
                )
        reports.append(report)
        ok = report.get("ok", True) and not report.get("conflicting_pixels")
        failures += 0 if ok else 1
        print(
            "%s: skin=%d upper=%d lower=%d untouched=%d conflicts=%d"
            % (
                model_id,
                report.get("counts", report).get("skin", report.get("skin_pixels", 0)),
                report.get("counts", report).get("upper", report.get("upper_pixels", 0)),
                report.get("counts", report).get("lower", report.get("lower_pixels", 0)),
                report.get("counts", report).get("untouched", report.get("untouched_pixels", 0)),
                report.get("conflicting_pixels", 0),
            )
        )
        for error in report.get("errors", []):
            print(f"  error: {error}")

    if args.report:
        args.report.write_text(json.dumps(reports, indent=2), encoding="utf-8")
    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())
