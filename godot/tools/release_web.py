# -*- coding: utf-8 -*-
"""Замена основного сайта Godot-версией — и откат. Сама замена — одна команда владельца.

  python godot/tools/release_web.py stage      — собрать Godot для основного сайта и разложить дерево сайта в
                                                 godot/build/site_main/ (ничего не выкладывает); godot/content
                                                 старее assets/, game.py — отказ (сначала sync_content.py)
  python godot/tools/release_web.py check      — поднять site_main локально (127.0.0.1:8066) и проверить: Godot
                                                 web_smoke (boot, play, links, migrate, phone, embed) по корню,
                                                 pygame art_tests/web_smoke.py --no-build по classic/, файлы для
                                                 старой страницы из кеша
  python godot/tools/release_web.py rehearse   — то же дерево (ссылки — на адрес репетиции) в ТЕСТОВЫЙ репозиторий,
                                                 подпапка rehearsal/: commit, push, ждать Pages, живые проверки
  python godot/tools/release_web.py deploy --dry-run         — что изменится на основном сайте (файлы, размер)
  python godot/tools/release_web.py deploy --owner-approved  — ВЫКЛАДКА на основной сайт (только по команде владельца)
  python godot/tools/release_web.py rollback --dry-run        — к какому коммиту сайта вернёмся (без сети и без
                                                                записи в .git; --fetch — сначала git fetch)
  python godot/tools/release_web.py rollback --owner-approved — ОТКАТ основного сайта к состоянию до выпуска

Дерево сайта (site_main):
  /            — Godot-сборка (index.html, wnb-engine-*, wnb-*.pck, frames/, music/, splash.jpg, build_info.json):
                 рамка страницы WordPress с прежним адресом сразу показывает Godot;
  /classic/    — нынешняя pygame-сборка из web_deploy (index.html, apk, tar.gz, anim/, turntable/, favicon, splash):
                 запасная ссылка и откат; пути в ней относительные (fopen("wheels_and_bones.apk?v=…"), anim/…,
                 turntable/… — от адреса страницы), работает из подпапки как есть;
  переходные файлы pygame в корне (wheels_and_bones.apk, .tar.gz, anim/, turntable/) — для тех, у кого открыта
                 или закеширована прежняя index.html (GitHub Pages: кеш страниц 10 мин; открытая вкладка качает
                 anim/ и turntable/ по ходу игры): без них такая страница падала бы на 404. Git хранит одинаковые
                 файлы один раз, так что копия в classic/ и в корне репозиторий не раздувает; --no-legacy — без них
                 (следующий выпуск, когда переходный срок пройдёт);
  README.md, .nojekyll, test/ — как в web_deploy (test/ — старый pygame-тест, не трогаем).
Сохранения: pygame пишет localStorage «wnb:*», Godot — «wnb-godot:*» и один раз переносит «wnb:*» (тот же источник
fordragon88.github.io; в рамке WordPress — то же разделённое хранилище, что было у pygame в этой рамке).

Основной сайт (D:\\wheels_and_bones\\web_deploy, fordragon88/wheels-and-bones-web) меняют ТОЛЬКО deploy и rollback и
только с --owner-approved. Без флага они печатают план и ничего не делают.
"""
import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_web  # noqa: E402

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

GODOT = build_web.GODOT
ROOT = build_web.ROOT                                     # worktree (game.py, art_tests/)
BUILD = os.path.join(GODOT, "build")
SITE = os.path.join(BUILD, "site_main")
SITE_REH = os.path.join(BUILD, "site_rehearsal")
MANIFEST = os.path.join(BUILD, "site_main.json")         # что и из чего собрано (deploy сверяет)
RELEASE_LOG = os.path.join(BUILD, "release_log.json")    # выкладки на основной сайт: коммит до и после
PARENT = os.path.dirname(ROOT)                            # D:\wheels_and_bones (рядом с worktree)
MAIN_DIR = os.environ.get("WNB_MAIN_DEPLOY", os.path.join(PARENT, "web_deploy"))
TEST_DIR = os.environ.get("WNB_TEST_DEPLOY", os.path.join(PARENT, "web_deploy_test"))
MAIN_REPO = "fordragon88/wheels-and-bones-web"
TEST_REPO = "fordragon88/wheels-and-bones-test"
TEST_URL = "https://fordragon88.github.io/wheels-and-bones-test/"
REH_DIR = "rehearsal"                                     # подпапка репетиции в тестовом репозитории
REH_URL = TEST_URL + REH_DIR + "/"
CLASSIC = "classic"
PYGAME_FILES = ["index.html", "wheels_and_bones.apk", "wheels_and_bones.tar.gz", "favicon.png", "splash.jpg",
                "anim", "turntable"]
LEGACY_ROOT = ["wheels_and_bones.apk", "wheels_and_bones.tar.gz", "anim", "turntable", "favicon.png"]
KEEP_ROOT = ["README.md", ".nojekyll", "test"]            # из web_deploy как есть
LOCAL_PORT = int(os.environ.get("WNB_SITE_PORT", "8066"))
SMOKE_ONLY = "boot,play,links,migrate,phone,embed,counter"      # counter — с 12.12 (в запросе счётчику нет строки адреса)
PAGES_LIMIT = 1024 ** 3                                   # GitHub Pages: опубликованный сайт ≤ 1 ГБ (over_pages)
GIT_ID = ["-c", "user.name=fordragon88", "-c", "user.email=98241749+fordragon88@users.noreply.github.com"]


def log(msg=""):
    print(msg, flush=True)


def over_pages(total, what):
    """Больше предела Pages — причина не отправлять (раньше доля только печаталась; аудит 26.12, KA5); иначе None."""
    return None if total <= PAGES_LIMIT else f"{what}: {mb(total)} — больше предела GitHub Pages {mb(PAGES_LIMIT)}"


def main_url():
    """Адрес сборки на GitHub Pages (= game.SHARE_DIRECT_URL, через content/data/game_consts.json)."""
    u = str(build_web.share_consts().get("direct_url", ""))
    if not u.startswith("https://"):
        raise SystemExit("game_consts.json: нет share.direct_url — запусти tools/sync_content.py")
    return u


def git(repo, *args, check=True, capture=True):
    # GIT_OPTIONAL_LOCKS=0: чтение (status) не переписывает .git/index — планы и --dry-run в клонах ничего не меняют
    r = subprocess.run(["git", "-C", repo] + GIT_ID + list(args), capture_output=capture, text=True,
                       encoding="utf-8", errors="replace", env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(args)}: {(r.stderr or r.stdout or '').strip()[:500]}")
    return (r.stdout or "").strip()


def mb(n):
    return f"{n / 1e6:.1f} МБ"


def tree_files(top, skip_git=True):
    """{относительный путь (/): размер} — все файлы дерева (без .git)."""
    out = {}
    for dp, dns, files in os.walk(top):
        if skip_git:
            dns[:] = [d for d in dns if d != ".git"]
        for fn in files:
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, top).replace("\\", "/")] = os.path.getsize(p)
    return out


def file_sha(p):
    h = hashlib.sha1()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def copy_item(src, dst):
    if os.path.isdir(src):
        shutil.copytree(src, dst)
    else:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(src, dst)


# ---------------- сборка дерева ----------------

def main_head_clean():
    """web_deploy: чистое дерево и его коммит (только чтение)."""
    if not os.path.isdir(os.path.join(MAIN_DIR, ".git")):
        raise SystemExit(f"нет клона основного сайта: {MAIN_DIR}")
    dirty = git(MAIN_DIR, "status", "--porcelain")
    if dirty:
        raise SystemExit(f"в {MAIN_DIR} есть незакоммиченные изменения — сначала разобраться:\n{dirty[:800]}")
    return git(MAIN_DIR, "rev-parse", "HEAD")


def pygame_src():
    """Где в web_deploy лежит pygame-сборка: до первого выпуска Godot — в корне, после — в classic/ (в корне тогда
    index.html уже от Godot: брать его как pygame-страницу нельзя — classic/ стал бы копией Godot-страницы)."""
    sub = os.path.join(MAIN_DIR, CLASSIC)
    if os.path.exists(os.path.join(sub, "index.html")):
        return sub
    return MAIN_DIR


def is_pygame_page(path):
    """index.html pygame-сборки (pygbag): качает wheels_and_bones.apk; у Godot-страницы этого нет."""
    try:
        html = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return False
    return 'fopen("wheels_and_bones.apk' in html and "wnb-engine-" not in html


def assemble(dest, base_url, legacy=True, classic_counter=True, keep=KEEP_ROOT):
    """Godot-сборка (godot/build/web, уже собрана) в корень dest, pygame из web_deploy — в classic/ (+ переходные
    файлы в корне). classic_counter=False — убрать счётчик посещений из classic/index.html (репетиция: pygame
    web_smoke его не глушит, а статистику владельца проверками не трогаем)."""
    head = main_head_clean()
    src = pygame_src()
    missing = [n for n in PYGAME_FILES if not os.path.exists(os.path.join(src, n))]
    if missing:
        raise SystemExit(f"в {src} нет файлов pygame-сборки: {missing}")
    if not is_pygame_page(os.path.join(src, "index.html")):
        raise SystemExit(f"{os.path.join(src, 'index.html')} — не страница pygame-сборки: не из чего собрать {CLASSIC}/")
    if src != MAIN_DIR:
        log(f"   на сайте уже Godot: pygame-версия берётся из {src}")
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    out = build_web.OUT
    for n in os.listdir(out):
        copy_item(os.path.join(out, n), os.path.join(dest, n))
    clash = [n for n in PYGAME_FILES + KEEP_ROOT if n not in ("index.html", "splash.jpg") and os.path.exists(os.path.join(out, n))]
    if clash:
        raise SystemExit(f"имена Godot-сборки совпали с файлами pygame/сайта: {clash}")
    if file_sha(os.path.join(out, "splash.jpg")) != file_sha(os.path.join(src, "splash.jpg")):
        log("   ! splash.jpg Godot и pygame различаются — в корне будет заставка Godot (старая страница покажет её)")
    for n in PYGAME_FILES:
        copy_item(os.path.join(src, n), os.path.join(dest, CLASSIC, n))
    # счётчик на pygame-странице: у репетиции убирается; иначе — заменяется нынешним тегом (12.12.2026: прежний тег
    # грузил сторонний count.js, а тот передавал счётчику строку запроса страницы — код прогресса и имя учителя;
    # pygame-сборка в classic/ не пересобирается, поэтому тег правится здесь)
    swap_counter(os.path.join(dest, CLASSIC, "index.html"), build_web.counter_tag() if classic_counter else "")
    if legacy:
        for n in LEGACY_ROOT:
            copy_item(os.path.join(src, n), os.path.join(dest, n))
    for n in keep:
        if os.path.exists(os.path.join(MAIN_DIR, n)):
            copy_item(os.path.join(MAIN_DIR, n), os.path.join(dest, n))
    # test/ — старая пробная pygame-сборка основного сайта (сохраняется как есть): в ней тот же прежний тег счётчика
    # со сторонним count.js (внешняя проверка 12.12, X3) — заменяется нынешним, как в classic/
    ti = os.path.join(dest, "test", "index.html")
    if os.path.exists(ti):
        swap_counter(ti, build_web.counter_tag())
    readme = os.path.join(dest, "README.md")
    site = base_url if base_url.startswith(TEST_URL) else main_url()
    with open(readme, "w", encoding="utf-8", newline="\n") as f:
        f.write("# Wheels & Bones — browser build\n\n"
                f"Educational wheelchair-repair game (English). Playable at {site}\n\n"
                "This repository contains only the built web version:\n\n"
                "- `/` — the game (Godot 4, WebAssembly): `index.html`, `wnb-engine-*`, `wnb-*.pck`, `frames/`, `music/`.\n"
                f"- `/{CLASSIC}/` — the previous version (pygame / pygbag), kept as a fallback.\n"
                + ("- `wheels_and_bones.apk`, `wheels_and_bones.tar.gz`, `anim/`, `turntable/` in the root — files of the "
                   "previous version for pages still open or cached in browsers; they will be removed later.\n"
                   if legacy else "")
                + "\nKeyboard controls: arrows, Tab, Enter; F1 — help. Screen readers read the game through a live "
                  "region on the page.\n")
    info = json.load(open(os.path.join(out, "build_info.json"), encoding="utf-8"))
    return head, info


def swap_counter(index_html, tag):
    """Тег счётчика посещений на странице pygame-сборки (classic/, test/): заменить на tag ("" — убрать). True — меняли."""
    html = open(index_html, encoding="utf-8", newline="").read()       # newline="": окончания строк страницы не трогаем
    html2 = re.sub(r'<script id="wnb-goatcounter"[^>]*>.*?</script>', lambda m: tag, html, flags=re.S)
    if html2 != html:
        open(index_html, "w", encoding="utf-8", newline="").write(html2)
    return html2 != html


def site_summary(top):
    files = tree_files(top)
    total = sum(files.values())
    parts = {}
    for rel, n in files.items():
        k = rel.split("/")[0] if "/" in rel else "(корень)"
        parts[k] = parts.get(k, 0) + n
    return files, total, parts


def godot_build(base_url, counter=True):
    """Сборка в godot/build/web; base_url=None — основной сайт (страница WordPress, game.SHARE_BASE_URL)."""
    build_web.build(base_url, counter=counter)
    return json.load(open(os.path.join(build_web.OUT, "build_info.json"), encoding="utf-8"))


def restore_test_build():
    """В godot/build/web снова обычная тестовая сборка (как python godot/tools/build_web.py без флагов)."""
    log("== обычная тестовая сборка обратно в godot/build/web")
    build_web.build(build_web.DEFAULT_BASE)


def embed_claim():
    """Размер первой загрузки, написанный в блоке WordPress («about N MB»)."""
    p = os.path.join(GODOT, "web", "wordpress_embed_godot.html")
    m = re.search(r"about (\d+) MB", open(p, encoding="utf-8").read())
    return int(m.group(1)) if m else None


# Всё, из чего собирается Godot-сборка (пути от корня worktree):
#   godot/                   — код, сцены, i18n, web/shell.html, export_presets.cfg, инструменты сборки;
#   assets/                  — sync_content.py → godot/content: data/*.json, lang_en.json, картинки, музыка, шрифты,
#                              turntable/, anim/ (кадры);
#   game.py                  — sync_content.py: проезд героев (ride.json), звуки, game_consts.json, talk.json;
#   build_web.py             — тег счётчика посещений (build_web.counter_tag);
#   art_tests/web_splash*.jpg — заставка загрузки и праздничные постеры (build_web.posters).
BUILD_INPUTS = ["godot", "assets", "game.py", "build_web.py", "art_tests/web_splash.jpg",
                "art_tests/web_splash_xmas.jpg", "art_tests/web_splash_newyear.jpg"]


def code_dirty(root=None):
    """Незакоммиченные правки во входах сборки (кроме заметок .md) — сборка была бы не из того, что в истории.
    05.12 (четвёртая внешняя проверка, H10): как build_web.content_changed_since — --no-renames (переименование =
    удаление + добавление: «git mv godot/a.gd godot/a.md» не прячет удалённый .gd) и .md в любом регистре (NOTES.MD —
    заметка: build_web._is_note). root — для проверки на временном репозитории (по умолчанию — worktree)."""
    root = root or ROOT
    # имена без префикса статуса (git() обрезает пробелы вывода — «status --porcelain» терял бы первую букву)
    out = git(root, "diff", "--name-only", "--no-renames", "HEAD", "--", *BUILD_INPUTS) + "\n" + \
        git(root, "ls-files", "--others", "--exclude-standard", "--", *BUILD_INPUTS)
    return sorted(set(ln for ln in out.splitlines() if ln and not build_web._is_note(ln)))


def code_changed_since(commit, root=None):
    """Входы сборки (кроме .md), изменённые после сборки site_main: коммиты после commit и незакоммиченное
    (--no-renames и .md в любом регистре — как code_dirty)."""
    root = root or ROOT
    out = git(root, "diff", "--name-only", "--no-renames", commit, "HEAD", "--", *BUILD_INPUTS)
    return sorted(set([ln for ln in out.splitlines() if ln and not build_web._is_note(ln)] + code_dirty(root)))


CONTENT_MANIFEST = os.path.join(GODOT, "content", "manifest.json")   # из какого коммита собран godot/content


def content_blocker(commit):
    """Входы godot/content (build_web.CONTENT_INPUTS: assets/, game.py, sync_content.py) менялись после commit —
    причина с командой обновления; иначе ""."""
    ch = build_web.content_changed_since(commit, ROOT)
    return build_web.content_stale_msg(commit, ch) if ch else ""


def content_flag_blocker(flags=None):
    """1.12 (третья внешняя проверка, G4): godot/content собран с --no-frames или из незакоммиченных входов («dirty» в
    его manifest.json) — причина с командой исправления; иначе "". flags — уже записанные (site_main.json)."""
    fl = build_web.content_flags(CONTENT_MANIFEST) if flags is None else flags
    return build_web.content_flags_msg(fl) if fl else ""


def require_fresh_content(what):
    """stage / rehearse: сборка из устаревшего godot/content (входы менялись после его коммита, или он собран с
    --no-frames / из незакоммиченных правок) — отказ до сборки (sync_content.py сами не запускаем: кадры и звуки —
    долго; владелец/помощник запускает его явно)."""
    cc = build_web.content_commit(CONTENT_MANIFEST)
    b = "; ".join(x for x in (content_blocker(cc), content_flag_blocker()) if x)
    if b:
        raise SystemExit(f"{what} остановлен, ничего не собрано: {b}; затем снова {what}")
    return cc


def cmd_stage(a):
    log(f"== stage: Godot для основного сайта, pygame из {MAIN_DIR}")
    content_c = require_fresh_content("stage")
    info = godot_build(None)
    if not info.get("main"):
        raise SystemExit(f"сборка не для основного адреса: {info.get('base_url')}")
    head, info = assemble(SITE, info["base_url"], legacy=not a.no_legacy)
    files, total, parts = site_summary(SITE)
    first = info["sizes"]["first_gz"] / 1e6
    claim = embed_claim()
    manifest = {"time": time.strftime("%Y-%m-%d %H:%M"), "web_deploy_head": head, "base_url": info["base_url"],
                "pack": info["pack"], "engine": info["engine"], "counter": info.get("counter"),
                "legacy": not a.no_legacy, "files": len(files), "bytes": total,
                "godot_commit": git(ROOT, "rev-parse", "--short", "HEAD"), "dirty": code_dirty(),
                "content_commit": content_c, "content_flags": build_web.content_flags(CONTENT_MANIFEST)}
    json.dump(manifest, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if not a.keep_build:
        restore_test_build()
    log("")
    log(f"STAGE: {SITE} — {len(files)} файлов, {mb(total)} (Pages ≤ 1 ГБ: {total / PAGES_LIMIT:.0%}); "
        f"пакет {info['pack']}, ссылки → {info['base_url']}, счётчик {info.get('counter') or 'нет'}; "
        f"pygame из web_deploy {head[:8]}; первая загрузка {first:.1f} МБ (в блоке WordPress: about {claim} MB)")
    for k in sorted(parts, key=lambda k: -parts[k]):
        log(f"   {k:24s} {mb(parts[k]):>10}")
    over = over_pages(total, "собранный сайт")
    if over:
        raise SystemExit("STAGE: " + over + " — выкладывать нельзя, сначала уменьшить")
    if claim is not None and abs(claim - first) > 1.5:
        log(f"   ! в wordpress_embed_godot.html «about {claim} MB», а первая загрузка {first:.1f} МБ — поправь текст блока")


# ---------------- проверки ----------------

def make_site_server(top, port, strip_counter_classic=True):
    """Раздача дерева сайта; в classic/index.html — без счётчика посещений (pygame web_smoke его не глушит)."""
    import functools
    import http.server
    import threading

    class H(build_web_handler()):
        def send_head(self):
            path = self.path.split("?", 1)[0].split("#", 1)[0]
            if strip_counter_classic and path in (f"/{CLASSIC}/", f"/{CLASSIC}/index.html"):
                html = open(os.path.join(top, CLASSIC, "index.html"), encoding="utf-8").read()
                raw = re.sub(r'<script id="wnb-goatcounter"[^>]*>.*?</script>', "", html, flags=re.S).encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(raw)))
                self.end_headers()
                import io
                return io.BytesIO(raw)
            return super().send_head()

    class S(http.server.ThreadingHTTPServer):
        def handle_error(self, request, client_address):
            if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):   # браузер оборвал загрузку — норма
                super().handle_error(request, client_address)

    srv = S(("127.0.0.1", port), functools.partial(H, directory=top))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def build_web_handler():
    """Обработчик как у build_web.make_server: типы .wasm/.pck/.webp/.mp3, без кеша."""
    import http.server

    class H(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm",
                          ".pck": "application/octet-stream", ".js": "text/javascript", ".webp": "image/webp",
                          ".mp3": "audio/mpeg", ".apk": "application/octet-stream"}

        def end_headers(self):
            self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def log_message(self, *a):
            pass
    return H


def http_status(url, timeout=30):
    try:
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": "wnb-release-check"})
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read(1 << 16)
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except Exception as e:
        return f"{type(e).__name__}"


class Tally:
    def __init__(self):
        self.ok, self.fail = [], []

    def check(self, cond, what):
        (self.ok if cond else self.fail).append(what)
        log(("  ok   " if cond else "  FAIL ") + what)
        return cond


def file_checks(t, base, top):
    """Без браузера: корень — Godot, classic/ — pygame, переходные файлы для старой index.html из кеша на месте."""
    bi = json.load(open(os.path.join(top, "build_info.json"), encoding="utf-8"))
    for rel in ("", "index.html", bi["pack"], bi["engine"] + ".wasm", bi["engine"] + ".js", "build_info.json",
                f"{CLASSIC}/", f"{CLASSIC}/wheels_and_bones.apk", f"{CLASSIC}/favicon.png"):
        st = http_status(base + rel)
        t.check(st == 200, f"файл {rel or '/'}: {st}")
    root = urllib.request.urlopen(base, timeout=30).read().decode("utf-8", "replace")
    t.check(bi["pack"] in root and "wnb-goatcounter" in root, "корень — Godot-страница (пакет, счётчик)")
    old = open(os.path.join(top, CLASSIC, "index.html"), encoding="utf-8").read()
    t.check("gc.zgo.at" not in root and "gc.zgo.at" not in old,
            "счётчик без стороннего скрипта count.js — и в корне, и в classic/ (в запросе нет строки адреса страницы)")
    tp = os.path.join(top, "test", "index.html")
    if os.path.exists(tp):                             # старая пробная сборка основного сайта (у репетиции её нет)
        t.check("gc.zgo.at" not in open(tp, encoding="utf-8").read(),
                "счётчик без стороннего скрипта count.js — и в test/ (внешняя проверка 12.12, X3)")
    lic = ""
    try:
        lic = urllib.request.urlopen(base + "licenses.txt", timeout=30).read().decode("utf-8", "replace")
    except Exception as e:                             # noqa: BLE001 — любая причина = файла нет
        lic = f"<{e}>"
    t.check(all(w in lic for w in ("Godot Engine", "SIL OPEN FONT LICENSE", "Bitstream Vera Fonts Copyright")),
            f"licenses.txt на сайте: лицензии движка и полные тексты лицензий шрифтов ({len(lic) // 1024} КБ)")
    names = re.findall(r'fopen\("([^"?]+)\?v=', old)
    t.check(bool(names), f"pygame-страница качает {names}")
    tt = sorted(n for n in os.listdir(os.path.join(top, CLASSIC, "turntable")) if n.endswith(".jpg"))[:1]
    an = sorted(os.listdir(os.path.join(top, CLASSIC, "anim")))[:1]
    samples = [f"turntable/{tt[0]}"] if tt else []
    if an:
        samples.append(f"anim/{an[0]}/00.jpg")
    for rel in names + samples:                        # classic/ — относительные пути от подпапки
        st = http_status(base + f"{CLASSIC}/" + rel)
        t.check(st == 200, f"classic/{rel}: {st}")
    legacy = os.path.exists(os.path.join(top, "wheels_and_bones.apk"))
    for rel in names + samples:                        # старая index.html из кеша (адрес — корень сайта)
        st = http_status(base + rel)
        if legacy:
            t.check(st == 200, f"для старой страницы из кеша: /{rel}: {st}")
        else:
            log(f"  ..   без переходных файлов: /{rel}: {st} (старая страница из кеша не загрузится)")


def run_smoke(t, url, label, extra_env=None, godot_only=None):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", WNB_URL=url, WNB_PORT="8063", **(extra_env or {}))
    cmd = [sys.executable, os.path.join(HERE, "web_smoke.py"), "--no-build", "--only", godot_only or SMOKE_ONLY]
    log(f"== Godot web_smoke ({label}): {url}")
    r = subprocess.run(cmd, cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    tail = [ln for ln in out.splitlines() if ln.startswith("WEB SMOKE") or ln.strip().startswith("FAIL")]
    for ln in tail[:30]:
        log("   " + ln.strip())
    line = next((ln for ln in out.splitlines() if ln.startswith("WEB SMOKE")), "WEB SMOKE: нет итога")
    open(os.path.join(BUILD, f"release_smoke_{label}.log"), "w", encoding="utf-8").write(out)
    t.check(r.returncode == 0, f"Godot web_smoke {label}: {line}")
    return line


def run_pygame_smoke(t, url, label):
    env = dict(os.environ, PYTHONIOENCODING="utf-8", WNB_URL=url)
    log(f"== pygame art_tests/web_smoke.py --no-build ({label}): {url}")
    r = subprocess.run([sys.executable, os.path.join(ROOT, "art_tests", "web_smoke.py"), "--no-build"], cwd=ROOT, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    out = r.stdout + r.stderr
    open(os.path.join(BUILD, f"release_pygame_{label}.log"), "w", encoding="utf-8").write(out)
    for ln in [ln for ln in out.splitlines() if ln.startswith("WEB SMOKE") or ln.strip().startswith("FAIL")][:30]:
        log("   " + ln.strip())
    line = next((ln for ln in out.splitlines() if ln.startswith("WEB SMOKE")), "WEB SMOKE: нет итога")
    t.check(r.returncode == 0, f"pygame web_smoke {label}: {line}")
    return line


def cmd_check(a):
    if not os.path.exists(os.path.join(SITE, "index.html")):
        raise SystemExit("нет godot/build/site_main — сначала stage")
    t = Tally()
    srv = make_site_server(SITE, LOCAL_PORT)
    base = f"http://127.0.0.1:{LOCAL_PORT}/"
    log(f"== check: {SITE} → {base}")
    try:
        file_checks(t, base, SITE)
        run_smoke(t, base, "local", {"WNB_EXPECT_MAIN": "1"})
        if not a.godot_only:
            run_pygame_smoke(t, base + CLASSIC + "/", "local_classic")
    finally:
        srv.shutdown()
        srv.server_close()
    line = f"RELEASE CHECK: {len(t.ok)} ok, {len(t.fail)} FAIL"
    log(f"\n{line} (site_main, локально {base})")
    for f in t.fail:
        log("   FAIL " + f)
    man = json.load(open(MANIFEST, encoding="utf-8"))          # stage пишет манифест заново — итог check к нему привязан
    man["check"] = {"ok": not t.fail and not a.godot_only, "time": time.strftime("%Y-%m-%d %H:%M"), "line": line,
                    "godot_only": bool(a.godot_only)}
    json.dump(man, open(MANIFEST, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return 1 if t.fail else 0


# ---------------- выкладка: общее ----------------

def mirror_into(src, repo, sub=""):
    """Дерево src → repo/sub (sub="" — весь репозиторий, кроме .git): лишнее удаляется, одинаковые файлы не трогаются.
    Возврат: (добавлено, изменено, удалено) — списки путей."""
    dst = os.path.join(repo, sub) if sub else repo
    os.makedirs(dst, exist_ok=True)
    want, have = tree_files(src), tree_files(dst)
    added, changed, removed = [], [], []
    for rel in want:
        s, d = os.path.join(src, rel), os.path.join(dst, rel)
        if rel not in have:
            added.append(rel)
        elif have[rel] != want[rel] or file_sha(s) != file_sha(d):
            changed.append(rel)
        else:
            continue
        os.makedirs(os.path.dirname(d), exist_ok=True)
        shutil.copy2(s, d)
    for rel in have:
        if rel not in want:
            removed.append(rel)
            os.remove(os.path.join(dst, rel))
    for dp, dns, files in sorted(os.walk(dst), key=lambda x: -len(x[0])):
        if ".git" in dp.split(os.sep):
            continue
        if dp != dst and not os.listdir(dp):
            os.rmdir(dp)
    return added, changed, removed


def diff_plan(src, repo):
    """Как mirror_into, но без изменений: что добавится/изменится/удалится и сколько новых данных уйдёт в git."""
    want, have = tree_files(src), tree_files(repo)
    added = [r for r in want if r not in have]
    changed = [r for r in want if r in have and (want[r] != have[r] or file_sha(os.path.join(src, r)) !=
                                                  file_sha(os.path.join(repo, r)))]
    removed = [r for r in have if r not in want]
    # новые для git данные: содержимое, которого в репозитории ещё нет (classic/ — копии уже хранимых файлов)
    blobs = {}
    for r in added + changed:
        p = os.path.join(src, r)
        with open(p, "rb") as f:
            data = f.read()
        blobs[hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()] = len(data)
    new = 0
    if blobs:
        r = subprocess.run(["git", "-C", repo, "cat-file", "--batch-check"], input="\n".join(blobs) + "\n",
                           capture_output=True, text=True)
        for ln in r.stdout.splitlines():
            if ln.endswith(" missing"):
                new += blobs.get(ln.split()[0], 0)
    return added, changed, removed, want, have, new


def gh_pages_wait(repo_dir, gh_repo, timeout=1200):
    """Ждать сборку Pages ИМЕННО этого коммита (latest build сразу после push — ещё прежний). «errored» — один
    повтор сборки (грабли Pages: syncing_files, см. AGENTS 10.11)."""
    head = git(repo_dir, "rev-parse", "HEAD")
    t0, retried = time.time(), False
    while time.time() - t0 < timeout:
        r = subprocess.run(["gh", "api", f"repos/{gh_repo}/pages/builds/latest", "--jq", '.status+" "+.commit'],
                           capture_output=True, text=True).stdout.strip()
        if r == f"built {head}":
            log(f"   pages: built {head[:8]} за {time.time() - t0:.0f} с")
            return True
        if r.startswith("errored") and r.endswith(head):
            if retried:
                log(f"   pages: ОШИБКА сборки {r}")
                return False
            log("   pages: сборка упала — повтор (gh api -X POST …/pages/builds)")
            subprocess.run(["gh", "api", "-X", "POST", f"repos/{gh_repo}/pages/builds"], capture_output=True)
            retried = True
        time.sleep(15)
    log(f"   pages: не дождался сборки {head[:8]}")
    return False


def wait_live(base, pack, timeout=900):
    """Сайт отдаёт новую сборку: index.html с этим пакетом И сам .pck — 200 (не только страница)."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            html = urllib.request.urlopen(urllib.request.Request(base + f"?nocache={int(time.time())}",
                                                                 headers={"Cache-Control": "no-cache"}),
                                          timeout=30).read().decode("utf-8", "replace")
        except Exception:
            html = ""
        if pack in html and http_status(base + pack) == 200:
            log(f"   живой адрес {base}: index.html с {pack} и пакет — 200 ({time.time() - t0:.0f} с)")
            return True
        time.sleep(15)
    log(f"   живой адрес {base}: не дождался {pack}")
    return False


# ---------------- репетиция на тестовом адресе ----------------

def cmd_rehearse(a):
    if not os.path.isdir(os.path.join(TEST_DIR, ".git")):
        raise SystemExit(f"нет клона тестового сайта: {TEST_DIR}")
    if git(TEST_DIR, "status", "--porcelain"):
        raise SystemExit(f"в {TEST_DIR} есть незакоммиченные изменения — сначала разобраться")
    log(f"== rehearse: сборка с основой ссылок {REH_URL}")
    require_fresh_content("rehearse")
    info = godot_build(REH_URL)
    # репетиция: без test/ (старый pygame-тест основного сайта — 84 МБ, к замене не относится; у тестового сайта
    # предел Pages тот же 1 ГБ)
    assemble(SITE_REH, REH_URL, legacy=not a.no_legacy, classic_counter=False,
             keep=[n for n in KEEP_ROOT if n != "test"])
    restore_test_build()
    # на тестовом сайте рядом с rehearsal/ лежит прежняя тестовая сборка — предел один на всё
    reh = os.path.join(TEST_DIR, REH_DIR)
    rest = sum(os.path.getsize(os.path.join(d, f)) for d, ds, fs in os.walk(TEST_DIR) for f in fs
               if os.path.relpath(d, TEST_DIR).split(os.sep)[0] not in (".git", REH_DIR))
    over = over_pages(rest + site_summary(SITE_REH)[1], f"тестовый сайт вместе с репетицией ({mb(rest)} — не репетиция)")
    if over:
        raise SystemExit("REHEARSE: " + over + f" — не отправляю ({reh} не менялась)")
    added, changed, removed = mirror_into(SITE_REH, TEST_DIR, REH_DIR)
    log(f"   {TEST_DIR}\\{REH_DIR}: +{len(added)} ~{len(changed)} -{len(removed)} файлов")
    git(TEST_DIR, "add", "-A", "--", REH_DIR)
    outside = [ln for ln in git(TEST_DIR, "status", "--porcelain").splitlines() if not ln[3:].startswith(REH_DIR + "/")]
    if outside:
        raise SystemExit(f"изменения вне {REH_DIR}/ — не выкладываю:\n" + "\n".join(outside[:20]))
    t = Tally()
    if subprocess.run(["git", "-C", TEST_DIR, "diff", "--cached", "--quiet"]).returncode == 0:
        log("   репетиция не изменилась — выкладывать нечего")
    else:
        git(TEST_DIR, "commit", "-q", "-m",
            f"Репетиция замены сайта: Godot в корне rehearsal/, pygame в rehearsal/classic/ "
            f"(godot-port {git(ROOT, 'rev-parse', '--short', 'HEAD')}, {info['pack']})")
        git(TEST_DIR, "push", "-q", capture=False)
        log(f"   push: {git(TEST_DIR, 'rev-parse', '--short', 'HEAD')}")
        t.check(gh_pages_wait(TEST_DIR, TEST_REPO), "GitHub Pages собрал коммит репетиции")
    t.check(wait_live(REH_URL, info["pack"]), f"репетиция отвечает: {REH_URL}{info['pack']} — 200")
    file_checks(t, REH_URL, SITE_REH)
    run_smoke(t, REH_URL, "rehearsal")
    if not a.godot_only:
        run_pygame_smoke(t, REH_URL + CLASSIC + "/", "rehearsal_classic")
    log(f"\nREHEARSE: {len(t.ok)} ok, {len(t.fail)} FAIL — {REH_URL} (classic: {REH_URL}{CLASSIC}/)")
    for f in t.fail:
        log("   FAIL " + f)
    return 1 if t.fail else 0


# ---------------- основной сайт: deploy / rollback ----------------

def plan_deploy():
    if not os.path.exists(MANIFEST) or not os.path.exists(os.path.join(SITE, "index.html")):
        raise SystemExit("нет godot/build/site_main — сначала: python godot/tools/release_web.py stage (и check)")
    man = json.load(open(MANIFEST, encoding="utf-8"))
    head = main_head_clean()
    if head != man["web_deploy_head"]:
        raise SystemExit(f"web_deploy сейчас {head[:8]}, а site_main собран при {man['web_deploy_head'][:8]} — "
                         "classic/ устарел: заново stage и check")
    added, changed, removed, want, have, new = diff_plan(SITE, MAIN_DIR)
    return man, head, added, changed, removed, want, have, new


def deploy_blockers(man):
    """Почему выкладывать нельзя: проверка check не пройдена для этого дерева, входы сборки (код godot/, данные
    assets/, game.py …: BUILD_INPUTS) изменились после stage, или godot/content, из которого собран site_main, был
    старее своих входов (content_commit), или сайт больше предела Pages."""
    out = []
    over = over_pages(man.get("bytes", 0), "собранный сайт")
    if over:
        out.append(over)
    ck = man.get("check") or {}
    if not ck.get("ok"):
        out.append("нет пройденной проверки этого дерева (python godot/tools/release_web.py check): "
                   + ck.get("line", "check не запускался") + (" — только Godot, без classic/" if ck.get("godot_only") else ""))
    if man.get("dirty"):
        out.append(f"site_main собран с незакоммиченными правками: {man['dirty'][:5]}")
    ch = code_changed_since(man["godot_commit"])
    if ch:
        out.append(f"входы сборки (код, данные игры) изменились после stage ({man['godot_commit']}): "
                   f"{ch[:5]}{' …' if len(ch) > 5 else ''}")
    # 1.12 (внешняя проверка 01.12, Q5): site_main собран из godot/content, а тот — из коммита content_commit; входы
    # sync_content.py (assets/, game.py …) после него менялись — в site_main старые данные игры
    if not man.get("content_commit"):
        out.append("site_main собран без отметки данных godot/content (stage до 01.12) — заново stage и check")
    else:
        b = content_blocker(man["content_commit"])
        if b:
            out.append(b + "; затем stage и check")
    # 1.12 (третья внешняя проверка, G4): godot/content был собран с --no-frames или из незакоммиченных входов —
    # отметка при stage (site_main.json content_flags); stage до этой правки — по нынешнему godot/content/manifest.json
    fb = content_flag_blocker(man.get("content_flags"))
    if fb:
        out.append(fb + "; затем stage и check")
    return out


def print_plan(man, head, added, changed, removed, want, have, new):
    url = main_url()
    total = sum(want.values())
    log(f"ОСНОВНОЙ САЙТ {url} (репозиторий {MAIN_REPO}, клон {MAIN_DIR}, сейчас {head[:8]})")
    log(f"будет: Godot-сборка в корне (пакет {man['pack']}, ссылки → {man['base_url']}, счётчик {man['counter']}), "
        f"pygame — в {CLASSIC}/, переходные файлы pygame в корне: {'да' if man['legacy'] else 'нет'}")
    log(f"файлов: добавится {len(added)} ({mb(sum(want[r] for r in added))}), изменится {len(changed)} "
        f"({mb(sum(want[r] for r in changed))}), удалится {len(removed)} ({mb(sum(have[r] for r in removed))})")
    groups = {}
    for kind, lst in (("+", added), ("~", changed), ("-", removed)):
        for r in lst:
            k = (kind, r.split("/")[0] + ("/" if "/" in r else ""))
            groups[k] = groups.get(k, 0) + 1
    for (kind, k), n in sorted(groups.items(), key=lambda x: (x[0][1], x[0][0])):
        log(f"   {kind} {k:34s} {n:5d} файл(ов)")
    log(f"сайт после выкладки: {len(want)} файлов, {mb(total)} (предел Pages 1 ГБ: {total / PAGES_LIMIT:.0%}); "
        f"новых данных в git (без уже хранимых копий): {mb(new)}")
    log(f"откат: python godot/tools/release_web.py rollback --owner-approved  (вернёт {head[:8]})")


def cmd_deploy(a):
    if not (a.dry_run or a.owner_approved):
        log("deploy меняет ОСНОВНОЙ сайт. Только по команде владельца: --owner-approved; посмотреть план: --dry-run.\n")
        plan = plan_deploy()
        print_plan(*plan)
        for b in deploy_blockers(plan[0]):
            log("   ! " + b)
        return 2
    if a.owner_approved and not a.dry_run:
        log("== git pull web_deploy (свежий основной сайт)")
        git(MAIN_DIR, "pull", "-q", "--ff-only", capture=False)
    plan = plan_deploy()
    print_plan(*plan)
    man, head = plan[0], plan[1]
    blockers = deploy_blockers(man)
    for b in blockers:
        log("   ! " + b)
    if a.dry_run:
        log("\n--dry-run: ничего не изменено." + (" Выкладка сейчас откажется — сначала stage и check." if blockers else
                                                  " Проверка check пройдена: " + man["check"]["time"] + "."))
        return 0
    if blockers:
        raise SystemExit("выкладка остановлена, основной сайт не тронут: заново stage и check")
    log("\n== выкладка на основной сайт (--owner-approved)")
    mirror_into(SITE, MAIN_DIR)
    git(MAIN_DIR, "add", "-A")
    git(MAIN_DIR, "commit", "-q", "-m", f"Godot-версия в корне, pygame — в {CLASSIC}/ (release_web.py; godot-port "
                                       f"{man['godot_commit']}, {man['pack']})")
    new = git(MAIN_DIR, "rev-parse", "HEAD")
    entry = {"time": time.strftime("%Y-%m-%d %H:%M"), "before": head, "after": new, "pack": man["pack"]}
    try:
        git(MAIN_DIR, "push", "-q", capture=False)
    except SystemExit:
        # запись — с отметкой «не отправлен»: rollback по ней (и по git) уберёт коммит из клона, ничего не отправляя
        release_log_add(dict(entry, pushed=False))
        raise SystemExit(f"push не прошёл: сайт НЕ изменён, коммит {new[:8]} остался только в {MAIN_DIR} (в журнале "
                         f"выпусков — «не отправлен»). Повторить отправку: git -C {MAIN_DIR} push ; убрать его из клона, "
                         f"ничего не отправляя на GitHub: python godot/tools/release_web.py rollback --owner-approved")
    release_log_add(dict(entry, pushed=True))
    log(f"   push {new[:8]} (до выпуска было {head[:8]})")
    t = Tally()
    url = main_url()
    t.check(gh_pages_wait(MAIN_DIR, MAIN_REPO), "GitHub Pages собрал выпуск")
    t.check(wait_live(url, man["pack"]), f"основной сайт отдаёт {man['pack']}")
    file_checks(t, url, SITE)
    run_smoke(t, url, "main", {"WNB_EXPECT_MAIN": "1"}, godot_only="boot,play,links,migrate,embed")
    # pygame в classic/ на основном сайте — только файлами: его web_smoke не глушит счётчик посещений
    log(f"\nDEPLOY: {len(t.ok)} ok, {len(t.fail)} FAIL — {url} (classic: {url}{CLASSIC}/); "
        f"откат: python godot/tools/release_web.py rollback --owner-approved")
    for f in t.fail:
        log("   FAIL " + f)
    return 1 if t.fail else 0


RELEASE_SUBJ = "Godot-версия в корне"        # начало сообщения коммита выпуска (cmd_deploy)
ROLLBACK_SUBJ = "Откат сайта к"              # начало сообщения коммита отката (cmd_rollback)


def release_log_load():
    return json.load(open(RELEASE_LOG, encoding="utf-8")) if os.path.exists(RELEASE_LOG) else []


def release_log_save(entries):
    json.dump(entries, open(RELEASE_LOG, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def release_log_add(entry):
    """Журнал выпусков: запись — только после попытки push, с отметкой pushed (True — ушёл на GitHub)."""
    release_log_save(release_log_load() + [entry])


def rollback_target(a):
    if a.to:
        return git(MAIN_DIR, "rev-parse", a.to)
    # выпуски, убранные из клона откатом до отправки (dropped), — не выпуски: сайт ими не менялся
    entries = [e for e in release_log_load() if not e.get("dropped")]
    if entries:
        return entries[-1]["before"]
    # журнала нет (выкладка с другой машины) — коммит перед последним выпуском release_web.py
    out = git(MAIN_DIR, "log", "--format=%H %s", "-200")
    for ln in out.splitlines():
        h, s = ln.split(" ", 1)
        if s.startswith(RELEASE_SUBJ):
            return git(MAIN_DIR, "rev-parse", h + "^")
    raise SystemExit("не нашёл выпуск Godot в истории web_deploy — укажи --to <коммит>")


def origin_state(repo):
    """Клон против GitHub ПО ПОСЛЕДНИМ СВЕДЕНИЯМ клона (origin/<ветка>; сам ничего не скачивает — git fetch делает
    вызывающий, когда нужно): (origin/<ветка> или None, неотправленные коммиты [(хэш, сообщение)] от старых к новым,
    сколько коммитов GitHub впереди клона)."""
    br = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    up = f"origin/{br}"
    if not git(repo, "rev-parse", "-q", "--verify", up + "^{commit}", check=False):
        return None, [], 0
    out = git(repo, "log", "--reverse", "--format=%H %s", f"{up}..HEAD")
    ahead = [tuple((ln + " ").split(" ", 1)) for ln in out.splitlines() if ln]
    ahead = [(h, s.strip()) for h, s in ahead]
    behind = git(repo, "rev-list", "--count", f"HEAD..{up}", check=False)
    return up, ahead, int(behind) if behind.isdigit() else 0


def ahead_of_origin(repo, fetch=True):
    """Сколько локальных коммитов ещё не на GitHub (остаются после неудачного push). fetch=True — сначала git fetch."""
    if fetch:
        git(repo, "fetch", "-q", "origin", check=False)
    return len(origin_state(repo)[1])


def godot_page_files(html):
    """Файлы движка и пакета, которые качает Godot-страница (из GODOT_CONFIG): [.js, .wasm, .pck]; [] — не нашёл."""
    m = re.search(r"const GODOT_CONFIG = (\{.*?\});", html)
    try:
        cfg = json.loads(m.group(1)) if m else {}
    except ValueError:
        cfg = {}
    exe, pack = cfg.get("executable"), cfg.get("mainPack")
    return [exe + ".js", exe + ".wasm", pack] if exe and pack else []


def tree_has(repo, rev, path):
    return subprocess.run(["git", "-C", repo, "cat-file", "-e", f"{rev}:{path}"], capture_output=True,
                          env=dict(os.environ, GIT_OPTIONAL_LOCKS="0")).returncode == 0


def page_kind(html):
    return "Godot" if "wnb-engine-" in html else ("pygame" if 'fopen("wheels_and_bones.apk' in html else "неизвестная")


def wait_live_page(url, want_html, timeout=900):
    """Живой адрес отдаёт ту же страницу, что лежит в клоне (сравнение без концов строк); кеш страницы — до 10 минут."""
    norm = lambda t: t.replace(chr(13), "").strip()
    want = norm(want_html)
    t0 = time.time()
    while time.time() - t0 < timeout:
        try:
            got = urllib.request.urlopen(urllib.request.Request(url + f"?nocache={int(time.time())}",
                                                                headers={"Cache-Control": "no-cache"}),
                                         timeout=30).read().decode("utf-8", "replace")
        except Exception:
            got = ""
        if norm(got) == want:
            log(f"   живой адрес {url}: страница совпала с клоном ({time.time() - t0:.0f} с)")
            return True
        time.sleep(15)
    log(f"   живой адрес {url}: страница так и не совпала с клоном")
    return False


def cmd_rollback(a):
    head = main_head_clean()
    real = a.owner_approved and not a.dry_run
    try:
        target = rollback_target(a)
    except SystemExit as e:
        if real:
            raise
        log(f"{e}\nВыпуска Godot на основном сайте ещё не было. Если выложить сейчас (deploy --owner-approved), откат "
            f"вернёт сайт к нынешнему коммиту web_deploy: "
            f"{git(MAIN_DIR, 'log', '-1', '--format=%h %ad %s', '--date=format:%Y-%m-%d %H:%M', head)}")
        return 0
    # сеть и .git: настоящий откат сверяется с GitHub (git fetch); план (--dry-run, без флага) — только по сведениям
    # клона, без сети и без записи в .git; --fetch — явно обновить их и для плана
    if real or getattr(a, "fetch", False):
        r = subprocess.run(["git", "-C", MAIN_DIR, "fetch", "-q", "origin"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace")
        if r.returncode:
            log(f"   ! git fetch не прошёл ({(r.stderr or '').strip()[:200]}) — ниже по последним сведениям клона")
    up, ahead, behind = origin_state(MAIN_DIR)
    unsent_release = [h for h, s in ahead if s.startswith(RELEASE_SUBJ)]
    foreign = [f"{h[:8]} {s}" for h, s in ahead if not (s.startswith(RELEASE_SUBJ) or s.startswith(ROLLBACK_SUBJ))]
    # неотправленный выпуск сайт не менял: откат считается от того, что на GitHub, а сам выпуск убирается из клона
    base = git(MAIN_DIR, "rev-parse", up) if unsent_release else head
    tlog = git(MAIN_DIR, "log", "-1", "--format=%h %ad %s", "--date=format:%Y-%m-%d %H:%M", target)
    stat = git(MAIN_DIR, "diff", "--shortstat", base, target)
    target_html = git(MAIN_DIR, "show", f"{target}:index.html", check=False)
    kind = page_kind(target_html)
    missing = []
    if kind == "Godot":                                   # Godot-сборка без своих .wasm/.pck — откат к битому сайту
        files = godot_page_files(target_html)
        missing = [n for n in files if not tree_has(MAIN_DIR, target, n)] if files else ["GODOT_CONFIG в index.html"]
    log(f"ОТКАТ основного сайта {main_url()}: сейчас {head[:8]}, вернём дерево коммита {tlog}")
    log(f"   в этом коммите в корне сайта — {kind}-версия" + ("" if kind == "pygame" else
        " (это НЕ pygame: откат идёт к состоянию перед ПОСЛЕДНИМ выпуском; к pygame — rollback --to <коммит pygame>)"))
    log(f"   изменения: {stat or 'нет — дерево уже такое'}; история не переписывается (новый коммит «Откат…», push в "
        f"{MAIN_REPO})")
    if not (real or getattr(a, "fetch", False)):
        log("   сведения о GitHub — из клона, без git fetch (сеть и .git не трогаются; обновить: --fetch)")
    if up is None:
        log("   ! в клоне нет origin/<ветка> — не с чем сверить, что уже на GitHub")
    if unsent_release:
        log(f"   выпуск {unsent_release[-1][:8]} так и не ушёл на GitHub (push не прошёл) — сайт им не изменён: откат "
            f"уберёт его из клона (git reset --hard {up}: только локально, на GitHub ничего не уйдёт)")
    elif ahead:
        log(f"   в клоне {len(ahead)} коммит(ов) отката, которых ещё нет на GitHub (прошлый push не прошёл) — "
            f"они будут отправлены")
    if foreign:
        log(f"   ! в клоне неотправленные коммиты не от release_web.py: {foreign[:3]} — откат их не тронет и не "
            f"отправит; сначала разобраться вручную")
    if behind:
        log(f"   ! на GitHub {behind} коммит(ов), которых нет в клоне — сначала git -C {MAIN_DIR} pull --ff-only")
    if missing:
        log(f"   ! в коммите {target[:8]} нет файлов, которые качает его страница: {missing} — откат к нему сломал бы "
            f"сайт; укажи другой: rollback --to <коммит>")
    if not (a.dry_run or a.owner_approved):
        log("rollback меняет ОСНОВНОЙ сайт. Только по команде владельца: --owner-approved; посмотреть: --dry-run.")
        return 2
    if a.dry_run:
        log("--dry-run: ничего не изменено.")
        return 0
    if foreign or behind or missing:
        raise SystemExit("откат остановлен, основной сайт и клон не тронуты (причины — выше)")
    if unsent_release:
        git(MAIN_DIR, "reset", "-q", "--hard", up)
        dropped = {h for h, _ in ahead}
        entries = release_log_load()
        for e in entries:
            if e.get("after") in dropped:
                e.update(pushed=False, dropped=time.strftime("%Y-%m-%d %H:%M"))
        if entries:
            release_log_save(entries)
        log(f"   неотправленный выпуск убран из клона: {head[:8]} → {git(MAIN_DIR, 'rev-parse', '--short', 'HEAD')} "
            f"(= GitHub)")
        head, ahead = git(MAIN_DIR, "rev-parse", "HEAD"), []
    if not stat and not ahead:
        log("Дерево уже такое, и на GitHub всё отправлено — делать нечего.")
        return 0
    if stat:
        git(MAIN_DIR, "rm", "-r", "-q", ".")
        git(MAIN_DIR, "checkout", target, "--", ".")
        git(MAIN_DIR, "add", "-A")
        git(MAIN_DIR, "commit", "-q", "-m", f"Откат сайта к {target[:8]} (release_web.py rollback)")
    try:
        git(MAIN_DIR, "push", "-q", capture=False)
    except SystemExit:
        raise SystemExit(f"push не прошёл: САЙТ НЕ ОТКАЧЕН, коммит отката остался только в {MAIN_DIR}. Повторить: "
                         f"python godot/tools/release_web.py rollback --owner-approved (отправит оставшееся) или "
                         f"git -C {MAIN_DIR} push")
    t = Tally()
    t.check(gh_pages_wait(MAIN_DIR, MAIN_REPO), "GitHub Pages собрал откат")
    url = main_url()
    page = open(os.path.join(MAIN_DIR, "index.html"), encoding="utf-8").read()
    t.check(wait_live_page(url, page), f"основной сайт отдаёт страницу отката ({page_kind(page)}-версия)")
    names = re.findall(r'fopen\("([^"?]+)\?v=', page)          # pygame-страница: её .apk
    if page_kind(page) == "Godot":                              # Godot-страница: движок (.js, .wasm) и пакет (.pck)
        names = godot_page_files(page)
        t.check(bool(names), f"в странице отката найдены файлы движка и пакета: {names}")
    for rel in names:
        st = http_status(url + rel)
        t.check(st == 200, f"после отката {url}{rel}: {st}")
    log(f"\nROLLBACK: {len(t.ok)} ok, {len(t.fail)} FAIL — сайт снова как в {target[:8]} ({page_kind(page)}-версия). "
        f"Блок WordPress вернуть прежний, если он был заменён.")
    for f in t.fail:
        log("   FAIL " + f)
    return 1 if t.fail else 0


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stage")
    s.add_argument("--no-legacy", action="store_true", help="без переходных файлов pygame в корне")
    s.add_argument("--keep-build", action="store_true", help="не возвращать тестовую сборку в godot/build/web")
    c = sub.add_parser("check")
    c.add_argument("--godot-only", action="store_true", help="без pygame web_smoke по classic/")
    r = sub.add_parser("rehearse")
    r.add_argument("--no-legacy", action="store_true")
    r.add_argument("--godot-only", action="store_true")
    for name in ("deploy", "rollback"):
        x = sub.add_parser(name)
        x.add_argument("--dry-run", action="store_true")
        x.add_argument("--owner-approved", action="store_true", help="команда владельца — менять основной сайт")
        if name == "rollback":
            x.add_argument("--to", help="коммит web_deploy (по умолчанию — до последнего выпуска)")
            x.add_argument("--fetch", action="store_true",
                           help="и для плана (--dry-run) сначала git fetch: сеть, меняет .git/FETCH_HEAD и origin/*")
    a = ap.parse_args()
    fn = {"stage": cmd_stage, "check": cmd_check, "rehearse": cmd_rehearse, "deploy": cmd_deploy,
          "rollback": cmd_rollback}[a.cmd]
    sys.exit(fn(a) or 0)


if __name__ == "__main__":
    main()
