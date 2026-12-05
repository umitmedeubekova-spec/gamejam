extends SceneTree
## Verifies the extended 170 000-combination mode, uniqueness of every model and
## deterministic generation.  Run:
##   godot --headless --path . --script res://tests/test_uniqueness.gd

var failures := 0
var checks := 0
var _physics_frames := 0
var _started := false
var _registry: MetroCharacterRegistry
var _palettes: MetroPaletteSet
var _generator: MetroNpcGenerator


func _initialize() -> void:
	print("=== Metro NPC Generator · test_uniqueness ===")
	_registry = MetroCharacterRegistry.new()
	_registry.discover()
	_palettes = MetroPaletteSet.make_default()
	_generator = MetroNpcGenerator.new(_registry, _palettes)
	physics_frame.connect(_on_physics_frame)


func _on_physics_frame() -> void:
	_physics_frames += 1
	if _started or _physics_frames < 2:
		return
	_started = true
	physics_frame.disconnect(_on_physics_frame)
	_run()
	print("--- %d checks, %d failures ---" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _run() -> void:
	# Per-model 4 000 audit through the lightweight bitset validator.
	for model_id in _registry.get_model_ids():
		var report := _generator.validate_uniqueness(model_id, false)
		_check(report["ok"], "%s standard: %d unique, %d duplicates, %d palette duplicates (%.1f ms)" % [
			model_id, report["unique"], report["duplicates"], report["palette_duplicates"], report["time_ms"],
		])

	# 170 000 extended records for the primary crowd model.
	_generator.set_seed(20241129)
	var started := Time.get_ticks_usec()
	var population := _generator.generate_population(170000, [&"crowd"], true)
	var generation_ms := (Time.get_ticks_usec() - started) / 1000.0
	_check(population.size() == 170000, "170 000 records generated in %.0f ms" % generation_ms)
	_check(_generator.get_max_combinations(&"crowd") == 170000, "extended capacity is exactly 170 000")

	var seen := PackedByteArray()
	seen.resize(170000)
	var duplicates := 0
	var bad_indices := 0
	var decoded_mismatch := 0
	for index in population.size():
		var skin := population.skin_index[index]
		var upper := population.upper_index[index]
		var lower := population.lower_index[index]
		if skin >= 17 or upper >= 100 or lower >= 100:
			bad_indices += 1
		var variant := skin * 100 * 100 + upper * 100 + lower
		if variant != population.variant_id[index]:
			decoded_mismatch += 1
		if seen[variant] != 0:
			duplicates += 1
		else:
			seen[variant] = 1
	var covered := 0
	for value in seen:
		if value != 0:
			covered += 1
	_check(duplicates == 0, "no duplicate combinations among 170 000 records")
	_check(covered == 170000, "every one of the 170 000 combinations is present exactly once")
	_check(bad_indices == 0, "all palette indices stay inside 17 / 100 / 100")
	_check(decoded_mismatch == 0, "stored variant ids match the documented formula")

	var report := _generator.validate_uniqueness(&"crowd", true)
	_check(report["ok"], "extended bitset audit: %d unique, %d duplicates (%.1f ms)" % [
		report["unique"], report["duplicates"], report["time_ms"],
	])

	# Determinism of a 1 000-record slice.
	_generator.set_seed(999)
	var a := _generator.generate_population(1000, [&"crowd"], true)
	_generator.set_seed(999)
	var b := _generator.generate_population(1000, [&"crowd"], true)
	var identical := a.size() == b.size()
	if identical:
		for index in a.size():
			if a.skin_index[index] != b.skin_index[index] or a.upper_index[index] != b.upper_index[index] or a.lower_index[index] != b.lower_index[index]:
				identical = false
				break
	_check(identical, "same seed reproduces identical extended records")
	_generator.set_seed(1000)
	var c := _generator.generate_population(1000, [&"crowd"], true)
	_check(a.variant_id[0] != c.variant_id[0], "different seed changes the first variant")

	# Multi-model extended population: 170 000 spread over all six models.
	_generator.set_seed(4242)
	var mixed := _generator.generate_population(170000, [], true)
	var per_model := {}
	var keys := {}
	var mixed_duplicates := 0
	for index in mixed.size():
		var model := mixed.model_id_at(index)
		per_model[model] = int(per_model.get(model, 0)) + 1
		var key := mixed.duplicate_key(index)
		if keys.has(key):
			mixed_duplicates += 1
		else:
			keys[key] = true
	_check(mixed.size() == 170000, "170 000 records distributed over the registered models")
	_check(mixed_duplicates == 0, "multi-model extended population has no duplicates")
	_check(per_model.size() == 6, "all six models contribute records (%s)" % str(per_model))

	# Explicit duplicate detection must not report false negatives.
	var one := _generator.make_data(&"crowd", 1, 1, 1)
	var two := _generator.make_data(&"crowd", 1, 1, 1)
	_check(_generator.check_unique(&"crowd", [one, two]) == 1, "duplicate detector catches repeated appearance")

	# Visual capacity: masks of all models contain every enabled channel.
	for model_id in _registry.get_model_ids():
		var config := _registry.get_config(model_id)
		var mask := config.load_mask()
		_check(mask != null and config.has_skin and config.has_upper and config.has_lower,
			"%s contributes three independent colour channels" % model_id)


func _check(condition: bool, message: String = "") -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)
