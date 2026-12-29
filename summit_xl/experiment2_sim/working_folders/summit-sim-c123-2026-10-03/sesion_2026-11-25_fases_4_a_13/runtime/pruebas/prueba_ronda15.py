#!/usr/bin/env python3
"""Batería de la RONDA 15 (27-nov-2026; runtime_humo/RONDA15.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo inventado,
en temporales propios que se borran; las comprobaciones están en ensayo15.py (las mismas corren en el humo de gpuedge):
  EV · escribe_acta --tipo evaluacion de punta a punta (G4): C2 inventada entera validada con el llm_comun VIEJO, C3 política con el
       NUEVO, la C3 de la regla anterior como histórico; lee, congela y carga estricta;  N · lo que tiene que parar;
  Q · la equivalencia de los dos llm_comun por sus dos lados;  DEC · el texto literal y las aclaraciones;  PROC · el procedimiento;
  L · abre con el mismo manifiesto PARA (A2) y retira con la guarda de la raíz (m1.2); K · RECETA_EVAL = el disco.
  python3 -B pruebas/prueba_ronda15.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import json, os, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import mundo_r11 as MW         # noqa: E402
import ensayo15 as E15         # noqa: E402
RES = []
X = MW.rutas(R)
LLM = os.path.normpath(os.path.join(R, "..", "llm"))
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.join(LLM, "llm_comun.py"),
         LLM_COMUN_VIEJO=os.path.join(LLM, "llm_comun.py.antes_20261128r"), LLM_PRUEBAS=os.path.join(LLM, "pruebas"),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], ESC_C2=X["ESC_C2_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"),
         PROC=os.path.join(R, "PROCEDIMIENTO_ACTA.md"), REVISADOS=os.path.join(R, "revisados.json"), PY_ETIQUETA=None)


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:700] if det and not cond else ""), flush=True)


E15.decisiones_y_procedimiento(F, ok)
with tempfile.TemporaryDirectory(prefix="r15q_") as T:
    E15.equivalencia(T, F, sys.executable, ok)
with tempfile.TemporaryDirectory(prefix="r15e_") as T:
    E15.evaluacion(os.path.realpath(T), F, sys.executable, ok)
with tempfile.TemporaryDirectory(prefix="r15l_") as T:
    E15.lector(os.path.realpath(T), F, sys.executable, ok)
from rt import acta as AC   # noqa: E402
rec = {"lector_d4.py": E15.sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": E15.sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": E15.sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": E15.sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K.0 · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol", rec == AC.RECETA_EVAL,
   {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
