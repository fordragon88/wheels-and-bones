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
## Внешняя проверка 12.12 (tools/audit_1212/fixes/brief_code.md): X8 — своя плашка в задании по ссылке; J3 — плашка
## сразу при входе в работу; X2 — отказ записи в браузере после запуска; I.2 — предупреждение в сводке титула; X1 —
## код прогресса не грузится без записанной копии; X6 — годность .tmp/копии, восстановление без перезаписи источника,
## усечённая запись; J6 — фокус в мастерской при задании только на посадку. Файлы — во временной папке системы.
## J5 (tools/audit_1212/fixes/brief_send.md) — «Отправить в таблицу»: «отправлен» и sent только по исходу запроса
## (подмена Feedback.track_test; время ускорено — Share.send_tick), и настоящий HTTPRequest на локальный сервер
## 127.0.0.1 (TCPServer в самой проверке; в таблицу ничего не уходит).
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
	var sp0 := Settings.store_dir
	var rs0: bool = Share.resume_asked
	Share.resume_asked = true                      # вопрос «продолжить задание?» в мастерской здесь не нужен
	await _w4_volatile()
	done.append("браузер не хранит данные: строка титула и плашка раз за запуск (W4)")
	await _x8_assign()
	done.append("в задании — своя плашка, раз за запуск отдельно от обычной (X8)")
	await _j3_work()
	done.append("плашка сразу при входе в ремонт, Гильдию, примерку (J3)")
	await _x2_store_fail()
	done.append("отказ записи в браузере после запуска — титул и плашка (X2)")
	await _i2_title_summary()
	done.append("предупреждение в сводке титула (I.2)")
	await _x1_backup_fail()
	done.append("копия не записалась — прогресс из кода не загружен (X1)")
	await _j6_seat_focus()
	done.append("задание только на посадку — фокус на кнопке Кабинета посадки (J6)")
	_w3_shell()
	done.append("сброс графики — окно с кнопкой (W3, разметка)")
	_s1_recover()
	_x6_settings()
	_x6_cut()
	await _s1_save_fail()
	done.append("нет save.json — прогресс из .tmp / save.prev.json без перезаписи источника, пустой словарь — негоден, "
		+ "усечённая запись не портит файл, отказ записи — сообщение раз (S1, X6)")
	await _j5_send()
	done.append("итог в таблицу — «отправлен» только по исходу: успех, отказ, нет ответа 12 с, поздний успех, повтор "
		+ "байт в байт, второе нажатие не шлёт, окно закрыто, задание сменилось, итог изменился — новый запрос, исход "
		+ "устаревшего не в счёт (J5)")
	await _j5_http()
	done.append("то же через HTTPRequest на локальный сервер 127.0.0.1: 200, 500, поздний ответ, устаревший итог убран из "
		+ "очереди, нет сети (J5)")
	Settings.store_dir = sp0
	Share.resume_asked = rs0
	_rm_tree(_tmp_root())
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
	var moved := 0                                   # нажатий, изменивших значение (I.7: сломанные стрелки — 0)
	for code: Key in [KEY_LEFT, KEY_RIGHT, KEY_RIGHT]:
		var v0 := int(se.cfg[k])
		var h0 := said.size()
		await _key(code)
		await _frames(2)
		if int(se.cfg[k]) == v0:
			continue                                 # край шкалы — значение то же
		moved += 1
		var name_ := str(sl.accessibility_name)
		if not name_.contains(SeatLogic.val_text(k, se.cfg[k])):
			_fail("A1: подпись ползунка не обновилась: «%s»" % name_)
		if not _said_since(h0, name_):
			_fail("A1: ← → на ползунке примерки — «%s» не сказано: %s" % [name_, said.slice(h0)])
	if moved == 0:
		_fail("A1: ← → на ползунке примерки «%s» не изменили значение ни разу" % k)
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
	var moved := 0                                   # нажатий, изменивших значение (I.7: сломанные стрелки — 0)
	for code: Key in [KEY_LEFT, KEY_LEFT, KEY_RIGHT]:
		var v0 := m.value
		var h0 := said.size()
		await _key(code)
		await _frames(1)
		if m.value == v0:
			continue
		moved += 1
		var want := "%s: %d %s" % [Loc.t(m.cfg.get("label", "Значение")), m.value, Loc.t(m.cfg["unit"])]
		if str(tr.accessibility_name) != want:
			_fail("A1: подпись шкалы «%s», ждали «%s»" % [tr.accessibility_name, want])
		if not _said_since(h0, want):
			_fail("A1: ← → на шкале зазора — «%s» не сказано: %s" % [want, said.slice(h0)])
	if moved == 0:
		_fail("A1: ← → на шкале зазора не изменили значение ни разу")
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
	var tolda0 := Settings.volatile_told_assign
	var lang0 := Loc.code
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for vol: int in [1, 0]:
		for lang: String in ["ru", "en"]:
			if Loc.code != lang:
				Loc.set_lang(lang)
			Settings.volatile_test = vol
			Settings.volatile_told = false
			Settings.volatile_told_assign = false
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
	Settings.volatile_told_assign = tolda0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()


## Мастерская открыта: следить по кадрам до secs секунд (после показа — ещё 0,8 с), сколько раз показана плашка
## VOLATILE_FLASH (или want); over — показана, пока другая плашка other ещё горела; other_ok — other была видна до
## тех пор; wrong — сколько раз показана другая из двух плашек-предупреждений.
func _watch_volatile(other: String, secs: float, want: String = "") -> Dictionary:
	if want == "":
		want = Settings.VOLATILE_FLASH
	var res := {"n": 0, "over": false, "other_ok": other != "", "color": Color(), "timer": 0.0, "wrong": 0}
	var last := Nav.toast.shown_n
	var prev_active := Nav.toast.active()
	var prev_text := Nav.toast.text
	var t0 := Time.get_ticks_msec()
	var end := secs
	while (Time.get_ticks_msec() - t0) / 1000.0 < end:
		await get_tree().process_frame
		if Nav.toast.shown_n != last:
			last = Nav.toast.shown_n
			if Nav.toast.text in [Settings.VOLATILE_FLASH, Settings.VOLATILE_FLASH_ASSIGN] and Nav.toast.text != want:
				res["wrong"] += 1
			if Nav.toast.text == want:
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


# ---- X8: в задании по ссылке — своя плашка, «раз за запуск» отдельно от обычной ----
func _assign_of(jobs: Array, seat: Array = []) -> Dictionary:
	return Share.assign_parse({"jobs": jobs, "seat": seat, "from": "Тест"})


## Вход в мастерскую с признаком «не хранит»: обычная игра → плашка VOLATILE_FLASH; потом (без перезагрузки) задание →
## VOLATILE_FLASH_ASSIGN; ещё раз — ничего. И в обратном порядке. Текст и английский перевод — утверждённые.
func _x8_assign() -> void:
	var v0 := Settings.volatile_test
	var told0 := Settings.volatile_told
	var tolda0 := Settings.volatile_told_assign
	var lang0 := Loc.code
	Settings.volatile_test = 1
	for lang: String in ["ru", "en"]:
		if Loc.code != lang:
			Loc.set_lang(lang)
		for order: Array in [[false, true], [true, false]]:
			Settings.volatile_told = false
			Settings.volatile_told_assign = false
			SaveGame.reset()
			SaveGame.tutorial_skipped = true
			for k: int in 3:
				var asg: bool = order[mini(k, 1)]
				if asg and not SaveGame.assign_on():
					SaveGame.start_assignment(_assign_of(["flat", "caster"]))
				elif not asg and SaveGame.assign_on():
					SaveGame.exit_assignment()
				var want: String = Settings.VOLATILE_FLASH_ASSIGN if asg else Settings.VOLATILE_FLASH
				var h0 := said.size()
				Nav.go("hub")
				var res := await _watch_volatile("", 1.5, want)
				var n_want := 0 if k == 2 else 1
				var tag := "%s, вход %d (%s)" % ["задание → обычная" if order[0] else "обычная → задание", k + 1,
					"задание" if asg else "обычная игра"]
				if res["n"] != n_want or res["wrong"] != 0:
					_fail("X8 %s: плашка «%s» показана %d раз (ждали %d), другая — %d раз"
						% [tag, want.left(40), res["n"], n_want, res["wrong"]])
				elif n_want == 1:
					if res["color"] != UI.BAD or res["timer"] < 9.0 - 0.5:
						_fail("X8 %s: цвет %s, время %.1f с" % [tag, res["color"], res["timer"]])
					if not _said_since(h0, Loc.t(want)):
						_fail("X8 %s: плашка не сказана озвучкой: %s" % [tag, said.slice(h0)])
				Nav.toast.timer = 0.0
				Nav.go("title")
				await _frames(1)
		if lang == "en":
			var en := Loc.t(Settings.VOLATILE_FLASH_ASSIGN)
			if en != "Your browser does not let this page store data. Finish the assignment in one sitting without closing the page, or it will start over.":
				_fail("X8: английский текст плашки задания «%s»" % en)
	if Settings.VOLATILE_FLASH_ASSIGN != "Браузер не даёт этой странице хранить данные. Пройди задание за один раз, не закрывая страницу, — иначе оно начнётся заново.":
		_fail("X8: текст плашки задания «%s» — не утверждённый" % Settings.VOLATILE_FLASH_ASSIGN)
	Settings.volatile_test = v0
	Settings.volatile_told = told0
	Settings.volatile_told_assign = tolda0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()


# ---- J3: предупреждение сразу при входе в работу, поверх текущей плашки ----
## Ссылка учителя: горит «Задание от …» (6 с), ученик сразу жмёт карточку — в ремонте плашка задания видна сразу;
## новичок: титул → обучение (ремонт flat) мимо мастерской — обычная плашка сразу; Гильдия и примерка — тоже; второй
## вход в работу — без плашки.
func _j3_work() -> void:
	var v0 := Settings.volatile_test
	var told0 := Settings.volatile_told
	var tolda0 := Settings.volatile_told_assign
	Settings.volatile_test = 1
	var cases := [
		["задание по ссылке → ремонт", true, "job", {"job": "flat", "variant": 0}],
		["обучение (ремонт flat)", false, "job", {"job": "flat", "variant": 0}],
		["задание Гильдии", false, "tech", {"job": Content.tech_jobs[0]["id"], "exam": false}],
		["примерка", false, "seating", {}],
	]
	for c: Array in cases:
		Settings.volatile_told = false
		Settings.volatile_told_assign = false
		SaveGame.reset()
		Nav.go("title")
		await _frames(1)
		if c[1]:
			Share.start_assignment(_assign_of(["flat"]))     # плашка «Задание от Тест…» на 6 с
			await _frames(1)
		else:
			Nav.flash("Кабинет посадки откроется после первого ремонта.", UI.CYAN, 3.0)
		var want: String = Settings.VOLATILE_FLASH_ASSIGN if c[1] else Settings.VOLATILE_FLASH
		for k: int in 2:
			var h0 := said.size()
			var n0 := Nav.toast.shown_n
			Nav.go(c[2], c[3])
			await _frames(3)
			var shown: bool = Nav.toast.shown_n > n0 and Nav.toast.text == want and Nav.toast.active()
			if k == 0 and not shown:
				_fail("J3 %s: при входе нет плашки «%s» (на полосе — «%s»)" % [c[0], want.left(40), Nav.toast.text])
			elif k == 0 and (Nav.toast.color != UI.BAD or not _said_since(h0, Loc.t(want))):
				_fail("J3 %s: плашка — цвет %s, сказано %s" % [c[0], Nav.toast.color, said.slice(h0)])
			elif k == 1 and Nav.toast.text in [Settings.VOLATILE_FLASH, Settings.VOLATILE_FLASH_ASSIGN] \
					and Nav.toast.shown_n > n0:
				_fail("J3 %s: плашка показана при втором входе" % c[0])
			Nav.toast.timer = 0.0
			Nav.go("title")
			await _frames(1)
	Settings.volatile_test = v0
	Settings.volatile_told = told0
	Settings.volatile_told_assign = tolda0
	SaveGame.reset()


# ---- X2: запись в браузере отказала после запуска ----
## Хранилище было надёжным (признак ложен, плашку «уже показали» — флаг поднят); запись save.json отказала
## (_save_web, папка хранилища подменена несуществующей) → store_volatile() истинна, флаги сброшены, титул —
## VOLATILE_TITLE, в мастерской — плашка VOLATILE_FLASH; в задании — VOLATILE_FLASH_ASSIGN.
func _x2_store_fail() -> void:
	var v0 := Settings.volatile_test
	var told0 := Settings.volatile_told
	var tolda0 := Settings.volatile_told_assign
	var sf0 := Settings.store_failed
	var lang0 := Loc.code
	for asg: bool in [false, true]:
		Settings.volatile_test = -1
		Settings.store_failed = false
		Settings.volatile_told = true
		Settings.volatile_told_assign = true
		if Settings.store_volatile():
			_fail("X2: признак «не хранит» истинен до отказа (компьютер)")
			break
		SaveGame.reset()
		SaveGame.tutorial_skipped = true
		if asg:
			SaveGame.start_assignment(_assign_of(["flat"]))
		Settings.store_dir = _tmp_root().path_join("no_such_dir") + "/"
		var ok := SaveGame._save_web()
		Settings.store_dir = _tmp_root() + "/"
		if ok or not Settings.store_volatile() or Settings.volatile_told or Settings.volatile_told_assign:
			_fail("X2: отказ записи — _save_web %s, признак %s, флаги «сказано» %s/%s (ждали false, true, false/false)"
				% [ok, Settings.store_volatile(), Settings.volatile_told, Settings.volatile_told_assign])
			continue
		Nav.go("title")
		await _frames(2)
		var parts: Array = Nav.current.save_line()
		if parts.is_empty() or parts[parts.size() - 1][0] != Loc.t(Settings.VOLATILE_TITLE) or parts[parts.size() - 1][1] != UI.BAD:
			_fail("X2: после отказа записи строка титула %s" % [parts])
		var want: String = Settings.VOLATILE_FLASH_ASSIGN if asg else Settings.VOLATILE_FLASH
		Nav.go("hub")
		var res := await _watch_volatile("", 1.5, want)
		if res["n"] != 1:
			_fail("X2: после отказа записи в мастерской плашка «%s» показана %d раз" % [want.left(40), res["n"]])
		Nav.toast.timer = 0.0
		Nav.go("title")
		await _frames(1)
	Settings.store_failed = sf0
	Settings.volatile_test = v0
	Settings.volatile_told = told0
	Settings.volatile_told_assign = tolda0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()


# ---- I.2: сводка титула ----
func _i2_title_summary() -> void:
	var v0 := Settings.volatile_test
	var lang0 := Loc.code
	for lang: String in ["ru", "en"]:
		if Loc.code != lang:
			Loc.set_lang(lang)
		var sent := "Прогресс на этой странице не сохранится." if lang == "ru" else "Progress won't be saved on this page."
		for vol: int in [1, 0]:
			Settings.volatile_test = vol
			Nav.go("credits", {"from": "title"})            # другой экран — чтобы титул был «новым экраном» (сводка)
			await _frames(2)
			var h0 := said.size()
			Nav.go("title")
			await _frames(3)
			var sm: String = Nav.current.summary()
			if sm.contains(sent) != (vol == 1):
				_fail("I.2: признак %d — сводка титула «%s»" % [vol, sm])
			elif vol == 1 and not _said_since(h0, Loc.t("Колёса и Кости. Обучающий симулятор ремонта инвалидных колясок.") + " " + sent):
				_fail("I.2: сводка титула с предупреждением не сказана: %s" % [said.slice(h0)])
	Settings.volatile_test = v0
	if Loc.code != lang0:
		Loc.set_lang(lang0)


# ---- X1: загрузка кода прогресса, копия прежнего не записалась ----
## Копия не записалась — прогресс (и задание по ссылке) как был, сообщение BACKUP_FAIL_MSG красным; записалась —
## как раньше: прогресс из кода, «Прогресс загружен…». Тот же путь — у ссылки ?load= и вставки кода (ask_load).
func _x1_backup_fail() -> void:
	var lang0 := Loc.code
	Loc.set_lang("ru")
	SaveGame.reset()
	SaveGame.done["flat"] = true
	SaveGame.garage.append(["flat", 2])
	SaveGame.tutorial_skipped = true
	SaveGame.start_assignment(_assign_of(["flat", "caster"]))
	SaveGame.assign_record("flat", 1, 30)
	Nav.go("hub")
	await _frames(2)
	var before := SaveGame.to_dict().duplicate(true)
	var page0 := Nav.hub_page
	var p := Share.progress_unpack({"v": 1, "d": ["flat", "caster", "brake"], "g": [["brake", 3]], "e": false, "s": [],
		"q": false, "t": true})
	SaveGame.fail_backup_test = true
	Share.ask_load(p)
	await _frames(1)
	Share.dlg_action(Share.dlg, "yes")
	SaveGame.fail_backup_test = false
	await _frames(1)
	if SaveGame.to_dict() != before or not SaveGame.assign_on() or Nav.hub_page != page0:
		_fail("X1: копия не записалась, а прогресс изменился: %s (было %s), задание %s" % [SaveGame.to_dict(), before,
			SaveGame.assign_on()])
	if Nav.toast.text != SaveGame.BACKUP_FAIL_MSG or Nav.toast.color != UI.BAD:
		_fail("X1: сообщение «%s» (цвет %s), ждали «%s» красным" % [Nav.toast.text, Nav.toast.color, SaveGame.BACKUP_FAIL_MSG])
	if SaveGame.BACKUP_FAIL_MSG != "Прогресс не загружен: не удалось сохранить копию прежнего — ничего не изменилось.":
		_fail("X1: текст сообщения «%s» — не утверждённый" % SaveGame.BACKUP_FAIL_MSG)
	Loc.code = "en"
	var en := Loc.t(SaveGame.BACKUP_FAIL_MSG)
	Loc.code = "ru"
	if en != "Progress was not loaded: the backup of your previous progress could not be saved — nothing has changed.":
		_fail("X1: английский текст «%s»" % en)
	# копия записалась — как раньше
	Share.ask_load(p)
	await _frames(1)
	Share.dlg_action(Share.dlg, "yes")
	await _frames(1)
	var got: Array = SaveGame.done.keys()
	got.sort()
	if got != ["brake", "caster", "flat"] or SaveGame.assign_on() or not SaveGame.has_backup() \
			or not Nav.toast.text.begins_with("Прогресс загружен."):
		_fail("X1: копия записалась — done %s, задание %s, копия %s, сообщение «%s»" % [got, SaveGame.assign_on(),
			SaveGame.has_backup(), Nav.toast.text])
	Share._close_dlg()
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()


# ---- J6: задание только на Кабинет посадки — фокус ----
func _j6_seat_focus() -> void:
	SaveGame.reset()
	SaveGame.start_assignment(_assign_of([], [SeatLogic.cases()[0]["id"]]))
	Nav.go("hub")
	await _frames(3)
	var f: Control = Nav.current.first_focus()
	if not SaveGame.assign_on() or not Nav.current._cards.is_empty():
		_fail("J6: задание только на посадку не началось (карточек %d)" % Nav.current._cards.size())
	elif f == null or f.name != "Seating":
		_fail("J6: карточек нет — фокус %s, ждали кнопку «Кабинет посадки»" % [f.name if f != null else "null"])
	SaveGame.reset()
	Nav.go("hub")
	await _frames(2)
	var f2: Control = Nav.current.first_focus()
	if f2 == null or not f2 is ClientCard:
		_fail("J6: обычная мастерская — фокус не на карточке (%s)" % [f2])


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


# ---- S1/X6: нет save.json — годный .tmp или save.prev.json. Файлы проверки — во временной папке системы (не в папке
# проекта: оборванный прогон не оставит там мусора; и не в user:// — там настоящие сохранения) ----
func _tmp_root() -> String:
	return OS.get_temp_dir().path_join("wnb_review_1212_%d" % OS.get_process_id())


func _s1_dir() -> String:
	return _tmp_root().path_join("s1")


func _s1_put(p: String, t: String) -> void:
	var f := FileAccess.open(p, FileAccess.WRITE)
	f.store_string(t)
	f.close()


func _s1_text(p: String) -> String:
	return FileAccess.get_file_as_string(p) if FileAccess.file_exists(p) else "<нет файла>"


func _rm_tree(dir: String) -> void:
	if not DirAccess.dir_exists_absolute(dir):
		return
	for d: String in DirAccess.get_directories_at(dir):
		_rm_tree(dir.path_join(d))
	for f: String in DirAccess.get_files_at(dir):
		DirAccess.remove_absolute(dir.path_join(f))
	DirAccess.remove_absolute(dir)


func _s1_fresh(dir: String) -> void:
	_rm_tree(dir)
	DirAccess.make_dir_recursive_absolute(dir)


## Случаи — и для своего сохранения (load_file(PATH), папка хранилища подменена временной), и для другого пути.
## «Годный .tmp» — ещё и с обрывом записи (write_cut_test): восстановление не пишет поверх источника, а переименовывает
## его — исходный текст не теряется (раньше .tmp переписывался через store_write).
func _s1_recover() -> void:
	var dir := _s1_dir()
	var new_ := JSON.stringify({"done": ["flat", "caster", "brake"], "tutorial_skipped": true})
	var old := JSON.stringify({"done": ["flat"], "tutorial_skipped": true})
	# [название, .tmp, prev, ждём: done, restored_prev, текст save.json ("" — файла нет), обрыв записи]
	var cases := [
		["годный .tmp", new_, old, ["brake", "caster", "flat"], false, new_, false],
		["годный .tmp, запись обрывается", new_, old, ["brake", "caster", "flat"], false, new_, true],
		["годный save.prev.json", "", old, ["flat"], true, old, false],
		["годный save.prev.json, запись обрывается", "", old, ["flat"], true, old, true],
		["битый .tmp, годный save.prev.json", "{\"done\": [\"flat\", \"cas", old, ["flat"], true, old, false],
		["пустой словарь в .tmp, годный save.prev.json", "{}", old, ["flat"], true, old, false],
		["чужой словарь в .tmp, годный save.prev.json", "{\"volume\": {\"master\": 0.5}}", old, ["flat"], true, old, false],
		["ничего нет", "", "", [], false, "", false],
	]
	for own: bool in [true, false]:
		for c: Array in cases:
			_s1_fresh(dir)
			var path := dir.path_join("save.json")
			var tmp := path + ".tmp"
			var prev := dir.path_join("save.prev.json")
			if c[1] != "":
				_s1_put(tmp, c[1])
			if c[2] != "":
				_s1_put(prev, c[2])
			SaveGame.reset()
			SaveGame.restored_prev = false
			Settings.write_cut_test = c[6]
			if own:
				Settings.store_dir = dir + "/"
				SaveGame.load_file(SaveGame.PATH)
			else:
				SaveGame.load_file(path)
			Settings.write_cut_test = false
			Settings.store_dir = _tmp_root() + "/"
			var tag := "%s (%s)" % [c[0], "своё сохранение" if own else "другой путь"]
			var got: Array = SaveGame.done.keys()
			got.sort()
			var have := _s1_text(path) if FileAccess.file_exists(path) else ""
			if got != c[3] or SaveGame.restored_prev != c[4] or have != c[5]:
				_fail("S1 %s: done %s, restored_prev %s, save.json «%s» — ждали %s, %s, «%s»"
					% [tag, got, SaveGame.restored_prev, have, c[3], c[4], c[5]])
			if c[2] != "" and _s1_text(prev) != c[2]:
				_fail("S1 %s: копия save.prev.json изменилась: «%s»" % [tag, _s1_text(prev)])
			if c[0].begins_with("годный .tmp") and FileAccess.file_exists(tmp):
				_fail("S1 %s: .tmp не переименован в save.json (остался)" % tag)
	_rm_tree(dir)
	SaveGame.restored_prev = false
	SaveGame.reset()


## Годность настроек: словарь хотя бы с одним полем настроек; {} и чужой словарь — негодны. Годный settings.json.tmp
## переименовывается (не переписывается).
func _x6_settings() -> void:
	var dir := _s1_dir()
	_s1_fresh(dir)
	var p := dir.path_join("x.json")
	for c: Array in [["{}", "settings", false], ["{\"foo\": 1}", "settings", false], ["{\"lang\": \"ru\"}", "settings", true],
			["{\"a11y\": {}}", "settings", true], ["{}", "save", false], ["{\"done\": \"flat\"}", "save", false],
			["{\"done\": []}", "save", true], ["[1, 2]", "", false], ["{}", "", true]]:
		_s1_put(p, c[0])
		if (Settings.good_json_file(p, c[1]) != "") != c[2]:
			_fail("X6: годность «%s» как %s — %s, ждали %s" % [c[0], c[1], not c[2], c[2]])
	var st := dir.path_join("settings.json")
	var text := "{\"lang\": \"ru\", \"glow\": false}"
	_s1_put(st + ".tmp", text)
	Settings.write_cut_test = true
	var got: Array = Settings.recover_file(st, "settings")
	Settings.write_cut_test = false
	if got[0] != text or _s1_text(st) != text or FileAccess.file_exists(st + ".tmp"):
		_fail("X6: годный settings.json.tmp — взято «%s», settings.json «%s», .tmp остался %s"
			% [got[0], _s1_text(st), FileAccess.file_exists(st + ".tmp")])
	_s1_put(st + ".tmp", "{}")
	DirAccess.remove_absolute(st)
	got = Settings.recover_file(st, "settings")
	if got[0] != "" or FileAccess.file_exists(st):
		_fail("X6: пустой словарь в settings.json.tmp взят как настройки")
	_rm_tree(dir)


## Усечённая запись (полный диск — store_string обрывается молча; подмена write_cut_test): save_file и
## Settings.store_write возвращают false, прежний save.json цел, .tmp не остаётся.
func _x6_cut() -> void:
	var dir := _s1_dir()
	_s1_fresh(dir)
	var path := dir.path_join("save.json")
	var good := JSON.stringify({"done": ["flat"]})
	var told0 := SaveGame.save_fail_told
	SaveGame.reset()
	SaveGame.done["caster"] = true
	_s1_put(path, good)
	SaveGame.save_fail_told = true                  # сообщение об отказе — в _s1_save_fail
	Settings.write_cut_test = true
	var ok := SaveGame.save_file(path)
	Settings.write_cut_test = false
	if ok or _s1_text(path) != good or FileAccess.file_exists(path + ".tmp"):
		_fail("X6: усечённая запись save_file — итог %s, save.json «%s», .tmp остался %s"
			% [ok, _s1_text(path), FileAccess.file_exists(path + ".tmp")])
	Settings.store_dir = dir + "/"
	Settings.write_cut_test = true
	ok = Settings.store_write("save.json", JSON.stringify({"done": ["flat", "caster", "brake", "lift"]}))
	Settings.write_cut_test = false
	Settings.store_dir = _tmp_root() + "/"
	if ok or _s1_text(path) != good or FileAccess.file_exists(path + ".tmp"):
		_fail("X6: усечённая запись store_write — итог %s, save.json «%s», .tmp остался %s"
			% [ok, _s1_text(path), FileAccess.file_exists(path + ".tmp")])
	SaveGame.save_fail_told = told0
	_rm_tree(dir)
	SaveGame.reset()


## Отказ записи (не открылся .tmp: папки нет) — false и сообщение SAVE_FAIL_MSG красным, второй отказ — без сообщения;
## удачная запись — save.json новый, прежний — в save.prev.json, .tmp не остаётся.
func _s1_save_fail() -> void:
	var dir := _s1_dir()
	_s1_fresh(dir)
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
	_rm_tree(dir)
	SaveGame.save_fail_told = told0
	SaveGame.reset()


# ---- J5: «Отправить в таблицу» — подтверждение по настоящему исходу ----
const J5_OK := "Итог отправлен в таблицу."
const J5_NO := "Не отправилось — нет связи. Скопируй код результата."


## Задание (пройденный пункт — есть результат), окно итога открыто, память отправки чистая.
func _j5_fresh(jobs: Array = ["flat"]) -> void:
	Share._close_dlg()
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	SaveGame.start_assignment(_assign_of(jobs))
	SaveGame.assign["done"][jobs[0]] = true
	SaveGame.assign["errors"][jobs[0]] = 1
	SaveGame.assign["secs"][jobs[0]] = 42
	Share._send_body.clear()
	Share._sending.clear()
	Share.open({"mode": "summary"})
	await _frames(1)


## Пункт задания доделан (как _j5_fresh) — итог изменился.
func _j5_done(k: String) -> void:
	SaveGame.assign["done"][k] = true
	SaveGame.assign["errors"][k] = 0
	SaveGame.assign["secs"][k] = 30


func _j5_outbox() -> Array:
	var p := Feedback.outbox
	var d: Variant = Settings.parse_json(FileAccess.get_file_as_string(p)) if FileAccess.file_exists(p) else []
	return (d as Array).map(func(x: Variant) -> String: return str((x as Dictionary).get("uid", ""))) if d is Array else []


func _j5_btn() -> GameButton:
	return Share.dlg.get_node_or_null("Btn_send") as GameButton if Share.dlg != null and is_instance_valid(Share.dlg) else null


## Кнопка: [есть, доступна, подпись]. Окно закрыто — [false, false, ""].
func _j5_btn_state() -> Array:
	var b := _j5_btn()
	return [b != null, b != null and b.enabled, b.label if b != null else ""]


## Нажатие «ОТПРАВИТЬ В ТАБЛИЦУ» — как кнопка (ShareDialog.action → Share.dlg_action: send_result и пересборка).
## Без ожидания кадра: исход «успех» иначе придёт уже в этом кадре (Share._process) — до проверки «пока идёт».
func _j5_press() -> void:
	Share.dlg.action("send")


## Последнее сообщение после n0: [показано, текст, цвет, звук].
func _j5_toast(n0: int) -> Array:
	return [Nav.toast.shown_n > n0, Nav.toast.text, Nav.toast.color, str(Audio.last_sfx[0])]


func _j5_body(i: int) -> String:
	return Feedback.py_dumps(Feedback.captured[i])


func _j5_send() -> void:
	var lang0 := Loc.code
	Loc.set_lang("ru")
	var tt0 := Feedback.track_test
	if not Share.can_send():
		_fail("J5: в игре не задан адрес таблицы — кнопки «ОТПРАВИТЬ В ТАБЛИЦУ» нет, проверить нечего")
		return
	var c0 := Feedback.captured.size()
	# 0. без сети и без подмены (url пуст) — как раньше: сразу «отправлен», запрос в captured
	Feedback.track_test = ""
	await _j5_fresh()
	_j5_press()
	if Feedback.captured.size() != c0 + 1 or not SaveGame.assign["sent"] or Nav.toast.text != J5_OK or _j5_btn_state()[1]:
		_fail("J5 без сети (тесты): запросов %d, sent %s, сообщение «%s», кнопка %s" % [Feedback.captured.size() - c0,
			SaveGame.assign["sent"], Nav.toast.text, _j5_btn_state()])
	# 1. успех: пока идёт — кнопка недоступна, подпись прежняя, сообщений нет, второе нажатие не шлёт; исход — «отправлен»
	Feedback.track_test = "ok"
	await _j5_fresh()
	var n0 := Nav.toast.shown_n
	c0 = Feedback.captured.size()
	_j5_press()
	var bs := _j5_btn_state()
	if Feedback.captured.size() != c0 + 1 or SaveGame.assign["sent"] or not Share.sending() or bs[1] \
			or bs[2] != "ОТПРАВИТЬ В ТАБЛИЦУ" or Nav.toast.shown_n != n0:
		_fail("J5 успех, до исхода: запросов %d, sent %s, идёт %s, кнопка %s, сообщений %d (ждали 1, false, true, недоступна "
			% [Feedback.captured.size() - c0, SaveGame.assign["sent"], Share.sending(), bs, Nav.toast.shown_n - n0]
			+ "«ОТПРАВИТЬ В ТАБЛИЦУ», 0)")
	var st: Dictionary = Web.state()
	if st.get("assign_sending") != true or st.get("assign_sent") != false:
		_fail("J5 успех, до исхода: wnbState assign_sending %s, assign_sent %s" % [st.get("assign_sending"), st.get("assign_sent")])
	Share.send_result()                               # мимо кнопки: идёт отправка — второй раз не шлёт
	_j5_press()
	if Feedback.captured.size() != c0 + 1:
		_fail("J5 успех: второе нажатие во время отправки послало ещё %d" % (Feedback.captured.size() - c0 - 1))
	Share.send_tick(0.1)
	await _frames(1)
	var t := _j5_toast(n0)
	bs = _j5_btn_state()
	if not SaveGame.assign["sent"] or not t[0] or t[1] != J5_OK or t[2] != UI.GOOD or t[3] != "ok" or bs[1] \
			or bs[2] != "УЖЕ ОТПРАВЛЕНО" or Share.sending():
		_fail("J5 успех: sent %s, сообщение %s, кнопка %s" % [SaveGame.assign["sent"], t, bs])
	st = Web.state()
	if st.get("assign_sending") != false or st.get("assign_sent") != true:
		_fail("J5 успех: wnbState assign_sending %s, assign_sent %s" % [st.get("assign_sending"), st.get("assign_sent")])
	# 2. отказ: жёлтое, sent нет, кнопка снова доступна; повтор — то же тело байт в байт
	Feedback.track_test = "fail"
	await _j5_fresh()
	n0 = Nav.toast.shown_n
	c0 = Feedback.captured.size()
	_j5_press()
	Share.send_tick(0.1)
	await _frames(1)
	t = _j5_toast(n0)
	bs = _j5_btn_state()
	if SaveGame.assign["sent"] or not t[0] or t[1] != J5_NO or t[2] != UI.AMBER or t[3] != "bad" or not bs[1] \
			or bs[2] != "ОТПРАВИТЬ В ТАБЛИЦУ" or Share.sending():
		_fail("J5 отказ: sent %s, сообщение %s, кнопка %s" % [SaveGame.assign["sent"], t, bs])
	Feedback.track_test = "ok"
	_j5_press()
	if Feedback.captured.size() != c0 + 2:
		_fail("J5 отказ: повторное нажатие — запросов %d (ждали 2)" % (Feedback.captured.size() - c0))
	elif _j5_body(c0) != _j5_body(c0 + 1):
		_fail("J5 отказ: тело повтора не то же:\n    %s\n    %s" % [_j5_body(c0).left(200), _j5_body(c0 + 1).left(200)])
	Share.send_tick(0.1)
	if not SaveGame.assign["sent"] or Nav.toast.text != J5_OK:
		_fail("J5 отказ → повтор: sent %s, сообщение «%s»" % [SaveGame.assign["sent"], Nav.toast.text])
	# 3. нет ответа: до 12 с — тихо, в 12 с — жёлтое, кнопка доступна; потом поздний успех — «отправлен»
	Feedback.track_test = "wait"
	await _j5_fresh()
	n0 = Nav.toast.shown_n
	c0 = Feedback.captured.size()
	_j5_press()
	var uid: String = Feedback.captured[c0]["uid"]
	Share.send_tick(11.0)
	if Nav.toast.shown_n != n0 or not Share.sending():
		_fail("J5 нет ответа: через 11 с — сообщение «%s» или отправка не идёт (%s)" % [Nav.toast.text, Share.sending()])
	Share.send_tick(1.5)
	await _frames(1)
	t = _j5_toast(n0)
	bs = _j5_btn_state()
	if SaveGame.assign["sent"] or not t[0] or t[1] != J5_NO or t[2] != UI.AMBER or t[3] != "bad" or not bs[1] or Share.sending():
		_fail("J5 нет ответа 12 с: sent %s, сообщение %s, кнопка %s" % [SaveGame.assign["sent"], t, bs])
	n0 = Nav.toast.shown_n
	Feedback.track_set_test(uid, "ok")                # поздний успех (медленная сеть)
	Share.send_tick(0.5)
	await _frames(1)
	t = _j5_toast(n0)
	bs = _j5_btn_state()
	if not SaveGame.assign["sent"] or not t[0] or t[1] != J5_OK or t[2] != UI.GOOD or bs[1] or bs[2] != "УЖЕ ОТПРАВЛЕНО":
		_fail("J5 поздний успех: sent %s, сообщение %s, кнопка %s" % [SaveGame.assign["sent"], t, bs])
	if Feedback.captured.size() != c0 + 1:
		_fail("J5 поздний успех: запросов %d (ждали 1)" % (Feedback.captured.size() - c0))
	# 4. нет ответа → нажал снова, пока прежний запрос идёт: нового нет, ждём прежний (до 12 с); его отказ после
	# «нет ответа» — без второго сообщения; дальше нажатие — новый запрос, то же тело
	Feedback.track_test = "wait"
	await _j5_fresh()
	c0 = Feedback.captured.size()
	_j5_press()
	uid = Feedback.captured[c0]["uid"]
	Share.send_tick(12.5)
	_j5_press()
	bs = _j5_btn_state()
	if Feedback.captured.size() != c0 + 1 or not Share.sending() or bs[1]:
		_fail("J5 повтор при идущем запросе: запросов %d (ждали 1), идёт %s, кнопка %s" % [Feedback.captured.size() - c0,
			Share.sending(), bs])
	n0 = Nav.toast.shown_n
	Share.send_tick(12.5)
	if Nav.toast.shown_n != n0 + 1 or Nav.toast.text != J5_NO:
		_fail("J5 повтор при идущем запросе: через 12 с — «%s» (показов %d)" % [Nav.toast.text, Nav.toast.shown_n - n0])
	n0 = Nav.toast.shown_n
	Feedback.track_set_test(uid, "fail")
	Share.send_tick(0.1)
	await _frames(1)
	if Nav.toast.shown_n != n0 or Share._sending.has(uid) or not _j5_btn_state()[1] or SaveGame.assign["sent"]:
		_fail("J5 отказ после «нет ответа»: сообщений %d, ещё ждём %s, кнопка %s" % [Nav.toast.shown_n - n0,
			Share._sending.has(uid), _j5_btn_state()])
	Feedback.track_test = "ok"
	_j5_press()
	if Feedback.captured.size() != c0 + 2 or _j5_body(c0) != _j5_body(c0 + 1):
		_fail("J5 повтор после отказа: запросов %d, тела одинаковы %s" % [Feedback.captured.size() - c0,
			Feedback.captured.size() == c0 + 2 and _j5_body(c0) == _j5_body(c0 + 1)])
	Share.send_tick(0.1)
	if not SaveGame.assign["sent"]:
		_fail("J5 повтор после отказа: sent не отмечен")
	# 5. окно закрыли и ушли на другой экран до ответа — исход всё равно обработан
	Feedback.track_test = "wait"
	await _j5_fresh()
	c0 = Feedback.captured.size()
	_j5_press()
	uid = Feedback.captured[c0]["uid"]
	Share.close()
	Nav.go("seating")
	await _frames(2)
	n0 = Nav.toast.shown_n
	Feedback.track_set_test(uid, "ok")
	Share.send_tick(0.1)
	await _frames(1)
	if not SaveGame.assign["sent"] or Nav.toast.shown_n <= n0 or Nav.toast.text != J5_OK or Share.dlg != null:
		_fail("J5 окно закрыто: sent %s, сообщение «%s», окно %s" % [SaveGame.assign["sent"], Nav.toast.text, Share.dlg])
	Nav.toast.timer = 0.0
	Nav.go("title")
	await _frames(1)
	# 6. до ответа ученик открыл другое задание — его не помечаем и молчим; успех — у прежнего (assign_old)
	for fin: String in ["ok", "fail"]:
		Feedback.track_test = "wait"
		await _j5_fresh()
		var id0: String = SaveGame.assign["id"]
		c0 = Feedback.captured.size()
		_j5_press()
		uid = Feedback.captured[c0]["uid"]
		Share.close()
		SaveGame.start_assignment(_assign_of(["caster"]))
		var id1: String = SaveGame.assign["id"]
		n0 = Nav.toast.shown_n
		Feedback.track_set_test(uid, fin)
		Share.send_tick(0.1)
		await _frames(1)
		var old_sent: Variant = null
		for e: Dictionary in SaveGame.assign_old:
			if e["id"] == id0:
				old_sent = e["sent"]
		if id1 == id0 or SaveGame.assign["sent"] or Nav.toast.shown_n != n0 or old_sent != (fin == "ok"):
			_fail("J5 задание сменилось (%s): новое помечено %s, сообщений %d, прежнее sent %s" % [fin, SaveGame.assign["sent"],
				Nav.toast.shown_n - n0, old_sent])
	# 7. итог изменился между нажатиями (окно итога — и до конца задания): отказ на «1 из 2», пункт доделан → новый
	# запрос с обоими пунктами и другим uid, успех — sent
	Feedback.track_test = "fail"
	await _j5_fresh(["flat", "caster"])
	c0 = Feedback.captured.size()
	_j5_press()
	Share.send_tick(0.1)
	_j5_done("caster")
	Feedback.track_test = "ok"
	_j5_press()
	if Feedback.captured.size() != c0 + 2:
		_fail("J5 итог изменился: запросов %d (ждали 2)" % (Feedback.captured.size() - c0))
	else:
		var j0: Dictionary = Feedback.captured[c0]["jobs"]
		var j1: Dictionary = Feedback.captured[c0 + 1]["jobs"]
		if Feedback.captured[c0]["uid"] == Feedback.captured[c0 + 1]["uid"] or j0["caster"]["done"] \
				or not (j1["flat"]["done"] and j1["caster"]["done"]):
			_fail("J5 итог изменился: второй запрос не новый или не полный: %s → %s" % [_j5_body(c0).left(160),
				_j5_body(c0 + 1).left(160)])
	n0 = Nav.toast.shown_n
	Share.send_tick(0.1)
	if not SaveGame.assign["sent"] or Nav.toast.shown_n <= n0 or Nav.toast.text != J5_OK:
		_fail("J5 итог изменился: sent %s, сообщение «%s»" % [SaveGame.assign["sent"], Nav.toast.text])
	# 8. устаревший запрос: «нет ответа» на «1 из 2», пункт доделан, новый запрос (тоже ждёт); исход прежнего — не
	# исход задания (ни sent, ни сообщения, кнопка держится новым); исход нового — sent и «отправлен»
	Feedback.track_test = "wait"
	await _j5_fresh(["flat", "caster"])
	c0 = Feedback.captured.size()
	_j5_press()
	var uid0: String = Feedback.captured[c0]["uid"]
	Share.send_tick(12.5)
	_j5_done("caster")
	_j5_press()
	var uid1: String = Feedback.captured[-1]["uid"] if Feedback.captured.size() == c0 + 2 else ""
	if uid1 == "" or uid1 == uid0 or not Share.sending() or _j5_btn_state()[1]:
		_fail("J5 устаревший запрос: нового запроса нет (%d) или uid тот же, идёт %s, кнопка %s" % [
			Feedback.captured.size() - c0, Share.sending(), _j5_btn_state()])
	n0 = Nav.toast.shown_n
	Feedback.track_set_test(uid0, "ok")
	Share.send_tick(0.1)
	await _frames(1)
	if SaveGame.assign["sent"] or Nav.toast.shown_n != n0 or _j5_btn_state()[1] or Share._sending.has(uid0) \
			or not Share.sending():
		_fail("J5 устаревший запрос ответил «ok»: sent %s, сообщений %d, кнопка %s, прежний ещё ждётся %s, идёт %s" % [
			SaveGame.assign["sent"], Nav.toast.shown_n - n0, _j5_btn_state(), Share._sending.has(uid0), Share.sending()])
	if uid1 != "":
		Feedback.track_set_test(uid1, "ok")
		Share.send_tick(0.1)
		await _frames(1)
		if not SaveGame.assign["sent"] or Nav.toast.shown_n <= n0 or Nav.toast.text != J5_OK \
				or _j5_btn_state()[2] != "УЖЕ ОТПРАВЛЕНО":
			_fail("J5 новый запрос ответил «ok»: sent %s, сообщение «%s», кнопка %s" % [SaveGame.assign["sent"],
				Nav.toast.text, _j5_btn_state()])
	Share._close_dlg()
	Share._send_body.clear()
	Share._sending.clear()
	Feedback.track_test = tt0
	Nav.toast.timer = 0.0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()


# ---- J5 на компьютере: настоящий HTTPRequest на локальный сервер (TCPServer здесь же, 127.0.0.1) ----
var _srv: TCPServer
var _srv_code := 200
var _srv_hold := false                     # держать ответ (поздний ответ)
var _srv_got: Array = []                   # тела запросов
var _srv_peers: Array = []                 # [StreamPeerTCP, байты, ответить]


func _srv_poll() -> void:
	while _srv.is_connection_available():
		_srv_peers.append([_srv.take_connection(), PackedByteArray(), false])
	for pr: Array in _srv_peers.duplicate():
		var c: StreamPeerTCP = pr[0]
		c.poll()
		var n := c.get_available_bytes()
		if n > 0:
			pr[1] = (pr[1] as PackedByteArray) + (c.get_data(n)[1] as PackedByteArray)
		var raw: PackedByteArray = pr[1]
		if not pr[2]:
			var s := raw.get_string_from_ascii()
			var i := s.find("\r\n\r\n")
			if i < 0:
				continue
			var cl := 0
			for ln: String in s.substr(0, i).split("\r\n"):
				if ln.to_lower().begins_with("content-length:"):
					cl = int(ln.split(":")[1].strip_edges())
			if raw.size() < i + 4 + cl:
				continue
			_srv_got.append(raw.slice(i + 4, i + 4 + cl).get_string_from_ascii())
			pr[2] = true
		if _srv_hold:
			continue
		c.put_data(("HTTP/1.1 %d X\r\nContent-Length: 2\r\nConnection: close\r\n\r\nok" % _srv_code).to_ascii_buffer())
		c.disconnect_from_host()
		_srv_peers.erase(pr)


## Ждать (настоящие кадры) пока отправка не закончится или limit секунд.
func _srv_wait(limit: float, until: Callable) -> void:
	var t0 := Time.get_ticks_msec()
	while Time.get_ticks_msec() - t0 < limit * 1000.0:
		_srv_poll()
		if until.call():
			return
		await get_tree().process_frame


func _j5_http() -> void:
	var lang0 := Loc.code
	Loc.set_lang("ru")
	var url0 := Feedback.url
	var tt0 := Feedback.track_test
	var ob_path := Feedback.outbox
	var ob0: Variant = FileAccess.get_file_as_string(ob_path) if FileAccess.file_exists(ob_path) else null
	_srv = TCPServer.new()
	if _srv.listen(0, "127.0.0.1") != OK:
		_fail("J5 HTTP: локальный сервер не поднялся")
		return
	var port := _srv.get_local_port()
	Feedback.track_test = ""
	Feedback.url = "http://127.0.0.1:%d/exec" % port         # только локальный адрес — в таблицу ничего не уходит
	var not_sending := func() -> bool: return not Share.sending()
	# 200 → «отправлен», очередь пуста
	_srv_code = 200
	_srv_got.clear()
	await _j5_fresh()
	_j5_press()
	await _srv_wait(8.0, not_sending)
	if _srv_got.size() != 1 or not SaveGame.assign["sent"] or Nav.toast.text != J5_OK or _j5_btn_state()[2] != "УЖЕ ОТПРАВЛЕНО":
		_fail("J5 HTTP 200: запросов %d, sent %s, сообщение «%s», кнопка %s" % [_srv_got.size(), SaveGame.assign["sent"],
			Nav.toast.text, _j5_btn_state()])
	# 500 → «не отправилось», sent нет; потом 200 — тот же запрос байт в байт
	_srv_code = 500
	_srv_got.clear()
	await _j5_fresh()
	_j5_press()
	await _srv_wait(8.0, not_sending)
	if _srv_got.size() != 1 or SaveGame.assign["sent"] or Nav.toast.text != J5_NO or not _j5_btn_state()[1]:
		_fail("J5 HTTP 500: запросов %d, sent %s, сообщение «%s», кнопка %s" % [_srv_got.size(), SaveGame.assign["sent"],
			Nav.toast.text, _j5_btn_state()])
	_srv_code = 200
	_j5_press()
	await _srv_wait(8.0, not_sending)
	if _srv_got.size() != 2 or _srv_got[0] != _srv_got[1] or not SaveGame.assign["sent"] or Nav.toast.text != J5_OK:
		_fail("J5 HTTP 500 → 200: запросов %d, тела одинаковы %s, sent %s, сообщение «%s»" % [_srv_got.size(),
			_srv_got.size() == 2 and _srv_got[0] == _srv_got[1], SaveGame.assign["sent"], Nav.toast.text])
	# поздний ответ: сервер держит ответ, 12 с «прошли» (send_tick) — «не отправилось»; ответ пришёл — «отправлен»
	_srv_got.clear()
	_srv_hold = true
	await _j5_fresh()
	_j5_press()
	await _srv_wait(5.0, func() -> bool: return _srv_got.size() == 1)
	Share.send_tick(Share.SEND_WAIT)
	await _frames(1)
	if SaveGame.assign["sent"] or Nav.toast.text != J5_NO or not _j5_btn_state()[1]:
		_fail("J5 HTTP нет ответа: sent %s, сообщение «%s», кнопка %s" % [SaveGame.assign["sent"], Nav.toast.text, _j5_btn_state()])
	_j5_press()                                 # прежний запрос ещё идёт — нового нет
	_srv_hold = false
	await _srv_wait(8.0, func() -> bool: return SaveGame.assign["sent"])
	if _srv_got.size() != 1 or not SaveGame.assign["sent"] or Nav.toast.text != J5_OK:
		_fail("J5 HTTP поздний ответ: запросов %d, sent %s, сообщение «%s»" % [_srv_got.size(), SaveGame.assign["sent"],
			Nav.toast.text])
	# очередь: 500 на «1 из 2» (в очереди — он), пункт доделан, снова 500 — в очереди один запрос, новый; 200 — пусто
	if FileAccess.file_exists(Feedback.outbox):
		DirAccess.remove_absolute(Feedback.outbox)
	_srv_code = 500
	await _j5_fresh(["flat", "caster"])
	_j5_press()
	await _srv_wait(8.0, not_sending)
	var q0 := _j5_outbox()
	var uq0 := Share._cur_uid(SaveGame.assign["id"])
	_j5_done("caster")
	_j5_press()
	await _srv_wait(8.0, not_sending)
	var q1 := _j5_outbox()
	var uq1 := Share._cur_uid(SaveGame.assign["id"])
	_srv_code = 200
	_j5_press()
	await _srv_wait(8.0, not_sending)
	var q2 := _j5_outbox()
	if q0 != [uq0] or uq1 == uq0 or q1 != [uq1] or not q2.is_empty() or not SaveGame.assign["sent"]:
		_fail("J5 HTTP очередь: после 500 %s (ждали [%s]), итог изменился и 500 — %s (ждали только [%s]), после 200 — %s, sent %s"
			% [q0, uq0, q1, uq1, q2, SaveGame.assign["sent"]])
	# нет сети (порт не слушает) → «не отправилось»
	_srv.stop()
	await _j5_fresh()
	_j5_press()
	var uid: String = Share._send_body[SaveGame.assign["id"]]["uid"]
	var t0 := Time.get_ticks_msec()
	await _srv_wait(25.0, func() -> bool: return Feedback.track_state(uid) != "wait")
	var secs := (Time.get_ticks_msec() - t0) / 1000.0
	await _frames(2)
	if SaveGame.assign["sent"] or Nav.toast.text != J5_NO or Feedback.track_state(uid) != "fail":
		_fail("J5 HTTP нет сети: sent %s, сообщение «%s», исход «%s» через %.1f с" % [SaveGame.assign["sent"], Nav.toast.text,
			Feedback.track_state(uid), secs])
	for pr: Array in _srv_peers:
		(pr[0] as StreamPeerTCP).disconnect_from_host()
	_srv_peers.clear()
	Feedback.url = url0
	Feedback.track_test = tt0
	if ob0 == null:
		if FileAccess.file_exists(ob_path):
			DirAccess.remove_absolute(ob_path)
	else:
		var f := FileAccess.open(ob_path, FileAccess.WRITE)
		if f:
			f.store_string(str(ob0))
	Share._close_dlg()
	Share._send_body.clear()
	Share._sending.clear()
	Nav.toast.timer = 0.0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()
