#!/usr/bin/env python3
"""Salud del banco por ensayo, CIEGA al desenlace (25-nov-2026). La usan analiza_rc.py (datos abiertos) y valida_d4.py
(D4 sellado), así que la regla de repetición es la misma en todas las particiones y no depende de si el ensayo salió bien.

Señal de sistema (→ el ensayo se repite una vez con la misma semilla, PLAN_RECOGIDA §8):
  · estado del arnés de sistema: SIN_AJUSTE, SIN_TELE, SIN_SERVIDOR, RECHAZADO o sin estado
  · una línea de LIT_SIS de analiza_v3.py en los registros de Nav2 durante el ensayo
  · un hueco > 1,0 s en la verdad del simulador durante el ensayo
  · AMCL a > 0,15 m de la verdad al empezar (ini_err_amcl)
  · (versión FINAL, REVISION_PLAN recomendado 2) un número de «Setting pose» de AMCL distinto de 2 en el registro de
    amcl de ese arranque (el del arranque y el del arnés): otro número cambia la secuencia de AMCL respecto a los demás
    ensayos («puesto»). Ciego al desenlace: el arnés manda la pose inicial antes de mandar el objetivo.
Salud del banco (guarda por lote): mediana del ritmo de /robot/cmd_vel_nav (Hz) y sincronía del ruido (sinc.ok).
Láser V2 (26-nov-2026, Renxi I165): «laser_v2_ok» por ensayo = el registro trae laser_v2 con ok y el sha del simulador
del banco de B1 (sin sesgo común). Ciego al desenlace: lo escribe el arnés antes de saber nada del cruce. bucle_rc.py PARA
la recogida si algún ensayo lo trae falso.
No calcula ni devuelve nada del desenlace: ni choque, ni avance, ni holgura, ni estado de Nav2.
"""
import glob, json, os, statistics
import analiza_v3 as AV

SIS_ESTADOS = ("SIN_AJUSTE", "SIN_TELE", "SIN_SERVIDOR", "RECHAZADO", None)
N_SETTING_POSE = 2
SIM2D_B1 = "c894a18cb382857fb9ea962f1c9d5884ed759b45f56e3d1d9487a24aed2cccb2"


def setting_pose(dir_log, trabajo):
    fs = glob.glob(os.path.join(dir_log, trabajo, "amcl.log"))
    if not fs:
        return None
    return sum(1 for l in open(fs[0], errors="replace") if "Setting pose" in l)


def salud(dir_corridas, dir_log, trabajo):
    out = []
    ev = AV.lee_logs(os.path.join(dir_log, trabajo))
    for l in open(os.path.join(dir_corridas, trabajo + ".jsonl")):
        r = json.loads(l); est = r.get("estado")
        s = dict(trial_id=r["trial_id"], infactible=est == "SALIDA_INFACTIBLE", senal_sistema=None, hz_ctl=None, sinc_ok=None)
        if s["infactible"]:
            out.append(s); continue
        if est in SIS_ESTADOS:
            s["senal_sistema"] = "estado %s" % est; out.append(s); continue
        tr = json.load(open(os.path.join(dir_corridas, trabajo + ".trazas", r["trial_id"] + ".json")))
        t0, tf = r["t0_pared"], r["t_fin_pared"]
        tv = [v[0] for v in tr["verdad"] if v[0] >= t0 - 0.05]
        hueco = max((tv[i + 1] - tv[i] for i in range(len(tv) - 1)), default=99.0)
        W = [e for e in ev if e[0] is not None and r["t_envio"] - 0.2 <= e[0] <= tf + 0.2]
        sis = [e for e in W if any(x in e[2] for x in AV.LIT_SIS)] + [e for e in ev if e[0] is None]
        if sis:
            s["senal_sistema"] = "registro: " + sis[0][2][:80]
        elif hueco > 1.0:
            s["senal_sistema"] = "hueco en la verdad %.2f s" % hueco
        elif (r.get("ini_err_amcl") or 0) > 0.15:
            s["senal_sistema"] = "AMCL lejos al empezar"
        s["n_setting_pose"] = setting_pose(dir_log, trabajo)
        if not s["senal_sistema"] and s["n_setting_pose"] != N_SETTING_POSE:
            s["senal_sistema"] = "AMCL: %s «Setting pose» (se esperan %d)" % (s["n_setting_pose"], N_SETTING_POSE)
        cn = tr.get("llegadas", {}).get("cmd_nav", [])
        dt = [cn[i + 1] - cn[i] for i in range(len(cn) - 1) if cn[i + 1] > cn[i]]
        s["hz_ctl"] = round(1.0 / statistics.median(dt), 2) if dt else None
        s["sinc_ok"] = (r.get("sinc") or {}).get("ok")
        s["n_ritmo_perdido"] = sum(1 for e in W if "missed its desired rate" in e[2])
        lv = r.get("laser_v2") or {}
        s["laser_v2_ok"] = bool(lv.get("ok") and lv.get("sim2d_sha") == SIM2D_B1 and lv.get("sesgo_rango_lista") == 0.0)
        out.append(s)
    return out
