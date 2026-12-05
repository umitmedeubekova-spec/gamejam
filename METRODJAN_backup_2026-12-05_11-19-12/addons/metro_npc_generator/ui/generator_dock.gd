@tool
extends Control
## Editor dock of the Metro NPC Generator.
##
## Editor-only logic lives here.  The runtime generator in core/ has no
## dependency on this panel and works in exported games.

const PALETTE_PATH := "res://addons/metro_npc_generator/resources/palettes/metro_default.tres"
const SPAWN_SETTINGS_PATH := "res://addons/metro_npc_generator/resources/spawn_settings.tres"
const MASK_SHADER := preload("res://addons/metro_npc_generator/shaders/character_mask.gdshader")

var registry: MetroCharacterRegistry
var palettes: MetroPaletteSet
var palette_manager: MetroPaletteManager
var generator: MetroNpcGenerator
var spawn_settings: MetroSpawnSettings

var _model_select: OptionButton
var _animation_select: OptionButton
var _capacity_label: Label
var _validation_label: Label
var _status_label: RichTextLabel
var _original_check: CheckBox
var _mask_check: CheckBox
var _mask_view: TextureRect
var _preview_holder: Node2D
var _preview_character: MetroCharacter2D
var _preview_data: MetroNpcData
var _sliders: Array[HSlider] = []
var _value_labels: Array[Label] = []
var _swatch_rows: Array[HFlowContainer] = []
var _min_distance: SpinBox
var _max_attempts: SpinBox
var _max_active: SpinBox
var _model_ids: Array[StringName] = []


func _ready() -> void:
	custom_minimum_size = Vector2(340, 420)
	size_flags_horizontal = Control.SIZE_EXPAND_FILL
	registry = MetroCharacterRegistry.new()
	registry.discover()
	palettes = _load_palettes()
	palette_manager = MetroPaletteManager.new(palettes)
	generator = MetroNpcGenerator.new(registry, palettes)
	spawn_settings = _load_spawn_settings()
	_build_ui()
	_refresh_models()


func _load_palettes() -> MetroPaletteSet:
	if ResourceLoader.exists(PALETTE_PATH):
		var loaded := load(PALETTE_PATH) as MetroPaletteSet
		if loaded != null and loaded.skin_colors.size() >= 10:
			return loaded
	return MetroPaletteSet.make_default()


func _load_spawn_settings() -> MetroSpawnSettings:
	if ResourceLoader.exists(SPAWN_SETTINGS_PATH):
		var loaded := load(SPAWN_SETTINGS_PATH) as MetroSpawnSettings
		if loaded != null:
			return loaded
	return MetroSpawnSettings.new()


func _build_ui() -> void:
	var scroll := ScrollContainer.new()
	scroll.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	add_child(scroll)
	var margin := MarginContainer.new()
	margin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	margin.add_theme_constant_override("margin_left", 10)
	margin.add_theme_constant_override("margin_right", 10)
	margin.add_theme_constant_override("margin_top", 10)
	margin.add_theme_constant_override("margin_bottom", 10)
	scroll.add_child(margin)
	var root := VBoxContainer.new()
	root.add_theme_constant_override("separation", 8)
	margin.add_child(root)

	var title := Label.new()
	title.text = "METRO NPC GENERATOR"
	title.add_theme_font_size_override("font_size", 17)
	root.add_child(title)
	var subtitle := Label.new()
	subtitle.text = "Original atlases · RGB masks · palette swapping"
	subtitle.add_theme_color_override("font_color", Color(0.6, 0.65, 0.72))
	subtitle.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	root.add_child(subtitle)

	root.add_child(HSeparator.new())
	root.add_child(_section_label("BASE CHARACTER"))
	_model_select = OptionButton.new()
	_model_select.item_selected.connect(_on_model_selected)
	root.add_child(_model_select)
	_capacity_label = Label.new()
	_capacity_label.add_theme_color_override("font_color", Color(0.55, 0.85, 0.65))
	root.add_child(_capacity_label)

	_animation_select = OptionButton.new()
	_animation_select.item_selected.connect(_on_animation_selected)
	var animation_row := HBoxContainer.new()
	var animation_label := Label.new()
	animation_label.text = "Animation"
	animation_label.custom_minimum_size.x = 90
	animation_row.add_child(animation_label)
	animation_row.add_child(_animation_select)
	root.add_child(animation_row)

	root.add_child(_build_preview())
	root.add_child(HSeparator.new())

	root.add_child(_section_label("APPEARANCE"))
	_build_slider(root, "Skin", 0)
	_build_slider(root, "Upper", 1)
	_build_slider(root, "Lower", 2)

	var randomize_button := Button.new()
	randomize_button.text = "Randomize colours"
	randomize_button.pressed.connect(_randomize_preview)
	root.add_child(randomize_button)
	_original_check = CheckBox.new()
	_original_check.text = "Show original (compare)"
	_original_check.toggled.connect(_on_original_toggled)
	root.add_child(_original_check)

	root.add_child(HSeparator.new())
	root.add_child(_section_label("PALETTE"))
	for layer in 3:
		var swatches := HFlowContainer.new()
		swatches.add_theme_constant_override("h_separation", 3)
		swatches.add_theme_constant_override("v_separation", 3)
		root.add_child(swatches)
		_swatch_rows.append(swatches)
	var edit_palette := Button.new()
	edit_palette.text = "Edit palette resource in Inspector"
	edit_palette.pressed.connect(func() -> void: EditorInterface.edit_resource(palettes))
	root.add_child(edit_palette)

	root.add_child(HSeparator.new())
	root.add_child(_section_label("COLOUR MASK"))
	_mask_check = CheckBox.new()
	_mask_check.text = "Show RGB mask (R skin / G upper / B lower)"
	_mask_check.button_pressed = true
	_mask_check.toggled.connect(_on_mask_toggled)
	root.add_child(_mask_check)
	_mask_view = TextureRect.new()
	_mask_view.custom_minimum_size = Vector2(300, 240)
	_mask_view.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_mask_view.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	var mask_material := ShaderMaterial.new()
	mask_material.shader = MASK_SHADER
	_mask_view.material = mask_material
	root.add_child(_mask_view)
	var mask_validate := Button.new()
	mask_validate.text = "Validate masks of all models"
	mask_validate.pressed.connect(_on_validate_masks)
	root.add_child(mask_validate)

	root.add_child(HSeparator.new())
	root.add_child(_section_label("UNIQUENESS"))
	var uniqueness_row := HBoxContainer.new()
	var validate_standard := Button.new()
	validate_standard.text = "Check 4 000"
	validate_standard.pressed.connect(_on_validate_uniqueness.bind(false))
	uniqueness_row.add_child(validate_standard)
	var validate_extended := Button.new()
	validate_extended.text = "Check 170 000"
	validate_extended.pressed.connect(_on_validate_uniqueness.bind(true))
	uniqueness_row.add_child(validate_extended)
	root.add_child(uniqueness_row)
	_validation_label = Label.new()
	_validation_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_validation_label.add_theme_color_override("font_color", Color(0.75, 0.78, 0.84))
	root.add_child(_validation_label)

	root.add_child(HSeparator.new())
	root.add_child(_section_label("SPAWN DEFAULTS"))
	_min_distance = _add_spin(root, "Min distance", 0.0, 256.0, 1.0, spawn_settings.min_distance)
	_max_attempts = _add_spin(root, "Max attempts", 1, 512, 1, spawn_settings.max_attempts)
	_max_active = _add_spin(root, "Max active NPC", 1, 4000, 1, spawn_settings.max_active_npcs)
	var save_spawn := Button.new()
	save_spawn.text = "Save spawn settings resource"
	save_spawn.pressed.connect(_on_save_spawn_settings)
	root.add_child(save_spawn)

	root.add_child(HSeparator.new())
	_status_label = RichTextLabel.new()
	_status_label.fit_content = true
	_status_label.scroll_active = false
	_status_label.custom_minimum_size = Vector2(300, 80)
	root.add_child(_status_label)


func _build_preview() -> Control:
	var container := SubViewportContainer.new()
	container.custom_minimum_size = Vector2(300, 240)
	container.stretch = true
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var viewport := SubViewport.new()
	viewport.size = Vector2i(300, 240)
	viewport.transparent_bg = false
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	container.add_child(viewport)
	var background := ColorRect.new()
	background.color = Color(0.10, 0.11, 0.14)
	background.size = Vector2(300, 240)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	viewport.add_child(background)
	var floor_line := ColorRect.new()
	floor_line.color = Color(0.20, 0.24, 0.30)
	floor_line.position = Vector2(30, 200)
	floor_line.size = Vector2(240, 2)
	viewport.add_child(floor_line)
	_preview_holder = Node2D.new()
	_preview_holder.position = Vector2(150, 200)
	viewport.add_child(_preview_holder)
	return container


func _build_slider(parent: VBoxContainer, label_text: String, layer: int) -> void:
	var header := HBoxContainer.new()
	var label := Label.new()
	label.text = label_text
	label.custom_minimum_size.x = 90
	header.add_child(label)
	var value_label := Label.new()
	value_label.text = "--"
	value_label.add_theme_color_override("font_color", Color(0.72, 0.78, 0.88))
	header.add_child(value_label)
	parent.add_child(header)
	var slider := HSlider.new()
	slider.min_value = 0
	slider.max_value = 9
	slider.step = 1
	slider.value_changed.connect(_on_slider_changed.bind(layer))
	parent.add_child(slider)
	_sliders.append(slider)
	_value_labels.append(value_label)


func _add_spin(parent: VBoxContainer, label_text: String, minimum: float, maximum: float, step: float, value: float) -> SpinBox:
	var row := HBoxContainer.new()
	var label := Label.new()
	label.text = label_text
	label.custom_minimum_size.x = 120
	row.add_child(label)
	var spin := SpinBox.new()
	spin.min_value = minimum
	spin.max_value = maximum
	spin.step = step
	spin.value = value
	spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(spin)
	parent.add_child(row)
	return spin


func _section_label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", 11)
	label.add_theme_color_override("font_color", Color(0.48, 0.72, 0.88))
	return label


func _refresh_models() -> void:
	_model_select.clear()
	_model_ids = registry.get_model_ids()
	for model_id in _model_ids:
		var config := registry.get_config(model_id)
		_model_select.add_item(config.display_name if config != null else String(model_id))
	if _model_ids.is_empty():
		_status_label.text = "[color=#ff9a9a]No characters found in res://assets/characters.[/color]"
		return
	_model_select.select(0)
	_on_model_selected(0)
	if not registry.warnings.is_empty():
		_status_label.text = "[color=#ffcc88]%s[/color]" % "\n".join(registry.warnings)


func current_model_id() -> StringName:
	var index := _model_select.selected
	if index < 0 or index >= _model_ids.size():
		return StringName("")
	return _model_ids[index]


func _on_model_selected(index: int) -> void:
	if index < 0 or index >= _model_ids.size():
		return
	var model_id := _model_ids[index]
	var config := registry.get_config(model_id)
	_refresh_animation_list(model_id)
	_update_capacity(model_id)
	# Model-specific default indices keep the preview close to the original art.
	_preview_data = MetroNpcData.new()
	_preview_data.setup(
		model_id,
		0,
		mini(config.default_skin_index, palettes.skin_colors.size() - 1),
		mini(config.default_upper_index, palettes.upper_colors.size() - 1),
		mini(config.default_lower_index, palettes.lower_colors.size() - 1)
	)
	_update_sliders(config, model_id)
	_rebuild_preview()
	_refresh_mask_view()
	_refresh_swatches()


func _refresh_animation_list(model_id: StringName) -> void:
	_animation_select.clear()
	var frames := registry.get_config(model_id).load_frames()
	if frames == null:
		return
	for animation in frames.get_animation_names():
		_animation_select.add_item(animation)
	_animation_select.select(0)


func _update_capacity(model_id: StringName) -> void:
	var standard := registry.get_max_combinations(model_id, palettes, 10, 20, 20)
	var extended := registry.get_max_combinations(model_id, palettes, 17, 100, 100)
	_capacity_label.text = "Standard: %d variants    Extended: %d" % [standard, extended]


func _update_sliders(config: MetroCharacterConfig, model_id: StringName) -> void:
	var limits := [
		mini(generator.skin_count, palettes.skin_colors.size()),
		mini(generator.upper_count, palettes.upper_colors.size()),
		mini(generator.lower_count, palettes.lower_colors.size()),
	]
	for layer in 3:
		_sliders[layer].max_value = maxi(limits[layer] - 1, 0)
		var index: int = [config.default_skin_index, config.default_upper_index, config.default_lower_index][layer]
		_sliders[layer].set_value_no_signal(mini(index, int(_sliders[layer].max_value)))
		_update_value_label(layer, int(_sliders[layer].value))
	_sliders[0].editable = config.has_skin
	_sliders[1].editable = config.has_upper
	_sliders[2].editable = config.has_lower


func _update_value_label(layer: int, index: int) -> void:
	var color := palettes.color_for(layer, index)
	_value_labels[layer].text = "%d · #%s" % [index, color.to_html(false)]


func _on_slider_changed(value: float, layer: int) -> void:
	var index := int(value)
	_update_value_label(layer, index)
	if _preview_data == null:
		return
	match layer:
		0:
			_preview_data.skin_index = index
		1:
			_preview_data.upper_index = index
		2:
			_preview_data.lower_index = index
	if _preview_character != null:
		_preview_character.apply_appearance(_preview_data)


func _randomize_preview() -> void:
	if _preview_data == null:
		return
	_sliders[0].value = randi_range(0, int(_sliders[0].max_value))
	_sliders[1].value = randi_range(0, int(_sliders[1].max_value))
	_sliders[2].value = randi_range(0, int(_sliders[2].max_value))


func _rebuild_preview() -> void:
	if _preview_character != null and is_instance_valid(_preview_character):
		_preview_character.queue_free()
		_preview_character = null
	if _preview_data == null:
		return
	var config := registry.get_config(_preview_data.model_id)
	if config == null:
		return
	_preview_character = MetroCharacter2D.new()
	_preview_character.setup(config, palette_manager, _preview_data)
	_preview_character.position = Vector2.ZERO
	_preview_character.scale = Vector2.ONE * 2.6
	_preview_holder.add_child(_preview_character)
	_on_animation_selected(maxi(_animation_select.selected, 0))


func _on_animation_selected(index: int) -> void:
	if _preview_character == null or index < 0 or index >= _animation_select.item_count:
		return
	_preview_character.play_animation(StringName(_animation_select.get_item_text(index)))


func _on_original_toggled(pressed: bool) -> void:
	if _preview_character != null:
		_preview_character.set_comparison(pressed)


func _refresh_swatches() -> void:
	for layer in 3:
		var row := _swatch_rows[layer]
		for child in row.get_children():
			child.queue_free()
		var count := mini(palettes.count_for(layer), 24)
		for index in count:
			var color := palettes.color_for(layer, index)
			var swatch := ColorRect.new()
			swatch.color = color
			swatch.custom_minimum_size = Vector2(15, 15)
			swatch.tooltip_text = "%s[%d] #%s" % [MetroCharacterConfig.LAYER_NAMES[layer], index, color.to_html(false)]
			swatch.gui_input.connect(func(event: InputEvent) -> void:
				if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
					_sliders[layer].value = index
			)
			row.add_child(swatch)


func _refresh_mask_view() -> void:
	var model_id := current_model_id()
	if model_id.is_empty():
		return
	var config := registry.get_config(model_id)
	var mask := config.load_mask()
	_mask_view.texture = mask
	var material := _mask_view.material as ShaderMaterial
	if material != null and mask != null:
		material.set_shader_parameter("mask_tex", mask)
	_mask_view.visible = _mask_check.button_pressed and mask != null


func _on_mask_toggled(pressed: bool) -> void:
	_mask_view.visible = pressed and _mask_view.texture != null


func _on_validate_masks() -> void:
	var report := registry.validate_masks()
	var failures := 0
	var lines := PackedStringArray()
	for entry in report:
		if not entry["ok"]:
			failures += 1
			lines.append("%s: %s" % [entry["model_id"], ", ".join(entry["errors"])])
		else:
			lines.append("%s: OK %s" % [entry["model_id"], entry.get("coverage", {})])
	_status_label.text = "[color=%s]%s[/color]" % [
		"#8fd18f" if failures == 0 else "#ff9a9a",
		"\n".join(lines),
	]


func _on_validate_uniqueness(extended: bool) -> void:
	var model_id := current_model_id()
	if model_id.is_empty():
		return
	var report := generator.validate_uniqueness(model_id, extended)
	_validation_label.text = "%s: %d variants, %d duplicates, %d palette duplicates, %.1f ms" % [
		report["model_id"], report["generated"], report["duplicates"], report["palette_duplicates"], report["time_ms"]
	]
	_status_label.text = "[color=%s]%s[/color]" % [
		"#8fd18f" if report["ok"] else "#ff9a9a",
		"Uniqueness check %s" % ("passed" if report["ok"] else "FAILED"),
	]


func _on_save_spawn_settings() -> void:
	spawn_settings.min_distance = _min_distance.value
	spawn_settings.max_attempts = int(_max_attempts.value)
	spawn_settings.max_active_npcs = int(_max_active.value)
	var error := ResourceSaver.save(spawn_settings, SPAWN_SETTINGS_PATH)
	_status_label.text = "Spawn settings: %s" % error_string(error)
