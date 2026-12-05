extends Node3D
## Loops the exit escalator treads. Left run travels up, right run down at
## 0.5 m/s; the steps are plain level boxes, so moving them along the incline
## reads as a running escalator without any skeleton or animation data.

const SPEED := 0.5
const RUN := 4.6
const RISE := 2.0
const START_Z := 40.2
const STEPS := 14
const HALF_W := 0.85

var _left: Node3D
var _right: Node3D
var _slope := 0.0
var _phase := 0.0


func _ready() -> void:
	_slope = sqrt(RUN * RUN + RISE * RISE)
	_left = get_node_or_null("../Station/Props/EscalatorStepsLeft")
	_right = get_node_or_null("../Station/Props/EscalatorStepsRight")
	_place(0.0)


func _process(delta: float) -> void:
	_phase = fmod(_phase + delta * SPEED / _slope, 1.0)
	_place(_phase)


func _place(offset: float) -> void:
	_run(_left, 1.0, offset)
	_run(_right, -1.0, offset)


func _run(group: Node3D, direction: float, offset: float) -> void:
	if group == null:
		return
	var count := mini(group.get_child_count(), STEPS)
	for i in count:
		var step := group.get_child(i) as Node3D
		if step == null:
			continue
		var t := fposmod(float(i) / float(count) + direction * offset, 1.0)
		# viewing the exit: left is +X and runs up, right is -X and runs down
		step.position = Vector3(HALF_W if direction > 0.0 else -HALF_W,
				t * RISE + 0.06, START_Z + t * RUN)
