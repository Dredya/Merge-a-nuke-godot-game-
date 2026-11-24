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


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_failures += 1
		push_error("  FAIL  " + label)
