extends Node3D
## "Last Car" — the playable scene built on the 4-car metro model.
##
## The camera is a 45 degree side view: the train runs across the screen and the
## student is read in profile. The lens is what gives the shot its depth - a
## 35 mm on a 24 mm sensor at 9 m, framing the same 6,2 m of carriage, so the
## near frames and the near bench sit visibly closer than the far wall while the
## composition stays a side view, with a short smoothing lag behind the player.
##
## Looking into a closed car from the side puts the near wall and the near seat
## row straight in front of the student, so the near half of the shell becomes a
## translucent ghost at load time, and the roof, ceiling, windows, lamps and
## ceiling displays are removed on top of that. Collisions are untouched (they
## live on separate StaticBody3D nodes).
##
## The rest is the game loop: walk from Car_01 to the glowing EXIT ring in
## Car_04, open the side doors with E, and ride again with R.

const GOAL_Z := -36.0
const GOAL_RADIUS := 1.6

## The ride starts at Raiymbek Batyr. The hall from the pixel-art environment
## pack stands across the track on the station wall and repeats along the whole
## platform, with a name plaque in step with it, so the station the game begins
## at is the one in the background. One backdrop tile is BACKDROP_SPAN metres of
## platform; the sign plate is blank in the pack, the name is drawn over it.
const STATION_NAME := "RAIYMBEK BATYR"
const STATION_BACKDROP := "res://art/backdrop.png"
const STATION_PLAQUE := "res://art/plaque.png"
const STATION_LENGTH := 100.0
const BACKDROP_HEIGHT := 3.4
const BACKDROP_SPAN := 13.6
## The camera looks down at the far wall from above, so only a band of it over
## the platform is in the shot; the plate and its name live in that band.
const PLAQUE_SIZE := Vector2(1.9, 0.47)
const PLAQUE_HEIGHT := 2.15
const PLAQUE_NAME_PIXEL := 0.0015
## The spawn, and the bay that is centred on it: the name plate then stands dead
## ahead at the start, and the mission text in the corner stays clear of it.
const STATION_ANCHOR_Z := 34.0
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
## Full-frame height. The camera is pulled back to whatever distance frames
## CAMERA_FRAME_HEIGHT with this lens, so changing the millimetres only changes
## how much depth the shot has, never the framing.
const CAMERA_SENSOR_MM := 24.0
const CAMERA_FRAME_HEIGHT := 6.2
const CAMERA_LAG := 8.0

const DOOR_CLIPS := {"left": "Doors_Left_Open", "right": "Doors_Right_Open"}
const DOOR_REACH := 2.8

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
@onready var student: StudentActor = $Student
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
var _stand_spot := Vector3.ZERO
## Countdown for the "that bench is a ghost" message when F is pressed at the
## near half of the car, where there is no seat to sit on.
var _goal_ring: MeshInstance3D
var _won := false
var _ghost_materials: Array[StandardMaterial3D] = []
var _faded_materials: Array[StandardMaterial3D] = []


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
	_apply_cutaway()
	_fade_ceiling_fixtures()
	_hide_invisible_helpers()
	_build_station()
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


func _process(delta: float) -> void:
	var weight := 1.0 - exp(-CAMERA_LAG * delta)
	camera.global_position = camera.global_position.lerp(_desired_camera_position(), weight)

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


func _desired_camera_position() -> Vector3:
	var focus := _player.global_position + Vector3(0.0, 0.95, 0.0)
	var pitch := deg_to_rad(CAMERA_PITCH_DEG)
	var yaw := deg_to_rad(_camera_yaw())
	# How far back the camera has to stand for this lens to frame the wanted
	# height, then back off along the side view: the yaw keeps it square to the
	# car, the pitch lifts it up the 45 degree slope.
	var distance := CAMERA_FRAME_HEIGHT * CAMERA_FOCAL_MM / CAMERA_SENSOR_MM
	var back := Vector3(sin(yaw) * cos(pitch), sin(pitch), cos(yaw) * cos(pitch))
	return focus + back * distance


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
	ghost.cull_mode = BaseMaterial3D.CULL_BACK
	# All the ghosts sit at almost the same distance from the camera, so their
	# depth order flips constantly while the student moves - which reads as the
	# whole car shimmering. A fixed order per material stops that, and two pieces
	# of the same material blend the same either way.
	ghost.render_priority = maxi(0, CUT_SURFACES.find(surface_name))
	_ghost_materials.append(ghost)
	return ghost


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

	_build_station_hall()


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


## The station hall across the track: one tile of the pack repeats along the
## platform, unshaded and point-sampled, so the palette and the pixel grid are
## not touched by the scene light.
func _build_station_hall() -> void:
	var backdrop := _station_texture(STATION_BACKDROP)
	var plaque := _station_texture(STATION_PLAQUE)
	# One quad per tile rather than one stretched quad: the art is 4:1, so a
	# 13,6 m panel is 3,4 m tall and every panel gets the whole tile at exactly
	# one pixel per pixel. The tile is seamless and the seams land where the
	# plaques are, so the repeats read as bays of the hall. The bays are phased
	# to the spawn, so one plate stands dead ahead when the ride starts.
	var phase := fposmod(STATION_ANCHOR_Z + STATION_LENGTH * 0.5, BACKDROP_SPAN)
	var count := int(ceil(STATION_LENGTH / BACKDROP_SPAN)) + 1
	var material: StandardMaterial3D = null
	if backdrop:
		material = StandardMaterial3D.new()
		material.albedo_texture = backdrop
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST

	for index in count:
		var z := -STATION_LENGTH * 0.5 + phase + BACKDROP_SPAN * index
		if material:
			var quad := QuadMesh.new()
			quad.size = Vector2(BACKDROP_SPAN, BACKDROP_HEIGHT)
			quad.material = material
			var panel := MeshInstance3D.new()
			panel.name = "StationHall"
			panel.mesh = quad
			panel.position = Vector3(-5.39, 2.90, z)
			panel.rotation_degrees = Vector3(0.0, 90.0, 0.0)
			panel.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
			add_child(panel)
		_place_plaque(plaque, z)


## One name sign: the pack's blank plate with the station name over its cream
## centre. Both pieces face the camera side of the car.
func _place_plaque(plaque: Texture2D, z: float) -> void:
	var holder := Node3D.new()
	holder.name = "StationPlaque"
	holder.position = Vector3(-5.36, PLAQUE_HEIGHT, z)
	holder.rotation_degrees = Vector3(0.0, 90.0, 0.0)
	add_child(holder)

	if plaque:
		var quad := QuadMesh.new()
		quad.size = PLAQUE_SIZE
		var material := StandardMaterial3D.new()
		material.albedo_texture = plaque
		material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		material.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
		quad.material = material
		var frame := MeshInstance3D.new()
		frame.mesh = quad
		frame.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		holder.add_child(frame)

	var label := Label3D.new()
	label.text = STATION_NAME
	label.font_size = 64
	label.pixel_size = PLAQUE_NAME_PIXEL
	label.modulate = Color(0.30, 0.16, 0.12)
	label.position = Vector3(0.0, 0.0, 0.012)
	label.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	holder.add_child(label)


func _station_texture(path: String) -> Texture2D:
	if not ResourceLoader.exists(path):
		push_warning("%s is missing, run tools/make_metro_assets.py" % path)
		return null
	return load(path) as Texture2D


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


## E opens/closes the doors nearest the student on BOTH walls. Each side runs on
## its own player, so the near wall the camera looks through slides open at the
## same time as the far one. The model ships one clip per side for the whole
## train; the collision panels ride the same tracks and clear the doorway.
func _toggle_doors() -> void:
	var near_side := "right" if _camera_side > 0.0 else "left"
	for side in ["left", "right"]:
		var door := _nearest_door(side)
		if door == null or _door_reach(door) > DOOR_REACH:
			continue
		var player: AnimationPlayer = _near_doors if side == near_side else _anim_player
		if player == null:
			continue

		var opening: bool = not _door_open[side]
		_door_open[side] = opening
		var clip: String = DOOR_CLIPS[side]
		player.speed_scale = 1.0
		if opening:
			player.play(clip)
		else:
			player.play(clip, -1.0, -1.0, true)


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


## Nearest bench spot within arm's length, on either side of the aisle. Both
## rows can be sat on: the far bench is drawn solid and the near one is the
## ghosted shell, whose passenger is read from behind instead.
func _nearest_seat() -> Dictionary:
	var nearest := {}
	var best := SEAT_REACH
	var feet := _player.global_position
	for seat in _seats:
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
	_player.sit_down(seat["sit"], seat["back"])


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
