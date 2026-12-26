# -*- coding: utf-8 -*-
"""Полная самопроверка Godot частями в нескольких процессах сразу (22.12.2026): те же проверки, что
`selftest.gd -- --test`, но около 6 минут вместо 18.

  python godot/tools/selftest_parallel.py [--jobs 5] [--only core,speech,…] [--no-tr]

Части — `PARTS` из tests/selftest_runner.gd плюс «core» (всё остальное): новая часть попадает сюда сама. Каждой — свой процесс
Godot (без окна и звука), своя папка user:// и TEMP в tests/out/parallel/<часть>/ (настоящее сохранение игрока недосягаемо),
журнал — tests/out/parallel/<часть>.log. Долгие части идут первыми. Дампы перевода складываются в один и сверяются
с pygame (check_tr.py). Выход 0 — все части «GODOT SELFTEST OK» и ошибок скриптов нет.
Папка с проектом во время прогона не должна меняться: части стартуют в разное время.
"""
import json, os, re, subprocess, sys, time

sys.stdout.reconfigure(encoding="utf-8")
GODOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ROOT = os.path.dirname(GODOT_DIR)
OUT = os.path.join(GODOT_DIR, "tests", "out", "parallel")
EXE = os.environ.get("GODOT", r"D:\Godot\Godot_v4.7.2-stable_win64_console.exe")
TIMEOUT = 1500                                  # с на часть
# время частей, с (замер 22.12 при пяти сразу; для порядка: долгие — первыми)
SECS = {"tips": 345, "jobhead": 342, "barty": 140, "toast": 105, "mute": 91, "arrows": 81, "review-1212": 80, "review-1222": 66,
        "phone": 45, "core": 37, "kborder": 30, "sharefit": 10}

def arg(name, default):
    return sys.argv[sys.argv.index(name) + 1] if name in sys.argv else default


def parts():
    t = open(os.path.join(GODOT_DIR, "tests", "selftest_runner.gd"), encoding="utf-8").read()
    m = re.search(r"const PARTS := \[(.*?)\]", t, re.S)
    return ["core"] + re.findall(r'"([^"]+)"', m.group(1))


def main():
    jobs = int(arg("--jobs", "5"))
    names = arg("--only", "").split(",") if "--only" in sys.argv else parts()
    os.makedirs(OUT, exist_ok=True)
    t0 = time.time()
    todo = sorted(names, key=lambda n: -SECS.get(n, 20))
    run, res = {}, {}
    while todo or run:
        while todo and len(run) < jobs:
            n = todo.pop(0)
            env = dict(os.environ)
            for k in ("APPDATA", "LOCALAPPDATA", "TEMP", "TMP"):
                env[k] = os.path.join(OUT, n, k.lower())
                os.makedirs(env[k], exist_ok=True)
            tr = os.path.join(OUT, n, "tr.json")
            if os.path.exists(tr):
                os.remove(tr)                   # дамп прошлого прогона не должен сойти за новый
            log = open(os.path.join(OUT, n + ".log"), "wb")
            run[n] = (subprocess.Popen([EXE, "--headless", "--audio-driver", "Dummy", "--path", GODOT_DIR, "-s",
                "res://tests/selftest.gd", "--", "--test", "--shard", n, "--dump-tr", tr.replace("\\", "/")],
                stdout=log, stderr=subprocess.STDOUT, env=env), time.time(), log)
        for n, (p, t1, log) in list(run.items()):
            late = p.poll() is None and time.time() - t1 > TIMEOUT
            if late:
                p.kill()
            if p.poll() is None:
                continue
            log.close()
            del run[n]
            text = open(os.path.join(OUT, n + ".log"), encoding="utf-8", errors="replace").read()
            bad = [ln for ln in text.splitlines() if ln.startswith("  - ") or "SCRIPT ERROR" in ln or "Parse Error" in ln]
            ok = p.returncode == 0 and "GODOT SELFTEST OK" in text and not bad and not late
            res[n] = ok
            print(f"{'ok  ' if ok else 'FAIL'} {n:14s} {time.time() - t1:4.0f} с" + (" — не уложилась" if late else ""), flush=True)
            for ln in bad[:12]:
                print("      " + ln.strip()[:300], flush=True)
            if not ok and not bad:
                print("      " + " / ".join(text.strip().splitlines()[-3:])[:400], flush=True)
        time.sleep(0.2)
    tr = {}
    for n in names:
        f = os.path.join(OUT, n, "tr.json")
        if os.path.exists(f):
            tr.update(json.load(open(f, encoding="utf-8")))
        else:
            res[n] = False
            print(f"FAIL {n}: нет дампа перевода")
    whole = os.path.join(OUT, "tr_dump.json")
    json.dump(tr, open(whole, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    ok = all(res.values()) and len(res) == len(names)
    if "--no-tr" not in sys.argv:
        c = subprocess.run([sys.executable, "-X", "utf8", os.path.join(GODOT_DIR, "tools", "check_tr.py"), whole], cwd=ROOT,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        print("перевод: " + c.stdout.decode("utf-8", "replace").strip().splitlines()[-1])
        ok = ok and c.returncode == 0
    print(f"{'GODOT SELFTEST OK' if ok else 'GODOT SELFTEST FAILED'} (частями): {sum(res.values())} из {len(names)}, "
          f"{time.time() - t0:.0f} с")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
