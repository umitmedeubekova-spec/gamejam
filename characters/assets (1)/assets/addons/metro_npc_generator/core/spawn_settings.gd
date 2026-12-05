@tool
class_name MetroSpawnSettings
extends Resource
## Inspector-friendly spawn configuration.  The demo and the editor dock both
## read/write this resource, so spawn tuning survives project restarts.

@export var count: int = 100
@export var spawn_rect := Rect2(-1600, -900, 3200, 1800)
@export var use_polygon := false
@export var spawn_polygon := PackedVector2Array()
@export var exclusion_rects: Array[Rect2] = []
@export var min_distance := 18.0
@export var max_attempts := 32
@export var avoid_obstacles := true
@export var obstacle_collision_mask := 1
@export var seed_value := 424242

@export_group("Rendering")
@export var mode: MetroNpcManager.Mode = MetroNpcManager.Mode.CROWD
@export var max_active_npcs := 300
@export var max_rendered_npcs := 12000
@export var chunk_size := 512.0
@export var population_margin := 512.0


func apply_to(spawner: MetroNpcSpawner) -> void:
	if spawner == null:
		return
	spawner.spawn_rect = spawn_rect
	spawner.use_polygon = use_polygon
	spawner.spawn_polygon = spawn_polygon.duplicate()
	spawner.exclusion_rects = exclusion_rects.duplicate()
	spawner.min_distance = min_distance
	spawner.max_attempts = max_attempts
	spawner.avoid_obstacles = avoid_obstacles
	spawner.obstacle_collision_mask = obstacle_collision_mask
	spawner.seed_value = seed_value
	spawner.setup(seed_value)


func capture_from(spawner: MetroNpcSpawner) -> void:
	if spawner == null:
		return
	spawn_rect = spawner.spawn_rect
	use_polygon = spawner.use_polygon
	spawn_polygon = spawner.spawn_polygon.duplicate()
	exclusion_rects = spawner.exclusion_rects.duplicate()
	min_distance = spawner.min_distance
	max_attempts = spawner.max_attempts
	avoid_obstacles = spawner.avoid_obstacles
	obstacle_collision_mask = spawner.obstacle_collision_mask
	seed_value = spawner.seed_value


func apply_to_manager(manager: MetroNpcManager) -> void:
	if manager == null:
		return
	manager.max_active_npcs = max_active_npcs
	manager.max_rendered_npcs = max_rendered_npcs
	manager.chunk_size = chunk_size
	manager.population_margin = population_margin
	manager.set_mode(mode)


func capture_from_manager(manager: MetroNpcManager) -> void:
	if manager == null:
		return
	mode = manager.mode
	max_active_npcs = manager.max_active_npcs
	max_rendered_npcs = manager.max_rendered_npcs
	chunk_size = manager.chunk_size
	population_margin = manager.population_margin
