class_name SaveGame
extends RefCounted

const PATH := "user://station_run.cfg"
# The pavilion prototype saved coordinates in a different 3D world.
const LEGACY_PATH := "user://latest_game.cfg"
## Story progression lives apart from the checkpoint: shards, achievements and
## one-time scenes must survive a checkpoint rewrite.
const STORY_PATH := "user://metro_story.cfg"
const PREVIOUS_USER_DIR := "Metro Pavilion"
static var tutorial_active := false
static var current_difficulty := Difficulty.EASY
static var from_pavilion := false
static var resume_requested := false


static func import_previous_user_data() -> void:
	var user_dir := OS.get_user_data_dir()
	var previous_dir := user_dir.get_base_dir().path_join(PREVIOUS_USER_DIR)
	if user_dir == previous_dir or not DirAccess.dir_exists_absolute(previous_dir):
		return
	for name in ["station_run.cfg", "latest_game.cfg", "metro_story.cfg", "settings.cfg",
			"tutorial.cfg", "metro_population.json", "metro_population.bin"]:
		var source := previous_dir.path_join(name)
		var destination := user_dir.path_join(name)
		if not FileAccess.file_exists(source) or FileAccess.file_exists(destination):
			continue
		var error := DirAccess.copy_absolute(source, destination)
		if error != OK:
			push_warning("Unable to import %s: %s" % [name, error_string(error)])


static func has_latest() -> bool:
	return FileAccess.file_exists(PATH) or FileAccess.file_exists(LEGACY_PATH)


static func write_new_game(mode: String) -> void:
	current_difficulty = mode
	story_reset()
	write_checkpoint({})


static func write_checkpoint(checkpoint: Dictionary) -> void:
	if tutorial_active:
		return
	var cfg := ConfigFile.new()
	cfg.set_value("game", "difficulty", current_difficulty)
	cfg.set_value("game", "checkpoint", checkpoint)
	var error := cfg.save(PATH)
	if error != OK:
		push_error("Cannot save station progress: " + error_string(error))


static func read_latest() -> Dictionary:
	var cfg := ConfigFile.new()
	var path := PATH if FileAccess.file_exists(PATH) else LEGACY_PATH
	if cfg.load(path) != OK:
		return {}
	var mode := str(cfg.get_value("game", "difficulty", Difficulty.EASY))
	current_difficulty = mode if Difficulty.is_valid(mode) else Difficulty.EASY
	var checkpoint = cfg.get_value("game", "checkpoint", {})
	return checkpoint if checkpoint is Dictionary else {}


static func load_current() -> String:
	read_latest()
	return current_difficulty


static func story_load() -> Dictionary:
	var cfg := ConfigFile.new()
	if cfg.load(STORY_PATH) != OK:
		return {}
	var value = cfg.get_value("story", "data", {})
	return value if value is Dictionary else {}


static func story_get(key: String, fallback = null):
	var story := story_load()
	return story.get(key, fallback)


static func story_set(key: String, value) -> void:
	var story := story_load()
	story[key] = value
	_story_write(story)


static func story_shards() -> Array:
	var value = story_get("shards", [])
	return value if value is Array else []


## Adds a shard by its zero-based index. Returns false when it is already there.
static func story_add_shard(index: int) -> bool:
	var shards := story_shards()
	if index in shards:
		return false
	shards.append(index)
	story_set("shards", shards)
	return true


static func story_add_achievement(id: String) -> bool:
	var achievements = story_get("achievements", [])
	if not achievements is Array:
		achievements = []
	if id in achievements:
		return false
	achievements.append(id)
	story_set("achievements", achievements)
	return true


static func story_has_achievement(id: String) -> bool:
	var achievements = story_get("achievements", [])
	return achievements is Array and id in achievements


static func story_reset() -> void:
	var achievements = story_get("achievements", [])
	var secrets: Array = []
	if achievements is Array:
		secrets = achievements.filter(func(id: Variant) -> bool: return str(id).begins_with("secret_"))
	_story_write({"achievements": secrets} if not secrets.is_empty() else {})


static func _story_write(story: Dictionary) -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("story", "data", story)
	var error := cfg.save(STORY_PATH)
	if error != OK:
		push_error("Cannot save story progress: " + error_string(error))
