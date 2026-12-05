extends SceneTree
## Run with a separate XDG_DATA_HOME and --headless --script tools/check_algorithm_scenarios.gd.

const Stats := preload("res://survival/player_stats.gd")
const Passenger := preload("res://crowd/scenes/NPC.tscn")

var _failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, description: String) -> void:
	print("OK   " if ok else "FAIL ", description)
	if not ok:
		_failures += 1


func _run() -> void:
	SaveGame.story_set("algorithm_greeted", true)
	change_scene_to_file("res://game.tscn")
	await scene_changed
	var game = current_scene
	game.set_process(false)
	game.ride.process_mode = Node.PROCESS_MODE_DISABLED
	var scenarios = game.algorithm_scenarios
	var stats: Stats = game.player_stats
	stats.end_intro_composure()
	var train: Node3D = game.train
	var camera: Camera3D = game.camera
	var hud = game.survival_hud
	var player: StudentActor = game.student

	root.get_node("Dialogue")._advance_train_dialogue(15.0, true)
	game._begin_link(game.ride.get_next_level(), 60.0)
	scenarios.step(0.05)
	var first_light := float(train._spots[0].light_energy)
	var first_shake := camera.h_offset
	scenarios.step(0.4)
	_expect(scenarios._task.kind == "quake" and hud._scenario_panel.visible,
		"Начало перегона объявляет землетрясение и показывает задание")
	_expect(not is_equal_approx(train._spots[0].light_energy, first_light)
		and not is_equal_approx(camera.h_offset, first_shake), "Толчки двигают камеру, лампы мигают")
	player._sit_phase = StudentActor.SitPhase.SEATED
	scenarios.advance_leg(1.0, true)
	player._sit_phase = StudentActor.SitPhase.STANDING
	scenarios.advance_leg(15.0, true)
	scenarios.step(0.2)
	_expect(scenarios._penalty_tier == 1 and camera.h_offset == 0.0 and hud._scenario_darkness > 0.0,
		"Короткое укрытие спасает жизнь, но провал задания включает аварийный свет")
	stats.headphones.worn = false
	scenarios.step(3.0)
	_expect(stats.nerves == 98.0, "Аварийный шум наносит урон")
	game._finish_link()
	_expect(stats.balance == 90 and scenarios._failed_in_a_row == 1,
		"Награда за прибытие есть, штраф за сценарий применяется один раз")
	scenarios.step(20.0)
	_expect(scenarios._penalty_tier == 0 and is_equal_approx(train._spots[0].light_energy, 0.86),
		"После помехи освещение восстанавливается")

	scenarios.begin_leg(60.0)
	var before_rush := stats.nerves
	scenarios.advance_leg(2.0, true)
	_expect(scenarios._task.kind == "rush_hour" and stats.nerves < before_rush,
		"Час пик добавляет реальный шум от пассажиров")
	stats.take_damage(50.0)
	scenarios.finish_leg()
	_expect(scenarios._penalty_tier == 2, "Второй провал включает разряд наушников")
	scenarios.step(5.0)
	_expect(stats.headphones.charge == 90.0, "Помеха расходует заряд")
	scenarios.begin_leg(60.0)
	player.sprint_used.emit()
	scenarios.advance_leg(0.1, true)
	_expect(scenarios._penalty_tier == 3 and stats.scenario_damage_multiplier == 1.5,
		"Рывок нарушает условие и включает красный уровень")
	var before_red := stats.nerves
	stats.take_damage(4.0)
	_expect(is_equal_approx(before_red - stats.nerves, 6.0), "Красный уровень увеличивает урон на 50%")
	var saved: Dictionary = scenarios.checkpoint()
	scenarios.finish_leg()
	scenarios.stop()
	scenarios.restore_checkpoint(saved)
	_expect(scenarios._penalty_tier == 3 and stats.scenario_damage_multiplier == 1.5,
		"Сохранение восстанавливает действующую помеху")
	scenarios.step(20.0)
	_expect(stats.scenario_damage_multiplier == 1.0, "Множитель сбрасывается по окончании помехи")

	stats.restore_nerves(100.0)
	stats.headphones.worn = true
	scenarios.begin_leg(60.0)
	scenarios.advance_leg(5.01, true)
	scenarios.step(0.02)
	_expect(scenarios._task.kind == "blackout" and scenarios._fulfilled and hud._scenario_darkness > 0.0,
		"В темноте заряженные наушники засчитывают время")
	scenarios.finish_leg()
	_expect(stats.balance == 115 and scenarios._failed_in_a_row == 0,
		"Успех начисляет 25 ₸ и сбрасывает усиление помех")

	await _check_seat_and_contact(game, scenarios)
	scenarios._cursor = 6
	stats.take_damage(85.0)
	scenarios.begin_leg(60.0)
	_expect(scenarios._task.kind == "last_chance", "Последний шанс доступен при низких нервах")
	scenarios.finish_leg()
	_expect(stats.balance == 165, "Финиш внутри диапазона даёт награду Последнего шанса")
	stats.restore_nerves(100.0)
	scenarios.begin_leg(60.0)
	scenarios.finish_leg()
	_expect(stats.balance == 195, "Железные нервы дают награду за высокий запас")
	_expect(scenarios.request_quake(), "Предупреждение Алгоритма ставит землетрясение в очередь")
	scenarios.begin_leg(60.0)
	player._sit_phase = StudentActor.SitPhase.SEATED
	scenarios.advance_leg(3.01, true)
	scenarios.finish_leg()
	_expect(stats.balance == 220 and not scenarios._queued_quake, "Три секунды на сиденье дают награду")

	player._sit_phase = StudentActor.SitPhase.STANDING
	stats.begin_leg()
	stats.talisman_active = true
	stats.headphones.worn = true
	stats.headphones.set_charge(100.0)
	scenarios.request_quake()
	scenarios.begin_leg(60.0)
	scenarios.advance_leg(15.9, true)
	_expect(not stats.defeated and stats.nerves == 100.0, "До конца толчков игрок может успеть сесть")
	scenarios.advance_leg(0.11, true)
	_expect(stats.nerves == 0.0 and stats.defeated and paused and not player.is_physics_processing(),
		"Если не сесть, землетрясение отнимает все нервы даже с талисманом и наушниками")
	await create_timer(1.3).timeout
	var comment := game.game_over.find_child("AlgorithmComment", true, false) as Label
	_expect(comment != null and comment.text.contains("Ха-ха"), "Алгоритм насмехается на экране проигрыша")
	paused = false
	current_scene.queue_free()
	await create_timer(0.5).timeout
	quit(_failures)


func _check_seat_and_contact(game: Node, scenarios: Node) -> void:
	var spawner: CrowdSpawner = game.crowd_spawner
	var player: StudentActor = game.student
	spawner.end_ride()
	var seat: Dictionary = game._seats[0]
	var stand: Vector3 = seat.stand
	player.global_position = stand
	var npc: CrowdNPC = Passenger.instantiate()
	spawner._npc_layer.add_child(npc)
	npc.global_position = stand + Vector3(0.0, 0.0, 1.5)
	npc.npc_id = 100001
	npc.npc_type = &"babushka"
	npc.ride_passenger = true
	npc.configure_ambient(player, -40.0, 40.0, [], spawner._seat_claims,
		-0.4, 0.35, 1.10)
	npc.activate()
	npc._ambient_time = INF
	spawner._active.append(npc)
	scenarios.begin_leg(60.0)
	_expect(scenarios._task.kind == "yield_seat", "Есть адресат для задания уступить место")
	game._toggle_sit()
	for frame in 140:
		if player.is_seated():
			break
		await physics_frame
	_expect(player.is_seated() and scenarios.can_offer_seat(game._occupied_seat),
		"F садит игрока и позволяет предложить место бабушке")
	game._toggle_sit()
	for frame in 240:
		if npc.is_seated():
			break
		await physics_frame
	scenarios.advance_leg(0.2, true)
	_expect(npc.is_seated() and scenarios._fulfilled, "Бабушка дошла до уступленного места и села")
	scenarios.finish_leg()
	player.global_position = Vector3(0.0, 1.15, 30.0)
	await physics_frame
	await physics_frame
	scenarios.begin_leg(60.0)
	_expect(scenarios._task.kind == "no_contact", "Начинается задание без контактов")
	npc.global_position = player.global_position
	for frame in 4:
		await physics_frame
	scenarios.advance_leg(0.2, true)
	_expect(scenarios._broken and scenarios._penalty_tier == 1, "Контакт фиксируется коллизией пассажира")
	scenarios.finish_leg()
	scenarios.stop()
