#!/usr/bin/env python3
"""Bolsas de ROS 2 → registros de evidencia por frontera de decisión (Experimento 2, v5.4). 2-oct-2026.

Para cada episodio de cruce de puerta saca, en cada barrido del láser, la pose en el mapa, la velocidad desde
la pose, la holgura en todas direcciones (la de C1), la holgura al cuerpo, c0 (diagnóstico) y la fase de
cruce. Las FRONTERAS son la primera entrada en aproximación, pre-cruce, parcial y cruzado. En cada una deja
la evidencia común disponible hasta ese instante (el corte de evidencia), con su estado epistémico, y la
salida de C1, que es una regla fija. No hay LLM ni decisión de nadie más: esto es la tubería, no C2 ni C3.

  python3 bolsa_a_fronteras.py --robot summit --sesion 2026-09-22_recto_1 --salida DIR BOLSA [BOLSA ...]
  python3 bolsa_a_fronteras.py --robot waffle --sesion 2026-10-01 --viajes viajes.jsonl --salida DIR B1 B2

Sin --viajes, cada invocación es un episodio y el sentido sale del desplazamiento a lo largo del eje.
"""
import argparse
import csv
import json
import math
import os
import statistics
import sys

import yaml
import rosbag2_py
from rclpy.duration import Duration
from rclpy.serialization import deserialize_message
from rclpy.time import Time
from rosidl_runtime_py.utilities import get_message
from tf2_ros import Buffer

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import geometria as g  # noqa: E402
import c1_waffle  # noqa: E402

FRONTERAS = ("aproximacion", "pre_cruce", "parcial", "cruzado")


def yaw_de(q):
    return math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))


def lee_bolsas(uris, cfg):
    buf = Buffer(cache_time=Duration(seconds=1e6))
    scans, amcl, desfases = [], [], []
    for uri in uris:
        r = rosbag2_py.SequentialReader()
        r.open(rosbag2_py.StorageOptions(uri=uri, storage_id="sqlite3"), rosbag2_py.ConverterOptions("cdr", "cdr"))
        tipos = {t.name: t.type for t in r.get_all_topics_and_types()}
        while r.has_next():
            top, data, t_rec = r.read_next()
            if top not in ("/tf", "/tf_static", cfg["scan"], cfg["amcl"]):
                continue
            m = deserialize_message(data, get_message(tipos[top]))
            if top == "/tf":
                for tr in m.transforms:
                    buf.set_transform(tr, "bolsa")
            elif top == "/tf_static":
                for tr in m.transforms:
                    buf.set_transform_static(tr, "bolsa")
            elif top == cfg["scan"]:
                scans.append((m.header.stamp.sec + 1e-9 * m.header.stamp.nanosec, m.header.frame_id,
                              list(m.ranges), m.angle_min, m.angle_increment, m.range_min, m.range_max, uri))
            else:
                ts = m.header.stamp.sec + 1e-9 * m.header.stamp.nanosec
                c = m.pose.covariance
                amcl.append((ts, math.sqrt(max(c[0], c[7], 0.0))))
                desfases.append(t_rec * 1e-9 - ts)
    scans.sort(key=lambda s: s[0])
    amcl.sort()
    return buf, scans, amcl, (statistics.median(desfases) if desfases else None)


def busca(buf, destino, origen, t):
    try:
        tr = buf.lookup_transform(destino, origen, Time(nanoseconds=int(t * 1e9)))
    except Exception:
        return None
    p, q = tr.transform.translation, tr.transform.rotation
    return (p.x, p.y, yaw_de(q))


def cov_en(amcl, t, max_edad=5.0):
    previas = [a for a in amcl if t - max_edad <= a[0] <= t]
    return previas[-1][1] if previas else None


def procesa(buf, scans, amcl, cfg):
    filas, pt, px, py = [], [], [], []
    for (t, frame, ranges, amin, ainc, rmin, rmax, uri) in scans:
        pose = busca(buf, cfg["marco_mapa"], cfg["marco_centro"], t)
        sensor = busca(buf, cfg["marco_centro"], frame, t)
        fila = {"t": t, "bolsa": os.path.basename(os.path.dirname(uri.rstrip("/"))) or uri, "pose": pose}
        if pose is not None:
            pt.append(t); px.append(pose[0]); py.append(pose[1])
        if sensor is None:
            fila.update(holgura=None, holgura_cuerpo=None, c0=None, n_puntos=0, autoimpactos=0)
        else:
            pts = g.transforma(g.puntos_scan(ranges, amin, ainc, rmin, rmax), *sensor)
            pts, auto = g.fuera_de_huella(pts, cfg["huella"])
            fila.update(holgura=g.holgura_todas_direcciones(pts), holgura_cuerpo=g.holgura_cuerpo(pts, cfg["huella"]),
                        c0=g.c0(pts) if len(pts) else None, n_puntos=int(len(pts)), autoimpactos=auto)
        fila["v"] = g.velocidad(pt, px, py, t)
        fila["cov_xy"] = cov_en(amcl, t)
        filas.append(fila)
    return filas


def sentido_de(filas, puerta):
    con = [f for f in filas if f["pose"] is not None]
    if len(con) < 2:
        return 1
    s0, *_ = g.coordenadas_puerta(con[0]["pose"][0], con[0]["pose"][1], puerta, 1)
    s1, *_ = g.coordenadas_puerta(con[-1]["pose"][0], con[-1]["pose"][1], puerta, 1)
    return 1 if s1 >= s0 else -1


def registro(sesion, episodio, robot, cfg, f, fase, det, sentido):
    def campo(nombre, valor, estado, fuente):
        return {"field_name": nombre, "value": valor, "epistemic_status": estado, "source": fuente}
    vals = [
        campo("speed_mps", f["v"], "DERIVED" if f["v"] is not None else "UNRESOLVED", "pose map→centro, segundo anterior"),
        campo("clearance_all_around_m", f["holgura"], "DERIVED" if f["holgura"] is not None else "UNRESOLVED",
              "barrido del láser en el marco del centro, sin autoimpactos de la huella"),
        campo("clearance_body_m", f["holgura_cuerpo"], "DERIVED" if f["holgura_cuerpo"] is not None else "UNRESOLVED",
              "barrido del láser contra la huella"),
        campo("c0_m", f["c0"], "DERIVED" if f["c0"] is not None else "UNRESOLVED", "clear_dir, ±25°: sólo diagnóstico"),
        campo("crossing_phase", fase,
              "UNRESOLVED" if fase == "sin_resolver" else ("INFERRED" if det.get("incierto") else "DERIVED"),
              "pose + puerta en el mapa; umbrales v0 sin validar; INFERRED si la sigma de AMCL supera "
              f"{g.PARAMS_FASE['cov_xy_max_m']} m"),
        campo("pose_map", [round(x, 3) for x in f["pose"]] if f["pose"] else None,
              "DERIVED" if f["pose"] else "UNRESOLVED", "AMCL + odometría (tf)"),
        campo("localisation_sigma_xy_m", f["cov_xy"], "OBSERVED" if f["cov_xy"] is not None else "UNRESOLVED",
              "covarianza publicada por AMCL"),
    ]
    return {"boundary_id": f"{sesion}/{episodio}/{fase}", "timestamp": round(f["t"], 3),
            "evidence_cutoff": round(f["t"], 3), "source_memory": "WAFFLE", "target_embodiment": cfg["embodiment"],
            "focus_area": "cruce de puerta", "direction": "A->B" if sentido > 0 else "B->A",
            "interface_values": vals, "phase_detail": det,
            "source_evidence_refs": {"bolsa": f["bolsa"], "n_puntos": f["n_puntos"], "autoimpactos": f["autoimpactos"]},
            "c1": c1_waffle.decide(f["v"], f["holgura"]),
            "provenance": {"geometria_params": g.PARAMS_FASE, "c1_regla": c1_waffle.HUELLA_REGLA, "robot": robot}}


def episodio(filas, cfg, sesion, nombre, robot, sentido, salida):
    os.makedirs(salida, exist_ok=True)
    vistas, fronteras = set(), []
    with open(os.path.join(salida, f"{nombre}_muestras.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["t", "x", "y", "yaw", "v", "holgura", "holgura_cuerpo", "c0", "cov_xy", "fase", "s_frente", "lateral"])
        for f in filas:
            fase, det = g.fase_cruce(f["pose"], cfg["puerta"], cfg["huella"], sentido, f["cov_xy"])
            x, y, yaw = f["pose"] if f["pose"] else (None, None, None)
            w.writerow([round(f["t"], 3), x, y, yaw, f["v"], f["holgura"], f["holgura_cuerpo"], f["c0"], f["cov_xy"],
                        fase, det.get("s_frente"), det.get("lateral")])
            if fase in FRONTERAS and fase not in vistas:
                vistas.add(fase)
                fronteras.append(registro(sesion, nombre, robot, cfg, f, fase, det, sentido))
    with open(os.path.join(salida, f"{nombre}_fronteras.jsonl"), "w") as fh:
        for r in fronteras:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    return {"episodio": nombre, "sentido": "A->B" if sentido > 0 else "B->A", "muestras": len(filas),
            "con_pose": sum(1 for f in filas if f["pose"]), "fronteras": [r["boundary_id"].split("/")[-1] for r in fronteras],
            "c1": [(r["boundary_id"].split("/")[-1], r["c1"]["skill"]) for r in fronteras]}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--robot", required=True, choices=["summit", "waffle"])
    ap.add_argument("--sesion", required=True)
    ap.add_argument("--viajes", help="viajes.jsonl con inicio, fin y destino (reloj de la estación)")
    ap.add_argument("--salida", required=True)
    ap.add_argument("bolsas", nargs="+")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(os.path.join(AQUI, "robots.yaml")))[a.robot]
    buf, scans, amcl, desfase = lee_bolsas(a.bolsas, cfg)
    filas = procesa(buf, scans, amcl, cfg)
    resumen = {"sesion": a.sesion, "robot": a.robot, "barridos": len(scans), "amcl": len(amcl),
               "desfase_recepcion_menos_sello_s": desfase, "episodios": []}
    if a.viajes:
        off = desfase or 0.0
        for v in (json.loads(l) for l in open(a.viajes) if l.strip()):
            ini, fin = v["inicio"] - off, v["fin"] - off
            sub = [f for f in filas if ini <= f["t"] <= fin]
            sentido = 1 if v["destino"] == "B" else -1
            resumen["episodios"].append(dict(episodio(sub, cfg, a.sesion, v["id"], a.robot, sentido, a.salida),
                                             destino=v["destino"], resultado_registrado=v.get("resultado")))
    else:
        sentido = sentido_de(filas, cfg["puerta"])
        resumen["episodios"].append(episodio(filas, cfg, a.sesion, a.sesion, a.robot, sentido, a.salida))
    json.dump(resumen, open(os.path.join(a.salida, f"{a.sesion}_resumen.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(resumen, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
