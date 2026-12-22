extends Node
## Аудит 22.12 (tools/audit_1222/AUDIT.md, reports/saves.md): прогресс игрока и итог задания учителя. Зовёт самопроверка
## (tests/selftest_runner.gd, и отдельно «-- --test --only review-1222»). run(R) → строка для итога; ошибки — R.err().
##   S1 — «Вернуть прежний прогресс» — вопрос с числами, потом обмен с копией: ничего не теряется, отказ любой записи
##        ничего не меняет; раскладка вопроса — RU/EN × 100/125/150 % × оба шрифта × компьютер/телефон;
##        двойное нажатие не проходит сквозь вопрос (сброс, возврат, загрузка кода) — UI.guard_ms;
##   S4 — загрузка кода не затирает копию своего прогресса прогрессом, который сам пришёл из кода;
##   S5 — прогресс из кода не записался — в памяти и в копии всё как было, «загружен» не говорится;
##   S2 — «отправлено» относится к нынешнему итогу: новый пункт снимает sent, запоздавший ответ его не ставит, вторая
##        вкладка (объединение сохранений) не возвращает.
## Копия — в памяти (SaveGame.persist = false); путь через файлы — во временной папке системы и только с отказом
## save() (удачная запись пошла бы в настоящий user://save.json). В таблицу ничего не уходит (Feedback.track_test).

const SENT_MSG := "Итог отправлен в таблицу."
const B_SEND := "ОТПРАВИТЬ В ТАБЛИЦУ"
const B_SENT := "УЖЕ ОТПРАВЛЕНО"
const O: Array = ["flat", "spokes"]            # свой прогресс
const A: Array = ["brake"]                     # код А
const B: Array = ["caster", "lift"]            # код Б

var R: Node


## Ошибки скриптов во время проверки: функция с ошибкой обрывается молча, и самопроверка печатала бы «OK».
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
	var persist0: bool = SaveGame.persist
	var asked0: bool = Share.resume_asked
	SaveGame.persist = false
	Share.resume_asked = true
	Loc.set_lang("ru")
	var done: PackedStringArray = []
	_swap()
	_swap_fail()
	done.append("возврат прогресса — обмен, при отказе записи всё как было (S1)")
	await _ask()
	done.append("перед возвратом — вопрос с числами: НЕТ, Esc, ДА, отказ, битая копия, чтец (S1)")
	done.append(_ask_layout())
	done.append(await _guard())
	_chains()
	_chains_more()
	done.append("копия своего прогресса не затирается кодом — 6 цепочек, свой прогресс, равный коду, битая копия, пустой прогресс (S4)")
	await _load_fail()
	_load_fail_files()
	done.append("прогресс из кода не записался — всё как было, в памяти и файлами (S5)")
	await _sent()
	_sent_tabs()
	_sent_broken()
	done.append("«отправлено» — только нынешний итог: новый пункт, ответ с опозданием, вторая вкладка, испорченное хранимое (S2)")
	OS.remove_logger(log_)
	if not log_.got.is_empty():
		_fail("ошибок скрипта %d, первая: %s" % [log_.got.size(), log_.got[0]])
	SaveGame.persist = persist0
	Share.resume_asked = asked0
	if Loc.code != lang0:
		Loc.set_lang(lang0)
	SaveGame.reset()
	Nav.go("hub")
	await _frames(2)
	return "аудит 22.12: " + ", ".join(done)


func _fail(msg: String) -> void:
	R.err("аудит 22.12: " + msg)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


# ---------------- прогресс ----------------

func _set_own(ids: Array) -> void:
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for j: String in ids:
		SaveGame.mark_job(j, 2)


## Код прогресса с заданиями ids — разобранный, как его получает apply_progress.
func _code(ids: Array) -> Dictionary:
	return Share.progress_unpack({"v": 1, "d": ids, "g": ids.map(func(j: String) -> Array: return [j, 3]), "e": false,
		"s": [], "q": false, "t": true})


func _ids(d: Variant) -> Array:
	var out: Array = (d as Dictionary)["done"].duplicate() if d is Dictionary else ["<нет копии>"]
	out.sort()
	return out


func _want(tag: String, cur: Array, bak: Array) -> void:
	var c := cur.duplicate()
	c.sort()
	var b := bak.duplicate()
	b.sort()
	if _ids(SaveGame.to_dict()) != c or _ids(SaveGame._bak_mem) != b:
		_fail("%s: сейчас %s, копия %s — ждали %s и %s" % [tag, _ids(SaveGame.to_dict()), _ids(SaveGame._bak_mem), c, b])


func _load(ids: Array) -> void:
	if not SaveGame.apply_progress(_code(ids)) or SaveGame.load_fail != SaveGame.LOAD_OK:
		_fail("код %s не загрузился (причина %d)" % [ids, SaveGame.load_fail])


func _back() -> void:
	var r := SaveGame.restore_backup()
	if r != SaveGame.RESTORE_OK:
		_fail("возврат прогресса — итог %d" % r)


# ---- S1 ----
## Сценарий аудита: новое устройство (пусто) → код с 3 ремонтами → ещё 2 своих → возврат → возврат: все 5 на месте.
func _swap() -> void:
	SaveGame.reset()
	SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat", "caster"], "from": "Тест"}))
	SaveGame.assign_record("flat", 1, 30)
	SaveGame.exit_assignment()
	var asg := SaveGame.assign.duplicate(true)
	var code: Array = ["flat", "brake", "caster"]
	_load(code)
	SaveGame.mark_job("spokes", 2)
	SaveGame.mark_job("lift", 1)
	var full := SaveGame.to_dict().duplicate(true)
	Nav.hub_page = 1
	_back()
	_want("S1 первый возврат", [], code + ["spokes", "lift"])
	if not SaveGame.has_backup() or Nav.hub_page != 0:
		_fail("S1: после возврата копии нет (кнопка пропала) или страница мастерской %d" % Nav.hub_page)
	elif SaveGame._bak_mem.has("assign") or SaveGame._bak_mem.has("assign_old"):
		_fail("S1: в копию попало задание по ссылке")
	_back()
	_want("S1 второй возврат", code + ["spokes", "lift"], [])
	if SaveGame.to_dict() != full:
		_fail("S1: после двух возвратов прогресс не тот: %s, был %s" % [SaveGame.to_dict(), full])
	if SaveGame.assign != asg:
		_fail("S1: возврат тронул задание по ссылке: %s, было %s" % [SaveGame.assign, asg])


func _swap_fail() -> void:
	_set_own(O)
	SaveGame.backup_progress()
	SaveGame.mark_job("brake", 3)
	SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat"], "from": "Тест"}))
	Nav.hub_page = 1
	var mem := SaveGame.to_dict().duplicate(true)
	var bak: Dictionary = SaveGame._bak_mem.duplicate(true)
	for what: String in ["копии", "прогресса"]:
		SaveGame.fail_backup_test = what == "копии"
		SaveGame.fail_save_test = what == "прогресса"
		var r := SaveGame.restore_backup()
		SaveGame.fail_backup_test = false
		SaveGame.fail_save_test = false
		if r != SaveGame.RESTORE_SAVE_FAIL or SaveGame.to_dict() != mem or SaveGame._bak_mem != bak or Nav.hub_page != 1 \
				or SaveGame._replace:
			_fail("S1: отказ записи %s — итог %d, прогресс %s (был %s), копия %s (была %s), страница %d" % [what, r,
				SaveGame.to_dict(), mem, SaveGame._bak_mem, bak, Nav.hub_page])


# ---- вопрос перед возвратом ----
const ASK_Q := "Вернуть прежний прогресс? Текущий прогресс будет заменён."
const ASK_SUB := "В копии: починено %d из %d, примерки %d/%d. Сейчас: %d из %d, примерки %d/%d. Текущий сохранится — его можно вернуть той же кнопкой."
const BACK_MSG := "Прежний прогресс возвращён."
var said: Array[String] = []


func _on_spoke(text: String) -> void:
	said.append(text)


## Настройки → «Игра» → кнопка возврата (null — нет).
func _restore_btn() -> Control:
	var sd: Node = Nav.settings if Nav.settings != null else await R._open_game_tab()
	return sd.get_node_or_null("Share_restore") as Control if sd != null else null


func _ask() -> void:
	# сценарий аудита: в копии пусто, сейчас 5 ремонтов; в копию подложены и чужие номера — не в счёт
	SaveGame.reset()
	_load(["flat", "brake", "caster"])
	SaveGame.mark_job("spokes", 2)
	SaveGame.mark_job("lift", 1)
	SaveGame.mark_seat(Share.seat_ids()[0])
	SaveGame.done[Content.tech_jobs[0]["id"]] = true          # Гильдия — не «починено»
	SaveGame._bak_mem["done"] = ["no_such_job", 7, Content.tech_jobs[0]["id"]]
	SaveGame._bak_mem["seat_done"] = ["no_such_seat"]
	var mem := SaveGame.to_dict().duplicate(true)
	var bak: Dictionary = SaveGame._bak_mem.duplicate(true)
	var nj := Content.jobs.size()
	var ns: int = Share.seat_ids().size()
	var sub := ASK_SUB % [0, nj, 0, ns, 5, nj, 1, ns]
	Nav.go("hub")
	await _frames(2)
	Speech.spoke.connect(_on_spoke)
	for how: String in ["НЕТ", "Esc", "НЕТ с клавиатуры"]:
		var b := await _restore_btn()
		if b == null:
			_fail("вопрос: нет кнопки «Вернуть прежний прогресс»")
			break
		var h0 := said.size()
		await R._press(b, how != "НЕТ")
		await _frames(2)
		if Share.dlg == null or Share.dlg.mode() != "confirm" or Share.dlg.ui["q"] != ASK_Q or Share.dlg.ui["sub"] != sub:
			_fail("вопрос (%s): окно %s, ждали «%s» / «%s»" % [how, Share.dlg.ui if Share.dlg != null else null, ASK_Q, sub])
			break
		if SaveGame.to_dict() != mem or SaveGame._bak_mem != bak:
			_fail("вопрос (%s): прогресс или копия изменились до ответа" % how)
		var sm: String = A11y.summary(true)
		var heard := " ".join(said.slice(h0))
		if not sm.contains(ASK_Q) or not sm.contains(sub):
			_fail("вопрос: чтец не получает текст целиком: «%s»" % sm)
		if how != "НЕТ" and not (heard.contains(Speech.clean(ASK_Q)) and heard.contains(Speech.clean(sub))):
			_fail("вопрос (%s): озвучка не прочла обе строки: «%s»" % [how, heard])
		if how == "Esc":
			await R._key(KEY_ESCAPE)
		else:
			await R._press(Share.dlg.get_node("Btn_no"), how != "НЕТ")
		await _frames(3)
		var fo := get_viewport().gui_get_focus_owner()
		if SaveGame.to_dict() != mem or SaveGame._bak_mem != bak or Share.dlg != null or Nav.settings == null \
				or SettingsDialog.tab != "game":
			_fail("вопрос, %s: прогресс %s, копия %s, окно %s, настройки %s" % [how, SaveGame.to_dict(), SaveGame._bak_mem,
				Share.dlg, Nav.settings])
		if fo == null or fo.name != "Share_restore":
			_fail("вопрос, %s: фокус на %s, ждали кнопку возврата" % [how, fo.name if fo != null else "null"])
	Speech.spoke.disconnect(_on_spoke)
	# «ДА»: отказ записи (копии, прогресса) → всё как было; потом удача → обмен
	for what: String in ["копии", "прогресса", ""]:
		var b := await _restore_btn()
		if b == null:
			_fail("вопрос: нет кнопки перед «ДА»")
			return
		await R._press(b, false)
		await _frames(1)
		if Share.dlg == null:
			_fail("вопрос: окно перед «ДА» не открылось")
			return
		SaveGame.fail_backup_test = what == "копии"
		SaveGame.fail_save_test = what == "прогресса"
		await R._press(Share.dlg.get_node("Btn_yes"), false)
		SaveGame.fail_backup_test = false
		SaveGame.fail_save_test = false
		await _frames(3)
		if what != "":
			if Nav.toast.text != SettingsDialog.RESTORE_SAVE_FAIL_MSG or Nav.settings == null or SaveGame.to_dict() != mem \
					or SaveGame._bak_mem != bak:
				_fail("«ДА», отказ записи %s: сообщение «%s», настройки %s, прогресс %s" % [what, Nav.toast.text, Nav.settings,
					SaveGame.to_dict()])
		elif Nav.toast.text != BACK_MSG or Nav.settings != null or Share.dlg != null or Nav.current_name != "hub" \
				or _ids(SaveGame._bak_mem) != _ids(mem) or SaveGame.done.has("flat"):
			_fail("«ДА»: сообщение «%s», настройки %s, экран %s, прогресс %s, копия %s" % [Nav.toast.text, Nav.settings,
				Nav.current_name, SaveGame.done.keys(), _ids(SaveGame._bak_mem)])
	# с титула — остаться на титуле
	Nav.go("title")
	await _frames(2)
	Share.ask_restore()
	await _frames(1)
	Share.dlg_action(Share.dlg, "yes")
	await _frames(1)
	if Nav.current_name != "title" or not SaveGame.done.has("flat") or Nav.toast.text != BACK_MSG:
		_fail("«ДА» на титуле: экран %s, прогресс %s" % [Nav.current_name, SaveGame.done.keys()])
	Nav.go("hub")
	await _frames(2)
	# повреждённая копия — без вопроса
	SaveGame._bak_mem = "{\"done\": [\"cast"
	mem = SaveGame.to_dict().duplicate(true)
	var bad := await _restore_btn()
	if bad == null:
		_fail("битая копия: нет кнопки")
	else:
		await R._press(bad, false)
		await _frames(1)
		if Share.dlg != null or Nav.toast.text != SettingsDialog.BAK_BAD_MSG \
				or SaveGame.to_dict() != mem or Nav.settings == null:
			_fail("битая копия: окно %s, сообщение «%s»" % [Share.dlg, Nav.toast.text])
		Nav.settings._share_action("share_restore")           # звук — сразу: через кадр уже «hover» кнопки под мышью
		if str(Audio.last_sfx[0]) != "ghost":
			_fail("битая копия: звук %s" % Audio.last_sfx[0])
	Share._close_dlg()
	Nav.close_settings()
	await _frames(1)
	# тексты: утверждённая строка отказа, английский
	if SaveGame.LOAD_SAVE_FAIL_MSG != "Прогресс не загружен: не удалось сохранить — ничего не изменилось.":
		_fail("S5: текст «%s» — не утверждённый" % SaveGame.LOAD_SAVE_FAIL_MSG)
	for s: String in [ASK_Q, sub, SaveGame.LOAD_SAVE_FAIL_MSG]:
		var en := Loc.to_en(s)
		if en == s or Loc.has_cyrillic(en):
			_fail("нет английского: «%s» → «%s»" % [s, en])
	var en_sub := Loc.to_en(sub)
	if not en_sub.contains("0 of %d repaired, fittings 0/%d. Now: 5 of %d, fittings 1/%d" % [nj, ns, nj, ns]):
		_fail("вопрос по-английски: числа не на месте: «%s»" % en_sub)


## Текст вопроса — выше кнопок, без «…»: те же ширина, кегли и отступы, что в ShareDialog._draw ("confirm"). Числа —
## самые длинные. 150 % — и как в игре (в окнах потолок 125 %, Nav._update_text_cap), и без потолка.
func _ask_layout() -> String:
	var src := FileAccess.get_file_as_string("res://ui/share_dialog.gd")
	for need: String in ["Vector2(x, p.position.y + 70), w, 20, UI.WHITE, false, 2, -1, 3)", "Vector2(x, y + 12), w, 15, UI.GREY, false, 2, -1, 4)"]:
		if not src.contains(need):
			_fail("раскладка вопроса: в ShareDialog._draw другие размеры — нет «%s»" % need)
	var keep := [Settings.a11y.get("text", 0), Settings.a11y.get("font", false), Settings.text_cap, UI._phone]
	var nj := Content.jobs.size()
	var ns: int = Share.seat_ids().size()
	var sub := ASK_SUB % [nj, nj, ns, ns, nj, nj, ns, ns]
	var d := ShareDialog.make({"mode": "confirm", "q": ASK_Q, "sub": sub, "err": ""})
	var worst := {1.25: [INF, ""], 0.0: [INF, ""]}
	var n := 0
	for cap: float in [1.25, 0.0]:
		for ph: int in [0, 1]:
			for easy: bool in [false, true]:
				for t: int in [0, 2, 3]:
					Settings.text_cap = cap
					UI._phone = ph
					Settings.a11y["text"] = t
					Settings.a11y["font"] = easy
					UI.clear_font_cache()
					for en: bool in [false, true]:
						var p := d.panel()
						var w := p.size.x - 56
						var ql := UI.wrap_lines(Loc.to_en(ASK_Q) if en else ASK_Q, w, 20).size()
						var sl := UI.wrap_lines(Loc.to_en(sub) if en else sub, w, 15).size()
						var bottom := p.position.y + 70 + ql * (UI.line_height(20) + 2) + 12 + sl * (UI.line_height(15) + 2) - 2
						var top: float = (d.btn_specs()[0][1] as Rect2).position.y
						var tag := "%s, %d %%%s, %s шрифт, %s: строк %d + %d, запас %d px" % ["EN" if en else "RU", [100, 112, 125, 150][t],
							" без потолка" if cap == 0.0 and t == 3 else "", "лёгкий" if easy else "обычный", "телефон" if ph else "компьютер",
							ql, sl, int(top - bottom)]
						n += 1
						if ql > 3 or sl > 4 or bottom >= top:
							_fail("раскладка вопроса не помещается: " + tag)
						if top - bottom < worst[cap][0]:
							worst[cap] = [top - bottom, tag]
	d.free()
	Settings.a11y["text"] = keep[0]
	Settings.a11y["font"] = keep[1]
	Settings.text_cap = keep[2]
	UI._phone = keep[3]
	UI.clear_font_cache()
	return "вопрос помещается над кнопками (%d сочетаний; худшее в игре — %s; худшее без потолка 125 %% — %s)" % [n, worst[1.25][1], worst[0.0][1]]


# ---- двойное нажатие сквозь вопрос ----
const GUARD_LONG := 60000                       # двойные нажатия: защита заведомо не истекла и на медленной машине


## Настройки (вкладка «Игра») или окно вставки с кодом А; сейчас 4 ремонта, в копии 3. → кнопка what.
func _guard_open(what: String) -> Control:
	Share._close_dlg()
	if Nav.settings != null:
		Nav.close_settings()
	_set_own(["flat", "brake", "spokes"])
	SaveGame.backup_progress()
	SaveGame.mark_job("caster", 2)
	Nav.go("hub")
	await _frames(2)
	if (await R._open_game_tab()) == null:
		return null
	if what == "Btn_apply":
		Share.open({"mode": "paste", "text": Share.encode("P", {"v": 1, "d": A, "g": [], "e": false, "s": [], "q": false, "t": true})})
	await _frames(1)
	var b := (Share.dlg if what == "Btn_apply" else Nav.settings).get_node_or_null(what) as Control
	if b == null:
		_fail("двойное нажатие: нет кнопки %s" % what)
	return b


func _asking() -> bool:
	return (Share.dlg != null and Share.dlg.mode() == "confirm") or (Nav.settings != null and Nav.settings.reset_ask)


func _guard() -> String:
	var phone0: int = UI._phone
	var touch0: int = UI._touch
	var n := 0
	if UI.GUARD_MS != 700 or not FileAccess.get_file_as_string("res://ui/ui.gd").contains("static var guard_ms: int = GUARD_MS"):
		_fail("защита вопроса: настоящая длительность не 700 мс")
	# [кнопка, раскладка, точки (доли кнопки)]; последняя раскладка — телефон с касаниями (Nav.touch_snap, запас 16;
	# в окне кодов его нет) — ещё точка чуть ниже кнопки
	var all: Array = []
	for fx: float in [0.15, 0.5, 0.85]:
		for fy: float in [0.08, 0.5, 0.92]:
			all.append(Vector2(fx, fy))
	UI.guard_ms = GUARD_LONG
	for mode: String in ["компьютер", "телефон", "телефон, касания"]:
		UI._touch = 1 if mode == "телефон, касания" else 0
		UI.set_phone(mode != "компьютер")
		for what: String in ["Reset", "Share_restore", "Btn_apply"]:
			for pt: Vector2 in all + ([Vector2(0.85, 1.04)] if UI._touch == 1 and what != "Btn_apply" else []):
				for gap: int in [0, 1, 6, 18]:
					var b := await _guard_open(what)
					if b == null:
						return "двойное нажатие — не проверено"
					var mem := SaveGame.to_dict().duplicate(true)
					var bak: Dictionary = SaveGame._bak_mem.duplicate(true)
					var pos := b.global_position + b.size * pt
					await R._click(pos)
					if not _asking() or (what == "Reset") != Nav.settings.reset_ask:
						_fail("двойное нажатие (%s, %s, %s): первое не открыло вопрос" % [what, mode, pt])
					await _frames(gap)
					await R._click(pos)
					await _frames(2)
					n += 1
					if SaveGame.to_dict() != mem or SaveGame._bak_mem != bak or Nav.current_name != "hub":
						_fail("двойное нажатие прошло сквозь вопрос: %s, %s, точка %s, кадров %d — прогресс %s" % [what, mode, pt,
							gap, SaveGame.done.keys()])
	UI._touch = 0
	UI.set_phone(false)
	# клавиатура: Enter + Enter; НЕТ и Esc — сразу; потом «ДА» после настоящих 700 мс
	var at := ""
	for what: String in ["Reset", "Share_restore", "Btn_apply"]:
		UI.guard_ms = GUARD_LONG
		var b := await _guard_open(what)
		if b == null:
			return "двойное нажатие — не проверено"
		var mem := SaveGame.to_dict().duplicate(true)
		await R._press(b, true)
		await R._key(KEY_ENTER)
		await _frames(2)
		if SaveGame.to_dict() != mem:
			_fail("Enter + Enter по %s прошли сквозь вопрос" % what)
		if what == "Reset":
			b = await _guard_open(what)
			await R._press(b, true)
			await _frames(2)
			var fo := get_viewport().gui_get_focus_owner()
			at = "фокус после вопроса о сбросе — %s, пункт клавиатуры — %s" % [fo.name if fo != null else "нет",
				A11y.kb_cur.name if is_instance_valid(A11y.kb_cur) else "нет"]
		for how: String in ["НЕТ", "Esc"]:
			b = await _guard_open(what)
			await R._press(b, false)
			if how == "Esc":
				await R._key(KEY_ESCAPE)
			else:
				await R._press(Nav.settings.get_node("ResetNo") if what == "Reset" else Share.dlg.get_node("Btn_no"), false)
			await _frames(1)
			if _asking() or SaveGame.to_dict() != mem:
				_fail("%s сразу после появления вопроса (%s) не сработало" % [how, what])
		# настоящая длительность: сразу — молчит, вопрос на месте; по истечении — срабатывает
		UI.guard_ms = UI.GUARD_MS
		b = await _guard_open(what)
		await R._press(b, false)
		var t0 := Time.get_ticks_msec()
		var yes := (Nav.settings.get_node("ResetYes") if what == "Reset" else Share.dlg.get_node("Btn_yes")) as Control
		await R._press(yes, false)
		if Time.get_ticks_msec() - t0 < UI.GUARD_MS - 100 and (SaveGame.to_dict() != mem or not _asking()):
			_fail("«ДА» (%s) сработало сразу после появления вопроса" % what)
		while Time.get_ticks_msec() - t0 < UI.GUARD_MS + 50:
			await _frames(1)
		if _asking():
			await R._press(yes, false)
			await _frames(2)
		var want: Array = {"Reset": [], "Share_restore": ["brake", "flat", "spokes"], "Btn_apply": A}[what]
		if _ids(SaveGame.to_dict()) != want or _asking():
			_fail("«ДА» (%s) после %d мс не сработало: %s, ждали %s" % [what, UI.GUARD_MS, SaveGame.done.keys(), want])
	UI.guard_ms = 0
	Share._close_dlg()
	if Nav.settings != null:
		Nav.close_settings()
	UI._phone = phone0
	UI._touch = touch0
	UI.kb_active = false
	Nav.toast.timer = 0.0
	return "двойное нажатие не проходит сквозь вопрос (%d случаев; %s)" % [n, at]


# ---- S4 ----
## Пустой прогресс и «то же самое»: годная копия остаётся, копии нет — появляется.
func _chains_more() -> void:
	for next: Array in [B, A]:
		_set_own(O)
		_load(A)
		SaveGame.reset_progress()
		SaveGame.tutorial_skipped = true
		SaveGame.ending_seen = true
		_load(next)
		_want("S4 О → А → сброс → %s" % [next], next, O)
	SaveGame.reset()
	_load(A)
	_want("S4 пусто, копии нет → А", A, [])
	for k: String in ["exam_passed", "seat_quiz_ok", "seat"]:   # сделано хоть что-то — уже не пусто
		_set_own(O)
		SaveGame.backup_progress()
		SaveGame.reset_progress()
		if k == "seat":
			SaveGame.mark_seat(Share.seat_ids()[0])
		else:
			SaveGame.mark_flag(k)
		_load(A)
		_want("S4 только %s → А" % k, A, [])
	_set_own(["caster"])
	SaveGame.apply_progress(Share.progress_unpack(Share.progress_pack()))
	_want("S4 то же самое, копии нет", ["caster"], ["caster"])
	SaveGame.mark_job("lift", 1)
	SaveGame.apply_progress(Share.progress_unpack(Share.progress_pack()))
	_want("S4 то же самое, копия есть", ["caster", "lift"], ["caster"])


func _chains() -> void:
	_set_own(O)
	_load(A)
	_want("S4 О → А", A, O)
	_load(A)
	_want("S4 О → А → А", A, O)
	_set_own(O)
	_load(A)
	SaveGame.ending_seen = true                  # вечеринка после загрузки кода — не своя работа
	_load(B)
	_want("S4 О → А → Б", B, O)
	_set_own(O)
	_load(A)
	SaveGame.mark_job("flat", 1)
	_load(B)
	_want("S4 О → А → ремонт → Б", B, A + ["flat"])
	_set_own(O)
	_load(A)
	_back()
	_want("S4 О → А → возврат", O, A)
	_load(A)
	_want("S4 О → А → возврат → А", A, O)
	_set_own(O)
	_load(A)
	_back()
	_back()
	_want("S4 О → А → возврат → возврат", A, O)
	_load(B)
	_want("S4 О → А → возврат → возврат → Б", B, O)
	_set_own(O)
	_load(A)
	SaveGame._bak_mem = null
	_load(B)
	_want("S4 копии нет, отпечаток совпал", B, A)
	# свой прогресс случайно равен коду: загрузка ничего не меняет, но заработанное остаётся своим — дальше копия с него
	_set_own(["caster"])
	SaveGame.backup_progress()
	SaveGame.reset_progress()
	SaveGame.tutorial_skipped = true
	SaveGame.mark_job("brake", 3)
	_load(A)
	_want("S4 свой прогресс = код А", A, ["caster"])
	_load(B)
	_want("S4 свой прогресс = код А → Б", B, A)
	# копия есть, но повреждена — она не «ценнее» текущего: пишется как обычно
	_set_own(O)
	_load(A)
	SaveGame._bak_mem = "{\"done\": [\"cast"
	_load(B)
	_want("S4 копия повреждена, отпечаток совпал", B, A)
	# отпечаток — своим файлом, копию не создаёт
	var dir := _tmp()
	var dir0 := Settings.store_dir
	Settings.store_dir = dir + "/"
	SaveGame.persist = true
	SaveGame._set_load_sig("abc")
	if SaveGame._load_sig() != "abc" or Settings.store_read("save.bak.sig") != "abc" or Settings.store_has("save.bak.json"):
		_fail("S4: отпечаток файлом — «%s»" % SaveGame._load_sig())
	SaveGame.persist = false
	Settings.store_dir = dir0
	_rm(dir)


# ---- S5 ----
func _load_fail() -> void:
	for had_bak: bool in [false, true]:
		for what: String in ["прогресс", "копия"]:
			_set_own(O)
			if had_bak:
				SaveGame.backup_progress()
				SaveGame.mark_job("lift", 1)
			SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat", "caster"], "from": "Тест"}))
			SaveGame.assign_record("flat", 1, 30)
			SaveGame.garage.reverse()
			Nav.go("seating")
			await _frames(2)
			Nav.hub_page = 1
			var mem := SaveGame.to_dict().duplicate(true)
			var bak: Variant = SaveGame._bak_mem
			var scr: Node = Nav.current
			Share.ask_load(_code(A))
			await _frames(1)
			SaveGame.fail_save_test = what == "прогресс"
			SaveGame.fail_backup_test = what == "копия"
			Share.dlg_action(Share.dlg, "yes")
			SaveGame.fail_save_test = false
			SaveGame.fail_backup_test = false
			await _frames(2)
			var tag := "S5: %s не записан(а), копия %s" % [what, "была" if had_bak else "не была"]
			if SaveGame.to_dict() != mem or not SaveGame.assign_on() or SaveGame._replace or Nav.hub_page != 1:
				_fail("%s — память изменилась: %s, было %s; страница %d" % [tag, SaveGame.to_dict(), mem, Nav.hub_page])
			if SaveGame._bak_mem != bak:
				_fail("%s — в копии %s, было %s" % [tag, SaveGame._bak_mem, bak])
			if SaveGame._load_sig() != "":
				_fail("%s — отпечаток записан" % tag)
			var why: int = SaveGame.LOAD_SAVE_FAIL if what == "прогресс" else SaveGame.LOAD_BACKUP_FAIL
			var msg: String = SaveGame.LOAD_SAVE_FAIL_MSG if what == "прогресс" else SaveGame.BACKUP_FAIL_MSG
			if SaveGame.load_fail != why or Nav.toast.text != msg or Nav.toast.color != UI.BAD \
					or str(Audio.last_sfx[0]) != "bad":
				_fail("%s — причина %d (ждали %d), сообщение «%s», звук %s" % [tag, SaveGame.load_fail, why, Nav.toast.text,
					Audio.last_sfx[0]])
			if Nav.current != scr:
				_fail("%s — сцена сброшена (%s)" % [tag, Nav.current_name])
	# «ссылка отвечена» пишется только в браузере — здесь порядок в коде: выход при отказе раньше отметки
	var src := FileAccess.get_file_as_string("res://autoload/share.gd")
	var at := src.find("if not SaveGame.apply_progress(val):")
	var ret := src.find("return", at)
	var seen := src.find("_seen_link(ui)", at)
	if at < 0 or ret < 0 or seen < ret:
		_fail("S5: в dlg_action ссылка отмечается до проверки исхода загрузки")


## То же через файлы (persist): копия во временной папке возвращается байт в байт, не было — убрана.
func _load_fail_files() -> void:
	var dir := _tmp()
	var dir0 := Settings.store_dir
	Settings.store_dir = dir + "/"
	for old: String in ["", "{\"done\": [\"lift\"]}"]:
		_set_own(O)
		if old != "":
			Settings.store_write("save.bak.json", old)
		SaveGame.fail_save_test = true                  # раньше persist: настоящий save.json не пишется ни при каком исходе
		SaveGame.persist = true
		var ok := SaveGame.apply_progress(_code(A))
		var r: int = SaveGame.restore_backup() if old != "" else SaveGame.RESTORE_SAVE_FAIL
		SaveGame.persist = false
		SaveGame.fail_save_test = false
		if ok or r != SaveGame.RESTORE_SAVE_FAIL or _ids(SaveGame.to_dict()) != O \
				or Settings.store_read("save.bak.json") != old or Settings.store_has("save.bak.json") != (old != "") \
				or Settings.store_has("save.bak.sig"):
			_fail("S5 файлами: загрузка %s, возврат %d, прогресс %s, копия «%s» (была «%s»), отпечаток %s" % [ok, r,
				_ids(SaveGame.to_dict()), Settings.store_read("save.bak.json"), old, Settings.store_has("save.bak.sig")])
	Settings.store_dir = dir0
	_rm(dir)


func _tmp() -> String:
	var dir := OS.get_temp_dir().path_join("wnb_review_1222_%d" % OS.get_process_id())
	DirAccess.make_dir_recursive_absolute(dir)
	return dir


func _rm(dir: String) -> void:
	for f: String in DirAccess.get_files_at(dir):
		DirAccess.remove_absolute(dir.path_join(f))
	DirAccess.remove_absolute(dir)


# ---- S2 ----
func _sent_fresh() -> void:
	Share._close_dlg()
	SaveGame.reset()
	SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat", "caster", "brake"], "from": "Тест"}))
	SaveGame.assign_record("flat", 1, 42)
	Share._send_body.clear()
	Share._sending.clear()
	Share.open({"mode": "summary"})
	await _frames(1)


## Кнопка отправки: [подпись, доступна].
func _btn() -> Array:
	var b := Share.dlg.get_node_or_null("Btn_send") as GameButton if Share.dlg != null else null
	return [b.label, b.enabled] if b != null else ["<нет кнопки>", false]


func _n_done(p: Dictionary) -> int:
	return (p["jobs"] as Dictionary).values().filter(func(x: Dictionary) -> bool: return bool(x["done"])).size()


func _sent() -> void:
	var tt0 := Feedback.track_test
	if not Share.can_send():
		_fail("S2: в игре не задан адрес таблицы — проверить нечего")
		return
	# 1/3 отправлено → новый пункт → отправка 2/3
	Feedback.track_test = "ok"
	await _sent_fresh()
	var c0 := Feedback.captured.size()
	Share.dlg.action("send")
	Share.send_tick(0.1)
	await _frames(1)
	if not SaveGame.assign["sent"] or _btn() != [B_SENT, false]:
		_fail("S2 1/3: sent %s, кнопка %s" % [SaveGame.assign["sent"], _btn()])
	SaveGame.assign_record("flat", 0, 10)               # переигрывание — итог тот же
	if not SaveGame.assign["sent"]:
		_fail("S2: переигрывание выполненного пункта сняло sent")
	SaveGame.assign_record("caster", 0, 30)
	Share.open({"mode": "summary"})
	await _frames(1)
	if SaveGame.assign["sent"] or _btn() != [B_SEND, true]:
		_fail("S2: новый пункт после отправки — sent %s, кнопка %s" % [SaveGame.assign["sent"], _btn()])
	Share.dlg.action("send")
	Share.send_tick(0.1)
	await _frames(1)
	if Feedback.captured.size() != c0 + 2:
		_fail("S2: запросов %d, ждали 2" % (Feedback.captured.size() - c0))
	elif Feedback.captured[c0]["uid"] == Feedback.captured[c0 + 1]["uid"] or _n_done(Feedback.captured[c0]) != 1 \
			or _n_done(Feedback.captured[c0 + 1]) != 2:
		_fail("S2: второй запрос не новый или не полный: %s" % [Feedback.captured[c0 + 1]["jobs"]])
	if not SaveGame.assign["sent"] or _btn() != [B_SENT, false]:
		_fail("S2 2/3: sent %s, кнопка %s" % [SaveGame.assign["sent"], _btn()])
	# запрос в пути → новый пункт → «ok»
	Feedback.track_test = "wait"
	await _sent_fresh()
	Share.dlg.action("send")
	var uid: String = Feedback.captured[-1]["uid"]
	SaveGame.assign_record("caster", 0, 30)
	var n0 := Nav.toast.shown_n
	Feedback.track_set_test(uid, "ok")
	Share.send_tick(0.1)
	await _frames(1)
	if SaveGame.assign["sent"] or Nav.toast.shown_n <= n0 or Nav.toast.text != SENT_MSG or _btn() != [B_SEND, true]:
		_fail("S2: новый пункт, пока запрос шёл, — sent %s, сообщение «%s», кнопка %s" % [SaveGame.assign["sent"],
			Nav.toast.text, _btn()])
	# запрос в пути → другой язык → «ok»: итог тот же
	await _sent_fresh()
	Share.dlg.action("send")
	uid = Feedback.captured[-1]["uid"]
	Loc.set_lang("en")
	Feedback.track_set_test(uid, "ok")
	Share.send_tick(0.1)
	await _frames(1)
	if not SaveGame.assign["sent"]:
		_fail("S2: смена языка, пока запрос шёл, — sent не поставлен")
	Loc.set_lang("ru")
	Share._close_dlg()
	Share._send_body.clear()
	Share._sending.clear()
	Feedback.track_test = tt0
	Nav.toast.timer = 0.0


## Браузер: запись объединяется с хранимым (SaveGame._web_out), а там ещё «1/3 отправлено» — снятый sent не возвращается.
func _sent_tabs() -> void:
	# «0 из 3» тоже можно отправить: объединение с хранимым признак не теряет
	SaveGame.reset()
	SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat", "caster"], "from": "Тест"}))
	var zero := SaveGame._web_out("")
	SaveGame._snapshot_base()
	SaveGame.assign["sent"] = true
	zero = SaveGame._web_out(zero)
	if not SaveGame.assign["sent"]:
		_fail("S2 вкладки: sent итога «0 из 2» потерян при записи")
	SaveGame.reset()
	SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat", "caster", "brake"], "from": "Тест"}))
	SaveGame.assign_record("flat", 1, 42)
	SaveGame.assign["sent"] = true
	var stored := SaveGame._web_out("")
	SaveGame._snapshot_base()
	var tab2 := SaveGame.to_dict().duplicate(true)       # вторая вкладка: 1/3, отправлено
	SaveGame.assign_record("caster", 0, 30)
	stored = SaveGame._web_out(stored)
	if SaveGame.assign["sent"] or Settings.parse_json(stored)["assign"]["sent"]:
		_fail("S2 вкладки: запись вернула sent из хранимого «1/3»")
	var partial := stored
	SaveGame.assign["sent"] = true                        # 2/3 отправлено
	stored = SaveGame._web_out(stored)
	if not SaveGame.assign["sent"]:
		_fail("S2 вкладки: sent нынешнего итога не записался")
	for c: Array in [[partial, false], [stored, true]]:   # пишет вторая вкладка — со старым «1/3 отправлено»
		SaveGame.apply_dict(tab2)
		var out: Dictionary = Settings.parse_json(SaveGame._web_out(c[0]))["assign"]
		if (out["done"] as Dictionary).size() != 2 or out["sent"] != c[1]:
			_fail("S2 вкладки: вкладка с «1/3 отправлено» записала %s, ждали sent %s и два пункта" % [out, c[1]])
	# сброс в другой вкладке (поколение хранимого новее): новый пункт этой вкладки добавляется — sent снят
	SaveGame.apply_dict(tab2)
	SaveGame._snapshot_base()
	SaveGame.assign_record("caster", 0, 30)
	var newer := tab2.duplicate(true)
	newer["gen"] = 5
	var got: Dictionary = Settings.parse_json(SaveGame._web_out(JSON.stringify(newer)))["assign"]
	if (got["done"] as Dictionary).size() != 2 or got["sent"]:
		_fail("S2 вкладки: после сброса в другой вкладке — %s, ждали два пункта и sent false" % [got])
	SaveGame._replace = false
	SaveGame.reset()


## Хранимое задание испорчено (done нет, null, строка, массив; sent не булев): объединение не падает, текст годный,
## свой пункт на месте, sent — только если есть с чем сверить.
func _sent_broken() -> void:
	SaveGame.reset()
	SaveGame.start_assignment(Share.assign_parse({"jobs": ["flat", "caster", "brake"], "from": "Тест"}))
	SaveGame._web_out("")
	SaveGame._snapshot_base()
	var clean := SaveGame.to_dict().duplicate(true)
	for gen: int in [0, 5]:
		for v: Variant in ["нет", null, "flat", 7, ["flat"], {"flat": 1}]:
			for sent: Variant in [true, "да", {}, null]:
				SaveGame.apply_dict(clean)
				SaveGame.gen = 0
				SaveGame._snapshot_base()
				SaveGame.assign_record("caster", 0, 30)
				var st := clean.duplicate(true)
				st["gen"] = gen
				st["assign"]["done"] = v
				st["assign"]["sent"] = sent
				if v is String and v == "нет":
					st["assign"].erase("done")
				for old: bool in [false, true]:          # то же — и среди прежних заданий
					if old:
						st["assign_old"] = [st["assign"].duplicate(true)]
				var text: Variant = SaveGame._web_out(JSON.stringify(st))
				var out: Variant = Settings.parse_json(text) if text is String else null
				var a: Variant = out.get("assign") if out is Dictionary else null
				if not a is Dictionary or not a.get("done") is Dictionary or a.get("sent") != false \
						or not a["done"].has("caster") or ((v is Array or v is Dictionary) and not a["done"].has("flat")):
					_fail("S2 испорченное хранимое: done %s, sent %s, gen %d → %s" % [v, sent, gen, a])
	SaveGame._replace = false
	SaveGame.reset()
