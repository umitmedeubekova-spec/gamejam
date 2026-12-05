class_name CrowdProfile
extends Resource
## Все настраиваемые числа состава. Правится в Inspector.
## Расстояния в профиле заданы в ПИКСЕЛЯХ исходного спрайта (как в ТЗ);
## 3D-спавнер переводит их в метры через sprite_pixel_size.

enum Mode { NORMAL, SURVIVAL }

@export var mode: Mode = Mode.NORMAL

@export_group("Состав и лимиты")
@export var types: Array[CrowdType] = []
@export var level_weights: Array[CrowdLevelWeights] = []
## id типа -> максимум одновременно в вагоне.
@export var type_caps: Dictionary = {}
@export var loud_types: PackedStringArray = PackedStringArray()
@export var loud_cap: int = 20
@export var max_npcs: int = 64
@export var secret_reserve: int = 10

@export_group("Обычная поездка")
@export var start_count_min: int = 8
@export var start_count_max: int = 10
## Прирост цели населения на каждой станции: target = start_min + growth * level.
@export var population_growth_per_level: int = 8
## Необязательная явная кривая по уровням. Пусто — считается из прироста выше.
@export var population_targets: PackedInt32Array = PackedInt32Array()
@export var exits_min: int = 2
@export var exits_max: int = 4
@export var entries_extra_min: int = 3
@export var entries_extra_max: int = 4
## 1.0 + growth * level; у выживания growth = 0.05.
@export var damage_growth_per_level: float = 0.08
@export var station_stop_seconds: float = 5.0
## Перегон между станциями — случайный интервал 1–2 минуты.
@export var travel_time_min: float = 60.0
@export var travel_time_max: float = 120.0

@export_group("Появление и движение")
## R_safe в пикселях спрайта.
@export var safe_radius: float = 60.0
## Минимальная дистанция центров NPC в пикселях.
@export var npc_clearance: float = 14.0
@export var spawn_attempts: int = 8
@export var spawn_retry_delay: float = 0.2
@export var entry_initial_delay: float = 0.35
@export var entry_interval_min: float = 0.25
@export var entry_interval_max: float = 0.4
@export var entry_walk_min: float = 0.9
@export var entry_walk_max: float = 1.5
## Скорость шага в пикселях исходного спрайта в секунду.
@export var npc_walk_speed: float = 240.0
@export var force_fill_margin: float = 0.3

@export_group("Внешность")
@export var recent_appearance_limit: int = 8
@export var duplicate_radius: float = 80.0
@export var appearance_attempts: int = 8
@export var crowd_traits: PackedStringArray = PackedStringArray([
	"студент с рефератом",
	"тётя с пакетами",
	"курьер",
	"таксист в отгуле",
	"дядя-философ",
	"программист",
])

@export_group("Режим «Последний вагон»")
@export var survival_start_min: int = 5
@export var survival_start_max: int = 8
@export var survival_group_min: int = 2
@export var survival_group_max: int = 3
@export var survival_group_interval: float = 20.0
@export var survival_group_interval_wave3: float = 12.0
@export var survival_wave_interval: float = 40.0
@export var survival_pause_min: float = 5.0
@export var survival_pause_max: float = 8.0
@export var survival_wave_targets: PackedInt32Array = PackedInt32Array([12, 22, 34, 48, 64])
@export var survival_schoolboy_type: StringName = &"schoolboy"
@export var survival_schoolboy_wave2_multiplier: float = 2.0
@export var survival_wave4_damage_bonus: float = 0.15


func get_initial_count(rng: RandomNumberGenerator) -> int:
	if mode == Mode.SURVIVAL:
		return rng.randi_range(survival_start_min, survival_start_max)
	return rng.randi_range(start_count_min, start_count_max)


## Сколько пассажиров должно быть в вагоне на этом уровне.
## Явная кривая важнее формулы, чтобы дизайнер мог задать любой ритм.
func get_level_target(level: int) -> int:
	var safe_level := maxi(level, 0)
	if not population_targets.is_empty():
		var index := mini(safe_level, population_targets.size() - 1)
		return clampi(population_targets[index], 0, max_npcs)
	var target := start_count_min + population_growth_per_level * safe_level
	return clampi(target, 0, max_npcs)


func get_type(type_id: StringName) -> CrowdType:
	for type in types:
		if type != null and type.id == type_id:
			return type
	return null


func get_type_ids() -> Array[StringName]:
	var result: Array[StringName] = []
	for type in types:
		if type != null:
			result.append(type.id)
	return result


func empty_counts() -> Dictionary:
	var result := {}
	for type_id in get_type_ids():
		result[type_id] = 0
	return result


func weights_for_level(level: int) -> Dictionary:
	var best: CrowdLevelWeights = null
	for table in level_weights:
		if table == null:
			continue
		if table.level <= level and (best == null or table.level > best.level):
			best = table
	if best == null:
		return {}
	return best.weights


func effective_weight(type_id: StringName, weights: Dictionary, survival_wave: int) -> float:
	var value := float(weights.get(type_id, 0.0))
	if value <= 0.0:
		return 0.0
	if survival_wave == 2 and type_id == survival_schoolboy_type:
		value *= survival_schoolboy_wave2_multiplier
	return value


## Один метод масштабирования урона. Замените его, если нужна другая кривая.
func damage_mult(level: int, survival_wave: int = 0) -> float:
	var multiplier := 1.0 + damage_growth_per_level * float(maxi(level, 0))
	if mode == Mode.SURVIVAL and survival_wave >= 4:
		multiplier += survival_wave4_damage_bonus
	return multiplier


func can_accept_type(type_id: StringName, counts: Dictionary) -> bool:
	if type_id == &"crowd":
		return true
	var cap := int(type_caps.get(String(type_id), max_npcs))
	if int(counts.get(type_id, 0)) >= cap:
		return false
	if String(type_id) in loud_types:
		var loud_total := 0
		for loud_id in loud_types:
			loud_total += int(counts.get(StringName(loud_id), 0))
		if loud_total >= loud_cap:
			return false
	return true


## Взвешенный выбор; при превышении лимита тип заменяется Толпой.
func pick_type(rng: RandomNumberGenerator, level: int, counts: Dictionary, survival_wave: int = 0) -> StringName:
	var weights := weights_for_level(level)
	var total_weight := 0.0
	for key in weights:
		total_weight += effective_weight(StringName(key), weights, survival_wave)
	if total_weight <= 0.0:
		return &"crowd"
	var roll := rng.randf() * total_weight
	var chosen: StringName = &"crowd"
	for key in weights:
		var type_id := StringName(key)
		var weight := effective_weight(type_id, weights, survival_wave)
		if roll < weight:
			chosen = type_id
			break
		roll -= weight
	if not can_accept_type(chosen, counts):
		return &"crowd"
	return chosen


## Сколько выйдет и сколько зайдёт. Входы добивают состав до цели уровня,
## поэтому на каждой станции пассажиров становится заметно больше.
func plan_stop(total: int, level: int, rng: RandomNumberGenerator) -> Dictionary:
	var exits := mini(rng.randi_range(exits_min, exits_max), total)
	var after_exit := total - exits
	var target := get_level_target(level)
	var room := maxi(max_npcs - after_exit, 0)
	var entries := mini(maxi(target - after_exit, 0), room)
	return {
		"exits": exits,
		"entries": entries,
		"entries_planned": entries,
		"level": level,
		"target": target,
	}


func get_entry_interval(rng: RandomNumberGenerator) -> float:
	return rng.randf_range(entry_interval_min, entry_interval_max)


func get_entrance_duration(rng: RandomNumberGenerator) -> float:
	return rng.randf_range(entry_walk_min, entry_walk_max)


func get_travel_duration(rng: RandomNumberGenerator) -> float:
	var lo := minf(travel_time_min, travel_time_max)
	var hi := maxf(travel_time_min, travel_time_max)
	return rng.randf_range(lo, hi)


func get_force_fill_time() -> float:
	return maxf(station_stop_seconds - force_fill_margin, 0.0)


func get_wave_target(wave: int) -> int:
	if survival_wave_targets.is_empty():
		return max_npcs
	var index := clampi(wave - 1, 0, survival_wave_targets.size() - 1)
	return mini(survival_wave_targets[index], max_npcs)


func get_survival_group_count(rng: RandomNumberGenerator) -> int:
	return rng.randi_range(survival_group_min, survival_group_max)


func get_survival_pause(rng: RandomNumberGenerator) -> float:
	return rng.randf_range(survival_pause_min, survival_pause_max)


func get_survival_group_interval(wave: int) -> float:
	return survival_group_interval_wave3 if wave >= 3 else survival_group_interval


func get_wave_count() -> int:
	return maxi(survival_wave_targets.size(), 1)
