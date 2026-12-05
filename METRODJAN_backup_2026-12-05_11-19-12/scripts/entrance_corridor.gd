extends Node3D

const DOOR_Z := -9.08
const FLOOR_Y := -2.9
const CORRIDOR_END := -31.0
const TREAD_COLLISION_LAYER := 1 << 18


func _ready() -> void:
	var pavilion := get_parent().get_node("MetroPavilion")
	for mesh_name in [
		"Entry_DoorFrame", "Entry_DoorGlass", "Entry_DoorHandles", "Pit_Tunnel",
		"Pit_TunnelFloor", "Pit_PortalLamps", "Pit_PortalFrame", "Pit_Nosing", "Snow_Stairs",
	]:
		pavilion.find_child(mesh_name, true, false).hide()

	# The pavilion mesh has one continuous collision surface across each tread.
	var stairs := pavilion.find_child("Pit_Stairs", true, false) as MeshInstance3D
	var treads := StaticBody3D.new()
	treads.name = "Treads"
	treads.collision_layer = TREAD_COLLISION_LAYER
	treads.collision_mask = 0
	var surface := CollisionShape3D.new()
	surface.shape = stairs.mesh.create_trimesh_shape()
	treads.add_child(surface)
	stairs.add_child(treads)
	stairs.hide()

	_build_corridor()
	# The fixture above the doors throws light back across the bottom landing.
	_lamp("ThresholdLight", Vector3(0.0, -0.56, -8.22), 3.2, 5.2)


func _build_corridor() -> void:
	var stone := _material(Color(0.47, 0.48, 0.46), 0.82)
	var wall := _material(Color(0.64, 0.63, 0.58), 0.78)
	var dark := _material(Color(0.16, 0.19, 0.19), 0.6)
	var trim := _material(Color(0.34, 0.31, 0.25), 0.45)
	trim.metallic = 0.5
	var diffuser := _material(Color(1.0, 0.90, 0.72), 0.5)
	diffuser.emission_enabled = true
	diffuser.emission = Color(1.0, 0.78, 0.49)
	diffuser.emission_energy_multiplier = 1.4
	var length := absf(CORRIDOR_END - DOOR_Z)
	var middle := (DOOR_Z + CORRIDOR_END) * 0.5
	_box(self, Vector3(0, FLOOR_Y - 0.06, middle), Vector3(4.3, 0.12, length), stone)
	_box(self, Vector3(0, -0.61, middle), Vector3(4.3, 0.08, length), wall)
	for side in [-1.0, 1.0]:
		_box(self, Vector3(side * 2.20, -1.76, middle), Vector3(0.1, 2.3, length), wall)
		_box(self, Vector3(side * 2.14, -2.73, middle), Vector3(0.04, 0.24, length), dark)
		_box(self, Vector3(side * 2.14, -1.60, middle), Vector3(0.04, 0.045, length), trim)
		for i in range(11):
			var z := DOOR_Z - 0.8 - i * 2.0
			_box(self, Vector3(side * 2.143, -1.55, z), Vector3(0.012, 2.0, 0.018), dark)
	_box(self, Vector3(0, -1.76, CORRIDOR_END), Vector3(4.3, 2.3, 0.12), dark)
	for i in range(7):
		var z := -10.0 - i * 3.0
		_box(self, Vector3(0, -0.68, z), Vector3(1.35, 0.05, 0.28), diffuser)
		_lamp("CorridorLight", Vector3(0, -0.96, z), 1.35, 5.0)


func _lamp(label: String, at: Vector3, energy: float, reach: float) -> void:
	var light := OmniLight3D.new()
	light.name = label
	light.position = at
	light.light_color = Color(1.0, 0.87, 0.69)
	light.light_energy = energy
	light.omni_range = reach
	add_child(light)


func _material(color: Color, roughness: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = roughness
	return material


func _box(parent: Node3D, position: Vector3, size: Vector3, material: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.position = position
	parent.add_child(instance)
