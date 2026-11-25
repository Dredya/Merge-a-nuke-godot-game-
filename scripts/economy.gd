extends Node

## Autoload: cash flow, income, upgrades, and number formatting.

const NumFormat := preload("res://scripts/num_format.gd")
const UPGRADES_PATH := "res://data/upgrades.json"
const BALANCE_PATH := "res://data/balance.json"

signal income_granted(amount: float)
signal upgrade_purchased(upgrade_id: String)
signal upgrades_loaded

var upgrades: Array = []
var upgrade_levels: Dictionary = {}
var event_income_multiplier: float = 1.0
var spawn_tier_level: int = 0
var prestige_money_multiplier: float = 1.0
var offline_cap_hours: float = 8.0
var sell_income_seconds: float = 30.0
## Every number of data/balance.json (AGENTS rule 2: balance lives in data, not code).
var balance: Dictionary = {}

var _income_timer: Timer


func _ready() -> void:
	_load_upgrades()
	_load_balance()
	_income_timer = Timer.new()
	_income_timer.wait_time = 1.0
	_income_timer.autostart = true
	_income_timer.timeout.connect(_on_income_tick)
	add_child(_income_timer)


func _load_upgrades() -> void:
	if not FileAccess.file_exists(UPGRADES_PATH):
		push_error("Missing upgrades data: " + UPGRADES_PATH)
		return
	var file := FileAccess.open(UPGRADES_PATH, FileAccess.READ)
	var text := file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Array:
		upgrades = parsed
		for u in upgrades:
			if u is Dictionary:
				upgrade_levels[str(u.get("id", ""))] = 0
	upgrades_loaded.emit()
	_recompute_multipliers()


func _load_balance() -> void:
	if not FileAccess.file_exists(BALANCE_PATH):
		return
	var file := FileAccess.open(BALANCE_PATH, FileAccess.READ)
	if file == null:
		return
	var text := file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if parsed is Dictionary:
		balance = parsed as Dictionary
		sell_income_seconds = bal("sell_income_seconds", sell_income_seconds)


## A number from data/balance.json, or `fallback` if the file lacks it.
func bal(key: String, fallback: float) -> float:
	return float(balance.get(key, fallback))


func get_upgrade(id: String) -> Dictionary:
	for u in upgrades:
		if u is Dictionary and str(u.get("id", "")) == id:
			return u
	return {}


func get_upgrade_level(id: String) -> int:
	return int(upgrade_levels.get(id, 0))


func get_upgrade_cost(id: String) -> float:
	# Float, not int: spawn_tier costs pass int64 at level 53 (2000 * 2^53).
	var u := get_upgrade(id)
	if u.is_empty():
		return 0.0
	return float(u.get("base_cost", 0)) * pow(float(u.get("cost_scale", 1.0)), float(get_upgrade_level(id)))


func can_buy_upgrade(id: String) -> bool:
	var u := get_upgrade(id)
	if u.is_empty():
		return false
	var level := get_upgrade_level(id)
	var max_level := int(u.get("max_level", 999))
	if level >= max_level:
		return false
	return GameState.cash >= get_upgrade_cost(id)


func buy_upgrade(id: String) -> bool:
	if not can_buy_upgrade(id):
		return false
	var u := get_upgrade(id)
	GameState.cash -= get_upgrade_cost(id)
	GameState.cash_changed.emit(GameState.cash)
	upgrade_levels[id] = get_upgrade_level(id) + 1
	_apply_upgrade_effect(id, u)
	upgrade_purchased.emit(id)
	SaveManager.save()
	return true


func _apply_upgrade_effect(id: String, u: Dictionary) -> void:
	var effect := float(u.get("effect_per_level", 0.0))
	match id:
		"slot_count":
			GameState.slot_count = mini(GameState.slot_count + int(effect), GameState.MAX_SLOTS)
			if GameState.slots.size() < GameState.slot_count:
				GameState.slots.resize(GameState.slot_count)
			for i in range(GameState.slots.size()):
				if i >= GameState.slot_count:
					GameState.slots[i] = 0
			GameState.slot_count_changed.emit()
		"spawn_tier":
			spawn_tier_level = get_upgrade_level(id)
		"offline_cap":
			offline_cap_hours = bal("offline_base_hours", 8.0) + float(get_upgrade_level(id)) * effect
	_recompute_multipliers()


func _recompute_multipliers() -> void:
	spawn_tier_level = get_upgrade_level("spawn_tier")
	var ou := get_upgrade("offline_cap")
	var oeffect := float(ou.get("effect_per_level", 2.0)) if not ou.is_empty() else 2.0
	offline_cap_hours = bal("offline_base_hours", 8.0) + float(get_upgrade_level("offline_cap")) * oeffect
	prestige_money_multiplier = pow(bal("prestige_income_multiplier", 1.5), float(GameState.prestige_level))
	# Derive the board size from the Grid Size upgrade level. This keeps a reset
	# or a legacy save from starting the player with free upgraded slots.
	var su := get_upgrade("slot_count")
	var seffect := int(su.get("effect_per_level", 2)) if not su.is_empty() else 2
	GameState.slot_count = clampi(
		GameState.BASE_SLOTS + get_upgrade_level("slot_count") * seffect,
		GameState.BASE_SLOTS,
		GameState.MAX_SLOTS
	)


## Cash per second with every multiplier (event and prestige). Use this for
## anything shown or granted from income.
func income_per_second() -> float:
	return GameState.income_per_second_total() * event_income_multiplier * prestige_money_multiplier


func _on_income_tick() -> void:
	var income := income_per_second()
	if income > 0.0:
		GameState.add_cash(income)
		income_granted.emit(income)
		MissionManager.on_cash_earned(income)


func spawn_wait() -> float:
	return maxf(1.0, bal("spawn_interval", 6.0) - float(GameState.prestige_level))


func format_number(value: float) -> String:
	return NumFormat.format(value)


func set_event_multiplier(value: float) -> void:
	event_income_multiplier = value