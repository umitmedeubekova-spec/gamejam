class_name GeneratedCrowd
extends Node3D
## Generates a small metro population from the six original character packs and
## renders it as six MultiMesh billboard batches.
##
## Uniqueness is the (model, skin, upper, lower) tuple.  The six models have
## 10 x 20 x 20 = 4,000 combinations each, so the requested characters are
## distributed without replacement and are guaranteed unique.
##
## Placement:
##   - spaced seats on the far train bench and the station ring benches get a
##     seated passenger; the near train bench is left clear because it is the
##     ghosted cutaway in front of the camera;
##   - seats within arm's reach of the player's spawn are left free for the
##     player's own F/sit action;
##   - the remaining passengers use validated platform or train positions;
##   - walkers stay inside clear longitudinal lanes, so they cannot walk into a
##     pillar or wall.
##
## Animation:
##   - seated passengers use sit_<direction> and never update on the CPU;
##   - standing passengers use idle_<direction> and never update on the CPU;
##   - walkers use walk_<direction> only while moving and idle_<direction> while
##     paused at the end of a lane.  Frames are selected on the GPU from TIME.
##
## The shader reads COLOR.rgb as the three palette indices, COLOR.a as the first
## atlas column, and INSTANCE_CUSTOM as (row, frame count, phase, fps).

const CROWD_SHADER := preload("res://characters/generated/crowd_billboard.gdshader")
const PALETTE_SET := preload("res://characters/generated/palette_set.gd")

const MODEL_SPECS: Array[Dictionary] = [
	{
		"id": "babushka",
		"frames": "res://assets/characters/babushka/babushka_frames.tres",
		"mask": "res://characters/generated/masks/babushka_mask.png",
		"skin_base": "#CE9C75",
		"upper_base": "#B68B42",
		"lower_base": "#705044",
	},
	{
		"id": "baby",
		"frames": "res://assets/characters/baby/baby_frames.tres",
		"mask": "res://characters/generated/masks/baby_mask.png",
		"skin_base": "#CE9C75",
		"upper_base": "#933F4B",
		"lower_base": "#715056",
	},
	{
		"id": "couple",
		"frames": "res://assets/characters/couple/couple_frames.tres",
		"mask": "res://characters/generated/masks/couple_mask.png",
		"skin_base": "#CE9C75",
		"upper_base": "#933F4B",
		"lower_base": "#4E3B47",
	},
	{
		"id": "crowd",
		"frames": "res://assets/characters/crowd/crowd_frames.tres",
		"mask": "res://characters/generated/masks/crowd_mask.png",
		"skin_base": "#CE9C75",
		"upper_base": "#C5AC87",
		"lower_base": "#57404A",
	},
	{
		"id": "schoolboy",
		"frames": "res://assets/characters/schoolboy/schoolboy_frames.tres",
		"mask": "res://characters/generated/masks/schoolboy_mask.png",
		"skin_base": "#CE9C75",
		"upper_base": "#54777B",
		"lower_base": "#4E3B47",
	},
	{
		"id": "student",
		"frames": "res://assets/characters/student/student_frames.tres",
		"mask": "res://characters/generated/masks/student_mask.png",
		"skin_base": "#CE9C75",
		"upper_base": "#C66B50",
		"lower_base": "#405A61",
	},
]

const SKIN_COUNT := 10
const UPPER_COUNT := 20
const LOWER_COUNT := 20
const VARIANTS_PER_MODEL := SKIN_COUNT * UPPER_COUNT * LOWER_COUNT
const DIRECTIONS := ["front", "back", "left", "right"]
## The student pack has no sit rows, so it gets a smaller share.
const MODEL_WEIGHTS := [1.0, 1.0, 1.0, 1.0, 1.0, 0.5]
const PLATFORM_GRID_STEP := 0.26
const TRAIN_GRID_STEP := 0.26
## Leave the benches around the player's spawn free, otherwise every nearby
## seat would be occupied and the player's F/sit action would have nowhere to go.
const PLAYER_SEAT_CLEARANCE := 1.10
## A cushion is only 0.48 m from the next one, while an adult sprite is about
## 0.55-1.1 m wide.  Occupying adjacent cushions makes the sprites merge and
## z-fight on the same plane, so seats need visible space around them.
const SEAT_MIN_SPACING := 0.92
## Every idle/walk cell has 5 transparent rows under the shoes.  Sampling starts
## at the row that contains the lowest opaque pixel, so the crop keeps the feet
## on the floor without pushing any pixel through it.
const CELL_SIZE_PX := 64.0
const VISIBLE_BOTTOM_PX := 59.0

@export var character_count: int = 96
@export var platform_walkers: int = 8
@export var train_walkers: int = 6
@export var seed_value: int = 20261129
@export var simulate_hz: float = 15.0
@export var sprite_height: float = 1.7
@export var sprite_scale_min: float = 0.98
@export var sprite_scale_max: float = 1.14
@export var debug_print: bool = true

## Public records are used by the headless check and by anyone who wants to
## inspect the generated population.
var records: Array[Dictionary] = []
var stats: Dictionary = {}

## Every train cushion and station ring-bench marker, in the order seats are
## assigned.  Exposed for the headless check and for debugging.
var seat_anchors: Array[Dictionary] = []
var _models: Array[Dictionary] = []
var _batches: Array[Dictionary] = []
var _walkers: PackedInt32Array = PackedInt32Array()
var _train_seats: Array[Dictionary] = []
var _station_seats: Array[Dictionary] = []
var _palette_manager: MetroPaletteManager
var _mesh: ArrayMesh
var _rng := RandomNumberGenerator.new()
var _space: PhysicsDirectSpaceState3D
var _camera: Camera3D
var _player: CharacterBody3D
var _station: Node3D
var _train: Node3D
var _station_x := -5.665
var _train_x := 0.0
var _floor_y := 1.10
var _car_centres: Array[float] = [30.3, 10.1, -10.1, -30.3]
var _sim_accum := 0.0
var _spawn_failures := 0
var _generation_ms := 0.0
var _seated := 0


## Called by game.gd after it has scanned the model for cushion and ring-bench
## anchors.  Both arrays use the game's seat dictionaries: sit/stand positions,
## a back flag, and (for station seats) a side flag.
func set_seats(train_seats: Array[Dictionary], station_seats: Array[Dictionary]) -> void:
	_train_seats = train_seats
	_station_seats = station_seats


func setup(camera: Camera3D, player: CharacterBody3D, station: Node3D, train: Node3D) -> void:
	_camera = camera
	_player = player
	_station = station
	_train = train
	if _station != null:
		_station_x = _station.global_position.x
		_floor_y = _station.global_position.y
	if _train != null:
		_train_x = _train.global_position.x
		for i in _car_centres.size():
			_car_centres[i] = _train.global_position.z + [30.3, 10.1, -10.1, -30.3][i]
	_space = get_world_3d().direct_space_state


func populate() -> void:
	clear()
	var started := Time.get_ticks_usec()
	_rng.seed = seed_value
	_space = get_world_3d().direct_space_state
	_palette_manager = MetroPaletteManager.new(PALETTE_SET.make_default())
	_load_models()
	if _models.is_empty():
		push_error("GeneratedCrowd: no character model could be loaded")
		return
	character_count = clampi(character_count, 0, _models.size() * VARIANTS_PER_MODEL)
	_mesh = _build_mesh()
	_generate_records()
	_shuffle_records()
	_assign_positions()
	_build_batches()
	_generation_ms = (Time.get_ticks_usec() - started) / 1000.0
	_collect_stats()
	if debug_print:
		print("GeneratedCrowd: %d unique characters across %d models in %.1f ms  %s" % [
			records.size(), _batches.size(), _generation_ms, stats])


func clear() -> void:
	for batch in _batches:
		var node: Node = batch.get("node", null)
		if node != null and is_instance_valid(node):
			node.queue_free()
	_batches.clear()
	records.clear()
	_walkers = PackedInt32Array()
	seat_anchors.clear()
	_seated = 0
	stats.clear()


func get_stats() -> Dictionary:
	return stats.duplicate()


func _load_models() -> void:
	_models.clear()
	for spec in MODEL_SPECS:
		var frames: SpriteFrames = load(spec["frames"]) as SpriteFrames
		var mask: Texture2D = load(spec["mask"]) as Texture2D
		if frames == null or mask == null:
			push_warning("GeneratedCrowd: cannot load %s" % spec["id"])
			continue
		var atlas_info := _atlas_info(frames)
		if atlas_info.is_empty():
			push_warning("GeneratedCrowd: %s has no atlas frame" % spec["id"])
			continue
		var animations := _collect_animations(frames, atlas_info["cell"])
		if not animations.has("idle_front") or not animations.has("walk_front"):
			push_warning("GeneratedCrowd: %s has no idle/walk rows" % spec["id"])
			continue
		var material := ShaderMaterial.new()
		material.shader = CROWD_SHADER
		material.set_shader_parameter("atlas_tex", atlas_info["atlas"])
		material.set_shader_parameter("mask_tex", mask)
		material.set_shader_parameter("palette_tex", _palette_manager.texture)
		material.set_shader_parameter("cell_size", Vector2(atlas_info["cell"]))
		material.set_shader_parameter("atlas_size", Vector2(atlas_info["atlas_size"]))
		material.set_shader_parameter("skin_base", _to_vec3(Color(spec["skin_base"])))
		material.set_shader_parameter("upper_base", _to_vec3(Color(spec["upper_base"])))
		material.set_shader_parameter("lower_base", _to_vec3(Color(spec["lower_base"])))
		material.set_shader_parameter("color_strength", 1.0)
		_models.append({
			"id": spec["id"],
			"frames": frames,
			"atlas": atlas_info["atlas"],
			"atlas_size": atlas_info["atlas_size"],
			"cell": atlas_info["cell"],
			"animations": animations,
			"material": material,
		})


func _atlas_info(frames: SpriteFrames) -> Dictionary:
	for animation in frames.get_animation_names():
		if frames.get_frame_count(animation) <= 0:
			continue
		var texture := frames.get_frame_texture(animation, 0) as AtlasTexture
		if texture != null and texture.atlas != null:
			return {
				"atlas": texture.atlas,
				"cell": texture.region.size,
				"atlas_size": texture.atlas.get_size(),
			}
	return {}


func _collect_animations(frames: SpriteFrames, cell: Vector2) -> Dictionary:
	var result := {}
	for state in ["idle", "walk", "sit"]:
		for direction in DIRECTIONS:
			var clip := StringName("%s_%s" % [state, direction])
			if not frames.has_animation(clip):
				continue
			var info := _clip_info(frames, clip, cell)
			if not info.is_empty():
				result["%s_%s" % [state, direction]] = info
	# Keep every model renderable even if one direction is missing.  Sit rows do
	# not get fallbacks here; a model without them is simply never seated.
	if not result.has("idle_front") and not result.is_empty():
		var first: Dictionary = result.values()[0]
		result["idle_front"] = first
	if not result.has("walk_front") and not result.is_empty():
		var first: Dictionary = result.values()[0]
		result["walk_front"] = first
	return result


func _clip_info(frames: SpriteFrames, clip: StringName, cell: Vector2) -> Dictionary:
	var count := frames.get_frame_count(clip)
	if count <= 0:
		return {}
	var texture := frames.get_frame_texture(clip, 0) as AtlasTexture
	if texture == null:
		return {}
	var region := texture.region
	return {
		"row": int(region.position.y / maxf(cell.y, 1.0)),
		"col": int(region.position.x / maxf(cell.x, 1.0)),
		"frames": count,
		"fps": maxf(frames.get_animation_speed(clip), 0.1),
	}


func _build_mesh() -> ArrayMesh:
	var half := sprite_height * 0.5
	var bottom_uv := VISIBLE_BOTTOM_PX / CELL_SIZE_PX
	var visible_height := sprite_height * bottom_uv
	var vertices := PackedVector3Array([
		Vector3(0.0, 0.0, -half),
		Vector3(0.0, 0.0, half),
		Vector3(0.0, visible_height, -half),
		Vector3(0.0, visible_height, half),
	])
	var uvs := PackedVector2Array([
		Vector2(1.0, bottom_uv), Vector2(0.0, bottom_uv),
		Vector2(1.0, 0.0), Vector2(0.0, 0.0),
	])
	var normals := PackedVector3Array([
		Vector3.RIGHT, Vector3.RIGHT, Vector3.RIGHT, Vector3.RIGHT,
	])
	var indices := PackedInt32Array([0, 2, 1, 2, 3, 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = vertices
	arrays[Mesh.ARRAY_TEX_UV] = uvs
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = indices
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	return mesh


func _generate_records() -> void:
	records.clear()
	records.resize(character_count)
	var targets := _distribute_weighted(character_count, _models.size())
	for model_index in _models.size():
		var variants := PackedInt32Array()
		variants.resize(VARIANTS_PER_MODEL)
		for i in VARIANTS_PER_MODEL:
			variants[i] = i
		_shuffle(variants)
		var base := _target_offset(targets, model_index)
		for offset in targets[model_index]:
			var variant := variants[offset]
			var lower := variant % LOWER_COUNT
			var upper := (variant / LOWER_COUNT) % UPPER_COUNT
			var skin := variant / (UPPER_COUNT * LOWER_COUNT)
			records[base + offset] = {
				"model_index": model_index,
				"model_id": _models[model_index]["id"],
				"variant": variant,
				"skin": skin,
				"upper": upper,
				"lower": lower,
				"scale": _rng.randf_range(sprite_scale_min, sprite_scale_max),
				"phase": _rng.randf(),
				"state": "idle",
				"direction": _rng.randi_range(0, 3),
				"position": Vector3.ZERO,
				"spawn_position": Vector3.ZERO,
				"zone": "",
				"seat_index": -1,
				"seat_zone": "",
				"lane_min": 0.0,
				"lane_max": 0.0,
				"target_z": 0.0,
				"speed": _rng.randf_range(0.35, 0.7),
				"pause_left": 0.0,
				"batch": -1,
				"slot": -1,
			}


func _target_offset(targets: Array[int], model_index: int) -> int:
	var offset := 0
	for i in model_index:
		offset += targets[i]
	return offset


func _shuffle_records() -> void:
	for index in range(records.size() - 1, 0, -1):
		var swap_with := _rng.randi_range(0, index)
		var temporary: Dictionary = records[index]
		records[index] = records[swap_with]
		records[swap_with] = temporary


func _assign_positions() -> void:
	_walkers = PackedInt32Array()
	var seated_flags := PackedByteArray()
	seated_flags.resize(records.size())
	seated_flags.fill(0)
	_assign_seats(seated_flags)
	var available := PackedInt32Array()
	for index in records.size():
		if seated_flags[index] == 0:
			available.append(index)
	var cursor := 0
	cursor = _assign_platform_walkers(available, cursor)
	cursor = _assign_train_walkers(available, cursor)
	_assign_standers(available, cursor)


## Fills spaced, unreserved seats with passengers whose model has a matching
## sit row.  The player's nearby seats stay empty so F still works.
func _assign_seats(seated_flags: PackedByteArray) -> void:
	seat_anchors.clear()
	for index in _train_seats.size():
		var seat: Dictionary = _train_seats[index]
		# The near bench is the ghosted cutaway between the camera and the player.
		# Seating there draws opaque bodies through that geometry and hides the
		# player, so only the far bench is populated.
		if bool(seat.get("back", false)):
			continue
		if _seat_reserved(seat) or not _seat_has_room(seat):
			continue
		seat_anchors.append({
			"sit": _staggered_seat_position(_seated_floor_position(seat["sit"])),
			"back": bool(seat.get("back", false)),
			"side": 0,
			"zone": "train_seat",
		})
	for index in _station_seats.size():
		var seat: Dictionary = _station_seats[index]
		if _seat_reserved(seat) or not _seat_has_room(seat):
			continue
		seat_anchors.append({
			"sit": _staggered_seat_position(_seated_floor_position(seat["sit"])),
			"back": bool(seat.get("back", false)),
			"side": int(seat.get("side", 0)),
			"zone": "station_seat",
		})

	var made := 0
	for record_index in records.size():
		if made >= seat_anchors.size():
			break
		var record: Dictionary = records[record_index]
		if not _can_sit_record(record):
			continue
		var seat: Dictionary = seat_anchors[made]
		var direction := _sit_direction(record, seat)
		if direction < 0:
			continue
		record["state"] = "sit"
		record["zone"] = seat["zone"]
		record["seat_index"] = made
		record["seat_zone"] = seat["zone"]
		record["position"] = seat["sit"]
		record["spawn_position"] = seat["sit"]
		record["direction"] = direction
		records[record_index] = record
		seated_flags[record_index] = 1
		made += 1
	_seated = made


func _can_sit_record(record: Dictionary) -> bool:
	var animations: Dictionary = _models[record["model_index"]]["animations"]
	for direction in DIRECTIONS:
		if animations.has("sit_%s" % direction):
			return true
	return false


## Pick a sit row that matches the bench.  Train cushions only need front/back;
## the station ring also has left/right rows on the babushka sheet.  Models
## without a side sit row fall back to their front/back row.
func _sit_direction(record: Dictionary, seat: Dictionary) -> int:
	var animations: Dictionary = _models[record["model_index"]]["animations"]
	var candidates: Array[int] = []
	var side: int = int(seat.get("side", 0))
	if side > 0:
		candidates.append(3)
	elif side < 0:
		candidates.append(2)
	candidates.append(1 if bool(seat.get("back", false)) else 0)
	candidates.append(0)
	candidates.append(1)
	for direction in candidates:
		if animations.has("sit_%s" % DIRECTIONS[direction]):
			return direction
	return -1


func _seat_reserved(seat: Dictionary) -> bool:
	if _player == null:
		return false
	var sit: Vector3 = seat["sit"]
	var player_position := _player.global_position
	return Vector2(sit.x - player_position.x, sit.z - player_position.z).length() \
			< PLAYER_SEAT_CLEARANCE


## Reject a seat that would share screen space with an already chosen one.  The
## check is in the horizontal plane because every billboard is parallel to the
## train wall and overlaps are what make neighbouring passengers merge.
func _seat_has_room(seat: Dictionary) -> bool:
	var sit: Vector3 = seat["sit"]
	for chosen in seat_anchors:
		var other: Vector3 = chosen["sit"]
		if Vector2(sit.x - other.x, sit.z - other.z).length() < SEAT_MIN_SPACING:
			return false
	return true


## Station ring markers sit on the plinth (about 0.27 m above the floor), while
## the billboard's seated frame is anchored at the feet.  Putting the sprite at
## the marker height made those passengers float above the floor.
func _seated_floor_position(sit: Vector3) -> Vector3:
	return Vector3(sit.x, _floor_y, sit.z)


## Every bench billboard would otherwise sit on one exact depth plane.  When two
## seated sprites overlap on screen, equal-depth pixels are resolved in draw
## order and one body can erase the other.  A 1.2 cm alternating lean is below
## perception at this camera distance but gives each body a stable depth.
func _staggered_seat_position(sit: Vector3) -> Vector3:
	var lean := float(seat_anchors.size() % 3 - 1) * 0.012
	return sit + Vector3(lean, 0.0, 0.0)


func _assign_platform_walkers(available: PackedInt32Array, cursor: int) -> int:
	var lane_left := _station_x - 2.75
	var lane_right := _station_x + 2.35
	var count := mini(platform_walkers, maxi(0, available.size() - cursor))
	var made := 0
	var attempt := 0
	while made < count and attempt < maxi(count * 60, 1):
		attempt += 1
		var z := _rng.randf_range(-33.0, 33.0)
		var lane_x := lane_left if (made % 2 == 0) else lane_right
		lane_x += _rng.randf_range(-0.10, 0.10)
		var hit := _floor_hit(lane_x, z)
		if not _valid_floor(hit) or not _clear_at(lane_x, z):
			continue
		var record_index: int = available[cursor]
		var record: Dictionary = records[record_index]
		record["state"] = "walk"
		record["zone"] = "platform"
		record["position"] = Vector3(lane_x, _floor_y, z)
		record["spawn_position"] = record["position"]
		record["lane_min"] = -33.0
		record["lane_max"] = 33.0
		record["direction"] = 2 if _rng.randf() < 0.5 else 3
		record["target_z"] = clampf(z + (-1.0 if record["direction"] == 3 else 1.0) * _rng.randf_range(2.0, 8.0), -33.0, 33.0)
		records[record_index] = record
		_walkers.append(record_index)
		cursor += 1
		made += 1
	_spawn_failures += count - made
	return cursor


func _assign_train_walkers(available: PackedInt32Array, cursor: int) -> int:
	var count := mini(train_walkers, maxi(0, available.size() - cursor))
	var made := 0
	var attempt := 0
	while made < count and attempt < maxi(count * 80, 1):
		attempt += 1
		var car_z := _car_centres[made % _car_centres.size()]
		var lane_x := _train_x + (-0.16 if (made % 2 == 0) else 0.16)
		var lane_bounds := _static_lane_bounds(lane_x, car_z, car_z - 5.4, car_z + 5.4)
		if lane_bounds.y - lane_bounds.x < 0.8:
			continue
		var z := _rng.randf_range(lane_bounds.x + 0.15, lane_bounds.y - 0.15)
		var hit := _floor_hit(lane_x, z)
		if not _valid_floor(hit) or not _clear_at(lane_x, z):
			continue
		var record_index: int = available[cursor]
		var record: Dictionary = records[record_index]
		record["state"] = "walk"
		record["zone"] = "train"
		record["position"] = Vector3(lane_x, _floor_y, z)
		record["spawn_position"] = record["position"]
		record["lane_min"] = lane_bounds.x
		record["lane_max"] = lane_bounds.y
		record["direction"] = 2 if _rng.randf() < 0.5 else 3
		record["target_z"] = clampf(z + (-1.0 if record["direction"] == 3 else 1.0) * _rng.randf_range(1.5, 5.0), record["lane_min"], record["lane_max"])
		records[record_index] = record
		_walkers.append(record_index)
		cursor += 1
		made += 1
	_spawn_failures += count - made
	return cursor


func _assign_standers(available: PackedInt32Array, cursor: int, count: int = -1) -> void:
	var remaining: int
	if count < 0:
		remaining = maxi(0, available.size() - cursor)
	else:
		remaining = mini(count, maxi(0, available.size() - cursor))
	if remaining <= 0:
		return
	var train_candidates := _train_candidates()
	var platform_candidates := _platform_candidates()
	var train_target := mini(int(round(remaining * 0.075)), train_candidates.size())
	var platform_target := mini(remaining - train_target, platform_candidates.size())
	var made := 0
	for i in train_target:
		var point: Vector3 = train_candidates[i]
		_make_stander(records[available[cursor]], point, "train")
		cursor += 1
		made += 1
	for i in platform_target:
		var point: Vector3 = platform_candidates[i]
		_make_stander(records[available[cursor]], point, "platform")
		cursor += 1
		made += 1
	# If the validated grid was short, fill the rest from the platform candidates
	# again; the character tuple remains unique even if two bodies share a spot.
	var fallback := _fallback_points(platform_candidates)
	while made < remaining:
		var point: Vector3 = fallback[made % fallback.size()]
		_make_stander(records[available[cursor]], point, "platform")
		cursor += 1
		made += 1
		_spawn_failures += 1


func _make_stander(record: Dictionary, point: Vector3, zone: String) -> void:
	record["state"] = "idle"
	record["zone"] = zone
	record["seat_index"] = -1
	record["seat_zone"] = ""
	record["position"] = point
	record["spawn_position"] = point
	record["direction"] = _rng.randi_range(0, 3)


func _platform_candidates() -> Array[Vector3]:
	var result: Array[Vector3] = []
	var x := _station_x - 3.35
	while x <= _station_x + 3.35:
		var z := -33.5
		while z <= 33.5:
			var px := x + _rng.randf_range(-0.08, 0.08)
			var pz := z + _rng.randf_range(-0.08, 0.08)
			var hit := _floor_hit(px, pz)
			if _valid_floor(hit) and _clear_at(px, pz):
				result.append(Vector3(px, _floor_y, pz))
			z += PLATFORM_GRID_STEP
		x += PLATFORM_GRID_STEP
	_shuffle_points(result)
	return result


func _train_candidates() -> Array[Vector3]:
	var result: Array[Vector3] = []
	for car_z in _car_centres:
		for lane in [-0.30, 0.0, 0.30]:
			var lane_offset: float = lane
			var z := car_z - 5.8
			while z <= car_z + 5.8:
				var px: float = _train_x + lane_offset + _rng.randf_range(-0.05, 0.05)
				var pz := z + _rng.randf_range(-0.05, 0.05)
				var hit := _floor_hit(px, pz)
				if _valid_floor(hit) and _clear_at(px, pz):
					result.append(Vector3(px, _floor_y, pz))
				z += TRAIN_GRID_STEP
	_shuffle_points(result)
	return result


func _fallback_points(candidates: Array[Vector3]) -> Array[Vector3]:
	if not candidates.is_empty():
		return candidates
	# The platform should always have safe cells, but keep a deterministic
	# fallback so a changed map cannot crash the generator.
	var result: Array[Vector3] = []
	for i in 64:
		var x := _station_x + _rng.randf_range(-2.0, 2.0)
		var z := _rng.randf_range(-30.0, 30.0)
		result.append(Vector3(x, _floor_y, z))
	return result


func _static_lane_bounds(x: float, centre: float, z_min: float, z_max: float) -> Vector2:
	var low := centre
	var high := centre
	while low > z_min + 0.15 and _static_clear_at(x, low - 0.15):
		low -= 0.15
	while high < z_max - 0.15 and _static_clear_at(x, high + 0.15):
		high += 0.15
	return Vector2(low, high)


func _floor_hit(x: float, z: float) -> Dictionary:
	var from := Vector3(x, _floor_y + 1.4, z)
	var to := Vector3(x, _floor_y - 0.5, z)
	var query := PhysicsRayQueryParameters3D.create(from, to)
	query.collision_mask = 1
	return _space.intersect_ray(query)


func _valid_floor(hit: Dictionary) -> bool:
	if hit.is_empty():
		return false
	var point: Vector3 = hit.get("position", Vector3.ZERO)
	var normal: Vector3 = hit.get("normal", Vector3.UP)
	return normal.y >= 0.85 and absf(point.y - _floor_y) <= 0.08


func _clear_at(x: float, z: float) -> bool:
	# The student is on collision layer 2, so the static-body query below cannot
	# see them.  Keep the crowd out of the player's capsule explicitly.
	if _player != null:
		var player_position := _player.global_position
		if Vector2(x - player_position.x, z - player_position.z).length() < 0.47:
			return false
	return _static_clear_at(x, z)


func _static_clear_at(x: float, z: float) -> bool:
	var shape := CapsuleShape3D.new()
	shape.radius = 0.16
	shape.height = 1.60
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = shape
	query.transform = Transform3D(Basis.IDENTITY,
			Vector3(x, _floor_y + shape.height * 0.5 + 0.04, z))
	query.collision_mask = 1
	for hit in _space.intersect_shape(query, 8):
		var collider = hit.get("collider")
		if collider is StaticBody3D or collider is CharacterBody3D:
			return false
	return true


func _build_batches() -> void:
	var groups: Array[Array] = []
	for i in _models.size():
		groups.append([])
	for record_index in records.size():
		var record: Dictionary = records[record_index]
		groups[record["model_index"]].append(record_index)

	for model_index in _models.size():
		var indices: Array = groups[model_index]
		if indices.is_empty():
			continue
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.use_colors = true
		multimesh.use_custom_data = true
		multimesh.mesh = _mesh
		multimesh.instance_count = indices.size()
		var node := MultiMeshInstance3D.new()
		node.name = "Generated_%s" % _models[model_index]["id"]
		node.multimesh = multimesh
		node.material_override = _models[model_index]["material"]
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		# The crowd moves inside a fixed world box.  Occlusion culling works per
		# MultiMesh, not per passenger, so it can make whole batches pop; the extra
		# margin keeps instances at the edge of the screen from being culled early.
		node.ignore_occlusion_culling = true
		node.extra_cull_margin = 8.0
		# With only six batches, keeping them always in the culling volume is
		# cheaper than a wrongly-culled passenger.  The box covers every platform,
		# station-bench and train position plus the tallest billboard.
		node.custom_aabb = AABB(Vector3(-40.0, -10.0, -80.0), Vector3(80.0, 30.0, 160.0))
		add_child(node)
		_batches.append({"node": node, "multimesh": multimesh})
		for slot in indices.size():
			var record_index: int = indices[slot]
			var record: Dictionary = records[record_index]
			record["batch"] = model_index
			record["slot"] = slot
			records[record_index] = record
			_write_transform(record)
			_write_appearance(record)


func _write_transform(record: Dictionary) -> void:
	var batch_index: int = record["batch"]
	var slot: int = record["slot"]
	if batch_index < 0 or slot < 0 or batch_index >= _batches.size():
		return
	var scale_value: float = record["scale"]
	var basis := Basis(Vector3(scale_value, 0.0, 0.0),
			Vector3(0.0, scale_value, 0.0),
			Vector3(0.0, 0.0, scale_value))
	var transform := Transform3D(basis, record["position"])
	(_batches[batch_index]["multimesh"] as MultiMesh).set_instance_transform(slot, transform)


func _write_appearance(record: Dictionary) -> void:
	var batch_index: int = record["batch"]
	var slot: int = record["slot"]
	if batch_index < 0 or slot < 0 or batch_index >= _batches.size():
		return
	var model: Dictionary = _models[record["model_index"]]
	var state: String = "idle" if record["state"] == "pause" else record["state"]
	var direction: int = record["direction"]
	var animation: Dictionary = model["animations"].get(
		"%s_%s" % [state, DIRECTIONS[direction]], {})
	if animation.is_empty() and state == "sit":
		for fallback in [0, 1, 2, 3]:
			animation = model["animations"].get("sit_%s" % DIRECTIONS[fallback], {})
			if not animation.is_empty():
				break
	if animation.is_empty():
		animation = model["animations"].get("idle_front", {})
	if animation.is_empty():
		return
	var phase: float = float(record["phase"])
	var multimesh: MultiMesh = _batches[batch_index]["multimesh"]
	multimesh.set_instance_color(slot, Color(
		float(record["skin"]) / 255.0,
		float(record["upper"]) / 255.0,
		float(record["lower"]) / 255.0,
		float(animation["col"]) / 255.0,
	))
	multimesh.set_instance_custom_data(slot, Color(
		float(animation["row"]) / 255.0,
		float(animation["frames"]) / 255.0,
		phase,
		float(animation["fps"]) / 255.0,
	))


func _process(delta: float) -> void:
	if _walkers.is_empty():
		return
	_sim_accum += delta
	var step := 1.0 / maxf(simulate_hz, 1.0)
	var guard := 0
	while _sim_accum >= step and guard < 4:
		_sim_accum -= step
		_simulate(step)
		guard += 1


func _simulate(step: float) -> void:
	for record_index in _walkers:
		var record: Dictionary = records[record_index]
		if record["state"] == "walk":
			var position: Vector3 = record["position"]
			var target_z: float = record["target_z"]
			var travel: float = float(record["speed"]) * step
			if absf(target_z - position.z) <= travel:
				position.z = target_z
				record["position"] = position
				record["state"] = "pause"
				record["pause_left"] = _rng.randf_range(0.8, 4.0)
				records[record_index] = record
				_write_transform(record)
				_write_appearance(record)
			else:
				position.z += signf(target_z - position.z) * travel
				record["position"] = position
				records[record_index] = record
				_write_transform(record)
		elif record["state"] == "pause":
			record["pause_left"] = float(record["pause_left"]) - step
			if float(record["pause_left"]) <= 0.0:
				_start_walking(record)
				records[record_index] = record
				_write_appearance(record)


func _start_walking(record: Dictionary) -> void:
	var position: Vector3 = record["position"]
	var lane_min: float = record["lane_min"]
	var lane_max: float = record["lane_max"]
	var step_dir := 1.0 if _rng.randf() < 0.5 else -1.0
	if position.z <= lane_min + 0.2:
		step_dir = 1.0
	elif position.z >= lane_max - 0.2:
		step_dir = -1.0
	record["direction"] = 2 if step_dir > 0.0 else 3
	var target_z := clampf(position.z + step_dir * _rng.randf_range(2.0, 8.0), lane_min, lane_max)
	if absf(target_z - position.z) < 0.5:
		target_z = clampf(position.z - step_dir * _rng.randf_range(2.0, 8.0), lane_min, lane_max)
	record["target_z"] = target_z
	record["state"] = "walk"
	record["pause_left"] = 0.0


func _collect_stats() -> void:
	var unique := {}
	var walkers := 0
	var idle := 0
	var seated := 0
	var models := {}
	for record in records:
		var key := "%s:%d" % [record["model_id"], record["variant"]]
		unique[key] = true
		match record["state"]:
			"walk", "pause":
				walkers += 1
			"sit":
				seated += 1
			_:
				idle += 1
		models[record["model_id"]] = int(models.get(record["model_id"], 0)) + 1
	stats = {
		"count": records.size(),
		"unique": unique.size(),
		"seated": seated,
		"seats": _train_seats.size() + _station_seats.size(),
		"seated_seats": seat_anchors.size(),
		"free_seats": _train_seats.size() + _station_seats.size() - seated,
		"walkers": walkers,
		"idle": idle,
		"models": models,
		"batches": _batches.size(),
		"spawn_failures": _spawn_failures,
		"generation_ms": _generation_ms,
	}


## Distribute the population using per-model weights while keeping the total
## exact.  The largest-remainder pass gives the student pack its smaller share.
func _distribute_weighted(total: int, buckets: int) -> Array[int]:
	var targets: Array[int] = []
	targets.resize(buckets)
	targets.fill(0)
	if buckets <= 0:
		return targets
	var weights := MODEL_WEIGHTS
	if weights.size() != buckets:
		return _distribute_even(total, buckets)
	var weight_sum := 0.0
	for weight in weights:
		weight_sum += maxf(float(weight), 0.0)
	if weight_sum <= 0.0:
		return _distribute_even(total, buckets)
	var raw: Array[float] = []
	raw.resize(buckets)
	var assigned := 0
	for index in buckets:
		raw[index] = float(total) * maxf(float(weights[index]), 0.0) / weight_sum
		targets[index] = int(floor(raw[index]))
		assigned += targets[index]
	var left := total - assigned
	while left > 0:
		var best := 0
		var best_fraction := -1.0
		for index in buckets:
			var fraction := raw[index] - float(targets[index])
			if fraction > best_fraction:
				best_fraction = fraction
				best = index
		targets[best] += 1
		left -= 1
	return targets


func _distribute_even(total: int, buckets: int) -> Array[int]:
	var targets: Array[int] = []
	targets.resize(buckets)
	targets.fill(0)
	if buckets <= 0:
		return targets
	for index in total:
		targets[index % buckets] += 1
	return targets


func _shuffle(values: PackedInt32Array) -> void:
	for index in range(values.size() - 1, 0, -1):
		var swap_with := _rng.randi_range(0, index)
		var temporary := values[index]
		values[index] = values[swap_with]
		values[swap_with] = temporary


func _shuffle_points(values: Array[Vector3]) -> void:
	for index in range(values.size() - 1, 0, -1):
		var swap_with := _rng.randi_range(0, index)
		var temporary := values[index]
		values[index] = values[swap_with]
		values[swap_with] = temporary


func _to_vec3(color: Color) -> Vector3:
	return Vector3(color.r, color.g, color.b)
