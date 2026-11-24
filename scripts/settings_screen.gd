extends Control

## Settings: audio, haptics, graphics quality, FPS cap and save reset.

@onready var sound_check: CheckButton = $Margin/VBox/Scroll/Content/AudioCard/AudioBox/SoundCheck
@onready var music_check: CheckButton = $Margin/VBox/Scroll/Content/AudioCard/AudioBox/MusicCheck
@onready var vibration_check: CheckButton = $Margin/VBox/Scroll/Content/AudioCard/AudioBox/VibrationCheck
var ads_check: CheckButton
@onready var quality_option: OptionButton = $Margin/VBox/Scroll/Content/VideoCard/VideoBox/QualityOption
@onready var fps_option: OptionButton = $Margin/VBox/Scroll/Content/VideoCard/VideoBox/FpsOption
@onready var save_button: Button = $Margin/VBox/Scroll/Content/SaveButton
@onready var reset_button: Button = $Margin/VBox/Scroll/Content/ResetButton
@onready var back_button: Button = $Margin/VBox/Scroll/Content/BackButton
@onready var confirm_dialog: AcceptDialog = $ConfirmDialog


func _ready() -> void:
	sound_check.button_pressed = AudioManager.sound_enabled
	music_check.button_pressed = AudioManager.music_enabled
	vibration_check.button_pressed = AudioManager.vibration_enabled

	# Ads toggle (interstitial every 3 minutes).
	var audio_box := $Margin/VBox/Scroll/Content/AudioCard/AudioBox as VBoxContainer
	ads_check = CheckButton.new()
	ads_check.custom_minimum_size = Vector2(0, 64)
	ads_check.theme_type_variation = &"CheckButton"
	ads_check.text = "Ads (interstitial every 3 min)"
	ads_check.button_pressed = AdService.is_ads_enabled()
	audio_box.add_child(ads_check)
	ads_check.toggled.connect(_on_ads_toggled)

	quality_option.add_item("LOW", 0)
	quality_option.add_item("HIGH", 1)
	quality_option.selected = 0 if AudioManager.is_low_quality() else 1

	fps_option.add_item("30 FPS", 0)
	fps_option.add_item("60 FPS", 1)
	fps_option.selected = 0 if AudioManager.fps_cap <= 30 else 1

	sound_check.toggled.connect(_on_sound_toggled)
	music_check.toggled.connect(_on_music_toggled)
	vibration_check.toggled.connect(_on_vibration_toggled)
	quality_option.item_selected.connect(_on_quality_selected)
	fps_option.item_selected.connect(_on_fps_selected)
	reset_button.pressed.connect(_on_reset_pressed)
	save_button.pressed.connect(_on_save_pressed)
	back_button.pressed.connect(_on_back)
	confirm_dialog.confirmed.connect(_on_reset_confirmed)


func _on_sound_toggled(value: bool) -> void:
	AudioManager.set_sound_enabled(value)


func _on_music_toggled(value: bool) -> void:
	AudioManager.set_music_enabled(value)


func _on_vibration_toggled(value: bool) -> void:
	AudioManager.set_vibration_enabled(value)


func _on_ads_toggled(value: bool) -> void:
	AdService.set_ads_enabled(value)


func _on_quality_selected(index: int) -> void:
	AudioManager.set_graphics_quality(0 if index == 0 else 1)


func _on_fps_selected(index: int) -> void:
	AudioManager.set_fps_cap(30 if index == 0 else 60)


func _on_save_pressed() -> void:
	save_button.disabled = true
	save_button.text = "SAVING..."
	SaveManager.save()
	save_button.text = "SAVED"
	AudioManager.play_sfx("claim")
	await get_tree().create_timer(1.2).timeout
	if is_instance_valid(save_button):
		save_button.text = "SAVE NOW"
		save_button.disabled = false


func _on_reset_pressed() -> void:
	confirm_dialog.popup_centered()


func _on_reset_confirmed() -> void:
	var dir := DirAccess.open("user://")
	if dir != null:
		if dir.file_exists("save.json"):
			dir.remove("save.json")
		if dir.file_exists("save.json.tmp"):
			dir.remove("save.json.tmp")
		if dir.file_exists("save.json.bak"):
			dir.remove("save.json.bak")
	GameState.cash = 0.0
	# A fresh player starts on the base 2x3 board; grid upgrades are bought again.
	GameState.slot_count = GameState.BASE_SLOTS
	GameState.slots.clear()
	GameState.slots.resize(GameState.BASE_SLOTS)
	for i in range(GameState.BASE_SLOTS):
		GameState.slots[i] = 0
	GameState.highest_tier_reached = 0
	GameState.prestige_level = 0
	GameState.lock_until = 0.0
	GameState.lock_cooldown_until = 0.0
	GameState.tutorial_completed = false
	GameState.mission_progress.clear()
	GameState.mission_claimed.clear()
	GameState.daily_streak = 0
	GameState.last_login_date = ""
	GameState.daily_claimed_date = ""
	GameState.mission_last_reset_date = ""
	SaveManager.pending_offline = 0.0
	SaveManager.pending_offline_seconds = 0.0
	Economy.upgrade_levels.clear()
	for upgrade in Economy.upgrades:
		if upgrade is Dictionary:
			Economy.upgrade_levels[str(upgrade.get("id", ""))] = 0
	Economy._recompute_multipliers()
	GameState.cash_changed.emit(GameState.cash)
	GameState.slot_count_changed.emit()
	GameState.slots_changed.emit()
	SaveManager.save()
	var main := get_tree().root.get_node_or_null("Main")
	if main != null:
		main.call("show_screen", "base")


func _on_back() -> void:
	var main := get_tree().root.get_node_or_null("Main")
	if main != null:
		main.call("show_screen", "base")
