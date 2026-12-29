#!/usr/bin/env python3
"""Etiqueta de un episodio de lazo cerrado (fase 8, §13.2) · 25-nov-2026. NO SE HA EJECUTADO sobre ningún episodio real.

I161/I162: no hay alineación. El robot se pone en cada posición por teletransporte (la de la condición y, si la política
la pide, una posición objetivo) y B1 cruza desde la última.
Para los episodios que terminan en Cross: analiza_v3.analiza SIN tocar sobre el tramo de cruce (planta_ros.py deja
t_envio/t0_pared del último tramo, así que crossing_time, holgura del cruce, recuperaciones, replanificaciones y
oscilaciones son las de B1 desde la última posición; la regla de éxito es la congelada con B1).
Para todos: choque y holgura mínima de VERDAD en los tramos de B1 cancelados antes de decidir (planta_ros
«previo_verdad»). Un choque ahí cuenta como choque del ensayo aunque luego cruce.
Abort: sin cruce → no es éxito seguro; no es inseguro si no chocó (se cuenta en «abortado»).

  MUNDO_B1=… python3 analiza_runtime.py SALIDA.jsonl BANCO:TRABAJO [...]  (con --manifiesto si es D4: metricas.abre_d4)
"""
import json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, os.environ.get("RC_GUIONES", os.path.join(AQUI, "..", "rc_guiones")))
import analiza_v3 as AV                                    # noqa: E402
from rt import metricas as ME                              # noqa: E402


def main():
    args = [x for x in sys.argv[1:] if not x.startswith("--")]
    man = next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--manifiesto=")), None)
    out = args[0]; filas = []
    for arg in args[1:]:
        banco, trabajo = arg.split(":")
        crudo = [json.loads(l) for l in open(os.path.join(banco, "corridas", trabajo + ".jsonl"))]
        if any((r["sorteo"].get("particion") == "D4") for r in crudo):
            if not man:
                sys.exit("episodios de D4: hace falta --manifiesto=… (políticas y configuración congeladas, metricas.abre_d4)")
            ME.abre_d4(os.path.join(banco, "corridas", trabajo + ".jsonl"), man, os.path.join(banco, "accesos_d4.jsonl"))
        cruce = {r["trial_id"]: r for r in AV.analiza(banco, trabajo)}
        for r in crudo:
            ep = r.get("runtime") or {}
            if not ep:
                filas.append(dict(trial_id=r["trial_id"], politica=r.get("politica"), excluido=True, motivo=r.get("estado"))); continue
            pv = r.get("previo_verdad") or {}
            ep.update(trial_id=r["sorteo"].get("trial_id_d4", r["trial_id"]), celda=r["sorteo"].get("celda"),   # pareo por ensayo de D4
                      choque_previo=bool(pv.get("choque")), holgura_min_previa=pv.get("holgura_min"))
            ec = cruce.get(r["trial_id"]) if ep["resultado"] == "Cross" else None
            filas.append(ME.fila_lazo(ep, ec))
    with open(out, "w") as fo:
        for f in filas:
            fo.write(json.dumps(f, ensure_ascii=False) + "\n")
    print("escrito %s · %d episodios" % (out, len(filas)))


if __name__ == "__main__":
    main()
