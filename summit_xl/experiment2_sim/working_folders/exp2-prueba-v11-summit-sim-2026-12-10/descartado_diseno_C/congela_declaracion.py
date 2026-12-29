#!/usr/bin/env python3
"""Escribe la declaración final con las huellas de los guiones y de las listas, en sólo lectura. No corre nada."""
import hashlib, os, sys, time
A = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def sha(r): return hashlib.sha256(open(os.path.join(A, r), "rb").read()).hexdigest()
cuerpo = open(os.path.join(A, "DECLARACION_cuerpo.md"), encoding="utf-8").read()
hora = sys.argv[1]; listas = sys.argv[2]
tabla = "\n".join("- `%s`  %s" % (sha(r), r) for r in ("guiones/muestrea_zona.py", "guiones/plan_pv.py", "guiones/prepara_pv.sh",
                                                         "guiones/evalua_prueba.py", "guiones/regresion_318.py", "salida/candidatas.jsonl"))
txt = cuerpo.replace("@@HORA@@", hora).replace("@@HUELLAS@@", tabla).replace("@@LISTAS@@", listas)
assert "@@" not in txt
out = os.path.join(A, "DECLARACION_PRUEBA_V11_SUMMIT_SIM_2026-12-10.md")
with open(out, "x", encoding="utf-8") as f: f.write(txt)
os.chmod(out, 0o444); print(out); print(hashlib.sha256(txt.encode()).hexdigest())
