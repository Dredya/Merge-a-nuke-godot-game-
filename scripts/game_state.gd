extends Node

## Autoload singleton holding global game state: cash, slots, and tier data.


signal cash_changed(new_cash: float)
signal slots_changed
signal slot_count_changed

const TIER_DATA_PATH := "res://data/nuke_tiers.json"
## Starting board size (2x3) before any Grid Size upgrades.
const BASE_SLOTS := 6
const MAX_SLOTS := 16
const MAX_TIER := 100

var tiers: Array[NukeTier] = []
var cash: float = 0.0
var slot_count: int = BASE_SLOTS
var slots: Array[int] = []
# Highest tier the player has ever owned; drives the raid target scale.
var highest_tier_reached: int = 0
var lock_until: float = 0.0
var lock_cooldown_until: float = 0.0
# Retention
var daily_streak: int = 0
var last_login_date: String = ""
var daily_claimed_date: String = ""
var mission_progress: Dictionary = {}
var mission_claimed: Dictionary = {}
var mission_last_reset_date: String = ""
var tutorial_completed: bool = false
# Prestige progression (persists across resets of run progress).
var prestige_level: int = 0


func _ready() -> void:
	_load_tiers()
	slots.resize(slot_count)
	for i in range(slot_count):
		slots[i] = 0


func _load_tiers() -> void:
	if not FileAccess.file_exists(TIER_DATA_PATH):
		push_error("Missing tier data: " + TIER_DATA_PATH)
		return
	var file := FileAccess.open(TIER_DATA_PATH, FileAccess.READ)
	var text := file.get_as_text()
	file.close()
	var parsed: Variant = JSON.parse_string(text)
	if not (parsed is Array):
		push_error("Invalid tier data format in " + TIER_DATA_PATH)
		return
	for entry in parsed:
		if not (entry is Dictionary):
			continue
		var t := NukeTier.new()
		t.tier = int(entry.get("tier", 0))
		t.name = str(entry.get("name", ""))
		t.color = Color.html(str(entry.get("color", "#ffffff")))
		t.color_secondary = Color.html(str(entry.get("color_secondary", entry.get("color", "#ffffff"))))
		t.color_accent = Color.html(str(entry.get("color_accent", entry.get("color", "#ffffff"))))
		t.glow_color = Color.html(str(entry.get("glow_color", entry.get("color", "#ffffff"))))
		t.income_per_sec = float(entry.get("income_per_sec", 0.0))
		t.build_id = str(entry.get("build_id", "classic"))
		tiers.append(t)
	tiers.sort_custom(func(a: NukeTier, b: NukeTier) -> bool: return a.tier < b.tier)


func get_tier(tier_number: int) -> NukeTier:
	# Index lookup (called per slot several times a second); null if the data has gaps.
	if tier_number < 1 or tier_number > tiers.size():
		return null
	var t := tiers[tier_number - 1]
	return t if t.tier == tier_number else null


func add_cash(amount: float) -> void:
	# Amounts arrive with every multiplier applied (Economy.income_per_second()),
	# so what the UI shows is what the player gets.
	cash += amount
	cash_changed.emit(cash)


func can_prestige() -> bool:
	return highest_tier_reached >= MAX_TIER


func prestige() -> bool:
	if not can_prestige():
		return false
	prestige_level += 1
	reset_run(true)
	return true


## Resets run progress. Prestige keeps the prestige level, tutorial and daily
## streak; the Settings reset (keep_prestige = false) clears them and deletes
## the save files too.
func reset_run(keep_prestige: bool) -> void:
	if not keep_prestige:
		SaveManager.delete_save_files()
		prestige_level = 0
		tutorial_completed = false
		daily_streak = 0
		last_login_date = ""
		daily_claimed_date = ""
	cash = 0.0
	slot_count = BASE_SLOTS
	slots.clear()
	slots.resize(BASE_SLOTS)
	for i in range(BASE_SLOTS):
		slots[i] = 0
	highest_tier_reached = 0
	lock_until = 0.0
	lock_cooldown_until = 0.0
	mission_progress.clear()
	mission_claimed.clear()
	mission_last_reset_date = ""
	SaveManager.pending_offline = 0.0
	SaveManager.pending_offline_seconds = 0.0
	Economy.upgrade_levels.clear()
	for upgrade in Economy.upgrades:
		if upgrade is Dictionary:
			Economy.upgrade_levels[str(upgrade.get("id", ""))] = 0
	Economy._recompute_multipliers()
	# Targets hold loot computed from the old income; regenerate them.
	RaidService.refresh()
	cash_changed.emit(cash)
	slot_count_changed.emit()
	slots_changed.emit()
	SaveManager.save()


func commit_slots(new_slots: Array[int]) -> void:
	## Replace the whole board in one notification (drag / merge operations).
	if new_slots.size() != slots.size():
		return
	for i in range(slots.size()):
		slots[i] = clampi(new_slots[i], 0, MAX_TIER)
		_note_tier(slots[i])
	slots_changed.emit()


func empty_slot_count() -> int:
	var count := 0
	for t in slots:
		if t <= 0:
			count += 1
	return count


func spawn_free(tier_number: int = 1) -> int:
	var tier := clampi(tier_number, 1, MAX_TIER)
	for i in range(slots.size()):
		if slots[i] == 0:
			slots[i] = tier
			slots_changed.emit()
			_note_tier(tier)
			return i
	return -1


func income_per_second_total() -> float:
	var total := 0.0
	for slot_tier in slots:
		if slot_tier > 0:
			var t: NukeTier = get_tier(slot_tier)
			if t != null:
				total += t.income_per_sec
	return total


func _note_tier(tier_number: int) -> void:
	if tier_number > highest_tier_reached:
		highest_tier_reached = tier_number