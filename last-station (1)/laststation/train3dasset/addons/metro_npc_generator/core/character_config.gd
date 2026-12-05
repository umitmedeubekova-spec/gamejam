@tool
class_name MetroCharacterConfig
extends Resource
## Registration record of one original base character.
##
## A config never copies the source art.  It only points at the existing scene,
## SpriteFrames resource, atlas and the generated RGB mask, and stores the
## tuning values that the mask builder cannot derive automatically.

const LAYER_SKIN := 0
const LAYER_UPPER := 1
const LAYER_LOWER := 2
const LAYER_NAMES := ["skin", "upper", "lower"]

@export var model_id: StringName = &""
@export var display_name: String = ""
@export_file("*.tscn") var scene_path: String = ""
@export_file("*.tres") var frames_path: String = ""
@export_file("*.png") var mask_path: String = ""

@export_group("Recolour layers")
@export var has_skin: bool = true
@export var has_upper: bool = true
@export var has_lower: bool = true
## Luminance reference of the original region.  The shader keeps the relative
## shading of every pixel and scales the new colour by the same ratio, so
## shadows, highlights and the pixel-art volume are preserved.
@export var skin_base: Color = Color(0.807843, 0.611765, 0.458824)
@export var upper_base: Color = Color(0.772549, 0.674510, 0.529412)
@export var lower_base: Color = Color(0.341176, 0.250980, 0.290196)

@export_group("Placement")
## Sprite pivot used by the original scenes: cell centre offset from the feet.
@export var sprite_offset: Vector2 = Vector2(0, -26)
@export var sprite_scale: float = 1.0
@export var default_skin_index: int = 3
@export var default_upper_index: int = 0
@export var default_lower_index: int = 0

@export_group("Notes")
@export_multiline var notes: String = ""

var _frames_cache: SpriteFrames
var _mask_cache: Texture2D
var _scene_cache: PackedScene


func is_valid() -> bool:
	return not model_id.is_empty() and not scene_path.is_empty() and not frames_path.is_empty()


func enabled_layer(layer: int) -> bool:
	match layer:
		LAYER_SKIN:
			return has_skin
		LAYER_UPPER:
			return has_upper
		LAYER_LOWER:
			return has_lower
	return false


func base_color(layer: int) -> Color:
	match layer:
		LAYER_SKIN:
			return skin_base
		LAYER_UPPER:
			return upper_base
		LAYER_LOWER:
			return lower_base
	return Color.WHITE


func region_count() -> int:
	var count := 0
	if has_skin:
		count += 1
	if has_upper:
		count += 1
	if has_lower:
		count += 1
	return count


func load_frames() -> SpriteFrames:
	if _frames_cache == null and not frames_path.is_empty():
		_frames_cache = load(frames_path) as SpriteFrames
	return _frames_cache


func load_mask() -> Texture2D:
	if _mask_cache == null and not mask_path.is_empty():
		_mask_cache = load(mask_path) as Texture2D
	return _mask_cache


func load_scene() -> PackedScene:
	if _scene_cache == null and not scene_path.is_empty():
		_scene_cache = load(scene_path) as PackedScene
	return _scene_cache


func clear_cache() -> void:
	_frames_cache = null
	_mask_cache = null
	_scene_cache = null
