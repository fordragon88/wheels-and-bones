"""Кадры поворота коляски в Blender (запускать внутри Blender):
tools/blender-4.2.23-windows-x64/blender.exe -b --factory-startup -P art_tests/blender_render.py -- <render_in/x.json> <out_dir> [кадры 0,9,18]
Модель — из art_tests/blender_export.py (оси игры: x вперёд, y вверх, z вбок, мм; в Blender: X=x, Y=−z, Z=y).
Камера повторяет project_point игры: перспектива с 2600 мм, центр кадра — pivot на 0,54 высоты, масштаб s пикс/мм.
Цвет: у граней одной детали и близкого цвета — плавный переход по вершинам (без «мозаики»), между деталями —
чёткая граница; сглаживание по углу 35° (острые рёбра остаются); свет — мягкий студийный, фон прозрачный."""
import bpy, sys, json, math, os
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
src, out = os.path.abspath(argv[0]), os.path.abspath(argv[1])
only = [int(v) for v in argv[2].split(",")] if len(argv) > 2 and argv[2] else None
os.makedirs(out, exist_ok=True)
d = json.load(open(src, encoding="utf-8"))
name = os.path.splitext(os.path.basename(src))[0]

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

def import_glb(path, M, recolor=None):
    """Оригинальная модель (Meshy/Tripo GLB, полная сетка и текстура) в осях игры: M — мм игры из мировых glTF."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))           # Blender -> glTF
    G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Scale(0.001, 4)
    T = G2B @ Matrix(M) @ B2G
    for o in set(bpy.data.objects) - before:
        if o.parent is None:
            o.matrix_world = T @ o.matrix_world
    if recolor:                                          # оттенок текстуры как у коляски в игре (красный -> фиолетовый)
        h0, h1, tol, *rest = recolor                   # 4-й (необязательный) — множитель насыщенности (пастель < 1)
        smul = rest[0] if rest else 1.0
        for img in bpy.data.images:
            if img.size[0] == 0 or "normal" in img.name.lower():
                continue
            px = np.empty(img.size[0] * img.size[1] * 4, np.float32)
            img.pixels.foreach_get(px)
            p = px.reshape(-1, 4)
            rgb = p[:, :3]
            mx, mn = rgb.max(1), rgb.min(1)
            dlt = mx - mn
            sat = dlt / np.maximum(mx, 1e-6)
            h = np.zeros_like(mx)
            m = dlt > 1e-6
            r, g, b = rgb[:, 0], rgb[:, 1], rgb[:, 2]
            hr = m & (mx == r); hg = m & (mx == g) & ~hr; hb = m & ~hr & ~hg
            h[hr] = ((g - b)[hr] / dlt[hr]) % 6
            h[hg] = (b - r)[hg] / dlt[hg] + 2
            h[hb] = (r - g)[hb] / dlt[hb] + 4
            h *= 60
            sel = (sat > 0.35) & (np.abs(((h - h0) + 180) % 360 - 180) < tol) & (mx > 0.08)
            if h1 < 0:                                   # в графит: без цвета, темнее
                g = mx * 0.42 + 0.05
                rgb[sel, 0], rgb[sel, 1], rgb[sel, 2] = g[sel], g[sel], g[sel] * 1.04
                img.pixels.foreach_set(p.ravel())
                img.update()
                print("в графит пикселей:", int(sel.sum()), img.name)
                continue
            hh = h1 / 60.0                               # тот же цвет с новым оттенком (яркость и насыщенность — прежние)
            c = mx * sat * smul
            x = c * (1 - abs(hh % 2 - 1))
            base = mx - c
            rr, gg, bb = {0: (c, x, 0 * c), 1: (x, c, 0 * c), 2: (0 * c, c, x), 3: (0 * c, x, c), 4: (x, 0 * c, c),
                          5: (c, 0 * c, x)}[int(hh) % 6]
            rgb[sel, 0], rgb[sel, 1], rgb[sel, 2] = (rr + base)[sel], (gg + base)[sel], (bb + base)[sel]
            img.pixels.foreach_set(p.ravel())
            img.update()
            print("перекрашено пикселей:", int(sel.sum()), img.name)


def _seed_piece(o, P, sel, seed):
    """Из вершин зоны sel — только связный кусок (по граням, целиком лежащим в зоне; вершины сварены по
    координате 0,01 мм — glTF режет сетку по швам текстуры), в котором ближайшая к seed вершина."""
    w = np.unique(np.round(P, 2), axis=0, return_inverse=True)[1].ravel()
    nf = len(o.data.polygons)
    if nf == 0 or not sel.any():
        return sel
    loops = np.empty(len(o.data.loops), dtype=np.int64)
    o.data.loops.foreach_get("vertex_index", loops)
    starts = np.empty(nf, dtype=np.int64)
    o.data.polygons.foreach_get("loop_start", starts)
    par = np.arange(w.max() + 1)

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    ends = np.r_[starts[1:], len(loops)]
    for s0, s1 in zip(starts, ends):
        vs = loops[s0:s1]
        if sel[vs].all():
            r = find(w[vs[0]])
            for v in vs[1:]:
                par[find(w[v])] = r
    idx = np.nonzero(sel)[0]
    v0 = idx[np.argmin(np.linalg.norm(P[idx] - np.asarray(seed, float), axis=1))]
    root = find(w[v0])
    keep = np.array([find(w[i]) == root for i in idx])
    out = np.zeros_like(sel)
    out[idx[keep]] = True
    return out


def _small_pieces(o, P, sel, nmax):
    """Из вершин зоны sel — только те, чей связный кусок ВСЕЙ сетки (вершины сварены по 0,01 мм) не больше nmax
    вершин: мусор Meshy (обрывки, «паучки» текстуры), лежащий вплотную к большой детали, которую трогать нельзя."""
    w = np.unique(np.round(P, 2), axis=0, return_inverse=True)[1].ravel()
    nf = len(o.data.polygons)
    if nf == 0 or not sel.any():
        return sel
    loops = np.empty(len(o.data.loops), dtype=np.int64)
    o.data.loops.foreach_get("vertex_index", loops)
    starts = np.empty(nf, dtype=np.int64)
    o.data.polygons.foreach_get("loop_start", starts)
    par = np.arange(w.max() + 1)

    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    ends = np.r_[starts[1:], len(loops)]
    for s0, s1 in zip(starts, ends):
        vs = loops[s0:s1]
        r = find(w[vs[0]])
        for v in vs[1:]:
            par[find(w[v])] = r
    roots = np.array([find(i) for i in range(len(par))])
    size = np.bincount(roots[w])                      # вершин сетки в каждом куске
    out = sel & (size[roots[w]] <= nmax)
    return out


def move_parts(moves):
    """Сдвиг части оригинальной модели (напр. подножка выше под короткие ноги): вершины с x, y (мм игры) в зоне
    (и |z| в az, если задано), кроме тех, что в круге колеса (not_wheel = cx, cy, R, |z| от), едут на d (мм игры);
    delete=True — вершины зоны удаляются (напр. антиопрокидыватель); rot=(yaw°, pitch°[, roll°]) с pivot (+ сдвиг d) — поворот части
    (кривой джойстик Meshy); seed=(x, y, z) — из зоны только связный кусок у этой точки (провод, приросший к кожуху);
    small=N — из зоны только куски не больше N вершин (обрывки текстуры на подголовнике Pulse 6).
    Порядок — как в списке."""
    import bmesh
    for o in [o for o in sc.objects if o.type == "MESH"]:
        mw = o.matrix_world
        for mv in moves:
            n = len(o.data.vertices)
            co = np.empty(n * 3)
            o.data.vertices.foreach_get("co", co)
            w = np.c_[co.reshape(-1, 3), np.ones(n)] @ np.asarray(mw).T
            x, y, z = w[:, 0] * 1000, w[:, 2] * 1000, -w[:, 1] * 1000
            sel = (x >= mv["x"][0]) & (x <= mv["x"][1]) & (y >= mv["y"][0]) & (y <= mv["y"][1])
            if mv.get("az"):
                sel &= (np.abs(z) >= mv["az"][0]) & (np.abs(z) <= mv["az"][1])
            if mv.get("z"):                                     # знаковый диапазон z (одна сторона коляски)
                sel &= (z >= mv["z"][0]) & (z <= mv["z"][1])
            if mv.get("not_wheel"):
                cx, cy, R, zw = mv["not_wheel"]
                sel &= ~((np.hypot(x - cx, y - cy) < R) & (np.abs(z) > zw))
            if mv.get("seed") is not None:                   # только связный кусок зоны, где лежит точка seed (мм игры):
                sel = _seed_piece(o, np.c_[x, y, z], sel, mv["seed"])   # провод у кожуха, а не сам кожух
            if mv.get("small"):                              # только мелкие куски (≤ small вершин): мусор на большой детали
                sel = _small_pieces(o, np.c_[x, y, z], sel, int(mv["small"]))
            if mv.get("rot"):                                # поворот части: rot=(yaw°, pitch°), pivot=(x, y, z) мм игры
                yaw, pitch, roll = [math.radians(v) for v in (list(mv["rot"]) + [0])[:3]]
                px, py, pz = mv["pivot"]
                gx, gy, gz = x[sel] - px, y[sel] - py, z[sel] - pz
                cr, sr = math.cos(roll), math.sin(roll)                  # roll — вокруг оси x (крен)
                gy, gz = gy * cr - gz * sr, gy * sr + gz * cr
                # pitch — вокруг оси z игры (нос x вниз при pitch<0), потом yaw — вокруг оси y (вертикали)
                cp, sp_ = math.cos(pitch), math.sin(pitch)
                gx, gy = gx * cp - gy * sp_, gx * sp_ + gy * cp
                cy_, sy_ = math.cos(yaw), math.sin(yaw)
                gx, gz = gx * cy_ - gz * sy_, gx * sy_ + gz * cy_
                dx_, dy_, dz_ = mv.get("d", (0, 0, 0))
                nx, ny, nz = gx + px + dx_, gy + py + dy_, gz + pz + dz_
                w[sel, 0] = nx / 1000
                w[sel, 1] = -nz / 1000
                w[sel, 2] = ny / 1000
                print("повёрнуто вершин:", int(sel.sum()), o.name)
                new = w @ np.asarray(mw.inverted()).T
                # selected_only: вершины вне выбранной части сохраняют исходные координаты бит в бит
                # (без него пересчёт туда-обратно даёт округления у всей сетки)
                if mv.get("selected_only"):
                    new[~sel, :3] = co.reshape(-1, 3)[~sel]
                o.data.vertices.foreach_set("co", new[:, :3].ravel())
                continue
            if mv.get("delete"):
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(sel)[0]], context="VERTS")
                bm.to_mesh(o.data)
                bm.free()
                print("удалено вершин:", int(sel.sum()), o.name)
                continue
            dx, dy, dz = mv["d"]
            w[sel, 0] += dx / 1000
            w[sel, 1] -= dz / 1000
            w[sel, 2] += dy / 1000
            print("сдвинуто вершин:", int(sel.sum()), o.name)
            new = w @ np.asarray(mw.inverted()).T
            o.data.vertices.foreach_set("co", new[:, :3].ravel())
        o.data.update()


def add_hub(h):
    """Мотор-ступица (Alber e-motion), которой нет в модели Meshy: тёмный корпус и светлая крышка.
    h: c — центр (x, y, z, мм игры), r — радиус, w — толщина, мм."""
    x, y, z = h["c"]
    for r, w, col, met in ((h["r"], h["w"], (0.03, 0.03, 0.035, 1), 0.35),
                           (h["r"] * 0.45, h["w"] + 6, (0.6, 0.61, 0.65, 1), 0.85)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=r / 1000, depth=w / 1000,
                                            location=(x / 1000, -z / 1000, y / 1000), rotation=(math.pi / 2, 0, 0))
        ob = bpy.context.active_object
        m = bpy.data.materials.new("hub")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = col
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = 0.35
        ob.data.materials.append(m)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))


def fix_spokes(ws):
    """Спицы Meshy рвутся на куски: вырезаем их внутри колеса и ставим ровные (перекрёстная спицовка, оба колеса).
    w: c — центр колеса (x, y, мм игры), zp — |z| плоскости спиц у обода, cut_r/cut_z — зона вырезки (радиус от центра,
    |z|), rh/rr — радиус фланца ступицы и обода, fl — полуширина ступицы, n — спиц на колесо, cross — сдвиг по ободу
    (рад), col — цвет; side (+1/−1) — только это колесо, hc — центр втулки (у Meshy она сдвинута от центра обода).
    flange_cross (рад) переносит сдвиг на фланец, phase_deg поворачивает весь рисунок (градусы),
    hz — среднее |z| фланцев. rim — радиусы внутренней
    кромки от +x к +y равным шагом за оборот, rr тогда задаёт заглубление. trim=(zmin,zmax,запас)
    расширяет вырезку до кромки минус запас только в этой полосе |z|, кроме keep_deg (пары углов
    в градусах 0..360, третье число при наличии — с какого r защищать). hub_cut — радиус защиты
    от hc вместо нижнего порога от c. Размеры в мм."""
    import bmesh
    for w in ws:
        cx, cy = w["c"]
        for o in [o for o in sc.objects if o.type == "MESH"]:
            n = len(o.data.vertices)
            co = np.empty(n * 3)
            o.data.vertices.foreach_get("co", co)
            g = np.c_[co.reshape(-1, 3), np.ones(n)] @ np.asarray(o.matrix_world).T
            x, y, z = g[:, 0] * 1000, g[:, 2] * 1000, -g[:, 1] * 1000
            r = np.hypot(x - cx, y - cy)
            sel = (r > w["cut_r"][0]) & (r < w["cut_r"][1]) & (np.abs(z) >= w["cut_z"][0]) & (np.abs(z) <= w["cut_z"][1])
            if "trim" in w:
                lo, hi, margin = w["trim"]
                angle = np.degrees(np.arctan2(y - cy, x - cx)) % 360
                rim = w["rim"]
                edge = np.interp(angle, np.arange(len(rim)) * (360 / len(rim)), rim, period=360)
                extra = (r >= w["cut_r"][1]) & (r < edge - margin) & (abs(z) >= lo) & (abs(z) <= hi)
                for start, end, *limit in w.get("keep_deg", []):
                    extra &= (angle < start) | (angle > end) | (r < (limit[0] if limit else 0))
                sel |= extra
            if "hub_cut" in w:
                hx, hy = w.get("hc", w["c"])
                sel &= np.hypot(x - hx, y - hy) > w["hub_cut"]
            if "side" in w:
                sel &= z * w["side"] > 0
            if sel.any():
                bm = bmesh.new()
                bm.from_mesh(o.data)
                bm.verts.ensure_lookup_table()
                bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.nonzero(sel)[0]], context="VERTS")
                bm.to_mesh(o.data)
                bm.free()
                o.data.update()
                print("спицы Meshy: удалено вершин", int(sel.sum()), o.name)
        verts, faces, k, t = [], [], 6, w.get("t", 1.4)
        cross = w.get("cross", 0.2)                          # сдвиг спицы по ободу, рад (почти касательная к ступице)
        hx, hy = w.get("hc", w["c"])
        for side in ((w["side"],) if "side" in w else (-1, 1)):
            for i in range(w["n"]):
                a = 2 * math.pi * i / w["n"]
                if "phase_deg" in w:
                    a += math.radians(w["phase_deg"])
                zf = side * (w.get("hz", w["zp"]) + (w["fl"] if i % 2 else -w["fl"]))
                ar = a + (cross if (i // 2) % 2 else -cross)
                if "flange_cross" in w:
                    ar = a
                    a += w["flange_cross"] * (1 if (i // 2) % 2 else -1)
                rr = w["rr"]
                if "rim" in w:
                    rim = w["rim"]
                    rr += np.interp(ar, np.arange(len(rim)) * (2 * math.pi / len(rim)), rim, period=2 * math.pi)
                p0 = np.array([hx + w["rh"] * math.cos(a), hy + w["rh"] * math.sin(a), zf])
                p1 = np.array([cx + rr * math.cos(ar), cy + rr * math.sin(ar), side * w["zp"]])
                ax = (p1 - p0) / np.linalg.norm(p1 - p0)
                u = np.cross(ax, [0, 0, 1.0])
                u = u / np.linalg.norm(u) if np.linalg.norm(u) > 1e-6 else np.array([1.0, 0, 0])
                v = np.cross(ax, u)
                base = len(verts)
                for p in (p0, p1):
                    for j in range(k):
                        q = p + t * (math.cos(2 * math.pi * j / k) * u + math.sin(2 * math.pi * j / k) * v)
                        verts.append((q[0] / 1000, -q[2] / 1000, q[1] / 1000))
                for j in range(k):
                    jj = (j + 1) % k
                    faces.append((base + j, base + jj, base + k + jj, base + k + j))
        me_ = bpy.data.meshes.new("spokes")
        me_.from_pydata(verts, [], faces)
        me_.update()
        ob_ = bpy.data.objects.new("spokes", me_)
        sc.collection.objects.link(ob_)
        m = bpy.data.materials.new("spoke")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*w.get("col", (0.7, 0.7, 0.72)), 1)
        b.inputs["Metallic"].default_value = 0.9
        b.inputs["Roughness"].default_value = 0.3
        me_.materials.append(m)


def slotted_plates(cfg):
    """Площадки с замкнутой прорезью. x, y — пределы по длине и высоте, zs — центры,
    width — ширина, radius — радиус углов, slot — длина и ширина прорези (всё в мм игры).
    col — линейный RGB. Старые площадки убираются отдельно через move."""
    import bmesh
    x0, x1 = cfg["x"]
    length, width = cfg["slot"]
    mat = bpy.data.materials.new("footplate")
    mat.use_nodes = True
    bs = mat.node_tree.nodes["Principled BSDF"]
    bs.inputs["Base Color"].default_value = (*cfg["col"], 1)
    bs.inputs["Roughness"].default_value = .58
    for z in cfg["zs"]:
        bm = bmesh.new()

        def ring(y, l, w, r):
            points = []
            for j, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
                for i in range(7):
                    a = (j + i / 6) * math.pi / 2
                    u = (x0 + x1) / 2 + sx * (l / 2 - r) + r * math.cos(a)
                    v = z + sz * (w / 2 - r) + r * math.sin(a)
                    points.append(bm.verts.new((u / 1000, -v / 1000, y / 1000)))
            return points

        def join(a, b):
            for i in range(len(a)):
                bm.faces.new((a[i-1], a[i], b[i], b[i-1]))

        outer = [ring(y, x1-x0, cfg["width"], cfg["radius"]) for y in cfg["y"]]
        inner = [ring(y, length, width, width * .4) for y in cfg["y"]]
        join(*outer)
        join(*inner)
        for a, b in zip(outer, inner):
            join(a, b)
        bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
        bm.normal_update()
        edges = [e for e in bm.edges if e.calc_face_angle() > 1]
        bmesh.ops.bevel(bm, geom=edges, offset=.002, segments=3, affect="EDGES")
        mesh = bpy.data.meshes.new("footplate")
        bm.to_mesh(mesh)
        bm.free()
        mesh.materials.append(mat)
        sc.collection.objects.link(bpy.data.objects.new("footplate", mesh))


def split_plates(cfg):
    """Разделить сросшиеся площадки подножек (Focus CR): в коробке x, y (мм игры) вырезается прорезь шириной gap
    по обе стороны от z=0, срезы закрываются матовыми гранями цвета col (линейный RGB). В коробку должна попадать
    только перемычка между площадками — без соседних деталей и без концов прорези."""
    import bmesh
    half = cfg["gap"] / 2
    for ob in [o for o in sc.objects if o.type == "MESH"]:
        mw = ob.matrix_world
        co = np.empty(3 * len(ob.data.vertices))
        ob.data.vertices.foreach_get("co", co)
        x, negz, y = ((co.reshape(-1, 3) @ np.asarray(mw)[:3, :3].T +
                       np.asarray(mw)[:3, 3]) * 1000).T
        region = ((x > cfg["x"][0]) & (x < cfg["x"][1]) &
                  (y > cfg["y"][0]) & (y < cfg["y"][1]) & (abs(negz) < half + 30))
        if not region.any():
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        bm.verts.ensure_lookup_table()
        local = [bm.verts[i] for i in np.flatnonzero(region)]
        # совпадающие вершины на швах развёртки сливаем только вокруг прорези
        bmesh.ops.remove_doubles(bm, verts=local, dist=1e-7)
        local = [v for v in local if v.is_valid]
        normal = (mw.to_3x3().transposed() @ Vector((0, 1, 0))).normalized()
        for h in (-half, half):
            faces = {f for v in local for f in v.link_faces}
            edges = {e for f in faces for e in f.edges}
            point = mw.inverted() @ Vector((0, h / 1000, 0))
            cut = bmesh.ops.bisect_plane(bm, geom=local + list(edges) + list(faces),
                                         plane_co=point, plane_no=normal, dist=1e-7)
            local.extend(v for v in cut["geom_cut"] if isinstance(v, bmesh.types.BMVert) and v not in local)
        middle = {f for v in local for f in v.link_faces
                  if abs((mw @ f.calc_center_median()).y)*1000 < half}
        bmesh.ops.delete(bm, geom=list(middle), context="FACES")
        mat = bpy.data.materials.new("plate edge")
        mat.use_nodes = True
        bs = mat.node_tree.nodes["Principled BSDF"]
        bs.inputs["Base Color"].default_value = (*cfg["col"], 1)
        bs.inputs["Roughness"].default_value = .65
        ob.data.materials.append(mat)
        for h in (-half, half):
            border = {e for v in local if v.is_valid for e in v.link_edges if e.is_boundary
                      and all(abs((mw @ p.co).y*1000 - h) < .001 for p in e.verts)}
            caps = bmesh.ops.holes_fill(bm, edges=list(border), sides=0)["faces"]
            if not caps or any(not e.is_manifold for e in border):
                raise ValueError("Incomplete footplate cut")
            for f in caps:
                f.material_index = len(ob.data.materials) - 1
                f.smooth = False
            bmesh.ops.triangulate(bm, faces=caps)
        bm.to_mesh(ob.data)
        bm.free()
        ob.data.update()


def fix_mag(w):
    """Литые («mag») задние колёса: у Meshy лучи — тонкие кривые пластины (Invacare 9000). Старые лучи вырезаются,
    ставятся n одинаковых объёмных лучей на оба колеса; обод, обруч и ступица не трогаются.
    Пара литых колёс. Размеры в мм игры, c — центр (x,y), n — число лучей,
    phase_deg — угол первого от +x к +y. cut_hub — защищённый радиус,
    cut — пары (|z|, предел радиуса вырезки) от рамы к обручу.
    trim — сектора старых лучей (начало и конец в градусах, предел у обода,
    предел у обруча), переход по |z| в интервале blend.
    profile — сечения (радиус, |z| центра, ширина в плоскости, глубина).
    keep — защищённые зоны (углы от/до, радиусы от/до, максимум |z|).
    lip — необязательная общая кромка обода под корнями лучей (Focus CR): x, y центра, радиусы, |z|, ширина.
    col — линейный RGB матового пластика."""
    import bmesh
    cx, cy = w["c"]
    zs, limits = zip(*w["cut"])
    for o in [obj for obj in sc.objects if obj.type == "MESH"]:
        co = np.empty(len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        p = co.reshape(-1, 3) @ np.asarray(o.matrix_world)[:3, :3].T
        p += np.asarray(o.matrix_world)[:3, 3]
        x, z, y = (p * 1000).T
        r = np.hypot(x - cx, y - cy)
        mask = (r > w["cut_hub"]) & (r < np.interp(abs(z), zs, limits, left=0, right=0))
        # У обруча радиус меньше. Расширяем срез только вдоль прежних лопастей,
        # обходя перемычки обруча и детали за колесом.
        angle = np.degrees(np.arctan2(y - cy, x - cx)) % 360
        lo, hi = w["blend"]
        band = (r > w["cut_hub"]) & (abs(z) >= zs[2]) & (abs(z) <= zs[-1])
        for start, end, rim, ring in w["trim"]:
            sector = band & (angle >= start) & (angle <= end)
            mask[sector] |= r[sector] < np.interp(abs(z[sector]), (lo, hi), (rim, ring))
        for start, end, inner, outer, depth in w.get("keep", []):
            mask &= ~((angle >= start) & (angle <= end) & (r >= inner) & (r <= outer) & (abs(z) <= depth))
        if mask.any():
            bm = bmesh.new()
            bm.from_mesh(o.data)
            bm.verts.ensure_lookup_table()
            bmesh.ops.delete(bm, geom=[bm.verts[i] for i in np.flatnonzero(mask)], context="VERTS")
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()

    # Скошенные кромки и продольное ребро на обеих боковинах.
    section = [(-.8,-1),(.8,-1),(1,-.85),(1,-.64),(.48,-.5),(.48,.5),
               (1,.64),(1,.85),(.8,1),(-.8,1),(-1,.85),(-1,.64),
               (-.48,.5),(-.48,-.5),(-1,-.64),(-1,-.85)]
    k = len(section)
    verts, faces = [], []
    for side in (-1, 1):
        for i in range(w["n"]):
            a = math.radians(w["phase_deg"] + 360 * i / w["n"])
            u, v = math.cos(a), math.sin(a)
            for j, (r, zp, width, depth) in enumerate(w["profile"]):
                base = len(verts)
                for t, h in section:
                    offset = t * width / 2
                    verts.append(((cx + r*u - offset*v) / 1000, -(side*zp + h*depth/2) / 1000,
                                  (cy + r*v + offset*u) / 1000))
                if not j:
                    faces.append(tuple(reversed(range(base, base+k))))
                else:
                    for l in range(k):
                        first, second = base+l, base+(l+1)%k
                        faces.append((first-k, second-k, second, first))
            faces.append(tuple(range(base, base+k)))
    if w.get("lip"):
        # необязательная общая внутренняя кромка обода под корнями лучей (lip, мм игры):
        # x, y центра обода, внутренний и внешний радиус, |z| середины, ширина вдоль оси
        lx, ly, ri, ro, zc, width = w["lip"]
        h = width / 2
        contour = [(ri, -h+2), (ri+2, -h), (ro, -h), (ro, h), (ri+2, h), (ri, h-2)]
        count, m = 160, len(contour)
        for side in (-1, 1):
            base = len(verts)
            for j in range(count):
                a = math.tau * j / count
                for i, (r, dz) in enumerate(contour):
                    verts.append(((lx+r*math.cos(a))/1000, -(side*zc+dz)/1000,
                                  (ly+r*math.sin(a))/1000))
                    p = base + j*m
                    q = base + (j+1)%count*m
                    nxt = (i+1)%m
                    faces.append((p+i, q+i, q+nxt, p+nxt))
    mesh = bpy.data.meshes.new("mag")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    rays = bpy.data.objects.new("mag", mesh)
    sc.collection.objects.link(rays)
    mat = bpy.data.materials.new("mag")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*w["col"], 1)
    bsdf.inputs["Roughness"].default_value = 0.68
    mesh.materials.append(mat)


def clone_parts(cl):
    """Копии куска оригинальной модели (напр. единственный антиопрокидыватель Meshy — на обе стороны): грани, все
    вершины которых в зоне x/y/|z| (мм игры), копируются; copies — [dict(mirror=bool (отразить по z), d=(dx, dy, dz))];
    исходник удаляется (keep=False). Текстура/UV у копий — свои, как у исходника."""
    import bmesh
    for o in [o for o in sc.objects if o.type == "MESH"]:
        M = o.matrix_world
        Mi = M.inverted()
        bm = bmesh.new()
        bm.from_mesh(o.data)

        def g(v):
            w = M @ v.co
            return w.x * 1000, w.z * 1000, -w.y * 1000                    # мм игры: x, y (вверх), z

        def inzone(v):
            x, y, z = g(v)
            return (cl["x"][0] <= x <= cl["x"][1] and cl["y"][0] <= y <= cl["y"][1]
                    and cl["az"][0] <= abs(z) <= cl["az"][1])
        src = [f for f in bm.faces if all(inzone(v) for v in f.verts)]
        if not src:
            bm.free()
            continue
        for cp in cl["copies"]:
            ret = bmesh.ops.duplicate(bm, geom=src)
            nv = [e for e in ret["geom"] if isinstance(e, bmesh.types.BMVert)]
            nf = [e for e in ret["geom"] if isinstance(e, bmesh.types.BMFace)]
            dx, dy, dz = cp["d"]
            for v in nv:
                x, y, z = g(v)
                if cp.get("mirror"):
                    z = -z
                x, y, z = x + dx, y + dy, z + dz
                v.co = Mi @ Vector((x / 1000, -z / 1000, y / 1000))
            if cp.get("mirror"):
                bmesh.ops.reverse_faces(bm, faces=nf)
        if not cl.get("keep"):
            bmesh.ops.delete(bm, geom=src, context="FACES")
        bm.to_mesh(o.data)
        bm.free()
        o.data.update()
        print("скопировано граней:", len(src), "x", len(cl["copies"]), o.name)


def paint_parts(paints):
    """Закраска куска текстуры: грани, все вершины которых в коробке x/y/z (мм игры), получают свой матовый материал
    цвета col — мусор, который Meshy нарисовал в самой текстуре (розовый «паучок» на подголовнике Pulse 6)."""
    for o in [o for o in sc.objects if o.type == "MESH"]:
        mw = o.matrix_world
        n = len(o.data.vertices)
        co = np.empty(n * 3)
        o.data.vertices.foreach_get("co", co)
        w = np.c_[co.reshape(-1, 3), np.ones(n)] @ np.asarray(mw).T
        x, y, z = w[:, 0] * 1000, w[:, 2] * 1000, -w[:, 1] * 1000
        loops = np.empty(len(o.data.loops), dtype=np.int64)
        o.data.loops.foreach_get("vertex_index", loops)
        nf = len(o.data.polygons)
        starts = np.empty(nf, dtype=np.int64); o.data.polygons.foreach_get("loop_start", starts)
        totals = np.empty(nf, dtype=np.int64); o.data.polygons.foreach_get("loop_total", totals)
        mi = np.empty(nf, dtype=np.int32); o.data.polygons.foreach_get("material_index", mi)
        for pt in paints:
            sel = (x >= pt["x"][0]) & (x <= pt["x"][1]) & (y >= pt["y"][0]) & (y <= pt["y"][1])                   & (z >= pt["z"][0]) & (z <= pt["z"][1])
            fsel = np.array([sel[loops[s:s + t]].all() for s, t in zip(starts, totals)])
            if not fsel.any():
                continue
            m = bpy.data.materials.new("paint")
            m.use_nodes = True
            bb = m.node_tree.nodes["Principled BSDF"]
            bb.inputs["Base Color"].default_value = (*pt.get("col", (0.03, 0.03, 0.035)), 1)
            bb.inputs["Roughness"].default_value = pt.get("rough", 0.85)
            # paint.spec — сила отражения обивки (Specular IOR Level, обычно 0,5).
            # На тёмной ткани один только col даже при нуле оставляет светлую грань.
            if "spec" in pt:
                bb.inputs["Specular IOR Level"].default_value = pt["spec"]
            o.data.materials.append(m)
            mi[fsel] = len(o.data.materials) - 1
            print("закрашено граней:", int(fsel.sum()), o.name)
        o.data.polygons.foreach_set("material_index", mi)
        o.data.update()


def matte_fix(cfg):
    """Блеск «как маслом смазано» (владелец, 21.11.2026) — от карт материала Meshy; правим их при рендере, модель
    не трогаем. Только материалы с КАРТОЙ шероховатости (родные Meshy); дорисованные нами детали (числа) — как были.
    soft=k — всё чуть матовее: шероховатость r -> k + (1 − k)·r (блики мягче, чёрное остаётся чёрным: Invacare 9000,
      у неё рама — тёмный металл, и режим dark делал бы её серой и плоской);
    dark=dict(r, lo, hi, metal) — «тёмное — матовое»: Meshy бывает помечает резину и чёрный пластик гладким металлом
      (у Progeo Noir — всё колесо вместе с шиной: шина рисовалась чёрным зеркалом с россыпью бликов). Там, где цвет
      поверхности тёмный (яркость ниже lo — целиком, выше hi — нет, между — плавно), шероховатость не ниже r,
      металличность гасится на долю metal; светлый металл (обручи, спицы, хром) не меняется."""
    soft = float(cfg.get("soft") or 0.0)
    dk = cfg.get("dark")

    def math_node(nt, op, a, b, c=None):
        n = nt.nodes.new("ShaderNodeMath")
        n.operation = op
        for k, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[k].default_value = v
            else:
                nt.links.new(v, n.inputs[k])
        return n

    done = 0
    for m in bpy.data.materials:
        if not m.use_nodes:
            continue
        nt = m.node_tree
        for b in [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"]:
            ri, mi, ci = b.inputs["Roughness"], b.inputs["Metallic"], b.inputs["Base Color"]
            if not ri.is_linked:
                continue
            rs = ri.links[0].from_socket
            if soft > 0:
                rs = math_node(nt, "MULTIPLY_ADD", rs, 1.0 - soft, soft).outputs[0]
                nt.links.new(rs, ri)
            if dk and ci.is_linked:
                r, lo, hi, met = dk.get("r", 0.72), dk.get("lo", 0.10), dk.get("hi", 0.32), dk.get("metal", 0.9)
                bw = nt.nodes.new("ShaderNodeRGBToBW")
                nt.links.new(ci.links[0].from_socket, bw.inputs[0])
                mr = nt.nodes.new("ShaderNodeMapRange")                   # темнота 1…0 по яркости цвета
                mr.clamp = True
                mr.inputs[1].default_value, mr.inputs[2].default_value = lo, hi
                mr.inputs[3].default_value, mr.inputs[4].default_value = 1.0, 0.0
                nt.links.new(bw.outputs[0], mr.inputs[0])
                mx = math_node(nt, "MAXIMUM", rs, r)
                mix = nt.nodes.new("ShaderNodeMix")
                mix.data_type = "FLOAT"
                nt.links.new(mr.outputs[0], mix.inputs[0])
                nt.links.new(rs, mix.inputs[2])
                nt.links.new(mx.outputs[0], mix.inputs[3])
                nt.links.new(mix.outputs[0], ri)
                if mi.is_linked:
                    ms = mi.links[0].from_socket
                    inv = math_node(nt, "MULTIPLY_ADD", mr.outputs[0], -met, 1.0)   # 1 − metal·темнота
                    mm = math_node(nt, "MULTIPLY", ms, inv.outputs[0])
                    nt.links.new(mm.outputs[0], mi)
            done += 1
    print("матовее: материалов", done, "soft", soft, "dark", bool(dk))


def add_tube(t):
    """Трубка, которой нет в модели (крепление пульта и т.п.): p0→p1 (мм игры), r — радиус, col — цвет."""
    p0, p1 = np.array(t["p0"], float), np.array(t["p1"], float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    ref = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(ax, ref); u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    k, r = 16, t.get("r", 8)
    verts = []
    for p in (p0, p1):
        for j in range(k):
            q = p + r * (math.cos(2 * math.pi * j / k) * u + math.sin(2 * math.pi * j / k) * v)
            verts.append((q[0] / 1000, -q[2] / 1000, q[1] / 1000))
    faces = [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)] + [tuple(range(k))[::-1], tuple(range(k, 2 * k))]
    me_ = bpy.data.meshes.new("tube")
    me_.from_pydata(verts, [], faces)
    ob_ = bpy.data.objects.new("tube", me_)
    sc.collection.objects.link(ob_)
    m = bpy.data.materials.new("tube")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*t.get("col", (0.06, 0.06, 0.065)), 1)
    b.inputs["Metallic"].default_value = 0.7
    b.inputs["Roughness"].default_value = 0.35
    me_.materials.append(m)
    bpy.context.view_layer.objects.active = ob_
    ob_.select_set(True)
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))
    ob_.select_set(False)


def add_antitip(a):
    """Антиопрокидыватель, которого нет (или он кривой) в модели Meshy: трубка от рамы назад-вниз и колёсико.
    a: p0, p1 — концы трубки (x, y, z, мм игры), r — радиус трубки, wheel — (r, ширина) колёсика у p1."""
    import bmesh
    p0, p1 = np.array(a["p0"], float), np.array(a["p1"], float)
    ax = (p1 - p0) / np.linalg.norm(p1 - p0)
    u = np.cross(ax, [0, 0, 1.0]); u /= np.linalg.norm(u)
    v = np.cross(ax, u)
    k, r = 12, a.get("r", 9)
    verts, faces = [], []
    for p in (p0, p1):
        for j in range(k):
            q = p + r * (math.cos(2 * math.pi * j / k) * u + math.sin(2 * math.pi * j / k) * v)
            verts.append((q[0] / 1000, -q[2] / 1000, q[1] / 1000))
    faces = [(j, (j + 1) % k, k + (j + 1) % k, k + j) for j in range(k)]
    me_ = bpy.data.meshes.new("antitip")
    me_.from_pydata(verts, [], faces)
    ob_ = bpy.data.objects.new("antitip", me_)
    sc.collection.objects.link(ob_)
    for nm, col, met in (("tube", a.get("col", (0.05, 0.05, 0.055)), 0.6),):
        m = bpy.data.materials.new(nm)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Metallic"].default_value = met
        b.inputs["Roughness"].default_value = 0.35
        me_.materials.append(m)
    wr, ww = a.get("wheel", (24, 18))
    for rr, w, col in ((wr, ww, (0.04, 0.04, 0.045)), (wr * 0.5, ww + 4, (0.55, 0.56, 0.6))):
        bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=rr / 1000, depth=w / 1000,
                                            location=(p1[0] / 1000, -p1[2] / 1000, p1[1] / 1000), rotation=(math.pi / 2, 0, 0))
        ob = bpy.context.active_object
        m = bpy.data.materials.new("atw")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*col, 1)
        b.inputs["Roughness"].default_value = 0.5
        ob.data.materials.append(m)
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))


def attach_glb(a):
    """Отдельная модель GLB, пристёгнутая к коляске (подушка ROHO на сиденье XDT): правки edit в осях glTF, затем
    перенос в оси игры (origin -> pos, scale, rot) — параметры и общий код в attach_glb.py (тот же перенос делает
    tripo_label.py для модели игры)."""
    import bmesh
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from attach_glb import attach_matrix, glb_path, in_box
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path(a))
    new = [o for o in set(bpy.data.objects) - before]
    B2G = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))           # Blender -> glTF
    for o in [o for o in new if o.type == "MESH"]:
        Mg = B2G @ o.matrix_world                                                     # локальные -> glTF
        Mgi = Mg.inverted()
        for e in a.get("edit") or []:
            bm = bmesh.new()
            bm.from_mesh(o.data)
            P = np.array([tuple(Mg @ v.co) for v in bm.verts])
            sel = in_box(P, e["box"])
            if e.get("clone") is not None:                # копия граней коробки со сдвигом (UV — те же)
                src = [f for f in bm.faces if all(sel[v.index] for v in f.verts)]
                ret = bmesh.ops.duplicate(bm, geom=src)
                dv = Vector(e["clone"])
                for v in [g for g in ret["geom"] if isinstance(g, bmesh.types.BMVert)]:
                    v.co = Mgi @ (Mg @ v.co + dv)
                print("пристёгнутая модель: скопировано граней", len(src), o.name)
            elif e.get("flat") is not None:               # прижать вершины коробки к плоскости (лишний ниппель)
                ax, val = e["flat"]
                bm.verts.ensure_lookup_table()
                for i in np.nonzero(sel)[0]:
                    g = Mg @ bm.verts[i].co
                    g[int(ax)] = val
                    bm.verts[i].co = Mgi @ g
                if e.get("col") is not None:
                    m = bpy.data.materials.new("attach_flat")
                    m.use_nodes = True
                    b = m.node_tree.nodes["Principled BSDF"]
                    b.inputs["Base Color"].default_value = (*e["col"], 1)
                    b.inputs["Roughness"].default_value = 0.8
                    o.data.materials.append(m)
                    mi = len(o.data.materials) - 1
                    for f in bm.faces:
                        if all(sel[v.index] for v in f.verts):
                            f.material_index = mi
                print("пристёгнутая модель: прижато вершин", int(sel.sum()), o.name)
            bm.to_mesh(o.data)
            bm.free()
            o.data.update()
        if a.get("mat"):                                  # свой матовый материал вместо текстуры модели
            m = bpy.data.materials.new("attach")
            m.use_nodes = True
            b = m.node_tree.nodes["Principled BSDF"]
            b.inputs["Base Color"].default_value = (*a["mat"].get("col", (0.06, 0.06, 0.065)), 1)
            b.inputs["Roughness"].default_value = a["mat"].get("rough", 0.8)
            o.data.materials.clear()
            o.data.materials.append(m)
    G2B = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))) @ Matrix.Scale(0.001, 4)
    T = G2B @ Matrix(attach_matrix(a).tolist()) @ B2G
    for o in new:
        if o.parent is None:
            o.matrix_world = T @ o.matrix_world


# ---------- модель ----------
if d.get("glb"):
    import_glb(d["glb"], d["glb_matrix"], d.get("recolor"))
    if d.get("move"):
        move_parts(d["move"])
    if os.environ.get("WB_CULL"):                      # проверка: с отсечением задних граней видны дыры/вывернутые нормали
        for m_ in bpy.data.materials:
            m_.use_backface_culling = True
    if d.get("paint"):
        paint_parts(d["paint"])
    if d.get("matte"):
        matte_fix(d["matte"])
    if d.get("spokes"):
        fix_spokes(d["spokes"])
    if d.get("split_plates"):
        split_plates(d["split_plates"])
    if d.get("mag"):
        fix_mag(d["mag"])
    for cl in d.get("clones") or []:
        clone_parts(cl)
    for at in d.get("antitips") or []:
        add_antitip(at)
    for t in d.get("tubes") or []:
        add_tube(t)
    if d.get("slotted_plates"):
        slotted_plates(d["slotted_plates"])
    for h in d.get("hubs") or []:
        add_hub(h)
    for a in d.get("attach") or []:
        attach_glb(a)
    if os.environ.get("WB_EXPORT"):                    # исправленная копия модели (glb_fixed.py): без рендера
        bpy.ops.object.select_all(action="DESELECT")
        for o in sc.objects:
            o.select_set(o.type == "MESH")
        bpy.ops.export_scene.gltf(filepath=os.environ["WB_EXPORT"], export_format="GLB", use_selection=True)
        print("exported", os.environ["WB_EXPORT"], flush=True)
        sys.exit(0)
V = np.asarray(d["verts"], dtype=np.float64)
VB = np.c_[V[:, 0], -V[:, 2], V[:, 1]] / 1000.0          # мм -> м, оси Blender
tris, fcol, fmet, fpart = [], [], [], []
parts = {}
for idx, part, col, met in d["faces"]:
    pid = parts.setdefault(part, len(parts))
    for j in range(1, len(idx) - 1):
        tris.append((idx[0], idx[j], idx[j + 1]))
        fcol.append(col); fmet.append(met); fpart.append(pid)
T = np.asarray(tris, dtype=np.int64)
C = np.asarray(fcol, dtype=np.float64) / 255.0
# плавный цвет: для каждого угла — среднее цветов граней вокруг вершины той же детали и близкого цвета
nv = len(VB)
corner_col = np.zeros((len(T), 3, 3))
by_vert = [[] for _ in range(nv)]
for fi, t in enumerate(T):
    for v in t:
        by_vert[v].append(fi)
fpart = np.asarray(fpart)
for fi, t in enumerate(T):
    for k, v in enumerate(t):
        nb = [g for g in by_vert[v] if fpart[g] == fpart[fi] and np.abs(C[g] - C[fi]).max() < 0.22]
        corner_col[fi, k] = C[nb].mean(0) if nb else C[fi]
me = bpy.data.meshes.new(name)
me.from_pydata(VB.tolist(), [], T.tolist())
me.update()
attr = me.color_attributes.new("col", "BYTE_COLOR", "CORNER")
rgba = np.c_[corner_col.reshape(-1, 3), np.ones(len(T) * 3)]
attr.data.foreach_set("color_srgb", rgba.ravel().astype(np.float32))
ob = bpy.data.objects.new(name, me)
if not d.get("glb"):
    sc.collection.objects.link(ob)
if not d.get("glb"):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
BEVEL = 0 if d.get("glb") else float(os.environ.get("WB_BEVEL", "0"))            # мм: скруглить рёбра «коробок» (наши электроколяски)
if BEVEL > 0:
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.remove_doubles(threshold=0.0008)           # грани-«ящики» сшить, иначе фаске нечего скруглять
    bpy.ops.object.mode_set(mode="OBJECT")
    bv = ob.modifiers.new("bevel", "BEVEL")
    bv.width = BEVEL / 1000.0
    bv.segments = 3
    bv.limit_method = "ANGLE"
    bv.angle_limit = math.radians(50)
    bv.harden_normals = False
    bv.profile = 0.6
if not d.get("glb"):
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(35))


def material(nm, metal):
    m = bpy.data.materials.new(nm)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    ca = nt.nodes.new("ShaderNodeVertexColor")
    ca.layer_name = "col"
    nt.links.new(ca.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Metallic"].default_value = 0.75 if metal else 0.0
    bsdf.inputs["Roughness"].default_value = 0.32 if metal else 0.55
    return m


me.materials.append(material("paint", False))
me.materials.append(material("metal", True))
me.polygons.foreach_set("material_index", np.asarray(fmet, dtype=np.int32))
me.update()

# ---------- свет ----------
sc.render.engine = "BLENDER_EEVEE_NEXT"
sc.eevee.taa_render_samples = 48
sc.render.film_transparent = True
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"
sc.eevee.use_raytracing = True                            # мягкие затенения в щелях (как AO)
world = bpy.data.worlds.new("w")
sc.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.62, 0.66, 1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value = float(os.environ.get("WB_AMB", "0.32"))


def light(kind, energy, loc, size, color=(1, 1, 1)):
    ld = bpy.data.lights.new(kind + str(energy), kind)
    ld.energy = energy
    ld.color = color
    if kind == "AREA":
        ld.size = size
    else:
        ld.angle = math.radians(size)
    lo = bpy.data.objects.new(ld.name, ld)
    sc.collection.objects.link(lo)
    lo.location = loc
    lo.rotation_euler = (Vector((0, 0, 0.55)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return lo


light("SUN", float(os.environ.get("WB_SUN", "2.2")), (2.0, -1.5, 3.0), 8, (1.0, 0.97, 0.92))      # ключевой, тёплый, мягкая тень
light("AREA", 110, (-2.2, 2.0, 1.6), 2.5, (0.85, 0.9, 1.0))     # заполняющий, холодный
light("AREA", 90, (-0.6, -2.6, 2.4), 2.0)                       # контровой

# ---------- камера как в игре ----------
W, H, s = d["W"], d["H"], d["s"]
px, py, pz = d["pivot"]
cam_d = bpy.data.cameras.new("cam")
cam_d.sensor_fit = "VERTICAL"
cam_d.sensor_height = 36.0
cam_d.lens = 36.0 * 2600.0 * s / H
cam_d.shift_y = 0.04                                    # при VERTICAL — в долях высоты: центр на 0,54 H
cam_d.clip_start, cam_d.clip_end = 0.05, 20
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.resolution_percentage = 100
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGBA"


def g2b(x, y, z):                                          # оси игры -> Blender
    return Vector((x, -z, y))


p = d["pitch"]
cp, sp = math.cos(p), math.sin(p)
for i, yaw in enumerate(d["yaws"]):
    if only is not None and i not in only:
        continue
    cy, sy = math.cos(yaw), math.sin(yaw)
    right = g2b(cy, 0, sy)
    up = g2b(sp * sy, cp, -sp * cy)
    back = g2b(-cp * sy, sp, cp * cy)
    pos = g2b(px - 2600 * cp * sy, py + 2600 * sp, pz + 2600 * cp * cy) / 1000.0
    M = Matrix(((right.x, up.x, back.x, pos.x), (right.y, up.y, back.y, pos.y),
                (right.z, up.z, back.z, pos.z), (0, 0, 0, 1)))
    cam.matrix_world = M
    sc.render.filepath = os.path.join(out, f"{name}_{i:02d}.png")
    bpy.ops.render.render(write_still=True)
    print("frame", i, flush=True)
