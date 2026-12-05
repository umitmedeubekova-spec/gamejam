extends Control

signal purchase_requested(item: StringName)

const PlayerStats := preload("res://survival/player_stats.gd")
const STRESS_SHADER := preload("res://survival/stress.gdshader")
const DIZZINESS_THRESHOLD := 30.0
const METER_TRACK := Color("#142a36")
const FULL_CHARGE_COLOR := Color("#73d9fa")
const LOW_CHARGE_COLOR := Color("#ffc678")
const EMPTY_CHARGE_COLOR := Color("#f27671")
const TEXT_SOFT := Color("#9cb7c2")
const BACKLIGHT := Color("#07131b")
const CHARGE_SEGMENTS := 10
const LOTS := {
	&"chocolate": "Шоколадка  +%d нервов",
	&"power_bank": "Повербанк  +%d%% заряда",
	&"talisman": "Талисман  −%d%% урона на перегон",
}

@export var max_ambient_gain_db := 4.0
@export var max_camera_roll_degrees := 0.65
@export var dizziness_camera_roll_degrees := 2.1

var shop_open: bool:
	get: return _shop.visible

var _stats: PlayerStats
var _camera: Camera3D
var _ambient: Node
var _bar: ProgressBar
var _nerve_trail: ProgressBar
var _fill := StyleBoxFlat.new()
var _charge_fill := StyleBoxFlat.new()
var _charge_segments: Array[ProgressBar] = []
var _nerves: Label
var _nerve_status: Label
var _charge: Label
var _charge_status: Label
var _wallet: Label
var _talisman: Label
var _scenario_panel: PanelContainer
var _scenario_text: Label
var _shop: PanelContainer
var _shop_toggle: Button
var _buttons: Dictionary = {}
var _screen: ColorRect
var _material := ShaderMaterial.new()
var _stress := 0.0
var _dizziness := 0.0
var _impact := 0.0
var _time := 0.0
var _display_charge := 100.0
var _recharge_flash := 0.0
var _last_charge := 100.0
var _collapse := 0.0
var _scenario_darkness := 0.0
var _scenario_alarm := false


func bind(stats: PlayerStats, camera: Camera3D, ambient: Node) -> void:
	_stats = stats
	_camera = camera
	_ambient = ambient
	_build_interface()
	_build_effect()
	_build_scenario_status()
	_stats.nerves_changed.connect(_on_nerves_changed)
	_stats.composure_changed.connect(func() -> void: _on_nerves_changed(_stats.nerves))
	_stats.headphones.charge_changed.connect(_on_charge_changed)
	_stats.wallet_changed.connect(_update_wallet)
	_stats.talisman_changed.connect(_update_talisman)
	_stats.damaged.connect(_on_damage)
	_display_charge = _stats.headphones.charge
	_last_charge = _display_charge
	_bar.value = _stats.nerves
	_nerve_trail.value = _bar.value
	_update_charge(0.0)
	_on_nerves_changed(_stats.nerves)
	_update_wallet(_stats.balance)
	_update_talisman(_stats.talisman_active)


func _build_interface() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var panel := PanelContainer.new()
	add_child(panel)
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	panel.offset_left = -316.0
	panel.offset_right = -28.0
	panel.offset_top = 50.0
	panel.add_theme_stylebox_override("panel", _instrument_style())
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 8)
	panel.add_child(column)
	_build_meters(column)
	_talisman = _label(column, "", 14)
	_talisman.add_theme_color_override("font_color", LOW_CHARGE_COLOR)
	var actions := HBoxContainer.new()
	column.add_child(actions)
	_wallet = _label(actions, "", 15)
	_wallet.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_wallet.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_shop_toggle = Button.new()
	_shop_toggle.text = "Аукцион  [M]"
	_shop_toggle.focus_mode = Control.FOCUS_NONE
	_shop_toggle.pressed.connect(toggle_shop)
	actions.add_child(_shop_toggle)

	_shop = PanelContainer.new()
	_shop.add_theme_stylebox_override("panel", _panel_style())
	column.add_child(_shop)
	var lots := VBoxContainer.new()
	_shop.add_child(lots)
	var values := [_stats.chocolate_restore, _stats.power_bank_restore,
		_stats.talisman_reduction * 100.0]
	var index := 0
	for item in LOTS:
		var button := Button.new()
		button.text = "%s  ·  %d ₸" % [LOTS[item] % roundi(values[index]), _stats.PRICES[item]]
		button.focus_mode = Control.FOCUS_NONE
		button.pressed.connect(func() -> void: purchase_requested.emit(item))
		lots.add_child(button)
		_buttons[item] = button
		index += 1
	_shop.hide()


func _build_meters(column: VBoxContainer) -> void:
	var nerves := VBoxContainer.new()
	nerves.add_theme_constant_override("separation", 3)
	column.add_child(nerves)
	_nerves = _meter_readout(nerves, "НЕРВЫ")
	var rail := Control.new()
	rail.custom_minimum_size.y = 12
	nerves.add_child(rail)
	_nerve_trail = _meter(_flat_fill(METER_TRACK), _flat_fill(Color("#8e6865")))
	rail.add_child(_nerve_trail)
	_nerve_trail.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_bar = _meter(StyleBoxEmpty.new(), _fill)
	rail.add_child(_bar)
	_bar.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for threshold in [0.15, 0.40, 0.70]:
		var tick := ColorRect.new()
		tick.color = BACKLIGHT
		tick.mouse_filter = Control.MOUSE_FILTER_IGNORE
		rail.add_child(tick)
		tick.anchor_left = threshold
		tick.anchor_right = threshold
		tick.anchor_bottom = 1.0
		tick.offset_right = 2
	_nerve_status = _label(nerves, "", 13)

	var headphones := VBoxContainer.new()
	headphones.add_theme_constant_override("separation", 3)
	column.add_child(headphones)
	_charge = _meter_readout(headphones, "ЗАРЯД НАУШНИКОВ")
	var segments := HBoxContainer.new()
	segments.add_theme_constant_override("separation", 3)
	headphones.add_child(segments)
	var empty := _flat_fill(METER_TRACK)
	for index in CHARGE_SEGMENTS:
		var segment := _meter(empty, _charge_fill)
		segment.custom_minimum_size.y = 9
		segment.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		segments.add_child(segment)
		_charge_segments.append(segment)
	_charge_status = _label(headphones, "", 13)


func _meter_readout(parent: VBoxContainer, caption: String) -> Label:
	var row := HBoxContainer.new()
	parent.add_child(row)
	var title := _label(row, caption, 13)
	title.add_theme_color_override("font_color", TEXT_SOFT)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	var value := _label(row, "", 24)
	value.custom_minimum_size.x = 83
	value.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	return value


func _meter(background: StyleBox, fill: StyleBox) -> ProgressBar:
	var meter := ProgressBar.new()
	meter.mouse_filter = Control.MOUSE_FILTER_IGNORE
	meter.max_value = 100.0
	meter.step = 0.0
	meter.show_percentage = false
	meter.add_theme_stylebox_override("background", background)
	meter.add_theme_stylebox_override("fill", fill)
	return meter


func _flat_fill(color: Color) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = color
	return style


func _instrument_style() -> StyleBoxFlat:
	var style := _panel_style()
	style.bg_color = BACKLIGHT
	style.border_color = Color("#294b5b")
	style.border_width_left = 3
	style.set_corner_radius_all(5)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		style.set_content_margin(side, 12.0)
	return style


func _panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.025, 0.046, 0.06, 0.92)
	style.border_color = Color(0.32, 0.63, 0.67, 0.65)
	style.set_border_width_all(1)
	for side in [SIDE_LEFT, SIDE_TOP, SIDE_RIGHT, SIDE_BOTTOM]:
		style.set_content_margin(side, 10.0)
	return style


func _label(parent: Control, title: String, size_px: int) -> Label:
	var label := Label.new()
	label.text = title
	label.add_theme_font_size_override("font_size", size_px)
	label.add_theme_color_override("font_color", Color(0.77, 0.93, 0.97))
	parent.add_child(label)
	return label


func _build_scenario_status() -> void:
	_scenario_panel = PanelContainer.new()
	add_child(_scenario_panel)
	_scenario_panel.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_scenario_panel.offset_left = -340.0
	_scenario_panel.offset_right = 340.0
	_scenario_panel.offset_top = -204.0
	_scenario_panel.offset_bottom = -124.0
	_scenario_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_scenario_panel.add_theme_stylebox_override("panel", _panel_style())
	_scenario_text = _label(_scenario_panel, "", 16)
	_scenario_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_scenario_text.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_scenario_panel.hide()


func set_scenario_text(text: String) -> void:
	if _scenario_text != null and _scenario_text.text != text:
		_scenario_text.text = text
		_scenario_panel.visible = not text.is_empty()


func set_scenario_lighting(darkness: float, alarm: bool) -> void:
	_scenario_darkness = darkness
	_scenario_alarm = alarm


func _build_effect() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 0
	add_child(layer)
	_screen = ColorRect.new()
	layer.add_child(_screen)
	_screen.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_screen.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_material.shader = STRESS_SHADER
	_screen.material = _material
	_screen.hide()


func set_shop_available(available: bool) -> void:
	var disabled := not available
	if _shop_toggle.disabled != disabled:
		_shop_toggle.disabled = disabled
		_shop_toggle.tooltip_text = "Аукцион доступен на остановке" if disabled else ""
	if disabled and shop_open:
		_shop.hide()


func toggle_shop() -> void:
	if not _shop_toggle.disabled:
		_shop.visible = not _shop.visible
		GameAudio.play("ui_click")


func close_shop() -> void:
	_shop.hide()


func _refresh_lots(_value: float = 0.0) -> void:
	for item in _buttons:
		_buttons[item].disabled = not _stats.can_buy(item)


func _on_nerves_changed(value: float) -> void:
	if value >= 70.0:
		_fill.bg_color = Color("#79dfc6")
	elif value >= 40.0:
		_fill.bg_color = Color("#f5d46c")
	elif value >= 15.0:
		_fill.bg_color = Color("#f39b52")
	else:
		_fill.bg_color = Color("#f06463")
	_nerves.text = "%d / 100" % (maxi(1, floori(value)) if value > 0.0 else 0)
	_nerves.add_theme_color_override("font_color", _fill.bg_color)
	if value <= 0.0:
		_nerve_status.text = "Срыв"
	elif value <= DIZZINESS_THRESHOLD:
		_nerve_status.text = "Критическое состояние"
	elif value < 70.0:
		_nerve_status.text = "Напряжение"
	else:
		_nerve_status.text = "Состояние стабильное"
	if _stats.waiting_for_elder and _stats.initial_damage_reduction > 0.0 and value > 0.0:
		_nerve_status.text += "  ·  Урон −%d%%" % roundi(_stats.initial_damage_reduction * 100.0)
	_nerve_status.add_theme_color_override("font_color", _fill.bg_color)
	_refresh_lots()


func _update_wallet(balance: int) -> void:
	_wallet.text = "Баланс  %d ₸" % balance
	_refresh_lots()


func _update_talisman(active: bool) -> void:
	_talisman.visible = active
	_talisman.text = "Талисман активен" if _stats.on_leg else "Талисман на следующий перегон"
	_refresh_lots()


func _on_charge_changed(value: float) -> void:
	if value > _last_charge:
		_recharge_flash = 1.15
	_last_charge = value
	_refresh_lots()


func _update_charge(weight: float) -> void:
	var actual := _stats.headphones.charge
	_display_charge = lerpf(_display_charge, actual, weight)
	var percent := clampi(roundi(_display_charge), 1, 100) if actual > 0.0 else 0
	_charge.text = "%d%%" % percent
	var fill_color := FULL_CHARGE_COLOR
	var status := "Надеты · Q"
	if actual <= 0.0:
		fill_color = EMPTY_CHARGE_COLOR
		status = "Разряжены · Q"
	elif not _stats.headphones.worn:
		fill_color = TEXT_SOFT
		status = "Сняты · Q"
	elif actual <= 20.0:
		fill_color = LOW_CHARGE_COLOR
		status = "Мало заряда · Q"
	if _recharge_flash > 0.0 and actual > 0.0:
		fill_color = fill_color.lerp(Color("#b5ffe1"), _recharge_flash / 1.15)
		status = "Заряд пополнен"
	if _charge_fill.bg_color != fill_color:
		_charge_fill.bg_color = fill_color
		_charge.add_theme_color_override("font_color", fill_color)
		_charge_status.add_theme_color_override("font_color", fill_color)
	_charge_status.text = status
	var charge_in_segments := _display_charge * CHARGE_SEGMENTS / 100.0
	for index in _charge_segments.size():
		_charge_segments[index].value = clampf(charge_in_segments - index, 0.0, 1.0) * 100.0


func _on_damage(amount: float) -> void:
	_impact = minf(1.0, _impact + amount * 0.18)


func set_collapse(value: float) -> void:
	_collapse = value


func _process(delta: float) -> void:
	if _stats == null:
		return
	var weight := 1.0 - exp(-delta * 10.0)
	_bar.value = lerpf(_bar.value, _stats.nerves, weight)
	_nerve_trail.value = maxf(_bar.value,
		lerpf(_nerve_trail.value, _bar.value, 1.0 - exp(-delta * 3.0)))
	_recharge_flash = maxf(0.0, _recharge_flash - delta)
	_update_charge(weight)
	_time += delta
	_stress = lerpf(_stress, clampf((70.0 - _stats.nerves) / 70.0, 0.0, 1.0), weight * 0.35)
	var dizziness_target := 0.0
	if _stats.nerves <= DIZZINESS_THRESHOLD:
		dizziness_target = lerpf(0.55, 1.0, 1.0 - _stats.nerves / DIZZINESS_THRESHOLD)
	_dizziness = lerpf(_dizziness, dizziness_target, 1.0 - exp(-delta * 3.0))
	_impact *= exp(-delta * 6.0)
	_screen.visible = _stress > 0.002 or _dizziness > 0.002 or _impact > 0.002 or _collapse > 0.0 \
		or _scenario_darkness > 0.002 or _scenario_alarm
	if _screen.visible:
		_material.set_shader_parameter(&"stress", _stress)
		_material.set_shader_parameter(&"dizziness", _dizziness)
		_material.set_shader_parameter(&"impact", _impact)
		_material.set_shader_parameter(&"collapse", _collapse)
		_material.set_shader_parameter(&"scenario_darkness", _scenario_darkness)
		_material.set_shader_parameter(&"scenario_alarm", _scenario_alarm)
	var stress_roll := sin(_time * 2.1) * _stress * _stress * max_camera_roll_degrees
	var dizziness_roll := sin(_time * 1.65) * _dizziness * dizziness_camera_roll_degrees
	_camera.rotation_degrees.z = stress_roll + dizziness_roll
	var gain := _stress * max_ambient_gain_db
	GameAudio.set_stress_gain(gain)
	_ambient.set_stress_gain(gain)


func _exit_tree() -> void:
	GameAudio.set_stress_gain(0.0)
