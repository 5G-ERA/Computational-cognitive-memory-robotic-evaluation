#!/usr/bin/env python3
"""11-dic-2026 · Parche del nav.yaml del Summit XL para correr el B1 CONGELADO (25-nov, sha 49f9eac4…c8a8) en el robot real.
Toma el nav.yaml ACTUAL del robot y cambia SOLO lo que B1 fija distinto del robot (comparación clave a clave del 10-dic):
  1 controller_server.FollowPath: TEB -> el bloque DWB entero de B1
  2 controller_server: min_y_velocity_threshold y general_goal_checker.yaw_goal_tolerance como en B1
  3 bt_navigator.default_nav_to_pose_bt_xml = el de B1 (navigate_w_replanning_time.xml, sin recuperaciones)
  4 global_costmap.inflation_layer: inflation_radius y cost_scaling_factor de B1
  5 observation_persistence de B1 en el láser del costmap global y del local
  6 local_costmap … front_right_scan.inf_is_valid de B1
No toca marcos, topics, mapa, huella ni padding (son del robot y B1 no los cambia). Al final comprueba que, fuera de
marcos y topics, no queda ninguna clave común con valor distinto del de B1; si queda, NO escribe la salida.
Imprime cada cambio (antes -> despues).   uso: parchea_b1.py ACTUAL.yaml B1.yaml SALIDA.yaml [VARIANTE.yaml]
(18-dic-2026) VARIANTE DE LLEGADA, optativa. B1.yaml sigue teniendo que ser el congelado (se comprueba su sha). Si se da
VARIANTE.yaml, tiene que ser ese mismo fichero con diferencias SÓLO en las claves de VARIANTE_PERMITE (tolerancia de
llegada, traza de DWB, plazo de acuse del árbol); cualquier otra diferencia para el parche. Se imprime cada diferencia, se
aplican además esas claves y la cabecera de la salida dice que NO es el B1 congelado. Sin VARIANTE.yaml no cambia nada."""
import sys, yaml, copy, hashlib
act, ban, sal = sys.argv[1:4]; var = sys.argv[4] if len(sys.argv) > 4 else None
SHA_B1 = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
assert hashlib.sha256(open(ban, "rb").read()).hexdigest() == SHA_B1, "el fichero de B1 no es el congelado"
r = yaml.safe_load(open(act)); b = yaml.safe_load(open(ban)); n = copy.deepcopy(r); cambios = []
VARIANTE_PERMITE = ("controller_server.ros__parameters.general_goal_checker.xy_goal_tolerance",
                    "controller_server.ros__parameters.general_goal_checker.yaw_goal_tolerance",
                    "controller_server.ros__parameters.FollowPath.xy_goal_tolerance",
                    "controller_server.ros__parameters.FollowPath.debug_trajectory_details",
                    "bt_navigator.ros__parameters.default_server_timeout")
def _plano(d, p=""):
    o = {}
    for k, v in d.items():
        q = p + "." + str(k) if p else str(k)
        o.update(_plano(v, q)) if isinstance(v, dict) else o.__setitem__(q, v)
    return o
dif_var = []; sha_var = None
if var:
    sha_var = hashlib.sha256(open(var, "rb").read()).hexdigest(); v = yaml.safe_load(open(var)); PB, PV = _plano(b), _plano(v)
    assert set(PB) == set(PV), "la variante no tiene las mismas claves que el B1 congelado"
    dif_var = sorted(k for k in PB if PB[k] != PV[k]); fuera = [k for k in dif_var if k not in VARIANTE_PERMITE]
    if fuera or not dif_var:
        print(">>> la variante %s: NO sigo" % ("cambia claves que no son de llegada: " + ", ".join(fuera) if fuera else "es idéntica al B1 congelado")); sys.exit(1)
    print("VARIANTE DE LLEGADA (NO es el B1 congelado) · sha %s · difiere del congelado en %d claves:" % (sha_var, len(dif_var)))
    for k in dif_var: print("   %-80s %s  ->  %s" % (k, PB[k], PV[k]))
    b = v
def coge(d, ruta):
    for k in ruta: d = d[k]
    return d
def pon(ruta):
    valor = copy.deepcopy(coge(b, ruta)); d = n
    for k in ruta[:-1]: d = d[k]                      # la ruta tiene que existir ya en el robot (no se inventan bloques)
    antes = d.get(ruta[-1], "(no estaba)"); d[ruta[-1]] = valor
    f = lambda v: v if not isinstance(v, dict) else "bloque de %d claves (%s)" % (len(v), v.get("plugin"))
    cambios.append((".".join(ruta), f(antes), f(valor)))
C = ["controller_server", "ros__parameters"]; G = ["global_costmap", "global_costmap", "ros__parameters"]; L = ["local_costmap", "local_costmap", "ros__parameters"]
pon(C + ["FollowPath"])
pon(C + ["min_y_velocity_threshold"])
pon(C + ["general_goal_checker", "yaw_goal_tolerance"])
n["bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"] = b["bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"]
cambios.append(("bt_navigator.ros__parameters.default_nav_to_pose_bt_xml", r["bt_navigator"]["ros__parameters"].get("default_nav_to_pose_bt_xml", "(no estaba)"), n["bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"]))
pon(G + ["inflation_layer", "inflation_radius"])
pon(G + ["inflation_layer", "cost_scaling_factor"])
pon(G + ["obstacle_layer", "top_laser_scan", "observation_persistence"])
pon(L + ["top_laser_obstacle_layer", "front_right_scan", "observation_persistence"])
pon(L + ["top_laser_obstacle_layer", "front_right_scan", "inf_is_valid"])
if var:                                   # sólo con variante: las claves de llegada que el parche de B1 no toca porque en B1 coinciden con el robot
    pon(C + ["general_goal_checker", "xy_goal_tolerance"])
    if "bt_navigator.ros__parameters.default_server_timeout" in dif_var: pon(["bt_navigator", "ros__parameters", "default_server_timeout"])
# guardas: lo que B1 da por igual al robot
assert coge(n, L + ["plugins"]) == ["top_laser_obstacle_layer"], "el costmap local del robot no es el esperado"
for c in (G, L):
    assert coge(n, c + ["footprint_padding"]) == coge(b, c + ["footprint_padding"]) == 0.02, "padding distinto de 0,02"
    assert coge(n, c + ["footprint"]) == coge(b, c + ["footprint"]), "huella distinta de la de B1"
assert coge(n, C + ["controller_frequency"]) == coge(b, C + ["controller_frequency"]), "ritmo del controlador distinto"
def plano(d, p=""):
    o = {}
    for k, v in d.items():
        q = p + "." + str(k) if p else str(k)
        o.update(plano(v, q)) if isinstance(v, dict) else o.__setitem__(q, v)
    return o
B, N = plano(b), plano(n)
DEL_ROBOT = ("global_frame", "robot_base_frame", "odom_topic", "map_topic")
quedan = sorted(k for k in set(B) & set(N) if B[k] != N[k] and k.split(".")[-1] not in DEL_ROBOT)
if quedan:
    print(">>> tras el parche quedan claves comunes distintas de B1: NO escribo la salida"); [print("   ", k, B[k], "|", N[k]) for k in quedan]; sys.exit(1)
cab = "# nav.yaml del robot con los valores del B1 CONGELADO (sha %s), parchea_b1.py, 11-dic-2026.\n" % SHA_B1
if var: cab = "# nav.yaml del robot con B1 + VARIANTE DE LLEGADA (sha %s; NO es el B1 congelado, sha %s). Claves distintas del congelado: %s. parchea_b1.py, 18-dic-2026.\n" % (sha_var, SHA_B1, ", ".join(k.replace(".ros__parameters", "") for k in dif_var))
open(sal, "w").write(cab + yaml.safe_dump(n, sort_keys=False, default_flow_style=None))
for c in cambios: print("  %-95s %s  ->  %s" % c)
print("claves comunes con B1: %d · distintas sólo por marcos y topics del robot: %d · otras distintas: 0" % (len(set(B) & set(N)), sum(1 for k in set(B) & set(N) if B[k] != N[k])))
