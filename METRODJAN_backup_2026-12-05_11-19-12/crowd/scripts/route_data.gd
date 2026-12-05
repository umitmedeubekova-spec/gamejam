class_name RouteData
extends Resource
## Порядок настоящих станций. level — индекс в массиве.

@export var stations: Array[StationData] = []


func size() -> int:
	return stations.size()


func get_station(index: int) -> StationData:
	if stations.is_empty():
		return null
	return stations[clampi(index, 0, stations.size() - 1)]
