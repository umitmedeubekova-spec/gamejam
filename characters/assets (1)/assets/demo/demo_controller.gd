extends Node2D
## Demo world: draws a simple metro map, creates solid obstacles and wires the
## UI to the NPC manager.  The map itself is intentionally plain so the visual
## focus stays on the original characters.

const PALETTE_PATH := "res://addons/metro_npc_generator/resources/palettes/metro_default.tres"
const SPAWN_SETTINGS_PATH := "res://addons/metro_npc_generator/resources/spawn_settings.tres"
const BUILDINGS: Array[Rect2] = [
	Rect2(-900, -560, 420, 300),
	Rect2(420, -700, 560, 260),
	Rect2(-420, 380, 360, 300),
	Rect2(760, 260, 420, 380),
	Rect2(-1200, 180, 300, 220),
]

@onready var camera: Camera2D = $Camera2D
@onready var manager: MetroNpcManager = $NpcManager
@onready var ui: Control = $UI/DemoUI

var palettes: MetroPaletteSet
var spawn_settings: MetroSpawnSettings
var map_rect := Rect2(-2400, -1500, 4800, 3000)
var _obstacle_bodies: Array[StaticBody2D] = []


func _ready() -> void:
	palettes = _load_palettes()
	spawn_settings = _load_settings()
	manager.configure(palettes)
	manager.auto_spawn = true
	manager.set_camera(camera)
	camera.set_map_rect(map_rect)
	camera.position = Vector2.ZERO
	manager.spawner.spawn_rect = map_rect
	manager.spawner.min_distance = spawn_settings.min_distance
	manager.spawner.max_attempts = spawn_settings.max_attempts
	manager.spawner.seed_value = spawn_settings.seed_value
	manager.spawner.setup(spawn_settings.seed_value)
	_create_obstacles()
	ui.setup(manager, palettes, manager.registry, spawn_settings, self)
	queue_redraw()


func _load_palettes() -> MetroPaletteSet:
	if ResourceLoader.exists(PALETTE_PATH):
		var loaded := load(PALETTE_PATH) as MetroPaletteSet
		if loaded != null and loaded.skin_colors.size() >= 10:
			return loaded
	return MetroPaletteSet.make_default()


func _load_settings() -> MetroSpawnSettings:
	if ResourceLoader.exists(SPAWN_SETTINGS_PATH):
		var loaded := load(SPAWN_SETTINGS_PATH) as MetroSpawnSettings
		if loaded != null:
			return loaded
	return MetroSpawnSettings.new()


func _create_obstacles() -> void:
	for building in BUILDINGS:
		var body := StaticBody2D.new()
		body.name = "Building"
		body.position = building.position + building.size * 0.5
		body.collision_layer = 1
		body.collision_mask = 0
		var shape := CollisionShape2D.new()
		var rectangle := RectangleShape2D.new()
		rectangle.size = building.size
		shape.shape = rectangle
		body.add_child(shape)
		add_child(body)
		_obstacle_bodies.append(body)


func set_map_size(width: float, height: float) -> void:
	width = maxf(width, 800.0)
	height = maxf(height, 600.0)
	map_rect = Rect2(-width * 0.5, -height * 0.5, width, height)
	camera.set_map_rect(map_rect)
	manager.spawner.spawn_rect = map_rect
	manager.spawner.reset_grid()
	queue_redraw()


func get_map_rect() -> Rect2:
	return map_rect


func _draw() -> void:
	draw_rect(map_rect, Color(0.082, 0.094, 0.118), true)
	var grid_color := Color(0.13, 0.155, 0.19)
	var step := 64.0
	var x := map_rect.position.x
	while x <= map_rect.position.x + map_rect.size.x:
		draw_line(Vector2(x, map_rect.position.y), Vector2(x, map_rect.position.y + map_rect.size.y), grid_color, 1.0)
		x += step
	var y := map_rect.position.y
	while y <= map_rect.position.y + map_rect.size.y:
		draw_line(Vector2(map_rect.position.x, y), Vector2(map_rect.position.x + map_rect.size.x, y), grid_color, 1.0)
		y += step
	draw_rect(map_rect, Color(0.24, 0.29, 0.36), false, 3.0)
	for building in BUILDINGS:
		draw_rect(building, Color(0.155, 0.185, 0.235), true)
		draw_rect(building, Color(0.25, 0.30, 0.38), false, 2.0)
		var inset := building.grow(-12.0)
		draw_rect(inset, Color(0.19, 0.22, 0.28), false, 1.0)
	# Spawn area outline (the actual spawn rectangle lives on MetroNpcSpawner).
	draw_rect(map_rect.grow(-4.0), Color(0.32, 0.82, 0.55, 0.35), false, 3.0)
	draw_line(Vector2(-40, 0), Vector2(40, 0), Color(0.35, 0.60, 0.75, 0.35), 2.0)
	draw_line(Vector2(0, -40), Vector2(0, 40), Color(0.35, 0.60, 0.75, 0.35), 2.0)
