extends Control

## Settings: audio, haptics, graphics quality, FPS cap and save reset.

@onready var sound_check: CheckButton = $Margin/VBox/Scroll/Content/AudioCard/AudioBox/SoundCheck
@onready var music_check: CheckButton = $Margin/VBox/Scroll/Content/AudioCard/AudioBox/MusicCheck
@onready var vibration_check: CheckButton = $Margin/VBox/Scroll/Content/AudioCard/AudioBox/VibrationCheck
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
	# A fresh player starts on the base 2x3 board; grid upgrades are bought again.
	GameState.reset_run(false)
	var main := get_tree().root.get_node_or_null("Main")
	if main != null:
		main.call("show_screen", "base")


func _on_back() -> void:
	var main := get_tree().root.get_node_or_null("Main")
	if main != null:
		main.call("show_screen", "base")
