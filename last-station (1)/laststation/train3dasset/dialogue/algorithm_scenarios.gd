extends Node

const PlayerStats := preload("res://survival/player_stats.gd")
const SurvivalHUD := preload("res://survival/survival_hud.gd")
const STANDARD_PENALTIES := [
	{"noise": 1.0, "lamp": 0.75},
	{"charge": 1.0},
	{"damage": 1.5},
]
const TIMED_TASKS := ["quake", "blackout", "checkpoint_run"]

@export var enabled := true
@export_range(1.0, 60.0) var penalty_seconds := 15.0
@export var penalty_noise := 2.0
@export var interference_charge_per_second := 2.0
@export var rush_noise_per_second := 0.65

@onready var _stats: PlayerStats = $"../PlayerStats"
@onready var _hud: SurvivalHUD = $"../HUD/SurvivalHUD"
@onready var _student: StudentActor = $"../Student"
@onready var _spawner: CrowdSpawner = $"../CrowdSpawner"
@onready var _camera: Camera3D = $"../Camera3D"
@onready var _train: Node3D = $"../Train"

var _profile: Dictionary = {}
var _task: Dictionary = {}
var _checkpoint_marker: MeshInstance3D
var _cursor := 0
var _next_cursor := 0
var _queued_quake := false
var _time_left := 0.0
var _hazard_left := 0.0
var _held := 0.0
var _fulfilled := false
var _quake_sat := false
var defeat_comment := ""
var _broken := false
var _failure_applied := false
var _recipient: CrowdNPC
var _recipient_id := -1
var _recipient_seat := -1
var _failed_in_a_row := 0
var _penalty_tier := 0
var _penalty_left := 0.0
var _noise_timer := 0.0
var _clock := 0.0
var _quake_audio := false
var _electrical_audio := false


func _ready() -> void:
	_student.sprint_used.connect(_on_sprint_used)
	set_physics_process(false)


func _physics_process(_delta: float) -> void:
	if _student.touches_passenger():
		_broken = true
		set_physics_process(false)


func configure(mode: String) -> void:
	var key := Difficulty.HARD if mode == Difficulty.IMPOSSIBLE else mode
	var profiles: Dictionary = Dialogue.db.data.get("algorithm", {}).get("scenario_difficulty", {})
	_profile = profiles.get(key, {})


func _tasks_for_mode() -> Array:
	var tasks: Array = Dialogue.db.algorithm("tasks").duplicate(true)
	var overrides: Dictionary = _profile.get("overrides", {})
	for task in tasks:
		task.merge(overrides.get(task.kind, {}), true)
	var extra: Dictionary = _profile.get("extra", {})
	if not extra.is_empty():
		tasks.insert(1, extra.duplicate())
	return tasks


func has_active_hazard() -> bool:
	return _hazard_left > 0.0


func request_quake() -> bool:
	if not enabled or _stats.defeated or _queued_quake:
		return false
	_queued_quake = true
	return true


func begin_leg(duration: float) -> void:
	if not enabled or not _task.is_empty() or _stats.defeated:
		return
	var tasks: Array = _tasks_for_mode()
	if tasks.is_empty():
		return
	var order: Array[int] = []
	var scheduled_quake := -1
	if _queued_quake:
		for index in tasks.size():
			if tasks[index].kind == "quake":
				scheduled_quake = index
				order.append(index)
				break
	for offset in tasks.size():
		var index := (_cursor + offset) % tasks.size()
		if not order.has(index):
			order.append(index)
	for index in order:
		var task: Dictionary = tasks[index]
		if not _eligible(task, duration):
			continue
		_task = task
		_next_cursor = (index + 1) % tasks.size()
		if index == scheduled_quake and index != _cursor:
			_next_cursor = _cursor
		if task.kind == "quake":
			_queued_quake = false
		_time_left = duration
		_hazard_left = minf(duration, float(task.get("duration", 0.0)))
		_held = 0.0
		_fulfilled = false
		_quake_sat = false
		_broken = false
		_failure_applied = false
		_recipient = null
		if task.has("passengers"):
			_spawner.fill_for_rush_hour(int(task.passengers))
		if task.kind == "checkpoint_run":
			_place_checkpoint(float(task.distance))
		set_physics_process(task.kind == "no_contact")
		Dialogue.show_scenario(task.number, task.title, _condition(), "%d ₸" % _reward())
		if task.kind == "rush_hour":
			GameAudio.play("crowd_shuffle")
		else:
			GameAudio.play("scenario_warning")
		_refresh_hud()
		return


func _eligible(task: Dictionary, duration: float) -> bool:
	match task.kind:
		"quake", "blackout":
			var needed := float(task.seconds)
			var needs_power := bool(task.get("requires_headphones", false)) or task.has("drain")
			var drain := float(task.get("drain", 0.0)) + _stats.headphones.charge_per_second
			return duration >= needed + 4.0 and (not needs_power or _stats.headphones.charge > needed * drain)
		"checkpoint_run": return duration >= 14.0
		"last_chance": return _stats.nerves <= 35.0
		"no_contact": return not _student.touches_passenger()
		"yield_seat":
			return _spawner.find_seat_recipient(_student.global_position, 18.0) != null
	return true


func _condition() -> String:
	match _task.kind:
		"quake":
			var instruction := "Сядьте [F] и оставайтесь на месте %d с" % int(_task.seconds)
			if _task.get("requires_headphones", false):
				instruction += " в заряженных наушниках [Q]"
			return instruction + ". Если не сядете до конца толчков, потеряете все нервы."
		"checkpoint_run": return "Дойдите до светящегося кольца без рывка [Shift]"
		"blackout": return "Носите заряженные наушники %d с в темноте [Q]" % int(_task.seconds)
		"rush_hour", "iron_nerves": return "Прибудьте с %d нервами или больше" % int(_task.minimum)
		"last_chance":
			return "Прибудьте с %d–%d нервами" % [int(_task.minimum), int(_task.maximum)]
		"no_sprint": return "Не бегите с Shift до следующей станции"
		"yield_seat": return "Сядьте рядом со стоящей бабушкой и уступите ей место [F]"
		"no_contact": return "Не касайтесь пассажиров до следующей станции"
	return ""


func advance_leg(delta: float, inside_train: bool) -> void:
	if _task.is_empty():
		return
	_time_left = maxf(0.0, _time_left - delta)
	var hazard_delta := minf(delta, _hazard_left)
	_hazard_left = maxf(0.0, _hazard_left - delta)
	match _task.kind:
		"quake":
			var seated := inside_train and _student.is_seated()
			if hazard_delta > 0.0:
				_quake_sat = _quake_sat or seated
			if _hazard_left <= 0.0 and not _quake_sat:
				defeat_comment = "Ха-ха. Свободное место нашлось. Пассажира уже нет."
				_stats.take_fatal_damage()
				return
			var protected := not bool(_task.get("requires_headphones", false)) or _has_powered_headphones()
			_hold_for(hazard_delta, seated and protected)
		"blackout":
			var powered := _powered_exposure(hazard_delta)
			_hold_for(powered if powered > 0.0 else hazard_delta, powered > 0.0)
			if powered < hazard_delta and not _fulfilled:
				_held = 0.0
		"checkpoint_run":
			if not _fulfilled and not _broken:
				_fulfilled = hazard_delta > 0.0 and inside_train and _checkpoint_distance() <= 0.65
				_checkpoint_marker.visible = not _fulfilled
		"rush_hour":
			if inside_train and _spawner.get_total() > 0:
				_stats.take_damage(rush_noise_per_second * float(_profile.get("rush_noise_scale", 1.0)) * delta, true)
		"yield_seat":
			if not _fulfilled and is_instance_valid(_recipient):
				if _recipient.npc_id != _recipient_id or _recipient.claimed_seat() != _recipient_seat:
					_recipient = null
				elif _recipient.is_seated():
					_fulfilled = true
					Dialogue.on_yield_seat(_recipient)
	if _stats.defeated or _task.is_empty():
		return
	if _task.kind != "blackout" and _task.has("drain"):
		_powered_exposure(hazard_delta)
	if not _fulfilled and _hazard_left <= 0.0 and _task.kind in TIMED_TASKS:
		_broken = true
	if _broken:
		if is_instance_valid(_checkpoint_marker):
			_checkpoint_marker.hide()
		_apply_failure()
	_refresh_hud()


func _has_powered_headphones() -> bool:
	return _stats.headphones.worn and _stats.headphones.charge > 0.0


func _powered_exposure(delta: float) -> float:
	if not _has_powered_headphones():
		return 0.0
	var drain := float(_task.get("drain", 0.0))
	if drain <= 0.0:
		return delta
	var powered := minf(delta, _stats.headphones.charge / drain)
	_stats.headphones.set_charge(_stats.headphones.charge - drain * powered)
	return powered


func _place_checkpoint(distance: float) -> void:
	var z := _train.to_local(_student.global_position).z
	var direction := -1.0 if z > 0.0 else 1.0
	var ring := TorusMesh.new()
	ring.inner_radius = 0.29
	ring.outer_radius = 0.45
	var material := StandardMaterial3D.new()
	material.albedo_color = Color("#96ffff")
	material.emission_enabled = true
	material.emission = material.albedo_color
	material.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	ring.material = material
	_checkpoint_marker = MeshInstance3D.new()
	_checkpoint_marker.mesh = ring
	_checkpoint_marker.position = Vector3(0.0, 1.18, z + distance * direction)
	_train.add_child(_checkpoint_marker)


func _checkpoint_distance() -> float:
	var gap := _checkpoint_marker.global_position - _student.global_position
	return Vector2(gap.x, gap.z).length()


func _reward() -> int:
	return roundi(float(_task.reward) * float(_profile.get("reward_scale", 1.0)))


func _hold_for(delta: float, meets_condition: bool) -> void:
	if delta <= 0.0 or _fulfilled:
		return
	_held = _held + delta if meets_condition else 0.0
	_fulfilled = _held >= float(_task.seconds)


func can_offer_seat(seat: Dictionary) -> bool:
	return _task.get("kind", "") == "yield_seat" and not _fulfilled and not seat.is_empty() \
		and not is_instance_valid(_recipient) and _spawner.is_seat_available(seat["sit"]) \
		and _spawner.find_seat_recipient(seat["stand"], 3.5, true) != null


func offer_seat(seat: Dictionary) -> void:
	if _task.get("kind", "") != "yield_seat" or _fulfilled or is_instance_valid(_recipient):
		return
	_recipient = _spawner.offer_train_seat(seat)
	if _recipient != null:
		_recipient_id = _recipient.npc_id
		_recipient_seat = _recipient.claimed_seat()


func _on_sprint_used() -> void:
	var kind: String = _task.get("kind", "")
	if kind == "no_sprint" or (kind == "checkpoint_run" and not _fulfilled):
		_broken = true


func finish_leg() -> void:
	if _task.is_empty() or _stats.defeated:
		return
	var success := false
	match _task.kind:
		"quake", "blackout", "checkpoint_run", "yield_seat": success = _fulfilled
		"no_sprint", "no_contact": success = not _broken
		"rush_hour", "iron_nerves": success = _stats.nerves >= float(_task.minimum)
		"last_chance": success = _stats.nerves >= float(_task.minimum) \
			and _stats.nerves <= float(_task.maximum)
	var number: String = _task.number
	var reward := _reward()
	_cursor = _next_cursor
	if success:
		_failed_in_a_row = 0
		_stats.earn(reward)
		GameAudio.play("scenario_pass")
		Dialogue.show_scenario_result(number, true, "%d ₸" % reward)
	else:
		_apply_failure()
	_clear_task()
	_refresh_hud()


func _apply_failure() -> void:
	if _failure_applied:
		return
	_failure_applied = true
	_failed_in_a_row += 1
	_start_penalty(mini(_failed_in_a_row, STANDARD_PENALTIES.size()))
	GameAudio.play("scenario_fail")
	Dialogue.show_scenario_result(_task.number, false, _penalty_description())


func _penalty() -> Dictionary:
	if _penalty_tier <= 0:
		return {}
	var penalties: Array = _profile.get("penalties", STANDARD_PENALTIES)
	return penalties[_penalty_tier - 1]


func _penalty_description() -> String:
	var effect := _penalty()
	var labels := PackedStringArray()
	if effect.has("damage"):
		labels.append("Входящий урон +%d%%" % roundi((float(effect.damage) - 1.0) * 100.0))
	if effect.has("charge"):
		labels.append("разряд наушников")
	if effect.has("lamp"):
		labels.append("аварийный свет")
	if effect.has("noise"):
		labels.append("шум")
	if effect.has("shake"):
		labels.append("толчки")
	return ", ".join(labels)


func _penalty_duration() -> float:
	return penalty_seconds * float(_profile.get("penalty_time_scale", 1.0))


func _start_penalty(tier: int) -> void:
	_penalty_tier = tier
	_penalty_left = _penalty_duration()
	_noise_timer = 3.0
	_stats.scenario_damage_multiplier = float(_penalty().get("damage", 1.0))


func step(delta: float) -> void:
	if _penalty_left > 0.0:
		var effect := _penalty()
		var active_delta := minf(delta, _penalty_left)
		_penalty_left = maxf(0.0, _penalty_left - active_delta)
		if effect.has("noise"):
			_noise_timer -= active_delta
			while _noise_timer <= 0.00001 and not _stats.defeated:
				_noise_timer += 3.0
				_stats.take_damage(penalty_noise * float(effect.noise), true)
		if effect.has("charge") and not _stats.defeated:
			var drain := interference_charge_per_second * float(effect.charge) * active_delta
			_stats.headphones.set_charge(_stats.headphones.charge - drain)
		if _penalty_left <= 0.0:
			_end_penalty()
		_refresh_hud()
	if not _stats.defeated:
		_apply_effects(delta)


func _apply_effects(delta: float) -> void:
	_clock += delta
	var kind: String = _task.get("kind", "")
	var effect := _penalty()
	var dip := 0.5 + 0.5 * sin(_clock * TAU * 1.35)
	var shake := float(effect.get("shake", 0.0))
	var dark := float(effect.get("lamp", 0.0))
	var quake := 0.0
	if _hazard_left > 0.0:
		var fade := minf(1.0, _hazard_left * 2.0)
		var task_shake := float(_task.get("shake", 1.0 if kind == "quake" else 0.0))
		shake = maxf(shake, task_shake * fade)
		dark = maxf(dark, float(_task.get("lamp", 0.75 if kind == "blackout" else 0.0)))
		if kind == "quake":
			quake = (1.0 - dip) * 0.82
	_camera.h_offset = (sin(_clock * 29.0) + sin(_clock * 41.0) * 0.35) * 0.052 * shake
	_camera.v_offset = sin(_clock * 23.0) * 0.042 * shake
	var light_dip := dark * lerpf(0.42, 1.0, dip)
	var lamp_scale := 1.0 - maxf(quake, light_dip)
	var darkness := maxf(quake * 0.2, light_dip * 0.64)
	_train.set_scenario_light_scale(lamp_scale)
	_hud.set_scenario_lighting(darkness, effect.has("damage"))
	_update_hazard_audio(shake > 0.05, dark > 0.0 or effect.has("charge"))


func _update_hazard_audio(quake: bool, electrical: bool) -> void:
	if quake != _quake_audio:
		_quake_audio = quake
		if quake:
			GameAudio.start_loop("quake_rumble", 0.18)
		else:
			GameAudio.stop_loop("quake_rumble", 0.4)
	if electrical != _electrical_audio:
		_electrical_audio = electrical
		if electrical:
			GameAudio.start_loop("electrical_hum", 0.22)
		else:
			GameAudio.stop_loop("electrical_hum", 0.4)


func _end_penalty() -> void:
	_penalty_tier = 0
	_penalty_left = 0.0
	_stats.scenario_damage_multiplier = 1.0


func _clear_task() -> void:
	_task = {}
	if is_instance_valid(_checkpoint_marker):
		_checkpoint_marker.hide()
		_checkpoint_marker.queue_free()
		_checkpoint_marker = null
	_hazard_left = 0.0
	_recipient = null
	set_physics_process(false)


func stop() -> void:
	_clear_task()
	_end_penalty()
	_apply_effects(0.0)
	_refresh_hud()


func _refresh_hud() -> void:
	var lines := PackedStringArray()
	if not _task.is_empty():
		var seconds := _time_left
		var progress := ""
		var kind: String = _task.kind
		if kind in TIMED_TASKS:
			seconds = _hazard_left
			if kind == "checkpoint_run":
				progress = "  ·  %.1f м" % _checkpoint_distance()
			else:
				progress = "  ·  %d/%d с" % [mini(floori(_held), int(_task.seconds)), int(_task.seconds)]
		var status := "%d с" % ceili(seconds)
		if _fulfilled:
			status = "Условие выполнено · дождитесь станции"
		elif _broken or (kind in TIMED_TASKS and _hazard_left == 0.0):
			status = "Условие нарушено"
		lines.append("%s  ·  %s" % [_task.title, status])
		lines.append("%s%s" % [_condition(), progress])
	if _penalty_tier > 0:
		lines.append("%s  ·  %d с" % [_penalty_description(), ceili(_penalty_left)])
	_hud.set_scenario_text("\n".join(lines))


func checkpoint() -> Dictionary:
	var next_cursor := _next_cursor if _failure_applied and not _task.is_empty() else _cursor
	return {"cursor": next_cursor, "failures": _failed_in_a_row, "queued_quake": _queued_quake or
		(_task.get("kind", "") == "quake" and not _failure_applied), "tier": _penalty_tier,
		"penalty_left": _penalty_left, "noise_timer": _noise_timer}


func restore_checkpoint(data: Dictionary) -> void:
	_cursor = maxi(0, int(data.get("cursor", 0)))
	_failed_in_a_row = maxi(0, int(data.get("failures", 0)))
	_queued_quake = bool(data.get("queued_quake", false))
	var tier := clampi(int(data.get("tier", 0)), 0, STANDARD_PENALTIES.size())
	var remaining := clampf(float(data.get("penalty_left", 0.0)), 0.0, _penalty_duration())
	if tier > 0 and remaining > 0.0:
		_start_penalty(tier)
		_penalty_left = remaining
		_noise_timer = clampf(float(data.get("noise_timer", 3.0)), 0.05, 3.0)
