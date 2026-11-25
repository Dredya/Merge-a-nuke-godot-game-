extends Control

## Settings (Figma 15): AUDIO (sound, music, vibration switches), GRAPHICS (quality and
## frame rate as segmented controls) and SAVE DATA (save now, reset with a confirm pop-up,
## the terms). There is no ads switch: ads are always on (owner's decision, 2026-11-24).

const TERMS_PATH := "res://data/terms.json"
const VERSION := "v1.0.1"

var _refs: Dictionary
var _save_button: Button


func _ready() -> void:
	_refs = UiKit.screen(self, "SETTINGS", "nav_settings")
	var content := _refs["content"] as VBoxContainer
	var audio := UiKit.section(content, "AUDIO", "sound")["rows"] as VBoxContainer
	_setting(audio, "sound", "Sound", UiKit.switch(AudioManager.sound_enabled, AudioManager.set_sound_enabled))
	_setting(audio, "music", "Music", UiKit.switch(AudioManager.music_enabled, AudioManager.set_music_enabled))
	_setting(audio, "vibration", "Vibration",
		UiKit.switch(AudioManager.vibration_enabled, AudioManager.set_vibration_enabled))

	var graphics := UiKit.section(content, "GRAPHICS", "graphics")["rows"] as VBoxContainer
	_setting(graphics, "graphics", "Quality", UiKit.segmented(["LOW", "HIGH"],
		0 if AudioManager.is_low_quality() else 1, func(i: int) -> void: AudioManager.set_graphics_quality(i)))
	_setting(graphics, "fps", "Frame rate", UiKit.segmented(["30", "60"],
		0 if AudioManager.fps_cap <= 30 else 1, func(i: int) -> void: AudioManager.set_fps_cap(30 if i == 0 else 60)))

	var data := UiKit.section(content, "SAVE DATA", "save")["rows"] as VBoxContainer
	_save_button = UiKit.button("SAVE", &"RecessedButton")
	_save_button.pressed.connect(_on_save_pressed)
	_setting(data, "save", "Save now", _save_button)
	var reset := UiKit.button("RESET", &"DangerButton")
	reset.pressed.connect(_on_reset_pressed)
	_setting(data, "reset", "Reset save", reset)
	var terms := UiKit.button("", &"NavButton", "chevron_right", 132.0)
	terms.pressed.connect(_show_terms)
	_setting(data, "terms", "Terms and Conditions", terms)

	var version := UiKit.label("Merge-a-Nuke  " + VERSION, &"MutedLabel")
	version.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	content.add_child(version)
	GameState.cash_changed.connect(func(_cash: float) -> void: UiKit.update_cash(_refs))
	Economy.income_granted.connect(func(_amount: float) -> void: UiKit.update_cash(_refs))


## One settings row: icon, label, and the control on the right.
func _setting(rows: VBoxContainer, icon_kind: String, title: String, control: Control) -> void:
	var row := UiKit.row(rows, icon_kind, title, "", control)
	(row["panel"] as Control).custom_minimum_size.y = 156


func _on_save_pressed() -> void:
	var text := _save_button.find_child("Text", true, false) as Label
	_save_button.disabled = true
	SaveManager.save()
	text.text = "SAVED"
	AudioManager.play_sfx("claim")
	await get_tree().create_timer(1.2).timeout
	if is_instance_valid(_save_button):
		text.text = "SAVE"
		_save_button.disabled = false


func _on_reset_pressed() -> void:
	UiKit.confirm(self, "RESET SAVE?", "This deletes your bombs, cash, upgrades and prestige. It cannot be undone.",
		"reset", "RESET", &"DangerButton", _on_reset_confirmed)


func _on_reset_confirmed() -> void:
	# A fresh player starts on the base 2x3 board; grid upgrades are bought again.
	GameState.reset_run(false)
	var main := get_tree().root.get_node_or_null("Main")
	if main != null:
		main.call("show_screen", "base")


## The terms in a pop-up with a scrolling text and a close button.
func _show_terms() -> void:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(TERMS_PATH))
	var text := str((parsed as Dictionary).get("text", "")) if parsed is Dictionary else ""
	var layer := UiKit.confirm(self, "TERMS", "", "terms", "CLOSE", &"BlueButton", func() -> void: pass)
	var box := (layer.find_child("OkButton", true, false) as Control).get_parent().get_parent() as VBoxContainer
	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(780, 900)
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	var body := UiKit.label(text, &"MutedLabel")
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.custom_minimum_size.x = 760
	scroll.add_child(body)
	box.add_child(scroll)
	box.move_child(scroll, box.get_child_count() - 2)
	# Only one button is needed here.
	var buttons := (layer.find_child("OkButton", true, false) as Control).get_parent()
	(buttons.get_child(0) as Control).visible = false
