#!/usr/bin/env python3
"""Prueba en seco de dos cambios del 30-nov (revisión en contra, P4e y P3): `resumen --ultimo` busca la travesía por su
etiqueta (arm) y no «la más nueva», y la regla de la pregunta 3 (`regla_q3`) con el `off` del evento door_center.
Registros INVENTADOS, con la forma que lee `resumen`; nada del gemelo. Escribe sólo en una carpeta temporal.

    /usr/bin/python3 -I -B pruebas/prueba_arm_y_regla.py
"""
import contextlib
import io
import json
import os
import sys
import tempfile

AQUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.join(AQUI, "humo"))
import humo_gemelo as H                    # noqa: E402

MARCO = ["-3.438", "0.894", "152.95"]
PILA = ["-3.90", "1.25", "135.0", "0.85"]
fallos = []


def comprueba(que, ok):
    print("  %s  %s" % ("PASA   " if ok else "NO PASA", que))
    if not ok:
        fallos.append(que)


def registro(arm, puesto, parada, off=-0.035, con_centro=True):
    ev = [dict(kind="door_engage", t=6.0, x=puesto[0], y=puesto[1], dir="AB")]
    if con_centro:
        ev.append(dict(kind="door_center", t=6.3, x=puesto[0], y=puesto[1], off=off, gap=0.66))
    if parada:
        ev.append(dict(kind="door_frozen", t=20.0, x=parada[0], y=parada[1], yaw=parada[2], he=-2.0, quieto_s=2.1, ref="map"))
    S = [dict(t=5.5, x=puesto[0], y=puesto[1], yaw=puesto[2], phase="NAV")]
    if parada:
        S.append(dict(t=20.0, x=parada[0], y=parada[1], yaw=parada[2], phase="ENG-ALF"))
    return dict(arm=arm, result="reached", duration_s=40.0, summary=dict(collisions=0), env="sim",
                env_g1={"G1_DOOR_HOLD_S": "2.0", "G1_ENV": "sim"}, samples=S, events=ev)


def corre(argv):
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = H.main(argv)
    return rc, buf.getvalue()


with tempfile.TemporaryDirectory() as d:
    # dos travesías: la más nueva es la del «disco»; se pide la de la «c3»
    json.dump(registro("HUMO_Q3_c3", (-2.789, 0.450, 141.9), (-3.20, 0.60, 136.0)), open(os.path.join(d, "20261130_120000_ours_B.json"), "w"))
    json.dump(registro("HUMO_Q3_disco", (-3.117, 0.733, 137.8), (-3.12, 0.735, 136.5)), open(os.path.join(d, "20261130_120500_ours_B.json"), "w"))
    json.dump(dict(nota="no es una travesía"), open(os.path.join(d, "visibilidad_ses_gemelo.json"), "w"))

    rc, out = corre(["resumen", "--ultimo", d, "--arm", "HUMO_Q3_c3", "--marco", *MARCO, "--pila", *PILA, "--puesto", "-2.789", "0.450", "141.9"])
    j = json.loads(out) if rc == 0 else {}
    comprueba("--ultimo con --arm coge la travesía de esa etiqueta y no la más nueva", rc == 0 and j.get("brazo") == "HUMO_Q3_c3"
              and j.get("fichero") == "20261130_120000_ours_B.json")
    r = j.get("regla_q3", {})
    print("     regla_q3 (c3):", json.dumps(r, ensure_ascii=False))
    # a mano, con la fórmula de g1_goto.py:2693-2694 (ux = cos 135°, uy = sin 135°, off = −0,035):
    #   x = −3,90 + 0,85·0,7071 + 0,035·0,7071 = −3,274 ;  y = 1,25 − 0,85·0,7071 + 0,035·0,7071 = 0,674
    # (la primera versión de esta prueba esperaba 0,624: error de signo de quien la escribió, no del guion)
    comprueba("punto previo de la pila con off −0,035: (−3,274; 0,674)", r.get("punto_previo_de_la_pila") == [-3.274, 0.674])
    comprueba("c3 puesto lejos de su punto previo y parado cerca de él → «va a su punto previo»", r.get("lectura") == "va a su punto previo")

    rc, out = corre(["resumen", "--ultimo", d, "--arm", "HUMO_Q3_disco", "--marco", *MARCO, "--pila", *PILA, "--puesto", "-3.117", "0.733", "137.8"])
    r = json.loads(out).get("regla_q3", {}) if rc == 0 else {}
    print("     regla_q3 (disco):", json.dumps(r, ensure_ascii=False))
    comprueba("puesto ya en su disco y parado ahí mismo → «cruza desde donde se puso»", rc == 0 and r.get("lectura") == "cruza desde donde se puso")

    rc, out = corre(["resumen", "--ultimo", d, "--arm", "HUMO_Q2_9", "--marco", *MARCO])
    comprueba("una etiqueta sin registro → código 3 y ningún resumen de otra travesía", rc == 3 and "no hay ninguna travesía" in out)
    rc, out = corre(["resumen", "--ultimo", d, "--marco", *MARCO])
    comprueba("--ultimo sin --arm → código 3", rc == 3)
    rc, out = corre(["resumen", "--dataset", os.path.join(d, "20261130_120500_ours_B.json"), "--arm", "HUMO_Q3_c3", "--marco", *MARCO])
    comprueba("--dataset con un --arm que no es el suyo → código 3", rc == 3 and "no de HUMO_Q3_c3" in out)

    json.dump(registro("HUMO_Q3_sin", (-2.789, 0.450, 141.9), None, con_centro=False), open(os.path.join(d, "20261130_121000_ours_B.json"), "w"))
    rc, out = corre(["resumen", "--ultimo", d, "--arm", "HUMO_Q3_sin", "--marco", *MARCO, "--pila", *PILA])
    r = json.loads(out).get("regla_q3", {}) if rc == 0 else {}
    comprueba("sin door_frozen ni door_center: la regla no se aplica y lo dice", rc == 0 and r.get("sin_door_center") is True
              and str(r.get("lectura", "")).startswith("sin parada"))

print("\nRESULTADO: %s" % ("TODO PASA" if not fallos else "NO PASAN %d: %s" % (len(fallos), fallos)))
sys.exit(1 if fallos else 0)
