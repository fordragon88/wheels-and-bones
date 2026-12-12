"""Браузерная версия (pygbag → WebAssembly): python build_web.py [--serve]

Собирает папку web_build/wheels_and_bones (main.py + game.py + assets, музыка в .ogg),
затем pygbag кладёт готовый сайт в web_build/wheels_and_bones/build/web/:
  index.html + wheels_and_bones.apk + favicon.png + папки turntable/ и anim/ (кадры поворота колясок, петли
  проезда героев ride_* и «волшебства» на портрете magic_* — браузер качает их по мере надобности) — всё это и
  выкладывается на сервер.
--serve — после сборки запустить локальный сервер (проверять через http://127.0.0.1:8000).
--deploy — выложить сборку на GitHub Pages: https://fordragon88.github.io/wheels-and-bones-web/
           (публичный репозиторий только со сборкой; клон — в web_deploy/).
--off — скрыть всё: выключить GitHub Pages и сделать репозиторий приватным.
--on  — открыть: репозиторий публичный + GitHub Pages включены (сайт оживает через ~1 мин)."""
import re, os, sys, json, shutil, subprocess

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = os.path.join(ROOT, "web_build", "wheels_and_bones")

MAIN = '''# Колёса и Кости — браузерная версия (собрано build_web.py, не править вручную)
import asyncio
import pygame          # pygbag подгружает пакеты по импортам main.py — pygame нужен до game
# numpy в браузерной сборке ломает дисплей SDL («did not add any displays») — без него 3D-осмотр
# заменяется рисунками колясок


async def start():
    pygame.mixer.pre_init(44100, -16, 2, 4096)   # формат браузера и большой буфер — без хрипа
    pygame.init()
    pygame.display.set_mode((1920, 1080))   # холст 1920×1080 (= WEB_RES в game.py) — сразу, внутри async (так SDL в браузере видит дисплей)
    import game
    await game.main()

asyncio.run(start())
'''


def _bleed(im):
    """Цвет под прозрачными пикселями — от соседних видимых: без этого JPEG даёт тёмную кайму по контуру."""
    import numpy as np
    from PIL import Image, ImageFilter
    a = np.asarray(im.split()[3], np.float32) / 255
    rgb = np.asarray(im.convert("RGB"), np.float32)
    out = rgb.copy()
    pm = Image.fromarray(np.uint8(np.clip(rgb * a[..., None], 0, 255)))
    wa = Image.fromarray(np.uint8(a * 255))
    for r in (2, 6, 16, 40):
        bp = np.asarray(pm.filter(ImageFilter.GaussianBlur(r)), np.float32)
        bw = np.asarray(wa.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
        m = (a < 0.5) & (bw > 0.02)
        out[m] = (bp / np.maximum(bw[..., None], 1e-3))[m]
    return Image.fromarray(np.uint8(np.clip(out, 0, 255)))


# петли, которые качаются с сайта: проезд, «волшебство» на портрете, петли Мартина экранов (game.SCENE_LOOPS:
# лес во вступлении, праздник; 5,6 МБ — игра качает их заранее, на титуле и перед вечеринкой) и «живой» Мартин
# martin_idle (game.IDLE_LOOPS: пузырь реплики, портрет и итог его задания — качается тоже с титула)
WEB_LOOPS = ("ride_", "magic_", "martin_forest", "martin_party", "martin_idle")


def web_loops():
    """Петли героев assets/anim/ride_<имя>/, magic_<имя>/ и петли экранов Мартина (WEB_LOOPS; NN.jpg + NN.a.png
    подряд с 00) -> {имя: кадров}.
    В пакет игры не кладутся: build() выкладывает их рядом с игрой (build/web/anim/), браузер качает петли героя,
    когда открыто его задание (game.AnimWeb); в пакете — только этот список (assets/anim/web_index.json) и
    раскладка «волшебства» assets/anim/magic_index.json."""
    out = {}
    base = os.path.join(ROOT, "assets", "anim")
    for name in sorted(os.listdir(base)):
        d = os.path.join(base, name)
        if name.startswith(WEB_LOOPS) and os.path.isdir(d):
            n = 0
            while os.path.exists(os.path.join(d, f"{n:02d}.jpg")) and os.path.exists(os.path.join(d, f"{n:02d}.a.png")):
                n += 1
            if n:
                out[name] = n
    return out


def web_versions():
    """Метки версий файлов, которые браузер качает с сайта (не из пакета): {"anim": хэш, "turntable": хэш} — sha1
    содержимого исходных кадров (выложенные ужимаются из них однозначно) и shrink-параметров. Игра добавляет
    «?v=хэш» к адресу (game.web_ver): после выкладки с новыми кадрами браузер не берёт старые из кэша (E34.1)."""
    import hashlib
    out = {}
    tt = os.path.join(ROOT, "assets", "turntable")
    groups = {"anim": [os.path.join(ROOT, "assets", "anim", name, f"{i:02d}{ext}")
                       for name, n in web_loops().items() for i in range(n) for ext in (".jpg", ".a.png")],
              "turntable": [os.path.join(tt, n) for n in sorted(os.listdir(tt)) if n.endswith((".png", ".jpg"))]}
    for key, files in groups.items():
        h = hashlib.sha1(key.encode() + b" shrink_anim max_h=400")
        for fp in files:
            h.update(os.path.relpath(fp, ROOT).replace("\\", "/").encode())
            with open(fp, "rb") as f:
                h.update(f.read())
        out[key] = h.hexdigest()[:10]
    return out


def shrink_anim(fp, out=None, max_h=400):
    """Кадр петли героя (JPEG + маска 560 px) для браузера: холсту 1920×1080 хватает 400 px, маске — половины (игра
    растягивает её до размера кадра, _load_split) и 32 уровней прозрачности — втрое легче. Меньшие кадры не
    увеличиваются: маска — вдвое меньше кадра, но не выше max_h / 2. max_h — предел высоты кадра: в браузере 400
    (вес и память телефона), в exe у «волшебства» 480 (exe_assets.py: портрет в кадре ~380 px — как на экране 1080p)."""
    from PIL import Image
    out = out or fp
    name = os.path.basename(fp)
    im = Image.open(fp)
    h = min(max_h, im.height) if not name.endswith(".a.png") else min(max_h // 2, im.height)
    if h != im.height:
        im = im.resize((round(im.width * h / im.height), h), Image.LANCZOS)
    if name.endswith(".jpg"):
        im.save(out, "JPEG", quality=80, optimize=True)
    else:
        alpha = im.convert("RGBA").split()[3].point(lambda v: round(v / 255 * 31) * 255 // 31)
        mask = Image.new("RGBA", alpha.size, (255, 255, 255, 0))
        mask.putalpha(alpha)
        mask.save(out, "PNG", optimize=True)


def stage():
    if os.path.isdir(APP):
        shutil.rmtree(APP)
    os.makedirs(APP)
    shutil.copy2(os.path.join(ROOT, "game.py"), APP)
    with open(os.path.join(APP, "main.py"), "w", encoding="utf-8") as f:
        f.write(MAIN)
    src, dst = os.path.join(ROOT, "assets"), os.path.join(APP, "assets")
    skip = shutil.ignore_patterns("*.ico", "README.txt", "*.mp3", "*.wav", "*_ai.json", "*_ai_lod.json",
                                  "seat_body_*.png", "seat_bodies.json")   # кукла Бомма отложена (SEAT_BODY_ON=False)

    def ignore(d, names):
        out = set(skip(d, names))
        if os.path.basename(d) == "turntable":                # кадры поворота — не в пакет, а рядом на сайт:
            out |= {n for n in names if n.endswith((".png", ".jpg"))}   # и png, и jpg+маски (в пакете — только index*.json;
        if d == os.path.join(src, "anim"):                    # петли героев (проезд, «волшебство») — тоже рядом на сайт
            out |= set(web_loops())                           # (build: anim/), браузер качает их, когда открыто задание
        return out                                            # браузер качает кадры с сайта, 23.10 jpg весили 27 МБ в архиве)
    shutil.copytree(src, dst, ignore=ignore)
    with open(os.path.join(dst, "anim", "web_index.json"), "w", encoding="utf-8") as f:    # манифест: имя -> кадров
        json.dump(web_loops(), f, ensure_ascii=False, sort_keys=True)
    with open(os.path.join(dst, "web_ver.json"), "w", encoding="utf-8") as f:   # метки ?v= для anim/ и turntable/
        json.dump(web_versions(), f, sort_keys=True)                            # (game.web_ver, E34.1)
    # 3D-модели (*_ai.json, 12 МБ) не берём: без numpy в браузере их не отрисовать. В окне диагностики
    # коляску показывают кадры поворота (assets/turntable): игра скачивает их с сайта, когда коляска на экране
    # музыка: браузер надёжно играет .ogg
    os.makedirs(os.path.join(dst, "music"), exist_ok=True)
    for name in os.listdir(os.path.join(src, "music")):
        base, ext = os.path.splitext(name)
        if ext.lower() in (".mp3", ".wav"):
            out = os.path.join(dst, "music", base + ".ogg")
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(src, "music", name),
                            "-ac", "1", "-c:a", "libvorbis", "-q:a", "3", out], check=True)
    # крупные картинки легче в 3–5 раз без «ряби» палитры в 256 цветов: цвет — JPEG, у рисунков прозрачность —
    # отдельной серой PNG <имя>.a.png (WebP браузерный pygame не читает). Игра собирает их сама (asset_path)
    from PIL import Image
    for name in os.listdir(dst):
        fp = os.path.join(dst, name)
        if (not name.endswith(".png") or name.endswith(".a.png") or os.path.getsize(fp) < 150_000
                or name.startswith("seat_body_")):            # части куклы тела грузятся напрямую — им нужна PNG
            continue
        im = Image.open(fp)
        if name.startswith("bg_"):
            im.convert("RGB").save(fp[:-4] + ".jpg", "JPEG", quality=90, optimize=True)
        else:
            im = im.convert("RGBA")
            _bleed(im).save(fp[:-4] + ".jpg", "JPEG", quality=88, optimize=True)
            mask = Image.new("RGBA", im.size, (255, 255, 255, 0))     # белая маска: игра умножает на неё
            mask.putalpha(im.split()[3])                              # (BLEND_RGBA_MULT — быстро и на телефоне)
            mask.save(fp[:-4] + ".a.png", "PNG", optimize=True)
        os.remove(fp)
    # петли героев (assets/anim, JPEG + маска 560 px; 72 кадра — 4,7 МБ): холсту 1920×1080 хватает 400 px, маске —
    # половины (игра растягивает её до размера кадра, _load_split) и 32 уровней прозрачности: в пакете ~1,5 МБ вместо 3,2
    for d, _, names in os.walk(os.path.join(dst, "anim")):
        for name in names:
            if name.endswith((".jpg", ".png")):
                shrink_anim(os.path.join(d, name))
    # значок вкладки
    import pygame
    icon = pygame.image.load(os.path.join(src, "ghost.png"))
    pygame.image.save(pygame.transform.smoothscale(icon, (64, 64)), os.path.join(APP, "favicon.png"))


def build(serve=False):
    cmd = [sys.executable, "-m", "pygbag", "--title", "Wheels & Bones", "--app_name", "wheels_and_bones",
           "--width", "1920", "--height", "1080", "--ume_block", "0"]
    if not serve:
        cmd.append("--build")
    cmd.append(APP)
    tt = os.path.join(APP, "build", "web", "turntable")       # кадры поворота колясок — файлами рядом с игрой
    os.makedirs(os.path.dirname(tt), exist_ok=True)
    shutil.rmtree(tt, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "assets", "turntable"), tt,
                    ignore=lambda d, names: [n for n in names if not n.endswith((".png", ".jpg"))])
    anim = os.path.join(APP, "build", "web", "anim")          # петли героев (проезд, «волшебство») — тоже файлами
    shutil.rmtree(anim, ignore_errors=True)                   # рядом с игрой, ужатые как петли в пакете (shrink_anim)
    for name, n in web_loops().items():
        os.makedirs(os.path.join(anim, name))
        for i in range(n):
            for f in (f"{i:02d}.jpg", f"{i:02d}.a.png"):
                shrink_anim(os.path.join(ROOT, "assets", "anim", name, f), os.path.join(anim, name, f))
    web = os.path.join(APP, "build", "web")
    if not serve:
        subprocess.run(cmd, check=True, cwd=ROOT)
        polish_index(web)
        return
    # --serve: pygbag собирает и сразу раздаёт (не возвращается) — страницу дополняем, как только он её записал;
    # раньше локальный сервер отдавал index.html без заставки, сторожа #wnb-fit и user-select (web_smoke phone)
    import time
    index, t0 = os.path.join(web, "index.html"), time.time()
    proc = subprocess.Popen(cmd, cwd=ROOT)
    try:
        while proc.poll() is None and not (os.path.exists(index) and os.path.getmtime(index) >= t0
                                           and os.path.exists(os.path.join(web, "wheels_and_bones.apk"))):
            time.sleep(0.5)
        if proc.poll() is None:
            time.sleep(1)                                     # дописать файл
            polish_index(web)
            print("страница дополнена (заставка, сторож холста) — сервер работает", flush=True)
        proc.wait()
    finally:
        if proc.poll() is None:
            proc.kill()


SPLASH_CSS = """
<style id="wnb-splash-css">
  /* телефон: тап по надписи страницы не выделяет текст и не вызывает панель поиска Chrome («Touch to Search») */
  html, body { -webkit-user-select: none; user-select: none; -webkit-touch-callout: none; -webkit-tap-highlight-color: transparent; }
  input, textarea { -webkit-user-select: text; user-select: text; }
  #wnb-splash { position: fixed; inset: 0; z-index: 999995; pointer-events: none; display: flex; flex-direction: column;
    align-items: center; justify-content: flex-end; padding-bottom: 7vh; box-sizing: border-box;
    background: linear-gradient(to bottom, rgba(0,0,0,0) 50%, rgba(10,8,14,.72) 100%), #1d1b24 url(splash.jpg) center / cover no-repeat;
    color: #f0b85a; transition: opacity .7s; }
  #wnb-splash .t { font: bold clamp(34px, 6vw, 64px) Georgia, "Times New Roman", serif; letter-spacing: 2px;
    text-shadow: 0 2px 16px #000, 0 0 3px #000; margin-bottom: 8px; }
  #wnb-splash .s { font: clamp(13px, 1.6vw, 17px) sans-serif; color: #ece6d4; text-shadow: 0 1px 8px #000, 0 0 2px #000;
    margin: 0 24px 18px; text-align: center; max-width: 680px; }
  #wnb-splash progress { width: min(460px, 80vw); height: 14px; accent-color: #e8a33d; }
  #wnb-splash .m { font: bold 15px sans-serif; color: #f0b85a; text-shadow: 0 1px 6px #000; margin-top: 10px; min-height: 20px; }
  #infobox { background: rgba(29, 27, 36, .94) !important; color: #f0b85a !important; border: 2px solid #e8a33d; border-radius: 12px;
    font: bold 18px sans-serif; text-align: center; box-shadow: 0 4px 24px #000; top: 9vh !important; }
  @media (max-height: 480px) { #wnb-splash .s { display: none; } #wnb-splash { padding-bottom: 3vh; } #wnb-splash .t { margin-bottom: 4px; } }
</style>
"""
SPLASH_HTML = ('<div id="wnb-splash"><div class="t">Wheels &amp; Bones</div>'
               '<div class="s">Loading the workshop… about 14 MB, usually 20–40 seconds. '
               'Nothing to install — the game runs right here in your browser.</div>'
               '<progress id="wnb-sp-bar" max="100" value="0"></progress><div class="m" id="wnb-sp-msg">Downloading…</div></div>'
               '<script>(function(){var sp=document.getElementById("wnb-splash");'
               'function tick(){if(window.wnbState){sp.style.opacity="0";setTimeout(function(){sp.remove();},800);return;}'
               'var p=document.getElementById("progress"),st=document.getElementById("status"),ib=document.getElementById("infobox"),'
               'bar=document.getElementById("wnb-sp-bar"),msg=document.getElementById("wnb-sp-msg");'
               'if(p&&p.max&&p.value>0){bar.max=p.max;bar.value=p.value;}else{bar.removeAttribute("value");}'
               'var txt=(ib&&ib.offsetParent!==null&&ib.innerText)||(st&&st.innerText)||"";'
               'if(/Ready/i.test(txt)){txt="Ready — click or tap anywhere to start";bar.max=100;bar.value=100;}'
               'if(txt)msg.textContent=txt;setTimeout(tick,250);}tick();})();</script>'
               # Сторож раскладки холста (10.11, телефон владельца): pygbag раскладывает холст один раз, через 0,1 с после
               # события resize. На настоящем телефоне при повороте/входе в полный экран innerHeight в этот момент ещё
               # старый (книжный): холст считается на «квадратное» окно, выходит выше экрана и уезжает вниз, а нового resize
               # нет. Дважды в секунду проверяем: холст вылез за окно или не занял его — зовём window_resize() (не больше
               # 3 попыток на один размер окна, чтобы не дёргать фокус у поля ввода).
               '<script id="wnb-fit">(function(){var key="",tries=0;'
               'function bad(){var c=document.getElementById("canvas");'
               'if(!c||!c.width||!c.height||!(parseFloat(c.style.width)>0))return false;'
               'var W=window.innerWidth,H=window.innerHeight,r=c.getBoundingClientRect();if(W<50||H<50)return false;'
               'return r.left<-2||r.top<-2||r.right>W+2||r.bottom>H+2||(r.width<W-3&&r.height<H-3);}'
               'function fit(){if(typeof window_resize!=="function")return;'
               'var k=window.innerWidth+"x"+window.innerHeight;if(k!==key){key=k;tries=0;}'
               'if(bad()&&tries<3){tries++;window.wnbFitFixed=(window.wnbFitFixed||0)+1;window_resize();}}'
               'setInterval(fit,500);'
               '["orientationchange","fullscreenchange","webkitfullscreenchange"].forEach(function(e){'
               'window.addEventListener(e,function(){key="";setTimeout(fit,350);setTimeout(fit,1200);});});'
               'if(window.visualViewport)visualViewport.addEventListener("resize",function(){setTimeout(fit,350);});'
               '})();</script>')


# Анонимный счётчик посещений GoatCounter (решение владельца 29.10, «после заморозки»): без cookies и личных данных,
# баннер согласия не нужен. Код сайта (адрес https://<код>.goatcounter.com) заводит владелец; пусто — счётчика нет.
GOATCOUNTER_CODE = "wheelsandbones"              # статистика: https://wheelsandbones.goatcounter.com (владелец, 02.11)


# Счётчик без стороннего скрипта (аудит 12.12.2026). Прежде страница грузила gc.zgo.at/count.js, а он шлёт счётчику
# адрес страницы целиком: и путь со строкой запроса (p), и саму строку запроса (q) — то есть код прогресса из ?load=
# и имя учителя из ?from=. Теперь своя короткая отправка на тот же адрес /count: только путь страницы БЕЗ строки
# запроса, заголовок, сайт-источник без пути, ширина экрана. Как у count.js: считает и в рамке сайта; не считает на
# местном адресе и при «#toggle-goatcounter» (владелец может исключить свой браузер); ждёт, пока страница станет
# видимой. window.wnbCount.url() / .skip() — для проверок (godot/tools/web_smoke.py counter_check);
# window.wnbCountLocal = true (ставит только проверка) разрешает отправку с местного адреса.
# Тестовый сайт (…github.io/wheels-and-bones-test/ — репетиции выпуска и пробные сборки) не считается: skip() == 'test'
# (внешняя проверка 12.12, X5: ручной заход на репетицию попадал в настоящую статистику владельца).
GOATCOUNTER_JS = r"""(function(){var d=document,l=location,w=window,ep=d.currentScript.getAttribute('data-goatcounter');
function skip(){if(!w.wnbCountLocal&&/(localhost$|^127\.|^10\.|^172\.(1[6-9]|2[0-9]|3[0-1])\.|^192\.168\.|^0\.0\.0\.0$)/.test(l.hostname))return'localhost';
if(l.protocol==='file:')return'localfile';
if(/^\/wheels-and-bones-test(\/|$)/.test(l.pathname))return'test';
try{if(localStorage.getItem('skipgc')==='t')return'skipgc'}catch(e){}
return''}
function ref(){try{return d.referrer?new URL(d.referrer).origin+'/':''}catch(e){return''}}
function url(){var n=navigator,q={p:l.pathname||'/',r:ref(),t:d.title,s:w.screen?w.screen.width:'',
b:(w.callPhantom||w._phantom||w.phantom)?150:w.__nightmare?151:n.webdriver?153:0,
rnd:Math.random().toString(36).substr(2,5)},a=[],k;
for(k in q)if(q[k]!=='')a.push(encodeURIComponent(k)+'='+encodeURIComponent(q[k]));
return ep+'?'+a.join('&')}
function count(){if(skip())return;var u=url(),n=navigator;
if(!(n.sendBeacon&&n.sendBeacon(u))){var i=new Image();i.src=u}}
w.wnbCount={url:url,skip:skip};
try{if(l.hash==='#toggle-goatcounter'){if(localStorage.getItem('skipgc')==='t'){localStorage.removeItem('skipgc');alert('GoatCounter tracking is now ENABLED in this browser.')}else{localStorage.setItem('skipgc','t');alert('GoatCounter tracking is now DISABLED in this browser.')}}}catch(e){}
if(!('visibilityState'in d)||d.visibilityState==='visible')count();
else d.addEventListener('visibilitychange',function f(){if(d.visibilityState!=='visible')return;d.removeEventListener('visibilitychange',f);count()})})();"""


def goatcounter_tag(code=None):
    code = GOATCOUNTER_CODE if code is None else code
    if not code:
        return ""
    return (f'<script id="wnb-goatcounter" data-goatcounter="https://{code}.goatcounter.com/count">'
            + GOATCOUNTER_JS + '</script>')


def polish_index(web):
    """Заставка загрузки (владелец 25.10): pygbag прячет свой #transfer почти сразу и 20–40 с показывает серую страницу с
    «Loading, please wait». Свой оверлей #wnb-splash: фон splash.jpg (art_tests/web_splash.jpg), заголовок, подпись,
    полоса (копирует #progress pygbag) и сообщение (#status / #infobox, «Ready…» → «click or tap anywhere to start»).
    pointer-events:none — клик «Ready to start» проходит на страницу; исчезает, когда игра пошла (window.wnbState)."""
    shutil.copy2(os.path.join(ROOT, "art_tests", "web_splash.jpg"), os.path.join(web, "splash.jpg"))
    index = os.path.join(web, "index.html")
    html = open(index, encoding="utf-8").read()
    if "wnb-splash-css" not in html:
        html = html.replace("</head>", SPLASH_CSS + "</head>", 1)
        html = html.replace("<body>", "<body>" + SPLASH_HTML, 1)
    if goatcounter_tag() and "wnb-goatcounter" not in html:
        html = html.replace("</head>", goatcounter_tag() + "</head>", 1)
    open(index, "w", encoding="utf-8").write(html)



DEPLOY = os.path.join(ROOT, "web_deploy")
GH_REPO = "fordragon88/wheels-and-bones-web"
REPO = "https://github.com/fordragon88/wheels-and-bones-web.git"


def stamp_archives(index):
    """Метка версии в ссылке на архив игры (?v=хэш содержимого): после выкладки браузер (Firefox) не берёт старую копию."""
    import hashlib
    web = os.path.dirname(index)
    html = open(index, encoding="utf-8").read()
    for name in ("wheels_and_bones.tar.gz", "wheels_and_bones.apk"):
        path = os.path.join(web, name)
        if not os.path.exists(path):
            continue
        h = hashlib.sha1(open(path, "rb").read()).hexdigest()[:10]
        html = re.sub(r'platform\.fopen\("' + re.escape(name) + r'(\?v=[0-9a-f]+)?"', f'platform.fopen("{name}?v={h}"', html)
    open(index, "w", encoding="utf-8").write(html)


def wait_pages(timeout=900):
    """Ждать, пока GitHub Pages соберёт ИМЕННО выложенный коммит (latest build может быть ещё прежним)."""
    import time
    head = subprocess.run(["git", "-C", DEPLOY, "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    t0 = time.time()
    while time.time() - t0 < timeout:
        r = subprocess.run(["gh", "api", f"repos/{GH_REPO}/pages/builds/latest", "--jq", '.status+" "+.commit'],
                           capture_output=True, text=True).stdout.strip()
        if r == f"built {head}":
            print("pages: built", head[:8])
            return True
        if r.startswith("errored") and r.endswith(head):
            print("pages: ОШИБКА сборки", r)
            return False
        time.sleep(15)
    print("pages: не дождался сборки", head[:8])
    return False


def deploy():
    web = os.path.join(APP, "build", "web")
    if not os.path.isdir(os.path.join(DEPLOY, ".git")):
        subprocess.run(["git", "clone", "-q", REPO, DEPLOY], check=True)
    for n in os.listdir(web):
        if os.path.isdir(os.path.join(web, n)):
            shutil.rmtree(os.path.join(DEPLOY, n), ignore_errors=True)
            shutil.copytree(os.path.join(web, n), os.path.join(DEPLOY, n))
        else:
            shutil.copy2(os.path.join(web, n), DEPLOY)
    stamp_archives(os.path.join(DEPLOY, "index.html"))
    git = ["git", "-C", DEPLOY, "-c", "user.name=fordragon88",
           "-c", "user.email=98241749+fordragon88@users.noreply.github.com"]
    subprocess.run(git + ["add", "-A"], check=True)
    if subprocess.run(git + ["diff", "--cached", "--quiet"]).returncode:
        subprocess.run(git + ["commit", "-q", "-m", "Update web build"], check=True)
        subprocess.run(git + ["push", "-q"], check=True)
        public = subprocess.run(["gh", "api", f"repos/{GH_REPO}", "--jq", ".visibility"],
                                capture_output=True, text=True).stdout.strip() == "public"
        print("выложено: https://fordragon88.github.io/wheels-and-bones-web/ (обновится через ~1 мин)" if public
              else "сборка обновлена в скрытом репозитории (сайт выключен; открыть: python build_web.py --on)")
        if public:
            wait_pages()
    else:
        print("сборка не изменилась — выкладывать нечего")


def site(on):
    """Включить/выключить публичный доступ к браузерной версии."""
    gh = ["gh", "api", "-X"]
    if on:
        subprocess.run(["gh", "repo", "edit", GH_REPO, "--visibility", "public",
                        "--accept-visibility-change-consequences"], check=True)
        subprocess.run(gh + ["POST", f"repos/{GH_REPO}/pages", "-f", "source[branch]=main", "-f", "source[path]=/"],
                       check=False, stdout=subprocess.DEVNULL)
        print("открыто: https://fordragon88.github.io/wheels-and-bones-web/ (заработает через ~1 мин)")
    else:
        subprocess.run(gh + ["DELETE", f"repos/{GH_REPO}/pages"], check=False)
        subprocess.run(["gh", "repo", "edit", GH_REPO, "--visibility", "private",
                        "--accept-visibility-change-consequences"], check=True)
        print("скрыто: сайт выключен, репозиторий приватный")


if __name__ == "__main__":
    if "--off" in sys.argv or "--on" in sys.argv:
        site("--on" in sys.argv)
        sys.exit(0)
    stage()
    print("подготовлено:", APP)
    build(serve="--serve" in sys.argv)
    web = os.path.join(APP, "build", "web")
    if os.path.isdir(web):
        for n in os.listdir(web):
            if os.path.isfile(os.path.join(web, n)):
                print(f"  {n:32s} {os.path.getsize(os.path.join(web, n)) / 1e6:6.1f} МБ")
    if "--deploy" in sys.argv:
        deploy()
