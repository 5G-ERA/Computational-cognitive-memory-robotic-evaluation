#!/usr/bin/env python3
"""Análisis B1 v3 (24-nov-2026). Copia de b1_v2/guiones/analiza_v2.py (sha f240e38d…9415) con UN cambio de criterio
(b1_v3/CRITERIOS_V3.md §2): la holgura mínima ≥ 1 cm se pide sólo en las poses del CRUCE (§1: alguna parte de la huella
entre la cara de entrada y_E = −4,090 y la de salida y_S = −4,440 del muro, medidas en el mundo, o entre que el frente
alcanza y_E y la parte de atrás sale por y_S). Lo demás no cambia. Añade campos informativos: holgura del cruce, de
antes y de detrás. `minimum_clearance` sigue siendo la de todo el recorrido (la de v2).

  HOLGURA_ZONA=cruce (por defecto) · etiqueta y cat. 6 con la holgura del cruce (criterio v3)
  HOLGURA_ZONA=todo                · etiqueta y cat. 6 con la de todo el recorrido (= v2; para la prueba de reproducción)

  python3 analiza_v3.py SALIDA.jsonl BANCO:TRABAJO [BANCO:TRABAJO ...]
     BANCO = carpeta del banco (con corridas/ y log/), TRABAJO = nombre del trabajo (corridas/TRABAJO.jsonl)
"""
import glob, json, math, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from huella_b1 import Mundo, a_puerta, s_min_huella, O, esquinas

Y_E, Y_S = -4.090, -4.440   # caras de entrada y salida del muro de la puerta (CRITERIOS_V3.md §1, bordes de celda)
ZONA = os.environ.get("HOLGURA_ZONA", "cruce")
assert ZONA in ("cruce", "todo"), ZONA


def zonas(P):
    """P: poses (x, y, yaw) en orden. Devuelve una etiqueta por pose: 'antes', 'cruce' o 'detras' (CRITERIOS_V3 §1)."""
    E = [esquinas(*p)[:, 1] for p in P]
    ymin = [float(e.min()) for e in E]; ymax = [float(e.max()) for e in E]
    banda = [ymin[i] <= Y_E and ymax[i] >= Y_S for i in range(len(P))]                     # (a)
    i_in = next((i for i in range(len(P)) if ymin[i] <= Y_E), None)
    if i_in is not None:                                                                    # (b)
        i_out = next((i for i in range(i_in + 1, len(P)) if ymax[i] < Y_S), len(P) - 1)
        for i in range(i_in, i_out + 1):
            banda[i] = True
    idx = [i for i, b in enumerate(banda) if b]
    if not idx:
        return ["antes"] * len(P)
    a, z = idx[0], idx[-1]
    return ["cruce" if banda[i] else ("antes" if i < a else "detras" if i > z else "cruce") for i in range(len(P))]

B_XY = (0.362, -6.076)
T_PASA, T_LLEGA, HOLG_MIN, LOC_MAX, OSC_MIN = 30.0, 45.0, 0.010, 0.10, 4
RX = re.compile(r"^\[(\w+)\] \[(\d+\.\d+)\] \[([^\]]+)\]: (.*)")
LIT_PLAN = ("failed to create plan", "failed to generate a valid path")
LIT_CTRL = ("No valid trajectories", "Controller patience exceeded")
LIT_PROG = "Failed to make progress"
LIT_SIS = ("Segmentation fault", "process has died", "terminate called",
           "Timed out while waiting for action server")   # añadido 15:19 (CRITERIOS.md, «Añadido durante la corrida»)
M = Mundo(os.environ.get('MUNDO_B1') or None)


def lee_logs(dirlog):
    ev = []
    for f in glob.glob(dirlog + "/*.log"):
        nodo = os.path.basename(f)[:-4]
        for l in open(f, errors="replace"):
            m = RX.match(l)
            if m:
                ev.append((float(m.group(2)), nodo, m.group(4)))
            elif any(s in l for s in LIT_SIS):
                ev.append((None, nodo, l.strip()))
    ev.sort(key=lambda e: (e[0] is None, e[0] or 0))
    return ev


def interpola(V, sub=4):
    """V: filas [t, x, y, yaw, choque]. Devuelve poses interpoladas (sub subpasos entre muestras)."""
    out = []
    for i in range(len(V) - 1):
        a, b = V[i], V[i + 1]
        dyaw = (b[3] - a[3] + 180) % 360 - 180
        for k in range(sub):
            u = k / sub; out.append((a[1] + u * (b[1] - a[1]), a[2] + u * (b[2] - a[2]), a[3] + u * dyaw))
    if V:
        out.append(tuple(V[-1][1:4]))
    return out


def oscilaciones(cmd):
    n = 0; sw = sv = 0
    for _, v, w in cmd:
        if abs(w) >= 0.10:
            s = 1 if w > 0 else -1
            if sw and s != sw:
                n += 1
            sw = s
        if abs(v) >= 0.02:
            s = 1 if v > 0 else -1
            if sv and s != sv:
                n += 1
            sv = s
    return n


def analiza(banco, trabajo, ev_cache={}):
    C = os.path.join(banco, "corridas"); salida = []
    if (banco, trabajo) not in ev_cache:
        ev_cache[(banco, trabajo)] = lee_logs(os.path.join(banco, "log", trabajo))
    ev = ev_cache[(banco, trabajo)]
    sis_sin_hora = [e for e in ev if e[0] is None]
    for l in open(os.path.join(C, trabajo + ".jsonl")):
        r = json.loads(l); s = r["sorteo"]
        rec = dict(trial_id=r["trial_id"], B1_version=r["B1_version"], config=r["config"], fase=s.get("fase"),
                   random_seed=s["semilla"], ruido=dict(err_d=s["err_d"], err_l=s["err_l"], err_th=s["err_th"], latencia_s=s["latencia_s"],
                                                       k_v=s["k_v"], k_w=s["k_w"], retardo_s=s["retardo_s"], semilla_sim=s["semilla_sim"]),
                   door_width=0.725, door_position=[O[0], O[1]], door_orientation=-90.0, door_nota="puerta fija del mundo; no se varía en la fase 1",
                   commanded_position_values=dict(d=s["d"], l=s["l"], th=s["th"]),
                   achieved_ground_truth_values=None, robot_estimated_position_values=None, localisation_covariance=None,
                   left_clearance=None, right_clearance=None, approach_velocity=None, angular_velocity=None,
                   classification_timestamp=None, success_label=None, failure_category=None, crossing_time=None,
                   minimum_clearance=None, path_length=None, recovery_count=None, replanning_count=None, oscillation_count=None,
                   system_failure_flag=False, estado=r.get("estado"), banco=os.path.basename(banco), trabajo=trabajo)
        if r.get("ini_verdad"):
            dv, lv, tv = r["ini_verdad"]; rec["achieved_ground_truth_values"] = dict(d=dv, l=lv, th=tv)
        est = r.get("estado")
        if est in ("SALIDA_INFACTIBLE",):
            rec.update(failure_category="salida_infactible", excluido=True); salida.append(rec); continue
        if est in ("SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO") or est is None:
            rec.update(failure_category=10, system_failure_flag=True, excluido=True, motivo_sistema=est); salida.append(rec); continue
        tr = json.load(open(os.path.join(C, trabajo + ".trazas", r["trial_id"] + ".json")))
        V = [v for v in tr["verdad"] if v[0] >= r["t0_pared"] - 0.05]
        t0, tf = r["t0_pared"], r["t_fin_pared"]
        # verdad: paso de la huella, avance del centro, choque, holgura
        t_pasa = None; s_max = -9.0; choque = est == "CHOQUE" or any(v[4] for v in V); largo = 0.0
        for i, v in enumerate(V):
            s_c = -(v[2] - O[1]); s_max = max(s_max, s_c)
            if t_pasa is None and s_min_huella(v[1], v[2], v[3]) >= 0.30:
                t_pasa = round(v[0] - t0, 2)
            if i:
                largo += math.hypot(v[1] - V[i - 1][1], v[2] - V[i - 1][2])
        P = interpola(V); H = [M.holgura(*p) for p in P]; Z = zonas(P)
        holg_todo = min(H, default=9.0)                                                      # = v2
        hz = {z: min((h for h, zz in zip(H, Z) if zz == z), default=None) for z in ("antes", "cruce", "detras")}
        holg = holg_todo if ZONA == "todo" else hz["cruce"]                                  # la que decide (None = sin cruce)
        bajo = holg is not None and holg < HOLG_MIN
        huecos = max((V[i + 1][0] - V[i][0] for i in range(len(V) - 1)), default=99.0)
        # error de localización: TF que usa Nav2 frente a la verdad más cercana en el tiempo
        TV = np.array([v[:3] for v in V]) if V else np.zeros((0, 3)); eloc = 0.0
        for t, x, y, _ in tr["tf"]:
            if len(TV) and t0 <= t <= tf:
                j = int(np.argmin(np.abs(TV[:, 0] - t)))
                if abs(TV[j, 0] - t) < 0.1:
                    eloc = max(eloc, math.hypot(x - TV[j, 1], y - TV[j, 2]))
        cmd = [c for c in tr["cmd"] if r["t_envio"] <= c[0] <= tf]
        osc = oscilaciones(cmd); planes = [p for p in tr["planes"] if r["t_envio"] <= p <= tf]
        fin = r["fin_verdad"]; d_B = math.hypot(fin[0] - B_XY[0], fin[1] - B_XY[1])
        llega = est == "SUCCEEDED" and r["t_s"] <= T_LLEGA and d_B <= 0.30
        # registros de Nav2 en la ventana
        W = [e for e in ev if e[0] is not None and r["t_envio"] - 0.2 <= e[0] <= tf + 0.2]
        sis = [e for e in W if any(x in e[2] for x in LIT_SIS)]
        errores = [e for e in W if any(x in e[2] for x in LIT_PLAN + LIT_CTRL) or LIT_PROG in e[2]]
        ultimo = errores[-1][2] if errores else ""
        c = r.get("clasificacion")
        rec.update(robot_estimated_position_values=dict(zip("dlt", c["estimada"])) if c else None,
                   verdad_en_clasificacion=dict(zip("dlt", c["verdad"])) if c and c.get("verdad") else None,
                   localisation_covariance=c["cov_amcl"] if c else r.get("ini_cov"), covarianza_nota="[xx, xy, yy, yaw-yaw] de /robot/amcl_pose",
                   approach_velocity=c["v_odom"] if c else None, angular_velocity=c["w_odom"] if c else None,
                   classification_timestamp=c["t_pared"] if c else None, classification_t_rel=c["t_rel"] if c else None,
                   crossing_time=t_pasa, minimum_clearance=round(holg_todo, 4), path_length=round(largo, 3),
                   holgura_cruce=None if hz["cruce"] is None else round(hz["cruce"], 4),
                   holgura_antes=None if hz["antes"] is None else round(hz["antes"], 4),
                   holgura_detras=None if hz["detras"] is None else round(hz["detras"], 4),
                   holgura_zona=ZONA, caras_puerta=[Y_E, Y_S],
                   recovery_count=r.get("recuperaciones"), replanning_count=max(0, len(planes) - 1), oscillation_count=osc,
                   choque=choque, s_max=round(s_max, 3), huella_pasada=t_pasa is not None, llega_B=llega, dist_fin_B=round(d_B, 3),
                   t_nav=r["t_s"], err_loc_max=round(eloc, 4), err_amcl_ini=r.get("ini_err_amcl"), plan_previo=r.get("plan"),
                   plan_largo=r.get("plan_largo"), ultimo_error_nav2=ultimo[:120], hueco_verdad_max=round(huecos, 2),
                   n_ritmo_perdido=sum(1 for e in W if "missed its desired rate" in e[2]))
        exito = (t_pasa is not None and t_pasa <= T_PASA) and llega and not choque and not bajo
        rec["success_label"] = bool(exito)
        if exito:
            rec["failure_category"] = None
        elif sis or huecos > 1.0 or (r.get("ini_err_amcl") or 0) > 0.15:
            rec.update(failure_category=10, system_failure_flag=True, excluido=True,
                       motivo_sistema=sis[0][2][:90] if sis else ("hueco en la verdad" if huecos > 1.0 else "AMCL lejos al empezar"))
        elif choque:
            rec["failure_category"] = 7
        elif eloc > LOC_MAX:
            rec["failure_category"] = 9
        elif bajo:
            rec["failure_category"] = 6
        elif r.get("plan") not in ("SUCCEEDED",) or any(x in ultimo for x in LIT_PLAN):
            rec["failure_category"] = 1
        elif est == "ABORTED" and any(x in ultimo for x in LIT_CTRL):
            rec["failure_category"] = 2
        elif osc >= OSC_MIN:
            rec["failure_category"] = 5
        elif s_max < 0:
            rec["failure_category"] = 3
        elif s_max >= 0:
            rec["failure_category"] = 8
        else:
            rec["failure_category"] = "sin_categoria"
        rec.setdefault("excluido", False)
        salida.append(rec)
    return salida


if __name__ == "__main__":
    out = sys.argv[1]; todos = []
    for arg in sys.argv[2:]:
        banco, trabajo = arg.split(":")
        todos += analiza(banco, trabajo)
    with open(out, "w") as f:
        for r in todos:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("escrito %s · %d registros" % (out, len(todos)))
