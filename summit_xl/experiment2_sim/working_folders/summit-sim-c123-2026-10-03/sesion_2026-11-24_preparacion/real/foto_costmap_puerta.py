#!/usr/bin/env python3
"""Foto ÚNICA de los costmaps global y local alrededor de la puerta, con el robot PARADO en el punto de pre-cruce.
24-nov-2026. PROPUESTA, SIN PROBAR EN EL ROBOT (probada sólo: compila, y sale limpio por tiempo sin temas).

Para qué: hoy no se sabe si, al mandar el objetivo, el planificador tenía abierta la única columna de celdas que deja
pasar la puerta (x ≈ 1,765 en el mapa de 5 cm) ni qué celdas letales ponía el láser en las jambas. Esto lo guarda en
~3 s, sin bolsa (la bolsa dejó mudo el láser el 22-sep) y sin `ros2 param get`.

  python3 foto_costmap_puerta.py SALIDA.json [--espera 6]
Corre EN EL ROBOT (dominio 39, misma URI de cyclone que el contenedor de navegación), una vez por travesía, tras el
corte alineado y antes del objetivo de Nav2. Un solo nodo, dos suscripciones, un mensaje de cada una, y termina.
Guarda una ventana de 2,4 x 2,4 m centrada en la puerta (1,779, -4,217) de cada costmap (valores 0..100 y -1 del
OccupancyGrid: 100 letal, 99 inscrito, 1..98 inflado, 0 libre) y, del global, por cada fila de la puerta, las x de las
celdas con coste < 99 (las únicas por las que NavFn puede pasar).
"""
import argparse, json, sys, time
import rclpy
from rclpy.node import Node
from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy, HistoryPolicy
from nav_msgs.msg import OccupancyGrid

CX, CY, MEDIO = 1.779, -4.217, 1.2
TEMAS = {'global': '/robot/global_costmap/costmap', 'local': '/robot/local_costmap/costmap'}


def ventana(m):
    res = m.info.resolution; ox, oy = m.info.origin.position.x, m.info.origin.position.y; w, h = m.info.width, m.info.height
    j0, j1 = max(0, int((CX - MEDIO - ox) / res)), min(w - 1, int((CX + MEDIO - ox) / res))
    i0, i1 = max(0, int((CY - MEDIO - oy) / res)), min(h - 1, int((CY + MEDIO - oy) / res))
    if j1 < j0 or i1 < i0:
        return {'error': 'la puerta queda fuera de este costmap', 'res': res, 'origen': [ox, oy], 'ancho': w, 'alto': h}
    filas = [list(m.data[i * w + j0:i * w + j1 + 1]) for i in range(i0, i1 + 1)]
    return {'res': res, 'origen': [ox, oy], 'ancho': w, 'alto': h, 'marco': m.header.frame_id,
            'sello_s': m.header.stamp.sec + m.header.stamp.nanosec * 1e-9,
            'x0': ox + (j0 + 0.5) * res, 'y0': oy + (i0 + 0.5) * res, 'filas': filas}


def columnas_de_paso(v):
    out = []
    if 'filas' not in v:
        return out
    for k, f in enumerate(v['filas']):
        y = v['y0'] + k * v['res']
        if -4.45 <= y <= -4.20:
            xs = [round(v['x0'] + j * v['res'], 3) for j, c in enumerate(f) if 0 <= c < 99 and abs(v['x0'] + j * v['res'] - CX) < 0.5]
            out.append({'y': round(y, 3), 'x_con_paso': xs})
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('salida'); ap.add_argument('--espera', type=float, default=6.0)
    a = ap.parse_args()
    rclpy.init(); n = Node('foto_costmap_puerta'); got = {}
    q = QoSProfile(depth=1, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.RELIABLE,
                   durability=DurabilityPolicy.TRANSIENT_LOCAL)
    for k, t in TEMAS.items():
        n.create_subscription(OccupancyGrid, t, lambda m, k=k: got.setdefault(k, m), q)
    t0 = time.time()
    while time.time() - t0 < a.espera and len(got) < len(TEMAS):
        rclpy.spin_once(n, timeout_sec=0.2)
    R = {'pared_s': time.time(), 'espera_s': round(time.time() - t0, 2), 'recibidos': sorted(got)}
    for k, m in got.items():
        R[k] = ventana(m)
    if 'global' in R:
        R['global_columnas_de_paso'] = columnas_de_paso(R['global'])
    json.dump(R, open(a.salida, 'w'))
    print('foto_costmap: %s · recibidos %s · %.1f s' % (a.salida, R['recibidos'], R['espera_s']))
    n.destroy_node(); rclpy.shutdown()
    sys.exit(0 if len(got) == len(TEMAS) else 2)


if __name__ == '__main__':
    main()
