extends Node2D
## Auto-start showcase.
##
## On launch it generates exactly 5 000 unique appearances across all six
## original character models, recolours skin / upper / lower clothes through
## the RGB masks and renders the whole crowd with one MultiMesh per model.
##
## Every NPC also plays the complete animation set of its model: the crowd
## shader walks through all clips (idle, walk, run, sit and the model-specific
## actions) instead of showing a single loop.

const SPAWN_COUNT := 5000
const START_SEED := 20261129
const MAP_SIZE := Vector2(8000.0, 5000.0)
const MIN_DISTANCE := 40.0
const PALETTE_PATH := "res://addons/metro_npc_generator/resources/palettes/metro_default.tres"
const SKIN_COUNT := 10
const UPPER_COUNT := 20
const LOWER_COUNT := 20

@onready var camera: Camera2D = $Camera2D
@onready var manager: MetroNpcManager = $NpcManager
@onready var info_label: Label = $HUD/Info
@onready var hint_label: Label = $HUD/Hint

var map_rect: Rect2
var _seed := START_SEED
var _total_clips := 0
var _model_count := 0
var _stats_timer := 0.0


func _ready() -> void:
	map_rect = Rect2(-MAP_SIZE * 0.5, MAP_SIZE)
	camera.set_map_rect(map_rect)
	camera.position = Vector2.ZERO
	camera.zoom_min = 0.15
	camera.zoom = Vector2(0.2, 0.2)

	manager.configure(_load_palettes())
	manager.auto_spawn = true
	manager.set_camera(camera)
	manager.spawner.spawn_rect = map_rect.grow(-200.0)
	manager.spawner.min_distance = MIN_DISTANCE
	manager.spawner.max_attempts = 48
	manager.set_mode(MetroNpcManager.Mode.CROWD)
	manager.set_cycle_animations(true)
	_total_clips = _count_clips()
	_model_count = manager.registry.get_model_ids().size()

	_generate(_seed)
	queue_redraw()
	_update_hud()


func _load_palettes() -> MetroPaletteSet:
	if ResourceLoader.exists(PALETTE_PATH):
		var loaded := load(PALETTE_PATH) as MetroPaletteSet
		if loaded != null and loaded.skin_colors.size() >= SKIN_COUNT:
			return loaded
	return MetroPaletteSet.make_default()


func _generate(seed_value: int) -> void:
	_seed = seed_value
	manager.set_seed(seed_value)
	manager.set_counts(SKIN_COUNT, UPPER_COUNT, LOWER_COUNT)
	manager.generate(SPAWN_COUNT)
	_update_hud()


func _count_clips() -> int:
	var total := 0
	for model_id in manager.registry.get_model_ids():
		total += manager.registry.get_all_animations(model_id).size()
	return total


func _unhandled_input(event: InputEvent) -> void:
	if not (event is InputEventKey):
		return
	var key := event as InputEventKey
	if not key.pressed or key.echo:
		return
	match key.physical_keycode:
		KEY_C:
			manager.set_cycle_animations(not manager.cycle_animations)
			_update_hud()
		KEY_R:
			_generate(randi() % 2147483647)


func _process(delta: float) -> void:
	_stats_timer += delta
	if _stats_timer < 0.25:
		return
	_stats_timer = 0.0
	_update_hud()


func _update_hud() -> void:
	if manager == null or manager.population == null:
		return
	var stats := manager.get_stats()
	var generated := int(stats["generated"])
	var rendered := int(stats["rendered"])
	var cycle := "ON" if bool(stats["cycle_animations"]) else "OFF"
	info_label.text = "\n".join([
		"5000 UNIQUE CHARACTERS",
		"%d generated · %d rendered · %d models" % [generated, rendered, _model_count],
		"skin / top / bottom: %d / %d / %d colours" % [SKIN_COUNT, UPPER_COUNT, LOWER_COUNT],
		"%d animation clips · full set cycle %s" % [_total_clips, cycle],
		"FPS %d · draw calls %d · memory %.1f MB" % [
			int(stats["fps"]), int(stats["draw_calls"]), float(stats["memory_mb"]),
		],
	])
	hint_label.text = "C — full animation cycle   ·   R — regenerate 5000 with a new seed\nWASD / drag — pan   ·   mouse wheel — zoom"


func _draw() -> void:
	draw_rect(map_rect, Color(0.072, 0.083, 0.106), true)
	var grid_color := Color(0.12, 0.145, 0.18)
	var step := 100.0
	var x := map_rect.position.x
	while x <= map_rect.position.x + map_rect.size.x:
		draw_line(Vector2(x, map_rect.position.y), Vector2(x, map_rect.position.y + map_rect.size.y), grid_color, 1.5)
		x += step
	var y := map_rect.position.y
	while y <= map_rect.position.y + map_rect.size.y:
		draw_line(Vector2(map_rect.position.x, y), Vector2(map_rect.position.x + map_rect.size.x, y), grid_color, 1.5)
		y += step
	draw_rect(map_rect, Color(0.24, 0.29, 0.36), false, 4.0)
