class_name MetroObjectPool
extends RefCounted
## Reuses individual character nodes instead of freeing and recreating them.

var _factory: Callable
var _free_nodes: Array[Node] = []
var _active_nodes: Array[Node] = []
var created_count: int = 0


func _init(factory: Callable) -> void:
	_factory = factory


func acquire(parent: Node) -> Node:
	var node: Node = null
	if not _free_nodes.is_empty():
		node = _free_nodes.pop_back()
	else:
		node = _factory.call()
		created_count += 1
	if node.get_parent() == null and parent != null:
		parent.add_child(node)
	elif parent != null and node.get_parent() != parent:
		node.reparent(parent, false)
	node.visible = true
	node.process_mode = Node.PROCESS_MODE_INHERIT
	_active_nodes.append(node)
	return node


func release(node: Node) -> void:
	if node == null:
		return
	var index := _active_nodes.find(node)
	if index >= 0:
		_active_nodes.remove_at(index)
	node.visible = false
	node.process_mode = Node.PROCESS_MODE_DISABLED
	if node.get_parent() != null:
		node.get_parent().remove_child(node)
	if not _free_nodes.has(node):
		_free_nodes.append(node)


func release_all() -> void:
	var snapshot := _active_nodes.duplicate()
	for node in snapshot:
		release(node)


func active_count() -> int:
	return _active_nodes.size()


func free_count() -> int:
	return _free_nodes.size()


func clear() -> void:
	var all_nodes: Array[Node] = []
	all_nodes.append_array(_active_nodes)
	all_nodes.append_array(_free_nodes)
	for node in all_nodes:
		if not is_instance_valid(node):
			continue
		if node.is_inside_tree():
			node.queue_free()
		else:
			node.free()
	_active_nodes.clear()
	_free_nodes.clear()
	created_count = 0


func get_active() -> Array[Node]:
	return _active_nodes.duplicate()
