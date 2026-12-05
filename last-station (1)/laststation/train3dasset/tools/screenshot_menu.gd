extends SceneTree
func _initialize() -> void:
	_run()
func _run() -> void:
	print("MENU LOAD")
	var scene: Node = load("res://scenes/main.tscn").instantiate()
	get_root().add_child(scene)
	for index in 60:
		await process_frame
	print("MENU FRAMES")
	get_root().get_texture().get_image().save_png("res://_shot_menu.png")
	print("MENU SAVED")
	quit()
