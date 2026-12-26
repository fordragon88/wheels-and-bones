extends Node
## Аудит 26.12 (Codex, gpt-6.3-astra: tools/external_review/2026-12-26_astra, находки KA…). Зовёт самопроверка
## (tests/selftest_runner.gd, и отдельно «-- --test --only review-1226»). run(R) → строка для итога; ошибки — R.err().
##   KA1 — девять ссылок-заданий подряд и возврат к первой: она продолжается с места, остальные целы;
##   KA2 — пока ответ таблицы шёл, ученик доделал пункт и открыл другую ссылку: прежний итог не «отправлен»;
##   KA3 — «вечеринку видел» едет вместе с кодом прогресса, а чужой код его не оставляет и не приносит;
##   KA4 — цифра на плитке в окне учителя — тот номер, под которым пункт увидит ученик;
##   KC2 — телефон: подсказка наставника не мельче 12, если есть место у «+ / −»;
##   KC7 — экран итога: реплика под карточкой не касается карточки и кнопки и не шире карточки.
## Всё в памяти (SaveGame.persist = false), в таблицу ничего не уходит (Feedback.track_test).

var R: Node


func run(runner: Node) -> String:
	R = runner
	var persist0: bool = SaveGame.persist
	var asked0: bool = Share.resume_asked
	var tt0 := Feedback.track_test
	SaveGame.persist = false
	Share.resume_asked = true
	var done: PackedStringArray = []
	_nine_links()
	done.append("девятая ссылка не вытесняет ту, к которой вернулись (KA1)")
	_sent_old()
	done.append("прежний неполный итог не «отправлен» (KA2)")
	_party_code()
	done.append("вечеринка переезжает с кодом прогресса (KA3)")
	await _pick_numbers()
	done.append("номера плиток — как у ученика (KA4)")
	done.append(await _fits())
	Feedback.track_test = tt0
	SaveGame.persist = persist0
	Share.resume_asked = asked0
	SaveGame.reset()
	Nav.go("hub")
	await _frames(2)
	return "аудит 26.12: " + ", ".join(done)


func _fail(msg: String) -> void:
	R.err("аудит 26.12: " + msg)


func _frames(n: int) -> void:
	for i in n:
		await get_tree().process_frame


func _old_ids() -> Array:
	return SaveGame.assign_old.map(func(e: Dictionary) -> String: return e["id"])


# ---------------- KA1 ----------------

func _nine_links() -> void:
	SaveGame.reset()
	var n := SaveGame.ASSIGN_KEEP + 1
	var links: Array = []
	for i in n:
		var a := Share.assign_parse({"jobs": "flat,caster", "from": "T%d" % i})
		links.append(a)
		SaveGame.start_assignment(a)
		SaveGame.assign_record("flat", i + 1, 10 + i)
	# текущее — девятое, прежних ровно ASSIGN_KEEP; к каждому возвращаемся по кругу дважды
	for k in n * 2:
		var i := k % n
		SaveGame.start_assignment(links[i])
		var a := SaveGame.assign
		if a["id"] != links[i]["id"] or not SaveGame.assign_on() or a["errors"] != {"flat": i + 1} or a["secs"] != {"flat": 10 + i}:
			_fail("KA1: возврат к ссылке %d — не с места: %s" % [i + 1, a])
			return
		var ids := _old_ids()
		if ids.size() != SaveGame.ASSIGN_KEEP or a["id"] in ids:
			_fail("KA1: после возврата к ссылке %d прежних %d: %s" % [i + 1, ids.size(), ids])
			return
		for j in n:
			if j != i and not links[j]["id"] in ids:
				_fail("KA1: возврат к ссылке %d вытеснил ссылку %d" % [i + 1, j + 1])
				return


# ---------------- KA2 ----------------

func _sent_old() -> void:
	if not Share.can_send():
		_fail("KA2: в игре не задан адрес таблицы — проверить нечего")
		return
	for more: bool in [true, false]:              # доделан ещё пункт / итог прежний
		SaveGame.reset()
		Share._send_body.clear()
		Share._sending.clear()
		Feedback.track_test = "wait"
		var first := Share.assign_parse({"jobs": "flat,caster", "from": "A"})
		SaveGame.start_assignment(first)
		SaveGame.assign_record("flat", 0, 10)
		var c0 := Feedback.captured.size()
		Share.send_result()
		if Feedback.captured.size() != c0 + 1:
			_fail("KA2: запрос не собрался")
			return
		var uid: String = Feedback.captured[c0]["uid"]
		if more:
			SaveGame.assign_record("caster", 1, 20)
		SaveGame.start_assignment(Share.assign_parse({"jobs": "brake", "from": "B"}))
		Feedback.track_set_test(uid, "ok")
		Share.send_tick(0.1)
		var i := SaveGame._old_find(SaveGame.assign_old, first["id"])
		if i < 0:
			_fail("KA2: прежнее задание пропало")
		elif SaveGame.assign_old[i]["sent"] == more:
			_fail("KA2: %s, а sent прежнего = %s" % ["ушёл итог 1 из 2, сделано 2 из 2" if more else "итог не менялся",
				SaveGame.assign_old[i]["sent"]])
	Share._send_body.clear()
	Share._sending.clear()


# ---------------- KA3 ----------------

func _code(ids: Array, seen: bool) -> Dictionary:
	SaveGame.reset()
	for j: String in ids:
		SaveGame.mark_job(j, 3)
	SaveGame.ending_seen = seen
	var got := Share.decode(Share.encode("P", Share.progress_pack()))
	return Share.progress_unpack(got[1])


func _party_code() -> void:
	var all: Array = Share.job_ids()
	var old: Array = all.slice(0, 21)            # прошёл всё, что было до новогодних героев
	SaveGame.reset()
	if Share.progress_pack().has("f"):
		_fail("KA3: у не видевшего вечеринку в коде лишнее поле")
	var p := _code(old, true)
	SaveGame.reset()                             # чистое устройство
	if not SaveGame.apply_progress(p) or not SaveGame.ending_seen or SaveGame.user_done_count() != old.size():
		_fail("KA3: 21 ремонт с вечеринкой на новом устройстве — видел %s" % SaveGame.ending_seen)
	p = _code(["flat"], false)
	_code(old, true)                             # на устройстве — прогресс видевшего
	if not SaveGame.apply_progress(p) or SaveGame.ending_seen:
		_fail("KA3: код новичка — «вечеринку видел» осталось от прежнего игрока")
	if SaveGame.restore_backup() != SaveGame.RESTORE_OK or not SaveGame.ending_seen:
		_fail("KA3: возврат прежнего прогресса — «вечеринку видел» пропало")
	p = _code(old, false)                        # старый код (без поля) того же самого прогресса
	SaveGame.ending_seen = true
	if p.has("ending_seen") or not SaveGame.apply_progress(p) or not SaveGame.ending_seen:
		_fail("KA3: свой же старый код убрал «вечеринку видел»")
	for bad: Variant in ["1", 1, null, [true]]:
		if Share.progress_unpack({"v": 1, "f": bad}).has("ending_seen"):
			_fail("KA3: поле f = %s принято за «видел»" % [bad])


# ---------------- KA4 ----------------

func _pick_numbers() -> void:
	SaveGame.reset()
	Nav.go("hub")
	await _frames(1)
	Share.open({"mode": "builder", "sel": []})
	await _frames(1)
	var d := Share.dlg
	if d == null:
		_fail("KA4: окно сборки ссылки не открылось")
		return
	var seat: String = Share.seat_ids()[2]
	for k: String in [seat, "caster", "flat"]:
		d.action("pick:" + k)
	var got := {}
	for k: String in [seat, "caster", "flat", "brake"]:
		got[k] = d.pick_no(k)
	if got != {seat: 3, "caster": 1, "flat": 2, "brake": 0}:
		_fail("KA4: номера плиток %s" % got)
	var items := Share.assign_items(Share._builder_assign(d.ui))
	for i in items.size():
		if d.pick_no(items[i]) != i + 1:
			_fail("KA4: у ученика %d-й пункт %s, на плитке %d" % [i + 1, items[i], d.pick_no(items[i])])
	d.action("pick:caster")
	if d.pick_no(seat) != 2 or d.pick_no("caster") != 0:
		_fail("KA4: после снятия отметки номера %d и %d" % [d.pick_no(seat), d.pick_no("caster")])
	Share.close()
	await _frames(1)


# ---------------- KC2, KC7: раскладка ----------------

## Все ремонты (и про-задания на итоге) × RU/EN × 100/150 % × обычный/лёгкий шрифт.
func _fits() -> String:
	var ph0: int = UI._phone
	var tc0: int = UI._touch
	var lang0 := Loc.code
	var text0: int = Settings.a11y.get("text", 0)
	var font0: bool = Settings.a11y.get("font", false)
	var barty0: Variant = Settings.a11y.get("barty")
	SaveGame.reset()
	SaveGame.tutorial_skipped = true
	var tiny := 0
	var n_job := 0
	var n_res := 0
	var small := 99
	var shrunk := 0
	var gpx := 99
	for lang: String in ["ru", "en"]:
		for tx: int in [0, 3]:
			for ef: bool in [false, true]:
				var key := "%s %d%%%s" % [lang, [100, 112, 125, 150][tx], " лёгкий" if ef else ""]
				_mode(true, tx, ef, lang)
				for j: Dictionary in Content.jobs:
					Nav.go("job", {"job": j["id"], "variant": 0})
					await _frames(1)
					var m: SpeechBubble = Nav.current._mentor
					n_job += 1
					var lay: Array = m.col_layout()
					var px := UI.fs(float(m.alt_layout()[1] if bool(lay[5]) else lay[2]))
					small = mini(small, px)
					if not bool(lay[5]) and float(lay[2]) < SpeechBubble.COL_MIN_PH and bool(m.alt_layout()[3]):
						tiny += 1
						_fail("KC2 %s %s: подсказка кеглем %s в полоске %d px, хотя у «+ / −» место есть"
							% [key, j["id"], lay[2], m.col.size.y])
				_mode(false, tx, ef, lang)
				var all: Array = Content.jobs + Content.tech_jobs
				for j: Dictionary in all:
					for g: String in [_widest(Content.talk["martin"]["good"] + Content.talk["martin"]["mistake"]),
							_widest(Content.talk["leg_gags"])]:
						Nav.go("result", {"job": Content.job_by_id(j["id"]), "stars": 3, "gag": g, "mistakes": 0})
						var scr: Node = Nav.current
						scr.st = 10.0
						await _frames(2)
						n_res += 1
						var card: Rect2 = scr._card
						var gr: Rect2 = scr._gag_r.grow_individual(8, 4, 8, 4)      # плашка — с полями
						var tag := "KC7 %s %s «%s»" % [key, j["id"], Loc.t(g).left(28)]
						if not card.has_area() or not gr.has_area():
							_fail(tag + ": карточка или реплика не нарисованы")
						if gr.position.y < card.end.y:
							_fail("%s: реплика на карточке (%d < %d)" % [tag, gr.position.y, card.end.y])
						if gr.position.x < card.position.x - 9 or gr.end.x > card.end.x + 9:
							_fail("%s: реплика шире карточки (%d…%d)" % [tag, gr.position.x, gr.end.x])
						if gr.end.y > scr._btn.position.y:
							_fail("%s: реплика на кнопке (%d > %d)" % [tag, gr.end.y, scr._btn.position.y])
						if UI.fs(scr._gag_sz) < UI.fs(17):
							shrunk += 1
							gpx = mini(gpx, UI.fs(scr._gag_sz))
	_mode(false, text0, font0, lang0)
	UI._phone = ph0
	UI._touch = tc0
	Settings.a11y["barty"] = barty0
	if barty0 == null:
		Settings.a11y.erase("barty")
	Settings.changed.emit("phone")
	return "подсказка на телефоне (%d экранов, от %d px) и реплика на итоге (%d%s) — на своих местах (KC2, KC7)" % [n_job, small,
		n_res, ", мельче обычного — %d, от %d px" % [shrunk, gpx] if shrunk else ""]


func _mode(ph: bool, tx: int, ef: bool, lang: String) -> void:
	UI._touch = 1 if ph else 0
	UI.set_phone(ph)
	Settings.a11y["text"] = tx
	Settings.a11y["font"] = ef
	UI.clear_font_cache()
	Loc.code = lang
	Settings.lang = lang


func _widest(rows: Array) -> String:
	var best := ""
	for s: String in rows:
		if best == "" or UI.text_width(Loc.t(s), 17) > UI.text_width(Loc.t(best), 17):
			best = s
	return best
