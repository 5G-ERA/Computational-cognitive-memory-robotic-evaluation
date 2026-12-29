"""rclpy DE MENTIRA para el banco de palo (18-dic-2026). Sin ROS, sin DDS, sin red.
Sólo tiene lo que usan ayudante_ros.py y foto_costmap_puerta.py: init, ok, spin_once, shutdown, Node con
create_subscription / destroy_subscription / destroy_node, y los perfiles de QoS. A PROPÓSITO no tiene publicadores,
clientes de servicio ni de acción (ni rclpy.action): si un programa del kit intentara usarlos, fallaría aquí y se vería.
Cada llamada queda apuntada en $STUB_DIR/rclpy_llamadas.log. Los «mensajes» salen del robot de palo ($STUB_DIR/pose.txt)."""
import os, time, math, array

ST = os.environ.get('STUB_DIR', '.')
_ok = False
_nodos = []


def _apunta(txt):
    try:
        with open(os.path.join(ST, 'rclpy_llamadas.log'), 'a') as fh:
            fh.write('%.3f pid %d %s\n' % (time.time(), os.getpid(), txt))
    except OSError:
        pass


def init(*a, **k):
    global _ok
    _ok = True; _apunta('init')


def ok():
    return _ok


def shutdown(*a, **k):
    global _ok
    _ok = False; _apunta('shutdown')


class _O(object):
    def __init__(self, **k):
        self.__dict__.update(k)


def _sello(t):
    return _O(sec=int(t), nanosec=int((t - int(t)) * 1e9))


def _pose():
    try:
        x, y, yaw = (float(v) for v in open(os.path.join(ST, 'pose.txt')).read().split()[:3])
    except Exception:
        return None
    return x, y, yaw


def _amcl(t):
    p = _pose()
    if p is None:
        return None
    x, y, yaw = p; h = math.radians(yaw) / 2
    cov = [0.0] * 36; cov[0] = 0.0004; cov[7] = 0.0009; cov[35] = 0.0001
    return _O(header=_O(stamp=_sello(t), frame_id='robot_map'),
              pose=_O(pose=_O(position=_O(x=x, y=y, z=0.0), orientation=_O(x=0.0, y=0.0, z=math.sin(h), w=math.cos(h))), covariance=cov))


def _costmap(t, local):
    """Un muro en y = -4,40 con un hueco de 0,90 m centrado en x = 1,779. El local es una ventana de 3 m sobre el robot."""
    res = 0.05
    if local:
        p = _pose() or (0.0, 0.0, 0.0); ox, oy, w, h = p[0] - 1.5, p[1] - 1.5, 60, 60
    else:
        ox, oy, w, h = -5.0, -10.0, 300, 300
    data = [0] * (w * h)
    i = int((-4.40 - oy) / res)
    if 0 <= i < h:
        for j in range(w):
            x = ox + (j + 0.5) * res
            if abs(x - 1.779) > 0.45:
                data[i * w + j] = 100
    return _O(header=_O(stamp=_sello(t), frame_id='robot_map'),
              info=_O(resolution=res, width=w, height=h, origin=_O(position=_O(x=ox, y=oy, z=0.0))), data=data)


def spin_once(node, timeout_sec=0.1):
    """Espera timeout_sec y entrega lo que «haya llegado»: AMCL cuando cambia la pose del robot de palo (y la retenida al
    suscribirse); cmd_vel_nav a 10 Hz; joint_states a 5 Hz; el estado de la acción al suscribirse y cada 1 s; los costmaps
    cada vuelta, con sello nuevo."""
    time.sleep(max(0.0, timeout_sec or 0.0))
    t = time.time()
    for s in list(node._subs):
        tema = s.tema
        if tema.endswith('amcl_pose'):
            p = _pose()
            if p is not None and p != s.ultimo:
                s.ultimo = p; s.cb(_amcl(t))
        elif tema.endswith('cmd_vel_nav'):
            if t - s.t >= 0.1:
                s.t = t; s.n += 1
                s.cb(_O(linear=_O(x=0.1 + 0.001 * (s.n % 7), y=0.0, z=0.0), angular=_O(x=0.0, y=0.0, z=-0.03)))
        elif tema.endswith('joint_states'):
            if t - s.t >= 0.2:
                s.t = t; s.cb(_O(effort=array.array('d', [1.5, -2.25, 3.0, -0.5])))
        elif tema.endswith('_action/status'):
            if t - s.t >= 1.0:
                s.t = t; s.cb(_O(status_list=[_O(status=2)]))
        elif tema.endswith('global_costmap/costmap'):
            s.cb(_costmap(t, False))
        elif tema.endswith('local_costmap/costmap'):
            s.cb(_costmap(t, True))
