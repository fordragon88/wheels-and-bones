class_name FeedbackDialog
extends Control
## Окно замечания (_draw_dispute_panel/send_dispute в game.py): «СООБЩИТЬ О НЕТОЧНОСТИ» (флажок ⚑, kind general) или
## «Я НЕ СОГЛАСЕН С ИГРОЙ» (после засчитанной ошибки: что ожидала игра, что выбрал игрок, подсказка игры). Причина —
## одна из списка, комментарий — поле ввода (TextEdit, до 600 знаков), «ОТМЕНА» / «ОТПРАВИТЬ». Отправка — Feedback.

signal closed(sent: bool, online: bool)

const P0 := Rect2(UI.W / 2.0 - 340, UI.H / 2.0 - 274, 680, 548)
const PP := Rect2(UI.W / 2.0 - 520, 8, 1040, 704)   # телефонный режим: шире, причины в два столбца по 56
var P: Rect2:
	get:
		return PP if UI.phone() else P0
const WHERE := {"hub": "Мастерская", "garage": "Гараж", "guild": "Гильдия", "seating": "Кабинет посадки",
	"title": "Титул", "intro": "Вступление"}

var d: Dictionary = {}
var shot: Image
var reason: int = 0
var text: TextEdit
var _reason_btns: Array[GameButton] = []
var _send: GameButton


static func make(dispute: Dictionary, img: Image = null) -> FeedbackDialog:
	var f := FeedbackDialog.new()
	f.d = dispute
	f.shot = img
	return f


func _init() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	name = "Feedback"


func general() -> bool:
	return d.get("kind", "general") == "general"


func reasons() -> Array:
	return Content.consts.get("feedback_reasons" if general() else "dispute_reasons", [])


## Строки шапки «Я не согласен»: [текст, размер, цвет, макс. строк] и сдвиг окна вниз.
func _head() -> Array:
	var rows: Array = []
	if d.get("expected", "") != "" or d.get("got", "") != "":
		rows.append([Loc.t("Игра ожидала: " + d["expected"]), 14, UI.GOOD, 2])
		rows.append([Loc.t("Ты выбрал: " + d["got"]), 14, UI.BAD, 2])
	rows.append([Loc.t("Подсказка игры: " + d.get("msg", "")), 13, UI.GREY, 4])
	var h := 0.0
	for r: Array in rows:
		h += mini(r[3], UI.wrap_lines(r[0], P.size.x - 56, r[1]).size()) * (UI.line_height(r[1]) + 2) + 2
	return [rows, 0.0 if general() else clampf(58 + h - 150, 0, 80)]


func _reason_rect(i: int) -> Rect2:
	var n := reasons().size()
	var dy: float = _head()[1]
	if UI.phone():
		var cw := (P.size.x - 56 - 12) / 2.0
		@warning_ignore("integer_division")
		return Rect2(P.position.x + 28 + (i % 2) * (cw + 12), P.position.y + 182 + dy + (i / 2) * 64, cw, 56)
	var step := (42 if n <= 3 else 34) - (6 if dy > 40 else 0)
	return Rect2(P.position.x + 28, P.position.y + 182 + dy + i * step, P.size.x - 56, step - 6)


func _text_rect() -> Rect2:
	var dy: float = _head()[1]
	if UI.phone():                               # телефон: окно выше — поле для текста крупнее
		return Rect2(P.position.x + 28, P.position.y + 340 + dy, P.size.x - 56, 150 - dy)
	return Rect2(P.position.x + 28, P.position.y + 340 + dy - (18 if dy > 40 else 0), P.size.x - 56, 78 - (12 if dy > 40 else 0))


func _ready() -> void:
	for i in reasons().size():
		var b := GameButton.make(_reason_rect(i), "", UI.CYAN)
		b.name = "Reason_%d" % i
		b.plain = false
		b.on_draw = _draw_reason
		b.redraw_sig = func() -> int: return reason            # ◉ у выбранной причины
		b.set_meta("i", i)
		b.pressed.connect(func() -> void:
			reason = i
			Audio.sfx("tick")
			_update()
			A11y.say_state(b))                 # «…, выбрано»: фокус остался на месте (22.12, аудит, A4)
		add_child(b)
		_reason_btns.append(b)
	text = TextEdit.new()
	text.name = "Comment"
	var tr := _text_rect()
	text.position = tr.position
	text.size = tr.size
	text.wrap_mode = TextEdit.LINE_WRAPPING_BOUNDARY
	text.add_theme_font_override("font", UI.font())
	text.add_theme_font_size_override("font_size", UI.fs(15))
	text.add_theme_color_override("font_color", UI.WHITE)
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color8(12, 12, 18)
	sb.border_color = UI.DIM
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(8)
	sb.set_content_margin_all(8)
	for s: String in ["normal", "focus", "read_only"]:
		text.add_theme_stylebox_override(s, sb)
	text.accessibility_description = Loc.t("Опиши, что не так и как правильно" if general() else "Как правильно, по-твоему? (можно не писать)")
	text.set_meta("a11y_group", "Комментарий")
	# как handle_dispute_event в game.py: только печатные знаки (без переводов строки, табуляций и невидимых
	# U+200B–U+200D, U+2060, U+FEFF), не больше 600; Enter в поле — «ОТПРАВИТЬ» (TextEdit сам вставил бы перевод строки)
	text.text_changed.connect(func() -> void:
		var clean := _printable(text.text).substr(0, 600)
		if clean != text.text:
			var col := text.get_caret_column()
			text.text = clean
			text.set_caret_column(mini(col, clean.length()))
		_text_name())
	text.gui_input.connect(func(e: InputEvent) -> void:
		if e is InputEventKey and e.pressed and (e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER):
			text.accept_event()
			if e.alt_pressed:                  # Alt+Enter — весь экран, как в game.py (не «отправить»)
				Nav._fullscreen_key(e)
			elif not e.echo:
				send())
	add_child(text)
	var bh := 56 if UI.phone() else 44
	var by := P.end.y - (72 if UI.phone() else 62)
	var cancel := GameButton.make(Rect2(P.position.x + 28, by, 160, bh), "ОТМЕНА", UI.GREY)
	cancel.name = "Cancel"
	cancel.pressed.connect(close)
	add_child(cancel)
	_send = GameButton.make(Rect2(P.end.x - 228, by, 200, bh), "ОТПРАВИТЬ", UI.GOOD)
	_send.name = "Send"
	_send.pressed.connect(send)
	add_child(_send)
	accessibility_name = Loc.t("СООБЩИТЬ О НЕТОЧНОСТИ" if general() else "Я НЕ СОГЛАСЕН С ИГРОЙ")
	_update()
	UI.focus_later(_reason_btns[0] if not _reason_btns.is_empty() else text)


static func _printable(s: String) -> String:
	var out := ""
	for i in s.length():
		var c := s.unicode_at(i)
		if c < 0x20 or (c >= 0x7F and c < 0xA0) or c in [0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF, 0x2028, 0x2029]:
			continue
		out += char(c)
	return out


func first_focus() -> Control:
	return _reason_btns[0] if not _reason_btns.is_empty() else text


## Список клавиатуры как a11y_items game.py в окне замечания: причины, комментарий, «Отправить», «Отмена».
func kb_order(items: Array) -> Array:
	var out := A11y.order_groups(items, ["Причина", "Комментарий"])
	var send_i := out.find(_send)
	var cancel := get_node_or_null("Cancel")
	if send_i >= 0 and cancel in out:
		out.erase(_send)
		out.insert(out.find(cancel), _send)
	return out


## Подпись поля: «Комментарий: печатай текст, Enter — отправить» и напечатанное (как raw-пункт game.py).
func _process(_dt: float) -> void:
	if web_text():
		_web_text_sync()
	if text != null and text.text != _named:      # текст поставили кодом (без text_changed) — подпись поля заново
		_text_name()


# Браузер на сенсорном экране (телефон, планшет): поле Godot экранную клавиатуру не вызывает — поверх рамки поля
# настоящее <textarea> страницы (wnbText в web/shell.html), как wnbText/_touch_text в game.py (обзор 26.11, E6).
# Текст живёт в поле страницы, сюда — опросом (только печатные знаки, переводы строки → пробел, до 600). Поле
# страницы прячется, когда поверх окна справка F1 или настройки, и при закрытии окна (_exit_tree).
var _wt_key: String = ""
var _wt_rect: Rect2 = Rect2()
var _wt_shown: bool = false


## Поле страницы вместо TextEdit: браузер с сенсорным экраном (в проверках — и «-- --web-text» без браузера).
static func web_text() -> bool:
	return (OS.has_feature("web") and UI.touch() and not Share.test_mode) or _wt_force


static var _wt_force: bool = false             # тесты: путь поля страницы без браузера (JavaScriptBridge — пусто)


func _web_text_show() -> bool:
	return Nav.help == null and Nav.settings == null and is_visible_in_tree()


func _web_text_sync() -> void:
	if not _web_text_show():
		if _wt_shown:
			_wt_shown = false
			JavaScriptBridge.eval("window.wnbText && wnbText.hide()", true)
		return
	var xf := get_viewport().get_final_transform() * text.get_global_transform_with_canvas()
	var r := xf * Rect2(Vector2.ZERO, text.size)
	if _wt_key == "" or not _wt_shown or not r.is_equal_approx(_wt_rect):
		if _wt_key == "":
			_wt_key = "fb_%d" % get_instance_id()
		_wt_rect = r
		_wt_shown = true
		JavaScriptBridge.eval("wnbText.show(%s, %f, %f, %f, %f, %s, %d, %s, %f)" % [JSON.stringify(_wt_key),
			r.position.x, r.position.y, r.size.x, r.size.y, JSON.stringify(text.text), 600,
			JSON.stringify(text.accessibility_description), float(UI.fs(15)) * xf.get_scale().y], true)
	var v: Variant = JavaScriptBridge.eval("wnbText.poll()", true)
	if v != null:
		set_web_text(str(v))


## Текст из поля страницы → поле окна (тем же фильтром, что набор с клавиатуры: печатные знаки, до 600).
func set_web_text(raw: String) -> void:
	var clean := _printable(raw.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")).substr(0, 600)
	if clean != text.text:
		text.text = clean
		_text_name()


func _exit_tree() -> void:
	if _wt_key != "":
		JavaScriptBridge.eval("window.wnbText && wnbText.close()", true)


var _named: String = ""


func _text_name() -> void:
	_named = text.text
	var t := text.text.strip_edges()
	text.accessibility_name = Loc.t("Комментарий: печатай текст, потом кнопка ОТПРАВИТЬ" if UI.touch()   # 1.12 (G3)
		else "Комментарий: печатай текст, Enter — отправить") + (". " + text.text if t != "" else "")


func _update() -> void:
	var rs := reasons()
	for b in _reason_btns:
		var i: int = b.get_meta("i")
		b.active = i == reason
		b.accessibility_name = Loc.t(rs[i]) + (", " + Loc.t("выбрано") if i == reason else "")
		b.set_meta("a11y_group", "Причина")
		b.queue_redraw()
	_text_name()


func _gui_input(e: InputEvent) -> void:
	if e is InputEventMouseButton and e.pressed and e.button_index == MOUSE_BUTTON_LEFT and not P.has_point(e.position):
		close()                                   # щелчок мимо окна — закрыть (как в game.py; колёсико — нет)
	accept_event()


func _unhandled_key_input(e: InputEvent) -> void:
	if e is InputEventKey and e.pressed and (e.keycode == KEY_ENTER or e.keycode == KEY_KP_ENTER) \
			and not e.alt_pressed and not e.echo and get_viewport().gui_get_focus_owner() == text:
		send()
		get_viewport().set_input_as_handled()


var _done := false                              # окно уже закрыто (второе нажатие в том же кадре — мимо)


func close() -> void:
	if _done:
		return
	_done = true
	Audio.sfx("tick")
	closed.emit(false, false)
	queue_free()


## Запись как в send_dispute: время, язык, задание, фаза, шаг, вид, ожидала/выбрал, подсказка игры, причина, комментарий.
func entry() -> Dictionary:
	return {"time": Time.get_datetime_string_from_system(false, false), "lang": Loc.code, "job": d.get("job", ""),
		"title": d.get("title", ""), "phase": d.get("phase", ""), "step": d.get("step", ""), "kind": d.get("kind", "general"),
		"expected": d.get("expected", ""), "got": d.get("got", ""), "game_message": d.get("msg", ""),
		"reason": reasons()[reason], "comment": text.text.strip_edges(), "scene": d.get("scene", "job")}


func send() -> void:
	if _done:                                   # двойное «Отправить» в одном кадре — одно замечание, не два
		return
	_done = true
	if _wt_key != "":                             # последние буквы из поля страницы — до отправки
		var v: Variant = JavaScriptBridge.eval("wnbText.poll()", true)
		if v != null:
			set_web_text(str(v))
	var online := Feedback.send(Feedback.payload(entry()), shot)
	Audio.sfx("ok")
	closed.emit(true, online)
	queue_free()


func _draw() -> void:
	draw_rect(Rect2(0, 0, UI.W, UI.H), Color8(8, 8, 12, 160))
	UI.draw_round_rect(self, P, Color8(20, 18, 28), UI.PURPLE, 2, 14)
	UI.draw_text(self, Loc.t("СООБЩИТЬ О НЕТОЧНОСТИ" if general() else "Я НЕ СОГЛАСЕН С ИГРОЙ"),
		P.position + Vector2(28, 20), 22, UI.PURPLE, true)
	var y := P.position.y + 58
	if general():
		var where: String = d.get("title", "") if d.get("title", "") != "" else WHERE.get(d.get("scene", ""), d.get("scene", ""))
		UI.draw_text(self, Loc.t("Где: " + where), Vector2(P.position.x + 28, y), 15, UI.CYAN)
		y += 24
		if d.get("step", "") != "":
			y = UI.draw_wrapped(self, Loc.t("Шаг: " + d["step"]), Vector2(P.position.x + 28, y), P.size.x - 56, 14, UI.GREY,
				false, 2, -1, 2)
		UI.draw_text(self, Loc.t("Снимок экрана приложится сам — опиши, что не так."),
			Vector2(P.position.x + 28, maxf(y, P.position.y + 110)), 14, UI.GREY)
	else:
		for r: Array in _head()[0]:
			y = UI.draw_wrapped(self, r[0], Vector2(P.position.x + 28, y), P.size.x - 56, r[1], r[2], false, 2, -1, r[3]) + 2
	UI.draw_text(self, Loc.t("Что не так?" if general() else "Почему не согласен?"),
		Vector2(P.position.x + 28, _reason_rect(0).position.y - 26), 15, UI.WHITE, true)
	var tr := _text_rect()
	UI.draw_text(self, Loc.t("Опиши, что не так и как правильно" if general() else "Как правильно, по-твоему? (можно не писать)"),
		tr.position - Vector2(0, 22), 14, UI.GREY)


func _draw_reason(b: GameButton, r: Rect2) -> void:
	var i: int = b.get_meta("i")
	var lbl := ("◉  " if i == reason else "○  ") + Loc.t(reasons()[i])
	var pos := Vector2(r.position.x + 14, r.get_center().y - floorf(UI.line_height(16) / 2.0))
	if UI.phone():                               # два столбца по 486: длинная причина — мельче, в ширину кнопки (E23)
		UI.draw_text_w(b, lbl, pos, r.size.x - 28, 16, UI.WHITE)
	else:
		UI.draw_text(b, lbl, pos, 16, UI.WHITE)
