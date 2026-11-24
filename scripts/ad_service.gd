extends Node
## Interstitial ad manager. Shows an interstitial ad on a 3-minute cadence
## while the player is on the base screen, gated by UI state and settings.
## On platforms without the Admob native plugin (editor / headless tests) all
## calls are no-ops so gameplay and tests are unaffected.

signal interstitial_requested
signal interstitial_shown
signal interstitial_dismissed
signal interstitial_failed

signal rewarded_granted
signal rewarded_earned
signal rewarded_finished(earned: bool)

const AD_INTERVAL := 180.0

var ads_enabled: bool = true
var _admob: Object = null
var _loaded: bool = false
var _showing: bool = false
var _reload_pending: bool = false

var _rewarded_loaded: bool = false
var _rewarded_showing: bool = false
var _rewarded_earned: bool = false


func _ready() -> void:
	_load_setting()
	call_deferred("_find_admob")


func _find_admob() -> void:
	var root := get_tree().root if get_tree() != null else null
	if root == null:
		return
	_admob = _find_node_of_class(root, "Admob")
	# Create an Admob node only when the native plugin is actually available,
	# so editor/headless runs stay free of plugin-not-found noise.
	if _admob == null and Engine.has_singleton("AdmobPlugin"):
		var admob_script := load("res://addons/AdmobPlugin/Admob.gd")
		if admob_script != null:
			_admob = admob_script.new()
			if _admob != null:
				# Real production IDs (Space to Scrap).
				_admob.is_real = true
				var app_id := "ca-app-pub-3389954815701078~5919013762"
				var interstitial_id := "ca-app-pub-3389954815701078/3215278043"
				var rewarded_id := "ca-app-pub-3389954815701078/4746630378"
				_admob.android_debug_application_id = app_id
				_admob.android_real_application_id = app_id
				_admob.ios_debug_application_id = app_id
				_admob.ios_real_application_id = app_id
				_admob.android_debug_interstitial_id = interstitial_id
				_admob.android_real_interstitial_id = interstitial_id
				_admob.ios_debug_interstitial_id = interstitial_id
				_admob.ios_real_interstitial_id = interstitial_id
				_admob.android_debug_rewarded_id = rewarded_id
				_admob.android_real_rewarded_id = rewarded_id
				_admob.ios_debug_rewarded_id = rewarded_id
				_admob.ios_real_rewarded_id = rewarded_id
				if root != null:
					root.add_child(_admob)
	if _admob != null:
		if _admob.has_signal("interstitial_ad_loaded"):
			_admob.interstitial_ad_loaded.connect(_on_interstitial_loaded)
		if _admob.has_signal("interstitial_ad_failed_to_load"):
			_admob.interstitial_ad_failed_to_load.connect(_on_interstitial_failed_to_load)
		if _admob.has_signal("interstitial_ad_dismissed_full_screen_content"):
			_admob.interstitial_ad_dismissed_full_screen_content.connect(_on_interstitial_dismissed)
		if _admob.has_signal("interstitial_ad_showed_full_screen_content"):
			_admob.interstitial_ad_showed_full_screen_content.connect(_on_interstitial_shown)
		if _admob.has_signal("rewarded_ad_loaded"):
			_admob.rewarded_ad_loaded.connect(_on_rewarded_loaded)
		if _admob.has_signal("rewarded_ad_failed_to_load"):
			_admob.rewarded_ad_failed_to_load.connect(_on_rewarded_failed_to_load)
		if _admob.has_signal("rewarded_ad_user_earned_reward"):
			_admob.rewarded_ad_user_earned_reward.connect(_on_rewarded_earned)
		if _admob.has_signal("rewarded_ad_dismissed_full_screen_content"):
			_admob.rewarded_ad_dismissed_full_screen_content.connect(_on_rewarded_dismissed)
		if _admob.has_signal("rewarded_ad_showed_full_screen_content"):
			_admob.rewarded_ad_showed_full_screen_content.connect(_on_rewarded_shown)
		_try_load()
		_try_load_rewarded()


func _find_node_of_class(node: Node, class_name_str: String) -> Object:
	if node.get_class() == class_name_str or (node.get_script() != null and str(node.get_script().get_global_name()) == class_name_str):
		return node
	for c in node.get_children():
		var found := _find_node_of_class(c, class_name_str)
		if found != null:
			return found
	return null


func _load_setting() -> void:
	var config := ConfigFile.new()
	if config.load(SaveManager.settings_path) == OK:
		ads_enabled = bool(config.get_value("ads", "enabled", true))


func set_ads_enabled(value: bool) -> void:
	ads_enabled = value
	var config := ConfigFile.new()
	config.load(SaveManager.settings_path)
	config.set_value("ads", "enabled", value)
	config.save(SaveManager.settings_path)


func is_ads_enabled() -> bool:
	return ads_enabled


func _try_load() -> void:
	if _admob == null or not ads_enabled:
		return
	if not Engine.has_singleton("AdmobPlugin"):
		# No native plugin (editor/headless): skip quietly.
		return
	if _admob.has_method("load_interstitial_ad"):
		_admob.load_interstitial_ad()


func _try_load_rewarded() -> void:
	if _admob == null or not ads_enabled:
		return
	if not Engine.has_singleton("AdmobPlugin"):
		return
	if _admob.has_method("load_rewarded_ad"):
		_admob.load_rewarded_ad()


func show_rewarded_ad() -> bool:
	if not ads_enabled:
		return false
	if _rewarded_showing:
		return false
	# No native plugin (editor/headless): grant the reward immediately, like
	# the original stub, so gameplay and tests keep working.
	if _admob == null or not Engine.has_singleton("AdmobPlugin"):
		_rewarded_earned = true
		_rewarded_earned = false
		rewarded_earned.emit()
		rewarded_granted.emit()
		rewarded_finished.emit(true)
		return true
	if not _rewarded_loaded:
		_try_load_rewarded()
		return false
	if _admob.has_method("show_rewarded_ad"):
		_admob.show_rewarded_ad()
		_rewarded_loaded = false
		return true
	return false





func _on_rewarded_loaded(_ad_info: Variant = null, _resp: Variant = null) -> void:
	_rewarded_loaded = true


func _on_rewarded_failed_to_load(_ad_info: Variant = null, _err: Variant = null) -> void:
	_rewarded_loaded = false


func _on_rewarded_shown(_ad_info: Variant = null) -> void:
	_rewarded_showing = true


func _on_rewarded_earned(_ad_info: Variant = null, _reward: Variant = null) -> void:
	_rewarded_earned = true


func _on_rewarded_dismissed(_ad_info: Variant = null) -> void:
	_rewarded_showing = false
	var earned := _rewarded_earned
	_rewarded_earned = false
	_rewarded_loaded = false
	if earned:
		rewarded_earned.emit()
		rewarded_granted.emit()
	rewarded_finished.emit(earned)
	_try_load_rewarded()


func _on_interstitial_loaded(_ad_info: Variant = null, _resp: Variant = null) -> void:
	_loaded = true


func _on_interstitial_failed_to_load(_ad_info: Variant = null, _err: Variant = null) -> void:
	_loaded = false
	interstitial_failed.emit()


func _on_interstitial_shown(_ad_info: Variant = null) -> void:
	_showing = true
	interstitial_shown.emit()


func _on_interstitial_dismissed(_ad_info: Variant = null) -> void:
	_showing = false
	_loaded = false
	interstitial_dismissed.emit()
	# Preload the next one.
	_try_load()


## Attempt to show an interstitial if one is loaded and conditions allow.
## Returns true if a show was triggered.
func show_interstitial_if_ready() -> bool:
	if not ads_enabled:
		return false
	if _showing:
		return false
	interstitial_requested.emit()
	if _admob == null:
		# No native plugin (editor/headless): nothing to show.
		return false
	if not _loaded:
		_try_load()
		return false
	if _admob.has_method("show_interstitial_ad"):
		_admob.show_interstitial_ad()
		_loaded = false
		return true
	return false
