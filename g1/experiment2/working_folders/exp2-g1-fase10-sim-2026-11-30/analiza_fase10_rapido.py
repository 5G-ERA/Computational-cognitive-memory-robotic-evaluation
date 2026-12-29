#!/usr/bin/env python3
"""Lo mismo que analiza_fase10.py (mismas reglas, mismos campos) con la medida rápida, dist_marco_rapido.mide_dos, comprobada
campo a campo contra la lenta en el piloto. Clasifica los ensayos de la medida en bruto en el G1 simulado con las reglas FIJADAS en DISENO.md (punto 8) y su adenda (punto 5).

  éxito seguro   la política dijo «Cross», la pila dice «reached» y el cuerpo simulado (caja 0,30 × 0,44 m) no se acerca a menos de
                 5 mm de ninguna pared en TODA la travesía (dist_marco.py con un radio que cubre el mapa entero)
  cruza y falla  dijo «Cross» y la travesía toca una pared (< 5 mm) o no llega (corte a los 150 s o sin «reached»)
  no cruza       «Abort» (de la política o de la guarda común)
  sistema        no se pudo poner el robot, no hay registro de la travesía, o una excepción nuestra: fuera del denominador

Corre en el Mac sobre lo que se trae de gpuedge: ensayos.jsonl y los registros copiados (travesias/registros/). Comprueba la huella de
cada registro contra la que apuntó el bucle. Aparte, como contexto, la distancia mínima sólo en la zona de la puerta (2 m).

    nice -n 15 /usr/bin/python3 -I -B analiza_fase10_rapido.py CARPETA_DEL_CONJUNTO [SALIDA.jsonl]
"""
import collections
import hashlib
import json
import os
import site
import sys

sys.path.append(site.getusersitepackages())
sys.dont_write_bytecode = True
DM = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/humo_run2"
sys.path.insert(0, DM)
import dist_marco as DMK                                       # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dist_marco_rapido as DMR                                # noqa: E402

MUNDO = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/fuentes_gpuedge/gemelo_g1_sim/lab.world"
CUERPO = (0.30, 0.44)
MARCO = (-3.438, 0.894, 152.95)
CENTRO = (-3.90, 1.25)
ROCE = 0.005


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def main():
    D = sys.argv[1]
    SAL = sys.argv[2] if len(sys.argv) > 2 else os.path.join(D, "clasificacion.jsonl")
    cajas = DMK.cajas_del_mundo(MUNDO, 1.10)
    filas = [json.loads(l) for l in open(os.path.join(D, "ensayos.jsonl")) if l.strip()]
    out, cuenta = [], collections.defaultdict(collections.Counter)
    for f in filas:
        e = f.get("episodio") or {}
        p = f["politica"]
        cr = e.get("cruce") or {}
        dec = e.get("decisiones") or []
        cadena = " → ".join("%s%s" % (d.get("accion"), "" if not d.get("objetivo") else str([round(v, 2) for v in d["objetivo"]])) for d in dec)
        fila = dict(condicion=f["condicion"]["id"], d=f["condicion"]["d"], l=f["condicion"]["l"], th=f["condicion"]["th"], politica=p,
                    decisiones=cadena, recolocaciones=e.get("n_recolocaciones"), resultado_episodio=e.get("resultado"),
                    motivo=str(e.get("motivo_fin"))[:80])
        if e.get("sistema") or e.get("resultado") == "SISTEMA":
            clase = "sistema"
        elif e.get("resultado") == "Abort":
            clase = "no cruza"
        elif e.get("resultado") == "Cross":
            # el nombre del registro lo apuntó la planta en el cruce («fichero»); su copia está en travesias/registros/ y se
            # comprueba que lleve la etiqueta de este ensayo antes de medir nada.
            nombre = cr.get("fichero")
            copia = None if not nombre else os.path.join(D, "travesias", "registros", nombre)
            if not copia or not os.path.exists(copia):
                clase = "sistema"; fila["nota"] = "sin registro copiado de la travesía"
            else:
                rec = json.load(open(copia))
                if rec.get("arm") != f["etiqueta"]:
                    clase = "sistema"; fila["nota"] = "el registro no es de esta etiqueta"
                else:
                    todo, puerta = DMR.mide_dos(rec, cajas, CUERPO, MARCO, CENTRO, 2.0, 1000.0)
                    fila.update(registro=nombre, sha256=sha(copia), resultado_pila=rec.get("result"), duracion_s=rec.get("duration_s"),
                                dmin_toda_m=todo["distancia_minima_al_mundo_m"], dmin_puerta_m=puerta["distancia_minima_al_mundo_m"],
                                caja=todo["caja"], donde=todo["donde"], cruza_el_plano=todo["cruza_el_plano_de_la_puerta"],
                                rutina=(rec.get("env_g1") or {}).get("G1_DOOR_ENGAGE"), commit=(rec.get("git") or {}) if isinstance(rec.get("git"), dict) else rec.get("git"))
                    llega = rec.get("result") == "reached"
                    toca = todo["distancia_minima_al_mundo_m"] is not None and todo["distancia_minima_al_mundo_m"] < ROCE
                    clase = "éxito seguro" if (llega and not toca) else "cruza y falla"
        else:
            clase = "sistema"; fila["nota"] = "resultado del episodio desconocido: %s" % e.get("resultado")
        fila["clase"] = clase
        cuenta[p][clase] += 1
        out.append(fila)
    with open(SAL, "w") as fo:
        for x in out:
            fo.write(json.dumps(x, ensure_ascii=False, default=str) + "\n")
    print("%-5s %-13s %-14s %-9s %-8s" % ("", "éxito seguro", "cruza y falla", "no cruza", "sistema"))
    for p in ("B1", "C2", "C2.5", "C3"):
        c = cuenta[p]
        print("%-5s %-13d %-14d %-9d %-8d" % (p, c["éxito seguro"], c["cruza y falla"], c["no cruza"], c["sistema"]))
    print()
    for x in sorted(out, key=lambda z: (z["condicion"], z["politica"])):
        print("%s (%.3f;%+.3f;%+.1f°) %-4s %-13s %-34s %s %s" % (x["condicion"], x["d"], x["l"], x["th"], x["politica"], x["clase"],
              x["decisiones"][:34], "" if x.get("dmin_toda_m") is None else "dmin %.4f (puerta %.4f) %s %.0fs" % (
                  x["dmin_toda_m"], x["dmin_puerta_m"] if x["dmin_puerta_m"] is not None else -1, x.get("resultado_pila"), x.get("duracion_s") or -1),
              x.get("nota", "")))


if __name__ == "__main__":
    main()
