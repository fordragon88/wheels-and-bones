extends SceneTree
## Тексты лицензий движка Godot и его сторонних библиотек — в файл (аудит 12.12.2026: лицензия движка (MIT) требует
## приложить её текст к игре; у библиотек внутри движка — свои условия). Берётся из самого движка, ничего не качается.
##   Godot_console --headless --audio-driver Dummy --path godot -s <полный путь>/godot/tools/licenses_dump.gd -- --test --out <файл>
## Запускает tools/build_web.py (licenses()); папка tools помечена .gdignore — скрипт зовётся по пути на диске.


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var out := ""
	var i := args.find("--out")
	if i >= 0 and i + 1 < args.size():
		out = args[i + 1]
	if out == "":
		printerr("licenses_dump: нужен --out <файл>")
		quit(2)
		return
	var v := Engine.get_version_info()
	var t := PackedStringArray()
	t.append("Godot Engine %s.%s.%s (%s) — https://godotengine.org" % [v["major"], v["minor"], v["patch"], v["status"]])
	t.append("")
	t.append("This game uses Godot Engine, available under the following license:")
	t.append("")
	t.append(Engine.get_license_text())
	t.append("")
	t.append("=" .repeat(100))
	t.append("Third-party components included in Godot Engine")
	t.append("=" .repeat(100))
	var used := {}
	for comp: Dictionary in Engine.get_copyright_info():
		t.append("")
		t.append("- " + str(comp.get("name", "")))
		for part: Dictionary in comp.get("parts", []):
			for c: String in part.get("copyright", []):
				t.append("    (c) " + c)
			var lic := str(part.get("license", ""))
			t.append("    License: " + lic)
			for one: String in lic.replace(" and ", " or ").split(" or "):
				used[one.strip_edges()] = true
	t.append("")
	t.append("=" .repeat(100))
	t.append("License texts")
	t.append("=" .repeat(100))
	var texts: Dictionary = Engine.get_license_info()
	var names: Array = texts.keys()
	names.sort()
	for n: String in names:
		t.append("")
		t.append("-" .repeat(100))
		t.append(n)
		t.append("-" .repeat(100))
		t.append(str(texts[n]))
	var f := FileAccess.open(out, FileAccess.WRITE)
	if f == null:
		printerr("licenses_dump: не открыть " + out)
		quit(3)
		return
	f.store_string("\n".join(t) + "\n")
	f.close()
	print("licenses_dump: компонентов %d, текстов лицензий %d → %s" % [Engine.get_copyright_info().size(), names.size(), out])
	quit(0)
