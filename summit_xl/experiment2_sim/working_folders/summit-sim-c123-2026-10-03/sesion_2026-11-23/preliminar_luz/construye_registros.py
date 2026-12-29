#!/usr/bin/env python3
"""Registros PRELIMINARES por travesia para el efecto de la luz en el G1 (23-nov-2026).

Desarrollo, no confirmatorio: travesias historicas reales A<->B, sin parada en el punto previo. El registro se toma
al ARRANQUE (muestras hasta que el robot ha recorrido 1,0 m, o toda la pierna si no llego a recorrerlo), porque las
travesias que no cruzaron con poca luz se pararon antes del punto previo. El resultado (cruzo / no cruzo) sale de los
eventos door_crossed / door_crossed_geom y NO entra en el registro que vera el modelo.

Se EXCLUYEN los bloques guardados sin abrir (G17_B_*, G18_B_*): no se lee su contenido, solo el campo arm para saltarlos.
Lee dataset/ de la pila comun; no escribe alli.
"""
import glob, hashlib, json, math, os, re, statistics as st, sys
DS = "/home/ros/Documents/g1_pila_comun/dataset"
GUARDADOS = re.compile(r"^G1[78]_B_")
CAMPOS = ["illum_b", "carpet_pct", "cov_blind", "cov_missing", "loc_conf", "laser_trust", "scan_fresh", "clearL_m", "clearR_m", "clearance_m"]
def med(v):
    v = [x for x in v if isinstance(x, (int, float)) and x == x]
    return round(st.median(v), 3) if v else None
regs, saltados = [], 0
for f in sorted(glob.glob(DS + "/2026*_ours_[AB].json")):
    try: d = json.load(open(f))
    except Exception: continue
    if d.get("env") != "real" or d.get("sim_id"): continue
    if GUARDADOS.match(str(d.get("arm") or "")): saltados += 1; continue
    s = d.get("samples") or []
    if len(s) < 10: continue
    g = d.get("goal") or {}
    try: d0 = math.hypot(g["x"] - s[0]["x"], g["y"] - s[0]["y"])
    except Exception: continue
    if d0 <= 3.0: continue
    rec, w = 0.0, []
    for i, m in enumerate(s):
        if i:
            try: rec += math.hypot(m["x"] - s[i-1]["x"], m["y"] - s[i-1]["y"])
            except Exception: pass
        w.append(m)
        if rec >= 1.0: break
    kinds = {e.get("kind") for e in d.get("events", []) if isinstance(e, dict)}
    cruzo = bool(kinds & {"door_crossed", "door_crossed_geom"})
    tid = os.path.basename(f)[:15]
    obs = {k: med([m.get(k) for m in w]) for k in CAMPOS}
    regs.append({
        "id": tid, "sesion": tid[:8], "sentido": "A_a_B" if d["label"] == "B" else "B_a_A",
        "observaciones": obs, "recorrido_ventana_m": round(rec, 2), "muestras_ventana": len(w),
        "config": {"meta2": bool(d.get("meta2_enabled")), "arm": d.get("arm"), "git": (d.get("git") or {}).get("sha")},
        "referencia": {"cruzo": cruzo, "result": d.get("result"),
                       "llego_al_punto_previo": any(str(m.get("phase")).startswith("ENG-AL") for m in s)},
        "sha256_run": hashlib.sha256(open(f, "rb").read()).hexdigest()})
con = [r for r in regs if r["observaciones"]["illum_b"] is not None]
ses = sorted({r["sesion"] for r in con})
part = {x: ("calibracion" if i % 2 == 0 else "prueba") for i, x in enumerate(ses)}   # regla fijada antes de mirar el reparto
for r in con: r["particion"] = part[r["sesion"]]
json.dump({"version": "preliminar_luz v0.1", "regla_particion": "sesiones con luz apuntada en orden cronologico: posiciones pares (0,2,4...) calibracion, impares prueba",
           "excluidos_guardados_sin_abrir": saltados, "sin_luz_apuntada": len(regs) - len(con), "registros": con},
          open("registros_preliminar_luz.json", "w"), ensure_ascii=False, indent=1)
def b(l): return "<60" if l < 60 else "60-85" if l < 85 else "85-99" if l < 99 else ">=99"
print("registros con luz:", len(con), "| sin luz apuntada:", len(regs) - len(con), "| guardados saltados:", saltados, "| sesiones:", len(ses))
for p in ("calibracion", "prueba"):
    t = {}
    for r in con:
        if r["particion"] == p:
            k = (b(r["observaciones"]["illum_b"]), "cruzo" if r["referencia"]["cruzo"] else "no")
            t[k] = t.get(k, 0) + 1
    print(p, sum(t.values()), {k: t[k] for k in sorted(t)})
print("parados (<0,3 m en la ventana):", sum(1 for r in con if r["recorrido_ventana_m"] < 0.3))
