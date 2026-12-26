# -*- coding: utf-8 -*-
"""Браузерная сборка Godot-версии: python godot/tools/build_web.py [--base-url URL] [--sync] [--serve [PORT]]

Что делает (по образцу build_web.py pygame-версии):
  1. content/ нет или --sync — python godot/tools/sync_content.py.
  2. Копия проекта в godot/build/web_stage/ (не в git; .godot/ там живёт между сборками — импорт только изменившегося):
     код, сцены, i18n, web/shell.html, content/data (в game_consts.json — share.base_url = --base-url и блок "web" с
     метками версий кадров и музыки), шрифты, звуки, картинки — крупные (≥150 КБ) импортируются с потерями (WebP
     lossy 0,8: фоны и портреты в 3–6 раз легче), индексы кадров content/frames/*.json. Кадров и музыки в пакете НЕТ.
  3. godot --headless --import, затем --export-release "Web" (однопоточный, export_presets.cfg) → godot/build/web/.
  4. Метка версии против кеша: файлы движка и пакета переименовываются по хэшу содержимого (wnb-engine-<хэш>.wasm/.js,
     wnb-<хэш>.pck), GODOT_CONFIG в index.html правится; кадры и музыка — ?v=<хэш> в адресе (игра берёт метку из
     game_consts.json → web).
  5. Рядом с игрой: frames/ (кадры поворота и петли — WebP, качаются по мере надобности), music/<тема>.mp3 (моно,
     ffmpeg; играет элемент <audio> страницы), splash.jpg (заставка загрузки).
  6. Счётчик посещений GoatCounter — тот же тег, что у pygame-версии (goatcounter_tag() корневого build_web.py:
     код сайта и allow_frame — иначе в рамке страницы WordPress не считает), в <head> index.html; --no-counter — без.
  7. Печатает размеры: .wasm (и в gzip — так его отдаёт GitHub Pages), .pck, первая загрузка, кадры, музыка.
Все пути в index.html относительные — папку build/web/ можно выложить в любую подпапку сайта как есть.
--main — сборка для основного сайта: ссылки-задания ведут на страницу WordPress (share.base_url из
         content/data/game_consts.json — его пишет sync_content.py из game.SHARE_BASE_URL, так адрес не разойдётся
         с game.py). По умолчанию — тестовый адрес (DEFAULT_BASE).
--serve [PORT] — после сборки раздать build/web/ локально (http://127.0.0.1:PORT/, по умолчанию 8060)."""
import argparse
import glob
import gzip
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GODOT = os.path.dirname(HERE)
ROOT = os.path.dirname(GODOT)
CONTENT = os.path.join(GODOT, "content")
STAGE = os.path.join(GODOT, "build", "web_stage")
OUT = os.path.join(GODOT, "build", "web")
GODOT_EXE = os.environ.get("GODOT", r"D:\Godot\Godot_v4.7.2-stable_win64_console.exe")
DEFAULT_BASE = "https://fordragon88.github.io/wheels-and-bones-test/godot/"
CODE_DIRS = ["autoload", "ui", "screens", "i18n", "web"]
CODE_FILES = ["project.godot", "export_presets.cfg", "main.gd", "main.gd.uid", "main.tscn",
              "tests/shots.gd", "tests/shots.gd.uid"]   # shots.gd — состояния экранов для замера (?test=1, wnbStage)
LOSSY_MIN = 150_000            # картинки крупнее — с потерями (как build_web.py pygame: JPEG для файлов > 150 КБ)
LOSSY_Q = 0.8
MUSIC_ARGS = ["-ac", "1", "-c:a", "libmp3lame", "-q:a", "5"]   # моно VBR ~70–90 кбит/с: фоновая музыка
PYGAME_APK_MB = 15.3           # pygame-сборка (wheels_and_bones.apk) для сравнения


if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def pygame_build():
    """Корневой build_web.py (сборка pygame-версии) — модулем под своим именем (у нас то же имя файла). Берём из него
    счётчик посещений, чтобы тег не расходился с pygame-версией. При импорте он ничего не делает (только main)."""
    import importlib.util
    mod = sys.modules.get("pygame_build_web")
    if mod is None:
        spec = importlib.util.spec_from_file_location("pygame_build_web", os.path.join(ROOT, "build_web.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        sys.modules["pygame_build_web"] = mod
    return mod


def counter_tag():
    """<script> GoatCounter pygame-версии (пусто, если код счётчика там не задан)."""
    return pygame_build().goatcounter_tag()


def share_consts():
    """share из content/data/game_consts.json (sync_content.py пишет из game.py): base_url — страница WordPress
    (SHARE_BASE_URL), direct_url — сама сборка на GitHub Pages (SHARE_DIRECT_URL)."""
    with open(os.path.join(CONTENT, "data", "game_consts.json"), encoding="utf-8") as f:
        return json.load(f).get("share", {})


def main_base_url():
    """Адрес ссылок-заданий основного сайта — как game.SHARE_BASE_URL (страница WordPress с игрой в рамке)."""
    u = str(share_consts().get("base_url", ""))
    if not u.startswith("https://"):
        raise SystemExit("game_consts.json: нет share.base_url — запусти tools/sync_content.py")
    return u


def log(msg):
    print(msg, flush=True)


def same(src, dst):
    if not os.path.exists(dst):
        return False
    a, b = os.stat(src), os.stat(dst)
    return a.st_size == b.st_size and int(a.st_mtime) == int(b.st_mtime)


def mirror(src, dst, pred=lambda rel: True, transform=None):
    """Копия папки src → dst только изменившихся файлов; в dst лишние (в src их уже нет) удаляются.
    transform(rel, src_path, dst_path) -> True, если записал сам."""
    keep = set()
    for dp, dns, files in os.walk(src):
        dns[:] = [d for d in dns if d != ".godot"]
        for fn in files:
            full = os.path.join(dp, fn)
            rel = os.path.relpath(full, src).replace("\\", "/")
            if not pred(rel):
                continue
            out = os.path.join(dst, rel)
            keep.add(os.path.normcase(out))
            os.makedirs(os.path.dirname(out), exist_ok=True)
            if transform and transform(rel, full, out):
                continue
            if not same(full, out):
                shutil.copy2(full, out)
    if os.path.isdir(dst):
        for dp, dns, files in os.walk(dst):
            dns[:] = [d for d in dns if d != ".godot"]
            for fn in files:
                p = os.path.join(dp, fn)
                if os.path.normcase(p) not in keep:
                    os.remove(p)
    return len(keep)


def tree_hash(path, exts=None):
    h = hashlib.sha1()
    for dp, dns, files in sorted(os.walk(path)):
        dns.sort()
        for fn in sorted(files):
            if exts and not fn.endswith(exts):
                continue
            p = os.path.join(dp, fn)
            h.update(os.path.relpath(p, path).replace("\\", "/").encode())
            with open(p, "rb") as f:
                h.update(f.read())
    return h.hexdigest()[:10]


def file_hash(*paths):
    h = hashlib.sha1()
    for p in paths:
        with open(p, "rb") as f:
            h.update(f.read())
    return h.hexdigest()[:10]


def dir_size(path):
    n = c = 0
    for dp, _, files in os.walk(path):
        for fn in files:
            n += os.path.getsize(os.path.join(dp, fn))
            c += 1
    return n, c


def gz_size(path):
    with open(path, "rb") as f:
        return len(gzip.compress(f.read(), 6))


def mb(n):
    return f"{n / 1048576:.2f} МБ"


# ---------------- шаги ----------------

# Из чего sync_content.py собирает godot/content (пути от корня worktree): assets/ (данные, lang_en.json, картинки,
# кадры поворота и петли, музыка, шрифты), game.py (реплики, числа, проезд, звуки — импортом без окна и звука, SDL
# dummy) и сам sync_content.py. Изменились после коммита в godot/content/manifest.json — сборка была бы из старых
# данных (внешняя проверка 01.12, Q5): release_web.py stage/rehearse и проверка перед deploy отказываются,
# обычная сборка предупреждает.
CONTENT_INPUTS = ["assets", "game.py", "godot/tools/sync_content.py"]
CONTENT_SYNC_CMD = "python godot/tools/sync_content.py"


def content_commit(manifest=None):
    """Коммит, из которого собран godot/content (manifest.json, «commit»); нет файла или записи — ""."""
    try:
        m = json.load(open(manifest or os.path.join(CONTENT, "manifest.json"), encoding="utf-8"))
        return str(m.get("commit", "") or "")
    except (OSError, ValueError):
        return ""


def _git(root, *a):
    """git -C root …: (код возврата, stdout, stderr); git не запустился — код −1."""
    try:
        r = subprocess.run(["git", "-C", root] + list(a), capture_output=True, text=True, encoding="utf-8",
                           errors="replace", env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    except OSError as e:
        return -1, "", str(e)
    return r.returncode, (r.stdout or "").strip(), (r.stderr or "").strip()


def _is_note(path):
    """Заметка .md (в любом регистре: NOTES.MD) — не вход данных игры."""
    return path.strip('"').lower().endswith(".md")


def _inputs_changed(root, *diffs):
    """Пути входов (CONTENT_INPUTS, кроме .md) из нескольких git-вызовов; переименования — как удаление + добавление
    (--no-renames: «git mv a.json a.md» не прячет удалённый .json). Любой git с ненулевым кодом — одна строка-причина
    в скобках (свежесть не проверить = устарело), а не «ничего не менялось»."""
    out = []
    for a in diffs:
        code, so, se = _git(root, *a)
        if code != 0:
            return [f"(git {' '.join(a[:2])} … завершился с кодом {code}: {(se or 'без сообщения')[:200]} — "
                    "свежесть данных не проверить)"]
        out += [ln for ln in so.splitlines() if ln and not _is_note(ln)]
    return sorted(set(out))


def content_changed_since(commit, root=None):
    """Входы godot/content (CONTENT_INPUTS, кроме заметок .md), изменённые после commit: коммиты commit..HEAD,
    незакоммиченное и новые файлы. Коммит неизвестен или git с ошибкой — одна строка-причина в скобках."""
    root = root or ROOT
    if not commit or commit == "?":
        return ["(в godot/content/manifest.json не записан коммит)"]
    if _git(root, "cat-file", "-e", commit + "^{commit}")[0] != 0:
        return [f"(коммита {commit} из godot/content/manifest.json нет в истории)"]
    return _inputs_changed(root, ("diff", "--name-only", "--no-renames", commit, "HEAD", "--", *CONTENT_INPUTS),
                           ("diff", "--name-only", "--no-renames", "HEAD", "--", *CONTENT_INPUTS),
                           ("ls-files", "--others", "--exclude-standard", "--", *CONTENT_INPUTS))


def content_dirty(root=None):
    """Незакоммиченные правки и новые файлы во входах godot/content (кроме .md) — sync_content.py пишет «dirty» в
    manifest.json (1.12, третья внешняя проверка G4). git с ошибкой — тоже «грязно» (строка-причина)."""
    return _inputs_changed(root or ROOT, ("diff", "--name-only", "--no-renames", "HEAD", "--", *CONTENT_INPUTS),
                           ("ls-files", "--others", "--exclude-standard", "--", *CONTENT_INPUTS))


def content_flags(manifest=None):
    """Отметки godot/content/manifest.json, с которыми данные игры выкладывать нельзя (1.12, G4): синхронизация с
    --no-frames (кадры поворота и петли не обновлялись) и из незакоммиченных входов («dirty»: их могли потом откатить).
    Полный запуск sync_content.py на чистых входах их снимает. Причины; нет — []."""
    try:
        m = json.load(open(manifest or os.path.join(CONTENT, "manifest.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return []
    out = []
    if m.get("no_frames"):
        out.append("godot/content собран с sync_content.py --no-frames (кадры поворота и петли не обновлялись)")
    if m.get("dirty"):
        out.append("godot/content собран из незакоммиченных правок входов"
                   + (f" {m['dirty_files'][:5]}" if m.get("dirty_files") else "") + " (их могли откатить)")
    return out


def content_flags_msg(flags):
    return "; ".join(flags) + (f". Обнови: закоммить правки входов ({', '.join(CONTENT_INPUTS)}), затем полный "
                               f"{CONTENT_SYNC_CMD} (без --no-frames)")


def content_stale_msg(commit, changed):
    """Понятная причина и команда обновления; changed — из content_changed_since."""
    return (f"данные игры godot/content устарели: собраны из коммита {commit or '?'}, а входы sync_content.py "
            f"({', '.join(CONTENT_INPUTS)}) с тех пор менялись: {changed[:5]}{' …' if len(changed) > 5 else ''}. "
            f"Обнови: {CONTENT_SYNC_CMD} (кадры — только изменившиеся; или python godot/tools/build_web.py --sync)")


def ensure_content(force):
    if force or not os.path.exists(os.path.join(CONTENT, "manifest.json")) or \
            not os.path.isdir(os.path.join(CONTENT, "frames", "turntable")):
        log("== sync_content.py")
        subprocess.run([sys.executable, os.path.join(HERE, "sync_content.py")], check=True, cwd=ROOT)
        return
    cc = content_commit()
    ch = content_changed_since(cc)
    if ch:
        log("   ! " + content_stale_msg(cc, ch))
    fl = content_flags()
    if fl:                                   # 1.12 (G4): release_web.py stage/rehearse/deploy с ними откажется
        log("   ! " + content_flags_msg(fl))


def build_music():
    """music/<тема>.mp3 моно рядом с игрой (кеш перекодированных — build/web_music_cache; НЕ внутри web_stage: там
    Godot импортировал бы их и положил в пакет)."""
    src = os.path.join(CONTENT, "music")
    cache = os.path.join(GODOT, "build", "web_music_cache")
    os.makedirs(cache, exist_ok=True)
    out = os.path.join(OUT, "music")
    os.makedirs(out, exist_ok=True)
    themes = []
    for name in sorted(os.listdir(src)):
        base, ext = os.path.splitext(name)
        if ext.lower() not in (".mp3", ".ogg", ".wav"):
            continue
        themes.append(base)
        c = os.path.join(cache, base + ".mp3")
        if not os.path.exists(c) or os.path.getmtime(c) < os.path.getmtime(os.path.join(src, name)):
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(src, name)] + MUSIC_ARGS + [c],
                           check=True)
        shutil.copy2(c, os.path.join(out, base + ".mp3"))
    for fn in os.listdir(out):
        if os.path.splitext(fn)[0] not in themes:
            os.remove(os.path.join(out, fn))
    return themes


def stage(base_url, frames_v, music_v):
    os.makedirs(STAGE, exist_ok=True)
    gi = os.path.join(GODOT, "build", ".gdignore")       # редактор основного проекта не должен видеть build/ (там
    if not os.path.exists(gi):                            # вложенный проект web_stage и тысячи кадров)
        open(gi, "w").close()
    for fn in CODE_FILES:
        s, d = os.path.join(GODOT, fn), os.path.join(STAGE, fn)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if not same(s, d):
            shutil.copy2(s, d)
    for d in CODE_DIRS:
        mirror(os.path.join(GODOT, d), os.path.join(STAGE, d))
    sc, dc = CONTENT, os.path.join(STAGE, "content")

    def data_tf(rel, full, out):
        if rel != "game_consts.json":
            return False
        consts = json.load(open(full, encoding="utf-8"))
        consts.setdefault("share", {})["base_url"] = base_url
        consts["web"] = {"frames_v": frames_v, "music_v": music_v, "music_ext": "mp3"}
        text = json.dumps(consts, ensure_ascii=False, indent=1)
        if not os.path.exists(out) or open(out, encoding="utf-8").read() != text:
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        return True

    def img_tf(rel, full, out):
        if not rel.endswith(".png.import"):
            return False
        png = full[:-len(".import")]
        text = open(full, encoding="utf-8").read()
        if os.path.getsize(png) >= LOSSY_MIN:
            text = re.sub(r"(?m)^compress/mode=\d+$", "compress/mode=1", text)
            text = re.sub(r"(?m)^compress/lossy_quality=[\d.]+$", f"compress/lossy_quality={LOSSY_Q}", text)
        if os.path.basename(png).startswith("bg_"):              # фоны 1280×720 рисуются 1:1 (или крупнее) —
            text = re.sub(r"(?m)^mipmaps/generate=\w+$", "mipmaps/generate=false", text)   # mipmaps не нужны
        if not os.path.exists(out) or open(out, encoding="utf-8").read() != text:
            with open(out, "w", encoding="utf-8", newline="\n") as f:
                f.write(text)
        return True

    mirror(os.path.join(sc, "data"), os.path.join(dc, "data"), transform=data_tf)
    for d in ("fonts", "sfx"):
        mirror(os.path.join(sc, d), os.path.join(dc, d))
    mirror(os.path.join(sc, "img"), os.path.join(dc, "img"), transform=img_tf)
    mirror(os.path.join(sc, "frames"), os.path.join(dc, "frames"), pred=lambda rel: "/" not in rel and rel.endswith(".json"))
    for d in ("music",):                                     # музыки в пакете нет (лежит рядом с игрой)
        shutil.rmtree(os.path.join(dc, d), ignore_errors=True)


def godot(*args, what=""):
    t0 = time.time()
    r = subprocess.run([GODOT_EXE, "--headless", "--path", STAGE] + list(args), capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    out = (r.stdout or "") + (r.stderr or "")
    errs = [ln for ln in out.splitlines() if "ERROR" in ln or "SCRIPT ERROR" in ln or "Parse Error" in ln]
    log(f"   {what}: {time.time() - t0:.1f} с, код {r.returncode}" + (f", ошибок в выводе: {len(errs)}" if errs else ""))
    for ln in errs[:15]:
        log("   ! " + ln.strip())
    if r.returncode != 0:
        log(out[-3000:])
        raise SystemExit(f"godot {what}: код {r.returncode}")
    return errs


def export():
    keep = {"frames", "music"}
    if os.path.isdir(OUT):
        for fn in os.listdir(OUT):
            p = os.path.join(OUT, fn)
            if fn not in keep:
                shutil.rmtree(p) if os.path.isdir(p) else os.remove(p)
    os.makedirs(OUT, exist_ok=True)
    try:
        errs = godot("--import", what="импорт")
    except SystemExit:
        # первый импорт свежей копии (пустая .godot/) у 4.7.2 headless иногда падает (0xC0000005 на шрифте);
        # повторный доимпортирует остальное и проходит
        log("   импорт упал — ещё раз")
        errs = godot("--import", what="импорт (повтор)")
    errs += godot("--export-release", "Web", os.path.join(OUT, "index.html"), what="экспорт")
    if errs:
        raise SystemExit("в выводе Godot есть ошибки — см. выше")
    for fn in ("index.html", "index.js", "index.wasm", "index.pck"):
        if not os.path.exists(os.path.join(OUT, fn)):
            raise SystemExit("экспорт не создал " + fn)


def stamp():
    """Файлы движка и пакета — по хэшу содержимого; GODOT_CONFIG и <script> в index.html — на новые имена."""
    p = lambda fn: os.path.join(OUT, fn)
    eng = ["index.js", "index.wasm", "index.audio.worklet.js", "index.audio.position.worklet.js"]
    eng = [fn for fn in eng if os.path.exists(p(fn))]
    exe = "wnb-engine-" + file_hash(*[p(fn) for fn in eng])
    pck = "wnb-" + file_hash(p("index.pck")) + ".pck"
    for fn in eng:
        os.replace(p(fn), p(exe + fn[len("index"):]))
    os.replace(p("index.pck"), p(pck))
    if os.path.exists(p("index.png")):
        os.remove(p("index.png"))                      # заставка Godot: у страницы своя (splash.jpg)
    html = open(p("index.html"), encoding="utf-8").read()
    m = re.search(r"const GODOT_CONFIG = (\{.*?\});\n", html)
    cfg = json.loads(m.group(1))
    cfg["executable"] = exe
    cfg["mainPack"] = pck
    cfg["fileSizes"] = {exe + ".wasm": os.path.getsize(p(exe + ".wasm")), pck: os.path.getsize(p(pck))}
    html = html[:m.start(1)] + json.dumps(cfg, separators=(",", ":")) + html[m.end(1):]
    html = html.replace('<script src="index.js"></script>', f'<script src="{exe}.js"></script>')
    if f'src="{exe}.js"' not in html:
        raise SystemExit("index.html: не нашёл <script src=\"index.js\">")
    with open(p("index.html"), "w", encoding="utf-8", newline="\n") as f:
        f.write(html)
    return exe, pck


def add_counter(on):
    """Тег счётчика посещений в <head> index.html (как polish_index pygame-версии). Возврат: вставленный тег или ""."""
    tag = counter_tag() if on else ""
    p = os.path.join(OUT, "index.html")
    html = open(p, encoding="utf-8").read()
    if tag and "wnb-goatcounter" not in html:
        if "</head>" not in html:
            raise SystemExit("index.html: нет </head> для счётчика")
        html = html.replace("</head>", tag + "\n</head>", 1)
        with open(p, "w", encoding="utf-8", newline="\n") as f:
            f.write(html)
    return tag


def licenses(out_dir=None, classic=True):
    """licenses.txt рядом с игрой (аудит 12.12.2026: лицензия движка Godot (MIT) требует приложить её текст, у библиотек
    внутри движка — свои условия). Шапка — tools/licenses_head.txt (игра, шрифты, классическая версия), дальше — тексты
    из самого движка (tools/licenses_dump.gd; папка tools под .gdignore — скрипт зовётся по пути на диске). Возврат: байт."""
    # Внешняя проверка 12.12 (J4, X7): в шапку вставляются ПОЛНЫЕ тексты лицензий шрифтов — их условия требуют
    # прикладывать текст и строку авторских прав к каждой копии (DejaVu — tools/licenses_dejavu.txt, дословно из поля
    # «License» самого DejaVuSans.ttf; Atkinson Hyperlegible — assets/fonts/LICENSE-AtkinsonHyperlegible-OFL.txt);
    # out_dir — куда положить (сборка для Windows — рядом с exe, classic=False: без блока прежней версии).
    out = os.path.join(out_dir or OUT, "licenses.txt")
    tmp = out + ".godot"
    if os.path.exists(tmp):
        os.remove(tmp)
    r = subprocess.run([GODOT_EXE, "--headless", "--audio-driver", "Dummy", "--path", STAGE, "-s",
                        os.path.join(HERE, "licenses_dump.gd"), "--", "--test", "--out", tmp],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    if not os.path.exists(tmp):
        raise SystemExit("licenses.txt: движок не выдал тексты лицензий:\n" + (r.stdout + r.stderr)[-800:])

    def read(p):
        with open(p, encoding="utf-8") as f:
            return f.read().replace("\r\n", "\n").strip("\n")
    head = read(os.path.join(HERE, "licenses_head.txt"))
    line = "-" * 100
    fonts = (f"{line}\nDejaVu Sans, DejaVu Sans Bold\n{line}\n\n" + read(os.path.join(HERE, "licenses_dejavu.txt"))
             + f"\n\n{line}\nAtkinson Hyperlegible Regular, Atkinson Hyperlegible Bold\n{line}\n\n"
             + read(os.path.join(ROOT, "assets", "fonts", "LICENSE-AtkinsonHyperlegible-OFL.txt")))
    if "{FONT_LICENSES}" not in head or "CLASSIC VERSION" not in head:
        raise SystemExit("licenses_head.txt: нет места для лицензий шрифтов ({FONT_LICENSES}) или блока CLASSIC VERSION")
    if not classic:
        head = re.sub(r"CLASSIC VERSION.*?\n\n", "", head, count=1, flags=re.S)
    head = head.replace("{FONT_LICENSES}", fonts)
    body = read(tmp)
    os.remove(tmp)
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write(head + "\n\n" + body + "\n")
    return os.path.getsize(out)


def copy_frames():
    src = os.path.join(CONTENT, "frames")
    return mirror(src, os.path.join(OUT, "frames"),
                  pred=lambda rel: rel.endswith(".webp") and (rel.startswith("turntable/") or rel.startswith("anim/")))


def posters():
    """Заставка загрузки и праздничные постеры (страница выбирает по дате): art_tests/web_splash*.jpg → splash*.jpg.
    Каждая картинка, названная в стилях страницы, должна лежать рядом с ней — иначе вместо постера пустой фон."""
    for fn in sorted(glob.glob(os.path.join(ROOT, "art_tests", "web_splash*.jpg"))):
        shutil.copy2(fn, os.path.join(OUT, os.path.basename(fn)[len("web_"):]))
    html = open(os.path.join(OUT, "index.html"), encoding="utf-8").read()
    miss = [n for n in sorted(set(re.findall(r"url\((splash\w*\.jpg)\)", html))) if not os.path.exists(os.path.join(OUT, n))]
    if miss:
        raise SystemExit(f"нет картинки заставки: {', '.join(miss)} (ждём в art_tests как web_<имя>)")


def report(exe, pck, themes):
    p = lambda fn: os.path.join(OUT, fn)
    wasm, js = p(exe + ".wasm"), p(exe + ".js")
    w, wg = os.path.getsize(wasm), gz_size(wasm)
    k = os.path.getsize(p(pck))
    kg = gz_size(p(pck))
    j, jg = os.path.getsize(js), gz_size(js)
    h = os.path.getsize(p("index.html"))
    fr, frn = dir_size(p("frames"))
    mu, _ = dir_size(p("music"))
    # заставка одна из нескольких (обычная и праздничные) — для первой загрузки считаем самую тяжёлую (аудит 26.12, KA8)
    sp = max([os.path.getsize(f) for f in glob.glob(p("splash*.jpg"))], default=0)
    log("== размеры")
    log(f"   движок .wasm      {mb(w)}  (gzip {mb(wg)} — так отдаёт GitHub Pages)")
    log(f"   движок .js        {mb(j)}  (gzip {mb(jg)})")
    log(f"   пакет .pck        {mb(k)}  (gzip {mb(kg)})")
    log(f"   страница+заставка {mb(h + sp)}")
    first = wg + jg + kg + h + sp
    log(f"   ПЕРВАЯ ЗАГРУЗКА (сжатое по сети, если сервер сжимает .pck; без — {mb(wg + jg + k + h + sp)}): {mb(first)}"
        f"  — pygame-сборка: apk {PYGAME_APK_MB} МБ + интерпретатор")
    log(f"   рядом с игрой: frames/ {mb(fr)} ({frn} файлов, качаются по мере надобности), music/ {mb(mu)} "
        f"({len(themes)} тем; играет та, что нужна экрану)")
    return {"wasm": w, "wasm_gz": wg, "js": j, "js_gz": jg, "pck": k, "pck_gz": kg, "frames": fr, "frames_n": frn,
            "music": mu, "first_gz": first}


# ---------------- локальный сервер ----------------

def make_server(path, port):
    """Раздача папки сборки (для проверки): .wasm — application/wasm, без кеша. Возврат: (сервер, поток)."""
    import functools
    import http.server
    import threading

    class H(http.server.SimpleHTTPRequestHandler):
        extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".wasm": "application/wasm",
                          ".pck": "application/octet-stream", ".js": "text/javascript", ".webp": "image/webp",
                          ".mp3": "audio/mpeg"}

        def end_headers(self):
            self.send_header("Cache-Control", "no-cache")
            super().end_headers()

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", port), functools.partial(H, directory=path))
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    return srv, th


def build(base_url=DEFAULT_BASE, sync=False, counter=True):
    """base_url=None — основной сайт (main_base_url: страница WordPress, как game.SHARE_BASE_URL)."""
    t0 = time.time()
    ensure_content(sync)
    if base_url is None:
        base_url = main_base_url()
    log("== кадры и музыка рядом с игрой")
    os.makedirs(OUT, exist_ok=True)
    nfr = copy_frames()
    themes = build_music()
    frames_v = tree_hash(os.path.join(OUT, "frames"), (".webp",))
    music_v = tree_hash(os.path.join(OUT, "music"), (".mp3",))
    log(f"   кадров {nfr}, метка {frames_v}; музыка {', '.join(themes)}, метка {music_v}")
    log("== копия проекта → build/web_stage")
    stage(base_url, frames_v, music_v)
    log("== Godot")
    export()
    exe, pck = stamp()
    tag = add_counter(counter)
    log(f"   licenses.txt — {licenses() // 1024} КБ (игра, шрифты, движок Godot и его библиотеки)")
    posters()
    sizes = report(exe, pck, themes)
    code = re.search(r"https://([\w-]+)\.goatcounter\.com", tag)
    with open(os.path.join(OUT, "build_info.json"), "w", encoding="utf-8") as f:
        json.dump({"base_url": base_url, "main": base_url == main_base_url(), "counter": code.group(1) if code else "",
                   "engine": exe, "pack": pck, "frames_v": frames_v, "music_v": music_v,
                   "sizes": sizes, "time": time.strftime("%Y-%m-%d %H:%M")}, f, ensure_ascii=False, indent=1)
    log(f"== готово за {time.time() - t0:.0f} с: {OUT}")
    log(f"   ссылки-задания ведут на {base_url}" + ("  (основной сайт — как game.SHARE_BASE_URL)"
                                                  if base_url == main_base_url() else ""))
    log(f"   счётчик посещений: {('GoatCounter ' + code.group(1)) if code else 'нет'}")
    return sizes


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--base-url", default=None, help="адрес сборки на сайте (для ссылок-заданий)")
    ap.add_argument("--main", action="store_true", help="основной сайт: ссылки ведут на страницу WordPress (game.py)")
    ap.add_argument("--no-counter", action="store_true", help="без счётчика посещений GoatCounter")
    ap.add_argument("--sync", action="store_true", help="сначала sync_content.py")
    ap.add_argument("--serve", nargs="?", const=8060, type=int, help="после сборки раздать локально (порт)")
    ap.add_argument("--no-build", action="store_true", help="только раздать готовое (с --serve)")
    a = ap.parse_args()
    if a.main and a.base_url:
        ap.error("--main и --base-url вместе не задаются")
    base = None if a.main else (a.base_url or DEFAULT_BASE)
    if base and not base.endswith("/"):
        base += "/"
    if not a.no_build:
        build(base, a.sync, counter=not a.no_counter)
    if a.serve:
        srv, _ = make_server(OUT, a.serve)
        log(f"== http://127.0.0.1:{a.serve}/  (Ctrl+C — остановить)")
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            srv.shutdown()


if __name__ == "__main__":
    main()
