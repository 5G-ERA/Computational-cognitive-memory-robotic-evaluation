#!/usr/bin/env python3
"""Batería de la RONDA 16 (27-nov-2026; runtime_humo/RONDA16.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo inventado,
en temporales propios que se borran; las comprobaciones están en ensayo16.py (las mismas corren en el humo de gpuedge):
  DEC16 · las decisiones contra runtime/DECISIONES_LITERAL_ANCLA.md por sha y por texto;  Q16 · H1–H8 (el AST solo no las para; el sha sí);
  H16 · Holm de la I174 (m = 3; B1 secundarias);  PROC16 · el procedimiento sin preguntar;
  E16 · el §13.2 de punta a punta con C3 CONSTRUIDA (listas de las cuatro, plan_lazo, lo del bucle antes de las colas, evalua_131 con
        C3, analiza_runtime e informe con cuatro políticas) sobre un acta de PRUEBA y una D4 FALSA;  K · RECETA_EVAL = el disco.
  python3 -B pruebas/prueba_ronda16.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import json, os, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import mundo_r11 as MW         # noqa: E402
import ensayo16 as E16         # noqa: E402
RES = []
X = MW.rutas(R)
LLM = os.path.normpath(os.path.join(R, "..", "llm"))
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.join(LLM, "llm_comun.py"),
         LLM_COMUN_VIEJO=os.path.join(LLM, "llm_comun.py.antes_20261128r"), LLM_PRUEBAS=os.path.join(LLM, "pruebas"),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], ESC_C2=X["ESC_C2_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"),
         PROC=os.path.join(R, "PROCEDIMIENTO_ACTA.md"), REVISADOS=os.path.join(R, "revisados.json"), PY_ETIQUETA=None,
         DEC=os.path.join(R, "DECISIONES_LITERAL_ANCLA.md"))


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:700] if det and not cond else ""), flush=True)


E16.decisiones_literales(F, ok)
with tempfile.TemporaryDirectory(prefix="r16q_") as T:
    E16.equivalencia_h(T, F, sys.executable, ok)
E16.holm(F, ok)
E16.procedimiento(F, ok)
with tempfile.TemporaryDirectory(prefix="r16e_") as T:
    out = E16.e2e_c3(os.path.realpath(T), F, sys.executable, ok)
    if not out or not out.get("I"):
        ok("E16.fin · el ensayo de punta a punta llega al informe", False)
from rt import acta as AC   # noqa: E402
rec = {"lector_d4.py": E16.sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": E16.sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": E16.sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": E16.sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K.0 · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol", rec == AC.RECETA_EVAL,
   {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
