class_name PixelButton
extends Button

## A button rendered only as pixel text. Every stylebox is empty, so there is
## no plate, no hover fill, no focus ring and no animation.

@export var text_value := "":
	set(value):
		text_value = value.to_upper()
		if _label != null:
			_label.text = text_value
			_resize()

@export var pixel_scale := 6:
	set(value):
		pixel_scale = maxi(1, value)
		if _label != null:
			_label.pixel_scale = pixel_scale
			_resize()

@export var text_color := Color.WHITE:
	set(value):
		text_color = value
		_apply_color()

@export var outline_color := Color.BLACK:
	set(value):
		outline_color = value
		_apply_color()

@export var bold := true:
	set(value):
		bold = value
		if _label != null:
			_label.bold = value
			_resize()

@export var padding := Vector2(8, 5)

var _label: PixelLabel
var _dimmed := false


func _ready() -> void:
	flat = true
	focus_mode = Control.FOCUS_NONE
	mouse_default_cursor_shape = Control.CURSOR_POINTING_HAND
	text = ""
	for state in ["normal", "hover", "pressed", "hover_pressed", "disabled", "focus"]:
		add_theme_stylebox_override(state, StyleBoxEmpty.new())
	_label = PixelLabel.new()
	_label.text = text_value
	_label.pixel_scale = pixel_scale
	_label.bold = bold
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_label)
	_apply_color()
	_resize()
	resized.connect(_place_label)


func set_dimmed(dimmed: bool) -> void:
	_dimmed = dimmed
	disabled = dimmed
	_apply_color()


func _apply_color() -> void:
	if _label == null:
		return
	var fade := 0.38 if _dimmed else 1.0
	_label.text_color = Color(text_color.r, text_color.g, text_color.b, text_color.a * fade)
	_label.outline_color = Color(
		outline_color.r, outline_color.g, outline_color.b, outline_color.a * fade
	)


func _resize() -> void:
	if _label == null:
		return
	custom_minimum_size = _label.text_size() + padding * 2.0
	_place_label()


func _place_label() -> void:
	if _label == null:
		return
	_label.position = padding
