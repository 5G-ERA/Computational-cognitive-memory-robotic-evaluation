#!/usr/bin/env python3
"""Registros del G1 EN EL PUNTO PREVIO, luz normal, con las cantidades con nombre del Summit simulado (23-nov-2026, F42b).
Travesias reales con la pila comun desde el 11-nov. Instante: evento door_frozen si lo hay (parada); si no, ultimo tic ENG-AL*.
Se EXCLUYEN los bloques guardados sin abrir (G17_B_*, G18_B_*): solo se lee su campo arm para saltarlos."""
import glob, json, math, os, re, statistics as st
DS = "/home/ros/Documents/g1_pila_comun/dataset"; CX, CY, EJE = -3.90, 1.25, 135.0
out, salt = [], 0
for f in sorted(glob.glob(DS + "/202611*_ours_[AB].json")):
    try: d = json.load(open(f))
    except Exception: continue
    if d.get("env") != "real" or d.get("sim_id"): continue
    arm = str(d.get("arm") or "")
    if re.match(r"^G1[78]_B_", arm): salt += 1; continue
    s = d.get("samples") or []
    al = [i for i, m in enumerate(s) if str(m.get("phase")).startswith("ENG-AL")]
    if not al: continue
    fz = [e for e in d["events"] if isinstance(e, dict) and e.get("kind") == "door_frozen"]
    if fz:
        tf = fz[-1].get("t"); i1 = max(i for i, m in enumerate(s) if m["t"] <= tf)
    else:
        i1 = al[-1]
    w = [m for m in s[:i1 + 1] if m["t"] >= s[i1]["t"] - 1.0]
    sent = "A_a_B" if d["label"] == "B" else "B_a_A"
    ang = math.radians(EJE if sent == "A_a_B" else EJE - 180.0); ux, uy = math.cos(ang), math.sin(ang)
    def rel(m):
        dx, dy = m["x"] - CX, m["y"] - CY
        return dx * ux + dy * uy, -dx * uy + dy * ux, (math.radians(m["yaw"]) - ang + math.pi) % (2 * math.pi) - math.pi
    R = [rel(m) for m in w]
    rec = sum(math.hypot(w[i]["x"] - w[i-1]["x"], w[i]["y"] - w[i-1]["y"]) for i in range(1, len(w)))
    dt = w[-1]["t"] - w[0]["t"]
    cl = [min(x for x in (m.get("clearance_m"), m.get("clearL_m"), m.get("clearR_m")) if isinstance(x, (int, float))) for m in w]
    kinds = {e.get("kind") for e in d["events"] if isinstance(e, dict)}
    il = [m["illum_b"] for m in w if isinstance(m.get("illum_b"), (int, float))]
    cp = [m["carpet_pct"] for m in w if isinstance(m.get("carpet_pct"), (int, float))]
    out.append({"id": os.path.basename(f)[:15], "arm": arm, "sentido": sent, "parada": bool(fz),
                "cantidades": {"pose_history_speed_mps": round(rec / dt, 3) if dt > 0 else 0.0,
                               "footprint_to_nearest_return_m": round(st.median(cl), 3),
                               "relative_heading_rad": round(st.median(x[2] for x in R), 3),
                               "lateral_position_m": round(st.median(x[1] for x in R), 3),
                               "axial_position_centre_m": round(st.median(x[0] for x in R), 3)},
                "observaciones": {"illum_b": round(st.median(il), 1) if il else None, "carpet_pct": round(st.median(cp), 3) if cp else None},
                "referencia": {"cruzo": bool(kinds & {"door_crossed", "door_crossed_geom"}), "result": d.get("result")}})
json.dump({"version": "registros_g1_previo (F42b)", "saltados_guardados": salt, "registros": out}, open("registros_g1_previo.json", "w"), ensure_ascii=False, indent=1)
print("registros en el punto previo:", len(out), "| guardados saltados:", salt, "| con parada:", sum(r["parada"] for r in out),
      "| cruzaron:", sum(r["referencia"]["cruzo"] for r in out), "| luz min %.0f" % min(r["observaciones"]["illum_b"] or 999 for r in out))
import collections
print(collections.Counter(r["id"][:8] for r in out), collections.Counter(r["sentido"] for r in out))
for k in out[0]["cantidades"]:
    v = [r["cantidades"][k] for r in out]; print("%-32s min %.2f med %.2f max %.2f" % (k, min(v), st.median(v), max(v)))
