extends Node

## Dev-only integration test for the raid screen and 3D launch animation.
## Run: godot --headless --path . tools/test_raid.tscn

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
	var main := find_child("Main", true, false)
	if main == null:
		push_error("Main not found")
		get_tree().quit(1)
		return
	# Inject a revenge target so the gold REVENGE section is exercised visually.
	RaidService.targets.append({
		"id": "rev_test",
		"name": "Revenge Base",
		"cash": 5000.0,
		"locked": false,
		"cooldown_until": 0.0,
		"is_revenge": true,
	})
	# The raid diorama must show the player's biggest bomb, not a fixed tier.
	var original_highest := GameState.highest_tier_reached
	GameState.highest_tier_reached = 42
	main.call("show_screen", "raid")
	await get_tree().process_frame
	await get_tree().process_frame
	var raid := get_tree().root.find_child("RaidScreen", true, false)
	if raid == null:
		push_error("RaidScreen not found")
		get_tree().quit(1)
		return
	var raid_world = raid.get("world")
	var missile = raid_world.get("missile") if raid_world != null else null
	_check(missile != null and (missile as Bomb).tier == 42, "raid: missile shows player's biggest bomb")
	GameState.highest_tier_reached = original_highest

	var target: Dictionary = {}
	for entry in RaidService.get_targets():
		if entry is Dictionary and not bool(entry.get("locked", false)):
			target = entry.duplicate()
			break
	if target.is_empty():
		push_error("No unlocked raid target")
		get_tree().quit(1)
		return

	var cash_before := GameState.cash
	var expected := maxf(float(target.get("cash", 0.0)) * RaidService.STEAL_FRACTION, 1.0)
	await raid.call("_on_launch", target)
	await get_tree().create_timer(0.2).timeout
	_check(GameState.cash >= cash_before + expected - 0.01, "raid: cash granted")
	_check((raid.get("result_popup") as Control).visible, "raid: result popup visible")
	var cooldown_ok := false
	for entry in RaidService.targets:
		if entry is Dictionary and str(entry.get("id", "")) == str(target.get("id", "")):
			cooldown_ok = float(entry.get("cooldown_until", 0.0)) > Time.get_unix_time_from_system()
	_check(cooldown_ok, "raid: target cooldown applied")
	var view := raid.get("_view") as Control
	_check(view != null and view.is_visible_in_tree(), "raid: the launch plays in the full-screen raid view")
	var popup := raid.get("result_popup") as Control
	_check(view != null and popup.get_index() > view.get_index(), "raid: the result pop-up sits above the raid view")

	if DisplayServer.get_name() != "headless":
		var image := get_viewport().get_texture().get_image()
		if image != null:
			image.save_png("user://step6_raid.png")
	raid.call("_close_result")
	await get_tree().create_timer(0.25).timeout
	_check(raid.get("_view") == null and not is_instance_valid(view), "raid: TAKE THE LOOT closes the raid view")
	if DisplayServer.get_name() != "headless":
		var list_image := get_viewport().get_texture().get_image()
		if list_image != null:
			list_image.save_png("user://step6_raid_list.png")

	if _failures == 0:
		print("RAID TEST: PASS")
		get_tree().quit(0)
	else:
		print("RAID TEST: FAIL (%d)" % _failures)
		get_tree().quit(1)


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_failures += 1
		push_error("  FAIL  " + label)
