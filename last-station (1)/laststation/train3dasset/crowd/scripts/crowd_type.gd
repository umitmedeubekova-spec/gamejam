class_name CrowdType
extends Resource
## Один из пяти типов пассажиров. Базовый урон и аура — данные ресурса.

@export var id: StringName = &"crowd"
@export var display_name: String = "Толпа"
## model_id в addons/metro_npc_generator (crowd, babushka, schoolboy, baby, couple).
@export var generator_model_id: StringName = &"crowd"
@export_group("Боевые параметры (не менять)")
@export var base_damage: float = 10.0
@export var aura_radius: float = 90.0
@export var aura_damage_per_second: float = 1.0
@export_group("Пул внешности")
@export var skin_variants: int = 10
@export var upper_variants: int = 20
@export var lower_variants: int = 20


func get_appearance_counts() -> Vector3i:
	return Vector3i(
		maxi(skin_variants, 1),
		maxi(upper_variants, 1),
		maxi(lower_variants, 1)
	)
