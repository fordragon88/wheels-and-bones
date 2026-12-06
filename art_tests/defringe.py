"""Чистка светлой каймы у вырезанных портретов (06.12.2026, по замечанию владельца: «видно, как они вырезаны,
белые пиксели вокруг»).

Откуда кайма: при вырезании фона (qwen_cut.py и т.п.) полупрозрачным пикселям края осталась их исходная краска —
смесь героя со светлым фоном рисунка. На тёмном фоне игры это даёт светло-серую обводку в 1–2 px.

Что делает: у пикселей края (альфа < 250, не дальше BAND px от прозрачного) цвет заменяется цветом соседей,
взвешенных по непрозрачности (чем плотнее сосед, тем больше вес; окно — гауссово, ~2 px), и смешивается со своим
цветом пропорционально собственной плотности: почти прозрачный пиксель берёт цвет соседей целиком, почти плотный —
остаётся собой. Прозрачность (альфа) НЕ меняется — силуэт, тонкие спицы и пряди остаются на месте. Пиксели светлее
не становятся: берётся только то, что темнее/насыщеннее (кайма — это всегда осветление к фону).

    python art_tests/defringe.py                 # отчёт: мерка каймы до и после по всем портретам, ничего не пишет
    python art_tests/defringe.py --apply         # переписать assets/<портрет>.png (исходники — в git)
    python art_tests/defringe.py --sheets DIR    # листы «до / после» (увеличенные края на тёмном фоне) в DIR

Применять ОДИН раз к свежей вырезке: повторный проход снова подтягивает край к соседям (не вредно, но и не нужно).
06.12.2026 применено ко всем портретам из NAMES; исходники до чистки — в git (коммит до этой правки).

Дальше, как после любой правки assets: `python godot/tools/sync_content.py` (копия в godot/content/img).
"""
import glob
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
# портреты героев и наставников; ghost.png (Барти) не трогаем — он полупрозрачный нарочно
NAMES = sorted(os.path.basename(p) for p in glob.glob(os.path.join(ASSETS, "client_*.png"))) + \
    ["martin.png", "master.png", "mentor_necro.png", "mentor_necro_head.png"]
BAND = 6            # обрабатываем край не глубже стольких px от прозрачного
SIGMA = 1.6         # окно соседей
POWER = 3.0         # вес соседа = (альфа/255)^POWER: плотные пиксели решают
OWN = float(os.environ.get("DEFRINGE_OWN", 4.0))   # доля своего цвета = (альфа/255)^OWN: при альфе 150 — 12 %
DARK = (29, 27, 36)


def defringe(im):
    a = np.asarray(im.convert("RGBA")).astype(np.float64)
    rgb, al = a[..., :3], a[..., 3]
    n = al / 255.0
    w = n ** POWER
    den = ndi.gaussian_filter(w, SIGMA, mode="constant")
    near = np.dstack([ndi.gaussian_filter(rgb[..., c] * w, SIGMA, mode="constant") for c in range(3)])
    ok = den > 1e-4
    near = np.where(ok[..., None], near / np.maximum(den, 1e-9)[..., None], rgb)
    band = (al > 0) & (al < 250) & ok & (ndi.distance_transform_edt(al >= 8) <= BAND)
    t = (n ** OWN)[..., None]                             # доля своего цвета
    # остаток фона: пиксель края бесцветный и намного светлее плотных соседей — своего цвета у него нет вовсе,
    # какой бы плотной ни была альфа (вырезка захватила лишний пиксель фона)
    lum, nlum = rgb.mean(axis=2), near.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    t = np.where(((lum > nlum + 40) & (sat < 70))[..., None], 0.0, t)
    mixed = t * rgb + (1 - t) * near
    # кайма — осветление к фону: принимаем замену только там, где она темнее своего цвета
    darker = mixed.mean(axis=2) < rgb.mean(axis=2) - 1.0
    fix = band & darker
    out = rgb.copy()
    out[fix] = mixed[fix]
    res = np.dstack([out, al]).round().clip(0, 255).astype(np.uint8)
    return Image.fromarray(res, "RGBA"), int(fix.sum())


def halo(im):
    """Мерка каймы: доля внешних 2 px, заметно светлее и бесцветнее «нутра» на 4–8 px глубже (как при осмотре)."""
    a = np.asarray(im.convert("RGBA")).astype(np.float32)
    rgb, al = a[..., :3], a[..., 3]
    mask = al > 24
    ring = mask & ~ndi.binary_erosion(mask, iterations=2)
    inner = ndi.binary_erosion(mask, iterations=4) & ~ndi.binary_erosion(mask, iterations=8)
    lum = rgb.mean(axis=2)
    sat = rgb.max(axis=2) - rgb.min(axis=2)
    comp = rgb * (al[..., None] / 255.0) + np.array(DARK, np.float32) * (1 - al[..., None] / 255.0)
    k = 13
    wgt = ndi.uniform_filter(inner.astype(np.float32), k)
    il = ndi.uniform_filter(np.where(inner, lum, 0), k) / np.maximum(wgt, 1e-6)
    have = wgt > 0.02
    bad = ring & have & (lum > il + 45) & (sat < 60) & (lum > 170) & (comp.mean(axis=2) > 110)
    return 100.0 * bad.sum() / max(1, (ring & have).sum()), bad


def on(bg, im):
    return Image.alpha_composite(Image.new("RGBA", im.size, bg + (255,)), im).convert("RGB")


def sheet(name, im, fixed, bad, out_dir, size=110, zoom=4, n=3):
    d = ndi.uniform_filter(bad.astype(np.float32), 48)
    h, w = d.shape
    boxes = []
    for _ in range(n):
        y, x = np.unravel_index(np.argmax(d), d.shape)
        x0, y0 = int(min(max(0, x - size // 2), w - size)), int(min(max(0, y - size // 2), h - size))
        boxes.append((x0, y0, x0 + size, y0 + size))
        d[max(0, y - size):y + size, max(0, x - size):x + size] = 0
    ph = size * zoom
    pw = int(im.size[0] * ph / im.size[1])
    sh = Image.new("RGB", (pw + 12 + n * (size * zoom + 8), 2 * ph + 8), (70, 66, 84))
    for row, src in enumerate((im, fixed)):
        y = row * (ph + 8)
        sh.paste(on(DARK, src.resize((pw, ph), Image.LANCZOS)), (0, y))
        for i, box in enumerate(boxes):
            sh.paste(on(DARK, src).crop(box).resize((size * zoom, size * zoom), Image.NEAREST),
                     (pw + 12 + i * (size * zoom + 8), y))
    p = os.path.join(out_dir, name[:-4] + "_before_after.png")
    sh.save(p)
    return p


def main():
    apply = "--apply" in sys.argv
    out_dir = sys.argv[sys.argv.index("--sheets") + 1] if "--sheets" in sys.argv else ""
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    tot = 0
    for name in NAMES:
        p = os.path.join(ASSETS, name)
        if not os.path.exists(p):
            print(f"  нет файла {name}")
            continue
        src = Image.open(p)
        im = src.convert("RGBA")
        fixed, n = defringe(im)
        h0, bad = halo(im)
        h1, _ = halo(fixed)
        da = np.abs(np.asarray(im)[..., 3].astype(int) - np.asarray(fixed)[..., 3].astype(int)).max()
        print(f"  {name:32} кайма {h0:5.2f} % → {h1:5.2f} %   перекрашено px {n:6d}   альфа изменена: {int(da)}", flush=True)
        tot += n
        if out_dir:
            sheet(name, im, fixed, bad, out_dir)
        if apply and n:
            fixed.save(p, optimize=True)
    print(("ЗАПИСАНО в assets" if apply else "только отчёт (--apply — записать)") + f"; всего перекрашено px: {tot}")


if __name__ == "__main__":
    main()
