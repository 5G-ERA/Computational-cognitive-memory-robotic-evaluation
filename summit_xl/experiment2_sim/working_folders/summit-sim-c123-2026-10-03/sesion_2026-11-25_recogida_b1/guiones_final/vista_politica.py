#!/usr/bin/env python3
"""Vista de política (REVISION_PLAN obligatorio 4; PLAN_RECOGIDA_FINAL.md §5) · 25-nov-2026.

Del registro completo de analiza_rc.py (≈ 60 campos, muchos posteriores al instante de clasificación o de verdad) saca,
por partición, lo ÚNICO que leen las fases C2 y C2.5:
  · id opaco = sha256(sal + trial_id)[:16]; la sal se genera una vez (secrets) y vive en privado/, nunca en la vista.
    El trial_id lleva dentro la pose pedida (RC_d080_l+04_t-08_r2), que es no-entrada: no puede ir en la vista.
  · los 6 campos de entrada (robot_estimated_position_values → est_d, est_l, est_theta; localisation_covariance →
    cov_xx, cov_xy, cov_yy, cov_yawyaw; left_clearance; right_clearance; approach_velocity; angular_velocity)
  · success_label y failure_category (C2 puede recibirla, §9.1)
  · filas en orden del id opaco (no del orden de la rejilla ni de la corrida)
Aparte: diccionario.json (unidades y definición de cada campo) y privado/ids_<P>.jsonl (id opaco → trial_id), que no
lee quien construya C2, C2.5 ni C3.
Excluidos (§5.2 «excluded from policy training»): los marcados excluido (cat. 10, salida infactible). Se cuentan.
Se niega con D4 (ruta o registro), con «reserva»/«sellad» en la ruta, y con cualquier partición distinta de D2-A, D2-B, D3.

  python3 vista_politica.py --salida DIR_VISTA REGISTROS.rc.jsonl [...]
  --prueba-humo: acepta además la partición «humo» (sólo para probar el guion; el humo no entra en ningún dataset)
"""
import argparse, hashlib, json, os, secrets, sys

VETO = ("reserva", "sellad", "d4_")
PARTES = ("D2-A", "D2-B", "D3")
DICC = {
    "id": "identificador opaco del ensayo (hash con sal; no codifica la celda ni el orden)",
    "est_d": "distancia longitudinal ESTIMADA al umbral de la puerta en el instante de clasificación, m (positiva antes de la puerta)",
    "est_l": "desplazamiento lateral ESTIMADO respecto al eje de la puerta, m (positivo hacia +x del mapa)",
    "est_theta": "rumbo ESTIMADO respecto a la normal de la puerta, grados",
    "cov_xx": "varianza de AMCL en x en el instante, m²", "cov_xy": "covarianza de AMCL x-y, m²",
    "cov_yy": "varianza de AMCL en y, m²", "cov_yawyaw": "varianza de AMCL en el rumbo, rad²",
    "left_clearance": "holgura estimada a la izquierda: distancia de la huella sin padding, en la pose estimada, a la ocupación del mapa de Nav2, m",
    "right_clearance": "ídem a la derecha, m",
    "approach_velocity": "velocidad lineal de la odometría en el instante, m/s",
    "angular_velocity": "velocidad angular de la odometría en el instante, rad/s",
    "success_label": "éxito seguro (CRITERIOS_V3 §2, regla congelada con B1): true/false",
    "failure_category": "categoría primaria de fallo (§5.2 del protocolo, 1–9; null en los éxitos)",
}


def fila(r, sal):
    e = r.get("robot_estimated_position_values") or {}; c = r.get("localisation_covariance") or [None] * 4
    return dict(id=hashlib.sha256((sal + r["trial_id"]).encode()).hexdigest()[:16],
                est_d=e.get("d"), est_l=e.get("l"), est_theta=e.get("t"),
                cov_xx=c[0], cov_xy=c[1], cov_yy=c[2], cov_yawyaw=c[3],
                left_clearance=r.get("left_clearance"), right_clearance=r.get("right_clearance"),
                approach_velocity=r.get("approach_velocity"), angular_velocity=r.get("angular_velocity"),
                success_label=r.get("success_label"), failure_category=r.get("failure_category"))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--salida", required=True); ap.add_argument("registros", nargs="+"); ap.add_argument("--prueba-humo", action="store_true")
    a = ap.parse_args()
    if any(v in x.lower() for x in [a.salida] + a.registros for v in VETO):
        sys.exit("vista_politica.py no se corre sobre D4 ni sobre nada sellado")
    priv = os.path.join(a.salida, "privado"); os.makedirs(priv, exist_ok=True)
    fs = os.path.join(priv, "sal.txt")
    if not os.path.exists(fs):
        open(fs, "w").write(secrets.token_hex(16) + "\n")
    sal = open(fs).read().strip()
    partes = PARTES + (("humo",) if a.prueba_humo else ())
    por = {p: [] for p in partes}; excl = {p: 0 for p in partes}
    for ruta in a.registros:
        for l in open(ruta):
            r = json.loads(l); p = r.get("particion")
            if p not in partes:
                sys.exit("registro de partición %r (%s): sólo D2-A, D2-B y D3" % (p, r.get("trial_id")))
            if r.get("excluido"):
                excl[p] += 1; continue
            por[p].append(r)
    res = {}
    for p, R in por.items():
        if not R and not excl[p]:
            continue
        F = sorted((fila(r, sal) for r in R), key=lambda f: f["id"])
        with open(os.path.join(a.salida, "vista_%s.jsonl" % p), "w") as f:
            for x in F:
                f.write(json.dumps(x) + "\n")
        with open(os.path.join(priv, "ids_%s.jsonl" % p), "w") as f:
            for r in sorted(R, key=lambda r: r["trial_id"]):
                f.write(json.dumps(dict(id=fila(r, sal)["id"], trial_id=r["trial_id"])) + "\n")
        res[p] = dict(filas=len(F), excluidos=excl[p],
                      sha256=hashlib.sha256(open(os.path.join(a.salida, "vista_%s.jsonl" % p), "rb").read()).hexdigest())
    json.dump(DICC, open(os.path.join(a.salida, "diccionario.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(res, ensure_ascii=False))


if __name__ == "__main__":
    main()
