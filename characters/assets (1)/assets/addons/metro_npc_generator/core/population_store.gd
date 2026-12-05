class_name MetroPopulation
extends RefCounted
## Compact storage for tens of thousands of NPC records.
##
## Only numeric arrays are kept: no Node2D, no Resource per NPC and no image per
## NPC.  170 000 records occupy a few megabytes.  Appearance is restored from
## (model, skin, upper, lower); the atlas is shared.

const FORMAT_NAME := "metro_npc_population"
const FORMAT_VERSION := 2
const BINARY_MAGIC := "MNPG"
const BINARY_VERSION := 2

var model_ids: PackedStringArray = PackedStringArray()
var model_index: PackedInt32Array = PackedInt32Array()
var skin_index: PackedInt32Array = PackedInt32Array()
var upper_index: PackedInt32Array = PackedInt32Array()
var lower_index: PackedInt32Array = PackedInt32Array()
var variant_id: PackedInt32Array = PackedInt32Array()
var positions: PackedFloat32Array = PackedFloat32Array()
var animation_index: PackedInt32Array = PackedInt32Array()
var direction: PackedByteArray = PackedByteArray()
var seeds: PackedInt32Array = PackedInt32Array()
var animation_lists: Array[PackedStringArray] = []
var seed_value: int = 0


func configure(models: Array[StringName], animations_by_model: Dictionary) -> void:
	model_ids = PackedStringArray()
	animation_lists.clear()
	for model_id in models:
		model_ids.append(String(model_id))
		var names := PackedStringArray()
		names.append_array(animations_by_model.get(model_id, PackedStringArray()))
		animation_lists.append(names)


func size() -> int:
	return model_index.size()


func is_empty() -> bool:
	return model_index.is_empty()


func append_record(
	p_model_index: int,
	p_skin: int,
	p_upper: int,
	p_lower: int,
	p_variant: int,
	p_animation: int,
	p_direction: int,
	p_seed: int
) -> int:
	model_index.append(p_model_index)
	skin_index.append(p_skin)
	upper_index.append(p_upper)
	lower_index.append(p_lower)
	variant_id.append(p_variant)
	positions.append(0.0)
	positions.append(0.0)
	animation_index.append(p_animation)
	direction.append(clampi(p_direction, 0, 3))
	seeds.append(p_seed)
	return model_index.size() - 1


func set_position(index: int, value: Vector2) -> void:
	if index < 0 or index >= size():
		return
	positions[index * 2] = value.x
	positions[index * 2 + 1] = value.y


func get_position(index: int) -> Vector2:
	if index < 0 or index >= size():
		return Vector2.ZERO
	return Vector2(positions[index * 2], positions[index * 2 + 1])


func model_id_at(index: int) -> StringName:
	if index < 0 or index >= size():
		return &""
	var model := model_index[index]
	if model < 0 or model >= model_ids.size():
		return &""
	return StringName(model_ids[model])


func animation_at(index: int) -> StringName:
	if index < 0 or index >= size():
		return &"idle_front"
	var model := model_index[index]
	var anim := animation_index[index]
	if model < 0 or model >= animation_lists.size():
		return &"idle_front"
	var names := animation_lists[model]
	if names.is_empty():
		return &"idle_front"
	return StringName(names[clampi(anim, 0, names.size() - 1)])


func set_animation(index: int, animation: StringName) -> void:
	if index < 0 or index >= size():
		return
	var model := model_index[index]
	if model < 0 or model >= animation_lists.size():
		return
	var names := animation_lists[model]
	var position_in_list := names.find(String(animation))
	if position_in_list >= 0:
		animation_index[index] = position_in_list


func to_data(index: int) -> MetroNpcData:
	var record := MetroNpcData.new()
	record.id = index
	record.uid = "NPC_%06d" % index
	record.model_id = model_id_at(index)
	record.variant_id = variant_id[index]
	record.skin_index = skin_index[index]
	record.upper_index = upper_index[index]
	record.lower_index = lower_index[index]
	record.position = get_position(index)
	record.animation = animation_at(index)
	record.direction = direction[index]
	record.seed_value = seeds[index]
	return record


func to_data_list() -> Array[MetroNpcData]:
	var result: Array[MetroNpcData] = []
	result.resize(size())
	for index in size():
		result[index] = to_data(index)
	return result


func duplicate_key(index: int) -> String:
	return "%s:%d:%d:%d" % [
		model_id_at(index), skin_index[index], upper_index[index], lower_index[index],
	]


# --------------------------------------------------------------------------
# JSON
# --------------------------------------------------------------------------

func to_dictionary() -> Dictionary:
	var records: Array = []
	records.resize(size())
	for index in size():
		records[index] = {
			"id": index,
			"uid": "NPC_%06d" % index,
			"model_id": String(model_id_at(index)),
			"variant_id": variant_id[index],
			"skin_index": skin_index[index],
			"upper_index": upper_index[index],
			"lower_index": lower_index[index],
			"position_x": positions[index * 2],
			"position_y": positions[index * 2 + 1],
			"animation": String(animation_at(index)),
			"direction": int(direction[index]),
			"seed": seeds[index],
		}
	return {
		"format": FORMAT_NAME,
		"version": FORMAT_VERSION,
		"seed": seed_value,
		"count": size(),
		"models": Array(model_ids),
		"records": records,
	}


func save_json(path: String) -> Error:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_string(JSON.stringify(to_dictionary()))
	file.close()
	return OK


static func from_dictionary(data: Dictionary, animations_by_model: Dictionary) -> MetroPopulation:
	var population := MetroPopulation.new()
	population.seed_value = int(data.get("seed", 0))
	var models := PackedStringArray()
	for model_name in data.get("models", []):
		models.append(String(model_name))
	var model_names: Array[StringName] = []
	for model_name in models:
		model_names.append(StringName(model_name))
	population.configure(model_names, animations_by_model)
	var records: Array = data.get("records", [])
	for record in records:
		var model_name := String(record.get("model_id", ""))
		var model_index_value := models.find(model_name)
		if model_index_value < 0:
			model_index_value = 0
		var animation := StringName(record.get("animation", "idle_front"))
		var anim_index_value := 0
		if model_index_value < population.animation_lists.size():
			var found := population.animation_lists[model_index_value].find(String(animation))
			anim_index_value = maxi(found, 0)
		var index := population.append_record(
			model_index_value,
			int(record.get("skin_index", 0)),
			int(record.get("upper_index", 0)),
			int(record.get("lower_index", 0)),
			int(record.get("variant_id", 0)),
			anim_index_value,
			int(record.get("direction", 0)),
			int(record.get("seed", 0))
		)
		population.set_position(index, Vector2(
			float(record.get("position_x", 0.0)),
			float(record.get("position_y", 0.0))
		))
	return population


static func load_json(path: String, animations_by_model: Dictionary) -> MetroPopulation:
	if not FileAccess.file_exists(path):
		return null
	var text := FileAccess.get_file_as_string(path)
	var parsed = JSON.parse_string(text)
	if typeof(parsed) != TYPE_DICTIONARY:
		push_error("MetroPopulation: invalid JSON in %s" % path)
		return null
	if String(parsed.get("format", "")) != FORMAT_NAME:
		push_error("MetroPopulation: unexpected format in %s" % path)
		return null
	if int(parsed.get("version", 0)) > FORMAT_VERSION:
		push_error("MetroPopulation: newer format version %d" % int(parsed.get("version", 0)))
		return null
	return from_dictionary(parsed, animations_by_model)


# --------------------------------------------------------------------------
# Binary (compact format for big populations)
# --------------------------------------------------------------------------

func save_binary(path: String) -> Error:
	var file := FileAccess.open(path, FileAccess.WRITE)
	if file == null:
		return FileAccess.get_open_error()
	file.store_buffer(BINARY_MAGIC.to_ascii_buffer())
	file.store_16(BINARY_VERSION)
	file.store_32(seed_value)
	file.store_16(model_ids.size())
	for model_name in model_ids:
		var bytes := model_name.to_utf8_buffer()
		file.store_16(bytes.size())
		file.store_buffer(bytes)
	for names in animation_lists:
		file.store_16(names.size())
		for animation in names:
			var bytes := animation.to_utf8_buffer()
			file.store_16(bytes.size())
			file.store_buffer(bytes)
	file.store_32(size())
	for index in size():
		file.store_16(model_index[index])
		file.store_16(skin_index[index])
		file.store_16(upper_index[index])
		file.store_16(lower_index[index])
		file.store_32(variant_id[index])
		file.store_float(positions[index * 2])
		file.store_float(positions[index * 2 + 1])
		file.store_16(animation_index[index])
		file.store_8(direction[index] & 0xFF)

		file.store_32(seeds[index])
	file.close()
	return OK


static func load_binary(path: String) -> MetroPopulation:
	if not FileAccess.file_exists(path):
		return null
	var file := FileAccess.open(path, FileAccess.READ)
	if file == null:
		return null
	var magic := file.get_buffer(4).get_string_from_ascii()
	if magic != BINARY_MAGIC:
		push_error("MetroPopulation: bad magic in %s" % path)
		return null
	var version := file.get_16()
	if version > BINARY_VERSION:
		push_error("MetroPopulation: newer binary version %d" % version)
		return null
	var population := MetroPopulation.new()
	population.seed_value = file.get_32()
	var model_count := file.get_16()
	var models: Array[StringName] = []
	var animation_lists: Array[PackedStringArray] = []
	for model in model_count:
		var length := file.get_16()
		var model_name := file.get_buffer(length).get_string_from_utf8()
		models.append(StringName(model_name))
		var animation_count := file.get_16()
		var names := PackedStringArray()
		for animation in animation_count:
			var name_length := file.get_16()
			names.append(file.get_buffer(name_length).get_string_from_utf8())
		animation_lists.append(names)
	population.model_ids = PackedStringArray()
	for model_id in models:
		population.model_ids.append(String(model_id))
	population.animation_lists = animation_lists
	var count := file.get_32()
	for index in count:
		var model := file.get_16()
		var skin := file.get_16()
		var upper := file.get_16()
		var lower := file.get_16()
		var variant := file.get_32()
		var x := file.get_float()
		var y := file.get_float()
		var anim := file.get_16()
		var dir := file.get_8()
		var record_seed := file.get_32()
		var record := population.append_record(model, skin, upper, lower, variant, anim, dir, record_seed)
		population.set_position(record, Vector2(x, y))
	file.close()
	return population
