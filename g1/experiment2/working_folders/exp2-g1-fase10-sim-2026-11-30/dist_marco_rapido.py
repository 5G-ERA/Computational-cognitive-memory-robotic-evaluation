#!/usr/bin/env python3
"""La MISMA medida que humo_run2/dist_marco.py (distancia del cuerpo simulado a las paredes a lo largo de la travesía), más rápida
(30-nov-2026, a petición de Adrián: «y como hacemos q vaya mas rapido?»).

Devuelve, de una sola pasada, lo mismo que dos llamadas a dist_marco.mide —una con el radio de toda la travesía y otra con el de la
zona de la puerta— en los campos que usa el análisis: distancia mínima, caja, dónde, recuentos bajo 5 mm y 1 cm, y el corte del plano
de la puerta. Lo único que cambia es el orden de las cuentas:

  · en cada pose se calcula de golpe (numpy), para todas las cajas, una COTA INFERIOR de su distancia al cuerpo: la distancia del
    centro del robot a la caja menos la semidiagonal del cuerpo (ningún punto del cuerpo está más lejos del centro que eso);
  · la distancia exacta (las mismas funciones de dist_marco.py) se calcula sólo para las cajas cuya cota no pase de max(mejor hasta
    ahora, 1 cm). Una caja descartada está más lejos que el mejor valor y que 1 cm: no habría cambiado ni el mínimo ni los recuentos;
  · se recorre la travesía una vez para las dos medidas, cada una con su filtro de cajas y de poses, que son los de dist_marco.mide.

Las cajas se recorren en el mismo orden y con la misma regla de desempate («<» estricto), así que salen también la misma caja y el
mismo sitio. Se comprueba contra la lenta en el piloto, campo a campo, antes de usarla.
"""
import math
import site
import sys

sys.path.append(site.getusersitepackages())
sys.dont_write_bytecode = True
import numpy as np                                             # noqa: E402

sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/humo_run2")
import dist_marco as DMK                                       # noqa: E402

HOLGURA_NUMERICA = 1e-9                                        # que un redondeo de la cota no descarte una caja que sí cuenta


def mide_dos(rec, cajas, cuerpo, marco, centro, radio_puerta, radio_toda):
    S = rec.get("samples") or []
    nombres = [n for n, _ in cajas]
    P = [poli for _, poli in cajas]
    x0 = np.array([min(p[0] for p in poli) for poli in P]); x1 = np.array([max(p[0] for p in poli) for poli in P])
    y0 = np.array([min(p[1] for p in poli) for poli in P]); y1 = np.array([max(p[1] for p in poli) for poli in P])
    esquina = np.array([min(math.hypot(px - centro[0], py - centro[1]) for px, py in poli) for poli in P])
    radios = dict(toda=radio_toda, puerta=radio_puerta)
    cerca = {k: esquina < rad + 1.0 for k, rad in radios.items()}      # el filtro de cajas de dist_marco.mide
    semidiag = math.hypot(cuerpo[0] / 2, cuerpo[1] / 2)
    res = {k: dict(mejor=float("inf"), caja=None, donde=None, roces=0, contactos=0) for k in radios}
    cruce, lado_prev = None, None
    for t, x, y, yw in DMK.poses_interpoladas(S):
        d_p, l_p, th_p = DMK.a_puerta(marco, x, y, yw)
        lado = d_p > 0
        if lado_prev is True and lado is False and cruce is None:
            cruce = dict(t=round(t, 2), l=round(l_p, 3), theta=round(th_p, 1))
        lado_prev = lado
        dc = math.hypot(x - centro[0], y - centro[1])
        activas = [k for k, rad in radios.items() if dc <= rad]        # el filtro de poses de dist_marco.mide
        if not activas:
            continue
        cota = np.hypot(np.maximum(np.maximum(x0 - x, 0.0), x - x1), np.maximum(np.maximum(y0 - y, 0.0), y - y1)) - semidiag
        limite = max(max(res[k]["mejor"] for k in activas), 0.01)
        elegibles = np.zeros(len(P), dtype=bool)
        for k in activas:
            elegibles |= cerca[k]
        idx = np.nonzero((cota <= limite + HOLGURA_NUMERICA) & elegibles)[0]
        if len(idx) == 0:
            continue
        R = DMK.rect(x, y, yw, *cuerpo)
        dd = [(int(i), DMK.distancia(R, P[i])) for i in idx]
        for k in activas:
            q = res[k]
            for i, v in dd:
                if not cerca[k][i]:
                    continue
                if v < q["mejor"]:
                    q.update(mejor=v, caja=nombres[i], donde=dict(t=round(t, 2), mapa=[round(x, 3), round(y, 3), round(yw, 1)],
                                                                  puerta=[round(d_p, 3), round(l_p, 3), round(th_p, 1)]))
                if v < 0.005:
                    q["roces"] += 1
                if v < 0.01:
                    q["contactos"] += 1
    out = {}
    for k, q in res.items():
        out[k] = dict(distancia_minima_al_mundo_m=None if q["caja"] is None else round(q["mejor"], 4), caja=q["caja"], donde=q["donde"],
                      poses_a_menos_de_5_mm=q["roces"], poses_a_menos_de_1_cm=q["contactos"], cruza_el_plano_de_la_puerta=cruce)
    return out["toda"], out["puerta"]
