"""Кадры поворота колясок из моделей Bob -> assets/turntable/: <коляска>_NN.jpg (цвет) + <коляска>_NN.a.png (белая маска
прозрачности), запись в index.json / index_folk.json. Замена blender_frames.py для колясок, собранных заново по
фотографиям (26.12.2026): модели и сырые кадры лежат вне git, в art_tests/bob_chairs основной папки.
Сырые кадры (RGBA, окно 1018x720, можно крупнее) и <модель>.json (масштаб, центр, углы) делает bob_chairs/game_view.py,
точки деталей — bob_chairs/<модель>/centers.json (мм: x вперёд, y вверх, z вправо; ось больших колёс — x = 0).
python art_tests/bob_frames.py <chair_cross6.png,…|all> [--from <папка bob_chairs>] [--raw _turn] [--draft]
Одинаковых кадров быть не должно (забытая заготовка) — с --draft можно: примерка раскладки до съёмки.
Коляски, которой в игре ещё не было, рисунка нет — кладётся первый кадр: по нему задание включается, а потом
art_from_turntable.py ставит рисунок на место.
После: art_from_turntable.py <задание> (или art_guild.py), godot/tools/sync_content.py, asset_check.py, bob_marks.py."""
import glob, hashlib, json, os, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)
TT = os.path.join(ROOT, "assets", "turntable")
BOB = "D:/wheels_and_bones/art_tests/bob_chairs"
# рисунок коляски в игре -> папка модели
MODEL = {"chair_basic.png": "inv9000", "chair_troll.png": "xdt", "chair_elf.png": "ego", "chair_dwarf.png": "quickie2",
         "chair_fairy.png": "exelle", "chair_orc.png": "noir", "chair_edge4.png": "edge4", "chair_trident.png": "trident",
         "chair_m3.png": "m3", "chair_aeroz.png": "aeroz", "chair_cross6.png": "cross6", "chair_iris.png": "iris",
         "chair_focuscr.png": "focuscr", "chair_whillc2.png": "whill", "chair_f5.png": "f5", "chair_pulse6.png": "pulse6",
         "chair_q6edge.png": "q6edge", "chair_q6edge2.png": "q6edge2", "chair_edge4b.png": "edge4b",
         "chair_yaga.png": "d100", "chair_rusalka.png": "x3", "chair_leshy.png": "x8", "chair_ra.png": "nitrum",
         "chair_gorynych.png": "jazzy614",
         # новогодние герои (26.12.2026)
         "chair_victory.png": "victory", "chair_ski.png": "ski", "chair_levo.png": "levo", "chair_apex.png": "apex",
         "chair_bounder.png": "bounder",
         # тридцатая модель — Кощей (26.12.2026)
         "chair_allcourt.png": "allcourt"}


def need(art, idx):
    """Детали, у которых обязана быть точка: что уже есть в индексе, а у новой коляски — детали её заданий."""
    for x in idx.values():
        if art in x:
            return set(x[art]["centers"])
    out = set()
    for f in glob.glob(os.path.join(ROOT, "assets", "data", "jobs", "*.json")):
        j = json.load(open(f, encoding="utf-8"))
        if j.get("chair_art") == art:
            out.update(j.get("parts", []), *[v.get("parts", []) for v in j.get("variants", [])])
    assert out, f"{art}: нет ни в индексе кадров, ни в заданиях"
    return out


def shrink(im, size):
    """Уменьшение с умножением цвета на прозрачность: иначе на контуре остаётся тёмная кайма от пустых пикселей."""
    im = im.convert("RGBA")
    if im.size == size:
        return im
    a = np.asarray(im).astype(np.float32)
    a[..., :3] *= a[..., 3:] / 255.0
    ch = [np.asarray(Image.fromarray(a[..., k]).resize(size, Image.LANCZOS)) for k in range(4)]
    al = np.clip(ch[3], 0, 255)
    rgb = np.stack([np.where(al > 0.5, c * 255.0 / np.maximum(al, 0.5), 0) for c in ch[:3]], -1)
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), al]).round().astype(np.uint8), "RGBA")


def cut(im, W, H, s):
    """Кадр окна W x H -> обрезка по непустому и её смещение от центра поворота в единицах модели."""
    im = shrink(im, (W, H))
    ys, xs = np.nonzero(np.asarray(im.getchannel("A")) > 6)
    bb = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
    return im.crop(bb), [round((bb[0] - W / 2) / s, 2), round((bb[1] - H * 0.54) / s, 2)], bb


def entry(d, offsets, centers, old=None):
    e = dict(old or {})
    e.update(n=len(d["yaws"]), yaw0=d["yaws"][0], pitch=d["pitch"], z0=round(d["z0"], 5), ref=round(d["s"], 5),
             offsets=offsets, pivot=[round(float(c), 2) for c in d["pivot"]], fmt="jpg",
             centers={p: [[round(float(v), 1) for v in c] for c in cs] for p, cs in centers.items()})
    return e


def main():
    from build_web import _bleed
    a = sys.argv[1:]
    opt = lambda k, v: a[a.index(k) + 1] if k in a else v
    bob, raw = opt("--from", BOB), opt("--raw", "_turn")
    arts = list(MODEL) if a[0] == "all" else a[0].split(",")
    idx = {n: json.load(open(os.path.join(TT, n), encoding="utf-8")) for n in ("index.json", "index_folk.json")}
    for art in arts:                                   # сначала проверка всего списка: наполовину коляски не меняем
        m, d = MODEL[art], os.path.join(bob, MODEL[art], raw)
        lost = [i for i in range(36) if not os.path.exists(os.path.join(d, f"{m}_{i:02d}.png"))]
        assert not lost, f"{art}: нет кадров {lost}"
        less = need(art, idx) - set(json.load(open(os.path.join(bob, m, "centers.json"), encoding="utf-8")))
        assert not less, f"{art}: не хватает точек деталей {sorted(less)}"
        if "--draft" not in a:
            same = {}
            for i in range(36):
                same.setdefault(hashlib.md5(open(os.path.join(d, f"{m}_{i:02d}.png"), "rb").read()).hexdigest(), []).append(i)
            same = [v for v in same.values() if len(v) > 1]
            assert not same, f"{art}: одинаковые кадры {same}"
    total = 0
    for art in arts:
        name, m = os.path.splitext(art)[0], MODEL[art]
        folder = os.path.join(bob, m, raw)
        d = json.load(open(os.path.join(folder, m + ".json"), encoding="utf-8"))
        art_there = os.path.exists(os.path.join(ROOT, "assets", art))

        def one(i):
            im, off, bb = cut(Image.open(os.path.join(folder, f"{m}_{i:02d}.png")), d["W"], d["H"], d["s"])
            assert bb[0] > 0 and bb[1] > 0 and bb[2] < d["W"] and bb[3] < d["H"], f"{art}: кадр {i} упирается в край {bb}"
            base = os.path.join(TT, f"{name}_{i:02d}")
            _bleed(im).save(base + ".jpg", "JPEG", quality=90, optimize=True, progressive=True)
            mask = Image.new("RGBA", im.size, (255, 255, 255, 0))
            mask.putalpha(im.getchannel("A"))
            mask.save(base + ".a.png", "PNG", optimize=True)
            if i == 0 and not art_there:
                im.save(os.path.join(ROOT, "assets", art))
                print(f"{art}: рисунка не было, положен кадр 0 — дальше art_from_turntable.py")
            return off, os.path.getsize(base + ".jpg") + os.path.getsize(base + ".a.png")

        with ThreadPoolExecutor(4) as ex:              # сжатие картинок идёт вне GIL: в 2-3 раза быстрее
            done = list(ex.map(one, range(len(d["yaws"]))))
        offsets = [o for o, _ in done]
        total += sum(n for _, n in done)
        which = next((n for n, x in idx.items() if art in x), "index_folk.json")
        centers = json.load(open(os.path.join(bob, m, "centers.json"), encoding="utf-8"))
        idx[which][art] = entry(d, offsets, centers, idx[which].get(art))
        print(f"{name} <- {m}: {len(offsets)} кадров, точек {len(centers)}", flush=True)
    for n, x in idx.items():
        with open(os.path.join(TT, n), "w", encoding="utf-8") as f:
            json.dump(x, f, separators=(",", ":"))
    print(f"готово, {total / 1e6:.1f} МБ")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
