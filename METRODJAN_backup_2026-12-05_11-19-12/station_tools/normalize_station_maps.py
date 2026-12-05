#!/usr/bin/env python3
"""Compute the transform that puts every station against the game's train.

Target frame, identical to the running game:
  - train centreline and floor: x = 0, y = 1.10;
  - platform edge on the train side: x = -1.45;
  - station long axis: Z, centred on the train's z = 0;
  - all models remain at real-world 1:1 scale.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLATFORM_EDGE_X = -1.45
TRAIN_FLOOR_Y = 1.10

SLAB_RE = re.compile(
    r"SLAB\s+(\S+)\s+<Vector \(([^)]+)\)>\s+<Vector \(([^)]+)\)>"
)

# Raiymbek's source .blend is not in the station/ folder; its game-ready GLB has
# a known 8.4 m island platform along Z.
RAIYMBEK = {
    "name": "Platform",
    "mn": (-4.2, 0.0, -40.0),
    "mx": (4.2, 0.0, 40.0),
    "blender": False,
}


def parse_vec(text):
    return tuple(float(v.strip()) for v in text.split(","))


def godot_bounds(mn, mx, blender=True):
    if blender:
        # Blender (x, y, z) -> Godot (x, z, -y)
        return (
            (mn[0], mn[2], -mx[1]),
            (mx[0], mx[2], -mn[1]),
        )
    return (mn, mx)


def rotate_y(point, degrees):
    x, y, z = point
    if degrees == 90:
        return (z, y, -x)
    if degrees == -90:
        return (-z, y, x)
    return point


def rotate_bounds(mn, mx, degrees):
    corners = [
        rotate_y((x, y, z), degrees)
        for x in (mn[0], mx[0])
        for y in (mn[1], mx[1])
        for z in (mn[2], mx[2])
    ]
    return (
        (min(p[0] for p in corners), min(p[1] for p in corners), min(p[2] for p in corners)),
        (max(p[0] for p in corners), max(p[1] for p in corners), max(p[2] for p in corners)),
    )


def platform_from_log(slug):
    log = ROOT / "station_maps" / slug / "build.log"
    if not log.exists():
        return None
    slabs = []
    for line in log.read_text(encoding="utf-8", errors="ignore").splitlines():
        m = SLAB_RE.search(line)
        if not m:
            continue
        slabs.append({
            "name": m.group(1),
            "mn": parse_vec(m.group(2)),
            "mx": parse_vec(m.group(3)),
            "blender": True,
        })
    if not slabs:
        return None
    if slug == "alatau":
        for slab in slabs:
            if "left" in slab["name"].lower():
                return slab
    return slabs[0]


def main():
    for folder in sorted((ROOT / "station_maps").iterdir()):
        if not folder.is_dir():
            continue
        slug = folder.name
        json_path = folder / f"{slug}.json"
        if not json_path.exists():
            continue
        meta = json.loads(json_path.read_text(encoding="utf-8"))
        slab = RAIYMBEK if slug == "raiymbek" else platform_from_log(slug)
        if slab is None:
            print("skip", slug, "no platform slab")
            continue
        gmn, gmx = godot_bounds(slab["mn"], slab["mx"], slab.get("blender", True))
        raw_dx = gmx[0] - gmn[0]
        raw_dz = gmx[2] - gmn[2]
        long_axis = "Z" if raw_dz >= raw_dx else "X"
        angle = 0 if long_axis == "Z" else 90
        rmn, rmx = rotate_bounds(gmn, gmx, angle)
        platform_source = slab["name"]
        if slug == "saryarqa":
            # The exported slab describes the central hall. The side strips
            # extend the passenger platform to the actual boarding edge.
            apron_width = 2.20
            apron_end = 3.80
            rmn = (rmn[0] - apron_width, rmn[1], rmn[2] - apron_end)
            rmx = (rmx[0] + apron_width, rmx[1], rmx[2] + apron_end)
            platform_source = "floor_central_slab + floor_side_strip_left/right"
        shift_x = PLATFORM_EDGE_X - rmx[0]
        shift_y = TRAIN_FLOOR_Y - gmx[1]
        shift_z = -((rmn[2] + rmx[2]) * 0.5)
        translation = (shift_x, shift_y, shift_z)

        spawn = meta["godot_spawn"]
        rs = rotate_y(spawn, angle)
        spawn_norm = [
            rs[0] + shift_x,
            rs[1] + shift_y,
            rs[2] + shift_z,
        ]
        # A standalone spawn near the train-side edge reads better than the
        # middle of a 20 m hall. Keep the original clear z, but sit it 1.5 m
        # back from the platform edge.
        spawn_norm[0] = max(-3.2, min(-2.0, PLATFORM_EDGE_X - 1.5))
        if slug == "saryarqa":
            spawn_norm[0] = PLATFORM_EDGE_X - apron_width * 0.5
        spawn_norm[1] = TRAIN_FLOOR_Y + 0.05

        # Keep a four-metre slice of the hall nearest the train. Cutting at the
        # platform centre removed so much of the wide halls that only a distant
        # untextured wall remained visible from the carriage.
        platform_center_x = (rmn[0] + rmx[0]) * 0.5 + shift_x
        cut_x = max(platform_center_x, PLATFORM_EDGE_X - 4.0)
        normalization = {
            "rotation_y_deg": angle,
            "translation": [shift_x, shift_y, shift_z],
            "platform_edge_x": PLATFORM_EDGE_X,
            "floor_y": TRAIN_FLOOR_Y,
            "cut_x": cut_x,
            "spawn": spawn_norm,
            "long_axis": "Z",
            "platform_width": rmx[0] - rmn[0],
            "platform_length": rmx[2] - rmn[2],
            "platform_source": platform_source,
            "scale": 1.0,
        }
        meta["normalization"] = normalization
        json_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
        print(slug, normalization)


if __name__ == "__main__":
    main()
