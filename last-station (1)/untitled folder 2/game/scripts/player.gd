extends CharacterBody3D

@export var walk_speed := 2.4
@export var gravity := 9.8

@onready var head: Node3D = $Head
@onready var camera: Camera3D = $Head/Camera3D

const LOOK_SPEED := 0.0022


func _ready() -> void:
	SettingsStore.load_settings()
	Input.set_mouse_mode(Input.MOUSE_MODE_CAPTURED)


func set_look(yaw: float) -> void:
	head.rotation.y = yaw


func get_look() -> float:
	return head.rotation.y


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		var look := LOOK_SPEED
		head.rotation.y -= event.relative.x * look
		camera.rotation.x = clampf(camera.rotation.x - event.relative.y * look, -1.45, 1.45)


func _physics_process(delta: float) -> void:
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var direction := (head.global_basis * Vector3(input.x, 0.0, input.y))
	direction.y = 0.0
	if direction.length_squared() > 0.0:
		direction = direction.normalized()

	velocity.x = direction.x * walk_speed
	velocity.z = direction.z * walk_speed
	if is_on_floor():
		velocity.y = 0.0
	else:
		velocity.y -= gravity * delta

	move_and_slide()
