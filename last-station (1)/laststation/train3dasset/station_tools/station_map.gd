class_name StationMap
extends Node3D
## A standalone, collision-ready station environment exported from the Blender
## sources in the workspace `station/` folder.

const STATION_VISIBILITY := preload("res://station_tools/station_visibility.gd")
const PLATFORM_LIGHTING := preload("res://station_tools/platform_lighting.gd")

@export var slug: String = ""
@export var display_name: String = ""
@export var route_index: int = 0
@export var platform_edge_x: float = -1.45
@export var floor_y: float = 1.10
@export var cut_x: float = 0.0
@export var cut_keep_height: float = 0.25
## Camera-side surfaces are opened only in the play scene.
@export var camera_near_fade: bool = true
## Optional half-width of the opening around the camera sightline.
@export var camera_near_fade_distance: float = 0.0
@export var platform_width: float = 8.4
@export var platform_length: float = 80.0
@export var normalized_for_train: bool = false
@export var player_spawn: Node3D


func _ready() -> void:
	if player_spawn == null:
		player_spawn = get_node_or_null("PlayerSpawn") as Node3D
	var imported := get_node_or_null("Map") as Node3D
	if imported == null:
		return
	if has_node("Visual"):
		# Zhibek's textured visual export owns the drawing. Its other GLB
		# still supplies collision independently of this visibility flag.
		imported.hide()
	else:
		var collision := imported.get_node_or_null("Collision") as Node3D
		if collision != null:
			collision.hide()
	STATION_VISIBILITY.apply_roofs(self, slug)
	PLATFORM_LIGHTING.build(self, platform_edge_x, floor_y, platform_width, platform_length)
	PLATFORM_LIGHTING.tune_preview_environment(get_node_or_null("WorldEnvironment") as WorldEnvironment)
	var fill := get_node_or_null("Fill") as DirectionalLight3D
	if fill != null:
		fill.light_energy = 0.28
		fill.light_color = PLATFORM_LIGHTING.KEY_COLOR
