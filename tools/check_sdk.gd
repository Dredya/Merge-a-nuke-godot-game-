extends SceneTree

func _init():
	var es = EditorSettings.new()
	print("java_sdk_path = ", es.get_setting("export/android/java_sdk_path"))
	print("android_sdk_path = ", es.get_setting("export/android/android_sdk_path"))
	var jpath = es.get_setting("export/android/java_sdk_path")
	var apath = es.get_setting("export/android/android_sdk_path")
	print("java dir exists: ", DirAccess.dir_exists_absolute(jpath))
	print("android dir exists: ", DirAccess.dir_exists_absolute(apath))
	print("platform-tools exists: ", DirAccess.dir_exists_absolute(apath + "/platform-tools"))
	print("build-tools exists: ", DirAccess.dir_exists_absolute(apath + "/build-tools"))
	print("java.exe exists: ", FileAccess.file_exists(jpath + "/bin/java.exe"))
	quit()