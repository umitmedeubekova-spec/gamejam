extends CanvasLayer
## Modern Dialogue UI из ТЗ: имя, портрет, текст с печатью, варианты ответа.
## Теми же экранами идут «Дешифровка», финальные сцены, титры и журнал
## осколков. Всё строится кодом, отдельной темы не требует.

signal finished
signal line_shown(speaker: String)
signal confirmed
signal journal_closed

const TYPE_SPEED := 46.0
const PANEL_WIDTH := 1000.0
const PANEL_MAX_WIDTH := 1000.0
const PANEL_MARGIN := 24.0

const COLOR_BG := Color(0.055, 0.048, 0.022, 0.97)
const COLOR_ACCENT := Color("#F2B705")
const COLOR_TITLE := Color("#FFC933")
const COLOR_BODY := Color("#F4EAD0")
const COLOR_LABEL := Color("#C9A227")
const COLOR_DARK := Color("#1A1400")
const COLOR_BLACK := Color(0.012, 0.011, 0.008, 1.0)

var _root: Control
var _panel_layer: MarginContainer
var _panel: PanelContainer
var _portrait: Label
var _speaker: Label
var _body: Label
var _hint: Label
var _choices_box: HBoxContainer
var _confirm_button: Button
var _black: ColorRect
var _black_box: VBoxContainer
var _black_title: Label
var _black_speaker: Label
var _black_body: Label
var _black_hint: Label
var _black_choices: HBoxContainer
var _decoding_box: VBoxContainer
var _credits_clip: Control
var _credits_box: VBoxContainer
var _journal: ColorRect
var _journal_list: VBoxContainer
var _journal_title: Label

var _mode := ""
var _open := false
var _lines: Array = []
var _cursor := -1
var _reply_speaker := ""
var _phase := "idle"
var _typing := false
var _typed := 0.0
var _pending_choices: Array = []
var _choice_reply := ""
var _confirm_ready := false
var _decoding_lines: Array = []
var _decoding_index := 0
var _credits_tween: Tween
var _fade_rect: ColorRect
var _fade_tween: Tween


func _ready() -> void:
	layer = 60
	_build()


func _build() -> void:
	_root = Control.new()
	_root.name = "DialogueRoot"
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_root.mouse_filter = Control.MOUSE_FILTER_STOP
	_root.hide()
	add_child(_root)

	_panel_layer = MarginContainer.new()
	_panel_layer.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_panel_layer.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side in ["left", "right", "top", "bottom"]:
		_panel_layer.add_theme_constant_override("margin_" + side, int(PANEL_MARGIN))
	_root.add_child(_panel_layer)

	var column := VBoxContainer.new()
	column.alignment = BoxContainer.ALIGNMENT_END
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_panel_layer.add_child(column)

	_panel = PanelContainer.new()
	_panel.custom_minimum_size = Vector2(PANEL_WIDTH, 0.0)
	_panel.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_panel.add_theme_stylebox_override("panel", _panel_style())
	column.add_child(_panel)

	var holder := HBoxContainer.new()
	holder.add_theme_constant_override("separation", 18)
	_panel.add_child(holder)
	var portrait_frame := PanelContainer.new()
	portrait_frame.custom_minimum_size = Vector2(78, 78)
	portrait_frame.add_theme_stylebox_override("panel", _portrait_style())
	holder.add_child(portrait_frame)
	_portrait = Label.new()
	_portrait.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_portrait.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_portrait.add_theme_font_size_override("font_size", 26)
	_portrait.add_theme_color_override("font_color", COLOR_TITLE)
	_portrait.mouse_filter = Control.MOUSE_FILTER_IGNORE
	portrait_frame.add_child(_portrait)

	var text_column := VBoxContainer.new()
	text_column.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	text_column.add_theme_constant_override("separation", 8)
	holder.add_child(text_column)

	_speaker = _make_label("", 16, COLOR_ACCENT)
	text_column.add_child(_speaker)
	_body = _make_label("", 19, COLOR_BODY)
	_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_body.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	_body.custom_minimum_size = Vector2(0, 54)
	text_column.add_child(_body)

	var footer := HBoxContainer.new()
	footer.add_theme_constant_override("separation", 12)
	text_column.add_child(footer)
	_hint = _make_label("", 13, COLOR_LABEL)
	_hint.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_hint.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	footer.add_child(_hint)
	_choices_box = HBoxContainer.new()
	_choices_box.add_theme_constant_override("separation", 10)
	footer.add_child(_choices_box)
	_confirm_button = _make_button("Подтвердить курбан", true)
	_confirm_button.disabled = true
	_confirm_button.hide()
	_confirm_button.pressed.connect(_on_confirm_pressed)
	footer.add_child(_confirm_button)

	_black = ColorRect.new()
	_black.color = COLOR_BLACK
	_black.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_black.hide()
	_root.add_child(_black)

	var black_margin := MarginContainer.new()
	black_margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	black_margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for side in ["left", "right", "top", "bottom"]:
		black_margin.add_theme_constant_override("margin_" + side, 64)
	_black.add_child(black_margin)
	var black_center := CenterContainer.new()
	black_center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	black_margin.add_child(black_center)
	_black_box = VBoxContainer.new()
	_black_box.custom_minimum_size = Vector2(860, 0)
	_black_box.add_theme_constant_override("separation", 18)
	_black_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	black_center.add_child(_black_box)
	_black_title = _make_label("", 22, COLOR_TITLE)
	_black_box.add_child(_black_title)
	_black_speaker = _make_label("", 16, COLOR_ACCENT)
	_black_box.add_child(_black_speaker)
	_black_body = _make_label("", 22, COLOR_BODY)
	_black_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_black_body.visible_characters_behavior = TextServer.VC_CHARS_AFTER_SHAPING
	_black_box.add_child(_black_body)
	_black_hint = _make_label("", 13, COLOR_LABEL)
	_black_box.add_child(_black_hint)
	_black_choices = HBoxContainer.new()
	_black_choices.add_theme_constant_override("separation", 10)
	_black_box.add_child(_black_choices)
	_decoding_box = VBoxContainer.new()
	_decoding_box.add_theme_constant_override("separation", 10)
	_black_box.add_child(_decoding_box)
	_decoding_box.hide()

	_credits_clip = Control.new()
	_credits_clip.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_credits_clip.clip_contents = true
	_credits_clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_credits_clip.hide()
	_root.add_child(_credits_clip)
	_credits_box = VBoxContainer.new()
	_credits_box.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	_credits_box.add_theme_constant_override("separation", 10)
	_credits_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_credits_clip.add_child(_credits_box)

	_journal = ColorRect.new()
	_journal.color = Color(0.02, 0.018, 0.012, 0.96)
	_journal.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_journal.mouse_filter = Control.MOUSE_FILTER_STOP
	_journal.hide()
	_root.add_child(_journal)
	var journal_margin := MarginContainer.new()
	journal_margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]:
		journal_margin.add_theme_constant_override("margin_" + side, 60)
	_journal.add_child(journal_margin)
	var journal_column := VBoxContainer.new()
	journal_column.add_theme_constant_override("separation", 14)
	journal_margin.add_child(journal_column)
	_journal_title = _make_label("ЖУРНАЛ · ОСКОЛКИ", 24, COLOR_TITLE)
	journal_column.add_child(_journal_title)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	journal_column.add_child(scroll)
	_journal_list = VBoxContainer.new()
	_journal_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_journal_list.add_theme_constant_override("separation", 12)
	scroll.add_child(_journal_list)
	var close := _make_button("Закрыть (J)", false)
	close.pressed.connect(close_journal)
	journal_column.add_child(close)

	_fade_rect = ColorRect.new()
	_fade_rect.color = Color(0.0, 0.0, 0.0, 0.0)
	_fade_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade_rect)

	get_viewport().size_changed.connect(_fit_width)


func _fit_width() -> void:
	if _panel == null:
		return
	var width := minf(PANEL_MAX_WIDTH, get_viewport().get_visible_rect().size.x - PANEL_MARGIN * 2.0)
	_panel.custom_minimum_size.x = maxf(width, 320.0)


func is_open() -> bool:
	return _open


func play_panel(lines: Array, options: Dictionary = {}) -> void:
	_show_root()
	_mode = str(options.get("mode", "panel"))
	_reply_speaker = str(options.get("reply_speaker", ""))
	_lines = lines
	_cursor = -1
	_hint.text = ""
	_confirm_button.hide()
	_confirm_button.disabled = true
	_confirm_ready = false
	_clear_choices()
	if _mode == "black":
		_panel_layer.hide()
		_black.show()
		_black_title.text = str(options.get("title", ""))
		_black_title.visible = not _black_title.text.is_empty()
		_credits_clip.hide()
		_black_box.show()
		_decoding_box.hide()
		_next_line()
	else:
		_black.hide()
		_panel_layer.show()
		_next_line()


func play_black(lines: Array, options: Dictionary = {}) -> void:
	play_panel(lines, {"mode": "black", "title": str(options.get("title", "")),
		"reply_speaker": str(options.get("reply_speaker", ""))})


func show_kurban_choice(options: Array, confirm_label: String, prompt: String) -> void:
	_show_root()
	_mode = "confirm"
	_panel_layer.show()
	_black.hide()
	_credits_clip.hide()
	_confirm_button.text = confirm_label
	_confirm_button.disabled = true
	_confirm_button.show()
	_confirm_ready = false
	_speaker.text = "АЛГОРИТМ"
	_portrait.text = "АЛГ"
	_body.text = prompt
	_body.visible_characters = -1
	_typing = false
	_hint.text = "Выберите реплику, чтобы подтвердить курбан"
	_clear_choices()
	for index in options.size():
		var option: Dictionary = options[index]
		var button := _make_button(str(option.get("text", "")), false)
		button.pressed.connect(_on_confirm_option.bind(index, option))
		_choices_box.add_child(button)
	_open = true


func show_decoding(lines: Array) -> void:
	_show_root()
	_mode = "decoding"
	_panel_layer.hide()
	_black.show()
	_credits_clip.hide()
	_black_box.show()
	_black_title.text = "ДЕШИФРОВКА"
	_black_title.show()
	_black_speaker.text = ""
	_black_speaker.hide()
	_black_body.text = ""
	_black_body.hide()
	_black_hint.text = "ЛКМ / Enter — следующая строка"
	_clear_black_choices()
	_decoding_box.show()
	for child in _decoding_box.get_children():
		child.queue_free()
	_decoding_lines = lines
	_decoding_index = 0
	_open = true


func play_credits(lines: Array) -> void:
	_show_root()
	_mode = "credits"
	_panel_layer.hide()
	_black.hide()
	_credits_clip.show()
	_credits_clip.move_to_front()
	_clear_credits()
	var game_title := str(ProjectSettings.get_setting("application/config/name"))
	for line in lines:
		var text := str(line)
		var label := _make_label(text, 18, COLOR_BODY if not text.is_empty() else COLOR_BODY)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		if text == game_title:
			label.add_theme_font_size_override("font_size", 34)
			label.add_theme_color_override("font_color", COLOR_TITLE)
		elif text == "Линия А":
			label.add_theme_color_override("font_color", COLOR_ACCENT)
		_credits_box.add_child(label)
	_credits_box.position = Vector2(0, get_viewport().get_visible_rect().size.y)
	_credits_box.size.x = get_viewport().get_visible_rect().size.x
	var travel := maxf(14.0, float(lines.size()) * 1.45)
	_credits_tween = create_tween()
	_credits_tween.tween_property(_credits_box, "position:y",
		-_credits_box.get_combined_minimum_size().y, travel)
	_credits_tween.tween_callback(_on_credits_done)
	_open = true


func show_journal(shards: Array, collected: Array, found_count: int, secrets: Array[String] = []) -> void:
	_show_root()
	_mode = "journal"
	_panel_layer.hide()
	_black.hide()
	_credits_clip.hide()
	_journal.show()
	_journal.move_to_front()
	_journal_title.text = "ЖУРНАЛ · ОСКОЛКИ %d / %d" % [found_count, shards.size()]
	for child in _journal_list.get_children():
		child.queue_free()
	for index in shards.size():
		var shard: Dictionary = shards[index]
		var found: bool = index in collected
		var entry := VBoxContainer.new()
		entry.add_theme_constant_override("separation", 4)
		var title := _make_label(str(shard.get("title", "Осколок %d" % (index + 1))),
			17, COLOR_TITLE if found else Color(0.45, 0.41, 0.32, 1.0))
		entry.add_child(title)
		if found:
			var note := _make_label(str(shard.get("note", "")), 13, COLOR_LABEL)
			note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			entry.add_child(note)
			var text := _make_label(str(shard.get("text", "")), 16, COLOR_BODY)
			text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			entry.add_child(text)
		_journal_list.add_child(entry)
	if not secrets.is_empty():
		_journal_list.add_child(_make_label("СЕКРЕТНЫЕ ДОСТИЖЕНИЯ", 17, COLOR_TITLE))
		for title in secrets:
			_journal_list.add_child(_make_label(title, 16, COLOR_BODY))
	_open = true


func close_journal() -> void:
	if _mode != "journal":
		return
	_journal.hide()
	_open = false
	_mode = ""
	_root.hide()
	journal_closed.emit()


func fade_to(alpha: float, seconds: float) -> void:
	_fade_rect.move_to_front()
	if _fade_tween != null and _fade_tween.is_valid():
		_fade_tween.kill()
	_fade_tween = create_tween()
	_fade_tween.tween_property(_fade_rect, "color:a", alpha, seconds)


func is_fading() -> bool:
	return _fade_rect.color.a > 0.01


func close() -> void:
	_open = false
	_mode = ""
	_typing = false
	if _credits_tween != null and _credits_tween.is_valid():
		_credits_tween.kill()
	_root.hide()
	_panel_layer.hide()
	_black.hide()
	_credits_clip.hide()
	_journal.hide()


func _show_root() -> void:
	_root.show()
	_roots_layer()
	_open = true
	_fit_width()


func _roots_layer() -> void:
	_root.move_to_front()


func _next_line() -> void:
	_cursor += 1
	if _cursor >= _lines.size():
		_finish_sequence()
		return
	var line: Dictionary = _lines[_cursor]
	_pending_choices = line.get("choices", []) if line.get("choices", []) is Array else []
	_choice_reply = ""
	_confirm_ready = false
	var speaker := str(line.get("speaker", ""))
	var text := str(line.get("text", ""))
	line_shown.emit(speaker)
	if _mode == "black":
		_black_speaker.text = speaker
		_black_speaker.visible = not speaker.is_empty()
		_black_body.text = text
		_black_body.visible_characters = -1
		_black_body.show()
		_clear_black_choices()
		if not _pending_choices.is_empty():
			_phase = "choice"
			_build_black_choices()
		else:
			_phase = "ready"
			_black_hint.text = "ЛКМ / Enter — дальше"
		return
	_set_speaker(speaker)
	_body.text = text
	_body.visible_characters = 0
	_typed = 0.0
	_typing = true
	_phase = "typing"
	_hint.text = ""
	_clear_choices()


func _set_speaker(speaker: String) -> void:
	_speaker.text = speaker
	_speaker.visible = not speaker.is_empty()
	_portrait.text = _initials(speaker)


func _initials(speaker: String) -> String:
	var words := speaker.split(" ", false)
	if words.is_empty():
		return "?"
	if words.size() == 1:
		return words[0].substr(0, 3)
	return (words[0].substr(0, 1) + words[1].substr(0, 1)).to_upper()


func _process(delta: float) -> void:
	if not _open or _mode != "panel" or not _typing:
		return
	_typed += delta * TYPE_SPEED
	var total := _body.get_total_character_count()
	if int(_typed) >= total:
		_complete_typing()
	else:
		_body.visible_characters = int(_typed)


func _complete_typing() -> void:
	_typing = false
	_body.visible_characters = -1
	_phase = "ready"
	if not _pending_choices.is_empty():
		_phase = "choice"
		_hint.text = "Выберите ответ"
		for index in _pending_choices.size():
			var option: Dictionary = _pending_choices[index]
			var button := _make_button(str(option.get("text", "")), false)
			button.pressed.connect(_on_line_choice.bind(index))
			_choices_box.add_child(button)
	else:
		_hint.text = "ЛКМ / Enter — дальше"


func _on_line_choice(index: int) -> void:
	if index < 0 or index >= _pending_choices.size():
		return
	var option: Dictionary = _pending_choices[index]
	_choice_reply = str(option.get("reply", ""))
	var reply_speaker := _speaker.text
	if reply_speaker == "ГГ" and not _reply_speaker.is_empty():
		reply_speaker = _reply_speaker
	_set_speaker(reply_speaker)
	_body.text = _choice_reply
	_body.visible_characters = -1
	_typing = false
	_phase = "reply"
	_clear_choices()
	_hint.text = "ЛКМ / Enter — дальше"


func _build_black_choices() -> void:
	_black_hint.text = "Выберите ответ"
	for index in _pending_choices.size():
		var option: Dictionary = _pending_choices[index]
		var button := _make_button(str(option.get("text", "")), false)
		button.pressed.connect(_on_black_choice.bind(index))
		_black_choices.add_child(button)


func _on_black_choice(index: int) -> void:
	if index < 0 or index >= _pending_choices.size():
		return
	var option: Dictionary = _pending_choices[index]
	_black_body.text = str(option.get("reply", ""))
	_clear_black_choices()
	_black_hint.text = "ЛКМ / Enter — дальше"
	_pending_choices = []
	_phase = "ready"


func _on_confirm_option(index: int, option: Dictionary) -> void:
	_body.text = str(option.get("reply", ""))
	_body.visible_characters = -1
	_typing = false
	_confirm_ready = true
	_confirm_button.disabled = false
	_hint.text = "Подтвердить можно кнопкой справа"
	for child in _choices_box.get_children():
		if child is Button:
			child.disabled = true


func _on_confirm_pressed() -> void:
	if not _confirm_ready:
		return
	confirmed.emit()


func _advance() -> void:
	if not _open:
		return
	if _mode == "decoding":
		_advance_decoding()
		return
	if _mode == "journal" or _mode == "credits":
		return
	if _mode == "confirm":
		return
	if _phase == "choice":
		return
	if _typing:
		_complete_typing()
		return
	if _mode == "black":
		_next_line()
		return
	if _phase == "reply":
		_phase = "ready"
	_next_line()


func _advance_decoding() -> void:
	if _decoding_index < _decoding_lines.size():
		var text := str(_decoding_lines[_decoding_index])
		var label := _make_label(text, 18, COLOR_BODY)
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		label.modulate.a = 0.0
		_decoding_box.add_child(label)
		create_tween().tween_property(label, "modulate:a", 1.0, 0.35)
		_decoding_index += 1
		if _decoding_index >= _decoding_lines.size():
			_black_hint.text = "Далее"
		return
	_finish_sequence()


func _on_credits_done() -> void:
	if not _open or _mode != "credits":
		return
	_finish_sequence()


func _finish_sequence() -> void:
	_open = false
	_mode = ""
	_typing = false
	_close_panels()
	finished.emit()


func _close_panels() -> void:
	_root.hide()
	_panel_layer.hide()
	_black.hide()
	_credits_clip.hide()
	_journal.hide()


func _clear_choices() -> void:
	for child in _choices_box.get_children():
		child.queue_free()


func _clear_black_choices() -> void:
	for child in _black_choices.get_children():
		child.queue_free()


func _clear_credits() -> void:
	if _credits_tween != null and _credits_tween.is_valid():
		_credits_tween.kill()
	for child in _credits_box.get_children():
		child.queue_free()


func _input(event: InputEvent) -> void:
	if not _open:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var key := (event as InputEventKey).keycode
		if _mode == "journal":
			if key == KEY_J or key == KEY_ESCAPE:
				get_viewport().set_input_as_handled()
				close_journal()
			return
		if _mode == "confirm":
			if key >= KEY_1 and key <= KEY_9:
				var index := key - KEY_1
				if index < _choices_box.get_child_count():
					var button := _choices_box.get_child(index) as Button
					if button != null and not button.disabled:
						button.pressed.emit()
				get_viewport().set_input_as_handled()
			return
		if key == KEY_ENTER or key == KEY_KP_ENTER or key == KEY_SPACE:
			get_viewport().set_input_as_handled()
			_advance()
			return
		if _phase == "choice" and key >= KEY_1 and key <= KEY_9:
			var index := key - KEY_1
			if index < _pending_choices.size():
				get_viewport().set_input_as_handled()
				_on_line_choice(index)
			return
		if key == KEY_ESCAPE:
			return
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		if _mode == "journal" or _mode == "confirm":
			return
		if _mode == "credits":
			return
		if _phase == "choice":
			return
		get_viewport().set_input_as_handled()
		_advance()


func _make_label(text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	label.add_theme_constant_override("shadow_offset_x", 1)
	label.add_theme_constant_override("shadow_offset_y", 1)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


func _make_button(text: String, primary: bool) -> Button:
	var button := Button.new()
	button.text = text
	button.focus_mode = Control.FOCUS_NONE
	button.add_theme_font_size_override("font_size", 15)
	var color := COLOR_DARK if primary else COLOR_TITLE
	button.add_theme_color_override("font_color", color)
	button.add_theme_color_override("font_hover_color", color)
	button.add_theme_color_override("font_pressed_color", color)
	button.add_theme_color_override("font_disabled_color", Color(0.45, 0.40, 0.28, 0.85))
	var normal := _button_style(primary)
	var hover := _button_style(primary)
	hover.bg_color = normal.bg_color.lightened(0.12)
	var disabled := _button_style(primary)
	disabled.bg_color = Color(0.12, 0.10, 0.05, 0.6)
	disabled.border_color = Color(0.35, 0.30, 0.18, 0.6)
	button.add_theme_stylebox_override("normal", normal)
	button.add_theme_stylebox_override("hover", hover)
	button.add_theme_stylebox_override("pressed", hover)
	button.add_theme_stylebox_override("focus", StyleBoxEmpty.new())
	button.add_theme_stylebox_override("disabled", disabled)
	return button


func _panel_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = COLOR_BG
	style.border_color = Color(0.949, 0.718, 0.02, 0.7)
	style.set_border_width_all(2)
	style.set_corner_radius_all(14)
	style.set_content_margin_all(20)
	style.shadow_color = Color(0.949, 0.718, 0.02, 0.22)
	style.shadow_size = 16
	return style


func _portrait_style() -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.09, 0.075, 0.03, 1.0)
	style.border_color = Color(0.949, 0.718, 0.02, 0.7)
	style.set_border_width_all(1)
	style.set_corner_radius_all(10)
	return style


func _button_style(primary: bool) -> StyleBoxFlat:
	var style := StyleBoxFlat.new()
	style.bg_color = Color("#F2B705") if primary else Color(0.09, 0.075, 0.03, 0.9)
	style.border_color = Color("#F2B705")
	style.set_border_width_all(2 if not primary else 0)
	style.set_corner_radius_all(9)
	style.content_margin_left = 18
	style.content_margin_right = 18
	style.content_margin_top = 8
	style.content_margin_bottom = 8
	return style
