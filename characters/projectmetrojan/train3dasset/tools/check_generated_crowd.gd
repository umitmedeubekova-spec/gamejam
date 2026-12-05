extends SceneTree
## Check for the generated passenger crowd. Run with:
##   DISPLAY=:0 godot --path . --rendering-driver opengl3 --script tools/check_generated_crowd.gd
##
## It verifies that game.tscn builds a reduced, globally unique population,
## that seated passengers fill every unreserved bench around the player, that
## standing/walking spawns are on a real floor and outside static collision,
## that the six MultiMesh batches hold all records with matching palette and
## animation custom data, and that seated/idle people do not move while walkers do.
##
## Under --headless the dummy renderer does not retain MultiMesh instance
## readback, so the transform/colour/custom-data assertions are skipped there;
## all record, placement, batch-count and state checks still run.

var _failures: Array[String] = []


func _init() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String, detail: String = "") -> void:
	if ok:
		print("  OK    ", label)
	else:
		_failures.append(label)
		print("  FAIL  ", label, "   ", detail)


func _wait_frames(count: int) -> void:
	for i in count:
		await physics_frame


func _walk(node: Node) -> Array[Node]:
	var nodes: Array[Node] = [node]
	for child in node.get_children():
		nodes.append_array(_walk(child))
	return nodes


func _run() -> void:
	print("== generated crowd ==")
	var watchdog := Timer.new()
	watchdog.wait_time = 120.0
	watchdog.one_shot = true
	watchdog.autostart = true
	watchdog.timeout.connect(func() -> void:
		push_error("checker timed out")
		quit(1))
	root.add_child(watchdog)

	var game: Node3D = load("res://game.tscn").instantiate()
	root.add_child(game)
	await _wait_frames(45)

	var crowd: GeneratedCrowd = game.get_node_or_null("GeneratedCrowd")
	var can_read_instances := DisplayServer.get_name() != "headless"
	_check(crowd != null, "the scene has a GeneratedCrowd node")
	if crowd == null:
		_finish()
		return
	_check(game.get_node_or_null("NpcCrowd") == null, "the old student-clone crowd is gone")
	var stats := crowd.get_stats()
	var records: Array = crowd.records
	var models: Array = crowd._models
	var batches: Array = crowd._batches
	var directions: Array = crowd.DIRECTIONS
	var floor_y: float = crowd._floor_y

	var record_count := records.size()
	_check(record_count == crowd.character_count, "the configured number of characters exists", str(record_count))
	_check(int(stats.get("count", 0)) == record_count, "stats report every character", str(stats))
	_check(int(stats.get("unique", 0)) == record_count, "stats report every tuple unique", str(stats))
	_check(int(stats.get("batches", 0)) == 6, "six model batches", str(stats))
	_check(int(stats.get("spawn_failures", -1)) == 0, "no failed spawns", str(stats))
	_check(models.size() == 6, "six character models loaded", str(models.size()))
	_check(batches.size() == 6, "six MultiMesh batches built", str(batches.size()))
	_check(crowd._mesh != null and crowd._mesh.get_surface_count() == 1,
		"the billboard mesh has one surface")
	if crowd._mesh != null and crowd._mesh.get_surface_count() == 1:
		var mesh_uvs: PackedVector2Array = crowd._mesh.surface_get_arrays(0)[Mesh.ARRAY_TEX_UV]
		_check(is_equal_approx(mesh_uvs[0].y, GeneratedCrowd.VISIBLE_BOTTOM_PX / GeneratedCrowd.CELL_SIZE_PX),
			"billboard crops the transparent foot padding", str(mesh_uvs[0].y))

	var unique := {}
	var model_counts := {}
	var skin_values := {}
	var upper_values := {}
	var lower_values := {}
	var batch_counts := {}
	var idle_count := 0
	var walk_count := 0
	var pause_count := 0
	var seated_count := 0
	var seat_used := {}
	var duplicate := ""
	var bad_palette := ""
	var bad_seat := ""
	var bad_floor := ""
	var bad_clear := ""
	var bad_transform := ""
	var bad_color := ""
	var bad_custom := ""
	var bad_key := ""
	var batch_sum := 0

	for batch_index in batches.size():
		var multimesh: MultiMesh = batches[batch_index]["multimesh"]
		var batch_node: MultiMeshInstance3D = batches[batch_index]["node"]
		batch_sum += multimesh.instance_count
		batch_counts[batch_index] = multimesh.instance_count
		_check(batch_node is MultiMeshInstance3D and multimesh.mesh == crowd._mesh,
			"batch %d has the shared billboard mesh" % batch_index)
		_check(batch_node.material_override is ShaderMaterial,
			"batch %d uses the palette shader" % batch_index)
		_check(batch_node.custom_aabb.size.length() > 1.0,
			"batch %d has a culling box" % batch_index)

	var body_clones := 0
	for child in crowd.get_children():
		if child is CharacterBody3D:
			body_clones += 1
	_check(body_clones == 0, "the crowd does not create CharacterBody3D clones", str(body_clones))
	_check(batch_sum == record_count, "the batches hold all instances", str(batch_sum))
	_check(crowd._walkers.size() == int(stats.get("walkers", -1)),
		"every walker is registered", str(crowd._walkers.size()))

	for index in records.size():
		var record: Dictionary = records[index]
		var model_index: int = record["model_index"]
		var model: Dictionary = models[model_index]
		var skin: int = record["skin"]
		var upper: int = record["upper"]
		var lower: int = record["lower"]
		var key := "%s:%d" % [record["model_id"], record["variant"]]
		if unique.has(key):
			duplicate = key
		unique[key] = true
		model_counts[record["model_id"]] = int(model_counts.get(record["model_id"], 0)) + 1
		skin_values[skin] = true
		upper_values[upper] = true
		lower_values[lower] = true
		if skin < 0 or skin >= GeneratedCrowd.SKIN_COUNT \
				or upper < 0 or upper >= GeneratedCrowd.UPPER_COUNT \
				or lower < 0 or lower >= GeneratedCrowd.LOWER_COUNT:
			bad_palette = "%d/%d/%d" % [skin, upper, lower]

		var position: Vector3 = record["position"]
		var state: String = "idle" if record["state"] == "pause" else record["state"]
		if state == "sit":
			var seat_index: int = record["seat_index"]
			if seat_index < 0 or seat_index >= crowd.seat_anchors.size():
				bad_seat = "%s has seat index %d" % [record["model_id"], seat_index]
			else:
				var seat: Dictionary = crowd.seat_anchors[seat_index]
				if position.distance_to(seat["sit"]) > 0.001:
					bad_seat = "%s stored %s seat %s" % [record["model_id"], position, seat["sit"]]
				if seat_used.has(seat_index):
					bad_seat = "seat %d used twice" % seat_index
				seat_used[seat_index] = true
			seated_count += 1
		else:
			if absf(position.y - floor_y) > 0.001:
				bad_floor = "%s at %s" % [record["model_id"], position]
			var hit: Dictionary = crowd._floor_hit(position.x, position.z)
			if not crowd._valid_floor(hit):
				bad_floor = "%s at %s, hit=%s" % [record["model_id"], position, hit]
			var spawn_position: Vector3 = record["spawn_position"]
			if not crowd._clear_at(spawn_position.x, spawn_position.z):
				bad_clear = "%s at %s" % [record["model_id"], spawn_position]

		var batch: int = record["batch"]
		var slot: int = record["slot"]
		if batch < 0 or batch >= batches.size():
			bad_key = "record %d batch %d" % [index, batch]
			continue
		var multimesh: MultiMesh = batches[batch]["multimesh"]
		if slot < 0 or slot >= multimesh.instance_count:
			bad_key = "record %d slot %d" % [index, slot]
			continue

		if can_read_instances:
			var transform: Transform3D = multimesh.get_instance_transform(slot)
			if transform.origin.distance_to(position) > 0.001:
				bad_transform = "%s stored %s drawn %s" % [record["model_id"], position, transform.origin]
			if absf(transform.basis.get_scale().x - float(record["scale"])) > 0.001:
				bad_transform = "scale %s vs %s" % [record["scale"], transform.basis.get_scale().x]

		if record["state"] == "idle":
			idle_count += 1
		elif record["state"] == "walk":
			walk_count += 1
		elif record["state"] == "pause":
			pause_count += 1
		var animation: Dictionary = model["animations"].get(
			"%s_%s" % [state, directions[record["direction"]]], {})
		if animation.is_empty():
			bad_key = "no %s animation for %s" % [state, record["model_id"]]
			continue

		if can_read_instances:
			var color: Color = multimesh.get_instance_color(slot)
			if roundi(color.r * 255.0) != skin \
					or roundi(color.g * 255.0) != upper \
					or roundi(color.b * 255.0) != lower \
					or roundi(color.a * 255.0) != int(animation["col"]):
				bad_color = "%s stored %d/%d/%d col %d got %s" % [record["model_id"], skin, upper, lower, animation["col"], color]

			var custom: Color = multimesh.get_instance_custom_data(slot)
			var phase := float(record["phase"])
			if roundi(custom.r * 255.0) != int(animation["row"]) \
					or roundi(custom.g * 255.0) != int(animation["frames"]) \
					or roundi(custom.a * 255.0) != int(roundi(float(animation["fps"]))) \
					or absf(custom.b - phase) > 0.01:
				bad_custom = "%s state %s row %d frames %d got %s" % [
					record["model_id"], state, animation["row"], animation["frames"], custom]

	_check(duplicate.is_empty(), "all %d (model, variant) tuples are unique" % record_count, duplicate)
	_check(unique.size() == record_count, "the uniqueness map has every entry", str(unique.size()))
	_check(model_counts.size() == 6, "all six models are represented", str(model_counts))
	_check(skin_values.size() >= 8, "skin palettes vary", str(skin_values.size()))
	_check(upper_values.size() >= 18, "upper-clothes palettes vary", str(upper_values.size()))
	_check(lower_values.size() >= 18, "lower-clothes palettes vary", str(lower_values.size()))
	_check(bad_palette.is_empty(), "every palette index is in range", bad_palette)
	_check(bad_floor.is_empty(), "every standing/walking character has its feet on the real floor", bad_floor)
	_check(bad_clear.is_empty(), "every standing/walking spawn is outside walls, benches and the player", bad_clear)
	_check(bad_seat.is_empty(), "every seated character is on a distinct real seat", bad_seat)
	_check(seated_count > 0, "passengers sit on the station and train seats", str(seated_count))
	_check(seated_count == int(stats.get("seated", -1)), "stats report every seated passenger", str(stats))
	_check(seated_count == crowd.seat_anchors.size(), "every unreserved seat is filled", str([seated_count, crowd.seat_anchors.size()]))
	_check(seat_used.size() == seated_count, "no seat is occupied twice", str(seat_used.size()))
	_check(int(stats.get("seats", 0)) == 208, "all 208 train/station seats are known", str(stats))
	_check(int(stats.get("free_seats", -1)) > 0, "some seats stay free for the player and spacing", str(stats.get("free_seats", -1)))
	var near_train_seats := 0
	for anchor in crowd.seat_anchors:
		if anchor["zone"] == "train_seat" and bool(anchor.get("back", false)):
			near_train_seats += 1
	_check(near_train_seats == 0, "the near cutaway bench stays clear", str(near_train_seats))
	var closest_seats := INF
	for a in crowd.seat_anchors.size():
		var first: Vector3 = crowd.seat_anchors[a]["sit"]
		for b in range(a + 1, crowd.seat_anchors.size()):
			var second: Vector3 = crowd.seat_anchors[b]["sit"]
			closest_seats = minf(closest_seats, Vector2(first.x - second.x, first.z - second.z).length())
	_check(closest_seats >= GeneratedCrowd.SEAT_MIN_SPACING - 0.001,
		"occupied seats keep visible space between them", str(closest_seats))
	if can_read_instances:
		_check(bad_transform.is_empty(), "every MultiMesh transform matches its record", bad_transform)
		_check(bad_color.is_empty(), "every instance carries its palette/atlas column", bad_color)
		_check(bad_custom.is_empty(), "every instance carries its animation row and fps", bad_custom)
	else:
		print("  SKIP  MultiMesh readback is unavailable under the dummy renderer")
	_check(bad_key.is_empty(), "every record has a valid batch, slot and animation", bad_key)
	var bad_clip := ""
	for model in models:
		var frames: SpriteFrames = model["frames"]
		var cell: Vector2 = model["cell"]
		for clip_name in model["animations"]:
			var clip_info: Dictionary = model["animations"][clip_name]
			for frame in int(clip_info["frames"]):
				var texture := frames.get_frame_texture(StringName(clip_name), frame) as AtlasTexture
				var expected := Vector2(
					int(clip_info["col"]) + frame,
					int(clip_info["row"])) * cell
				if texture == null or texture.region.position != expected:
					bad_clip = "%s %s frame %d expected %s" % [model["id"], clip_name, frame, expected]
	_check(bad_clip.is_empty(), "every animated clip advances one atlas cell at a time", bad_clip)
	_check(seated_count + idle_count + walk_count + pause_count == record_count,
		"all states are accounted for", str([seated_count, idle_count, walk_count, pause_count]))
	_check(idle_count == int(stats.get("idle", -1)), "stats report every standing passenger", str(idle_count))
	_check(walk_count + pause_count == int(stats.get("walkers", -1)),
		"stats report every walker including pauses", str([walk_count, pause_count]))
	_check(batch_counts.size() == 6, "six non-empty batches", str(batch_counts))
	for model_id in model_counts:
		_check(int(model_counts[model_id]) >= 5, "%s has a share" % model_id, str(model_counts[model_id]))

	var before: Array[Vector3] = []
	var before_states: Array[String] = []
	for record in records:
		before.append(record["position"])
		before_states.append(record["state"])
	await _wait_frames(45)
	var idle_moved := 0
	var walker_moved := 0
	var walker_out_of_lane := 0
	for index in records.size():
		var record: Dictionary = records[index]
		var position: Vector3 = record["position"]
		if before_states[index] in ["idle", "sit"] and record["state"] in ["idle", "sit"]:
			if position.distance_to(before[index]) > 0.01:
				idle_moved += 1
		elif record["state"] == "walk":
			if position.distance_to(before[index]) > 0.01:
				walker_moved += 1
		if record["state"] == "walk" or record["state"] == "pause":
			if position.z < float(record["lane_min"]) - 0.01 \
					or position.z > float(record["lane_max"]) + 0.01:
				walker_out_of_lane += 1
	_check(idle_moved == 0, "seated and idle passengers never move on the CPU", str(idle_moved))
	_check(walker_moved > 0, "walkers move along their lanes", str(walker_moved))
	_check(walker_out_of_lane == 0, "walkers stay inside their safe lanes", str(walker_out_of_lane))

	var blocked_lanes: Array[String] = []
	for platform_lane_x in [crowd._station_x - 2.75, crowd._station_x + 2.35]:
		var platform_z := -33.0
		while platform_z <= 33.0:
			if not crowd._static_clear_at(platform_lane_x, platform_z):
				blocked_lanes.append("platform %.2f/%.2f" % [platform_lane_x, platform_z])
				break
			platform_z += 0.5
	var train_lanes := {}
	for record in records:
		if record["zone"] == "train" and record["state"] in ["walk", "pause"]:
			var train_position: Vector3 = record["position"]
			var key := "%.2f|%.2f|%.2f" % [train_position.x, record["lane_min"], record["lane_max"]]
			train_lanes[key] = [train_position.x, record["lane_min"], record["lane_max"]]
	for key in train_lanes:
		var lane: Array = train_lanes[key]
		var train_lane_x: float = lane[0]
		var train_z: float = lane[1]
		while train_z <= float(lane[2]):
			if not crowd._static_clear_at(train_lane_x, train_z):
				blocked_lanes.append("train %.2f/%.2f" % [train_lane_x, train_z])
				break
			train_z += 0.5
	_check(blocked_lanes.is_empty(), "walker lanes are clear of static geometry", str(blocked_lanes))

	var old_nodes := 0
	for node in _walk(game):
		if node.get_script() != null and String(node.get_script().resource_path).contains("characters/npc"):
			old_nodes += 1
	_check(old_nodes == 0, "no old student-clone NPC script remains", str(old_nodes))

	_finish()


func _finish() -> void:
	print("== %d failure(s) ==" % _failures.size())
	for failure in _failures:
		print("  - ", failure)
	quit(1 if _failures.size() > 0 else 0)
