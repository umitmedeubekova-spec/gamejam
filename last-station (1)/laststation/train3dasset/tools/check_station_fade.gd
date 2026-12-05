extends SceneTree
## Verify roof transparency, wall materials and the foreground cutaway in the
## playable scene. Run with godot --headless --path . --script tools/check_station_fade.gd.

const CUTAWAY_SHADERS := [
	"res://shaders/station_near_fade.gdshader",
	"res://shaders/station_cutaway_alpha.gdshader",
]
const STATION_VISIBILITY := preload("res://station_tools/station_visibility.gd")
const SLUGS := ["raiymbek", "zhibek", "almaly", "abay", "baiqonyr", "auezov", "alatau",
	"sairan", "moskva", "saryarqa", "bauyrjan", "qalqaman"]
const MAIN_ROOFS := ["Vault", "Vault_Central", "vault_central_hall", "Vault_Central",
	"Shell_Central_Vault", "Vault_Central", "Vault", "ROOF_SLAB", "CEIL_mirror",
	"vault_central_hall", "Ceiling_Slab", "Ceiling_StructuralSlab_M"]
const ARCHITECTURE := ["wall", "vault", "ceiling", "column", "pylon", "pillar", "piers"]
const SUPPORTS_NAMED_AS_WALLS := {
	"zhibek": "Visual/Pylon_Wall_R",
	"alatau": "Map/Wall_Pilasters_L",
	"sairan": "Map/WALL_Pilasters_E",
	"bauyrjan": "Map/EndWall_East_PierN",
}

var _failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, detail: String) -> void:
	if not ok:
		_failures += 1
		push_error(detail)


func _source_hall(level: int) -> Node3D:
	if level == 0:
		return load("res://metro_station_raiymbek/raiymbek_batyr_station.glb").instantiate()
	var path := "res://station_maps/{0}/{0}.tscn".format([SLUGS[level]])
	return load(path).instantiate()


func _is_architecture(mesh_name: String) -> bool:
	var lower := mesh_name.to_lower()
	for token in ARCHITECTURE:
		if lower.contains(token):
			return true
	return false


func _check_hall(level: int, hall: Node3D) -> void:
	var source := _source_hall(level)
	var textured_visual := source.has_node("Visual")
	var checked := 0
	for node in source.find_children("*", "MeshInstance3D", true, false):
		var original := node as MeshInstance3D
		var path := String(source.get_path_to(original))
		if original.mesh == null or not _is_architecture(String(original.name)) or "/Collision/" in "/" + path:
			continue
		if textured_visual and not path.begins_with("Visual/"):
			continue
		if "tunnel" in String(original.name).to_lower():
			continue
		var live := hall.get_node_or_null(path) as MeshInstance3D
		_check(live != null and live.is_visible_in_tree(), "%s lost %s" % [SLUGS[level], path])
		if live == null:
			continue
		_check(live.mesh == original.mesh, "%s physically modified %s" % [SLUGS[level], path])
		checked += 1
	source.free()

	var visible_proxies := 0
	var texture_surfaces := 0
	var local_cutaways := 0
	var wall_cutaways := 0
	var walls := 0
	var supports := 0
	var roof_surfaces := 0
	var roofs := {}
	var shadow_lights := 0
	for node in hall.find_children("*", "MeshInstance3D", true, false):
		var mesh := node as MeshInstance3D
		if mesh.mesh == null or not mesh.is_visible_in_tree():
			continue
		if "/Collision/" in String(mesh.get_path()):
			visible_proxies += 1
		var name := String(mesh.name)
		var roof := STATION_VISIBILITY.is_roof(SLUGS[level], name)
		var support := STATION_VISIBILITY.is_support(SLUGS[level], name)
		for surface in mesh.mesh.get_surface_count():
			var source_material := mesh.mesh.surface_get_material(surface) as BaseMaterial3D
			var active := mesh.get_active_material(surface)
			var base := active as BaseMaterial3D
			var uses_cutaway: bool = active is ShaderMaterial and active.shader != null \
				and active.shader.resource_path in CUTAWAY_SHADERS
			if support:
				supports += 1
				_check(not uses_cutaway, "%s cuts away support %s" % [SLUGS[level], name])
				if source_material != null and source_material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
					_check(base != null and base.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED,
						"%s lost solid material on support %s" % [SLUGS[level], name])
			if uses_cutaway:
				_check(not roof, "%s applies the cutaway to roof %s" % [SLUGS[level], name])
				if active.get_shader_parameter("wall_cutaway") == true:
					wall_cutaways += 1
					_check("wall" in name.to_lower() or "mural" in name.to_lower(),
						"%s gives full-width cutaway to %s" % [SLUGS[level], name])
				else:
					local_cutaways += 1
					_check(STATION_VISIBILITY.is_wall_detail(SLUGS[level], name)
						or (active.get_shader_parameter("overhead_cutaway") == true
							and STATION_VISIBILITY.is_gallery_overhang(SLUGS[level], name)),
						"%s cuts away geometry that is separate from walls: %s" % [SLUGS[level], name])
					_check(float(active.get_shader_parameter("clearance")) >= 1.65,
						"%s has too little clearance on %s" % [SLUGS[level], name])
				base = active.get_meta(&"station_preview_material", null) as BaseMaterial3D
				_check(base != null, "%s missing PBR source for %s" % [SLUGS[level], mesh.name])
				if base != null and base.albedo_texture != null:
					_check(active.get_shader_parameter("albedo_texture") == base.albedo_texture,
						"%s lost albedo on %s" % [SLUGS[level], mesh.name])
			if roof:
				roof_surfaces += 1
				roofs[name] = true
				_check(active is BaseMaterial3D and base.transparency == BaseMaterial3D.TRANSPARENCY_ALPHA
					and base.albedo_color.a <= STATION_VISIBILITY.ROOF_OPACITY,
					"%s roof %s lacks constant alpha" % [SLUGS[level], name])
			if "wall" in name.to_lower():
				walls += 1
				if source_material != null and source_material.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED:
					_check(base != null and base.transparency == BaseMaterial3D.TRANSPARENCY_DISABLED,
						"%s lost the wall material outside the cutaway: %s" % [SLUGS[level], name])
			if base != null and base.albedo_texture != null:
				texture_surfaces += 1
				_check(base.texture_filter == BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC,
					"%s is using the wrong floor/wall texture filter" % SLUGS[level])
			if source_material != null and source_material.albedo_texture != null and base != null:
				_check(base.albedo_texture == source_material.albedo_texture,
					"%s replaced authored color data on %s" % [SLUGS[level], mesh.name])
	for node in hall.find_children("*", "Light3D", true, false):
		var light := node as Light3D
		if light.is_visible_in_tree() and light.shadow_enabled:
			shadow_lights += 1
	_check(visible_proxies == 0, "%s renders collision copies" % SLUGS[level])
	_check(texture_surfaces > 0, "%s has no textured surfaces" % SLUGS[level])
	_check(checked > 0 and wall_cutaways > 0, "%s lacks foreground wall cutaways" % SLUGS[level])
	_check(supports > 0, "%s has no visible column surfaces" % SLUGS[level])
	if SUPPORTS_NAMED_AS_WALLS.has(SLUGS[level]):
		var path: String = SUPPORTS_NAMED_AS_WALLS[SLUGS[level]]
		var pier := hall.get_node_or_null(path) as MeshInstance3D
		_check(pier != null and pier.get_active_material(0) is BaseMaterial3D,
			"%s must keep the pylon or pilaster %s solid" % [SLUGS[level], path])
	_check(roofs.has(MAIN_ROOFS[level]), "%s lacks its transparent main roof: %s" % [SLUGS[level], MAIN_ROOFS[level]])
	if SLUGS[level] == "raiymbek":
		for rib in hall.get_node("Ribs").get_children():
			if rib is MeshInstance3D:
				_check(roofs.has(String(rib.name)), "Raiymbek's vault rib %s can block the carriage view" % rib.name)
	_check(shadow_lights <= 2, "%s exceeded the two-light station shadow budget" % SLUGS[level])
	if SLUGS[level] == "sairan":
		var mural := hall.get_node("Map/MURAL_E_S") as MeshInstance3D
		var material := mural.get_active_material(0) as ShaderMaterial
		_check(material != null and material.shader.resource_path == CUTAWAY_SHADERS[1],
			"Sairan's foreground mural must cut away with its wall")
	if SLUGS[level] == "qalqaman":
		var granite := hall.get_node_or_null("Map/Floor_Granite") as MeshInstance3D
		var bed := hall.get_node_or_null("Map/Platform_FloorBed") as MeshInstance3D
		_check(granite != null and granite.is_visible_in_tree(), "Qalqaman lost its granite finish")
		_check(bed != null and not bed.is_visible_in_tree(), "Qalqaman draws concrete over granite")
	print("%s: %d roof surfaces, %d wall surfaces, %d wall and mural cutaways, %d trim cutaways, %d support surfaces" %
		[SLUGS[level], roof_surfaces, walls, wall_cutaways, local_cutaways, supports])


func _run() -> void:
	var game: Node3D = load("res://game.tscn").instantiate()
	root.add_child(game)
	game.set_process(false)
	game.student.set_physics_process(false)
	game._intro_left = 0.0
	game.ride._state = CrowdRideController.RideState.END
	game.crowd_spawner.end_ride()
	for level in SLUGS.size():
		game._show_route_station(level)
		await physics_frame
		await physics_frame
		_check_hall(level, game._current_hall())
	game.queue_free()
	var cleanup := Time.get_ticks_msec() + 500
	while Time.get_ticks_msec() < cleanup:
		await process_frame
		OS.delay_msec(5)
	print("Station visual asset audit: %d failure(s)" % _failures)
	quit(0 if _failures == 0 else 1)
