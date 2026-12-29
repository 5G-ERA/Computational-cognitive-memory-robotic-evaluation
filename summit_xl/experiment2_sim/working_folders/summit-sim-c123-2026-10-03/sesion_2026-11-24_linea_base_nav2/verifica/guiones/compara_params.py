#!/usr/bin/env python3
"""Parámetros VIVOS del candidato (ros2 param dump, carpeta corridas/NOMBRE.volcado) frente a: (a) los «de serie» del
banco (nav2_sim.yaml, que son los volcados del robot del 17-sep salvo el bloque del controlador), (b) el volcado del
controller_server del ROBOT del 17-sep (TEB), (c) los de serie de nav2_bringup (humble) para el bloque DWB.
  python3 compara_params.py NOMBRE"""
import sys, os, yaml
B = os.path.dirname(os.path.abspath(__file__)); V = os.path.join(B, "corridas", sys.argv[1] + ".volcado")


def plano(d, p=""):
    o = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            o.update(plano(v, p + k + "."))
        else:
            o[p + k] = v
    return o


def vivo(f):
    d = yaml.safe_load(open(os.path.join(V, f + ".yaml"))); return plano(list(d.values())[0]["ros__parameters"])


def igual(a, b):
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool) and not isinstance(b, bool):
        return abs(a - b) < 1e-9
    if isinstance(a, str) and isinstance(b, list) or isinstance(b, str) and isinstance(a, list):
        return str(a).replace(" ", "") == str(b).replace(" ", "")
    return a == b


base = yaml.safe_load(open(os.path.join(B, "nav2_sim.yaml")))
robot_cs = plano(list(yaml.safe_load(open(os.path.join(B, "p_controller_server_volcado17sep.yaml"))).values())[0]["ros__parameters"])
serie_cs = plano(yaml.safe_load(open("/opt/ros/humble/share/nav2_bringup/params/nav2_params.yaml"))["controller_server"]["ros__parameters"])
IGN = ("use_sim_time", "qos_overrides", "bond_disable_heartbeat_timeout", "/bond")
for nodo, sec in (("bt_navigator", ("bt_navigator",)), ("planner_server", ("planner_server",)), ("behavior_server", ("behavior_server",)),
                  ("global_costmap_global_costmap", ("global_costmap", "global_costmap")), ("local_costmap_local_costmap", ("local_costmap", "local_costmap")),
                  ("amcl", ("amcl",)), ("velocity_smoother", ("velocity_smoother",)), ("map_server", ("map_server",)), ("smoother_server", ("smoother_server",))):
    v = vivo(nodo); b = base
    for s in sec:
        b = b[s]
    b = plano(b["ros__parameters"])
    dif = [(k, b[k], v[k]) for k in sorted(b) if k in v and not igual(b[k], v[k]) and not any(i in k for i in IGN)]
    solo_b = [k for k in sorted(b) if k not in v]; solo_v = [k for k in sorted(v) if k not in b and not any(i in k for i in IGN)]
    print("\n== %s · %d parámetros vivos · %d en la base del banco" % (nodo, len(v), len(b)))
    for k, x, y in dif:
        print("   CAMBIA  %-55s base %s  ->  vivo %s" % (k, x, y))
    if not dif:
        print("   ningún valor de la base cambia")
    if solo_b:
        print("   en la base y NO vivos (el nodo no los declara): " + ", ".join(solo_b))
    if solo_v:
        print("   vivos que la base no fija (%d, valores por defecto del nodo): %s" % (len(solo_v), ", ".join("%s=%s" % (k, v[k]) for k in solo_v if "plugin_lib_names" not in k)))
v = vivo("controller_server"); b = plano(base["controller_server"]["ros__parameters"])
print("\n== controller_server · %d parámetros vivos" % len(v))
print("-- fuera del bloque FollowPath: vivo frente al ROBOT (volcado 17-sep) y frente a la base del banco")
for k in sorted(set(v) | set(robot_cs) | set(b)):
    if k.startswith("FollowPath.") or any(i in k for i in IGN):
        continue
    print("   %-45s vivo %-32s robot %-32s base %-20s %s" % (k, v.get(k, "(no)"), robot_cs.get(k, "(no)"), b.get(k, "(no)"),
                                                        "" if k in v and k in robot_cs and igual(v[k], robot_cs[k]) else "<-- DISTINTO DEL ROBOT"))
print("-- bloque FollowPath VIVO entero (DWB), con el origen de cada valor")
for k in sorted(v):
    if not k.startswith("FollowPath."):
        continue
    c = k[len("FollowPath."):]; o = []
    if k in serie_cs:
        o.append("= serie nav2_bringup" if igual(serie_cs[k], v[k]) else "serie nav2_bringup %s" % serie_cs[k])
    if k in b:
        o.append("= base del banco" if igual(b[k], v[k]) else "base del banco %s" % b[k])
    if k in robot_cs:
        o.append("= TEB del robot" if igual(robot_cs[k], v[k]) else "TEB del robot %s" % robot_cs[k])
    if not o:
        o.append("no está en ningún yaml: valor por defecto del plugin, o puesto por gen_alt.py")
    print("   %-42s %-48s %s" % (c, v[k], " · ".join(o)))
print("-- parámetros del TEB del robot sin equivalente en el candidato: %d (todo el bloque FollowPath del robot es de otro plugin)" % sum(k.startswith("FollowPath.") and k not in v for k in robot_cs))
