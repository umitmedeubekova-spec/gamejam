extends SceneTree
## Regenerates the default palette and spawn-settings resources.
## Usage: godot --headless --path . --script res://addons/metro_npc_generator/tools/generate_default_resources.gd

const PALETTE_PATH := "res://addons/metro_npc_generator/resources/palettes/metro_default.tres"
const SPAWN_PATH := "res://addons/metro_npc_generator/resources/spawn_settings.tres"


func _initialize() -> void:
	var palettes := MetroPaletteSet.make_default()
	var palette_error := ResourceSaver.save(palettes, PALETTE_PATH)
	print("palette resource: ", error_string(palette_error), " -> ", PALETTE_PATH)
	var settings := MetroSpawnSettings.new()
	settings.spawn_rect = Rect2(-2400, -1500, 4800, 3000)
	settings.count = 100
	settings.min_distance = 14.0
	var spawn_error := ResourceSaver.save(settings, SPAWN_PATH)
	print("spawn settings: ", error_string(spawn_error), " -> ", SPAWN_PATH)
	quit(0 if palette_error == OK and spawn_error == OK else 1)
