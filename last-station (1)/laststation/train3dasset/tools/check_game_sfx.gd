extends SceneTree
## Run headless with a separate XDG_DATA_HOME.

var _failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, description: String) -> void:
	print("OK   " if ok else "FAIL ", description)
	if not ok:
		_failed += 1


func _shot_for(audio: Node, file: String) -> Node:
	for shot in audio._shots:
		if is_instance_valid(shot) and shot.stream != null and shot.stream.resource_path.get_file() == file:
			return shot
	return null


func _run() -> void:
	var audio := root.get_node("GameAudio")
	var table: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://audio/sound_events.json"))
	var missing := PackedStringArray()
	for entry: Dictionary in table.events:
		var stream: AudioStream = audio._event_stream(entry)
		if stream == null or stream.get_length() <= 0.0:
			missing.append(entry.id)
	_expect(missing.is_empty(), "%d событий имеют импортированный поток (%s)"
		% [table.events.size(), ", ".join(missing)])
	SaveGame.story_set("algorithm_greeted", true)
	change_scene_to_file("res://game.tscn")
	await scene_changed
	var game = current_scene
	game.set_process(false)
	game.ride.process_mode = Node.PROCESS_MODE_DISABLED
	_expect(audio.is_loop_playing("crowd_murmur_loop"), "На станции слышна толпа")
	var loop_player: AudioStreamPlayer = audio._loops.get("crowd_murmur_loop")
	_expect(loop_player.stream is AudioStreamWAV
		and loop_player.stream.loop_mode == AudioStreamWAV.LOOP_FORWARD, "Поток толпы зациклен")
	game._set_left_doors(false)
	var door: Node = _shot_for(audio, "door_close.wav")
	_expect(door is AudioStreamPlayer3D and door.playing
		and door.global_position.is_equal_approx(game._nearest_door("left").global_position),
		"Закрытие двери проигрывается в её положении в вагоне")
	_expect(not audio.play("door_close"), "Короткий интервал блокирует повтор звука двери")

	audio.set_headphone_muffling(true)
	await create_timer(0.27).timeout
	_expect(audio.bus_volume("Ambient") < -5.0, "Наушники приглушают окружение")
	audio.clear_headphone_muffling()
	game._set_train_rumble(true)
	_expect(audio.is_loop_playing("train_rolling"), "Во время движения слышен гул колёс")
	var train_loop: AudioStreamPlayer = audio._loops.get("train_rolling")
	audio.start_loop("train_rolling", 0.1)
	_expect(audio._loops.get("train_rolling") == train_loop, "Гул поезда не запускается вторым экземпляром")
	game._set_train_rumble(false)
	_expect(_shot_for(audio, "train_brake.wav") != null, "При остановке звучит торможение")
	await create_timer(0.65).timeout
	_expect(not audio.is_loop_playing("train_rolling"), "После торможения гул стихает")

	var stats = game.player_stats
	stats.headphones.set_charge(20.0)
	stats.recharge_headphones()
	_expect(_shot_for(audio, "charge.wav") != null, "Пополнение батареи сопровождается сигналом")
	stats.headphones.set_charge(0.0)
	_expect(_shot_for(audio, "empty_charge.wav") != null, "Разрядка сопровождается отдельным сигналом")

	game.algorithm_scenarios.begin_leg(60.0)
	game.algorithm_scenarios.step(0.1)
	_expect(audio.is_loop_playing("quake_rumble"), "Землетрясение запускает гул")
	game.algorithm_scenarios.stop()
	await create_timer(0.45).timeout
	_expect(not audio.is_loop_playing("quake_rumble"), "Гул выключается после землетрясения")
	stats.end_intro_composure()
	stats.take_damage(71.0)
	_expect(audio.is_loop_playing("critical_heartbeat"), "При низких нервах слышно сердцебиение")
	stats.restore_nerves(50.0)
	await create_timer(0.45).timeout
	_expect(not audio.is_loop_playing("critical_heartbeat"), "При восстановлении сердцебиение затихает")
	game.algorithm_scenarios.defeat_comment = "Проверка насмешки"
	stats.take_fatal_damage()
	var collapse := _shot_for(audio, "collapse.wav")
	_expect(paused and collapse != null and collapse.process_mode == Node.PROCESS_MODE_ALWAYS
		and not audio.is_loop_playing("crowd_murmur_loop"), "Звук срыва играет на паузе без шума толпы")
	await create_timer(1.2).timeout
	_expect(_shot_for(audio, "algorithm_laugh.wav") != null, "Алгоритм смеётся на экране проигрыша")
	paused = false
	current_scene.queue_free()
	await create_timer(0.5).timeout
	_expect(audio._shots.is_empty() and audio._loops.is_empty(), "Звуки поездки не остаются после выхода")
	quit(_failed)
