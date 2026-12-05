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
	check(dialogue != null, "Dialogue autoload exists")
	if dialogue == null:
		print("DIALOGUE DONE failures=", failures)
		quit(1)
		return
	await process_frame

	var db = dialogue.db
	check(dialogue.db.error.is_empty(), "dialogue JSON loads", dialogue.db.error)
	check(db.shards().size() == 12, "12 shards", str(db.shards().size()))
	check(db.npc_pool("babushka").size() == 7, "babushka pool", str(db.npc_pool("babushka").size()))
	check(db.scenes().size() == 7, "7 background scenes", str(db.scenes().size()))
	check(db.algorithm("greeting").size() == 5, "algorithm greeting 5 lines")
	check(db.announcer().size() == 7, "7 announcer lines")
	check(db.witness().size() == 21, "witness sequence", str(db.witness().size()))
	check(db.decoding().size() == 12, "decoding 12 lines")
	check(db.kurban().get("lines", []).size() == 13, "kurban variant A lines")

	# Buses from the spec.
	for bus in ["Master", "Music", "Ambient", "PassengerVoices", "DialogueVoices",
			"Announcements", "SFX"]:
		check(AudioServer.get_bus_index(bus) >= 0, "audio bus " + bus)
	var audio = get_root().get_node_or_null("GameAudio")
	check(audio != null and audio.event_count() >= 20, "sound events loaded",
		str(audio.event_count()) if audio != null else "no autoload")

	# Panel: typewriter, advance, finish.
	var ui = dialogue.ui
	ui.play_panel([
		{"speaker": "АЛГОРИТМ", "text": "Первая реплика для проверки печати."},
		{"speaker": "ГГ", "text": "Вторая реплика."},
	])
	check(ui.is_open(), "panel opens")
	await create_timer(0.15).timeout
	check(ui._body.visible_characters > 0 and ui._body.visible_characters < 36,
		"typewriter is revealing", str(ui._body.visible_characters))
	ui._advance()
	check(ui._body.visible_characters == -1, "first click completes typing")
	ui._advance()
	check(ui._body.text == "Вторая реплика.", "second click goes to next line",
		ui._body.text)
	ui._advance()
	ui._advance()
	check(not ui.is_open(), "sequence finishes")

	# Inline choice: reply is shown, then the sequence continues.
	ui.play_panel([
		{"speaker": "СВИДЕТЕЛЬ", "text": "Вопрос?", "choices": [
			{"text": "Кто ты?", "reply": "Тот, кто смотрел."},
			{"text": "Я тебя видел.", "reply": "Видел."}
		]},
		{"speaker": "СВИДЕТЕЛЬ", "text": "Дальше."}
	], {"reply_speaker": "СВИДЕТЕЛЬ"})
	ui._complete_typing()
	check(ui._phase == "choice", "choices shown after typing", ui._phase)
	ui._on_line_choice(0)
	check(ui._body.text == "Тот, кто смотрел.", "choice reply displayed", ui._body.text)
	ui._advance()
	check(ui._body.text == "Дальше.", "choice continues the sequence", ui._body.text)
	ui._advance()
	ui._advance()

	# Kurban choice gating.
	ui.show_kurban_choice([
		{"text": "Я готов.", "reply": "Принято."},
		{"text": "Не сейчас.", "reply": "Экран останется."}
	], "Подтвердить курбан", "Экран выбора")
	check(ui._confirm_button.disabled, "confirm disabled before a choice")
	ui._on_confirm_option(0, {"text": "Я готов.", "reply": "Принято."})
	check(not ui._confirm_button.disabled, "confirm enabled after a choice")
	ui.close()

	# Shards are per station and never duplicate.
	check(SaveGame.story_add_shard(0), "first shard is stored")
	check(not SaveGame.story_add_shard(0), "same shard does not duplicate")
	check(SaveGame.story_shards().size() == 1, "journal count", str(SaveGame.story_shards().size()))
	var index: int = dialogue.db.shard_index_for_station("Абая")
	check(index == 2, "station maps to shard index", str(index))

	# Journal opens and closes.
	dialogue.open_journal()
	check(ui.is_open() and ui._mode == "journal", "journal opens")
	ui.close_journal()
	check(not ui.is_open(), "journal closes")

	# Audio ducking restores the beds.
	audio.duck_dialogue(true)
	await create_timer(0.6).timeout
	check(audio.bus_volume("Ambient") < -6.0, "ambient ducked", str(audio.bus_volume("Ambient")))
	audio.duck_dialogue(false)
	await create_timer(0.5).timeout
	check(absf(audio.bus_volume("Ambient")) < 1.0, "ambient restored",
		str(audio.bus_volume("Ambient")))

	print("DIALOGUE DONE failures=", failures)
	quit(0 if failures == 0 else 1)
