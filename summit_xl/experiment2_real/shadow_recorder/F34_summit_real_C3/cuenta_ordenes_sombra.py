#!/usr/bin/env python3
"""Contador de órdenes durante una corrida en sombra (4-nov-2026). Sólo escucha: no publica nada ni llama a nada.

Para el humo en el banco (dominio propio, loopback) y para la sesión en el robot. Mientras corre:
  - cuenta los mensajes de cada tema de velocidad (Twist o TwistStamped, el tipo que diga el grafo) y cuántos son
    distintos de cero, y apunta qué nodos publican en cada uno (por el grafo, cada 0,5 s);
  - en /robot/navigate_to_pose/_action/status apunta cada objetivo (uuid) y sus estados: un objetivo que no sea el del
    robusto, o un CANCELING/CANCELED antes de que el robusto pida cancelar, es de otro;
  - para los nodos de la sombra (el ejecutor «ejecutor_f5b_exploracion» y el nodo de seguridad que publica en
    /seguridad/salida_sombra/cmd_vel) junta TODO lo que publican y todos sus clientes de servicio según el grafo; un
    publicador de Twist/TwistStamped/SpeedLimit fuera de su salida privada, un cliente de acción (…/_action/…) o un
    cliente de servicio cualquiera es una violación.
Acaba con SIGINT/SIGTERM o al aparecer --parar FICHERO, y escribe --salida JSON.

  /usr/bin/python3 -B cuenta_ordenes_sombra.py --salida cuenta.json --parar PARAR [--extra-tema /robot/x]
"""
import argparse
import json
import math
import os
import signal
import time
from pathlib import Path

TEMAS = ['/robot/cmd_vel', '/robot/cmd_vel_nav', '/robot/move_base/cmd_vel', '/robot/robotnik_base_control/cmd_vel_limited',
         '/robot/speed_limit', '/seguridad/salida_sombra/cmd_vel', '/seguridad/entrada/nav2', '/seguridad/entrada/habilidad']
TEMAS_PROHIBIDOS_SOMBRA = ('/robot/cmd_vel', '/robot/cmd_vel_nav', '/robot/move_base/cmd_vel',
                           '/robot/robotnik_base_control/cmd_vel_limited', '/robot/speed_limit')
STATUS = '/robot/navigate_to_pose/_action/status'
NODO_EJECUTOR = 'ejecutor_f5b_exploracion'
SALIDA_SOMBRA = '/seguridad/salida_sombra/cmd_vel'
TIPOS_MOV = ('geometry_msgs/msg/Twist', 'geometry_msgs/msg/TwistStamped', 'nav2_msgs/msg/SpeedLimit')
ESTADOS = {0: 'UNKNOWN', 1: 'ACCEPTED', 2: 'EXECUTING', 3: 'CANCELING', 4: 'SUCCEEDED', 5: 'CANCELED', 6: 'ABORTED'}


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--salida', required=True)
    ap.add_argument('--parar', required=True)
    ap.add_argument('--extra-tema', action='append', default=[])
    ap.add_argument('--periodo', type=float, default=0.5)
    a = ap.parse_args()
    import rclpy
    from rclpy.qos import QoSProfile, ReliabilityPolicy, DurabilityPolicy, HistoryPolicy
    from geometry_msgs.msg import Twist, TwistStamped
    from nav2_msgs.msg import SpeedLimit
    from action_msgs.msg import GoalStatusArray
    clases = {'geometry_msgs/msg/Twist': Twist, 'geometry_msgs/msg/TwistStamped': TwistStamped,
              'nav2_msgs/msg/SpeedLimit': SpeedLimit}
    parar = []
    rclpy.init(args=[])
    for s in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
        signal.signal(s, lambda n, _f: parar.append(n))
    nodo = rclpy.create_node('cuenta_ordenes_sombra', use_global_arguments=False)
    be = QoSProfile(depth=50, reliability=ReliabilityPolicy.BEST_EFFORT, history=HistoryPolicy.KEEP_LAST)
    temas = TEMAS + list(a.extra_tema)
    cuenta = {t: {'tipo': None, 'mensajes': 0, 'no_nulos': 0, 'primero_s': None, 'ultimo_s': None, 'publicadores': []}
              for t in temas}
    subs = {}
    objetivos = {}
    sombra = {'nodos': {}, 'violaciones': []}
    t0 = time.time()

    def nulo(m):
        tw = getattr(m, 'twist', m)
        if hasattr(tw, 'linear'):
            v = (tw.linear.x, tw.linear.y, tw.linear.z, tw.angular.x, tw.angular.y, tw.angular.z)
            return all(abs(x) < 1e-12 for x in v)
        return False

    def cb(t):
        def f(m):
            c = cuenta[t]
            c['mensajes'] += 1
            c['no_nulos'] += 0 if nulo(m) else 1
            c['primero_s'] = c['primero_s'] or round(time.time() - t0, 3)
            c['ultimo_s'] = round(time.time() - t0, 3)
        return f

    def cb_status(m):
        for g in m.status_list:
            u = bytes(g.goal_info.goal_id.uuid).hex()
            o = objetivos.setdefault(u, {'visto_s': round(time.time() - t0, 3), 'estados': []})
            est = ESTADOS.get(g.status, str(g.status))
            if not o['estados'] or o['estados'][-1][1] != est:
                o['estados'].append([round(time.time() - t0, 3), est])

    nodo.create_subscription(GoalStatusArray, STATUS, cb_status,
                             QoSProfile(depth=10, reliability=ReliabilityPolicy.RELIABLE,
                                        durability=DurabilityPolicy.TRANSIENT_LOCAL))

    def sondea():
        tipos = dict(nodo.get_topic_names_and_types())
        for t in temas:
            ty = tipos.get(t) or []
            if t not in subs and ty and ty[0] in clases:
                subs[t] = nodo.create_subscription(clases[ty[0]], t, cb(t), be)
                cuenta[t]['tipo'] = ty[0]
            for i in nodo.get_publishers_info_by_topic(t):
                n = (i.node_namespace.rstrip('/') + '/' + i.node_name)
                if n not in cuenta[t]['publicadores']:
                    cuenta[t]['publicadores'].append(n)
        salida = {(i.node_namespace, i.node_name) for i in nodo.get_publishers_info_by_topic(SALIDA_SOMBRA)}
        for nombre, ns in nodo.get_node_names_and_namespaces():
            es_ej = nombre == NODO_EJECUTOR
            es_seg = (ns, nombre) in salida
            if not (es_ej or es_seg):
                continue
            clave = (ns.rstrip('/') + '/' + nombre)
            reg = sombra['nodos'].setdefault(clave, {'papel': 'ejecutor' if es_ej else 'seguridad_sombra',
                                                     'publicadores': {}, 'clientes': {}})
            try:
                pubs = nodo.get_publisher_names_and_types_by_node(nombre, ns)
                clis = nodo.get_client_names_and_types_by_node(nombre, ns)
            except Exception:                            # noqa: BLE001  el nodo pudo irse entre las dos llamadas
                continue
            for t, ty in pubs:
                reg['publicadores'][t] = list(ty)
                if any(x in TIPOS_MOV for x in ty) and not (es_seg and t == SALIDA_SOMBRA):
                    v = {'nodo': clave, 'publicador': t, 'tipos': list(ty), 't_s': round(time.time() - t0, 3)}
                    if v not in sombra['violaciones']:
                        sombra['violaciones'].append(v)
            for t, ty in clis:
                reg['clientes'][t] = list(ty)
                v = {'nodo': clave, 'cliente': t, 'accion': '/_action/' in t, 't_s': round(time.time() - t0, 3)}
                if v['cliente'] not in [x.get('cliente') for x in sombra['violaciones']]:
                    sombra['violaciones'].append(v)

    proximo = 0.0
    while rclpy.ok() and not parar and not Path(a.parar).exists():
        rclpy.spin_once(nodo, timeout_sec=0.05)
        if time.monotonic() >= proximo:
            try:
                sondea()
            except Exception as exc:                     # noqa: BLE001
                sombra.setdefault('errores_sondeo', []).append(repr(exc)[:200])
            proximo = time.monotonic() + a.periodo
    for _ in range(20):
        rclpy.spin_once(nodo, timeout_sec=0.05)
    publicadores_sombra = sorted(sombra['nodos'])
    en_prohibidos = {t: [p for p in cuenta[t]['publicadores'] if p in publicadores_sombra] for t in TEMAS_PROHIBIDOS_SOMBRA}
    out = {'inicio_pared_s': t0, 'fin_pared_s': time.time(), 'temas': cuenta, 'objetivos_navigate_to_pose': objetivos,
           'nodos_sombra': sombra['nodos'], 'violaciones': sombra['violaciones'],
           'errores_sondeo': sombra.get('errores_sondeo', [])[:5],
           'sombra_en_temas_prohibidos': en_prohibidos,
           'veredicto': 'CERO_ORDENES_DE_LA_SOMBRA' if (not sombra['violaciones'] and not any(en_prohibidos.values())
                                                         and publicadores_sombra) else
                        ('SIN_NODOS_DE_SOMBRA_VISTOS' if not publicadores_sombra else 'VIOLACION')}
    Path(a.salida).write_text(json.dumps(out, ensure_ascii=False, indent=1, default=str))
    nodo.destroy_node()
    if rclpy.ok():
        rclpy.shutdown()
    print(out['veredicto'])


if __name__ == '__main__':
    main()
