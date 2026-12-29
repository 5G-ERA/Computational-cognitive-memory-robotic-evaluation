#!/usr/bin/env python3
"""Sólo lectura. (1) tiempo de control y fracción de ciclos tarde por travesía y por tramo; (2) demoras del guion alrededor de
cada objetivo de Nav2; (3) secuencia de poses (feedback de la acción) y de velocidades mandadas en cada cruce (T22–T25) y
en el primer intento A→parada de cada travesía."""
import re, glob, os, math, datetime, statistics as st
S = os.path.expanduser("~/summit_sesiones/sombra/sombra_20261217")
ansi = re.compile(r"\x1b\[[0-9;]*m")
CX, CY, EJE = 1.779, -4.217, math.radians(-96.6)          # valores por defecto de sp_plano() del guion
def plano(x, y): return (x - CX) * math.cos(EJE) + (y - CY) * math.sin(EJE)
def lado(x, y):  return -(x - CX) * math.sin(EJE) + (y - CY) * math.cos(EJE)
def tnav(l):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.(\d+)Z", l)
    return datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").timestamp() + float("0." + m.group(2)) + 3600 if m else None
def hms(s): h, m, x = s.split(":"); return int(h) * 3600 + int(m) * 60 + int(x)
def sod(ts): d = datetime.datetime.utcfromtimestamp(ts); return d.hour * 3600 + d.minute * 60 + d.second + d.microsecond / 1e6
def fb(path):
    """feedback de `ros2 action send_goal -f`: lista de (t_nav, x, y, yaw°, resto)"""
    t = open(path, errors="replace").read(); out = []
    for b in t.split("Feedback:")[1:]:
        p = re.search(r"position:\s*\n\s*x: (\S+)\n\s*y: (\S+)", b); o = re.search(r"orientation:\s*\n\s*x: \S+\n\s*y: \S+\n\s*z: (\S+)\n\s*w: (\S+)", b)
        n = re.search(r"navigation_time:\s*\n\s*sec: (\d+)\n\s*nanosec: (\d+)", b); d = re.search(r"distance_remaining: (\S+)", b)
        if not (p and o and n): continue
        z, w = float(o.group(1)), float(o.group(2))
        out.append((int(n.group(1)) + int(n.group(2)) / 1e9, float(p.group(1)), float(p.group(2)), math.degrees(2 * math.atan2(z, w)), float(d.group(1)) if d else float("nan")))
    return out
ids = {}
print("== (1) control y ritmo por travesía (tramo = de «begin computing control effort» al último mensaje del controlador antes del siguiente)")
print("travesia\ttramos\tcontrol_s\tavisos_ritmo\tciclos_a_20Hz\tfrac_tarde\tmediana_frac_tramos_largos")
demoras = []
for d in sorted(glob.glob(S + "/robusto/robusto_20261217_*")):
    idf = d + "/ID_SOMBRA.txt"; i = open(idf).read().strip() if os.path.exists(idf) else "T28"; ids[os.path.basename(d)] = i
    f = d + "/nav2_contenedor.log"
    if not os.path.exists(f): print(i + "\t(sin registro de Nav2)"); continue
    tr = []; cur = None; begins = []; fines = []
    for l in open(f, errors="replace"):
        l = ansi.sub("", l); ts = tnav(l)
        if ts is None: continue
        if "Begin navigating" in l: begins.append(ts)
        if "Goal succeeded" in l or "Goal failed" in l: fines.append(ts)
        if "begin computing control effort" in l: cur = [ts, ts, 0]; tr.append(cur)
        elif cur and "[controller_server]" in l:
            cur[1] = ts
            if "missed its desired rate" in l: cur[2] += 1
    ctrl = sum(b - a for a, b, _ in tr); av = sum(n for *_, n in tr)
    largos = [n / ((b - a) * 20) for a, b, n in tr if b - a >= 5]
    print("%s\t%d\t%.1f\t%d\t%.0f\t%.2f\t%s" % (i, len(tr), ctrl, av, ctrl * 20, av / max(1, ctrl * 20), ("%.2f" % st.median(largos)) if largos else "-"))
    # (2) demoras del guion: cabecera de ir_*.txt → «Begin navigating»; fin de Nav2 → línea de resultado del guion
    res = [hms(m.group(1)) for m in re.finditer(r"^(\d\d:\d\d:\d\d)\s+(?:vano_antes|B): ", open(d + "/log.txt", errors="replace").read(), re.M)]
    cab = sorted(hms(re.search(r"· (\d\d:\d\d:\d\d) ·", open(g, errors="replace").readline()).group(1)) for g in glob.glob(d + "/ir_*.txt"))
    for k, c in enumerate(cab):
        b = next((x for x in begins if sod(x) >= c - 1), None); r = next((x for x in res if x >= c), None)
        fn = next((x for x in fines if b and x >= b), None)
        demoras.append((i, k + 1, (sod(b) - c) if b else None, (r - sod(fn)) if (fn and r) else None, (r - c) if r else None, (fn - b) if (b and fn) else None))
print("\n== (2) demoras del guion por objetivo de Nav2 (s): lanzar→Nav2 empieza · Nav2 acaba→el guion lo apunta · total del guion · duración dentro de Nav2")
print("travesia\tobjetivo\tantes_s\tdespues_s\ttotal_guion_s\tnav2_s")
for i, k, a, b, t, n in demoras: print("%s\t%d\t%s\t%s\t%s\t%s" % (i, k, *("-" if v is None else "%.0f" % v for v in (a, b, t, n))))
A = [a for *_ , in [] ]
aa = [a for _, _, a, _, _, _ in demoras if a is not None]; bb = [b for _, _, _, b, _, _ in demoras if b is not None]
print("mediana antes %.0f s (n=%d) · mediana después %.0f s (n=%d) · suma antes+después en la sesión %.0f s" % (st.median(aa), len(aa), st.median(bb), len(bb), sum(aa) + sum(bb)))
print("\n== (3a) CRUCES (T22–T25): pose del feedback cada ~1 s (plano = centro respecto al plano de la puerta, + = pasado; lado respecto al eje del mapa)")
for g in sorted(glob.glob(S + "/robot_ab/ir_0.362_*")):
    F = fb(g + "/goal.txt"); print("-- %s · %d muestras de feedback" % (os.path.basename(g), len(F)))
    ult = -9
    for t, x, y, yw, dr in F:
        if t - ult >= 1.0 or (t, x, y, yw, dr) == F[-1]:
            print("   t=%5.1f s  (%.2f, %.2f)  yaw %7.1f°  plano %+.2f  lado %+.2f  quedan %.2f" % (t, x, y, yw, plano(x, y), lado(x, y), dr)); ult = t
    V = [tuple(float(v) for v in l.split(",")) for l in open(g + "/cmd_vel_nav.csv") if l.strip() and l[0] in "-0123456789"]
    n = len(V); k = max(1, n // 12)
    print("   velocidades mandadas: %d muestras; por tramos de %d muestras → (vx medio m/s, wz medio rad/s, nº de ceros)" % (n, k))
    print("   " + "  ".join("(%.2f, %+.2f, %d)" % (st.mean(v[0] for v in V[j:j + k]), st.mean(v[5] for v in V[j:j + k]), sum(1 for v in V[j:j + k] if abs(v[0]) < 1e-3 and abs(v[5]) < 1e-3)) for j in range(0, n, k)))
    print("   wz: mín %+.2f máx %+.2f · vx máx %.2f · muestras con vx<0: %d" % (min(v[5] for v in V), max(v[5] for v in V), max(v[0] for v in V), sum(1 for v in V if v[0] < -1e-3)))
print("\n== (3b) A→PARADA, primer intento de cada travesía: pose del feedback cada ~2 s")
prim = {}
for g in sorted(glob.glob(S + "/robot_ab/ir_1.*")):
    hh = os.path.basename(g).split("_")[-1]; prim.setdefault(None, []).append((hh, g))
runs = {"T20": "164440", "T21": "170047", "T22": "171003", "T23": "172218", "T24": "173241", "T25": "181704", "T26": "193649", "T27": "194523", "T28": "195335", "T29": "200059", "T30": "200956"}
for i, hh in runs.items():
    g = [x for x in glob.glob(S + "/robot_ab/ir_1.*_20261217_" + hh)]
    if not g: print("-- %s: sin carpeta" % i); continue
    F = fb(g[0] + "/goal.txt"); print("-- %s · %s · %d muestras" % (i, os.path.basename(g[0]), len(F)))
    ult = -9; s = []
    for t, x, y, yw, dr in F:
        if t - ult >= 2.0 or (t, x, y, yw, dr) == F[-1]: s.append("t%.0f (%.2f,%.2f) %.0f°" % (t, x, y, yw)); ult = t
    print("   " + " · ".join(s))
    # x al cruzar y = -1.0, -1.5, -1.8, -2.1
    cr = []
    for yc in (-1.0, -1.5, -1.8, -2.1, -2.6):
        v = next(((x, yw) for (_, x, y, yw, _) in F if y <= yc), None); cr.append("y%.1f: %s" % (yc, ("x %.2f yaw %.0f°" % v) if v else "no llegó"))
    print("   " + " | ".join(cr))
