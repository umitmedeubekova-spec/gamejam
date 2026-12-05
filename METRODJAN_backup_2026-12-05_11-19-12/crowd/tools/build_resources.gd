extends SceneTree
## Создаёт ресурсы типов, станций и профилей для 3D-пассажиров.
## Запуск: godot --headless --path . -s res://crowd/tools/build_resources.gd

const TYPE_DIR := "res://crowd/resources/npc_types/"
const CROWD_DIR := "res://crowd/resources/crowds/"
const STATION_DIR := "res://crowd/resources/stations/"


func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TYPE_DIR))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(CROWD_DIR))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(STATION_DIR))

	var crowd := _make_type(&"crowd", "Толпа", &"crowd", 10.0, 90.0, 1.0, 17, 100, 100)
	var babushka := _make_type(&"babushka", "Бабушка", &"babushka", 14.0, 72.0, 1.2, 10, 20, 20)
	var schoolboy := _make_type(&"schoolboy", "Школьник с колонкой", &"schoolboy", 8.0, 120.0, 1.0, 10, 20, 20)
	var baby := _make_type(&"baby", "Плачущий малыш", &"baby", 5.0, 100.0, 0.8, 10, 20, 20)
	var couple := _make_type(&"couple", "Влюблённые", &"couple", 12.0, 65.0, 1.2, 10, 20, 20)
	for type in [crowd, babushka, schoolboy, baby, couple]:
		ResourceSaver.save(type, TYPE_DIR + String(type.id) + ".tres")
		print("saved ", TYPE_DIR + String(type.id) + ".tres")

	var types: Array[CrowdType] = [crowd, babushka, schoolboy, baby, couple]
	var route := _make_route()
	ResourceSaver.save(route, STATION_DIR + "almaty_route.tres")

	var level_weights := _make_level_weights()
	var normal := _make_profile(CrowdProfile.Mode.NORMAL, types, level_weights, 0.08, 24, 28)
	ResourceSaver.save(normal, CROWD_DIR + "normal_ride.tres")
	var survival := _make_profile(CrowdProfile.Mode.SURVIVAL, types, level_weights, 0.05, 5, 8)
	ResourceSaver.save(survival, CROWD_DIR + "survival.tres")
	print("saved profiles")
	quit()


func _make_type(
	id: StringName, display_name: String, model_id: StringName,
	damage: float, aura_radius: float, aura_dps: float,
	skin: int, upper: int, lower: int
) -> CrowdType:
	var type := CrowdType.new()
	type.id = id
	type.display_name = display_name
	type.generator_model_id = model_id
	type.base_damage = damage
	type.aura_radius = aura_radius
	type.aura_damage_per_second = aura_dps
	type.skin_variants = skin
	type.upper_variants = upper
	type.lower_variants = lower
	return type


func _make_route() -> RouteData:
	var route := RouteData.new()
	# Полная линия А: Райымбек батыра → Қалқаман. Порядок совпадает с
	# папкой station/ и с тем, как поезд едет по маршруту.
	var entries := [
		["raiymbek_batyr", "Райымбек батыра"],
		["zhibek_zholy", "Жибек жолы"],
		["almaly", "Алмалы"],
		["abay", "Абая"],
		["baiqonyr", "Байконыр"],
		["auezov", "Театр имени М. Ауэзова"],
		["alatau", "Алатау"],
		["sairan", "Сайран"],
		["moskva", "Москва"],
		["saryarqa", "Сарыарка"],
		["bauyrjan_momyshuly", "Бауыржан Момышулы"],
		["qalqaman", "Калкаман"],
	]
	var stations: Array[StationData] = []
	for entry in entries:
		var station := StationData.new()
		station.station_id = StringName(entry[0])
		station.display_name = String(entry[1])
		stations.append(station)
	route.stations = stations
	return route


func _make_level_weights() -> Array[CrowdLevelWeights]:
	var result: Array[CrowdLevelWeights] = []
	var level0 := CrowdLevelWeights.new()
	level0.level = 0
	level0.weights = {"crowd": 70.0, "babushka": 30.0}
	var level1 := CrowdLevelWeights.new()
	level1.level = 1
	level1.weights = {"crowd": 60.0, "babushka": 20.0, "schoolboy": 20.0}
	var level2 := CrowdLevelWeights.new()
	level2.level = 2
	level2.weights = {"crowd": 50.0, "babushka": 15.0, "schoolboy": 20.0, "baby": 15.0}
	var level3 := CrowdLevelWeights.new()
	level3.level = 3
	level3.weights = {"crowd": 45.0, "babushka": 15.0, "schoolboy": 15.0, "baby": 15.0, "couple": 10.0}
	result.append(level0)
	result.append(level1)
	result.append(level2)
	result.append(level3)
	return result


func _make_profile(
	mode: CrowdProfile.Mode, types: Array[CrowdType],
	level_weights: Array[CrowdLevelWeights], growth: float, start_min: int, start_max: int
) -> CrowdProfile:
	var profile := CrowdProfile.new()
	profile.mode = mode
	profile.types = types
	profile.level_weights = level_weights
	profile.type_caps = {"schoolboy": 12, "baby": 10, "couple": 8, "babushka": 12}
	profile.loud_types = PackedStringArray(["schoolboy", "baby"])
	profile.loud_cap = 20
	profile.max_npcs = 96
	profile.secret_reserve = 10
	profile.start_count_min = start_min
	profile.start_count_max = start_max
	profile.exits_min = 2
	profile.exits_max = 4
	profile.entries_extra_min = 3
	profile.entries_extra_max = 4
	profile.population_growth_per_level = 7 if mode == CrowdProfile.Mode.NORMAL else 8
	profile.damage_growth_per_level = growth
	profile.station_stop_seconds = 5.0
	profile.travel_time_min = 60.0
	profile.travel_time_max = 120.0
	profile.safe_radius = 60.0
	profile.npc_clearance = 14.0
	profile.spawn_attempts = 8
	profile.spawn_retry_delay = 0.2
	profile.entry_initial_delay = 0.35
	profile.entry_interval_min = 0.30 if mode == CrowdProfile.Mode.NORMAL else 0.25
	profile.entry_interval_max = 0.4
	profile.entry_walk_min = 0.9
	profile.entry_walk_max = 1.5
	profile.npc_walk_speed = 240.0
	profile.force_fill_margin = 0.3
	profile.recent_appearance_limit = 8
	profile.duplicate_radius = 80.0
	profile.appearance_attempts = 8
	profile.survival_start_min = 10 if mode == CrowdProfile.Mode.SURVIVAL else 5
	profile.survival_start_max = 14 if mode == CrowdProfile.Mode.SURVIVAL else 8
	profile.survival_group_min = 2
	profile.survival_group_max = 3
	profile.survival_group_interval = 20.0
	profile.survival_group_interval_wave3 = 12.0
	profile.survival_wave_interval = 40.0
	profile.survival_pause_min = 5.0
	profile.survival_pause_max = 8.0
	if mode == CrowdProfile.Mode.SURVIVAL:
		profile.survival_wave_targets = PackedInt32Array([16, 30, 46, 64, 88])
	else:
		profile.survival_wave_targets = PackedInt32Array([8, 12, 16, 20, 25])
	profile.survival_schoolboy_type = &"schoolboy"
	profile.survival_schoolboy_wave2_multiplier = 2.0
	profile.survival_wave4_damage_bonus = 0.15
	return profile
