extends RefCounted

const AMBIENT_COLOR := Color(0.55, 0.54, 0.52)
const AMBIENT_ENERGY := 0.53
const FOG_COLOR := Color(0.29, 0.30, 0.30)
const FILL_COLOR := Color(1.0, 0.97, 0.93)
const KEY_COLOR := Color(1.0, 0.98, 0.95)


## Use the passenger area rather than imported bounds that include approach tracks.
## Two rows fill a wide hall, and a single denser row covers a narrow platform.
static func build(parent: Node3D, edge_x: float, floor_y: float, width: float,
		length: float) -> Array[Light3D]:
	var lights: Array[Light3D] = []
	var row_positions := [0.26, 0.72] if width > 9.0 else [0.45]
	var lamps_per_row := 4 if row_positions.size() == 2 else 6
	var spacing := length / lamps_per_row
	var reach := maxf(18.0, Vector2(spacing * 1.07, width * 0.52).length())
	for row in row_positions.size():
		var stagger := (row - 0.5) * 0.24 if row_positions.size() == 2 else 0.0
		for index in lamps_per_row:
			var lamp_name := "Lamp%d" % (row * lamps_per_row + index + 1)
			var lamp := parent.get_node_or_null(lamp_name) as OmniLight3D
			if lamp == null:
				lamp = OmniLight3D.new()
				lamp.name = lamp_name
				parent.add_child(lamp)
			var z := (index + 0.5 + stagger) * spacing - length * 0.5
			lamp.position = Vector3(edge_x - width * row_positions[row], floor_y + 3.20, z)
			lamp.omni_range = reach
			lamp.omni_attenuation = 0.68
			lamp.light_color = FILL_COLOR
			lamp.light_energy = 0.98 if row_positions.size() == 2 else 1.12
			lamp.light_specular = 0.23
			lamp.shadow_enabled = false
			lights.append(lamp)

	# Two soft pools supply contact shadows without making the fill patchy.
	for side in [-1.0, 1.0]:
		var key := SpotLight3D.new()
		key.name = "PlatformKey"
		key.position = Vector3(edge_x - width * 0.32, floor_y + 3.7, length * 0.28 * side)
		key.rotation_degrees.x = -90.0
		key.light_color = KEY_COLOR
		key.light_energy = 1.0
		key.light_specular = 0.22
		key.spot_range = maxf(13.0, length * 0.18)
		key.spot_angle = 58.0
		key.spot_attenuation = 1.12
		key.shadow_enabled = true
		key.shadow_bias = 0.04
		key.shadow_normal_bias = 1.1
		parent.add_child(key, true)
		lights.append(key)
	return lights


static func tune_preview_environment(world: WorldEnvironment) -> void:
	if world == null or world.environment == null:
		return
	var environment := world.environment.duplicate() as Environment
	environment.ambient_light_color = AMBIENT_COLOR
	environment.ambient_light_energy = AMBIENT_ENERGY
	environment.fog_light_color = FOG_COLOR
	environment.fog_density = 0.004
	environment.glow_intensity = 0.23
	world.environment = environment
