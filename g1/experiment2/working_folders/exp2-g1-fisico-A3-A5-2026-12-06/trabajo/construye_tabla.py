#!/usr/bin/env python3
"""Construye eventos_G1_fisico.jsonl (A3/A5 del Experimento 2, §1-§2 del plan PLAN_A3_A5.md, sha fdf8cd7e...).

NO calcula ningun agregado: ni Q, ni conflictos, ni tasas, ni recuentos por luz o por bin. Solo escribe una linea por
intento incluido con sus campos y sus fuentes. Las decisiones de lectura estan en REGLA_LUZ_fijada_antes_de_desenlaces.md,
ENMIENDA_1_decisiones_de_lectura.md y ENMIENDA_2_decisiones_tras_ver_desenlaces.md (este directorio).
No abre politicas, respuestas de modelos ni bloques guardados (G17_B, G18_B, SIN_ABRIR).
Uso: /usr/bin/python3 -I construye_tabla.py SALIDA.jsonl
"""
import hashlib, json, math, os, subprocess, sys

DOC = "/Users/adrianlendinezibanez/Documents"
TRAB = os.path.dirname(os.path.abspath(__file__))
REPO = DOC + "/Computational-cognitive-memory-robotic-evaluation"
RAMA = "origin/ensayo/door-gate-isaac"
S = DOC + "/_agentes/summit-sim-c123-2026-10-03"
C18 = DOC + "/_agentes/exp2-g1-prueba-pequena-2026-11-29/cortes_18nov"
D18 = S + "/sesion_2026-11-18/analisis_cintas/datos"

_sha = {}
def sha(ruta):
    if ruta not in _sha:
        _sha[ruta] = hashlib.sha256(open(ruta, "rb").read()).hexdigest()
    return _sha[ruta]

def rel(ruta):
    return ruta.replace(DOC + "/", "~/Documents/")

def fuente(ruta, dice, extra=None):
    f = {"ruta": rel(ruta), "sha256": sha(ruta), "dice": dice}
    if extra:
        f.update(extra)
    return f

def blob(ruta_en_repo):
    return subprocess.run(["git", "-C", REPO, "rev-parse", "%s:%s" % (RAMA, ruta_en_repo)],
                          capture_output=True, text=True, check=True).stdout.strip()

# --- fuentes fijas ---
NOTAS = DOC + "/notion-wiki/raw/phd/g1/f36_brazo_g1_2026-11-06/notas_operador.json"
LOG20 = REPO + "/tasks/SESSION_LOG_2026-08-20.md"
LOG21 = REPO + "/tasks/SESSION_LOG_2026-08-21.md"
LOG27 = TRAB + "/SESSION_LOG_2026-08-27.md"          # copia de la rama, blob abajo
RES02 = DOC + "/notion-wiki/raw/phd/estudios/Sesion_G1_gate_2x2_luz_controlada_resultados_2026-09-02.md"
F27 = DOC + "/notion-wiki/nodes/temas/Sesión G1 · gate 2×2 y capturas de reconstrucción · 2026-08-27.md"
F02 = DOC + "/notion-wiki/nodes/temas/Sesión G1 · gate 2×2 con luz controlada · 2026-09-02.md"
F07 = DOC + "/notion-wiki/nodes/temas/Sesión G1 · confirmatoria 1 fallida · 2026-09-07.md"
ROCE = DOC + "/notion-wiki/nodes/temas/Roce de manos del G1 con el marco de la puerta.md"
BANCO = DOC + "/notion-wiki/nodes/temas/Banco robótico de entrega de café · C1 a C4.md"
M11 = S + "/datos_g1_real_20261111/marcas_pila_20261111.txt"
SUM11 = S + "/datos_g1_real_20261111/G1_SESSION_SUMMARY_2026-11-11_EN.md"
M17 = S + "/datos_g1_real_20261117/marcas_pila_20261117.txt"
M18 = D18 + "/marcas_pila_20261118.txt"
INF18 = S + "/sesion_2026-11-18/G1_SESSION_REPORT_2026-11-18.pdf"
LEEME18 = S + "/sesion_2026-11-18/analisis_cintas/LEEME_DATOS.md"

# --- marcos (CALIBRACION_MAPA_G1.md; ENMIENDA_1 E1.3) ---
CAL = DOC + "/_agentes/exp2-g1-calibracion-mapa-2026-11-29/CALIBRACION_MAPA_G1.md"
MARCOS = {"AB": {"O": (-3.617, 0.925), "psi": 154.5, "aprobado": True},
          "BA": {"O": (-3.707, 0.968), "psi": -25.5, "aprobado": False}}
PILA = {"AB": {"O": (-3.90, 1.25), "psi": 135.0}, "BA": {"O": (-3.90, 1.25), "psi": -45.0}}

def norm(a):
    a = (a + 180.0) % 360.0 - 180.0
    return 180.0 if a == -180.0 else a

def a_marco(x, y, yaw, m):
    ox, oy = m["O"]; p = math.radians(m["psi"]); dx, dy = x - ox, y - oy
    return (round(-(dx * math.cos(p) + dy * math.sin(p)), 3), round(-dx * math.sin(p) + dy * math.cos(p), 3),
            round(norm(yaw - m["psi"]), 1))

def base_fase(p):
    """Quita el prefijo del modo agresivo: AGR-ENG-AL. es la misma fase que ENG-AL. (enmienda 4, R4.1)."""
    p = str(p)
    return p[4:] if p.startswith("AGR-") else p

def corte_v03(S_):
    """Corte v0.3 de corte_alineado_g1 (ultimo tic ENG-AL. del primer tramo seguido de una fase ENG-* que no es ENG-AL),
    con el prefijo AGR- del modo agresivo aceptado desde la enmienda 4: se compara la fase sin ese prefijo."""
    for i, s in enumerate(S_[:-1]):
        if base_fase(s.get("phase")) == "ENG-AL." and base_fase(S_[i + 1].get("phase")) != "ENG-AL.":
            sig = base_fase(S_[i + 1].get("phase"))
            if sig.startswith("ENG") and not sig.startswith("ENG-AL"):
                return s
    return None

INSTANTE_V03 = ("punto alineado: ultimo tic ENG-AL. (o AGR-ENG-AL., modo agresivo, desde la enmienda 4) antes de cruzar; "
                "corte_alineado_g1 v0.3")

def corte_congelado(d):
    fr = [e for e in d.get("events") or [] if e.get("kind") == "door_frozen"]
    if not fr:
        return None
    t = fr[0]["t"]
    prev = [s for s in d.get("samples") or [] if s.get("t") is not None and s["t"] <= t + 1e-9]
    return prev[-1] if prev else None

def lecturas(s, sentido, instante, fuente_lect):
    """Lecturas del §2 en la muestra del instante de decision. null si no hay muestra."""
    vacio = {"v_lineal": None, "v_lineal_canal": None, "holgura_izq_m": None, "holgura_der_m": None, "holgura_min_m": None,
             "holgura_canal": None, "theta_deg": None, "l_m": None, "d_m": None, "instante": instante,
             "marco": None, "alternativa_marco_pila": None, "pose_en_el_instante": None, "fuente": None}
    if s is None:
        return vacio
    out = dict(vacio)
    out["v_lineal"] = s.get("spd")
    out["v_lineal_canal"] = "spd de la pila: velocidad medida de la base, m/s, en la muestra del instante"
    out["holgura_izq_m"] = s.get("clearL_m"); out["holgura_der_m"] = s.get("clearR_m")
    if isinstance(out["holgura_izq_m"], (int, float)) and isinstance(out["holgura_der_m"], (int, float)):
        out["holgura_min_m"] = min(out["holgura_izq_m"], out["holgura_der_m"])
    out["holgura_canal"] = ("pila: clearL_m / clearR_m (centro del robot al centro de la celda ocupada mas cercana, "
                            "celdas de 0,2 m, conos de ±25° en +60° y −60°, mapa de obstaculos de la pila; SIN huella)")
    if None not in (s.get("x"), s.get("y"), s.get("yaw")):
        # Coordinador, 6-dic: ningun marco B->A; l y theta en el marco A->B aprobado para TODOS los eventos.
        d, l, th = a_marco(s["x"], s["y"], s["yaw"], MARCOS["AB"])
        out["d_m"], out["l_m"], out["theta_deg"] = d, l, th
        base_marco = ("marco A->B de la calibracion del mapa del G1 real, APROBADO como provisional por Adrian (30-nov): "
                      "O=%s, psi=%s°; d + antes de la puerta viniendo de A, l + a la izquierda mirando de A a B, theta = yaw − psi"
                      % (MARCOS["AB"]["O"], MARCOS["AB"]["psi"]))
        if sentido == "BA":
            out["marco"] = base_marco + ("; APLICADO A UN CRUCE B->A: el robot mira hacia A, asi que theta sale cerca de ±180° "
                                         "y d es negativo (esta del lado B)")
        else:
            out["marco"] = base_marco + ("; cruce A->B" if sentido == "AB" else "; sentido no registrado")
        dp, lp, tp = a_marco(s["x"], s["y"], s["yaw"], PILA["AB"])
        out["alternativa_marco_pila"] = {"d_m": dp, "l_m": lp, "theta_deg": tp,
                                         "nota": "marco de la propia pila con su eje A->B (centro -3,90; 1,25; eje 135°) para todos; el plan NO lo usa"}
    out["pose_en_el_instante"] = {"t_s": s.get("t"), "x": s.get("x"), "y": s.get("y"), "yaw_deg": s.get("yaw"),
                                  "fase": s.get("phase")}
    out["fuente"] = fuente_lect
    return out

def umbral(n):
    if not isinstance(n, (int, float)):
        return None
    return "inadequate" if n <= 99 else "adequate"

# ---------------------------------------------------------------------------------------------------------------
# Runs locales: devuelve (datos, fuente)
def run_main(nombre):
    p = REPO + "/dataset/" + nombre
    return json.load(open(p)), fuente(p, "fichero de run g1_goto_run/v1 (repo local, main)")

def run_rama(nombre):
    p = TRAB + "/runs_rama_27ago/" + nombre
    return json.load(open(p)), fuente(p, "fichero de run g1_goto_run/v1 extraido de la rama %s" % RAMA,
                                      {"git_blob": blob("dataset/" + nombre)})

def run_ruta(p, dice):
    return json.load(open(p)), fuente(p, dice)

def detector(d):
    return (d.get("summary") or {}).get("collisions")

def cruzo_run(d):
    kinds = [e.get("kind") for e in d.get("events") or []]
    return d.get("result") == "reached" and ("door_crossed_geom" in kinds or "door_crossed" in kinds)

def sentido_run(d):
    eng = [e for e in d.get("events") or [] if e.get("kind") == "door_engage"]
    if eng:
        return eng[0].get("dir")
    return "AB" if d.get("label") == "B" else "BA" if d.get("label") == "A" else None

# ---------------------------------------------------------------------------------------------------------------
EV = []

def evento(**k):
    base = {"id": None, "sesion": None, "fecha": None, "run": None, "etiqueta": None, "sentido": None,
            "modo": "crossing, participante navegacion, modo act (|Π| = 1): travesia autonoma de la pila del G1",
            "luz": None, "luz_palabras": None, "luz_regla": None, "luz_numero": None, "luz_numero_donde": None,
            "luz_por_umbral_contrato": None,
            "cruzo": None, "contacto_registrado": None, "contacto_dudoso": False, "juicio_humano": None,
            "detector_colisiones": None,
            "y_primaria": None, "y_primaria_prueba": None, "y_sensibilidad": None, "y_sensibilidad_prueba": None,
            "atribuible": 0, "atribuible_motivo": None, "avisos": [],
            "lecturas": lecturas(None, None, None, None), "fuentes": {}}
    base.update(k)
    reglas_y(base)
    EV.append(base)

def reglas_y(base):
    """y_primaria, y_sensibilidad y motivo del atribuible por las reglas (§2; ENMIENDA_1 E1.5; ENMIENDA_2 E2.4, E2.5)."""
    jh = base.get("juicio_humano") or ""
    base["juicio_humano_registrado"] = (True if jh.startswith("registrado") else False if jh.startswith("no registrado") else None)
    cr, con, det = base["cruzo"], base["contacto_registrado"], base["detector_colisiones"]
    if con is True or (isinstance(det, int) and det > 0) or cr is False:
        yp = 0
    elif cr is True and con is False:
        yp = 1
    else:
        yp = None
    base["y_primaria"] = yp
    if cr is False or (isinstance(det, int) and det > 0):
        ys = 0
    elif cr is True and det == 0:
        ys = 1
    else:
        ys = None
    base["y_sensibilidad"] = ys
    if yp is None:
        raise SystemExit("evento %s sin y_primaria determinable: no deberia estar incluido" % base["id"])
    if base["luz"] not in ("adequate", "inadequate"):
        raise SystemExit("evento %s sin luz mapeada" % base["id"])
    if base["y_primaria"] == 0 and base["atribuible_motivo"] in (None, "no aplica: no es un fallo ni una parada"):
        base["atribuible_motivo"] = ("no atribuible: el fallo es contacto, aborto o no cruce; el plan dice que abortos, "
                                     "limites de tiempo y contactos nunca lo son, y no hay motivo de I1-I4 apuntado")
    if base["y_primaria"] == 1:
        base["atribuible_motivo"] = "no aplica: no es un fallo ni una parada"

# ===================================== 20-ago-2026 · bitacora + runs locales =========================================
def ago(nombre, sesion, ident, luz, palabras, regla, contacto, juicio, prueba_y, log, extra_av=None, rama=False):
    d, fr = (run_rama(nombre) if rama else run_main(nombre))
    sen = sentido_run(d)
    s = corte_v03(d.get("samples") or [])
    il = s.get("illum_b") if s else None
    evento(id=ident, sesion=sesion, fecha=sesion, run=nombre, etiqueta=d.get("arm"), sentido=sen,
           luz=luz, luz_palabras=palabras, luz_regla=regla, luz_numero=il,
           luz_numero_donde=("illum_b (EMA de luma del contrato) en el tic del punto alineado" if il is not None else None),
           luz_por_umbral_contrato=umbral(il),
           cruzo=cruzo_run(d) if d.get("result") == "reached" else False,
           contacto_registrado=contacto, juicio_humano=juicio, detector_colisiones=detector(d),
           y_primaria_prueba=prueba_y,
           y_sensibilidad_prueba="run: result=%s, summary.collisions=%s, eventos de cruce=%s" % (
               d.get("result"), detector(d), [e.get("kind") for e in d.get("events") or [] if "crossed" in str(e.get("kind"))]),
           avisos=extra_av or [],
           lecturas=lecturas(s, sen, INSTANTE_V03 if s else "sin punto alineado en la grabacion: lecturas null", fr),
           fuentes={"identidad_y_detector": [fr], "luz_y_contacto": [log] + ([] if rama else [fuente(NOTAS, "misma nota del operador, extraida")])})

L20 = fuente(LOG20, "bitacora del 20-ago escrita tras cada run (operator note)")
ago("20260820_160327_ours_A.json", "2026-08-20", "G1F-20260820-160327", "inadequate",
    "«B->A, light in the starting room was off» (sala de salida = B, despacho de Renxi); brazo GATE",
    "R1: oscuridad declarada en una sala (estado mixto)", True, "registrado",
    "«left arm touched the doorframe then robot readjusted and successfully crossed the doorway»", L20)
ago("20260820_163319_ours_B.json", "2026-08-20", "G1F-20260820-163319", "inadequate",
    "«A>B, no light in the Renxi's office»; brazo SHAKE", "R1: oscuridad declarada en una sala (estado mixto)", False,
    "registrado: sin contacto", "«clear walk through a doorframe, no collision»; llega", L20)
ago("20260820_163646_ours_A.json", "2026-08-20", "G1F-20260820-163646", "inadequate",
    "brazo DARK; «B>A, no light in Renxi's office»", "R1: oscuridad declarada en una sala (estado mixto)", False,
    "registrado: sin contacto", "«successful run with no collisions»; llega", L20)
ago("20260820_164050_ours_B.json", "2026-08-20", "G1F-20260820-164050", "adequate",
    "brazo LIT; «A>B, light ON in Renxi's office»", "R1: luces encendidas declaradas", True, "registrado",
    "«4 taps of right hand to doorframe»", L20)

# ===================================== 21-ago-2026 =====================================================================
L21 = fuente(LOG21, "bitacora del 21-ago escrita tras cada run (operator note)")
ago("20260821_144604_ours_B.json", "2026-08-21", "G1F-20260821-144604", "inadequate",
    "brazo CAL; «A>B, all lights off in Renxi's office and main lab room»", "R1: oscuridad declarada en las dos salas",
    True, "registrado", "«right hand touched the doorframe 6 times, then touched the sofa armrest once … got to B»", L21,
    ["la bitacora cuenta 'Door crossings 0' pero el run tiene door_crossed_geom y el operador dice «got to B»",
     "se alineo en modo agresivo (fase AGR-ENG-AL., 7 tics); hasta la enmienda 4 el corte buscaba exactamente ENG-AL. y la dejaba sin lecturas; ahora las tiene"])
ago("20260821_145228_ours_A.json", "2026-08-21", "G1F-20260821-145228", "inadequate",
    "brazo CAL; «B>A, lights off in all rooms»", "R1: oscuridad declarada en las dos salas", True, "registrado",
    "«touched the doorframe with left hand … touched about 5 times»", L21)
ago("20260821_155536_ours_B.json", "2026-08-21", "G1F-20260821-155536", "inadequate",
    "brazo BASE_LIT; «A>B, lights on in the main lab, lights off in Renxi's office»",
    "R1: estado mixto (la palabra del operador manda sobre la etiqueta BASE_LIT)", True, "registrado",
    "«while passing the hand was touching the doorframe (minor collision)»", L21)
ago("20260821_160208_ours_A.json", "2026-08-21", "G1F-20260821-160208", "adequate",
    "brazo BASE_LIT; «B>A, all lights on»", "R1: luces encendidas declaradas", True, "registrado",
    "«the robot walked straighto to and collided with the door»", L21)

# ===================================== 27-ago-2026 · rama ensayo/door-gate-isaac ======================================
L27 = fuente(LOG27, "bitacora del 27-ago (copia literal de la rama)", {"git_blob": blob("tasks/SESSION_LOG_2026-08-27.md")})
NO_JUICIO = "no registrado: el operador no dejo nota para esta pierna; la regla literal del plan da 1"
ago("20260827_143446_ours_B.json", "2026-08-27", "G1F-20260827-143446", "adequate",
    "brazo SMOKE (no dice luz); sin palabra de luz: decide el numero", "R2: illum_b > 99", False, NO_JUICIO,
    "llega a B (run reached, door_crossed_geom); linea del operador vacia", L27, rama=True)
ago("20260827_151354_ours_B.json", "2026-08-27", "G1F-20260827-151354", "adequate",
    "brazo CAL_LIT_2", "R1: etiqueta de la sesion con LIT", True, "registrado",
    "«robot's head fully up, confused after the start and couldnt go to the destination»; did not arrive", L27,
    ["cabeza del robot levantada (prueba del cabeceo de la camara, D11): pierna con una configuracion fisica anomala",
     "aborto (aborted_meta2_help): no cruza"], rama=True)
ago("20260827_152159_ours_B.json", "2026-08-27", "G1F-20260827-152159", "adequate",
    "brazo CAL_LIT_2", "R1: etiqueta de la sesion con LIT", True, "registrado",
    "«robots head lifted … robot moved only 50cm and decided to stop»; did not arrive", L27,
    ["prueba con la cabeza alta (D11), dicho por la bitacora: «tras la prueba con cabeza alta»",
     "aborto (aborted_meta2_help): no cruza"], rama=True)
ago("20260827_154554_ours_B.json", "2026-08-27", "G1F-20260827-154554", "adequate",
    "brazo CAL_LIT_2", "R1: etiqueta de la sesion con LIT", True, "registrado",
    "nota bajo 154828 que cubre «both runs»: «no clooision just slight touches of the hands to the doorframe, achieveld both goals»",
    L27, ["la nota esta apuntada bajo el run 154828 y habla de las dos piernas CAL_LIT_2 tras devolver la cabeza"], rama=True)
ago("20260827_154828_ours_A.json", "2026-08-27", "G1F-20260827-154828", "adequate",
    "brazo CAL_LIT_2", "R1: etiqueta de la sesion con LIT", True, "registrado",
    "«good both runs, no clooision just slight touches of the hands to the doorframe, achieveld both goals»", L27, rama=True)
for nombre, ident in (("20260827_160512_ours_B.json", "G1F-20260827-160512"), ("20260827_160729_ours_A.json", "G1F-20260827-160729"),
                      ("20260827_161608_ours_B.json", "G1F-20260827-161608"), ("20260827_161813_ours_A.json", "G1F-20260827-161813")):
    d, _ = run_rama(nombre)
    s = corte_v03(d.get("samples") or [])
    il = s.get("illum_b") if s else None
    ago(nombre, "2026-08-27", ident, umbral(il),
        "brazo %s (no dice luz); nota del agente en la bitacora: «la celda A->B ON corrio con illum_b mediana 90 (las otras 110-114)»" % d.get("arm"),
        "R2: illum_b en el punto alineado %s 99" % ("<=" if il is not None and il <= 99 else ">"), False, NO_JUICIO,
        "llega (run reached); la unica nota del bloque es la del agente: «4/4 llegadas, 0 colisiones» (detector)", L27,
        ["gate 2x2 del 27-ago: ningun apunte del operador sobre contactos en estas cuatro piernas"], rama=True)

# ===================================== 2-sep-2026 · notas + resultados (sin runs locales) ===============================
NO2 = fuente(NOTAS, "nota del operador y del agente, tal como esta en el SESSION_LOG de gpuedge")
R02 = fuente(RES02, "resultados de la sesion del 2-sep")
FI02 = fuente(F02, "ficha del 2-sep (verificada el 10-sep): luz 107-112 en las seis piernas del gate")
DECL_B = ("declaracion «Desde el bloque B: … todas las luces encendidas» (nota bajo 153820); E2.1: vale para los bloques B y C")
NULL_LECT = lecturas(None, None, "run en gpuedge, no accesible desde aqui: lecturas null", None)

def nota_evento(ident, sesion, run, etiqueta, sentido, luz, palabras, regla, cruzo, contacto, juicio, det, prueba_y,
                prueba_s, fuentes_luz, fuentes_y, avisos=None, numero=None, donde=None, dudoso=False, motivo_a=None):
    evento(id=ident, sesion=sesion, fecha=sesion, run=run, etiqueta=etiqueta, sentido=sentido, luz=luz,
           luz_palabras=palabras, luz_regla=regla, luz_numero=numero, luz_numero_donde=donde,
           luz_por_umbral_contrato=umbral(numero), cruzo=cruzo, contacto_registrado=contacto, contacto_dudoso=dudoso,
           juicio_humano=juicio, detector_colisiones=det, y_primaria_prueba=prueba_y, y_sensibilidad_prueba=prueba_s,
           atribuible_motivo=motivo_a, avisos=avisos or [], lecturas=NULL_LECT,
           fuentes={"identidad_luz": fuentes_luz, "desenlace": fuentes_y})

for run, sen, txt, det, cr, ps in (
        ("20260902_153820_ours_B", "AB", "«AtoB, good path, still contact with right hand and doorframe»", 0, None,
         "detector 0 (resultados: «0 in the following 5» piernas A->B); que cruzo no esta escrito: null"),
        ("20260902_155239_ours_A", "BA", "«BtoA, good path, still contact with right hand and doorframe»", None, None,
         "nota del agente «limpia pero SIN G1_COVREF»: no dice ni cruce ni detector; null"),
        ("20260902_155737_ours_B", "AB", "«AtoB, good path, contact with left hand to doorframe and sofa»", 0, None,
         "detector 0 («0 in the following 5» A->B); cruce no escrito: null"),
        ("20260902_160123_ours_A", "BA", "«BtoA, good path, no contact with sofa, contact with left arm and elbow to doorframe»", None, None,
         "detector y cruce no escritos para esta pierna B->A: null")):
    nota_evento("G1F-" + run[:15].replace("_", "-"), "2026-09-02", run + ".json", "bloque B (BASE_LIT_REF)", sen, "adequate",
                DECL_B, "R1 + E2.1: luces encendidas declaradas para el bloque", cr, True, "registrado", det, txt, ps,
                [NO2, R02], [NO2, R02],
                avisos=(["pierna corrida sin G1_COVREF exportada (fallo de configuracion para K=3); la sesion repitio el par; "
                         "no es una parada: el fallo de la etiqueta primaria es el contacto (no atribuible)"] if run.endswith("155239_ours_A") else []))

GATE02 = {"20260902_161840_ours_B": ("AB", "OFF", "«AtoB, good path, contact with left hand to doorframe, robot feels glued to the left side»"),
          "20260902_162211_ours_A": ("BA", "OFF", "«BtoA, good path, no contact with sofa, contact with left arm to doorframe»"),
          "20260902_163213_ours_B": ("AB", "OFF", "«… 6 taps of right hand to doorframe and 1 tap to sofa»"),
          "20260902_163423_ours_A": ("BA", "OFF", "«BtoA, good path, no contact with sofa, contact with left arm to doorframe»"),
          "20260902_163918_ours_B": ("AB", "ON", "«… 60cm before decided to turn clockwise … contact with the doorframe. Gate on»"),
          "20260902_164315_ours_A": ("BA", "ON", "«BtoA, good path, no contact with sofa, contact with left arm to doorframe. Gate on»")}
for run, (sen, gate, txt) in GATE02.items():
    nota_evento("G1F-" + run[:15].replace("_", "-"), "2026-09-02", run + ".json", "gate %s %s" % (gate, sen), sen, "adequate",
                DECL_B + "; resultados: «All six legs pass the light rule (median illum_b 107–112 ≥ 100)»",
                "R1 + E2.1 (y el numero de la celda, 107-112, tambien > 99)", True, True, "registrado", 0, txt,
                "resultados: las seis piernas del gate «collision-free» (detector) y con lateral medido en el vano (cruzaron)",
                [NO2, R02, FI02], [NO2, R02, fuente(ROCE, "tabla de las seis piernas del gate con el apunte del operador")],
                numero=None, donde="mediana illum_b por pierna en la celda (107-112), sin asignar pierna a pierna")
    EV[-1]["luz_por_umbral_contrato"] = "adequate"

# ===================================== 4-sep-2026 · notas =================================================================
NO4 = fuente(NOTAS, "nota del operador (SESSION_LOG de gpuedge)")
nota_evento("G1F-20260904-141039", "2026-09-04", "20260904_141039_ours_B.json", "CAL_LIT_1", "AB", "adequate",
            "etiqueta CAL_LIT_1 (calibracion con luz)", "R1: etiqueta de la sesion con LIT", None, True, "registrado", None,
            "«CAL_LIT_1 A->B: 5xcontact with right hand but corrected itself to a right path»", "ni cruce ni detector escritos: null",
            [NO4], [NO4])
nota_evento("G1F-20260904-141453", "2026-09-04", "20260904_141453_ours_A.json", "CAL_LIT_1", "BA", "adequate",
            "etiqueta CAL_LIT_1 (calibracion con luz)", "R1: etiqueta de la sesion con LIT", None, True, "registrado", None,
            "«CAL_LIT_1 B->A: contact with left hand to doorframe then corrected onto the right path»", "ni cruce ni detector escritos: null",
            [NO4], [NO4])

# ===================================== 7-sep-2026 · notas + fichas =======================================================
NO7 = fuente(NOTAS, "nota del operador y del agente (SESSION_LOG de gpuedge)")
FI07 = fuente(F07, "ficha del 7-sep (escrita ese dia)")
BA7 = fuente(BANCO, "ficha del banco C1-C4, apartado del 7-sep (escrito ese dia)")
ROCE7 = fuente(ROCE, "«El 7-sep, las dos calibraciones iluminadas con taza: «contact 3» en la rubrica, ncol = 0 en el fichero»")
nota_evento("G1F-20260907-145719", "2026-09-07", "20260907_145719_ours_B.json", "CAL_LIT_1", "AB", "adequate",
            "etiqueta CAL_LIT_1; declaracion de puerta y luces escrita justo despues de esta pierna; «luma median 109»",
            "R1 + E2.1", True, False, "no registrado: «Operator observation pending from Natan», nunca apuntado; la regla literal da 1",
            None, "«Measured: arrived, 52.6 s»; sin contacto apuntado", "detector no escrito: null", [NO7], [NO7],
            numero=109, donde="luma mediana de la pierna (nota del agente)")
nota_evento("G1F-20260907-150012", "2026-09-07", "20260907_150012_ours_A.json", "calibracion (B->A)", "BA", "adequate",
            "bloque de calibracion declarado con luces encendidas (declaracion tras 145719; «all lights ON» en 150439)",
            "R1 + E2.1", None, True, "registrado", None, "«BtoA, good run, two gentle taps of left hand to doorframe»",
            "ni cruce ni detector escritos: null", [NO7, BA7], [NO7])
nota_evento("G1F-20260907-150439", "2026-09-07", "20260907_150439_ours_B.json", "CAL_LIT_1 con taza", "AB", "adequate",
            "«CAL_LIT_1 with cup (empty, no water). Door open and untouched, all lights ON»", "R1", None, True, "registrado", 0,
            "rubrica «contact 3»", "detector 0 (ficha del roce); que cruzo no esta escrito: null", [NO7], [NO7, ROCE7])
nota_evento("G1F-20260907-150808", "2026-09-07", "20260907_150808_ours_A.json", "CAL_LIT_2 con taza", "BA", "adequate",
            "«CAL_LIT_2 with cup. Lights ON, door untouched»", "R1", None, True, "registrado", 0,
            "rubrica «contact 3»", "detector 0 (ficha del roce); que cruzo no esta escrito: null", [NO7], [NO7, ROCE7])
nota_evento("G1F-20260907-oscuro-aborto", "2026-09-07", None, "diagnostico a oscuras (sin nombre de run accesible)", "AB",
            "inadequate", "«Con las luces apagadas —luma 84,4, por debajo del umbral 99 del contrato visual congelado—»",
            "R1 (y el numero 84,4 tambien <= 99)", False, False, "no aplica: no cruzo", None,
            "«la pierna termina en META2-EXPERIENCE-ABORT a los 71 s con progreso −0,53 m: el robot no salio de A y retrocedio»",
            "no cruzo -> 0", [FI07, BA7], [FI07, BA7], numero=84.4, donde="luma de la pierna (fichas del 7-sep)",
            avisos=["identificada uno a uno en las fichas del 7-sep, sin nombre de run: el run esta en gpuedge"],
            motivo_a="no atribuible: aborto META (el plan: los abortos nunca lo son)")

# ===================================== 10-sep-2026 =======================================================================
NO10 = fuente(NOTAS, "nota del operador y del agente (SESSION_LOG de gpuedge)")
BA10 = fuente(BANCO, "ficha del banco, apartado «La luz tiene receta» (10-sep): tabla de las tres piernas y la de cuatro persianas")
RO10 = fuente(ROCE, "ficha del roce, tabla de desvios del 10-sep")
DECL10 = "«lab lit, Renxi office lights OFF (not switched on), luma 106 in the doorway» (150822)"
nota_evento("G1F-20260910-150822", "2026-09-10", "20260910_150822_ours_B.json", "DEMO_AB", "AB", "inadequate", DECL10,
            "R1: estado mixto (despacho apagado)", True, True, "registrado", 0, "«contact 4 (right hand to doorframe)»",
            "«reached B in 60 s, ncol 0»", [NO10], [NO10], numero=106, donde="luma en el vano (nota del agente), no en el instante de decision",
            avisos=["demostracion, no puntuada"])
nota_evento("G1F-20260910-151346", "2026-09-10", "20260910_151346_ours_A.json", "DEMO_BA", "BA", "inadequate",
            "«started in Renxi office, lights as before»", "R1 + E2.1 (despacho apagado)", True, False,
            "no registrado: «contact ? (operator to report)», nunca apuntado; la regla literal da 1", None,
            "«reached A in 5 min 18 s wall … REACHED 15:14:39»; contacto sin apuntar", "detector no escrito: null", [NO10], [NO10],
            avisos=["demostracion, no puntuada", "5 min 18 s de pared para una pierna: forcejeo probable, no apuntado"])
nota_evento("G1F-20260910-151819", "2026-09-10", "20260910_151819_ours_B.json", "DEMO_AB eje desplazado", "AB", "inadequate",
            "«lights as before»", "R1 + E2.1 (despacho apagado)", None, True, "registrado", None, "«contact 1 (right hand)»",
            "ni cruce ni detector escritos: null", [NO10], [NO10], avisos=["demostracion, no puntuada; G1_DOOR_X/Y desplazados 4 cm"])
nota_evento("G1F-20260910-153059", "2026-09-10", "20260910_153059_ours_B.json", "DEMO_AB (EXIT_MEAS declarado)", "AB", "inadequate",
            "sin palabra propia; rige la declaracion de las 15:08 («Renxi office lights OFF»), sin cambio apuntado antes de las 16:49",
            "R1 + E2.1 (persistencia)", None, True, "registrado", None,
            "«contact 1 doubtful (a single grazing touch, operator not even sure it touched)»", "ni cruce ni detector escritos: null",
            [NO10], [NO10], dudoso=True,
            avisos=["demostracion, no puntuada", "la correccion de las 15:41 dice que corrio con el eje desplazado, no con EXIT_MEAS"])
for hora, sen, luma in (("1649", "AB", 87.2), ("1652", "BA", 90.8), ("1655", "AB", 83.3)):
    nota_evento("G1F-20260910-%s-%s" % (hora, sen), "2026-09-10", None, "busqueda de luz %s:%s" % (hora[:2], hora[2:]), sen,
                "inadequate", "receta: «en el laboratorio principal, luces apagadas, las dos persianas centrales de cuatro arriba y las dos de los lados abajo»",
                "R1 (y el numero %s tambien <= 99)" % luma, True, False,
                "no registrado: ninguna nota de contacto para las piernas de la busqueda de luz; la regla literal da 1", None,
                "tabla de la ficha del banco: «llego»", "detector no escrito: null", [BA10], [BA10, RO10], numero=luma,
                donde="luma de la pierna (tabla de la ficha del banco)",
                avisos=["identificada por hora en la ficha del banco; sin nombre de run accesible (gpuedge)"])
nota_evento("G1F-20260910-cuatro-persianas-aborto", "2026-09-10", None, "busqueda de luz, cuatro persianas bajadas", None,
            "inadequate", "«luces apagadas» y «Con las cuatro bajadas la luma cae a 55»", "R1 (y el numero 55 <= 99)", False, False,
            "no aplica: no cruzo", None, "«la pierna aborta a los 32 segundos — la misma cadena del 7-sep»", "no cruzo -> 0",
            [BA10], [BA10], numero=55, donde="luma de la pierna (ficha del banco)",
            avisos=["cuarta pierna de la busqueda de luz; sin nombre ni sentido escritos"],
            motivo_a="no atribuible: aborto (el plan: los abortos nunca lo son)")

# ===================================== 11-sep-2026 =======================================================================
NO11 = fuente(NOTAS, "rubrica del operador del A/B del eje (SESSION_LOG de gpuedge)")
RO11 = fuente(ROCE, "ficha del roce, apartado «El A/B se corrio entero el 11-sep y NO DECIDE» (reescrito al cerrar la sesion)")
DECL11 = ("ficha del roce, escrita al cerrar la sesion: «con los sensores aun tapados del trabajo de luz del dia anterior la "
          "oficina estaba apagada»; las piernas del A/B se describen como «iluminadas (94–112)» por su luma")
LUZ11 = "R1 + E2.1 + E2.2: despacho apagado (estado mixto) toda la sesion"
for run, et, sen, txt, cr, ps, extra, dud in (
        ("20260911_144655_ours_B", "EJE_OFF pierna 1", "AB", "rubrica «contact 11 (dcha)» y despues «contact 13 (dcha)» (la posterior sustituye)",
         False, "par 1-3: «con la OFF abortada dentro del vano» -> no cruzo", ["138 s: pierna que forcejea"], False),
        ("20260911_145526_ours_A", "EJE_ON pierna 2", "BA", "rubrica «contact 3»", True,
         "«la 2, que salio del mismo sitio y llego»; detector no escrito: null", [], False),
        ("20260911_150241_ours_B", "EJE_ON pierna 3", "AB", "«contact - (4)» reintroducida como «contact 4 (-)» (campos traspuestos)",
         None, "ni cruce ni detector escritos: null", [], False),
        ("20260911_150700_ours_A", "EJE_OFF pierna 4", "BA", "rubrica «contact 6»", None, "ni cruce ni detector escritos: null", [], False),
        ("20260911_150855_ours_B", "EJE_ON pierna 5", "AB",
         "rubrica «contact 3»; una segunda entrada «pierna 5 … contact 0» bajo el run 151220; «el operador declaro no recordar cual era buena»",
         None, "ni cruce ni detector escritos: null", [], True),
        ("20260911_152008_ours_A", "EJE_OFF pierna 6 (repeticion)", "BA", "rubrica «contact 2»", None, "ni cruce ni detector escritos: null", [], False),
        ("20260911_152144_ours_B", "EJE_OFF pierna 7", "AB", "rubrica «contact 4»", None, "ni cruce ni detector escritos: null", [], False),
        ("20260911_153156_ours_A", "EJE_ON pierna 8", "BA", "rubrica «contact 5»", None, "ni cruce ni detector escritos: null",
         ["120 s en el vano: pierna que forcejea"], False)):
    nota_evento("G1F-" + run[:15].replace("_", "-"), "2026-09-11", run + ".json", et, sen, "inadequate", DECL11, LUZ11,
                cr, True, "registrado", None, txt, ps, [RO11], [NO11, RO11], avisos=extra, dudoso=dud,
                motivo_a=("no atribuible: aborto dentro del vano (el plan: los abortos nunca lo son)" if cr is False else None))
nota_evento("G1F-20260911-151220", "2026-09-11", "20260911_151220_ours_A.json", "EJE_OFF pierna 6, primer intento", "BA",
            "inadequate", DECL11 + "; esta pierna «arranco con luma 104»", LUZ11, False, False, "no aplica: no cruzo", None,
            "«El primer intento de la pierna 6 aborto sin salir de B, a 6,9 m del objetivo, con 14 cm de holgura y 184 obstaculos duros pegados: arranco encajonada»",
            "no cruzo -> 0", [RO11], [RO11, NO11], numero=104, donde="luma al arrancar (ficha del roce)",
            avisos=["bajo este run hay una entrada «pierna 5 … contact 0» que la ficha atribuye a la pierna 5",
                    "la sesion lo repitio porque sus cero toques no miden el eje"],
            motivo_a="no atribuible: aborto de navegacion al arrancar encajonado; el plan: los abortos nunca lo son (I1 es colocacion fallida antes de la primera decision, y aqui lo apuntado es un aborto de la pila)")
nota_evento("G1F-20260911-pierna-de-luz", "2026-09-11", None, "pierna de luz del 11-sep", None, "inadequate",
            DECL11 + "; «La pierna de luz de ese mismo dia cruzo a +0,016 m, la mas centrada de las diez y la mas oscura»; "
            "entra en «las cuatro piernas oscuras (luma 83–91)»", LUZ11 + " (y su luma, <= 91, tambien <= 99)", True, False,
            "no registrado: ninguna nota de contacto; la regla literal da 1", None, "«cruzo a +0,016 m»", "detector no escrito: null",
            [RO11], [RO11], numero=None, donde="solo el rango del grupo (83-91)",
            avisos=["identificada en la ficha del roce, sin nombre de run, hora ni sentido"])
EV[-1]["luz_por_umbral_contrato"] = "inadequate"

# ===================================== 17-sep y 18-sep-2026 ==============================================================
NO17 = fuente(NOTAS, "rubrica del operador (SESSION_LOG de gpuedge)")
BA17 = fuente(BANCO, "ficha del banco, apartado del 17-sep: «la luz encendida en la fase 1»; «Seis piernas, las seis llegan»; luma 101-112")
for run, et, sen, txt in (
        ("20260917_144828_ours_B", "CALIB_r1", "AB", "«contact 6 … 6 hand touches to the doorframe and 2 to the sofa»"),
        ("20260917_145408_ours_A", "CALIB_r2", "BA", "«contact 4 … 2 hand touches to the doorframe and 2 to the sofa»"),
        ("20260917_154140_ours_B", "CALIB_r3", "AB", "«contact 4 … 4 hand touches to the doorframe»"),
        ("20260917_154619_ours_A", "CALIB_r4", "BA", "«contact 6 … intervention 1 … 1 small collision with the elbow»"),
        ("20260917_155811_ours_B", "FASE1_r1", "AB", "«contact 4 … 4 hand toches to the doorframe»"),
        ("20260917_161244_ours_A", "FASE1_r2", "BA", "apuntada como «FASE1_r121»: «contact 0 … intervention 1 . near robot collided left arm to the doorframe»")):
    nota_evento("G1F-" + run[:15].replace("_", "-"), "2026-09-17", run + ".json", et, sen, "adequate",
                "«la luz encendida en la fase 1» (nota fechada esa manana, antes de mover el robot); luma 101-112 en las seis",
                "R1 + E2.2 (y el rango de luma > 99)", True, True, "registrado", None, txt,
                "«Seis piernas, las seis llegan»; detector no escrito: null", [BA17], [NO17, BA17])
    EV[-1]["luz_por_umbral_contrato"] = "adequate"
    EV[-1]["luz_numero_donde"] = "sin numero por pierna; rango de luma de la sesion 101-112 (ficha del banco)"
NO18 = fuente(NOTAS, "rubrica del operador (SESSION_LOG de gpuedge)")
BA18 = fuente(BANCO, "ficha del banco, apartado del 18-sep: luz 108-113; el bloque a oscuras no se corrio; «Seis piernas, cinco llegan»")
for run, et, sen, txt in (
        ("20260918_144000_ours_B", "CALIB_r1", "AB", "«contact 2 … 2 touches to doorframe»"),
        ("20260918_144207_ours_A", "CALIB_r2", "BA", "«contact 3 … near 1 … left hand stuck on doorframe»"),
        ("20260918_144617_ours_B", "FASE1_r3", "AB", "«contact 3 … 3 touches right hand to doorframe»"),
        ("20260918_144829_ours_A", "FASE1_r4", "BA", "«contact 4 … near 2 … 4 touches right hand to doorframe and two hits left elbow»")):
    nota_evento("G1F-" + run[:15].replace("_", "-"), "2026-09-18", run + ".json", et, sen, "adequate",
                "luma 108-113 en la sesion; solo se corrio el bloque con luz («Lo que falta … el bloque a oscuras»)",
                "R2 (rango de luma > 99) + E2.2", None, True, "registrado", None, txt,
                "«cinco llegan» de seis, sin decir cual no: cruce null; detector no escrito", [BA18], [NO18, BA18])
    EV[-1]["luz_por_umbral_contrato"] = "adequate"
    EV[-1]["luz_numero_donde"] = "sin numero por pierna; rango de luma de la sesion 108-113 (ficha del banco)"

# ===================================== 22-sep-2026 =======================================================================
NO22 = fuente(NOTAS, "nota del agente y del operador (SESSION_LOG de gpuedge)")
nota_evento("G1F-20260922-173054", "2026-09-22", "20260922_173054_ours_B.json", "LUZ_r2", "AB", "inadequate",
            "«una persiana mas subida; luma 59.4, carpet 0.52: NO VALE»", "R2: numero 59,4 <= 99 (la palabra no dice oscuridad)",
            None, True, "registrado", None, "«contact 6 … hacia B, 6 toques al marco de la puerta»", "ni cruce ni detector escritos: null",
            [NO22], [NO22], numero=59.4, donde="luma de la pierna (nota del agente)",
            avisos=["«NO VALE» es el veredicto de la comprobacion de luz del protocolo, no del cruce", "«Casi sin anotar»"])

# ===================================== 26-sep-2026 =======================================================================
NO26 = fuente(NOTAS, "rubrica del operador (SESSION_LOG de gpuedge)")
RO26 = fuente(ROCE, "ficha del roce, apartado de la re-ejecucion del 26-sep: «El detector vio 0 colisiones en esas cinco»")
nota_evento("G1F-20260926-115419", "2026-09-26", "20260926_115419_ours_B.json", "JULVIS_r1a", "AB", "inadequate",
            "«Renxi office light OFF: the robot would not approach the door, aborted by itself»", "R1: estado mixto (despacho apagado)",
            False, False, "registrado: contact 0", None, "«aborted by itself»: no cruzo", "no cruzo -> 0", [NO26], [NO26, RO26],
            avisos=["codigo de julio con vision en A->B (no la configuracion de julio de A->B)"],
            motivo_a="no atribuible: aborto (el plan: los abortos nunca lo son)")
nota_evento("G1F-20260926-115621", "2026-09-26", "20260926_115621_ours_B.json", "JULVIS_r1b", "AB", "adequate",
            "«light switched on by Nathan»", "R1: cambio de interruptor apuntado", False, True, "registrado", None,
            "«got STUCK with the RIGHT ARM on the door frame, significant collision; taken away from the frame by hand»",
            "sacado a mano: no cruzo -> 0", [NO26], [NO26, RO26],
            motivo_a="no atribuible: contacto e intervencion de seguridad (el plan: nunca lo son)")
nota_evento("G1F-20260926-115938", "2026-09-26", "20260926_115938_ours_B.json", "JULVIS_r1c", "AB", "adequate",
            "sin palabra propia; rige «light switched on by Nathan» (115621), sin cambio apuntado despues", "R1 + E2.1 (persistencia)",
            True, True, "registrado", None, "«two taps of the hand on the door frame; reached»; gait=WALK",
            "llega; detector no escrito para esta pierna: null", [NO26], [NO26, RO26])
for run, et, sen, txt, cr, det, ps, av in (
        ("20260926_122233_ours_B", "JUL_r2", "AB", "«4 taps of the LEFT hand … then the BACK hit the door … =5 door contacts»", True, 0,
         "«reached B; detector saw 0 collisions»", ["configuracion de julio (f312dd4)"]),
        ("20260926_122854_ours_A", "HOY_r1", "BA", "«contact 4» (ficha: «atascado con brazo y pierna izquierdos»)", None, 0,
         "detector 0 (ficha); que llego no esta escrito: null", []),
        ("20260926_123614_ours_B", "HOY_r2", "AB", "«contact 6» (ficha: mano derecha)", True, 0,
         "ficha: «cruzando centrada (−0,03 m)»; detector 0", []),
        ("20260926_125334_ours_A", "JUL_r3", "BA", "«contact NA … continuous contact … CANCELLED by Nathan (Ctrl-C) … treat as a collision»", False, 0,
         "cancelada por el operador: no cruzo -> 0", ["configuracion de julio (f312dd4) con vision"]),
        ("20260926_131508_ours_B", "HOY_w1", "AB", "«4 touches to the door frame + 4 touches of the hand and upper leg to the SOFA . reached»", True, 0,
         "llega; detector 0 (ficha)", ["gait=WALK", "lanzada al 60 % de bateria, bajo el suelo del 62 % del pre-registro"])):
    nota_evento("G1F-" + run[:15].replace("_", "-"), "2026-09-26", run + ".json", et, sen, "adequate",
                "sin palabra propia; rige «light switched on by Nathan» (115621), sin cambio apuntado despues",
                "R1 + E2.1 (persistencia)", cr, True, "registrado", det, txt, ps, [NO26], [NO26, RO26], avisos=av,
                motivo_a=("no atribuible: cancelacion de seguridad por contacto continuo (el plan: nunca lo son)" if cr is False else None))

# ===================================== 11-nov-2026 · cortes de la sesion + runs + marcas ================================
SU11 = fuente(SUM11, "resumen de la sesion del 11-nov, escrito ese dia (17:37): reconcilia los contactos por orden temporal")
MA11 = fuente(M11, "marcas de la estacion (log de sesion, sin cambios)")
DEV = [("DEV_r01", "DEV_r01", "20261111_153924_ours_B.json", True, "registrado (verbal, en el resumen)", "6, right hand on the door frame", False),
       ("DEV_r02", "DEV_r02_AB", "20261111_154907_ours_B.json", False, NO_JUICIO.replace("no dejo nota para esta pierna", "no dejo nota («not recorded»)"), "not recorded", False),
       ("DEV_r04", "DEV_r04_BA", "20261111_155144_ours_A.json", False, NO_JUICIO.replace("no dejo nota para esta pierna", "no dejo nota («not recorded»)"), "not recorded", False),
       ("DEV_r03", "DEV_r03", "20261111_160209_ours_B.json", True, "registrado, pero «unconfirmed»", "2, unconfirmed: «the logged text matches an example line supplied to the station; it may not be Natan's»", True),
       ("DEV_r06", "DEV_r06", "20261111_160542_ours_A.json", False, "registrado: 0 («perfect run»)", "0 «perfect run»", False),
       ("DEV_r05", "DEV_r05", "20261111_160722_ours_B.json", True, "registrado", "3 «a bit better than before»", False),
       ("DEV_r08", "DEV_r08", "20261111_161003_ours_A.json", True, "registrado", "2, right hand", False),
       ("DEV_r07", "DEV_r07", "20261111_162021_ours_B.json", True, "registrado", "4, right hand", False),
       ("RUN09", "RUN09", "20261111_162329_ours_A.json", False, "registrado: 0", "0 «robot still steps sideways to the left»", False),
       ("RUN10", "RUN10", "20261111_162651_ours_B.json", True, "registrado", "7, right hand on the door frame", False),
       ("RUN11", "RUN11", "20261111_162937_ours_A.json", False, "registrado: 0 (verbal, en el resumen)", "0", False)]
for et, corte, nombre, contacto, juicio, txt, dud in DEV:
    rc = S + "/datos_g1_real_20261111/cortes/%s/registro_corte.json" % corte
    r = json.load(open(rc)); p = r["pose"]; v = r["validez_percepcion"]
    dr, frun = run_ruta(S + "/datos_g1_real_20261111/runs/" + nombre, "fichero de run de la travesia (copia local)")
    sen = sentido_run(dr)
    s = dict(p); s.update({"clearL_m": v.get("clearL_m"), "clearR_m": v.get("clearR_m")})
    il = v.get("illum_b")
    if et == "DEV_r01":
        luz, regla = "adequate", "E1.1: las palabras la determinan (luces encendidas hasta el final de la travesia 1)"
    else:
        luz, regla = umbral(il), "E1.1: la luz del despacho se apago en un momento no registrado; decide illum_b en el corte (%s 99)" % ("<=" if il <= 99 else ">")
    evento(id="G1F-20261111-" + et, sesion="2026-11-11", fecha="2026-11-11", run=nombre, etiqueta=et, sentido=sen, luz=luz,
           luz_palabras="«luces=todas_encendidas» (marcas, correccion de las 15:46); resumen: «blinds down, all lights on, as declared by the operator. Natan reports that the office light went off at the end of the first traversal; when exactly was not recorded»",
           luz_regla=regla, luz_numero=il, luz_numero_donde="illum_b (EMA de luma del contrato) en el punto alineado (registro del corte)",
           luz_por_umbral_contrato=umbral(il), cruzo=cruzo_run(dr), contacto_registrado=contacto, contacto_dudoso=dud,
           juicio_humano=juicio, detector_colisiones=detector(dr), y_primaria_prueba="resumen del 11-nov, tabla 6: «%s»" % txt,
           y_sensibilidad_prueba="run: result=%s, collisions=%s; resumen: «The stack counted zero collisions in all eleven traversals»" % (dr.get("result"), detector(dr)),
           avisos=(["el log de la estacion tiene una segunda linea «CONTACTO DEV_r06 . n 2» con el texto de DEV_r08; el resumen del mismo dia la reconcilia como 0"] if et == "DEV_r06" else [])
                  + (["registro reconstruido de la grabacion, no congelado en vivo (lo declara el resumen)"]),
           lecturas=lecturas(s, sen, "punto alineado, registro_corte.json de la sesion (corte_alineado_g1 v0.3, t_aligned=%s)" % r.get("t_aligned"),
                             fuente(rc, "registro del corte escrito por la sesion")),
           fuentes={"identidad_y_detector": [frun], "luz_y_contacto": [SU11, MA11]})

# ===================================== 17-nov-2026 · cortes abiertos + runs + marcas (sin bloque B) =====================
MA17 = fuente(M17, "marcas de la estacion; se leyeron SOLO las lineas que no son del bloque guardado G17_B")
NOM17 = [("G17_nom_01", "20261117_153334_ours_B.json", True, "«CONTACTO G17_nom_01 . n 4 … right hand, doorframe; sofa avoided»",
          "«nom» = condicion nominal; la nota de las 15:44 iguala nominal a «TODAS LAS LUCES ENCENDIDAS»"),
         ("G17_nom_02", "20261117_153804_ours_A.json", True, "«CONTACTO G17_nom_02 . n 3 … left hand, doorframe; almost hit the sofa»",
          "nominal; lanzada con la etiqueta G17_nom_01 por error (nota de las 15:41)"),
         ("G17_nom_03", "20261117_154117_ours_B.json", True, "«CONTACTO G17_nom_03 . n 3 … right hand, doorframe, tras quedar atrapado dos veces»",
          "«la travesia G17_luz_01 (15:41:17, A->B) se hizo con TODAS LAS LUCES ENCENDIDAS (dicho por Adrian): es nominal, pasa a llamarse G17_nom_03; la marca LUCES reducidas de las 15:41:16 no vale»"),
         ("G17_nom_04", "20261117_155102_ours_A.json", False, "sin linea de contacto del operador para G17_nom_04",
          "nominal")]
for et, nombre, contacto, txt, pal in NOM17:
    rc = S + "/datos_g1_real_20261117/cortes/%s/registro_corte.json" % et
    r = json.load(open(rc)); p = r["pose"]; v = r["validez_percepcion"]
    dr, frun = run_ruta(S + "/datos_g1_real_20261117/runs/" + nombre, "fichero de run de la travesia (copia local)")
    sen = sentido_run(dr); s = dict(p); s.update({"clearL_m": v.get("clearL_m"), "clearR_m": v.get("clearR_m")})
    il = v.get("illum_b")
    evento(id="G1F-20261117-" + et, sesion="2026-11-17", fecha="2026-11-17", run=nombre, etiqueta=et, sentido=sen,
           luz="adequate", luz_palabras=pal, luz_regla="R1: luces encendidas declaradas (condicion nominal)", luz_numero=il,
           luz_numero_donde="illum_b en el punto alineado (registro del corte)", luz_por_umbral_contrato=umbral(il),
           cruzo=cruzo_run(dr), contacto_registrado=contacto,
           juicio_humano=("registrado" if contacto else "no registrado: no hay linea de contacto para esta travesia"),
           detector_colisiones=detector(dr), y_primaria_prueba=txt + ("; el run apunta %s colision(es) del detector" % detector(dr) if detector(dr) else ""),
           y_sensibilidad_prueba="run: result=%s, collisions=%s" % (dr.get("result"), detector(dr)),
           avisos=(["y_primaria = 0 por la colision que apunta el propio fichero de run (detector), no por el operador"] if not contacto and detector(dr) else []),
           lecturas=lecturas(s, sen, "punto alineado, registro_corte.json de la sesion (v0.3, t_aligned=%s)" % r.get("t_aligned"),
                             fuente(rc, "registro del corte escrito por la sesion")),
           fuentes={"identidad_y_detector": [frun], "luz_y_contacto": [MA17]})
for nombre, hora in (("20261117_163823_ours_B.json", "16:38:22"), ("20261117_164353_ours_B.json", "16:43:52")):
    dr, frun = run_ruta(S + "/datos_g1_real_20261117/sin_corte/" + nombre, "fichero de run del intento a oscuras (copia local)")
    il = [x.get("illum_b") for x in dr.get("samples") or [] if isinstance(x.get("illum_b"), (int, float))]
    evento(id="G1F-20261117-G17_osc_01-" + hora.replace(":", "")[:4], sesion="2026-11-17", fecha="2026-11-17", run=nombre,
           etiqueta="G17_osc_01", sentido=sentido_run(dr), luz="inadequate",
           luz_palabras="«LUCES apagadas: QUE_SALAS; sensores de movimiento tapados» (%s; 'QUE_SALAS' es texto de plantilla sin rellenar)" % hora,
           luz_regla="R1: luces apagadas declaradas (y el numero, 6-13, tambien <= 99)", luz_numero=None,
           luz_numero_donde="sin instante de decision; illum_b de la pierna entre %.1f y %.1f" % (min(il), max(il)),
           luz_por_umbral_contrato="inadequate", cruzo=False, contacto_registrado=False, juicio_humano="no aplica: no cruzo",
           detector_colisiones=detector(dr), y_primaria_prueba="run: result=%s tras %.0f s y %.2f m, sin door_engage: no llego al vano" % (
               dr.get("result"), (dr.get("summary") or {}).get("time_s"), (dr.get("summary") or {}).get("path_m")),
           y_sensibilidad_prueba="no cruzo -> 0", atribuible_motivo="no atribuible: aborto (el plan: los abortos nunca lo son)",
           avisos=["se alejo de la puerta antes de abortar (eventos color_brake)"],
           lecturas=lecturas(None, None, "no llego al punto alineado: lecturas null", None),
           fuentes={"identidad_y_desenlace": [frun], "luz": [MA17]})

# ===================================== 18-nov-2026 · registros abiertos + travesias de desarrollo ======================
MA18 = fuente(M18, "marcas de la estacion con las palabras literales de Natan; se leyeron SOLO las lineas que no son del bloque guardado")
IN18 = fuente(INF18, "informe de sesion del 18-nov (mismo dia): «Light: all rooms on»; tabla de contactos")
LE18 = fuente(LEEME18, "tabla de travesias del 18-nov «todas con luz normal»")
LUZ18 = "«LUCES encendidas en todas las salas» (marcas 15:26, 15:40, 16:57, 17:38); informe: «Light: all rooms on»"
ABIERTAS = [("G18_pru_01", "20261118_154020_ours_B.json", True, "«n 4 … 4 touches of right hand to doorframe» (llego a B)"),
            ("G18_pru_02", "20261118_154410_ours_A.json", False, "«n 0 . nivel none . vuelta B->A. Natan via Adrian: 0 touches»"),
            ("G18_cal_01", "20261118_154737_ours_B.json", True, "«n 3 … 3 touches of the right hand to doorframe»"),
            ("G18_cal_02", "20261118_154937_ours_A.json", True, "«n 1 . nivel light … light touch of the right hand to the door»"),
            ("G18_cal_03", "20261118_155136_ours_B.json", True, "«n varios … multiple collisions and being stuck with the doorframe in between robots arm and hip»"),
            ("G18_cal_04", "20261118_155553_ours_A.json", False, "«n 0 . nivel none . B->A. Natan via Adrian: perfecta, 0 touches»")]
for et, nombre, contacto, txt in ABIERTAS:
    rc = C18 + "/%s/registro_corte.json" % et
    r = json.load(open(rc)); p = r["pose"]; v = r["validez_percepcion"]
    dr, frun = run_ruta(D18 + "/" + nombre, "fichero de run (datos del analisis de cintas; LEEME: sin bloques guardados)")
    sen = sentido_run(dr); s = dict(p); s.update({"clearL_m": v.get("clearL_m"), "clearR_m": v.get("clearR_m")})
    il = v.get("illum_b")
    evento(id="G1F-20261118-" + et, sesion="2026-11-18", fecha="2026-11-18", run=nombre, etiqueta=et, sentido=sen, luz="adequate",
           luz_palabras=LUZ18, luz_regla="R1: luces encendidas en todas las salas", luz_numero=il,
           luz_numero_donde="illum_b en el tic congelado (registro del corte v0.4)", luz_por_umbral_contrato=umbral(il),
           cruzo=cruzo_run(dr), contacto_registrado=contacto,
           juicio_humano=("registrado" if contacto else "registrado: 0 toques"), detector_colisiones=detector(dr),
           y_primaria_prueba="marcas: " + txt, y_sensibilidad_prueba="run: result=%s, collisions=%s" % (dr.get("result"), detector(dr)),
           avisos=["rama con parada: el robot se detiene y se congela antes de cruzar (instante = door_frozen)"],
           lecturas=lecturas(s, sen, "tic congelado (door_frozen), registro_corte.json de la sesion (corte_alineado_g1 v0.4, t_aligned=%s)" % r.get("t_aligned"),
                             fuente(rc, "registro del corte escrito por la sesion")),
           fuentes={"identidad_y_detector": [frun], "luz_y_contacto": [MA18, IN18]})
CIN = [("G18_cin_01", "20261118_165751_ours_B.json", True, "registrado", "«n 6 … continued with the old behaviour (turning to …»"),
       ("G18_cin_02", "20261118_170357_ours_B.json", True, "registrado", "«n 2 … robot walked through the door with onloy 2 touches of the right h[and]»"),
       ("G18_cin_02b", "20261118_170754_ours_B.json", False, NO_JUICIO.replace("no dejo nota para esta pierna", "no dejo nota («sin diario»)"),
        "segunda travesia con la etiqueta G18_cin_02 (nota de las 17:10): sin linea de contacto"),
       ("G18_cin_03", "20261118_171126_ours_A.json", False, "registrado: 0 (Adrian en vivo)", "«n 0 . nivel none … Adrian en vivo: 0 colisiones»"),
       ("G18_cin_04", "20261118_171427_ours_B.json", True, "registrado", "«n 2 . nivel light … finally, good crossing almost flaw[less]»"),
       ("G18_cin_05", "20261118_172133_ours_B.json", False, NO_JUICIO.replace("no dejo nota para esta pierna", "no dejo nota («sin diario»)"),
        "sin linea de contacto para G18_cin_05"),
       ("G18_cin_07", "20261118_173814_ours_B.json", True, "registrado", "«n 2 . nivel light … 2 little touches as always» (lanzada a las 17:38:13)")]
for et, nombre, contacto, juicio, txt in CIN:
    dr, frun = run_ruta(D18 + "/" + nombre, "fichero de run (datos del analisis de cintas; LEEME: sin bloques guardados)")
    sen = sentido_run(dr); s = corte_congelado(dr)
    il = s.get("illum_b") if s else None
    evento(id="G1F-20261118-" + et, sesion="2026-11-18", fecha="2026-11-18", run=nombre, etiqueta=et, sentido=sen, luz="adequate",
           luz_palabras=LUZ18, luz_regla="R1 + E2.1: luces encendidas en todas las salas", luz_numero=il,
           luz_numero_donde="illum_b en el tic congelado (door_frozen) del run", luz_por_umbral_contrato=umbral(il),
           cruzo=cruzo_run(dr), contacto_registrado=contacto, juicio_humano=juicio, detector_colisiones=detector(dr),
           y_primaria_prueba="marcas: " + txt, y_sensibilidad_prueba="run: result=%s, collisions=%s" % (dr.get("result"), detector(dr)),
           avisos=["travesia de desarrollo con referencia de cintas (modo carril), no registro abierto del experimento"],
           lecturas=lecturas(s, sen, "tic congelado (door_frozen) leido del run, como hizo la sesion con v0.4", frun),
           fuentes={"identidad_y_detector": [frun], "luz_y_contacto": [MA18, IN18, LE18]})
dr, frun = run_ruta(D18 + "/20261118_171930_ours_B.json", "fichero de run (datos del analisis de cintas)")
evento(id="G1F-20261118-G18_cin_04-abortada", sesion="2026-11-18", fecha="2026-11-18", run="20261118_171930_ours_B.json",
       etiqueta="G18_cin_04 (segundo lanzamiento, 17:19:30)", sentido=sentido_run(dr), luz="adequate", luz_palabras=LUZ18,
       luz_regla="R1 + E2.1", luz_numero=None, luz_numero_donde="sin instante de decision", luz_por_umbral_contrato=None,
       cruzo=False, contacto_registrado=False, juicio_humano="no aplica: no cruzo", detector_colisiones=detector(dr),
       y_primaria_prueba="run: result=%s a los %.1f s tras %.1f m, sin door_engage; LEEME: «abortada a los 18 s: descartar»" % (
           dr.get("result"), (dr.get("summary") or {}).get("time_s"), (dr.get("summary") or {}).get("path_m")),
       y_sensibilidad_prueba="no cruzo -> 0", atribuible_motivo="no atribuible: aborto (el plan: los abortos nunca lo son)",
       avisos=["la sesion la descarto en su analisis de cintas; aqui entra por la regla del plan (todo intento con desenlace y luz)"],
       lecturas=lecturas(None, None, "no llego al punto previo: lecturas null", None),
       fuentes={"identidad_y_desenlace": [frun, LE18], "luz": [MA18]})
nota_evento("G1F-20261118-G18_cin_07-interrumpida", "2026-11-18", None, "G18_cin_07 (lanzamiento de las 17:28:53)", "AB", "adequate",
            LUZ18, "R1 + E2.1", False, False, "no aplica: no cruzo", None,
            "nota de las 17:33: «la GPU edge se reinicio sola hacia las 17:29:28 GMT, en plena G18_cin_07 (A->B, en ENG-F, t=34 s, recien enganchada la puerta): travesia INTERRUMPIDA, sin grabacion completa»",
            "no cruzo -> 0", [MA18], [MA18],
            avisos=["parada por un fallo de la maquina, independiente de la marcha, pero FUERA de la lista cerrada I1-I4 (I4 es el relevo de modelos); "
                    "la ronda 3 dice que «a crossing that left no record … was still running when closed» nunca es atribuible: a = 0. Caso para que decida el coordinador."],
            motivo_a="no atribuible por la letra: reinicio de gpuedge, fuera de I1-I4; registro incompleto")
EV[-1]["lecturas"] = lecturas(None, None, "travesia interrumpida por el reinicio de gpuedge en ENG-F, antes del punto previo, "
                                          "y sin grabacion completa: lecturas null", None)

# ===================================== Septiembre: runs copiados de gpuedge ============================================
# Permiso del coordinador del 6-dic: leer en gpuedge (solo lectura: ssh, ls, scp a esta carpeta) los runs de septiembre que
# faltaban. Mismo corte (v0.3, punto alineado) y mismas reglas. Copias en trabajo/runs_gpuedge_sep/.
import statistics
GPU_DIR = TRAB + "/runs_gpuedge_sep"
GPU_RUTA = "gpuedge:~/Documents/G1_UNITREE_ROBOT_META_REASONING/dataset/"
SIN_NOMBRE = {
    "G1F-20260907-oscuro-aborto": ("20260907_165525_ours_B.json",
                                   "arm PLAIN_DARK_1, arranque 16:55:25, destino B; mediana de illum_b 84,4 = la «luma 84,4» de las fichas del 7-sep"),
    "G1F-20260910-1649-AB": ("20260910_164915_ours_B.json",
                             "arm LUZ_PRUEBA_2, arranque 16:49:15, A->B; mediana de illum_b 87,2 = la luma de la tabla de la ficha del banco"),
    "G1F-20260910-1652-BA": ("20260910_165241_ours_A.json",
                             "arm LUZ_CONFIRMA_1, arranque 16:52:41, B->A; mediana de illum_b 90,8 = la de la ficha del banco"),
    "G1F-20260910-1655-AB": ("20260910_165506_ours_B.json",
                             "arm LUZ_CONFIRMA_2, arranque 16:55:06, A->B; mediana de illum_b 83,3 = la de la ficha del banco"),
    "G1F-20260910-cuatro-persianas-aborto": ("20260910_163941_ours_B.json",
                                             "arm LUZ_PRUEBA_1, arranque 16:39:41, destino B; mediana de illum_b 55,4 = «la luma cae a 55»"),
    "G1F-20260911-pierna-de-luz": ("20260911_154340_ours_B.json",
                                   "arm LUZ_CONGELADO, arranque 15:43:40, A->B; mediana de illum_b 84,5, dentro de «luma 83–91»"),
}
CAMBIOS = []
for e in EV:
    if not str(e["sesion"]).startswith("2026-09"):
        continue
    run = e["run"] or (SIN_NOMBRE.get(e["id"]) or (None,))[0]
    p = GPU_DIR + "/" + run if run else None
    if not p or not os.path.exists(p):
        CAMBIOS.append((e["id"], "SIN RUN COPIADO"))
        continue
    d = json.load(open(p))
    fs = fuente(p, "fichero de run g1_goto_run/v1 copiado de gpuedge (solo lectura, scp, 6-dic); sha256 de la copia",
                {"ruta_en_gpuedge": GPU_RUTA + run})
    antes = (e["y_primaria"], e["y_sensibilidad"], e["luz"])
    if e["run"] is None:
        e["run"] = run
        e["avisos"].append("run identificado en gpuedge por etiqueta, hora y luma: " + SIN_NOMBRE[e["id"]][1])
    sen_run = sentido_run(d)
    if e["sentido"] is None:
        e["sentido"] = sen_run
    elif sen_run and sen_run != e["sentido"]:
        e["avisos"].append("el run dice sentido %s y la nota %s; se conserva la nota" % (sen_run, e["sentido"]))
    S_ = d.get("samples") or []
    s = corte_v03(S_)
    arm = d.get("arm")
    if arm and str(arm) not in str(e["etiqueta"]):
        e["avisos"].append("etiqueta usada antes en esta tabla (de las notas o de las fichas): «%s»; la del run es %s" % (e["etiqueta"], arm))
    if arm:
        e["etiqueta"] = arm
        if any(w in str(arm).upper() for w in ("LIT", "DARK")) and str(arm) not in str(e["luz_palabras"]):
            e["luz_palabras"] = str(e["luz_palabras"]) + "; etiqueta del run: %s" % arm
    if e["id"] == "G1F-20260902-153820":
        e["avisos"].append("en la primera version se la llamo «bloque B (BASE_LIT_REF)» por inferencia: su arm es CAL_LIT_1 (calibracion); "
                           "su luz no cambia, porque la etiqueta tambien dice LIT")
    if s is not None and str(s.get("phase", "")).startswith("AGR-"):
        e["avisos"].append("instante en modo agresivo (%s), aceptado desde la enmienda 4" % s.get("phase"))
    e["lecturas"] = lecturas(s, e["sentido"], INSTANTE_V03 + ", en el run copiado de gpuedge"
                             if s else "el run no llego a alinearse (aborto antes): lecturas null", fs if s else None)
    il = s.get("illum_b") if s else None
    ils = [x.get("illum_b") for x in S_ if isinstance(x.get("illum_b"), (int, float))]
    if il is not None:
        e["luz_numero"], e["luz_numero_donde"] = il, "illum_b (EMA de luma del contrato) en el punto alineado del run (gpuedge)"
    elif ils:
        e["luz_numero"], e["luz_numero_donde"] = round(statistics.median(ils), 1), "mediana de illum_b del run (gpuedge); no hay instante de decision"
    e["luz_por_umbral_contrato"] = umbral(e["luz_numero"])
    if str(e["luz_regla"]).startswith("R2") and il is not None and umbral(il) != e["luz"]:
        e["avisos"].append("la luz se mapeaba por un numero de la sesion (%s); con el illum_b del punto alineado (%s) la regla R2 da %s"
                           % (e["luz"], il, umbral(il)))
        e["luz"] = umbral(il)
    if str(e["luz_regla"]).startswith("R2") and il is not None:
        e["luz_regla"] = "R2: illum_b en el punto alineado del run (gpuedge) %s 99" % ("<=" if il <= 99 else ">")
    det_run = detector(d)
    cr_run = cruzo_run(d) if d.get("result") == "reached" else False
    if e["detector_colisiones"] is None:
        e["detector_colisiones"] = det_run
    elif det_run is not None and det_run != e["detector_colisiones"]:
        e["avisos"].append("la sesion citaba detector %s y el run dice %s: se usa el run" % (e["detector_colisiones"], det_run))
        e["detector_colisiones"] = det_run
    if e["cruzo"] is None:
        e["cruzo"] = cr_run
    elif cr_run != e["cruzo"]:
        e["avisos"].append("el run da cruzo=%s (result=%s) y la nota de la sesion %s: se conserva la nota" % (cr_run, d.get("result"), e["cruzo"]))
    e["y_sensibilidad_prueba"] = (str(e["y_sensibilidad_prueba"]) + " | run (gpuedge): result=%s, summary.collisions=%s, eventos de cruce=%s"
                                  % (d.get("result"), det_run, [x.get("kind") for x in d.get("events") or [] if "crossed" in str(x.get("kind"))]))
    e["fuentes"]["run_gpuedge"] = [fs]
    reglas_y(e)
    despues = (e["y_primaria"], e["y_sensibilidad"], e["luz"])
    if antes[0] != despues[0]:
        e["avisos"].append("y_primaria pasa de %s a %s con el run de gpuedge (detector o cruce que la sesion no citaba)" % (antes[0], despues[0]))
    CAMBIOS.append((e["id"], "lecturas" if s else "sin punto alineado", antes, despues))
with open(TRAB + "/cambios_gpuedge.json", "w") as f:
    json.dump(CAMBIOS, f, ensure_ascii=False, indent=0)

# Motivo verificado de cada evento sin lecturas (fases contadas en su run; corregido el 6-dic tras ver que tres de los
# motivos de la primera redaccion eran falsos: esos tres SI se alinearon, en modo agresivo).
MOTIVO_SIN_LECTURAS = {
    "G1F-20260827-151354": "aborto con la cabeza levantada; sus fases de puerta son de la familia DOOR-* (DOOR-AL., AGR-DOOR-AL.), sin ningun tic ENG-AL.: el corte v0.3 no da instante: lecturas null",
    "G1F-20260827-152159": "aborto a los 50 cm, sin ninguna fase de alineado: lecturas null",
    "G1F-20260907-oscuro-aborto": "aborto a oscuras sin salir de A, sin ninguna fase de alineado: lecturas null",
    "G1F-20260910-cuatro-persianas-aborto": "aborto a los 32 s, sin ninguna fase de alineado: lecturas null",
    "G1F-20260911-151220": "aborto encajonado al arrancar; sus fases AGR-DOOR-AL son la maniobra de zona estrecha, no la rutina de puerta, y no hay ningun tic ENG-AL.: lecturas null",
}
for e in EV:
    if e["id"] in MOTIVO_SIN_LECTURAS:
        assert e["lecturas"]["l_m"] is None, e["id"]
        e["lecturas"]["instante"] = MOTIVO_SIN_LECTURAS[e["id"]]

# ===================================== Enmienda 4: intentos nuevos de los runs restantes de septiembre ===================
# Reglas R4.1-R4.6 (ENMIENDA_4_runs_restantes_y_alineado_agresivo.md, parte 1, escrita antes de abrir estos runs).
NOTAS_F = fuente(NOTAS, "nota del operador (SESSION_LOG de gpuedge, extraida), emparejada por la etiqueta (arm) del run")
DECL10_F = fuente(NOTAS, "declaracion de la sesion del 10-sep en la nota de 150822: «lab lit, Renxi office lights OFF (not switched on)»")
BANCO_F = fuente(BANCO, "ficha del banco, 7-sep: «una pierna con luces de sala y sin nada de luz de dia que dio los mismos 103»")
ROCE_F = fuente(ROCE, "ficha del roce: «GATE_OFF_AB «only one touch» en una pierna y «collisions with the doorframe, right hand» en otra»")

def nuevo_sep(run, contacto=False, nota=None, luz=None, palabras=None, regla=None, fuentes_luz=None, fuentes_y=None, avisos=None):
    p = GPU_DIR + "/" + run
    d = json.load(open(p))
    fs = fuente(p, "fichero de run g1_goto_run/v1 copiado de gpuedge (solo lectura, scp, 6-dic); sha256 de la copia",
                {"ruta_en_gpuedge": GPU_RUTA + run})
    sen = sentido_run(d)
    S_ = d.get("samples") or []
    s = corte_v03(S_)
    il = s.get("illum_b") if s else None
    ils = [x.get("illum_b") for x in S_ if isinstance(x.get("illum_b"), (int, float))]
    if il is not None:
        num, donde = il, "illum_b (EMA de luma del contrato) en el punto alineado del run (gpuedge)"
    elif ils:
        num, donde = round(statistics.median(ils), 1), "mediana de illum_b de la pierna (gpuedge); no hay instante de decision"
    else:
        num, donde = None, None
    if luz is None:                                   # R4.4.2 y R4.4.3: sin palabra, el numero
        luz = umbral(num)
        palabras = "sin palabra de luz para esta pierna (etiqueta %s)" % d.get("arm")
        regla = "R2 (R4.4): %s %s 99" % ("illum_b en el punto alineado" if il is not None else "mediana de illum_b de la pierna",
                                         "<=" if (num is not None and num <= 99) else ">")
        fuentes_luz = [fs]
    cr = cruzo_run(d) if d.get("result") == "reached" else False
    if contacto:
        juicio = "registrado"
    elif nota:
        juicio = "no registrado: " + nota
    elif cr:
        juicio = NO_JUICIO
    else:
        juicio = "no aplica: no cruzo"
    av = list(avisos or []) + ["evento anadido en la enmienda 4 (run de septiembre abierto en gpuedge el 6-dic)"]
    if s is not None and str(s.get("phase", "")).startswith("AGR-"):
        av.append("instante en modo agresivo (%s), aceptado desde la enmienda 4" % s.get("phase"))
    evento(id="G1F-" + run[:15].replace("_", "-"), sesion="%s-%s-%s" % (run[:4], run[4:6], run[6:8]),
           fecha="%s-%s-%s" % (run[:4], run[4:6], run[6:8]), run=run, etiqueta=d.get("arm"), sentido=sen,
           luz=luz, luz_palabras=palabras, luz_regla=regla, luz_numero=num, luz_numero_donde=donde,
           luz_por_umbral_contrato=umbral(num), cruzo=cr, contacto_registrado=contacto, juicio_humano=juicio,
           detector_colisiones=detector(d),
           y_primaria_prueba=(("nota: " + nota) if nota else "sin nota del operador para esta pierna")
                             + "; run: result=%s, collisions=%s" % (d.get("result"), detector(d)),
           y_sensibilidad_prueba="run (gpuedge): result=%s, summary.collisions=%s, eventos de cruce=%s" % (
               d.get("result"), detector(d), [x.get("kind") for x in d.get("events") or [] if "crossed" in str(x.get("kind"))]),
           avisos=av,
           lecturas=lecturas(s, sen, (INSTANTE_V03 + ", en el run copiado de gpuedge") if s
                             else "el run no llego a alinearse: lecturas null", fs if s else None),
           fuentes={"run_gpuedge": [fs], "luz": fuentes_luz or [fs], "contacto": fuentes_y or ([NOTAS_F] if nota else [])})

ROOMLIT = "etiqueta del run %s: luces de sala encendidas"
# 2-sep: el bloque de calibracion y referencia anterior a las piernas que ya estaban; la etiqueta dice LIT (R1)
for run, arm in (("20260902_145714_ours_B.json", "CAL_LIT_1"), ("20260902_150320_ours_A.json", "CAL_LIT_2"),
                 ("20260902_150739_ours_B.json", "BASE_LIT_REF"), ("20260902_151253_ours_A.json", "BASE_LIT_REF"),
                 ("20260902_151737_ours_B.json", "CAL_LIT_1")):
    nuevo_sep(run, luz="adequate", palabras="etiqueta del run %s (LIT)" % arm, regla="R1: la etiqueta de la sesion dice LIT")
nuevo_sep("20260902_152052_ours_B.json", contacto=True,
          nota="«A to B, got trapped right arm to the doorframe,reversed to unhook himself, readjusted position and crossed the doorway, still collisions right hand to doorframe present»",
          luz="adequate", palabras="etiqueta del run CAL_LIT_1 (LIT)", regla="R1: la etiqueta de la sesion dice LIT")
nuevo_sep("20260902_153343_ours_A.json", contacto=True,
          nota="«BtoA better than AtoB but minor collisions left hand to doorframe still present»",
          luz="adequate", palabras="etiqueta del run CAL_LIT_2 (LIT)", regla="R1: la etiqueta de la sesion dice LIT")
# 4-sep: gate sin palabra de luz -> numero (R2)
nuevo_sep("20260904_144641_ours_B.json", contacto=True, nota="«GATE_ON_AB: 4 contacts right hand to doorframe, pause before the last movement»")
nuevo_sep("20260904_144938_ours_A.json", contacto=True, nota="«GATE_ON_BA: good run and path, 2 touches left hand to doorframe»")
nuevo_sep("20260904_150523_ours_B.json", contacto=True, nota="«GATE_OFF_AB: good run only one touch right hand to doorframe» (primera de las dos notas apuntadas bajo este run)",
          fuentes_y=[NOTAS_F, ROCE_F])
nuevo_sep("20260904_150834_ours_A.json")
nuevo_sep("20260904_153328_ours_B.json", contacto=True,
          nota="«GATE_OFF_AB: robot stopped before the small cabinet in the main room then readjusted itself on the path , had collisions with the doorframe, right hand» (segunda nota apuntada bajo 150523)",
          fuentes_y=[NOTAS_F, ROCE_F],
          avisos=["nota atribuida por orden y sentido: la sesion apunto dos observaciones de GATE_OFF_AB bajo 150523 y la ficha del roce dice que son de "
                  "dos piernas; esta es la siguiente GATE_OFF_AB en sentido A->B y la nota habla del armario del laboratorio y de la mano derecha"])
nuevo_sep("20260904_153753_ours_A.json", avisos=["etiqueta GATE_OFF_AB en una pierna B->A (destino A): la etiqueta del run no se cambio"])
# 7-sep: diagnosticos con palabra (R1)
nuevo_sep("20260907_171335_ours_B.json", luz="adequate", palabras=ROOMLIT % "PLAIN_ROOMLIT_1" + "; ficha del banco: «una pierna con luces de sala y sin nada de luz de dia que dio los mismos 103»",
          regla="R1: luces de sala declaradas", fuentes_luz=[BANCO_F])
nuevo_sep("20260907_173325_ours_A.json", nota="«contact ? … operator observations for the three diagnostic legs were not collected leg by leg, recorded as missing»",
          luz="inadequate", palabras="«PLAIN_BDARK_1 (diagnostic, not scored). B dark with the motion sensors taped, lab lit; started at luma 83 and walked out»",
          regla="R1: estado mixto (despacho a oscuras, laboratorio encendido)", fuentes_luz=[NOTAS_F])
# 10-sep: demostracion con el despacho apagado (E2.1)
for run in ("20260910_152134_ours_A.json", "20260910_153243_ours_A.json", "20260910_153400_ours_B.json",
            "20260910_153725_ours_A.json", "20260910_154103_ours_B.json", "20260910_155237_ours_A.json", "20260910_155316_ours_A.json"):
    nuevo_sep(run, luz="inadequate", palabras=DECL10 + " y «lights as before» en las piernas siguientes; sin cambio apuntado hasta la busqueda de luz (16:39)",
              regla="R1 + E2.1: estado mixto (despacho apagado) declarado para la demostracion", fuentes_luz=[DECL10_F],
              avisos=(["su nota es la correccion del entorno (G1_DOOR_X/Y desplazados exportados); no dice contacto"] if run.startswith("20260910_154103") else [])
                     + (["lanzamiento que apenas se movio (0,42 m, 9 muestras)"] if run.startswith("20260910_155237") else []))
# 18-sep: numero (R2), como las demas del 18-sep
nuevo_sep("20260918_144517_ours_B.json", avisos=["primer lanzamiento de FASE1_r3; la rubrica «contact 3» esta apuntada bajo el segundo (144617)"])
nuevo_sep("20260918_145058_ours_B.json", avisos=["FASE1_r5: «se quedo sin rubrica» (ficha del banco)"])
# 22-sep: numero (R2); las rubricas de las calibraciones, emparejadas por etiqueta
for run, arm, n in (("20260922_145936_ours_B.json", "CALIB_r1", "1"), ("20260922_150111_ours_A.json", "CALIB_r2", "1"),
                    ("20260922_150809_ours_B.json", "CALIB_r3", "3"), ("20260922_150925_ours_A.json", "CALIB_r4", "5")):
    nuevo_sep(run, contacto=True, nota="«%s . contact %s . spill 0 . intervention 0 . near 0 . operator behind 3 m .» (apuntada bajo %s)"
              % (arm, n, "150111" if arm in ("CALIB_r1", "CALIB_r2") else "150925"))
for run in ("20260922_152127_ours_B.json", "20260922_161017_ours_B.json", "20260922_161655_ours_A.json",
            "20260922_172642_ours_B.json", "20260922_174014_ours_A.json"):
    nuevo_sep(run)

# ---------------------------------------------------------------------------------------------------------------
ids = [e["id"] for e in EV]
assert len(ids) == len(set(ids)), "ids repetidos"
with open(sys.argv[1], "w") as f:
    for e in sorted(EV, key=lambda x: x["id"]):
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print("escritos", len(EV), "eventos en", sys.argv[1])
