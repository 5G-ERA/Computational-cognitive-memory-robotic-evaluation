#!/usr/bin/env python3
"""Análisis INDEPENDIENTE de una celda de la verificación (24-nov-2026). No usa nada de celda.py: parte del registro
de verdad_ver.py (pose verdadera del simulador a 25 Hz, choques, estados de la acción) y del MUNDO (el PNG contra el
que choca el simulador), y recalcula todo: los dos criterios de éxito, tiempos, choques y holguras.

  Criterio del ARNÉS (celda.py):  al terminar, centro >= 0,40 m pasado el plano del guion (centro 1,779 -4,217, eje
                                  -96,6 grados), y sin choque.
  Criterio del BORRADOR (5.1):    la huella ENTERA (0,722 x 0,613, sin padding) 0,30 m pasada el umbral, en 30 s desde
                                  que se manda el objetivo, y sin choque. Umbral = centro del muro de la puerta, y -4,275
                                  (el plano con el que se definen las poses de salida). Las cuatro esquinas con y <= -4,575.
  Holgura: distancia de la huella sin padding a las celdas ocupadas del mundo (9 puntos por celda de 25 mm). «jamba
           izq/der»: sólo celdas del muro de la puerta (y de -4,45 a -4,175) a un lado y otro de x 1,725.

  python3 analiza_ver.py NOMBRE [--json salida.json]
"""
import sys, json, math, os, re
import numpy as np, yaml
from PIL import Image

B = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(B, "corridas")
HX, HY = 0.361, 0.3065
PLANO_Y, CX_PEDIDO, CX_MUNDO = -4.275, 1.7375, 1.725
P_C = (1.779, -4.217); EJE = math.radians(-96.6)
ESQ = np.array([(HX, HY), (HX, -HY), (-HX, HY), (-HX, -HY)])
EST = {1: "ACEPTADO", 2: "EJECUTANDO", 3: "CANCELANDO", 4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}


def sp(x, y):
    return (x - P_C[0]) * math.cos(EJE) + (y - P_C[1]) * math.sin(EJE)


def mundo(f):
    y = yaml.safe_load(open(f)); img = np.array(Image.open(os.path.join(os.path.dirname(f), y["image"])).convert("L"), dtype=np.float32)
    oc = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65)); res = float(y["resolution"]); ox, oy = float(y["origin"][0]), float(y["origin"][1])
    ii, jj = np.nonzero(oc); p = []
    for a in (0.0, 0.5, 1.0):
        for b in (0.0, 0.5, 1.0):
            p.append(np.stack([ox + (jj + a) * res, oy + (ii + b) * res], 1))
    P = np.concatenate(p); P = P[(P[:, 0] > 0.3) & (P[:, 0] < 3.2) & (P[:, 1] > -7.0) & (P[:, 1] < -2.4)]
    return P


def dist(P, x, y, yaw):
    th = math.radians(yaw); dx = P[:, 0] - x; dy = P[:, 1] - y
    xr = dx * math.cos(th) + dy * math.sin(th); yr = -dx * math.sin(th) + dy * math.cos(th)
    return np.hypot(np.maximum(np.abs(xr) - HX, 0), np.maximum(np.abs(yr) - HY, 0))


def esquinas(x, y, yaw):
    th = math.radians(yaw); c, s = math.cos(th), math.sin(th)
    return np.stack([x + ESQ[:, 0] * c - ESQ[:, 1] * s, y + ESQ[:, 0] * s + ESQ[:, 1] * c], 1)


def mensajes(nombre):
    ev = []
    d = os.path.join(B, "log", nombre)
    for f in ("controller_server.log", "bt_navigator.log", "planner_server.log"):
        try:
            for l in open(os.path.join(d, f), errors="replace"):
                m = re.search(r"\[(\d{9,}\.\d+)\]", l)
                if m:
                    ev.append((float(m.group(1)), l))
        except OSError:
            pass
    return ev


def main():
    nombre = sys.argv[1]
    P = mundo(os.path.join(B, "mapa_fino", "mapa_25mm_vano.yaml"))
    jam = (P[:, 1] >= -4.45) & (P[:, 1] <= -4.175); PI = P[jam & (P[:, 0] < CX_MUNDO)]; PD = P[jam & (P[:, 0] > CX_MUNDO)]
    filas = [json.loads(l) for l in open(os.path.join(C, nombre + ".verdad.jsonl"))]
    try:
        arn = [json.loads(l) for l in open(os.path.join(C, nombre + ".jsonl"))]
    except OSError:
        arn = []
    arn = [a for a in arn if a.get("prueba") != "costmap"]      # las sondas del costmap no son objetivos de navegación
    ev = mensajes(nombre)
    metas = {}
    for f in filas:
        if f["k"] == "S":
            g = metas.setdefault(f["g"], {})
            if f["s"] in (1, 2) and "t0" not in g:
                g["t0"] = f["t"]
            if f["s"] in (4, 5, 6) and "t1" not in g:
                g["t1"] = f["t"]; g["estado"] = EST[f["s"]]
    metas = sorted((g for g in metas.values() if "t0" in g), key=lambda g: g["t0"])
    Pr = [f for f in filas if f["k"] == "P"]; Cr = [f for f in filas if f["k"] == "C"]
    tP = np.array([f["t"] for f in Pr]); sal = []
    for k, g in enumerate(metas):
        t0 = g["t0"]; t1 = g.get("t1", tP[-1]); i0, i1 = np.searchsorted(tP, t0), np.searchsorted(tP, t1 + 1.5)
        seg = Pr[i0:i1]
        if not seg:
            continue
        t = np.array([f["t"] for f in seg]) - t0; xy = np.array([f["p"] for f in seg])
        s = np.array([sp(a, b) for a, b, _ in xy])
        av = np.array([(PLANO_Y - esquinas(*p)[:, 1]).min() for p in xy])          # avance de la esquina más retrasada
        ymin = np.array([esquinas(*p)[:, 1].min() for p in xy]); ymax = np.array([esquinas(*p)[:, 1].max() for p in xy])
        d_todo = np.array([dist(P, *p).min() for p in xy]); en_vano = (ymin <= -4.175) & (ymax >= -4.45)
        di = np.array([dist(PI, *p).min() if e else np.nan for p, e in zip(xy, en_vano)])
        dd = np.array([dist(PD, *p).min() if e else np.nan for p, e in zip(xy, en_vano)])
        ch = [c for c in Cr if t0 - 0.3 <= c["t"] <= t1 + 2.0]
        r = dict(n=k + 1, estado_accion=g.get("estado", "SIN_FIN"), dur_accion=round(t1 - t0, 1),
                 ini=[round(v, 3) for v in xy[0]], fin=[round(v, 3) for v in xy[-1]], sp_ini=round(float(s[0]), 3),
                 sp_fin=round(float(s[-1]), 3), sp_max=round(float(s.max()), 3), avance_huella_fin=round(float(av[-1]), 3),
                 avance_huella_max=round(float(av.max()), 3), camino=round(float(np.hypot(np.diff(xy[:, 0]), np.diff(xy[:, 1])).sum()), 3))
        r["choque_sim"] = bool(ch)
        if ch:
            p = ch[0]["p"]; r["choque_t"] = round(ch[0]["t"] - t0, 1); r["choque_pose"] = p; r["choque_sp"] = round(sp(p[0], p[1]), 3)
            dch = dist(P, *p); q = P[int(dch.argmin())]; r["choque_contra"] = [round(float(q[0]), 3), round(float(q[1]), 3)]
        r["holg_min"] = round(float(d_todo.min()), 3); j = int(d_todo.argmin()); r["holg_min_pose"] = [round(v, 3) for v in xy[j]]
        q = P[int(dist(P, *xy[j]).argmin())]; r["holg_min_contra"] = [round(float(q[0]), 3), round(float(q[1]), 3)]
        r["toca_geom"] = bool(d_todo.min() < 0.001)
        r["holg_jamba_izq"] = None if np.all(np.isnan(di)) else round(float(np.nanmin(di)), 3)
        r["holg_jamba_der"] = None if np.all(np.isnan(dd)) else round(float(np.nanmin(dd)), 3)
        hs = [f["h"] for f in seg if f["h"] is not None]; r["holg_sim_min"] = round(min(hs), 3) if hs else None
        ih = np.flatnonzero(s >= 0.40); iR = np.flatnonzero(av >= 0.30); ip = np.flatnonzero(xy[:, 1] <= PLANO_Y)
        ie = np.flatnonzero(ymax <= -4.375)                                           # la huella entera fuera del muro
        r["t_arnes"] = round(float(t[ih[0]]), 1) if len(ih) else None; r["t_borrador"] = round(float(t[iR[0]]), 1) if len(iR) else None
        r["t_huella_fuera_del_muro"] = round(float(t[ie[0]]), 1) if len(ie) else None
        if len(ip):
            a = seg[int(ip[0])]; r["en_plano_x"] = round(float(xy[ip[0], 0]), 3); r["en_plano_yaw"] = round(float(xy[ip[0], 2]), 1)
            r["en_plano_t"] = round(float(t[ip[0]]), 1)
            if a.get("a"):
                r["amcl_menos_verdad_en_plano"] = [round(a["a"][0] - xy[ip[0], 0], 3), round(a["a"][1] - xy[ip[0], 1], 3)]
        tch = r.get("choque_t")
        r["cruza_arnes"] = bool(s[-1] >= 0.40 and not ch)
        r["cruza_borrador"] = bool(len(iR) and t[iR[0]] <= 30.0 and not ch)
        r["cruza_borrador_choque_posterior"] = bool(len(iR) and t[iR[0]] <= 30.0 and ch and tch > t[iR[0]])
        m = [l for (tt, l) in ev if t0 - 0.2 <= tt <= t1 + 0.5]
        r["msg"] = {c: sum(c in l for l in m) for c in ("Failed to make progress", "No valid trajectories out of", "Trajectory Hits Obstacle",
                                                         "Controller patience exceeded", "failed to create plan", "Goal succeeded", "Reached the goal")}
        r["msg"] = {a: b // (2 if a == "No valid trajectories out of" else 1) for a, b in r["msg"].items() if b}
        if k < len(arn):
            a = arn[k]; r["arnes"] = dict(inicio=a.get("inicio"), pedido=a.get("pedido"), estado=a.get("estado"), cruza=a.get("cruza"), sp_fin=a.get("sp_fin"),
                                          t_s=a.get("t_s"), holg_min=a.get("holg_min"), holg_min_vano=a.get("holg_min_vano"), plan=a.get("plan"),
                                          err_lat_vano=a.get("err_lat_vano"), err_tf_vano=a.get("err_tf_vano"), ini_amcl=a.get("ini_amcl"), prueba=a.get("prueba"), etq=a.get("etq"))
        sal.append(r)
    if "--json" in sys.argv:
        json.dump(sal, open(sys.argv[sys.argv.index("--json") + 1], "w"), ensure_ascii=False, indent=0)
    print("# %s · %d objetivos navigate_to_pose en el registro independiente · %d líneas del arnés" % (nombre, len(sal), len(arn)))
    print("# n etq   ini_x  ini_y | acción   dur | sp_fin av_fin | ARN BOR | t_arn t_bor | x_plano yaw | jamba izq/der  mín(todo) | choque | arnés dice | mensajes")
    for r in sal:
        a = r.get("arnes", {})
        print("%2d %-5s %6.3f %6.3f | %-9s %4.1f | %+5.2f %+5.2f |  %s   %s  | %5s %5s | %6s %5s | %5s %5s  %5.3f | %-18s | %-9s %-5s | %s"
              % (r["n"], a.get("inicio") or a.get("etq") or "?", r["ini"][0], r["ini"][1], r["estado_accion"], r["dur_accion"], r["sp_fin"], r["avance_huella_fin"],
                 "SI" if r["cruza_arnes"] else "no", "SI" if r["cruza_borrador"] else ("s*" if r["cruza_borrador_choque_posterior"] else "no"),
                 r["t_arnes"], r["t_borrador"], r.get("en_plano_x"), r.get("en_plano_yaw"), r["holg_jamba_izq"], r["holg_jamba_der"], r["holg_min"],
                 ("t %.1f sp %+.2f" % (r["choque_t"], r["choque_sp"])) if r["choque_sim"] else ("TOCA(geom)" if r["toca_geom"] else "—"),
                 a.get("estado"), a.get("cruza"), " · ".join("%d %s" % (v, c[:22]) for c, v in r["msg"].items())))


if __name__ == "__main__":
    main()
