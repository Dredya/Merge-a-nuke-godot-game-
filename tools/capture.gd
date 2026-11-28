extends SceneTree

## Dev-only screenshot helper:
## godot --path . --script tools/capture.gd -- <scene path> <output png> [screen|-] [scenario] [WxH]
## Scenarios set up the state of the Figma mock-ups (on the throwaway test save) and
## pretend the frames' drawn safe insets (96 top, 48 bottom): "demo" (a board and
## $198K), "selected" (demo with a bomb selected), "offline" (demo + offline pop-up), "models"
## (demo with the approved slice's board: tiers 1, 4, 6, -, 22, 25, all Blender models),
## "launch" and "impact" (demo, then the raid missile, tier 4, mid-flight or just after the hit;
## pass "raid" as the screen), "daily", "tutorial" (step 2) and "toasts" (raided + milestone).
## WxH (canvas px, e.g. 1080x2400) renders into an off-screen viewport of that size,
## so the capture is not limited by the monitor; run the window 1080 wide so the 3D
## renders at full scale.

var _frames: int = 0
var _scene_path: String = "res://scenes/main.tscn"
var _output_path: String = "user://capture.png"
var _switch_screen: String = ""
var _scenario: String = ""
var _target: Viewport
var _launch_ms: int = 0


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		_scene_path = args[0]
	if args.size() > 1:
		_output_path = args[1]
	if args.size() > 2 and args[2] != "-":
		_switch_screen = args[2]
	if args.size() > 3:
		_scenario = args[3]
	var packed: PackedScene = load(_scene_path)
	if packed == null:
		return
	var scene := packed.instantiate()
	if not _scenario.is_empty():
		_apply_scenario()
		scene.set("debug_insets", Vector4(0.0, 96.0, 0.0, 48.0))
	_target = root
	if args.size() > 4:
		var size := args[4].split("x")
		var canvas := SubViewport.new()
		canvas.size = Vector2i(int(size[0]), int(size[1]))
		canvas.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		root.add_child(canvas)
		_target = canvas
	_target.add_child(scene)


func _apply_scenario() -> void:
	var game_state := root.get_node("GameState")
	game_state.set("tutorial_completed", true)
	game_state.set("daily_claimed_date", Time.get_date_string_from_system())
	game_state.set("cash", 198000.0)
	game_state.set("highest_tier_reached", 4)
	if _scenario == "offline":
		root.get_node("SaveManager").set("pending_offline", 2400000.0)
		root.get_node("SaveManager").set("pending_offline_seconds", 18720.0)


func _process(_delta: float) -> bool:
	_frames += 1
	if _frames == 2 and not _scenario.is_empty():
		# After the autoloads' _ready (which clears the board): the mock-up's bombs
		# and a finished mission, so the Shop badge shows.
		var game_state := root.get_node("GameState")
		var slots: Array[int] = [1, 2, 4, 2, 1, 0]
		if _scenario == "models":
			slots.assign([1, 4, 6, 0, 22, 25])
		game_state.set("slots", slots)
		(game_state.get("mission_progress") as Dictionary)["merge_10"] = 10
		game_state.emit_signal("slots_changed")
		game_state.emit_signal("cash_changed", game_state.get("cash"))
	if _frames == 20 and not _switch_screen.is_empty():
		var main := root.find_child("Main", true, false)
		if main != null:
			main.call("show_screen", _switch_screen)
	if _frames == 20 and _scenario == "selected":
		var base := root.find_child("BaseScreen", true, false)
		if base != null:
			base.call("_select_slot", 1)
	if _frames == 22 and _scenario in ["daily", "tutorial", "toasts"]:
		var base := root.find_child("BaseScreen", true, false)
		if _scenario == "daily":
			base.call("_show_daily", 3, 50000.0)
		elif _scenario == "tutorial":
			base.set("_tutorial_step", 1)
			base.call("_show_tutorial_step")
		else:
			root.get_node("RaidService").emit_signal("player_raided", 12400.0)
			base.call("_show_milestone", 25)
	if _frames == 30 and _scenario in ["launch", "impact"]:
		var raid := root.find_child("RaidScreen", true, false)
		# The raid plays in the full-screen raid view, as LAUNCH opens it.
		var target: Dictionary = {}
		for entry in root.get_node("RaidService").call("get_targets"):
			if entry is Dictionary and not bool(entry.get("locked", false)):
				target = entry
				break
		(raid.call("open_raid_view", target) as Node).call("launch")
		_launch_ms = Time.get_ticks_msec()
	if _launch_ms > 0:
		# The flight takes 1.2 s: mid-flight at 0.72 s, the mushroom near full size at 1.75 s.
		if Time.get_ticks_msec() - _launch_ms < (720 if _scenario == "launch" else 1750):
			return false
	elif _frames < 55:
		return false
	var image := _target.get_texture().get_image()
	if image != null:
		image.save_png(_output_path)
		print("Saved capture: ", _output_path)
	quit()
	return true
