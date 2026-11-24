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


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_failures += 1
		push_error("  FAIL  " + label)
