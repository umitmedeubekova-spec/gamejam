extends Node

signal event_started(id: StringName, source: Node3D)

const PlayerStats := preload("res://survival/player_stats.gd")
enum Mode { INSTANT, PERIODIC, CONTINUOUS }

@export_group("Пассажиры")
@export var sample_interval := 0.25
@export var aura_metres_per_unit := 0.018
@export var loud_duration := 12.0
@export var child_duration := 8.0
@export var child_interval := 2.0
@export var crowd_duration := 16.0
@export var crowd_minimum := 3
@export_group("События")
@export var random_chance := 0.40
@export var random_damage := 4.0
@export var random_delay := 5.0
@export var station_damage := 6.0
@export var whistle_damage := 5.0
@export var tunnel_damage := 2.0
@export var tunnel_duration := 6.0
@export var tunnel_interval := 2.0
@export var tunnel_start_fraction := 0.55

@onready var stats: PlayerStats = $"../PlayerStats"

var _seen: Dictionary = {}
var _effects: Dictionary = {}
var _sample_left := 0.0
var _elapsed := 0.0
var _tunnel_at := INF
var _random_pending := false


func reset_phase(travel_time := 0.0) -> void:
	_seen.clear()
	_effects.clear()
	_sample_left = 0.0
	_elapsed = 0.0
	_tunnel_at = travel_time * tunnel_start_fraction if travel_time > 0.0 else INF
	_random_pending = randf() < random_chance


func start_event(id: StringName, amount: float, is_noise: bool, mode: Mode = Mode.INSTANT,
		duration := 0.0, interval := 1.0, source: Node3D = null) -> void:
	if stats.defeated or amount <= 0.0 or _seen.has(id):
		return
	_seen[id] = true
	if mode == Mode.INSTANT:
		event_started.emit(id, source)
		stats.take_damage(amount, is_noise)
	elif duration > 0.0:
		event_started.emit(id, source)
		interval = maxf(interval, 0.05)
		_effects[id] = {"amount": amount, "noise": is_noise, "mode": mode,
			"duration": duration, "elapsed": 0.0, "interval": interval, "next": interval}


func station_hazard() -> void:
	start_event(&"station_doors", station_damage, false)


func station_whistle() -> void:
	start_event(&"station_whistle", whistle_damage, true)


func step(delta: float, position: Vector3, spawner: CrowdSpawner, in_carriage: Callable) -> void:
	_advance_effects(delta)
	_elapsed += delta
	if _random_pending and _elapsed >= random_delay:
		_random_pending = false
		start_event(&"random_noise", random_damage, true)
	if _elapsed >= _tunnel_at:
		_tunnel_at = INF
		start_event(&"tunnel_shake", tunnel_damage, false, Mode.PERIODIC,
			tunnel_duration, tunnel_interval)
	_sample_left -= delta
	if _sample_left <= 0.0 and spawner != null and not stats.defeated:
		_sample_left = maxf(sample_interval, 0.05)
		_sample_passengers(position, spawner, in_carriage)


func _advance_effects(delta: float) -> void:
	for id in _effects.keys():
		if stats.defeated:
			return
		var effect: Dictionary = _effects[id]
		var elapsed := minf(effect.elapsed + delta, effect.duration)
		if effect.mode == Mode.CONTINUOUS:
			stats.take_damage(effect.amount * (elapsed - effect.elapsed), effect.noise)
		else:
			while effect.next <= elapsed + 0.00001 and not stats.defeated:
				stats.take_damage(effect.amount, effect.noise)
				effect.next += effect.interval
		effect.elapsed = elapsed
		if elapsed >= effect.duration:
			_effects.erase(id)


func _sample_passengers(position: Vector3, spawner: CrowdSpawner, in_carriage: Callable) -> void:
	var crowd_count := 0
	var strength: Dictionary = {}
	var sources: Dictionary = {}
	var inside: bool = in_carriage.call(position)
	var types: Dictionary = {}
	var radius_squared := 0.0
	for type in spawner.profile.types:
		if type != null and not types.has(type.id):
			types[type.id] = type
			var radius := type.aura_radius * aura_metres_per_unit
			radius_squared = maxf(radius_squared, radius * radius)
	for entry in spawner.active_npcs():
		var npc := entry as CrowdNPC
		var npc_position := npc.global_position
		var distance := position.distance_squared_to(npc_position)
		if distance > radius_squared or not npc.is_visible_in_tree():
			continue
		var type: CrowdType = types.get(npc.npc_type)
		if type == null or in_carriage.call(npc_position) != inside:
			continue
		var radius := type.aura_radius * aura_metres_per_unit
		if distance > radius * radius:
			continue
		crowd_count += 1
		var amount := npc.effective_damage if npc.npc_type == &"babushka" \
			else type.aura_damage_per_second * npc.damage_mult * npc.external_damage_mult
		if amount > float(strength.get(npc.npc_type, 0.0)):
			strength[npc.npc_type] = amount
			sources[npc.npc_type] = npc
	start_event(&"loud_passenger", strength.get(&"schoolboy", 0.0), true,
		Mode.CONTINUOUS, loud_duration, 1.0, sources.get(&"schoolboy"))
	start_event(&"crying_child", strength.get(&"baby", 0.0) * child_interval, true,
		Mode.PERIODIC, child_duration, child_interval, sources.get(&"baby"))
	start_event(&"angry_passenger", strength.get(&"babushka", 0.0), true,
		Mode.INSTANT, 0.0, 1.0, sources.get(&"babushka"))
	if not strength.has(&"schoolboy"):
		_effects.erase(&"loud_passenger")
	if not strength.has(&"baby"):
		_effects.erase(&"crying_child")
	if crowd_count < crowd_minimum:
		_effects.erase(&"crowd_noise")
	var crowd_type: CrowdType = types.get(&"crowd")
	if crowd_count >= crowd_minimum and crowd_type != null:
		start_event(&"crowd_noise", crowd_type.aura_damage_per_second, true,
			Mode.CONTINUOUS, crowd_duration)
