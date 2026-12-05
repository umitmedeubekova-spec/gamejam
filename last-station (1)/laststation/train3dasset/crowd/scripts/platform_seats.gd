extends RefCounted


static func collect(hall: StationMap) -> Array[Dictionary]:
	var seats: Array[Dictionary] = []
	for node in hall.find_children("*", "MeshInstance3D", true, false):
		var bench := node as MeshInstance3D
		if not "bench" in String(bench.name).to_lower() or bench.mesh == null:
			continue
		var bounds: AABB = bench.global_transform * bench.get_aabb()
		# The follow camera eats the near half of every map hall above the apron;
		# a bench that the cut removed must not leave a sit spot behind, otherwise
		# the passenger sits down in thin air.
		if hall.floor_y > 0.0 \
				and bounds.position.x > hall.cut_x \
				and bounds.end.y > hall.floor_y + hall.cut_keep_height:
			continue
		var floor_y := hall.floor_y
		if bounds.position.y < floor_y - 0.15 or bounds.position.y > floor_y + 0.62:
			continue
		if bounds.end.x > hall.platform_edge_x - 0.75 \
				or bounds.position.x < hall.platform_edge_x - hall.platform_width:
			continue
		if maxf(absf(bounds.position.z), absf(bounds.end.z)) > hall.platform_length * 0.5:
			continue
		if minf(bounds.size.x, bounds.size.z) < 0.28:
			continue
		var height := _contact_height(bench, floor_y)
		if is_nan(height):
			# Some imported low stone benches use beveled or reversed faces,
			# but the complete mesh still ends at the sitting surface.
			if bounds.end.y < floor_y + 0.27 or bounds.end.y > floor_y + 0.62:
				continue
			height = bounds.end.y
		var along_z := bounds.size.z >= bounds.size.x
		var length := bounds.size.z if along_z else bounds.size.x
		if length > 4.5:
			continue
		var center := bounds.get_center()
		var slots := maxi(1, floori(length / 0.64))
		for index in slots:
			var offset := (float(index) + 0.5) / slots * length - length * 0.5
			var sit := Vector3(bounds.end.x - 0.13, floor_y, center.z + offset) if along_z \
				else Vector3(center.x + offset, floor_y, bounds.end.z - 0.13)
			var front := Vector3.RIGHT if along_z else Vector3.BACK
			if seats.any(func(other: Dictionary) -> bool:
					return (other["sit"] as Vector3).distance_squared_to(sit) < 0.065):
				continue
			seats.append({"sit": sit, "stand": sit + front * 0.56, "back": false,
				"side": 0 if along_z else -1, "surface_y": height, "lift": 0.0})
	return seats


## Take the dominant horizontal surface in the cushion height band. Armrests
## and backrests are taller and do not determine where the hips land.
static func _contact_height(bench: MeshInstance3D, floor_y: float) -> float:
	var levels: Dictionary = {}
	for surface in bench.mesh.get_surface_count():
		var arrays := bench.mesh.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var corners := vertices.size() if indices.is_empty() else indices.size()
		for i in range(0, corners - 2, 3):
			var a := bench.to_global(vertices[i if indices.is_empty() else indices[i]])
			var b := bench.to_global(vertices[i + 1 if indices.is_empty() else indices[i + 1]])
			var c := bench.to_global(vertices[i + 2 if indices.is_empty() else indices[i + 2]])
			var y := (a.y + b.y + c.y) / 3.0
			if y < floor_y + 0.27 or y > floor_y + 0.62:
				continue
			var normal := (b - a).cross(c - a)
			if normal.y <= 0.0 or normal.y < normal.length() * 0.94:
				continue
			var bin := roundi(y * 50.0)
			var level: Vector2 = levels.get(bin, Vector2.ZERO)
			levels[bin] = level + Vector2(normal.y, normal.y * y)
	var largest := 0.12
	var height := NAN
	for level: Vector2 in levels.values():
		if level.x > largest:
			largest = level.x
			height = level.y / level.x
	return height
