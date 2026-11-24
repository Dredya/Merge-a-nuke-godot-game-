extends Node

## Dev-only test for the offline earnings popup and x2 claim.
## Run: godot --headless --path . tools/test_offline.tscn

var _failures: int = 0


func _ready() -> void:
	if not SaveManager.save_path.begins_with("user://test_"):
		push_error("Refusing to run: SaveManager is not on test files")
		get_tree().quit(1)
		return
	var packed: PackedScene = load("res://scenes/main.tscn")
	if packed == null:
		get_tree().quit(1)
		return
	add_child(packed.instantiate())
	_run.call_deferred()


func _run() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	var base := get_tree().root.find_child("BaseScreen", true, false)
	if base == null:
		push_error("BaseScreen not found")
		get_tree().quit(1)
		return

	GameState.tutorial_completed = true
	GameState.cash = 0.0
	GameState.slots.clear()
	GameState.slots.resize(GameState.BASE_SLOTS)
	for i in range(GameState.BASE_SLOTS):
		GameState.slots[i] = 0
	(base.get("tutorial_popup") as Control).visible = false
	(base.get("daily_popup") as Control).visible = false
	SaveManager.pending_offline = 2400000.0
	SaveManager.pending_offline_seconds = 18720.0
	base.call("_show_offline")
	await get_tree().process_frame

	var popup := base.get("offline_popup") as Control
	var amount := base.get("offline_amount_label") as Label
	var time_label := base.get("offline_time_label") as Label
	_check(popup.visible, "offline: popup visible")
	_check(amount.text.contains("2.4M"), "offline: amount formatted as +$2.4M")
	_check(time_label.text.contains("5h 12m"), "offline: duration formatted as 5h 12m")

	if DisplayServer.get_name() != "headless":
		var image := get_viewport().get_texture().get_image()
		if image != null:
			image.save_png("user://step7_offline.png")

	# An ad that fails to show (or is closed early) grants nothing and keeps the popup.
	base.set("_awaiting_rewarded", true)
	base.call("_on_claim_offline_x2")
	AdService.call("_on_rewarded_failed_to_show")
	_check(
		popup.visible and SaveManager.pending_offline == 2400000.0 and GameState.cash == 0.0 and not bool(base.get("_awaiting_rewarded")),
		"offline: a double tap or failed ad grants nothing and keeps the popup open"
	)

	var cash_before := GameState.cash
	await base.call("_on_claim_offline_x2")
	_check(absf(GameState.cash - (cash_before + 4800000.0)) < 0.5, "offline: x2 claim added $4.8M")
	_check(not popup.visible, "offline: popup closed")
	_check(SaveManager.pending_offline == 0.0, "offline: pending cleared")

	if _failures == 0:
		print("OFFLINE TEST: PASS")
		get_tree().quit(0)
	else:
		print("OFFLINE TEST: FAIL (%d)" % _failures)
		get_tree().quit(1)


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_failures += 1
		push_error("  FAIL  " + label)
