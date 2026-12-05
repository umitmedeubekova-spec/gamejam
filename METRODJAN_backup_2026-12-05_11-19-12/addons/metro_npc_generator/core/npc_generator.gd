@tool
class_name MetroNpcGenerator
extends RefCounted
## Deterministic generator of unique appearances.
##
## Uniqueness is defined by the model + three palette indices, never by a
## random id.  Every model has its own capacity:
##
##     capacity = skin_count * upper_count * lower_count   (enabled layers only)
##
## Enumerating the full combination space and walking a seeded permutation
## guarantees that no duplicate can ever be produced, including the exact
## 17 x 100 x 100 = 170 000 extended population.

signal progress(done: int, total: int)

const STANDARD_SKIN := 10
const STANDARD_UPPER := 20
const STANDARD_LOWER := 20
const EXTENDED_SKIN := 17
const EXTENDED_UPPER := 100
const EXTENDED_LOWER := 100

var registry: MetroCharacterRegistry
var palettes: MetroPaletteSet
var palette_manager: MetroPaletteManager
var seed_value: int = 12345

var skin_count: int = STANDARD_SKIN
var upper_count: int = STANDARD_UPPER
var lower_count: int = STANDARD_LOWER

var duplicates_found: int = 0
var duplicates_checked: int = 0
var last_generation_time_ms: float = 0.0

var _rng := RandomNumberGenerator.new()


func _init(p_registry: MetroCharacterRegistry = null, p_palettes: MetroPaletteSet = null) -> void:
	palettes = p_palettes if p_palettes != null else MetroPaletteSet.make_default()
	palette_manager = MetroPaletteManager.new(palettes)
	registry = p_registry if p_registry != null else MetroCharacterRegistry.new()
	if p_registry == null:
		registry.discover()
	_rng.seed = seed_value


func ensure_ready() -> void:
	if registry.configs.is_empty():
		registry.discover()
	if palette_manager == null:
		palette_manager = MetroPaletteManager.new(palettes)


func set_seed(value: int) -> void:
	seed_value = value
	_rng.seed = value


func set_counts(p_skin: int, p_upper: int, p_lower: int) -> void:
	skin_count = maxi(p_skin, 1)
	upper_count = maxi(p_upper, 1)
	lower_count = maxi(p_lower, 1)


func set_extended_mode(enabled: bool) -> void:
	if enabled:
		set_counts(EXTENDED_SKIN, EXTENDED_UPPER, EXTENDED_LOWER)
	else:
		set_counts(STANDARD_SKIN, STANDARD_UPPER, STANDARD_LOWER)


func is_extended_mode() -> bool:
	return skin_count >= EXTENDED_SKIN and upper_count >= EXTENDED_UPPER and lower_count >= EXTENDED_LOWER


func get_model_ids() -> Array[StringName]:
	ensure_ready()
	return registry.get_model_ids()


func active_counts(model_id: StringName) -> Vector3i:
	## Number of usable palette entries per region for this model.
	var config := registry.get_config(model_id)
	if config == null:
		return Vector3i.ZERO
	var skin := mini(skin_count, palettes.skin_colors.size()) if config.has_skin else 1
	var upper := mini(upper_count, palettes.upper_colors.size()) if config.has_upper else 1
	var lower := mini(lower_count, palettes.lower_colors.size()) if config.has_lower else 1
	return Vector3i(maxi(skin, 1), maxi(upper, 1), maxi(lower, 1))


func get_max_combinations(model_id: StringName) -> int:
	ensure_ready()
	var counts := active_counts(model_id)
	if counts == Vector3i.ZERO:
		return 0
	return counts.x * counts.y * counts.z


func get_total_combinations() -> int:
	var total := 0
	for model_id in get_model_ids():
		total += get_max_combinations(model_id)
	return total


func variant_id_for(model_id: StringName, skin: int, upper: int, lower: int) -> int:
	var counts := active_counts(model_id)
	return skin * counts.y * counts.z + upper * counts.z + lower


func indices_for_variant(model_id: StringName, variant: int) -> Dictionary:
	var counts := active_counts(model_id)
	var capacity := counts.x * counts.y * counts.z
	var safe_variant := clampi(variant, 0, maxi(capacity - 1, 0))
	var lower := safe_variant % counts.z
	var upper := (safe_variant / counts.z) % counts.y
	var skin := safe_variant / (counts.y * counts.z)
	return {
		"skin_index": skin,
		"upper_index": upper,
		"lower_index": lower,
		"variant_id": safe_variant,
	}


func get_variant_by_id(model_id: StringName, variant: int) -> MetroNpcData:
	ensure_ready()
	var indices := indices_for_variant(model_id, variant)
	return make_data(model_id, indices["skin_index"], indices["upper_index"], indices["lower_index"])


func make_data(model_id: StringName, skin: int, upper: int, lower: int, id: int = 0) -> MetroNpcData:
	var variant := variant_id_for(model_id, skin, upper, lower)
	var data := MetroNpcData.new()
	data.setup(model_id, variant, skin, upper, lower, id, _record_seed(model_id, variant))
	data.direction = _rng.randi_range(0, 3)
	data.animation = registry.resolve_animation(model_id, StringName("idle_" + data.direction_name()))
	return data


func generate_random(model_id: StringName = &"") -> MetroNpcData:
	ensure_ready()
	var ids := get_model_ids()
	if ids.is_empty():
		push_error("MetroNpcGenerator: no characters registered")
		return null
	if model_id.is_empty() or not registry.has_model(model_id):
		model_id = ids[_rng.randi_range(0, ids.size() - 1)]
	var counts := active_counts(model_id)
	var skin := _rng.randi_range(0, counts.x - 1)
	var upper := _rng.randi_range(0, counts.y - 1)
	var lower := _rng.randi_range(0, counts.z - 1)
	return make_data(model_id, skin, upper, lower)


func generate_unique(model_id: StringName, count: int) -> Array[MetroNpcData]:
	## Returns up to `count` records with pairwise distinct (model, skin, upper,
	## lower) keys.  The order is a seeded permutation of the full space.
	ensure_ready()
	var started := Time.get_ticks_usec()
	var capacity := get_max_combinations(model_id)
	var wanted := clampi(count, 0, capacity)
	var result: Array[MetroNpcData] = []
	result.resize(wanted)
	if wanted == 0:
		last_generation_time_ms = 0.0
		return result
	var variant_rng := _model_rng(model_id)
	var variants := _sample_variants(capacity, wanted, variant_rng)
	for index in wanted:
		var indices := indices_for_variant(model_id, variants[index])
		var data := MetroNpcData.new()
		data.setup(
			model_id,
			indices["variant_id"],
			indices["skin_index"],
			indices["upper_index"],
			indices["lower_index"],
			index,
			_record_seed(model_id, indices["variant_id"])
		)
		data.direction = variant_rng.randi_range(0, 3)
		data.animation = registry.resolve_animation(model_id, StringName("idle_" + data.direction_name()))
		result[index] = data
		if index % 1000 == 0:
			progress.emit(index, wanted)
	duplicates_checked = wanted
	duplicates_found = _count_duplicates(result)
	last_generation_time_ms = (Time.get_ticks_usec() - started) / 1000.0
	progress.emit(wanted, wanted)
	return result


func generate_population(count: int, model_ids: Array[StringName] = [], extended: bool = false) -> MetroPopulation:
	## Builds a compact population without creating a single game node.
	## When `extended` is true the 17 / 100 / 100 palettes are used, which gives
	## 170 000 combinations for one model with three independent regions.
	ensure_ready()
	if extended:
		set_extended_mode(true)
	elif is_extended_mode():
		set_extended_mode(false)
	var started := Time.get_ticks_usec()
	var models := model_ids
	if models.is_empty():
		models = get_model_ids()
	var valid_models: Array[StringName] = []
	var capacities: Array[int] = []
	for model_id in models:
		var capacity := get_max_combinations(model_id)
		if capacity <= 0:
			continue
		valid_models.append(model_id)
		capacities.append(capacity)
	if valid_models.is_empty():
		push_error("MetroNpcGenerator: no character can be generated")
		return MetroPopulation.new()

	var total_capacity := 0
	for capacity in capacities:
		total_capacity += capacity
	var wanted := clampi(count, 0, total_capacity)
	if count > total_capacity:
		push_warning("MetroNpcGenerator: requested %d records, only %d unique combinations exist" % [count, total_capacity])

	var animations_by_model := {}
	for model_id in valid_models:
		animations_by_model[model_id] = _animation_names(model_id)

	var population := MetroPopulation.new()
	population.configure(valid_models, animations_by_model)
	population.seed_value = seed_value

	var targets := _distribute(wanted, capacities)
	var total_assigned := 0
	var model_index_lookup := {}
	for index in valid_models.size():
		model_index_lookup[valid_models[index]] = index
	for model_position in valid_models.size():
		var model_id := valid_models[model_position]
		var target: int = targets[model_position]
		if target <= 0:
			continue
		var variant_rng := _model_rng(model_id)
		var variants := _sample_variants(capacities[model_position], target, variant_rng)
		var default_animation := _default_animation_index(model_id)
		var counts := active_counts(model_id)
		for variant in variants:
			var lower := variant % counts.z
			var upper := (variant / counts.z) % counts.y
			var skin := variant / (counts.y * counts.z)
			population.append_record(
				model_index_lookup[model_id],
				skin,
				upper,
				lower,
				variant,
				default_animation,
				variant_rng.randi_range(0, 3),
				_record_seed(model_id, variant)
			)
			total_assigned += 1
			if total_assigned % 5000 == 0:
				progress.emit(total_assigned, wanted)
	duplicates_checked = total_assigned
	duplicates_found = 0
	last_generation_time_ms = (Time.get_ticks_usec() - started) / 1000.0
	progress.emit(wanted, wanted)
	return population


func validate_uniqueness(model_id: StringName, extended: bool = false, count: int = 0) -> Dictionary:
	## Fast uniqueness audit: walks a seeded permutation of the combination
	## space and marks every variant in a bitset.  It does not allocate one
	## Resource per variant, so even the 170 000 check stays light.
	ensure_ready()
	var previous := Vector3i(skin_count, upper_count, lower_count)
	if extended:
		set_extended_mode(true)
	var capacity := get_max_combinations(model_id)
	var wanted := capacity if count <= 0 else mini(count, capacity)
	var started := Time.get_ticks_usec()
	var rng := _model_rng(model_id)
	var variants := _sample_variants(capacity, wanted, rng)
	var seen := PackedByteArray()
	seen.resize(maxi(capacity, 1))
	var duplicates := 0
	for variant in variants:
		if seen[variant] != 0:
			duplicates += 1
		else:
			seen[variant] = 1
	var palette_duplicates := 0
	for entry in palettes.find_duplicate_colors():
		if entry["index"] < wanted:
			palette_duplicates += 1
	set_counts(previous.x, previous.y, previous.z)
	return {
		"model_id": String(model_id),
		"capacity": capacity,
		"generated": variants.size(),
		"unique": variants.size() - duplicates,
		"duplicates": duplicates,
		"palette_duplicates": palette_duplicates,
		"time_ms": (Time.get_ticks_usec() - started) / 1000.0,
		"ok": duplicates == 0 and variants.size() == wanted and palette_duplicates == 0,
	}


func population_from_records(records: Array) -> MetroPopulation:
	## Wraps an arbitrary list of generated records (for example one random NPC)
	## into the compact population format used by the manager.
	ensure_ready()
	var models: Array[StringName] = []
	for record in records:
		if record != null and not models.has(record.model_id):
			models.append(record.model_id)
	var animations_by_model := {}
	for model_id in models:
		animations_by_model[model_id] = _animation_names(model_id)
	var population := MetroPopulation.new()
	population.configure(models, animations_by_model)
	population.seed_value = seed_value
	for record in records:
		if record == null:
			continue
		var model_position := models.find(record.model_id)
		var animation_index := 0
		var names: PackedStringArray = animations_by_model.get(record.model_id, PackedStringArray())
		var found := names.find(String(record.animation))
		if found >= 0:
			animation_index = found
		var index := population.append_record(
			model_position,
			record.skin_index,
			record.upper_index,
			record.lower_index,
			record.variant_id,
			animation_index,
			record.direction,
			record.seed_value
		)
		population.set_position(index, record.position)
	return population


func instantiate_character(data: MetroNpcData) -> MetroCharacter2D:
	ensure_ready()
	var config := registry.get_config(data.model_id)
	if config == null:
		push_error("MetroNpcGenerator: unknown model %s" % data.model_id)
		return null
	var character := MetroCharacter2D.new()
	character.setup(config, palette_manager, data)
	return character


func apply_appearance(character: MetroCharacter2D, data: MetroNpcData) -> void:
	if character == null:
		return
	character.apply_appearance(data)


func check_unique(model_id: StringName, records: Array) -> int:
	var seen := {}
	var duplicates := 0
	for record in records:
		if record == null:
			continue
		var key: String = record.unique_key() if record.has_method("unique_key") else str(record)
		if seen.has(key):
			duplicates += 1
		else:
			seen[key] = true
	return duplicates


func describe_capacity() -> String:
	var parts := PackedStringArray()
	for model_id in get_model_ids():
		parts.append("%s=%d" % [model_id, get_max_combinations(model_id)])
	return ", ".join(parts)


func _count_duplicates(records: Array) -> int:
	var seen := {}
	var duplicates := 0
	for record in records:
		var key: String = record.unique_key()
		if seen.has(key):
			duplicates += 1
		else:
			seen[key] = true
	return duplicates


func _distribute(total: int, capacities: Array[int]) -> Array[int]:
	## Round-robin distribution, clamped to every model's real capacity.
	var targets: Array[int] = []
	targets.resize(capacities.size())
	targets.fill(0)
	var remaining := total
	while remaining > 0:
		var progressed := false
		for index in capacities.size():
			if remaining == 0:
				break
			if targets[index] < capacities[index]:
				targets[index] += 1
				remaining -= 1
				progressed = true
		if not progressed:
			break
	return targets


func _sample_variants(capacity: int, count: int, rng: RandomNumberGenerator) -> PackedInt32Array:
	## Small requests use rejection sampling, large ones a full seeded
	## Fisher-Yates permutation of the combination space.
	var result := PackedInt32Array()
	result.resize(count)
	if count >= capacity:
		for index in capacity:
			result[index] = index
		_shuffle(result, rng)
		return result
	if count * 4 >= capacity:
		var all := PackedInt32Array()
		all.resize(capacity)
		for index in capacity:
			all[index] = index
		_shuffle(all, rng)
		for index in count:
			result[index] = all[index]
		return result
	var used := {}
	var filled := 0
	var attempts := 0
	var max_attempts := count * 64 + 1024
	while filled < count and attempts < max_attempts:
		attempts += 1
		var candidate := rng.randi_range(0, capacity - 1)
		if used.has(candidate):
			continue
		used[candidate] = true
		result[filled] = candidate
		filled += 1
	if filled < count:
		# Fall back to the exhaustive permutation when rejection stalls.
		var all := PackedInt32Array()
		all.resize(capacity)
		for index in capacity:
			all[index] = index
		_shuffle(all, rng)
		for index in mini(count, capacity):
			result[index] = all[index]
	return result


func _shuffle(values: PackedInt32Array, rng: RandomNumberGenerator) -> void:
	for index in range(values.size() - 1, 0, -1):
		var swap_with := rng.randi_range(0, index)
		var temporary := values[index]
		values[index] = values[swap_with]
		values[swap_with] = temporary


func _model_rng(model_id: StringName) -> RandomNumberGenerator:
	var rng := RandomNumberGenerator.new()
	rng.seed = _mix_seed(seed_value, String(model_id))
	return rng


func _mix_seed(base_seed: int, text: String) -> int:
	var mixed := base_seed * 6364136223846793005 + text.hash()
	mixed = mixed ^ (mixed >> 33)
	return absi(mixed)


func _record_seed(model_id: StringName, variant: int) -> int:
	return _mix_seed(seed_value, "%s:%d" % [model_id, variant])


func _animation_names(model_id: StringName) -> PackedStringArray:
	var names := PackedStringArray()
	for animation in registry.get_animation_table(model_id).keys():
		names.append(String(animation))
	names.sort()
	return names


func _default_animation_index(model_id: StringName) -> int:
	var names := _animation_names(model_id)
	var default_animation := String(registry.get_default_animation(model_id))
	var index := names.find(default_animation)
	return maxi(index, 0)
