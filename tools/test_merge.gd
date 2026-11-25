extends Node

## Dev-only integration test for the 3D drag / merge / swap flow.
## Run: godot --headless --path . tools/test_merge.tscn

var _failures: int = 0
var _base: Control


func _ready() -> void:
	if not SaveManager.save_path.begins_with("user://test_"):
		push_error("Refusing to run: SaveManager is not on test files")
		get_tree().quit(1)
		return
	var packed: PackedScene = load("res://scenes/main.tscn")
	if packed == null:
		push_error("Missing main scene")
		get_tree().quit(1)
		return
	add_child(packed.instantiate())
	_run.call_deferred()


func _run() -> void:
	await get_tree().process_frame
	await get_tree().process_frame
	await get_tree().process_frame
	_base = get_tree().root.find_child("BaseScreen", true, false) as Control
	if _base == null:
		push_error("BaseScreen not found")
		get_tree().quit(1)
		return

	# Deterministic board: bomb at 0, bomb at 1, bomb at 2.
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	GameState.slots[0] = 1
	GameState.slots[1] = 2
	GameState.slots[2] = 1
	_base.call("_refresh_all_slots")
	await get_tree().create_timer(0.25).timeout

	# 1. Move 0 -> 3.
	await _drag(0, 3)
	_check(GameState.slots[3] == 1, "move: slot 3 has tier 1")
	_check(GameState.slots[0] == 0, "move: slot 0 emptied")

	# 2. Merge 3 (tier 1) into 2 (tier 1) -> tier 2.
	await _drag(3, 2)
	_check(GameState.slots[2] == 2, "merge: slot 2 became tier 2")
	_check(GameState.slots[3] == 0, "merge: slot 3 emptied")
	var bombs: Array = _base.get("slot_bombs")
	_check(bombs[2] != null, "merge: new bomb visual exists")
	_check(GameState.tiers.size() == 100, "data: 100 tiers loaded")

	# 3. Swap two different tiers.
	GameState.slots[0] = 3
	GameState.slots[1] = 2
	GameState.slots[2] = 0
	_base.call("_refresh_all_slots")
	await get_tree().create_timer(0.25).timeout
	await _drag(0, 1)
	_check(GameState.slots[0] == 2, "swap: slot 0 holds old slot 1 tier")
	_check(GameState.slots[1] == 3, "swap: slot 1 holds old slot 0 tier")

	# 4. High-tier merge: 99 + 99 -> 100.
	GameState.slots[0] = 99
	GameState.slots[1] = 99
	GameState.slots[2] = 0
	GameState.slots[3] = 0
	_base.call("_refresh_all_slots")
	await get_tree().create_timer(0.25).timeout
	await _drag(0, 1)
	_check(GameState.slots[1] == 100, "merge: tier 99 + 99 became tier 100")
	_check(GameState.slots[0] == 0, "merge: source slot emptied")
	var milestone_label := _base.get("milestone_label") as Label
	_check(milestone_label != null and milestone_label.text.to_upper().contains("SINGULARITY"), "milestone: Singularity toast shown")

	# 5. Merging two max-tier bombs must not consume them.
	GameState.slots[0] = 100
	GameState.slots[1] = 100
	_base.call("_refresh_all_slots")
	await get_tree().create_timer(0.25).timeout
	await _drag(0, 1)
	_check(GameState.slots[0] == 100 and GameState.slots[1] == 100, "max tier: 100 + 100 stays 100")

	# 6. Tap-to-select + SELL button: the selected bomb is cashed in.
	(_base.get("_auto_timer") as Timer).stop()
	for i in range(GameState.slot_count):
		GameState.slots[i] = 0
	GameState.slots[0] = 4
	_base.call("_refresh_all_slots")
	await get_tree().create_timer(0.25).timeout
	GameState.cash = 0.0
	GameState.cash_changed.emit(GameState.cash)
	await _tap(0)
	var sell_button := _base.get("sell_button") as Button
	_check(int(_base.get("_selected_slot")) == 0, "sell: tap selects the bomb")
	_check(sell_button != null and not sell_button.disabled, "sell: button enabled by selection")
	_check(GameState.slots[0] == 4, "sell: selecting does not move the bomb")
	sell_button.emit_signal("pressed")
	await get_tree().create_timer(0.5).timeout
	_check(GameState.slots[0] == 0, "sell: slot emptied")
	_check((_base.get("slot_bombs") as Array)[0] == null, "sell: bomb visual removed")
	_check(GameState.cash >= 240.0, "sell: cash granted")
	_check(int(_base.get("_selected_slot")) == -1, "sell: selection cleared")
	# The sell-bin highlight must not edit the bin's shared, cached materials.
	var world := _base.get("world") as BaseWorld
	var mark := world.find_child("SellMark", true, false) as MeshInstance3D
	world.set_sell_highlight(true)
	world.set_sell_highlight(false)
	_check(
		# The code-built mark glows by emission; the Blender coin is on the shared glow material.
		mark != null and mark.material_overlay == null and (mark.material_override == null
			or (mark.material_override as StandardMaterial3D).emission_enabled),
		"sell bin: highlight leaves the $ mark's own glow on"
	)

	# Picking: slot 0 lies straight behind slot 3 on screen. A tap just under the label of a
	# tall rocket (the tier 4 model) in slot 3 must select it, not slot 0 behind it.
	GameState.slots[0] = 1
	GameState.slots[3] = 4
	_base.call("_refresh_all_slots")
	await get_tree().create_timer(0.25).timeout
	var rocket := (_base.get("slot_bombs") as Array)[3] as Bomb
	var nose := (rocket.get_node("Bob/TierLabel") as Node3D).global_position - Vector3(0.0, 0.35, 0.0)
	var nose_tap := _local_for_point(nose)
	_base.call("_try_start_drag", nose_tap)
	await get_tree().process_frame
	_base.call("_finish_drag", nose_tap)
	await get_tree().create_timer(0.4).timeout
	_check(int(_base.get("_selected_slot")) == 3, "pick: a tap on a rocket's nose selects that rocket")
	_base.call("_clear_selection")

	# 7. Lock button spends cash and starts the shield countdown.
	GameState.cash = 1000.0
	GameState.cash_changed.emit(GameState.cash)
	GameState.lock_until = 0.0
	GameState.lock_cooldown_until = 0.0
	var lock_button := _base.get("lock_button") as Button
	lock_button.emit_signal("pressed")
	await get_tree().process_frame
	_check(GameState.lock_until > Time.get_unix_time_from_system(), "lock: shield countdown started")
	_check(GameState.cash == 500.0, "lock: $500 deducted")

	if DisplayServer.get_name() != "headless":
		# Visual QA snapshot of a board spanning the new tier range.
		(_base.get("tutorial_popup") as Control).visible = false
		(_base.get("daily_popup") as Control).visible = false
		(_base.get("offline_popup") as Control).visible = false
		SaveManager.pending_offline = 0.0
		GameState.cash = 28800.0
		GameState.cash_changed.emit(GameState.cash)
		var showcase := [1, 2, 3, 4, 5, 50]
		for i in range(GameState.slot_count):
			GameState.slots[i] = showcase[i]
		_base.call("_refresh_all_slots")
		await get_tree().create_timer(0.8).timeout
		var board_image := get_viewport().get_texture().get_image()
		if board_image != null:
			board_image.save_png("user://step9_board.png")
		# Snapshot the tier-100 Singularity merge.
		for i in range(GameState.slot_count):
			GameState.slots[i] = 0
		GameState.slots[0] = 99
		GameState.slots[1] = 99
		_base.call("_refresh_all_slots")
		await get_tree().create_timer(0.3).timeout
		_base.set("_drag_from", 0)
		_base.set("_drag_tier", 99)
		_base.set("_drag_bomb", (_base.get("slot_bombs") as Array)[0])
		(_base.get("slot_bombs") as Array)[0] = null
		_base.call("_merge_into", 1)
		await get_tree().create_timer(0.20).timeout
		var fx_image := get_viewport().get_texture().get_image()
		if fx_image != null:
			fx_image.save_png("user://step9_singularity_merge.png")
		await get_tree().create_timer(1.2).timeout

	if _failures == 0:
		print("MERGE TEST: PASS")
		get_tree().quit(0)
	else:
		print("MERGE TEST: FAIL (%d)" % _failures)
		get_tree().quit(1)


func _drag(from_slot: int, to_slot: int) -> void:
	var from_pos: Vector2 = _local_for_slot(from_slot)
	var to_pos: Vector2 = _local_for_slot(to_slot)
	_base.call("_try_start_drag", from_pos)
	await get_tree().process_frame
	_base.call("_move_drag", to_pos)
	await get_tree().process_frame
	_base.call("_finish_drag", to_pos)
	await get_tree().create_timer(0.9).timeout


func _tap(slot: int) -> void:
	var pos: Vector2 = _local_for_slot(slot)
	_base.call("_try_start_drag", pos)
	await get_tree().process_frame
	_base.call("_finish_drag", pos)
	await get_tree().create_timer(0.4).timeout


func _local_for_slot(slot: int) -> Vector2:
	return _local_for_point((_base.get("world") as BaseWorld).slot_position(slot))


func _local_for_point(world_pos: Vector3) -> Vector2:
	var camera := (_base.get("world") as BaseWorld).camera
	var viewport_size: Vector2i = (_base.get("sub_viewport") as SubViewport).size
	var container_size: Vector2 = (_base.get("world_view") as SubViewportContainer).size
	var viewport_pos := camera.unproject_position(world_pos)
	return Vector2(
		viewport_pos.x / float(viewport_size.x) * container_size.x,
		viewport_pos.y / float(viewport_size.y) * container_size.y
	)


func _check(condition: bool, label: String) -> void:
	if condition:
		print("  ok  ", label)
	else:
		_failures += 1
		push_error("  FAIL  " + label)
