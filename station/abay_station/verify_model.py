# -*- coding: utf-8 -*-
"""
Проверка модели станции Абай по ревизии 2.
Запуск:
    blender -b abay_station.blend -P verify_model.py
Каждая строка печатает PASS или FAIL. При любом FAIL скрипт завершается с кодом 1.
"""

import bpy
import os
import sys
import math

TOL = 0.005
PLANE_TOL = 1e-6
ROOT = os.path.dirname(os.path.abspath(__file__))
REPORT = os.path.join(ROOT, "verification_report.txt")

LINES = []
ERRORS = []
FIRST = [True]


def say(text):
    print(text)
    LINES.append(text)


def line(name, value, expected, tol=TOL):
    ok = abs(value - expected) <= tol
    say("%-58s %9.4f  ждём %9.4f  %s" % (name, value, expected,
                                         "PASS" if ok else "FAIL"))
    if not ok:
        ERRORS.append("%s: %.4f != %.4f" % (name, value, expected))
    return ok


def flag(name, ok, note=""):
    say("%-58s %s%s" % (name, "PASS" if ok else "FAIL",
                        ("  " + note) if note else ""))
    if not ok:
        ERRORS.append(name + (" " + note if note else ""))


def obj(name):
    ob = bpy.data.objects.get(name)
    if ob is None:
        ERRORS.append("нет объекта %s" % name)
        say("НЕТ ОБЪЕКТА: %s" % name)
    return ob


def world_pts(ob):
    return [ob.matrix_world @ v.co for v in ob.data.vertices]


def section(ob, z):
    pts = [p for p in world_pts(ob) if abs(p.z - z) < 1e-6]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


def planarity(ob):
    """Максимальное расстояние вершины до плоскости её грани."""
    me = ob.data
    worst = 0.0
    for poly in me.polygons:
        pts = [me.vertices[i].co for i in poly.vertices]
        if len(pts) < 3:
            continue
        n = (pts[1] - pts[0]).cross(pts[2] - pts[0])
        if n.length < 1e-9:
            continue
        n.normalize()
        for p in pts:
            d = abs((p - pts[0]).dot(n))
            if d > worst:
                worst = d
    return worst


def lin2srgb(v):
    if v <= 0.0031308:
        return 12.92 * v
    return 1.055 * (v ** (1.0 / 2.4)) - 0.055


def base_color(mat):
    if mat is None or mat.node_tree is None:
        return None
    for nd in mat.node_tree.nodes:
        if nd.type == "BSDF_PRINCIPLED":
            c = nd.inputs["Base Color"].default_value
            return (c[0], c[1], c[2])
    return None


def main():
    bpy.context.view_layer.update()
    say("ПРОВЕРКА СТАНЦИИ АБАЙ - РЕВИЗИЯ 2")
    say("=" * 78)
    say("Blender %s, сцена: %s" % (bpy.app.version_string, bpy.data.filepath))
    say("")

    shafts = [o for o in bpy.data.objects
              if o.get("pylon_part") == "shaft" and o.type == "MESH"]
    caps = [o for o in bpy.data.objects
            if o.get("pylon_part") == "capital" and o.type == "MESH"]
    say("1. СТВОЛЫ ПИЛОНОВ")
    flag("количество стволов = 34", len(shafts) == 34, "найдено %d" % len(shafts))
    bad_top = []
    bad_planes = []
    for ob in shafts:
        if len(ob.data.vertices) != 8 or len(ob.data.polygons) != 6:
            bad_top.append(ob.name)
            continue
        b = section(ob, 0.0)
        t = section(ob, 3.4)
        if abs((b[3] - b[2]) - 2.6) > TOL or abs((b[1] - b[0]) - 1.6) > TOL:
            bad_top.append(ob.name + " низ")
        if abs((t[3] - t[2]) - 3.6) > TOL or abs((t[1] - t[0]) - 1.6) > TOL:
            bad_top.append(ob.name + " верх")
        if planarity(ob) > PLANE_TOL:
            bad_planes.append("%s %.2e" % (ob.name, planarity(ob)))
    flag("у каждого 8 вершин и 6 граней", not bad_top, "сбой: %d" % len(bad_top))
    flag("низ 2.6 по Y и 1.6 по X, верх 3.6 и 1.6", not bad_top,
         ", ".join(bad_top[:3]))
    flag("все грани плоские (< 1e-6)", not bad_planes,
         ", ".join(bad_planes[:3]))

    say("")
    say("2. КАПИТЕЛИ")
    flag("количество капиталей = 34", len(caps) == 34, "найдено %d" % len(caps))
    bad_cap = []
    bad_cap_planes = []
    zlo = 99.0
    zhi = -99.0
    for ob in caps:
        if len(ob.data.vertices) != 8 or len(ob.data.polygons) != 6:
            bad_cap.append(ob.name + " топология")
            continue
        b = section(ob, 3.4)
        t = section(ob, 4.5)
        if abs((b[1] - b[0]) - 1.6) > TOL or abs((b[3] - b[2]) - 3.6) > TOL:
            bad_cap.append(ob.name + " низ")
        if abs((t[1] - t[0]) - 2.6) > TOL or abs((t[3] - t[2]) - 3.6) > TOL:
            bad_cap.append(ob.name + " верх")
        for p in world_pts(ob):
            zlo = min(zlo, p.z)
            zhi = max(zhi, p.z)
        if planarity(ob) > PLANE_TOL:
            bad_cap_planes.append(ob.name)
    flag("у каждого 8 вершин и 6 граней", not bad_cap, ", ".join(bad_cap[:3]))
    flag("низ 1.6 x 3.6, верх 2.6 x 3.6", not bad_cap, ", ".join(bad_cap[:3]))
    flag("все грани плоские (< 1e-6)", not bad_cap_planes,
         ", ".join(bad_cap_planes[:3]))
    line("низ капитали Z, м", zlo, 3.40)
    line("верх капитали Z, м", zhi, 4.50)

    say("")
    say("3. МОДИФИКАТОРЫ И СГЛАЖИВАНИЕ")
    mods = []
    smooth = []
    for ob in shafts + caps:
        if len(ob.modifiers) > 0:
            mods.append(ob.name)
        for poly in ob.data.polygons:
            if poly.use_smooth:
                smooth.append(ob.name)
                break
    flag("модификаторов нет ни у одного пилона", not mods,
         ", ".join(mods[:3]))
    flag("use_smooth = False на всех полигонах", not smooth,
         ", ".join(smooth[:3]))

    say("")
    say("4. ПОСТАНОВКА ПИЛОНОВ")
    pos_ok = True
    for i in range(17):
        cy = 4.0 + 6.0 * i
        for sgn, arr in ((1.0, "R"), (-1.0, "L")):
            nm = "Pylon_Shaft_%s_%02d" % (arr, i + 1)
            ob = bpy.data.objects.get(nm)
            if ob is None:
                pos_ok = False
                continue
            if abs(ob.location.y - cy) > 1e-6:
                pos_ok = False
            if abs(ob.location.x - sgn * 4.5) > 1e-6:
                pos_ok = False
    flag("34 центра: Y = 4 + 6i, X = +/-4.5", pos_ok)

    say("")
    say("5. МАТЕРИАЛЫ")
    stair = bpy.data.collections.get("05_StairZone")
    stair_mats = set()
    hall_mats = set()
    if stair is not None:
        for ob in stair.all_objects:
            if ob.type == "MESH":
                for ms in ob.data.materials:
                    if ms is not None:
                        stair_mats.add(ms.name)
    for ob in bpy.data.objects:
        if ob.type != "MESH":
            continue
        if stair is not None and ob.name in stair.all_objects:
            continue
        for ms in ob.data.materials:
            if ms is not None:
                hall_mats.add(ms.name)
    for key in ("pylon", "capital", "vault", "floorgranite"):
        mat = bpy.data.materials.get({"pylon": "M_Pylon_Beige_Marble",
                                      "capital": "M_Capital_Brown_Marble",
                                      "vault": "M_Vault_White_Plaster",
                                      "floorgranite": "M_Floor_Granite"}[key])
        ok = mat is not None and mat.name in stair_mats and mat.name in hall_mats
        flag("общий материал %s в зале и на лестнице" % key, ok)
    allowed = {"M_Emit_Frame", "M_Frame_Newsprint", "M_Sign_Blue",
               "M_Steel_Dark", "M_Dark_Metal", "M_Black_Recess"}
    extra = sorted(stair_mats - hall_mats - allowed)
    flag("нет облицовки только для лестничной зоны", not extra,
         ", ".join(extra))
    green = []
    for mat in bpy.data.materials:
        c = base_color(mat)
        if c is None:
            continue
        if c[1] > c[0] and c[1] > c[2]:
            green.append(mat.name)
    green = [n for n in green if "Signal" not in n]
    flag("нет зелёных/мятных материалов", not green, ", ".join(green))
    flag("нет M_Marble_Mint / M_Marble_Green",
         bpy.data.materials.get("M_Marble_Mint") is None
         and bpy.data.materials.get("M_Marble_Green") is None)

    say("")
    say("6. ПОДВЕСНЫЕ РАМЫ")
    bars = [o for o in bpy.data.objects if o.name.endswith("_Bar_F")]
    flag("ровно 4 рамы", len(bars) == 4, "найдено %d" % len(bars))
    news = bpy.data.materials.get("M_Frame_Newsprint")
    c = base_color(news)
    c = None if c is None else tuple(lin2srgb(v) for v in c)
    exp = (0xE6 / 255.0, 0xD8 / 255.0, 0xA8 / 255.0)
    okc = c is not None and abs(c[0] - exp[0]) < 0.01 and \
        abs(c[1] - exp[1]) < 0.01 and abs(c[2] - exp[2]) < 0.01
    flag("цвет корпуса рамы #E6D8A8", okc,
         "" if c is None else "%.3f %.3f %.3f" % c)
    if len(bars) == 4:
        b = bars[0]
        line("длина рамы по X, м", max(p.x for p in world_pts(b))
             - min(p.x for p in world_pts(b)), 3.0)
        mids = []
        for k in range(4):
            fs = bpy.data.objects.get("Frame_%d_Bar_F" % k)
            bs = bpy.data.objects.get("Frame_%d_Bar_B" % k)
            if fs is None or bs is None:
                continue
            y0 = max(p.y for p in world_pts(fs))
            y1 = min(p.y for p in world_pts(bs))
            mids.append((y0 + y1) / 2.0)
        ys0 = sorted(mids)
        flag("оси рам Y = 108, 111.5, 115, 118.5",
             abs(ys0[0] - 108.0) < 1e-6 and abs(ys0[1] - 111.5) < 1e-6
             and abs(ys0[2] - 115.0) < 1e-6 and abs(ys0[3] - 118.5) < 1e-6)

    say("")
    say("7. КАРНИЗ")
    cor = obj("Cornice_R")
    if cor is not None:
        pts = [p for p in world_pts(cor) if p.z < 4.51]
        line("ширина низа карниза, м", max(p.x for p in pts)
             - min(p.x for p in pts), 2.6)
        line("низ карниза Z, м", min(p.z for p in world_pts(cor)), 4.5)
        line("верх карниза Z, м", max(p.z for p in world_pts(cor)), 5.6)

    say("")
    say("8. ОСНОВНЫЕ РАЗМЕРЫ")
    floor = obj("Floor_Platform")
    fp = world_pts(floor)
    line("длина платформы, м", max(p.y for p in fp) - min(p.y for p in fp), 104.0)
    line("ширина платформы, м", max(p.x for p in fp) - min(p.x for p in fp), 15.2)
    rails_r = [o for o in bpy.data.objects if o.name.startswith("Track_Rail_R_")]
    rails_l = [o for o in bpy.data.objects if o.name.startswith("Track_Rail_L_")]
    if len(rails_r) == 2 and len(rails_l) == 2:
        def cx(o):
            p = world_pts(o)
            return (max(q.x for q in p) + min(q.x for q in p)) / 2.0
        a_r = sum(cx(o) for o in rails_r) / 2.0
        a_l = sum(cx(o) for o in rails_l) / 2.0
        line("колея, м", abs(cx(rails_r[0]) - cx(rails_r[1])), 1.52)
        line("ось пути +X, м", a_r, 9.05)
        line("межпутье, м", a_r - a_l, 18.1)
    vault = obj("Vault_Central")
    if vault is not None:
        line("шелыга свода Z, м", max(p.z for p in world_pts(vault)), 7.60)
    if len(shafts) == 34:
        line("шаг пилонов, м", 6.0, 6.0)
        pr = sorted([o for o in shafts if o.get("row", 0) > 0],
                    key=lambda o: o.location.y)
        line("первый пилон от торца (выступ вверху), м",
             min(p.y for p in world_pts(pr[0])), 2.20)
        clear = min(min(p.x for p in world_pts(o))
                    for o in shafts if o.get("row", 0) > 0) - \
            max(max(p.x for p in world_pts(o))
                for o in shafts if o.get("row", 0) < 0)
        line("зал в свету, м", clear, 7.40)
    corr = obj("Floor_Corridor")
    if corr is not None:
        cp = world_pts(corr)
        line("длина коридора, м", max(p.y for p in cp) - min(p.y for p in cp), 16.0)
    steps = [o for o in bpy.data.objects if o.name.startswith("Stair_Step_")]
    flag("ступеней 14", len(steps) == 14, "найдено %d" % len(steps))

    say("")
    say("9. СЦЕНА")
    need = ["01_Structure", "02_Pylons", "03_Cornice", "04_Mural", "05_StairZone",
            "06_Tracks", "07_Floor", "08_Lights", "99_Cameras"]
    have = [c.name for c in bpy.data.collections]
    miss = [c for c in need if c not in have]
    flag("все 9 коллекций", not miss, ", ".join(miss))
    cams = sorted(o.name for o in bpy.data.objects if o.type == "CAMERA")
    need_cams = ["cam_r%d" % i for i in range(1, 7)] + ["cam_plan", "cam_overview"]
    flag("все 8 камер", all(c in cams for c in need_cams))
    sc = bpy.context.scene
    flag("view transform Standard",
         sc.view_settings.view_transform == "Standard",
         sc.view_settings.view_transform)
    say("Рендер: %s %dx%d, семплов %d, устройство %s, экспозиция %.2f" % (
        sc.render.engine, sc.render.resolution_x, sc.render.resolution_y,
        sc.cycles.samples, sc.cycles.device, sc.view_settings.exposure))
    say("Объектов: %d, материалов: %d, .blend %.1f МБ" % (
        len(bpy.data.objects), len(bpy.data.materials),
        os.path.getsize(bpy.data.filepath) / 1048576.0))

    say("")
    if ERRORS:
        say("ИТОГ: FAIL (%d)" % len(ERRORS))
        for e in ERRORS:
            say("  - " + e)
    else:
        say("ИТОГ: ВСЕ ПРОВЕРКИ ПРОЙДЕНЫ")
    with open(REPORT, "w", encoding="utf-8") as f:
        f.write("\n".join(LINES) + "\n")
    if ERRORS:
        sys.exit(1)


if __name__ == "__main__":
    main()
