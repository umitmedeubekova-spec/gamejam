@tool
class_name MetroPaletteSet
extends Resource
## Curated colour palettes for the three independent recolour layers.
##
## The first 10 skin colours, first 20 upper colours and first 20 lower colours
## form the standard 4 000-variant mode.  The full arrays hold 17 / 100 / 100
## entries for the extended 170 000-variant mode.  Everything is stored in this
## resource, so a project can override the palettes from the Inspector without
## touching the generator code.

const SKIN_HEX: PackedStringArray = [
	"#F6D7BC", "#EDC3A0", "#E0AC82", "#CE9C75", "#C08A63",
	"#B07C62", "#A06C51", "#8D5A44", "#7A4A38", "#6A3F2E",
	"#5A3527", "#4A2C20", "#3C241C", "#D9A889", "#9A6B52",
	"#B98A6B", "#7E5140",
]

const UPPER_HEX: PackedStringArray = [
	"#C5AC87", "#C66B50", "#54777B", "#B68B42", "#933F4B",
	"#3F5D6B", "#6B7A4F", "#A6553F", "#5B4E7A", "#B07A86",
	"#7A6A55", "#2F4A5A", "#8E6E4A", "#6E8B7A", "#A94F5C",
	"#4A4A52", "#D8C9A8", "#7E8C9E", "#8A5A7A", "#E0A15B",
	"#CFBA9B", "#D0846E", "#718E91", "#C29F62", "#A5606A",
	"#607984", "#84916D", "#B57260", "#776C91", "#BD919B",
	"#918372", "#526976", "#A18769", "#879F91", "#B86D78",
	"#69696F", "#DFD2B7", "#94A0AE", "#9E7691", "#E5B177",
	"#A48F70", "#A45942", "#466366", "#977337", "#7A343E",
	"#344D59", "#596542", "#8A4734", "#4C4165", "#92656F",
	"#655847", "#273D4B", "#765B3D", "#5B7365", "#8C424C",
	"#3D3D44", "#B3A78B", "#697483", "#734B65", "#BA864C",
	"#AA958E", "#AB6867", "#5B7086", "#A07E5E", "#874964",
	"#4C5E7A", "#6B7267", "#94595C", "#605485", "#9B728D",
	"#76676B", "#41516E", "#846A63", "#6D7E85", "#965470",
	"#545169", "#B7AAA5", "#787F9E", "#815C85", "#BD8E6F",
	"#CCAB7C", "#CD7D55", "#7D8673", "#C2944B", "#A95F52",
	"#6F7468", "#8D8854", "#B76E49", "#826972", "#BE887B",
	"#987D59", "#63665C", "#A67F51", "#909472", "#B96A5D",
	"#766656", "#DABF93", "#9B948C", "#A37172", "#DFA35D",
]

const LOWER_HEX: PackedStringArray = [
	"#57404A", "#43343F", "#405A61", "#715056", "#4A4A52",
	"#3B4B3E", "#6B5A43", "#2F3A44", "#5C4B62", "#7A5B4A",
	"#8A7A63", "#33363F", "#4E5A6B", "#6A6F78", "#5A4636",
	"#3F4A3F", "#724E58", "#8C6A52", "#55606B", "#2A2C33",
	"#746069", "#635760", "#60767C", "#896E73", "#69696F",
	"#5C6A5F", "#847663", "#525B64", "#786A7D", "#917769",
	"#9E917E", "#565860", "#6C7684", "#83878F", "#766558",
	"#606960", "#8A6C74", "#A0836F", "#727B84", "#4E5056",
	"#48353D", "#382B34", "#354B51", "#5E4247", "#3D3D44",
	"#313E33", "#594B38", "#273038", "#4C3E51", "#654C3D",
	"#736552", "#2A2D34", "#414B59", "#585C64", "#4B3A2D",
	"#343D34", "#5F4149", "#745844", "#475059", "#23252A",
	"#5D4A63", "#4F415C", "#4D5C73", "#6F556C", "#545169",
	"#49525B", "#6B5C5E", "#41465F", "#615274", "#765D63",
	"#817275", "#44435C", "#575C7A", "#6A6B83", "#5F4E55",
	"#4C515C", "#70546D", "#826769", "#5C607A", "#3E3C53",
	"#7F5F51", "#715749", "#6F7161", "#926A59", "#766656",
	"#6C6748", "#8D714C", "#635B4D", "#836762", "#987251",
	"#A38862", "#665849", "#797168", "#8D8071", "#826343",
	"#6F6649", "#92695B", "#A57D56", "#7E7668", "#605141",
]

@export var skin_colors: PackedColorArray = PackedColorArray()
@export var upper_colors: PackedColorArray = PackedColorArray()
@export var lower_colors: PackedColorArray = PackedColorArray()


static func make_default() -> MetroPaletteSet:
	var palettes := MetroPaletteSet.new()
	palettes.skin_colors = _to_colors(SKIN_HEX)
	palettes.upper_colors = _to_colors(UPPER_HEX)
	palettes.lower_colors = _to_colors(LOWER_HEX)
	return palettes


static func _to_colors(hex_values: PackedStringArray) -> PackedColorArray:
	var colors := PackedColorArray()
	for hex_value in hex_values:
		colors.append(Color(hex_value))
	return colors


func color_for(layer: int, index: int) -> Color:
	var colors := _layer(layer)
	if colors.is_empty():
		return Color.MAGENTA
	return colors[clampi(index, 0, colors.size() - 1)]


func count_for(layer: int) -> int:
	return _layer(layer).size()


func _layer(layer: int) -> PackedColorArray:
	match layer:
		0:
			return skin_colors
		1:
			return upper_colors
		2:
			return lower_colors
	return PackedColorArray()


func find_duplicate_colors() -> Array[Dictionary]:
	## Returns the palette entries that repeat the same RGB value.  The shader
	## would produce visually identical variants for them.
	var result: Array[Dictionary] = []
	for layer_name in ["skin", "upper", "lower"]:
		var seen := {}
		var colors := _layer(0 if layer_name == "skin" else (1 if layer_name == "upper" else 2))
		for index in colors.size():
			var key := colors[index].to_rgba32()
			if seen.has(key):
				result.append({
					"layer": layer_name,
					"index": index,
					"duplicate_of": seen[key],
					"color": "#" + colors[index].to_html(false),
				})
			else:
				seen[key] = index
	return result


func validate() -> PackedStringArray:
	var problems := PackedStringArray()
	if skin_colors.size() < 10:
		problems.append("skin palette needs at least 10 colours for the standard mode")
	if upper_colors.size() < 20:
		problems.append("upper palette needs at least 20 colours for the standard mode")
	if lower_colors.size() < 20:
		problems.append("lower palette needs at least 20 colours for the standard mode")
	for duplicate in find_duplicate_colors():
		problems.append("%s[%d] duplicates %s (%s)" % [
			duplicate["layer"], duplicate["index"], duplicate["duplicate_of"], duplicate["color"],
		])
	return problems
