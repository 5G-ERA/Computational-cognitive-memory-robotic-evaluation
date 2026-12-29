#!/usr/bin/env python3
"""Mirado DESPUÉS (no es criterio; «azar_a6000»): fase del envío del objetivo respecto a la rejilla de escaneos del
simulador con reloj simulado (escaneo cada 1/3 s simulado desde t_sim0 ≈ hora del primer registro de sim2d.log, error de
unos ms). Con la misma semilla, el ruido que ve Nav2 en cada pose depende de esta fase y de n_scan_previos.
  python3 fase_scan.py crudo/az_4 T4"""
import json, re, sys
b, t = sys.argv[1], sys.argv[2]
t0 = float(re.search(r"\[(\d+\.\d+)\]", open("%s/log/%s/sim2d.log" % (b, t)).readline()).group(1))
for l in open("%s/corridas/%s.jsonl" % (b, t)):
    r = json.loads(l); ph = ((r["t_envio"] - t0) % (1 / 3)) * 1000
    print("%-12s scans previos %s · fase del envío %5.0f ms · %s · t_nav %s" % (r["trial_id"], r["n_scan_previos"], ph, r["estado"], r["t_s"]))
