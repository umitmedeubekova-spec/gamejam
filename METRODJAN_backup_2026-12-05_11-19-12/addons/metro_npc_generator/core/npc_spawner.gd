class_name MetroNpcSpawner
extends Node2D
## Random placement of NPCs on a 2D map.
##
## Allowed areas (combined):
##   * spawn_rect (Rect2, local to this node)
##   * optional spawn_polygon
##   * optional Marker2D children (preferred points)
##   * optional NavigationRegion2D polygon
##   * optional TileMapLayer painted cells
##
## Forbidden: exclusion rectangles, physics obstacles and already occupied
## positions.  A spatial hash keeps the minimum-distance test O(1) per attempt
## instead of comparing every NPC with every other NPC.

@export var spawn_rect := Rect2(-1600, -900, 3200, 1800)
@export var use_polygon := false
@export var spawn_polygon := PackedVector2Array()
@export var exclusion_rects: Array[Rect2] = []
@export var min_distance := 18.0
@export var max_attempts := 32
@export var avoid_obstacles := true
@export var obstacle_collision_mask := 1
@export var seed_value := 424242
@export var navigation_region_path: NodePath
@export var tilemap_layer_path: NodePath
@export var tilemap_requires_painted_cell := true
@export var marker_parent_path: NodePath

var _rng := RandomNumberGenerator.new()
var _grid: Dictionary = {}
var _grid_cell := 18.0
var last_failed_attempts := 0


func _ready() -> void:
	_rng.seed = seed_value
	_grid_cell = maxf(min_distance, 1.0)


func setup(p_seed: int) -> void:
	seed_value = p_seed
	_rng.seed = p_seed
	_grid_cell = maxf(min_distance, 1.0)
	reset_grid()


func reset_grid() -> void:
	_grid.clear()
	last_failed_attempts = 0


func add_occupied(position: Vector2) -> void:
	var cell := _cell_of(position)
	if not _grid.has(cell):
		_grid[cell] = PackedVector2Array()
	var bucket: PackedVector2Array = _grid[cell]
	bucket.append(position)
	_grid[cell] = bucket


func generate_positions(count: int) -> PackedVector2Array:
	var result := PackedVector2Array()
	if count <= 0:
		return result
	_grid_cell = maxf(min_distance, 1.0)
	var markers := _marker_positions()
	if not markers.is_empty():
		# Preferred fixed points are used first, in a seeded order.
		_shuffle_positions(markers)
		for position in markers:
			if result.size() >= count:
				break
			if is_position_free(position):
				add_occupied(position)
				result.append(position)
	var failed_attempts := 0
	var attempts := 0
	var max_total_attempts := maxi(max_attempts * count, 128)
	while result.size() < count and attempts < max_total_attempts:
		attempts += 1
		var candidate := _random_point()
		if not is_position_free(candidate):
			failed_attempts += 1
			continue
		add_occupied(candidate)
		result.append(candidate)
	last_failed_attempts = failed_attempts
	if result.size() < count:
		push_warning(
			"MetroNpcSpawner: placed %d of %d NPCs after %d attempts; reduce min_distance, enlarge the spawn area or add allowed zones."
			% [result.size(), count, attempts]
		)
	return result


func find_position() -> Vector2:
	var positions := generate_positions(1)
	return positions[0] if not positions.is_empty() else Vector2.INF


func is_position_free(position: Vector2) -> bool:
	if not is_inside_spawn_area(position):
		return false
	for rect in exclusion_rects:
		if rect.has_point(position):
			return false
	if _too_close(position):
		return false
	if avoid_obstacles and _blocked_by_physics(position):
		return false
	return true


func is_inside_spawn_area(position: Vector2) -> bool:
	var global_position := to_global(position)
	var allowed := spawn_rect.has_point(position) or _has_marker_at(position)
	if not allowed and use_polygon and spawn_polygon.size() >= 3:
		allowed = Geometry2D.is_point_in_polygon(global_position, _global_polygon())
	if not allowed and _navigation_configured() and _inside_navigation(global_position):
		allowed = true
	if not allowed:
		return false
	# A configured navigation region and tile map are hard constraints.
	if _navigation_configured() and not _inside_navigation(global_position):
		return false
	if not _inside_tilemap(position):
		return false
	return true


func random_relaxed_positions(count: int) -> PackedVector2Array:
	## Fallback used when the allowed area cannot satisfy min_distance: places
	## distinct points while still respecting obstacles and exclusions.
	var result := PackedVector2Array()
	var attempts := 0
	var max_attempts := maxi(count * 64, 256)
	while result.size() < count and attempts < max_attempts:
		attempts += 1
		var candidate := _random_point()
		if not spawn_rect.has_point(candidate) and not use_polygon:
			continue
		var forbidden := false
		for rect in exclusion_rects:
			if rect.has_point(candidate):
				forbidden = true
				break
		if forbidden or result.has(candidate):
			continue
		if avoid_obstacles and _blocked_by_physics(candidate):
			continue
		result.append(candidate)
		add_occupied(candidate)
	return result


func _has_marker_at(position: Vector2) -> bool:
	for marker in _markers():
		var marker_position := to_local(marker.global_position) if is_inside_tree() else marker.position
		if marker_position.distance_to(position) < 0.5:
			return true
	return false


func _global_polygon() -> PackedVector2Array:
	var points := PackedVector2Array()
	for point in spawn_polygon:
		points.append(to_global(point))
	return points


func _navigation_polygon_points(navigation: NavigationRegion2D, polygon_index: int) -> PackedVector2Array:
	# NavigationPolygon.get_polygon() returns indices into get_vertices().
	var vertices := navigation.navigation_polygon.get_vertices()
	var indices := navigation.navigation_polygon.get_polygon(polygon_index)
	var points := PackedVector2Array()
	for index in indices:
		if index >= 0 and index < vertices.size():
			points.append(navigation.to_global(vertices[index]))
	return points


func _navigation_node() -> NavigationRegion2D:
	if navigation_region_path.is_empty():
		return null
	return get_node_or_null(navigation_region_path) as NavigationRegion2D


func _navigation_configured() -> bool:
	var navigation := _navigation_node()
	return navigation != null and navigation.navigation_polygon != null and navigation.navigation_polygon.get_polygon_count() > 0


func _inside_navigation(global_position: Vector2) -> bool:
	var navigation := _navigation_node()
	if navigation == null or navigation.navigation_polygon == null:
		return true
	for polygon_index in navigation.navigation_polygon.get_polygon_count():
		if Geometry2D.is_point_in_polygon(global_position, _navigation_polygon_points(navigation, polygon_index)):
			return true
	return false


func _inside_tilemap(position: Vector2) -> bool:
	if tilemap_layer_path.is_empty():
		return true
	var tilemap := get_node_or_null(tilemap_layer_path) as TileMapLayer
	if tilemap == null or not tilemap_requires_painted_cell:
		return true
	var local := tilemap.to_local(to_global(position))
	var cell := tilemap.local_to_map(local)
	return tilemap.get_cell_source_id(cell) != -1


func _blocked_by_physics(position: Vector2) -> bool:
	if not is_inside_tree():
		return false
	var world := get_world_2d()
	if world == null:
		return false
	var space := world.direct_space_state
	if space == null:
		return false
	var query := PhysicsPointQueryParameters2D.new()
	query.position = to_global(position)
	query.collision_mask = obstacle_collision_mask
	query.collide_with_areas = false
	query.collide_with_bodies = true
	return not space.intersect_point(query, 1).is_empty()


func _too_close(position: Vector2) -> bool:
	if min_distance <= 0.0:
		return false
	var cell := _cell_of(position)
	var radius := ceili(min_distance / _grid_cell)
	for y in range(-radius, radius + 1):
		for x in range(-radius, radius + 1):
			var neighbour := cell + Vector2i(x, y)
			if not _grid.has(neighbour):
				continue
			for other in _grid[neighbour]:
				if other.distance_squared_to(position) < min_distance * min_distance:
					return true
	return false


func _cell_of(position: Vector2) -> Vector2i:
	return Vector2i(floori(position.x / _grid_cell), floori(position.y / _grid_cell))


func _random_point() -> Vector2:
	if use_polygon and spawn_polygon.size() >= 3:
		return _random_point_in_polygon(spawn_polygon)
	return Vector2(
		_rng.randf_range(spawn_rect.position.x, spawn_rect.position.x + spawn_rect.size.x),
		_rng.randf_range(spawn_rect.position.y, spawn_rect.position.y + spawn_rect.size.y)
	)


func _random_point_in_polygon(polygon: PackedVector2Array) -> Vector2:
	var minimum := polygon[0]
	var maximum := polygon[0]
	for point in polygon:
		minimum = Vector2(minf(minimum.x, point.x), minf(minimum.y, point.y))
		maximum = Vector2(maxf(maximum.x, point.x), maxf(maximum.y, point.y))
	for attempt in 32:
		var candidate := Vector2(
			_rng.randf_range(minimum.x, maximum.x),
			_rng.randf_range(minimum.y, maximum.y)
		)
		if Geometry2D.is_point_in_polygon(candidate, polygon):
			return candidate
	return polygon[0]


func _markers() -> Array[Marker2D]:
	var result: Array[Marker2D] = []
	var parent := get_node_or_null(marker_parent_path) if not marker_parent_path.is_empty() else self
	if parent != null:
		for child in parent.get_children():
			if child is Marker2D:
				result.append(child)
	return result


func _marker_positions() -> PackedVector2Array:
	var result := PackedVector2Array()
	for marker in _markers():
		result.append(to_local(marker.global_position))
	return result


func _shuffle_positions(values: PackedVector2Array) -> void:
	for index in range(values.size() - 1, 0, -1):
		var swap_with := _rng.randi_range(0, index)
		var temporary := values[index]
		values[index] = values[swap_with]
		values[swap_with] = temporary


func _draw() -> void:
	if not Engine.is_editor_hint() and not visible:
		return
	draw_rect(spawn_rect, Color(0.35, 0.85, 0.55, 0.25), false, 2.0)
	if use_polygon and spawn_polygon.size() >= 3:
		var closed := spawn_polygon.duplicate()
		closed.append(spawn_polygon[0])
		draw_polyline(closed, Color(0.35, 0.85, 0.55, 0.55), 2.0)
	for rect in exclusion_rects:
		draw_rect(rect, Color(0.95, 0.35, 0.35, 0.35), false, 2.0)
	for marker in _markers():
		draw_circle(to_local(marker.global_position), 4.0, Color(0.55, 0.95, 0.65, 0.85))
