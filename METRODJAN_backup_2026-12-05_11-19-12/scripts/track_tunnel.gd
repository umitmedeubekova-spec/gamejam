extends Node3D
## Track scenery in the carriage's reference frame. Each section ends at a
## platform edge and leaves the camera side of the tunnel open.

const BAY := 8.0
const OUTER_LENGTH := 176.0
const WALL_PROFILE := [
	Vector2(-3.15, -0.46), Vector2(-3.15, 1.8), Vector2(-2.96, 2.9),
	Vector2(-2.34, 3.88), Vector2(-1.41, 4.47), Vector2(-0.5, 4.63),
]

var _concrete := _material(Color(0.19, 0.20, 0.23))
var _lining := _material(Color(0.31, 0.32, 0.35))
var _trackbed := _material(Color(0.085, 0.09, 0.105))
var _rail := _material(Color(0.34, 0.36, 0.39))
var _lamp := _material(Color(0.9, 0.79, 0.57))


func _ready() -> void:
	_lamp.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	_lamp.emission_enabled = true
	_lamp.emission = Color(1.0, 0.85, 0.64)


func set_platform(half_length: float) -> void:
	_clear_sections()
	_add_section(-half_length - OUTER_LENGTH, -half_length)
	_add_section(half_length, half_length + OUTER_LENGTH)


func set_route(from_half: float, to_half: float, distance: float) -> void:
	_clear_sections()
	var next_platform := -distance
	_add_section(next_platform - to_half - OUTER_LENGTH, next_platform - to_half)
	_add_section(next_platform + to_half, -from_half)
	_add_section(from_half, from_half + OUTER_LENGTH)


func _clear_sections() -> void:
	for section in get_children():
		remove_child(section)
		section.queue_free()
	position.z = 0.0


func _add_section(start_z: float, end_z: float) -> void:
	var length := end_z - start_z
	var section := Node3D.new()
	section.position.z = start_z
	add_child(section)
	_add_mesh(section, _shell(length, 0.0, _concrete), Vector3.ZERO)
	_add_beam(section, Vector2(-0.2, -0.56), Vector2(5.9, 0.2), length, _trackbed)
	_add_beam(section, Vector2(-2.7, -0.31), Vector2(0.85, 0.3), length, _lining)
	for x in [-0.76, 0.76]:
		_add_beam(section, Vector2(x, -0.08), Vector2(0.09, 0.17), length, _rail)
	_add_beam(section, Vector2(-3.08, 1.28), Vector2(0.09, 0.11), length, _trackbed)

	var bays := roundi(length / BAY)
	_repeat(section, _shell(0.24, 0.085, _lining), bays, BAY,
		Vector3(0.0, 0.0, BAY * 0.5))
	_repeat(section, _box(Vector3(0.12, 0.12, 1.1), _lamp), bays, BAY,
		Vector3(-2.89, 2.85, BAY * 0.5 + 0.75))
	_repeat(section, _box(Vector3(2.2, 0.11, 0.22), _lining), bays * 10, BAY / 10.0,
		Vector3(0.0, -0.23, BAY / 20.0))


func _shell(length: float, inset: float, material: Material) -> Mesh:
	var surface := SurfaceTool.new()
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	surface.set_material(material)
	var shift := Vector2(inset, -inset)
	for i in range(WALL_PROFILE.size() - 1):
		var a: Vector2 = WALL_PROFILE[i] + shift
		var b: Vector2 = WALL_PROFILE[i + 1] + shift
		var a_start := Vector3(a.x, a.y, 0.0)
		var b_start := Vector3(b.x, b.y, 0.0)
		var a_end := a_start + Vector3.BACK * length
		var b_end := b_start + Vector3.BACK * length
		for vertex in [a_start, a_end, b_end, a_start, b_end, b_start]:
			surface.add_vertex(vertex)
		if inset > 0.0:
			# Each rib has a face at both ends so it catches the light.
			var a_wall := a_start - Vector3(shift.x, shift.y, 0.0)
			var b_wall := b_start - Vector3(shift.x, shift.y, 0.0)
			var end := Vector3.BACK * length
			for vertex in [a_wall, a_start, b_start, a_wall, b_start, b_wall,
					a_wall + end, b_end, a_end, a_wall + end, b_wall + end, b_end]:
				surface.add_vertex(vertex)
	surface.generate_normals()
	return surface.commit()


func _add_beam(parent: Node3D, center: Vector2, size: Vector2, length: float,
		material: Material) -> void:
	_add_mesh(parent, _box(Vector3(size.x, size.y, length), material),
		Vector3(center.x, center.y, length * 0.5))


func _add_mesh(parent: Node3D, mesh: Mesh, origin: Vector3) -> void:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	instance.position = origin
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(instance)


func _repeat(parent: Node3D, mesh: Mesh, count: int, spacing: float, origin: Vector3) -> void:
	var batch := MultiMesh.new()
	batch.transform_format = MultiMesh.TRANSFORM_3D
	batch.mesh = mesh
	batch.instance_count = count
	for i in count:
		batch.set_instance_transform(i,
			Transform3D(Basis.IDENTITY, origin + Vector3.BACK * (i * spacing)))
	var instance := MultiMeshInstance3D.new()
	instance.multimesh = batch
	instance.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	parent.add_child(instance)


func _box(size: Vector3, material: Material) -> BoxMesh:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material
	return mesh


func _material(color: Color) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = 0.9
	return material
