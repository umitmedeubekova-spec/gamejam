extends Node
## AmbientEventManager из ТЗ: держит таблицу звуковых событий, следит за
## cooldown, не даёт двум голосам играть одновременно и приглушает окружение
## на время сюжетного диалога.
##
## Голосовых записей в проекте пока нет: событие с пустым audio или отсутствующим
## файлом молча пропускается, текст при этом показывается облачком/субтитром.

const EVENTS_PATH := "res://audio/sound_events.json"

var _events: Dictionary = {}
var _cooldown: Dictionary = {}
var _voices: Dictionary = {}
var _loops: Dictionary = {}
var _ducked := false
var _duck_tween: Tween
var _duck_db := 0.0
var _stress_db := 0.0


func _ready() -> void:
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


## Plays a one-shot event. Returns false when the event is unknown, cooling down,
## silent (no recorded audio yet) or another voice is already speaking.
func play(id: String, at: Node3D = null) -> bool:
	var entry: Dictionary = _events.get(id, {})
	if entry.is_empty():
		return false
	var now := Time.get_ticks_msec() / 1000.0
	if now < float(_cooldown.get(id, 0.0)):
		return false
	_cooldown[id] = now + float(entry.get("cooldown", 0.0))
	var category := str(entry.get("category", "sfx"))
	if category == "passenger_voice" or category == "dialogue":
		if _voice_is_playing():
			return false
	var path := str(entry.get("audio", ""))
	if path.is_empty() or not ResourceLoader.exists(path):
		return false
	var stream := _load_stream(path, false)
	if stream == null:
		return false
	var player: Node
	if at != null:
		var positional := AudioStreamPlayer3D.new()
		positional.global_position = at.global_position
		positional.max_distance = 18.0
		player = positional
	else:
		player = AudioStreamPlayer.new()
	player.set("stream", stream)
	player.set("bus", _bus_name(str(entry.get("bus", "Master"))))
	player.set("volume_db", float(entry.get("volume_db", 0.0)))
	add_child(player)
	player.connect("finished", player.queue_free)
	player.call("play")
	if category == "passenger_voice" or category == "dialogue":
		_voices[player] = true
	return true


func start_loop(id: String) -> bool:
	if _loops.has(id):
		return true
	var entry: Dictionary = _events.get(id, {})
	if entry.is_empty() or not bool(entry.get("loop", false)):
		return false
	var path := str(entry.get("audio", ""))
	if path.is_empty() or not ResourceLoader.exists(path):
		return false
	var stream := _load_stream(path, true)
	if stream == null:
		return false
	var player := AudioStreamPlayer.new()
	player.stream = stream
	player.bus = _bus_name(str(entry.get("bus", "Ambient")))
	player.volume_db = float(entry.get("volume_db", -14.0))
	add_child(player)
	player.play()
	_loops[id] = player
	return true


func stop_loop(id: String) -> void:
	var player: AudioStreamPlayer = _loops.get(id)
	if is_instance_valid(player):
		player.stop()
		player.stream = null
		player.queue_free()
	_loops.erase(id)


func is_loop_playing(id: String) -> bool:
	var player: Node = _loops.get(id)
	return player != null and is_instance_valid(player) and bool(player.get("playing"))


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


func set_stress_gain(value: float) -> void:
	if not is_equal_approx(value, _stress_db):
		_stress_db = value
		_set_bus_db(_duck_db)


func _set_bus_db(value: float) -> void:
	_duck_db = value
	for bus in ["Ambient", "PassengerVoices"]:
		var index := AudioServer.get_bus_index(bus)
		if index >= 0:
			AudioServer.set_bus_volume_db(index, value + _stress_db)


func _set_bus_db_music(value: float) -> void:
	var index := AudioServer.get_bus_index("Music")
	if index >= 0:
		AudioServer.set_bus_volume_db(index, value)


func _bus_name(requested: String) -> String:
	return requested if AudioServer.get_bus_index(requested) >= 0 else "Master"


func _load_stream(path: String, looped: bool) -> AudioStream:
	var loaded := load(path)
	if loaded == null:
		return null
	var stream := loaded.duplicate() as AudioStream
	if looped and stream != null:
		stream.set("loop", true)
	return stream


func _voice_is_playing() -> bool:
	for player in _voices.keys():
		if not is_instance_valid(player) or not bool(player.get("playing")):
			_voices.erase(player)
	return not _voices.is_empty()
