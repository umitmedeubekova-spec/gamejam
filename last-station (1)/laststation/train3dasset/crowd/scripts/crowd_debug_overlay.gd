extends CanvasLayer
## F3: подробный оверлей состава. Обновляется 5 раз в секунду, не каждый кадр.

@export var spawner_path: NodePath = ^"../CrowdSpawner"
@export var controller_path: NodePath = ^"../CrowdRide"

@onready var label: Label = $Panel/Margin/Label

var _spawner: CrowdSpawner
var _controller: CrowdRideController
var _timer: Timer


func _ready() -> void:
	_spawner = get_node_or_null(spawner_path) as CrowdSpawner
	_controller = get_node_or_null(controller_path) as CrowdRideController
	_timer = Timer.new()
	_timer.wait_time = 0.2
	_timer.timeout.connect(_refresh)
	add_child(_timer)
	visible = false


func _unhandled_input(event: InputEvent) -> void:
	if not event.is_action_pressed("crowd_toggle_debug"):
		return
	visible = not visible
	if visible:
		_refresh()
		_timer.start()
	else:
		_timer.stop()
	get_viewport().set_input_as_handled()


func _refresh() -> void:
	if _spawner == null or _controller == null:
		label.text = "Отладка: не найдены CrowdSpawner / CrowdRide"
		return
	var profile := _spawner.profile
	if profile == null:
		label.text = "Отладка: профиль не назначен"
		return
	var counts := _spawner.get_counts()
	var type_lines := PackedStringArray()
	var loud := 0
	for type in profile.types:
		if type == null:
			continue
		var type_count := int(counts.get(type.id, 0))
		if String(type.id) in profile.loud_types:
			loud += type_count
		type_lines.append("%s %d" % [type.display_name, type_count])
	var mode_name := "ВЫЖИВАНИЕ" if _spawner.get_mode() == CrowdProfile.Mode.SURVIVAL else "ОБЫЧНАЯ"
	label.text = "\n".join([
		"[F3] level %d   %s   %s   вагон %d" % [
			_spawner.get_level(), _controller.get_station_name(),
			_spawner.get_phase_name(), _spawner.get_car_index(),
		],
		"NPC %d / %d   damage_mult %.2f   external %.2f   seed %d" % [
			_spawner.get_total(), _spawner.get_train_capacity(), _spawner.damage_mult(_spawner.get_level()),
			_spawner.get_external_damage_mult(), _spawner.get_seed(),
		],
		", ".join(type_lines),
		"громкие %d / %d   пул %d   активных %d" % [
			loud, profile.loud_cap, _spawner.get_pool_size(), _spawner.get_active_count(),
		],
		"режим %s   волна %d   фаза %s" % [
			mode_name, _spawner.get_wave(), _controller.get_state_name(),
		],
		"цель уровня %d   станция %d" % [
			_spawner.get_target_total(), _spawner.get_station_population(),
		],
		_spawner.get_activity_summary(),
	])
