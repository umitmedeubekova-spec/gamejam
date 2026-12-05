class_name DialogueDatabase
extends RefCounted
## Сценарные тексты лежат отдельно от кода (ТЗ, 10.3). База только читает JSON и
## отдаёт пулы; за «без повторов» и тайминги отвечает DialogueManager.

const DATA_PATH := "res://dialogue/data/lines.json"

var data: Dictionary = {}
var error := ""


func load_data(path: String = DATA_PATH) -> bool:
	error = ""
	data = {}
	if not FileAccess.file_exists(path):
		error = "нет файла " + path
		return false
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		error = "не открывается " + path
		return false
	var parsed = JSON.parse_string(file.get_as_text())
	if not parsed is Dictionary:
		error = "битый JSON " + path
		return false
	data = parsed
	for key in ["npc_pools", "reactions", "scenes", "announcer", "algorithm", "shards"]:
		if not data.has(key):
			error = "в данных нет раздела " + key
			return false
	return true


func npc_pool(type_id: String) -> Array:
	var pools: Dictionary = data.get("npc_pools", {})
	var pool = pools.get(type_id, [])
	return pool if pool is Array else []


func reaction(key: String) -> Array:
	var reactions: Dictionary = data.get("reactions", {})
	var value = reactions.get(key, [])
	if value is Dictionary:
		var flat: Array = []
		for type_id in value.keys():
			for line in value[type_id]:
				flat.append({"speaker": type_id, "text": line})
		return flat
	return value if value is Array else []


func reaction_for(key: String, type_id: String) -> Array:
	var reactions: Dictionary = data.get("reactions", {})
	var value = reactions.get(key, {})
	if value is Dictionary:
		var lines = value.get(type_id, [])
		return lines if lines is Array else []
	return []


func reaction_texts(key: String) -> Array:
	return reaction(key)


func scenes() -> Array:
	var value = data.get("scenes", [])
	return value if value is Array else []


func announcer() -> Array:
	var value = data.get("announcer", [])
	return value if value is Array else []


func destination_station_id() -> StringName:
	var algorithm_data: Dictionary = data.get("algorithm", {})
	return StringName(algorithm_data.get("destination_station_id", "baiqonyr"))


func algorithm(key: String) -> Array:
	var algorithm: Dictionary = data.get("algorithm", {})
	var value = algorithm.get(key, [])
	if value is String:
		return [value]
	return value if value is Array else []


func shards() -> Array:
	var value = data.get("shards", [])
	return value if value is Array else []


func shard_index_for_station(station_name: String) -> int:
	var list := shards()
	for index in list.size():
		var shard: Dictionary = list[index]
		if str(shard.get("station", "")) == station_name:
			return index
	return -1


func decoding() -> Array:
	var value = data.get("decoding", [])
	return value if value is Array else []


func kurban() -> Dictionary:
	var value = data.get("kurban", {})
	return value if value is Dictionary else {}


func ancestors() -> Array:
	var value = data.get("ancestors", [])
	return value if value is Array else []


func witness() -> Array:
	var value = data.get("witness", [])
	return value if value is Array else []


func observer_reveal() -> Array:
	var value = data.get("observer_reveal", [])
	return value if value is Array else []


func credits_lines() -> Array:
	var credits: Dictionary = data.get("credits", {})
	var value = credits.get("lines", [])
	return value if value is Array else []
