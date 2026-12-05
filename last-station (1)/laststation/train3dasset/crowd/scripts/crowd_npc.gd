class_name CrowdNPC
extends CharacterBody3D
## Пассажир в 3D-вагоне: AnimatedSprite3D + палитровый шейдер из аддона.
## Экземпляры переиспользуются пулом CrowdSpawner.

signal arrived(npc: CrowdNPC)
signal exit_finished(npc: CrowdNPC)
signal platform_exit_finished(npc: CrowdNPC)
## Fired once a platform passenger has actually stepped inside the carriage.
## Until this moment they belong to the platform, not to the train.
signal door_crossed(npc: CrowdNPC)

const SeatPose := preload("res://crowd/scripts/seat_pose.gd")
const PALETTE_SHADER := preload("res://crowd/shaders/palette_swap_3d.gdshader")
const SPRITE_PIXELS := 64.0
const SPRITE_PIXEL_SIZE := 0.028
## The generator sheets keep six transparent rows under the soles, so the
## frame's bottom edge is not the foot line. Sink the sprite by that padding
## (plus a hair for z-fighting) or every passenger stands 17 cm above the floor.
const SPRITE_FOOT_PADDING := 6.0
const SPRITE_SINK := 0.012 + SPRITE_FOOT_PADDING * SPRITE_PIXEL_SIZE
## Walking speed for free-roaming passengers, metres per second. The entry walk
## is faster because it happens in a short scripted beat at the doors.
const AMBIENT_WALK_SPEED := 0.85
const AMBIENT_BLOCK_TIME := 0.35
const PASSENGER_LAYER := 1 << 2
const WORLD_LAYER := 1

enum MoveState { INACTIVE, IDLE, ENTER, EXIT, BOARD }
enum BoardStage { APPROACH, ALIGN, CROSS }
enum ExitStage { AISLE, WAIT, ALIGN, CROSS }
enum Ambient { NONE, WAIT, WALK, SEAT_APPROACH, SIT_DOWN, SEATED, STAND_UP }

@onready var sprite: AnimatedSprite3D = $Sprite
@onready var _body_shape: CollisionShape3D = $Body

var npc_id: int = 0
var npc_type: StringName = &"crowd"
var level_spawned: int = 0
var counts_toward_cap: bool = true
var base_damage: float = 0.0
var damage_mult: float = 1.0
var external_damage_mult: float = 1.0
var effective_damage: float = 0.0
var speed_mult: float = 1.0
var appearance_seed: int = 0
var appearance_key: String = ""
var crowd_trait: String = ""

var _palette_manager: MetroPaletteManager
var _material: ShaderMaterial
var _move_state: MoveState = MoveState.INACTIVE
var _move_from: Vector3 = Vector3.ZERO
var _move_to: Vector3 = Vector3.ZERO
var _move_duration: float = 0.0
var _move_elapsed: float = 0.0

## Ambient life. Passengers walk around the car, sit on the benches, look at
## their phones, talk to neighbours, react to the player and behave according
## to their type while the ride is running.
var player: Node3D
var car_min_z: float = 0.0
var car_max_z: float = 0.0
## Horizontal walkable strip. The train uses the aisle; the station uses the
## platform between the track edge and the far wall.
var walk_min_x: float = -0.40
var walk_max_x: float = 0.35
var walk_y: float = 0.0
var obstacles: Array[Dictionary] = []
var platform_path_clear: Callable
var seat_candidates: Array[Dictionary] = []
var seat_claims: Dictionary = {}
var current_activity := ""

var _ambient: Ambient = Ambient.NONE
var _ambient_time := 0.0
# Both endpoints belong to the layer that carries this passenger.
var _walk_from := Vector3.ZERO
var _walk_to := Vector3.ZERO
var _walk_duration := 0.0
var _walk_elapsed := 0.0
var _seated := false
var _seat_back := false
var _seat_side := 0
var _seat_contact := Vector3.ZERO
var _authored_seat_transition := false
var _wait_for_service := false
var stations_remaining := 0
var left_train := false
## Nudge received from another passenger bumping into this one. Applied in
## _physics_process with move_and_slide, so a pushed body slides along the
## floor and stops at walls instead of teleporting through them.
const PUSH_SPEED := 1.2
const PUSH_ACCEL := 2.6
const PUSH_DECAY := 1.8
var _push_velocity := Vector3.ZERO
var _contact_query: PhysicsShapeQueryParameters3D
var _train_wall_x := NAN
var _door_access: Callable
var _exit_door := Vector3.ZERO
var _exit_stage := ExitStage.AISLE
var _exit_wall_x := 0.0
var _exit_speed := 1.0
var _exit_inside := Vector3.ZERO
var _exit_waiting_for_seat := false
var _seat_key := -1
var _seat_stand := Vector3.ZERO
var _ambient_rng := RandomNumberGenerator.new()
var _blocked_time := 0.0
## Escalator / staircase passengers follow a fixed loop instead of the random
## platform walk. The route points are local to the crowd layer.
var route_points: Array[Vector3] = []
var route_speed := 0.5
var route_loop := true
var route_index := 0
var _on_route := false
var _returning_to_wait := false

## Platform waypoints and the doorway crossing for a boarding passenger.
var _board_threshold := Vector3.ZERO
var _board_wall_x := 0.0
var _board_path: Array[Vector3] = []
var _board_path_index := 0
var _board_target := Vector3.ZERO
var _board_speed := 1.2
var _board_platform_offset := 0.0
var _board_start_delay := 0.0
var _board_moving := false
var _board_stage := BoardStage.APPROACH
## Set after stepping inside: the passenger looks for a free cushion before
## choosing any other idle behaviour.
var _look_for_seat := false
var _seat_search_failures := 0
var hold_standing_place := false
## A rider holds their seat until their assigned stop. Platform seats can
## release on the ambient timer or when a train invites them to board.
var ride_passenger := false
var ride_level := 0


func _ready() -> void:
	add_to_group(&"crowd_npcs")
	_ensure_material()
	sprite.position = Vector3(0.0, SPRITE_PIXELS * SPRITE_PIXEL_SIZE * 0.5 - SPRITE_SINK, 0.0)
	sprite.rotation.y = PI * 0.5
	visible = false
	process_mode = Node.PROCESS_MODE_DISABLED


func has_detailed_shadow() -> bool:
	return sprite.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func set_detailed_shadow(enabled: bool) -> void:
	if enabled != has_detailed_shadow():
		sprite.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_DOUBLE_SIDED if enabled \
			else GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func setup_palette(palette_manager: MetroPaletteManager) -> void:
	_palette_manager = palette_manager
	_ensure_material()


## Gives the passenger a walkable strip, a player and the bench anchors it may
## use. The seat_claims dictionary is shared by every NPC in the same area so
## two passengers can never sit on the same cushion.
func configure_ambient(
	p_player: Node3D,
	p_car_min_z: float,
	p_car_max_z: float,
	p_seats: Array[Dictionary],
	p_seat_claims: Dictionary,
	p_min_x: float = -0.40,
	p_max_x: float = 0.35,
	p_walk_y: float = NAN,
	p_obstacles: Array[Dictionary] = []
) -> void:
	player = p_player
	car_min_z = p_car_min_z
	car_max_z = p_car_max_z
	walk_min_x = p_min_x
	walk_max_x = p_max_x
	walk_y = global_position.y if is_nan(p_walk_y) else p_walk_y
	obstacles = p_obstacles
	seat_candidates = p_seats
	seat_claims = p_seat_claims
	_ambient_rng.seed = npc_id * 104729 + appearance_seed


func apply_visual(config: MetroCharacterConfig, data: MetroNpcData) -> void:
	if config == null or data == null:
		return
	_ensure_material()
	var frames := config.load_frames()
	sprite.sprite_frames = frames
	var atlas := _find_atlas(frames)
	if atlas != null:
		_material.set_shader_parameter("sheet", atlas)
	_material.set_shader_parameter("mask_tex", config.load_mask())
	_material.set_shader_parameter("skin_base", _to_vec3(config.skin_base))
	_material.set_shader_parameter("upper_base", _to_vec3(config.upper_base))
	_material.set_shader_parameter("lower_base", _to_vec3(config.lower_base))
	if _palette_manager != null:
		_material.set_shader_parameter("skin_target", _to_vec3(_palette_manager.color_for(0, data.skin_index)))
		_material.set_shader_parameter("upper_target", _to_vec3(_palette_manager.color_for(1, data.upper_index)))
		_material.set_shader_parameter("lower_target", _to_vec3(_palette_manager.color_for(2, data.lower_index)))
	_play_idle()


## Character layers are used for contact queries. Only scenery blocks movement.
static func nudge_passengers(mover: CharacterBody3D, shape_node: CollisionShape3D,
		motion: Vector3, cached_query: PhysicsShapeQueryParameters3D = null) -> void:
	var heading := Vector3(motion.x, 0.0, motion.z)
	if heading.length_squared() < 0.0000001:
		return
	heading = heading.normalized()
	var side := Vector3(-heading.z, 0.0, heading.x)
	var query := cached_query
	if query == null:
		query = PhysicsShapeQueryParameters3D.new()
		query.shape = shape_node.shape
		query.collision_mask = PASSENGER_LAYER
		query.exclude = [mover.get_rid()]
	query.transform = shape_node.global_transform
	for hit in mover.get_world_3d().direct_space_state.intersect_shape(query, 8):
		var passenger := hit["collider"] as CrowdNPC
		if passenger == null:
			continue
		var offset := passenger.global_position - mover.global_position
		# A character backing out of a contact should let the passenger settle.
		if (offset + motion).dot(heading) >= 0.0:
			passenger._receive_push(-side if offset.dot(side) < 0.0 else side)


func _move_with_contact(target: Vector3) -> void:
	var motion := target - global_position
	global_position = target
	if _contact_query == null:
		_contact_query = PhysicsShapeQueryParameters3D.new()
		_contact_query.shape = _body_shape.shape
		_contact_query.collision_mask = PASSENGER_LAYER
		_contact_query.exclude = [get_rid()]
	nudge_passengers(self, _body_shape, motion, _contact_query)


func _receive_push(direction: Vector3) -> void:
	if _move_state == MoveState.IDLE and _ambient not in [
		Ambient.SEATED, Ambient.SIT_DOWN, Ambient.STAND_UP,
	]:
		_push_velocity = direction * PUSH_SPEED
		set_physics_process(true)


func _physics_process(delta: float) -> void:
	# The scripted crossing stays centred even if a queue is pressing on it.
	if _move_state != MoveState.IDLE:
		_push_velocity = Vector3.ZERO
		velocity = Vector3.ZERO
		set_physics_process(false)
		return
	if _push_velocity.length_squared() < 0.00001 and velocity.length_squared() < 0.00001:
		set_physics_process(false)
		return
	if _push_velocity.length_squared() >= 0.00001:
		velocity = velocity.move_toward(_push_velocity, PUSH_ACCEL * delta)
	else:
		velocity = velocity.move_toward(Vector3.ZERO, PUSH_ACCEL * 1.5 * delta)
	var before_x := global_position.x
	move_and_slide()
	_keep_push_on_passenger_side(before_x)
	_push_velocity = _push_velocity.move_toward(Vector3.ZERO, PUSH_DECAY * delta)


func _keep_push_on_passenger_side(before_x: float) -> void:
	if not is_finite(_train_wall_x):
		return
	var side := 1.0 if ride_passenger else -1.0
	var radius := (_body_shape.shape as CapsuleShape3D).radius
	# Boarding and alighting own doorway transitions. A nudge can only move
	# up to the boundary, with room for passengers already in a nearby pose.
	var limit := minf((before_x - _train_wall_x) * side, radius)
	if (global_position.x - _train_wall_x) * side < limit:
		global_position.x = _train_wall_x + limit * side
		velocity.x = 0.0
		_push_velocity.x = 0.0


func activate(train_wall_x := NAN) -> void:
	_train_wall_x = train_wall_x
	visible = true
	process_mode = Node.PROCESS_MODE_INHERIT
	set_process(true)
	set_physics_process(false)
	collision_layer = PASSENGER_LAYER
	collision_mask = WORLD_LAYER
	_move_state = MoveState.IDLE
	_move_elapsed = 0.0
	_ambient = Ambient.WAIT
	_ambient_time = _ambient_rng.randf_range(0.35, 1.4)
	current_activity = "осматривается"


func deactivate() -> void:
	_ambient = Ambient.NONE
	_on_route = false
	route_points.clear()
	_board_path.clear()
	platform_path_clear = Callable()
	_look_for_seat = false
	_seat_search_failures = 0
	_wait_for_service = false
	left_train = false
	stations_remaining = 0
	_exit_waiting_for_seat = false
	_door_access = Callable()
	_release_seat()
	_seated = false
	current_activity = ""
	_move_state = MoveState.INACTIVE
	_move_elapsed = 0.0
	visible = false
	process_mode = Node.PROCESS_MODE_DISABLED
	set_process(false)
	collision_layer = 0
	collision_mask = 0
	_push_velocity = Vector3.ZERO
	velocity = Vector3.ZERO
	if sprite != null:
		sprite.stop()


## Places a station passenger directly on a bench cushion. It will sit for a
## while, then stand and continue walking around the platform.
func start_seated(seat: Dictionary, offset_z: float = 0.0) -> void:
	_claim_seat(seat)
	position = Vector3(_seat_contact.x, walk_y, _seat_contact.z + offset_z)
	_finish_sitting()


func wait_for_service() -> void:
	_wait_for_service = true
	current_activity = "ждёт поезд"


func walk_to_waiting_point(point: Vector3) -> void:
	_start_walk(point, 1.2)


func on_station_arrived(level: int) -> void:
	ride_level = level
	if stations_remaining > 0:
		stations_remaining -= 1


func start_route(
	points: Array[Vector3],
	speed: float,
	loop_route := true,
	start_index := 0,
	returning_to_wait := false
) -> void:
	if points.size() < 2:
		return
	route_points = points.duplicate()
	route_speed = maxf(speed, 0.05)
	route_loop = loop_route
	route_index = clampi(start_index, 0, route_points.size() - 1)
	_returning_to_wait = returning_to_wait
	_on_route = true
	position = route_points[route_index]
	_advance_route()


func begin_enter(from_position: Vector3, target_position: Vector3, duration: float) -> void:
	_release_seat()
	global_position = from_position
	_move_from = from_position
	_move_to = target_position
	_move_duration = maxf(duration, 0.01)
	_move_elapsed = 0.0
	_move_state = MoveState.ENTER
	_ambient = Ambient.NONE
	_play_walk_towards(target_position)


## Follow the platform path, line up with the opening, and then cross it.
func begin_board(threshold: Vector3, target: Vector3, wall_x: float,
		speed: float, access: Callable, path: Array[Vector3],
		platform_offset := 0.0, start_delay := 0.0) -> void:
	_on_route = false
	_wait_for_service = false
	_move_state = MoveState.BOARD
	_door_access = access
	_board_stage = BoardStage.APPROACH
	_board_path = path
	_board_path_index = 0
	_board_threshold = threshold
	_board_wall_x = wall_x
	_board_target = target
	_board_speed = maxf(speed, 0.2)
	_board_platform_offset = platform_offset
	_board_start_delay = start_delay
	_board_moving = false
	current_activity = "готовится к посадке"
	if _seated or _ambient == Ambient.STAND_UP:
		if _ambient != Ambient.STAND_UP:
			_begin_stand()
		return
	_release_seat()
	_ambient = Ambient.NONE
	_play_idle()


func settle_boarding_platform() -> void:
	_board_platform_offset = 0.0


func _boarding_offset() -> Vector3:
	return Vector3.BACK * (_board_platform_offset + (get_parent() as Node3D).global_position.z)


func _set_board_leg(target: Vector3) -> void:
	var offset := _boarding_offset()
	_set_move_leg(target + offset, _board_speed)
	_move_from -= offset
	_move_to -= offset


func begin_exit(landing: Vector3, inside: Vector3, wall_x: float,
		speed: float, access: Callable) -> void:
	_move_state = MoveState.EXIT
	_door_access = access
	_exit_door = landing
	_exit_inside = inside
	_exit_wall_x = wall_x
	_exit_speed = speed
	_exit_stage = ExitStage.AISLE
	current_activity = "готовится к выходу"
	if _seated or _ambient == Ambient.STAND_UP:
		_exit_waiting_for_seat = true
		if _ambient != Ambient.STAND_UP:
			_begin_stand()
		return
	_release_seat()
	_start_exit_walk()


func _start_exit_walk() -> void:
	_exit_waiting_for_seat = false
	_ambient = Ambient.NONE
	_set_move_leg(Vector3(0.0, walk_y, global_position.z), _exit_speed)


func is_exiting() -> bool:
	return _move_state == MoveState.EXIT


## Doors are closing and this boarding walk is cancelled. Returns true when
## the passenger is already over the threshold: they stay aboard as an
## ordinary rider. Everyone else gives up the crossing.
func cancel_boarding() -> bool:
	if _board_stage == BoardStage.CROSS:
		var offset := _boarding_offset()
		if global_position.x >= _board_wall_x:
			_move_with_contact(_board_target + offset)
			_finish_boarding()
			return true
		_move_with_contact(_board_threshold + offset)
	_move_state = MoveState.IDLE
	if _ambient != Ambient.STAND_UP:
		_ambient = Ambient.WAIT
		_ambient_time = 0.5
		_play_idle()
	wait_for_service()
	return false


func cancel_exit() -> void:
	_exit_waiting_for_seat = false
	if _exit_stage == ExitStage.CROSS:
		if global_position.x <= _exit_wall_x:
			_move_with_contact(_exit_door)
			_finish_exit()
			return
		_move_with_contact(_exit_inside)
	_move_state = MoveState.IDLE
	if _ambient != Ambient.STAND_UP:
		_ambient = Ambient.WAIT
		_ambient_time = 0.75
		_play_idle()


func is_boarding() -> bool:
	return _move_state == MoveState.BOARD


func has_boarding_reservation() -> bool:
	return is_boarding() and _board_stage != BoardStage.APPROACH


func is_entering() -> bool:
	return _move_state == MoveState.ENTER


func set_damage_context(p_level: int, p_multiplier: float, p_external: float) -> void:
	level_spawned = p_level
	damage_mult = p_multiplier
	external_damage_mult = p_external
	effective_damage = base_damage * damage_mult * external_damage_mult


func refresh_damage(p_multiplier: float, p_external: float) -> void:
	damage_mult = p_multiplier
	external_damage_mult = p_external
	effective_damage = base_damage * damage_mult * external_damage_mult


func _process(delta: float) -> void:
	if _move_state == MoveState.BOARD:
		_advance_boarding(delta)
		return
	if _move_state == MoveState.ENTER or _move_state == MoveState.EXIT:
		_advance_scripted_move(delta)
		return
	if _ambient == Ambient.NONE:
		return
	_advance_ambient(delta)


func _set_move_leg(target: Vector3, speed: float) -> void:
	_move_from = global_position
	_move_to = target
	_move_elapsed = 0.0
	_move_duration = maxf(_move_from.distance_to(target) / maxf(speed, 0.1), 0.1)
	_play_walk_towards(target)


func _move_leg_reached(delta: float, offset := Vector3.ZERO) -> bool:
	_move_elapsed = minf(_move_elapsed + delta, _move_duration)
	if _move_duration < 0.0001:
		return true
	_move_with_contact(_move_from.lerp(_move_to, _move_elapsed / _move_duration) + offset)
	return _move_elapsed >= _move_duration


func _advance_boarding(delta: float) -> void:
	if _ambient == Ambient.STAND_UP:
		_advance_ambient(delta)
		return
	if not _board_moving:
		_board_start_delay -= delta
		if _board_start_delay > 0.0:
			return
		_board_moving = true
		current_activity = "идёт к дверям"
		_set_board_leg(_board_path[0])
	if not _move_leg_reached(delta, _boarding_offset()):
		return
	match _board_stage:
		BoardStage.APPROACH:
			if _board_path_index + 1 < _board_path.size():
				_board_path_index += 1
				_set_board_leg(_board_path[_board_path_index])
				return
			if not _door_access.call(self):
				if current_activity != "ждёт у дверей":
					current_activity = "ждёт у дверей"
					_play_idle()
				return
			_board_stage = BoardStage.ALIGN
			current_activity = "заходит в вагон"
			_set_board_leg(_board_threshold)
		BoardStage.ALIGN:
			_board_stage = BoardStage.CROSS
			_set_board_leg(_board_target)
		BoardStage.CROSS:
			_finish_boarding()


func _finish_boarding() -> void:
	door_crossed.emit(self)
	if _move_state == MoveState.BOARD:
		_finish_entry()


func _advance_scripted_move(delta: float) -> void:
	if _exit_waiting_for_seat:
		_advance_ambient(delta)
		if _ambient != Ambient.STAND_UP:
			_start_exit_walk()
		return
	if not _move_leg_reached(delta):
		return
	if _move_state == MoveState.ENTER:
		_finish_entry()
		return
	match _exit_stage:
		ExitStage.AISLE:
			_exit_stage = ExitStage.WAIT
			var spread := (float(get_instance_id() % 3) - 1.0) * 0.42
			_set_move_leg(Vector3(0.0, walk_y, _exit_door.z + spread), _exit_speed)
		ExitStage.WAIT:
			if not _door_access.call(self):
				if current_activity != "ждёт посадки":
					current_activity = "ждёт посадки"
					_play_idle()
				return
			_exit_stage = ExitStage.ALIGN
			current_activity = "выходит"
			_set_move_leg(_exit_inside, _exit_speed)
		ExitStage.ALIGN:
			_exit_stage = ExitStage.CROSS
			_set_move_leg(_exit_door, _exit_speed)
		ExitStage.CROSS:
			_finish_exit()


func _finish_exit() -> void:
	_move_state = MoveState.IDLE
	exit_finished.emit(self)


func _finish_entry() -> void:
	_move_state = MoveState.IDLE
	_ambient = Ambient.WAIT
	_ambient_time = _ambient_rng.randf_range(0.15, 0.7)
	_look_for_seat = ride_passenger
	_seat_search_failures = 0
	_play_idle()
	current_activity = "ищет место" if ride_passenger else "ждёт поезд"
	arrived.emit(self)


func _advance_ambient(delta: float) -> void:
	match _ambient:
		Ambient.WAIT:
			_ambient_time -= delta
			if _ambient_time <= 0.0:
				_think()
		Ambient.WALK:
			if _advance_to_target(delta):
				if _on_route:
					_advance_route()
				else:
					_ambient = Ambient.WAIT
					_ambient_time = _ambient_rng.randf_range(1.6, 5.5)
					_play_idle()
					current_activity = "стоит"
			elif _blocked_time >= AMBIENT_BLOCK_TIME:
				_blocked_time = 0.0
				if _on_route:
					_advance_route()
				else:
					_ambient = Ambient.WAIT
					_ambient_time = _ambient_rng.randf_range(0.5, 1.5)
					_play_idle()
					current_activity = "стоит"
		Ambient.SEAT_APPROACH:
			if _advance_to_target(delta):
				_begin_seat_transition(false)
			elif _blocked_time >= AMBIENT_BLOCK_TIME:
				_release_seat()
				_finish_entry()
				_look_for_seat = false
		Ambient.SIT_DOWN, Ambient.STAND_UP:
			_advance_seat_transition(delta)
		Ambient.SEATED:
			_ambient_time -= delta
			if _ambient_time <= 0.0:
				_begin_stand()


## Moves to the next route point. Escalator and staircase loops never stop in
## the middle: they wrap back to the first point when they reach the end.
func _advance_route() -> void:
	if route_points.is_empty():
		_on_route = false
		_ambient = Ambient.WAIT
		_ambient_time = 1.0
		return
	var next_index := route_index + 1
	if next_index >= route_points.size():
		if not route_loop:
			_on_route = false
			if left_train:
				platform_exit_finished.emit(self)
				return
			_ambient = Ambient.WAIT
			_ambient_time = _ambient_rng.randf_range(0.6, 1.6)
			_play_idle()
			current_activity = "стоит"
			return
		next_index = 0
	route_index = next_index
	_blocked_time = 0.0
	_walk_from = position
	_walk_to = route_points[route_index]
	_walk_elapsed = 0.0
	_walk_duration = maxf(
		_walk_from.distance_to(_walk_to) / maxf(route_speed, 0.05), 0.15
	)
	_ambient = Ambient.WALK
	_play_walk_towards(_target_to_world(_walk_to))
	if _returning_to_wait:
		current_activity = "уходит ждать следующий поезд"
	elif left_train:
		current_activity = "идёт к выходу"
	else:
		current_activity = "едет"


## Moves one step toward the current walk target, pausing at layout obstacles.
func _advance_to_target(delta: float) -> bool:
	var elapsed := _walk_elapsed + delta
	var t := clampf(elapsed / maxf(_walk_duration, 0.0001), 0.0, 1.0)
	var eased := t * t * (3.0 - 2.0 * t)
	var next := _target_to_world(_walk_from.lerp(_walk_to, eased))
	if not _on_route and _point_in_obstacle(next, global_position):
		_blocked_time += delta
		return false
	_move_with_contact(next)
	_walk_elapsed = elapsed
	_blocked_time = 0.0
	return t >= 1.0


func boarding_origin() -> Vector3:
	return _target_to_world(_seat_stand) if _seated or _ambient == Ambient.STAND_UP else global_position


func _target_to_world(local_point: Vector3) -> Vector3:
	var parent := get_parent()
	if parent is Node3D:
		return (parent as Node3D).global_transform * local_point
	return local_point


func _point_in_obstacle(point: Vector3, from := Vector3.INF) -> bool:
	for obstacle in obstacles:
		var center := _target_to_world(obstacle.get("center", Vector3.ZERO))
		var radius := float(obstacle.get("radius", 0.0))
		var distance := _flat_distance(point, center)
		# A nudge or a seat transition can start the next walk within the margin.
		if distance < radius and (not from.is_finite() or distance <= _flat_distance(from, center)):
			return true
	return false


# --- ambient decisions -----------------------------------------------------

func _think() -> void:
	# A passenger who just stepped in looks for an empty cushion first. If the
	# car is full, give up after a few attempts and behave normally.
	if _look_for_seat:
		if _begin_sit():
			return
		_seat_search_failures += 1
		if _seat_search_failures >= 3:
			_look_for_seat = false
			_seat_search_failures = 0
	if hold_standing_place:
		_begin_idle_activity()
		return
	if player != null:
		if _wait_for_service and absf(global_position.z - player.global_position.z) > 18.0:
			_begin_idle_activity()
			return
		var player_distance := _flat_distance(global_position, player.global_position)
		if player_distance < 1.0:
			_react_to_player()
			return
		if player_distance < 2.2 and _ambient_rng.randf() < 0.45:
			_react_to_player()
			return

	if _ambient_rng.randf() < 0.30:
		var partner := _nearest_passenger(1.25)
		if partner != null:
			_chat_with(partner)
			return

	var roll := _ambient_rng.randf()
	if roll < 0.34 and (not _wait_for_service or roll < 0.12) and _begin_sit():
		return
	if roll < 0.84 and not _wait_for_service and _begin_walk():
		return
	_begin_idle_activity()


func _react_to_player() -> void:
	var player_z := player.global_position.z
	if npc_type == &"babushka" and _has_animation(&"scold_front"):
		_face_z(player_z)
		_play_animation(&"scold_front")
		current_activity = "возмущается"
		_ambient = Ambient.WAIT
		_ambient_time = _ambient_rng.randf_range(1.6, 2.8)
		return
	if not _wait_for_service and npc_type == &"crowd" and _ambient_rng.randf() < 0.5 and _begin_walk(true):
		current_activity = "уступает дорогу"
		return
	_face_z(player_z)
	_play_animation(&"idle_front")
	current_activity = "смотрит на вас"
	_ambient = Ambient.WAIT
	_ambient_time = _ambient_rng.randf_range(1.2, 2.6)


func _chat_with(partner: CrowdNPC) -> void:
	_face_z(partner.global_position.z)
	if npc_type == &"couple" and _has_animation(&"glance_front"):
		_play_animation(&"glance_front")
	else:
		_play_animation(&"idle_front")
	current_activity = "разговаривает"
	_ambient = Ambient.WAIT
	_ambient_time = _ambient_rng.randf_range(2.0, 4.5)
	partner._face_z(global_position.z)
	partner.current_activity = "разговаривает"
	partner._ambient = Ambient.WAIT
	partner._ambient_time = maxf(partner._ambient_time, _ambient_time)


func _begin_walk(avoid_player: bool = false) -> bool:
	for attempt in 10:
		var low_z := maxf(car_min_z + 0.6, position.z - 5.5)
		var high_z := minf(car_max_z - 0.6, position.z + 5.5)
		var target := Vector3(
			_ambient_rng.randf_range(walk_min_x, walk_max_x), walk_y,
			_ambient_rng.randf_range(low_z, high_z)
		)
		var world_target := _target_to_world(target)
		if _point_in_obstacle(world_target):
			continue
		if platform_path_clear.is_valid() and not platform_path_clear.call(global_position, world_target):
			continue
		if player != null and _flat_distance(world_target, player.global_position) < (
			1.4 if avoid_player else 0.9
		):
			continue
		_start_walk(target)
		current_activity = "идёт"
		return true
	return false


func _begin_sit() -> bool:
	if seat_candidates.is_empty():
		return false
	var free: Array[Dictionary] = []
	var best_distance := INF
	for seat in seat_candidates:
		var key := int(seat.get("key", -1))
		if key < 0:
			continue
		if seat_claims.has(key) and int(seat_claims[key]) != npc_id:
			continue
		var sit: Vector3 = seat.get("sit", Vector3.ZERO)
		var world_sit := _target_to_world(sit)
		if player != null and _flat_distance(world_sit, player.global_position) < 0.8:
			continue
		# Seat_claims already guarantees one passenger per cushion. Do not reject
		# a free cushion merely because another passenger is standing nearby.
		var distance := _flat_distance(global_position, world_sit)
		if platform_path_clear.is_valid() and distance > 3.0:
			continue
		if distance < best_distance:
			best_distance = distance
		free.append(seat)
	if free.is_empty():
		return false
	# Pick randomly among the nearest few cushions. Randomising over the whole
	# station made passengers walk 50+ metres to a bench at the far end.
	var closest: Array[Dictionary] = []
	for seat in free:
		if _flat_distance(global_position, _target_to_world(seat.get("sit", Vector3.ZERO))) <= best_distance + 1.5:
			closest.append(seat)
	var chosen: Dictionary = closest[_ambient_rng.randi_range(0, closest.size() - 1)]
	if platform_path_clear.is_valid():
		var stand: Vector3 = chosen["stand"]
		if not platform_path_clear.call(global_position, _target_to_world(stand)):
			return false
	_claim_seat(chosen)
	_start_walk(_seat_stand, 1.1)
	_ambient = Ambient.SEAT_APPROACH
	current_activity = "идёт к сиденью"
	return true


func can_make_seat_request() -> bool:
	return ride_passenger and _move_state == MoveState.IDLE and _ambient in [Ambient.WAIT, Ambient.WALK]


func approach_for_seat_request(world_position: Vector3) -> void:
	if not can_make_seat_request():
		return
	var parent := get_parent() as Node3D
	if parent == null:
		return
	var target := parent.to_local(world_position)
	target.x = clampf(target.x, walk_min_x, walk_max_x)
	target.y = walk_y
	var side := signf(position.z - target.z)
	target.z = clampf(target.z + side * 0.95, car_min_z, car_max_z)
	if _ambient != Ambient.WALK or _walk_to.distance_to(target) > 0.55:
		_start_walk(target, 1.25)
		current_activity = "подходит к студенту"


func ask_for_seat(world_position: Vector3) -> void:
	_ambient = Ambient.WAIT
	_ambient_time = 8.0
	_face_z(world_position.z)
	_play_animation(&"scold_front")
	current_activity = "обращается к студенту"


func claimed_seat() -> int:
	return _seat_key


func take_offered_seat(seat: Dictionary) -> bool:
	if not ride_passenger or not can_chat() or seat_claims.has(seat["key"]):
		return false
	_claim_seat(seat)
	_start_walk(_seat_stand, 1.2)
	_ambient = Ambient.SEAT_APPROACH
	current_activity = "идёт к уступленному месту"
	return true


func _claim_seat(seat: Dictionary) -> void:
	_seat_key = int(seat["key"])
	_seat_back = bool(seat.get("back", false))
	_seat_side = int(seat.get("side", 0))
	_seat_contact = seat["sit"]
	_seat_stand = seat["stand"]
	_seat_stand.y = walk_y
	_seat_contact.y = float(seat.get("surface_y", walk_y + 0.44))
	seat_claims[_seat_key] = npc_id


func _finish_sitting() -> void:
	_seated = true
	_look_for_seat = false
	_seat_search_failures = 0
	_ambient = Ambient.SEATED
	_ambient_time = INF if ride_passenger else _ambient_rng.randf_range(12.0, 32.0)
	_play_sit_animation()
	_fit_sitting_sprite(1.0, 0.0)
	current_activity = "сидит"


func _begin_stand() -> void:
	_begin_seat_transition(true)


func _begin_seat_transition(standing: bool) -> void:
	_ambient = Ambient.STAND_UP if standing else Ambient.SIT_DOWN
	_walk_from = position
	_walk_to = _seat_stand if standing else Vector3(_seat_contact.x, walk_y, _seat_contact.z)
	_walk_elapsed = 0.0
	_walk_duration = 0.45
	current_activity = "встаёт" if standing else "садится"
	var row := "back" if _seat_back else "front"
	var clip := StringName("sit_%s_%s" % ["exit" if standing else "enter", row])
	_authored_seat_transition = _seat_side == 0 and _has_animation(clip)
	if _authored_seat_transition:
		_play_animation(clip)
		_walk_duration = sprite.sprite_frames.get_frame_count(clip) / sprite.sprite_frames.get_animation_speed(clip)
	else:
		_play_sit_animation()


func _advance_seat_transition(delta: float) -> void:
	_walk_elapsed = minf(_walk_elapsed + delta, _walk_duration)
	var t := smoothstep(0.0, 1.0, _walk_elapsed / _walk_duration)
	_move_with_contact(_target_to_world(_walk_from.lerp(_walk_to, t)))
	var standing := _ambient == Ambient.STAND_UP
	var amount := 1.0 - t if standing else t
	if _authored_seat_transition:
		_fit_sitting_sprite(amount, 0.0)
	else:
		_fit_sitting_sprite(1.0, 0.13 * (1.0 - amount))
	if _walk_elapsed < _walk_duration:
		return
	if standing:
		_release_seat()
		if _move_state == MoveState.IDLE:
			_finish_entry()
		else:
			_ambient = Ambient.NONE
	else:
		_finish_sitting()


func _fit_sitting_sprite(weight: float, lift: float) -> void:
	var hip := SeatPose.hip_row(npc_type, _seat_side)
	var dangling := 6.0 if npc_type == &"baby" else 0.0
	SeatPose.fit(_material, hip, _seat_contact.y - walk_y + 0.012, SPRITE_PIXEL_SIZE,
		dangling - lift / SPRITE_PIXEL_SIZE, weight)
	sprite.position.y = SPRITE_PIXELS * SPRITE_PIXEL_SIZE * 0.5 - SPRITE_SINK + lift


func _begin_idle_activity() -> void:
	var animation := &"idle_front"
	var label := "стоит"
	match npc_type:
		&"schoolboy":
			if _has_animation(&"music_front"):
				animation = &"music_front"
				label = "слушает музыку"
		&"baby":
			if _has_animation(&"cry_stand"):
				animation = &"cry_stand"
				label = "плачет"
		&"couple":
			if _has_animation(&"glance_front"):
				animation = &"glance_front"
				label = "оглядывается"
		&"babushka":
			if _has_animation(&"idle_fidget_front"):
				animation = &"idle_fidget_front"
				label = "достаёт что-то из сумки"
		_:
			if _has_animation(&"idle_fidget_front"):
				animation = &"idle_fidget_front"
				label = "смотрит в телефон"
	_play_animation(animation)
	current_activity = label
	_ambient = Ambient.WAIT
	_ambient_time = _ambient_rng.randf_range(2.8, 6.5)


func _start_walk(target: Vector3, speed: float = AMBIENT_WALK_SPEED) -> void:
	_blocked_time = 0.0
	_walk_from = position
	_walk_to = target
	_walk_elapsed = 0.0
	_walk_duration = maxf(_walk_from.distance_to(target) / maxf(speed, 0.05), 0.25)
	_ambient = Ambient.WALK
	_play_walk_towards(_target_to_world(target))


func _play_walk_towards(world_target: Vector3) -> void:
	var delta := world_target - global_position
	if absf(delta.z) >= absf(delta.x) and absf(delta.z) > 0.04:
		# World +Z is screen-left: the sprite's local right points to -Z.
		_play_animation(&"walk_left" if delta.z > 0.0 else &"walk_right")
	elif absf(delta.x) > 0.04:
		_play_animation(&"walk_front" if delta.x > 0.0 else &"walk_back")
	else:
		_play_idle()


func _play_sit_animation() -> void:
	var side_clip := &"sit_left" if _seat_side < 0 else &"sit_right"
	if _seat_side != 0 and _has_animation(side_clip):
		_play_animation(side_clip)
	elif _seat_back and _has_animation(&"sit_back"):
		_play_animation(&"sit_back")
	elif _has_animation(&"sit_front"):
		_play_animation(&"sit_front")
	else:
		_play_idle()


func _face_z(other_z: float) -> void:
	if absf(other_z - global_position.z) < 0.08:
		_play_animation(&"idle_front")
	elif other_z > global_position.z:
		_play_animation(&"idle_left")
	else:
		_play_animation(&"idle_right")


func _release_seat() -> void:
	if _seat_key >= 0:
		if int(seat_claims.get(_seat_key, -1)) == npc_id:
			seat_claims.erase(_seat_key)
		_seat_key = -1
	_seated = false
	SeatPose.reset(_material)
	sprite.position.y = SPRITE_PIXELS * SPRITE_PIXEL_SIZE * 0.5 - SPRITE_SINK


func _nearest_passenger(max_distance: float) -> CrowdNPC:
	var best: CrowdNPC = null
	var best_distance := max_distance
	for node in get_parent().get_children():
		var other := node as CrowdNPC
		if other == null or other == self or not other.can_chat():
			continue
		var distance := _flat_distance(global_position, other.global_position)
		if distance < best_distance:
			best_distance = distance
			best = other
	return best


func _flat_distance(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z))


func _has_animation(animation: StringName) -> bool:
	if sprite == null or sprite.sprite_frames == null:
		return false
	return sprite.sprite_frames.has_animation(animation)


func get_activity() -> String:
	return current_activity


func is_seated() -> bool:
	return _seated


func is_on_route() -> bool:
	return _on_route


func can_chat() -> bool:
	return (
		visible and _move_state == MoveState.IDLE and not _seated and not _on_route
		and _ambient == Ambient.WAIT
	)


func _ensure_material() -> void:
	if _material != null:
		return
	_material = ShaderMaterial.new()
	_material.shader = PALETTE_SHADER
	sprite.material_override = _material


func _find_atlas(frames: SpriteFrames) -> Texture2D:
	if frames == null:
		return null
	for animation in frames.get_animation_names():
		if frames.get_frame_count(animation) <= 0:
			continue
		var texture := frames.get_frame_texture(animation, 0)
		var atlas_texture := texture as AtlasTexture
		if atlas_texture != null:
			return atlas_texture.atlas
		return texture
	return null


func _play_idle() -> void:
	_play_animation(&"idle_front")


func _play_animation(animation: StringName) -> void:
	if sprite == null or sprite.sprite_frames == null:
		return
	var resolved := StringName("")
	if sprite.sprite_frames.has_animation(animation):
		resolved = animation
	else:
		for fallback in ["idle_front", "walk_front", "idle_side"]:
			if sprite.sprite_frames.has_animation(fallback):
				resolved = StringName(fallback)
				break
	if resolved != StringName(""):
		sprite.play(resolved)


func _to_vec3(color: Color) -> Vector3:
	return Vector3(color.r, color.g, color.b)
