extends Node
## Аудит 22.12, вторая группа (tools/audit_1222/AUDIT.md, разделы 5 и 13; reports/a11y.md): озвучка, клавиатура, цвет
## индикатора, рисунок таза. Зовёт самопроверка (и отдельно «-- --test --only review-1222a»). run(R) → строка итога.
##   G3 — итог проваленного зачёта: строки с экрана, а не «Зачёт / Passed: 0 из 7»;     A8 — почему ответ неверен — вслух;
##   A2 — ошибки окон кодов и исход копирования — вслух, «Скопировано» — только когда скопировано;
##   A3 — T читает всё, что написано на экране или в окне;                              A4 — отметил, выбрал — сказано;
##   A5 — исход отправки не обрывается названием кнопки;                                A9 — фокус не пропадает;
##   A10 — фразы не двоятся;   A12 — F2 меняет надпись открытой вкладки;                A17 — «СТРАВИТЬ (недоступно)»;
##   VD1 — «ЖЁЛТЫЙ» и «КРАСНЫЙ» — своим цветом;                                         VP1 — в норме таз ровный.
## И находки независимой проверки этих правок (22.12, вечер): R и T с кнопки окна с полем, F2 под «Ссылкой-заданием», отмена
## «Я НЕ СОГЛАСЕН» после 25 с, рисунок и звёзды в T, окно закрыли в кадре клавиши T.
## Окна браузера (поле страницы, живые области) — web_smoke codekeys. В таблицу ничего не уходит (Feedback.track_test).

const HINT := "Не то. Перечитай шаг и подсказку."   # настоящая подсказка (у неё есть английский: полная самопроверка его ищет)

var R: Node


class ScriptErrors extends Logger:
	var got: Array[String] = []

	func _log_error(_function: String, file: String, line: int, code: String, rationale: String, _editor_notify: bool,
			error_type: int, _script_backtraces: Array[ScriptBacktrace]) -> void:
		if error_type == ERROR_TYPE_SCRIPT:
			got.append("%s:%d %s %s" % [file, line, code, rationale])


func run(runner: Node) -> String:
	R = runner
	var log_ := ScriptErrors.new()
	OS.add_logger(log_)
	var lang0 := Loc.code
	var voices0: bool = Settings.a11y.get("voices", true)
	var asked0: bool = Share.resume_asked
	Share.resume_asked = true
	Settings.a11y["voices"] = false                # реплики героев — отдельные фразы, здесь мешают считать
	Loc.set_lang("ru")
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for j: Dictionary in Content.jobs.slice(0, 6):
		SaveGame.mark_job(j["id"], 2)
	var done: PackedStringArray = []
	await _quiz()
	done.append("зачёт: итог словами экрана, пояснение к ошибке, фокус после «ещё раз» (G3, A8, A9)")
	await _seat_names()
	await _reasons()
	await _picks()
	done.append("выбор вслух — вкладки и клиенты, причина замечания, задания учителя (A4)")
	await _codes()
	done.append("окна кодов: ошибки и исход копирования вслух, R и T с кнопки (A2)")
	await _send()
	done.append("исход отправки не обрывается (A5)")
	await _settings()
	done.append("настройки: фокус на «НЕТ», одна фраза на переключатель, F2 — и под окном кодов (A9, A10, A12)")
	await _skips()
	done.append("пропуск шага — одной фразой (A10), «Я НЕ СОГЛАСЕН» под фокусом не исчезает и после отмены окна (A9)")
	await _screen_text()
	done.append("T читает весь экран (A3)")
	await _minis()
	done.append("показания — своим цветом, «СТРАВИТЬ» недоступна (VD1, A17)")
	_pelvis()
	done.append("в норме таз ровный (VP1)")
	OS.remove_logger(log_)
	if not log_.got.is_empty():
		_fail("ошибок скрипта %d, первая: %s" % [log_.got.size(), log_.got[0]])
	Settings.a11y["voices"] = voices0
	Share.resume_asked = asked0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()
	Nav.go("hub")
	await _frames(2)
	return "аудит 22.12, доступность: " + ", ".join(done)


func _fail(msg: String) -> void:
	R.err("аудит 22.12, доступность: " + msg)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


## Фразы, сказанные с номера n0.
func _since(n0: int) -> Array:
	return Speech.history.slice(n0)


func _said(n0: int, what: String) -> bool:
	return " | ".join(_since(n0)).contains(Speech.clean(Loc.t(what)))


func _count(n0: int, what: String) -> int:
	return " | ".join(_since(n0)).count(Speech.clean(what))


func _focus() -> String:
	var fo := get_viewport().gui_get_focus_owner()
	return str(fo.name) if fo != null else "<нет>"


## Отметка «с этого места» в журнале фраз. Журнал хранит последние 200: у предела отметка «съехала бы» и новых фраз не видно.
func _idx() -> int:
	if Speech.history.size() > 100:
		Speech.history.clear()
	return Speech.history.size()


func _key_ev(k: Key) -> InputEventKey:
	var e := InputEventKey.new()
	e.keycode = k
	e.pressed = true
	return e


# ---------------- зачёт ----------------

func _quiz() -> void:
	for lang: String in ["ru", "en"]:
		Loc.set_lang(lang)
		Nav.go("seating")
		await _frames(2)
		var scr: Node = Nav.current
		scr.set_tab("quiz")
		await _frames(2)
		var explained := 0
		for i in (scr.quiz as Array).size():
			var opts: Array = scr.quiz[scr.quiz_i]["options"]
			var bad := 0
			while opts[bad][1]:
				bad += 1
			var n0 := _idx()
			await R._press(scr._dyn.get_node("Opt_%d" % bad), true)
			await _frames(2)
			var why := str(opts[bad][2])
			if why != "":
				explained += 1
				if _count(n0, Loc.t(why)) != 1:
					_fail("зачёт (%s): пояснение «%s» сказано %d раз: %s" % [lang, Loc.t(why), _count(n0, Loc.t(why)), _since(n0)])
				var nm := str((scr._dyn.get_node("Opt_%d" % bad) as Control).accessibility_name)
				if not nm.contains(Loc.t(why)):
					_fail("зачёт (%s): в подписи ответа нет пояснения: «%s»" % [lang, nm])
			scr.quiz_next()
			await _frames(1)
		if explained < 5:
			_fail("зачёт: неверных ответов с пояснением %d — проверять нечего" % explained)
		var want := Loc.t("Верно 0 из %d" % scr.quiz.size()) + ". " + Loc.t("Для зачёта нужно %d. Перечитай уроки." % SeatLogic.quiz_pass())
		if not scr.quiz_done or A11y.summary(true) != want or A11y.summary(true).contains("Passed") or A11y.summary(true).contains("Зачёт:"):
			_fail("зачёт провален (%s): сводка «%s», ждали «%s»" % [lang, A11y.summary(true), want])
		await R._press(scr._dyn.get_node("Again"), true)
		await _frames(2)
		if _focus() != "Opt_0":
			_fail("зачёт (%s): после «ПРОЙТИ ЕЩЁ РАЗ» фокус на %s, ждали Opt_0" % [lang, _focus()])
	Loc.set_lang("ru")


# ---------------- выбор — вслух ----------------

func _seat_names() -> void:
	Nav.go("seating")
	await _frames(2)
	var scr: Node = Nav.current
	var sel := ", " + Loc.t("выбрано")
	for tb: String in ["fit", "lessons"]:
		var n0 := _idx()
		await R._press(scr.get_node("Tab_" + tb), true)
		await _frames(2)
		for other: String in ["lessons", "fit", "quiz"]:
			var nm := str((scr.get_node("Tab_" + other) as Control).accessibility_name)
			if nm.ends_with(sel) != (other == tb):
				_fail("Кабинет посадки: вкладка %s открыта, подпись %s — «%s»" % [tb, other, nm])
		var list := "Case_1" if tb == "fit" else "Lesson_1"
		n0 = _idx()
		await R._press(scr._dyn.get_node(list), true)
		await _frames(2)
		var picked := str((scr._dyn.get_node(list) as Control).accessibility_name)
		var first := str((scr._dyn.get_node(list.replace("1", "0")) as Control).accessibility_name)
		if not picked.ends_with(sel) or first.ends_with(sel) or not _said(n0, "выбрано"):
			_fail("Кабинет посадки: выбран %s — подпись «%s», у первого «%s», сказано %s" % [list, picked, first, _since(n0)])


func _reasons() -> void:
	Nav.go("hub")
	await _frames(2)
	Nav.open_flag()
	await _frames(3)
	var d: Node = Nav.feedback
	if d == null:
		_fail("окно замечания не открылось")
		return
	for i: int in [1, 0]:
		var n0 := _idx()
		await R._press(d.get_node("Reason_%d" % i), true)
		await _frames(2)
		var nm := str((d.get_node("Reason_%d" % i) as Control).accessibility_name)
		if not nm.ends_with(", " + Loc.t("выбрано")) or _count(n0, nm) < 1:
			_fail("замечание: причина %d «%s» — сказано %s" % [i, nm, _since(n0)])
	d.close()
	await _frames(2)


func _picks() -> void:
	Share.open({"mode": "builder"})
	await _frames(3)
	var b := Share.dlg.get_node("Pick_flat") as Control
	b.grab_focus()
	await _frames(2)
	for on: bool in [true, false]:
		var n0 := _idx()
		await R._key(KEY_ENTER)
		await _frames(2)
		var nm := str(b.accessibility_name)
		if nm.ends_with(", " + Loc.t("выбрано")) != on or _count(n0, nm) != 1:
			_fail("ссылка-задание: %s — подпись «%s», сказано %s" % ["отмечено" if on else "снято", nm, _since(n0)])
	# «СКОПИРОВАТЬ ССЫЛКУ» без отметок
	var n1 := _idx()
	Share.dlg_action(Share.dlg, "make")
	await _frames(2)
	if not _said(n1, "Отметь хотя бы одно задание.") or not A11y.summary(true).contains(Loc.t("Отметь хотя бы одно задание.")):
		_fail("ссылка-задание без отметок: сказано %s, сводка «%s»" % [_since(n1), A11y.summary(true)])
	Share._close_dlg()
	await _frames(1)


# ---------------- окна кодов ----------------

func _codes() -> void:
	var clip0 := Share.clip_mem
	# неверный код; R повторяет ошибку
	Share.open({"mode": "paste", "text": "чепуха"})
	await _frames(3)
	var n0 := _idx()
	Share.dlg_action(Share.dlg, "apply")
	await _frames(3)
	var bad := "Код не распознан — прогресс не тронут."
	if Share.dlg == null or not _said(n0, bad) or not A11y.summary(true).contains(Loc.t(bad)):
		_fail("неверный код: сказано %s, сводка «%s»" % [_since(n0), A11y.summary(true)])
	# буквы — полю, пока фокус в нём; с кнопки R повторяет ошибку, T читает окно
	n0 = _idx()
	for k: Key in [KEY_R, KEY_T]:
		A11y.key(_key_ev(k))
	await _frames(2)
	if _focus() != "Field" or _idx() != n0:
		_fail("R и T, пока печатают в поле (фокус %s): сказано %s" % [_focus(), _since(n0)])
	(Share.dlg.get_node("Btn_cancel") as Control).grab_focus()
	await _frames(2)
	for k: Key in [KEY_R, KEY_T]:
		n0 = _idx()
		await R._key(k)
		await _frames(2)
		if not _said(n0, bad):
			_fail("%s с кнопки окна кодов: сказано %s" % [OS.get_keycode_string(k), _since(n0)])
	# окно закрыли и удалили в том же кадре, что нажали T: запись текста выключена, вслух — ничего
	n0 = _idx()
	var gone: ShareDialog = Share.dlg
	A11y.read_screen()
	Share._close_dlg()
	gone.free()
	await _frames(3)
	if UI.cap_on or not UI.cap.is_empty() or _said(n0, bad):
		_fail("T и окно закрыли: запись включена %s, записей %d, сказано %s" % [UI.cap_on, UI.cap.size(), _since(n0)])
	Share.open({"mode": "paste"})
	await _frames(2)
	# пустой буфер
	Share.clip_mem = ""
	n0 = _idx()
	Share.dlg_action(Share.dlg, "clip")
	await _frames(2)
	if not _said(n0, "Буфер обмена пуст."):
		_fail("пустой буфер: сказано %s" % [_since(n0)])
	Share._close_dlg()
	# копирование: браузер ещё не ответил → отказал → «ещё раз» удалось
	for kind: String in ["code", "text"]:
		n0 = _idx()
		Share.open({"mode": "show", "text": "P.abc.123456", "title": "КОД ПРОГРЕССА", "note": "", "kind": kind, "ok": null})
		await _frames(3)
		if _said(n0, "Скопировано в буфер обмена.") or Share.dlg.status_text() != "Копирую…":
			_fail("копирование (%s), ответа ещё нет: сказано %s, на экране «%s»" % [kind, _since(n0), Share.dlg.status_text()])
		n0 = _idx()
		Share.clip_done(Share.dlg, false, false)
		await _frames(2)
		var st: String = Share.dlg.status_text()
		if not (st.contains("перепиши")) or not _said(n0, st) or _said(n0, "Скопировано в буфер обмена."):
			_fail("копирование (%s) не удалось: сказано %s, на экране «%s»" % [kind, _since(n0), st])
		if not A11y.summary(true).contains(Loc.t(st)):
			_fail("копирование (%s) не удалось: сводка «%s»" % [kind, A11y.summary(true)])
		n0 = _idx()
		Share.dlg_action(Share.dlg, "copy")
		await _frames(2)
		if not _said(n0, "Скопировано в буфер обмена.") or Share.dlg.status_text() != "Скопировано в буфер обмена ✔":
			_fail("копирование (%s) ещё раз: сказано %s, на экране «%s»" % [kind, _since(n0), Share.dlg.status_text()])
		Share._close_dlg()
	Share.clip_mem = clip0
	await _frames(1)


# ---------------- исход отправки ----------------

func _send() -> void:
	var tt0 := Feedback.track_test
	if not Share.can_send():
		_fail("в игре не задан адрес таблицы — отправку проверить нельзя")
		return
	for fin: String in ["fail", "ok"]:
		Share._send_body.clear()
		Share._sending.clear()
		SaveGame.start_assignment(Share.assign_parse({"jobs": "flat", "from": "Тест " + fin}))
		SaveGame.assign_record("flat", 1, 40)
		Share.open({"mode": "summary"})
		await _frames(3)
		Feedback.track_test = "wait"
		var b := Share.dlg.get_node("Btn_send") as Control
		b.grab_focus()
		await _frames(2)
		await R._key(KEY_ENTER)                     # клавиатурой: фокус остаётся на кнопке отправки
		await _frames(3)
		var uid: String = Feedback.captured[-1]["uid"]
		var n0 := _idx()
		Feedback.track_set_test(uid, fin)
		Share.send_tick(0.1)
		await _frames(6)
		var msg := "Итог отправлен в таблицу." if fin == "ok" else "Не отправилось — нет связи. Скопируй код результата."
		if _since(n0) != [Speech.clean(Loc.t(msg))]:
			_fail("исход отправки «%s»: сказано %s, ждали одну фразу «%s»" % [fin, _since(n0), Loc.t(msg)])
		if _focus() != "Btn_send":
			_fail("исход отправки «%s»: фокус на %s" % [fin, _focus()])
		Share._close_dlg()
		SaveGame.exit_assignment()
	Feedback.track_test = tt0
	Share._send_body.clear()
	Share._sending.clear()
	Nav.toast.timer = 0.0
	await _frames(1)


# ---------------- настройки ----------------

func _settings() -> void:
	Nav.go("hub")
	await _frames(2)
	var sd: Node = await R._open_game_tab()
	# «СБРОСИТЬ ПРОГРЕСС» → фокус на «НЕТ», он назван после вопроса; «НЕТ» и Esc → обратно
	for how: String in ["НЕТ", "Esc"]:
		var n0 := _idx()
		await R._press(sd.get_node("Reset"), true)
		await _frames(3)
		if _focus() != "ResetNo" or A11y.kb_cur == null or str(A11y.kb_cur.name) != "ResetNo" \
				or not _said(n0, "Сбросить весь прогресс? Это нельзя отменить. Да или нет."):
			_fail("сброс (%s): фокус на %s, сказано %s" % [how, _focus(), _since(n0)])
		if how == "НЕТ":
			await R._key(KEY_ENTER)
		else:
			await R._key(KEY_ESCAPE)
		await _frames(3)
		if sd.reset_ask or _focus() != "Reset" or Nav.settings == null:
			_fail("сброс, %s: вопрос %s, фокус на %s" % [how, sd.reset_ask, _focus()])
	# переключатели: подпись — один раз
	await R._press(sd.get_node("Tab_access"), true)
	await _frames(3)
	for k: String in ["calm", "contrast", "barty", "font", "text", "voices"]:
		for i in 2:
			var b := sd.get_node("Acc_" + k) as Control
			b.grab_focus()
			await _frames(2)
			var n0 := _idx()
			await R._key(KEY_ENTER)
			await _frames(3)
			var nm := str((sd.get_node("Acc_" + k) as Control).accessibility_name)
			if _count(n0, nm) != 1 or _focus() != "Acc_" + k:
				_fail("переключатель %s: «%s» сказано %d раз (%s), фокус на %s" % [k, nm, _count(n0, nm), _since(n0), _focus()])
	while int(Settings.a11y.get("text", 0)) != 0:
		Settings.set_a11y("text", (int(Settings.a11y.get("text", 0)) + 1) % Settings.TEXT_K.size())
	# F2: надпись и подпись пункта «Озвучка» — сразу
	var on0: bool = Settings.a11y.get("on", false)
	for i in 2:
		await R._key(KEY_F2)
		await _frames(2)
		var on: bool = Settings.a11y.get("on", false)
		var b := sd.get_node("Acc_on") as GameButton
		if b.active != on or not str(b.accessibility_name).contains(Loc.t("включена") if on else Loc.t("выключена")):
			_fail("F2 на вкладке «Доступность»: озвучка %s, на кнопке active=%s, «%s»" % [on, b.active, b.accessibility_name])
	Settings.a11y["on"] = on0
	# F2 в окне «Ссылка-задание» пересобирает настройки под ним: после Esc фокус — на той же кнопке, а не на вкладке
	await R._press(sd.get_node("Tab_game"), true)
	await _frames(3)
	UI.kb_active = true
	for f2: int in [0, 1, 2]:
		(sd.get_node("Share_build") as Control).grab_focus()
		await _frames(1)
		await R._key(KEY_ENTER)
		await _frames(3)
		for i in f2:
			await R._key(KEY_F2)
			await _frames(2)
		var at := _focus()
		await R._key(KEY_ESCAPE)
		await _frames(3)
		if at != "Field" or Share.dlg != null or _focus() != "Share_build":
			_fail("F2 ×%d в окне «Ссылка-задание» (фокус там %s): после Esc фокус на %s" % [f2, at, _focus()])
	Settings.a11y["on"] = on0
	Nav.close_settings()
	await _frames(2)


# ---------------- ремонт и Гильдия ----------------

func _to_repair(key: String) -> Node:
	var scr: Node = await R._open_job(key)
	await _frames(1)
	for pid: String in scr.job["parts"]:
		scr.inspect_part(pid)
	scr.choose_diagnosis(R._correct_diag(scr))
	await _frames(2)
	return Nav.current


func _skips() -> void:
	var scr := await _to_repair("brake:0")
	var found := false
	for i in 8:
		if scr.phase != "repair":
			break
		var note := str(scr.cur_step().get("note", ""))
		var n0 := _idx()
		scr.step_skip()
		await _frames(2)
		if _said(n0, "Шаг выполнен. ") or not _said(n0, "Шаг пропущен — правильно") or (note != "" and _count(n0, Loc.t(note)) != 1):
			_fail("ремонт, пропуск шага %d: %s" % [i, _since(n0)])
		found = found or note != ""
	if not found:
		_fail("ремонт: шагов со сноской не попалось — проверять нечего")
	# «Я НЕ СОГЛАСЕН» под фокусом клавиатуры — остаётся и через 25 с; ушли с неё — исчезает
	scr = await _to_repair("brake:0")
	scr.miss(HINT, 1.0)
	await _frames(2)
	var b := scr.get_node("Dispute") as Control
	UI.kb_active = true
	b.grab_focus()
	await _frames(1)
	scr.t += 40.0
	await _frames(2)
	if not b.visible or _focus() != "Dispute":
		_fail("«Я НЕ СОГЛАСЕН» под фокусом через 40 с: видна %s, фокус на %s" % [b.visible, _focus()])
	(scr.get_node("Back") as Control).grab_focus()
	await _frames(2)
	if b.visible:
		_fail("«Я НЕ СОГЛАСЕН»: фокус ушёл, а кнопка осталась")
	await _dispute_cancel("ремонт", scr)
	# Гильдия
	for j: Dictionary in Content.jobs:
		SaveGame.mark_job(j["id"], 2)
	var tj: Node = await R._open_tech("truing")
	await _frames(2)
	found = false
	for i in 4:
		var n0 := _idx()
		tj.step_skip()
		await _frames(2)
		if _said(n0, "Шаг выполнен. ") or not _said(n0, "Шаг пропущен — правильно"):
			_fail("Гильдия, пропуск шага %d: %s" % [i, _since(n0)])
		found = true
	if not found:
		_fail("Гильдия: пропуск шага не проверен")
	await _dispute_cancel("Гильдия", tj)
	Nav.toast.timer = 0.0


## «Я НЕ СОГЛАСЕН» → окно замечания → Esc: кнопка на месте и с фокусом — и сразу, и если под фокусом прошло больше 25 с;
## мышью она потом исчезает сама.
func _dispute_cancel(where: String, scr: Node) -> void:
	for wait: float in [1.0, 40.0]:
		scr.miss(HINT, 1.0)
		await _frames(2)
		var b := scr.get_node("Dispute") as Control
		UI.kb_active = true
		b.grab_focus()
		await _frames(1)
		scr.t += wait
		await _frames(2)
		await R._key(KEY_ENTER)
		await _frames(2)
		var opened := Nav.feedback != null
		await R._key(KEY_ESCAPE)
		await _frames(3)
		if not opened or Nav.feedback != null or not b.visible or _focus() != "Dispute":
			_fail("%s, «Я НЕ СОГЛАСЕН» через %.0f с → отмена: окно было %s, кнопка видна %s, фокус на %s" % [where, wait, opened,
				b.visible, _focus()])
		UI.kb_active = false
		scr.t += 24.0
		await _frames(2)
		var still := b.visible
		scr.t += 2.0
		await _frames(2)
		if not still or b.visible:
			_fail("%s, после отмены кнопка: через 24 с видна %s, через 26 с видна %s" % [where, still, b.visible])


# ---------------- T — весь экран ----------------

func _press_t() -> String:
	var n0 := _idx()
	await R._key(KEY_T)
	await _frames(2)
	var got := _since(n0)
	if got.size() != 1 or UI.cap_on or not UI.cap.is_empty():
		_fail("T: фраз %d, запись выключена %s, осталось записей %d" % [got.size(), not UI.cap_on, UI.cap.size()])
	return " ".join(got)


func _want_all(tag: String, text: String, parts: Array) -> void:
	for p: String in parts:
		if p == "" or not text.contains(Speech.clean(Loc.t(p)).trim_suffix(".")):
			_fail("T, %s: нет «%s» в «%s»" % [tag, Loc.t(p), text])


func _screen_text() -> void:
	for lang: String in ["ru", "en"]:
		Loc.set_lang(lang)
		Nav.go("hub")
		await _frames(3)
		var hub := await _press_t()
		_want_all("мастерская (%s)" % lang, hub, ["Кто сегодня в очереди на ремонт:"])
		if hub.contains(Loc.t("КОЛЁСА И КОСТИ")):
			_fail("T, мастерская (%s): название игры из шапки — в тексте: «%s»" % [lang, hub])
		var scr: Node = await R._open_job("brake:0")
		await _frames(3)                                         # реплика Барти только начала печататься — нужна вся
		_want_all("вход в задание (%s)" % lang, await _press_t(), [scr.ghost_line, scr.job["symptom"]])
		scr = await R._open_job("flat:0")
		await _frames(2)
		scr.inspect_part(scr.job["parts"][0])
		scr.inspect_part(scr.job["parts"][1])
		var wrong := 0
		while wrong == int(R._correct_diag(scr)):
			wrong += 1
		scr.choose_diagnosis(wrong)
		await _frames(1)
		var msg: String = Nav.toast.text                         # пояснение к ошибке — на экране, в шапке
		var text := await _press_t()
		_want_all("неверный диагноз (%s)" % lang, text, [msg, scr.job["title"], scr.job["symptom"], scr.job["client"],
			"Улики собраны — выбери диагноз:"])
		if msg == "":
			_fail("T, диагноз (%s): сообщения об ошибке нет" % lang)
		scr.choose_diagnosis(R._correct_diag(scr))
		await _frames(2)
		scr = Nav.current
		scr.select_tool(scr.cur_step()["tool"])
		await _frames(1)
		text = await _press_t()
		_want_all("ремонт (%s)" % lang, text, [scr.cur_step()["instr"], Content.tools[scr.cur_step()["tool"]]["hint"]])
		# мини-игра: только её окно
		scr = await _to_repair("lift:0")
		while not (scr.cur_step().get("mini") is Dictionary):
			scr.complete_base_step(scr.cur_step())
			await _frames(1)
		scr.select_tool(scr.cur_step()["tool"])
		scr.part_clicked(scr.cur_step()["part"])
		await _frames(3)
		if scr.mini == null:
			_fail("T: мини-игра «прибор» не открылась")
		else:
			var cfg: Dictionary = scr.cur_step()["mini"]
			text = await _press_t()
			_want_all("прибор (%s)" % lang, text, [cfg["reading"], cfg["sub"], cfg["options"][0][0]])
			if text.contains(Speech.clean(Loc.t(scr.job["symptom"]))):
				_fail("T, прибор (%s): читается и экран под окном: «%s»" % [lang, text])
			scr.close_mini()
		# вопрос по рисунку: рисунок — словами, сразу после вопроса; итог ремонта: звёзды — словами
		Nav.go("seating")
		await _frames(2)
		scr = Nav.current
		scr.set_tab("quiz")
		await _frames(2)
		while not scr.quiz_done and not scr.quiz[scr.quiz_i].get("desc"):
			scr.quiz_next()
			await _frames(2)
		if scr.quiz_done:
			_fail("T: в зачёте нет ни одного вопроса с рисунком — проверять нечего")
			continue
		var qi: int = scr.quiz_i
		text = await _press_t()
		var qq := Speech.clean(Loc.t(scr.quiz[qi]["q"])).trim_suffix(".")
		var pic := Speech.clean(Loc.t(scr.quiz[qi]["desc"])).trim_suffix(".")
		if not text.contains(pic) or text.find(pic) < text.find(qq) or text.find(pic) - text.find(qq) > qq.length() + 4:
			_fail("T, вопрос по рисунку (%s): нет описания рисунка следом за вопросом: «%s»" % [lang, text])
		Nav.go("result", {"job": Content.jobs[0], "stars": 2, "gag": "", "mistakes": 1})
		await _frames(3)
		text = await _press_t()                 # фраза уже составлена на нужном языке — без _want_all (он переводит)
		var stars := "%s: %s" % [Loc.t("Звёзд"), A11y._of(2, 3)]
		if not text.contains(stars):
			_fail("T, итог ремонта (%s): нет «%s» в «%s»" % [lang, stars, text])
	Loc.set_lang("ru")
	# вступление: реплика ещё печатается — читается целиком
	Nav.go("intro")
	await _frames(2)
	_want_all("вступление", await _press_t(), [Nav.current.slides()[0][1] if Nav.current.slides()[0] is Array else ""])


# ---------------- мини-игры и рисунок ----------------

func _minis() -> void:
	var want := {"ЖЁЛТЫЙ": UI.AMBER, "КРАСНЫЙ": UI.BAD}
	var seen := {}
	for j: Dictionary in Content.all_jobs():
		var steps: Array = (j.get("steps", []) as Array).duplicate()
		for v: Dictionary in j.get("variants", []):
			steps.append_array(v.get("steps", []))
		for st: Dictionary in steps:
			if not st.get("mini") is Dictionary or st["mini"].get("kind") != "meter":
				continue
			var reading: String = st["mini"]["reading"]
			var head := reading.get_slice(" ", 0)
			var col: Color = want.get(head, UI.WHITE if reading.contains("мигают белым") else UI.GOOD)
			seen[head if want.has(head) else "прочее"] = int(seen.get(head if want.has(head) else "прочее", 0)) + 1
			var m := MiniGame.make(st)
			add_child(m)
			UI.cap = []
			UI.cap_on = true
			m.queue_redraw()
			await _frames(2)
			UI.cap_on = false
			var got: Array = UI.cap.filter(func(d: Array) -> bool: return d[1] == Loc.t(reading))
			UI.cap = []
			# длинное показание рисуется двумя строками — тогда в записи весь текст без цвета
			if got.is_empty() or (got[0][3] != col and got[0][3] != Color()) or MiniGame.reading_color(reading) != col:
				_fail("прибор «%s»: нарисовано %s, ждали цвет %s" % [reading, got, col])
			m.queue_free()
			await _frames(1)
	if seen.get("ЖЁЛТЫЙ", 0) < 3 or seen.get("КРАСНЫЙ", 0) < 1:
		_fail("приборов с цветом в данных меньше, чем было: %s" % seen)
	# насос: «СТРАВИТЬ» при нуле — недоступна и в подписи
	var scr := await _to_repair("flat:0")
	while not (scr.cur_step().get("mini") is Dictionary and scr.cur_step()["mini"]["kind"] == "pump"):
		scr.complete_base_step(scr.cur_step())
		await _frames(1)
	scr.select_tool(scr.cur_step()["tool"])
	scr.part_clicked(scr.cur_step()["part"])
	await _frames(3)
	var rel := scr.mini.get_node_or_null("Release") as GameButton if scr.mini != null else null
	if rel == null:
		_fail("насос не открылся")
		return
	var off := Loc.t("недоступно")
	var at0 := str(rel.accessibility_name)
	scr.mini.pump()
	await _frames(2)
	var at1 := str(rel.accessibility_name)
	if not at0.contains(off) or at1.contains(off):
		_fail("«СТРАВИТЬ»: при нуле «%s», после качка «%s»" % [at0, at1])
	scr.close_mini()


func _pelvis() -> void:
	var tilt := func(obl: float) -> float:
		var s := SeatFigure.pelvis_sides(400.0, 500.0, 1.0, obl)
		return s[0].y - s[1].y
	# 1 — перекос, как было (14); 0,12 — «норма» урока и зачёта; 0 — совсем ровно; между ними — плавно
	if absf(tilt.call(1.0) - 14.0) > 0.01 or tilt.call(0.12) > 2.0 or absf(tilt.call(0.0)) > 0.01 or tilt.call(0.5) < tilt.call(0.12):
		_fail("таз спереди: разница сторон при перекосе 1 / 0,5 / 0,12 / 0 — %.1f / %.1f / %.1f / %.1f"
			% [tilt.call(1.0), tilt.call(0.5), tilt.call(0.12), tilt.call(0.0)])
