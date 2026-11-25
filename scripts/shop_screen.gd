extends Control

## Shop (Figma 14): the DAILY REWARD section (streak day, progress through the week, a
## claim button) and the MISSIONS section (one row per mission with its progress and
## reward). Bombs arrive for free on the base. Debug builds also show the stub BUY CASH
## section; release builds hide it until real Google Play Billing exists.

## Lead icon per mission type.
const MISSION_ICONS := {"merge": "mission", "raid": "nav_raid", "earn": "cash"}

var _refs: Dictionary
var _daily: Dictionary
var _missions: Dictionary
var _clock: Timer


func _ready() -> void:
	_refs = UiKit.screen(self, "SHOP", "nav_shop")
	var content := _refs["content"] as VBoxContainer
	_daily = UiKit.section(content, "DAILY REWARD", "nav_shop", "Next in --")
	_missions = UiKit.section(content, "MISSIONS", "mission", "Resets in --")
	if OS.is_debug_build():
		_build_iap(UiKit.section(content, "BUY CASH (DEBUG)", "cash")["rows"])
	GameState.cash_changed.connect(func(_cash: float) -> void: UiKit.update_cash(_refs))
	Economy.income_granted.connect(func(_amount: float) -> void: UiKit.update_cash(_refs))
	MissionManager.mission_progress_changed.connect(func(_id: String, _p: int) -> void: _refresh_missions())
	IAPService.purchase_completed.connect(_on_iap_completed)
	_clock = Timer.new()
	_clock.wait_time = 1.0
	_clock.autostart = true
	_clock.timeout.connect(_update_clock)
	add_child(_clock)
	_refresh_all()


func _refresh_all() -> void:
	UiKit.update_cash(_refs)
	_refresh_daily()
	_refresh_missions()
	_update_clock()


## Time left until the next calendar day (daily reward and missions both reset then).
func _update_clock() -> void:
	var now := Time.get_datetime_dict_from_system()
	var left := 86400 - (int(now["hour"]) * 3600 + int(now["minute"]) * 60 + int(now["second"]))
	var text := "%dh %dm" % [left / 3600, (left % 3600) / 60]
	(_daily["caption"] as Label).text = "Next in " + text
	(_missions["caption"] as Label).text = "Resets in " + text


func _refresh_daily() -> void:
	var rows := _daily["rows"] as VBoxContainer
	for child in rows.get_children():
		child.queue_free()
	var day := maxi(GameState.daily_streak, 1)
	var week_day := (day - 1) % 7 + 1
	var claimed := GameState.daily_claimed_date == Time.get_date_string_from_system()
	var trailing: Control
	if claimed:
		trailing = UiKit.tag("CLAIMED", "check", UiKit.color(&"live"))
	else:
		var claim := UiKit.price_button("CLAIM", "+$" + Economy.format_number(DailyRewardManager.get_reward_amount(day)))
		claim.pressed.connect(_on_claim_daily)
		trailing = claim
	var row := UiKit.row(rows, "streak", "Day %d reward" % day, "", trailing)
	var line := UiKit.hbox(UiKit.num(&"space_3"))
	var bar := UiKit.progress(float(week_day), 7.0)
	bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.add_child(bar)
	line.add_child(UiKit.label("%d / 7 days" % week_day, &"MutedLabel"))
	(row["body"] as VBoxContainer).add_child(line)


func _refresh_missions() -> void:
	var rows := _missions["rows"] as VBoxContainer
	for child in rows.get_children():
		child.queue_free()
	var missions := MissionManager.get_missions()
	if missions.is_empty():
		rows.add_child(UiKit.label("No missions today.", &"MutedLabel"))
		return
	for mission in missions:
		if mission is Dictionary:
			_add_mission_row(rows, mission as Dictionary)


func _add_mission_row(rows: VBoxContainer, mission: Dictionary) -> void:
	var id := str(mission.get("id", ""))
	var target := int(mission.get("target", 1))
	var progress := int(GameState.mission_progress.get(id, 0))
	var claimed := bool(GameState.mission_claimed.get(id, false))
	var trailing: Control
	if claimed:
		trailing = UiKit.tag("CLAIMED", "check", UiKit.color(&"live"))
	else:
		var claim := UiKit.price_button("CLAIM", "+$" + Economy.format_number(MissionManager.get_reward(mission)))
		claim.pressed.connect(_on_claim_mission.bind(id))
		UiKit.set_affordable(claim, progress >= target, &"GreenButton", false)
		claim.disabled = progress < target
		trailing = claim
	var lead := str(MISSION_ICONS.get(str(mission.get("type", "")), "mission"))
	var row := UiKit.row(rows, lead, str(mission.get("name", id)), "", trailing)
	var line := UiKit.hbox(UiKit.num(&"space_3"))
	var bar := UiKit.progress(float(mini(progress, target)), float(target))
	bar.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	line.add_child(bar)
	line.add_child(UiKit.label("Done" if claimed else "%d / %d" % [mini(progress, target), target], &"MutedLabel"))
	(row["body"] as VBoxContainer).add_child(line)


func _on_claim_daily() -> void:
	if GameState.daily_claimed_date == Time.get_date_string_from_system():
		return
	DailyRewardManager.claim()
	_refresh_daily()
	UiKit.update_cash(_refs)


func _on_claim_mission(id: String) -> void:
	MissionManager.claim(id)
	_refresh_missions()


# --- Debug-only stub purchases ------------------------------------------------

func _build_iap(rows: VBoxContainer) -> void:
	for product in IAPService.get_products():
		if not (product is Dictionary):
			continue
		var pid := str(product.get("id", ""))
		var get_button := UiKit.button(str(product.get("label", "GET")), &"GreenButton")
		get_button.pressed.connect(IAPService.purchase.bind(pid))
		UiKit.row(rows, "cash", str(product.get("name", pid)),
			"+$" + Economy.format_number(IAPService.get_reward_for(product as Dictionary)), get_button)


func _on_iap_completed(product_id: String) -> void:
	var reward := IAPService.get_reward(product_id)
	if reward > 0.0:
		GameState.add_cash(reward)
	UiKit.update_cash(_refs)
