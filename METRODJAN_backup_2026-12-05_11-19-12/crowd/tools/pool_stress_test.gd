extends SceneTree
## 20 перезапусков поездки на одном пуле в 3D-сцене без рендера.
## Запуск: godot --headless --path . -s res://crowd/tools/pool_stress_test.gd

const PROFILE_PATH := "res://crowd/resources/crowds/normal_ride.tres"
const NPC_SCENE_PATH := "res://crowd/scenes/NPC.tscn"
const CYCLES := 20


func _initialize() -> void:
	_run()


func _run() -> void:
	var profile: CrowdProfile = load(PROFILE_PATH)
	var npc_scene: PackedScene = load(NPC_SCENE_PATH)
	if profile == null or npc_scene == null:
		push_error("Не загружены ресурсы для теста пула")
		quit(1)
		return

	var world := Node3D.new()
	world.name = "PoolWorld"
	var layer := Node3D.new()
	layer.name = "CrowdNPCs"
	world.add_child(layer)
	var player := Node3D.new()
	player.name = "Student"
	player.position = Vector3(0.0, 1.16, 34.0)
	world.add_child(player)
	var train := Node3D.new()
	train.name = "Train"
	world.add_child(train)
	for index in 4:
		var z := 22.95 + float(index) * 4.9
		var a := MeshInstance3D.new()
		a.name = "Car01_DoorLeft_%02d_A" % (index + 1)
		a.position = Vector3(-1.32, 0.0, z - 0.3)
		var b := MeshInstance3D.new()
		b.name = "Car01_DoorLeft_%02d_B" % (index + 1)
		b.position = Vector3(-1.32, 0.0, z + 0.3)
		train.add_child(a)
		train.add_child(b)
	var spawner := CrowdSpawner.new()
	spawner.name = "CrowdSpawner"
	spawner.profile = profile
	spawner.npc_scene = npc_scene
	spawner.log_stops = false
	world.add_child(spawner)
	get_root().add_child(world)
	await process_frame

	var start_nodes := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
	var start_memory := OS.get_static_memory_usage()
	var pool_size := spawner.get_pool_size()
	var min_nodes := 999999
	var max_nodes := 0
	var max_pool := 0
	var memory_by_cycle: Array[int] = []
	var nodes_by_cycle: Array[int] = []
	var safe_errors := 0

	for cycle in CYCLES:
		spawner.begin_ride(profile)
		await process_frame
		var nodes := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
		var npc_children := layer.get_child_count()
		var active := spawner.get_active_count()
		min_nodes = mini(min_nodes, nodes)
		max_nodes = maxi(max_nodes, nodes)
		max_pool = maxi(max_pool, spawner.get_pool_size())
		nodes_by_cycle.append(nodes)
		memory_by_cycle.append(OS.get_static_memory_usage())
		if active < 1 or active > profile.max_npcs:
			push_error("Некорректное число активных NPC: %d" % active)
		if npc_children != spawner.get_pool_size():
			push_error("Число детей CrowdNPCs не совпадает с пулом")
		safe_errors += _check_safe_distances(spawner, player)
		spawner.end_ride()
		await process_frame

	var end_nodes := int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT))
	var end_memory := OS.get_static_memory_usage()
	var memory_delta := end_memory - start_memory
	print("=== Тест пула: %d перезапусков ===" % CYCLES)
	print("пул: %d (потолок %d + запас %d)" % [pool_size, profile.max_npcs, profile.secret_reserve])
	print("узлов дерева: старт %d, min %d, max %d, конец %d" % [
		start_nodes, min_nodes, max_nodes, end_nodes,
	])
	print("пул не рос: %s" % ("да" if max_pool == pool_size else "НЕТ"))
	print("нарушений дистанций при старте: %d" % safe_errors)
	var memory_mb := PackedStringArray()
	for value in memory_by_cycle:
		memory_mb.append("%.2f" % (float(value) / 1048576.0))
	print("static memory по циклам, МБ: %s" % ", ".join(memory_mb))
	print("static memory: старт %.2f МБ, конец %.2f МБ, Δ %.2f МБ; после 5-го %.2f МБ" % [
		start_memory / 1048576.0, end_memory / 1048576.0, memory_delta / 1048576.0,
		(float(end_memory) - float(memory_by_cycle[4])) / 1048576.0,
	])
	print("узлы по циклам: %s" % str(nodes_by_cycle))
	quit()


func _check_safe_distances(spawner: CrowdSpawner, player: Node3D) -> int:
	var errors := 0
	var safe_radius := spawner.profile.safe_radius * spawner.sprite_pixel_size
	var clearance := spawner.profile.npc_clearance * spawner.sprite_pixel_size
	var active: Array[CrowdNPC] = []
	var layer: Node3D = spawner.get_node("../CrowdNPCs") as Node3D
	for child in layer.get_children():
		var npc := child as CrowdNPC
		if npc != null and npc.visible:
			active.append(npc)
			var player_xz := Vector2(player.global_position.x, player.global_position.z)
			var npc_xz := Vector2(npc.global_position.x, npc.global_position.z)
			if npc_xz.distance_to(player_xz) < safe_radius - 0.01:
				errors += 1
	for i in active.size():
		for j in range(i + 1, active.size()):
			var a := Vector2(active[i].global_position.x, active[i].global_position.z)
			var b := Vector2(active[j].global_position.x, active[j].global_position.z)
			if a.distance_to(b) < clearance - 0.01:
				errors += 1
	return errors
