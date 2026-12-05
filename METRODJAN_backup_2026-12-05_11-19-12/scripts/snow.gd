class_name Snowfall
extends GPUParticles3D

## Falling snow. The emitter follows the active camera so the menu backdrop and
## the first-person scene share one weather system; flakes stay in world space,
## so they never drag along when the camera moves.

const EMITTER_HEIGHT := 8.0
const EMITTER_EXTENT := 11.0
const FLAKE_SIZE := 0.052
# Allocate the heaviest preset once. Density is then scaled with
# `amount_ratio`; changing `amount` or calling `restart()` would clear the
# sky and make the snowfall visibly begin from scratch when modes are swapped.
const MAX_FLAKES := 7000

var _direction := Vector3(0.10, -1.0, 0.04)
var _spread := 22.0
var _speed_min := 0.45
var _speed_max := 1.10


func _ready() -> void:
	amount = MAX_FLAKES
	lifetime = 14.0
	randomness = 0.4
	local_coords = false
	cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	visibility_aabb = AABB(
		Vector3(-40.0, -32.0, -40.0), Vector3(80.0, 80.0, 80.0)
	)
	process_material = _make_process_material()
	draw_pass_1 = _make_flake_mesh()
	_follow_camera()


## Changes how much and how hard it snows. Heavy presets raise the flake count
## and the fall speed and tilt the flakes further downwind.
func configure(
	flake_count: int,
	speed_min: float,
	speed_max: float,
	direction: Vector3,
	spread: float
) -> void:
	# No restart: flakes already in the air keep falling, only the density and
	# the behaviour of newly spawned flakes change.
	amount_ratio = clampf(float(flake_count) / float(MAX_FLAKES), 0.0, 1.0)
	_speed_min = speed_min
	_speed_max = speed_max
	_direction = direction.normalized()
	_spread = spread
	var mat := process_material as ParticleProcessMaterial
	if mat != null:
		mat.direction = _direction
		mat.spread = _spread
		mat.initial_velocity_min = _speed_min
		mat.initial_velocity_max = _speed_max


func _process(_delta: float) -> void:
	_follow_camera()


func _follow_camera() -> void:
	var camera := get_viewport().get_camera_3d()
	if camera == null:
		return
	global_position = camera.global_position + Vector3(0.0, EMITTER_HEIGHT, 0.0)


func _make_process_material() -> ParticleProcessMaterial:
	var mat := ParticleProcessMaterial.new()
	mat.emission_shape = ParticleProcessMaterial.EMISSION_SHAPE_BOX
	mat.emission_box_extents = Vector3(EMITTER_EXTENT, 0.4, EMITTER_EXTENT)
	mat.direction = _direction
	mat.spread = _spread
	mat.initial_velocity_min = _speed_min
	mat.initial_velocity_max = _speed_max
	# Very weak gravity plus a little sideways drift: slow, floating flakes
	# rather than rain.
	mat.gravity = Vector3(0.06, -0.06, 0.02)
	mat.scale_min = 0.55
	mat.scale_max = 1.50
	mat.angle_min = 0.0
	mat.angle_max = 360.0
	mat.angular_velocity_min = -30.0
	mat.angular_velocity_max = 30.0
	return mat


func _make_flake_mesh() -> QuadMesh:
	var image := Image.create(32, 32, false, Image.FORMAT_RGBA8)
	for y in 32:
		for x in 32:
			var distance := Vector2(x + 0.5, y + 0.5).distance_to(
				Vector2(16.0, 16.0)
			) / 16.0
			var alpha := clampf(1.0 - distance, 0.0, 1.0)
			alpha = alpha * alpha * (3.0 - 2.0 * alpha)
			image.set_pixel(x, y, Color(1.0, 1.0, 1.0, alpha))
	var texture := ImageTexture.create_from_image(image)

	var flake := StandardMaterial3D.new()
	flake.albedo_texture = texture
	flake.albedo_color = Color(0.95, 0.97, 1.0, 0.9)
	flake.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	flake.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	flake.billboard_mode = BaseMaterial3D.BILLBOARD_ENABLED
	flake.billboard_keep_scale = true
	flake.disable_receive_shadows = true
	flake.cull_mode = BaseMaterial3D.CULL_DISABLED

	var mesh := QuadMesh.new()
	mesh.size = Vector2(FLAKE_SIZE, FLAKE_SIZE)
	mesh.material = flake
	return mesh
