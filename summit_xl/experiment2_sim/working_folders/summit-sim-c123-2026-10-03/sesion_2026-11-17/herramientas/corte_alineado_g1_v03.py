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

  corte_alineado_g1.py RUN.json --salida DIR [--contexto g1_physical] [--par A_a_B_nominal] [--max-edad-s S]
  corte_alineado_g1.py --lote DIR_DE_CORTES --intentadas N
"""
import argparse, hashlib, json, os, sys, time

VERSION = "corte_alineado_g1 v0.3"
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


def uno(a):
    d = json.load(open(a.run))
    S, L, T = d.get("samples", []), d.get("laser_snapshots", []), d.get("telemetry", [])
    ev = d.get("events", [])
    base = os.path.basename(a.run)[:-5]
    fallos, avisos = [], []
    cortes = busca_alineado(S)
    # alineaciones que de verdad siguen a cruzar: la fase siguiente es de la rutina de puerta
    buenos = [c for c in cortes if c[1].startswith("ENG") and not c[1].startswith("ENG-AL")]
    if not buenos:
        fallos.append("sin_alineacion: la travesia no tiene un tramo ENG-AL. seguido de cruce")
    if len(buenos) > 1:
        avisos.append(f"{len(buenos)} alineaciones seguidas de cruce; se toma la primera")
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
        while ini > 0 and str(S[ini - 1].get("phase")) == "ENG-AL.":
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
               "eventos_hasta_el_corte": [e for e in ev if e["t"] <= t_al],
               "campos_no_copiados": NO_COPIAR}
        man.update({"t_aligned": t_al, "t_freeze": t_al,
                    "sellos_componentes": {"muestra_pose": t_al, "laser": las["t"] if las else None,
                                           "telemetria": tel["t"] if tel else None},
                    "frescura": {"edad_laser_s": edad, "edad_telemetria_s": round(t_al - tel["t"], 3) if tel else None,
                                 "umbral_edad_laser_s": a.max_edad_s,
                                 "nota": "sin umbral aplicado" if a.max_edad_s is None else "umbral dado por linea de ordenes"},
                    "robot_parado": {"orden_cero_en_el_corte": orden_cero, "velocidad_medida_m_s": s.get("spd"),
                                     "nota": "la velocidad es un indicador guardado; no se le aplica umbral"}})
    man["limites_conocidos"] = [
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
          f"edad_laser={man.get('frescura', {}).get('edad_laser_s')} fallos={fallos} avisos={avisos}")
    return 0 if man["valido"] else 1


def lote(a):
    n_al = n_fr = n_ok = 0
    for nom in sorted(os.listdir(a.lote)):
        f = os.path.join(a.lote, nom, "MANIFIESTO_CORTE.json")
        if not os.path.exists(f):
            continue
        m = json.load(open(f))
        al = m.get("t_aligned") is not None
        n_al += al
        n_fr += os.path.exists(os.path.join(a.lote, nom, "registro_corte.json"))
        n_ok += bool(m.get("valido"))
        print(f"  {nom}: alineado={al} valido={m.get('valido')} fallos={m.get('fallos')}")
    print(f"RECUENTO attempted={a.intentadas} aligned={n_al} frozen={n_fr} valid={n_ok} classified=0 annotated=0")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("run", nargs="?")
    p.add_argument("--salida")
    p.add_argument("--contexto", default="g1_physical")
    p.add_argument("--par", default="sin_declarar")
    p.add_argument("--max-edad-s", type=float, default=None)
    p.add_argument("--lote")
    p.add_argument("--intentadas", type=int, default=0)
    a = p.parse_args()
    if a.lote:
        lote(a); sys.exit(0)
    if not (a.run and a.salida):
        p.error("hace falta RUN.json y --salida")
    sys.exit(uno(a))
