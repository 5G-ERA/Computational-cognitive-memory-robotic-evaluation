#!/usr/bin/env python3
"""Huellas de UN árbol (sha256, tamaño, mtime de cada fichero), para demostrar que no se tocó. Sólo lee bytes para el
sha256; no imprime contenido. Las rutas vetadas sólo se anotan. Uso: huellas_arbol.py RAIZ SALIDA.json
                                                              o: huellas_arbol.py --compara ANTES.json DESPUES.json"""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from huellas import VETO, sha  # noqa: E402


def arbol(raiz):
    out = {}
    for d, sub, fs in os.walk(raiz):
        sub[:] = sorted(s for s in sub if s != "__pycache__")
        for n in sorted(fs):
            p = Path(d) / n
            if any(v in str(p) for v in VETO):
                out[str(p)] = "VETADA_NO_SE_ABRE"
                continue
            if p.is_symlink():
                out[str(p)] = "enlace->" + os.readlink(p)
                continue
            st = p.stat()
            out[str(p)] = [sha(p), st.st_size, st.st_mtime_ns]
        for s in sub:                                   # los directorios también, por si aparece o desaparece uno vacío
            out[str(Path(d) / s) + "/"] = "dir"
    return out


def main():
    if sys.argv[1] == "--compara":
        a = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
        b = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8"))
        ha, hb = a["huellas"], b["huellas"]
        dif = sorted(k for k in set(ha) | set(hb) if ha.get(k) != hb.get(k))
        print("antes %s (%d) · después %s (%d) · diferencias: %d" % (a["cuando"], len(ha), b["cuando"], len(hb), len(dif)))
        for k in dif[:40]:
            print("   ", "NUEVA" if k not in ha else ("DESAPARECIDA" if k not in hb else "CAMBIADA"), k)
        sys.exit(1 if dif else 0)
    t0 = time.time()
    h = arbol(sys.argv[1])
    out = {"cuando": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "raiz": sys.argv[1], "n": len(h),
           "segundos": round(time.time() - t0, 1), "huellas": h}
    Path(sys.argv[2]).write_text(json.dumps(out, indent=0, sort_keys=True) + "\n", encoding="utf-8")
    print("huellas: %d rutas · %s · %.1f s" % (len(h), out["cuando"], time.time() - t0))


if __name__ == "__main__":
    main()
