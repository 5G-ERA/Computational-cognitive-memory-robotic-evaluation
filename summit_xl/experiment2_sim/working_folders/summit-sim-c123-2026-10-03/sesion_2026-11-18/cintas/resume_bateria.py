#!/usr/bin/env python3
"""Resume una bateria del gemelo: por travesia, si llego, colisiones, espera en la parada, de congelar a cruzar,
y la pose VERDADERA al congelar respecto al eje verdadero de la puerta (135 grados)."""
import json, math, os, sys, collections
D = os.path.expanduser("~/Documents/g1_pila_parada"); out = sys.argv[1]
CX, CY, EJE = -3.90, 1.25, 135.0
ux, uy = math.cos(math.radians(EJE)), math.sin(math.radians(EJE))
ag = collections.defaultdict(list)
for l in open(os.path.join(D, out, "RUNS.txt")):
    p = l.split()
    if len(p) < 5: continue
    cond, dest, et, rc, f = p[:5]
    try: d = json.load(open(os.path.join(D, f)))
    except Exception as e: print(et, "sin datos", e); continue
    if d.get("arm") != et: print(et, "el ultimo fichero no es de esta travesia (%s)" % d.get("arm")); continue
    S = d.get("samples") or []; ev = d.get("events") or []
    sgn = 1.0 if dest == "B" else -1.0
    fz = [e for e in ev if e["kind"] == "door_frozen"]; cr = [e["t"] for e in ev if e["kind"] == "door_crossed"]
    col = sum(1 for e in ev if e["kind"] == "collision")
    r = {"ok": d.get("result") == "reached", "dur": d.get("duration_s") or 0, "col": col, "ncol": d.get("ncol", d.get("collisions"))}
    if fz:
        e = fz[0]; hm = EJE if sgn > 0 else ((EJE + 360) % 360 - 180)
        r["giro"] = (e["yaw"] - hm + 180) % 360 - 180
        r["lat"] = (-(e["x"] - CX) * uy + (e["y"] - CY) * ux) * sgn
        r["dist"] = abs((e["x"] - CX) * ux + (e["y"] - CY) * uy)
        r["espera"] = e.get("espera_s"); r["cruce"] = (cr[0] - e["t"]) if cr else None
        r["t_fz"] = e["t"]
    eg = [e["t"] for e in ev if e["kind"] == "door_engage"]
    r["eng_a_fz"] = (fz[0]["t"] - eg[0]) if (fz and eg) else None
    ph = collections.Counter(str(s.get("phase")) for s in S)
    r["brk"] = sum(v for k, v in ph.items() if k.startswith("BRK"))
    ag[cond].append(r)
    print("%-26s %s %5.0fs col=%d brk=%-3d %s" % (et, "llega" if r["ok"] else "NO   ", r["dur"], col, r["brk"],
          ("giro %+5.1f lat %+.2f dist %.2f | enganche->congela %4.1fs | congela->cruza %s" % (r["giro"], r["lat"], r["dist"], r["eng_a_fz"] or -1, ("%4.1fs" % r["cruce"]) if r["cruce"] is not None else " ?  ")) if fz else "SIN congelar"))
print()
med = lambda L: (sorted(L)[len(L) // 2] if L else float("nan"))
for c, R in ag.items():
    F = [r for r in R if "giro" in r]
    print("%-11s n=%d llegan=%d congelan=%d colisiones=%d frenos=%d | |giro| med %.1f max %.1f | |lat| med %.2f max %.2f | enganche->congela med %.1fs | congela->cruza med %.1fs | total med %.0fs"
          % (c, len(R), sum(r["ok"] for r in R), len(F), sum(r["col"] for r in R), sum(r["brk"] for r in R),
             med([abs(r["giro"]) for r in F]), max([abs(r["giro"]) for r in F] or [float("nan")]),
             med([abs(r["lat"]) for r in F]), max([abs(r["lat"]) for r in F] or [float("nan")]),
             med([r["eng_a_fz"] for r in F if r["eng_a_fz"] is not None]), med([r["cruce"] for r in F if r["cruce"] is not None]), med([r["dur"] for r in R])))
