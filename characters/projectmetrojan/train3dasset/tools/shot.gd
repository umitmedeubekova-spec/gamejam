extends SceneTree
## Temporary: render the scene at a few focal lengths so the shot can be judged
## by eye. Run with:
##   DISPLAY=:0 godot --path . --script tools/shot.gd
## Writes _shot_<mm>.png next to the project.

const FRAME_HEIGHT := 6.2
const SENSOR_HEIGHT := 24.0
const FOCALS := []


func _init() -> void:
	_run.call_deferred()


func _run() -> void:
	var game: Node3D = load("res://game.tscn").instantiate()
	root.add_child(game)
	for i in 40:
		await process_frame

	game.set_process(false)
	game.set_physics_process(false)
	var camera: Camera3D = game.get_node("Camera3D")
	var student: Node3D = game.get_node("Student")

	if FOCALS.is_empty():
		await process_frame
		await RenderingServer.frame_post_draw
		root.get_texture().get_image().save_png("res://_shot_game.png")
		print("res://_shot_game.png  fov ", camera.fov, "  pos ", camera.global_position)
		quit()
		return

	for focal in FOCALS:
		var distance: float = FRAME_HEIGHT * focal / SENSOR_HEIGHT
		var focus: Vector3 = student.global_position + Vector3(0.0, 0.95, 0.0)
		camera.projection = Camera3D.PROJECTION_PERSPECTIVE
		camera.fov = rad_to_deg(2.0 * atan(SENSOR_HEIGHT * 0.5 / focal))
		camera.global_position = focus + Vector3(distance * 0.70710678, distance * 0.70710678, 0.0)
		camera.rotation_degrees = Vector3(-45.0, 90.0, 0.0)
		await process_frame
		await RenderingServer.frame_post_draw
		var image := root.get_texture().get_image()
		var path := "res://_shot_%d.png" % int(focal)
		image.save_png(path)
		print(path, "  fov ", camera.fov, "  d ", distance)

	quit()
