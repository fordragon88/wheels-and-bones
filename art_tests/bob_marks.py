"""Кружки деталей на всех 36 кадрах поворота: место, на которое показывает кружок, должно лежать на коляске, а не в воздухе.
Считает так же, как игра (godot/ui/chair_view.gd, spots): из нескольких точек детали берётся та, что ниже на экране.
Кадры и точки — assets/turntable (index.json, index_folk.json), ручные поправки — PART_CENTER_FIX из game.py.
python art_tests/bob_marks.py [chair_cross6.png …] [--sheet <папка>] [--limit 8]
--limit — сколько пикселей кадра (окно 1018x720) точке можно не дотянуть до коляски; --sheet — картинки с точками."""
import ast, glob, json, math, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
TT = os.path.join(ROOT, "assets", "turntable")
JOBS = os.path.join(ROOT, "godot", "content", "data")


def center_fix():
    t = open(os.path.join(ROOT, "game.py"), encoding="utf-8").read()
    m = re.search(r"^PART_CENTER_FIX = (\{.*?\})[ \t]*(?:#.*)?$", t, flags=re.M | re.S)
    return ast.literal_eval(m.group(1)) if m else {}


def used_parts():
    """Рисунок коляски -> детали, на которые игра показывает в заданиях и в технических заданиях Гильдии."""
    out = {}

    def walk(o, bag):
        if isinstance(o, dict):
            for k, v in o.items():
                if k == "inspect" and isinstance(v, dict):
                    bag.update(v)
                elif k in ("part", "parts") and v:
                    bag.update([v] if isinstance(v, str) else [p for p in v if isinstance(p, str)])
                walk(v, bag)
        elif isinstance(o, list):
            for v in o:
                walk(v, bag)

    for p in glob.glob(os.path.join(JOBS, "jobs", "*.json")) + glob.glob(os.path.join(JOBS, "tech", "*.json")):
        d = json.load(open(p, encoding="utf-8"))
        if isinstance(d, dict) and d.get("chair_art"):
            walk(d, out.setdefault(d["chair_art"], set()))
    return out


def place(cs, yaw, pitch, pivot):
    """Точка детали на кадре в единицах модели от центра поворота: самая нижняя на экране."""
    cy, sy, cp, sp = math.cos(yaw), math.sin(yaw), math.cos(pitch), math.sin(pitch)
    best = None
    for c in cs:
        x, y, z = (c[i] - pivot[i] for i in range(3))
        X, Z = x * cy + z * sy, -x * sy + z * cy
        Y, Z2 = y * cp - Z * sp, y * sp + Z * cp
        k = 2600.0 / (2600.0 - Z2)
        if best is None or -Y * k > best[1]:
            best = (X * k, -Y * k)
    return best


def main():
    a = sys.argv[1:]
    opt = lambda k, v: a[a.index(k) + 1] if k in a else v
    sheet, limit = opt("--sheet", ""), float(opt("--limit", 8))
    idx = {}
    for n in ("index.json", "index_folk.json"):
        idx.update(json.load(open(os.path.join(TT, n), encoding="utf-8")))
    arts = [x for x in a if x.startswith("chair_")] or list(idx)
    fix, used, bad = center_fix(), used_parts(), 0
    for art in arts:
        e = idx[art]
        cen = {**e["centers"], **fix.get(art, {})}
        s, worst, tiles = e["ref"], {}, []
        for i in range(e["n"]):
            al = Image.open(os.path.join(TT, f"{art[:-4]}_{i:02d}.a.png")).convert("RGBA").getchannel("A")
            on = np.asarray(al) > 40
            pad = np.pad(on, 80)
            far = distance_transform_edt(~pad)
            off = e["offsets"][i]
            yaw = e["yaw0"] + i * 2 * math.pi / e["n"]
            pts = {}
            for p, cs in cen.items():
                q = place(cs, yaw, e["pitch"], e["pivot"])
                u, v = (q[0] - off[0]) * s, (q[1] - off[1]) * s
                pts[p] = (u, v)
                r, c = int(np.clip(round(v) + 80, 0, pad.shape[0] - 1)), int(np.clip(round(u) + 80, 0, pad.shape[1] - 1))
                out = math.hypot(min(0, u + 79) + max(0, u - on.shape[1] - 79), min(0, v + 79) + max(0, v - on.shape[0] - 79))
                g = float(far[r, c]) + out
                if g > worst.get(p, (0, 0))[0]:
                    worst[p] = (g, i)
            if sheet and i % 6 == 0:
                im = Image.new("RGB", al.size, (60, 64, 74))
                im.paste(Image.open(os.path.join(TT, f"{art[:-4]}_{i:02d}.jpg")).convert("RGB"), (0, 0), al)
                d = ImageDraw.Draw(im)
                for p, (u, v) in pts.items():
                    if p in used.get(art, ()):
                        d.ellipse((u - 6, v - 6, u + 6, v + 6), fill=(255, 200, 40), outline=(0, 0, 0), width=2)
                        d.text((u + 9, v - 7), p, fill=(255, 240, 180), stroke_width=2, stroke_fill=(0, 0, 0))
                tiles.append(im)
        out = {p: w for p, w in worst.items() if w[0] > limit}
        need = {p: w for p, w in out.items() if p in used.get(art, ())}
        bad += len(need)
        show = lambda q: ", ".join(f"{p} {w[0]:.0f} (кадр {w[1]})" for p, w in sorted(q.items(), key=lambda t: -t[1][0]))
        print(f"{art:20} деталей {len(cen):2}, в заданиях {len(used.get(art, ())):2}  " +
              ("МИМО: " + show(need) if need else "все на коляске") +
              ("; не из заданий: " + show({p: w for p, w in out.items() if p not in need}) if len(out) > len(need) else ""), flush=True)
        if sheet:
            os.makedirs(sheet, exist_ok=True)
            W, H = max(t.width for t in tiles), max(t.height for t in tiles)
            S = Image.new("RGB", (W * 3, H * 2), (24, 26, 32))
            for k, t in enumerate(tiles):
                S.paste(t, (k % 3 * W + (W - t.width) // 2, k // 3 * H + (H - t.height) // 2))
            S.save(os.path.join(sheet, art[:-4] + ".jpg"), quality=88)
    print("КРУЖКИ OK" if not bad else f"МИМО КОЛЯСКИ: {bad}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
