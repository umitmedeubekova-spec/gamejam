class_name CrowdRideController
extends Node
## Расписание станций и фазы посадки. Игровая сцена сообщает, когда
## двери закрылись и когда состав физически остановился у платформы.

signal phase_changed(phase_name: String, level: int, is_real_station: bool)
signal departure_started
signal travel_started(level: int, duration: float)
signal travel_fast_forward_requested
signal train_departed(level: int)
signal train_returned(level: int)

enum RideState { WAITING, STOP, DEPARTING, TRAVEL, TRAIN_AWAY, TRAIN_BACK, END }

@export_group("Ссылки")
@export var spawner_path: NodePath = ^"../CrowdSpawner"
@export var normal_profile: CrowdProfile
@export var survival_profile: CrowdProfile
@export var route: RouteData
@export_group("UI")
@export var info_label_path: NodePath = ^"../CrowdHUD/CrowdInfo"
@export var hint_label_path: NodePath = ^"../CrowdHUD/CrowdHint"
@export var start_in_survival: bool = false
@export var debug_controls: bool = true
@export_group("Посадка")
## Seconds between the train stopping and the first passenger stepping in. The
## doors take a little over a second to slide open, and game.gd starts them half
## a second after the arrival; this beat keeps the queue from walking through
## half-open leaves.
@export var boarding_door_delay: float = 1.9
## The boarding wave owns the open doors for this long after the stop begins.
## When the window closes, everyone still queued gives up and walks away, and
## the rest of the dwell belongs to the passengers who want to get off.
@export var station_boarding_window: float = 18.0
@export_group("Расписание")
## The train stands at a station for exactly this long after coming to rest,
## then leaves - even when the player stayed on the platform. The clock starts
## with the arrival itself and cannot be stretched by the doors or the queue.
@export var station_dwell_seconds: float = 30.0
## Time from the departure until the next train is at this same platform with
## its doors opening. The platform does not jump to another station meanwhile,
## so the returning train serves the same stop. The train the player rides
## reaches the next station on the same one-minute beat (`travel_seconds`).
@export var platform_return_seconds: float = 60.0
## A normal leg between two stations is exactly one minute. Survival keeps its
## own wave pacing from the profile.
@export var travel_seconds: float = 60.0

var _spawner: CrowdSpawner
var _info_label: Label
var _hint_label: Label

var _state: RideState = RideState.WAITING
var _level: int = 0
var _survival: bool = false
var _false_stop_active: bool = false
var _first_stop := true

var _stop_timer: Timer
var _return_timer: Timer
var _boarding_window_timer: Timer
var _interval_rng := RandomNumberGenerator.new()
var _service_started := false
## Seconds that passed between the train coming to rest and game.gd starting the
## service. The first stop subtracts this from its dwell so the departure lands
## exactly `station_dwell_seconds` after the arrival, not after the doors.
var _service_start_offset := 0.0
var _train_arrival_seconds := 9.0


func _ready() -> void:
	_spawner = get_node_or_null(spawner_path) as CrowdSpawner
	_info_label = get_node_or_null(info_label_path) as Label
	_hint_label = get_node_or_null(hint_label_path) as Label
	_interval_rng.randomize()
	_create_timers()
	if _spawner == null or normal_profile == null or survival_profile == null or route == null:
		push_error("CrowdRideController: не назначены spawner/профили/route")
		_state = RideState.END
		return
	_spawner.survival_wave_changed.connect(_on_wave_changed)
	_spawner.wave_flicker_requested.connect(_on_wave_flicker)
	_spawner.crowd_changed.connect(func(_total: int, _by_type: Dictionary) -> void:
		if _service_started:
			_update_hud())
	_survival = start_in_survival or OS.get_cmdline_user_args().has("--survival")
	_set_hint()
	# Не стартуем в _ready: в сценарии из меню game.gd ещё не успел
	# перенести студента на платформу. Ждём первый _process.
	_update_waiting_hud()


func _create_timers() -> void:
	_stop_timer = Timer.new()
	_stop_timer.one_shot = true
	_stop_timer.timeout.connect(_on_stop_timeout)
	add_child(_stop_timer)

	_return_timer = Timer.new()
	_return_timer.one_shot = true
	_return_timer.timeout.connect(_on_return_timeout)
	add_child(_return_timer)

	_boarding_window_timer = Timer.new()
	_boarding_window_timer.one_shot = true
	_boarding_window_timer.timeout.connect(_on_boarding_window_timeout)
	add_child(_boarding_window_timer)


## The timetable runs on its own: game.gd calls this once the opening train has
## come to rest, whether or not the player ever gets in. From here every stop
## lasts station_dwell_seconds, the train then leaves with or without the
## player, and the next one is at a platform one minute later - the metro never
## waits for the player. `already_stopped` is the part of the first stop that
## elapsed before this call (the opening doors beat), so the first departure
## keeps the same 30-second promise as every later stop.
func begin_service(already_stopped: float, level: int, approach_seconds: float) -> void:
	if _service_started:
		return
	_service_started = true
	_train_arrival_seconds = approach_seconds
	_service_start_offset = maxf(already_stopped, 0.0)
	_level = clampi(level, 0, route.size() - 1)
	_start_ride()


func _is_player_inside_train() -> bool:
	return get_parent().is_player_inside_train()


func _current_profile() -> CrowdProfile:
	return survival_profile if _survival else normal_profile


func _start_ride() -> void:
	_state = RideState.STOP
	_false_stop_active = false
	_first_stop = true
	_spawner.begin_ride(_current_profile())
	_begin_stop(true)


func _restart_crowd(survival: bool) -> void:
	_survival = survival
	_service_started = true
	_stop_timer.stop()
	_return_timer.stop()
	_spawner.end_ride()
	_start_ride()


func _begin_stop(is_real_station: bool) -> void:
	_state = RideState.STOP
	# The stop clock starts with the train coming to rest, before any of the
	# presentation beats (doors, the queue, the boarding delay). The timetable
	# is the authority: `station_dwell_seconds` later the train leaves, exactly
	# as promised, whatever the player or the queue is doing.
	var dwell := maxf(station_dwell_seconds - _service_start_offset, 0.1)
	_service_start_offset = 0.0
	_stop_timer.start(dwell)
	# The boarding window always leaves at least a few seconds of the dwell
	# for the passengers who want to get off.
	_boarding_window_timer.stop()
	if not _survival and _spawner.uses_platform_queues():
		_boarding_window_timer.start(minf(station_boarding_window, maxf(dwell - 6.0, 4.0)))
	var real := is_real_station and not _survival and not _false_stop_active
	phase_changed.emit("СТОЯНКА", _level, real)
	if real and not _first_stop and not _spawner.uses_platform_queues():
		var stop_level := _level
		# The hall has arrived, its doors are opening: only now may people
		# start crossing the threshold. Exits and entries both live in the
		# spawner stop, so the boarding wave waits for this beat - the stop
		# countdown above already runs and is not stretched by it.
		await get_tree().create_timer(boarding_door_delay).timeout
		if _state != RideState.STOP or _level != stop_level:
			return
	var opening_stop := _first_stop
	_first_stop = false
	_spawner.on_stop_phase_started(_level, real, opening_stop)
	_update_hud()


func _begin_travel(door_time: float) -> void:
	_state = RideState.TRAVEL
	phase_changed.emit("ПЕРЕГОН", _level, false)
	_update_hud()
	var duration := travel_seconds if not _survival \
		else _current_profile().get_travel_duration(_interval_rng)
	travel_started.emit(get_next_level(), maxf(duration - door_time, 0.0))


## The station the train is riding into. Both the normal ride and the survival
## wave cycle the route, so the last station leads back to the first one and the
## train keeps serving every station on the line.
func get_next_level() -> int:
	return (_level + 1) % route.size()


func _on_stop_timeout() -> void:
	if _state != RideState.STOP:
		return
	_false_stop_active = false
	_boarding_window_timer.stop()
	_state = RideState.DEPARTING
	_update_hud()
	departure_started.emit()


func _on_boarding_window_timeout() -> void:
	if _state != RideState.STOP:
		return
	_spawner.finish_boarding_window()


## Decide who rides after the doors close: a player can still cross the
## threshold while the train is stationary.
func finish_departure(door_time: float) -> void:
	if _state != RideState.DEPARTING:
		return
	_spawner.on_travel_phase_started()
	if _is_player_inside_train():
		_begin_travel(door_time)
	else:
		_begin_train_away(door_time)


func _begin_train_away(door_time: float) -> void:
	_state = RideState.TRAIN_AWAY
	phase_changed.emit("ПОЕЗД УШЁЛ", _level, false)
	_update_hud()
	train_departed.emit(_level)
	var lead_back := platform_return_seconds - _train_arrival_seconds - door_time
	_return_timer.start(maxf(lead_back, 0.01))


func _on_return_timeout() -> void:
	if _state != RideState.TRAIN_AWAY:
		return
	_return_timer.stop()
	_state = RideState.TRAIN_BACK
	phase_changed.emit("ПОЕЗД ПРИБЫВАЕТ", _level, false)
	_update_hud()
	train_returned.emit(_level)


## game.gd has brought the next train to the platform and opened its doors.
## The same 30-second window as on any other stop starts here, and if the player
## does not get in, the train goes again and comes back in another minute.
func finish_train_return() -> void:
	if _state != RideState.TRAIN_BACK:
		return
	_begin_stop(true)


## The scene calls this once the final frame of movement has been applied.
func finish_travel() -> void:
	if _state == RideState.TRAVEL:
		_level = get_next_level()
		_begin_stop(true)


func hold_at_platform() -> void:
	if _state == RideState.TRAVEL:
		_begin_stop(true)


func _update_waiting_hud() -> void:
	if _info_label != null:
		_info_label.text = "Поезд прибывает — двери откроются"

	if _hint_label != null:
		_set_hint()


func _update_hud() -> void:
	if _info_label != null:
		if _survival:
			_info_label.text = "ВОЛНА %d / %d  ·  %s" % [
				_spawner.get_wave(), _current_profile().get_wave_count(), _phase_text(),
			]
		else:
			_info_label.text = _phase_text()
	if _hint_label != null:
		_set_hint()


func _phase_text() -> String:
	match _state:
		RideState.STOP:
			return "СТОЯНКА"
		RideState.TRAVEL:
			return "ПЕРЕГОН"
		RideState.DEPARTING:
			return "ЗАКРЫТИЕ ДВЕРЕЙ"
		RideState.TRAIN_AWAY:
			return "ПОЕЗД УШЁЛ"
		RideState.TRAIN_BACK:
			return "ЖДЁМ ПОСАДКИ"
		RideState.END:
			return "МАРШРУТ ЗАВЕРШЁН"
	return "—"


func _set_hint() -> void:
	if _hint_label == null:
		return
	_hint_label.text = "F3 отладка   F4 ускорить поездку   F6 выживание   E двери / F сесть"

func _on_wave_changed(wave: int) -> void:
	if _survival:
		_update_hud()
	print("wave=%d target=%d" % [wave, _current_profile().get_wave_target(wave)])


func _on_wave_flicker() -> void:
	# Сам эффект мигания света делает система событий; здесь только сигнал.
	print("wave_flicker_requested")


func trigger_false_stop() -> void:
	if _survival or _state != RideState.STOP:
		return
	_false_stop_active = true
	_stop_timer.stop()
	_begin_stop(false)


func trigger_evacuation() -> void:
	if _survival or _state != RideState.STOP:
		return
	_false_stop_active = true
	_stop_timer.stop()
	_begin_stop(false)


func advance_to_next_station() -> void:
	match _state:
		RideState.STOP:
			_stop_timer.stop()
			_on_stop_timeout()
		RideState.TRAVEL:
			travel_fast_forward_requested.emit()
		RideState.TRAIN_AWAY:
			_on_return_timeout()
		RideState.END:
			_restart_crowd(_survival)


func _unhandled_input(event: InputEvent) -> void:
	if not debug_controls:
		return
	if event.is_action_pressed("crowd_toggle_survival") and _state == RideState.STOP:
		_restart_crowd(not _survival)
		get_viewport().set_input_as_handled()
	elif event.is_action_pressed("crowd_next_station") and OS.is_debug_build():
		advance_to_next_station()
		get_viewport().set_input_as_handled()


func get_state_name() -> String:
	match _state:
		RideState.STOP:
			return "СТОЯНКА"
		RideState.TRAVEL:
			return "ПЕРЕГОН"
		RideState.DEPARTING:
			return "ЗАКРЫТИЕ ДВЕРЕЙ"
		RideState.TRAIN_AWAY:
			return "ПОЕЗД УШЁЛ"
		RideState.TRAIN_BACK:
			return "ЖДЁМ ПОСАДКИ"
		RideState.END:
			return "КОНЕЦ"
	return "ОЖИДАНИЕ"


func get_station_name() -> String:
	var station := route.get_station(_level) if route != null else null
	return station.display_name if station != null else "—"


func is_survival() -> bool:
	return _survival
