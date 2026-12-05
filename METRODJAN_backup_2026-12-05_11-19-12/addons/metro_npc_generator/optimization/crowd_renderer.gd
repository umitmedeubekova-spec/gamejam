class_name MetroCrowdRenderer
extends Node2D
## Mass display of NPCs with MultiMeshInstance2D.
##
## One batch (one draw call) per base model.  The original atlas, mask and the
## shared palette LUT are referenced once per model.  Per-instance data is
## packed into the MultiMesh colour (three palette indices) and custom data
## (atlas row, frame count, phase, fps).  Frames are selected inside the shader
## from TIME, so no per-NPC node, script or CPU animation update is required.

const CROWD_SHADER := preload("res://addons/metro_npc_generator/shaders/crowd_batch.gdshader")
const ANIMATION_LUT_SIZE := 64
const DEFAULT_CLIP_SECONDS := 1.2

var registry: MetroCharacterRegistry
var palette_manager: MetroPaletteManager
var time_scale: float = 1.0
var rendered_count: int = 0
var batch_count: int = 0
## When true every instance plays the complete animation set of its model,
## one start-to-finish clip after another, instead of a single clip.
var cycle_animations: bool = false
var animation_clip_seconds: float = DEFAULT_CLIP_SECONDS

var _batches: Dictionary = {}
var _materials: Dictionary = {}
var _meshes: Dictionary
var _animation_luts: Dictionary = {}


func setup(p_registry: MetroCharacterRegistry, p_palettes: MetroPaletteManager) -> void:
	registry = p_registry
	palette_manager = p_palettes
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	clear()


func clear() -> void:
	for batch in _batches.values():
		if is_instance_valid(batch):
			if batch.is_inside_tree():
				batch.queue_free()
			else:
				batch.free()
	_batches.clear()
	_materials.clear()
	_meshes.clear()
	_animation_luts.clear()
	rendered_count = 0
	batch_count = 0


func set_population(population: MetroPopulation, indices: PackedInt32Array = PackedInt32Array()) -> void:
	if registry == null or palette_manager == null:
		return
	if population == null:
		clear()
		return
	# Group submissions by model first; a single pass avoids touching the
	# MultiMesh API repeatedly per record.
	var groups: Dictionary = {}
	var count := population.size() if indices.is_empty() else indices.size()
	for position in count:
		var record_index := position if indices.is_empty() else indices[position]
		var model_id := population.model_id_at(record_index)
		if not groups.has(model_id):
			groups[model_id] = PackedInt32Array()
		var bucket: PackedInt32Array = groups[model_id]
		bucket.append(record_index)
		groups[model_id] = bucket

	var stale := _batches.keys()
	for model_id in groups.keys():
		stale.erase(model_id)
		_build_batch(model_id, population, groups[model_id])
	for model_id in stale:
		var batch: MultiMeshInstance2D = _batches[model_id]
		if is_instance_valid(batch):
			batch.queue_free()
		_batches.erase(model_id)
	rendered_count = 0
	for batch in _batches.values():
		if is_instance_valid(batch) and batch.multimesh != null:
			rendered_count += batch.multimesh.visible_instance_count
	batch_count = _batches.size()


func _build_batch(model_id: StringName, population: MetroPopulation, record_indices: PackedInt32Array) -> void:
	var config := registry.get_config(model_id)
	var atlas := registry.get_atlas(model_id)
	var mask := config.load_mask() if config != null else null
	if config == null or atlas == null or mask == null:
		push_warning("MetroCrowdRenderer: cannot batch %s (missing atlas or mask)" % model_id)
		return
	var cell := Vector2(registry.get_cell_size(model_id))
	var atlas_size := Vector2(atlas.get_size())
	var animations := registry.get_crowd_animations(model_id)
	if animations.is_empty():
		push_warning("MetroCrowdRenderer: %s has no batchable animation" % model_id)
		return

	var batch: MultiMeshInstance2D = _batches.get(model_id, null)
	if batch == null or not is_instance_valid(batch):
		batch = MultiMeshInstance2D.new()
		batch.name = "Crowd_%s" % model_id
		batch.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		batch.texture = atlas
		batch.material = _material_for(model_id, config, atlas, mask)
		batch.multimesh = MultiMesh.new()
		add_child(batch)
		_batches[model_id] = batch

	var multimesh := batch.multimesh
	# Format and per-instance streams may only be changed while the MultiMesh
	# is empty; later rebuilds only resize it and rewrite the buffers.
	if multimesh.instance_count == 0:
		multimesh.transform_format = MultiMesh.TRANSFORM_2D
		multimesh.use_colors = true
		multimesh.use_custom_data = true
		multimesh.mesh = _mesh_for(model_id, cell, config.sprite_offset)
	multimesh.instance_count = record_indices.size()

	var animation_lookup := {}
	for animation in animations:
		animation_lookup[animation["name"]] = animation
	var default_animation: Dictionary = animations[0]

	var scale_value := config.sprite_scale if not is_zero_approx(config.sprite_scale) else 1.0
	for position in record_indices.size():
		var record := record_indices[position]
		var animation_entry: Dictionary = default_animation
		var requested := population.animation_at(record)
		if animation_lookup.has(requested):
			animation_entry = animation_lookup[requested]
		else:
			var direction: int = int(population.direction[record])
			var direction_name: String = MetroNpcData.DIRECTIONS[clampi(direction, 0, 3)]
			var directional := StringName("idle_%s" % direction_name)
			if animation_lookup.has(directional):
				animation_entry = animation_lookup[directional]
		var frames: float = maxf(float(animation_entry["frames"]), 1.0)
		var fps: float = maxf(float(animation_entry["fps"]), 0.01)
		var phase_unit := float(absi(population.seeds[record]) % 997) / 997.0
		# In cycle mode the shader needs a 0..1 offset for the clip sequence;
		# otherwise the offset is expressed in frames.
		var phase := phase_unit if cycle_animations else phase_unit * frames
		var record_scale := scale_value
		multimesh.set_instance_transform_2d(
			position,
			Transform2D(0.0, Vector2(record_scale, record_scale), 0.0, population.get_position(record))
		)
		multimesh.set_instance_color(position, Color(
			population.skin_index[record] / 255.0,
			population.upper_index[record] / 255.0,
			population.lower_index[record] / 255.0,
			1.0
		))
		multimesh.set_instance_custom_data(position, Color(
			float(animation_entry["row"]),
			frames,
			phase,
			fps
		))
	multimesh.visible_instance_count = record_indices.size()
	batch.visible = record_indices.size() > 0


func _material_for(model_id: StringName, config: MetroCharacterConfig, atlas: Texture2D, mask: Texture2D) -> ShaderMaterial:
	if _materials.has(model_id):
		return _materials[model_id]
	var material := ShaderMaterial.new()
	material.shader = CROWD_SHADER
	material.set_shader_parameter("atlas_tex", atlas)
	material.set_shader_parameter("mask_tex", mask)
	material.set_shader_parameter("palette_tex", palette_manager.texture)
	material.set_shader_parameter("cell_size", Vector2(registry.get_cell_size(model_id)))
	material.set_shader_parameter("atlas_size", Vector2(atlas.get_size()))
	material.set_shader_parameter("skin_base", _to_vec3(config.skin_base))
	material.set_shader_parameter("upper_base", _to_vec3(config.upper_base))
	material.set_shader_parameter("lower_base", _to_vec3(config.lower_base))
	material.set_shader_parameter("color_strength", 1.0)
	material.set_shader_parameter("time_scale", time_scale)
	material.set_shader_parameter("flip_v", false)
	material.set_shader_parameter("animation_lut", _animation_lut_for(model_id))
	material.set_shader_parameter("cycle_all_animations", cycle_animations)
	material.set_shader_parameter("animation_count", mini(registry.get_all_animations(model_id).size(), ANIMATION_LUT_SIZE))
	material.set_shader_parameter("animation_lut_size", ANIMATION_LUT_SIZE)
	material.set_shader_parameter("animation_clip_seconds", animation_clip_seconds)
	_materials[model_id] = material
	return material


func _animation_lut_for(model_id: StringName) -> ImageTexture:
	## One RGBA texel per model clip.  Values are stored as bytes, so the
	## shader decodes them with a single nearest sample and no per-pixel cost.
	if _animation_luts.has(model_id):
		return _animation_luts[model_id]
	var animations := registry.get_all_animations(model_id)
	var image := Image.create(ANIMATION_LUT_SIZE, 1, false, Image.FORMAT_RGBA8)
	for index in mini(animations.size(), ANIMATION_LUT_SIZE):
		var entry: Dictionary = animations[index]
		image.set_pixel(index, 0, Color(
			float(entry["row"]) / 255.0,
			float(entry["col"]) / 255.0,
			float(entry["frames"]) / 255.0,
			clampf(float(entry["fps"]), 0.0, 255.0) / 255.0
		))
	var texture := ImageTexture.create_from_image(image)
	_animation_luts[model_id] = texture
	return texture


func _mesh_for(model_id: StringName, cell: Vector2, offset: Vector2) -> ArrayMesh:
	var key := "%s_%s_%s" % [model_id, cell, offset]
	if _meshes.has(key):
		return _meshes[key]
	var half := cell * 0.5
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = PackedVector3Array([
		Vector3(-half.x + offset.x, -half.y + offset.y, 0.0),
		Vector3(half.x + offset.x, -half.y + offset.y, 0.0),
		Vector3(-half.x + offset.x, half.y + offset.y, 0.0),
		Vector3(half.x + offset.x, half.y + offset.y, 0.0),
	])
	arrays[Mesh.ARRAY_TEX_UV] = PackedVector2Array([
		Vector2(0.0, 0.0), Vector2(1.0, 0.0), Vector2(0.0, 1.0), Vector2(1.0, 1.0),
	])
	arrays[Mesh.ARRAY_INDEX] = PackedInt32Array([0, 1, 2, 2, 1, 3])
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	_meshes[key] = mesh
	return mesh


func set_time_scale(value: float) -> void:
	time_scale = maxf(value, 0.0)
	for material in _materials.values():
		material.set_shader_parameter("time_scale", time_scale)


func set_cycle_animations(enabled: bool) -> void:
	## Switches between one fixed clip per NPC and a walk through every clip of
	## the model.  Rebuild the batches afterwards so instance phases match the
	## new interpretation of INSTANCE_CUSTOM.z.
	cycle_animations = enabled
	for material in _materials.values():
		material.set_shader_parameter("cycle_all_animations", cycle_animations)


func get_batch_count() -> int:
	return _batches.size()


func get_rendered_count() -> int:
	return rendered_count


func _to_vec3(color: Color) -> Vector3:
	return Vector3(color.r, color.g, color.b)
