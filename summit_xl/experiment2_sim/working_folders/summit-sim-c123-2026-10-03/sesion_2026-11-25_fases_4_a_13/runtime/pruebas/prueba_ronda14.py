#!/usr/bin/env python3
"""Batería de la RONDA 14 (27-nov-2026; runtime_humo/RONDA14.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo
inventado, en temporales propios que se borran. La D4 es FALSA (…SINTETICA….tar). Las comprobaciones están en ensayo14.py
(las mismas corren en el humo de gpuedge):
  D · el bloque «decisiones» del acta (las cinco de Adrián del 27-nov-2026 11:20), por valor, en el acta, el resumen y el informe;
  C · que el código casa con cada una: (2) una evaluación por registro, (3) el sha completo de revisados.json, (4) Python se
      apunta y no para, (5) el fallo de la política cuenta como no cruza, (6) X6 y la SECUNDARIA;
  m1.1, el comentario de MAPAS_D4_EVAL y K (RECETA_EVAL = el disco).
  python3 -B pruebas/prueba_ronda14.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import json, os, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import mundo_r11 as MW         # noqa: E402
import ensayo14 as E14         # noqa: E402
import ensayo15 as E15         # noqa: E402
# RONDA 15 (REVISION_RONDA14 G1): las decisiones llevan ahora el texto LITERAL del ancla; ensayo14.py no se toca (regla de la ronda)
# y aquí se le dan los textos de ensayo15.TEXTOS_LITERALES, que no son una copia de la constante sino lo que pegó el encargo.
E14.TEXTOS = dict(E15.TEXTOS_LITERALES)
RES = []
X = MW.rutas(R)
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.normpath(os.path.join(R, "..", "llm", "llm_comun.py")),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"))


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:500] if det and not cond else ""), flush=True)


with tempfile.TemporaryDirectory(prefix="r14d_") as T:
    E14.decisiones(T, F, sys.executable, ok)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
