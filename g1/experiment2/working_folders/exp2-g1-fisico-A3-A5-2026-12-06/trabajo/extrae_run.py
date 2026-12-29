"""Extrae de un run g1_goto_run/v1 lo que pide el §2 del plan, sin agregar nada entre runs.
- Corte: punto alineado, misma regla que corte_alineado_g1.py v0.3 (sha256 d402f830...): ultimo tic ENG-AL.
  del primer tramo seguido de una fase ENG-* que no es ENG-AL.
- No lee ni imprime campos de gobierno, politica o modelo (I7): solo samples/events/summary/env_g1/arm/result.
Uso: extrae_run.py FICHERO_RUN.json [--fuente ETIQUETA] -> una linea JSON por run en stdout."""
import json, sys, math, hashlib, os

MARCOS = {  # calibracion del mapa del G1 real (CALIBRACION_MAPA_G1.md, sha256 353f0de3...)
    "AB": {"O": (-3.617, 0.925), "psi": 154.5, "estado": "aprobado como provisional por Adrian (30-nov)"},
    "BA": {"O": (-3.707, 0.968), "psi": -25.5, "estado": "NO aprobado: hipotesis del agente de la calibracion; B->A fuera de la comparacion principal"},
}
PILA = {"AB": {"O": (-3.90, 1.25), "psi": 135.0}, "BA": {"O": (-3.90, 1.25), "psi": -45.0}}

def norm(a):
    a = (a + 180.0) % 360.0 - 180.0
    return 180.0 if a == -180.0 else a

def marco(x, y, yaw, m):
    ox, oy = m["O"]; p = math.radians(m["psi"])
    dx, dy = x - ox, y - oy
    d = -(dx * math.cos(p) + dy * math.sin(p))
    l = -dx * math.sin(p) + dy * math.cos(p)
    return round(d, 3), round(l, 3), round(norm(yaw - m["psi"]), 1)

def corte(S):
    for i, s in enumerate(S[:-1]):
        if str(s.get("phase")) == "ENG-AL." and str(S[i + 1].get("phase")) != "ENG-AL.":
            sig = str(S[i + 1].get("phase"))
            if sig.startswith("ENG") and not sig.startswith("ENG-AL"):
                return i, sig
    return None, None

def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()

def main():
    ruta = sys.argv[1]
    fuente = sys.argv[3] if len(sys.argv) > 3 and sys.argv[2] == "--fuente" else ruta
    raw = open(ruta, "rb").read()
    d = json.loads(raw)
    S = d.get("samples") or []
    ev = d.get("events") or []
    env = d.get("env_g1") or {}
    kinds = [e.get("kind") for e in ev]
    eng = [e for e in ev if e.get("kind") == "door_engage"]
    sentido = eng[0].get("dir") if eng else ("AB" if d.get("label") == "B" else "BA" if d.get("label") == "A" else None)
    i, sig = corte(S)
    out = {"run": os.path.basename(ruta), "fuente": fuente, "sha256": sha_bytes(raw), "schema": d.get("schema"),
           "env": d.get("env"), "sim_id": d.get("sim_id"), "label": d.get("label"), "mode": d.get("mode"),
           "arm": d.get("arm") or env.get("G1_ARM"), "started": d.get("started"),
           "result": d.get("result"), "collisions": (d.get("summary") or {}).get("collisions"),
           "time_s": (d.get("summary") or {}).get("time_s"),
           "door_engage": len(eng), "door_crossed_geom": kinds.count("door_crossed_geom"),
           "door_crossed": kinds.count("door_crossed"), "sentido": sentido,
           "env_puerta": {k: env.get(k) for k in ("G1_DOOR_X", "G1_DOOR_Y", "G1_DOOR_AXIS") if k in env},
           "n_samples": len(S), "corte": None}
    if i is not None:
        s = S[i]
        c = {"t": s.get("t"), "fase_siguiente": sig, "x": s.get("x"), "y": s.get("y"), "yaw": s.get("yaw"),
             "spd": s.get("spd"), "clearL_m": s.get("clearL_m"), "clearR_m": s.get("clearR_m"),
             "illum_b": s.get("illum_b"), "luma": s.get("luma"), "c0": s.get("c0")}
        if sentido in MARCOS and None not in (c["x"], c["y"], c["yaw"]):
            c["d_l_theta_calibrado"] = marco(c["x"], c["y"], c["yaw"], MARCOS[sentido])
            c["d_l_theta_pila"] = marco(c["x"], c["y"], c["yaw"], PILA[sentido])
        out["corte"] = c
    print(json.dumps(out, ensure_ascii=False))

main()
