class_name SaveGame
extends RefCounted

const PATH := "user://latest_game.cfg"
const DEFAULT_POSITION := Vector3(0.4, -2.9, -9.7)
const DEFAULT_YAW := PI

static var current_difficulty := Difficulty.EASY


static func has_latest() -> bool:
	return FileAccess.file_exists(PATH)


static func write(position: Vector3, yaw: float) -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("player", "position", position)
	cfg.set_value("player", "yaw", yaw)
	cfg.set_value("game", "difficulty", current_difficulty)
	cfg.set_value("game", "saved_at", Time.get_datetime_string_from_system())
	cfg.save(PATH)


static func write_new_game(difficulty: String) -> void:
	current_difficulty = difficulty
	write(DEFAULT_POSITION, DEFAULT_YAW)


static func read_latest() -> Dictionary:
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return {}
	current_difficulty = str(cfg.get_value("game", "difficulty", Difficulty.EASY))
	if not Difficulty.is_valid(current_difficulty):
		current_difficulty = Difficulty.EASY
	return {
		"position": cfg.get_value("player", "position", DEFAULT_POSITION),
		"yaw": float(cfg.get_value("player", "yaw", DEFAULT_YAW)),
		"difficulty": current_difficulty,
	}


## Loads the saved mode (or keeps the current/default one when there is no
## save) and returns it. Used by the world before it builds its atmosphere.
static func load_current() -> String:
	read_latest()
	return current_difficulty
