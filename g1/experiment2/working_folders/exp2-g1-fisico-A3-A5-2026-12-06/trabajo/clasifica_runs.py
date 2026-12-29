"""R4.2 de la ENMIENDA 4: clasifica runs sin mirar desenlaces (ni result ni collisions ni eventos de cruce).
Uso: clasifica_runs.py RUN.json... -> una linea JSON por run."""
import json, math, os, sys
CX, CY, EJE = -3.90, 1.25, 135.0
UX, UY = math.cos(math.radians(EJE)), math.sin(math.radians(EJE))
def lado(x, y):
    return (x - CX) * UX + (y - CY) * UY
for p in sys.argv[1:]:
    d = json.load(open(p))
    S = d.get("samples") or []
    real = d.get("schema") == "g1_goto_run/v1" and d.get("sim_id") in (None, "") and d.get("env") != "sim"
    path = (d.get("summary") or {}).get("path_m")
    g = d.get("goal") or {}
    st = (d.get("frame_check") or {}).get("start") or ([S[0]["x"], S[0]["y"]] if S else None)
    li = lado(*st) if st else None
    lg = lado(g["x"], g["y"]) if "x" in g else None
    cruce = (li is not None and lg is not None and li * lg < 0)
    ils = [s.get("illum_b") for s in S if isinstance(s.get("illum_b"), (int, float))]
    print(json.dumps({"run": os.path.basename(p), "real": real, "env": d.get("env"), "sim_id": d.get("sim_id"),
                      "arm": d.get("arm"), "label": d.get("label"), "started": d.get("started"), "n": len(S), "path_m": path,
                      "lado_ini": None if li is None else round(li, 2), "lado_meta": None if lg is None else round(lg, 2),
                      "arranque_y_meta_opuestos": cruce, "con_illum_b": len(ils)}, ensure_ascii=False))
