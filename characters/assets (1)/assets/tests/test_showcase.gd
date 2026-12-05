extends SceneTree
## Headless verification of the auto-start showcase.
##
## Checks that the project's main scene generates exactly 5 000 globally unique
## appearances across the six models, places all of them, keeps the crowd
## batches alive and exposes every animation clip of each model to the shader.
##
##   godot --headless --path . --script res://tests/test_showcase.gd

const EXPECTED_COUNT := 5000

var failures := 0
var checks := 0
var _frames := 0
var _started := false


func _initialize() -> void:
	print("=== Metro NPC Generator · test_showcase ===")
	physics_frame.connect(_on_physics_frame)


func _on_physics_frame() -> void:
	_frames += 1
	if _started or _frames < 2:
		return
	_started = true
	physics_frame.disconnect(_on_physics_frame)
	_run()


func _run() -> void:
	_check(
		String(ProjectSettings.get_setting("application/run/main_scene", "")) == "res://demo/showcase.tscn",
		"the showcase is the project's main scene"
	)
	var packed := load("res://demo/showcase.tscn") as PackedScene
	_check(packed != null, "showcase scene loads")
	if packed == null:
		_finish()
		return
	var world := packed.instantiate()
	root.add_child(world)
	for frame in 4:
		await physics_frame

	var manager := world.get_node_or_null("NpcManager") as MetroNpcManager
	_check(manager != null, "showcase contains the NPC manager")
	if manager == null:
		_finish()
		return
	var population := manager.population
	_check(population != null, "population was generated on startup")
	if population == null:
		_finish()
		return

	_check(population.size() == EXPECTED_COUNT, "exactly %d NPCs were generated (%d)" % [EXPECTED_COUNT, population.size()])
	var keys := {}
	var duplicates := 0
	var model_counts := {}
	var skins := {}
	var uppers := {}
	var lowers := {}
	var positions := {}
	var duplicate_positions := 0
	var outside := 0
	var bad_indices := 0
	for index in population.size():
		var key := population.duplicate_key(index)
		if keys.has(key):
			duplicates += 1
		else:
			keys[key] = true
		var model_id := population.model_id_at(index)
		model_counts[model_id] = int(model_counts.get(model_id, 0)) + 1
		var skin := population.skin_index[index]
		var upper := population.upper_index[index]
		var lower := population.lower_index[index]
		skins[skin] = true
		uppers[upper] = true
		lowers[lower] = true
		if skin < 0 or skin >= 10 or upper < 0 or upper >= 20 or lower < 0 or lower >= 20:
			bad_indices += 1
		var position := population.get_position(index)
		if not manager.spawner.spawn_rect.has_point(position):
			outside += 1
		if positions.has(position):
			duplicate_positions += 1
		else:
			positions[position] = true

	_check(duplicates == 0, "all %d appearances are unique (%d duplicates)" % [EXPECTED_COUNT, duplicates])
	_check(model_counts.size() == 6, "all six character models participate (%s)" % str(model_counts))
	_check(skins.size() == 10, "all 10 skin colours are used (%d)" % skins.size())
	_check(uppers.size() == 20, "all 20 upper-clothes colours are used (%d)" % uppers.size())
	_check(lowers.size() == 20, "all 20 lower-clothes colours are used (%d)" % lowers.size())
	_check(bad_indices == 0, "every palette index is inside the 10 / 20 / 20 range")
	_check(outside == 0, "every NPC is placed inside the spawn area (%d outside)" % outside)
	_check(duplicate_positions == 0, "every NPC occupies a distinct position (%d duplicates)" % duplicate_positions)

	var stats := manager.get_stats()
	_check(int(stats["generated"]) == EXPECTED_COUNT, "statistics report %d generated" % EXPECTED_COUNT)
	_check(int(stats["duplicates"]) == 0, "the generator reports no duplicates")
	_check(String(stats["mode"]) == "Crowd", "the showcase starts in Crowd mode")
	_check(manager.mode == MetroNpcManager.Mode.CROWD, "manager mode is CROWD")
	_check(manager.crowd_renderer.get_batch_count() == 6, "one MultiMesh batch per character model")
	_check(manager.crowd_renderer.get_rendered_count() == EXPECTED_COUNT,
		"all %d NPCs are submitted to the renderer (%d)" % [EXPECTED_COUNT, manager.crowd_renderer.get_rendered_count()])

	_check(manager.cycle_animations and manager.crowd_renderer.cycle_animations,
		"full animation-set cycling is enabled")
	_check(manager.crowd_renderer._animation_luts.size() == 6, "every model has an animation LUT")
	var lut_ok := true
	for model_id in manager.registry.get_model_ids():
		var lut: ImageTexture = manager.crowd_renderer._animation_luts.get(model_id)
		if lut == null or lut.get_width() != MetroCrowdRenderer.ANIMATION_LUT_SIZE:
			lut_ok = false
	_check(lut_ok, "animation LUTs have %d slots" % MetroCrowdRenderer.ANIMATION_LUT_SIZE)

	for model_id in manager.registry.get_model_ids():
		var table := manager.registry.get_animation_table(model_id)
		var clips := manager.registry.get_all_animations(model_id)
		var valid := clips.size() > 0
		for clip in clips:
			if int(clip["frames"]) < 1 or int(clip["row"]) < 0 or int(clip["col"]) < 0:
				valid = false
		_check(valid and clips.size() == table.size(),
			"%s: all %d animation clips are available to the crowd shader" % [model_id, table.size()])
		_check(String(clips[0]["name"]).begins_with("idle_"),
			"%s: the full-set cycle starts with an idle clip (%s)" % [model_id, clips[0]["name"]])

	# Toggling must switch modes without losing a single instance.
	manager.set_cycle_animations(false)
	await physics_frame
	_check(not manager.cycle_animations and not manager.crowd_renderer.cycle_animations,
		"cycling can be switched off")
	_check(manager.crowd_renderer.get_rendered_count() == EXPECTED_COUNT,
		"single-clip mode still renders all %d NPCs" % EXPECTED_COUNT)
	manager.set_cycle_animations(true)
	await physics_frame
	_check(manager.cycle_animations and manager.crowd_renderer.cycle_animations,
		"cycling can be switched back on")
	_check(manager.crowd_renderer.get_rendered_count() == EXPECTED_COUNT,
		"full-set mode still renders all %d NPCs" % EXPECTED_COUNT)

	root.remove_child(world)
	world.free()
	_finish()


func _finish() -> void:
	print("--- %d checks, %d failures ---" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _check(condition: bool, message: String) -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)
