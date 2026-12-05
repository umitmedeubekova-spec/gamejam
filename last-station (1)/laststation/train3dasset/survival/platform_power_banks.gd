extends Node

const PlayerStats := preload("res://survival/player_stats.gd")
const TRAIN_PICKUPS := "train"
const MARKER_PIXELS := [
	"....###....",
	"....#@#....",
	".#########.",
	".#+++++@@#.",
	".#++++@@+#.",
	".#+++@@++#.",
	".#++@@@@+#.",
	".#++++@++#.",
	".#+++@+++#.",
	".#########.",
	"...........",
	"...#####...",
	"....@@@....",
	".....@.....",
]
const MARKER_COLORS := {
	"#": Color("#08202a"),
	"+": Color("#34c4a9"),
	"@": Color("#e2fff1"),
}

@export_range(0, 8) var banks_per_station := 3
@export_range(0, 4) var banks_per_train := 2
@export var pickup_reach := 1.15

var _positions_by_station: Dictionary = {}
var _markers: Array[Node3D] = []
var _train_markers: Array[Node3D] = []
var _train: Node3D
var _station_pending := false
var _train_pending := false
var _marker_texture: ImageTexture
var _hall: Node3D
var _level := -1


func _ready() -> void:
	set_physics_process(false)


func mount(hall: Node3D, level: int) -> void:
	if hall == _hall and level == _level:
		return
	for marker in _markers:
		if is_instance_valid(marker):
			marker.hide()
			marker.queue_free()
	_markers.clear()
	_hall = hall
	_level = level
	_station_pending = true
	# Wait for the station colliders to enter the physics world.
	set_physics_process(true)


func mount_train(train: Node3D) -> void:
	if train == _train:
		return
	_train = train
	_train_pending = true
	set_physics_process(true)


func _physics_process(_delta: float) -> void:
	set_physics_process(false)
	if _station_pending and is_instance_valid(_hall):
		_station_pending = false
		if not _positions_by_station.has(_level):
			_positions_by_station[_level] = _sample_platform()
		for position in _positions_by_station[_level]:
			_markers.append(_add_marker(_hall, position))
	if _train_pending and is_instance_valid(_train):
		_train_pending = false
		if not _positions_by_station.has(TRAIN_PICKUPS):
			_positions_by_station[TRAIN_PICKUPS] = _sample_train()
		for position in _positions_by_station[TRAIN_PICKUPS]:
			_train_markers.append(_add_marker(_train, position))


func checkpoint() -> Dictionary:
	return _positions_by_station.duplicate(true)


func restore_checkpoint(data: Dictionary) -> void:
	_positions_by_station = data.duplicate(true)


func nearby(player_position: Vector3, aboard := false) -> int:
	var markers := _train_markers if aboard else _markers
	var best := -1
	var distance := pickup_reach
	for index in markers.size():
		var marker := markers[index]
		if not is_instance_valid(marker) or not marker.is_visible_in_tree():
			continue
		var gap := marker.global_position.distance_to(player_position)
		if gap >= distance:
			continue
		var eye := player_position + Vector3.UP * 0.5
		var target := marker.global_position + Vector3.UP * 0.12
		var sight := PhysicsRayQueryParameters3D.create(eye, target, 1)
		if not marker.get_world_3d().direct_space_state.intersect_ray(sight).is_empty():
			continue
		best = index
		distance = gap
	return best


func collect(player_position: Vector3, stats: PlayerStats, aboard := false) -> bool:
	if stats.defeated or stats.headphones.charge >= stats.headphones.MAX_CHARGE:
		return false
	var index := nearby(player_position, aboard)
	if index == -1:
		return false
	var markers := _train_markers if aboard else _markers
	var marker := markers.pop_at(index) as Node3D
	marker.hide()
	marker.queue_free()
	var location: Variant = TRAIN_PICKUPS if aboard else _level
	_positions_by_station[location].remove_at(index)
	stats.recharge_headphones()
	return true


func _sample_train() -> Array[Vector3]:
	var first_start := _train.to_global(Vector3(-0.35, 1.10, 24.0))
	var first_end := _train.to_global(Vector3(0.35, 1.10, 33.0))
	var positions := _sample_floor(_train, first_start, first_end, mini(banks_per_train, 1))
	var remaining := banks_per_train - positions.size()
	if remaining > 0:
		var start := _train.to_global(Vector3(-0.35, 1.10, -32.0))
		var end := _train.to_global(Vector3(0.35, 1.10, 16.0))
		positions.append_array(_sample_floor(_train, start, end, remaining))
	return positions


func _sample_platform() -> Array[Vector3]:
	var edge := -1.45
	var floor_y := 1.10
	var half_length := 34.0
	if _hall is StationMap:
		edge = _hall.platform_edge_x
		floor_y = _hall.floor_y
		half_length = _hall.platform_length * 0.5 - 4.0
	var start := Vector3(edge - 2.65, floor_y, -half_length)
	var end := Vector3(edge - 1.35, floor_y, half_length)
	return _sample_floor(_hall, start, end, banks_per_station)


func _sample_floor(hall: Node3D, start: Vector3, end: Vector3, count: int) -> Array[Vector3]:
	var result: Array[Vector3] = []
	if count == 0 or end.z - start.z <= 2.0:
		return result
	var space := hall.get_world_3d().direct_space_state
	var ray := PhysicsRayQueryParameters3D.new()
	ray.collision_mask = 1
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.30
	capsule.height = 1.55
	var clearance := PhysicsShapeQueryParameters3D.new()
	clearance.shape = capsule
	clearance.collision_mask = 1
	var span := (end.z - start.z) / count
	for index in count:
		for attempt in 24:
			var point := Vector3(randf_range(start.x, end.x), start.y,
				start.z + span * (index + randf_range(0.12, 0.88)))
			ray.from = point + Vector3.UP * 0.36
			ray.to = point - Vector3.UP * 0.20
			var hit := space.intersect_ray(ray)
			if hit.is_empty() or not hall.is_ancestor_of(hit.collider) or hit.normal.y < 0.8:
				continue
			clearance.transform = Transform3D(Basis.IDENTITY, hit.position + Vector3.UP * 0.82)
			if space.intersect_shape(clearance, 1).is_empty():
				result.append(hall.to_local(hit.position))
				break
	return result


func _add_marker(parent: Node3D, position: Vector3) -> Node3D:
	var marker := Node3D.new()
	marker.name = "PowerBank"
	marker.position = position
	parent.add_child(marker)
	_add_box(marker, Vector3(0.26, 0.10, 0.42), Vector3.UP * 0.056, Color("#17434e"))
	_add_box(marker, Vector3(0.18, 0.018, 0.23), Vector3.UP * 0.11, Color("#6aebda"), true)
	_add_box(marker, Vector3(0.065, 0.035, 0.019), Vector3(0.0, 0.06, 0.21), Color("#102225"))
	var icon := Sprite3D.new()
	icon.name = "PickupIcon"
	icon.texture = _get_marker_texture()
	icon.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	icon.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	icon.pixel_size = 0.025
	icon.position.y = 0.71
	icon.render_priority = 4
	marker.add_child(icon)
	return marker


func _get_marker_texture() -> ImageTexture:
	if _marker_texture != null:
		return _marker_texture
	var bitmap := Image.create_empty(MARKER_PIXELS[0].length(), MARKER_PIXELS.size(),
		false, Image.FORMAT_RGBA8)
	for y in MARKER_PIXELS.size():
		var row: String = MARKER_PIXELS[y]
		for x in row.length():
			bitmap.set_pixel(x, y, MARKER_COLORS.get(row[x], Color.TRANSPARENT))
	_marker_texture = ImageTexture.create_from_image(bitmap)
	return _marker_texture


func _add_box(marker: Node3D, size: Vector3, position: Vector3, tint: Color, lit := false) -> void:
	var material := StandardMaterial3D.new()
	material.albedo_color = tint
	material.emission_enabled = lit
	material.emission = tint
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	var part := MeshInstance3D.new()
	part.mesh = mesh
	part.position = position
	marker.add_child(part)
