#!/usr/bin/env python3
"""¿Carga el C2.5 congelado en esta máquina y da LO MISMO que en el Mac? · 25-nov-2026 (O-6, D-RT2).

  En el Mac (una vez, ya hecho):   c25/.venv/bin/python comprueba_c25.py --c25 ../../c25 --escribe-esperado
  En gpuedge / en el contenedor:   $A/venv_c25/bin/python comprueba_c25.py --c25 $A/c25

Con el congelado SINTÉTICO de c25/prueba_sintetica/congelado_a (sha en esperado.json) y 40 filas sintéticas: ningún
dato de la recogida. Pasa si las versiones son las del Mac y las 40 probabilidades casan a 1e-9.
"""
import argparse, hashlib, json, os, platform, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(v, "1")


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--c25", required=True, help="carpeta c25/ (y ../comun al lado)")
    ap.add_argument("--escribe-esperado", action="store_true")
    a = ap.parse_args()
    sys.path.insert(0, os.path.abspath(a.c25))
    import numpy, scipy, sklearn, joblib, threadpoolctl
    import c25_comun as K
    from c25_modelo import carga
    mod = os.path.join(AQUI, "sintetico", "c25_congelado_SINTETICO.joblib")
    filas = [json.loads(l) for l in open(os.path.join(AQUI, "sintetico", "filas_SINTETICAS.jsonl"))]
    obj = carga(mod)
    p = obj.probabilidad(K.rasgos(filas)).tolist()
    ver = dict(numpy=numpy.__version__, scipy=scipy.__version__, sklearn=sklearn.__version__, joblib=joblib.__version__,
               threadpoolctl=threadpoolctl.__version__)
    fe = os.path.join(AQUI, "sintetico", "esperado.json")
    if a.escribe_esperado:
        json.dump(dict(modelo_sha256=sha(mod), filas_sha256=sha(os.path.join(AQUI, "sintetico", "filas_SINTETICAS.jsonl")),
                       python=platform.python_version(), versiones=ver, umbral=obj.umbral, p=p), open(fe, "w"), indent=1)
        print("esperado escrito: %d probabilidades" % len(p))
        return
    E = json.load(open(fe))
    malos = []
    if sha(mod) != E["modelo_sha256"]:
        malos.append("el joblib sintético no es el del Mac")
    for k in ("numpy", "scipy", "sklearn", "joblib"):
        if ver[k] != E["versiones"][k]:
            malos.append("%s %s (Mac %s)" % (k, ver[k], E["versiones"][k]))
    dif = max(abs(x - y) for x, y in zip(p, E["p"]))
    if len(p) != len(E["p"]) or dif > 1e-9:
        malos.append("probabilidades distintas: máx |Δ| = %.3g" % dif)
    print(json.dumps(dict(pasa=not malos, problemas=malos, python=platform.python_version(), versiones=ver,
                          max_dif=dif, umbral=obj.umbral), ensure_ascii=False))
    sys.exit(0 if not malos else 1)


if __name__ == "__main__":
    main()
