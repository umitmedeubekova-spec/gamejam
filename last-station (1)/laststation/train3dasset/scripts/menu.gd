extends Control

## The pavilion is the front door to the playable train.

const MENU_POS := Vector2(100, 382)
const SETTINGS_POS := Vector2(100, 340)
const TEXT_COLOR := Color.WHITE
static var last_backdrop := ""
# Atmospheres the menu can show. IMPOSSIBLE is left out on purpose: its black
# screen would make the menu backdrop unreadable.
const MENU_MODES := [Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD]
const TITLE_MARGIN := 32

@onready var camera: MenuCamera = get_node("../../MenuCamera")
@onready var world: World = get_node("../../World")

var _menu_box: VBoxContainer
var _difficulty_box: VBoxContainer
var _confirm_box: VBoxContainer
var _confirm_label: PixelLabel
var _settings_box: VBoxContainer
var _start_button: PixelButton
var _continue_button: PixelButton
var _settings_button: PixelButton
var _quit_button: PixelButton
var _back_button: PixelButton
var _shake_label: PixelLabel
var _fullscreen_label: PixelLabel
var _game_title: PixelLabel
@onready var passage: MetroPassage = get_node("/root/Passage")
var _busy := false
var _settings_open := false
var _difficulty_open := false
var _selected_mode := ""
var _menu_mode := ""
var _difficulty_buttons := {}
var _blink_elapsed := 0.0
var _colon_on := true


func _ready() -> void:
	SaveGame.tutorial_active = false
	SaveGame.from_pavilion = false
	SettingsStore.load_settings()
	SettingsStore.apply_display()
	camera.shake_enabled = SettingsStore.camera_shake
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	passage.failed.connect(_restore_after_failed_load)
	_build_menu()
	_build_difficulty()
	_build_confirm()
	_build_settings()
	_build_game_title()
	# Every visit to the menu gets a different, randomly chosen atmosphere.
	_menu_mode = _pick_menu_mode()
	world.apply_difficulty(_menu_mode)
	_refresh_continue_button()


func _process(delta: float) -> void:
	# Digital-clock blink for the colon in the shown game time.
	_blink_elapsed += delta
	if _blink_elapsed < 0.5:
		return
	_blink_elapsed = 0.0
	_colon_on = not _colon_on
	_refresh_clock_texts()


func _clock_text(mode: String) -> String:
	var text := Difficulty.time_label(mode)
	if not _colon_on:
		text = text.replace(":", " ")
	return text


func _refresh_clock_texts() -> void:
	for mode in _difficulty_buttons:
		_difficulty_buttons[mode].text_value = "%s   %s" % [mode, _clock_text(mode)]
	if _confirm_label != null and _selected_mode != "":
		_confirm_label.text = "MODE   %s\nTIME   %s" % [
			_selected_mode, _clock_text(_selected_mode)
		]


func _pick_menu_mode() -> String:
	var options: Array = MENU_MODES.duplicate()
	options.erase(last_backdrop)
	var mode: String = options[randi() % options.size()]
	last_backdrop = mode
	return mode


func _build_menu() -> void:
	_menu_box = VBoxContainer.new()
	_menu_box.position = MENU_POS
	_menu_box.add_theme_constant_override("separation", 10)
	_menu_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_menu_box)

	_start_button = _make_button(_menu_box, "START NEW GAME", 4, _on_start_pressed)
	_continue_button = _make_button(_menu_box, "ENTER LATEST GAME", 4, _on_continue_pressed)
	_settings_button = _make_button(_menu_box, "SETTINGS", 4, _on_settings_pressed)
	_quit_button = _make_button(_menu_box, "QUIT", 4, _on_quit_pressed)


func _build_difficulty() -> void:
	_difficulty_box = VBoxContainer.new()
	_difficulty_box.position = MENU_POS
	_difficulty_box.add_theme_constant_override("separation", 10)
	_difficulty_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_difficulty_box.visible = false
	add_child(_difficulty_box)

	var title := PixelLabel.new()
	title.text = "SELECT DIFFICULTY"
	title.pixel_scale = 3
	title.text_color = TEXT_COLOR
	_difficulty_box.add_child(title)

	for mode in Difficulty.ALL:
		_difficulty_buttons[mode] = _make_button(
			_difficulty_box,
			"%s   %s" % [mode, _clock_text(mode)],
			4,
			_on_difficulty_pressed.bind(mode)
		)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 12)
	_difficulty_box.add_child(spacer)

	_make_button(_difficulty_box, "BACK", 4, _on_difficulty_back_pressed)


func _build_confirm() -> void:
	_confirm_box = VBoxContainer.new()
	_confirm_box.position = MENU_POS
	_confirm_box.add_theme_constant_override("separation", 10)
	_confirm_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_confirm_box.visible = false
	add_child(_confirm_box)

	_confirm_label = PixelLabel.new()
	_confirm_label.text = ""
	_confirm_label.pixel_scale = 3
	_confirm_label.text_color = TEXT_COLOR
	_confirm_box.add_child(_confirm_label)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 12)
	_confirm_box.add_child(spacer)

	_make_button(_confirm_box, "START", 4, _on_confirm_start_pressed)
	_make_button(_confirm_box, "QUIT", 4, _on_confirm_quit_pressed)


func _build_settings() -> void:
	_settings_box = VBoxContainer.new()
	_settings_box.position = SETTINGS_POS
	_settings_box.add_theme_constant_override("separation", 2)
	_settings_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_settings_box.visible = false
	add_child(_settings_box)

	var title := PixelLabel.new()
	title.text = "SETTINGS"
	title.pixel_scale = 4
	title.text_color = TEXT_COLOR
	_settings_box.add_child(title)

	_shake_label = _add_setting_row(
		"",
		func() -> void: _toggle_shake(),
		func() -> void: _toggle_shake()
	)
	_fullscreen_label = _add_setting_row(
		"",
		func() -> void: _toggle_fullscreen(),
		func() -> void: _toggle_fullscreen()
	)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 22)
	_settings_box.add_child(spacer)

	_back_button = _make_button(_settings_box, "BACK", 4, _on_back_pressed)
	_refresh_setting_labels()


func _add_setting_row(caption: String, on_left: Callable, on_right: Callable) -> PixelLabel:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 10)
	row.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_settings_box.add_child(row)

	var left := _make_button(row, "<", 4, on_left)
	left.size_flags_vertical = Control.SIZE_SHRINK_CENTER

	var label := PixelLabel.new()
	label.text = caption
	label.pixel_scale = 3
	label.text_color = TEXT_COLOR
	label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(label)

	var right := _make_button(row, ">", 4, on_right)
	right.size_flags_vertical = Control.SIZE_SHRINK_CENTER

	return label


func _make_button(parent: Node, caption: String, scale: int, callback: Callable) -> PixelButton:
	var button := PixelButton.new()
	button.text_value = caption
	button.pixel_scale = scale
	button.text_color = TEXT_COLOR
	button.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	button.pressed.connect(func() -> void: GameAudio.play("ui_click"))
	button.pressed.connect(callback)
	parent.add_child(button)
	return button


func _build_game_title() -> void:
	# Keep the title in the top-right corner as the window resizes.
	_game_title = PixelLabel.new()
	_game_title.text = str(ProjectSettings.get_setting("application/config/name"))
	_game_title.pixel_scale = 4
	_game_title.text_color = TEXT_COLOR
	add_child(_game_title)
	resized.connect(_layout_game_title)
	_layout_game_title()


func _layout_game_title() -> void:
	if _game_title == null or size.x <= 0.0:
		return
	var label_size := _game_title.text_size()
	_game_title.position = Vector2(
		size.x - label_size.x - TITLE_MARGIN, TITLE_MARGIN
	)


func _unhandled_input(event: InputEvent) -> void:
	if _busy or passage.busy:
		return
	if event.is_action_pressed("ui_cancel"):
		if _settings_open:
			_on_back_pressed()
			get_viewport().set_input_as_handled()
		elif _confirm_box.visible:
			_on_confirm_back()
			get_viewport().set_input_as_handled()
		elif _difficulty_open:
			_on_difficulty_back_pressed()
			get_viewport().set_input_as_handled()


func _refresh_continue_button() -> void:
	_continue_button.set_dimmed(not SaveGame.has_latest())


func _refresh_setting_labels() -> void:
	_shake_label.text = "CAMERA SHAKE   %s" % ("ON" if SettingsStore.camera_shake else "OFF")
	_fullscreen_label.text = "FULLSCREEN   %s" % ("ON" if SettingsStore.fullscreen else "OFF")


func _toggle_shake() -> void:
	SettingsStore.camera_shake = not SettingsStore.camera_shake
	camera.shake_enabled = SettingsStore.camera_shake
	SettingsStore.save_settings()
	_refresh_setting_labels()


func _toggle_fullscreen() -> void:
	SettingsStore.fullscreen = not SettingsStore.fullscreen
	SettingsStore.apply_display()
	SettingsStore.save_settings()
	_refresh_setting_labels()


func _on_settings_pressed() -> void:
	if _busy or passage.busy:
		return
	_settings_open = true
	_menu_box.visible = false
	_settings_box.visible = true
	_refresh_setting_labels()


func _on_back_pressed() -> void:
	_settings_open = false
	_settings_box.visible = false
	_menu_box.visible = true


func _on_start_pressed() -> void:
	if _busy or passage.busy:
		return
	_difficulty_open = true
	_menu_box.visible = false
	_difficulty_box.visible = true


func _on_difficulty_pressed(mode: String) -> void:
	if _busy or passage.busy:
		return
	# Stay on the spot: only preview the mode's light, then offer START / QUIT.
	_selected_mode = mode
	world.apply_difficulty(mode)
	_difficulty_box.visible = false
	_confirm_label.text = "MODE   %s\nTIME   %s" % [mode, _clock_text(mode)]
	_confirm_box.visible = true


func _on_confirm_start_pressed() -> void:
	if _busy or passage.busy:
		return
	SaveGame.write_new_game(_selected_mode)
	_enter_station(false)


func _on_confirm_quit_pressed() -> void:
	if _busy or passage.busy:
		return
	# QUIT on the mode confirmation drops back to the main menu.
	_on_difficulty_back_pressed()


func _on_confirm_back() -> void:
	if _busy or passage.busy:
		return
	_confirm_box.visible = false
	_difficulty_box.visible = true
	# Back to the menu's own random atmosphere while browsing the list again.
	world.apply_difficulty(_menu_mode)


func _on_difficulty_back_pressed() -> void:
	_difficulty_open = false
	_difficulty_box.visible = false
	_confirm_box.visible = false
	_menu_box.visible = true
	world.apply_difficulty(_menu_mode)


func _on_continue_pressed() -> void:
	if _busy or passage.busy or not SaveGame.has_latest():
		return
	# Resume in the atmosphere stored with that save, not the menu's random one.
	world.apply_difficulty(SaveGame.load_current())
	_enter_station(true)


func _on_quit_pressed() -> void:
	get_tree().quit()


func _enter_station(resume: bool) -> void:
	_busy = true
	SaveGame.from_pavilion = true
	SaveGame.resume_requested = resume
	var tween := create_tween().set_trans(Tween.TRANS_SINE)
	tween.tween_property(self, "modulate:a", 0.0, 0.30)
	Input.set_mouse_mode(Input.MOUSE_MODE_HIDDEN)
	passage.travel("res://game.tscn", camera if not resume else null)


func _restore_after_failed_load() -> void:
	create_tween().tween_property(self, "modulate:a", 1.0, 0.3)
	_busy = false
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
