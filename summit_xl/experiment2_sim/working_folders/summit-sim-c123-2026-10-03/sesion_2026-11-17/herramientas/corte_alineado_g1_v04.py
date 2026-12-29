#!/usr/bin/env python3
"""Corte en el punto alineado del G1, sacado DESPUES de la travesia (v0.1, 11-nov-2026).

La pila comun ya graba cada travesia entera en dataset/<fecha>_ours_<X>.json: una muestra por tic del lazo
(pose, fase, orden enviada, indicadores de percepcion), instantaneas del laser con su pose, y telemetria.
Este guion NO toca la pila ni el robot: lee ese fichero, localiza el momento en que la rutina de puerta da
por alineado al robot (ultimo tic de fase ENG-AL. antes de empezar a cruzar) y escribe un registro del corte
con su manifiesto.

Es una RECONSTRUCCION a partir de la grabacion continua, no una congelacion en vivo: se declara en el manifiesto.
No clasifica nada. Los campos role/authority que la pila escribe en cada muestra son del resolutor anterior y
NO se copian al corte.

v0.4 (17-nov-2026). Renxi, «Experiment 2 Context»: «A frozen record is valid only when: the robot was stationary at
the intended decision point». Con G1_DOOR_HOLD_S la pila se queda parada tras alinear y escribe el evento door_frozen
(fase ENG-ALF). Si la travesia lleva ese evento, el corte se toma AHI y se comprueba la parada con las muestras de la
ventana; si no lo lleva, se hace lo de v0.3 (ultimo tic ENG-AL.) y el manifiesto lo declara como «sin parada».
--exige-parada convierte la falta de parada en fallo.

  corte_alineado_g1.py RUN.json --salida DIR [--contexto g1_physical] [--par A_a_B_nominal] [--max-edad-s S] [--exige-parada]
  corte_alineado_g1.py --lote DIR_DE_CORTES --intentadas N
"""
import argparse, hashlib, json, math, os, sys, time

VERSION = "corte_alineado_g1 v0.4"
FASES_PARADA = ("ENG-AL.", "ENG-ALH", "ENG-ALF")
# Campos de la muestra que se conservan: pose, orden, y los indicadores de validez de la percepcion.
CAMPOS_POSE = ["t", "x", "y", "yaw", "spd", "phase", "cmd", "sent", "phase_sent"]
CAMPOS_PERC = ["scan_fresh", "loc_conf", "loc_match", "reloc_rate10s", "laser_noise", "laser_trust", "filt_rej",
               "scan_churn", "cov_def", "cov_blind", "cov_n", "nobs", "n_hard", "luma", "illum", "illum_b", "perc_n",
               "c0", "c0_hard", "clearL_m", "clearR_m", "door_contra", "bat"]
NO_COPIAR = ["role", "role_crudo", "role_reason", "authority"]


def sha(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def busca_alineado(S):
    """Indices del ultimo tic ENG-AL. de cada tramo de alineacion que acaba en cruce (fase siguiente ENG-*)."""
    cortes = []
    for i, s in enumerate(S[:-1]):
        if str(s.get("phase")) == "ENG-AL." and str(S[i + 1].get("phase")) != "ENG-AL.":
            sig = str(S[i + 1].get("phase"))
            cortes.append((i, sig))
    return cortes


def indice_congelado(S, t_fz):
    """Tic de fase ENG-ALF mas cercano al evento door_frozen; si no hay, el ultimo tic con t <= t_fz."""
    c = [i for i, s in enumerate(S) if str(s.get("phase")) == "ENG-ALF" and abs(s["t"] - t_fz) <= 1.0]
    if c:
        return min(c, key=lambda i: abs(S[i]["t"] - t_fz)), True
    c = [i for i, s in enumerate(S) if s["t"] <= t_fz]
    return (c[-1] if c else None), False


def comprueba_parada(S, i, quieto_s):
    """Lo que dicen las MUESTRAS de la ventana de parada (no lo que dijo la pila): orden cero y movimiento aparente."""
    t_al = S[i]["t"]
    V = [k for k in range(i + 1) if S[k]["t"] >= t_al - quieto_s - 1e-6]
    ceros = all(all(abs(float(v)) < 1e-9 for v in (S[k].get("cmd") or [1])) for k in V)
    vmax = wmax = 0.0
    for k in V[1:]:
        dt = S[k]["t"] - S[k - 1]["t"]
        if dt > 1e-3:
            vmax = max(vmax, math.hypot(S[k]["x"] - S[k - 1]["x"], S[k]["y"] - S[k - 1]["y"]) / dt)
            wmax = max(wmax, abs((S[k]["yaw"] - S[k - 1]["yaw"] + 180.0) % 360.0 - 180.0) / dt)
    return {"ventana_s": round(t_al - S[V[0]]["t"], 3) if V else 0.0, "tics": len(V),
            "orden_cero_en_toda_la_ventana": ceros, "v_max_m_s": round(vmax, 3), "giro_max_deg_s": round(wmax, 1)}


def uno(a):
    d = json.load(open(a.run))
    S, L, T = d.get("samples", []), d.get("laser_snapshots", []), d.get("telemetry", [])
    ev = d.get("events", [])
    base = os.path.basename(a.run)[:-5]
    fallos, avisos = [], []
    congelados = [e for e in ev if e.get("kind") == "door_frozen"]
    parada = None
    if congelados:
        e0 = congelados[0]
        i_fz, exacto = indice_congelado(S, e0["t"])
        if i_fz is None:
            buenos = []
            fallos.append("parada_sin_muestra: hay door_frozen pero ninguna muestra anterior a ese instante")
        else:
            buenos = [(i_fz, str(S[i_fz + 1].get("phase")) if i_fz + 1 < len(S) else "")]
            parada = {"evento": e0, "tic_de_fase_ENG_ALF": exacto}
            if not exacto:
                avisos.append("parada_sin_tic_ENG-ALF: se usa la ultima muestra anterior al evento door_frozen")
            if len(congelados) > 1:
                avisos.append(f"{len(congelados)} paradas congeladas en la travesia; se toma la primera")
    else:
        cortes = busca_alineado(S)
        # alineaciones que de verdad siguen a cruzar: la fase siguiente es de la rutina de puerta
        buenos = [c for c in cortes if c[1].startswith("ENG") and not c[1].startswith("ENG-AL")]
        if not buenos:
            fallos.append("sin_alineacion: la travesia no tiene un tramo ENG-AL. seguido de cruce")
        if len(buenos) > 1:
            avisos.append(f"{len(buenos)} alineaciones seguidas de cruce; se toma la primera")
        if a.exige_parada:
            fallos.append("sin_parada: la travesia no lleva door_frozen (pila sin G1_DOOR_HOLD_S) y se pidio --exige-parada")
    man = {"herramienta": VERSION, "escrito_pared_s": round(time.time(), 3),
           "ContextID": a.contexto, "PairID": a.par, "TraversalID": d.get("arm") or base,
           "CutID": f"{base}_alineado", "fuente": {"run": os.path.basename(a.run), "sha256": sha(a.run),
                                                  "schema": d.get("schema"), "env": d.get("env"),
                                                  "started": d.get("started"), "git": d.get("git"),
                                                  "destino": d.get("label"), "resultado_travesia": d.get("result")},
           "tipo_de_corte": "reconstruido de la grabacion continua de la travesia; no congelado en vivo"}
    reg = None
    if buenos:
        i, sig = buenos[0]
        s = S[i]
        t_al = s["t"]
        ini = i
        fases_quieto = FASES_PARADA if parada else ("ENG-AL.",)
        while ini > 0 and str(S[ini - 1].get("phase")) in fases_quieto:
            ini -= 1
        prev = [l for l in L if l["t"] <= t_al]
        las = prev[-1] if prev else None
        tel = [x for x in T if x["t"] <= t_al]
        tel = tel[-1] if tel else None
        if las is None:
            fallos.append("sin_laser: ninguna instantanea del laser anterior al punto alineado")
        orden_cero = all(abs(float(v)) < 1e-9 for v in (s.get("cmd") or [1]))
        if not orden_cero:
            fallos.append("orden_no_nula: en el tic alineado la orden enviada no era cero")
        if parada:
            parada["comprobacion_con_las_muestras"] = cp = comprueba_parada(S, i, float(parada["evento"].get("quieto_s") or 0.0))
            if cp["tics"] < 2:
                fallos.append("parada_sin_ventana: menos de dos muestras en la ventana de parada")
            if not cp["orden_cero_en_toda_la_ventana"]:
                fallos.append("orden_no_nula_en_la_parada: alguna muestra de la ventana de parada lleva orden distinta de cero")
            uv, uy = parada["evento"].get("umbral_v"), parada["evento"].get("umbral_yr")
            if uv is not None and cp["v_max_m_s"] > float(uv) + 0.02:
                avisos.append(f"parada_movil: las muestras dan {cp['v_max_m_s']} m/s en la ventana, por encima del umbral {uv} de la pila")
            if uy is not None and cp["giro_max_deg_s"] > float(uy) + 1.0:
                avisos.append(f"parada_girando: las muestras dan {cp['giro_max_deg_s']} deg/s en la ventana, por encima del umbral {uy} de la pila")
        # v0.3 (11-nov, cambiado DESPUES de ver el primer corte real, DEV_r01): en la pila `fresh` significa
        # "este tic recibio un barrido NUEVO" (g1_goto.py: scan_fresh = reloc_cells.fresh, deduplicacion), no
        # "el barrido es valido". En el robot real el laser llega mas despacio que el lazo y parte de los tics
        # repiten barrido. Deja de ser fallo y se guarda como indicador.
        if las is not None and las.get("fresh") is False:
            avisos.append("barrido_repetido: la instantanea del laser usada repite el barrido del tic anterior")
        if s.get("scan_fresh") is False:
            avisos.append("barrido_repetido en el tic alineado")
        edad = round(t_al - las["t"], 3) if las else None
        if a.max_edad_s is not None and edad is not None and edad > a.max_edad_s:
            fallos.append(f"laser_viejo: {edad} s > {a.max_edad_s} s")
        reg = {"t_aligned": t_al, "t_freeze": t_al,
               "alineacion": {"tics_ENG_AL": i - ini + 1, "t_primer_tic": S[ini]["t"], "fase_siguiente": sig},
               "pose": {k: s.get(k) for k in CAMPOS_POSE if k in s},
               "validez_percepcion": {k: s.get(k) for k in CAMPOS_PERC if k in s},
               "laser": las, "telemetria": tel,
               "eventos_hasta_el_corte": [e for e in ev if e["t"] <= t_al + (0.5 if parada else 0.0)],
               "campos_no_copiados": NO_COPIAR}
        if parada:
            reg["parada"] = parada
        man.update({"t_aligned": t_al, "t_freeze": t_al,
                    "sellos_componentes": {"muestra_pose": t_al, "laser": las["t"] if las else None,
                                           "telemetria": tel["t"] if tel else None},
                    "frescura": {"edad_laser_s": edad, "edad_telemetria_s": round(t_al - tel["t"], 3) if tel else None,
                                 "umbral_edad_laser_s": a.max_edad_s,
                                 "nota": "sin umbral aplicado" if a.max_edad_s is None else "umbral dado por linea de ordenes"},
                    "robot_parado": {"orden_cero_en_el_corte": orden_cero, "velocidad_medida_m_s": s.get("spd"),
                                     "nota": "la velocidad es un indicador guardado; no se le aplica umbral"}})
        if parada:
            man["parada"] = parada
            man["tipo_de_corte"] = ("tomado en la parada del punto previo: la pila mantuvo orden cero hasta llevar el robot quieto y "
                                    "alineado el tiempo pedido y marco el instante con door_frozen; el registro se ensambla despues, "
                                    "a partir de la grabacion continua")
        else:
            man["tipo_de_corte"] += "; SIN PARADA: el robot no estaba detenido en el punto de decision (pila sin G1_DOOR_HOLD_S)"
    man["limites_conocidos"] = [
        ("el registro se ensambla despues de la travesia a partir de la grabacion; la pila marco el instante con el robot "
         "parado (door_frozen) pero no escribio un fichero aparte en ese momento") if parada else
        "reconstruido despues de la travesia a partir de la grabacion; ningun proceso congelo el estado en el momento",
        "tiempos relativos al inicio de la travesia (t); 'started' tiene resolucion de 1 s",
        "el laser es la instantanea de celdas en el marco del mapa que guarda la pila, no el barrido crudo ni la nube 3D",
        "sin arbol de transformadas, sin covarianza de localizacion; loc_conf y loc_match son los indicadores de la pila",
        "sin proyeccion DKP: el DKP del G1 para este concepto no esta definido",
        "sin imagen de camara asociada al corte",
        "el indicador fresh de la pila dice si el tic recibio un barrido nuevo; la edad real del barrido no se guarda",
        "no clasificado, no anotado; los campos role/authority de la pila no se copian",
    ]
    man["fallos"], man["avisos"] = fallos, avisos
    man["valido"] = (not fallos)
    os.makedirs(a.salida, exist_ok=True)
    if reg is not None:
        fr = os.path.join(a.salida, "registro_corte.json")
        json.dump(reg, open(fr, "w"), indent=1, ensure_ascii=False)
        man["hashes"] = {"registro_corte.json": sha(fr)}
    json.dump(man, open(os.path.join(a.salida, "MANIFIESTO_CORTE.json"), "w"), indent=1, ensure_ascii=False)
    print(f"{man['TraversalID']}: valido={man['valido']} t_aligned={man.get('t_aligned')} "
          f"edad_laser={man.get('frescura', {}).get('edad_laser_s')} parada={'si' if parada else 'no'} fallos={fallos} avisos={avisos}")
    return 0 if man["valido"] else 1


def lote(a):
    n_al = n_fr = n_ok = n_pa = 0
    for nom in sorted(os.listdir(a.lote)):
        f = os.path.join(a.lote, nom, "MANIFIESTO_CORTE.json")
        if not os.path.exists(f):
            continue
        m = json.load(open(f))
        al = m.get("t_aligned") is not None
        n_al += al
        n_fr += os.path.exists(os.path.join(a.lote, nom, "registro_corte.json"))
        n_ok += bool(m.get("valido"))
        n_pa += bool(m.get("parada"))
        print(f"  {nom}: alineado={al} valido={m.get('valido')} parada={'si' if m.get('parada') else 'no'} fallos={m.get('fallos')}")
    print(f"RECUENTO attempted={a.intentadas} aligned={n_al} frozen={n_fr} valid={n_ok} con_parada={n_pa} classified=0 annotated=0")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", nargs="?")
    p.add_argument("--salida")
    p.add_argument("--contexto", default="g1_physical")
    p.add_argument("--par", default="sin_declarar")
    p.add_argument("--max-edad-s", type=float, default=None)
    p.add_argument("--exige-parada", action="store_true")
    p.add_argument("--lote")
    p.add_argument("--intentadas", type=int, default=0)
    a = p.parse_args()
    if a.lote:
        lote(a); sys.exit(0)
    if not (a.run and a.salida):
        p.error("hace falta RUN.json y --salida")
    sys.exit(uno(a))
