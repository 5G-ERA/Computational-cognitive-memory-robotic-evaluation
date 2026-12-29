#!/usr/bin/env python3
"""Las cifras para el informe, con el mismo formato que 5_cifras_para_el_informe.txt de la prueba de Kimi (8-dic), sacadas de la
salida de analiza_r3.py (RESULTADO) y, para la tabla por condición, de la clasificación con cabecera (sólo clase, dmin_toda_m y
resultado_pila; nada de decisiones, motivos ni objetivos). No es un guion del acta: sólo resume lo que ya escribieron los guiones.
14-dic-2026, brazo claude-opus-cc.

    python3 -I -B 5_cifras_para_el_informe.py RESULTADO.json clasificacion_r3.jsonl > 5_cifras_para_el_informe.txt
"""
import collections
import json
import sys


def j(x):
    return json.dumps(x, ensure_ascii=False)


def main():
    R = json.load(open(sys.argv[1], encoding="utf-8"))
    filas = [json.loads(l) for l in open(sys.argv[2], encoding="utf-8") if l.strip()][1:]      # sin la cabecera
    P = R["politicas"]
    c3 = P["C3"]
    print("== C3 · admisión A16 (%d): %s" % (c3["admision_a16"]["n"], j(c3["admision_a16"])))
    print("== C3 · admisión θ/ρ informada: %s" % j(c3["admision_theta_rho_informada"]))
    print("== C3 · auditoría: %s" % j(c3["auditoria"]))
    for p in ("C2", "C3"):
        print("== %s · tokens y coste: %s" % (p, j(P[p].get("tokens_y_coste"))))
        print("== %s · latencia y llamadas: %s" % (p, j({k: v for k, v in P[p]["tokens_llamadas_y_latencia"].items() if k != "de_donde"})))
    for p in ("B1", "C2", "C3"):
        r = P[p]
        print("== %s: n %d · cruces %d · éxitos %d · sobre todos %s · sin las inválidas %s · abstención %s · inválidas %s · "
              "fallos por clase %s · atribuibles %s · filas I4 %d" % (
                  p, r["n"], r["cruces"], r["exitos"], j(r["exito_sobre_todos"]), j(r["exito_sin_las_invalidas"]),
                  j(r["abstencion"]), j(r["salidas_invalidas"]), j(r["fallos_del_modelo_y_del_relevo"]),
                  j(r["atribuibles_excluidos"]), r["filas_i4"]))
    print("== comparaciones (§10): %s" % j({k: {q: v[q] for q in ("exito_sobre_todos", "exito_sin_las_invalidas")}
                                           for k, v in R["comparaciones"].items()}))
    print("== emparejada (A19 §4): %s" % j(R["emparejada_a19"]))
    a = R["a24"]
    n24 = a["condiciones"]
    print("== A24 · sin las condiciones: %s" % j(a["sin_las_condiciones"]))
    for p in ("B1", "C2", "C3"):
        r = a["cifras"]["politicas"][p]
        print("== A24 (%d) · %s: n %d · cruces %d · éxitos %d · sobre todos %s · abstención %s · inválidas %s" % (
            n24, p, r["n"], r["cruces"], r["exitos"], j(r["exito_sobre_todos"]), j(r["abstencion"]), j(r["salidas_invalidas"])))
    print("== A24 (%d) · C3 admisión A16: %s" % (n24, j(a["cifras"]["politicas"]["C3"]["admision_a16"])))
    print("== A24 (%d) · comparaciones: %s" % (n24, j({k: {q: v["exito_sobre_todos"][q] for q in
                                                          ("delta", "newcombe95", "fisher_p_bilateral", "tabla")}
                                                      for k, v in a["cifras"]["comparaciones"].items()})))
    print("== A24 (%d) · emparejada: %s" % (n24, j(a["cifras"]["emparejada_a19"])))
    lib = R["repeticion_de_la_puerta"]["liberacion"]
    print("== liberación, intentos: %s" % j({t: {k: r.get(k) for k in ("estado", "salidas", "admitidas")}
                                             for t, r in lib["intentos"].items() if r.get("hecha")}))
    cal = R["repeticion_de_la_puerta"]["calibracion"]
    print("== calibración: %s" % j({k: cal.get(k) for k in ("estado", "salidas", "admitidas", "diferencias")}))
    # la tabla por condición: la fila que manda en cada pareja. La única fila «sistema» de esta prueba es la I4 de la parada
    # limpia del relevo (C2), que no cuenta como intento: se salta; si hubiera otra cosa, se dice en vez de elegir.
    por = collections.defaultdict(list)
    for f in filas:
        por[(f["condicion"], f["politica"])].append(f)
    marca = {"éxito seguro": "OK", "cruza y falla": "FALLA", "no cruza": "—"}
    print("== por condición (clase · distancia mínima a pared en m · resultado de la pila)")
    conds = sorted({f["condicion"] for f in filas})
    for c in conds:
        trozos = []
        for p in ("B1", "C2", "C3"):
            fs = [f for f in por[(c, p)] if f["clase"] != "sistema"]
            if len(fs) != 1:
                trozos.append("%s ?? %d filas" % (p, len(fs)))
                continue
            f = fs[0]
            dm = f.get("dmin_toda_m")
            trozos.append("%s %-5s %-6s %-7s" % (p, marca.get(f["clase"], f["clase"]), "—" if dm is None else "%.4f" % dm,
                                                 f.get("resultado_pila") or "—"))
        print("  %s  %s" % (c, "  ".join(trozos)))


if __name__ == "__main__":
    main()
