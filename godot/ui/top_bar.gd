class_name TopBar
extends Control
## Шапка экрана (_topbar в game.py): тёмная полоса 54 px с янтарной линией, заголовок (и вторая строка — модель
## коляски), справа «КОЛЁСА И КОСТИ». Значки (назад, флажок, язык, шестерёнка) — Chrome.add().

var title: String = ""
var sub: String = ""
var brand: bool = true                    # «КОЛЁСА И КОСТИ» справа (нет — когда место занято кнопкой)
var right_edge: float = UI.W - 170        # правый край заголовка/бренда
var left: float = 56                      # после «◂ назад» (8 + 38 + 10)
var text_rects: Array[Rect2] = []         # где нарисованы название, вторая строка и бренд (проверка значка «без звука»)
var brand_rect: Rect2 = Rect2()            # «КОЛЁСА И КОСТИ» (пусто — бренда нет): плашка сообщений его не закрывает


static func make(title_ru: String, sub_ru: String = "", back: bool = true) -> TopBar:
	var b := TopBar.new()
	b.title = title_ru
	b.sub = sub_ru
	b.left = 56 if back else 24
	if UI.phone():                         # телефон: значки шапки 56×56 (IconButton) — заголовок между ними
		b.left = 68 if back else 24
		b.right_edge = UI.W - 204
	b.name = "TopBar"
	return b


func _init() -> void:
	position = Vector2.ZERO
	size = Vector2(UI.W, 55)
	mouse_filter = Control.MOUSE_FILTER_STOP


func _draw() -> void:
	draw_rect(Rect2(0, 0, UI.W, 54), UI.BAR)
	draw_line(Vector2(0, 54.5), Vector2(UI.W, 54.5), UI.AMBER, 1.0)
	var right := right_edge
	text_rects.clear()
	brand_rect = Rect2()
	if brand:
		var b := Loc.t("КОЛЁСА И КОСТИ")
		var was := UI.cap_whole(self, "", Vector2.ZERO)     # клавиша T: название игры в каждой шапке не читаем (как game.py)
		brand_rect = UI.draw_text(self, b, Vector2(right, 16), 18, UI.GHOST, true, 2)
		UI.cap_on = was
		text_rects.append(brand_rect)
		right -= UI.text_width(b, 18, true) + 16
	var x0 := left
	var tt := Loc.t(title)
	if title == "" and sub == "":              # экран задания на компьютере (29.11): название — над портретом
		return
	if sub != "":
		var ts := 15
		var ss := 10
		for pair: Array in [[20, 14], [18, 13], [17, 12], [16, 11], [15, 10]]:
			ts = pair[0]
			ss = pair[1]
			if UI.line_height(ts, true) + UI.line_height(ss) + 1 <= 50:
				break
		var th := UI.line_height(ts, true)
		var sh := UI.line_height(ss)
		var y: float = maxf(1, floorf((54 - th - sh - 1) / 2.0))
		_fit(tt, Vector2(x0, y), right - x0, ts, UI.AMBER, true)
		_fit(Loc.t(sub), Vector2(x0, y + th + 1), right - x0, ss, UI.GHOST, false)
	else:
		_fit(tt, Vector2(x0, 15), right - x0, 22, UI.AMBER, true)


## Правый край текста названия и модели (что длиннее) — как их рисует _draw (зона сообщений экрана задания, 30.11).
func title_right() -> float:
	if title == "" and sub == "":
		return left
	var right := right_edge
	if brand:
		right -= UI.text_width(Loc.t("КОЛЁСА И КОСТИ"), 18, true) + 16
	var tt := Loc.t(title)
	if sub != "":
		var ts := 15
		var ss := 10
		for pair: Array in [[20, 14], [18, 13], [17, 12], [16, 11], [15, 10]]:
			ts = pair[0]
			ss = pair[1]
			if UI.line_height(ts, true) + UI.line_height(ss) + 1 <= 50:
				break
		var ft: Array = UI.fit_text(tt, right - left, ts, true)
		var fs_: Array = UI.fit_text(Loc.t(sub), right - left, ss)
		return left + maxf(UI.text_width(ft[0], ft[1], true), UI.text_width(fs_[0], fs_[1]))
	var f: Array = UI.fit_text(tt, right - left, 22, true)
	return left + UI.text_width(f[0], f[1], true)


func _fit(text: String, pos: Vector2, width: float, size: int, color: Color, bold: bool) -> void:
	var f: Array = UI.fit_text(text, width, size, bold)
	var sz: int = f[1]
	text_rects.append(UI.draw_text(self, f[0], Vector2(pos.x, pos.y + floorf((size - sz) / 2.0)), sz, color, bold))
