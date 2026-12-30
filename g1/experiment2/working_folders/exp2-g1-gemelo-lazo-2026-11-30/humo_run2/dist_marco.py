#!/usr/bin/env python3
"""Distancia del cuerpo del G1 SIMULADO a las paredes de su mundo, a lo largo de una travesía (30-nov-2026).

Para qué: en el simulador el contador de choques de la pila casi no salta (b_lazo/LAZO_GEMELO_G1.md, B1 c), así que «0 choques»
no dice si el robot tocó el marco de la puerta. Esto lo mide con geometría, a partir del registro de la travesía:
  · el cuerpo: la ÚNICA caja de colisión del modelo que carga el simulador, g1_nav.urdf (modelo «full», el de por defecto en
    lab.launch.py:25): 0,30 m de fondo × 0,44 m de ancho, centrada en base_footprint (leído en gpuedge el 30-nov, sólo lectura;
    se pasa por la línea de órdenes, no se esconde aquí);
  · las paredes: las cajas <collision> de lab.world (todas sin giro), las que cortan la altura del cuerpo (0 a 1,10 m);
  · la trayectoria: las muestras del registro (x, y, yaw), interpoladas cada 2 cm y 1° para no saltarse un roce entre dos.
Una distancia de 0 es contacto (el simulador no deja que se atraviesen: pegado al marco, la distancia sale 0 o casi).

Es una MEDIDA del resultado en el simulador, no una entrada de ninguna política: el tamaño del cuerpo no se le da a nadie (I187).

  dist_marco.py --mundo lab.world --cuerpo 0.30 0.44 --marco OX OY EJE --centro -3.90 1.25 REGISTRO.json [REGISTRO.json …]
"""
import argparse
import json
import math
import re
import sys


def cajas_del_mundo(ruta, alto_cuerpo):
    t = open(ruta, encoding="utf-8").read()
    out = []
    for m in re.finditer(r"<collision name=\"([^\"]+)\">\s*<pose>([^<]+)</pose>\s*<geometry>\s*<box>\s*<size>([^<]+)</size>", t):
        x, y, z, r, p, yw = (float(v) for v in m.group(2).split())
        sx, sy, sz = (float(v) for v in m.group(3).split())
        if abs(r) > 1e-9 or abs(p) > 1e-9 or abs(yw) > 1e-9:
            raise SystemExit("caja girada en el mundo (%s): este guion sólo sabe de cajas sin giro" % m.group(1))
        if z + sz / 2 <= 0.0 or z - sz / 2 >= alto_cuerpo:
            continue                                         # no corta la altura del cuerpo
        out.append((m.group(1), [(x - sx / 2, y - sy / 2), (x + sx / 2, y - sy / 2), (x + sx / 2, y + sy / 2), (x - sx / 2, y + sy / 2)]))
    return out


def rect(x, y, yaw_deg, fondo, ancho):
    c, s = math.cos(math.radians(yaw_deg)), math.sin(math.radians(yaw_deg))
    return [(x + px * c - py * s, y + px * s + py * c) for px, py in
            ((fondo / 2, -ancho / 2), (fondo / 2, ancho / 2), (-fondo / 2, ancho / 2), (-fondo / 2, -ancho / 2))]


def _proy(poli, ax):
    v = [p[0] * ax[0] + p[1] * ax[1] for p in poli]
    return min(v), max(v)


def se_cortan(A, B):
    for poli in (A, B):
        for i in range(len(poli)):
            e = (poli[(i + 1) % len(poli)][0] - poli[i][0], poli[(i + 1) % len(poli)][1] - poli[i][1])
            ax = (-e[1], e[0])
            a0, a1 = _proy(A, ax); b0, b1 = _proy(B, ax)
            if a1 < b0 or b1 < a0:
                return False
    return True


def _punto_segmento(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    u = 0.0 if L == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return math.hypot(p[0] - (a[0] + u * dx), p[1] - (a[1] + u * dy))


def distancia(A, B):
    if se_cortan(A, B):
        return 0.0
    d = float("inf")
    for P, Q in ((A, B), (B, A)):
        for p in P:
            for i in range(len(Q)):
                d = min(d, _punto_segmento(p, Q[i], Q[(i + 1) % len(Q)]))
    return d


def a_puerta(marco, x, y, yaw):
    ox, oy, psi = marco
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
    dx, dy = x - ox, y - oy
    return -(dx * c + dy * s), -dx * s + dy * c, (yaw - psi + 180.0) % 360.0 - 180.0


def poses_interpoladas(S, paso_m=0.02, paso_deg=1.0):
    for a, b in zip(S, S[1:]):
        dyaw = (b["yaw"] - a["yaw"] + 180.0) % 360.0 - 180.0
        n = max(1, int(math.ceil(max(math.hypot(b["x"] - a["x"], b["y"] - a["y"]) / paso_m, abs(dyaw) / paso_deg))))
        for k in range(n):
            u = k / n
            yield a["t"] + u * (b["t"] - a["t"]), a["x"] + u * (b["x"] - a["x"]), a["y"] + u * (b["y"] - a["y"]), a["yaw"] + u * dyaw
    if S:
        yield S[-1]["t"], S[-1]["x"], S[-1]["y"], S[-1]["yaw"]


def mide(rec, cajas, cuerpo, marco, centro, radio):
    S = rec.get("samples") or []
    cerca = [(n, P) for n, P in cajas if min(math.hypot(px - centro[0], py - centro[1]) for px, py in P) < radio + 1.0]
    mejor = (float("inf"), None, None)
    contactos = 0; t_contacto = None; cruce = None; lado_prev = None; roces = 0
    crudo = float("inf")
    for s in S:                                              # mínimo en las muestras tal cual, sin interpolar
        if math.hypot(s["x"] - centro[0], s["y"] - centro[1]) <= radio:
            R0 = rect(s["x"], s["y"], s["yaw"], *cuerpo)
            crudo = min([crudo] + [distancia(R0, P) for _, P in cerca])
    for t, x, y, yw in poses_interpoladas(S):
        d_p, l_p, th_p = a_puerta(marco, x, y, yw)
        lado = d_p > 0
        if lado_prev is True and lado is False and cruce is None:
            cruce = dict(t=round(t, 2), l=round(l_p, 3), theta=round(th_p, 1))
        lado_prev = lado
        if math.hypot(x - centro[0], y - centro[1]) > radio:
            continue
        R = rect(x, y, yw, *cuerpo)
        for nombre, P in cerca:
            dd = distancia(R, P)
            if dd < mejor[0]:
                mejor = (dd, nombre, dict(t=round(t, 2), mapa=[round(x, 3), round(y, 3), round(yw, 1)],
                                          puerta=[round(d_p, 3), round(l_p, 3), round(th_p, 1)]))
            if dd < 0.005:
                roces += 1
            if dd < 0.01:
                contactos += 1
                t_contacto = t if t_contacto is None else t_contacto
    s0 = S[0] if S else None
    return dict(brazo=rec.get("arm"), resultado=rec.get("result"), duracion_s=rec.get("duration_s"),
                choques_que_cuenta_la_pila=(rec.get("summary") or {}).get("collisions"),
                rutina=(rec.get("env_g1") or {}).get("G1_DOOR_ENGAGE"),
                salida_en_puerta=None if s0 is None else [round(v, 3) for v in a_puerta(marco, s0["x"], s0["y"], s0["yaw"])],
                cruza_el_plano_de_la_puerta=cruce,
                distancia_minima_al_mundo_m=None if mejor[1] is None else round(mejor[0], 4), donde=mejor[2], caja=mejor[1],
                distancia_minima_en_muestras_m=None if crudo == float("inf") else round(crudo, 4),
                poses_a_menos_de_5_mm=roces, poses_a_menos_de_1_cm=contactos, primer_contacto_t=None if t_contacto is None else round(t_contacto, 2),
                muestras=len(S))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mundo", required=True); ap.add_argument("--cuerpo", type=float, nargs=2, required=True, metavar=("FONDO", "ANCHO"))
    ap.add_argument("--alto", type=float, default=1.10); ap.add_argument("--marco", type=float, nargs=3, required=True, metavar=("OX", "OY", "EJE"))
    ap.add_argument("--centro", type=float, nargs=2, required=True, metavar=("X", "Y")); ap.add_argument("--radio", type=float, default=2.0)
    ap.add_argument("registros", nargs="+")
    a = ap.parse_args(argv)
    cajas = cajas_del_mundo(a.mundo, a.alto)
    for f in a.registros:
        out = mide(json.load(open(f)), cajas, tuple(a.cuerpo), tuple(a.marco), tuple(a.centro), a.radio)
        out["fichero"] = f.rsplit("/", 1)[-1]
        print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
