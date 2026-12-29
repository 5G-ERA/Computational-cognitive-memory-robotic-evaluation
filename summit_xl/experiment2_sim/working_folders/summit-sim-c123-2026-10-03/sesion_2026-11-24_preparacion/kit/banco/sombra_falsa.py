#!/usr/bin/env python3
"""Sombra DE MENTIRA para el banco (24-nov-2026): sólo hace lo que la travesía espera de la sombra en el corte alineado.
Espera a que aparezca la marca (CORTE_MARCA) escrita DESPUÉS de arrancar, tarda --tarda s (la sombra real acusó en 5-6 s
el 23-nov) y escribe <marca>.acuse con la misma forma que la real. No usa ROS, no mide ni registra nada.
  sombra_falsa.py MARCA ID [--tarda 4] [--tope 600]"""
import argparse, json, os, sys, time
ap = argparse.ArgumentParser(); ap.add_argument('marca'); ap.add_argument('id'); ap.add_argument('--tarda', type=float, default=4.0)
ap.add_argument('--tope', type=float, default=600.0); a = ap.parse_args()
t0 = time.time()
while time.time() - t0 < a.tope:
    try:
        if os.path.getmtime(a.marca) >= t0 - 1:
            m = json.load(open(a.marca)); time.sleep(a.tarda)
            d = {'estado': 'PARADA_DE_FRONTERA_HECHA', 'pared_s': time.time(), 'episode_id': a.id, 'marca': m, 'quien': 'sombra_falsa.py (BANCO)'}
            open(a.marca + '.acuse.tmp', 'w').write(json.dumps(d)); os.replace(a.marca + '.acuse.tmp', a.marca + '.acuse')
            print('acuse escrito', time.strftime('%H:%M:%S')); sys.exit(0)
    except (OSError, ValueError):
        pass
    time.sleep(0.3)
print('sin marca en %.0f s' % a.tope); sys.exit(1)
