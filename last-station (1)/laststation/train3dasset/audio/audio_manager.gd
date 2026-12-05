extends Node
## AmbientEventManager из ТЗ: держит таблицу звуковых событий, следит за
## cooldown, не даёт двум голосам играть одновременно и приглушает окружение
## на время сюжетного диалога.
##
## Реплики в облачках сопровождаются короткими невербальными звуками.
## Сюжетный текст диктора и Алгоритма остаётся в субтитрах.

const EVENTS_PATH := "res://audio/sound_events.json"

var _events: Dictionary = {}
var _cooldown: Dictionary = {}
var _voices: Dictionary = {}
var _loops: Dictionary = {}
var _loop_fades: Dictionary = {}
var _shots: Dictionary = {}
var _streams: Dictionary = {}
var _pitch_rng := RandomNumberGenerator.new()
var _ducked := false
var _duck_tween: Tween
var _duck_db := 0.0
var _stress_db := 0.0
var _muffled := false
var _muffle_db := 0.0
var _muffle_tween: Tween


func _ready() -> void:
	_pitch_rng.randomize()
	_load_events()


func _load_events() -> void:
	_events.clear()
	if not FileAccess.file_exists(EVENTS_PATH):
		push_warning("Sound event table is missing: " + EVENTS_PATH)
		return
	var file := FileAccess.open(EVENTS_PATH, FileAccess.READ)
	if file == null:
		return
	var parsed = JSON.parse_string(file.get_as_text())
	if parsed is Dictionary and parsed.get("events") is Array:
		for entry in parsed["events"]:
			if entry is Dictionary and not str(entry.get("id", "")).is_empty():
				_events[str(entry["id"])] = entry


func has_event(id: String) -> bool:
	return _events.has(id)


func event_count() -> int:
	return _events.size()


## Plays a one-shot cue once per configured cooldown.
func play(id: String, at: Node3D = null) -> bool:
	var entry: Dictionary = _events.get(id, {})
	if entry.is_empty():
		return false
	var now := Time.get_ticks_msec() / 1000.0
	if now < float(_cooldown.get(id, 0.0)):
		return false
	var category := str(entry.get("category", "sfx"))
	var voice := category == "passenger_voice" or category == "dialogue"
	if voice and _voice_is_playing():
		return false
	var stream := _event_stream(entry)
	if stream == null:
		return false
	var player: Node
	if is_instance_valid(at) and at.is_inside_tree():
		var positional := AudioStreamPlayer3D.new()
		positional.unit_size = 5.0
		positional.max_distance = 18.0
		add_child(positional)
		positional.global_position = at.global_position
		player = positional
	else:
		player = AudioStreamPlayer.new()
		add_child(player)
	if entry.get("play_when_paused", false):
		player.process_mode = Node.PROCESS_MODE_ALWAYS
	player.set("stream", stream)
	player.set("bus", _bus_name(str(entry.get("bus", "Master"))))
	player.set("volume_db", float(entry.get("volume_db", 0.0)))
	var spread := float(entry.get("pitch_spread", 0.0))
	if spread > 0.0:
		player.set("pitch_scale", _pitch_rng.randf_range(1.0 - spread, 1.0 + spread))
	_shots[player] = true
	if voice:
		_voices[player] = true
	player.connect("finished", _release_shot.bind(player), CONNECT_ONE_SHOT)
	_cooldown[id] = now + float(entry.get("cooldown", 0.0))
	player.call("play")
	return true


func _release_shot(player: Node) -> void:
	_shots.erase(player)
	_voices.erase(player)
	if is_instance_valid(player):
		player.call("stop")
		player.set("stream", null)
		player.queue_free()


func stop_one_shots() -> void:
	for player in _shots.keys():
		_release_shot(player)
	_cooldown.clear()


func start_loop(id: String, fade_seconds := 0.0) -> bool:
	var entry: Dictionary = _events.get(id, {})
	if entry.is_empty() or not bool(entry.get("loop", false)):
		return false
	var volume := float(entry.get("volume_db", -14.0))
	var player: AudioStreamPlayer = _loops.get(id)
	if is_instance_valid(player):
		if _loop_fades.has(id) and bool(player.get_meta(&"fading_out", false)):
			_fade_loop(id, player, volume, fade_seconds)
		return true
	var stream := _event_stream(entry)
	if stream == null:
		return false
	player = AudioStreamPlayer.new()
	player.stream = stream
	player.bus = _bus_name(str(entry.get("bus", "Ambient")))
	player.volume_db = -55.0 if fade_seconds > 0.0 else volume
	add_child(player)
	_loops[id] = player
	player.play()
	if fade_seconds > 0.0:
		_fade_loop(id, player, volume, fade_seconds)
	return true


func stop_loop(id: String, fade_seconds := 0.0) -> void:
	var player: AudioStreamPlayer = _loops.get(id)
	if not is_instance_valid(player):
		return
	if fade_seconds > 0.0:
		if not bool(player.get_meta(&"fading_out", false)):
			_fade_loop(id, player, -55.0, fade_seconds, true)
	else:
		_cancel_loop_fade(id)
		_release_loop(id, player)


func _fade_loop(id: String, player: AudioStreamPlayer, volume: float, seconds: float,
		fading_out := false) -> void:
	_cancel_loop_fade(id)
	player.set_meta(&"fading_out", fading_out)
	if seconds <= 0.0:
		player.volume_db = volume
		return
	var tween := create_tween()
	_loop_fades[id] = tween
	tween.tween_property(player, "volume_db", volume, seconds)
	tween.tween_callback(func() -> void:
		_loop_fades.erase(id)
		if fading_out:
			_release_loop(id, player))


func _cancel_loop_fade(id: String) -> void:
	var tween: Tween = _loop_fades.get(id)
	if tween != null and tween.is_valid():
		tween.kill()
	_loop_fades.erase(id)


func _release_loop(id: String, player: AudioStreamPlayer) -> void:
	_loops.erase(id)
	player.stop()
	player.stream = null
	player.queue_free()


func is_loop_playing(id: String) -> bool:
	var player: AudioStreamPlayer = _loops.get(id)
	return is_instance_valid(player) and player.playing


## Mutes the surrounding beds while a story dialogue is on screen and brings
## them back afterwards. Dialogue voices themselves are not touched.
func duck_dialogue(enabled: bool) -> void:
	if _ducked == enabled:
		return
	_ducked = enabled
	var target := -14.0 if enabled else 0.0
	var music_target := -20.0 if enabled else 0.0
	if _duck_tween != null and _duck_tween.is_valid():
		_duck_tween.kill()
	_duck_tween = create_tween()
	_duck_tween.set_parallel(true)
	_duck_tween.tween_method(_set_bus_db, _duck_db, target, 0.35)
	_duck_tween.tween_method(_set_bus_db_music, _bus_volume("Music"), music_target, 0.35)


func bus_volume(bus: String) -> float:
	return _bus_volume(bus)


func _bus_volume(bus: String) -> float:
	var index := AudioServer.get_bus_index(bus)
	if index < 0:
		return 0.0
	return AudioServer.get_bus_volume_db(index)


func set_headphone_muffling(enabled: bool) -> void:
	if _muffled == enabled:
		return
	_muffled = enabled
	if _muffle_tween != null and _muffle_tween.is_valid():
		_muffle_tween.kill()
	_muffle_tween = create_tween()
	_muffle_tween.tween_method(_set_muffle_db, _muffle_db, -5.5 if enabled else 0.0, 0.25)


func clear_headphone_muffling() -> void:
	if _muffle_tween != null and _muffle_tween.is_valid():
		_muffle_tween.kill()
	_muffled = false
	_set_muffle_db(0.0)


func _set_muffle_db(value: float) -> void:
	_muffle_db = value
	_set_bus_db(_duck_db)


func set_stress_gain(value: float) -> void:
	if not is_equal_approx(value, _stress_db):
		_stress_db = value
		_set_bus_db(_duck_db)


func _set_bus_db(value: float) -> void:
	_duck_db = value
	for bus in ["Ambient", "PassengerVoices"]:
		var index := AudioServer.get_bus_index(bus)
		if index >= 0:
			AudioServer.set_bus_volume_db(index, value + _stress_db + _muffle_db)


func _set_bus_db_music(value: float) -> void:
	var index := AudioServer.get_bus_index("Music")
	if index >= 0:
		AudioServer.set_bus_volume_db(index, value)


func _bus_name(requested: String) -> String:
	return requested if AudioServer.get_bus_index(requested) >= 0 else "Master"


func _event_stream(entry: Dictionary) -> AudioStream:
	var path := str(entry.get("audio", ""))
	if path.is_empty():
		return null
	var looped := bool(entry.get("loop", false))
	var key := path + ("#loop" if looped else "")
	if _streams.has(key):
		return _streams[key]
	if not ResourceLoader.exists(path):
		return null
	var stream := load(path) as AudioStream
	if stream == null:
		return null
	if looped:
		stream = stream.duplicate() as AudioStream
		if stream is AudioStreamWAV:
			stream.loop_mode = AudioStreamWAV.LOOP_FORWARD
			stream.loop_end = roundi(stream.get_length() * stream.mix_rate)
		elif stream is AudioStreamOggVorbis:
			stream.loop = true
	_streams[key] = stream
	return stream


func _voice_is_playing() -> bool:
	for player in _voices.keys():
		if not is_instance_valid(player) or not bool(player.get("playing")):
			_voices.erase(player)
	return not _voices.is_empty()
