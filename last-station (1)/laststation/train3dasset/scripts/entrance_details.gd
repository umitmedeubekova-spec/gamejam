extends Node3D

## Station signage and small practical details at the street entrance.
func _ready() -> void:
	var frame := _material(Color(0.12, 0.18, 0.20), 0.55)
	var enamel := _material(Color(0.035, 0.18, 0.19), 0.3)
	var brass := _material(Color(0.70, 0.56, 0.30), 0.4)
	brass.metallic = 0.55
	var lit := _material(Color(1.0, 0.81, 0.53), 0.45)
	lit.emission_enabled = true
	lit.emission = Color(1.0, 0.68, 0.32)
	lit.emission_energy_multiplier = 0.75

	# A freestanding station marker beside the stairs leaves the approach clear.
	_box(Vector3(2.73, 1.20, 1.0), Vector3(0.12, 2.4, 0.12), frame)
	_box(Vector3(2.73, 2.12, 1.0), Vector3(1.05, 0.86, 0.15), frame)
	_box(Vector3(2.73, 2.12, 1.085), Vector3(0.99, 0.80, 0.025), enamel)
	_box(Vector3(2.73, 2.48, 1.11), Vector3(0.92, 0.025, 0.02), brass)
	_label("М", Vector3(2.73, 2.25, 1.105), 90, 0.0031, Color(0.96, 0.83, 0.59))
	_label("РАЙЫМБЕК", Vector3(2.73, 1.99, 1.105), 42, 0.0018, Color(0.95, 0.94, 0.83))
	_label("БАТЫР", Vector3(2.73, 1.87, 1.105), 38, 0.0018, Color(0.76, 0.84, 0.79))

	# Warm guide lights descend along the walls with the stairs.
	for i in range(4):
		var z := -1.3 - i * 1.85
		var y := 0.48 + z * 0.343
		for side in [-1.0, 1.0]:
			_box(Vector3(side * 2.38, y, z), Vector3(0.035, 0.09, 0.42), lit)
		var light := OmniLight3D.new()
		light.position = Vector3(0.0, y + 0.3, z)
		light.light_color = Color(1.0, 0.78, 0.53)
		light.light_energy = 0.4
		light.omni_range = 4.0
		add_child(light)


func _material(color: Color, roughness: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = roughness
	return material


func _box(position: Vector3, size: Vector3, material: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.position = position
	add_child(instance)


func _label(value: String, position: Vector3, font_size: int, pixel_size: float, color: Color) -> void:
	var label := Label3D.new()
	label.text = value
	label.font_size = font_size
	label.pixel_size = pixel_size
	label.outline_size = 0
	label.modulate = color
	label.position = position
	add_child(label)
