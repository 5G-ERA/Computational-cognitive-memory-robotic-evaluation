#!/usr/bin/env python3
"""Parche del nav.yaml del Summit XL para llevar B1 = DOOR_B1_V4/A1 (sha 49f9eac4…c8a8) · 25-nov-2026 · fase 9 (§14).

Sustituye a robot_hoy/parchea_nav.py (24-nov, candidato NO congelado: inflación 0,20, factor 4,0 y persistencias 1,0).
Aplica EXACTAMENTE el bloque (a) de b1_v4/robot/diff_robot.txt, con los valores LEÍDOS de A1.yaml (no tecleados):
  1 bt_navigator.default_nav_to_pose_bt_xml
  2 controller_server.FollowPath (TEB -> DWB, bloque entero)
  3 controller_server.min_y_velocity_threshold
  4 controller_server.general_goal_checker.yaw_goal_tolerance
  5 local  top_laser_obstacle_layer.front_right_scan.inf_is_valid
  6 local  top_laser_obstacle_layer.front_right_scan.observation_persistence
  7 global obstacle_layer.top_laser_scan.observation_persistence
  8 global inflation_layer.inflation_radius
  9 global inflation_layer.cost_scaling_factor
Antes de tocar nada comprueba que el nav.yaml del robot es el esperado (valores «antes» de diff_robot.txt, huella y
padding, plugins del local); si algo no casa, NO escribe salida (exit 2): el robot cambió desde el 24-nov y hay que mirar.
Comprueba el sha256 de A1.yaml contra el de B1 congelado.

NO toca el robot: lee dos yaml del disco y escribe uno. Subirlo es `prueba_b1_v4.sh aplica`, y eso lo deciden Adrián y Natan.

  parche_b1_robot.py NAV_ROBOT.yaml A1.yaml SALIDA.yaml [--informe INFORME.json]
"""
import argparse, copy, hashlib, json, sys
import yaml

SHA_B1 = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
CS = ["controller_server", "ros__parameters"]
LC = ["local_costmap", "local_costmap", "ros__parameters"]
GC = ["global_costmap", "global_costmap", "ros__parameters"]
# (ruta, valor esperado en el robot ANTES [diff_robot.txt, R], ruta en A1)
CAMBIOS = [
    (["bt_navigator", "ros__parameters", "default_nav_to_pose_bt_xml"], "__AUSENTE__", None),
    (CS + ["FollowPath"], "__TEB__", None),
    (CS + ["min_y_velocity_threshold"], 0.001, None),
    (CS + ["general_goal_checker", "yaw_goal_tolerance"], 0.10, None),
    (LC + ["top_laser_obstacle_layer", "front_right_scan", "inf_is_valid"], True, None),
    (LC + ["top_laser_obstacle_layer", "front_right_scan", "observation_persistence"], 1.0, None),
    (GC + ["obstacle_layer", "top_laser_scan", "observation_persistence"], 1.0, None),
    (GC + ["inflation_layer", "inflation_radius"], 1.5, None),
    (GC + ["inflation_layer", "cost_scaling_factor"], 4.0, None),
]
FALTA = object()


def lee(d, ruta):
    for k in ruta:
        if not isinstance(d, dict) or k not in d:
            return FALTA
        d = d[k]
    return d


def pon(d, ruta, v):
    for k in ruta[:-1]:
        d = d.setdefault(k, {})
    d[ruta[-1]] = v


def hojas(d, pre=()):
    if isinstance(d, dict):
        for k, v in d.items():
            yield from hojas(v, pre + (k,))
    else:
        yield pre, d


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("nav_robot"); ap.add_argument("a1"); ap.add_argument("salida"); ap.add_argument("--informe")
    a = ap.parse_args()
    sha = hashlib.sha256(open(a.a1, "rb").read()).hexdigest()
    if sha != SHA_B1:
        sys.exit("A1.yaml no es B1 congelado: sha %s" % sha)
    r = yaml.safe_load(open(a.nav_robot)); b1 = yaml.safe_load(open(a.a1)); n = copy.deepcopy(r)
    problemas = []
    # 0 · lo que NO cambia y tiene que ser igual (si no, B1 no es B1 en el robot)
    for c, rut in (("local", LC), ("global", GC)):
        if lee(r, rut + ["footprint_padding"]) != 0.02:
            problemas.append("%s footprint_padding = %r (esperado 0.02)" % (c, lee(r, rut + ["footprint_padding"])))
        if str(lee(r, rut + ["footprint"])).replace(" ", "") != str(lee(b1, rut + ["footprint"])).replace(" ", ""):
            problemas.append("%s footprint del robot %r distinto de A1 %r" % (c, lee(r, rut + ["footprint"]), lee(b1, rut + ["footprint"])))
    if lee(r, LC + ["plugins"]) != ["top_laser_obstacle_layer"]:
        problemas.append("plugins del local = %r (esperado ['top_laser_obstacle_layer'])" % (lee(r, LC + ["plugins"]),))
    if lee(r, CS + ["progress_checker"]) != lee(b1, CS + ["progress_checker"]):
        problemas.append("progress_checker distinto de A1")
    # 1 · valores de antes
    for ruta, antes, _ in CAMBIOS:
        v = lee(r, ruta)
        if antes == "__AUSENTE__":
            ok = v is FALTA
        elif antes == "__TEB__":
            ok = isinstance(v, dict) and "teb" in str(v.get("plugin", "")).lower()
        else:
            ok = v == antes
        if not ok:
            problemas.append("%s: en el robot %r, esperado %r" % (".".join(ruta), None if v is FALTA else v, antes))
    if problemas:
        print("NO ESCRIBO NADA: el nav.yaml del robot no es el del 24-nov / 17-sep:")
        for p in problemas:
            print("  -", p)
        sys.exit(2)
    # 2 · aplicar desde A1
    hechos = []
    for ruta, antes, _ in CAMBIOS:
        v = lee(b1, ruta)
        if v is FALTA:
            sys.exit("A1 no tiene %s" % ".".join(ruta))
        prev = lee(n, ruta)
        pon(n, ruta, copy.deepcopy(v))
        hechos.append(dict(ruta=".".join(ruta),
                           antes="bloque %s" % prev.get("plugin") if isinstance(prev, dict) else (None if prev is FALTA else prev),
                           despues="bloque %s (%d claves)" % (v.get("plugin"), len(v)) if isinstance(v, dict) else v))
    # 3 · comprobación: lo que cambió entre R y la salida es EXACTAMENTE lo de CAMBIOS
    hr = dict(hojas(r)); hn = dict(hojas(n))
    tocadas = sorted(".".join(k) for k in set(hr) | set(hn) if hr.get(k, FALTA) != hn.get(k, FALTA))
    permitidas = [".".join(ruta) for ruta, _, _ in CAMBIOS]
    fuera = [t for t in tocadas if not any(t == p or t.startswith(p + ".") for p in permitidas)]
    if fuera:
        sys.exit("el parche tocó claves fuera de la lista: %s" % fuera)
    # 4 · y en esas claves, la salida es IGUAL a A1
    distintas = [p for p in permitidas if lee(n, p.split(".")) != lee(b1, p.split("."))]
    if distintas:
        sys.exit("tras el parche siguen distintas de A1: %s" % distintas)
    cab = ("# nav.yaml del Summit XL con B1 = DOOR_B1_V4/A1 (sha %s…%s). parche_b1_robot.py, 25-nov-2026.\n"
           "# Base: %s (sha256 %s). Cambios: los 9 de b1_v4/robot/diff_robot.txt.\n"
           % (SHA_B1[:8], SHA_B1[-4:], a.nav_robot.split("/")[-1], hashlib.sha256(open(a.nav_robot, "rb").read()).hexdigest()[:16]))
    open(a.salida, "w").write(cab + yaml.safe_dump(n, sort_keys=False, default_flow_style=False))
    inf = dict(b1_sha=SHA_B1, base=a.nav_robot, salida=a.salida,
               salida_sha256=hashlib.sha256(open(a.salida, "rb").read()).hexdigest(), cambios=hechos,
               hojas_tocadas=len(tocadas), fuera_de_lista=0, iguales_a_A1=len(permitidas))
    for h in hechos:
        print("  %-92s %r  ->  %r" % (h["ruta"], h["antes"], h["despues"]))
    print("hojas tocadas %d · todas dentro de las 9 rutas · las 9 iguales a A1 · salida %s" % (len(tocadas), inf["salida_sha256"][:16]))
    if a.informe:
        json.dump(inf, open(a.informe, "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
