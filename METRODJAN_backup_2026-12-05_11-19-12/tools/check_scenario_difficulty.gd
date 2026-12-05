extends SceneTree
## Run with a separate XDG_DATA_HOME and --headless --script tools/check_scenario_difficulty.gd.

const EXPECTED := {
	"easy": {"seated": 3.0, "damage": 1.5, "penalty_seconds": 15.0, "crowd": 8},
	"medium": {"seated": 5.0, "damage": 1.65, "penalty_seconds": 18.0, "crowd": 14},
	"hard": {"seated": 7.0, "damage": 1.85, "penalty_seconds": 22.5, "crowd": 20},
}

var _failures := 0


func _initialize() -> void:
	_run.call_deferred()


func _expect(ok: bool, title: String) -> void:
	print("OK   " if ok else "FAIL ", title)
	if not ok:
		_failures += 1


func _run() -> void:
	var previous_shake := -1.0
	for mode in EXPECTED:
		SaveGame.write_new_game(mode)
		SaveGame.story_set("algorithm_greeted", true)
		SaveGame.from_pavilion = true
		SaveGame.resume_requested = true
		change_scene_to_file("res://game.tscn")
		await scene_changed
		var game = current_scene
		game.set_process(false)
		game.ride.process_mode = Node.PROCESS_MODE_DISABLED
		game.student.set_physics_process(false)
		game.student.global_position = Vector3(0.0, 1.15, 26.0)
		var scenarios = game.algorithm_scenarios
		var stats = game.player_stats
		stats.end_intro_composure()
		var expected: Dictionary = EXPECTED[mode]
		root.get_node("Dialogue")._advance_train_dialogue(15.0, true)
		game._begin_link(game.ride.get_next_level(), 60.0)
		scenarios.step(0.05)
		var shake: float = absf(game.camera.h_offset)
		_expect(scenarios._task.kind == "quake" and scenarios._task.seconds == expected.seated
			and shake > previous_shake, "%s — свой сценарий землетрясения и сила толчков" % mode)
		previous_shake = shake

		game.student._sit_phase = StudentActor.SitPhase.SEATED
		if mode == Difficulty.HARD:
			stats.headphones.worn = false
			scenarios.advance_leg(7.1, true)
			_expect(not scenarios._fulfilled, "HARD — сидеть без наушников недостаточно")
			stats.headphones.worn = true
		scenarios.advance_leg(expected.seated + 0.05, true)
		_expect(scenarios._fulfilled, "%s — условие землетрясения можно выполнить" % mode)
		game.student._sit_phase = StudentActor.SitPhase.STANDING
		game._set_hall_offset(game._link_distance)
		game._finish_link()
		scenarios.begin_leg(60.0)
		if mode == Difficulty.EASY:
			_expect(scenarios._task.kind == "rush_hour", "EASY — базовая очередь заданий")
		else:
			var distance: float = scenarios._checkpoint_distance()
			var charge: float = stats.headphones.charge
			scenarios.advance_leg(1.0, true)
			scenarios.step(0.1)
			var hard: bool = mode == Difficulty.HARD
			_expect(scenarios._task.kind == "checkpoint_run"
				and is_equal_approx(distance, 9.0 if hard else 6.0)
				and scenarios._hazard_left == (17.0 if hard else 21.0),
				"%s — отдельный переход с собственными дистанцией и таймером" % mode)
			_expect(is_equal_approx(charge - stats.headphones.charge, 0.8 if hard else 0.0)
				and game.survival_hud._scenario_darkness > 0.0,
				"%s — эффект перехода влияет на свет и заряд по правилам режима" % mode)

			game.student.global_position = scenarios._checkpoint_marker.global_position
			scenarios.advance_leg(1.0, true)
			var wallet: int = stats.balance
			scenarios.finish_leg()
			_expect(scenarios._checkpoint_marker == null and stats.balance == wallet + (56 if hard else 31),
				"%s — достижение кольца засчитывается и приносит награду" % mode)
			scenarios.begin_leg(60.0)

		_expect(scenarios._task.kind == "rush_hour" and scenarios._task.passengers == expected.crowd,
			"%s — наполнение вагона зависит от режима" % mode)
		scenarios.stop()
		scenarios._start_penalty(3)
		_expect(is_equal_approx(stats.scenario_damage_multiplier, expected.damage)
			and is_equal_approx(scenarios._penalty_left, expected.penalty_seconds),
			"%s — длительность и урон красного уровня зависят от режима" % mode)
		var nerves: float = stats.nerves
		stats.take_damage(10.0)
		_expect(is_equal_approx(nerves - stats.nerves, expected.damage * 10.0),
			"%s — множитель действует на получаемый урон" % mode)
		var before_noise: float = stats.nerves
		var before_drain: float = stats.headphones.charge
		scenarios.step(3.0)
		if mode == Difficulty.HARD:
			_expect(stats.nerves < before_noise and stats.headphones.charge < before_drain
				and game.survival_hud._scenario_darkness > 0.0 and game.camera.h_offset != 0.0,
				"HARD — шум, разряд, темнота и толчки действуют одновременно")
		game._save_checkpoint()
		scenarios.stop()
		scenarios.restore_checkpoint(SaveGame.read_latest()["algorithm_scenarios"])
		_expect(is_equal_approx(scenarios._penalty_left, expected.penalty_seconds - 3.0)
			and is_equal_approx(stats.scenario_damage_multiplier, expected.damage),
			"%s — сохранение оставшегося времени помехи" % mode)
		scenarios.step(30.0)
		_expect(scenarios._penalty_tier == 0 and stats.scenario_damage_multiplier == 1.0,
			"%s — эффекты сбрасываются по таймеру" % mode)
	current_scene.queue_free()
	await create_timer(0.5).timeout
	quit(_failures)
