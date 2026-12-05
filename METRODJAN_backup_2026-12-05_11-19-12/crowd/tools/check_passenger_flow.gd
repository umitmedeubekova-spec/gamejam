extends SceneTree
## godot --headless --fixed-fps 60 --path . --script crowd/tools/check_passenger_flow.gd

var _failed := false
var _door_approaches: Dictionary[int, Vector3] = {}
var _board_crossings := 0
var _exit_crossings := 0
var _invalid_crossings := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	_failed = _failed or not ok
	print("OK " if ok else "FAIL ", message)


func _watch_door_crossings(game: Node3D, spawner: CrowdSpawner) -> void:
	var previous := _door_approaches
	_door_approaches = {}
	if spawner._doors_local.is_empty():
		return
	var wall_x := spawner._doors_local[0].x
	var doors_open: bool = game._door_open["left"] and not game._anim_player.is_playing()
	for npc in spawner._station_active + spawner._active:
		var id := npc.get_instance_id()
		if not npc.is_boarding() and not npc.is_exiting() and not previous.has(id):
			continue
		var feet := spawner._train.to_local(npc.global_position)
		if npc.is_boarding() or npc.is_exiting():
			_door_approaches[id] = feet
		var before: Vector3 = previous.get(id, feet)
		if (before.x < wall_x) == (feet.x < wall_x):
			continue
		var z := lerpf(before.z, feet.z, (wall_x - before.x) / (feet.x - before.x))
		var distance := INF
		for door in spawner._doors_local:
			distance = minf(distance, absf(door.z - z))
		# The opening is 1.24 m wide and the passenger capsule radius is 0.26 m.
		if not doors_open or distance > 0.62 - 0.26:
			_invalid_crossings += 1
		if feet.x > before.x:
			_board_crossings += 1
		else:
			_exit_crossings += 1


func _run() -> void:
	var game: Node3D = load("res://game.tscn").instantiate()
	var spawner := game.get_node("CrowdSpawner") as CrowdSpawner
	spawner.rng_seed = 1751
	root.add_child(game)
	var ride: CrowdRideController = game.ride
	ride.travel_seconds = 8.0
	var opening_population := spawner.station_platform_npcs + spawner.station_bench_npcs \
		+ spawner.station_escalator_npcs + spawner.station_stair_npcs + spawner.station_extra_npcs
	_check(spawner.get_station_population() == opening_population, "all platform passengers are placed at startup")
	var opening_target := ceili(float(opening_population) * spawner.station_boarding_share)
	var reserved_doors: Dictionary = {}
	var seated: CrowdNPC
	for tick in 780:
		await process_frame
		_watch_door_crossings(game, spawner)
		for info: Dictionary in spawner._boarding_infos.values():
			reserved_doors[info["lane"]] = true
		for npc in spawner._active:
			if npc.is_seated():
				seated = npc
				break
	_check(spawner.get_total() >= 18 and reserved_doors.size() >= 4,
		"passengers board from the platform using several doors")
	_check(seated != null, "a boarded passenger takes a seat")
	if seated != null:
		var material := seated.sprite.material_override as ShaderMaterial
		var row: float = material.get_shader_parameter("seat_hip_row")
		var shift: float = material.get_shader_parameter("seat_hip_shift")
		var actual := seated.sprite.global_position.y + (32.0 - row + shift) * seated.sprite.pixel_size
		_check(absf(actual - seated._seat_contact.y) < 0.015, "the seated sprite meets the cushion")
		seated.stations_remaining = 1

	# The opening wave owns the doors for the boarding window; when it closes
	# the leftovers give up, so most of the target still makes it in.
	for tick in 1010:
		await process_frame
		_watch_door_crossings(game, spawner)
	_check(spawner.get_total() >= int(float(opening_target) * 0.6),
		"the opening boarding wave mostly enters before its window closes")

	# A short boarding window at the destination makes the ordering fast to
	# verify: the queue crosses first, then the riders alight.
	ride.station_boarding_window = 6.0
	ride.advance_to_next_station()
	var changed_layers := false
	var arrived := false
	var destination_population := 0
	var exits_opened_with_queue := false
	var exits_finished := 0
	for tick in 1600:
		await process_frame
		_watch_door_crossings(game, spawner)
		if not arrived and ride._level == 1 and ride.get_state_name() == "СТОЯНКА":
			arrived = true
			destination_population = spawner.get_station_population()
		if seated != null and seated.left_train and seated.get_parent() == game.station_crowd_layer:
			changed_layers = true
		if spawner._stop_exits_actual > exits_finished:
			exits_finished = spawner._stop_exits_actual
			exits_opened_with_queue = exits_opened_with_queue \
				or not spawner._boarding_infos.is_empty()
	_check(ride._level == 1, "the train reaches the next real station")
	_check(changed_layers, "the same passenger stands, walks through a door and continues on the platform")
	_check(spawner._stop_entries_actual > 40, "the destination boarding wave crosses the doors")
	_check(spawner._stop_exits_actual > 0, "riders alight at the destination")
	_check(not exits_opened_with_queue,
		"alighting starts only after every boarding passenger has entered")
	_check(not game._platform_seats(game._current_hall()).is_empty(),
		"the destination's bench surfaces are available")
	_check(spawner.get_total() == spawner._active.size() and spawner.get_total() <= spawner.get_train_capacity(),
		"the train count matches its active passengers")
	_check(_board_crossings > 0 and _exit_crossings > 0, "observed crossings in both directions")
	_check(_invalid_crossings == 0,
		"passengers cross the train wall only through a fully open door (%d invalid crossings)" % _invalid_crossings)
	game.queue_free()
	await process_frame
	quit(1 if _failed else 0)
