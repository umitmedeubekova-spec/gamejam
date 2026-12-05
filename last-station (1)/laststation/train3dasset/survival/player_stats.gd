extends Node

signal nerves_changed(value: float)
signal damaged(amount: float)
signal depleted
signal composure_changed
signal wallet_changed(balance: int)
signal talisman_changed(active: bool)
signal item_purchased(item: StringName)
signal headphones_recharged

const HeadphoneSystem := preload("res://survival/headphone_system.gd")
const MAX_NERVES := 100.0
const PRICES := {&"chocolate": 30, &"power_bank": 40, &"talisman": 60}

@export_range(0.0, 1.0) var initial_damage_reduction := 0.50
@export var starting_balance := 60
@export var arrival_reward := 30
@export var chocolate_restore := 25.0
@export var power_bank_restore := 50.0
@export_range(0.0, 1.0) var talisman_reduction := 0.30

@onready var headphones: HeadphoneSystem = $HeadphoneSystem
@onready var balance: int = maxi(starting_balance, 0)

var nerves := MAX_NERVES
var defeated := false
var waiting_for_elder := true
var talisman_active := false
var on_leg := false
var scenario_damage_multiplier := 1.0


func take_damage(amount: float, is_noise := false) -> void:
	if defeated or not is_finite(amount) or amount <= 0.0:
		return
	if is_noise:
		amount = headphones.filter_noise(amount)
	amount *= scenario_damage_multiplier
	if waiting_for_elder:
		amount *= 1.0 - initial_damage_reduction
	if talisman_active and on_leg:
		amount *= 1.0 - talisman_reduction
	_lose_nerves(amount)


func end_intro_composure() -> void:
	if waiting_for_elder:
		waiting_for_elder = false
		composure_changed.emit()


func take_fatal_damage() -> void:
	if not defeated:
		_lose_nerves(nerves)


func _lose_nerves(amount: float) -> void:
	var previous := nerves
	nerves = maxf(0.0, nerves - amount)
	if nerves == previous:
		return
	defeated = nerves == 0.0
	nerves_changed.emit(nerves)
	damaged.emit(previous - nerves)
	if defeated:
		depleted.emit()


func restore_nerves(amount: float) -> void:
	if defeated or not is_finite(amount) or amount <= 0.0:
		return
	var next := minf(nerves + amount, MAX_NERVES)
	if next != nerves:
		nerves = next
		nerves_changed.emit(nerves)


func update_headphones(delta: float) -> void:
	if not defeated:
		var powered_time := headphones.drain_while_worn(delta)
		restore_nerves(powered_time * headphones.nerves_per_second)


func recharge_headphones() -> void:
	var previous := headphones.charge
	headphones.set_charge(previous + power_bank_restore)
	if headphones.charge > previous:
		headphones_recharged.emit()


func can_buy(item: StringName) -> bool:
	if defeated or not PRICES.has(item) or balance < PRICES[item]:
		return false
	match item:
		&"chocolate": return nerves < MAX_NERVES
		&"power_bank": return headphones.charge < headphones.MAX_CHARGE
		&"talisman": return not talisman_active and not on_leg
	return false


func buy(item: StringName) -> bool:
	if not can_buy(item):
		return false
	balance -= PRICES[item]
	match item:
		&"chocolate":
			restore_nerves(chocolate_restore)
		&"power_bank":
			recharge_headphones()
		&"talisman":
			talisman_active = true
			talisman_changed.emit(true)
	wallet_changed.emit(balance)
	item_purchased.emit(item)
	return true


func earn(amount: int) -> void:
	if defeated or amount <= 0:
		return
	balance += amount
	wallet_changed.emit(balance)


func begin_leg() -> void:
	if on_leg:
		return
	on_leg = true
	if talisman_active:
		talisman_changed.emit(true)


func finish_leg() -> void:
	if not on_leg:
		return
	on_leg = false
	if talisman_active:
		talisman_active = false
		talisman_changed.emit(false)
	earn(arrival_reward)


func checkpoint() -> Dictionary:
	# The route checkpoint resumes at the platform before an unfinished leg.
	return {"nerves": nerves, "charge": headphones.charge, "balance": balance,
		"talisman": talisman_active, "waiting_for_elder": waiting_for_elder}


func restore_checkpoint(data: Dictionary) -> void:
	var saved_nerves := float(data.get("nerves", MAX_NERVES))
	nerves = minf(saved_nerves, MAX_NERVES) if saved_nerves > 0.0 else MAX_NERVES
	headphones.set_charge(float(data.get("charge", headphones.MAX_CHARGE)))
	balance = maxi(int(data.get("balance", starting_balance)), 0)
	talisman_active = bool(data.get("talisman", false))
	waiting_for_elder = bool(data.get("waiting_for_elder", true))
