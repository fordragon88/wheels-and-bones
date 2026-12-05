class_name SpotTips
extends Control
## 1.12 (третья внешняя проверка, G2): подпись детали у метки на коляске (HotspotButton наведена мышью / пальцем или в
## фокусе с клавиатуры) — на самом верхнем слое экрана задания: поверх коляски, текста шага (_deco), рамки Барти
## (_mentor) и кнопок «+ / −». Нажатий и фокуса слой не ловит.
## Место (place): над меткой (как раньше) → сдвиг по горизонтали в пределах экрана → под меткой (и там сдвиг) — первое,
## где подпись не ложится ни на что из avoid (рамка Барти, «+ / −», текст шага и заголовок фазы — job.gd tip_avoid) и
## на свою метку. Свободного нет — где закрыто меньше всего (подпись всё равно сверху и читается целиком). Всегда
## целиком в экране и ниже шапки (y ≥ 56). Проверка — selftest --only tips (phone_check.spot_tip_check).

const H := 22.0                  # высота подписи — не меньше (крупный текст — выше: tip_h)
const GAP_Y := 8.0               # от подписи до кружка метки (над и под)
const TOP := 56.0                # ниже шапки
const STEP := 8.0                # шаг сдвига по горизонтали

var view: ChairView
var avoid: Callable              # () → [[имя, Rect2]] — что подпись не должна закрывать (координаты экрана задания)
var force_pid: String = ""       # снимки (tests/shots.gd tip:<деталь>): подпись этой метки без наведения
var _sig: Array = []


func _init() -> void:
	name = "SpotTips"
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	focus_mode = Control.FOCUS_NONE


## Метка, у которой сейчас подпись (наведена / в фокусе с клавиатуры / force_pid); нет — null.
func shown_button() -> HotspotButton:
	if view == null or not view.is_visible_in_tree() or not view.show_spots:
		return null
	for b: HotspotButton in view._buttons.values():
		if b.is_visible_in_tree() and (b.tip_on() or b.pid == force_pid):
			return b
	return null


static func label_of(pid: String) -> String:
	return Loc.t(Content.part_name(pid))


static func label_w(label: String) -> float:
	return UI.text_width(label, 14) + 16


## Высота подписи (05.12, четвёртая внешняя проверка H5): строка кегля 14 с полями 2 сверху и снизу, не меньше H
## (было ровно 22 — при 150 % строка 25 px резала рамку: выносные буквы на нижней линии).
static func tip_h() -> float:
	return maxf(H, UI.line_height(14) + 4.0)


## Подпись метки pid при нынешнем ракурсе и масштабе: {rect, free, how, label}; метки нет — {}.
func tip_for(pid: String) -> Dictionary:
	if view == null:
		return {}
	var s := view.spot_of(pid)
	if s.is_empty():
		return {}
	var label := label_of(pid)
	var obst: Array = avoid.call() if avoid.is_valid() else []
	var d := place(Vector2(s[1], s[2]), float(s[3]), label_w(label), obst)
	d["label"] = label
	return d


## Где поставить подпись шириной w у метки (центр c, радиус r), чтобы не лечь на obst ([[имя, Rect2]]) и свою метку:
## {rect, free (нашлось ли свободное место), how («над», «сдвиг», «под», «под, сдвиг», «лучшее (…)»)}.
static func place(c: Vector2, r: float, w: float, obst: Array) -> Dictionary:
	var own := Rect2(c - Vector2(r + 3, r + 3), Vector2(2 * r + 6, 2 * r + 6))   # кружок с белым кольцом наведения
	var x0 := c.x - floorf(w / 2.0)
	var offs: Array = [0.0]
	var k := 1
	while k * STEP <= w + r + STEP:                        # до положения, где подпись целиком сбоку от метки и рядом
		offs.append(-k * STEP)
		offs.append(k * STEP)
		k += 1
	var best := Rect2()
	var best_cost := INF
	var best_how := ""
	var h := tip_h()
	for side: int in 2:
		var y := c.y - r - GAP_Y - h if side == 0 else c.y + r + GAP_Y     # над: при H = 22 — как было (c.y − r − 30)
		for dx: float in offs:
			var rc := Rect2(clampf(x0 + dx, 0.0, UI.W - w), clampf(y, TOP, UI.H - h), w, h)
			var cost := 0.0
			if rc.intersects(own):
				cost += rc.intersection(own).get_area() + 1.0
			for o: Array in obst:
				var orc: Rect2 = o[1]
				if orc.has_area() and rc.intersects(orc):
					cost += rc.intersection(orc).get_area() + 1.0
			var how := ("над" if dx == 0.0 else "сдвиг") if side == 0 else ("под" if dx == 0.0 else "под, сдвиг")
			if cost == 0.0:
				return {"rect": rc, "free": true, "how": how}
			if cost < best_cost:
				best_cost = cost
				best = rc
				best_how = how
	return {"rect": best, "free": false, "how": "лучшее (" + best_how + ")"}


func _process(_dt: float) -> void:
	var b := shown_button()
	var sig: Array = []
	if b != null:
		var d := tip_for(b.pid)
		if not d.is_empty():
			sig = [b.pid, d["rect"], d["label"]]
	if sig != _sig:
		_sig = sig
		queue_redraw()


func _draw() -> void:
	if _sig.is_empty():
		return
	var tip: Rect2 = _sig[1]
	tip.position -= position                                # слой — во весь экран задания (position 0)
	draw_rect(tip, Color8(18, 16, 24, 235))
	UI.draw_round_rect(self, tip, Color(0, 0, 0, 0), UI.WHITE, 1, 5)
	UI.draw_text(self, _sig[2], tip.get_center(), 14, UI.WHITE, false, 1)
