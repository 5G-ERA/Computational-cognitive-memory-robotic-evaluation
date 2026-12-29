#!/usr/bin/env python3
"""Por travesía: recuentos de mensajes clave del registro de Nav2, tiempo de control y fracción de ciclos tarde,
y la secuencia de sucesos (sin los avisos de ritmo, que se cuentan por tramo). Sólo lectura."""
import re, glob, os, collections, datetime
base = os.path.expanduser("~/summit_sesiones/sombra/sombra_20261217/robusto")
ansi = re.compile(r"\x1b\[[0-9;]*m")
CLAVES = [("ritmo", "missed its desired rate"), ("bt_tick", "tick rate"), ("tf_extrap", "Extrapolation Error"),
          ("laser_local", "local_costmap]: The /robot/top_laser/scan observation buffer"), ("laser_global", "global_costmap]: The /robot/top_laser/scan observation buffer"),
          ("sin_tray", "[DWBLocalPlanner]: No valid trajectories"), ("choca", "Trajectory Hits Obstacle"), ("oscila", "is oscillating"),
          ("sin_progreso", "Failed to make progress"), ("paciencia", "Controller patience exceeded"),
          ("plan_falla", "failed to generate a valid path"), ("timeout_fp", "goal request for follow_path"), ("timeout_plan", "goal request for compute_path_to_pose"),
          ("goal_failed", "Goal failed"), ("reached", "Reached the goal"), ("nuevo_camino", "Passing new path")]
def t(l):
    m = re.match(r"(\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d)\.(\d+)Z", l)
    return datetime.datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S").timestamp() + float("0." + m.group(2)) if m else None
ID = {}
print("travesia\t" + "\t".join(k for k, _ in CLAVES) + "\tcontrol_s\tfrac_tarde")
seqs = {}
for d in sorted(glob.glob(base + "/robusto_20261217_*")):
    f = d + "/nav2_contenedor.log"; ids = open(d + "/ID_SOMBRA.txt").read().strip() if os.path.exists(d + "/ID_SOMBRA.txt") else "T28?"
    if not os.path.exists(f): print(ids + "\t(sin registro de Nav2 guardado)"); continue
    c = collections.Counter(); ctrl = 0.0; t0 = None; seq = []; tramo = collections.Counter(); ult = None
    for l in open(f, errors="replace"):
        l = ansi.sub("", l.rstrip("\n")); ts = t(l)
        if ts is None: continue
        for k, s in CLAVES:
            if s in l: c[k] += 1
        if "begin computing control effort" in l: t0 = ts; tramo = collections.Counter()
        if "missed its desired rate" in l: tramo["ritmo"] += 1; continue
        if "tick rate" in l or "Passing new path" in l: tramo[("bt" if "tick" in l else "camino")] += 1; continue
        fin = ("Reached the goal" in l) or ("[follow_path] [ActionServer] Aborting handle" in l) or ("Failed to make progress" in l) or ("Controller patience exceeded" in l)
        if fin and t0 is not None:
            ctrl += ts - t0; seq.append("      (tramo de control %.1f s · ritmo tarde %d · ticks BT tarde %d · caminos nuevos %d → %.0f %% de ciclos tarde)" % (ts - t0, tramo["ritmo"], tramo["bt"], tramo["camino"], 100 * tramo["ritmo"] / max(1, (ts - t0) * 20))); t0 = None
        m = re.match(r"\S+Z \[([^\]]+)\] \[(\w+)\]\s+(?:\[[0-9.]+\] )?\[([^\]]+)\]: (.*)", l)
        if not m: continue
        proc, niv, nodo, msg = m.groups()
        if niv == "INFO" and not any(s in msg for s in ("Begin navigating", "Reached the goal", "Goal succeeded", "begin computing", "Received", "clear", "Clear")): continue
        hh = datetime.datetime.utcfromtimestamp(ts + 3600).strftime("%H:%M:%S")
        clave = (nodo.split(".")[-1][:22], re.sub(r"\d+\.\d{3,}", "N", msg)[:120])
        if ult and ult[0] == clave: ult[1] += 1; continue
        if ult and ult[1] > 1: seq[-1] += "  ×%d" % ult[1]
        seq.append("   %s %-5s %-22s %s" % (hh, niv, clave[0], clave[1])); ult = [clave, 1]
    if ult and ult[1] > 1: seq[-1] += "  ×%d" % ult[1]
    print(ids + "\t" + "\t".join(str(c[k]) for k, _ in CLAVES) + "\t%.0f\t%.2f" % (ctrl, c["ritmo"] / max(1.0, ctrl * 20)))
    seqs[ids] = seq
for i, s in seqs.items():
    print("\n######## %s (hora CET del robot)" % i); print("\n".join(s))
