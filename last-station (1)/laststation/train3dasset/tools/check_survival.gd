extends SceneTree
## Run with godot --headless --path . --script tools/check_survival.gd.
## Use a separate XDG_DATA_HOME because this test exercises saving and restart.

const Stats := preload("res://survival/player_stats.gd")
const Damage := preload("res://survival/damage_system.gd")

var _failed := 0


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, description: String) -> void:
	print("OK   " if ok else "FAIL ", description)
	if not ok:
		_failed += 1


func _run() -> void:
	SaveGame.story_set("algorithm_greeted", true)
	change_scene_to_file("res://game.tscn")
	await scene_changed
	var game = current_scene
	game.set_process(false)
	var stats: Stats = game.player_stats
	stats.end_intro_composure()
	var damage: Damage = game.damage_system
	var headphones := stats.headphones
	var hud = game.survival_hud
	damage.random_chance = 0.0
	damage.reset_phase()
	_expect(stats.nerves == 100.0 and headphones.charge == 100.0 and stats.balance == 60,
		"Начальные нервы, заряд и баланс")

	await _check_instrument_hud(game, hud, stats)
	_check_dizziness(hud, stats)
	_check_headphone_recovery(stats)
	await _check_platform_power_banks(game)
	_check_passenger_sources(game, damage)
	damage.random_chance = 1.0
	damage.reset_phase()
	headphones.worn = false
	damage.step(damage.random_delay, game.student.global_position, null, Callable())
	damage.step(1.0, game.student.global_position, null, Callable())
	_expect(stats.nerves == 96.0, "Случайный шум срабатывает один раз за фазу")
	stats.restore_nerves(100.0)
	headphones.worn = true
	damage.random_chance = 0.0
	damage.reset_phase()

	damage.station_hazard()
	damage.station_hazard()
	_expect(stats.nerves == 94.0, "Опасное закрытие дверей наносит урон однократно")
	stats.restore_nerves(100.0)
	for sample in [[75.0, "#79dfc6"], [60.0, "#f5d46c"], [30.0, "#f39b52"], [5.0, "#f06463"]]:
		stats.take_damage(100.0 - sample[0])
		_expect(hud._fill.bg_color == Color(sample[1]), "Цвет шкалы при %d нервах" % sample[0])
		stats.restore_nerves(100.0)

	damage.start_event(&"impact", 10.0, false)
	damage.start_event(&"impact", 10.0, false)
	_expect(stats.nerves == 90.0 and headphones.charge == 100.0, "Мгновенный урон без дубля")
	damage.start_event(&"pulses", 3.0, false, Damage.Mode.PERIODIC, 2.0, 0.5)
	damage._advance_effects(0.49)
	_expect(stats.nerves == 90.0, "Периодический урон ждёт первого интервала")
	damage.start_event(&"pulses", 3.0, false, Damage.Mode.PERIODIC, 2.0, 0.5)
	damage._advance_effects(0.76)
	_expect(stats.nerves == 84.0, "Два тика при неравномерном шаге времени")
	damage._advance_effects(4.0)
	_expect(stats.nerves == 78.0 and damage._effects.is_empty(),
		"Ровно четыре тика, без продления при повторном запуске")
	damage.start_event(&"exposure", 5.0, false, Damage.Mode.CONTINUOUS, 1.0)
	damage._advance_effects(0.4)
	_expect(stats.nerves == 76.0, "Продолжительный урон пропорционален времени")
	damage._advance_effects(2.0)
	_expect(stats.nerves == 73.0 and damage._effects.is_empty(), "Продолжительный эффект завершён")
	damage.station_whistle()
	damage.station_whistle()
	_expect(is_equal_approx(stats.nerves, 70.75) and is_equal_approx(headphones.charge, 96.5),
		"Наушники смягчают шум свистка и тратят заряд, свисток без дублей")

	headphones.set_charge(0.7)
	stats.take_damage(2.0, true)
	_expect(is_equal_approx(stats.nerves, 69.30) and headphones.charge == 0.0,
		"Остаток заряда покрывает только часть шума")
	stats.take_damage(5.0, true)
	_expect(is_equal_approx(stats.nerves, 64.30), "На 0% защита отключена")
	headphones.set_charge(65.0)
	headphones.worn = false
	stats.take_damage(4.0, true)
	headphones.drain_while_worn(1.0)
	_expect(is_equal_approx(stats.nerves, 60.30) and headphones.charge == 65.0,
		"Снятые наушники не защищают и не расходуют заряд")
	headphones.worn = true
	headphones.drain_while_worn(1.0)
	_expect(is_equal_approx(headphones.charge, 64.7), "Заряд расходуется во время ношения")

	game._purchase_lot(&"chocolate")
	_expect(is_equal_approx(stats.nerves, 85.30) and stats.balance == 30,
		"Шоколадка даёт +25 нервов за 30 ₸")
	game._purchase_lot(&"power_bank")
	_expect(is_equal_approx(headphones.charge, 64.7) and stats.balance == 30,
		"Покупка отклоняется при нехватке денег")
	stats.restore_nerves(999)
	_expect(stats.nerves == 100.0, "Нервы ограничены сотней")
	game._purchase_lot(&"chocolate")
	_expect(stats.balance == 30, "Бесполезная покупка не списывает деньги")
	stats.begin_leg()
	stats.finish_leg()
	game._purchase_lot(&"power_bank")
	_expect(headphones.charge == 100.0 and stats.balance == 20, "Повербанк за 40 ₸, заряд ограничен")
	headphones.set_charge(35.0)
	stats.begin_leg()
	stats.finish_leg()
	game._purchase_lot(&"power_bank")
	_expect(headphones.charge == 85.0 and stats.balance == 10, "Повербанк восстанавливает +50%")

	stats.restore_checkpoint({"balance": 60, "nerves": 100.0, "charge": 100.0, "waiting_for_elder": false})
	game._purchase_lot(&"talisman")
	stats.take_damage(10.0)
	_expect(stats.talisman_active and stats.nerves == 90.0 and stats.balance == 0,
		"Талисман за 60 ₸ зарезервирован на перегон и не защищает на платформе")
	game._save_checkpoint()
	stats.restore_checkpoint(SaveGame.read_latest().get("survival", {}))
	_expect(stats.talisman_active and stats.nerves == 90.0 and stats.balance == 0,
		"Контрольная точка сохраняет нервы, заряд, баланс и талисман")
	var ride = game.ride
	game._begin_link(ride.get_next_level(), 60.0)
	stats.take_damage(10.0)
	_expect(stats.on_leg and stats.talisman_active and stats.nerves == 83.0,
		"В рейсе талисман снижает урон на 30% и не сбрасывается от удара")
	stats.balance = 60
	game._purchase_lot(&"talisman")
	_expect(stats.balance == 60, "Повторная покупка не продлевает талисман")
	damage.step(33.1, game.student.global_position, null, Callable())
	damage._advance_effects(4.0)
	_expect(is_equal_approx(stats.nerves, 80.2), "Периодический урон в тоннеле проходит через талисман")
	game._finish_link()
	game._finish_link()
	_expect(not stats.talisman_active and not stats.on_leg and stats.balance == 90,
		"После прибытия защита снята и награда начислена однократно")

	game.take_damage(1000.0)
	game.take_damage(1000.0)
	stats.restore_nerves(25.0)
	_expect(stats.nerves == 0.0 and stats.defeated and paused and not game.student.is_physics_processing(),
		"На нуле движение остановлено, восстановление заблокировано")
	await create_timer(1.30).timeout
	_expect(game.game_over.get_child_count() == 2 and game.game_over._ready_to_restart,
		"Один экран проигрыша после перехода")
	_expect(hud._bar.value < 0.1 and hud._collapse == 1.0, "HUD доходит до нуля, эффект срыва завершён")
	var restart_key := InputEventKey.new()
	restart_key.physical_keycode = KEY_R
	restart_key.pressed = true
	game.game_over._input(restart_key)
	await scene_changed
	_expect(not paused and current_scene.player_stats.nerves == 100.0
		and current_scene.player_stats.headphones.charge == 100.0,
		"Кнопка перезапуска загружает новый забег")
	current_scene.queue_free()
	await create_timer(0.4).timeout
	quit(_failed)


func _check_instrument_hud(game: Node, hud: Control, stats: Stats) -> void:
	await process_frame
	await process_frame
	var label: Label = game.get_node("CrowdHUD/CrowdInfo")
	_expect(not label.text.contains(game.ride.get_station_name()),
		"Название станции не выводится в правом верхнем углу")
	_expect(hud._bar.size.x > 200.0 and hud._bar.size.y == 12.0
		and hud._bar.get_parent().get_child(2).size.y == 12.0,
		"Шкала нервов и пороговые отметки занимают всю высоту полосы")
	stats.take_damage(20.0)
	hud._process(0.25)
	_expect(hud._nerve_trail.value > hud._bar.value and hud._bar.value < 85.0,
		"Потеря нервов остаётся видна на следе шкалы")
	stats.restore_nerves(100.0)
	stats.headphones.set_charge(35.0)
	hud._process(2.0)
	_expect(hud._charge_segments.size() == 10 and is_equal_approx(hud._charge_segments[3].value, 50.0)
		and hud._charge_segments[4].value < 0.01 and hud._charge.text == "35%",
		"Сегменты батареи показывают полный и частичный заряд")
	stats.headphones.set_charge(10.0)
	hud._process(2.0)
	_expect(hud._charge_status.text.contains("Мало заряда"), "HUD предупреждает о низком заряде")
	stats.headphones.set_charge(0.0)
	hud._process(2.0)
	_expect(hud._charge.text == "0%" and hud._charge_status.text.contains("Разряжены"),
		"Нулевой заряд виден и числом, и по состоянию")
	stats.headphones.set_charge(100.0)
	hud._process(0.1)
	_expect(hud._charge_status.text == "Заряд пополнен", "Повербанк подсвечивает пополнение заряда")
	hud._process(2.0)


func _check_dizziness(hud: Control, stats: Stats) -> void:
	stats.take_damage(69.0)
	hud._process(0.25)
	_expect(hud._dizziness == 0.0, "Особый эффект не включается при 31 нерве")
	stats.take_damage(1.0)
	hud._process(0.25)
	var at_threshold: float = hud._dizziness
	_expect(at_threshold > 0.0 and at_threshold < 0.55 and hud._screen.visible
		and is_equal_approx(hud._material.get_shader_parameter(&"dizziness"), at_threshold),
		"При 30 нервах затемнение включается плавно")
	_expect(absf(hud._camera.rotation_degrees.z) > hud.max_camera_roll_degrees * 0.25,
		"При 30 нервах камера покачивается")
	stats.take_damage(20.0)
	hud._process(0.5)
	_expect(hud._dizziness > at_threshold, "Головокружение усиливается ниже порога")
	stats.restore_nerves(100.0)
	hud._process(2.5)
	_expect(hud._dizziness < 0.002, "При восстановлении нервов головокружение проходит")


func _check_headphone_recovery(stats: Stats) -> void:
	var headphones := stats.headphones
	stats.take_damage(10.0)
	stats.update_headphones(2.0)
	_expect(is_equal_approx(stats.nerves, 90.9) and is_equal_approx(headphones.charge, 99.4),
		"Надетые наушники восстанавливают 0,45 нерва в секунду")
	headphones.worn = false
	stats.update_headphones(5.0)
	_expect(is_equal_approx(stats.nerves, 90.9), "Снятые наушники не восстанавливают нервы")
	headphones.worn = true
	headphones.set_charge(0.15)
	stats.update_headphones(2.0)
	_expect(is_equal_approx(stats.nerves, 91.125) and headphones.charge == 0.0,
		"Восстановление действует только до разрядки")
	stats.update_headphones(5.0)
	_expect(is_equal_approx(stats.nerves, 91.125), "Разряженные наушники не лечат")
	stats.restore_nerves(100.0)
	headphones.set_charge(100.0)
	stats.update_headphones(2.0)
	_expect(stats.nerves == 100.0, "Восстановление соблюдает максимум нервов")
	headphones.set_charge(100.0)


func _check_platform_power_banks(game: Node) -> void:
	await physics_frame
	await physics_frame
	var banks = game.platform_power_banks
	var stats: Stats = game.player_stats
	_expect(banks._markers.size() == 3, "На платформе появились три повербанка")
	if banks._markers.is_empty():
		return
	var position: Vector3 = banks._markers[0].global_position
	var origin: Vector3 = game.student.global_position
	var interact := InputEventKey.new()
	interact.physical_keycode = KEY_E
	interact.pressed = true
	game.student.global_position = position
	_expect(not banks.collect(position, stats) and banks._markers.size() == 3,
		"Повербанк остаётся на месте при полном заряде")
	stats.headphones.set_charge(20.0)
	game._unhandled_input(interact)
	_expect(stats.headphones.charge == 70.0 and stats.balance == 60 and banks._markers.size() == 2,
		"E подбирает повербанк и восстанавливает 50% без списания денег")
	game._unhandled_input(interact)
	_expect(stats.headphones.charge == 70.0 and banks._markers.size() == 2,
		"Подобранный повербанк нельзя использовать повторно")
	game._save_checkpoint()
	var saved: Dictionary = SaveGame.read_latest().get("platform_power_banks", {})
	_expect(saved.has(0) and saved[0].size() == 2,
		"Позиции оставшихся повербанков сохраняются")
	_expect(banks._train_markers.size() == 2, "Два повербанка появились в проходах вагонов")
	if not banks._train_markers.is_empty():
		var marker: Node3D = banks._train_markers[0]
		var icon := marker.get_node_or_null("PickupIcon") as Sprite3D
		_expect(marker.get_parent() == game.train and icon != null
			and icon.texture.get_size() == Vector2(11, 14)
			and icon.texture_filter == BaseMaterial3D.TEXTURE_FILTER_NEAREST,
			"Пиксельная метка висит над предметом в вагоне и движется вместе с поездом")
		game.student.global_position = marker.global_position
		stats.headphones.set_charge(15.0)
		game._update_hud()
		_expect(game.prompt_label.text.contains("зарядить наушники"), "Внутри вагона появляется подсказка E")
		game._unhandled_input(interact)
		_expect(stats.headphones.charge == 65.0 and banks._train_markers.size() == 1
			and not marker.visible, "Подбор в вагоне убирает метку и восстанавливает заряд")
		game._save_checkpoint()
		saved = SaveGame.read_latest().get("platform_power_banks", {})
		_expect(saved.has("train") and saved["train"].size() == 1,
			"Подобранный в вагоне повербанк сохраняется как использованный")
	game.student.global_position = origin
	stats.headphones.set_charge(100.0)


func _check_passenger_sources(game: Node, damage: Damage) -> void:
	var stats: Stats = game.player_stats
	var spawner: CrowdSpawner = game.crowd_spawner
	var passengers := spawner.active_npcs()
	_expect(passengers.size() >= 3, "Игровая сцена создала пассажиров")
	if passengers.size() < 3:
		return
	var types: Array[StringName] = [&"schoolboy", &"baby", &"babushka"]
	var saved: Array[Dictionary] = []
	var position: Vector3 = game.student.global_position
	for index in types.size():
		var npc: CrowdNPC = passengers[index]
		saved.append({"position": npc.global_position, "type": npc.npc_type})
		npc.global_position = position
		npc.npc_type = types[index]
	stats.headphones.worn = false
	damage._sample_passengers(position, spawner, game._is_inside_carriage)
	var after_angry: float = stats.nerves
	_expect(after_angry < 100.0 and damage._seen.has(&"angry_passenger"),
		"Возмущённый пассажир наносит мгновенный урон рядом с игроком")
	_expect(damage._effects.has(&"loud_passenger") and damage._effects.has(&"crying_child")
		and damage._effects.has(&"crowd_noise"), "Громкий пассажир, ребёнок и толпа запускают эффекты")
	damage._sample_passengers(position, spawner, game._is_inside_carriage)
	_expect(stats.nerves == after_angry, "Повторный опрос толпы не дублирует мгновенный урон")
	damage._advance_effects(2.0)
	_expect(stats.nerves < after_angry, "Опрос толпы приводит к периодическому и длительному урону")
	for index in types.size():
		var npc: CrowdNPC = passengers[index]
		npc.global_position = saved[index].position
		npc.npc_type = saved[index].type
	stats.restore_nerves(100.0)
	stats.headphones.worn = true
