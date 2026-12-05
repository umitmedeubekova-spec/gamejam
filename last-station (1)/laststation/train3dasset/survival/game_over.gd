extends CanvasLayer

signal restart_requested

var _started := false
var _ready_to_restart := false


func show_defeat(hud: Control, algorithm_comment := "") -> void:
	if _started:
		return
	_started = true
	layer = 70
	var shade := ColorRect.new()
	shade.color = Color(0.02, 0.025, 0.035, 0.0)
	add_child(shade)
	shade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var tween := create_tween().set_parallel(true)
	tween.tween_property(shade, "color:a", 0.88, 1.15)
	tween.tween_method(hud.set_collapse, 0.0, 1.0, 1.15)
	await tween.finished

	var center := CenterContainer.new()
	add_child(center)
	center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var column := VBoxContainer.new()
	column.add_theme_constant_override("separation", 22)
	center.add_child(column)
	var title := Label.new()
	title.text = "Нервы на нуле"
	title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	title.add_theme_font_size_override("font_size", 38)
	column.add_child(title)
	if not algorithm_comment.is_empty():
		GameAudio.play("algorithm_laugh")
		var comment := Label.new()
		comment.name = "AlgorithmComment"
		comment.text = "АЛГОРИТМ\n%s" % algorithm_comment
		comment.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		comment.add_theme_font_size_override("font_size", 20)
		comment.add_theme_color_override("font_color", Color("#f2b705"))
		column.add_child(comment)
	var button := Button.new()
	button.text = "Начать заново  [R]"
	button.pressed.connect(_restart)
	column.add_child(button)
	button.grab_focus()
	_ready_to_restart = true


func _input(event: InputEvent) -> void:
	if _ready_to_restart and event.is_action_pressed(&"restart") and not event.is_echo():
		get_viewport().set_input_as_handled()
		_restart()


func _restart() -> void:
	if _ready_to_restart:
		_ready_to_restart = false
		restart_requested.emit()
