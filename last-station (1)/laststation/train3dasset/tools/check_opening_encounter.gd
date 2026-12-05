extends SceneTree
## Run using a separate XDG_DATA_HOME.

var _failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, title: String) -> void:
	print("OK   " if ok else "FAIL ", title)
	if not ok:
		_failed += 1


func _run() -> void:
	SaveGame.write_new_game(Difficulty.EASY)
	change_scene_to_file("res://game.tscn")
	await scene_changed
	var game = current_scene
	game.set_process(false)
	game.ride.process_mode = Node.PROCESS_MODE_DISABLED
	game.student.set_physics_process(false)
	var dialogue := root.get_node("Dialogue")
	dialogue.set_process(false)
	var stats = game.player_stats
	var player: StudentActor = game.student
	stats.take_damage(20.0)
	_expect(stats.nerves == 90.0 and game.survival_hud._nerve_status.text.contains("−50%"),
		"Начальная стойкость вдвое уменьшает урон и показывается в HUD")
	stats.restore_nerves(100.0)
	_expect(stats.checkpoint().waiting_for_elder, "Сохранение учитывает активную стойкость")

	dialogue._advance_train_dialogue(40.0, false)
	_expect(not dialogue.ui.is_open(), "На платформе Алгоритм молчит")
	dialogue.on_train_entered()
	dialogue._advance_train_dialogue(14.9, true)
	_expect(not dialogue.ui.is_open(), "Приветствие не открывается раньше 15 секунд")
	dialogue._advance_train_dialogue(0.1, false)
	dialogue.on_train_entered()
	dialogue._advance_train_dialogue(1.0, true)
	_expect(not dialogue.ui.is_open(), "Выход из вагона сбрасывает ожидание")
	dialogue._advance_train_dialogue(14.0, true)
	_expect(dialogue.ui.is_open(), "После 15 секунд в вагоне Алгоритм начинает говорить")
	for index in 30:
		if not dialogue.ui.is_open():
			break
		dialogue.ui._advance()
		await process_frame
	_expect(dialogue._greeted and bool(SaveGame.story_get("algorithm_greeted", false)),
		"Приветствие записывается и больше не повторяется")
	_expect(dialogue.can_start_scenario(), "Сценарии доступны только после приветствия и ожидания")

	var spawner: CrowdSpawner = game.crowd_spawner
	spawner._rng.seed = 361
	player.global_position = Vector3(0.0, 1.15, 29.0)
	var seat: Dictionary = {}
	for candidate in game._seats:
		var stand: Vector3 = candidate.stand
		if stand.z > 25.0 and stand.z < 33.0 and spawner.is_seat_available(candidate.sit):
			player.global_position = stand
			seat = game._nearest_seat()
			if not seat.is_empty():
				break
	_expect(not seat.is_empty(), "У студента есть место, которое можно уступить")
	if not seat.is_empty():
		player.global_position = seat.stand
		game._occupied_seat = seat
		game._stand_spot = seat.stand
	player._sit_phase = StudentActor.SitPhase.SEATED
	dialogue._elder_check_left = 0.0
	dialogue._advance_train_dialogue(0.01, true)
	_expect(is_instance_valid(dialogue._elder) and stats.waiting_for_elder,
		"Выбрана бабушка поблизости, стойкость действует, пока она идёт")
	var elder: CrowdNPC = dialogue._elder
	var start: Vector3 = elder.global_position if is_instance_valid(elder) else Vector3.ZERO
	for frame in 1000:
		if not stats.waiting_for_elder:
			break
		dialogue._advance_train_dialogue(1.0 / 60.0, true)
		await physics_frame
	_expect(is_instance_valid(elder) and elder.global_position.distance_to(start) > 1.0,
		"Бабушка физически подходит к студенту")
	_expect(not stats.waiting_for_elder and dialogue._elder_requested_seat
		and not stats.checkpoint().waiting_for_elder, "После реплики защита отключается и это сохраняется")
	_expect(dialogue.db.reaction("elder_seat_request").size() >= 5
		and dialogue.db.reaction("elder_standing_request").size() >= 3,
		"Есть разные реплики для сидящего и стоящего студента")
	stats.take_damage(20.0)
	_expect(stats.nerves == 80.0, "После встречи студент получает обычный урон")
	if not seat.is_empty() and is_instance_valid(elder):
		_expect(dialogue.can_offer_elder_seat(seat), "Студент может предложить бабушке своё место")
		game._toggle_sit()
		for frame in 240:
			if elder.is_seated():
				break
			await physics_frame
		_expect(elder.is_seated(), "По F бабушка занимает уступленное место")
	await _check_late_boarding(dialogue)
	current_scene.queue_free()
	var audio_deadline := Time.get_ticks_msec() + 500
	while Time.get_ticks_msec() < audio_deadline:
		await process_frame
		OS.delay_msec(5)
	quit(_failed)


func _check_late_boarding(dialogue: Node) -> void:
	SaveGame.write_new_game(Difficulty.EASY)
	change_scene_to_file("res://game.tscn")
	await scene_changed
	var game = current_scene
	game.set_process(false)
	game.ride.process_mode = Node.PROCESS_MODE_DISABLED
	game.student.set_physics_process(false)
	dialogue.set_process(true)
	game.student.global_position = Vector3(-1.24, 1.15, 29.0)
	_expect(game.is_player_inside_train() and not game.is_player_settled_inside_train(),
		"У порога вагона отсчёт ещё не начинается")

	SaveGame.tutorial_active = true
	dialogue._advance_train_dialogue(20.0, true)
	_expect(not dialogue.ui.is_open() and not dialogue.can_start_scenario(),
		"Во время обучения у Алгоритма нет сюжетных реплик")
	SaveGame.tutorial_active = false

	game._begin_link(game.ride.get_next_level(), 60.0)
	for frame in 120:
		await process_frame
	_expect(dialogue._boarded_elapsed < 0.0 and game.algorithm_scenarios._task.is_empty(),
		"Даже при отправлении у двери нет приветствия и задания")

	game.student.global_position.x = 0.0
	game.student.set_physics_process(true)
	for frame in 840:
		await process_frame
	_expect(dialogue._boarded_elapsed >= 13.9 and not dialogue.ui.is_open()
		and dialogue._algorithm_panel.modulate.a == 0.0 and game.algorithm_scenarios._task.is_empty(),
		"Внутри вагона первые 14 секунд проходят без Алгоритма")
	for frame in 90:
		await process_frame
		if dialogue.ui.is_open():
			break
	_expect(dialogue.ui.is_open() and game.algorithm_scenarios._task.is_empty(),
		"После 15 секунд открывается приветствие, задание ждёт его окончания")
	var start: Vector3 = game.student.global_position
	Input.action_press("move_right")
	for frame in 15:
		await physics_frame
	Input.action_release("move_right")
	_expect(dialogue.ui.is_open() and not dialogue.blocks_gameplay()
		and game.student.global_position.distance_to(start) > 0.15,
		"Студент реально двигается при открытом приветствии")
	for frame in 120:
		if not dialogue.ui.is_open():
			break
		dialogue.ui._advance()
		await process_frame
	game._update_link(0.02)
	_expect(dialogue._greeted and game.algorithm_scenarios._task.get("kind") == "quake",
		"Поздняя посадка не теряет задание: оно начинается после приветствия")
