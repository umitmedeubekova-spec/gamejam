extends SceneTree
## Headless check for the playable scene. Run with:
##   godot --headless --path . --script tools/check_game.gd
##
## It boots game.tscn, drives the student with the real input actions and
## asserts the things that are easy to break by hand: floor collision, the
## camera framing, which animation row the movement picks, the cutaway, the
## door clip, and the goal trigger.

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


## How tall a 1 m vertical segment at `foot` comes out on the camera's image
## plane. An orthographic lens returns the same number everywhere; a perspective
## one returns a bigger number closer to the camera.
func _projected_height(camera: Camera3D, foot: Vector3) -> float:
	var to_camera := camera.global_transform.affine_inverse()
	var low := to_camera * foot
	var high := to_camera * (foot + Vector3.UP)
	if camera.projection == Camera3D.PROJECTION_ORTHOGONAL:
		return absf(high.y - low.y) / (camera.size * 0.5)
	return absf(high.y / -high.z - low.y / -low.z)


func _run() -> void:
	print("== playable scene ==")

	for action in ["move_forward", "move_back", "move_left", "move_right", "sprint", "interact", "emote", "sit", "restart"]:
		_check(InputMap.has_action(action), "input action '%s'" % action)

	var watchdog := Timer.new()
	watchdog.wait_time = 60.0
	watchdog.one_shot = true
	watchdog.autostart = true
	watchdog.timeout.connect(func() -> void:
		push_error("checker timed out")
		quit(1))
	root.add_child(watchdog)

	root.debug_draw = Viewport.DEBUG_DRAW_OVERDRAW
	debug_collisions_hint = true
	var game: Node3D = load("res://game.tscn").instantiate()
	root.add_child(game)
	_check(root.debug_draw == Viewport.DEBUG_DRAW_DISABLED and not debug_collisions_hint,
		"the game opens in the normal render view after editor diagnostics")
	await _wait_frames(30)

	# The ride controller books a two-to-three minute leg between stations and
	# holds the doors shut for the whole of it. This checker is about the car,
	# the camera and the platforms, so the ride is parked and never pulls out.
	var ride := game.get_node_or_null("CrowdRide")
	if ride != null:
		ride._state = CrowdRideController.RideState.END
		ride.set_process(false)
		ride.set_process_unhandled_input(false)
	# The random in-car crowd would claim the benches the sitting block below
	# uses, and a boarding wave still walking in from the platform can cross the
	# threshold later and claim one too. This checker is about the student, the
	# car and the camera, so stop the platform crowd and clear the ride.
	if game.crowd_spawner != null:
		game.crowd_spawner.end_ride()
		if game.station_crowd_layer != null:
			game.station_crowd_layer.process_mode = Node.PROCESS_MODE_DISABLED
		game.crowd_spawner._seat_claims.clear()
		game.crowd_spawner._station_seat_claims.clear()

	var camera: Camera3D = game.get_node("Camera3D")
	var student: CharacterBody3D = game.get_node("Student")
	var sprite: AnimatedSprite3D = student.get_node("Sprite")
	var train: Node3D = game.get_node("Train")
	var start: Vector3 = student.global_position

	# The rumble bounces the whole car, so the structural checks below want it at
	# rest; its own block starts it again.
	var car_root: Node3D = train.get_node("MetroTrain_4Cars")
	_check(game._rumble != null, "the scene builds a rumble player")
	if game._rumble != null:
		game._rumble.stop()
	await _wait_frames(2)
	_check(absf(car_root.position.y) < 0.002, "the car sits still with the rumble stopped", str(car_root.position))

	# --- camera -----------------------------------------------------------
	# The depth of the shot comes from the lens alone: a 35 mm side view that
	# frames the same 6,2 m of carriage as the flat version did.
	_check(camera.projection == Camera3D.PROJECTION_PERSPECTIVE, "camera is perspective, so the car has depth")
	_check(absf(camera.fov - rad_to_deg(2.0 * atan(12.0 / 35.0))) < 0.05, "camera has the 35 mm lens", str(camera.fov))
	_check(is_equal_approx(camera.rotation_degrees.x, -45.0), "camera pitch -45 deg", str(camera.rotation_degrees))
	_check(is_equal_approx(camera.rotation_degrees.y, 90.0), "camera is square to the car, no swing", str(camera.rotation_degrees.y))
	_check(camera.global_position.distance_to(game._desired_camera_position()) < 0.5,
		"camera continuously follows the student on spawn", str(camera.global_position))
	_check(absf(camera.global_position.distance_to(student.global_position + Vector3.UP * 0.95) - game.camera_distance) < 0.7,
		"camera sits at the original follow distance", str(camera.global_position))
	_check(game.find_child("CarVignette", true, false) == null, "no carriage vignette overlay")
	# The car runs across the screen rather than away from it: screen-right is -Z.
	_check(camera.global_basis.x.dot(Vector3(0.0, 0.0, 1.0)) < -0.99, "the car runs across the screen", str(camera.global_basis.x))
	# Depth is real: a metre 10 m out projects bigger than the same metre 15 m
	# out, by the lens ratio. Measured on the camera axis in camera space, so the
	# size of the headless viewport does not matter.
	var eye := camera.global_position
	var fwd := -camera.global_basis.z.normalized()
	var near_span := _projected_height(camera, eye + fwd * 10.0)
	var far_span := _projected_height(camera, eye + fwd * 15.0)
	_check(near_span > far_span * 1.4 and near_span < far_span * 1.7, "the lens draws near bigger than far", "%s vs %s" % [near_span, far_span])

	var sprite_up: Vector3 = sprite.global_basis.y.normalized()
	_check(sprite_up.distance_to(Vector3.UP) < 0.01, "sprite stands upright", str(sprite_up))
	var sprite_normal := Vector3(sprite.global_basis.z.x, 0.0, sprite.global_basis.z.z).normalized()
	var camera_back := Vector3(camera.global_basis.z.x, 0.0, camera.global_basis.z.z).normalized()
	_check(sprite_normal.dot(camera_back) > 0.99 and absf(sprite.global_basis.z.y) < 0.01, "sprite faces the camera", str(sprite.global_basis.z))
	# 64 px * 0.028 half height, minus the 0.012 sink that keeps the bottom edge
	# from z-fighting with the floor.
	_check(sprite.global_position.distance_to(student.global_position + Vector3.UP * 0.884) < 0.01, "sprite is anchored on the feet", str(sprite.global_position - student.global_position))
	_check(absf(sprite.global_position.x - student.global_position.x) < 0.01, "sprite does not lean off the student")

	# Walking into the far wall used to push the sprite's head through it.
	student.global_position = Vector3(-0.3, 1.16, 34.0)
	await _wait_frames(3)
	var head_top: Vector3 = sprite.global_position + Vector3.UP * 0.908
	_check(head_top.x > -1.26 and head_top.y < 3.4, "head stays inside the car at the far wall", str(head_top))
	student.global_position = start
	await _wait_frames(3)

	# --- cutaway ----------------------------------------------------------
	var interior: MeshInstance3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_Interior")
	var ceiling_hidden := false
	for surface in interior.mesh.get_surface_count():
		var material := interior.mesh.surface_get_material(surface)
		if material and String(material.resource_name) == "Ceiling_White" and interior.get_surface_override_material(surface) != null:
			ceiling_hidden = true
	_check(ceiling_hidden, "ceiling is cut away")
	var body: MeshInstance3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_Body")
	var undercarriage: MeshInstance3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_Undercarriage")
	var body_roof_surfaces := 0
	for surface in body.mesh.get_surface_count():
		var material := body.mesh.surface_get_material(surface)
		if material != null and String(material.resource_name) in ["Roof_Grey", "Roof_Equipment", "Underframe"]:
			body_roof_surfaces += 1
	_check(body_roof_surfaces == 0, "roof surface and hatch boxes are gone from the body",
		"%d surfaces" % body_roof_surfaces)
	_check(_surface_overridden(undercarriage, "Underframe") == false, "the undercarriage stays solid")

	_check(train.get_node_or_null("MetroTrain_4Cars/Gangway_01/Gangway01_Roof") == null,
		"gangway roof mesh is removed")

	# Lamps, displays, station signs and every other element that was mounted on
	# the removed roof are cut from the scene entirely, so the top-down camera
	# looks into a clean aisle instead of a lid of floating boxes.
	var roof_clear := true
	for number in [1, 2, 3, 4]:
		for suffix in ["_Lighting", "_Displays", "_Roof"]:
			var path := "MetroTrain_4Cars/Car_%02d/Car%02d%s" % [number, number, suffix]
			roof_clear = roof_clear and train.get_node_or_null(path) == null
	# The black housings go with the roof, but the green route header itself stays:
	# it is the one readable element the top-down camera needs up there.
	var sign_visible := false
	for sign in train.find_children("StationSign", "MeshInstance3D", true, false):
		sign_visible = sign_visible or (sign as Node3D).is_visible_in_tree()
	for frame in train.find_children("StationSignFrame", "MeshInstance3D", true, false):
		roof_clear = roof_clear and not (frame as Node3D).is_visible_in_tree()
	_check(roof_clear, "roof housings, lamps and displays are removed")
	_check(sign_visible, "the green route header is still shown")

	# The grab rails keep their far half, but no near-side ghost: the ghost carried
	# the long ceiling pipe and its brackets across the top of the shot.
	var rails_ok := true
	for rails in train.find_children("*_Handrails", "MeshInstance3D", true, false):
		var rails_node := rails as MeshInstance3D
		rails_ok = rails_ok and rails_node.is_visible_in_tree()
		for child in rails_node.find_children("NearShell", "MeshInstance3D", false, false):
			rails_ok = false
	_check(rails_ok, "grab rails keep the far half and no near ghost")

	# At 45 degrees the near wall and the near seat row would cover the student, so
	# the near half of the shell is culled at load time. Nothing of it may survive.
	var solid := _shell_triangles(train, 1.0, false)
	_check(solid.near == 0, "no solid shell left on the near side", "%d triangles" % solid.near)
	_check(solid.far > 400, "far wall and far seats are still solid", "%d triangles" % solid.far)
	var ghost_shell := _shell_triangles(train, 1.0, true)
	_check(ghost_shell.near > 400 and ghost_shell.far == 0, "near shell is kept as a ghost", str(ghost_shell))
	_check(_ghosts_translucent(train), "ghost shell is translucent")
	var panel_alpha := _ghost_alpha(train, "Body_DarkBlue_Near")
	var frame_alpha := _ghost_alpha(train, "Black_Trim_Near")
	var bench_alpha := _ghost_alpha(train, "Seat_Blue_Near")
	# Big panels only whisper (they fogged the whole shot), while the near wall's
	# frames, brackets and rails stay readable - that is what says "wall".
	_check(panel_alpha <= 0.15, "near wall panels are almost clear", str(panel_alpha))
	_check(frame_alpha >= 0.35 and frame_alpha > panel_alpha, "near window frames are restored", str(frame_alpha))
	_check(_ghost_alpha(train, "Chrome_Near") >= 0.35, "near grab rails and poles are restored")
	_check(_ghost_alpha(train, "Steel_Dark_Near") >= 0.25, "near side steelwork is restored")
	_check(_ghost_alpha(train, "Seat_Frame_Near") >= 0.15, "near seat frames are restored")
	_check(bench_alpha <= 0.2, "the near bench does not veil the legs", str(bench_alpha))
	_check(_ghost_draw_order_is_fixed(train), "ghost draw order is fixed per material")
	var priorities := {}
	var unique_priority := true
	for material in game._ghost_materials:
		unique_priority = unique_priority and not priorities.has(material.render_priority)
		priorities[material.render_priority] = true
	_check(unique_priority, "every ghost material has its own blend order")
	var blob: MeshInstance3D = student.get_node("BlobShadow")
	_check(blob.mesh.material.render_priority < 0, "the contact patch blends before the ghost shell", str(blob.mesh.material.render_priority))

	# Panels modelled flush with the shell behind them share a plane with it and
	# fight for the depth buffer; the rumble makes that fight crawl on screen.
	var flicker := _coplanar_faces(train, 1.0)
	_check(flicker == 0, "no coplanar faces left to z-fight", "%d pairs" % flicker)

	# Both opacity groups can be dialled in game with [ ] and , .
	var tune_label: Label = game.get_node("HUD/Tune")
	_check(tune_label.text.contains("%"), "opacity readout is on the HUD", tune_label.text)
	game._step_opacity(game._ghost_materials, 0.1)
	var stepped := _ghost_alpha(train, "Seat_Blue_Near")
	_check(stepped > panel_alpha, "near side opacity steps up", "%s -> %s" % [panel_alpha, stepped])
	game._step_opacity(game._ghost_materials, -0.1)
	_check(_max_x_of_surface(train.get_node("MetroTrain_4Cars/Car_01/Car01_Interior"), "Floor_Lino") > 1.1, "the car floor stays whole")
	var near_door: Node3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_DoorRight_02_A")
	var far_door: Node3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_DoorLeft_02_A")
	_check(_opaque_triangles(near_door) == 0, "near door leaves are ghosted", "%d triangles" % _opaque_triangles(near_door))
	_check(near_door.get_node_or_null("NearShell") != null, "near door leaves have a ghost copy")
	_check(far_door.visible and far_door.mesh.get_surface_count() > 0, "far door leaves are drawn")
	_check(game._whistle_zone != null and game._whistle_player.stream != null,
		"platform whistle zone exists with a generated stream")

	# Transparent helper meshes must not stay on: they still cast opaque shadows.
	var helpers_visible := 0
	for node in _walk(train):
		if not node is MeshInstance3D or node.mesh == null or not node.visible:
			continue
		var helper_mesh: Mesh = node.mesh
		var draws := false
		for surface in helper_mesh.get_surface_count():
			var material := helper_mesh.surface_get_material(surface)
			if material is BaseMaterial3D and (material as BaseMaterial3D).albedo_color.a < 0.02:
				continue
			draws = true
		if not draws and helper_mesh.get_surface_count() > 0:
			helpers_visible += 1
	_check(helpers_visible == 0, "no transparent helper mesh left casting shadows", str(helpers_visible))

	var bodies := 0
	for node in _walk(train):
		if node is StaticBody3D:
			bodies += 1
	# The roof meshes are deleted outright, and the roof collision bodies went
	# with them; the remaining bodies are all the player can ever touch.
	_check(bodies == 20, "all remaining train collision bodies kept", str(bodies))

	# --- walking ----------------------------------------------------------
	_check(student.is_on_floor(), "student stands on the car floor", str(student.global_position))
	_check(is_equal_approx(snappedf(student.global_position.y, 0.01), 1.1), "feet on the 1.10 m floor", str(student.global_position.y))

	var car_cam_before := camera.global_position
	Input.action_press("move_forward")
	await _wait_frames(30)
	var walk_deep: StringName = sprite.animation
	var walk_deep_flip: bool = sprite.flip_h
	await _wait_frames(20)
	Input.action_release("move_forward")
	await _wait_frames(2)
	_check(student.global_position.x < start.x - 0.2, "W steps away from the camera", str(student.global_position.x))
	_check(walk_deep == &"walk_back", "walking away plays walk_back", str(walk_deep))
	_check(not walk_deep_flip, "walk_back is not mirrored")
	_check(camera.global_position.distance_to(car_cam_before) > 0.2,
		"camera follows while walking inside the car", str(camera.global_position))

	Input.action_press("move_right")
	await _wait_frames(25)
	var walk_side: StringName = sprite.animation
	var walk_side_flip: bool = sprite.flip_h
	var walk_along: float = student.global_position.z - start.z
	Input.action_release("move_right")
	await _wait_frames(2)
	_check(walk_along < -0.5, "D walks down the car toward the exit", str(walk_along))
	_check(walk_side == &"walk_side" and not walk_side_flip, "D plays the right-facing side walk", "%s flip=%s" % [walk_side, walk_side_flip])

	Input.action_press("move_left")
	await _wait_frames(25)
	var walk_left: StringName = sprite.animation
	var walk_left_flip: bool = sprite.flip_h
	Input.action_release("move_left")
	await _wait_frames(15)
	_check(walk_left == &"walk_side" and walk_left_flip, "A mirrors the side walk", "%s flip=%s" % [walk_left, walk_left_flip])
	_check(sprite.animation == &"idle_side", "stopping returns to the idle row", str(sprite.animation))

	Input.action_press("move_forward")
	Input.action_press("move_right")
	await _wait_frames(20)
	var walk_diag: StringName = sprite.animation
	var walk_diag_flip: bool = sprite.flip_h
	Input.action_release("move_forward")
	Input.action_release("move_right")
	await _wait_frames(5)
	_check(walk_diag == &"walk_back34" and not walk_diag_flip, "diagonals use the 3/4 row", "%s flip=%s" % [walk_diag, walk_diag_flip])

	# --- cadence and grounding --------------------------------------------
	_check(sprite.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, "the student casts a real shadow", str(sprite.cast_shadow))
	Input.action_press("move_right")
	await _wait_frames(20)
	var walk_scale: float = sprite.speed_scale
	_check(walk_scale > 0.85 and walk_scale < 1.3, "walk cycle keeps up with walking pace", str(walk_scale))
	Input.action_press("sprint")
	await _wait_frames(25)
	var sprint_scale: float = sprite.speed_scale
	_check(sprint_scale > walk_scale * 1.3, "the cycle speeds up with the sprint", "%s -> %s" % [walk_scale, sprint_scale])
	Input.action_release("sprint")
	Input.action_release("move_right")
	await _wait_frames(10)

	# --- rumble -----------------------------------------------------------
	var rumble: AnimationPlayer = game._rumble
	var rumble_clip: Animation = rumble.get_animation("Vibration") if rumble else null
	_check(rumble_clip != null and rumble_clip.get_track_count() == 2, "rumble clip keeps only the car tracks", str(rumble_clip.get_track_count() if rumble_clip else -1))
	_check(rumble_clip != null and rumble_clip.loop_mode == Animation.LOOP_LINEAR, "rumble loops")
	if rumble != null:
		rumble.play("Vibration")
	var low := INF
	var high := -INF
	for i in 90:
		await physics_frame
		low = minf(low, car_root.position.y)
		high = maxf(high, car_root.position.y)
	_check(rumble != null and rumble.is_playing(), "rumble keeps running")
	_check(high - low > 0.01 and high - low < 0.3, "the car visibly vibrates", str(high - low))

	# --- doors ------------------------------------------------------------
	var doors_left: Node3D = train.get_node("MetroTrain_4Cars/Doors_Left")
	var doors_right: Node3D = train.get_node("MetroTrain_4Cars/Doors_Right")
	var near_leaf: Node3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_DoorRight_02_A")
	# The timetable opens the station-side doors as soon as the train is at the
	# platform, so the E-toggle test below has to start from the closed state.
	if game._door_open["left"]:
		game._set_left_doors(false)
		await _wait_frames(85)
	var door_start := doors_left.position
	var near_start := near_leaf.position
	var near_panel_start := doors_right.position
	student.global_position = Vector3(-0.6, 1.15, 26.0)
	await _wait_frames(3)
	var anim: AnimationPlayer = train.get_node("AnimationPlayer")
	game._toggle_doors()
	await _wait_frames(3)
	_check(anim.current_animation == "Doors_Left_Open", "E plays the station-side door clip", str(anim.current_animation))
	await _wait_frames(85)
	_check(doors_left.position.distance_to(door_start) > 0.5, "station-side collision panel rides the clip", str(doors_left.position))
	_check(near_leaf.position.distance_to(near_start) < 0.05,
		"the camera-side door leaves stay closed at this station", str(near_leaf.position - near_start))
	_check(doors_right.position.distance_to(near_panel_start) < 0.05,
		"the camera-side collision panel stays closed", str(doors_right.position))

	# The asset has a 1.3 m invisible guard along each platform edge. The near one
	# crosses the train doorway, so the student would hit it while stepping out.
	# Probe the centre of an actually open pair of leaves, not a wall bay.
	var far_b: Node3D = train.get_node("MetroTrain_4Cars/Car_01/Car01_DoorLeft_02_B")
	var door_z := (far_door.global_position.z + far_b.global_position.z) * 0.5
	var space := student.get_world_3d().direct_space_state
	var query := PhysicsRayQueryParameters3D.create(Vector3(-0.9, 1.6, door_z), Vector3(-1.8, 1.6, door_z))
	var doorway_hit := space.intersect_ray(query)
	var hit_node := doorway_hit.get("collider") as Node
	var hit_label := "none"
	if hit_node != null:
		var parent := hit_node.get_parent()
		hit_label = "%s/%s" % [parent.name if parent != null else "?", hit_node.name]
	_check(doorway_hit.is_empty(), "the far doorway is clear for exiting", hit_label)

	# Walk through the real doorway, not just a ray: the capsule has to clear the
	# threshold and end up standing on the station platform.
	student.global_position = Vector3(-0.6, 1.15, door_z)
	await _wait_frames(3)
	Input.action_press(&"move_forward")
	await _wait_frames(60)
	Input.action_release(&"move_forward")
	await _wait_frames(4)
	_check(student.global_position.x < -1.7 and student.is_on_floor(),
		"the student can step out onto the platform", str(student.global_position))
	_check(camera.global_position.distance_to(game._desired_camera_position()) < 0.8,
		"camera keeps following on the platform", str(camera.global_position))

	game._toggle_doors()
	await _wait_frames(85)
	_check(doors_left.position.distance_to(door_start) < 0.05, "E closes the station-side doors again", str(doors_left.position))
	_check(near_leaf.position.distance_to(near_start) < 0.05,
		"the camera-side doors never moved", str(near_leaf.position))

	# --- sitting ----------------------------------------------------------
	# One anchor per cushion: 40 seats in each of the four cars.
	_check(game._seats.size() == 160, "every bench cushion is a seat", str(game._seats.size()))
	# Both benches along the aisle are seats: the solid far one and the ghosted
	# near one, whose passenger is drawn from behind.
	student.global_position = Vector3(0.0, 1.15, 24.7)
	await _wait_frames(3)
	_check(game._nearest_seat().is_empty(), "no sitting from mid-aisle, out of arm's reach")
	student.global_position = Vector3(-0.35, 1.15, 24.7)
	await _wait_frames(3)
	var seat: Dictionary = game._nearest_seat()
	_check(not seat.is_empty(), "the far bench is within reach when standing at it")
	_check(not seat.is_empty() and signf(seat["sit"].x) < 0.0, "sitting picks the visible far bench", str(seat.get("sit", Vector3.ZERO)))
	_check(not seat.is_empty() and not seat["back"], "the far bench is sat facing the camera", str(seat.get("back")))
	var seat_spot: Vector3 = seat["sit"] if not seat.is_empty() else student.global_position
	var bench_x := student.global_position.x
	var bench_y := student.global_position.y
	# The seated clip draws the hips below the sprite origin, so the node parks
	# this much above the floor for them to land on the cushion.
	var sit_lift: float = student.get_script().get_script_constant_map()["SIT_HIP_LIFT"]
	game._toggle_sit()
	await _wait_frames(2)
	_check(sprite.animation == &"sit_down", "F plays the sit-down clip", str(sprite.animation))
	_check(not sprite.sprite_frames.get_animation_loop(&"sit_down") \
			and not sprite.sprite_frames.get_animation_loop(&"stand_up"), "the sit transitions are one-shot clips")
	_check(not student.is_seated() and not student.can_sit(), "sitting down leans onto the bench instead of snapping")
	_check(not sprite.flip_h, "the seated student faces the aisle")
	await _wait_frames(60)
	_check(student.is_seated(), "the student ends up seated")
	_check(sprite.animation == &"sit_front_idle", "he holds the backpack on his lap, front row", str(sprite.animation))
	_check(absf(student.global_position.y - (bench_y + sit_lift)) < 0.05, "the seated body is parked on the cushion, not on the floor", str(student.global_position.y))
	_check(student.global_position.distance_to(Vector3(seat_spot.x, bench_y + sit_lift, seat_spot.z)) < 0.05, "the student sits at the bench spot", str(student.global_position - seat_spot))
	var seated_at := student.global_position
	Input.action_press("move_right")
	await _wait_frames(12)
	Input.action_release("move_right")
	_check(student.global_position.distance_to(seated_at) < 0.02, "sitting locks the walk input", str(student.global_position - seated_at))
	game._toggle_sit()
	await _wait_frames(2)
	_check(sprite.animation == &"stand_up", "F plays the stand-up clip", str(sprite.animation))
	await _wait_frames(60)
	_check(not student.is_seated() and student.can_sit(), "the student is back on their feet")
	_check(sprite.animation.begins_with("idle"), "the student stands facing the aisle", str(sprite.animation))
	_check(absf(student.global_position.x - bench_x) < 0.2, "standing up returns to where the student sat", "%s vs %s" % [student.global_position.x, bench_x])
	_check(absf(student.global_position.x) < 0.5, "standing up stays in the aisle", str(student.global_position.x))
	_check(student.is_on_floor(), "the aisle spot is on the floor", str(student.global_position))

	# --- sitting on the bench across the aisle ----------------------------
	# Same bench, other wall: the passenger's back is to the camera, so the back
	# row holds the seat.
	student.global_position = Vector3(0.35, 1.15, 24.7)
	await _wait_frames(6)
	var near_seat: Dictionary = game._nearest_seat()
	_check(not near_seat.is_empty() and signf(near_seat["sit"].x) > 0.0, "the near bench is a seat too", str(near_seat.get("sit", Vector3.ZERO)))
	_check(not near_seat.is_empty() and near_seat["back"], "the near bench is sat with the back to the camera", str(near_seat.get("back")))
	var near_spot: Vector3 = near_seat["sit"] if not near_seat.is_empty() else student.global_position
	var near_y := student.global_position.y
	game._toggle_sit()
	await _wait_frames(2)
	_check(sprite.animation == &"sit_down", "F lowers onto the near bench through the same clip", str(sprite.animation))
	await _wait_frames(60)
	_check(student.is_seated(), "the student ends up seated on the near bench")
	_check(sprite.animation == &"sit_back_idle", "the near seat holds the back row, backpack still on", str(sprite.animation))
	_check(absf(student.global_position.x - near_spot.x) < 0.05, "the near bench spot is on its own side", str(student.global_position.x))
	_check(absf(student.global_position.y - (near_y + sit_lift)) < 0.05, "the near seat is parked at the same lift", str(student.global_position.y))
	game._toggle_sit()
	await _wait_frames(60)
	_check(not student.is_seated() and student.can_sit(), "F stands the student up off the near bench")
	_check(sprite.animation == &"idle_back", "he stays turned away from the camera after standing", str(sprite.animation))
	_check(absf(student.global_position.x) < 0.5, "standing up from the near bench stays in the aisle", str(student.global_position.x))

	# --- headphones -------------------------------------------------------
	# Q takes the headphones off and puts them back on. Every clip of the pack
	# has an off twin in the sheet (see tools/make_headphone_frames.py): the
	# cups are painted out of every frame, not just the idles, so walking and
	# sitting are drawn without them too. The transition borrows the
	# hands-at-the-ears frames from `headphones_failing`.
	var frames: SpriteFrames = sprite.sprite_frames
	var clips: Array[StringName] = []
	for hp_view in ["front", "side", "back"]:
		clips.append(StringName("headphones_off_%s" % hp_view))
		clips.append(StringName("headphones_on_%s" % hp_view))
		clips.append(StringName("off_idle_%s" % hp_view))
	var missing: Array[String] = []
	for clip in clips:
		if not frames.has_animation(clip):
			missing.append(String(clip))
	var no_twin: Array[String] = []
	for clip in frames.get_animation_names():
		if clip.begins_with("off_") or clip.begins_with("headphones_"):
			continue
		if not frames.has_animation(StringName("off_" + clip)):
			no_twin.append(clip)
	_check(no_twin.is_empty(), "every clip has a twin with the headphones off", str(no_twin))
	_check(missing.is_empty(), "every headphone clip is in the sheet", str(missing))
	_check(not frames.get_animation_loop(&"headphones_off_front") \
			and not frames.get_animation_loop(&"headphones_on_front"), "the headphone transitions are one-shot clips")
	_check(frames.get_frame_count(&"headphones_off_front") == 5, "take-off is hands-to-ears and back down", str(frames.get_frame_count(&"headphones_off_front")))
	for hp_view in ["side", "back"]:
		_check(frames.get_frame_count(StringName("headphones_off_%s" % hp_view)) == 4,
			"the %s take-off has hands-at-the-ears frames" % hp_view,
			str(frames.get_frame_count(StringName("headphones_off_%s" % hp_view))))
	var off_frame: Texture2D = frames.get_frame_texture(&"off_idle_front", 0)
	var sheet_height := (off_frame as AtlasTexture).atlas.get_size().y
	_check(sheet_height >= 4672, "the sheet grew the off rows", str(sheet_height))
	_check((off_frame as AtlasTexture).region.position.y >= 2368, "the off poses are drawn from the new rows", str((off_frame as AtlasTexture).region.position))

	# Standing: Q runs the clip for whichever view the student idles in and lands
	# on the bare-headed idle.
	student.global_position = Vector3(-0.3, 1.15, 24.7)
	await _wait_frames(30)
	var sector := absi(student._facing_sector)
	var hp_view := "back" if sector <= 1 else ("side" if sector == 2 else "front")
	var idle_clip := &"idle_%s" % hp_view
	student.toggle_headphones()
	await _wait_frames(2)
	_check(sprite.animation == StringName("headphones_off_%s" % hp_view), "Q runs the take-off clip", str(sprite.animation))
	_check(student.has_headphones_off(), "the headphones are off as soon as the clip starts")
	await _wait_frames(45)
	_check(sprite.animation == StringName("off_idle_%s" % hp_view), "the student is left standing without the headphones", str(sprite.animation))
	student.toggle_headphones()
	await _wait_frames(2)
	_check(sprite.animation == StringName("headphones_on_%s" % hp_view), "Q runs the put-on clip", str(sprite.animation))
	await _wait_frames(45)
	_check(sprite.animation == idle_clip and not student.has_headphones_off(), "the headphones are back on the head", str(sprite.animation))

	# Walking keeps the state: the walk rows have off twins too, and the walk
	# input must not cut the take-off clip short.
	student.toggle_headphones()
	await _wait_frames(2)
	var take_off := StringName("headphones_off_%s" % hp_view)
	Input.action_press("move_left")
	await _wait_frames(4)
	_check(sprite.animation == take_off, "walking does not cut the take-off short", str(sprite.animation))
	await _wait_frames(45)
	_check(sprite.animation.begins_with("off_walk"), "walking without the cups has its own row", str(sprite.animation))
	Input.action_release("move_left")
	await _wait_frames(25)
	_check(student.has_headphones_off(), "walking keeps the headphones off", str(sprite.animation))

	# Seated rows have off twins as well, so the state is carried onto the bench
	# (the key itself stays dead there: no seated hands-at-the-ears drawing).
	student.global_position = Vector3(-0.35, 1.15, 24.7)
	await _wait_frames(6)
	game._toggle_sit()
	await _wait_frames(4)
	_check(sprite.animation.begins_with("off_sit_"), "sitting without the cups uses the off sit row", str(sprite.animation))
	await _wait_frames(60)
	var seated_clip: StringName = sprite.animation
	if student.is_seated():
		student.toggle_headphones()
		await _wait_frames(4)
		_check(sprite.animation == seated_clip, "Q does nothing while seated", str(sprite.animation))
		game._toggle_sit()
		await _wait_frames(4)
		_check(sprite.animation == &"off_stand_up", "standing up without the cups uses the off stand row", str(sprite.animation))
		await _wait_frames(60)
	student.respawn()
	await _wait_frames(10)
	_check(not student.has_headphones_off(), "respawn puts the headphones back on")

	# --- station ----------------------------------------------------------
	var station: Node3D = game.get_node_or_null("Station")
	_check(station != null, "the real station is in the train scene")
	if station != null:
		var walls: MeshInstance3D = station.get_node_or_null("Walls")
		var has_wall_cutaway := false
		if walls != null:
			for surface in walls.mesh.get_surface_count():
				var material := walls.get_active_material(surface) as ShaderMaterial
				if material != null and material.get_shader_parameter("wall_cutaway") == true:
					has_wall_cutaway = true
		_check(has_wall_cutaway, "the foreground station wall can clear the view into the train")
	student.global_position = Vector3(0.0, 1.16, 34.0)
	await _wait_frames(4)
	_check(is_equal_approx(game._station_view_position.x, 0.0)
		and is_equal_approx(game._station_view_position.z, 34.0),
		"station cutaway follows the student in the carriage")
	student.global_position = Vector3(-3.0, 1.6, 26.0)
	await _wait_frames(30)
	_check(is_equal_approx(game._station_view_position.x, -3.0)
		and is_equal_approx(game._station_view_position.z, 26.0),
		"station cutaway follows the student on the platform too")
	_check(student.is_on_floor() and absf(student.global_position.y - 1.1) < 0.06,
		"the station platform is solid", str(student.global_position))

	# --- atmosphere -------------------------------------------------------
	# The mood is dressing: it must not touch the loop, but every part of it has
	# to exist, line up with the model and switch off on its own.
	var atmosphere: Node3D = game.get_node("Atmosphere")
	_check(atmosphere != null, "the atmosphere layer is in the scene")
	var consts: Dictionary = atmosphere.get_script().get_script_constant_map()
	var post: CanvasLayer = atmosphere.get_node("MoodPost")
	var hud_layer: CanvasLayer = game.get_node("HUD")
	_check(post != null and post.layer < hud_layer.layer, "post grade draws under the HUD")
	_check(post.get_child_count() == 1, "the grain is one quad", str(post.get_child_count()))
	_check(post.get_node("Grain").material is ShaderMaterial, "the grain quad runs its shader")
	var train_node: Node3D = game.get_node("Train")
	var fills: Array = train_node.get("_fills")
	_check(fills.size() == 4, "each car gets a broad fill light", str(fills.size()))
	var fill_ok := true
	for light in fills:
		var omni := light as OmniLight3D
		if omni == null or omni.light_energy <= 0.0 \
				or omni.light_color.r - omni.light_color.b > 0.08 or omni.shadow_enabled:
			fill_ok = false
	_check(fill_ok, "the fills use near-neutral white and cast no shadows")
	_check(train_node.get("_spots").size() == 12, "each car has three ceiling lights")

	var spots: Array = atmosphere.get("_lamp_spots")
	var lamps: Array = atmosphere.get("_lamps")
	_check(spots.size() >= 12, "lamp positions come from the authored lamp bars", str(spots.size()))
	_check(lamps.size() == int(consts["LAMP_LIGHTS"]), "only a few real lamps are lit", str(lamps.size()))
	var lit := 0
	for lamp in lamps:
		if lamp.visible and lamp.light_energy > 0.01:
			lit += 1
	_check(lit >= 1, "a warm lamp is lit next to the student", str(lit))
	var pools: Array = atmosphere.get("_pools")
	var shown := 0
	for pool in pools:
		if pool.visible:
			shown += 1
	_check(shown >= 2 and shown < pools.size(), "only the pools around the student are drawn", "%d of %d" % [shown, pools.size()])
	_check(not pools.is_empty() and pools[0].get_parent() == train_node,
		"the light pools follow the moving train")
	train_node.trigger_blackout()
	await _wait_frames(84)
	var emergency: Array = train_node.get("_emergency")
	_check(emergency.size() == 4 and emergency.all(func(light: OmniLight3D) -> bool: return light.visible),
		"each carriage keeps a red light in emergency mode")
	_check(lamps.all(func(light: OmniLight3D) -> bool: return not light.visible),
		"normal atmosphere lights go out during the train blackout")
	train_node.restore_lights()
	await _wait_frames(12)

	var dust: CPUParticles3D = atmosphere.get_node("MoodDust")
	_check(dust != null and dust.emitting and dust.amount > 0, "dust hangs in the light")

	atmosphere.call("_toggle", "grain")
	_check(not post.get_node("Grain").visible, "the grain switches off on its own")
	atmosphere.call("_toggle", "grain")
	atmosphere.call("_toggle", "lamps")
	_check(not lamps[0].visible and not pools[0].visible, "the lamps switch off on their own")
	atmosphere.call("_toggle", "lamps")
	atmosphere.call("_toggle", "dust")
	await _wait_frames(2)
	_check(not dust.visible, "the dust switches off on its own")
	atmosphere.call("_toggle", "dust")

	var env: Environment = (game.get_node("WorldEnvironment") as WorldEnvironment).environment
	atmosphere.call("_toggle", "grade")
	_check(not env.adjustment_enabled, "the grade switches off on its own")
	atmosphere.call("_toggle", "grade")
	_check(env.adjustment_enabled and env.adjustment_saturation > 0.9,
		"the grade preserves the colour of station and train materials")

	var ambience: AudioStreamPlayer = atmosphere.get("_ambience")
	var music: AudioStreamPlayer = atmosphere.get("_music")
	_check(ambience != null and music != null and ambience.stream != null and music.stream != null,
			"the ambience and the music are loaded")
	_check(ambience and ambience.playing and music and music.playing, "both beds play on loop")
	_check(ambience and ambience.bus == "Mood_Ambience" and music and music.bus == "Mood_Music",
			"the beds sit on their own buses")
	_check(AudioServer.get_bus_index("Mood_Sfx") >= 0, "the sfx bus exists for the footsteps")
	atmosphere.call("_toggle", "music")
	_check(AudioServer.is_bus_mute(AudioServer.get_bus_index("Mood_Music")), "the music switches off on its own")
	atmosphere.call("_toggle", "music")

	var footstep: AudioStreamPlayer = student.get("_footsteps")
	_check(footstep != null and footstep.stream != null, "the student has a footstep sound")
	_check(sprite.texture_filter == BaseMaterial3D.TEXTURE_FILTER_NEAREST, "the sprite still samples point", str(sprite.texture_filter))

	# --- goal -------------------------------------------------------------
	student.global_position = Vector3(0.0, 1.15, -36.0)
	await _wait_frames(5)
	var banner: Label = game.get_node("HUD/Banner")
	_check(not game._won, "walking to the old carriage exit does not end the ride")
	game._show_route_station(game.ride.route.stations.find(game._destination_station))
	student.global_position = game._platform_entry() + Vector3.LEFT * 1.4
	await _wait_frames(8)
	_check(game._won and game._current_hall().get_node_or_null("Observer") != null,
		"stepping onto the destination platform reveals the Observer")
	_check(sprite.animation == &"victory_exit_front", "victory clip plays", str(sprite.animation))
	var dialogue := root.get_node("Dialogue")
	for index in 20:
		if not dialogue.ui.is_open():
			break
		dialogue.ui._advance()
		await process_frame
	_check(banner.visible, "finishing the Observer dialogue reveals the completed ride screen")

	print("== %d failure(s) ==" % _failures.size())
	for failure in _failures:
		print("  - ", failure)
	quit(1 if _failures.size() > 0 else 0)


func _walk(node: Node) -> Array[Node]:
	var nodes: Array[Node] = [node]
	for child in node.get_children():
		nodes.append_array(_walk(child))
	return nodes


## Counts the shell triangles left on each side of the cut plane (x = 0.42).
## Still there, still visible, but only a fifth of it.
func _fixture_is_faded(fixture: Node3D) -> bool:
	if not fixture is MeshInstance3D or not fixture.visible:
		return false
	var mesh_node := fixture as MeshInstance3D
	var mesh: Mesh = mesh_node.mesh
	if mesh.get_surface_count() == 0:
		return false
	for surface in mesh.get_surface_count():
		var material := mesh_node.get_surface_override_material(surface) as StandardMaterial3D
		if material == null or material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
			return false
		if material.albedo_color.a > 0.02:
			return false
		if material.depth_draw_mode == BaseMaterial3D.DEPTH_DRAW_ALWAYS:
			return false
	return true


func _ghost_alpha(train: Node3D, material_name: String) -> float:
	for node in _walk(train):
		if not node is MeshInstance3D or String(node.name) != "NearShell":
			continue
		var mesh: Mesh = node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface) as StandardMaterial3D
			if material and String(material.resource_name) == material_name:
				return material.albedo_color.a
	return -1.0


## Two translucent pieces of different materials swap depth order all the time
## while the camera moves, which reads as shimmer; a fixed priority per material
## keeps the blend stable.
func _ghost_draw_order_is_fixed(train: Node3D) -> bool:
	var priorities := {}
	for node in _walk(train):
		if not node is MeshInstance3D or String(node.name) != "NearShell":
			continue
		var mesh: Mesh = node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface) as StandardMaterial3D
			if material == null:
				continue
			var material_name := String(material.resource_name)
			if priorities.has(material_name):
				if priorities[material_name] != material.render_priority:
					return false
				continue
			for known in priorities:
				if priorities[known] == material.render_priority:
					return false
			priorities[material_name] = material.render_priority
	return priorities.size() > 1


func _ghosts_translucent(train: Node3D) -> bool:
	var ghosts := 0
	for node in _walk(train):
		if not node is MeshInstance3D or String(node.name) != "NearShell":
			continue
		ghosts += 1
		var mesh: Mesh = node.mesh
		if node.cast_shadow != GeometryInstance3D.SHADOW_CASTING_SETTING_OFF:
			return false
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface) as StandardMaterial3D
			if material == null or material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
				return false
			if material.albedo_color.a > 0.6:
				return false
			# A ghost that writes depth would black out the student behind it.
			if material.depth_draw_mode == BaseMaterial3D.DEPTH_DRAW_ALWAYS:
				return false
	return ghosts > 0


## Two faces sharing a plane and facing the same way have no depth winner, so the
## rasteriser picks a different one per pixel and the pattern crawls as the camera
## slides. Only the far half counts: the near half is a ghost that never writes
## depth, and everything under the floor line is hidden by the platform.
func _coplanar_faces(train: Node3D, side: float) -> int:
	var buckets := {}
	for node in _walk(train):
		if not node is MeshInstance3D or node.mesh == null:
			continue
		var mesh_node := node as MeshInstance3D
		var to_world := mesh_node.global_transform
		for surface in mesh_node.mesh.get_surface_count():
			var material := mesh_node.get_surface_override_material(surface)
			if material == null:
				material = mesh_node.mesh.surface_get_material(surface)
			if not (material is BaseMaterial3D):
				continue
			if (material as BaseMaterial3D).transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
				continue
			var arrays := mesh_node.mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null \
					else PackedInt32Array()
			for corner in range(0, indices.size() - 2, 3):
				var a := to_world * vertices[indices[corner]]
				var b := to_world * vertices[indices[corner + 1]]
				var c := to_world * vertices[indices[corner + 2]]
				var centre := (a + b + c) / 3.0
				if centre.x * side > 0.42 or centre.y < 1.0:
					continue
				var normal := (b - a).cross(c - a)
				if normal.length() < 1e-6:
					continue
				normal = normal.normalized()
				var distance := normal.dot(a)
				var key := "%d|%d|%d|%d" % [roundi(normal.x * 200), roundi(normal.y * 200),
						roundi(normal.z * 200), roundi(distance * 5000)]
				if not buckets.has(key):
					buckets[key] = []
				buckets[key].append({"node": String(mesh_node.get_path()), "face": surface,
						"a": a, "b": b, "c": c, "centre": centre})

	var clashes := 0
	for key in buckets:
		var items: Array = buckets[key]
		if items.size() < 2 or items.size() > 200:
			continue
		for first in items.size():
			for second in range(first + 1, items.size()):
				var one: Dictionary = items[first]
				var two: Dictionary = items[second]
				if one["node"] == two["node"] and one["face"] == two["face"]:
					continue
				if _point_in_triangle(one["centre"], two["a"], two["b"], two["c"]) \
						or _point_in_triangle(two["centre"], one["a"], one["b"], one["c"]):
					clashes += 1
	return clashes


## Barycentric test; the caller already knows the point lies on the plane.
func _point_in_triangle(point: Vector3, a: Vector3, b: Vector3, c: Vector3) -> bool:
	var normal := (b - a).cross(c - a)
	var double_area := normal.length()
	if double_area < 1e-9:
		return false
	var plane_normal := normal / double_area
	var beta := (point - a).cross(c - a).dot(plane_normal) / double_area
	var gamma := (b - a).cross(point - a).dot(plane_normal) / double_area
	return beta >= -1e-6 and gamma >= -1e-6 and beta + gamma <= 1.0 + 1e-6


func _shell_triangles(train: Node3D, side: float, only_ghosts: bool) -> Dictionary:
	var cut := [
		"Body_DarkBlue", "Interior_LightGrey", "Door_Interior", "Seat_Frame", "Seat_Blue",
		"Steel_Dark", "Chrome", "Black_Trim", "Signal_Red", "Gangway_Rubber",
	]
	var near := 0
	var far := 0
	for node in _walk(train):
		if not node is MeshInstance3D or node.mesh == null:
			continue
		if (String(node.name) == "NearShell") != only_ghosts:
			continue
		var mesh: Mesh = node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material == null:
				continue
			# Ghost surfaces carry the authored name plus a _Near suffix.
			if not only_ghosts and not cut.has(String(material.resource_name)):
				continue
			var arrays := mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null \
					else PackedInt32Array()
			var to_world: Transform3D = node.global_transform
			for corner in range(0, indices.size() - 2, 3):
				var centre := (vertices[indices[corner]] + vertices[indices[corner + 1]] + vertices[indices[corner + 2]]) / 3.0
				if (to_world * centre).x * side > 0.42:
					near += 1
				else:
					far += 1
	return {"near": near, "far": far}


func _surface_overridden(node: MeshInstance3D, material_name: String) -> bool:
	for surface in node.mesh.get_surface_count():
		var material := node.mesh.surface_get_material(surface)
		if material and String(material.resource_name) == material_name:
			return node.get_surface_override_material(surface) != null
	return false


## Triangles that still draw something: the shells hidden by the cutaway are
## transparent already, so they do not count as a visible door leaf.
func _opaque_triangles(node: MeshInstance3D) -> int:
	var hidden := ["Roof_Grey", "Roof_Equipment", "Ceiling_White", "Window_Glass_Tinted"]
	var total := 0
	var mesh: Mesh = node.mesh
	for surface in mesh.get_surface_count():
		var material := mesh.surface_get_material(surface)
		if material and hidden.has(String(material.resource_name)):
			continue
		var indices: PackedInt32Array = mesh.surface_get_arrays(surface)[Mesh.ARRAY_INDEX]
		total += indices.size() / 3
	return total


func _max_x_of_surface(node: MeshInstance3D, material_name: String) -> float:
	var mesh: Mesh = node.mesh
	for surface in mesh.get_surface_count():
		var material := mesh.surface_get_material(surface)
		if material == null or String(material.resource_name) != material_name:
			continue
		var vertices: PackedVector3Array = mesh.surface_get_arrays(surface)[Mesh.ARRAY_VERTEX]
		var widest := -INF
		for vertex in vertices:
			widest = maxf(widest, (node.global_transform * vertex).x)
		return widest
	return -INF
