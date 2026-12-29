#!/usr/bin/env python3
"""Puesta en marcha de B1 en el robot (§14) · veredicto escrito antes de correr · 25-nov-2026.

Cinco travesías de B1 desde la condición nominal centrada p0 = (d 0,80 m, l 0, θ 0°) (ilustrativo §6.1), con las
tolerancias ilustrativas de §6.1 (±0,02 m, ±0,01 m, ±1°) comprobadas con la medida a mano (mide_pose.py).
Estas travesías NO se dan a C2, C2.5 ni C3 (§14): se guardan rotuladas «D_puesta_en_marcha» y fuera de D5–D7.

Entrada: JSONL, una línea por travesía, con
  exito_seguro        bool  (definición del robot, REAL_LISTO §3.3)
  excluido            bool  (fallo ajeno, §5.2 cat. 10: láser mudo, WiFi, sin acuse… se repite; no cuenta)
  contacto            bool  (Natan: roce o choque con el marco o con algo, en cualquier punto)
  seta | intervencion bool
  pose_inicial_medida {d, l, theta}  (mide_pose.py)
  plan_global_ok      bool  (hubo camino global por la puerta desde p0; no categoría 1)
  hueco_costmap_ok    bool|null (foto_costmap_puerta.py antes del objetivo: la huella cabe en el hueco del global)
  congelamiento_loc_max_s  float|null (mayor tiempo con la pose de AMCL quieta mientras hay órden de velocidad)
  laser_mudo          bool  · errores_tf bool · nodos_activos bool
  ritmo_controlador_perdido  float|null (fracción de ciclos «missed its desired rate»; se informa, NO decide)
  holgura_laser_min_m float|null (estimada por el láser; se informa)

Reglas (§14), con las lecturas declaradas:
  R1  ≥ 4 de 5 éxitos seguros entre las 5 válidas. Una travesía excluida se repite; como mucho 3 repeticiones; si con
      ellas no se llega a 5 válidas, NO PASA («sistema no reproducible»).
  R2  «Minimum clearance is acceptable» = ningún contacto, seta ni intervención en las 5 válidas. (La holgura de 1 cm del
      banco no se puede medir en el robot; la del láser se informa.)
  R3  «No systematic sensor, costmap, or controller problem» = ninguna anomalía de sistema repetida en ≥ 2 de las
      travesías (válidas o excluidas): congelamiento de la localización > 0,5 s (el vigilante propuesto el 24-nov),
      láser mudo, errores de TF, nodos no activos.
  R4  «B1 does not represent the complete doorway as infeasible» = plan global por la puerta en las 5 y, si hay foto,
      hueco del costmap que deja caber la huella.
  R0  pose inicial dentro de las tolerancias de §6.1; si no, la travesía no cuenta y se recoloca (no es fallo de B1).
PASA sólo si R1–R4. Si no: «volver a la validación del sistema» (§14), NUNCA calibrar con poses.

  puesta_en_marcha.py TRAVESIAS.jsonl
"""
import json, sys

TOL = dict(d=0.02, l=0.01, theta=1.0)     # ilustrativas §6.1
P0 = dict(d=0.80, l=0.0, theta=0.0)       # ilustrativa §6.1
CONGELA_MAX = 0.5


def veredicto(trs):
    out = dict(reglas={}, notas=[])
    en_tol = []; fuera = 0
    for t in trs:
        p = t.get("pose_inicial_medida")
        if p is None or any(abs(p[k] - P0[k]) > TOL[k] + 1e-12 for k in TOL):
            fuera += 1; continue
        en_tol.append(t)
    validas = [t for t in en_tol if not t.get("excluido")]
    excl = [t for t in en_tol if t.get("excluido")]
    out["recuento"] = dict(travesias=len(trs), fuera_de_tolerancia=fuera, excluidas=len(excl), validas=len(validas))
    if len(excl) > 3:
        out["reglas"]["R1"] = dict(pasa=False, motivo="más de 3 repeticiones por fallo ajeno: sistema no reproducible")
    elif len(validas) < 5:
        out["reglas"]["R1"] = dict(pasa=None, motivo="faltan travesías válidas: %d de 5" % len(validas))
    else:
        v5 = validas[:5]; k = sum(1 for t in v5 if t.get("exito_seguro"))
        out["reglas"]["R1"] = dict(pasa=k >= 4, exitos=k, de=5)
        v = v5
        out["reglas"]["R2"] = dict(pasa=not any(t.get("contacto") or t.get("seta") or t.get("intervencion") for t in v),
                                   holgura_laser_min=min((t["holgura_laser_min_m"] for t in v if t.get("holgura_laser_min_m") is not None), default=None))
        anom = {"congelamiento": sum(1 for t in en_tol if (t.get("congelamiento_loc_max_s") or 0) > CONGELA_MAX),
                "laser_mudo": sum(1 for t in en_tol if t.get("laser_mudo")),
                "errores_tf": sum(1 for t in en_tol if t.get("errores_tf")),
                "nodos_no_activos": sum(1 for t in en_tol if t.get("nodos_activos") is False)}
        out["reglas"]["R3"] = dict(pasa=all(n < 2 for n in anom.values()), anomalias=anom)
        out["reglas"]["R4"] = dict(pasa=all(t.get("plan_global_ok") for t in v) and all(t.get("hueco_costmap_ok") in (True, None) for t in v))
        rit = [t["ritmo_controlador_perdido"] for t in v if t.get("ritmo_controlador_perdido") is not None]
        if rit:
            out["notas"].append("ritmo del controlador: %.0f–%.0f %% de ciclos perdidos (se informa; no decide, ver REAL_LISTO §3)" % (100 * min(rit), 100 * max(rit)))
    rs = [out["reglas"].get(r, {}).get("pasa") for r in ("R1", "R2", "R3", "R4")]
    out["veredicto"] = "PASA" if all(x is True for x in rs) else ("INCOMPLETO" if any(x is None for x in rs) and not any(x is False for x in rs) else "NO PASA: volver a la validación del sistema (§14), no calibrar")
    return out


if __name__ == "__main__":
    trs = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
    print(json.dumps(veredicto(trs), indent=1, ensure_ascii=False))
