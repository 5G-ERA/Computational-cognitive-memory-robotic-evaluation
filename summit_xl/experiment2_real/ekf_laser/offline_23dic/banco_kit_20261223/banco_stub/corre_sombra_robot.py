#!/usr/bin/env python3
"""Orquestador de la sombra DE MENTIRA (banco de palo, 18-dic). Se llama como el de verdad para que lo vea el mismo pgrep.
Vive PALO_SOMBRA_VIDA s (300 si no se dice), como la de verdad espera el corte. Si aparece la marca del corte, escribe el
acuse con su id y termina. Con SIGINT termina (es lo que hace `sombra_en_robot.sh para`)."""
import json, os, signal, sys, time
casa = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
lote, ide = sys.argv[sys.argv.index('--lote') + 1], sys.argv[sys.argv.index('--id') + 1]
d = os.path.join(casa, 'exp2_sombra/R/F5b_exploracion/corridas/sombra', lote, ide, 'salidas'); os.makedirs(d, exist_ok=True)
reg = os.path.join(d, 'registro.jsonl'); marca = os.path.join(casa, 'ab', 'CORTE_ALINEADO.json'); pidf = os.path.join(casa, 'sombra.pid')
open(pidf, 'w').write(str(os.getpid()))
with open(reg, 'a') as fh:
    for i in range(1, 8):
        fh.write(json.dumps({'linea_de_palo': i, 'id': ide}) + '\n')
fin = {'por': 'tope de vida'}
signal.signal(signal.SIGINT, lambda *a: (fin.update(por='SIGINT'), sys.exit(0)))
t0 = time.time(); vida = float(os.environ.get('PALO_SOMBRA_VIDA', '300'))
try:
    while time.time() - t0 < vida:
        if os.path.isfile(marca) and os.path.getmtime(marca) >= t0 - 1 and not os.path.exists(marca + '.acuse') and not os.path.exists(os.path.join(casa, 'SOMBRA_SIN_ACUSE')):
            time.sleep(1.5)
            open(marca + '.acuse.tmp', 'w').write(json.dumps({'estado': 'congelado', 'episode_id': ide, 'pared_s': time.time()})); os.replace(marca + '.acuse.tmp', marca + '.acuse')
            open(reg, 'a').write(json.dumps({'linea_de_palo': 'corte', 'id': ide}) + '\n'); fin['por'] = 'acuse'; break
        time.sleep(0.3)
finally:
    open(os.path.join(casa, 'sombra_fin.log'), 'a').write('%d %s terminó por %s tras %.0f s\n' % (time.time(), ide, fin['por'], time.time() - t0))
    try:
        if open(pidf).read().strip() == str(os.getpid()):
            os.remove(pidf)
    except OSError:
        pass
