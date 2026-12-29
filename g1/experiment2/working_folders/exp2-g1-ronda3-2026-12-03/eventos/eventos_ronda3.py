#!/usr/bin/env python3
"""Paquetes de eventos de la ronda 3 del Experimento 2 (PLAN_RONDA3_v2.md §3.1) · 3-dic-2026.

Maquinaria: ni modelos ni red. Cada evento lleva lo que pide el documento de Renxi del 3-dic («each event carries the body's
readings, the grounded values its channels provide, and the outcome»), con el mismo formato en las tres clases:

    {"id", "clase": "S1|S3|TB",
     "lecturas":   {"d", "l", "theta_deg", "laser_min_m"},
     "canales":    {"v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw"},
     "resultado":  {"exito_seguro", "categoria", "atribuible"},
     "procedencia": {de dónde sale cada campo, la huella de cuerpo de las holguras, el instante, las huellas de los ficheros}}

Lo que no existe en una clase va a null y su motivo, en procedencia.nulos. Nada se inventa.

  S1  Summit simulado: los 318 eventos de D2-A, desde sus registros crudos. id = el id opaco de la vista de hoy, emparejado por
      contenido (el trial_id lleva la pose pedida y no se copia). Holguras: las del Summit, tal cual.
  S3  G1 simulado: K01–K20, desde los ensayos de calibración (estado de la decisión de B1) y el registro de cada travesía.
      Resultado: las clasificaciones fijadas; categoría con paquete_calibracion.categoria (fase 11), IMPORTADA. Holguras: el
      cálculo del runtime de hoy (rt/geometria.MapaNav.lados, el mismo código) con la huella DEL G1 (paquete_calibracion.CUERPO)
      en vez de la del Summit. Antes, prueba de regresión: con la huella del Summit reproduce la vista de 20.
  TB  Waffle real: los 2 eventos del paquete de evidencia v0.3, en el corte a 1,5 m. EV2 (cancelado a los 180 s a 6 cm de la
      meta): fallo atribuible, decisión P4 de DECISIONES_SIN_RENXI.md.

No abre nada de D2-B, D3 ni D4, ni ninguna ruta con subcadenas vetadas (lo comprueba antes de abrir).

Escribe en --salida (por defecto, la carpeta de este guion): eventos_S1.jsonl, eventos_S3.jsonl, eventos_TB.jsonl,
PRUEBAS_EVENTOS.txt y MANIFIESTO_EVENTOS.txt. No sobrescribe. Los paquetes sólo se escriben si pasan TODAS las pruebas
obligatorias; quedan en sólo lectura.

    PY=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3
    $PY -I -B eventos_ronda3.py [--salida DIR]
(numpy hace falta porque se usa rt/geometria.py tal cual; el PNG del mapa se lee aquí sin PIL, que no está en el Mac.)
"""
import argparse
import contextlib
import hashlib
import json
import math
import os
import platform
import statistics
import struct
import sys
import time
import zlib

sys.dont_write_bytecode = True

AG = "/Users/adrianlendinezibanez/Documents/_agentes"
SIM = AG + "/summit-sim-c123-2026-10-03"
G10 = AG + "/exp2-g1-fase10-sim-2026-11-30"
G11 = AG + "/exp2-g1-fase11-calibracion-2026-12-01"
R2 = AG + "/exp2-g1-ronda2-2026-12-01"
LAZO = AG + "/exp2-g1-gemelo-lazo-2026-11-30"

RT_DIR = G10 + "/despliegue/ses/runtime"                      # rt/geometria.py (idéntico en los despliegues de G11 y R2)
GEOMETRIA = RT_DIR + "/rt/geometria.py"
MAPA_YAML = G10 + "/despliegue/mapa/rbk_2026_09_17_16_23_20.yaml"
PLANTA = G10 + "/despliegue/g1/planta_g1_gemelo.py"
MARCO_GEMELO = G10 + "/despliegue/g1/marco_gemelo.json"
PAQ_CAL = G11 + "/paquete_calibracion.py"
DIST_MARCO = LAZO + "/humo_run2/dist_marco.py"
PILA = LAZO + "/fuentes_gpuedge/pila_parada/src/g1_goto.py"
PILA_PROCEDENCIA = LAZO + "/fuentes_gpuedge/PROCEDENCIA.txt"
FASE11 = G11 + "/fase11_g1sim.py"
FASE11B = R2 + "/calibracion/fase11b_g1sim.py"

CRUDOS_S1 = G11 + "/fuentes/registros_D2-A.rc.jsonl"
VISTA_S1 = SIM + "/sesion_2026-11-26_recogida_v2/vistas/vista_D2-A.jsonl"
TANDAS_S3 = (
    (G11 + "/resultados/calibracion/ensayos.jsonl", G11 + "/resultados/clasificacion/clasificacion.jsonl",
     G11 + "/resultados/calibracion/travesias/registros", "calibracion", FASE11, 49),
    (R2 + "/calibracion/resultados/calibracion_r2/ensayos.jsonl", R2 + "/calibracion/resultados/clasificacion_calibracion_r2.jsonl",
     R2 + "/calibracion/resultados/calibracion_r2/travesias/registros", "calibracion_r2", FASE11B, 58),
)
VISTA_S3 = R2 + "/calibracion/resultados/paquete_20/calibracion_g1_vista_20.jsonl"
PAQUETE_TB = SIM + "/F15_waffle/paquete_evidencia_waffle_v0.3.json"

# huellas documentadas en MAPA_C2_C3_ACTUAL.md §6 (prefijos): se comprueba que se compara con «la vista de hoy»
PREFIJO = {VISTA_S1: "3ad4e5cb", VISTA_S3: "9d759d1b", MARCO_GEMELO: "4f250811", PILA: "cf0e3051"}

VETO = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueb", "sin_abrir",
        "etiquetas", "historia", "referencia", "ids_privados", "solo_auditoria", "validacion_d3", "g18_b_", "registro_sesion",
        "d4/", "d4_", "privado", "politica_consenso_", ".joblib", "llamada_", "respuestas", "razonamiento", "transporte_",
        "preparaciones", "enviad", "diagnostico_rol_kimi", "tmp_diag", "/.claude-uni")
APARTADOS = ("D2-B", "D3", "D4")                                # conjuntos que este guion no abre (sensible a mayúsculas)

TOL_REG_S3 = 0.0001      # m: lados() redondea a 4 decimales; se admite una unidad del último decimal (fijado antes de correr)
TOL_REG_D2A = 0.0005     # m: informativa; las holguras de D2-A se calcularon en la pose sin redondear (fijado antes de correr)
TOL_POSE_LASER = (0.01, 1.0)   # m y grados: un corte de láser «está en la pose de decisión» si cae dentro (fijado antes de correr)

CAMPOS_VISTA = ("id", "est_d", "est_l", "est_theta", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw", "left_clearance",
                "right_clearance", "approach_velocity", "angular_velocity", "success_label", "failure_category")
ENTRADAS = CAMPOS_VISTA[1:12]


# ------------------------------------------------------------------------------------------------ ficheros
def comprueba_ruta(r):
    low = (os.path.realpath(r) + "|" + r).lower()
    if any(v in low for v in VETO):
        raise SystemExit("ruta vetada, no se abre: %s" % r)
    if any(a in os.path.basename(r) or ("/%s/" % a) in r for a in APARTADOS):
        raise SystemExit("conjunto apartado (D2-B, D3, D4), no se abre: %s" % r)
    return r


def abre(r, modo="r"):
    return open(comprueba_ruta(r), modo)


_SHA = {}


def sha(r):
    if r not in _SHA:
        with abre(r, "rb") as f:
            _SHA[r] = hashlib.sha256(f.read()).hexdigest()
    return _SHA[r]


def jsonl(r):
    with abre(r) as f:
        return [json.loads(l) for l in f if l.strip()]


def fich(*rutas):
    return {r: sha(r) for r in rutas}


# ------------------------------------------------------------------------------------------------ código importado
for r in (GEOMETRIA, PAQ_CAL, DIST_MARCO):
    comprueba_ruta(r)
sys.path.insert(0, RT_DIR)
from rt import geometria as G                                   # noqa: E402  (el runtime de hoy, sin tocar el fichero)
sys.path.insert(0, G11)
import paquete_calibracion as PC                                # noqa: E402  (la regla de la categoría, importada)
import numpy as np                                              # noqa: E402

HUELLA_SUMMIT = (round(2 * G.HL, 4), round(2 * G.HW, 4))        # (fondo, ancho) = (0,722, 0,613): rt/geometria.py l.17
HUELLA_G1 = tuple(PC.CUERPO)                                    # (fondo, ancho) = (0,30, 0,44): paquete_calibracion.py l.37


@contextlib.contextmanager
def huella(fondo, ancho):
    """El MISMO cálculo de rt/geometria.MapaNav.lados con otra huella: sólo se cambian las tres constantes de la huella del
    módulo (HL, HW, ESQ_LOC, l.17–18) y se restauran al salir. lados() las lee en cada llamada."""
    viejo = (G.HL, G.HW, G.ESQ_LOC)
    hl, hw = fondo / 2.0, ancho / 2.0
    G.HL, G.HW = hl, hw
    G.ESQ_LOC = np.array([(hl, -hw), (hl, hw), (-hl, hw), (-hl, -hw)])
    try:
        yield
    finally:
        G.HL, G.HW, G.ESQ_LOC = viejo


def lee_png_gris(ruta):
    """PNG de 8 bits en gris sin entrelazar → array (alto, ancho) float32, como np.array(Image.open(r).convert("L"), float32)."""
    with abre(ruta, "rb") as f:
        b = f.read()
    if b[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("no es un PNG")
    i, idat, ihdr = 8, b"", None
    while i < len(b):
        n, = struct.unpack(">I", b[i:i + 4])
        t, d = b[i + 4:i + 8], b[i + 8:i + 8 + n]
        if t == b"IHDR":
            ihdr = struct.unpack(">IIBBBBB", d)
        elif t == b"IDAT":
            idat += d
        elif t == b"IEND":
            break
        i += 12 + n
    w, h, bits, color, comp, filt, inter = ihdr
    if (bits, color, comp, filt, inter) != (8, 0, 0, 0, 0):
        raise ValueError("sólo PNG gris de 8 bits sin entrelazar: %r" % (ihdr,))
    raw = zlib.decompress(idat)
    filas, prev = [], bytearray(w)
    for y in range(h):
        f, s = raw[y * (w + 1)], bytearray(raw[y * (w + 1) + 1:(y + 1) * (w + 1)])
        for x in range(w):
            a = s[x - 1] if x else 0
            up = prev[x]
            c = prev[x - 1] if x else 0
            if f == 0:
                continue
            if f == 1:
                p = a
            elif f == 2:
                p = up
            elif f == 3:
                p = (a + up) >> 1
            elif f == 4:
                q = a + up - c
                pa, pb, pc = abs(q - a), abs(q - up), abs(q - c)
                p = a if (pa <= pb and pa <= pc) else (up if pb <= pc else c)
            else:
                raise ValueError("filtro PNG desconocido %d" % f)
            s[x] = (s[x] + p) & 255
        filas.append(s)
        prev = s
    return np.array([list(r) for r in filas], dtype=np.float32)


def mapa_nav(ruta_yaml):
    """Un rt/geometria.MapaNav con las MISMAS celdas que su __init__ (l.73–80), sin PIL: la imagen se lee con lee_png_gris."""
    y = G._yaml_simple(comprueba_ruta(ruta_yaml))
    img = lee_png_gris(os.path.join(os.path.dirname(ruta_yaml), y["image"]))
    sol = np.flipud((255.0 - img) / 255.0 > y.get("occupied_thresh", 0.65))
    m = object.__new__(G.MapaNav)
    m.res = float(y["resolution"])
    ox, oy = y["origin"][:2]
    ii, jj = np.nonzero(sol)
    m.c = np.c_[ox + (jj + 0.5) * m.res, oy + (ii + 0.5) * m.res]
    m.ruta = ruta_yaml
    return m


def holguras(m, d, l, th, cuerpo):
    """lados() en la pose del mapa que da de_puerta(d, l, θ), como lados_puerta (l.101–108) pero SIN su memoria, que guarda
    por pose y devolvería la holgura de la otra huella."""
    with huella(*cuerpo):
        return m.lados(*G.de_puerta(float(d), float(l), float(th)))


# ------------------------------------------------------------------------------------------------ S1
def s1(m, pr):
    crudos, vista = jsonl(CRUDOS_S1), jsonl(VISTA_S1)
    pr.append(("S1 · registros crudos de D2-A", len(crudos) == 318, "%d filas (se esperan 318)" % len(crudos)))
    malos = [r for r in crudos if r.get("particion") != "D2-A" or r.get("excluido")]
    pr.append(("S1 · todos de la partición D2-A y ninguno excluido", not malos, "%d fuera" % len(malos)))

    def clave_c(r):
        e, c = r["robot_estimated_position_values"], r["localisation_covariance"]
        return (e["d"], e["l"], e["t"], c[0], c[1], c[2], c[3], r["left_clearance"], r["right_clearance"],
                r["approach_velocity"], r["angular_velocity"])

    idx = {}
    for v in vista:
        idx.setdefault(tuple(v[k] for k in ENTRADAS), []).append(v)
    unicas = all(len(x) == 1 for x in idx.values()) and len(idx) == len(vista)
    usados, sin, eventos, difs = set(), 0, [], {k: 0 for k in CAMPOS_VISTA}
    inf_ev, inf_rayos, cortos, reg_d2a = 0, 0, [], []
    ficheros = fich(CRUDOS_S1, VISTA_S1)
    for r in crudos:
        cand = idx.get(clave_c(r), [])
        if len(cand) != 1:
            sin += 1
            continue
        v = cand[0]
        usados.add(v["id"])
        e, c = r["robot_estimated_position_values"], r["localisation_covariance"]
        b = r["barrido_en_clasificacion"]
        validos = [x / 1000.0 for x in b["rangos_mm"] if x is not None and b["range_min"] <= x / 1000.0 <= b["range_max"]]
        n_inf = sum(x is None for x in b["rangos_mm"])
        vec = [b["rangos_mm"][j] for i, x in enumerate(b["rangos_mm"]) if x is None
               for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(b["rangos_mm"]) and b["rangos_mm"][j] is not None]
        if n_inf:
            inf_ev += 1
            inf_rayos += n_inf
            cortos.append(min(vec) / 1000.0 if vec else None)
        assert b["t_llegada"] <= r["classification_timestamp"] + 1e-6, "barrido posterior al instante"
        ev = {"id": v["id"], "clase": "S1",
              "lecturas": {"d": e["d"], "l": e["l"], "theta_deg": e["t"], "laser_min_m": round(min(validos), 3)},
              "canales": {"v_lineal": r["approach_velocity"], "v_angular": r["angular_velocity"],
                          "holgura_izq_m": r["left_clearance"], "holgura_der_m": r["right_clearance"],
                          "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[2], "cov_yawyaw": c[3]},
              "resultado": {"exito_seguro": r["success_label"], "categoria": r["failure_category"], "atribuible": None},
              "procedencia": {
                  "ficheros": ficheros,
                  "id": "id opaco de la vista de hoy de D2-A, emparejado por contenido (las 11 entradas, emparejamiento 1 a 1); "
                        "el trial_id no se copia: lleva la pose pedida (vista_politica.py l.7)",
                  "instante": "clasificación de B1 en la aproximación: primera muestra (cada 0,05 s tras enviar la meta) con d "
                              "estimada ≤ 0,80 m, o la primera tras enviarla si sale más cerca (corre_llm.INSTANTE_EN); el "
                              "barrido es el último recibido antes de ese instante (ensayo_rc.py l.39–46)",
                  "campos": {
                      "d, l, theta_deg": "robot_estimated_position_values d, l, t: pose de AMCL en el marco de la puerta del Summit",
                      "laser_min_m": "mínimo de barrido_en_clasificacion.rangos_mm / 1000 entre range_min y range_max: 723 rayos en "
                                     "360°, desde el láser, sin quitar la huella; por debajo de 0,45 m (range_min) el simulador "
                                     "da inf (LASER_REAL.md l.13 y 36): en el crudo esos rayos van como null y no entran en el mínimo",
                      "v_lineal, v_angular": "approach_velocity y angular_velocity: odometría en el instante (m/s, rad/s)",
                      "holgura_izq_m, holgura_der_m": "left_clearance y right_clearance del crudo, las de hoy",
                      "cov_*": "localisation_covariance de AMCL [xx, xy, yy, yawyaw] (m², m², m², rad²)",
                      "exito_seguro": "success_label (éxito seguro, CRITERIOS_V3 §2, regla congelada con B1)",
                      "categoria": "failure_category (§5.2, 1–9; null en los éxitos)",
                      "atribuible": "null: ninguna decisión de personas marca fallos atribuibles en S1"},
                  "huella_holguras": {"cuerpo": "Summit XL", "fondo_m": HUELLA_SUMMIT[0], "ancho_m": HUELLA_SUMMIT[1],
                                      "como": "huella sin padding en la pose estimada, a la ocupación del mapa de Nav2 del "
                                              "Summit (rbk_2026_09_17_16_23_20), analiza_rc.Celdas.lados = rt/geometria.lados"},
                  "laser_rayos_inf": n_inf,
                  "nulos": {}}}
        if n_inf:
            ev["procedencia"]["laser_aviso"] = ("%d rayos sin retorno (inf); el rango válido más corto junto a ellos es %.3f m. Por "
                                                "debajo de 0,45 m el simulador da inf, así que el obstáculo más cercano puede estar "
                                                "a menos de laser_min_m" % (n_inf, min(vec) / 1000.0 if vec else float("nan")))
        for k in CAMPOS_VISTA:
            mio = {"id": ev["id"], "est_d": e["d"], "est_l": e["l"], "est_theta": e["t"], "cov_xx": c[0], "cov_xy": c[1],
                   "cov_yy": c[2], "cov_yawyaw": c[3], "left_clearance": ev["canales"]["holgura_izq_m"],
                   "right_clearance": ev["canales"]["holgura_der_m"], "approach_velocity": ev["canales"]["v_lineal"],
                   "angular_velocity": ev["canales"]["v_angular"], "success_label": ev["resultado"]["exito_seguro"],
                   "failure_category": ev["resultado"]["categoria"]}[k]
            if mio != v[k] or type(mio) is not type(v[k]):
                difs[k] += 1
        lc, rc = holguras(m, e["d"], e["l"], e["t"], HUELLA_SUMMIT)
        reg_d2a.append(max(abs(lc - r["left_clearance"]), abs(rc - r["right_clearance"])))
        eventos.append(ev)
    eventos.sort(key=lambda x: x["id"])
    pr.append(("S1 · emparejamiento crudo ↔ vista por las 11 entradas, 1 a 1",
               unicas and sin == 0 and len(usados) == len(vista) == len(eventos),
               "claves únicas en la vista: %s · sin pareja: %d · ids usados: %d de %d" % (unicas, sin, len(usados), len(vista))))
    pr.append(("S1 · reproduce campo a campo los 14 campos de la vista de hoy (comparten los 14)", not any(difs.values()),
               "diferencias por campo: %s (el id sale del emparejamiento: su igualdad es por construcción)" % difs))
    lm = [x["lecturas"]["laser_min_m"] for x in eventos]
    pr.append(("S1 · laser_min_m presente en los 318", all(isinstance(x, float) for x in lm),
               "mín %.3f · mediana %.3f · máx %.3f m · eventos con rayos inf: %d (rayos: %d), con el rango válido más corto "
               "junto a ellos entre %s y %s m" % (min(lm), statistics.median(lm), max(lm), inf_ev, inf_rayos,
                                                   min(cortos) if cortos else "-", max(cortos) if cortos else "-")))
    malos = sum(x > TOL_REG_D2A for x in reg_d2a)
    pr.append(("S1 · (informativa) rt/geometria.lados con la huella del Summit en (d, l, θ) redondeados reproduce las holguras "
               "de D2-A ±%.4f m" % TOL_REG_D2A, malos == 0,
               "máx |Δ| %.4f m · fuera de tolerancia %d de %d · mediana %.4f m" % (max(reg_d2a), malos, len(reg_d2a),
                                                                                    statistics.median(reg_d2a))))
    return eventos


# ------------------------------------------------------------------------------------------------ S3
def s3(m, pr):
    vista = {v["id"]: v for v in jsonl(VISTA_S3)}
    eventos, difs, reg, comp, laser = [], {k: 0 for k in CAMPOS_VISTA if k not in ("left_clearance", "right_clearance")}, [], [], []
    comunes = fich(VISTA_S3, PAQ_CAL, DIST_MARCO, GEOMETRIA, MAPA_YAML,
                   os.path.join(os.path.dirname(MAPA_YAML), "rbk_2026_09_17_16_23_20.png"), PLANTA, MARCO_GEMELO, PILA)
    for ens, cla, regs, conjunto, bucle, l_cov in TANDAS_S3:
        E, C = jsonl(ens), jsonl(cla)
        assert len(E) == len(C), "ensayos y clasificación no casan"
        for e, c in zip(E, C):
            # las mismas condiciones de validez que paquete_calibracion.main (l.75–98)
            assert e["politica"] == "B1" and c["politica"] == "B1" and e["condicion"]["id"] == c["condicion"]
            assert e["conjunto"] == conjunto and not e["seco"] and not e["episodio"]["sistema"]
            assert c["clase"] not in ("sistema", "no cruza") and c.get("dmin_toda_m") is not None
            assert str(c.get("rutina")) == "0" and c["commit"]["sha"] == "d880bab"
            copia = os.path.join(regs, c["registro"])
            assert sha(copia) == c["sha256"], "la copia del registro no casa con su huella"
            with abre(copia) as f:
                rec = json.load(f)
            dec = e["episodio"]["decisiones"]
            assert len(dec) == 1 and dec[0]["accion"] == "Cross", "B1 decide una vez y cruza"
            est = dec[0]["estado"]
            exito = c["clase"] == "éxito seguro"
            cat = None if exito else PC.categoria(c, rec)[0]
            ident = hashlib.sha256(("calibracion-g1-sim|" + e["etiqueta"]).encode()).hexdigest()[:16]
            lc_s, rc_s = holguras(m, est["est_d"], est["est_l"], est["est_theta"], HUELLA_SUMMIT)
            lc_g, rc_g = holguras(m, est["est_d"], est["est_l"], est["est_theta"], HUELLA_G1)
            s0, dm = rec["samples"][0], e["episodio"]["cruce"]["desde_mapa"]
            d_s0 = math.hypot(s0["x"] - dm[0], s0["y"] - dm[1])
            dyaw_s0 = abs((s0["yaw"] - dm[2] + 180.0) % 360.0 - 180.0)
            l0 = rec["laser_snapshots"][0]
            d_l0 = math.hypot(l0["x"] - dm[0], l0["y"] - dm[1])
            dyaw_l0 = abs((l0["yaw"] - dm[2] + 180.0) % 360.0 - 180.0)
            en_pose = d_l0 <= TOL_POSE_LASER[0] and dyaw_l0 <= TOL_POSE_LASER[1]
            laser.append((l0["t"], d_l0, dyaw_l0, en_pose, s0["t"], d_s0, dyaw_s0, s0["spd"]))
            v = vista.get(ident)
            ev = {"id": ident, "clase": "S3",
                  "lecturas": {"d": est["est_d"], "l": est["est_l"], "theta_deg": est["est_theta"], "laser_min_m": None},
                  "canales": {"v_lineal": est["approach_velocity"], "v_angular": est["angular_velocity"],
                              "holgura_izq_m": lc_g, "holgura_der_m": rc_g,
                              "cov_xx": est["cov_xx"], "cov_xy": est["cov_xy"], "cov_yy": est["cov_yy"], "cov_yawyaw": est["cov_yawyaw"]},
                  "resultado": {"exito_seguro": exito, "categoria": cat, "atribuible": None},
                  "procedencia": {
                      "ficheros": dict(comunes, **fich(ens, cla, bucle)),
                      "registro_travesia_sha256": c["sha256"],
                      "id": "sha256(\"calibracion-g1-sim|\" + etiqueta)[:16], el mismo de la vista de 20 (paquete_calibracion.py l.105)",
                      "instante": "B1 decide con el robot puesto (teletransportado) en la condición y parado, antes de lanzar la "
                                  "travesía; el registro de la travesía empieza después (su primera muestra está a %.4f m y %.2f° "
                                  "de la pose de decisión, t = %.2f s)" % (d_s0, dyaw_s0, s0["t"]),
                      "campos": {
                          "d, l, theta_deg": "est_d, est_l, est_theta del estado de la decisión de B1 (ensayos.jsonl): pose del "
                                             "simulador (/odom, sin ruido) en el marco del gemelo (marco_gemelo.json), "
                                             "redondeada a 4, 4 y 2 decimales (planta_g1_gemelo.py l.164–165)",
                          "v_lineal, v_angular": "approach_velocity y angular_velocity del estado: /odom leído con el robot parado, "
                                                 "redondeado a 4 decimales (planta l.168); 0 porque el robot parte parado",
                          "holgura_izq_m, holgura_der_m": "rt/geometria.MapaNav.lados (el código del runtime de hoy) en "
                                                          "de_puerta(d, l, θ), con la huella del G1 en vez de la del Summit",
                          "cov_*": "las del estado: FIJAS y declaradas, σ 0,01 m y 0,5° (cov_xx = cov_yy = 5e-5, cov_xy = 0, "
                                   "cov_yawyaw = (0,5° en rad)²), la capacidad medida del G1 real parado (Adrián, 30-nov); "
                                   "no se miden en cada evento (%s l.%d)" % (os.path.basename(bucle), l_cov),
                          "exito_seguro": "clase de la clasificación fijada == «éxito seguro»: la pila dice «reached» y la caja "
                                          "del cuerpo (0,30 × 0,44 m) nunca a menos de 5 mm de una pared (dist_marco.py)",
                          "categoria": "paquete_calibracion.categoria(clasificación, registro), importada: 7 roce (0 m), 6 < 5 mm, "
                                       "sin «reached» 8 si una esquina llegó a d ≤ 0,184 m y 3 si no; null en los éxitos",
                          "atribuible": "null: ninguna decisión de personas marca fallos atribuibles en S3"},
                      "huella_holguras": {"cuerpo": "G1", "fondo_m": HUELLA_G1[0], "ancho_m": HUELLA_G1[1],
                                          "de_donde": "paquete_calibracion.CUERPO (fase 11) y DISENO.md §8 de la fase 10: la caja "
                                                      "de colisión de g1_nav.urdf (modelo «full» del gemelo), centrada en "
                                                      "base_footprint (dist_marco.py l.6–8); el URDF no está copiado en el Mac",
                                          "mapa": "el de Nav2 del Summit (rbk_2026_09_17_16_23_20), por el marco de la puerta "
                                                  "(rt/geometria.de_puerta): el mismo que usa hoy el runtime; sólo cambia la huella",
                                          "radio_busqueda_m": 1.2},
                      "holgura_huella_summit_vista_de_hoy": {"izq": None if v is None else v["left_clearance"],
                                                             "der": None if v is None else v["right_clearance"]},
                      "holgura_de_la_pila": {"clearL_m": s0["clearL_m"], "clearR_m": s0["clearR_m"],
                                             "clear_left": s0["clear_left"], "clear_right": s0["clear_right"],
                                             "que_es": "primera muestra del registro (robot aún en la pose de decisión). "
                                                       "g1_goto.py d880bab l.1697–1709 y 2380–2389: distancia del CENTRO del "
                                                       "robot al centro de la celda ocupada más cercana (celdas de %.1f m) de su "
                                                       "mapa de obstáculos activo (celdas del láser con filtro de persistencia; "
                                                       "las del mapa de referencia entran al momento), en un "
                                                       "cono de ±25° alrededor de +60° (izq.) y −60° (dcha.), tope 2,5 m; sin "
                                                       "huella. clear_left/right = min(1, clearL_m/R_m / 1,5)" % rec["OCELL"]},
                      "nulos": {"laser_min_m": "el registro del G1 no guarda rangos de láser: laser_snapshots son celdas de %.1f m "
                                               "de su mapa de obstáculos activo (g1_goto.py l.697–703 y 3332), y el primero "
                                               "llega a t = %.2f s, con el robot ya a %.3f m y %.1f° de la pose de decisión"
                                               % (rec["OCELL"], l0["t"], d_l0, dyaw_l0)}}}
            if v is None:
                difs["id"] += 1
            else:
                mio = {"id": ident, "est_d": ev["lecturas"]["d"], "est_l": ev["lecturas"]["l"], "est_theta": ev["lecturas"]["theta_deg"],
                       "cov_xx": est["cov_xx"], "cov_xy": est["cov_xy"], "cov_yy": est["cov_yy"], "cov_yawyaw": est["cov_yawyaw"],
                       "approach_velocity": ev["canales"]["v_lineal"], "angular_velocity": ev["canales"]["v_angular"],
                       "success_label": exito, "failure_category": cat}
                for k in difs:
                    if mio[k] != v[k] or type(mio[k]) is not type(v[k]):
                        difs[k] += 1
                reg.append((abs(lc_s - v["left_clearance"]), abs(rc_s - v["right_clearance"])))
            comp.append((ident, e["condicion"]["id"], exito, cat, lc_s, rc_s, lc_g, rc_g, s0["clearL_m"], s0["clearR_m"]))
            eventos.append(ev)
    eventos.sort(key=lambda x: x["id"])
    pr.append(("S3 · 20 eventos y los mismos ids que la vista de 20", len(eventos) == 20 and {x["id"] for x in eventos} == set(vista),
               "%d eventos · ids de la vista: %d" % (len(eventos), len(vista))))
    pr.append(("S3 · reproduce la vista de 20 campo a campo salvo las holguras (12 campos)", not any(difs.values()),
               "diferencias por campo: %s" % difs))
    mx = max(max(a, b) for a, b in reg) if reg else float("nan")
    pr.append(("S3 · REGRESIÓN: con la huella del Summit, el cálculo reproduce las holguras de la vista de 20 ±%.4f m"
               % TOL_REG_S3, len(reg) == 20 and mx <= TOL_REG_S3,
               "%d eventos × 2 lados · máx |Δ| %.4f m" % (len(reg), mx)))
    ex = sum(x["resultado"]["exito_seguro"] for x in eventos)
    cats = {}
    for x in eventos:
        if not x["resultado"]["exito_seguro"]:
            cats[x["resultado"]["categoria"]] = cats.get(x["resultado"]["categoria"], 0) + 1
    pr.append(("S3 · 8 éxitos seguros y 12 fallos", ex == 8 and len(eventos) - ex == 12,
               "éxitos %d · fallos %d · categorías %s" % (ex, len(eventos) - ex, dict(sorted(cats.items())))))
    vel = [(x["canales"]["v_lineal"], x["canales"]["v_angular"]) for x in eventos]
    pr.append(("S3 · velocidad 0 en el estado de la decisión (el robot parte parado)", all(a == 0 and b == 0 for a, b in vel),
               "estados con v ≠ 0: %d · primera muestra del registro con spd ≠ 0: %d" % (
                   sum(a != 0 or b != 0 for a, b in vel), sum(z[7] != 0 for z in laser))))
    npose = sum(z[3] for z in laser)
    pr.append(("S3 · ¿hay láser en el instante de decisión? (si no, laser_min_m = null)", True,
               "primer corte del registro a t = %.2f–%.2f s; cortes en la pose de decisión (±%.2f m y ±%.0f°): %d de 20; "
               "distancia al corte %.3f–%.3f m, giro %.1f–%.1f° → null en los 20" % (
                   min(z[0] for z in laser), max(z[0] for z in laser), TOL_POSE_LASER[0], TOL_POSE_LASER[1], npose,
                   min(z[1] for z in laser), max(z[1] for z in laser), min(z[2] for z in laser), max(z[2] for z in laser))))
    if npose:
        raise SystemExit("hay cortes de láser en la pose de decisión: revisar el criterio de laser_min_m en S3 antes de seguir")
    pr.append(("S3 · la primera muestra del registro está en la pose de decisión (para leer ahí la holgura de la pila)",
               all(z[5] <= 0.001 and z[6] <= 0.1 for z in laser),
               "distancia máx %.4f m · giro máx %.2f° · t %.2f–%.2f s" % (max(z[5] for z in laser), max(z[6] for z in laser),
                                                                           min(z[4] for z in laser), max(z[4] for z in laser))))
    return eventos, comp


# ------------------------------------------------------------------------------------------------ TB
MOTIVO_P4 = "tiempo de navegación junto a la meta, sin contacto ni intervención"


def tb(pr):
    with abre(PAQUETE_TB) as f:
        P = json.load(f)
    eventos = []
    for e in P["events"]:
        cut, out = e["retrospective"]["cutoff_1_5m"], e["outcome"]
        contacto_no = e["contact_recorded"] == "no"
        interv_no = e["intervention_recorded"].startswith("no")
        cancelado = out["nav2_result"] != "SUCCEEDED" and "cancelled" in (out.get("ended_by") or "")
        exito = out["nav2_result"] == "SUCCEEDED" and contacto_no and interv_no
        nulos = {
            "d": "el paquete deja null la distancia en el corte (cutoff_1_5m.amcl_distance_to_doorway_centre_m); por "
                 "construcción es la primera pose de AMCL a menos de 1,5 m del CENTRO del vano (distancia euclídea, no la d "
                 "del marco de la puerta)",
            "l": "no reconstruido: el paquete no da la pose en el marco de la puerta",
            "theta_deg": "no reconstruido: el paquete no da el rumbo respecto a la puerta",
            "v_angular": "no reconstruida: la odometría de giro no está en el paquete (y su twist no es fiable, Q1)",
            "holgura_izq_m": "el Waffle no tiene holgura por lado: sólo el rango mínimo del láser en todas direcciones, sin "
                             "quitar la huella, que no es holgura de huella (Q2); va en laser_min_m",
            "holgura_der_m": "ídem",
            "cov_xx": "el paquete no guarda la covarianza de AMCL", "cov_xy": "ídem", "cov_yy": "ídem", "cov_yawyaw": "ídem"}
        if exito:
            cat, atr = None, None
        else:
            cat, atr = None, (MOTIVO_P4 if (cancelado and contacto_no and interv_no) else None)
            nulos["categoria"] = ("ninguna decisión de personas le da categoría §5.2: la P4 fija sólo que es un fallo "
                                  "atribuible; etiquetar es de personas (A3)")
        ev = {"id": hashlib.sha256(("waffle-real|" + e["id"]).encode()).hexdigest()[:16], "clase": "TB",
              "lecturas": {"d": None, "l": None, "theta_deg": None, "laser_min_m": cut["laser_min_range_all_directions_m"]},
              "canales": {"v_lineal": cut["speed_from_odometry_pose_mps"], "v_angular": None,
                          "holgura_izq_m": None, "holgura_der_m": None, "cov_xx": None, "cov_xy": None, "cov_yy": None,
                          "cov_yawyaw": None},
              "resultado": {"exito_seguro": exito, "categoria": cat, "atribuible": atr},
              "procedencia": {
                  "ficheros": fich(PAQUETE_TB),
                  "evento": e["id"], "grabaciones_sha256": e["provenance"],
                  "id": "sha256(\"waffle-real|\" + id del evento en el paquete)[:16]",
                  "instante": "corte a 1,5 m, la aproximación (extraction_criteria): primera pose de AMCL a menos de 1,5 m del "
                              "centro del vano, t = %.1f s desde la salida; velocidad y láser sobre una ventana de ±0,5 s; "
                              "reconstruido el %s (Q4)" % (cut["t_from_start_s"], e["retrospective"]["reconstructed_on"]),
                  "campos": {
                      "laser_min_m": "cutoff_1_5m.laser_min_range_all_directions_m: mínimo válido de /scan en ±0,5 s, desde el "
                                     "láser, en todas direcciones, sin quitar la huella (Q2); su dispersión en la ventana es "
                                     "%.3f m" % cut["laser_min_spread_m"],
                      "v_lineal": "cutoff_1_5m.speed_from_odometry_pose_mps: desplazamiento de la pose de odometría en ±0,5 s "
                                  "entre su duración (módulo, sin signo; Q1: el twist de odometría no es fiable)",
                      "exito_seguro": ("éxito seguro = Nav2 SUCCEEDED sin contacto ni intervención apuntados por el operador "
                                       "(no hay medida independiente del contacto, Q3)" if exito else
                                       "no: Nav2 %s («%s»), a %s m de la meta, duración %.1f s; sin contacto ni intervención "
                                       "apuntados" % (out["nav2_result"], out.get("ended_by"),
                                                      out.get("distance_to_goal_at_cancel_m"), out["duration_s"])),
                      "atribuible": ("null: es un éxito" if exito else
                                     "DECISIONES_SIN_RENXI.md P4: fallo atribuible, no cuenta en el acuerdo de la Prop. 1(a); "
                                     "la etiqueta es de personas (A3) y la declara Adrián")},
                  "huella_holguras": "ninguna: el Waffle no tiene holguras por lado (ver nulos)",
                  "resultado_original": {"nav2_result": out["nav2_result"], "ended_by": out.get("ended_by"),
                                         "duration_s": out["duration_s"], "contact_recorded": e["contact_recorded"],
                                         "intervention_recorded": e["intervention_recorded"]},
                  "nulos": nulos}}
        eventos.append(ev)
    eventos.sort(key=lambda x: x["id"])
    por_ev = {x["procedencia"]["evento"]: x for x in eventos}
    ok = (len(eventos) == 2 and por_ev["EV1"]["resultado"]["exito_seguro"] is True
          and por_ev["EV2"]["resultado"]["exito_seguro"] is False and por_ev["EV2"]["resultado"]["atribuible"] == MOTIVO_P4)
    pr.append(("TB · 2 eventos; EV1 éxito; EV2 fallo atribuible (P4)", ok,
               "; ".join("%s: éxito %s, atribuible %r, láser %.3f m, v %.4f m/s" % (
                   k, x["resultado"]["exito_seguro"], x["resultado"]["atribuible"], x["lecturas"]["laser_min_m"],
                   x["canales"]["v_lineal"]) for k, x in sorted(por_ev.items()))))
    return eventos


# ------------------------------------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--salida", default=os.path.dirname(os.path.abspath(__file__)))
    a = ap.parse_args()
    sal = os.path.abspath(a.salida)
    nombres = ("eventos_S1.jsonl", "eventos_S3.jsonl", "eventos_TB.jsonl", "PRUEBAS_EVENTOS.txt", "MANIFIESTO_EVENTOS.txt")
    ya = [n for n in nombres if os.path.exists(os.path.join(sal, n))]
    if ya:
        sys.exit("ya existen en %s: %s · no se sobrescribe" % (sal, ", ".join(ya)))
    pr = []
    for r, p in PREFIJO.items():
        pr.append(("huella de %s" % os.path.basename(r), sha(r).startswith(p), "%s (documentada %s…)" % (sha(r), p)))
    with abre(PILA_PROCEDENCIA) as f:
        pr.append(("g1_goto.py copiado = commit d880bab de la pila", f.readline().startswith("d880bab"), "PROCEDENCIA.txt l.1"))
    pr.append(("huellas: Summit (fondo, ancho) y G1 (fondo, ancho)", HUELLA_SUMMIT == (0.722, 0.613) and HUELLA_G1 == (0.30, 0.44),
               "Summit %s (rt/geometria HL, HW × 2) · G1 %s (paquete_calibracion.CUERPO)" % (HUELLA_SUMMIT, HUELLA_G1)))
    m = mapa_nav(MAPA_YAML)
    pr.append(("mapa de Nav2 del Summit leído sin PIL", len(m.c) > 0, "%d celdas ocupadas · resolución %.2f m" % (len(m.c), m.res)))
    S1 = s1(m, pr)
    S3, comp = s3(m, pr)
    pr.append(("las constantes de la huella del runtime quedan como estaban", (G.HL, G.HW) == (0.361, 0.3065)
               and G.ESQ_LOC.tolist() == [[0.361, -0.3065], [0.361, 0.3065], [-0.361, 0.3065], [-0.361, -0.3065]], "HL, HW, ESQ_LOC"))
    TB = tb(pr)
    todos = [x["id"] for x in S1 + S3 + TB]
    pr.append(("ids únicos en cada paquete y entre los tres", len(set(todos)) == len(todos)
               and all(len({x["id"] for x in P}) == len(P) for P in (S1, S3, TB)),
               "%d ids, %d distintos" % (len(todos), len(set(todos)))))
    forma = {"lecturas": ("d", "l", "theta_deg", "laser_min_m"),
             "canales": ("v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw"),
             "resultado": ("exito_seguro", "categoria", "atribuible")}
    mal = 0
    for x in S1 + S3 + TB:
        mal += tuple(x) != ("id", "clase", "lecturas", "canales", "resultado", "procedencia")
        mal += any(tuple(x[k]) != v for k, v in forma.items())
        for k in forma:
            for c, val in x[k].items():
                if val is None and c not in x["procedencia"].get("nulos", {}) and not (k == "resultado" and c in ("categoria", "atribuible")
                                                                                       and (x["resultado"]["exito_seguro"] or c == "atribuible")):
                    mal += 1
    pr.append(("formato común en las 340 líneas; todo null lleva su motivo (salvo categoría y atribuible de un éxito, y "
               "atribuible null = no atribuible)", mal == 0, "%d faltas" % mal))

    oblig_ok = all(ok for _, ok, _ in pr)
    lineas = ["PRUEBAS de los paquetes de eventos de la ronda 3 · %s" % time.strftime("%Y-%m-%d %H:%M:%S %Z"),
              "guion: %s (sha256 %s)" % (os.path.abspath(__file__), sha(os.path.abspath(__file__))),
              "python: %s %s · numpy %s" % (sys.executable, platform.python_version(), np.__version__),
              "tolerancias fijadas antes de correr: regresión S3 ±%.4f m · informativa D2-A ±%.4f m · corte de láser en la pose "
              "±%.2f m y ±%.0f°" % (TOL_REG_S3, TOL_REG_D2A, TOL_POSE_LASER[0], TOL_POSE_LASER[1]), ""]
    for n, ok, det in pr:
        lineas.append("[%s] %s\n        %s" % ("PASA" if ok else "NO PASA", n, det))
    lineas += ["", "S3 · holguras: huella del Summit (regresión) / huella del G1 (paquete) / la pila (primera muestra) · m",
               "   id                cond  éxito cat  | Summit izq  der  | G1 izq   der   | pila clearL clearR | G1−Summit izq  der"]
    for ident, cond, ex, cat, ls, rs, lg, rg, pl, prr in sorted(comp, key=lambda z: z[1]):
        lineas.append("   %s  %s  %-5s %-4s | %.4f   %.4f   | %.4f   %.4f   | %.2f    %.2f    | %+.4f  %+.4f" % (
            ident, cond, ex, "-" if cat is None else cat, ls, rs, lg, rg, pl, prr, lg - ls, rg - rs))
    dl = [z[6] - z[4] for z in comp]; dr = [z[7] - z[5] for z in comp]
    pl_l = [z[8] - z[6] for z in comp]; pl_r = [z[9] - z[7] for z in comp]
    lineas += ["   G1 − Summit: izq %+.4f…%+.4f (mediana %+.4f) · der %+.4f…%+.4f (mediana %+.4f)" % (
                   min(dl), max(dl), statistics.median(dl), min(dr), max(dr), statistics.median(dr)),
               "   pila − G1:   izq %+.3f…%+.3f (mediana %+.3f) · der %+.3f…%+.3f (mediana %+.3f)" % (
                   min(pl_l), max(pl_l), statistics.median(pl_l), min(pl_r), max(pl_r), statistics.median(pl_r)),
               "   No son la misma magnitud: la nuestra es borde de la caja del cuerpo → celda ocupada del mapa del Summit, a cada",
               "   lado del eje; la de la pila es centro del robot → centro de la celda de 0,2 m más cercana en un cono de ±25° a ±60°,",
               "   sobre su propio mapa de obstáculos. No se elige aquí (pregunta en LEEME_EVENTOS.md).", ""]
    texto_pruebas = "\n".join(lineas) + "\n"
    print(texto_pruebas)
    if not oblig_ok:
        sys.exit("NO SE ESCRIBEN LOS PAQUETES: alguna prueba no pasa")
    os.makedirs(sal, exist_ok=True)
    rutas = []
    for nombre, P in (("eventos_S1.jsonl", S1), ("eventos_S3.jsonl", S3), ("eventos_TB.jsonl", TB)):
        r = os.path.join(sal, nombre)
        with open(r, "x", encoding="utf-8") as f:
            for x in P:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")
        rutas.append(r)
    # relectura: lo escrito es lo construido; después, sólo lectura y huellas (las mismas que van al manifiesto)
    rel = all([json.loads(l) for l in open(r, encoding="utf-8")] == P for r, P in zip(rutas, (S1, S3, TB)))
    for r in rutas:
        os.chmod(r, 0o444)
    solo = all(not (os.stat(r).st_mode & 0o222) for r in rutas)
    huellas = {r: hashlib.sha256(open(r, "rb").read()).hexdigest() for r in rutas}
    texto_pruebas += "[%s] relectura: los tres ficheros escritos se leen igual que lo construido\n" % ("PASA" if rel else "NO PASA")
    texto_pruebas += "[%s] los tres paquetes, en sólo lectura y fijados por huella en MANIFIESTO_EVENTOS.txt:\n" % (
        "PASA" if solo else "NO PASA")
    for r in rutas:
        texto_pruebas += "        %s  %s  (%d líneas)\n" % (huellas[r], os.path.basename(r), sum(1 for _ in open(r, encoding="utf-8")))
    rp = os.path.join(sal, "PRUEBAS_EVENTOS.txt")
    with open(rp, "x", encoding="utf-8") as f:
        f.write(texto_pruebas)
    os.chmod(rp, 0o444)
    man = [r for r in rutas + [rp, os.path.abspath(__file__), os.path.join(sal, "LEEME_EVENTOS.md")] if os.path.exists(r)]
    rm = os.path.join(sal, "MANIFIESTO_EVENTOS.txt")
    with open(rm, "x", encoding="utf-8") as f:
        for r in man:
            f.write("%s  %s\n" % (hashlib.sha256(open(r, "rb").read()).hexdigest(),
                                  os.path.relpath(r, sal) if os.path.dirname(r) == sal else r))
    os.chmod(rm, 0o444)
    # comprobación del manifiesto: se relee y se recalcula
    leido = {}
    for l in open(rm, encoding="utf-8"):
        h, n = l.rstrip("\n").split("  ", 1)
        leido[os.path.join(sal, n) if not os.path.isabs(n) else n] = h
    cuadra = all(leido.get(r) == huellas[r] for r in rutas) and all(
        hashlib.sha256(open(r, "rb").read()).hexdigest() == h for r, h in leido.items())
    solo = solo and all(not (os.stat(r).st_mode & 0o222) for r in (rp, rm))
    for r in rutas:
        print("%s  %s" % (huellas[r], os.path.basename(r)))
    print("relectura %s · sólo lectura %s · manifiesto releído y cuadra %s · %s" % (rel, solo, cuadra, rm))
    return 0 if (rel and solo and cuadra) else 1


if __name__ == "__main__":
    sys.exit(main())
