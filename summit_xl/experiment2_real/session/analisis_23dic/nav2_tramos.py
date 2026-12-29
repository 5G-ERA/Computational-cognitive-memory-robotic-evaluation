#!/usr/bin/env python3
"""23-dic-2026 · tramos de Nav2 de la sesion real de hoy, de los registros nav2_contenedor_Tnn.log.
Solo imprime AGREGADOS y, por travesia, duraciones y recuentos: ninguna coordenada (hay paradas pedidas por el modelo)."""
import re, sys, glob, os, math, statistics as st, json
L = sys.argv[1]
SIN_MODELO = {"T52", "T54", "T58"}            # bancos sin modelo: se pueden leer
DESDE_A = ["T52", "T54", "T55", "T56", "T58", "T59", "T61", "T63", "T64", "T65", "T66", "T67", "T68"]
rb = re.compile(r"\[(\d+\.\d+)\] \[robot\.bt_navigator\]: Begin navigating from current location \((-?[\d.]+), (-?[\d.]+)\) to \((-?[\d.]+), (-?[\d.]+)\)")
rf = re.compile(r"\[(\d+\.\d+)\] \[robot\.controller_server\]: Failed to make progress")
rg = re.compile(r"\[(\d+\.\d+)\] \[robot\.(?:bt_navigator|controller_server)\]: (?:Goal succeeded|Reached the goal)")
rr = re.compile(r"Control loop missed its desired rate of ([\d.]+)Hz\. Current loop rate is ([\d.]+) ?Hz", re.I)
rp = re.compile(r"\[(\d+\.\d+)\] \[robot\.controller_server\]: Passing new path to controller")
tot = dict(tramos=0, abort=0, ok=0, sin_fin=0); dist_abort = []; dur_abort = []; dur_ok = []; ritmo = {}; tasas = []
filas = []
for T in sorted(os.path.basename(f)[len("nav2_contenedor_"):-4] for f in glob.glob(L + "/nav2_contenedor_T*.log")):
    txt = open(L + "/nav2_contenedor_%s.log" % T, errors="replace").read().split("\n")
    legs = []; cur = None; nr = 0
    for l in txt:
        m = rr.search(l)
        if m or "Control loop missed" in l:
            nr += 1
            if m: tasas.append(float(m.group(2)))
        m = rb.search(l)
        if m:
            if cur: legs.append(cur)
            cur = dict(t0=float(m.group(1)), ini=(float(m.group(2)), float(m.group(3))), obj=(float(m.group(4)), float(m.group(5))), fin=None, tf=None, tpath=None)
            continue
        if cur is None: continue
        m = rp.search(l)
        if m and cur["fin"] is None: cur["tpath"] = float(m.group(1))
        m = rf.search(l)
        if m and cur["fin"] is None: cur["fin"] = "abort"; cur["tf"] = float(m.group(1)); continue
        m = rg.search(l)
        if m and cur["fin"] is None: cur["fin"] = "ok"; cur["tf"] = float(m.group(1))
    if cur: legs.append(cur)
    ritmo[T] = nr
    if T not in DESDE_A:
        filas.append("%s · no sale de A o no arranca · tramos %d · avisos de ritmo %d" % (T, len(legs), nr)); continue
    des = []
    for i, g in enumerate(legs):
        tot["tramos"] += 1
        if g["fin"] == "abort":
            tot["abort"] += 1; dur_abort.append(g["tf"] - g["t0"])
            if i + 1 < len(legs):
                n = legs[i + 1]["ini"]; d = math.hypot(n[0] - g["obj"][0], n[1] - g["obj"][1]); dist_abort.append(d)
                des.append("aborta a los %.0f s, a %.2f m del objetivo" % (g["tf"] - g["t0"], d))
            else:
                des.append("aborta a los %.0f s" % (g["tf"] - g["t0"]))
        elif g["fin"] == "ok":
            tot["ok"] += 1; dur_ok.append(g["tf"] - g["t0"]); des.append("llega en %.0f s" % (g["tf"] - g["t0"]))
        else:
            tot["sin_fin"] += 1; des.append("sin final en el registro")
    filas.append("%s%s · %d tramos: %s · avisos de ritmo %d" % (T, " (sin modelo)" if T in SIN_MODELO else "", len(legs), "; ".join(des), nr))
print("\n".join(filas))
print()
print("TOTAL desde A: %(tramos)d tramos · %(abort)d abortados por falta de progreso · %(ok)d llegados · %(sin_fin)d sin final" % tot)
if dur_abort: print("segundos hasta el aborto: min %.0f · mediana %.0f · max %.0f (n %d)" % (min(dur_abort), st.median(dur_abort), max(dur_abort), len(dur_abort)))
if dur_ok: print("segundos hasta llegar: min %.0f · mediana %.0f · max %.0f (n %d)" % (min(dur_ok), st.median(dur_ok), max(dur_ok), len(dur_ok)))
if dist_abort:
    print("distancia al objetivo al abortar (del arranque del tramo siguiente; n %d): min %.2f · mediana %.2f · max %.2f m · a <= 0,10 m: %d · a <= 0,20 m: %d · a <= 0,30 m: %d" % (
        len(dist_abort), min(dist_abort), st.median(dist_abort), max(dist_abort), sum(d <= 0.10 for d in dist_abort), sum(d <= 0.20 for d in dist_abort), sum(d <= 0.30 for d in dist_abort)))
da = [ritmo[t] for t in DESDE_A]
print("avisos de ritmo del controlador por travesia desde A: min %d · mediana %d · max %d · suma %d" % (min(da), st.median(da), max(da), sum(da)))
if tasas: print("ritmo real cuando avisa (Hz; pedido 20): min %.1f · mediana %.1f · max %.1f (n %d)" % (min(tasas), st.median(tasas), max(tasas), len(tasas)))
json.dump(dict(tot=tot, dist_abort=dist_abort, dur_abort=dur_abort, dur_ok=dur_ok, ritmo=ritmo), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "nav2_tramos.json"), "w"))
