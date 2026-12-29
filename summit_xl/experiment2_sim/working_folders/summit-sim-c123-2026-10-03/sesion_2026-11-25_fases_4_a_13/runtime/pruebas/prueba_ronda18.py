#!/usr/bin/env python3
"""Batería de la RONDA 18 (27-nov-2026; runtime_humo/RONDA18.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo inventado,
en temporales propios que se borran; las comprobaciones están en ensayo18.py (las mismas corren en el humo de gpuedge):
  H18 · Holm según el §21 del protocolo del 24-nov (6 secundarias en la simulación, sin primaria; la I174 como aceptación de Holm y la
  corrección del agente PENDIENTE de Renxi; m8 con la familia de 6);  PD18 · la cita de PDb (G1 de la revisión 17) y B1/L131 con el
  24-nov;  PROC18 · m1 (paso 1 al día, la orden 1b dos veces), 1d, m2 (8 órdenes), m4;  RV18 · «tambien_revisado» (m4) en el código;
  E18 · sobre el §13.2 de punta a punta con C3 del E16 (acta de PRUEBA, D4 FALSA), más E17 y PD17/M17 de la ronda 17 con sus
  condiciones nuevas;  K · RECETA_EVAL = el disco.
  python3 -B pruebas/prueba_ronda18.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import json, os, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import mundo_r11 as MW         # noqa: E402
import ensayo16 as E16         # noqa: E402
import ensayo17 as E17         # noqa: E402
import ensayo18 as E18         # noqa: E402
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


E18.holm(F, ok)
E18.cita_pdb(F, ok)
E18.procedimiento(F, ok, sys.executable)
E18.revisados(F, ok)
E17.por_defecto(F, ok)                                   # PD17 con PD17.2 nueva (la cita de PDb)
E17.textos(F, ok)                                        # M17 con M17.1 nueva (el texto del informe)
with tempfile.TemporaryDirectory(prefix="r18e_") as T:
    sub = []
    out = E16.e2e_c3(os.path.realpath(T), F, sys.executable, lambda n, c, d="": sub.append((n.split(" ")[0], bool(c), str(d)[:300])))
    ok("E18.e16 · el E16 entero (E16.0–E16.12, H16.4) pasa con el código de la ronda 18 (%d de %d)" % (sum(c for _, c, _ in sub), len(sub)),
       sub and all(c for _, c, _ in sub), [(n, d) for n, c, d in sub if not c])
    E17.sobre_e16(out, ok)
    E18.sobre_e16(out, ok)
from rt import acta as AC   # noqa: E402
rec = {"lector_d4.py": E16.sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": E16.sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": E16.sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": E16.sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K.0 · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol", rec == AC.RECETA_EVAL,
   {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
