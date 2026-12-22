extends Node
## Проверки внешней проверки 06.12 (ChatGPT/Codex, tools/external_review/2026-12-06_chatgpt/report.md) — части C1 и C2,
## которые идут без браузера. Зовёт самопроверка (tests/selftest_runner.gd, и отдельно «-- --test --only review-1206»).
## run(R) → строка для итога; ошибки — R.err(). Браузерные части — web_smoke: tabs «две ссылки-задания», bakfail,
## loader «без sessionStorage», embed (embed_own, embed_fsdeny).
## Вкладки браузера здесь — снимки памяти SaveGame (прогресс, _base, _fresh, gen); запись — тот же код, что в браузере
## (SaveGame._web_out: перечитать хранимое, объединить, в памяти — записанное), хранилище — строка.

var R: Node
var stored := ""                              # «localStorage wnb-godot:save.json»


func run(runner: Node) -> String:
	R = runner
	var done: PackedStringArray = []
	done.append(_c1_tabs())
	done.append(_c1_more())
	done.append(await _c2_restore())
	return "проверка 06.12: " + ", ".join(done)


func _fail(msg: String) -> void:
	R.err("проверка 06.12: " + msg)


# ---------------- вкладки: снимок памяти и запись ----------------

## Вкладка открыта (страница загружена): прочла хранимое.
func _open() -> Dictionary:
	SaveGame.reset()
	var d: Variant = Settings.parse_json(stored)
	if d is Dictionary:
		SaveGame.apply_dict(d)
	SaveGame._snapshot_base()
	SaveGame._fresh.clear()
	SaveGame._replace = false
	return _snap()


func _snap() -> Dictionary:
	var d := SaveGame.to_dict().duplicate(true)
	d["gen"] = SaveGame.gen
	return {"mem": d, "base": SaveGame._base.duplicate(true), "fresh": SaveGame._fresh.duplicate(true),
		"replace": SaveGame._replace}


## Сделать вкладку текущей (её память — в SaveGame).
func _use(tab: Dictionary) -> void:
	SaveGame.apply_dict(tab["mem"])
	SaveGame.gen = int(tab["mem"].get("gen", 0))
	SaveGame._base = (tab["base"] as Dictionary).duplicate(true)
	SaveGame._fresh = (tab["fresh"] as Dictionary).duplicate(true)
	SaveGame._replace = tab["replace"]


## Запись текущей вкладки (как SaveGame._save_web, без localStorage) → её новый снимок.
func _write() -> Dictionary:
	stored = SaveGame._web_out(stored)
	SaveGame._snapshot_base()
	return _snap()


func _stored() -> Dictionary:
	var d: Variant = Settings.parse_json(stored)
	return d if d is Dictionary else {}


## Задание с id в хранимом (текущее или прежнее) или {}.
static func _find(d: Dictionary, id: String) -> Dictionary:
	var a: Variant = d.get("assign")
	if a is Dictionary and a.get("id") == id:
		return a
	for e: Variant in d.get("assign_old", []):
		if e is Dictionary and e.get("id") == id:
			return e
	return {}


## Результаты задания: {пункт: [ошибки, секунды]}.
static func _res(a: Dictionary) -> Dictionary:
	var out := {}
	var dn: Variant = a.get("done", {})
	for k: Variant in (dn as Dictionary if dn is Dictionary else {}):
		out[k] = [int(a.get("errors", {}).get(k, -1)), int(a.get("secs", {}).get(k, -1))]
	return out


# ---- C1: две вкладки с разными ссылками-заданиями (сценарий отчёта + повторные записи) ----
func _c1_tabs() -> String:
	var p0: bool = SaveGame.persist
	SaveGame.persist = false                     # save() внутри методов — без записи; пишет _write()
	stored = ""
	var la := Share.assign_parse({"jobs": "flat", "from": "A"})
	var lb := Share.assign_parse({"jobs": "flat", "from": "B"})
	var want := {"flat": [2, 90]}
	# вкладка A: ссылка A
	var ta := _open()
	SaveGame.start_assignment(la)
	ta = _write()
	# вкладка B (открыта позже): ссылка B, flat пройден (2 ошибки, 90 с)
	var tb := _open()
	SaveGame.start_assignment(lb)
	tb = _write()
	SaveGame.assign_record("flat", 2, 90)
	tb = _write()
	if _res(_find(_stored(), lb["id"])) != want:
		_fail("C1: результат B не записан: %s" % stored)
	# вкладка A: «Выйти из задания» (запись), потом ещё две записи (обычная игра: пройдено задание, звук и т. п.)
	_use(ta)
	SaveGame.exit_assignment()
	ta = _write()
	var after: Array = [_res(_find(_stored(), lb["id"]))]
	_use(ta)
	SaveGame.mark_job("caster", 3)
	ta = _write()
	after.append(_res(_find(_stored(), lb["id"])))
	_use(ta)
	ta = _write()
	after.append(_res(_find(_stored(), lb["id"])))
	for i in after.size():
		if after[i] != want:
			_fail("C1: запись %d вкладки A (своя ссылка A, по ней ничего нового) стёрла результат задания B: %s; хранимое %s"
				% [i + 1, after[i], stored.left(400)])
	var cur: Variant = _stored().get("assign")
	if not (cur is Dictionary and cur.get("id") == la["id"] and not bool(cur.get("active"))):
		_fail("C1: текущее задание после выхода во вкладке A — не A (неактивное): %s" % [cur])
	if not "caster" in _stored().get("done", []):
		_fail("C1: обычный прогресс вкладки A не записан")
	# вкладка B снова пишет (свою ссылку не меняла) — её результат на месте, A без результатов не нужно
	_use(tb)
	tb = _write()
	if _res(_find(_stored(), lb["id"])) != want:
		_fail("C1: вкладка B после записей A потеряла свой результат: %s" % stored.left(400))
	# новая вкладка C: ссылка B — задание с места, результат тот же
	_open()
	SaveGame.start_assignment(lb)
	if SaveGame.assign.get("id") != lb["id"] or _res(SaveGame.assign) != want or not SaveGame.assign_on():
		_fail("C1: ссылка B в новой вкладке — задание не с места: %s" % [SaveGame.assign])
	# вкладка A (память: A, прежнее B) открывает ссылку B — тоже с места
	_use(ta)
	SaveGame.start_assignment(lb)
	ta = _write()
	if SaveGame.assign.get("id") != lb["id"] or _res(SaveGame.assign) != want or _res(_find(_stored(), lb["id"])) != want:
		_fail("C1: ссылка B во вкладке A — задание не с места: %s" % [SaveGame.assign])
	SaveGame.persist = p0
	SaveGame.reset()
	return "C1 две вкладки с разными ссылками: результат B цел после 3 записей A, ссылка B — с места"


# ---- C1: обе вкладки сделали новое по разным заданиям; сброс/код в одной; одна вкладка: A → B → A; предел ----
func _c1_more() -> String:
	var p0: bool = SaveGame.persist
	SaveGame.persist = false
	stored = ""
	var la := Share.assign_parse({"jobs": "flat,caster", "from": "A"})
	var lb := Share.assign_parse({"jobs": "flat,brake", "from": "B"})
	var ta := _open()
	SaveGame.start_assignment(la)
	ta = _write()
	var tb := _open()
	SaveGame.start_assignment(lb)
	tb = _write()
	SaveGame.assign_record("brake", 1, 50)
	tb = _write()
	_use(ta)
	SaveGame.assign_record("caster", 3, 70)       # A — тоже новое по своему заданию
	ta = _write()
	var s := _stored()
	if _res(_find(s, la["id"])) != {"caster": [3, 70]} or _res(_find(s, lb["id"])) != {"brake": [1, 50]}:
		_fail("C1: обе вкладки сделали новое по разным заданиям — не оба результата в хранимом: %s" % stored.left(500))
	_use(tb)
	SaveGame.assign_record("flat", 0, 20)
	tb = _write()
	s = _stored()
	if _res(_find(s, la["id"])) != {"caster": [3, 70]} or _res(_find(s, lb["id"])) != {"brake": [1, 50], "flat": [0, 20]}:
		_fail("C1: вторая запись B — результаты: %s" % stored.left(500))
	# «Сбросить прогресс» во вкладке A (gen + 1, без объединения) — задание B с результатами не пропадает
	_use(ta)
	SaveGame.reset_progress()
	ta = _write()
	s = _stored()
	if _res(_find(s, lb["id"])) != {"brake": [1, 50], "flat": [0, 20]} or _res(_find(s, la["id"])) != {"caster": [3, 70]}:
		_fail("C1: сброс прогресса во вкладке A стёр задание B: %s" % stored.left(500))
	# старая вкладка B (поколение старее) пишет — её задание цело, A — тоже
	_use(tb)
	SaveGame.assign_record("brake", 9, 99)        # уже был — первая попытка не меняется
	tb = _write()
	s = _stored()
	if _res(_find(s, lb["id"])) != {"brake": [1, 50], "flat": [0, 20]} or _res(_find(s, la["id"])) != {"caster": [3, 70]}:
		_fail("C1: запись B после сброса в A: %s" % stored.left(500))
	# одна вкладка: A → B → A — задание A с места (раньше начиналось заново)
	SaveGame.reset()
	SaveGame.start_assignment(la)
	SaveGame.assign_record("flat", 1, 11)
	SaveGame.start_assignment(lb)
	if not (SaveGame.assign["done"] as Dictionary).is_empty():
		_fail("C1: новая ссылка B началась не с нуля: %s" % [SaveGame.assign])
	SaveGame.start_assignment(la)
	if _res(SaveGame.assign) != {"flat": [1, 11]} or not SaveGame.assign_on() or SaveGame.assign_old.size() != 0:
		_fail("C1: A → B → A в одной вкладке — A не с места: %s, прежние %s" % [SaveGame.assign, SaveGame.assign_old])
	# прежние задания — не больше ASSIGN_KEEP (вытесняются самые старые); копия прогресса их не берёт
	SaveGame.reset()
	var ids: Array = []
	for i in SaveGame.ASSIGN_KEEP + 3:
		var a := Share.assign_parse({"jobs": "flat", "from": "T%d" % i})
		ids.append(a["id"])
		SaveGame.start_assignment(a)
		SaveGame.assign_record("flat", i, i)
	var kept: Array = SaveGame.assign_old.map(func(e: Dictionary) -> String: return e["id"])
	if kept != ids.slice(2, ids.size() - 1):
		_fail("C1: прежних заданий %d (ждали %d последних): %s" % [kept.size(), SaveGame.ASSIGN_KEEP, kept])
	var d := SaveGame.to_dict()
	SaveGame.apply_dict(JSON.parse_string(JSON.stringify(d)))
	if SaveGame.assign_old.map(func(e: Dictionary) -> String: return e["id"]) != kept:
		_fail("C1: прежние задания не пережили запись и чтение сохранения")
	SaveGame.backup_progress()
	if (SaveGame._bak_mem as Dictionary).has("assign_old"):
		_fail("C1: копия прогресса (save.bak.json) взяла прежние задания")
	SaveGame.reset_progress()
	if SaveGame.assign_old.map(func(e: Dictionary) -> String: return e["id"]) != kept:
		_fail("C1: «Сбросить прогресс» стёр прежние задания по ссылке")
	SaveGame.persist = p0
	SaveGame.reset()
	SaveGame._replace = false
	return "C1 обе вкладки с новым, сброс в одной, A → B → A, не больше %d прежних" % SaveGame.ASSIGN_KEEP


# ---- C2: «Вернуть прежний прогресс» — запись не удалась ----
func _c2_restore() -> String:
	var p0: bool = SaveGame.persist
	SaveGame.persist = false                     # копия — в памяти (_bak_mem); отказ записи — fail_save_test
	SaveGame.reset()
	SaveGame.done = {"flat": true}
	SaveGame.garage = [["flat", 3]]
	SaveGame.backup_progress()                   # копия: flat
	SaveGame.done = {}
	SaveGame.garage = []
	Nav.hub_page = 1
	SaveGame.fail_save_test = true
	var r := SaveGame.restore_backup()
	SaveGame.fail_save_test = false
	if r != SaveGame.RESTORE_SAVE_FAIL or not SaveGame.done.is_empty() or not SaveGame.has_backup() or Nav.hub_page != 1 \
			or SaveGame._replace:
		_fail("C2: запись не удалась — итог %d (ждали %d), прогресс %s (ждали прежний пустой), копия %s, страница %d"
			% [r, SaveGame.RESTORE_SAVE_FAIL, SaveGame.done.keys(), SaveGame.has_backup(), Nav.hub_page])
	# кнопка в настройках: честное сообщение (не «возвращён» и не «копия повреждена»), окно остаётся
	Loc.code = "ru"
	Nav.go("hub")
	await R._frames(2)
	var sd: SettingsDialog = await R._open_game_tab()
	var SD: GDScript = load("res://ui/settings_dialog.gd")
	if sd != null and sd.get_node_or_null("Share_restore") != null:
		Nav.toast.text = ""
		SaveGame.fail_save_test = true
		await R._press(sd.get_node("Share_restore"), false)
		await R._frames(1)
		await R._press(Share.dlg.get_node("Btn_yes"), false)    # 22.12: сначала вопрос
		SaveGame.fail_save_test = false
		await R._frames(1)
		if Nav.toast.text != SD.RESTORE_SAVE_FAIL_MSG or Nav.settings == null or not SaveGame.done.is_empty() \
				or not SaveGame.has_backup():
			_fail("C2: кнопка при отказе записи — сообщение «%s», окно %s, прогресс %s, копия %s"
				% [Nav.toast.text, Nav.settings != null, SaveGame.done.keys(), SaveGame.has_backup()])
		# запись удалась — прогресс из копии, в копии — прежний нынешний (пустой; обмен, 22.12, S1), «возвращён»
		await R._press(sd.get_node("Share_restore"), false)
		await R._frames(1)
		await R._press(Share.dlg.get_node("Btn_yes"), false)    # 22.12: сначала вопрос
		await R._frames(1)
		if Nav.toast.text != "Прежний прогресс возвращён." or not SaveGame.done.has("flat") or not SaveGame.has_backup() \
				or not (SaveGame._bak_mem["done"] as Array).is_empty():
			_fail("C2: запись удалась — сообщение «%s», прогресс %s, копия %s" % [Nav.toast.text, SaveGame.done.keys(),
				SaveGame.has_backup()])
	else:
		_fail("C2: нет кнопки «Вернуть прежний прогресс»")
	if Nav.settings != null:
		Nav.close_settings()
	await R._frames(1)
	var code0 := Loc.code
	Loc.code = "en"
	if Loc.t(SD.RESTORE_SAVE_FAIL_MSG) == SD.RESTORE_SAVE_FAIL_MSG:
		_fail("C2: нет перевода «%s»" % SD.RESTORE_SAVE_FAIL_MSG)
	Loc.code = code0
	SaveGame.persist = p0
	SaveGame.reset()
	return "C2 «Вернуть прежний прогресс» при отказе записи — прогресс как был, копия цела, своё сообщение"
