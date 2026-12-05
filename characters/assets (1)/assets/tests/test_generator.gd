extends SceneTree
## Headless checks for model discovery, animation metadata, independent
## recolouring parameters, unique generation, seed reproducibility and
## JSON/binary save-load.
##
## Run: godot --headless --path . --script res://tests/test_generator.gd

var failures := 0
var checks := 0
var _physics_frames := 0
var _started := false
var _registry: MetroCharacterRegistry
var _palettes: MetroPaletteSet
var _generator: MetroNpcGenerator


func _initialize() -> void:
	print("=== Metro NPC Generator · test_generator ===")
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
	for warning in _registry.warnings:
		print("  registry warning: ", warning)
	var ids := _registry.get_model_ids()
	_check(ids.size() == 6, "six original characters registered (%s)" % str(ids))
	for expected in ["baby", "schoolboy", "student", "crowd", "babushka", "couple"]:
		_check(ids.has(StringName(expected)), "model registered: %s" % expected)

	for model_id in ids:
		_check_model(model_id)

	# Palette sanity.
	_check(_palettes.skin_colors.size() == 17, "17 skin colours available")
	_check(_palettes.upper_colors.size() == 100, "100 upper colours available")
	_check(_palettes.lower_colors.size() == 100, "100 lower colours available")
	_check(_palettes.find_duplicate_colors().is_empty(), "no duplicate palette colours")
	_check(_palettes.validate().is_empty(), "palette validation passes")

	# Capacity and formula.
	for model_id in ids:
		_generator.set_counts(10, 20, 20)
		_check(_generator.get_max_combinations(model_id) == 4000, "%s: 4 000 standard variants" % model_id)
		_generator.set_extended_mode(true)
		_check(_generator.get_max_combinations(model_id) == 170000, "%s: 170 000 extended variants" % model_id)
		_generator.set_counts(10, 20, 20)
	var made := _generator.make_data(&"crowd", 4, 12, 7)
	_check(made.variant_id == 4 * 20 * 20 + 12 * 20 + 7, "variant id formula (4,12,7)")
	var decoded := _generator.indices_for_variant(&"crowd", made.variant_id)
	_check(decoded["skin_index"] == 4 and decoded["upper_index"] == 12 and decoded["lower_index"] == 7, "variant id decodes back")
	_check(_generator.get_variant_by_id(&"crowd", made.variant_id).unique_key() == made.unique_key(), "get_variant_by_id restores appearance")

	# One random character and Character2D material wiring.
	_generator.set_seed(12345)
	var random_data := _generator.generate_random(&"crowd")
	_check(random_data != null and random_data.model_id == &"crowd", "generate_random returns crowd data")
	var character := _generator.instantiate_character(random_data)
	root.add_child(character)
	_check(character.sprite != null, "Character2D instantiates the original AnimatedSprite2D")
	var material := character.sprite.material as ShaderMaterial
	_check(material != null, "Character2D applies a ShaderMaterial")
	_check(material.get_shader_parameter("mask_tex") != null, "material has the model mask")
	_check(material.get_shader_parameter("palette_tex") != null, "material has the shared palette LUT")
	_check(int(material.get_shader_parameter("skin_index")) == random_data.skin_index, "material skin index applied")
	_check(int(material.get_shader_parameter("upper_index")) == random_data.upper_index, "material upper index applied")
	_check(int(material.get_shader_parameter("lower_index")) == random_data.lower_index, "material lower index applied")
	_check(character.sprite.texture_filter == CanvasItem.TEXTURE_FILTER_NEAREST, "nearest filtering preserved")
	_check(character.play_animation(&"missing_animation_xyz"), "missing animation resolves to a fallback")
	_check(character.sprite.animation != &"missing_animation_xyz", "fallback animation actually exists")
	character.set_comparison(true)
	_check(is_equal_approx(float(material.get_shader_parameter("original_mix")), 1.0), "compare mode switches to original art")
	character.set_comparison(false)
	root.remove_child(character)
	character.queue_free()

	# Independent colour parameters.
	var low := _generator.make_data(&"student", 0, 0, 0)
	var high := _generator.make_data(&"student", 9, 19, 19)
	_check(low.variant_id != high.variant_id, "different palette indices give different variant ids")
	_check(_palettes.color_for(0, low.skin_index) != _palettes.color_for(0, high.skin_index), "skin colour differs")
	_check(_palettes.color_for(1, low.upper_index) != _palettes.color_for(1, high.upper_index), "upper colour differs")
	_check(_palettes.color_for(2, low.lower_index) != _palettes.color_for(2, high.lower_index), "lower colour differs")

	# 4 000 unique variants for every model.
	for model_id in ids:
		var started := Time.get_ticks_usec()
		var records := _generator.generate_unique(model_id, 4000)
		var elapsed := (Time.get_ticks_usec() - started) / 1000.0
		var keys := {}
		for record in records:
			keys[record.unique_key()] = true
		_check(records.size() == 4000, "%s: generated 4 000 records (%.1f ms)" % [model_id, elapsed])
		_check(keys.size() == 4000, "%s: all 4 000 appearances are unique" % model_id)
		_check(_generator.check_unique(model_id, records) == 0, "%s: duplicate scan reports 0" % model_id)

	# Seed reproducibility.
	_generator.set_seed(777)
	var first := _generator.generate_unique(&"schoolboy", 120)
	_generator.set_seed(777)
	var second := _generator.generate_unique(&"schoolboy", 120)
	var identical := true
	for index in first.size():
		if first[index].unique_key() != second[index].unique_key():
			identical = false
			break
	_check(identical, "same seed reproduces the same 120 variants")
	_generator.set_seed(778)
	var third := _generator.generate_unique(&"schoolboy", 120)
	_check(first[0].unique_key() != third[0].unique_key(), "different seed changes the result")

	# Population generation and JSON / binary round-trips.
	var population := _generator.generate_population(120, [&"student"], false)
	_check(population.size() == 120, "generate_population returns 120 records")
	for index in population.size():
		population.set_position(index, Vector2(index * 3.5, -index * 1.25))
	var animations := _animations_by_model()
	var json_path := "user://test_metro_population.json"
	var binary_path := "user://test_metro_population.bin"
	_check(population.save_json(json_path) == OK, "population saved as JSON")
	var json_loaded := MetroPopulation.load_json(json_path, animations)
	_check(json_loaded != null and json_loaded.size() == 120, "JSON population loaded")
	if json_loaded != null and json_loaded.size() == 120:
		var same := true
		for index in 120:
			var a := population.to_data(index)
			var b := json_loaded.to_data(index)
			if a.to_dict() != b.to_dict():
				same = false
				break
		_check(same, "JSON round-trip keeps appearance, animation, direction, seed and position")
	_check(population.save_binary(binary_path) == OK, "population saved as compact binary")
	var binary_loaded := MetroPopulation.load_binary(binary_path)
	_check(binary_loaded != null and binary_loaded.size() == 120, "binary population loaded")
	if binary_loaded != null and binary_loaded.size() == 120:
		_check(binary_loaded.get_position(119) == population.get_position(119), "binary round-trip keeps positions")
		_check(binary_loaded.animation_at(5) == population.animation_at(5), "binary round-trip keeps animations")
		_check(binary_loaded.skin_index[60] == population.skin_index[60], "binary round-trip keeps palette indices")
	DirAccess.remove_absolute(ProjectSettings.globalize_path(json_path))
	DirAccess.remove_absolute(ProjectSettings.globalize_path(binary_path))

	# Population distribution across every original character.
	var mixed := _generator.generate_population(6000, [], false)
	_check(mixed.size() == 6000, "multi-model population has 6 000 records")
	var used_models := {}
	var unique_keys := {}
	var duplicates := 0
	for index in mixed.size():
		used_models[mixed.model_id_at(index)] = true
		var key := mixed.duplicate_key(index)
		if unique_keys.has(key):
			duplicates += 1
		else:
			unique_keys[key] = true
	_check(duplicates == 0, "multi-model population has no duplicate keys")
	_check(used_models.size() == 6, "population is distributed across all six models (%d)" % used_models.size())


func _check_model(model_id: StringName) -> void:
	var config := _registry.get_config(model_id)
	_check(config != null, "%s: config exists" % model_id)
	if config == null:
		return
	_check(ResourceLoader.exists(config.scene_path), "%s: original scene path exists" % model_id)
	_check(ResourceLoader.exists(config.frames_path), "%s: SpriteFrames path exists" % model_id)
	var frames := config.load_frames()
	_check(frames != null and frames.get_animation_names().size() > 0, "%s: SpriteFrames loaded" % model_id)
	var scene := config.load_scene()
	_check(scene != null, "%s: packed scene loaded" % model_id)
	if scene != null:
		var instance := scene.instantiate()
		var sprite := _find_sprite(instance)
		_check(sprite != null, "%s: scene contains an AnimatedSprite2D" % model_id)
		if sprite != null:
			_check(sprite.sprite_frames != null, "%s: sprite has frames" % model_id)
			_check(sprite.sprite_frames == frames, "%s: scene uses the registered SpriteFrames" % model_id)
			_check(sprite.offset == Vector2(0, -26), "%s: original sprite offset preserved" % model_id)
			_check(sprite.centered, "%s: original centering preserved" % model_id)
		instance.free()
	var table := _registry.get_animation_table(model_id)
	if frames != null:
		_check(table.size() == frames.get_animation_names().size(), "%s: animation table matches SpriteFrames" % model_id)
	_check(not _registry.get_crowd_animations(model_id).is_empty(), "%s: has animations usable by crowd mode" % model_id)
	var mask := config.load_mask()
	_check(mask != null, "%s: mask texture loaded" % model_id)
	if mask != null:
		var atlas := _registry.get_atlas(model_id)
		_check(atlas != null and mask.get_size() == atlas.get_size(), "%s: mask matches atlas size" % model_id)
	var one := _generator.instantiate_character(_generator.make_data(model_id, 1, 2, 3))
	root.add_child(one)
	_check(one.sprite != null and one.sprite.sprite_frames != null, "%s: Character2D builds its original scene" % model_id)
	root.remove_child(one)
	one.queue_free()


func _find_sprite(root_node: Node) -> AnimatedSprite2D:
	if root_node is AnimatedSprite2D:
		return root_node
	for child in root_node.find_children("*", "AnimatedSprite2D", true, false):
		if child is AnimatedSprite2D:
			return child
	return null


func _animations_by_model() -> Dictionary:
	var result := {}
	for model_id in _registry.get_model_ids():
		var names := PackedStringArray()
		for animation in _registry.get_animation_table(model_id).keys():
			names.append(String(animation))
		names.sort()
		result[model_id] = names
	return result


func _check(condition: bool, message: String = "") -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)
