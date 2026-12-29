#!/usr/bin/env python3
"""Velocidad real frente a ordenada del Summit XL fisico, travesias T2 y T3 del 24-nov-2026.

Solo lee ficheros ya traidos al Mac (robot_hoy/datos_robot/ir_B_*). No escribe nada fuera de esta carpeta.

Que es independiente de las ordenes y que no:
  - Rumbo del feedback de Nav2 = AMCL (mapa->odom) + rumbo de la odometria. Desde el 11-sep se sabe que el rumbo de la
    odometria sale de la IMU (use_imu true; prueba con el robot en alto). Asi que el GIRO del feedback es real (IMU +
    correcciones de AMCL), no lo ordenado.
  - Traslacion del feedback = odometria de lazo abierto (integral de lo ordenado) + correcciones de AMCL. Solo los saltos
    de AMCL dicen algo independiente.
  - Las ordenes (cmd_vel_nav.csv) no tienen hora: se reparten a ritmo uniforme en la duracion del objetivo, como en
    detras_puerta/real/INFORME_REAL.md. Se da tambien la cuenta con 20 Hz nominales.
"""
import math, sys
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/detras_puerta/real")
from parse_goal import parse

D = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/robot_hoy/datos_robot/"
# (carpeta, filas de ordenes que son de esta travesia, duracion del objetivo en s segun INFORME_REAL)
TRAV = {"T2": ("ir_B_20261124_161713", 324, 17.84), "T3": ("ir_B_20261124_162106", 63, 3.71)}


def unwrap(a):
    out = [a[0]]
    for v in a[1:]:
        d = v - out[-1]
        while d > 180: d -= 360
        while d < -180: d += 360
        out.append(out[-1] + d)
    return out


for nombre, (carp, nord, dur) in TRAV.items():
    fb = [f for f in parse(D + carp + "/goal.txt") if f["stamp"] > 0 and not (f["x"] == 0 and f["y"] == 0)]
    # una muestra por sello de pose distinto
    uni, last = [], None
    for f in fb:
        if f["stamp"] != last:
            uni.append(f); last = f["stamp"]
    t0 = uni[0]["stamp"]
    ts = [f["stamp"] - t0 for f in uni]
    yaw = unwrap([f["yaw"] for f in uni])
    path, jumps_along, jumps_lat, nj = 0.0, 0.0, 0.0, 0
    jl = []
    for i in range(1, len(uni)):
        dx, dy = uni[i]["x"] - uni[i-1]["x"], uni[i]["y"] - uni[i-1]["y"]
        dt = ts[i] - ts[i-1]
        ds = math.hypot(dx, dy); path += ds
        h = math.radians(yaw[i-1]); along = dx*math.cos(h) + dy*math.sin(h); lat = -dx*math.sin(h) + dy*math.cos(h)
        if dt > 0 and ds / dt > 0.5:   # imposible a <= 0,25 m/s ordenados: correccion de AMCL
            nj += 1; jumps_along += along; jumps_lat += lat; jl.append((round(ts[i], 2), round(along, 3), round(lat, 3), round(yaw[i]-yaw[i-1], 1)))
    rows = [l.strip().split(",") for l in open(D + carp + "/cmd_vel_nav.csv") if l.strip()][:nord]
    v = [float(r[0]) for r in rows]; w = [float(r[5]) for r in rows]
    for etiqueta, hz in (("ritmo estimado %.1f Hz" % (nord/dur), nord/dur), ("20 Hz nominal", 20.0)):
        iv, iw = sum(v)/hz, sum(w)/hz
        dyaw = yaw[-1] - yaw[0]
        print(f"== {nombre} {carp} · {etiqueta}")
        print(f"   muestras de pose {len(uni)} en {ts[-1]:.2f} s · ordenes {len(rows)}")
        print(f"   traslacion: ordenada {iv:.3f} m · recorrida segun feedback {path:.3f} m · neta {math.hypot(uni[-1]['x']-uni[0]['x'], uni[-1]['y']-uni[0]['y']):.3f} m · cociente {path/iv:.3f}")
        print(f"   saltos de AMCL (>0,5 m/s): {nj} · suma a lo largo {jumps_along:+.3f} m · lateral {jumps_lat:+.3f} m · {jl}")
        print(f"   traslacion sin saltos (= odometria, lazo abierto) / ordenada: {(path - sum(math.hypot(a,b) for _,a,b,_ in jl))/iv:.3f}")
        print(f"   giro: ordenado {math.degrees(iw):+.1f} grados · real (feedback, IMU+AMCL) {dyaw:+.1f} grados · cociente {dyaw/math.degrees(iw) if iw else float('nan'):.3f}")
    # ventana del arco de la T2: donde el rumbo cambia
    if nombre == "T2":
        print("   rumbo del feedback cada 0,5 s:", [(round(ts[i],1), round(yaw[i],1)) for i in range(0, len(ts), max(1, len(ts)//36))])
        # giro real por tramos y ordenado por tramos (ordenes repartidas al ritmo estimado)
        hz = nord/dur
        tc = [i/hz for i in range(len(w))]
        for a, b in ((0, 6.0), (6.0, 7.0), (7.0, 8.0), (8.0, 9.5), (9.5, 13.3), (6.0, 9.5), (6.0, 13.3), (0, 17.84)):
            ia = min(range(len(ts)), key=lambda k: abs(ts[k]-a)); ib = min(range(len(ts)), key=lambda k: abs(ts[k]-b))
            real = yaw[ib] - yaw[ia]
            ordn = math.degrees(sum(w[k] for k in range(len(w)) if a <= tc[k] < b)/hz)
            vo = sum(v[k] for k in range(len(v)) if a <= tc[k] < b)/hz
            pr = sum(math.hypot(uni[k]['x']-uni[k-1]['x'], uni[k]['y']-uni[k-1]['y']) for k in range(ia+1, ib+1))
            print(f"   tramo {a:4.1f}-{b:4.1f} s: giro real {real:+6.1f} · ordenado {ordn:+6.1f} grados · cociente {real/ordn if abs(ordn)>1 else float('nan'):.2f} · avance feedback {pr:.3f} m · ordenado {vo:.3f} m")
