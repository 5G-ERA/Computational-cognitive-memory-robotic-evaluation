#!/usr/bin/env python3
"""La escalera del mapa (arreglos/SI_ALGO_NO_SALE.md §2) aplicada A MANO, igual que escalera.escalera_ccm · 25-nov-2026.

Por qué a mano: `escalera.py ccm` exige `--escalera-c25 …/ESCALERA_C25.json`, que no existe (C25_REAL.md §7: E0 de C2.5
se corrió con construye_c25.py directo y nadie ha fabricado ese fichero), y además lanza ccm.py con /usr/bin/python3,
que no tiene sklearn, así que con adaptador_c25.py no podría cargar el C2.5 real. Aquí se hace lo mismo que su
`escalera_ccm` (mismos escalones R_ESCALERA, mismo contexto `dict(ctx, chi2_3gl_095=r*r, _escalon=…)`, el primero con
elegido se queda, si no FALLIDA) pero con el intérprete de c25/.venv. El libro se llama ESCALERA_CCM_a_mano.json para que
nadie lo tome por uno de escalera.py.

  python escalera_ccm_a_mano.py --salida DIR -- ARGS_DE_CCM (sin --contexto ni --salida)
"""
import hashlib, json, os, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CCM = AQUI.parent
RAIZ = CCM.parent
HOJA = RAIZ / "arreglos" / "SI_ALGO_NO_SALE.md"
ESC = RAIZ / "escalera" / "escalera.py"
PY = RAIZ / "c25" / ".venv" / "bin" / "python3"
R_ESCALERA = (1.959963984540054, 1.0)  # = escalera.R_ESCALERA (comprobado abajo leyendo el fuente)
HILOS = {v: "1" for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "VECLIB_MAXIMUM_THREADS",
                          "NUMEXPR_NUM_THREADS")}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def hora():
    return subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()


def main():
    i = sys.argv.index("--")
    salida = Path(sys.argv[sys.argv.index("--salida") + 1]); args = sys.argv[i + 1:]
    assert "R_ESCALERA = (1.959963984540054, 1.0)" in ESC.read_text(), "escalera.py cambió sus escalones"
    if salida.exists():
        sys.exit("%s ya existe: una escalera no se reanuda" % salida)
    salida.mkdir(parents=True)
    ctx = json.loads((CCM / "contexto_fijo.json").read_text())
    r0 = ctx["chi2_3gl_095"] ** 0.5
    libro = {"condicion": "CCM", "hecho": hora(), "a_mano": True,
             "por_que_a_mano": "no existe ESCALERA_C25.json (no se fabrica) y escalera.py corre ccm.py con /usr/bin/python3 sin sklearn",
             "hoja": {"ruta": str(HOJA), "sha256": sha(HOJA)}, "escalera_py_sha256_leido": sha(ESC),
             "c25_congelado_sha256": sha(args[args.index("--c25-congelado") + 1]),
             "pasos": [], "veredicto": None, "motivo": None, "vigente": None}
    escalones = [("E0", r0)] + [("E%d" % (k + 1), r) for k, r in enumerate(x for x in R_ESCALERA if x < r0 - 1e-9)]
    for esc, r in escalones:
        c = dict(ctx, chi2_3gl_095=r * r, _escalon="%s · r = %.4f σ (arreglos/SI_ALGO_NO_SALE.md §2)" % (esc, r))
        cr = salida / ("contexto_%s.json" % esc)
        cr.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
        sj = salida / ("ccm_%s.json" % esc)
        p = subprocess.run(["nice", "-n", "15", str(PY), str(CCM / "ccm.py")] + args + ["--contexto", str(cr), "--salida", str(sj)],
                           capture_output=True, text=True, cwd=str(CCM), env=dict(os.environ, PYTHONDONTWRITEBYTECODE="1", **HILOS))
        if p.returncode != 0 or not sj.exists():
            libro["pasos"].append({"escalon": esc, "r_sigma": r, "hora": hora(), "resultado": "error de programa", "stderr": p.stderr[-300:]})
            libro.update(veredicto="ERROR", motivo="error de programa en %s: no sube la escalera (hoja §0.6)" % esc, cerrado=hora())
            break
        m = json.loads(sj.read_text()); sel = m["seleccion"]
        libro["pasos"].append({"escalon": esc, "r_sigma": r, "hora": hora(), "contexto_sha256": sha(cr),
                               "ccm": {"ruta": str(sj), "sha256": sha(sj)}, "elegibles": sel.get("elegibles"),
                               "elegido": sel.get("elegido"),
                               "criterios_que_fallan": {k["id"]: [n for n, v in k["criterios"].items() if not v["pasa"]]
                                                        for k in m["componentes"] if not k.get("elegible")}})
        if sel.get("elegido") is not None:
            libro.update(veredicto="OK", motivo="mapa con componente elegido en %s (r = %.4f σ)" % (esc, r),
                         vigente={"escalon": esc, "r_sigma": r, "ccm": str(sj), "sha256": sha(sj), "elegido": sel["elegido"]},
                         cerrado=hora())
            break
    else:
        libro.update(veredicto="FALLIDA", motivo="C3 se informa como fallida: el mapa no tiene ningún componente elegible ni con "
                     "r = %.2f σ; no se reconstruye" % escalones[-1][1], cerrado=hora())
    (salida / "ESCALERA_CCM_a_mano.json").write_text(json.dumps(libro, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps({"veredicto": libro["veredicto"], "motivo": libro["motivo"],
                      "pasos": [(s["escalon"], round(s["r_sigma"], 4), s.get("elegido")) for s in libro["pasos"]]}, ensure_ascii=False))


if __name__ == "__main__":
    main()
