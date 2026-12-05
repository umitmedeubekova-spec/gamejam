# Station maps (Godot-ready)

Each folder contains:

- `<slug>.glb` — the station geometry with baked-in collision proxies and a
  `PlayerSpawn` marker;
- `<slug>.tscn` — a standalone Godot map scene (`StationMap`) with lighting and
  environment setup;
- `<slug>.json` — source path, bounds, spawn point and collision statistics;
- `build.log` — Blender export log.

The `manifest.json` lists all 12 stations in the route order used by the game.
Every map is normalised to the train:

- platform edge on the train side: **x = -1.45 m**;
- platform floor: **y = 1.10 m**;
- station long axis: **Z**, centred on the train;
- scale: **1:1**, no fake stretching;
- `build_station_map.py` exports with `use_visible`/`use_renderable`, so boolean
  helpers (`Cutter_*`, `CutTunnel_*`) that sit in the station scene with
  `hide_render` set never reach the GLB — Baiqonyr used to ship six of them and
  the whole central hall was the inside of a grey box;
- `cut_x` removes the near half of the upper hall for the follow camera, and
  `cut_keep_height` says how much of that half survives above the floor: 0.25 m
  by default, 4.6 m for Zhibek, 5.1 m for Almaly and 4.5 m for Abay, whose
  camera-side pylons and arches otherwise end as knee-high dado stubs;
- Baiqonyr is the exception: its whole hall is kept (`cut_keep_height = 10 m`),
  because the follow camera sits inside the vault and looks down at the
  platform. Its blue arch portal and white pylon shells are the station's look,
  and cutting them turned the hall into a bare blue floor. It also uses a small
  proximity radius (`camera_near_fade_distance = 3.2 m`) so only the end-wall
  slabs right next to the lens are cut out;
- every loaded hall's collision bodies join the camera-wall layer, so the
  follow camera is pushed out of station-map walls instead of walking inside
  them and showing a black screen;
- `PlayerSpawn`: **(-2.95, 1.15, 0)**, 1.5 m back from the platform edge.

The game now swaps `station_maps/<slug>/<slug>.tscn` at each route stop. The
Raiymbek station keeps its original static scene at level 0; other stops load
their normalised map, enable its floor/column/stair collision and disable the
old platform collision. The map's train-side edge guards are removed so the
player can step between the carriage and the platform.

Zhibek Zholy additionally rebuilds a 32-person platform crowd near the track
edge and enables platform boarding, so it behaves like Raiymbek. It also uses
the original textured `zhibek_textured.glb` export as a `Visual` child, while
this folder's `<slug>.glb` supplies the collision/floor. Later maps currently
provide the visual hall and collision only.

## Collision layout

- Every reachable solid mesh in the Blender source is duplicated as a hidden
  `<name>-col` node. Godot imports each one as a `StaticBody3D` with a baked
  concave mesh shape.
- The walkable platform is also covered by an exact collision copy of the
  platform slab.
- Invisible **1.2 m edge guards** are built along the platform edges so the
  player cannot fall into the track pit.
- A **pit floor** collision box sits at the lowest geometry of the station.
- `PlayerSpawn` is placed on open floor, clear of benches, pylons and lift
  cores.

## Rebuild a map

```bash
cd train3dasset

blender -b "../station/<folder>/<file>.blend" \
  --python station_tools/build_station_map.py -- \
  "$PWD/station_maps/<slug>" <slug>

python3 station_tools/make_station_scenes.py
godot --headless --path . --import
```

`station_tools/validate_station_maps.gd` loads every map and checks that:

- collision bodies and shapes exist,
- the spawn is on/above the floor,
- a `CharacterBody3D` capsule actually lands on the platform.

Current result: **12/12 maps pass**, no failures. The check also raycasts at
x = -1.5 m and confirms the platform edge is at y ≈ 1.10 m for every station.
The detailed log is in `validation_report.txt`.

## Note on materials

Stations that already used image textures (Auezov, Moskva, Sairan, Saryarqa,
Raiymbek) keep them in the GLB. Procedural Blender shaders (noise, wave, brick)
cannot go into glTF at all: such a material is exported with no base colour and
reads as bare white plaster.

Six stations are baked already:

| station | what was baked | result |
|---|---|---|
| Almaly | marble and tile (`build_material_textures()`) | 12 textured materials instead of 6 |
| Abay | pylon/capital marble, bronze, limestone mural (`save_material_textures()`) | 101 textured materials instead of 0; its floor, frieze and tactile PNGs were missing from `textures/`, so the old GLB carried no textures at all |
| Baiqonyr | blue/white panels, passage lining, vaults, granite floor, LED wall (`bake_textures.py`) | 18 textured materials and one emissive video wall instead of 0; 20 materials used to export with no base colour at all |
| Alatau | white and green marble, granite floor, ceramic tiles (`bake_textures.py`) | 7 textured materials instead of 0, and the 459 meshes got their first UVs (only 2 had any) |
| Auezov | limestone walls, light stone, granite floor (`bake_textures.py`) | 9 textured materials instead of 6; the mosaic, frieze, rosettes and floor ornament were already images and keep their UVs byte for byte |
| Sairan | concrete, five floor finishes, tactile strip, ceiling beam (`bake_textures.py`) | 48 textured materials instead of 42 and no material left without a base colour; 46 primitives that already had images but no UVs finally sample them |

Baked materials get box-projected UVs (`assign_baked_uvs()`), so one image tile
is one fixed number of metres on every mesh. An already authored `.blend` can be
patched without a full rebuild — `apply_baked_textures.py` sits next to each
station source:

```bash
cd station/almaly_station   # or station/abay_station, station/baiqonyr_station,
                            # station/alatau_station, station/auezov_station,
                            # station/sairan_station
blender -b <slug>_station.blend --python apply_baked_textures.py
```

Baiqonyr is the one where all eight images share a single 1.5 m repeat, so its
metric UVs can be divided once per mesh even when a shell carries two families
(lining inside, track ceiling outside). The video wall is the exception: its UVs
were world coordinates, so they are normalised onto the 5.0 x 2.8 m screen and
the gradient is one image for the whole wall.

Alatau is the other extreme: its procedural materials used **object** coordinates
with `Mapping` nodes (rotation, scale), and the scene had UVs on two meshes out
of 459, so the bake also hands out box-projected UVs in world space per face
normal, divided by the 1.2 m tile. A mesh carrying two families therefore needs
no second UV layer.

Almaly's tunnel portals were modelled 1.15 m off the train's axis (to the
outside of the track), so the train grazed the portal wall and looked like it
was passing beside the opening. The tunnel vault, walls and floor and the
matching end-wall openings were shifted 1.15 m inward; the portal opening is
now centred on the train (interior `x = -2.3 .. 2.3`, train body
`x = -1.35 .. 1.35`).

Auezov needed a second UV set rather than a rewritten one: 52 meshes (rosettes,
spandrels) carry both stone and their own 0..1 image, so the stone materials
sample the extra `UV_Stone` layer (box projection in world space) and everything
else stays on `TEXCOORD_0`.

Sairan had the opposite hole: the images were fine, but part of the meshes had no
UVs at all (the build never passed `uv_span`), so they sampled pixel (0, 0) and
read as flat colour. Its bake also fills those UVs and spreads screen images
0..1 over the LED faces. The redundant copies of `dark_brown`, `wall_cream` and
`floor_cream` (28 images, 18 MB) were dropped from the `.blend` — the exporter
already collapsed them, so this only trims the source file.

Bauyrjan and Qalqaman now use seamless albedo tiles baked from their source Blender
materials. The bake covers the main granite, marble, travertine, cladding and
wood finishes. The same tool repairs missing texture coordinates on the Moskva
lift displays and the Saryarqa vault. It stages the GLBs with the original
topology and collision. Run `station_tools/bake_procedural_station_materials.py`
in background Blender with the source station folder and a staging directory
after `--`.
