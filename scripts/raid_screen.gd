extends Control

## Raid screen (Figma 10 and 11b): the 3D raid diorama in a frame, the ENEMY BASES and
## REVENGE sections (avatar, what the player gets, LAUNCH / WAIT / LOCKED), the RAID
## SUCCESS pop-up, and the full-screen raid view where the launch animation plays.

## Preview diorama height on the 1080 canvas.
const WORLD_HEIGHT := 560.0
## Launch site and target size: the preview, and the full-screen raid view.
const PREVIEW_SITES := 1.25
const VIEW_SITES := 1.45
## Full-screen camera: a smaller yaw than the preview's 45 stacks the launch site
## (bottom left) and the target (top right) so they fill a tall screen.
const VIEW_YAW := -38.0
const VIEW_PITCH := -38.0

var world: RaidWorld
var result_popup: Control
var _result_amount: Label
var _result_name: Label
var _result_avatar: PanelContainer
var _refs: Dictionary
## The preview diorama: {"clip", "viewport", "world", "yaw", "pitch"}.
var _preview: Dictionary
## The full-screen raid view while a raid plays (null otherwise) and its diorama.
var _view: Control
var _view_world: Dictionary
var _view_status: Label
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
	_preview = _make_world(frame, PREVIEW_SITES, 45.0, -32.0)
	world = _preview["world"] as RaidWorld


## A clipped SubViewport with its own RaidWorld, filling `parent`.
func _make_world(parent: Control, sites: float, yaw: float, pitch: float) -> Dictionary:
	var clip := Control.new()
	clip.clip_contents = true
	clip.mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	clip.size_flags_vertical = Control.SIZE_EXPAND_FILL
	parent.add_child(clip)
	if not (parent is Container):
		clip.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var view := SubViewportContainer.new()
	view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	view.mouse_filter = Control.MOUSE_FILTER_IGNORE
	clip.add_child(view)
	var sub := SubViewport.new()
	sub.own_world_3d = true
	sub.handle_input_locally = false
	sub.size = Vector2i(2, 2)
	sub.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	view.add_child(sub)
	var raid_world := RaidWorld.new()
	raid_world.name = "RaidWorld"
	sub.add_child(raid_world)
	raid_world.setup(AudioManager.is_low_quality(), GameState.highest_tier_reached, sites)
	var entry := {"clip": clip, "viewport": sub, "world": raid_world, "yaw": yaw, "pitch": pitch}
	# A lambda, not bind(): bound copies of one method count as the same callable.
	var sync := func() -> void: _sync_world(entry)
	entry["sync"] = sync
	clip.resized.connect(sync)
	get_viewport().size_changed.connect(sync)
	sync.call_deferred()
	return entry


func _sync_world(entry: Dictionary) -> void:
	var clip := entry["clip"] as Control
	if not is_instance_valid(clip):
		return
	var sub := entry["viewport"] as SubViewport
	# Driven from the clip wrapper: a SubViewportContainer's minimum size follows its
	# SubViewport, so reading the container would lock the view at its first size.
	var target := Vector2i(maxi(2, int(clip.size.x)), maxi(2, int(clip.size.y)))
	if sub.size != target:
		sub.size = target
	# Layout units are 1080 wide (canvas_items stretch); render 3D at real screen pixels.
	sub.scaling_3d_scale = clampf(
		float(DisplayServer.window_get_size().x) / get_viewport().get_visible_rect().size.x, 0.5, 1.0
	) * (0.75 if AudioManager.is_low_quality() else 1.0)
	(entry["world"] as RaidWorld).fit_camera(target, float(entry["yaw"]), float(entry["pitch"]))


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
	var raid_world := open_raid_view(target)
	# Two frames so the view has its size and the camera is fitted before the flight.
	await get_tree().process_frame
	await get_tree().process_frame
	AudioManager.play_sfx("raid")
	await raid_world.launch()
	if is_instance_valid(_view_status):
		_view_status.text = "DIRECT HIT!"
	GameState.add_cash(stolen)
	MissionManager.on_raid()
	# Consume the loot and start a short cooldown.
	for entry in RaidService.targets:
		if entry is Dictionary and str(entry.get("id", "")) == str(target.get("id", "")):
			entry["cash"] = maxf(float(entry.get("cash", 0.0)) - stolen, 0.0)
			entry["cooldown_until"] = Time.get_unix_time_from_system() + Economy.bal("raid_target_cooldown", 30.0)
	SaveManager.save()
	_show_result(target, stolen)
	_raiding = false
	_refresh_targets()


# --- Full-screen raid view ------------------------------------------------------

## Opens the raid view over the whole screen (nav included) for `target` and returns
## its world; the launch animation plays there. Closed with the result pop-up.
func open_raid_view(target: Dictionary) -> RaidWorld:
	_close_raid_view()
	var overlay := _overlay()
	_view = Control.new()
	_view.name = "RaidView"
	_view.mouse_filter = Control.MOUSE_FILTER_STOP
	(overlay if overlay != null else self).add_child(_view)
	_view.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var backdrop := ColorRect.new()
	backdrop.color = UiKit.color(&"ink")
	backdrop.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_view.add_child(backdrop)
	_view_world = _make_world(_view, VIEW_SITES, VIEW_YAW, VIEW_PITCH)

	# Header: who is being raided, under the status bar inset.
	var gap := UiKit.num(&"space_5")
	var top := MarginContainer.new()
	top.set_anchors_and_offsets_preset(Control.PRESET_TOP_WIDE)
	top.add_theme_constant_override("margin_left", gap)
	top.add_theme_constant_override("margin_right", gap)
	top.add_theme_constant_override("margin_top", _safe_top() + gap)
	_view.add_child(top)
	var header := PanelContainer.new()
	header.theme_type_variation = &"PanelSection"
	top.add_child(header)
	var who := UiKit.hbox(UiKit.num(&"space_4"))
	header.add_child(who)
	var look := _look(target)
	who.add_child(UiKit.avatar(look[0], look[1]))
	var names := UiKit.vbox(-6)
	names.alignment = BoxContainer.ALIGNMENT_CENTER
	who.add_child(names)
	names.add_child(UiKit.label("RAIDING", &"LockedLabel"))
	names.add_child(UiKit.label(str(target.get("name", "Base")), &"WhiteLabel"))

	# Status ribbon near the bottom: LAUNCHING... then DIRECT HIT!
	var bottom := MarginContainer.new()
	bottom.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	bottom.grow_vertical = Control.GROW_DIRECTION_BEGIN
	bottom.add_theme_constant_override("margin_bottom", _safe_bottom() + gap * 2)
	_view.add_child(bottom)
	var ribbon := PanelContainer.new()
	ribbon.theme_type_variation = &"PanelRibbon"
	ribbon.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	bottom.add_child(ribbon)
	_view_status = UiKit.label("LAUNCHING...", &"TitleLabel")
	ribbon.add_child(_view_status)

	# The result pop-up shares the overlay and must stay above the view.
	if result_popup.get_parent() == _view.get_parent():
		result_popup.get_parent().move_child(result_popup, -1)
	# The covered preview stops rendering while the view is up.
	(_preview["viewport"] as SubViewport).render_target_update_mode = SubViewport.UPDATE_DISABLED
	return _view_world["world"] as RaidWorld


func _close_raid_view() -> void:
	if is_instance_valid(_view):
		_view.queue_free()
	if _view_world.has("sync") and get_viewport().size_changed.is_connected(_view_world["sync"]):
		get_viewport().size_changed.disconnect(_view_world["sync"])
	_view = null
	_view_world = {}
	_view_status = null
	if not _preview.is_empty():
		(_preview["viewport"] as SubViewport).render_target_update_mode = SubViewport.UPDATE_ALWAYS


func _overlay() -> Control:
	var main := find_parent("Main")
	return main.get_node_or_null("Overlay") as Control if main != null else null


## Safe-area insets in canvas units, from the shell (0 outside it).
func _safe_top() -> int:
	var main := find_parent("Main")
	var safe := main.get("safe_area") as MarginContainer if main != null else null
	return safe.get_theme_constant(&"margin_top") if safe != null else 0


func _safe_bottom() -> int:
	var main := find_parent("Main")
	var nav := main.get("nav_margin") as MarginContainer if main != null else null
	return nav.get_theme_constant(&"margin_bottom") if nav != null else 0


# --- Result pop-up ---------------------------------------------------------------

func _build_result_popup() -> void:
	result_popup = Control.new()
	result_popup.name = "ResultPopup"
	result_popup.visible = false
	result_popup.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	# On the shell's Overlay, above the nav, so the dim covers the whole screen.
	var overlay := _overlay()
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
	if is_instance_valid(_view) and _view.get_parent() != self:
		_view.queue_free()


func _close_result() -> void:
	result_popup.visible = false
	_close_raid_view()
