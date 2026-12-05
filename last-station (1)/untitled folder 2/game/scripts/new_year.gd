class_name NewYearAtmosphere
extends Node3D

## Evening dressing for the HARD difficulty: warm windows in the apartment
## block, garlands over the three shop windows, a lit street lamp and cars
## passing along the road. Everything is generated at runtime from the known
## layout of the imported pavilion, so the GLB needs no re-export.

# Facade and window layout, in Godot coordinates (the GLB is Y-up):
# x = facade plane, y = up, z = -Blender Y.
const FACADE_X := 9.20
# Between the window mullion (back face at x 9.115) and the glass pane
# (front face at x 9.12): the divider stays in front of the glow instead of
# being painted over by it, and the glow never floats in front of a balcony.
const WINDOW_X := 9.117
const AXIS_Y0 := -6.0
const AXIS_Y1 := 36.0
const AXIS_COUNT := 9
const FLOOR_H := 3.0
const FLOORS := 4

const FAR_X := 11.05
const FAR_Y0 := 39.0
const FAR_Y1 := 68.0
const FAR_AXES := 7
const FAR_FLOORS := 4

# Distant background blocks, mirrored from metro/background.py: x, centre Y,
# width, depth, height. Their window grids are regenerated from the same
# numbers, since the imported meshes are single merged window meshes.
const BG_PLANS := [
	[-56.0, 100.0, 20.0, 16.0, 18.0],
	[-34.0, 96.0, 26.0, 18.0, 19.0],
	[-17.0, 102.0, 14.0, 16.0, 15.0],
	[0.0, 106.0, 22.0, 18.0, 17.0],
	[14.0, 100.0, 10.0, 16.0, 14.0],
	[30.0, 98.0, 28.0, 18.0, 21.0],
	[52.0, 102.0, 18.0, 16.0, 16.0],
	[-62.0, 70.0, 18.0, 16.0, 15.0],
	[64.0, 68.0, 22.0, 16.0, 16.0],
	[12.0, 128.0, 44.0, 22.0, 20.0],
	[-24.0, 122.0, 30.0, 18.0, 18.0],
	[40.0, 120.0, 26.0, 18.0, 17.0],
]

const BG_LOW_PLANS := [
	[-42.0, 44.0, 26.0, 14.0, 13.0],
	[-48.0, 20.0, 18.0, 12.0, 10.0],
]

# Shop windows on the first floor (facade x, glass top edge at y 2.76).
const SHOP_Z := [-0.45, -10.15, -24.70]
const SHOP_HALF_W := 1.95
const GARLAND_X := 8.98
const GARLAND_Y := 2.78
const GARLAND_BULBS := 18

# Road on the left of the sidewalk (x -12.5 .. -6.2). The imported concrete
# contact-network pole (Street_Pole, from metro/street.py) stands at x -7.6 with
# a 0.28 radius, so both lanes stay left of it instead of driving through it.
const LANE_NEAR := -9.10
const LANE_FAR := -11.40
const ROUTE_Z0 := -60.0
const ROUTE_Z1 := 45.0

# Window lights: tint and emission energy, chosen per window at random.
# Kept below ~1.6 so AgX does not blow the panes out to flat white.
const WINDOW_TINTS := [
	[Color(1.0, 0.84, 0.58), 1.45],
	[Color(1.0, 0.72, 0.36), 1.15],
	[Color(1.0, 0.92, 0.74), 1.6],
	[Color(1.0, 0.62, 0.26), 0.95],
	[Color(1.0, 0.80, 0.50), 0.85],
	[Color(0.66, 0.76, 1.0), 0.7],
]

const BULB_COLORS := [
	Color(1.0, 0.90, 0.68),
	Color(1.0, 0.22, 0.16),
	Color(1.0, 0.72, 0.24),
	Color(0.30, 1.0, 0.42),
	Color(0.36, 0.58, 1.0),
]

var _quad: QuadMesh
var _window_materials: Array[StandardMaterial3D] = []
# Window and bulb instances are collected per material and uploaded as
# MultiMeshes in one go: a few draw calls instead of one node per window.
var _window_batches := {}
var _bulb_batches := {}
var _bulb_mesh: SphereMesh
var _bulb_materials: Array[StandardMaterial3D] = []
var _cars: Array[Node3D] = []
var _car_speeds: Array[float] = []
var _car_directions: Array[float] = []


func _ready() -> void:
	_make_shared_resources()
	_build_apartment_windows()
	_build_far_windows()
	_build_distant_windows()
	_flush_window_batches()
	_build_shop_garlands()
	_flush_bulb_batches()
	_build_shop_lights()
	_build_canopy_lights()
	_build_cars()


func _process(delta: float) -> void:
	for i in _cars.size():
		var car := _cars[i]
		car.position.z += _car_directions[i] * _car_speeds[i] * delta
		if car.position.z < ROUTE_Z0:
			car.position.z = ROUTE_Z1
		elif car.position.z > ROUTE_Z1:
			car.position.z = ROUTE_Z0


func _make_shared_resources() -> void:
	_quad = QuadMesh.new()
	_quad.size = Vector2.ONE
	for tint in WINDOW_TINTS:
		_window_materials.append(_emissive_material(tint[0], tint[1]))

	_bulb_mesh = SphereMesh.new()
	_bulb_mesh.radius = 0.034
	_bulb_mesh.height = 0.068
	_bulb_mesh.radial_segments = 8
	_bulb_mesh.rings = 4
	for color in BULB_COLORS:
		_bulb_materials.append(_emissive_material(color, 3.0))


func _emissive_material(color: Color, energy: float) -> StandardMaterial3D:
	# NB: Godot 4 ignores EMISSION on UNSHADED materials (it outputs ALBEDO
	# only), so these stay normally shaded and rely on emission for the light.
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


func _build_apartment_windows() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261231
	var step := ((AXIS_Y1 - AXIS_Y0) - 3.2) / float(AXIS_COUNT - 1)
	for axis in AXIS_COUNT:
		var z := -(AXIS_Y0 + 1.6 + axis * step)
		var balcony := axis % 2 == 0
		for floor_index in range(1, FLOORS + 1):
			var y := floor_index * FLOOR_H + 1.62
			# Every window is decided on its own, so the lit ones sit in a
			# random scatter instead of tidy pairs or whole lit rows.
			for dz in ([-0.80, 0.80] if balcony else [-1.12, 1.12]):
				if rng.randf() > 0.58:
					continue
				if balcony:
					# Same wall plane as the plain windows: the glow stays behind
					# the balcony slab and railings instead of hovering in front.
					_queue_window(
						Vector3(WINDOW_X, y + 0.05, z + dz),
						Vector2(1.04, 1.46),
						rng
					)
				else:
					_queue_window(Vector3(WINDOW_X, y, z + dz), Vector2(1.16, 1.56), rng)


func _build_far_windows() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 19890509
	var step := ((FAR_Y1 - FAR_Y0) - 3.2) / float(FAR_AXES - 1)
	for axis in FAR_AXES:
		var z := -(FAR_Y0 + 1.6 + axis * step)
		for floor_index in FAR_FLOORS:
			for dz in [-1.15, 1.15]:
				if rng.randf() > 0.45:
					continue
				_queue_window(
					Vector3(FAR_X, floor_index * FLOOR_H + 1.8, z + dz),
					Vector2(1.10, 1.50),
					rng
				)


## Lit windows in the distant panel blocks, built the same way as
## `_facade_windows` in metro/background.py. One MultiMesh per tint keeps this
## to a handful of draw calls instead of hundreds of nodes.
func _build_distant_windows() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 19700101
	for plan in BG_PLANS + BG_LOW_PLANS:
		var x: float = plan[0]
		var center_y: float = plan[1]
		var width: float = plan[2]
		var depth: float = plan[3]
		var height: float = plan[4]
		# Front facade plane plus the window box that sticks 15 cm out of it.
		var facade_z := depth * 0.5 - center_y + 0.16
		var cols := maxi(3, int(width / 1.55))
		var rows := maxi(2, int((height - 3.4) / 2.6))
		var step_x := width / float(cols)
		var step_z := (height - 3.4) / float(rows)
		for col in cols:
			var cx := x - width * 0.5 + (col + 0.5) * step_x
			for row in rows:
				if rng.randf() > 0.5:
					continue
				var cy := 2.2 + (row + 0.5) * step_z
				_queue_window_transform(
					Transform3D(
						Basis().scaled(Vector3(0.80, 1.06, 1.0)),
						Vector3(cx, cy, facade_z)
					),
					rng
				)


## Adds one window quad to the batch for its randomly chosen tint.
func _queue_window(position: Vector3, size: Vector2, rng: RandomNumberGenerator) -> void:
	# QuadMesh faces +Z; turn it to face the street (-X) before scaling.
	var basis := Basis(Vector3.UP, -PI * 0.5) * Basis.from_scale(
		Vector3(size.x, size.y, 1.0)
	)
	_queue_window_transform(Transform3D(basis, position), rng)


func _queue_window_transform(transform: Transform3D, rng: RandomNumberGenerator) -> void:
	var tint := rng.randi() % _window_materials.size()
	if not _window_batches.has(tint):
		_window_batches[tint] = []
	_window_batches[tint].append(transform)


func _flush_window_batches() -> void:
	for tint in _window_batches:
		_add_window_batch(tint, _window_batches[tint])
	_window_batches.clear()


func _add_window_batch(tint: int, transforms: Array) -> void:
	var multimesh := MultiMesh.new()
	multimesh.transform_format = MultiMesh.TRANSFORM_3D
	multimesh.mesh = _quad
	multimesh.instance_count = transforms.size()
	for i in transforms.size():
		multimesh.set_instance_transform(i, transforms[i])
	var batch := MultiMeshInstance3D.new()
	batch.multimesh = multimesh
	batch.material_override = _window_materials[tint]
	batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(batch)


func _add_mesh_batch(
	parent: Node3D,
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
	parent.add_child(batch)


func _queue_bulb(position: Vector3, material_index: int) -> void:
	if not _bulb_batches.has(material_index):
		_bulb_batches[material_index] = []
	_bulb_batches[material_index].append(Transform3D(Basis.IDENTITY, position))


func _flush_bulb_batches() -> void:
	for material_index in _bulb_batches:
		var transforms: Array = _bulb_batches[material_index]
		var multimesh := MultiMesh.new()
		multimesh.transform_format = MultiMesh.TRANSFORM_3D
		multimesh.mesh = _bulb_mesh
		multimesh.instance_count = transforms.size()
		for i in transforms.size():
			multimesh.set_instance_transform(i, transforms[i])
		var batch := MultiMeshInstance3D.new()
		batch.multimesh = multimesh
		batch.material_override = _bulb_materials[material_index]
		batch.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(batch)
	_bulb_batches.clear()


func _build_shop_garlands() -> void:
	for index in SHOP_Z.size():
		var center: float = SHOP_Z[index]
		for bulb_index in GARLAND_BULBS:
			var t := float(bulb_index) / float(GARLAND_BULBS - 1)
			var z := center - SHOP_HALF_W + SHOP_HALF_W * 2.0 * t
			var y := GARLAND_Y - 0.16 * sin(PI * t)
			_queue_bulb(
				Vector3(GARLAND_X, y, z),
				(bulb_index + index) % _bulb_materials.size()
			)


func _build_shop_lights() -> void:
	for center in SHOP_Z:
		var light := OmniLight3D.new()
		light.position = Vector3(8.35, 1.85, center)
		light.light_color = Color(1.0, 0.72, 0.44)
		light.light_energy = 1.2
		light.omni_range = 5.0
		light.shadow_enabled = false
		add_child(light)





func _build_canopy_lights() -> void:
	# Warm lamps under the pavilion roof keep the station readable at night.
	for z in [1.0, -4.2]:
		var light := OmniLight3D.new()
		light.position = Vector3(0.0, 2.45, z)
		light.light_color = Color(1.0, 0.80, 0.55)
		light.light_energy = 0.8
		light.omni_range = 9.0
		light.shadow_enabled = false
		add_child(light)


func _build_cars() -> void:
	var lanes := [
		[LANE_NEAR, -1.0, 7.0, 4.0],
		[LANE_FAR, 1.0, 6.4, -16.0],
		[LANE_NEAR, -1.0, 8.6, -34.0],
		[LANE_FAR, 1.0, 7.8, 22.0],
	]
	for lane in lanes:
		var car := _make_car()
		car.position = Vector3(lane[0], 0.0, lane[3])
		car.rotation.y = 0.0 if lane[1] < 0.0 else PI
		add_child(car)
		_cars.append(car)
		_car_directions.append(lane[1])
		_car_speeds.append(lane[2])


func _make_car() -> Node3D:
	var car := Node3D.new()
	car.name = "Car"

	var paint := StandardMaterial3D.new()
	paint.albedo_color = Color(0.16, 0.18, 0.22)
	paint.roughness = 0.35
	paint.metallic = 0.6

	var glass := StandardMaterial3D.new()
	glass.albedo_color = Color(0.05, 0.07, 0.09)
	glass.roughness = 0.12
	glass.metallic = 0.4

	var body := MeshInstance3D.new()
	var body_mesh := BoxMesh.new()
	body_mesh.size = Vector3(1.75, 0.55, 4.05)
	body.mesh = body_mesh
	body.material_override = paint
	body.position = Vector3(0.0, 0.62, 0.0)
	car.add_child(body)

	var cabin := MeshInstance3D.new()
	var cabin_mesh := BoxMesh.new()
	cabin_mesh.size = Vector3(1.55, 0.46, 1.95)
	cabin.mesh = cabin_mesh
	cabin.material_override = glass
	cabin.position = Vector3(0.0, 1.10, 0.15)
	car.add_child(cabin)

	var wheel_mesh := CylinderMesh.new()
	wheel_mesh.top_radius = 0.31
	wheel_mesh.bottom_radius = 0.31
	wheel_mesh.height = 0.20
	wheel_mesh.radial_segments = 10
	var rubber := StandardMaterial3D.new()
	rubber.albedo_color = Color(0.04, 0.04, 0.05)
	rubber.roughness = 0.9
	var wheels: Array[Transform3D] = []
	for sx in [-1.0, 1.0]:
		for sz in [-1.0, 1.0]:
			wheels.append(Transform3D(
				Basis(Vector3.BACK, PI * 0.5),
				Vector3(sx * 0.82, 0.31, sz * 1.30)
			))
	_add_mesh_batch(car, wheel_mesh, rubber, wheels, true)

	var head_material := _emissive_material(Color(1.0, 0.93, 0.78), 4.0)
	var tail_material := _emissive_material(Color(1.0, 0.10, 0.06), 3.0)
	var lamp_mesh := SphereMesh.new()
	lamp_mesh.radius = 0.09
	lamp_mesh.height = 0.18
	lamp_mesh.radial_segments = 8
	lamp_mesh.rings = 4
	var heads: Array[Transform3D] = []
	var tails: Array[Transform3D] = []
	for sx in [-0.62, 0.62]:
		heads.append(Transform3D(Basis.IDENTITY, Vector3(sx, 0.72, -2.03)))
		tails.append(Transform3D(Basis.IDENTITY, Vector3(sx, 0.72, 2.03)))
	_add_mesh_batch(car, lamp_mesh, head_material, heads, false)
	_add_mesh_batch(car, lamp_mesh, tail_material, tails, false)

	var beam := SpotLight3D.new()
	beam.position = Vector3(0.0, 0.78, -2.05)
	beam.light_color = Color(1.0, 0.92, 0.76)
	beam.light_energy = 4.5
	beam.spot_range = 28.0
	beam.spot_angle = 26.0
	beam.spot_angle_attenuation = 1.1
	beam.shadow_enabled = false
	car.add_child(beam)

	return car
