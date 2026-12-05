extends Node

signal charge_changed(value: float)

const MAX_CHARGE := 100.0

@export_range(0.0, 1.0) var noise_reduction := 0.55
@export_range(0.0, 100.0) var charge_per_second := 0.30
@export_range(0.0, 10.0) var charge_per_noise_point := 0.70
@export_range(0.0, 10.0) var nerves_per_second := 0.45

var charge := MAX_CHARGE
var worn := true


func drain_while_worn(delta: float) -> float:
	if not worn or charge <= 0.0 or delta <= 0.0:
		return 0.0
	var powered_time := delta
	if charge_per_second > 0.0:
		powered_time = minf(delta, charge / charge_per_second)
		set_charge(charge - charge_per_second * delta)
	return powered_time


func filter_noise(amount: float) -> float:
	if not worn or charge <= 0.0:
		return amount
	var protected := amount
	if charge_per_noise_point > 0.0:
		protected = minf(amount, charge / charge_per_noise_point)
		set_charge(charge - protected * charge_per_noise_point)
	return amount - protected * noise_reduction


func set_charge(value: float) -> void:
	var next := clampf(value, 0.0, MAX_CHARGE)
	if next != charge:
		charge = next
		charge_changed.emit(charge)
