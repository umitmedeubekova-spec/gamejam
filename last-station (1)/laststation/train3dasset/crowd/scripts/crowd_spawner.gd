class_name CrowdSpawner
extends Node
## Пулы пассажиров на платформе и в вагонах с общим генератором внешности.
## Расстояния профиля заданы в пикселях исходного спрайта и переводятся
## в метры через sprite_pixel_size.

signal npc_spawned(npc: CrowdNPC)
signal npc_removed(npc: CrowdNPC)
signal crowd_changed(total: int, by_type: Dictionary)
signal wave_flicker_requested
signal survival_wave_changed(wave: int)

enum Phase { NONE, STOP, TRAVEL }

@export_group("Профиль")
@export var profile: CrowdProfile
@export var population_enabled := true
@export var npc_scene: PackedScene
@export var rng_seed: int = 0
@export var log_stops: bool = true

@export_group("Сцена")
@export var npc_layer_path: NodePath = ^"../CrowdNPCs"
@export var station_npc_layer_path: NodePath = ^"../StationNPCs"
@export var player_path: NodePath = ^"../Student"
@export var train_path: NodePath = ^"../Train"
@export var sprite_pixel_size: float = 0.028
@export var floor_y: float = 1.10
@export var train_half_length: float = 38.27
@export var car_pitch: float = 20.2

@export_group("Станция")
## Passengers join the train count when they cross an open doorway.
@export var station_boarding_enabled: bool = true
@export var station_platform_npcs: int = 44
@export_range(0, 500, 1, "or_greater") var station_extra_npcs: int = 0
@export var station_bench_npcs: int = 12
@export var station_escalator_npcs: int = 4
@export var station_stair_npcs: int = 4
## How many waiting passengers walk into the train when its doors open. The
## first station gets a slightly bigger wave than the usual stop; the rest stay
## on the platform and supply later stops.
@export var station_boarding_count: int = 24
## Waiting people who walk in at every later stop that has a platform crowd,
## even when the carriage is already above its population target. Without this
## the plan sends nobody in and the platform queue just watches the train.
@export var station_stop_boarding: int = 16
## Share of the platform crowd that boards regular service.
@export_range(0.0, 1.0, 0.01) var station_boarding_share := 0.0
@export var station_train_capacity := 500
## Walking speed on the platform while boarding, metres per second. The
## opening station uses it for the calm "everyone walks in and sits" shot.
@export var boarding_speed: float = 1.2
## Walking speed for the queue at a later stop: people hurry so the doors can
## close inside the stop instead of standing open for the whole ride.
@export var stop_boarding_speed: float = 2.4
@export var station_floor_y: float = 1.10
@export var station_min_x: float = -9.30
@export var station_max_x: float = -1.90
@export var station_min_z: float = -34.0
@export var station_max_z: float = 39.50

@export_group("Внешние множители (EventManager)")
@export var external_damage_mult: float = 1.0
@export var speed_mult: float = 1.0

var _rng := RandomNumberGenerator.new()
var _active_seed: int = 0
var _registry: MetroCharacterRegistry
var _palette_manager: MetroPaletteManager
var _generator: MetroNpcGenerator
var _type_configs: Dictionary = {}

var _npc_layer: Node3D
var _station_npc_layer: Node3D
var _player: Node3D
var _train: Node3D
var _doors_local: Array[Vector3] = []
var _train_wall_x := NAN
var _door_positions: Array[Vector3] = []
var platform_door_limit := INF
var _car_index: int = 1
var _car_center_z: float = 28.17
var _car_min_z: float = 19.07
var _car_max_z: float = 37.27
## Bounds and doors for all four cars, rebuilt from the train transform.
var _cars: Array[Dictionary] = []
var _found_car_index: int = 1
var _car_refresh := 0.0

var _pool: Array[CrowdNPC] = []
var _free: Array[CrowdNPC] = []
var _secret_free: Array[CrowdNPC] = []
var _secret_seat_keys: Dictionary = {}
var _active: Array[CrowdNPC] = []

## Bench anchors passed by game.gd after it reads the cushions from the model.
## The dictionary is shared by all passengers, so a seat is claimed once.
var _train_seats: Array[Dictionary] = []
var _seat_claims: Dictionary = {}

## Station crowd is a separate pool: it is placed at load, sits on the ring
## benches, and loops along the escalator / staircase. It never disappears
## because the train ride starts, and it never counts toward the train cap.
var _station_seats: Array[Dictionary] = []
var _station_pool: Array[CrowdNPC] = []
var _station_active: Array[CrowdNPC] = []
## The platform crowd of the station the train is leaving: it rides out with
## its hall and is retired once it is off-screen, while the next station's
## crowd is already standing on the platform riding in.
var _retiring_station_npcs: Array[CrowdNPC] = []
var _station_seat_claims: Dictionary = {}
var _station_populated := false
var _next_station_npc_id: int = 1
## Platform passengers currently walking through a door, keyed by instance id.
## They stay in the station layer until CrowdNPC.door_crossed fires, because
## anything in the train layer is carried along by the train.
var _boarding_infos: Dictionary = {}
var _exiting_doors: Dictionary = {}
var _door_lanes: Dictionary = {}
var _door_next_step: Dictionary = {}
var _door_direction: Dictionary = {}
## Boarding path searches share a small real-time budget so a full platform
## cannot occupy an entire render frame.
const BOARDING_BUDGET_USEC := 2200
var _boarding_candidates: Array[CrowdNPC] = []
var _boarding_doors: Array[Vector3] = []
var _boarding_cursor := 0
var _boarding_offset := 0.0
var _retreat_queue: Array[CrowdNPC] = []
var _retreat_ids: Dictionary = {}
var _platform_ray := PhysicsRayQueryParameters3D.new()
var _path_cache: Dictionary = {}
var _cache_paths := false
var _shadow_refresh := 0.0
var _pending_extras: Array[Vector3] = []
var _pending_extras_cursor := 0
var _settle_extra_offset := 0.0
var _extras_parked := false

var _door_clock := 0.0
var _blocked_door_z: Array[float] = []
var _doors_open := false
var _station_boarding_pending := false
var _station_exits_pending := false
var _boarding_window_closed := false
var _station_boarding_target := 0
var _standing_places: Dictionary = {}
var _active_station_floor := 1.10
var _active_station_min_x := -8.3
var _active_station_max_x := -2.45
var _active_station_min_z := -34.0
var _active_station_max_z := 34.0
var _active_station_hall: Node3D
## Passengers that boarded from the platform before the player entered the
## train. begin_ride() keeps them instead of wiping the first carriage.
var _pre_ride_boarded := false
## Passengers from the platform wave that are still walking in or settling
## into seats before the first departure. The ride controller uses this to keep
## the train at the platform until the boarding shot is finished.
var _initial_wave_npcs: Array[CrowdNPC] = []
var _initial_fill := false

var _counts: Dictionary = {}
var _total_capped: int = 0
var _next_npc_id: int = 1
var _appearance_history: Array[String] = []
var _last_appearance_seed: int = 0

var _ride_active: bool = false
var _phase: Phase = Phase.NONE
var _level: int = 0
var _survival_wave: int = 1
var _last_population_level: int = 0
var _survival_target: int = 0
var _survival_paused: bool = false

var _stop_active: bool = false
var _stop_before: int = 0
var _stop_exits_actual: int = 0
var _stop_entries_actual: int = 0
var _stop_level: int = 0
var _stop_is_real: bool = true
var _entries_remaining: int = 0
var _exiting_count: int = 0
var _stop_logged: bool = false

var _found_target: Vector3 = Vector3.ZERO

var _entry_timer: Timer
var _force_timer: Timer
var _survival_group_timer: Timer
var _survival_wave_timer: Timer
var _survival_pause_timer: Timer


func _ready() -> void:
	_resolve_scene_nodes()
	_prepare_generator()
	_collect_doors()
	_create_timers()
	_create_pool()


func _process(delta: float) -> void:
	_door_clock += delta
	var start := Time.get_ticks_usec()
	_process_boarding_work()
	_update_platform_pool(start + BOARDING_BUDGET_USEC)
	_shadow_refresh -= delta
	if _shadow_refresh <= 0.0:
		_shadow_refresh = 0.15
		_update_passenger_shadows()
	# Keep the "current car" in sync while the student walks between cars, so
	# new passengers prefer the car the player is actually in.
	_car_refresh -= delta
	if _car_refresh > 0.0:
		return
	_car_refresh = 0.5
	_update_car()


func _update_platform_pool(deadline: int) -> void:
	if _pending_extras_cursor < _pending_extras.size():
		var limit := mini(_pending_extras.size(), _pending_extras_cursor + 12)
		while _pending_extras_cursor < limit:
			if _station_pool.is_empty():
				_create_station_pool(1)
			var local := _pending_extras[_pending_extras_cursor] + Vector3.BACK * _settle_extra_offset
			_spawn_extra_passenger(_station_npc_layer.to_global(local), _extras_parked)
			_pending_extras_cursor += 1
			if Time.get_ticks_usec() >= deadline:
				break
		if _pending_extras_cursor >= _pending_extras.size():
			_pending_extras.clear()
			_pending_extras_cursor = 0
		return
	if _phase != Phase.STOP or not uses_platform_queues() or not station_boarding_enabled \
			or not _retiring_station_npcs.is_empty() or Time.get_ticks_usec() >= deadline:
		return
	# Replacements for the next platform are instantiated during the stop,
	# instead of all in the first frame of the next leg.
	var target := station_platform_npcs + station_bench_npcs + station_escalator_npcs \
		+ station_stair_npcs + station_extra_npcs
	_create_station_pool(mini(target, _station_pool.size() + 3))


func _update_passenger_shadows() -> void:
	if _player == null:
		return
	var position := _player.global_position
	for group in [_active, _station_active, _retiring_station_npcs]:
		for npc: CrowdNPC in group:
			if is_instance_valid(npc):
				var radius := 14.0 if npc.has_detailed_shadow() else 12.0
				npc.set_detailed_shadow(npc.global_position.distance_squared_to(position) < radius * radius)


func _resolve_scene_nodes() -> void:
	_npc_layer = get_node_or_null(npc_layer_path) as Node3D
	_station_npc_layer = get_node_or_null(station_npc_layer_path) as Node3D
	_player = get_node_or_null(player_path) as Node3D
	_train = get_node_or_null(train_path) as Node3D
	_platform_ray.collision_mask = 1
	_platform_ray.hit_from_inside = true
	if _player is CollisionObject3D:
		_platform_ray.exclude = [(_player as CollisionObject3D).get_rid()]
	if _npc_layer == null:
		push_error("CrowdSpawner: не найден CrowdNPCs")
	if _player == null:
		push_error("CrowdSpawner: не найден Student")
	if _train == null:
		push_error("CrowdSpawner: не найден Train")


func _prepare_generator() -> void:
	_registry = MetroCharacterRegistry.new()
	_registry.discover()
	var palettes := MetroPaletteSet.make_default()
	_palette_manager = MetroPaletteManager.new(palettes)
	_generator = MetroNpcGenerator.new(_registry, palettes)
	_generator.set_seed(1)
	if profile == null:
		profile = CrowdProfile.new()
	for type in profile.types:
		if type == null:
			continue
		var config := _registry.get_config(type.generator_model_id)
		if config == null:
			push_warning("CrowdSpawner: нет config генератора для %s" % type.generator_model_id)
		else:
			_type_configs[type.id] = config


func _collect_doors() -> void:
	_doors_local.clear()
	_train_wall_x = NAN
	if _train == null:
		return
	var meshes := _train.find_children("*", "MeshInstance3D", true, false)
	for node in meshes:
		if not node is MeshInstance3D:
			continue
		var mesh := node as MeshInstance3D
		var node_name := String(mesh.name)
		if not node_name.contains("DoorLeft_") or not node_name.ends_with("_A"):
			continue
		var other_name := node_name.trim_suffix("_A") + "_B"
		var other := mesh.get_parent().get_node_or_null(other_name) as MeshInstance3D
		if other == null:
			continue
		var centre := (mesh.global_position + other.global_position) * 0.5
		_doors_local.append(_train.to_local(centre))
	_doors_local.sort_custom(func(a: Vector3, b: Vector3) -> bool: return a.z < b.z)
	if not _doors_local.is_empty():
		_train_wall_x = _train.to_global(_doors_local[0]).x


func _create_timers() -> void:
	_entry_timer = Timer.new()
	_entry_timer.one_shot = true
	_entry_timer.timeout.connect(_on_entry_timer_timeout)
	add_child(_entry_timer)

	_force_timer = Timer.new()
	_force_timer.one_shot = true
	_force_timer.timeout.connect(_on_force_timer_timeout)
	add_child(_force_timer)

	_survival_group_timer = Timer.new()
	_survival_group_timer.one_shot = true
	_survival_group_timer.timeout.connect(_on_survival_group_timeout)
	add_child(_survival_group_timer)

	_survival_wave_timer = Timer.new()
	_survival_wave_timer.one_shot = true
	_survival_wave_timer.timeout.connect(_on_survival_wave_timeout)
	add_child(_survival_wave_timer)

	_survival_pause_timer = Timer.new()
	_survival_pause_timer.one_shot = true
	_survival_pause_timer.timeout.connect(_on_survival_pause_timeout)
	add_child(_survival_pause_timer)


func _create_pool() -> void:
	if npc_scene == null:
		push_error("CrowdSpawner: не назначена сцена NPC")
		return
	_ensure_pool_size(profile.max_npcs + profile.secret_reserve)
	for npc in _secret_free:
		npc.counts_toward_cap = false


## Called by game.gd after it has read the cushion anchors from the train
## model. Positions are world-space, so the spawner only has to slice the list
## to the passenger's car.
func set_train_seats(seats: Array[Dictionary]) -> void:
	_train_seats = seats.duplicate()
	_seat_claims.clear()


## Called by game.gd after it has read the ring-bench markers. The station
## crowd is placed once, immediately, so every passenger is already standing
## or sitting when the first frame is drawn.
func set_station_seats(seats: Array[Dictionary]) -> void:
	_station_seats.clear()
	for index in seats.size():
		var seat: Dictionary = seats[index].duplicate()
		seat["key"] = index
		_station_seats.append(seat)


## Passengers that are currently in the carriage or on the platform. Used by the
## dialogue layer for speech bubbles and reactions; inactive pool members are
## left out.
func active_npcs() -> Array:
	var result: Array = []
	for npc in _active:
		if is_instance_valid(npc):
			result.append(npc)
	for npc in _station_active:
		if is_instance_valid(npc):
			result.append(npc)
	return result


func populate_station(hall: Node3D = null) -> void:
	if not population_enabled:
		return
	if _station_populated or _station_npc_layer == null or profile == null:
		return
	_station_populated = true
	_active_station_hall = hall
	_set_platform_bounds(station_min_x, station_max_x, station_min_z, station_max_z, station_floor_y)
	var total := (
		station_platform_npcs + station_bench_npcs
		+ station_escalator_npcs + station_stair_npcs
	)
	_create_station_pool(total)
	var obstacles := _station_obstacles()

	# 1) People already sitting on the ring benches around the pillars.
	# Spread them over all four benches rather than letting random chance fill
	# one bench and leave the rest empty.
	var seated := 0
	for bench_z in [-20.0, -4.0, 12.0, 28.0]:
		var group: Array[Dictionary] = []
		for seat in _station_seats:
			var sit: Vector3 = seat.get("sit", Vector3.ZERO)
			if absf(sit.z - bench_z) < 2.5:
				group.append(seat)
		_shuffle_station_seats(group)
		var take := mini(3, group.size())
		for index in take:
			if seated >= station_bench_npcs:
				break
			var seat: Dictionary = group[index]
			if not _spawn_seated_station_npc(seat, obstacles):
				continue
			seated += 1
		if seated >= station_bench_npcs:
			break
	# If a bench group had fewer than two markers, fill the rest from any seat.
	if seated < station_bench_npcs:
		var rest := _station_seats.duplicate()
		_shuffle_station_seats(rest)
		for seat in rest:
			if seated >= station_bench_npcs:
				break
			var key := int(seat.get("key", -1))
			if _station_seat_claims.has(key):
				continue
			if _spawn_seated_station_npc(seat, obstacles):
				seated += 1

	# 2) People walking on the platform. Most spawn near the player's end so
	# the hall does not look empty when the player first arrives.
	for index in station_platform_npcs:
		var position := _waiting_position(index, station_platform_npcs,
			station_min_x, station_max_x, station_min_z, station_max_z, station_floor_y, 0.0, obstacles)
		if position.x == INF:
			continue
		var npc := _activate_station_npc(position)
		if npc == null:
			continue
		npc.configure_ambient(
			_player, station_min_z, station_max_z, _station_seats,
			_station_seat_claims, station_min_x, station_max_x,
			station_floor_y, obstacles
		)

		npc.wait_for_service()

	# 3) People riding the escalator loop, up one lane and down the other.
	var escalator := _make_escalator_route()
	for index in station_escalator_npcs:
		var start_index := _route_start_index(escalator, index, station_escalator_npcs)
		var npc := _activate_station_npc(escalator[start_index])
		if npc == null:
			continue
		npc.configure_ambient(
			_player, station_min_z, station_max_z, _station_seats,
			_station_seat_claims, station_min_x, station_max_x,
			station_floor_y, obstacles
		)
		npc.start_route(escalator, 0.55, true, start_index)

	# 4) People walking up and down the staircase beside the escalator.
	var stairs := _make_stair_route()
	for index in station_stair_npcs:
		var start_index := _route_start_index(stairs, index, station_stair_npcs)
		var npc := _activate_station_npc(stairs[start_index])
		if npc == null:
			continue
		npc.configure_ambient(
			_player, station_min_z, station_max_z, _station_seats,
			_station_seat_claims, station_min_x, station_max_x,
			station_floor_y, obstacles
		)
		npc.start_route(stairs, 0.62, true, start_index)
	_spawn_extra_station_npcs(hall, 0.0)


func _spawn_seated_station_npc(seat: Dictionary, obstacles: Array[Dictionary]) -> bool:
	var sit: Vector3 = seat.get("sit", Vector3.ZERO)
	var npc := _activate_station_npc(sit)
	if npc == null:
		return false
	npc.configure_ambient(
		_player, station_min_z, station_max_z, _station_seats,
		_station_seat_claims, station_min_x, station_max_x,
		station_floor_y, obstacles
	)
	npc.start_seated(seat)
	return true


## Called by game.gd once the arriving train has opened its doors. The closest
## waiting passengers leave the benches/platform and walk in through the nearest
## door; they become ordinary train passengers from that moment.
func board_waiting_passengers(count: int = -1) -> int:
	if not station_boarding_enabled or not _station_populated or profile == null:
		return 0
	_update_car()
	if _counts.is_empty():
		_counts = profile.empty_counts()
	_initial_wave_npcs.clear()
	var limit := station_boarding_count if count < 0 else count
	var boarded := 0
	for index in limit:
		if not _board_one_station_npc():
			break
		boarded += 1
	if boarded > 0 and log_stops:
		print("station boarding: %d passengers entered the train" % boarded)
	return boarded


## Pending platform passengers stay on this platform when their doors close.
func cancel_platform_boarding(keep_crossing := false) -> void:
	_clear_boarding_plan()
	for npc in _station_active.duplicate():
		if npc == null or not npc.is_boarding():
			continue
		if keep_crossing and npc.has_boarding_reservation():
			continue
		_cancel_boarder(npc)


func settle_doorways_for_departure() -> void:
	cancel_platform_boarding()
	_cancel_exits()


func _cancel_exits() -> void:
	for npc in _active.duplicate():
		if npc.is_exiting():
			npc.cancel_exit()
	_exiting_count = 0
	_clear_door_traffic()


## The ride controller closes the boarding window well before the departure:
## everyone still queued gives up and walks away, and from this moment the
## passengers already using a doorway clear it before alighting begins.
## A late door opening does not start another boarding wave.
func finish_boarding_window() -> void:
	if not _stop_active:
		return
	_boarding_window_closed = true
	cancel_platform_boarding(true)
	_station_boarding_pending = false
	if log_stops:
		print("station boarding window closed: the remaining queue gives up")
	_maybe_finish_stop()


func _cancel_boarder(npc: CrowdNPC, give_up := true) -> void:
	var id := npc.get_instance_id()
	# A passenger already over the threshold stays aboard; cancel_boarding
	# reports the crossing first, which adopts them as a rider. Everyone
	# else gives up and walks away to wait for the next train.
	var stayed_aboard: bool = npc.cancel_boarding()
	var reservation: Dictionary = _boarding_infos.get(id, {})
	if not reservation.is_empty():
		_release_door(reservation["lane"], id)
		_boarding_infos.erase(id)
	if give_up and not stayed_aboard:
		if not _retreat_ids.has(npc):
			_retreat_queue.append(npc)
		_retreat_ids[npc] = npc.npc_id


## The doors closed before this passenger could board: they turn around,
## leave the door area and wait for the next train further up the platform.
## The walk pushes through the lingering crowd so nobody gets pinned again.
func _send_boarder_away(npc: CrowdNPC) -> void:
	var point := _retreat_point(npc)
	if point.is_finite() and npc.platform_path_clear.is_valid():
		var path := _boarding_path(npc.global_position, point)
		if not path.is_empty():
			var route: Array[Vector3] = [npc.global_position]
			route.append_array(path)
			npc.wait_for_service()
			npc.start_route(route, 1.45, false, 0, true)
			npc.current_activity = "уходит ждать следующий поезд"
			return
	npc.wait_for_service()


## A waiting spot away from the doors and the player, on the far side of the
## platform and between two doors. The closest suitable spot wins, so the
## passenger backs off a few metres instead of crossing the whole platform.
## `_boarding_path` supplies the waypoints, so the walk can never lead
## through a wall or a pillar.
func _retreat_point(npc: CrowdNPC) -> Vector3:
	var from := npc.global_position
	var far_x := _active_station_min_x + 0.6
	var best := Vector3.INF
	var best_distance := INF
	for attempt in 40:
		var point := Vector3(
			far_x + _rng.randf_range(0.0, 0.7),
			_active_station_floor,
			_rng.randf_range(_active_station_min_z + 1.0, _active_station_max_z - 1.0))
		var distance := _flat_distance(point, from)
		if distance < 2.2 or distance >= best_distance:
			continue
		var near_door := false
		for door in _door_positions:
			if absf(door.z - point.z) < 2.0:
				near_door = true
				break
		if near_door:
			continue
		if _player != null and _flat_distance(point, _player.global_position) < 0.9:
			continue
		best = point
		best_distance = distance
	return best


## Rebuilds the platform crowd for a different station map. The station's own
## map is normalised by the game, so it only needs the walkable rectangle and
## floor height. Existing waiting NPCs are recycled into the pool; the boarded
## ones are already ordinary train passengers and stay on the train.
func rebuild_station_crowd(
	min_x: float, max_x: float, min_z: float, max_z: float,
	floor: float, count: int = 60, seats: Array[Dictionary] = [], hall: Node3D = null
) -> void:
	_clear_boarding_plan()
	_retreat_queue.clear()
	_retreat_ids.clear()
	_pending_extras.clear()
	_pending_extras_cursor = 0
	_retiring_station_npcs.assign(_station_active)
	retire_linked_station_crowd()
	_spawn_platform_groups(0.0, min_x, max_x, min_z, max_z, floor, count, seats, hall)


func link_station_crowd(
	offset_z: float,
	min_x: float = NAN, max_x: float = NAN, min_z: float = NAN, max_z: float = NAN,
	floor: float = NAN, count: int = 60, seats: Array[Dictionary] = [], hall: Node3D = null
) -> void:
	_clear_boarding_plan()
	_retreat_queue.clear()
	_retreat_ids.clear()
	_pending_extras.clear()
	_pending_extras_cursor = 0
	_retiring_station_npcs.assign(_station_active)
	_station_active.clear()
	_spawn_platform_groups(
		offset_z, station_min_x if is_nan(min_x) else min_x,
		station_max_x if is_nan(max_x) else max_x, station_min_z if is_nan(min_z) else min_z,
		station_max_z if is_nan(max_z) else max_z, station_floor_y if is_nan(floor) else floor,
		count, seats, hall
	)


func _spawn_platform_groups(offset_z: float, min_x: float, max_x: float, min_z: float,
		max_z: float, floor: float, count: int, seats: Array[Dictionary], hall: Node3D) -> void:
	if not population_enabled:
		return
	_active_station_hall = hall
	_set_platform_bounds(min_x, max_x, min_z, max_z, floor)
	set_station_seats(seats)
	_station_seat_claims = {}
	var bench_spots := _station_seats.duplicate()
	_shuffle_station_seats(bench_spots)
	_create_station_pool(count)
	for index in count:
		var use_bench := index < mini(bench_spots.size(), station_bench_npcs)
		var seat: Dictionary = bench_spots[index] if use_bench else {}
		var point := Vector3.INF
		if use_bench:
			point = seat["sit"]
			point.y = floor
			point.z += offset_z
		else:
			point = _waiting_position(index, count, min_x, max_x, min_z, max_z, floor, offset_z, [])
		if not point.is_finite():
			continue
		var npc := _activate_station_npc(point)
		if npc == null:
			continue
		npc.configure_ambient(_player, min_z, max_z, _station_seats, _station_seat_claims,
			min_x, max_x, floor)
		npc.wait_for_service()
		if use_bench:
			npc.start_seated(seat, offset_z)
	_station_populated = true
	_spawn_extra_station_npcs(hall, offset_z)


func _set_platform_bounds(min_x: float, max_x: float, min_z: float, max_z: float, floor: float) -> void:
	_active_station_min_x = min_x
	_active_station_max_x = max_x
	_active_station_min_z = min_z
	_active_station_max_z = max_z
	_active_station_floor = floor


func _waiting_position(index: int, count: int, min_x: float, max_x: float, min_z: float,
		max_z: float, floor: float, offset_z: float, obstacles: Array[Dictionary]) -> Vector3:
	# Spread small groups all along the platform, near the usual boarding line.
	var groups := maxi(4, ceili(float(count) / 5.0))
	var t := (float(index % groups) + 0.5) / groups
	var center_z := lerpf(min_z + 2.0, max_z - 2.0, t)
	for attempt in 12:
		var local := Vector3(
			_rng.randf_range(maxf(min_x, max_x - 2.2), max_x), floor,
			clampf(center_z + _rng.randf_range(-1.9, 1.9), min_z, max_z))
		if _station_point_blocked(local, obstacles):
			continue
		var point := local + Vector3.BACK * offset_z
		if _player != null and _flat_distance(point, _player.global_position) < 1.0:
			continue
		var space_free := true
		for npc in _station_active:
			if _flat_distance(point, npc.global_position) < 0.57:
				space_free = false
				break
		if space_free:
			return point
	return Vector3.INF


## Fill the rest of the walkable platform with slightly offset positions
## while preserving the spacing between passengers.
func _extra_waiting_positions(hall: Node3D, count: int, offset_z: float) -> Array[Vector3]:
	var positions: Array[Vector3] = []
	if count <= 0 or not is_instance_valid(hall):
		return positions
	var min_x := _active_station_min_x
	if hall is StationMap:
		min_x = hall.platform_edge_x - minf(hall.platform_width - 0.6, 6.3)
	const SPACING := 0.64
	var candidates: Array[Vector2] = []
	for column in floori((_active_station_max_x - min_x) / SPACING):
		var x := min_x + (column + 0.5) * SPACING
		for row in floori((_active_station_max_z - _active_station_min_z) / SPACING):
			var z := _active_station_min_z + (row + 0.5) * SPACING
			candidates.append(Vector2(x + _rng.randf_range(-0.027, 0.027),
				z + _rng.randf_range(-0.027, 0.027)))
	for index in range(candidates.size() - 1, 0, -1):
		var other := _rng.randi_range(0, index)
		var point := candidates[index]
		candidates[index] = candidates[other]
		candidates[other] = point

	# The clearance radius is smaller than a grid cell. Only nine buckets
	# can contain a passenger close enough to reject a candidate.
	const CELL := 0.57
	var occupied: Dictionary = {}
	for npc in _station_active:
		var foot := npc.global_position
		if absf(foot.y - _active_station_floor) < 0.45:
			var point := Vector2(foot.x, foot.z)
			var key := Vector2i((point / CELL).floor())
			var bucket: Array = occupied.get_or_add(key, [])
			bucket.append(point)
	var space := hall.get_world_3d().direct_space_state
	var capsule := CapsuleShape3D.new()
	capsule.radius = 0.26
	capsule.height = 1.65
	var clearance := PhysicsShapeQueryParameters3D.new()
	clearance.shape = capsule
	clearance.collision_mask = 1
	var ground := PhysicsRayQueryParameters3D.new()
	ground.collision_mask = 1
	if _player is CollisionObject3D:
		ground.exclude = [(_player as CollisionObject3D).get_rid()]
		clearance.exclude = ground.exclude
	var player_position := Vector2.INF
	if _player != null:
		player_position = Vector2(_player.global_position.x, _player.global_position.z)
	for local in candidates:
		var shifted := Vector2(local.x, local.y + offset_z)
		if shifted.distance_squared_to(player_position) < 1.0:
			continue
		if _platform_point_occupied(shifted, occupied, CELL):
			continue
		var target := Vector3(local.x, _active_station_floor, local.y)
		ground.from = target + Vector3.UP * 0.35
		ground.to = target - Vector3.UP * 0.18
		var hit := space.intersect_ray(ground)
		if hit.is_empty() or not hall.is_ancestor_of(hit["collider"]) or hit["normal"].y < 0.72:
			continue
		var floor_point: Vector3 = hit["position"]
		clearance.transform = Transform3D(Basis.IDENTITY, floor_point + Vector3.UP * 0.86)
		if not space.intersect_shape(clearance, 1).is_empty():
			continue
		positions.append(floor_point + Vector3.BACK * offset_z)
		if positions.size() >= count:
			break
	return positions


func _platform_point_occupied(point: Vector2, grid: Dictionary, cell: float) -> bool:
	var center := Vector2i((point / cell).floor())
	for x in range(center.x - 1, center.x + 2):
		for y in range(center.y - 1, center.y + 2):
			var key := Vector2i(x, y)
			if grid.has(key):
				for other: Vector2 in grid[key]:
					if point.distance_squared_to(other) < cell * cell:
						return true
	return false


func _spawn_extra_station_npcs(hall: Node3D, offset_z: float) -> void:
	if station_extra_npcs <= 0:
		return
	var points := _extra_waiting_positions(hall, station_extra_npcs, offset_z)
	if not is_zero_approx(offset_z):
		_extras_parked = true
		_settle_extra_offset = 0.0
		for point in points:
			_pending_extras.append(_station_npc_layer.to_local(point))
		return
	_create_station_pool(points.size())
	for point in points:
		_spawn_extra_passenger(point, false)


func _spawn_extra_passenger(point: Vector3, parked: bool) -> void:
	var npc := _activate_station_npc(point)
	if npc == null:
		return
	npc.configure_ambient(_player, _active_station_min_z, _active_station_max_z,
		_station_seats, _station_seat_claims, _active_station_min_x,
		_active_station_max_x, _active_station_floor)
	npc.wait_for_service()
	if parked:
		npc.set_process(false)


## The platform layer slides while the crowd rides in, so the passengers were
## placed in the layer's shifted space. Once it is back on its origin their own
## positions have to follow, otherwise the whole platform jumps back a station.
func settle_linked_station_crowd(offset_z: float) -> void:
	_extras_parked = false
	_settle_extra_offset = offset_z
	if is_zero_approx(offset_z):
		return
	for npc in _station_active:
		if npc == null:
			continue
		npc.position.z += offset_z
		npc.settle_boarding_platform()
		npc.set_process(true)


func pause_linked_ambient() -> void:
	# The platform the train is leaving stays in the window for a while, so its
	# passengers must keep walking and animating instead of freezing the moment
	# the doors close. Only the crowd riding in with the next platform waits.
	for npc in _retiring_station_npcs:
		npc.set_process(true)
	for npc in _station_active:
		npc.set_process(npc.is_boarding())


## Retires the platform crowd of the station the train has just left. It is
## already off-screen, so it can be recycled without a pop in the shot.
func retire_linked_station_crowd() -> void:
	for npc in _retiring_station_npcs:
		if npc == null:
			continue
		_boarding_infos.erase(npc.get_instance_id())
		_station_active.erase(npc)
		_recycle_passenger(npc)
	_retiring_station_npcs.clear()


func _pick_station_boarder() -> CrowdNPC:
	var candidates: Array[CrowdNPC] = []
	for npc in _station_active:
		if npc.visible and not npc.is_on_route() and not npc.is_boarding() \
				and not npc.is_entering() and not npc.left_train:
			candidates.append(npc)
	if candidates.is_empty():
		return null
	# Pick between groups independently of where the player is standing.
	return candidates[_rng.randi_range(0, candidates.size() - 1)]


func _board_one_station_npc() -> bool:
	if not station_boarding_enabled or _door_positions.is_empty():
		return false
	if profile == null or _npc_layer == null or _total_capped + _boarding_infos.size() >= profile.max_npcs:
		return false
	for attempt in 8:
		var npc := _pick_station_boarder()
		if npc == null:
			break
		if _queue_passenger(npc):
			return true
	return false


func uses_platform_queues() -> bool:
	return station_boarding_share > 0.0 and _station_populated \
		and profile != null and profile.mode == CrowdProfile.Mode.NORMAL


func prepare_platform_boarding(door_limit: float, offset_z := 0.0) -> void:
	if not uses_platform_queues():
		return
	var doors: Array[Vector3] = []
	for local_door in _doors_local:
		if absf(local_door.z) > door_limit:
			continue
		var door := _train.to_global(local_door) - Vector3.BACK * _train.global_position.z
		door.y = floor_y
		# The door has to lie on this platform's walkable strip; a carriage
		# end can stick out past a shorter platform.
		if door.z < _active_station_min_z - 1.0 or door.z > _active_station_max_z + 1.0:
			continue
		var line := _platform_threshold(door)
		if _platform_path_clear(line - Vector3.RIGHT * 0.5, line):
			doors.append(door)
	_station_boarding_target = _platform_boarding_target()
	_queue_platform_wave(doors, offset_z)


func _platform_boarding_target() -> int:
	var waiting := 0
	for npc in _station_active:
		if npc.visible and not npc.left_train:
			waiting += 1
	return ceili(waiting * station_boarding_share)


func _fill_open_door_queues() -> void:
	if not _station_boarding_pending or not _doors_open or not station_boarding_enabled:
		return
	_station_boarding_pending = false
	if _station_exits_pending:
		_station_exits_pending = false
		_begin_exits(_active.size())
	# A closed boarding window must not re-queue a fresh wave when the door
	# leaves finish sliding: the leftovers already gave up and walked away.
	if not _boarding_window_closed:
		_queue_platform_wave(_door_positions)
	_maybe_finish_stop()


func _queue_platform_wave(available_doors: Array[Vector3], offset_z := 0.0) -> void:
	_clear_boarding_plan()
	if available_doors.is_empty() or not _boarding_room_left():
		return
	var distances: Dictionary = {}
	for npc in _station_active:
		if not npc.visible or npc.is_boarding() or npc.is_entering() or npc.left_train:
			continue
		# Loops belong to the stairs and escalators, not the boarding wave.
		if (npc.is_on_route() and npc.route_loop) or (not is_zero_approx(offset_z) and npc.is_seated()):
			continue
		var origin := npc.boarding_origin() - Vector3.BACK * offset_z
		var nearest := INF
		for door in available_doors:
			nearest = minf(nearest, origin.distance_squared_to(door))
		_boarding_candidates.append(npc)
		distances[npc] = nearest
	_boarding_candidates.sort_custom(func(a: CrowdNPC, b: CrowdNPC) -> bool:
		return distances[a] < distances[b])
	_boarding_doors.assign(available_doors)
	_boarding_offset = offset_z
	# Offset queries belong to a parked hall and must finish before it moves.
	if not is_zero_approx(offset_z):
		_process_boarding_work(0)


func _boarding_room_left() -> bool:
	var boarded := _stop_entries_actual if _stop_active else 0
	var pending := _boarding_infos.size()
	return boarded + pending < _station_boarding_target and _total_capped + pending < get_train_capacity()


func _clear_boarding_plan() -> void:
	_boarding_candidates.clear()
	_boarding_doors.clear()
	_boarding_cursor = 0


func _process_boarding_work(budget_usec := BOARDING_BUDGET_USEC) -> void:
	if _boarding_candidates.is_empty() and _retreat_queue.is_empty():
		return
	var deadline := Time.get_ticks_usec() + budget_usec
	_cache_paths = true
	if not _boarding_candidates.is_empty():
		_step_boarding_plan(deadline, budget_usec > 0)
	while not _retreat_queue.is_empty() and (budget_usec == 0 or Time.get_ticks_usec() < deadline):
		var npc: CrowdNPC = _retreat_queue.pop_back()
		var passenger_id = _retreat_ids.get(npc)
		_retreat_ids.erase(npc)
		if is_instance_valid(npc) and npc.npc_id == passenger_id and npc.visible 				and not npc.ride_passenger and not npc.is_boarding():
			_send_boarder_away(npc)
	_cache_paths = false
	_path_cache.clear()


func _step_boarding_plan(deadline: int, budgeted: bool) -> void:
	var door_queues: Dictionary = {}
	for reservation: Dictionary in _boarding_infos.values():
		var lane: int = reservation["lane"]
		door_queues[lane] = int(door_queues.get(lane, 0)) + 1
	while _boarding_cursor < _boarding_candidates.size() and _boarding_room_left():
		var npc := _boarding_candidates[_boarding_cursor]
		_boarding_cursor += 1
		if is_instance_valid(npc) and npc.visible and not npc.is_boarding() and not npc.ride_passenger:
			_queue_ranked_passenger(npc, door_queues)
		if budgeted and Time.get_ticks_usec() >= deadline:
			break
	if _boarding_cursor >= _boarding_candidates.size() or not _boarding_room_left():
		_clear_boarding_plan()
		_maybe_finish_stop()


func _queue_ranked_passenger(npc: CrowdNPC, door_queues: Dictionary) -> void:
	var origin := npc.boarding_origin() - Vector3.BACK * _boarding_offset
	var ranked: Array[Vector2] = []
	for index in _boarding_doors.size():
		var door := _boarding_doors[index]
		var queued := int(door_queues.get(_door_key(door), 0))
		ranked.append(Vector2(_flat_distance(origin, door) + queued * 0.9, index))
	ranked.sort_custom(func(a: Vector2, b: Vector2) -> bool: return a.x < b.x)
	for entry in ranked:
		var door := _boarding_doors[int(entry.y)]
		var lane := _door_key(door)
		var count := int(door_queues.get(lane, 0))
		if _queue_at_door(npc, door, count, true, _boarding_offset):
			door_queues[lane] = count + 1
			return


func _queue_passenger(npc: CrowdNPC) -> bool:
	var expected := _counts.duplicate()
	for info: Dictionary in _boarding_infos.values():
		var type: StringName = info["type"]
		expected[type] = int(expected.get(type, 0)) + 1
	if not profile.can_accept_type(npc.npc_type, expected):
		return false
	var door := _choose_passenger_door(npc.global_position, true)
	var lane := _door_key(door)
	var queue_size := 0
	for reservation: Dictionary in _boarding_infos.values():
		if reservation["lane"] == lane:
			queue_size += 1
	return _queue_at_door(npc, door, queue_size)


func _platform_threshold(door: Vector3) -> Vector3:
	return Vector3(door.x - 0.47, _active_station_floor, door.z)


func _inside_threshold(door: Vector3) -> Vector3:
	return door + Vector3.RIGHT * 0.48


func _queue_at_door(npc: CrowdNPC, door: Vector3, queue_size: int, mass := false,
		offset_z := 0.0) -> bool:
	var threshold := _platform_threshold(door)
	var approach := threshold + Vector3(
		-0.25 - mini(queue_size, 3) * 0.33, 0.0, 0.38 if queue_size % 2 == 0 else -0.38)
	if mass:
		var row := floorf(float(queue_size) / 6.0)
		var side := -1.0 if queue_size % 2 == 0 else 1.0
		approach = threshold + Vector3(-0.36 - row * 0.44, 0.0,
			(0.42 + floorf(float(queue_size % 6) / 2.0) * 0.41) * side)
	if not _platform_path_clear(approach, threshold):
		approach = threshold
	var origin := npc.boarding_origin() - Vector3.BACK * offset_z
	var path := _boarding_path(origin, approach)
	if path.is_empty() and mass and approach != threshold:
		approach = threshold
		path = _boarding_path(origin, approach)
	if path.is_empty():
		return false
	_boarding_infos[npc.get_instance_id()] = {
		"door": door,
		"lane": _door_key(door),
		"type": npc.npc_type,
		"mass": mass,
	}
	if not _ride_active:
		_pre_ride_boarded = true
	if not _ride_active or _initial_fill:
		_initial_wave_npcs.append(npc)
	var walk := stop_boarding_speed if _ride_active else boarding_speed
	if mass:
		walk = _rng.randf_range(1.08, 1.32)
	var delay := _rng.randf_range(0.2, 1.8) if mass and not _doors_open else 0.0
	npc.begin_board(threshold, _inside_threshold(door), door.x,
		walk * maxf(speed_mult, 0.01), _boarding_access, path, offset_z, delay)
	return true


func _boarding_path(origin: Vector3, approach: Vector3) -> Array[Vector3]:
	if _platform_path_clear(origin, approach):
		return [approach]
	for lane_x in [-2.24, -2.02, -2.58]:
		for shift in [0.0, -0.65, 0.65, -1.35, 1.35]:
			var first := Vector3(lane_x, approach.y, origin.z + shift)
			var last := Vector3(lane_x, approach.y, approach.z)
			if _platform_path_clear(origin, first) and _platform_path_clear(first, last) \
					and _platform_path_clear(last, approach):
				return [first, last, approach]
	# A wall or column can cut off the direct diagonal to the aisle. Walk
	# along the current side first, then cross through a clear gap.
	for shift: float in [-1.15, 1.15, -2.25, 2.25, -3.4, 3.4]:
		var corner := Vector3(origin.x, origin.y, origin.z + shift)
		if not _platform_path_clear(origin, corner):
			continue
		if _platform_path_clear(corner, approach):
			return [corner, approach]
		for lane_x: float in [-2.24, -2.02, -2.58, -3.05]:
			var first := Vector3(lane_x, approach.y, corner.z)
			var last := Vector3(lane_x, approach.y, approach.z)
			if _platform_path_clear(corner, first) and _platform_path_clear(first, last) \
					and _platform_path_clear(last, approach):
				return [corner, first, last, approach]
	return []


func _platform_path_clear(from: Vector3, to: Vector3) -> bool:
	if from.distance_squared_to(to) < 0.0001:
		return true
	if not _cache_paths:
		return _cast_platform_path(from, to)
	var targets: Dictionary = _path_cache.get_or_add(from, {})
	if targets.has(to):
		return targets[to]
	var clear := _cast_platform_path(from, to)
	targets[to] = clear
	return clear


func _cast_platform_path(from: Vector3, to: Vector3) -> bool:
	var space := _train.get_world_3d().direct_space_state
	if not _platform_ray_clear(space, from, to, Vector3.UP * 0.57):
		return false
	var lateral := Vector3(to.z - from.z, 0.0, from.x - to.x).normalized() * 0.16
	return _platform_ray_clear(space, from, to, Vector3.UP * 1.1 + lateral) \
		and _platform_ray_clear(space, from, to, Vector3.UP * 1.1 - lateral)


func _platform_ray_clear(space: PhysicsDirectSpaceState3D, from: Vector3, to: Vector3, offset: Vector3) -> bool:
	_platform_ray.from = from + offset
	_platform_ray.to = to + offset
	return space.intersect_ray(_platform_ray).is_empty()


func _door_key(door: Vector3) -> int:
	return roundi(door.z * 10.0)


func _choose_passenger_door(from: Vector3, boarding: bool, min_z := -INF, max_z := INF) -> Vector3:
	var closest_distance := INF
	for door in _door_positions:
		if door.z >= min_z and door.z <= max_z:
			closest_distance = minf(closest_distance, absf(door.z - from.z))
	var best := Vector3.INF
	var score := INF
	for door in _door_positions:
		if door.z < min_z or door.z > max_z:
			continue
		var distance := absf(door.z - from.z)
		if distance > closest_distance + 6.0:
			continue
		var lane := _door_key(door)
		var queue := 0
		if boarding:
			for info: Dictionary in _boarding_infos.values():
				if info["lane"] == lane:
					queue += 1
		else:
			queue = _exiting_doors.values().count(lane)
		var queue_weight := 0.8 if uses_platform_queues() and not boarding else 2.4
		var priority := distance + queue * queue_weight + _rng.randf_range(0.0, 2.5)
		if priority < score:
			score = priority
			best = door
	return best


func has_passengers_in_doorway() -> bool:
	return not _door_lanes.is_empty()


func set_passenger_doors_open(open: bool) -> void:
	if _doors_open == open:
		return
	_doors_open = open
	if open:
		_refresh_accessible_doors()
		if uses_platform_queues():
			var accessible_lanes := {}
			for door in _door_positions:
				accessible_lanes[_door_key(door)] = true
			var snapshot := _station_active.duplicate()
			for npc in snapshot:
				var info: Dictionary = _boarding_infos.get(npc.get_instance_id(), {})
				if not info.is_empty() and not accessible_lanes.has(info["lane"]):
					_cancel_boarder(npc, false)
		_fill_open_door_queues()


func _refresh_accessible_doors() -> void:
	_blocked_door_z.clear()
	if _train == null or not is_inside_tree():
		return
	for local in _doors_local:
		var door := _train.to_global(local)
		door.y = floor_y
		var outside := _platform_threshold(door)
		var inside := _inside_threshold(door)
		if not _platform_path_clear(outside - Vector3.RIGHT * 0.12, inside):
			_blocked_door_z.append(local.z)
	_update_car()


func _boarding_access(npc: CrowdNPC) -> bool:
	var id := npc.get_instance_id()
	if not _boarding_infos.has(id):
		return false
	var info: Dictionary = _boarding_infos[id]
	var lane: int = info["lane"]
	if _boarding_window_closed:
		return false
	if info["mass"] and not _stop_active:
		return false
	if not info["mass"] and lane in _exiting_doors.values():
		return false
	# An occupied doorway may already have another boarder about to cross.
	var capacity := get_train_capacity()
	if _total_capped >= capacity - 64:
		var entering := 0
		for occupied_lane in _door_lanes:
			if _door_direction[occupied_lane]:
				entering += _door_lanes[occupied_lane].size()
		if _total_capped + entering >= capacity:
			return false
	return _reserve_door(lane, id, true)


func _exit_access(npc: CrowdNPC) -> bool:
	var id := npc.get_instance_id()
	if not _exiting_doors.has(id):
		return false
	# Everyone who is walking in gets to enter first; only when the last
	# boarding passenger has crossed a threshold may exits start.
	if not _boarding_infos.is_empty() or not _boarding_candidates.is_empty():
		return false
	var lane: int = _exiting_doors[id]
	return _reserve_door(lane, id, false)


func _reserve_door(lane: int, id: int, boarding: bool) -> bool:
	if not _doors_open:
		return false
	var crossing: Dictionary = _door_lanes.get(lane, {})
	# Passengers in the same direction can follow at walking distance. An
	# incoming queue yields until every passenger already coming out clears it.
	if not crossing.is_empty() and (not uses_platform_queues() or _door_direction[lane] != boarding):
		return false
	if _door_clock < float(_door_next_step.get(lane, 0.0)):
		return false
	crossing[id] = true
	_door_lanes[lane] = crossing
	_door_direction[lane] = boarding
	_door_next_step[lane] = _door_clock + (0.48 if boarding else 0.44)
	return true


func _release_door(lane: int, id: int) -> void:
	if not _door_lanes.has(lane):
		return
	var crossing: Dictionary = _door_lanes[lane]
	crossing.erase(id)
	if crossing.is_empty():
		_door_lanes.erase(lane)


func _clear_door_traffic() -> void:
	_door_lanes.clear()
	_door_next_step.clear()
	_door_direction.clear()
	_exiting_doors.clear()


## A passenger has stepped over the threshold. From here on they are an
## ordinary train passenger, so they get a train id, a bench list and a counter.
func _on_station_npc_crossed(npc: CrowdNPC) -> void:
	if npc == null:
		return
	var info: Dictionary = _boarding_infos.get(npc.get_instance_id(), {})
	_boarding_infos.erase(npc.get_instance_id())
	if not info.is_empty():
		_release_door(info["lane"], npc.get_instance_id())
	if info.is_empty() or profile == null or _npc_layer == null:
		return
	_station_active.erase(npc)
	npc.reparent(_npc_layer, true)
	npc.platform_path_clear = Callable()
	npc.counts_toward_cap = true
	npc.ride_passenger = true
	var mass: bool = info["mass"]
	# Short trips free enough room for the next platform's full boarding wave.
	npc.stations_remaining = (1 if _rng.randf() < 0.72 else 2) if mass else _rng.randi_range(1, 7)
	npc.ride_level = _level
	npc.npc_id = _next_npc_id
	_next_npc_id += 1
	npc.level_spawned = _level
	npc.speed_mult = speed_mult
	npc.set_damage_context(_level, damage_mult(_level), external_damage_mult)
	var car := _car_for_door(info["door"])
	var min_z := float(car.get("min_z", npc.global_position.z - 2.0))
	var max_z := float(car.get("max_z", npc.global_position.z + 2.0))
	npc.configure_ambient(
		_player, min_z, max_z, _seats_for_car(min_z, max_z), _seat_claims, -0.40, 0.35, floor_y
	)
	var start := npc.global_position
	var place := Vector3(_rng.randf_range(-0.12, 0.32), floor_y, start.z) if not mass \
		else _take_standing_place(npc, min_z, max_z)
	npc.hold_standing_place = mass
	npc.begin_enter(start, place, start.distance_to(place) / 1.25)
	_active.append(npc)
	_counts[npc.npc_type] = int(_counts.get(npc.npc_type, 0)) + 1
	_total_capped += 1
	_remember_appearance(npc.appearance_key)
	if _stop_active:
		_stop_entries_actual += 1
	npc_spawned.emit(npc)
	_emit_crowd_changed()
	_maybe_finish_stop()


func _take_standing_place(npc: CrowdNPC, min_z: float, max_z: float) -> Vector3:
	var best := npc.global_position
	var best_key := Vector2i.ZERO
	var best_distance := INF
	for row in floori((max_z - min_z - 1.5) / 0.44):
		var z := min_z + 0.75 + row * 0.44
		var near_door := false
		for door in _door_positions:
			if absf(door.z - z) < 0.52:
				near_door = true
				break
		if near_door:
			continue
		for x in [-0.49, 0.08, 0.54, -0.18]:
			var key := Vector2i(roundi(x * 100), roundi(z * 100))
			if _standing_places.has(key):
				continue
			var place := Vector3(x, floor_y, z)
			var distance := place.distance_squared_to(npc.global_position)
			if distance < best_distance:
				best_distance = distance
				best_key = key
				best = place
	if best_distance < INF:
		_standing_places[best_key] = npc
	return best


func _car_for_door(door: Vector3) -> Dictionary:
	for car in _cars:
		for candidate in car.get("doors", []):
			var point: Vector3 = candidate
			if Vector2(point.x - door.x, point.z - door.z).length() < 0.05:
				return car
	return {}


func _create_station_pool(total: int) -> void:
	if not population_enabled:
		return
	if npc_scene == null or _station_npc_layer == null:
		return
	while _station_pool.size() < total:
		var npc := npc_scene.instantiate() as CrowdNPC
		if npc == null:
			push_error("CrowdSpawner: NPC.tscn не содержит CrowdNPC")
			return
		_station_npc_layer.add_child(npc)
		npc.name = "StationNPC_%02d" % _station_pool.size()
		npc.visible = false
		npc.process_mode = Node.PROCESS_MODE_DISABLED
		npc.counts_toward_cap = false
		npc.setup_palette(_palette_manager)
		_station_pool.append(npc)


func _activate_station_npc(position: Vector3) -> CrowdNPC:
	if _station_pool.is_empty() or profile == null:
		return null
	var type_id := profile.pick_type(_rng, 3, {})
	var type := profile.get_type(type_id)
	if type == null:
		type_id = &"crowd"
		type = profile.get_type(type_id)
	if type == null:
		return null
	var config: MetroCharacterConfig = _type_configs.get(type_id)
	if config == null:
		config = _type_configs.get(&"crowd")
	if config == null:
		return null
	var data := _make_appearance(type, position)
	if data == null:
		return null
	var npc: CrowdNPC = _station_pool.pop_back()
	if not npc.door_crossed.is_connected(_on_station_npc_crossed):
		npc.door_crossed.connect(_on_station_npc_crossed)
	# A platform passenger who walks in becomes an ordinary train passenger and
	# later leaves through the same scripted exit. The train pool wires this in
	# _ensure_pool_size; a platform passenger has to get it here as well, or the
	# exit move parks them standing in the doorway for good.
	if not npc.exit_finished.is_connected(_on_npc_exit_finished):
		npc.exit_finished.connect(_on_npc_exit_finished)
	npc.npc_id = _next_station_npc_id
	_next_station_npc_id += 1
	npc.npc_type = type_id
	npc.base_damage = type.base_damage
	npc.level_spawned = _level
	npc.ride_passenger = false
	npc.ride_level = _level
	npc.counts_toward_cap = false
	npc.appearance_seed = _last_appearance_seed
	npc.appearance_key = data.unique_key()
	npc.crowd_trait = _pick_crowd_trait(type_id)
	npc.speed_mult = speed_mult
	npc.set_damage_context(_level, 1.0, external_damage_mult)
	npc.apply_visual(config, data)
	npc.global_position = position
	npc.platform_path_clear = _platform_path_clear
	npc.activate(_train_wall_x)
	_station_active.append(npc)
	return npc


func _station_obstacles() -> Array[Dictionary]:
	# Ring benches / pillars: a passenger should not walk through the bench or
	# end up standing inside the pillar.
	var result: Array[Dictionary] = []
	for z in [-20.0, -4.0, 12.0, 28.0]:
		result.append({"center": Vector3(-5.665, station_floor_y, z), "radius": 1.75})
	return result


func _station_point_blocked(point: Vector3, obstacles: Array[Dictionary]) -> bool:
	for obstacle in obstacles:
		var center: Vector3 = obstacle.get("center", Vector3.ZERO)
		if _flat_distance(point, center) < float(obstacle.get("radius", 0.0)):
			return true
	return false


func _shuffle_station_seats(seats: Array[Dictionary]) -> void:
	for index in range(seats.size() - 1, 0, -1):
		var swap := _rng.randi_range(0, index)
		var temp: Dictionary = seats[index]
		seats[index] = seats[swap]
		seats[swap] = temp


func _route_start_index(route: Array[Vector3], index: int, count: int) -> int:
	if route.is_empty() or count <= 0:
		return 0
	return clampi(int(float(index) * float(route.size()) / float(count)), 0, route.size() - 1)


func _make_escalator_route() -> Array[Vector3]:
	# World positions of the two moving escalator runs. Left travels +Z/up,
	# right travels -Z/down; the loop walks up the left lane and down the right.
	var left_x := -4.815
	var right_x := -6.515
	var bottom_z := 40.2
	var top_z := 44.47
	var bottom_y := 1.16
	var top_y := 3.017
	var points: Array[Vector3] = []
	points.append(Vector3(left_x, bottom_y, bottom_z))
	_append_route_segment(points, Vector3(left_x, bottom_y, bottom_z),
		Vector3(left_x, top_y, top_z), 3, true)
	_append_route_segment(points, Vector3(left_x, top_y, top_z),
		Vector3(right_x, top_y, top_z), 3, true)
	_append_route_segment(points, Vector3(right_x, top_y, top_z),
		Vector3(right_x, bottom_y, bottom_z), 3, true)
	_append_route_segment(points, Vector3(right_x, bottom_y, bottom_z),
		Vector3(left_x, bottom_y, bottom_z), 3, false)
	return points


func _make_stair_route() -> Array[Vector3]:
	# The wide staircase left of the escalator. Heights follow the imported
	# ramp: ~1.1 m at z 40.5, ~3.15 m at z 45.
	var left_x := -8.35
	var right_x := -7.75
	var bottom_z := 40.8
	var top_z := 45.0
	var bottom_y := 1.24
	var top_y := 3.15
	var points: Array[Vector3] = []
	points.append(Vector3(left_x, bottom_y, bottom_z))
	_append_route_segment(points, Vector3(left_x, bottom_y, bottom_z),
		Vector3(left_x, top_y, top_z), 3, true)
	_append_route_segment(points, Vector3(left_x, top_y, top_z),
		Vector3(right_x, top_y, top_z), 3, true)
	_append_route_segment(points, Vector3(right_x, top_y, top_z),
		Vector3(right_x, bottom_y, bottom_z), 3, true)
	_append_route_segment(points, Vector3(right_x, bottom_y, bottom_z),
		Vector3(left_x, bottom_y, bottom_z), 3, false)
	return points


func _append_route_segment(
	points: Array[Vector3], from: Vector3, to: Vector3,
	steps: int, include_end: bool
) -> void:
	var last := steps if include_end else steps - 1
	for step in range(1, last + 1):
		points.append(from.lerp(to, float(step) / float(steps)))


func _flat_distance(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x, a.z).distance_to(Vector2(b.x, b.z))


func _ensure_pool_size(total: int) -> void:
	if not population_enabled:
		return
	if npc_scene == null or _npc_layer == null:
		return
	while _pool.size() < total:
		var npc := npc_scene.instantiate() as CrowdNPC
		if npc == null:
			push_error("CrowdSpawner: NPC.tscn не содержит CrowdNPC")
			return
		var pool_index := _pool.size()
		_pool.append(npc)
		_npc_layer.add_child(npc)
		npc.name = "CrowdNPC_%02d" % pool_index
		npc.visible = false
		npc.process_mode = Node.PROCESS_MODE_DISABLED
		npc.setup_palette(_palette_manager)
		npc.arrived.connect(_on_npc_arrived)
		npc.exit_finished.connect(_on_npc_exit_finished)
		if pool_index < profile.max_npcs:
			_free.append(npc)
		else:
			_secret_free.append(npc)
			npc.counts_toward_cap = false


# ---------------------------------------------------------------------------
# Публичный API RideController
# ---------------------------------------------------------------------------

func begin_ride(p_profile: CrowdProfile = null) -> void:
	if p_profile != null:
		profile = p_profile
	if profile == null:
		push_error("CrowdSpawner.begin_ride: нет профиля")
		return
	_reset_timers()
	# Passengers who already walked in from the platform while the doors were
	# open must not be wiped by the first ride start. Keep them, their counters,
	# their appearance history and their ids.
	var keep_boarded := _pre_ride_boarded
	_pre_ride_boarded = false
	if not keep_boarded:
		_deactivate_all()
		_counts = profile.empty_counts()
		_total_capped = 0
		_next_npc_id = 1
		_appearance_history.clear()
		_seat_claims.clear()
		_initial_wave_npcs.clear()
	_update_car()
	_level = 0 if profile.mode == CrowdProfile.Mode.NORMAL else 1
	_survival_wave = 1
	_last_population_level = 0
	_survival_target = profile.get_wave_target(1)
	_survival_paused = false
	_phase = Phase.NONE
	_stop_active = false
	_stop_logged = false
	_ride_active = true

	if rng_seed == 0:
		_rng.randomize()
	else:
		_rng.seed = rng_seed
	_active_seed = int(_rng.seed)

	if keep_boarded:
		for npc in _active:
			npc.set_damage_context(_level, damage_mult(_level), external_damage_mult)
	var initial := 0 if uses_platform_queues() else profile.get_initial_count(_rng)
	# Passengers already walking to the doors count against the opening crowd,
	# even though they are not in the carriage yet.
	var missing := maxi(initial - _total_capped - _boarding_infos.size(), 0)
	_initial_fill = true
	for index in missing:
		if not _board_one_station_npc() and (not _station_populated or profile.mode == CrowdProfile.Mode.SURVIVAL):
			_spawn_initial_npc()
	_initial_fill = false
	_emit_crowd_changed()

	if profile.mode == CrowdProfile.Mode.SURVIVAL:
		_survival_target = profile.get_wave_target(_survival_wave)
		_start_survival_timers()
		survival_wave_changed.emit(_survival_wave)
		if log_stops:
			print("survival start total=%d target=%d" % [_total_capped, _survival_target])
	else:
		_last_population_level = 0
		_phase = Phase.STOP


func end_ride() -> void:
	cancel_platform_boarding()
	_clear_door_traffic()
	_ride_active = false
	_pre_ride_boarded = false
	_reset_timers()
	_deactivate_all()
	_counts = profile.empty_counts() if profile != null else {}
	_total_capped = 0
	_stop_active = false
	_station_boarding_pending = false
	_station_exits_pending = false
	_boarding_window_closed = false
	_station_boarding_target = 0
	_entries_remaining = 0
	_phase = Phase.NONE
	_seat_claims.clear()
	_emit_crowd_changed()


func on_stop_phase_started(level: int, is_real_station: bool, opening_stop: bool = false) -> void:
	if not _ride_active or profile == null:
		return
	_phase = Phase.STOP
	if is_real_station and not opening_stop:
		_notify_station_arrival(level)
	if profile.mode == CrowdProfile.Mode.SURVIVAL:
		return
	if not is_real_station:
		_log_no_change(level, false)
		return
	if level == 0 and _last_population_level > 0:
		_last_population_level = -1
	if uses_platform_queues() and station_boarding_enabled:
		_begin_mass_stop(level, opening_stop)
		return
	if opening_stop:
		_level = level
		_last_population_level = level
		_refresh_all_damage()
		_log_no_change(level, true)
		return
	if not _station_populated and level <= _last_population_level:
		_log_no_change(level, true)
		return

	_level = level
	_last_population_level = level
	_refresh_all_damage()

	var plan := profile.plan_stop(_total_capped, _level, _rng)
	_stop_active = true
	_stop_logged = false
	_stop_before = _total_capped
	_stop_level = _level
	_stop_is_real = true
	_stop_exits_actual = 0
	_stop_entries_actual = 0
	_entries_remaining = int(plan["entries"])
	_exiting_count = 0

	if _station_populated:
		_begin_exits(_active.size())
		var vacancies := maxi(0, profile.get_level_target(level) - _total_capped + _exiting_count)
		_entries_remaining = mini(32, maxi(station_stop_boarding, vacancies))
	else:
		_begin_exits(int(plan["exits"]))
	if _entries_remaining > 0:
		_entry_timer.start(profile.entry_initial_delay)
	else:
		_maybe_finish_stop()
	if _stop_active:
		if not _station_populated:
			_force_timer.start(profile.get_force_fill_time())


func _begin_mass_stop(level: int, opening_stop: bool) -> void:
	_level = level
	_last_population_level = level
	_refresh_all_damage()
	_stop_active = true
	_stop_logged = false
	_stop_before = _total_capped
	_stop_level = level
	_stop_exits_actual = 0
	_stop_entries_actual = 0
	_entries_remaining = 0
	_exiting_count = 0
	_station_boarding_target = _platform_boarding_target()
	_station_boarding_pending = true
	_station_exits_pending = not opening_stop
	_boarding_window_closed = false
	_fill_open_door_queues()
	_maybe_finish_stop()


func _notify_station_arrival(level: int) -> void:
	for npc in _active:
		if npc != null and npc.visible:
			npc.on_station_arrived(level)


func on_travel_phase_started() -> void:
	_phase = Phase.TRAVEL
	if _ride_active and _stop_active:
		_finish_stop_immediately()
	_station_boarding_pending = false
	_station_exits_pending = false
	_boarding_window_closed = false
	_clear_boarding_plan()
	_clear_door_traffic()
	_blocked_door_z.clear()


# ---------------------------------------------------------------------------
# Стоянка
# ---------------------------------------------------------------------------

func _begin_exits(count: int) -> void:
	if _door_positions.is_empty():
		return
	var eligible: Array[CrowdNPC] = []
	for npc in _active:
		if npc.counts_toward_cap and not npc.is_exiting() \
				and (not _station_populated or npc.stations_remaining <= 0):
			eligible.append(npc)
	var mass := uses_platform_queues()
	for index in mini(count, eligible.size()):
		var choice := _rng.randi_range(0, eligible.size() - 1)
		var npc := eligible[choice]
		eligible.remove_at(choice)
		var door := _choose_passenger_door(npc.global_position, false,
			npc.car_min_z if mass else -INF, npc.car_max_z if mass else INF)
		if not door.is_finite():
			continue
		_exiting_doors[npc.get_instance_id()] = _door_key(door)
		var landing := Vector3(door.x - 0.53, _active_station_floor, door.z)
		var walk := _rng.randf_range(2.35, 2.8) if mass else _rng.randf_range(1.45, 1.9)
		npc.begin_exit(landing, _inside_threshold(door), door.x, walk, _exit_access)
		_exiting_count += 1


func _nearest_door_position(from_position: Vector3) -> Vector3:
	var best := Vector3.ZERO
	var best_distance := INF
	var from_xz := Vector2(from_position.x, from_position.z)
	for door in _door_positions:
		var distance := from_xz.distance_to(Vector2(door.x, door.z))
		if distance < best_distance:
			best_distance = distance
			best = door
	return best


func _on_npc_arrived(_npc: CrowdNPC) -> void:
	pass


func _on_npc_exit_finished(npc: CrowdNPC) -> void:
	if _exiting_count > 0:
		_exiting_count -= 1
	_stop_exits_actual += 1
	var lane: int = _exiting_doors.get(npc.get_instance_id(), 0)
	_exiting_doors.erase(npc.get_instance_id())
	_release_door(lane, npc.get_instance_id())
	if _station_populated:
		_walk_into_station(npc)
	else:
		_deactivate_npc(npc)
	_emit_crowd_changed()
	_maybe_finish_stop()


func _walk_into_station(npc: CrowdNPC) -> void:
	_remove_rider(npc)
	npc.counts_toward_cap = false
	npc.ride_passenger = false
	npc.left_train = true
	npc.reparent(_station_npc_layer, true)
	npc.platform_path_clear = _platform_path_clear
	_station_active.append(npc)
	var start := npc.global_position
	npc.configure_ambient(_player, _active_station_min_z, _active_station_max_z,
		_station_seats, _station_seat_claims, -3.5, -2.0, _active_station_floor)
	if not npc.platform_exit_finished.is_connected(_on_platform_exit_finished):
		npc.platform_exit_finished.connect(_on_platform_exit_finished)
	var route: Array[Vector3] = [start]
	if _level == 0:
		var stairs := _make_stair_route()
		var stair_foot := stairs[0]
		var stair_path := _boarding_path(start, stair_foot)
		if not stair_path.is_empty() and _platform_path_clear(stair_foot, stairs[3]):
			route.append_array(stair_path)
			route.append_array(stairs.slice(1, 4))
	if route.size() == 1:
		var ends := [_active_station_min_z, _active_station_max_z]
		if _rng.randf() < 0.5:
			ends.reverse()
		for end_z: float in ends:
			var path := _boarding_path(start, Vector3(-2.24, _active_station_floor, end_z))
			if not path.is_empty():
				route.append_array(path)
				break
	if route.size() == 1:
		# A blocked exit must never send someone through the wall. Get clear
		# of the threshold and wait on the platform for the station to retire.
		for distance: float in [1.2, 0.7, 0.28]:
			var point := start - Vector3.RIGHT * distance
			if _platform_path_clear(start, point):
				npc.walk_to_waiting_point(point)
				break
		npc.wait_for_service()
		return
	npc.start_route(route, 1.25, false)


func _on_platform_exit_finished(npc: CrowdNPC) -> void:
	_station_active.erase(npc)
	_retiring_station_npcs.erase(npc)
	_recycle_passenger(npc)


func replenish_waiting_crowd() -> void:
	var remaining := 0
	for npc in _station_active:
		if not npc.left_train:
			remaining += 1
	var needed := maxi(0, station_platform_npcs + station_bench_npcs + station_extra_npcs - remaining)
	var points: Array[Vector3] = []
	if station_extra_npcs > 0:
		points = _extra_waiting_positions(_active_station_hall, needed, 0.0)
	else:
		for index in needed:
			var position := _waiting_position(index, needed, _active_station_min_x, _active_station_max_x,
				_active_station_min_z, _active_station_max_z, _active_station_floor, 0.0, [])
			if position.is_finite():
				points.append(position)
	_create_station_pool(points.size())
	for index in points.size():
		var point := points[index]
		var mid_z := (_active_station_min_z + _active_station_max_z) * 0.5
		var spacing := 0.9 + floorf(index / 3.0) * 0.64
		var entry_z := _active_station_min_z + spacing if point.z < mid_z else _active_station_max_z - spacing
		var entry := Vector3(-2.1 - float(index % 3) * 0.47, _active_station_floor, entry_z)
		var turn := Vector3(entry.x, entry.y, point.z)
		if not _platform_path_clear(entry, turn) or not _platform_path_clear(turn, point):
			continue
		var npc := _activate_station_npc(entry)
		if npc != null:
			npc.configure_ambient(_player, _active_station_min_z, _active_station_max_z,
				_station_seats, _station_seat_claims, _active_station_min_x, _active_station_max_x,
				_active_station_floor)
			npc.wait_for_service()
			npc.start_route([entry, turn, point], _rng.randf_range(1.1, 1.5), false)


func _on_entry_timer_timeout() -> void:
	if not _stop_active or not _ride_active:
		return
	if _entries_remaining <= 0:
		_maybe_finish_stop()
		return
	if _total_capped + _boarding_infos.size() >= profile.max_npcs:
		_entry_timer.start(profile.spawn_retry_delay)
		return
	if _spawn_one_stop_entry():
		_entries_remaining -= 1
		if not _station_populated:
			_stop_entries_actual += 1
		_emit_crowd_changed()
		if _entries_remaining > 0:
			_entry_timer.start(profile.get_entry_interval(_rng))
		else:
			_maybe_finish_stop()
	else:
		_entry_timer.start(profile.spawn_retry_delay)


func _spawn_one_stop_entry(force_inside: bool = false) -> bool:
	# At real stations new passengers come from the platform crowd.
	# A scene without a platform uses the same in-car spawn as survival.
	if _station_populated:
		return not force_inside and _board_one_station_npc()
	var type_id := profile.pick_type(_rng, _level, _counts, 0)
	var type := profile.get_type(type_id)
	if type == null:
		type_id = &"crowd"
		type = profile.get_type(type_id)
	if type == null:
		return false
	return _spawn_interior_npc(type)


func _on_force_timer_timeout() -> void:
	if _stop_active:
		_finish_stop_immediately()


func _finish_stop_immediately() -> void:
	if not _stop_active:
		return
	_entry_timer.stop()
	_force_timer.stop()
	if _station_populated:
		_cancel_exits()
	else:
		_force_finish_exiting()
	# A full car can reject a point even when another car has room, so a single
	# failed attempt must not abandon the rest of the planned entries.
	var failed_attempts := 0
	while _entries_remaining > 0:
		if _total_capped >= profile.max_npcs:
			break
		if _spawn_one_stop_entry(true):
			failed_attempts = 0
			_entries_remaining -= 1
			_stop_entries_actual += 1
			_emit_crowd_changed()
		else:
			failed_attempts += 1
			if failed_attempts >= 20:
				break
	_entries_remaining = 0
	_stop_active = false
	_log_stop()
	_emit_crowd_changed()


func _force_finish_exiting() -> void:
	var snapshot := _active.duplicate()
	for npc in snapshot:
		if npc.is_exiting():
			_stop_exits_actual += 1
			_deactivate_npc(npc)
	_exiting_count = 0


func _maybe_finish_stop() -> void:
	if not _stop_active:
		return
	if _station_boarding_pending or _entries_remaining > 0 or _exiting_count > 0 \
			or not _boarding_infos.is_empty() or not _boarding_candidates.is_empty():
		return
	_entry_timer.stop()
	_force_timer.stop()
	_stop_active = false
	_log_stop()
	_emit_crowd_changed()


func _log_no_change(level: int, is_real: bool) -> void:
	_stop_level = level
	_stop_is_real = is_real
	_stop_before = _total_capped
	_stop_exits_actual = 0
	_stop_entries_actual = 0
	_stop_logged = true
	if log_stops:
		var suffix := "" if is_real else " is_real_station=false"
		print("level=%d total %d→%d (exits 0, entries 0) types %s%s" % [
			level, _total_capped, _total_capped, str(_counts), suffix,
		])


func _log_stop() -> void:
	if _stop_logged:
		return
	_stop_logged = true
	if log_stops:
		print("level=%d total %d→%d (exits %d, entries %d) types %s" % [
			_stop_level, _stop_before, _total_capped,
			_stop_exits_actual, _stop_entries_actual, str(_counts),
		])


# ---------------------------------------------------------------------------
# Выживание
# ---------------------------------------------------------------------------

func _start_survival_timers() -> void:
	_survival_group_timer.start(profile.get_survival_group_interval(_survival_wave))
	_survival_wave_timer.start(profile.survival_wave_interval)


func _on_survival_group_timeout() -> void:
	if not _ride_active or profile.mode != CrowdProfile.Mode.SURVIVAL or _survival_paused:
		return
	_spawn_survival_group()
	if not _survival_paused:
		_survival_group_timer.start(profile.get_survival_group_interval(_survival_wave))


func _spawn_survival_group() -> void:
	var room := mini(_survival_target - _total_capped, profile.max_npcs - _total_capped)
	if room <= 0:
		return
	var group := mini(profile.get_survival_group_count(_rng), room)
	var before := _total_capped
	for index in group:
		for attempt in 3:
			if _spawn_survival_member():
				break
	_emit_crowd_changed()
	if log_stops:
		print("survival group=%d total %d→%d (target %d) types %s" % [
			group, before, _total_capped, _survival_target, str(_counts),
		])


func _spawn_survival_member() -> bool:
	var type_id := profile.pick_type(_rng, _level, _counts, _survival_wave)
	var type := profile.get_type(type_id)
	if type == null:
		type_id = &"crowd"
		type = profile.get_type(type_id)
	if type == null:
		return false
	return _spawn_interior_npc(type)


func _on_survival_wave_timeout() -> void:
	if not _ride_active or profile.mode != CrowdProfile.Mode.SURVIVAL:
		return
	var max_waves := profile.get_wave_count()
	if _survival_wave >= max_waves:
		return
	_survival_wave += 1
	_level = _survival_wave
	_survival_target = profile.get_wave_target(_survival_wave)
	_refresh_all_damage()
	survival_wave_changed.emit(_survival_wave)
	if log_stops:
		print("wave=%d total=%d target=%d" % [_survival_wave, _total_capped, _survival_target])
	if _survival_wave == 4:
		wave_flicker_requested.emit()

	_survival_paused = true
	_survival_group_timer.stop()
	_survival_pause_timer.start(profile.get_survival_pause(_rng))
	if _survival_wave < max_waves:
		_survival_wave_timer.start(profile.survival_wave_interval)


func _on_survival_pause_timeout() -> void:
	if not _ride_active or profile.mode != CrowdProfile.Mode.SURVIVAL:
		return
	_survival_paused = false
	_spawn_survival_group()
	_survival_group_timer.start(profile.get_survival_group_interval(_survival_wave))


# ---------------------------------------------------------------------------
# Создание NPC
# ---------------------------------------------------------------------------

func fill_for_rush_hour(minimum: int) -> void:
	if not _ride_active or not population_enabled or profile == null:
		return
	var missing := maxi(0, mini(minimum, profile.max_npcs) - _total_capped)
	for index in missing:
		if not _spawn_initial_npc():
			break


func _spawn_initial_npc() -> bool:
	var type_id := profile.pick_type(_rng, _level, _counts, 0)
	var type := profile.get_type(type_id)
	if type == null:
		return false
	return _spawn_interior_npc(type)


func _spawn_interior_npc(type: CrowdType, nearby := Vector3.INF) -> bool:
	if _npc_layer == null or profile == null or _total_capped >= profile.max_npcs:
		return false
	if not _find_interior_point(nearby):
		return false
	var point := _found_target
	var type_id := type.id
	if not profile.can_accept_type(type_id, _counts):
		type_id = &"crowd"
		type = profile.get_type(type_id)
		if type == null:
			return false
	var config: MetroCharacterConfig = _type_configs.get(type_id)
	if config == null:
		return false
	var npc := _take_free_npc()
	if npc == null:
		return false
	var data := _make_appearance(type, point)
	if data == null:
		_return_free_npc(npc)
		return false

	npc.npc_id = _next_npc_id
	_next_npc_id += 1
	npc.npc_type = type_id
	npc.base_damage = type.base_damage
	npc.level_spawned = _level
	npc.ride_passenger = true
	npc.stations_remaining = _rng.randi_range(1, 7)
	npc.ride_level = _level
	npc.counts_toward_cap = true
	npc.appearance_seed = _last_appearance_seed
	npc.appearance_key = data.unique_key()
	npc.crowd_trait = _pick_crowd_trait(type_id)
	npc.speed_mult = speed_mult
	npc.set_damage_context(_level, damage_mult(_level), external_damage_mult)
	npc.apply_visual(config, data)
	npc.activate(_train_wall_x)
	npc.begin_enter(point, point, 0.01)
	var car := _car_bounds(_found_car_index)
	npc.configure_ambient(
		_player,
		float(car.get("min_z", _car_min_z)),
		float(car.get("max_z", _car_max_z)),
		_seats_for_car(float(car.get("min_z", _car_min_z)), float(car.get("max_z", _car_max_z))),
		_seat_claims
	)

	_counts[type_id] = int(_counts.get(type_id, 0)) + 1
	_total_capped += 1
	_remember_appearance(npc.appearance_key)
	npc_spawned.emit(npc)
	_emit_crowd_changed()
	return true


func _take_free_npc() -> CrowdNPC:
	if _free.is_empty():
		return null
	var npc: CrowdNPC = _free.pop_back()
	_active.append(npc)
	return npc


func _return_free_npc(npc: CrowdNPC) -> void:
	var index := _active.find(npc)
	if index >= 0:
		_active.remove_at(index)
	npc.deactivate()
	if not _free.has(npc):
		_free.append(npc)


func _remove_rider(npc: CrowdNPC) -> void:
	if npc.hold_standing_place:
		var place = _standing_places.find_key(npc)
		if place != null:
			_standing_places.erase(place)
		npc.hold_standing_place = false
	if npc.counts_toward_cap:
		var type_id := npc.npc_type
		_counts[type_id] = maxi(int(_counts.get(type_id, 0)) - 1, 0)
		_total_capped = maxi(_total_capped - 1, 0)
	_active.erase(npc)
	npc_removed.emit(npc)


func _deactivate_npc(npc: CrowdNPC) -> void:
	if npc == null:
		return
	_remove_rider(npc)
	_recycle_passenger(npc)


func _recycle_passenger(npc: CrowdNPC) -> void:
	npc.deactivate()
	if _pool.has(npc):
		if npc.get_parent() != _npc_layer:
			npc.reparent(_npc_layer)
		if not _free.has(npc):
			_free.append(npc)
	else:
		if npc.get_parent() != _station_npc_layer:
			npc.reparent(_station_npc_layer)
		if not _station_pool.has(npc):
			_station_pool.append(npc)


func _deactivate_all() -> void:
	_reset_timers()
	while not _active.is_empty():
		_deactivate_npc(_active[_active.size() - 1])
	_exiting_count = 0
	_entries_remaining = 0


# ---------------------------------------------------------------------------
# Внешность, точки, расстояния
# ---------------------------------------------------------------------------

func _make_appearance(type: CrowdType, near_position: Vector3) -> MetroNpcData:
	var variants := type.get_appearance_counts()
	_generator.set_counts(variants.x, variants.y, variants.z)
	var data: MetroNpcData = null
	for attempt in profile.appearance_attempts:
		var appearance_seed := _rng.randi()
		_generator.set_seed(appearance_seed)
		data = _generator.generate_random(type.generator_model_id)
		if data == null:
			continue
		data.direction = 0
		data.animation = &"idle_front"
		var key := data.unique_key()
		if _appearance_history.has(key):
			continue
		if _has_near_duplicate(key, near_position):
			continue
		_last_appearance_seed = appearance_seed
		data.seed_value = appearance_seed
		return data
	_last_appearance_seed = int(_rng.randi())
	if data != null:
		data.seed_value = _last_appearance_seed
	return data


func _has_near_duplicate(key: String, near_position: Vector3) -> bool:
	var near_xz := Vector2(near_position.x, near_position.z)
	for npc in _active:
		if npc.appearance_key != key:
			continue
		var npc_xz := Vector2(npc.global_position.x, npc.global_position.z)
		if npc_xz.distance_to(near_xz) <= profile.duplicate_radius * sprite_pixel_size:
			return true
	return false


func _remember_appearance(key: String) -> void:
	_appearance_history.append(key)
	while _appearance_history.size() > profile.recent_appearance_limit:
		_appearance_history.pop_front()


func _pick_crowd_trait(type_id: StringName) -> String:
	if type_id != &"crowd" or profile.crowd_traits.is_empty():
		return ""
	return profile.crowd_traits[_rng.randi_range(0, profile.crowd_traits.size() - 1)]


func _find_interior_point(nearby := Vector3.INF) -> bool:
	if _cars.is_empty():
		return false
	for attempt in profile.spawn_attempts:
		var car: Dictionary = _car_at_position(nearby) if nearby.is_finite() else _pick_car()
		if car.is_empty():
			return false
		var car_index := int(car.get("index", 1))
		var low := float(car["min_z"]) + 0.4
		var high := float(car["max_z"]) - 0.4
		if nearby.is_finite():
			low = maxf(low, nearby.z - 7.0)
			high = minf(high, nearby.z + 7.0)
		var point := Vector3(_rng.randf_range(-0.4, 0.35), floor_y, _rng.randf_range(low, high))
		if nearby.is_finite() and absf(point.z - nearby.z) < 4.0:
			continue
		if _is_safe_point(point):
			_found_target = point
			_found_car_index = car_index
			return true
	return false


## Slices the bench anchors read by game.gd to the car the passenger spawns in.
## A stable `key` is the anchor's index in the full train list, so the shared
## claim dictionary can never confuse two cushions in different cars.
func _seats_for_car(car_min_z: float, car_max_z: float) -> Array[Dictionary]:
	var result: Array[Dictionary] = []
	for index in _train_seats.size():
		var seat: Dictionary = _train_seats[index]
		var sit: Vector3 = seat.get("sit", Vector3.ZERO)
		if sit.z < car_min_z or sit.z > car_max_z:
			continue
		var copy := seat.duplicate()
		copy["key"] = index
		result.append(copy)
	return result


func _is_safe_point(point: Vector3) -> bool:
	var point_xz := Vector2(point.x, point.z)
	if _player != null:
		var player_xz := Vector2(_player.global_position.x, _player.global_position.z)
		if point_xz.distance_to(player_xz) < profile.safe_radius * sprite_pixel_size:
			return false
	var clearance := profile.npc_clearance * sprite_pixel_size
	for npc in _active:
		var npc_xz := Vector2(npc.global_position.x, npc.global_position.z)
		if point_xz.distance_to(npc_xz) < clearance:
			return false
	return true


func _walk_speed() -> float:
	return profile.npc_walk_speed * sprite_pixel_size * speed_mult


func _update_car() -> void:
	if _train == null or _player == null:
		return
	var local_player := _train.to_local(_player.global_position)
	_car_index = clampi(int((train_half_length - local_player.z) / car_pitch) + 1, 1, 4)
	_cars.clear()
	_door_positions.clear()
	for index in range(1, 5):
		var local_center_z := train_half_length - (float(index) - 0.5) * car_pitch
		var center_world := _train.to_global(Vector3(0.0, floor_y, local_center_z)).z
		var min_z := center_world - car_pitch * 0.5 + 0.55
		var max_z := center_world + car_pitch * 0.5 - 0.55
		var doors: Array[Vector3] = []
		for door_local in _doors_local:
			var door_car := clampi(
				int((train_half_length - door_local.z) / car_pitch) + 1, 1, 4
			)
			if door_car != index:
				continue
			var world := _train.to_global(door_local)
			var door := Vector3(world.x, floor_y, world.z)
			doors.append(door)
			if absf(door_local.z) <= platform_door_limit and not _blocked_door_z.has(door_local.z):
				_door_positions.append(door)
		_cars.append({
			"index": index,
			"center_z": center_world,
			"min_z": min_z,
			"max_z": max_z,
			"doors": doors,
		})
	var current := _car_bounds(_car_index)
	if not current.is_empty():
		_car_center_z = float(current.get("center_z", _car_center_z))
		_car_min_z = float(current.get("min_z", _car_min_z))
		_car_max_z = float(current.get("max_z", _car_max_z))


func _car_at_position(world_position: Vector3) -> Dictionary:
	var nearest: Dictionary = {}
	var distance := INF
	for car in _cars:
		var gap := absf(float(car["center_z"]) - world_position.z)
		if gap < distance:
			distance = gap
			nearest = car
	return nearest


func _car_bounds(index: int) -> Dictionary:
	for car in _cars:
		if int(car.get("index", 0)) == index:
			return car
	return {}


## New passengers prefer the car the player is currently in, so the crowd the
## player actually sees grows with the level instead of spreading thin over
## four carriages. The rest still populate the other cars for continuity.
func _pick_car() -> Dictionary:
	if _cars.is_empty():
		return {}
	if _rng.randf() < 0.65:
		var current := _car_bounds(_car_index)
		if not current.is_empty():
			return current
	return _cars[_rng.randi_range(0, _cars.size() - 1)]


# ---------------------------------------------------------------------------
# Урон, счётчики, API
# ---------------------------------------------------------------------------

## Один метод масштабирования; формула — в CrowdProfile.damage_mult().
func damage_mult(level: int) -> float:
	if profile == null:
		return 1.0
	var wave := _survival_wave if profile.mode == CrowdProfile.Mode.SURVIVAL else 0
	return profile.damage_mult(level, wave)


func _refresh_all_damage() -> void:
	if profile == null:
		return
	var multiplier := damage_mult(_level)
	for npc in _active:
		npc.refresh_damage(multiplier, external_damage_mult)


func set_external_damage_mult(value: float) -> void:
	external_damage_mult = maxf(value, 0.0)
	_refresh_all_damage()


func set_speed_mult(value: float) -> void:
	speed_mult = maxf(value, 0.01)
	for npc in _active:
		npc.speed_mult = speed_mult


func claim_secret_npc() -> CrowdNPC:
	if _secret_free.is_empty():
		return null
	var npc: CrowdNPC = _secret_free.pop_back()
	npc.counts_toward_cap = false
	npc.activate()
	# Cameos have scripted poses and don't push or attract ordinary passengers.
	npc.set_process(false)
	npc.collision_layer = 0
	npc.collision_mask = 0
	return npc


func reserve_secret_seat(npc: CrowdNPC) -> Dictionary:
	var available: Array[int] = []
	for index in _train_seats.size():
		var feet: Vector3 = _train_seats[index]["sit"]
		if feet.x < 0.0 and absf(feet.z - _player.global_position.z) > 4.0 \
				and not _seat_claims.has(index) and _is_safe_point(feet):
			available.append(index)
	if available.is_empty():
		return {}
	var index := available[_rng.randi_range(0, available.size() - 1)]
	_seat_claims[index] = npc.get_instance_id()
	_secret_seat_keys[npc] = index
	return _train_seats[index]


func is_secret_spot_clear(point: Vector3) -> bool:
	return _is_safe_point(point)


func release_secret_npc(npc: CrowdNPC) -> void:
	if _secret_free.has(npc):
		return
	if _secret_seat_keys.has(npc):
		var index: int = _secret_seat_keys[npc]
		if _seat_claims.get(index) == npc.get_instance_id():
			_seat_claims.erase(index)
		_secret_seat_keys.erase(npc)
	for child in npc.get_children():
		if child is SpeechBubble:
			child.dismiss()
	npc.deactivate()
	npc.sprite.sprite_frames = null
	if npc.get_parent() != _npc_layer:
		npc.reparent(_npc_layer, false)
	_secret_free.append(npc)


func get_seed() -> int:
	return _active_seed


func get_total() -> int:
	return _total_capped


func get_train_capacity() -> int:
	if profile == null:
		return 0
	return station_train_capacity if uses_platform_queues() else profile.max_npcs


func get_counts() -> Dictionary:
	return _counts


func get_level() -> int:
	return _level


func get_phase_name() -> String:
	match _phase:
		Phase.STOP:
			return "СТОЯНКА"
		Phase.TRAVEL:
			return "ПЕРЕГОН"
	return "—"


func get_mode() -> CrowdProfile.Mode:
	return profile.mode if profile != null else CrowdProfile.Mode.NORMAL


func get_wave() -> int:
	return _survival_wave if get_mode() == CrowdProfile.Mode.SURVIVAL else 0


func get_pool_size() -> int:
	return _pool.size()


func get_active_count() -> int:
	return _active.size()


func get_station_population() -> int:
	return _station_active.size()


## Passengers still walking from the platform through a door.
func get_boarding_pending() -> int:
	var count := 0
	for npc in _active:
		if npc == null or not npc.visible:
			continue
		# Both the platform BOARD walk and the ordinary ENTER walk from a door
		# must finish before the train is allowed to leave. Otherwise a sprite
		# is still outside when the station is swapped for the tunnel.
		if npc.is_boarding() or npc.is_entering() or npc.is_exiting():
			count += 1
	# Passengers still walking across the platform are not train passengers
	# yet, so they are not in _active, but the doors must wait for them too.
	for npc in _station_active:
		# A frozen crowd is not walking anywhere: a boarder left inside a
		# station that is already sliding away must not hold the doors.
		if npc != null and npc.visible and npc.is_boarding():
			count += 1
	return count


## True once the first platform wave has crossed the threshold and every one
## of those passengers has found a seat. Keeps the first departure from cutting
## off the boarding/sitting shot.
func is_initial_wave_ready() -> bool:
	for npc in _initial_wave_npcs:
		if npc == null or not npc.visible:
			continue
		if npc.is_boarding() or not npc.is_seated():
			return false
	return true


func is_stop_active() -> bool:
	return _stop_active


func get_external_damage_mult() -> float:
	return external_damage_mult


func get_speed_mult() -> float:
	return speed_mult


func get_car_index() -> int:
	return _car_index


## How many passengers this level aims for. Normal rides grow station by
## station; survival rides follow their wave targets.
func get_target_total() -> int:
	if profile == null:
		return 0
	if profile.mode == CrowdProfile.Mode.SURVIVAL:
		return _survival_target
	if uses_platform_queues():
		var staying := _stop_before - _stop_exits_actual - _exiting_count
		return mini(get_train_capacity(), staying + _station_boarding_target)
	return profile.get_level_target(_level)


## Compact behaviour census for the F3 overlay.
## True when no passenger has claimed the bench cushion at this world spot.
## game.gd uses it so the player cannot sit inside an NPC.
func find_seat_recipient(position: Vector3, reach: float, ready_only := false) -> CrowdNPC:
	var nearest: CrowdNPC
	for npc in _active:
		if npc.npc_type != &"babushka" or not npc.ride_passenger or npc.is_seated():
			continue
		if ready_only and not npc.can_chat():
			continue
		var distance := _flat_distance(position, npc.global_position)
		if distance < reach:
			reach = distance
			nearest = npc
	return nearest


func seat_request_passenger(world_position: Vector3) -> CrowdNPC:
	var car := _car_at_position(world_position)
	if car.is_empty():
		return null
	var candidates: Array[CrowdNPC] = []
	for npc in _active:
		var z := npc.global_position.z
		if npc.npc_type == &"babushka" and npc.ride_passenger and npc.can_chat() \
				and z >= car["min_z"] and z <= car["max_z"] \
				and _flat_distance(world_position, npc.global_position) <= 8.0:
			candidates.append(npc)
	if not candidates.is_empty():
		return candidates[_rng.randi_range(0, candidates.size() - 1)]
	if not _ride_active or not population_enabled or profile == null \
			or not profile.can_accept_type(&"babushka", _counts):
		return null
	var type := profile.get_type(&"babushka")
	if type != null and _spawn_interior_npc(type, world_position):
		return _active.back()
	return null


func offer_train_seat(seat: Dictionary, requested: CrowdNPC = null) -> CrowdNPC:
	if seat.is_empty() or not is_seat_available(seat["sit"]):
		return null
	var index := _train_seats.find(seat)
	if index < 0:
		return null
	var recipient := requested if is_instance_valid(requested) else find_seat_recipient(seat["stand"], 3.5, true)
	if recipient == null or _flat_distance(seat["stand"], recipient.global_position) > 3.5:
		return null
	var offered := seat.duplicate()
	offered["key"] = index
	return recipient if recipient.take_offered_seat(offered) else null


func is_seat_available(sit: Vector3) -> bool:
	for key in _seat_claims:
		var index := int(key)
		if index < 0 or index >= _train_seats.size():
			continue
		var claimed: Vector3 = _train_seats[index].get("sit", Vector3.ZERO)
		if Vector2(claimed.x - sit.x, claimed.z - sit.z).length() < 0.2:
			return false
	for key in _station_seat_claims:
		var index := int(key)
		if index < 0 or index >= _station_seats.size():
			continue
		var claimed: Vector3 = _station_seats[index].get("sit", Vector3.ZERO)
		if Vector2(claimed.x - sit.x, claimed.z - sit.z).length() < 0.2:
			return false
	return true


func get_activity_summary() -> String:
	var counts := {}
	for npc in _active:
		if not npc.visible:
			continue
		var activity := npc.get_activity()
		if activity.is_empty():
			continue
		counts[activity] = int(counts.get(activity, 0)) + 1
	if counts.is_empty():
		return "нет активных пассажиров"
	var parts := PackedStringArray()
	for activity in counts:
		parts.append("%s %d" % [activity, counts[activity]])
	return ", ".join(parts)


func _emit_crowd_changed() -> void:
	crowd_changed.emit(_total_capped, _counts.duplicate())


func _reset_timers() -> void:
	if _entry_timer != null:
		_entry_timer.stop()
	if _force_timer != null:
		_force_timer.stop()
	if _survival_group_timer != null:
		_survival_group_timer.stop()
	if _survival_wave_timer != null:
		_survival_wave_timer.stop()
	if _survival_pause_timer != null:
		_survival_pause_timer.stop()
	_survival_paused = false
