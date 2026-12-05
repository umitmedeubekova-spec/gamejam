extends SceneTree
## Порядок посадки/высадки на остановке с толпой:
##  - входящие идут первыми, выходящие ждут у прохода, пока не зайдёт последний;
##  - после окна посадки оставшаяся очередь сдаётся и уходит от дверей;
##  - никто не застывает внутри поезда или на пороге.
## godot --headless --fixed-fps 60 --path . --script crowd/tools/check_exit_flow.gd

var _failed := false
var _game: Node3D
var _spawner: CrowdSpawner
var _ride: CrowdRideController
var _frame := 0
## id -> прогресс текущей ноги скриптового движения.
var _move_progress: Dictionary = {}
var _frozen_hits := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, message: String) -> void:
	_failed = _failed or not ok
	print("OK " if ok else "FAIL ", message)


## Считает пассажиров, чья скриптовая нога не продвигается дольше таймаута
## застревания плюс запас: замороженный NPC у двери = баг. Запись прогресса
## привязана к конкретному состоянию, чтобы смена ноги не давала ложный
## срабатываний.
func _watch_freezes() -> void:
	for npc in _spawner._active + _spawner._station_active:
		var id := npc.get_instance_id()
		if not npc.visible or npc._move_state not in [
			CrowdNPC.MoveState.BOARD, CrowdNPC.MoveState.EXIT, CrowdNPC.MoveState.ENTER,
		]:
			_move_progress.erase(id)
			continue
		if npc._move_elapsed >= npc._move_duration - 0.05:
			# Нога завершена, либо NPC ждёт разрешения у дверей — это не застывание.
			_move_progress.erase(id)
			continue
		var seen: Dictionary = _move_progress.get(id, {})
		if int(seen.get("state", -1)) != npc._move_state:
			_move_progress[id] = {"state": npc._move_state,
				"progress": npc._move_elapsed, "frame": _frame}
			continue
		var last_progress: float = seen.get("progress", -1.0)
		var last_frame: int = seen.get("frame", _frame)
		if npc._move_elapsed > last_progress + 0.0001:
			_move_progress[id] = {"state": npc._move_state,
				"progress": npc._move_elapsed, "frame": _frame}
		elif _frame - last_frame > int(8.0 * 60.0):
			_frozen_hits += 1
			print("  freeze frame=%d: %s state=%d ambient=%d stage=%d el=%.2f/%.2f activity='%s' pos=%s"
				% [_frame, npc.name, npc._move_state, npc._ambient,
					npc._board_stage if npc._move_state == CrowdNPC.MoveState.BOARD else npc._exit_stage,
					npc._move_elapsed, npc._move_duration, npc.current_activity,
					str(npc.global_position)])
			_move_progress[id] = {"state": npc._move_state,
				"progress": npc._move_elapsed, "frame": _frame}


func _run() -> void:
	_game = load("res://game.tscn").instantiate() as Node3D
	_spawner = _game.get_node("CrowdSpawner") as CrowdSpawner
	_spawner.rng_seed = 1751
	root.add_child(_game)
	_ride = _game.ride as CrowdRideController
	_ride.travel_seconds = 8.0

	# Первая остановка: прибытие, открытие дверей и полная волна посадки.
	# Ждём конца стоянки и начала перегона — там поставим короткое окно
	# посадки, чтобы оно застало следующую остановку.
	while _ride.get_state_name() != "ПЕРЕГОН":
		await process_frame
		_frame += 1
		_watch_freezes()
	_check(_spawner.get_total() >= 18, "the opening wave boards at the first stop")
	_ride.station_boarding_window = 3.0

	var stop2 := false
	var exit_finished_with_queue := false
	var exits_finished := 0
	var queue_dispersed := true
	var window_frame := -1
	var queued_before_close: Array = []
	var retreat_ids: Array[int] = []
	var retreat_distance := 0.0
	while true:
		await process_frame
		_frame += 1
		_watch_freezes()
		if _spawner._stop_active and _ride._level == 1 \
				and _spawner._stop_exits_actual > exits_finished:
			exits_finished = _spawner._stop_exits_actual
			exit_finished_with_queue = exit_finished_with_queue \
				or not _spawner._boarding_infos.is_empty()
		if not stop2 and _ride._level == 1 and _ride.get_state_name() == "СТОЯНКА" \
				and _spawner._exiting_count > 0:
			stop2 = true
		if stop2 and window_frame < 0:
			if not _spawner._boarding_window_closed:
				queued_before_close = _spawner._boarding_infos.keys()
			else:
				# Очередь отходит сразу, пока пассажиры в проёмах заканчивают переход.
				window_frame = _frame
				for id: int in queued_before_close:
					var npc := _find_station_npc(id)
					if npc == null or npc.is_boarding() or not _in_door_band(npc):
						continue
					retreat_ids.append(id)
					retreat_distance += _door_distance(npc)
				retreat_distance /= maxf(retreat_ids.size(), 1.0)
		if window_frame > 0 and _frame == window_frame + 150:
			# Отменённые пассажиры должны были отойти от дверей.
			var total := 0.0
			var count := 0
			for id in retreat_ids:
				var npc := _find_station_npc(int(id))
				if npc != null and npc.visible:
					total += _door_distance(npc)
					count += 1
			queue_dispersed = count > 0 and total / count > retreat_distance + 0.8
		if _ride._level == 1 and _ride.get_state_name() == "ЗАКРЫТИЕ ДВЕРЕЙ":
			break
		if _frame > 30000:
			break

	_check(_spawner._stop_entries_actual > 40, "the destination wave enters the train")
	print("  end: frame=%d state=%s level=%d entries=%d exits=%d exiting=%d infos=%d doors=%s"
		% [_frame, _ride.get_state_name(), _ride._level, _spawner._stop_entries_actual,
			_spawner._stop_exits_actual, _spawner._exiting_count,
			_spawner._boarding_infos.size(), str(_spawner._doors_open)])
	_check(_spawner._stop_exits_actual > 0, "riders alight at the destination")
	_check(not exit_finished_with_queue,
		"nobody exits while boarding passengers are still crossing")
	_check(queue_dispersed, "the cancelled queue walks away from the doors to wait for the next train")
	_check(_frozen_hits == 0, "no passenger freezes mid-crossing")
	_game.queue_free()
	await process_frame
	quit(1 if _failed else 0)


## Пассажир стоит в полосе у двери (очередь на посадку).
func _in_door_band(npc: CrowdNPC) -> bool:
	var pos := npc.global_position
	for door in _spawner._door_positions:
		if pos.x > door.x - 1.4 and absf(pos.z - door.z) < 0.9:
			return true
	return false


func _door_distance(npc: CrowdNPC) -> float:
	var nearest := INF
	var pos := npc.global_position
	for door in _spawner._door_positions:
		nearest = minf(nearest, pos.distance_squared_to(door))
	return sqrt(nearest)


func _find_station_npc(id: int) -> CrowdNPC:
	for npc in _spawner._station_active:
		if npc.get_instance_id() == id:
			return npc
	return null
