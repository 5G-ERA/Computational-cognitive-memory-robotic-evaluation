#!/usr/bin/env python3
"""Ayudante de LECTURA del A→B robusto del Summit XL. 18-dic-2026.
NUNCA HA CORRIDO CONTRA ROS DE VERDAD NI EN EL ROBOT: sólo en el banco de palo, con un rclpy de mentira.

Para qué: el 17-dic cada objetivo de Nav2 llevaba alrededor ~26 s de guion (medianas: 11 s antes y 15 s después), casi
todo en programas `ros2` de un solo uso: leer la pose, leer el rumbo, leer la batería y cuatro `ros2 topic echo`
grabando por objetivo, que además seguían vivos hasta 155 s después de acabar. Esto es UN proceso que sigue vivo toda la
travesía y hace lo mismo escuchando.

Qué hace, y nada más:
  · se suscribe a /robot/amcl_pose (retenida) y guarda la última pose;
  · cada 0,2 s escribe <dir>/estado.json (en un temporal, y lo renombra) con esa pose y la hora a la que lo escribe:
    summit_ab_robusto.sh sólo se fía del dato si el fichero tiene menos de 2 s; si no, lee con `ros2` como siempre;
  · mientras exista <dir>/graba (una línea: la carpeta del objetivo en curso; ~/ab/ir_* con el objetivo rápido, o
    <travesía>/ayudante/ir_* cuando el objetivo va por summit_ab.sh ir) graba en ella, con el MISMO formato
    que dejaban los `ros2 topic echo --csv` de summit_ab.sh ir:  amcl.csv · cmd_vel_nav.csv · effort.csv · status.txt,
    y dos ficheros NUEVOS con la hora de llegada delante (reloj de esta máquina, segundos con milésimas):
    cmd_vel_nav.t.csv (t,lx,ly,lz,ax,ay,az) y amcl.t.csv (t,x,y,z,yaw_deg). Sin cabecera, como los de antes. La primera
    línea de amcl.csv y de amcl.t.csv es la última pose que ya se tenía al empezar el objetivo (en amcl.t.csv con la
    hora a la que llegó, que es anterior al objetivo). Al borrarse <dir>/graba, cierra y deja de escuchar esos temas.

Qué NO hace: no publica en ningún tema, no llama a ningún servicio, no manda ni cancela objetivos y no lee
parámetros. No puede mover el robot. Nunca lanza una excepción hacia fuera: si algo falla lo escribe en estado.json
(campo error) y termina; el guion entonces vuelve solo a las lecturas de siempre.

Se acaba solo cuando muere el guion que lo lanzó (--padre PID), al pasar --tope segundos o con SIGINT/SIGTERM.

  python3 ayudante_ros.py --dir CARPETA [--padre PID] [--tope 3600]
"""
import sys, time
T_INI = time.time()
import argparse, json, math, os
# rclpy arrastra numpy y numpy arranca un hilo de OpenBLAS por núcleo aunque no se use (medido en el banco el 24-nov para
# foto_costmap_puerta.py). Aquí no se hace álgebra: un hilo basta.
os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')


def escribe(ruta, d):
    tmp = ruta + '.tmp'
    with open(tmp, 'w') as fh:
        json.dump(d, fh)
    os.replace(tmp, ruta)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dir', required=True); ap.add_argument('--padre', type=int, default=0); ap.add_argument('--tope', type=float, default=3600.0)
    ap.add_argument('--amcl', default='/robot/amcl_pose'); ap.add_argument('--cmd-nav', default='/robot/cmd_vel_nav')
    ap.add_argument('--joints', default='/robot/joint_states'); ap.add_argument('--status', default='/robot/navigate_to_pose/_action/status')
    a = ap.parse_args()
    estado_f = os.path.join(a.dir, 'estado.json'); graba_f = os.path.join(a.dir, 'graba')
    E = {'pid': os.getpid(), 'arranque_s': T_INI, 'escrito_s': time.time(), 'amcl': {}, 'graba': None, 'error': None,
         'grabado': {'objetivos': 0, 'amcl': 0, 'cmd_vel_nav': 0, 'effort': 0, 'status': 0}}
    G = {'dir': None, 'fh': {}, 'subs': []}          # grabación del objetivo en curso
    motivo = 'fin'
    try:
        import rclpy
        from rclpy.node import Node
        from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy, HistoryPolicy, qos_profile_sensor_data
        from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
        from sensor_msgs.msg import JointState
        from action_msgs.msg import GoalStatusArray
        rclpy.init(); n = Node('ayudante_ab_robusto')
        try:
            retenida = QoSProfile(depth=10, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.RELIABLE,
                                  durability=DurabilityPolicy.TRANSIENT_LOCAL)

            def pon(nombre, texto):
                fh = G['fh'].get(nombre)
                if fh is not None:
                    fh.write(texto); E['grabado'][nombre.split('.')[0]] += 0 if '.t.' in nombre else 1

            def cb_amcl(m):
                t = time.time(); p = m.pose.pose.position; q = m.pose.pose.orientation; c = list(m.pose.covariance)
                raiz = lambda v: math.sqrt(v) if v >= 0 else float('nan')
                yaw = math.degrees(2 * math.atan2(q.z, q.w))
                E['amcl'] = {'x': p.x, 'y': p.y, 'z': p.z, 'qz': q.z, 'qw': q.w, 'yaw_deg': yaw,
                             'sx': raiz(c[0]) if len(c) == 36 else float('nan'), 'sy': raiz(c[7]) if len(c) == 36 else float('nan'),
                             'syaw': math.degrees(raiz(c[35])) if len(c) == 36 else float('nan'),
                             'sello_s': m.header.stamp.sec + m.header.stamp.nanosec * 1e-9, 'recibido_s': t,
                             'n': E['amcl'].get('n', 0) + 1}
                pon('amcl.csv', '%r,%r,%r\n' % (p.x, p.y, p.z)); pon('amcl.t.csv', '%.3f,%r,%r,%r,%.3f\n' % (t, p.x, p.y, p.z, yaw))

            def cb_cmd(m):
                t = time.time(); v = (m.linear.x, m.linear.y, m.linear.z, m.angular.x, m.angular.y, m.angular.z)
                pon('cmd_vel_nav.csv', ','.join(repr(x) for x in v) + '\n'); pon('cmd_vel_nav.t.csv', '%.3f,' % t + ','.join(repr(x) for x in v) + '\n')

            def cb_joints(m):
                pon('effort.csv', repr(m.effort) + '\n')

            def cb_status(m):
                h = time.strftime('%H:%M:%S')
                for s in m.status_list:
                    pon('status.txt', '%s %d\n' % (h, s.status))

            n.create_subscription(PoseWithCovarianceStamped, a.amcl, cb_amcl, retenida)

            def empieza(d):
                G['dir'] = d
                for nombre in ('amcl.csv', 'amcl.t.csv', 'cmd_vel_nav.csv', 'cmd_vel_nav.t.csv', 'effort.csv', 'status.txt'):
                    G['fh'][nombre] = open(os.path.join(d, nombre), 'a', buffering=1)
                G['subs'] = [n.create_subscription(Twist, a.cmd_nav, cb_cmd, qos_profile_sensor_data),
                             n.create_subscription(JointState, a.joints, cb_joints, qos_profile_sensor_data),
                             n.create_subscription(GoalStatusArray, a.status, cb_status, retenida)]
                E['graba'] = d; E['grabado']['objetivos'] += 1
                # la última pose de AMCL ya recibida va la primera, como le llegaba la retenida al `ros2 topic echo` que
                # se suscribía al empezar cada objetivo. En amcl.t.csv, con la hora a la que LLEGÓ (anterior al objetivo).
                u = E['amcl']
                if 'x' in u:
                    pon('amcl.csv', '%r,%r,%r\n' % (u['x'], u['y'], u.get('z', 0.0)))
                    pon('amcl.t.csv', '%.3f,%r,%r,%r,%.3f\n' % (u['recibido_s'], u['x'], u['y'], u.get('z', 0.0), u['yaw_deg']))

            def acaba():
                for s in G['subs']:
                    try:
                        n.destroy_subscription(s)
                    except Exception:
                        pass
                for fh in G['fh'].values():
                    try:
                        fh.close()
                    except Exception:
                        pass
                G['dir'] = None; G['fh'] = {}; G['subs'] = []; E['graba'] = None

            t_est = 0.0; t_padre = 0.0
            while rclpy.ok():
                rclpy.spin_once(n, timeout_sec=0.1)
                ahora = time.time()
                try:
                    d = open(graba_f).read().strip() if os.path.exists(graba_f) else None
                except OSError:
                    d = G['dir']
                if d != G['dir']:
                    if G['dir'] is not None:
                        acaba()
                    if d and os.path.isdir(d):
                        empieza(d)
                if ahora - t_est >= 0.2:
                    E['escrito_s'] = ahora; escribe(estado_f, E); t_est = ahora
                if ahora - t_padre >= 1.0:
                    t_padre = ahora
                    if a.padre:
                        try:
                            os.kill(a.padre, 0)
                        except ProcessLookupError:
                            motivo = 'murió el guion que me lanzó'; break
                        except PermissionError:
                            pass
                    if ahora - T_INI > a.tope:
                        motivo = 'tope de %.0f s' % a.tope; break
            else:
                motivo = 'rclpy se cerró (señal)'
        finally:
            try:
                if G['dir'] is not None:
                    acaba()
                n.destroy_node(); rclpy.shutdown()
            except Exception:
                pass
    except BaseException as e:      # también KeyboardInterrupt y SystemExit: que quede escrito
        if isinstance(e, KeyboardInterrupt):
            motivo = 'SIGINT'
        else:
            E['error'] = '%s: %s' % (type(e).__name__, e); motivo = 'error'
    E['terminado'] = motivo; E['terminado_s'] = time.time()
    try:
        E['escrito_s'] = 0.0 if E['error'] else E['escrito_s']        # un estado con error no vale como fresco
        escribe(estado_f, E)
    except Exception:
        pass
    print('ayudante: %s · %.0f s vivo · poses de AMCL %d · objetivos grabados %d%s'
          % (motivo, time.time() - T_INI, E['amcl'].get('n', 0), E['grabado']['objetivos'], (' · ERROR ' + E['error']) if E['error'] else ''))
    sys.exit(3 if E['error'] else 0)


if __name__ == '__main__':
    main()
