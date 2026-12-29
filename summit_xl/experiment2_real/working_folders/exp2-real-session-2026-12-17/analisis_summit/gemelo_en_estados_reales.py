#!/usr/bin/env python3
"""Qué hace B1 en el GEMELO desde estados como los cuatro reales del 17-dic (T22–T25). 18-dic-2026.
Sólo lee la vista abierta de construcción de la recogida del 25-nov (vista_D2-A.jsonl, 318 ensayos, B1 congelado).
Marco del gemelo: O = (1,7375; −4,275), d = y − O_y, l = x − O_x, θ = yaw + 90° (guiones_final/ensayo.py l.24).
Estados reales: pose de Nav2 (AMCL) de cada travesía en la muestra más cercana a d = 0,80 m (secuencias.txt, t = 2 s)."""
import json, sys, collections
V = sys.argv[1]
O = (1.7375, -4.275)
r = [json.loads(l) for l in open(V + "/vista_D2-A.jsonl")]
mov = [x for x in r if abs(x["approach_velocity"]) > 0.05]
par = [x for x in r if abs(x["approach_velocity"]) <= 0.05]
print("construcción: %d ensayos, %d éxitos seguros · en marcha %d/%d · parados %d/%d"
      % (len(r), sum(x["success_label"] for x in r), sum(x["success_label"] for x in mov), len(mov),
         sum(x["success_label"] for x in par), len(par)))
reales = {"T22": (1.67, -3.50, -91.4), "T23": (1.84, -3.52, -96.1), "T24": (1.87, -3.55, -93.4), "T25": (1.66, -3.49, -92.1)}
CAT = {1: "sin camino global", 2: "sin trayectoria local", 3: "se para antes del umbral", 4: "alineación sin tiempo",
       5: "oscilación", 6: "holgura insuficiente", 7: "choque o parada de seguridad", 8: "entra y no sale",
       9: "localización", 10: "ajeno"}
for dl, dt in ((0.03, 3), (0.05, 5)):
    p = 1.0; tot = collections.Counter()
    print("\nvecindad ±%.2f m de lado, ±%d° de rumbo (ensayos del gemelo leídos en marcha a d ≈ 0,80 m):" % (dl, dt))
    for k, (x, y, yaw) in reales.items():
        d, l, t = y - O[1], x - O[0], yaw + 90.0
        c = [e for e in mov if abs(e["est_l"] - l) <= dl and abs(e["est_theta"] - t) <= dt]
        s = sum(e["success_label"] for e in c); p *= 1 - s / len(c)
        f = collections.Counter(e["failure_category"] for e in c if not e["success_label"]); tot += f
        print("  %s real d=%.2f l=%+.2f θ=%+.1f° → gemelo cruza %d de %d" % (k, d, l, t, s, len(c)))
    print("  fallos del gemelo ahí:", ", ".join("%s %d" % (CAT[a], b) for a, b in tot.most_common()))
    print("  probabilidad de 0 de 4 con esas tasas: %.3f" % p)
print("\npor lado (en marcha):")
for n, f in (("l ≤ −0,06", lambda e: e["est_l"] <= -0.06), ("−0,06 < l < +0,02", lambda e: -0.06 < e["est_l"] < 0.02), ("l ≥ +0,02", lambda e: e["est_l"] >= 0.02)):
    c = [e for e in mov if f(e)]; print("  %s: %d de %d" % (n, sum(e["success_label"] for e in c), len(c)))
