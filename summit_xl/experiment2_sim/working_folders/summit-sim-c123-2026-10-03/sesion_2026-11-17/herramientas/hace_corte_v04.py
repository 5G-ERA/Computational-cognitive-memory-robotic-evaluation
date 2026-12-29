"""Convierte corte_alineado_g1 v0.3 en v0.4 (17-nov-2026): usa la marca door_frozen de la parada cuando existe."""
import sys
from pathlib import Path

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
t = src.read_text()


def rep(a, b):
    global t
    assert t.count(a) == 1, (t.count(a), a[:80])
    t = t.replace(a, b)


rep('''  corte_alineado_g1.py RUN.json --salida DIR [--contexto g1_physical] [--par A_a_B_nominal] [--max-edad-s S]
  corte_alineado_g1.py --lote DIR_DE_CORTES --intentadas N
"""
import argparse, hashlib, json, os, sys, time

VERSION = "corte_alineado_g1 v0.3"
''', '''v0.4 (17-nov-2026). Renxi, «Experiment 2 Context»: «A frozen record is valid only when: the robot was stationary at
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
''')

rep('''def uno(a):
''', '''def indice_congelado(S, t_fz):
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
''')

rep('''    cortes = busca_alineado(S)
    # alineaciones que de verdad siguen a cruzar: la fase siguiente es de la rutina de puerta
    buenos = [c for c in cortes if c[1].startswith("ENG") and not c[1].startswith("ENG-AL")]
    if not buenos:
        fallos.append("sin_alineacion: la travesia no tiene un tramo ENG-AL. seguido de cruce")
    if len(buenos) > 1:
        avisos.append(f"{len(buenos)} alineaciones seguidas de cruce; se toma la primera")
''', '''    congelados = [e for e in ev if e.get("kind") == "door_frozen"]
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
''')

rep('''        while ini > 0 and str(S[ini - 1].get("phase")) == "ENG-AL.":
            ini -= 1
''', '''        fases_quieto = FASES_PARADA if parada else ("ENG-AL.",)
        while ini > 0 and str(S[ini - 1].get("phase")) in fases_quieto:
            ini -= 1
''')

rep('''        if not orden_cero:
            fallos.append("orden_no_nula: en el tic alineado la orden enviada no era cero")
''', '''        if not orden_cero:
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
''')

rep('''               "eventos_hasta_el_corte": [e for e in ev if e["t"] <= t_al],
               "campos_no_copiados": NO_COPIAR}
''', '''               "eventos_hasta_el_corte": [e for e in ev if e["t"] <= t_al + (0.5 if parada else 0.0)],
               "campos_no_copiados": NO_COPIAR}
        if parada:
            reg["parada"] = parada
''')

rep('''                                     "nota": "la velocidad es un indicador guardado; no se le aplica umbral"}})
''', '''                                     "nota": "la velocidad es un indicador guardado; no se le aplica umbral"}})
        if parada:
            man["parada"] = parada
            man["tipo_de_corte"] = ("tomado en la parada del punto previo: la pila mantuvo orden cero hasta llevar el robot quieto y "
                                    "alineado el tiempo pedido y marco el instante con door_frozen; el registro se ensambla despues, "
                                    "a partir de la grabacion continua")
        else:
            man["tipo_de_corte"] += "; SIN PARADA: el robot no estaba detenido en el punto de decision (pila sin G1_DOOR_HOLD_S)"
''')

rep('''    man["limites_conocidos"] = [
        "reconstruido despues de la travesia a partir de la grabacion; ningun proceso congelo el estado en el momento",
''', '''    man["limites_conocidos"] = [
        ("el registro se ensambla despues de la travesia a partir de la grabacion; la pila marco el instante con el robot "
         "parado (door_frozen) pero no escribio un fichero aparte en ese momento") if parada else
        "reconstruido despues de la travesia a partir de la grabacion; ningun proceso congelo el estado en el momento",
''')

rep('''          f"edad_laser={man.get('frescura', {}).get('edad_laser_s')} fallos={fallos} avisos={avisos}")
''', '''          f"edad_laser={man.get('frescura', {}).get('edad_laser_s')} parada={'si' if parada else 'no'} fallos={fallos} avisos={avisos}")
''')

rep('''    n_al = n_fr = n_ok = 0
''', '''    n_al = n_fr = n_ok = n_pa = 0
''')
rep('''        n_ok += bool(m.get("valido"))
        print(f"  {nom}: alineado={al} valido={m.get('valido')} fallos={m.get('fallos')}")
    print(f"RECUENTO attempted={a.intentadas} aligned={n_al} frozen={n_fr} valid={n_ok} classified=0 annotated=0")
''', '''        n_ok += bool(m.get("valido"))
        n_pa += bool(m.get("parada"))
        print(f"  {nom}: alineado={al} valido={m.get('valido')} parada={'si' if m.get('parada') else 'no'} fallos={m.get('fallos')}")
    print(f"RECUENTO attempted={a.intentadas} aligned={n_al} frozen={n_fr} valid={n_ok} con_parada={n_pa} classified=0 annotated=0")
''')

rep('''    p.add_argument("--max-edad-s", type=float, default=None)
''', '''    p.add_argument("--max-edad-s", type=float, default=None)
    p.add_argument("--exige-parada", action="store_true")
''')

dst.write_text(t)
print("v0.4 escrita en", dst)
