extends Node2D
## Player art only. The player controller decides movement, collisions and dash rules.

signal dash_animation_finished

enum Condition { NORMAL, STRAINED, BRACING }

@onready var sprite: AnimatedSprite2D = $AnimatedSprite2D

var _facing: StringName = &"front"
var _moving := false
var _condition: Condition = Condition.NORMAL
var _action: StringName = &""
var _result: StringName = &""


func _ready() -> void:
	sprite.animation_finished.connect(_on_animation_finished)
	_refresh()


func update_motion(velocity: Vector2) -> void:
	_moving = not velocity.is_zero_approx()
	if _moving:
		_update_facing(velocity)
		if _action == &"adjust":
			_action = &""
	_refresh()


func set_facing(direction: Vector2) -> void:
	_update_facing(direction)
	_refresh()


func set_condition(value: Condition) -> void:
	_condition = value
	_refresh()


func play_dash(direction: Vector2 = Vector2.ZERO) -> bool:
	if not is_node_ready() or _action == &"dash" or _result != &"":
		return false
	_update_facing(direction)
	_action = &"dash"
	_restart(StringName("dash_" + String(_facing)))
	return true


func cancel_dash() -> void:
	if _action == &"dash":
		_action = &""
		_refresh()


func play_headphone_adjustment() -> bool:
	if not is_node_ready() or _moving or _condition != Condition.NORMAL or _action != &"" or _result != &"":
		return false
	_action = &"adjust"
	_restart(StringName("adjust_" + String(_facing)))
	return true


func show_result(won: bool) -> void:
	var animation := &"victory_front" if won else &"defeat_front"
	if _result == animation:
		return
	_result = animation
	_action = &""
	if is_node_ready():
		_restart(_result)


func clear_result() -> void:
	_result = &""
	_refresh()


func _update_facing(direction: Vector2) -> void:
	if direction.is_zero_approx():
		return
	if absf(direction.x) > absf(direction.y):
		_facing = &"left" if direction.x < 0.0 else &"right"
	else:
		_facing = &"back" if direction.y < 0.0 else &"front"


func _restart(animation: StringName) -> void:
	sprite.speed_scale = 1.0
	sprite.play(animation)
	sprite.set_frame_and_progress(0, 0.0)


func _refresh() -> void:
	if not is_node_ready():
		return
	if _result != &"":
		if sprite.animation != _result:
			_restart(_result)
		return
	if _action != &"":
		return
	var prefix := "idle_"
	if _moving:
		prefix = "walk_"
	elif _condition == Condition.BRACING:
		prefix = "brace_"
	elif _condition == Condition.STRAINED:
		prefix = "strain_"
	var animation := StringName(prefix + String(_facing))
	if sprite.animation != animation or not sprite.is_playing():
		sprite.play(animation)


func _on_animation_finished() -> void:
	if _result != &"":
		return
	var dashed := _action == &"dash"
	_action = &""
	_refresh()
	if dashed:
		dash_animation_finished.emit()
