#!/usr/bin/env python3
"""Escalera del mapa (SI_ALGO_NO_SALE.md §2) con escalera.escalera_ccm SIN TOCAR · 26-nov-2026.

Único cambio, de ruta: el intérprete con que se lanza ccm.py. escalera.corre_ccm usa /usr/bin/python3, que no tiene
numpy/sklearn, y adaptador_c25.py los necesita para cargar el C2.5 real (CCM_LISTO.md §3: «ccm.py corre con
c25/.venv/bin/python3»). Aquí se pasa a escalera_ccm su propio parámetro `corre=` con una copia literal de corre_ccm en
la que sólo cambia PY_STD por PY_C25. Las reglas, los escalones (r = 2,795 → 1,96 → 1) y el libro ESCALERA_CCM.json son
los de escalera.py.

  /usr/bin/python3 escalera_ccm_venv_c25.py --escalera-c25 E --c25-congelado J --contexto CTX --salida DIR -- ARGS_CCM...
"""
import argparse, json, os, subprocess, sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent / "codigo_congelado_25nov"
sys.path.insert(0, str(RAIZ / "escalera"))
import escalera as E  # noqa: E402


def corre_ccm_venv(ctx_ruta, salida_json, args_ccm):
    # copia literal de escalera.corre_ccm, con str(E.PY_C25) en lugar de E.PY_STD.
    # Segundo cambio, también de ruta (14:01, tras un error de programa): escalera_ccm comprueba el sha del JOBLIB contra
    # el vigente de ESCALERA_C25.json y pasa esa misma ruta a ccm.py, pero adaptador_c25.carga() espera el MANIFIESTO
    # (C25_CONGELADO.json, de la misma carpeta) y comprueba él el sha del joblib contra el manifiesto. Aquí se pasa a
    # ccm.py el manifiesto hermano del joblib ya comprobado. La cadena de sha queda entera: vigente → joblib ← manifiesto.
    args_ccm = list(args_ccm)
    i = args_ccm.index("--c25-congelado")
    jl = Path(args_ccm[i + 1])
    if jl.suffix == ".joblib":
        args_ccm[i + 1] = str(jl.parent / "C25_CONGELADO.json")
    r = subprocess.run(["nice", "-n", "15", str(E.PY_C25), str(E.CCM / "ccm.py")] + args_ccm +
                       ["--contexto", str(ctx_ruta), "--salida", str(salida_json)],
                       capture_output=True, text=True, cwd=str(E.CCM), env=dict(os.environ, **E.HILOS))
    return {"rc": r.returncode, "stderr": r.stderr[-600:],
            "ccm": json.loads(Path(salida_json).read_text()) if r.returncode == 0 and Path(salida_json).exists() else None}


def main():
    ap = argparse.ArgumentParser()
    for x in ("--escalera-c25", "--c25-congelado", "--contexto", "--salida"):
        ap.add_argument(x, required=True)
    a, resto = ap.parse_known_args()
    resto = [x for x in resto if x != "--"]
    try:
        r = E.escalera_ccm(a.escalera_c25, a.c25_congelado, a.contexto, a.salida, resto, corre=corre_ccm_venv)
    except E.ErrorPrograma as e:
        sys.exit("escalera: error de programa (no sube escalón): %s" % e)
    print(json.dumps({k: r[k] for k in ("condicion", "veredicto", "motivo", "vigente")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
