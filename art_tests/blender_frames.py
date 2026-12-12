"""Кадры поворота колясок через Blender (мягкий свет, плавный цвет, сглаживание) -> assets/turntable/:
<коляска>_NN.jpg (цвет) + <коляска>_NN.a.png (белая маска прозрачности), запись в index.json / index_folk.json
(fmt="jpg", смещения кадров; центр, масштаб и центры деталей — как у build_turntables.py, кружки на месте).
python art_tests/blender_frames.py [chair_f5.png,…]   (без списка — все коляски, у которых есть кадры)
Нужен Blender: tools/blender-4.2.23-windows-x64 (portable, вне git)."""
import os, sys, json, glob, subprocess
from PIL import Image
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, ".."))
sys.path.insert(0, ROOT)
from build_web import _bleed

BLENDER = os.path.join(ROOT, "tools", "blender-4.2.23-windows-x64", "blender.exe")
TT = os.path.join(ROOT, "assets", "turntable")
RIN, ROUT = os.path.join(ROOT, "tools", "render_in"), os.path.join(ROOT, "tools", "render_out")
idx_files = {n: json.load(open(os.path.join(TT, n), encoding="utf-8")) for n in ("index.json", "index_folk.json")
             if os.path.exists(os.path.join(TT, n))}
arts = sys.argv[1].split(",") if len(sys.argv) > 1 else [a for d in idx_files.values() for a in d]
subprocess.run([sys.executable, os.path.join(HERE, "blender_export.py"), ",".join(arts)], check=True, cwd=ROOT)
# коляски с оригинальной моделью (Meshy и т.п.): кадры — с исходного GLB (art_tests/gen3d/<ключ>_xform.json)
from attach_glb import ROHO_XDT                         # подушка ROHO на сиденье XDT (Бомм) — пристёгнутый GLB
GLB = {"chair_m3.png": dict(key="m3", recolor=[0, 275, 28]),            # красный -> фиолетовый
       "chair_edge4.png": dict(key="edge4", recolor=[228, 2, 32]),       # синий -> красный
       "chair_edge4b.png": dict(key="edge4b"),   # Edge 4 с опущенным сиденьем (Бренна, батареи); Meshy уже чёрно-красная
       "chair_f5.png": dict(key="f5m", recolor=[175, -1, 30]),           # бирюзовый -> графит
       "chair_trident.png": dict(key="trident"), "chair_pulse6.png": dict(key="pulse6",   # розовый «паучок» на затылке подголовника — нарисован в ТЕКСТУРЕ Meshy
           paint=[dict(x=[-285, -230], y=[1092, 1165], z=[-58, 30], col=(0.04, 0.04, 0.045), rough=1.0)]),   # (сетка там чистая) — закрасить
       "chair_gorynych.png": dict(key="jazzy"), "chair_whillc2.png": dict(key="whill"),
       "chair_yaga.png": dict(key="d100", spokes=[dict(side=1, c=(-214.4, 305.3), hc=(-215, 306), zp=316, fl=3,
               cut_r=(0, 244), cut_z=(292, 332), rh=12, rr=6, n=28, col=(0.72, 0.72, 0.75), hz=319, hub_cut=27,
               flange_cross=0.449, trim=(311, 325, 4), keep_deg=([233, 239], [320, 327], [346, 353], [278, 282]),
               rim=(250, 254, 257, 254, 256, 257, 254, 257, 258, 258, 258, 256, 255, 255, 257, 259, 262, 263, 263, 262,
               261, 261, 257, 255)), dict(side=-1, c=(-213.2, 308.6), hc=(-215, 306), zp=316, fl=3, cut_r=(0, 244),
               cut_z=(292, 332), rh=12, rr=6, n=28, col=(0.72, 0.72, 0.75), hz=319, hub_cut=27, flange_cross=0.449,
               trim=(311, 325, 4), keep_deg=([233, 239], [320, 327], [346, 353], [278, 282]), rim=(250, 251, 254, 251,
               253, 254, 251, 255, 257, 256, 257, 257, 256, 257, 259, 262, 265, 268, 267, 265, 264, 263, 257, 254))]),
               "chair_rusalka.png": dict(key="x3", spokes=[dict(side=1, c=(-121.3, 323.3), hc=(-124, 321), zp=255,
               fl=20, cut_r=(0, 264), cut_z=(240, 279), rh=14, rr=6, n=18, col=(0.12, 0.12, 0.13), hz=262, hub_cut=29,
               flange_cross=0, trim=(249, 263, 4), keep_deg=([5, 22], [76, 81], [137, 143], [193, 201], [251, 261],
               [315, 324]), rim=(272, 277, 269, 272, 273, 278, 276, 278, 279, 281, 282, 279, 277, 286, 273, 272, 271,
               273), phase_deg=1.9), dict(side=-1, c=(-121.1, 323.3), hc=(-124, 321), zp=255, fl=20, cut_r=(0, 264),
               cut_z=(240, 279), rh=14, rr=6, n=18, col=(0.12, 0.12, 0.13), hz=262, hub_cut=29, flange_cross=0,
               trim=(249, 263, 4), keep_deg=([5, 22], [76, 81], [137, 143], [193, 201], [251, 261], [315, 324]),
               rim=(272, 277, 269, 272, 273, 278, 276, 278, 279, 281, 282, 279, 277, 280, 273, 272, 271, 273),
               phase_deg=-1)]),
       "chair_ra.png": dict(key="nitrum", spokes=[dict(side=1, c=(-106.7, 328.4), hc=(-106.7, 328.4), zp=255, fl=10,
               cut_r=(113, 264), cut_z=(240, 268), rh=100, rr=7, n=24, cross=0, col=(0.62, 0.62, 0.66), hz=252,
               flange_cross=0.524, trim=(246, 261, 5), keep_deg=([0, 3], [14, 26], [38, 44], [65, 78], [112, 120],
               [143, 150], [162, 168], [173, 180], [228, 236], [248, 257], [291, 300], [304, 308], [329, 333], [341,
               348]), rim=(303, 304, 301, 300, 295, 292, 289, 292, 294, 297, 298, 301, 304, 302, 297, 292, 288, 283,
               282, 283, 285, 291, 296, 299), phase_deg=-4.6), dict(side=-1, c=(-108.1, 328.6), hc=(-108.1, 328.6),
               zp=255, fl=10, cut_r=(113, 264), cut_z=(240, 268), rh=100, rr=7, n=24, cross=0, col=(0.62, 0.62, 0.66),
               hz=252, flange_cross=0.524, trim=(246, 261, 5), keep_deg=([0, 3], [14, 26], [38, 44], [65, 78], [112,
               120], [143, 150], [162, 168], [173, 180], [228, 236], [248, 257], [291, 300], [304, 308], [329, 333],
               [341, 348]), rim=(304, 305, 301, 300, 295, 290, 289, 290, 293, 295, 297, 300, 302, 299, 295, 290, 285,
               282, 280, 284, 287, 293, 297, 301), phase_deg=-0.3)], hubs=[dict(c=(-106.7, 328.4, 257.5), r=115, w=60),
               dict(c=(-108.1, 328.6, -257.5), r=115, w=60)]),   # ступицы Alber e-motion
       "chair_basic.png": dict(key="inv9000", matte=dict(soft=0.35)),   # блеск мягче (21.11)
       "chair_troll.png": dict(key="inv9000xdt", matte=dict(soft=0.35), attach=[ROHO_XDT]),   # + подушка ROHO
       "chair_fairy.png": dict(key="exelle", recolor=[72, 330, 30, 0.5],   # салатовый -> пастельный розовый
           move=[dict(x=[-428, -392], y=[18, 52], az=[17, 50], delete=True),         # поперечина колёсика
                 dict(x=[-470, -362], y=[-8, 96], az=[50, 115], d=[0, 0, -47])],   # колесо — вплотную к трубе
           # антиопрокидыватель — родной Meshy, один по центру (решение владельца 23.10; у настоящей Exelle Junior их
           # бывает и пара). Пара по бокам: move=[dict(x=[-180, 30], y=[100, 262], az=[0, 45], delete=True),
           #   dict(x=[-230, -125], y=[235, 310], az=[0, 45], delete=True)], clones=[dict(x=[-460, -185], y=[0, 245],
           #   az=[0, 100], copies=[dict(d=(78, 0, 128)), dict(mirror=True, d=(78, 0, -128))])]
           spokes=[dict(side=1, c=(-92.7, 294.0), hc=(-98.1, 292.0), zp=186, fl=9, cut_r=(0, 232), cut_z=(183, 213),
                   rh=11, rr=5, n=24, col=(0.72, 0.72, 0.75), hz=185, hub_cut=23, flange_cross=0.524, trim=(178, 196,
                   3), keep_deg=([42, 50], [161, 168], [191, 198], [275, 281], [296, 302], [317, 324], [336, 346]),
                   rim=(254, 253, 252, 252, 252, 253, 255, 257, 259, 259, 259, 258, 257, 256, 255, 254, 253, 253, 253,
                   251, 249, 250, 251, 253), phase_deg=-2.25), dict(side=-1, c=(-93.2, 295.0), hc=(-97.4, 292.9),
                   zp=186, fl=9, cut_r=(0, 232), cut_z=(183, 213), rh=11, rr=5, n=24, col=(0.72, 0.72, 0.75), hz=185,
                   hub_cut=23, flange_cross=0.524, trim=(178, 196, 3), keep_deg=([42, 50], [161, 168], [191, 198],
                   [275, 281], [296, 302], [317, 324], [336, 346]), rim=(254, 254, 252, 252, 251, 252, 254, 256, 258,
                   258, 258, 257, 257, 256, 255, 254, 254, 254, 254, 252, 250, 251, 252, 254), phase_deg=-5.25)]),
       "chair_aeroz.png": dict(key="aeroz", antitips=[dict(p0=(-235, 245, s * 172), p1=(-470, 58, s * 172), r=10, wheel=(24, 18)) for s in (1, -1)],   # в модели Meshy их нет
           spokes=[dict(side=1, c=(-205.9, 295.9), hc=(-202, 292), zp=246, fl=23, cut_r=(0, 228), cut_z=(212, 295),
                   rh=12, rr=6, n=30, col=(0.72, 0.72, 0.75), hz=251, hub_cut=33, flange_cross=0.524, trim=(236, 254,
                   3), keep_deg=([291, 298, 241], [242, 249, 242]), rim=(257, 258, 257, 258, 258, 256, 252, 252, 250,
                   247, 244, 242, 241, 241, 243, 246, 250, 253, 256, 260, 261, 261, 257, 258), phase_deg=-1.75),
                   dict(side=-1, c=(-204.6, 302.1), hc=(-202, 292), zp=246, fl=23, cut_r=(0, 228), cut_z=(212, 295),
                   rh=12, rr=6, n=30, col=(0.72, 0.72, 0.75), hz=251, hub_cut=33, flange_cross=0.524, trim=(236, 254,
                   3), keep_deg=([291, 298, 241], [242, 249, 242]), rim=(256, 255, 254, 253, 252, 249, 245, 246, 245,
                   244, 243, 242, 242, 244, 247, 250, 255, 260, 261, 265, 265, 263, 260, 258), phase_deg=5)],
                   move=[dict(x=(270, 314), y=(96, 119), z=(-219, -198), delete=True), dict(x=(282, 317), y=(66, 105),
                   z=(-264, -253), delete=True), dict(x=(303, 318), y=(116, 127), z=(-222, -198), delete=True)],
                   tubes=[dict(p0=(256, 46, -214), p1=(263, 85, -214), r=6.6, col=(0.008, 0.008, 0.009)), dict(p0=(262,
                   80, -214), p1=(285, 125, -215), r=7.5, col=(0.008, 0.008, 0.009)), dict(p0=(256, 48, -240), p1=(256,
                   48, -206), r=6.8, col=(0.018, 0.018, 0.02))]),
       "chair_cross6.png": dict(key="cross6", spokes=[dict(side=1, c=(-146.5, 322.2), hc=(-166, 325), zp=291, fl=11,
               cut_r=(0, 255), cut_z=(262, 318), rh=13, rr=6, n=30, col=(0.72, 0.72, 0.75), hz=293, hub_cut=29,
               flange_cross=0.5, trim=(279, 290, 3), keep_deg=([188, 194, 264], [200, 204, 265], [211, 217, 264]),
               rim=(276, 274, 275, 272, 273, 274, 275, 275, 274, 274, 275, 276, 277, 276, 278, 276, 275, 273, 271, 271,
               274, 273, 274, 276), phase_deg=-1), dict(side=-1, c=(-147.1, 322.9), hc=(-166, 325), zp=291, fl=11,
               cut_r=(0, 255), cut_z=(262, 318), rh=13, rr=6, n=30, col=(0.72, 0.72, 0.75), hz=293, hub_cut=29,
               flange_cross=0.5, trim=(279, 290, 3), keep_deg=([188, 194, 264], [200, 204, 265], [211, 217, 264]),
               rim=(277, 274, 274, 273, 274, 274, 275, 273, 273, 273, 273, 275, 276, 276, 277, 276, 275, 273, 273, 271,
               274, 274, 275, 276), phase_deg=0.7)]),
       # Progeo Noir: Meshy пометил всё колесо, вместе с резиной, гладким металлом — шины блестели «как в масле»,
       # обод и обруч — зеркалом. Шины матовые (dark), металл сатиновый (soft=0.5) — вариант «Д», выбор владельца 21.11
       "chair_orc.png": dict(key="noir", matte=dict(soft=0.5, dark=dict(r=0.72, lo=0.10, hi=0.32, metal=0.9)),
               spokes=[dict(side=1, c=(-101, 356), hc=(-100, 357), zp=274, fl=25, cut_r=(0, 275), cut_z=(250, 332),
               rh=15, rr=6, n=18, col=(0.72, 0.72, 0.75), hz=284, hub_cut=26, flange_cross=0, trim=(265, 295, 4),
               keep_deg=([29, 37, 286], [332, 338, 285], [172, 180], [209, 216]), rim=(301, 302, 303, 304, 303, 304,
               304, 304, 304, 303, 302, 304, 307, 306, 306, 304, 301, 303, 303, 303, 303, 303, 301, 301), phase_deg=3),
               dict(side=-1, c=(-101, 356), hc=(-100, 357), zp=274, fl=25, cut_r=(0, 275), cut_z=(250, 332), rh=15,
               rr=6, n=18, col=(0.72, 0.72, 0.75), hz=284, hub_cut=26, flange_cross=0, trim=(265, 295, 4),
               keep_deg=([29, 37, 286], [332, 338, 285], [172, 180], [209, 216]), rim=(301, 302, 304, 304, 303, 304,
               304, 304, 304, 303, 303, 304, 306, 306, 306, 304, 300, 302, 303, 303, 303, 303, 302, 301),
               phase_deg=3.5)]),
       "chair_elf.png": dict(key="ego", spokes=[dict(side=1, c=(-133.6, 327.9), hc=(-128.1, 327.1), zp=291, fl=20,
               cut_r=(34, 260), cut_z=(258, 342), rh=9, rr=6, n=24, col=(0.72, 0.72, 0.75), hz=292, flange_cross=0.524,
               trim=(280, 299, 5), keep_deg=([207, 219], [310, 318]), rim=(290, 291, 290, 288, 286, 287, 289, 291, 292,
               289, 292, 293, 293, 291, 290, 289, 287, 285, 283, 282, 282, 286, 288, 289), phase_deg=6.2),
               dict(side=-1, c=(-137.3, 328.0), hc=(-133.7, 327.1), zp=286, fl=20, cut_r=(34, 260), cut_z=(258, 342),
               rh=9, rr=6, n=24, col=(0.72, 0.72, 0.75), hz=292, flange_cross=0.524, trim=(277, 294, 5),
               keep_deg=([229, 236], [347, 360]), rim=(290, 293, 292, 291, 287, 288, 288, 290, 291, 288, 291, 290, 290,
               288, 289, 289, 286, 285, 283, 283, 286, 288, 290, 291), phase_deg=-2)]),
       "chair_q6edge.png": dict(key="q6c",   # классическая Q6 Edge (жёлтая); пульт у Meshy висел в 4 см перед подлокотником —
           move=[dict(x=[-495, -408], y=[425, 565], z=[180, 380], delete=True),   # висящие провода и ремешок сзади (сторона пульта)
                 dict(x=[-375, -280], y=[365, 462], z=[200, 320], delete=True),   # болтающийся зажим под сиденьем
                 dict(x=[-470, -395], y=[340, 478], z=[-60, 185], delete=True),   # провод дугой сзади, от базы к сиденью
                 dict(x=[-300, -20], y=[545, 632], z=[318, 352], delete=True),    # провисший провод под подлокотником
                 dict(x=[-80, -3], y=[612, 653], z=[316, 330], delete=True),      # его обрывки (отдельные куски)
                 dict(x=[-326, -233], y=[551, 567], z=[283, 320], delete=True),
                 dict(x=[-486, -470], y=[451, 461], z=[127, 137], delete=True),
                 dict(x=[-412, -385], y=[505, 560], z=[268, 292], delete=True),   # провод между стойкой спинки и
                 dict(x=[-395, -362], y=[560, 622], z=[268, 292], delete=True),   # стойкой подлокотника (по диагонали)
                 dict(x=[-560, -395], y=[220, 345], z=[-80, 40], seed=(-463, 267, -31), delete=True),  # петля жгута у
                                                                                   # разъёма сзади на базе (кожух цел)
                 dict(x=[72, 101], y=[660, 752], z=[262, 358], delete=True),   # круглый фланец между подлокотником и пультом
                 dict(x=[101, 300], y=[655, 800], z=[255, 380], rot=(0, 0), pivot=(80, 700, 315), d=(-66, 4, 0)),  # вплотную
                 dict(x=[88, 160], y=[598, 655], z=[280, 340], rot=(0, 0), pivot=(80, 700, 315), d=(-66, 4, 0))],  # (низ пульта)
           tubes=[dict(p0=(-110, 674, 312), p1=(110, 666, 312), r=12, col=(0.32, 0.33, 0.35)),   # кронштейн под подушкой
                  dict(p0=(-110, 674, 286), p1=(-110, 674, 338), r=9, col=(0.32, 0.33, 0.35)),   # хомут сзади
                  dict(p0=(20, 671, 286), p1=(20, 671, 338), r=9, col=(0.32, 0.33, 0.35))]),     # хомут спереди
       "chair_q6edge2.png": dict(key="q6m",  # Q6 Edge 2.0 (синяя) — Бренна, «Замена пары батарей» (24.10); по фото _raw/q6edge2:
           move=[dict(x=[165, 410], y=[636, 775], z=[100, 300], rot=(11, -15), pivot=(205, 668, 200), d=(-40, 0, 0)),  # пульт: ровно,
                 #   вплотную к подушке подлокотника (у Meshy задран на 15°, развёрнут на 11°, отнесён вперёд)
                 dict(x=[285, 520], y=[40, 80], z=[-180, 125], d=(0, 35, 0))],   # две площадки подножек лежали на полу — на ~9 см
           tubes=[dict(p0=(232, 616, 232), p1=(232, 656, 214), r=10, col=(0.18, 0.18, 0.2)),   # стояк с кронштейна под пульт
                  dict(p0=(270, 200, 30), p1=(322, 105, 30), r=14, col=(0.1, 0.1, 0.11)),      # центральная стойка подножек
                  dict(p0=(326, 100, -165), p1=(326, 100, 115), r=9, col=(0.1, 0.1, 0.11))]),  # поперечина под площадками
       "chair_dwarf.png": dict(key="q2"),   # Quickie 2 (оборотень Вольф)
       "chair_focuscr.png": dict(key="fcr"),
       "chair_leshy.png": dict(key="x8", recolor=[28, 4, 26])}           # оранжевый -> красный                               # цвета Meshy (тёмно-синяя рама, как на фото)
total = 0
for art in arts:
    name = os.path.splitext(art)[0]
    src = os.path.join(RIN, name + ".json")
    if not os.path.exists(src):
        print("нет модели:", art)
        continue
    if art in GLB:
        spec = json.load(open(src, encoding="utf-8"))
        xf = json.load(open(os.path.join(HERE, "gen3d", GLB[art]["key"] + "_xform.json"), encoding="utf-8"))
        spec.update(glb=xf["src"], glb_matrix=xf["matrix"], recolor=GLB[art].get("recolor"), hubs=GLB[art].get("hubs"),
                    spokes=GLB[art].get("spokes"), move=GLB[art].get("move"), antitips=GLB[art].get("antitips"), clones=GLB[art].get("clones"),
                    tubes=GLB[art].get("tubes"), paint=GLB[art].get("paint"), matte=GLB[art].get("matte"), attach=GLB[art].get("attach"))
        json.dump(spec, open(src, "w"), separators=(",", ":"))
    out = os.path.join(ROUT, name)
    for f in glob.glob(os.path.join(out, "*.png")):
        os.remove(f)
    subprocess.run([BLENDER, "-b", "--factory-startup", "-P", os.path.join(HERE, "blender_render.py"), "--", src, out],
                   check=True, cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    d = json.load(open(src, encoding="utf-8"))
    W, H, s = d["W"], d["H"], d["s"]
    for f in glob.glob(os.path.join(TT, name + "_[0-9][0-9].*")):
        os.remove(f)
    offsets = []
    for i in range(len(d["yaws"])):
        im = Image.open(os.path.join(out, f"{name}_{i:02d}.png")).convert("RGBA")
        a = np.asarray(im.getchannel("A"))
        ys, xs = np.nonzero(a > 6)
        bb = (int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1)
        im = im.crop(bb)
        base = os.path.join(TT, f"{name}_{i:02d}")
        _bleed(im).save(base + ".jpg", "JPEG", quality=86, optimize=True, progressive=True)
        mask = Image.new("RGBA", im.size, (255, 255, 255, 0))
        mask.putalpha(im.getchannel("A"))
        mask.save(base + ".a.png", "PNG", optimize=True)
        total += os.path.getsize(base + ".jpg") + os.path.getsize(base + ".a.png")
        offsets.append([round((bb[0] - W / 2) / s, 2), round((bb[1] - H * 0.54) / s, 2)])
    which = next((n for n, dd in idx_files.items() if art in dd), "index.json")
    e = idx_files.setdefault(which, {}).get(art, {})
    e.update(n=len(d["yaws"]), yaw0=d["yaws"][0], pitch=d["pitch"], z0=round(d["z0"], 5), ref=round(s, 5),
             offsets=offsets, pivot=[round(float(c), 2) for c in d["pivot"]], fmt="jpg",
             centers={p: [[round(float(v), 1) for v in c] for c in cs] for p, cs in d["centers"].items()})
    idx_files[which][art] = e
    print(f"{name}: {len(offsets)} кадров", flush=True)
for n, dd in idx_files.items():
    with open(os.path.join(TT, n), "w", encoding="utf-8") as f:
        json.dump(dd, f, separators=(",", ":"))
print(f"готово, {total / 1e6:.1f} МБ")
