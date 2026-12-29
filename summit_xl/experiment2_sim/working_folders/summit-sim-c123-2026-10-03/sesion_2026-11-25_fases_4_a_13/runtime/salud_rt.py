#!/usr/bin/env python3
"""Salud del banco por episodio del RUNTIME (lazo cerrado, fase 8) · 26-nov-2026. CIEGA al desenlace, como salud_rc.

Es salud_rc.salud de la recogida v2 (rv_guiones/salud_rc.py, sha 4cb0a12c…) con TRES cambios (cinco desde la RONDA 3) y nada más. salud_rc no se
toca: es de la recogida y la usan analiza_rc.py y valida_d4.py.

  1. «Setting pose» de AMCL esperados = 2 + runtime.n_recolocaciones. Cada colocación (ensayo.pon) manda una pose inicial
     a AMCL, también la que choca: medido en el humo P2 del 26-nov, 49 de 49 (0 colocaciones → 2, 1 → 3, 2 → 4).
     Con salud_rc todo episodio con colocación salía como «señal de sistema» (HUMO_RUNTIME §3.4).
  2. Si t0_pared es nulo (colocación fallida: B1 no volvió a arrancar) NO se lee la traza: no hay tramo de B1 después de
     la colocación, así que no hay hueco de verdad ni ritmo que medir. salud_rc se caía con TypeError (t0 − 0,05).
     La ventana de los registros de Nav2 va entonces de t_envio (el del tramo anterior) o, si no hay, de t_pared_ini, a
     t_fin_pared.
  3. runtime.sistema verdadero (el teletransporte de una colocación no llegó, §5.2 cat. 10) = señal de sistema. El
     supervisor ya lo marca así; salud_rc no lo miraba porque en la recogida no hay colocaciones.

RONDA 3 (26-nov, REVISION_FINALES §3.2): dos cambios más, para que C2 y C3 (las que colocan) se vigilen igual que B1 y C2.5:
  4. La ventana de los registros de Nav2 empieza en t_pared_ini del EPISODIO (lo escribe planta_ros.main al empezarlo),
     no en el t_envio del último tramo: así entran también los tramos de antes de una colocación y la propia colocación.
     Sin t_pared_ini (registros de antes), como antes: t_envio o t_fin_pared.
  5. «AMCL lejos» también tras cada colocación: runtime.colocaciones[].ini_err_amcl > 0,15 m (el mismo umbral que al
     empezar el episodio) es señal de sistema.

Devuelve además, por episodio, «cruza» (el episodio acabó en Cross), «n_recolocaciones» y «n_setting_pose_esperado»,
para que la guarda del lote (bucle_rt.py) sepa qué bancos tienen que tener ritmo medido: en un episodio que no cruza el
arnés no guarda las llegadas de /robot/cmd_vel_nav, así que su ritmo es None sin que el banco vaya mal.
«cruza» sale del resultado del supervisor, que es una acción de la política (Cross / Abort / Target), no del desenlace
del cruce: la guarda sigue sin ver choque, avance, holgura, estado de Nav2, etiqueta ni categoría.

RONDA 5 (26-nov, REVISION_RONDA4 §1.2, G-B): «sinc_debia» = el episodio pasó por el supervisor (trae «runtime»), así que
empezó con planta.arranca_cruce, que sincroniza el ruido (o apunta ok None con SINC=0). La guarda del lote (bucle_rt.py)
cuenta como sincronía fallida un sinc_ok False y, desde esta ronda, también un sinc_ok None en un episodio que debía
sincronizar. Antes un SINC=0 salía como None y no contaba.

RONDA 7 (26-nov, REVISION_RONDA6 §1.3, R3): la señal de sistema de cada episodio sale de rt/cat10.senal, el MISMO módulo
con el que analiza_runtime.py decide la etiqueta de cat. 10 (excluido ⇔ en excluidos_sistema.txt, y la regla tiene que
casar con lo apuntado). La regla no cambia de sentido ni de orden: el código de arriba se ha movido allí tal cual.

  import salud_rt; salud_rt.salud(dir_corridas, dir_log, trabajo)   (con rv_guiones en sys.path, como salud_rc)
"""
import json, os, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import salud_rc as SR
from rt import cat10 as C10   # noqa: E402  (RONDA 7: la regla única de cat. 10)

AV = SR.AV


def salud(dir_corridas, dir_log, trabajo):
    out = []
    ev = AV.lee_logs(os.path.join(dir_log, trabajo))
    for l in open(os.path.join(dir_corridas, trabajo + ".jsonl")):
        r = json.loads(l); rt = r.get("runtime") or {}
        x = C10.senal(r, ev, dir_corridas, trabajo, AV.LIT_SIS, SR.SIS_ESTADOS, SR.N_SETTING_POSE,
                      lambda: SR.setting_pose(dir_log, trabajo))
        s = dict(trial_id=r["trial_id"], infactible=x["infactible"], senal_sistema=x["senal"], hz_ctl=None, sinc_ok=None,
                 cruza=rt.get("resultado") == "Cross", n_recolocaciones=x["n_recolocaciones"],
                 n_setting_pose_esperado=x["n_setting_pose_esperado"])
        if x["temprano"]:
            out.append(s); continue
        tr, W = x["tr"], x["W"]
        s["n_setting_pose"] = x["n_setting_pose"]
        cn = (tr or {}).get("llegadas", {}).get("cmd_nav", [])
        dt = [cn[i + 1] - cn[i] for i in range(len(cn) - 1) if cn[i + 1] > cn[i]]
        s["hz_ctl"] = round(1.0 / statistics.median(dt), 2) if dt else None
        s["sinc_ok"] = (r.get("sinc") or {}).get("ok")
        s["sinc_debia"] = bool(rt)                                             # RONDA 5 (G-B)
        s["n_ritmo_perdido"] = sum(1 for e in W if "missed its desired rate" in e[2])
        lv = r.get("laser_v2") or {}
        s["laser_v2_ok"] = bool(lv.get("ok") and lv.get("sim2d_sha") == SR.SIM2D_B1 and lv.get("sesgo_rango_lista") == 0.0)
        out.append(s)
    return out
