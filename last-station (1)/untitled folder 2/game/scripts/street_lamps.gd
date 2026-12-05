class_name StreetLampRow
extends Node3D

## The lamp posts around the pavilion: one on the facade side and a row along
## the kerb. Built from primitives and kept in every difficulty, so the street
## furniture does not vanish with the New Year dressing. `light_scale` turns
## the lamps down for the daylight mode and off for IMPOSSIBLE.

# Lamps along the kerb: x on the grass strip, z one per ~12 m.
const LAMP_X := -6.05
const LAMP_ZS := [3.0, -9.0, -21.0, -33.0]
const LAMP_HEIGHT := 7.4
const LAMP_ENERGY := 4.2
const FACADE_LAMP_POS := Vector3(7.15, 7.62, -14.0)

var light_scale := 1.0


func _ready() -> void:
	_build_facade_lamp()
	_build_lamps()


func _build_facade_lamp() -> void:
	if light_scale > 0.0:
		var light := OmniLight3D.new()
		light.position = FACADE_LAMP_POS
		light.light_color = Color(1.0, 0.82, 0.55)
		light.light_energy = 3.2 * light_scale
		light.omni_range = 18.0
		light.shadow_enabled = false
		add_child(light)

	var head := MeshInstance3D.new()
	var bulb := SphereMesh.new()
	bulb.radius = 0.11
	bulb.height = 0.22
	bulb.radial_segments = 10
	bulb.rings = 6
	head.mesh = bulb
	head.material_override = _emissive_material(
		Color(1.0, 0.88, 0.62), 4.0 * light_scale
	)
	head.position = Vector3(7.15, 7.83, -14.0)
	head.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(head)


func _build_lamps() -> void:
	# A row of lamps along the kerb, each with a real light so the street,
	# sidewalk and road markings are genuinely lit at night.
	var metal := StandardMaterial3D.new()
	metal.albedo_color = Color(0.10, 0.11, 0.12)
	metal.roughness = 0.45
	metal.metallic = 0.7

	var pole_mesh := CylinderMesh.new()
	pole_mesh.top_radius = 0.075
	pole_mesh.bottom_radius = 0.11
	pole_mesh.height = LAMP_HEIGHT
	pole_mesh.radial_segments = 8

	var arm_mesh := BoxMesh.new()
	arm_mesh.size = Vector3(1.05, 0.07, 0.07)

	var head_mesh := BoxMesh.new()
	head_mesh.size = Vector3(0.52, 0.13, 0.26)

	var glow_mesh := BoxMesh.new()
	glow_mesh.size = Vector3(0.42, 0.04, 0.20)
	var glow := _emissive_material(Color(1.0, 0.82, 0.52), 4.0 * light_scale)

	# One MultiMesh per lamp part keeps the street furniture to a handful of
	# draw calls instead of four MeshInstance3D nodes per post.
	var poles: Array[Transform3D] = []
	var arms: Array[Transform3D] = []
	var heads: Array[Transform3D] = []
	var glows: Array[Transform3D] = []

	for z in LAMP_ZS:
		poles.append(Transform3D(
			Basis.IDENTITY, Vector3(LAMP_X, LAMP_HEIGHT * 0.5, z)
		))
		arms.append(Transform3D(
			Basis.IDENTITY, Vector3(LAMP_X - 0.52, LAMP_HEIGHT - 0.12, z)
		))
		heads.append(Transform3D(
			Basis.IDENTITY, Vector3(LAMP_X - 0.95, LAMP_HEIGHT - 0.19, z)
		))
		glows.append(Transform3D(
			Basis.IDENTITY, Vector3(LAMP_X - 0.95, LAMP_HEIGHT - 0.27, z)
		))

		if light_scale > 0.0:
			var light := OmniLight3D.new()
			light.position = Vector3(LAMP_X - 0.95, LAMP_HEIGHT - 0.35, z)
			light.light_color = Color(1.0, 0.74, 0.45)
			light.light_energy = LAMP_ENERGY * light_scale
			light.omni_range = 22.0
			light.omni_attenuation = 1.3
			light.shadow_enabled = false
			add_child(light)

	_add_batch(pole_mesh, metal, poles, true)
	_add_batch(arm_mesh, metal, arms, true)
	_add_batch(head_mesh, metal, heads, true)
	_add_batch(glow_mesh, glow, glows, false)


func _add_batch(
	mesh: Mesh,
	material: Material,
	transforms: Array[Transform3D],
	shadows: bool
) -> void:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = mesh
	multimesh.instance_count = transforms.size()
	for i in transforms.size():
		multimesh.set_instance_transform(i, transforms[i])
	var batch := MultiMeshInstance3D.new()
	batch.multimesh = multimesh
	batch.material_override = material
	if not shadows:
		batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(batch)


func _emissive_material(color: Color, energy: float) -> StandardMaterial3D:
	# NB: Godot 4 ignores EMISSION on UNSHADED materials, so these stay normally
	# shaded and rely on emission for the light.
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color.r * 0.12, color.g * 0.12, color.b * 0.12)
	mat.roughness = 0.85
	mat.metallic = 0.0
	mat.emission_enabled = true
	mat.emission = color
	mat.emission_energy_multiplier = energy
	mat.disable_receive_shadows = true
	mat.cull_mode = BaseMaterial3D.CULL_DISABLED
	return mat
