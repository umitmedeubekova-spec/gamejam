@tool
extends EditorPlugin
## Registers the Metro NPC Generator dock.
##
## The runtime generator is independent of this plugin: scripts in core/ work
## in an exported game even when the dock is never opened.

const DOCK_SCENE_PATH := "res://addons/metro_npc_generator/ui/generator_dock.tscn"

var _dock: Control


func _enter_tree() -> void:
	# Headless editor runs (CI, asset import) cannot show a dock and should not
	# instantiate preview SubViewports.
	if DisplayServer.get_name() == "headless":
		return
	if not ResourceLoader.exists(DOCK_SCENE_PATH):
		push_warning("Metro NPC Generator: dock scene not found at %s" % DOCK_SCENE_PATH)
		return
	_dock = load(DOCK_SCENE_PATH).instantiate()
	_dock.name = "Metro NPC Generator"
	add_control_to_dock(DOCK_SLOT_RIGHT_UL, _dock)


func _exit_tree() -> void:
	if _dock == null:
		return
	remove_control_from_docks(_dock)
	_dock.queue_free()
	_dock = null


func _get_plugin_name() -> String:
	return "Metro NPC Generator"
