extends SceneTree
## Симулятор без рендера: 100 обычных поездок.
## Запуск: godot --headless --path . -s res://crowd/tools/crowd_simulation.gd

const TRIPS := 100
const STATIONS := 8
const NORMAL_PATH := "res://crowd/resources/crowds/normal_ride.tres"
const SURVIVAL_PATH := "res://crowd/resources/crowds/survival.tres"


func _initialize() -> void:
	var profile: CrowdProfile = load(NORMAL_PATH)
	var survival: CrowdProfile = load(SURVIVAL_PATH)
	if profile == null:
		push_error("Не загружен normal_ride.tres")
		quit(1)
		return

	var min_total: Array[int] = []
	var max_total: Array[int] = []
	var sum_total: Array[int] = []
	var type_sum: Array[Dictionary] = []
	var final_type_sum: Dictionary = {}
	var spawned_by_type: Dictionary = {}
	var total_count: Array[int] = []
	for index in STATIONS:
		min_total.append(9999)
		max_total.append(0)
		sum_total.append(0)
		total_count.append(0)
		var sums := {}
		for type in profile.types:
			sums[type.id] = 0
		type_sum.append(sums)
	for type in profile.types:
		final_type_sum[type.id] = 0
		spawned_by_type[type.id] = 0

	var violations := 0
	var cap_hits_6 := 0
	var cap_hits_7 := 0
	var gain_min := 999
	var gain_max := -1
	var gain_count := 0

	for trip in TRIPS:
		var rng := RandomNumberGenerator.new()
		rng.seed = 700000 + trip * 7919
		var counts := profile.empty_counts()
		var total := 0
		var initial := profile.get_initial_count(rng)
		for index in initial:
			var type_id := profile.pick_type(rng, 0, counts)
			counts[type_id] = int(counts.get(type_id, 0)) + 1
			spawned_by_type[type_id] = int(spawned_by_type.get(type_id, 0)) + 1
			total += 1
		_record(0, total, counts, min_total, max_total, sum_total, total_count, type_sum)

		for level in range(1, STATIONS):
			var before := total
			var plan := profile.plan_stop(total, level, rng)
			var exits: int = int(plan["exits"])
			for index in exits:
				var removed := _remove_random_type(counts, rng)
				if removed != StringName(""):
					total -= 1
			var entries: int = int(plan["entries"])
			for index in entries:
				var type_id := profile.pick_type(rng, level, counts)
				counts[type_id] = int(counts.get(type_id, 0)) + 1
				spawned_by_type[type_id] = int(spawned_by_type.get(type_id, 0)) + 1
				total += 1

			if total > profile.max_npcs:
				violations += 1
			violations += _cap_violations(profile, counts)
			if total < profile.max_npcs:
				var gain := total - before
				gain_min = mini(gain_min, gain)
				gain_max = maxi(gain_max, gain)
				gain_count += 1
			if level == 6 and total == profile.max_npcs:
				cap_hits_6 += 1
			if level == 7 and total == profile.max_npcs:
				cap_hits_7 += 1
			_record(level, total, counts, min_total, max_total, sum_total, total_count, type_sum)

		for type in profile.types:
			final_type_sum[type.id] = int(final_type_sum.get(type.id, 0)) + int(counts.get(type.id, 0))

	print("=== Симуляция %d поездок (без рендера) ===" % TRIPS)
	print("станция | total min/max/avg | среднее по типам")
	for station in STATIONS:
		var average := float(sum_total[station]) / float(maxi(total_count[station], 1))
		var parts := PackedStringArray()
		for type in profile.types:
			var type_average := float(type_sum[station][type.id]) / float(maxi(total_count[station], 1))
			parts.append("%s %.2f" % [type.display_name, type_average])
		print("%d | %d/%d/%.2f | %s" % [
			station, min_total[station], max_total[station], average, "  ".join(parts),
		])
	print("")
	print("Всего появилось по типам: %s" % str(spawned_by_type))
	print("В вагоне на станции 7 в среднем: %s" % _averages(profile, final_type_sum, TRIPS))
	print("Нарушений лимитов: %d" % violations)
	print("Прирост до потолка: min %d, max %d, замеров %d" % [gain_min, gain_max, gain_count])
	print("Потолок %d достигнут: станция 6 — %d/%d поездок, станция 7 — %d/%d" % [
		profile.max_npcs, cap_hits_6, TRIPS, cap_hits_7, TRIPS,
	])
	print("")
	print("damage_mult(level):")
	for level in STATIONS:
		print("  level %d = %.2f" % [level, profile.damage_mult(level)])
	if survival != null:
		print("survival damage_mult(wave):")
		for wave in range(1, 6):
			print("  wave %d = %.2f (target %d)" % [
				wave, survival.damage_mult(wave, wave), survival.get_wave_target(wave),
			])
		print("survival: старт %d–%d, группа %d–%d каждые %.0f с, волна каждые %.0f с, пауза %.0f–%.0f с" % [
			survival.survival_start_min, survival.survival_start_max,
			survival.survival_group_min, survival.survival_group_max,
			survival.survival_group_interval, survival.survival_wave_interval,
			survival.survival_pause_min, survival.survival_pause_max,
		])
	quit()


func _record(
	station: int, total: int, counts: Dictionary,
	min_total: Array[int], max_total: Array[int], sum_total: Array[int],
	total_count: Array[int], type_sum: Array[Dictionary]
) -> void:
	min_total[station] = mini(min_total[station], total)
	max_total[station] = maxi(max_total[station], total)
	sum_total[station] += total
	total_count[station] += 1
	for type_key in counts:
		var type_id := StringName(type_key)
		type_sum[station][type_id] = int(type_sum[station].get(type_id, 0)) + int(counts[type_id])


func _remove_random_type(counts: Dictionary, rng: RandomNumberGenerator) -> StringName:
	var total := 0
	for type_id in counts:
		total += int(counts[type_id])
	if total <= 0:
		return StringName("")
	var roll := rng.randi_range(1, total)
	for type_key in counts:
		var type_id := StringName(type_key)
		var count := int(counts[type_id])
		if roll <= count:
			counts[type_id] = count - 1
			return type_id
		roll -= count
	return StringName("")


func _cap_violations(profile: CrowdProfile, counts: Dictionary) -> int:
	var violations := 0
	for type_key in profile.type_caps:
		var type_id := StringName(type_key)
		var cap := int(profile.type_caps[type_key])
		if int(counts.get(type_id, 0)) > cap:
			violations += 1
	var loud := 0
	for loud_key in profile.loud_types:
		loud += int(counts.get(StringName(loud_key), 0))
	if loud > profile.loud_cap:
		violations += 1
	return violations


func _averages(profile: CrowdProfile, totals: Dictionary, trips: int) -> String:
	var parts := PackedStringArray()
	for type in profile.types:
		parts.append("%s %.2f" % [type.display_name, float(totals.get(type.id, 0)) / float(trips)])
	return "  ".join(parts)
