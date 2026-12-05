# Raiymbek Batyr — Almaty metro station

A self-contained, game-ready glTF 2.0 environment for Godot 4: a long island-platform
hall with a cream barrel vault, carved sand-beige ribs, travertine pillars, a polished
diamond/checker granite floor, two exits and a warm mural end wall. Built for a calm,
slightly nostalgic stylised look — no people, no train, no text, no logos, no dirt.

**Deliverable:** [`raiymbek_batyr_station.glb`](raiymbek_batyr_station.glb) — 5.59 MB,
**30,642 triangles drawn** (13,502 unique mesh triangles), meters, Y up, origin at the
platform centre (floor at `y = 0`, hall along Z).

![hall preview](previews/view_hall.png)

## Quick start in Godot 4

1. The folder already sits inside the `train3dasset` Godot project; open the project and
   let it import (tested with **Godot 4.7.2**).
2. Drag `raiymbek_batyr_station.glb` into a scene. The imported scene root is
   `RaiymbekBatyrStation` and contains the nine required nodes as direct children.
3. Add a `CharacterBody3D` with a capsule at `y ≈ 0.9`. The baked collision bodies are
   imported automatically from the `-col` nodes (9 `StaticBody3D`, 9 shapes).
4. Add a `WorldEnvironment` and optionally a `ReflectionProbe` / SDFGI. The level ships
   with **no punctual lights**: the warm/cool look is carried by emissive fixture
   geometry, soft reflection cards, and the texture work. Enable **Glow** for the ceiling
   strips and screens, and SSAO for the rib relief.
5. Optional emergency preset: attach [`station_lighting.gd`](station_lighting.gd) to the
   station root and switch `preset` to `Emergency` in the inspector. It hides the main
   fixtures, dims the brass lamp bulbs and raises the red ceiling lamps.

## Layout

| | |
|---|---|
| Hall interior | 14.0 m wide (`x = ±7.0`), 80 m long (`z = ±40`), barrel vault crown 7.0 m |
| Platform | 8.4 m wide island (`x = ±4.2`), walkable floor at `y = 0` |
| Track pits | 2.8 m wide each side, floor at `y = -1.2`; rail centres `x = ±5.6`, gauge 1.524 m |
| Train stop zone | `z = -35 … +35` (70 m) left clear on both tracks; rail top ≈ `y = -0.86` |
| Ribs | 21 arches on a 4 m pitch, springing at 3.2 m, crown at 7.0 m |
| Pillars | 8 travertine pillars on an 8 m pitch at `z = -28, -20, -12, -4, 4, 12, 20, 28` |
| Exits | +Z end: escalator at `x = -3.0`, staircase at `x = +3.0`, rising 3.4 m into short tunnels |
| Mural end | -Z end wall, mural, glowing blue screen and the small distant pillar |

The hall has **two distinct ends**: the mural/end wall at `-Z`, and the two exits at `+Z`
(the only layout that gives both exits a walkable run over the 80 m length).

## Node tree

In the GLB the nine names below are scene roots. On import Godot wraps them in the
`RaiymbekBatyrStation` scene root.

```
RaiymbekBatyrStation
├── Floor                 MeshInstance3D
├── Vault                 MeshInstance3D
├── Ribs                  Node3D — Rib_01 … Rib_21 (instances of SM_Rib)
├── Walls                 MeshInstance3D
├── Pillars               Node3D — Pillar_01 … Pillar_08 (instances of SM_Pillar)
│                         + SmallEndPillar (SM_SmallPillar)
├── TrackPit              MeshInstance3D
├── Props                 Node3D
│   ├── Benches           4 instances of SM_Bench
│   ├── TrashBins         6 instances of SM_Bin
│   ├── WallLamps         34 instances of SM_WallLamp
│   ├── WetFloorSigns     3 instances of SM_WetSign
│   ├── HandrailPoles     6 instances of SM_HandrailPole
│   └── CeilingGrabBars   4 instances of SM_GrabBar
├── Lights                Node3D (emissive fixture meshes, no Light3D nodes)
│   ├── CeilingStrips
│   ├── EndScreen
│   ├── MuralWashers
│   ├── TunnelLights
│   ├── WallLampGlows
│   ├── FloorSheen
│   └── EmergencyLamps    14 red ceiling lamps (instances of SM_EmergencyLamp)
└── Collision             Node3D — nine `*-col` children
    PlatformFloor-col, PitFloor-col, EdgeGuard-col, SideWalls-col, EndWalls-col,
    Pillars-col, PillarBenches-col, Exits-col, Props-col
```

`Ribs` and `Pillars` are deliberately groups of instances, so a rib or pillar can be
reused, moved or duplicated without touching the baked hall. All props under `Props`
are shared meshes; duplicating a node gives another free instance. The train-interior
handrail poles and ceiling grab bars are already built as reusable props and can be
reparented into a train scene.

## Materials and atlases

Two shared hand-painted texture sets, embedded in the GLB (PNG, no external files):

| Set | Base colour | Normal | ORM | Emissive |
|---|---|---|---|---|
| Architecture (2048²) | `architecture_basecolor.png` | `architecture_normal.png` | `architecture_orm.png` | `architecture_emissive.png` |
| Props (1024²) | `props_basecolor.png` | `props_normal.png` | `props_orm.png` | `props_emissive.png` |

Six materials: `Architecture_Atlas`, `Architecture_Light_Emissive`,
`Floor_Reflection_Decal` (transparent emissive cards), `Emergency_Red`, `Props_Atlas`,
`Collision_Invisible` (unlit, alpha 0). The GLB uses the
`KHR_materials_emissive_strength` and `KHR_materials_unlit` extensions.

The atlas cells (ribs, wall panels, cornice, travertine, marble, mural, floor, screens,
props) are defined in [`tools/atlas.py`](tools/atlas.py). Run it to repaint them; see
`previews/atlas_preview.png` and the `tex_*.png` crops for the layout.

## Collision

Simple box/ramp proxies under `Collision`, named with the Godot `-col` suffix:

- platform slab (top at `y = 0`), pit floors at `-1.2`, outer walls, end walls;
- 1.2 m invisible guards along both platform edges (so the player cannot fall into the pits);
- pillar shafts and built-in benches; loose benches and bins;
- sloped ramp collision for both exits and the tunnel floors.

Godot strips the suffix on import and builds a `StaticBody3D` + `CollisionShape3D` for each
group. The collision meshes are invisible in-game (alpha 0 material). To let the player
fall into the pits, delete `EdgeGuard-col`; to walk on the tracks, lower the player or edit
`TrackPit-col`.

## Lighting and the emergency preset

The station is authored as **baked-style lighting without lightmaps**:

- long emissive ceiling strips in real coffer openings, glowing end screen, mural wash cards;
- warm brass wall lamps with small emissive bulbs and soft glow cards;
- transparent floor-sheen cards under the ceiling strips for the polished-granite reflection;
- red emergency lamps along the vault.

Everything is geometry + emissive/transparent materials, so the file stays engine-agnostic
and cheap. For a true baked look in Godot, add a second UV set (`Mesh > Create UV2`) and
bake, or use SDFGI/SSAO + a ReflectionProbe. The GLB intentionally contains **no Light3D
nodes**; add punctual lights only if your gameplay needs them.

`station_lighting.gd` (optional):

- `Normal` — all main groups visible, emergency lamps dimmed;
- `Emergency` — hides `CeilingStrips`, `EndScreen`, `MuralWashers`, `TunnelLights`,
  `WallLampGlows`, `FloorSheen`; darkens the wall-lamp bulbs; raises `EmergencyLamps` to a
  strong red glow.
- It does not touch the `WorldEnvironment`; lower ambient/fog yourself for a full blackout.

## Train placement

The 70 m stop zone is empty. Centre a car on `x = ±5.6` with its floor at platform level
(`y ≈ 0`); the rail top is at `y ≈ -0.86`, the pit floor at `-1.2`, and the platform edge
at `x = ±4.2`. A 2.7 m-wide car leaves a small platform gap at `x = ±4.25`. The existing
`metro_train_4cars.glb` in this project can be used, but check its own origin/scale before
snapping it to the rails.

## Regenerating

Requirements: Python 3.11+ and **numpy** only (the PNG writer and glTF writer are custom;
no Blender, no Pillow).

```bash
cd train3dasset
python3 -m venv .venv
.venv/bin/pip install numpy
.venv/bin/python metro_station_raiymbek/tools/atlas.py
.venv/bin/python metro_station_raiymbek/tools/build_station.py
.venv/bin/python metro_station_raiymbek/tools/render_preview.py
godot --headless --path . --editor --quit
godot --headless --path . --script metro_station_raiymbek/tools/validate_import.gd
```

On Windows use `.venv\Scripts\python.exe` and `.venv\Scripts\pip.exe`.

`atlas.py` paints the eight maps, `build_station.py` builds the geometry/node tree and
exports the GLB, `render_preview.py` writes the software renders in `previews/`, and
`validate_import.gd` loads the GLB in Godot and checks the node tree and collision.

## Validation performed

- GLB magic/version: glTF 2.0, 5.59 MB, 8 embedded images, 6 materials.
- Nine required scene roots: `Floor`, `Vault`, `Ribs`, `Walls`, `Pillars`, `TrackPit`,
  `Props`, `Lights`, `Collision`.
-  Godot 4.7.2 headless import: no import errors; 120 mesh instances; 9 `StaticBody3D` and
  9 `CollisionShape3D`; all required names present under the scene root.
- Triangle budget: 30,642 drawn / 13,502 unique — well under the 150k limit.
- Bounds: X 14.70 m (including collision), Y 9.43 m (including exit tunnels),
  Z 88.95 m (hall plus tunnels); hall interior 80 m.
- No people, train mesh, text, letters, logos, rubbish or dirt in the geometry/atlases.

## Notes / limitations

- The software previews are a diagnostic rasterizer, not Godot's renderer; in-engine colour,
  glow and reflections will differ. There are no in-engine screenshots in this package.
- Lighting is emissive/decal-based, not actual baked lightmaps (no UV2). Bake in Godot if
  you need lightmap bounce.
- The two exits end in short capped tunnels; there is no street-level station.
- The collision is deliberately simple; stairs are ramps, and props use boxes.
- The route maps are blank by design; add UI/text at runtime if needed.
- The wall-lamp glow cards are part of `Lights/WallLampGlows` (one merged mesh); the lamp
  fixtures themselves are individual `Props/WallLamps` instances.
