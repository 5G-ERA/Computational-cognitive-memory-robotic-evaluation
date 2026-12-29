#!/usr/bin/env python3
"""Corre una orden en una TERMINAL DE MENTIRA (pty) y le «teclea» lo que se le diga. Banco de palo, 18-dic.

  pty_palo.py --log FICHERO [--tope 300] [--paso 'TEXTO|ESPERA_S|ENVÍO']… -- ORDEN ARGUMENTOS…

Los pasos van en orden: espera a que TEXTO aparezca en lo que la orden escribe DESPUÉS del paso anterior (TEXTO vacío =
ya), espera ESPERA_S y manda ENVÍO. ENVÍO: texto con escapes (\\n = ENTER, \\x03 = Ctrl-C) · @HUP = SIGHUP a la orden · @HUPG = SIGHUP al grupo en primer plano de la terminal (terminal cerrada) ·
@NADA = no manda nada. Justo antes de cada envío toca FICHERO.pasoN (para saber a qué hora fue). Sale con el código
de la orden (124 si pasa del tope: entonces mata a su propia hija)."""
import os, pty, select, signal, sys, time

a = sys.argv[1:]; i = a.index('--'); cmd = a[i + 1:]; a = a[:i]
log = a[a.index('--log') + 1]; tope = float(a[a.index('--tope') + 1]) if '--tope' in a else 300.0
pasos = [a[k + 1].split('|', 2) for k, v in enumerate(a) if v == '--paso']
pid, fd = pty.fork()
if pid == 0:
    # el banco se lanza en segundo plano desde una shell sin control de trabajos, que deja SIGINT y SIGQUIT ignoradas y
    # eso se hereda: una shell que las hereda ignoradas no puede ponerles `trap`. En una terminal de verdad no lo están.
    signal.signal(signal.SIGINT, signal.SIG_DFL); signal.signal(signal.SIGQUIT, signal.SIG_DFL)
    signal.signal(signal.SIGHUP, signal.SIG_DFL)        # y el banco va con nohup, que deja SIGHUP ignorada
    os.execvp(cmd[0], cmd)
buf = b''; desde = 0; k = 0; t0 = time.time(); listo = None; rc = None; hija = None
out = open(log, 'wb')


def estado(st):
    return os.WEXITSTATUS(st) if os.WIFEXITED(st) else 128 + os.WTERMSIG(st)


while True:
    if time.time() - t0 > tope:
        if hija is None:
            os.kill(pid, signal.SIGKILL); os.waitpid(pid, 0)
        rc = 124; break
    fin = False
    if select.select([fd], [], [], 0.1)[0]:
        try:
            d = os.read(fd, 65536)
        except OSError:
            d = b''
        if d:
            buf += d; out.write(d); out.flush()
        else:
            fin = True
    if k < len(pasos):
        texto, espera, envio = pasos[k]
        if listo is None and (texto == '' or texto.encode() in buf[desde:]):
            listo = time.time() + float(espera)
        if listo is not None and time.time() >= listo:
            open('%s.paso%d' % (log, k + 1), 'w').write('%.3f\n' % time.time())
            try:
                if envio == '@HUP':
                    os.kill(pid, signal.SIGHUP)
                elif envio == '@HUPG':          # terminal cerrada: SIGHUP a todo el grupo en primer plano, como hace el núcleo
                    os.killpg(os.tcgetpgrp(fd), signal.SIGHUP)
                elif envio != '@NADA':
                    os.write(fd, envio.encode().decode('unicode_escape').encode('latin-1'))
            except OSError:
                pass
            desde = len(buf); k += 1; listo = None
    if hija is None:
        q, st = os.waitpid(pid, os.WNOHANG)
        if q == pid:
            hija = estado(st)
    if fin or (hija is not None and not select.select([fd], [], [], 0.3)[0]):
        if hija is None:
            hija = estado(os.waitpid(pid, 0)[1])
        rc = hija; break
out.close()
sys.exit(rc)
