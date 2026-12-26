class_name SpeechBubble
extends Control
## Пузыри реплик. Строка — «Имя: «текст»» по-русски (переводится целиком, потом делится на «кто: что»), печатается
## по буквам (кроме «текст сразу»).
##   CLIENT — пузырь клиента под портретом (_draw_client_bubble): выпрыгивает, хвостик к портрету.
##   MENTOR — пузырь наставника внизу (_draw_ghost_bubble): портрет говорящего (Барти машет петлёй) и рамка.
## Невидимая «живая» надпись дублирует реплику для чтеца экрана.

enum Kind { CLIENT, MENTOR }

var kind: Kind = Kind.CLIENT
var line: String = ""
var t: float = 0.0
var t0: float = 0.0
var bottom: float = 572.0                 # CLIENT: нижняя граница (в ремонте — выше)
var top_y: float = 584.0                  # MENTOR: верх пузыря
var job: Dictionary = {}                  # MENTOR: чей портрет у реплики клиента
var col: Rect2 = Rect2()                  # MENTOR: узкий пузырь в правой колонке (ремонт); пусто — внизу
# MENTOR, телефон (1.12, R2): место рамки между «+ / −» и списком деталей (x, верх, ширина, наибольшая
# высота) — туда переезжает реплика, которая не помещается в колонку целиком; пусто — не переезжает
var alt: Rect2 = Rect2()
# MENTOR, телефон, про-задание 13–16 шагов: пузырь в левой колонке под большим портретом (x, y, ширина, наибольшая
# высота), без своего портрета; высота — по реплике
var side: Rect2 = Rect2()
var _side_key: Array = []
var _side_lay: Array = [0.0, 12, PackedStringArray()]   # [высота, кегль, строки]
var _typing: Array = ["", 0.0]
var _live: Label
var _spk: Control                         # MENTOR: портрет говорящего — свой слой, рисуется каждый кадр (машет, парит)
var _sig: Array = []                      # пузырь с текстом — только пока выпрыгивает/печатается и при смене реплики


static func make(k: Kind) -> SpeechBubble:
	var b := SpeechBubble.new()
	b.kind = k
	b.name = "ClientBubble" if k == Kind.CLIENT else "MentorBubble"
	return b


func _init() -> void:
	size = Vector2(UI.W, UI.H)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_live = Label.new()
	_live.modulate = Color(1, 1, 1, 0)
	_live.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_live.accessibility_live = AccessibilityServer.AccessibilityLiveMode.LIVE_OFF   # реплики говорит A11y/Speech
	add_child(_live)
	_spk = Control.new()
	_spk.name = "Speaker"
	_spk.size = size
	_spk.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_spk.draw.connect(_draw_spk)
	add_child(_spk)


## Новая реплика (пусто — пузыря нет). Возврат: true — реплика сменилась.
func say(s: String) -> bool:
	if s == line:
		return false
	line = s
	t0 = t
	_live.text = Loc.t(s)
	return true


func _process(dt: float) -> void:
	t += dt
	var on := shown()
	var cps := 80.0 if kind == Kind.CLIENT else 90.0
	var tl := Loc.t(line)                     # выпрыгивает 0,35 с, печатается по буквам (typed: с первого рисования)
	var typing := str(_typing[0])
	var typed_all: bool = Settings.a11y.get("instant", false) or (typing != "" and tl.contains(typing)
		and (t - float(_typing[1])) * cps >= typing.length() + 1)
	var anim := on and (t - t0 < 0.4 or not typed_all)
	var sig := [line, on, bottom, top_y, col, alt, t if anim else 0.0]
	if sig != _sig:
		_sig = sig
		queue_redraw()
	if kind == Kind.MENTOR and (on or _spk.visible):
		_spk.visible = on
		_spk.queue_redraw()


func typed(text: String, cps: float) -> int:
	if Settings.a11y.get("instant", false):
		return 1 << 30
	if _typing[0] != text:
		_typing = [text, t]
		return 0
	return int((t - float(_typing[1])) * cps)


## Чей портрет у реплики наставника: Бренна, Мартин, клиент задания или Барти (_speaker_img).
func speaker_img(s: String) -> String:
	if s.begins_with("Бренна"):
		return "master.png"
	if s.begins_with("Мартин"):
		return "martin.png"
	var colon := s.find(":")
	var nm := s.substr(0, colon).strip_edges() if colon >= 0 else ""
	if nm != "" and colon < 40 and not job.is_empty():
		var parts := nm.split(" ")
		if str(job.get("client", "")).contains(parts[parts.size() - 1]):
			return job["client_art"]
	return "ghost.png"


## Реплика целиком для «T — прочитать весь экран»: на экране она может ещё печататься по буквам (22.12, аудит, A3).
func a11y_text() -> String:
	return Loc.t(line) if shown() else ""


## …и где она на экране (рисуется со своим сдвигом и масштабом — место записанной строки не годится).
func a11y_pos() -> Vector2:
	return Vector2(18, 296) if kind == Kind.CLIENT else frame_rect().position


func shown() -> bool:
	if line == "":
		return false
	return kind == Kind.CLIENT or Settings.barty_on() or speaker_img(line) != "ghost.png"


func _draw() -> void:
	if not shown():
		return
	if kind == Kind.CLIENT:
		_draw_client()
	else:
		_draw_mentor()


## 1.12 (третья внешняя проверка, G2): рамка наставника на экране, как её рисует _draw_mentor (под портретом / у «+ / −» /
## в колонке / внизу); не видна — пусто. Подпись метки на коляске (SpotTips) её обходит.
func frame_rect() -> Rect2:
	if kind != Kind.MENTOR or not is_visible_in_tree() or not shown():
		return Rect2()
	var box := Rect2(120, top_y, 740, 86)
	if side.size != Vector2.ZERO:
		box = Rect2(side.position, Vector2(side.size.x, side_layout()[0]))
	elif col.size != Vector2.ZERO:
		var lay := col_layout()
		if bool(lay[5]):
			box = alt_layout()[0]
		else:
			box = col
			if UI.phone() and bool(lay[4]):      # как _draw_mentor_col: поле по высоте реплики
				var n := UI.wrap_lines(Loc.t(line), lay[1], lay[2]).size()
				if int(lay[3]) > 0:
					n = mini(n, int(lay[3]))
				box.size.y = clampf(n * (UI.line_height(lay[2]) + 2) + 16, minf(72.0, col.size.y), col.size.y)
	return Rect2(box.position + position, box.size)


## Пузырь клиента: [имя, текст, кегль, высота, строк не больше (0 — все)]; кегль 15 → 13 (телефон — до 11, потом
## строк — сколько влезет до bottom).
func client_fit() -> Array:
	var tl := Loc.t(line)
	var colon := tl.find(":")
	var nm := tl.substr(0, colon).strip_edges() if colon >= 0 else ""
	var text := tl.substr(colon + 1).strip_edges() if colon >= 0 else tl
	var tw := 272.0
	var sz := 13
	var lines: PackedStringArray = []
	var lh := 0.0
	for s: int in ([15, 14, 13, 12, 11] if UI.phone() else [15, 14, 13]):
		sz = s
		lines = UI.wrap_lines(text, tw, s)
		lh = UI.line_height(s) + 2
		if 34 + lines.size() * lh + 12 <= bottom - 296:
			break
	var max_n := 0
	if UI.phone() and 34 + lines.size() * lh + 12 > bottom - 296:
		max_n = maxi(1, int((bottom - 296 - 46) / lh))
		lines = lines.slice(0, max_n)
	return [nm, text, sz, 34 + lines.size() * lh + 12, max_n]


## Пузырь клиента на экране (с хвостиком от y 284) — для проверок раскладки; нет реплики — пустой.
func client_rect() -> Rect2:
	if kind != Kind.CLIENT or not shown():
		return Rect2()
	return Rect2(18, 284 + position.y, 300, 296 + float(client_fit()[3]) - 284)


func _draw_client() -> void:
	var fit := client_fit()
	var nm: String = fit[0]
	var text: String = fit[1]
	var sz: int = fit[2]
	var h: float = fit[3]
	var max_n: int = fit[4]
	var w := 300.0
	var tw := 272.0
	var k := UI.ease_back((t - t0) / 0.35)
	if k <= 0.01:
		return
	var top := 296 + int(h * (1 - k) / 2)
	draw_colored_polygon(PackedVector2Array([Vector2(70, 284), Vector2(60, top + 2), Vector2(92, top + 2)]), UI.AMBER)
	draw_colored_polygon(PackedVector2Array([Vector2(70, 289), Vector2(63, top + 4), Vector2(89, top + 4)]),
		Color8(44, 36, 28))
	draw_set_transform(Vector2(18 + w / 2, 296 + h / 2), 0.0, Vector2(k, k))
	var box := Rect2(-w / 2, -h / 2, w, h)
	UI.draw_round_rect(self, box, Color8(44, 36, 28, 235), UI.AMBER, 2, 12)
	UI.draw_text(self, nm, box.position + Vector2(14, 9), 14, UI.AMBER, true)
	UI.draw_wrapped(self, text, box.position + Vector2(14, 32), tw, sz, Color8(240, 232, 214), false, 2, typed(text, 80), max_n)
	draw_set_transform(Vector2.ZERO)


## Пузырь в левой колонке (side): [высота, кегль, строки] реплики; кегль 15 → 12, пока не уместится в наибольшую
## высоту (не уместилось и при 12 — строк сколько влезет). Пузыря нет — высота 0.
func side_layout() -> Array:
	var key := [line, shown(), side, Settings.a11y.get("text", 0), Settings.easy_font(), Loc.code]
	if key == _side_key:
		return _side_lay
	_side_key = key
	if not shown() or side.size == Vector2.ZERO:
		_side_lay = [0.0, 12, PackedStringArray()]
		return _side_lay
	var text := Loc.t(line)
	var tw := side.size.x - 24
	var sz := 12
	var lines: PackedStringArray = []
	for s: int in [15, 14, 13, 12]:
		sz = s
		lines = UI.wrap_lines(text, tw, s)
		if lines.size() * (UI.line_height(s) + 2) - 2 + 20 <= side.size.y:
			break
	var lh := UI.line_height(sz) + 2
	var n := mini(lines.size(), maxi(1, int((side.size.y - 20 + 2) / lh)))
	_side_lay = [n * lh - 2 + 20, sz, lines.slice(0, n)]
	return _side_lay


func side_height() -> float:
	return float(side_layout()[0]) if side.size != Vector2.ZERO else 0.0


func _draw_mentor() -> void:
	if side.size != Vector2.ZERO:
		var lay := side_layout()
		var box := Rect2(side.position, Vector2(side.size.x, lay[0]))
		draw_rect(box, Color8(24, 30, 36, 220))
		UI.draw_round_rect(self, box, Color(0, 0, 0, 0), UI.CYAN, 2, 8)
		var text := Loc.t(line)
		UI.draw_wrapped(self, text, side.position + Vector2(12, 10), side.size.x - 24, lay[1], UI.GHOST, false, 2,
			typed(text, 90), (lay[2] as PackedStringArray).size())
		return
	if col.size != Vector2.ZERO:
		_draw_mentor_col()
		return
	var bubble := Rect2(120, top_y, 740, 86)
	draw_rect(bubble, Color8(24, 30, 36, 220))
	UI.draw_round_rect(self, bubble, Color(0, 0, 0, 0), UI.CYAN, 2, 8)
	var text := Loc.t(line)
	var sz := 13
	var lh := 0.0
	for s: int in [16, 15, 14, 13]:          # крупный текст: длинная реплика — мельче, но в рамке
		sz = s
		lh = UI.line_height(s) + 2
		if UI.wrap_lines(text, bubble.size.x - 28, s).size() * lh <= bubble.size.y - 20:
			break
	UI.draw_wrapped(self, text, bubble.position + Vector2(14, 10), bubble.size.x - 28, sz, UI.GHOST, false, 2,
		typed(text, 90), maxi(1, int((bubble.size.y - 20) / lh)))


## Портрет говорящего в боксе bx: Барти — машущей петлёй, Бренна — своей петлёй в боксе с полем и без покачивания
## (клип сам парит; blit_hero в game.py), остальные — картинкой. «Без анимации» — картинки, парят как раньше.
func _draw_speaker(img: String, bx: Rect2) -> void:
	var ci := _spk
	var tex: Texture2D = Frames.loop_frame("barty_wave", t) if img == "ghost.png" else null
	if tex == null:
		var p := Figure.idle_pick(img, bx, t)
		tex = p["tex"]
		if tex != null and p["live"]:
			ci.draw_texture_rect(tex, p["rect"], false)     # точно на месте картинки (Figure.idle_rect)
			return
	if tex == null:
		return
	var r := UI.fit_rect(tex.get_size(), bx)
	var dy := 7.0 * UI.wsin(t * 1.6 + 1.3)
	var ang := 2.5 * UI.wsin(t * 1.1 + 1.3)
	ci.draw_set_transform(bx.get_center() + Vector2(0, dy), deg_to_rad(-ang))
	ci.draw_texture_rect(tex, Rect2(r.position - bx.get_center(), r.size), false)
	ci.draw_set_transform(Vector2.ZERO)


## Слой портрета наставника (поверх пузыря: в узком пузыре портрет внутри рамки — как раньше, после фона).
func _draw_spk() -> void:
	if kind != Kind.MENTOR or not shown() or side.size != Vector2.ZERO:   # side: без портрета (имя — в начале реплики)
		return
	if col.size != Vector2.ZERO:
		var lay := col_layout()
		if bool(lay[5]):                       # 1.12 (R2): переехал к «+ / −» — портрет в рамке слева вверху
			_draw_speaker(speaker_img(line), Rect2(alt.position + Vector2(6, 6), Vector2(46, 56)))
		elif bool(lay[4]):
			_draw_speaker(speaker_img(line), Rect2(col.position + Vector2(6, 6), Vector2(46, 56)))
	else:
		_draw_speaker(speaker_img(line), Rect2(24, top_y, 90, 110))


## Портрет в узком пузыре — когда колонка выше портрета (46×56 с полями). Телефон, много деталей и сноски
## (aeroz_lock: колонка 35 px, при 150 % — 26): портрет ложился на «СНОСКИ МАНУАЛА» — без портрета (обзор 26.11, E22).
const COL_PORTRAIT_H := 72.0
const COL_MIN_PH := 12.0                  # телефон: мельче в колонке не печатаем, если есть место у «+ / −»


func col_portrait() -> bool:
	return col.size.y >= COL_PORTRAIT_H


## Раскладка узкого пузыря (как до 1.12): [x текста, ширина, кегль, строк не больше (0 — без ограничения)]. Без
## портрета — текст во всю ширину, кегль 15 → 10, строки — сколько входит по высоте.
func _col_base() -> Array:
	var text := Loc.t(line)
	var por := col_portrait()
	var x := 60.0 if por else 10.0
	var tw := col.size.x - (70.0 if por else 20.0)
	var sizes: Array = [15, 14, 13, 12] if por else [15, 14, 13, 12, 11, 10]
	var sz: int = sizes[-1]
	for s: int in sizes:
		sz = s
		if UI.wrap_lines(text, tw, s).size() * (UI.line_height(s) + 2) <= col.size.y - (16 if por else 8):
			break
	var cap := 0 if por else maxi(1, int((col.size.y - 8 + 2) / (UI.line_height(sz) + 2)))
	# 30.11: с портретом не помещается и кеглем 12 (телефон, 150 %, длинная реплика) — строки сверх высоты не рисуем
	if por and UI.wrap_lines(text, tw, sz).size() * (UI.line_height(sz) + 2) > col.size.y - 16:
		cap = maxi(1, int((col.size.y - 16 + 2) / (UI.line_height(sz) + 2)))
	return [x, tw, sz, cap]


## Раскладка узкого пузыря: [x текста, ширина, кегль (дробный: px / множитель), строк не больше (0 — все), с портретом,
## переехал к «+ / −» (телефон)].
## 1.12 (внешняя проверка R2; владелец утвердил по эскизам tools/barty_bubble_mock/): реплика наставника — ВСЯ.
##   Помещается целиком по прежней раскладке (_col_base) — всё как было.
##   Телефон, не помещается — пузырь в колонке не рисуется, Барти «переезжает» в рамку между кнопками «+ / −» и
##   списком деталей (alt ставит job.gd mentor_alt; раскладка — alt_layout). Помещается, но буквами мельче COL_MIN_PH
##   (восемь деталей и сноски: полоска 35 px, кегль 10) — тоже переезжает, там кегль 15 (аудит 26.12, KC2).
##   Компьютер — тот же вид, кегль мельче в настоящих px экрана до дна плашки шапки (Toast.ZONE_FLOOR_PX, 11 px;
##   множитель Toast._k(), как Toast.zone_layout). Не вошло и на дне — как было (строки сверх высоты не рисуются;
##   озвучка — целиком), такие случаи перечисляет selftest barty.
func col_layout() -> Array:
	var key := [line, col, alt, Loc.code, Settings.text_k(), Settings.easy_font(), UI.phone()]
	if key == _col_key:
		return _col_lay
	_col_key = key
	_col_lay = _col_fit()
	return _col_lay


var _col_key: Array = []
var _col_lay: Array = []


func _col_fit() -> Array:
	var b := _col_base()
	var text := Loc.t(line)
	var por := col_portrait()
	var ls := UI.wrap_lines(text, b[1], b[2])
	# 1.12 (вторая внешняя проверка, Q1): и по ширине — слово шире строки («Антиопрокидыватели» при 125 %: 231 px при
	# месте 210) вылезало за рамку; такая реплика тоже «не помещается»
	var tiny := UI.phone() and alt.size.x > 0.0 and float(b[2]) < COL_MIN_PH and bool(alt_layout()[3])
	if (int(b[3]) == 0 or ls.size() <= int(b[3])) and lines_fit_w(ls, b[2], b[1]) and not tiny:
		return b + [por, false]
	# телефон — к «+ / −»; рамка там не вмещает и кеглем 11 (осмотр, RU 125 %: рамка 143 px, «Антиопрокидыватели»
	# 134 px при месте 123) — колонка мельче, если там входит; нет — всё же рамка (такие случаи перечисляет selftest)
	var to_alt := UI.phone() and alt.size.x > 0.0
	if to_alt and bool(alt_layout()[3]):
		return b + [por, true]
	var k := Toast._k()                       # компьютер (и телефон без рамки у «+ / −»: проезд) — мельче до дна
	for p in range(UI.fs(b[2]) - 1, Toast.ZONE_FLOOR_PX - 1, -1):
		var sz := p / k
		var ls2 := UI.wrap_lines(text, b[1], sz)
		if ls2.size() * (UI.line_height(sz) + 2) <= col.size.y - (16 if por else 8) and lines_fit_w(ls2, sz, b[1]):
			return [b[0], b[1], sz, 0, por, false]
	return b + [por, to_alt]


## Все строки не шире w (UI.wrap_lines не разрывает слово шире строки).
static func lines_fit_w(ls: PackedStringArray, sz: float, w: float) -> bool:
	for s in ls:
		if UI.text_width(s, sz) > w:
			return false
	return true


## Реплика обрезана (строки сверх высоты не рисуются) — для проверок.
func col_cut() -> bool:
	if col.size == Vector2.ZERO or not shown():
		return false
	var lay := col_layout()
	if bool(lay[5]):
		return not bool(alt_layout()[3])
	return int(lay[3]) > 0 and UI.wrap_lines(Loc.t(line), lay[1], lay[2]).size() > int(lay[3])


## Реплика переехала к «+ / −» (телефон).
func moved() -> bool:
	return col.size != Vector2.ZERO and shown() and bool(col_layout()[5])


## Рамка у «+ / −» (телефон, 1.12): [прямоугольник рамки, кегль, строки, вошло ли целиком]. Портрет 46×56 слева вверху
## (как в колонке), строки рядом с ним — уже, ниже портрета — во всю ширину; кегль наставника 15 (с размером текста
## игрока), не входит по высоте alt — мельче в настоящих px до Toast.ZONE_FLOOR_PX (11). Высота — по тексту.
## 1.12 (вторая внешняя проверка, Q1): ни одна строка не шире своего места. Слово не входит в узкую строку рядом с
## портретом (diagnose: рамка 137–193 px, «Bartholomew:») — текст начинается под портретом во всю ширину (ALT_UNDER_Y,
## портрет остаётся); не входит и так или не хватает высоты — кегль мельче до дна. Слова не разрываются.
## Раскладка: [прямоугольник рамки, кегль, строки, вошло ли целиком, y первой строки от верха рамки].
const ALT_POR_BOTTOM := 62.0              # низ портрета от верха рамки (6 + 56)
const ALT_TOP_Y := 8.0                    # первая строка — рядом с портретом
const ALT_UNDER_Y := ALT_POR_BOTTOM + 4.0  # первая строка — под портретом


func alt_layout() -> Array:
	var key := [line, alt, Loc.code, Settings.text_k(), Settings.easy_font()]
	if key == _alt_key:
		return _alt_lay
	_alt_key = key
	var text := Loc.t(line)
	var w := alt.size.x
	var k := Toast._k()
	var sizes: Array = [15.0]
	for p in range(UI.fs(15) - 1, Toast.ZONE_FLOOR_PX - 1, -1):
		sizes.append(p / k)
	var ls: PackedStringArray = []
	var sz: float = sizes[-1]
	var y0 := ALT_TOP_Y
	for s: float in sizes:
		sz = s
		for y: float in [ALT_TOP_Y, ALT_UNDER_Y]:
			y0 = y
			ls = alt_lines(text, s, w, y)
			var wide := not alt_fits_w(ls, s, w, y)
			if not wide and alt_h(ls, s, y) <= alt.size.y + 0.01:
				_alt_lay = [Rect2(alt.position, Vector2(w, alt_h(ls, s, y))), s, ls, true, y]
				return _alt_lay
			if not wide:                       # рядом с портретом всё по ширине, но не по высоте — сразу мельче
				break
	_alt_lay = [Rect2(alt.position, Vector2(w, alt.size.y)), sz, ls, false, y0]
	return _alt_lay


var _alt_key: Array = []
var _alt_lay: Array = []


static func alt_h(ls: PackedStringArray, sz: float, y0: float = ALT_TOP_Y) -> float:
	return maxf(ALT_POR_BOTTOM + 6.0, y0 + ls.size() * (UI.line_height(sz) + 2) - 2 + 8.0)


## Строка i рамки: [x от левого края рамки, доступная ширина] — правее портрета (w − 70), если начинается выше его
## низа, иначе во всю ширину (w − 20).
static func alt_line_slot(i: int, sz: float, w: float, y0: float = ALT_TOP_Y) -> Array:
	if y0 + i * (UI.line_height(sz) + 2) < ALT_POR_BOTTOM:
		return [60.0, w - 70.0]
	return [10.0, w - 20.0]


## Все строки не шире своего места (alt_line_slot).
static func alt_fits_w(ls: PackedStringArray, sz: float, w: float, y0: float = ALT_TOP_Y) -> bool:
	for i in ls.size():
		if UI.text_width(ls[i], sz) > float(alt_line_slot(i, sz, w, y0)[1]):
			return false
	return true


## Строки рамки: те, что начинаются выше низа портрета, — шириной w − 70 (правее портрета), остальные — w − 20.
static func alt_lines(text: String, sz: float, w: float, y0: float = ALT_TOP_Y) -> PackedStringArray:
	var lh := UI.line_height(sz) + 2
	if y0 >= ALT_POR_BOTTOM:
		return UI.wrap_lines(text, w - 20.0, sz)
	var nar := UI.wrap_lines(text, w - 70.0, sz)
	var kk := 0
	while y0 + kk * lh < ALT_POR_BOTTOM:
		kk += 1
	if nar.size() <= kk:
		return nar
	var at := 0
	for i in kk:
		var f := text.find(nar[i], at)
		if f < 0:
			return nar
		at = f + nar[i].length()
	var out := nar.slice(0, kk)
	out.append_array(UI.wrap_lines(text.substr(at).strip_edges(), w - 20.0, sz))
	return out


func _draw_mentor_alt() -> void:
	var lay := alt_layout()
	var box: Rect2 = lay[0]
	var sz: float = lay[1]
	var ls: PackedStringArray = lay[2]
	draw_rect(box, Color8(24, 30, 36, 220))
	UI.draw_round_rect(self, box, Color(0, 0, 0, 0), UI.CYAN, 2, 8)
	var text := Loc.t(line)
	var left := typed(text, 90)
	var lh := UI.line_height(sz) + 2
	var y0: float = lay[4]
	var y := box.position.y + y0
	for i in ls.size():
		if left <= 0 or y + lh - 2 > box.end.y - 4:
			break
		var ln := ls[i]
		var x := box.position.x + float(alt_line_slot(i, sz, box.size.x, y0)[0])
		UI.draw_text(self, ln.left(left), Vector2(x, y), sz, UI.GHOST)
		left -= ln.length() + 1
		y += lh


## Узкий пузырь наставника в правой колонке (ремонт): портрет 46×56 и текст рядом.
func _draw_mentor_col() -> void:
	var text := Loc.t(line)
	var lay := col_layout()
	if bool(lay[5]):                         # телефон, не помещается — рамка у «+ / −», колонка пуста
		_draw_mentor_alt()
		return
	var tw: float = lay[1]
	var sz: float = lay[2]
	var por: bool = lay[4]
	var box := col
	var n := UI.wrap_lines(text, tw, sz).size()
	if int(lay[3]) > 0:
		n = mini(n, int(lay[3]))
	if UI.phone() and por:                   # телефон (21.11): поле по высоте реплики (не меньше портрета), остаток пуст
		var th := n * (UI.line_height(sz) + 2) + 16
		box.size.y = clampf(th, minf(72.0, col.size.y), col.size.y)
	draw_rect(box, Color8(24, 30, 36, 220))
	UI.draw_round_rect(self, box, Color(0, 0, 0, 0), UI.CYAN, 2, 8)
	var top := 8.0 if por else maxf(1.0, (col.size.y - n * (UI.line_height(sz) + 2) + 2) / 2.0)
	UI.draw_wrapped(self, text, col.position + Vector2(lay[0], top), tw, sz, UI.GHOST, false, 2, typed(text, 90), lay[3])
