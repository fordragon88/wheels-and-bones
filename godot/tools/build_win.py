"""Пробная сборка Godot-версии «Колёс и Костей» программой для Windows (06.12.2026, задел под Steam).

    python godot/tools/build_win.py            # → godot/build/win/WheelsAndBones.exe (+ WheelsAndBones.console.exe)
    python godot/tools/build_win.py --check    # после сборки: запуск exe без звука, снимки экранов, сверка с проектом
    python godot/tools/build_win.py --check --all   # то же по всем экранам tests/shots.gd (≈90, минут 10)

Что делает:
  1. копирует проект в godot/build/win_stage/ (код, content целиком: картинки без ужатия, музыка и кадры — в пакете;
     папка web/ и тесты, кроме tests/shots.gd, не нужны);
  2. godot --headless --import, затем --export-release "Windows Desktop" (export_presets.cfg, пакет вшит в exe).
Шаблоны сборки: %APPDATA%/Godot/export_templates/4.7.2.stable/windows_release_x86_64.exe (из официального
Godot_v4.7.2-stable_export_templates.tpz, D:/Godot/templates_dl/, контрольная сумма сверена с SHA512-SUMS.txt).

Проверка (--check): exe запускается С ОКНОМ, но без звука (--audio-driver Dummy) и в режиме --test (настройки и
сохранения игрока не читаются и не пишутся), снимает экраны `--shots` в build/win/tests/shots/ и выходит; те же
снимки снимаются из проекта (godot/tests/shots/) и сравниваются по пикселям.

Ничего никуда не выкладывает. Значок exe — assets/icon.ico; цифровой подписи нет.
"""
import os
import shutil
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_web as bw  # noqa: E402  (общие помощники: mirror, godot, log, ensure_content)
import hidden_run  # noqa: E402  (окно проверки — не перед человеком)

GODOT = bw.GODOT
STAGE = os.path.join(GODOT, "build", "win_stage")
OUT = os.path.join(GODOT, "build", "win")
EXE = os.path.join(OUT, "WheelsAndBones.exe")
CODE_DIRS = ["autoload", "ui", "screens", "i18n"]
CODE_FILES = ["project.godot", "export_presets.cfg", "main.gd", "main.gd.uid", "main.tscn",
              "tests/shots.gd", "tests/shots.gd.uid"]
GODOT_GUI = os.environ.get("GODOT_GUI", r"D:\Godot\Godot_v4.7.2-stable_win64.exe")
# экраны для сверки: титул, мастерская, задание (кадры коляски), проезд (анимация героя), гараж, Гильдия, посадка,
# титры (шрифты), настройки
SHOTS = ["title", "title_en", "hub", "job_flat_repair", "ride_martin", "garage", "tech_ops", "seat_fit_troll",
         "credits", "settings_sound"]
log = bw.log


def stage():
    os.makedirs(STAGE, exist_ok=True)
    gi = os.path.join(GODOT, "build", ".gdignore")
    if not os.path.exists(gi):
        open(gi, "w").close()
    for fn in CODE_FILES:
        s, d = os.path.join(GODOT, fn), os.path.join(STAGE, fn)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        if not bw.same(s, d):
            shutil.copy2(s, d)
    for d in CODE_DIRS:
        bw.mirror(os.path.join(GODOT, d), os.path.join(STAGE, d))
    ico = os.path.join(bw.ROOT, "assets", "icon.ico")    # значок exe — тот же, что у pygame-программы
    if not bw.same(ico, os.path.join(STAGE, "icon.ico")):
        shutil.copy2(ico, os.path.join(STAGE, "icon.ico"))
    # content/frames в проекте помечена .gdignore (редактор не импортирует 2,5 тыс. кадров) — но такую папку экспорт
    # не обходит, и кадры в пакет не попадают. В копии пометки нет, а у каждого кадра — «.import» с importer="keep":
    # Godot его не перекодирует и кладёт в пакет как есть (игра читает кадры сама: FileAccess → load_webp_from_buffer)
    n = bw.mirror(bw.CONTENT, os.path.join(STAGE, "content"), pred=lambda rel: rel != "frames/.gdignore")
    kept = 0
    for dp, _, files in os.walk(os.path.join(STAGE, "content", "frames")):
        for fn in files:
            if fn.lower().endswith((".webp", ".png", ".jpg")):
                with open(os.path.join(dp, fn + ".import"), "w", encoding="utf-8", newline="\n") as f:
                    f.write('[remap]\n\nimporter="keep"\n')
                kept += 1
    log(f"   копия проекта: {STAGE} (файлов content: {n}, кадров «как есть»: {kept})")


def export():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(OUT, exist_ok=True)
    bw.STAGE = STAGE                                     # bw.godot() запускает Godot в этой копии
    try:
        errs = bw.godot("--import", what="импорт")
    except SystemExit:
        log("   импорт упал — ещё раз")                  # как в build_web.export(): первый импорт свежей копии
        errs = bw.godot("--import", what="импорт (повтор)")
    errs += bw.godot("--export-release", "Windows Desktop", EXE, what="экспорт")
    if errs:
        raise SystemExit("в выводе Godot есть ошибки — см. выше")
    if not os.path.exists(EXE):
        raise SystemExit("экспорт не создал " + EXE)
    # тексты лицензий рядом с программой (внешняя проверка 12.12, X7: лицензии движка и шрифтов требуют прикладывать
    # их к каждой копии; блок прежней pygame-версии сюда не относится)
    n = bw.licenses(OUT, classic=False)
    for name in ("LICENSE", "LICENSE-CODE"):
        if os.path.exists(os.path.join(bw.ROOT, name)):
            shutil.copy2(os.path.join(bw.ROOT, name), os.path.join(OUT, name + ".txt"))
    log(f"   licenses.txt — {n // 1024} КБ (игра, шрифты, движок Godot и его библиотеки)")
    for fn in sorted(os.listdir(OUT)):
        log(f"   {fn:32} {os.path.getsize(os.path.join(OUT, fn)) / 1e6:8.1f} МБ")


def all_shots():
    """Все имена снимков — const ALL из tests/shots.gd."""
    import re
    src = open(os.path.join(GODOT, "tests", "shots.gd"), encoding="utf-8").read()
    m = re.search(r"const ALL := \[(.*?)\]", src, re.S)
    return re.findall(r'"([^"]+)"', m.group(1))


def run_shots(cmd, cwd, out_dir, what):
    for fn in SHOTS:
        p = os.path.join(out_dir, fn + ".png")
        if os.path.exists(p):
            os.remove(p)
    t0 = time.time()
    r = hidden_run.run(cmd + ["--audio-driver", "Dummy", "--", "--test", "--shots"] + SHOTS, cwd=cwd,
                       capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=2400)
    got = [fn for fn in SHOTS if os.path.exists(os.path.join(out_dir, fn + ".png"))]
    log(f"   {what}: {time.time() - t0:.1f} с, код {r.returncode}, снимков {len(got)} из {len(SHOTS)}")
    out = (r.stdout or "") + (r.stderr or "")
    errs = [ln for ln in out.splitlines() if "ERROR" in ln or "SCRIPT ERROR" in ln]
    for ln in errs[:15]:
        log("   ! " + ln.strip())
    return r.returncode, got, errs


def check():
    from PIL import Image, ImageChops
    global SHOTS
    if "--all" in sys.argv:                              # все экраны (≈90), минут 10
        SHOTS = all_shots()
    if not os.path.exists(EXE):
        raise SystemExit("нет " + EXE + " — сначала сборка")
    lic = os.path.join(OUT, "licenses.txt")
    lt = open(lic, encoding="utf-8").read() if os.path.exists(lic) else ""
    lok = all(w in lt for w in ("Godot Engine", "SIL OPEN FONT LICENSE", "Bitstream Vera Fonts Copyright"))
    log(f"  {'ok  ' if lok else 'FAIL'} licenses.txt рядом с exe: лицензии движка и шрифтов ({len(lt) // 1024} КБ)")
    console = EXE[:-4] + ".console.exe"
    runner = console if os.path.exists(console) else EXE
    bad = 0 if lok else 1
    code, got_exe, errs = run_shots([runner], OUT, os.path.join(OUT, "tests", "shots"), "exe")
    if code != 0 or len(got_exe) != len(SHOTS) or errs:
        bad += 1
    code, got_prj, errs2 = run_shots([GODOT_GUI, "--path", GODOT], GODOT, os.path.join(GODOT, "tests", "shots"), "проект")
    if code != 0 or len(got_prj) != len(SHOTS):
        bad += 1
    for fn in SHOTS:
        a, b = os.path.join(OUT, "tests", "shots", fn + ".png"), os.path.join(GODOT, "tests", "shots", fn + ".png")
        if not (os.path.exists(a) and os.path.exists(b)):
            log(f"  FAIL {fn}: нет снимка")
            bad += 1
            continue
        ia, ib = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
        if ia.size != ib.size:
            log(f"  FAIL {fn}: размеры {ia.size} и {ib.size}")
            bad += 1
            continue
        hist = ImageChops.difference(ia, ib).histogram()
        tot = ia.size[0] * ia.size[1] * 3
        mean = sum((i % 256) * v for i, v in enumerate(hist)) / tot
        far = sum(v for i, v in enumerate(hist) if i % 256 > 24) / tot
        ok = mean < 1.0 and far < 0.01
        log(f"  {'ok  ' if ok else 'FAIL'} {fn}: средняя разница {mean:.3f} из 255, заметно отличающихся значений {far * 100:.2f} %")
        bad += 0 if ok else 1
    log(f"WIN CHECK: {'OK' if not bad else 'FAIL ' + str(bad)} — снимки exe: {os.path.join(OUT, 'tests', 'shots')}")
    return bad


def main():
    if "--check" in sys.argv:
        raise SystemExit(1 if check() else 0)
    t0 = time.time()
    log("== сборка для Windows")
    bw.ensure_content(False)
    stage()
    export()
    log(f"== готово за {time.time() - t0:.0f} с: {EXE}")


if __name__ == "__main__":
    main()
