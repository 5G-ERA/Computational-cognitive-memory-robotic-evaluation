#!/usr/bin/env python3
"""ajuste_parada.py DE PALO para el banco de palo del candidato C (24-dic-2026). Sin ROS, sin robot.
Acepta los mismos argumentos que el de verdad, apunta cómo lo llaman en $STUB_DIR/ajuste_llamadas.log y contesta según
PALO_AJUSTE: ok · no · seguridad · no_empieza · sin_json · distinto · revienta · cuelga · cuelga_sordo.
El «robot de palo» es $STUB_DIR/pose.txt (x y rumbo): en `ok` lo deja alineado (y con --axial, en el punto pedido)."""
import argparse, json, os, signal, sys, time

ap = argparse.ArgumentParser()
ap.add_argument('--x', type=float, required=True); ap.add_argument('--y', type=float, required=True)
ap.add_argument('--eje', type=float, required=True); ap.add_argument('--axial', action='store_true')
ap.add_argument('--tol-rumbo', type=float, default=1.5); ap.add_argument('--sobre', type=float, default=None)
ap.add_argument('--cmd', default=''); ap.add_argument('--odom', default='')
ap.add_argument('--padre', type=int, default=0); ap.add_argument('--salida', default=None)
a = ap.parse_args()
ST = os.environ.get('STUB_DIR', '.'); modo = os.environ.get('PALO_AJUSTE', 'ok')


def apunta(txt):
    with open(os.path.join(ST, 'ajuste_llamadas.log'), 'a') as fh:
        fh.write('%.3f %s\n' % (time.time(), txt))


def mueve(txt):
    with open(os.path.join(ST, 'movimientos.log'), 'a') as fh:
        fh.write('%d %s\n' % (time.time(), txt))


def padre_es_guion():
    try:
        return int(b'summit_ab_robusto.sh\x00corre' in open('/proc/%d/cmdline' % a.padre, 'rb').read())
    except OSError:
        return 0


def acaba(rc, codigo, linea):
    if codigo is not None and a.salida:
        with open(a.salida, 'w') as fh:
            json.dump({'codigo': codigo, 'estado': 'DE_PALO_' + modo}, fh)
    if linea:
        print(linea)
    apunta('FIN modo %s salida %d' % (modo, rc))
    sys.exit(rc)


def pgid_de(pid):
    try:
        return os.getpgid(pid)
    except OSError:
        return 0


apunta('LLAMADA modo %s pid %d pgid %d sid %d padre %d pgid_padre %d padre_es_guion %d argv %s'
       % (modo, os.getpid(), os.getpgid(0), os.getsid(0), a.padre, pgid_de(a.padre), padre_es_guion(), ' '.join(sys.argv[1:])))
mueve('AJUSTE %s%s' % (modo, ' axial' if a.axial else ''))

if modo == 'ok':
    try:
        x, y, yaw = open(os.path.join(ST, 'pose.txt')).read().split()[:3]
        if a.axial:
            x, y = '%.3f' % a.x, '%.3f' % a.y
        open(os.path.join(ST, 'pose.txt'), 'w').write('%s %s %.3f\n' % (x, y, a.eje))
    except Exception as e:
        apunta('ERROR pose %s' % e)
    acaba(0, 0, 'ajuste de palo: OK (código 0)')
elif modo == 'no':
    acaba(1, 1, 'ajuste de palo: TIEMPO (código 1)')
elif modo == 'seguridad':
    acaba(2, 2, 'ajuste de palo: LASER_MUDO (código 2)')
elif modo == 'no_empieza':
    acaba(3, 3, 'ajuste de palo: SIN_AMCL (código 3)')
elif modo == 'sin_json':
    acaba(0, None, 'ajuste de palo: sin resultado escrito')
elif modo == 'distinto':
    acaba(1, 0, 'ajuste de palo: el resultado dice 0 y la salida 1')
elif modo == 'revienta':
    apunta('FIN modo revienta (excepción)')
    raise RuntimeError('de palo')
elif modo in ('cuelga', 'cuelga_sordo'):
    S = {'s': 0}
    if modo == 'cuelga':
        for s in (signal.SIGINT, signal.SIGTERM):
            signal.signal(s, lambda n, _: S.update(s=n))
    else:
        for s in (signal.SIGINT, signal.SIGTERM):
            signal.signal(s, signal.SIG_IGN)
    apunta('MOVIENDO'); t0 = time.time()
    while time.time() - t0 < 120:
        time.sleep(0.05)
        if S['s']:
            apunta('SEÑAL %d' % S['s']); mueve('AJUSTE_CERO señal'); acaba(2, 2, 'ajuste de palo: PADRE_O_SEÑAL (código 2)')
        if a.padre:
            try:
                os.kill(a.padre, 0)
            except ProcessLookupError:
                apunta('PADRE_MUERTO'); mueve('AJUSTE_CERO padre'); acaba(2, 2, 'ajuste de palo: PADRE_O_SEÑAL (código 2)')
            except PermissionError:
                pass
    acaba(1, 1, 'ajuste de palo: se acabó el tiempo del doble')
else:
    acaba(3, 3, 'ajuste de palo: modo desconocido')
