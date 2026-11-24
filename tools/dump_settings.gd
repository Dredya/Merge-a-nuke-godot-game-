@tool
extends EditorScript

func _run():
	var es = get_editor_interface().get_editor_settings()
	print("java_sdk_path = ", es.get_setting("export/android/java_sdk_path"))
	print("android_sdk_path = ", es.get_setting("export/android/android_sdk_path"))
	var jpath = es.get_setting("export/android/java_sdk_path")
	var apath = es.get_setting("export/android/android_sdk_path")
	print("java dir exists: ", DirAccess.dir_exists_absolute(jpath))
	print("android dir exists: ", DirAccess.dir_exists_absolute(apath))
	print("platform-tools exists: ", DirAccess.dir_exists_absolute(apath + "/platform-tools"))
	print("build-tools exists: ", DirAccess.dir_exists_absolute(apath + "/build-tools"))
	print("bin exists: ", DirAccess.dir_exists_absolute(jpath + "/bin"))
	print("java.exe exists: ", FileAccess.file_exists(jpath + "/bin/java.exe"))
	print("adb exists: ", FileAccess.file_exists(apath + "/platform-tools/adb.exe"))
	print("apksigner exists: ", FileAccess.file_exists(apath + "/build-tools/35.0.0/apksigner.bat"))