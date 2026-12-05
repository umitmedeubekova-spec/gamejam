extends SceneTree
## Headless check for the autonomous metro timetable.
##
##   godot --headless --fixed-fps 60 --path . --script tools/check_timetable.gd -- platform
##   godot --headless --fixed-fps 60 --path . --script tools/check_timetable.gd -- inside
##
## `platform` keeps the student on the platform for the whole run: the train
## begins closing its doors after a 30 s stop and leaves along -Z. The next
## service approaches from +Z and stops 60 s after that departure sequence starts.
##
## `inside` puts the student in the carriage right after the opening arrival:
## the departure sequence starts after 30 s and the next stop is 60 s later.
## Also checks frame-to-frame alignment and that the doors close before movement.
##

const DWELL := 30.0
const HEADWAY := 60.0
## Fixed 60 fps through `--fixed-fps`, so a frame is exactly this long.
const FRAME := 1.0 / 60.0
const TOLERANCE := 0.35
const OBSERVE := 200.0

var _mode := "platform"
var _game: Node3D
var _ride: Node
var _train: Node3D
var _player: Node3D

var _frames := 0
var _time := 0.0
var _last_state := ""
var _stop_time := -1.0
var _arrival_times: Array[float] = []
var _depart_times: Array[float] = []
var _depart_inside: Array[bool] = []
## Where the empty train ended up after pulling out, and where the next service
## was placed before it ran in; both prove the train never reverses.
var _away_z := 0.0
var _return_from_z := 0.0
var _boarded := false
var _moving_hall: Node3D
var _previous_offset := 0.0
var _max_motion_step := 0.0
var _motion_frames := 0
var _doors_closed_in_motion := true
var _sections_aligned := true
var _passenger_stayed_on_floor := true
var _hidden_between_services := false
var _approached_before_arrival := false
var _waited_for_doors := false
var _first_doors_opened := false
var _boarded_through_closed_doors := false
var _failures: Array[String] = []


func _init() -> void:
	var args := OS.get_cmdline_user_args()
	if not args.is_empty():
		_mode = args[0]
	SaveGame.from_pavilion = true
	SaveGame.resume_requested = false
	_run.call_deferred()


func _check(ok: bool, label: String, detail: String = "") -> void:
	if ok:
		print("  OK    ", label)
	else:
		_failures.append(label)
		print("  FAIL  ", label, "   ", detail)


func _run() -> void:
	print("== metro timetable: %s ==" % _mode)
	_game = load("res://game.tscn").instantiate()
	root.add_child(_game)
	_ride = _game.get_node_or_null("CrowdRide")
	_train = _game.get_node_or_null("Train")
	_player = _game.get_node_or_null("Student")
	if _ride == null or _train == null or _player == null:
		print("  FAIL  the scene is missing CrowdRide/Train/Student")
		quit(1)
		return

	var watchdog := Timer.new()
	watchdog.wait_time = 300.0
	watchdog.one_shot = true
	watchdog.autostart = true
	watchdog.timeout.connect(func() -> void:
		push_error("timetable check timed out")
		quit(1))
	root.add_child(watchdog)

	while _time < OBSERVE and _depart_times.size() < 2:
		await process_frame
		_frames += 1
		_time = float(_frames) * FRAME
		_tick()

	_report()
	quit(0 if _failures.is_empty() else 1)


func _tick() -> void:
	var state: String = _ride.get_state_name()
	var train_z: float = _train.position.z

	if not _ride.is_survival() and not _first_doors_opened:
		var crowd: CrowdSpawner = _game.crowd_spawner
		_first_doors_opened = crowd._doors_open
		if not _first_doors_opened:
			_boarded_through_closed_doors = _boarded_through_closed_doors or crowd.get_total() > 0
		if _game._arrival_in_progress and _frames % 15 == 0:
			for npc in crowd._station_active:
				if npc.current_activity == "идёт к дверям" and npc._board_speed <= 1.32:
					_approached_before_arrival = true
				if npc.current_activity == "ждёт у дверей":
					_waited_for_doors = true

	if _mode == "inside" and not _boarded and _stop_time >= 0.0:
		_boarded = true
		_player.global_position = Vector3(0.0, 1.16, 20.0)

	# The train has come to rest for the first time: the timetable's zero.
	if _stop_time < 0.0 and absf(train_z) < 0.001 and _frames > 30:
		_stop_time = _time

	# The empty train must be parked down the forward (-Z) tunnel a few seconds
	# after it pulls out, and the next service must be placed on the +Z arrival
	# mark, not slid back in from the direction it left.
	if _mode == "platform" and not _depart_times.is_empty():
		if _away_z == 0.0 and state == "ПОЕЗД УШЁЛ" \
				and _time > _depart_times[0] + 8.0:
			_away_z = train_z
		if _return_from_z == 0.0 and state == "ЖДЁМ ПОСАДКИ":
			_return_from_z = train_z

	if _mode == "inside":
		_check_ride_frame(state)
	elif state == "ПОЕЗД УШЁЛ" and train_z < -100.0 and not _train.visible:
		_hidden_between_services = true

	if state != _last_state:
		if state == "СТОЯНКА":
			_arrival_times.append(_time)
		elif _last_state == "СТОЯНКА":
			_depart_times.append(_time)
			_depart_inside.append(_ride._is_player_inside_train())
		_last_state = state


func _check_ride_frame(state: String) -> void:
	if state == "ПЕРЕГОН":
		var hall: Node3D = _game._incoming_hall()
		var track: Node3D = _game._tunnel
		if hall != _moving_hall:
			_moving_hall = hall
			_previous_offset = hall.position.z
		_motion_frames += 1
		_max_motion_step = maxf(_max_motion_step, absf(hall.position.z - _previous_offset))
		_previous_offset = hall.position.z
		var sections := track.get_children()
		_sections_aligned = _sections_aligned and sections.size() == 3 \
			and absf(track.position.z - _game._link_distance - hall.position.z) < 0.001
		_doors_closed_in_motion = _doors_closed_in_motion and not _game._door_open["left"] \
			and not _game._anim_player.is_playing()
		_passenger_stayed_on_floor = _passenger_stayed_on_floor \
			and absf(_player.global_position.z - 20.0) < 0.15 \
			and _player.global_position.y > 1.0
	elif state == "СТОЯНКА" and _last_state == "ПЕРЕГОН":
		_sections_aligned = _sections_aligned and _moving_hall == _game._current_hall() \
			and is_zero_approx(_moving_hall.position.z) and is_zero_approx(_game._tunnel.position.z)
		_max_motion_step = maxf(_max_motion_step, absf(_previous_offset))


func _report() -> void:
	_check(_stop_time >= 0.0, "the opening train comes to rest")
	if not _ride.is_survival():
		_check(_approached_before_arrival and _waited_for_doors,
			"passengers walk to the queues and wait for the doors before the train arrives")
		_check(not _boarded_through_closed_doors, "nobody boards through closed doors")
	_check(_arrival_times.size() >= 2,
		"the metro keeps serving the platform after the first stop",
		"arrivals=%s" % str(_arrival_times))
	_check(_depart_times.size() >= 2,
		"the metro leaves without the player boarding",
		"departures=%s" % str(_depart_times))
	if _depart_times.is_empty():
		return

	if _mode == "platform":
		_check(not _depart_inside[0],
			"first departure happens while the student is on the platform")
	else:
		_check(_depart_inside[0],
			"first departure happens while the student is in the carriage")

	_check(absf((_depart_times[0] - _stop_time) - DWELL) <= TOLERANCE,
		"first departure is %.0f s after the train comes to rest" % DWELL,
		"was %.2f s" % (_depart_times[0] - _stop_time))

	if _mode == "inside":
		_check(_motion_frames > 100 and _max_motion_step < 0.3,
			"the same incoming hall advances frame by frame, including final docking",
			"max step = %.4f m" % _max_motion_step)
		_check(_sections_aligned, "tunnel and station use the same continuous offset")
		_check(_doors_closed_in_motion, "doors finish closing before the train moves")
		_check(_passenger_stayed_on_floor, "the student stays on the carriage floor")
	else:
		_check(_hidden_between_services, "the departed train is hidden before reuse")
		_check(_away_z < -100.0,
			"the empty train pulls out forwards along the line (-Z), not back",
			"z=%.1f" % _away_z)
		_check(_return_from_z > 100.0,
			"the next service runs in from the +Z arrival tunnel",
			"z=%.1f" % _return_from_z)

	if _arrival_times.size() >= 2:
		_check(absf((_arrival_times[1] - _depart_times[0]) - HEADWAY) <= TOLERANCE,
			"next arrival is %.0f s after that departure" % HEADWAY,
			"was %.2f s" % (_arrival_times[1] - _depart_times[0]))

	if _depart_times.size() >= 2:
		_check(absf((_depart_times[1] - _arrival_times[1]) - DWELL) <= TOLERANCE,
			"second stop also leaves %.0f s after arriving" % DWELL,
			"was %.2f s" % (_depart_times[1] - _arrival_times[1]))

	if _arrival_times.size() >= 3:
		_check(absf((_arrival_times[2] - _depart_times[1]) - HEADWAY) <= TOLERANCE,
			"the second return is %.0f s after its departure" % HEADWAY,
			"was %.2f s" % (_arrival_times[2] - _depart_times[1]))

	print("  times: rest=%.2f arrivals=%s departures=%s" % [
		_stop_time, str(_arrival_times), str(_depart_times)])
