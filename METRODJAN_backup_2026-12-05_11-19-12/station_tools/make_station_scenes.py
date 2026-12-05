#!/usr/bin/env python3
"""Build the Godot .tscn wrapper for every station_maps/<slug>/<slug>.glb."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VISUAL_MAPS = {
    "zhibek": "res://station_maps/zhibek/zhibek_textured.glb",
}
# A tighter camera opening keeps the low blue vault in view.
NEAR_FADE_DISTANCES = {"baiqonyr": 3.2}

STATIONS = {
    "raiymbek": ("Райымбек батыра", 0),
    "zhibek": ("Жибек жолы", 1),
    "almaly": ("Алмалы", 2),
    "abay": ("Абая", 3),
    "baiqonyr": ("Байконыр", 4),
    "auezov": ("Театр имени М. Ауэзова", 5),
    "alatau": ("Алатау", 6),
    "sairan": ("Сайран", 7),
    "moskva": ("Москва", 8),
    "saryarqa": ("Сарыарка", 9),
    "bauyrjan": ("Бауыржан Момышулы", 10),
    "qalqaman": ("Калкаман", 11),
}

for slug, (display, route_index) in STATIONS.items():
    folder = ROOT / "station_maps" / slug
    meta_path = folder / f"{slug}.json"
    if not meta_path.exists():
        print("skip", slug)
        continue
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    norm = meta.get("normalization")
    if norm is None:
        smin, smax = meta["bounds_blender_min"], meta["bounds_blender_max"]
        gmin = (smin[0], smin[2], -smax[1])
        gmax = (smax[0], smax[2], -smin[1])
        long_x = abs(smax[0] - smin[0]) >= abs(smax[1] - smin[1])
        spawn = meta["godot_spawn"]
        angle = 0.0
        translation = [0.0, 0.0, 0.0]
        cut_x = (gmin[0] + gmax[0]) * 0.5
        lamp_y = max(spawn[1] + 4.2, 4.2)
        center_x = (gmin[0] + gmax[0]) * 0.5
        lamps = []
        for t in (0.16, 0.38, 0.62, 0.84):
            if long_x:
                lamps.append((gmin[0] + (gmax[0] - gmin[0]) * t, lamp_y, (gmin[2] + gmax[2]) * 0.5))
            else:
                lamps.append((center_x, lamp_y, gmin[2] + (gmax[2] - gmin[2]) * t))
    else:
        angle = float(norm["rotation_y_deg"])
        translation = norm["translation"]
        spawn = norm["spawn"]
        cut_x = norm["cut_x"]
        lamp_y = norm["floor_y"] + 4.2
        lamps = []
        center_x = cut_x
        for t in (-0.39, -0.13, 0.13, 0.39):
            lamps.append((center_x, lamp_y, norm["platform_length"] * t))

    lines = [
        f"[gd_scene load_steps={5 if slug in VISUAL_MAPS else 4} format=3]",
        "",
        f'[ext_resource type="PackedScene" path="res://station_maps/{slug}/{slug}.glb" id="1_map"]',
        '[ext_resource type="Script" path="res://station_tools/station_map.gd" id="2_map"]',
    ]
    if slug in VISUAL_MAPS:
        lines.append(f'[ext_resource type="PackedScene" path="{VISUAL_MAPS[slug]}" id="3_visual"]')
    lines += [
        "",
        '[sub_resource type="Environment" id="Environment_station"]',
        "background_mode = 1",
        "background_color = Color(0.006, 0.008, 0.012, 1)",
        "ambient_light_source = 2",
        "ambient_light_color = Color(0.55, 0.52, 0.48, 1)",
        "ambient_light_energy = 0.52",
        "tonemap_mode = 3",
        "glow_enabled = true",
        "glow_intensity = 0.35",
        "fog_enabled = true",
        "fog_light_color = Color(0.18, 0.20, 0.24, 1)",
        "fog_density = 0.004",
        "",
        '[node name="StationMap" type="Node3D"]',
        'script = ExtResource("2_map")',
        f'slug = "{slug}"',
        f'display_name = "{display}"',
        f"route_index = {route_index}",
        "platform_edge_x = %.3f" % (norm["platform_edge_x"] if norm else -1.45),
        "floor_y = %.3f" % (norm["floor_y"] if norm else 1.1),
        "cut_x = %.3f" % cut_x,
    ]
    if slug in NEAR_FADE_DISTANCES:
        lines.append("camera_near_fade_distance = %.3f" % NEAR_FADE_DISTANCES[slug])
    lines += [
        "platform_width = %.3f" % (norm["platform_width"] if norm else 8.4),
        "platform_length = %.3f" % (norm["platform_length"] if norm else 80.0),
        "normalized_for_train = %s" % ("true" if norm else "false"),
        'player_spawn = NodePath("PlayerSpawn")',
        "",
        '[node name="Map" parent="." instance=ExtResource("1_map")]',
        "position = Vector3(%.6f, %.6f, %.6f)" % (translation[0], translation[1], translation[2]),
        "rotation_degrees = Vector3(0, %.1f, 0)" % angle,
        "",
    ]
    if slug in VISUAL_MAPS:
        lines += [
            '[node name="Visual" parent="." instance=ExtResource("3_visual")]',
            "position = Vector3(%.6f, %.6f, %.6f)" % (translation[0], translation[1], translation[2]),
            "rotation_degrees = Vector3(0, %.1f, 0)" % angle,
            "",
        ]
    if slug == "qalqaman":
        # The textured granite and concrete bed have the same dimensions and position.
        lines += ['[node name="Platform_FloorBed" parent="Map"]', 'visible = false', '']
    lines += [
        '[node name="PlayerSpawn" type="Marker3D" parent="."]',
        "position = Vector3(%.6f, %.6f, %.6f)" % (spawn[0], spawn[1], spawn[2]),
        "",
        '[node name="WorldEnvironment" type="WorldEnvironment" parent="."]',
        'environment = SubResource("Environment_station")',
        "",
        '[node name="Fill" type="DirectionalLight3D" parent="."]',
        "rotation_degrees = Vector3(-55, -25, 0)",
        "light_energy = 0.35",
        "shadow_enabled = false",
        "",
    ]
    for i, (x, y, z) in enumerate(lamps, 1):
        lines += [
            f'[node name="Lamp{i}" type="OmniLight3D" parent="."]',
            "position = Vector3(%.6f, %.6f, %.6f)" % (x, y, z),
            "light_color = Color(1, 0.86, 0.68, 1)",
            "light_energy = 1.15",
            "omni_range = 34.0",
            "shadow_enabled = false",
            "",
        ]
    if slug == "qalqaman":
        lines += ['[editable path="Map"]', '']
    (folder / f"{slug}.tscn").write_text("\n".join(lines), encoding="utf-8")
    print("wrote", slug, "spawn", spawn)
