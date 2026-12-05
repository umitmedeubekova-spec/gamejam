extends SceneTree
## Loads every station_maps/<slug>/<slug>.tscn and checks that:
##  - the collision bodies imported,
##  - the spawn marker is on/above the floor,
##  - a CharacterBody3D capsule actually lands on the platform.

func _initialize() -> void:
	var root_dir := "res://station_maps"
	var dirs := DirAccess.get_directories_at(root_dir)
	var failures := 0
	for slug in dirs:
		var scene_path := "%s/%s/%s.tscn" % [root_dir, slug, slug]
		if not ResourceLoader.exists(scene_path):
			continue
		var packed: PackedScene = load(scene_path)
		if packed == null:
			print("FAIL ", slug, " cannot load scene")
			failures += 1
			continue
		var map: Node3D = packed.instantiate()
		root.add_child(map)
		await process_frame
		await physics_frame
		var bodies := map.find_children("*", "StaticBody3D", true, false).size()
		var shapes := map.find_children("*", "CollisionShape3D", true, false).size()
		var spawn_node := map.get_node_or_null("PlayerSpawn") as Node3D
		var spawn := spawn_node.global_position if spawn_node != null else Vector3.ZERO
		var edge_hit := root.world_3d.direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(Vector3(-1.5, 3.0, 0.0), Vector3(-1.5, 0.0, 0.0))
		)
		var edge_y := float(edge_hit.get("position", Vector3(0, -999, 0)).y) if not edge_hit.is_empty() else -999.0
		var edge_ok := absf(edge_y - 1.1) < 0.2
		var ray_from := spawn + Vector3(0.0, 2.0, 0.0)
		var ray_to := spawn + Vector3(0.0, -2.0, 0.0)
		var hit := root.world_3d.direct_space_state.intersect_ray(
			PhysicsRayQueryParameters3D.create(ray_from, ray_to)
		)
		var hit_y := float(hit.get("position", Vector3(0, -999, 0)).y) if not hit.is_empty() else -999.0
		var floor_ok := hit_y <= spawn.y + 0.25 and hit_y >= spawn.y - 0.65

		var body := CharacterBody3D.new()
		var shape := CollisionShape3D.new()
		var capsule := CapsuleShape3D.new()
		capsule.radius = 0.34
		capsule.height = 1.8
		shape.shape = capsule
		body.add_child(shape)
		body.position = spawn + Vector3(0.0, 1.1, 0.0)
		root.add_child(body)
		for i in 120:
			body.velocity.y -= 9.8 / 60.0
			body.move_and_slide()
			await physics_frame
		var landed_y := body.global_position.y
		var drop_ok := absf(landed_y - (spawn.y + 0.9)) < 0.45

		var ok := bodies > 0 and shapes > 0 and floor_ok and drop_ok and edge_ok
		print(("PASS " if ok else "FAIL "), slug,
			" bodies=", bodies, " shapes=", shapes,
			" spawn=", spawn, " ray=", hit_y,
			" edge_y=", edge_y,
			" landed=", landed_y, " floor_ok=", floor_ok,
			" drop_ok=", drop_ok, " edge_ok=", edge_ok)
		if not ok:
			failures += 1
		body.queue_free()
		map.queue_free()
		await process_frame
	print("VALIDATED ", dirs.size(), " maps, failures=", failures)
	quit(0 if failures == 0 else 1)
