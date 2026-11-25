extends Node

## Raid service interface. Current implementation is AI-only; real multiplayer
## can replace this autoload later.

signal targets_refreshed
signal player_raided(amount: float)

## Share of a target's loot a raid takes; set from data/balance.json in _ready.
var STEAL_FRACTION: float = 0.2
const MAX_REVENGE_TARGETS := 5
const AI_NAMES := [
	"Cinder Keep", "Neon Vault", "Rustbucket", "Mega Mine", "Sky Fort",
	"Boom Bunker", "Toxic Depot", "Iron Yard", "Glow Peak", "Nuke Nest",
]

var targets: Array = []
var _refresh_timer: Timer
var _ai_raid_timer: Timer


func _ready() -> void:
	STEAL_FRACTION = Economy.bal("raid_steal_fraction", 0.2)
	_generate_targets()
	_refresh_timer = Timer.new()
	_refresh_timer.wait_time = Economy.bal("raid_refresh_interval", 120.0)
	_refresh_timer.autostart = true
	_refresh_timer.timeout.connect(_on_refresh)
	add_child(_refresh_timer)
	_ai_raid_timer = Timer.new()
	_ai_raid_timer.wait_time = Economy.bal("ai_raid_interval", 60.0)
	_ai_raid_timer.autostart = true
	_ai_raid_timer.timeout.connect(_on_ai_raid_tick)
	add_child(_ai_raid_timer)


func get_targets() -> Array:
	return targets


func refresh() -> void:
	_generate_targets()
	targets_refreshed.emit()


func _on_refresh() -> void:
	# Keep the last few revenge targets that still hold loot; regenerate the rest.
	var revenge: Array = []
	for t in targets:
		if t is Dictionary and bool(t.get("is_revenge", false)) and float(t.get("cash", 0.0)) >= 1.0:
			revenge.append(t)
	_generate_targets()
	targets.append_array(revenge.slice(-MAX_REVENGE_TARGETS))
	targets_refreshed.emit()


func _generate_targets() -> void:
	targets.clear()
	# Loot scales with the player's income (not current cash, which would
	# compound exponentially across raids). Each target holds ~75s of income.
	var base_loot := maxf(Economy.bal("raid_loot_minimum", 500.0),
		Economy.income_per_second() * Economy.bal("raid_loot_income_seconds", 75.0))
	var count := randi_range(5, 8)
	var name_offset := randi_range(0, AI_NAMES.size() - 1)
	for i in range(count):
		targets.append({
			"id": "base_%d_%d" % [Time.get_ticks_msec(), i],
			"name": str(AI_NAMES[(name_offset + i) % AI_NAMES.size()]),
			"cash": base_loot * randf_range(0.5, 1.5),
			# Always show at least one locked target for the raid list design.
			"locked": i == 1 or randf() < 0.25,
			"cooldown_until": 0.0,
			"is_revenge": false,
		})


func _on_ai_raid_tick() -> void:
	var now := Time.get_unix_time_from_system()
	if now < GameState.lock_until:
		return
	if GameState.cash <= 0.0:
		return
	if randf() > Economy.bal("ai_raid_chance", 0.35):
		return
	var stolen := GameState.cash * Economy.bal("ai_raid_steal_fraction", 0.05)
	if stolen < 1.0:
		stolen = 1.0
	GameState.cash -= stolen
	GameState.cash_changed.emit(GameState.cash)
	targets.append({
		# Unique id: raids deduct loot and set cooldowns by id.
		"id": "rev_%d" % Time.get_ticks_usec(),
		"name": "Revenge Base",
		"cash": stolen * Economy.bal("revenge_loot_factor", 2.0),
		"locked": false,
		"cooldown_until": 0.0,
		"is_revenge": true,
	})
	player_raided.emit(stolen)
	targets_refreshed.emit()