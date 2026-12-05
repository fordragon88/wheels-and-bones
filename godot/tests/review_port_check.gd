extends Node
## Перенос правок game.py по внешней проверке 26.11 (коммит b67dc24: E29.3, E31.2, E35.3, E37.1–E37.3, проценты
## громкости) в Godot. Зовёт самопроверка (tests/selftest_runner.gd, и отдельно «-- --test --only review-port»).
## run(R) → строка для итога; ошибки — R.err().
## 01.12: здесь же (рядом с E29.3) — решение владельца «сообщение об ошибке не называет нужный инструмент и деталь» (_no_hint).

var R: Node


func run(runner: Node) -> String:
	R = runner
	var done: PackedStringArray = []
	done.append(_instr_pc())
	done.append(await _vol_pct())
	done.append(await _alt_msg())
	done.append(await _no_hint())
	done.append(await _no_early_hint())
	done.append(await _dense_cap())
	done.append(await _seat_demo_focus())
	done.append(await _bak_bad())
	return "перенос game.py 26.11: " + ", ".join(done)


func _fail(msg: String) -> void:
	R.err("перенос game.py 26.11: " + msg)


# ---- E37.1: текст шага и теста на компьютере — fit_wrapped_size(…, 560, 19, INSTR_ROOM 124), как draw_job game.py ----
const COMBOS := [["ru", 0, false], ["ru", 1, false], ["ru", 2, false], ["ru", 3, false], ["en", 0, false],
	["en", 1, false], ["en", 2, false], ["en", 3, false], ["en", 0, true], ["en", 2, true], ["en", 3, true]]


func _set_text(lang: String, t: int, easy: bool) -> void:
	Settings.lang = lang
	Loc.code = lang
	Settings.a11y["text"] = t
	Settings.a11y["font"] = easy
	UI.clear_font_cache()


func _instr_pc() -> String:
	var keep := [Settings.lang, Loc.code, Settings.a11y.get("text", 0), Settings.a11y.get("font", false), Settings.text_cap,
		UI._touch, UI._phone]
	Settings.text_cap = 0.0
	UI._touch = 0
	UI._phone = 0
	var JobScr: GDScript = load("res://screens/job.gd")
	var steps: Array = []
	var tests: Array = []
	for job: Dictionary in Content.jobs:
		for c: Dictionary in Content.cases(job):
			var cid := str(c["id"]) + ":" + str(c.get("_variant", "-"))
			for st: Dictionary in c.get("steps", []):
				steps.append([cid, str(st["instr"])])
			if str(c.get("test", "")) != "" and not tests.has([cid, str(c["test"])]):
				tests.append([cid, str(c["test"])])
	var room: float = JobScr.INSTR_ROOM_PC
	var over := 0
	var changed100 := 0
	var shrunk150 := 0
	var worst := ""
	for cb: Array in COMBOS:
		_set_text(cb[0], cb[1], cb[2])
		for kind in 2:
			for s: Array in (steps if kind == 0 else tests):
				var tx := Loc.t(s[1])
				var w: float = JobScr.instr_width() if kind == 0 else 560.0
				var sz: int = JobScr.instr_size(tx) if kind == 0 else JobScr.instr_size(tx, 560)
				var h: float = UI.wrap_lines(tx, w, sz).size() * (UI.line_height(sz) + 2) - 2
				if h > room + 0.01:
					over += 1
					worst = "%s %d%%%s %s: %d px > %d" % [cb[0], [100, 112, 125, 150][cb[1]], " easy" if cb[2] else "", s[0],
						int(ceilf(h)), int(room)]
				if cb[1] == 0 and sz != 19:
					changed100 += 1
				if cb[1] == 3 and sz < 19:
					shrunk150 += 1
	Settings.lang = keep[0]
	Loc.code = keep[1]
	Settings.a11y["text"] = keep[2]
	Settings.a11y["font"] = keep[3]
	Settings.text_cap = keep[4]
	UI._touch = keep[5]
	UI._phone = keep[6]
	UI.clear_font_cache()
	if over > 0:
		_fail("E37.1: текст шага/теста на компьютере заходит на коляску в %d случаях (например, %s)" % [over, worst])
	if changed100 > 0:
		_fail("E37.1: при 100 %% текст шага/теста мельче 19 в %d случаях (должен быть прежним)" % changed100)
	return "E37.1 текст шага на ПК над коляской (%d шагов, %d тестов × %d сочетаний; при 150 %% мельче — %d)" \
		% [steps.size(), tests.size(), COMBOS.size(), shrunk150]


# ---- проценты громкости — округлением (game.py round: 0,29 → 29 %) ----
func _vol_pct() -> String:
	var SD: GDScript = load("res://ui/settings_dialog.gd")
	for pair: Array in [[0.29, 29], [0.57, 57], [0.58, 58], [1.0, 100], [0.0, 0], [0.354, 35], [0.355, 36]]:
		if SD.vol_pct(pair[0]) != pair[1]:
			_fail("проценты громкости: %s → %d%% (game.py %d%%)" % [pair[0], SD.vol_pct(pair[0]), pair[1]])
	var v0: float = Settings.vol.get("master", 1.0)
	var tab0: String = SD.tab
	Settings.vol["master"] = 0.29
	SD.tab = "sound"
	Nav.open_settings()
	await R._frames(2)
	var sl := Nav.settings.find_child("Vol_master", true, false) as Control if Nav.settings != null else null
	if sl == null or not sl.accessibility_name.ends_with(": 29%"):
		_fail("проценты громкости: ползунок «Общая громкость» при 0,29 — «%s»" % (sl.accessibility_name if sl else "нет"))
	Nav.close_settings()
	await R._frames(2)
	Settings.vol["master"] = v0
	SD.tab = tab0
	return "проценты громкости округлением (0,29 → 29 %)"


# ---- E29.3: «Деталь верная, но инструмент не тот» и для alt-деталей; «Инструмент верный…» и для alt_tools ----
func _find_step(field: String) -> Array:
	for job: Dictionary in Content.jobs:
		for c: Dictionary in Content.cases(job):
			var sts: Array = c.get("steps", [])
			for i in sts.size():
				var st: Dictionary = sts[i]
				if not (st.get(field, []) as Array).is_empty() and str(st.get("wrongmsg", "")) == "" \
						and not st.get("mini") is Dictionary:
					return [job["id"], int(c.get("_variant", 0)), i, st, sts]
	return []


func _alt_msg() -> String:
	var code0 := Loc.code
	Loc.code = "ru"
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var n := 0
	for field: String in ["alt", "alt_tools"]:
		var f := _find_step(field)
		if f.is_empty():
			_fail("E29.3: нет шага с %s без wrongmsg" % field)
			continue
		var st: Dictionary = f[3]
		var tools_ok: Array = [st["tool"]] + st.get("alt_tools", [])
		var parts_ok: Array = [st["part"]] + st.get("alt", [])
		var tid: String = st["tool"]
		var pid: String = st["part"]
		if field == "alt":                     # чужой инструмент на alt-деталь
			pid = st["alt"][0]
			for t: String in Content.tools:
				if not t in tools_ok:
					tid = t
					break
		else:                                  # alt-инструмент на чужую деталь (из других шагов того же задания)
			tid = st["alt_tools"][0]
			for s2: Dictionary in f[4]:
				if not s2["part"] in parts_ok:
					pid = s2["part"]
					break
		Nav.go("job", {"job": f[0], "variant": f[1]})
		await R._frames(2)
		var j: Node = Nav.current
		j.phase = "repair"
		j.step_idx = f[2]
		var res: String = j.do_action(tid, pid)
		var want := "Деталь верная, но инструмент не тот." if field == "alt" else "Инструмент верный, но не та деталь."
		var msg: String = str(j.dispute.get("msg", ""))
		# 01.12 (владелец): сообщение ровно такое — без «Нужен: …» / «Цель: …»; в окне спора — тот же текст
		if res != "wrong" or msg != want:
			_fail("E29.3: %s шаг %d, %s → %s (%s): «%s» (%s), ждали «%s»" % [f[0], f[2], tid, pid, field, msg, res, want])
		n += 1
	Loc.code = code0
	Nav.go("hub")
	await R._frames(2)
	return "E29.3 подсказка «деталь/инструмент верные» и для alt (%d)" % n


# ---- 01.12 (владелец): «не хочу, чтобы игроку прямо подсказывали, какой инструмент» — сообщение об ошибке не называет
# ни нужный инструмент, ни нужную деталь. Перебор: все задания × варианты × шаги без wrongmsg — не тот инструмент на
# верную деталь, верный инструмент на чужую деталь, оба не те; Гильдия (учебный режим) — все про-задания × операции,
# не тот инструмент. Проверяются текст плашки, текст окна спора («Я НЕ СОГЛАСЕН») и английский перевод (Loc.t, EN):
# нет имени ни одного верного инструмента (tool + alt_tools) и ни одной верной детали (part + alt), RU и EN.
const NO_HINT_MSGS := ["Деталь верная, но инструмент не тот.", "Инструмент верный, но не та деталь.",
	"Не то. Перечитай шаг и подсказку.", "Инструмент не тот."]


func _names_in(msgs: Array, tool_ids: Array, part_ids: Array) -> String:
	var names: Array = []
	for t: String in tool_ids:
		names.append(str(Content.tools[t]["name"]))
	for p: String in part_ids:
		if p != "":
			names.append(Content.part_name(p))
	var code0 := Loc.code
	var found := ""
	for nm: String in names:
		Loc.code = "en"
		var en := Loc.t(nm)
		Loc.code = code0
		for m: String in msgs:
			for x: String in [nm, en]:
				if x.strip_edges() != "" and m.to_lower().contains(x.strip_edges().to_lower()):
					found = "«%s» в «%s»" % [x, m]
	return found


func _check_msgs(where: String, scr: Node, res: String, tool_ids: Array, part_ids: Array) -> bool:
	var msg: String = str(scr.dispute.get("msg", ""))
	var shown: String = Nav.toast.text
	var code0 := Loc.code
	Loc.code = "en"
	var en_msg := Loc.t(msg)
	var en_shown := Loc.t(shown)
	Loc.code = code0
	if res != "wrong" or msg != shown or not msg in NO_HINT_MSGS or en_msg == msg:
		_fail("01.12 без подсказки: %s — «%s» / плашка «%s» / EN «%s» (%s)" % [where, msg, shown, en_msg, res])
		return false
	var hit := _names_in([msg, shown, en_msg, en_shown], tool_ids, part_ids)
	if hit != "":
		_fail("01.12 без подсказки: %s — в сообщении об ошибке названо нужное: %s" % [where, hit])
		return false
	return true


func _no_hint() -> String:
	var code0 := Loc.code
	Loc.code = "ru"
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var n_job := 0
	var n_tech := 0
	var bad := 0
	for job: Dictionary in Content.jobs:
		for c: Dictionary in Content.cases(job):
			Nav.go("job", {"job": job["id"], "variant": int(c.get("_variant", 0)) if job.has("variants") else -1})
			await R._frames(1)
			var j: Node = Nav.current
			var sts: Array = j.job.get("steps", [])
			for i in sts.size():
				var st: Dictionary = sts[i]
				if str(st.get("wrongmsg", "")) != "":
					continue
				var tools_ok: Array = [st["tool"]] + st.get("alt_tools", [])
				var parts_ok: Array = [st["part"]] + st.get("alt", [])
				var wrong_tool := ""
				for t: String in Content.tools:
					if not t in tools_ok:
						wrong_tool = t
						break
				var wrong_part := ""
				for p: String in j.job.get("parts", []) + Content.parts.keys():
					if not p in parts_ok:
						wrong_part = p
						break
				for tp: Array in [[wrong_tool, st["part"]], [st["tool"], wrong_part], [wrong_tool, wrong_part]]:
					j.phase = "repair"
					j.step_idx = i
					j.mistakes = 0
					j.dispute = {}
					var res: String = j.do_action(tp[0], tp[1])
					if not _check_msgs("%s:%s шаг %d, %s → %s" % [job["id"], c.get("_variant", "-"), i, tp[0], tp[1]],
							j, res, tools_ok, parts_ok):
						bad += 1
					n_job += 1
	for tj: Dictionary in Content.tech_jobs:
		Nav.go("tech", {"job": tj["id"], "exam": false})
		await R._frames(1)
		var scr: Node = Nav.current
		for st: Dictionary in scr.job["steps"]:
			var wrong_tool := ""
			for t: String in Content.tools:
				if t != st["tool"]:
					wrong_tool = t
					break
			scr.done_steps = {}
			for a: String in st["after"]:
				scr.done_steps[a] = true
			scr.mistakes = 0
			scr.dispute = {}
			var res: String = scr.do_tech_action(wrong_tool, st["id"])
			if not _check_msgs("Гильдия %s/%s, %s" % [tj["id"], st["id"], wrong_tool], scr, res, [st["tool"]],
					[str(st.get("part", ""))]):
				bad += 1
			n_tech += 1
	Loc.code = code0
	SaveGame.reset()
	Nav.go("hub")
	await R._frames(2)
	return "ошибка не называет нужный инструмент и деталь (01.12): %d ходов в заданиях, %d в Гильдии, RU/EN" % [n_job, n_tech]


# ---- 01.12 (владелец): «Рано!» в Гильдии не называет шаг — и в учебном режиме, и на экзамене одно сообщение. Перебор:
# все про-задания × шаги × каждый невыполненный предшественник (after, не safety — тот даёт провал): всё прочее
# выполнено, этот — нет; верный инструмент на шаг. Сообщение — ровно EARLY_MSG (плашка, окно спора, EN — перевод), и в нём
# (RU и EN) нет текста (instr) ни одного шага задания.
const EARLY_MSG := "Рано! Порядок операций нарушен."


func _no_early_hint() -> String:
	var code0 := Loc.code
	Loc.code = "ru"
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var n := 0
	for tj: Dictionary in Content.tech_jobs:
		Nav.go("tech", {"job": tj["id"], "exam": false})
		await R._frames(1)
		var scr: Node = Nav.current
		var instrs: Array = []
		for st: Dictionary in scr.job["steps"]:
			var ru := str(st["instr"]).strip_edges()
			Loc.code = "en"
			instrs.append_array([ru, Loc.t(ru).strip_edges()])
			Loc.code = "ru"
		for st: Dictionary in scr.job["steps"]:
			for a: String in st["after"]:
				if scr.step_by_id(a)["safety"]:
					continue
				for ex: bool in [false, true]:
					scr.exam = ex
					scr.done_steps = {}
					for o: Dictionary in scr.job["steps"]:
						if o["id"] != a and o["id"] != st["id"]:
							scr.done_steps[o["id"]] = true
					scr.mistakes = 0
					scr.dispute = {}
					var res: String = scr.do_tech_action(st["tool"], st["id"])
					var msg: String = str(scr.dispute.get("msg", ""))
					var shown: String = Nav.toast.text
					Loc.code = "en"
					var en_msg := Loc.t(msg)
					var en_shown := Loc.t(shown)
					Loc.code = "ru"
					var where := "Гильдия %s/%s раньше %s%s" % [tj["id"], st["id"], a, " (экзамен)" if ex else ""]
					n += 1
					if res != "wrong" or scr.done_steps.has(st["id"]) or msg != EARLY_MSG or shown != EARLY_MSG \
							or en_msg == msg:
						_fail("01.12 «Рано!» без шага: %s — «%s» / плашка «%s» / EN «%s» (%s)" % [where, msg, shown, en_msg, res])
						continue
					for ins: String in instrs:
						var hit := ""
						for m: String in [msg, shown, en_msg, en_shown]:
							if ins != "" and m.to_lower().contains(ins.to_lower()):
								hit = m
						if hit != "":
							_fail("01.12 «Рано!» без шага: %s — в сообщении назван шаг «%s»: «%s»" % [where, ins, hit])
							break
		scr.exam = false
	Loc.code = code0
	SaveGame.reset()
	Nav.go("hub")
	await R._frames(2)
	return "«Рано!» в Гильдии не называет шаг (01.12): %d попыток, учебный режим и экзамен, RU/EN" % n


# ---- E37.1: окно замечания и справка F1 — потолок текста 125 % (text_cap), с первого кадра окна ----
func _dense_cap() -> String:
	var t0: int = Settings.a11y.get("text", 0)
	Settings.a11y["text"] = 3
	UI.clear_font_cache()
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	Nav.go("hub")
	await R._frames(2)
	if Settings.text_cap != 0.0:
		_fail("E37.1: в мастерской без окон потолок текста %s" % Settings.text_cap)
	Nav.toggle_help()
	if Settings.text_cap != 1.25:
		_fail("E37.1: справка F1 открыта — потолок текста %s (game.py: text_cap 125 %%)" % Settings.text_cap)
	Nav.toggle_help()
	await R._frames(2)
	Nav.open_flag()
	if Settings.text_cap != 1.25:
		_fail("E37.1: окно замечания открыто — потолок текста %s (game.py: text_cap 125 %%)" % Settings.text_cap)
	await R._frames(2)
	if Nav.feedback != null:
		Nav.feedback.close()
	await R._frames(2)
	if Settings.text_cap != 0.0:
		_fail("E37.1: окно замечания закрыто — потолок текста остался %s" % Settings.text_cap)
	Settings.a11y["text"] = t0
	UI.clear_font_cache()
	return "E37.1 окно замечания и справка F1 — текст не крупнее 125 %"


# ---- E37.2: «ПОКАЗАТЬ НОРМУ» — только у урока с позой-ошибкой; E37.3: ползунок примерки в фокусе с нажатия ----
func _seat_demo_focus() -> String:
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	Nav.go("seating")
	await R._frames(2)
	var s: Node = Nav.current
	s.set_tab("lessons")
	await R._frames(1)
	var with_err := 0
	for i in (s.lessons() as Array).size():
		s.pick_lesson(i)
		await R._frames(1)
		var lp: Dictionary = s._lpose()
		var err := false
		for k: String in ["p", "slide", "deep", "knee_up", "dangle", "front"]:
			err = err or lp.has(k)
		with_err += 1 if err else 0
		var tg: Node = s._dyn.get_node_or_null("Toggle")
		if (tg != null) != err:
			_fail("E37.2: урок %d — кнопка «ПОКАЗАТЬ НОРМУ» %s, поза-ошибка %s" % [i + 1, tg != null, err])
	s.set_tab("fit")
	await R._frames(2)
	var keys: Array = s.slider_keys()
	var sl: Control = s._dyn.get_node_or_null("Slider_" + str(keys[-1])) if not keys.is_empty() else null
	if sl == null:
		_fail("E37.3: нет ползунка примерки")
	else:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = true
		e.position = sl.size / 2.0
		sl._gui_input(e)
		var focused: bool = sl.has_focus() and s.focus_key == str(keys[-1])
		var up := InputEventMouseButton.new()
		up.button_index = MOUSE_BUTTON_LEFT
		up.pressed = false
		up.position = e.position
		sl._gui_input(up)
		if not focused:
			_fail("E37.3: нажатие на ползунок «%s» не ставит фокус (фокус %s, focus_key «%s»)"
				% [keys[-1], sl.has_focus(), s.focus_key])
	Nav.go("hub")
	await R._frames(2)
	return "E37.2 «ПОКАЗАТЬ НОРМУ» только у %d уроков с позой-ошибкой, E37.3 фокус ползунка с нажатия" % with_err


# ---- E31.2: «Вернуть прежний прогресс» с битой копией — прогресс прежний, копия не стирается, честное сообщение ----
func _bak_bad() -> String:
	if Settings.store_has("save.bak.json"):      # у игрока есть своя копия — её не трогаем, проверка пропускается
		return "E31.2 пропущено (есть копия игрока)"
	var p0: bool = SaveGame.persist
	SaveGame.reset()
	SaveGame.done = {"flat": true}
	Settings.store_write("save.bak.json", "{\"done\": [\"cast")   # оборванная копия
	SaveGame.persist = true                      # путь хранилища (в --test обычно копия в памяти)
	var saved := SaveGame.has_backup()
	var ok := (SaveGame.restore_backup() != SaveGame.RESTORE_BAD) if saved else true   # C2 (06.12): итог — число
	SaveGame.persist = p0
	var left := Settings.store_has("save.bak.json")
	if not saved or ok or not left or not SaveGame.done.has("flat"):
		_fail("E31.2: битая копия — restore %s, копия осталась %s, прогресс %s" % [ok, left, SaveGame.done.keys()])
	var SD: GDScript = load("res://ui/settings_dialog.gd")
	var code0 := Loc.code
	Loc.code = "en"
	if Loc.t(SD.BAK_BAD_MSG) == SD.BAK_BAD_MSG:
		_fail("E31.2: нет перевода «%s»" % SD.BAK_BAD_MSG)
	Loc.code = code0
	Settings.store_remove("save.bak.json")
	SaveGame.reset()
	return "E31.2 битая копия прогресса не стирается, прогресс прежний"
