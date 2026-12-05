extends SceneTree
## Run headless with a separate XDG_DATA_HOME.

var _failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, description: String) -> void:
	print("OK   " if ok else "FAIL ", description)
	if not ok:
		_failed += 1


func _run() -> void:
	var dialogue := root.get_node("Dialogue")
	for extended in [false, true]:
		SaveGame.write_new_game(Difficulty.EASY)
		SaveGame.story_set("algorithm_greeted", true)
		if extended:
			for shard in 11:
				SaveGame.story_add_shard(shard)
		change_scene_to_file("res://game.tscn")
		await scene_changed
		var game = current_scene
		game.algorithm_scenarios.enabled = false
		game.crowd_spawner.population_enabled = false
		game.crowd_spawner.end_ride()
		var destination: int = game.ride.route.stations.find(game._destination_station)
		_expect(destination >= 0 and game.destination_station_name() == "Байконыр",
			"Станция из задания находится в расписании")
		if not extended:
			dialogue._greeted = false
			dialogue._greet()
			var greeting := str(dialogue.ui._lines)
			_expect(greeting.contains("станция Байконыр") and not greeting.contains("{destination_station}"),
				"Алгоритм называет игроку станцию из расписания")
			while dialogue.ui.is_open():
				_advance(dialogue.ui)
				await process_frame

		game.student.global_position = Vector3(0.0, 1.15, -36.0)
		await _wait_frames(8)
		_expect(not game._won, "Старый финиш в вагоне отключён")
		game.student.global_position = game._platform_entry()
		await _wait_frames(8)
		_expect(not game._won, "Выход на другой станции не завершает игру")
		game.student.global_position = Vector3(0.0, 1.15, 24.7)
		if extended:
			game._show_route_station(destination)
		else:
			game.ride.travel_seconds = 3.0
			for level in range(1, destination + 1):
				game.ride.advance_to_next_station()
				for frame in 420:
					if game._route_level == level and game.ride._state == CrowdRideController.RideState.STOP:
						break
					if dialogue.ui.is_open():
						_advance(dialogue.ui)
					await process_frame
			_expect(game._route_level == destination and game.ride.get_station_name() == "Байконыр",
				"По расписанию поезд действительно прибывает на Байконыр")
		await _wait_frames(80)
		_expect(not game._won, "Прибытие нужного поезда не завершает игру внутри вагона")
		game.student.global_position.x = -1.46
		_expect(not game._is_on_destination_platform(), "Зазор у двери ещё не платформа")
		var door_a := game.train.get_node("MetroTrain_4Cars/Car_01/Car01_DoorLeft_02_A") as Node3D
		var door_b := game.train.get_node("MetroTrain_4Cars/Car_01/Car01_DoorLeft_02_B") as Node3D
		game.student.global_position = Vector3(-0.60, 1.15, (door_a.global_position.z + door_b.global_position.z) * 0.5)
		await _wait_frames(3)
		Input.action_press(&"move_forward")
		for frame in 165:
			if game._won:
				break
			await process_frame
		Input.action_release(&"move_forward")
		_expect(game._won and dialogue.is_ending(), "Выход на Байконыре запускает финал%s" % (" с журналом" if extended else " без осколков"))
		game._win()
		_expect(not game.student.is_physics_processing(), "Игрок слушает концовку на месте")

		var observer_seen := false
		var speech := ""
		var credits_seen := false
		var deadline := Time.get_ticks_msec() + 12000
		while dialogue.is_ending() and Time.get_ticks_msec() < deadline:
			var ui = dialogue.ui
			if ui.is_open():
				credits_seen = credits_seen or ui._mode == "credits"
				if is_instance_valid(game) and game._current_hall().get_node_or_null("Observer") != null:
					observer_seen = true
					speech += " " + ui._body.text
				_advance(ui)
			await process_frame
			OS.delay_msec(2)

		_expect(observer_seen, "Наблюдатель появляется на платформе с собственным спрайтом")
		_expect(speech.contains("огромный путь") and speech.contains("Я видел всё"),
			"Наблюдатель говорит, что видел весь путь")
		_expect(speech.contains("Я руковожу Алгоритмом") and speech.contains("ещё встретимся"),
			"В финале он раскрывает свою роль и обещает новую встречу")
		_expect(not dialogue.is_ending() and bool(SaveGame.story_get("observer_ending_seen", false)),
			"Финал завершается и фиксируется в сохранении")
		if extended:
			_expect(credits_seen and current_scene.name == &"Main" and SaveGame.story_shards().size() == 12,
				"Полный журнал сохраняет титры и возвращает в меню")
		else:
			_expect(game.banner_label.visible and game._current_hall().get_node("Observer").animation == &"idle_front",
				"Обычный финал заканчивается экраном завершения поездки")
			game._save_checkpoint()
			SaveGame.from_pavilion = true
			SaveGame.resume_requested = true
			reload_current_scene()
			await scene_changed
			await process_frame
			await process_frame
			_expect(current_scene.banner_label.visible and not dialogue.ui.is_open(),
				"Завершённое сохранение открывает итоговый экран")
			SaveGame.from_pavilion = false
	current_scene.queue_free()
	var cleanup := Time.get_ticks_msec() + 500
	while Time.get_ticks_msec() < cleanup:
		await process_frame
		OS.delay_msec(5)
	quit(_failed)


func _wait_frames(count: int) -> void:
	for frame in count:
		await process_frame


func _advance(ui: Node) -> void:
	match ui._mode:
		"decoding":
			ui._advance_decoding()
		"confirm":
			if not ui._confirm_ready:
				if ui._choices_box.get_child_count() > 0:
					ui._choices_box.get_child(0).pressed.emit()
			elif not ui._confirm_button.disabled:
				ui._on_confirm_pressed()
		"credits":
			ui._on_credits_done()
		_:
			if ui._phase == "choice":
				if ui._mode == "black":
					ui._on_black_choice(0)
				else:
					ui._on_line_choice(0)
			else:
				ui._advance()
