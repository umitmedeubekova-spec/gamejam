extends SceneTree

# Headless check for the maps exported from Blender.
#
#   godot --headless --path . --editor --quit
#   godot --headless --path . --script tools/check_maps.gd


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var failed := 0
	failed += _check_station()
	failed += _check_zz_hall()
	if failed > 0:
		push_error("%d map check(s) failed" % failed)
		quit(1)
	else:
		print("All map checks passed.")
		quit(0)


func _load(path: String) -> Node:
	var packed := load(path) as PackedScene
	if packed == null:
		push_error("Cannot load " + path)
		return null
	return packed.instantiate()


func _check_station() -> int:
	var root := _load("res://maps/export/raiymbek_batyr_station.glb")
	if root == null:
		return 1

	var required := [
		"Floor", "Vault", "Ribs", "Walls", "Pillars",
		"TrackPit", "Props", "Lights", "Collision",
	]
	var missing: Array[String] = []
	for name in required:
		if root.get_node_or_null(name) == null:
			missing.append(name)
	var collision := root.get_node_or_null("Collision")
	var bodies := 0
	if collision != null:
		bodies = _count_type(collision, "StaticBody3D")
	var meshes := _count_type(root, "MeshInstance3D")

	print("STATION: %d meshes, %d collision bodies, missing %s"
		% [meshes, bodies, str(missing)])
	if not missing.is_empty() or bodies < 8 or meshes < 80:
		push_error("Station round-trip looks incomplete")
		root.free()
		return 1
	root.free()
	return 0


func _check_zz_hall() -> int:
	var root := _load("res://maps/export/zz_hall.glb")
	if root == null:
		return 1

	var bays := 0
	var bay_meshes := 0
	for node in root.find_children("Bay_*", "", true, false):
		# Bay_01 ... Bay_13 instances plus the Bay_Module source at z = 0.
		if node.name.trim_prefix("Bay_").is_valid_int() or node.name == "Bay_Module":
			var meshes := _count_type(node, "MeshInstance3D")
			if meshes > 0:
				bays += 1
				bay_meshes += meshes
	var total_meshes := _count_type(root, "MeshInstance3D")
	var lights := _count_type(root, "OmniLight3D")

	print("ZZ_HALL: %d bays (%d bay meshes), %d meshes total, %d lights"
		% [bays, bay_meshes, total_meshes, lights])
	if bays < 13 or total_meshes < 100:
		push_error("ZZ hall round-trip is missing bay instances")
		root.free()
		return 1
	root.free()
	return 0


func _count_type(node: Node, type_name: String) -> int:
	var total := 1 if node.is_class(type_name) else 0
	for child in node.get_children():
		total += _count_type(child, type_name)
	return total
