extends RefCounted

const SOLE_ROW := 58.0


## The hip row of each authored seated drawing, measured in its 64 px cell.
static func hip_row(kind: StringName, side: int = 0) -> float:
	match kind:
		&"student":
			return 52.0
		&"baby":
			return 53.0
		&"schoolboy":
			return 50.0
		&"babushka":
			return 46.0 if side == 0 else 48.0
		_:
			return 50.0


static func fit(material: ShaderMaterial, row: float, height: float, pixel_size: float,
		sole_shift: float = 0.0, weight: float = 1.0, sole_row: float = SOLE_ROW) -> void:
	if material == null:
		return
	var shift := (height / pixel_size - (sole_row - row)) * weight
	material.set_shader_parameter(&"seat_hip_row", row)
	material.set_shader_parameter(&"seat_sole_row", sole_row)
	material.set_shader_parameter(&"seat_hip_shift", shift)
	material.set_shader_parameter(&"seat_sole_shift", maxf(sole_shift, shift - 9.0) * weight)


static func reset(material: ShaderMaterial) -> void:
	if material != null:
		material.set_shader_parameter(&"seat_hip_shift", 0.0)
		material.set_shader_parameter(&"seat_sole_shift", 0.0)
