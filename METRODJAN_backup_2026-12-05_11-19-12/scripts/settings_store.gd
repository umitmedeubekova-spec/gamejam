class_name SettingsStore
extends RefCounted

const PATH := "user://settings.cfg"

static var camera_shake := true
static var fullscreen := false
static var _loaded := false


static func load_settings() -> void:
	if _loaded:
		return
	_loaded = true
	var cfg := ConfigFile.new()
	if cfg.load(PATH) != OK:
		return
	camera_shake = bool(cfg.get_value("camera", "shake", true))
	fullscreen = bool(cfg.get_value("video", "fullscreen", false))


static func save_settings() -> void:
	var cfg := ConfigFile.new()
	cfg.set_value("camera", "shake", camera_shake)
	cfg.set_value("video", "fullscreen", fullscreen)
	cfg.save(PATH)


static func apply_display() -> void:
	var mode := DisplayServer.WINDOW_MODE_FULLSCREEN if fullscreen else DisplayServer.WINDOW_MODE_WINDOWED
	if DisplayServer.window_get_mode() != mode:
		DisplayServer.window_set_mode(mode)
