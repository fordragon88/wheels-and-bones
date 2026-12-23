# -*- coding: utf-8 -*-
"""Проверка браузерной Godot-версии в настоящем браузере (Playwright, Chromium) — по образцу art_tests/web_smoke.py.
ЗВУК ГЛУШИТСЯ ДВУМЯ НЕЗАВИСИМЫМИ СЛОЯМИ (владелец в наушниках): в странице — MUTE_JS (элементы muted и громкость 0,
WebAudio через усиление 0), в системе — сторож godot/tools/audio_guard.ps1 (глушит сессии браузеров Playwright в
Windows). Сторож обязателен: запускать проверки только через этот файл, WNB_NO_AUDIO_GUARD=1 — не ставить.

  python godot/tools/web_smoke.py              — собрать (build_web.py), проверить, всё закрыть
  python godot/tools/web_smoke.py --no-build   — проверить готовую godot/build/web/
  python godot/tools/web_smoke.py --only boot,play   — только эти сценарии
  python godot/tools/web_smoke.py --browser firefox|webkit   — другой движок (по умолчанию chromium); снимки —
      godot/tests/web_shots/<движок>/; сценарии на CDP (perf, prof, screens) — только Chromium (пропускаются)
  WNB_URL=https://…/godot/ python godot/tools/web_smoke.py --no-build --only boot,play,perf  — выложенный сайт

Локальный сервер — на своём порту (WNB_PORT, по умолчанию 8061; не 8000/8188/8797), закрывается в конце.
Сценарий embed — игра в рамке страницы WordPress (godot/web/wordpress_embed_godot.html и прежний wordpress_embed.html):
страница-обёртка — на localhost:WNB_WRAP_PORT (по умолчанию 8065), другой сайт, чем 127.0.0.1 игры. WNB_EXPECT_MAIN=1 —
сборка для основного сайта: ссылка из конструктора обязана вести на game.SHARE_BASE_URL. Счётчик посещений GoatCounter
в тестах обрывается (route abort), проверяется только, что тег на месте и браузер его запросил.
Firefox и WebKit — тоже без окна и без звука: у них нет --mute-audio, поэтому Firefox — с настройкой профиля
media.volume_scale 0, а в обоих страница ещё до своих скриптов приглушает <audio> (muted при каждом play) и WebAudio
(всё, что подключается к выходу AudioContext, идёт через усиление 0) — MUTE_JS.
Браузер — Chromium без окна, с --mute-audio (у владельца в наушниках НИЧЕГО не звучит; голос браузера speechSynthesis
подменён заглушкой — на Windows он шёл бы мимо --mute-audio, через SAPI) и с видеокартой (ANGLE D3D11), чтобы кадры/с
были похожи на настоящие. Игра открывается с ?test=1: раз в 0,25 с кладёт состояние в window.wnbState (autoload/web.gd):
экран, фаза, кадры/с, кадры (скачано/в очереди/ошибки), видимые кнопки с прямоугольниками и подсказку «что нажать».
Тест жмёт кнопки НАСТОЯЩИМИ кликами/касаниями по их прямоугольникам. В сеть наружу ничего не уходит (всё, что не
127.0.0.1, обрывается). Скриншоты — godot/tests/web_shots/ (не в git), их надо открыть и посмотреть.
Код выхода 1 — что-то не так."""
import asyncio
import json
import re
import os
import sys
import time
import urllib.parse

from playwright.async_api import async_playwright

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_web  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GODOT = os.path.dirname(HERE)
BROWSER = sys.argv[sys.argv.index("--browser") + 1] if "--browser" in sys.argv else "chromium"
if BROWSER not in ("chromium", "firefox", "webkit"):
    sys.exit(f"--browser: chromium | firefox | webkit, а не {BROWSER}")
CHROMIUM = BROWSER == "chromium"                           # CDP (замедление процессора, экран телефона) — только здесь
SHOTS = os.path.join(GODOT, "tests", "web_shots", *([] if CHROMIUM else [BROWSER]))
PORT = int(os.environ.get("WNB_PORT", "8061"))
URL = os.environ.get("WNB_URL", f"http://127.0.0.1:{PORT}/")
GPU_ARGS = ["--mute-audio", "--autoplay-policy=user-gesture-required", "--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"]
# счётчик посещений GoatCounter (build_web.add_counter): в тестах запросы к нему обрываются (route abort) — в сеть не
# ходим и статистику владельца не трогаем; страница и игра от его отсутствия работать не перестают
COUNTER_HOSTS = ("gc.zgo.at", "goatcounter.com")
fails, notes, metrics = [], [], {}

# Прогресс pygame-версии (localStorage «wnb:save.json» — тот же формат, что save.json)
LEGACY_SAVE = {"done": ["flat", "caster", "brake", "spokes", "lift", "joystick"],
               "garage": [["flat", 3], ["caster", 2], ["brake", 3], ["spokes", 1], ["lift", 3], ["joystick", 2]],
               "exam_passed": False, "seat_done": ["seat_bomm"], "seat_quiz_ok": False, "tutorial_skipped": True,
               "ending_seen": False, "pygame_only_key": 7}
LEGACY_SETTINGS = {"volume": {"master": 0.5, "music": 0.3, "sfx": 0.7, "amb": 0.4, "on": True}, "lang": "ru",
                   "glow": True, "a11y": {"text": 1, "text_set": True}, "fullscreen": True}

INIT_JS = """
(() => {
  // голос браузера — заглушка: фразы копятся в window.__spoken, ничего не звучит
  const said = window.__spoken = [];
  const fake = { speak(u) { said.push(u.text); }, cancel() {}, pause() {}, resume() {}, getVoices() { return []; },
                 speaking: false, pending: false, onvoiceschanged: null, addEventListener() {} };
  try { Object.defineProperty(window, 'speechSynthesis', { value: fake, configurable: true }); } catch (e) {}
  // WebKit Playwright под Windows: голоса браузера нет совсем — заглушке нужен и конструктор фразы
  if (!window.SpeechSynthesisUtterance) window.SpeechSynthesisUtterance = function (t) { this.text = t; };
})();
"""


# Firefox/WebKit: звук страницы — в ноль до её скриптов. <audio> — muted при каждом play и любой попытке снять;
# WebAudio (Godot: эффекты, фоновые петли) — всё, что подключается к выходу контекста, идёт через усиление 0.
MUTE_JS = """
(() => {
  // 30.11: элемент — muted И громкость 0 (WebKit для Windows звучал при muted). Странице громкость видна такой, какую она
  // поставила (тень), на деле — 0; play/load/конструктор Audio — сразу muted и 0; MediaController (WebKit) — тоже.
  try {
    const mp = HTMLMediaElement.prototype, md = Object.getOwnPropertyDescriptor(mp, 'muted'),
          vd = Object.getOwnPropertyDescriptor(mp, 'volume'), play = mp.play, load = mp.load, shadow = new WeakMap();
    const hush = (el) => { try { md.set.call(el, true); } catch (e) {} try { vd.set.call(el, 0); } catch (e) {} };
    mp.play = function () { hush(this); return play.apply(this, arguments); };
    mp.load = function () { hush(this); return load.apply(this, arguments); };
    Object.defineProperty(mp, 'muted', { configurable: true, get() { return md.get.call(this); },
                                         set(v) { md.set.call(this, true); } });
    Object.defineProperty(mp, 'volume', { configurable: true,
      get() { return shadow.has(this) ? shadow.get(this) : vd.get.call(this); },
      set(v) { shadow.set(this, Math.max(0, Math.min(1, +v || 0))); vd.set.call(this, 0); } });
    const A = window.Audio;
    if (A) { const W = function (...a) { const el = new A(...a); hush(el); return el; }; W.prototype = A.prototype; window.Audio = W; }
    document.addEventListener('play', (e) => { if (e.target instanceof HTMLMediaElement) hush(e.target); }, true);
    if (window.MediaController) { const cp = MediaController.prototype, cm = Object.getOwnPropertyDescriptor(cp, 'muted');
      if (cm && cm.set) Object.defineProperty(cp, 'muted', { configurable: true, get() { return cm.get.call(this); },
                                                             set(v) { cm.set.call(this, true); } }); }
  } catch (e) {}
  try {
    const conn = AudioNode.prototype.connect, gains = new WeakMap();
    AudioNode.prototype.connect = function (dst, ...rest) {
      if (typeof AudioDestinationNode !== 'undefined' && dst instanceof AudioDestinationNode) {
        let g = gains.get(dst);
        if (!g) { g = dst.context.createGain(); g.gain.value = 0; conn.call(g, dst); gains.set(dst, g); }
        window.__mutedNodes = (window.__mutedNodes || 0) + 1;
        return conn.call(this, g, ...rest);
      }
      return conn.call(this, dst, ...rest);
    };
  } catch (e) {}
  window.__muted = true;
})();
"""
# Буфер обмена: что игра положила (writeText) и чем ответил браузер — Firefox/WebKit не дают тесту readText
CLIP_JS = """
(() => {
  const c = navigator.clipboard;
  if (!c || !c.writeText) return;
  const w = c.writeText.bind(c);
  c.writeText = function (t) {
    window.__clip = t; window.__clipErr = null;
    return w(t).then(r => { window.__clipOk = true; return r; }, e => { window.__clipErr = String(e); throw e; });
  };
})();
"""
# Firefox/WebKit: «экран телефона» (screen.width/height, screen.orientation.type) — без CDP, подменой (orient)
SCREEN_JS = """
(() => {
  const S = (k, p) => { const d = Object.getOwnPropertyDescriptor(p, k); if (!d || !d.get) return;
    Object.defineProperty(p, k, { configurable: true, get() { const v = window.__wnbS; return v && k in v ? v[k] : d.get.call(this); } }); };
  ['width', 'height', 'availWidth', 'availHeight'].forEach(k => S(k, Screen.prototype));
  if (window.ScreenOrientation) ['type', 'angle'].forEach(k => S(k, ScreenOrientation.prototype));
})();
"""


def check(ok, what):
    (notes if ok else fails).append(("ok   " if ok else "FAIL ") + what)
    print(("  ok   " if ok else "  FAIL ") + what, flush=True)
    return ok


def info(what):
    print("  ..   " + what, flush=True)


class Page:
    def __init__(self, ctx, pg, name, touch=False):
        self.ctx, self.pg, self.name, self.touch = ctx, pg, name, touch
        self.errors, self.console = [], []
        self.allow = []                                   # подстроки ожидаемых ошибок (404 в сценарии обрыва)
        # Windows: локальному http.server не хватает буфера сокетов, когда параллельно идут несколько прогонов —
        # кадр не пришёл, игра повторяет его сама (Frames: retry); к игре не относится
        self.allow.append("ERR_NO_BUFFER_SPACE")
        if BROWSER == "webkit":
            # проверка WebGL в WebKit строже: Godot (Compatibility) копирует кадр glBlitFramebuffer-ом, WebKit ругается
            # один раз, картинка при этом верная (снимки) — сообщение движка, не игры
            self.allow.append("glBlitFramebuffer: Read and write color attachments cannot be the same image")
        pg.on("console", self._console)
        # стек и адрес страницы — чтобы ошибку можно было найти (30.11: Firefox, «Error in input stream»)
        pg.on("pageerror", lambda e: self.errors.append((f"pageerror: {e}" + (f" | at {getattr(e, 'stack', '') or ''}"
                                                          .replace(chr(10), ' / ')[:400] if getattr(e, 'stack', '') else '')
                                                          + f" | {pg.url[-60:]}")[:700]))

    def _console(self, m):
        t = m.text
        self.console.append(f"{m.type}: {t}"[:300])
        try:
            where = (m.location or {}).get("url", "")
        except Exception:
            where = ""
        if any(h in t or h in where for h in COUNTER_HOSTS):
            return                                    # счётчик посещений заглушён тестом (route abort) — его ошибка загрузки
        if m.type == "error" and not any(a in t for a in self.allow):
            self.errors.append(t[:300])

    async def state(self):
        s = await asyncio.wait_for(self.pg.evaluate("window.wnbState || ''"), 15)
        return json.loads(s) if s else {}

    async def wait(self, pred, what, timeout=30, quiet=False):
        st = {}
        t0 = time.time()
        while time.time() - t0 < timeout:
            st = await self.state()
            if st and pred(st):
                return st
            await self.pg.wait_for_timeout(150)
        if not quiet:
            st.pop("buttons", None)
            check(False, f"{self.name}: {what} (состояние: {json.dumps(st, ensure_ascii=False)[:600]})")
        return {}

    async def fresh(self, after):
        """Состояние, снятое позже момента after (мс игры)."""
        return await self.wait(lambda s: s.get("t", 0) > after, "состояние обновилось", 10)

    async def canvas(self):
        return await self.pg.evaluate("(()=>{const c=document.getElementById('canvas');const r=c.getBoundingClientRect();"
                                      "return [r.left,r.top,r.width,r.height,c.width,c.height,devicePixelRatio,"
                                      "innerWidth,innerHeight]})()")

    async def at(self, x, y):
        """Логические 1280×720 → точка страницы (холст растянут на окно, игра — 16:9 с полями, canvas_items/keep)."""
        c = await self.canvas()
        W, H = c[4], c[5]
        s = min(W / 1280, H / 720)
        ox, oy = (W - 1280 * s) / 2, (H - 720 * s) / 2
        k = c[2] / W
        return c[0] + (ox + x * s) * k, c[1] + (oy + y * s) * k

    async def tap_xy(self, x, y):
        px, py = await self.at(x, y)
        if self.touch:
            await self.pg.touchscreen.tap(px, py)
        else:
            await self.pg.mouse.click(px, py)

    async def press(self, name, st=None, wait=250):
        """Нажать кнопку по имени (верхнюю из видимых) настоящим кликом/касанием по центру её прямоугольника."""
        st = st or await self.state()
        hits = [b for b in st.get("buttons", []) if b[0] == name]
        t0 = time.time()
        while not hits and time.time() - t0 < 6:          # кнопка может появиться не сразу («начать» — через 1,6 с)
            await self.pg.wait_for_timeout(150)
            st = await self.state()
            hits = [b for b in st.get("buttons", []) if b[0] == name]
        if not hits:
            check(False, f"{self.name}: нет кнопки {name} на экране {st.get('screen')} "
                         f"(есть: {[b[0] for b in st.get('buttons', [])][:40]})")
            return False
        b = hits[-1]
        await self.tap_xy(b[1] + b[3] / 2, b[2] + b[4] / 2)
        await self.pg.wait_for_timeout(wait)
        return True

    async def key(self, k, wait=300):
        await self.pg.keyboard.press(k)
        await self.pg.wait_for_timeout(wait)

    async def shot(self, tag):
        try:
            await self.pg.screenshot(path=os.path.join(SHOTS, f"{self.name}_{tag}.png"), timeout=20000)
        except Exception as e:
            info(f"{self.name}: снимок {tag} не снят ({type(e).__name__})")

    async def boot(self, query="", what="титул"):
        t0 = time.time()
        await self.pg.goto(URL + "?test=1" + query)
        st = await self.wait(lambda s: s.get("screen") in ("title", "hub", "intro", "job"), what, 90)
        secs = time.time() - t0
        times = await self.pg.evaluate("JSON.stringify(window.wnbTimes || {})")
        return st, secs, json.loads(times)

    def check_console(self):
        check(not self.errors, f"{self.name}: ошибок в консоли браузера нет"
              + (f" — {self.errors[:3]}" if self.errors else ""))


async def new_page(b, name, touch=False, mobile=False, w=1280, h=720, dpr=1.0, legacy=None, motion="no-preference",
                   block_frames=False, legacy_raw=None, hook=None, hosts=(), perm_origins=(), cls=None):
    """hook(route, path) — свой ответ на запрос к игре (True — обработан): обрыв, 500, «висящий» ответ, мусор.
    hosts — ещё адреса (host:port), куда можно ходить (страница-обёртка сценария embed); perm_origins — им же права
    на буфер обмена. Запросы к счётчику посещений обрываются и записываются в p.counter: [(адрес, адрес рамки)]."""
    opts = dict(viewport={"width": w, "height": h}, device_scale_factor=dpr, reduced_motion=motion)
    if mobile:
        opts.update(has_touch=True)
        if BROWSER != "firefox":                           # Firefox: isMobile не поддерживается (касания — есть)
            opts.update(is_mobile=True)
    ctx = await b.new_context(**opts)
    u = urllib.parse.urlsplit(URL)
    perms = {"chromium": ["clipboard-read", "clipboard-write"], "webkit": ["clipboard-read"], "firefox": []}[BROWSER]
    if perms:
        for o in (f"{u.scheme}://{u.netloc}",) + tuple(perm_origins):
            await ctx.grant_permissions(perms, origin=o)
    if not CHROMIUM:
        await ctx.add_init_script(MUTE_JS)
        await ctx.add_init_script(SCREEN_JS)
        if mobile:
            # Firefox/WebKit без окна: полный экран растягивает страницу на «экран» компьютера (альбомный 1366×768) —
            # телефон в книжной «поворачивался» сам. На настоящем телефоне размер окна в полном экране — свой.
            await ctx.add_init_script("for (const k of ['requestFullscreen', 'webkitRequestFullscreen']) if "
                                      "(Element.prototype[k]) Element.prototype[k] = function () { return Promise.resolve(); };")
    await ctx.add_init_script(INIT_JS)
    await ctx.add_init_script(CLIP_JS)
    if legacy or legacy_raw:                           # legacy — словари, legacy_raw — текст файла как есть
        raw = {k: json.dumps(v) for k, v in (legacy or {}).items()}
        raw.update(legacy_raw or {})
        js = "".join(f"localStorage.setItem({json.dumps('wnb:' + k)}, {json.dumps(v)});" for k, v in raw.items())
        await ctx.add_init_script("if (!sessionStorage.getItem('wnb-test-seeded')) {" + js +
                                  "sessionStorage.setItem('wnb-test-seeded', '1');}")
    host = urllib.parse.urlsplit(URL).netloc
    counter = []

    async def route(r):
        u = urllib.parse.urlsplit(r.request.url)
        if u.netloc != host and u.netloc not in hosts:
            if any(u.netloc == h or u.netloc.endswith("." + h) for h in COUNTER_HOSTS):
                try:
                    fu = r.request.frame.url
                except Exception:
                    fu = ""
                counter.append((r.request.url, fu))
            await r.abort()                            # наружу — ничего (таблица замечаний, счётчики)
        elif hook and await hook(r, u.path):
            pass
        elif block_frames and "/frames/" in u.path:
            await r.fulfill(status=404, body="not found")
        else:
            await r.continue_()
    await ctx.route("**/*", route)
    pg = await ctx.new_page()
    p = (cls or Page)(ctx, pg, name, touch)
    p.counter = counter
    if block_frames:
        p.allow += ["404", "Frames: кадры", "at: push_warning"]   # ожидаемо: файл не найден, кадры — запасным видом
    return p


# ---------------- прохождение ----------------

async def clip_text(p):
    """Что лежит в буфере обмена после «Скопировать». Chromium — readText; Firefox/WebKit тесту читать буфер не дают —
    то, что игра отдала в navigator.clipboard.writeText (CLIP_JS), и ответ браузера (ошибка — в __clipErr)."""
    if CHROMIUM:
        return await p.pg.evaluate("navigator.clipboard.readText().catch(e => 'ERR ' + e)")
    await p.pg.wait_for_timeout(300)
    r = await p.pg.evaluate("[window.__clip || '', window.__clipErr || null, !!window.__clipOk]")
    info(f"{p.name}: буфер обмена ({BROWSER}): writeText «{r[0][:24]}…», принят браузером={r[2]}, ошибка={r[1]}")
    check(r[2] and not r[1], f"{p.name}: браузер принял запись в буфер обмена (writeText) — {r[1] or 'ok'}")
    return r[0]


async def follow_hints(p, until, timeout=240, on_state=None, max_steps=400):
    """Жать подсказку игры (state.hint), пока until(state) не станет истиной."""
    t0 = time.time()
    last = None
    st = await p.state()
    for _ in range(max_steps):
        if until(st):
            return st
        if time.time() - t0 > timeout:
            break
        if on_state:
            r = await on_state(st)
            if r == "skip":
                st = await p.fresh(st.get("t", 0))
                continue
        hint = st.get("hint", [])
        if hint:
            names = [b[0] for b in st.get("buttons", [])]
            target = next((h for h in hint if h in names), None)
            if target is None:
                await p.pg.wait_for_timeout(300)
            else:
                await p.press(target, st, 120)
                last = target
        else:
            await p.pg.wait_for_timeout(300)
        st = await p.fresh(st.get("t", 0))
        if not st:
            break
    st.pop("buttons", None)
    check(False, f"{p.name}: не дошли до цели (последнее нажатие {last}; {json.dumps(st, ensure_ascii=False)[:500]})")
    return st


async def sticky_hold(p, where):
    """Итог хода (Nav.flash sticky) после касания держится, пока игрок что-нибудь не нажмёт: виден через 1,5 и 3 с,
    касание по пустому месту гасит его за ≤ 0,6 с. Ошибка 22.11: при emulate_mouse_from_touch эмулированная мышь
    приходит раньше касания, и касание гасило только что показанный итог (≤ 0,3 с)."""
    t0 = time.time()
    for at in (1.5, 3.0):
        await p.pg.wait_for_timeout(max(0, int((at - (time.time() - t0)) * 1000)))
        s = await p.state()
        check(bool(s.get("toast")), f"{p.name}: {where} — итог хода виден и через {at} с («{s.get('toast', '')[:40]}»)")
        if s.get("toast", "").startswith("Шаг выполнен"):   # итог шага: телефон — на экране (28.11), компьютер — в шапке
            on_scr = bool(s.get("phone"))
            check(bool(s.get("step_note")) == on_scr and bool(s.get("toast_box")) != on_scr,
                  f"{p.name}: {where} — итог шага {'на экране' if on_scr else 'в шапке'} "
                  f"({(s.get('step_note') or {}).get('where')}, плашка {s.get('toast_box')})")
    s = await p.state()
    had = s.get("toast", "")
    btn = s.get("buttons", [])
    xy = next(((x, y) for x, y in ((640, 30), (400, 30), (900, 30), (640, 700))
               if not any(b[1] - 20 <= x <= b[1] + b[3] + 20 and b[2] - 20 <= y <= b[2] + b[4] + 20 for b in btn)), (640, 30))
    await p.tap_xy(*xy)
    t1 = time.time()
    s = await p.wait(lambda s: not s.get("toast"), "", 3, quiet=True)
    dt = time.time() - t1
    check(bool(had) and bool(s) and dt <= 1.0,   # гаснет за 0,3 с; замер ступенями ~0,17 с, под нагрузкой бывало 0,67
          f"{p.name}: {where} — касание по пустому месту {xy} погасило итог «{had[:30]}» за {dt:.2f} с (≤ 1,0)")


PORTRAIT_SEEN = {}   # задание -> какими петлями рисовался портрет героя ("" — картинкой); debug state «portrait»


async def play_job(p, jid, expect_loop, shots=True, sticky=False):
    """Задание jid до итога по подсказкам: осмотр, диагноз, шаги инструментами, мини-игры, проезд, итог.
    sticky — после первого «Шаг выполнен» проверить, что итог хода держится (sticky_hold)."""
    st = await p.wait(lambda s: s.get("screen") == "job" and s.get("job") == jid, f"открыто задание {jid}", 30)
    if not st:
        return {}
    if shots:
        await p.pg.wait_for_timeout(2500)
        await p.shot(f"{jid}_1_diagnose")
    seen_magic = {"ready": False, "playing": False}
    PORTRAIT_SEEN[jid] = set()
    held = {"step": False}

    async def watch(s):
        if sticky and not held["step"] and s.get("phase") == "repair" and s.get("toast", "").startswith("Шаг выполнен"):
            held["step"] = True
            await sticky_hold(p, f"{jid}: шаг ремонта касанием")
            return "skip"
        m = s.get("magic") or {}
        PORTRAIT_SEEN[jid].add(s.get("portrait", ""))
        seen_magic["ready"] |= bool(m.get("ready"))
        seen_magic["playing"] |= bool(m.get("playing"))
        if s.get("mini") and shots and not seen_magic.get("mini_shot"):
            seen_magic["mini_shot"] = True
            await p.shot(f"{jid}_2_mini")
        return None

    st = await follow_hints(p, lambda s: s.get("phase") == "test", 240, watch)
    if sticky:
        check(held["step"], f"{p.name}: {jid}: после шага ремонта касанием виден итог «Шаг выполнен…» "
                            f"(не виден — гаснет сразу)")
    if st.get("phase") != "test":
        return st
    check(st.get("mistakes", 0) == 0, f"{p.name}: {jid} пройдено без ошибок по подсказкам ({st.get('mistakes')})")
    loop_key = f"loop:{expect_loop}" if expect_loop else ""
    if expect_loop:
        st = await p.wait(lambda s: (s["frames"]["sets"].get(loop_key, [0, 1])[0] == s["frames"]["sets"].get(loop_key, [0, 1])[1]),
                          f"петля {expect_loop} скачалась", 60)
        check(bool(st), f"{p.name}: петля проезда {expect_loop} скачалась ({st.get('frames', {}).get('sets', {}).get(loop_key)})")
    await p.press("TestDrive")
    st = await p.wait(lambda s: (s.get("ride") or {}).get("riding"), "проезд начался", 10)
    await p.pg.wait_for_timeout(1500)
    st = await p.state()
    ride = st.get("ride") or {}
    if shots:
        await p.shot(f"{jid}_3_ride")
    if expect_loop:
        check(ride.get("loop") == expect_loop and ride.get("drawn", 0) > 0,
              f"{p.name}: проезд петлёй {expect_loop}, кадров нарисовано {ride.get('drawn')}")
    else:
        check(ride.get("loop") == "", f"{p.name}: проезд без петли (запасной вид: скользящий портрет) — {ride}")
    st = await p.wait(lambda s: s.get("ride_done"), "проезд закончился", 20)
    await p.pg.wait_for_timeout(500)
    st = await p.state()
    # 21.11: после проезда слой проезда пуст — у коляски только портрет клиента (не последний кадр петли поверх него)
    check(st.get("ride_shown") is False and not (st.get("ride") or {}).get("stay"),
          f"{p.name}: {jid} после проезда слой проезда пуст (ride_shown {st.get('ride_shown')}, {st.get('ride')})")
    await p.press("TestDrive")
    st = await p.wait(lambda s: s.get("screen") == "result", "итог задания", 15)
    if st:
        await p.pg.wait_for_timeout(2500)
        if shots:
            await p.shot(f"{jid}_4_result")
        m = (await p.state()).get("magic") or {}
        info(f"{p.name}: волшебство на портрете: в задании готово={seen_magic['ready']} играло={seen_magic['playing']}, "
             f"на итоге {m}")
        await p.press("ToHub")
        st = await p.wait(lambda s: s.get("screen") == "hub", "в мастерскую", 15)
        check(jid in st.get("done", []), f"{p.name}: {jid} отмечено в прогрессе")
    return st


skipped = []


def skip_cdp(name):
    """Сценарий на CDP (замедление процессора, Page.setWebLifecycleState) в Firefox/WebKit не прогнать."""
    skipped.append(name)
    print(f"  --   {name}: пропущено: только Chromium (нужен CDP)", flush=True)


def skip_part(name, why):
    """Часть сценария, которую Playwright в этом движке не умеет (28.11) — честный пропуск, не FAIL."""
    skipped.append(name)
    print(f"  --   {name}: пропущено: {why}", flush=True)


async def measure_fps(p, secs=5.0):
    vals = []
    t0 = time.time()
    while time.time() - t0 < secs:
        st = await p.state()
        if st.get("fps"):
            vals.append(st["fps"])
        await p.pg.wait_for_timeout(1000)
    st = await p.state()
    return (sum(vals[1:]) / max(1, len(vals) - 1)) if len(vals) > 1 else (vals[0] if vals else 0), st.get("worst_ms", 0)


# ---------------- сценарии ----------------

async def sc_boot(b):
    """Первая загрузка до титула, кадры петель титула, музыка ждёт первого нажатия, поля 16:9, ресайз окна."""
    p = await new_page(b, "boot")
    st, secs, times = await p.boot()
    check(st.get("screen") == "title", f"{p.name}: титул ({st.get('screen')})")
    check(st.get("touch") is False, f"{p.name}: мышь — не режим касаний ({st.get('touch')})")
    check(st.get("phone") is False, f"{p.name}: компьютер — не телефонный режим ({st.get('phone')})")
    t_title = (times.get("title", 0) - times.get("start", 0)) / 1000
    metrics["boot_title_s"] = round(t_title, 2)
    info(f"{p.name}: титул через {t_title:.2f} с от начала страницы (движок запущен через "
         f"{(times.get('started', 0) - times.get('start', 0)) / 1000:.2f} с)")
    st = await p.wait(lambda s: s["frames"]["sets"].get("loop:martin_wave", [0, 1])[0] == 36 and
                      s["frames"]["sets"].get("loop:barty_wave", [0, 1])[0] == 36, "петли титула скачались", 30)
    check(bool(st), f"{p.name}: машущие Мартин и Барти скачались ({st.get('frames', {}).get('decoded')} кадров, "
                    f"декодирование {st.get('frames', {}).get('decode_ms')} мс/кадр)")
    await p.pg.wait_for_timeout(1500)
    await p.shot("1_title")
    net = st.get("net", {})
    fr = st.get("frames", {})
    metrics["decode"] = [BROWSER, net.get("mode"), net.get("worker_ms"), fr.get("decode_ms")]
    no_oc = await p.pg.evaluate("!window.OffscreenCanvas")
    if no_oc:                       # WebKit (Safari до 16.4): нет OffscreenCanvas — запасной путь, распаковывает игра
        check(net.get("mode") == "godot" and fr.get("decoded", 0) >= 72,
              f"{p.name}: нет OffscreenCanvas — запасной путь, кадры распаковывает игра ({net.get('mode')}, "
              f"{fr.get('decoded')} кадров, {fr.get('decode_ms')} мс/кадр в игровом кадре)")
    else:
        check(net.get("mode") == "worker" and net.get("worker_decoded", 0) >= 72,
              f"{p.name}: кадры распаковывает фоновый поток страницы ({net.get('mode')}, {net.get('worker_decoded')} кадров, "
              f"{net.get('worker_ms')} мс/кадр в потоке; в игровом кадре — {fr.get('decode_ms')} мс)")
    # пиксели фоновой распаковки = распаковка WebP как есть (PIL): цвет под прозрачными пикселями не потерян
    import base64
    import io
    from PIL import Image
    for rel in ("turntable/chair_aeroz_00.webp", "anim/barty_wave/00.webp") if not no_oc else ():
        r = await p.pg.evaluate("(u) => wnbNet.probe(u)", "frames/" + rel)
        got = base64.b64decode(r["b64"])
        ref = Image.open(os.path.join(GODOT, "content", "frames", *rel.split("/"))).convert("RGBA")
        same_size = (r["w"], r["h"]) == ref.size
        diff = max(abs(a - b) for a, b in zip(got[::7], ref.tobytes()[::7])) if same_size else 999
        check(same_size and diff <= 2, f"{p.name}: фоновая распаковка {rel} = PIL (размер {r['w']}×{r['h']}, "
                                       f"наибольшая разница {diff})")
    mus = await p.pg.evaluate("wnbMusic.state()")
    act = await p.pg.evaluate("navigator.userActivation.hasBeenActive")
    # Playwright помечает страницу «уже нажатой» (userActivation.hasBeenActive = true) — запрет автозапуска звука
    # здесь не проверить; без жеста страница только пробует play() и ждёт pointerdown/keydown (wnbMusic.tryPlay)
    info(f"{p.name}: музыка на титуле: {mus} (страница активирована Playwright: {act})")
    c = await p.canvas()
    check(abs(c[2] - c[7]) < 2 and abs(c[3] - c[8]) < 2, f"{p.name}: холст на всё окно ({c[2]}×{c[3]} при {c[7]}×{c[8]})")
    await counter_check(p)
    # ресайз окна: холст за окном, картинка 16:9 с полями
    await p.pg.set_viewport_size({"width": 900, "height": 800})
    await p.pg.wait_for_timeout(1200)
    c = await p.canvas()
    check(abs(c[2] - 900) < 2 and abs(c[3] - 800) < 2, f"{p.name}: после ресайза холст {c[2]:.0f}×{c[3]:.0f} = окно 900×800")
    await p.shot("2_resize_900x800")
    x, y = await p.at(640, 360)
    check(abs(x - 450) < 2 and abs(y - 400) < 2, f"{p.name}: центр игры в центре окна ({x:.0f},{y:.0f})")
    await p.pg.set_viewport_size({"width": 1280, "height": 720})
    await p.pg.wait_for_timeout(800)
    p.check_console()
    await p.ctx.close()


BUILD_INFO_JS = "fetch('build_info.json', {cache: 'no-store'}).then(r => r.ok ? r.json() : null).catch(() => null)"
TAG_JS = """(() => { const s = document.getElementById('wnb-goatcounter');
    return s ? [s.getAttribute('data-goatcounter'), s.getAttribute('src'), (s.textContent || '').length,
                window.wnbCount ? wnbCount.skip() : null, window.wnbCount ? wnbCount.url() : null,
                location.pathname, location.search, location.hostname] : null; })()"""
LOCAL_HOST = re.compile(r"(localhost$|^127\.|^10\.|^172\.(1[6-9]|2[0-9]|3[0-1])\.|^192\.168\.|^0\.0\.0\.0$)")


def counter_url_ok(url, ep, path, search):
    """Адрес отправки счётчику: только путь страницы (без строки запроса), параметра q нет, источник — без пути,
    значения из строки запроса страницы (код прогресса, имя учителя) в адрес не попали. Возврат: (ок, разбор)."""
    u = urllib.parse.urlsplit(url or "")
    q = urllib.parse.parse_qs(u.query, keep_blank_values=True)
    vals = [v for vs in urllib.parse.parse_qs((search or "").lstrip("?")).values() for v in vs if len(v) > 3]
    leak = [v for v in vals if v in urllib.parse.unquote(url or "")]
    ok = ((url or "").startswith(ep + "?") and q.get("p") == [path] and "q" not in q and not leak
          and all(urllib.parse.urlsplit(r).path in ("", "/") and not urllib.parse.urlsplit(r).query for r in q.get("r", [])))
    return ok, {"p": q.get("p"), "r": q.get("r"), "q": q.get("q"), "leak": leak}


async def counter_check(p, frame_prefix=None):
    """Счётчик посещений (с 12.12 — своя отправка без стороннего скрипта, корневой build_web.goatcounter_tag): в
    index.html ровно этот тег; чужой count.js не запрашивается; адрес отправки (wnbCount.url()) — только путь страницы
    без строки запроса (в ней бывают код прогресса и имя учителя), без параметра q, источник — без пути. На местном
    адресе отправки нет (как было у count.js); на выложенном сайте запрос уходит (тест его обрывает и записывает), и
    в нём нет строки запроса. Сборка --no-counter (build_info.json: counter "") — тега и запросов нет."""
    bi = await p.pg.evaluate(BUILD_INFO_JS) or {}
    code = bi.get("counter")
    tag = await p.pg.evaluate(TAG_JS)
    html = await p.pg.evaluate("fetch(location.pathname, {cache: 'no-store'}).then(r => r.text()).catch(() => '')")
    if code is None:
        info(f"{p.name}: build_info.json без поля counter (старая сборка?) — тег {tag}")
        return
    if not code:
        check(tag is None and not p.counter, f"{p.name}: сборка без счётчика — тега нет, запросов к нему нет ({p.counter[:1]})")
        return
    want = build_web.counter_tag()
    check(bool(want) and want in html, f"{p.name}: в index.html тег счётчика — тот же, что у pygame-версии "
                                       f"(build_web.goatcounter_tag)")
    ep = f"https://{code}.goatcounter.com/count"
    if not check(bool(tag) and tag[0] == ep and tag[1] is None and (tag[2] or 0) > 200,
                 f"{p.name}: счётчик {code} — своя отправка, стороннего скрипта в теге нет "
                 f"(src={tag[1] if tag else None}, тело {tag[2] if tag else 0} знаков)"):
        return
    ext = [c[0] for c in p.counter if "gc.zgo.at" in c[0]]
    check(not ext, f"{p.name}: чужой count.js страница не запрашивает ({ext[:1]})")
    ok, d = counter_url_ok(tag[4], ep, tag[5], tag[6])
    check(ok, f"{p.name}: счётчику уходит только путь страницы {d['p']} — без строки запроса «{(tag[6] or '')[:50]}», "
              f"без q ({d['q']}), источник без пути {d['r']}, утечек {d['leak']}")

    def mine():
        return [c for c in p.counter if c[0].startswith(ep) and (frame_prefix is None or c[1].startswith(frame_prefix))]
    if LOCAL_HOST.search(tag[7] or "") and tag[3] == "localhost":
        await p.pg.wait_for_timeout(600)
        check(not mine(), f"{p.name}: на местном адресе счётчик не отправляется (как было; запросов {len(mine())})")
    elif tag[3] == "test":                        # тестовый сайт (репетиция выпуска, пробные сборки) — X5, 12.12
        await p.pg.wait_for_timeout(600)
        check((tag[5] or "").startswith("/wheels-and-bones-test/") and not mine(),
              f"{p.name}: на тестовом сайте ({tag[5]}) счётчик не отправляется — в статистику владельца репетиция "
              f"не попадает (запросов {len(mine())})")
    else:
        for _ in range(30):
            if mine():
                break
            await p.pg.wait_for_timeout(100)
        hits = mine()
        hok = counter_url_ok(hits[0][0], ep, tag[5], tag[6])[0] if hits else False
        check(tag[3] == "" and hok,
              f"{p.name}: запрос счётчику ушёл без строки запроса ({hits[0][0][:110] if hits else 'нет запроса'}"
              f"{', из рамки ' + hits[0][1][:60] if hits and frame_prefix else ''}) — тест оборвал запрос, в сеть не ушло")
    st = await p.state()
    check(bool(st.get("screen")) and st.get("errors", 0) == 0,
          f"{p.name}: без ответа счётчика игра работает (экран {st.get('screen')})")


async def sc_counter(b):
    """Аудит 12.12: счётчик посещений не получает строку запроса страницы. Страница открыта по ссылке-заданию с именем
    учителя и по ссылке с кодом прогресса; отправка с местного адреса разрешена только этой проверке
    (window.wnbCountLocal) — запрос настоящий, тест его обрывает и разбирает: в нём путь страницы, а кода, имени,
    названия задания и параметра q нет."""
    for name, query, secret in (("counter_assign", "&jobs=flat,caster&from=" + urllib.parse.quote("Анна Петрова")
                                 + "&title=" + urllib.parse.quote("Неделя 1"), ["Анна", "Петрова", "Неделя", "caster"]),
                                ("counter_load", "&load=P.TESTCODE12345.abcdef", ["TESTCODE12345", "abcdef"])):
        p = await new_page(b, name, legacy=SKIP_SEED)
        await p.ctx.add_init_script("window.wnbCountLocal = true;")
        p.allow += ["Код не распознан", "не распознан", "at: push_warning"]      # ожидаемо: код в ссылке — выдуманный
        await p.boot(query)
        await counter_check(p)
        tag = await p.pg.evaluate(TAG_JS) or [None] * 8
        would = urllib.parse.unquote(tag[4] or "")            # что ушло бы: wnbCount.url()
        skipped = tag[3] == "test"                            # тестовый сайт: счётчик не отправляется вовсе
        raw = " ".join(urllib.parse.unquote(c[0]) for c in p.counter) + " " + would
        found = [s for s in secret if s in raw]
        check((bool(p.counter) or skipped) and bool(would) and not found,
              f"{p.name}: в запросах счётчику ({len(p.counter)}{', тестовый сайт — не отправляется' if skipped else ''}) "
              f"и в адресе отправки нет данных из ссылки {secret} — найдено {found}")
        await p.ctx.close()


NOSTORE_JS = """Object.defineProperty(window, 'localStorage', { configurable: true,
    get() { throw new DOMException('The operation is insecure.', 'SecurityError'); } });
Object.defineProperty(window, 'indexedDB', { configurable: true,
    get() { throw new DOMException('denied', 'SecurityError'); } });"""
VOLATILE_WORDS = ("won't be saved", "не сохранится")


async def _toasts(p, secs=3.0):
    """Плашки сообщений, показанные за secs секунд (по wnbState.toast)."""
    seen = []
    for _ in range(int(secs / 0.25)):
        t = (await p.state()).get("toast", "")
        if t and t not in seen:
            seen.append(t)
        await p.pg.wait_for_timeout(250)
    return seen


async def sc_nostore(b):
    """Аудит 12.12 (W4): браузер не даёт странице хранить данные — localStorage и IndexedDB бросают SecurityError (так
    выглядит рамка на чужом сайте при запрете сторонних cookie). Раньше игра молчала, а титул обещал «прогресс
    сохраняется автоматически». Теперь: признак wnbState.volatile, при первом входе в мастерскую — плашка-предупреждение
    (один раз за запуск), задание проходится, после перезагрузки прогресса нет — но игрок предупреждён. Обычный запуск
    (хранилище есть): признака и плашки нет."""
    p = await new_page(b, "nostore")
    await p.ctx.add_init_script(NOSTORE_JS)
    p.allow += ["SecurityError", "insecure", "IndexedDB", "не записан", "at: push_warning", "denied"]
    st, secs, _ = await p.boot()
    await title_ready(p)
    st = await p.state()
    check(st.get("screen") == "title" and st.get("volatile") is True,
          f"{p.name}: без хранилища игра стартует ({st.get('screen')}, {secs:.0f} с), признак «не сохранится»: {st.get('volatile')}")
    await p.shot("1_title")
    await p.press("Start", wait=1200)
    await p.wait(lambda s: s.get("screen") == "intro", "вступление", 15)
    await p.press("SkipTutorial", wait=600)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская после «пропустить»", 15)
    seen = await _toasts(p, 16.0)                          # сначала «Обучение пропущено…» (~6 с), наша — после неё
    warn = [t for t in seen if any(w in t for w in VOLATILE_WORDS)]
    check(len(warn) == 1 and seen.index(warn[0]) == len(seen) - 1,
          f"{p.name}: в мастерской — предупреждение, что прогресс не сохранится, после прочих плашек "
          f"({len(seen)} всего): {[t[:60] for t in (warn or seen)]}")
    await p.shot("2_hub_warning")
    st = await job_to_hub(p, "flat")
    again = [t for t in await _toasts(p, 2.0) if any(w in t for w in VOLATILE_WORDS)]
    check("flat" in st.get("done", []) and not again,
          f"{p.name}: задание проходится ({st.get('done')}), второй раз предупреждение не показывается ({again})")
    await p.pg.reload()
    await p.wait(lambda s: s.get("screen") in ("title", "hub"), "перезагрузка", 60)
    await title_ready(p)
    st = await p.state()
    check(st.get("done", []) == [] and st.get("volatile") is True,
          f"{p.name}: после перезагрузки прогресса нет (done={st.get('done')}) — об этом игрока и предупреждали; "
          f"признак на месте: {st.get('volatile')}")
    await p.shot("3_after_reload")
    p.check_console()
    await p.ctx.close()
    q = await new_page(b, "nostore_ctl", legacy=SKIP_SEED)
    await q.boot()
    await title_ready(q)
    st = await q.state()
    await q.press("Start", wait=1200)
    await q.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    warn = [t for t in await _toasts(q) if any(w in t for w in VOLATILE_WORDS)]
    check(st.get("volatile") is False and not warn,
          f"{q.name}: обычный запуск — признака нет ({st.get('volatile')}), предупреждения нет ({warn})")
    await q.shot("1_title")
    q.check_console()
    await q.ctx.close()


ASSIGN_WORDS = ("in one sitting", "за один раз")
CODE_WORDS = ("copy your code", "скопируй код")
QUOTA_JS = """(() => { const orig = Storage.prototype.setItem;
    Storage.prototype.setItem = function (k, v) {
        if (String(k).indexOf('wnb-godot:save') === 0) throw new DOMException('quota', 'QuotaExceededError');
        return orig.apply(this, arguments); };
    return true; })()"""


async def sc_nostore2(b):
    """Внешние проверки 12.12 (X8, J3, X2) — в настоящем браузере.
    1) Ссылка учителя при закрытом хранилище: ученик жмёт на карточку сразу, пока горит «Задание от …», — при входе в
       ремонт показано предупреждение ДЛЯ ЗАДАНИЯ («пройди за один раз»; совет «скопируй код» заданию не помогает),
       один раз за запуск; задание проходится.
    2) Новичок не пропускает обучение (титул → вступление → обучающий ремонт, мимо мастерской): обычное
       предупреждение при входе в ремонт.
    3) Хранилище работало, а потом запись стала отказывать (место кончилось): признак wnbState.volatile появляется,
       в мастерской — предупреждение (раньше отказ был молчаливым)."""
    allow = ["SecurityError", "insecure", "IndexedDB", "не записан", "at: push_warning", "denied", "QuotaExceeded",
             "quota"]
    p = await new_page(b, "nostore_assign")
    await p.ctx.add_init_script(NOSTORE_JS)
    p.allow += allow
    await p.boot("&jobs=flat,caster&from=" + urllib.parse.quote("Анна"))
    await p.wait(lambda s: bool(s.get("assign")), "задание из ссылки", 20)
    await title_ready(p)
    await p.press("Start", wait=300)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 15)
    await p.press("Card_flat", wait=200)                    # сразу, пока горит «Задание от Анна…»
    await p.wait(lambda s: s.get("screen") == "job", "ремонт из задания", 15)
    seen = await _toasts(p, 3.0)
    warn = [t for t in seen if any(w in t for w in ASSIGN_WORDS)]
    wrong = [t for t in seen if any(w in t for w in CODE_WORDS)]
    check(len(warn) == 1 and not wrong,
          f"{p.name}: вход в ремонт сразу после «Начать» — предупреждение для задания («за один раз»), без совета "
          f"«скопируй код»: {[t[:70] for t in (warn or seen)]}, лишних {len(wrong)}")
    await p.shot("1_job_warning")
    st = await follow_hints(p, lambda s: s.get("phase") == "test", 240)
    await p.press("TestDrive")
    await p.wait(lambda s: s.get("ride_done"), "проезд закончился", 40)
    await p.press("TestDrive", wait=50)
    await p.wait(lambda s: s.get("screen") == "result", "итог", 15)
    await p.press("ToHub", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "в мастерскую", 15)
    again = [t for t in await _toasts(p, 8.0) if any(w in t for w in ASSIGN_WORDS + VOLATILE_WORDS)]
    check("flat" in st.get("assign_done", []) and not again,
          f"{p.name}: пункт задания пройден ({st.get('assign_done')}), второй раз предупреждение не показано ({again})")
    p.check_console()
    await p.ctx.close()

    q = await new_page(b, "nostore_tutorial")
    await q.ctx.add_init_script(NOSTORE_JS)
    q.allow += allow
    await q.boot()
    await title_ready(q)
    await q.press("Start", wait=800)
    await q.wait(lambda s: s.get("screen") == "intro", "вступление", 15)
    await follow_hints(q, lambda s: s.get("screen") == "job", 60)
    seen = await _toasts(q, 3.0)
    warn = [t for t in seen if any(w in t for w in VOLATILE_WORDS)]
    check(len(warn) == 1 and any(w in warn[0] for w in CODE_WORDS),
          f"{q.name}: обучение без мастерской — предупреждение при входе в первый ремонт: {[t[:70] for t in (warn or seen)]}")
    await q.shot("1_tutorial_warning")
    q.check_console()
    await q.ctx.close()

    r = await new_page(b, "storefail", legacy=SKIP_SEED)
    r.allow += allow
    await r.boot()
    await title_ready(r)
    st0 = await r.state()
    await r.press("Start", wait=1200)
    await r.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    early = [t for t in await _toasts(r, 2.0) if any(w in t for w in VOLATILE_WORDS)]
    ok = await r.pg.evaluate(QUOTA_JS)                      # с этого момента запись сохранения отказывает
    st = await job_to_hub(r, "flat")                        # итог ремонта не записался
    seen = await _toasts(r, 12.0)
    warn = [t for t in seen if any(w in t for w in VOLATILE_WORDS)]
    st = await r.state()
    check(ok and st0.get("volatile") is False and not early and st.get("volatile") is True and len(warn) == 1,
          f"{r.name}: запись стала отказывать после запуска — признак «не сохранится» {st0.get('volatile')} → "
          f"{st.get('volatile')}, предупреждение в мастерской: {[t[:70] for t in (warn or seen)]} (до отказа: {early})")
    await r.shot("1_hub_after_fail")
    r.check_console()
    await r.ctx.close()


async def sc_gllost(b):
    """Аудит 12.12 (W3): браузер отнял графику (webglcontextlost). Раньше — английский alert движка и чёрный холст.
    Теперь: alert нет, поверх холста окно с сообщением и кнопкой «Обновить страницу» (в фокусе), текст — и в живой
    области для чтеца экрана; кнопка перезагружает страницу, игра запускается снова."""
    p = await new_page(b, "gllost", legacy=SKIP_SEED)
    dialogs = []

    async def on_dialog(d):
        dialogs.append(d.message)
        try:
            await d.dismiss()
        except Exception:
            pass
    p.pg.on("dialog", lambda d: asyncio.ensure_future(on_dialog(d)))
    p.allow += ["WebGL", "CONTEXT_LOST", "context lost", "Context lost", "GL_", "glGetError", "at: push_error", "ERROR:"]
    await p.boot()
    await title_ready(p)
    ok = await p.pg.evaluate("""(() => { const c = document.getElementById('canvas');
        const gl = c.getContext('webgl2') || c.getContext('webgl');
        const ext = gl && gl.getExtension('WEBGL_lose_context');
        if (!ext) return false; ext.loseContext(); return true; })()""")
    await p.pg.wait_for_timeout(1200)
    s = await p.pg.evaluate("""(() => { const g = (id) => document.getElementById(id);
        const load = g('wnb-load'), msg = g('wnb-msg'), rel = g('wnb-reload'), live = g('wnb-live');
        return { lost: window.wnbLoad ? wnbLoad.state().lost : null, shown: !!(load && load.isConnected) &&
                   getComputedStyle(load).opacity === '1', msg: msg ? msg.textContent : '',
                 reload: !!rel && getComputedStyle(rel).display !== 'none', focus: document.activeElement ?
                   document.activeElement.id : '', live: live ? live.textContent : '',
                 lang: document.documentElement.lang }; })()""")
    want = ("The browser reset the game's graphics", "Браузер сбросил графику игры")
    check(ok and not dialogs, f"{p.name}: графика сброшена (расширение WEBGL_lose_context: {ok}), окна alert нет ({dialogs})")
    check(s["lost"] is True and s["shown"] and any(w in s["msg"] for w in want) and s["reload"],
          f"{p.name}: поверх холста окно с сообщением «{s['msg'][:60]}» и кнопкой «Обновить» (окно {s['shown']}, "
          f"кнопка {s['reload']}, признак {s['lost']})")
    check(s["focus"] == "wnb-reload" and any(w in s["live"] for w in want),
          f"{p.name}: фокус на кнопке ({s['focus']}), сообщение в живой области для чтеца экрана («{s['live'][:40]}»)")
    await p.shot("1_lost")
    # признак НОВОГО документа: до нажатия экран уже «title» (игра под окном жива), так что одного экрана мало —
    # неработающая кнопка прошла бы проверку (внешняя проверка 12.12, замечание к sc_gllost)
    await p.pg.evaluate("window.__wnbOldDoc = 1")
    await p.pg.click("#wnb-reload")
    st, fresh = {}, False
    t0 = time.time()
    while time.time() - t0 < 90:
        try:
            fresh = not await p.pg.evaluate("!!window.__wnbOldDoc")
            st = await p.state()
            if fresh and st.get("screen") == "title":
                break
        except Exception:
            pass                                          # страница перезагружается
        await p.pg.wait_for_timeout(300)
    lost2 = None
    try:
        lost2 = await p.pg.evaluate("window.wnbLoad ? wnbLoad.state().lost : null")
    except Exception:
        pass
    check(fresh and st.get("screen") == "title" and not lost2,
          f"{p.name}: кнопка «Обновить страницу» загрузила страницу заново (новый документ: {fresh}), игра запустилась "
          f"({st.get('screen')}), признак сброса графики снят ({lost2})")
    await p.ctx.close()


def _changed(a, b):
    """Доля пикселей, где снимки различаются заметно (больше 48 по любому каналу)."""
    from PIL import ImageChops
    df = ImageChops.difference(a.convert("RGB"), b.convert("RGB"))
    m = df.split()
    mx = ImageChops.lighter(ImageChops.lighter(m[0], m[1]), m[2])
    return sum(mx.histogram()[49:]) / max(1, a.size[0] * a.size[1])


async def ride_layer_check(p, stage, who):
    """После проезда (состояние tests/shots.gd ride_done_*): слой проезда пуст — по wnbState и по пикселям. Снимок
    области коляски со слоем проезда и без него (set:ride_vis=0) одинаков с точностью до шума кадра (пылинки фона:
    два снимка подряд); «вторая фигура» — последний кадр петли поверх портрета — дала бы десятки процентов."""
    import io
    from PIL import Image
    if not await set_stage(p, stage):
        check(False, f"{p.name}: состояние {stage} не встало")
        return
    await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
    await p.pg.wait_for_timeout(600)
    g, _, st = await game_rect(p)
    ride = st.get("ride") or {}
    check(bool(st.get("ride_done")) and st.get("ride_shown") is False and ride.get("drawn", 0) > 0,
          f"{p.name}: {who} после проезда слой проезда пуст (готово {st.get('ride_done')}, ride_shown "
          f"{st.get('ride_shown')}, кадров проезда {ride.get('drawn')})")
    bx = ride.get("box") or [360, 150, 520, 380]
    k = g[2] / 1280
    clip = {"x": g[0] + bx[0] * k, "y": g[1] + bx[1] * k, "width": bx[2] * k, "height": bx[3] * k}

    async def grab():
        return Image.open(io.BytesIO(await p.pg.screenshot(clip=clip, timeout=20000)))
    a = await grab()
    await p.pg.wait_for_timeout(300)
    b2 = await grab()
    await set_stage(p, "set:ride_vis=0")
    await p.pg.wait_for_timeout(300)
    c = await grab()
    await set_stage(p, "set:ride_vis=1")
    noise, hid = _changed(a, b2), _changed(a, c)
    check(hid <= noise + 0.01, f"{p.name}: {who} у коляски нет второй фигуры: без слоя проезда изменилось {hid:.1%} "
          f"области коляски (шум двух снимков подряд {noise:.1%})")


async def sc_play(b):
    """Новая игра: титул → вступление → задание Мартина целиком (проезд петлёй, итог); музыка; перезагрузка —
    прогресс и настройки на месте (IndexedDB); F2 — голос браузера и aria-live."""
    p = await new_page(b, "play")
    st, _, _ = await p.boot()
    await p.wait(lambda s: "Start" in [x[0] for x in s.get("buttons", [])], "кнопка «начать»", 10)
    # «живой» Мартин (IDLE_LOOPS martin_idle): качается с сайта уже на титуле (как game.py _scene_loops_web)
    k = "loop:martin_idle"
    st = await p.wait(lambda s: s["frames"]["sets"].get(k, [0, 1])[0] == s["frames"]["sets"].get(k, [0, 1])[1],
                      "martin_idle скачалась на титуле", 60)
    check(bool(st) and st.get("screen") == "title",
          f"{p.name}: петля martin_idle скачана на титуле ({(st or {}).get('frames', {}).get('sets', {}).get(k)})")
    await p.press("Start", wait=800)
    st = await p.wait(lambda s: s.get("screen") == "intro", "вступление", 10)
    mus = await p.pg.evaluate("wnbMusic.state()")
    check(mus.startswith("playing"), f"{p.name}: после первого нажатия музыка играет ({mus})")
    await p.shot("1_intro")
    st = await follow_hints(p, lambda s: s.get("screen") == "job", 60)
    st = await play_job(p, "flat", "ride_martin")
    check("martin_idle" in PORTRAIT_SEEN.get("flat", set()),
          f"{p.name}: портрет в задании Мартина рисуется петлёй martin_idle ({PORTRAIT_SEEN.get('flat')})")
    await p.shot("5_hub")
    # F2: озвучка — голос браузера (заглушка) и скрытая область aria-live
    await p.key("F2", 800)
    st = await p.state()
    spoken = await p.pg.evaluate("window.__spoken.slice(-3)")
    live = await live_text(p)
    check(st.get("speech_on") is True, f"{p.name}: F2 включил озвучку")
    check(bool(live), f"{p.name}: текст в aria-live: «{live[:80]}»")
    check(bool(spoken), f"{p.name}: голос браузера вызван (заглушка): {spoken[:2]}")
    await p.key("F2", 500)
    # настройки: M — звук выкл (сохраняется сразу), перезагрузка через 0,4 с — запись должна дойти до IndexedDB
    await p.key("m", 400)
    st = await p.state()
    check(st.get("sound") is False, f"{p.name}: M выключил звук")
    await p.pg.reload()
    st = await p.wait(lambda s: s.get("screen") in ("title", "hub"), "после перезагрузки", 60)
    check("flat" in st.get("done", []), f"{p.name}: после перезагрузки прогресс на месте ({st.get('done')})")
    check(st.get("sound") is False, f"{p.name}: после перезагрузки настройка «звук выкл» на месте")
    await p.key("m", 400)
    await ride_layer_check(p, "ride_done_mora", "Мора")       # 21.11: две фигуры у коляски после проезда
    await ride_layer_check(p, "ride_done_tilly", "Тилли")
    p.check_console()
    await p.ctx.close()


async def sc_links(b):
    """?jobs=flat,caster&from=… — задание по ссылке; копирование кода в буфер; ?load=код — вопрос один раз
    (wnb:load_seen); поле вставки кода — настоящее <input> поверх холста."""
    p = await new_page(b, "links", legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    st, _, _ = await p.boot("&jobs=flat,caster&from=" + urllib.parse.quote("Анна"))
    st = await p.wait(lambda s: s.get("assign"), "задание из ссылки принято", 15)
    check(bool(st.get("assign")), f"{p.name}: ?jobs=flat,caster — задание {st.get('assign')}, экран {st.get('screen')}")
    await p.press("Start", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 10)
    await p.shot("1_assign_hub")
    names = [x[0] for x in st.get("buttons", [])]
    check("Card_flat" in names and "Card_caster" in names and "Card_brake" not in names,
          f"{p.name}: в мастерской только назначенные (flat, caster)")
    # обычная игра: выйти из задания, скопировать код прогресса (настройки → ИГРА)
    await p.press("ExitAssign", wait=800)
    await p.press("Gear", wait=600)
    await p.press("Tab_game", wait=400)
    await p.shot("2_settings_game")
    await p.press("Share_code", wait=800)
    st = await p.state()
    clip = await clip_text(p)
    check(clip.startswith("P."), f"{p.name}: «Скопировать код» положил код в буфер обмена ({clip[:24]}…)")
    await p.key("Escape", 400)
    # вставка кода: поле страницы поверх рамки
    await p.press("Share_paste", wait=800)
    vis = await p.pg.evaluate("""(()=>{const f=document.getElementById('wnb-field'); if(!f) return null;
        const r=f.getBoundingClientRect(); return [getComputedStyle(f).display, r.left, r.top, r.width, r.height,
        document.activeElement===f]})()""")
    check(vis is not None and vis[0] == "block" and vis[3] > 100, f"{p.name}: поле ввода кода — <input> поверх холста {vis}")
    if vis:                                               # поле — внутри игровой картинки, по центру окна
        g, _, _ = await game_rect(p)
        cx, cy = vis[1] + vis[3] / 2, vis[2] + vis[4] / 2
        check(g[0] < vis[1] and vis[1] + vis[3] < g[0] + g[2] and g[1] < cy < g[1] + g[3] and abs(cx - (g[0] + g[2] / 2)) < 40,
              f"{p.name}: поле кода внутри картинки игры ({vis[1]:.0f},{vis[2]:.0f} {vis[3]:.0f}×{vis[4]:.0f}; "
              f"игра {g[0]:.0f},{g[1]:.0f} {g[2]:.0f}×{g[3]:.0f})")
        # ресайз окна при открытом поле — поле едет за картинкой
        await p.pg.set_viewport_size({"width": 1000, "height": 700})
        await p.pg.wait_for_timeout(1200)
        v2 = await p.pg.evaluate("(()=>{const r=document.getElementById('wnb-field').getBoundingClientRect();"
                                 "return [r.left, r.top, r.width, r.height]})()")
        g2, _, _ = await game_rect(p)
        rel = lambda v, g: ((v[0] - g[0]) / g[2], (v[1] - g[1]) / g[3], v[2] / g[2])
        a, z = rel(vis[1:5], g), rel(v2, g2)
        check(all(abs(x - y) < 0.01 for x, y in zip(a, z)),
              f"{p.name}: окно 1000×700 — поле на том же месте картинки ({[round(x, 3) for x in a]} → "
              f"{[round(x, 3) for x in z]})")
        await p.pg.set_viewport_size({"width": 1280, "height": 720})
        await p.pg.wait_for_timeout(1000)
    await p.shot("3_paste_field")
    if vis and clip.startswith("P."):
        await p.pg.fill("#wnb-field", clip)
        await p.pg.press("#wnb-field", "Enter")
        st = await p.wait(lambda s: s.get("share_dlg") == "confirm", "вопрос «загрузить прогресс?»", 10)
        check(st.get("share_dlg") == "confirm", f"{p.name}: код из поля распознан — вопрос о загрузке")
        await p.shot("4_paste_confirm")
        await p.key("Escape", 500)
        gone = await p.pg.evaluate("getComputedStyle(document.getElementById('wnb-field')).display")
        check(gone == "none", f"{p.name}: окно закрыто — поле страницы спрятано ({gone})")
    p.check_console()
    await p.ctx.close()
    # ?load=<код> — вопрос; «Нет» — после перезагрузки не спрашивает (wnb:load_seen)
    if clip.startswith("P."):
        q = await new_page(b, "load")
        st, _, _ = await q.boot("&load=" + urllib.parse.quote(clip))
        st = await q.wait(lambda s: s.get("share_dlg") == "confirm", "вопрос о прогрессе из ссылки", 15)
        check(st.get("share_dlg") == "confirm", f"{q.name}: ?load= — вопрос «загрузить прогресс?»")
        await q.pg.wait_for_timeout(800)
        await q.shot("1_load_confirm")
        await q.press("Btn_no", wait=800)
        seen = await q.pg.evaluate("localStorage.getItem('wnb:load_seen')")
        check(bool(seen) and clip.endswith(seen), f"{q.name}: ответ запомнен (wnb:load_seen = {seen})")
        await q.pg.reload()
        st = await q.wait(lambda s: s.get("screen") == "title", "титул после перезагрузки", 60)
        await q.pg.wait_for_timeout(1500)
        st = await q.state()
        check(st.get("share_dlg") == "", f"{q.name}: после перезагрузки тот же ?load= больше не спрашивает")
        q.check_console()
        await q.ctx.close()


async def sc_migrate(b):
    """localStorage pygame-версии (wnb:save.json, wnb:settings.json) → прогресс и настройки подхвачены один раз."""
    p = await new_page(b, "migrate", legacy={"save.json": LEGACY_SAVE, "settings.json": LEGACY_SETTINGS})
    st, _, _ = await p.boot()
    check(st.get("migrated") is True, f"{p.name}: прогресс pygame-версии перенесён (migrated)")
    check(sorted(st.get("done", [])) == sorted(LEGACY_SAVE["done"]), f"{p.name}: done = {st.get('done')}")
    check(st.get("lang") == "en" and st.get("sound") is True,
          f"{p.name}: настройки перенесены, язык при старте английский, как game.py в браузере (язык {st.get('lang')})")
    old = await p.pg.evaluate("localStorage.getItem('wnb:save.json')")
    check(old and json.loads(old) == LEGACY_SAVE, f"{p.name}: старое сохранение pygame не тронуто")
    await p.press("Start", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 10)
    await p.shot("1_hub")
    await p.pg.reload()
    st = await p.wait(lambda s: s.get("screen") == "title", "титул после перезагрузки", 60)
    check(st.get("migrated") is False and sorted(st.get("done", [])) == sorted(LEGACY_SAVE["done"]),
          f"{p.name}: второй запуск — своё сохранение, без повторного переноса")
    await lang_restart(p)
    p.check_console()
    await p.ctx.close()
    await migrate_real(b)


async def title_ready(p):
    """Титул показал кнопки (до этого щелчки по нему не доходят) — «начать» видна."""
    await p.wait(lambda s: s.get("screen") == "title" and any(b_[0] == "Start" for b_ in s.get("buttons", [])),
                 "кнопки титула", 20)


async def lang_restart(p):
    """Язык в браузере как game.py: старт всегда английский (даже с «lang: ru» в настройках); русский — переключателем
    RU/EN в игре, он сохраняется в настройки, но после перезагрузки страницы игра снова стартует по-английски
    (game.py: set_lang("en" if IS_WEB …) при каждом запуске)."""
    st = await p.state()
    check(st.get("lang") == "en", f"{p.name}: настройки с lang ru — старт по-английски ({st.get('lang')})")
    await title_ready(p)
    await p.press("Lang", wait=600)
    st = await p.state()
    check(st.get("lang") == "ru", f"{p.name}: переключатель RU/EN в игре — русский ({st.get('lang')})")
    await p.pg.wait_for_timeout(800)                    # настройки записаны (user://settings.json)
    await p.pg.reload()
    st = await p.wait(lambda s: s.get("screen") == "title", "титул после перезагрузки", 60)
    check(st.get("lang") == "en", f"{p.name}: после перезагрузки снова английский, как game.py ({st.get('lang')})")


async def migrate_real(b):
    """Настоящие сохранения pygame-версии (их пишет сама game.py: tools/save_fixtures.py → tests/saves/) переносятся
    поле в поле так, как их читает game.py (tests/saves/expected.json); битые — игра стартует, старое не тронуто.
    Отличия браузера в эталоне: размер текста по умолчанию 125 % (text 2), «Без анимации» без выбора игрока — как в
    системе (здесь prefers-reduced-motion: no-preference → выкл). Язык при старте — всегда английский, как game.py в
    браузере (set_lang("en" if IS_WEB …)), при любом «lang» в настройках."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import save_fixtures as sf
    exp = json.load(open(os.path.join(sf.OUT, "expected.json"), encoding="utf-8"))
    for name, e in exp.items():
        raw = {"save.json": open(os.path.join(sf.OUT, name + ".save.json"), encoding="utf-8").read()}
        sp = os.path.join(sf.OUT, name + ".settings.json")
        if os.path.exists(sp):
            raw["settings.json"] = open(sp, encoding="utf-8").read()
        pp = os.path.join(sf.OUT, name + ".prev.json")      # S2: «wnb:save.prev.json» pygame-версии
        if os.path.exists(pp):
            raw["save.prev.json"] = open(pp, encoding="utf-8").read()
        p = await new_page(b, "migrate_" + name, legacy_raw=raw)
        st, _, _ = await p.boot("&compat=1")
        got = st.get("compat") or {}
        e = dict(e)
        if not e["a11y"]["text_set"]:
            e["a11y"] = dict(e["a11y"], text=2)
        if e["calm"] == "system":
            e["calm"] = False
        e["lang"] = "en"                                  # браузер: старт всегда по-английски, как game.py
        got = dict(got, calm=got.get("calm") if got.get("calm") != "system" else
                   (await p.state()).get("calm"))
        bad = sf.compare({name: e}, {name: got})
        broken = name.startswith("broken") or name == "prev_broken"
        check(not bad and bool(st.get("screen")) and st.get("migrated") is (not broken and name != "broken_list"),
              f"{p.name}: прогресс и настройки = game.py ({len(e)} полей; перенос {st.get('migrated')})"
              + ("" if not bad else " — " + "; ".join(bad)[:400]))
        left = await p.pg.evaluate("[localStorage.getItem('wnb:save.json'), localStorage.getItem('wnb:settings.json')]")
        check(left[0] == raw["save.json"] and left[1] == raw.get("settings.json"),
              f"{p.name}: сохранение pygame-версии в localStorage не тронуто")
        p.check_console()
        await p.ctx.close()


async def sc_net404(b):
    """Кадры на сайте недоступны (404): коляска — рисунком, проезд — скользящим портретом, игра живёт."""
    p = await new_page(b, "net404", legacy={"save.json": {"done": [], "tutorial_skipped": True}}, block_frames=True)
    st, _, _ = await p.boot()
    await p.press("Start", wait=1000)
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 10)
    await p.press("Card_flat", wait=800)
    st = await p.wait(lambda s: s.get("screen") == "job", "задание", 10)
    await p.pg.wait_for_timeout(4000)
    st = await p.state()
    fr = st.get("frames", {})
    check(fr.get("failed", 0) > 0 and fr.get("loaded", 0) == 0, f"{p.name}: кадров нет (неудачных {fr.get('failed')})")
    await p.shot("1_job_no_frames")
    st = await play_job(p, "flat", "", shots=False)
    await p.shot("2_hub")
    check(st.get("screen") == "hub", f"{p.name}: задание пройдено без кадров")
    p.check_console()
    await p.ctx.close()


async def sc_guild(b):
    """Про-задание Гильдии: Бренна «живая» (петля brenna_wave), «Проверка под нагрузкой» — петля проезда."""
    p = await new_page(b, "guild", legacy={"save.json": LEGACY_SAVE})
    st, _, _ = await p.boot()
    await p.press("Start", wait=1000)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 10)
    await p.press("Guild", wait=800)
    st = await p.wait(lambda s: s.get("screen") == "guild", "Гильдия", 10)
    st = await p.wait(lambda s: s["frames"]["sets"].get("loop:brenna_wave", [0, 1])[0] ==
                      s["frames"]["sets"].get("loop:brenna_wave", [0, 1])[1], "петля Бренны скачалась", 30)
    check(bool(st), f"{p.name}: Бренна — петля brenna_wave скачалась")
    await p.pg.wait_for_timeout(800)
    await p.shot("1_guild")
    techs = [x[0] for x in st.get("buttons", []) if x[0].startswith("Tech_")]
    jid = "t_q6brake" if "Tech_t_q6brake" in techs else (techs[0][5:] if techs else "")   # Бренна в коляске Q6 Edge
    if not jid:
        check(False, f"{p.name}: нет карточек про-заданий")
        await p.ctx.close()
        return
    await p.press("Tech_" + jid, wait=1000)
    st = await p.wait(lambda s: s.get("screen") == "tech", "про-задание", 10)
    await p.shot("2_tech")
    st = await follow_hints(p, lambda s: s.get("phase") == "test", 120)
    sets = st.get("frames", {}).get("sets", {})
    loop = next((k[5:] for k in sets if k.startswith("loop:ride_")), "")
    if loop:
        st = await p.wait(lambda s: s["frames"]["sets"].get("loop:" + loop, [0, 1])[0] ==
                          s["frames"]["sets"].get("loop:" + loop, [0, 1])[1], f"петля {loop}", 60)
    await p.press("TestDrive")
    st = await p.wait(lambda s: (s.get("ride") or {}).get("riding"), "проверка под нагрузкой", 10)
    await p.pg.wait_for_timeout(2000)
    st = await p.state()
    await p.shot("3_tech_ride")
    check((st.get("ride") or {}).get("loop", "") == ("ride_brenna_q6edge" if jid == "t_q6brake" else loop)
          and (st.get("ride") or {}).get("drawn", 0) > 0,
          f"{p.name}: проезд Гильдии петлёй {(st.get('ride') or {}).get('loop')}")
    st = await p.wait(lambda s: s.get("ride_done"), "проезд закончился", 20)
    await p.pg.wait_for_timeout(500)
    await p.shot("4_tech_after")
    p.check_console()
    await p.ctx.close()


async def sc_phone(b):
    """Телефон (альбом 740×360, касания, dpr 3): титул, касание «начать», холст на всё окно, поле кода по касанию;
    потом книжная ориентация и планшет (sc_rotate)."""
    p = await new_page(b, "phone", touch=True, mobile=True, w=740, h=360, dpr=3,
                       legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    if not CHROMIUM:                                     # экран телефона (screen.width/height) — подменой, до загрузки
        await orient(p, 740, 360, True)
    st, secs, times = await p.boot()
    await p.pg.wait_for_timeout(1500)
    await p.shot("1_title")
    c = await p.canvas()
    check(abs(c[2] - 740) < 2 and abs(c[3] - 360) < 2 and c[4] >= 2000,
          f"{p.name}: холст {c[2]:.0f}×{c[3]:.0f} CSS = окно, {c[4]}×{c[5]} px (dpr {c[6]})")
    st = await p.state()
    check(st.get("touch") is True, f"{p.name}: сенсорный экран (pointer: coarse) — режим касаний, как TOUCH в game.py "
                                   f"(«тап», без подсказок клавиш): {st.get('touch')}")
    check(st.get("phone") is True, f"{p.name}: телефон (касания и экран < 600 CSS px) — телефонный режим, цели 56: "
                                   f"{st.get('phone')}")
    phone_small(p, st, "титул")
    await p.press("Start", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "касание «начать» → мастерская", 10)
    await p.shot("2_hub")
    # запас на промах пальцем (_touch_snap game.py, TOUCH_PAD 16): левее карточки на 30 px — мимо, на 10 px — в неё
    cf = next((x for x in (await p.state()).get("buttons", []) if x[0] == "Card_flat"), None)
    check(cf is not None, f"{p.name}: карточка flat на экране")
    if cf:
        await p.tap_xy(cf[1] - 30, cf[2] + cf[4] / 2)
        await p.pg.wait_for_timeout(900)
        st = await p.state()
        check(st.get("screen") == "hub", f"{p.name}: касание на 30 px левее карточки — мимо (экран {st.get('screen')})")
        await p.tap_xy(cf[1] - 10, cf[2] + cf[4] / 2)
    else:
        await p.press("Card_flat", wait=0)
    st = await p.wait(lambda s: s.get("screen") == "job", "касание на 10 px левее карточки → задание (запас пальца)", 10)
    check(st.get("screen") == "job", f"{p.name}: касание на 10 px левее карточки — задание (запас пальца TOUCH_PAD 16)")
    await p.pg.wait_for_timeout(3000)
    await p.shot("3_job")
    st = await p.state()
    phone_small(p, st, "задание")
    # касание у нижнего края строки детали (56 px; прежняя строка 36 px сюда не доставала) — осмотр
    row = next((b for b in st.get("buttons", []) if b[0].startswith("Part_")), None)
    if row:
        check(row[4] >= 56, f"{p.name}: строка детали {row[0]} высотой {row[4]} px холста (телефон: ≥ 56)")
        await p.tap_xy(row[1] + row[3] / 2, row[2] + row[4] - 4)
        st = await p.wait(lambda s: bool(s.get("toast")), "касание у нижнего края строки детали → улика сверху", 5)
        check(bool(st), f"{p.name}: касание у нижнего края строки детали (4 px от края) — осмотр ({(st or {}).get('toast', '')[:40]})")
        await sticky_hold(p, "улика после касания строки детали")
    else:
        check(False, f"{p.name}: нет строки детали в задании")
    # «назад» 56×56: касание в (57, 53) — внутри нового значка, мимо прежнего (8..46 и запас 9 px)
    await p.tap_xy(57, 53)                              # первый раз — «Ещё раз Esc — покинуть ремонт»
    await p.pg.wait_for_timeout(500)
    await p.tap_xy(57, 53)
    st = await p.wait(lambda s: s.get("screen") == "hub", "касание края значка «назад» 56×56 → мастерская", 10)
    check(bool(st), f"{p.name}: касание у края значка «назад» (57, 53) — мастерская")
    phone_small(p, st or await p.state(), "мастерская")
    # Game._tap: значок ⚙ на сенсоре шире пальца на 9 px — касание на 6 px правее него открывает настройки
    g = next((x for x in st.get("buttons", []) if x[0] == "Gear"), None)
    if g and g[1] + g[3] + 6 >= 1280:                   # телефонный режим: ⚙ 56×56 у самого края — запас снизу
        await p.tap_xy(g[1] + g[3] / 2, g[2] + g[4] + 6)
        st = await p.wait(lambda s: s.get("settings"), "касание на 6 px ниже ⚙ → настройки (запас пальца)", 10)
        check(bool(st.get("settings")), f"{p.name}: касание на 6 px ниже ⚙ 56×56 — настройки (Game._tap, +9 px)")
    elif g:
        await p.tap_xy(g[1] + g[3] + 6, g[2] + g[4] / 2)
        st = await p.wait(lambda s: s.get("settings"), "касание на 6 px правее ⚙ → настройки (запас пальца)", 10)
        check(bool(st.get("settings")), f"{p.name}: касание на 6 px правее ⚙ — настройки (Game._tap, +9 px)")
    else:
        check(False, f"{p.name}: нет значка Gear")
        await p.press("Gear", wait=600)
    await p.press("Tab_game", wait=400)
    await p.press("Share_paste", wait=800)
    f = await p.pg.evaluate("(()=>{const f=document.getElementById('wnb-field');if(!f)return null;const r=f.getBoundingClientRect();"
                            "return [r.left+r.width/2, r.top+r.height/2, document.activeElement===f]})()")
    if f:
        check(f[2] is False, f"{p.name}: на телефоне поле не забирает фокус само (клавиатура — по касанию)")
        await p.pg.touchscreen.tap(f[0], f[1])
        await p.pg.wait_for_timeout(400)
        focused = await p.pg.evaluate("document.activeElement && document.activeElement.id")
        check(focused == "wnb-field", f"{p.name}: касание поля кода — фокус в <input> (экранная клавиатура)")
    else:
        check(False, f"{p.name}: нет поля кода")
    await p.shot("4_paste")
    # задание касаниями от мастерской до итога (телефонная раскладка: диагнозы рядом, Барти справа, плитки 56)
    st = await p.state()
    if st.get("share_dlg"):
        await p.key("Escape", 500)
    st = await p.state()
    if st.get("settings"):
        await p.press("Done", wait=600)
    st = await p.wait(lambda s: s.get("screen") == "hub" and not s.get("settings") and not s.get("share_dlg"),
                      "мастерская без окон", 10)
    await p.press("Card_flat", wait=800)
    st = await play_job(p, "flat", "ride_martin", sticky=True)
    check(bool(st) and st.get("screen") == "hub" and "flat" in st.get("done", []),
          f"{p.name}: задание Мартина пройдено касаниями от мастерской до итога ({(st or {}).get('screen')})")
    await seat_phone(p)
    await tech16_phone(p)
    p.check_console()
    await p.ctx.close()
    await sc_rotate(b)                                  # книжная ориентация: заслонка, планшет, ?res=


async def seat_phone(p):
    """Кабинет посадки на телефоне (21.11): цели ≥ 56 (кроме ползунков и «ГОТОВО» 52 при 4–5 ползунках), касание
    кнопки урока и клиента выбирает его, ползунок встаёт касанием, примерка тролля проходится касаниями."""
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 10)
    await p.press("Seating", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "seating", "касание «Кабинет посадки» → кабинет", 10)
    if not st:
        check(False, f"{p.name}: Кабинет посадки не открылся")
        return
    les = [b for b in st.get("buttons", []) if b[0].startswith("Lesson_")]   # уроки 48 через 56 (25.11, как клиенты)
    small = [b for b in st.get("buttons", []) if min(b[3], b[4]) < 56 and not b[0].startswith("Lesson_")]
    check(len(les) == 7 and all(round(b[4]) == 48 and min(b[3], b[4]) >= 48 for b in les) and not small,
          f"{p.name}: уроки — кнопки уроков 48 ({sorted({round(b[4]) for b in les})}), прочие цели ≥ 56 (мельче: "
          f"{[(b[0], b[3], b[4]) for b in small][:6]})")
    await p.press("Lesson_3", wait=600)
    st = await p.state()
    check(st.get("seat", {}).get("lesson") == 3,
          f"{p.name}: касание кнопки урока 4 — урок выбран ({st.get('seat', {}).get('lesson')})")
    await p.shot("5_seat_lesson")
    await p.press("Tab_fit", wait=800)
    await p.press("Case_1", wait=600)
    st = await p.state()
    check(st.get("seat", {}).get("case") == 1,
          f"{p.name}: касание кнопки клиента 2 — клиент выбран ({st.get('seat', {}).get('case')})")
    await p.press("Case_0", wait=800)
    st = await p.state()
    seat = st.get("seat", {})
    tight = [b for b in st.get("buttons", []) if b[0].startswith("Slider_") or b[0] == "Check"]
    small = [b for b in st.get("buttons", []) if min(b[3], b[4]) < 56 and not b[0].startswith("Spot_") and b not in tight]
    small += [b for b in tight if min(b[3], b[4]) < 52]
    cases = [b for b in small if b[0].startswith("Case_")]   # кнопки клиентов 48 через 56 — решение владельца 21.11
    small = [b for b in small if b not in cases] + [b for b in cases if min(b[3], b[4]) < 48]
    check(seat.get("tab") == "fit" and seat.get("case") == 0 and not small,
          f"{p.name}: примерка — цели ≥ 56, ползунки и «ГОТОВО» ≥ 52, клиенты ≥ 48 (мельче: "
          f"{[(b[0], b[3], b[4]) for b in small][:6]})")
    with open(os.path.join(GODOT, "content", "data", "seating", "cases.json"), encoding="utf-8") as f:
        c = json.load(f)[0]
    want = {"depth": int(c["body"]["thigh"]) - 5, "leg": int(c["body"]["shank"]),
            "back_h": (int(c["back"][0]) + int(c["back"][1])) // 2, "back_a": (int(c["angle"][0]) + int(c["angle"][1])) // 2}
    for k, v in want.items():
        tr = seat.get("tracks", {}).get(k)
        if not tr:
            check(False, f"{p.name}: нет ползунка {k}")
            continue
        x, y, w, lo, hi = tr
        await p.tap_xy(x + w * (v - lo) / (hi - lo), y)
        await p.pg.wait_for_timeout(250)
    # последнее касание под нагрузкой игра обрабатывает позже 250 мс: всегда «не вставал» именно последний ползунок
    # (back_a 91 вместо 100) — ждём значение, а не читаем состояние сразу
    st = await p.wait(lambda s: all(int(s.get("seat", {}).get("cfg", {}).get(k, -1)) == v for k, v in want.items()),
                      "", 4, quiet=True) or await p.state()
    cfg = st.get("seat", {}).get("cfg", {})
    got = {k: int(cfg.get(k, -1)) for k in want}
    check(got == want, f"{p.name}: ползунки встали касанием на нужные значения ({got}, нужно {want})")
    await p.shot("6_seat_fit")
    await p.press("Check", wait=1000)
    st = await p.state()
    check(st.get("seat", {}).get("solved") is True,
          f"{p.name}: примерка тролля пройдена касаниями («ГОТОВО» → посадка верна)")
    await p.press("Case_5", wait=800)                     # Искра в начале примерки: 5 «⚠» из 5 (25.11)
    st = await p.state()
    check(st.get("seat", {}).get("case") == 5, f"{p.name}: касание кнопки Искры — клиент выбран")
    await warn_reach(p, "Искра в начале примерки")


def warn_seen(s):
    """Сколько «⚠» видно сразу (wnbState.seat.warn_n — «N⚠ M✔ из K» видимых строк)."""
    try:
        return int(str(s.get("warn_n", "0")).split("⚠")[0])
    except ValueError:
        return -1


async def warn_reach(p, where, shot=None):
    """Список «⚠» под ползунками (25.11): все «⚠» видны сразу или листанием — касание/щелчок по блоку (warn_block)
    показывает следующую страницу по кругу. shot — снять каждую страницу (путь без .png; вторая — «…_page2»)."""
    st0 = await p.state()
    s = st0.get("seat", {})
    total, pages = int(s.get("warn_total", 0)), int(s.get("warn_pages", 1))
    seen = warn_seen(s)
    if shot:
        await p.pg.screenshot(path=shot + ".png", timeout=20000)
    if pages > 1:
        bx = s.get("warn_block") or [0, 0, 0, 0]
        check(bx[3] >= (56 if st0.get("phone") else 1),
              f"{p.name}: {where} — блок «⚠» листается, высота {bx[3]:.0f} px холста")
        for k in range(1, pages + 1):
            await p.tap_xy(bx[0] + bx[2] / 2, bx[1] + bx[3] / 2)
            await p.pg.wait_for_timeout(400)
            s2 = (await p.state()).get("seat", {})
            check(int(s2.get("warn_page", -1)) == k % pages,
                  f"{p.name}: {where} — касание блока «⚠» → страница {s2.get('warn_page')} (нужно {k % pages})")
            if k < pages:
                seen += warn_seen(s2)
                if shot:
                    await p.pg.screenshot(path=f"{shot}_page{k + 1}.png", timeout=20000)
    check(total > 0 and seen == total,
          f"{p.name}: {where} — все «⚠» достижимы: всего {total}, видно сразу {warn_seen(s)}, страниц {pages}, "
          f"за все страницы {seen} (кегль {s.get('warn_size')})")
    return total, warn_seen(s), pages, s.get("warn_size")


async def tech16_phone(p):
    """Про-задание на 16 шагов на телефоне (21.11): карточки шагов в три столбца ≥ 56; 12 шагов — «ПРОПУСТИТЬ ▸»,
    потом касание инструмента и карточки 13-го шага (третий столбец) выполняет шаг."""
    if not await set_stage(p, "tech_ops_t_battery"):
        check(False, f"{p.name}: про-задание t_battery не встало")
        return
    st = await p.wait(lambda s: s.get("screen") == "tech" and s.get("job") == "t_battery", "про-задание t_battery", 10)
    ops = [b for b in st.get("buttons", []) if b[0].startswith("Op_")]
    cols = sorted({round(b[1]) for b in ops})
    check(len(ops) == 16 and len(cols) == 3 and all(min(b[3], b[4]) >= 56 for b in ops),
          f"{p.name}: про-задание 16 шагов — карточки в {len(cols)} столбца, мельче 56: "
          f"{[(b[0], b[3], b[4]) for b in ops if min(b[3], b[4]) < 56]}")
    phone_small(p, st, "про-задание 16 шагов")
    for _ in range(12):
        await p.press("StepSkip", wait=350)
    st = await p.state()
    done = st.get("tech_done", [])
    check(len(done) == 12, f"{p.name}: «ПРОПУСТИТЬ ▸» касаниями — сделано шагов {len(done)} из 12")
    op = next((b for b in st.get("buttons", []) if b[0] == "Op_p_breaker_on"), None)
    if not op or len(cols) < 3 or round(op[1]) != cols[2]:
        check(False, f"{p.name}: карточка шага p_breaker_on не в третьем столбце ({op})")
        return
    await p.press("Tool_hands", wait=400)
    await p.tap_xy(op[1] + op[3] / 2, op[2] + op[4] / 2)
    st = await p.wait(lambda s: "p_breaker_on" in s.get("tech_done", []), "касание карточки третьего столбца — шаг", 6)
    check(bool(st), f"{p.name}: инструмент «Руки» и касание карточки в третьем столбце — шаг выполнен "
                    f"(сделано {len((st or {}).get('tech_done', []))})")
    await p.shot("7_tech16")


def phone_small(p, st, where):
    """Телефонный режим: кнопки на экране (wnbState.buttons) не мельче 56 px холста; кружки деталей (Spot_*) —
    их зона пальца r + 16 считается в игре (самопроверка phone_check), здесь не мерим."""
    small = [b for b in st.get("buttons", []) if min(b[3], b[4]) < 56 and not b[0].startswith("Spot_")]
    check(not small, f"{p.name}: {where} — целей мельче 56 px холста нет"
          + (f" (есть: {[(b[0], b[3], b[4]) for b in small][:6]})" if small else ""))


async def orient(p, w, h, landscape, dpr=3):
    """Повернуть «телефон»: размер окна и экрана (screen.width/height) и screen.orientation — через CDP."""
    fs = await p.pg.evaluate("!!document.fullscreenElement && (document.exitFullscreen(), true)")
    if fs:                                               # первое касание включило полный экран — окно не ресайзится
        await p.pg.wait_for_timeout(500)
    await p.pg.set_viewport_size({"width": w, "height": h})   # и Playwright помнит размер (снимок его восстановит)
    if not CHROMIUM:                                     # без CDP: экран и ориентация — подменой (SCREEN_JS)
        v = {"width": w, "height": h, "availWidth": w, "availHeight": h,
             "type": "landscape-primary" if landscape else "portrait-primary", "angle": 90 if landscape else 0}
        await p.ctx.add_init_script(f"window.__wnbS = {json.dumps(v)};")   # и для следующей загрузки страницы
        try:
            await p.pg.evaluate("""(v) => { window.__wnbS = v; window.dispatchEvent(new Event('orientationchange'));
                try { screen.orientation.dispatchEvent(new Event('change')); } catch (e) {}
                window.dispatchEvent(new Event('resize')); }""", v)
        except Exception:
            pass                                         # страница ещё не открыта (about:blank) — хватит init-скрипта
        await p.pg.wait_for_timeout(900)
        return
    cdp = await p.ctx.new_cdp_session(getattr(p, "top", None) or p.pg)   # embed: страница-обёртка
    await cdp.send("Emulation.setDeviceMetricsOverride", {
        "width": w, "height": h, "deviceScaleFactor": dpr, "mobile": True, "screenWidth": w, "screenHeight": h,
        "screenOrientation": {"type": "landscapePrimary" if landscape else "portraitPrimary",
                              "angle": 90 if landscape else 0}})
    await p.pg.wait_for_timeout(900)


async def rot_state(p):
    return await p.pg.evaluate("""(()=>{const o=document.getElementById('wnb-rotate'), pa=document.getElementById('wnb-portrait'),
        f=document.getElementById('wnb-full');
        return {shown: !!o && getComputedStyle(o).display !== 'none', text: o ? o.textContent : '',
                anyway: pa ? pa.textContent : null, full: f ? [getComputedStyle(f).display, f.getAttribute('aria-label')] : null,
                cover: window.wnbCover ? wnbCover() : null, lang: window.wnbLangNow ? wnbLangNow() : ''}})()""")


async def sc_rotate(b):
    """Сенсорный экран, книжная ориентация: телефон — заслонка «поверни боком» поверх заставки и игры, игра под ней
    на паузе и касаний не получает; поворот в альбом — заслонки нет, игра идёт; планшет — «играть так» работает;
    плашка ?fps=1 на телефоне — крупная, с окном в CSS-пикселях и dpr; ?res= — потолок разрешения холста."""
    # телефон, книжная: заслонка с самого начала (во время загрузки)
    p = await new_page(b, "rotate", touch=True, mobile=True, w=360, h=740, dpr=3,
                       legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    await orient(p, 360, 740, False)
    await p.pg.goto(URL + "?test=1&fps=1")
    await p.pg.wait_for_timeout(300)
    r = await rot_state(p)
    load_vis = await p.pg.evaluate("!!document.getElementById('wnb-load')")
    check(r["shown"] and load_vis, f"{p.name}: заслонка видна уже во время загрузки (поверх заставки): «{r['text'][:60]}»")
    st = await p.wait(lambda s: s.get("screen") == "title", "титул под заслонкой", 90)
    await p.pg.wait_for_timeout(1200)
    st = await p.state()
    check(st.get("covered") is True and st.get("paused") is True,
          f"{p.name}: под заслонкой игра на паузе и не рисует (covered={st.get('covered')}, paused={st.get('paused')})")
    await p.shot("1_portrait_cover")
    # касание по заслонке туда, где «начать», — игре не достаётся
    await p.pg.evaluate("""window.__canvasHits = 0; ['touchstart','touchend','pointerdown','mousedown'].forEach(n =>
        document.getElementById('canvas').addEventListener(n, () => window.__canvasHits++, true))""")
    for xy in ((640, 600), (640, 360), (640, 650)):          # где на титуле «начать» и середина
        await p.tap_xy(*xy)
        await p.pg.wait_for_timeout(400)
    st = await p.state()
    hits = await p.pg.evaluate("window.__canvasHits")
    check(st.get("screen") == "title" and hits == 0,
          f"{p.name}: касания по заслонке холсту не достались (событий на холсте {hits}, экран {st.get('screen')})")
    # поворот в альбом
    await orient(p, 740, 360, True)
    r = await rot_state(p)
    st = await p.wait(lambda s: s.get("covered") is False and s.get("paused") is False, "игра снова идёт", 10)
    check(not r["shown"] and bool(st), f"{p.name}: в альбомной ориентации заслонки нет, игра идёт")
    can_fs = await p.pg.evaluate("!!(document.documentElement.requestFullscreen || document.documentElement.webkitRequestFullscreen)")
    if can_fs:
        check(bool(r["full"]) and r["full"][0] != "none", f"{p.name}: кнопка полного экрана у левого края ({r['full']})")
    else:                                                # Safari на iPhone (и WebKit с isMobile): Fullscreen API нет
        check(r["full"] is None, f"{p.name}: нет Fullscreen API (как Safari на iPhone) — кнопки ⛶ нет ({r['full']})")
    await p.pg.wait_for_timeout(2500)
    await p.press("Start", None, 1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "касание «начать» после поворота → мастерская", 10)
    c = await p.canvas()
    res = await p.pg.evaluate("wnbRes.line()")
    check(abs(c[2] - 740) < 2 and abs(c[3] - 360) < 2 and c[4] >= 2000,
          f"{p.name}: холст {c[2]:.0f}×{c[3]:.0f} CSS = окно, {c[4]}×{c[5]} px; {res}")
    await p.pg.wait_for_timeout(1500)
    await p.shot("2_landscape_hub_fps")
    lang = (await rot_state(p))["lang"]
    check(lang == st.get("lang"), f"{p.name}: язык страницы = язык игры ({lang})")
    # обратно в книжную — заслонка снова, игра на паузе
    await orient(p, 360, 740, False)
    st = await p.wait(lambda s: s.get("covered") is True, "снова заслонка", 10)
    check(bool(st) and (await rot_state(p))["shown"], f"{p.name}: снова книжная — снова заслонка")
    p.check_console()
    await p.ctx.close()
    # ?res=720 на телефоне: холст ниже, картинка та же по размеру
    q = await new_page(b, "res", touch=True, mobile=True, w=740, h=360, dpr=3,
                       legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    await orient(q, 740, 360, True)
    await q.boot("&res=720")
    c = await q.canvas()
    check(abs(c[3] - 360) < 2 and abs(c[5] - 720) <= 2, f"{q.name}: ?res=720 — холст {c[4]}×{c[5]} px при окне "
                                                        f"{c[2]:.0f}×{c[3]:.0f} CSS (dpr {c[6]})")
    await q.press("Start", None, 1200)
    st = await q.wait(lambda s: s.get("screen") == "hub", "касание при ?res=720 попадает в кнопку", 10)
    check(bool(st), f"{q.name}: касание при пониженном разрешении попадает куда надо")
    q.check_console()
    await q.ctx.close()
    # планшет, книжная: заслонка с кнопкой «играть так»
    t = await new_page(b, "tablet", touch=True, mobile=True, w=768, h=1024, dpr=2,
                       legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    await orient(t, 768, 1024, False, 2)
    st, _, _ = await t.boot()
    r = await rot_state(t)
    check(r["shown"] and bool(r["anyway"]), f"{t.name}: заслонка с кнопкой «{r['anyway']}»")
    await t.shot("1_portrait_cover")
    box = await t.pg.evaluate("(()=>{const r=document.getElementById('wnb-portrait').getBoundingClientRect();"
                              "return [r.left+r.width/2, r.top+r.height/2]})()")
    await t.pg.touchscreen.tap(box[0], box[1])
    await t.pg.wait_for_timeout(600)
    r = await rot_state(t)
    st = await t.wait(lambda s: s.get("covered") is False, "игра идёт после «играть так»", 10)
    check(not r["shown"] and bool(st), f"{t.name}: «играть так» убрал заслонку, игра идёт")
    check(st.get("touch") is True and st.get("phone") is False,
          f"{t.name}: планшет — касания, но не телефонный режим (touch={st.get('touch')}, phone={st.get('phone')})")
    await t.pg.wait_for_timeout(1500)
    await t.press("Start", None, 1200)
    st = await t.wait(lambda s: s.get("screen") == "hub", "касание «начать» в книжной на планшете", 10)
    check(bool(st), f"{t.name}: в книжной ориентации игра принимает касания")
    await t.shot("2_portrait_hub")
    t.check_console()
    await t.ctx.close()


STALE_JS = """(([k, v]) => { Object.defineProperty(window, k, { configurable: true, get: () => v }); })"""


async def game_rect(p):
    """Прямоугольник игровой картинки 16:9 на странице (CSS px): холст (положение, CSS-размер, буфер) + окно Godot и
    сдвиг/масштаб растяжения из wnbState (win, game); без них — как Godot кладёт 1280×720 с полями в буфер холста."""
    c = await p.canvas()
    st = await p.state()
    W, H = (st.get("win") or [c[4], c[5]])
    g = st.get("game")
    if not g:
        s = min(W / 1280, H / 720)
        g = [(W - 1280 * s) / 2, (H - 720 * s) / 2, 1280 * s, 720 * s]
    kx, ky = c[2] / max(1, c[4]), c[3] / max(1, c[5])
    return [c[0] + g[0] * kx, c[1] + g[1] * ky, g[2] * kx, g[3] * ky], c, st


async def check_fit(p, vw, vh, what):
    """Игра 16:9 целиком в видимом окне vw×vh и занимает его по высоте (окно шире 16:9)."""
    r, c, st = await game_rect(p)
    inside = r[0] >= -1 and r[1] >= -1 and r[0] + r[2] <= vw + 1 and r[1] + r[3] <= vh + 1
    full_h = abs(r[3] - min(vh, vw * 9 / 16)) <= 2
    diag = await p.pg.evaluate("window.wnbView ? wnbView.line() : ''")
    return check(inside and full_h, f"{p.name}: {what}: картинка {r[0]:.0f},{r[1]:.0f} {r[2]:.0f}×{r[3]:.0f} в окне "
                                    f"{vw}×{vh} (холст CSS {c[2]:.0f}×{c[3]:.0f} в {c[0]:.0f},{c[1]:.0f}, буфер "
                                    f"{c[4]}×{c[5]}, Godot {st.get('win')}) {diag}")


async def sc_stale(b):
    """Телефон владельца (Mate 20 Pro, 780×360 CSS, dpr 3): после полного экрана и поворота window.innerHeight
    остался книжным (780) — игра была сдвинута вниз на 170 px. Здесь: открыть в книжной (заслонка), «повернуть» и
    подменить innerHeight = 780; потом обратный случай — innerWidth = 360 с самой загрузки в альбомной."""
    p = await new_page(b, "stale", touch=True, mobile=True, w=360, h=780, dpr=3,
                       legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    await orient(p, 360, 780, False)
    await p.pg.goto(URL + "?test=1&fps=1")
    await p.wait(lambda s: s.get("screen") == "title", "титул под заслонкой", 90)
    await orient(p, 780, 360, True)
    await p.pg.evaluate(STALE_JS, ["innerHeight", 780])
    await p.pg.evaluate("window.dispatchEvent(new Event('resize'))")
    await p.wait(lambda s: s.get("covered") is False, "заслонка снята после поворота", 10)
    await p.pg.wait_for_timeout(2000)
    await p.shot("1_landscape_stale_innerHeight")
    await check_fit(p, 780, 360, "innerHeight остался 780 после поворота")
    await p.press("Start", None, 1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "касание «начать» при старом innerHeight", 10)
    check(bool(st), f"{p.name}: касание «начать» попало (мастерская)")
    await p.pg.wait_for_timeout(1500)
    await p.shot("2_hub")
    await check_fit(p, 780, 360, "мастерская")
    diag = await p.pg.evaluate("(()=>{const d=document.getElementById('wnb-diag');if(!d)return null;"
                               "const r=d.getBoundingClientRect();return [d.textContent, r.top, r.height]})()")
    check(bool(diag) and diag[1] <= 1 and "screen" in diag[0] and "godot" in diag[0],
          f"{p.name}: ?fps=1 — строка размеров страницы у верхнего края: {diag}")
    p.check_console()
    await p.ctx.close()
    # обратный случай: innerWidth = 360 (книжная) с самого начала, окно альбомное
    q = await new_page(b, "stale_w", touch=True, mobile=True, w=780, h=360, dpr=3,
                       legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    await q.ctx.add_init_script("Object.defineProperty(window, 'innerWidth', {configurable: true, get: () => 360});")
    await orient(q, 780, 360, True)
    await q.boot()
    await q.pg.wait_for_timeout(1500)
    await q.shot("1_title_stale_innerWidth")
    await check_fit(q, 780, 360, "innerWidth = 360 при альбомном окне")
    await q.press("Start", None, 1200)
    st = await q.wait(lambda s: s.get("screen") == "hub", "касание «начать» при старом innerWidth", 10)
    check(bool(st), f"{q.name}: касание «начать» попало (мастерская)")
    q.check_console()
    await q.ctx.close()


async def sc_a11y(b):
    """prefers-reduced-motion → «Без анимации»; полный экран из настроек (в headless может не включиться)."""
    p = await new_page(b, "calm", motion="reduce")
    st, _, _ = await p.boot()
    check(st.get("calm") is True, f"{p.name}: prefers-reduced-motion: reduce → «Без анимации»")
    await p.pg.wait_for_timeout(1500)
    st = await p.state()
    check("loop:martin_wave" not in st["frames"]["sets"], f"{p.name}: без анимации петли титула не качаются")
    await p.shot("1_title_calm")
    await p.press("Gear", wait=600)
    await p.press("Tab_graphics", wait=400)
    await p.press("Fullscreen", wait=1200)
    fs = await p.pg.evaluate("!!document.fullscreenElement")
    st = await p.state()
    info(f"{p.name}: полный экран из настроек: document.fullscreenElement={fs}, игра видит {st.get('fullscreen')}")
    check(fs or st.get("fullscreen") is not None, f"{p.name}: кнопка полного экрана не падает")
    if fs:
        await p.pg.wait_for_timeout(800)
        await p.shot("2_fullscreen")
        iw, ih = await p.pg.evaluate("[innerWidth, innerHeight]")   # Firefox без окна: полный экран = его «экран» 1366×768
        await check_fit(p, iw, ih, "полный экран на компьютере")
        await p.press("Fullscreen", wait=800)
    p.check_console()
    await p.ctx.close()
    await kb_order_web(b)
    await calm_priority(b)


async def kb_order_web(b):
    """Обход с клавиатуры в браузере — по списку game.py (A11y.kb_items): в мастерской фокуса клавиатуры ещё нет,
    ↓ — первая карточка, ↑ с неё — заворот на последний пункт («Меню»), Tab — первая группа («Клиенты»), Enter —
    задание; в задании ↓ — первая деталь списка (кружки на коляске в список не входят)."""
    p = await new_page(b, "kb_order", legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    await p.boot()
    await title_ready(p)
    await p.press("Start", wait=1200)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 10)
    await p.pg.wait_for_timeout(600)
    await p.key("ArrowDown", 300)
    st = await p.state()
    check(st.get("kb") == "Card_flat", f"{p.name}: ↓ в мастерской — первая карточка ({st.get('kb')})")
    await p.key("ArrowUp", 300)
    st = await p.state()
    check(st.get("kb") in ("Lang", "Flag", "Gear"), f"{p.name}: ↑ с первого пункта — заворот на последний ({st.get('kb')})")
    await p.key("Tab", 300)
    st = await p.state()
    check(st.get("kb") == "Card_flat", f"{p.name}: Tab с «Меню» — заворот на первую группу, «Клиенты» ({st.get('kb')})")
    act = await p.pg.evaluate("document.activeElement && (document.activeElement.id || document.activeElement.tagName)")
    check(act == "canvas", f"{p.name}: после Tab и стрелок фокус страницы — у холста ({act}), браузер его не увёл")
    # F1 — справка игры (не справка браузера), Esc — закрыть; фокус остаётся у холста, вкладок не прибавилось
    n_pages = len(p.ctx.pages)
    await p.key("F1", 600)
    st = await p.state()
    h1 = st.get("help")
    await p.key("Escape", 500)
    st = await p.state()
    act = await p.pg.evaluate("document.activeElement && (document.activeElement.id || document.activeElement.tagName)")
    check(h1 is True and st.get("help") is False and act == "canvas" and len(p.ctx.pages) == n_pages,
          f"{p.name}: F1 — справка игры ({h1}), Esc закрыл ({st.get('help')}), фокус у холста ({act}), новых вкладок нет")
    await p.key("Enter", 1200)
    st = await p.wait(lambda s: s.get("screen") == "job", "задание по Enter", 10)
    await p.key("ArrowDown", 300)
    st = await p.state()
    check(str(st.get("kb", "")).startswith("Part_"), f"{p.name}: ↓ в задании — первая деталь списка ({st.get('kb')})")
    p.check_console()
    await p.ctx.close()


async def calm_priority(b):
    """«Без анимации»: выбор игрока (calm_set в settings.json) главнее системы — как load_settings в game.py; выбор,
    сделанный в игре, переживает перезагрузку при системном reduce."""
    cases = [("calm_off_set", "reduce", {"a11y": {"calm": False, "calm_set": True}}, False),
             ("calm_on_set", "no-preference", {"a11y": {"calm": True, "calm_set": True}}, True),
             ("calm_unset", "reduce", {"a11y": {"calm": False, "calm_set": False}}, True),
             ("calm_sys_off", "no-preference", {"a11y": {"calm": True}}, False)]
    for name, motion, sets, want in cases:
        p = await new_page(b, name, motion=motion, legacy={"settings.json": sets})
        st, _, _ = await p.boot()
        check(st.get("calm") is want, f"{p.name}: система {motion}, настройки {json.dumps(sets['a11y'])} → "
                                      f"«Без анимации» {st.get('calm')} (ждали {want}, как game.py)")
        if name == "calm_unset":                       # игрок сам выключил «Без анимации» — после перезагрузки так же
            await p.pg.wait_for_timeout(2500)
            await p.press("Gear", wait=900)
            await p.press("Tab_access", wait=400)
            await p.press("Acc_calm", wait=400)
            await p.press("Done", wait=400)
            st = await p.state()
            await p.pg.reload()
            st2 = await p.wait(lambda s: s.get("screen") in ("title", "hub", "intro"), "перезагрузка", 60)
            check(st.get("calm") is False and st2.get("calm") is False,
                  f"{p.name}: игрок выключил «Без анимации» при системном reduce — {st.get('calm')}, после "
                  f"перезагрузки {st2.get('calm')}")
        p.check_console()
        await p.ctx.close()


async def drag_chair(p, secs):
    """Крутить коляску перетаскиванием (мышью — и в мобильном окне) secs секунд: диагноз «с поворотом»."""
    st = await p.state()
    hb = [x for x in st.get("buttons", []) if x[0].startswith("Spot_")]
    cx, cy = (575, 380)
    if hb:
        cx = sum(x[1] + x[3] / 2 for x in hb) / len(hb)
        cy = sum(x[2] + x[4] / 2 for x in hb) / len(hb)
    x0, y0 = await p.at(cx - 60, cy + 40)
    x1, _ = await p.at(cx + 60, cy + 40)
    await p.pg.mouse.move(x0, y0)
    await p.pg.mouse.down()
    t0 = time.time()
    k = 0
    while time.time() - t0 < secs:
        k += 1
        u = (k % 20) / 20
        x = x0 + (x1 - x0) * (u if (k // 20) % 2 == 0 else 1 - u)
        await p.pg.mouse.move(x, y0)
        await p.pg.wait_for_timeout(60)
    await p.pg.mouse.up()


async def measure_phase(p, secs, prof_out=None, key="", during=None):
    """Кадры/с за secs секунд (среднее окон по 1 с без первого), худший кадр; с ?prof=1 — последняя сводка профиля."""
    if during:
        (f, w), _ = await asyncio.gather(measure_fps(p, secs), during(p, secs))
    else:
        f, w = await measure_fps(p, secs)
    if prof_out is not None:
        pr = (await p.state()).get("prof") or {}
        if pr:
            prof_out[key] = pr
    return f, w


async def perf_run(b, label, rate, mobile, query="", prof_out=None):
    """Один проход замера: титул → мастерская → задание flat: диагноз (стоя и крутим коляску), ремонт (инструмент
    в руке у курсора), проезд. Возврат: словарь кадров/с по фазам."""
    p = await new_page(b, "perf", touch=mobile, mobile=mobile, w=740 if mobile else 1280, h=360 if mobile else 720,
                       dpr=3 if mobile else 1, legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    cdp = await p.ctx.new_cdp_session(p.pg)
    await cdp.send("Network.enable")
    await cdp.send("Network.setCacheDisabled", {"cacheDisabled": True})
    await cdp.send("Emulation.setCPUThrottlingRate", {"rate": rate})
    r = {"label": label}
    st, secs, times = await p.boot(query)
    r["t_title"] = (times.get("title", 0) - times.get("start", 0)) / 1000
    await p.wait(lambda s: s["frames"]["sets"].get("loop:barty_wave", [0, 1])[0] == 36, "петли титула", 120, quiet=True)
    r["title"], r["w_title"] = await measure_phase(p, 5, prof_out, "title")
    await p.press("Start", wait=1500)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 30, quiet=True)
    await p.pg.wait_for_timeout(1500)                       # карточки въехали
    r["hub"], r["w_hub"] = await measure_phase(p, 5, prof_out, "hub")
    await p.press("Card_flat", wait=1500)
    await p.wait(lambda s: s.get("screen") == "job", "задание", 30, quiet=True)
    t0 = time.time()
    await p.wait(lambda s: all(v[0] == v[1] for k, v in s["frames"]["sets"].items() if k.startswith("tt:")),
                 "кадры поворота", 120, quiet=True)
    r["t_tt"] = time.time() - t0
    await p.wait(lambda s: s["frames"]["queue"] == 0 and s["frames"]["inflight"] == 0 and s["frames"]["wait"] == 0,
                 "все кадры задания (поворот, волшебство, проезд)", 120, quiet=True)
    r["t_all"] = time.time() - t0
    r["job"], r["w_job"] = await measure_phase(p, 5, prof_out, "diagnose")
    r["drag"], r["w_drag"] = await measure_phase(p, 5, prof_out, "diagnose_drag", drag_chair)
    r["dec"] = (await p.state()).get("frames", {}).get("decode_ms")
    await p.shot(f"{label.replace(' ', '_')}_1_diagnose")
    st = await follow_hints(p, lambda s: s.get("phase") == "repair", 60)
    st = await p.wait(lambda s: s.get("phase") == "repair" and s.get("hint"), "ремонт", 10, quiet=True)
    hint = (st.get("hint") or [""])[0]
    if hint.startswith("Tool_"):
        await p.press(hint, st, 400)                        # инструмент в руке (рисуется у курсора)
        x, y = await p.at(560, 380)
        await p.pg.mouse.move(x, y)
    await p.pg.wait_for_timeout(1200)
    r["repair"], r["w_repair"] = await measure_phase(p, 5, prof_out, "repair")
    await p.shot(f"{label.replace(' ', '_')}_2_repair")
    st = await follow_hints(p, lambda s: s.get("phase") == "test", 120)
    await p.wait(lambda s: all(v[0] == v[1] for k, v in s["frames"]["sets"].items() if k.startswith("loop:ride_")),
                 "петля проезда", 60, quiet=True)
    await p.press("TestDrive", wait=200)
    await p.wait(lambda s: (s.get("ride") or {}).get("riding"), "проезд", 10, quiet=True)
    await p.pg.wait_for_timeout(600)
    r["ride"], r["w_ride"] = await measure_phase(p, 3.2, prof_out, "ride")
    await p.shot(f"{label.replace(' ', '_')}_3_ride")
    await p.ctx.close()
    info(f"{label}: титул {r['t_title']:.1f} с; fps титул {r['title']:.0f}, мастерская {r['hub']:.0f}, диагноз "
         f"{r['job']:.0f} (крутим {r['drag']:.0f}, худший {r['w_drag']:.0f} мс), ремонт {r['repair']:.0f} "
         f"(худший {r['w_repair']:.0f} мс), проезд {r['ride']:.0f} (худший {r['w_ride']:.0f} мс); кадры поворота "
         f"за {r['t_tt']:.1f} с, все кадры задания за {r['t_all']:.1f} с, декодирование {r['dec']} мс/кадр")
    return r


async def sc_perf(b):
    """Замер: загрузка до титула и кадры/с на титуле, в мастерской и в задании (диагноз — стоя и с поворотом коляски,
    ремонт, проезд) — без замедления, с замедлением процессора ×4 и ×6 (CDP Emulation.setCPUThrottlingRate) и в
    мобильном окне (740×360, dpr 3, ×6 — по снимку владельца 19.11 это и есть его телефон: 27 к/с в мастерской).
    WNB_PERF_RES=720,1080 — добавить проходы телефона с ?res=…"""
    if not CHROMIUM:
        return skip_cdp("perf")
    rows = []
    runs = [("desktop x1", 1, False, ""), ("desktop x4", 4, False, ""), ("desktop x6", 6, False, ""),
            ("phone x6", 6, True, "")]
    for v in filter(None, os.environ.get("WNB_PERF_RES", "").split(",")):
        runs.append((f"phone x6 res{v}", 6, True, f"&res={v}"))
    for label, rate, mobile, q in runs:
        rows.append(await perf_run(b, label, rate, mobile, q))
    metrics["perf"] = rows
    check(all(r.get("hub", 0) > 0 and r.get("repair", 0) > 0 for r in rows), "perf: замер кадров/с снят")


async def sc_prof(b):
    """?prof=1 — профилировка (ui/prof.gd): сводки в window.wnbState.prof по фазам на телефоне ×6 (что дороже всего
    в кадре) → godot/tests/web_shots/prof_phone_x6.json и строки в выводе; «[wnb] prof …» в консоли браузера."""
    if not CHROMIUM:
        return skip_cdp("prof")
    prof = {}
    r = await perf_run(b, "prof phone x6", 6, True, "&prof=1", prof)
    check(bool(prof.get("hub")) and bool(prof.get("repair")), f"prof: сводки профиля сняты по фазам ({sorted(prof)})")
    with open(os.path.join(SHOTS, "prof_phone_x6.json"), "w", encoding="utf-8") as f:
        json.dump({"fps": r, "prof": prof}, f, ensure_ascii=False, indent=1)
    for k, pr in prof.items():
        top = ", ".join(f"{x[0]} {x[1]:.2f}" for x in pr.get("draw_top", [])[:6])
        tx = ", ".join(f"{n} {v[0]:.2f}/{v[1]:.0f}" for n, v in pr.get("text", {}).items())
        info(f"prof {k}: кадр {pr.get('frame_ms')} мс — process {pr.get('process_ms')}, draw {pr.get('draw_ms')}, "
             f"render {pr.get('render_cpu_ms')} (gpu {pr.get('render_gpu_ms')}), вызовов рисования "
             f"{pr.get('draw_calls')}, перерисовок {pr.get('redraws')}; узлы: {top}; текст мс/вызовов: {tx}; "
             f"тик {pr.get('tick')}")
    metrics["prof"] = prof


# Экраны и состояния для замера по всем экранам (sc_screens): [ключ, состояние tests/shots.gd (window.wnbStage),
# что делать во время замера, секунд замера]. Состояния — те же, что у снимков --shots (сверка картинки).
SCREENS = [
    ("title", "title", None, 4), ("intro", "intro_2", None, 4), ("hub", "hub", None, 4),
    ("job_loading", "job_joystick_diagnose", "loading", 4),   # кадры коляски качаются и распаковываются (просадки)
    ("job_diag", "job_flat_inspected", None, 4), ("job_repair", "job_flat_repair", None, 4),
    ("mini_pump", "mini_pump", None, 4), ("mini_gap", "mini_gap", None, 4), ("mini_ping", "mini_ping", None, 4),
    ("mini_meter", "mini_meter", None, 4), ("result", "result_lift", None, 4),
    ("seat_lesson1", "seat_lessons", None, 4), ("seat_slump", "seat_lesson_slump", None, 4),
    ("seat_measure", "seat_lesson_measure", None, 4), ("seat_front", "seat_lesson_front", None, 4),
    ("seat_front_norm", "seat_lesson_front_norm", None, 4),
    ("seat_fit", "seat_fit_troll", None, 4), ("seat_fit_drag", "seat_fit_troll", "slider", 4),
    ("seat_fit_front", "seat_fit_dryad", None, 4), ("seat_fit_front_drag", "seat_fit_dryad", "slider", 4),
    ("seat_fit_top", "seat_fit_owl", None, 4),
    ("seat_fit_golem", "seat_fit_golem", None, 4),
    ("seat_quiz", "seat_quiz_q1", None, 4), ("seat_quiz_answer", "seat_quiz_wrong", None, 4),
    ("seat_quiz_myth", "seat_quiz_myth", None, 4), ("seat_quiz_wedge", "seat_quiz_wedge", None, 4),
    ("seat_quiz_pass", "seat_quiz_pass", None, 4),
    ("guild", "guild_open", None, 4), ("tech_ops", "tech_ops", None, 4), ("tech_manual", "tech_manual", None, 4),
    ("tech16", "tech_ops_t_battery", None, 4),
    ("tech_spec", "tech_spec", None, 4), ("tech_mini", "tech_mini", None, 4), ("tech_test", "tech_test", None, 4),
    ("tech_ride", "tech_ride", None, 3), ("tech_result", "tech_result", None, 4),
    ("exam", "exam_ticket", None, 4), ("exam_failed", "exam_failed", None, 4), ("exam_passed", "exam_passed", None, 4),
    ("garage", "garage", None, 4), ("garage_open", "garage_open", None, 4),
    ("ending", "ending", None, 4), ("credits", "credits", None, 4),
    ("settings_sound", "settings_sound", None, 4), ("settings_graphics", "settings_graphics", None, 4),
    ("settings_access", "settings_access", None, 4), ("settings_game", "settings_game", None, 4),
    ("help", "help", None, 4), ("feedback", "feedback_general", None, 4),
    ("share_paste", "share_paste", None, 4), ("share_builder", "share_builder", None, 4),
    ("share_summary", "share_summary", None, 4),
]


async def drag_slider(p, secs, name="Slider_leg"):
    """Двигать ползунок примерки мышью туда-сюда secs секунд (рисунок едет за ползунком)."""
    st = await p.state()
    sl = [x for x in st.get("buttons", []) if x[0] == name] or \
         [x for x in st.get("buttons", []) if x[0].startswith("Slider_")]
    if not sl:
        await p.pg.wait_for_timeout(int(secs * 1000))
        return
    b = sl[0]
    y = b[2] + b[4] / 2
    x0, py = await p.at(b[1] + 25, y)
    x1, _ = await p.at(b[1] + b[3] - 25, y)
    await p.pg.mouse.move(x0, py)
    await p.pg.mouse.down()
    t0 = time.time()
    k = 0
    while time.time() - t0 < secs:
        k += 1
        u = (k % 24) / 24
        await p.pg.mouse.move(x0 + (x1 - x0) * (u if (k // 24) % 2 == 0 else 1 - u), py)
        await p.pg.wait_for_timeout(50)
    await p.pg.mouse.up()


async def measure_win(p, secs, during=None, profs=None):
    """Кадры/с (среднее окон по 1 с без первого) и худший кадр за всё время замера (мс); profs — сюда сводки профиля
    по окнам (с ?prof=1)."""
    fps, worst = [], []

    async def sample():
        t0 = time.time()
        while time.time() - t0 < secs:
            st = await p.state()
            if st.get("fps"):
                fps.append(st["fps"])
                worst.append(st.get("worst_ms", 0))
                if profs is not None and st.get("prof"):
                    profs.append(dict(st["prof"], frames_stats=st.get("frames")))
            await p.pg.wait_for_timeout(1000)
    if during:
        await asyncio.gather(sample(), during(p, secs))
    else:
        await sample()
    f = (sum(fps[1:]) / max(1, len(fps) - 1)) if len(fps) > 1 else (fps[0] if fps else 0)
    return f, max(worst[1:] or worst or [0])


async def screens_run(b, label, rate, mobile, query="", only=None):
    """Один проход по всем экранам: состояние (wnbStage) → дождаться кадров → замер. Возврат: ключ → [к/с, худший мс,
    профиль]."""
    p = await new_page(b, "screens", touch=mobile, mobile=mobile, w=740 if mobile else 1280, h=360 if mobile else 720,
                       dpr=3 if mobile else 1, legacy={"save.json": {"done": [], "tutorial_skipped": True}})
    p.allow.append("ERR_NO_BUFFER_SPACE")   # Windows: сокетам локального сервера не хватило буфера на поток кадров —
    cdp = await p.ctx.new_cdp_session(p.pg)  # игра повторяет загрузку сама (Frames: retry)
    await cdp.send("Emulation.setCPUThrottlingRate", {"rate": rate})
    await p.boot(query)
    await p.wait(lambda s: s["frames"]["sets"].get("loop:barty_wave", [0, 1])[0] == 36, "петли титула", 120, quiet=True)
    out = {}
    for key, stage, act, secs in SCREENS:
        if only and key not in only:
            continue
        await p.pg.evaluate("(n) => window.wnbStage(n)", stage)
        if act == "loading":                              # замер сразу: кадры задания ещё качаются
            await p.pg.wait_for_timeout(300)
            f0 = (await p.state()).get("frames", {}).get("decoded", 0)
            profs = []
            f, w = await measure_win(p, secs + 1, profs=profs)
            st = await p.state()
            pr = max(profs, key=lambda x: x.get("worst_ms", 0)) if profs else {}   # окно с худшим кадром
            pr = dict(pr, decoded=st.get("frames", {}).get("decoded", 0) - f0, windows=[
                [x.get("fps"), x.get("worst_ms"), x.get("frame_ms"), x.get("process_ms"), x.get("draw_ms"),
                 x.get("render_cpu_ms"), (x.get("text") or {}).get("frames")] for x in profs])
            out[key] = [round(f, 1), round(w, 1), pr]
            await p.wait(lambda s: s.get("frames", {}).get("queue", 1) == 0, "кадры", 60, quiet=True)
            continue
        ok = False
        t0 = time.time()
        while time.time() - t0 < 40:
            if await p.pg.evaluate("window.wnbStaged || ''") == stage:
                ok = True
                break
            await p.pg.wait_for_timeout(200)
        if not ok:
            check(False, f"{label}: состояние {stage} не встало")
            continue
        await p.wait(lambda s: s["frames"]["queue"] == 0 and s["frames"]["inflight"] == 0 and s["frames"]["wait"] == 0,
                     "кадры докачались", 30, quiet=True)
        await p.pg.wait_for_timeout(600)
        during = drag_slider if act == "slider" else None
        f, w = await measure_win(p, secs + 1, during)
        pr = (await p.state()).get("prof") or {}
        out[key] = [round(f, 1), round(w, 1), pr]
        if mobile and rate >= 6 and not query:
            await p.shot(f"{label.replace(' ', '_')}_{key}")
    p.check_console()
    await p.ctx.close()
    slow = [f"{k} {v[0]:.0f}" for k, v in out.items() if v[0] < 50]
    info(f"{label}: экранов {len(out)}; ниже 50 к/с: {', '.join(slow) or 'нет'}")
    return out


async def sc_screens(b):
    """Замер кадров/с по ВСЕМ экранам и состояниям (SCREENS; состояния ставит игра — window.wnbStage, ?test=1):
    без замедления, ×6 и «телефон ×6» (740×360, dpr 3); плюс проход телефона ×6 с ?prof=1 — что дороже всего в кадре.
    WNB_SCREENS=ключ,ключ — только эти; WNB_SCREENS_MODES=x1,x6,phone,prof — только эти проходы (phone0 — телефон
    с прежней раскладкой, ?phone=0: сверка скорости телефонного режима).
    Итог — godot/tests/web_shots/screens_perf.json и таблица в конце вывода."""
    if not CHROMIUM:
        return skip_cdp("screens")
    only = [x for x in os.environ.get("WNB_SCREENS", "").split(",") if x]
    modes = [x for x in os.environ.get("WNB_SCREENS_MODES", "x1,x6,phone,prof").split(",") if x]
    runs = {"x1": ("desktop x1", 1, False, ""), "x6": ("desktop x6", 6, False, ""), "phone": ("phone x6", 6, True, ""),
            "prof": ("prof phone x6", 6, True, "&prof=1"),
            "phone0": ("phone x6, phone=0", 6, True, "&phone=0")}    # телефон с прежней раскладкой (сверка скорости)
    res = {}
    for m in modes:
        label, rate, mobile, q = runs[m]
        res[m] = await screens_run(b, label, rate, mobile, q, only)
    with open(os.path.join(SHOTS, "screens_perf.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    metrics["screens"] = res
    check(all(len(v) > 0 for v in res.values()), f"screens: замер по экранам снят ({', '.join(f'{k}: {len(v)}' for k, v in res.items())})")
    for k, (fv, wv, pr) in res.get("prof", {}).items():
        if not pr:
            continue
        top = ", ".join(f"{x[0]} {x[1]:.2f}" for x in pr.get("draw_top", [])[:5])
        info(f"prof {k}: кадр {pr.get('frame_ms')} мс — process {pr.get('process_ms')}, draw {pr.get('draw_ms')}, "
             f"render {pr.get('render_cpu_ms')}, вызовов {pr.get('draw_calls')}, перерисовок {pr.get('redraws')}; {top}")


async def sc_fpshud(b):
    """?fps=1 — плашка и строка «[wnb] fps …» в консоли; в ссылки-задания fps не попадает."""
    p = await new_page(b, "fps")
    await p.pg.goto(URL + "?test=1&fps=1")
    await p.wait(lambda s: s.get("screen") == "title", "титул", 60)
    await p.pg.wait_for_timeout(3800)
    lines = [c for c in p.console if "[wnb] fps" in c]
    check(bool(lines), f"{p.name}: строка в консоли браузера: {lines[-1][:120] if lines else '—'}")
    await p.shot("1_title_fps")
    # «Ссылка с прогрессом» при ?fps=1&test=1: в ссылку параметры замера не попадают, адрес — из сборки (--base-url)
    await p.press("Gear", wait=600)
    await p.press("Tab_game", wait=400)
    await p.press("Share_link", wait=800)
    link = await clip_text(p)
    info_ = json.load(open(os.path.join(build_web.OUT, "build_info.json"), encoding="utf-8"))
    keys = set(urllib.parse.parse_qs(urllib.parse.urlsplit(link).query))
    check(link.startswith(info_["base_url"] + "?load=P.") and keys == {"load"},
          f"{p.name}: ссылка с прогрессом ведёт на сборку и без ?fps/?test (ключи {sorted(keys)}): {link[:70]}…")
    p.check_console()
    await p.ctx.close()


async def feedback_page(b, name, lang, outbox=None, **kw):
    """Страница с перехватом адреса таблицы замечаний: запросы записываются, наружу ничего не уходит (fulfill 200
    или abort — «нет сети»). outbox — очередь pygame-версии в localStorage «wnb:outbox» до запуска."""
    raw = {"save.json": json.dumps({"done": ["flat"], "garage": [["flat", 3]], "tutorial_skipped": True}),
           "settings.json": json.dumps({"lang": lang})}
    if outbox is not None:
        raw["outbox"] = json.dumps(outbox)
    p = await new_page(b, name, legacy_raw=raw, **kw)
    p.fb = []
    p.fb_mode = ["ok"]
    furl = json.load(open(os.path.join(build_web.OUT, "..", "..", "content", "data", "game_consts.json"),
                          encoding="utf-8"))["feedback_url"]
    p.furl = furl

    async def route(r):
        rq = r.request
        p.fb.append({"method": rq.method, "url": rq.url, "headers": await rq.all_headers(), "body": rq.post_data,
                     "mode": p.fb_mode[0]})
        if p.fb_mode[0] == "ok":
            await r.fulfill(status=200, body="ok")
        else:
            await r.abort("internetdisconnected")
    host = urllib.parse.urlsplit(furl).netloc
    await p.ctx.route(lambda u: urllib.parse.urlsplit(u).netloc == host, route)   # раньше общего «наружу — abort»
    return p


async def type_text(p, text):
    """Набор как с физической клавиатуры (русская раскладка — keydown с key «п» и кодом клавиши): keyboard.type
    Playwright вставляет не-латиницу через insertText без нажатий — холст Godot их не видит. Firefox/WebKit: CDP нет,
    а keyboard.press не знает «п» — события keydown/keyup страницы прямо на холст (Godot их принимает так же)."""
    if not CHROMIUM:
        await p.pg.evaluate("""(t) => { const c = document.getElementById('canvas');
            for (const ch of t) { const code = ch === ' ' ? 'Space' : (/\p{L}/u.test(ch) ? 'KeyA' : 'Digit1');
              for (const ty of ['keydown', 'keyup'])
                c.dispatchEvent(new KeyboardEvent(ty, { key: ch, code: code, bubbles: true, cancelable: true })); } }""", text)
        return
    cdp = await p.ctx.new_cdp_session(p.pg)
    for ch in text:
        ev = {"key": ch, "text": ch, "unmodifiedText": ch, "code": "KeyA" if ch.isalpha() else "Digit1"}
        if ch == " ":
            ev.update(code="Space", windowsVirtualKeyCode=32)
        await cdp.send("Input.dispatchKeyEvent", dict(ev, type="keyDown"))
        await cdp.send("Input.dispatchKeyEvent", {"type": "keyUp", "key": ch, "code": ev["code"]})
    await cdp.detach()


async def fb_send(p, stage, reason, text, enter=False):
    """Открыть ⚑ на экране stage, причина reason, напечатать text в поле, «ОТПРАВИТЬ» (или Enter в поле)."""
    await p.pg.evaluate("(n) => { window.wnbStaged = ''; window.wnbStage(n); }", stage)
    t0 = time.time()
    while time.time() - t0 < 30 and await p.pg.evaluate("window.wnbStaged || ''") != stage:
        await p.pg.wait_for_timeout(200)
    await p.pg.wait_for_timeout(800)
    await p.press("Flag", wait=600)
    await p.press("Reason_%d" % reason, wait=200)
    await p.press("Comment", wait=200)
    await type_text(p, text)
    await p.pg.wait_for_timeout(300)
    n0 = len(p.fb)
    if enter:
        await p.key("Enter", 600)
    else:
        await p.press("Send", wait=600)
    t0 = time.time()
    while time.time() - t0 < 8 and len(p.fb) == n0:
        await p.pg.wait_for_timeout(200)
    return p.fb[n0] if len(p.fb) > n0 else None


async def sc_feedback(b):
    """Отправка замечания в браузере ↔ game.py (без настоящей таблицы: адрес перехвачен, ответ — локальный).
    Адрес, метод, заголовок, тело (поля = эталон game.py content/feedback_ref.json, формат = json.dumps: кириллица
    в виде \\uXXXX), RU и EN, обрезка длинного текста (600), Enter в поле — отправка, нет сети — очередь «wnb:outbox» и
    досылка при следующем запуске, недосланное pygame-версией — тоже досылается."""
    ref = json.load(open(os.path.join(build_web.OUT, "..", "..", "content", "feedback_ref.json"), encoding="utf-8"))
    leftover = json.dumps(dict(ref["general_hub"], time="2026-11-01T10:00:00", platform="web", uid="pygame-left"))
    p = await feedback_page(b, "feedback", "ru", outbox=[leftover])
    await p.boot()
    await title_ready(p)
    await p.press("Lang", wait=500)                       # браузер стартует по-английски (как game.py) — русский кнопкой
    t0 = time.time()
    while time.time() - t0 < 10 and not p.fb:
        await p.pg.wait_for_timeout(200)
    await p.pg.wait_for_timeout(800)
    q = await p.pg.evaluate("localStorage.getItem('wnb:outbox')")
    check(len(p.fb) == 1 and p.fb[0]["body"] == leftover and q == "[]",
          f"{p.name}: недосланное pygame-версией ушло при запуске тем же телом, очередь пуста ({len(p.fb)} запр., {q})")

    def same(p, r, key, what):
        if not check(r is not None, f"{p.name}: {what}: запрос ушёл"):
            return {}
        body = r["body"] or ""
        d = json.loads(body)
        exp = {k: v for k, v in ref[key].items() if not k.startswith("_")}
        diff = {k: (v, d.get(k)) for k, v in exp.items() if d.get(k) != v}
        check(r["url"] == p.furl and r["method"] == "POST" and r["headers"].get("content-type") == "text/plain",
              f"{p.name}: {what}: адрес = FEEDBACK_URL game.py, POST, Content-Type {r['headers'].get('content-type')}")
        check(not diff and d.get("platform") == "godot-web" and d.get("uid") and d.get("time"),
              f"{p.name}: {what}: поля = game.py ({len(exp)}), platform {d.get('platform')}"
              + (f" — РАЗНИЦА {json.dumps(diff, ensure_ascii=False)[:300]}" if diff else ""))
        check(body.isascii() and body == json.dumps(d),
              f"{p.name}: {what}: тело как json.dumps game.py (ASCII, «, »/«: »; {len(body)} байт, снимок "
              f"{len(d.get('screenshot_jpg_b64', '')) // 1024} КБ)")
        return d

    r = await fb_send(p, "hub", 1, ref["general_hub"]["comment"])
    same(p, r, "general_hub", "⚑ мастерская RU")
    await p.shot("1_after_send")
    long = ("Длинный текст ёжика — " * 40)[:650]
    r = await fb_send(p, "hub", 1, long, enter=True)
    d = json.loads(r["body"]) if r else {}
    check(d.get("comment") == long[:600].strip(), f"{p.name}: Enter в поле отправляет; длинный текст обрезан как в "
                                                  f"game.py: {len(d.get('comment', ''))} знаков из {len(long)}")
    p.fb_mode[0] = "abort"
    p.allow += ["ERR_INTERNET_DISCONNECTED"]              # ожидаемо: «нет сети» для запроса в таблицу
    r = await fb_send(p, "hub", 0, "нет сети")
    await p.pg.wait_for_timeout(800)
    q = json.loads(await p.pg.evaluate("localStorage.getItem('wnb:outbox') || '[]'"))
    check(r is not None and q == [r["body"]], f"{p.name}: нет сети — замечание осталось в очереди wnb:outbox ({len(q)})")
    st = await p.state()
    check(bool(st.get("screen")), f"{p.name}: игра живёт после обрыва ({st.get('screen')}, тост «{st.get('toast')}»)")
    p.fb_mode[0] = "ok"
    n0 = len(p.fb)
    await p.pg.reload()
    await p.wait(lambda s: s.get("screen") in ("title", "hub"), "перезагрузка", 60)
    t0 = time.time()
    while time.time() - t0 < 10 and len(p.fb) == n0:
        await p.pg.wait_for_timeout(200)
    await p.pg.wait_for_timeout(800)
    q2 = await p.pg.evaluate("localStorage.getItem('wnb:outbox')")
    check(len(p.fb) == n0 + 1 and r is not None and p.fb[-1]["body"] == r["body"] and q2 == "[]",
          f"{p.name}: следующий запуск дослал то же тело, очередь пуста ({len(p.fb) - n0} запр., {q2})")
    p.check_console()
    await p.ctx.close()
    e = await feedback_page(b, "feedback_en", "en")
    await e.boot()
    r = await fb_send(e, "garage", 3, ref["general_garage_en"]["comment"])
    same(e, r, "general_garage_en", "⚑ гараж EN")
    e.check_console()
    await e.ctx.close()
    await feedback_phone(b, ref)


SENT_WORDS = ("Results sent to the spreadsheet.", "Итог отправлен в таблицу.")
UNSENT_WORDS = ("Not sent — no connection.", "Не отправилось — нет связи.")


async def fb_route(p):
    """Перехват адреса таблицы на странице p (наружу — ничего): p.fb — запросы по порядку; p.fb_mode[0] — что ответить:
    "ok" (200), "abort" (нет сети), "hang" (держать без ответа, пока не p.fb_go.set(), потом 200)."""
    furl = json.load(open(os.path.join(build_web.OUT, "..", "..", "content", "data", "game_consts.json"),
                          encoding="utf-8"))["feedback_url"]
    p.fb, p.fb_mode, p.furl, p.fb_go = [], ["ok"], furl, asyncio.Event()

    async def route(r):
        rq = r.request
        mode = p.fb_mode[0]
        p.fb.append({"method": rq.method, "url": rq.url, "body": rq.post_data, "mode": mode})
        try:
            if mode == "hang":
                await p.fb_go.wait()
                mode = "ok"
            if mode == "ok":
                await r.fulfill(status=200, body="ok")
            else:
                await r.abort("internetdisconnected")
        except Exception:
            pass                                          # страница уже закрыта
    host = urllib.parse.urlsplit(furl).netloc
    await p.ctx.route(lambda u: urllib.parse.urlsplit(u).netloc == host, route)   # раньше общего «наружу — abort»


async def wait_toast(p, words, secs):
    """Дождаться плашки с одним из слов: (состояние, через сколько секунд) или ({}, secs)."""
    t0 = time.time()
    while time.time() - t0 < secs:
        st = await p.state()
        if any(w in st.get("toast", "") for w in words):
            return st, time.time() - t0
        await p.pg.wait_for_timeout(150)
    return {}, secs


async def toast_gone(p, secs=12):
    """Дождаться, пока плашка погаснет (живёт max(заданное, 2,5 + 0,07 с на знак) — «Не отправилось…» около 6 с):
    следующая плашка с тем же текстом будет заведомо новой."""
    await p.wait(lambda s: not s.get("toast"), "плашка погасла", secs, quiet=True)


async def assign_summary(p, ru=False):
    """Задание учителя из одного пункта (flat) по ссылке → пройдено → открыто окно итога задания."""
    await p.boot("&jobs=flat&from=" + urllib.parse.quote("Анна"))
    await p.wait(lambda s: bool(s.get("assign")), "задание из ссылки", 20)
    await title_ready(p)
    if ru:
        await p.press("Lang", wait=500)                   # браузер стартует по-английски — русский кнопкой
    await p.press("Start", wait=1200)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 15)
    await job_to_hub(p, "flat")
    await p.wait(lambda s: s.get("share_dlg") == "summary", "окно итога задания", 15)
    await p.pg.wait_for_timeout(900)                      # окно встало на место
    return await p.state()


def _has(st, words):
    return any(w in st.get("toast", "") for w in words)


async def sc_sendresult(b):
    """Внешняя проверка 12.12 (J5): «ОТПРАВИТЬ В ТАБЛИЦУ» в итоге задания учителя — сообщение по настоящему исходу.
    Раньше «Итог отправлен в таблицу.» и «УЖЕ ОТПРАВЛЕНО» появлялись сразу после нажатия, даже без сети.
    1) Нет сети: «Не отправилось…», итог не помечен отправленным, запрос ждёт в очереди страницы; сеть вернулась —
       повторное нажатие шлёт ТО ЖЕ тело (байт в байт: таблица повторы не отсеивает), «Итог отправлен…», очередь
       пуста; «УЖЕ ОТПРАВЛЕНО» ничего не шлёт; после перезагрузки — по-прежнему отправлено, нового запроса нет.
    2) Сервер молчит: пока идёт отправка, второе нажатие ничего не шлёт; через ~12 с — «Не отправилось…»; повторное
       нажатие при ещё не завершённом запросе нового не создаёт; ответ пришёл — «Итог отправлен…».
    3) Хранилище закрыто и сети нет (ровно случай находки — в очереди ничего не остаётся): «Не отправилось…»; повтор
       тем же телом, сервер молчит дольше 12 с, а потом отвечает — итог помечается отправленным сам, без нажатий.
    4) Итог изменился между попытками (окно итога открывается и до конца задания: сделан 1 пункт из 2, отправка не
       удалась, потом задание доделано): уходит НОВЫЙ итог с обоими пунктами, а не прежний неполный; прежний убран
       из очереди страницы.
    5) Аудит 22.12 (S2): неполный итог ушёл УСПЕШНО, потом доделан ещё пункт — пометка «отправлено» снимается, полный
       итог уходит новым запросом (раньше кнопка гасла навсегда).
    В настоящую таблицу ничего не уходит: адрес перехвачен (fb_route)."""
    p = await new_page(b, "send_fail", legacy=SKIP_SEED)
    await fb_route(p)
    p.allow += ["ERR_INTERNET_DISCONNECTED"]              # ожидаемо: «нет сети» для запроса в таблицу
    st = await assign_summary(p, ru=True)
    names = [x[0] for x in st.get("buttons", [])]
    check("Btn_send" in names and st.get("assign_sent") is False and st.get("assign_sending") is False and not p.fb,
          f"{p.name}: окно итога с кнопкой отправки; до нажатия — не отправлено ({st.get('assign_sent')}), отправка "
          f"не идёт ({st.get('assign_sending')}), запросов {len(p.fb)}")
    p.fb_mode[0] = "abort"
    await p.press("Btn_send", wait=100)
    st, dt = await wait_toast(p, UNSENT_WORDS + SENT_WORDS, 8)
    s = st or await p.state()
    check(len(p.fb) == 1 and _has(s, UNSENT_WORDS) and s.get("assign_sent") is False,
          f"{p.name}: сети нет — «{s.get('toast', '')[:52]}» (через {dt:.1f} с), итог не помечен отправленным "
          f"({s.get('assign_sent')}), запросов {len(p.fb)}")
    try:
        d = json.loads(p.fb[0]["body"]) if p.fb else {}
    except Exception:
        d = {}
    check(p.fb and p.fb[0]["url"] == p.furl and p.fb[0]["method"] == "POST" and d.get("type") == "result"
          and d.get("kind") == "result" and bool(d.get("uid")) and bool(d.get("assignment")) and d.get("from") == "Анна"
          and d.get("platform") == "godot-web" and "flat" in (d.get("jobs") or {}),
          f"{p.name}: запрос — итог задания в таблицу учителя (тип {d.get('type')}, задание {d.get('assignment')}, от "
          f"«{d.get('from')}», пункты {list((d.get('jobs') or {}).keys())}, uid {'есть' if d.get('uid') else 'НЕТ'})")
    await p.pg.wait_for_timeout(500)
    s = await p.state()
    q = json.loads(await p.pg.evaluate("localStorage.getItem('wnb:outbox') || '[]'"))
    check(s.get("assign_sending") is False and len(p.fb) == 1 and q == [p.fb[0]["body"]],
          f"{p.name}: отправка закончена ({s.get('assign_sending')}), неотправленный итог ждёт в очереди страницы "
          f"({len(q)} — дошлётся при следующем запуске)")
    await p.shot("1_unsent")
    p.fb_mode[0] = "ok"
    await toast_gone(p)                                   # прежняя плашка погасла — следующая будет новой
    await p.press("Btn_send", wait=100)
    st, dt = await wait_toast(p, SENT_WORDS + UNSENT_WORDS, 8)
    s = st or await p.state()
    same = len(p.fb) == 2 and p.fb[1]["body"] == p.fb[0]["body"]
    check(same and _has(s, SENT_WORDS),
          f"{p.name}: сеть вернулась — повторное нажатие: «{s.get('toast', '')[:40]}» (через {dt:.1f} с), запросов "
          f"{len(p.fb)}, тело то же байт в байт: {same}")
    await p.pg.wait_for_timeout(700)
    s = await p.state()
    q = await p.pg.evaluate("localStorage.getItem('wnb:outbox') || '[]'")
    check(s.get("assign_sent") is True and s.get("assign_sending") is False and q == "[]",
          f"{p.name}: итог помечен отправленным ({s.get('assign_sent')}), очередь страницы пуста ({q[:40]})")
    await p.shot("2_sent")
    n = len(p.fb)
    await p.press("Btn_send", wait=900)                   # «УЖЕ ОТПРАВЛЕНО» — нажатие ничего не шлёт
    check(len(p.fb) == n, f"{p.name}: «УЖЕ ОТПРАВЛЕНО» — нажатие ничего не шлёт (запросов {len(p.fb)})")
    await p.pg.reload()
    await p.wait(lambda s: s.get("screen") in ("title", "hub"), "перезагрузка", 60)
    await p.pg.wait_for_timeout(3000)
    s = await p.state()
    check(s.get("assign_sent") is True and len(p.fb) == n,
          f"{p.name}: после перезагрузки итог по-прежнему отправлен ({s.get('assign_sent')}), новых запросов нет "
          f"({len(p.fb) - n})")
    p.check_console()
    await p.ctx.close()

    h = await new_page(b, "send_hang", legacy=SKIP_SEED)
    await fb_route(h)
    await assign_summary(h)
    h.fb_mode[0] = "hang"
    t0 = time.time()
    await h.press("Btn_send", wait=800)
    s1 = await h.state()
    await h.press("Btn_send", wait=800)                   # идёт отправка — второе нажатие ничего не шлёт
    s2 = await h.state()
    check(len(h.fb) == 1 and s1.get("assign_sending") is True and s2.get("assign_sending") is True
          and s2.get("assign_sent") is False and not _has(s2, SENT_WORDS + UNSENT_WORDS),
          f"{h.name}: сервер молчит — идёт отправка ({s1.get('assign_sending')}, {s2.get('assign_sending')}), второе "
          f"нажатие ничего не шлёт (запросов {len(h.fb)}), сообщений об исходе пока нет («{s2.get('toast', '')[:30]}»)")
    await h.shot("1_sending")
    st, _ = await wait_toast(h, UNSENT_WORDS + SENT_WORDS, 22)
    dt = time.time() - t0
    s = st or await h.state()
    check(_has(s, UNSENT_WORDS) and 9.0 <= dt <= 17.0 and s.get("assign_sent") is False,
          f"{h.name}: ответа нет — через {dt:.1f} с (ждали около 12) «{s.get('toast', '')[:40]}», итог не помечен "
          f"отправленным ({s.get('assign_sent')})")
    await h.pg.wait_for_timeout(500)
    s = await h.state()
    check(s.get("assign_sending") is False, f"{h.name}: кнопка снова доступна — отправка не идёт ({s.get('assign_sending')})")
    await h.shot("2_no_answer")
    await h.press("Btn_send", wait=800)                   # прежний запрос ещё висит — новый не создаётся
    s = await h.state()
    check(len(h.fb) == 1 and s.get("assign_sending") is True,
          f"{h.name}: повторное нажатие при незавершённом запросе — нового запроса нет ({len(h.fb)}), снова ждём "
          f"исхода ({s.get('assign_sending')})")
    h.fb_go.set()                                         # сервер наконец ответил
    st, dt = await wait_toast(h, SENT_WORDS, 8)
    await h.pg.wait_for_timeout(500)
    s = await h.state()
    check(bool(st) and s.get("assign_sent") is True and s.get("assign_sending") is False and len(h.fb) == 1,
          f"{h.name}: ответ пришёл — «{st.get('toast', '')[:40]}» (через {dt:.1f} с), отправлено: {s.get('assign_sent')}, "
          f"запросов всего {len(h.fb)}")
    await h.shot("3_answered")
    h.check_console()
    await h.ctx.close()

    n = await new_page(b, "send_nostore")
    await n.ctx.add_init_script(NOSTORE_JS)
    await fb_route(n)
    n.allow += ["SecurityError", "insecure", "IndexedDB", "не записан", "at: push_warning", "denied",
                "ERR_INTERNET_DISCONNECTED"]
    await assign_summary(n)
    n.fb_mode[0] = "abort"
    await n.press("Btn_send", wait=100)
    st, dt = await wait_toast(n, UNSENT_WORDS + SENT_WORDS, 8)
    s = st or await n.state()
    check(len(n.fb) == 1 and _has(s, UNSENT_WORDS) and s.get("assign_sent") is False,
          f"{n.name}: хранилище закрыто и сети нет — «{s.get('toast', '')[:52]}» (через {dt:.1f} с), итог не помечен "
          f"отправленным ({s.get('assign_sent')}); раньше здесь было «Итог отправлен», а итог пропадал")
    await n.shot("1_unsent")
    n.fb_mode[0] = "hang"
    await toast_gone(n)
    t0 = time.time()
    await n.press("Btn_send", wait=100)
    st, _ = await wait_toast(n, UNSENT_WORDS + SENT_WORDS, 22)
    dt = time.time() - t0
    s = st or await n.state()
    same = len(n.fb) == 2 and n.fb[1]["body"] == n.fb[0]["body"]
    check(same and _has(s, UNSENT_WORDS) and 9.0 <= dt <= 17.0,
          f"{n.name}: повтор тем же телом ({same}, запросов {len(n.fb)}), сервер молчит — через {dt:.1f} с "
          f"«{s.get('toast', '')[:40]}»")
    await toast_gone(n)                                   # плашка погасла; игрок больше ничего не нажимает
    n.fb_go.set()                                         # ответ всё-таки пришёл — с опозданием
    st, dt = await wait_toast(n, SENT_WORDS, 8)
    await n.pg.wait_for_timeout(500)
    s = await n.state()
    check(bool(st) and s.get("assign_sent") is True and s.get("assign_sending") is False and len(n.fb) == 2,
          f"{n.name}: поздний ответ — итог помечен отправленным сам («{st.get('toast', '')[:40]}», через {dt:.1f} с; "
          f"отправлено: {s.get('assign_sent')}, запросов всего {len(n.fb)})")
    await n.shot("2_late_answer")
    n.check_console()
    await n.ctx.close()

    c = await new_page(b, "send_changed", legacy=SKIP_SEED)
    await fb_route(c)
    c.allow += ["ERR_INTERNET_DISCONNECTED"]
    await c.boot("&jobs=flat,caster&from=" + urllib.parse.quote("Анна"))
    await c.wait(lambda s: bool(s.get("assign")), "задание из ссылки", 20)
    await title_ready(c)
    await c.press("Lang", wait=500)
    await c.press("Start", wait=1200)
    await c.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 15)
    await job_to_hub(c, "flat")
    await c.pg.wait_for_timeout(900)
    await c.press("Summary", wait=900)                    # «ИТОГ ЗАДАНИЯ — что уже сделано»: окно итога до конца задания
    await c.wait(lambda s: s.get("share_dlg") == "summary", "окно итога до конца задания", 10)
    await c.pg.wait_for_timeout(600)
    c.fb_mode[0] = "abort"
    await c.press("Btn_send", wait=100)
    st, dt = await wait_toast(c, UNSENT_WORDS + SENT_WORDS, 8)
    s = st or await c.state()
    await c.pg.wait_for_timeout(500)
    q = json.loads(await c.pg.evaluate("localStorage.getItem('wnb:outbox') || '[]'"))
    d1 = json.loads(c.fb[0]["body"]) if c.fb else {}
    part = bool((d1.get("jobs") or {}).get("flat", {}).get("done")) and not (d1.get("jobs") or {}).get("caster", {}).get("done")
    check(len(c.fb) == 1 and _has(s, UNSENT_WORDS) and part and q == [c.fb[0]["body"]],
          f"{c.name}: сделан 1 пункт из 2, сети нет — «{s.get('toast', '')[:40]}», в запросе неполный итог ({part}), он "
          f"ждёт в очереди ({len(q)})")
    await c.shot("1_partial_unsent")
    await c.press("Btn_close", wait=700)
    await job_to_hub(c, "caster")
    await c.wait(lambda s: s.get("share_dlg") == "summary", "окно итога после второго пункта", 15)
    await c.pg.wait_for_timeout(900)
    c.fb_mode[0] = "ok"
    await c.press("Btn_send", wait=100)
    st, dt = await wait_toast(c, SENT_WORDS + UNSENT_WORDS, 8)
    s = st or await c.state()
    await c.pg.wait_for_timeout(700)
    d2 = json.loads(c.fb[1]["body"]) if len(c.fb) > 1 else {}
    full = all((d2.get("jobs") or {}).get(k, {}).get("done") for k in ("flat", "caster"))
    check(len(c.fb) == 2 and _has(s, SENT_WORDS) and full and d2.get("uid") and d2.get("uid") != d1.get("uid"),
          f"{c.name}: задание доделано, сеть есть — «{s.get('toast', '')[:40]}», ушёл НОВЫЙ итог с обоими пунктами "
          f"({full}), а не прежний неполный (uid другой: {d2.get('uid') != d1.get('uid')}); запросов {len(c.fb)}")
    s = await c.state()
    q = await c.pg.evaluate("localStorage.getItem('wnb:outbox') || '[]'")
    check(s.get("assign_sent") is True and q == "[]",
          f"{c.name}: итог помечен отправленным ({s.get('assign_sent')}); прежний неполный итог убран из очереди "
          f"страницы — позже сам не уйдёт ({q[:60]})")
    await c.shot("2_full_sent")
    c.check_console()
    await c.ctx.close()

    # 5) аудит 22.12 (S2): неполный итог ушёл УСПЕШНО → доделан ещё пункт → пометка «отправлено» снята, полный итог
    #    уходит новым запросом (раньше кнопка гасла навсегда и у учителя оставалось «1 из 2»)
    g = await new_page(b, "send_partial", legacy=SKIP_SEED)
    await fb_route(g)
    await g.boot("&jobs=flat,caster&from=" + urllib.parse.quote("Анна"))
    await g.wait(lambda s: bool(s.get("assign")), "задание из ссылки", 20)
    await title_ready(g)
    await g.press("Start", wait=1200)
    await g.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 15)
    await job_to_hub(g, "flat")
    await g.pg.wait_for_timeout(900)
    await g.press("Summary", wait=900)                    # «ИТОГ ЗАДАНИЯ — что уже сделано»
    await g.wait(lambda s: s.get("share_dlg") == "summary", "окно итога до конца задания", 10)
    await g.pg.wait_for_timeout(600)
    await g.press("Btn_send", wait=100)
    st, dt = await wait_toast(g, SENT_WORDS + UNSENT_WORDS, 8)
    await g.pg.wait_for_timeout(700)
    s = await g.state()
    d1 = json.loads(g.fb[0]["body"]) if g.fb else {}
    part = bool((d1.get("jobs") or {}).get("flat", {}).get("done")) and not (d1.get("jobs") or {}).get("caster", {}).get("done")
    check(len(g.fb) == 1 and _has(st, SENT_WORDS) and part and s.get("assign_sent") is True,
          f"{g.name}: сделан 1 пункт из 2 — неполный итог ушёл ({part}) и помечен отправленным ({s.get('assign_sent')}), "
          f"запросов {len(g.fb)}")
    await g.press("Btn_send", wait=900)                   # итог тот же — «УЖЕ ОТПРАВЛЕНО»
    check(len(g.fb) == 1, f"{g.name}: пока итог тот же, нажатие ничего не шлёт (запросов {len(g.fb)})")
    await g.press("Btn_close", wait=700)
    await job_to_hub(g, "caster")
    await g.wait(lambda s: s.get("share_dlg") == "summary", "окно итога после второго пункта", 15)
    await g.pg.wait_for_timeout(900)
    s = await g.state()
    check(s.get("assign_sent") is False,
          f"{g.name}: доделан второй пункт — пометка «отправлено» снята ({s.get('assign_sent')}): полный итог можно отправить")
    await g.shot("1_can_send_again")
    await toast_gone(g)
    await g.press("Btn_send", wait=100)
    st, dt = await wait_toast(g, SENT_WORDS + UNSENT_WORDS, 8)
    await g.pg.wait_for_timeout(700)
    s = await g.state()
    d2 = json.loads(g.fb[1]["body"]) if len(g.fb) > 1 else {}
    full = all((d2.get("jobs") or {}).get(k, {}).get("done") for k in ("flat", "caster"))
    check(len(g.fb) == 2 and _has(st, SENT_WORDS) and full and bool(d2.get("uid")) and d2.get("uid") != d1.get("uid")
          and s.get("assign_sent") is True,
          f"{g.name}: полный итог ушёл новым запросом (оба пункта: {full}, uid другой: {d2.get('uid') != d1.get('uid')}) "
          f"и помечен отправленным ({s.get('assign_sent')}); запросов {len(g.fb)}")
    await g.pg.reload()
    await g.wait(lambda s: s.get("screen") in ("title", "hub"), "перезагрузка", 60)
    await g.pg.wait_for_timeout(3000)
    s = await g.state()
    check(s.get("assign_sent") is True and len(g.fb) == 2,
          f"{g.name}: после перезагрузки итог по-прежнему отправлен ({s.get('assign_sent')}), новых запросов нет "
          f"({len(g.fb) - 2})")
    g.check_console()
    await g.ctx.close()


# ---------------- «Вернуть прежний прогресс» (аудит 22.12, S1 и S4) ----------------

RESTORE_FIVE = ["bearing", "brake", "caster", "flat", "spokes"]
RESTORED_WORDS = ("Your previous progress is back.", "Прежний прогресс возвращён.")
CONFIRM_WAIT = 1000                                        # мс: дольше защиты «ДА» (0,7 с) в вопросах о замене прогресса
RESTORE_LS = """(() => { const g = k => { try { return JSON.parse(localStorage.getItem(k) || 'null'); } catch (e) { return 'битый'; } };
    const d = x => (x && x.done) ? x.done.slice().sort() : x;
    return [d(g('wnb-godot:save.json')), d(g('wnb-godot:save.bak.json')), localStorage.getItem('wnb-godot:save.bak.sig') || ''];
})()"""


def godot_seed(save, bak=None):
    """Сохранение (и копия прежнего прогресса) Godot-версии — ключами localStorage до запуска игры, раз на вкладку."""
    js = f"localStorage.setItem('wnb-godot:save.json', {json.dumps(json.dumps(save))});"
    if bak is not None:
        js += f"localStorage.setItem('wnb-godot:save.bak.json', {json.dumps(json.dumps(bak))});"
    return "if (!sessionStorage.getItem('wnb-test-godot-seeded')) {" + js + "sessionStorage.setItem('wnb-test-godot-seeded', '1');}"


def progress_save(ids, skipped=True):
    return {"done": sorted(ids), "garage": [[j, 3] for j in ids], "exam_passed": False, "seat_done": [],
            "seat_quiz_ok": False, "tutorial_skipped": skipped, "ending_seen": False}


async def game_tab(p):
    """Настройки → вкладка «Игра» (из мастерской или с титула)."""
    await p.press("Gear", wait=900)
    if not (await p.state()).get("settings"):
        await p.press("Gear", wait=900)
    await p.press("Tab_game", wait=600)


async def restore_ask(p):
    """«Вернуть прежний прогресс» → открыт вопрос. Состояние игры с вопросом (или {} — вопроса нет)."""
    await game_tab(p)
    await p.press("Share_restore", wait=700)
    st = await p.wait(lambda s: s.get("share_dlg") == "confirm", "вопрос перед возвратом прогресса", 10)
    await p.pg.wait_for_timeout(CONFIRM_WAIT)             # «ДА» вопроса молчит первые 0,7 с (защита от двойного нажатия)
    return st


async def restore_yes(p):
    await p.press("Btn_yes", wait=1200)
    await p.wait(lambda s: s.get("share_dlg") == "" and not s.get("settings"), "возврат выполнен, окна закрыты", 10)
    await p.pg.wait_for_timeout(400)
    return await p.state(), await p.pg.evaluate(RESTORE_LS)


async def sc_restore(b):
    """Аудит 22.12 (S1, S4): «Вернуть прежний прогресс» в настоящем браузере (localStorage).
    1) Сценарий аудита: сейчас 5 ремонтов, в копии — пустой прогресс (когда-то прогресс перенесли кодом на новое
       устройство). Кнопка открывает вопрос и ничего не меняет; «НЕТ» и Esc — всё как было; «ДА» — обмен: в игре
       прежний прогресс, нынешний — в копии, кнопка осталась; второй раз «ДА» — все 5 на месте; перезагрузка страницы —
       то же. Раньше кнопка срабатывала сразу, копия удалялась, а нынешний прогресс пропадал.
    2) Телефон, английский: вопрос и обмен.
    3) Свой прогресс → код другого прогресса вставлен ДВАЖДЫ → в копии по-прежнему свой, возврат отдаёт свой (раньше
       вторая вставка затирала копию своего прогресса).
    Плюс двойное нажатие: два щелчка в левую часть «Сбросить прогресс» (компьютер) и два касания в правый нижний край
    «Вернуть прежний прогресс» (телефон) не проходят сквозь вопрос — «ДА» молчит первые 0,7 с после его появления."""
    empty = progress_save([], skipped=False)
    p = await new_page(b, "restore")
    await p.ctx.add_init_script(godot_seed(progress_save(RESTORE_FIVE), empty))
    await p.boot()
    await title_ready(p)
    await p.press("Lang", wait=500)                       # браузер стартует по-английски — русский кнопкой
    await p.press("Start", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    ls = await p.pg.evaluate(RESTORE_LS)
    check(sorted(st.get("done", [])) == RESTORE_FIVE and ls[1] == [],
          f"{p.name}: исходное — в игре 5 ремонтов ({len(st.get('done', []))}), в копии пустой прогресс ({ls[1]})")
    # двойной щелчок по левой части «СБРОСИТЬ ПРОГРЕСС»: «ДА, СБРОСИТЬ» появляется под курсором — срабатывать не должна
    # (раньше второй щелчок стирал прогресс без возврата)
    await game_tab(p)
    st = await p.state()
    r = next((x for x in st.get("buttons", []) if x[0] == "Reset"), None)
    if check(r is not None, f"{p.name}: кнопка «Сбросить прогресс» на вкладке «Игра» ({r})"):
        x, y = r[1] + r[3] * 0.15, r[2] + r[4] * 0.5
        await p.tap_xy(x, y)
        await p.pg.wait_for_timeout(130)
        await p.tap_xy(x, y)
        await p.pg.wait_for_timeout(900)
        st = await p.state()
        names = [x_[0] for x_ in st.get("buttons", [])]
        ls = await p.pg.evaluate(RESTORE_LS)
        check(sorted(st.get("done", [])) == RESTORE_FIVE and ls[0] == RESTORE_FIVE and st.get("screen") == "hub"
              and "ResetYes" in names,
              f"{p.name}: двойной щелчок по «Сбросить прогресс» — прогресс цел ({len(st.get('done', []))} в игре, "
              f"{ls[0]} в хранилище), вопрос на экране ({'ResetYes' in names}), экран {st.get('screen')}")
        await p.shot("0_reset_question")
        if "ResetNo" in names:
            await p.press("ResetNo", wait=600)
    if (await p.state()).get("settings"):
        await p.key("Escape", 600)
    st = await restore_ask(p)
    ls = await p.pg.evaluate(RESTORE_LS)
    check(st.get("share_dlg") == "confirm" and sorted(st.get("done", [])) == RESTORE_FIVE and ls[0] == RESTORE_FIVE
          and ls[1] == [],
          f"{p.name}: одно нажатие — открыт вопрос («{st.get('share_dlg')}»), прогресс и копия не тронуты (в игре "
          f"{len(st.get('done', []))}, копия {ls[1]})")
    info(f"{p.name}: озвучка вопроса: «{(st.get('speech') or '')[:230]}»")
    await p.shot("1_confirm")
    await p.press("Btn_no", wait=700)
    st = await p.state()
    ls = await p.pg.evaluate(RESTORE_LS)
    check(st.get("share_dlg") == "" and st.get("settings") is True and sorted(st.get("done", [])) == RESTORE_FIVE
          and ls[0] == RESTORE_FIVE and ls[1] == [],
          f"{p.name}: «НЕТ» — вопрос закрыт, настройки открыты ({st.get('settings')}), ничего не изменилось; фокус "
          f"клавиатуры — {st.get('kb')}")
    await p.press("Share_restore", wait=700)
    await p.wait(lambda s: s.get("share_dlg") == "confirm", "вопрос (второй раз)", 10)
    await p.key("Escape", 700)
    st = await p.state()
    ls = await p.pg.evaluate(RESTORE_LS)
    check(st.get("share_dlg") == "" and st.get("settings") is True and sorted(st.get("done", [])) == RESTORE_FIVE
          and ls[1] == [], f"{p.name}: Esc — вопрос закрыт, настройки открыты, ничего не изменилось")
    await p.press("Share_restore", wait=700)
    await p.wait(lambda s: s.get("share_dlg") == "confirm", "вопрос (третий раз)", 10)
    st, ls = await restore_yes(p)
    check(st.get("done") == [] and ls[0] == [] and ls[1] == RESTORE_FIVE,
          f"{p.name}: «ДА» — обмен: в игре прежний (пустой) прогресс ({st.get('done')}), нынешние 5 ремонтов — в копии "
          f"({ls[1]})")
    check(_has(st, RESTORED_WORDS) and st.get("screen") == "hub",
          f"{p.name}: плашка «{st.get('toast', '')[:40]}», экран {st.get('screen')}")
    await p.shot("2_swapped")
    st = await restore_ask(p)                             # кнопка осталась: тем же путём — обратно
    check(st.get("share_dlg") == "confirm", f"{p.name}: после возврата кнопка осталась и снова спрашивает")
    await p.shot("3_confirm_back")
    st, ls = await restore_yes(p)
    check(sorted(st.get("done", [])) == RESTORE_FIVE and ls[0] == RESTORE_FIVE and ls[1] == [],
          f"{p.name}: второй возврат — все 5 ремонтов на месте ({sorted(st.get('done', []))}), в копии снова пустой "
          f"прогресс ({ls[1]})")
    await p.pg.reload()
    await p.wait(lambda s: s.get("screen") in ("title", "hub"), "перезагрузка", 60)
    await p.pg.wait_for_timeout(1500)
    st = await p.state()
    check(sorted(st.get("done", [])) == RESTORE_FIVE,
          f"{p.name}: после перезагрузки страницы 5 ремонтов на месте ({sorted(st.get('done', []))})")
    p.check_console()
    await p.ctx.close()

    q = await new_page(b, "restore_phone", touch=True, mobile=True, w=740, h=360, dpr=3)
    await q.ctx.add_init_script(godot_seed(progress_save(RESTORE_FIVE), empty))
    await orient(q, 740, 360, True, 3)
    await q.boot()
    await title_ready(q)
    await q.press("Start", wait=1200)
    await q.wait(lambda s: s.get("screen") == "hub", "мастерская (телефон)", 15)
    # телефон: «ДА» вопроса заходит на нижний край кнопки — двойное касание туда не должно менять прогресс
    await game_tab(q)
    st = await q.state()
    r = next((x for x in st.get("buttons", []) if x[0] == "Share_restore"), None)
    if check(r is not None, f"{q.name}: кнопка «Вернуть прежний прогресс» ({r})"):
        x, y = r[1] + r[3] * 0.85, r[2] + r[4] * 0.92
        await q.tap_xy(x, y)
        await q.pg.wait_for_timeout(150)
        await q.tap_xy(x, y)
        await q.pg.wait_for_timeout(900)
        st = await q.state()
        ls = await q.pg.evaluate(RESTORE_LS)
        check(sorted(st.get("done", [])) == RESTORE_FIVE and ls[0] == RESTORE_FIVE and ls[1] == [],
              f"{q.name}: двойное касание по правому нижнему краю кнопки — прогресс и копия целы (в игре "
              f"{len(st.get('done', []))}, копия {ls[1]}; окно «{st.get('share_dlg')}»)")
        if st.get("share_dlg") == "confirm":
            await q.press("Btn_no", wait=600)
    if (await q.state()).get("settings"):
        await q.key("Escape", 600)
    st = await restore_ask(q)
    check(st.get("share_dlg") == "confirm" and sorted(st.get("done", [])) == RESTORE_FIVE,
          f"{q.name}: телефон, английский — вопрос открыт, прогресс не тронут")
    await q.shot("1_confirm")
    st, ls = await restore_yes(q)
    check(st.get("done") == [] and ls[0] == [] and ls[1] == RESTORE_FIVE and _has(st, RESTORED_WORDS),
          f"{q.name}: «YES» — обмен (в игре {st.get('done')}, в копии {ls[1]}), плашка «{st.get('toast', '')[:40]}»")
    q.check_console()
    await q.ctx.close()

    # код другого прогресса — из самой игры (вкладка с прогрессом [brake] → «Скопировать код»)
    a = await new_page(b, "restore_code")
    await a.ctx.add_init_script(godot_seed(progress_save(["brake"])))
    await a.boot()
    await title_ready(a)
    await a.press("Start", wait=1200)
    await a.wait(lambda s: s.get("screen") == "hub", "мастерская (источник кода)", 15)
    await game_tab(a)
    await a.press("Share_code", wait=800)
    code = await clip_text(a)
    await a.ctx.close()
    if not check(code.startswith("P."), f"restore_code: код прогресса [brake] получен ({code[:20]}…)"):
        return
    own = ["flat", "spokes"]
    c = await new_page(b, "restore_twice")
    await c.ctx.add_init_script(godot_seed(progress_save(own)))
    await c.boot()
    await title_ready(c)
    await c.press("Start", wait=1200)
    await c.wait(lambda s: s.get("screen") == "hub", "мастерская (свой прогресс)", 15)
    for i in (1, 2):
        await game_tab(c)
        await c.press("Share_paste", wait=800)
        await c.pg.fill("#wnb-field", code)
        await c.pg.press("#wnb-field", "Enter")
        await c.wait(lambda s: s.get("share_dlg") == "confirm", f"вопрос о загрузке кода ({i})", 10)
        await c.pg.wait_for_timeout(CONFIRM_WAIT)
        await c.press("Btn_yes", wait=1200)
        st = await c.wait(lambda s: s.get("share_dlg") == "" and s.get("done") == ["brake"], f"код загружен ({i})", 10)
        await c.pg.wait_for_timeout(400)
        ls = await c.pg.evaluate(RESTORE_LS)
        check(ls[0] == ["brake"] and ls[1] == own,
              f"{c.name}: код вставлен {i}-й раз — в игре {ls[0]}, в копии свой прогресс {ls[1]}"
              + ("" if i == 1 else " (раньше вторая вставка клала в копию прогресс из кода)"))
    st = await restore_ask(c)
    await c.shot("1_confirm")
    st, ls = await restore_yes(c)
    check(sorted(st.get("done", [])) == own and ls[0] == own and ls[1] == ["brake"],
          f"{c.name}: возврат отдал свой прогресс ({sorted(st.get('done', []))}); загруженный — в копии ({ls[1]})")
    c.check_console()
    await c.ctx.close()

# ---------------- окна кодов с клавиатуры и живые области чтеца (аудит 22.12, A1, A2, A7) ----------------

AE_JS = "(()=>{const a=document.activeElement;return a?(a.id||a.tagName):'нет'})()"
FLD_JS = "(()=>{const f=document.getElementById('wnb-field');return f?[getComputedStyle(f).display,f.readOnly,f.value]:null})()"
LIVE_JS = """(()=>{const g=i=>{const e=document.getElementById(i);return e?[...(e.children.length?e.children:[e])].map(x=>x.textContent):null};
    return {now: (g('wnb-live')||['']).join(' '), queue: g('wnb-live-q')}})()"""
CLIP_DENY_JS = """(() => { const deny = () => Promise.reject(new Error('denied'));
    try { Object.defineProperty(navigator, 'clipboard', { configurable: true, value: { writeText: deny, readText: deny } }); } catch (e) {}
    document.execCommand = function () { return false; }; })();"""


SAYS_JS = """(() => { window.__says = []; const f = window.wnbSay;
    window.wnbSay = function (t, now, on) { __says.push([t, !!now]); return f.apply(this, arguments); }; })()"""


async def kb_open(p, name, wait=700, limit=60):
    """Дойти стрелкой ↓ до пункта name и нажать Enter — как игрок без мыши (игра тогда произносит и пункты)."""
    for _ in range(limit):
        if (await p.state()).get("kb") == name:
            await p.key("Enter", wait)
            return True
        await p.key("ArrowDown", 150)
    return False


async def live_text(p):
    """Что стоит в обеих живых областях страницы (срочная и очередь) — одной строкой."""
    r = await p.pg.evaluate(LIVE_JS)
    return " | ".join([r["now"]] + (r["queue"] or []))


async def sc_codekeys(b):
    """Аудит 22.12: окна кодов в браузере — с клавиатуры и для чтеца.
    1) «Ссылка-задание»: фокус в поле страницы «Имя»; ↓ ведёт к заданиям, ↑ и Tab / Shift+Tab — обратно в поле, набранное
       цело; отметка произносится; «СНЯТЬ ВСЁ» с клавиатуры не уводит фокус в поле; Esc закрывает (раньше из поля не
       выводили ни стрелки, ни Tab).
    2) Копирование удалось: «Копирую…», потом «Скопировано» — и в живой области.
    3) Копирование не удалось: чтец НЕ слышит «Скопировано», слышит «Не удалось…»; Esc, Enter и ↓ из поля «только чтение»
       работают (раньше окно с клавиатуры было не закрыть).
    4) Живые области: фраза «в очередь» не стирает срочную, срочная очищает очередь, в очереди не больше четырёх; новое
       окно или экран начинают очередь заново (строки прежнего экрана из страницы уходят).
    5) Геймпад: крестовина, LB и RB уводят с поля; под справкой поле страницы спрятано (независимая проверка).
    6) Enter в самом поле кода: ошибка или вопрос звучат и не обрываются названием пункта; R с кнопки их повторяет.
    7) После отказа копирования поле «Имя» снова печатает."""
    p = await new_page(b, "codekeys", legacy=SKIP_SEED)
    await p.boot()
    await title_ready(p)
    await p.press("Start", wait=1200)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    await game_tab(p)
    await p.press("Share_build", wait=900)
    await p.wait(lambda s: s.get("share_dlg") == "builder", "окно «Ссылка-задание»", 10)
    ae = await p.pg.evaluate(AE_JS)
    await p.pg.keyboard.type("Anna")
    await p.key("ArrowDown", 400)
    st = await p.state()
    ae1 = await p.pg.evaluate(AE_JS)
    first = st.get("kb", "")
    check(ae == "wnb-field" and ae1 == "canvas" and first.startswith("Pick_"),
          f"{p.name}: окно открылось — курсор в поле ({ae}); ↓ ведёт к заданиям (фокус {ae1}, пункт {first})")
    await p.key("Enter", 400)
    st = await p.state()
    fld = await p.pg.evaluate(FLD_JS)
    check(", selected" in (st.get("speech") or "") and fld and fld[2] == "Anna",
          f"{p.name}: Enter отметил задание и сказал это («{(st.get('speech') or '')[-60:]}»), имя в поле цело ({fld and fld[2]})")
    await p.key("ArrowUp", 400)
    back = [await p.pg.evaluate(AE_JS), (await p.state()).get("kb")]
    await p.pg.keyboard.type("B")
    await p.pg.wait_for_timeout(300)
    fld = await p.pg.evaluate(FLD_JS)
    check(back == ["wnb-field", "Field"] and fld[2] == "AnnaB",
          f"{p.name}: ↑ вернула в поле ({back}), печать продолжается с конца («{fld[2]}»)")
    await p.key("Tab", 400)
    t1 = [await p.pg.evaluate(AE_JS), (await p.state()).get("kb")]
    await p.key("Shift+Tab", 400)
    t2 = [await p.pg.evaluate(AE_JS), (await p.state()).get("kb")]
    check(t1[0] == "canvas" and t1[1].startswith("Pick_") and t2 == ["wnb-field", "Field"],
          f"{p.name}: Tab — к следующей группе ({t1}), Shift+Tab — обратно в поле ({t2})")
    await p.key("Shift+Tab", 400)                         # с поля назад — к последней группе, «Кнопки»: СНЯТЬ ВСЁ — первая
    k = (await p.state()).get("kb")
    await p.key("Enter", 700)
    st = await p.state()
    ae2 = await p.pg.evaluate(AE_JS)
    check(k == "Btn_clear" and ae2 == "canvas" and st.get("kb") == "Btn_clear" and st.get("share_dlg") == "builder",
          f"{p.name}: «СНЯТЬ ВСЁ» с клавиатуры ({k}) — фокус остался на кнопке ({ae2}, {st.get('kb')})")
    await p.key("Escape", 500)
    st = await p.state()
    check(st.get("share_dlg") == "" and st.get("settings") is True, f"{p.name}: Esc закрыл окно, настройки открыты")
    # копирование удалось
    await p.press("Share_code", wait=1500)
    st = await p.wait(lambda s: s.get("share_dlg") == "show" and s.get("share_ok") is not None, "ответ браузера о буфере", 10)
    live = await live_text(p)
    check(st.get("share_ok") is True and "Copied to the clipboard" in live,
          f"{p.name}: копирование удалось — окно ok={st.get('share_ok')}, в живой области «{live[:120]}»")
    # живые области: срочная и очередь
    r = await p.pg.evaluate("""(async () => { const w = ms => new Promise(r => setTimeout(r, ms));
        const L = document.getElementById('wnb-live'), Q = document.getElementById('wnb-live-q'), o = [];
        wnbSay('NOW-1', true, false); await w(80);
        wnbSay('Q-1', false, false); wnbSay('Q-2', false, false); await w(80);
        o.push([L.textContent, [...Q.children].map(x => x.textContent)]);
        for (let i = 3; i < 9; i++) wnbSay('Q-' + i, false, false); await w(60);
        o.push([L.textContent, [...Q.children].map(x => x.textContent)]);
        wnbSay('NEW', false, false, true); await w(60);
        o.push([L.textContent, [...Q.children].map(x => x.textContent)]);
        wnbSay('NOW-2', true, false); await w(80);
        o.push([L.textContent, Q.children.length]);
        return {o, live: [L.getAttribute('aria-live'), Q.getAttribute('aria-live')]}; })()""")
    check(r["o"] == [["NOW-1", ["Q-1", "Q-2"]], ["NOW-1", ["Q-5", "Q-6", "Q-7", "Q-8"]], ["NOW-1", ["NEW"]], ["NOW-2", 0]]
          and r["live"] == ["assertive", "polite"],
          f"{p.name}: живые области — очередь не стирает срочную, срочная и новый экран очищают очередь: {r['o']}, {r['live']}")
    p.check_console()
    await p.ctx.close()

    # геймпад (независимая проверка 22.12): с поля «Имя» уводят крестовина и LB/RB — раньше опрос поля сразу возвращал фокус
    g = await new_page(b, "codekeys_pad", legacy=SKIP_SEED)
    await g.ctx.add_init_script(PAD_JS)
    await g.boot()
    await title_ready(g)
    await g.press("Start", wait=1200)
    await g.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    await game_tab(g)
    await g.pg.evaluate("__padConnect(0)")
    await g.pg.wait_for_timeout(700)
    await g.press("Share_build", wait=900)
    await g.wait(lambda s: s.get("share_dlg") == "builder", "окно «Ссылка-задание»", 10)

    async def pad(btn, wait=450):
        await g.pg.evaluate("(b) => __padBtn(0, b, true)", btn)
        await g.pg.wait_for_timeout(120)
        await g.pg.evaluate("(b) => __padBtn(0, b, false)", btn)
        await g.pg.wait_for_timeout(wait)
        return [await g.pg.evaluate(AE_JS), (await g.state()).get("kb")]
    await g.pg.keyboard.type("Ann")
    seq = [await pad(13) for _ in range(3)]                # крестовина вниз
    check(all(x[0] == "canvas" and x[1].startswith("Pick_") for x in seq) and len({x[1] for x in seq}) == 3,
          f"{g.name}: крестовина ↓ ×3 с поля «Имя» — по заданиям: {seq}")
    st = await g.state()
    await pad(0)                                           # A — отметить
    st = await g.state()
    check(", selected" in (st.get("speech") or ""), f"{g.name}: A отметила задание («{(st.get('speech') or '')[-50:]}»)")
    up = [await pad(12) for _ in range(3)]                 # крестовина вверх — обратно в поле
    await g.pg.keyboard.type("a")
    await g.pg.wait_for_timeout(300)
    fld = await g.pg.evaluate(FLD_JS)
    check(up[-1] == ["wnb-field", "Field"] and fld[2] == "Anna", f"{g.name}: ↑ вернула в поле ({up[-1]}), имя «{fld[2]}»")
    rb, lb = await pad(5), await pad(4)
    check(rb[0] == "canvas" and rb[1].startswith("Pick_") and lb == ["wnb-field", "Field"],
          f"{g.name}: RB — к заданиям ({rb}), LB — обратно в поле ({lb})")
    # справка поверх окна: поле страницы спрятано, после неё — на месте с текстом
    await pad(13)
    await g.key("F1", 600)
    st, fld = await g.state(), await g.pg.evaluate(FLD_JS)
    await g.shot("1_help")
    hid = st.get("help") is True and fld[0] == "none"
    await g.key("Escape", 600)
    st, fld2 = await g.state(), await g.pg.evaluate(FLD_JS)
    check(hid and st.get("help") is False and st.get("share_dlg") == "builder" and fld2[0] == "block" and fld2[2] == "Anna",
          f"{g.name}: справка поверх окна — поле страницы спрятано ({fld[0]}), после неё — {fld2[0]}, «{fld2[2]}»")
    await pad(1)                                           # B — закрыть
    st = await g.state()
    check(st.get("share_dlg") == "" and st.get("settings") is True, f"{g.name}: B закрыла окно, настройки открыты")
    g.check_console()
    await g.ctx.close()

    # Enter в самом поле кода: сообщение и новый пункт — одной фразой, ошибку не обрывает название поля
    w = await new_page(b, "codekeys_enter", legacy=SKIP_SEED)
    await w.boot()
    await title_ready(w)
    await w.press("Start", wait=1200)
    await w.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    await game_tab(w)
    await w.press("Share_code", wait=1200)
    good = (await w.wait(lambda s: s.get("share_text"), "код прогресса", 10)).get("share_text")
    await w.key("Escape", 500)
    await w.pg.evaluate(SAYS_JS)
    for bad in (True, False):                             # окно — с клавиатуры: мышью игра пункты не называет, обрывать нечему
        check(await kb_open(w, "Share_paste"), f"{w.name}: до «ВСТАВИТЬ КОД» дошли стрелкой")
        await w.wait(lambda s: s.get("share_dlg") == "paste", "окно «Вставить код»", 10)
        await w.pg.keyboard.insert_text("nonsense" if bad else good)
        await w.pg.wait_for_timeout(300)
        await w.pg.evaluate("window.__says = []")
        await w.key("Enter", 900)
        st = await w.state()
        says = await w.pg.evaluate("window.__says")
        want = "Code not recognised" if bad else "Load progress from this code?"
        cut = [x for x in says if want in x[0]]
        after = says[says.index(cut[-1]) + 1:] if cut else []
        check(st.get("share_dlg") == ("paste" if bad else "confirm") and len(cut) == 1 and not any(x[1] for x in after),
              f"{w.name}: Enter в поле, {'неверный' if bad else 'верный'} код — «{want}» звучит и не обрывается: {says}")
        if bad:                                            # R с кнопки повторяет ошибку, в поле буква — это буква
            await w.key("ArrowDown", 400)
            await w.pg.evaluate("window.__says = []")
            await w.key("r", 400)
            says = await w.pg.evaluate("window.__says")
            await w.key("ArrowUp", 400)
            await w.key("r", 300)
            fld = await w.pg.evaluate(FLD_JS)
            check(any(want in x[0] for x in says) and fld[2] == "nonsenser",
                  f"{w.name}: R с кнопки повторила ошибку ({says}), в поле — буква («{fld[2]}»)")
        await w.key("Escape", 600)
    w.check_console()
    await w.ctx.close()

    q = await new_page(b, "codekeys_deny", legacy=SKIP_SEED)
    await q.ctx.add_init_script(CLIP_DENY_JS)
    q.allow += ["Setting OS clipboard is only possible", "denied"]
    await q.boot()
    await title_ready(q)
    await q.press("Start", wait=1200)
    await q.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)
    await game_tab(q)
    for how in ("Escape", "Enter", "ArrowDown"):
        await q.pg.evaluate("window.__lives = []; if (!window.__liveObs) { window.__liveObs = new MutationObserver(() => {"
                            "for (const i of ['wnb-live', 'wnb-live-q']) { const t = document.getElementById(i).textContent; if (t) __lives.push(t); } });"
                            "for (const i of ['wnb-live', 'wnb-live-q']) __liveObs.observe(document.getElementById(i), {childList: true, subtree: true, characterData: true}); }")
        await q.press("Share_code", wait=1500)
        st = await q.wait(lambda s: s.get("share_dlg") == "show" and s.get("share_ok") is not None, "ответ браузера о буфере", 10)
        await q.pg.wait_for_timeout(500)
        fld = await q.pg.evaluate(FLD_JS)
        ae = await q.pg.evaluate(AE_JS)
        said = " | ".join(await q.pg.evaluate("window.__lives"))
        check(st.get("share_ok") is False and fld and fld[0] == "block" and fld[1] is True and ae == "wnb-field"
              and "Could not copy" in said and "Copied to the clipboard" not in said,
              f"{q.name}: копирование не удалось ({how}) — окно ok={st.get('share_ok')}, код в поле только для чтения; чтецу: "
              f"«Could not copy…» {'Could not copy' in said}, ложного «Copied…» {'Copied to the clipboard' in said}")
        await q.key(how, 700)
        st = await q.state()
        ae = await q.pg.evaluate(AE_JS)
        if how == "ArrowDown":
            check(ae == "canvas" and st.get("kb", "").startswith("Btn_") and st.get("share_dlg") == "show",
                  f"{q.name}: ↓ из поля — к кнопкам окна ({ae}, {st.get('kb')})")
        else:
            check(st.get("share_dlg") == "" and st.get("settings") is True and ae == "canvas",
                  f"{q.name}: {how} из поля — окно закрыто ({st.get('share_dlg')!r}), фокус у игры ({ae})")
    await q.shot("1_copy_failed")
    # ссылка-задание не скопировалась → Esc → конструктор: поле «Имя» печатает (раньше оставалось «только чтение»)
    await q.key("Escape", 500)
    await q.press("Share_build", wait=900)
    await q.press("Pick_flat", wait=300)
    await q.press("Btn_make", wait=1500)
    await q.wait(lambda s: s.get("share_dlg") == "show" and s.get("share_ok") is False, "ссылка не скопирована", 10)
    await q.pg.wait_for_timeout(400)
    ro = (await q.pg.evaluate(FLD_JS))[1]
    await q.key("Escape", 800)
    st = await q.state()
    box = await q.pg.evaluate("(()=>{const r=document.getElementById('wnb-field').getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2]})()")
    await q.pg.mouse.click(*box)
    await q.pg.keyboard.type("Olga")
    await q.pg.wait_for_timeout(300)
    fld = await q.pg.evaluate(FLD_JS)
    check(ro is True and st.get("share_dlg") == "builder" and fld == ["block", False, "Olga"],
          f"{q.name}: ссылка не скопировалась (поле только чтение: {ro}) → Esc → «Имя» печатает: {fld}")
    q.check_console()
    await q.ctx.close()


async def text_state(p):
    return await p.pg.evaluate("window.wnbText ? window.wnbText.state() : null")


async def feedback_phone(b, ref):
    """Обзор 26.11, E6: телефон (780×360, касания, dpr 3) — поле комментария Godot экранную клавиатуру не вызывает;
    поверх рамки — <textarea> страницы (wnbText, как в game.py): появилось над полем, касание даёт ему фокус (на
    телефоне — клавиатура), набранный текст (с переводом строки) попадает в замечание; поле прячется под справкой и
    после закрытия окна. Отправка — в перехваченный адрес (наружу ничего)."""
    p = await feedback_page(b, "feedback_phone", "ru", touch=True, mobile=True, w=780, h=360, dpr=3)
    if not CHROMIUM:
        await orient(p, 780, 360, True)
    await p.boot()
    await title_ready(p)
    await p.press("Lang", wait=500)
    await p.pg.evaluate("(n) => { window.wnbStaged = ''; window.wnbStage(n); }", "hub")
    t0 = time.time()
    while time.time() - t0 < 30 and await p.pg.evaluate("window.wnbStaged || ''") != "hub":
        await p.pg.wait_for_timeout(200)
    await p.pg.wait_for_timeout(800)
    st = await p.state()
    check(st.get("phone") is True and st.get("touch") is True, f"{p.name}: телефонный режим ({st.get('phone')})")
    await p.press("Flag", wait=800)
    await p.press("Reason_1", wait=300)
    ts = await text_state(p)
    st = await p.state()
    cm = next((x for x in st.get("buttons", []) if x[0] == "Comment"), None)
    ok_rect = False
    if ts and cm:
        gx, gy = await p.at(cm[1], cm[2])
        gx2, gy2 = await p.at(cm[1] + cm[3], cm[2] + cm[4])
        r = ts["rect"]
        ok_rect = abs(r[0] - gx) < 3 and abs(r[1] - gy) < 3 and abs(r[0] + r[2] - gx2) < 3 and abs(r[1] + r[3] - gy2) < 3
    check(bool(ts and ts["shown"]) and ok_rect, f"{p.name}: окно замечания — поле страницы (textarea) над полем "
                                                  f"комментария: {ts and ts['rect']} ↔ {cm}")
    if ts and ts["shown"]:
        r = ts["rect"]
        await p.pg.touchscreen.tap(r[0] + r[2] / 2, r[1] + r[3] / 2)
        await p.pg.wait_for_timeout(300)
        foc = await p.pg.evaluate("document.activeElement && document.activeElement.id")
        check(foc == "wnb-text", f"{p.name}: касание по полю — фокус у поля страницы (экранная клавиатура): {foc}")
        await p.pg.keyboard.insert_text("Колесо скрипит,")
        await p.pg.keyboard.press("Enter")
        await p.pg.keyboard.insert_text("тормоз слабый")
        await p.pg.wait_for_timeout(500)
        await p.key("F1", 600)                            # клавиши поля до игры не доходят — справки нет
        st = await p.state()
        check(not st.get("help"), f"{p.name}: F1 в поле страницы — текст, а не справка игры")
        await p.pg.evaluate("document.getElementById('canvas').focus()")
        await p.key("F1", 600)
        st = await p.state()
        ts = await text_state(p)
        check(st.get("help") is True and not ts["shown"], f"{p.name}: справка поверх окна — поле страницы спрятано "
                                                           f"(справка {st.get('help')}, поле {ts['shown']})")
        await p.key("Escape", 600)
        ts = await text_state(p)
        check(ts["shown"] and ts["value"].startswith("Колесо скрипит,"),
              f"{p.name}: справку закрыли — поле снова видно, текст на месте («{ts['value'][:30]}»)")
    n0 = len(p.fb)
    await p.press("Send", wait=600)
    t0 = time.time()
    while time.time() - t0 < 8 and len(p.fb) == n0:
        await p.pg.wait_for_timeout(200)
    d = json.loads(p.fb[n0]["body"]) if len(p.fb) > n0 else {}
    check(d.get("comment") == "Колесо скрипит, тормоз слабый",
          f"{p.name}: набранное в поле страницы попало в замечание: «{d.get('comment')}»")
    ts = await text_state(p)
    check(ts is not None and not ts["shown"], f"{p.name}: окно закрыто — поле страницы спрятано")
    await p.shot("phone_sent")
    p.check_console()
    await p.ctx.close()


PLATE_STAGES = ["title", "hub", "guild_open", "job_flat_repair"]


async def plates_clear(p, tag):
    """?fps=1: плашка кадров/с (#wnb-hud) и строка размеров (#wnb-diag) видны целиком (текст не обрезан) и не
    закрывают ни одной кнопки игры (wnbState.buttons, 1280×720 → CSS) и кнопки ⛶; касания сквозь них (pointer-events)."""
    r = await p.pg.evaluate("""(()=>{const o={};for(const id of ['wnb-hud','wnb-diag','wnb-full']){const e=document.
        getElementById(id);if(!e||getComputedStyle(e).display==='none'){o[id]=null;continue}const b=e.getBoundingClientRect();
        o[id]={r:[b.left,b.top,b.width,b.height],t:e.textContent,mode:e.getAttribute('data-mode'),
        full:e.scrollHeight<=e.clientHeight+1,pe:getComputedStyle(e).pointerEvents}}return o})()""")
    gr, c, st = await game_rect(p)
    k = gr[2] / 1280
    btns = [(x[0], gr[0] + x[1] * k, gr[1] + x[2] * k, x[3] * k, x[4] * k) for x in st.get("buttons", [])]
    if r.get("wnb-full"):
        btns.append(("⛶",) + tuple(r["wnb-full"]["r"]))

    def hit(a, b):
        return a[0] < b[0] + b[2] - 0.5 and b[0] < a[0] + a[2] - 0.5 and a[1] < b[1] + b[3] - 0.5 and b[1] < a[1] + a[3] - 0.5
    for pid in ("wnb-hud", "wnb-diag"):
        e = r.get(pid)
        if not check(bool(e) and bool(e["t"]), f"{p.name} {tag}: {pid} есть"):
            continue
        over = [b[0] for b in btns if hit(e["r"], b[1:])]
        check(not over and e["full"] and e["pe"] == "none",
              f"{p.name} {tag}: {pid} ({e['mode']}, {e['r'][0]:.0f},{e['r'][1]:.0f} {e['r'][2]:.0f}×{e['r'][3]:.0f}) "
              f"не закрывает кнопок{(' — закрывает ' + ', '.join(over)) if over else ''}, текст целиком={e['full']}, "
              f"касания сквозь={e['pe'] == 'none'}")


async def sc_plates(b):
    """Плашки ?fps=1 на телефоне 2220×1080 (поля по бокам) и в окнах компьютера 16:9 (без полей) и шире 16:9."""
    for name, kw in (("plates_phone", dict(touch=True, mobile=True, w=740, h=360, dpr=3)),
                     ("plates_desk", dict(w=1280, h=720)), ("plates_wide", dict(w=1536, h=730))):
        p = await new_page(b, name, legacy={"save.json": {"done": [], "tutorial_skipped": True}}, **kw)
        if kw.get("mobile"):
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot("&fps=1")
        await p.pg.wait_for_timeout(2500)
        for stage in PLATE_STAGES:
            await p.pg.evaluate("(n) => window.wnbStage(n)", stage)
            t0 = time.time()
            while time.time() - t0 < 30 and await p.pg.evaluate("window.wnbStaged || ''") != stage:
                await p.pg.wait_for_timeout(200)
            await p.pg.wait_for_timeout(1800)
            await plates_clear(p, stage)
            await p.shot(stage)
        p.check_console()
        await p.ctx.close()


# ---------------- хранение в браузере, загрузчик, сбои сети (находки аудита 20.11) ----------------

SKIP_SEED = {"save.json": {"done": [], "tutorial_skipped": True}}


async def job_to_hub(p, jid):
    """Из мастерской: карточка jid → по подсказкам до итога → в мастерскую (без ожидания петли проезда)."""
    await p.press("Card_" + jid, wait=1200)
    if not await p.wait(lambda s: s.get("screen") == "job", f"задание {jid}", 15):
        return {}
    st = await follow_hints(p, lambda s: s.get("phase") == "test", 240)
    await p.press("TestDrive")
    await p.wait(lambda s: s.get("ride_done"), "проезд закончился", 40)
    await p.press("TestDrive", wait=50)
    await p.wait(lambda s: s.get("screen") == "result", "итог", 15)
    await p.press("ToHub", wait=1200)
    return await p.wait(lambda s: s.get("screen") == "hub", "в мастерскую", 15)


async def to_hub(p):
    await title_ready(p)
    await p.press("Start", wait=1200)
    return await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 15)


async def tab(p, name):
    """Ещё одна вкладка того же браузера (тот же сайт, то же хранилище)."""
    q = Page(p.ctx, await p.ctx.new_page(), name)
    await q.boot()
    return q


async def sc_tabs(b):
    """Две вкладки одного сайта (сохранение — ключами localStorage «wnb-godot:<файл>», SaveGame.merge_saves):
    1) A проходит задание, B (загружена раньше) меняет настройку (M) — прогресс A на месте (раньше IDBFS B стирал его);
    2) B со старым прогрессом проходит своё задание — в хранилище оба (объединение растущих полей);
    3) «Сбросить прогресс» в A при открытой B, B проходит задание — старое не «воскресает» (поколение сохранения)."""
    a = await new_page(b, "tabs_A", legacy=SKIP_SEED)
    await a.boot()
    bq = await tab(a, "tabs_B")
    await a.pg.bring_to_front()
    await to_hub(a)
    st = await job_to_hub(a, "flat")
    check("flat" in st.get("done", []), f"tabs: A прошла flat ({st.get('done')})")
    await bq.pg.bring_to_front()
    await bq.key("m", 1500)
    st = await bq.state()
    check(st.get("sound") is False, f"tabs: B выключила звук (M)")
    c = await tab(a, "tabs_C")
    st = await c.state()
    check("flat" in st.get("done", []) and st.get("sound") is False,
          f"tabs: смена настройки во вкладке B не стёрла прогресс A — новая вкладка: done={st.get('done')}, звук={st.get('sound')}")
    await c.pg.close()
    raw = await a.pg.evaluate("[localStorage.getItem('wnb-godot:save.json'), localStorage.getItem('wnb-godot:settings.json')]")
    check(bool(raw[0]) and bool(raw[1]), "tabs: сохранение и настройки — ключами localStorage wnb-godot:save.json / settings.json")
    # 2) B не знает про flat (загружена до него) — проходит caster
    await bq.pg.bring_to_front()
    await to_hub(bq)
    st = await job_to_hub(bq, "caster")
    check(sorted(st.get("done", [])) == ["caster", "flat"],
          f"tabs: B со старым прогрессом сохранила caster — в ней теперь {st.get('done')} (flat из A подхвачен)")
    c = await tab(a, "tabs_D")
    st = await c.state()
    check(sorted(st.get("done", [])) == ["caster", "flat"], f"tabs: в хранилище оба задания — {st.get('done')}")
    await c.pg.close()
    # 3) сброс в A, B (до сброса знала flat и caster) снова проходит flat (переигранное — тоже «своё новое»)
    await a.pg.bring_to_front()
    await a.pg.wait_for_timeout(500)
    await a.press("Gear", wait=600)
    await a.press("Tab_game", wait=400)
    await a.press("Reset", wait=900)                      # «ДА, СБРОСИТЬ» молчит первые 0,7 с (22.12)
    await a.press("ResetYes", wait=1200)
    st = await a.wait(lambda s: s.get("screen") == "title", "A: титул после сброса", 15)
    check(st.get("done") == [], f"tabs: A сбросила прогресс ({st.get('done')})")
    await bq.pg.bring_to_front()
    st = await job_to_hub(bq, "flat")
    check(st.get("done") == ["flat"], f"tabs: B после сброса в A снова прошла flat — старое не воскресло: {st.get('done')}")
    c = await tab(a, "tabs_E")
    st = await c.state()
    check(st.get("done") == ["flat"], f"tabs: в хранилище после сброса — только новое из B: {st.get('done')}")
    prev = await a.pg.evaluate("localStorage.getItem('wnb-godot:save.prev.json') || ''")
    check('"done"' in prev, "tabs: копия прежнего сохранения (save.prev.json) пишется")
    for p in (a, bq, c):
        p.check_console()
    await a.ctx.close()
    # 4) обзор 26.11, E1: обе вкладки в одном задании по ссылке; «Сбросить прогресс» в A (задание остаётся, gen + 1) —
    # первый же пройденный во вкладке B пункт задания не теряется (раньше бралось хранимое задание без него)
    link = "&jobs=flat,spokes&from=" + urllib.parse.quote("Тест")
    a = await new_page(b, "tabs_F", legacy=SKIP_SEED)
    await a.boot(link)
    await to_hub(a)
    bq = Page(a.ctx, await a.ctx.new_page(), "tabs_G")
    await bq.boot(link)
    st = await bq.wait(lambda s: s.get("assign"), "B: задание по ссылке", 15)
    aid = st.get("assign")
    await to_hub(bq)
    await a.pg.bring_to_front()
    await a.press("Gear", wait=600)
    await a.press("Tab_game", wait=400)
    await a.press("Reset", wait=900)                      # «ДА, СБРОСИТЬ» молчит первые 0,7 с (22.12)
    await a.press("ResetYes", wait=1200)
    await a.wait(lambda s: s.get("screen") == "title", "A: титул после сброса", 15)
    gen_a = json.loads(await a.pg.evaluate("localStorage.getItem('wnb-godot:save.json')") or "{}").get("gen")
    await bq.pg.bring_to_front()
    st = await job_to_hub(bq, "flat")
    saved = json.loads(await bq.pg.evaluate("localStorage.getItem('wnb-godot:save.json')") or "{}")
    sa = saved.get("assign") or {}
    check(st.get("assign") == aid and "flat" in st.get("assign_done", []) and "flat" in (sa.get("done") or {})
          and saved.get("gen") == gen_a,
          f"tabs: сброс в A при общем задании — пункт flat, пройденный в B первым, сохранён (B: {st.get('assign_done')}, "
          f"хранилище: {list((sa.get('done') or {}).keys())}, gen {saved.get('gen')} = {gen_a}; задание B {st.get('assign')} = {aid}, "
          f"хранимое {json.dumps(sa, ensure_ascii=False)[:200]})")
    for p in (a, bq):
        p.check_console()
    await a.ctx.close()
    # 5) внешняя проверка 06.12, C1: вкладки с РАЗНЫМИ ссылками-заданиями (flat от A и flat от B). B проходит flat и
    # закрывается; A выходит из задания в обычную игру (запись) — раньше её запись заменяла в хранилище задание B вместе
    # с результатом, и ссылка B начиналась заново. Теперь задание B — в «прежних» (assign_old), ссылка B — с места
    link_a = "&jobs=flat&from=" + urllib.parse.quote("Учитель А")
    link_b = "&jobs=flat&from=" + urllib.parse.quote("Учитель Б")
    a = await new_page(b, "tabs_H", legacy=SKIP_SEED)
    await a.boot(link_a)
    st = await a.wait(lambda s: s.get("assign"), "A: задание по ссылке A", 15)
    id_a = st.get("assign")
    await to_hub(a)
    bq = Page(a.ctx, await a.ctx.new_page(), "tabs_I")
    await bq.boot(link_b)
    st = await bq.wait(lambda s: s.get("assign") and s.get("assign") != id_a, "B: задание по ссылке B", 15)
    id_b = st.get("assign")
    await to_hub(bq)
    st = await job_to_hub(bq, "flat")
    check(st.get("assign") == id_b and "flat" in st.get("assign_done", []),
          f"tabs: B ({id_b}) прошла flat своего задания ({st.get('assign_done')})")
    await bq.pg.close()
    await a.pg.bring_to_front()
    await a.press("ExitAssign", wait=1200)
    st = await a.wait(lambda s: not s.get("assign"), "A: вышла из задания", 10)
    saved = json.loads(await a.pg.evaluate("localStorage.getItem('wnb-godot:save.json')") or "{}")
    kept = [x for x in [saved.get("assign") or {}] + (saved.get("assign_old") or []) if x.get("id") == id_b]
    c = Page(a.ctx, await a.ctx.new_page(), "tabs_J")
    await c.boot(link_b)
    st = await c.wait(lambda s: s.get("assign") == id_b, "C: ссылка B", 15)
    check(bool(kept) and "flat" in (kept[0].get("done") or {}) and st and "flat" in st.get("assign_done", []),
          f"tabs: A ({id_a}) вышла из своего задания — задание B с результатом не стёрто (в хранилище: "
          f"{json.dumps(kept, ensure_ascii=False)[:160]}); ссылка B в новой вкладке — с места ({st and st.get('assign_done')})")
    for p in (a, c):
        p.check_console()
    await a.ctx.close()


# ?fill=1 — localStorage почти полон (обзор 26.11, E3): кусками всё меньше, пока пишется; свободно < 256 знаков
FILL_JS = """if (/[?&]fill=1/.test(location.search)) { if (!localStorage.getItem('wnb-fill-0')) { let n = 0, i = 0;
  const put = [];
  for (const sz of [1 << 20, 1 << 16, 1 << 12, 1 << 8, 16, 1]) { const v = 'x'.repeat(sz);
    for (;;) { try { localStorage.setItem('wnb-fill-' + i, v); put.push(['wnb-fill-' + i, sz]); i++; n += sz; }
               catch (e) { break; } } }
  let free = 0;                                   // освободить 40+ знаков: «moved» влезет, save.json — нет
  while (free < 40 && put.length > 1) { const e = put.pop(); localStorage.removeItem(e[0]); free += e[1] + e[0].length; n -= e[1]; }
  window.__wnbFill = n; } else window.__wnbFill = 1; }"""
NOLS_JS = """if (/[?&]nols=1/.test(location.search)) Object.defineProperty(window, 'localStorage', { configurable: true,
    get() { throw new DOMException('The operation is insecure.', 'SecurityError'); } });"""


async def sc_store(b):
    """Запасные пути хранения: без localStorage (SecurityError) — игра стартует и пишет в user:// (IndexedDB); те же
    сохранения Godot-версии потом, когда localStorage есть, один раз переносятся в ключи «wnb-godot:*» (так переедут
    сохранения тестеров, записанные до 20.11). Без IndexedDB — тоже стартует и играется."""
    p = await new_page(b, "store_nols")
    await p.ctx.add_init_script(NOLS_JS)
    st, secs, _ = await p.boot("&nols=1")
    check(st.get("screen") == "title", f"store: без localStorage игра стартует ({st.get('screen')}, {secs:.0f} с)")
    await title_ready(p)
    await p.press("Start", wait=1200)
    await p.wait(lambda s: s.get("screen") == "intro", "вступление", 15)
    await p.press("SkipTutorial", wait=1200)
    await p.wait(lambda s: s.get("screen") == "hub", "мастерская после «пропустить»", 15)
    st = await job_to_hub(p, "flat")
    check("flat" in st.get("done", []), f"store: без localStorage задание пройдено ({st.get('done')})")
    await p.pg.wait_for_timeout(1500)                    # запись user:// дошла до IndexedDB
    # 30.11: прежний промежуточный goto(«?test=1») здесь убран — следующий goto уходил с той страницы посреди запуска
    # (движок ещё качался), и Firefox отдавал «pageerror: Error in input stream» (необработанный отказ потока загрузчика
    # Godot при уходе со страницы); дождаться же её старта нельзя — она успевала перенести сохранение до проверки E3
    # обзор 26.11, E3: localStorage почти полон (save.json не помещается, отметка «moved» — помещается): перенос не
    # удался — отметки нет (раньше ставилась, и прогресс из user:// больше не переносился никогда)
    await p.ctx.add_init_script(FILL_JS)
    p.allow += ["не записан", "не перенесён", "at: push_warning", "QuotaExceeded"]   # ожидаемо: места нет
    await p.pg.goto(URL + "?test=1&fill=1")
    st = await p.wait(lambda s: s.get("screen") in ("title", "hub"), "старт при полном localStorage", 60)
    keys = await p.pg.evaluate("[localStorage.getItem('wnb-godot:moved'), !!localStorage.getItem('wnb-godot:save.json'), "
                               "window.__wnbFill || 0]")
    check(keys[0] is None and not keys[1] and keys[2] > 0,
          f"store: место в localStorage кончилось — перенос не удался, отметки «moved» нет: moved={keys[0]}, "
          f"save.json={keys[1]}, заполнено {keys[2]} знаков")
    await p.pg.evaluate("Object.keys(localStorage).filter(k => k.indexOf('wnb-fill-') === 0)"
                        ".forEach(k => localStorage.removeItem(k))")
    await p.pg.goto(URL + "?test=1")                     # место есть — перенос при следующем запуске
    st = await p.wait(lambda s: s.get("screen") in ("title", "hub"), "после смены адреса", 60)
    keys = await p.pg.evaluate("[localStorage.getItem('wnb-godot:moved'), !!localStorage.getItem('wnb-godot:save.json')]")
    check("flat" in st.get("done", []) and keys == ["1", True],
          f"store: сохранение Godot из user:// (IndexedDB) перенесено в localStorage один раз: done={st.get('done')}, "
          f"moved={keys[0]}, ключ save.json={keys[1]}")
    p.allow += ["SecurityError", "insecure"]
    # 22.12: Firefox изредка (1 прогон из 4) отдаёт «pageerror: The operation was aborted» (AbortError) со страницы
    # «?fill=1» — оборванная загрузка при уходе с неё на следующий адрес (тот же род помехи, что «Error in input
    # stream» выше); к хранилищу отношения не имеет. pageerror список allow не смотрит — убираем из собранного
    p.errors = [e for e in p.errors if not (e.startswith("pageerror: The operation was aborted") and "fill=1" in e)]
    p.check_console()
    await p.ctx.close()
    for tag, js in (("throw", "Object.defineProperty(window, 'indexedDB', { configurable: true, get() { throw new "
                              "DOMException('denied', 'SecurityError'); } });"),
                    ("open", "window.indexedDB.open = function () { throw new DOMException('quota', 'QuotaExceededError'); };")):
        q = await new_page(b, "store_noidb_" + tag)
        await q.ctx.add_init_script(js)
        st, secs, _ = await q.boot()
        ok = st.get("screen") == "title"
        if ok:
            await title_ready(q)
            await q.press("Start", wait=1200)
            st = await q.wait(lambda s: s.get("screen") in ("intro", "hub"), "после «начать»", 15)
        check(st.get("screen") in ("intro", "hub"), f"store: без IndexedDB ({tag}) игра стартует и играется ({st.get('screen')})")
        await q.ctx.close()


async def load_state(p):
    return await p.pg.evaluate("window.wnbLoad ? window.wnbLoad.state() : null")


async def sc_loader(b):
    """Сторож загрузки (web/shell.html): движок «повис» (полоса стоит) — два автоповтора, потом сообщение и кнопка
    «Обновить страницу»; она работает. Пакет отдаёт 500 (старая страница из кеша после выкладки) — то же."""
    hang = {"on": True, "wasm": 0, "pck": 0, "index": 0}

    async def hook(r, path):
        if path.endswith(".wasm"):
            hang["wasm"] += 1
            if hang["on"]:
                await asyncio.sleep(40)
                try:
                    await r.abort()
                except Exception:
                    pass
                return True
        if path.endswith("/") or path.endswith("index.html"):
            hang["index"] += 1
        return False
    p = await new_page(b, "loader_hang", hook=hook)
    p.allow += ["net::", "Failed to load", "ERR_"]
    await p.pg.goto(URL + "?test=1&stall=3")
    t0 = time.time()
    s = None
    while time.time() - t0 < 60:
        try:
            s = await load_state(p)
        except Exception:
            s = None                                     # страница перезагружается
        if s and s.get("reload"):
            break
        await p.pg.wait_for_timeout(500)
    check(bool(s and s.get("reload")) and hang["wasm"] == 3,
          f"loader: движок не качается — после {hang['wasm'] - 1} автоповторов сообщение и кнопка «Обновить» ({s})")
    await p.shot("1_stalled")
    hang["on"] = False
    n_index = hang["index"]
    await p.pg.click("#wnb-reload")
    # страница в этот момент перезагружается: опрос состояния может попасть на смену документа («Execution context
    # was destroyed», 06.12) — такой опрос пропускаем, как в частях 2–4
    st, t0 = {}, time.time()
    while time.time() - t0 < 90:
        try:
            st = await p.state()
        except Exception:
            st = {}
        if st.get("screen") == "title":
            break
        await p.pg.wait_for_timeout(150)
    check(st.get("screen") == "title" and hang["index"] > n_index,
          f"loader: кнопка «Обновить страницу» перезагрузила страницу (index.html запрошен заново), игра запустилась")
    await p.ctx.close()

    cnt = {"pck": 0}

    async def hook500(r, path):
        if path.endswith(".pck"):
            cnt["pck"] += 1
            await r.fulfill(status=500, body="err")
            return True
        return False
    p = await new_page(b, "loader_pck500", hook=hook500)
    p.allow += ["500", "Failed loading", "Failed to load"]
    await p.pg.goto(URL + "?test=1&stall=3")
    t0 = time.time()
    s = None
    while time.time() - t0 < 90:
        try:
            s = await load_state(p)
        except Exception:
            s = None
        if s and s.get("reload"):
            break
        await p.pg.wait_for_timeout(500)
    check(bool(s and s.get("reload")) and s.get("tries") == 2,
          f"loader: пакет 500 — два автоповтора, потом «Игра не запустилась» и кнопка «Обновить» ({s}, запросов .pck {cnt['pck']})")
    await p.shot("2_pck500")
    await p.ctx.close()

    # обзор 26.11, E5: файла движка (wnb-engine-<хэш>.js) нет — старая index.html из кеша после выкладки. Раньше
    # ReferenceError: Engine is not defined — вечная заставка без автоповтора и кнопки
    js = {"n": 0}

    async def hook_js(r, path):
        if re.search(r"/wnb-engine-[^/]*\.js$", path) and "worklet" not in path:
            js["n"] += 1
            await r.fulfill(status=404, body="not found")
            return True
        return False
    p = await new_page(b, "loader_js404", hook=hook_js)
    p.allow += ["404", "Failed to load", "did not load", "Engine"]
    await p.pg.goto(URL + "?test=1&stall=3")
    t0 = time.time()
    s = None
    while time.time() - t0 < 60:
        try:
            s = await load_state(p)
        except Exception:
            s = None
        if s and s.get("reload"):
            break
        await p.pg.wait_for_timeout(500)
    check(bool(s and s.get("reload")) and s.get("tries") == 2 and js["n"] == 3,
          f"loader: файл движка 404 — два автоповтора, потом сообщение и кнопка «Обновить» ({s}, запросов .js {js['n']})")
    await p.shot("3_js404")
    await p.ctx.close()

    # внешняя проверка 06.12, C3: sessionStorage запрещён (чтение и запись бросают) и движок не грузится — раньше
    # счётчик автоповторов всегда 0, страница перезагружалась без конца, кнопки не было. Теперь: счётчик сохранить
    # негде — автоповтора нет, сразу сообщение и кнопка; страница загружена конечное число раз и больше не грузится
    js = {"n": 0, "index": 0}

    async def hook_nos(r, path):
        if re.search(r"/wnb-engine-[^/]*\.js$", path) and "worklet" not in path:
            js["n"] += 1
            await r.fulfill(status=404, body="not found")
            return True
        if path.endswith("/") or path.endswith("index.html"):
            js["index"] += 1
        return False
    p = await new_page(b, "loader_nosession", hook=hook_nos)
    await p.ctx.add_init_script(NOSS_JS)
    p.allow += ["404", "Failed to load", "did not load", "Engine", "SecurityError", "insecure"]
    await p.pg.goto(URL + "?test=1&stall=3")
    t0 = time.time()
    s = None
    while time.time() - t0 < 60:
        try:
            s = await load_state(p)
        except Exception:
            s = None
        if s and s.get("reload"):
            break
        await p.pg.wait_for_timeout(500)
    n1 = js["index"]
    await p.pg.wait_for_timeout(12000)                   # три порога сторожа (?stall=3) и fetch перед перезагрузкой
    s2 = None
    try:
        s2 = await load_state(p)
    except Exception:
        pass
    check(bool(s and s.get("reload")) and n1 <= AUTO_RELOADS + 1 and js["index"] == n1 and bool(s2 and s2.get("reload")),
          f"loader: sessionStorage запрещён, файл движка 404 — после {n1} загрузок страницы сообщение и кнопка "
          f"«Обновить» ({s}); за 12 с потом страница не перезагружалась (загрузок {js['index']}), кнопка на месте")
    await p.shot("4_nosession")
    await p.ctx.close()


AUTO_RELOADS = 2                                         # автоповторов загрузки в web/shell.html (AUTO)
# sessionStorage запрещён (как в рамке при запрете хранилища): геттер бросает SecurityError
NOSS_JS = """Object.defineProperty(window, 'sessionStorage', { configurable: true,
    get() { throw new DOMException('The operation is insecure.', 'SecurityError'); } });"""


def frames_of(st, key):
    return (st.get("frames", {}).get("sets", {}) or {}).get(key)


# Событие ухода/возврата страницы, как его шлёт браузер (persisted — из bfcache или нет)
PT_JS = """([t, per]) => { let e; try { e = new PageTransitionEvent(t, {persisted: per}); }
  catch (x) { e = new Event(t); Object.defineProperty(e, 'persisted', {value: per}); } window.dispatchEvent(e); }"""


# скрыть / показать страницу: [скрыта (None — вернуть настоящие свойства), послать visibilitychange]
HIDDEN_JS = """([h, fire]) => {
  if (h === null) { delete document.hidden; delete document.visibilityState; return; }
  Object.defineProperty(document, 'hidden', {configurable: true, get: () => h});
  Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => (h ? 'hidden' : 'visible')});
  if (fire) document.dispatchEvent(new Event('visibilitychange')); }"""


async def net_stats(p):
    return json.loads(await p.pg.evaluate("wnbNet.stats()"))


async def net_leave(b):
    """30.11 (внешняя проверка R1, R14): уход со страницы без bfcache (iPhone: блокировка экрана, другое приложение —
    pagehide с persisted=false) и возврат (visibilitychange / pageshow с persisted=false / страница просто жива и видна):
    кадры коляски нового задания докачиваются. beforeunload во время настоящих загрузок кадров (отменённый уход) —
    прерванные запросы не сбой файла: не тратят единственный повтор игры, кадры все приходят, сбоев 0.
    (Раньше net.leaving после pagehide без bfcache оставался true навсегда, а прерванное считалось сбоем.)"""
    slow = {"on": True}

    async def slow_tt(r, path):                        # кадры коляски — по 1,2 с: загрузки «в пути» при уходе
        if slow["on"] and "/frames/turntable/" in path:
            await asyncio.sleep(1.2)
            try:
                await r.continue_()
            except Exception:
                pass
            return True
        return False

    async def active_tt(p, jid):
        """Войти в задание и дождаться, пока кадры коляски качаются (в пути у страницы). → ключ набора."""
        await p.press("Card_" + jid, wait=300)
        st = await p.wait(lambda s: s.get("screen") == "job" and (s.get("net") or {}).get("active", 0) > 0,
                          f"задание {jid}: кадры коляски в пути", 20)
        st = st or await p.state()
        sets = st.get("frames", {}).get("sets") or {}
        key = next((k for k in sets if k.startswith("tt:") and sets[k][0] < sets[k][1]), "")
        return key

    async def full(p, key, secs):
        st = await p.wait(lambda s: key and (frames_of(s, key) or [0, 1])[0] == (frames_of(s, key) or [0, 1])[1],
                          f"кадры {key}", secs, quiet=True)
        return st or await p.state()

    async def hub(p):
        await p.key("Escape", 150)
        await p.key("Escape", 400)
        await p.wait(lambda s: s.get("screen") == "hub", "в мастерскую", 10)

    p = await new_page(b, "net_leave", legacy=SKIP_SEED, hook=slow_tt)
    p.allow += ["Frames: кадры", "at: push_warning", "net::"]
    await p.boot()
    await to_hub(p)
    await p.pg.wait_for_timeout(1500)
    # возврат: visibilitychange (страница видна) — качаем сразу (раньше таймера-страховки)
    for jid, how in (("flat", "visibilitychange"), ("caster", "pageshow"), ("brake", "таймер")):
        key = await active_tt(p, jid)
        f0 = (await net_stats(p)).get("fail")
        await p.pg.evaluate(PT_JS, ["pagehide", False])
        await p.pg.wait_for_timeout(300)
        s1 = await net_stats(p)
        if how == "visibilitychange":
            await p.pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        elif how == "pageshow":
            await p.pg.evaluate(PT_JS, ["pageshow", False])
        await p.pg.wait_for_timeout(900)
        s2 = await net_stats(p)
        st = await full(p, key, 40)
        s3 = await net_stats(p)
        ok = bool(key) and (frames_of(st, key) or [0, 1])[0] == (frames_of(st, key) or [0, 1])[1] \
            and s1.get("active") == 0 and s3.get("fail") == f0
        if how != "таймер":                              # возврат событием — загрузки снова идут сразу (< 1 с)
            ok = ok and s2.get("active", 0) > 0
        check(ok, f"net: pagehide (persisted=false) → {how}: кадры нового задания докачались ({key} "
                  f"{frames_of(st, key)}); после ухода в пути {s1.get('active')} (в очереди {s1.get('queued')}), "
                  f"через 0,9 с после возврата в пути {s2.get('active')}; сбоев было {f0}, стало {s3.get('fail')}")
        await hub(p)
    p.check_console()
    await p.ctx.close()

    # 1.12 (вторая внешняя проверка, Q10): настоящий цикл iPhone — страница скрыта (document.hidden = true,
    # visibilitychange) → pagehide (persisted=false) → долго скрыта → снова видна. Пока скрыта, таймер-страховка ждёт
    # (кадры не качаются); стала видна — событием visibilitychange сразу, без события — таймером (leftAlive)
    p = await new_page(b, "net_hidden", legacy=SKIP_SEED, hook=slow_tt)
    p.allow += ["Frames: кадры", "at: push_warning", "net::"]
    await p.boot()
    await to_hub(p)
    await p.pg.wait_for_timeout(1500)
    for jid, how in (("flat", "visibilitychange"), ("spokes", "таймер")):
        key = await active_tt(p, jid)
        f0 = (await net_stats(p)).get("fail")
        await p.pg.evaluate(HIDDEN_JS, [True, True])         # скрыта (событие — как у браузера, до pagehide)
        await p.pg.evaluate(PT_JS, ["pagehide", False])
        await p.pg.wait_for_timeout(300)
        s1 = await net_stats(p)
        await p.pg.wait_for_timeout(6500)                     # таймер-страховка (4 с, потом каждые 2 с) видит «скрыта»
        sh = await net_stats(p)
        await p.pg.evaluate(HIDDEN_JS, [False, how == "visibilitychange"])
        await p.pg.wait_for_timeout(900 if how == "visibilitychange" else 2600)
        s2 = await net_stats(p)
        st = await full(p, key, 40)
        s3 = await net_stats(p)
        await p.pg.evaluate(HIDDEN_JS, [None, False])         # свойства документа — снова настоящие
        ok = bool(key) and (frames_of(st, key) or [0, 1])[0] == (frames_of(st, key) or [0, 1])[1] \
            and s1.get("active") == 0 and sh.get("active") == 0 and sh.get("ok") == s1.get("ok") \
            and (s2.get("active", 0) > 0 or s2.get("ok", 0) > sh.get("ok", 0)) and s3.get("fail") == f0
        check(ok, f"net: скрыта → pagehide → 6,8 с скрыта → видна ({how}): пока скрыта — в пути {sh.get('active')}, "
                  f"пришло {sh.get('ok', 0) - s1.get('ok', 0)}; после возврата в пути {s2.get('active')}, пришло "
                  f"{s2.get('ok', 0) - sh.get('ok', 0)}; кадры докачались ({key} {frames_of(st, key)}); сбоев было {f0}, "
                  f"стало {s3.get('fail')}")
        await hub(p)
    p.check_console()
    await p.ctx.close()

    # beforeunload (уход отменили: mailto:, загрузка файла, «остаться на странице») во время НАСТОЯЩИХ загрузок кадров,
    # дважды: прерванные запросы возвращаются в очередь страницы — повтор игры не тратится, сбоев нет, кадры все
    p = await new_page(b, "net_bu", legacy=SKIP_SEED, hook=slow_tt)
    p.allow += ["Frames: кадры", "at: push_warning", "net::"]
    await p.boot()
    await to_hub(p)
    await p.pg.wait_for_timeout(1500)
    key = await active_tt(p, "flat")
    f0 = (await net_stats(p)).get("fail")
    cut = []
    for k in range(2):
        s = await net_stats(p)
        if s.get("active", 0) == 0:                    # между волнами — дождаться, пока снова качается
            for _ in range(40):
                await p.pg.wait_for_timeout(100)
                s = await net_stats(p)
                if s.get("active", 0) > 0:
                    break
        cut.append(s.get("active"))
        await p.pg.evaluate("window.dispatchEvent(new Event('beforeunload'))")
        await p.pg.wait_for_timeout(3600)                # возобновление через 3 с
    st = await full(p, key, 60)
    s3 = await net_stats(p)
    check(bool(key) and (frames_of(st, key) or [0, 1])[0] == (frames_of(st, key) or [0, 1])[1] and s3.get("fail") == f0
          and min(cut) > 0,
          f"net: beforeunload ×2 во время загрузок кадров (в пути было {cut}) — все кадры пришли ({key} "
          f"{frames_of(st, key)}), сбоев было {f0}, стало {s3.get('fail')} (прерванное уходом — не сбой файла)")
    p.check_console()
    await p.ctx.close()


async def sc_netfail(b):
    """Сбои сети при подгрузке кадров: зависшие запросы (тайм-аут страницы), «200 + HTML» вместо WebP, сеть пропала
    и вернулась (петли догружаются при следующем входе в задание)."""
    async def hang6(r, path):
        if re.search(r"/frames/anim/barty_wave/0[0-5]\.webp", path):
            await asyncio.sleep(60)
            try:
                await r.abort()
            except Exception:
                pass
            return True
        return False
    p = await new_page(b, "net_hang", legacy=SKIP_SEED, hook=hang6)
    p.allow += ["Frames: кадры", "at: push_warning", "net::"]
    await p.boot()
    await to_hub(p)
    await p.press("Card_flat", wait=1200)
    await p.wait(lambda s: s.get("screen") == "job", "задание", 15)
    st = await p.wait(lambda s: (frames_of(s, "tt:chair_basic.png") or [0, 1])[0] == (frames_of(s, "tt:chair_basic.png") or [0, 1])[1],
                      "кадры коляски при 6 зависших запросах", 45)
    check(bool(st), f"net: 6 зависших запросов не мешают кадрам коляски ({frames_of(st, 'tt:chair_basic.png')}, "
                    f"тайм-аутов страницы {st.get('net', {}).get('timeouts')})")
    await p.ctx.close()

    # 30.11: зависает ОДИН запрос (первый 00.webp Барти), остальные отвечают. Раньше таймер у всех запросов был общий
    # (var tm в цикле pump): завершившийся запрос снимал таймер самого нового, зависший не прерывался до конца сеанса, а
    # таймеры готовых запросов через 18 с всё равно срабатывали — timeouts в статистике рос от каждого из них
    hang1 = {"n": 0, "req": 0}

    async def hang_one(r, path):
        if "hang6b=" in r.request.url:                 # второй случай (ниже): зависает только последний из шести
            if "hang6b=5" not in r.request.url:
                return False
            await asyncio.sleep(60)
            try:
                await r.abort()
            except Exception:
                pass
            return True
        if path.endswith("/frames/anim/barty_wave/00.webp"):
            hang1["req"] += 1
            if hang1["n"] == 0:
                hang1["n"] += 1
                await asyncio.sleep(60)
                try:
                    await r.abort()
                except Exception:
                    pass
                return True
        return False
    p = await new_page(b, "net_hang1", legacy=SKIP_SEED, hook=hang_one)
    p.allow += ["Frames: кадры", "at: push_warning", "net::"]
    await p.boot()
    # тайм-аут страницы 18 с (NET_TIMEOUT) + повтор файла игрой; 45 с — с запасом, но меньше 60 с «висения»
    st = await p.wait(lambda s: (frames_of(s, "loop:barty_wave") or [0, 1])[0] == 36,
                      "Барти при одном зависшем запросе", 45, quiet=True)
    await p.pg.wait_for_timeout(2000)
    st = await p.state()
    net = st.get("net", {})
    check(hang1["n"] == 1 and hang1["req"] >= 2 and (frames_of(st, "loop:barty_wave") or [0, 1])[0] == 36
          and net.get("timeouts") == 1 and net.get("active") == 0,
          f"net: один зависший запрос прерван своим таймером и повторён, тайм-аутов страницы ровно 1 "
          f"(timeouts={net.get('timeouts')}, active={net.get('active')}, запросов 00.webp {hang1['req']}, "
          f"Барти {frames_of(st, 'loop:barty_wave')})")

    # Шесть запросов, начатых ОДНИМ вызовом pump(): так бывает после отменённого ухода (beforeunload без перехода —
    # через 3 с качаем всё накопленное) или возврата из bfcache. Раньше у них был общий таймер (var tm в цикле): каждый
    # завершившийся снимал таймер последнего — последний, зависший, не прерывался (место загрузки занято до конца
    # сеанса), а таймеры пяти готовых через 18 с срабатывали впустую (timeouts += 5)
    t_before = json.loads(await p.pg.evaluate("wnbNet.stats()")).get("timeouts")
    await p.pg.evaluate("(()=>{window.dispatchEvent(new Event('beforeunload')); for (let k = 0; k < 6; k++) "
                        "wnbNet.get('frames/anim/barty_wave/0' + k + '.webp?hang6b=' + k);})()")
    await p.pg.wait_for_timeout(3000 + 18000 + 4000)   # возобновление через 3 с + NET_TIMEOUT + запас
    ns = json.loads(await p.pg.evaluate("wnbNet.stats()"))
    check(t_before == 1 and ns.get("timeouts") == 2 and ns.get("active") == 0,
          f"net: шесть запросов одного вызова pump, один завис — прерван своим таймером, готовые не считаются "
          f"тайм-аутами (тайм-аутов было {t_before}, стало {ns.get('timeouts')}, ждём 2; в пути {ns.get('active')}, ждём 0)")
    await p.ctx.close()

    await net_leave(b)

    async def garbage(r, path):
        if path.endswith("/frames/anim/barty_wave/03.webp"):
            await r.fulfill(status=200, content_type="image/webp", body="<html>not found</html>")
            return True
        return False
    p = await new_page(b, "net_garbage", legacy=SKIP_SEED, hook=garbage)
    p.allow += ["Frames: кадры", "at: push_warning"]
    await p.boot()
    await p.pg.wait_for_timeout(6000)
    await to_hub(p)
    await p.press("Card_flat", wait=1200)
    st = await p.wait(lambda s: (frames_of(s, "tt:chair_basic.png") or [0, 1])[0] == 36, "кадры коляски", 30)
    corrupt = [c for c in p.console if "ERR_FILE_CORRUPT" in c or "webp_load" in c]
    want_mode = "godot" if await p.pg.evaluate("!window.OffscreenCanvas") else "worker"   # WebKit: распаковывает игра
    check(st.get("net", {}).get("mode") == want_mode and not corrupt,
          f"net: «200 + HTML» вместо кадра — сбой одного файла, фоновая распаковка осталась "
          f"(mode={st.get('net', {}).get('mode')}, битых {st.get('net', {}).get('bad')}, ERR_FILE_CORRUPT в консоли: {len(corrupt)})")
    await p.ctx.close()

    # обзор 26.11, E4: уходим из задания, пока кадры коляски ещё качаются (медленная сеть), ×6 — у страницы в очереди
    # остаются адреса, которые она выкидывает (wnbNet.drop); раньше игра считала их «в пути» навсегда, и после ~4 раз
    # кадры следующей коляски (и петли) не запрашивались вовсе
    slow = {"on": True}

    async def slow_tt(r, path):
        if slow["on"] and "/frames/turntable/" in path:
            await asyncio.sleep(2.5)
            try:
                await r.continue_()
            except Exception:
                pass
            return True
        return False
    p = await new_page(b, "net_flip", legacy=SKIP_SEED, hook=slow_tt)
    p.allow += ["Frames: кадры", "at: push_warning", "net::"]
    await p.boot()
    await to_hub(p)
    dropped = 0
    for k in range(6):
        jid = ("flat", "caster")[k % 2]
        await p.press("Card_" + jid, wait=200)
        st = await p.wait(lambda s: s.get("screen") == "job" and (s.get("net") or {}).get("queued", 0) > 0,
                          f"задание {jid}: кадры коляски в очереди страницы", 15)
        dropped += 1 if st else 0
        await p.key("Escape", 150)
        await p.key("Escape", 400)
        await p.wait(lambda s: s.get("screen") == "hub", "в мастерскую", 10)
    slow["on"] = False
    await p.press("Card_brake", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "job", "задание brake", 15)
    key = next((k for k in (st.get("frames", {}).get("sets") or {}) if k.startswith("tt:")), "")
    st = await p.wait(lambda s: key and (frames_of(s, key) or [0, 1])[0] == (frames_of(s, key) or [0, 1])[1],
                      "кадры коляски после листания", 40, quiet=True) or await p.state()
    check(dropped == 6 and bool(key) and (frames_of(st, key) or [0, 1])[0] == (frames_of(st, key) or [0, 1])[1],
          f"net: листаем коляски во время загрузки ×6 (ушли с очередью у страницы {dropped} раз) — кадры следующей "
          f"всё равно приходят ({key} {frames_of(st, key)}, в пути у игры {st.get('frames', {}).get('inflight')})")
    p.check_console()
    await p.ctx.close()

    p = await new_page(b, "net_offline", legacy=SKIP_SEED)
    p.allow += ["Frames: кадры", "at: push_warning", "net::", "Failed to load"]
    await p.boot()
    await to_hub(p)
    await p.pg.wait_for_timeout(2000)
    await p.ctx.set_offline(True)
    await p.press("Card_flat", wait=1200)
    await p.wait(lambda s: s.get("screen") == "job", "задание без сети", 15)
    await p.pg.wait_for_timeout(6000)
    st = await p.state()
    info(f"net offline: без сети {st.get('frames', {}).get('sets')}")
    await p.key("Escape", 300)
    await p.key("Escape", 800)
    await p.wait(lambda s: s.get("screen") == "hub", "в мастерскую", 10)
    await p.ctx.set_offline(False)
    await p.pg.wait_for_timeout(500)
    await p.press("Card_flat", wait=1200)
    keys = ("tt:chair_basic.png", "loop:ride_martin", "loop:magic_martin")

    def full(s):
        return all((frames_of(s, k) or [0, 1])[0] == (frames_of(s, k) or [0, 1])[1] for k in keys)
    st = await p.wait(full, "кадры и петли после возврата сети", 40, quiet=True)
    st = st or await p.state()
    check(full(st), f"net: сеть вернулась — при следующем входе в задание коляска и петли проезда/волшебства догрузились "
                    f"({[frames_of(st, k) for k in keys]})")
    await p.shot("back_online")
    await p.ctx.close()


FS_STAGES = ["title", "hub", "intro_1", "intro_5", "job_flat_diagnose", "job_flat_repair", "mini_pump", "mini_gap",
             "mini_ping", "mini_meter", "ride_martin", "result_lift", "hub_done", "garage", "garage_open", "ending",
             "credits", "feedback_general", "help", "settings_sound", "settings_game", "guild_open", "tech_ops",
             "tech_mini", "tech_result", "exam_ticket", "exam_passed", "seat_fit_troll", "seat_lessons"]


async def exitfs_rect(p):
    return await p.pg.evaluate("(()=>{const x=document.getElementById('wnb-exitfs'); if(!x) return null; const r="
                               "x.getBoundingClientRect(); return [getComputedStyle(x).display, r.left, r.top, r.width, "
                               "r.height, x.textContent]})()")


async def sc_fsexit(b):
    """Компьютер, полный экран (окно = экран, как F11): надпись «✖ Выйти из полного экрана (Esc)» видна 4 с после входа
    и пока указатель у верхнего края; в остальное время не закрывает ни одной кнопки игры ни на одном экране при
    1280×720, 1366×768, 1920×1080; после нажатия на неё клавиши снова у игры (фокус — холсту)."""
    for w, h in ((1280, 720), (1366, 768), (1920, 1080)):
        p = await new_page(b, f"fsexit_{w}", w=w, h=h, legacy=SKIP_SEED)
        if not CHROMIUM:                                  # «окно = экран» (F11): Firefox/WebKit без окна экран не подгоняют
            await p.ctx.add_init_script(f"window.__wnbS = {{width: {w}, height: {h}, availWidth: {w}, availHeight: {h}}};")
        await p.boot()
        r = await exitfs_rect(p)
        es = await p.pg.evaluate("window.wnbExitFs ? wnbExitFs.state() : null")
        # 4 с отсчитываются с загрузки страницы: Firefox без окна грузит игру ~5 с — к титулу надпись уже погасла
        check(bool(r) and (r[0] == "block" or (es or {}).get("until", 0) > 0),
              f"fsexit {w}×{h}: при входе в полный экран надпись видна ({r}; показ до {es})")
        await p.pg.mouse.move(w / 2, h / 2)
        await p.pg.wait_for_timeout(4500)
        hits, shown = [], []
        for s in FS_STAGES:
            await p.pg.evaluate("(n) => { window.wnbStaged = ''; window.wnbStage(n); }", s)
            for _ in range(60):
                if await p.pg.evaluate("window.wnbStaged || ''") == s:
                    break
                await p.pg.wait_for_timeout(250)
            await p.pg.wait_for_timeout(600)
            st = await p.state()
            r = await exitfs_rect(p)
            if r[0] != "none":
                shown.append(s)
                for bt in st.get("buttons", []):
                    x0, y0 = await p.at(bt[1], bt[2])
                    x1, y1 = await p.at(bt[1] + bt[3], bt[2] + bt[4])
                    if x0 < r[1] + r[3] and x1 > r[1] and y0 < r[2] + r[4] and y1 > r[2]:
                        hits.append((s, bt[0]))
            if s == "garage":
                await p.shot("garage")
        check(not hits and not shown, f"fsexit {w}×{h}: надпись не видна и не закрывает кнопок на {len(FS_STAGES)} экранах "
                                      f"(видна на {shown}, закрывает {hits})")
        await p.pg.mouse.move(w / 2, 2)
        await p.pg.wait_for_timeout(700)
        r = await exitfs_rect(p)
        check(r[0] == "block" and r[2] <= 1, f"fsexit {w}×{h}: указатель у верхнего края — надпись появилась сверху ({r})")
        if w == 1280:
            await p.shot("garage_reveal")
        await p.ctx.close()
    # фокус после нажатия
    p = await new_page(b, "fsexit_focus", legacy=SKIP_SEED)
    await p.boot()
    await to_hub(p)
    await p.pg.mouse.move(640, 2)
    await p.pg.wait_for_timeout(500)
    r = await exitfs_rect(p)
    await p.pg.mouse.click(r[1] + r[3] / 2, r[2] + r[4] / 2)
    await p.pg.wait_for_timeout(500)
    act = await p.pg.evaluate("document.activeElement.id || document.activeElement.tagName")
    k0 = (await p.state()).get("kb")
    await p.key("ArrowDown", 300)
    await p.key("ArrowDown", 300)
    k1 = (await p.state()).get("kb")
    check(act == "canvas" and k1 and k1 != k0, f"fsexit: после нажатия надписи фокус у холста ({act}), стрелки работают ({k0} → {k1})")
    await p.ctx.close()


async def sc_resparam(b):
    """?res= разбирается строго: мусор (1e3, 0.5, -5, 99) — по умолчанию (1080), 720 и 0 — как заданы."""
    for q, want in (("1e3", 1080), ("0.5", 1080), ("-5", 1080), ("99", 1080), ("720", 720), ("0", 0)):
        p = await new_page(b, "res_" + q.replace(".", "_"), legacy=SKIP_SEED)
        await p.boot("&res=" + q)
        cap = await p.pg.evaluate("window.wnbRes.cap")
        c = await p.canvas()
        check(cap == want and c[4] >= 640, f"res: ?res={q} → потолок {cap} (ждали {want}), холст {c[4]}×{c[5]}")
        await p.ctx.close()


# ---------------- хвосты аудита 20.11 (блок 3, 21.11) ----------------

async def sc_zoom(b):
    """Масштаб страницы браузера 50–300 % × dpr экрана 1 / 1,5 / 2 × ?res= (по умолчанию, 720, 0). Масштаб z в
    браузере = окно в CSS-пикселях / z и devicePixelRatio × z: окно 1280×720 физ. → CSS (1280/z)×(720/z), dpr d·z.
    Холст — на всё окно, буфер = CSS × эффективный dpr (потолок ?res=), картинка 16:9 целиком, нажатие «начать»
    попадает в кнопку (мастерская)."""
    for z in (0.5, 1.0, 1.5, 2.0, 3.0):
        for d in (1.0, 1.5, 2.0):
            for q in ("", "720", "0"):
                if z == 1.5 and q:                        # 1,5 — только по умолчанию
                    continue
                w, h = round(1280 / z), round(720 / z)
                dpr = d * z
                p = await new_page(b, f"zoom_{int(z * 100)}_{d}_{q or 'def'}", w=w, h=h, dpr=dpr, legacy=SKIP_SEED)
                p.allow.append("ERR_NO_BUFFER_SPACE")         # Windows: буфер сокетов локального сервера (как в screens)
                await p.boot("&res=" + q if q else "")
                c = await p.canvas()
                cap = {"": 1080, "720": 720, "0": 0}[q]
                gh = min(h, w * 9 / 16)
                eff = dpr if not cap or gh * dpr <= cap else max(1.0 if not q else 0.25, min(dpr, cap / gh))
                okbuf = abs(c[4] - round(w * eff)) <= 1 and abs(c[5] - round(h * eff)) <= 1
                full = abs(c[2] - w) < 2 and abs(c[3] - h) < 2
                await title_ready(p)
                await p.press("Start", wait=1200)
                st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская", 10, quiet=True)
                check(okbuf and full and bool(st),
                      f"{p.name}: масштаб {z * 100:.0f} %, dpr экрана {d}, res {q or 'по умолч.'}: CSS {c[2]:.0f}×{c[3]:.0f} "
                      f"(окно {w}×{h}), буфер {c[4]}×{c[5]} (ждали {round(w * eff)}×{round(h * eff)}, dpr {dpr:g} → "
                      f"{eff:.2f}), «начать» попало: {bool(st)}")
                if (z, d) in ((0.5, 1.0), (3.0, 2.0), (2.0, 1.5)) and not q:
                    await p.shot("hub")
                p.check_console()
                await p.ctx.close()


def assign_seed():
    """Сохранение game.py с активным незаконченным заданием (tests/saves/assign_active: caster, brake + seat_troll)."""
    return {"save.json": open(os.path.join(GODOT, "tests", "saves", "assign_active.save.json"), encoding="utf-8").read()}


async def sc_assign(b):
    """Ссылка-задание при уже активном другом задании (game.py start_assignment: другой id — заново, тот же — с места):
    1) без ссылки — при входе в мастерскую окно «продолжить задание или обычная игра» (отступление Godot, 12.11);
    2) при открытом окне в ту же вкладку — ссылка с другим заданием: новое задание, окна нет, в мастерской его пункты;
    3) пункт нового задания пройден; «Назад» браузера (адрес без ссылки) — то же задание, вопрос «продолжить» о нём;
    4) «Вперёд» (та же ссылка) — задание с места, пройденный пункт на месте."""
    p = await new_page(b, "assign", legacy_raw=assign_seed())
    await p.boot()
    await to_hub(p)
    st = await p.wait(lambda s: s.get("share_dlg") == "resume", "окно «продолжить задание»", 10)
    old = st.get("assign")
    check(st.get("share_dlg") == "resume" and bool(old), f"{p.name}: без ссылки — окно «продолжить задание» ({old})")
    await p.shot("1_resume")
    link = "&jobs=flat,spokes&from=" + urllib.parse.quote("Боб")
    await p.boot(link)
    st = await p.wait(lambda s: s.get("assign") and s.get("assign") != old, "новое задание из ссылки", 15)
    new = st.get("assign")
    await title_ready(p)
    await p.press("Start", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 10)
    await p.pg.wait_for_timeout(800)
    st = await p.state()
    names = [x[0] for x in st.get("buttons", [])]
    check(bool(new) and new != old and st.get("share_dlg") == "" and "Card_flat" in names and "Card_spokes" in names
          and "Card_caster" not in names,
          f"{p.name}: ссылка при открытом окне и другом активном задании — новое задание {new} (было {old}), окна нет, "
          f"пункты {[n for n in names if n.startswith('Card_')]}")
    st = await job_to_hub(p, "flat")
    check("flat" in st.get("assign_done", []), f"{p.name}: пункт flat задания пройден ({st.get('assign_done')})")
    await p.pg.wait_for_timeout(800)
    await p.pg.go_back()
    st = await p.wait(lambda s: s.get("screen") in ("title", "hub"), "«Назад» браузера", 60)
    if st.get("screen") == "title":
        await to_hub(p)
    st = await p.wait(lambda s: s.get("share_dlg") == "resume", "после «Назад» — окно «продолжить»", 10, quiet=True) \
        or await p.state()
    check(st.get("assign") == new and "flat" in st.get("assign_done", []),
          f"{p.name}: «Назад» (адрес без ссылки) — задание {st.get('assign')} с пройденным {st.get('assign_done')}, "
          f"окно «{st.get('share_dlg')}»")
    await p.pg.go_forward()
    st = await p.wait(lambda s: s.get("screen") in ("title", "hub"), "«Вперёд» браузера", 60)
    await p.pg.wait_for_timeout(800)
    st = await p.state()
    check(st.get("assign") == new and "flat" in st.get("assign_done", []) and st.get("share_dlg") != "resume",
          f"{p.name}: «Вперёд» (та же ссылка) — то же задание с места: {st.get('assign')}, пройдено {st.get('assign_done')}")
    p.check_console()
    await p.ctx.close()


PAD_JS = """
(() => {
  // геймпад для проверки: navigator.getGamepads и события gamepadconnected/disconnected — как у настоящего
  const pads = window.__pads = [null, null, null, null];
  navigator.getGamepads = () => pads.slice();
  const ev = (n, g) => { const e = new Event(n); Object.defineProperty(e, 'gamepad', { value: g }); window.dispatchEvent(e); };
  window.__padConnect = (i) => {
    const g = { id: 'Test pad (STANDARD GAMEPAD Vendor: 045e Product: 028e)', index: i, connected: true, mapping: 'standard',
      timestamp: performance.now(), axes: [0, 0, 0, 0], vibrationActuator: null,
      buttons: Array.from({ length: 17 }, () => ({ pressed: false, touched: false, value: 0 })) };
    pads[i] = g; ev('gamepadconnected', g);
  };
  window.__padBtn = (i, b, down) => { const g = pads[i]; if (!g) return;
    g.buttons[b] = { pressed: down, touched: down, value: down ? 1 : 0 }; g.timestamp = performance.now(); };
  window.__padDrop = (i) => { const g = pads[i]; if (!g) return; g.connected = false; pads[i] = null; ev('gamepaddisconnected', g); };
})();
"""


async def sc_pad(b):
    """Геймпад подключили после старта (подсказка, как game.py pad_action «added»), крестовина ходит по пунктам; держат
    «вниз» и выдёргивают геймпад — повтор стрелки останавливается (JOYDEVICEREMOVED → PAD["dir"] = None); игра живёт,
    клавиатура работает; подключили снова — снова работает."""
    p = await new_page(b, "pad", legacy=SKIP_SEED)
    await p.ctx.add_init_script(PAD_JS)
    await p.boot()
    await to_hub(p)
    await p.pg.wait_for_timeout(600)
    await p.pg.evaluate("__padConnect(0)")
    await p.pg.wait_for_timeout(700)
    st = await p.state()
    check("Геймпад подключён" in st.get("toast", ""), f"{p.name}: подключили после старта — подсказка «{st.get('toast')}»")
    await p.pg.evaluate("__padBtn(0, 13, true)")          # крестовина вниз — держим
    await p.pg.wait_for_timeout(120)
    await p.fresh((await p.state()).get("t", 0))         # состояние — после первого нажатия (раз в 0,25 с)
    k1 = (await p.state()).get("kb")
    await p.pg.wait_for_timeout(1500)
    k2 = (await p.state()).get("kb")
    check(bool(k1) and k2 != k1, f"{p.name}: крестовина вниз — пункт {k1}, держим — повтор ({k2})")
    await p.pg.evaluate("__padDrop(0)")                   # выдернули, не отпустив
    await p.pg.wait_for_timeout(500)
    seq = []
    for _ in range(8):
        seq.append((await p.state()).get("kb"))
        await p.pg.wait_for_timeout(300)
    check(len(set(seq)) == 1, f"{p.name}: геймпад отключили с зажатой крестовиной — повтор остановился ({seq})")
    await p.key("ArrowDown", 300)
    k3 = (await p.state()).get("kb")
    check(k3 != seq[-1], f"{p.name}: после отключения клавиатура работает ({seq[-1]} → {k3})")
    await p.pg.evaluate("__padConnect(0)")
    await p.pg.wait_for_timeout(500)
    await p.pg.evaluate("__padBtn(0, 13, true)")
    await p.pg.wait_for_timeout(200)
    await p.pg.evaluate("__padBtn(0, 13, false)")
    await p.pg.wait_for_timeout(400)
    k4 = (await p.state()).get("kb")
    check(k4 != k3, f"{p.name}: подключили снова — крестовина работает ({k3} → {k4})")
    st = await p.state()
    check(st.get("screen") == "hub", f"{p.name}: игра живёт ({st.get('screen')})")
    p.check_console()
    await p.ctx.close()


HIDE_JS = """(h) => { Object.defineProperty(document, 'hidden', { configurable: true, get: () => h });
    Object.defineProperty(document, 'visibilityState', { configurable: true, get: () => h ? 'hidden' : 'visible' });
    document.dispatchEvent(new Event('visibilitychange')); }"""


async def background(p, secs):
    """Вкладка в фоне secs секунд: страница скрыта (visibilitychange) и заморожена (CDP Page.setWebLifecycleState —
    как Chrome замораживает фоновые вкладки: ни таймеров, ни кадров), потом снова видна."""
    await p.pg.evaluate(HIDE_JS, True)
    cdp = await p.ctx.new_cdp_session(p.pg)
    await cdp.send("Page.setWebLifecycleState", {"state": "frozen"})
    await asyncio.sleep(secs)
    await cdp.send("Page.setWebLifecycleState", {"state": "active"})
    await cdp.detach()
    await p.pg.evaluate(HIDE_JS, False)


async def sc_bg(b):
    """Вкладка в фоне посреди мини-игры (насос) и посреди проезда (WNB_BG_SECS, по умолчанию 70 с): после возврата —
    та же мини-игра с тем же давлением и кнопки работают; проезд доезжает до конца, итог открывается; музыка на паузе,
    пока вкладка скрыта, и снова играет; ошибок в консоли нет. Только Chromium (CDP)."""
    if not CHROMIUM:
        return skip_cdp("bg")
    secs = float(os.environ.get("WNB_BG_SECS", "70"))
    p = await new_page(b, "bg", legacy=SKIP_SEED)
    await p.boot()
    await to_hub(p)
    await p.press("Card_flat", wait=1200)
    await p.wait(lambda s: s.get("screen") == "job", "задание", 15)
    st = await follow_hints(p, lambda s: bool(s.get("mini")), 180)
    v0 = (st.get("mini") or {}).get("value")
    await p.press("Pump", wait=600)
    st = await p.state()
    v1 = (st.get("mini") or {}).get("value")
    mus0 = await p.pg.evaluate("wnbMusic.state()")
    await p.pg.evaluate(HIDE_JS, True)
    await p.pg.wait_for_timeout(300)
    mus_h = await p.pg.evaluate("wnbMusic.state()")
    await p.pg.evaluate(HIDE_JS, False)
    t0 = time.time()
    await background(p, secs)
    await p.pg.wait_for_timeout(1500)
    st = await p.state()
    m = st.get("mini") or {}
    mus1 = await p.pg.evaluate("wnbMusic.state()")
    info(f"{p.name}: фон {time.time() - t0:.0f} с посреди насоса: худший кадр после возврата {st.get('worst_ms')} мс, "
         f"музыка {mus0.split(' ')[0]} → скрыта {mus_h.split(' ')[0]} → {mus1.split(' ')[0]}")
    check(m.get("kind") == "pump" and m.get("value") == v1,
          f"{p.name}: после фона — та же мини-игра, давление {v1} → {m.get('value')} (до нажатия {v0})")
    check(mus_h.startswith("paused") and mus1.startswith("playing"),
          f"{p.name}: музыка в фоне на паузе и снова играет ({mus_h[:7]} → {mus1[:7]})")
    await p.shot("1_after_bg_pump")
    st = await follow_hints(p, lambda s: s.get("phase") == "test", 180)
    await p.press("TestDrive")
    await p.wait(lambda s: (s.get("ride") or {}).get("riding"), "проезд", 10)
    await p.pg.wait_for_timeout(700)
    await background(p, secs)
    st = await p.wait(lambda s: s.get("ride_done"), "проезд закончился после фона", 20)
    check(bool(st.get("ride_done")), f"{p.name}: проезд после фона доехал ({(st.get('ride') or {})})")
    await p.press("TestDrive", wait=50)
    st = await p.wait(lambda s: s.get("screen") == "result", "итог после фона", 15)
    check(st.get("screen") == "result", f"{p.name}: итог задания открылся")
    await p.shot("2_after_bg_ride")
    p.check_console()
    await p.ctx.close()


# ---------------- музыка: выключение и громкость (iPhone, 27.11) ----------------

# как iOS: HTMLMediaElement.volume из скрипта не задаётся — запись пропускается, чтение всегда 1
IOS_VOLUME_JS = """
(() => {
  window.__volSets = 0;
  Object.defineProperty(HTMLMediaElement.prototype, 'volume', { configurable: true,
    get() { return 1; }, set(v) { window.__volSets++; } });
})();
"""
# контекст, в который страница подключила <audio> (createMediaElementSource) — чтобы тест мог его приостановить
MUS_CTX_JS = """
(() => {
  const AC = window.AudioContext || window.webkitAudioContext;
  if (!AC || !AC.prototype.createMediaElementSource) return;
  const f = AC.prototype.createMediaElementSource;
  AC.prototype.createMediaElementSource = function () { window.__musCtx = this; return f.apply(this, arguments); };
})();
"""


async def mus_info(p):
    return json.loads(await p.pg.evaluate("wnbMusic.info()"))


async def mus_wait(p, pred, secs=6.0):
    """info() музыки, на котором pred истинно (или последнее за secs)."""
    t0 = time.time()
    m = await mus_info(p)
    while time.time() - t0 < secs and not pred(m):
        await p.pg.wait_for_timeout(150)
        m = await mus_info(p)
    return m


async def mus_playing(p, secs=10.0):
    t0 = time.time()
    s = await p.pg.evaluate("wnbMusic.state()")
    while time.time() - t0 < secs and not s.startswith("playing"):
        await p.pg.wait_for_timeout(200)
        s = await p.pg.evaluate("wnbMusic.state()")
    return s


async def mus_stage(p, kv):
    await p.pg.evaluate("(n) => window.wnbStage(n)", "set:" + kv)
    await p.pg.wait_for_timeout(400)


async def music_run(b, label, query="", ios=False, expect="element"):
    """Одна страница: жест → музыка играет; M выключает (muted, у пути gain — gain≈0) и включает; ползунки музыки и
    общей в 0 → muted; уровень vol следует за настройкой (= Audio.music_level() игры); путь gain — скрыть и вернуть
    вкладку, pagehide/pageshow: музыка снова играет, контекст running."""
    p = await new_page(b, f"music_{label}", legacy=SKIP_SEED)
    if ios:
        await p.ctx.add_init_script(IOS_VOLUME_JS)
    await p.ctx.add_init_script(MUS_CTX_JS)
    await p.boot(query)
    m0 = await mus_info(p)
    info(f"{p.name}: до жеста: {m0}")
    has_ac = await p.pg.evaluate("!!(window.AudioContext || window.webkitAudioContext)")
    planned = expect                                        # что страница должна решить (want_gain) до жеста
    if expect == "gain" and not has_ac:
        # WebKit Playwright под Windows собран без WebAudio (нет AudioContext вовсе; в Safari он есть) — путь gain здесь
        # не проверить; проверяется запасной путь: элемент играет напрямую, выключение — через muted
        info(f"{p.name}: в этом браузере ({BROWSER}) нет AudioContext — путь gain не проверить, ждём запасной путь element")
        expect = "element"
    if ios:
        check(m0["settable"] is False and m0["want_gain"] == (planned == "gain"),
              f"{p.name}: страница сама поняла, что громкость не задаётся (settable={m0['settable']}, "
              f"want_gain={m0['want_gain']})")
    await to_hub(p)                                         # нажатия «Начать» — жесты игрока
    s = await mus_playing(p)
    check(s.startswith("playing"), f"{p.name}: после жеста музыка играет ({s[:60]})")
    m = await mus_wait(p, lambda m: m["mode"] == expect and (expect != "gain" or m["ctx"] == "running"))
    info(f"{p.name}: после жеста: {m}")
    check(m["mode"] == expect, f"{p.name}: путь громкости {m['mode']} (ждали {expect})")
    if not has_ac and m0["want_gain"]:
        check(m["err"] == "no AudioContext", f"{p.name}: нет AudioContext — страница не упала, причина записана "
                                             f"(err «{m['err']}»)")
    if expect == "gain":
        check(m["ctx"] == "running", f"{p.name}: AudioContext после жеста — {m['ctx']}")
    check(m["muted"] is False and m["vol"] > 0, f"{p.name}: звук включён: muted={m['muted']}, vol={m['vol']}")

    def level_ok(m):                                         # уровень дошёл туда, куда ведёт путь
        if m["mode"] == "gain":
            return m["gain"] is not None and abs(m["gain"] - m["vol"]) < 0.02
        if m["settable"]:
            return m["el_vol"] is not None and abs(m["el_vol"] - m["vol"]) < 0.002
        return True                                         # iOS без gain: регулировки нет, только muted
    m = await mus_wait(p, level_ok, 3)
    check(level_ok(m), f"{p.name}: уровень дошёл до {m['mode']}: vol {m['vol']}, gain {m['gain']}, "
                       f"volume элемента {m['el_vol']}")
    # M — выключить звук
    await p.pg.mouse.move(5, 5)
    await p.key("m", 500)
    st = await p.state()
    m = await mus_wait(p, lambda m: m["muted"] and (m["mode"] != "gain" or (m["gain"] or 0) < 0.01), 3)
    check(st.get("sound") is False and m["muted"] is True and m["vol"] == 0,
          f"{p.name}: M — звук выключен: sound={st.get('sound')}, muted={m['muted']}, vol={m['vol']}")
    if CHROMIUM:                                            # Firefox/WebKit: MUTE_JS держит элемент muted всегда
        check(m["el_muted"] is True, f"{p.name}: у элемента <audio> muted={m['el_muted']}")
    if m["mode"] == "gain":
        check((m["gain"] or 0) < 0.01, f"{p.name}: выключено — gain {m['gain']} ≈ 0")
    await p.key("m", 500)
    m = await mus_wait(p, lambda m: not m["muted"] and level_ok(m) and (m["mode"] != "gain" or (m["gain"] or 0) > 0.01), 3)
    st = await p.state()
    check(st.get("sound") is True and m["muted"] is False and m["vol"] > 0,
          f"{p.name}: M снова — звук включён: sound={st.get('sound')}, muted={m['muted']}, vol={m['vol']}")
    if CHROMIUM:
        check(m["el_muted"] is False, f"{p.name}: у элемента <audio> muted={m['el_muted']}")
    if m["mode"] == "gain":
        check((m["gain"] or 0) > 0.01 and level_ok(m), f"{p.name}: включено — gain {m['gain']} = vol {m['vol']}")
    # ползунки: музыка, общая
    for key in ("music", "master"):
        await mus_stage(p, f"vol_{key}=0")
        m = await mus_wait(p, lambda m: m["muted"], 3)
        check(m["muted"] is True and m["vol"] == 0, f"{p.name}: ползунок «{key}» в 0 — muted={m['muted']}, vol={m['vol']}")
        await mus_stage(p, f"vol_{key}=1")
    lv = {}
    for x in (0.6, 0.3):
        await mus_stage(p, f"vol_music={x}")
        m = await mus_wait(p, level_ok, 3)
        st = await p.state()
        lv[x] = (m["vol"], st.get("music_lvl", -1), m)
    a, b2 = lv[0.6][0], lv[0.3][0]
    check(not lv[0.3][2]["muted"] and abs(a - lv[0.6][1]) < 0.03 and abs(b2 - lv[0.3][1]) < 0.03 and a > 0
          and 0.4 < b2 / a < 0.6 and level_ok(lv[0.3][2]),
          f"{p.name}: уровень следует за ползунком музыки: 0,6 → vol {a} (игра {lv[0.6][1]}), 0,3 → vol {b2} "
          f"(игра {lv[0.3][1]}), {lv[0.3][2]['mode']}: gain {lv[0.3][2]['gain']}, volume {lv[0.3][2]['el_vol']}")
    if expect == "gain":
        # вкладку скрыли и вернули (как sc_bg): на паузе, потом снова играет, контекст running
        await p.pg.evaluate(HIDE_JS, True)
        await p.pg.wait_for_timeout(400)
        sh = await p.pg.evaluate("wnbMusic.state()")
        await p.pg.evaluate(HIDE_JS, False)
        s = await mus_playing(p, 5)
        m = await mus_wait(p, lambda m: m["ctx"] == "running", 3)
        check(sh.startswith("paused") and s.startswith("playing") and m["ctx"] == "running" and m["mode"] == "gain",
              f"{p.name}: вкладка скрыта — {sh[:6]}, вернулась — {s[:7]}, контекст {m['ctx']}, путь {m['mode']}")
        # pagehide (iOS: уход со страницы/блокировка без visibilitychange) — пауза; pageshow — снова играет
        await p.pg.evaluate("window.dispatchEvent(new Event('pagehide'))")
        await p.pg.wait_for_timeout(300)
        sh = await p.pg.evaluate("wnbMusic.state()")
        await p.pg.evaluate("window.dispatchEvent(new Event('pageshow'))")
        s = await mus_playing(p, 5)
        check(sh.startswith("paused") and s.startswith("playing"), f"{p.name}: pagehide — {sh[:6]}, pageshow — {s[:7]}")
        # контекст музыки приостановлен (как iOS после звонка — «interrupted») — следующий жест поднимает его
        await p.pg.evaluate("window.__musCtx && window.__musCtx.suspend()")
        m1 = await mus_wait(p, lambda m: m["ctx"] != "running", 3)
        btn = (await p.state()).get("buttons", [])          # жест — касание по пустому месту мастерской
        xy = next(((x, y) for x, y in ((640, 30), (400, 30), (900, 30), (640, 700), (20, 400))
                   if not any(b[1] - 20 <= x <= b[1] + b[3] + 20 and b[2] - 20 <= y <= b[2] + b[4] + 20 for b in btn)),
                  (640, 30))
        await p.tap_xy(*xy)
        m2 = await mus_wait(p, lambda m: m["ctx"] == "running", 3)
        s = await mus_playing(p, 3)
        check(m1["ctx"] == "suspended" and m2["ctx"] == "running" and s.startswith("playing"),
              f"{p.name}: контекст приостановили ({m1['ctx']}) — жест поднял его ({m2['ctx']}), музыка {s[:7]}")
    if ios:
        n = await p.pg.evaluate("window.__volSets")
        info(f"{p.name}: попыток задать volume (iOS их пропускает): {n}")
    await p.shot("hub")
    p.check_console()
    await p.ctx.close()


async def sc_music(b):
    """Музыка — элемент <audio> страницы; на iPhone volume из скрипта не задаётся (27.11: «музыка не выключается»).
    Плюс ?musgain=2 (28.11) — дорожка через AudioBufferSourceNode → GainNode (music_buf_run).
    Обычный путь, ?musgain=1 (через GainNode в любом браузере), ?musgain=0, эмуляция iOS (volume не задаётся) —
    страница сама выбирает GainNode; эмуляция iOS с ?musgain=0 — остаётся только выключение через muted."""
    await music_run(b, "plain")
    await music_run(b, "gain", "&musgain=1", expect="gain")
    await music_run(b, "nogain", "&musgain=0")
    await music_run(b, "ios", ios=True, expect="gain")
    await music_run(b, "ios_nogain", "&musgain=0", ios=True)
    await music_buf_run(b)                                # ?musgain=2 (28.11): без <audio>, AudioBufferSourceNode
    await music_ios_run(b, "ios26_session", True)          # 28.11: iPhone, по умолчанию буфер, audioSession → playback
    await music_ios_run(b, "ios26_nosession", False)       # 28.11: iPhone без audioSession → тихий элемент


# ---------------- телефонные пропорции при крупном тексте (блок 2, 21.11) ----------------

def shot_stages():
    """Все состояния снимков tests/shots.gd (ALL), кроме «одной кнопки» (scan_*: рамка скана — свой режим)."""
    src = open(os.path.join(GODOT, "tests", "shots.gd"), encoding="utf-8").read()
    body = src[src.index("const ALL := [") + 14:]
    body = body[:body.index("]")]
    return [x for x in re.findall(r'"([^"]+)"', body) if not x.startswith("scan_")]


async def set_stage(p, name, timeout=40):
    await p.pg.evaluate("(n) => { window.wnbStaged = ''; window.wnbStage(n); }", name)
    t0 = time.time()
    while time.time() - t0 < timeout:
        if await p.pg.evaluate("window.wnbStaged || ''") == name:
            return True
        await p.pg.wait_for_timeout(150)
    return False


async def sc_phonetext(b):
    """Телефон 740×360 и 780×360 (dpr 3, холст 2220×1080 / 2340×1080, поля по бокам) и компьютер 1280×720 dpr 1,5
    (картинка тех же 1920×1080): все состояния tests/shots.gd на русском и английском при тексте 100/125/150 % и с
    «лёгким» шрифтом. Картинка игры — вырезка 1920×1080 из снимка страницы → tests/web_shots/phonetext/; сверка
    телефон ↔ компьютер по каждому состоянию (средняя разница и доля пикселей с разницей > 48) — в phonetext.json.
    WNB_PT_COMBOS=ru150,en150f… — часть сочетаний; WNB_PT_STAGES=hub,… — часть состояний."""
    from PIL import Image, ImageChops
    out = os.path.join(SHOTS, "phonetext")
    os.makedirs(out, exist_ok=True)
    combos = [("ru", t, 0) for t in (0, 2, 3)] + [("en", t, 0) for t in (0, 2, 3)] + [("en", t, 1) for t in (0, 2, 3)]
    want = [x for x in os.environ.get("WNB_PT_COMBOS", "").split(",") if x]
    only = [x for x in os.environ.get("WNB_PT_STAGES", "").split(",") if x]
    skip = [x for x in os.environ.get("WNB_PT_SKIP", "").split(",") if x]
    stages = [s for s in shot_stages() if (not only or s in only) and s not in skip]
    views = [("p740", dict(touch=True, mobile=True, w=740, h=360, dpr=3)),
             ("p780", dict(touch=True, mobile=True, w=780, h=360, dpr=3)),
             ("desk", dict(w=1280, h=720, dpr=1.5))]
    vsel = [x for x in os.environ.get("WNB_PT_VIEWS", "").split(",") if x]       # p740,p780,desk — часть окон
    views = [v for v in views if not vsel or v[0] in vsel]
    res = {}
    for lang, text, font in combos:
        tag = f"{lang}{[100, 112, 125, 150][text]}{'f' if font else ''}"
        if want and tag not in want:
            continue
        st_list = [s for s in stages if not s.startswith("title")] + (["title_en"] if lang == "en" else ["title"])
        for vname, kw in views:
            p = await new_page(b, f"pt_{tag}_{vname}", legacy=SKIP_SEED, **kw)
            p.allow.append("ERR_NO_BUFFER_SPACE")
            if kw.get("mobile"):
                await orient(p, kw["w"], kw["h"], True, kw["dpr"])
            await p.boot()
            await title_ready(p)
            for s in (f"set:lang={lang}", f"set:text={text}", f"set:font={font}"):
                await set_stage(p, s)
            for s in st_list:
                if not await set_stage(p, s):
                    check(False, f"{p.name}: состояние {s} не встало")
                    continue
                await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
                await p.pg.wait_for_timeout(500)
                g, c, _ = await game_rect(p)
                path = os.path.join(out, f"{tag}_{vname}_{s}.png")
                try:
                    await p.pg.screenshot(path=path, timeout=20000)
                except Exception as e:
                    info(f"{p.name}: снимок {s} не снят ({type(e).__name__})")
                    continue
                k = kw["dpr"]
                im = Image.open(path)
                box = [round(v * k) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]
                im.crop(box).resize((1920, 1080)).save(path)
                res.setdefault(tag, {}).setdefault(s, {})[vname] = box
            p.check_console()
            await p.ctx.close()
        # сверка: телефон ↔ компьютер
        for s in st_list:
            try:
                d = Image.open(os.path.join(out, f"{tag}_desk_{s}.png")).convert("RGB")
            except Exception:
                continue
            for vname in ("p740", "p780"):
                try:
                    m = Image.open(os.path.join(out, f"{tag}_{vname}_{s}.png")).convert("RGB")
                except Exception:
                    continue
                df = ImageChops.difference(d, m).convert("L")
                hist = df.histogram()
                mean = sum(i * n for i, n in enumerate(hist)) / (1920 * 1080)
                big = sum(hist[49:]) / (1920 * 1080)
                res[tag][s][vname + "_diff"] = [round(mean, 2), round(big, 4)]
    with open(os.path.join(SHOTS, "phonetext.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    worst = sorted(((v.get(f"{vn}_diff", [0, 0])[1], t, s, vn) for t, d in res.items() for s, v in d.items()
                    for vn in ("p740", "p780")), reverse=True)[:25]
    for w in worst:
        info(f"phonetext: {w[1]} {w[3]} {w[2]}: пикселей с разницей > 48 от компьютера — {w[0] * 100:.2f} %")
    check(bool(res), f"phonetext: снято {sum(len(d) for d in res.values())} состояний × 3 окна")


PB_STAGES = ["hub", "job_flat_diagnose", "job_flat_repair", "mini_pump", "result_lift", "settings_sound", "settings_access",
             "seat_lesson_slump", "seat_fit_troll", "seat_quiz_q1", "guild_open", "tech_ops", "garage", "share_paste", "title",
             "tech_ops_t_battery", "tech_ops_t_q6brake", "seat_fit_golem", "ride_done_mora", "ride_done_tilly",
             "tech_ops_t_battery_q6"]   # 15 шагов (внешняя проверка 26.11: два новых шага подключения жгута)
PB_BIG = ["hub", "job_flat_diagnose", "job_flat_repair", "settings_access", "tech_ops", "seat_lesson_slump", "seat_fit_troll",
          "seat_quiz_q1", "tech_ops_t_battery", "seat_fit_golem"]


async def sc_phonebig(b):
    """Телефонный режим (UI.phone(), 21.11) — снимки для владельца: телефон 780×360 dpr 3 (снимок страницы 2340×1080,
    как экран телефона), EN и RU, каждое состояние — до (?phone=0, раскладка как была) и после (?phone=1) →
    tests/web_shots/phonebig/<язык>_<состояние>_before|after.png; плюс RU при тексте 150 % — <ru150>_<состояние>_after.png.
    WNB_PB_STAGES=hub,… — часть состояний; WNB_PB_RUNS=en:1:2,… — свои проходы (язык:телефон:текст 0..3);
    WNB_PB_OUT=папка — снимки в tests/web_shots/<папка>/ вместо phonebig (не перезаписывать снимки в git)."""
    out = os.path.join(SHOTS, os.environ.get("WNB_PB_OUT") or "phonebig")
    os.makedirs(out, exist_ok=True)
    only = [x for x in os.environ.get("WNB_PB_STAGES", "").split(",") if x]
    runs = [(lang, ph, 0) for lang in ("en", "ru") for ph in (0, 1)] + [("ru", 1, 3)]
    if os.environ.get("WNB_PB_RUNS"):          # «en:1:2,ru:1:3» — язык:телефон:размер текста (0..3), только эти проходы
        runs = [(r.split(":")[0], int(r.split(":")[1]), int(r.split(":")[2])) for r in os.environ["WNB_PB_RUNS"].split(",")]
    n = 0
    for lang, ph, text in runs:
        p = await new_page(b, f"pb_{lang}{ph}t{text}", legacy=SKIP_SEED, touch=True, mobile=True, w=780, h=360, dpr=3)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        await orient(p, 780, 360, True, 3)
        await p.boot(f"&phone={ph}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}"):
            await set_stage(p, x)
        st = await p.state()
        check(st.get("phone") is bool(ph), f"{p.name}: ?phone={ph} — телефонный режим {st.get('phone')}")
        for s in [x for x in (PB_STAGES if text == 0 else PB_BIG) if not only or x in only]:
            s2 = "title_en" if s == "title" and lang == "en" else s
            if not await set_stage(p, s2):
                check(False, f"{p.name}: состояние {s2} не встало")
                continue
            await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
            await p.pg.wait_for_timeout(600)
            name = (f"{lang}_{s}_{'after' if ph else 'before'}.png" if text == 0 else
                    f"{lang}{[100, 112, 125, 150][text]}_{s}_{'after' if ph else 'before'}.png")
            try:
                await p.pg.screenshot(path=os.path.join(out, name), timeout=20000)
                n += 1
            except Exception as e:
                info(f"{p.name}: снимок {s} не снят ({type(e).__name__})")
        p.check_console()
        await p.ctx.close()
    check(n > 0, f"phonebig: снимков {n} → {os.path.relpath(out, SHOTS)}/")


TB_STAGES = ["rep_flat_tool", "rep_flat_none", "rep_flat_tutor", "rep_dracul_speed_note", "job_flat_diagnose",
             "rep_aeroz_lock_tool", "rep_f5_charge_tool", "tech_ops_t_battery", "tech_ops", "mini_pump",
             "ride_done_tilly", "result_lift"]
TB_BIG = ["rep_flat_tool", "rep_dracul_speed_note", "rep_aeroz_lock_tool", "tech_ops_t_battery"]


def _rx(r):
    """[x, y, w, h] → (x0, y0, x1, y1)."""
    return (r[0], r[1], r[0] + r[2], r[1] + r[3])


def _cross(a, b, gap=0.0):
    """Прямоугольники (x0, y0, x1, y1) пересекаются (gap > 0 — или ближе gap)."""
    return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap


def toolbig_layout(st):
    """Телефон, ремонт (27.11): кнопка рук и плитки кучек не мельче 56 (Гильдия — 56×56), зазор в кучке ≥ 8, между
    кучками и до рук ≥ 16, подписи и заголовки помещаются (tools.labels_bad, groups), плитки, заголовки и полоса не на
    «СНОСКИ МАНУАЛА» (зазор 8), строках деталей, «+»/«−», пузыре клиента, окне коляски; карточка сноски — не на
    плитках и коляске, не выше y 70.
    Возврат — список нарушений (по состоянию страницы window.wnbState, не по снимку)."""
    bad = []
    btn = {b_[0]: b_[1:5] for b_ in st.get("buttons", [])}
    tiles = {k: v for k, v in btn.items() if k.startswith("Tool_")}
    if st.get("screen") == "tech" and st.get("phase") == "repair":
        for k, v in tiles.items():
            if round(v[2]) != 56 or round(v[3]) != 56:
                bad.append(f"Гильдия: {k} не 56×56 ({v})")
        return bad
    tl = st.get("tools") or {}
    if st.get("screen") != "job" or st.get("phase") != "repair" or not tl.get("big"):
        return bad
    if len(tiles) != 20:
        bad.append(f"плиток {len(tiles)}, а не 20")
    grp = {}
    for g in tl.get("groups", []):
        if not g[5]:
            bad.append(f"заголовок кучки {g[0]} шире кучки")
    for k, v in tiles.items():
        if min(v[2], v[3]) < 56 - 0.01:
            bad.append(f"{k} мельче 56 ({v})")
        for g in tl.get("groups", []):
            if g[1] <= v[0] and v[0] + v[2] <= g[1] + g[3] + 0.5 and g[2] <= v[1] and v[1] + v[3] <= g[2] + g[4] + 0.5:
                grp[k] = g[0]
    if tl.get("labels_bad"):
        bad.append(f"подписи не помещаются: {tl['labels_bad']}")
    ks = sorted(tiles)
    for i, a in enumerate(ks):
        for b2 in ks[i + 1:]:
            need = 8 if grp.get(a, a) == grp.get(b2, b2) else 16
            if _cross(_rx(tiles[a]), _rx(tiles[b2]), need - 0.01):
                bad.append(f"зазор {a} ↔ {b2} меньше {need}")
    nb = btn.get("Notes")
    if nb and not (nb[0] >= 0 and nb[1] >= 0 and nb[0] + nb[2] <= 1280 and nb[1] + nb[3] <= 720):
        bad.append(f"«СНОСКИ МАНУАЛА» не целиком на экране ({nb})")
    obst = [(k, _rx(v)) for k, v in btn.items() if k == "Notes" or k.startswith("Part_") or k in ("ZoomIn", "ZoomOut")]
    if st.get("client_bubble") and st["client_bubble"][2] > 0:
        obst.append(("ClientBubble", _rx(st["client_bubble"])))
    box = (st.get("ride") or {}).get("box")
    if box:
        obst.append(("Chair", _rx(box)))
    mine = [(k, _rx([v[0], v[1] - 6, v[2], v[3] + 6])) for k, v in tiles.items()] + \
        [("Head_" + g[0], _rx([g[1], g[2], g[3], 13])) for g in tl.get("groups", [])] + [("Strip", _rx(tl["strip"]))]
    for mk, mr in mine:
        for ok_, orr in obst:
            if _cross(mr, orr):
                bad.append(f"{mk} пересекает {ok_}")
            elif _cross(mr, orr, 8 - 0.01):
                bad.append(f"{mk} ближе 8 к {ok_}")
    note = tl.get("note") or [0, 0, 0, 0]
    if note[2] > 0:
        nr = _rx(note)
        for mk, mr in mine[:-1] + [o for o in obst if o[0] in ("Chair", "Notes", "ZoomIn", "ZoomOut")
                                   or o[0].startswith("Part_")]:
            if _cross(nr, mr):
                bad.append(f"сноска пересекает {mk}")
        if nr[1] < 70 - 0.5:
            bad.append(f"сноска выше y 70 ({note})")
    return bad


async def sc_toolbig(b):
    """Телефон, экран ремонта (27.11, вариант 3 владельца): плитки 86 во всю ширину, полоса над ними, сноска карточкой
    слева, коляска выше; Гильдия — плитки 56 с рисунком 50. Телефон 780×360 dpr 3 → tests/web_shots/toolbig/
    <язык>[150]_<состояние>_<WNB_TB_TAG: after>.png; в каждом состоянии ремонта — сверка раскладки по window.wnbState
    (toolbig_layout). WNB_TB_TAG=before — снимки «до» со сборки прежнего кода (раскладку не сверять)."""
    tag = os.environ.get("WNB_TB_TAG") or "after"
    out = os.path.join(SHOTS, "toolbig")
    os.makedirs(out, exist_ok=True)
    n = 0
    n_lay = 0
    for lang, text in (("en", 0), ("ru", 0), ("ru", 3), ("en", 3)):
        p = await new_page(b, f"tb_{lang}{text}", legacy=SKIP_SEED, touch=True, mobile=True, w=780, h=360, dpr=3)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        await orient(p, 780, 360, True, 3)
        await p.boot("&phone=1")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}"):
            await set_stage(p, x)
        st = await p.state()
        check(st.get("phone") is True, f"{p.name}: телефонный режим ({st.get('phone')})")
        for s in (TB_STAGES if text == 0 else TB_BIG):
            if not await set_stage(p, s):
                check(False, f"{p.name}: состояние {s} не встало")
                continue
            await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
            await p.pg.wait_for_timeout(900)
            st = await p.state()
            if st.get("screen") == "job":                  # пузырь клиента: [x, y, w, h], нет реплики — нули
                info(f"{p.name} {s}: пузырь клиента {st.get('client_bubble')}")
            if tag == "after":
                bad = toolbig_layout(st)
                if st.get("screen") in ("job", "tech") and st.get("phase") == "repair":
                    n_lay += 1
                    check(not bad, f"{p.name} {s}: раскладка ремонта" + (": " + "; ".join(bad[:6]) if bad else
                          f" (плиток {sum(1 for b_ in st.get('buttons', []) if b_[0].startswith('Tool_'))})"))
                if s.endswith("_note"):
                    nt = (st.get("tools") or {}).get("note") or [0, 0, 0, 0]
                    check(nt[2] > 0, f"{p.name} {s}: сноска открыта ({nt})")
            name = f"{lang}{'' if text == 0 else 150}_{s}_{tag}.png"
            try:
                await p.pg.screenshot(path=os.path.join(out, name), timeout=20000)
                n += 1
            except Exception as e:
                info(f"{p.name}: снимок {s} не снят ({type(e).__name__})")
        p.check_console()
        await p.ctx.close()
    check(n > 0, f"toolbig: снимков {n} → toolbig/ ({tag}); сверено состояний ремонта {n_lay}")


TP_STAGES = ["rep_flat_tool", "rep_flat_none", "rep_flat_tutor", "rep_dracul_speed_note", "rep_aeroz_lock_tool",
             "rep_f5_charge_tool"]
TP_BIG = ["rep_flat_tool", "rep_dracul_speed_note"]


def toolpc_layout(st):
    """Компьютер, ремонт (28.11): кнопка рук и плитки кучек, зазор в кучке ≥ 5, между кучками и до рук ≥ 13, подписи и
    заголовки помещаются, рисунок ≥ 40; плитки, заголовки и карточка не на коляске, строках деталей, «+»/«−»,
    «СНОСКИ МАНУАЛА», пузыре клиента; карточка вмещает текст (tools.pc_card.ok). Возврат — нарушения."""
    bad = []
    tl = st.get("tools") or {}
    if st.get("screen") != "job" or st.get("phase") != "repair" or not tl.get("grouped") or st.get("phone"):
        return bad
    btn = {b_[0]: b_[1:5] for b_ in st.get("buttons", [])}
    tiles = {k: v for k, v in btn.items() if k.startswith("Tool_")}
    if len(tiles) != 20:
        bad.append(f"плиток {len(tiles)}, а не 20")
    grp = {}
    for g in tl.get("groups", []):
        if not g[5]:
            bad.append(f"заголовок кучки {g[0]} не помещается")
        for k, v in tiles.items():
            if g[1] <= v[0] and v[0] + v[2] <= g[1] + g[3] + 0.5 and g[2] <= v[1] and v[1] + v[3] <= g[2] + g[4] + 0.5:
                grp[k] = g[0]
    if tl.get("labels_bad"):
        bad.append(f"подписи не помещаются: {tl['labels_bad']}")
    if min(tl.get("icons") or [0]) < 40:
        bad.append(f"рисунок мельче 40: {min(tl.get('icons') or [0])}")
    if not (tl.get("pc_card") or {}).get("ok"):
        bad.append(f"карточка не вмещает текст: {tl.get('pc_card')}")
    ks = sorted(tiles)
    for i, a in enumerate(ks):
        for b2 in ks[i + 1:]:
            need = 5 if grp.get(a, a) == grp.get(b2, b2) else 13
            if _cross(_rx(tiles[a]), _rx(tiles[b2]), need - 0.01):
                bad.append(f"зазор {a} ↔ {b2} меньше {need}")
    obst = [(k, _rx(v)) for k, v in btn.items() if k == "Notes" or k.startswith("Part_") or k in ("ZoomIn", "ZoomOut")]
    if st.get("client_bubble") and st["client_bubble"][2] > 0:
        obst.append(("ClientBubble", _rx(st["client_bubble"])))
    box = (st.get("ride") or {}).get("box")
    if box:
        obst.append(("Chair", _rx(box)))
    mine = [(k, _rx([v[0], v[1] - 6, v[2], v[3] + 6])) for k, v in tiles.items()] + \
        [("Head_" + g[0], _rx([g[1], g[2], g[3], 11])) for g in tl.get("groups", [])]
    card = _rx(tl["card"])
    for mk, mr in mine:
        for ok_, orr in obst:
            if _cross(mr, orr):
                bad.append(f"{mk} пересекает {ok_}")
        if _cross(mr, card):
            bad.append(f"{mk} пересекает карточку")
    for ok_, orr in obst:
        if ok_ != "Notes" and _cross(card, orr):
            bad.append(f"карточка пересекает {ok_}")
    return bad


async def sc_toolpc(b):
    """Компьютер, экран ремонта (28.11, эскиз владельца PC_C_s_podpisyami.jpg): кнопка рук и кучки, карточка справа —
    снимки 1280×720 → tests/web_shots/toolpc/<язык>[150]_<состояние>_<WNB_TB_TAG: after>.png, сверка toolpc_layout по
    window.wnbState; плюс Гильдия (tech_ops) и телефон (rep_flat_tool) — что они не изменились."""
    tag = os.environ.get("WNB_TB_TAG") or "after"
    out = os.path.join(SHOTS, "toolpc")
    os.makedirs(out, exist_ok=True)
    n = 0
    n_lay = 0
    for lang, text in (("ru", 0), ("en", 0), ("ru", 3), ("en", 3)):
        p = await new_page(b, f"tp_{lang}{text}", legacy=SKIP_SEED)
        await p.boot("&phone=0")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}"):
            await set_stage(p, x)
        st = await p.state()
        check(st.get("phone") is False, f"{p.name}: не телефон ({st.get('phone')})")
        stages = (TP_STAGES + (["tech_ops"] if lang == "ru" else [])) if text == 0 else TP_BIG
        for s in stages:
            if not await set_stage(p, s):
                check(False, f"{p.name}: состояние {s} не встало")
                continue
            await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
            await p.pg.wait_for_timeout(900)
            await p.pg.mouse.move(2, 2)                      # курсор не над карточкой (инструмент у курсора)
            await p.pg.wait_for_timeout(200)
            st = await p.state()
            if tag == "after" and st.get("screen") == "job" and st.get("phase") == "repair":
                bad = toolpc_layout(st)
                n_lay += 1
                check(not bad, f"{p.name} {s}: раскладка ремонта ПК" + (": " + "; ".join(bad[:6]) if bad else
                      f" (карточка {(st.get('tools') or {}).get('pc_card')})"))
            try:
                await p.pg.screenshot(path=os.path.join(out, f"{lang}{'' if text == 0 else 150}_{s}_{tag}.png"), timeout=20000)
                n += 1
            except Exception as e:
                info(f"{p.name}: снимок {s} не снят ({type(e).__name__})")
        p.check_console()
        await p.ctx.close()
    p = await new_page(b, "tp_phone", legacy=SKIP_SEED, touch=True, mobile=True, w=780, h=360, dpr=3)
    p.allow.append("ERR_NO_BUFFER_SPACE")
    await orient(p, 780, 360, True, 3)
    await p.boot("&phone=1")
    await title_ready(p)
    if await set_stage(p, "rep_flat_tool"):
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
        await p.pg.wait_for_timeout(900)
        await p.pg.screenshot(path=os.path.join(out, f"phone_rep_flat_tool_{tag}.png"), timeout=20000)
        n += 1
    p.check_console()
    await p.ctx.close()
    check(n > 0, f"toolpc: снимков {n} → toolpc/ ({tag}); сверено состояний ремонта {n_lay}")
    await r7_head_shots(b)


async def r7_head_shots(b):
    """1.12 (R7, владелец 01.12, вариант Б): заголовки кучек с тёмной плашкой — снимки ремонта flat (оба ряда кучек):
    ПК RU/EN 125 %, телефон RU 125 % и EN 150 % → web_shots/toolpc/r7_<вид>_<язык><размер>.png. Геометрию и контраст
    проверяет selftest --only heads."""
    from PIL import Image
    out = os.path.join(SHOTS, "toolpc")
    m = 0
    cases = (("pc", "ru", 2), ("pc", "en", 2), ("phone", "ru", 2), ("phone", "en", 3))
    for view, lang, text in cases:
        kw = dict(touch=True, mobile=True, w=780, h=360, dpr=3) if view == "phone" else dict(w=1280, h=720)
        p = await new_page(b, f"r7_{view}_{lang}{text}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}", "hub"):
            await set_stage(p, x)
        if not await set_stage(p, "stepn_flat_0_1"):
            check(False, f"{p.name}: состояние stepn_flat_0_1 не встало")
            await p.ctx.close()
            continue
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 10, quiet=True)
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 2)
        await p.pg.wait_for_timeout(1500)
        g, c, _ = await game_rect(p)
        path = os.path.join(out, f"r7_{view}_{lang}{(100, 112, 125, 150)[text]}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kw.get("dpr", 1)) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        m += 1
        p.check_console()
        await p.ctx.close()
    check(m == len(cases), f"toolpc: снимков заголовков кучек (R7) {m} из {len(cases)} → toolpc/r7_*.png")


# ---------------- отзыв с iPhone (28.11): плашка ?diag=1, правило телефона, значок «без звука», громкость ----------------

def env_js(ua, sw, sh, coarse, any_coarse, fine, mtp):
    """Подмена окружения до скриптов страницы: User-Agent, экран, медиа-запросы pointer/any-pointer, maxTouchPoints."""
    return """
(() => {
  const UA = %s, SW = %d, SH = %d, Q = {'(pointer: coarse)': %s, '(any-pointer: coarse)': %s, '(pointer: fine)': %s,
    '(any-pointer: fine)': %s, '(hover: hover)': %s, '(any-hover: hover)': %s};
  try { Object.defineProperty(Navigator.prototype, 'userAgent', { configurable: true, get() { return UA; } }); } catch (e) {}
  try { Object.defineProperty(Navigator.prototype, 'maxTouchPoints', { configurable: true, get() { return %d; } }); } catch (e) {}
  for (const [k, v] of [['width', SW], ['height', SH], ['availWidth', SW], ['availHeight', SH]])
    try { Object.defineProperty(Screen.prototype, k, { configurable: true, get() { return v; } }); } catch (e) {}
  const mm = window.matchMedia.bind(window);
  window.matchMedia = function (q) {
    const k = String(q).trim();
    if (k in Q) { const r = mm(q); return { matches: Q[k], media: k, onchange: null, addListener() {}, removeListener() {},
      addEventListener() {}, removeEventListener() {}, dispatchEvent() { return false; } }; }
    return mm(q);
  };
})();
""" % (json.dumps(ua), sw, sh, *["true" if x else "false" for x in (coarse, any_coarse, fine, not coarse and fine,
                                                                        fine, fine)], mtp)


IPHONE_UA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 18_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) "
             "CriOS/131.0.6778.73 Mobile/15E148 Safari/604.1")
LAPTOP_UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 "
             "Safari/537.36")


async def sc_diag(b):
    """?diag=1 — плашка для снимка с телефона: есть и заполнена (устройство, окно, медиа-запросы, решения страницы и игры,
    ввод, музыка, контексты, Settings.vol, сборка); без ?diag=1 её нет. Снимок — web_shots/diag/."""
    out = os.path.join(SHOTS, "diag")
    os.makedirs(out, exist_ok=True)
    p = await new_page(b, "diag_off", legacy=SKIP_SEED)
    await p.boot()
    await title_ready(p)
    n = await p.pg.evaluate("document.querySelectorAll('#wnb-diagbox').length")
    check(n == 0, f"{p.name}: без ?diag=1 плашки нет ({n})")
    p.check_console()
    await p.ctx.close()
    p = await new_page(b, "diag_on", legacy=SKIP_SEED, touch=True, mobile=True, w=780, h=360, dpr=3)
    p.allow.append("ERR_NO_BUFFER_SPACE")
    if CHROMIUM:
        await orient(p, 780, 360, True, 3)
    await p.boot("&diag=1")
    await title_ready(p)
    await to_hub(p)
    await p.pg.wait_for_timeout(1500)
    t = await p.pg.evaluate("(document.getElementById('wnb-diagbox') || {}).textContent || ''")
    info(f"{p.name}: плашка:\n" + t)
    need = ["screen ", "dpr ", "pointer ", "any-pointer", "страница: phone", "игра: touch 1 phone 1", "ввод: последний",
            "музыка {", "routes", "Settings.vol {", "сборка ", "беззвучный режим iPhone: ", "звук: ", "эффекты: всего запущено"]
    if BROWSER == "firefox":                              # Firefox не эмулирует экран телефона (isMobile) — решение другое
        need.remove("игра: touch 1 phone 1")
        skip_part("diag: «игра: phone 1»", "Firefox не эмулирует телефон")
    miss = [k for k in need if k not in t]
    check(not miss, f"{p.name}: плашка заполнена (нет: {miss})")
    await p.pg.screenshot(path=os.path.join(out, f"diag_{BROWSER}.png"), timeout=20000)
    p.check_console()
    await p.ctx.close()


async def sc_envphone(b):
    """Правило телефона (wnbEnv): «iPhone, у которого pointer: coarse не совпал» (coarse → false, maxTouchPoints 5,
    экран 390×844, UA iPhone CriOS) — телефонный режим и касания включены; «ноутбук с сенсорным экраном» (pointer fine,
    any-pointer coarse, maxTouchPoints 10, экран 1920×1080) — выключены, подписи мышиные; Android-телефон как был."""
    cases = [("iphone_nocoarse", env_js(IPHONE_UA, 390, 844, False, False, False, 5), dict(touch=True, w=844, h=390, dpr=3),
              True, True),
             ("laptop_touch", env_js(LAPTOP_UA, 1920, 1080, False, True, True, 10), dict(touch=True, w=1280, h=720),
              False, False),
             ("android", None, dict(touch=True, mobile=True, w=780, h=360, dpr=3), True, True)]
    for name, js, kw, ph, tch in cases:
        if BROWSER == "firefox" and ph:                   # экран телефона Firefox не эмулирует (isMobile нет)
            skip_part(f"envphone {name}", "Firefox не эмулирует экран телефона")
            continue
        p = await new_page(b, f"env_{name}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if js:
            await p.ctx.add_init_script(js)
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot()
        await title_ready(p)
        st = await p.state()
        env = await p.pg.evaluate("JSON.stringify(window.wnbEnv)")
        check(st.get("phone") is ph and st.get("touch") is tch,
              f"{p.name}: телефон {st.get('phone')} (ждали {ph}), касания {st.get('touch')} (ждали {tch}); wnbEnv {env}")
        ios = json.loads(env).get("ios")
        check(ios is (name == "iphone_nocoarse"), f"{p.name}: wnbEnv.ios = {ios}")
        p.check_console()
        await p.ctx.close()


async def sc_muteicon(b):
    """Кнопка звука (28.11: значок «без звука» лежал на флажке; теперь выключатель, как M, всегда в шапке) — снимки
    правой части шапки: титул, мастерская, Гильдия, задание; звук включён и выключен; компьютер (и с наведением на
    кнопку — подсказка) и телефон, RU/EN → web_shots/mute_icon/. Нажатие кнопки выключает и включает звук.
    Геометрию на всех экранах проверяет selftest --only mute."""
    from PIL import Image
    out = os.path.join(SHOTS, "mute_icon")
    os.makedirs(out, exist_ok=True)
    n = 0
    for view, kw in (("pc", dict(w=1280, h=720)), ("phone", dict(touch=True, mobile=True, w=780, h=360, dpr=3))):
        for lang in ("ru", "en"):
            p = await new_page(b, f"mute_{view}_{lang}", legacy=SKIP_SEED, **kw)
            p.allow.append("ERR_NO_BUFFER_SPACE")
            if kw.get("mobile") and CHROMIUM:
                await orient(p, kw["w"], kw["h"], True, kw["dpr"])
            await p.boot(f"&phone={1 if view == 'phone' else 0}")
            await title_ready(p)
            await set_stage(p, f"set:lang={lang}")
            for s in ("title_en" if lang == "en" else "title", "hub", "guild_open", "job_flat_repair"):
                if not await set_stage(p, s):
                    check(False, f"{p.name}: состояние {s} не встало")
                    continue
                for state, mv in (("on", "0.8"), ("off", "0")):
                    await set_stage(p, f"set:vol_master={mv}")
                    await p.pg.mouse.move(2, 360)
                    shots = [("", None)]
                    if view == "pc" and s == "hub":
                        bt = [x for x in (await p.state()).get("buttons", []) if x[0] == "Sound"]
                        if bt:
                            shots.append(("_hover", await p.at(bt[0][1] + bt[0][3] / 2, bt[0][2] + bt[0][4] / 2)))
                    for suf, xy in shots:
                        if xy:
                            await p.pg.mouse.move(*xy)
                        await p.pg.wait_for_timeout(700)
                        g, c, _ = await game_rect(p)
                        k = kw.get("dpr", 1)
                        path = os.path.join(out, f"{view}_{lang}_{s}_{state}{suf}.png")
                        await p.pg.screenshot(path=path, timeout=20000)
                        im = Image.open(path)
                        im.crop([round(v * k) for v in (g[0] + g[2] * 0.5, g[1], g[0] + g[2], g[1] + g[3] * 0.14)]).save(path)
                        n += 1
            # нажатие кнопки звука (мышь/касание) = M: выключить, включить
            await set_stage(p, "hub")
            await set_stage(p, "set:vol_master=0.8")
            st0 = await p.state()
            await p.press("Sound", wait=500)
            st1 = await p.state()
            await p.press("Sound", wait=500)
            st2 = await p.state()
            check(st0.get("sound") is True and st1.get("sound") is False and st2.get("sound") is True,
                  f"{p.name}: кнопка звука: {st0.get('sound')} → {st1.get('sound')} → {st2.get('sound')}")
            p.check_console()
            await p.ctx.close()
    check(n > 0, f"muteicon: снимков шапки {n} → mute_icon/")


async def touch_drag(p, x0, y0, x1, y1, steps=12):
    """Перетаскивание касанием (CDP Input.dispatchTouchEvent; координаты страницы)."""
    cdp = await p.ctx.new_cdp_session(p.pg)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x0, "y": y0}]})
    for i in range(1, steps + 1):
        await cdp.send("Input.dispatchTouchEvent", {"type": "touchMove", "touchPoints": [
            {"x": x0 + (x1 - x0) * i / steps, "y": y0 + (y1 - y0) * i / steps}]})
        await p.pg.wait_for_timeout(30)
    await cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    await cdp.detach()


# Chromium: всё, что движок Godot (и музыка через WebAudio) подаёт на выход, проходит через AnalyserNode — уровень
# звука эффектов меряется по сигналу, а не по коду (--mute-audio глушит только вывод в систему).
LEVEL_JS = """
(() => {
  const conn = AudioNode.prototype.connect, ans = window.__an = [];
  AudioNode.prototype.connect = function (dst, ...rest) {
    if (typeof AudioDestinationNode !== 'undefined' && dst instanceof AudioDestinationNode && !this.__probe) {
      let a = dst.__an;
      if (!a) { a = dst.context.createAnalyser(); a.fftSize = 2048; a.__probe = true; conn.call(a, dst); dst.__an = a; ans.push(a); }
      return conn.call(this, a, ...rest);
    }
    return conn.call(this, dst, ...rest);
  };
  let nconn = 0, ndst = 0;
  const conn2 = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (dst, ...rest) { nconn++; if (typeof AudioDestinationNode !== 'undefined' &&
    dst instanceof AudioDestinationNode) ndst++; return conn2.call(this, dst, ...rest); };
  window.__anInfo = () => 'connect ' + nconn + ', на выход ' + ndst + ', анализаторов ' + ans.length + ' (' +
    ans.map(a => a.context.state + ' ' + a.context.sampleRate + ' t=' + a.context.currentTime.toFixed(2)).join(', ') + ')' +
    ', пик за всё время ' + window.__peakAll.toFixed(4);
  window.__peak = 0; window.__peakAll = 0;
  const buf = new Float32Array(2048);
  setInterval(() => { for (const a of ans) { a.getFloatTimeDomainData(buf); for (const v of buf) { const x = Math.abs(v);
    if (x > window.__peak) window.__peak = x; if (x > window.__peakAll) window.__peakAll = x; } } }, 20);
})();
"""


async def sfx_peak(p, x, y, x_to):
    """Перетащить ползунок эффектов касанием до x_to и отпустить (по отпусканию игра играет «ok» новой громкостью) —
    пиковый уровень сигнала движка за 0,8 с."""
    await p.pg.evaluate("window.__peak = 0")
    await touch_drag(p, x, y, x_to, y)
    await p.pg.wait_for_timeout(800)
    return await p.pg.evaluate("window.__peak")


SFX_JS = """
(() => {
  const S = window.__sfx = { starts: [], active: 0, maxActive: 0 };
  const st = AudioBufferSourceNode.prototype.start;
  AudioBufferSourceNode.prototype.start = function () {
    S.starts.push(this.buffer ? +this.buffer.duration.toFixed(2) : 0);
    S.active++; if (S.active > S.maxActive) S.maxActive = S.active;
    this.addEventListener('ended', () => { S.active--; });
    return st.apply(this, arguments);
  };
})();
"""


# (задание, вариант, шаг с 0, имя снимка)
STEPNOTE_PC = (("brake", 0, 4, "normal"), ("f5_charge", 0, 2, "longest_matilda"), ("lift", 0, 4, "lift"),
               ("brake", 0, 6, "last_test"))
STEPNOTE_BIG = (("brake", 0, 4, "normal"), ("lift", 0, 3, "long"))
STEPNOTE_PHONE = (("brake", 0, 4, "normal"), ("dracul_speed", 0, 7, "long"))


async def sc_stepnote(b):
    """Итог шага ремонта. Телефон (28.11): не в шапке — в полосе над плитками (последний шаг — под кнопкой проверки).
    Компьютер (29.11, владелец): в шапке, как все сообщения (название задания — над портретом). Шаг ставит
    состояние step_<задание>_<вариант>_<шаг>, деталь нажимается настоящим кликом/касанием; итог виден через 2,5 с
    (касание, которое его вызвало, не гасит — ошибка 22.11), не на кнопках; нажатие по пустому месту гасит.
    Снимки → web_shots/stepnote/."""
    from PIL import Image
    out = os.path.join(SHOTS, "stepnote")
    os.makedirs(out, exist_ok=True)
    n = 0
    seen = {}

    async def one(p, kw, case, tag, first):
        nonlocal n
        jid, var, k, name = case
        if not await set_stage(p, f"step_{jid}_{var}_{k}"):
            check(False, f"{p.name}: состояние step_{jid}_{var}_{k} не встало")
            return
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 8, quiet=True)
        st = await p.state()
        part = st.get("step_part", "")
        if not await p.press("Part_" + part, st, wait=150):
            return
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 400)
        await p.pg.wait_for_timeout(2500)
        st = await p.state()
        sn = st.get("step_note") or {}
        where = sn.get("where", "")
        seen[f"{tag}_{name}"] = where or "шапка"
        ok_toast = st.get("toast", "").startswith("Шаг выполнен")
        if kw.get("touch"):                                # телефон: в полосе над плитками / под кнопкой проверки
            check(bool(where) and ok_toast and not st.get("toast_box"),
                  f"{p.name} {jid}:{var} шаг {k + 1}: итог через 2,5 с — «{where}» {[round(v) for v in sn.get('box', [])]}"
                  f", в шапке плашки нет ({st.get('toast_box')})")
            if where == "bottom":
                r = _rx(sn["box"])
                hit = [x[0] for x in st.get("buttons", []) if _cross(r, _rx(x[1:5]))]
                check(not hit, f"{p.name} {jid}:{var} шаг {k + 1}: плашка не на кнопках ({hit})")
        else:                                              # компьютер: в шапке
            tb = st.get("toast_box")
            hit = [x[0] for x in st.get("buttons", []) if tb and x[2] < 56 and _cross(_rx(tb[:4]), _rx(x[1:5]))]
            check(not where and ok_toast and bool(tb) and not hit,
                  f"{p.name} {jid}:{var} шаг {k + 1}: итог через 2,5 с — в шапке {[round(v) for v in (tb or [])[:4]]}, "
                  f"не на экране ({where}), на кнопках шапки {hit}")
        g, c, _ = await game_rect(p)
        kk = kw.get("dpr", 1)
        path = os.path.join(out, f"{tag}_{name}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kk) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        n += 1
        if not first:
            return
        await sticky_hold(p, f"{jid}: итог шага")
        s3 = await p.state()
        check(not s3.get("step_note"), f"{p.name}: после нажатия по пустому месту итога нет ({s3.get('step_note')})")

    views = [("pc", dict(w=1280, h=720), lang, text) for text in (0, 3) for lang in ("ru", "en")] + \
            [("phone", dict(touch=True, mobile=True, w=780, h=360, dpr=3), lang, text) for text in (0, 3) for lang in ("ru", "en")]
    for view, kw, lang, text in views:
        p = await new_page(b, f"sn_{view}_{lang}{text}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}", "hub"):
            await set_stage(p, x)
        tag = f"{view}_{lang}{'' if text == 0 else 150}"
        cases = STEPNOTE_PHONE if view == "phone" else (STEPNOTE_PC if text == 0 else STEPNOTE_BIG)
        for i, case in enumerate(cases):
            await one(p, kw, case, tag, i == 0)
        p.check_console()
        await p.ctx.close()
    info("stepnote: где итог — " + ", ".join(f"{k}: {v}" for k, v in seen.items()))
    check(n > 0, f"stepnote: снимков {n} → stepnote/")


# 1.12 (вторая внешняя проверка, Q9): упоминания клавиш, которых на сенсорном экране нет
# («Tab: sound» — имя ВКЛАДКИ окна настроек для чтеца, не клавиша)
# 1.12 (третья внешняя проверка, G7): ещё Ctrl+… и стрелки «← →»
# 05.12 (четвёртая внешняя проверка, H10): шаблон проверяет строки по одной, а UI.seen раньше держал только
# нарисованные строки после переноса — «клавиша» в конце одной и «M» в начале следующей не находились. Теперь в texts
# и весь текст до переноса (UI.draw_wrapped, плашка Toast) — упоминание клавиши ловится целиком.
KEYS_TOUCH_RE = re.compile(r"\bF(?:1|2|11)\b|\bTab\b(?!:)|\bEnter\b|\bEsc\b|Alt\+Enter|\(M\)|клавиш\w* M\b|\bM key\b|"
                           r"Windows|\bCtrl\+|← ?→")
# сводки экрана для чтеца (job.gd summary_full, tech.gd, hub.gd, a11y.gd — окна): клавиши в них оставлены (к телефону
# может быть подключена клавиатура; фразы = game.py, сверка озвучки); на экране они не рисуются
READER_KEY_RU = ("Осмотри детали, минимум две, потом выбери диагноз. Tab — переход между группами.",
                 "Проверка пройдена. Enter на кнопке ГОТОВО — к итогу.", "Enter на кнопке — прокатить и проверить.",
                 "Стрелки — выбрать клиента, Enter — взять заказ, Tab — другие разделы.",
                 "Tab — к вкладкам и пунктам, Esc — закрыть.")
# видимый текст страницы вокруг холста, title, aria-label и placeholder видимых элементов
PAGE_TEXTS_JS = """(() => { const out = [];
  for (const e of document.querySelectorAll('body *')) {
    const r = e.getBoundingClientRect(), cs = getComputedStyle(e);
    if (!r.width || !r.height || cs.visibility === 'hidden' || cs.display === 'none' || +cs.opacity === 0) continue;
    for (const n of e.childNodes) if (n.nodeType === 3 && n.textContent.trim()) out.push(n.textContent.trim());
    for (const a of ['title', 'aria-label', 'placeholder']) if (e.getAttribute(a)) out.push(e.getAttribute(a));
  }
  return out; })()"""


def reader_key_ok():
    """Фразы сводок для чтеца с клавишами — RU и EN (перевод из godot/content/data/lang_en.json)."""
    try:
        en = json.load(open(os.path.join(GODOT, "content", "data", "lang_en.json"), encoding="utf-8"))
    except (OSError, ValueError):
        en = {}
    out = [x for ru in READER_KEY_RU for x in (ru, en.get(ru, "")) if x]
    return out + [x.replace(" — ", ", ") for x in out]     # Speech.clean: « — » → «, »


def reader_strip(text, ok):
    for x in ok:
        text = text.replace(x, "")
    return text


async def sc_jobhead(b):
    """Проверки аудита 30.11 на экране задания: Б1 — кнопка звука настоящим щелчком мыши при открытой мини-игре и при
    открытых сносках; Б5 — снимки телефона без упоминаний клавиш (мастерская, настройки с карточками справки и
    вкладкой «Игра», сноски, текст страницы) → web_shots/jobhead/.
    (Блок названия над портретом — пробовали и убрали 29–30.11; шапку с зоной сообщений проверяет headmsg.)"""
    from PIL import Image
    out = os.path.join(SHOTS, "jobhead")
    os.makedirs(out, exist_ok=True)
    n = 0

    async def stage(p, s):
        if not await set_stage(p, s):
            check(False, f"{p.name}: состояние {s} не встало")
            return None
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 8, quiet=True)
        return await p.state()

    # 30.11 (аудит, Б1): кнопка звука — настоящим щелчком мыши при открытой мини-игре и при открытых сносках
    p = await new_page(b, "jh_b1", legacy=SKIP_SEED)
    await p.boot("&phone=0")
    await title_ready(p)
    for st_name in ("mini_pump", "step_f5_charge_0_2"):    # у f5_charge есть «СНОСКИ МАНУАЛА» (у flat, brake — нет)
        if not await stage(p, st_name):
            continue
        if st_name == "step_f5_charge_0_2":
            await p.press("Notes", wait=600)
        s0 = await p.state()
        await p.press("Sound", s0, wait=400)
        s1 = await p.state()
        check(s1.get("sound") != s0.get("sound"), f"{p.name} {st_name}: щелчок по кнопке звука поверх окна — звук "
                                                  f"{s0.get('sound')} → {s1.get('sound')}")
        await p.press("Sound", s1, wait=300)
    p.check_console()
    await p.ctx.close()
    # 30.11 (аудит, Б5): сенсорный (телефон) — подсказки без клавиш: мастерская, настройки «Звук» и «Доступность», сноски
    for lang in ("ru", "en"):
        p = await new_page(b, f"jh_b5{lang}", legacy=SKIP_SEED, touch=True, mobile=True, w=780, h=360, dpr=3)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if CHROMIUM:
            await orient(p, 780, 360, True, 3)
        await p.boot("&phone=1")
        await title_ready(p)
        await set_stage(p, f"set:lang={lang}")
        # 30.11 (внешняя проверка R6, R17.3): не только снимки — программно: в нарисованных строках, подсказках значков и
        # именах для чтеца нет клавиш (на сенсорном их нет). Настройки «Графика» — кнопка полного экрана была «(F11)»
        # 1.12 (вторая внешняя проверка, Q9): шаблон шире (KEYS_TOUCH_RE: F1, F2, F11, Tab, Enter, Esc, Alt+Enter, M,
        # Windows); ещё вкладка «Игра», карточки справки настроек (наведением на каждый пункт окна) и текст самой
        # страницы (shell.html: видимые надписи, title, aria-label). Исключение — сводки для чтеца job.gd/tech.gd
        # (READER_KEY_RU): к телефону может быть подключена клавиатура, сверка с game.py.
        keys_re = KEYS_TOUCH_RE
        reader_ok = reader_key_ok()
        for st_name in ("hub", "settings_sound", "settings_graphics", "settings_access", "settings_game",
                        "step_f5_charge_0_2"):
            await set_stage(p, "set:texts=1")
            if not await stage(p, st_name):
                continue
            if st_name == "step_f5_charge_0_2":
                await p.press("Notes", wait=600)
            await p.pg.wait_for_timeout(600)
            await set_stage(p, "set:texts=1")              # заново: только то, что нарисовано на этом экране
            hovered = 0
            if st_name.startswith("settings_"):            # карточка справки — у пункта под указателем
                s_h = await p.state()                      # 1.12 (G7): и ползунки громкости (в buttons их нет)
                for bt in s_h.get("buttons", []) + s_h.get("sliders", []):
                    x, y = await p.at(bt[1] + bt[3] / 2, bt[2] + bt[4] / 2)
                    await p.pg.mouse.move(x, y)
                    await p.pg.wait_for_timeout(120)
                    hovered += 1
                await p.pg.mouse.move(1, 1)
            await p.pg.wait_for_timeout(700)
            stt = await p.state()
            page_txt = [reader_strip(x, reader_ok) for x in await p.pg.evaluate(PAGE_TEXTS_JS)]   # и дерево доступности движка
            tips = [reader_strip(x, reader_ok) for x in (stt.get("tips") or [])]
            seen = (stt.get("texts") or []) + tips + page_txt
            hits = sorted({x for x in seen if keys_re.search(x)})
            check(bool(stt.get("texts")) and not hits, f"{p.name} {st_name}: на сенсорном экране без клавиш в подписях, "
                                                       f"подсказках, именах для чтеца и на странице (строк {len(seen)}"
                                                       f"{f', наведено на {hovered} пунктов' if hovered else ''}): {hits[:6]}")
            await set_stage(p, "set:texts=0")
            g, c, _ = await game_rect(p)
            path = os.path.join(out, f"phone_b5_{lang}_{st_name}.png")
            await p.pg.screenshot(path=path, timeout=20000)
            Image.open(path).crop([round(v * 3) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
            n += 1
        # 1.12 (третья внешняя проверка, G3/G7): «Озвучка» в Настройках → Доступность — касанием включить и выключить;
        # сказанное (голос браузера window.__spoken и #wnb-live) — без клавиш (кроме сводок чтеца READER_KEY_RU)
        if await stage(p, "settings_access"):
            said, ons = [], []
            for _ in range(2):
                k0 = await p.pg.evaluate("window.__spoken.length")
                s0 = await p.state()
                await p.press("Acc_on", s0, wait=1200)
                said += await p.pg.evaluate(f"window.__spoken.slice({k0})")
                said.append(await p.pg.evaluate("(document.getElementById('wnb-live')||{}).textContent || ''"))
                ons.append((await p.state()).get("speech_on"))
            said = [x for x in said if x]
            hits = sorted({x for x in said if keys_re.search(reader_strip(x, reader_ok))})
            check(ons == [True, False] and len(said) >= 2 and not hits,
                  f"{p.name}: «Озвучка» касанием вкл → выкл ({ons}), сказано {len(said)} фраз без клавиш: {hits[:4]} "
                  f"(напр. {said[:2]})")
        p.check_console()
        await p.ctx.close()
    # телефон — название в шапке (30.11, владелец: перенос на телефоне не делаем) — блока там нет, снимков phone_… нет
    check(n > 0, f"jobhead: снимков {n} → jobhead/")


BARTY_SHOTS = (("phone", "aeroz_lock", 8, "ru", 2, 0, 0), ("phone", "aeroz_lock", 8, "en", 2, 0, 0),
               ("phone", "aeroz_lock", 8, "ru", 3, 0, 0), ("phone", "aeroz_lock", 8, "en", 3, 1, 0),
               ("phone", "aeroz_lock", 2, "ru", 2, 0, 0), ("phone", "aeroz_lock", 2, "en", 2, 0, 0),
               ("phone", "aeroz_lock", 2, "ru", 3, 0, 0), ("phone", "aeroz_lock", 2, "en", 3, 1, 0),
               ("phone", "f5_charge", 3, "ru", 2, 0, 0), ("phone", "f5_charge", 3, "ru", 3, 0, 0),
               ("phone", "f5_charge", 3, "en", 3, 1, 0), ("phone", "lift", 4, "en", 2, 0, 0),
               ("phone", "aeroz_lock", 8, "ru", 2, 0, 5),
               ("pc", "aeroz_lock", 8, "ru", 2, 0, 0), ("pc", "aeroz_lock", 8, "en", 3, 1, 0))


# (вид, состояние, кусок шутки Барти или "", язык, размер текста, лёгкий, нажатий «+», имя снимка)
BARTY_SHOTS_Q = (("phone", "job_aeroz_lock_diagnose", "", "ru", 2, 0, 0, "phone_aeroz_lock_diagnose_ru125"),
                 ("phone", "job_aeroz_lock_diagnose", "", "en", 2, 0, 0, "phone_aeroz_lock_diagnose_en125"),
                 ("phone", "stepn_aeroz_lock_0_2", "Антиопрокидыватели", "ru", 2, 0, 0, "phone_aeroz_lock_s3_antitip_ru125"),
                 ("phone", "stepn_aeroz_lock_0_2", "Антиопрокидыватели", "ru", 3, 0, 0, "phone_aeroz_lock_s3_antitip_ru150"),
                 ("phone", "testn_aeroz_lock_0", "", "ru", 2, 0, 0, "phone_aeroz_lock_test_ru125"),
                 ("phone", "testn_aeroz_lock_0", "", "en", 2, 0, 0, "phone_aeroz_lock_test_en125"),
                 ("phone", "stepn_focuscr_cable_0_0", "Электроколяску", "ru", 3, 0, 5, "phone_focuscr_cable_s1_ru150_zoom"),
                 ("phone", "job_dracul_speed_diagnose", "Мастер проверял давление", "ru", 3, 0, 0,
                  "phone_dracul_speed_diagnose_ru150"))


# 1.12 (третья внешняя проверка, G2): подпись детали у метки — на верхнем слое, в обход рамки Барти / «+ / −» / текста
# шага (tip:<деталь>@<ракурс> — tests/shots.gd); имя клиента под хвостиком пузыря клиента.
# (вид, состояние, язык, размер текста, нажатий «+», стадия подписи или "", имя снимка)
BARTY_SHOTS_G = (("phone", "stepn_aeroz_lock_0_8", "ru", 3, 0, "tip:anti_tip@18", "g2_phone_aeroz_lock_s9_antitip_ru150"),
                 ("phone", "stepn_focuscr_cable_0_0", "ru", 3, 5, "tip:tilt_cable@16", "g2_phone_focuscr_cable_s1_ru150_zoom_tip"),
                 ("pc", "stepn_focuscr_cable_0_0", "ru", 3, 5, "tip:tilt_cable@27", "g2_pc_focuscr_cable_s1_ru150_zoom_tip"),
                 ("pc", "job_flat_diagnose", "ru", 2, 0, "", "g2_pc_flat_diagnose_ru125_client_name"))


async def sc_barty(b):
    """1.12 (внешняя проверка R2, правило владельца по эскизам tools/barty_bubble_mock/): снимки пузыря наставника на
    шагах с ловушками Барти (телефон: не помещается в колонку — рамка у «+ / −»; компьютер — мельче кегль) →
    web_shots/barty/<вид>_<задание>_s<шаг>_<язык><размер>[f][_zoom].png (шаг — с 1, f — «лёгкий» шрифт, _zoom —
    коляска увеличена «+» до предела). Проверка «реплика целиком, рамка ни на чём» — selftest --only barty."""
    from PIL import Image
    out = os.path.join(SHOTS, "barty")
    os.makedirs(out, exist_ok=True)
    n = 0
    for view, jid, si, lang, text, font, zoom in BARTY_SHOTS:
        kw = dict(touch=True, mobile=True, w=780, h=360, dpr=3) if view == "phone" else dict(w=1280, h=720)
        p = await new_page(b, f"barty_{view}_{jid}{si}_{lang}{text}{font}{zoom}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}", f"set:font={font}", "hub"):
            await set_stage(p, x)
        if not await set_stage(p, f"stepn_{jid}_0_{si}"):       # рука пуста (ПК: выросшая карточка прячет Барти)
            check(False, f"{p.name}: состояние stepn_{jid}_0_{si} не встало")
            await p.ctx.close()
            continue
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 10, quiet=True)
        for _ in range(zoom):                              # «+» до наибольшего увеличения коляски
            await p.press("ZoomIn", wait=300)
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 400)
        await p.pg.wait_for_timeout(2500)                  # реплика допечаталась
        g, c, _ = await game_rect(p)
        path = os.path.join(out, f"{view}_{jid}_s{si + 1}_{lang}{(100, 112, 125, 150)[text]}{'f' if font else ''}{'_zoom' if zoom else ''}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kw.get("dpr", 1)) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        n += 1
        p.check_console()
        await p.ctx.close()
    check(n == len(BARTY_SHOTS), f"barty: снимков {n} из {len(BARTY_SHOTS)} → barty/")
    # 1.12 (вторая внешняя проверка Q1–Q4; снимки для владельца): осмотр при входе в задание, реплика с длинным словом
    # (ghost:<кусок> — шутка Барти на экране), экран проезда, «+» до предела → web_shots/barty/<имя>.png
    m = 0
    for view, st_name, ghost, lang, text, font, zoom, fname in BARTY_SHOTS_Q:
        kw = dict(touch=True, mobile=True, w=780, h=360, dpr=3) if view == "phone" else dict(w=1280, h=720)
        p = await new_page(b, f"bq_{fname}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}", f"set:font={font}", "hub"):
            await set_stage(p, x)
        if not await set_stage(p, st_name):
            check(False, f"{p.name}: состояние {st_name} не встало")
            await p.ctx.close()
            continue
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 10, quiet=True)
        if ghost:
            await set_stage(p, "ghost:" + ghost)
        for _ in range(zoom):
            await p.press("ZoomIn", wait=300)
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 400)
        await p.pg.wait_for_timeout(3000)                  # реплика допечаталась
        st = await p.state()
        g, c, _ = await game_rect(p)
        path = os.path.join(out, f"{fname}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kw.get("dpr", 1)) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        info(f"{p.name}: {st.get('screen')} → barty/{fname}.png")
        m += 1
        p.check_console()
        await p.ctx.close()
    check(m == len(BARTY_SHOTS_Q), f"barty: снимков для владельца {m} из {len(BARTY_SHOTS_Q)} → barty/")
    # 1.12 (третья внешняя проверка, G2): подпись детали у метки и имя клиента → web_shots/barty/g2_*.png
    k = 0
    for view, st_name, lang, text, zoom, tip, fname in BARTY_SHOTS_G:
        kw = dict(touch=True, mobile=True, w=780, h=360, dpr=3) if view == "phone" else dict(w=1280, h=720)
        p = await new_page(b, f"bg_{fname}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}", "set:font=0", "hub"):
            await set_stage(p, x)
        if not await set_stage(p, st_name):
            check(False, f"{p.name}: состояние {st_name} не встало")
            await p.ctx.close()
            continue
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 10, quiet=True)
        for _ in range(zoom):
            await p.press("ZoomIn", wait=300)
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 400)
        if tip:
            await set_stage(p, tip)
            await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 10, quiet=True)
        await p.pg.wait_for_timeout(3000)                  # реплики допечатались
        g, c, _ = await game_rect(p)
        path = os.path.join(out, f"{fname}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kw.get("dpr", 1)) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        info(f"{p.name}: {tip or 'имя клиента'} → barty/{fname}.png")
        k += 1
        p.check_console()
        await p.ctx.close()
    check(k == len(BARTY_SHOTS_G), f"barty: снимков G2 {k} из {len(BARTY_SHOTS_G)} → barty/g2_*")


async def sc_fixshots(b):
    """1.12 (внешняя проверка R3, R4, R6, R10): снимки для проверки глазами → web_shots/fixshots/: гараж с открытой
    карточкой (значки шапки поверх), телефон «Шаг назад» RU/EN 125 %, Настройки → Звук EN 125 %, Настройки → Графика
    на телефоне."""
    from PIL import Image
    out = os.path.join(SHOTS, "fixshots")
    os.makedirs(out, exist_ok=True)
    n = 0
    # 05.12 (четвёртая внешняя проверка, H4, H7): разбор провала t_pulse6/q_runin (RU 150 % обычный, EN 150 % «лёгкий»)
    # и спецификация t_pulse6/q_wear (EN 125 % «лёгкий», телефон и компьютер) — шестой элемент: «лёгкий» шрифт
    cases = (("pc", "en", 2, "garage_open", None), ("phone", "ru", 2, "step_f5_charge_0_3", "StepBack"),
             ("phone", "en", 2, "step_f5_charge_0_3", "StepBack"), ("pc", "en", 2, "settings_sound", None),
             ("phone", "ru", 2, "settings_graphics", None), ("phone", "en", 2, "settings_graphics", None),
             ("pc", "ru", 3, "tech_failed_q_runin", None, 0), ("phone", "en", 3, "tech_failed_q_runin", None, 1),
             ("phone", "en", 2, "tech_spec_q_wear", None, 1), ("pc", "en", 2, "tech_spec_q_wear", None, 1))
    for view, lang, text, st_name, press, *rest in cases:
        font = rest[0] if rest else 0
        kw = dict(touch=True, mobile=True, w=780, h=360, dpr=3) if view == "phone" else dict(w=1280, h=720)
        p = await new_page(b, f"fx_{view}_{lang}_{st_name}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if kw.get("mobile") and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}", f"set:font={font}", "hub"):
            await set_stage(p, x)
        if not await set_stage(p, st_name):
            check(False, f"{p.name}: состояние {st_name} не встало")
            await p.ctx.close()
            continue
        await p.pg.wait_for_timeout(1200)
        if press:
            await p.press(press, wait=900)
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 400)
        await p.pg.wait_for_timeout(500)
        g, c, _ = await game_rect(p)
        path = os.path.join(out, f"{view}_{lang}{(100, 112, 125, 150)[text]}{'f' if font else ''}_{st_name}"
                                 f"{'_' + press if press else ''}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kw.get("dpr", 1)) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        n += 1
        p.check_console()
        await p.ctx.close()
    check(n == len(cases), f"fixshots: снимков {n} из {len(cases)} → fixshots/")


HEADMSG_JOBS = (("brake", "brake"), ("iris_tilt", "longest_title"), ("cross6_back", "shortest_title"))


async def sc_headmsg(b):
    """Шапка экрана задания (30.11, владелец: название задания и модель — в шапке, «КОЛЁСА И КОСТИ» там нет, от конца
    названия до флажка — под сообщения): сообщение — в зоне по тексту по центру экрана (05.12, владелец; не входит
    по центру — ближе к центру внутри зоны, у её края; кегль 16 → 13, до 2 строк), а не входит — поверх названия
    целиком (от «назад»), кнопки не закрыты, обрубков названия нет. Компьютер и телефон, RU/EN, 125 и 150 %: «Звук выключен», ошибка с «Я НЕ СОГЛАСЕН», итог шага (телефон — в полосе), самое длинное сообщение
    (пропуск шага f5_charge); задания с самым длинным (iris_tilt) и коротким (cross6_back) названием.
    Снимки → web_shots/headmsg/<вид>_<язык><размер>_<что>.png."""
    from PIL import Image
    out = os.path.join(SHOTS, "headmsg")
    os.makedirs(out, exist_ok=True)
    n = 0
    over = {}

    async def snap(p, kw, tag, name, want):
        nonlocal n
        if not kw.get("touch"):
            await p.pg.mouse.move(2, 400)
        await p.pg.wait_for_timeout(700)
        st = await p.state()
        tb = st.get("toast_box")
        zn = st.get("head_zone") or []
        if want:
            hit = [x[0] for x in st.get("buttons", []) if tb and x[2] < 56 and _cross(_rx(tb[:4]), _rx(x[1:5]))]
            ok = bool(tb) and not hit and len(zn) == 4
            if ok:
                in_zone = tb[0] >= zn[0] - 0.5 and tb[0] + tb[2] <= zn[1] + 0.5
                covers = tb[0] <= zn[2] + 0.5 and tb[4]
                ok = in_zone or covers
                if in_zone and not covers:                 # 05.12: середина на 640 (UI.W / 2) или упёрта в край со
                    cx = (640 - tb[2] / 2) // 1            # стороны сдвига (по центру в зону не входит)
                    ok = (abs(tb[0] + tb[2] / 2 - 640) <= 1 or (cx < zn[0] and abs(tb[0] - zn[0]) <= 1)
                          or (cx + tb[2] > zn[1] and abs(tb[0] + tb[2] - zn[1]) <= 1))
                over[f"{tag}_{name}"] = "поверх" if covers else "в зоне"
            check(ok, f"{p.name} {name}: плашка {[round(v) for v in (tb or [])[:4]]} (поверх названия {tb[4] if tb else None}),"
                      f" зона {[round(v) for v in zn]}, на кнопках {hit if tb else '-'} «{st.get('toast', '')[:40]}»")
        g, c, _ = await game_rect(p)
        kk = kw.get("dpr", 1)
        stp = st.get("toast_step") or []                   # какой шаг правила сработал (а–д) и px — в имени файла
        sfx = ("_" + {"а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e"}.get(stp[0], str(stp[0])) + f"{stp[1]}px")             if want and stp else ""
        path = os.path.join(out, f"{tag}_{name}{sfx}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * kk) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3])]).save(path)
        n += 1

    async def stage(p, s):
        if not await set_stage(p, s):
            check(False, f"{p.name}: состояние {s} не встало")
            return None
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 8, quiet=True)
        return await p.state()

    for view, kw in (("pc", dict(w=1280, h=720)), ("phone", dict(touch=True, mobile=True, w=780, h=360, dpr=3))):
        for lang in ("ru", "en"):
            for text in (2, 3):
                p = await new_page(b, f"hm_{view}_{lang}{text}", legacy=SKIP_SEED, **kw)
                p.allow.append("ERR_NO_BUFFER_SPACE")
                if kw.get("mobile") and CHROMIUM:
                    await orient(p, kw["w"], kw["h"], True, kw["dpr"])
                await p.boot(f"&phone={1 if view == 'phone' else 0}")
                await title_ready(p)
                for x in (f"set:lang={lang}", f"set:text={text}", "hub"):
                    await set_stage(p, x)
                tag = f"{view}_{lang}{(100, 112, 125, 150)[text]}"
                st = await stage(p, "step_brake_0_4")
                if st:
                    await p.press("Sound", st, wait=300)                 # «Звук выключен»
                    await snap(p, kw, tag, "short", True)
                    await p.press("Sound", wait=300)
                st = await stage(p, "step_brake_0_4")
                if st:                                                 # ошибка: не та деталь — «Я НЕ СОГЛАСЕН»
                    other = next((x[0] for x in st.get("buttons", []) if x[0].startswith("Part_")
                                  and x[0] != "Part_" + st.get("step_part", "")), "")
                    if other:
                        await p.press(other, st, wait=400)
                        await snap(p, kw, tag, "error", True)
                st = await stage(p, "step_brake_0_4")
                if st:                                                 # итог шага (телефон — в полосе над плитками)
                    await p.press("Part_" + st.get("step_part", ""), st, wait=400)
                    await snap(p, kw, tag, "result", view == "pc")
                if await stage(p, "step_f5_charge_0_2"):               # самое длинное: пропуск шага с длинной сноской
                    await p.press("StepSkip", wait=400)
                    await snap(p, kw, tag, "longest_msg", True)
                for jid, name in HEADMSG_JOBS[1:]:
                    st = await stage(p, f"step_{jid}_0_0")
                    if st:
                        other = next((x[0] for x in st.get("buttons", []) if x[0].startswith("Part_")
                                      and x[0] != "Part_" + st.get("step_part", "")), "")
                        if other:
                            await p.press(other, st, wait=400)
                        await snap(p, kw, tag, name, bool(other))
                p.check_console()
                await p.ctx.close()
    info("headmsg: " + ", ".join(f"{k}: {v}" for k, v in over.items()))
    check(n > 0, f"headmsg: снимков {n} → headmsg/")


async def sc_sfxout(b):
    """Эффекты на ВЫХОДЕ движка (28.11: в браузере не звучал ни один эффект — кольцо шин из AudioServer.add_bus() на
    лету). Анализатор на всём, что идёт в AudioDestinationNode (LEVEL_JS): после жеста эффект даёт пик > 0,01; звук
    выключен (M) — пик ≈ 0; ползунок эффектов 0,9 → 0,3 — пик втрое ниже, общий 0,8 → 0,4 — вдвое; мини-игра спиц:
    звонкая (ping) и глухая (dull) спица слышны; насос — слышен; фоновая петля не запускается заново каждый кадр
    (одновременно играющих источников мало). Таблица уровней при настройках по умолчанию — в отчёт (info)."""
    if not CHROMIUM:
        skip_cdp("sfxout")
        return
    p = await new_page(b, "sfxout", legacy=SKIP_SEED)
    await p.ctx.add_init_script(LEVEL_JS)
    await p.ctx.add_init_script(SFX_JS)
    await p.boot()
    if not await p.pg.evaluate("!!(window.AudioContext || window.webkitAudioContext)"):
        skip_part("sfxout", "нет Web Audio")
        await p.ctx.close()
        return
    await to_hub(p)
    await p.pg.wait_for_timeout(800)

    async def peak(name=None, ms=700, press=None):
        await p.pg.evaluate("window.__peak = 0; window.__sfx.starts = []")
        if name:
            await set_stage(p, f"set:sfx={name}")
        if press:
            await p.press(press, wait=50)
        await p.pg.wait_for_timeout(ms)
        return await p.pg.evaluate("window.__peak"), await p.pg.evaluate("window.__sfx.starts.slice()")

    # фоновая петля: одновременно играющих и запусков за 3 с
    await p.pg.evaluate("window.__sfx.maxActive = window.__sfx.active; window.__sfx.starts = []")
    pk_amb, st_amb = await peak(ms=3000)
    act = await p.pg.evaluate("window.__sfx.maxActive")
    check(len(st_amb) <= 2 and act <= 4, f"{p.name}: фоновая петля за 3 с: запусков {len(st_amb)} {st_amb}, "
                                         f"одновременно играет не больше {act} (пик {pk_amb:.3f})")
    for x in ("set:vol_amb=0",):
        await set_stage(p, x)
    await p.pg.wait_for_timeout(500)
    levels = {}
    for nm in ("tick", "ok", "bad", "hover", "inspect", "hiss", "ping", "dull", "fanfare"):
        pk, st = await peak(nm, 1300 if nm in ("ping", "dull", "fanfare") else 700)
        levels[nm] = (round(pk, 3), st[:3])
    info(f"{p.name}: пик на выходе при настройках по умолчанию (общая 0,8 × эффекты 0,9; фон 0,45 — пик фона "
         f"{pk_amb:.3f}): " + ", ".join(f"{k} {v[0]}" for k, v in levels.items()))
    m = await mus_info(p)
    info(f"{p.name}: музыка — элементом, vol {m.get('vol')}")
    check(levels["tick"][0] > 0.01, f"{p.name}: эффект «tick» слышен на выходе: пик {levels['tick'][0]}")
    clip = [k for k, v in levels.items() if v[0] > 0.9]
    check(not clip, f"{p.name}: на выходе нет клиппинга (пик > 0,9): {clip}")
    # звук выключен
    await p.pg.mouse.move(5, 5)
    await p.key("m", 300)
    pk_off, _ = await peak("tick")
    await p.key("m", 300)
    check(pk_off < 0.001, f"{p.name}: звук выключен (M) — пик {pk_off:.4f}")
    # ползунки
    await set_stage(p, "set:vol_sfx=0.9")
    a, _ = await peak("ok")
    await set_stage(p, "set:vol_sfx=0.3")
    b2, _ = await peak("ok")
    r = b2 / a if a else 0
    check(a > 0.01 and abs(r - 1 / 3) < 0.08, f"{p.name}: ползунок эффектов 0,9 → 0,3: пик {a:.3f} → {b2:.3f} "
                                             f"(отношение {r:.2f}, ждали 0,33)")
    await set_stage(p, "set:vol_sfx=0.9")
    await set_stage(p, "set:vol_master=0.8")
    a, _ = await peak("ok")
    await set_stage(p, "set:vol_master=0.4")
    b2, _ = await peak("ok")
    r = b2 / a if a else 0
    check(a > 0.01 and abs(r - 0.5) < 0.08, f"{p.name}: общая громкость 0,8 → 0,4: пик {a:.3f} → {b2:.3f} "
                                           f"(отношение {r:.2f}, ждали 0,5)")
    await set_stage(p, "set:vol_master=0.8")
    # мини-игра спиц Тилли: звонкая и глухая спица
    if await set_stage(p, "mini_ping"):
        await p.pg.wait_for_timeout(600)
        pk_p, st_p = await peak(press="Spoke_2", ms=1300)
        pk_d, st_d = await peak(press="Spoke_5", ms=1300)
        check(pk_p > 0.01 and pk_d > 0.01, f"{p.name}: спицы — звонкая (ping): пик {pk_p:.3f}, буферы {st_p}; "
                                           f"глухая (dull): пик {pk_d:.3f}, буферы {st_d}")
    if await set_stage(p, "mini_pump"):
        await p.pg.wait_for_timeout(600)
        pk_h, st_h = await peak(press="Pump", ms=900)
        check(pk_h > 0.01, f"{p.name}: насос — пик {pk_h:.3f}, буферы {st_h}")
    # 30.11 (аудит, Б8): ползунок фона «тянут» — 25 значений за ~1,5 с; петля не должна перезапускаться на каждое
    await set_stage(p, "hub")
    await set_stage(p, "set:vol_amb=0.45")
    await p.pg.wait_for_timeout(1500)
    await p.pg.evaluate("window.__sfx.starts = []")
    for i in range(25):
        await set_stage(p, f"set:vol_amb={0.45 - 0.3 * abs(((i % 10) - 5) / 5):.3f}")
        await p.pg.wait_for_timeout(40)
    await p.pg.wait_for_timeout(600)
    st_drag = await p.pg.evaluate("window.__sfx.starts.slice()")
    loops = [x for x in st_drag if x > 3]                  # длинные буферы — фоновая петля (эффекты короче 3 с)
    check(len(loops) <= 8, f"{p.name}: ползунок фона — 25 изменений: запусков петли {len(loops)} (буферы {st_drag[:12]}), "
                           f"ждали не больше 8 (раньше — на каждое изменение)")
    # 30.11 (аудит, Б2): вкладка скрыта — фоновая петля и эффекты не звучат (контексты движка на паузе), видна — снова
    await set_stage(p, "hub")
    await set_stage(p, "set:vol_amb=0.45")
    await p.pg.wait_for_timeout(1200)
    vis = "(h) => { Object.defineProperty(document, 'hidden', {configurable: true, get: () => h}); " \
          "Object.defineProperty(document, 'visibilityState', {configurable: true, get: () => h ? 'hidden' : 'visible'}); " \
          "document.dispatchEvent(new Event('visibilitychange')); if (h) window.dispatchEvent(new Event('pagehide')); }"
    states = "window.__an.map(a => a.context.state).join(',')"
    pk_vis, _ = await peak(ms=1500)
    await p.pg.evaluate(vis, True)
    await p.pg.wait_for_timeout(300)
    pk_hid, _ = await peak("ok", 2000)
    st_hid = await p.pg.evaluate(states)
    # 30.11 (внешняя проверка R17.1): контекстов нет — проверять нечего (all([]) был истиной), это отказ, а не «тишина»
    ctx_hid = [x for x in st_hid.split(",") if x]
    check(bool(ctx_hid) and (pk_hid < 0.001 or all(x == "suspended" for x in ctx_hid)),
          f"{p.name}: вкладка скрыта — пик за 2 с {pk_hid:.4f}, контексты {st_hid or 'нет ни одного'} "
          f"(видна было {pk_vis:.3f})")
    await p.pg.evaluate(vis, False)
    await p.pg.mouse.click(5, 5)
    await p.pg.wait_for_timeout(500)
    pk_back, _ = await peak("ok", 1300)
    check(pk_back > 0.01, f"{p.name}: вкладка снова видна — звук вернулся: пик {pk_back:.3f}, контексты "
                          f"{await p.pg.evaluate(states)}")
    p.check_console()
    await p.ctx.close()


async def sc_volslide(b):
    if not CHROMIUM:                                      # перетаскивание касанием — через CDP
        skip_cdp("volslide")
        return
    """Ползунки громкости касанием (обычный вид и телефон): перетаскивание меняет значение (Settings.vol); громкость
    эффектов измерена по сигналу движка (Chromium): ползунок эффектов 0,9 и 0,25 — пик звука «ok» во столько же раз
    меньше. Музыка и фон — в 0, чтобы слышать только эффект."""
    for view, kw in (("normal", dict(touch=True, mobile=True, w=1280, h=720)),     # касания, обычная раскладка (?phone=0)
                     ("phone", dict(touch=True, mobile=True, w=780, h=360, dpr=3))):
        p = await new_page(b, f"vol_{view}", legacy=SKIP_SEED, **kw)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        if CHROMIUM:
            await p.ctx.add_init_script(LEVEL_JS)
        if view == "phone" and CHROMIUM:
            await orient(p, kw["w"], kw["h"], True, kw["dpr"])
        await p.boot(f"&phone={1 if view == 'phone' else 0}")
        await title_ready(p)
        await to_hub(p)
        for x in ("set:vol_music=0", "set:vol_amb=0", "settings_sound"):
            await set_stage(p, x)
        await p.pg.wait_for_timeout(800)
        st = await p.state()
        sl = {s[0]: s for s in st.get("vol_sliders", [])}
        if "Vol_sfx" not in sl:
            check(False, f"{p.name}: ползунков громкости нет в состоянии ({list(sl)})")
            await p.ctx.close()
            continue
        s = sl["Vol_sfx"]
        y = s[2] + s[4] / 2
        xa, py = await p.at(s[1] + 12 + (s[3] - 24) * 0.9, y)
        xb, _ = await p.at(s[1] + 12 + (s[3] - 24) * 0.25, y)
        x0, _ = await p.at(s[1] + 12 + (s[3] - 24) * 0.6, y)
        pk_hi = await sfx_peak(p, x0, py, xa)
        st1 = await p.state()
        pk_lo = await sfx_peak(p, xa, py, xb)
        st2 = await p.state()
        v1, v2 = st1.get("vol", {}).get("sfx"), st2.get("vol", {}).get("sfx")
        check(v1 is not None and v2 is not None and v1 > 0.75 and v2 < 0.4,
              f"{p.name}: ползунок эффектов касанием — {v1} → {v2} (Settings.vol)")
        if CHROMIUM:
            ratio = (pk_lo / pk_hi) if pk_hi else None
            info(f"{p.name}: пик эффекта «ok»: при {v1} — {pk_hi:.4f}, при {v2} — {pk_lo:.4f}, отношение {ratio}")
            an = await p.pg.evaluate("window.__anInfo ? __anInfo() : '-'")
            info(f"{p.name}: {an}")
            # 30.11 (внешняя проверка R17.2): сигнала движка на выходе нет — отказ, а не молчаливый «ok» (с 28.11, после
            # починки эффектов, сигнал в Chromium без окна виден: пик ≈ 0,28)
            check(pk_hi > 0.001 and ratio is not None and bool(v1) and v2 is not None and abs(ratio - v2 / v1) < 0.12,
                  f"{p.name}: громкость эффекта дошла до звука: пик {pk_hi:.4f} → {pk_lo:.4f} (отношение "
                  f"{(ratio or 0):.2f}, по ползунку {(v2 / v1) if v1 and v2 is not None else '?'}; пик ≤ 0,001 — "
                  f"сигнала движка на выходе нет)")
        p.check_console()
        await p.ctx.close()


AUDIO_SESSION_JS = """
(() => { if (!navigator.audioSession) { const s = { type: 'auto', state: 'inactive' };
  try { Object.defineProperty(Navigator.prototype, 'audioSession', { configurable: true, get() { return s; } }); } catch (e) {} } })();
"""


async def music_ios_run(b, label, session):
    """Эмуляция iPhone (28.11, снимки ?diag=1 с iOS 26: проба на new Audio() «громкость задаётся», а у настоящего
    элемента — нет): UA iPhone, касания, громкость элемента не задаётся. Способ по умолчанию — не element (буфер, где
    есть Web Audio; в WebKit Playwright его нет — элемент, выключение через muted); уровень и M — через gain; есть
    navigator.audioSession (подмена) → type «playback»; нет → тихий <audio> играет после жеста."""
    p = await new_page(b, f"music_{label}", legacy=SKIP_SEED)
    await p.ctx.add_init_script(env_js(IPHONE_UA, 390, 844, True, True, False, 5))
    await p.ctx.add_init_script(IOS_VOLUME_JS)
    if session:
        await p.ctx.add_init_script(AUDIO_SESSION_JS)
    await p.boot("&phone=0")
    env = json.loads(await p.pg.evaluate("JSON.stringify(window.wnbEnv)"))
    check(env.get("ios") is True, f"{p.name}: страница поняла, что это iOS (ios={env.get('ios')})")
    if session:
        t = await p.pg.evaluate("navigator.audioSession ? navigator.audioSession.type : 'нет'")
        check(t == "playback", f"{p.name}: navigator.audioSession.type = {t} (ждали playback)")
    has_ac = await p.pg.evaluate("!!(window.AudioContext || window.webkitAudioContext)")
    await to_hub(p)
    s = await mus_playing(p)
    check(s.startswith("playing"), f"{p.name}: после жеста музыка играет ({s[:60]})")
    want = "buffer" if has_ac else "element"
    m = await mus_wait(p, lambda m: m.get("mode") == want and (not has_ac or m.get("ctx") == "running"), 10)
    info(f"{p.name}: {m}")
    check(m.get("mode") == want, f"{p.name}: способ по умолчанию {m.get('mode')} (ждали {want}"
                                 f"{'' if has_ac else ': в этом движке нет Web Audio'})")
    path = await p.pg.evaluate("window.wnbSessionPath ? wnbSessionPath() : '-'")
    check(path.startswith("ПУТЬ 1" if session else "ПУТЬ 2"), f"{p.name}: путь при беззвучном режиме — {path}")
    if not session:
        sil = await p.pg.evaluate("window.wnbSilent ? wnbSilent() : '-'")
        check(sil.startswith("играет"), f"{p.name}: без audioSession — тихий элемент: {sil}")
    if has_ac:
        await mus_stage(p, "vol_music=0.3")
        m = await mus_wait(p, lambda m: m.get("gain") is not None and abs(m["gain"] - m["vol"]) < 0.02, 3)
        check(m.get("gain") is not None and abs(m["gain"] - m["vol"]) < 0.02 and m["vol"] > 0,
              f"{p.name}: уровень через gain: vol {m.get('vol')}, gain {m.get('gain')}")
    await p.pg.mouse.move(5, 5)
    await p.key("m", 500)
    m = await mus_wait(p, lambda m: m.get("muted") is True or (m.get("gain") is not None and m["gain"] < 0.01), 3)
    check((m.get("gain") is not None and m["gain"] < 0.01) or m.get("muted") is True,
          f"{p.name}: M глушит: gain {m.get('gain')}, muted {m.get('muted')}")
    await p.key("m", 500)
    st = await p.state()
    await p.press("Sound", st, wait=500)
    m = await mus_wait(p, lambda m: m.get("muted") is True or (m.get("gain") is not None and m["gain"] < 0.01), 3)
    check((m.get("gain") is not None and m["gain"] < 0.01) or m.get("muted") is True,
          f"{p.name}: кнопка звука глушит: gain {m.get('gain')}, muted {m.get('muted')}")
    p.check_console()
    await p.ctx.close()


async def music_buf_run(b):
    """?musgain=2 — музыка без <audio>: fetch → decodeAudioData → AudioBufferSourceNode → GainNode. После жеста играет
    (mode buffer, контекст running, одна дорожка), уровень в gain следует за ползунком, M — gain 0, смена темы — играет
    новая (старая остановлена), pagehide/pageshow — пауза и снова играет."""
    p = await new_page(b, "music_buffer", legacy=SKIP_SEED)
    await p.boot("&musgain=2")
    has_ac = await p.pg.evaluate("!!(window.AudioContext || window.webkitAudioContext)")
    if not has_ac:
        info(f"{p.name}: нет AudioContext ({BROWSER}) — способ buffer не проверить")
        await p.ctx.close()
        return
    await to_hub(p)
    m = await mus_wait(p, lambda m: m.get("mode") == "buffer" and m.get("playing") and m.get("ctx") == "running", 10)
    info(f"{p.name}: {m}")
    check(m.get("mode") == "buffer" and m.get("playing") and m.get("dur", 0) > 5,
          f"{p.name}: дорожка скачана и играет (mode {m.get('mode')}, {m.get('state')}, {m.get('dur')} с, ctx {m.get('ctx')})")
    src0 = m.get("src", "")
    for x in (0.6, 0.3):
        await mus_stage(p, f"vol_music={x}")
        m = await mus_wait(p, lambda m: m.get("gain") is not None and abs(m["gain"] - m["vol"]) < 0.02, 3)
        st = await p.state()
        check(abs(m["vol"] - st.get("music_lvl", -1)) < 0.03 and abs(m["gain"] - m["vol"]) < 0.02,
              f"{p.name}: ползунок музыки {x}: vol {m['vol']} (игра {st.get('music_lvl')}), gain {m['gain']}")
    await p.pg.mouse.move(5, 5)
    await p.key("m", 500)
    m = await mus_wait(p, lambda m: (m.get("gain") or 0) < 0.01, 3)
    check((m.get("gain") or 0) < 0.01, f"{p.name}: M — gain {m.get('gain')}")
    await p.key("m", 500)
    await set_stage(p, "guild_open")                      # другая тема — другая дорожка
    m = await mus_wait(p, lambda m: m.get("src") != src0 and m.get("playing"), 10)
    check(m.get("src") != src0 and m.get("playing") and m.get("state") == "playing",
          f"{p.name}: смена темы — играет новая дорожка ({src0.split('/')[-1]} → {str(m.get('src')).split('/')[-1]}, "
          f"{m.get('state')})")
    await p.pg.evaluate("window.dispatchEvent(new Event('pagehide'))")
    await p.pg.wait_for_timeout(300)
    sh = await p.pg.evaluate("wnbMusic.state()")
    await p.pg.evaluate("window.dispatchEvent(new Event('pageshow'))")
    s = await mus_playing(p, 5)
    check(sh.startswith("paused") and s.startswith("playing"), f"{p.name}: pagehide — {sh[:6]}, pageshow — {s[:7]}")
    p.check_console()
    await p.ctx.close()
    await music_buf_hang(b)


async def music_buf_hang(b):
    """30.11 (внешняя проверка R9): ?musgain=2, дорожка «висит» (сеть не отвечает) — у загрузки тайм-аут (здесь
    ?mustmo=2000), тема не остаётся в 'loading' навсегда; сеть вернулась — при входе на другой экран с той же темой
    (мастерская → гараж, обе workshop) дорожка качается заново и играет. Раньше — голый fetch без тайм-аута.
    1.12 (Q10): ещё pagehide посреди скачивания и выключенный звук при долгом обрыве (без цикла повторов)."""
    hang = {"on": True, "n": 0}

    async def hang_mus(r, path):
        if hang["on"] and "/music/" in path:
            hang["n"] += 1
            await asyncio.sleep(30)
            try:
                await r.abort()
            except Exception:
                pass
            return True
        return False
    p = await new_page(b, "music_buffer_hang", legacy=SKIP_SEED, hook=hang_mus)
    p.allow += ["net::", "Failed to load"]
    await p.boot("&musgain=2&mustmo=2000")
    if not await p.pg.evaluate("!!(window.AudioContext || window.webkitAudioContext)"):
        info(f"{p.name}: нет AudioContext ({BROWSER}) — способ buffer не проверить")
        await p.ctx.close()
        return
    await to_hub(p)
    m = await mus_wait(p, lambda m: m.get("state") == "error" and hang["n"] >= 2, 15)   # тайм-аут + сам повтор через 4 с
    st1 = m.get("state")
    hang["on"] = False
    await set_stage(p, "garage")                             # та же тема workshop — игра просит страницу повторить
    m = await mus_wait(p, lambda m: m.get("playing") and m.get("state") == "playing", 15)
    check(st1 == "error" and m.get("playing") and m.get("state") == "playing",
          f"{p.name}: дорожка зависла — тайм-аут ('{st1}', запросов {hang['n']}), та же тема на другом экране — скачана и "
          f"играет ({m.get('state')}, {m.get('dur')} с)")
    p.check_console()
    await p.ctx.close()

    # 1.12 (вторая внешняя проверка, Q10): pagehide посреди скачивания дорожки — загрузка отменена (не 'loading'
    # навсегда), пока страница скрыта, сама не повторяется; вернулись (видна, pageshow) — качается заново и играет
    # 1.12 (третья внешняя проверка, G7): и возврат только событием visibilitychange, без pageshow (iPhone: блокировка
    # экрана — pageshow не приходит)
    for back in ("pageshow", "visibilitychange"):
        hang.update(on=True, n=0)
        p = await new_page(b, "music_buffer_leave" + ("" if back == "pageshow" else "_vis"), legacy=SKIP_SEED, hook=hang_mus)
        p.allow += ["net::", "Failed to load"]
        await p.boot("&musgain=2&mustmo=20000")
        await to_hub(p)
        m = await mus_wait(p, lambda m: m.get("state") == "loading" and hang["n"] >= 1, 10)
        st0 = m.get("state")
        await p.pg.evaluate(HIDDEN_JS, [True, True])
        await p.pg.evaluate(PT_JS, ["pagehide", False])
        m = await mus_wait(p, lambda m: m.get("state") == "error", 3)
        st1, n1 = m.get("state"), hang["n"]
        await p.pg.wait_for_timeout(5500)                     # сам повтор (через 4 с) — только если страница не ушла
        n2 = hang["n"]
        hang["on"] = False
        await p.pg.evaluate(HIDDEN_JS, [False, True])
        if back == "pageshow":
            await p.pg.evaluate(PT_JS, ["pageshow", False])
        m = await mus_wait(p, lambda m: m.get("playing") and m.get("state") == "playing", 15)
        await p.pg.evaluate(HIDDEN_JS, [None, False])
        check(st0 == "loading" and st1 == "error" and n2 == n1 and m.get("playing"),
              f"{p.name}: pagehide посреди скачивания ({st0}) — отменено ('{st1}'), пока скрыта, запросов {n1} → {n2}; "
              f"вернулись ({'visibilitychange + pageshow' if back == 'pageshow' else 'только visibilitychange'}) — "
              f"скачана и играет ({m.get('state')}, {m.get('dur')} с)")
        p.check_console()
        await p.ctx.close()

    # звук выключен (M) и сеть долго не отвечает: повторов не больше двух (тайм-аут + один сам), без цикла; звук
    # включили, сеть вернулась, та же тема на другом экране — играет, gain по ползунку (выключен — 0)
    hang.update(on=True, n=0)
    p = await new_page(b, "music_buffer_mute", legacy=SKIP_SEED, hook=hang_mus)
    p.allow += ["net::", "Failed to load"]
    await p.boot("&musgain=2&mustmo=2000")
    await to_hub(p)
    await p.pg.mouse.move(5, 5)
    await p.key("m", 500)
    st = await p.state()
    snd0 = st.get("sound")
    await p.pg.wait_for_timeout(14000)                        # тайм-аут 2 с + повтор через 4 с + запас: цикла нет
    n_long = hang["n"]
    m_err = await mus_info(p)
    hang["on"] = False
    await set_stage(p, "garage")
    m_mute = await mus_wait(p, lambda m: m.get("state") in ("playing", "decoded", "pending") or not m.get("want", True), 10)
    await p.key("m", 500)
    m_on = await mus_wait(p, lambda m: m.get("playing") and (m.get("gain") or 0) > 0.01, 15)
    check(n_long <= 2 and m_err.get("state") != "loading" and (m_mute.get("gain") or 0) < 0.01
          and m_on.get("playing") and (m_on.get("gain") or 0) > 0.01,
          f"{p.name}: звук выключен ({snd0}), сеть 14 с не отвечает — запросов {n_long} (не больше 2), дорожка "
          f"'{m_err.get('state')}'; при выключенном звуке gain {m_mute.get('gain')} ({m_mute.get('state')}); включили — "
          f"играет ({m_on.get('state')}), gain {m_on.get('gain')}")
    p.check_console()
    await p.ctx.close()



async def sc_toast(b):
    """Плашка сообщений сверху (28.11, владелец: «по размеру текста, а не во всю длину»; закрывала кнопку звука и
    название игры): нажать кнопку звука в мастерской и в задании (обычный вид и телефон), сообщение ремонта
    («Инструмент верный, но не та деталь.», RU/EN; с 01.12 без «Цель: …» и короче — длинное сообщение проверяет
    phone_check.gd TOAST_MSGS) и RU при 150 % — плашка не на кнопках шапки, не во всю ширину, не
    на названии игры (кроме случаев, когда левее него не помещается — toast_box[4]); снимки шапки → web_shots/toast/."""
    from PIL import Image
    out = os.path.join(SHOTS, "toast")
    os.makedirs(out, exist_ok=True)
    n = 0

    async def snap(p, kw, fname):
        nonlocal n
        await p.pg.wait_for_timeout(500)
        st = await p.state()
        tb = st.get("toast_box")
        if not tb:
            check(False, f"{p.name} {fname}: плашки нет")
            return
        r = _rx(tb[:4])
        btn = [x for x in st.get("buttons", []) if x[2] < 56]
        hit = [x[0] for x in btn if _cross(r, _rx(x[1:5]))]
        br = st.get("brand_box") or [0, 0, 0, 0]
        on_brand = br[2] > 0 and _cross(r, _rx(br))
        check(not hit and tb[2] < 1100 and r[0] >= 0 and r[2] <= 1280 and (not on_brand or tb[4]),
              f"{p.name} {fname}: плашка {[round(v) for v in tb[:4]]} — на кнопках {hit}, ширина {round(tb[2])}, "
              f"на названии игры {on_brand} (левее не помещалась: {tb[4]})")
        g, c, _ = await game_rect(p)
        k = kw.get("dpr", 1)
        path = os.path.join(out, f"{fname}.png")
        await p.pg.screenshot(path=path, timeout=20000)
        Image.open(path).crop([round(v * k) for v in (g[0], g[1], g[0] + g[2], g[1] + g[3] * 0.13)]).save(path)
        n += 1

    for view, kw in (("pc", dict(w=1280, h=720)), ("phone", dict(touch=True, mobile=True, w=780, h=360, dpr=3))):
        for lang, text in (("ru", 0), ("en", 0), ("ru", 3)):
            p = await new_page(b, f"toast_{view}_{lang}{text}", legacy=SKIP_SEED, **kw)
            p.allow.append("ERR_NO_BUFFER_SPACE")
            if kw.get("mobile") and CHROMIUM:
                await orient(p, kw["w"], kw["h"], True, kw["dpr"])
            await p.boot(f"&phone={1 if view == 'phone' else 0}")
            await title_ready(p)
            for x in (f"set:lang={lang}", f"set:text={text}", "hub", "set:vol_master=0.8"):
                await set_stage(p, x)
            tag = f"{view}_{lang}{'' if text == 0 else 150}"
            await p.press("Sound", wait=200)                 # «Звук выключен (M — включить)»
            await snap(p, kw, f"{tag}_hub_sound_off")
            await p.press("Sound", wait=200)
            await set_stage(p, "job_flat_repair")
            await p.press("Part_brake", wait=200)            # не та деталь: «Инструмент верный, но не та деталь.»
            await snap(p, kw, f"{tag}_job_wrong_part")
            await p.press("Sound", wait=200)
            await snap(p, kw, f"{tag}_job_sound_off")
            await p.press("Sound", wait=200)
            p.check_console()
            await p.ctx.close()
    check(n > 0, f"toast: снимков {n} → toast/")


async def sc_seatrough(b):
    """Кабинет посадки, «шероховатости» (25.11) — снимки для владельца в tests/web_shots/seat_rough/: телефон 780×360
    dpr 3 — примерка Искры в начале (все «⚠» видны сразу или листанием касанием по блоку; страницы — «…_page2»), RU/EN
    100 и 150 %, уроки RU 100/150 %; компьютер 1280×720 — уроки RU 125/150 %, EN 125 % (значки при любом тексте),
    крупный план списка ×2 (RU 150 %), примерка Искры RU 150 % / EN 125 % (листание щелчком)."""
    out = os.path.join(SHOTS, "seat_rough")
    os.makedirs(out, exist_ok=True)

    async def stage(p, name, wait=1800):
        if not await set_stage(p, name):
            check(False, f"{p.name}: состояние {name} не встало")
            return False
        await p.wait(lambda q: q["frames"]["queue"] == 0 and q["frames"]["inflight"] == 0, "кадры", 6, quiet=True)
        await p.pg.wait_for_timeout(wait)                 # реплика Мортимера допечаталась
        return True

    rows = []
    for lang, text in (("ru", 0), ("en", 0), ("ru", 3), ("en", 3)):
        tag = f"{lang}{'' if text == 0 else 150}"
        p = await new_page(b, f"sr_phone_{tag}", legacy=SKIP_SEED, touch=True, mobile=True, w=780, h=360, dpr=3)
        p.allow.append("ERR_NO_BUFFER_SPACE")
        await orient(p, 780, 360, True, 3)
        await p.boot("&phone=1")
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}"):
            await set_stage(p, x)
        st = await p.state()
        check(st.get("phone") is True, f"{p.name}: телефонный режим ({st.get('phone')})")
        if lang == "ru" and await stage(p, "seat_lessons"):     # уроки — до примерки (seat_lessons вкладку не ставит)
            st = await p.state()
            les = [b_ for b_ in st.get("buttons", []) if b_[0].startswith("Lesson_")]
            check(bool(les) and all(round(b_[4]) == 48 for b_ in les), f"{p.name}: кнопки уроков 48 "
                  f"({sorted({round(b_[4]) for b_ in les})})")
            await p.pg.screenshot(path=os.path.join(out, f"phone_{tag}_lessons.png"), timeout=20000)
        if await stage(p, "seat_fit_golem", 600):
            await p.press("Case_5", wait=1800)
            st = await p.state()
            check(st.get("seat", {}).get("case") == 5, f"{p.name}: касание Искры — клиент выбран")
            r = await warn_reach(p, f"телефон {tag}: Искра в начале примерки", os.path.join(out, f"phone_{tag}_fit_iskra"))
            rows.append((f"телефон {tag}",) + r)
        p.check_console()
        await p.ctx.close()
    for lang, text, fit in (("ru", 2, False), ("ru", 3, True), ("en", 2, True)):
        tag = f"{lang}{[100, 112, 125, 150][text]}"
        p = await new_page(b, f"sr_desk_{tag}", legacy=SKIP_SEED, w=1280, h=720, dpr=2 if text == 3 else 1)
        await p.boot()
        await title_ready(p)
        for x in (f"set:lang={lang}", f"set:text={text}"):
            await set_stage(p, x)
        if await stage(p, "seat_lessons"):
            await p.pg.screenshot(path=os.path.join(out, f"desk_{tag}_lessons.png"), timeout=20000,
                                  **({"scale": "css"} if text == 3 else {}))
            if text == 3:                                 # крупный план списка уроков ×2 (dpr 2)
                x0, y0 = await p.at(776, 108)
                x1, y1 = await p.at(1260, 310)
                await p.pg.screenshot(path=os.path.join(out, f"desk_{tag}_lessons_zoom.png"), timeout=20000,
                                      clip={"x": x0, "y": y0, "width": x1 - x0, "height": y1 - y0})
        if fit and await stage(p, "seat_fit_golem", 600):
            await p.press("Case_5", wait=1800)
            r = await warn_reach(p, f"компьютер {tag}: Искра в начале примерки", os.path.join(out, f"desk_{tag}_fit_iskra"))
            rows.append((f"компьютер {tag}",) + r)
        p.check_console()
        await p.ctx.close()
    for r in rows:
        info(f"seatrough: {r[0]} — «⚠» всего {r[1]}, видно сразу {r[2]}, страниц {r[3]}, кегль {r[4]}")
    check(len(rows) == 6, f"seatrough: Искра снята {len(rows)} раз из 6 → seat_rough/")


# ---------------- игра в рамке чужого сайта (страница WordPress) ----------------
# На сайте игроки открывают https://www.openassistivetech.org/wheels-and-bones/, где игра стоит в <iframe> (блок
# wordpress_embed.html; для Godot-версии — godot/web/wordpress_embed_godot.html). Здесь та же страница-обёртка — из
# настоящего файла блока, только адрес рамки заменён на проверяемую сборку (+ ?test=1, и «test» добавлен к
# пробрасываемым параметрам — без него игра не отдаёт window.wnbState). Обёртка — на ДРУГОМ сайте: localhost:<порт>
# против 127.0.0.1 игры (другой хост, а не только порт: браузеры делят хранилище рамки по сайту верхнего уровня, а
# порт сайта не меняет). Ничего наружу: обёртка — свой маленький сервер.
WRAP_PORT = int(os.environ.get("WNB_WRAP_PORT", "8065"))
WRAP_NETLOC = f"localhost:{WRAP_PORT}"
WRAP = f"http://{WRAP_NETLOC}/"
EMBED_NEW = os.path.join(GODOT, "web", "wordpress_embed_godot.html")
EMBED_OLD = os.path.join(os.path.dirname(GODOT), "wordpress_embed.html")
EMBED_FWD = '["load","jobs","seat","from","title"]'
GAME_PREFIX = URL.split("?")[0]


def embed_block(src, allow=None):
    """Блок WordPress из файла src: рамка → проверяемая сборка (?test=1), «test» пробрасывается; allow — заменить
    атрибут allow рамки (проверка без clipboard-write)."""
    block = open(src, encoding="utf-8").read()
    m = re.search(r'(<iframe id="wnb-frame"[^>]*?\ssrc=")([^"]*)(")', block)
    if not m or EMBED_FWD not in block:
        raise SystemExit(f"{src}: не нашёл рамку wnb-frame или список пробрасываемых параметров")
    block = block[:m.start(2)] + GAME_PREFIX + "?test=1" + block[m.end(2):]
    block = block.replace(EMBED_FWD, EMBED_FWD[:-1] + ',"test"]', 1)
    if allow is not None:
        block, n = re.subn(r'(<iframe id="wnb-frame"[^>]*?\sallow=")([^"]*)(")', lambda q: q.group(1) + allow + q.group(3),
                           block, 1)
        if not n:
            raise SystemExit(f"{src}: у рамки нет allow")
    # страница «как на сайте»: шапка темы, отступы по краям; блок — как есть
    return ("<!DOCTYPE html><html lang=\"en\"><head><meta charset=\"utf-8\">"
            "<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\"><title>Wheels &amp; Bones — embed test</title>"
            "</head><body style=\"margin:0;font:16px/1.5 Georgia,serif;background:#fff;color:#222\">"
            "<header style=\"height:64px;background:#2b3a4a;color:#fff;padding:12px 16px;box-sizing:border-box\">"
            "Open Assistive Tech (test page)</header><div id=\"main\" style=\"padding:8px 16px\">"
            + block + "</div></body></html>")


def embed_allow(src):
    m = re.search(r'<iframe id="wnb-frame"[^>]*?\sallow="([^"]*)"', open(src, encoding="utf-8").read())
    return m.group(1) if m else ""


def wrap_server(pages):
    """Сервер страниц-обёрток: {путь: html}. Возврат: сервер (shutdown/server_close — в конце)."""
    import http.server
    import threading

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            body = pages.get(urllib.parse.urlsplit(self.path).path)
            if body is None:
                self.send_response(404)
                self.end_headers()
                return
            raw = body.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            self.wfile.write(raw)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", WRAP_PORT), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


class FramePg:
    """Страница-обёртка, у которой evaluate/fill/press идут в рамку игры (остальное — мышь, касания, клавиатура,
    снимки, перезагрузка — у страницы). Рамки ещё нет (до загрузки) — evaluate идёт в саму страницу."""

    def __init__(self, page):
        self._p = page

    def frame(self):
        return next((f for f in self._p.frames if f.url.startswith(GAME_PREFIX)), None)

    async def _f(self):
        for _ in range(100):
            f = self.frame()
            if f is not None:
                return f
            await self._p.wait_for_timeout(100)
        raise RuntimeError("нет рамки игры на странице-обёртке")

    async def evaluate(self, *a, **k):
        f = self.frame()
        return await (f or self._p).evaluate(*a, **k)

    async def fill(self, *a, **k):
        return await (await self._f()).fill(*a, **k)

    async def press(self, *a, **k):
        return await (await self._f()).press(*a, **k)

    def __getattr__(self, n):
        return getattr(self._p, n)


class EmbedPage(Page):
    """Игра в рамке страницы-обёртки: состояние и элементы — из рамки, клики/касания — по странице со сдвигом рамки."""
    wrap_path = ""

    def __init__(self, ctx, pg, name, touch=False):
        super().__init__(ctx, pg, name, touch)
        self.top = pg
        self.pg = FramePg(pg)

    async def state(self):
        f = self.pg.frame()
        if f is None:
            return {}
        try:
            s = await asyncio.wait_for(f.evaluate("window.wnbState || ''"), 15)
        except asyncio.TimeoutError:
            raise
        except Exception:                                 # рамка перезагружается (обёртку обновили) — ещё нет
            return {}
        return json.loads(s) if s else {}

    async def frame_xy(self):
        return await self.top.evaluate("(()=>{const r=document.getElementById('wnb-frame').getBoundingClientRect();"
                                       "return [r.left, r.top, r.width, r.height, innerWidth, innerHeight]})()")

    async def at(self, x, y):
        fr = await self.frame_xy()
        px, py = await super().at(x, y)
        return fr[0] + px, fr[1] + py

    async def into_view(self, block="center"):
        await self.top.evaluate(f"document.getElementById('wnb-frame').scrollIntoView({{block: '{block}'}})")
        await self.top.wait_for_timeout(300)

    async def boot(self, query="", what="титул"):
        t0 = time.time()
        await self.top.goto(WRAP + self.wrap_path + "?test=1" + query)
        st = await self.wait(lambda s: s.get("screen") in ("title", "hub", "intro", "job"), what, 90)
        times = await self.pg.evaluate("JSON.stringify(window.wnbTimes || {})")
        return st, time.time() - t0, json.loads(times or "{}")


async def embed_page(b, name, path="", **kw):
    p = await new_page(b, name, hosts=(WRAP_NETLOC,), perm_origins=(WRAP[:-1],), cls=EmbedPage, **kw)
    p.wrap_path = path
    return p


async def frame_fit(p, what):
    """Игровая картинка 16:9 (в рамке) целиком в окне страницы и во всю высоту окна или рамки."""
    fr = await p.frame_xy()
    g, c, st = await game_rect(p)
    x, y, w, h = fr[0] + g[0], fr[1] + g[1], g[2], g[3]
    vw, vh = fr[4], fr[5]
    inside = x >= -1 and y >= -1 and x + w <= vw + 1 and y + h <= vh + 1
    return check(inside, f"{p.name}: {what}: картинка игры {x:.0f},{y:.0f} {w:.0f}×{h:.0f} в окне {vw}×{vh} "
                         f"(рамка {fr[0]:.0f},{fr[1]:.0f} {fr[2]:.0f}×{fr[3]:.0f})"), (x, y, w, h, vw, vh)


GP_JS = """(() => { let pol = null, feat = null, call = '';
  try { if (document.featurePolicy) { pol = document.featurePolicy.allowsFeature('gamepad');
        feat = document.featurePolicy.features().includes('gamepad'); } } catch (e) { pol = 'err ' + e.name; }
  try { const g = navigator.getGamepads ? navigator.getGamepads() : null; call = g === null ? 'нет getGamepads' : 'ok'; }
  catch (e) { call = e.name + ': ' + String(e.message).slice(0, 80); }
  return {policy: pol, known: feat, call: call}; })()"""


async def gamepad_probe(p, label):
    """Геймпад в рамке: разрешён ли (Permissions Policy «gamepad») и не бросает ли navigator.getGamepads()."""
    r = await p.pg.evaluate(GP_JS)
    info(f"{p.name}: геймпад в рамке ({label}): policy allowsFeature={r['policy']}, браузер знает «gamepad»={r['known']}, "
         f"getGamepads() → {r['call']}")
    metrics.setdefault("embed_gamepad", {})[label] = r
    return r


def py_share_link(picks, name, base):
    """Ссылка-задание, как её делает game.py (конструктор: _builder_assign → share_link(assign_params)) для тех же
    отметок и имени; base — адрес-основа (по умолчанию game.SHARE_BASE_URL). Возврат: (ссылка, SHARE_BASE_URL)."""
    import subprocess
    root = os.path.dirname(GODOT)
    code = ("import json, os, sys\n"
            "os.environ['SDL_VIDEODRIVER'] = 'dummy'; os.environ['SDL_AUDIODRIVER'] = 'dummy'\n"
            f"sys.path.insert(0, {root!r}); os.chdir({root!r})\n"
            "import pygame\npygame.init()\npygame.display.set_mode((1280, 720))\nimport game\n"
            "a = json.loads(sys.argv[1])\n"
            "x = game.assign_parse({'jobs': [k for k in a['p'] if not k.startswith('seat_')],"
            " 'seat': [k for k in a['p'] if k.startswith('seat_')], 'from': a['n']})\n"
            "base = a['b'] or game.SHARE_BASE_URL\n"
            "sys.stdout.buffer.write(json.dumps([game.share_link(game.assign_params(x), base=base),"
            " game.SHARE_BASE_URL]).encode('utf-8'))\n")
    env = dict(os.environ, PYTHONIOENCODING="utf-8", SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy",
               PYGAME_HIDE_SUPPORT_PROMPT="1")
    r = subprocess.run([sys.executable, "-c", code, json.dumps({"p": picks, "n": name, "b": base})],
                       capture_output=True, env=env, timeout=180)
    out = [ln for ln in r.stdout.decode("utf-8", "replace").splitlines() if ln.startswith('["')]
    if not out:
        info("game.py не выдала ссылку: " + r.stderr.decode("utf-8", "replace")[-400:])
    return json.loads(out[-1]) if out else ["", ""]


async def builder_link(p, picks, name):
    """Конструктор ссылки-задания в игре (Настройки → Игра → «Ссылка-задание»): отметки, имя, «Скопировать ссылку».
    Возврат: (ссылка из окна, что ушло в navigator.clipboard.writeText, состояние буфера страницы)."""
    await p.press("Gear", wait=600)
    await p.press("Tab_game", wait=400)
    await p.press("Share_build", wait=800)
    st = await p.wait(lambda s: s.get("share_dlg") == "builder", "конструктор ссылки", 10)
    for k in picks:
        await p.press("Pick_" + k, wait=250)
    await p.pg.fill("#wnb-field", name)
    await p.pg.wait_for_timeout(500)
    await p.press("Btn_make", wait=1200)
    st = await p.wait(lambda s: s.get("share_dlg") == "show" and s.get("share_text"), "окно со ссылкой", 10)
    clip = await p.pg.evaluate("[window.__clip || '', window.wnbClip ? wnbClip.state : '']")
    return st.get("share_text", ""), clip[0], clip[1]


async def close_dialogs(p):
    for _ in range(4):
        st = await p.state()
        if not st.get("share_dlg") and not st.get("settings"):
            return st
        await p.key("Escape", 400)
    return await p.state()


async def sc_embed(b):
    """Игра в рамке страницы WordPress (блок godot/web/wordpress_embed_godot.html и прежний wordpress_embed.html):
    загрузка, перенос прогресса pygame (wnb:*) и своё сохранение (wnb-godot:*) именно в рамке, перезагрузка обёртки,
    разделение хранилища, задание до итога, полный экран из обёртки и из игры, ссылка из конструктора = game.py,
    ссылки-задания и ?load= с обёртки, буфер обмена без clipboard-write, геймпад, счётчик, телефон (альбом 780×360 и
    книжная 360×780)."""
    if not os.path.exists(EMBED_NEW):
        check(False, f"embed: нет {EMBED_NEW}")
        return
    allow = embed_allow(EMBED_NEW)
    noclip = "; ".join(x.strip() for x in allow.split(";") if x.strip() and x.strip() != "clipboard-write")
    pages = {"/": embed_block(EMBED_NEW), "/old.html": embed_block(EMBED_OLD),
             "/noclip.html": embed_block(EMBED_NEW, allow=noclip)}
    srv = wrap_server(pages)
    info(f"embed: обёртка {WRAP} (блок {os.path.basename(EMBED_NEW)}: allow=\"{allow}\"), игра {GAME_PREFIX}")
    b2 = await partitioned_chromium(b) if CHROMIUM else (await partitioned_firefox(b) if BROWSER == "firefox" else None)
    # WNB_EMBED_PARTS=own,fsdeny — только эти части (имена — без «embed_»); по умолчанию все
    parts = [x for x in os.environ.get("WNB_EMBED_PARTS", "").split(",") if x]
    try:
        for name, fn in (("desktop", embed_desktop), ("fs169", embed_fs169), ("links", embed_links),
                         ("own", embed_own), ("fsdeny", embed_fsdeny), ("clip", lambda x: embed_clip(x, noclip)),
                         ("old", embed_old), ("phone", embed_phone)):
            if not parts or name in parts:
                await fn(b2 or b)
    finally:
        if b2:
            await b2.close()
        srv.shutdown()
        srv.server_close()


async def launch_firefox(bt, prefs):
    """Тестовый Firefox с пробой запуска. 05.12: headless Firefox Playwright иногда (холодный старт) поднимается
    «битым» на весь прогон — страницам не достаётся WebGL2 (игра: «Your browser is missing features… WebGL2»), а
    закрытие контекста падает с «_maybeDontRestoreTabs … this._windows[aWindow.__SSi] is undefined»; следующий запуск
    того же браузера — исправный (проба: пустая страница, getContext('webgl2'), закрыть контекст). Битый запуск
    закрывается и повторяется (до трёх раз, с сообщением в журнале — не молча); четвёртый отдаётся как есть — тогда
    сценарии упадут и покажут это."""
    for attempt in range(4):
        b = await bt.launch(firefox_user_prefs=prefs)
        if attempt == 3:
            return b
        why = ""
        try:
            ctx = await b.new_context(viewport={"width": 1280, "height": 720})
            pg = await ctx.new_page()
            await pg.goto("about:blank")
            if not await pg.evaluate("() => !!document.createElement('canvas').getContext('webgl2')"):
                why = "страницам не достался WebGL2"
            await ctx.close()
        except Exception as e:
            why = why or f"проба упала: {str(e)[:140]}"
        if not why:
            return b
        print(f"  ..   Firefox запустился неисправным ({why}) — закрываю и запускаю заново (попытка {attempt + 2} из 4)",
              flush=True)
        try:
            await b.close()
        except Exception:
            pass
        await asyncio.sleep(3)


async def partitioned_firefox(b):
    """Firefox, как у игроков: Total Cookie Protection (network.cookie.cookieBehavior = 5 — по умолчанию в Firefox)
    делит хранилище рамки по сайту верхнего уровня; профиль Playwright ставит другое значение."""
    b2 = await launch_firefox(b.browser_type, {"media.volume_scale": "0.0", "media.autoplay.default": 1,
                                               "network.cookie.cookieBehavior": 5})
    info("embed: Firefox с Total Cookie Protection (cookieBehavior 5, как у игроков)")
    return b2


async def partitioned_chromium(b):
    """Chromium, как у игроков: хранилище рамки другого сайта отделено (Storage Partitioning). Playwright выключает
    это в своём Chromium (--disable-features=…,ThirdPartyStoragePartitioning,… — список disabledFeatures в его
    chromiumSwitches) — запускаем второй браузер, убрав ровно этот аргумент и передав тот же список без этой строки.
    Не вышло — None (проверка идёт в обычном Chromium, хранилище рамки там общее)."""
    import playwright
    bundle = os.path.join(os.path.dirname(playwright.__file__), "driver", "package", "lib", "coreBundle.js")
    try:
        src = open(bundle, encoding="utf-8", errors="replace").read()
        i = src.index('"ThirdPartyStoragePartitioning"')
        feats = re.findall(r'"([A-Za-z0-9]+)"', src[src.rindex("[", 0, i):src.index("]", i)])
    except (OSError, ValueError):
        info("embed: список disabledFeatures Playwright не найден — хранилище рамки как в Playwright (общее)")
        return None
    arg = "--disable-features=" + ",".join(feats)
    keep = [f for f in feats if f != "ThirdPartyStoragePartitioning"]
    b2 = await b.browser_type.launch(args=GPU_ARGS + ["--disable-features=" + ",".join(keep)],
                                     ignore_default_args=["--autoplay-policy=no-user-gesture-required", arg])
    info("embed: Chromium с разделением хранилища рамки (как Chrome у игроков; Playwright его выключает)")
    return b2


EMBED_SAVE = {"done": ["caster"], "garage": [["caster", 2]], "exam_passed": False, "seat_done": [], "seat_quiz_ok": False,
              "tutorial_skipped": True, "ending_seen": False}


async def embed_desktop(b):
    p = await embed_page(b, "embed", w=1280, h=900, legacy={"save.json": EMBED_SAVE, "settings.json": LEGACY_SETTINGS})
    st, secs, _ = await p.boot()
    await p.into_view()
    check(st.get("screen") == "title", f"{p.name}: игра в рамке загрузилась до титула за {secs:.1f} с")
    attrs = await p.top.evaluate("(()=>{const f=document.getElementById('wnb-frame');return [f.getAttribute('allow'),"
                                 "f.hasAttribute('allowfullscreen'), f.src]})()")
    info(f"{p.name}: рамка allow=\"{attrs[0]}\", allowfullscreen={attrs[1]}, src={attrs[2]}")
    top_ok = await p.pg.evaluate("(() => { try { return window.top === window ? 'top' : 'frame:' + "
                                 "(document.referrer || '').slice(0, 40); } catch (e) { return 'frame'; } })()")
    check(str(top_ok).startswith("frame"), f"{p.name}: игра работает именно в рамке другого сайта ({top_ok})")
    check(st.get("migrated") is True and st.get("done") == ["caster"],
          f"{p.name}: в рамке прогресс pygame-версии (wnb:save.json) перенесён: migrated={st.get('migrated')}, "
          f"done={st.get('done')}")
    await counter_check(p, frame_prefix=GAME_PREFIX)
    c = await p.canvas()
    fr = await p.frame_xy()
    check(abs(c[2] - fr[2]) < 2 and abs(c[3] - fr[3]) < 2 and abs(fr[3] - fr[2] * 9 / 16) < 2,
          f"{p.name}: холст на всю рамку 16:9 ({c[2]:.0f}×{c[3]:.0f} в рамке {fr[2]:.0f}×{fr[3]:.0f})")
    await p.shot("1_title")
    await gamepad_probe(p, "новый блок")
    fs_en = await p.pg.evaluate("document.fullscreenEnabled === true || document.webkitFullscreenEnabled === true")
    check(fs_en, f"{p.name}: в рамке полный экран разрешён (allowfullscreen) — document.fullscreenEnabled={fs_en}")
    # задание до итога, сохранение — в рамке
    await to_hub(p)
    await p.press("Card_flat", wait=800)
    st = await play_job(p, "flat", "ride_martin")
    check("flat" in st.get("done", []), f"{p.name}: задание пройдено в рамке ({st.get('done')})")
    keys = await p.pg.evaluate("Object.keys(localStorage).filter(k => k.startsWith('wnb')).sort()")
    check("wnb-godot:save.json" in keys and "wnb:save.json" in keys,
          f"{p.name}: в хранилище рамки свои ключи wnb-godot:* и нетронутые wnb:* ({keys})")
    old = await p.pg.evaluate("localStorage.getItem('wnb:save.json')")
    check(bool(old) and json.loads(old) == EMBED_SAVE, f"{p.name}: сохранение pygame-версии в рамке не тронуто")
    await p.pg.wait_for_timeout(800)
    await p.top.reload()
    st = await p.wait(lambda s: s.get("screen") == "title", "титул после перезагрузки обёртки", 90)
    check(sorted(st.get("done", [])) == ["caster", "flat"] and st.get("migrated") is False,
          f"{p.name}: перезагрузка страницы-обёртки — прогресс из рамки на месте, без повторного переноса "
          f"({st.get('done')}, migrated={st.get('migrated')})")
    # разделение хранилища: тот же адрес игры напрямую (верхний уровень, та же вкладка браузера)
    q = await p.ctx.new_page()
    await q.goto(GAME_PREFIX + "build_info.json")
    direct = await q.evaluate("Object.keys(localStorage).filter(k => k.startsWith('wnb')).sort()")
    await q.close()
    part = "wnb-godot:save.json" not in direct
    metrics["embed_partition"] = part
    if BROWSER != "webkit":                           # Chrome и Firefox у игроков делят хранилище рамки по сайту
        check(part, f"{p.name}: {BROWSER} — хранилище рамки отделено от прямого адреса (как у игроков)")
    info(f"{p.name}: хранилище рамки {'ОТДЕЛЬНО' if part else 'ОБЩЕЕ'} от того же адреса, открытого напрямую "
         f"(напрямую видны ключи {direct}) — {BROWSER}")
    # полный экран: кнопка «Play fullscreen» обёртки (разворачивает #wnb-wrap) и из настроек игры (рамка)
    await p.into_view()
    btn = p.top.locator("button", has_text="Play fullscreen")
    await btn.click()
    await p.top.wait_for_timeout(1200)
    fe = await p.top.evaluate("(document.fullscreenElement || document.webkitFullscreenElement || {}).id || ''")
    if fe == "wnb-wrap":
        ok, _ = await frame_fit(p, "«Play fullscreen» обёртки")
        await p.shot("2_wrap_fullscreen")
        ex = await wrap_exit(p)
        check(ex["disp"] == "block" and ex["y"] + ex["h"] <= 40,
              f"{p.name}: кнопка обёртки «Exit fullscreen» сразу после входа видна у верхнего края ({ex})")
        st = await p.state()
        await p.press("Gear", wait=600)                    # игра принимает клики и в развёрнутой обёртке
        st = await p.wait(lambda s: s.get("settings"), "настройки в развёрнутой обёртке", 5)
        check(bool(st), f"{p.name}: в развёрнутой обёртке клик доходит до игры")
        await close_dialogs(p)
        await p.top.evaluate("(async () => { try { await (document.exitFullscreen || document.webkitExitFullscreen)"
                             ".call(document); } catch (e) {} })()")
        await p.top.wait_for_timeout(800)
    else:
        info(f"{p.name}: «Play fullscreen» обёртки без окна браузера не развернул ({fe or 'ничего'}) — {BROWSER}")
    await p.into_view()
    await p.press("Gear", wait=600)
    await p.press("Tab_graphics", wait=400)
    await p.press("Fullscreen", wait=1200)
    ffe = await p.pg.evaluate("!!(document.fullscreenElement || document.webkitFullscreenElement)")
    st = await p.state()
    info(f"{p.name}: полный экран из настроек игры в рамке: document.fullscreenElement рамки={ffe}, игра видит "
         f"{st.get('fullscreen')}")
    if CHROMIUM:
        check(ffe, f"{p.name}: кнопка полного экрана игры в рамке разворачивает рамку (allowfullscreen)")
    if ffe:
        await p.top.wait_for_timeout(800)
        await frame_fit(p, "полный экран из игры")
        await p.shot("3_game_fullscreen")
        await p.press("Fullscreen", wait=800)
    await close_dialogs(p)
    # ссылка из конструктора = game.py (для того же набора и той же основы ссылок)
    bi = await p.pg.evaluate(BUILD_INFO_JS) or {}
    base = bi.get("base_url", "")
    picks, name = ["flat", "caster", "seat_elf"], "Анна П."
    link, clip, cst = await builder_link(p, picks, name)
    want, main_base = py_share_link(picks, name, base)
    check(bool(link) and link == want, f"{p.name}: ссылка конструктора = game.py побуквенно: {link}"
                                        + ("" if link == want else f" ≠ {want}"))
    check(clip == link and cst in ("ok", "fallback"), f"{p.name}: ссылка ушла в буфер обмена из рамки "
                                                      f"(writeText: {'та же' if clip == link else repr(clip[:40])}, {cst})")
    is_main = base == main_base
    info(f"{p.name}: основа ссылок сборки {base} — {'ОСНОВНОЙ адрес (game.SHARE_BASE_URL)' if is_main else 'не основной'}")
    if os.environ.get("WNB_EXPECT_MAIN") == "1":
        check(is_main and link.startswith(main_base), f"{p.name}: сборка для основного сайта — ссылки ведут на {main_base}")
    await p.shot("4_builder_link")
    await close_dialogs(p)
    p.check_console()
    await p.ctx.close()


WRAP_EXIT_JS = """(() => { const x = document.getElementById('wnb-exit'), r = x.getBoundingClientRect();
  const fe = document.fullscreenElement || document.webkitFullscreenElement;
  return {disp: getComputedStyle(x).display, x: r.left, y: r.top, w: r.width, h: r.height, cls: x.className,
          fs: fe ? fe.id || fe.tagName : '', vw: innerWidth, vh: innerHeight}; })()"""
HIT_JS = """(pts) => pts.map(([x, y]) => { const e = document.elementFromPoint(x, y); return e ? e.id || e.tagName : ''; })"""


async def wrap_exit(p):
    """Кнопка «Exit fullscreen» блока: display, место, класс; что развёрнуто."""
    return await p.top.evaluate(WRAP_EXIT_JS)


async def embed_fs169(b):
    """Находка H1 (05.12): полный экран обёртки на экране 16:9 (1280×720 — рамка во весь экран). Кнопка выхода блока —
    у верхнего края по центру: 4 с после входа — целиком («✖ Exit fullscreen (Esc)», класс wnb-show), потом — только
    маленький крестик (владелец 05.12: «крестик, чтобы был просто наверху»; не выше 16 px — низ плиток инструментов,
    ◀ ▶ гаража и шапка игры свободны); указатель у верхней кромки (полоска #wnb-edge) или на крестике — снова
    целиком, ушёл — крестик; нажатие (и на крестик) выходит из полного экрана; сообщение exitfs из рамки — тоже.
    Блок должен пережить WordPress (05.12: он завернул рамку в <p> из-за <div> внутри обёртки и переписал «&&» в
    скрипте со знаками < >): внутри #wnb-wrap нет блочных тегов, в скриптах нет «<», «>» и переводов строк."""
    blk = open(EMBED_NEW, encoding="utf-8").read()
    wi = blk.find('<div id="wnb-wrap"')
    wrap_html = blk[wi + 5:blk.find("</div></div>", wi)]
    bad_tags = re.findall(r"<(div|p|ul|ol|h\d|table|section|form|br)\b", wrap_html)
    bad_js = [i for i, s in enumerate(re.findall(r"<script>(.*?)</script>", blk, re.S)) if "<" in s or ">" in s or "\n" in s]
    check(wi > 0 and not bad_tags and not bad_js,
          f"embed_fs169: блок переживёт WordPress — внутри #wnb-wrap нет блочных тегов ({bad_tags}), в скриптах нет "
          f"«<», «>» и переводов строк (скрипты с ними: {bad_js})")
    p = await embed_page(b, "embed_fs169", w=1280, h=720, legacy=SKIP_SEED)
    await p.boot()
    await p.into_view()
    await p.top.mouse.move(5, 5)
    await p.top.locator("button", has_text="Play fullscreen").click()
    await p.top.wait_for_timeout(700)
    ex = await wrap_exit(p)
    if ex["fs"] != "wnb-wrap":
        info(f"{p.name}: «Play fullscreen» обёртки без окна браузера не развернул ({ex['fs'] or 'ничего'}) — {BROWSER}; "
             f"проверка кнопки выхода 16:9 пропущена")
        await p.ctx.close()
        return
    fr = await p.frame_xy()
    vw, vh = fr[4], fr[5]                     # Firefox без окна разворачивает на свой «экран» 1366×768 — тоже 16:9
    k = vw / 1280
    check(abs(fr[0]) < 1 and abs(fr[1]) < 1 and abs(fr[2] - vw) < 1 and abs(fr[3] - vh) < 1 and abs(vh - vw * 9 / 16) < 2,
          f"{p.name}: рамка на весь экран 16:9 ({fr[0]:.0f},{fr[1]:.0f} {fr[2]:.0f}×{fr[3]:.0f}, окно {vw}×{vh})")
    cx = ex["x"] + ex["w"] / 2
    check(ex["disp"] == "block" and ex["cls"] == "wnb-show" and ex["w"] > 120 and ex["y"] >= 0
          and ex["y"] + ex["h"] <= 40 and abs(cx - vw / 2) < 3,
          f"{p.name}: сразу после входа кнопка выхода видна целиком, у верхнего края по центру "
          f"({ex['x']:.0f},{ex['y']:.0f} {ex['w']:.0f}×{ex['h']:.0f}, {ex['disp']}, «{ex['cls']}»)")
    await p.shot("1_enter")
    old = (ex["x"] + ex["w"] / 2, ex["y"] + ex["h"] / 2)
    await p.top.mouse.move(vw / 2, vh / 2)
    await p.top.wait_for_timeout(5000)
    ex = await wrap_exit(p)
    pts = [[x * k, y * k] for x, y in ((627, 700), (640, 690), (640, 24), (560, 10), (720, 10), (100, 10), (1200, 10))]
    hit = await p.top.evaluate(HIT_JS, pts)
    cx = ex["x"] + ex["w"] / 2
    check(ex["disp"] == "block" and ex["cls"] == "" and 0 < ex["w"] <= 60 and ex["y"] >= 0 and ex["y"] + ex["h"] <= 16
          and abs(cx - vw / 2) < 3,
          f"{p.name}: через 5 с от кнопки выхода остался маленький крестик у верхнего края по центру "
          f"({ex['x']:.0f},{ex['y']:.0f} {ex['w']:.0f}×{ex['h']:.0f}, {ex['disp']}, «{ex['cls']}»)")
    check(all(h == "wnb-frame" for h in hit),
          f"{p.name}: через 5 с мышь у рамки: низ плиток (627,700) (640,690), под крестиком (640,24), шапка на y=10 "
          f"(точки игры 1280×720, ×{k:.3f}) → "
          f"{dict(zip(map(tuple, pts), hit))}")
    await p.shot("2_after5s")
    await p.top.mouse.move(300 * k, 2)
    await p.top.wait_for_timeout(500)
    ex = await wrap_exit(p)
    edge = (await p.top.evaluate(HIT_JS, [[300 * k, 2]]))[0]
    check(ex["disp"] == "block" and ex["cls"] == "wnb-show" and ex["w"] > 120 and ex["y"] + ex["h"] <= 40
          and edge == "wnb-edge",
          f"{p.name}: указатель у верхней кромки (y=2) — кнопка снова целиком ({ex['w']:.0f}×{ex['h']:.0f}, "
          f"«{ex['cls']}», полоска: {edge})")
    await p.shot("3_edge")
    await p.top.mouse.move(vw / 2, vh / 2)
    await p.top.wait_for_timeout(400)
    ex1 = await wrap_exit(p)
    await p.top.wait_for_timeout(1100)
    ex2 = await wrap_exit(p)
    check(ex1["cls"] == "wnb-show" and ex2["cls"] == "" and ex2["disp"] == "block" and ex2["w"] <= 60,
          f"{p.name}: указатель ушёл — кнопка целиком ещё ≈0,8 с (через 0,4 с: «{ex1['cls']}»), через 1,5 с — снова "
          f"крестик («{ex2['cls']}», {ex2['w']:.0f}×{ex2['h']:.0f})")
    # указатель на крестик: раскрывается и держится; нажатие выходит из полного экрана
    await p.top.mouse.move(ex2["x"] + ex2["w"] / 2, ex2["y"] + ex2["h"] / 2)
    await p.top.wait_for_timeout(1200)
    held = await wrap_exit(p)
    await p.top.mouse.click(held["x"] + held["w"] / 2, held["y"] + held["h"] / 2)
    await p.top.wait_for_timeout(800)
    ex = await wrap_exit(p)
    check(held["cls"] == "wnb-show" and held["w"] > 120 and ex["fs"] == "",
          f"{p.name}: указатель на крестике — кнопка целиком («{held['cls']}», {held['w']:.0f} px) и держится; "
          f"нажатие выходит из полного экрана (развёрнуто: {ex['fs'] or 'ничего'})")
    if ex["fs"]:
        await p.top.evaluate("(async () => { try { await (document.exitFullscreen || document.webkitExitFullscreen)"
                             ".call(document); } catch (e) {} })()")
        await p.top.wait_for_timeout(800)
    ex = await wrap_exit(p)
    hit = await p.top.evaluate(HIT_JS, [[640, 2]])
    check(ex["disp"] == "none" and "wnb-edge" not in hit,
          f"{p.name}: вне полного экрана кнопки и полоски нет ({ex['disp']}, у верха рамки: {hit})")
    # сообщение exitfs из рамки (кнопка выхода самой игры) — выходит из полного экрана обёртки
    await p.into_view()
    await p.top.locator("button", has_text="Play fullscreen").click()
    await p.top.wait_for_timeout(800)
    fs1 = (await wrap_exit(p))["fs"]
    await p.pg.evaluate("window.parent.postMessage({wnb: 'exitfs'}, '*')")
    await p.top.wait_for_timeout(800)
    fs2 = (await wrap_exit(p))["fs"]
    check(fs1 == "wnb-wrap" and fs2 == "", f"{p.name}: сообщение exitfs из рамки выходит из полного экрана "
                                          f"({fs1 or 'ничего'} → {fs2 or 'ничего'})")
    # нажатие прямо по маленькому крестику (без наведения заранее — как касание на планшете) тоже выходит
    await p.top.mouse.move(vw / 2, vh / 2)
    await p.top.locator("button", has_text="Play fullscreen").click()
    await p.top.mouse.move(vw / 2, vh / 2)
    await p.top.wait_for_timeout(4800)
    ex = await wrap_exit(p)
    await p.top.mouse.click(ex["x"] + ex["w"] / 2, ex["y"] + ex["h"] / 2)
    await p.top.wait_for_timeout(800)
    fs3 = (await wrap_exit(p))["fs"]
    check(ex["fs"] == "wnb-wrap" and ex["cls"] == "" and fs3 == "",
          f"{p.name}: нажатие прямо по маленькому крестику («{ex['cls']}», {ex['w']:.0f}×{ex['h']:.0f}) выходит из "
          f"полного экрана ({ex['fs'] or 'ничего'} → {fs3 or 'ничего'})")
    p.check_console()
    await p.ctx.close()


async def embed_links(b):
    """Ссылка-задание и ?load= открыты на странице-обёртке: блок пробрасывает параметры в рамку, игра их видит."""
    p = await embed_page(b, "embed_links", w=1280, h=900, legacy=SKIP_SEED)
    st, _, _ = await p.boot("&jobs=flat,caster&from=" + urllib.parse.quote("Анна"))
    await p.into_view()
    src = await p.top.evaluate("document.getElementById('wnb-frame').src")
    st = await p.wait(lambda s: s.get("assign"), "задание из ссылки обёртки", 15)
    check(bool(st.get("assign")) and "jobs=flat" in src,
          f"{p.name}: ?jobs=flat,caster&from=… страницы-обёртки дошли до игры (рамка {src[len(GAME_PREFIX):][:70]}, "
          f"задание {st.get('assign')})")
    await p.press("Start", wait=1200)
    st = await p.wait(lambda s: s.get("screen") == "hub", "мастерская задания", 10)
    names = [x[0] for x in st.get("buttons", [])]
    check("Card_flat" in names and "Card_caster" in names and "Card_brake" not in names,
          f"{p.name}: в мастерской только назначенные (flat, caster)")
    await p.press("ExitAssign", wait=800)
    await p.press("Gear", wait=600)
    await p.press("Tab_game", wait=400)
    await p.press("Share_code", wait=1000)
    st = await p.wait(lambda s: s.get("share_dlg") == "show" and s.get("share_text"), "окно кода", 10)
    code = st.get("share_text", "")
    check(code.startswith("P."), f"{p.name}: код прогресса в рамке ({code[:20]}…)")
    p.check_console()
    await p.ctx.close()
    if not code.startswith("P."):
        return
    q = await embed_page(b, "embed_load", w=1280, h=900)
    st, _, _ = await q.boot("&load=" + urllib.parse.quote(code))
    await q.into_view()
    st = await q.wait(lambda s: s.get("share_dlg") == "confirm", "вопрос о прогрессе из ссылки обёртки", 15)
    check(st.get("share_dlg") == "confirm", f"{q.name}: ?load= страницы-обёртки — вопрос «загрузить прогресс?»")
    await title_ready(q)                                # до кнопок титула щелчки до игры не доходят
    await q.pg.wait_for_timeout(800)
    await q.shot("1_load_confirm")
    await q.press("Btn_no", wait=800)
    seen = await q.pg.evaluate("localStorage.getItem('wnb:load_seen')")
    check(bool(seen) and code.endswith(seen), f"{q.name}: ответ запомнен в хранилище рамки (wnb:load_seen)")
    await q.top.reload()
    st = await q.wait(lambda s: s.get("screen") == "title", "титул после перезагрузки", 90)
    await q.pg.wait_for_timeout(1500)
    st = await q.state()
    check(st.get("share_dlg") == "", f"{q.name}: после перезагрузки тот же ?load= больше не спрашивает (wnb:load_seen в рамке)")
    q.check_console()
    await q.ctx.close()


OWN_JS = """(() => ({own: Array.from(document.querySelectorAll('a.wnb-own')).map(a => a.href),
  classic: Array.from(document.querySelectorAll('a')).filter(a => a.href.indexOf('/classic/') !== -1).map(a => a.href),
  frame: document.getElementById('wnb-frame').src}))()"""


def _qs(u):
    return urllib.parse.parse_qs(urllib.parse.urlsplit(u).query)


async def embed_own(b):
    """Внешняя проверка 06.12, C4: ссылки «open the game on its own page» и «its own page» (FAQ) под игрой получают те
    же параметры страницы, что и рамка (load, jobs, seat, from, title) — ученик со ссылкой-заданием попадает в задание,
    а не в обычную игру. Постоянный адрес в разметке — запасной (скрипт не сработал); без параметров ссылки как есть;
    ссылки на classic/ не меняются. По ссылкам не переходим — они ведут на настоящий сайт."""
    blk = open(EMBED_NEW, encoding="utf-8").read()
    links = re.findall(r'<a\b[^>]*class="wnb-own"[^>]*>', blk)
    hrefs = [re.search(r'href="([^"]*)"', a).group(1) for a in links]
    m = re.search(r'<iframe id="wnb-frame"[^>]*?\ssrc="([^"]*)"', blk)
    row = re.search(r'<div style="display:flex[^>]*>(.*?)</div>', blk, re.S)
    row_bad = re.findall(r"<(div|p|ul|ol|h\d|table|section|form|br)\b", row.group(1)) if row else ["нет ряда кнопок"]
    check(len(links) == 3 and m and all(h == m.group(1) for h in hrefs) and not row_bad,
          f"embed_own: в блоке три ссылки class=\"wnb-own\" (под игрой, FAQ, подсказка полного экрана) с постоянным "
          f"адресом игры {hrefs}; в ряду кнопок только строчные элементы ({row_bad})")
    p = await embed_page(b, "embed_own", w=1280, h=900, legacy=SKIP_SEED)
    q = ("&jobs=flat,caster&seat=seat_elf&from=" + urllib.parse.quote("Анна П.") + "&title=" + urllib.parse.quote("Week 1"))
    for query, what in ((q, "задание"), ("&load=P.TEST123", "?load=")):
        await p.top.goto(WRAP + "?test=1" + query)
        r = await p.top.evaluate(OWN_JS)
        fq = _qs(r["frame"])
        ok = len(r["own"]) == 3 and all(_qs(h) == fq and h.split("?")[0] == GAME_MAIN for h in r["own"])
        check(ok and fq.get("jobs" if what == "задание" else "load") and not any("?" in h for h in r["classic"]),
              f"{p.name}: {what} — ссылки «its own page» с теми же параметрами, что рамка ({r['frame'][len(GAME_PREFIX):]}): "
              f"{[h[len(GAME_MAIN):] for h in r['own']]}; classic без параметров {r['classic']}")
    await p.top.goto(WRAP)
    r = await p.top.evaluate(OWN_JS)
    check(r["own"] == [GAME_MAIN] * 3, f"{p.name}: без параметров страницы ссылки — постоянный адрес {r['own']}")
    # три перехода подряд, игру в рамке не ждём (проверяются только ссылки): уход со страницы посреди загрузки движка
    # Firefox показывает как «pageerror: Error in input stream» (отказ потока загрузчика Godot, см. sc_store 30.11) —
    # к ссылкам не относится
    p.errors = [e for e in p.errors if "Error in input stream" not in e]
    p.check_console()
    await p.ctx.close()


GAME_MAIN = "https://fordragon88.github.io/wheels-and-bones-web/"
# Браузер отказал в полном экране (метод есть, Promise отклонён) — только у страницы-обёртки, не в рамке игры
DENYFS_JS = """if (window.top === window) for (const k of ['requestFullscreen', 'webkitRequestFullscreen'])
  if (Element.prototype[k]) Element.prototype[k] = function () {
    return Promise.reject(new TypeError('Permissions check failed')); };"""
FSMSG_JS = """(() => { const m = document.getElementById('wnb-fs-msg'), a = document.getElementById('wnb-fs-own'),
  b = Array.from(document.querySelectorAll('button')).find(x => x.textContent.indexOf('Play fullscreen') !== -1);
  if (!m || !a) return {disp: 'нет подсказки в блоке', text: '', href: '', role: '', x: 0, y: 0, w: 0, h: 0, bx: 0, by: 0,
    vw: innerWidth, frame: '', fs: ''};
  const r = m.getBoundingClientRect(), br = b.getBoundingClientRect();
  return {disp: getComputedStyle(m).display, text: m.textContent, href: a.href, role: m.getAttribute('role'),
          x: r.left, y: r.top, w: r.width, h: r.height, bx: br.right, by: br.bottom, vw: innerWidth,
          frame: document.getElementById('wnb-frame').src,
          fs: (document.fullscreenElement || document.webkitFullscreenElement || {}).id || ''}; })()"""


async def embed_fsdeny(b):
    """Внешняя проверка 06.12, C5: браузер отказал в полном экране (requestFullscreen есть, Promise отклонён) — раньше
    «Play fullscreen» молча ничего не делал. Теперь под кнопкой подсказка со ссылкой открыть игру на отдельной странице
    (адрес рамки с её параметрами); всплывающих окон нет (window.open из отказа заблокировали бы)."""
    p = await embed_page(b, "embed_fsdeny", w=1280, h=900, legacy=SKIP_SEED)
    await p.ctx.add_init_script(DENYFS_JS)
    await p.top.goto(WRAP + "?test=1&jobs=flat&from=" + urllib.parse.quote("Teacher"))
    r0 = await p.top.evaluate(FSMSG_JS)
    n0 = len(p.ctx.pages)
    await p.top.locator("button", has_text="Play fullscreen").click()
    await p.top.wait_for_timeout(1000)
    r = await p.top.evaluate(FSMSG_JS)
    check(r0["disp"] == "none" and r["disp"] == "block" and r["h"] > 0 and r["w"] > 0 and r["y"] >= r0["by"] - 1
          and r["x"] + r["w"] <= r["vw"] and r["href"] == r["frame"] and "jobs=flat" in r["href"] and r["fs"] == ""
          and len(p.ctx.pages) == n0 and r["role"] == "status",
          f"{p.name}: отказ полного экрана — под кнопкой подсказка «{r['text']}» ({r['disp']}, {r['x']:.0f},{r['y']:.0f} "
          f"{r['w']:.0f}×{r['h']:.0f}; до нажатия {r0['disp']}), ссылка = адрес рамки с параметрами "
          f"({r['href'][len(GAME_PREFIX):]}), новых окон {len(p.ctx.pages) - n0}, развёрнуто «{r['fs']}»")
    await p.shot("1_fs_denied")
    p.check_console()
    await p.ctx.close()


async def embed_clip(b, allow):
    """Блок без allow="clipboard-write": что видит игрок, нажав «Скопировать код»."""
    p = await embed_page(b, "embed_noclip", "noclip.html", w=1280, h=900, legacy=SKIP_SEED)
    p.allow += ["Setting OS clipboard is only possible",            # Godot пишет в консоль отказ браузера — ожидаемо
                "The Clipboard API has been blocked because of a permissions policy"]
    await p.boot()
    await p.into_view()
    await to_hub(p)
    await p.press("Gear", wait=600)
    await p.press("Tab_game", wait=400)
    await p.press("Share_code", wait=1500)
    st = await p.wait(lambda s: s.get("share_dlg") == "show" and s.get("share_text"), "окно кода", 10)
    await p.pg.wait_for_timeout(1200)
    st = await p.state()
    r = await p.pg.evaluate("""(() => { const f = document.getElementById('wnb-field');
        return {clip: window.wnbClip ? wnbClip.state : '', err: window.wnbClip ? wnbClip.err : '', raw: window.__clipErr || null,
                field: f ? [getComputedStyle(f).display, f.readOnly, f.value, document.activeElement === f,
                            f.selectionStart, f.selectionEnd] : null}; })()""")
    code = st.get("share_text", "")
    info(f"{p.name}: allow=\"{allow}\": writeText → {r['raw'] or 'принят'}; страница: {r['clip']} {r['err']}; "
         f"окно ok={st.get('share_ok')}")
    metrics["embed_noclip"] = r["clip"]
    await p.shot("1_copy_without_clipboard_write")
    if r["clip"] == "fail":
        f = r["field"] or [None] * 6
        check(st.get("share_ok") is False and f[0] == "block" and f[1] is True and f[2] == code,
              f"{p.name}: буфер недоступен — окно «не удалось», код в поле страницы только для чтения "
              f"(видно={f[0]}, только чтение={f[1]}, тот же код={f[2] == code}, выделен={f[4] == 0 and f[5] == len(code)})")
        await p.key("Escape", 600)
        gone = await p.pg.evaluate("(()=>{const f=document.getElementById('wnb-field');return f?getComputedStyle(f).display:'none'})()")
        check(gone == "none", f"{p.name}: окно закрыто — поле с кодом убрано ({gone})")
    else:
        check(r["clip"] in ("ok", "fallback") and st.get("share_ok") is True,
              f"{p.name}: без clipboard-write браузер всё равно скопировал ({r['clip']}) — окно «Скопировано ✔»")
        if CHROMIUM and r["clip"] == "fallback":           # что реально в буфере (читает страница-обёртка — ей можно)
            got = await p.top.evaluate("navigator.clipboard.readText().catch(e => 'ERR ' + e)")
            check(got == code, f"{p.name}: запасной путь (execCommand copy) положил код в буфер: {got[:30]}…")
    p.check_console()
    await p.ctx.close()


async def embed_old(b):
    """Прежний блок wordpress_embed.html (если владелец ещё не перевставил новый): игра грузится, перенос, геймпад."""
    p = await embed_page(b, "embed_old", "old.html", w=1280, h=900,
                         legacy={"save.json": EMBED_SAVE})
    st, _, _ = await p.boot()
    await p.into_view()
    check(st.get("screen") == "title" and st.get("migrated") is True,
          f"{p.name}: в прежнем блоке Godot-сборка грузится, прогресс pygame перенесён ({st.get('screen')}, "
          f"migrated={st.get('migrated')})")
    await gamepad_probe(p, "прежний блок")
    await to_hub(p)
    await p.shot("1_hub")
    p.check_console()
    await p.ctx.close()


async def embed_phone(b):
    """Телефон: альбом 780×360 и книжная 360×780 (dpr 3, касания) — страница WordPress с рамкой 16:9 по ширине."""
    # альбом: рамка по ширине страницы (780 − поля) выше экрана; первое касание — полный экран рамки
    p = await embed_page(b, "embed_phone", touch=True, mobile=True, w=780, h=360, dpr=3, legacy=SKIP_SEED)
    if not CHROMIUM:
        await orient(p, 780, 360, True)
    st, _, _ = await p.boot()
    await p.top.evaluate("window.scrollTo(0, 0)")
    await p.top.wait_for_timeout(500)
    await p.shot("1_landscape_page_top")
    await p.into_view("start")
    await p.top.wait_for_timeout(1200)
    fr = await p.frame_xy()
    seen = max(0.0, min(fr[1] + fr[3], fr[5]) - max(fr[1], 0)) / max(1, fr[3])
    info(f"{p.name}: рамка {fr[2]:.0f}×{fr[3]:.0f} при окне {fr[4]}×{fr[5]} — на экране {seen:.0%} рамки по высоте "
         f"до полного экрана")
    st = await p.state()
    r = await rot_state(p)
    check(st.get("touch") is True and st.get("phone") is True and not r["shown"],
          f"{p.name}: в рамке — режим касаний и телефона, заслонки нет (альбом) (touch={st.get('touch')}, "
          f"phone={st.get('phone')})")
    full = await p.pg.evaluate("""(()=>{const b=document.getElementById('wnb-full');if(!b)return null;
        const r=b.getBoundingClientRect();return [getComputedStyle(b).display, r.left, r.top, r.width, r.height, innerWidth, innerHeight]})()""")
    if full:
        check(full[0] != "none" and full[1] >= 0 and full[2] >= 0 and full[2] + full[4] <= full[6],
              f"{p.name}: кнопка ⛶ рамки видна и внутри рамки ({full})")
    await p.shot("2_landscape_frame")
    await p.press("Start", None, 1500)                     # первое касание: полный экран рамки + «начать»
    ffe = await p.pg.evaluate("!!(document.fullscreenElement || document.webkitFullscreenElement)")
    info(f"{p.name}: после первого касания рамка в полном экране: {ffe}")
    if CHROMIUM:
        check(ffe, f"{p.name}: первое касание на телефоне разворачивает рамку на весь экран (allowfullscreen)")
    st = await p.wait(lambda s: s.get("screen") == "hub", "касание «начать» в рамке → мастерская", 10)
    check(bool(st), f"{p.name}: касание в рамке на телефоне доходит до игры")
    await p.top.wait_for_timeout(1500)
    if ffe:
        await frame_fit(p, "телефон, полный экран рамки")
    await p.shot("3_landscape_after_tap")
    p.check_console()
    await p.ctx.close()
    # книжная: рамка 16:9 по ширине телефона (≈ 360×200) сама «альбомная» — заслонки в ней нет, игра идёт крошечной;
    # первое касание разворачивает рамку на весь (книжный) экран — тогда заслонка «поверни телефон», игра на паузе;
    # повернули — игра на весь экран
    q = await embed_page(b, "embed_portrait", touch=True, mobile=True, w=360, h=780, dpr=3, legacy=SKIP_SEED)
    await orient(q, 360, 780, False)
    st, _, _ = await q.boot()
    await q.into_view()
    await q.top.wait_for_timeout(1500)
    r = await rot_state(q)
    fr = await q.frame_xy()
    st = await q.state()
    info(f"{q.name}: книжная: рамка {fr[2]:.0f}×{fr[3]:.0f} в окне {fr[4]}×{fr[5]}; заслонка в рамке={r['shown']}, "
         f"игра на паузе={st.get('paused')}, телефонный режим={st.get('phone')}")
    check(not r["shown"] and st.get("paused") is False and st.get("screen") == "title",
          f"{q.name}: книжная — рамка 16:9 узкая, заслонки в ней нет, титул виден целиком (уменьшенным)")
    await frame_fit(q, "книжная, игра в рамке до касания")
    await q.shot("1_portrait_small_frame")
    await q.tap_xy(640, 120)                             # касание по пустому месту титула: полный экран рамки
    await q.top.wait_for_timeout(1500)
    ffe = await q.pg.evaluate("!!(document.fullscreenElement || document.webkitFullscreenElement)")
    r = await rot_state(q)
    st = await q.state()
    info(f"{q.name}: касание — рамка в полном экране: {ffe}; заслонка «{r['text']}» показана={r['shown']}")
    if CHROMIUM:
        check(ffe and r["shown"] and st.get("covered") is True and st.get("paused") is True,
              f"{q.name}: первое касание — рамка на весь книжный экран, заслонка «поверни телефон», игра на паузе")
    if r["shown"]:
        box = await q.pg.evaluate("""(()=>{const o=document.getElementById('wnb-rotate'),m=o.querySelector('.m'),
            a=m.getBoundingClientRect();return [innerWidth, innerHeight, a.top, a.bottom, a.left, a.right]})()""")
        check(box[2] >= 0 and box[3] <= box[1] and box[4] >= 0 and box[5] <= box[0],
              f"{q.name}: текст заслонки целиком на экране ({box})")
    await q.shot("2_portrait_fullscreen_cover")
    await orient(q, 780, 360, True)                      # (orient выходит из полного экрана — окно иначе не поменять)
    st = await q.wait(lambda s: s.get("covered") is False, "поворот — заслонки нет", 10)
    check(bool(st), f"{q.name}: телефон повернули — заслонки нет, игра идёт")
    # на настоящем телефоне поворот полный экран не снимает; здесь orient его снял (иначе окно не поменять) — рамка
    # снова на странице, игра в ней принимает касания
    await q.into_view()
    await q.shot("3_portrait_rotated")
    st = await q.state()
    if st.get("screen") == "title":                       # касание по титулу уже могло начать игру
        await q.press("Start", None, 1200)
        st = await q.wait(lambda s: s.get("screen") == "hub", "касание «начать» после поворота", 10)
    else:
        await q.press("Card_flat", None, 1200)
        st = await q.wait(lambda s: s.get("screen") == "job", "касание карточки после поворота", 10)
    check(bool(st), f"{q.name}: после поворота касание доходит до игры ({st.get('screen')})")
    c = await q.canvas()
    fr = await q.frame_xy()
    check(abs(c[2] - fr[2]) < 2 and abs(c[3] - fr[3]) < 2,
          f"{q.name}: рамка выше экрана ({fr[2]:.0f}×{fr[3]:.0f} при окне {fr[4]}×{fr[5]}) — холст на всю рамку "
          f"({c[2]:.0f}×{c[3]:.0f}), не обрезан по экрану")
    q.check_console()
    await q.ctx.close()


async def sc_poster(b):
    """Постер заставки по дате (23.12): 15–26 декабря — рождественский, 27 декабря – 10 января — новогодний, в остальные
    дни обычный; ?poster= сильнее даты. Движок и пакет не качаем — смотрим только страницу. Границы дней — по часам
    игрока: первый день с 00:01, последний до 23:59."""
    xm, ny, plain = "splash_xmas.jpg", "splash_newyear.jpg", "splash.jpg"
    days = [((2026, 12, 14, 23, 59), "", plain), ((2026, 12, 15, 0, 1), "", xm), ((2026, 12, 25, 12, 0), "", xm),
            ((2026, 12, 26, 23, 59), "", xm), ((2026, 12, 27, 0, 1), "", ny), ((2026, 12, 31, 23, 59), "", ny),
            ((2027, 1, 1, 0, 1), "", ny), ((2027, 1, 10, 23, 59), "", ny), ((2027, 1, 11, 0, 1), "", plain),
            ((2027, 7, 1, 12, 0), "", plain), ((2027, 7, 1, 12, 0), "&poster=xmas", xm),
            ((2027, 7, 1, 12, 0), "&poster=newyear", ny), ((2026, 12, 25, 12, 0), "&poster=0", plain)]
    for i, (d, q, want) in enumerate(days):
        asked = []

        async def hook(r, path):
            fn = path.rsplit("/", 1)[-1]
            if fn.startswith("splash"):
                asked.append(fn)
            if path.endswith((".wasm", ".pck")):
                await r.abort()
                return True
            return False
        phone = i in (3, 5)                               # два снимка — как на телефоне боком
        p = await new_page(b, f"poster_{i}", hook=hook, **(dict(w=844, h=390, touch=True, mobile=True) if phone else {}))
        await p.ctx.add_init_script("(() => { const D0 = Date, T = new D0(%d, %d, %d, %d, %d).getTime() - D0.now();"
                                    "window.Date = class extends D0 { constructor(...a) { if (a.length) super(...a);"
                                    " else super(D0.now() + T); } static now() { return D0.now() + T; } }; })();"
                                    % (d[0], d[1] - 1, d[2], d[3], d[4]))
        await p.pg.goto(URL + "?test=1" + q, wait_until="domcontentloaded")
        got = await p.pg.evaluate("""(async () => { const l = document.getElementById('wnb-load');
            const u = /url\\("([^"]+)"\\)/.exec(getComputedStyle(l).backgroundImage)[1];
            const m = new Image(); m.src = u; try { await m.decode(); } catch (e) {}
            return { file: u.split('/').pop(), w: m.naturalWidth, h: m.naturalHeight }; })()""")
        when = "%02d.%02d %02d:%02d" % (d[2], d[1], d[3], d[4])
        check(got["file"] == want and (got["w"], got["h"]) == (1280, 720) and set(asked) == {want},
              f"poster: {when}{' ' + q[1:] if q else ''} — {want}, другие картинки не качаются ({got}, {sorted(set(asked))})")
        if i in (2, 3, 5, 6, 9):
            await p.shot(want[:-4])
        await p.ctx.close()


SCENARIOS = {"boot": sc_boot, "poster": sc_poster, "play": sc_play, "links": sc_links, "migrate": sc_migrate, "net404": sc_net404,
             "guild": sc_guild, "phone": sc_phone, "stale": sc_stale, "a11y": sc_a11y, "fps": sc_fpshud, "plates": sc_plates, "feedback": sc_feedback, "perf": sc_perf,
             "prof": sc_prof, "screens": sc_screens, "tabs": sc_tabs, "store": sc_store, "loader": sc_loader,
             "netfail": sc_netfail, "fsexit": sc_fsexit, "res": sc_resparam, "zoom": sc_zoom, "assign": sc_assign,
             "pad": sc_pad, "bg": sc_bg, "music": sc_music, "phonetext": sc_phonetext, "phonebig": sc_phonebig, "toolbig": sc_toolbig, "toolpc": sc_toolpc, "toast": sc_toast, "stepnote": sc_stepnote, "jobhead": sc_jobhead, "headmsg": sc_headmsg, "barty": sc_barty, "fixshots": sc_fixshots, "sfxout": sc_sfxout, "diag": sc_diag, "envphone": sc_envphone, "muteicon": sc_muteicon, "volslide": sc_volslide, "seatrough": sc_seatrough,
             "embed": sc_embed, "counter": sc_counter, "nostore": sc_nostore, "nostore2": sc_nostore2, "sendresult": sc_sendresult, "gllost": sc_gllost, "restore": sc_restore,
             "codekeys": sc_codekeys}
TIMEOUT ={"screens": 5400, "phonetext": 7200, "embed": 1800,            # все экраны × 4 прохода — долго
           # a11y — 7 загрузок игры подряд (calm, kb_order, 4 × calm_*, перезагрузка): под нагрузкой (Firefox, 29.11)
           # не уложились в 600 с (TimeoutError на calm_unset); проверки те же, ждём дольше
           "a11y": 1200,
           "bg": 2 * float(os.environ.get("WNB_BG_SECS", "70")) + 480}   # два раза «в фоне» + задание


async def main(only):
    os.makedirs(SHOTS, exist_ok=True)
    open(os.path.join(SHOTS, ".gdignore"), "w").close()     # снимки внутри проекта — редактору не импортировать
    for f in os.listdir(SHOTS):
        if f != ".gdignore" and os.path.isfile(os.path.join(SHOTS, f)) and (not only or any(f.startswith(n) for n in only)):
            os.remove(os.path.join(SHOTS, f))
    async with async_playwright() as pw:
        # Playwright сам добавляет --autoplay-policy=no-user-gesture-required — убираем (страницу он всё равно помечает
        # «нажатой», так что запрет автозапуска звука в этой проверке не виден)
        if BROWSER == "firefox":                           # звук — в ноль настройкой профиля (+ MUTE_JS в странице)
            b = await launch_firefox(pw.firefox, {"media.volume_scale": "0.0", "media.autoplay.default": 1})
        elif BROWSER == "webkit":
            b = await pw.webkit.launch()
        else:
            b = await pw.chromium.launch(args=GPU_ARGS, ignore_default_args=["--autoplay-policy=no-user-gesture-required"])
        print(f"Браузер: {BROWSER} {b.version}", flush=True)
        try:
            for name, fn in SCENARIOS.items():
                if only and name not in only:
                    continue
                print(f"— {name}", flush=True)
                try:
                    await asyncio.wait_for(fn(b), TIMEOUT.get(name, 600))
                except Exception as e:
                    check(False, f"{name}: {e!r}"[:400])
        finally:
            await b.close()


if __name__ == "__main__":
    only = []
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1].split(",")
    if "--no-build" not in sys.argv and "WNB_URL" not in os.environ:
        build_web.build()
    srv = None
    if "WNB_URL" not in os.environ:
        srv, _ = build_web.make_server(build_web.OUT, PORT)
    # Сторож звука (godot/tools/audio_guard.ps1): глушит в Windows звуковые сессии тестовых браузеров Playwright.
    # 30.11: тестовый WebKit играл музыку игры в наушники владельца — глушение внутри страницы (MUTE_JS) обходится.
    import subprocess
    guard = None
    if sys.platform == "win32" and os.environ.get("WNB_NO_AUDIO_GUARD") != "1":
        try:
            guard = subprocess.Popen(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                                      os.path.join(os.path.dirname(os.path.abspath(__file__)), "audio_guard.ps1"),
                                      "-Seconds", "0"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                                     encoding="utf-8", errors="replace")
            time.sleep(1.5)                                   # сторож успевает собрать типы до запуска браузера
        except Exception as e:
            print(f"сторож звука не запустился: {e!r}", flush=True)
    try:
        asyncio.run(main(only))
    finally:
        if guard:
            guard.terminate()
            try:
                heard = [ln.strip() for ln in (guard.communicate(timeout=10)[0] or "").splitlines() if "MUTED" in ln]
            except Exception:
                heard = []
            print(f"Сторож звука: заглушено сессий тестовых браузеров в системе — {len(heard)}" +
                  ("" if not heard else " (" + "; ".join(heard)[:300] + ")"), flush=True)
        if srv:
            srv.shutdown()
            srv.server_close()
    if metrics.get("perf"):
        print("\nЗамер (Chromium без окна, видеокарта; замедление процессора через CDP), кадры/с (худший кадр, мс):")
        print("  режим                 титул,с  титул  мастерская  диагноз  крутим      ремонт      проезд"
              "     поворот,с  декод мс")
        for r in metrics["perf"]:
            print(f"  {r['label']:<20} {r['t_title']:>7.1f}  {r['title']:>5.0f}  {r['hub']:>10.0f}  {r['job']:>7.0f}  "
                  f"{r['drag']:>4.0f} ({r['w_drag']:>3.0f})  {r['repair']:>4.0f} ({r['w_repair']:>3.0f})  "
                  f"{r['ride']:>4.0f} ({r['w_ride']:>3.0f})  {r['t_tt']:>9.1f}  {r['dec']}")
    if metrics.get("screens"):
        sc = metrics["screens"]
        cols = [m for m in ("x1", "x6", "phone") if m in sc]
        print("\nЭкраны (Chromium, видеокарта, CDP-замедление), кадры/с (худший кадр, мс):")
        print("  экран                " + "".join(f"{c:>14}" for c in cols))
        for k in [k for k, *_ in SCREENS if any(k in sc[c] for c in cols)]:
            print(f"  {k:<21}" + "".join(f"{sc[c][k][0]:>8.0f} ({sc[c][k][1]:>3.0f})" if k in sc[c] else f"{'—':>14}"
                                         for c in cols))
    tail = f" ({BROWSER}; пропущено: {', '.join(skipped)})" if skipped else f" ({BROWSER})"
    print(f"\nWEB SMOKE: {len(notes)} ok, {len(fails)} FAIL{tail}. Скриншоты: {os.path.relpath(SHOTS, os.path.dirname(GODOT))}/ — открой и посмотри.")
    for f in fails:
        print("  ", f)
    sys.exit(1 if fails else 0)
