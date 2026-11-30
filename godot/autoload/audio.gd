extends Node
## Звук: Audio.sfx("ok") — эффекты из content/sfx/*.wav (выгружены из синтезатора pygame-версии);
## музыка сцен из content/music с плавной сменой (старая тема гаснет ~0,7 с, новая вступает ~1,5 с — как
## music_update) и приглушением в рабочих сценах (полная громкость первые 45 с, потом за 12 с — в тихий фон 18 %).
## Громкости — из Settings.vol (master/music/sfx/amb, on). Фоновые петли сцен (set_ambient) — amb_<фон>.wav
## (выгружены из синтезатора pygame), по фону экрана: старая гаснет 0,4 с, новая вступает 0,9 с.
## Тон насоса по давлению (snd_pitch) — pitch_00…pitch_20.wav.
## Браузер: эффекты и фоновые петли — режим Sample (Web Audio, по умолчанию с 4.3: без треска в однопоточной сборке);
## музыка — не через AudioStreamPlayer, а элементом <audio> страницы (Web.music_*): файл рядом с игрой (в пакете
## её нет — первая загрузка легче), браузер декодирует поток сам, а Sample распаковал бы всю тему в память разом.

const SFX_DIR := "res://content/sfx/"
const MUSIC_DIR := "res://content/music/"
const POOL := 8

var _sfx: Dictionary = {}
var _players: Array[AudioStreamPlayer] = []
var _next := 0
var _music: AudioStreamPlayer
var _cur_theme := ""
var _want_theme := ""
var _xf := 1.0                          # громкость перехода между темами
var _duck := 1.0
var _scene := ""
var _scene_t := 0.0
var _loud_scenes: Array = ["title", "intro", "ending", "credits"]
var _full := 45.0
var _fade := 12.0
var _bed := 0.18
var played: Array[String] = []          # последние эффекты (для тестов)
var _amb: AudioStreamPlayer
var _amb_old: AudioStreamPlayer
var _amb_name := ""
var _amb_k := 0.0                        # вступление новой петли 0..1
var _amb_old_k := 0.0
var _silent := false                     # браузер без Web Audio (WebKit Playwright под Windows): эффекты не запускать —
                                         # Godot на каждый писал бы «driver doesn't support sample playback» в консоль


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	if OS.has_feature("web"):
		_silent = str(JavaScriptBridge.eval("typeof (window.AudioContext || window.webkitAudioContext)", true)) == "undefined"
	# 28.11: в браузере шины на лету НЕ добавлять. Godot 4.7.2 (режим Sample): AudioServer.add_bus() без позиции → в
	# JS add_sample_bus(-1) → Bus.addAt(-1) → move(id, -1) → splice(-2, …): новая шина встаёт В НАЧАЛО (шина 0), Master
	# становится 1, и set_bus_send переподключает выход Master ко входу новой шины, а та шлёт в Master — кольцо без
	# DelayNode, Web Audio его глушит: эффекты в браузере молчали с первого среза. Громкость и так — volume_db плеера.
	var web := OS.has_feature("web")
	var sfx_bus := "Master" if web else "Sfx"
	if not web:
		for b: String in ["Music", "Sfx"]:
			if AudioServer.get_bus_index(b) < 0:
				AudioServer.add_bus()
				AudioServer.set_bus_name(AudioServer.bus_count - 1, b)
				AudioServer.set_bus_send(AudioServer.bus_count - 1, "Master")
	for i in POOL:
		var p := AudioStreamPlayer.new()
		p.bus = sfx_bus
		add_child(p)
		_players.append(p)
	_music = AudioStreamPlayer.new()
	_music.bus = "Master" if web else "Music"
	add_child(_music)
	_amb = AudioStreamPlayer.new()
	_amb.bus = sfx_bus
	add_child(_amb)
	_amb_old = AudioStreamPlayer.new()
	_amb_old.bus = sfx_bus
	add_child(_amb_old)
	var m: Dictionary = Content.consts.get("music", {})
	_full = float(m.get("full", _full))
	_fade = float(m.get("fade", _fade))
	_bed = float(m.get("bed", _bed))
	_loud_scenes = m.get("loud_scenes", _loud_scenes)
	var dir := DirAccess.open(SFX_DIR)
	if dir:
		for f in dir.get_files():
			var name := f.trim_suffix(".import").trim_suffix(".remap")   # в экспорте лежат .import/.remap
			if name.ends_with(".wav") and not _sfx.has(name.get_basename()):
				var s: AudioStream = load(SFX_DIR + name) as AudioStream
				if s:
					_sfx[name.get_basename()] = s
	Settings.changed.connect(func(_k: String) -> void: apply_volume())
	apply_volume()


var last_sfx: Array = ["", 0.0]
var sfx_count := 0                       # ?diag=1: сколько эффектов запущено (видно, что эффекты идут)          # ?diag=1: последний эффект и его volume_db (дошла ли громкость)


func has_sfx(name: String) -> bool:
	return _sfx.has(name)


func sfx(name: String) -> void:
	played.append(name)
	if played.size() > 40:
		played.remove_at(0)
	if not Settings.vol.get("on", true) or _silent:
		return
	var s: AudioStream = _sfx.get(name)
	if s == null:
		return
	var p := _players[_next]
	_next = (_next + 1) % POOL
	p.stream = s
	p.volume_db = linear_to_db(maxf(0.0001, float(Settings.vol["master"]) * float(Settings.vol["sfx"])))
	last_sfx = [name, snappedf(p.volume_db, 0.1)]
	sfx_count += 1
	p.play()


## Остановить всё (выход из тестов: иначе проигрываемые звуки «текут» при закрытии).
func stop_all() -> void:
	for p in _players:
		p.stop()
		p.stream = null
	_music.stop()
	_music.stream = null
	if Web.on:
		Web.music_stop()
	for p in [_amb, _amb_old]:
		p.stop()
		p.stream = null
	_amb_name = ""
	_sfx.clear()
	_cur_theme = ""
	_want_theme = ""


## Тон по значению 0..1 (давление насоса): чем больше, тем выше — слышно без экрана.
func pitch(frac: float) -> void:
	sfx("pitch_%02d" % clampi(int(frac * 20), 0, 20))


## Фоновая петля под фон сцены (set_ambient): bg — имя картинки фона («bg_workshop.png»), "" — тишина.
func ambient(bg: String) -> void:
	if bg == _amb_name:
		return
	_amb_name = bg
	if _amb.playing and not OS.has_feature("web"):   # старая гаснет 0,4 с (браузер — см. _set_db: сразу стоп)
		_amb_old.stream = _amb.stream
		_amb_old.play(_amb.get_playback_position())
		_amb_old_k = _amb_k                   # гаснет от текущей громкости (быстрая смена сцены: 0,08 → 0,36 скачком, E16)
	_amb.stop()
	var key := "amb_" + bg.get_basename()
	var st: AudioStreamWAV = _sfx.get(key) as AudioStreamWAV
	if st == null or _silent:
		return
	if st.loop_mode == AudioStreamWAV.LOOP_DISABLED:
		st.loop_mode = AudioStreamWAV.LOOP_FORWARD
		st.loop_begin = 0
		st.loop_end = int(st.get_length() * st.mix_rate)
	_amb.stream = st
	_amb_k = 1.0 if OS.has_feature("web") else 0.0   # браузер: без вступления (см. _set_db)
	_amb.volume_db = linear_to_db(maxf(0.0001, amb_level() * _amb_k))
	_amb.play()


func amb_level() -> float:
	var v: Dictionary = Settings.vol
	return float(v["master"]) * float(v.get("amb", 0.45)) if v.get("on", true) else 0.0


func toggle_sound() -> bool:
	Settings.set_vol("on", not Settings.vol.get("on", true))
	return Settings.vol["on"]


## Сцена сменилась: тема музыки и отсчёт приглушения заново.
func scene(name: String, theme: String) -> void:
	if name != _scene:
		_scene = name
		_scene_t = 0.0
		# 30.11 (внешняя проверка R9): браузер — та же тема, а дорожка не скачалась (сбой/тайм-аут): страница качает заново
		if Web.on and theme != "" and theme == _cur_theme:
			Web.music_retry()
	_want_theme = theme


func _process(dt: float) -> void:
	_scene_t += dt
	dt = minf(dt, 0.1)
	if _want_theme != _cur_theme:
		if _cur_theme != "" and _xf > 0.0:
			_xf = maxf(0.0, _xf - dt / 0.7)           # старая тема гаснет
		else:
			_cur_theme = _want_theme
			_music.stop()
			var path := MUSIC_DIR + _cur_theme + ".mp3"
			if Web.on:                                   # браузер: музыка — <audio> страницы, файлом рядом с игрой
				_xf = 0.0
				if _cur_theme != "":
					Web.music_play(_cur_theme)
				else:
					Web.music_stop()
			elif _cur_theme != "" and ResourceLoader.exists(path):
				var st := load(path) as AudioStreamMP3
				if st:
					st = st.duplicate() as AudioStreamMP3
					st.loop = true
					_music.stream = st
					_xf = 0.0
					_music.play()
	elif _xf < 1.0:
		_xf = minf(1.0, _xf + dt / 1.5)              # новая тема вступает
	var want := 1.0
	if not _scene in _loud_scenes and _scene_t >= _full:
		want = maxf(_bed, 1.0 - (_scene_t - _full) / _fade * (1.0 - _bed))
	_duck = minf(want, _duck + dt / 2.5) if want > _duck else want
	_amb_k = minf(1.0, _amb_k + dt / 0.9)
	if _amb_old_k > 0.0:
		_amb_old_k = maxf(0.0, _amb_old_k - dt / 0.4)
		if _amb_old_k <= 0.0:
			_amb_old.stop()
	apply_volume()


func music_level() -> float:
	var v: Dictionary = Settings.vol
	return float(v["master"]) * float(v["music"]) * _duck * _xf if v.get("on", true) else 0.0


func apply_volume() -> void:
	if _music:
		var lvl := music_level()
		if Web.on:
			Web.music_volume(lvl)
		_set_db(_music, linear_to_db(maxf(0.0001, lvl)))
		_music.stream_paused = lvl <= 0.0001      # без «and playing»: пауза снимала playing — дёргалось каждый кадр (E16)
		# 30.11 (аудит, Б8): в браузере новая громкость перезапускает фоновую петлю (_set_db) — при перетаскивании
		# ползунка она заикалась каждый кадр; там громкость петли меняем не чаще раза в 0,3 с (последнее значение
		# доходит в течение 0,3 с после отпускания: apply_volume зовётся каждый кадр)
		var now := Time.get_ticks_msec() / 1000.0
		if not Web.on or now - _amb_apply_t >= AMB_APPLY_GAP:
			var a0 := _amb.volume_db
			_set_db(_amb, linear_to_db(maxf(0.0001, amb_level() * _amb_k)))
			_set_db(_amb_old, linear_to_db(maxf(0.0001, amb_level() * _amb_old_k)))
			if _amb.volume_db != a0:
				_amb_apply_t = now
				amb_applies += 1


const AMB_APPLY_GAP := 0.3
var _amb_apply_t := -9.0
var amb_applies: int = 0                      # сколько раз менялась громкость фоновой петли (проверки)


## Громкость плеера — только если она изменилась (28.11): в браузере (режим Sample, Godot 4.7.2) каждая установка
## volume_db играющему звуку запускает буфер заново (замер: фоновая петля 7,9 с — start() каждые ~20 мс во время
## вступления). Поэтому и вступление/угасание фоновой петли в браузере не делаем.
static func _set_db(p: AudioStreamPlayer, db: float) -> void:
	if absf(p.volume_db - db) > 0.01:
		p.volume_db = db
