extends Node

## Logic checks for the code-audit fixes (no UI). Runs on the autoloads only.
## Run: godot --headless --path . tools/test_logic.tscn

var _failures: int = 0


func _ready() -> void:
	if not SaveManager.save_path.begins_with("user://test_"):
		push_error("Refusing to run: SaveManager is not on test files")
		get_tree().quit(1)
		return
	_test_daily()
	_test_numbers()
	_test_offline()
	_test_prestige()
	_test_revenge()
	_test_spawner()
	if _failures == 0:
		print("LOGIC TEST: PASS")
		get_tree().quit(0)
	else:
		print("LOGIC TEST: FAIL (%d)" % _failures)
		get_tree().quit(1)


func _test_daily() -> void:
	_check(DailyRewardManager._is_yesterday("2026-01-31", "2026-02-01"), "daily: Jan 31 -> Feb 1 keeps the streak")
	_check(DailyRewardManager._is_yesterday("2026-02-28", "2026-03-01"), "daily: Feb 28 -> Mar 1 keeps the streak")
	_check(DailyRewardManager._is_yesterday("2026-12-31", "2027-01-01"), "daily: Dec 31 -> Jan 1 keeps the streak")
	_check(not DailyRewardManager._is_yesterday("2026-03-30", "2026-04-01"), "daily: a skipped day resets the streak")
	_check(not DailyRewardManager._is_yesterday("2026-05-01", "2026-05-01"), "daily: the same day is not yesterday")
	GameState.daily_claimed_date = ""
	GameState.daily_streak = 1
	var before := GameState.cash
	DailyRewardManager.claim()
	var after_first := GameState.cash
	DailyRewardManager.claim()
	_check(after_first > before and GameState.cash == after_first, "daily: a second claim on the same day grants nothing")


func _test_numbers() -> void:
	_check(Economy.format_number(1500.0) == "1.5K", "format: 1500 is 1.5K")
	_check(Economy.format_number(1.0e40) == "1.00e40", "format: 1e40 is 1.00e40 (no %e)")
	_check(Economy.format_number(9.999e36) == "1.00e37", "format: 9.999e36 rounds to 1.00e37")
	Economy.upgrade_levels["spawn_tier"] = 60
	var cost := Economy.get_upgrade_cost("spawn_tier")
	_check(cost > 2.0e21 and cost < 2.5e21, "upgrade: spawn_tier level 60 costs ~2.3e21, not an int64 wrap")
	GameState.cash = cost * 2.0
	_check(Economy.buy_upgrade("spawn_tier") and absf(GameState.cash - cost) < cost * 1.0e-9, "upgrade: buying deducts the float cost")
	Economy.upgrade_levels["spawn_tier"] = 0
	Economy._recompute_multipliers()
	var earn_ok := false
	for mission in MissionManager.get_missions():
		if mission is Dictionary and str(mission.get("type", "")) == "earn":
			var id := str(mission.get("id", ""))
			GameState.mission_progress[id] = 0
			MissionManager.on_cash_earned(1.0e20)
			earn_ok = int(GameState.mission_progress[id]) == int(mission.get("target", 1))
	_check(earn_ok, "missions: earning 1e20 completes the earn mission instead of overflowing")


func _test_offline() -> void:
	SaveManager.pending_offline = 1234.0
	SaveManager.pending_offline_seconds = 600.0
	SaveManager.save()
	SaveManager.pending_offline = 0.0
	SaveManager.pending_offline_seconds = 0.0
	SaveManager.load_save()
	_check(SaveManager.pending_offline == 1234.0 and SaveManager.pending_offline_seconds == 600.0, "offline: an unclaimed amount survives save and load")
	GameState.slots[0] = 1
	var income := GameState.income_per_second_total() * Economy.event_income_multiplier * Economy.prestige_money_multiplier
	SaveManager._accrue_offline(Time.get_unix_time_from_system() - 120.0)
	_check(
		absf(SaveManager.pending_offline - (1234.0 + 120.0 * income)) < income and absf(SaveManager.pending_offline_seconds - 720.0) < 1.0,
		"offline: a new absence adds to the unclaimed amount instead of replacing it"
	)
	var before := SaveManager.pending_offline
	SaveManager._accrue_offline(Time.get_unix_time_from_system() - 30.0)
	_check(SaveManager.pending_offline == before, "offline: absences under 60 s add nothing")
	GameState.slots[0] = 0
	SaveManager.pending_offline = 0.0
	SaveManager.pending_offline_seconds = 0.0


func _test_prestige() -> void:
	for i in range(GameState.slots.size()):
		GameState.slots[i] = 0
	GameState.highest_tier_reached = GameState.MAX_TIER
	GameState.cash = 1.0e30
	Economy.upgrade_levels["spawn_tier"] = 40
	RaidService.targets.append({"id": "rev_old", "name": "Old", "cash": 1.0e30, "locked": false, "cooldown_until": 0.0, "is_revenge": true})
	_check(GameState.prestige(), "prestige: allowed at tier 100")
	_check(
		GameState.prestige_level == 1 and GameState.cash == 0.0 and GameState.highest_tier_reached == 0 and Economy.get_upgrade_level("spawn_tier") == 0,
		"prestige: run progress reset, prestige level kept"
	)
	var targets_ok := not RaidService.targets.is_empty()
	for target in RaidService.targets:
		if float(target.get("cash", 0.0)) > 750.0 or bool(target.get("is_revenge", false)):
			targets_ok = false
	_check(targets_ok, "prestige: raid targets regenerated from the new income")
	_check(Economy.spawn_wait() == 5.0, "prestige: free spawns come every 5 s")
	GameState.slots[0] = 2
	var shown := Economy.income_per_second()
	var before := GameState.cash
	Economy._on_income_tick()
	_check(
		absf(shown - 2.0 * 1.5 * Economy.event_income_multiplier) < 1.0e-9 and absf(GameState.cash - before - shown) < 1.0e-9,
		"prestige: cash gained per tick equals the shown income (x1.5)"
	)
	GameState.slots[0] = 0
	GameState.prestige_level = 0
	Economy._recompute_multipliers()


func _test_revenge() -> void:
	for i in range(8):
		RaidService.targets.append({"id": "rev_t%d" % i, "name": "R", "cash": 100.0, "locked": false, "cooldown_until": 0.0, "is_revenge": true})
	RaidService.targets.append({"id": "rev_empty", "name": "R", "cash": 0.0, "locked": false, "cooldown_until": 0.0, "is_revenge": true})
	RaidService._on_refresh()
	var revenge := 0
	var emptied := false
	for target in RaidService.targets:
		if bool(target.get("is_revenge", false)):
			revenge += 1
			emptied = emptied or float(target.get("cash", 0.0)) < 1.0
	_check(revenge == RaidService.MAX_REVENGE_TARGETS and not emptied, "raid: refresh keeps the last 5 revenge targets that still hold loot")
	_check(GameState.get_tier(1).tier == 1 and GameState.get_tier(100).tier == 100 and GameState.get_tier(0) == null, "tiers: index lookup returns the right tier")


func _test_spawner() -> void:
	var saved := GameState.slots.duplicate()
	var wait := Economy.spawn_wait()
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	GameState.spawn_elapsed = 0.0
	# Live timer: runs without any screen, one bomb per spawn_wait().
	GameState._process(wait * 0.5)
	_check(GameState.empty_slot_count() == GameState.slot_count, "spawn: nothing before the wait is over")
	GameState._process(wait * 0.5)
	_check(GameState.slots[0] == GameState.free_spawn_tier(), "spawn: the timer places a bomb with no Base screen")
	# A busy board (drag/merge) delays the bomb instead of skipping it.
	GameState.spawn_gate = func() -> bool: return true
	GameState._process(wait * 3.0)
	_check(GameState.slots[1] == 0, "spawn: waits while the board is busy")
	GameState.spawn_gate = Callable()
	GameState._process(0.01)
	_check(GameState.slots[1] > 0, "spawn: the delayed bomb lands once the board is free")
	# Offline catch-up: one bomb per wait away, up to the empty slots.
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	GameState.spawn_elapsed = 0.0
	_check(GameState.catch_up_spawns(wait * 2.5) == 2, "spawn: 2.5 waits offline give 2 bombs")
	_check(absf(GameState.spawn_elapsed - wait * 0.5) < 1.0e-6, "spawn: the offline remainder carries into the timer")
	GameState.catch_up_spawns(wait * 1000.0)
	_check(GameState.empty_slot_count() == 0 and GameState.spawn_elapsed == 0.0, "spawn: a long absence fills the board, no more")
	for i in range(saved.size()):
		GameState.slots[i] = saved[i]


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_failures += 1
		push_error("  FAIL  " + label)
