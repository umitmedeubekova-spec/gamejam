class_name MetroChunkManager
extends RefCounted
## Spatial index for population mode.
##
## The whole population is split into square chunks.  Only records of the
## chunks around the camera are submitted to the crowd renderer, so 170 000
## records never become 170 000 nodes or even 170 000 draw instances.

var chunk_size: float = 512.0
var chunks: Dictionary = {}
var total_records: int = 0

var _population: MetroPopulation


func _init(p_chunk_size: float = 512.0) -> void:
	chunk_size = maxf(p_chunk_size, 16.0)


func rebuild(population: MetroPopulation) -> void:
	_population = population
	chunks.clear()
	total_records = 0 if population == null else population.size()
	if population == null:
		return
	for index in population.size():
		var position := population.get_position(index)
		var chunk_id := world_to_chunk(position)
		if not chunks.has(chunk_id):
			chunks[chunk_id] = PackedInt32Array()
		var bucket: PackedInt32Array = chunks[chunk_id]
		bucket.append(index)
		chunks[chunk_id] = bucket


func world_to_chunk(position: Vector2) -> Vector2i:
	return Vector2i(floori(position.x / chunk_size), floori(position.y / chunk_size))


func chunk_count() -> int:
	return chunks.size()


func visible_chunk_ids(rect: Rect2) -> Array[Vector2i]:
	var result: Array[Vector2i] = []
	if chunks.is_empty():
		return result
	var minimum := world_to_chunk(rect.position)
	var maximum := world_to_chunk(rect.position + rect.size)
	for y in range(minimum.y, maximum.y + 1):
		for x in range(minimum.x, maximum.x + 1):
			var chunk_id := Vector2i(x, y)
			if chunks.has(chunk_id):
				result.append(chunk_id)
	return result


func visible_indices(rect: Rect2, limit: int = 0) -> PackedInt32Array:
	var result := PackedInt32Array()
	for chunk_id in visible_chunk_ids(rect):
		var bucket: PackedInt32Array = chunks[chunk_id]
		if limit > 0 and result.size() + bucket.size() > limit:
			var space := limit - result.size()
			if space <= 0:
				break
			for index in space:
				result.append(bucket[index])
			break
		result.append_array(bucket)
	return result


func clear() -> void:
	chunks.clear()
	total_records = 0
	_population = null
