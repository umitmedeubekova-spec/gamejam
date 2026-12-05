class_name PixelLabel
extends Control

## Text-only pixel label: no background, no shadow, no shader. Every glyph gets
## a chunky outline so white text stays readable over bright backdrops.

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

@export var outline_color := Color.BLACK:
	set(value):
		outline_color = value
		queue_redraw()

## Outline thickness in source pixels; 0 turns the outline off.
@export_range(0, 2) var outline_width := 1:
	set(value):
		outline_width = clampi(value, 0, 2)
		_refresh()

@export var bold := true:
	set(value):
		bold = value
		_refresh()

## Gap between glyphs, in source pixels. Wide enough that the outline of one
## glyph cannot swallow the gap to the next one.
@export_range(0, 8) var letter_spacing := 3:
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
	# The outline is drawn inside the label's own box, so containers reserve it.
	var pad := _outline_pad()
	if measured.x > 0.0:
		measured += Vector2(2.0, 2.0) * pad
	return measured


func _outline_pad() -> float:
	return float(outline_width) * float(pixel_scale)


func _refresh() -> void:
	var s := text_size()
	custom_minimum_size = s
	size = s
	queue_redraw()


func _draw() -> void:
	var tex := PixelFont.atlas()
	var scale_f := float(pixel_scale)
	var pad := _outline_pad()
	var step := float(PixelFont.GLYPH_W + letter_spacing) * scale_f
	var line_height := float(PixelFont.GLYPH_H) * scale_f
	var gap := float(PixelFont.LINE_GAP) * scale_f
	var lines := text.split("\n")
	var y := pad
	for line in lines:
		var x := pad
		for i in line.length():
			var ch := line[i]
			if ch != " ":
				var src := PixelFont.region(ch)
				var glyph_size := Vector2(PixelFont.GLYPH_W, PixelFont.GLYPH_H) * scale_f
				_draw_glyph(tex, src, Vector2(x, y), glyph_size, scale_f)
			x += step
		y += line_height + gap


func _draw_glyph(tex: Texture2D, src: Rect2i, at: Vector2, glyph_size: Vector2, scale_f: float) -> void:
	# Outline first: the glyph stamp is repeated around the cell, so the fill
	# drawn afterwards stays crisp on top of it.
	if outline_width > 0:
		for oy in range(-outline_width, outline_width + 1):
			for ox in range(-outline_width, outline_width + 1):
				if ox == 0 and oy == 0:
					continue
				_draw_stamp(
					tex, src, at + Vector2(ox * scale_f, oy * scale_f),
					glyph_size, scale_f, outline_color
				)
	_draw_stamp(tex, src, at, glyph_size, scale_f, text_color)


func _draw_stamp(tex: Texture2D, src: Rect2i, at: Vector2, glyph_size: Vector2, scale_f: float, color: Color) -> void:
	draw_texture_rect_region(tex, Rect2(at, glyph_size), src, color)
	if bold:
		# One extra source-pixel column makes the stroke twice as thick.
		draw_texture_rect_region(tex, Rect2(at + Vector2(scale_f, 0.0), glyph_size), src, color)
