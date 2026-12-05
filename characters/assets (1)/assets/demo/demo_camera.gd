extends Camera2D
## Free camera for the demo: WASD / arrows pan, middle or right mouse drag pans,
## mouse wheel zooms around the map centre, all clamped to the map rectangle.

@export var pan_speed := 950.0
@export var zoom_min := 0.35
@export var zoom_max := 6.0
@export var zoom_step := 1.15

var map_rect := Rect2(-2400, -1500, 4800, 3000)
var _dragging := false


func _ready() -> void:
	position_smoothing_enabled = false
	zoom = Vector2.ONE * 1.5
	apply_limits()


func set_map_rect(rect: Rect2) -> void:
	map_rect = rect
	apply_limits()


func apply_limits() -> void:
	limit_left = int(map_rect.position.x)
	limit_top = int(map_rect.position.y)
	limit_right = int(map_rect.position.x + map_rect.size.x)
	limit_bottom = int(map_rect.position.y + map_rect.size.y)
	position.x = clampf(position.x, map_rect.position.x, map_rect.position.x + map_rect.size.x)
	position.y = clampf(position.y, map_rect.position.y, map_rect.position.y + map_rect.size.y)


func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var button := event as InputEventMouseButton
		if button.button_index == MOUSE_BUTTON_WHEEL_UP and button.pressed:
			_zoom_by(zoom_step)
		elif button.button_index == MOUSE_BUTTON_WHEEL_DOWN and button.pressed:
			_zoom_by(1.0 / zoom_step)
		elif button.button_index in [MOUSE_BUTTON_MIDDLE, MOUSE_BUTTON_RIGHT]:
			_dragging = button.pressed
	elif event is InputEventMouseMotion and _dragging:
		var motion := event as InputEventMouseMotion
		position -= motion.relative / zoom


func _zoom_by(factor: float) -> void:
	var value := clampf(zoom.x * factor, zoom_min, zoom_max)
	zoom = Vector2.ONE * value


func _process(delta: float) -> void:
	var direction := Vector2.ZERO
	if Input.is_physical_key_pressed(KEY_A) or Input.is_physical_key_pressed(KEY_LEFT):
		direction.x -= 1.0
	if Input.is_physical_key_pressed(KEY_D) or Input.is_physical_key_pressed(KEY_RIGHT):
		direction.x += 1.0
	if Input.is_physical_key_pressed(KEY_W) or Input.is_physical_key_pressed(KEY_UP):
		direction.y -= 1.0
	if Input.is_physical_key_pressed(KEY_S) or Input.is_physical_key_pressed(KEY_DOWN):
		direction.y += 1.0
	if direction == Vector2.ZERO:
		return
	position += direction.normalized() * pan_speed * delta / maxf(zoom.x, 0.01)
	position.x = clampf(position.x, map_rect.position.x, map_rect.position.x + map_rect.size.x)
	position.y = clampf(position.y, map_rect.position.y, map_rect.position.y + map_rect.size.y)
