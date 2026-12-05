class_name Toast
extends Control
## Сообщение сверху (flash/_draw_toast в game.py): в полосе шапки, выпрыгивает сверху (0,3 с), держится время
## чтения (~14 знаков/с + запас); sticky — итог хода в задании: держится, пока игрок что-нибудь не нажмёт.
## Текст хранится по-русски и переводится при рисовании (смена языка — сразу). Ширина — по тексту (28.11), по центру,
## в полосе без кнопок шапки (band).

var text: String = ""
var color: Color = UI.WHITE
var timer: float = 0.0
var sticky: bool = false
var t0: float = 0.0
var t: float = 0.0
var bounds: Vector2 = Vector2(54, 164)     # левый край, запас справа (значки)
var label: Label                           # невидимая надпись — живая область для чтеца экрана
var note: String = ""                      # итог шага ремонта (сноска шага, по-русски), если сообщение — он
var on_screen := false                     # true — итог шага ремонта: рисует экран задания (над коляской, в карточке
                                           # или полосе инструмента), не шапка (28.11)
var shown_n := 0                           # номер показа (show_msg): то же сообщение, показанное снова, — новая раскладка
var _lay_key: Array = []                   # экран задания (05.12, H3): раскладка, посчитанная при показе, и её ключ
var _lay: Array = []


func _init() -> void:
	size = Vector2(UI.W, 60)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	label = Label.new()
	label.modulate = Color(1, 1, 1, 0)
	label.accessibility_live = AccessibilityServer.AccessibilityLiveMode.LIVE_OFF   # говорит Speech (один голос)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(label)


func show_msg(msg: String, col: Color, secs: float, is_sticky: bool) -> void:
	text = msg
	color = col
	timer = maxf(secs, 2.5 + 0.07 * Loc.t(msg).length())
	sticky = is_sticky
	on_screen = false
	note = ""
	t0 = t
	shown_n += 1
	label.text = Loc.t(msg)
	queue_redraw()


## Игрок что-то нажал — итог прошлого хода уходит.
func on_input() -> void:
	if sticky:
		sticky = false
		timer = minf(timer, 0.3)


func active() -> bool:
	return timer > 0.0 and text != ""


## Сообщение в шапке (не итог шага, который рисует экран задания).
func in_header() -> bool:
	return active() and not on_screen


## Итог шага ремонта показан (экран задания рисует его сам): держится, как итог хода в шапке, — до нажатия.
func note_on() -> bool:
	return active() and on_screen


func _process(dt: float) -> void:
	t += dt
	if timer > 0.0 and not sticky:
		timer -= dt
	# въезжает 0,3 с, потом стоит до конца — перерисовка только при изменении
	# RU/EN — заново; Nav.current (30.11, аудит, Б9): кнопки шапки — нового экрана, даже если bounds те же
	Screen.redraw_on(self, [in_header(), text, color, bounds, minf(t - t0, 0.35) if active() else 0.0, Loc.code,
		Nav.current.get_instance_id() if Nav.current != null else 0, zone() if active() else []])


const PAD := 15.0                          # поля плашки слева и справа (28.11: ширина — по тексту)
const GAP := 6.0                           # от кнопок шапки


## Свободные отрезки полосы шапки: от bounds экрана, без кнопок шапки (верх 56) нынешнего экрана (28.11, владелец:
## плашка закрывала кнопку звука и другие).
func segments() -> Array:
	var x0 := bounds.x
	var x1 := UI.W - 8 - bounds.y
	var cuts: Array = []
	var scr: Node = Nav.current
	if scr != null:
		for c: Node in scr.find_children("*", "BaseButton", true, false):
			var b := c as Control
			if b == null or not b.is_visible_in_tree():
				continue
			var r := b.get_global_rect()
			if r.position.y < 56 and r.end.y > 0:
				cuts.append([r.position.x - GAP, r.end.x + GAP])
	cuts.sort_custom(func(a: Array, b: Array) -> bool: return a[0] < b[0])
	var segs: Array = []
	var cur := x0
	for ct: Array in cuts:
		if ct[1] <= cur or ct[0] >= x1:
			continue
		if ct[0] > cur:
			segs.append(Vector2(cur, minf(ct[0], x1)))
		cur = maxf(cur, ct[1])
	if cur < x1:
		segs.append(Vector2(cur, x1))
	return segs if not segs.is_empty() else [Vector2(x0, x1)]


## Название игры «КОЛЁСА И КОСТИ» в шапке нынешнего экрана (пусто — нет).
func brand_rect() -> Rect2:
	var scr: Node = Nav.current
	if scr != null:
		for c: Node in scr.find_children("TopBar", "TopBar", true, false):
			var tb := c as TopBar
			if tb.is_visible_in_tree() and tb.brand and tb.brand_rect.has_area():
				return Rect2(tb.brand_rect.position + tb.get_global_transform().origin, tb.brand_rect.size)
	return Rect2()


## Раскладка текста в отрезке: [кегль, строки, высота строки, помещается ли в высоту 50, поля по высоте (8; 4 —
## 29.11: только когда иначе не помещается — две строки кеглем 11 крупного «лёгкого» шрифта выше 50 на 4 px)].
func _fit(msg: String, w: float) -> Array:
	var tsz := 11
	var lines: PackedStringArray = []
	var lh := 0.0
	for s: int in [16, 15, 14, 13, 12, 11]:
		tsz = s
		lines = UI.wrap_lines(msg, w - 2 * PAD, s)
		lh = UI.line_height(s) + 1
		if 8 + lines.size() * lh <= 50:
			break
	if 8 + lines.size() * lh > 50 and 4 + lines.size() * lh <= 50:
		return [tsz, lines, lh, true, 4.0]
	return [tsz, lines, lh, 8 + lines.size() * lh <= 50, 8.0]


## Полоса для плашки (28.11, владелец: не закрывать кнопки шапки — никогда; название игры — пока текст помещается
## левее него): зона А — свободный отрезок левее названия игры (−8); помещается текст там тем же кеглем, что и во всю
## полосу, — плашка в зоне А; иначе — по всей полосе до кнопок (поверх названия; over_brand = true).
## Возврат: [левый, правый край, поверх ли названия].
func band(msg: String = "") -> Array:
	var segs := segments()
	var full: Vector2 = segs[0]
	for sg: Vector2 in segs:                    # полоса целиком — отрезок с серединой экрана, иначе самый широкий
		if sg.x <= UI.W / 2.0 and UI.W / 2.0 <= sg.y:
			full = sg
			break
		if sg.y - sg.x > full.y - full.x:
			full = sg
	var br := brand_rect()
	if not br.has_area():
		return [full.x, full.y, false]
	var za := Vector2(-1, -1)                    # зона А: самый правый отрезок левее названия
	for sg: Vector2 in segs:
		var e := minf(sg.y, br.position.x - 8)
		if e - sg.x > 2 * PAD + 20 and (za.x < 0 or sg.x > za.x):
			za = Vector2(sg.x, e)
	if za.x < 0:
		return [full.x, full.y, true]
	var m := Loc.t(msg)
	var fa := _fit(m, za.y - za.x)
	var ff := _fit(m, full.y - full.x)
	if bool(fa[3]) and int(fa[0]) >= int(ff[0]):
		return [za.x, za.y, false]
	return [full.x, full.y, full.y > br.position.x - 8]


## Экран задания (компьютер и телефон, Гильдия; 30.11, владелец: «от названия коляски до флага отдать под это
## сообщение»): названия игры в шапке нет. Зона — от правого края текста названия/модели + 12 до первой кнопки справа
## − 6. Сначала — в зоне, по тексту, по центру экрана (05.12; не входит по центру — ближе к центру внутри зоны), кегль
## 16 → 13, до 2 строк; не входит — поверх названия ЦЕЛИКОМ:
## от «назад» + 6 до той же кнопки, кегль — как для полной полосы (_fit 16 → 11), высота — вся шапка (y 1…53), чтобы
## не было обрубков названия. Возврат zone(): [левый край зоны, правый край зоны, левый край «поверх», правый край
## названия] или [] — экран без такой шапки.
const ZONE_GAP_TITLE := 12.0


func zone() -> Array:
	var scr: Node = Nav.current
	if scr == null or not scr.has_method("msg_zone") or not scr.msg_zone():
		return []
	var bar: TopBar = null
	for c: Node in scr.find_children("TopBar", "TopBar", true, false):
		bar = c as TopBar
	if bar == null:
		return []
	var back_r := 0.0
	var x1 := UI.W - 8.0
	for c: Node in scr.find_children("*", "BaseButton", true, false):
		var b := c as Control
		if b == null or not b.is_visible_in_tree():
			continue
		var r := b.get_global_rect()
		if r.position.y >= 56 or r.end.y <= 0:
			continue
		if r.end.x <= bar.left + 1:                 # «назад»
			back_r = maxf(back_r, r.end.x)
		else:
			x1 = minf(x1, r.position.x - GAP)
	var tr := bar.title_right() + bar.get_global_transform().origin.x
	return [tr + ZONE_GAP_TITLE, x1, back_r + GAP, tr]


## Раскладка в шапке экрана задания (30.11, правило координатора: «вмещалось и было максимально читабельным»). Размер
## — в настоящих пикселях холста (px = кегль × множитель текста × 1,08 у «лёгкого» шрифта): P_MAX = px кегля 16, P2 —
## наибольший px, при котором две строки (высота строки шрифта, без добавки) с полями 3 входят в 52 (y 1…53), P_OK =
## max(15, min(px кегля ok_base (13; 30.11 — было 14), P2)), P_MIN = max(13, min(px кегля 11, P2)). Попытки (первая, что влезла целиком):
## а — в зоне, 1 строка, P_MAX → P_OK; б — в зоне, 2 строки, P2 → P_OK; в — поверх названия, 1 строка P_MAX → P_OK,
## потом 2 строки P2 → P_OK; г — поверх, 2 строки, ниже P_OK → P_MIN; д — поверх, 2 строки, ниже P_MIN → 11 px (за
## шапку плашка не выходит никогда; «е» — не вошло и при 11 px: вторая строка обрезана с «…», чтец — полностью).
## В зоне — по тексту, середина плашки на UI.W / 2 (05.12, владелец: «по центру, а не справа»); не помещается в зону
## по центру — сдвинута ровно настолько, чтобы войти (левый край не левее x0, правый не правее x1); поверх — от
## «назад» до кнопок (название закрыто целиком), y 1…53.
## Возврат: [прямоугольник, кегль (дробный — px / множитель), строки, высота строки, поверх названия, шаг, px].
const ZPAD_V := 3.0
const ZONE_H := 52.0
const ZONE_FLOOR_PX := 11                    # жёсткое дно шага д, настоящих px (компьютер и телефон)


static func _k() -> float:
	return Settings.text_k() * (1.08 if Settings.easy_font() else 1.0)


## Пределы в px: [P_MAX, P2, P_OK, P_MIN].
static func zone_px(ok_base: float = 13.0) -> Array:
	var k := _k()
	var pmax := UI.fs(16)
	var p2 := 10
	for p in range(10, 60):
		if 2 * UI.px_height(p) + 2 * ZPAD_V <= ZONE_H:
			p2 = p
	p2 = mini(pmax, p2)
	var pok := maxi(15, mini(UI.fs(ok_base), p2))
	var pmin := maxi(13, mini(UI.fs(11), p2))
	pok = mini(pok, pmax)
	pmin = mini(pmin, pok)
	return [pmax, p2, pok, pmin, k]


func zone_layout(msg: String, zn: Array, ok_base: float = 13.0) -> Array:
	var lim := zone_px(ok_base)
	var pmax: int = lim[0]
	var p2: int = lim[1]
	var pok: int = lim[2]
	var pmin: int = lim[3]
	var k: float = lim[4]
	var x0: float = zn[0]
	var x1: float = zn[1]
	var fx0: float = zn[2]
	# [шаг, левый край области, строк не больше, px от, px до]
	var tries: Array = [["а", x0, 1, pmax, pok], ["б", x0, 2, p2, pok], ["в", fx0, 1, pmax, pok], ["в", fx0, 2, p2, pok],
		["г", fx0, 2, pok - 1, pmin]]
	for tr: Array in tries:
		var left: float = tr[1]
		var w := x1 - left - 2 * PAD
		if w < 20:
			continue
		for p in range(int(tr[3]), int(tr[4]) - 1, -1):
			var sz := p / k                          # кегль, при котором UI.fs даёт p
			var ls := UI.wrap_lines(msg, w, sz)
			var lh := UI.line_height(sz)
			if ls.size() > int(tr[2]) or ls.size() * lh + 2 * ZPAD_V > ZONE_H:
				continue
			var ok := true
			var tw := 0.0
			for ln in ls:
				tw = maxf(tw, UI.text_width(ln, sz))
				ok = ok and UI.text_width(ln, sz) <= w + 0.5
			if not ok:
				continue
			var over := left < x0
			var pw := (x1 - fx0) if over else minf(x1 - x0, ceilf(tw + 2 * PAD))
			var h := maxf(46.0, ls.size() * lh + 2 * ZPAD_V)
			var px0 := x1 - pw                       # поверх: от «назад» до кнопок
			if not over:                             # 05.12 (владелец): в зоне — по центру экрана; не входит — ближе к
				px0 = clampf(floorf(UI.W / 2.0 - pw / 2.0), x0, x1 - pw)   # центру внутри зоны [x0, x1]
			return [Rect2(px0, 1 if over else 2, pw, maxf(ZONE_H, h) if over else h), sz, ls, lh, over, tr[0],
				UI.fs(sz)]
	# д (30.11, владелец: плашка никогда не выходит за шапку): поверх, две строки, px от P_MIN − 1 вниз до жёсткого дна
	# ZONE_FLOOR_PX (11 настоящих px); не входит и так — две строки по 11 px, вторая обрезана по слову с «…» (чтец —
	# полностью: Speech.say в Nav.flash)
	var w2 := x1 - fx0 - 2 * PAD
	for p in range(pmin - 1, ZONE_FLOOR_PX - 1, -1):
		var sz2 := p / k
		var ls2 := UI.wrap_lines(msg, w2, sz2)
		var lh2 := UI.line_height(sz2)
		if ls2.size() <= 2 and ls2.size() * lh2 + 2 * ZPAD_V <= ZONE_H:
			return [Rect2(fx0, 1, x1 - fx0, ZONE_H), sz2, ls2, lh2, true, "д", UI.fs(sz2)]
	var szm := ZONE_FLOOR_PX / k
	var lsm := UI.wrap_lines(msg, w2, szm)
	var cut := lsm.slice(0, 2)
	if lsm.size() > 2:
		var last := cut[1]
		while last != "" and UI.text_width(last + "…", szm) > w2:
			var sp := last.rfind(" ")
			last = last.substr(0, sp) if sp > 0 else last.substr(0, last.length() - 1)
		cut[1] = last + "…"
	return [Rect2(fx0, 1, x1 - fx0, ZONE_H), szm, cut, UI.line_height(szm), true, "е", UI.fs(szm)]


## Сохранённая плашка r на экране задания ещё годится: в полосе шапки (от «назад» + GAP до W − 8, не ниже шапки),
## не ближе GAP к видимой кнопке шапки (как zone(): кнопки с верхом выше 56) и название задания по-прежнему либо
## свободно (в зоне — правее конца названия + 12), либо закрыто целиком (поверх — до конца названия: без кнопки спора
## название может стать длиннее).
func keep_ok(r: Rect2, over: bool, zn: Array) -> bool:
	if r.position.x < float(zn[2]) - 0.5 or r.end.x > UI.W - 8.0 + 0.5 or r.position.y < 0.0 or r.end.y > 54.5:
		return false
	if (not over and r.position.x < float(zn[0]) - 0.5) or (over and r.end.x < float(zn[3]) - 0.5):
		return false
	var scr: Node = Nav.current
	if scr == null:
		return true
	for c: Node in scr.find_children("*", "BaseButton", true, false):
		var b := c as Control
		if b == null or not b.is_visible_in_tree():
			continue
		var br := b.get_global_rect()
		if br.position.y < 56 and br.end.y > 0 and br.grow(GAP - 0.5).intersects(r):
			return false
	return true


## Что показать на экране: на экране задания итог шага — «✔ » вместо «Шаг выполнен. » (30.11; чтецу — полностью).
func display() -> String:
	var m := Loc.t(text)
	if not zone().is_empty():
		var pre := Loc.t("Шаг выполнен. ")
		if m.begins_with(pre):
			m = "✔ " + m.substr(pre.length())
	return m


## Раскладка плашки: [прямоугольник (без въезда), кегль, строки, высота строки, поверх названия игры (на экране
## задания — поверх названия задания)].
## Экран задания (05.12, четвёртая внешняя проверка H3): пока на экране то же сообщение (тот же показ, текст, язык,
## размер текста, шрифт, экран), плашка стоит, как её разложили при показе, — не пересчитывается от того, что кнопка
## шапки исчезла («Я НЕ СОГЛАСЕН» через 25 с) или вернулась («ПРОПУСТИТЬ ОБУЧЕНИЕ»): раньше она прыгала на сотни px и
## переходила «в зоне ↔ поверх названия». Пересчёт (и новая раскладка запоминается) — только если сохранённая легла
## бы на видимую кнопку шапки или вышла из полосы (кнопки шапки не закрывать никогда — правило владельца). Въезд от
## пересчёта не начинается заново (t0 меняет только show_msg).
func layout() -> Array:
	var zn := zone()
	if not zn.is_empty():
		var key := [shown_n, text, Loc.code, Settings.text_k(), Settings.easy_font(), UI.phone(),
			Nav.current.get_instance_id() if Nav.current != null else 0]
		if key == _lay_key and keep_ok(_lay[0], bool(_lay[4]), zn):
			return _lay
		_lay = zone_layout(display(), zn)
		_lay_key = key
		return _lay
	var msg := Loc.t(text)
	var bd := band(text)
	var x0: float = bd[0]
	var x1: float = bd[1]
	var f := _fit(msg, x1 - x0)
	var tsz: int = f[0]
	var lines: PackedStringArray = f[1]
	var lh: float = f[2]
	var h := float(f[4]) + lines.size() * lh
	var tw := 0.0
	for ln in lines:
		tw = maxf(tw, UI.text_width(ln, tsz))
	var pw := minf(x1 - x0, ceilf(tw + 2 * PAD))
	var x := floorf(UI.W / 2.0 - pw / 2.0)       # по центру экрана, если там помещается; иначе — к правому краю зоны
	if x < x0 or x + pw > x1:
		x = x1 - pw
	return [Rect2(x, 2, pw, maxf(46, h)), tsz, lines, lh, bool(bd[2])]


func _draw() -> void:
	if not in_header():
		return
	var lay := layout()
	if UI.seen_on:                             # 05.12 (H10): web_smoke — весь текст, не только строки по одной
		UI.seen[display()] = true
	var tsz: float = lay[1]
	var lines: PackedStringArray = lay[2]
	var lh: float = lay[3]
	var k := UI.ease_back((t - t0) / 0.3)
	var rect: Rect2 = lay[0]
	rect.position.y = rect.position.y - int(50 * (1 - k))
	draw_rect(rect, Color8(20, 18, 26, 250))
	UI.draw_round_rect(self, rect, Color(0, 0, 0, 0), color, 2, 6)
	var y := rect.position.y + (rect.size.y - lines.size() * lh) / 2.0 + lh / 2.0
	for ln in lines:
		UI.draw_text(self, ln, Vector2(rect.get_center().x, y), tsz, color, false, 1)
		y += lh
