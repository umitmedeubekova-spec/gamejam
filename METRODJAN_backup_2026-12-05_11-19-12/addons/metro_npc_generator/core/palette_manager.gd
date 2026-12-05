@tool
class_name MetroPaletteManager
extends RefCounted
## Builds the small palette lookup texture consumed by the shaders.
##
## Row 0 = skin, row 1 = upper clothes, row 2 = lower clothes.  Every character
## shares one texture, therefore no per-NPC material, image or texture is ever
## duplicated.  The texture is padded with the last colour so an out-of-range
## index can never sample an unrelated palette row.

const TEXTURE_WIDTH := 128
const LAYER_SKIN := 0
const LAYER_UPPER := 1
const LAYER_LOWER := 2

var palette_set: MetroPaletteSet
var texture: ImageTexture


func _init(p_palette_set: MetroPaletteSet = null) -> void:
	palette_set = p_palette_set if p_palette_set != null else MetroPaletteSet.make_default()
	rebuild()


func rebuild() -> void:
	var image := Image.create(TEXTURE_WIDTH, 3, false, Image.FORMAT_RGBA8)
	for row in 3:
		var colors := palette_set._layer(row)
		for x in TEXTURE_WIDTH:
			var color := Color.MAGENTA
			if not colors.is_empty():
				color = colors[mini(x, colors.size() - 1)]
			image.set_pixel(x, row, Color(color.r, color.g, color.b, 1.0))
	texture = ImageTexture.create_from_image(image)


func color_for(layer: int, index: int) -> Color:
	return palette_set.color_for(layer, index)


func count_for(layer: int) -> int:
	return palette_set.count_for(layer)


func layer_size(layer: int) -> int:
	return palette_set.count_for(layer)
