"""Рисунок коляски, у которой нет обычного задания (только Гильдия: Pulse 6, Q6 Edge классическая) — после пересъёмки
кадров. У обычных колясок рисунок делает art_from_turntable.py <job_id>; у гильдейских окна коляски нет, их рисунок —
просто картинка для карточек и проезда (с кадрами по месту не сверяется, art_matched не ставится).
Новый кадр 00 кладётся на прежний холст (прежний рисунок берётся из git HEAD):
  — если прежний рисунок был кадром 00 той же модели в том же масштабе — точно на то же место модели (сдвиг = разница
    смещений кадра 00 в index.json × ref), так что неизменные части совпадают пиксель в пиксель;
  — если модель новая (другой центр поворота или масштаб, 26.12.2026 — модели Bob) — низом на низ прежнего рисунка (пол
    на том же месте), серединой на середину по ширине: по разнице смещений у Pulse 6 срезало бы подголовник;
  — иначе (прежний рисунок другого масштаба) — серединой на середину прежнего рисунка.
python art_tests/art_guild.py chair_x.png [--dry <папка>]   (без --dry — запись в assets/)"""
import os, sys, io, json, subprocess
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
A = os.path.join(ROOT, "assets")
art = sys.argv[1]
name = os.path.splitext(art)[0]


def head(path):
    return subprocess.run(["git", "-C", ROOT, "show", "HEAD:" + path], capture_output=True, check=True).stdout


old = Image.open(io.BytesIO(head(f"assets/{art}"))).convert("RGBA")
ys, xs = np.nonzero(np.asarray(old)[..., 3] > 6)
ox, oy, ow, oh = int(xs.min()), int(ys.min()), int(xs.max() - xs.min() + 1), int(ys.max() - ys.min() + 1)
old_frame = Image.open(io.BytesIO(head(f"assets/turntable/{name}_00.a.png")))
idx_old = json.loads(head("assets/turntable/index.json")).get(art) or json.loads(head("assets/turntable/index_folk.json"))[art]
idx_new = None
for n in ("index.json", "index_folk.json"):
    d = json.load(open(os.path.join(A, "turntable", n), encoding="utf-8"))
    if art in d:
        idx_new = d[art]
frame = Image.open(os.path.join(A, "turntable", name + "_00.jpg")).convert("RGBA")
frame.putalpha(Image.open(os.path.join(A, "turntable", name + "_00.a.png")).getchannel("A"))
same = abs(idx_new["ref"] - idx_old["ref"]) < 1e-3 and all(abs(a - b) < 1 for a, b in zip(idx_new["pivot"], idx_old["pivot"]))
if not same:
    x, y = round(ox + ow / 2 - frame.width / 2), oy + oh - frame.height
    how = "низом на низ прежнего рисунка (модель новая)"
elif (ow, oh) == old_frame.size:
    ref = idx_new["ref"]
    x = ox + round((idx_new["offsets"][0][0] - idx_old["offsets"][0][0]) * ref)
    y = oy + round((idx_new["offsets"][0][1] - idx_old["offsets"][0][1]) * ref)
    how = "по месту модели (прежний рисунок — кадр 00 того же масштаба)"
else:
    x, y = round(ox + ow / 2 - frame.width / 2), round(oy + oh / 2 - frame.height / 2)
    how = "серединой на середину (прежний рисунок другого масштаба)"
canvas = Image.new("RGBA", old.size, (0, 0, 0, 0))
canvas.alpha_composite(frame, (x, y))
over = (max(0, -x), max(0, -y), max(0, x + frame.width - old.width), max(0, y + frame.height - old.height))
assert not any(over), f"{art}: рисунок не помещается на холст, за краем (л, в, п, н): {over}"
if "--dry" in sys.argv:
    out = sys.argv[sys.argv.index("--dry") + 1]
    os.makedirs(out, exist_ok=True)
    canvas.save(os.path.join(out, art), optimize=True)
else:
    canvas.save(os.path.join(A, art), optimize=True)
print(f"{art}: холст {old.size[0]}×{old.size[1]}; прежний рисунок {ow}×{oh} в ({ox}, {oy}); новый кадр "
      f"{frame.width}×{frame.height} в ({x}, {y}) — {how}; за краем (л, в, п, н): {over}")
