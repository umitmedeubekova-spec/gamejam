class_name MetroNpcManager
extends Node2D
## Runtime orchestrator.
##
## Owns the generator, the spatial spawner, the individual-node pool, the
## MultiMesh crowd renderer and the chunk index.  It separates:
##   * registered NPC  - records in MetroPopulation
##   * loaded NPC      - records whose chunk is near the camera
##   * active NPC      - individual nodes with gameplay logic
##   * rendered NPC    - instances currently submitted to the renderer

signal generation_finished(count: int)
signal population_spawned(count: int)
signal population_cleared
signal mode_changed(new_mode: int)

enum Mode { INDIVIDUAL, CROWD, POPULATION }
const MODE_NAMES := ["Individual", "Crowd", "Population"]
const SAVE_JSON_PATH := "user://metro_population.json"
const SAVE_BINARY_PATH := "user://metro_population.bin"

@export var mode: Mode = Mode.CROWD
@export var max_active_npcs: int = 300
@export var max_rendered_npcs: int = 12000
@export var chunk_size: float = 512.0
@export var population_margin: float = 512.0
@export var camera_path: NodePath
@export var auto_spawn: bool = true
@export var y_sort_individual: bool = true
@export var cycle_animations: bool = false

var generator: MetroNpcGenerator
var palette_manager: MetroPaletteManager
var palette_set: MetroPaletteSet
var registry: MetroCharacterRegistry
var spawner: MetroNpcSpawner
var crowd_renderer: MetroCrowdRenderer
var character_layer: Node2D
var population: MetroPopulation
var chunks: MetroChunkManager

var generation_time_ms: float = 0.0
var last_spawn_report := {}

var _pool: MetroObjectPool
var _individual: Array[MetroCharacter2D] = []
var _initialized := false
var _visible_chunks := 0
var _last_indices := PackedInt32Array()
var _stream_timer := 0.0
var _camera: Camera2D


func _ready() -> void:
	initialize()


func _exit_tree() -> void:
	# Detached pooled nodes would otherwise outlive the scene tree.
	if _pool != null:
		_pool.clear()
	if crowd_renderer != null:
		crowd_renderer.clear()


func configure(p_palette_set: MetroPaletteSet, p_registry: MetroCharacterRegistry = null) -> void:
	## Replaces the palettes (and optionally the registry) after _ready, then
	## rebuilds materials so every visual uses the new palette texture.
	palette_set = p_palette_set if p_palette_set != null else MetroPaletteSet.make_default()
	palette_manager = MetroPaletteManager.new(palette_set)
	if p_registry != null:
		registry = p_registry
	generator = MetroNpcGenerator.new(registry, palette_set)
	_initialized = false
	initialize(palette_set, registry)


func initialize(p_palette_set: MetroPaletteSet = null, p_registry: MetroCharacterRegistry = null) -> void:
	if _initialized:
		return
	palette_set = p_palette_set if p_palette_set != null else MetroPaletteSet.make_default()
	palette_manager = MetroPaletteManager.new(palette_set)
	registry = p_registry if p_registry != null else MetroCharacterRegistry.new()
	if p_registry == null:
		registry.discover()
	generator = MetroNpcGenerator.new(registry, palette_set)
	chunks = MetroChunkManager.new(chunk_size)
	_ensure_children()
	_pool = MetroObjectPool.new(func() -> Node: return MetroCharacter2D.new())
	_initialized = true
	if population != null:
		_rebuild_visuals()


func _ensure_children() -> void:
	character_layer = get_node_or_null("CharacterLayer") as Node2D
	if character_layer == null:
		character_layer = Node2D.new()
		character_layer.name = "CharacterLayer"
		add_child(character_layer)
	character_layer.y_sort_enabled = y_sort_individual
	crowd_renderer = get_node_or_null("CrowdRenderer") as MetroCrowdRenderer
	if crowd_renderer == null:
		crowd_renderer = MetroCrowdRenderer.new()
		crowd_renderer.name = "CrowdRenderer"
		add_child(crowd_renderer)
	crowd_renderer.setup(registry, palette_manager)
	crowd_renderer.set_cycle_animations(cycle_animations)
	spawner = get_node_or_null("Spawner") as MetroNpcSpawner
	if spawner == null:
		spawner = MetroNpcSpawner.new()
		spawner.name = "Spawner"
		add_child(spawner)
	spawner.setup(spawner.seed_value)
	if not camera_path.is_empty():
		_camera = get_node_or_null(camera_path) as Camera2D


func set_seed(value: int) -> void:
	initialize()
	generator.set_seed(value)
	spawner.setup(value)
	_last_indices = PackedInt32Array()


func set_counts(skin: int, upper: int, lower: int) -> void:
	initialize()
	generator.set_counts(skin, upper, lower)


func set_extended(enabled: bool) -> void:
	initialize()
	generator.set_extended_mode(enabled)


func generate_data(count: int, model_id: StringName = &"", extended: bool = false) -> MetroPopulation:
	## Generates records only; no nodes, batches or positions are created.
	initialize()
	if extended:
		generator.set_extended_mode(true)
	var models: Array[StringName] = []
	if not model_id.is_empty():
		models.append(model_id)
	population = generator.generate_population(count, models, extended)
	generation_time_ms = generator.last_generation_time_ms
	chunks = MetroChunkManager.new(chunk_size)
	chunks.chunk_size = chunk_size
	_last_indices = PackedInt32Array()
	_visible_chunks = 0
	generation_finished.emit(population.size())
	return population


func generate(count: int, model_id: StringName = &"", extended: bool = false) -> MetroPopulation:
	initialize()
	if extended:
		generator.set_extended_mode(true)
	var models: Array[StringName] = []
	if not model_id.is_empty():
		models.append(model_id)
	population = generator.generate_population(count, models, extended)
	generation_time_ms = generator.last_generation_time_ms
	chunks = MetroChunkManager.new(chunk_size)
	_last_indices = PackedInt32Array()
	_visible_chunks = 0
	generation_finished.emit(population.size())
	if auto_spawn:
		spawn_population()
	return population


func generate_one(model_id: StringName = &"") -> MetroNpcData:
	initialize()
	var data := generator.generate_random(model_id)
	if data == null:
		return null
	population = generator.population_from_records([data])
	generation_time_ms = generator.last_generation_time_ms
	chunks = MetroChunkManager.new(chunk_size)
	generation_finished.emit(1)
	if auto_spawn:
		spawn_population()
	return data


func spawn_population() -> void:
	initialize()
	if population == null or population.is_empty():
		return
	var started := Time.get_ticks_usec()
	_assign_positions()
	chunks.rebuild(population)
	_last_indices = PackedInt32Array()
	_visible_chunks = 0
	_rebuild_visuals()
	last_spawn_report = {
		"requested": population.size(),
		"placed": population.size(),
		"failed_attempts": spawner.last_failed_attempts,
		"time_ms": (Time.get_ticks_usec() - started) / 1000.0,
	}
	population_spawned.emit(population.size())


func spawn_random(model_id: StringName = &"") -> MetroCharacter2D:
	initialize()
	var data := generator.generate_random(model_id)
	if data == null:
		return null
	var position := spawner.find_position()
	if position == Vector2.INF:
		position = spawn_rect_random_point()
	data.position = position
	var character := generator.instantiate_character(data)
	if character == null:
		return null
	character.position = position
	character_layer.add_child(character)
	_individual.append(character)
	return character


func clear_population() -> void:
	initialize()
	_clear_visuals()
	population = null
	chunks.clear()
	_visible_chunks = 0
	_last_indices = PackedInt32Array()
	spawner.reset_grid()
	population_cleared.emit()


func set_mode(new_mode: int) -> void:
	initialize()
	var clamped := clampi(new_mode, Mode.INDIVIDUAL, Mode.POPULATION)
	mode = clamped
	chunks.chunk_size = maxf(chunk_size, 16.0)
	_rebuild_visuals()
	mode_changed.emit(mode)


func set_cycle_animations(enabled: bool) -> void:
	## Crowd mode only: false plays the clip assigned to each NPC, true makes
	## every NPC walk through the complete animation set of its model.
	initialize()
	cycle_animations = enabled
	crowd_renderer.set_cycle_animations(enabled)
	_rebuild_visuals()


func refresh_streaming(force: bool = false) -> void:
	if mode != Mode.POPULATION or population == null or population.is_empty():
		return
	var rect := camera_world_rect()
	var indices := chunks.visible_indices(rect, max_rendered_npcs)
	_visible_chunks = chunks.visible_chunk_ids(rect).size()
	if not force and indices == _last_indices:
		return
	_last_indices = indices
	crowd_renderer.set_population(population, indices)


func camera_world_rect() -> Rect2:
	if _camera == null or not is_instance_valid(_camera):
		_camera = get_node_or_null(camera_path) as Camera2D
	if _camera == null and is_inside_tree():
		_camera = get_viewport().get_camera_2d()
	if _camera == null:
		return Rect2(Vector2(-800, -450), Vector2(1600, 900))
	var viewport_size := get_viewport().get_visible_rect().size / _camera.zoom
	return Rect2(_camera.get_screen_center_position() - viewport_size * 0.5, viewport_size)


func get_stats() -> Dictionary:
	initialize()
	var fps := Engine.get_frames_per_second()
	var rendered := _individual.size()
	if mode != Mode.INDIVIDUAL:
		rendered = crowd_renderer.get_rendered_count()
	var generator_duplicates := generator.duplicates_found
	var top_level_count := 0
	if population != null:
		top_level_count = population.size()
	return {
		"fps": fps,
		"frame_time_ms": 1000.0 / maxf(float(fps), 1.0),
		"generation_time_ms": generation_time_ms,
		"total_variants": generator.get_total_combinations(),
		"model_capacity": generator.get_max_combinations(
			population.model_id_at(0) if population != null and not population.is_empty() else StringName("")
		),
		"generated": top_level_count,
		"active": _individual.size(),
		"rendered": rendered,
		"duplicates": generator_duplicates,
		"active_chunks": _visible_chunks,
		"chunk_count": chunks.chunk_count(),
		"memory_mb": Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		"draw_calls": int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME)),
		"mode": MODE_NAMES[mode],
		"cycle_animations": cycle_animations,
		"max_active": max_active_npcs,
		"spawner_failed_attempts": spawner.last_failed_attempts,
	}


func save_population(path: String = "", binary: bool = false) -> Error:
	initialize()
	if population == null:
		return ERR_UNCONFIGURED
	var target := path
	if target.is_empty():
		target = SAVE_BINARY_PATH if binary else SAVE_JSON_PATH
	var directory := target.get_base_dir()
	if not directory.is_empty() and not DirAccess.dir_exists_absolute(directory):
		DirAccess.make_dir_recursive_absolute(directory)
	if binary:
		return population.save_binary(target)
	return population.save_json(target)


func load_population(path: String = "", binary: bool = false) -> bool:
	initialize()
	var target := path
	if target.is_empty():
		target = SAVE_BINARY_PATH if binary else SAVE_JSON_PATH
	var loaded: MetroPopulation = null
	if binary or target.get_extension().to_lower() == "bin":
		loaded = MetroPopulation.load_binary(target)
	else:
		loaded = MetroPopulation.load_json(target, _animations_by_model())
	if loaded == null:
		return false
	population = loaded
	chunks = MetroChunkManager.new(chunk_size)
	chunks.rebuild(population)
	spawner.reset_grid()
	for index in population.size():
		spawner.add_occupied(population.get_position(index))
	_last_indices = PackedInt32Array()
	_visible_chunks = 0
	_rebuild_visuals()
	return true


func get_population_records(limit: int = 0) -> Array[MetroNpcData]:
	if population == null:
		return []
	var count := population.size() if limit <= 0 else mini(limit, population.size())
	var result: Array[MetroNpcData] = []
	for index in count:
		result.append(population.to_data(index))
	return result


func set_camera(camera: Camera2D) -> void:
	_camera = camera


func _process(delta: float) -> void:
	if mode != Mode.POPULATION or population == null:
		return
	_stream_timer += delta
	if _stream_timer >= 0.2:
		_stream_timer = 0.0
		refresh_streaming()


func _assign_positions() -> void:
	spawner.setup(generator.seed_value)
	spawner.reset_grid()
	if population.size() > 20000:
		# Very large populations use relaxed spacing: the placement cost stays
		# linear and streaming, not the position search, is the bottleneck.
		var relaxed_all := spawner.random_relaxed_positions(population.size())
		for index in mini(relaxed_all.size(), population.size()):
			population.set_position(index, relaxed_all[index])
		push_warning("MetroNpcManager: %d records placed with relaxed spacing (>20 000 population)" % population.size())
		return
	var missing: Array[int] = []
	var known_positions := 0
	for index in population.size():
		var position := population.get_position(index)
		if position == Vector2.ZERO:
			missing.append(index)
		else:
			spawner.add_occupied(position)
			known_positions += 1
	if missing.is_empty():
		return
	var positions := spawner.generate_positions(missing.size())
	for offset in positions.size():
		population.set_position(missing[offset], positions[offset])
	if positions.size() < missing.size():
		var relaxed := spawner.random_relaxed_positions(missing.size() - positions.size())
		for offset in relaxed.size():
			population.set_position(missing[positions.size() + offset], relaxed[offset])
		push_warning(
			"MetroNpcManager: %d of %d NPCs could not honour min_distance; placed with relaxed spacing."
			% [missing.size() - positions.size(), missing.size()]
		)


func _rebuild_visuals() -> void:
	if not _initialized:
		return
	_clear_visuals()
	if population == null or population.is_empty():
		return
	match mode:
		Mode.INDIVIDUAL:
			_spawn_individual()
		Mode.CROWD:
			crowd_renderer.set_population(population)
		Mode.POPULATION:
			refresh_streaming(true)


func _clear_visuals() -> void:
	for character in _individual:
		if is_instance_valid(character):
			character.visible = false
			character.process_mode = Node.PROCESS_MODE_DISABLED
			if character.get_parent() == character_layer:
				character_layer.remove_child(character)
			_pool.release(character)
	_individual.clear()
	if crowd_renderer != null:
		crowd_renderer.clear()


func _spawn_individual() -> void:
	var limit := mini(population.size(), max_active_npcs)
	for index in limit:
		var data := population.to_data(index)
		var character := _pool.acquire(character_layer) as MetroCharacter2D
		if character == null:
			continue
		character.setup(registry.get_config(data.model_id), palette_manager, data)
		character.position = data.position
		character.play_animation(data.animation)
		character.set_animation_phase(float(absi(data.seed_value) % 1000) / 1000.0)
		_individual.append(character)


func _animations_by_model() -> Dictionary:
	var result := {}
	for model_id in registry.get_model_ids():
		var names := PackedStringArray()
		for animation in registry.get_animation_table(model_id).keys():
			names.append(String(animation))
		names.sort()
		result[model_id] = names
	return result


func spawn_rect_random_point() -> Vector2:
	var positions := spawner.random_relaxed_positions(1)
	return positions[0] if not positions.is_empty() else spawner.spawn_rect.position
