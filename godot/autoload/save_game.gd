extends Node
## Прогресс в формате save.json pygame-версии: done, garage [[id, звёзды]], exam_passed, seat_done, seat_quiz_ok,
## tutorial_skipped, ending_seen (+ assign — задание по ссылке: id, jobs, seat, from, title, done, errors, secs, active, sent;
## пока задание активно, обычный прогресс не меняется; assign_old — прежние задания по ссылке с результатами, только
## в Godot-версии). Перед заменой прогресса кодом — копия save.bak.json.
## Запись: сначала копия прежнего файла (save.prev.json), потом новый — во временный файл и переименованием.
## Битый файл не затирается молча: копия save.json.bad (как в game.py).
## Браузер: хранение по ключам localStorage (Settings.store_*). Перед каждой записью хранимое перечитывается и
## объединяется «только растущими» полями (merge_saves): вторая вкладка со старым прогрессом не затирает задание,
## пройденное в первой. «gen» — поколение сохранения: сброс, загрузка кода и «Вернуть прежний прогресс» его
## увеличивают, и вкладка, загруженная до сброса, при записи берёт сброшенное + только своё новое (сброс не
## «воскресает»). На компьютере файл один на игру — без объединения и без «gen» (как было).

signal changed

const PATH := "user://save.json"
const PREV := "user://save.prev.json"
const BAK := "user://save.bak.json"

var done: Dictionary = {}              # id → true (множество)
var garage: Array = []                 # [[id, звёзды 1..3]]
var exam_passed: bool = false
var seat_done: Dictionary = {}
var seat_quiz_ok: bool = false
var tutorial_skipped: bool = false
var ending_seen: bool = false
var assign: Dictionary = {}            # задание по ссылке ({} — нет)
## Прежние задания по ссылке с результатами (их вытеснила другая ссылка — в этой или другой вкладке): состояния как
## assign, по порядку (новые — в конце), не больше ASSIGN_KEEP. Та же ссылка снова — задание с места (start_assignment).
## Внешняя проверка 06.12, C1: вкладка со старой ссылкой стирала из сохранения задание и результаты другой вкладки.
var assign_old: Array = []
const ASSIGN_KEEP := 8
const ASSIGN_KEYS: Array[String] = ["id", "jobs", "seat", "from", "title", "done", "errors", "secs", "active", "sent"]
var persist: bool = true
var _extra: Dictionary = {}            # прочие ключи — обратно как были
var _bak_mem: Variant = null           # тесты: копия прогресса в памяти
var _sig_mem: String = ""              # тесты: отпечаток загруженного из кода прогресса (_load_sig)


var migrated: bool = false            # браузер: прогресс взят из pygame-версии (localStorage) в этом запуске
var restored_prev: bool = false       # save.json был битый — прогресс восстановлен из save.prev.json (сообщение на титуле)
const RESTORED_MSG := "Сохранение было повреждено — восстановлено из предыдущей копии."
const SAVE_FAIL_MSG := "Прогресс не сохранился: нет доступа к папке сохранений."   # строка game.py (save_progress)
var save_fail_told: bool = false      # сообщение SAVE_FAIL_MSG уже показано в этом запуске (S1, 12.12)
var gen: int = 0                      # браузер: поколение сохранения (см. merge_saves)
var _base: Dictionary = {}            # браузер: что эта вкладка последний раз прочла/записала (для «своего нового»)
var _replace: bool = false            # следующая запись заменяет прогресс (сброс/код/копия): gen + 1, без объединения
var _fresh: Dictionary = {}           # браузер: пройдено с прошлой записи (и переигранное) — «своё новое» после сброса


func _ready() -> void:
	persist = not OS.get_cmdline_user_args().has("--test")
	if persist:
		if Settings.store_has("save.json") or not OS.has_feature("web"):
			load_file(PATH)                      # компьютер: и без save.json — годный .tmp или копия (S1, 12.12)
		else:
			migrate_web()


## Браузер, первый запуск Godot-версии: прогресс pygame-версии с того же сайта (localStorage «wnb:save.json» — формат
## тот же) берём один раз в свой user://save.json; копию «wnb:save.bak.json» — в save.bak.json («Вернуть прежний
## прогресс»). Старое не стираем: pygame-версия продолжает работать как была.
func migrate_web() -> bool:
	var text := Settings.web_legacy("save.json")
	var data: Variant = Settings.parse_json(text)
	if not data is Dictionary:
		# S2 (game.py в браузере пишет и «wnb:save.prev.json»): save.json битый, цела копия прежнего — из неё
		data = Settings.parse_json(Settings.web_legacy("save.prev.json"))
		if not data is Dictionary:
			return false
		restored_prev = true
	apply_dict(data)
	migrated = true
	var bak := Settings.web_legacy("save.bak.json")
	if bak.begins_with("{") and Settings.parse_json(bak) is Dictionary:
		Settings.store_write("save.bak.json", bak)
	save()
	return true


## Сохранение игрока (PATH) — из хранилища (Settings.store_*: в браузере — localStorage); другой путь (проверка
## tests/save_compat.gd) — файлом, копия битого — рядом.
func load_file(path: String) -> void:
	var own := path == PATH
	if not (Settings.store_has("save.json") if own else FileAccess.file_exists(path)):
		if not OS.has_feature("web"):
			_recover_missing(path, own)
		return
	var text := Settings.store_read("save.json") if own else FileAccess.get_file_as_string(path)
	var data: Variant = Settings.parse_json(text)
	if not data is Dictionary:
		push_warning("save.json не читается — копия в save.json.bad")
		if own:
			Settings.store_write("save.json.bad", text)
		else:
			DirAccess.copy_absolute(path, path + ".bad")
		# Копия прежнего сохранения (пишется перед каждой записью) цела — прогресс из неё, игроку — сообщение
		# (suggestions S2, 26.11). Её нет или она тоже битая — как раньше: пустой прогресс.
		var prev_path := path.get_basename() + ".prev.json"
		var prev := Settings.store_read("save.prev.json") if own 			else (FileAccess.get_file_as_string(prev_path) if FileAccess.file_exists(prev_path) else "")
		var pd: Variant = Settings.parse_json(prev)
		if not pd is Dictionary:
			return
		if own:
			Settings.store_write("save.json", prev)
		apply_dict(pd)
		restored_prev = true
	else:
		apply_dict(data)
	_snapshot_base()
	_fresh.clear()


## Компьютер, save.json нет (аудит 12.12, S1): Godot на Windows при переименовании save.json.tmp → save.json сначала
## удаляет цель — оборвалось питание или переименование не удалось, и save.json нет, а целы save.json.tmp (новое) и
## save.prev.json (прежнее). Годный .tmp — прогресс из него (файл переименовывается в save.json); иначе годная копия —
## из неё (копируется в save.json, сама остаётся) и сообщение «восстановлено из копии» (restored_prev). Годный — словарь
## с «done»-массивом: пустой или чужой словарь в .tmp — как нет файла (внешняя проверка 12.12, X6). Источник не
## переписывается (Settings.recover_file). Ничего годного — пустой прогресс, как раньше.
func _recover_missing(path: String, own: bool) -> void:
	if own:
		path = Settings.store_dir + "save.json"
	var got := Settings.recover_file(path, "save", path.get_basename() + ".prev.json")
	var text: String = got[0]
	if text == "":
		return
	apply_dict(Settings.parse_json(text))
	if got[1]:
		restored_prev = true
	_snapshot_base()
	_fresh.clear()


## Разбор словаря сохранения: каждое поле отдельно, битые элементы пропускаются (одна ошибка не обнуляет прогресс).
func apply_dict(d: Dictionary, main: bool = true) -> void:
	var valid: Dictionary = {}
	for j: Dictionary in Content.all_jobs():
		valid[j["id"]] = true
	for jid: String in Content.folk_ids:
		valid[jid] = true
	done.clear()
	for j: Variant in _lst(d, "done"):
		if j is String and valid.has(j):
			done[j] = true
	garage.clear()
	var seen: Dictionary = {}
	for e: Variant in _lst(d, "garage"):
		# как game.py: j, st_ = e; int(st_) — звёзды и флажком/строкой-целым (старые файлы)
		if e is Array and e.size() == 2 and e[0] is String and valid.has(e[0]) and not seen.has(e[0]):
			var stars: Variant = Settings.py_int(e[1])
			if stars != null:
				garage.append([e[0], clampi(stars, 1, 3)])
				seen[e[0]] = true
	exam_passed = d.get("exam_passed") is bool and d["exam_passed"]
	seat_done.clear()
	var seat_ids: Dictionary = {}
	for c: Dictionary in SeatLogic.cases():
		seat_ids[c["id"]] = true
	for c: Variant in _lst(d, "seat_done"):
		if c is String and seat_ids.has(c):    # только известные примерки (как game.py)
			seat_done[c] = true
	seat_quiz_ok = d.get("seat_quiz_ok") is bool and d["seat_quiz_ok"]
	tutorial_skipped = d.get("tutorial_skipped") is bool and d["tutorial_skipped"]
	ending_seen = d.get("ending_seen") is bool and d["ending_seen"]
	var g: Variant = Settings.py_int(d.get("gen"))
	gen = maxi(0, g) if g != null else 0
	if main:
		assign = assign_state(d.get("assign"))
		assign_old = []                     # новый массив: reset_progress держит прежний
		for e: Variant in _lst(d, "assign_old"):
			var a := assign_state(e)
			if a.is_empty() or (a["done"] as Dictionary).is_empty():
				continue
			if not assign.is_empty() and a["id"] == assign["id"]:
				_add_results(assign, a)             # то же задание, что и текущее, — его результаты к текущему
				continue
			var i := _old_find(assign_old, a["id"])
			if i >= 0:
				_add_results(assign_old[i], a)
				continue
			a["active"] = false
			assign_old.append(a)
		while assign_old.size() > ASSIGN_KEEP:
			assign_old.pop_front()
	_extra.clear()
	for k: String in d:
		if not k in ["done", "garage", "exam_passed", "seat_done", "seat_quiz_ok", "tutorial_skipped", "ending_seen",
				"assign", "assign_old", "gen"]:
			_extra[k] = d[k]
	changed.emit()


static func _lst(d: Dictionary, key: String) -> Array:
	var v: Variant = d.get(key, [])
	return v if v is Array else []


func to_dict() -> Dictionary:
	var d: Dictionary = _extra.duplicate(true)
	var ds: Array = done.keys()
	ds.sort()
	var ss: Array = seat_done.keys()
	ss.sort()
	d["done"] = ds
	d["garage"] = garage.duplicate(true)
	d["exam_passed"] = exam_passed
	d["seat_done"] = ss
	d["seat_quiz_ok"] = seat_quiz_ok
	d["tutorial_skipped"] = tutorial_skipped
	d["ending_seen"] = ending_seen
	if not assign.is_empty():
		var a := {}
		for k: String in ASSIGN_KEYS:
			a[k] = assign[k]
		d["assign"] = a
	if not assign_old.is_empty():
		var old: Array = []
		for e: Dictionary in assign_old:
			var a := {}
			for k: String in ASSIGN_KEYS:
				a[k] = e[k]
			old.append(a)
		d["assign_old"] = old
	if Settings.store_ls():
		d["gen"] = gen
	return d


func save() -> bool:
	if fail_save_test:
		return false
	if persist and Settings.store_ls():
		return _save_web()
	changed.emit()
	_replace = false
	if not persist:
		return true
	return save_file(PATH)


## Запись файлом (компьютер; PATH, проверка — другой путь): копия прежнего в <имя>.prev.json, новое — в .tmp и
## переименованием. Не удалось (не открылся .tmp, не переименовался) — false и, раз за запуск, сообщение игроку
## (как game.py save_progress; аудит 12.12, S1: раньше отказ видела только «Вернуть прежний прогресс»).
func save_file(path: String) -> bool:
	if FileAccess.file_exists(path):
		DirAccess.copy_absolute(ProjectSettings.globalize_path(path),
			ProjectSettings.globalize_path(path.get_basename() + ".prev.json"))
	var tmp := path + ".tmp"
	# записанное перечитывается (Settings.write_checked): усечённый .tmp (полный диск) удаляется, save.json цел (X6, 12.12)
	if not Settings.write_checked(tmp, JSON.stringify(to_dict(), "  ")):
		push_warning("save.json не записан: " + tmp)
		_save_failed()
		return false
	if DirAccess.rename_absolute(tmp, path) != OK:
		push_warning("save.json не записан: не удалось переименовать " + tmp)
		_save_failed()
		return false
	return true


## Отказ записи файлом. Браузер без localStorage (файл user://) — хранилище ненадёжно до конца запуска
## (Settings.note_store_failed, X2). Флаг «сообщение показано» — только после показа: отказ раньше, чем появилась
## полоса сообщений, не съедает сообщение навсегда (12.12).
func _save_failed() -> void:
	if OS.has_feature("web"):
		Settings.note_store_failed()
	if save_fail_told or Nav.toast == null:
		return
	save_fail_told = true
	Nav.flash(SAVE_FAIL_MSG, UI.BAD, 4.0)


## Браузер: перечитать хранимое, объединить со своим (merge_saves), прежний текст — в save.prev.json, записать.
## Запись отказала (место в localStorage кончилось после запуска) — Settings.note_store_failed: титул и плашка
## предупреждают, что прогресс не сохранится (внешняя проверка 12.12, X2; раньше отказ был молчаливым).
func _save_web() -> bool:
	var old := Settings.store_read("save.json")
	var text := _web_out(old)
	if old != "" and old != text:
		Settings.store_write("save.prev.json", old)
	var ok := Settings.store_write("save.json", text)
	if not ok:
		Settings.note_store_failed()
	_snapshot_base()
	return ok


## Браузер, перед записью: хранимый текст old + своё (merge_saves или замена) → текст для записи; в памяти — то, что
## пишется. Отдельно от localStorage — чтобы проверка двух вкладок шла по этому же коду (tests/review_1206_check.gd).
func _web_out(old: String) -> String:
	var stored: Variant = Settings.parse_json(old)
	var mine := to_dict()
	var out: Dictionary
	if _replace or not stored is Dictionary:
		out = mine
		if _replace:
			var sg: Variant = Settings.py_int((stored as Dictionary).get("gen")) if stored is Dictionary else null
			out["gen"] = maxi(gen, sg if sg != null else 0) + 1
		if stored is Dictionary:
			out = out.duplicate(true)
			_keep_assigns(out, stored, mine)   # сброс/код меняют прогресс, но не стирают чужие задания по ссылке (C1)
	else:
		out = merge_saves(stored, mine, _base, _fresh)
	_replace = false
	_fresh.clear()
	if out != mine:
		apply_dict(out)                  # в памяти — объединённое (прогресс другой вкладки виден и здесь)
	else:
		changed.emit()
	gen = int(out.get("gen", 0))
	var d := to_dict()
	d["gen"] = gen                           # (в браузере to_dict и так пишет gen; здесь — и в проверке без localStorage)
	return JSON.stringify(d, "  ")


## Что эта вкладка прочла/записала — глубокой копией: to_dict() отдаёт словари задания (done/errors/secs) по ссылке,
## и пункт, отмеченный после записи, сразу «был» и в base — объединение после сброса в другой вкладке его теряло
## (обзор 26.11, E1; web_smoke tabs).
func _snapshot_base() -> void:
	_base = to_dict().duplicate(true)


## Объединение сохранений двух вкладок (браузер). stored — хранимое сейчас, mine — своё в памяти, base — что эта
## вкладка прочла/записала в прошлый раз. Растут только: done, seat_done (объединение), garage (лучшие звёзды),
## exam_passed, seat_quiz_ok, tutorial_skipped, ending_seen (или). Задание по ссылке: тот же id — сделанные пункты
## объединяются (первая попытка — из хранимого), «active» — своё; другой id — своё; своего нет — хранимое.
## gen: хранимое новее (сброс/код в другой вкладке) — к нему добавляется только своё новое (mine − base): пункты
## задания по ссылке с тем же id, которых не было в base, а если вкладка с прошлой записи открыла другую ссылку —
## своё задание целиком (обзор 26.11, E1); одинаковое — объединение целиком; своё новее — своё.
## Задание по ссылке, которое при этом не стало текущим (хранимое или своё — с другим id), если в нём есть результаты,
## уходит в «прежние задания» (assign_old) и вернётся той же ссылкой (C1, 06.12): запись вкладки со своей ссылкой
## больше не стирает задание и результаты, записанные другой вкладкой по другой ссылке.
static func merge_saves(stored: Dictionary, mine: Dictionary, base: Dictionary, fresh: Dictionary = {}) -> Dictionary:
	var out := _merge_core(stored, mine, base, fresh)
	_keep_assigns(out, stored, mine)
	return out


static func _merge_core(stored: Dictionary, mine: Dictionary, base: Dictionary, fresh: Dictionary) -> Dictionary:
	var sg: Variant = Settings.py_int(stored.get("gen"))
	var mg: Variant = Settings.py_int(mine.get("gen"))
	var s_gen: int = sg if sg != null else 0
	var m_gen: int = mg if mg != null else 0
	if s_gen < m_gen:
		return mine.duplicate(true)
	var add := mine
	if s_gen > m_gen:
		add = _delta(mine, base, fresh)
	var out: Dictionary = stored.duplicate(true)
	for k: String in mine:
		if not k in GROW + ["assign", "gen"]:
			out[k] = mine[k]
	for key: String in ["done", "seat_done"]:
		var u: Dictionary = {}
		for x: Variant in _lst(stored, key) + _lst(add, key):
			u[x] = true
		var arr: Array = u.keys()
		arr.sort()
		out[key] = arr
	var garage_out: Array = []
	var idx: Dictionary = {}
	for e: Variant in _lst(stored, "garage") + _lst(add, "garage"):
		if not (e is Array and (e as Array).size() == 2):
			continue
		var st: Variant = Settings.py_int(e[1])
		var n: int = st if st != null else 1
		if idx.has(e[0]):
			var i: int = idx[e[0]]
			garage_out[i][1] = maxi(int(garage_out[i][1]), n)
		else:
			idx[e[0]] = garage_out.size()
			garage_out.append([e[0], n])
	out["garage"] = garage_out
	for key: String in FLAGS:
		out[key] = Settings.py_bool(stored.get(key)) or Settings.py_bool(add.get(key))
	var ma: Variant = mine.get("assign")
	var sa: Variant = stored.get("assign")
	if s_gen == m_gen and ma is Dictionary:
		if sa is Dictionary and sa.get("id") == ma.get("id"):
			var a: Dictionary = (ma as Dictionary).duplicate(true)
			for k: String in ["done", "errors", "secs"]:
				var sv: Variant = sa.get(k)
				var mv: Variant = a.get(k)
				if sv is Dictionary and mv is Dictionary:
					for kk: Variant in sv:
						mv[kk] = sv[kk]           # первая попытка — какая уже записана
			a["sent"] = _sent_for(a.get("done"), sa, ma)
			out["assign"] = a
		else:
			out["assign"] = (ma as Dictionary).duplicate(true)
	elif s_gen > m_gen and ma is Dictionary:
		var ba: Variant = base.get("assign")
		var base_id: Variant = (ba as Dictionary).get("id") if ba is Dictionary else null
		if ma.get("id") != base_id:
			out["assign"] = (ma as Dictionary).duplicate(true)   # с прошлой записи вкладка открыла новую ссылку
		elif sa is Dictionary and sa.get("id") == ma.get("id"):
			var a: Dictionary = (sa as Dictionary).duplicate(true)
			for k: String in ["done", "errors", "secs"]:
				var sv: Variant = a.get(k)
				var mv: Variant = ma.get(k)
				var bv: Variant = (ba as Dictionary).get(k)
				if sv is Dictionary and mv is Dictionary:
					for kk: Variant in mv:
						if not sv.has(kk) and not (bv is Dictionary and (bv as Dictionary).has(kk)):
							sv[kk] = mv[kk]           # пункт, сделанный в этой вкладке после её прошлой записи
			if Settings.py_bool(ma.get("active")) != Settings.py_bool((ba as Dictionary).get("active")):
				a["active"] = ma.get("active")        # вошла в задание / вышла из него после прошлой записи
			a["sent"] = _sent_for(a.get("done"), sa, ma)
			out["assign"] = a
	out["gen"] = s_gen
	return out


## C1: задания по ссылке с результатами из хранимого и своего (текущие и прежние), кроме ставшего текущим в out, —
## в out["assign_old"] (одно на id, результаты объединяются: первая попытка — какая встретилась раньше, хранимое
## раньше своего); их результаты с тем же id, что у текущего, — к текущему (только недостающие пункты).
static func _keep_assigns(out: Dictionary, stored: Dictionary, mine: Dictionary) -> void:
	var cur: Variant = out.get("assign")
	var cur_id: Variant = (cur as Dictionary).get("id") if cur is Dictionary else null
	var old: Array = []
	for c: Variant in _lst(stored, "assign_old") + _lst(mine, "assign_old") + [stored.get("assign"), mine.get("assign")]:
		if not (c is Dictionary and c.get("id") is String and _has_results(c)):
			continue
		if c["id"] == cur_id:
			_add_results(cur, c)
			continue
		var i := _old_find(old, c["id"])
		var e: Dictionary = (c as Dictionary).duplicate(true)
		if i >= 0:
			e = old[i]
			_add_results(e, c)
			old.remove_at(i)                       # встретилось снова — ближе к концу (новее), вытесняется позже
		e["active"] = false
		old.append(e)
	while old.size() > ASSIGN_KEEP:
		old.pop_front()
	if old.is_empty():
		out.erase("assign_old")
	else:
		out["assign_old"] = old


static func _has_results(a: Dictionary) -> bool:
	var dn: Variant = a.get("done")
	return (dn is Dictionary or dn is Array) and not dn.is_empty()


static func _old_find(old: Array, id: Variant) -> int:
	for i in old.size():
		if old[i] is Dictionary and old[i].get("id") == id:
			return i
	return -1


## «sent» объединённого задания (22.12, S2): отправлен итог, если его отправила та запись (x или y), в которой есть все
## объединённые пункты done. Просто «или» возвращало бы снятый assign_record признак: в хранимом ещё «1/3 отправлено».
## Хранимое бывает испорченным: done — не словарь и не массив — сверить не с чем, признака нет. Пустой done — годный:
## итог «0 из 3» тоже можно отправить.
static func _sent_for(dn: Variant, x: Dictionary, y: Dictionary) -> bool:
	if not (dn is Dictionary or dn is Array):
		return false
	var keys: Array = (dn as Dictionary).keys() if dn is Dictionary else dn
	for e: Dictionary in [x, y]:
		var ed: Variant = e.get("done")
		if Settings.py_bool(e.get("sent")) and (ed is Dictionary or ed is Array) \
				and keys.all(func(k: Variant) -> bool: return ed.has(k)):
			return true
	return false


## Результаты src (тот же id) — к dst: только пункты, которых в dst нет (первая попытка не переписывается); «sent» —
## если отправленный итог содержит все пункты (_sent_for).
static func _add_results(dst: Dictionary, src: Dictionary) -> void:
	var sd: Variant = src.get("done")
	var dd: Variant = dst.get("done")
	var was := {"done": dd.duplicate() if dd is Dictionary or dd is Array else null, "sent": dst.get("sent")}
	if not dd is Dictionary:
		dd = {}
		dst["done"] = dd
	var keys: Array = (sd as Dictionary).keys() if sd is Dictionary else (sd as Array if sd is Array else [])
	for k: Variant in keys:
		if (dd as Dictionary).has(k):
			continue
		dd[k] = 1
		for f: String in ["errors", "secs"]:
			var sv: Variant = src.get(f)
			if not dst.get(f) is Dictionary:
				dst[f] = {}
			if sv is Dictionary and (sv as Dictionary).has(k):
				dst[f][k] = sv[k]
	dst["sent"] = _sent_for(dd, was, src)


const FLAGS: Array[String] = ["exam_passed", "seat_quiz_ok", "tutorial_skipped", "ending_seen"]
const GROW: Array[String] = ["done", "garage", "seat_done", "exam_passed", "seat_quiz_ok", "tutorial_skipped", "ending_seen"]


## Своё новое с прошлого чтения/записи: растущие поля mine, которых нет в base.
## fresh — пройденное с прошлой записи, даже если оно уже было (переиграла задание, пройденное до сброса).
static func _delta(mine: Dictionary, base: Dictionary, fresh: Dictionary = {}) -> Dictionary:
	var d := {}
	for key: String in ["done", "seat_done"]:
		var b: Array = _lst(base, key)
		d[key] = _lst(mine, key).filter(func(x: Variant) -> bool: return not x in b)
	var bg: Dictionary = {}
	for e: Variant in _lst(base, "garage"):
		if e is Array and (e as Array).size() == 2:
			bg[e[0]] = e[1]
	d["garage"] = _lst(mine, "garage").filter(func(e: Variant) -> bool:
		return e is Array and (e as Array).size() == 2 and (not bg.has(e[0]) or int(e[1]) > int(bg[e[0]])))
	for key: String in FLAGS:
		d[key] = Settings.py_bool(mine.get(key)) and not Settings.py_bool(base.get(key))
	for k: String in fresh:
		if k.begins_with("flag:"):
			d[k.trim_prefix("flag:")] = true      # флаг, поставленный заново (пересдал экзамен/зачёт после сброса)
		elif k.begins_with("seat:"):
			(d["seat_done"] as Array).append(k.trim_prefix("seat:"))
		else:
			(d["done"] as Array).append(k)
			(d["garage"] as Array).append([k, int(fresh[k])])
	return d


## Прогресс и настройки в виде эталона game.py (tools/save_fixtures.py → tests/saves/expected.json): сверка переноса
## сохранений — tests/save_compat.gd (компьютер) и web_smoke migrate (браузер, wnbState.compat). st — узел настроек.
func compat_dump(st: Node) -> Dictionary:
	var d := to_dict()
	var a: Variant = d.get("assign")
	if a is Dictionary:
		var dn: Array = (a["done"] as Dictionary).keys()
		dn.sort()
		a["done"] = dn
	var acc: Dictionary = st.get("a11y")
	var a11y := {}
	for k: String in ["on", "voices", "rate", "contrast", "instant", "speech_set", "text", "text_set", "calm_set", "font",
			"barty", "quiet", "quiet_set"]:
		a11y[k] = acc[k]
	return {"done": d["done"], "garage": d["garage"], "exam_passed": d["exam_passed"], "seat_done": d["seat_done"],
		"seat_quiz_ok": d["seat_quiz_ok"], "tutorial_skipped": d["tutorial_skipped"], "ending_seen": d["ending_seen"],
		"assign": a if a is Dictionary else null, "volume": st.get("vol"), "lang": st.get("lang"), "glow": st.get("glow"),
		"a11y": a11y, "calm": acc["calm"] if acc["calm_set"] else "system", "gen": gen, "restored_prev": restored_prev}


## Отметка ✔: в задании по ссылке — по прогрессу задания, иначе — по обычному.
## Задание пройдено (обычная игра): done, в гараж — лучшая оценка (переигрывание её не снижает).
func mark_job(jid: String, stars: int) -> void:
	done[jid] = true
	var found := false
	for g: Array in garage:
		if g[0] == jid:
			found = true
			if stars > int(g[1]):
				g[1] = stars
	if not found:
		garage.append([jid, stars])
	_fresh[jid] = maxi(stars, int(_fresh.get(jid, 0)))


func mark_seat(cid: String) -> void:
	seat_done[cid] = true
	_fresh["seat:" + cid] = 1


## Флаг прогресса заработан (экзамен сдан, зачёт посадки пройден) — «своё новое» и тогда, когда он уже стоял:
## сброс в другой вкладке не должен отнять пересданное здесь (обзор 26.11, E1).
func mark_flag(key: String) -> void:
	set(key, true)
	_fresh["flag:" + key] = 1


func is_done(jid: String) -> bool:
	if assign_on():
		return (assign["done"] as Dictionary).has(jid)
	return done.has(jid) or seat_done.has(jid)


## Починено обычных заданий мастерской (без Гильдии) — для счётчика «Починено: N/всего».
func user_done_count() -> int:
	var n := 0
	for j: Dictionary in Content.jobs:
		if done.has(j["id"]):
			n += 1
	return n


func tech_done_count() -> int:
	var n := 0
	for j: Dictionary in Content.tech_jobs:
		if done.has(j["id"]):
			n += 1
	return n


func guild_unlocked() -> bool:
	return user_done_count() >= int(Content.consts.get("guild_req", 5))


## Обучение пройдено (первый ремонт) или пропущено. В задании по ссылке обучения нет — всё открыто.
func tutorial_ok() -> bool:
	return done.has("flat") or tutorial_skipped or assign_on()


## Задания в очереди мастерской: до обучения — только flat, потом все (как available_jobs()).
func available_jobs() -> Array:
	if assign_on():
		return (assign["jobs"] as Array).duplicate()
	if not tutorial_ok():
		return ["flat"]
	var out: Array = []
	for j: Dictionary in Content.jobs:
		out.append(j["id"])
	return out


func reset() -> void:
	apply_dict({})
	_bak_mem = null
	_sig_mem = ""
	Nav.hub_page = 0
	Nav.garage_page = 0


## «Сбросить прогресс» в настройках (reset_progress): задание по ссылке остаётся, как в game.py.
func reset_progress() -> void:
	var a := assign
	var old := assign_old
	var keep := gen
	apply_dict({})
	assign = a
	assign_old = old                      # прежние задания по ссылке — тоже (C1)
	gen = keep
	_replace = true
	Nav.hub_page = 0                     # как reset_progress в game.py


# ---------------- задание по ссылке (docs/SHARE_LINKS.md) ----------------

func assign_on() -> bool:
	return not assign.is_empty() and assign.get("active", false)


## Задание из save.json → проверенное состояние или {} (_assign_state): неизвестные id и битые числа — мимо.
func assign_state(d: Variant) -> Dictionary:
	if not d is Dictionary:
		return {}
	var a := Share.assign_parse({"jobs": d.get("jobs") if d.get("jobs") else [], "seat": d.get("seat") if d.get("seat") else [],
		"from": d.get("from"), "title": d.get("title")})
	if a.is_empty():
		return {}
	var items := Share.assign_items(a)
	var num := func(key: String) -> Dictionary:
		var out := {}
		var v: Variant = d.get(key)
		if v is Dictionary:
			for k: Variant in v:
				var x: Variant = v[k]
				if k in items and (x is int or (x is float and is_finite(x))):
					out[k] = clampi(int(x), 0, 1000000)
		return out
	var dn := {}
	var dv: Variant = d.get("done")
	if dv is Dictionary or dv is Array:
		for k: Variant in dv:
			if k in items:
				dn[k] = 1
	a["done"] = dn
	a["errors"] = num.call("errors")
	a["secs"] = num.call("secs")
	a["active"] = not (d.get("active") is bool and d["active"] == false)
	a["sent"] = d.get("sent") is bool and d["sent"] == true
	return a


## Войти в задание: тот же id (та же ссылка) — продолжить с места; другой — прежнее задание с результатами уходит в
## assign_old, а новое берётся оттуда же с места (эту ссылку уже открывали) или начинается заново (C1, 06.12).
func start_assignment(a: Dictionary) -> void:
	if not assign.is_empty() and assign.get("id") == a["id"]:
		assign["active"] = true
	else:
		# сперва достать запрошенное, потом убирать нынешнее: иначе при восьми прежних (ASSIGN_KEEP) возврат к самому
		# старому сам же его и вытеснял — задание начиналось с нуля (аудит 26.12, KA1)
		var i := _old_find(assign_old, a["id"])
		var back: Dictionary = assign_old.pop_at(i) if i >= 0 else {}
		if not assign.is_empty() and _has_results(assign):
			var prev := assign.duplicate(true)
			prev["active"] = false
			var j := _old_find(assign_old, prev["id"])
			if j >= 0:
				assign_old.remove_at(j)
			assign_old.append(prev)
			while assign_old.size() > ASSIGN_KEEP:
				assign_old.pop_front()
		if not back.is_empty():
			assign = back
			assign["active"] = true
		else:
			assign = a.duplicate(true)
			assign.merge({"done": {}, "errors": {}, "secs": {}, "active": true, "sent": false}, true)
	Nav.hub_page = 0                     # как start_assignment в game.py
	save()


func exit_assignment() -> void:
	if not assign.is_empty():
		assign["active"] = false
	Nav.hub_page = 0                     # как exit_assignment в game.py
	save()


func assign_complete() -> bool:
	if assign.is_empty():
		return false
	for k: String in Share.assign_items(assign):
		if not (assign["done"] as Dictionary).has(k):
			return false
	return true


## Пункт задания выполнен: в итог идёт первая попытка (переигрывание её не меняет). Новый пункт — итог изменился:
## «отправлен» снимается, полный итог можно отправить (22.12, S2).
func assign_record(key: String, errors: int, secs: int) -> void:
	if not assign_on() or not key in Share.assign_items(assign):
		return
	if not (assign["done"] as Dictionary).has(key):
		assign["done"][key] = 1
		assign["errors"][key] = maxi(0, errors)
		assign["secs"][key] = maxi(0, secs)
		assign["sent"] = false
	save()


## Примерки Кабинета посадки по порядку (в задании — только назначенные): индексы в SeatLogic.cases().
func seat_idx() -> Array:
	var ids: Array = SeatLogic.cases().map(func(c: Dictionary) -> String: return c["id"])
	if assign_on() and not (assign["seat"] as Array).is_empty():
		var out: Array = []
		for k: String in assign["seat"]:
			if k in ids:
				out.append(ids.find(k))
		return out
	return range(ids.size())


# ---------------- копия прогресса перед заменой кодом ----------------

func has_backup() -> bool:
	return _bak_mem != null if not persist else Settings.store_has("save.bak.json")


## Копия прогресса в save.bak.json; false — не записалась (место кончилось, файл недоступен).
func backup_progress() -> bool:
	if fail_backup_test:
		return false
	var d := to_dict()
	d.erase("assign")
	d.erase("assign_old")
	if not persist:
		_bak_mem = d
		return true
	d.erase("gen")
	return Settings.store_write("save.bak.json", JSON.stringify(d, "  "))


## Копия не записалась — прогресс не заменён (внешняя проверка 12.12, X1; формулировка утверждена владельцем 12.12).
const BACKUP_FAIL_MSG := "Прогресс не загружен: не удалось сохранить копию прежнего — ничего не изменилось."
var fail_backup_test: bool = false        # тесты: копия «не записалась» (backup_progress → false, ничего не пишет)


## Прогресс из кода не записался (22.12, S5): в памяти и в копии всё как до загрузки. Формулировка утверждена
## владельцем 22.12.
const LOAD_SAVE_FAIL_MSG := "Прогресс не загружен: не удалось сохранить — ничего не изменилось."
enum { LOAD_OK, LOAD_BACKUP_FAIL, LOAD_SAVE_FAIL }
var load_fail: int = LOAD_OK              # почему последний apply_progress вернул false


## Копия как она лежит (null — нет): в тестах — словарь _bak_mem, иначе — текст save.bak.json.
func _bak_raw() -> Variant:
	if not persist:
		return _bak_mem
	return Settings.store_read("save.bak.json") if Settings.store_has("save.bak.json") else null


## Копия словарём; нет её или повреждена — null.
func _bak_dict() -> Variant:
	if not persist:
		return _bak_mem
	return Settings.parse_json(Settings.store_read("save.bak.json"))


## Вернуть копию как была до отказавшей записи (raw — из _bak_raw). Может отказать и эта запись (редкий двойной отказ):
## тогда в копии остаётся то, что туда успели положить, — текущий прогресс игрока.
func _bak_put(raw: Variant) -> void:
	if not persist:
		_bak_mem = raw
	elif _bak_raw() == raw:
		return
	elif raw == null:
		Settings.store_remove("save.bak.json")
	else:
		Settings.store_write("save.bak.json", raw)


## Отпечаток прогресса (22.12, S4) — по шести полям кода, в которых работа игрока («ending_seen» — не работа, в отпечаток
## не входит). p — to_dict() или Share.progress_unpack().
static func _progress_sig(p: Dictionary) -> String:
	var dn: Array = (p["done"] as Array).duplicate()
	dn.sort()
	var st: Array = (p["seat_done"] as Array).duplicate()
	st.sort()
	var g: Array = (p["garage"] as Array).map(func(e: Array) -> Array: return [str(e[0]), int(e[1])])
	g.sort_custom(func(x: Array, y: Array) -> bool: return x[0] < y[0])
	return JSON.stringify([dn, g, p["exam_passed"], st, p["seat_quiz_ok"], p["tutorial_skipped"]]).sha1_text()


## Отпечаток прогресса, загруженного из кода последним ("" — не загружали). Лежит отдельно от сохранения и копии: их
## формат не меняется. Не записался — не беда: следующая загрузка просто перепишет копию.
func _load_sig() -> String:
	return _sig_mem if not persist else Settings.store_read("save.bak.sig")


func _set_load_sig(sig: String) -> void:
	if not persist:
		_sig_mem = sig
	else:
		Settings.store_write("save.bak.sig", sig)


## Прогресса нет (новая игра, после сброса). Пропущенное обучение и виденная вечеринка — не работа игрока.
func _nothing_done() -> bool:
	return done.is_empty() and garage.is_empty() and seat_done.is_empty() and not exam_passed and not seat_quiz_ok


## Память перед заменой прогресса — для отката, если запись не удалась (_mem_back).
func _mem_state() -> Dictionary:
	return {"d": to_dict(), "gen": gen, "base": _base.duplicate(true), "fresh": _fresh.duplicate(true),
		"replace": _replace, "page": Nav.hub_page, "assign": assign, "active": assign.get("active", false),
		"assign_old": assign_old}


func _mem_back(st: Dictionary) -> void:
	apply_dict(st["d"], false)
	assign = st["assign"]
	if not assign.is_empty():
		assign["active"] = st["active"]
	assign_old = st["assign_old"]
	gen = st["gen"]
	_base = st["base"]
	_fresh = st["fresh"]
	_replace = st["replace"]
	Nav.hub_page = st["page"]
	# Компьютер: переименование .tmp сорвалось уже после удаления save.json — в .tmp лежит отвергнутый прогресс, и
	# следующий запуск взял бы его (_recover_missing). Пишем свой.
	if persist and not Settings.store_has("save.json"):
		save()


## Заменить прогресс проверенными полями кода (Share.progress_unpack); старый — в копию. false — ничего не изменилось
## (ни в памяти, ни в хранилище, задание по ссылке тоже), причина — load_fail: LOAD_BACKUP_FAIL — копия не записалась
## (обещание «прежний можно вернуть» было бы ложным, X1, 12.12); LOAD_SAVE_FAIL — не записался прогресс (S5, 22.12).
## Годная копия не перезаписывается, когда у заменяемого прогресса нет ничего своего (S4, 22.12): он пуст (сброшен),
## загружается то же самое или сейчас ровно то, что было загружено из кода раньше (отпечаток _load_sig), — в копии
## прогресс игрока до той загрузки. Копии нет — пишется всегда: «Прежний можно вернуть» обещает кнопку.
func apply_progress(p: Dictionary) -> bool:
	load_fail = LOAD_OK
	var now := _progress_sig(to_dict())
	var sig := _progress_sig(p)
	var keep_bak := _bak_dict() is Dictionary and (_nothing_done() or now == sig or now == _load_sig())
	var bak: Variant = _bak_raw()
	if not keep_bak and not backup_progress():
		_bak_put(bak)
		load_fail = LOAD_BACKUP_FAIL
		return false
	var st := _mem_state()
	done.clear()
	for j: String in p["done"]:
		done[j] = true
	garage = (p["garage"] as Array).duplicate(true)
	exam_passed = p["exam_passed"]
	seat_done.clear()
	for c: String in p["seat_done"]:
		seat_done[c] = true
	seat_quiz_ok = p["seat_quiz_ok"]
	tutorial_skipped = p["tutorial_skipped"]
	# вечеринка — из кода, а не от прежнего игрока: с чужим «видел» кнопка вечеринки была бы и у новичка, а финал после
	# последнего ремонта не показался бы (аудит 26.12, KA3). Старый код без этого поля — «не видел»; тот же самый
	# прогресс — как было
	ending_seen = bool(p.get("ending_seen", false)) or (now == sig and ending_seen)
	if not assign.is_empty():
		assign["active"] = false                # загрузили свой прогресс — обычная игра
	Nav.hub_page = 0                         # как _progress_reset_scene в game.py
	_replace = true
	if not save():
		_mem_back(st)
		if not keep_bak:
			_bak_put(bak)
		load_fail = LOAD_SAVE_FAIL
		return false
	if now != sig:                           # то же самое — своё, заработанное, загруженным не считаем
		_set_load_sig(sig)
	return true


## «Вернуть прежний прогресс» — обмен (22.12, S1): копия → текущий прогресс, текущий → копия (задание не трогаем);
## повторное нажатие возвращает всё обратно. Раньше копия удалялась, а нынешний прогресс пропадал.
## RESTORE_BAD — копии нет или она повреждена (E31.2 в game.py): прогресс прежний, копия НЕ стирается.
## RESTORE_SAVE_FAIL — записать не удалось (копию или прогресс: место кончилось, нет доступа): в памяти всё как до
## нажатия, копия прежняя (внешняя проверка 06.12, C2).
enum { RESTORE_OK, RESTORE_BAD, RESTORE_SAVE_FAIL }
var fail_save_test: bool = false          # тесты: запись «не удалась» (save() → false, ничего не пишет)


func restore_backup() -> int:
	var d: Variant = _bak_dict()
	if not d is Dictionary:
		return RESTORE_BAD
	var bak: Variant = _bak_raw()
	if not backup_progress():
		_bak_put(bak)
		return RESTORE_SAVE_FAIL
	var st := _mem_state()
	apply_dict(d, false)
	gen = st["gen"]
	Nav.hub_page = 0                         # как _progress_reset_scene в game.py
	_replace = true
	if not save():
		_mem_back(st)
		_bak_put(bak)
		return RESTORE_SAVE_FAIL
	return RESTORE_OK
