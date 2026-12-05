extends SceneTree
## Headless import smoke test: loads the exported GLB the way Godot will,
## prints the imported node tree and checks that collision bodies were built.

var meshes := 0
var bodies := 0
var shapes := 0


func _init() -> void:
	var path := "res://metro_station_raiymbek/raiymbek_batyr_station.glb"
	var packed := load(path) as PackedScene
	if packed == null:
		print("IMPORT FAILED: ", path)
		quit(1)
		return
	var root := packed.instantiate()
	_walk(root, 0)
	print("mesh instances: ", meshes)
	print("collision bodies: ", bodies, "  shapes: ", shapes)
	var required := ["Floor", "Vault", "Ribs", "Walls", "Pillars", "TrackPit",
			"Props", "Lights", "Collision"]
	for name in required:
		var found := root.find_child(name, true, false)
		print("  ", name, ": ", "ok" if found != null else "MISSING")
	root.free()
	quit(0)


func _walk(node: Node, depth: int) -> void:
	if node is MeshInstance3D:
		meshes += 1
	if node is StaticBody3D:
		bodies += 1
	if node is CollisionShape3D:
		shapes += 1
	if depth < 3 or node is StaticBody3D or node is CollisionShape3D:
		print("  ".repeat(depth), node.name, "  <", node.get_class(), ">")
	for child in node.get_children():
		_walk(child, depth + 1)
