extends Control

## Raid screen (Figma 10 and 11b): the 3D raid diorama in a frame, the ENEMY BASES and
## REVENGE sections (avatar, what the player gets, LAUNCH / WAIT / LOCKED), the launch
## animation and the RAID SUCCESS pop-up.

## Raid world height on the 1080 canvas (layout.sub-screen.raid-world-height).
const WORLD_HEIGHT := 396.0

var world: RaidWorld
var result_popup: Control
var _result_amount: Label
var _result_name: Label
var _result_avatar: PanelContainer
var _refs: Dictionary
var _world_clip: Control
var _world_view: SubViewportContainer
var _sub_viewport: SubViewport
var _enemies: Dictionary
var _revenge: Dictionary
var _raiding: bool = false
var _launch_buttons: Array[Button] = []
## {"button", "target", "revenge"} for buttons waiting out a cooldown.
var _cooldown_widgets: Array[Dictionary] = []


func _ready() -> void:
	_refs = UiKit.screen(self, "RAID", "nav_raid")
	var column := (_refs["content"] as Control).get_parent().get_parent() as VBoxContainer
	_build_world(column)
	var content := _refs["content"] as VBoxContainer
	_enemies = UiKit.section(content, "ENEMY BASES", "nav_raid", "New bases in --")
	_revenge = UiKit.section(content, "REVENGE", "revenge", "They raided you", "raided")
	_build_result_popup()

	RaidService.targets_refreshed.connect(_refresh_targets)
	GameState.cash_changed.connect(func(_cash: float) -> void: UiKit.update_cash(_refs))
	Economy.income_granted.connect(func(_amount: float) -> void: UiKit.update_cash(_refs))
	_refresh_targets()
	var clock := Timer.new()
	clock.wait_time = 1.0
	clock.autostart = true
	clock.timeout.connect(_tick)
	add_child(clock)
	_tick()


func _build_world(column: VBoxContainer) -> void:
	var frame := PanelContainer.new()
	frame.theme_type_variation = &"PanelSection"
	frame.custom_minimum_size.y = WORLD_HEIGHT
	column.add_child(frame)
	column.move_child(frame, 1)
	_world_clip = Control.new()
	_world_clip.clip_contents = true
	_world_clip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_world_clip.size_flags_vertical = Control.SIZE_EXPAND_FILL
	frame.add_child(_world_clip)
	_world_view = SubViewportContainer.new()
	_world_view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_world_view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_world_clip.add_child(_world_view)
	_sub_viewport = SubViewport.new()
	_sub_viewport.own_world_3d = true
	_sub_viewport.handle_input_locally = false
	_sub_viewport.size = Vector2i(2, 2)
	_sub_viewport.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	_world_view.add_child(_sub_viewport)
	world = RaidWorld.new()
	world.name = "RaidWorld"
	_sub_viewport.add_child(world)
	world.setup(AudioManager.is_low_quality(), GameState.highest_tier_reached)
	_world_clip.resized.connect(_sync_viewport_size)
	get_viewport().size_changed.connect(_sync_viewport_size)
	_sync_viewport_size.call_deferred()


func _sync_viewport_size() -> void:
	if _sub_viewport == null:
		return
	# Driven from the clip wrapper: a SubViewportContainer's minimum size follows its
	# SubViewport, so reading the container would lock the view at its first size.
	var target := Vector2i(maxi(2, int(_world_clip.size.x)), maxi(2, int(_world_clip.size.y)))
	if _sub_viewport.size != target:
		_sub_viewport.size = target
	# Layout units are 1080 wide (canvas_items stretch); render 3D at real screen pixels.
	_sub_viewport.scaling_3d_scale = clampf(
		float(DisplayServer.window_get_size().x) / get_viewport().get_visible_rect().size.x, 0.5, 1.0
	) * (0.75 if AudioManager.is_low_quality() else 1.0)
	world.fit_camera(target)


func _tick() -> void:
	var timer := RaidService.get("_refresh_timer") as Timer
	if timer != null:
		var left := int(ceil(timer.time_left))
		(_enemies["caption"] as Label).text = "New bases in %d:%02d" % [left / 60, left % 60]
	var now := Time.get_unix_time_from_system()
	for entry in _cooldown_widgets:
		var button := entry["button"] as Button
		if not is_instance_valid(button):
			continue
		var remaining := float((entry["target"] as Dictionary).get("cooldown_until", 0.0)) - now
		if remaining <= 0.0:
			_refresh_targets()
			return
		(button.find_child("Text", true, false) as Label).text = "WAIT %ds" % int(ceil(remaining))


func _refresh_targets() -> void:
	for section: Dictionary in [_enemies, _revenge]:
		for child in (section["rows"] as VBoxContainer).get_children():
			child.queue_free()
	_launch_buttons.clear()
	_cooldown_widgets.clear()
	var normal := 0
	var revenge := 0
	for target in RaidService.get_targets():
		if not (target is Dictionary):
			continue
		var is_revenge := bool(target.get("is_revenge", false))
		_add_target_row(target as Dictionary, is_revenge)
		if is_revenge:
			revenge += 1
		else:
			normal += 1
	if normal == 0:
		(_enemies["rows"] as VBoxContainer).add_child(UiKit.label("No targets right now. New bases come soon.", &"MutedLabel"))
	if revenge == 0:
		(_revenge["rows"] as VBoxContainer).add_child(UiKit.label("Nobody has raided you yet.", &"MutedLabel"))


## The avatar colour and emblem of a target, stable for its id.
func _look(target: Dictionary) -> Array:
	var colour := absi(hash(str(target.get("id", "")))) % 8 + 1
	var emblem := absi(hash(str(target.get("name", "")) + "emblem")) % 8 + 1
	return [UiKit.color(StringName("avatar_%d" % colour)), "emblem_%d" % emblem]


func _add_target_row(target: Dictionary, is_revenge: bool) -> void:
	var rows := (_revenge if is_revenge else _enemies)["rows"] as VBoxContainer
	var locked := bool(target.get("locked", false))
	var now := Time.get_unix_time_from_system()
	var cooldown := float(target.get("cooldown_until", 0.0))
	var trailing: Control
	if locked:
		trailing = UiKit.tag("LOCKED", "lock_small", UiKit.color(&"text_muted"))
	elif now < cooldown:
		var wait := UiKit.button("WAIT %ds" % int(ceil(cooldown - now)), &"RecessedButton", "timer")
		wait.disabled = true
		_cooldown_widgets.append({"button": wait, "target": target, "revenge": is_revenge})
		trailing = wait
	else:
		var launch := UiKit.button("REVENGE" if is_revenge else "LAUNCH", &"OrangeButton", "" if is_revenge else "nav_raid")
		launch.pressed.connect(_on_launch.bind(target.duplicate()))
		launch.disabled = _raiding
		_launch_buttons.append(launch)
		trailing = launch
	var look := _look(target)
	var avatar := UiKit.avatar(look[0], look[1])
	var row := UiKit.row(rows, "", str(target.get("name", "Base")), "", trailing, avatar)
	# The row shows what the player gets: STEAL_FRACTION of the target's loot.
	var payout := maxf(float(target.get("cash", 0.0)) * RaidService.STEAL_FRACTION, 1.0)
	(row["body"] as VBoxContainer).add_child(UiKit.parts([
		["TAKE BACK" if is_revenge else "YOU GET", &"MutedLabel"], ["loot", &"icon"],
		["+$" + Economy.format_number(payout), &"GoldLabel"],
	]))
	if locked:
		avatar.modulate.a = 0.5
		(row["body"] as Control).modulate.a = 0.6


func _on_launch(target: Dictionary) -> void:
	if _raiding or bool(target.get("locked", false)):
		return
	if Time.get_unix_time_from_system() < float(target.get("cooldown_until", 0.0)):
		return
	_raiding = true
	for button in _launch_buttons:
		button.disabled = true
	var stolen := maxf(float(target.get("cash", 0.0)) * RaidService.STEAL_FRACTION, 1.0)
	AudioManager.play_sfx("raid")
	await world.launch()
	GameState.add_cash(stolen)
	var mission_manager := get_node_or_null("/root/MissionManager")
	if mission_manager != null:
		mission_manager.call("on_raid")
	# Consume the loot and start a short cooldown.
	for entry in RaidService.targets:
		if entry is Dictionary and str(entry.get("id", "")) == str(target.get("id", "")):
			entry["cash"] = maxf(float(entry.get("cash", 0.0)) - stolen, 0.0)
			entry["cooldown_until"] = Time.get_unix_time_from_system() + 30.0
	SaveManager.save()
	_show_result(target, stolen)
	_raiding = false
	_refresh_targets()


# --- Result pop-up ---------------------------------------------------------------

func _build_result_popup() -> void:
	result_popup = Control.new()
	result_popup.name = "ResultPopup"
	result_popup.visible = false
	result_popup.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# On the shell's Overlay, above the nav, so the dim covers the whole screen.
	var main := find_parent("Main")
	var overlay := main.get_node_or_null("Overlay") as Control if main != null else null
	(overlay if overlay != null else self).add_child(result_popup)
	var dim := ColorRect.new()
	dim.color = UiKit.color(&"dim")
	dim.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	result_popup.add_child(dim)
	var centre := CenterContainer.new()
	centre.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	result_popup.add_child(centre)
	var panel := PanelContainer.new()
	panel.theme_type_variation = &"PanelPopup"
	panel.custom_minimum_size = Vector2(936, 0)
	centre.add_child(panel)
	var box := UiKit.vbox(UiKit.num(&"space_5"))
	panel.add_child(box)
	var ribbon := PanelContainer.new()
	ribbon.theme_type_variation = &"PanelRibbon"
	ribbon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	ribbon.add_child(UiKit.label("RAID SUCCESS!", &"TitleLabel"))
	box.add_child(ribbon)
	var who := UiKit.hbox(UiKit.num(&"space_3"))
	who.alignment = BoxContainer.ALIGNMENT_CENTER
	box.add_child(who)
	_result_avatar = UiKit.avatar(Color.WHITE, "emblem_1")
	_result_avatar.custom_minimum_size = Vector2(96, 96)
	who.add_child(_result_avatar)
	var names := UiKit.vbox(-6)
	who.add_child(names)
	names.add_child(UiKit.label("YOU RAIDED", &"LockedLabel"))
	_result_name = UiKit.label("", &"WhiteLabel")
	names.add_child(_result_name)
	var well := PanelContainer.new()
	well.theme_type_variation = &"PanelInset"
	well.custom_minimum_size.y = 192
	box.add_child(well)
	var amount_row := UiKit.hbox(UiKit.num(&"space_3"))
	amount_row.alignment = BoxContainer.ALIGNMENT_CENTER
	well.add_child(amount_row)
	amount_row.add_child(UiKit.icon("loot", 84))
	_result_amount = UiKit.label("+$0", &"BigGold")
	amount_row.add_child(_result_amount)
	# Figma 11b: without the "double loot" ad button, which is not connected to an ad yet.
	var ok := UiKit.button("TAKE THE LOOT", &"GreenButton", "", 0.0)
	ok.custom_minimum_size.y = 156
	ok.pressed.connect(_close_result)
	box.add_child(ok)


func _show_result(target: Dictionary, stolen: float) -> void:
	var look := _look(target)
	var style := _result_avatar.get_theme_stylebox(&"panel").duplicate() as StyleBoxFlat
	style.bg_color = look[0]
	_result_avatar.add_theme_stylebox_override(&"panel", style)
	(_result_avatar.get_child(0) as UiIcon).kind = look[1]
	_result_name.text = str(target.get("name", "Base"))
	_result_amount.text = "+$" + Economy.format_number(stolen)
	result_popup.visible = true


func _exit_tree() -> void:
	# The pop-up may live on the shell's Overlay: it leaves with this screen.
	if is_instance_valid(result_popup) and result_popup.get_parent() != self:
		result_popup.queue_free()


func _close_result() -> void:
	result_popup.visible = false
	world.reset_raid()
