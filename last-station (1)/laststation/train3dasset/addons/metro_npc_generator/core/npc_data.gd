class_name MetroNpcData
extends Resource
## One generated appearance.  This is plain data: no nodes, textures or images.
## 170 000 records can exist in memory; the manager streams visuals separately.

const DIRECTIONS: PackedStringArray = ["front", "back", "left", "right"]

@export var id: int = 0
@export var uid: String = ""
@export var model_id: StringName = &""
@export var variant_id: int = 0
@export var skin_index: int = 0
@export var upper_index: int = 0
@export var lower_index: int = 0
@export var position: Vector2 = Vector2.ZERO
@export var animation: StringName = &"idle_front"
@export var direction: int = 0
@export var seed_value: int = 0


func setup(
	p_model_id: StringName,
	p_variant_id: int,
	p_skin: int,
	p_upper: int,
	p_lower: int,
	p_id: int = 0,
	p_seed: int = 0
) -> MetroNpcData:
	model_id = p_model_id
	variant_id = p_variant_id
	skin_index = p_skin
	upper_index = p_upper
	lower_index = p_lower
	id = p_id
	uid = "NPC_%06d" % p_id
	seed_value = p_seed
	return self


func unique_key() -> String:
	return "%s:%d:%d:%d" % [model_id, skin_index, upper_index, lower_index]


func direction_name() -> String:
	return DIRECTIONS[clampi(direction, 0, DIRECTIONS.size() - 1)]


func to_dict() -> Dictionary:
	return {
		"id": id,
		"uid": uid,
		"model_id": String(model_id),
		"variant_id": variant_id,
		"skin_index": skin_index,
		"upper_index": upper_index,
		"lower_index": lower_index,
		"position_x": position.x,
		"position_y": position.y,
		"animation": String(animation),
		"direction": direction,
		"seed": seed_value,
	}


static func from_dict(data: Dictionary) -> MetroNpcData:
	var record := MetroNpcData.new()
	record.id = int(data.get("id", 0))
	record.uid = String(data.get("uid", "NPC_%06d" % record.id))
	record.model_id = StringName(data.get("model_id", ""))
	record.variant_id = int(data.get("variant_id", 0))
	record.skin_index = int(data.get("skin_index", 0))
	record.upper_index = int(data.get("upper_index", 0))
	record.lower_index = int(data.get("lower_index", 0))
	record.position = Vector2(
		float(data.get("position_x", 0.0)),
		float(data.get("position_y", 0.0))
	)
	var animation_name := String(data.get("animation", "idle_front"))
	if animation_name.is_empty():
		animation_name = "idle_front"
	record.animation = StringName(animation_name)
	record.direction = int(data.get("direction", 0))
	record.seed_value = int(data.get("seed", 0))
	return record


func clone() -> MetroNpcData:
	return MetroNpcData.from_dict(to_dict())
