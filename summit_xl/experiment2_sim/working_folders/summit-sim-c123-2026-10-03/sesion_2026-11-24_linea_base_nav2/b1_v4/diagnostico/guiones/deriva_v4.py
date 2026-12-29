#!/usr/bin/env python3
"""Diagnóstico b1_v4 (25-nov-2026): arreglos EXPLORATORIOS derivados de A1, un solo cambio general de Nav2 cada uno.
Nada específico de la puerta; no tocan huella, padding, inflación, mapa ni AMCL. Escribe params/<id>.yaml y
params/MANIFIESTO_V4.json (A1 incluido, con su sha de siempre).
  python3 deriva_v4.py d4_guiones/params
"""
import copy, hashlib, json, sys, yaml

D = sys.argv[1]; A1 = yaml.safe_load(open(D + "/A1.yaml"))
ARB = "/opt/ros/humble/share/nav2_bt_navigator/behavior_trees/"


def X1(p):   # comprobador de progreso: 20 s en vez de 10 para moverse 0,5 m
    p["controller_server"]["ros__parameters"]["progress_checker"]["movement_time_allowance"] = 20.0


def X2(p):   # costmap local en el marco de odometría (el de serie de Nav2), no en el del mapa
    p["local_costmap"]["local_costmap"]["ros__parameters"]["global_frame"] = "robot_odom"


def X3(p):   # árbol de serie de Nav2 con recuperaciones (limpia costmaps, gira, espera, retrocede)
    p["bt_navigator"]["ros__parameters"]["default_nav_to_pose_bt_xml"] = ARB + "navigate_to_pose_w_replanning_and_recovery.xml"


def X4(p):   # DWB: horizonte de simulación 1,0 s en vez de 1,7 s
    p["controller_server"]["ros__parameters"]["FollowPath"]["sim_time"] = 1.0


CAMBIOS = dict(X1=(X1, "progress_checker.movement_time_allowance 10 -> 20 s"),
               X2=(X2, "local_costmap.global_frame robot_map -> robot_odom"),
               X3=(X3, "árbol navigate_w_replanning_time -> navigate_to_pose_w_replanning_and_recovery (decisión de Adrián)"),
               X4=(X4, "FollowPath.sim_time 1.7 -> 1.0 s"))
man = [dict(id="A1", sha256=hashlib.sha256(open(D + "/A1.yaml", "rb").read()).hexdigest(), cambio="ninguno (candidato de b1_v3)")]
for k, (f, txt) in CAMBIOS.items():
    p = copy.deepcopy(A1); f(p)
    with open("%s/%s.yaml" % (D, k), "w") as fo:
        yaml.safe_dump(p, fo, sort_keys=False)
    man.append(dict(id=k, base="A1", cambio=txt, sha256=hashlib.sha256(open("%s/%s.yaml" % (D, k), "rb").read()).hexdigest()))
json.dump(man, open(D + "/MANIFIESTO_V4.json", "w"), indent=1, ensure_ascii=False)
for m in man:
    print(m["id"], m["sha256"][:12], m["cambio"])
