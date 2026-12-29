#!/usr/bin/env python3
"""Ronda 2, parte C · la categoría de cada «cruza y falla», con 0,184 m y con 0,140 m (CORRECCIONES_RONDA2.md M7; CORRECCIONES_ADENDA.md 3
de la fase 11), escrito ANTES de correr · 2-dic-2026 (ADENDA_PRUEBA_R2.md 3).

No copia la regla: importa categoria() de paquete_calibracion.py de la fase 11 (sha256 71959029…f7d0), que es la que puso las categorías
de los 20 registros de calibración, y comprueba antes su huella y la de dist_marco.py (9338eb3f…1862). La regla:
  · 7 si la distancia mínima es 0,0000 m; 6 si es menor de 5 mm;
  · sin «reached»: 8 si alguna esquina de la caja del cuerpo llegó a d ≤ umbral, 3 si nunca.
Con 0,184 m es la regla de la fase 11 (la cara de entrada de las jambas). Con 0,140 m es su sensibilidad (la cara de la jamba en el borde
mismo del hueco): la esquina más adentro que devuelve categoria() se compara con 0,140.

Sólo mira las filas que cuentan:
  · las «cruza y falla» de la clasificación, con su registro comprobado contra la huella que apuntó la clasificación;
  · una cortada sin registro cuenta «cruza y falla» (ADENDA_FASE13 7) y no tiene categoría: sale aparte.
Los fallos del sistema no cuentan. La clasificación y los ensayos tienen que ir en el mismo orden, como en compara_ronda2.py.

    /usr/bin/python3 -I -B categorias_prueba.py CLASIFICACION.jsonl ENSAYOS.jsonl REGISTROS_DIR [--salida X.json]
"""
import argparse
import collections
import hashlib
import json
import os
import sys

sys.dont_write_bytecode = True
F11 = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-fase11-calibracion-2026-12-01"
PAQ_SHA = "71959029b7229624f9318fa81380cba344d66406976571734b0e99ba863ff7d0"
DM_RUTA = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/humo_run2/dist_marco.py"
DM_SHA = "9338eb3f0fdfa1ed0fc5efc9dcccc71d074e8e3899d965f332a0aefd4beb1862"
UMBRAL_SENSIBILIDAD = 0.140


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clasificacion"); ap.add_argument("ensayos"); ap.add_argument("registros"); ap.add_argument("--salida")
    a = ap.parse_args()
    if sha(os.path.join(F11, "paquete_calibracion.py")) != PAQ_SHA or sha(DM_RUTA) != DM_SHA:
        sys.exit("NO SE CALCULA: paquete_calibracion.py o dist_marco.py no son los fijados")
    sys.path.insert(0, F11)
    import paquete_calibracion as PQ                       # noqa: E402  (la regla de la fase 11, sin copiarla)
    assert PQ.D_ENTRADA == 0.184 and PQ.ROCE == 0.005
    clas = [json.loads(l) for l in open(a.clasificacion) if l.strip()]
    ens = [json.loads(l) for l in open(a.ensayos) if l.strip()]
    if len(clas) != len(ens):
        sys.exit("NO SE CALCULA: la clasificación tiene %d filas y los ensayos %d" % (len(clas), len(ens)))
    filas, cortadas, cuenta = [], [], collections.defaultdict(collections.Counter)
    for c, e in zip(clas, ens):
        if (c["condicion"], c["politica"]) != (e["condicion"]["id"], e["politica"]):
            sys.exit("NO SE CALCULA: la clasificación y los ensayos no van en el mismo orden (%s %s)" % (c["condicion"], c["politica"]))
        cr = (e.get("episodio") or {}).get("cruce") or {}
        if cr.get("cortada_sin_registro"):
            cortadas.append(dict(condicion=c["condicion"], politica=c["politica"]))
            cuenta[c["politica"]]["cortada sin registro (sin categoría)"] += 1
            continue
        if c["clase"] != "cruza y falla":
            continue
        reg = os.path.join(a.registros, c.get("registro") or "")
        if not c.get("registro") or not os.path.exists(reg) or sha(reg) != c.get("sha256"):
            sys.exit("NO SE CALCULA: %s %s: el registro no está o no casa con la huella de la clasificación" % (c["condicion"], c["politica"]))
        if c.get("dmin_toda_m") is None:
            sys.exit("NO SE CALCULA: %s %s: «cruza y falla» sin distancia mínima" % (c["condicion"], c["politica"]))
        cat, esquina = PQ.categoria(c, json.load(open(reg)))
        cat_140 = cat if cat in (7, 6) else (8 if esquina <= UMBRAL_SENSIBILIDAD else 3)
        filas.append(dict(condicion=c["condicion"], politica=c["politica"], dmin_toda_m=c["dmin_toda_m"], resultado_pila=c.get("resultado_pila"),
                          categoria_0_184=cat, categoria_0_140=cat_140, esquina_mas_adentro_m=esquina))
        cuenta[c["politica"]]["%d con 0,184" % cat] += 1
        cuenta[c["politica"]]["%d con 0,140" % cat_140] += 1
    print("Categoría de cada «cruza y falla» (7 roce 0 mm · 6 < 5 mm · 8 entró y no salió · 3 se paró antes), con 0,184 m y con 0,140 m:")
    for p in sorted(cuenta):
        n = cuenta[p]
        print("  %-8s con 0,184: 7 %d · 6 %d · 8 %d · 3 %d   │ con 0,140: 8 %d · 3 %d   │ cortadas sin registro %d" % (
            p, n["7 con 0,184"], n["6 con 0,184"], n["8 con 0,184"], n["3 con 0,184"], n["8 con 0,140"], n["3 con 0,140"],
            n["cortada sin registro (sin categoría)"]))
    cambian = [x for x in filas if x["categoria_0_184"] != x["categoria_0_140"]]
    print("Cambian de categoría entre 0,184 y 0,140: %d %s" % (len(cambian), [(x["condicion"], x["politica"], x["esquina_mas_adentro_m"]) for x in cambian]))
    print("Esquina más adentro de los que no llegaron y no rozaron:", sorted((x["condicion"], x["politica"], x["esquina_mas_adentro_m"])
                                                                         for x in filas if x["esquina_mas_adentro_m"] is not None))
    if a.salida:
        json.dump(dict(filas=filas, cortadas_sin_registro=cortadas, cuenta={p: dict(n) for p, n in cuenta.items()},
                       entradas=dict(clasificacion=sha(a.clasificacion), ensayos=sha(a.ensayos)), paquete_calibracion=PAQ_SHA),
                  open(a.salida, "w"), indent=1, ensure_ascii=False)
    return 0


if __name__ == "__main__":
    sys.exit(main())
