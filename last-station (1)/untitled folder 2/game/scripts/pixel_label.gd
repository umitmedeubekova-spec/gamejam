class_name PixelLabel
extends Control

## Text-only pixel label: no background, no outline, no shadow, no shader.

@export var text := "":
	set(value):
		text = value.to_upper()
		_refresh()

@export var pixel_scale := 5:
	set(value):
		pixel_scale = maxi(1, value)
		_refresh()

@export var text_color := Color.WHITE:
	set(value):
		text_color = value
		queue_redraw()

@export var bold := true:
	set(value):
		bold = value
		_refresh()

@export_range(0, 8) var letter_spacing := 1:
	set(value):
		letter_spacing = value
		_refresh()


func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_refresh()


func text_size() -> Vector2:
	var measured := PixelFont.measure(text, pixel_scale, letter_spacing)
	if bold and measured.x > 0.0:
		measured.x += pixel_scale
	return measured


func _refresh() -> void:
	var s := text_size()
	custom_minimum_size = s
	size = s
	queue_redraw()


func _draw() -> void:
	var tex := PixelFont.atlas()
	var scale_f := float(pixel_scale)
	var step := float(PixelFont.ADVANCE) * scale_f
	var line_height := float(PixelFont.GLYPH_H) * scale_f
	var gap := 2.0 * scale_f
	var lines := text.split("\n")
	var y := 0.0
	for line in lines:
		var x := 0.0
		for i in line.length():
			var ch := line[i]
			if ch != " ":
				var src := PixelFont.region(ch)
				var glyph_size := Vector2(PixelFont.GLYPH_W, PixelFont.GLYPH_H) * scale_f
				draw_texture_rect_region(tex, Rect2(Vector2(x, y), glyph_size), src, text_color)
				if bold:
					# One extra source-pixel column makes the stroke twice as thick.
					draw_texture_rect_region(tex, Rect2(Vector2(x + scale_f, y), glyph_size), src, text_color)
			x += step
		y += line_height + gap
