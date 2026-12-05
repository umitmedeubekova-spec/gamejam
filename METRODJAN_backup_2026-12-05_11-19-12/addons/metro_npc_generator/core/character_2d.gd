@tool
class_name MetroCharacter2D
extends Node2D
## Individual-mode character.
##
## The wrapper instantiates the ORIGINAL scene (including its own animation
## controller script), finds its AnimatedSprite2D and attaches a per-node
## recolour material.  Animation frames, offsets, speeds and special clips stay
## owned by the original SpriteFrames resource.

const PALETTE_SHADER := preload("res://addons/metro_npc_generator/shaders/palette_swap.gdshader")

var config: MetroCharacterConfig
var data: MetroNpcData
var sprite: AnimatedSprite2D
var palette_manager: MetroPaletteManager

var _source: Node = null
var _material: ShaderMaterial
var _show_original := false


func setup(p_config: MetroCharacterConfig, p_palettes: MetroPaletteManager, p_data: MetroNpcData = null) -> void:
	config = p_config
	palette_manager = p_palettes
	_build_visual()
	if p_data != null:
		apply_appearance(p_data)
	elif config != null:
		_apply_indices(
			config.default_skin_index,
			config.default_upper_index,
			config.default_lower_index
		)


func _ready() -> void:
	if sprite == null and config != null:
		_build_visual()


func _build_visual() -> void:
	if _source != null:
		_source.queue_free()
		_source = null
	if config == null:
		push_warning("MetroCharacter2D: no config")
		return
	if config.load_scene() != null:
		_source = config.load_scene().instantiate()
		if _source != null:
			add_child(_source)
	sprite = _find_animated_sprite(_source)
	if sprite == null:
		# Universal fallback for art without a scene: build a sprite from the
		# SpriteFrames resource itself.  This also supports a SpriteFrames whose
		# root node is not an AnimatedSprite2D.
		sprite = AnimatedSprite2D.new()
		sprite.name = "GeneratedSprite"
		sprite.sprite_frames = config.load_frames()
		sprite.centered = true
		sprite.offset = config.sprite_offset
		add_child(sprite)
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if not is_equal_approx(config.sprite_scale, 1.0):
		scale = Vector2.ONE * config.sprite_scale
	_ensure_material()
	if sprite.sprite_frames != null and sprite.sprite_frames.get_animation_names().size() > 0:
		if not sprite.is_playing():
			var first := resolve_animation(&"idle_front")
			if first != StringName(""):
				sprite.play(first)


func _find_animated_sprite(root: Node) -> AnimatedSprite2D:
	if root == null:
		return null
	if root is AnimatedSprite2D:
		return root
	var found := root.find_children("*", "AnimatedSprite2D", true, false)
	for node in found:
		if node is AnimatedSprite2D:
			return node
	return null


func _ensure_material() -> void:
	if sprite == null:
		return
	_material = ShaderMaterial.new()
	_material.shader = PALETTE_SHADER
	if palette_manager == null:
		palette_manager = MetroPaletteManager.new(MetroPaletteSet.make_default())
	_material.set_shader_parameter("palette_tex", palette_manager.texture)
	if config != null:
		_material.set_shader_parameter("mask_tex", config.load_mask())
		_material.set_shader_parameter("skin_base", _to_vec3(config.skin_base))
		_material.set_shader_parameter("upper_base", _to_vec3(config.upper_base))
		_material.set_shader_parameter("lower_base", _to_vec3(config.lower_base))
	_material.set_shader_parameter("color_strength", 1.0)
	_material.set_shader_parameter("original_mix", 1.0 if _show_original else 0.0)
	_material.set_shader_parameter("mask_is_region_space", false)
	sprite.material = _material


func apply_appearance(p_data: MetroNpcData) -> void:
	data = p_data
	if sprite == null:
		_build_visual()
	if _material == null:
		_ensure_material()
	if data == null:
		return
	_apply_indices(data.skin_index, data.upper_index, data.lower_index)
	if data.animation != StringName(""):
		play_animation(data.animation)


func _apply_indices(skin: int, upper: int, lower: int) -> void:
	if _material == null:
		return
	_material.set_shader_parameter("skin_index", skin)
	_material.set_shader_parameter("upper_index", upper)
	_material.set_shader_parameter("lower_index", lower)


func set_comparison(show_original: bool) -> void:
	_show_original = show_original
	if _material != null:
		_material.set_shader_parameter("original_mix", 1.0 if show_original else 0.0)


func is_showing_original() -> bool:
	return _show_original


func set_recolour_strength(strength: float) -> void:
	if _material != null:
		_material.set_shader_parameter("color_strength", clampf(strength, 0.0, 1.0))


func play_animation(animation: StringName) -> bool:
	if sprite == null or sprite.sprite_frames == null:
		return false
	var resolved := resolve_animation(animation)
	if resolved == StringName(""):
		return false
	if sprite.animation != resolved or not sprite.is_playing():
		sprite.speed_scale = 1.0
		sprite.play(resolved)
	return true


func play_state(state: String, direction: StringName = &"front") -> bool:
	return play_animation(StringName("%s_%s" % [state, direction]))


func resolve_animation(animation: StringName) -> StringName:
	if sprite == null or sprite.sprite_frames == null:
		return StringName("")
	var names := sprite.sprite_frames.get_animation_names()
	if names.is_empty():
		return StringName("")
	if names.has(String(animation)):
		return animation
	var text := String(animation)
	var underscore := text.rfind("_")
	if underscore > 0:
		var state := text.substr(0, underscore)
		var direction := text.substr(underscore + 1)
		var same_direction := StringName("%s_%s" % [state, direction])
		if names.has(String(same_direction)):
			return same_direction
		if names.has("write_" + direction):
			return StringName("write_" + direction)
		if names.has("idle_" + direction):
			return StringName("idle_" + direction)
	for fallback in ["idle_front", "idle_down", "walk_front", "idle_back", "write_front"]:
		if names.has(fallback):
			return StringName(fallback)
	return StringName(names[0])


func set_animation_phase(phase: float) -> void:
	if sprite == null or sprite.sprite_frames == null:
		return
	var frame_count := sprite.sprite_frames.get_frame_count(sprite.animation)
	if frame_count <= 0:
		return
	var wrapped := fposmod(phase, 1.0)
	var frame := int(floor(wrapped * frame_count))
	sprite.set_frame_and_progress(frame, wrapped * frame_count - frame)


func set_animation_speed(speed: float) -> void:
	if sprite != null:
		sprite.speed_scale = speed


func get_animation_names() -> PackedStringArray:
	if sprite == null or sprite.sprite_frames == null:
		return PackedStringArray()
	return sprite.sprite_frames.get_animation_names()


func get_animation_frame_count(animation: StringName) -> int:
	if sprite == null or sprite.sprite_frames == null:
		return 0
	return sprite.sprite_frames.get_frame_count(animation)


func set_direction(direction: StringName) -> void:
	## Visual direction only.  Original gameplay scripts still own movement.
	play_state("idle", direction)


func _to_vec3(color: Color) -> Vector3:
	return Vector3(color.r, color.g, color.b)
