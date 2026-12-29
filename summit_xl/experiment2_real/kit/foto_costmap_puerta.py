#!/usr/bin/env python3
"""Foto ÚNICA de los costmaps global y local alrededor de la puerta, con el robot PARADO. 24-nov-2026.
Probada en el banco 2D (dominio 47) el 24-nov; EN EL ROBOT REAL NO SE HA PROBADO.

Para qué: no se sabe si, al mandar el objetivo, el planificador tenía abierta la única columna de celdas que deja
pasar la puerta (x ≈ 1,765 en el mapa de 5 cm) ni cuánto mide la puerta en el costmap local del láser. Esto lo guarda
sin bolsa (la bolsa dejó mudo el láser el 22-sep) y sin `ros2 param get`.

  python3 foto_costmap_puerta.py SALIDA.json [--espera 6] [--robot X Y]

(18-dic-2026) --robot X Y: además de la ventana de la puerta, guarda la MISMA ventana (2,4 x 2,4 m) centrada en (X, Y)
—donde está parado el robot— de cada costmap, en `local_robot` y `global_robot`. Es para las travesías que acaban sin
llegar lejos de la puerta (el 17-dic, cinco abortaron a media sala, junto al armario). Mismo proceso, mismos dos
mensajes; sin --robot la salida es la de antes. Tampoco se ha probado en el robot.

Corre EN EL ROBOT (dominio 39, la CYCLONEDDS_URI del contenedor de navegación: la pone quien lo llama,
summit_ab_robusto.sh con FOTO_COSTMAP=1). Un solo proceso, un nodo, dos suscripciones; se queda con el mensaje más
reciente de cada costmap y termina en cuanto tiene de los dos uno publicado DESPUÉS de arrancar (o al agotar --espera,
con lo que tenga). No publica nada y no llama a ningún servicio. Nunca lanza una excepción hacia fuera: si algo falla,
lo escribe en el JSON y sale con código distinto de 0 (0 = los dos costmaps; 2 = falta alguno; 3 = error).

Guarda una ventana de 2,4 x 2,4 m centrada en la puerta (1,779, -4,217) de cada costmap, con los valores del
OccupancyGrid (100 letal, 99 inscrito, 1..98 inflado, 0 libre, -1 desconocido), y dos resúmenes que se leen sin
dibujar nada:
  · global_columnas_de_paso: por cada fila de la puerta, las x de las celdas con coste < 99 (por donde NavFn puede pasar);
  · local_hueco_por_fila / global_hueco_por_fila: por cada fila, el tramo de celdas NO letales (distintas de 100) que
    contiene x = 1,779 o queda más cerca, con su anchura. La fila más estrecha junto al plano es «lo que mide la
    puerta» en ese costmap.
Además apunta lo que tardó y la CPU que gastó el propio proceso (coste_s), para vigilar la carga del ordenador del robot.
"""
import sys, time
T_INI = time.time()
import argparse, json, os, resource
# rclpy arrastra numpy, y numpy arranca un hilo de OpenBLAS por núcleo aunque no se use: medido en el banco el 24-nov,
# 1,8 s de CPU por proceso sin esto y 0,2 s con ello (24 núcleos). Aquí no se hace álgebra: un hilo basta.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')

CX, CY, MEDIO = 1.779, -4.217, 1.2
TEMAS = {'global': '/robot/global_costmap/costmap', 'local': '/robot/local_costmap/costmap'}
BANDA = (-4.60, -4.15)      # filas (y del mapa) donde están el muro y las jambas de la puerta


def ventana(m, cx=CX, cy=CY):
    res = m.info.resolution; ox, oy = m.info.origin.position.x, m.info.origin.position.y; w, h = m.info.width, m.info.height
    j0, j1 = max(0, int((cx - MEDIO - ox) / res)), min(w - 1, int((cx + MEDIO - ox) / res))
    i0, i1 = max(0, int((cy - MEDIO - oy) / res)), min(h - 1, int((cy + MEDIO - oy) / res))
    base = {'res': res, 'origen': [ox, oy], 'ancho': w, 'alto': h, 'marco': m.header.frame_id,
            'sello_s': m.header.stamp.sec + m.header.stamp.nanosec * 1e-9}
    if j1 < j0 or i1 < i0:
        base['error'] = 'la puerta queda fuera de este costmap' if (cx, cy) == (CX, CY) else 'el punto queda fuera de este costmap'
        return base
    base.update({'x0': ox + (j0 + 0.5) * res, 'y0': oy + (i0 + 0.5) * res,
                 'filas': [list(m.data[i * w + j0:i * w + j1 + 1]) for i in range(i0, i1 + 1)]})
    return base


def columnas_de_paso(v):
    out = []
    for k, f in enumerate(v.get('filas', [])):
        y = v['y0'] + k * v['res']
        if -4.45 <= y <= -4.20:
            xs = [round(v['x0'] + j * v['res'], 3) for j, c in enumerate(f) if 0 <= c < 99 and abs(v['x0'] + j * v['res'] - CX) < 0.5]
            out.append({'y': round(y, 3), 'x_con_paso': xs})
    return out


def hueco_por_fila(v):
    """Por fila de la BANDA: el tramo de celdas no letales (valor != 100) que contiene x = CX o, si esa celda es letal,
    el más cercano; de borde a borde de celda. Sin tramo: anchura 0."""
    out = []
    res = v.get('res')
    for k, f in enumerate(v.get('filas', [])):
        y = v['y0'] + k * res
        if not (BANDA[0] <= y <= BANDA[1]):
            continue
        tramos = []; j = 0
        while j < len(f):
            if f[j] != 100:
                a = j
                while j < len(f) and f[j] != 100:
                    j += 1
                tramos.append((a, j - 1))
            else:
                j += 1
        jc = (CX - v['x0']) / res
        if not tramos:
            out.append({'y': round(y, 3), 'ancho_m': 0.0, 'abierto_al_borde': False}); continue
        a, b = min(tramos, key=lambda t: 0.0 if t[0] <= jc <= t[1] else min(abs(t[0] - jc), abs(t[1] - jc)))
        toca = (a == 0) or (b == len(f) - 1)       # el tramo llega al borde de la ventana: no es un hueco entre dos jambas
        out.append({'y': round(y, 3), 'x_de': round(v['x0'] + (a - 0.5) * res, 3), 'x_a': round(v['x0'] + (b + 0.5) * res, 3),
                    'ancho_m': round((b - a + 1) * res, 3), 'abierto_al_borde': toca})
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('salida'); ap.add_argument('--espera', type=float, default=6.0)
    ap.add_argument('--robot', type=float, nargs=2, default=None, metavar=('X', 'Y'))
    a = ap.parse_args()
    R = {'pared_ini_s': T_INI, 'temas': TEMAS, 'recibidos': [], 'frescos': []}
    rc = 3
    try:
        import rclpy
        from rclpy.node import Node
        from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy, HistoryPolicy
        from nav_msgs.msg import OccupancyGrid
        rclpy.init(); n = Node('foto_costmap_puerta'); got = {}
        try:
            q = QoSProfile(depth=1, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.RELIABLE,
                           durability=DurabilityPolicy.TRANSIENT_LOCAL)
            for k, t in TEMAS.items():
                n.create_subscription(OccupancyGrid, t, lambda m, k=k: got.__setitem__(k, (m, time.time())), q)
            t0 = time.time()

            def fresco(k):
                return k in got and got[k][0].header.stamp.sec + got[k][0].header.stamp.nanosec * 1e-9 >= t0 - 0.2

            while time.time() - t0 < a.espera and not all(fresco(k) for k in TEMAS):
                rclpy.spin_once(n, timeout_sec=0.1)
            R['espera_s'] = round(time.time() - t0, 2); R['recibidos'] = sorted(got); R['frescos'] = sorted(k for k in TEMAS if fresco(k))
            for k, (m, t_rx) in got.items():
                R[k] = ventana(m); R[k]['recibido_s'] = t_rx; R[k]['edad_al_recibir_s'] = round(t_rx - R[k]['sello_s'], 3)
                R[k + '_hueco_por_fila'] = hueco_por_fila(R[k])
                if a.robot is not None:
                    R[k + '_robot'] = ventana(m, a.robot[0], a.robot[1])
            if a.robot is not None:
                R['robot_xy'] = list(a.robot)
            if 'global' in R:
                R['global_columnas_de_paso'] = columnas_de_paso(R['global'])
            rc = 0 if len(got) == len(TEMAS) else 2
        finally:
            try:
                n.destroy_node(); rclpy.shutdown()
            except Exception:
                pass
    except BaseException as e:      # también KeyboardInterrupt y SystemExit: que quede escrito lo que haya
        R['error'] = '%s: %s' % (type(e).__name__, e)
        rc = 3
    u = resource.getrusage(resource.RUSAGE_SELF)
    R['pared_s'] = time.time()
    R['coste_s'] = {'pared': round(time.time() - T_INI, 2), 'cpu_usuario': round(u.ru_utime, 2), 'cpu_sistema': round(u.ru_stime, 2),
                    'memoria_max_mb': round(u.ru_maxrss / 1024.0, 1)}
    try:
        tmp = a.salida + '.tmp'
        with open(tmp, 'w') as fh:
            json.dump(R, fh)
        os.replace(tmp, a.salida)
    except Exception as e:
        print('foto_costmap: no pude escribir %s (%s)' % (a.salida, e)); rc = 3

    def estrecho(k):
        h = [f for f in R.get(k + '_hueco_por_fila', []) if not f.get('abierto_al_borde')]
        return ('%.2f m' % min(f['ancho_m'] for f in h)) if h else 'sin dato'
    print('foto_costmap: rc %d · recibidos %s (frescos %s) · puerta más estrecha: local %s, global %s · %.1f s de reloj, %.1f s de CPU%s'
          % (rc, ','.join(R['recibidos']) or 'ninguno', ','.join(R['frescos']) or 'ninguno', estrecho('local'), estrecho('global'),
             R['coste_s']['pared'], R['coste_s']['cpu_usuario'] + R['coste_s']['cpu_sistema'],
             (' · ERROR ' + R['error']) if 'error' in R else ''))
    sys.exit(rc)


if __name__ == '__main__':
    main()
