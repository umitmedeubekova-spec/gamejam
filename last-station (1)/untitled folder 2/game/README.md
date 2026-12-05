# Metro Pavilion — Godot menu

Godot 4.7 project using the pavilion from `../metro_pavilion.blend` as the menu
backdrop. Open `project.godot`, or run:

```
godot --path game
```

Requires Godot 4.7 (verified with 4.7.2). Earlier 4.x releases do not have
`Environment.TONE_MAPPER_AGX`, so `world.gd` fails to parse there.

## What is implemented

- The menu camera sits at the Blender camera transform exactly (position,
  orientation, 20 mm lens on a 36 mm sensor) and adds a continuous, low-amplitude
  handheld drift (layered sines, no random jitter).
- Button labels are white, bold, 5x7 bitmap text drawn at runtime
  (`scripts/pixel_font.gd`, `scripts/pixel_label.gd`). No font files, no
  antialiasing, no plate, outline, shadow or hover/press effect. The atlas
  includes the Cyrillic glyphs used by the `НЕИЗВЕСТНО` time label. The
  `METROJAN` signature sits near the top-right corner of the menu (48 px from
  the edges, scale 6) and is hidden during the descent.
- `START NEW GAME` opens the difficulty screen with the in-game clock time of
  each mode (`Difficulty.time_label`): `EASY 12:00`, `MEDIUM 7:00`,
  `HARD 18:00`, `IMPOSSIBLE НЕИЗВЕСТНО`, plus `BACK`. The colon in the clock
  blinks 0.5 s on / 0.5 s off like a digital watch (the space glyph has the
  same advance, so nothing shifts). Picking a mode does not move the camera: it
  only previews that mode's light and replaces the list with `MODE` / `TIME`,
  `START` and `QUIT`. The descent animation runs only
  after `START`; `QUIT` returns to the main menu (Esc goes back to the list).
  The choice is then saved and applied to the station in `scripts/world.gd`:
  - `EASY` — the daylight pavilion, with the kerb lamps dimmed to 35%.
  - `MEDIUM` — 7 AM: dark blue light, no direct sun, dense fog, a heavy,
    wind-blown blizzard (7000 flakes) and the kerb lamps fully lit.
  - `HARD` — evening (New Year): dusk gradient sky, a dim warm sun, dark
    ambient, light snow, and the `NewYearAtmosphere` layer: apartment windows
    lit in a random scatter (each window gets its own tint and brightness), the
    same for the distant panel blocks (drawn as MultiMesh batches), coloured
    garlands over the three shop windows, lamps under the canopy and four cars
    driving past with headlights (`scripts/new_year.gd`).
  - The street lamp posts (`scripts/street_lamps.gd`, four along the kerb plus
    the one on the facade) are built for every difficulty, so they no longer
    vanish outside `HARD`; they burn at full power in `MEDIUM`/`HARD`, at 35%
    in `EASY`, and are unlit in `IMPOSSIBLE`.
  - `IMPOSSIBLE` — no sun, no sky, no ambient light; only the lamp over the
    stair opening and the glow of the metro entrance below. The imported shop
    interiors (`Building_ShopGlow_*`) are hidden so their emission does not
    light up the shop windows.
- Every time the main menu loads it picks a new random atmosphere for the
  backdrop — `EASY`, `MEDIUM` or `HARD`, never the same twice in a row
  (`MENU_MODES` / `MenuState.menu_mode` in `menu.gd`). `IMPOSSIBLE` is left out
  so the menu never turns into a black screen. Backing out of the difficulty
  list restores that   same menu atmosphere; `ENTER LATEST GAME` switches to the
  atmosphere saved with that game before descending. The screen starts fading to black as the foot lands on the 1st stair
  and is fully black by the 3rd (`DARK_AT_STEP` in `menu_camera.gd`). It then
  stays completely black for 10 seconds (`BLACK_HOLD` in `menu.gd`). After
  `START NEW GAME` it slowly fades back into the main menu over 3 seconds
  (`MENU_FADE_IN`), while `ENTER LATEST GAME` loads `game.tscn`, which fades in
  where the save left off.
- `SETTINGS` opens a text-only settings page: camera shake and fullscreen. It
  persists to `user://settings.cfg`.
- `QUIT` closes the game.
- `ENTER LATEST GAME` is dimmed until a save exists. The save
  (`user://latest_game.cfg`) is written when a game starts and on Esc.
- The pavilion is under snow: a ~10 cm blanket with soft drifts, snow caps on
  the stair parapets, handrails, balcony slabs, roofs and the station sign. The
  cover is real geometry in `metro/snow.py`, so it survives the GLB export.
- Falling snow is `scripts/snow.gd` on the `Snow` node in `world.tscn`. It emits
  soft flakes from a box that follows the active camera, with flakes kept in
  world space so they do not drag when the camera moves. The same emitter
  serves the menu and the first-person scene; `world.gd` sets its density and
  speed per difficulty (2600 flakes on easy, 7000 wind-blown on medium, 3200
  on hard, 1200 on impossible). The emitter always allocates 7000 flakes and
  scales density with `amount_ratio`, so switching modes never calls `restart()`
  and the snowfall keeps falling instead of starting over.
- `game.tscn` is a small first-person placeholder (spawn at the bottom of the
  stairs with a flashlight, walk/look controls, Esc saves and returns to the
  menu). Its environment comes from the same `world.gd` node, so the saved
  difficulty looks identical in the menu backdrop and in game.
- The New Year layer needs no GLB re-export: `scripts/new_year.gd` builds its
  glowing quads, garland bulbs, street lamps, lights and cars from the
  pavilion's known layout (facade at x = 9.2, shops at
  z = -0.45 / -10.15 / -24.7, road at x = -12.5…-6.2). Window lights are picked
  one by one with a fixed seed, so the pattern is random but stable between
  menu and game. The distant `BG_PanelHouses` / `BG_LowBlocks` facades are
  rebuilt from the same plans as `metro/background.py` and lit through six
  `MultiMeshInstance3D` batches (475 windows) instead of hundreds of nodes.
  The apartment and far-block windows, the shop garlands, the street-lamp
  parts and the car wheels/lights are batched the same way (one MultiMesh per
  material), which keeps the HARD atmosphere at roughly 235 scene nodes
  instead of 377. Cars loop along the road and are moved in `_process`. Both
  lanes sit left of the imported concrete `Street_Pole` (x = -7.6,
  radius 0.28), so traffic never drives through it.
- All of that glows through `emission` on normally shaded materials, not with
  `SHADING_MODE_UNSHADED`: Godot 4 outputs only albedo for unshaded materials,
  so an emission-only unshaded material renders black.

## Rebuilding the imported asset

The GLB is an export of the Blender scene. After changing the Blender scene:

```
flatpak run org.blender.Blender -b "$PWD/metro_pavilion.blend" -P tools/export_glb.py
godot --headless --path game --import
```

glTF cannot carry Blender's procedural node materials, so the export script
flattens each procedural base colour to its average solid colour. The paver
brick pattern and noise textures are therefore not present in Godot; the
imported sun light is also re-scaled to a sane energy in `scripts/world.gd`.

The station entrance at the bottom of the stairs is fitted with six narrow
closed glass doors in a European style, generated by `build_entrance_doors()`
in `metro/pit.py`. To apply them to an already saved scene without rebuilding
everything, run `tools/add_entrance_doors.py` as shown above, then re-export
the GLB.

The snow cover is rebuilt the same way and is idempotent (it clears the `Snow`
collection first): `tools/add_snow.py` (run as above), then re-export and
re-import the GLB. The snow emitter needs no re-export; it is pure Godot.
