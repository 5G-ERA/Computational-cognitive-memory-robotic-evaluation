#!/usr/bin/env python3
"""Fallo del SISTEMA (categoría 10): UNA sola regla para la guarda y para la etiqueta · RONDA 7, 26-nov-2026
(REVISION_RONDA6 §1.3, R3; runtime_humo/RONDA7.md).

De dónde sale (no se cambia de sentido, sólo se unifica):
  · protocolo de Renxi §5.2, categoría 10 «system failure»: fuera del denominador (excluded from policy training /
    evaluación), contado aparte (PLAN_RECOGIDA_FINAL P-3, P-6 y P-7; metricas.lazo);
  · la RECOGIDA (PLAN_RECOGIDA_FINAL §9, bucle_rc.py y analiza_rc.py): un ensayo con señal de sistema (salud_rc, ciega al
    desenlace) se repite UNA vez con la misma semilla; si la señal vuelve, queda en <destino>/excluidos_sistema.txt y sale
    como cat. 10 excluido. analiza_rc.py marca excluido lo de excluidos_sistema.txt (y lo que analiza_v3 ya excluye, que
    es un subconjunto: sus mismas señales en una ventana más corta);
  · el runtime (RUNTIME_LISTO §2 y §8.1): las mismas señales, con «Setting pose» = 2 + recolocaciones, las colocaciones y
    runtime.sistema (el teletransporte de una colocación no llegó) — salud_rt.py.

Antes de esta ronda la guarda (salud_rt) y la etiqueta (metricas.fila_lazo, con el «excluido» de analiza_v3 o
runtime.sistema) excluían por reglas DISTINTAS, y nadie leía excluidos_sistema.txt: un episodio que la guarda echaba por
sistema y que abortaba entraba como aborto de la política. Ahora:
  1. senal(...) es la señal de sistema de un episodio, CIEGA al desenlace. La usa salud_rt.salud (la guarda del lote,
     bucle_rt.py) y, a través de salud_rt.salud, analiza_runtime.py al etiquetar. Es exactamente la de salud_rt hasta la
     ronda 6 (mismo orden, mismos umbrales): sólo se ha movido aquí.
  2. decide(...) es la etiqueta de cat. 10 de un TRABAJO (un ensayo): excluido ⇔ está en excluidos_sistema.txt de su
     destino, que el bucle escribe cuando la señal vuelve en la repetición. Y se comprueba que la regla casa:
       · la regla da señal y el trabajo NO está apuntado → PARA («excluido sin marcar»);
       · está apuntado y la regla no da señal → PARA, salvo una señal FORZADA de prueba («PRUEBA (forzada)», sólo con un
         acta de prueba y --es-prueba);
       · analiza_v3 dice cat. 10 o runtime.sistema y la regla no da señal → PARA (no debería pasar: sus señales son un
         subconjunto de las de la regla).
Python de la biblioteca estándar: lo importa también la batería sin rv_guiones.
"""
import json, os

FORZADA = "PRUEBA (forzada)"          # la señal que pone bucle_rt.py con --prueba-senal / --prueba-senal-doble (sólo prueba)
UMBRAL_AMCL = 0.15                    # m, como salud_rc («AMCL a > 0,15 m de la verdad al empezar»)
HUECO_MAX = 1.0                       # s, hueco en la verdad del simulador


class NoCasa(Exception):
    pass


def senal(r, ev, dir_corridas, trabajo, lit_sis, sis_estados, n_setting_pose_base, n_setting_pose):
    """Señal de sistema de UN episodio (r = su línea del .jsonl; ev = AV.lee_logs del trabajo), ciega al desenlace.
    Devuelve dict(senal = texto o None, temprano = salió antes de leer la traza, infactible, tr = la traza o None,
    W = los registros de Nav2 de la ventana o None, n_setting_pose, n_setting_pose_esperado, n_recolocaciones).
    n_setting_pose = el número de «Setting pose» del registro de AMCL del trabajo (salud_rc.setting_pose), o una función
    sin argumentos que lo da (sólo se llama si hace falta, como antes)."""
    est = r.get("estado"); rt = r.get("runtime") or {}
    nrec = int(rt.get("n_recolocaciones") or 0)
    o = dict(senal=None, temprano=False, infactible=est == "SALIDA_INFACTIBLE", tr=None, W=None, n_setting_pose=None,
             n_setting_pose_esperado=n_setting_pose_base + nrec, n_recolocaciones=nrec)
    if o["infactible"]:
        o["temprano"] = True; return o
    if est in sis_estados:
        o.update(senal="estado %s" % est, temprano=True); return o
    t0, tf = r.get("t0_pared"), r["t_fin_pared"]
    tr = hueco = None
    if t0 is not None:                                                     # sin tramo de B1, no se lee la traza
        tr = json.load(open(os.path.join(dir_corridas, trabajo + ".trazas", r["trial_id"] + ".json")))
        tv = [v[0] for v in tr["verdad"] if v[0] >= t0 - 0.05]
        hueco = max((tv[i + 1] - tv[i] for i in range(len(tv) - 1)), default=99.0)
    # desde el principio del episodio (t_pared_ini), no desde el envío del último tramo
    ini = r["t_pared_ini"] if r.get("t_pared_ini") is not None else (r["t_envio"] if r.get("t_envio") is not None else tf)
    W = [e for e in ev if e[0] is not None and ini - 0.2 <= e[0] <= tf + 0.2]
    sis = [e for e in W if any(x in e[2] for x in lit_sis)] + [e for e in ev if e[0] is None]
    s = None
    if sis:
        s = "registro: " + sis[0][2][:80]
    elif hueco is not None and hueco > HUECO_MAX:
        s = "hueco en la verdad %.2f s" % hueco
    elif (r.get("ini_err_amcl") or 0) > UMBRAL_AMCL:
        s = "AMCL lejos al empezar"
    elif any((c.get("ini_err_amcl") or 0) > UMBRAL_AMCL for c in rt.get("colocaciones") or []):
        s = "AMCL lejos tras colocar"
    elif rt.get("sistema"):
        s = "colocación: el teletransporte no llegó (sistema, cat. 10)"
    nsp = n_setting_pose() if callable(n_setting_pose) else n_setting_pose
    o["n_setting_pose"] = nsp
    if not s and nsp != o["n_setting_pose_esperado"]:
        s = "AMCL: %s «Setting pose» (se esperan %d = 2 + %d recolocaciones)" % (nsp, o["n_setting_pose_esperado"], nrec)
    o.update(senal=s, tr=tr, W=W)
    return o


def lee_excluidos(f):
    """excluidos_sistema.txt → {trabajo: motivo}. Línea «TRABAJO» (rondas ≤ 6) o «TRABAJO<tab>MOTIVO» (ronda 7)."""
    out = {}
    if os.path.exists(f):
        for l in open(f, errors="replace"):
            if l.strip():
                t, _, m = l.rstrip("\n").partition("\t")
                out[t.split()[0]] = m.strip() or None
    return out


def decide(trabajo, senales, apuntado, motivo_apuntado=None, admite_forzada=False, av_cat10=False, sistema=False):
    """La etiqueta de cat. 10 de UN trabajo. senales = las señales de la regla (senal()) de sus episodios, tal como están
    guardados; apuntado = está en excluidos_sistema.txt de su destino. Devuelve dict(excluido, motivo, regla); si la regla
    y lo apuntado no casan, NoCasa (analiza_runtime PARA)."""
    hay = [s for s in senales if s]
    if hay and not apuntado:
        raise NoCasa("%s: la regla de cat. 10 da señal (%s) y el trabajo no está en excluidos_sistema.txt: excluido sin marcar"
                     % (trabajo, hay[0][:80]))
    if apuntado and not hay:
        if (motivo_apuntado or "").startswith(FORZADA) and admite_forzada:
            return dict(excluido=True, motivo=motivo_apuntado, regla="señal FORZADA de prueba (bucle --prueba-senal-doble)")
        raise NoCasa("%s: está en excluidos_sistema.txt (%s) y la regla de cat. 10 no da señal sobre lo guardado: no casa"
                     % (trabajo, motivo_apuntado or "sin motivo"))
    if (av_cat10 or sistema) and not hay:
        raise NoCasa("%s: %s dice fallo de sistema y la regla única no da señal: no casa"
                     % (trabajo, "analiza_v3 (cat. 10)" if av_cat10 else "runtime.sistema"))
    if apuntado:
        return dict(excluido=True, motivo=motivo_apuntado or hay[0], regla="señal de sistema dos veces (guarda + repetición)")
    return dict(excluido=False, motivo=None, regla="sin señal de sistema")


def sin_senal():
    """Para las baterías sintéticas sin bancos: la decisión de un trabajo sin señal."""
    return dict(excluido=False, motivo=None, regla="sin señal de sistema")
