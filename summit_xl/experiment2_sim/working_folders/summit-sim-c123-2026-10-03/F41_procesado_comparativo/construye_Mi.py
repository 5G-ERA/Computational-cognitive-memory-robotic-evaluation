#!/usr/bin/env python3
"""Entrada comun M_i para C2, C2.5 y C3 (v0.1, 11-nov-2026). Solo lee registros ya adquiridos; no llama a ningun modelo.

Renxi, «Experiment 2 Context»: «The same immutable record must be provided to C2, C2.5, and C3» y «The same
preprocessing and coordinate conventions must be used across the three conditions». Este guion toma cada registro del
punto alineado (Summit XL fisico: apunte `frontera` de la sombra; G1 fisico: corte reconstruido de la grabacion) y lo
pone en UNA forma, con las variables que Renxi nombra para el concepto (d, o, theta, m, g, p | l, b, v) y los campos de
«Frozen-record requirements». Cada campo dice de donde sale y en que estado esta:

  presente   estaba en el registro tal cual
  derivado   calculado aqui con la formula declarada, la misma para los dos robots
  declarado  lo dijo una persona o un guion; no se midio
  ausente    el registro no lo tiene

No decide nada, no aplica ningun umbral y no rellena lo que falta. Lo que falta es un dato: va a la tabla de cobertura.

Convenio unico (los dos robots):
  eje de cruce  u = (cos a, sin a), con a = direccion del cruce propuesto en el marco del mapa
  d = -[(x-cx) u_x + (y-cy) u_y]       distancia antes del centro del vano, positiva si el robot aun no ha entrado
  o = -(x-cx) u_y + (y-cy) u_x          desvio lateral, positivo a la IZQUIERDA mirando en el sentido del cruce
  theta = rumbo - a, en (-180, 180]     positivo si el robot mira a la izquierda del eje

Fuera de M_i a proposito (se guardan aparte, nunca como entrada de una condicion):
  - salidas del protocolo anterior: en el Summit, v3.decision y las vistas de C1; en el G1, role/authority de la pila
  - el veredicto de la heuristica fija (la rutina dio «alineado»): es el otro lado de la comparacion, no evidencia
  - las notas del operador sobre contactos: evidencia operativa, candidata a anotacion, no entrada

  construye_Mi.py --summit DIR_SOMBRA --g1 DIR_DATOS_G1 --salida DIR
"""
import argparse, hashlib, json, math, os, re, time

VERSION = "construye_Mi v0.3"
CONCEPTO = ("Directional pre-entry compatibility is the functional relationship among doorway geometry, robot passage "
            "envelope and posture, stop distance, lateral offset, heading, proposed motion, and sensing validity that "
            "determines whether the crossing capability is sufficiently supported for participation.")


def sha(ruta):
    h = hashlib.sha256()
    with open(ruta, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def c(valor, estado, origen, nota=None):
    d = {"valor": valor, "estado": estado, "origen": origen}
    if nota:
        d["nota"] = nota
    return d


def falta(origen):
    return c(None, "ausente", origen)


def geom(x, y, yaw_deg, cx, cy, a_deg):
    ux, uy = math.cos(math.radians(a_deg)), math.sin(math.radians(a_deg))
    dx, dy = x - cx, y - cy
    d = -(dx * ux + dy * uy)
    o = -dx * uy + dy * ux
    th = (yaw_deg - a_deg + 180.0) % 360.0 - 180.0
    return round(d, 3), round(o, 3), round(th, 1)


def summit(carpeta, tid):
    freg = os.path.join(carpeta, tid, "salidas", "registro.jsonl")
    fr = None
    for l in open(freg):
        r = json.loads(l)
        if r.get("tipo") == "frontera":
            fr = r["contenido"]; break
    man = json.load(open(os.path.join(carpeta, tid, "MANIFIESTO_CORTE.json")))
    E, v2 = fr["E_source"], fr["v2"]; v3 = v2.get("v3", {})
    x, y, yaw = E["pose_amcl"]; P = E["puerta"]; df = E.get("detalle_fase", {})
    d, o, th = geom(x, y, math.degrees(yaw), P["cx"], P["cy"], P["eje_deg"])
    f = "form. unica sobre pose_amcl y E_source.puerta"
    sala = os.path.join(carpeta, "CONDICIONES_SALA.txt")
    ee = v3.get("estado_evidencia", {})
    M = {
        "plataforma": "Summit XL", "contexto": "summit_physical",
        "ids": {"ContextID": man.get("context_id"), "PairID": man.get("pair_id"), "CutID": man.get("cut_id"), "TraversalID": man.get("traversal_id")},
        "d_stop_distance_m": c(d, "derivado", f, "el registro trae s_centro=%s (mismo valor, signo contrario)" % df.get("s_centro")),
        "o_lateral_offset_m": c(o, "derivado", f, "el registro trae lateral=%s" % df.get("lateral")),
        "theta_heading_deg": c(th, "derivado", f),
        "m_proposed_motion": c({"direccion": "A_a_B", "forma": "avance recto por el eje del vano, rutina escrita a mano"},
                               "declarado", "guion de la travesia summit_ab_robusto.sh; el registro no lleva la orden propuesta"),
        "g_doorway_geometry": c({"centro_mapa": [P["cx"], P["cy"]], "eje_deg": P["eje_deg"], "ancho_min_m": P.get("ancho_min_m"),
                                 "vano_detectado": v2.get("detecta_vano")}, "presente",
                                "E_source.puerta (del mapa) y v2.detecta_vano (del barrido)",
                                "el significado de los cuatro numeros de detecta_vano no esta documentado en el registro"),
        "p_posture_envelope": falta("el registro no lleva la huella ni la envolvente de paso del robot"),
        "l_lighting": c({"categoria": None, "texto": "persianas bajadas, luces encendidas"}, "declarado",
                        "CONDICIONES_SALA.txt (operador, a posteriori para T04 y T05)" if os.path.exists(sala) else "operador",
                        "sin medida instrumental; categoria de Renxi (nominal/reduced/asymmetric/glare) sin asignar"),
        "b_blind_spot": c({"campos_sin_resolver": ee.get("campos_que_faltan"), "conflictos": ee.get("conflictos")}, "presente",
                          "v3.estado_evidencia",
                          "dice que campos derivados faltan, no que evidencia del vano (borde izq/dcho, holgura) no se ve"),
        "v_validity": c({"sigma_xy_m": E.get("sigma_xy"), "sigma_yaw_rad": E.get("sigma_yaw"), "fuente_pose": E.get("fuente_pose"),
                         "seguridad_enclavada": (v2.get("seguridad") or {}).get("enclavada"),
                         "comprobaciones_frescura": (man.get("comprobaciones") or {}).get("frescura"),
                         "sincronia": (man.get("comprobaciones") or {}).get("sincronia")}, "presente", "E_source, v2.seguridad, manifiesto"),
        "evidencia": {
            "observaciones_sensor": c({"tipo": "LaserScan", "n": len(E["scan"]["ranges"]), "frame": E["scan"]["frame_id"],
                                       "en": "salidas/registro.jsonl:frontera.E_source.scan"}, "presente", "E_source.scan"),
            "pose": c([x, y, yaw], "presente", "E_source.pose_amcl (rad)"),
            "covarianza": c("36 valores", "presente", "E_source.covarianza_amcl"),
            "transformadas": c({"tf_laser": E.get("tf_laser")}, "presente", "E_source.tf_laser", "solo la del laser; no el arbol completo"),
            "proyeccion_DKP": c({"version": v3.get("version"), "cobertura": v3.get("cobertura")}, "presente", "v2.v3",
                                "es la proyeccion del protocolo ANTERIOR (borrador A2 v0.1); no es la del concepto vigente"),
        },
        "robot_parado": c(((man.get("comprobaciones") or {}).get("tiempos") or {}).get("robot_parado_declarado"), "declarado",
                          "guion de la travesia; no medido"),
        "tiempos": {k: man.get(k) for k in ("t_aligned", "t_freeze")},
        "versiones": man.get("versiones"),
        "fuente": {"fichero": os.path.relpath(freg, carpeta), "sha256": sha(freg), "manifiesto_valido": (man.get("estado") or {}).get("valido")},
        "fuera_de_Mi": {"protocolo_anterior": ["v3.decision", "v3.campos.H0.vista_c1*", "v2.autoridad"],
                        "heuristica_fija": "la travesia alineo y cruzo (rutina escrita a mano)", "notas_operador": None},
    }
    return M


# (17-nov) lo que declaro el operador sobre la luz, por dia o por travesia (clave = fecha o fecha_hora del run)
LUZ_G1 = {
    "20261111": ("persianas bajadas, luces encendidas", "categoria de Renxi sin asignar; Natan informa de una luz apagada al final de la primera travesia"),
    "20261117": ("luces encendidas en todas las salas", "categoria de Renxi sin asignar; declarado por el operador a las 16:13 CET; persianas sin declarar"),
    "20261117_155102": ("sin declarar por el operador", "categoria de Renxi sin asignar; el operador no declaro la luz de esta travesia"),
}


def g1(datos, carpeta):
    cd = os.path.join(datos, "cortes", carpeta)
    man = json.load(open(os.path.join(cd, "MANIFIESTO_CORTE.json")))
    reg = json.load(open(os.path.join(cd, "registro_corte.json")))
    frun = os.path.join(datos, "runs", man["fuente"]["run"])
    run = json.load(open(frun))
    env = run.get("env_g1") or {}
    cx = float(env.get("G1_DOOR_X", -3.90)); cy = float(env.get("G1_DOOR_Y", 1.25)); eje = float(env.get("G1_DOOR_AXIS", 135.0))
    p, v = reg["pose"], reg["validez_percepcion"]
    ev = {e["kind"]: e for e in reg.get("eventos_hasta_el_corte", [])}
    ab = (ev.get("door_engage") or {}).get("dir") == "AB"
    a = eje if ab else eje + 180.0
    d, o, th = geom(p["x"], p["y"], p["yaw"], cx, cy, a)
    f = "form. unica sobre la pose del corte y el vano de la pila (G1_DOOR_X/Y/AXIS: %s, %s, %s)" % (cx, cy, eje)
    dc, dv = ev.get("door_center") or {}, ev.get("door_vis") or {}
    las = reg.get("laser") or {}
    M = {
        "plataforma": "Unitree G1", "contexto": "g1_physical",
        "ids": dict({k: man.get(k) for k in ("ContextID", "PairID", "CutID", "TraversalID")}, PairID="A_a_B" if ab else "B_a_A",
                    **({} if man.get("PairID") == ("A_a_B" if ab else "B_a_A") else
                       {"errata": "el manifiesto del corte dice PairID=%s: etiqueta mal tecleada en la sesion; aqui va la direccion de la grabacion (v0.2, 16-nov)" % man.get("PairID")})),
        "d_stop_distance_m": c(d, "derivado", f),
        "o_lateral_offset_m": c(o, "derivado", f),
        "theta_heading_deg": c(th, "derivado", f, "respecto al eje del MAPA; la camara dio al engancharse otra orientacion del vano (ver g)"),
        "m_proposed_motion": c({"direccion": "A_a_B" if ab else "B_a_A", "forma": "avance por el eje del vano, rutina de puerta de la pila comun",
                                "fase_siguiente": reg["alineacion"]["fase_siguiente"]}, "presente", "evento door_engage y fase siguiente al corte"),
        "g_doorway_geometry": c({"centro_mapa": [cx, cy], "eje_deg_A_a_B": eje,
                                 "centro_medido": {"desvio_m": dc.get("off"), "hueco_m": dc.get("gap")},
                                 "rumbo_al_vano_camara_deg": dv.get("bearing"), "rumbo_al_vano_mapa_deg": dv.get("he_mapa")},
                                "presente", "constantes de la pila; eventos door_center y door_vis (al engancharse, no en el corte)",
                                "sin ancho del vano medido de forma independiente"),
        "p_posture_envelope": falta("el registro no lleva postura, anchura con brazos ni el objeto que lleva (un vaso, declarado en el manual)"),
        "l_lighting": c({"categoria": None, "nivel_camara": v.get("illum_b"), "texto": LUZ_G1.get(man["fuente"]["run"][:15], LUZ_G1.get(man["fuente"]["run"][:8], "sin declarar por el operador"))[0]}, "presente",
                        "illum_b de la pila (camara) + operador", LUZ_G1.get(man["fuente"]["run"][:15], LUZ_G1.get(man["fuente"]["run"][:8], ("", "categoria de Renxi sin asignar")))[1]),
        "b_blind_spot": c({"fraccion_sector_delantero_sin_laser": v.get("cov_blind"), "n_sectores": v.get("cov_n")}, "presente", "cov_blind de la pila",
                          "es una fraccion global; no dice QUE evidencia falta (borde izq/dcho, holgura al marco)"),
        "v_validity": c({"loc_conf": v.get("loc_conf"), "loc_match": v.get("loc_match"), "scan_fresh": v.get("scan_fresh"),
                         "laser_noise": v.get("laser_noise"), "reloc_rate10s": v.get("reloc_rate10s"),
                         "edad_laser_s": man["frescura"]["edad_laser_s"]}, "presente", "indicadores de la pila en el tic alineado"),
        "evidencia": {
            "observaciones_sensor": c({"tipo": "celdas de obstaculo en el marco del mapa", "n": len(las.get("pts") or []),
                                       "en": "registro_corte.json:laser.pts"}, "presente", "instantanea del laser de la pila",
                                      "no es el barrido crudo ni la nube 3D"),
            "pose": c([p["x"], p["y"], p["yaw"]], "presente", "muestra del tic alineado (grados)"),
            "covarianza": falta("la pila no guarda covarianza de localizacion; solo loc_conf"),
            "transformadas": falta("la pila no guarda transformadas"),
            "proyeccion_DKP": falta("el DKP del G1 para este concepto no esta definido"),
        },
        "robot_parado": c({"orden_cero": man["robot_parado"]["orden_cero_en_el_corte"], "velocidad_m_s": p.get("spd")}, "presente",
                          "muestra del tic alineado", "la rutina no se detiene en el punto alineado"),
        "tiempos": {"t_aligned": man.get("t_aligned"), "t_freeze": man.get("t_freeze"), "nota": "relativos al inicio de la travesia"},
        "versiones": {"pila_git": man["fuente"].get("git"), "corte": man.get("herramienta")},
        "fuente": {"fichero": os.path.join("cortes", carpeta, "registro_corte.json"), "sha256": man["hashes"]["registro_corte.json"],
                   "manifiesto_valido": man.get("valido"), "tipo_de_corte": man.get("tipo_de_corte")},
        "fuera_de_Mi": {"protocolo_anterior": ["role", "role_crudo", "role_reason", "authority"],
                        "heuristica_fija": "la rutina dio «alineado» (tolerancia fija de la pila) y cruzo", "notas_operador": "ver el informe de la sesion"},
    }
    return M


def estado(x):
    return x["estado"] if isinstance(x, dict) and "estado" in x else "-"


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--summit"); p.add_argument("--g1"); p.add_argument("--salida", required=True)
    p.add_argument("--medidas", help="JSON con la envolvente de cada robot y el ancho de la puerta, medidos a mano")
    a = p.parse_args()
    med = json.load(open(a.medidas)) if a.medidas else None
    if med:
        def _huecos(o):
            return any(_huecos(v) for v in o.values()) if isinstance(o, dict) else (o is None or (isinstance(o, str) and "RELLENAR" in o))
        if _huecos(med):
            raise SystemExit("medidas: quedan campos sin rellenar (null o RELLENAR)")
    os.makedirs(os.path.join(a.salida, "Mi"), exist_ok=True)
    Ms = []
    if a.summit:
        for t in sorted(os.listdir(a.summit)):
            if os.path.exists(os.path.join(a.summit, t, "MANIFIESTO_CORTE.json")):
                m = json.load(open(os.path.join(a.summit, t, "MANIFIESTO_CORTE.json")))
                if (m.get("estado") or {}).get("valido"):
                    Ms.append(("S_" + t, summit(a.summit, t)))
    if a.g1:
        for t in sorted(os.listdir(os.path.join(a.g1, "cortes"))):
            Ms.append(("G_" + re.sub(r"_(AB|BA)$", "", t), g1(a.g1, t)))
    filas = []
    for nom, M in Ms:
        M = dict({"herramienta": VERSION, "concepto": CONCEPTO, "estado_del_concepto": "candidato (no liberado)",
                  "clasificado": False, "anotado": False}, **M)
        if med:
            rob = med["summit_xl"] if M["plataforma"] == "Summit XL" else med["g1"]
            org = "medida a mano el %s por %s (%s); no viene del registro" % (med["fecha"], med["medido_por"], med["instrumento"])
            M["p_posture_envelope"] = {"valor": rob, "estado": "declarado", "origen": org}
            M["g_doorway_geometry"]["valor"]["ancho_libre_medido_m"] = med["puerta"]["ancho_libre_m"]
            M["g_doorway_geometry"]["nota"] = "ancho libre medido a mano: " + org
        fn = os.path.join(a.salida, "Mi", nom + ".json")
        json.dump(M, open(fn, "w"), indent=1, ensure_ascii=False)
        E = M["evidencia"]
        filas.append((nom, M["m_proposed_motion"]["valor"]["direccion"], M["d_stop_distance_m"]["valor"], M["o_lateral_offset_m"]["valor"],
                      M["theta_heading_deg"]["valor"],
                      [estado(M[k]) for k in ("d_stop_distance_m", "o_lateral_offset_m", "theta_heading_deg", "m_proposed_motion",
                                              "g_doorway_geometry", "p_posture_envelope", "l_lighting", "b_blind_spot", "v_validity")]
                      + [estado(E[k]) for k in ("observaciones_sensor", "pose", "covarianza", "transformadas", "proyeccion_DKP")], sha(fn)[:12]))
    cab = ["d", "o", "theta", "m", "g", "p", "l", "b", "v", "sensor", "pose", "cov", "tf", "DKP"]
    ab = {"presente": "P", "derivado": "D", "declarado": "decl", "ausente": "**no**", "-": "-"}
    L = ["# Entrada comun M_i · cobertura por registro (%s)" % VERSION, "",
         "P = presente en el registro · D = derivado con la formula unica · decl = declarado, no medido · **no** = ausente", "",
         "| M_i | direccion | d (m) | o (m) | theta (deg) | " + " | ".join(cab) + " | sha256 |", "|" + "---|" * (6 + len(cab))]
    for nom, di, d, o, th, es, h in filas:
        L.append("| %s | %s | %s | %s | %s | %s | `%s` |" % (nom, di, d, o, th, " | ".join(ab[e] for e in es), h))
    open(os.path.join(a.salida, "COBERTURA_Mi.md"), "w").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
