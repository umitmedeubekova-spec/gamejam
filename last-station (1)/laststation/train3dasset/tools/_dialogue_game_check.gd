extends SceneTree

var failures := 0
var dialogue: Node


func _initialize() -> void:
	_run()


func check(ok: bool, label: String, extra := "") -> void:
	if ok:
		print("PASS  ", label, "  ", extra)
	else:
		failures += 1
		print("FAIL  ", label, "  ", extra)


func _run() -> void:
	SaveGame.story_reset()
	dialogue = get_root().get_node_or_null("Dialogue")
	if dialogue == null:
		print("FAIL  no Dialogue autoload")
		quit(1)
		return
	var packed := load("res://game.tscn") as PackedScene
	check(packed != null, "game scene loads")
	if packed == null:
		quit(1)
		return
	var game := packed.instantiate()
	get_root().add_child(game)
	for i in 8:
		await process_frame
	check(dialogue.game == game, "dialogue attached to the game")
	check(dialogue.player == game.get("_player"), "player resolved")
	check(dialogue.crowd != null, "crowd resolved")
	check(dialogue.ride != null, "ride resolved")
	var active: Array = dialogue.crowd.call("active_npcs")
	check(active.size() > 0, "active passengers", str(active.size()))

	# Greeting once per save.
	dialogue.on_train_entered()
	check(not dialogue.ui.is_open(), "algorithm stays quiet on entry")
	dialogue._advance_train_dialogue(15.0, true)
	check(dialogue.ui.is_open(), "algorithm greeting opens after the wait")
	var ui = dialogue.ui
	var guard := 0
	while ui.is_open() and guard < 600:
		guard += 1
		ui._advance()
		await process_frame
	check(not ui.is_open(), "greeting closes")
	check(bool(SaveGame.story_get("algorithm_greeted", false)), "greeting flag saved")
	dialogue.on_train_entered()
	await process_frame
	check(not ui.is_open(), "greeting does not repeat")

	# Bubble above a real passenger.
	var spoke: bool = dialogue._speak("Тестовая реплика", "crowd")
	check(spoke, "bubble spoken")
	var bubbles := 0
	for npc in dialogue.crowd.call("active_npcs"):
		for child in npc.get_children():
			if child is SpeechBubble:
				bubbles += 1
	check(bubbles > 0, "SpeechBubble added to a passenger", str(bubbles))

	# Shard per station.
	dialogue._collect_station_shard("Абая")
	check(SaveGame.story_shards().size() == 1, "station shard collected",
		str(SaveGame.story_shards().size()))

	# Fill the journal up to eleven shards, then let the goal take over.
	for index in 11:
		SaveGame.story_add_shard(index)
	check(SaveGame.story_shards().size() == 11, "journal filled to 11")
	Engine.time_scale = 8.0
	game._show_route_station(game.ride.route.stations.find(game._destination_station))
	dialogue.player.global_position = game._platform_entry() + Vector3.LEFT * 1.4
	for frame in 12:
		await process_frame
	check(dialogue.is_ending(), "destination platform starts the ending with 11 shards")
	check(SaveGame.story_shards().size() == 12, "twelfth shard awarded")

	guard = 0
	while dialogue._ending and guard < 4000:
		guard += 1
		_drive()
		await process_frame
	Engine.time_scale = 1.0
	check(not dialogue._ending, "ending finished", "frames=" + str(guard))
	check(bool(SaveGame.story_get("witness_seen", false)), "witness shown once")
	check(SaveGame.story_has_achievement("decipher"), "decipher achievement")
	check(SaveGame.story_has_achievement("witness"), "witness achievement")
	await create_timer(1.0).timeout
	check(get_root().has_node("Main"), "returns to main menu",
		str(get_root().get_node_or_null("Main")))

	print("GAME DIALOGUE DONE failures=", failures)
	if is_instance_valid(current_scene):
		current_scene.queue_free()
	var cleanup := Time.get_ticks_msec() + 600
	while Time.get_ticks_msec() < cleanup:
		await process_frame
		OS.delay_msec(5)
	quit(0 if failures == 0 else 1)


func _drive() -> void:
	var ui = dialogue.ui
	if not ui.is_open():
		return
	match ui._mode:
		"decoding":
			ui._advance_decoding()
			return
		"confirm":
			if not ui._confirm_ready:
				if ui._choices_box.get_child_count() > 0:
					var button := ui._choices_box.get_child(0) as Button
					if button != null and not button.disabled:
						button.pressed.emit()
			elif not ui._confirm_button.disabled:
				ui._on_confirm_pressed()
			return
		"credits":
			ui._on_credits_done()
			return
		"journal":
			return
	if ui._mode == "black" and ui._phase == "choice":
		ui._on_black_choice(0)
		return
	if ui._phase == "choice":
		ui._on_line_choice(0)
		return
	ui._advance()
