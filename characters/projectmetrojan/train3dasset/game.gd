extends Node3D
## "Last Car" — the playable scene built on the 4-car metro model.
##
## The camera is a 45 degree side view: the train runs across the screen and the
## student is read in profile. The lens is what gives the shot its depth - a
## 35 mm on a 24 mm sensor at 5,65 m, close enough that the student reads 1,6
## times larger than in the old 9 m framing, so the near frames and the near
## bench sit visibly closer than the far wall while the composition stays a side
## view. A short smoothing lag and a small look-ahead lean keep the shot focused
## on the student without jitter. Near a wall the camera holds its safe axis
## instead of pushing into it; see the wall-stop block below.
##
## Looking into a closed car from the side puts the near wall and the near seat
## row straight in front of the student, so the near half of the shell becomes a
## translucent ghost at load time, and the roof, ceiling, windows, lamps and
## ceiling displays are removed on top of that. Collisions are untouched (they
## live on separate StaticBody3D nodes).
##
## The rest is the game loop: walk from Car_01 to the glowing EXIT ring in
## Car_04, open the station-side doors with E, and ride again with R.

const GOAL_Z := -36.0
const GOAL_RADIUS := 1.6
const CAR_HALF_LENGTH := 38.27
const CAR_PITCH := 20.2

const CAMERA_PITCH_DEG := 45.0
## Movement yaw: the car runs along Z, so A/D must stay parallel to the aisle
## whatever angle the camera is swung to.
const CAMERA_YAW_DEG := 90.0
## No swing at all: dead square to the car, so the aisle and the seats keep their
## place on screen and only the lens supplies the depth.
const CAMERA_SWING_DEG := 0.0
## The lens is the dial for "how 3D does the car look". A 35 mm on a 24 mm sensor
## is the working lens: wide enough that the near window frames, near bench and
## platform read a head closer than the far wall, long enough that the car is not
## smeared across the frame. Wider (24 mm) inflates the ghost near half until the
## lower third is milky; longer (70 mm and up) flattens back into an elevation.
const CAMERA_FOCAL_MM := 35.0
const CAMERA_SENSOR_MM := 24.0

## Distance from the focus point back along the side view, in metres. The old
## shot stood 9,04 m back (6,2 m of carriage through the 35 mm lens); 5,65 m is
## 37,5 percent closer and draws the student 1,6 times larger, with the lens and
## the look direction untouched.
@export var camera_distance: float = 5.65
## How far the focus leans ahead of the student, in the walk direction, so the
## shot leaves room ahead. Eased, so it does not snap when the student stops.
@export var look_ahead: float = 0.5
## Seconds the camera takes to settle onto its target: gentle enough to hide the
## walk bob, short enough that the shot still feels locked to the student.
@export var follow_smoothing: float = 0.15
## The nearest a wall surface may come to the camera sphere, in metres. The
## camera centre is kept camera_radius + this far from the contact point.
@export var wall_stop_distance: float = 1.0
## Radius of the sphere swept from the current to the desired camera position.
## A thin ray slips past corners and past the hall wall's top edge; the sphere
## and its contact normal are what the stop is built on.
@export var camera_radius: float = 0.5

## The focus sits this high on the student, roughly the chest.
const CAMERA_FOCUS_HEIGHT := 0.95
## Raising the focus along the camera's own up axis drops the student a touch
## below the middle of the frame, which is what leaves room ahead.
const CAMERA_FRAME_RAISE := 0.25
## The shot eases in from the old distance over this long when the follow
## camera first runs, so the closer framing never arrives as a jump.
const CAMERA_INTRO_TIME := 0.4
const CAMERA_INTRO_FACTOR := 1.6

## The wall stop. Physics layer 20, named "CameraWalls" in project.godot, is
## carried only by the wall, pillar, car shell and tunnel portal bodies; the
## player, benches, props and the train interior never enter it. The limit is
## recomputed from the desired position every frame, so it is a position clamp,
## never a camera mode: free axes keep following and a clear axis is released
## the same frame.
const CAMERA_WALL_LAYER := 1 << 19
## Long moves (the intro, a catch-up after a teleport) are cut into steps this
## long, so a fast frame can never carry the sphere across a thin wall.
const CAMERA_WALL_STEP := 0.25
## Redirects allowed in one frame: the sphere can slide along a face and still
## round a corner instead of stopping dead against the first one.
const CAMERA_WALL_SLIDES := 4
## A camera found already inside the stop band eases out over about this long.
## A path that hits a wall is still stopped hard in the same frame.
const CAMERA_WALL_PUSH_TIME := 0.15

const CAR_WALL_SURFACES: Array[String] = [
	"Body_DarkBlue", "Interior_LightGrey", "Door_Interior", "Black_Trim",
]

const DOOR_CLIPS := {"left": "Doors_Left_Open", "right": "Doors_Right_Open"}
const DOOR_REACH := 2.8

## The station sign above the platform-side doors. One small viewport feeds
## every panel, so the text scrolls in sync across the whole train.
const STATION_SIGN_TEXT := "СТАНЦИЯ РАЙЫМБЕК БАТЫРА"
const STATION_SIGN_GAP := "     "
const STATION_SIGN_PIXELS := Vector2i(384, 104)
const STATION_SIGN_FONT_SIZE := 62
const STATION_SIGN_SPEED := 64.0
const STATION_SIGN_SIZE := Vector2(0.96, 0.26)

## Sitting: seats are read off the model at load, not placed by hand. Every
## upward face of the blue cushion surface is a cushion top; the two triangles of
## one cushion are merged into a single spot. The anchors live on the aisle side
## of the bench, so the student's feet stay in the walkway while the drawn body
## drops into the seat.
const CAR_FLOOR_Y := 1.10
## Seat cushions sit about 0.42 m over the car floor (cushion tops at Y ~1.51).
const SEAT_TOP_MIN := CAR_FLOOR_Y + 0.32
const SEAT_TOP_MAX := CAR_FLOOR_Y + 0.58
## Cushion front edge is 0.78 m from the car centre line; the sprite plane sits
## just clear of it, and standing up returns the student to the middle of the
## aisle so the capsule never spawns inside the bench.
const SEAT_SIT_OFFSET := 0.72
const SEAT_STAND_OFFSET := 0.30
## Two triangles of one cushion are ~0.15 m apart; neighbouring cushions ~0.33 m.
const SEAT_MERGE := 0.22
## The student has to be at the bench, not merely in the aisle. Moving the body
## 0.7 m sideways while the stand-to-sit clip plays read as gliding across the
## floor; pressed against the bench the capsule stops 0.36 m from the seat spot,
## so the slide onto it is a short lean and the feet never skate.
const SEAT_REACH := 0.58
## The authored Vibration clip bobs the car by 8.5 mm, which is under a pixel on
## screen; it is played on its own player and scaled up to a visible rumble.
const RUMBLE_CLIP := "Vibration"
const RUMBLE_GAIN := 4.0
## The node the Vibration clip bounces, relative to the AnimationPlayer root.
const TRAIN_ROOT_NODE := "MetroTrain_4Cars"

## Everything below this distance from the car centre line is "near side": it
## sits between the camera and the aisle, so it is drawn as a ghost (see
## _ghost_near_side).
const CUT_X := 0.42
## The real station is placed with the train on its right-hand track. The near
## half of its roof and walls is removed so this same carriage camera can see
## the platform, columns and far wall around the train.
const STATION_CUT_X := -5.665
## The cutaway stops short of both end walls and the exit structures. Cutting
## those left their interiors open to the scene background (a hard black void)
## and sliced the exit tunnel down the middle, so the last few metres of the
## hall are kept whole.
const STATION_END_KEEP_Z := 38.5
## Ceiling lamps and hatches: semi-transparent, still recognisable as lamps.
## Both opacity groups are adjustable in game - [ ] for the near side and , . for
## the ceiling - so they can be dialled in by eye without touching the code.
## 0 hides the two ceiling stripes completely; , . raises them back if wanted.
const FIXTURE_ALPHA := 0.0

## Opacity of the near half, per surface. Big panels have to be almost clear:
## a 40 percent wall turned the whole shot into frosted glass (a sheet of pale
## haze over every pixel, plus a second bench stacked over the first one). The
## thin frames, poles and rails stay readable instead - they are what tells the
## eye "there is a wall here" without covering the student.
const GHOST_ALPHA := {
	"Body_DarkBlue": 0.06,
	"Interior_LightGrey": 0.05,
	"Door_Interior": 0.07,
	"Gangway_Rubber": 0.12,
	"Seat_Blue": 0.1,
	"Seat_Frame": 0.22,
	"Signal_Red": 0.3,
	# Window frames, wall brackets, grab rails and poles stay readable on the near
	# side, so the wall and its windows still read as a wall.
	"Black_Trim": 0.45,
	"Chrome": 0.45,
	"Steel_Dark": 0.35,
}
const GHOST_ALPHA_FALLBACK := 0.2
## The readout reports this surface as the overall near-side value.
const GHOST_READOUT_SURFACE := "Body_DarkBlue"

const HIDDEN_SURFACES: Array[String] = [
	"Roof_Grey",
	"Roof_Equipment",
	"Ceiling_White",
	"Window_Glass_Tinted",
]

## The model reuses the "Underframe" material for the boxes standing on the roof
## - those were the hatches hanging over the aisle. Inside a car body node that
## material is only ever those boxes (the real undercarriage is a separate node),
## so they are hidden together with the roof.
const BODY_HIDDEN_SURFACES: Array[String] = ["Underframe"]

## Surfaces that make up the shell around the aisle. Their near half is dropped.
const CUT_SURFACES: Array[String] = [
	"Body_DarkBlue",
	"Interior_LightGrey",
	"Door_Interior",
	"Seat_Frame",
	"Seat_Blue",
	"Steel_Dark",
	"Chrome",
	"Black_Trim",
	"Signal_Red",
	"Gangway_Rubber",
]

@onready var train: Node3D = $Train
@onready var station: Node3D = $Station
@onready var student: StudentActor = $Student
@onready var generated_crowd: GeneratedCrowd = $GeneratedCrowd
@onready var camera: Camera3D = $Camera3D
@onready var objective_label: Label = $HUD/Objective
@onready var progress_label: Label = $HUD/Progress
@onready var prompt_label: Label = $HUD/Prompt
@onready var hint_label: Label = $HUD/Hint
@onready var tune_label: Label = $HUD/Tune
@onready var banner_label: Label = $HUD/Banner

var _player: StudentActor
var _camera_side: float = 0.0
var _anim_player: AnimationPlayer
## The near-side doors and the rumble need players of their own: one player can
## only run one clip, and the authored door clips pin the opposite side.
var _near_doors: AnimationPlayer
var _rumble: AnimationPlayer
var _doors: Array[MeshInstance3D] = []
var _door_open := {"left": false, "right": false}
## One entry per bench cushion, keyed "sit", "stand" and "facing".
var _seats: Array[Dictionary] = []
## The station's ring benches use the same sit path but keep their own list, so
## the train's authored 160 cushion anchors stay untouched.
var _station_seats: Array[Dictionary] = []
var _stand_spot := Vector3.ZERO
## Countdown for the "that bench is a ghost" message when F is pressed at the
## near half of the car, where there is no seat to sit on.
var _goal_ring: MeshInstance3D
var _won := false
var _ghost_materials: Array[StandardMaterial3D] = []
var _faded_materials: Array[StandardMaterial3D] = []
## Look-ahead direction, eased so the focus does not snap when the student
## stops or turns.
var _look_ahead_dir := Vector3.ZERO
## Seconds left of the intro zoom at scene start.
var _intro_left := CAMERA_INTRO_TIME
## Per-axis speed ease for the wall stop: 0 is normal follow, 1 is fully eased.
## It is rebuilt from the desired position every frame, not a frozen state.
var _wall_sphere: SphereShape3D
var _wall_cast_from := Vector3.ZERO
var _wall_cast_to := Vector3.ZERO
var _wall_hit_point := Vector3.ZERO
var _wall_hit_normal := Vector3.ZERO
var _wall_clamped := Vector3.ZERO
var _wall_hit := false
## Axes actually pointing into a wall this frame, for the F3 readout.
var _wall_active_axes: Array[String] = []
var _wall_debug := false
var _wall_debug_print := ""
var _wall_debug_node: MeshInstance3D
var _wall_debug_mesh: ImmediateMesh
var _station_sign_label: Label
var _station_sign_x := 0.0
var _station_sign_cycle := 0.0


func _ready() -> void:
	_player = student
	_camera_side = signf(sin(deg_to_rad(_camera_yaw())))
	camera.rotation_degrees = Vector3(-CAMERA_PITCH_DEG, _camera_yaw(), 0.0)
	camera.projection = Camera3D.PROJECTION_PERSPECTIVE
	camera.fov = _camera_fov()
	_relieve_flush_surfaces()
	# Before the near half is split off: the cushion tops are read from the whole
	# seat mesh, and the near bench would otherwise lose half its seats.
	_collect_seats()
	_ghost_near_side()
	_make_walls_double_sided()
	_apply_cutaway()
	_fade_ceiling_fixtures()
	_hide_invisible_helpers()
	_remove_roof_hatches()
	_remove_ceiling_boxes()
	_remove_display_panels()
	_build_station_signs()
	_prepare_station()
	_remove_exit_posts()
	_collect_station_seats()
	_setup_camera_walls()
	_build_wall_debug()
	_build_goal()
	_anim_player = train.get_node_or_null("AnimationPlayer")
	_prepare_animations()
	_collect_doors()

	# The sprite faces wherever the camera looks, but walking stays parallel to
	# the aisle: the shot can be swung without twisting the controls.
	_player.attach_view(camera, deg_to_rad(CAMERA_YAW_DEG))
	camera.global_position = _desired_camera_position()
	_update_hud()
	_update_tune_label()

	# Passengers are placed only after the cutaway, station prep and seat scan have
	# run, so their floor/capsule checks see the same collision the player uses.
	generated_crowd.set_seats(_seats, _station_seats)
	generated_crowd.setup(camera, _player, station, train)
	generated_crowd.populate()


func _process(delta: float) -> void:
	_process_camera(delta)
	_tick_station_sign(delta)

	if _goal_ring:
		_goal_ring.rotate_y(delta * 0.8)

	if _won:
		return

	_update_hud()

	if _player.global_position.y < 0.35:
		_player.respawn()

	if absf(_player.global_position.z - GOAL_Z) < GOAL_RADIUS \
			and absf(_player.global_position.x) < 1.0:
		_win()


## Continuous follow, the intro zoom and the hard wall limit. The sphere sweep
## is the last camera operation: smoothing, look-ahead and the intro all feed
## the desired position, and the clamped result is what gets written.
func _process_camera(delta: float) -> void:
	if _intro_left > 0.0:
		_intro_left = maxf(0.0, _intro_left - delta)

	_update_camera_focus(delta)
	var weight := 1.0 - exp(-delta / maxf(follow_smoothing, 0.001))
	var from := camera.global_position
	var target := from.lerp(_desired_camera_position(), weight)
	camera.global_position = _wall_limited_position(from, target, delta)
	if _wall_debug:
		_draw_wall_debug()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed(&"restart"):
		get_tree().reload_current_scene()
	elif event.is_action_pressed(&"interact") and not _won:
		_toggle_doors()
	elif event.is_action_pressed(&"sit") and not _won:
		_toggle_sit()
	elif event.is_action_pressed(&"emote") and not _won:
		_player.toggle_headphones()
	elif event is InputEventKey and event.pressed and not event.echo:
		match (event as InputEventKey).keycode:
			KEY_BRACKETLEFT:
				_step_opacity(_ghost_materials, -0.1)
			KEY_BRACKETRIGHT:
				_step_opacity(_ghost_materials, 0.1)
			KEY_COMMA:
				_step_opacity(_faded_materials, -0.1)
			KEY_PERIOD:
				_step_opacity(_faded_materials, 0.1)
			KEY_F3:
				_toggle_wall_debug()


## Live dial for the two translucent groups. Called only from the [ ] , . keys.
func _step_opacity(materials: Array[StandardMaterial3D], step: float) -> void:
	for material in materials:
		var color := material.albedo_color
		color.a = clampf(color.a + step, 0.0, 0.9)
		material.albedo_color = color
	_update_tune_label()


func _update_tune_label() -> void:
	var near := 0.0
	for material in _ghost_materials:
		if String(material.resource_name) == "%s_Near" % GHOST_READOUT_SURFACE:
			near = material.albedo_color.a
	var ceiling := 0.0
	if not _faded_materials.is_empty():
		ceiling = _faded_materials[0].albedo_color.a
	tune_label.text = "near side %d%%   ceiling %d%%      [  ]   ,  ." % [roundi(near * 100.0), roundi(ceiling * 100.0)]


## Yaw the camera actually stands at: the straight side view.
func _camera_yaw() -> float:
	return CAMERA_YAW_DEG + CAMERA_SWING_DEG


## Vertical field of view for CAMERA_FOCAL_MM, the way a lens is quoted: a
## 35 mm on a 24 mm sensor sees 37,8 degrees top to bottom.
func _camera_fov() -> float:
	return rad_to_deg(2.0 * atan(CAMERA_SENSOR_MM * 0.5 / CAMERA_FOCAL_MM))


## The look-ahead lean follows the walk, and eases back to centre when the
## student stands still: it is a focus offset, never a move of the student.
func _update_camera_focus(delta: float) -> void:
	var horizontal := Vector3(_player.velocity.x, 0.0, _player.velocity.z)
	var aim := Vector3.ZERO
	if horizontal.length() > 0.2:
		aim = horizontal.normalized()
	var rate := 6.0 if aim != Vector3.ZERO else 3.0
	_look_ahead_dir = _look_ahead_dir.lerp(aim, 1.0 - exp(-rate * delta))


func _camera_focus() -> Vector3:
	var focus := _player.global_position + Vector3(0.0, CAMERA_FOCUS_HEIGHT, 0.0)
	focus += _look_ahead_dir * look_ahead
	focus += camera.global_basis.y.normalized() * CAMERA_FRAME_RAISE
	return focus


## Ease in-out for the intro zoom, 0 at the far framing and 1 at the close one.
func _intro_eased() -> float:
	if _intro_left <= 0.0:
		return 1.0
	var t := clampf(1.0 - _intro_left / CAMERA_INTRO_TIME, 0.0, 1.0)
	return t * t * (3.0 - 2.0 * t)


## The intro zoom starts at the old distance and smoothsteps to the closer one.
func _current_camera_distance() -> float:
	return camera_distance * lerpf(CAMERA_INTRO_FACTOR, 1.0, _intro_eased())


func _desired_camera_position() -> Vector3:
	var focus := _camera_focus()
	var pitch := deg_to_rad(CAMERA_PITCH_DEG)
	var yaw := deg_to_rad(_camera_yaw())
	# How far back the camera has to stand, then back off along the side view:
	# the yaw keeps it square to the car, the pitch lifts it up the 45 degree
	# slope. Only the distance changed; the look direction did not.
	var distance := _current_camera_distance()
	var back := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	return focus + back * distance


# --- camera wall stop ----------------------------------------------------

## Physics layer setup, done once in the camera code so the authored model and
## station keep their collision untouched for the player. Only the shell,
## pillars, tunnel portal, exits and end walls are marked; floors, roofs, seats,
## benches, props and the player stay off the CameraWalls layer.
func _setup_camera_walls() -> void:
	for node in train.find_children("*", "StaticBody3D", true, false):
		var body := node as StaticBody3D
		var parent_name := String(body.get_parent().name)
		if parent_name.ends_with("_Walls") or parent_name == "Doors_Left" \
				or parent_name == "Doors_Right":
			body.collision_layer |= CAMERA_WALL_LAYER
	if station == null:
		return
	for wall in ["SideWalls", "EndWalls", "Pillars", "Tunnels", "Exits"]:
		var body := station.get_node_or_null("Collision/%s/StaticBody3D" % wall) as StaticBody3D
		if body != null:
			body.collision_layer |= CAMERA_WALL_LAYER
	_add_pillar_wall_proxies()


## The ring pillars are drawn by the bench prefab, but only their plinth and
## seat boxes are authored for the player. Give each column an invisible box on
## the CameraWalls layer, so the camera sphere cannot cut through the pillar
## itself; the boxes live on layer 20 only and never touch the player's collision
## or the benches.
func _add_pillar_wall_proxies() -> void:
	if station == null:
		return
	for node in station.get_children():
		if not String(node.name).begins_with("PillarBench_"):
			continue
		var anchor := node as Node3D
		if anchor == null:
			continue
		var body := StaticBody3D.new()
		body.name = "CameraWall_%s" % anchor.name
		body.collision_layer = CAMERA_WALL_LAYER
		body.collision_mask = 0
		var shape_node := CollisionShape3D.new()
		var box := BoxShape3D.new()
		box.size = Vector3(0.70, 2.50, 0.70)
		shape_node.shape = box
		body.add_child(shape_node)
		add_child(body)
		body.global_position = Vector3(anchor.global_position.x, 2.35,
				anchor.global_position.z)
		body.set_meta("camera_wall_proxy", true)


## One sphere sweep on the CameraWalls layer. Returns {} when the path is clear;
## otherwise the wall point, the outward normal and the safe fraction. The
## contact normal is read at the first-contact transform, so an edge or a corner
## gives the real push-out direction rather than the ray's travel direction.
func _cast_camera_sphere(from: Vector3, motion: Vector3) -> Dictionary:
	if _player == null or motion.length_squared() < 1e-10:
		return {}
	if _wall_sphere == null:
		_wall_sphere = SphereShape3D.new()
	_wall_sphere.radius = maxf(camera_radius, 0.01)
	var space := get_world_3d().direct_space_state
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = _wall_sphere
	query.transform = Transform3D(Basis.IDENTITY, from)
	query.motion = motion
	query.collision_mask = CAMERA_WALL_LAYER
	query.collide_with_bodies = true
	query.collide_with_areas = false
	query.exclude = [_player.get_rid()]
	var fractions := space.cast_motion(query)
	if fractions.size() < 2 or fractions[0] >= 1.0:
		return {}
	var normal := -motion.normalized()
	var point := from + motion * fractions[1] - normal * camera_radius
	# get_rest_info only reports while the shape overlaps, so ask at the
	# first-contact transform rather than at the safe one.
	var contact := PhysicsShapeQueryParameters3D.new()
	contact.shape = _wall_sphere
	contact.transform = Transform3D(Basis.IDENTITY, from + motion * fractions[1])
	contact.collision_mask = CAMERA_WALL_LAYER
	contact.collide_with_bodies = true
	contact.collide_with_areas = false
	contact.exclude = [_player.get_rid()]
	var rest := space.get_rest_info(contact)
	if not rest.is_empty():
		var contact_point: Vector3 = rest["point"]
		var contact_normal: Vector3 = rest["normal"]
		point = contact_point
		normal = contact_normal
	if normal.dot(from - point) < 0.0:
		normal = -normal
	return {"point": point, "normal": normal, "safe": fractions[0]}


## Hard positional limit, recomputed every frame and applied after the follow
## smoothing, look-ahead and intro. The sphere is swept in 0.25 m steps; a hit
## puts the centre camera_radius + wall_stop_distance from the contact point,
## and the remaining motion is projected onto the wall plane so the boom slides
## instead of sticking. Nothing is remembered between frames: a clear path just
## follows again.
func _wall_limited_position(from: Vector3, target: Vector3, delta: float) -> Vector3:
	_wall_active_axes.clear()
	_wall_hit = false
	_wall_cast_from = from
	_wall_cast_to = target
	_wall_hit_point = Vector3.ZERO
	_wall_hit_normal = Vector3.ZERO
	if _player == null:
		_wall_clamped = target
		return target
	var clearance := camera_radius + wall_stop_distance
	var result := from
	var remaining := target - from
	var steps := 0
	var slides := 0
	while remaining.length_squared() > 1e-10 and steps < 128:
		steps += 1
		var step_length := minf(remaining.length(), CAMERA_WALL_STEP)
		var step := remaining.normalized() * step_length
		var hit := _cast_camera_sphere(result, step)
		if hit.is_empty():
			result += step
			remaining -= step
			continue
		slides += 1
		if slides > CAMERA_WALL_SLIDES:
			break
		var normal: Vector3 = hit["normal"]
		var point: Vector3 = hit["point"]
		result = point + normal * clearance
		_wall_hit = true
		_wall_hit_point = point
		_wall_hit_normal = normal
		_record_wall_side(normal)
		# Slide: remove only the part of the motion that points into the wall;
		# the tangential part is re-cast on the next pass.
		remaining = target - result
		var into := remaining.dot(normal)
		if into < 0.0:
			remaining -= normal * into
	result = _push_out_of_walls(result, delta, clearance)
	_wall_clamped = result
	return result


## The camera's sphere must keep the full clearance from every CameraWalls
## face, not only the faces on this frame's path. A stationary sphere query
## finds the side walls the forward sweep never touches (the boom rides above
## the hall wall's top edge); the correction is eased so a teleported camera is
## pushed out over about CAMERA_WALL_PUSH_TIME instead of snapping.
func _push_out_of_walls(position: Vector3, delta: float, clearance: float) -> Vector3:
	if _player == null:
		return position
	var space := get_world_3d().direct_space_state
	var band := SphereShape3D.new()
	band.radius = clearance
	var query := PhysicsShapeQueryParameters3D.new()
	query.shape = band
	query.collision_mask = CAMERA_WALL_LAYER
	query.collide_with_bodies = true
	query.collide_with_areas = false
	# A corner can put two faces inside the band; collect both and push along
	# their combined normal. Excluding each body found lets the next query see
	# the other face instead of returning the same one again.
	var excluded: Array[RID] = [_player.get_rid()]
	var push_sum := Vector3.ZERO
	var max_push := 0.0
	for i in 3:
		query.transform = Transform3D(Basis.IDENTITY, position)
		query.exclude = excluded
		if space.intersect_shape(query, 1).is_empty():
			break
		var rest := space.get_rest_info(query)
		if rest.is_empty():
			break
		var rid: RID = rest["rid"]
		excluded.append(rid)
		var point: Vector3 = rest["point"]
		var normal: Vector3 = rest["normal"]
		if normal.dot(position - point) < 0.0:
			normal = -normal
		var push := maxf(0.0, clearance - position.distance_to(point))
		if push <= 0.0001:
			continue
		push_sum += normal * push
		max_push = maxf(max_push, push)
		_record_wall_side(normal)
	if max_push <= 0.0001 or push_sum.length_squared() < 1e-10:
		return position
	var direction := push_sum.normalized()
	# A shallow deficit is the follow's own per-frame creep and is corrected in
	# the same frame. A deep overlap (a teleport, a respawn) eases out at up to
	# one full band per CAMERA_WALL_PUSH_TIME, about 0.15 s.
	var max_step := clearance * delta / maxf(CAMERA_WALL_PUSH_TIME, 0.001)
	var amount := minf(max_push, max_step) if max_push > camera_radius else max_push
	return position + direction * amount


func _record_wall_side(normal: Vector3) -> void:
	var side := "left" if normal.x > 0.0 else "right"
	if absf(normal.z) > absf(normal.x):
		side = "front" if normal.z > 0.0 else "back"
	if not _wall_active_axes.has(side):
		_wall_active_axes.append(side)


func _build_wall_debug() -> void:
	_wall_debug_mesh = ImmediateMesh.new()
	_wall_debug_node = MeshInstance3D.new()
	_wall_debug_node.name = "CameraWallDebug"
	_wall_debug_node.mesh = _wall_debug_mesh
	_wall_debug_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var material := StandardMaterial3D.new()
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	material.vertex_color_use_as_albedo = true
	material.no_depth_test = true
	material.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	_wall_debug_node.material_override = material
	_wall_debug_node.visible = false
	add_child(_wall_debug_node)


## F3: the sphere sweep, the contact point, the hard clamp and the clamped
## position, plus a line on stdout whenever the touched sides change. Off by
## default and cosmetic only.
func _toggle_wall_debug() -> void:
	_wall_debug = not _wall_debug
	_wall_debug_print = ""
	if _wall_debug_node != null:
		_wall_debug_node.visible = false
		_wall_debug_mesh.clear_surfaces()
	print("camera wall debug: ", "on" if _wall_debug else "off")


func _draw_wall_debug() -> void:
	if _wall_debug_node == null:
		return
	_wall_debug_node.visible = true
	_wall_debug_mesh.clear_surfaces()
	_wall_debug_mesh.surface_begin(Mesh.PRIMITIVE_LINES)
	# The sweep from the current to the desired position.
	_add_debug_line(_wall_cast_from, _wall_cast_to, Color(0.25, 1.0, 0.7))
	# The camera sphere and the stop band at the position actually written.
	_add_debug_circle(_wall_clamped, Vector3.RIGHT, Vector3.UP, camera_radius,
			Color(0.9, 0.9, 0.9))
	_add_debug_circle(_wall_clamped, Vector3.RIGHT, Vector3.BACK, camera_radius,
			Color(0.9, 0.9, 0.9))
	_add_debug_circle(_wall_clamped, Vector3.UP, Vector3.BACK, camera_radius,
			Color(0.9, 0.9, 0.9))
	_add_debug_circle(_wall_clamped, Vector3.RIGHT, Vector3.BACK,
			camera_radius + wall_stop_distance, Color(1.0, 0.82, 0.3))
	if _wall_hit:
		var clamp_point := _wall_hit_point \
				+ _wall_hit_normal * (camera_radius + wall_stop_distance)
		_add_debug_cross(_wall_hit_point, 0.18, Color(1.0, 0.25, 0.2))
		_add_debug_line(_wall_hit_point, clamp_point, Color(1.0, 1.0, 0.3))
		_add_debug_cross(clamp_point, 0.10, Color(0.4, 1.0, 0.4))
		_add_debug_cross(_wall_clamped, 0.12, Color(0.35, 0.6, 1.0))
	_wall_debug_mesh.surface_end()

	var state := "camera wall: %s" % ("/".join(_wall_active_axes)
			if not _wall_active_axes.is_empty() else "none")
	if state != _wall_debug_print:
		_wall_debug_print = state
		print(state)


func _add_debug_line(a: Vector3, b: Vector3, color: Color) -> void:
	_wall_debug_mesh.surface_set_color(color)
	_wall_debug_mesh.surface_add_vertex(a)
	_wall_debug_mesh.surface_set_color(color)
	_wall_debug_mesh.surface_add_vertex(b)


func _add_debug_cross(center: Vector3, size: float, color: Color) -> void:
	_add_debug_line(center - Vector3.RIGHT * size, center + Vector3.RIGHT * size, color)
	_add_debug_line(center - Vector3.UP * size, center + Vector3.UP * size, color)
	_add_debug_line(center - Vector3.BACK * size, center + Vector3.BACK * size, color)


func _add_debug_circle(center: Vector3, axis_a: Vector3, axis_b: Vector3,
		radius: float, color: Color) -> void:
	var segments := 24
	for i in segments:
		var a := TAU * float(i) / float(segments)
		var b := TAU * float(i + 1) / float(segments)
		_add_debug_line(
				center + (axis_a * cos(a) + axis_b * sin(a)) * radius,
				center + (axis_a * cos(b) + axis_b * sin(b)) * radius, color)


func _win() -> void:
	_won = true
	_player.play_victory()
	banner_label.text = "YOU MADE IT TO THE LAST CAR\n\nR  —  ride again"
	banner_label.visible = true
	prompt_label.visible = false
	hint_label.visible = false
	objective_label.text = "MADE IT"


# --- cutaway -------------------------------------------------------------

## Overhead parts hide the student from the side too: roof, ceiling, window
## glass and the gangway roofs are swapped for a transparent override, so the
## model, the meshes and every collision stay exactly as authored.
## The model lays its detail work exactly flush with the panel behind it: window
## frames, door trim, the steel panels on the inner skin and the bellows all sit
## in the same plane as the shell. Two coincident faces with the same facing fight
## over the depth buffer, and the pattern dances across the surface whenever the
## camera slides - the rumble made it obvious. Each detail surface is pushed out
## along its own normals by a bit over a millimetre: 0.2 of a pixel at this
## camera scale, and far more than the depth buffer needs to keep one winner.
## The floor covering comes first on purpose: the sprite's feet are pinned just
## below the floor line, so the aisle is the one surface that may only move by a
## fraction of a millimetre.
const FLUSH_SURFACES: Array[String] = [
	"Floor_Lino", "Black_Trim", "Steel_Dark", "Chrome", "Gangway_Rubber",
]
## Each material of the list steps a little further out, and every node adds a
## spread of its own, so parts that all sit on the floor line stop sharing it.
const SURFACE_RELIEF := 0.001


func _relieve_flush_surfaces() -> void:
	var meshes := _find_meshes(train)
	for rank in meshes.size():
		var mesh_node := meshes[rank]
		# The grab rails are the fixed reference the trim is measured against:
		# moving both of them would leave the two chromes in the same plane again.
		if String(mesh_node.name).ends_with("_Handrails"):
			continue
		var mesh: Mesh = mesh_node.mesh
		if not (mesh is ArrayMesh):
			continue
		var relieved := 0
		var rebuilt := ArrayMesh.new()
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			var arrays := mesh.surface_get_arrays(surface)
			if material != null and FLUSH_SURFACES.has(String(material.resource_name)):
				var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
				var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL]
				if normals.size() == vertices.size():
					var relief := SURFACE_RELIEF * (1.0 + float(FLUSH_SURFACES.find(String(material.resource_name))))
					# Fixed spread rather than a ladder: two parts of different
					# materials must not land on the same offset by accident.
					relief += 0.00004 * float(absi(String(mesh_node.name).hash() + surface * 7919) % 23)
					for index in vertices.size():
						vertices[index] += normals[index] * relief
					arrays[Mesh.ARRAY_VERTEX] = vertices
					relieved += 1
			rebuilt.add_surface_from_arrays(mesh.surface_get_primitive_type(surface), arrays)
			rebuilt.surface_set_material(rebuilt.get_surface_count() - 1, material)
		if relieved > 0:
			mesh_node.mesh = rebuilt
			mesh_node.set_meta(&"flush_relief", relieved)


func _apply_cutaway() -> void:
	var invisible := StandardMaterial3D.new()
	invisible.resource_name = "Cutaway_Hidden"
	invisible.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	invisible.albedo_color = Color(0.0, 0.0, 0.0, 0.0)
	invisible.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	invisible.cull_mode = BaseMaterial3D.CULL_DISABLED
	# The near-side glass now sits between the camera and the student; a hidden
	# surface must not punch a hole in the depth buffer where it used to be.
	invisible.depth_draw_mode = BaseMaterial3D.DEPTH_DRAW_DISABLED

	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		if not (mesh is ArrayMesh):
			continue
		var hidden_count := 0
		var is_body := String(mesh_node.name).ends_with("_Body")
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material == null:
				continue
			var surface_name := String(material.resource_name)
			if HIDDEN_SURFACES.has(surface_name) or (is_body and BODY_HIDDEN_SURFACES.has(surface_name)):
				mesh_node.set_surface_override_material(surface, invisible)
				hidden_count += 1
		if hidden_count > 0:
			# The hidden shell no longer casts shadows, otherwise the car would
			# be a dark box under the platform light.
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		if String(mesh_node.name).ends_with("_Roof"):
			mesh_node.visible = false


func _find_meshes(node: Node) -> Array[MeshInstance3D]:
	var meshes: Array[MeshInstance3D] = []
	if node is MeshInstance3D and node.mesh:
		meshes.append(node)
	for child in node.get_children():
		meshes.append_array(_find_meshes(child))
	return meshes


## The car is modelled as a closed shell, and a 45 degree camera sits outside
## it: the near wall covers the student and the near bench covers the student's
## legs. Both halves live in one mesh per car, so each shell surface is split
## here at load time: the far half stays on the node with its authored material,
## the near half moves into a translucent child mesh. The imported .glb is never
## touched, and the floor, the trim and the far side keep their exact materials.
func _ghost_near_side() -> void:
	if is_zero_approx(_camera_side):
		return

	var ghost_materials := {}
	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		var has_shell := false
		for surface in mesh.get_surface_count():
			var source := mesh.surface_get_material(surface)
			if source and CUT_SURFACES.has(String(source.resource_name)):
				has_shell = true
				break
		if not has_shell:
			continue

		var to_world := mesh_node.global_transform
		var far_mesh := ArrayMesh.new()
		var near_mesh := ArrayMesh.new()

		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			var arrays := mesh.surface_get_arrays(surface)
			if material != null and CUT_SURFACES.has(String(material.resource_name)):
				var split := _split_near_triangles(arrays, to_world)
				var near_arrays: Array = split["near"]
				var far_arrays: Array = split["far"]
				var near_index: PackedInt32Array = near_arrays[Mesh.ARRAY_INDEX]
				var far_index: PackedInt32Array = far_arrays[Mesh.ARRAY_INDEX]
				if not near_index.is_empty():
					if not ghost_materials.has(material):
						ghost_materials[material] = _ghost_material(material)
					near_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, near_arrays)
					near_mesh.surface_set_material(near_mesh.get_surface_count() - 1, ghost_materials[material])
				if far_index.is_empty():
					continue
				arrays = far_arrays
			far_mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
			far_mesh.surface_set_material(far_mesh.get_surface_count() - 1, material)

		# The far half no longer matches the authored shell, and a half wall
		# casting a full shadow would black out the aisle.
		mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		mesh_node.mesh = far_mesh

		if near_mesh.get_surface_count() > 0:
			var ghost := MeshInstance3D.new()
			ghost.name = "NearShell"
			ghost.mesh = near_mesh
			ghost.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			mesh_node.add_child(ghost)


## Splits one surface's triangles by the camera side. Both halves reuse the
## original vertex arrays and only swap the index buffer, so nothing is copied
## per vertex and the far half renders exactly as authored.
func _split_near_triangles(arrays: Array, to_world: Transform3D) -> Dictionary:
	var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null \
			else PackedInt32Array()
	var near := PackedInt32Array()
	var far := PackedInt32Array()

	if indices.is_empty():
		# Unindexed surfaces are plain triangle soup.
		for vertex in range(0, vertices.size() - 2, 3):
			if _is_far_triangle(vertices[vertex], vertices[vertex + 1], vertices[vertex + 2], to_world):
				far.append_array([vertex, vertex + 1, vertex + 2])
			else:
				near.append_array([vertex, vertex + 1, vertex + 2])
	else:
		for corner in range(0, indices.size() - 2, 3):
			var a := indices[corner]
			var b := indices[corner + 1]
			var c := indices[corner + 2]
			if _is_far_triangle(vertices[a], vertices[b], vertices[c], to_world):
				far.append_array([a, b, c])
			else:
				near.append_array([a, b, c])

	var near_arrays := arrays.duplicate()
	near_arrays[Mesh.ARRAY_INDEX] = near
	arrays[Mesh.ARRAY_INDEX] = far
	return {"near": near_arrays, "far": arrays}


## A translucent copy of an authored material, lifted towards a pale blue so a
## dark body reads as glass instead of a smear. Transparent surfaces do not
## write depth in Godot, so a ghost never hides the student standing behind it.
func _ghost_material(source: Material) -> StandardMaterial3D:
	var tint := Color(0.55, 0.62, 0.72)
	var metallic := 0.0
	var roughness := 0.8
	if source is BaseMaterial3D:
		var base := source as BaseMaterial3D
		tint = base.albedo_color
		metallic = base.metallic
		roughness = base.roughness
	tint = tint.lerp(Color(0.62, 0.7, 0.82), 0.45)

	var surface_name := String(source.resource_name)
	var alpha: float = GHOST_ALPHA.get(surface_name, GHOST_ALPHA_FALLBACK)

	var ghost := StandardMaterial3D.new()
	ghost.resource_name = "%s_Near" % surface_name
	ghost.albedo_color = Color(tint.r, tint.g, tint.b, alpha)
	ghost.metallic = metallic
	ghost.roughness = roughness
	ghost.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	ghost.cull_mode = BaseMaterial3D.CULL_DISABLED if CAR_WALL_SURFACES.has(surface_name) \
			else BaseMaterial3D.CULL_BACK
	# All the ghosts sit at almost the same distance from the camera, so their
	# depth order flips constantly while the student moves - which reads as the
	# whole car shimmering. A fixed order per material stops that, and two pieces
	# of the same material blend the same either way.
	ghost.render_priority = maxi(0, CUT_SURFACES.find(surface_name))
	_ghost_materials.append(ghost)
	return ghost


## The wall quad was authored with one face per skin; from some camera angles a
## single triangle disappeared along the diagonal. The authored wall surfaces
## are opaque, so render both windings for the wall/trim skins. Glass keeps its
## own transparent material and is not touched.
func _make_walls_double_sided() -> void:
	for mesh_node in _find_meshes(train):
		if String(mesh_node.name) == "NearShell":
			continue
		var mesh: Mesh = mesh_node.mesh
		for surface in mesh.get_surface_count():
			var source := mesh.surface_get_material(surface) as BaseMaterial3D
			if source == null or not CAR_WALL_SURFACES.has(String(source.resource_name)):
				continue
			var wall := source.duplicate() as BaseMaterial3D
			wall.cull_mode = BaseMaterial3D.CULL_DISABLED
			wall.transparency = BaseMaterial3D.TRANSPARENCY_DISABLED
			mesh_node.set_surface_override_material(surface, wall)


func _is_far_triangle(a: Vector3, b: Vector3, c: Vector3, to_world: Transform3D) -> bool:
	var centre := (a + b + c) / 3.0
	return (to_world * centre).x * _camera_side <= CUT_X


## The model ships collision preview meshes ("*_Seats-col") that are fully
## transparent but still cast a real shadow over the benches. Their collisions
## live on separate StaticBody3D nodes, so the meshes themselves can go.
func _hide_invisible_helpers() -> void:
	for mesh_node in _find_meshes(train):
		var mesh: Mesh = mesh_node.mesh
		if mesh.get_surface_count() == 0:
			continue
		var draws_something := false
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material is BaseMaterial3D and (material as BaseMaterial3D).albedo_color.a < 0.02:
				continue
			draws_something = true
		if not draws_something:
			mesh_node.visible = false


## The roof hatch is a dark box above the aisle that reads as a loose crate once
## the ceiling is cut away. Drop its triangles from each car body; the roof,
## ducts, AC blocks and all lights are untouched.
func _remove_roof_hatches() -> void:
	var boxes: Array[AABB] = [AABB(Vector3(-0.37, 3.60, -0.48),
			Vector3(0.74, 0.07, 0.96))]
	for node in _find_meshes(train):
		if String(node.name).ends_with("_Body"):
			_strip_mesh_boxes(node, boxes)


## Drop every triangle whose centre falls inside one of [param boxes].
## The dark ceiling diffusers between the LED lines hang over the aisle and
## read as hatch covers. Drop the plates and slats; they are trim, not lights.
func _remove_ceiling_boxes() -> void:
	var boxes: Array[AABB] = []
	for z in [-7.0, -3.5, 0.0, 3.5, 7.0]:
		boxes.append(AABB(Vector3(-0.36, 3.35, z - 0.16),
				Vector3(0.72, 0.08, 0.32)))
	for node in _find_meshes(train):
		if String(node.name).ends_with("_Interior"):
			_strip_mesh_boxes(node, boxes)


## The door displays keep their black housing in the trim mesh even after the
## green digits are faded, and the housing reads as a box above the doorway.
func _remove_display_panels() -> void:
	var boxes: Array[AABB] = []
	for side in [-1.0, 1.0]:
		for z in [-7.35, -2.45, 2.45, 7.35]:
			boxes.append(AABB(Vector3(side * 1.25 - 0.035, 3.12, z - 0.36),
					Vector3(0.07, 0.26, 0.72)))
	for node in _find_meshes(train):
		if String(node.name).ends_with("_Trim"):
			_strip_mesh_boxes(node, boxes)


## The sign sits on the inside of each platform-side (left) door header, facing
## the camera. A low-resolution viewport gives the letters their LED pixel grid;
## the shader turns that texture into glowing green dots.
func _build_station_signs() -> void:
	var metro := train.get_node_or_null("MetroTrain_4Cars")
	if metro == null:
		return

	var viewport := SubViewport.new()
	viewport.name = "StationSignViewport"
	viewport.size = STATION_SIGN_PIXELS
	viewport.disable_3d = true
	viewport.transparent_bg = false
	viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	viewport.gui_disable_input = true
	viewport.msaa_2d = Viewport.MSAA_DISABLED
	viewport.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	add_child(viewport)

	var black := ColorRect.new()
	black.color = Color(0.0, 0.0, 0.0, 1.0)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	viewport.add_child(black)
	black.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)

	var font := SystemFont.new()
	font.font_names = PackedStringArray(["DejaVu Sans Mono", "Liberation Mono", "Noto Sans Mono"])
	font.font_weight = 700
	var label := Label.new()
	label.name = "Text"
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.autowrap_mode = TextServer.AUTOWRAP_OFF
	label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	label.add_theme_font_override("font", font)
	label.add_theme_font_size_override("font_size", STATION_SIGN_FONT_SIZE)
	label.add_theme_color_override("font_color", Color(0.22, 1.0, 0.36))
	var once := STATION_SIGN_TEXT + STATION_SIGN_GAP
	label.text = once + once
	var cycle := font.get_string_size(once, HORIZONTAL_ALIGNMENT_LEFT, -1,
			STATION_SIGN_FONT_SIZE).x
	if cycle <= 0.0:
		cycle = float(STATION_SIGN_PIXELS.x)
	_station_sign_cycle = cycle
	_station_sign_x = 0.0
	label.position = Vector2.ZERO
	label.size = Vector2(cycle * 2.0 + 20.0, float(STATION_SIGN_PIXELS.y))
	viewport.add_child(label)
	_station_sign_label = label

	var material := ShaderMaterial.new()
	material.shader = load("res://led_sign.gdshader")
	material.set_shader_parameter("led_texture", viewport.get_texture())
	material.set_shader_parameter("led_grid", Vector2(96.0, 26.0))
	material.set_shader_parameter("led_color", Color(0.22, 1.0, 0.36))
	material.set_shader_parameter("led_gain", 2.4)

	var quad := QuadMesh.new()
	quad.size = STATION_SIGN_SIZE
	quad.material = material

	var frame_material := StandardMaterial3D.new()
	frame_material.albedo_color = Color(0.012, 0.016, 0.014)
	frame_material.roughness = 0.7
	var frame_box := BoxMesh.new()
	frame_box.size = Vector3(0.035, 0.30, 1.02)
	frame_box.material = frame_material

	for car in metro.get_children():
		if not String(car.name).begins_with("Car_"):
			continue
		var car_node := car as Node3D
		if car_node == null:
			continue
		for z in [-7.35, -2.45, 2.45, 7.35]:
			var frame := MeshInstance3D.new()
			frame.name = "StationSignFrame"
			frame.mesh = frame_box
			frame.position = Vector3(-1.245, 3.235, z)
			frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			car_node.add_child(frame)

			var sign := MeshInstance3D.new()
			sign.name = "StationSign"
			sign.mesh = quad
			sign.position = Vector3(-1.226, 3.235, z)
			sign.rotation_degrees = Vector3(0.0, 90.0, 0.0)
			sign.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			car_node.add_child(sign)


func _tick_station_sign(delta: float) -> void:
	if _station_sign_label == null or _station_sign_cycle <= 0.0:
		return
	_station_sign_x -= STATION_SIGN_SPEED * delta
	while _station_sign_x <= -_station_sign_cycle:
		_station_sign_x += _station_sign_cycle
	_station_sign_label.position.x = _station_sign_x


func _strip_mesh_boxes(node: MeshInstance3D, boxes: Array[AABB]) -> void:
	var mesh := node.mesh
	if mesh == null:
		return
	var stripped := ArrayMesh.new()
	var removed := 0
	for surface in mesh.get_surface_count():
		var arrays := mesh.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] \
				if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var kept := PackedInt32Array()
		var corners := indices.size() if not indices.is_empty() else vertices.size()
		for corner in range(0, corners - 2, 3):
			var ia := indices[corner] if not indices.is_empty() else corner
			var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
			var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
			var centre := (vertices[ia] + vertices[ib] + vertices[ic]) / 3.0
			if boxes.any(func(box: AABB) -> bool: return box.has_point(centre)):
				removed += 1
				continue
			kept.append_array([ia, ib, ic])
		if kept.is_empty():
			continue
		arrays[Mesh.ARRAY_INDEX] = kept
		stripped.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		stripped.surface_set_material(stripped.get_surface_count() - 1,
				mesh.surface_get_material(surface))
	if removed > 0:
		node.mesh = stripped


## The two long ceiling stripes - the display/hatch bar and the LED lamp - cross
## the top of the shot, so they are switched off entirely (alpha 0, still there
## for the , . keys). What is left above the windows is the car itself.
func _fade_ceiling_fixtures() -> void:
	var faded := {}
	for pattern in ["*_Displays", "*_Lighting"]:
		for node in train.find_children(pattern, "", true, false):
			if not node is MeshInstance3D:
				continue
			var mesh_node := node as MeshInstance3D
			var mesh: Mesh = mesh_node.mesh
			mesh_node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			for surface in mesh.get_surface_count():
				var material := mesh.surface_get_material(surface)
				if material == null:
					continue
				if not faded.has(material):
					faded[material] = _faded_material(material)
				mesh_node.set_surface_override_material(surface, faded[material])


## A 20 percent copy of a lamp or hatch surface. Unshaded, so a thin strip reads
## as evenly dim instead of picking up weird highlights, and never writing depth,
## so it cannot punch a hole in the student standing under it.
func _faded_material(source: Material) -> StandardMaterial3D:
	var tint := Color(0.8, 0.85, 0.9)
	if source is BaseMaterial3D:
		tint = (source as BaseMaterial3D).albedo_color

	var faded := StandardMaterial3D.new()
	faded.resource_name = "%s_Faded" % source.resource_name
	faded.albedo_color = Color(tint.r, tint.g, tint.b, FIXTURE_ALPHA)
	faded.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	faded.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	faded.cull_mode = BaseMaterial3D.CULL_DISABLED
	# Draw after the ghost shell, so the two translucent groups never swap order.
	faded.render_priority = 40
	_faded_materials.append(faded)
	return faded


# --- station -------------------------------------------------------------

## The station the train stands at. From this side view the far platform is the
## backdrop behind the opened car; the near one is only a narrow boarding strip,
## because anything wider there would fill the foreground of the shot.
func _build_station() -> void:
	var concrete := _plain_material(Color(0.115, 0.125, 0.145), 0.9)
	var wall := _plain_material(Color(0.07, 0.075, 0.09), 0.95)
	var safety := _plain_material(Color(0.85, 0.7, 0.12), 0.55)
	var ground := _plain_material(Color(0.055, 0.06, 0.07), 0.98)
	var length := 100.0

	# A floor under everything: the frame reaches past the platform, and without
	# this the bottom edge of the shot is empty background.
	_station_box(Vector3(30.0, 0.4, length), Vector3(0.0, -0.2, 0.0), ground)

	# Far side: full platform plus the station wall that closes the backdrop.
	_station_box(Vector3(4.0, 0.4, length), Vector3(-3.4, 0.9, 0.0), concrete)
	_station_box(Vector3(0.16, 0.02, length), Vector3(-1.46, 1.11, 0.0), safety)
	_station_box(Vector3(0.4, 4.6, length), Vector3(-5.6, 3.4, 0.0), wall)

	# Near side: the platform the camera looks across. It is kept just below the
	# car floor so it can never cover the aisle, but wide enough to fill the frame.
	_station_box(Vector3(4.6, 0.4, length), Vector3(3.66, 0.82, 0.0), concrete)
	_station_box(Vector3(0.16, 0.02, length), Vector3(1.46, 1.03, 0.0), safety)


func _station_box(size: Vector3, position: Vector3, material: Material) -> void:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = material

	var body := StaticBody3D.new()
	body.position = position
	body.add_child(_mesh_instance(mesh))

	var shape := CollisionShape3D.new()
	var box := BoxShape3D.new()
	box.size = size
	shape.shape = box
	body.add_child(shape)

	add_child(body)


func _mesh_instance(mesh: Mesh) -> MeshInstance3D:
	var instance := MeshInstance3D.new()
	instance.mesh = mesh
	return instance


func _plain_material(color: Color, roughness: float) -> StandardMaterial3D:
	var material := StandardMaterial3D.new()
	material.albedo_color = color
	material.roughness = roughness
	return material


# --- station around the carriage ----------------------------------------

## The station asset sits beside the train, shifted so the train is on its
## right-hand track. Only the near half of the roof, walls and light fixtures
## is removed: the floor, platform, columns, props and all of the far half stay.
## That keeps the camera (and the game) exactly as it was inside the carriage,
## while the real hall is visible around it.
func _prepare_station() -> void:
	if station == null:
		push_warning("Station node missing; running without the station")
		return

	for node_name in ["Vault", "Ribs", "Walls"]:
		var node := station.get_node_or_null(node_name)
		if node is MeshInstance3D:
			_cut_station_mesh(node as MeshInstance3D)
		elif node != null:
			for child in node.find_children("*", "MeshInstance3D", true, false):
				_cut_station_mesh(child as MeshInstance3D)

	var lights := station.get_node_or_null("Lights")
	if lights != null:
		for child in lights.find_children("*", "MeshInstance3D", true, false):
			_cut_station_mesh(child as MeshInstance3D)

	# Wall lamps and grab bars hang from the removed near wall/ceiling. Cut those
	# two groups, but keep the platform furniture (benches, bins, signs).
	var props := station.get_node_or_null("Props")
	if props != null:
		for group_name in ["WallLamps", "CeilingGrabBars"]:
			var group := props.get_node_or_null(group_name)
			if group == null:
				continue
			for child in group.find_children("*", "MeshInstance3D", true, false):
				_cut_station_mesh(child as MeshInstance3D)

	# The collision proxies are invisible but would still throw shadows.
	var collision := station.get_node_or_null("Collision")
	if collision != null:
		for child in collision.find_children("*", "MeshInstance3D", true, false):
			var collision_mesh := child as MeshInstance3D
			if collision_mesh == null:
				continue
			collision_mesh.visible = false
			collision_mesh.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF

	_open_station_edge_guard()


## The station asset ships a 1.3 m invisible guard along both platform edges.
## The near one runs straight through the train doorway: with it in place the
## student bumps into an invisible wall even with the doors open. Remove only
## the near half (local x > 0); the far guard stays so the player cannot walk off
## the opposite platform edge into the other pit.
func _open_station_edge_guard() -> void:
	var guard_root := station.get_node_or_null("Collision/EdgeGuard")
	if guard_root == null:
		push_warning("Station edge guard not found; checking without it")
		return
	for body in guard_root.find_children("*", "StaticBody3D", true, false):
		for child in body.find_children("*", "CollisionShape3D", true, false):
			var shape_node := child as CollisionShape3D
			var guard_shape := shape_node.shape as ConcavePolygonShape3D
			if guard_shape == null:
				continue
			var faces := guard_shape.get_faces()
			var kept := PackedVector3Array()
			for i in range(0, faces.size() - 2, 3):
				var a := faces[i]
				var b := faces[i + 1]
				var c := faces[i + 2]
				if (a.x + b.x + c.x) / 3.0 <= 0.0:
					kept.append(a)
					kept.append(b)
					kept.append(c)
			var cut_guard := ConcavePolygonShape3D.new()
			cut_guard.set_faces(kept)
			shape_node.shape = cut_guard

## Drops every triangle whose world centroid is on the camera side of the cut.
## The remaining half keeps its authored materials and UVs.
func _cut_station_mesh(mesh_node: MeshInstance3D) -> void:
	if mesh_node.mesh == null or not (mesh_node.mesh is ArrayMesh):
		return
	var to_world := mesh_node.global_transform
	var rebuilt := ArrayMesh.new()
	var removed := 0

	for surface in mesh_node.mesh.get_surface_count():
		var material := mesh_node.mesh.surface_get_material(surface)
		var arrays := mesh_node.mesh.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] \
				if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var indexed := not indices.is_empty()
		var corner_count := indices.size() if indexed else vertices.size()
		var kept := PackedInt32Array()

		for corner in range(0, corner_count - 2, 3):
			var ia := indices[corner] if indexed else corner
			var ib := indices[corner + 1] if indexed else corner + 1
			var ic := indices[corner + 2] if indexed else corner + 2
			var centre := (to_world * vertices[ia] + to_world * vertices[ib]
					+ to_world * vertices[ic]) / 3.0
			if centre.x <= STATION_CUT_X or absf(centre.z) >= STATION_END_KEEP_Z:
				kept.append(ia)
				kept.append(ib)
				kept.append(ic)
			else:
				removed += 1

		if kept.is_empty():
			continue
		arrays[Mesh.ARRAY_INDEX] = kept
		rebuilt.add_surface_from_arrays(
				mesh_node.mesh.surface_get_primitive_type(surface), arrays)
		rebuilt.surface_set_material(rebuilt.get_surface_count() - 1, material)

	mesh_node.set_meta("station_cut_removed", removed)
	if rebuilt.get_surface_count() == 0:
		mesh_node.visible = false
	else:
		mesh_node.mesh = rebuilt


# --- goal ----------------------------------------------------------------

func _build_goal() -> void:
	var ring := MeshInstance3D.new()
	var torus := TorusMesh.new()
	torus.inner_radius = 0.5
	torus.outer_radius = 0.78
	torus.rings = 32
	torus.ring_segments = 16
	ring.mesh = torus

	var material := StandardMaterial3D.new()
	material.albedo_color = Color(0.2, 0.95, 1.0)
	material.emission_enabled = true
	material.emission = Color(0.2, 0.95, 1.0)
	material.emission_energy_multiplier = 2.5
	material.roughness = 0.35
	ring.material_override = material
	ring.position = Vector3(0.0, 1.14, GOAL_Z)
	ring.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(ring)
	_goal_ring = ring

	var label := Label3D.new()
	label.text = "EXIT"
	label.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	label.font_size = 96
	label.outline_size = 18
	label.pixel_size = 0.006
	label.modulate = Color(0.55, 0.98, 1.0)
	label.position = Vector3(0.0, 2.4, GOAL_Z)
	add_child(label)


# --- doors ---------------------------------------------------------------

func _collect_doors() -> void:
	for instance in _find_meshes(train):
		var node_name := String(instance.name)
		if node_name.contains("DoorLeft_") or node_name.contains("DoorRight_"):
			_doors.append(instance)


## E opens/closes only the station-side (left) doors. At this station the train
## is berthed with its left wall to the platform; the camera-side right doors
## stay closed. The left clip is already stripped to the left tracks, so playing
## it cannot move the right leaves or their collision panel.
func _toggle_doors() -> void:
	var side := "left"
	var door := _nearest_door(side)
	if door == null or _door_reach(door) > DOOR_REACH:
		return
	if _anim_player == null:
		return

	var opening: bool = not _door_open[side]
	_door_open[side] = opening
	var clip: String = DOOR_CLIPS[side]
	_anim_player.speed_scale = 1.0
	if opening:
		_anim_player.play(clip)
	else:
		_anim_player.play(clip, -1.0, -1.0, true)


# --- seats ----------------------------------------------------------------

## Finds every bench cushion in the train. Only the cushion top matters: the
## upward faces of the blue surface at seat height are grouped into cushions by
## their proximity, and each one gets an aisle spot to sit on and one to stand
## up into, both against the wall it belongs to.
func _collect_seats() -> void:
	_seats.clear()
	var cushions: Array[Dictionary] = []

	for mesh_node in _find_meshes(train):
		if not String(mesh_node.name).ends_with("_Seats"):
			continue
		var to_world := mesh_node.global_transform
		var mesh: Mesh = mesh_node.mesh
		for surface in mesh.get_surface_count():
			var material := mesh.surface_get_material(surface)
			if material == null or String(material.resource_name) != "Seat_Blue":
				continue
			var arrays := mesh.surface_get_arrays(surface)
			var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
			var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null \
					else PackedInt32Array()
			var corner_count := indices.size() if not indices.is_empty() else vertices.size()
			for corner in range(0, corner_count - 2, 3):
				var ia := indices[corner] if not indices.is_empty() else corner
				var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
				var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
				var a := to_world * vertices[ia]
				var b := to_world * vertices[ib]
				var c := to_world * vertices[ic]
				var normal := (b - a).cross(c - a)
				if normal.length_squared() < 0.000001:
					continue
				if normal.normalized().y < 0.85:
					continue
				var centre := (a + b + c) / 3.0
				if centre.y < SEAT_TOP_MIN or centre.y > SEAT_TOP_MAX:
					continue
				_merge_cushion(cushions, centre)

	for cushion in cushions:
		var centre: Vector3 = cushion["sum"] / float(cushion["count"])
		var side := signf(centre.x)
		if is_zero_approx(side):
			continue
		# A bench against the camera-side wall puts the passenger's back to the
		# shot; the far bench faces it. The seated row depends on that.
		_seats.append({
			"sit": Vector3(side * SEAT_SIT_OFFSET, CAR_FLOOR_Y, centre.z),
			"stand": Vector3(side * SEAT_STAND_OFFSET, CAR_FLOOR_Y, centre.z),
			"back": side * _camera_side > 0.0,
		})


## One cushion is a quad split into two triangles, so a triangle joins an
## existing cushion when it lands within a few centimetres of it.
func _merge_cushion(cushions: Array[Dictionary], point: Vector3) -> void:
	for cushion in cushions:
		var sum: Vector3 = cushion["sum"]
		var count: int = cushion["count"]
		var centre := sum / float(count)
		if absf(centre.z - point.z) < SEAT_MERGE and absf(centre.x - point.x) < SEAT_MERGE:
			cushion["sum"] = sum + point
			cushion["count"] = count + 1
			return
	cushions.append({"sum": point, "count": 1})


## The exit has four free-standing balustrade posts and a top rail that read as
## loose pipes beside the train. Drop only their triangles from the exit mesh at
## load time: the arch, stairs, walls and everything else stay untouched, and
## there is no collision on these posts to change.
func _remove_exit_posts() -> void:
	if station == null:
		return
	var node := station.get_node_or_null("ExitZone") as MeshInstance3D
	if node == null or node.mesh == null:
		return
	var boxes: Array[AABB] = []
	for x in [-1.52, -0.18, 0.18, 1.52]:
		boxes.append(AABB(Vector3(x - 0.06, 0.04, 40.22 - 0.07),
				Vector3(0.12, 1.02, 0.14)))
	# The horizontal cap that tied the four posts together.
	boxes.append(AABB(Vector3(-1.61, 1.01, 40.22 - 0.07),
			Vector3(3.22, 0.10, 0.14)))

	var source := node.mesh
	var stripped := ArrayMesh.new()
	for surface in source.get_surface_count():
		var arrays := source.surface_get_arrays(surface)
		var vertices: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
		var indices: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] \
				if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
		var kept := PackedInt32Array()
		var corners := indices.size() if not indices.is_empty() else vertices.size()
		for corner in range(0, corners - 2, 3):
			var ia := indices[corner] if not indices.is_empty() else corner
			var ib := indices[corner + 1] if not indices.is_empty() else corner + 1
			var ic := indices[corner + 2] if not indices.is_empty() else corner + 2
			var centre := (vertices[ia] + vertices[ib] + vertices[ic]) / 3.0
			var drop := false
			for box in boxes:
				if box.has_point(centre):
					drop = true
					break
			if not drop:
				kept.append_array([ia, ib, ic])
		if kept.is_empty():
			continue
		arrays[Mesh.ARRAY_INDEX] = kept
		stripped.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
		stripped.surface_set_material(stripped.get_surface_count() - 1,
				source.surface_get_material(surface))
	node.mesh = stripped


## The ring prefab carries three markers per side, one group per pillar. Each
## marker records which way the seat faces; the existing sit animation picks its
## front, side or back seated row from that, and the stand spot is one step
## outward so the capsule never respawns inside the plinth.
func _collect_station_seats() -> void:
	_station_seats.clear()
	if station == null:
		return
	for node in station.find_children("*", "Marker3D", true, false):
		var marker := node as Marker3D
		if marker == null or not marker.is_in_group(&"station_sit"):
			continue
		var outward: Vector3 = marker.get_meta(&"outward", Vector3.ZERO)
		if outward.length_squared() < 0.5:
			continue
		var sit: Vector3 = marker.global_position
		_station_seats.append({
			"sit": sit,
			"stand": sit + outward * 0.55,
			"back": bool(marker.get_meta(&"sit_back", false)),
			"side": int(marker.get_meta(&"sit_side", 0)),
			# The ring benches are shorter than the car cushions, so the car's
			# 0.10 m hip lift would leave the seated body floating above them.
			"lift": 0.0,
		})


## Nearest bench spot within arm's length, on either side of the aisle. Both
## rows can be sat on: the far bench is drawn solid and the near one is the
## ghosted shell, whose passenger is read from behind instead. The station's
## ring seats are searched in the same pass.
func _nearest_seat() -> Dictionary:
	var nearest := {}
	var best := SEAT_REACH
	var feet := _player.global_position
	for group in [_seats, _station_seats]:
		for seat in group:
			var sit: Vector3 = seat["sit"]
			var distance := Vector2(sit.x - feet.x, sit.z - feet.z).length()
			if distance < best:
				best = distance
				nearest = seat
	return nearest


func _toggle_sit() -> void:
	if _player.is_seated():
		_player.stand_up(_stand_spot)
		return
	if not _player.can_sit():
		return
	var seat := _nearest_seat()
	if seat.is_empty():
		return
	_stand_spot = seat["stand"]
	_player.sit_down(seat["sit"], seat["back"], int(seat.get("side", 0)),
			float(seat.get("lift", NAN)))


# --- animation players ---------------------------------------------------

## The authored clips are not usable as they are for this: Doors_Left_Open also
## writes a rest key on every right-hand leaf (the same is true the other way
## round), so two sides cannot animate at once, and Vibration pins every leaf
## too. Each player therefore gets a clip stripped down to the tracks it owns.
func _prepare_animations() -> void:
	if _anim_player == null:
		return

	var right_source := _anim_player.get_animation(DOOR_CLIPS["right"])
	var left_source := _anim_player.get_animation(DOOR_CLIPS["left"])
	if left_source != null:
		_set_clip(_anim_player, DOOR_CLIPS["left"], _strip_door_clip(left_source, "left"))
	if right_source != null:
		_near_doors = _clone_player(_anim_player, "NearDoorPlayer")
		_set_clip(_near_doors, DOOR_CLIPS["right"], _strip_door_clip(right_source, "right"))

	var vibration := _anim_player.get_animation(RUMBLE_CLIP)
	if vibration != null:
		_rumble = _clone_player(_anim_player, "RumblePlayer")
		_set_clip(_rumble, RUMBLE_CLIP, _make_rumble_clip(vibration))
		_rumble.play(RUMBLE_CLIP)


func _set_clip(player: AnimationPlayer, clip_name: String, clip: Animation) -> void:
	var library := player.get_animation_library(&"")
	if library == null:
		library = AnimationLibrary.new()
		player.add_animation_library(&"", library)
	library.add_animation(clip_name, clip)


func _clone_player(source: AnimationPlayer, player_name: String) -> AnimationPlayer:
	var library := AnimationLibrary.new()
	for animation_name in source.get_animation_list():
		library.add_animation(animation_name, source.get_animation(animation_name))
	var clone := AnimationPlayer.new()
	clone.name = player_name
	clone.root_node = source.root_node
	clone.add_animation_library(&"", library)
	train.add_child(clone)
	return clone


func _strip_door_clip(source: Animation, side: String) -> Animation:
	var tokens := PackedStringArray()
	if side == "left":
		tokens = PackedStringArray(["DoorLeft_", "Doors_Left"])
	else:
		tokens = PackedStringArray(["DoorRight_", "Doors_Right"])
	var clip := Animation.new()
	clip.length = source.length
	clip.loop_mode = source.loop_mode

	for track in source.get_track_count():
		var path := source.track_get_path(track)
		var text := String(path)
		var keep := false
		for token in tokens:
			if text.contains(token):
				keep = true
				break
		if not keep:
			continue
		_copy_track(source, track, clip)
	return clip


## Only the car body bounces here: the door tracks of the authored clip would
## freeze every leaf at rest. The bob is amplified, or it is invisible.
func _make_rumble_clip(source: Animation) -> Animation:
	var clip := Animation.new()
	clip.length = source.length
	clip.loop_mode = Animation.LOOP_LINEAR

	for track in source.get_track_count():
		var path := source.track_get_path(track)
		if String(path) != TRAIN_ROOT_NODE:
			continue
		var type := source.track_get_type(track)
		var new_track := clip.add_track(type)
		clip.track_set_path(new_track, path)
		for key in source.track_get_key_count(track):
			var value = source.track_get_key_value(track, key)
			if value is Vector3:
				value = (value as Vector3) * RUMBLE_GAIN
			clip.track_insert_key(new_track, source.track_get_key_time(track, key), value)
	return clip


func _copy_track(source: Animation, track: int, target: Animation) -> void:
	var new_track := target.add_track(source.track_get_type(track))
	target.track_set_path(new_track, source.track_get_path(track))
	for key in source.track_get_key_count(track):
		target.track_insert_key(new_track, source.track_get_key_time(track, key),
				source.track_get_key_value(track, key))


## Nearest door of one wall: "left" or "right" as the model names them.
func _nearest_door(side: String) -> MeshInstance3D:
	var nearest: MeshInstance3D = null
	var best := INF
	for door in _doors:
		if String(door.name).contains("DoorLeft") != (side == "left"):
			continue
		var distance := _door_reach(door)
		if distance < best:
			best = distance
			nearest = door
	return nearest


## The doors are across the car, so only the distance along it counts.
func _door_reach(door: MeshInstance3D) -> float:
	return absf(door.global_position.z - _player.global_position.z)


# --- HUD -----------------------------------------------------------------

func _update_hud() -> void:
	var z := _player.global_position.z
	var car := clampi(int((CAR_HALF_LENGTH - z) / CAR_PITCH) + 1, 1, 4)
	var distance := int(maxf(0.0, z - GOAL_Z))

	progress_label.text = "CAR %d / 4      %d m TO THE EXIT" % [car, distance]

	var near_door := false
	for side in ["left", "right"]:
		var door := _nearest_door(side)
		if door != null and _door_reach(door) < DOOR_REACH:
			near_door = true

	var prompts: Array[String] = []
	if near_door:
		prompts.append("E  —  toggle the doors")
	if _player.is_seated():
		prompts.append("F  —  stand up")
	elif _player.can_sit() and not _nearest_seat().is_empty():
		prompts.append("F  —  sit down")
	prompt_label.visible = not prompts.is_empty()
	prompt_label.text = "      ".join(prompts)
