extends Node
## DialogueManager из ТЗ. Один автолоад на всю игру:
## — обычные пассажиры говорят облачками (без большой панели);
## — Алгоритм и Свидетель идут через современную панель и сюжетные экраны;
## — диктор объявляет станции поверх HUD;
## — реакции, фоновые сценки и осколки живут здесь же;
## — обычный финал и сюжетная ветка полного журнала ведут к Наблюдателю.

signal journal_opened

const UI_SCRIPT := preload("res://dialogue/dialogue_ui.gd")
const DB_SCRIPT := preload("res://dialogue/dialogue_database.gd")

const BUBBLE_REPEAT := 4.0
const VOICE_GAP := 0.9
const BUMP_RADIUS := 0.8
const BUMP_COOLDOWN := 3.0
const SPRINT_COOLDOWN := 3.0
const LONG_RIDE_SECONDS := 240.0
const GREETING_DELAY := 15.0
const ELDER_TALK_REACH := 1.45

const COLOR_ANNOUNCER := Color("#F4EAD0")
const COLOR_ALGORITHM := Color("#FFC933")
const COLOR_TOAST := Color("#F2B705")
const SECRET_ACHIEVEMENT_TITLES := {
	"secret_notebook": "Запись сделана",
	"secret_mysterious": "Наблюдатель",
}

var db: DialogueDatabase
var ui: CanvasLayer

var game: Node
var player: Node3D
var crowd: Node
var ride: Node

var _rng := RandomNumberGenerator.new()
var _busy := false
var _greeting_open := false
var _ending := false
var _scene_busy := false
var _used_pool: Dictionary = {}
var _used_scenes: Array = []
var _npc_cooldown: Dictionary = {}
var _last_voice := -99.0
var _bump_cooldown := 0.0
var _sprint_cooldown := 0.0
var _low_nerves_done := false
var _headphones_done := false
var _chocolate_done := false
var _missed_done := false
var _long_ride_done := false
var _ride_time := 0.0
var _greeted := false
var _boarded_elapsed := -1.0
var _elder: CrowdNPC
var _elder_id := -1
var _elder_check_left := 0.0
var _elder_approach_left := 0.0
var _elder_requested_seat := false
var _elder_seat_offered := false
var _stop_token := 0

var _captions: CanvasLayer
var _announcer_label: Label
var _algorithm_panel: PanelContainer
var _algorithm_body: Label
var _toast_label: Label
var _announcer_tween: Tween
var _algorithm_tween: Tween
var _toast_tween: Tween


func _ready() -> void:
	_rng.randomize()
	db = DB_SCRIPT.new()
	if not db.load_data():
		push_warning("Dialogue data problem: " + db.error)
	ui = UI_SCRIPT.new()
	add_child(ui)
	ui.finished.connect(_on_ui_finished)
	ui.line_shown.connect(_on_line_shown)
	ui.confirmed.connect(_on_ui_confirmed)
	ui.journal_closed.connect(_on_journal_closed)
	_build_captions()


func _build_captions() -> void:
	_captions = CanvasLayer.new()
	_captions.layer = 30
	add_child(_captions)
	var root := Control.new()
	root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_captions.add_child(root)
	var margin := MarginContainer.new()
	margin.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	margin.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.add_theme_constant_override("margin_top", 16)
	margin.add_theme_constant_override("margin_left", 40)
	margin.add_theme_constant_override("margin_right", 40)
	root.add_child(margin)
	var column := VBoxContainer.new()
	column.alignment = BoxContainer.ALIGNMENT_BEGIN
	column.add_theme_constant_override("separation", 10)
	column.mouse_filter = Control.MOUSE_FILTER_IGNORE
	margin.add_child(column)

	_announcer_label = Label.new()
	_announcer_label.custom_minimum_size = Vector2(900, 0)
	_announcer_label.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_announcer_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_announcer_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_announcer_label.add_theme_font_size_override("font_size", 18)
	_announcer_label.add_theme_color_override("font_color", COLOR_ANNOUNCER)
	_announcer_label.add_theme_color_override("font_outline_color", Color(0.02, 0.018, 0.01, 0.92))
	_announcer_label.add_theme_constant_override("outline_size", 5)
	_announcer_label.modulate.a = 0.0
	column.add_child(_announcer_label)

	_algorithm_panel = PanelContainer.new()
	_algorithm_panel.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	var style := StyleBoxFlat.new()
	style.bg_color = Color(0.055, 0.048, 0.022, 0.9)
	style.border_color = Color(0.949, 0.718, 0.02, 0.65)
	style.set_border_width_all(1)
	style.set_corner_radius_all(10)
	style.content_margin_left = 18
	style.content_margin_right = 18
	style.content_margin_top = 8
	style.content_margin_bottom = 9
	_algorithm_panel.add_theme_stylebox_override("panel", style)
	_algorithm_panel.modulate.a = 0.0
	column.add_child(_algorithm_panel)
	var algorithm_column := VBoxContainer.new()
	algorithm_column.add_theme_constant_override("separation", 2)
	_algorithm_panel.add_child(algorithm_column)
	var algorithm_title := Label.new()
	algorithm_title.text = "АЛГОРИТМ"
	algorithm_title.add_theme_font_size_override("font_size", 12)
	algorithm_title.add_theme_color_override("font_color", COLOR_ALGORITHM)
	algorithm_column.add_child(algorithm_title)
	_algorithm_body = Label.new()
	_algorithm_body.custom_minimum_size = Vector2(700, 0)
	_algorithm_body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_algorithm_body.add_theme_font_size_override("font_size", 16)
	_algorithm_body.add_theme_color_override("font_color", COLOR_ANNOUNCER)
	algorithm_column.add_child(_algorithm_body)

	_toast_label = Label.new()
	_toast_label.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	_toast_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_toast_label.add_theme_font_size_override("font_size", 15)
	_toast_label.add_theme_color_override("font_color", COLOR_TOAST)
	_toast_label.add_theme_color_override("font_outline_color", Color(0.02, 0.018, 0.01, 0.92))
	_toast_label.add_theme_constant_override("outline_size", 4)
	_toast_label.modulate.a = 0.0
	column.add_child(_toast_label)


## Called by the playable scene once it is ready.
func attach(game_node: Node) -> void:
	game = game_node
	player = game.get("_player") as Node3D
	crowd = game.get("crowd_spawner") as Node
	ride = game.get("ride") as Node
	_ride_time = 0.0
	_greeted = bool(SaveGame.story_get("algorithm_greeted", false))
	_boarded_elapsed = -1.0
	_hide_algorithm_note()
	_elder = null
	_elder_check_left = _rng.randf_range(7.0, 13.0)
	_elder_requested_seat = false
	_elder_seat_offered = false
	_ending = false
	_busy = false
	_greeting_open = false
	_scene_busy = false
	_low_nerves_done = false
	_headphones_done = false
	_chocolate_done = false
	_missed_done = false
	_long_ride_done = false
	_used_pool.clear()
	_used_scenes.clear()
	_npc_cooldown.clear()
	ui.close()
	ui.fade_to(0.0, 0.01)
	GameAudio.duck_dialogue(false)
	GameAudio.start_loop("crowd_murmur_loop")


func detach() -> void:
	_hide_algorithm_note()
	_greeting_open = false
	_elder = null
	game = null
	player = null
	crowd = null
	ride = null


func is_busy() -> bool:
	return _busy or ui.is_open()


func blocks_gameplay() -> bool:
	return _ending or (is_busy() and not _greeting_open)


func is_ending() -> bool:
	return _ending


func _process(delta: float) -> void:
	if game == null or _ending:
		return
	var settled: bool = game.is_player_settled_inside_train()
	_advance_train_dialogue(delta, settled)
	if settled:
		_ride_time += delta
	_bump_cooldown = maxf(0.0, _bump_cooldown - delta)
	_sprint_cooldown = maxf(0.0, _sprint_cooldown - delta)
	if not _long_ride_done and _ride_time >= LONG_RIDE_SECONDS:
		_long_ride_done = true
		_start_long_ride()
	_poll_sprint()
	_poll_bump()


# --- ordinary passengers ---------------------------------------------------

## Nearest active passenger of the requested type, or any passenger when the
## type is not around. Used for every bubble and reaction.
func _nearest_npc(type_hint: String = "") -> Node3D:
	if crowd == null or player == null:
		return null
	if not crowd.has_method("active_npcs"):
		return null
	var list: Array = crowd.call("active_npcs")
	var best: Node3D = null
	var best_distance := INF
	for npc in list:
		if not is_instance_valid(npc):
			continue
		if not type_hint.is_empty() and str(npc.get("npc_type")) != type_hint:
			continue
		var distance := player.global_position.distance_to((npc as Node3D).global_position)
		if distance < best_distance:
			best_distance = distance
			best = npc
	if best == null and not type_hint.is_empty():
		return _nearest_npc("")
	return best


func _speak(text: String, type_hint: String = "crowd", host: Node3D = null, priority := false,
		voice_event := "") -> bool:
	if text.is_empty() or _busy or _ending or ui.is_open():
		return false
	var target := host
	if target == null or not is_instance_valid(target):
		target = _nearest_npc(type_hint)
	if target == null:
		return false
	var now := Time.get_ticks_msec() / 1000.0
	if not priority and (now - float(_npc_cooldown.get(target, -99.0)) < BUBBLE_REPEAT
			or now - _last_voice < VOICE_GAP):
		return false
	if priority:
		for child in target.get_children():
			if child is SpeechBubble:
				child.dismiss()
	_npc_cooldown[target] = now
	_last_voice = now
	SpeechBubble.spawn(target, text)
	if voice_event.is_empty():
		voice_event = _voice_for(type_hint)
	if not voice_event.is_empty():
		GameAudio.play(voice_event, target)
	return true


func _voice_for(type_id: String) -> String:
	match type_id:
		"babushka":
			return "old_woman_sigh"
		"baby":
			return "child_cry_soft"
		"schoolboy":
			return "teen_voice_line"
		"crowd":
			return "crowd_reaction"
	return ""


func _pick_line(type_id: String) -> String:
	var pool: Array = db.npc_pool(type_id)
	if pool.is_empty():
		return ""
	var used: Array = _used_pool.get(type_id, [])
	if used.size() >= pool.size():
		used.clear()
	var index := _rng.randi_range(0, pool.size() - 1)
	var guard := 0
	while index in used and guard < pool.size():
		index = (index + 1) % pool.size()
		guard += 1
	used.append(index)
	_used_pool[type_id] = used
	return str(pool[index])


func _random_pool_line() -> void:
	var types := ["babushka", "schoolboy", "baby", "couple", "crowd"]
	types.shuffle()
	for type_id in types:
		if _nearest_npc(type_id) == null:
			continue
		if _speak(_pick_line(type_id), type_id):
			return


func _start_scene() -> void:
	if _scene_busy or _busy or _ending:
		return
	var scenes: Array = db.scenes()
	if scenes.is_empty():
		return
	var available: Array = []
	for scene in scenes:
		if not _used_scenes.has(str(scene.get("id", ""))):
			available.append(scene)
	if available.is_empty():
		_used_scenes.clear()
		available = scenes
	var scene: Dictionary = available[_rng.randi_range(0, available.size() - 1)]
	_used_scenes.append(str(scene.get("id", "")))
	_scene_busy = true
	for entry in scene.get("lines", []):
		if _busy or _ending:
			break
		var type_id := str(entry.get("speaker", "crowd"))
		var host := _nearest_npc(type_id)
		if host != null:
			_speak(str(entry.get("text", "")), type_id, host)
		await get_tree().create_timer(2.9).timeout
	_scene_busy = false


# --- events from the scene ------------------------------------------------

func on_train_entered() -> void:
	if _boarded_elapsed < 0.0:
		_boarded_elapsed = 0.0


func can_start_scenario() -> bool:
	return not SaveGame.tutorial_active and game != null and not _ending and _greeted \
		and not is_busy() and _boarded_elapsed >= GREETING_DELAY \
		and game.is_player_settled_inside_train()


func _advance_train_dialogue(delta: float, settled: bool) -> void:
	if not settled or SaveGame.tutorial_active:
		if _boarded_elapsed >= 0.0:
			_hide_algorithm_note()
		_boarded_elapsed = -1.0
		_elder = null
		_elder_requested_seat = false
		_elder_seat_offered = false
		return
	on_train_entered()
	_boarded_elapsed = minf(GREETING_DELAY, _boarded_elapsed + delta)
	if _boarded_elapsed < GREETING_DELAY or is_busy():
		return
	if not _greeted:
		var velocity: Vector3 = player.velocity
		var sprinting := Input.is_action_pressed(&"sprint") and Vector2(velocity.x, velocity.z).length() > 1.0
		if not sprinting:
			_greet()
		return
	if game.player_stats.headphones.charge <= 0.0:
		notify_headphones_empty()
	_update_elder_encounter(delta)


func _update_elder_encounter(delta: float) -> void:
	if _elder_seat_offered:
		if not _has_encounter_elder() or _elder.claimed_seat() < 0:
			_elder_seat_offered = false
		elif _elder.is_seated():
			_elder_seat_offered = false
			on_yield_seat(_elder)
	if not game.player_stats.waiting_for_elder:
		return
	_elder_check_left -= delta
	_elder_approach_left -= delta
	if _elder_check_left > 0.0:
		return
	if not _has_encounter_elder() or _elder_approach_left <= 0.0:
		_elder = crowd.seat_request_passenger(player.global_position)
		if _elder == null:
			_elder_check_left = _rng.randf_range(2.0, 4.0)
			return
		_elder_id = _elder.npc_id
		_elder_approach_left = 10.0
	_elder_check_left = 0.35
	var gap := _elder.global_position - player.global_position
	if Vector2(gap.x, gap.z).length() > ELDER_TALK_REACH:
		_elder.approach_for_seat_request(player.global_position)
		return
	if not _elder.can_make_seat_request():
		return
	var sitting: bool = player.is_seated()
	var lines := db.reaction("elder_seat_request" if sitting else "elder_standing_request")
	if lines.is_empty():
		return
	_elder.ask_for_seat(player.global_position)
	if _speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), "babushka", _elder, true, "old_woman_grumble"):
		_elder_requested_seat = true
		game.player_stats.end_intro_composure()
		_toast("Начальная стойкость закончилась", 2.4)


func _has_encounter_elder() -> bool:
	return is_instance_valid(_elder) and _elder.npc_id == _elder_id \
		and _elder.ride_passenger and _elder.is_visible_in_tree()


func can_offer_elder_seat(seat: Dictionary) -> bool:
	return _elder_requested_seat and not _elder_seat_offered and _has_encounter_elder() \
		and not seat.is_empty() and crowd.is_seat_available(seat["sit"]) \
		and _elder.global_position.distance_to(seat["stand"]) < 3.5


func offer_elder_seat(seat: Dictionary) -> void:
	if can_offer_elder_seat(seat) and crowd.offer_train_seat(seat, _elder) != null:
		_elder_requested_seat = false
		_elder_seat_offered = true


func _greet() -> void:
	if game == null or _busy or _greeted or SaveGame.tutorial_active:
		return
	var current_game := game
	_busy = true
	_greeting_open = true
	GameAudio.duck_dialogue(true)
	GameAudio.play("algorithm_voice")
	var lines: Array = []
	for text in db.algorithm("greeting"):
		var line := str(text).replace("{destination_station}", game.destination_station_name())
		lines.append({"speaker": "АЛГОРИТМ", "text": line})
	ui.play_panel(lines, {"reply_speaker": "АЛГОРИТМ"})
	await ui.finished
	if game != current_game:
		return
	_greeting_open = false
	if _ending:
		return
	_greeted = true
	SaveGame.story_set("algorithm_greeted", true)
	_busy = false
	GameAudio.duck_dialogue(false)
	if game.player_stats.headphones.charge <= 0.0:
		notify_headphones_empty()


func on_station_stop(station_name: String, level: int) -> void:
	if _ending:
		return
	_stop_token += 1
	var token := _stop_token
	_show_announcer(_announcer_text(station_name))
	GameAudio.play("announcer_voice")
	_collect_station_shard(station_name)
	if is_instance_valid(game) and not SaveGame.tutorial_active and game.is_destination_station(level):
		for text in db.algorithm("destination_arrival"):
			_algorithm_note(str(text).replace("{destination_station}", station_name), 7.0)
	await get_tree().create_timer(1.1).timeout
	if token != _stop_token or _busy or _ending:
		return
	_random_pool_line()


func on_travel_start(level: int) -> void:
	if _busy or _ending:
		return
	var roll := _rng.randf()
	if roll < 0.4:
		_start_scene()


func on_sprint() -> void:
	if _busy or _ending or _sprint_cooldown > 0.0:
		return
	_sprint_cooldown = SPRINT_COOLDOWN
	var reactions: Dictionary = db.data.get("reactions", {}).get("sprint", {})
	if not reactions is Dictionary:
		return
	var types := reactions.keys()
	types.shuffle()
	for type_id in types:
		var host := _nearest_npc(str(type_id))
		if host == null:
			continue
		var lines: Array = reactions[type_id]
		if lines.is_empty():
			continue
		_speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), str(type_id), host)
		return


func on_bump(npc: Node3D) -> void:
	if _busy or _ending or _bump_cooldown > 0.0 or npc == null:
		return
	_bump_cooldown = BUMP_COOLDOWN
	var type_id := str(npc.get("npc_type"))
	var lines: Array = db.reaction_for("bump", type_id)
	if lines.is_empty():
		lines = db.reaction_for("bump", "crowd")
	if lines.is_empty():
		return
	_speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), type_id, npc)


func on_yield_seat(recipient: Node3D = null) -> void:
	if _busy or _ending:
		return
	var thanks: Array = db.reaction("yield_seat")
	var host := recipient if recipient != null else _nearest_npc("babushka")
	var current_game := game
	if host != null and not thanks.is_empty():
		_speak(str(thanks[_rng.randi_range(0, thanks.size() - 1)]), "babushka", host, true, "old_woman_thanks")
	var approval: Array = db.reaction("yield_approval")
	if not approval.is_empty():
		await get_tree().create_timer(2.4).timeout
		if game != current_game:
			return
		_speak(str(approval[_rng.randi_range(0, approval.size() - 1)]))
	_algorithm_note("Вы уступили место. Зафиксировано. Ваш социальный коэффициент повышен.")


func notify_low_nerves() -> void:
	if _low_nerves_done or _busy or _ending:
		return
	_low_nerves_done = true
	var reactions: Dictionary = db.data.get("reactions", {}).get("low_nerves", {})
	if reactions is Dictionary:
		for type_id in reactions.keys():
			var host := _nearest_npc(str(type_id))
			if host == null:
				continue
			var lines: Array = reactions[type_id]
			if not lines.is_empty():
				_speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), str(type_id), host)
				break
	GameAudio.play("child_silence_reaction")


func notify_headphones_empty() -> void:
	if _headphones_done or not can_start_scenario():
		return
	_headphones_done = true
	var reactions: Dictionary = db.data.get("reactions", {}).get("headphones_empty", {})
	if not reactions is Dictionary:
		return
	for type_id in reactions.keys():
		var host := _nearest_npc(str(type_id))
		if host == null:
			continue
		var lines: Array = reactions[type_id]
		if not lines.is_empty():
			_speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), str(type_id), host)
			break
	_algorithm_note("Ваш заряд наушников на нуле. Рекомендация: слушайте тишину.")


func notify_chocolate() -> void:
	if _chocolate_done or _busy or _ending:
		return
	_chocolate_done = true
	var reactions: Dictionary = db.data.get("reactions", {}).get("chocolate", {})
	if not reactions is Dictionary:
		return
	for type_id in reactions.keys():
		var lines: Array = reactions[type_id]
		var host := _nearest_npc(str(type_id))
		if host == null or lines.is_empty():
			continue
		_speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), str(type_id), host)
		break


func notify_missed_station() -> void:
	if _missed_done or _busy or _ending:
		return
	_missed_done = true
	var reactions: Dictionary = db.data.get("reactions", {}).get("missed_station", {})
	if not reactions is Dictionary:
		return
	for type_id in reactions.keys():
		var lines: Array = reactions[type_id]
		var host := _nearest_npc(str(type_id))
		if host == null or lines.is_empty():
			continue
		_speak(str(lines[_rng.randi_range(0, lines.size() - 1)]), str(type_id), host)
		break


func notify_red_level(stage: int) -> void:
	var lines := db.algorithm("red_level")
	if stage >= 0 and stage < lines.size():
		_algorithm_note(str(lines[stage]))


func notify_mysterious() -> void:
	for text in db.algorithm("mysterious"):
		_algorithm_note(str(text))
		await get_tree().create_timer(3.8).timeout


func show_scenario(number: String, title: String, condition: String, reward: String) -> void:
	_algorithm_note("Сценарий №%s. \"%s\". Условие: %s. Награда: %s." % [number, title, condition, reward])


func show_scenario_result(number: String, success: bool, reward: String) -> void:
	if success:
		_algorithm_note("Сценарий №%s выполнен. %s зачислено. Нервная система признана удовлетворительной." % [number, reward])
	else:
		_algorithm_note("Сценарий №%s не выполнен. Помеха: %s." % [number, reward], 5.0)


func secret_passenger_line(npc: CrowdNPC, text: String) -> bool:
	if not _speak(text, str(npc.npc_type), npc, true):
		return false
	# Put the line between the speakers, below the upper HUD.
	var bubble := npc.get_child(npc.get_child_count() - 1) as SpeechBubble
	bubble.position.y = 1.36
	bubble.position.z = clampf(player.global_position.z - npc.global_position.z, -1.8, 1.8) * 0.33
	return true


func unlock_secret_achievement(id: String) -> void:
	if SaveGame.story_add_achievement(id):
		GameAudio.play("achievement")
		_toast("Секретное достижение · %s" % SECRET_ACHIEVEMENT_TITLES[id], 4.0)


func notify_notebook_disappeared() -> void:
	_toast("Ваше имя было записано", 5.0)


# --- shards and journal ----------------------------------------------------

func _collect_station_shard(station_name: String) -> void:
	var index := db.shard_index_for_station(station_name)
	if index < 0:
		return
	if SaveGame.story_add_shard(index):
		GameAudio.play("achievement")
		var shard: Dictionary = db.shards()[index]
		_toast("Осколок %d / 12 — %s" % [index + 1, str(shard.get("title", ""))])
		if SaveGame.story_shards().size() >= 12:
			SaveGame.story_add_achievement("decipher")


func open_journal() -> void:
	if _busy or _ending or ui.is_open():
		return
	_freeze(true)
	var shards := SaveGame.story_shards()
	var secrets: Array[String] = []
	for id in SECRET_ACHIEVEMENT_TITLES:
		if SaveGame.story_has_achievement(id):
			secrets.append(SECRET_ACHIEVEMENT_TITLES[id])
	ui.show_journal(db.shards(), shards, shards.size(), secrets)
	journal_opened.emit()


func _on_journal_closed() -> void:
	if _ending:
		return
	_freeze(false)


func shards_collected() -> int:
	return SaveGame.story_shards().size()


# --- caption helpers -------------------------------------------------------

func _announcer_text(station_name: String) -> String:
	var lines := db.announcer()
	if lines.is_empty():
		return "Станция " + station_name + "."
	# The station template is the first announcement; the rest are flavour.
	if station_name.is_empty():
		return str(lines[1 % lines.size()])
	return str(lines[0]).replace("{station}", station_name).replace("{static}", "помехи")


func _show_announcer(text: String, seconds := 4.6) -> void:
	if _announcer_label == null:
		return
	_announcer_label.text = text
	if _announcer_tween != null and _announcer_tween.is_valid():
		_announcer_tween.kill()
	_announcer_tween = create_tween()
	_announcer_tween.tween_property(_announcer_label, "modulate:a", 1.0, 0.2)
	_announcer_tween.tween_interval(seconds)
	_announcer_tween.tween_property(_announcer_label, "modulate:a", 0.0, 0.4)


func _hide_algorithm_note() -> void:
	if _algorithm_tween != null and _algorithm_tween.is_valid():
		_algorithm_tween.kill()
	if _algorithm_panel != null:
		_algorithm_panel.modulate.a = 0.0


func _algorithm_note(text: String, seconds := 3.4) -> void:
	if _algorithm_body == null or not can_start_scenario():
		return
	_algorithm_body.text = text
	GameAudio.play("algorithm_voice")
	if _algorithm_tween != null and _algorithm_tween.is_valid():
		_algorithm_tween.kill()
	_algorithm_tween = create_tween()
	_algorithm_tween.tween_property(_algorithm_panel, "modulate:a", 1.0, 0.18)
	_algorithm_tween.tween_interval(seconds)
	_algorithm_tween.tween_property(_algorithm_panel, "modulate:a", 0.0, 0.35)


func _toast(text: String, seconds := 3.2) -> void:
	if _toast_label == null:
		return
	_toast_label.text = text
	if _toast_tween != null and _toast_tween.is_valid():
		_toast_tween.kill()
	_toast_tween = create_tween()
	_toast_tween.tween_property(_toast_label, "modulate:a", 1.0, 0.2)
	_toast_tween.tween_interval(seconds)
	_toast_tween.tween_property(_toast_label, "modulate:a", 0.0, 0.4)


func _start_long_ride() -> void:
	if game != null and game.algorithm_scenarios.request_quake():
		for text in db.algorithm("long_ride"):
			_algorithm_note(str(text), 5.0)


# --- polling for input-driven reactions ------------------------------------

func _poll_sprint() -> void:
	if player == null or _busy or _ending:
		return
	if Input.is_action_pressed("sprint") and Vector2(player.velocity.x, player.velocity.z).length() > 2.0:
		on_sprint()


func _poll_bump() -> void:
	if player == null or _busy or _ending or ui.is_open() or _bump_cooldown > 0.0:
		return
	if Vector2(player.velocity.x, player.velocity.z).length() < 1.2:
		return
	if crowd == null or not crowd.has_method("active_npcs"):
		return
	for npc in crowd.call("active_npcs"):
		if not is_instance_valid(npc):
			continue
		var distance := player.global_position.distance_to((npc as Node3D).global_position)
		if distance < BUMP_RADIUS:
			on_bump(npc)
			return


func _freeze(on: bool) -> void:
	if player == null:
		return
	player.set_physics_process(not on)
	if on:
		player.velocity = Vector3.ZERO


# --- the ending ------------------------------------------------------------

## A normal finish shows the Observer. The complete journal adds the longer
## story sequence before the same reveal.
func on_goal_reached() -> bool:
	if _ending:
		return true
	if game == null or not game._won or SaveGame.tutorial_active:
		return false
	_ending = true
	_busy = true
	_greeting_open = false
	_stop_token += 1
	if _announcer_tween != null and _announcer_tween.is_valid():
		_announcer_tween.kill()
	_announcer_label.modulate.a = 0.0
	_hide_algorithm_note()
	ui.close()
	_freeze(true)
	GameAudio.duck_dialogue(true)
	if SaveGame.story_shards().size() >= 11:
		if SaveGame.story_add_shard(11):
			SaveGame.story_add_achievement("decipher")
			_toast("Осколок 12 / 12 — Станция-призрак")
		_start_final()
	else:
		_start_short_ending()
	return true


func _start_short_ending() -> void:
	var current_game := game
	await _show_observer(false)
	if not is_instance_valid(current_game) or game != current_game:
		return
	_ending = false
	_busy = false
	GameAudio.duck_dialogue(false)
	current_game.show_ride_complete()


func _show_observer(extended: bool) -> void:
	var current_game := game
	current_game.show_observer()
	GameAudio.play("witness_voice")
	var lines := db.witness() + db.observer_reveal() if extended else db.observer_reveal()
	ui.play_panel(lines, {"reply_speaker": "НАБЛЮДАТЕЛЬ"})
	if ui.is_fading():
		ui.fade_to(0.0, 0.6)
	await ui.finished
	if not is_instance_valid(current_game) or game != current_game:
		return
	current_game.set_observer_speaking(false)
	SaveGame.story_set("observer_ending_seen", true)
	SaveGame.story_set("witness_seen", true)
	SaveGame.story_add_achievement("witness")


func _start_final() -> void:
	var current_game := game
	GameAudio.start_loop("crowd_murmur_loop")
	ui.fade_to(1.0, 1.1)
	await get_tree().create_timer(1.2).timeout
	ui.show_decoding(db.decoding())
	await ui.finished
	await get_tree().create_timer(2.0).timeout

	var kurban := db.kurban()
	var lines: Array = kurban.get("lines", [])
	GameAudio.play("algorithm_final")
	ui.play_panel(lines, {"reply_speaker": "АЛГОРИТМ"})
	await ui.finished
	var choice: Dictionary = kurban.get("choice", {})
	ui.show_kurban_choice(choice.get("options", []), str(choice.get("confirm", "Подтвердить курбан")), str(choice.get("prompt", "Экран выбора")))
	await ui.confirmed
	ui.close()
	ui.play_black([{"speaker": "АЛГОРИТМ", "text": str(choice.get("after_confirm", "Заявка принята. Обработка..."))}])
	await ui.finished
	await get_tree().create_timer(0.6).timeout

	ui.play_black(db.ancestors())
	await ui.finished
	await get_tree().create_timer(0.5).timeout

	ui.play_credits(db.credits_lines())
	await ui.finished
	await get_tree().create_timer(3.0).timeout

	await _show_observer(true)
	if not is_instance_valid(current_game) or game != current_game:
		return
	ui.fade_to(1.0, 0.8)
	await get_tree().create_timer(0.8).timeout
	Passage.travel("res://scenes/main.tscn")
	if Passage.busy:
		await Passage.finished
	ui.fade_to(0.0, 0.65)
	_ending = false
	_busy = false
	GameAudio.duck_dialogue(false)
	if is_instance_valid(current_game) and game == current_game:
		current_game.show_ride_complete()


func _unhandled_input(event: InputEvent) -> void:
	if game == null or _ending:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		if (event as InputEventKey).keycode == KEY_J and not ui.is_open():
			get_viewport().set_input_as_handled()
			open_journal()


func _on_line_shown(speaker: String) -> void:
	if _ending and is_instance_valid(game):
		game.set_observer_speaking(speaker == "НАБЛЮДАТЕЛЬ")


func _on_ui_finished() -> void:
	pass


func _on_ui_confirmed() -> void:
	pass
