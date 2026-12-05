class_name StudentActor
extends CharacterBody3D

signal sprint_used
## The main student actor — a pixel-art billboard living in the 3D metro car.
##
## The 64x64 rig from the character pack is drawn as an upright billboard: it
## turns to face the camera around the vertical axis and is shifted half a
## sprite up, which pins the drawn feet to this node's origin. Movement picks
## one of the 5-view rows from the direction relative to the camera, so all
## eight directions read correctly from the side view.
##
## The walk rows are 8-frame loops: walk_front / walk_back / walk_side and the
## two three-quarter rows (walk_front34 / walk_back34), mirrored with flip_h.

@export_group("Movement")
## Human walking pace is about 1.4 m/s; inside a car with seats on both sides
## anything faster read as a jog that the 8-frame cycle cannot keep up with.
@export var walk_speed: float = 1.9
@export var sprint_speed: float = 3.2
## Real bodies need about a fifth of a second to reach walking speed, so the
## student leans into the step instead of snapping to full speed.
@export var acceleration: float = 12.0
@export var gravity: float = 20.0

@export_group("Presentation")
@export var sprite_pixel_size: float = 0.028
@export var shadow_radius: float = 0.38

const SPRITE_PIXELS := 64
## Ground a full eight-frame walk cycle is drawn to cover, in metres. The clip is
## authored at 10 fps, which is faster than the feet would move at walking pace,
## so playback is retimed to the real speed instead of skating over the floor.
const WALK_CYCLE_METRES := 1.45
## The quad's bottom edge would be coplanar with the floor and flicker against
## it, so the sprite is sunk into the floor by a fraction of a texel.
const SPRITE_SINK := 0.012

## Sitting is drawn from the front, never from the side. The bench runs along the
## car, so a commuter sits facing the aisle - and the aisle is where the camera
## looks from. The pack's front row is also the only one that tells the story the
## seat needs: `sit_down` starts with the backpack off the back and held in both
## arms, brings it down onto the lap and its last frame lands exactly on the
## first frame of `sit_front_idle`; `stand_up` runs the same pose back up to the
## feet. The profile row had legs, but it turned the seated body along the bench,
## which read as a man sitting sideways on the seat.
##
## The bench across the aisle faces the other way, so a passenger there has their
## back to the camera and holds the back row `sit_back_idle` instead. The sheet
## has no seated-from-behind descent, so both rows lower onto the cushion through
## `sit_down` and the seated row takes over once the body is down.
##
## Both transitions are one-shot clips (loop is off in the SpriteFrames) and the
## node spends exactly their length leaning the last 0.36 m onto the cushion.
enum SitPhase { STANDING, SITTING_DOWN, SEATED, STANDING_UP }

const SeatPose := preload("res://crowd/scripts/seat_pose.gd")
const SIT_CLIP := &"sit_down"
const STAND_CLIP := &"stand_up"
const SIT_IDLE_CLIP := &"sit_front_idle"
## Same seat, seen from behind: the near-side bench in this shot.
const SIT_BACK_CLIP := &"sit_back_idle"
## Same seat seen across the station: the ring bench's +Z / -Z sides.
const SIT_SIDE_CLIP := &"sit_side_idle"
## The seated drawings keep the hips a hand's width below the sprite origin, so
## parking the node on the floor buried the body in the bench's front panel and
## left the legs hanging over it. The seated body is parked this much higher, and
## the contact shadow stays on the floor.
const SIT_HIP_LIFT := 0.10

## Micro motion adds a walking bob and standing breath without moving collision.
const WALK_BOB := 0.012
const IDLE_BREATH := 0.006
const WALK_BOB_SPEED := 2.4
## Metres of walking between two footfalls.
const STEP_TRAVEL := 0.62
const STEP_PITCH_MIN := 0.93
const STEP_PITCH_MAX := 1.07
const STEP_CLIP := "res://audio/step.ogg"
const CLOTH_CLIP := "res://audio/cloth.ogg"
const STEP_DB := -9.0
const CLOTH_DB := -7.0
## The bus the atmosphere layer mixes the small sounds on.
const SFX_BUS := "Mood_Sfx"

## Headphones. The pack draws the cups on the ears in every frame of every
## clip, so every clip has a twin re-rendered from the pack without them (see
## tools/make_headphone_frames.py); the twin is simply the pack's name with
## `off_` in front, so walking, sitting, standing, idling and the exit all keep
## the same pose with or without the headphones.
##
## The take-off/put-on clips are stitched from the pack's own
## `headphones_failing` poses: the hands clamp over the cups there (its
## exclamation marks and tears are cleaned away). The front view uses three of
## those poses, the side and back views get a hand stamped over each cup, since
## the pack does not draw raised arms from those angles. Both directions run
## through those poses: on idle -> hands at the ears -> off idle, and back.
const HP_OFF_CLIP := "headphones_off_%s"
const HP_ON_CLIP := "headphones_on_%s"
const HP_OFF_PREFIX := "off_"
## Hand on the cups sounds like a sleeve, not like a fabric fold on the body.
const HP_SOUND_PITCH := 1.24

@onready var sprite: AnimatedSprite3D = $Sprite
@onready var blob_shadow: MeshInstance3D = $BlobShadow
@onready var _body_shape: CollisionShape3D = $CollisionShape3D

var spawn_point: Vector3
## Yaw the walk input is read against - the aisle, not the camera: the camera is
## swung off the pure side view for depth, and A/D must still walk the car.
var _move_yaw: float = 0.0
var _view_basis: Basis = Basis.IDENTITY
var _facing_sector: int = 4  # 0 = away from the camera, 4 = toward it
var _emote_left: float = 0.0
var _locked: bool = false
var _sit_phase: int = SitPhase.STANDING
var _sit_left: float = 0.0
var _sit_duration: float = 1.0
var _sit_from := Vector3.ZERO
var _sit_to := Vector3.ZERO
## True while parked on a bench whose back is to the camera.
var _sit_back := false
## 0 for the front/back rows, +1 or -1 when the seat faces across the shot.
var _sit_side := 0
## Height the node stands at, so the sit lift can be taken off again on the way up.
var _floor_y := 0.0
var _seat_surface_y := 0.0
var _seat_material: ShaderMaterial
## Resting height of the contact shadow above the node.
var _shadow_y := 0.015
## Resting position of the sprite above the node.
var _sprite_base := Vector3.ZERO
## True while the student sits, stands or walks without the headphones on.
var _headphones_off := false
## Seconds left in the take-off / put-on clip, 0 while it is not running.
var _hp_left := 0.0
## Micro motion dial, switched by the atmosphere layer.
var _micro := true
var _bob := 0.0
var _bob_phase := 0.0
var _clock := 0.0
var _step_travel := 0.0
var _footsteps: AudioStreamPlayer
var _cloth: AudioStreamPlayer


func _ready() -> void:
	spawn_point = global_position
	sprite.pixel_size = sprite_pixel_size
	if sprite.material_override is ShaderMaterial:
		_seat_material = sprite.material_override.duplicate()
		sprite.material_override = _seat_material
	_build_blob_shadow()
	_build_audio()
	_play_idle()


## Called by the game after the camera exists: the sprite faces the camera but
## stays upright. A camera-aligned quad leans back by its height * cos(pitch),
## which at a 45 degree view is about 1.27 m of depth - enough to push the head
## into the far wall and out of sight. Standing the quad on world up keeps every
## pixel at the student's own position, and the perspective of the scene
## shortens it the same way it shortens a real person.
func attach_view(camera: Camera3D, movement_yaw: float = NAN) -> void:
	_move_yaw = camera.global_rotation.y if is_nan(movement_yaw) else movement_yaw
	var flat := camera.global_basis
	var right := Vector3(flat.x.x, 0.0, flat.x.z).normalized()
	var towards_viewer := Vector3(flat.z.x, 0.0, flat.z.z).normalized()
	_view_basis = Basis(right, Vector3.UP, towards_viewer)
	sprite.basis = _view_basis
	_sprite_base = Vector3.UP * (SPRITE_PIXELS * sprite_pixel_size * 0.5 - SPRITE_SINK)
	sprite.position = _sprite_base


## Takes the headphones off, or puts them back on. Only while standing: the
## transitions are drawn standing, and no seated frame has hands at the ears.
## The clip is picked by the view the student currently idles in, so the
## hands-at-the-ears frames only play when the body faces the camera.
func toggle_headphones() -> void:
	if _locked or _sit_phase != SitPhase.STANDING or _hp_left > 0.0:
		return
	_emote_left = 0.0
	var wanted := not _headphones_off
	var clip := StringName((HP_OFF_CLIP if wanted else HP_ON_CLIP) % _idle_view())
	if not sprite.sprite_frames.has_animation(clip):
		return
	_headphones_off = wanted
	sprite.speed_scale = 1.0
	sprite.flip_h = _facing_sector < 0
	_play(clip)
	_hp_left = _clip_length(clip)
	_play_cloth(HP_SOUND_PITCH)


## True while the headphones are off, for the HUD and the checks.
func has_headphones_off() -> bool:
	return _headphones_off


func facing_sector() -> int:
	return _facing_sector


func restore_appearance(headphones_off: bool, facing: int) -> void:
	_headphones_off = headphones_off
	_facing_sector = clampi(facing, -4, 4)
	_play_idle()


func play_victory() -> void:
	SeatPose.reset(_seat_material)
	_locked = true
	_emote_left = 0.0
	velocity = Vector3.ZERO
	sprite.speed_scale = 1.0
	sprite.flip_h = false
	_play(_headphone_clip(&"victory_exit_front"))


func respawn() -> void:
	_sit_phase = SitPhase.STANDING
	SeatPose.reset(_seat_material)
	_sit_left = 0.0
	_sit_back = false
	_sit_side = 0
	_headphones_off = false
	_hp_left = 0.0
	_bob = 0.0
	_step_travel = 0.0
	sprite.position = _sprite_base
	blob_shadow.position.y = _shadow_y
	global_position = spawn_point
	velocity = Vector3.ZERO
	_play_idle()


## True only while parked on a seat: the walk input is ignored in this phase.
func is_seated() -> bool:
	return _sit_phase == SitPhase.SEATED


## True while no sit transition is running, so a new one may start.
func can_sit() -> bool:
	return _sit_phase == SitPhase.STANDING


## Sits the student down on a spot picked by the game. `sit_down` takes the
## backpack off the back into the arms and lowers the body onto the cushion; the
## node leans the last 0.36 m across the seat for exactly as long as the clip.
## `back` is set for a bench whose back is to the camera: the body is then drawn
## from behind, with the pack still on its back. `hip_lift` is how far the node
## rises above the floor for the drawn hips to land on that seat's cushion.
func sit_down(seat_position: Vector3, back: bool = false, side: int = 0,
		hip_lift: float = NAN, surface_y: float = NAN) -> void:
	if _sit_phase != SitPhase.STANDING:
		return
	if is_nan(hip_lift):
		hip_lift = SIT_HIP_LIFT
	velocity = Vector3.ZERO
	_emote_left = 0.0
	# The transition clip is dropped; the seat rows have off twins, so the state
	# still carries onto the bench.
	_hp_left = 0.0
	_sit_back = back
	_sit_side = signi(side)
	_play_cloth(0.96)
	_floor_y = global_position.y
	_seat_surface_y = _floor_y + 0.44 if is_nan(surface_y) else surface_y
	_sit_from = global_position
	_sit_to = Vector3(seat_position.x, _floor_y + hip_lift, seat_position.z)
	blob_shadow.position.y = _shadow_y - hip_lift
	var seat_clip := _headphone_clip(SIT_CLIP)
	_sit_duration = _clip_length(seat_clip)
	_sit_left = _sit_duration
	# Facing the aisle: toward the camera on the far bench, away from it on the
	# near one. The station ring also has seats that face across the shot; those
	# use the existing side seated row, mirrored for the other side.
	if _sit_side != 0:
		_facing_sector = 2 if _sit_side > 0 else -2
		sprite.flip_h = _sit_side < 0
	else:
		_facing_sector = 0 if back else 4
		sprite.flip_h = false
	sprite.speed_scale = 1.0
	_play(seat_clip)
	_sit_phase = SitPhase.SITTING_DOWN


func stand_up(stand_position: Vector3) -> void:
	if _sit_phase != SitPhase.SEATED:
		return
	_sit_from = global_position
	_sit_to = Vector3(stand_position.x, _floor_y, stand_position.z)
	_play_cloth(1.06)
	blob_shadow.position.y = _shadow_y
	var stand_clip := _headphone_clip(STAND_CLIP)
	_sit_duration = _clip_length(stand_clip)
	_sit_left = _sit_duration
	_sit_phase = SitPhase.STANDING_UP
	sprite.speed_scale = 1.0
	sprite.flip_h = false
	_play(stand_clip)


func touches_passenger() -> bool:
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _body_shape.shape
	query.transform = _body_shape.global_transform
	query.collision_mask = CrowdNPC.PASSENGER_LAYER
	return not get_world_3d().direct_space_state.intersect_shape(query, 1).is_empty()


func _physics_process(delta: float) -> void:
	if _locked:
		velocity = Vector3.ZERO
		move_and_slide()
		return

	match _sit_phase:
		SitPhase.SEATED:
			# Parked on the cushion: the node is not moved at all, so the bench
			# collider cannot shove the student back out of the seat, and the
			# walk input is dead until F is pressed again.
			velocity = Vector3.ZERO
			_update_micro(delta, 0.0, true)
			return
		SitPhase.SITTING_DOWN, SitPhase.STANDING_UP:
			_sit_process(delta)
			_update_micro(delta, 0.0, false)
			return

	if _emote_left > 0.0:
		_emote_left = maxf(0.0, _emote_left - delta)
		if _emote_left <= 0.0:
			_play_idle()

	if _hp_left > 0.0:
		_hp_left = maxf(0.0, _hp_left - delta)
		if _hp_left <= 0.0:
			_play_idle()

	var input := Vector2(
		clampf(Input.get_axis(&"move_left", &"move_right") + Input.get_axis(&"ui_left", &"ui_right"), -1.0, 1.0),
		clampf(Input.get_axis(&"move_forward", &"move_back") + Input.get_axis(&"ui_up", &"ui_down"), -1.0, 1.0)
	)

	# The camera yaw is fixed, so "forward" is simply the camera's forward.
	var direction := Basis(Vector3.UP, _move_yaw) * Vector3(input.x, 0.0, input.y)
	if direction.length_squared() > 1.0:
		direction = direction.normalized()

	var sprinting := Input.is_action_pressed(&"sprint")
	if sprinting and not direction.is_zero_approx():
		sprint_used.emit()
	var speed := sprint_speed if sprinting else walk_speed
	var target := direction * speed
	var horizontal := Vector3(velocity.x, 0.0, velocity.z)
	horizontal = horizontal.move_toward(target, acceleration * delta)
	velocity.x = horizontal.x
	velocity.z = horizontal.z

	if is_on_floor():
		velocity.y = 0.0
	else:
		velocity.y -= gravity * delta

	move_and_slide()
	if not direction.is_zero_approx():
		CrowdNPC.nudge_passengers(self, _body_shape, get_position_delta())

	var moved_speed := Vector2(velocity.x, velocity.z).length()
	_update_micro(delta, moved_speed, false)
	_update_footsteps(delta, moved_speed)

	if _emote_left > 0.0 and direction.length_squared() > 0.01:
		_emote_left = 0.0
	# The headphone clip is never cut short by walking: taking them off has to
	# be seen, so the walk input keeps moving the body under the emote and the
	# off idle takes over when it ends.
	if _emote_left <= 0.0 and _hp_left <= 0.0:
		_update_animation(direction, speed)


## The settle onto and off the bench. Nothing is simulated here: the node is
## moved straight to the lerped spot, so no recovery push from the seat collider
## can shove the student out of the bench mid-transition.
func _sit_process(delta: float) -> void:
	velocity = Vector3.ZERO
	_sit_left = maxf(0.0, _sit_left - delta)
	var travel := clampf(1.0 - _sit_left / _sit_duration, 0.0, 1.0)
	global_position = _sit_from.lerp(_sit_to, smoothstep(0.0, 1.0, travel))
	var bending := smoothstep(0.55, 1.0, travel) if _sit_phase == SitPhase.SITTING_DOWN \
		else 1.0 - smoothstep(0.0, 0.46, travel)
	SeatPose.fit(_seat_material, SeatPose.hip_row(&"student", _sit_side),
		_seat_surface_y - _floor_y + SPRITE_SINK, sprite_pixel_size, 0.0, bending, float(SPRITE_PIXELS))
	if _sit_left > 0.0:
		return
	if _sit_phase == SitPhase.SITTING_DOWN:
		_sit_phase = SitPhase.SEATED
		# Same drawing the clip ended on, now breathing instead of descending.
		_play_sit_idle()
	else:
		SeatPose.reset(_seat_material)
		_sit_phase = SitPhase.STANDING
		_play_idle()


## The five-view sector for any world direction. 0 = away from the camera (up
## the screen), 4 = toward it, negative values mirror the sprite.
func _sector_for(direction: Vector3) -> int:
	if direction.length_squared() < 0.0001:
		return _facing_sector
	var local := Basis(Vector3.UP, _move_yaw).inverse() * direction
	var angle := atan2(local.x, -local.z)
	return clampi(int(round(angle / (PI / 4.0))), -4, 4)


## The seated front row: the student on the cushion, the backpack in the arms.
func _play_sit_idle() -> void:
	sprite.speed_scale = 1.0
	if _sit_side != 0:
		sprite.flip_h = _sit_side < 0
		_play(_headphone_clip(SIT_SIDE_CLIP))
		return
	sprite.flip_h = false
	_play(_headphone_clip(SIT_BACK_CLIP if _sit_back else SIT_IDLE_CLIP))


func _update_animation(direction: Vector3, speed: float) -> void:
	if direction.length_squared() < 0.01:
		_play_idle()
		return

	var sector := _sector_for(direction)
	_facing_sector = sector
	sprite.flip_h = sector < 0

	var clip: StringName
	match absi(sector):
		0:
			clip = &"walk_back"
		1:
			clip = &"walk_back34"
		2:
			clip = &"walk_side"
		3:
			clip = &"walk_front34"
		_:
			clip = &"walk_front"
	clip = _headphone_clip(clip)
	_play(clip)
	_sync_cadence(speed, clip)


func _sync_cadence(speed: float, clip: StringName) -> void:
	var frames := sprite.sprite_frames
	var count := frames.get_frame_count(clip)
	var authored := frames.get_animation_speed(clip)
	if count <= 0 or authored <= 0.0:
		return
	var seconds := WALK_CYCLE_METRES / maxf(0.3, speed)
	sprite.speed_scale = clampf((count / seconds) / authored, 0.7, 2.4)


## Which of the three drawn idle views the current facing sector uses.
func _idle_view() -> String:
	var sector := absi(_facing_sector)
	if sector <= 1:
		return "back"
	return "side" if sector == 2 else "front"


func _play_idle() -> void:
	sprite.flip_h = _facing_sector < 0
	_play(_headphone_clip(StringName("idle_%s" % _idle_view())))
	sprite.speed_scale = 1.0


## The pack's clip, or its `off_` twin once the cups are off. The twin is
## always in the sheet (tools/make_headphone_frames.py writes one per clip); the
## check keeps a missing one from breaking the animation.
func _headphone_clip(clip: StringName) -> StringName:
	if not _headphones_off:
		return clip
	var bare := StringName(HP_OFF_PREFIX + String(clip))
	return bare if sprite.sprite_frames.has_animation(bare) else clip


func _play(clip: StringName) -> void:
	if sprite.animation != clip:
		sprite.play(clip)
	elif not sprite.is_playing():
		sprite.play(clip)


func _clip_length(clip: StringName) -> float:
	var frames := sprite.sprite_frames
	return frames.get_frame_count(clip) / maxf(0.01, frames.get_animation_speed(clip))


## Micro motion. The billboard sits `_sprite_base` above the node; the bob only
## moves that offset, so the feet stay on the floor line and the contact shadow,
## the collision and the sit spots are untouched.
func _sprite_anchor() -> Vector3:
	if _sit_phase != SitPhase.STANDING:
		return _sprite_base - Vector3.UP * (global_position.y - _floor_y)
	return _sprite_base


func _update_micro(delta: float, speed: float, seated: bool) -> void:
	_clock += delta
	if not _micro:
		_bob = 0.0
		sprite.position = _sprite_anchor()
		return
	var target := 0.0
	if seated:
		target = 0.0
	elif speed > 0.25:
		_bob_phase += delta * (6.0 + speed * WALK_BOB_SPEED)
		target = sin(_bob_phase) * WALK_BOB
	else:
		target = sin(_clock * 1.7) * IDLE_BREATH
	_bob = lerpf(_bob, target, 1.0 - exp(-14.0 * delta))
	sprite.position = _sprite_anchor() + Vector3(0.0, 0.0 if seated else _bob, 0.0)


## One footfall every STEP_TRAVEL metres of actual walking, so the cadence
## follows the speed instead of the frame rate.
func _update_footsteps(delta: float, speed: float) -> void:
	if _footsteps == null or not is_on_floor() or speed < 0.25:
		return
	_step_travel += speed * delta
	if _step_travel < STEP_TRAVEL:
		return
	_step_travel = 0.0
	_footsteps.pitch_scale = randf_range(STEP_PITCH_MIN, STEP_PITCH_MAX)
	_footsteps.volume_db = STEP_DB + randf_range(-2.0, 1.0)
	_footsteps.play()


func _play_cloth(pitch: float) -> void:
	if _cloth == null:
		return
	_cloth.pitch_scale = pitch + randf_range(-0.03, 0.03)
	_cloth.volume_db = CLOTH_DB + randf_range(-2.0, 1.0)
	_cloth.play()


## Micro motion is switched by the atmosphere layer (key 6).
func set_micro_motion(on: bool) -> void:
	_micro = on
	if not on and is_node_ready():
		_bob = 0.0
		sprite.position = _sprite_anchor()


func _build_audio() -> void:
	_footsteps = _one_shot(STEP_CLIP, STEP_DB)
	_cloth = _one_shot(CLOTH_CLIP, CLOTH_DB)


func _one_shot(path: String, volume_db: float) -> AudioStreamPlayer:
	var stream: AudioStream = load(path)
	if stream == null:
		return null
	var player := AudioStreamPlayer.new()
	player.name = path.get_file().get_basename().capitalize()
	player.stream = stream
	player.volume_db = volume_db
	if AudioServer.get_bus_index(SFX_BUS) >= 0:
		player.bus = SFX_BUS
	add_child(player)
	return player


func _build_blob_shadow() -> void:
	var image := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	image.fill(Color(0, 0, 0, 0))
	for y in 64:
		for x in 64:
			var distance := Vector2(x - 31.5, y - 31.5).length() / 31.5
			var alpha := clampf(1.0 - distance, 0.0, 1.0)
			# This patch is only the contact darkening under the soles now that the
			# sprite casts a real silhouette: soft, tight and not a platter.
			image.set_pixel(x, y, Color(0.0, 0.0, 0.0, pow(alpha, 2.2) * 0.45))

	var material := StandardMaterial3D.new()
	material.albedo_texture = ImageTexture.create_from_image(image)
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.cull_mode = BaseMaterial3D.CULL_DISABLED
	# Blended before the ghost shell (0..40) instead of sorting against it by
	# distance, which made the patch shimmer under the feet.
	material.render_priority = -10

	var plane := PlaneMesh.new()
	plane.size = Vector2(shadow_radius * 2.0, shadow_radius * 2.0)
	plane.material = material

	blob_shadow.mesh = plane
	blob_shadow.position = Vector3(0.0, _shadow_y, 0.0)
	blob_shadow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
