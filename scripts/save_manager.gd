extends Node

## Autoload: versioned JSON save/load with atomic writes and offline earnings.

const SAVE_VERSION := 1
const MIN_OFFLINE_SECONDS := 60.0

signal offline_earnings_ready(amount: float)

var save_path := "user://save.json"
## Read by AudioManager and AdService; lives here so test runs redirect it too.
var settings_path := "user://settings.cfg"
var pending_offline: float = 0.0
var pending_offline_seconds: float = 0.0
var _last_save_time: float = 0.0
var _autosave_accum: float = 0.0
const AUTOSAVE_INTERVAL := 15.0


func _init() -> void:
	# Automated runs (every headless run, and any scene or script under tools/)
	# get throwaway files, so tests can never read or overwrite the player's save
	# or settings. Engine flags such as --quit-after are not in get_cmdline_args().
	var automated := DisplayServer.get_name() == "headless"
	for arg in OS.get_cmdline_args():
		if arg.replace("\\", "/").trim_prefix("res://").begins_with("tools/"):
			automated = true
	if automated:
		save_path = "user://test_save.json"
		settings_path = "user://test_settings.cfg"
		delete_save_files()
		if FileAccess.file_exists(settings_path):
			DirAccess.remove_absolute(settings_path)


func delete_save_files() -> void:
	for path: String in [save_path, save_path + ".tmp", save_path + ".bak"]:
		if FileAccess.file_exists(path):
			DirAccess.remove_absolute(path)


func _ready() -> void:
	_autosave_accum = 0.0
	load_save()


func _process(delta: float) -> void:
	# Frame-accumulated autosave so it cannot stall the way a Timer can.
	_autosave_accum += delta
	if _autosave_accum >= AUTOSAVE_INTERVAL:
		_autosave_accum = 0.0
		save()


func _notification(what: int) -> void:
	if what == NOTIFICATION_APPLICATION_PAUSED or what == NOTIFICATION_WM_CLOSE_REQUEST or what == NOTIFICATION_WM_GO_BACK_REQUEST:
		save()
		_last_save_time = Time.get_unix_time_from_system()
	if what == NOTIFICATION_APPLICATION_RESUMED:
		_handle_resume()


func save() -> void:
	var data := {
		"version": SAVE_VERSION,
		"cash": GameState.cash,
		"slot_count": GameState.slot_count,
		"slots": GameState.slots,
		"highest_tier_reached": GameState.highest_tier_reached,
		"prestige_level": GameState.prestige_level,
		"upgrade_levels": Economy.upgrade_levels,
		"lock_until": GameState.lock_until,
		"lock_cooldown_until": GameState.lock_cooldown_until,
		"daily_streak": GameState.daily_streak,
		"last_login_date": GameState.last_login_date,
		"daily_claimed_date": GameState.daily_claimed_date,
		"mission_progress": GameState.mission_progress,
		"mission_claimed": GameState.mission_claimed,
		"mission_last_reset_date": GameState.mission_last_reset_date,
		"tutorial_completed": GameState.tutorial_completed,
		"last_save_time": Time.get_unix_time_from_system(),
	}
	var json_text := JSON.stringify(data)
	# Write to a temp file first, verify it, then atomically promote it.
	var tmp_path := save_path + ".tmp"
	var bak_path := save_path + ".bak"
	var f := FileAccess.open(tmp_path, FileAccess.WRITE)
	if f == null:
		push_error("Failed to open temp save file")
		# Fall back to a direct write so progress is never lost.
		_write_direct(json_text)
		_last_save_time = Time.get_unix_time_from_system()
		return
	f.store_string(json_text)
	f.close()
	# Verify the temp file is readable and non-empty.
	var check := FileAccess.open(tmp_path, FileAccess.READ)
	if check == null or check.get_length() <= 0:
		push_error("Temp save file is empty or unreadable")
		if check != null:
			check.close()
		_write_direct(json_text)
		_last_save_time = Time.get_unix_time_from_system()
		return
	check.close()
	# Keep a backup of the previous save before promoting.
	if FileAccess.file_exists(save_path):
		# Copy current save to .bak (best-effort).
		var old_file := FileAccess.open(save_path, FileAccess.READ)
		if old_file != null:
			var old_text := old_file.get_as_text()
			old_file.close()
			var bak := FileAccess.open(bak_path, FileAccess.WRITE)
			if bak != null:
				bak.store_string(old_text)
				bak.close()
		# Promote tmp -> save. Remove destination first (some platforms require it).
		DirAccess.remove_absolute(save_path)
	var err := DirAccess.rename_absolute(tmp_path, save_path)
	if err != OK:
		push_error("Failed to rename save file: %d" % err)
		_write_direct(json_text)
	# Clean up the temp file if it still exists.
	if FileAccess.file_exists(tmp_path):
		DirAccess.remove_absolute(tmp_path)
	_last_save_time = Time.get_unix_time_from_system()


func _write_direct(json_text: String) -> void:
	var f := FileAccess.open(save_path, FileAccess.WRITE)
	if f == null:
		push_error("Failed to open save file for direct write")
		return
	f.store_string(json_text)
	f.close()


func load_save() -> void:
	# The newest valid file wins: save.json, or the backup when the primary is
	# missing or corrupt. (Scoring by progress used to resurrect stale backups and
	# undo a prestige.)
	var parsed: Variant = null
	for path: String in [save_path, save_path + ".bak"]:
		if FileAccess.file_exists(path):
			parsed = JSON.parse_string(FileAccess.get_file_as_string(path))
			if parsed is Dictionary:
				break
			push_error("Invalid save file format: " + path)
	if not (parsed is Dictionary):
		return
	var data := parsed as Dictionary
	# Version check (simple migration placeholder).
	var version := int(data.get("version", 0))
	if version != SAVE_VERSION:
		# For now, still attempt load.
		pass
	GameState.cash = float(data.get("cash", 0.0))
	# Apply upgrade levels before sizing the board: the grid size is derived from
	# the Grid Size upgrade, so a legacy or hand-edited save cannot grant free slots.
	for upgrade in Economy.upgrades:
		if upgrade is Dictionary:
			Economy.upgrade_levels[str(upgrade.get("id", ""))] = 0
	var saved_upgrades: Variant = data.get("upgrade_levels", {})
	if saved_upgrades is Dictionary:
		for k in saved_upgrades.keys():
			Economy.upgrade_levels[str(k)] = int(saved_upgrades[k])
	GameState.prestige_level = int(data.get("prestige_level", 0))
	Economy._recompute_multipliers()
	GameState.slots.resize(GameState.slot_count)
	var saved_slots: Variant = data.get("slots", [])
	var saved_size := 0
	if saved_slots is Array:
		saved_size = (saved_slots as Array).size()
		for i in range(min(saved_size, GameState.slots.size())):
			GameState.slots[i] = clampi(int((saved_slots as Array)[i]), 0, GameState.MAX_TIER)
	GameState.highest_tier_reached = int(data.get("highest_tier_reached", 0))
	for slot_tier in GameState.slots:
		GameState.highest_tier_reached = maxi(GameState.highest_tier_reached, slot_tier)
	# Old saves with fewer slots are migrated into the current board.
	for i in range(GameState.slots.size()):
		if i >= saved_size:
			GameState.slots[i] = 0
	GameState.lock_until = float(data.get("lock_until", 0.0))
	GameState.lock_cooldown_until = float(data.get("lock_cooldown_until", 0.0))
	GameState.daily_streak = int(data.get("daily_streak", 0))
	GameState.last_login_date = str(data.get("last_login_date", ""))
	GameState.daily_claimed_date = str(data.get("daily_claimed_date", ""))
	var mp: Variant = data.get("mission_progress", {})
	if mp is Dictionary:
		GameState.mission_progress = (mp as Dictionary).duplicate()
	var mc: Variant = data.get("mission_claimed", {})
	if mc is Dictionary:
		GameState.mission_claimed = (mc as Dictionary).duplicate()
	GameState.mission_last_reset_date = str(data.get("mission_last_reset_date", ""))
	GameState.tutorial_completed = bool(data.get("tutorial_completed", false))
	GameState.cash_changed.emit(GameState.cash)
	GameState.slots_changed.emit()
	Economy.upgrades_loaded.emit()
	# Restore the last save time so resume/offline earnings work.
	var last_time := float(data.get("last_save_time", 0.0))
	if last_time > 0.0:
		_last_save_time = last_time
	# Offline earnings
	if last_time > 0.0:
		var now := Time.get_unix_time_from_system()
		var elapsed := now - last_time
		var cap := Economy.offline_cap_hours * 3600.0
		if elapsed > cap:
			elapsed = cap
		if elapsed < 0.0:
			elapsed = 0.0
		var income := GameState.income_per_second_total() * Economy.event_income_multiplier
		var amount := elapsed * income
		if elapsed >= MIN_OFFLINE_SECONDS and amount > 0.0:
			pending_offline = amount
			pending_offline_seconds = elapsed
			offline_earnings_ready.emit(amount)


func _handle_resume() -> void:
	if _last_save_time <= 0.0:
		_last_save_time = Time.get_unix_time_from_system()
		return
	var now := Time.get_unix_time_from_system()
	var elapsed := now - _last_save_time
	var cap := Economy.offline_cap_hours * 3600.0
	if elapsed > cap:
		elapsed = cap
	if elapsed < 0.0:
		elapsed = 0.0
	var income := GameState.income_per_second_total() * Economy.event_income_multiplier
	var amount := elapsed * income
	if elapsed >= MIN_OFFLINE_SECONDS and amount > 0.0:
		pending_offline = amount
		pending_offline_seconds = elapsed
		offline_earnings_ready.emit(amount)
	_last_save_time = now