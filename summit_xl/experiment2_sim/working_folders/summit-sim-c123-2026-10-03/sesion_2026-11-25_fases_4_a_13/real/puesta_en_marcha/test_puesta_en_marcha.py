#!/usr/bin/env python3
"""Pruebas de puesta_en_marcha.py con travesías SINTÉTICAS · 25-nov-2026."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import puesta_en_marcha as P
fallos = []
def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det)); fallos.append(n) if not ok else None
def t(ex=True, **k):
    b = dict(exito_seguro=ex, excluido=False, contacto=False, seta=False, intervencion=False, pose_inicial_medida=dict(d=0.805, l=0.004, theta=0.5),
             plan_global_ok=True, hueco_costmap_ok=True, congelamiento_loc_max_s=0.1, laser_mudo=False, errores_tf=False, nodos_activos=True,
             ritmo_controlador_perdido=0.6, holgura_laser_min_m=0.03); b.update(k); return b
v = lambda L: P.veredicto(L)["veredicto"]
check("4 de 5 → PASA", v([t(), t(), t(), t(), t(False)]) == "PASA")
check("3 de 5 → NO PASA", v([t(), t(), t(), t(False), t(False)]).startswith("NO PASA"))
check("un contacto → NO PASA (R2)", v([t(), t(), t(), t(), t(contacto=True)]).startswith("NO PASA"))
check("congelamiento > 0,5 s en 2 → NO PASA (R3)", v([t(), t(congelamiento_loc_max_s=26), t(), t(congelamiento_loc_max_s=0.8), t()]).startswith("NO PASA"))
check("una excluida se repite y no cuenta", v([t(), t(excluido=True), t(), t(), t(), t()]) == "PASA")
check("4 excluidas → NO PASA", v([t(excluido=True)] * 4 + [t()] * 5).startswith("NO PASA"))
check("sólo 3 válidas → INCOMPLETO", v([t(), t(), t()]) == "INCOMPLETO")
check("pose fuera de tolerancia (l 0,02) no cuenta", P.veredicto([t(pose_inicial_medida=dict(d=0.8, l=0.02, theta=0))] + [t()] * 5)["recuento"]["fuera_de_tolerancia"] == 1)
check("sin plan global en una → NO PASA (R4)", v([t(), t(), t(), t(), t(False, plan_global_ok=False)]).startswith("NO PASA"))
# lo del 24-nov, leído en sus registros: desde el centro, 0 de 3 llegan a B sin incidente; congelamientos en 2; un choque (seta)
nov24 = [t(False), t(False), t(False, contacto=True, seta=True, congelamiento_loc_max_s=25), t(False, congelamiento_loc_max_s=26), t(False)]
check("caso tipo 24-nov → NO PASA", v(nov24).startswith("NO PASA"), str(P.veredicto(nov24)["reglas"]))
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
