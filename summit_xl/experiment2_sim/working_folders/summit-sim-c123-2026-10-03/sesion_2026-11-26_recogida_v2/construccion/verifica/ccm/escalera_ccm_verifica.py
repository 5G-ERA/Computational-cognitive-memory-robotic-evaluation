#!/usr/bin/env python3
"""Verificador independiente · 26-nov-2026. Escalera del mapa (SI_ALGO_NO_SALE.md §2) con escalera.escalera_ccm de la
copia propia del código congelado (verifica/codigo/), sin tocarla.

Escrito de nuevo por el verificador (no es copia del adaptador del constructor). Sólo resuelve dos desajustes de ruta del
código congelado, que son error de programa (hoja §0.6) y no suben escalón:
  1. escalera.corre_ccm lanza ccm.py con /usr/bin/python3; adaptador_c25 necesita numpy/sklearn (CCM_LISTO.md §3:
     «ccm.py corre con c25/.venv/bin/python3»). Aquí se usa escalera.PY_C25.
  2. escalera_ccm comprueba el sha del joblib vigente y pasa esa ruta a ccm.py; adaptador_c25.carga() lee el manifiesto
     C25_CONGELADO.json (y comprueba él el joblib). Se pasa el manifiesto de la misma carpeta.
Todo lo demás (r de cada escalón, contexto, libro) lo hace escalera.py.
"""
import json, os, subprocess, sys
from pathlib import Path

CODIGO = Path(__file__).resolve().parent.parent / "codigo"
sys.path.insert(0, str(CODIGO / "escalera"))
import escalera as E  # noqa: E402


def corre(ctx_ruta, salida_json, args_ccm):
    args = list(args_ccm)
    k = args.index("--c25-congelado")
    if args[k + 1].endswith(".joblib"):
        args[k + 1] = str(Path(args[k + 1]).parent / "C25_CONGELADO.json")
    cmd = ["nice", "-n", "15", str(E.PY_C25), str(E.CCM / "ccm.py")] + args + ["--contexto", str(ctx_ruta),
                                                                              "--salida", str(salida_json)]
    r = subprocess.run(cmd, capture_output=True, text=True, cwd=str(E.CCM), env=dict(os.environ, **E.HILOS))
    ok = r.returncode == 0 and Path(salida_json).exists()
    return {"rc": r.returncode, "stderr": r.stderr[-600:], "ccm": json.loads(Path(salida_json).read_text()) if ok else None}


if __name__ == "__main__":
    esc25, jl, ctx, sal = sys.argv[1:5]
    resto = sys.argv[5:]
    try:
        res = E.escalera_ccm(esc25, jl, ctx, sal, resto, corre=corre)
    except E.ErrorPrograma as e:
        sys.exit("error de programa: %s" % e)
    print(json.dumps({k: res[k] for k in ("condicion", "veredicto", "motivo", "vigente")}, ensure_ascii=False))
