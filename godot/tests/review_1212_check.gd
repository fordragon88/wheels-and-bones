extends Node
## Аудит доступности 12.12 (tools/audit_1212/a11y.md) — A1, A2, A3, A4. Зовёт самопроверка (tests/selftest_runner.gd,
## и отдельно «-- --test --only review-1212»). run(R) → строка для итога; ошибки — R.err().
## Озвучка в тестах не звучит — фразы идут в журнал (Speech.spoke), их и читаем.
##   A1 — ← → на ползунке примерки и на шкале «зазор»: новое значение вслух (та же строка, что accessibility_name);
##        мышью — молча (как ползунок громкости);
##   A2 — после тест-драйва (и «Проверки под нагрузкой» Гильдии), в том числе «Без анимации»: «Проверка пройдена.
##        Enter на кнопке ГОТОВО — к итогу.»;
##   A3 — окно «СНОСКИ МАНУАЛА»: сводка при открытии и по R — строки сносок (_a11y_job_summary game.py, «notes:»);
##   A4 — web/shell.html: холст с role="application" и aria-label = название игры, запасной текст — оно же.
## Гильдия (VD4/VP3) — phone_check.guild_fit_check («--only guildfit»).

var R: Node
var said: Array[String] = []


func _on_spoke(text: String) -> void:
	said.append(text)


func run(runner: Node) -> String:
	R = runner
	Speech.spoke.connect(_on_spoke)
	var lang0 := Loc.code
	var calm0: bool = Settings.a11y.get("calm", false)
	var done: PackedStringArray = []
	for lang: String in ["ru", "en"]:
		if Loc.code != lang:
			Loc.set_lang(lang)
		SaveGame.reset()
		SaveGame.tutorial_skipped = true
		await _a1_seat()
		await _a1_gap()
		for calm: bool in [false, true]:
			Settings.a11y["calm"] = calm
			await _a2_job()
			await _a2_tech()
		Settings.a11y["calm"] = calm0
		await _a3_notes()
	done.append("ползунки примерки и шкала зазора вслух (A1)")
	done.append("«Проверка пройдена» после проезда, и «Без анимации» (A2)")
	done.append("сноски мануала в сводке (A3)")
	_a4_shell()
	done.append("холст страницы с ролью и названием (A4)")
	await _w4_volatile()
	done.append("браузер не хранит данные: строка титула и плашка раз за запуск (W4)")
	_w3_shell()
	done.append("сброс графики — окно с кнопкой (W3, разметка)")
	_s1_recover()
	await _s1_save_fail()
	done.append("нет save.json — прогресс из .tmp / save.prev.json, отказ записи — сообщение раз (S1)")
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	UI.kb_active = false
	SaveGame.reset()
	Nav.go("hub")
	await _frames(2)
	Speech.spoke.disconnect(_on_spoke)
	return "аудит 12.12 (RU/EN): " + ", ".join(done)


func _fail(msg: String) -> void:
	R.err("аудит 12.12 [%s]: %s" % [Loc.code, msg])


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _key(code: Key) -> void:
	for pressed: bool in [true, false]:
		var e := InputEventKey.new()
		e.keycode = code
		e.physical_keycode = code
		e.pressed = pressed
		get_viewport().push_input(e)
	await get_tree().process_frame


## Сказано ли (после h0) что-то, содержащее начало фразы want (фразы кадра склеены и почищены Speech.clean).
func _said_since(h0: int, want: String) -> bool:
	var w := Speech.clean(want)
	w = w.substr(0, mini(w.length(), 40))
	return not said.slice(h0).filter(func(x: String) -> bool: return x.contains(w)).is_empty()


# ---- A1: ползунки примерки ----
func _a1_seat() -> void:
	Nav.go("seating")
	await _frames(2)
	var se: Node = Nav.current
	se.tab = "fit"
	se.load_case(0)
	se.refresh()
	await _frames(2)
	var keys: Array = se.slider_keys()
	if keys.is_empty() or se.sliders.is_empty():
		_fail("A1: в примерке нет ползунков")
		return
	var k: String = keys[0]
	var sl := se.sliders[k] as Control
	A11y.kb_focus(sl)
	UI.kb_active = true
	await _frames(2)
	for code: Key in [KEY_LEFT, KEY_RIGHT, KEY_RIGHT]:
		var v0 := int(se.cfg[k])
		var h0 := said.size()
		await _key(code)
		await _frames(2)
		if int(se.cfg[k]) == v0:
			continue                                 # край шкалы — значение то же
		var name_ := str(sl.accessibility_name)
		if not name_.contains(SeatLogic.val_text(k, se.cfg[k])):
			_fail("A1: подпись ползунка не обновилась: «%s»" % name_)
		if not _said_since(h0, name_):
			_fail("A1: ← → на ползунке примерки — «%s» не сказано: %s" % [name_, said.slice(h0)])
	# мышью (перетаскивание) — молча, как ползунок громкости
	var h1 := said.size()
	var sl_def: Array = SeatLogic.sliders()[k]
	se.set_value(k, int(sl_def[2]) if int(se.cfg[k]) != int(sl_def[2]) else int(sl_def[3]))
	await _frames(2)
	var pre := Speech.clean(Loc.t(SeatLogic.sliders()[k][0]) + ":")
	if not said.slice(h1).filter(func(x: String) -> bool: return x.contains(pre)).is_empty():
		_fail("A1: значение ползунка сказано при перетаскивании мышью: %s" % [said.slice(h1)])
	UI.kb_active = false


# ---- A1: шкала «зазор» ----
func _a1_gap() -> void:
	Nav.go("job", {"job": "brake", "variant": 0})
	await _frames(3)
	var scr: Node = Nav.current
	for pid: String in scr.job["parts"].slice(0, 2):
		scr.inspect_part(pid)
	scr.choose_diagnosis(R._correct_diag(scr))
	await _frames(1)
	scr = Nav.current
	while scr.phase == "repair" and not (scr.cur_step().get("mini") is Dictionary and scr.cur_step()["mini"]["kind"] == "gap"):
		scr.step_skip()
	if scr.phase != "repair":
		_fail("A1: в задании brake нет шага с шкалой зазора")
		return
	var st: Dictionary = scr.cur_step()
	scr.select_tool(st["tool"])
	scr.part_clicked(st["part"])
	await _frames(2)
	var m: MiniGame = scr.mini
	if m == null or m._track == null:
		_fail("A1: мини-игра «зазор» не открылась")
		return
	var tr: GapTrack = m._track
	A11y.kb_focus(tr)
	UI.kb_active = true
	await _frames(2)
	for code: Key in [KEY_LEFT, KEY_LEFT, KEY_RIGHT]:
		var v0 := m.value
		var h0 := said.size()
		await _key(code)
		await _frames(1)
		if m.value == v0:
			continue
		var want := "%s: %d %s" % [Loc.t(m.cfg.get("label", "Значение")), m.value, Loc.t(m.cfg["unit"])]
		if str(tr.accessibility_name) != want:
			_fail("A1: подпись шкалы «%s», ждали «%s»" % [tr.accessibility_name, want])
		if not _said_since(h0, want):
			_fail("A1: ← → на шкале зазора — «%s» не сказано: %s" % [want, said.slice(h0)])
	UI.kb_active = false
	scr.close_mini()
	await _frames(1)


# ---- A2: после тест-драйва ----
func _a2_job() -> void:
	Nav.go("job", {"job": "flat", "variant": 0})
	await _frames(3)
	var scr: Node = Nav.current
	scr.set("phase", "test")
	scr.call("rebuild")
	await _frames(2)
	await _ride_and_check(scr, "job")


func _a2_tech() -> void:
	Nav.go("tech", {"job": Content.tech_jobs[0]["id"], "exam": false})
	await _frames(3)
	var scr: Node = Nav.current
	scr.set("phase", "test")
	scr.call("rebuild")
	await _frames(2)
	await _ride_and_check(scr, "tech")


func _ride_and_check(scr: Node, what: String) -> void:
	var want := Loc.t("Проверка пройдена. Enter на кнопке ГОТОВО — к итогу.")
	var btn: Control = scr.get("_test_btn")
	A11y.kb_focus(btn)
	UI.kb_active = true
	await _frames(2)
	var h0 := said.size()
	scr.call("_test_pressed")
	if not Settings.calm():
		scr.ride.t0 = scr.ride.t - scr.ride.secs() - 0.01   # проезд — сразу к концу
	for i in 6:
		await _frames(1)
		if scr.ride_done:
			break
	await _frames(2)
	var tag := "%s %s" % [what, "«Без анимации»" if Settings.calm() else "с проездом"]
	if not scr.ride_done:
		_fail("A2 %s: проезд не закончился" % tag)
	elif not _said_since(h0, want):
		_fail("A2 %s: после проезда не сказано «%s»: %s" % [tag, want, said.slice(h0)])
	UI.kb_active = false


# ---- A3: окно сносок ----
func _a3_notes() -> void:
	var jid := ""
	for j: Dictionary in Content.jobs:
		if not Content.job_notes(j).is_empty():
			jid = j["id"]
			break
	if jid == "":
		_fail("A3: нет задания со сносками")
		return
	Nav.go("job", {"job": jid, "variant": 0})
	await _frames(3)
	var scr: Node = Nav.current
	var h0 := said.size()
	scr.open_notes()
	await _frames(3)
	if scr.notes == null:
		_fail("A3: окно сносок не открылось (%s)" % jid)
		return
	var ls: PackedStringArray = scr.notes.lines()
	if ls.is_empty():
		_fail("A3: окно сносок пустое (%s)" % jid)
		return
	var head := Loc.t("Мануал") + "."
	for ln: String in [head, ls[0], ls[ls.size() - 1]]:
		if not _said_since(h0, ln):
			_fail("A3: при открытии окна сносок не сказано «%s»: %s" % [ln, said.slice(h0)])
	var sm: String = A11y.summary(true)
	var pos := -1
	for ln: String in ls:                              # порядок — как в окне (и в game.py)
		var p := sm.find(ln)
		if p <= pos:
			_fail("A3: в сводке окна сносок нет строки (или не по порядку): «%s»" % ln)
			break
		pos = p
	var h1 := said.size()
	await _key(KEY_R)
	await _frames(2)
	if not _said_since(h1, ls[0]):
		_fail("A3: R при открытом окне сносок не прочёл сноски: %s" % [said.slice(h1)])
	scr.close_notes()
	await _frames(1)


# ---- A4: холст страницы ----
func _a4_shell() -> void:
	var p := "res://web/shell.html"
	if not FileAccess.file_exists(p):
		_fail("A4: нет %s" % p)
		return
	var html := FileAccess.get_file_as_string(p)
	var want := "<canvas id=\"canvas\" role=\"application\" aria-label=\"$GODOT_PROJECT_NAME\">$GODOT_PROJECT_NAME</canvas>"
	if not html.contains(want):
		_fail("A4: у холста нет role=\"application\" / aria-label с названием игры: ждали %s" % want)
	if html.contains("Your browser does not support the canvas tag"):
		_fail("A4: внутри холста осталась фраза про неподдерживаемый холст")
	if not html.contains("<title>$GODOT_PROJECT_NAME</title>"):
		_fail("A4: <title> — не название игры")


# ---- W4: браузер не даёт хранить данные (Settings.store_volatile подменён) ----
## Признак включён: на титуле вместо «прогресс сохраняется автоматически» — VOLATILE_TITLE красным, начало строки —
## как было; при первом входе в мастерскую — плашка VOLATILE_FLASH (и вслух), при втором — нет. Выключен — титул как
## раньше (одна серая строка), плашки нет. RU и EN.
func _w4_volatile() -> void:
	var v0 := Settings.volatile_test
	var told0 := Settings.volatile_told
	var lang0 := Loc.code
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for vol: int in [1, 0]:
		for lang: String in ["ru", "en"]:
			if Loc.code != lang:
				Loc.set_lang(lang)
			Settings.volatile_test = vol
			Settings.volatile_told = false
			Nav.go("title")
			await _frames(2)
			var parts: Array = Nav.current.save_line()
			var full := Loc.t("Esc — выход · M — звук · прогресс сохраняется автоматически")
			var auto := Loc.t("прогресс сохраняется автоматически")
			var warn := Loc.t(Settings.VOLATILE_TITLE)
			var joined := ""
			for p: Array in parts:
				joined += str(p[0])
			if vol == 1:
				if lang == "en" and warn != "progress won't be saved on this page":
					_fail("W4: английская строка титула «%s»" % warn)
				if joined != full.trim_suffix(auto) + warn or parts.size() != 2:
					_fail("W4: строка титула «%s» (частей %d), ждали «%s»" % [joined, parts.size(), full.trim_suffix(auto) + warn])
				elif parts[0][1] != UI.GREY or parts[1][1] != UI.BAD or parts[1][0] != warn:
					_fail("W4: цвета строки титула: начало %s, предупреждение %s" % [parts[0][1], parts[1][1]])
			elif parts.size() != 1 or parts[0][0] != full or parts[0][1] != UI.GREY:
				_fail("W4: признак выключен — строка титула изменилась: %s" % [parts])
			# первый вход в мастерскую — плашка; второй — нет; с признаком — ещё вход, когда уже висит другая плашка
			for k: int in (3 if vol == 1 else 2):
				if k == 2:
					Settings.volatile_told = false
				var h0 := said.size()
				Nav.go("hub")
				var other := ""
				if k == 2:                             # как «Обучение пропущено…» сразу после перехода в мастерскую
					other = "Кабинет посадки откроется после первого ремонта."
					Nav.flash(other, UI.CYAN, 3.0)
				var res := await _watch_volatile(other, 1.5 if k < 2 else 10.0)
				var want := 1 if vol == 1 and k != 1 else 0
				if res["n"] != want:
					_fail("W4: признак %d, вход в мастерскую %d%s: плашка показана %d раз (ждали %d; сообщение «%s»)"
						% [vol, k + 1, " (висит другая плашка)" if k == 2 else "", res["n"], want, Nav.toast.text])
				if res["over"]:
					_fail("W4: плашка «не сохранится» перекрыла другую, ещё не погасшую")
				if k == 2 and res["n"] == 1 and not res["other_ok"]:
					_fail("W4: другая плашка не показана целиком до предупреждения")
				if want == 1 and res["n"] == 1:
					if res["color"] != UI.BAD or res["timer"] < 9.0 - 0.5:
						_fail("W4: плашка — цвет %s, время %.1f с" % [res["color"], res["timer"]])
					if not _said_since(h0, Loc.t(Settings.VOLATILE_FLASH)):
						_fail("W4: плашка не сказана озвучкой: %s" % [said.slice(h0)])
					if lang == "en" and Loc.t(Settings.VOLATILE_FLASH) != "Your browser does not let this page store data, so progress won't be saved. To keep it, copy your code: Settings → Game.":
						_fail("W4: английский текст плашки «%s»" % Loc.t(Settings.VOLATILE_FLASH))
				Nav.toast.timer = 0.0                  # погасить перед следующим входом
				Nav.go("title")
				await _frames(1)
	Settings.volatile_test = v0
	Settings.volatile_told = told0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()


## Мастерская открыта: следить по кадрам до secs секунд (после показа — ещё 0,8 с), сколько раз показана плашка
## VOLATILE_FLASH; over — показана, пока другая плашка other ещё горела; other_ok — other была видна до тех пор.
func _watch_volatile(other: String, secs: float) -> Dictionary:
	var res := {"n": 0, "over": false, "other_ok": other != "", "color": Color(), "timer": 0.0}
	var last := Nav.toast.shown_n
	var prev_active := Nav.toast.active()
	var prev_text := Nav.toast.text
	var t0 := Time.get_ticks_msec()
	var end := secs
	while (Time.get_ticks_msec() - t0) / 1000.0 < end:
		await get_tree().process_frame
		if Nav.toast.shown_n != last:
			last = Nav.toast.shown_n
			if Nav.toast.text == Settings.VOLATILE_FLASH:
				res["n"] += 1
				res["color"] = Nav.toast.color
				res["timer"] = Nav.toast.timer
				if other != "" and prev_active and prev_text == other:
					res["over"] = true
				end = minf(end, (Time.get_ticks_msec() - t0) / 1000.0 + 0.8)
		elif other != "" and res["n"] == 0 and Nav.toast.active() and Nav.toast.text != other:
			res["other_ok"] = false
		prev_active = Nav.toast.active()
		prev_text = Nav.toast.text
	return res


# ---- W3: сброс графики браузером — свой обработчик в web/shell.html (сама сцена — браузерная проверка ведущего) ----
func _w3_shell() -> void:
	var html := FileAccess.get_file_as_string("res://web/shell.html")
	var at := html.find("canvas.addEventListener('webglcontextlost'")
	var start := html.find("engine.startGame(")
	if at < 0 or start < 0 or at > start:
		_fail("W3: нет своего обработчика webglcontextlost до engine.startGame")
		return
	var body := html.substr(at, start - at)
	for need: String in ["stopImmediatePropagation()", "showReload()", "rel.focus()", "wnb-live", "wnbT('gl')", "}, true);"]:
		if not body.contains(need):
			_fail("W3: в обработчике webglcontextlost нет «%s»" % need)
	for need: String in ["gl: 'Браузер сбросил графику игры. Обнови страницу, чтобы продолжить.'",
			"gl: \"The browser reset the game's graphics. Reload the page to continue.\""]:
		if not html.contains(need):
			_fail("W3: в таблице строк страницы нет %s" % need)


# ---- S1: нет save.json — годный .tmp или save.prev.json; файлы — во временной папке tests/out (файловый режим) ----
func _s1_dir() -> String:
	return ProjectSettings.globalize_path("res://tests/out/s1_1212_%d" % OS.get_process_id())


func _s1_put(p: String, t: String) -> void:
	var f := FileAccess.open(p, FileAccess.WRITE)
	f.store_string(t)
	f.close()


func _s1_clean(dir: String) -> void:
	if not DirAccess.dir_exists_absolute(dir):
		return
	for f: String in DirAccess.get_files_at(dir):
		DirAccess.remove_absolute(dir.path_join(f))
	DirAccess.remove_absolute(dir)


func _s1_recover() -> void:
	var dir := _s1_dir()
	_s1_clean(dir)
	DirAccess.make_dir_recursive_absolute(dir)
	var path := dir.path_join("save.json")
	var tmp := path + ".tmp"
	var prev := dir.path_join("save.prev.json")
	var new_ := JSON.stringify({"done": ["flat", "caster", "brake"], "tutorial_skipped": true})
	var old := JSON.stringify({"done": ["flat"], "tutorial_skipped": true})
	# [есть .tmp, есть prev, что ждём: done, restored_prev, save.json появился]
	var cases := [
		["годный .tmp", new_, old, ["brake", "caster", "flat"], false, true],
		["годный save.prev.json", "", old, ["flat"], true, true],
		["битый .tmp, годный save.prev.json", "{\"done\": [\"flat\", \"cas", old, ["flat"], true, true],
		["ничего нет", "", "", [], false, false],
	]
	for c: Array in cases:
		_s1_clean(dir)
		DirAccess.make_dir_recursive_absolute(dir)
		if c[1] != "":
			_s1_put(tmp, c[1])
		if c[2] != "":
			_s1_put(prev, c[2])
		SaveGame.reset()
		SaveGame.restored_prev = false
		SaveGame.load_file(path)
		var got: Array = SaveGame.done.keys()
		got.sort()
		if got != c[3] or SaveGame.restored_prev != c[4] or FileAccess.file_exists(path) != c[5]:
			_fail("S1 %s: done %s, restored_prev %s, save.json %s — ждали %s, %s, %s"
				% [c[0], got, SaveGame.restored_prev, FileAccess.file_exists(path), c[3], c[4], c[5]])
		elif c[5] and Settings.parse_json(FileAccess.get_file_as_string(path)) != Settings.parse_json(c[1] if c[0] == "годный .tmp" else c[2]):
			_fail("S1 %s: записанный save.json — не взятый прогресс" % c[0])
	_s1_clean(dir)
	SaveGame.restored_prev = false
	SaveGame.reset()


## Отказ записи (не открылся .tmp: папки нет) — false и сообщение SAVE_FAIL_MSG красным, второй отказ — без сообщения;
## удачная запись — save.json новый, прежний — в save.prev.json, .tmp не остаётся.
func _s1_save_fail() -> void:
	var dir := _s1_dir()
	_s1_clean(dir)
	DirAccess.make_dir_recursive_absolute(dir)
	var told0 := SaveGame.save_fail_told
	SaveGame.save_fail_told = false
	SaveGame.reset()
	var bad := dir.path_join("no_such_dir").path_join("save.json")
	for k: int in 2:
		var n0 := Nav.toast.shown_n
		var ok := SaveGame.save_file(bad)
		await _frames(1)
		var shown := Nav.toast.shown_n > n0 and Nav.toast.text == SaveGame.SAVE_FAIL_MSG
		if ok or shown != (k == 0):
			_fail("S1: отказ записи %d — save_file %s, сообщение %s" % [k + 1, ok, shown])
		elif k == 0 and Nav.toast.color != UI.BAD:
			_fail("S1: сообщение об отказе записи — не красное")
	var code0 := Loc.code
	Loc.code = "en"
	var en := Loc.t(SaveGame.SAVE_FAIL_MSG)
	Loc.code = code0
	if en != "Progress was not saved: the save folder is not writable.":
		_fail("S1: английский текст сообщения об отказе записи «%s»" % en)
	var path := dir.path_join("save.json")
	_s1_put(path, JSON.stringify({"done": ["flat"]}))
	SaveGame.done["caster"] = true
	if not SaveGame.save_file(path) or FileAccess.file_exists(path + ".tmp"):
		_fail("S1: удачная запись не удалась или оставила .tmp")
	elif not str(FileAccess.get_file_as_string(path)).contains("caster") \
			or Settings.parse_json(FileAccess.get_file_as_string(dir.path_join("save.prev.json"))) != {"done": ["flat"]}:
		_fail("S1: после записи save.json/save.prev.json не те")
	_s1_clean(dir)
	SaveGame.save_fail_told = told0
	SaveGame.reset()
