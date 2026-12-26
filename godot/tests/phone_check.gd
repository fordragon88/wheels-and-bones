extends Node
## Телефонный режим (UI.phone(), 21.11): замер целей для пальца. Состояния — те же, что у сверки порядка обхода
## (content/kb_order_ref.json, ставит tests/shots.gd stage()). Цели — видимые включённые кнопки активного окна
## (A11y.active_root: окно поверх экрана или сам экран; у окон внутри экрана — ещё значки шапки), ползунки и
## кружки деталей (зона попадания пальца r + 16). Для каждой — меньшая сторона; итог «целей мельче 56: N;
## пересечений: M; зазор < 8: K». Исключения (осознанно мельче 56 или вплотную) — EXCEPT с причиной.
##   … -s res://tests/selftest.gd -- --test --only phone-measure [--phone 0|1] [--langs ru,en]  → tests/out/phone_targets_<0|1>.txt
##   … --only phone-ref — записать tests/phone_off_ref.json (размеры при выключенном режиме, эталон «как было»)
##   в полной самопроверке — run(): телефон на ключевых экранах (мельче 56 и пересечений — 0), выключен — как эталон.

var R: Node
var _stager: Node
static var lay_info := ""
static var lines_pc_labels := ""             # pc_repair_layout: подписи плиток (кегль и строки) — в отчёт                    # repair_layout: что сверено в последний раз (для строки отчёта)

## Осознанно мельче 56 / вплотную: «имя цели» (или «состояние:имя»; * в конце — начало имени) → причина.
const EXCEPT := {
	"Slider_*": "Кабинет посадки, примерка с 4–5 ползунками: строки ползунков и «ГОТОВО» 52 через 60 (с 56 через 64 предупреждения при 100 % мельче на 3 ступени; разрешено владельцем 21.11); при 5 ползунках (Голем, Искра) строки 48 через 56 — иначе у Искры не помещаются все «⚠» (25.11, «шероховатости»)",
	"WarnPage&Slider_*": "Кабинет посадки, примерка: блок списка «⚠» по страницам (касание — следующая) — всё место между ползунками и «ГОТОВО», вплотную к ним (появляется, только когда «⚠» не помещаются целиком)",
	"WarnPage&Check": "Кабинет посадки, примерка: блок списка «⚠» по страницам (касание — следующая) — всё место между ползунками и «ГОТОВО», вплотную к ним (появляется, только когда «⚠» не помещаются целиком)",
	"Check": "Кабинет посадки, примерка с 4–5 ползунками: строки ползунков и «ГОТОВО» 52 через 60 (с 56 через 64 предупреждения при 100 % мельче на 3 ступени; разрешено владельцем 21.11)",
	"Case_*": "решение владельца 21.11: кнопки клиентов меньше (Кабинет посадки, примерка: 153×48 через 56, зазор 8; освободившиеся 24 px — предупреждениям)",
	"Lesson_*": "решение владельца: кнопки списков меньше (Кабинет посадки, уроки: 234×48 через 56, как у клиентов, зазор 8; освободившиеся 32 px — тексту урока; 25.11)",
}

## Ключевые экраны самопроверки (телефон): то, что перестроено.
const KEY_STATES := ["title", "intro_1", "ending", "credits", "guild_open", "guild_diploma", "tech_ops", "tech_manual",
	"tech_spec", "tech_failed", "tech_ops_t_battery", "tech_ops_t_battery_q6", "tech_ops_t_pulse6",
	"tech_ops_t_q6brake",
	"seat_lessons", "seat_lesson_slump", "seat_lesson_measure", "seat_lesson_front", "seat_fit_troll", "seat_fit_golem",
	"seat_fit_dryad", "seat_fit_dryad_side", "seat_fit_owl", "seat_fit_orc", "seat_quiz_q1", "seat_quiz_wrong", "seat_quiz_pass", "scan_seat",
	"exam_ticket", "hub", "job_flat_diagnose", "job_flat_inspected", "job_joystick_inspected", "job_flat_repair",
	"result_lift", "garage", "garage_open", "mini_pump", "mini_gap", "mini_ping", "mini_meter", "settings_sound", "settings_graphics", "settings_access", "settings_game",
	"feedback_general", "feedback_dispute", "share_paste", "share_confirm", "hub_assign", "share_summary", "share_builder",
	"rep_flat_tool", "rep_flat_none", "rep_flat_tutor", "rep_dracul_speed_note", "rep_aeroz_lock_tool", "rep_aeroz_lock_note",
	"rep_cross6_back_note", "rep_f5_charge_tool"]          # ремонт на телефоне: плитки 86, полоса, сноска (27.11)

## Ремонт на телефоне — ещё и при тексте 125/150 % (RU и EN): плитки, полоса, сноска (27.11).
const REP_STATES := ["rep_flat_tool", "rep_flat_none", "rep_flat_tutor", "rep_dracul_speed_note", "rep_aeroz_lock_tool",
	"rep_aeroz_lock_note", "rep_cross6_back_note", "rep_f5_charge_tool", "job_flat_diagnose", "mini_pump"]


func _ensure_stager() -> void:
	if _stager == null:
		_stager = (load("res://tests/shots.gd") as GDScript).new()
		_stager.set("stage_only", true)
		add_child(_stager)


static func _label(c: Control, root: Node) -> String:
	var n := str(c.name)
	if n.begins_with("@") or n == "":
		var p := str(c.get_parent().name) if c.get_parent() else "?"
		n = "%s/%s" % [p, c.accessibility_name.left(24)]
	return n


## Цели для пальца сейчас: [{name, rect, kind}] (rect — зона попадания в px холста).
static func targets() -> Array:
	var out: Array = []
	var root: Node = A11y.active_root()
	if Nav.help != null:
		root = Nav.help
	if root == null:
		return out
	var scr: Node = Nav.current
	if root == scr and scr != null and scr.get("open_idx") is int and int(scr.get("open_idx")) >= 0 			and scr.get("_popup") is Control:           # гараж: открытая карточка закрывает экран (любой тап — закрыть)
		root = scr.get("_popup")
	var roots: Array = [root]
	if root != scr and scr != null and (root as Node).get_parent() != null and scr.is_ancestor_of(root):
		for c: Node in scr.get_children():          # окно внутри экрана (мини-игра, спека…): значки шапки нажимаются
			if c is IconButton:
				roots.append(c)
	var seen := {}
	for r0: Node in roots:
		var nodes: Array = [r0] + r0.find_children("*", "Control", true, false)
		for n: Node in nodes:
			var c := n as Control
			if c == null or seen.has(c) or not c.is_visible_in_tree() or c.mouse_filter == Control.MOUSE_FILTER_IGNORE:
				continue
			var kind := ""
			var rect := c.get_global_rect()
			if c is HotspotButton:
				var hb := c as HotspotButton
				kind = "spot"
				var rr: float = hb.r + (UI.TOUCH_SPOT_PAD if UI.touch() else 4)
				rect = Rect2(rect.get_center() - Vector2(rr, rr), Vector2(rr, rr) * 2.0)
			elif c is BaseButton:
				if (c as BaseButton).disabled:
					continue
				kind = "circle" if c is GameButton and (c as GameButton).hit_circle else "btn"
			elif A11y.is_slider(c) or str(c.name).begins_with("Slider_"):
				kind = "slider"
			elif c.has_meta("phone_target"):              # своя зона попадания (спицы, шкала…): Rect2 холста
				kind = "zone"
				var z: Variant = c.get_meta("phone_target")
				if z is Rect2:
					rect = z
			else:
				continue
			seen[c] = true
			out.append({"name": _label(c, root), "rect": rect, "kind": kind})
			if c.has_meta("phone_zones"):                 # несколько зон в одном узле (спицы мини-игры)
				for zr: Rect2 in c.get_meta("phone_zones"):
					out.append({"name": _label(c, root) + "#z", "rect": zr, "kind": "zone"})
	return out


static func _except(state: String, name: String) -> String:
	for k: String in EXCEPT:
		var key := k
		var st := ""
		if ":" in k:
			st = k.get_slice(":", 0)
			key = k.get_slice(":", 1)
		if st != "" and st != state:
			continue
		if key.ends_with("*") and name.begins_with(key.trim_suffix("*")) or key == name:
			return EXCEPT[k]
	return ""


## Разбор: мелкие, пересечения, зазор < 8 (кружки деталей между собой не считаются: палец — к ближайшему).
static func analyze(state: String, ts: Array) -> Dictionary:
	var small: Array = []
	var small_ex: Array = []
	var over: Array = []
	var close: Array = []
	for t: Dictionary in ts:
		var r: Rect2 = t["rect"]
		if minf(r.size.x, r.size.y) < UI.PHONE_MIN - 0.01:
			var why := _except(state, t["name"])
			(small_ex if why != "" else small).append(t)
	for i in ts.size():
		for j in range(i + 1, ts.size()):
			var a: Dictionary = ts[i]
			var b: Dictionary = ts[j]
			if a["kind"] == "spot" and b["kind"] == "spot":
				continue
			var ra: Rect2 = a["rect"]
			var rb: Rect2 = b["rect"]
			if a["kind"] == "circle" and b["kind"] == "circle":      # круглые зоны: по расстоянию центров
				var dc := ra.get_center().distance_to(rb.get_center())
				var rs := (minf(ra.size.x, ra.size.y) + minf(rb.size.x, rb.size.y)) / 2.0
				if dc < rs - 0.01:
					over.append([a["name"], b["name"]])
				elif dc < rs + UI.PHONE_GAP - 0.01:
					close.append([a["name"], b["name"]])
				continue
			var ex := _except(state, a["name"] + "&" + b["name"]) != "" or _except(state, b["name"] + "&" + a["name"]) != ""
			if ex:
				continue
			if ra.intersection(rb).has_area():
				over.append([a["name"], b["name"]])
			elif ra.grow(UI.PHONE_GAP / 2.0 - 0.01).intersection(rb.grow(UI.PHONE_GAP / 2.0 - 0.01)).has_area():
				close.append([a["name"], b["name"]])
	return {"small": small, "small_ex": small_ex, "over": over, "close": close}


## Телефон, обычный ремонт (27.11): кнопка рук и плитки кучек (по tile_rects(), ≥ 56, зазор в кучке 8, между кучками 16,
## подписи и заголовки помещаются), заголовки кучек и полоса над ними не пересекают и не ближе 8 к кнопке
## «СНОСКИ МАНУАЛА», строкам деталей (с книжками), колонке Барти, кружкам деталей, «+»/«−», пузырю клиента, окну
## коляски; текст шага — над коляской; открытая сноска — не на плитках, полосе, коляске и кружке своей детали.
## Возврат — список нарушений (пусто — всё на месте).
static func repair_layout(scr: Node) -> PackedStringArray:
	var bad: PackedStringArray = []
	lay_info = ""
	if scr == null or scr.get("phase") != "repair" or scr.get("tools") == null or scr.get("mini") != null:
		return bad
	var tp: ToolPanel = scr.tools
	if not tp.big():
		return bad
	var o: Vector2 = scr.get_global_transform().origin
	var obst: Array = []                                    # [имя, прямоугольник экрана]
	var nb: Control = scr.get_node_or_null("Notes")
	if nb:
		obst.append(["Notes", nb.get_global_rect()])
	for b: Control in scr._part_btns:
		obst.append([str(b.name), b.get_global_rect()])
	for zn: String in ["ZoomIn", "ZoomOut"]:
		var z: Control = scr.get_node_or_null(zn)
		if z and z.visible:
			obst.append([zn, z.get_global_rect()])
	var cr: Rect2 = scr.chair.get_global_rect()
	if scr.chair.visible:
		obst.append(["Chair", cr])
		for sp: Array in scr.chair.spots():
			var c: Vector2 = Vector2(sp[1], sp[2]) + scr.chair.get_parent().global_position
			obst.append(["Spot_" + str(sp[0]), Rect2(c - Vector2(sp[3], sp[3]), Vector2(sp[3], sp[3]) * 2.0)])
	var cb: Rect2 = scr._client_bubble.client_rect()
	if cb.has_area() and scr._client_bubble.visible:
		obst.append(["ClientBubble", Rect2(cb.position + o, cb.size)])
	var mc: Rect2 = scr._mentor.col
	if mc.has_area():
		obst.append(["MentorCol", Rect2(mc.position + o, mc.size)])
	var mine: Array = []                                    # плитки (с кнопкой рук), заголовки кучек и полоса
	var want_r := tp.tile_rects()
	var trs: Dictionary = {}
	for tid: String in tp.tiles:
		var tr: Rect2 = (tp.tiles[tid] as Control).get_global_rect()
		trs[tid] = tr
		if not want_r.has(tid) or not tr.is_equal_approx(Rect2(want_r[tid].position + o, want_r[tid].size)):
			bad.append("плитка %s не на своём месте tile_rects(): %s" % [tid, _fmt_r(tr)])
		if minf(tr.size.x, tr.size.y) < UI.PHONE_MIN - 0.01:
			bad.append("плитка %s мельче 56: %s" % [tid, _fmt_r(tr)])
		if tid != "hands" and not bool(tp.ph_label_fit(tid)[4]):
			bad.append("подпись плитки %s не помещается: %s" % [tid, str(tp.ph_label_fit(tid)[1])])
		if tid != "hands":                                  # рисунок — та же раскладка, что рисует плитку
			var fit: Array = tp.ph_icon_fit(tid)
			var u: Vector2 = ToolPanel.ph_icon_used(tid) * float(fit[0])
			if float(fit[0]) < ToolPanel.PH_ICON_MIN:
				bad.append("рисунок плитки %s мельче %d: %d" % [tid, ToolPanel.PH_ICON_MIN, fit[0]])
			if u.y > float(fit[1]) + 0.01 or u.x > ToolPanel.PH_TW - 6 + 0.01:
				bad.append("рисунок плитки %s (%d×%d) не в своём месте (%d в высоту)" % [tid, u.x, u.y, fit[1]])
			for ang: float in [7.0, -7.0, 29.0]:                 # покачивание в руке и вздрагивание после ошибки
				var kk: float = minf(1.08, tp.ph_icon_room_k(tid, float(fit[0]), ang))
				var a := deg_to_rad(absf(ang))
				if kk * (u.y * cos(a) + u.x * sin(a)) > float(fit[1]) + 0.01:
					bad.append("рисунок плитки %s при повороте %d° выходит из места" % [tid, ang])
		mine.append(["Tool_" + tid, tr.grow_individual(0, 6, 0, 0)])      # выбранная приподнята на 6
	if not bool(tp.ph_hands_fit()[4]):
		bad.append("подпись кнопки «Руки и глаза» не помещается: %s" % str(tp.ph_hands_fit()[1]))
	var gid: Dictionary = {}                                # инструмент → кучка («hands» — своя)
	for g: Array in tp.ph_groups():
		var gr: Rect2 = g[2]
		var hr := Rect2(gr.position + o, Vector2(gr.size.x, ToolPanel.PH_HEAD_H))
		mine.append(["Head_" + str(g[0]), hr])
		if str(g[1]) != "" and not bool(ToolPanel.ph_head_fit(str(g[1]), gr.size.x)[1]):
			bad.append("заголовок кучки %s шире кучки" % g[0])
		_head_plate_check(tp, g, o, trs, bad)
		for x: String in g[3]:
			gid[x] = g[0]
			if trs.has(x) and trs[x].grow_individual(0, 6, 0, 0).intersection(hr).has_area():
				bad.append("плитка %s (поднятая) заходит на заголовок своей кучки" % x)
	var ks: Array = trs.keys()
	for i in ks.size():                                     # зазоры: в кучке ≥ 8, между кучками и до рук ≥ 16
		for j in range(i + 1, ks.size()):
			var a: Rect2 = trs[ks[i]]
			var b: Rect2 = trs[ks[j]]
			var need: float = UI.PHONE_GAP if gid.get(ks[i], "hands") == gid.get(ks[j], "hands") else 16.0
			if a.grow(need / 2.0 - 0.01).intersection(b.grow(need / 2.0 - 0.01)).has_area():
				bad.append("зазор %s ↔ %s меньше %d" % [ks[i], ks[j], need])
	for m: Array in mine:                                   # заголовки — не на плитках чужих кучек
		if str(m[0]).begins_with("Head_"):
			for tid: String in trs:
				if (trs[tid] as Rect2).grow_individual(0, 6, 0, 0).intersection(m[1]).has_area():
					bad.append("%s заходит на плитку %s" % [m[0], tid])
	var sr := tp.info_rect()
	mine.append(["Strip", Rect2(sr.position + o, sr.size)])
	for m: Array in mine:                                   # полоса — не на плитках и заголовках
		if m[0] != "Strip" and (m[1] as Rect2).intersection(mine[-1][1]).has_area():
			bad.append("полоса пересекает %s" % m[0])
	var isz: Array = tp.tiles.keys().filter(func(x: String) -> bool: return x != "hands").map(
		func(x: String) -> int: return int(tp.ph_icon_fit(x)[0]))
	lay_info = "рисунки кучек %d…%d, плиток %d, полоса %s, препятствий %d (%s), сноска %s" % [isz.min(), isz.max(),
		tp.tiles.size(), _fmt_r(sr), obst.size(),
		", ".join(obst.map(func(x: Array) -> String: return str(x[0]))), _fmt_r(tp.note_rect())]
	for m: Array in mine:
		for ob: Array in obst:
			var a: Rect2 = m[1]
			var b: Rect2 = ob[1]
			if a.intersection(b).has_area():
				bad.append("%s пересекает %s (%s / %s)" % [m[0], ob[0], _fmt_r(a), _fmt_r(b)])
			elif a.grow(UI.PHONE_GAP - 0.01).intersection(b).has_area() and not str(ob[0]).begins_with("Spot_"):
				bad.append("%s ближе 8 к %s (%s / %s)" % [m[0], ob[0], _fmt_r(a), _fmt_r(b)])
	var instr := Loc.t(scr.cur_step().get("instr", ""))
	var js: GDScript = scr.get_script()
	var sz: int = js.instr_size(instr, -1, scr.ph_instr_room())
	var end_y: float = js.INSTR_Y + js.instr_h(instr, sz) + o.y
	if scr.chair.visible and end_y > cr.position.y:
		bad.append("текст шага (низ %d) заходит на коляску (верх %d)" % [end_y, cr.position.y])
	var nr := tp.note_rect()
	if nr.has_area():
		nr.position += o
		var pid: String = tp.note_pid()
		for m: Array in mine.slice(0, mine.size() - 1) + [["Chair", cr]] + obst.filter(
				func(x: Array) -> bool: return x[0] in ["ZoomIn", "ZoomOut", "Notes", "Spot_" + pid] or str(x[0]).begins_with("Part_")):
			if nr.intersection(m[1]).has_area():
				bad.append("сноска %s пересекает %s (%s / %s)" % [pid, m[0], _fmt_r(nr), _fmt_r(m[1])])
		if nr.position.y < ToolPanel.PH_NOTE_TOP - 0.5:
			bad.append("сноска %s выше y 70: %s" % [pid, _fmt_r(nr)])
	return bad


## Компьютер, обычный ремонт (28.11): кнопка рук и плитки кучек — по tile_rects(), зазор в кучке ≥ 6, между кучками и до
## рук ≥ 14, подписи и заголовки помещаются, рисунок ≥ 40 (ph_icon_fit), заголовки не под поднятой плиткой; плитки,
## заголовки и карточка не задевают коляску (окно), кружки деталей, «+»/«−», строки деталей, колонку Барти, пузырь
## клиента, «СНОСКИ МАНУАЛА» (карточка обтекает её углом); карточка вмещает текст (pc_card) — для каждого инструмента
## (в руке и наведённого), каждой сноски задания, подсказки обучения и общей, и кегль не мельче прежней карточки
## 642×108 (pc_old_*). Возврат — нарушения.
static func pc_repair_layout(scr: Node) -> PackedStringArray:
	var bad: PackedStringArray = []
	lay_info = ""
	if scr == null or scr.get("phase") != "repair" or scr.get("tools") == null or scr.get("mini") != null:
		return bad
	var tp: ToolPanel = scr.tools
	if not tp.grouped() or UI.phone():
		return bad
	var g_ := ToolPanel.geo()
	var o: Vector2 = scr.get_global_transform().origin
	var obst: Array = []
	var nb: Control = scr.get_node_or_null("Notes")
	for b: Control in scr._part_btns:
		obst.append([str(b.name), b.get_global_rect()])
	for zn: String in ["ZoomIn", "ZoomOut"]:
		var z: Control = scr.get_node_or_null(zn)
		if z and z.visible:
			obst.append([zn, z.get_global_rect()])
	var cr: Rect2 = scr.chair.get_global_rect()
	if scr.chair.visible:
		obst.append(["Chair", cr])
		for sp: Array in scr.chair.spots():
			var c: Vector2 = Vector2(sp[1], sp[2]) + scr.chair.get_parent().global_position
			obst.append(["Spot_" + str(sp[0]), Rect2(c - Vector2(sp[3], sp[3]), Vector2(sp[3], sp[3]) * 2.0)])
	var cb: Rect2 = scr._client_bubble.client_rect()
	if cb.has_area() and scr._client_bubble.visible:
		obst.append(["ClientBubble", Rect2(cb.position + o, cb.size)])
	var mc: Rect2 = scr._mentor.col
	if mc.has_area() and not tp.pc_hides_mentor():       # карточка выросла — пузырь Барти скрыт
		obst.append(["MentorCol", Rect2(mc.position + o, mc.size)])
	var card := Rect2(tp.info_rect().position + o, tp.info_rect().size)
	var want_r := tp.tile_rects()
	var trs: Dictionary = {}
	var mine: Array = []
	for tid: String in tp.tiles:
		var tr: Rect2 = (tp.tiles[tid] as Control).get_global_rect()
		trs[tid] = tr
		if not want_r.has(tid) or not tr.is_equal_approx(Rect2(want_r[tid].position + o, want_r[tid].size)):
			bad.append("плитка %s не на своём месте tile_rects(): %s" % [tid, _fmt_r(tr)])
		if tid == "hands":
			if not bool(tp.ph_hands_fit()[4]):
				bad.append("подпись кнопки «Руки и глаза» не помещается: %s" % str(tp.ph_hands_fit()[1]))
		else:
			if not bool(tp.ph_label_fit(tid)[4]):
				bad.append("подпись плитки %s не помещается: %s" % [tid, str(tp.ph_label_fit(tid)[1])])
			var fit: Array = tp.ph_icon_fit(tid)
			if float(fit[0]) < float(g_["icon_min"]):
				bad.append("рисунок плитки %s мельче %d: %d" % [tid, g_["icon_min"], fit[0]])
			var u: Vector2 = ToolPanel.ph_icon_used(tid) * float(fit[0])
			for ang: float in [0.0, 7.0, 29.0]:
				var kk: float = minf(1.0 + float(g_["grow"]) if ang != 0.0 else 1.0, tp.ph_icon_room_k(tid, float(fit[0]), ang))
				var a := deg_to_rad(ang)
				if kk * (u.y * cos(a) + u.x * sin(a)) > float(fit[1]) + 0.01:
					bad.append("рисунок плитки %s при повороте %d° выходит из места" % [tid, ang])
		mine.append(["Tool_" + tid, tr.grow_individual(0, 6, 0, 0)])
	var gid: Dictionary = {}
	for g: Array in tp.ph_groups():
		var gr: Rect2 = g[2]
		var hr := Rect2(gr.position + o, Vector2(gr.size.x, float(g_["head_h"])))
		mine.append(["Head_" + str(g[0]), hr])
		if str(g[1]) != "" and not bool(ToolPanel.ph_head_fit(str(g[1]), gr.size.x)[1]):
			bad.append("заголовок кучки %s не помещается" % g[0])
		_head_plate_check(tp, g, o, trs, bad)
		for x: String in g[3]:
			gid[x] = g[0]
	var ks: Array = trs.keys()
	for i in ks.size():
		for j in range(i + 1, ks.size()):
			var a: Rect2 = trs[ks[i]]
			var b: Rect2 = trs[ks[j]]
			var need: float = float(g_["gin"]) if gid.get(ks[i], "hands") == gid.get(ks[j], "hands") else float(g_["ggrp"])
			if a.grow(need / 2.0 - 0.01).intersection(b.grow(need / 2.0 - 0.01)).has_area():
				bad.append("зазор %s ↔ %s меньше %d" % [ks[i], ks[j], need])
	for m: Array in mine:
		if str(m[0]).begins_with("Head_"):
			for tid: String in trs:
				if (trs[tid] as Rect2).grow_individual(0, 6, 0, 0).intersection(m[1]).has_area():
					bad.append("%s заходит на плитку %s" % [m[0], tid])
	mine.append(["Card", card])
	if nb:
		obst.append(["Notes", nb.get_global_rect()])
	for m: Array in mine:
		for ob: Array in obst:
			if (m[1] as Rect2).intersection(ob[1]).has_area():
				if m[0] == "Card" and ob[0] == "Notes":       # кнопка — в вырезе карточки: текст её обтекает
					var cn: Vector2 = tp.pc_corner() + card.position
					if tp.pc_corner() == Vector2.ZERO or ob[1].position.x < cn.x or ob[1].position.y < cn.y:
						bad.append("карточка заходит на «СНОСКИ МАНУАЛА»")
					continue
				bad.append("%s пересекает %s (%s / %s)" % [m[0], ob[0], _fmt_r(m[1]), _fmt_r(ob[1])])
		if m[0] != "Card" and (m[1] as Rect2).intersection(card).has_area():
			bad.append("%s пересекает карточку" % m[0])
	# карточка: всё содержимое помещается и не мельче прежней карточки 642×108 (высота — по содержимому, pc_need_h)
	var job: Dictionary = scr.job
	var n_tool := 0
	var grown := 0
	var whats: Array = [["hint"]]
	for tid: String in Content.tools:
		for in_hand: bool in [true, false]:
			whats.append(["tool", tid, in_hand])
	for pid: String in Content.manual_notes.get(job["id"], {}):
		whats.append(["note", pid])
	if tp.job_screen.tutor_step().size() > 0:
		whats.append(["tutor"])
	for w: Array in whats:
		var hh: float = tp.pc_need_h(w)
		var d: Dictionary = tp.pc_card_lay(w, hh)
		n_tool += 1
		if hh > ToolPanel.PC_CARD.size.y + 0.5:
			grown += 1
		if not bool(d["ok"]) or not bool(d["ge_old"]):
			bad.append("карточка: %s — %s (высота %d из %d)" % [str(w), str(d), hh, tp.pc_max_h()])
		var top: float = ToolPanel.PC_CARD.end.y - hh + o.y
		if hh > ToolPanel.PC_CARD.size.y + 0.5 and top < mc.position.y + o.y - 0.5 and mc.has_area():
			bad.append("карточка %s выше колонки Барти" % str(w))
	var labs: PackedStringArray = []                       # подписи: кегль и строки («-» на конце — перенос)
	for tid: String in tp.tiles:
		if tid != "hands":
			var lf: Array = tp.ph_label_fit(tid)
			var cut := ""
			for ln: String in lf[1]:
				if ln.ends_with("-"):                          # перенос: ширина слова целиком кеглем 9 и место
					var word: String = (ToolPanel.PH_LABEL[tid][1 if Loc.code == "en" else 0] as String).replace("|", "")
					for wd: String in word.split(" "):
						if wd.begins_with(ln.trim_suffix("-")):
							cut = " (целиком кеглем 9 — %.1f из %.1f)" % [UI.px_width(wd, 9, true), ToolPanel.geo()["tw"] - 6]
			labs.append("%s %d %s%s" % [tid, lf[0], "/".join(lf[1]), cut])
	lines_pc_labels = ", ".join(labs)
	lay_info = "ПК: плиток %d, рисунки %d…%d, карточка %s, вариантов карточки %d (выше 156 — %d), препятствий %d" % [
		tp.tiles.size(), tp.tiles.keys().filter(func(x: String) -> bool: return x != "hands").map(
		func(x: String) -> int: return int(tp.ph_icon_fit(x)[0])).min(), tp.tiles.keys().filter(
		func(x: String) -> bool: return x != "hands").map(func(x: String) -> int: return int(tp.ph_icon_fit(x)[0])).max(),
		_fmt_r(card), n_tool, grown, obst.size()]
	return bad


## Кнопка звука (28.11: значок «без звука» лежал на флажке; теперь выключатель, как M, всегда в шапке): при включённом
## и выключенном звуке её прямоугольник не пересекает ни одну кнопку шапки (верх 56; телефон — и зазор ≥ 8) и текст
## названия/бренда шапки (TopBar.text_rects), на телефоне цель ≥ 56 — на всех ключевых экранах, RU/EN, ПК и телефон.
## На первом экране каждого прохода — нажатие выключает и включает звук.
## 1.12 (вторая внешняя проверка, Q8): ещё 125 % (браузер по умолчанию), 150 % и «лёгкий» шрифт (EN 125 %); нажатия —
## настоящим щелчком мыши (_click_slow), не сигналом pressed; окна Гильдии (мануал, спека) — тоже.
## Возврат: [проверено, нарушения].
## Перебор сокращён (самопроверка — не дольше ~2 мин сверх прежнего): 100 % — все ключевые экраны, как было; 125 %,
## 150 % и «лёгкий» — экраны с самой плотной шапкой (MUTE_SAMPLE).
const MUTE_COMBOS := [[0, false, "ru"], [0, false, "en"], [2, false, "ru"], [2, false, "en"], [3, false, "ru"],
	[3, false, "en"], [2, true, "en"]]
## 1.12 (третья внешняя проверка, G6): модальный проход Б1 — [размер текста, «лёгкий», язык].
const MUTE_MODAL_COMBOS := [[0, false, "ru"], [3, false, "ru"], [2, true, "en"]]
## 05.12 (четвёртая внешняя проверка, H10): ещё экран провала Гильдии, окно спецификации, концовка и титры.
const MUTE_SAMPLE := ["title", "hub", "job_flat_diagnose", "job_flat_repair", "mini_pump", "garage_open", "result_lift",
	"guild_open", "tech_ops", "tech_manual", "exam_ticket", "seat_fit_troll", "seat_quiz_q1", "settings_access",
	"tech_failed", "tech_spec", "ending", "credits"]


func mute_check(runner: Node) -> Array:
	R = runner
	_ensure_stager()
	var t0: int = UI._touch
	var p0: int = UI._phone
	var vol0: Dictionary = Settings.vol.duplicate()
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var n := 0
	var bad: PackedStringArray = []
	Engine.time_scale = 25.0
	for ph: bool in [false, true]:
		UI._touch = 1 if ph else 0
		UI.set_phone(ph)
		for cb: Array in MUTE_COMBOS:
			var lang: String = cb[2]
			Settings.a11y["text"] = cb[0]
			Settings.a11y["font"] = cb[1]
			UI.clear_font_cache()
			SaveGame.reset()
			var pressed_ok := false
			_close_overlays()                          # окна прошлых состояний ловили бы настоящий щелчок
			for name: String in (["title"] + KEY_STATES) if cb[0] == 0 and not cb[1] else MUTE_SAMPLE:
				SaveGame.tutorial_skipped = true
				Settings.lang = lang
				Loc.code = lang
				var sname: String = "title_en" if lang == "en" and name == "title" else name
				await _stager.stage(sname)
				Settings.lang = lang
				Loc.code = lang
				for off: bool in [true, false]:
					Settings.vol["on"] = not off
					Settings.vol["master"] = 0.8
					Settings.changed.emit("vol")
					await R._frames(2)
					var scr: Node = Nav.current
					var so: IconButton = null
					for c: Node in scr.find_children("Sound", "IconButton", true, false):
						so = c
					if so == null or not so.is_visible_in_tree():
						continue
					n += 1
					var tag := "%s %s %d%%%s %s (%s)" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][cb[0]],
						" лёгкий" if cb[1] else "", name, "выкл" if off else "вкл"]
					var mr: Rect2 = so.get_global_rect()
					if ph and minf(mr.size.x, mr.size.y) < UI.PHONE_MIN - 0.01:
						bad.append("%s: кнопка звука мельче 56: %s" % [tag, _fmt_r(mr)])
					for c: Node in scr.find_children("*", "BaseButton", true, false):
						var b := c as Control
						if b == so or not b.is_visible_in_tree() or (b as BaseButton).disabled:
							continue
						var br := b.get_global_rect()
						if br.position.y < 56 and br.grow((UI.PHONE_GAP if ph else 0.0) - 0.01).intersects(mr):
							bad.append("%s: кнопка звука %s на/вплотную к кнопке %s %s" % [tag, _fmt_r(mr), b.name, _fmt_r(br)])
					for c: Node in scr.find_children("TopBar", "TopBar", true, false):
						var tb := c as TopBar
						for tr: Rect2 in tb.text_rects:
							var g := Rect2(tr.position + tb.get_global_transform().origin, tr.size)
							if g.intersects(mr):
								bad.append("%s: кнопка звука %s на тексте шапки %s" % [tag, _fmt_r(mr), _fmt_r(g)])
					if not pressed_ok and not off:                 # нажатие = M: выключить и включить (настоящий щелчок)
						var sc := so.get_global_rect().get_center()
						await _click_slow(sc)
						var m1 := IconButton.muted()
						await _click_slow(sc)
						var m2 := IconButton.muted()
						Settings.vol["master"] = 0.0             # выключено общей громкостью — нажатие включает
						Settings.changed.emit("vol")
						await _click_slow(sc)
						var m3 := IconButton.muted()
						if not (m1 and not m2 and not m3):
							bad.append("%s: нажатие кнопки звука: выкл %s, вкл %s, из «общая 0» %s" % [tag, m1, not m2, not m3])
						# 30.11 (аудит, Б4; внешняя проверка R5): «общая 0» — и клавиша M, и кнопка включают звук одним
						# нажатием (одна функция), «Звук включён» только при звуке
						for how: String in ["M", "кнопка"]:
							Settings.vol["on"] = true
							Settings.vol["master"] = 0.0
							Settings.changed.emit("vol")
							if how == "M":
								Nav._toggle_sound_key()
							else:
								await _click_slow(sc)
							if IconButton.muted() or Nav.toast.text != "Звук включён":
								bad.append("%s: «общая 0» → %s: без звука %s, сообщение «%s»" % [tag, how, IconButton.muted(),
									Nav.toast.text])
						pressed_ok = true
				_stager.unstage(sname)
	# 30.11 (аудит, Б1): кнопка звука — поверх окон экрана задания (мини-игра, «СНОСКИ МАНУАЛА»): настоящий щелчок
	# 1.12 (третья внешняя проверка, G6): явный перебор настроек — RU 100 %, RU 150 %, EN 125 % «лёгкий» (раньше — что
	# осталось от последнего MUTE_COMBOS); после прохода — прежние (ниже)
	for mc: Array in MUTE_MODAL_COMBOS:
		for ph: bool in [false, true]:
			UI._touch = 1 if ph else 0
			UI.set_phone(ph)
			Settings.a11y["text"] = mc[0]
			Settings.a11y["font"] = mc[1]
			UI.clear_font_cache()
			Settings.lang = mc[2]
			Loc.code = mc[2]
			var mtag := "%s %d%%%s" % [mc[2], [100, 112, 125, 150][mc[0]], " лёгкий" if mc[1] else ""]
			# garage_open — внешняя проверка R4; tech_manual, tech_spec — окна Гильдии (вторая внешняя проверка, Q8)
			for st_name: String in ["mini_pump", "job_flat_repair", "garage_open", "tech_manual", "tech_spec"]:
				if Share.dlg != null:                  # окна от прошлых состояний (share_*) — иначе ловят настоящий щелчок
					Share._close_dlg()
				if Nav.settings != null:
					Nav.close_settings()
				if Nav.feedback != null:
					Nav.feedback.close()
				if Nav.help != null:
					Nav.toggle_help()
				Settings.vol["on"] = true
				Settings.vol["master"] = 0.8
				Settings.changed.emit("vol")
				await _stager.stage(st_name)
				Settings.lang = mc[2]
				Loc.code = mc[2]
				var scr: Node = Nav.current
				if st_name == "job_flat_repair":
					scr.open_notes()
				await R._frames(2)
				var so: Control = scr.get_node_or_null("Sound") as Control
				n += 1
				if so == null:
					bad.append("%s %s: нет кнопки звука" % [("телефон " if ph else "ПК ") + mtag, st_name])
					continue
				# сверху ли кнопка звука: ни один узел, добавленный экрану после неё (окна, слои), не ловит мышь в её центре
				# (щелчок мышью в headless-самопроверке до кнопок шапки не доходит — проверка по дереву)
				var pt := so.get_global_rect().get_center()
				var cover: Array = []
				for k in range(so.get_index() + 1, scr.get_child_count()):
					var sib := scr.get_child(k) as Control
					if sib == null or not sib.is_visible_in_tree():
						continue
					for cc: Node in [sib] + sib.find_children("*", "Control", true, false):
						var ctl := cc as Control
						if ctl and ctl.is_visible_in_tree() and ctl.mouse_filter != Control.MOUSE_FILTER_IGNORE 							and ctl.get_global_rect().has_point(pt):
							cover.append(str(ctl.name))
				if not cover.is_empty():
					bad.append("%s %s (окно %s): кнопку звука закрывает %s" % [("телефон " if ph else "ПК ") + mtag, st_name, scr.modal(), cover])
				var was := IconButton.muted()
				if st_name == "garage_open":
					# 30.11 (внешняя проверка R4, R16.2): карточка Гаража — значки шапки поверх неё (game.py: ⚑, RU/EN, ◂, ⚙
					# проверяются раньше click_garage). Настоящий щелчок по координатам кнопки звука: звук переключён,
					# карточка не закрылась; клавиатура/чтец — только видимые пункты, не спрятанные под окном
					var tagg := "%s garage_open" % (("телефон " if ph else "ПК ") + mtag)
					for it: Control in A11y.kb_items():
						if not it.is_visible_in_tree():
							bad.append("%s: в обходе клавиатуры невидимый пункт %s" % [tagg, it.name])
							continue
						if not scr.is_ancestor_of(it):
							continue
						var hid := false
						var ip := it.get_global_rect().get_center()
						var top := it
						while top.get_parent() != scr and top.get_parent() is Control:
							top = top.get_parent() as Control
						for k in range(top.get_index() + 1, scr.get_child_count()):
							var sib := scr.get_child(k) as Control
							if sib and sib.is_visible_in_tree() and sib.mouse_filter != Control.MOUSE_FILTER_IGNORE \
									and sib.get_global_rect().has_point(ip):
								hid = true
						if hid:
							bad.append("%s: пункт обхода %s под окном карточки" % [tagg, it.name])
					await _click_slow(so.get_global_rect().get_center())
					if IconButton.muted() == was or int(scr.open_idx) < 0:
						bad.append("%s: щелчок по кнопке звука — звук %s → %s, карточка %s" % [tagg, not was,
							not IconButton.muted(), "открыта" if int(scr.open_idx) >= 0 else "ЗАКРЫЛАСЬ"])
					_stager.unstage(st_name)
					continue
				await _click_slow(so.get_global_rect().get_center())   # 1.12 (Q8): настоящий щелчок, не сигнал pressed
				if IconButton.muted() == was:
					bad.append("%s %s (окно %s): щелчок по кнопке звука не переключил звук" % [("телефон " if ph else "ПК ") + mtag,
						st_name, scr.modal() if scr.has_method("modal") else "?"])
				if scr.has_method("modal") and scr.modal() == null and st_name.begins_with("tech_"):
					bad.append("%s %s: окно Гильдии закрылось от щелчка по кнопке звука" % [("телефон " if ph else "ПК ") + mtag, st_name])
				if scr.has_method("close_notes"):
					scr.close_notes()
					scr.close_mini()
				_stager.unstage(st_name)
	Engine.time_scale = 1.0
	if Share.dlg != null:                          # окна от состояний — закрыть (дальше идут проверки фокуса)
		Share._close_dlg()
	if Nav.settings != null:
		Nav.close_settings()
	if Nav.feedback != null:
		Nav.feedback.close()
	if Nav.help != null:
		Nav.toggle_help()
	Settings.vol = vol0
	Settings.changed.emit("vol")
	Settings.a11y["text"] = text0
	Settings.a11y["font"] = font0
	UI.clear_font_cache()
	Loc.code = lang0
	Settings.lang = lang0
	UI._touch = t0
	UI._phone = p0
	Settings.changed.emit("phone")
	return [n, bad]


## 1.12 (R7, владелец 01.12, вариант Б): плашка под заголовком кучки — в полосе заголовка, на экране, не на плитках
## (и поднятой выбранной, +6) и кнопке рук; контраст букв к плашке над белым (худший фон под альфой) ≥ 4,5 (WCAG AA).
static var elec_px: Dictionary = {}                  # R12: кегль заголовка ELECTRICAL по видам
static var head_plate_info: Dictionary = {}           # «вид»: [мин. контраст, кучка, левое поле урезано у…]


static func _head_plate_check(_tp: ToolPanel, g: Array, o: Vector2, trs: Dictionary, bad: PackedStringArray) -> void:
	if str(g[1]) == "":
		return
	var gr: Rect2 = g[2]
	var hh: float = ToolPanel.geo()["head_h"]
	var pl := ToolPanel.head_plate(g)
	var plg := Rect2(pl.position + o, pl.size)
	var strip := Rect2(Vector2(0, gr.position.y) + o, Vector2(UI.W, hh))
	if plg.position.y < strip.position.y - 0.01 or plg.end.y > strip.end.y + 0.01 or plg.position.x < -0.01 			or plg.end.x > UI.W + 0.01:
		bad.append("плашка заголовка %s %s вне полосы заголовка/экрана" % [g[0], _fmt_r(plg)])
	for x: String in trs:
		if (trs[x] as Rect2).grow_individual(0, 6, 0, 0).intersection(plg).has_area():
			bad.append("плашка заголовка %s %s на плитке %s" % [g[0], _fmt_r(plg), x])
	var hr: Rect2 = ToolPanel.geo()["hands"]
	if Rect2(hr.position + o, hr.size).intersection(plg).has_area():
		bad.append("плашка заголовка %s на кнопке «Руки и глаза»" % g[0])
	var a := ToolPanel.HEAD_PLATE.a
	var bg := Color(ToolPanel.HEAD_PLATE.r * a + (1.0 - a), ToolPanel.HEAD_PLATE.g * a + (1.0 - a),
		ToolPanel.HEAD_PLATE.b * a + (1.0 - a))
	var cr := contrast(ToolPanel.head_color(g), bg)
	if cr < 4.5:
		bad.append("заголовок кучки %s: контраст к плашке над белым %.2f < 4,5" % [g[0], cr])
	var key := "%s %s" % ["телефон" if UI.phone() else "ПК", Loc.code]
	var inf: Array = head_plate_info.get(key, [99.0, "", []])
	if cr < float(inf[0]):
		inf[0] = cr
		inf[1] = str(g[0])
	if pl.position.x > gr.position.x + 1 - ToolPanel.HEAD_PLATE_PAD + 0.01 and not (inf[2] as Array).has(g[0]):
		(inf[2] as Array).append(g[0])
	head_plate_info[key] = inf


## Плашки заголовков кучек на настоящем экране ремонта: компьютер/телефон × RU/EN × 100/125/150 % × «лёгкий» ×
## «Контрастный фон» (_head_plate_check). Возврат: [проверено кучек, нарушения].
func head_plate_sweep(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var con0: bool = Settings.a11y.get("contrast", false)
	var bad: PackedStringArray = []
	var n := 0
	head_plate_info = {}
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for ph: bool in [false, true]:
		_settings(ph, 0, false, "ru")
		var scr: Node = await _open_repair(["flat", 0])
		for tx: int in [0, 1, 2, 3]:
			for ef: bool in [false, true]:
				for lang: String in ["ru", "en"]:
					for con: bool in [false, true]:
						_settings(ph, tx, ef, lang)
						Settings.a11y["contrast"] = con
						scr.rebuild()
						await R._frames(1)
						var tp: ToolPanel = scr.tools
						var o: Vector2 = scr.get_global_transform().origin
						var trs: Dictionary = {}
						for tid: String in tp.tiles:
							trs[tid] = (tp.tiles[tid] as Control).get_global_rect()
						var b0 := bad.size()
						for g: Array in tp.ph_groups():
							n += 1
							_head_plate_check(tp, g, o, trs, bad)
							if g[0] == "elec" and lang == "en":   # R12 (01.12): ELECTRICS → ELECTRICAL — кегль не мельче прежнего
								var w: float = (g[2] as Rect2).size.x
								var nf: Array = ToolPanel.ph_head_fit(str(g[1]), w)
								var of: Array = ToolPanel.ph_head_fit("ELECTRICS", w)
								var ek := "%s%s" % ["телефон" if ph else "ПК", " лёгкий" if ef else ""]
								elec_px[ek] = "%s %d px (было ELECTRICS %d px), ширина %d из %d" % [str(g[1]), nf[0], of[0],
									roundi(UI.px_width(str(g[1]), nf[0], true)), roundi(w)]
								# ph_head_fit[1] учитывает и высоту строки: у «лёгкого» шрифта она выше полосы при любом слове (так
								# было и с ELECTRICS) — здесь сверяем кегль и ширину
								if int(nf[0]) < int(of[0]) or UI.px_width(str(g[1]), nf[0], true) > w:
									bad.append("заголовок %s: %d px (было %d), шире кучки" % [g[1], nf[0], of[0]])
						for i in range(b0, bad.size()):
							bad[i] = "%s %s %d%%%s%s: %s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
								" лёгкий" if ef else "", " контраст" if con else "", bad[i]]
	Settings.a11y["contrast"] = con0
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	return [n, bad]


## Контраст WCAG двух цветов (sRGB).
static func contrast(c1: Color, c2: Color) -> float:
	var l1 := _lum(c1)
	var l2 := _lum(c2)
	return (maxf(l1, l2) + 0.05) / (minf(l1, l2) + 0.05)


static func _lum(c: Color) -> float:
	var ch := func(v: float) -> float: return v / 12.92 if v <= 0.04045 else pow((v + 0.055) / 1.055, 2.4)
	return 0.2126 * float(ch.call(c.r)) + 0.7152 * float(ch.call(c.g)) + 0.0722 * float(ch.call(c.b))


## Окна поверх экрана от прошлых состояний (коды, настройки, замечание, справка) — закрыть.
func _close_overlays() -> void:
	if Share.dlg != null:
		Share._close_dlg()
	if Nav.settings != null:
		Nav.close_settings()
	if Nav.feedback != null:
		Nav.feedback.close()
	if Nav.help != null:
		Nav.toggle_help()


## Настоящий щелчок мышью: движение, нажатие и отпускание — каждое в своём кадре (кнопка сначала узнаёт наведение).
## Координаты — холста 1280×720 (push_input in_local_coords: без окна у headless размер окна 0).
func _click_slow(pos: Vector2) -> void:
	var m := InputEventMouseMotion.new()
	m.position = pos
	m.global_position = pos
	get_viewport().push_input(m, true)
	await R._frames(2)
	for pressed: bool in [true, false]:
		var e := InputEventMouseButton.new()
		e.button_index = MOUSE_BUTTON_LEFT
		e.pressed = pressed
		e.position = pos
		e.global_position = pos
		get_viewport().push_input(e, true)
		await R._frames(2)


## Плашка сообщений (28.11, владелец: «по размеру текста, а не во всю длину»; закрывала кнопку звука): на ключевых
## экранах × RU/EN × ПК/телефон × текст 100/150 % × (короткое, «Звук выключен», длинное) — прямоугольник
## (Toast.layout) не пересекает ни одну кнопку шапки (верх 56), не выходит за экран, ширина = текст + поля (короче
## полосы, если текст короче), текст влезает в высоту (≤ 50), название игры не закрыто (кроме случаев, когда текст
## левее него не помещается — их список). Возврат: [проверено, нарушения, не влезло, поверх названия].
## 1.12 (вторая внешняя проверка, Q8): ещё 125 % (браузер по умолчанию) и «лёгкий» шрифт (EN 125 %); экран задания
## flat — и с кнопкой «ПРОПУСТИТЬ ОБУЧЕНИЕ ▸» в шапке (обучение не пройдено).
## 12.12 (brief_send, часть Б): и две плашки «браузер не хранит данные» (Settings.VOLATILE_FLASH и …_ASSIGN — длиннее
## прежнего длинного; Nav.volatile_warn: мастерская, ремонт, Гильдия, примерка) — функцией: константы автозагрузки.
static func toast_msgs() -> Array:
	return ["Звук включён", "Звук выключен (M — включить)",
		"Инструмент верный, но не та деталь. Сначала осмотри детали справа, выбери диагноз и только потом бери инструмент.",
		Settings.VOLATILE_FLASH, Settings.VOLATILE_FLASH_ASSIGN]


## 12.12 (часть Б): самый мелкий кегль плашек «не хранит» в проверке — [кегль, где, строк, раскладок] (печать — _vol_print).
var vol_min: Dictionary = {}


func _vol_note(check: String, msg_ru: String, px: int, where: String, nl: int) -> void:
	if msg_ru != Settings.VOLATILE_FLASH and msg_ru != Settings.VOLATILE_FLASH_ASSIGN:
		return
	var k := check + " " + ("VOLATILE_FLASH" if msg_ru == Settings.VOLATILE_FLASH else "VOLATILE_FLASH_ASSIGN")
	if not vol_min.has(k) or px < int(vol_min[k][0]):
		vol_min[k] = [px, where, nl, int(vol_min[k][3]) if vol_min.has(k) else 0]
	vol_min[k][3] = int(vol_min[k][3]) + 1


func _vol_print(check: String) -> void:
	for k: String in vol_min:
		if k.begins_with(check + " "):
			var v: Array = vol_min[k]
			print("ПЛАШКА «НЕ ХРАНИТ» %s: раскладок %d, самый мелкий кегль %d px (%d строк) — %s" % [k, v[3], v[0], v[2], v[1]])
## 01.12: длинное сообщение — нарочно составное (не из словаря; в аудите перевода пропущено, AUDIT_SKIP в selftest_runner);
## раньше в нём было «Цель: Подъёмник сиденья» — по решению владельца 01.12 сообщения об ошибке деталь не называют.
## Плашка выше шапки, которую владелец решил оставить: начало строки «<вид> <язык> <размер>% <экран> «<сообщение>»».
## 30.11: пусто (решение про мелкие «Шаг пропущен…» при 150 % — про шапку экрана задания, jobhead, не про эту проверку).
const TOAST_TALL_KNOWN: Array[String] = []


func toast_check(runner: Node) -> Array:
	R = runner
	_ensure_stager()
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var n := 0
	var bad: PackedStringArray = []
	var tall: PackedStringArray = []
	var over: PackedStringArray = []                # не поместилось левее названия игры — поверх него
	var skip_n := 0
	Engine.time_scale = 25.0
	for ph: bool in [false, true]:
		UI._touch = 1 if ph else 0
		UI.set_phone(ph)
		for cb: Array in [[0, false, "ru"], [0, false, "en"], [2, false, "ru"], [2, false, "en"], [3, false, "ru"],
				[3, false, "en"], [2, true, "en"]]:
			var tx: int = cb[0]
			var lang: String = cb[2]
			Settings.a11y["text"] = tx
			Settings.a11y["font"] = cb[1]
			UI.clear_font_cache()
			SaveGame.reset()
			# 100 и 150 % — все ключевые экраны, как было; 125 % и «лёгкий» — экраны с самой плотной шапкой (MUTE_SAMPLE;
			# перебор сокращён, чтобы самопроверка не росла больше чем на ~2 мин)
			var names: Array = (["title"] + KEY_STATES) if cb[0] != 2 else MUTE_SAMPLE.duplicate()
			for jn: String in KEY_STATES:                # экран задания flat — и с «ПРОПУСТИТЬ ОБУЧЕНИЕ ▸»
				if jn.begins_with("job_flat_"):
					names.append("skip:" + jn)
			for name0: String in names:
				var name := name0.trim_prefix("skip:")
				SaveGame.tutorial_skipped = true
				Settings.lang = lang
				Loc.code = lang
				var sname: String = "title_en" if lang == "en" and name == "title" else name
				await _stager.stage(sname)
				Settings.lang = lang
				Loc.code = lang
				await R._frames(1)
				var scr: Node = Nav.current
				if name0.begins_with("skip:"):            # состояние могло отметить обучение — снова не пройдено
					SaveGame.done.erase("flat")
					SaveGame.tutorial_skipped = false
					var asg: Dictionary = SaveGame.assign      # задание по ссылке (состояния share_*) тоже снимает обучение
					SaveGame.assign = {}
					scr.rebuild()
					await R._frames(1)
					if scr.get_node_or_null("SkipTutorial") == null:
						bad.append("%s %s: обучение не пройдено, а «ПРОПУСТИТЬ ОБУЧЕНИЕ» в шапке нет" % [
							"телефон" if ph else "ПК", name])
					else:
						skip_n += 1
					SaveGame.assign = asg
				Nav.toast.bounds = UI.phone_bounds(scr.toast_bounds())
				var btns: Array = []
				for c: Node in scr.find_children("*", "BaseButton", true, false):
					var b := c as Control
					if b and b.is_visible_in_tree() and b.get_global_rect().position.y < 56:
						btns.append([b.name, b.get_global_rect()])
				for msg: String in toast_msgs():
					Nav.toast.text = msg
					var lay: Array = Nav.toast.layout()
					var r: Rect2 = lay[0]
					var lines: PackedStringArray = lay[2]
					var bd: Array = Nav.toast.band(msg)
					var brr: Rect2 = Nav.toast.brand_rect()
					n += 1
					var tag := "%s %s %d%%%s %s «%s»" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
						" лёгкий" if cb[1] else "", name0, msg.left(20)]
					_vol_note("toast", msg, int(lay[1]), tag, lines.size())
					if r.position.x < -0.5 or r.end.x > UI.W + 0.5:
						bad.append("%s: плашка за экраном %s" % [tag, _fmt_r(r)])
					for b: Array in btns:
						if (b[1] as Rect2).intersects(r):
							bad.append("%s: плашка %s на кнопке %s %s" % [tag, _fmt_r(r), b[0], _fmt_r(b[1])])
					var tw := 0.0
					for ln in lines:
						tw = maxf(tw, UI.text_width(ln, lay[1]))
					var zn: Array = Nav.toast.zone()          # экран задания (30.11): зона до кнопок или поверх названия
					if not zn.is_empty():
						bd = [zn[0], zn[1], false] if not bool(lay[4]) else [zn[2], zn[1], false]
						if bool(lay[4]):
							tw = float(zn[1]) - float(zn[2])
					if absf(r.size.x - minf(float(bd[1]) - float(bd[0]), ceilf(tw + 2 * Toast.PAD))) > 1.0:
						bad.append("%s: ширина %d не по тексту (%d + поля, полоса %d)" % [tag, r.size.x, tw,
							float(bd[1]) - float(bd[0])])
					if zn.is_empty() and brr.has_area() and r.intersects(brr):
						if bool(lay[4]):
							over.append(tag)
						else:
							bad.append("%s: плашка %s на названии игры %s" % [tag, _fmt_r(r), _fmt_r(brr)])
					if r.size.y > (52.5 if not zn.is_empty() else 50.5):   # высота плашки (поверх названия — вся шапка, 52)
						# 30.11 (внешняя проверка R16.3): раньше только печаталось — теперь нарушение, кроме явных
						# известных исключений (TOAST_TALL_KNOWN; сейчас их нет)
						var tl_s := "%s: %d строк кеглем %d" % [tag, lines.size(), lay[1]]
						tall.append(tl_s)
						if not TOAST_TALL_KNOWN.any(func(k: String) -> bool: return tl_s.begins_with(k)):
							bad.append("%s: плашка выше шапки %s" % [tl_s, _fmt_r(r)])
				_stager.unstage(sname)
	# 30.11 (аудит, Б9): недогоревшее сообщение при переходе на экран с теми же bounds — раскладка (кнопки шапки)
	# пересчитывается: подпись перерисовки плашки меняется со сменой экрана
	_settings(false, 0, false, "ru")
	Nav.go("hub")
	await R._frames(2)
	Nav.flash("Звук включён", UI.GHOST, 30.0)
	await R._frames(45)                            # въезд закончился (0,35 с) — подпись больше не меняется от времени
	var sig0: Variant = Nav.toast.get_meta("redraw_sig", [])
	Nav.go("garage")
	Nav.toast.timer = 30.0                         # переход гасит итог хода; здесь — как недогоревшее обычное сообщение
	await R._frames(3)
	n += 1
	if Nav.toast.get_meta("redraw_sig", []) == sig0:
		bad.append("плашка не пересчитана при смене экрана (подпись перерисовки та же)")
	Nav.go("hub")
	await R._frames(2)
	Nav.toast.text = ""
	Engine.time_scale = 1.0
	if Share.dlg != null:
		Share._close_dlg()
	if Nav.settings != null:
		Nav.close_settings()
	if Nav.feedback != null:
		Nav.feedback.close()
	if Nav.help != null:
		Nav.toggle_help()
	Settings.a11y["text"] = text0
	Settings.a11y["font"] = font0
	UI.clear_font_cache()
	Loc.code = lang0
	Settings.lang = lang0
	UI._touch = t0
	UI._phone = p0
	Settings.changed.emit("phone")
	if skip_n == 0:
		bad.append("плашка: ни одного экрана задания с «ПРОПУСТИТЬ ОБУЧЕНИЕ» в шапке")
	_vol_print("toast")
	return [n, bad, tall, over, skip_n]


static func _fmt_r(r: Rect2) -> String:
	return "%d,%d %d×%d" % [roundi(r.position.x), roundi(r.position.y), roundi(r.size.x), roundi(r.size.y)]


## Замер по состояниям: строки отчёта и итог.
func measure(runner: Node, states: Array, langs: Array, on: bool) -> Dictionary:
	R = runner
	_ensure_stager()
	var t0: int = UI._touch
	var p0: int = UI._phone
	UI._touch = 1 if on else t0
	UI.set_phone(on)
	var lang0 := Loc.code
	var voices0: bool = Settings.a11y.get("voices", true)
	Settings.a11y["voices"] = false
	seed(1)
	Figure.idle_t = 1.6
	Engine.time_scale = 25.0
	if Share.dlg != null:                          # окна от прошлого замера — закрыть (эталон снят с чистого старта)
		Share._close_dlg()
	if Nav.settings != null:
		Nav.close_settings()
	if Nav.feedback != null:
		Nav.feedback.close()
	if Nav.help != null:
		Nav.toggle_help()
	await R._frames(2)
	var lines: PackedStringArray = []
	var per: Dictionary = {}
	var tot := {"n": 0, "small": 0, "small_ex": 0, "over": 0, "close": 0, "layout": 0}
	var lay: Dictionary = {}                     # телефон, ремонт: нарушения раскладки плиток/полосы/сноски
	var rects: Dictionary = {}
	for lang: String in langs:
		SaveGame.reset()
		for name: String in states:
			if lang == "ru" and name == "title_en":
				continue
			SaveGame.tutorial_skipped = true
			Settings.lang = lang
			Loc.code = lang
			var sname: String = "title_en" if lang == "en" and name == "title" else name
			await _stager.stage(sname)
			Settings.lang = lang
			Loc.code = lang
			await R._frames(2)
			var ts := targets()
			var an := analyze(name, ts)
			var key := "%s %s" % [lang, name]
			per[key] = {"n": ts.size(), "small": an["small"].size(), "small_ex": an["small_ex"].size(),
				"over": an["over"].size(), "close": an["close"].size()}
			for k: String in ["small", "small_ex", "over", "close"]:
				tot[k] += per[key][k]
			tot["n"] += ts.size()
			var rr: Array = []
			for t: Dictionary in ts:
				var r: Rect2 = t["rect"]
				rr.append([t["name"], roundi(r.position.x), roundi(r.position.y), roundi(r.size.x), roundi(r.size.y)])
			rects[key] = rr
			lines.append("== %s: целей %d, мельче 56: %d (+исключений %d), пересечений %d, зазор < 8: %d" % [key, ts.size(),
				an["small"].size(), an["small_ex"].size(), an["over"].size(), an["close"].size()])
			for t: Dictionary in ts:
				var r: Rect2 = t["rect"]
				var m := minf(r.size.x, r.size.y)
				var mark := "  "
				if m < UI.PHONE_MIN - 0.01:
					mark = "e " if _except(name, t["name"]) != "" else "! "
				lines.append("%s%-6s %-34s %-18s min %d" % [mark, t["kind"], str(t["name"]).left(34), _fmt_r(r), roundi(m)])
			for o: Array in an["over"]:
				lines.append("  X пересечение: %s ↔ %s" % o)
			for o: Array in an["close"]:
				lines.append("  ~ зазор < 8: %s ↔ %s" % o)
			if true:
				var lb := repair_layout(Nav.current) if on else pc_repair_layout(Nav.current)
				if lay_info != "":
					lines.append("  L раскладка ремонта сверена: " + lay_info)
					if not on and lines_pc_labels != "":
						lines.append("  L подписи плиток: " + lines_pc_labels)
				if not lb.is_empty():
					lay[key] = lb
					tot["layout"] += lb.size()
					for x: String in lb:
						lines.append("  L раскладка ремонта: " + x)
			_stager.unstage(sname)
	Engine.time_scale = 1.0
	Loc.code = lang0
	Settings.lang = lang0
	Settings.a11y["voices"] = voices0
	UI._touch = t0
	UI._phone = p0
	Settings.changed.emit("phone")
	return {"lines": lines, "per": per, "tot": tot, "rects": rects, "layout": lay}


static func summary(on: bool, d: Dictionary) -> String:
	var t: Dictionary = d["tot"]
	return "PHONE TARGETS (%s): состояний %d, целей %d, мельче 56: %d (исключений %d), пересечений: %d, зазор < 8: %d%s" % [
		"телефон" if on else "выкл", d["per"].size(), t["n"], t["small"], t["small_ex"], t["over"], t["close"],
		"; раскладка ремонта (рук, кучки, полоса, сноска): нарушений %d" % t["layout"] if on else ""]


static func write_out(fname: String, text: String) -> void:
	var out := ProjectSettings.globalize_path("res://tests/out")
	DirAccess.make_dir_recursive_absolute(out)
	var f := FileAccess.open(out.path_join(fname), FileAccess.WRITE)
	f.store_string(text)
	f.close()


## Самопроверка: телефон на ключевых экранах — мельче 56 (кроме исключений) и пересечений нет; выключен — размеры
## и места целей как в эталоне tests/phone_off_ref.json (записан до телефонной раскладки).
func run(runner: Node) -> String:
	R = runner
	var on := await measure(runner, KEY_STATES, ["ru"], true)
	write_out("phone_targets_1.txt", "\n".join(on["lines"]) + "\n")
	for key: String in on["per"]:
		var p: Dictionary = on["per"][key]
		if p["small"] > 0 or p["over"] > 0:
			R.err("телефон %s: мельче 56 — %d, пересечений — %d (tests/out/phone_targets_1.txt)" % [key, p["small"], p["over"]])
	for key: String in on["layout"]:
		R.err("телефон %s, раскладка ремонта: %s" % [key, "; ".join(on["layout"][key])])
	var text0: int = Settings.a11y.get("text", 0)          # ремонт при тексте 125 и 150 %, RU и EN
	var n_big := 0
	var n_lay := 0
	for tx: int in [2, 3]:
		Settings.a11y["text"] = tx
		UI.clear_font_cache()
		var bg := await measure(runner, REP_STATES, ["ru", "en"], true)
		write_out("phone_targets_1_text%d.txt" % tx, "
".join(bg["lines"]) + "
")
		n_big += bg["per"].size()
		n_lay += int(bg["tot"]["layout"])
		for key: String in bg["per"]:
			var p: Dictionary = bg["per"][key]
			if p["small"] > 0 or p["over"] > 0:
				R.err("телефон, текст %d %%, %s: мельче 56 — %d, пересечений — %d" % [[100, 112, 125, 150][tx], key, p["small"], p["over"]])
		for key: String in bg["layout"]:
			R.err("телефон, текст %d %%, %s, раскладка ремонта: %s" % [[100, 112, 125, 150][tx], key,
				"; ".join(bg["layout"][key])])
	Settings.a11y["text"] = text0
	UI.clear_font_cache()
	var ref_path := "res://tests/phone_off_ref.json"
	var n_off := 0
	var n_diff := 0
	var n_sound := 0
	if not FileAccess.file_exists(ref_path):
		R.err("нет tests/phone_off_ref.json (… --only phone-ref)")
	else:
		var ref: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ref_path))
		var states: Array = []
		for key: String in ref:
			if key.begins_with("ru "):
				states.append(key.substr(3))
		var off := await measure(runner, states, ["ru"], false)
		n_sound = 0
		for key: String in ref:
			if not off["rects"].has(key):
				continue
			n_off += 1
			var rows_now: Array = (off["rects"][key] as Array).filter(func(r: Array) -> bool: return r[0] != "Sound")
			if rows_now.size() != (off["rects"][key] as Array).size():
				n_sound += 1                      # кнопка звука в шапке (28.11) — новая цель; остальные — как в эталоне
			if _norm(rows_now) != _norm(ref[key]):
				n_diff += 1
				R.err("телефон выключен, %s: цели не как были\n  было  %s\n  стало %s" % [key, JSON.stringify(ref[key]),
					JSON.stringify(off["rects"][key])])
	var n_pc := 0                                          # компьютер (28.11): ремонт с кучками при 100/125/150 %, RU и EN
	var n_pc_lay := 0
	for tx: int in [0, 2, 3]:
		Settings.a11y["text"] = tx
		UI.clear_font_cache()
		var pc := await measure(runner, REP_STATES, ["ru", "en"], false)
		write_out("pc_repair_text%d.txt" % tx, "
".join(pc["lines"]) + "
")
		n_pc += pc["per"].size()
		n_pc_lay += int(pc["tot"]["layout"])
		for key: String in pc["layout"]:
			R.err("компьютер, текст %d %%, %s, раскладка ремонта: %s" % [[100, 112, 125, 150][tx], key,
				"; ".join(pc["layout"][key])])
	Settings.a11y["text"] = text0
	UI.clear_font_cache()
	return summary(true, on) + "; ремонт при тексте 125/150 %%: состояний %d, нарушений раскладки %d" % [n_big, n_lay] + 		"; компьютер, ремонт с кучками (100/125/150 %%, RU/EN): состояний %d, нарушений %d" % [n_pc, n_pc_lay] + 		"; выключен: %d состояний как эталон (расхождений %d; с новой кнопкой звука, без неё как было — %d)" % [n_off, n_diff,
		n_sound]


## Кегли текста Кабинета посадки (seating.gd text_sizes): каждый урок, клиент, вопрос — при RU/EN, 100/112/125/150 %,
## обычный и «лёгкий» шрифт; у примерки — и подписи кнопок клиентов («cases»: портрет/кегль, 0 — без портрета).
## Ключ «ru 150 lesson 3» → {lesson|warn|q|say|cases: кегль}.
##   … --only seat-sizes [--phone 0|1]  → tests/out/seat_sizes_<0|1>.json
func seat_sizes(runner: Node, on: bool) -> Dictionary:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	UI._touch = 1 if on else t0
	UI._phone = 1 if on else 0                    # не set_phone: при _phone = −1 (не определён) set_phone(false) ничего
	Settings.changed.emit("phone")                # не ставил, и без окна телефон определялся сам (21.11)
	var keep := [Settings.lang, Loc.code, Settings.a11y.get("text", 0), Settings.a11y.get("font", false)]
	var instant0: bool = Settings.a11y.get("instant", false)
	Settings.a11y["instant"] = true
	var out := {}
	for lang: String in ["ru", "en"]:
		for t: int in [0, 1, 2, 3]:
			for easy: bool in [false, true]:
				Settings.lang = lang
				Loc.code = lang
				Settings.a11y["text"] = t
				Settings.a11y["font"] = easy
				UI.clear_font_cache()
				SaveGame.reset()
				SaveGame.done["flat"] = true
				Nav.go("seating")
				await R._frames(3)
				var scr: Node = Nav.current
				scr.quiz = Content.seating["quiz"].duplicate(true)
				var pre := "%s %d%s" % [lang, [100, 112, 125, 150][t], " easy" if easy else ""]
				for i in scr.lessons().size():
					scr.pick_lesson(i)
					await R._frames(2)
					if not on:                                # компьютер: значки в списке (без окна _draw кнопок нет)
						scr.desk_icon("lessons")
					var row: Dictionary = scr.text_sizes.duplicate()
					if on:                                    # телефон: подпись кнопки урока — «значок/кегль/строк» (25.11:
						var lt := "%d. %s" % [i + 1, Loc.t(scr.lessons()[i]["title"])]   # кнопки 48; 56 — для сравнения)
						for hh: float in [48.0, 56.0]:
							var f: Array = scr._row_fit(lt, 234.0, 15, false, i < 7, hh, hh < 56.0)
							row["row%d" % int(hh)] = "%d/%d/%d" % [int(f[0]), int(f[1]), (f[2] as PackedStringArray).size()]
					out["%s lesson %d" % [pre, i + 1]] = row
				scr.set_tab("fit")
				for i in scr.cases().size():
					scr.pick_case(i)
					await R._frames(2)
					if not on:
						scr.desk_icon("fit")
					out["%s fit %d" % [pre, i + 1]] = scr.text_sizes.duplicate()
				for c: Dictionary in scr.cases():             # все клиенты пройдены — подписи «✔ Имя» (длиннее)
					SaveGame.seat_done[c["id"]] = true
				scr.refresh()
				await R._frames(2)
				if not on:
					scr.desk_icon("fit")
				out["%s fit done" % pre] = scr.text_sizes.duplicate()
				SaveGame.seat_done.clear()
				scr.set_tab("quiz")
				for i in scr.quiz.size():
					scr.quiz_i = i
					scr.refresh()
					await R._frames(2)
					out["%s quiz %d" % [pre, i + 1]] = scr.text_sizes.duplicate()
	Settings.lang = keep[0]
	Loc.code = keep[1]
	Settings.a11y["text"] = keep[2]
	Settings.a11y["font"] = keep[3]
	Settings.a11y["instant"] = instant0
	UI.clear_font_cache()
	UI._touch = t0
	UI._phone = p0
	Settings.changed.emit("phone")
	return out


## Телефон, про-задания 13–16 шагов (3 столбца): кегли карточек шагов (наименьший/наибольший, строк до), пузырь и
## коляска в левой колонке — при RU/EN, 100/112/125/150 %, обычный и «лёгкий» шрифт.
##   … --only tech-sizes  → tests/out/tech_sizes_1.json; ключ «ru 150 easy t_battery» → {fs_min, fs_max, lines_max, …}
func tech_sizes(runner: Node) -> Dictionary:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	UI._touch = 1
	UI.set_phone(true)
	var keep := [Settings.lang, Loc.code, Settings.a11y.get("text", 0), Settings.a11y.get("font", false)]
	var instant0: bool = Settings.a11y.get("instant", false)
	Settings.a11y["instant"] = true
	var out := {}
	for lang: String in ["ru", "en"]:
		for t: int in [0, 1, 2, 3]:
			for easy: bool in [false, true]:
				Settings.lang = lang
				Loc.code = lang
				Settings.a11y["text"] = t
				Settings.a11y["font"] = easy
				UI.clear_font_cache()
				for jid: String in ["t_battery", "t_battery_q6", "t_pulse6", "t_q6brake"]:
					Nav.go("tech", {"job": jid})
					await R._frames(3)
					var scr: Node = Nav.current
					var fss: Array = scr.op_fs.values().map(func(v: Array) -> int: return v[0])
					var lns: Array = scr.op_fs.values().map(func(v: Array) -> int: return v[1])
					var mb: SpeechBubble = scr.get_node("MentorBubble")
					out["%s %d%s %s" % [lang, [100, 112, 125, 150][t], " easy" if easy else "", jid]] = {
						"steps": scr.step_order.size(), "fs_min": fss.min(), "fs_max": fss.max(), "lines_max": lns.max(),
						"op0": str(scr.op_rect(0)), "bubble": str(Rect2(mb.side.position, Vector2(mb.side.size.x,
						mb.side_height()))), "bubble_fs": mb.side_layout()[1], "chair": str(scr.chair.get_rect())}
	Settings.lang = keep[0]
	Loc.code = keep[1]
	Settings.a11y["text"] = keep[2]
	Settings.a11y["font"] = keep[3]
	Settings.a11y["instant"] = instant0
	UI.clear_font_cache()
	UI._touch = t0
	UI._phone = p0
	Settings.changed.emit("phone")
	return out


## Строки целей с числами целыми (JSON читает их как float).
static func _norm(rows: Array) -> String:
	var out: PackedStringArray = []
	for r: Array in rows:
		out.append("%s %d %d %d %d" % [r[0], int(r[1]), int(r[2]), int(r[3]), int(r[4])])
	return "|".join(out)


## Итог шага ремонта. Телефон (28.11): в полосе над плитками, последний шаг — под кнопкой проверки; все варианты
## заданий × шаги со сноской × RU/EN × 100/125/150 % × обычный/лёгкий шрифт — полоса не на тексте шага, текст целиком
## кеглем SN_PH_SIZE, сколько раз полоса выросла и зашла на окно коляски. Компьютер (29.11): итог — в шапке (настоящий
## ход: не на экране, в шапке, та же фраза чтеца, гаснет от нажатия). Возврат: [проверено, нарушения, счёт, замеры].
func stepnote_check(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var n := 0
	var bad: PackedStringArray = []
	var count := {}
	var strip := {}
	var cases := _job_cases()
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for c: Array in cases:
		for ph: bool in [false, true]:
			_settings(ph, 0, false, "ru")
			var scr: Node = await _open_repair(c)
			if c == cases[0]:                          # настоящий ход
				var s0: Dictionary = scr.cur_step()
				scr.select_tool(s0["tool"])
				scr.do_action(s0["tool"], s0["part"])
				await R._frames(2)
				var want_say := Loc.t("Шаг выполнен. " + str(s0.get("note", "")))
				var want_place := "strip" if ph else ""
				if Nav.toast.note_on() != ph or Nav.toast.in_header() == ph or scr.step_note_place() != want_place \
						or not Speech.last().contains(want_say):
					bad.append("ход %s (%s): итог шага — на экране %s, в шапке %s, где «%s», чтец «%s» (ждали в нём «%s»)" % [
						c[0], "телефон" if ph else "ПК", Nav.toast.note_on(), Nav.toast.in_header(), scr.step_note_place(),
						Speech.last(), want_say])
				Nav.toast.on_input()
				await R._frames(30)
				if Nav.toast.active():
					bad.append("ход %s: после нажатия итог шага не погас" % c[0])
				scr.step_idx = 0
			if not ph:
				continue
			var steps_: Array = scr.steps()
			for tx: int in [0, 2, 3]:
				for ef: bool in [false, true]:
					for lang: String in ["ru", "en"]:
						_settings(true, tx, ef, lang)
						var key := "телефон %s %d%% %s" % [lang, [100, 112, 125, 150][tx], "лёгкий" if ef else "обычный"]
						if not count.has(key):
							count[key] = {"strip": 0, "bottom": 0}
						for i in steps_.size():
							var stp: Dictionary = steps_[i]
							if str(stp.get("note", "")) == "":
								continue
							n += 1
							scr.step_idx = i + 1
							scr.phase = "test" if i + 1 >= steps_.size() else "repair"
							Nav.toast.note = stp["note"]
							var where: String = scr.step_note_where()
							count[key][where] = int(count[key].get(where, 0)) + 1
							_stepnote_one(scr, where, Loc.t(stp["note"]), "%s %s:%d шаг %d" % [key, c[0], c[1], i + 1], bad,
								strip, key.trim_prefix("телефон "))
			scr.phase = "repair"
			scr.step_idx = 0
	Nav.toast.note = ""
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	return [n, bad, count, strip]


func _stepnote_one(scr: Node, where: String, note: String, tag: String, bad: PackedStringArray, strip: Dictionary,
		skey: String) -> void:
	var cr: Rect2 = scr.chair_rect()
	match where:
		"strip":
			var lay := ToolPanel.step_strip_lay(note)
			var h := ToolPanel.step_strip_h(note)
			var top := ToolPanel.PH_STRIP_BOTTOM - h
			if not bool(lay["ok"]):
				bad.append("%s: в полосе текст шире места" % tag)
			var ih: float = scr.INSTR_Y + scr.ph_instr_room()
			if top < ih + 4:
				bad.append("%s: полоса (верх %d) на тексте шага (низ %d)" % [tag, top, ih])
			if not strip.has(skey):
				strip[skey] = [0, 0, 0, 0, 0]
			var s: Array = strip[skey]
			s[4] += 1
			if h > ToolPanel.ph_strip_h() + 0.5:
				s[0] += 1
				s[1] = maxi(s[1], roundi(h - ToolPanel.ph_strip_h()))
			if top < cr.end.y:
				s[2] = maxi(s[2], roundi(cr.end.y - top))
				s[3] += 1
		"bottom":
			var b: Dictionary = scr.step_note_bottom(note)
			var r: Rect2 = b["rect"]
			if not (b["zone"] as Rect2).grow(0.5).encloses(r) or r.intersects(scr.TEST_BTN) or not bool(b["lay"]["ok"]):
				bad.append("%s: под кнопкой проверки %s не помещается в %s или на кнопке" % [tag, _fmt_r(r), _fmt_r(b["zone"])])
		_:
			bad.append("%s: итог шага нигде («%s»)" % [tag, where])


## Все варианты заданий мастерской: [[id, вариант]].
## Не вошло и после всех правил (владелец решает): «<вид> <язык> <размер>% [лёгкий] <задание>:<вариант>|<начало реплики
## на экране>». 1.12: пусто.
const BARTY_KNOWN: Array[String] = []


## 1.12 (внешняя проверка R2, R15.1; владелец утвердил по эскизам tools/barty_bubble_mock/): все реплики наставника в
## узком пузыре правой колонки × задания × варианты × RU/EN × 100/125/150 % × «лёгкий» (EN) × компьютер/телефон:
## реплика показана целиком (ни одной обрезки). Телефон, переехала к «+ / −»: рамка не на коляске (окно при 1×), не на
## метках деталей, тексте шага, «◂ ШАГ ▸», «+ / −», полосе «В РУКЕ» / итоге шага, деталях, «СНОСКИ», пузыре клиента,
## кнопках.
## 1.12, вторая внешняя проверка (Q7): реплики — в СВОИХ фазах, настоящим переключением экрана: осмотр (вход в задание:
## вступление, шутки, реплики из разговоров клиента; на осмотре рамка — и не на строке «Осмотри детали: 0/2», Q4),
## ремонт (подсказки шагов; на телефоне — ещё и с поднятой полосой итога шага Nav.step_note), проезд (ход «ШАГ ▸» до
## конца: «Кажется, всё…», «Едет как надо…» — целиком, Q2). Каждая строка — не шире своего места (рядом с портретом
## w − 70, ниже — w − 20; в колонке — ширина раскладки; Q1). Рамка наставника рисуется над коляской (Q3; владелец 01.12:
## картинка увеличенной коляски может заходить под рамку, метки — нет): метки деталей не под рамкой ни на одной ступени
## «+» и ни при одном ракурсе поворота; рамка не ловит касания. Гильдия (tech.gd): пузыря в колонке и рамки у «+ / −» там
## нет — пузырь под портретом (side) и нижний: целиком и строки не шире рамки.
## Возврат: {bad, known, zoom, n, moved, min_px, min_at, alt_min_px, alt_min_at, phases, under, shrunk, under_shrunk,
## col_shrunk, guild}.
func barty_check(runner: Node) -> Dictionary:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var out := {"known": [], "zoom": {}, "n": 0, "moved": {}, "min_px": 99, "min_at": "", "alt_min_px": 99, "alt_min_at": "",
		"phases": {}, "under": 0, "shrunk": 0, "under_shrunk": 0, "col_shrunk": 0, "guild": 0}
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var quips: Array = []
	for kind: String in Content.talk.get("barty", {}):
		for ln: Variant in Content.talk["barty"][kind]:
			quips.append(str(ln))
	for ph: bool in [false, true]:
		for c: Array in _job_cases():
			_settings(ph, 0, false, "ru")
			Nav.go("job", {"job": c[0], "variant": c[1]})
			await R._frames(2)
			var scr: Node = Nav.current
			var talk: Array = []
			for kind: String in Content.client_talk(scr.job["id"]):
				for ln: String in Content.client_talk(scr.job["id"])[kind]:
					if ln.begins_with("Барти") or ln.begins_with("Бартоломью") or ln.begins_with("Бренна"):
						talk.append(ln)
			var notes: Array = []                    # самый длинный итог шага (поднимает полосу на телефоне)
			for st: Dictionary in scr.steps():
				if str(st.get("note", "")) != "":
					notes.append(str(st["note"]))
			notes.sort_custom(func(a: String, b: String) -> bool: return Loc.t(a).length() > Loc.t(b).length())
			# --- осмотр: экран сразу после входа ---
			var ld: Array = [scr.job.get("intro", "Бартоломью: «Так-так... осмотри детали и реши, что сломалось.»")]
			await _barty_phase(scr, "diagnose", ld + quips + talk, ph, c, "", out, bad)
			# --- ремонт: верный диагноз (как игрок) ---
			for pid: String in scr.job["parts"]:
				scr.inspect_part(pid)
			for i in scr.job["diagnosis"].size():
				if scr.job["diagnosis"][i]["correct"]:
					scr.choose_diagnosis(i)
					break
			await R._frames(2)
			Nav.toast.timer = 0.0
			scr = Nav.current
			if scr.phase != "repair":
				bad.append("%s:%d: не перешли в ремонт" % [c[0], c[1]])
				continue
			var lr: Array = []
			for st: Dictionary in scr.steps():
				if str(st.get("ghost", "")) != "":
					lr.append(st["ghost"])
			await _barty_phase(scr, "repair", lr + quips + talk, ph, c, "", out, bad)
			if ph and not notes.is_empty():          # телефон: итог шага поднял полосу «В РУКЕ» — рамка ниже не опускается
				await _barty_phase(scr, "repair", lr + quips + talk, ph, c, notes[0], out, bad)
			# --- проезд: «ШАГ ▸» до конца (настоящий переход экрана) ---
			var guard := 0
			while scr.phase == "repair" and guard < 40:
				scr.step_skip()
				guard += 1
			await R._frames(2)
			Nav.toast.timer = 0.0
			scr = Nav.current
			if scr.phase != "test":
				bad.append("%s:%d: не дошли до проезда" % [c[0], c[1]])
				continue
			var lt: Array = ["Бартоломью: «Кажется, всё. Прокатим — проверим!»",
				"Бартоломью: «Едет как надо! Дочитаешь — жми ГОТОВО.»"]
			await _barty_phase(scr, "test", lt + quips + talk, ph, c, "", out, bad)
	await _barty_guild(out, bad)
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	out["bad"] = bad
	return out


## Одна фаза экрана задания: все размеры текста / шрифты / языки, все реплики lines. note — итог шага на экране (телефон,
## ремонт; "" — нет).
func _barty_phase(scr: Node, phase: String, lines: Array, ph: bool, c: Array, note: String, out: Dictionary,
		bad: PackedStringArray) -> void:
	for tx: int in [0, 1, 2, 3]:
		for ef: bool in [false, true]:
			for lang: String in ["ru", "en"]:
				if ef and lang == "ru":
					continue
				_settings(ph, tx, ef, lang)
				scr.rebuild()
				if note != "":
					Nav.step_note(note)
				await R._frames(1)
				var m: SpeechBubble = scr._mentor
				var tag := "%s %s %s %d%%%s%s %s:%d" % [phase, "телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
					" лёгкий" if ef else "", " (итог шага)" if note != "" else "", c[0], c[1]]
				var mkey := "%s %s %d%%%s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx], " лёгкий" if ef else ""]
				var ph_n: Dictionary = out["phases"]
				# порядок рисования: рамка наставника над коляской (Q3), касания проходят сквозь неё
				var ch: ChairView = scr.chair
				if ch != null and m.get_index() < ch.get_index():
					bad.append("%s: рамка наставника рисуется под коляской (индекс %d < %d)" % [tag, m.get_index(), ch.get_index()])
				for mc: Node in [m] + m.find_children("*", "Control", true, false):
					if (mc as Control).mouse_filter != Control.MOUSE_FILTER_IGNORE:
						bad.append("%s: %s ловит касания (метки под ним не нажмутся)" % [tag, mc.name])
				# 1.12 (владелец 01.12: «текст шага поверх коляски, как в game.py»): заголовок фазы, текст шага / симптом /
				# задание проезда (_deco) рисуются над коляской и её метками; слой не ловит касаний и не берёт фокус
				var dc: Control = scr._deco
				if ch != null and dc.get_index() < ch.get_index():
					bad.append("%s: текст шага рисуется под коляской (индекс %d < %d)" % [tag, dc.get_index(), ch.get_index()])
				for dn: Node in [dc] + dc.find_children("*", "Control", true, false):
					if (dn as Control).mouse_filter != Control.MOUSE_FILTER_IGNORE or (dn as Control).focus_mode != Control.FOCUS_NONE:
						bad.append("%s: слой текста шага %s ловит касания или фокус" % [tag, dn.name])
				var obst: Array = _barty_obstacles(scr)
				var zoom_cache := {}
				var line0 := m.line
				for ln: String in lines:
					m.line = ln
					out["n"] = int(out["n"]) + 1
					ph_n[phase] = int(ph_n.get(phase, 0)) + 1
					var where := "%s «%s»" % [tag, Loc.t(ln).left(50)]
					if m.col.size == Vector2.ZERO:       # компьютер, осмотр: нижний пузырь 740×86 (как game.py)
						var bcut := _barty_bottom_cut(m)
						if bcut != "":
							bad.append("%s: нижний пузырь — %s" % [where, bcut])
						continue
					var lay: Array = m.col_layout()
					if lay.size() < 6:                 # раскладка до 1.12 (проверка на старом коде): [x, ширина, кегль, строк]
						lay = lay + [m.col_portrait(), false]
					var cut := false
					if m.has_method("col_cut"):
						cut = m.col_cut()
					else:
						cut = int(lay[3]) > 0 and UI.wrap_lines(Loc.t(ln), lay[1], lay[2]).size() > int(lay[3])
					var px := UI.fs(float(lay[2]))
					if bool(lay[5]):
						var mv: Dictionary = out["moved"]
						mv[mkey] = int(mv.get(mkey, 0)) + 1
						var al: Array = m.alt_layout()
						var box: Rect2 = al[0]
						px = UI.fs(float(al[1]))
						var y0: float = float(al[4]) if al.size() > 4 else 8.0
						if y0 > 8.0 and px >= UI.fs(15):
							out["under"] = int(out["under"]) + 1         # шаг 1: под портретом, кегль прежний
						if px < UI.fs(15):
							out["shrunk"] = int(out["shrunk"]) + 1       # шаг 2: мельче (из них под портретом — under_shrunk)
							if y0 > 8.0:
								out["under_shrunk"] = int(out["under_shrunk"]) + 1
						if px < int(out["alt_min_px"]):
							out["alt_min_px"] = px
							out["alt_min_at"] = where
						var wide := _barty_alt_wide(al, y0)
						if wide != "":
							bad.append("%s: у «+ / −» %s" % [where, wide])
						if not m.alt.grow(0.5).encloses(box):
							bad.append("%s: рамка %s вне своего места %s" % [where, _fmt_r(box), _fmt_r(m.alt)])
						for o: Array in obst:
							if (o[1] as Rect2).intersects(box):
								bad.append("%s: рамка у «+ / −» %s на %s %s" % [where, _fmt_r(box), o[0], _fmt_r(o[1])])
						var bk := str(box)
						if not zoom_cache.has(bk):
							zoom_cache[bk] = _barty_zoom_hits(scr, box)
						var zr: Array = zoom_cache[bk]
						for s: String in zr[0]:
							bad.append("%s: метки деталей под рамкой %s при %s" % [where, _fmt_r(box), s])
						if not (zr[1] as Array).is_empty():
							(out["zoom"] as Dictionary)["%s:%d %s %d%%%s" % [c[0], c[1], lang, [100, 112, 125, 150][tx],
								" лёгкий" if ef else ""]] = zr[1]
					else:
						if ph and m.alt.size.x > 0.0 and absf(float(lay[2]) - float(m._col_base()[2])) > 0.001:
							out["col_shrunk"] = int(out["col_shrunk"]) + 1   # рамка не вместила — колонка мельче
						var ls := UI.wrap_lines(Loc.t(ln), lay[1], lay[2])
						if int(lay[3]) > 0:
							ls = ls.slice(0, int(lay[3]))
						for s: String in ls:
							if UI.text_width(s, float(lay[2])) > float(lay[1]) + 0.01:
								bad.append("%s: в колонке строка «%s» %d px шире места %d px" % [where, s,
									roundi(UI.text_width(s, float(lay[2]))), roundi(float(lay[1]))])
						if px < int(out["min_px"]):
							out["min_px"] = px
							out["min_at"] = where
					if cut:
						var msg := "%s: реплика обрезана (%d px%s): «%s»" % [tag, px, ", у «+ / −»" if bool(lay[5]) else "",
							Loc.t(ln).left(60)]
						var known := false
						for k: String in BARTY_KNOWN:
							if msg.begins_with(k.get_slice("|", 0)) and Loc.t(ln).begins_with(k.get_slice("|", 1)):
								known = true
						if known:
							(out["known"] as Array).append(msg)
						else:
							bad.append(msg)
				m.line = line0
				if note != "":
					Nav.toast.timer = 0.0


## Строки рамки у «+ / −» не шире своего места: рядом с портретом (строка начинается выше его низа, 62 px от верха
## рамки) — w − 70, ниже — w − 20. "" — все входят.
static func _barty_alt_wide(al: Array, y0: float) -> String:
	var box: Rect2 = al[0]
	var sz: float = al[1]
	var ls: PackedStringArray = al[2]
	var lh := UI.line_height(sz) + 2
	for i in ls.size():
		var avail := box.size.x - (70.0 if y0 + i * lh < 62.0 else 20.0)
		var w := UI.text_width(ls[i], sz)
		if w > avail + 0.01:
			return "строка «%s» %d px шире места %d px (вылезает на %d px)" % [ls[i], roundi(w), roundi(avail), roundi(w - avail)]
	return ""


## Нижний пузырь наставника (740×86, как _draw_mentor): кегль 16 → 13, строки сверх высоты не рисуются. "" — целиком.
static func _barty_bottom_cut(m: SpeechBubble) -> String:
	var text := Loc.t(m.line)
	for s: int in [16, 15, 14, 13]:
		var ls := UI.wrap_lines(text, 712, s)
		if ls.size() * (UI.line_height(s) + 2) <= 66:
			for x: String in ls:
				if UI.text_width(x, s) > 712:
					return "строка «%s» шире рамки" % x
			return ""
	return "не помещается и кеглем 13"


## Гильдия: пузырь наставника под портретом (телефон, 13–16 шагов) и нижний — целиком, строки не шире рамки.
func _barty_guild(out: Dictionary, bad: PackedStringArray) -> void:
	for ph: bool in [false, true]:
		for tj: Dictionary in Content.tech_jobs:
			_settings(ph, 0, false, "ru")
			Nav.go("tech", {"job": tj["id"], "exam": false})
			await R._frames(2)
			var scr: Node = Nav.current
			var lines: Array = [str(scr.job.get("intro", "")), "Бренна: «Проверка пройдена. Дочитаешь — жми ГОТОВО.»",
				"Бренна: «Стоп. Сначала цифры из мануала, потом руки.»"]
			for st: Dictionary in scr.job["steps"]:
				if str(st.get("ghost", "")) != "":
					lines.append(st["ghost"])
			for tx: int in [0, 1, 2, 3]:
				for ef: bool in [false, true]:
					for lang: String in ["ru", "en"]:
						if ef and lang == "ru":
							continue
						_settings(ph, tx, ef, lang)
						scr.rebuild()
						await R._frames(1)
						var m: SpeechBubble = scr._mentor
						var line0 := m.line
						for ln: String in lines:
							if ln == "":
								continue
							m.line = ln
							out["guild"] = int(out["guild"]) + 1
							var where := "Гильдия %s %s %d%%%s %s «%s»" % ["телефон" if ph else "ПК", lang,
								[100, 112, 125, 150][tx], " лёгкий" if ef else "", tj["id"], Loc.t(ln).left(50)]
							if m.side.size != Vector2.ZERO:
								var lay := m.side_layout()
								var all := UI.wrap_lines(Loc.t(ln), m.side.size.x - 24, lay[1])
								if all.size() > (lay[2] as PackedStringArray).size():
									bad.append("%s: пузырь под портретом обрезан" % where)
								for s: String in all:
									if UI.text_width(s, float(lay[1])) > m.side.size.x - 24 + 0.01:
										bad.append("%s: строка «%s» шире пузыря" % [where, s])
							else:
								var bc := _barty_bottom_cut(m)
								if bc != "":
									bad.append("%s: нижний пузырь — %s" % [where, bc])
						m.line = line0


## Что не должна закрывать рамка у «+ / −»: [имя, прямоугольник] — кнопки экрана (детали, «◂ ШАГ ▸», «+ / −», «СНОСКИ»,
## плитки…), окно коляски (1×) и метки деталей, текст шага, полоса «В РУКЕ» / итога шага, пузырь клиента; на осмотре —
## симптом и строка «Осмотри детали: 0/2» / «Улики собраны…» (Q4).
func _barty_obstacles(scr: Node) -> Array:
	var out: Array = []
	for cn: Node in scr.find_children("*", "BaseButton", true, false):
		var bc := cn as Control
		if bc and bc.is_visible_in_tree():
			out.append([str(bc.name), bc.get_global_rect()])
	var ch: ChairView = scr.chair
	if ch != null and ch.visible:
		out.append(["окно коляски", ch.rect()])
		for sp: Array in ch.spots():
			out.append(["метка " + str(sp[0]), Rect2(sp[1] - sp[3], sp[2] - sp[3], sp[3] * 2, sp[3] * 2)])
	if scr.get("phase") == "repair":
		var room: float = scr.ph_instr_room() if UI.phone() else 124.0
		out.append(["текст шага", Rect2(360, 100, 604, room)])
		var tp: Variant = scr.get("tools")
		if tp is ToolPanel:
			out.append(["полоса «В РУКЕ»", (tp as ToolPanel).info_rect()])
	if scr.get("phase") == "diagnose":
		var cr: Rect2 = scr.chair_rect()
		var sl := UI.wrap_lines(Loc.t(scr.job["symptom"]), 560, 17).size()
		out.append(["симптом", Rect2(360, 100, 560, sl * (UI.line_height(17) + 2))])
		var tw := 0.0
		for tip: String in [Loc.t("Улики собраны — выбери диагноз:"),
				Loc.tf("Осмотри детали (тап по коляске или списку): {0}/{1}", [0, 2]),
				Loc.tf("Осмотри детали (клик по коляске или списку): {0}/{1}", [0, 2])]:
			tw = maxf(tw, minf(UI.text_width(tip, 15, true), 980 - 12 - 360))
		out.append(["строка «Осмотри детали»", Rect2(360, cr.end.y + 4, tw, UI.line_height(15, true))])
	var cb: SpeechBubble = scr._client_bubble
	if cb != null and cb.client_rect().has_area():
		out.append(["пузырь клиента", cb.client_rect()])
	return out


## Ступени увеличения «+» (ChairView.ZOOM) × ракурсы поворота (все кадры): [метки деталей под рамкой (ошибка), картинка
## коляски под рамкой на стартовом ракурсе (можно, владелец 01.12)] → [["×1,21 ракурс 12: 3, 5", …], ["×1,61: коляска 20 px", …]].
func _barty_zoom_hits(scr: Node, box: Rect2) -> Array:
	var ch: ChairView = scr.chair
	if ch == null:
		return [[], []]
	var spots_hit: Array = []
	var img_hit: Array = []
	var z0 := ch.zoom_k
	var yaw0 := ch.yaw
	var tt0 := ch.t0
	var n := maxi(1, int(ch.tt.get("n", 0)))
	var k := 1.0
	while k <= ChairView.ZOOM[1] + 0.001:
		ch.zoom_k = k
		ch.yaw = yaw0
		ch.t0 = tt0
		var img := _chair_drawn_rect(ch)
		if img.has_area() and img.intersects(box):
			img_hit.append("×%.2f: коляска %d px" % [k, roundi(img.end.x - box.position.x)])
		ch.t0 = -1e9
		for yi in n + 1:
			ch.yaw = yaw0 if yi == n else yi * TAU / n
			var hit: PackedStringArray = []
			for sp: Array in ch.spots():
				if Rect2(sp[1] - sp[3], sp[2] - sp[3], sp[3] * 2, sp[3] * 2).intersects(box):
					hit.append(str(sp[0]))
			if not hit.is_empty():
				spots_hit.append("×%.2f ракурс %s: %s" % [k, "старт" if yi == n else str(yi), ", ".join(hit)])
		k *= ChairView.ZOOM[2]
	ch.zoom_k = z0
	ch.yaw = yaw0
	ch.t0 = tt0
	return [spots_hit, img_hit]


## Непрозрачная часть нынешнего кадра поворота коляски на экране (как ChairView._draw); нет кадров — пусто.
static func _chair_drawn_rect(ch: ChairView) -> Rect2:
	var n := int(ch.tt.get("n", 0))
	if n == 0:
		return Rect2()
	var i := Frames.tt_index_for(ch.art, ch.view_yaw())
	var tex := Frames.tt_frame(ch.art, i)
	if tex == null:
		return Rect2()
	var fz := ch.frame_and_zoom()
	var fr: Rect2 = fz[0]
	var scale: float = fr.size.y / 1250.0 * float(fz[1])
	var ax := fr.position.x + fr.size.x / 2.0
	var ay := fr.position.y + fr.size.y * 0.54
	var off: Array = ch.tt["offsets"][i]
	var kk := scale / float(ch.tt["ref"])
	var img := tex.get_image()
	if img == null:
		return Rect2()
	var used := img.get_used_rect()
	return Rect2(Vector2(ax + float(off[0]) * scale, ay + float(off[1]) * scale) + Vector2(used.position) * kk,
		Vector2(used.size) * kk)


## 1.12 (третья внешняя проверка, G2): «иначе нельзя» — подпись метки, которой свободного места нет вовсе (над меткой,
## сдвиг, под меткой — всё на рамке Барти / «+ / −» / тексте шага): «<вид> <фаза> <задание>:<вариант>» — число случаев
## печатается. 1.12: пусто.
const SPOT_TIP_KNOWN: Array[String] = []


## 1.12 (третья внешняя проверка, G2): подпись детали у метки на коляске (ui/spot_tips.gd) — задания × варианты × осмотр
## / ремонт (каждый шаг) × RU/EN × 100/125/150 % × компьютер/телефон × все ракурсы поворота × ступени «+»: (1) слой
## подписи выше рамки Барти (_mentor), текста шага (_deco) и «+ / −», касаний и фокуса не ловит; (2) подпись целиком в
## экране и ниже шапки (y ≥ 56); (3) не на рамке Барти, «+ / −», тексте шага / заголовке фазы (прямоугольники считает
## сама проверка) — либо свободного места не было вовсе (SpotTips.place с теми же препятствиями; SPOT_TIP_KNOWN, число —
## в выводе). Телефон — ещё с самой высокой рамкой Барти у «+ / −» (реплика наставника, что туда переезжает). Порядок:
## имя клиента под портретом рисуется ДО пузыря клиента (game.py 14726–14728: имя, потом _draw_client_bubble).
## На старом коде (без ui/spot_tips.gd) подпись считается по-старому (HotspotButton._draw: над меткой, слой коляски).
## Возврат: {bad, n, cases, how, known}.
func spot_tip_check(runner: Node) -> Dictionary:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var out := {"n": 0, "cases": 0, "how": {}, "known": {}}
	var sts: GDScript = load("res://ui/spot_tips.gd") if ResourceLoader.exists("res://ui/spot_tips.gd") else null
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var quips: Array = []
	for kind: String in Content.talk.get("barty", {}):
		for ln: Variant in Content.talk["barty"][kind]:
			quips.append(str(ln))
	# 05.12 (четвёртая внешняя проверка, H5): высота плашки подписи — от высоты строки (кегль 14 при 150 % — 25 px,
	# было 22): все 8 сочетаний размера текста и шрифта × ПК/телефон, строка с рамкой целиком в плашке
	if sts != null:
		for ph: bool in [false, true]:
			for tx: int in [0, 1, 2, 3]:
				for ef: bool in [false, true]:
					_settings(ph, tx, ef, "ru")
					for yy: float in [200.0, UI.H - 10.0]:            # над меткой и у нижнего края экрана
						var d0: Dictionary = sts.call("place", Vector2(640, yy), 20.0, 120.0, [])
						var rr: Rect2 = d0["rect"]
						out["n"] = int(out["n"]) + 1
						if UI.line_height(14) + 2 > rr.size.y + 0.01 or rr.end.y > UI.H + 0.01 or rr.position.y < 56 - 0.01:
							bad.append("подпись метки %s %d%%%s: строка %d px, плашка %s (экран до %d)" % ["телефон" if ph
								else "ПК", [100, 112, 125, 150][tx], " лёгкий" if ef else "", UI.line_height(14), _fmt_r(rr), UI.H])
	for ph: bool in [false, true]:
		for c: Array in _job_cases():
			_settings(ph, 0, false, "ru")
			Nav.go("job", {"job": c[0], "variant": c[1]})
			await R._frames(2)
			var scr: Node = Nav.current
			await _tip_phase(scr, "diagnose", ph, c, quips, sts, out, bad)
			for pid: String in scr.job["parts"]:
				scr.inspect_part(pid)
			for i in scr.job["diagnosis"].size():
				if scr.job["diagnosis"][i]["correct"]:
					scr.choose_diagnosis(i)
					break
			await R._frames(2)
			Nav.toast.timer = 0.0
			scr = Nav.current
			if scr.phase != "repair":
				bad.append("подписи меток %s:%d: не перешли в ремонт" % [c[0], c[1]])
				continue
			await _tip_phase(scr, "repair", ph, c, quips, sts, out, bad)
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	out["bad"] = bad
	return out


func _tip_phase(scr: Node, phase: String, ph: bool, c: Array, quips: Array, sts: GDScript, out: Dictionary,
		bad: PackedStringArray) -> void:
	# 05.12 (четвёртая внешняя проверка, H5, H10): ещё 112 % и «лёгкий» шрифт (125 и 150 %; при 100 и 112 % он в
	# высоте строки и ширине подписи не крупнее обычного 125 % — перебор ракурсов там не повторяется, высота
	# плашки — проверяется во всех 8 сочетаниях ниже)
	for cb: Array in [[0, false], [1, false], [2, false], [3, false], [2, true], [3, true]]:
		var tx: int = cb[0]
		var ef: bool = cb[1]
		for lang: String in ["ru", "en"]:
			_settings(ph, tx, ef, lang)
			scr.rebuild()
			await R._frames(1)
			var tag := "%s %s %s %d%%%s %s:%d" % [phase, "телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
				" лёгкий" if ef else "", c[0], c[1]]
			out["cases"] = int(out["cases"]) + 1
			var ch: ChairView = scr.chair
			var m: SpeechBubble = scr._mentor
			var tl: Variant = scr.get("tips")
			# (1) слой подписи — выше рамки Барти, текста шага и «+ / −»; касаний и фокуса не ловит
			var layer: Control = tl if tl is Control else ch
			var over: Array = [["рамки Барти", m], ["текста шага", scr._deco]]
			for nm: String in ["ZoomIn", "ZoomOut"]:
				var z := scr.get_node_or_null(nm) as Control
				if z != null:
					over.append(["«%s»" % ("+" if nm == "ZoomIn" else "−"), z])
			for o: Array in over:
				if (o[1] as Node).get_index() > layer.get_index():
					bad.append("%s: подпись метки рисуется под слоем %s (%d > %d)" % [tag, o[0], (o[1] as Node).get_index(),
						layer.get_index()])
			if tl is Control and ((tl as Control).mouse_filter != Control.MOUSE_FILTER_IGNORE
					or (tl as Control).focus_mode != Control.FOCUS_NONE):
				bad.append("%s: слой подписей ловит касания или фокус" % tag)
			# имя клиента — до пузыря клиента (хвостик пузыря поверх букв имени, как game.py)
			var cn := scr.get_node_or_null("ClientName")
			if cn == null or cn.get_index() > scr._client_bubble.get_index():
				bad.append("%s: имя клиента рисуется после пузыря клиента (на хвостике)" % tag)
			# состояния экрана: шаги ремонта (текст шага и реплика Барти шага); телефон — ещё самая высокая рамка у «+ / −»
			var idx0: int = scr.step_idx
			var line0 := m.line
			var states: Array = []                       # [метка, шаг (−1 — как есть), реплика ("" — как есть)]
			if phase == "repair":
				for i in (scr.steps() as Array).size():
					states.append(["шаг %d" % (i + 1), i, ""])
			else:
				states.append(["осмотр", -1, ""])
			if ph:
				var tall := ""
				var th := 0.0
				var cands: Array = quips.duplicate()
				for st: Dictionary in scr.steps():
					if str(st.get("ghost", "")) != "":
						cands.append(st["ghost"])
				for ln: String in cands:
					m.line = ln
					if m.moved() and (m.alt_layout()[0] as Rect2).size.y > th:
						th = (m.alt_layout()[0] as Rect2).size.y
						tall = ln
				m.line = line0
				if tall != "":
					states.append(["самая высокая рамка Барти", 0 if phase == "repair" else -1, tall])
			var sets: Array = []                         # [метка, препятствия проверки, препятствия экрана (tip_avoid)]
			for s: Array in states:
				if int(s[1]) >= 0:
					scr.step_idx = int(s[1])
					scr._set_step_ghost()
				m.line = str(s[2]) if str(s[2]) != "" else (scr.ghost_text() if int(s[1]) >= 0 else line0)
				var own: Array = _tip_obstacles(scr)
				var scr_av: Array = scr.tip_avoid() if scr.has_method("tip_avoid") else []
				sets.append([s[0], own, scr_av])
			scr.step_idx = idx0
			if phase == "repair":
				scr._set_step_ghost()
			m.line = line0
			# ракурсы × ступени «+»
			var z0 := ch.zoom_k
			var yaw0 := ch.yaw
			var tt0 := ch.t0
			var n := maxi(1, int(ch.tt.get("n", 0)))
			var wcache := {}
			var k := 1.0
			while k <= ChairView.ZOOM[1] + 0.001:
				ch.zoom_k = k
				ch.t0 = -1e9
				for yi in n + 1:
					ch.yaw = yaw0 if yi == n else yi * TAU / n
					for sp: Array in ch.spots():
						var pid: String = sp[0]
						if not wcache.has(pid):
							var lb := Loc.t(Content.part_name(pid))
							wcache[pid] = UI.text_width(lb, 14) + 16
						var w: float = wcache[pid]
						var cc := Vector2(sp[1], sp[2])
						var r := float(sp[3])
						for s: Array in sets:
							out["n"] = int(out["n"]) + 1
							var tip: Rect2
							var how := "по-старому"
							if sts != null:
								var d: Dictionary = sts.call("place", cc, r, w, s[2])
								tip = d["rect"]
								how = str(d["how"])
							else:                    # старый код: HotspotButton._draw — над меткой, в пределах экрана
								tip = Rect2(cc.x - floorf(w / 2.0), cc.y - r - 30, w, 22)
								tip.position.x = clampf(tip.position.x, 0, UI.W - w)
								tip.position.y = clampf(tip.position.y, 56, UI.H - 22)
							var hw: Dictionary = out["how"]
							hw[how] = int(hw.get(how, 0)) + 1
							var where := "%s, %s, ×%.2f ракурс %s, метка %s «%s» %s" % [tag, s[0], k,
								"старт" if yi == n else str(yi), pid, Loc.t(Content.part_name(pid)), _fmt_r(tip)]
							# 05.12 (H5): строка подписи (кегль 14) целиком в плашке по высоте — с рамкой 1 px сверху и снизу
							if UI.line_height(14) + 2 > tip.size.y + 0.01:
								var hk := "%s %s %d%%%s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
									" лёгкий" if ef else ""]
								if not out.has("tall_" + hk):
									out["tall_" + hk] = true
									bad.append("%s: строка подписи %d px не помещается в плашку высотой %d (%s)" % [hk,
										UI.line_height(14), tip.size.y, where])
							# (2) в экране, ниже шапки
							if tip.position.x < -0.01 or tip.end.x > UI.W + 0.01 or tip.position.y < 56 - 0.01 \
									or tip.end.y > UI.H + 0.01:
								bad.append("%s: подпись не целиком в экране / под шапкой" % where)
							# (3) не на рамке Барти, «+ / −», тексте шага
							var hits: PackedStringArray = []
							for o: Array in s[1]:
								if (o[1] as Rect2).has_area() and (o[1] as Rect2).intersects(tip):
									hits.append("%s %s" % [o[0], _fmt_r(o[1])])
							if hits.is_empty():
								continue
							var free := true
							if sts != null:          # было ли свободное место при тех же препятствиях
								free = bool((sts.call("place", cc, r, w, s[1]) as Dictionary)["free"])
							var key := "%s %s %s:%d" % ["телефон" if ph else "ПК", phase, c[0], c[1]]
							if not free and SPOT_TIP_KNOWN.has(key):
								var kn: Dictionary = out["known"]
								kn[key] = int(kn.get(key, 0)) + 1
							else:
								bad.append("%s: подпись на %s%s" % [where, ", ".join(hits),
									"" if free else " (свободного места нет — не в списке «иначе нельзя»)"])
				k *= ChairView.ZOOM[2]
			ch.zoom_k = z0
			ch.yaw = yaw0
			ch.t0 = tt0


## Что подпись метки не закрывает (считает проверка сама, не job.gd): рамка Барти (где нарисована), «+ / −», заголовок
## фазы и точки шагов, текст шага / симптом, строка «Осмотри детали…», «ДИАГНОЗ» (телефон), заголовки колонки.
func _tip_obstacles(scr: Node) -> Array:
	var out: Array = []
	var mb := _mentor_box(scr._mentor)
	if mb.has_area():
		out.append(["рамке Барти", mb])
	for nm: String in ["ZoomIn", "ZoomOut"]:
		var z := scr.get_node_or_null(nm) as Control
		if z != null and z.is_visible_in_tree():
			out.append(["«%s»" % ("+" if nm == "ZoomIn" else "−"), z.get_global_rect()])
	var ph := UI.phone()
	match str(scr.phase):
		"diagnose":
			out.append(["заголовке фазы", Rect2(360, 70, UI.text_width(Loc.t("ДИАГНОСТИКА"), 20, true), UI.line_height(20, true))])
			var y := 100.0
			for ln: String in UI.wrap_lines(Loc.t(scr.job["symptom"]), 560, 17):
				out.append(["симптоме", Rect2(360, y, UI.text_width(ln, 17), UI.line_height(17))])
				y += UI.line_height(17) + 2
			var cr: Rect2 = scr.chair_rect()
			var unlocked: bool = (scr.inspected as Dictionary).size() >= int(scr.inspect_req)
			var tip := Loc.t("Улики собраны — выбери диагноз:") if unlocked else Loc.tf(
				"Осмотри детали (тап по коляске или списку): {0}/{1}" if UI.touch() else
				"Осмотри детали (клик по коляске или списку): {0}/{1}", [(scr.inspected as Dictionary).size(), scr.inspect_req])
			out.append(["строке «Осмотри детали»", Rect2(360, cr.end.y + 4, minf(UI.text_width(tip, 15, not unlocked),
				980 - 12 - 360), UI.line_height(15, not unlocked))])
			if ph:
				out.append(["«ДИАГНОЗ»", Rect2(24, cr.end.y + 4, UI.text_width(Loc.t("ДИАГНОЗ"), 16, true), UI.line_height(16, true))])
			out.append(["заголовке колонки", Rect2(980, 70, UI.text_width(Loc.t("ОСМОТРЕТЬ"), 16, true), UI.line_height(16, true))])
		"repair":
			var n: int = (scr.steps() as Array).size()
			var hs := Loc.tf("РЕМОНТ — шаг {0}/{1}", [scr.mini_safe_idx() + 1, n])
			var hdr := Rect2(360, 70, UI.text_width(hs, 20, true), UI.line_height(20, true))
			out.append(["заголовке фазы", hdr])
			var at := Vector2(hdr.end.x + 22, hdr.get_center().y)          # точки шагов (_draw_step_dots)
			var right: float = (scr.prev_rect() as Rect2).position.x - 18
			var step := 22.0
			var dots := true
			if at.x + (n - 1) * 22 > right:
				step = maxf(6.0, (right - at.x - 8) / maxf(1, n - 1))
				dots = not (ph and step < 14.0)
			if dots:
				var rr := 7.0 if step >= 22 else maxf(3, int(step / 3))
				out.append(["точках шагов", Rect2(at.x - rr - 7, at.y - rr - 6, roundf((n - 1) * step) + 2 * rr + 14, 2 * rr + 12)])
			var instr := Loc.t(scr.cur_step().get("instr", ""))
			var y := 100.0
			if ph:
				var sz: int = scr.instr_size(instr, -1, scr.ph_instr_room())
				for ln: String in scr.instr_lines(instr, sz):
					out.append(["тексте шага", Rect2(360, y, UI.text_width(ln, sz), UI.line_height(sz))])
					y += UI.line_height(sz) + 2
			else:
				var sz: int = scr.instr_size(instr)
				for ln: String in UI.wrap_lines(instr, scr.instr_width(), sz):
					out.append(["тексте шага", Rect2(360, y, UI.text_width(ln, sz), UI.line_height(sz))])
					y += UI.line_height(sz) + 2
			out.append(["заголовке колонки", Rect2(980, 70, UI.text_width(Loc.t("ДЕТАЛЬ"), 16, true), UI.line_height(16, true))])
	return out


## Рамка наставника, как её рисует SpeechBubble._draw_mentor (под портретом / у «+ / −» / в колонке / внизу); не видна —
## пусто. Считает проверка сама (на старом коде у SpeechBubble нет frame_rect).
static func _mentor_box(m: SpeechBubble) -> Rect2:
	if m == null or not m.is_visible_in_tree() or not m.shown():
		return Rect2()
	if m.side.size != Vector2.ZERO:
		return Rect2(m.side.position, Vector2(m.side.size.x, float(m.side_layout()[0])))
	if m.col.size != Vector2.ZERO:
		var lay: Array = m.col_layout()
		if bool(lay[5]):
			return m.alt_layout()[0]
		var box := m.col
		if UI.phone() and bool(lay[4]):
			var nl := UI.wrap_lines(Loc.t(m.line), lay[1], lay[2]).size()
			if int(lay[3]) > 0:
				nl = mini(nl, int(lay[3]))
			box.size.y = clampf(nl * (UI.line_height(lay[2]) + 2) + 16, minf(72.0, m.col.size.y), m.col.size.y)
		return box
	return Rect2(120, m.top_y, 740, 86)


static func _job_cases() -> Array:
	var cases: Array = []
	for job: Dictionary in Content.jobs:
		for v in maxi(1, job.get("variants", []).size()):
			cases.append([job["id"], v])
	return cases


func _settings(ph: bool, tx: int, ef: bool, lang: String) -> void:
	UI._touch = 1 if ph else 0
	UI.set_phone(ph)
	Settings.a11y["text"] = tx
	Settings.a11y["font"] = ef
	UI.clear_font_cache()
	Loc.code = lang
	Settings.lang = lang


func _restore(t0: int, p0: int, lang0: String, text0: int, font0: bool) -> void:
	Engine.time_scale = 1.0
	Settings.a11y["text"] = text0
	Settings.a11y["font"] = font0
	UI.clear_font_cache()
	Loc.code = lang0
	Settings.lang = lang0
	UI._touch = t0
	UI._phone = p0
	Settings.changed.emit("phone")


## Задание (id, вариант) — сразу в ремонте (осмотр всех деталей, верный диагноз).
func _open_repair(c: Array) -> Node:
	Nav.go("job", {"job": c[0], "variant": c[1]})
	await R._frames(2)
	var scr: Node = Nav.current
	for pid: String in scr.job["parts"]:
		scr.inspect_part(pid)
	for i in scr.job["diagnosis"].size():
		if scr.job["diagnosis"][i]["correct"]:
			scr.choose_diagnosis(i)
			break
	await R._frames(2)
	Nav.toast.timer = 0.0
	return Nav.current


## Шапка экрана задания (29.11, владелец: название задания — в шапке, «пусть его перекрывает эта полоска»; блок над
## портретом — пробовали и убрали): все варианты × RU/EN × 100/125/150 % × обычный/лёгкий шрифт × компьютер/телефон.
## Название задания — в шапке (TopBar), портрет и пузырь клиента — на прежних местах (бокс 24,70; пузырь от y 284);
## реплики клиента — прежним правилом (компьютер 15 → 13 без обрезки, телефон 15 → 11 и обрезка); сообщения шапки
## (итог шага, пропуск, «шаг назад», ошибки ремонта и ловушки, диагностика, мини-игры, прочие) — каким кеглем встали,
## сколько не поместились в 2 строки, сколько закрывают название задания / название игры (для сводки владельцу), не на
## кнопках шапки. Возврат: {bad, bubble, toast, unfit, cover}.
func jobhead_check(runner: Node) -> Dictionary:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var bubble := {}      # "ru 100% обычный" → [реплик, мельче прежнего, обрезано]
	var toast := {}       # "ru 100% обычный" → {категория: {кегль: число, "unfit": число, "n": число}}
	var cover := {}       # "ru 100% обычный" → [сообщений, закрывают название задания, закрывают название игры]
	var unfit: PackedStringArray = []
	var seen_lines := {}
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for ph: bool in [false, true]:
		for c: Array in _job_cases():
			_settings(ph, 0, false, "ru")
			var scr: Node = await _open_repair(c)
			for tx: int in [0, 1, 2, 3]:
				for ef: bool in [false, true]:
					for lang: String in ["ru", "en"]:
						_settings(ph, tx, ef, lang)
						scr.rebuild()
						await R._frames(2)
						var key := ("телефон " if ph else "") + "%s %d%% %s" % [lang, [100, 112, 125, 150][tx],
							"лёгкий" if ef else "обычный"]
						var tag := "%s %s:%d" % [key, c[0], c[1]]
						var bar: TopBar = scr._bar
						var mp: MagicPortrait = scr.portrait
						if bar.title == "" or mp.box.position.y != 70.0 or scr._client_bubble.position.y != 0.0:
							bad.append("%s: название не в шапке («%s») или портрет/пузырь не на месте (%s, %d)" % [tag,
								bar.title, _fmt_r(mp.box), scr._client_bubble.position.y])
						_bubble_one(scr, key, bubble, seen_lines)
						_toast_one(scr, tag, key, toast, unfit, bad, cover)
	# 1.12 (третья внешняя проверка, G5): Гильдия (tech.gd) — та же шапка: сообщения (итог шага, пропуск, ошибки, прочие —
	# tech_messages) не на кнопках, не ниже шапки, не обрезаны; ключи «Гильдия …» — отдельно в сводке
	# 05.12 (четвёртая внешняя проверка, H10): и экзамен (exam: true — своя шапка: билет, счётчик ошибок)
	for ph: bool in [false, true]:
		for ex: bool in [false, true]:
			for tj: Dictionary in Content.tech_jobs:
				_settings(ph, 0, false, "ru")
				Nav.go("tech", {"job": tj["id"], "exam": ex})
				await R._frames(2)
				var scr: Node = Nav.current
				if bool(scr.exam) != ex:
					bad.append("Гильдия %s: экран не в режиме exam = %s" % [tj["id"], ex])
				for tx: int in [0, 1, 2, 3]:
					for ef: bool in [false, true]:
						for lang: String in ["ru", "en"]:
							_settings(ph, tx, ef, lang)
							scr.rebuild()
							await R._frames(2)
							var key := ("телефон " if ph else "") + "Гильдия%s %s %d%% %s" % [" экзамен" if ex else "", lang,
								[100, 112, 125, 150][tx], "лёгкий" if ef else "обычный"]
							_toast_one(scr, "%s %s" % [key, tj["id"]], key, toast, unfit, bad, cover, tech_messages(scr.job))
	# 30.11 (аудит, Б3): смена размера текста, языка и шрифта через окно настроек (там потолок 125 %) — после закрытия
	# экран пересобран под действующий размер: телефон — высота текста шага, оба — множитель сборки = действующий
	for ph: bool in [false, true]:
		_settings(ph, 3, false, "ru")
		var scr2: Node = await _open_repair(["f5_charge", 0])
		for act: String in ["text", "lang", "font"]:
			Nav.open_settings()
			await R._frames(3)
			match act:
				"text":
					Nav.settings._access_toggle("text")      # 150 % → 100 %
					await R._frames(2)
					Nav.settings._access_toggle("text")      # → 112 %
					await R._frames(2)
					Nav.settings._access_toggle("text")      # → 125 %
					await R._frames(2)
					Nav.settings._access_toggle("text")      # → 150 %
				"lang":
					Loc.toggle()
				"font":
					Nav.settings._access_toggle("font")
			await R._frames(3)
			Nav.close_settings()
			await R._frames(4)
			scr2 = Nav.current
			var tag2 := "%s, окно настроек → %s (текст ×%.2f, %s)" % ["телефон" if ph else "ПК", act, Settings.text_k(), Loc.code]
			if absf(float(scr2._built_k) - Settings.text_k()) > 0.001:
				bad.append("%s: экран собран под ×%.2f, действует ×%.2f" % [tag2, scr2._built_k, Settings.text_k()])
			if ph:
				var room: float = scr2.ph_instr_room()
				var want_room: float = scr2.ph_room_for(scr2.steps())
				if absf(room - want_room) > 0.5:
					bad.append("%s: высота текста шага из прошлой раскладки (%d, ждали %d)" % [tag2, room, want_room])
		if Loc.code != "ru":
			Loc.toggle()
	_restore(t0, p0, lang0, text0, font0)
	Nav.toast.text = ""
	Nav.toast.timer = 0.0
	Nav.go("hub")
	await R._frames(2)
	_vol_print("jobhead")
	return {"bad": bad, "bubble": bubble, "toast": toast, "unfit": unfit, "cover": cover}


func _bubble_one(scr: Node, key: String, bubble: Dictionary, seen: Dictionary) -> void:
	var sb: SpeechBubble = scr._client_bubble
	var line0 := sb.line
	if not bubble.has(key):
		bubble[key] = [0, 0, 0]
	var b: Array = bubble[key]
	var talk: Dictionary = Content.client_talk(scr.job["id"])
	for kind: String in talk:
		for ln: String in talk[kind]:
			var sk: String = key + "|" + ln
			if seen.has(sk):
				continue
			seen[sk] = true
			sb.line = ln
			var fit := sb.client_fit()
			# прежнее правило (до 29.11): место от 296 до своего низа; компьютер — кегль 15 → 13 без обрезки, телефон —
			# 15 → 11 (обрезка у телефона — и раньше)
			var tl := Loc.t(ln)
			var colon := tl.find(":")
			var text := tl.substr(colon + 1).strip_edges() if colon >= 0 else tl
			var old := 11 if UI.phone() else 13
			for s: int in ([15, 14, 13, 12, 11] if UI.phone() else [15, 14, 13]):
				if 34 + UI.wrap_lines(text, 272.0, s).size() * (UI.line_height(s) + 2) + 12 <= sb.bottom - 296:
					old = s
					break
			b[0] += 1
			if int(fit[2]) < old:
				b[1] += 1
			if int(fit[4]) > 0:
				b[2] += 1
	sb.line = line0


## Сообщения шапки экрана задания: [категория, текст (как передаётся во flash), ошибка ли (видна «Я НЕ СОГЛАСЕН»)].
## back — тексты «шаг назад» по шагам (i — на шаг i), снятые настоящим нажатием «◂» (_step_back_msgs): 30.11
## (внешняя проверка R13) тест собирал короткую строку сам, а телефон отправлял полную — расхождение пряталось.
static func job_messages(job: Dictionary, back: Array = []) -> Array:
	var out: Array = []
	var steps_: Array = job.get("steps", [])
	for i in steps_.size():
		var st: Dictionary = steps_[i]
		var tn := Loc.t(Content.tools[st["tool"]]["name"])
		var pn := Loc.t(Content.part_name(st["part"]))
		out.append(["итог шага", "Шаг выполнен. " + str(st.get("note", "")), false])
		var sk := "%s: %s → %s." % [Loc.t("Шаг пропущен — правильно"), tn, pn]
		if st.get("note", "") != "":
			sk += " " + Loc.t(st["note"])
		out.append(["пропуск", sk, false])
		if i < back.size():
			out.append(["шаг назад", back[i], false])
		if str(st.get("wrongmsg", "")) != "":
			out.append(["ловушка Барти" if st.get("ghost_wrong", false) else "ошибка ремонта", st["wrongmsg"], true])
		else:
			# 01.12 (владелец): нужный инструмент / деталь в сообщении не называются — тексты без подстановок
			out.append(["ошибка ремонта", "Деталь верная, но инструмент не тот.", true])
			out.append(["ошибка ремонта", "Инструмент верный, но не та деталь.", true])
		var m: Variant = st.get("mini")
		if m is Dictionary:
			var cfg: Dictionary = m
			match str(cfg.get("kind", "")):
				"pump":
					out.append(["мини-игра", "БАБАХ! Перекачал сверх шкалы — камере конец, ставим новую. Заново.", true])
					out.append(["мини-игра", Loc.fmt("Мало ({0} {1}): докачай до зелёной зоны.", [int(cfg["lo"]) - 1, cfg["unit"]]), true])
					out.append(["мини-игра", Loc.fmt("Перекачал ({0} {1}): стравили воздух, заново.", [int(cfg["hi"]) + 1, cfg["unit"]]), true])
				"gap":
					out.append(["мини-игра", cfg.get("fb_lo", "Слишком мало."), true])
					out.append(["мини-игра", cfg.get("fb_hi", "Слишком много."), true])
				"ping":
					out.append(["мини-игра", Loc.fmt("ТУК — глухая спица! Найдено {0}/{1}.", [1, 2]), false])
					out.append(["мини-игра", "ПИНЬ — звонкая, натяжение в норме.", false])
				"meter":
					for o: Array in cfg.get("options", []):
						if not o[1]:
							out.append(["мини-игра", o[2] if o.size() > 2 and str(o[2]) != "" else "Неверный вывод из замера.", true])
	for pid: String in job.get("inspect", {}):
		out.append(["диагностика", job["inspect"][pid], false])
	out.append(["диагностика", "Тут вроде всё в порядке.", false])
	for d: Dictionary in job.get("diagnosis", []):
		if not d.get("correct", false):
			out.append(["диагностика", d["feedback"] if str(d.get("feedback", "")) != "" else "Не похоже. Осмотри ещё раз.", true])
	out.append(["диагностика", "Диагноз верный! Приступаем к ремонту.", false])
	out.append(["диагностика", Loc.fmt("Диагноз ставят по уликам: осмотри детали справа ({0}/{1}).", [1, 2]), false])
	for msg: String in ["Сначала выбери инструмент внизу.", "Это первый шаг.", "Крупнее нельзя.", "Мельче нельзя.",
			"Ещё раз Esc — покинуть ремонт (прогресс задания сбросится).", "Звук выключен (M — включить)", "Звук включён",
			"Спасибо! Замечание отправляется разработчикам. Эта ошибка не засчитана.",
			"Спасибо! Замечание сохранено — его проверят и поправят игру. Эта ошибка не засчитана.",
			Settings.VOLATILE_FLASH, Settings.VOLATILE_FLASH_ASSIGN]:      # 12.12: плашки «не хранит» (Nav.volatile_warn)
		out.append(["прочие", msg, false])
	return out


## Сообщения шапки Гильдии (tech.gd): итог шага, пропуск (step_skip — тем же текстом), ошибки (инструмент не тот,
## неверный ответ спеки), прочие. [категория, текст, ошибка ли (видна «Я НЕ СОГЛАСЕН»)].
static func tech_messages(job: Dictionary) -> Array:
	var out: Array = []
	for st: Dictionary in job.get("steps", []):
		out.append(["итог шага", "Шаг выполнен. " + str(st.get("note", "")), false])
		var tn: String = Content.tools[st["tool"]]["name"]
		var sk := "%s: %s (%s)." % [Loc.t("Шаг пропущен — правильно"), Loc.t(st["instr"]), Loc.t(tn)]
		var spec: Variant = st.get("spec")
		if spec is Dictionary:
			for o: Array in (spec as Dictionary)["options"]:
				if o[1]:
					sk += " " + Loc.t(o[0]) + "."
				else:
					out.append(["ошибка ремонта", o[2] if o.size() > 2 and str(o[2]) != "" else "Неверно. Перечитай мануал.", true])
		if str(st.get("note", "")) != "":
			sk += " " + Loc.t(st["note"])
		out.append(["пропуск", sk, false])
		out.append(["ошибка ремонта", "Инструмент не тот.", true])        # 01.12: без «Нужен: …» (владелец)
	out.append(["ошибка ремонта", "Рано! Порядок операций нарушен.", true])  # 01.12: «Рано!» без названия шага
	for msg: String in ["Сначала выбери инструмент внизу.", "Этот шаг уже выполнен.",
			"Сначала открой мануал и сверься со спецификацией.",
			"Ещё раз «назад» — покинуть ремонт (прогресс задания сбросится)." if UI.touch() else
			"Ещё раз Esc — покинуть ремонт (прогресс задания сбросится).",
			"Спасибо! Замечание отправляется разработчикам. Эта ошибка не засчитана.",
			"Спасибо! Замечание сохранено — его проверят и поправят игру. Эта ошибка не засчитана.",
			Settings.VOLATILE_FLASH, Settings.VOLATILE_FLASH_ASSIGN]:      # 12.12: плашки «не хранит» (Nav.volatile_warn)
		out.append(["прочие", msg, false])
	return out


## Что игра на самом деле показывает в шапке по «◂» (шаг назад) на каждый шаг: настоящий step_back() экрана, текст
## плашки (Nav.toast.text). Состояние экрана (шаг, фаза, сноска, Барти) — как было.
func _step_back_msgs(scr: Node) -> Array:
	var out: Array = []
	var idx0: int = scr.step_idx
	var phase0: String = scr.phase
	var note0: String = scr.last_note
	var n: int = (scr.steps() as Array).size()
	for i in range(n - 1):
		scr.phase = "repair"
		scr.step_idx = i + 1
		Nav.toast.text = ""
		scr.step_back()
		out.append(Nav.toast.text)
	scr.phase = phase0
	scr.step_idx = idx0
	scr.last_note = note0
	scr._set_step_ghost()
	Nav.toast.text = ""
	Nav.toast.timer = 0.0
	return out


func _toast_one(scr: Node, tag: String, key: String, toast: Dictionary, unfit: PackedStringArray, bad: PackedStringArray,
		_cover: Dictionary, msgs: Array = []) -> void:
	# шапка экрана задания (Toast.zone_layout, 30.11): 0 — сообщения в обычном виде (ошибки — при видимой «Я НЕ
	# СОГЛАСЕН»), 2 — все при видимой «Я НЕ СОГЛАСЕН» (худший случай). Шаги а–д, настоящий px, что закрывает название;
	# 05.12: в зоне (а/б) — по центру экрана («mid») или сдвинута к центру до края зоны («shift»).
	var bar: TopBar = scr._bar
	var pre := Loc.t("Шаг выполнен. ")
	var back := _step_back_msgs(scr) if msgs.is_empty() else []      # msgs — Гильдия (tech_messages, G5)
	var sk: Variant = scr.get("_skip")
	for mode: int in [0, 2]:
		var tkey: String = key if mode == 0 else key + " +спор"
		if not toast.has(tkey):
			toast[tkey] = {"n": 0, "а": 0, "б": 0, "в": 0, "г": 0, "д": 0, "е": 0, "px": [], "small": 0, "over13": 0,
				"w": [], "cat": {}, "pok": 0, "dpx": [], "mid": 0, "shift": 0}
		var tk: Dictionary = toast[tkey]
		for err: bool in [false, true]:
			if mode == 2 and not err:
				continue
			scr.dispute = {} if not err else {"kind": "repair", "job": scr.job["id"], "t": scr.t, "sent": false, "msg": ""}
			if scr.has_method("sync_head"):           # 05.12 (H3): шапка — та же функция, что у экрана (Гильдия — свой
				scr.sync_head()                       # правый край названия при споре, было — как у мастерской)
				if scr._dispute_btn.visible != err:
					bad.append("%s: «Я НЕ СОГЛАСЕН» %s при %s" % [tag, "видна" if not err else "не видна",
						"ошибке" if err else "без ошибки"])
			else:
				scr._dispute_btn.visible = err
				if sk:
					sk.visible = not err
				if UI.phone():
					bar.right_edge = (scr._dispute_btn.position.x - 12) if err else (sk.position.x - 12 if sk
						else UI.W - 204.0)
				else:
					bar.right_edge = (UI.W - 340 - 12.0) if err else (sk.position.x - 12 if sk else UI.W - 170.0)
			Nav.toast.bounds = UI.phone_bounds(scr.toast_bounds())
			var zn: Array = Nav.toast.zone()
			if zn.is_empty():
				bad.append("%s: на экране задания нет зоны сообщений" % tag)
				return
			var pok: int = Toast.zone_px()[2]
			tk["pok"] = pok
			var org := bar.get_global_transform().origin
			var title_r := Rect2(bar.left + org.x, 1, float(zn[3]) - bar.left - org.x, 52)
			var btns: Array = []
			for cn: Node in scr.find_children("*", "BaseButton", true, false):
				var bc := cn as Control
				if bc and bc.is_visible_in_tree() and bc.get_global_rect().position.y < 56:
					btns.append([bc.name, bc.get_global_rect()])
			(tk["w"] as Array).append(roundi(float(zn[1]) - float(zn[0])))
			for m: Array in (msgs if not msgs.is_empty() else job_messages(scr.job, back)):
				if mode == 0 and bool(m[2]) != err:
					continue
				var msg := Loc.t(m[1])
				if msg.begins_with(pre):                   # на экране итог шага — «✔ …» (Toast.display)
					msg = "✔ " + msg.substr(pre.length())
				var lay: Array = Nav.toast.zone_layout(msg, zn)
				var r: Rect2 = lay[0]
				var step: String = lay[5]
				var px: int = lay[6]
				tk["n"] = int(tk["n"]) + 1
				_vol_note("jobhead", str(m[1]), px, "%s%s, шаг %s" % [tag, " +спор" if mode == 2 else "", step],
					(lay[2] as PackedStringArray).size())
				tk[step] = int(tk[step]) + 1
				(tk["px"] as Array).append(px)
				if px < pok:
					tk["small"] = int(tk["small"]) + 1
				if bool(lay[4]):
					var cat: Dictionary = tk["cat"]
					cat[m[0]] = int(cat.get(m[0], 0)) + 1
				if bool(Nav.toast.zone_layout(msg, zn, 14.0)[4]):          # для сравнения: прежний порог 14·k
					tk["over13"] = int(tk["over13"]) + 1
				if step == "д" or step == "е":
					(tk["dpx"] as Array).append(px)
					unfit.append("%04d|%s%s %s «%s»: шаг %s, %d px" % [px, tag, " +спор" if mode == 2 else "", m[0], msg, step,
						px])
				if step == "е":                            # 30.11 (R3/R13): не вошло и при 11 px — обрезано «…»
					bad.append("%s%s: сообщение «%s» (%s) обрезано «…» (шаг е, %d px)" % [tag, " +спор" if mode == 2 else "",
						msg.left(40), m[0], px])
				if not bool(lay[4]):                       # 05.12 (владелец): в зоне (а/б) — по центру экрана, иначе
					var zx0: float = zn[0]                 # ближе к центру внутри зоны (упёрта в край со стороны сдвига)
					var zx1: float = zn[1]
					var cx := floorf(UI.W / 2.0 - r.size.x / 2.0)    # где встала бы по центру
					var inside := r.position.x >= zx0 - 1 and r.end.x <= zx1 + 1
					var mid := absf(r.get_center().x - UI.W / 2.0) <= 1.0
					var pin := (cx < zx0 and absf(r.position.x - zx0) <= 1.0) or (cx + r.size.x > zx1
						and absf(r.end.x - zx1) <= 1.0)
					if inside and mid:
						tk["mid"] = int(tk["mid"]) + 1
					elif inside and pin:
						tk["shift"] = int(tk["shift"]) + 1
						if cx < zx0:                           # сдвинута вправо — упёрта в левый край зоны (x0)
							tk["shift_x0"] = int(tk.get("shift_x0", 0)) + 1
					else:
						bad.append("%s%s: сообщение «%s» %s в зоне [%d, %d] не по центру экрана (%d) и не у края со стороны сдвига" % [
							tag, " +спор" if mode == 2 else "", msg.left(30), _fmt_r(r), zx0, zx1, UI.W / 2])
				if r.end.y > 54.5 or (lay[2] as PackedStringArray).size() > 2:   # 30.11: никогда не ниже шапки
					bad.append("%s: сообщение «%s» %s ниже шапки (%d строк)" % [tag, msg.left(30), _fmt_r(r),
						(lay[2] as PackedStringArray).size()])
				for bt: Array in btns:
					if (bt[1] as Rect2).intersects(r):
						bad.append("%s: сообщение «%s» %s на кнопке %s" % [tag, msg.left(30), _fmt_r(r), bt[0]])
				if r.intersects(title_r) and not r.encloses(title_r):
					bad.append("%s: сообщение «%s» %s закрывает название %s не целиком" % [tag, msg.left(30), _fmt_r(r),
						_fmt_r(title_r)])
	scr.dispute = {}
	scr._dispute_btn.visible = false
	if sk:
		sk.visible = true
	if scr.has_method("sync_head"):
		scr.sync_head()
	Nav.toast.text = ""


## 05.12 (четвёртая внешняя проверка, H3): плашка сообщения в шапке экрана задания не скачет, пока на экране то же
## сообщение. Задания flat (обучение не пройдено: «ПРОПУСТИТЬ ОБУЧЕНИЕ» уходит и возвращается), brake, f5_charge,
## iris_tilt × ПК/телефон × RU/EN × 100/125/150 %: (1) ошибка ремонта настоящим do_action — «Я НЕ СОГЛАСЕН» видна уже в
## кадре ошибки, раскладка плашки в кадре 0 = кадр 1; (2) ошибка на экране (игрок читает), прошло 25 с — кнопка спора
## исчезла (у flat вернулась «ПРОПУСТИТЬ»): прямоугольник плашки и режим тот же, либо прежний лёг бы на кнопку шапки /
## вышел из полосы — тогда пересчитан и ни на что не ложится; въезд не начат заново; (3) то же с закреплённым «Шаг
## пропущен — правильно…» (step_skip при видимой кнопке спора). Возврат: [сценариев, нарушения, пересчитано].
const KEEP_JOBS := ["flat", "brake", "f5_charge", "iris_tilt"]


func toast_keep_check(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var n := 0
	var redo := 0
	for ph: bool in [false, true]:
		for jid: String in KEEP_JOBS:
			for tx: int in [0, 2, 3]:
				for lang: String in ["ru", "en"]:
					Engine.time_scale = 1.0
					_settings(ph, tx, false, lang)
					SaveGame.reset()
					SaveGame.tutorial_skipped = jid != "flat"
					var scr: Node = await _open_repair([jid, 0])
					var tag := "плашка не скачет: %s %s %d%% %s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
						jid]
					if scr.phase != "repair":
						bad.append("%s: не перешли в ремонт" % tag)
						continue
					var sk: Variant = scr.get("_skip")
					if jid == "flat" and (sk == null or not (sk as Control).visible):
						bad.append("%s: обучение не пройдено, а «ПРОПУСТИТЬ ОБУЧЕНИЕ» в шапке нет" % tag)
					# (1) ошибка: кадр 0 — кнопка спора уже видна, раскладка = кадр 1
					var st0: Dictionary = scr.cur_step()
					var wrong := _wrong_tool(st0)
					scr.do_action(wrong, st0["part"])
					n += 1
					var dv0: bool = scr._dispute_btn.visible
					var l0: Array = Nav.toast.layout()
					await R._frames(1)
					var l1: Array = Nav.toast.layout()
					if not dv0:
						bad.append("%s: в кадре ошибки «Я НЕ СОГЛАСЕН» ещё не видна (появится кадром позже)" % tag)
					if (l0[0] as Rect2) != (l1[0] as Rect2) or bool(l0[4]) != bool(l1[4]):
						bad.append("%s: ошибка «%s» — кадр 0 %s, кадр 1 %s" % [tag, Nav.toast.text.left(30), _fmt_r(l0[0]),
							_fmt_r(l1[0])])
					# (2) та же ошибка на экране через 25 с
					Nav.toast.timer = 60.0
					await R._frames(1)
					var la: Array = Nav.toast.layout()
					var ta: float = Nav.toast.t0
					scr.dispute["t"] = float(scr.t) - 26.0
					await R._frames(2)
					n += 1
					redo += _keep_one(scr, tag + " ошибка «%s»" % Nav.toast.text.left(30), la, ta, bad)
					# (3) закреплённое «Шаг пропущен» при видимой кнопке спора, через 25 с
					scr.do_action(wrong, st0["part"])
					scr.step_skip()
					await R._frames(2)
					if not scr._dispute_btn.visible:
						bad.append("%s: после ошибки и пропуска шага «Я НЕ СОГЛАСЕН» не видна" % tag)
					var lb: Array = Nav.toast.layout()
					var tb: float = Nav.toast.t0
					scr.dispute["t"] = float(scr.t) - 26.0
					await R._frames(2)
					n += 1
					redo += _keep_one(scr, tag + " пропуск «%s»" % Nav.toast.text.left(30), lb, tb, bad)
					Nav.toast.text = ""
					Nav.toast.timer = 0.0
	_restore(t0, p0, lang0, text0, font0)
	Nav.toast.text = ""
	Nav.toast.timer = 0.0
	Nav.go("hub")
	await R._frames(2)
	return [n, bad, redo]


## Инструмент, которым шаг st не выполняется (не основной и не из alt_tools).
static func _wrong_tool(st: Dictionary) -> String:
	for tid: String in Content.tools:
		if tid != st["tool"] and tid not in st.get("alt_tools", []):
			return tid
	return ""


## Плашка после того, как «Я НЕ СОГЛАСЕН» исчезла: та же — 0; пересчитана (прежняя легла бы на кнопку / вышла из
## полосы) и ни на что не ложится — 1; иначе нарушение.
func _keep_one(scr: Node, tag: String, before: Array, t0_: float, bad: PackedStringArray) -> int:
	if not Nav.toast.in_header():
		bad.append("%s: сообщения в шапке уже нет" % tag)
		return 0
	var after: Array = Nav.toast.layout()
	if scr._dispute_btn.visible:
		bad.append("%s: через 25 с «Я НЕ СОГЛАСЕН» не исчезла" % tag)
	var sk: Variant = scr.get("_skip")
	if sk != null and not (sk as Control).visible:
		bad.append("%s: через 25 с «ПРОПУСТИТЬ ОБУЧЕНИЕ» не вернулась" % tag)
	if Nav.toast.t0 != t0_:
		bad.append("%s: въезд плашки начат заново" % tag)
	var r0: Rect2 = before[0]
	var r1: Rect2 = after[0]
	if r0 == r1 and bool(before[4]) == bool(after[4]):
		return 0
	var h0 := _head_hits(scr, r0, bool(before[4]))
	var h1 := _head_hits(scr, r1, bool(after[4]))
	if h0.is_empty():
		bad.append("%s: плашка перескочила %s (%s) → %s (%s), хотя прежняя ни на что не ложилась" % [tag, _fmt_r(r0),
			"поверх названия" if bool(before[4]) else "в зоне", _fmt_r(r1), "поверх названия" if bool(after[4]) else "в зоне"])
	if not h1.is_empty():
		bad.append("%s: пересчитанная плашка %s на %s" % [tag, _fmt_r(r1), ", ".join(h1)])
	return 1


## На что в шапке экрана задания легла бы плашка r: видимые кнопки шапки (верх < 56), выход из полосы (левее «назад»
## + 6, правее W − 8, ниже шапки), название задания не целиком (в зоне — левее конца названия + 12; поверх — короче
## названия).
static func _head_hits(scr: Node, r: Rect2, over: bool) -> PackedStringArray:
	var out: PackedStringArray = []
	var zn: Array = Nav.toast.zone()
	if not zn.is_empty() and (r.position.x < float(zn[2]) - 0.5 or r.end.x > UI.W - 8 + 0.5):
		out.append("край полосы [%d, %d]" % [zn[2], UI.W - 8])
	if not zn.is_empty() and ((not over and r.position.x < float(zn[0]) - 0.5) or (over and r.end.x < float(zn[3]) - 0.5)):
		out.append("название задания не целиком (конец %d)" % zn[3])
	if r.position.y < -0.5 or r.end.y > 54.5:
		out.append("низ шапки")
	for c: Node in scr.find_children("*", "BaseButton", true, false):
		var b := c as Control
		if b and b.is_visible_in_tree() and b.get_global_rect().position.y < 56 and b.get_global_rect().intersects(r):
			out.append(str(b.name))
	return out


## 05.12 (четвёртая внешняя проверка, H4, H7): экран провала Гильдии и окно спецификации — текст в своих рамках, по
## всем сочетаниям: RU/EN × 100/112/125/150 % × обычный/«лёгкий» шрифт × ПК/телефон.
## H4 (failed.gd): все сообщения провала безопасности (каждый шаг, у которого в after шаг safety, во всех заданиях
## Гильдии — тем же текстом, что tech.fail_tech) и лимит ошибок экзамена — разбор целиком в красной карточке (низ
## последней строки не ниже низа карточки − 8), кегль не мельче 13.
## H7 (spec_dialog.gd): все шаги со спецификацией во всех заданиях Гильдии — варианты не на кнопках «ОТКРЫТЬ МАНУАЛ» /
## «ПОЗЖЕ», не друг на друге и не на вопросе; текст варианта помещается в карточку варианта.
## Возврат: [сообщений провала × сочетаний, спецификаций × сочетаний, нарушения, мельчайший кегль разбора].
func guild_fit_check(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var n_fail := 0
	var n_spec := 0
	var min_sz := 99
	Engine.time_scale = 25.0
	SaveGame.reset()
	var fails: Array = []                            # [задание, текст]
	for tj: Dictionary in Content.tech_jobs:
		var by_id := {}
		for st: Dictionary in tj["steps"]:
			by_id[st["id"]] = st
		for st: Dictionary in tj["steps"]:
			for a: String in st.get("after", []):
				var pre: Dictionary = by_id.get(a, {})
				if pre.get("safety", false):
					fails.append([tj["id"], "Ты попытался: «%s» — не выполнив шаг техники безопасности: «%s». " % [st["instr"],
						pre["instr"]] + str(pre.get("failnote", "")), false])
	fails.append([Content.tech_jobs[0]["id"], "Лимит ошибок экзамена исчерпан: %d при допустимых %d. Бренна молча закрывает ведомость."
		% [4, 3], true])
	for ph: bool in [false, true]:
		for tx: int in [0, 1, 2, 3]:
			for ef: bool in [false, true]:
				for lang: String in ["ru", "en"]:
					_settings(ph, tx, ef, lang)
					var key := "%s %s %d%% %s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
						"лёгкий" if ef else "обычный"]
					# H4: экран провала
					Nav.go("failed", {"msg": fails[0][1], "exam": false, "job": fails[0][0], "zap": false})
					await R._frames(2)
					var fs: Node = Nav.current
					for f: Array in fails:
						fs.msg = f[1]
						fs.exam = f[2]
						n_fail += 1
						var sz: int = fs.msg_size() if fs.has_method("msg_size") else 19
						var card := Rect2(UI.W / 2.0 - 420, 190, 840, 220)
						var ls := UI.wrap_lines(Loc.t(f[1]), card.size.x - 52, sz)
						var bottom := card.position.y + 24 + ls.size() * (UI.line_height(sz) + 2) - 2
						min_sz = mini(min_sz, sz)
						if bottom > card.end.y - 8 + 0.01 or sz < 13:
							bad.append("провал %s %s: разбор «%s» кеглем %d, %d строк — низ %d, карточка до %d" % [key, f[0],
								Loc.t(f[1]).left(40), sz, ls.size(), bottom, card.end.y])
					# H7: окно спецификации
					for tj: Dictionary in Content.tech_jobs:
						var spec_steps: Array = (tj["steps"] as Array).filter(func(s: Dictionary) -> bool:
							return s.get("spec") is Dictionary)
						if spec_steps.is_empty():
							continue
						Nav.go("tech", {"job": tj["id"], "exam": false})
						await R._frames(2)
						var scr: Node = Nav.current
						for p: String in scr.job.get("manual", []):
							scr.manual_viewed[p] = true
						for st: Dictionary in spec_steps:
							scr.manual_viewed[st["spec"]["manual"]] = true
							scr.open_spec(st)
							await R._frames(1)
							var dlg: SpecDialog = scr.spec_dlg
							n_spec += 1
							var tag := "спецификация %s %s/%s" % [key, tj["id"], st["id"]]
							var btns: Array = []
							for nm: String in ["OpenManual", "Later"]:
								btns.append([nm, (dlg.get_node(nm) as Control).get_global_rect()])
							var prev := Rect2()
							var opts: Array = st["spec"]["options"]
							for i in opts.size():
								var ob := dlg.get_node("Opt_%d" % i) as Control
								var r := ob.get_global_rect()
								for bt: Array in btns:
									if r.intersects(bt[1]):
										bad.append("%s: вариант %d %s на кнопке %s %s" % [tag, i + 1, _fmt_r(r), bt[0], _fmt_r(bt[1])])
								if prev.has_area() and r.intersects(prev):
									bad.append("%s: вариант %d %s на варианте %d" % [tag, i + 1, _fmt_r(r), i])
								if i == 0 and r.position.y < dlg._prompt_bottom() - 0.01:
									bad.append("%s: первый вариант %s на вопросе (низ %d)" % [tag, _fmt_r(r), dlg._prompt_bottom()])
								prev = r
								var osz: float = dlg.opt_size(i) if dlg.has_method("opt_size") else 16.0
								var ols := UI.wrap_lines(Loc.t(opts[i][0]), r.size.x - 28, osz)
								var th := 12 + ols.size() * (UI.line_height(osz) + 2) - 2
								if th > r.size.y - 4 + 0.01:
									bad.append("%s: текст варианта %d (%d строк кеглем %s) ниже карточки: %d > %d" % [tag, i + 1,
										ols.size(), osz, th, r.size.y - 4])
							scr.close_spec()
	# 12.12 (аудит VD4/VP3): карточки Гильдии со сданными заданиями — «✔ сдано» не на миниатюре коляски, миниатюра и
	# метка целиком внутри карточки, метка без «…»; все 6 карточек × ПК/телефон × RU/EN × 100/112/125/150 % × обычный/лёгкий.
	var n_card := 0
	for tj: Dictionary in Content.tech_jobs:
		SaveGame.done[tj["id"]] = true
	for ph: bool in [false, true]:
		for tx: int in [0, 1, 2, 3]:
			for ef: bool in [false, true]:
				for lang: String in ["ru", "en"]:
					_settings(ph, tx, ef, lang)
					var key := "%s %s %d%% %s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
						"лёгкий" if ef else "обычный"]
					Nav.go("guild")
					await R._frames(2)
					var gs: Node = Nav.current
					for b: GameButton in gs._cards:
						var i := int(b.get_meta("i"))
						var card := Rect2(Vector2.ZERO, b.size)
						var lay: Dictionary = gs.card_layout(i, card)
						var tag := "Гильдия %s карточка %d (%s)" % [key, i + 1, Content.tech_jobs[i]["id"]]
						n_card += 1
						var cr: Rect2 = lay["chair"]
						var lr: Rect2 = lay["done_rect"]
						if not lay["done"] or not lr.has_area():
							bad.append("%s: нет метки «✔ сдано» у сданного задания" % tag)
							continue
						if not cr.has_area():
							bad.append("%s: нет миниатюры коляски" % tag)
						elif not card.encloses(cr):
							bad.append("%s: миниатюра %s выходит за карточку %s" % [tag, _fmt_r(cr), _fmt_r(card)])
						if cr.has_area() and lr.intersects(cr):
							bad.append("%s: метка %s на миниатюре %s" % [tag, _fmt_r(lr), _fmt_r(cr)])
						if not card.encloses(lr):
							bad.append("%s: метка %s выходит за карточку %s" % [tag, _fmt_r(lr), _fmt_r(card)])
						if str(lay["done_text"]) != Loc.t("✔ сдано"):
							bad.append("%s: метка обрезана «%s»" % [tag, lay["done_text"]])
	SaveGame.reset()
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	return [n_fail, n_spec, bad, min_sz, n_card]


## 26.12 (проверка после новогодних заданий): осмотр — текст каждого диагноза целиком в своей карточке, карточки не
## заходят друг на друга, на «СНОСКИ МАНУАЛА» и за низ экрана, буквы не мельче обычных 11 пикселей; названия деталей —
## без «…». Все варианты всех заданий × RU/EN × 100/112/125/150 % × обычный/«лёгкий» шрифт × ПК/телефон.
## Возврат: [карточек × сочетаний, нарушения, {кегль: сколько экранов}, экранов с карточками разной высоты].
func diag_fit_check(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var n := 0
	var sizes := {}
	var uneven := 0
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for ph: bool in [false, true]:
		for tx: int in [0, 1, 2, 3]:
			for ef: bool in [false, true]:
				for lang: String in ["ru", "en"]:
					_settings(ph, tx, ef, lang)
					var key := "%s %s %d%% %s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
						"лёгкий" if ef else "обычный"]
					for j: Dictionary in Content.jobs:
						for v in maxi(1, (j.get("variants", []) as Array).size()):
							Nav.go("job", {"job": j["id"], "variant": v})
							await R._frames(1)
							var scr: Node = Nav.current
							var tag := "осмотр %s %s/%d" % [key, j["id"], v + 1]
							var s: int = scr._dsize
							sizes[s] = int(sizes.get(s, 0)) + 1
							if UI.fs(s) < 11:
								bad.append("%s: диагнозы кеглем %d — %d пикселей" % [tag, s, UI.fs(s)])
							var floor_y: float = 712.0
							var nb := scr.get_node_or_null("Notes") as Control
							if nb and not ph:
								floor_y = nb.position.y - 4
							var prev := Rect2()
							var hs := {}
							for b: GameButton in scr._diag_btns:
								n += 1
								var r := Rect2(b.position, b.size)
								hs[r.size.y] = true
								var txt := Loc.t(scr.job["diagnosis"][int(b.get_meta("i"))]["text"])
								var ls := UI.wrap_lines(txt, r.size.x - 24, s)
								var th := 6 + ls.size() * (UI.line_height(s) + 2) - 2
								if th > r.size.y - 4 + 0.01:
									bad.append("%s: «%s» — %d строк кеглем %d, низ %d, карточка %d" % [tag, txt.left(40), ls.size(), s, th, r.size.y])
								for ln: String in ls:
									if UI.text_width(ln, s) > r.size.x - 24 + 0.5:
										bad.append("%s: «%s» шире карточки" % [tag, ln])
								if prev.has_area() and r.intersects(prev):
									bad.append("%s: карточка %s на соседней %s" % [tag, _fmt_r(r), _fmt_r(prev)])
								if r.end.y > floor_y + 0.01:
									bad.append("%s: карточка %s ниже %d" % [tag, _fmt_r(r), floor_y])
								prev = r
							if hs.size() > 1:
								uneven += 1
							for pid: String in scr.job["parts"]:
								for nm: Array in [scr.part_label(pid, true), scr.part_label(pid, false, true)]:   # с ✔ и с книжкой
									if str(nm[0]) != Loc.t(Content.part_name(pid)):
										bad.append("%s: деталь обрезана «%s»" % [tag, nm[0]])
										break
	SaveGame.reset()
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	return [n, bad, sizes, uneven]


## 26.12: окно учителя со всеми пунктами сразу (27 заданий и 9 примерок) — конструктор, «Итог задания» и «Результат
## ученика»: каждый пункт нарисован; в конструкторе — целиком, в итогах из двух столбцов поломка может кончаться на «…»,
## но имя клиента видно всё. RU/EN × 100/112/125/150 % × обычный/«лёгкий» шрифт × ПК/телефон.
## Возврат: [пунктов × окон × сочетаний, нарушения].
func share_fit_check(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var n := 0
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var items: Array = Share.job_ids() + Share.seat_ids()
	for ph: bool in [false, true]:
		for tx: int in [0, 1, 2, 3]:
			for ef: bool in [false, true]:
				for lang: String in ["ru", "en"]:
					_settings(ph, tx, ef, lang)
					var key := "%s %s %d%% %s" % ["телефон" if ph else "ПК", lang, [100, 112, 125, 150][tx],
						"лёгкий" if ef else "обычный"]
					Nav.go("hub")
					await R._frames(1)
					for what: String in ["builder", "summary", "result"]:
						if what == "builder":
							Share.open({"mode": "builder", "sel": items.duplicate(), "name": "Анна"})
						elif what == "summary":
							Share.start_assignment(Share.assign_parse({"jobs": Share.job_ids(), "seat": Share.seat_ids(), "from": "Анна",
								"title": "Всё сразу"}))
							for i in items.size():                    # половина сделана: «ошибок 12 · 65:10» и «не сделано»
								if i % 2 == 0:
									SaveGame.assign_record(items[i], 12, 3910)
							Nav.go("hub")
							await R._frames(1)
							Share.open({"mode": "summary"})
						else:
							var res := Share.assign_result()
							Share._close_dlg()
							SaveGame.exit_assignment()
							Share.open({"mode": "result", "res": res})
						UI.seen = {}
						UI.seen_on = true
						Share.dlg.queue_redraw()
						for c: Node in Share.dlg.get_children():
							if c is CanvasItem:
								(c as CanvasItem).queue_redraw()
						await R._frames(2)
						UI.seen_on = false
						var drawn: Array = UI.seen.keys()
						for id: String in items:
							n += 1
							var j := Content.job_by_id(id)
							var full := what == "builder"
							var want: Array = [Share.item_label(id)]
							if full and not j.is_empty():
								want = [Loc.t(j["client"]), Loc.t(j["title"])]
							var least := "" if j.is_empty() else Loc.t(j["client"]) + " —"
							for w: String in want:
								var got: Array = drawn.map(func(d: String) -> String: return d.trim_prefix("✔ ").trim_prefix("○ ")).filter(
									func(d: String) -> bool: return d == w or (d.ends_with("…") and w.begins_with(d.trim_suffix("…"))))
								if w in got or (not full and least != "" and got.any(func(d: String) -> bool: return d.begins_with(least))):
									continue
								bad.append("%s, %s: «%s» %s" % [key, {"builder": "конструктор", "summary": "итог задания",
									"result": "результат ученика"}[what], w, "обрезано: «%s»" % got[0] if got else "не нарисовано"])
						if what != "summary":
							Share._close_dlg()
	UI.seen = {}
	SaveGame.reset()
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	return [n, bad]


## 05.12 (четвёртая внешняя проверка, H6): телефон, ремонт без выбранного инструмента — строка-подсказка над плитками
## (общая подсказка и фраза про сноски мануала, ToolPanel.big_hint_layout) целиком, без «…»: задания со сносками ×
## RU/EN × 100/112/125/150 % × обычный/«лёгкий» × касание/мышь; кегль не мельче дна 11.
## Возврат: [сочетаний, нарушения, кегль по размерам текста].
func book_hint_check(runner: Node) -> Array:
	R = runner
	var t0: int = UI._touch
	var p0: int = UI._phone
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var bad: PackedStringArray = []
	var n := 0
	var sizes := {}
	Engine.time_scale = 25.0
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	for jid: String in ["aeroz_lock", "flat"]:
		_settings(true, 0, false, "ru")
		var scr: Node = await _open_repair([jid, 0])
		var book: bool = not Content.manual_notes.get(jid, {}).is_empty()
		for touch: int in [1, 0]:
			for tx: int in [0, 1, 2, 3]:
				for ef: bool in [false, true]:
					for lang: String in ["ru", "en"]:
						_settings(true, tx, ef, lang)
						UI._touch = touch
						scr.rebuild()
						await R._frames(1)
						scr.sel_tool = ""
						var tp: ToolPanel = scr.tools
						var tag := "строка-подсказка телефон %s %s %d%% %s %s" % ["касание" if touch else "мышь", lang,
							[100, 112, 125, 150][tx], "лёгкий" if ef else "обычный", jid]
						var lay: Dictionary = tp.big_hint_layout()
						n += 1
						var s: int = lay["s"]
						var k := "%d%%%s" % [[100, 112, 125, 150][tx], " лёгкий" if ef else ""]
						sizes[k] = mini(int(sizes.get(k, 99)), s)
						if s < 11:
							bad.append("%s: кегль %d мельче 11" % [tag, s])
						if int(lay["nh"]) < UI.wrap_lines(lay["hint"], lay["w"], s).size():
							bad.append("%s: общая подсказка обрезана «…» (%d из %d строк)" % [tag, lay["nh"],
								UI.wrap_lines(lay["hint"], lay["w"], s).size()])
						if book and int(lay["nb"]) < UI.wrap_lines(lay["bt"], float(lay["w"]) - 24, s).size():
							bad.append("%s: фраза про сноски «%s» обрезана «…» (%d из %d строк кеглем %d)" % [tag, lay["bt"],
								lay["nb"], UI.wrap_lines(lay["bt"], float(lay["w"]) - 24, s).size(), s])
						if not book and int(lay["nb"]) != 0:
							bad.append("%s: фраза про сноски у задания без сносок" % tag)
	_restore(t0, p0, lang0, text0, font0)
	Nav.go("hub")
	await R._frames(2)
	return [n, bad, sizes]
