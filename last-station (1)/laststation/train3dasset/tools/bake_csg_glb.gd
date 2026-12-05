extends SceneTree

# Bakes a Godot scene's CSG nodes into plain meshes and writes it as GLB,
# so the layout can be opened and edited in Blender.
#
# Usage:
#   godot --headless --path . --script tools/bake_csg_glb.gd -- \
#       res://ZZ_Hall.tscn res://maps/_source/zz_hall.glb


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() < 2:
		push_error("Usage: bake_csg_glb.gd -- <scene.tscn> <out.glb>")
		quit(1)
		return

	var scene_path := args[0]
	var out_path := args[1]

	var packed := load(scene_path) as PackedScene
	if packed == null:
		push_error("Cannot load scene: " + scene_path)
		quit(1)
		return

	var scene := packed.instantiate()
	root.add_child(scene)
	# Let CSG nodes settle before asking them for their baked meshes.
	await process_frame
	await process_frame

	var baked := _bake_csg(scene)
	_name_materials(scene)
	# The glTF exporter writes KHR_node_visibility for hidden nodes, which
	# Blender's importer rejects. Map sources carry geometry, not visibility.
	_set_visible(scene)
	print("Baked %d CSG node(s) in %s" % [baked, scene_path])

	var doc := GLTFDocument.new()
	var state := GLTFState.new()
	var err := doc.append_from_scene(scene, state)
	if err != OK:
		push_error("append_from_scene failed: %s" % error_string(err))
		quit(1)
		return

	err = doc.write_to_filesystem(state, out_path)
	if err != OK:
		push_error("write_to_filesystem failed: %s" % error_string(err))
		quit(1)
		return

	print("Wrote " + out_path)
	quit(0)


func _bake_csg(node: Node) -> int:
	var count := 0
	for child in node.get_children():
		if child is Camera3D or child is WorldEnvironment:
			# A map source needs geometry, not the source scene's view.
			node.remove_child(child)
			child.free()
		elif child is CSGShape3D:
			count += _bake_shape(child)
		else:
			count += _bake_csg(child)
	return count


func _bake_shape(shape: CSGShape3D) -> int:
	var parent := shape.get_parent()
	var meshes := shape.get_meshes()
	var made := 0

	# get_meshes() returns pairs of (Transform3D, Mesh).
	var i := 0
	while i + 1 < meshes.size():
		var xform: Transform3D = meshes[i]
		var mesh: Mesh = meshes[i + 1]
		i += 2
		if mesh == null:
			continue

		_name_surfaces(mesh, shape.name)

		var instance := MeshInstance3D.new()
		instance.name = shape.name + "_baked"
		instance.mesh = mesh
		instance.transform = xform
		instance.material_override = shape.material_override
		instance.cast_shadow = shape.cast_shadow
		parent.add_child(instance)
		instance.owner = shape.owner
		made += 1

	# Nothing under a baked shape should be exported separately.
	for child in shape.get_children():
		shape.remove_child(child)
		child.free()
	parent.remove_child(shape)
	shape.free()

	return maxi(made, 1)


# glTF only keeps resource_name, and the CSG sub-resources in the .tscn have
# none. Name them after the CSG node so the Blender material list is readable.
func _name_surfaces(mesh: Mesh, fallback: String) -> void:
	for s in mesh.get_surface_count():
		var material := mesh.surface_get_material(s)
		if material != null and material.resource_name.is_empty():
			material.resource_name = fallback


func _name_materials(node: Node) -> void:
	if node is MeshInstance3D and node.mesh != null:
		_name_surfaces(node.mesh, String(node.name).trim_suffix("_baked"))
	for child in node.get_children():
		_name_materials(child)


func _set_visible(node: Node) -> void:
	if node is Node3D:
		(node as Node3D).visible = true
	for child in node.get_children():
		_set_visible(child)
