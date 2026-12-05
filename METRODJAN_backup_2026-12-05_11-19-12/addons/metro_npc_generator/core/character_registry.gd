@tool
class_name MetroCharacterRegistry
extends RefCounted
## Discovers the original character assets and keeps their configurations.
##
## Discovery order:
##   1. explicit configs in addons/metro_npc_generator/resources/character_configs
##   2. automatic scan of assets/characters/<folder> for a *.tscn and a
##      *_frames.tres, with a runtime config fallback
##
## Adding a new original character therefore needs no code change: copy the
## folder into assets/characters, generate its mask (tool script) and the model
## appears in the registry, the demo and the editor dock.

signal changed

const CHARACTER_ROOT := "res://assets/characters"
const CONFIG_DIR := "res://addons/metro_npc_generator/resources/character_configs"
const MASK_DIR := "res://addons/metro_npc_generator/masks"

## Mask builder defaults per known model; unknown folders get neutral defaults.
const MODEL_DEFAULTS := {
	"baby": {
		"upper_base": "#933F4B", "lower_base": "#57404A", "display_name": "Baby",
	},
	"schoolboy": {
		"upper_base": "#54777B", "lower_base": "#4E3B47", "display_name": "Schoolboy",
	},
	"student": {
		"upper_base": "#C66B50", "lower_base": "#405A61", "display_name": "Student",
	},
	"crowd": {
		"upper_base": "#C5AC87", "lower_base": "#57404A", "display_name": "Crowd Passenger",
	},
	"babushka": {
		"upper_base": "#B68B42", "lower_base": "#705044", "display_name": "Babushka",
	},
	"couple": {
		"upper_base": "#933F4B", "lower_base": "#4E3B47", "display_name": "Couple",
	},
}

var configs: Dictionary = {}
var warnings: PackedStringArray = PackedStringArray()
var _animation_cache: Dictionary = {}
var _atlas_cache: Dictionary = {}
var _size_cache: Dictionary = {}


func discover() -> void:
	configs.clear()
	warnings.clear()
	_animation_cache.clear()
	_atlas_cache.clear()
	_size_cache.clear()
	_load_config_folder()
	_scan_character_folders()
	changed.emit()


func register_character(config: MetroCharacterConfig, overwrite: bool = true) -> bool:
	if config == null or config.model_id.is_empty():
		push_warning("MetroCharacterRegistry: config without model_id ignored")
		return false
	if configs.has(config.model_id) and not overwrite:
		return false
	if config.frames_path.is_empty() or not ResourceLoader.exists(config.frames_path):
		warnings.append("%s: SpriteFrames not found (%s)" % [config.model_id, config.frames_path])
		return false
	if not config.scene_path.is_empty() and not ResourceLoader.exists(config.scene_path):
		warnings.append("%s: scene not found (%s)" % [config.model_id, config.scene_path])
		return false
	config.clear_cache()
	configs[config.model_id] = config
	_animation_cache.erase(config.model_id)
	_atlas_cache.erase(config.model_id)
	_size_cache.erase(config.model_id)
	return true


func get_config(model_id: StringName) -> MetroCharacterConfig:
	return configs.get(model_id, null)


func has_model(model_id: StringName) -> bool:
	return configs.has(model_id)


func get_model_ids() -> Array[StringName]:
	var ids: Array[StringName] = []
	for key in configs.keys():
		ids.append(key)
	ids.sort_custom(func(a: StringName, b: StringName) -> bool: return String(a) < String(b))
	return ids


func get_atlas(model_id: StringName) -> Texture2D:
	if _atlas_cache.has(model_id):
		return _atlas_cache[model_id]
	var config := get_config(model_id)
	if config == null:
		return null
	var frames := config.load_frames()
	var atlas: Texture2D = null
	if frames != null:
		for animation in frames.get_animation_names():
			if frames.get_frame_count(animation) == 0:
				continue
			var frame_texture := frames.get_frame_texture(animation, 0)
			var atlas_texture := frame_texture as AtlasTexture
			if atlas_texture != null:
				atlas = atlas_texture.atlas
			elif frame_texture != null:
				atlas = frame_texture
			break
	_atlas_cache[model_id] = atlas
	return atlas


func get_cell_size(model_id: StringName) -> Vector2i:
	_ensure_size_info(model_id)
	return _size_cache.get(model_id, {}).get("cell", Vector2i(64, 64))


func get_atlas_size(model_id: StringName) -> Vector2i:
	_ensure_size_info(model_id)
	return _size_cache.get(model_id, {}).get("atlas", Vector2i(512, 512))


func _ensure_size_info(model_id: StringName) -> void:
	if _size_cache.has(model_id):
		return
	var config := get_config(model_id)
	var cell := Vector2i(64, 64)
	var atlas_size := Vector2i(512, 512)
	if config != null:
		var frames := config.load_frames()
		if frames != null:
			for animation in frames.get_animation_names():
				if frames.get_frame_count(animation) == 0:
					continue
				var texture := frames.get_frame_texture(animation, 0)
				var atlas_texture := texture as AtlasTexture
				if atlas_texture != null:
					cell = Vector2i(atlas_texture.region.size)
					atlas_size = Vector2i(atlas_texture.atlas.get_size()) if atlas_texture.atlas != null else cell
				elif texture != null:
					cell = Vector2i(texture.get_size())
					atlas_size = cell
				break
	_size_cache[model_id] = {"cell": cell, "atlas": atlas_size}


func get_animation_table(model_id: StringName) -> Dictionary:
	## name -> {row, col, frames, fps, loop}
	if _animation_cache.has(model_id):
		return _animation_cache[model_id]
	var table := {}
	var config := get_config(model_id)
	if config == null:
		return table
	var frames := config.load_frames()
	if frames == null:
		return table
	var cell := get_cell_size(model_id)
	for animation in frames.get_animation_names():
		var frame_count := frames.get_frame_count(animation)
		if frame_count <= 0:
			continue
		var row := 0
		var col := 0
		var consistent := true
		for frame_index in frame_count:
			var texture := frames.get_frame_texture(animation, frame_index)
			var atlas_texture := texture as AtlasTexture
			if atlas_texture != null:
				var region: Rect2 = atlas_texture.region
				var frame_row := int(region.position.y / float(maxi(cell.y, 1)))
				var frame_col := int(region.position.x / float(maxi(cell.x, 1)))
				if frame_index == 0:
					row = frame_row
					col = frame_col
				elif frame_row != row or frame_col != col + frame_index:
					consistent = false
			elif texture != null:
				if frame_index > 0:
					consistent = false
		table[animation] = {
			"row": row,
			"col": col,
			"frames": frame_count,
			"fps": maxf(frames.get_animation_speed(animation), 0.01),
			"loop": frames.get_animation_loop(animation),
			"consistent": consistent,
		}
	_animation_cache[model_id] = table
	return table


func get_all_animations(model_id: StringName) -> Array[Dictionary]:
	## Every clip that the GPU batch can play, in a demo-friendly order:
	## idle, walk, run, sit, then the remaining action clips alphabetically.
	## A clip is batchable when its frames are consecutive cells in one row.
	var result: Array[Dictionary] = []
	var table := get_animation_table(model_id)
	var animation_names: Array = table.keys()
	animation_names.sort_custom(func(a, b) -> bool: return _compare_animation_names(String(a), String(b)))
	for animation in animation_names:
		var entry: Dictionary = table[animation]
		if not entry["consistent"]:
			continue
		result.append({
			"name": StringName(animation),
			"row": entry["row"],
			"col": entry["col"],
			"frames": entry["frames"],
			"fps": entry["fps"],
			"loop": entry["loop"],
		})
	return result


func _compare_animation_names(a: String, b: String) -> bool:
	var group_a := _animation_group(a)
	var group_b := _animation_group(b)
	if group_a != group_b:
		return group_a < group_b
	var direction_a := _animation_direction_order(a)
	var direction_b := _animation_direction_order(b)
	if direction_a != direction_b:
		return direction_a < direction_b
	return a < b


func _animation_direction_order(animation: String) -> int:
	if animation == "idle_front":
		return -1
	var directions := ["front", "back", "left", "right"]
	for index in directions.size():
		if animation.ends_with("_%s" % directions[index]):
			return index
	return directions.size()


func _animation_group(animation: String) -> int:
	var prefixes := ["idle_", "walk_", "run_", "sit_"]
	for index in prefixes.size():
		if animation.begins_with(prefixes[index]):
			return index
	return prefixes.size()


func get_crowd_animations(model_id: StringName) -> Array[Dictionary]:
	## Animations the GPU batch can play.  A row must start at column 0 and use
	## consecutive cells; the original atlases satisfy this.  Idle variants are
	## preferred, walk is used as a fallback for art without idle clips.
	var result: Array[Dictionary] = []
	var table := get_animation_table(model_id)
	var animation_names: Array = table.keys()
	animation_names.sort()
	for priority_prefix in ["idle_", "walk_", "run_"]:
		for animation in animation_names:
			var entry: Dictionary = table[animation]
			if not String(animation).begins_with(priority_prefix):
				continue
			if not entry["consistent"] or entry["col"] != 0:
				continue
			result.append({
				"name": StringName(animation),
				"row": entry["row"],
				"frames": entry["frames"],
				"fps": entry["fps"],
			})
		if not result.is_empty():
			break
	if result.is_empty():
		var first := get_default_animation(model_id)
		if table.has(first):
			result.append({
				"name": first,
				"row": table[first]["row"],
				"frames": table[first]["frames"],
				"fps": table[first]["fps"],
			})
	return result


func get_default_animation(model_id: StringName) -> StringName:
	var table := get_animation_table(model_id)
	for candidate in [&"idle_front", &"idle_down", &"walk_front", &"idle_back", &"write_front"]:
		if table.has(candidate):
			return candidate
	for animation in table.keys():
		return StringName(animation)
	return &""


func resolve_animation(model_id: StringName, requested: StringName, direction: String = "") -> StringName:
	## Never returns a missing animation: falls back to the same direction, then
	## to idle, then to the first available clip of the model.
	var table := get_animation_table(model_id)
	if table.is_empty():
		return &""
	if table.has(requested):
		return requested
	var requested_text := String(requested)
	var state := requested_text
	var dir := direction
	if dir.is_empty():
		var underscore := requested_text.rfind("_")
		if underscore > 0:
			state = requested_text.substr(0, underscore)
			dir = requested_text.substr(underscore + 1)
	if not dir.is_empty():
		var candidate := StringName("%s_%s" % [state, dir])
		if table.has(candidate):
			return candidate
	var writing := StringName("write_%s" % dir)
	if table.has(writing):
		return writing
	var idle := StringName("idle_%s" % dir)
	if table.has(idle):
		return idle
	var fallback := get_default_animation(model_id)
	if table.has(fallback):
		return fallback
	for animation in table.keys():
		return StringName(animation)
	return &""


func get_max_combinations(model_id: StringName, palettes: MetroPaletteSet, skin_count: int, upper_count: int, lower_count: int) -> int:
	var config := get_config(model_id)
	if config == null or palettes == null:
		return 0
	var total := 1
	if config.has_skin:
		total *= mini(skin_count, palettes.skin_colors.size())
	if config.has_upper:
		total *= mini(upper_count, palettes.upper_colors.size())
	if config.has_lower:
		total *= mini(lower_count, palettes.lower_colors.size())
	return total


func validate_masks() -> Array[Dictionary]:
	## Sizes must match the atlas and every enabled region must exist in the
	## mask.  Runs in the editor dock and in the automated tests.
	var report: Array[Dictionary] = []
	for model_id in get_model_ids():
		var config := get_config(model_id)
		var entry := {"model_id": String(model_id), "ok": true, "errors": PackedStringArray()}
		var mask := config.load_mask()
		var atlas := get_atlas(model_id)
		if mask == null:
			entry["ok"] = false
			entry["errors"].append("mask missing: %s" % config.mask_path)
		elif atlas == null:
			entry["ok"] = false
			entry["errors"].append("atlas missing")
		else:
			var mask_size := Vector2i(mask.get_size())
			var atlas_size := Vector2i(atlas.get_size())
			if mask_size != atlas_size:
				entry["ok"] = false
				entry["errors"].append("mask %s != atlas %s" % [mask_size, atlas_size])
			else:
				var image := mask.get_image()
				if image != null and not image.is_empty():
					var coverage := {"skin": 0, "upper": 0, "lower": 0}
					var sample_step := maxi(1, image.get_width() / 128)
					for y in range(0, image.get_height(), sample_step):
						for x in range(0, image.get_width(), sample_step):
							var c := image.get_pixel(x, y)
							if c.r > 0.5:
								coverage["skin"] += 1
							if c.g > 0.5:
								coverage["upper"] += 1
							if c.b > 0.5:
								coverage["lower"] += 1
					entry["coverage"] = coverage
					if config.has_skin and coverage["skin"] == 0:
						entry["ok"] = false
						entry["errors"].append("skin channel empty")
					if config.has_upper and coverage["upper"] == 0:
						entry["ok"] = false
						entry["errors"].append("upper channel empty")
					if config.has_lower and coverage["lower"] == 0:
						entry["ok"] = false
						entry["errors"].append("lower channel empty")
		report.append(entry)
	return report


func _load_config_folder() -> void:
	if not DirAccess.dir_exists_absolute(CONFIG_DIR):
		return
	for file_name in DirAccess.get_files_at(CONFIG_DIR):
		if not file_name.ends_with(".tres"):
			continue
		var resource := load(CONFIG_DIR.path_join(file_name))
		if resource is MetroCharacterConfig:
			register_character(resource, false)


func _scan_character_folders() -> void:
	if not DirAccess.dir_exists_absolute(CHARACTER_ROOT):
		warnings.append("character folder not found: %s" % CHARACTER_ROOT)
		return
	for folder_name in DirAccess.get_directories_at(CHARACTER_ROOT):
		var folder := CHARACTER_ROOT.path_join(folder_name)
		var model_id := StringName(folder_name)
		if configs.has(model_id):
			continue
		var scene_path := _find_scene(folder, folder_name)
		var frames_path := _find_frames(folder, folder_name)
		if scene_path.is_empty() or frames_path.is_empty():
			warnings.append("%s: scene or SpriteFrames missing" % folder_name)
			continue
		var defaults: Dictionary = MODEL_DEFAULTS.get(folder_name, {})
		var config := MetroCharacterConfig.new()
		config.model_id = model_id
		config.display_name = String(defaults.get("display_name", folder_name.capitalize()))
		config.scene_path = scene_path
		config.frames_path = frames_path
		config.mask_path = MASK_DIR.path_join("%s_mask.png" % folder_name)
		if defaults.has("upper_base"):
			config.upper_base = Color(String(defaults["upper_base"]))
		if defaults.has("lower_base"):
			config.lower_base = Color(String(defaults["lower_base"]))
		if not ResourceLoader.exists(config.mask_path):
			warnings.append("%s: mask not found (%s); run build_character_masks.py" % [folder_name, config.mask_path])
		register_character(config, false)


func _find_scene(folder: String, folder_name: String) -> String:
	var direct := [folder.path_join("%s.tscn" % folder_name), folder.path_join("%s.tscn" % folder_name.capitalize())]
	for candidate in direct:
		if ResourceLoader.exists(candidate):
			return candidate
	for file_name in DirAccess.get_files_at(folder):
		if file_name.ends_with(".tscn"):
			return folder.path_join(file_name)
	return ""


func _find_frames(folder: String, folder_name: String) -> String:
	var direct := [folder.path_join("%s_frames.tres" % folder_name), folder.path_join("%s_frames.tres" % folder_name.capitalize())]
	for candidate in direct:
		if ResourceLoader.exists(candidate):
			return candidate
	for file_name in DirAccess.get_files_at(folder):
		if file_name.ends_with("_frames.tres"):
			return folder.path_join(file_name)
	return ""
