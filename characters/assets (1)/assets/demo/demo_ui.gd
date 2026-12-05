extends Control
## Demo interface of the Metro NPC Generator.
##
## Everything is built in code so the scene stays readable and the panel can be
## reused at any window size.  The gallery is paged: only six Character2D nodes
## exist per page, never thousands of UI elements.

const SAVE_FORMAT_JSON := 0
const SAVE_FORMAT_BINARY := 1

var manager: MetroNpcManager
var palettes: MetroPaletteSet
var registry: MetroCharacterRegistry
var settings: MetroSpawnSettings
var controller: Node
var palette_manager: MetroPaletteManager

var _model_ids: Array[StringName] = []
var _model_select: OptionButton
var _mode_select: OptionButton
var _count_spin: SpinBox
var _skin_count: SpinBox
var _upper_count: SpinBox
var _lower_count: SpinBox
var _extended_check: CheckBox
var _seed_spin: SpinBox
var _random_seed_check: CheckBox
var _map_width: SpinBox
var _map_height: SpinBox
var _min_distance: SpinBox
var _save_format: OptionButton
var _status: Label

var _preview_holder: Node2D
var _preview_character: MetroCharacter2D
var _preview_original: MetroCharacter2D
var _preview_data: MetroNpcData
var _sliders: Array[HSlider] = []
var _slider_labels: Array[Label] = []
var _swatches: Array[ColorRect] = []

var _gallery_holder: Node2D
var _gallery_characters: Array[MetroCharacter2D] = []
var _gallery_page := 0
var _gallery_label: Label

var _stat_labels: Dictionary = {}
var _stats_timer := 0.0


func setup(
	p_manager: MetroNpcManager,
	p_palettes: MetroPaletteSet,
	p_registry: MetroCharacterRegistry,
	p_settings: MetroSpawnSettings,
	p_controller: Node
) -> void:
	manager = p_manager
	palettes = p_palettes
	registry = p_registry
	settings = p_settings
	controller = p_controller
	palette_manager = manager.palette_manager
	theme = _build_theme()
	_build_left_panel()
	_build_right_panel()
	_build_stats_bar()
	_sync_settings()
	_refresh_models()
	set_process(true)


# --------------------------------------------------------------------------
# Theme and small builders
# --------------------------------------------------------------------------

func _build_theme() -> Theme:
	var result := Theme.new()
	result.default_font_size = 13
	result.set_color("font_color", "Label", Color(0.84, 0.88, 0.93))
	result.set_color("font_color", "Button", Color(0.87, 0.91, 0.96))
	result.set_color("font_color", "CheckBox", Color(0.84, 0.88, 0.93))
	result.set_color("font_color", "OptionButton", Color(0.87, 0.91, 0.96))
	result.set_stylebox("panel", "PanelContainer", _flat(Color(0.094, 0.109, 0.137, 0.97), 12, Color(0.18, 0.21, 0.27)))
	result.set_stylebox("normal", "Button", _flat(Color(0.15, 0.18, 0.23), 6))
	result.set_stylebox("hover", "Button", _flat(Color(0.20, 0.25, 0.31), 6))
	result.set_stylebox("pressed", "Button", _flat(Color(0.24, 0.35, 0.42), 6))
	result.set_stylebox("focus", "Button", _flat(Color(0.24, 0.35, 0.42, 0.0), 6, Color(0.35, 0.62, 0.75)))
	result.set_stylebox("normal", "OptionButton", _flat(Color(0.15, 0.18, 0.23), 6))
	result.set_stylebox("hover", "OptionButton", _flat(Color(0.19, 0.23, 0.29), 6))
	result.set_stylebox("pressed", "OptionButton", _flat(Color(0.20, 0.25, 0.31), 6))
	result.set_stylebox("normal", "LineEdit", _flat(Color(0.12, 0.14, 0.18), 4))
	return result


func _flat(color: Color, radius: int, border: Color = Color(0, 0, 0, 0)) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	style.corner_radius_top_left = radius
	style.corner_radius_top_right = radius
	style.corner_radius_bottom_left = radius
	style.corner_radius_bottom_right = radius
	style.content_margin_left = 8
	style.content_margin_right = 8
	style.content_margin_top = 5
	style.content_margin_bottom = 5
	if border.a > 0.0:
		style.border_color = border
		style.set_border_width_all(1)
	return style


func _panel() -> PanelContainer:
	var panel := PanelContainer.new()
	panel.mouse_filter = Control.MOUSE_FILTER_STOP
	return panel


func _label(text: String, size: int = 13, color: Color = Color(0.84, 0.88, 0.93)) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	return label


func _section(text: String) -> Label:
	return _label(text, 11, Color(0.44, 0.70, 0.86))


func _button(text: String, callback: Callable) -> Button:
	var button := Button.new()
	button.text = text
	button.pressed.connect(callback)
	return button


func _scroll_column(panel: PanelContainer) -> VBoxContainer:
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 12)
	margin.add_theme_constant_override("margin_right", 12)
	margin.add_theme_constant_override("margin_top", 10)
	margin.add_theme_constant_override("margin_bottom", 10)
	panel.add_child(margin)
	var scroll := ScrollContainer.new()
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	margin.add_child(scroll)
	var column := VBoxContainer.new()
	column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	column.add_theme_constant_override("separation", 7)
	scroll.add_child(column)
	return column


func _row(parent: VBoxContainer, caption: String, control: Control) -> void:
	var row := HBoxContainer.new()
	var label := _label(caption, 12, Color(0.68, 0.74, 0.82))
	label.custom_minimum_size.x = 108
	row.add_child(label)
	control.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	row.add_child(control)
	parent.add_child(row)


func _spin(minimum: float, maximum: float, step: float, value: float) -> SpinBox:
	var spin := SpinBox.new()
	spin.min_value = minimum
	spin.max_value = maximum
	spin.step = step
	spin.value = value
	spin.allow_greater = false
	spin.allow_lesser = false
	return spin


# --------------------------------------------------------------------------
# Left panel
# --------------------------------------------------------------------------

func _build_left_panel() -> void:
	var panel := _panel()
	panel.anchor_bottom = 1.0
	panel.offset_left = 12
	panel.offset_top = 12
	panel.offset_right = 392
	panel.offset_bottom = -122
	add_child(panel)
	var column := _scroll_column(panel)

	column.add_child(_label("METRO NPC GENERATOR", 19, Color(0.90, 0.94, 0.99)))
	column.add_child(_label(
		"Procedural recolour of the original pixel-art passengers.\nWASD / drag = pan   ·   wheel = zoom",
		11, Color(0.58, 0.64, 0.72)
	))
	column.add_child(HSeparator.new())
	column.add_child(_section("BASE CHARACTER"))
	_model_select = OptionButton.new()
	_model_select.item_selected.connect(_on_model_selected)
	column.add_child(_model_select)

	_count_spin = _spin(1, 170000, 1, 100)
	_row(column, "NPC count", _count_spin)
	column.add_child(_button("Generate N", _on_generate_count))

	_mode_select = OptionButton.new()
	for mode_name in MetroNpcManager.MODE_NAMES:
		_mode_select.add_item(mode_name)
	_mode_select.item_selected.connect(_on_mode_selected)
	_row(column, "Render mode", _mode_select)

	column.add_child(HSeparator.new())
	column.add_child(_section("PALETTE SIZE"))
	var counts_row := HBoxContainer.new()
	counts_row.add_theme_constant_override("separation", 8)
	_skin_count = _spin(1, 17, 1, 10)
	_upper_count = _spin(1, 100, 1, 20)
	_lower_count = _spin(1, 100, 1, 20)
	for pair in [["Skin", _skin_count], ["Upper", _upper_count], ["Lower", _lower_count]]:
		var box := VBoxContainer.new()
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		box.add_child(_label(pair[0], 11, Color(0.65, 0.71, 0.79)))
		pair[1].value_changed.connect(_on_palette_counts_changed)
		box.add_child(pair[1])
		counts_row.add_child(box)
	column.add_child(counts_row)
	_extended_check = CheckBox.new()
	_extended_check.text = "Extended mode 17 / 100 / 100"
	_extended_check.toggled.connect(_on_extended_toggled)
	column.add_child(_extended_check)

	column.add_child(HSeparator.new())
	column.add_child(_section("GENERATION"))
	var generate_grid := GridContainer.new()
	generate_grid.columns = 2
	generate_grid.add_theme_constant_override("h_separation", 6)
	generate_grid.add_theme_constant_override("v_separation", 6)
	for pair in [["Generate One", 1], ["Generate 100", 100], ["Generate 1 000", 1000], ["Generate 4 000", 4000]]:
		var button := _button(pair[0], _on_generate.bind(pair[1]))
		button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		generate_grid.add_child(button)
	column.add_child(generate_grid)
	column.add_child(_button("Generate 170 000 Data", _on_generate_data))
	column.add_child(_button("Spawn Population", _on_spawn_population))

	var action_row := HBoxContainer.new()
	action_row.add_theme_constant_override("separation", 6)
	var randomize := _button("Randomize Colors", _on_randomize_colors)
	randomize.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	action_row.add_child(randomize)
	var clear := _button("Clear All", _on_clear)
	clear.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	action_row.add_child(clear)
	column.add_child(action_row)

	column.add_child(HSeparator.new())
	column.add_child(_section("SEED AND MAP"))
	var seed_row := HBoxContainer.new()
	_seed_spin = _spin(0, 2147483647, 1, 12345)
	_seed_spin.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	seed_row.add_child(_seed_spin)
	_random_seed_check = CheckBox.new()
	_random_seed_check.text = "random"
	seed_row.add_child(_random_seed_check)
	_row(column, "Seed", seed_row)
	_map_width = _spin(1000, 16000, 100, 4800)
	_map_height = _spin(800, 12000, 100, 3000)
	_map_width.value_changed.connect(_on_map_changed)
	_map_height.value_changed.connect(_on_map_changed)
	_row(column, "Map width", _map_width)
	_row(column, "Map height", _map_height)
	_min_distance = _spin(0, 128, 1, 14)
	_min_distance.value_changed.connect(_on_min_distance_changed)
	_row(column, "Min distance", _min_distance)

	column.add_child(HSeparator.new())
	column.add_child(_section("POPULATION FILE"))
	_save_format = OptionButton.new()
	_save_format.add_item("JSON")
	_save_format.add_item("Binary")
	_row(column, "Format", _save_format)
	var save_row := HBoxContainer.new()
	save_row.add_theme_constant_override("separation", 6)
	var save := _button("Save", _on_save)
	save.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	save_row.add_child(save)
	var load_button := _button("Load", _on_load)
	load_button.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	save_row.add_child(load_button)
	column.add_child(save_row)

	column.add_child(HSeparator.new())
	_status = _label("Ready. Pick a character and generate.", 11, Color(0.62, 0.78, 0.68))
	_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_status.custom_minimum_size = Vector2(320, 54)
	column.add_child(_status)


# --------------------------------------------------------------------------
# Right panel: preview and gallery
# --------------------------------------------------------------------------

func _build_right_panel() -> void:
	var panel := _panel()
	panel.anchor_left = 1.0
	panel.anchor_right = 1.0
	panel.anchor_bottom = 1.0
	panel.offset_left = -404
	panel.offset_right = -12
	panel.offset_top = 12
	panel.offset_bottom = -122
	add_child(panel)
	var column := _scroll_column(panel)
	column.add_child(_section("PREVIEW · ORIGINAL / GENERATED"))
	column.add_child(_build_preview_viewport())
	column.add_child(HSeparator.new())

	for layer in 3:
		var header := HBoxContainer.new()
		header.add_child(_label(["Skin", "Upper clothes", "Lower clothes"][layer], 12, Color(0.72, 0.78, 0.86)))
		var value_label := _label("0", 11, Color(0.62, 0.86, 0.72))
		value_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		header.add_child(value_label)
		var swatch := ColorRect.new()
		swatch.custom_minimum_size = Vector2(16, 16)
		header.add_child(swatch)
		column.add_child(header)
		var slider := HSlider.new()
		slider.min_value = 0
		slider.max_value = 9
		slider.step = 1
		slider.value_changed.connect(_on_slider_changed.bind(layer))
		column.add_child(slider)
		_sliders.append(slider)
		_slider_labels.append(value_label)
		_swatches.append(swatch)

	column.add_child(_button("Randomize preview colours", _on_randomize_preview))

	column.add_child(HSeparator.new())
	var gallery_header := HBoxContainer.new()
	gallery_header.add_child(_section("GALLERY · UNIQUE VARIANTS"))
	_gallery_label = _label("empty", 11, Color(0.62, 0.68, 0.76))
	_gallery_label.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_gallery_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	gallery_header.add_child(_gallery_label)
	column.add_child(gallery_header)
	column.add_child(_build_gallery_viewport())
	var pager := HBoxContainer.new()
	pager.add_theme_constant_override("separation", 6)
	var previous := _button("◀ Previous", _on_previous_page)
	previous.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pager.add_child(previous)
	var next := _button("Next ▶", _on_next_page)
	next.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	pager.add_child(next)
	column.add_child(pager)


func _build_preview_viewport() -> SubViewportContainer:
	var container := SubViewportContainer.new()
	container.custom_minimum_size = Vector2(352, 236)
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var viewport := SubViewport.new()
	viewport.size = Vector2i(352, 236)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.transparent_bg = false
	container.add_child(viewport)
	var background := ColorRect.new()
	background.color = Color(0.075, 0.087, 0.11)
	background.size = Vector2(352, 236)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	viewport.add_child(background)
	var floor_line := ColorRect.new()
	floor_line.color = Color(0.20, 0.25, 0.31)
	floor_line.position = Vector2(18, 204)
	floor_line.size = Vector2(316, 2)
	viewport.add_child(floor_line)
	var labels := HBoxContainer.new()
	labels.position = Vector2(20, 8)
	labels.size = Vector2(312, 20)
	var original_label := _label("ORIGINAL", 10, Color(0.55, 0.61, 0.70))
	original_label.custom_minimum_size.x = 156
	original_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	labels.add_child(original_label)
	var generated_label := _label("GENERATED", 10, Color(0.48, 0.82, 0.62))
	generated_label.custom_minimum_size.x = 156
	generated_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	labels.add_child(generated_label)
	viewport.add_child(labels)
	_preview_holder = Node2D.new()
	viewport.add_child(_preview_holder)
	return container


func _build_gallery_viewport() -> SubViewportContainer:
	var container := SubViewportContainer.new()
	container.custom_minimum_size = Vector2(352, 226)
	container.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var viewport := SubViewport.new()
	viewport.size = Vector2i(352, 226)
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.transparent_bg = false
	container.add_child(viewport)
	var background := ColorRect.new()
	background.color = Color(0.075, 0.087, 0.11)
	background.size = Vector2(352, 226)
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	viewport.add_child(background)
	_gallery_holder = Node2D.new()
	viewport.add_child(_gallery_holder)
	return container


# --------------------------------------------------------------------------
# Statistics bar
# --------------------------------------------------------------------------

func _build_stats_bar() -> void:
	var panel := _panel()
	panel.anchor_right = 1.0
	panel.anchor_top = 1.0
	panel.anchor_bottom = 1.0
	panel.offset_left = 12
	panel.offset_right = -12
	panel.offset_top = -110
	panel.offset_bottom = -12
	add_child(panel)
	var margin := MarginContainer.new()
	margin.add_theme_constant_override("margin_left", 14)
	margin.add_theme_constant_override("margin_right", 14)
	margin.add_theme_constant_override("margin_top", 8)
	margin.add_theme_constant_override("margin_bottom", 8)
	panel.add_child(margin)
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 18)
	margin.add_child(row)
	var items := [
		["fps", "FPS"], ["frame", "FRAME ms"], ["generation", "GEN ms"],
		["generated", "GENERATED"], ["active", "ACTIVE"], ["rendered", "RENDERED"],
		["duplicates", "DUPLICATES"], ["chunks", "CHUNKS"], ["memory", "MEMORY MB"],
		["draw_calls", "DRAW CALLS"], ["variants", "VARIANTS"], ["mode", "MODE"],
	]
	for item in items:
		var box := VBoxContainer.new()
		box.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		box.add_child(_label(item[1], 10, Color(0.48, 0.55, 0.64)))
		var value := _label("--", 16, Color(0.86, 0.92, 0.98))
		box.add_child(value)
		row.add_child(box)
		_stat_labels[item[0]] = value


# --------------------------------------------------------------------------
# State and data
# --------------------------------------------------------------------------

func _sync_settings() -> void:
	_map_width.set_value_no_signal(settings.spawn_rect.size.x)
	_map_height.set_value_no_signal(settings.spawn_rect.size.y)
	_min_distance.set_value_no_signal(settings.min_distance)
	_seed_spin.set_value_no_signal(settings.seed_value)
	_count_spin.set_value_no_signal(maxi(settings.count, 1))
	_mode_select.select(manager.mode)
	if not ResourceLoader.exists("res://addons/metro_npc_generator/resources/palettes/metro_default.tres"):
		_extended_check.button_pressed = false


func _refresh_models() -> void:
	_model_select.clear()
	_model_ids = registry.get_model_ids()
	for model_id in _model_ids:
		var config := registry.get_config(model_id)
		_model_select.add_item(config.display_name if config != null else String(model_id))
	if _model_ids.is_empty():
		_set_status("No characters found under res://assets/characters.")
		return
	var preferred := _model_ids.find(&"crowd")
	_model_select.select(maxi(preferred, 0))
	_on_model_selected(maxi(preferred, 0))


func current_model_id() -> StringName:
	var index := _model_select.selected
	if index < 0 or index >= _model_ids.size():
		return StringName("")
	return _model_ids[index]


func _current_seed() -> int:
	if _random_seed_check.button_pressed:
		_seed_spin.value = randi() % 2147483647
	return int(_seed_spin.value)


func _default_data(model_id: StringName) -> MetroNpcData:
	var config := registry.get_config(model_id)
	var data := MetroNpcData.new()
	var skin := mini(config.default_skin_index, palettes.skin_colors.size() - 1)
	var upper := mini(config.default_upper_index, palettes.upper_colors.size() - 1)
	var lower := mini(config.default_lower_index, palettes.lower_colors.size() - 1)
	data.setup(model_id, 0, skin, upper, lower)
	data.variant_id = manager.generator.variant_id_for(model_id, skin, upper, lower)
	data.animation = registry.get_default_animation(model_id)
	return data


func _apply_preview_record(record: MetroNpcData) -> void:
	if record == null:
		return
	_preview_data = record.clone()
	_preview_data.model_id = record.model_id
	_refresh_preview_controls()
	_apply_preview_appearance()


func _refresh_preview_controls() -> void:
	if _preview_data == null:
		return
	var indices := [_preview_data.skin_index, _preview_data.upper_index, _preview_data.lower_index]
	for layer in 3:
		var limit := int(palettes.count_for(layer)) - 1
		_sliders[layer].max_value = maxi(limit, 0)
		_sliders[layer].set_value_no_signal(clampi(indices[layer], 0, maxi(limit, 0)))
		_update_slider_label(layer)


func _update_slider_label(layer: int) -> void:
	if _preview_data == null:
		return
	var index: int = [_preview_data.skin_index, _preview_data.upper_index, _preview_data.lower_index][layer]
	var color := palettes.color_for(layer, index)
	_slider_labels[layer].text = "%d  #%s" % [index, color.to_html(false)]
	_swatches[layer].color = color


# --------------------------------------------------------------------------
# Preview
# --------------------------------------------------------------------------

func _on_model_selected(index: int) -> void:
	if index < 0 or index >= _model_ids.size():
		return
	var model_id := _model_ids[index]
	_preview_data = _default_data(model_id)
	_rebuild_preview()
	_refresh_preview_controls()
	var config := registry.get_config(model_id)
	_set_status("%s · %d animations · %d variants (10/20/20)" % [
		String(model_id),
		registry.get_animation_table(model_id).size(),
		registry.get_max_combinations(model_id, palettes, int(_skin_count.value), int(_upper_count.value), int(_lower_count.value)),
	])


func _rebuild_preview() -> void:
	if _preview_original != null and is_instance_valid(_preview_original):
		_preview_original.queue_free()
	if _preview_character != null and is_instance_valid(_preview_character):
		_preview_character.queue_free()
	_preview_original = null
	_preview_character = null
	if _preview_data == null:
		return
	var config := registry.get_config(_preview_data.model_id)
	if config == null:
		return
	_preview_original = MetroCharacter2D.new()
	_preview_original.setup(config, palette_manager, _preview_data)
	_preview_original.position = Vector2(86, 204)
	_preview_original.scale = Vector2.ONE * 2.15
	_preview_original.set_comparison(true)
	_preview_holder.add_child(_preview_original)

	_preview_character = MetroCharacter2D.new()
	_preview_character.setup(config, palette_manager, _preview_data)
	_preview_character.position = Vector2(266, 204)
	_preview_character.scale = Vector2.ONE * 2.15
	_preview_holder.add_child(_preview_character)


func _apply_preview_appearance() -> void:
	if _preview_data == null:
		return
	if _preview_character != null and is_instance_valid(_preview_character):
		_preview_character.apply_appearance(_preview_data)
	if _preview_original != null and is_instance_valid(_preview_original):
		_preview_original.apply_appearance(_preview_data)


func _on_slider_changed(value: float, layer: int) -> void:
	if _preview_data == null:
		return
	var index := int(value)
	match layer:
		0:
			_preview_data.skin_index = index
		1:
			_preview_data.upper_index = index
		2:
			_preview_data.lower_index = index
	_preview_data.variant_id = manager.generator.variant_id_for(
		_preview_data.model_id,
		_preview_data.skin_index,
		_preview_data.upper_index,
		_preview_data.lower_index
	)
	_update_slider_label(layer)
	_apply_preview_appearance()


func _on_randomize_preview() -> void:
	if _preview_data == null:
		return
	_sliders[0].value = randi_range(0, int(_sliders[0].max_value))
	_sliders[1].value = randi_range(0, int(_sliders[1].max_value))
	_sliders[2].value = randi_range(0, int(_sliders[2].max_value))


# --------------------------------------------------------------------------
# Generation and population actions
# --------------------------------------------------------------------------

func _on_palette_counts_changed(_value: float = 0.0) -> void:
	manager.set_counts(int(_skin_count.value), int(_upper_count.value), int(_lower_count.value))


func _on_extended_toggled(pressed: bool) -> void:
	if pressed:
		_skin_count.set_value_no_signal(17)
		_upper_count.set_value_no_signal(100)
		_lower_count.set_value_no_signal(100)
	else:
		_skin_count.set_value_no_signal(10)
		_upper_count.set_value_no_signal(20)
		_lower_count.set_value_no_signal(20)
	_on_palette_counts_changed()
	var model_id := current_model_id()
	if not model_id.is_empty():
		_set_status("%s · capacity %d" % [
			String(model_id), manager.generator.get_max_combinations(model_id),
		])


func _on_generate(count: int) -> void:
	var model_id := current_model_id()
	if model_id.is_empty():
		return
	manager.set_seed(_current_seed())
	manager.set_counts(int(_skin_count.value), int(_upper_count.value), int(_lower_count.value))
	var capacity := manager.generator.get_max_combinations(model_id)
	var target := mini(count, capacity)
	if count == 1:
		var data := manager.generate_one(model_id)
		_after_generation(1, model_id)
		if data != null:
			_apply_preview_record(data)
		_set_status("Generated one random NPC · variant #%d" % (data.variant_id if data != null else 0))
		return
	var started := Time.get_ticks_usec()
	manager.generate(target, model_id, _extended_check.button_pressed)
	var elapsed := (Time.get_ticks_usec() - started) / 1000.0
	_after_generation(target, model_id)
	_set_status("Generated %d unique NPCs for %s in %.1f ms · mode %s" % [
		target, String(model_id), elapsed, MetroNpcManager.MODE_NAMES[manager.mode],
	])


func _on_generate_count() -> void:
	_on_generate(int(_count_spin.value))


func _on_generate_data() -> void:
	var model_id := current_model_id()
	if model_id.is_empty():
		return
	_extended_check.button_pressed = true
	manager.set_seed(_current_seed())
	manager.set_counts(17, 100, 100)
	manager.generate_data(170000, model_id, true)
	_gallery_page = 0
	_rebuild_gallery()
	if manager.population != null and not manager.population.is_empty():
		_apply_preview_record(manager.population.to_data(0))
	_set_status(
		"170 000 records stored as data in %.0f ms (no nodes created).\nPress Spawn Population to place them; Population mode streams chunks around the camera."
		% manager.generation_time_ms
	)


func _after_generation(_count: int, _model_id: StringName) -> void:
	_gallery_page = 0
	_rebuild_gallery()
	if manager.population != null and not manager.population.is_empty():
		_apply_preview_record(manager.population.to_data(0))


func _on_spawn_population() -> void:
	if manager.population == null or manager.population.is_empty():
		_set_status("No population data. Generate NPCs first.")
		return
	var started := Time.get_ticks_usec()
	manager.spawn_population()
	var elapsed := (Time.get_ticks_usec() - started) / 1000.0
	_rebuild_gallery()
	_set_status("Spawned %d NPCs in %.1f ms · %s" % [
		manager.population.size(), elapsed, MetroNpcManager.MODE_NAMES[manager.mode],
	])


func _on_mode_selected(index: int) -> void:
	manager.set_mode(index)
	_set_status("Mode: %s%s" % [
		MetroNpcManager.MODE_NAMES[index],
		" · individual nodes are capped by Max active (300)" if index == MetroNpcManager.Mode.INDIVIDUAL else "",
	])


func _on_randomize_colors() -> void:
	_on_randomize_preview()


func _on_clear() -> void:
	manager.clear_population()
	_gallery_page = 0
	_rebuild_gallery()
	_set_status("Population cleared.")


func _on_min_distance_changed(value: float) -> void:
	manager.spawner.min_distance = value


func _on_map_changed(_value: float = 0.0) -> void:
	if controller != null and controller.has_method("set_map_size"):
		controller.set_map_size(float(_map_width.value), float(_map_height.value))
		manager.spawner.reset_grid()


func _on_save() -> void:
	var binary := _save_format.selected == SAVE_FORMAT_BINARY
	var error := manager.save_population("", binary)
	if error == OK:
		var path := MetroNpcManager.SAVE_BINARY_PATH if binary else MetroNpcManager.SAVE_JSON_PATH
		_set_status("Saved %d NPCs to %s" % [manager.population.size(), ProjectSettings.globalize_path(path)])
	else:
		_set_status("Save failed: %s" % error_string(error))


func _on_load() -> void:
	var binary := _save_format.selected == SAVE_FORMAT_BINARY
	if manager.load_population("", binary):
		_gallery_page = 0
		_rebuild_gallery()
		if manager.population != null and not manager.population.is_empty():
			_apply_preview_record(manager.population.to_data(0))
		_set_status("Loaded %d NPCs." % manager.population.size())
	else:
		_set_status("Load failed: file not found or invalid format.")


# --------------------------------------------------------------------------
# Gallery
# --------------------------------------------------------------------------

func _gallery_page_count() -> int:
	if manager.population == null or manager.population.is_empty():
		return 0
	return int(ceil(manager.population.size() / 6.0))


func _rebuild_gallery() -> void:
	for character in _gallery_characters:
		if is_instance_valid(character):
			character.queue_free()
	_gallery_characters.clear()
	var pages := _gallery_page_count()
	if pages == 0:
		_gallery_label.text = "empty"
		return
	_gallery_page = clampi(_gallery_page, 0, pages - 1)
	_gallery_label.text = "page %d / %d · %d variants" % [_gallery_page + 1, pages, manager.population.size()]
	var start := _gallery_page * 6
	var positions := [
		Vector2(62, 96), Vector2(176, 96), Vector2(290, 96),
		Vector2(62, 200), Vector2(176, 200), Vector2(290, 200),
	]
	for slot in 6:
		var record_index := start + slot
		if record_index >= manager.population.size():
			break
		var record := manager.population.to_data(record_index)
		var config := registry.get_config(record.model_id)
		if config == null:
			continue
		var character := MetroCharacter2D.new()
		character.setup(config, palette_manager, record)
		character.position = positions[slot]
		character.scale = Vector2.ONE * 1.15
		_gallery_holder.add_child(character)
		_gallery_characters.append(character)


func _on_previous_page() -> void:
	if _gallery_page > 0:
		_gallery_page -= 1
		_rebuild_gallery()


func _on_next_page() -> void:
	if _gallery_page + 1 < _gallery_page_count():
		_gallery_page += 1
		_rebuild_gallery()


# --------------------------------------------------------------------------
# Statistics
# --------------------------------------------------------------------------

func _process(delta: float) -> void:
	_stats_timer += delta
	if _stats_timer < 0.25:
		return
	_stats_timer = 0.0
	_update_stats()


func _update_stats() -> void:
	if manager == null:
		return
	var stats := manager.get_stats()
	_stat_labels["fps"].text = "%d" % int(stats["fps"])
	_stat_labels["frame"].text = "%.1f" % float(stats["frame_time_ms"])
	_stat_labels["generation"].text = "%.1f" % float(stats["generation_time_ms"])
	_stat_labels["generated"].text = str(stats["generated"])
	_stat_labels["active"].text = str(stats["active"])
	_stat_labels["rendered"].text = str(stats["rendered"])
	_stat_labels["duplicates"].text = str(stats["duplicates"])
	_stat_labels["chunks"].text = "%d / %d" % [stats["active_chunks"], stats["chunk_count"]]
	_stat_labels["memory"].text = "%.1f" % float(stats["memory_mb"])
	_stat_labels["draw_calls"].text = str(stats["draw_calls"])
	_stat_labels["variants"].text = str(stats["total_variants"])
	_stat_labels["mode"].text = String(stats["mode"])


func _set_status(text: String) -> void:
	if _status != null:
		_status.text = text
