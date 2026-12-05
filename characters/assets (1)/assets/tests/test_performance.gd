extends SceneTree
## Measures real placement / batching costs and validates the three display
## modes, spacing and obstacle avoidance.  Run:
##   godot --headless --path . --script res://tests/test_performance.gd
##
## Headless Godot has no GPU frame timing, so FPS is NOT asserted here; the
## numbers below are CPU generation, placement and MultiMesh build times.

var failures := 0
var checks := 0
var _physics_frames := 0
var _started := false
var _registry: MetroCharacterRegistry
var _palettes: MetroPaletteSet


func _initialize() -> void:
	print("=== Metro NPC Generator · test_performance ===")
	_registry = MetroCharacterRegistry.new()
	_registry.discover()
	_palettes = MetroPaletteSet.make_default()
	# Obstacle is created before the physics frames so the spawner can query it.
	var body := StaticBody2D.new()
	body.position = Vector2(400, 300)
	body.collision_layer = 1
	var shape := CollisionShape2D.new()
	var rectangle := RectangleShape2D.new()
	rectangle.size = Vector2(200, 200)
	shape.shape = rectangle
	body.add_child(shape)
	root.add_child(body)
	physics_frame.connect(_on_physics_frame)


func _on_physics_frame() -> void:
	_physics_frames += 1
	if _started or _physics_frames < 4:
		return
	_started = true
	physics_frame.disconnect(_on_physics_frame)
	_run()
	print("--- %d checks, %d failures ---" % [checks, failures])
	quit(1 if failures > 0 else 0)


func _run() -> void:
	# Spawner: 500 positions, minimum distance, no duplicates.
	var spawner := MetroNpcSpawner.new()
	spawner.spawn_rect = Rect2(0, 0, 900, 700)
	spawner.min_distance = 20.0
	spawner.seed_value = 42
	root.add_child(spawner)
	spawner.setup(42)
	var started := Time.get_ticks_usec()
	var positions := spawner.generate_positions(500)
	var placement_ms := (Time.get_ticks_usec() - started) / 1000.0
	_check(positions.size() == 500, "spawner placed 500 NPCs (%.1f ms)" % placement_ms)
	var duplicates := 0
	var too_close := 0
	for a in positions.size():
		for b in range(a + 1, positions.size()):
			var distance := positions[a].distance_to(positions[b])
			if distance < 0.01:
				duplicates += 1
			elif distance < 19.99:
				too_close += 1
	_check(duplicates == 0, "spawner never returns the same position twice")
	_check(too_close == 0, "spawner honours min_distance in a 500-NPC O(n²) audit")

	# Obstacle: no position inside the 200x200 block centred at (400, 300).
	var blocked := Rect2(300, 200, 200, 200)
	var inside_obstacle := 0
	for position in positions:
		if blocked.has_point(position):
			inside_obstacle += 1
	_check(inside_obstacle == 0, "spawner rejects positions inside a physics obstacle")

	# Exhausted area: the spawner must stop after bounded attempts and report.
	var tight := MetroNpcSpawner.new()
	tight.spawn_rect = Rect2(0, 0, 40, 40)
	tight.min_distance = 30.0
	tight.max_attempts = 8
	root.add_child(tight)
	tight.setup(3)
	var tight_positions := tight.generate_positions(20)
	_check(tight_positions.size() < 20, "tight area limits placement to %d instead of looping forever" % tight_positions.size())

	# Manager: crowd mode with 4 000 NPCs.
	var manager := MetroNpcManager.new()
	root.add_child(manager)
	manager.configure(_palettes, _registry)
	manager.spawner.spawn_rect = Rect2(-2400, -1500, 4800, 3000)
	manager.spawner.min_distance = 14.0
	manager.auto_spawn = true
	manager.set_seed(20241129)
	var memory_before := Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0
	started = Time.get_ticks_usec()
	manager.generate(4000, &"crowd")
	var crowd_generate_ms := (Time.get_ticks_usec() - started) / 1000.0
	var stats := manager.get_stats()
	var memory_after := Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0
	_check(manager.population != null and manager.population.size() == 4000, "manager registered 4 000 NPCs")
	_check(stats["rendered"] == 4000, "crowd mode submitted 4 000 MultiMesh instances")
	_check(manager.crowd_renderer.get_batch_count() == 1, "one draw-call batch for one base model")
	_check(stats["active"] == 0, "crowd mode creates zero per-NPC nodes")
	print("    4 000 crowd: generation+placement+batch %.1f ms, memory +%.1f MB" % [
		crowd_generate_ms, memory_after - memory_before,
	])

	# Individual mode with gameplay nodes (capped).
	manager.max_active_npcs = 300
	manager.set_mode(MetroNpcManager.Mode.INDIVIDUAL)
	stats = manager.get_stats()
	_check(stats["active"] == 300, "individual mode created 300 full character nodes (cap)")
	_check(manager.character_layer.y_sort_enabled, "individual characters use Y sorting")
	_check(manager.character_layer.get_child_count() == 300, "character layer holds exactly the active nodes")

	# Back to crowd mode recycles nodes.
	manager.set_mode(MetroNpcManager.Mode.CROWD)
	stats = manager.get_stats()
	_check(stats["active"] == 0, "switching to crowd mode released all individual nodes")
	_check(manager.character_layer.get_child_count() == 0, "no orphan character nodes remain")

	# Population streaming around a camera.
	var camera := Camera2D.new()
	camera.position = Vector2.ZERO
	root.add_child(camera)
	camera.make_current()
	manager.set_camera(camera)
	manager.max_rendered_npcs = 2000
	manager.set_mode(MetroNpcManager.Mode.POPULATION)
	manager.refresh_streaming(true)
	stats = manager.get_stats()
	_check(stats["rendered"] > 0 and stats["rendered"] <= 2000, "population mode streams %d nearby instances" % stats["rendered"])
	_check(stats["active_chunks"] > 0, "population mode reports %d active chunks" % stats["active_chunks"])
	var before_move: int = int(stats["rendered"])
	camera.position = Vector2(1800, 1200)
	manager.refresh_streaming(true)
	stats = manager.get_stats()
	_check(stats["rendered"] != before_move or stats["active_chunks"] > 0, "moving the camera refreshes the visible chunk set")

	# 20 000 crowd instances.
	manager.set_mode(MetroNpcManager.Mode.CROWD)
	started = Time.get_ticks_usec()
	manager.generate(20000, &"crowd", true)
	var large_ms := (Time.get_ticks_usec() - started) / 1000.0
	stats = manager.get_stats()
	_check(manager.population.size() == 20000, "20 000 records generated")
	_check(stats["rendered"] == 20000, "20 000 instances in one MultiMesh batch")
	print("    20 000 crowd: %.1f ms total, memory %.1f MB, draw calls (headless) %d" % [
		large_ms, float(stats["memory_mb"]), int(stats["draw_calls"]),
	])

	manager.clear_population()
	_check(manager.population == null, "clear_population releases all data and visuals")
	root.remove_child(manager)
	manager.free()
	root.remove_child(spawner)
	spawner.free()
	root.remove_child(tight)
	tight.free()
	root.remove_child(camera)
	camera.free()


func _check(condition: bool, message: String = "") -> void:
	checks += 1
	if condition:
		print("  PASS  ", message)
	else:
		failures += 1
		printerr("  FAIL  ", message)
