class_name ShareDialog
extends Control
## Окно кодов и ссылок (share_ui в game.py: _draw_share, _share_btn_rects, handle_share_event). Режимы:
##   show     — код/ссылка/текст скопированы (или «перепиши код» крупно группами по 6, если буфер недоступен);
##   paste    — «ВСТАВИТЬ КОД»: поле (Ctrl+V, «ИЗ БУФЕРА»), «ПРИМЕНИТЬ»;
##   confirm  — «ПОДТВЕРДИ» (загрузить прогресс / начать задание);
##   result   — «РЕЗУЛЬТАТ УЧЕНИКА» (чужой код результата, только чтение);
##   summary  — «ИТОГ ЗАДАНИЯ» (код результата, текстом, в таблицу, выйти из задания, в мастерскую);
##   builder  — «ССЫЛКА-ЗАДАНИЕ»: все поломки и 9 примерок по порядку отметок, «От кого», код/ссылка;
##   resume   — (нет в game.py, просьба владельца 12.11) запуск без ссылки при незаконченном задании:
##              «Продолжить задание» или «Обычная игра».
## Состояние окна — словарь ui (как share_ui); «назад» (окно «скопировано») — словарь прежнего окна.

signal closed

var ui: Dictionary = {}
var _open_t: int = Time.get_ticks_msec()     # окно открыто — «ДА» принимается не сразу (UI.guarded)
var _field: ShareField
var _picks: Array = []


static func make(state: Dictionary) -> ShareDialog:
	var d := ShareDialog.new()
	d.ui = state
	return d


func _init() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	name = "Share"


func mode() -> String:
	return str(ui.get("mode", ""))


func panel() -> Rect2:
	var m := mode()
	if m == "builder":
		return Rect2(40, 12, UI.W - 80, UI.H - 24)
	if m in ["summary", "result"]:
		return Rect2(UI.W / 2.0 - 430, 34, 860, UI.H - 68)
	if m == "show" and ui.get("kind") == "text":
		return Rect2(UI.W / 2.0 - 430, 60, 860, UI.H - 120)
	if m in ["confirm", "resume"]:
		return Rect2(UI.W / 2.0 - 390, UI.H / 2.0 - 160, 780, 320)
	return Rect2(UI.W / 2.0 - 390, UI.H / 2.0 - 210, 780, 420)


func field_rect() -> Rect2:
	var p := panel()
	match mode():
		"paste":
			return Rect2(p.position.x + 28, p.position.y + 104, p.size.x - 56, 56 if UI.phone() else 44)
		"builder":
			if UI.phone():                       # телефон: поле 56 над кнопками
				return Rect2(p.position.x + 300, p.end.y - 136, 420, 56)
			return Rect2(p.position.x + 300, p.end.y - 124, 420, 40)
		"show":
			if ui.get("kind") != "text":
				return Rect2(p.position.x + 28, p.position.y + 76, p.size.x - 56, 40)
	return Rect2()


## Поле ввода окна: paste — «text», builder — «name» (_share_field_key).
func field_key() -> String:
	return {"paste": "text", "builder": "name"}.get(mode(), "")


## Рамки строк конструктора. Рядов под поломки: компьютер — 7, телефон — 5 (ниже примерки, поле имени и кнопки);
## не помещаются — добавляется столбец (26.12: заданий стало 27 — 4 столбца на компьютере и 6 на телефоне).
@warning_ignore("integer_division")
func pick_rects() -> Array:
	if mode() != "builder":
		return []
	var p := panel()
	var cw := int((p.size.x - 56 - 24) / 3)
	var out: Array = []
	var jobs: Array = Share.job_ids()
	if UI.phone():                               # телефон: строки 56 через 64
		var nc := maxi(5, (jobs.size() + 4) / 5)
		var cwp := int((p.size.x - 56 - (nc - 1) * 12) / nc)
		for i in jobs.size():
			out.append([jobs[i], Rect2(p.position.x + 28 + (i % nc) * (cwp + 12), p.position.y + 86 + (i / nc) * 64, cwp, 56)])
		var rows := (jobs.size() + nc - 1) / nc
		var y1 := p.position.y + 86 + rows * 64 + 24
		var seats_p: Array = Share.seat_ids()
		for i in seats_p.size():
			out.append([seats_p[i], Rect2(p.position.x + 28 + (i % nc) * (cwp + 12), y1 + (i / nc) * 64, cwp, 56)])
		return out
	var jc := maxi(3, (jobs.size() + 6) / 7)
	var jw := int((p.size.x - 56 - (jc - 1) * 12) / jc)
	var jh := clampi(int(UI.line_height(14) + UI.line_height(12)) + 7, 42, 48)      # крупный текст: две строки выше (26.12)
	for i in jobs.size():
		out.append([jobs[i], Rect2(p.position.x + 28 + (i / 7) * (jw + 12), p.position.y + 86 + (i % 7) * jh, jw, jh - 4)])
	var y0 := p.position.y + 86 + 7 * jh + 30
	var seats: Array = Share.seat_ids()
	for i in seats.size():
		out.append([seats[i], Rect2(p.position.x + 28 + (i % 3) * (cw + 12), y0 + (i / 3) * 37, cw, 32)])
	return out


## Кнопки окна: [ключ, рамка, подпись, цвет] — по нижнему краю, слева направо (_share_btn_rects).
func btn_specs() -> Array:
	var p := panel()
	var specs: Array = []
	match mode():
		"show":
			specs = [["copy", "СКОПИРОВАТЬ ЕЩЁ РАЗ", UI.CYAN], ["close", "ГОТОВО", UI.AMBER]]
		"paste":
			specs = ([] if OS.has_feature("web") else [["clip", "ИЗ БУФЕРА (Ctrl+V)", UI.CYAN]]) + \
				[["cancel", "ОТМЕНА", UI.GREY], ["apply", "ПРИМЕНИТЬ", UI.GOOD]]
		"confirm":
			specs = [["no", "НЕТ", UI.GREY], ["yes", "ДА", UI.GOOD]]
		"resume":
			specs = [["normal", "ОБЫЧНАЯ ИГРА", UI.CYAN], ["resume", "ПРОДОЛЖИТЬ ЗАДАНИЕ", UI.GOOD]]
		"result":
			specs = [["rtext", "СКОПИРОВАТЬ ТЕКСТОМ", UI.CYAN], ["close", "ГОТОВО", UI.AMBER]]
		"summary":
			specs = [["rcode", "СКОПИРОВАТЬ КОД РЕЗУЛЬТАТА", UI.CYAN], ["rtext", "СКОПИРОВАТЬ ТЕКСТОМ", UI.CYAN]]
			if Share.can_send():
				specs.append(["send", "УЖЕ ОТПРАВЛЕНО" if SaveGame.assign.get("sent", false) else "ОТПРАВИТЬ В ТАБЛИЦУ", UI.GOOD])
			return _row(p, specs, p.end.y - (136 if UI.phone() else 124)) + _row(p, [["exit", "ВЫЙТИ ИЗ ЗАДАНИЯ", UI.PURPLE],
				["close", "В МАСТЕРСКУЮ", UI.AMBER]], p.end.y - (72 if UI.phone() else 66))
		"builder":
			specs = [["clear", "СНЯТЬ ВСЁ", UI.GREY], ["cancel", "ОТМЕНА", UI.GREY],
				["make", "СКОПИРОВАТЬ ССЫЛКУ" if OS.has_feature("web") else "ПОКАЗАТЬ КОД ЗАДАНИЯ", UI.GOOD]]
		_:
			specs = [["close", "ГОТОВО", UI.AMBER]]
	return _row(p, specs, p.end.y - (72 if UI.phone() else 66))


## Строка «Скопировано…» окна кода: телефон — выше, если подсказка под ней (до 2 строк) зашла бы на кнопки
## (кнопки 56 от p.end.y − 72): +6 px уже при 100 %, +14 при 125 % (обзор 26.11, E25). Компьютер — как game.py.
static func status_y(y: float, w: float, p: Rect2, note: String) -> float:
	if not UI.phone() or note == "":
		return y
	var nl := mini(2, UI.wrap_lines(Loc.t(note), w, 14).size())
	var bottom := y + 26 + nl * (UI.line_height(14) + 2) - 2
	return y - maxf(0.0, bottom - (p.end.y - 72 - 6))


## Строка окна кода «Скопировано… / Копирую… / Не удалось…» (по-русски). ok = null — браузер ещё не ответил.
func status_text() -> String:
	var ok: Variant = ui.get("ok")
	if ok == null:
		return "Копирую…"
	if ok == true:
		return "Скопировано в буфер обмена ✔"
	if ui.get("kind") == "text":
		return "Не удалось скопировать — перепиши итог с экрана."
	if OS.has_feature("web"):
		return "Не удалось скопировать — выдели строку выше и скопируй." if UI.touch() else \
			"Не удалось скопировать — выдели строку выше и нажми Ctrl+C."   # 1.12 (G3): сенсорный — без клавиш
	return "Буфер обмена недоступен — перепиши или сфотографируй код."


## Она же вслух; пока исход неизвестен — "" (22.12, аудит, A2: чтец слышал «Скопировано», когда копирование не удалось).
func said_status() -> String:
	var ok: Variant = ui.get("ok")
	return "" if ok == null else ("Скопировано в буфер обмена." if ok == true else status_text())


## Ряд кнопок окна; телефон — высота 56.
@warning_ignore("integer_division")
static func _row(p: Rect2, specs: Array, y: float) -> Array:
	var n := specs.size()
	var w := mini(300, int((p.size.x - 56 - 16 * (n - 1)) / maxi(1, n)))
	var x0 := p.end.x - 28 - n * w - 16 * (n - 1)
	var out: Array = []
	for i in n:
		out.append([specs[i][0], Rect2(x0 + i * (w + 16), y, w, 56 if UI.phone() else 46), specs[i][1], specs[i][2]])
	return out


func _ready() -> void:
	build()


func build(quiet: bool = false) -> void:
	# пересборка («СНЯТЬ ВСЁ», «ОТПРАВИТЬ»): фокус и пункт клавиатуры — на тех же по имени кнопках; quiet — кнопку с
	# фокусом вслух не называть (пришёл исход отправки: её название обрывало сообщение; 22.12, аудит, A5)
	var fo := get_viewport().gui_get_focus_owner() if is_inside_tree() else null
	var fnm := fo.name if fo != null and is_ancestor_of(fo) else StringName()
	var kb := A11y.kb_save(self)
	for c in get_children():
		remove_child(c)
		c.queue_free()
	_picks.clear()
	_field = null
	var fk := field_key()
	if fk != "":
		_field = ShareField.new()
		_field.name = "Field"
		_field.dlg = self
		_field.key = fk
		_field.max_len = Share.max_len() if fk == "text" else 40
		var fr := field_rect()
		_field.position = fr.position
		_field.size = fr.size
		_field.accessibility_description = Loc.t("Код или ссылка") if fk == "text" else Loc.t("Имя")
		_field.set_meta("a11y_group", "Поле")
		_field.name_now()
		add_child(_field)
	for pr: Array in pick_rects():
		var k: String = pr[0]
		var b := GameButton.make(pr[1], "", UI.CYAN)
		b.name = "Pick_" + k
		b.set_meta("k", k)
		b.on_draw = _draw_pick
		b.redraw_sig = func() -> Array: return (ui.get("sel", []) as Array).duplicate()   # номер в порядке выбора
		b.pressed.connect(action.bind("pick:" + k))
		add_child(b)
		_picks.append(b)
	_update_picks()
	for bs: Array in btn_specs():
		var b := GameButton.make(bs[1], bs[2], bs[3])
		b.name = "Btn_" + bs[0]
		b.enabled = not (bs[0] == "send" and (SaveGame.assign.get("sent", false) or Share.sending()))   # 12.12 (J5): и пока идёт отправка
		b.update_a11y()
		b.pressed.connect(action.bind(bs[0]))
		add_child(b)
	A11y.kb_restore(self, kb)
	var n := find_child(fnm, true, false) if fnm != StringName() else null
	if n is Control and (n as Control).focus_mode != Control.FOCUS_NONE:
		UI.focus_later(n as Control, quiet)
	queue_redraw()


func first_focus() -> Control:
	if _field != null:
		return _field
	var last: Control = null
	for c in get_children():
		if c is GameButton and c.name.begins_with("Btn_"):
			last = c
	return last


func _update_picks() -> void:
	var sel: Array = ui.get("sel", [])
	for b: GameButton in _picks:
		var on: bool = b.get_meta("k") in sel
		b.active = on
		b.color = UI.GOOD if on else UI.CYAN
		var k: String = b.get_meta("k")
		b.accessibility_name = Share.item_label(k) + (", " + Loc.t("выбрано") if on else "")   # как a11y_items
		b.set_meta("a11y_group", "Задания")
		b.queue_redraw()


## Кнопка окна (_share_action) — передаёт Share.
func action(key: String) -> void:
	if key == "yes" and UI.guarded(_open_t):     # второе из двойного нажатия, открывшего вопрос (22.12)
		return
	if key.begins_with("pick:"):
		var k := key.trim_prefix("pick:")
		var sel: Array = ui["sel"]
		if k in sel:
			sel.erase(k)
		else:
			sel.append(k)
		ui["err"] = ""
		Audio.sfx("tick")
		_update_picks()
		A11y.say_state(get_node_or_null("Pick_" + k) as Control)      # отмечено или снято (22.12, аудит, A4)
		queue_redraw()
		return
	Share.dlg_action(self, key)


## Esc: в вопросе — «нет», иначе — закрыть.
func escape() -> void:
	action("no" if mode() == "confirm" else ("normal" if mode() == "resume" else "close"))


func _gui_input(_e: InputEvent) -> void:
	accept_event()


func _process(_dt: float) -> void:
	Screen.redraw_on(self, [mode(), ui.hash()])     # окно стоит — перерисовка только при изменении (без копии ui каждый кадр, E29.7)


# ---------------- рисование (_draw_share) ----------------

func _draw() -> void:
	draw_rect(Rect2(0, 0, UI.W, UI.H), Color8(8, 8, 12, 176))
	var p := panel()
	UI.draw_round_rect(self, p, Color8(20, 18, 28), UI.CYAN, 2, 14)
	var x := p.position.x + 28
	var w := p.size.x - 56
	match mode():
		"show":
			UI.draw_text(self, Loc.t(ui.get("title", "")), Vector2(x, p.position.y + 20), 22, UI.CYAN, true)
			var y: float
			if ui.get("kind") == "text":
				UI.draw_wrapped(self, str(ui["text"]).replace("\n", "  ·  "), Vector2(x, p.position.y + 64), w, 15, UI.WHITE,
					false, 2, -1, 16)
				y = p.end.y - 150
			else:
				var fr := field_rect()
				UI.draw_round_rect(self, fr, Color8(12, 12, 18), UI.DIM, 1, 8)
				var s := str(ui["text"])
				var full := s
				while s.length() > 1 and UI.text_width(s + "…", 15) > fr.size.x - 20:
					s = s.substr(0, s.length() - 1)
				s += "…" if s != full else ""
				UI.draw_text(self, s, Vector2(fr.position.x + 10, fr.get_center().y - floorf(UI.line_height(15) / 2)), 15, UI.GREY)
				if ui.get("ok") == false and ui.get("kind") == "code":
					UI.draw_text_w(self, Loc.t("Перепиши код (заглавные и строчные буквы различаются):"), Vector2(x, fr.end.y + 12), w, 14,
						UI.GREY)
					_code_block(Rect2(x, fr.end.y + 36, w, 150), full)
				y = p.end.y - 128
			y = status_y(y, w, p, str(ui.get("note", "")))
			var ok: Variant = ui.get("ok")
			UI.draw_text_w(self, Loc.t(status_text()), Vector2(x, y), w, 16,
				UI.GOOD if ok == true else (UI.GREY if ok == null else UI.AMBER), true)
			if ui.get("note", "") != "":
				UI.draw_wrapped(self, Loc.t(ui["note"]), Vector2(x, y + 26), w, 14, UI.GREY, false, 2, -1, 2)
		"paste":
			UI.draw_text(self, Loc.t("ВСТАВИТЬ КОД"), Vector2(x, p.position.y + 20), 22, UI.CYAN, true)
			UI.draw_text_w(self, Loc.t("Код прогресса, задания или результата — или ссылка с ним:"), Vector2(x, p.position.y + 72), w, 15,
				UI.WHITE)
			var dy := 12 if UI.phone() else 0             # телефон: поле выше на 12
			if ui.get("err", "") != "":
				UI.draw_text(self, Loc.t(ui["err"]), Vector2(x, p.position.y + 162 + dy), 16, UI.BAD, true)
			UI.draw_wrapped(self, Loc.t("Код прогресса заменит твой прогресс (после вопроса; прежний можно вернуть). Код задания откроет задание, код результата покажет итог ученика."),
				Vector2(x, p.position.y + 196 + dy), w, 14, UI.GREY)
		"confirm", "resume":
			UI.draw_text(self, Loc.t("ПОДТВЕРДИ" if mode() == "confirm" else "ЗАДАНИЕ НЕ ЗАКОНЧЕНО"), Vector2(x, p.position.y + 20), 22,
				UI.CYAN, true)
			var y := UI.draw_wrapped(self, Loc.t(ui.get("q", "")), Vector2(x, p.position.y + 70), w, 20, UI.WHITE, false, 2, -1, 3)
			UI.draw_wrapped(self, Loc.t(ui.get("sub", "")), Vector2(x, y + 12), w, 15, UI.GREY, false, 2, -1, 4)
		"summary", "result":
			var res: Dictionary = ui.get("res", {}) if mode() == "result" else Share.assign_result()
			UI.draw_text(self, Loc.t("ИТОГ ЗАДАНИЯ" if mode() == "summary" else "РЕЗУЛЬТАТ УЧЕНИКА"), Vector2(x, p.position.y + 18), 22,
				UI.CYAN, true)
			_fit(Share.assign_head(res.get("from", ""), res.get("title", "")), Vector2(x, p.position.y + 52), w, 16, UI.WHITE)
			UI.draw_text(self, Share.result_summary(res["rows"]), Vector2(p.end.x - 28, p.position.y + 20), 20, UI.GOOD, true, 2)
			var bottom := p.end.y - ((150 if mode() == "summary" else 86) if UI.phone() else (138 if mode() == "summary" else 80))
			_result_rows(Rect2(x, p.position.y + 86, w, bottom - p.position.y - 86 - 26), res)
			if mode() == "summary":
				UI.draw_text_w(self, Loc.t("Код результата защищён: если поправить в нём цифры, игра его не примет."),
					Vector2(x, bottom - 22), w, 13, UI.GREY)
			elif str(res.get("version", "")) != "":
				UI.draw_text(self, Loc.t("Версия игры: %s" % res["version"]), Vector2(x, bottom - 22), 13, UI.GREY)
		"builder":
			UI.draw_text(self, Loc.t("ССЫЛКА-ЗАДАНИЕ"), Vector2(x, p.position.y + 16), 22, UI.CYAN, true)
			UI.draw_text_w(self, Loc.t("Отметь задания по порядку — ученик увидит только их, без обучения и замков."),
				Vector2(x, p.position.y + 52), w, 15, UI.WHITE)
			var seat_y: float = (pick_rects()[Share.job_ids().size()][1] as Rect2).position.y
			UI.draw_text(self, Loc.t("Кабинет посадки (примерки):"), Vector2(x, seat_y - 26), 15, UI.WHITE, true)
			var fr := field_rect()
			UI.draw_text_w(self, Loc.t("От кого (можно не писать):"), Vector2(x, fr.get_center().y - 10), fr.position.x - 8 - x, 15,
				UI.WHITE)                                   # E37.1 (game.py): не на поле
			var n: int = (ui.get("sel", []) as Array).size()
			var info: String = ui.get("err", "") if ui.get("err", "") != "" else (Loc.t("Выбрано: %d" % n) if n else "Ничего не выбрано")
			UI.draw_text_w(self, Loc.t(info), Vector2(fr.end.x + 24, fr.get_center().y - 10), p.end.x - 28 - (fr.end.x + 24), 15,
				UI.BAD if ui.get("err", "") != "" else (UI.GOOD if n else UI.GREY), true)


func _fit(s: String, pos: Vector2, width: float, size_: int, col: Color, bold: bool = false, lo: int = 0) -> void:
	var f: Array = UI.fit_text(s, width, size_, bold, lo)
	@warning_ignore("integer_division")
	UI.draw_text(self, f[0], Vector2(pos.x, pos.y + (size_ - int(f[1])) / 2), f[1], col, bold)


## Код крупно, группами по 6 знаков — чтобы переписать руками (_draw_code_block).
func _code_block(r: Rect2, text: String, size_: int = 17) -> void:
	var groups: Array = []
	for i in range(0, text.length(), 6):
		groups.append(text.substr(i, 6))
	var lines: Array = []
	var cur := ""
	for g: String in groups:
		var t := (cur + " " + g).strip_edges()
		if UI.text_width(t, size_, true) <= r.size.x and cur != "":
			cur = t
		elif cur == "":
			cur = g
		else:
			lines.append(cur)
			cur = g
	if cur != "":
		lines.append(cur)
	var y := r.position.y
	var lh := UI.line_height(size_, true)
	for ln: String in lines:
		if y + lh > r.end.y:
			break
		UI.draw_text(self, ln, Vector2(r.position.x, y), size_, UI.WHITE, true)
		y += lh + 3


## Строки итога: через 26, один столбец или два. Не помещаются и в два (26.12: 27 заданий и 9 примерок — до 36 строк,
## а места на 30–34) — ряды плотнее и буквы под их высоту: раньше лишние строки молча не рисовались (share_fit_check).
@warning_ignore("integer_division")
func _result_rows(r: Rect2, res: Dictionary) -> void:
	var rows: Array = res["rows"]
	var per := maxi(1, int(r.size.y / 26))
	var cols := 1 if rows.size() <= per else 2
	var step := 26.0
	var top_sz := 15
	if rows.size() > per * 2:
		per = (rows.size() + 1) / 2
		step = floorf(r.size.y / per)
		while top_sz > UI.small_size() and UI.line_height(top_sz) > step:
			top_sz -= 1
	var cw := int((r.size.x - 16 * (cols - 1)) / cols)
	for i in mini(rows.size(), per * cols):
		var row: Array = rows[i]
		var x := r.position.x + (i / per) * (cw + 16)
		var y := r.position.y + (i % per) * step
		var rs := Loc.t("ошибок %d · %s" % [int(row[2]), Share.fmt_secs(row[3])]) if row[1] else Loc.t("не сделано")
		var rsz := mini(top_sz, (14 if cols == 1 else 13) if row[1] else 13)
		var rw := UI.text_width(rs, rsz)              # E37.1 (game.py): название не заходит под «ошибок … · время»
		var nm := ("✔ " if row[1] else "○ ") + Share.item_label(row[0])
		var nw := minf(cw - (150 if cols == 1 else 96), cw - rw - 10)
		var lo := int(top_sz * 0.75)                  # поломка может кончиться на «…», но имя клиента видно всё (26.12)
		while lo > UI.small_size() and UI.text_width(nm.get_slice(" — ", 0) + " —…", lo) > nw:
			lo -= 1
		_fit(nm, Vector2(x, y), nw, top_sz, UI.GOOD if row[1] else UI.GREY, false, lo)
		UI.draw_text(self, rs, Vector2(x + cw, y + 1), rsz,
			(UI.WHITE if int(row[2]) == 0 else UI.AMBER) if row[1] else UI.DIM, false, 2)


## Номер отмеченной плитки — каким по счёту этот пункт увидит ученик (0 — не отмечена). В ссылке сначала ремонты, потом
## примерки (Share.assign_items), внутри — порядок отметок. Раньше был общий порядок отметок: примерка, отмеченная
## первой, показывала «1.», а у ученика стояла после ремонтов (аудит 26.12, KA4).
func pick_no(k: String) -> int:
	return Share.assign_items(Share._builder_assign(ui)).find(k) + 1


func _draw_pick(b: GameButton, r: Rect2) -> void:
	var k: String = b.get_meta("k")
	var no := pick_no(k)
	var on := no > 0
	UI.draw_text_w(b, ("%d." % no) if on else "○", Vector2(r.position.x + 10, r.get_center().y - 9), 27, 14,
		UI.GOOD if on else UI.DIM, true)              # 26.12: «27.» крупным текстом заходило на имя
	var j := Content.job_by_id(k)
	if UI.phone():
		var seat := j.is_empty()
		_pick_cell(b, Rect2(r.position.x + 38, r.position.y, r.size.x - 44, r.size.y),
			Share.item_label(k) if seat else Loc.t(j["client"]), "" if seat else Loc.t(j["title"]),
			UI.GREY if seat and not on else UI.WHITE)
	elif not j.is_empty():
		# 26.12: крупный текст — обе строки внутри карточки (раньше вторая ложилась на рамку); столбцов стало 4 — длинной
		# поломке буквы мельче, а не «…»
		var s := 14
		while s > 10 and UI.line_height(s) + UI.line_height(s - 2) > r.size.y:
			s -= 1
		var h1 := UI.line_height(s)
		var y1 := minf(3, floorf((r.size.y - h1 - UI.line_height(s - 2)) / 2.0))
		_fit_on(b, Loc.t(j["client"]), Vector2(r.position.x + 38, r.position.y + y1), r.size.x - 46, s, UI.WHITE)
		_fit_on(b, Loc.t(j["title"]), Vector2(r.position.x + 38, r.position.y + maxf(20, y1 + h1)), r.size.x - 46, s - 2, UI.GREY,
			UI.small_size(9))
	else:
		_fit_on(b, Share.item_label(k), Vector2(r.position.x + 38, r.get_center().y - 9), r.size.x - 46, 14,
			UI.WHITE if on else UI.GREY)


## Телефон: ячейка узкая, но высокая — имя и поломка с переносом, а не с «…» (26.12: столбцов стало 6). Кегль — самый
## крупный, при котором помещается и по высоте, и по ширине самого длинного слова.
static func _pick_cell(ci: CanvasItem, r: Rect2, head: String, sub: String, col: Color) -> void:
	var s := 14
	var lo := 10 if Settings.text_k() <= 1.0 else 8      # крупный текст: 8 × 1,3 — всё равно не мельче обычных 10
	var h1 := 0.0
	var h2 := 0.0
	while true:
		var l1 := UI.wrap_lines(head, r.size.x, s)
		var l2 := UI.wrap_lines(sub, r.size.x, s - 2) if sub != "" else PackedStringArray()
		h1 = l1.size() * (UI.line_height(s) + 1)
		h2 = l2.size() * (UI.line_height(s - 2) + 1)
		var ok := h1 + h2 <= r.size.y - 5
		for ln in l1:
			ok = ok and UI.text_width(ln, s) <= r.size.x
		for ln in l2:
			ok = ok and UI.text_width(ln, s - 2) <= r.size.x
		if ok or s <= lo:
			break
		s -= 1
	var y := roundf(r.get_center().y - (h1 + h2) / 2.0)
	UI.draw_wrapped(ci, head, Vector2(r.position.x, y), r.size.x, s, col, false, 1.0)
	if sub != "":
		UI.draw_wrapped(ci, sub, Vector2(r.position.x, y + h1), r.size.x, s - 2, UI.GREY, false, 1.0)


static func _fit_on(ci: CanvasItem, s: String, pos: Vector2, width: float, size_: int, col: Color, lo: int = 0) -> void:
	var f: Array = UI.fit_text(s, width, size_, false, lo)
	@warning_ignore("integer_division")
	UI.draw_text(ci, f[0], Vector2(pos.x, pos.y + (size_ - int(f[1])) / 2), f[1], col)


## Поле ввода окна (как в pygame: печать, Backspace, Ctrl+V — из буфера, Enter — «Применить»/«Показать код»).
## Свой узел, а не LineEdit: вставка идёт через Share.clip_get (в тестах — память, системный буфер не трогаем).
class ShareField extends Control:
	var dlg: ShareDialog
	var key: String = "text"
	var max_len: int = 8000
	var _t: float = 0.0

	func _init() -> void:
		focus_mode = Control.FOCUS_ALL
		mouse_filter = Control.MOUSE_FILTER_STOP
		mouse_default_cursor_shape = Control.CURSOR_IBEAM
		focus_entered.connect(_to_page)
		focus_exited.connect(_from_page)

	# Браузер (22.12, аудит, A1): клавиатура пришла на поле (↑, Tab) — печатать в поле страницы, его фокус — туда же.
	# На сенсорном экране без клавиатуры не трогаем: фокус поля страницы открыл бы экранную клавиатуру.
	func _to_page() -> void:
		if _wid != "" and _web() and (UI.kb_active or not UI.touch()):
			JavaScriptBridge.eval("wnbField.focus()", true)

	# Фокус ушёл на кнопку или задание (крестовина, LB и RB геймпада) — курсор из поля страницы тоже: опрос видел «курсор в
	# поле» и сразу возвращал фокус сюда, геймпадом с поля было не уйти (22.12, независимая проверка)
	func _from_page() -> void:
		if _wid != "" and _web():
			JavaScriptBridge.eval("wnbField.blur()", true)

	func value() -> String:
		return str(dlg.ui.get(key, ""))

	func set_value(v: String) -> void:
		dlg.ui[key] = v.substr(0, max_len)
		dlg.ui["err"] = ""
		queue_redraw()
		dlg.queue_redraw()

	## Подпись поля как пункт «Поле» в a11y_items game.py: что делать и напечатанное (raw).
	func name_now() -> void:
		var v := value()
		if v == _named:
			return
		_named = v
		var nm := "Поле кода: печатай или Ctrl+V, Enter — применить" if key == "text" else "Имя: печатай, Enter — скопировать"
		if UI.touch():                        # 1.12 (третья внешняя проверка, G3): сенсорный — без клавиш, кнопка словами
			nm = "Поле кода: печатай или вставь, потом кнопка ПРИМЕНИТЬ" if key == "text" else (
				"Имя: печатай, потом кнопка СКОПИРОВАТЬ ССЫЛКУ" if OS.has_feature("web")
				else "Имя: печатай, потом кнопка ПОКАЗАТЬ КОД ЗАДАНИЯ")
		accessibility_name = Loc.t(nm) + (". " + v if v != "" else "")

	var _named: String = ""

	func _process(dt: float) -> void:
		_t += dt
		name_now()
		Screen.redraw_on(self, [value(), has_focus() and UI.kb_active, -1 if _web() else int(_t * 2) % 2])   # мигает курсор
		if _web():
			_web_sync()

	# Браузер: поверх рамки — настоящее поле страницы (wnbField в web/shell.html): на телефоне по касанию открывается
	# экранная клавиатура, работает вставка долгим нажатием и Ctrl+V. Текст живёт в поле страницы, сюда — опросом.
	var _placed: Rect2 = Rect2()
	var _wid: String = ""

	func _web() -> bool:
		return OS.has_feature("web") and not Share.test_mode

	func _web_sync() -> void:
		if focus_mode == Control.FOCUS_NONE:        # поверх окна справка — поле страницы спрятать (как wnbText), текст — в ui
			if _wid != "":
				_poll()
				JavaScriptBridge.eval("wnbField.hide()", true)
				_wid = ""
			return
		var xf := get_viewport().get_final_transform() * get_global_transform_with_canvas()
		var r := xf * Rect2(Vector2.ZERO, size)
		if _wid == "" or not r.is_equal_approx(_placed):
			var first := _wid == ""
			_wid = "%s_%d" % [key, get_instance_id()]
			_placed = r
			# поле страницы забирает клавиатуру, только если фокус здесь (или играют мышью): после «СНЯТЬ ВСЁ» с клавиатуры
			# фокус остаётся на кнопке (22.12, аудит, A1)
			JavaScriptBridge.eval("wnbField.show(%s, %f, %f, %f, %f, %s, %d, %s, %f, %s)" % [JSON.stringify(_wid), r.position.x,
				r.position.y, r.size.x, r.size.y, JSON.stringify(value()), max_len,
				JSON.stringify(Loc.t("Код или ссылка") if key == "text" else Loc.t("Имя")), float(UI.fs(16)) * xf.get_scale().y,
				str(has_focus() or not UI.kb_active).to_lower()], true)
			if first:
				return
		var p := _poll()
		# курсор в поле страницы — пункт клавиатуры здесь: Tab, ↑ и ↓ (страница отдаёт их игре) ведут отсюда (A1)
		if p.get("foc", false) and (not has_focus() or A11y.kb_cur != self):
			A11y.focus_known(self)
			grab_focus()
			A11y.kb_cur = self
		# Не сразу, а в конце кадра, как после нажатия клавиши: сообщение окна и его новый пункт звучат одной фразой. Прямо
		# отсюда «Код не распознан…» обрывало название поля в следующем кадре (22.12, независимая проверка)
		if int(p.get("esc", 0)) > 0:
			Nav.back.call_deferred()
		elif int(p.get("enter", 0)) > 0:
			dlg.action.call_deferred("apply" if key == "text" else "make")

	# Что в поле страницы: {v, enter, esc, foc}; текст — сразу в ui. {} — страница не ответила.
	func _poll() -> Dictionary:
		var p: Variant = JSON.parse_string(str(JavaScriptBridge.eval("wnbField.poll()", true)))
		if not p is Dictionary:
			return {}
		var v := str(p.get("v", ""))
		for z: String in Share.ZW:
			v = v.replace(z, "")
		if v != value():
			set_value(v)
		return p

	func _exit_tree() -> void:
		if _wid != "":
			JavaScriptBridge.eval("wnbField.hide()", true)

	func _gui_input(e: InputEvent) -> void:
		if e is InputEventMouseButton and e.pressed:
			grab_focus()
			accept_event()
			return
		if not (e is InputEventKey and e.pressed):
			return
		var k := e as InputEventKey
		if k.keycode == KEY_V and (k.ctrl_pressed or k.meta_pressed):
			set_value(value() + Share.clip_get().strip_edges())
		elif k.keycode == KEY_BACKSPACE:
			set_value(value().substr(0, maxi(0, value().length() - 1)))
		elif k.keycode == KEY_ENTER or k.keycode == KEY_KP_ENTER:
			dlg.action("apply" if key == "text" else "make")
		elif k.keycode == KEY_ESCAPE:
			return                              # Esc — окну (Nav)
		elif k.unicode >= 32 and not k.ctrl_pressed and not k.alt_pressed:
			var ch := char(k.unicode)
			if Share._printable(ch) and not ch in Share.ZW:
				set_value(value() + ch)
		else:
			return
		accept_event()

	func _draw() -> void:
		var r := Rect2(Vector2.ZERO, size)
		UI.draw_round_rect(self, r, Color8(12, 12, 18), UI.CYAN, 2, 8)
		var text := value()
		var ph := "" if OS.has_feature("web") else ("Ctrl+V — вставить" if key == "text" else "Имя учителя")
		var lh := UI.line_height(16)
		if _web():
			pass                                    # текст рисует поле страницы поверх рамки
		elif text == "" and ph != "":
			UI.draw_text(self, Loc.t(ph), Vector2(10, r.get_center().y - floorf(lh / 2)), 16, UI.DIM)
		else:
			var s := text + ("|" if int(_t * 2) % 2 == 0 else " ")
			while s.length() > 1 and UI.text_width(s, 16) > r.size.x - 20:   # длинный код — видно конец
				s = s.substr(1)
			UI.draw_text(self, s, Vector2(10, r.get_center().y - floorf(lh / 2)), 16, UI.WHITE)
		if has_focus() and UI.kb_active:
			UI.draw_round_rect(self, r.grow(4), Color(0, 0, 0, 0), UI.WHITE, 2, 10)
