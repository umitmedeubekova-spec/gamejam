extends SceneTree
## godot --headless --fixed-fps 60 --time-scale 3 --path . --script crowd/tools/check_station_crowd.gd

const MAX_WAIT_FRAMES := 1800
const WALK_MARGIN := 0.08
const ROUTE_DISTANCE := 8.0

var _game: Node3D
var _ride: CrowdRideController
var _spawner: CrowdSpawner
var _failed := false


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	_failed = _failed or not ok
	print("OK " if ok else "FAIL ", message)


func _doors_are_open() -> bool:
	return _ride._state == CrowdRideController.RideState.STOP and _spawner._doors_open


func _wait_for_open_doors() -> bool:
	for frame in MAX_WAIT_FRAMES:
		if _doors_are_open():
			return true
		await process_frame
	return false


func _start_platform_walk() -> CrowdNPC:
	for npc in _spawner._station_active:
		if npc.visible and not npc.is_boarding() and not npc.is_seated() and not npc.is_on_route():
			var end := npc.position + Vector3.BACK * (ROUTE_DISTANCE if npc.position.z < 0.0 else -ROUTE_DISTANCE)
			npc.start_route([npc.position, end], 0.85)
			return npc
	return null


func _train_has_no_outside_riders() -> bool:
	for npc in _spawner._active:
		if npc.visible:
			var foot := _game.train.to_local(npc.global_position) as Vector3
			if npc.get_parent() != _game.carriage_crowd or absf(foot.x) >= _game.TRAIN_HALF_WIDTH:
				return false
	return true


func _walk_stays_on_hall(npc: CrowdNPC, hall: Node3D, min_z: float, max_z: float) -> bool:
	var z := npc.global_position.z - hall.global_position.z
	return npc.visible and not npc.ride_passenger and npc.get_parent() == _game.station_crowd_layer \
		and z >= min_z - WALK_MARGIN and z <= max_z + WALK_MARGIN


func _check_departure(level: int, stay_on_platform: bool) -> bool:
	var hall: Node3D = _game._current_hall()
	var walker := _start_platform_walk()
	if walker == null:
		return false
	var start := walker.global_position.z - hall.global_position.z
	var end := start + (ROUTE_DISTANCE if walker.position.z < 0.0 else -ROUTE_DISTANCE)
	var low := minf(start, end)
	var high := maxf(start, end)
	var floor := _spawner._active_station_floor
	_game.student.global_position = Vector3(-3.0, floor, 0.0) if stay_on_platform \
		else Vector3(0.0, _spawner.floor_y, 20.0)
	_ride.advance_to_next_station()
	var stayed := true
	var watched_motion := false
	for frame in MAX_WAIT_FRAMES:
		await process_frame
		if stay_on_platform and _ride._state == CrowdRideController.RideState.TRAIN_AWAY:
			stayed = stayed and _walk_stays_on_hall(walker, hall, low, high)
			stayed = stayed and _train_has_no_outside_riders()
			if _game.train.position.z < -45.0:
				_ride.advance_to_next_station()
				return stayed
		elif not stay_on_platform:
			if _ride._state == CrowdRideController.RideState.TRAVEL:
				watched_motion = watched_motion or hall.position.z > 1.0
				stayed = stayed and _walk_stays_on_hall(walker, hall, low, high)
				stayed = stayed and _train_has_no_outside_riders()
				stayed = stayed and _spawner._retiring_station_npcs.has(walker)
			elif _ride._state == CrowdRideController.RideState.STOP and _ride._level != level:
				return stayed and watched_motion and not walker.visible
	return false


func _check_door_push() -> void:
	var door := _spawner._door_positions[0]
	var rider := _spawner.npc_scene.instantiate() as CrowdNPC
	var walker := _spawner.npc_scene.instantiate() as CrowdNPC
	_game.carriage_crowd.add_child(rider)
	_game.station_crowd_layer.add_child(walker)
	rider.ride_passenger = true
	rider.activate(door.x)
	walker.activate(door.x)
	rider.set_process(false)
	walker.set_process(false)
	rider.global_position = door + Vector3.RIGHT * 0.38
	walker.global_position = door - Vector3.RIGHT * 0.38
	for tick in 60:
		rider._receive_push(Vector3.LEFT)
		walker._receive_push(Vector3.RIGHT)
		await physics_frame
	var inside := rider.global_position.x - door.x
	var outside := door.x - walker.global_position.x
	_check(inside >= 0.259 and inside < 0.38 and outside >= 0.259 and outside < 0.38,
		"nudges near an open doorway leave both passengers on their own side (%.3f, %.3f)" % [inside, outside])
	rider.queue_free()
	walker.queue_free()


func _run() -> void:
	SaveGame.from_pavilion = false
	SaveGame.resume_requested = false
	_game = load("res://game.tscn").instantiate()
	_ride = _game.get_node("CrowdRide") as CrowdRideController
	_ride.travel_seconds = 8.0
	_spawner = _game.get_node("CrowdSpawner") as CrowdSpawner
	_spawner.rng_seed = 1751
	_spawner.log_stops = false
	root.add_child(_game)
	_game.student.set_physics_process(false)
	for level in _ride.route.size():
		var station_name := _ride.route.get_station(level).display_name
		if not await _wait_for_open_doors() or _ride._level != level:
			_check(false, "%s opened for the departure test" % station_name)
			break
		if level == 0:
			await _check_door_push()
		_check(await _check_departure(level, true),
			"%s keeps its walking NPCs when the player watches from the platform" % station_name)
		if not await _wait_for_open_doors() or _ride._level != level:
			_check(false, "%s received the next train" % station_name)
			break
		_check(await _check_departure(level, false),
			"%s keeps its walking NPCs when the player rides to the next station" % station_name)
	_game.queue_free()
	await process_frame
	quit(1 if _failed else 0)
