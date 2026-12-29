#!/usr/bin/env python3
"""Tabla de holguras izquierda/derecha sobre la rejilla del CCM, con el MAPA de Nav2 · 25-nov-2026.

Misma definición que left_clearance / right_clearance de la vista de política: analiza_rc.Celdas.lados() sobre el mapa
de Nav2 (MAPA_NAV), en la pose (d, l, θ) llevada al mapa con huella_b1.de_puerta(). Es geometría: no lee ningún ensayo.
Necesita numpy, PIL y yaml (el Mac no los tiene): se corre donde estén guiones_final/ y el mapa, con nice.

  MAPA_NAV=…/mapa_robot/rbk_….yaml nice -n 15 python3 geometria_mapa.py --guiones DIR_guiones_final \
        [--contexto contexto_fijo.json] --salida holguras_rejilla.json

[C] escrito contra analiza_rc.py (sha b7065b31…) y huella_b1.py (30d81390…). NO EJECUTADO todavía.
"""
import argparse, hashlib, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ccm import Rejilla, REJILLA_DEFECTO, veta  # noqa: E402


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--guiones", required=True); ap.add_argument("--salida", required=True)
    ap.add_argument("--contexto"); a = ap.parse_args()
    veta(a.salida)
    sys.path.insert(0, os.path.abspath(a.guiones))
    import analiza_rc, huella_b1  # noqa: E402
    mapa = os.environ.get("MAPA_NAV")
    if not mapa:
        sys.exit("MAPA_NAV sin definir: tiene que ser el mismo mapa con el que analiza_rc.py calculó la vista")
    spec = json.load(open(a.contexto)).get("rejilla", REJILLA_DEFECTO) if a.contexto else REJILLA_DEFECTO
    rej = Rejilla(spec); C = analiza_rc.Celdas(mapa); izq, der = [], []
    for f in range(rej.N):
        x, y, yaw = huella_b1.de_puerta(*rej.pose(f))
        li, ri = C.lados(x, y, yaw); izq.append(li); der.append(ri)
    sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
    out = {"rejilla": rej.spec, "izq": izq, "der": der,
           "origen": {"mapa": mapa, "mapa_yaml_sha256": sha(mapa), "analiza_rc_sha256": sha(analiza_rc.__file__),
                      "huella_b1_sha256": sha(huella_b1.__file__)}}
    json.dump(out, open(a.salida, "w"))
    print(json.dumps({"salida": a.salida, "puntos": rej.N, "nulos": sum(v is None for v in izq + der)}))


if __name__ == "__main__":
    main()
