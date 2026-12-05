extends SceneTree
## Run with a separate XDG_DATA_HOME and --headless --fixed-fps 60.

var _failures := 0
var _dialogue: Node


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	print("OK   " if ok else "FAIL ", label)
	if not ok:
		_failures += 1


func _run() -> void:
	_dialogue = root.get_node("Dialogue")
	SaveGame.write_new_game(Difficulty.EASY)
	SaveGame.story_set("algorithm_greeted", true)
	change_scene_to_file("res://game.tscn")
	await scene_changed
	var game = current_scene
	game.algorithm_scenarios.enabled = false
	game.crowd_spawner.end_ride()
	var secret = game.secret_passengers
	secret.notebook_chance = 1.0
	secret.mysterious_chance = 1.0
	game.student.global_position = Vector3(0.0, 1.15, 25.0)
	game.ride.advance_to_next_station()
	for frame in 240:
		if game._link_level >= 0:
			break
		await process_frame
	_check(is_instance_valid(secret._notebook) and is_instance_valid(secret._mysterious),
		"Оба пассажира появляются на реальном перегоне")
	if not is_instance_valid(secret._notebook) or not is_instance_valid(secret._mysterious):
		quit(1)
		return
	_check(secret._notebook.sprite.animation == &"write_front", "Пассажир пишет в тетради")
	_check(secret._mysterious.position.z < -34.0, "Таинственный пассажир ждёт в конце состава")
	var normal_crowd: Array = game.crowd_spawner.active_npcs()
	_check(secret._notebook not in normal_crowd and secret._mysterious not in normal_crowd,
		"Секретные пассажиры не занимают основной пул")
	_check(not game.crowd_spawner.is_seat_available(secret._notebook.global_position),
		"Место с тетрадью занято")
	var notebook = secret._notebook
	game.student.global_position = Vector3(0.0, 1.15, notebook.global_position.z)
	await _frames(45)
	_check(notebook.sprite.animation == &"closed_front" and SaveGame.story_has_achievement(secret.NOTEBOOK_ID),
		"При приближении тетрадь закрывается и выдаётся достижение")
	game.student.global_position = Vector3(0.0, 1.15, secret._mysterious.global_position.z + 1.2)
	await _frames(12)
	_check(SaveGame.story_has_achievement(secret.MYSTERIOUS_ID) and _has_bubble(secret._mysterious),
		"Таинственный пассажир говорит, достижение сохранено")
	await _frames(205)
	_check(secret._notebook == null and _dialogue._toast_label.text == "Ваше имя было записано",
		"Сообщение приходит после исчезновения")

	game.student.global_position = Vector3(0.0, 1.15, 25.0)
	secret.begin_leg()
	_check(is_instance_valid(secret._notebook), "Пассажир может появиться снова")
	if is_instance_valid(secret._notebook):
		game.student.global_position = Vector3(0.0, 1.15, secret._notebook.global_position.z)
		await _frames(42)
		_check(_has_bubble(secret._notebook, "Мы уже встречались"), "Пассажир помнит повторную встречу")

	_dialogue.open_journal()
	var titles: Array[String] = []
	for child in _dialogue.ui._journal_list.get_children():
		if child is Label:
			titles.append(child.text)
	_check("Запись сделана" in titles and "Наблюдатель" in titles, "Оба секрета отображаются в журнале")
	_dialogue.ui.close_journal()
	SaveGame.write_new_game(Difficulty.EASY)
	_check(SaveGame.story_has_achievement(secret.NOTEBOOK_ID) and SaveGame.story_has_achievement(secret.MYSTERIOUS_ID),
		"Секретные достижения остаются после новой игры")
	secret.clear()
	current_scene.queue_free()
	var deadline := Time.get_ticks_msec() + 550
	while Time.get_ticks_msec() < deadline:
		await process_frame
		OS.delay_msec(5)
	quit(_failures)


func _frames(count: int) -> void:
	for frame in count:
		if _dialogue.ui.is_open():
			_dialogue.ui._advance()
		await process_frame


func _has_bubble(npc: Node3D, text := "") -> bool:
	for child in npc.get_children():
		if child is SpeechBubble and (text.is_empty() or child.text == text):
			return true
	return false
