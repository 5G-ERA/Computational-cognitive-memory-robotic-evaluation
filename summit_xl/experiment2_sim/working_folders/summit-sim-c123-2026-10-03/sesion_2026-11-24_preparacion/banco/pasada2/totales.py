#!/usr/bin/env python3
"""Totales por condición a partir de tablas/TABLA_pasadas_1_y_2.json (24-nov-2026).  python3 totales.py RUTA.json"""
import json, collections, sys
T = json.load(open(sys.argv[1]))
def tot(f, nombre):
    R = [o for o in T if f(o)]
    n = sum(o["intentos"] for o in R); c = sum(o["cruza"] for o in R); p = sum(o["plan_ok"] for o in R); pp = sum(o["pasa_el_plano"] for o in R)
    e = collections.Counter()
    for o in R:
        e.update(o["estados"])
    print("%-62s intentos %3d · plan OK %3d · CRUZA %2d · pasó el plano %2d · %s" % (nombre, n, p, c, pp, dict(e)))
teb = lambda o: o["controlador"] == "teb"
nom = lambda o: teb(o) and o["padding"] == 0.02 and not o["ajustes"]
tot(teb, "TEB, todo")
tot(nom, "TEB tal cual, padding 0,02")
tot(lambda o: teb(o) and o["mapa"] == "robot" and o["inflacion"] == 1.5, "P1 TEB, mapa del robot, inflación 1,5, todas las salidas")
tot(lambda o: teb(o) and o["mapa"] == "robot" and o["inflacion"] == 1.5 and o["inicio"] == "guion", "P1 ... sólo la pose del guion")
for i in (1.0, 0.6, 0.55):
    tot(lambda o: teb(o) and o["mapa"] == "robot" and o["inflacion"] == i, "P2 TEB, mapa del robot, inflación %.2f" % i)
for pose in ("amcl", "verdad"):
    for i in (1.5, 0.6):
        tot(lambda o: nom(o) and o["mapa"] == "vano" and o["objetivo"] == "B" and o["pose"] == pose and o["inflacion"] == i and o["inicio"] == "guion",
            "P3 TEB, mapa corregido, %s, inflación %.1f, guion" % (pose, i))
tot(lambda o: nom(o) and o["mapa"] == "vano" and o["objetivo"] == "B", "TEB tal cual, mapa corregido, objetivo B (todas las salidas)")
tot(lambda o: nom(o) and o["mapa"] == "vano" and o["objetivo"] == "B" and o["inicio"] != "guion", "P4 ... salidas distintas de la del guion")
tot(lambda o: teb(o) and o["objetivo"] != "B", "TEB, objetivo justo detrás de la puerta")
tot(lambda o: teb(o) and bool(o["ajustes"]), "TEB con include_costmap_obstacles=true")
tot(lambda o: teb(o) and o["padding"] == 0.01, "TEB, padding 0,01")
tot(lambda o: teb(o) and o["padding"] == 0.0, "TEB, padding 0,00")
tot(lambda o: teb(o) and ("0950" in o["mapa"] or "0850" in o["mapa"]), "TEB, hueco ensanchado a 0,85/0,95 en el muro")
tot(lambda o: o["controlador"] == "dwb" and o["mapa"] == "vano", "DWB, mapa corregido")
tot(lambda o: o["controlador"] == "dwb" and o["mapa"] == "robot", "DWB, mapa del robot")
