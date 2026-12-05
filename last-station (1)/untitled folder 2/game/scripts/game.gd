extends Node3D

## The scene the menu hands over to. It spawns the player where the save left
## off (or at the bottom of the stairs), fades in from the descent's black,
## and returns to the menu on Esc.

const STEP_COUNT := 16
const STEP_RUN := 0.528125
const PIT_DEPTH := 2.9
const PIT_HALF_W := 2.4
const RUN := STEP_RUN * STEP_COUNT

@onready var player: CharacterBody3D = $Player

var _leaving := false


func _ready() -> void:
	SettingsStore.load_settings()
	SettingsStore.apply_display()
	_build_collision()
	_place_player()
	_add_interior_lights()
	_fade_in()


func _place_player() -> void:
	var data := SaveGame.read_latest()
	if data.is_empty():
		player.position = SaveGame.DEFAULT_POSITION
		player.set_look(SaveGame.DEFAULT_YAW)
	else:
		player.position = data["position"]
		player.set_look(data["yaw"])


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("ui_cancel"):
		_leave_to_menu()
		get_viewport().set_input_as_handled()


func _notification(what: int) -> void:
	if what == NOTIFICATION_WM_CLOSE_REQUEST and not _leaving:
		_save()


func _leave_to_menu() -> void:
	if _leaving:
		return
	_leaving = true
	_save()
	Input.set_mouse_mode(Input.MOUSE_MODE_VISIBLE)
	MenuState.slow_fade_in = true
	get_tree().change_scene_to_file("res://scenes/main.tscn")


func _save() -> void:
	if player == null:
		return
	SaveGame.write(player.position, player.get_look())


func _fade_in() -> void:
	var layer := CanvasLayer.new()
	layer.layer = 10
	add_child(layer)
	var black := ColorRect.new()
	black.color = Color(0, 0, 0, 1)
	black.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	black.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(black)
	var tween := create_tween()
	tween.tween_interval(0.1)
	tween.tween_property(black, "color:a", 0.0, 1.0).set_trans(Tween.TRANS_SINE)


func _add_interior_lights() -> void:
	var lamp := OmniLight3D.new()
	lamp.position = Vector3(0.0, -1.15, -10.4)
	lamp.light_color = Color(1.0, 0.78, 0.52)
	lamp.light_energy = 1.1
	lamp.omni_range = 8.0
	add_child(lamp)

	var landing := OmniLight3D.new()
	landing.position = Vector3(0.0, -1.0, -8.6)
	landing.light_color = Color(1.0, 0.85, 0.66)
	landing.light_energy = 0.45
	landing.omni_range = 6.0
	add_child(landing)


func _build_collision() -> void:
	var body := StaticBody3D.new()
	body.name = "WorldCollision"
	add_child(body)

	# Bottom landing and tunnel floor.
	_add_box(body, Vector3(0.0, -3.0, -10.02), Vector3(4.8, 0.2, 3.16))
	# Stairs as one smooth ramp (matches the 18.9 degree flight).
	var angle := atan(PIT_DEPTH / RUN)
	var ramp_length := sqrt(RUN * RUN + PIT_DEPTH * PIT_DEPTH)
	_add_box(
		body,
		Vector3(0.0, -1.45 - 0.1 * cos(angle) + 0.02, -RUN * 0.5 + 0.1 * sin(angle)),
		Vector3(4.8, 0.2, ramp_length + 0.2),
		-angle
	)

	# Side walls of the stairwell.
	for side in [-1.0, 1.0]:
		_add_box(
			body,
			Vector3(side * (PIT_HALF_W + 0.13), -1.45, -4.5),
			Vector3(0.26, 2.9, 9.0)
		)
		# Tunnel walls.
		_add_box(
			body,
			Vector3(side * 2.21, -1.775, -10.3),
			Vector3(0.12, 2.25, 2.6)
		)
		# Back wall either side of the portal.
		_add_box(
			body,
			Vector3(side * 2.34, -1.775, -9.05),
			Vector3(0.38, 2.25, 0.26)
		)

	# Lintel above the portal.
	_add_box(body, Vector3(0.0, -0.325, -9.05), Vector3(5.06, 0.65, 0.26))
	# Tunnel end.
	_add_box(body, Vector3(0.0, -1.775, -11.66), Vector3(4.3, 2.25, 0.12))

	# Pavement around the stair opening (top surface at y = 0).
	_add_box(body, Vector3(-7.58, -0.2, 5.0), Vector3(9.84, 0.4, 42.0))
	_add_box(body, Vector3(9.33, -0.2, 5.0), Vector3(13.34, 0.4, 42.0))
	_add_box(body, Vector3(0.0, -0.2, 13.0), Vector3(5.32, 0.4, 26.0))
	_add_box(body, Vector3(0.0, -0.2, -12.5), Vector3(5.32, 0.4, 7.0))


func _add_box(body: StaticBody3D, center: Vector3, size: Vector3, rotation_x := 0.0) -> void:
	var collision := CollisionShape3D.new()
	var shape := BoxShape3D.new()
	shape.size = size
	collision.shape = shape
	collision.position = center
	collision.rotation.x = rotation_x
	body.add_child(collision)
