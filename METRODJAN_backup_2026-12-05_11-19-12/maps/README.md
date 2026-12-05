# Editable Blender maps

Open these in Blender 4.5 LTS (or newer), edit the geometry, then export the
runtime GLB back into the project.

| File | What it is |
|---|---|
| `raiymbek_batyr_station.blend` | Raiymbek Batyr station: floor, vault, ribs, walls, pillars, track pit, props, lighting meshes and collision. |
| `zz_hall.blend` | The ZZ_Hall prototype: a 78 m station shell built from one bay module repeated 13 times. |
| `textures/` | Station textures, unpacked from the GLB so they can be edited separately. |
| `_source/` | Baked CSG sources for the ZZ map (generated from the Godot scenes). |
| `export/` | GLBs written by the export step, ready for Godot. |
| `map_tools.py` | Build/export script run by Blender. |

The game still loads GLB, not `.blend` (`import/blender/enabled=false` in
`project.godot`). The `.blend` is the editable source; the export step produces
the file Godot imports.

## Edit and export

```bash
# Blender executable must be on PATH (or use the full path).
blender -b --factory-startup --python maps/map_tools.py -- export both
```

That writes:

```
maps/export/raiymbek_batyr_station.glb
maps/export/zz_hall.glb
```

To put an edited station in the game, copy the export over the asset the scene
already references:

```bash
cp maps/export/raiymbek_batyr_station.glb \
   metro_station_raiymbek/raiymbek_batyr_station.glb
```

Godot reimports it on focus. `ZZ_Hall.tscn` is a standalone prototype scene; to
play the Blender version, drag `maps/export/zz_hall.glb` into a scene (or
replace its contents with the GLB) instead of using the CSG scene.

## Station layout

Objects are grouped one collection per scene root:

```
Raiymbek_Batyr_Station
├── Floor, Vault, Ribs, Walls, Pillars, TrackPit, Tunnels, ExitZone
├── Props
├── Lights
├── Collision
└── EditorView (camera, not exported)
```

- Repeated ribs, lamps and props share mesh data. Editing one instance's mesh
  in Edit Mode updates its siblings; use `Object > Make Single User > Object
  Data` if you want one to differ.
- Collision meshes keep the `-col` suffix. Godot turns every mesh whose name
  ends in `-col` into a `StaticBody3D` + `CollisionShape3D` on import. Keep the
  suffix when adding collision, or the player will walk through it.
- The runtime cutaway in `game.gd` expects the node names `Vault`, `Ribs`,
  `Walls`, `Lights`, `Props` and `Collision`. Renaming those roots changes what
  the game can remove for the side view.
- Textures are linked as `//textures/...` relative to the `.blend`, so keep the
  `maps` folder together. Use `File > External Data > Pack Resources` if you
  want a self-contained copy.

## ZZ hall layout

The bay geometry exists once, in `ZZ_Bay_Module`. The twelve `Bay_01` … `Bay_13`
objects are collection instances (the centred bay is the module itself). Edit a
wall, vault or pendant in the module and all bays follow.

- To customise a single bay, select its instance and run
  `Object > Apply > Make Instances Real`.
- The hall floor/platform, track pit, rails and end wall are separate.
- Bay offsets match the Godot scene: 6 m apart from −36 m to +36 m (Godot Z).
- Collection instances cannot be represented in glTF, so the export step
  realizes them into real objects in memory only. The `.blend` on disk keeps
  the live instances.

## Rebuilding the ZZ source

`_source/zz_hall.glb` is baked from the CSG scenes because Blender cannot read
Godot CSG. After changing `ZZ_Hall.tscn` or `ZZ_Bay_Module.tscn`, rebake first:

```bash
godot --headless --path . --script tools/bake_csg_glb.gd -- \
    res://ZZ_Hall.tscn res://maps/_source/zz_hall.glb
godot --headless --path . --script tools/bake_csg_glb.gd -- \
    res://ZZ_Bay_Module.tscn res://maps/_source/zz_bay_module.glb

blender -b --factory-startup --python maps/map_tools.py -- build zz
```

`build` re-imports the sources, rebuilds the collections/instances, saves the
`.blend` and exports the GLB. `build station` does the same for the station from
`metro_station_raiymbek/raiymbek_batyr_station.glb` (the station is not
CSG, so it imports directly).

## Check the round-trip

```bash
godot --headless --path . --editor --quit
godot --headless --path . --script tools/check_maps.gd
```

The check loads both exported GLBs and verifies the station roots and collision
bodies plus all 13 ZZ bays and its lights.

## Known limits

- CSG is baked to plain meshes; the arched openings in the ZZ hall are no longer
  boolean modifiers to tweak — edit the vertices or rebuild the source scene.
- The station `.blend` matches the current GLB: 8 `-col` collision meshes and
  the props/lamps that exist in that file (some older notes mention more).
- Blender's glTF exporter does not write the Godot `GODOT_single_root`
  extension. Godot wraps the imported GLB in a scene root as usual, so named
  nodes under it still resolve.
