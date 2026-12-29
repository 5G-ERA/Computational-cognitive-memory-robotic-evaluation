#!/usr/bin/env python3
"""Pruebas en frío de geometria.py y c1_waffle.py, con casos de resultado conocido. 2-oct-2026."""
import math
import sys
import os

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geometria as g  # noqa: E402
import c1_waffle as c1  # noqa: E402

fallos = 0


def ok(nombre, cond, detalle=""):
    global fallos
    print(("PASA  " if cond else "FALLA ") + nombre + (f"  ({detalle})" if detalle else ""))
    fallos += 0 if cond else 1


H = (-0.361, 0.361, -0.3065, 0.3065)
P = np.array([[0.5, 0.0], [0.0, -0.4], [0.1, 0.1]])          # el último cae dentro de la huella
p2, auto = g.fuera_de_huella(P, H)
ok("autoimpactos fuera", auto == 1 and len(p2) == 2, f"quitados {auto}")
ok("holgura en todas direcciones", abs(g.holgura_todas_direcciones(p2) - 0.4) < 1e-9, g.holgura_todas_direcciones(p2))
ok("holgura al cuerpo", abs(g.holgura_cuerpo(p2, H) - 0.0935) < 1e-9, g.holgura_cuerpo(p2, H))
ok("c0 sólo mira ±25°", abs(g.c0(np.array([[1.0, 0.0], [0.0, 0.5]])) - 1.0) < 1e-9)
ok("c0 tope 2,5", abs(g.c0(np.array([[0.0, 0.5]])) - 2.5) < 1e-9)
ok("sin puntos, sin holgura", g.holgura_todas_direcciones(np.zeros((0, 2))) is None)

pts = g.transforma(np.array([[1.0, 0.0]]), 2.0, 3.0, math.pi / 2)
ok("transforma rota y traslada", np.allclose(pts, [[2.0, 4.0]]))

PU = {"cx": 0.0, "cy": 0.0, "eje_deg": 0.0, "s_entrada": 0.10, "s_salida": 0.25}
H2 = (-0.361, 0.361, -0.30, 0.30)
casos = [((-1.5, 0.0, 0.0), 1, "fuera"), ((-1.0, 0.0, 0.0), 1, "aproximacion"), ((-0.4, 0.0, 0.0), 1, "pre_cruce"),
         ((0.0, 0.0, 0.0), 1, "parcial"), ((0.7, 0.0, 0.0), 1, "cruzado"), ((3.0, 0.0, 0.0), 1, "fuera"),
         ((-1.0, 1.2, 0.0), 1, "fuera"), ((1.0, 0.0, math.pi), -1, "aproximacion"), ((0.8, 0.0, math.pi), -1, "pre_cruce"), ((0.6, 0.0, math.pi), -1, "parcial"),
         ((-0.5, 0.0, math.pi), -1, "cruzado")]
for pose, sentido, esperada in casos:
    fase, det = g.fase_cruce(pose, PU, H2, sentido)
    ok(f"fase {pose} sentido {sentido:+d} = {esperada}", fase == esperada, f"sale {fase} {det}")
f_inc, d_inc = g.fase_cruce((-1.0, 0.0, 0.0), PU, H2, 1, cov_xy=0.5)
ok("AMCL incierto: fase calculada y marcada incierta", f_inc == "aproximacion" and d_inc["incierto"] is True)
ok("AMCL cierto: no marcada", g.fase_cruce((-1.0, 0.0, 0.0), PU, H2, 1, cov_xy=0.1)[1]["incierto"] is False)
ok("sin pose = sin resolver", g.fase_cruce(None, PU, H2, 1)[0] == "sin_resolver")

ts = [0.1 * i for i in range(11)]
ok("velocidad desde la pose", abs(g.velocidad(ts, [0.2 * t for t in ts], [0.0] * 11, 1.0) - 0.2) < 1e-9)
ok("velocidad sin datos", g.velocidad([0.0], [0.0], [0.0], 1.0) is None)

ok("C1: holgura y velocidad dentro = cruza", c1.decide(0.15, 0.50)["skill"] == "constrained_traversal")
ok("C1: holgura < 0,22 = para", c1.decide(0.15, 0.10)["skill"] == "protective_stop")
ok("C1: sin holgura = respaldo", c1.decide(None, 0.50)["skill"] == "protective_stop")
r = c1.decide(0.30, 0.50)
ok("C1: velocidad alta se acota a 0,20", r["skill"] == "constrained_traversal" and r["parameters"]["max_speed_mps"] == 0.20)
ok("C1: no representa lo que no tiene", r["epistemic_status"] == c1.NR and r["meta_role"] == c1.NR)

import validador as va  # noqa: E402
F = va.carga_fichas()
ok("validador: C1 vale en réplica", va.valida(c1.decide(0.15, 0.5), F, "replay") == [])
ok("validador: en físico no hay nada AVAILABLE", va.valida(c1.decide(0.15, 0.5), F, "physical") == ["CAPABILITY_INELIGIBLE"])
ok("validador: habilidad desconocida", va.valida({"skill": "volar", "parameters": {}}, F) == ["UNKNOWN_SKILL"])
ok("validador: fuera de rango", va.valida({"skill": "constrained_traversal", "parameters": {"max_speed_mps": 0.9}}, F) == ["OUT_OF_RANGE_PARAMETER"])
ok("validador: esquema", va.valida({"skill": "constrained_traversal", "parameters": {"rumbo": 1.0}}, F) == ["INVALID_PARAMETER_SCHEMA"])
ok("validador: ilegible", va.valida("cruza", F) == ["UNPARSABLE_OUTPUT"])
ok("validador: rol incompatible", va.valida({"skill": "protective_stop", "parameters": {}, "meta_role": "progress"}, F) == ["CAPABILITY_INELIGIBLE"])
ok("validador: UNAVAILABLE nunca", "CAPABILITY_INELIGIBLE" in va.valida({"skill": "alternative_route", "parameters": {}}, F, "replay"))
ok("validador: versión", va.valida({"skill": "protective_stop", "parameters": {}, "capability_version": "9"}, F) == ["VERSION_MISMATCH"])
import evidencia_vano as ev  # noqa: E402
# Puerta sintética: pared en x = 1,0–1,2 con hueco de 0,742 m centrado; paredes laterales del pasillo a ±1,4 m.
pared = [(x, y) for x in np.arange(1.0, 1.2001, 0.02) for y in np.arange(-1.5, 1.5001, 0.01) if abs(y) >= 0.371]
lat = [(x, s * 1.4) for x in np.arange(-0.5, 1.0, 0.02) for s in (1, -1)]
mueble = [(x, y) for x in np.arange(2.05, 2.20, 0.02) for y in np.arange(-0.4, 0.41, 0.02)]   # detrás de la puerta, más allá del frente al acabar el recorrido (≈1,97)
PP = np.array(pared + lat + mueble)
vd = ev.detecta_vano(PP)
ok("evidencia: detecta el vano sintético", vd is not None and abs(vd[1]) < 0.02 and abs(vd[2] - 0.742) < 0.03 and abs(vd[3]) < 0.05, vd)
hb, sb = ev.holgura_barrido(PP, vd)
ok("evidencia: holgura de barrido ≈ 0,371 − 0,3065", abs(hb - 0.0645) < 0.012, (hb, sb))
PP2 = PP + np.array([0.0, 0.05])    # robot 5 cm descentrado: el eje se ve desplazado, el barrido va por el eje
hb2, _ = ev.holgura_barrido(PP2, ev.detecta_vano(PP2))
ok("evidencia: barrido por el eje no depende del descentrado del robot", abs(hb2 - hb) < 0.012, (hb2, hb))
ok("evidencia: sin vano, sin barrido", math.isnan(ev.holgura_barrido(PP, None)[0]))
ok("evidencia: el barrido no llega al mueble de detrás", ev.holgura_barrido(PP, vd)[0] > 0.05, ev.holgura_barrido(PP, vd))
ok("evidencia: con largo corto no llega a la puerta", ev.holgura_barrido(PP, vd, largo=0.3)[0] > 0.3, ev.holgura_barrido(PP, vd, largo=0.3))
print(f"\n{'TODO PASA' if not fallos else str(fallos) + ' FALLOS'} · regla C1 {c1.HUELLA_REGLA}")
sys.exit(1 if fallos else 0)
