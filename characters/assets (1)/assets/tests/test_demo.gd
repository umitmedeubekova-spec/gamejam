extends SceneTree
## Headless smoke test for the demo scene: drives every UI action the user can
## press and checks the resulting manager state.  No rendering required.

var failures := 0
var checks := 0
var ui: Control
var world: Node
var manager: MetroNpcManager


func _init() -> void:
	call_deferred("_run")


func _run() -> void:
	world = load("res://demo/demo_world.tscn").instantiate()
	root.add_child(world)
	for frame in 4:
		await physics_frame
	manager = world.get_node("NpcManager")
	ui = world.get_node("UI/DemoUI")
	_check(manager != null and ui != null, "demo scene builds manager and UI")

	var models: Array = ui._model_ids
	_check(models.size() == 6, "six original models are listed (%d)" % models.size())
	for index in models.size():
		ui._on_model_selected(index)
		var expected: StringName = models[index]
		_check(ui._preview_data != null and ui._preview_data.model_id == expected,
			"model %s selected for preview" % expected)
		_check(ui._preview_character != null and ui._preview_character.sprite != null,
			"model %s creates a preview sprite" % expected)
		_check(ui._preview_character.sprite.sprite_frames.get_animation_names().has("idle_front"),
			"model %s preview plays an original animation" % expected)

	# Crowd is the preferred model for the mass tests.
	var crowd_index := models.find(&"crowd")
	ui._on_model_selected(crowd_index)
	ui._on_generate(1)
	_check(manager.population != null and manager.population.size() == 1, "Generate One creates one NPC")
	ui._on_generate(100)
	_check(manager.population.size() == 100, "Generate 100 creates 100 NPCs")
	ui._on_generate(1000)
	_check(manager.population.size() == 1000, "Generate 1 000 creates 1 000 NPCs")
	ui._on_generate(4000)
	_check(manager.population.size() == 4000, "Generate 4 000 creates 4 000 NPCs")
	_check(ui._gallery_characters.size() <= 6, "gallery keeps at most six preview nodes")
	var first_page: int = int(ui._gallery_page)
	ui._on_next_page()
	_check(ui._gallery_page > first_page, "gallery Next page advances")
	ui._on_previous_page()
	_check(ui._gallery_page == first_page, "gallery Previous page returns")

	# Sliders and randomize.
	var before: Array[int] = [
		ui._preview_data.skin_index, ui._preview_data.upper_index, ui._preview_data.lower_index,
	]
	ui._on_randomize_preview()
	await physics_frame
	var changed: bool = (
		ui._preview_data.skin_index != before[0]
		or ui._preview_data.upper_index != before[1]
		or ui._preview_data.lower_index != before[2]
	)
	for attempt in 4:
		if changed:
			break
		ui._on_randomize_preview()
	var after: Array[int] = [
		ui._preview_data.skin_index, ui._preview_data.upper_index, ui._preview_data.lower_index,
	]
	_check(changed or after != before, "Randomize colours changes the preview indices")
	ui._sliders[1].value = (ui._preview_data.upper_index + 1) % int(ui._sliders[1].max_value + 1)
	await physics_frame
	_check(ui._preview_data.upper_index == int(ui._sliders[1].value), "upper-clothes slider updates the preview")
	_check(ui._preview_character.data.upper_index == ui._preview_data.upper_index, "preview material receives the slider index")

	# Save / load, both formats.
	for binary in [false, true]:
		var label := "binary" if binary else "JSON"
		ui._save_format.select(1 if binary else 0)
		ui._on_save()
		var path: String = MetroNpcManager.SAVE_BINARY_PATH if binary else MetroNpcManager.SAVE_JSON_PATH
		_check(FileAccess.file_exists(path), "%s population file written" % label)
		var expected_size := manager.population.size()
		var expected_first: MetroNpcData = manager.population.to_data(0)
		ui._on_clear()
		_check(manager.population == null, "%s: Clear All empties the population" % label)
		ui._on_load()
		_check(manager.population != null and manager.population.size() == expected_size,
			"%s: Load restores %d NPCs" % [label, expected_size])
		if manager.population != null and not manager.population.is_empty():
			var restored := manager.population.to_data(0)
			_check(
				restored.skin_index == expected_first.skin_index
				and restored.upper_index == expected_first.upper_index
				and restored.lower_index == expected_first.lower_index
				and restored.position.is_equal_approx(expected_first.position),
				"%s: appearance and position survive the round-trip" % label
			)

	# Map settings.
	ui._map_width.value = 6000.0
	ui._map_height.value = 4000.0
	ui._on_map_changed()
	_check(world.get_map_rect().size == Vector2(6000, 4000), "map resize reaches the world and spawner")
	ui._min_distance.value = 20.0
	ui._on_min_distance_changed(20.0)
	_check(is_equal_approx(manager.spawner.min_distance, 20.0), "min distance applies to the spawner")

	# Three display modes.
	ui._on_mode_selected(MetroNpcManager.Mode.INDIVIDUAL)
	await physics_frame
	_check(manager.character_layer.get_child_count() > 0, "Individual mode creates real character nodes")
	_check(manager.character_layer.get_child_count() <= manager.max_active_npcs,
		"Individual mode respects the active-node cap (%d)" % manager.character_layer.get_child_count())
	ui._on_mode_selected(MetroNpcManager.Mode.CROWD)
	await physics_frame
	_check(manager.crowd_renderer.get_batch_count() >= 1, "Crowd mode builds a MultiMesh batch")
	_check(manager.crowd_renderer.get_rendered_count() == 4000, "Crowd mode submits all 4 000 instances")
	ui._on_mode_selected(MetroNpcManager.Mode.POPULATION)
	ui._on_spawn_population()
	await physics_frame
	var stats := manager.get_stats()
	_check(int(stats["rendered"]) > 0, "Population mode streams nearby NPCs (%d)" % int(stats["rendered"]))
	_check(int(stats["active_chunks"]) > 0, "Population mode activates chunks around the camera")
	ui._update_stats()
	_check(ui._stat_labels["rendered"].text != "--", "statistics bar shows live values")

	# 170 000 data-only generation.
	ui._on_generate_data()
	_check(manager.population != null and manager.population.size() == 170000,
		"Generate 170 000 Data stores 170 000 records")
	_check(manager.population.model_index.size() == 170000, "170 000 records use compact arrays")
	_check(manager.generation_time_ms >= 0.0, "generation time is measured")
	_check(ui._gallery_characters.size() <= 6, "gallery stays virtualised for 170 000 records")

	ui._on_clear()
	_check(manager.population == null, "Clear All releases the 170 000 records")

	for path in [MetroNpcManager.SAVE_JSON_PATH, MetroNpcManager.SAVE_BINARY_PATH]:
		var absolute := ProjectSettings.globalize_path(path)
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(absolute)
	root.remove_child(world)
	world.free()
	print("--- %d checks, %d failures ---" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _check(condition: bool, message: String) -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)
