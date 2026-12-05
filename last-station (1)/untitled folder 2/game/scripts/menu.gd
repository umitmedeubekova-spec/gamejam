extends Control

## Main menu: four text-only buttons, a settings page, and the descent into
## the station that fades out and slowly returns to the menu.

const MENU_POS := Vector2(150, 585)
const SETTINGS_POS := Vector2(150, 520)
const TEXT_COLOR := Color.WHITE
const BLACK_HOLD := 10.0
const MENU_FADE_IN := 3.0
# Atmospheres the menu can show. IMPOSSIBLE is left out on purpose: its black
# screen would make the menu backdrop unreadable.
const MENU_MODES := [Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD]
const SIGNATURE := "metrojan"
const SIGNATURE_MARGIN := 48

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
var _signature: PixelLabel
var _fade: ColorRect
var _busy := false
var _settings_open := false
var _difficulty_open := false
var _selected_mode := ""
var _menu_mode := ""
var _difficulty_buttons := {}
var _blink_elapsed := 0.0
var _colon_on := true


func _ready() -> void:
	SettingsStore.load_settings()
	SettingsStore.apply_display()
	camera.shake_enabled = SettingsStore.camera_shake
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	_build_menu()
	_build_difficulty()
	_build_confirm()
	_build_settings()
	_build_signature()
	_build_fade()
	# Every visit to the menu gets a different, randomly chosen atmosphere.
	_menu_mode = _pick_menu_mode()
	world.apply_difficulty(_menu_mode)
	_refresh_continue_button()
	if MenuState.slow_fade_in:
		MenuState.slow_fade_in = false
		_fade_from_black()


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
	options.erase(MenuState.menu_mode)
	var mode: String = options[randi() % options.size()]
	MenuState.menu_mode = mode
	return mode


func _build_menu() -> void:
	_menu_box = VBoxContainer.new()
	_menu_box.position = MENU_POS
	_menu_box.add_theme_constant_override("separation", 10)
	_menu_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_menu_box)

	_start_button = _make_button(_menu_box, "START NEW GAME", 6, _on_start_pressed)
	_continue_button = _make_button(_menu_box, "ENTER LATEST GAME", 6, _on_continue_pressed)
	_settings_button = _make_button(_menu_box, "SETTINGS", 6, _on_settings_pressed)
	_quit_button = _make_button(_menu_box, "QUIT", 6, _on_quit_pressed)


func _build_difficulty() -> void:
	_difficulty_box = VBoxContainer.new()
	_difficulty_box.position = MENU_POS
	_difficulty_box.add_theme_constant_override("separation", 10)
	_difficulty_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_difficulty_box.visible = false
	add_child(_difficulty_box)

	var title := PixelLabel.new()
	title.text = "SELECT DIFFICULTY"
	title.pixel_scale = 4
	title.text_color = TEXT_COLOR
	_difficulty_box.add_child(title)

	for mode in Difficulty.ALL:
		_difficulty_buttons[mode] = _make_button(
			_difficulty_box,
			"%s   %s" % [mode, _clock_text(mode)],
			6,
			_on_difficulty_pressed.bind(mode)
		)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 12)
	_difficulty_box.add_child(spacer)

	_make_button(_difficulty_box, "BACK", 6, _on_difficulty_back_pressed)


func _build_confirm() -> void:
	_confirm_box = VBoxContainer.new()
	_confirm_box.position = MENU_POS
	_confirm_box.add_theme_constant_override("separation", 10)
	_confirm_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_confirm_box.visible = false
	add_child(_confirm_box)

	_confirm_label = PixelLabel.new()
	_confirm_label.text = ""
	_confirm_label.pixel_scale = 4
	_confirm_label.text_color = TEXT_COLOR
	_confirm_box.add_child(_confirm_label)

	var spacer := Control.new()
	spacer.custom_minimum_size = Vector2(0, 12)
	_confirm_box.add_child(spacer)

	_make_button(_confirm_box, "START", 6, _on_confirm_start_pressed)
	_make_button(_confirm_box, "QUIT", 6, _on_confirm_quit_pressed)


func _build_settings() -> void:
	_settings_box = VBoxContainer.new()
	_settings_box.position = SETTINGS_POS
	_settings_box.add_theme_constant_override("separation", 2)
	_settings_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_settings_box.visible = false
	add_child(_settings_box)

	var title := PixelLabel.new()
	title.text = "SETTINGS"
	title.pixel_scale = 6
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

	_back_button = _make_button(_settings_box, "BACK", 6, _on_back_pressed)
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
	label.pixel_scale = 4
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
	button.pressed.connect(callback)
	parent.add_child(button)
	return button


func _build_signature() -> void:
	# Author signature, pinned to the top-right corner with the same pixel font.
	_signature = PixelLabel.new()
	_signature.text = SIGNATURE
	_signature.pixel_scale = 6
	_signature.text_color = TEXT_COLOR
	add_child(_signature)
	resized.connect(_layout_signature)
	_layout_signature()


func _layout_signature() -> void:
	if _signature == null or size.x <= 0.0:
		return
	var label_size := _signature.text_size()
	_signature.position = Vector2(
		size.x - label_size.x - SIGNATURE_MARGIN, SIGNATURE_MARGIN
	)


func _build_fade() -> void:
	_fade = ColorRect.new()
	_fade.color = Color(0, 0, 0, 0)
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade)


func _unhandled_input(event: InputEvent) -> void:
	if _busy:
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
	if _busy:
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
	if _busy:
		return
	_difficulty_open = true
	_menu_box.visible = false
	_difficulty_box.visible = true


func _on_difficulty_pressed(mode: String) -> void:
	if _busy:
		return
	# Stay on the spot: only preview the mode's light, then offer START / QUIT.
	_selected_mode = mode
	world.apply_difficulty(mode)
	_difficulty_box.visible = false
	_confirm_label.text = "MODE   %s\nTIME   %s" % [mode, _clock_text(mode)]
	_confirm_box.visible = true


func _on_confirm_start_pressed() -> void:
	if _busy:
		return
	SaveGame.write_new_game(_selected_mode)
	# New game: walk down, fade out, stay black, then slowly return to the menu.
	_begin_descent(true)


func _on_confirm_quit_pressed() -> void:
	if _busy:
		return
	# QUIT on the mode confirmation drops back to the main menu.
	_on_difficulty_back_pressed()


func _on_confirm_back() -> void:
	if _busy:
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
	if _busy or not SaveGame.has_latest():
		return
	# Resume in the atmosphere stored with that save, not the menu's random one.
	world.apply_difficulty(SaveGame.load_current())
	_begin_descent(false)


func _on_quit_pressed() -> void:
	get_tree().quit()


func _begin_descent(back_to_menu: bool) -> void:
	_busy = true
	_signature.visible = false
	_menu_box.visible = false
	_difficulty_box.visible = false
	_confirm_box.visible = false
	_settings_box.visible = false
	Input.set_mouse_mode(Input.MOUSE_MODE_HIDDEN)
	camera.entered_darkness.connect(_fade_to_black, CONNECT_ONE_SHOT)
	await camera.play_descent()
	# Once the fade is done, sit on a completely black screen, then come back.
	await get_tree().create_timer(BLACK_HOLD).timeout
	if back_to_menu:
		MenuState.slow_fade_in = true
		get_tree().change_scene_to_file("res://scenes/main.tscn")
	else:
		get_tree().change_scene_to_file("res://scenes/game.tscn")


func _fade_to_black() -> void:
	var tween := create_tween()
	tween.tween_property(_fade, "color:a", 1.0, 0.75).set_trans(Tween.TRANS_SINE)


func _fade_from_black() -> void:
	_busy = true
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	_fade.color = Color(0, 0, 0, 1)
	var tween := create_tween()
	tween.tween_property(_fade, "color:a", 0.0, MENU_FADE_IN).set_trans(Tween.TRANS_SINE)
	tween.finished.connect(func() -> void: _busy = false)
