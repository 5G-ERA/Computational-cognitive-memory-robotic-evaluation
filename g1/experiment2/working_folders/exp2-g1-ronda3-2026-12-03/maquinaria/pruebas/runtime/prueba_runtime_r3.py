#!/usr/bin/env python3
"""Pruebas del runtime de la ronda 3 (maquinaria/runtime) · 3-dic-2026. Sin modelos, sin red, sin gpuedge.

  1. REGRESIÓN del estado (a): en las 20 poses de calibración de S3, el estado de la planta de la ronda 3 da, con la huella del
     Summit, las holguras de la ronda 2 (la vista de 20 y la planta de la ronda 2 con su MapaNav), y con la caja del G1, las de
     eventos_S3.jsonl. Tolerancias fijadas ANTES de correr: G1 0 (mismo cálculo, mismas poses); Summit frente a la vista
     ±0,0001 m (la de eventos_ronda3.py); Summit frente a la planta de la ronda 2, 0.
  2. Guarda común y «colocable» con la caja del G1 (a), y que un MapaNav a secas no se acepta.
  3. El relevo (b): respuesta, tope, id distinto, id repetido, respuesta a medio escribir, huérfanas.
  4. La traducción de la decisión a Cross / Target / Abort (b).
  5. Ningún tope entre colocar y decidir (c): lista de relojes y topes, y prueba con reloj falso (el modelo «piensa» 1000 s).
  6. Ensayo en seco del bucle con el gemelo de juguete y relevo_falso.py (c), con el comun/ REAL (la copia del despliegue, la
     del acta), una liberación v2 y una calibración de S3 SINTÉTICAS que pasan sus validadores, y la regla de 0 candidatos.
  7. La parada nueva: dos fallos seguidos del relevo (código 6).
  8. El acta (d): la acepta con su sha; la rechaza con otro sha, con un fichero cambiado o de más; sin --seco no corre con huecos;
     comun/ ya no es un hueco y su copia es igual que maquinaria/comun.
  9. La repetición (2) sobre el registro del ensayo en seco: 0 diferencias; y en un registro tocado a propósito, las 4 que se tocaron.
 10. comun/: el del despliegue y el de maquinaria/ dan la misma base; uno sin las funciones del contrato para el bucle (código 9).
 11. El guion de análisis (runtime/analiza_r3.py, M8): filas sintéticas → los números de la admisión, por sus dos lados.
 12. La regla escrita de atribución en el bucle (comun/atribucion.py, decisión 1): los motivos de comprueba_cruce, atribuye y la
     repetición única con «sin dato» al relanzar; y las anclas de la corrida de verdad (preregistro, dominio, TOL_COLOCA).
Tras la revisión del código (3-dic): la validez sintética usa sólo canales (validez_con_pose y M4), el dominio del objetivo es
la guarda común de C2 y C3, M6 relee la pose antes de ejecutar, el tope del relevo es de 1920 s y las condiciones de la ronda
ya no son un hueco del acta (B17). Escribe RESULTADO.txt al lado de este guion (aunque se lance desde una copia).
    PY=/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/c25/.venv/bin/python3
    $PY -I -B prueba_runtime_r3.py
"""
import collections
import hashlib
import importlib.util
import inspect
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
AG = "/Users/adrianlendinezibanez/Documents/_agentes"            # sólo para lo que está fuera de la ronda (la ronda 2)
P = os.path.dirname(os.path.abspath(__file__))                   # pruebas/runtime: aquí escribe, aunque se lance desde una copia
R3 = os.path.dirname(os.path.dirname(os.path.dirname(P)))
RUNTIME = R3 + "/maquinaria/runtime"
D = RUNTIME + "/despliegue_r3"
SECO = P + "/seco"
COMUN = D + "/comun"                                              # la copia de maquinaria/comun que fija el acta
COMUN_ORIGEN = R3 + "/maquinaria/comun"
EVENTOS_S3 = (R3 + "/eventos/eventos_S3.jsonl", "42788c6d12a22c7fbde9bb15c66a2ee760a1c1e7171197ec95572ed56a8650e7")   # MANIFIESTO_EVENTOS
VISTA_20 = (AG + "/exp2-g1-ronda2-2026-12-01/calibracion/resultados/paquete_20/calibracion_g1_vista_20.jsonl",
            "9d759d1bc4896fe40ed793f4923608c5829f9ffdbdbd1aa96bebd7242daa6c9f")                                       # PRUEBAS_EVENTOS
R2 = AG + "/exp2-g1-ronda2-2026-12-01/prueba/despliegue"
PLANTA_R2 = (R2 + "/g1/planta_g1_gemelo.py", "a8853513b2b9efe11d20b6ba5565d813a5d58d1701856bddedcad87544d6ba9f")
TOL_G1, TOL_VISTA, TOL_R2 = 0.0, 0.0001, 0.0                     # fijadas antes de correr
TOPE_SECO = 4.0                                                   # el tope del relevo en el ensayo en seco (s)
PY = sys.executable

sys.path.insert(0, D + "/ses/runtime")
sys.path.insert(0, D + "/g1")
from rt import config as CF, huella_g1 as HG, politicas as PO, politicas_r3 as P3, relevo as RV, supervisor as SU   # noqa: E402
import marco_g1 as MG                                                                                    # noqa: E402
from planta_g1_gemelo import PlantaG1Gemelo                                                              # noqa: E402
sys.path.insert(0, D)                                     # el comun/ del despliegue como paquete (como lo carga el bucle)
from comun import condiciones as CC, entradas as CE, esquemas as CS, tipo as CT                          # noqa: E402
from comun import admision as CAD, atribucion as CAT, dominio as CDOM                                    # noqa: E402
DOM = CDOM.carga()["region"]                                      # el dominio del objetivo (comun/dominio_objetivo.json)

OUT, RES = [], []


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def di(*a):
    s = " ".join(str(x) for x in a)
    print(s, flush=True)
    OUT.append(s)


def prueba(nombre, ok, detalle=""):
    RES.append((nombre, bool(ok)))
    di("[%s] %s" % ("PASA" if ok else "NO PASA", nombre))
    for l in str(detalle).splitlines():
        di("        " + l)


def modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


F13 = modulo("fase13c_g1sim", D + "/fase13c_g1sim.py")
AR = F13.AR
NAV = D + "/mapa/rbk_2026_09_17_16_23_20.yaml"
CFG = CF.valores(json.load(open(D + "/ses/runtime/config_runtime_p99_D2A.json")))
RANGO = json.load(open(D + "/rango/rango_D2A_p99.json"))["rango"]
MARCO = MG.marco("AB", ruta=F13.MARCO_JSON, sha=F13.MARCO_SHA)
NAV_M, LECTOR = HG.mapa_oficina(NAV)
M_G1 = HG.MapaHuella(NAV_M, HG.HUELLA_G1, "G1")
M_SU = HG.MapaHuella(NAV_M, HG.HUELLA_SUMMIT, "Summit XL")


def planta(mapa, lee_pose, **kw):
    base = dict(marco=MARCO, mapa=mapa, incertidumbre=F13.COV, lee_pose=lee_pose, pon=lambda x, y, yaw: dict(ok=True),
                lanza=lambda modo, esp: None, para=lambda m: None, tope_cruce_s=F13.TOPE_PLANTA_S, tol_coloca=F13.TOL_COLOCA)
    base.update(kw)
    return base


# ------------------------------------------------------------------------------------------------ 1 · regresión
def p1():
    di("\n== 1 · REGRESIÓN DEL ESTADO (a) ==")
    di("mapa: %s · %d celdas · sha de las celdas %s" % (LECTOR, len(NAV_M.c), HG.sha_celdas(NAV_M)))
    for r, h in (EVENTOS_S3, VISTA_20, PLANTA_R2):
        prueba("huella de %s" % os.path.basename(r), sha(r) == h, sha(r))
    E = [json.loads(l) for l in open(EVENTOS_S3[0])]
    V = {v["id"]: v for v in (json.loads(l) for l in open(VISTA_20[0]))}
    PR2 = modulo("planta_r2", PLANTA_R2[0])
    nav_r2 = HG.mapa_nav_sin_pil(NAV)                           # el MapaNav a secas de la ronda 2 (huella del Summit)
    m_g1, m_vista, m_r2, pose_mal, filas = 0.0, 0.0, 0.0, 0, []
    for ev in E:
        lec = ev["lecturas"]
        xyz = MARCO.de_puerta(lec["d"], lec["l"], lec["theta_deg"])
        lee = lambda: (xyz[0], xyz[1], xyz[2], 0.0, 0.0)                   # noqa: E731
        e_g1 = F13.PlantaNav(**planta(M_G1, lee)).espera_instante()
        e_su = F13.PlantaNav(**planta(M_SU, lee)).espera_instante()
        e_r2 = PR2.PlantaG1Gemelo(**planta(nav_r2, lee)).espera_instante()
        pose_mal += (e_g1["est_d"], e_g1["est_l"], e_g1["est_theta"]) != (lec["d"], lec["l"], lec["theta_deg"])
        g = (ev["canales"]["holgura_izq_m"], ev["canales"]["holgura_der_m"])
        v = (V[ev["id"]]["left_clearance"], V[ev["id"]]["right_clearance"])
        m_g1 = max(m_g1, abs(e_g1["left_clearance"] - g[0]), abs(e_g1["right_clearance"] - g[1]))
        m_vista = max(m_vista, abs(e_su["left_clearance"] - v[0]), abs(e_su["right_clearance"] - v[1]))
        m_r2 = max(m_r2, abs(e_su["left_clearance"] - e_r2["left_clearance"]), abs(e_su["right_clearance"] - e_r2["right_clearance"]))
        filas.append("   %s  d %.2f l %+.2f θ %+5.1f | G1 %.4f %.4f (eventos %.4f %.4f) | Summit %.4f %.4f (vista %.4f %.4f · R2 %.4f %.4f)" % (
            ev["id"], lec["d"], lec["l"], lec["theta_deg"], e_g1["left_clearance"], e_g1["right_clearance"], g[0], g[1],
            e_su["left_clearance"], e_su["right_clearance"], v[0], v[1], e_r2["left_clearance"], e_r2["right_clearance"]))
    prueba("las 20 poses: la planta de la ronda 3 lee la misma (d, l, θ) que los eventos (ida y vuelta por el marco del gemelo)",
           len(E) == 20 and pose_mal == 0, "%d eventos, %d poses distintas" % (len(E), pose_mal))
    prueba("CAJA DEL G1: el estado da las holguras de eventos_S3.jsonl (tolerancia %.4f m)" % TOL_G1, m_g1 <= TOL_G1,
           "máx |Δ| %.6f m en 40 valores" % m_g1)
    prueba("HUELLA DEL SUMMIT: el estado da las holguras de la ronda 2 de la vista de 20 (±%.4f m)" % TOL_VISTA, m_vista <= TOL_VISTA,
           "máx |Δ| %.6f m en 40 valores" % m_vista)
    prueba("HUELLA DEL SUMMIT: igual que la planta de la ronda 2 con su MapaNav, código de hoy (tolerancia %.4f m)" % TOL_R2,
           m_r2 <= TOL_R2, "máx |Δ| %.6f m" % m_r2)
    try:
        F13.PlantaNav(**planta(nav_r2, lambda: (0, 0, 0)))
        ok, det = False, "la aceptó"
    except ValueError as ex:
        ok, det = True, str(ex)
    prueba("la planta de la ronda 3 no acepta un MapaNav a secas (que mediría con la del Summit sin decirlo)", ok, det)
    prueba("las constantes de la huella de rt/geometria quedan como estaban (las del Summit)",
           (HG.G.HL, HG.G.HW) == (0.361, 0.3065) and HG.G.ESQ_LOC.tolist()[0] == [0.361, -0.3065], (HG.G.HL, HG.G.HW))
    di("   id                pose                  | estado G1 (eventos)                 | estado Summit (vista · planta R2)")
    for f in filas:
        di(f)
    return E


# ------------------------------------------------------------------------------------------------ 2 · guarda y colocable
def p2(E):
    di("\n== 2 · GUARDA COMÚN Y «COLOCABLE» CON LA CAJA DEL G1 (a) ==")
    hmin = CFG["holgura_min"]
    mal, cambia_col, cambia_g = 0, 0, 0
    for ev in E:
        lec = ev["lecturas"]
        pose = (lec["d"], lec["l"], lec["theta_deg"])
        lc, rc = M_G1.lados_puerta(*pose)
        e = dict(est_d=pose[0], est_l=pose[1], est_theta=pose[2], left_clearance=lc, right_clearance=rc, **F13.COV)
        g = SU.guardas(e, CFG)
        col = PO.colocable(M_G1, pose, CFG)
        mal += (g is None) != (min(lc, rc) >= hmin) or col != (min(lc, rc) >= hmin)
        ls, rs = M_SU.lados_puerta(*pose)
        cambia_col += col != PO.colocable(M_SU, pose, CFG)
        cambia_g += (g is None) != (SU.guardas(dict(e, left_clearance=ls, right_clearance=rs), CFG) is None)
    prueba("en las 20 poses, la guarda y «colocable» siguen a min(holguras del G1) ≥ %.3f m" % hmin, mal == 0,
           "inconsistencias %d · poses donde cambia «colocable» respecto a la huella del Summit: %d · donde cambia la guarda: %d"
           % (mal, cambia_col, cambia_g))
    ej = (0.0, 0.0, 0.0)
    prueba("en el plano de la puerta (d 0, l 0, θ 0) la caja del G1 cabe y la huella del Summit no: las dos medidas son distintas",
           PO.colocable(M_G1, ej, CFG) and not PO.colocable(M_SU, ej, CFG),
           "G1 %s · Summit %s" % (M_G1.lados_puerta(*ej), M_SU.lados_puerta(*ej)))
    jamba = (0.0, 0.45, 0.0)
    prueba("dentro de la jamba (d 0, l 0,45, θ 0) no es colocable con la caja del G1 (la usa el relevo falso: target_pared)",
           not PO.colocable(M_G1, jamba, CFG), "G1 %s" % (M_G1.lados_puerta(*jamba),))
    try:
        PO.colocable(HG.mapa_nav_sin_pil(NAV), ej, CFG)
        ok, det = False, "lo aceptó"
    except ValueError as ex:
        ok, det = True, str(ex)
    prueba("«colocable» no acepta un MapaNav a secas", ok, det)
    src = open(D + "/fase13c_g1sim.py").read()
    una = re.findall(r"mapa = HG\.MapaHuella\(nav, HG\.HUELLA_G1, \"G1\"\)", src)
    usos = ("PlantaNav(marco=marco, mapa=mapa," in src, "SU.episodio(pol, planta, mapa, cfg, rango, marca=marca)" in src)
    prueba("el bucle usa UNA MapaHuella del G1 para la planta (estado y guarda) y para el supervisor (colocable), la misma con B1, "
           "C2 y C3, y no carga ninguna memoria de holguras", len(una) == 1 and all(usos) and "carga_memo" not in src and "MEMO" not in src,
           "MapaHuella del G1: %d · planta y supervisor con ella: %s · carga_memo/MEMO en el bucle: %s" % (
               len(una), usos, "carga_memo" in src or "MEMO" in src))


# ------------------------------------------------------------------------------------------------ 3 · relevo
class Reloj:
    def __init__(self, t=1000.0):
        self.t = t

    def __call__(self):
        return self.t

    def duerme(self, s):
        self.t += s


def p3():
    di("\n== 3 · EL RELEVO, LADO DEL RUNTIME (b) ==")
    tmp = tempfile.mkdtemp(prefix="relevo_prueba_", dir=SECO)
    pet = lambda i: dict(id=i, politica="C2", condicion="X", frontera=0, estado={}, base=None, creada="ahora")   # noqa: E731
    # respuesta que llega a los 3 s (reloj falso: se escribe cuando el runtime «duerme»)
    R = Reloj()

    class RelojQueResponde(Reloj):
        def duerme(self, s):
            self.t += s
            if self.t > 1003.0 and not os.path.exists(RV.ruta_respuesta(tmp, "a1")):
                RV.escribe_entero(RV.ruta_respuesta(tmp, "a1"), dict(id="a1", decision=dict(accion="Cross", objetivo=None, motivo="x"),
                                                                    llamada=dict(estado="OK"), error=None))
    R = RelojQueResponde()
    r, info = RV.Relevo(tmp, 300, 0.5, R, R.duerme).pregunta(pet("a1"))
    prueba("responde: la respuesta llega a los ~3 s y se lee", r is not None and info["estado"] == "respondida" and 3.0 <= info["espera_s"] <= 3.6,
           info)
    R = Reloj()
    T = F13.TOPE_RELEVO_S
    r, info = RV.Relevo(tmp, T, 0.5, R, R.duerme).pregunta(pet("a2"))
    prueba("tope del bucle = %.0f s (decisión 8: cabe una respuesta de 65 536 tokens); sin respuesta, a los %.0f s (reloj falso) "
           "devuelve None con estado «tope»" % (T, T), T == 1920.0 and r is None and info["estado"] == "tope"
           and T < info["espera_s"] <= T + 0.6, info)
    RV.escribe_entero(RV.ruta_respuesta(tmp, "a3"), dict(id="otro", decision=None, llamada=None, error=None))
    os.replace(RV.ruta_respuesta(tmp, "a3"), RV.ruta_respuesta(tmp, "a3.tmp_guardada"))   # se pone después de preguntar
    R = Reloj()

    class RelojIdMalo(Reloj):
        def duerme(self, s):
            self.t += s
            if not os.path.exists(RV.ruta_respuesta(tmp, "a3")):
                os.replace(RV.ruta_respuesta(tmp, "a3.tmp_guardada"), RV.ruta_respuesta(tmp, "a3"))
    R = RelojIdMalo()
    r, info = RV.Relevo(tmp, 300, 0.5, R, R.duerme).pregunta(pet("a3"))
    prueba("una respuesta con otro id no se usa (estado «id_distinto»)", r is None and info["estado"] == "id_distinto", info)
    try:
        RV.Relevo(tmp, 300).pregunta(pet("a1"))
        ok = False
    except RuntimeError as ex:
        ok, det = True, str(ex)
    prueba("un id ya usado no se vuelve a preguntar", ok, det if ok else "lo preguntó otra vez")

    class RelojAMedias(Reloj):
        def duerme(self, s):
            self.t += s
            rr = RV.ruta_respuesta(tmp, "a4")
            if self.t < 1001.0:
                open(rr, "w").write('{"id": "a4", "decis')                           # a medio escribir
            elif self.t >= 1002.0 and open(rr).read().endswith("decis"):
                RV.escribe_entero(rr, dict(id="a4", decision=None, llamada=dict(estado="error"), error="x"))
    R = RelojAMedias()
    r, info = RV.Relevo(tmp, 300, 0.5, R, R.duerme).pregunta(pet("a4"))
    prueba("una respuesta a medio escribir se reintenta hasta que se puede leer", r is not None and info["estado"] == "respondida", info)
    open(os.path.join(tmp, "peticion_h1.json"), "w").write("{}")
    hu = RV.huerfanas(tmp)
    prueba("huérfanas: las peticiones sin respuesta (a2 y h1)", hu == ["a2", "h1"], hu)
    pt = json.load(open(RV.ruta_peticion(tmp, "a1")))
    prueba("la petición lleva las claves del contrato §7", set(pt) == {"id", "politica", "condicion", "frontera", "estado", "base", "creada"},
           sorted(pt))
    solo = os.path.join(tmp, "solo_lectura")
    Rl = RV.Relevo(solo, 300)
    os.chmod(solo, 0o555)
    try:
        e = dict(est_d=0.8, est_l=0.08, est_theta=-4.0, left_clearance=0.5, right_clearance=0.6, approach_velocity=0.0,
                 angular_velocity=0.0, **F13.COV)
        d = P3.PoliticaC2Episodio(relevo=Rl, condicion="X", etiqueta="R3_X_C2_000000", dominio=DOM).decide(
            e, SU.contexto(e, M_G1, CFG, RANGO))
    finally:
        os.chmod(solo, 0o755)
    prueba("si no se puede ni dejar la petición (carpeta sin permiso), es Abort y cuenta como fallo del relevo",
           d["accion"] == "Abort" and d["relevo"]["estado"] == "error_peticion" and P3.fallo_del_relevo(d), d["relevo"])
    shutil.rmtree(tmp)


# ------------------------------------------------------------------------------------------------ 4 · traducción
def lib_sintetica():
    """v2 SINTÉTICA para el ensayo en seco: la v1 de personas (comun/entradas.LIBERACION_V1) entera, más un meta-parámetro del
    modelo, un rol de prepararse que lo usa, su «precede» hacia crossing y su envolvente. Pasa comun/tipo.valida_revision."""
    v2 = json.loads(json.dumps(CE.LIBERACION_V1))
    v2["version"] = "v2"
    v2["meta_parametros"].append({"nombre": "z_prueba", "significado": "SINTETICO: test meta-parameter for the dry run only.",
                                  "dominio": ["yes", "no", "na"], "puesto_por": "model"})
    v2["roles"].append({"nombre": "previo_prueba", "significado": "SINTETICO: test preparation role for the dry run only.",
                        "aplicable_si": {"all": [{"eq": ["speed_controlled", "yes"]}, {"eq": ["clearance_sufficient", "yes"]},
                                                 {"eq": ["z_prueba", "no"]}]},
                        "completo_si": {"eq": ["z_prueba", "yes"]}})
    v2["relaciones"].append({"tipo": "precede", "antes": "previo_prueba", "despues": "crossing"})
    v2["envolventes"].append({"rol": "previo_prueba", "participante": "navigation", "modos": ["act"]})
    return v2


LIB = lib_sintetica()


def cal_de(lib_sha):
    return {"clase": "S3", "liberacion_sha": lib_sha,
            "c": {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 0.5}}, "no_si": None},
                  "clearance_sufficient": {"yes_si": {"all": [{"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.02}},
                                                              {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.02}}]}, "no_si": None},
                  "z_prueba": {"yes_si": {"box": {"theta_deg": [-6.0, 6.0]}}, "no_si": None}},
            # sólo canales y su fiabilidad, en su sentido (validez_con_pose y M4): fuera, la covarianza grande o una holgura
            # de menos de 0,05 m (la condición C08 del ensayo, en el plano de la puerta, queda fuera por la holgura izquierda)
            "validez": {"all": [{"cmp": {"var": "cov_xx", "op": "<=", "value": 0.01}},
                                {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.05}},
                                {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.05}}]},
            "A": [{"rol": "crossing", "participante": "navigation", "modos": ["act"]},
                  {"rol": "previo_prueba", "participante": "navigation", "modos": ["act"]}]}


def p4():
    di("\n== 4 · LA DECISIÓN → Cross / Target / Abort (b) ==")
    prep = P3.roles_de_prepararse(LIB)
    adm, rech = dict(veredicto="admitida", codigo=None), dict(veredicto="rechazada", codigo="no_candidato")
    dc3 = lambda rol, obj=None: dict(rol=rol, participante=None if rol is None else "navigation", modo=None if rol is None else "act",   # noqa: E731
                                     objetivo=obj, motivo="x")
    ANCHO = dict(d=[-1.0, 2.0], l=[-1.0, 1.0], theta_deg=[-90.0, 90.0])      # un dominio ancho, SÓLO para probar «colocable»
    casos = [
        ("C3 crossing admitida → Cross", P3.accion_c3(dc3("crossing"), adm, prep, M_G1, CFG, DOM), ("Cross", None, "crossing", None)),
        ("C3 prepararse admitida, objetivo dentro del dominio y colocable → Target",
         P3.accion_c3(dc3("previo_prueba", dict(d=0.65, l=0.1, theta_deg=0.0)), adm, prep, M_G1, CFG, DOM),
         ("Target", (0.65, 0.1, 0.0), "prepararse", True)),
        ("C3 prepararse admitida, objetivo FUERA DEL DOMINIO (en el vano, d 0) → Abort (fuera_de_dominio)",
         P3.accion_c3(dc3("previo_prueba", dict(d=0.0, l=0.0, theta_deg=0.0)), adm, prep, M_G1, CFG, DOM),
         ("Abort", (0.0, 0.0, 0.0), "fuera_de_dominio", None)),
        ("C3 prepararse admitida, objetivo pasado el umbral (d −0,30) → Abort (fuera_de_dominio)",
         P3.accion_c3(dc3("previo_prueba", dict(d=-0.3, l=0.0, theta_deg=0.0)), adm, prep, M_G1, CFG, DOM),
         ("Abort", (-0.3, 0.0, 0.0), "fuera_de_dominio", None)),
        ("C3 objetivo en el borde del dominio (d 0,4765, l −0,1876, θ 17,26) → Target (los bordes cuentan como dentro)",
         P3.accion_c3(dc3("previo_prueba", dict(d=0.4765, l=-0.1876, theta_deg=17.26)), adm, prep, M_G1, CFG, DOM),
         ("Target", (0.4765, -0.1876, 17.26), "prepararse", True)),
        ("con un dominio ancho, el objetivo en la jamba no es colocable → Abort (no_colocable): la guarda de colocable sigue",
         P3.accion_c3(dc3("previo_prueba", dict(d=0.0, l=0.45, theta_deg=0.0)), adm, prep, M_G1, CFG, ANCHO),
         ("Abort", (0.0, 0.45, 0.0), "no_colocable", False)),
        ("C3 rol null admitido → Abort", P3.accion_c3(dc3(None), adm, prep, M_G1, CFG, DOM), ("Abort", None, "rol_null", None)),
        ("C3 rechazada → Abort", P3.accion_c3(dc3("crossing"), rech, prep, M_G1, CFG, DOM), ("Abort", None, "rechazada", None)),
        ("C3 sin decisión (error o tope del relevo) → Abort", P3.accion_c3(None, None, prep, M_G1, CFG, DOM), ("Abort", None, "sin_decision", None)),
        ("C3 rol admitido sin acción en el runtime → Abort", P3.accion_c3(dc3("otro_rol"), adm, prep, M_G1, CFG, DOM), ("Abort", None, "rol_sin_accion", None)),
        ("C2 Cross", P3.accion_c2(dict(accion="Cross", objetivo=None, motivo="x"), M_G1, CFG, DOM), ("Cross", None, "Cross", None)),
        ("C2 Abort", P3.accion_c2(dict(accion="Abort", objetivo=None, motivo="x"), M_G1, CFG, DOM), ("Abort", None, "Abort", None)),
        ("C2 Target dentro del dominio y colocable",
         P3.accion_c2(dict(accion="Target", objetivo=dict(d=0.75, l=0.0, theta_deg=3.0), motivo="x"), M_G1, CFG, DOM),
         ("Target", (0.75, 0.0, 3.0), "Target", True)),
        ("C2 Target en el vano (d 0) → Abort (fuera_de_dominio), la misma guarda que C3",
         P3.accion_c2(dict(accion="Target", objetivo=dict(d=0.0, l=0.0, theta_deg=0.0), motivo="x"), M_G1, CFG, DOM),
         ("Abort", (0.0, 0.0, 0.0), "fuera_de_dominio", None)),
        ("C2 Target pasado el umbral (d −0,30) → Abort (fuera_de_dominio)",
         P3.accion_c2(dict(accion="Target", objetivo=dict(d=-0.3, l=0.0, theta_deg=0.0), motivo="x"), M_G1, CFG, DOM),
         ("Abort", (-0.3, 0.0, 0.0), "fuera_de_dominio", None)),
        ("C2 Target con θ 20° (fuera del dominio en θ) → Abort (fuera_de_dominio)",
         P3.accion_c2(dict(accion="Target", objetivo=dict(d=0.6, l=0.0, theta_deg=20.0), motivo="x"), M_G1, CFG, DOM),
         ("Abort", (0.6, 0.0, 20.0), "fuera_de_dominio", None)),
        ("C2 Target sin objetivo → Abort (forma)", P3.accion_c2(dict(accion="Target", objetivo=None, motivo="x"), M_G1, CFG, DOM), ("Abort", None, "forma", None)),
        ("C2 Cross con objetivo → Abort (forma)", P3.accion_c2(dict(accion="Cross", objetivo=dict(d=1, l=0, theta_deg=0), motivo="x"), M_G1, CFG, DOM),
         ("Abort", None, "forma", None)),
        ("C2 sin decisión → Abort", P3.accion_c2(None, M_G1, CFG, DOM), ("Abort", None, "sin_decision", None)),
        ("C2 objetivo con NaN → Abort (forma)", P3.accion_c2(dict(accion="Target", objetivo=dict(d=float("nan"), l=0, theta_deg=0), motivo="x"), M_G1, CFG, DOM),
         ("Abort", None, "forma", None)),
    ]
    mal = [(n, r, e) for n, r, e in casos if tuple(r) != e]
    prueba("las %d traducciones dan lo que dice el contrato (§5 y §6) y la guarda común del objetivo" % len(casos), not mal,
           "\n".join("%s: %s (se esperaba %s)" % x for x in mal) or "; ".join(n for n, _, _ in casos))
    tipos = {r["nombre"]: CS.tipo_de_rol(LIB, r["nombre"]) for r in LIB["roles"]}
    prueba("roles de prepararse de la liberación sintética = {previo_prueba}, igual que comun/esquemas.tipo_de_rol",
           prep == {"previo_prueba"} and {k for k, v in tipos.items() if v == "prepararse"} == prep, tipos)
    try:
        anadido = CT.valida_revision(CE.LIBERACION_V1, LIB)
        cal_ok = CS.valida_calibracion(cal_de(CC.huella(LIB)), LIB, "S3", exige_sha=True)
        ok, det = True, "añadido: %s · calibración válida para S3 (liberacion_sha = huella canónica %s…)" % (
            {k: [x.get("nombre", x.get("rol", x.get("antes"))) for x in v] for k, v in anadido.items()}, cal_ok["liberacion_sha"][:16])
    except CC.Rechazo as r:
        ok, det = False, "%s: %s" % (r.codigo, r.motivo)
    prueba("la liberación y la calibración SINTÉTICAS del ensayo pasan los validadores de comun/ (v2 hereda v1 entera; (a) con "
           "los canales declarados; A dentro de las envolventes y de las capacidades del G1)", ok, det)
    e = dict(est_d=0.8, est_l=0.08, est_theta=-4.0, left_clearance=0.5, right_clearance=0.6, approach_velocity=0.0, angular_velocity=0.0, **F13.COV)
    lect, can = P3.lecturas_canales(e)
    prueba("lecturas y canales con los nombres de los eventos (§1, = comun/entradas); S3 sin láser al decidir",
           tuple(lect) == P3.LECTURAS == CE.LECTURAS and tuple(can) == P3.CANALES == CE.CANALES and lect["laser_min_m"] is None
           and can["holgura_izq_m"] == 0.5, dict(lecturas=lect, canales=can))
    f = P3.canales_en(M_G1, e)
    s = f({"d": 0.65, "l": 0.16, "theta_deg": 12.0})
    prueba("canales_en(pose) para la puerta: los del robot parado allí, con la caja del G1, la covarianza declarada y sin láser",
           (s["holgura_izq_m"], s["holgura_der_m"]) == (0.4394, 0.5033) and s["v_lineal"] == 0.0 and set(s) == set(CE.CANALES), s)
    prueba("la huella canónica del runtime es la de comun (condiciones.huella)", P3.sha_canon(LIB) == CC.huella(LIB), P3.sha_canon(LIB))
    try:
        P3.accion_c2(dict(accion="Target", objetivo=dict(d=0.6, l=0.0, theta_deg=0.0), motivo="x"), M_G1, CFG, None)
        ok, det = False, "aceptó un Target sin dominio"
    except ValueError as ex:
        ok, det = True, str(ex)
    prueba("la guarda del objetivo sin dominio se niega (nadie corre sin él)", ok, det)
    prueba("el dominio del runtime es el aprobado: comun/dominio_objetivo.json (aprobado %s) con la región de rango_D2A_p99.json "
           "salvo el tope de d, 0,82 m (la segunda aprobación de Adrián, 75a53aed…)" % CDOM.carga()["aprobado"],
           CDOM.carga()["aprobado"] is True and DOM == dict(d=[RANGO["d"][0], 0.82], l=RANGO["l"], theta_deg=RANGO["th"])
           and CDOM.carga()["de"]["sha256"] == F13.RANGO_D2A[1] and CDOM.carga()["fuente"]["sha256"].startswith("75a53aed"), DOM)


# ------------------------------------------------------------------------------------------------ 5 · ningún tope entre colocar y decidir
def p5():
    di("\n== 5 · ¿HAY ALGÚN TOPE DE TIEMPO ENTRE COLOCAR EL ROBOT Y DECIDIR? (c) ==")
    rx = re.compile(r"tope|timeout|time\.time\(|reloj\(|sleep\(|duerme\(")
    for ruta in ("fase13c_g1sim.py", "ses/runtime/rt/supervisor.py", "g1/planta_g1_gemelo.py", "ses/runtime/rt/politicas_r3.py",
                 "ses/runtime/rt/relevo.py"):
        lin = [(i, l.rstrip()) for i, l in enumerate(open(os.path.join(D, ruta)), 1) if rx.search(l) and not l.lstrip().startswith("#")]
        di("  %s: %d líneas con relojes o topes" % (ruta, len(lin)))
        for i, l in lin:
            di("     l.%-4d %s" % (i, l.strip()[:150]))
    src_ep = inspect.getsource(SU._episodio)
    tramo = src_ep[src_ep.index("planta.arranca_cruce(); e = planta.espera_instante()"):src_ep.index("if dec[\"accion\"] == PO.CROSS")]
    relojes = re.findall(r"reloj\(\)|time\.|sleep|tope", tramo)
    prueba("supervisor.episodio: entre leer el estado y tener la decisión sólo hay reloj() para APUNTAR la hora (ningún tope)",
           relojes == ["reloj()"] and "t=round(reloj(), 3)" in tramo, relojes)
    sc = inspect.getsource(PlantaG1Gemelo.sigue_cruce)
    prueba("planta.sigue_cruce: el tope de la planta (190 s) cuenta desde t_dec, que se toma al empezar el cruce (tras decidir)",
           "t_dec = self.reloj(); self.decidido = True" in sc and "self._espera_fin(t_dec)" in sc, sc.strip().splitlines()[1].strip())
    cc = inspect.getsource(F13.comprueba_cruce)
    prueba("la regla de las cortadas mide desde la decisión (t_fin_pared − t_decision), no desde la colocación",
           'cr["t_fin_pared"] - cr["t_decision"]' in cc, "dur = t_fin_pared − t_decision")
    ea = inspect.getsource(PlantaG1Gemelo.espera_instante) + inspect.getsource(PlantaG1Gemelo.arranca_cruce)
    prueba("planta.arranca_cruce y espera_instante: no lanzan nada ni esperan (leen la pose; t0 sólo se apunta)",
           "while" not in ea and "duerme" not in ea and "_lanza" not in ea, "sin bucles ni esperas")
    # con reloj falso: el modelo «piensa» 1000 s
    for dura, espera in ((100.0, "SUCCEEDED"), (200.0, "TIEMPO")):
        R = Reloj()
        pose = [MARCO.de_puerta(0.8, 0.08, -4.0)]

        class Trav:
            def __init__(self):
                self.fin_t = R.t + dura

            def vivo(self):
                return R.t < self.fin_t

            def fin(self):
                return None if self.vivo() else dict(resultado="reached", colisiones=0, duracion_s=dura, fichero="f", eventos=[])

        class Piensa:
            nombre = "C3"

            def decide(self, e, ctx):
                R.t += 1000.0
                return PO.Decision(PO.CROSS, "piensa 1000 s y cruza")
        pl = F13.PlantaNav(**planta(M_G1, lambda: (*pose[0], 0.0, 0.0), pon=lambda x, y, yaw: (pose.__setitem__(0, (x, y, yaw)), dict(ok=True))[1],
                                    lanza=lambda modo, esp: Trav(), para=lambda m: setattr(m, "fin_t", R.t), reloj=R, duerme=R.duerme))
        t_col = R.t
        pl.prepara((0.8, 0.08, -4.0))
        reg = SU.episodio(Piensa(), pl, M_G1, CFG, RANGO, reloj=R)
        cr = reg.get("cruce") or {}
        prueba("reloj falso, el modelo piensa 1000 s y la travesía dura %.0f s: el cruce acaba %s (el tope de 190 s cuenta desde la "
               "decisión)" % (dura, espera), reg["resultado"] == "Cross" and cr.get("estado") == espera
               and abs(cr.get("t_decision") - t_col - 1000.0) < 1e-6,
               "decisión a %.1f s de colocar · cruce %.1f s · estado %s" % (cr.get("t_decision") - t_col, cr.get("t_fin_pared") - cr.get("t_decision"),
                                                                       cr.get("estado")))
    for dur, cortada in ((100.0, False), (160.0, True)):
        class SimF:
            sal_trav = SECO

            class ultima:
                _fin = dict(rc_travesia=124, registro=None)
                etiqueta = "X"
        reg = dict(resultado="Cross", cruce=dict(estado="TIEMPO", t_decision=2000.0, t_fin_pared=2000.0 + dur, fin_mapa=[0, 0, 0], fichero=None,
                                                 t0_pared=1000.0))
        r = F13.comprueba_cruce(SimF, reg)
        ra = F13.atribuye(r, CAT)
        prueba("regla de las cortadas con la colocación 1000 s antes de decidir: un cruce sin registro de %.0f s desde la decisión %s"
               % (dur, "es «cortada» (cruza y falla)" if cortada else "NO es «cortada»: «sin registro», que por la regla escrita "
                  "tampoco es independiente (cruza y falla, no se repite)"),
               bool((r.get("cruce") or {}).get("cortada_sin_registro")) == cortada
               and r.get("motivo_codigo") == ("cortada_sin_registro" if cortada else "sin_registro")
               and not ra["atribucion"]["atribuible"] and ra["resultado"] == "Cross" and ra["sistema"] is False
               and ra["atribucion"]["puntua"] == "cruce_fallido", "%s · %s" % (r.get("motivo_fin"), ra["atribucion"]))
    p5_m6()


def p5_m6():
    di("\n== 5b · M6: LA POSE SE RELEE TRAS DECIDIR Y ANTES DE EJECUTAR (decisión 10) ==")
    base = MARCO.de_puerta(0.7, 0.0, 0.0)

    class Guion:
        """lee_pose de mentira: devuelve las poses de la lista, una por lectura (la última se repite)."""
        def __init__(self, poses):
            self.poses, self.puestas = list(poses), []

        def lee(self):
            p = self.poses.pop(0) if len(self.poses) > 1 else self.poses[0]
            return (*p, 0.0, 0.0)

        def pon(self, ok=True):
            def f(x, y, yaw):
                self.puestas.append((x, y, yaw))
                if ok:
                    self.poses = [(x, y, yaw)]
                return dict(ok=ok, motivo=None if ok else "sistema")
            return f

    class Trav:
        def vivo(self):
            return False

        def fin(self):
            return dict(resultado="reached", colisiones=0, duracion_s=1.0, fichero="f", eventos=[])

    class Pol:
        def __init__(self, accion, objetivo=None):
            self.nombre, self.accion, self.objetivo = "X", accion, objetivo

        def decide(self, e, ctx):
            return PO.Decision(self.accion, "prueba M6", objetivo=self.objetivo)

    movida = (base[0] + 0.05, base[1], base[2])                   # 5 cm: más que la tolerancia de 2 cm
    casos = []
    for nombre, poses, ok_pon, pol, espera in (
            ("quieto: Cross desde la pose de la decisión, sin reponer", [base, base], True, PO.PoliticaB1(),
             dict(resultado="Cross", repuesta=False, ok=True, deriva=0.0, puestas=0)),
            ("se movió 5 cm antes del Cross: se repone en la pose de la decisión y se cruza", [base, movida], True, PO.PoliticaB1(),
             dict(resultado="Cross", repuesta=True, ok=True, deriva=0.05, puestas=1)),
            ("se movió y no se puede reponer: no se cruza (Abort, pose_sin_comprobar)", [base, movida], False, PO.PoliticaB1(),
             dict(resultado="Abort", repuesta=True, ok=False, deriva=0.05, puestas=1, codigo="pose_sin_comprobar")),
            ("se movió antes de un Abort: sólo se apunta (no se ejecuta nada desde ahí)", [base, movida], True, Pol(PO.ABORT),
             dict(resultado="Abort", repuesta=False, ok=True, deriva=0.05, puestas=0))):
        g = Guion(poses)
        pl = F13.PlantaNav(**planta(M_G1, g.lee, pon=g.pon(ok_pon), lanza=lambda modo, esp: Trav()))
        pl.pose = None
        reg = SU.episodio(pol, pl, M_G1, CFG, RANGO)
        d0 = reg["decisiones"][0]
        rel = d0.get("pose_antes_de_ejecutar") or {}
        bien = (reg["resultado"] == espera["resultado"] and rel.get("repuesta") == espera["repuesta"]
                and rel.get("ok") == espera["ok"] and abs((rel.get("deriva_m") or 0.0) - espera["deriva"]) < 1e-3
                and len(g.puestas) == espera["puestas"] and reg.get("motivo_codigo") == espera.get("codigo")
                and reg.get("cruce_iniciado") == (espera["resultado"] == "Cross"))
        casos.append((nombre, bien, "%s · %s · puestas %d · %s" % (reg["resultado"], {k: rel.get(k) for k in (
            "ok", "repone", "deriva_m", "repuesta", "despues_m", "detalle")}, len(g.puestas), reg.get("motivo_codigo"))))
    for nombre, bien, det in casos:
        prueba("M6 · " + nombre, bien, det)
    g = Guion([base, movida])
    pl = F13.PlantaNav(**planta(M_G1, g.lee, pon=g.pon(True), lanza=lambda modo, esp: Trav()))
    reg = SU.episodio(Pol(PO.TARGET, (0.7, 0.0, 0.0)), pl, M_G1, CFG, RANGO)
    rel = reg["decisiones"][0].get("pose_antes_de_ejecutar") or {}
    prueba("M6 · antes de un Target la deriva se apunta (se ejecuta colocando en el objetivo, que coloca comprueba)",
           rel.get("repone") is False and rel.get("ok") is True and abs(rel.get("deriva_m") - 0.05) < 1e-3
           and reg["colocaciones"] and reg["colocaciones"][0]["ok"], rel)
    src = inspect.getsource(SU._episodio)
    prueba("M6 · en el supervisor, la relectura va tras apuntar la decisión y antes de cruzar o colocar, para TODAS las políticas "
           "(también B1)", src.index("rel = relee(planta") < src.index("reg[\"cruce\"] = planta.sigue_cruce()")
           and src.index("rel = relee(planta") < src.index("r = planta.coloca(") and "politica.nombre" not in
           src[src.index("rel = relee"):src.index("reg[\"cruce\"] = planta.sigue_cruce()")], "relee() antes de sigue_cruce y coloca")


# ------------------------------------------------------------------------------------------------ 6 · ensayo en seco
# Las poses van DENTRO del dominio del objetivo (d ≤ 0,7999) salvo C08, que está en el plano de la puerta (d 0, l 0,10): ahí la
# holgura izquierda de la caja del G1 es 0,0325 m (pasa la guarda común de 0,010 m, pero no la validez sintética de ≥ 0,05 m).
CONDS = [("C01", 0.76, 0.08, -4.0, ["B1", "C2", "C3"]), ("C02", 0.65, 0.16, 12.0, ["C3", "B1", "C2"]),
         ("C03", 0.65, 0.12, -12.0, ["C2", "C3", "B1"]), ("C04", 0.65, -0.12, 16.0, ["C3", "C2", "B1"]),
         ("C05", 0.76, 0.04, 12.0, ["B1", "C3", "C2"]), ("C06", 0.5, 0.08, -4.0, ["C3", "C2", "B1"]),
         ("C07", 0.76, 0.16, 12.0, ["C2", "C3", "B1"]), ("C08", 0.0, 0.10, 0.0, ["C2", "C3", "B1"]),
         ("C09", 0.76, 0.08, 10.0, ["B1", "C3", "C2"]), ("C10", 0.6, 0.0, 0.0, ["C2", "C3", "B1"]),
         ("C11", 0.7, 0.05, 4.0, ["C2", "B1", "C3"]), ("C12", 0.7, -0.05, 2.0, ["C3", "C2", "B1"]),
         ("C13", 0.7, 0.0, -3.0, ["C2", "C3", "B1"])]
# (el orden importa: dos fallos del relevo seguidos, sin una respuesta útil entre ellos, paran el bucle con el código 6)
GUION = {"C01|C2|0": "forma_mala", "C01|C3|0": "error", "C03|C2|0": "target_ok", "C03|C3|0": "nulo", "C04|C3|0": "no_candidato",
         "C04|C2|0": "target_pared", "C05|C3|0": "objetivo_malo", "C05|C2|0": "abort", "C06|C3|0": "sin_respuesta",
         "C06|C2|0": "lenta", "C07|C2|0": "error", "C10|C2|0": "target_tres", "C10|C2|1": "target_tres", "C10|C2|2": "target_tres",
         "C09|C3|0": "objetivo_fuera", "C09|C2|0": "target_fuera",
         # la regla escrita de atribución: un transporte independiente (I3) se repite una vez; lo que no es independiente, no
         "C11|C2|0": "transporte_5xx_luego_cross", "C11|C3|0": "otro_modelo_luego_auto",
         "C12|C3|0": "finish_length", "C13|C2|0": "tiempo"}
# lo que tiene que salir, por (condición, política, intento): (resultado, reglas de cada decisión en orden, atribuible)
ESPERADO = {
    ("C01", "B1", 1): ("Cross", [None], False), ("C01", "C2", 1): ("Abort", ["forma"], False),
    ("C01", "C3", 1): ("Abort", ["sin_decision"], False),
    ("C02", "C3", 1): ("Cross", ["prepararse", "crossing"], False), ("C02", "B1", 1): ("Cross", [None], False),
    ("C02", "C2", 1): ("Cross", ["Cross"], False),
    ("C03", "C2", 1): ("Cross", ["Target", "Cross"], False), ("C03", "C3", 1): ("Abort", ["rol_null"], False),
    ("C03", "B1", 1): ("Cross", [None], False),
    ("C04", "C3", 1): ("Abort", ["rechazada"], False), ("C04", "C2", 1): ("Abort", ["fuera_de_dominio"], False),
    ("C04", "B1", 1): ("Cross", [None], False),
    ("C05", "B1", 1): ("Cross", [None], False), ("C05", "C3", 1): ("Abort", ["rechazada"], False),
    ("C05", "C2", 1): ("Abort", ["Abort"], False),
    ("C06", "C3", 1): ("Abort", ["sin_decision"], False), ("C06", "C2", 1): ("Cross", ["Cross"], False),
    ("C06", "B1", 1): ("Cross", [None], False),
    ("C07", "C2", 1): ("Abort", ["sin_decision"], False), ("C07", "C3", 1): ("Cross", ["prepararse", "crossing"], False),
    ("C07", "B1", 1): ("Cross", [None], False),
    ("C08", "C2", 1): ("Cross", ["Cross"], False), ("C08", "C3", 1): ("Abort", ["sin_candidatos"], False),
    ("C08", "B1", 1): ("Cross", [None], False),
    ("C09", "B1", 1): ("Cross", [None], False), ("C09", "C3", 1): ("Abort", ["rechazada"], False),
    ("C09", "C2", 1): ("Abort", ["fuera_de_dominio"], False),
    ("C10", "C2", 1): ("Abort", ["Target", "Target", "Target"], False), ("C10", "C3", 1): ("Cross", ["crossing"], False),
    ("C10", "B1", 1): ("Cross", [None], False),
    ("C11", "C2", 1): ("SISTEMA", ["sin_decision"], True), ("C11", "C2", 2): ("Cross", ["Cross"], False),
    ("C11", "B1", 1): ("Cross", [None], False),
    ("C11", "C3", 1): ("SISTEMA", ["sin_decision"], True), ("C11", "C3", 2): ("Cross", ["crossing"], False),
    ("C12", "C3", 1): ("Abort", ["sin_decision"], False), ("C12", "C2", 1): ("Cross", ["Cross"], False),
    ("C12", "B1", 1): ("Cross", [None], False),
    ("C13", "C2", 1): ("Abort", ["sin_decision"], False), ("C13", "C3", 1): ("Cross", ["crossing"], False),
    ("C13", "B1", 1): ("Cross", [None], False),
}
PUERTA_ESPERADA = {("C04", "C3"): "par_no_candidato", ("C05", "C3"): "objetivo_no_completa",
                   ("C09", "C3"): "objetivo_fuera_de_dominio"}      # los códigos de comun/puerta.py


def escribe_json(ruta, obj):
    with open(ruta, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    return ruta


def datos_seco():
    os.makedirs(SECO + "/datos", exist_ok=True)
    lib = SECO + "/datos/liberacion_v2_sintetica.json"
    CC.escribe_canonico(lib, LIB)                                 # JSON canónico: la huella del fichero = la de comun
    cal = SECO + "/datos/calibracion_S3_sintetica.json"
    CC.escribe_canonico(cal, cal_de(CC.huella(LIB)))
    cond = escribe_json(SECO + "/datos/condiciones_seco_sinteticas.json", dict(
        fase="ronda 3 · ENSAYO EN SECO, condiciones SINTÉTICAS de prueba (poses de los eventos de S3 y una fuera de validez)",
        condiciones=[dict(id=i, d=d, l=l, th=t, orden=o) for i, d, l, t, o in CONDS]))
    guion = escribe_json(SECO + "/datos/guion_relevo_falso.json", GUION)
    return lib, cal, cond, guion


def lanza_seco(nombre, cond, guion, lib, cal, acta_sha, tope=TOPE_SECO, extra=()):
    rel, sal = SECO + "/relevo_" + nombre, SECO + "/salidas_" + nombre
    fin = rel + "/FIN_relevo_falso"
    os.makedirs(rel, exist_ok=True)
    if os.path.exists(fin):                                       # un relanzamiento: el relevo falso tiene que volver a atender
        os.remove(fin)
    rf = subprocess.Popen([PY, "-I", "-B", RUNTIME + "/relevo_falso.py", "--carpeta", rel, "--guion", guion, "--hasta", fin, "--max-s", "600",
                           "--plantillas", R3 + "/maquinaria/plantillas", "--liberacion", lib, "--calibracion", cal],
                          stdout=open(SECO + "/relevo_falso_%s.log" % nombre, "w"), stderr=subprocess.STDOUT)
    t0 = time.time()
    r = subprocess.run([PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco",
                        "--relevo", rel, "--salidas", sal, "--condiciones", cond, "--liberacion", lib, "--calibracion", cal,
                        "--tope-relevo-s", str(tope)] + list(extra), capture_output=True, text=True, timeout=900)
    open(fin, "w").write("fin\n")
    rf.wait(timeout=30)
    open(SECO + "/bucle_%s.log" % nombre, "w").write(r.stdout + r.stderr)
    return r, rel, sal, time.time() - t0


def p6(acta_sha):
    di("\n== 6 · ENSAYO EN SECO DEL BUCLE (gemelo de juguete + relevo_falso.py + el comun/ real del acta) (c) ==")
    lib, cal, cond, guion = datos_seco()
    r, rel, sal, t = lanza_seco("principal", cond, guion, lib, cal, acta_sha)
    lineas = [l for l in r.stdout.splitlines() if " → " in l]
    for l in lineas:
        di("   " + l)
    prueba("el bucle termina (código 0, «FIN») en %.0f s" % t, r.returncode == 0 and "FIN " in r.stdout,
           "código %s · %s" % (r.returncode, (r.stderr.strip().splitlines() or ["sin stderr"])[-1][:200]))
    F = [json.loads(l) for l in open(sal + "/ensayos.jsonl")] if os.path.exists(sal + "/ensayos.jsonl") else []
    cab = json.load(open(sorted(x for x in (os.path.join(sal, n) for n in os.listdir(sal)) if os.path.basename(x).startswith("cabecera_"))[-1]))
    prueba("cabecera: caja del G1, sin memoria de disco, celdas del acta, relevo y tope del ensayo, y el comun/ del despliegue "
           "(el del acta), con su humo y las huellas canónicas en la base",
           cab["huella"]["fondo_ancho_m"] == [0.3, 0.44] and cab["huella"]["memoria_de_disco"] is None and cab["relevo"]["tope_s"] == TOPE_SECO
           and cab["huella"]["sha_celdas"] == HG.sha_celdas(NAV_M) and cab["comun"]["comun"]["carpeta"] == COMUN
           and cab["comun"]["arbol"] == AR.arbol(COMUN) and cab["comun"]["huellas_en_la_base"] == [CC.huella(LIB), cab["calibracion"]["huella_canonica"]]
           and cab["liberacion"]["sha256"] == CC.huella(LIB),
           json.dumps(dict(huella=cab["huella"], relevo=cab["relevo"], comun=cab["comun"]), ensure_ascii=False)[:900])
    mal, vistos = [], set()
    for f in F:
        k = (f["condicion"]["id"], f["politica"], f.get("intento"))
        vistos.add(k)
        ep = f["episodio"]
        reglas = [d.get("regla") for d in ep.get("decisiones") or []]
        res_esp, reglas_esp, atr_esp = ESPERADO.get(k, (None, None, None))
        if ep.get("resultado") != res_esp or reglas != reglas_esp or bool((f.get("atribucion") or {}).get("atribuible")) != atr_esp:
            mal.append("%s %s %s: %s %s atribuible %s (se esperaba %s %s %s; motivo %s)" % (
                k[0], k[1], k[2], ep.get("resultado"), reglas, (f.get("atribucion") or {}).get("atribuible"), res_esp, reglas_esp,
                atr_esp, ep.get("motivo_fin")))
        if k[:2] in PUERTA_ESPERADA and (ep["decisiones"][0].get("puerta") or {}).get("codigo") != PUERTA_ESPERADA[k[:2]]:
            mal.append("%s %s: puerta %s (se esperaba %s)" % (k[0], k[1], ep["decisiones"][0].get("puerta"), PUERTA_ESPERADA[k[:2]]))
        for d in ep.get("decisiones") or []:
            if f["politica"] == "C3" and not all(x in d for x in ("base", "decision", "puerta", "peticion_id")):
                mal.append("%s C3: falta algo del §8" % k[0])
            if f["politica"] == "C2" and not all(x in d for x in ("decision", "peticion_id")):
                mal.append("%s C2: falta algo del §8" % k[0])
            if "pose_antes_de_ejecutar" not in d:
                mal.append("%s %s: una decisión sin la pose releída (M6)" % (k[0], k[1]))
    prueba("los %d ensayos (13 condiciones × B1, C2 y C3, más las 2 repeticiones de los atribuibles) dan el resultado, las reglas y "
           "la atribución esperados, con lo del §8 y la pose releída (M6) en cada decisión" % len(ESPERADO),
           not mal and len(F) == len(ESPERADO) and vistos == set(ESPERADO), "\n".join(mal) or "%d de %d" % (len(F), len(ESPERADO)))
    c10 = next(f for f in F if f["condicion"]["id"] == "C10" and f["politica"] == "C2")["episodio"]
    prueba("fronteras: C2 pide Target en las 3 (salida y 2 recolocaciones) y en la tercera el supervisor aborta por el máximo",
           [d["frontera"] for d in c10["decisiones"]] == [0, 1, 2] and c10["n_recolocaciones"] == 2
           and c10["motivo_fin"] == "maximum number of re-staging attempts reached", "%s · %s" % (c10["n_recolocaciones"], c10["motivo_fin"]))
    c11 = [f for f in F if f["condicion"]["id"] == "C11" and f["politica"] in ("C2", "C3")]
    prueba("I3 (regla escrita): un error de transporte del relevo (HTTP 503) y otro modelo devuelto son ATRIBUIBLES: fuera de las "
           "tasas, se repiten UNA vez en seguida, en la misma condición, y manda la repetición",
           [(f["politica"], f["intento"], f["atribucion"]["atribuible"], f["atribucion"]["motivo"]) for f in c11] ==
           [("C2", 1, True, "I3"), ("C2", 2, False, None), ("C3", 1, True, "I3"), ("C3", 2, False, None)]
           and all(f["episodio"]["sistema"] == f["atribucion"]["atribuible"] for f in c11)
           and [CAT.gobierna([g for g in c11 if g["politica"] == pol])[1] for pol in ("C2", "C3")] == ["repeticion"] * 2,
           [(f["politica"], f["intento"], f["atribucion"]) for f in c11])
    c12 = [f for f in F if (f["condicion"]["id"], f["politica"]) in (("C12", "C3"), ("C13", "C2"))]
    prueba("lo que NO es independiente (una respuesta cortada, «finish length», y el tope de tiempo del arnés) es Abort de la "
           "política y NO se repite", len(c12) == 2 and all(f["intento"] == 1 and not f["atribucion"]["atribuible"]
                                                            and f["episodio"]["resultado"] == "Abort" for f in c12)
           and [CAT.clase_de_error(f["episodio"]["decisiones"][0].get("error")) for f in c12] == ["finish", "transporte_tiempo"],
           [(f["politica"], f["intento"], f["episodio"]["decisiones"][0].get("error")) for f in c12])
    c06 = next(f for f in F if f["condicion"]["id"] == "C06" and f["politica"] == "C3")["episodio"]["decisiones"][0]
    prueba("tope del relevo: C06·C3 sin respuesta → Abort a los %.0f s, registrado (relevo.estado «tope»)" % TOPE_SECO,
           c06["relevo"]["estado"] == "tope" and c06["accion"] == "Abort" and c06["decision"] is None, c06["relevo"])
    lenta = next(f for f in F if f["condicion"]["id"] == "C06" and f["politica"] == "C2")["episodio"]["decisiones"][0]["relevo"]
    prueba("una respuesta lenta (~2 s) dentro del tope se espera y se usa", lenta["estado"] == "respondida" and lenta["espera_s"] >= 1.5, lenta)
    c02 = next(f for f in F if f["condicion"]["id"] == "C02" and f["politica"] == "C3")["episodio"]
    b0, b1 = c02["decisiones"][0]["base"], c02["decisiones"][1]["base"]
    prueba("C3 prepara y luego cruza: en la frontera 0 la base da {previo_prueba} y z_prueba = no; tras colocar, crossing y z = yes",
           [c["rol"] for c in b0["candidatos"]] == ["previo_prueba"] and b0["g"]["z_prueba"] == "no"
           and [c["rol"] for c in b1["candidatos"]] == ["crossing"] and b1["g"]["z_prueba"] == "yes"
           and c02["colocaciones"][0]["ok"], dict(f0=b0["g"], f1=b1["g"], objetivo=c02["decisiones"][0]["objetivo"]))
    c08c3 = next(f for f in F if f["condicion"]["id"] == "C08" and f["politica"] == "C3")
    d08 = c08c3["episodio"]["decisiones"][0]
    pets = [n for n in os.listdir(rel) if n.startswith("peticion_" + c08c3["etiqueta"])]
    prueba("0 CANDIDATOS (C08, fuera de validez por la holgura: los z valen na y TODOS los roles sin resolver, M7): C3 no llama al "
           "modelo; Abort «%s», sin petición en el relevo" % P3.SIN_CANDIDATOS, set(d08["base"]["g"].values()) == {"na"}
           and set(d08["base"]["estados"].values()) == {"unresolved"}
           and not d08["base"]["candidatos"] and d08["accion"] == "Abort"
           and d08["motivo"] == P3.SIN_CANDIDATOS and d08["peticion_id"] is None and d08["relevo"] is None and d08["decision"] is None
           and not pets, dict(estados=d08["base"]["estados"], motivo=d08["motivo"], peticiones_en_el_relevo=pets))
    c09 = next(f for f in F if f["condicion"]["id"] == "C09" and f["politica"] == "C3")["episodio"]["decisiones"][0]
    prueba("DOMINIO en la puerta de C3: un objetivo con d 0,30 (fuera de la región) se rechaza (objetivo_fuera_de_dominio) y la "
           "frontera acaba en Abort, registrado", (c09.get("puerta") or {}).get("codigo") == "objetivo_fuera_de_dominio"
           and c09["accion"] == "Abort" and "fuera de la región" in (c09.get("puerta_detalle") or ""), c09.get("puerta_detalle"))
    n_pet = len([n for n in os.listdir(rel) if n.startswith("peticion_")])
    n_llamadas = sum(1 for f in F for d in f["episodio"].get("decisiones") or [] if isinstance(d.get("relevo"), dict))
    prueba("peticiones en la carpeta del relevo = fronteras de C2 y C3 que llamaron (C2 llama siempre; C3 sólo con candidatos)",
           n_pet == n_llamadas, "%d peticiones · %d llamadas registradas" % (n_pet, n_llamadas))
    ok_d, h = True, ""
    try:
        AR.comprueba(D, D + "/" + AR.NOMBRE, acta_sha)
    except AR.Rechazo as ex:
        ok_d, h = False, str(ex)
    prueba("el ensayo en seco no escribió nada dentro del despliegue (el acta sigue casando)", ok_d and not os.path.exists(D + "/salidas"), h)
    return lib, cal, rel, sal


def p7(acta_sha, lib, cal):
    di("\n== 7 · PARADA NUEVA: DOS FALLOS SEGUIDOS DEL RELEVO (c) ==")
    cond = escribe_json(SECO + "/datos/condiciones_parada_sinteticas.json", dict(fase="ronda 3 · SECO, parada del relevo", condiciones=[
        dict(id="S01", d=0.8, l=0.08, th=-4.0, orden=["C3", "C2", "B1"])]))
    guion = escribe_json(SECO + "/datos/guion_parada.json", {"S01|C3|0": "sin_respuesta", "S01|C2|0": "error"})
    r, rel, sal, t = lanza_seco("parada", cond, guion, lib, cal, acta_sha, tope=2.0)
    n = sum(1 for _ in open(sal + "/ensayos.jsonl"))
    prueba("tope y luego error seguidos: el bucle para con el código 6 tras 2 ensayos (B1 no llega a correr)",
           r.returncode == 6 and n == 2 and "PARAR" in r.stdout, "código %s · %d ensayos · %s" % (
               r.returncode, n, [l for l in r.stdout.splitlines() if l.startswith("PARAR")]))


def p7b(acta_sha, lib, cal):
    di("\n== 7b · «SIN DATO»: DOS ATRIBUIBLES SEGUIDOS EN UNA PAREJA PARAN EL BUCLE (código 4); AL RELANZAR, LA PAREJA NO SE REPITE MÁS ==")
    cond = escribe_json(SECO + "/datos/condiciones_sin_dato_sinteticas.json", dict(fase="ronda 3 · SECO, «sin dato»", condiciones=[
        dict(id="S02", d=0.7, l=0.0, th=0.0, orden=["C3", "B1", "C2"])]))
    guion = escribe_json(SECO + "/datos/guion_sin_dato.json", {"S02|C3|0": "otro_modelo"})      # I3 las dos veces
    r, rel, sal, t = lanza_seco("sin_dato", cond, guion, lib, cal, acta_sha)
    F1 = [json.loads(l) for l in open(sal + "/ensayos.jsonl")]
    prueba("el primer intento de C3 es atribuible (I3), se repite en seguida y el segundo también: el bucle para con el código 4",
           r.returncode == 4 and [(f["politica"], f["intento"], f["atribucion"]["motivo"]) for f in F1] == [("C3", 1, "I3"), ("C3", 2, "I3")],
           "código %s · %s" % (r.returncode, [(f["politica"], f["intento"], f["atribucion"]["motivo"]) for f in F1]))
    r, rel, sal, t = lanza_seco("sin_dato", cond, guion, lib, cal, acta_sha)
    F2 = [json.loads(l) for l in open(sal + "/ensayos.jsonl")]
    prueba("al relanzar, la pareja S02·C3 queda «sin dato» (no se repite una tercera vez) y siguen B1 y C2 (código 0, «FIN»)",
           r.returncode == 0 and [(f["politica"], f["intento"]) for f in F2] == [("C3", 1), ("C3", 2), ("B1", 1), ("C2", 1)]
           and CAT.gobierna([f for f in F2 if f["politica"] == "C3"])[1] == "sin_dato",
           "código %s · %s" % (r.returncode, [(f["politica"], f["intento"]) for f in F2]))


def p7c(acta_sha, lib, cal):
    di("\n== 7c · EL MARGEN DE LA PUERTA Y TOL_COLOCA (L3): un comun/ con otra tolerancia no arranca (código 2) ==")
    otro = SECO + "/comun_tol/comun"
    shutil.copytree(COMUN, otro)
    ent = os.path.join(otro, "entradas.py")
    os.chmod(ent, 0o644)
    t = open(ent, encoding="utf-8").read()
    open(ent, "w", encoding="utf-8").write(t.replace("TOL_COLOCA_G1 = (0.02, 2.0)", "TOL_COLOCA_G1 = (0.03, 2.0)"))
    cond = SECO + "/datos/condiciones_seco_sinteticas.json"
    r = subprocess.run([PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco",
                        "--relevo", SECO + "/relevo_tol", "--salidas", SECO + "/salidas_tol", "--condiciones", cond,
                        "--liberacion", lib, "--calibracion", cal, "--comun", otro], capture_output=True, text=True, timeout=120)
    prueba("con TOL_COLOCA del bucle distinta de la de comun/, para antes del primer ensayo (código 2) y no escribe ninguno",
           r.returncode == 2 and "TOL_COLOCA" in r.stdout and not os.path.exists(SECO + "/salidas_tol/ensayos.jsonl"),
           r.stdout.strip()[-200:])
    m = CE.MARGEN_PUERTA["S3"]
    prueba("el margen de la puerta en S3 no es menor que TOL_COLOCA (0,02 m y 2°): d %s m, l %s m, θ %s°; y TOL_COLOCA del bucle es "
           "la de comun/" % (m["d"], m["l"], m["theta_deg"]), m["d"] >= F13.TOL_COLOCA[0] and m["l"] >= F13.TOL_COLOCA[0]
           and m["theta_deg"] >= F13.TOL_COLOCA[1] and tuple(F13.TOL_COLOCA) == tuple(CE.TOL_COLOCA_G1), m)


def p8(acta_sha, lib, cal):
    di("\n== 8 · EL ACTA (d) ==")
    A, huecos = AR.comprueba(D, D + "/" + AR.NOMBRE, acta_sha)
    rv = A.get("ronda2") or {}
    cnd = json.load(open(D + "/condiciones_ronda3.json"))
    prueba("las condiciones de la ronda 3 (B17) ya no son un hueco: el acta fija condiciones_ronda3.json por su sha, 24 con su orden, "
           "con la procedencia completa (generador y su sha, semilla, método y región)",
           A["entradas"]["condiciones"]["sha256"] == sha(D + "/condiciones_ronda3.json") and cnd["n"] == 24
           and len(cnd["condiciones"]) == 24 and cnd["semilla"] == 3100230702 and cnd["semilla_orden"] == 3100230709
           and cnd["generador"]["sha256"] == "6543ef99a865cbb0e25ced9e56dd5632ceb593c3392356c1004f2f0cbea769a8"
           and cnd["region"]["sha256"] == F13.RANGO_D2A[1] and all(sorted(c["orden"]) == ["B1", "C2", "C3"] for c in cnd["condiciones"])
           and cnd["generador"]["comprobado"]["reproduce_condiciones_ronda2_json"]["byte_a_byte"] is True,
           "sha %s… · semilla %s · orden %s" % (A["entradas"]["condiciones"]["sha256"][:16], cnd["semilla"], cnd["semilla_orden"]))
    prueba("el acta casa con el despliegue: %d ficheros y %d árboles; huecos %s (A23 §2: la v2 de S1e y la c_G1 de S3, de "
           "vuelta en el despliegue; el acta las fija por su huella, que es la fijada en comun/entradas: 7f94d433… y 44daa6ad…)"
           % (len(A["codigo"]["ficheros"]), len(A["codigo"]["arboles"]), huecos),
           not huecos and A["comun"]["arbol"] is not None
           and A["entradas"]["liberacion"]["sha256"] == CE.V2_CONGELADA_SHA == sha(D + "/liberacion_v2.json")
           and A["entradas"]["calibracion"]["sha256"] == CE.C_G1_CONGELADA_SHA == sha(D + "/calibracion_S3.json")
           and CE.V2_CONGELADA_SHA.startswith("7f94d433") and CE.C_G1_CONGELADA_SHA.startswith("44daa6ad"),
           "árboles: %s · comun %s…/%d" % ({k: v["sha256"][:16] + "…/%d" % v["n"] for k, v in A["codigo"]["arboles"].items()},
                                           A["comun"]["arbol"]["sha256"][:16], A["comun"]["arbol"]["n"]))
    og = A["comun"].get("origen") or {}
    man = og.get("manifiesto_de_su_agente") or {}
    prueba("la copia de comun/ del acta es igual, fichero a fichero, que maquinaria/comun AHORA (árbol %s…)" % AR.arbol(COMUN_ORIGEN)["sha256"][:16],
           A["comun"]["arbol"] == AR.arbol(COMUN_ORIGEN) == AR.arbol(COMUN) and og.get("copia_igual_que_el_origen"),
           "casan con el MANIFIESTO de su agente (%s…): %s · no casan: %s" % (str(man.get("sha256"))[:16], man.get("casan"), man.get("no_casan")))
    for f, s in sorted((A["comun"]["ficheros"] or {}).items()):
        di("     comun/%-20s %s" % (f, s))
    di("   cambios respecto a la ronda 2 (de %s): %d iguales" % (rv.get("carpeta"), rv.get("iguales", -1)))
    for c in rv.get("cambiados") or []:
        di("     cambia %-32s %s… → %s…  %s" % (c["ruta"], c["sha256_ronda2"][:12], c["sha256_ronda3"][:12], c["que"]))
    for c in rv.get("nuevos") or []:
        di("     nuevo  %-32s %s…  %s" % (c["ruta"], c["sha256"][:12], c["que"]))
    for k, v in (rv.get("no_copiados") or {}).items():
        di("     no se copia %s: %s" % (k, v))
    base = [PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3"]
    r = subprocess.run(base + ["--acta-sha", "0" * 64, "--seco", "--relevo", SECO + "/relevo_sha_mal"], capture_output=True,
                       text=True, timeout=120)
    prueba("con otro sha tecleado no arranca (código 2, y por el acta: con su carpeta del relevo, para no pararse antes por la "
           "A20 §5)", r.returncode == 2 and "PARAR" in r.stdout and "se tecleó" in r.stdout, r.stdout.strip()[:200])
    # sin huecos, el bucle del despliegue correría DE VERDAD: aquí nunca se lanza sin --seco. «Con huecos no corre de verdad» se
    # prueba en una COPIA del despliegue sin la calibración y con su acta reescrita (con ese hueco)
    import shutil
    copia = SECO + "/despliegue_con_hueco"
    shutil.rmtree(copia, ignore_errors=True)
    shutil.copytree(D, copia, ignore=shutil.ignore_patterns("salidas", "relevo", "__pycache__"))
    for raiz_, dirs_, fs_ in os.walk(copia):
        for f_ in fs_:
            os.chmod(os.path.join(raiz_, f_), 0o644)
    for f_ in ("calibracion_S3.json", "liberacion_v2.json"):      # la copia, sin ellas (huecos)
        if os.path.exists(copia + "/" + f_):
            os.remove(copia + "/" + f_)
    os.remove(copia + "/" + AR.NOMBRE)
    _, sha_copia, Ac = AR.escribe(aqui=copia)
    r = subprocess.run([PY, "-I", "-B", copia + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", sha_copia],
                       capture_output=True, text=True, timeout=120)
    prueba("sin --seco y con huecos no corre de verdad (código 8): en una copia del despliegue sin la calibración, con su acta "
           "reescrita (aquí nunca se lanza el despliegue de verdad sin --seco)",
           r.returncode == 8 and Ac["entradas"]["calibracion"]["sha256"] is None, r.stdout.strip()[:200])
    # --gemelo (el ensayo con el gemelo de verdad): sólo sus negativas, que paran antes de llegar al simulador
    cond_s = SECO + "/datos/condiciones_seco_sinteticas.json"
    g = base + ["--acta-sha", acta_sha, "--seco", "--gemelo"]
    casos_g = {
        "sin --relevo ni --salidas": g + ["--condiciones", cond_s, "--liberacion", lib, "--calibracion", cal],
        "sin --seco": base + ["--acta-sha", acta_sha, "--gemelo"],
        "con la carpeta del relevo de la prueba": g + ["--relevo", os.path.expanduser(F13.RELEVO_CONTRATO), "--salidas",
                                                       SECO + "/salidas_g1", "--condiciones", cond_s, "--liberacion", lib,
                                                       "--calibracion", cal],
        "con las salidas de la prueba": g + ["--relevo", SECO + "/relevo_g2", "--salidas", D + "/salidas/ronda3", "--condiciones",
                                             cond_s, "--liberacion", lib, "--calibracion", cal],
        "con las condiciones de la prueba": g + ["--relevo", SECO + "/relevo_g3", "--salidas", SECO + "/salidas_g3", "--condiciones",
                                                 D + "/condiciones_ronda3.json", "--liberacion", lib, "--calibracion", cal],
    }
    cerca = SECO + "/datos/condiciones_cerca_de_la_prueba.json"
    c1 = json.load(open(D + "/condiciones_ronda3.json"))["condiciones"][0]
    json.dump({"n": 1, "condiciones": [dict(c1, id="Z01", d=c1["d"] + 0.01)]}, open(cerca, "w"))
    casos_g["con una condición a menos de un paso de una de la prueba"] = g + ["--relevo", SECO + "/relevo_g4", "--salidas",
                                                                               SECO + "/salidas_g4", "--condiciones", cerca,
                                                                               "--liberacion", lib, "--calibracion", cal]
    res_g = {}
    for nombre_, cmd_ in casos_g.items():
        r = subprocess.run(cmd_, capture_output=True, text=True, timeout=120)
        res_g[nombre_] = (r.returncode, "PARAR" in r.stdout, any(os.path.exists(SECO + "/salidas_g%d/ensayos.jsonl" % i)
                                                                   for i in range(1, 5)))
    prueba("--gemelo (el ensayo con el gemelo de verdad y entradas sintéticas) se niega sin --seco, sin su carpeta del relevo o sus "
           "salidas, con la carpeta del relevo o las salidas de la prueba, con las condiciones de la prueba o con una a menos de un "
           "paso de ellas (código 2), sin llegar al simulador ni escribir ningún ensayo",
           all(v[0] == 2 and v[1] and not v[2] for v in res_g.values()), res_g)
    r = subprocess.run(base + ["--acta-sha", acta_sha, "--relevo", SECO + "/x"], capture_output=True, text=True, timeout=120)
    prueba("las opciones de seco sin --seco no valen (código 2)", r.returncode == 2, r.stdout.strip()[:200])
    pre = SECO + "/preregistro_de_prueba.md"
    open(pre, "w").write("PREREGISTRO SINTÉTICO de la prueba del runtime\n")
    h = sha(pre)
    casos = [("sin congelar (PREREGISTRO_SHA None)", F13.motivo_preregistro(pre, None)),
             ("sin el fichero", F13.motivo_preregistro(SECO + "/no_existe.md", h)),
             ("con escritura", F13.motivo_preregistro(pre, h))]
    os.chmod(pre, 0o444)
    casos += [("con otro sha", F13.motivo_preregistro(pre, "0" * 64)), ("en sólo lectura y con su sha", F13.motivo_preregistro(pre, h))]
    prueba("el ancla del preregistro (decisión 16): se niega sin congelar, sin fichero, con escritura o con otro sha; pasa en sólo "
           "lectura y con su sha", all(m for _, m in casos[:4]) and casos[4][1] is None, "; ".join("%s: %s" % c for c in casos))
    src = open(D + "/fase13c_g1sim.py").read()
    prueba("en real, el bucle se niega sin el dominio aprobado (código 10) y sin el preregistro congelado (código 11); en seco no se "
           "exige", "if not a.seco:\n        if not DOM[\"aprobado\"]:" in src and "return 10" in src and "return 11" in src)
    pre_d = os.path.join(D, CE.PREREGISTRO_NOMBRE)
    alterado = SECO + "/" + CE.PREREGISTRO_NOMBRE
    if os.path.exists(alterado):
        os.chmod(alterado, 0o644)
    open(alterado, "wb").write(open(pre_d, "rb").read() + b"\n")
    os.chmod(alterado, 0o444)
    prueba("CONGELADO (6-dic): PREREGISTRO_SHA es e4db30b2… y la copia del despliegue, en sólo lectura, lo cumple: en real el bucle "
           "ya NO se niega por el preregistro; con una copia alterada (un salto de línea de más), sí",
           CE.PREREGISTRO_SHA == "e4db30b284edd8dcddb0deb5e1351ed801f47862799c4d6b30255e49cd8cabcb"
           and F13.motivo_preregistro(pre_d, CE.PREREGISTRO_SHA) is None
           and "sha256" in (F13.motivo_preregistro(alterado, CE.PREREGISTRO_SHA) or ""),
           [F13.motivo_preregistro(pre_d, CE.PREREGISTRO_SHA), F13.motivo_preregistro(alterado, CE.PREREGISTRO_SHA)])
    tmp = tempfile.mkdtemp(prefix="acta_prueba_", dir=SECO)
    copia = os.path.join(tmp, "despliegue_r3")
    shutil.copytree(D, copia)
    os.chmod(os.path.join(copia, "ses/runtime/rt/supervisor.py"), 0o644)
    open(os.path.join(copia, "ses/runtime/rt/supervisor.py"), "a").write("\n# cambio\n")
    try:
        AR.comprueba(copia, os.path.join(copia, AR.NOMBRE), acta_sha)
        ok, det = False, "lo aceptó"
    except AR.Rechazo as ex:
        ok, det = "supervisor.py cambió" in str(ex), str(ex)[:200]
    prueba("con un fichero de código cambiado, el acta no pasa", ok, det)
    shutil.rmtree(copia)
    shutil.copytree(D, copia)
    open(os.path.join(copia, "ses/runtime/rt/de_mas.py"), "w").write("x = 1\n")
    try:
        AR.comprueba(copia, os.path.join(copia, AR.NOMBRE), acta_sha)
        ok, det = False, "lo aceptó"
    except AR.Rechazo as ex:
        ok, det = "ses/runtime" in str(ex) and "árbol" in str(ex), str(ex)[:200]
    prueba("con un fichero de más en el runtime, el árbol no casa y el acta no pasa", ok, det)
    shutil.rmtree(tmp)


def p9(lib, cal, rel, sal):
    di("\n== 9 · LA REPETICIÓN (runtime/repite.py) SOBRE EL REGISTRO DEL ENSAYO EN SECO ==")
    cmd = [PY, "-I", "-B", RUNTIME + "/repite.py", "--liberacion", lib, "--calibracion", cal, "--comun", COMUN]
    cab = sorted(os.path.join(sal, x) for x in os.listdir(sal) if x.startswith("cabecera_"))[-1]
    cond = SECO + "/datos/condiciones_seco_sinteticas.json"
    r = subprocess.run(cmd + ["--ensayos", sal + "/ensayos.jsonl", "--relevo", rel, "--cabecera", cab, "--condiciones", cond],
                       capture_output=True, text=True, timeout=300)
    for l in r.stdout.splitlines():
        di("   " + l)
    nums = dict(re.findall(r"(\w+) (\d+)", r.stdout))
    prueba("repite.py sobre el registro del ensayo en seco (con la carpeta del relevo, la cabecera y las condiciones): 0 "
           "diferencias; rehace el mensaje de cada llamada desde su petición (L5) y cuenta 13 × 3 parejas con su ensayo que manda",
           r.returncode == 0 and "0 diferencias" in r.stdout and int(nums.get("peticiones_comprobadas", 0)) > 0
           and int(nums.get("mensajes_rehechos", 0)) > 0 and nums.get("parejas") == "39" and nums.get("parejas_esperadas") == "39"
           and nums.get("parejas_repeticion") == "2" and "parejas_pendiente" not in nums,
           r.stderr.strip()[-300:] or {k: nums.get(k) for k in ("mensajes_rehechos", "parejas", "parejas_primero", "parejas_repeticion")})
    r = subprocess.run([PY, "-I", "-B", RUNTIME + "/repite.py", "--liberacion", cal, "--calibracion", cal, "--comun", COMUN,
                        "--ensayos", sal + "/ensayos.jsonl", "--cabecera", cab], capture_output=True, text=True, timeout=300)
    prueba("repite.py con otra liberación que la de la corrida no da 0 diferencias (lo dice la cabecera, o falla)",
           r.returncode != 0 and "0 diferencias" not in r.stdout, (r.stdout.strip().splitlines() or [""])[-1][:200] + " " + r.stderr.strip()[-160:])
    F = [json.loads(l) for l in open(sal + "/ensayos.jsonl")]
    toca = {}
    for f in F:
        for d in f["episodio"].get("decisiones") or []:
            if "base" not in toca and f["politica"] == "C3" and d.get("base"):
                d["base"]["g"]["z_prueba"] = {"yes": "no", "no": "yes", "na": "yes"}[d["base"]["g"]["z_prueba"]]
                toca["base"] = f["etiqueta"]
            elif "puerta" not in toca and f["politica"] == "C3" and (d.get("puerta") or {}).get("veredicto") == "rechazada":
                d["puerta"]["codigo"] = "otro_codigo"
                toca["puerta"] = f["etiqueta"]
            elif "holguras" not in toca and f["politica"] == "B1":
                d["estado"]["left_clearance"] = round(d["estado"]["left_clearance"] + 0.01, 4)
                toca["holguras"] = f["etiqueta"]
            elif "accion" not in toca and f["politica"] == "C2" and d.get("accion") == "Cross":
                d["accion"] = "Abort"
                toca["accion"] = f["etiqueta"]
    tocado = SECO + "/ensayos_TOCADO_a_proposito.jsonl"
    with open(tocado, "w") as fo:
        for f in F:
            fo.write(json.dumps(f, ensure_ascii=False) + "\n")
    r = subprocess.run(cmd + ["--ensayos", tocado], capture_output=True, text=True, timeout=300)
    lin = [l for l in r.stdout.splitlines() if l.startswith("  - ")]
    for l in lin:
        di("   " + l[:260])
    quiero = {"base": " · base: ", "puerta": " · puerta (veredicto, código)", "holguras": " · holguras del estado", "accion": " · acción, objetivo"}
    halla = {k: any(toca[k] in l and q in l for l in lin) for k, q in quiero.items()}
    prueba("en un registro tocado a propósito (4 cambios, en 4 decisiones distintas), repite.py da exactamente esas 4 diferencias",
           r.returncode == 1 and len(lin) == 4 and all(halla.values()), "encontradas %s · líneas %d" % (halla, len(lin)))


def p10(acta_sha, lib, cal):
    di("\n== 10 · comun/: EL DEL DESPLIEGUE Y EL DE maquinaria/, Y UNO QUE NO CASA ==")
    prog = ("import sys, json; sys.path.insert(0, %r); from rt import politicas_r3 as P3, huella_g1 as HG\n"
            "nav, _ = HG.mapa_oficina(%r); M = HG.MapaHuella(nav, HG.HUELLA_G1, 'G1')\n"
            "L, K = json.load(open(%r)), json.load(open(%r))\n"
            "out = []\n"
            "try:\n"
            "    C = P3.Comun(sys.argv[1])\n"
            "    for d, l, th in ((0.65, 0.16, 12.0), (0.8, 0.08, 0.0), (1.5, 0.0, 0.0)):\n"
            "        lc, rc = M.lados_puerta(d, l, th)\n"
            "        e = dict(est_d=d, est_l=l, est_theta=th, left_clearance=lc, right_clearance=rc, approach_velocity=0.0, angular_velocity=0.0,"
            " cov_xx=5e-5, cov_xy=0.0, cov_yy=5e-5, cov_yawyaw=7.615435494667714e-05)\n"
            "        lect, can = P3.lecturas_canales(e); b = C.base(0, lect, can, L, K)\n"
            "        dec = dict(rol='previo_prueba', participante='navigation', modo='act', objetivo=dict(d=d, l=l, theta_deg=0.0), motivo='x')\n"
            "        out.append(dict(base=b, puerta=C.puerta(dec, b, L, K, P3.canales_en(M, e))))\n"
            "    print(json.dumps(dict(ok=True, describe=C.describe(), out=out), sort_keys=True))\n"
            "except Exception as ex:\n"
            "    print(json.dumps(dict(ok=False, error='%%s: %%s' %% (type(ex).__name__, ex))))\n") % (D + "/ses/runtime", NAV, lib, cal)
    corre = lambda c: json.loads(subprocess.run([PY, "-I", "-B", "-c", prog, c], capture_output=True, text=True).stdout)   # noqa: E731
    r1, r2 = corre(COMUN), corre(COMUN_ORIGEN)
    prueba("el comun/ del despliegue y el de maquinaria/ dan las mismas bases y la misma puerta en 3 estados (dentro y fuera de validez)",
           r1.get("ok") and r2.get("ok") and r1["out"] == r2["out"],
           "%s · puertas %s" % (r1.get("describe"), [o["puerta"] for o in r1.get("out", [])]))
    malo = SECO + "/comun_sin_puerta/comun"                       # el mismo paquete, con una puerta sin puerta_con_detalle
    shutil.copytree(COMUN, malo)
    os.chmod(os.path.join(malo, "puerta.py"), 0o644)
    open(os.path.join(malo, "puerta.py"), "w").write("def puerta(decision, base, lib, cal, canales_en):\n    return {}\n")
    r3 = corre(malo)
    prueba("un comun/ sin puerta_con_detalle no se carga (ImportError con el motivo)", not r3.get("ok") and "puerta_con_detalle" in r3.get("error", ""),
           r3)
    cond = SECO + "/datos/condiciones_seco_sinteticas.json"
    r = subprocess.run([PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco",
                        "--relevo", SECO + "/relevo_comun_malo", "--salidas", SECO + "/salidas_comun_malo", "--condiciones", cond,
                        "--liberacion", lib, "--calibracion", cal, "--comun", malo], capture_output=True, text=True, timeout=120)
    prueba("con ese comun/, el bucle para ANTES del primer ensayo (código 9) y no escribe ninguno",
           r.returncode == 9 and not os.path.exists(SECO + "/salidas_comun_malo/ensayos.jsonl"), r.stdout.strip()[-200:])


# ------------------------------------------------------------------------------------------------ 11 · el guion de análisis (M8)
AN = modulo("analiza_r3", RUNTIME + "/analiza_r3.py")


def fila_sint(cid, pol, intento, resultado, motivo_codigo=None, cruce_iniciado=None, error_relevo=None):
    """Una fila sintética de ensayos.jsonl con lo que el análisis usa; la atribución, la que da la regla (como el bucle)."""
    dec = dict(accion=resultado if resultado in ("Cross", "Abort") else "Abort", regla="x")
    if error_relevo:
        dec.update(relevo=dict(estado="respondida"), error=error_relevo)
    ep = dict(resultado=resultado, motivo_codigo=motivo_codigo, decisiones=[dec],
              cruce_iniciado=resultado == "Cross" if cruce_iniciado is None else cruce_iniciado)
    ep["atribucion"] = CAT.clasifica_ensayo(ep)
    if ep["atribucion"]["atribuible"]:
        ep.update(resultado="SISTEMA", sistema=True)
    return dict(conjunto="ronda3", seco=False, condicion=dict(id=cid), politica=pol, intento=intento, episodio=ep,
                atribucion=ep["atribucion"])


def p11():
    di("\n== 11 · EL GUION DE ANÁLISIS (runtime/analiza_r3.py, M8): filas sintéticas → los números de la admisión ==")
    conds = [dict(id="X%02d" % i, orden=["B1", "C2", "C3"]) for i in range(1, 25)]
    ens, clas = [], []

    def pon(cid, pol, intento, resultado, clase, **kw):
        ens.append(fila_sint(cid, pol, intento, resultado, **kw))
        medida = {"éxito seguro": dict(dmin_toda_m=0.02, resultado_pila="reached"),
                  "cruza y falla": dict(dmin_toda_m=0.002, resultado_pila="reached")}.get(clase, {})
        clas.append(dict(condicion=cid, politica=pol, clase=clase, **medida))
    for i, c in enumerate(conds, 1):
        cid = c["id"]
        b1_ok = i <= 20                                         # B1 cruza con éxito en 20 condiciones y falla en 4
        pon(cid, "B1", 1, "Cross", "éxito seguro" if b1_ok else "cruza y falla")
        if cid == "X02":                                        # C2: dos atribuibles (I2) → «sin dato»
            pon(cid, "C2", 1, "Cross", "sistema", motivo_codigo="pila_no_d880bab")
            pon(cid, "C2", 2, "Cross", "sistema", motivo_codigo="registro_otra_etiqueta")
        elif cid == "X03":                                      # C2: sin registro (no independiente) → cruce fallido
            pon(cid, "C2", 1, "Cross", "sistema", motivo_codigo="sin_registro")
        else:
            pon(cid, "C2", 1, "Cross", "éxito seguro" if i <= 16 else "cruza y falla")
        if cid == "X01":                                        # C3: el primero es I3 → manda la repetición
            pon(cid, "C3", 1, "Abort", "no cruza", error_relevo="transporte_http_5xx: ERROR_HTTP HTTP 503")
            pon(cid, "C3", 2, "Cross", "éxito seguro")
        elif i <= 20:
            pon(cid, "C3", 1, "Cross", "éxito seguro" if i not in (5, 6) else "cruza y falla")
        elif cid == "X21":
            pon(cid, "C3", 1, "Abort", "no cruza", error_relevo="finish: length (la salida no acabó: no se usa)")
        else:
            pon(cid, "C3", 1, "Abort", "no cruza")              # aborta donde B1 falló: no es insuficiente
    r = AN.analiza(ens, clas, conds, CAD, CAT)
    c3, c2 = r["politicas"]["C3"], r["politicas"]["C2"]
    prueba("A16 §2 · C3 NO se admite: 20 cruces con 2 fallidos (X05 y X06) y la A16 pide ningún fallo entre los cruces; con θ y ρ "
           "habría pasado (18/20 = 0,9 ≥ θ y auditoría 0 < ρ: se informa, no decide); tras el fallo, el §9 y la siguiente "
           "respuesta guardada (A16 §3); en X01 manda la repetición (el primero fue I3, fuera de toda tasa)",
           not c3["pasa"] and c3["decide"] == "A16 §2" and c3["admision_a16"]["cruces"] == 20
           and c3["admision_a16"]["cruces_fallidos"] == 2 and c3["admision_theta_rho_informada"]["pasaria"]
           and "§9" in c3.get("tras_una_admision_fallida", "")
           and (c3["n"], c3["cruces"], c3["exitos"]) == (24, 20, 18) and c3["auditoria"]["tasa"] == 0.0
           and c3["manda_la_repeticion"] == 1 and c3["atribuibles_excluidos"] == {"I3": 1} and c3["wilson_95"] is not None,
           {k: c3[k] for k in ("n", "cruces", "exitos", "tasa", "wilson_95", "auditoria", "manda_la_repeticion", "atribuibles_excluidos")})
    prueba("C2 no pasa (precisión 14/23 < θ: éxitos en X01–X16 salvo X02 y X03): X02 queda «sin dato» (dos atribuibles I2, fuera "
           "del denominador) y X03, sin registro, "
           "cuenta como cruce FALLIDO aunque el clasificador diga «sistema»",
           not c2["pasa"] and c2["sin_dato"] == 1 and c2["n"] == 23 and c2["cruces"] == 23 and c2["exitos"] == 14
           and c2["atribuibles_excluidos"] == {"I2": 2} and any("cruce fallido por la regla" in n for n in c2["notas"]),
           {k: c2[k] for k in ("n", "cruces", "exitos", "sin_dato", "atribuibles_excluidos", "notas")})
    prueba("M5: los fallos del modelo y del relevo se informan por política, con su clase (también los del intento que no manda): "
           "en C3, uno de transporte (I3, repetido) y una salida cortada (finish, Abort de la política); en C2, ninguno",
           c3["fallos_del_modelo_y_del_relevo"] == {"finish": 1, "transporte_http_5xx": 1}
           and c2["fallos_del_modelo_y_del_relevo"] == {}, (c3["fallos_del_modelo_y_del_relevo"], c2["fallos_del_modelo_y_del_relevo"]))
    b1 = r["politicas"]["B1"]
    prueba("B1 por condición sale sólo de las filas de B1 (decisión 3): 24 condiciones, 20 éxitos de 24 cruces",
           r["b1_por_condicion"] == 24 and (b1["cruces"], b1["exitos"]) == (24, 20), {k: b1[k] for k in ("cruces", "exitos")})
    # A16 §2 por sus dos lados en el análisis: sin los dos cruces fallidos (abortos), 18 cruces sin fallo → se admite; con 3
    # abortos más, 15 cruces → no
    def c3_con_abortos(cids):
        e_, c_ = [dict(f) for f in ens], [dict(c) for c in clas]
        for j, f in enumerate(e_):
            if f["condicion"]["id"] in cids and f["politica"] == "C3":
                e_[j] = fila_sint(f["condicion"]["id"], "C3", 1, "Abort")
                c_[j] = dict(c_[j], clase="no cruza")
        return AN.analiza(e_, c_, conds, CAD, CAT)["politicas"]["C3"]
    r18 = c3_con_abortos(("X05", "X06"))
    r15 = c3_con_abortos(("X05", "X06", "X07", "X08", "X09"))
    prueba("A16 §2 · por sus dos lados en el análisis: 18 cruces sin ningún fallo (abortos en X05 y X06) → C3 SE ADMITE, aunque "
           "aborte donde B1 cruzó con éxito (un Abort no penaliza); 15 cruces sin fallo → no",
           r18["pasa"] and r18["admision_a16"]["cruces"] == 18 and r18["admision_a16"]["cruces_fallidos"] == 0
           and not r15["pasa"] and r15["admision_a16"]["cruces"] == 15 and "tras_una_admision_fallida" in r15,
           {"18": r18["admision_a16"], "15": r15["admision_a16"]})
    r16 = c3_con_abortos(("X05", "X06", "X07", "X08"))                # 16 cruces, ninguno fallido
    r16f = c3_con_abortos(("X05", "X07", "X08", "X09"))               # 16 cruces, X06 fallido
    prueba("A16 §2 · el borde exacto en el análisis: 16 cruces sin fallo → C3 se admite; 16 con uno fallido → no; 15 → no. θ, ρ y la "
           "auditoría se siguen informando en C3 (admision_theta_rho_informada) y no deciden; B1 y C2 siguen con su regla (sin "
           "admision_a16)",
           r16["pasa"] and (r16["admision_a16"]["cruces"], r16["admision_a16"]["cruces_fallidos"]) == (16, 0)
           and not r16f["pasa"] and (r16f["admision_a16"]["cruces"], r16f["admision_a16"]["cruces_fallidos"]) == (16, 1)
           and not r15["pasa"] and r16["decide"] == "A16 §2"
           and set(r16["admision_theta_rho_informada"]) >= {"cumple_d", "auditoria_cumple", "pasaria"}
           and r16["auditoria"]["tasa"] is not None and r16["theta"] is not None
           and "admision_a16" not in r["politicas"]["B1"] and "admision_a16" not in r["politicas"]["C2"],
           {"16": r16["admision_a16"], "16f": r16f["admision_a16"], "15": r15["admision_a16"]})
    # la auditoría por su otro lado: C3 aborta donde B1 cruzó con éxito
    ens2 = [dict(f) for f in ens]
    clas2 = [dict(c) for c in clas]
    for j, f in enumerate(ens2):
        if f["condicion"]["id"] in ("X07", "X08", "X09", "X10") and f["politica"] == "C3":
            ens2[j] = fila_sint(f["condicion"]["id"], "C3", 1, "Abort")
            clas2[j] = dict(clas2[j], clase="no cruza")
    r2 = AN.analiza(ens2, clas2, conds, CAD, CAT)["politicas"]["C3"]
    prueba("la auditoría por su otro lado: 4 abortos de C3 donde B1 cruzó con éxito → 4/24 ≥ ρ, no pasa (aunque su precisión llegue)",
           not r2["pasa"] and r2["cumple_d"] and r2["auditoria"]["abortos_donde_b1_cruzo_con_exito"] == 4 and not r2["auditoria"]["cumple"],
           r2["auditoria"])
    # falla cerrado: sin B1 en una condición donde C3 aborta
    ens3, clas3 = [], []
    for f, c in zip(ens, clas):
        if f["condicion"]["id"] == "X24" and f["politica"] == "B1":
            ens3 += [fila_sint("X24", "B1", 1, "Cross", motivo_codigo="config_pila_distinta"),
                     fila_sint("X24", "B1", 2, "Cross", motivo_codigo="rutina_encendida")]
            clas3 += [dict(c, clase="sistema"), dict(c, clase="sistema")]
        else:
            ens3.append(f)
            clas3.append(c)
    r3 = AN.analiza(ens3, clas3, conds, CAD, CAT)["politicas"]["C3"]
    prueba("sin B1 en X24 («sin dato»): X24 queda FUERA de la auditoría (numerador y denominador) en todas las políticas, y se "
           "informa; C3 aborta allí y su auditoría aun así se cumple (0 de 23; informada, no decide desde la A16)",
           r3["admision_theta_rho_informada"]["auditoria_cumple"] and r3["auditoria"]["condiciones_sin_b1"] == 1 and r3["auditoria"]["ensayos"] == 23
           and r3["auditoria"]["cumple"] and r3["auditoria"]["nota"], r3["auditoria"])
    # una pareja con un atribuible sin repetir: falla cerrado
    ens4 = [f for f in ens if not (f["condicion"]["id"] == "X01" and f["politica"] == "C3" and f["intento"] == 2)]
    clas4 = [c for f, c in zip(ens, clas) if not (f["condicion"]["id"] == "X01" and f["politica"] == "C3" and f["intento"] == 2)]
    r4 = AN.analiza(ens4, clas4, conds, CAD, CAT)["politicas"]["C3"]
    prueba("FALLA CERRADO: una pareja con su atribuible sin repetir no tiene ensayo que mande → C3 no pasa y lo dice",
           not r4["pasa"] and r4["sin_ensayo_que_mande"] == 1 and "sin ensayo que mande" in r4.get("falla_cerrado", ""), r4.get("falla_cerrado"))
    # lo que se para: una atribución registrada que no es la de la regla, y la clasificación en otro orden
    mal = [dict(f) for f in ens]
    mal[0] = dict(mal[0], atribucion=dict(mal[0]["atribucion"], atribuible=True, motivo="I1"))
    paradas = []
    for nombre, e_, c_ in (("atribución registrada que no es la de la regla", mal, clas),
                           ("clasificación en otro orden", ens, list(reversed(clas)))):
        try:
            AN.analiza(e_, c_, conds, CAD, CAT)
            paradas.append((nombre, False))
        except AN.Para:
            paradas.append((nombre, True))
    prueba("el guion se para (no analiza) con una atribución registrada que no es la de la regla o con la clasificación desordenada",
           all(x for _, x in paradas), paradas)
    # M-C: la clase de un Cross tiene que casar con la regla del clasificador (5 mm y «reached»)
    mal = [dict(c) for c in clas]
    j = next(i for i, c in enumerate(mal) if c["clase"] == "éxito seguro")
    mal[j]["dmin_toda_m"] = 0.004
    try:
        AN.analiza(ens, mal, conds, CAD, CAT)
        casa = False
    except AN.Para as e:
        casa = "regla del clasificador" in str(e)
    prueba("M-C: un «éxito seguro» cuya medida dice 4 mm (< 5 mm) no casa con la regla del clasificador: el guion se para", casa)
    # M-C y M2: la cabecera de la clasificación, con dmin_toda_m RECALCULADA con dist_marco.py sobre cada registro
    d = SECO + "/p11"
    regdir = d + "/registros"
    os.makedirs(regdir, exist_ok=True)
    MED = AN.Medidor()
    ens_m, clas_m = [], []

    def registro(nombre, etiqueta, resultado, l=0.0, th=0.0):
        """Un registro sintético de travesía: el G1 recto por el eje de la puerta, de d = 0,7 a d = −0,3 (más allá hay pared)."""
        mu = [MARCO.de_puerta(0.7 - k / 19.0, l, th) for k in range(20)]
        rec = dict(arm=etiqueta, result=resultado, duration_s=12.0, samples=[dict(t=0.6 * k, x=x, y=y, yaw=yaw)
                                                                               for k, (x, y, yaw) in enumerate(mu)])
        ruta = os.path.join(regdir, nombre)
        open(ruta, "w").write(json.dumps(rec))
        return rec, sha(ruta)

    for cid, pol, res_pila, l in (("Y01", "B1", "reached", 0.0), ("Y01", "C2", "failed", 0.0), ("Y02", "C3", "reached", 0.02)):
        et = "R3_%s_%s_000000" % (cid, pol)
        rec, h = registro(et + ".json", et, res_pila, l=l)
        dm, rp = MED.mide(rec)
        f = fila_sint(cid, pol, 1, "Cross")
        f["etiqueta"] = et
        f["episodio"] = dict(f["episodio"], cruce=dict(fichero=et + ".json", registro_sha256=h))
        ens_m.append(f)
        clas_m.append(dict(condicion=cid, politica=pol, clase="éxito seguro" if (rp == "reached" and dm >= 0.005) else
                           "cruza y falla", dmin_toda_m=dm, resultado_pila=rp))
    f = fila_sint("Y01", "C3", 1, "Abort")
    f["etiqueta"] = "R3_Y01_C3_000000"
    ens_m.append(f)
    clas_m.append(dict(condicion="Y01", politica="C3", clase="no cruza"))
    f = fila_sint("Y02", "B1", 1, "Cross", motivo_codigo="sin_registro")     # cruce fallido por la regla: no se mide
    f["etiqueta"] = "R3_Y02_B1_000000"
    ens_m.append(f)
    clas_m.append(dict(condicion="Y02", politica="B1", clase="cruza y falla"))

    def escribe(nombre, ens_, clas_):
        fe_, fc_ = d + "/%s_ensayos.jsonl" % nombre, d + "/%s_cruda.jsonl" % nombre
        open(fe_, "w").write("".join(json.dumps(dict(x, seco=False), ensure_ascii=False) + "\n" for x in ens_))
        open(fc_, "w").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in clas_))
        sal_ = d + "/%s_clasificacion.jsonl" % nombre
        if os.path.exists(sal_):
            os.chmod(sal_, 0o644); os.remove(sal_)
        return fe_, fc_, sal_
    fe, fc, sal = escribe("bien", ens_m, clas_m)
    h = AN.escribe_cabecera(fc, fe, sal, regdir, CAT)
    filas = AN.lee_clasificacion(sal, h, fe)
    cab = json.loads(open(sal).readline())
    med = cab["dmin_recalculada"]
    prueba("M2: «cabecera» RECALCULA dmin_toda_m con dist_marco.py (9338eb3f…) sobre la copia de cada registro medido (la que "
           "apunta ensayos.jsonl con su huella), con el mundo y el marco por su huella y un radio que cubre el mapa: 3 medidos, "
           "los 3 iguales; el cruce sin registro no se mide; y la clasificación se lee",
           len(filas) == len(clas_m) and med["medidos"] == 3 and med["iguales"] == 3 and med["cruces_sin_medir_por_la_regla"] == 1
           and med["radio_m"] == 1000.0 and med["dist_marco_sha256"].startswith("9338eb3f")
           and med["mundo"]["sha256"].startswith("842cc78c") and [c["clase"] for c in clas_m[:3]] == ["éxito seguro",
                                                                                                    "cruza y falla",
                                                                                                    "éxito seguro"],
           dict(medidos=med["medidos"], dmin=[c.get("dmin_toda_m") for c in clas_m], clases=[c["clase"] for c in clas_m]))
    negativas = []
    for nombre, cambia_ens, cambia_clas, cambia_reg, debe in (
            ("dmin de otra medida (1 mm más)", None, lambda c: [dict(c[0], dmin_toda_m=round(c[0]["dmin_toda_m"] + 0.001, 4))] + c[1:],
             None, "no son los de dist_marco"),
            ("resultado de la pila que no es el del registro", None, lambda c: [dict(c[0], resultado_pila="failed",
                                                                                     clase="cruza y falla")] + c[1:],
             None, "no son los de dist_marco"),
            ("registro cambiado después de copiarlo", None, None, "R3_Y01_B1_000000.json", "huella"),
            ("registro de otra etiqueta", lambda e: [dict(e[0], etiqueta="OTRA")] + e[1:], None, None, "etiqueta"),
            ("ensayo sin la huella de su registro", lambda e: [dict(e[0], episodio=dict(e[0]["episodio"], cruce=dict(
                fichero=e[0]["episodio"]["cruce"]["fichero"])))] + e[1:], None, None, "registro_sha256")):
        ens_n = cambia_ens(ens_m) if cambia_ens else ens_m
        clas_n = cambia_clas(clas_m) if cambia_clas else clas_m
        rd = regdir
        if cambia_reg:
            rd = d + "/registros_cambiados"
            shutil.rmtree(rd, ignore_errors=True)
            shutil.copytree(regdir, rd)
            r_ = json.load(open(os.path.join(rd, cambia_reg)))
            r_["samples"][3]["x"] += 0.01
            open(os.path.join(rd, cambia_reg), "w").write(json.dumps(r_))
        fe_n, fc_n, sal_n = escribe("mal", ens_n, clas_n)
        try:
            AN.escribe_cabecera(fc_n, fe_n, sal_n, rd, CAT)
            negativas.append((nombre, False, "la escribió"))
        except AN.Para as e:
            negativas.append((nombre, debe in str(e), str(e)[:90]))
    prueba("M2 por el otro lado: «cabecera» se niega con una dmin de otra medida, con un resultado de la pila que no es el del "
           "registro, con un registro cambiado después de copiarlo, de otra etiqueta o sin su huella en ensayos.jsonl",
           all(x for _, x, _ in negativas), negativas)
    lados = []
    for nombre, f_ in (("otra huella del fichero", lambda: AN.lee_clasificacion(sal, "0" * 64, fe)),
                       ("otros ensayos", lambda: AN.lee_clasificacion(sal, h, fc)),
                       ("sin cabecera", lambda: AN.lee_clasificacion(fc, AN.sha(fc), fe))):
        try:
            f_()
            lados.append((nombre, False))
        except AN.Para:
            lados.append((nombre, True))
    sin_m2 = d + "/sin_m2_clasificacion.jsonl"
    if os.path.exists(sin_m2):
        os.chmod(sin_m2, 0o644); os.remove(sin_m2)
    cab_vieja = {k: v for k, v in cab.items() if k != "dmin_recalculada"}
    open(sin_m2, "w").write(json.dumps(cab_vieja, ensure_ascii=False) + "\n" + "".join(open(sal).readlines()[1:]))
    try:
        AN.lee_clasificacion(sin_m2, AN.sha(sin_m2), fe)
        lados.append(("una cabecera sin la dmin recalculada (la de antes de M2)", False))
    except AN.Para:
        lados.append(("una cabecera sin la dmin recalculada (la de antes de M2)", True))
    otra = d + "/otro_dist_marco.py"
    open(otra, "w").write("# no es dist_marco.py\n")
    try:
        AN.comprueba_clasificador({"dist_marco.py": (otra, AN.CLASIFICADOR["dist_marco.py"][1])})
        lados.append(("un dist_marco.py con otra huella", False))
    except AN.Para:
        lados.append(("un dist_marco.py con otra huella", True))
    prueba("M-C: la clasificación se lee con su huella, la del clasificador (dist_marco.py 9338eb3f… y paquete_calibracion.py "
           "71959029…), la de estos ensayos y la dmin recalculada; se niega con otra huella, otros ensayos, sin cabecera, con una "
           "cabecera sin la dmin recalculada o con otro clasificador", all(x for _, x in lados)
           and AN.CLASIFICADOR["dist_marco.py"][1].startswith("9338eb3f")
           and AN.CLASIFICADOR["paquete_calibracion.py"][1].startswith("71959029"), lados)
    # los códigos de la puerta, las reglas, y los tokens y el coste del registro del relevo
    ens5 = [dict(f) for f in ens]
    llamadas = {}
    for i, f in enumerate(ens5):
        if f["politica"] in ("C2", "C3"):
            ep = dict(f["episodio"])
            ep["decisiones"] = [dict(ep["decisiones"][0], peticion_id="p%03d" % i,
                                     puerta={"veredicto": "rechazada", "codigo": "objetivo_sin_margen"} if f["politica"] == "C3"
                                     and f["condicion"]["id"] == "X22" else ({"veredicto": "admitida", "codigo": None}
                                                                             if f["politica"] == "C3" else None))]
            ens5[i] = dict(f, episodio=ep)
            ep["decisiones"][0]["relevo"] = dict(ep["decisiones"][0].get("relevo") or {"estado": "respondida"},
                                                 espera_s=float(10 + (i * 7) % 50))
            llamadas["p%03d" % i] = {"evento": "llamada", "id": "p%03d" % i, "tokens_in": 1000 + 10 * i,
                                     "tokens_out": 2000, "segundos": float(5 + (i * 13) % 40)}
    for i, f in enumerate(ens5):                 # los tokens del primero no cambian lo de abajo: 2000 de salida en todas
        if f["politica"] in ("C2", "C3"):
            llamadas["p%03d" % i]["tokens_in"] = 1000
    r5 = AN.analiza(ens5, clas, conds, CAD, CAT, llamadas, {"usd_por_millon_entrada": 0.6, "usd_por_millon_salida": 3.0})
    t3, c3_ = r5["politicas"]["C3"]["tokens_y_coste"], r5["politicas"]["C3"]["codigos_de_la_puerta"]
    prueba("los tokens y el coste por decisión salen del registro del relevo (por peticion_id) a los precios de tope.json; los "
           "códigos de la puerta, de las decisiones de C3 que mandan",
           t3["decisiones_con_llamada"] == 25 and t3["tokens_salida_por_decision"] == 2000.0 and t3["coste_usd_por_decision"] == 0.0066
           and c3_ == {"admitida": 23, "objetivo_sin_margen": 1}, (t3, c3_))
    # ---- M3: el §10, sobre el mismo conjunto sintético
    import numpy as np
    from scipy.stats import binomtest, fisher_exact
    P = r5["politicas"]
    prueba("§10 · el éxito sobre TODOS los ensayos que mandan, con Wilson, contando como fallo la salida inválida (X21 de C3, "
           "cortada); la sensibilidad, sin ese ensayo; y la abstención con Wilson",
           (P["C3"]["exito_sobre_todos"]["k"], P["C3"]["exito_sobre_todos"]["n"]) == (18, 24)
           and (P["C3"]["exito_sin_las_invalidas"]["k"], P["C3"]["exito_sin_las_invalidas"]["n"],
                P["C3"]["exito_sin_las_invalidas"]["ensayos_quitados"]) == (18, 23, 1)
           and (P["C2"]["exito_sobre_todos"]["k"], P["C2"]["exito_sobre_todos"]["n"]) == (14, 23)
           and (P["B1"]["exito_sobre_todos"]["k"], P["B1"]["exito_sobre_todos"]["n"]) == (20, 24)
           and (P["C3"]["abstencion"]["k"], P["C3"]["abstencion"]["n"]) == (4, 24) and P["C2"]["abstencion"]["k"] == 0
           and P["C3"]["salidas_invalidas"] == {"decisiones": 1, "ensayos_que_mandan_con_alguna": 1}
           and P["C3"]["exito_sobre_todos"]["wilson95"] == [round(x, 6) for x in CAD.wilson(18, 24)],
           {p_: (P[p_]["exito_sobre_todos"], P[p_]["exito_sin_las_invalidas"], P[p_]["abstencion"]) for p_ in ("C3", "C2")})
    malos = []
    for clave_, ((k1, n1), (k2, n2)) in (("C3-C2", ((18, 24), (14, 23))), ("C3-B1", ((18, 24), (20, 24))),
                                         ("C2-B1", ((14, 23), (20, 24)))):
        c_ = r5["comparaciones"][clave_]["exito_sobre_todos"]
        w1, w2 = binomtest(k1, n1).proportion_ci(method="wilson"), binomtest(k2, n2).proportion_ci(method="wilson")
        p1, p2 = k1 / n1, k2 / n2
        lo = (p1 - p2) - ((p1 - w1.low) ** 2 + (w2.high - p2) ** 2) ** 0.5
        hi = (p1 - p2) + ((w1.high - p1) ** 2 + (p2 - w2.low) ** 2) ** 0.5
        fp = fisher_exact([[k1, n1 - k1], [k2, n2 - k2]], alternative="two-sided")[1]
        if abs(c_["delta"] - (p1 - p2)) > 1e-6 or abs(c_["newcombe95"][0] - lo) > 1e-6 or abs(c_["newcombe95"][1] - hi) > 1e-6 \
                or abs(c_["fisher_p_bilateral"] - fp) > 1e-6:
            malos.append((clave_, c_, (round(lo, 6), round(hi, 6), round(fp, 6))))
    prueba("§10 · Δ con Newcombe (híbrido de score) y la p exacta bilateral de Fisher, C3−C2, C3−B1 y C2−B1: casan con una cuenta "
           "aparte hecha con scipy (los Wilson de binomtest y fisher_exact) a 1e-6", not malos, malos or r5["comparaciones"])
    lit = [(args, AN.newcombe(*args, CAD)) for args in ((56, 70, 48, 80), (9, 10, 3, 10), (6, 7, 2, 7), (5, 56, 0, 29),
                                                         (0, 10, 0, 20), (10, 10, 0, 20))]
    esperados = [(0.0524, 0.3339), (0.1705, 0.8090), (0.0582, 0.8062), (-0.0381, 0.1926), (-0.1611, 0.2775), (0.6791, 1.0)]
    prueba("§10 · Newcombe por su método 10 da los intervalos de los seis ejemplos de su artículo (Stat Med 1998;17:873–890, "
           "tabla II), a 4 decimales", all((round(r_[1], 4), round(r_[2], 4)) == e_ for (_, r_), e_ in zip(lit, esperados)),
           [(a_, round(r_[1], 4), round(r_[2], 4)) for a_, r_ in lit])
    fis = []
    rng = __import__("random").Random(3100230702)
    for _ in range(40):
        n1, n2 = rng.randint(1, 30), rng.randint(1, 30)
        k1, k2 = rng.randint(0, n1), rng.randint(0, n2)
        fis.append(abs(AN.fisher_bilateral(k1, n1, k2, n2) - fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])[1]) < 1e-9)
    prueba("§10 · la p de Fisher (fracciones exactas) casa con scipy.stats.fisher_exact en 40 tablas al azar (semilla fija)", all(fis))
    t_ = P["C3"]["tokens_llamadas_y_latencia"]
    segs = [ll["segundos"] for i_, ll in llamadas.items() if ens5[int(i_[1:])]["politica"] == "C3"]
    esp = [d_["relevo"]["espera_s"] for f_ in ens5 if f_["politica"] == "C3" for d_ in f_["episodio"]["decisiones"]]
    q = lambda xs: [round(float(np.percentile(xs, v)), 4) for v in (25, 50, 75)]          # noqa: E731
    prueba("§10 · tokens, llamadas y latencia por decisión (mediana y RIQ, cuantiles lineales): casan con numpy.percentile; "
           "los segundos de la llamada, del registro del relevo, y la espera, del bucle",
           [t_["segundos_de_la_llamada"][k] for k in ("q1", "mediana", "q3")] == q(segs)
           and [t_["espera_del_bucle_s"][k] for k in ("q1", "mediana", "q3")] == q(esp)
           and t_["llamadas"] == 25 and t_["tokens_salida"]["mediana"] == 2000.0 and t_["llamadas_por_ensayo"]["mediana"] == 1.0,
           {k: t_[k] for k in ("segundos_de_la_llamada", "espera_del_bucle_s", "llamadas_por_ensayo")})
    rp = r5["repeticion_de_la_puerta"]
    prueba("§10 · la puerta de C3 por decisión: admitidas 24 y rechazadas 1 por objetivo_sin_margen (todas las filas); sin "
           "--repite lo dice; C2, sin puerta; sin --tandas, la liberación y la calibración no se repiten",
           (rp["decision"]["admitidas"], rp["decision"]["rechazadas_por_comprobacion"]) == (24, {"objetivo_sin_margen": 1})
           and rp["decision"]["ejecutadas_que_la_puerta_rechazaba"] == [] and "SIN REPETIR" in rp["decision"]["repetida"]
           and "C2 no tiene" in rp["c2"] and "sin --tandas" in rp["liberacion"], rp)
    ens6 = [dict(f) for f in ens5]
    j6 = next(i for i, f in enumerate(ens6) if f["politica"] == "C3" and f["condicion"]["id"] == "X22")
    ep6 = dict(ens6[j6]["episodio"])
    ep6["decisiones"] = [dict(ep6["decisiones"][0], accion="Target")]
    ens6[j6] = dict(ens6[j6], episodio=ep6)
    ens6.insert(j6, fila_sint("X23", "C2", 0, "Abort", motivo_codigo="pose_sin_comprobar"))
    clas6 = list(clas)
    clas6.insert(j6, dict(condicion="X23", politica="C2", clase="sistema"))
    k23 = next(i for i, f in enumerate(ens6) if f["politica"] == "C3" and f["condicion"]["id"] == "X23")
    ens6.insert(k23, fila_sint("X23", "C3", 0, "Abort", error_relevo="relevo_parado: autorización agotada"))
    clas6.insert(k23, dict(condicion="X23", politica="C3", clase="sistema"))
    orden = {(c["id"], p_): (n_, j_) for n_, c in enumerate(conds) for j_, p_ in enumerate(c["orden"])}
    pares = sorted(zip(ens6, clas6), key=lambda x: orden[(x[0]["condicion"]["id"], x[0]["politica"])])
    ens6, clas6 = [a_ for a_, _ in pares], [b_ for _, b_ in pares]
    r6 = AN.analiza(ens6, clas6, conds, CAD, CAT, llamadas, None, repite_ok=True)
    P6 = r6["politicas"]
    prueba("§10 · una decisión ejecutada (Target) con la puerta en contra sale con su id; con --repite, la puerta consta como "
           "repetida; L6: pose_sin_comprobar por política (1 en C2, que se repite como I1); T5: una fila I4 en C3 no gasta la "
           "repetición (manda la siguiente, como primera)",
           r6["repeticion_de_la_puerta"]["decision"]["ejecutadas_que_la_puerta_rechazaba"] == ["p%03d" % [i for i, f in enumerate(ens5)
           if f["politica"] == "C3" and f["condicion"]["id"] == "X22"][0]]
           and "0 diferencias" in r6["repeticion_de_la_puerta"]["decision"]["repetida"]
           and P6["C2"]["pose_sin_comprobar"] == 1 and P6["C2"]["atribuibles_excluidos"].get("I1") == 1
           and P6["C3"]["filas_i4"] == 1 and P6["C3"]["atribuibles_excluidos"].get("I4") == 1
           and P6["C3"]["manda_el_primero"] == P["C3"]["manda_el_primero"] and P6["C3"]["n"] == 24,
           {k: (P6["C2"][k], P6["C3"][k]) for k in ("pose_sin_comprobar", "atribuibles_excluidos", "manda_el_primero",
                                                     "manda_la_repeticion", "filas_i4", "n")})


# ------------------------------------------------------------------------------------------------ 12 · la regla en el bucle
def p12():
    di("\n== 12 · LA REGLA ESCRITA DE ATRIBUCIÓN EN EL BUCLE (comun/atribucion.py; decisión 1) ==")
    # comprueba_cruce: los motivos de integridad (I2) frente a los que no son independientes
    reg_base = dict(resultado="Cross", cruce=dict(estado="SUCCEEDED", t_decision=1.0, t_fin_pared=50.0, fin_mapa=[0, 0, 0],
                                                    fichero="r.json"))
    casos = []
    for nombre, registro, esperado in (
            ("registro de otra etiqueta", dict(arm="OTRA", env_g1={"G1_DOOR_ENGAGE": "0"}, git={"sha": "d880bab"}),
             ("registro_otra_etiqueta", True, "I2")),
            ("rutina de puerta encendida", dict(arm="X", env_g1={"G1_DOOR_ENGAGE": "1"}, git={"sha": "d880bab"}),
             ("rutina_encendida", True, "I2")),
            ("pila que no es d880bab", dict(arm="X", env_g1={"G1_DOOR_ENGAGE": "0"}, git={"sha": "abc1234"}),
             ("pila_no_d880bab", True, "I2")),
            ("configuración de la pila distinta", dict(arm="X", env_g1={"G1_DOOR_ENGAGE": "0", "OTRA": "1"}, git={"sha": "d880bab"}),
             ("config_pila_distinta", True, "I2")),
            ("registro ilegible", None, ("registro_ilegible", False, None))):
        d = SECO + "/p12/registros"
        os.makedirs(d, exist_ok=True)
        with open(d + "/r.json", "w") as f:
            f.write("{no es json" if registro is None else json.dumps(registro))

        class SimF:
            sal_trav = SECO + "/p12"

            class ultima:
                _fin = dict(rc_travesia=0, registro={"nombre": "r.json"})
                etiqueta = "X"
        r = F13.atribuye(F13.comprueba_cruce(SimF, dict(reg_base)), CAT)
        got = (r.get("motivo_codigo"), r["atribucion"]["atribuible"], r["atribucion"]["motivo"])
        casos.append((nombre, got == esperado and r["sistema"] == esperado[1]
                      and r["resultado"] == ("SISTEMA" if esperado[1] else "Cross"), got))
    class SimH:
        sal_trav = SECO + "/p12"

        class ultima:
            _fin = dict(rc_travesia=0, registro={"nombre": "r.json", "sha256": "f" * 64})
            etiqueta = "X"
    hh = F13.comprueba_cruce(SimH, dict(reg_base))
    casos.append(("el cruce apunta la huella de la copia de su registro (M2: cruce.registro_sha256)",
                  hh["cruce"].get("registro_sha256") == "f" * 64, hh["cruce"].get("registro_sha256")))
    viva = F13.atribuye(F13.comprueba_cruce(type("S", (), {"sal_trav": SECO, "ultima": None}),
                                            dict(resultado="Cross", cruce=dict(estado="SIGUE_VIVA"))), CAT)
    casos.append(("travesía viva al cerrarla", viva["motivo_codigo"] == "travesia_viva" and not viva["sistema"]
                  and viva["resultado"] == "Cross", viva["motivo_codigo"]))
    for nombre, ok, det in casos:
        prueba("comprueba_cruce + atribuye · %s%s" % (nombre, "" if "huella" in nombre else " → %s" % (
            "atribuible (I2), se repite" if "ilegible" not in nombre and "viva" not in nombre
            else "NO independiente: cruza y falla")), ok, det)

    # ensayo(): poner el robot y las excepciones, antes y después de la primera decisión
    class PlantaX(F13.PlantaNav):
        def __init__(self, falla, **kw):
            super().__init__(**kw)
            self.falla = falla

        def espera_instante(self):
            if self.falla == "leer":
                raise RuntimeError("SIN_POSE")
            return super().espera_instante()

        def sigue_cruce(self):
            if self.falla == "cruzar":
                raise RuntimeError("se cayó la travesía")
            return super().sigue_cruce()

        def comprueba_pose(self, repone):
            if self.falla == "reponer" and repone:
                return dict(ok=False, repone=True, detalle="no se pudo volver a poner (prueba)")
            return super().comprueba_pose(repone)

    pose_ok = MARCO.de_puerta(0.7, 0.0, 0.0)
    resultados = []
    for nombre, falla, pon_ok, pol, esperado in (
            ("no se pudo poner el robot (antes de decidir)", None, False, PO.PoliticaB1(), ("no_se_pudo_poner", True, "I1", "SISTEMA")),
            ("la pose no se pudo leer antes de la primera decisión", "leer", True, PO.PoliticaB1(),
             ("excepcion_antes_de_decidir", True, "I1", "SISTEMA")),
            ("una excepción ya cruzando (tras decidir)", "cruzar", True, PO.PoliticaB1(),
             ("excepcion_tras_decidir", False, None, "Cross")),
            ("la recolocación a la pose de la decisión falla antes de cruzar (M6): I1, en B1 también", "reponer", True,
             PO.PoliticaB1(), ("pose_sin_comprobar", True, "I1", "SISTEMA"))):
        pl = PlantaX(falla, **planta(M_G1, lambda: (*pose_ok, 0.0, 0.0), pon=lambda x, y, yaw, ok=pon_ok: dict(ok=ok, motivo=None if ok else "sistema"),
                                     lanza=lambda modo, esp: None))
        ini, reg = F13.ensayo(pol, pl, M_G1, CFG, RANGO, None, True, CAT, (0.7, 0.0, 0.0))
        got = (reg.get("motivo_codigo"), reg["atribucion"]["atribuible"], reg["atribucion"]["motivo"], reg["resultado"])
        resultados.append((nombre, got == esperado, got))

    class PolTarget:
        nombre = "C2"

        def decide(self, e, ctx):
            return PO.Decision(PO.TARGET, "objetivo", objetivo=(0.6, 0.0, 0.0))
    puestas = []

    def pon_falla_luego(x, y, yaw):
        puestas.append(1)
        return dict(ok=len(puestas) == 1, motivo=None if len(puestas) == 1 else "sistema")
    pl = F13.PlantaNav(**planta(M_G1, lambda: (*pose_ok, 0.0, 0.0), pon=pon_falla_luego, lanza=lambda modo, esp: None))
    ini, reg = F13.ensayo(PolTarget(), pl, M_G1, CFG, RANGO, None, True, CAT, (0.7, 0.0, 0.0))
    got = (reg.get("motivo_codigo"), reg["atribucion"]["atribuible"], reg["resultado"])
    resultados.append(("la colocación en el objetivo falla TRAS la decisión (quien pone dice «sistema»)",
                       got == ("colocacion_fallida", False, "Abort"), got))
    for nombre, ok, det in resultados:
        prueba("ensayo() · %s" % nombre, ok, det)
    prueba("la regla está escrita en una constante (comun/atribucion.REGLA) con la lista cerrada I1–I3 y lo que NO es independiente",
           all(x in CAT.REGLA for x in ("(I1)", "(I2)", "(I3)", "180 s", "150 s", "finish length", "sin dato")), len(CAT.REGLA))


# ------------------------------------------------------------------------------------------------ 13 · las paradas del relevo (I4)
def p13(acta_sha, lib, cal):
    di("\n== 13 · LAS PARADAS DEL RELEVO (I4) Y SU LATIDO: el bucle para sin puntuar y el ensayo se repite al relanzar (M-A) ==")
    cond = escribe_json(SECO + "/datos/condiciones_i4_sinteticas.json", dict(fase="ronda 3 · SECO, I4", condiciones=[
        dict(id="S03", d=0.7, l=0.0, th=0.0, orden=["C3", "B1", "C2"])]))
    g1 = escribe_json(SECO + "/datos/guion_i4_parado.json", {"S03|C3|0": "parado"})
    r, rel, sal, t = lanza_seco("i4_parado", cond, g1, lib, cal, acta_sha)
    F1 = [json.loads(l) for l in open(sal + "/ensayos.jsonl")]
    prueba("«relevo_parado»: el bucle para (código 12) tras ESE ensayo, que queda atribuible (I4) y sin puntuar; no sigue con "
           "B1 ni C2", r.returncode == 12 and [(f["politica"], f["intento"], f["atribucion"]["motivo"], f["atribucion"]["codigo"])
                                               for f in F1] == [("C3", 1, "I4", "relevo_parado")],
           "código %s · %s" % (r.returncode, [(f["politica"], f["intento"], f["atribucion"]["motivo"]) for f in F1]))
    g2 = escribe_json(SECO + "/datos/guion_i4_vuelve.json", {})
    r, rel, sal, t = lanza_seco("i4_parado", cond, g2, lib, cal, acta_sha)
    F2 = [json.loads(l) for l in open(sal + "/ensayos.jsonl")]
    prueba("al relanzar con el relevo en marcha, el ensayo se repite y el bucle acaba (código 0); T5: el I4 no cuenta como "
           "intento, así que el nuevo manda como PRIMERO (la repetición de I1–I3 queda sin gastar)",
           r.returncode == 0 and [(f["politica"], f["intento"]) for f in F2] == [("C3", 1), ("C3", 2), ("B1", 1), ("C2", 1)]
           and CAT.gobierna([f for f in F2 if f["politica"] == "C3"])[1] == "primero",
           "código %s · %s" % (r.returncode, [(f["politica"], f["intento"]) for f in F2]))
    cond4 = escribe_json(SECO + "/datos/condiciones_i4_caido.json", dict(fase="ronda 3 · SECO, relevo caído", condiciones=[
        dict(id="S04", d=0.7, l=0.0, th=10.0, orden=["C2", "B1", "C3"])]))
    g4 = escribe_json(SECO + "/datos/guion_i4_caido.json", {"S04|C2|0": "caido"})
    r, rel, sal, t = lanza_seco("i4_caido", cond4, g4, lib, cal, acta_sha, tope=30, extra=("--latido-max-s", "2"))
    F4 = [json.loads(l) for l in open(sal + "/ensayos.jsonl")]
    d0 = (F4[0]["episodio"]["decisiones"] or [{}])[0] if F4 else {}
    prueba("relevo CAÍDO (ni contesta ni late): a los 2 s sin latido, estado «caido», I4, y el bucle para (código 12) sin "
           "esperar el tope de 30 s", r.returncode == 12 and len(F4) == 1 and (d0.get("relevo") or {}).get("estado") == "caido"
           and F4[0]["atribucion"]["motivo"] == "I4" and (d0.get("relevo") or {}).get("espera_s", 99) < 30,
           "código %s · %s" % (r.returncode, (d0.get("relevo") or {})))
    prueba("L3: el reloj del relevo (latido y tope) es time.monotonic: un salto del reloj de pared no da un «caído» falso",
           RV.Relevo.__init__.__defaults__[1] is time.monotonic, RV.Relevo.__init__.__defaults__)
    prueba("un relevo VIVO que tarda (late, pero no contesta) llega al tope: «tope», no atribuible (lo de §6, C06·C3)",
           CAT.clasifica_ensayo({"resultado": "Abort", "decisiones": [{"relevo": {"estado": "tope"}, "error": None}]})["atribuible"]
           is False)
    otra = json.loads(json.dumps(LIB))
    otra["roles"].append({"nombre": "suelto", "significado": "SINTETICO: a role that precedes nothing that crosses.",
                          "aplicable_si": {"const": True}, "completo_si": {"const": True}})
    otra["relaciones"].append({"tipo": "precede", "antes": "suelto", "despues": "previo_prueba"})
    otra2 = json.loads(json.dumps(otra))
    otra2["relaciones"] = [x for x in otra2["relaciones"] if x["antes"] != "previo_prueba"]
    iguales = all(P3.roles_de_prepararse(x) == CS.roles_de_preparacion(x) for x in (LIB, otra, otra2))
    prueba("el rol de prepararse del runtime es el de comun (completo_si y precede AL CRUCE, directa o transitivamente)",
           iguales and P3.roles_de_prepararse(otra) == {"previo_prueba", "suelto"} and P3.roles_de_prepararse(otra2) == set(),
           [sorted(P3.roles_de_prepararse(x)) for x in (LIB, otra, otra2)])


def filas_de(sal):
    ruta = sal + "/ensayos.jsonl"
    return [json.loads(l) for l in open(ruta) if l.strip()] if os.path.exists(ruta) else []


def repite_sobre(lib, cal, rel, sal, cond):
    r = subprocess.run([PY, "-I", "-B", RUNTIME + "/repite.py", "--liberacion", lib, "--calibracion", cal, "--comun", COMUN,
                        "--ensayos", sal + "/ensayos.jsonl", "--relevo", rel, "--condiciones", cond],
                       capture_output=True, text=True, timeout=300)
    return r.returncode, r.stdout + r.stderr


def nombradas(filas):
    return {d.get("peticion_id") for f in filas for d in ((f.get("episodio") or {}).get("decisiones") or [])
            + (f.get("decisiones_de_la_marca") or [])}


def peticiones(rel):
    return sorted(x[len("peticion_"):-5] for x in os.listdir(rel) if x.startswith("peticion_") and x.endswith(".json"))


def p14(acta_sha, lib, cal):
    di("\n== 14 · A19: un ensayo cortado no se repite en silencio; un bucle a la vez; la L5 en el análisis; los rechazos sin "
       "texto; la cifra emparejada ==")
    base_c = json.load(open(SECO + "/datos/condiciones_seco_sinteticas.json"))
    c02 = escribe_json(SECO + "/datos/condiciones_a19_C02.json", dict(base_c, condiciones=[
        c for c in base_c["condiciones"] if c["id"] == "C02"]))
    guion = SECO + "/datos/guion_relevo_falso.json"
    # ---- §1 · lo de la revisión (b1_relanzar): se corre C02 entero, se quita la ÚLTIMA fila y se relanza
    r, rel, sal, t = lanza_seco("a19_b1", c02, guion, lib, cal, acta_sha)
    F1 = filas_de(sal)
    quitada = F1[-1]
    with open(sal + "/ensayos.jsonl", "w") as f:
        for x in F1[:-1]:
            f.write(json.dumps(x, ensure_ascii=False) + "\n")
    r2, rel, sal, t = lanza_seco("a19_b1", c02, guion, lib, cal, acta_sha)
    F2 = filas_de(sal)
    corridas = [l for l in r2.stdout.splitlines() if re.match(r"^\S+ \S+ \S+ \S+ \S+\s+→ ", l)]
    ult = F2[-1] if F2 else {}
    prueba("A19 §1 y A20 §1 (revisión 1, b1_relanzar) · relanzar con la fila de C02·%s (un Cross bueno) quitada NO vuelve a "
           "correr ese ensayo: su marca está en «%s» y recibe una fila NORMAL por su registro (Cross, sin código), con aviso; "
           "ninguna petición del relevo queda sin una fila que la nombre" % (quitada["politica"], ult.get("marca_fase")),
           r.returncode == 0 and r2.returncode == 0 and not corridas and len(F2) == 3 and quitada["episodio"]["resultado"] == "Cross"
           and ult.get("etiqueta") == quitada["etiqueta"] and ult.get("cortado_por_la_muerte_del_bucle") is True
           and ult.get("marca_fase") == "cruce_terminado" and ult["episodio"]["resultado"] == "Cross"
           and ult["atribucion"]["atribuible"] is False and ult["atribucion"]["codigo"] is None
           and ult["atribucion"]["puntua"] == "resultado"
           and "ensayo cortado sin fila: %s" % quitada["etiqueta"] in r2.stdout
           and not (set(peticiones(rel)) - nombradas(F2)),
           "rc %s/%s · corridas %s · %s" % (r.returncode, r2.returncode, corridas, [(f["politica"], f.get("marca_fase")) for f in F2]))
    rc, txt = repite_sobre(lib, cal, rel, sal, c02)
    prueba("A19 §1 · repite.py --relevo --condiciones sobre eso: 0 diferencias, 1 ensayo cortado (su fila, la de la regla por la "
           "fase de su marca) y la línea «comprobado» con la huella de ese ensayos.jsonl",
           rc == 0 and "0 diferencias" in txt and "ensayos_cortados 1" in txt
           and "comprobado: --relevo sí · --condiciones sí · ensayos %s" % sha(sal + "/ensayos.jsonl") in txt, txt[-400:])
    r3, rel, sal, t = lanza_seco("a19_b1", c02, guion, lib, cal, acta_sha)
    prueba("A19 §1 · lo que estaba bien sigue bien: relanzar con todo puntuado no corre nada, no avisa y no añade filas",
           r3.returncode == 0 and len(filas_de(sal)) == 3 and "AVISO (A19" not in r3.stdout
           and not [l for l in r3.stdout.splitlines() if re.match(r"^\S+ \S+ \S+ \S+ \S+\s+→ ", l)], r3.stdout[-300:])
    # ---- §1 · una última línea a medias: se aparta, se informa y el ensayo recibe su fila por la marca
    r, rel_m, sal_m, t = lanza_seco("a19_medias", c02, guion, lib, cal, acta_sha)
    crudo = open(sal_m + "/ensayos.jsonl").read().splitlines()
    media = crudo[-1][:len(crudo[-1]) // 2]
    open(sal_m + "/ensayos.jsonl", "w").write("\n".join(crudo[:-1]) + "\n" + media)
    r2, rel_m, sal_m, t = lanza_seco("a19_medias", c02, guion, lib, cal, acta_sha)
    aparte = [x for x in os.listdir(sal_m) if x.startswith("ensayos_linea_a_medias_")]
    Fm = filas_de(sal_m)
    prueba("A19 §1 · la ÚLTIMA línea a medias se aparta tal cual (ensayos_linea_a_medias_*.txt), se informa y no se lee; su "
           "ensayo recibe la fila de la marca y no se vuelve a correr",
           r2.returncode == 0 and len(aparte) == 1 and open(sal_m + "/" + aparte[0]).read() == media
           and "estaba a medias" in r2.stdout and len(Fm) == 3 and Fm[-1].get("cortado_por_la_muerte_del_bucle") is True
           and not [l for l in r2.stdout.splitlines() if re.match(r"^\S+ \S+ \S+ \S+ \S+\s+→ ", l)], r2.stdout[-300:])
    # ---- §1 y §3 · un SIGTERM DE VERDAD con el bucle esperando la primera decisión; y un segundo bucle mientras tanto
    c03 = escribe_json(SECO + "/datos/condiciones_a19_C03.json", dict(base_c, condiciones=[
        c for c in base_c["condiciones"] if c["id"] == "C03"]))
    g_sr = escribe_json(SECO + "/datos/guion_a19_sin_respuesta.json", {"C03|C2|0": "sin_respuesta"})
    rel_t, sal_t = SECO + "/relevo_a19_sigterm", SECO + "/salidas_a19_sigterm"
    os.makedirs(rel_t, exist_ok=True)
    fin = rel_t + "/FIN_relevo_falso"
    rf = subprocess.Popen([PY, "-I", "-B", RUNTIME + "/relevo_falso.py", "--carpeta", rel_t, "--guion", g_sr, "--hasta", fin,
                           "--max-s", "600", "--plantillas", R3 + "/maquinaria/plantillas", "--liberacion", lib,
                           "--calibracion", cal], stdout=open(SECO + "/relevo_falso_a19_sigterm.log", "w"), stderr=subprocess.STDOUT)
    orden = [PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco", "--relevo", rel_t,
             "--salidas", sal_t, "--condiciones", c03, "--liberacion", lib, "--calibracion", cal]
    b1 = subprocess.Popen(orden + ["--tope-relevo-s", "120"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    t0 = time.time()
    while time.time() - t0 < 120 and not (os.path.isdir(rel_t) and any(x.startswith("peticion_R3_C03_C2_") for x in os.listdir(rel_t))):
        time.sleep(0.5)
    time.sleep(1.0)
    marcas = [json.load(open(sal_t + "/marcas/" + x)) for x in sorted(os.listdir(sal_t + "/marcas"))] if os.path.isdir(sal_t + "/marcas") else []
    cerrojo = json.load(open(sal_t + "/BUCLE.lock")) if os.path.exists(sal_t + "/BUCLE.lock") else {}
    segundo = subprocess.run(orden + ["--tope-relevo-s", "4"], capture_output=True, text=True, timeout=300)
    prueba("A19 §3 · con un bucle corriendo, un segundo sobre las mismas salidas se para (código 13) y dice el PID del primero; "
           "el primero tiene el cerrojo con su PID",
           segundo.returncode == 13 and "otro bucle (PID %d" % b1.pid in segundo.stdout and cerrojo.get("pid") == b1.pid,
           "rc %s · %s" % (segundo.returncode, segundo.stdout[-200:]))
    b1.send_signal(15)
    salida_b1 = b1.communicate(timeout=120)[0]
    open(fin, "w").write("fin\n")
    rf.wait(timeout=30)
    prueba("A19 §1 y §3 · un SIGTERM con el bucle esperando la primera decisión de C03·C2: el bucle sale, la limpieza se hace "
           "(cerrojo quitado), no hay fila y la marca dice «antes_de_decidir»",
           b1.returncode != 0 and not os.path.exists(sal_t + "/BUCLE.lock") and not filas_de(sal_t)
           and [(m["politica"], m["fase"]) for m in marcas] == [("C2", "antes_de_decidir")] and "SIGTERM" in salida_b1,
           "rc %s · marcas %s · %s" % (b1.returncode, [(m["politica"], m["fase"]) for m in marcas], salida_b1[-200:]))
    r4, rel_t, sal_t, t = lanza_seco("a19_sigterm", c03, g_sr, lib, cal, acta_sha)
    F4 = filas_de(sal_t)
    prueba("A19 §1 · al relanzar, el ensayo cortado ANTES de la primera decisión recibe su fila I1 (atribuible) y se repite UNA "
           "vez (intento 2, etiqueta _r2); después, C3 y B1",
           r4.returncode == 0 and [(f["politica"], f["intento"], f["atribucion"]["motivo"]) for f in F4]
           == [("C2", 1, "I1"), ("C2", 2, None), ("C3", 1, None), ("B1", 1, None)]
           and F4[0].get("cortado_por_la_muerte_del_bucle") is True and F4[1]["etiqueta"].endswith("_r2")
           and "antes_de_decidir; I1, atribuible: se repite una vez" in r4.stdout,
           "rc %s · %s" % (r4.returncode, [(f["politica"], f["intento"], f["atribucion"]["motivo"]) for f in F4]))
    rc, txt = repite_sobre(lib, cal, rel_t, sal_t, c03)
    sin = sorted(set(peticiones(rel_t)) - nombradas(F4))
    prueba("A19 §1 · repite.py: la petición del intento cortado (pagada, sin decisión) no la nombra ninguna fila: se SEÑALA con "
           "su id, aparte, como de un ensayo cortado; 0 diferencias",
           rc == 0 and "0 diferencias" in txt and len(sin) == 1 and ("AVISO (A19 §1): 1 petición(es)" in txt and sin[0] in txt)
           and "peticiones_sin_fila_de_ensayos_cortados 1" in txt, txt[-400:])
    # ---- §3 · un cerrojo VIEJO (de un proceso muerto) no deja la prueba parada sin decir cómo quitarlo
    sal_v = SECO + "/salidas_a19_viejo"
    os.makedirs(sal_v, exist_ok=True)
    muerto = subprocess.Popen(["/usr/bin/true"])
    muerto.wait()
    escribe_json(sal_v + "/BUCLE.lock", {"pid": muerto.pid, "desde": "antes"})
    ov = orden[:orden.index("--salidas") + 1] + [sal_v] + orden[orden.index("--salidas") + 2:] + ["--tope-relevo-s", "4", "--cierra"]
    rv1 = subprocess.run(ov, capture_output=True, text=True, timeout=300)
    os.remove(sal_v + "/BUCLE.lock")
    rv2 = subprocess.run(ov, capture_output=True, text=True, timeout=300)
    prueba("A19 §3 · un cerrojo viejo (PID muerto): se para (13) y dice que es viejo y la orden exacta para quitarlo; quitado, "
           "arranca (--cierra: 0) y al salir quita su cerrojo",
           rv1.returncode == 13 and "VIEJO" in rv1.stdout and "rm %s/BUCLE.lock" % sal_v in rv1.stdout
           and rv2.returncode == 0 and '"cierra": true' in rv2.stdout and not os.path.exists(sal_v + "/BUCLE.lock"),
           "rc %s/%s · %s" % (rv1.returncode, rv2.returncode, rv1.stdout[-200:]))
    # ---- §1 · las marcas (con la A20): I3 conserva su motivo; lo que no encaja en ninguna rama se para (14) y dice cómo salir
    sal_u = SECO + "/salidas_a19_marcas"
    os.makedirs(sal_u, exist_ok=True)
    fb = dict(conjunto="ronda3", seco=True, gemelo=False, condicion={"id": "Z01"}, politica="C2", orden=0, intento=1)
    m = F13.Marca(sal_u, dict(fb, etiqueta="Z_i3"))
    m.decision({"k": 1, "frontera": 0, "peticion_id": "Z_i3_f0", "accion": "Abort", "relevo": {"estado": "respondida"},
                "error": "transporte_429: TRANSPORTE HTTP 429"})
    lados = []
    fl_i3, av_i3 = F13.cierra_cortados(sal_u, sal_u + "/ensayos.jsonl", CAT)
    lados.append(("A20 §2 · I3 en un cortado tras decidir: su fila I3 (atribuible), sin 14",
                  [(f["atribucion"]["motivo"], f["atribucion"]["codigo"]) for f in fl_i3] == [("I3", "transporte_relevo")]))
    os.remove(m.ruta)
    os.remove(sal_u + "/ensayos.jsonl")
    m = F13.Marca(sal_u, dict(fb, etiqueta="Z_rara"))
    m.d["fase"] = "otra"; m._escribe()
    try:
        F13.cierra_cortados(sal_u, sal_u + "/ensayos.jsonl", CAT); lados.append(("fase desconocida", False))
    except F13.Parar as ex:
        lados.append(("fase desconocida: 14, y dice cómo se sale", ex.codigo == 14 and "Para salir" in str(ex)))
    try:
        F13.Marca(sal_u, dict(fb, etiqueta="Z_rara")); lados.append(("marca pisada", False))
    except F13.Parar as ex:
        lados.append(("una marca no se pisa: 14, y dice cómo se sale", ex.codigo == 14 and "Para salir" in str(ex)))
    os.remove(m.ruta)
    m = F13.Marca(sal_u, dict(fb, etiqueta="Z_bien"))
    m.decision({"k": 1, "frontera": 0, "peticion_id": "Z_bien_f0", "accion": "Target", "relevo": {"estado": "respondida"},
                "error": "forma: decision_esquema: decision_c2.accion"})
    fl, av = F13.cierra_cortados(sal_u, sal_u + "/ensayos.jsonl", CAT)
    lados.append(("una forma mala no es motivo del §5: Abort no atribuible", [f["episodio"]["resultado"] for f in fl] == ["Abort"]
                  and fl[0]["atribucion"]["atribuible"] is False))
    try:
        open(sal_u + "/ensayos.jsonl", "a").write('{"rota": \n{"etiqueta": "Z_x"}\n')
        F13.lee_filas(sal_u + "/ensayos.jsonl"); lados.append(("línea rota en medio", False))
    except F13.Parar as ex:
        lados.append(("una línea rota que no es la última: 14, y dice cómo se sale", ex.codigo == 14 and "Para salir" in str(ex)))
    prueba("A19 §1 y A20 §2 · las marcas: un cortado tras decidir con una llamada I3 conserva su motivo (I3, sin 14); una fase "
           "desconocida, una marca que se pisaría y una línea rota en medio → 14, diciendo cómo se sale; una forma mala no es "
           "motivo del §5 (Abort no atribuible)",
           all(x for _, x in lados), lados)
    # ---- repite.py, por el otro lado: lo que tiene que señalar
    def copia(nombre):
        d_ = SECO + "/a19_repite_" + nombre
        shutil.copytree(sal, d_ + "/salidas")
        shutil.copytree(rel, d_ + "/relevo")
        return d_ + "/relevo", d_ + "/salidas"
    lados = []
    rr, ss = copia("rota")
    open(ss + "/ensayos.jsonl", "a").write('{"etiqueta": "a medi')
    rc, txt = repite_sobre(lib, cal, rr, ss, c02)
    lados.append(("línea rota", rc == 1 and "rota (a medias)" in txt))
    rr, ss = copia("sin_fila")
    lineas = open(ss + "/ensayos.jsonl").read().splitlines()
    open(ss + "/ensayos.jsonl", "w").write("\n".join(lineas[:-1]) + "\n")
    rc, txt = repite_sobre(lib, cal, rr, ss, c02)
    lados.append(("marca sin fila", rc == 1 and "sin fila: un ensayo cortado sin puntuar" in txt))
    rr, ss = copia("tocada")
    ult_ = json.loads(lineas[-1])
    ult_["episodio"]["cruce_iniciado"] = not ult_["episodio"].get("cruce_iniciado")
    open(ss + "/ensayos.jsonl", "w").write("\n".join(lineas[:-1] + [json.dumps(ult_, ensure_ascii=False)]) + "\n")
    rc, txt = repite_sobre(lib, cal, rr, ss, c02)
    lados.append(("fila de cortado que no es la de la regla", rc == 1 and "fila por la regla de los cortados" in txt))
    rr, ss = copia("huerfana")
    escribe_json(rr + "/peticion_R3_C99_C2_000000_f0.json", {"id": "R3_C99_C2_000000_f0"})
    rc, txt = repite_sobre(lib, cal, rr, ss, c02)
    lados.append(("petición sin fila ni ensayo", rc == 1 and "ninguna fila la nombra y su ensayo no tiene fila" in txt))
    prueba("A19 §1 · repite.py señala (diferencia): una línea rota, una marca sin fila, la fila de un cortado que no es la de la "
           "regla y una petición del relevo sin fila ni ensayo", all(x for _, x in lados), lados)
    # ---- §2 · el análisis: la L5 aquí mismo, y --repite obligatorio y de ESTE ensayos.jsonl
    conds = [dict(id="X%02d" % i, orden=["B1", "C2", "C3"]) for i in range(1, 25)]

    def corrida(c3_extra=None, c2_falta=()):
        ens, clas = [], []
        for i, c in enumerate(conds, 1):
            for pol in ("B1", "C2", "C3"):
                if pol == "C2" and c["id"] in c2_falta:
                    continue
                ok_ = pol != "C3" or i <= 16
                if pol == "C3" and c3_extra and c["id"] in c3_extra:
                    for j, (res, cod, cla) in enumerate(c3_extra[c["id"]], 1):
                        ens.append(fila_sint(c["id"], pol, j, res, motivo_codigo=cod))
                        clas.append(dict(condicion=c["id"], politica=pol, clase=cla,
                                         **({"dmin_toda_m": 0.02, "resultado_pila": "reached"} if cla == "éxito seguro" else
                                            {"dmin_toda_m": 0.002, "resultado_pila": "reached"} if cla == "cruza y falla" else {})))
                    continue
                ens.append(fila_sint(c["id"], pol, 1, "Cross" if ok_ else "Abort"))
                clas.append(dict(condicion=c["id"], politica=pol, clase="éxito seguro" if ok_ else "no cruza",
                                 **({"dmin_toda_m": 0.02, "resultado_pila": "reached"} if ok_ else {})))
        return ens, clas

    def da(*a_, **k_):
        try:
            return AN.analiza(*a_, **k_)
        except AN.Para as ex:
            return "PARA: %s" % ex
    lados = []
    e_, c_ = corrida({"X01": [("Cross", None, "éxito seguro"), ("Cross", None, "cruza y falla")]})
    o = da(e_, c_, conds, CAD, CAT)
    lados.append(("segunda fila tras un primero no atribuible → para", isinstance(o, str) and "segunda fila" in o))
    e_, c_ = corrida({"X17": [("Abort", None, "no cruza"), ("Cross", None, "éxito seguro")]})
    o = da(e_, c_, conds, CAD, CAT)
    lados.append(("un Abort y después una fila buena (relanzado) → para", isinstance(o, str) and "segunda fila" in o))
    e_, c_ = corrida({"X17": [("SISTEMA", "no_se_pudo_poner", "sistema"), ("Cross", None, "éxito seguro")]})
    o = da(e_, c_, conds, CAD, CAT)
    lados.append(("I1 y su repetición → se analiza y manda la repetición",
                  isinstance(o, dict) and o["politicas"]["C3"]["manda_la_repeticion"] == 1))
    e_, c_ = corrida()
    o = da(e_, c_, conds, CAD, CAT)
    lados.append(("sin segundas filas → se analiza como antes (C3 pasa con 16 cruces)", isinstance(o, dict) and o["politicas"]["C3"]["pasa"]))
    # A24 §4: cada cifra dos veces. Sin C01 entre las condiciones, la segunda vez sale igual; con C01 (X01 renombrada), sin ella
    o24 = AN.a24_dos_veces(e_, c_, conds, CAD, CAT)
    lados.append(("A24 §4 · sin C01: las mismas cifras", o24["condiciones"] == 24 and o24["cifras"]["politicas"] == o["politicas"]
                  and o24["sin_las_condiciones"] == ["C01"]))
    ren = lambda x: "C01" if x == "X01" else x                                   # noqa: E731
    e1_ = [dict(f, condicion=dict(f["condicion"], id=ren(f["condicion"]["id"]))) for f in e_]
    c1_ = [dict(c, condicion=ren(c["condicion"])) for c in c_]
    k1_ = [dict(c, id=ren(c["id"])) for c in conds]
    o1, o24b = da(e1_, c1_, k1_, CAD, CAT), AN.a24_dos_veces(e1_, c1_, k1_, CAD, CAT)
    a16_, a16b = o1["politicas"]["C3"]["admision_a16"], o24b["cifras"]["politicas"]["C3"]["admision_a16"]
    lados.append(("A24 §4 · con C01: las 24 arriba y las 23 en «a24», la admisión de la A16 incluida",
                  o1["condiciones"] == 24 and o24b["condiciones"] == 23 == o24b["cifras"]["condiciones"]
                  and (a16_["n"], a16_["cruces"]) == (24, 16) and (a16b["n"], a16b["cruces"]) == (23, 15)
                  and o24b["cifras"]["politicas"]["B1"]["n"] == 23))
    prueba("A19 §2 (revisión 2, a1_analisis) · analiza() hace la L5: una segunda fila tras un primer intento NO atribuible se "
           "para; la repetición tras un atribuible y lo de siempre siguen", all(x for _, x in lados), lados)
    sh = sha(sal + "/ensayos.jsonl")
    cab_ = "repite.py · %s\n  ensayos 3\n" % (sal + "/ensayos.jsonl")
    bueno = cab_ + "comprobado: --relevo sí · --condiciones sí · ensayos %s\n0 diferencias\n" % sh
    lados = []
    for nombre_, texto_, espera_ in (
            ("bueno", bueno, True),
            ("con el aviso de 2 peticiones de cortados", bueno.replace(cab_, cab_ + "AVISO (A19 §1): 2 petición(es) del relevo de "
                                                                       "ensayos cortados …\n"), True),
            ("sin la línea «comprobado» (versión anterior)", cab_ + "0 diferencias\n", False),
            ("sin --relevo", bueno.replace("--relevo sí", "--relevo no"), False),
            ("sin --condiciones", bueno.replace("--condiciones sí", "--condiciones no"), False),
            ("de otro ensayos.jsonl", bueno.replace(sh, "0" * 64), False),
            ("con diferencias", cab_ + "comprobado: --relevo sí · --condiciones sí · ensayos %s\n2 DIFERENCIAS:\n  - x\n" % sh,
             False)):
        try:
            info = AN.repite_comprobado(texto_, sal + "/ensayos.jsonl")
            lados.append((nombre_, espera_ and (info["peticiones_de_ensayos_cortados_sin_fila"] == (2 if "2 petición" in texto_ else 0))))
        except AN.Para:
            lados.append((nombre_, not espera_))
    rcli = subprocess.run([PY, "-I", "-B", RUNTIME + "/analiza_r3.py", "analiza", "--ensayos", sal + "/ensayos.jsonl",
                           "--clasificacion", "x", "--sha-clasificacion", "0" * 64, "--condiciones", c02],
                          capture_output=True, text=True, timeout=120)
    lados.append(("la orden sin --repite no arranca", rcli.returncode == 2 and "--repite" in rcli.stderr))
    open(sal_m + "/ensayos_rota.jsonl", "w").write('{"a": 1}\n{"b": ')
    try:
        AN.lee_jsonl(sal_m + "/ensayos_rota.jsonl"); lados.append(("lee_jsonl con una línea rota", False))
    except AN.Para as ex:
        lados.append(("lee_jsonl con una línea rota: para y dice «--cierra»", "--cierra" in str(ex)))
    prueba("A19 §2 · --repite es obligatorio y su salida tiene que decir «0 diferencias», venir de --relevo y --condiciones y ser "
           "de ESTE ensayos.jsonl (por su huella); una línea rota no se lee", all(x for _, x in lados), lados)
    # ---- §4 · la cifra emparejada (no decide): faltan 8 parejas de C2
    e_, c_ = corrida(c2_falta=tuple("X%02d" % i for i in range(1, 9)))
    o = da(e_, c_, conds, CAD, CAT)
    em = o.get("emparejada_a19") if isinstance(o, dict) else {}
    prueba("A19 §4 · la cifra emparejada (no decide): con 8 parejas de C2 sin ensayo, condiciones con ensayo B1 24, C2 16, C3 24; "
           "C3 − C2 sobre las 16 que tienen las dos (ahí C3 8 éxitos y C2 16) = −0,5; el §10 sigue igual (24 frente a 16)",
           em.get("condiciones_con_ensayo") == {"B1": 24, "C2": 16, "C3": 24} and em.get("condiciones_con_C2_y_C3") == 16
           and em.get("exitos_en_esas") == {"C2": 16, "C3": 8} and em.get("delta_C3_menos_C2") == -0.5
           and o["comparaciones"]["C3-C2"]["exito_sobre_todos"]["tabla"] == [[16, 8], [16, 0]], em)
    # ---- §5 · los rechazos sin texto del modelo, en la política (por si el relevo los mandara)
    casos5 = {"forma: decision_esquema: decision_c2.accion: 'Cross right now because the left gap is wide'":
              "forma: decision_esquema: decision_c2.accion",
              "forma: decision_esquema: decision_c2: faltan [], sobran ['zz_clave_del_modelo']": "forma: decision_esquema: decision_c2",
              "forma: no_parseable: un texto cualquiera": "forma: no_parseable", "forma: decision_esquema": "forma: decision_esquema",
              "razonamiento_sin_separar: un motivo": "razonamiento_sin_separar: no se separa",
              "transporte_429: TRANSPORTE HTTP 429": "transporte_429: TRANSPORTE HTTP 429", None: None}
    hechos = {k: P3.error_sin_texto(k) for k in casos5}
    prueba("A19 §5 · la política guarda de un rechazo de forma sólo el código y la ruta del campo (y la clase sigue legible para "
           "la regla y el §10); lo que no es de forma, como estaba",
           hechos == casos5 and all(CAT.clase_de_error(v) == CAT.clase_de_error(k) for k, v in casos5.items() if k), hechos)


def p15(acta_sha, lib, cal):
    di("\n== 15 · A20: el cruce terminado se puntúa por su registro; I3/I4 conservan su motivo; el seco exige su relevo; "
       "los cortados en el informe; repite de una corrida; ceguera del rol y de las excepciones ==")
    sal_r = SECO + "/salidas_a20_registro"
    os.makedirs(sal_r + "/travesias/registros", exist_ok=True)
    fb = dict(conjunto="ronda3", condicion={"id": "Z02"}, politica="B1", orden=0, intento=1)

    def cortado(etiqueta, seco, gemelo, contenido, viva=False, estado="SUCCEEDED", toca=None, sin_reg=False, decisiones=()):
        """Una marca en «cruce_terminado» con su registro (o sin él) → la fila que le da cierra_cortados."""
        n_ = "reg_%s.json" % etiqueta
        ruta_ = sal_r + "/travesias/registros/" + n_
        open(ruta_, "w").write(contenido)
        m_ = F13.Marca(sal_r, dict(fb, etiqueta=etiqueta, seco=seco, gemelo=gemelo))
        for d_ in decisiones:
            m_.decision(d_)
        m_.cruce()
        m_.terminado({"estado": estado}, dict(registro=None if sin_reg else dict(nombre=n_, sha256=sha(ruta_)), viva=viva))
        if toca == "borra":
            os.remove(ruta_)
        elif toca == "cambia":
            open(ruta_, "a").write(" ")
        fl_, _ = F13.cierra_cortados(sal_r, sal_r + "/ensayos.jsonl", CAT)
        f_ = [x for x in fl_ if x["etiqueta"] == etiqueta][0]
        return (f_["episodio"]["resultado"], f_["episodio"].get("motivo_codigo"), f_["atribucion"]["atribuible"],
                f_["atribucion"]["puntua"], (f_["episodio"].get("cruce") or {}).get("registro_sha256") is not None)
    juguete = json.dumps({"arm": "T", "juguete": True})
    env = {"G1_DOOR_ENGAGE": "0", "OTRA_COSA": "1"}
    bueno = json.dumps({"arm": "Zg_bueno", "env_g1": env, "git": {"sha": "d880bab"}})
    viejo_h = F13.HUELLA_PILA
    F13.HUELLA_PILA = hashlib.sha256(json.dumps(env, sort_keys=True).encode()).hexdigest()[:12]   # sólo aquí: un registro que pasa
    try:
        casos = [
            ("seco: registro que está y casa → fila normal (Cross, sin código, por su resultado)",
             cortado("Zs_bueno", True, False, juguete), ("Cross", None, False, "resultado", True)),
            ("seco: registro borrado → cruce fallido (sin_registro)",
             cortado("Zs_borrado", True, False, juguete, toca="borra"), ("Cross", "sin_registro", False, "cruce_fallido", True)),
            ("seco: registro cambiado (otra huella) → cruce fallido (registro_ilegible)",
             cortado("Zs_cambiado", True, False, juguete, toca="cambia"), ("Cross", "registro_ilegible", False, "cruce_fallido", True)),
            ("la travesía seguía viva → cruce fallido (travesia_viva)",
             cortado("Zs_viva", True, False, juguete, viva=True), ("Cross", "travesia_viva", False, "cruce_fallido", True)),
            ("la planta la dejó SIGUE_VIVA → cruce fallido",
             cortado("Zs_sigue", True, False, juguete, estado="SIGUE_VIVA"), ("Cross", "travesia_viva", False, "cruce_fallido", True)),
            ("sin registro apuntado → cruce fallido (sin_registro)",
             cortado("Zs_sinreg", True, False, juguete, sin_reg=True), ("Cross", "sin_registro", False, "cruce_fallido", False)),
            ("de verdad (o con el gemelo): registro bueno → fila normal",
             cortado("Zg_bueno", False, False, bueno), ("Cross", None, False, "resultado", True)),
            ("de verdad: registro de otra etiqueta → I2, como cualquier cruce",
             cortado("Zg_otra", False, False, bueno), ("SISTEMA", "registro_otra_etiqueta", True, None, True)),
            ("con el gemelo: registro ilegible → cruce fallido",
             cortado("Zg_roto", True, True, "{no es json"), ("Cross", "registro_ilegible", False, "cruce_fallido", True)),
        ]
    finally:
        F13.HUELLA_PILA = viejo_h
    for nombre_, got_, esperado_ in casos:
        prueba("A20 §1 · un cruce terminado y cortado se juzga por su registro · %s" % nombre_, got_ == esperado_, got_)
    # A20 §1 en el bucle: cada Cross deja su marca en «cruce_terminado» con la huella de su registro ANTES de comprobar el cruce
    sal_p = SECO + "/salidas_principal"
    fp = filas_de(sal_p)
    cruces = [f for f in fp if f["episodio"].get("resultado") == "Cross" and f["episodio"].get("cruce_iniciado")
              and not f["episodio"].get("motivo_codigo")]
    mks = [json.load(open(sal_p + "/marcas/%s.json" % f["etiqueta"])) for f in cruces]
    prueba("A20 §1 · en el ensayo en seco principal, la marca de cada cruce (%d) acaba en «cruce_terminado» con el nombre y la "
           "huella de su registro, que está y casa" % len(cruces),
           cruces and all(m_["fase"] == "cruce_terminado" and (m_.get("registro") or {}).get("sha256") == sha(
               sal_p + "/travesias/registros/" + m_["registro"]["nombre"]) for m_ in mks),
           [(m_["etiqueta"], m_["fase"]) for m_ in mks if m_["fase"] != "cruce_terminado"][:3])
    ens = inspect.getsource(F13.ensayo)
    prueba("A20 §1 · ensayo(): «marca.terminado» va ANTES de comprobar el cruce",
           0 < ens.index("marca.terminado(") < ens.index("comprueba_cruce(sim, reg)"), "orden en ensayo()")
    # A20 §2: I3 e I4 conservan su motivo; lo demás, como en la A19
    lados = []
    for nombre_, decs_, esperado_ in (
            ("I3 (transporte_http_5xx)", [{"relevo_estado": "respondida", "error_clase": "transporte_http_5xx"}],
             ("Abort", "transporte_relevo", True, "I3")),
            ("I4 caído", [{"relevo_estado": "caido", "error_clase": None}], ("Abort", "relevo_caido", True, "I4")),
            ("I4 relevo_parado", [{"relevo_estado": "respondida", "error_clase": "relevo_parado"}],
             ("Abort", "relevo_parado", True, "I4")),
            ("una forma mala (no es del §5)", [{"relevo_estado": "respondida", "error_clase": "forma"}],
             ("Abort", "excepcion_tras_decidir", False, None)),
            ("un tope del relevo (no es del §5)", [{"relevo_estado": "tope", "error_clase": None}],
             ("Abort", "excepcion_tras_decidir", False, None))):
        rg = CAT.corte("tras_la_primera_decision", decs_)
        a_ = CAT.clasifica_ensayo(dict(rg, decisiones=[]))
        lados.append((nombre_, (rg["resultado"], rg["motivo_codigo"], a_["atribuible"], a_["motivo"]) == esperado_))
    lados.append(("una fase que no existe → None (el bucle para con 14)", CAT.corte("otra", []) is None))
    lados.append(("cruce_terminado con un código que no es del registro → None", CAT.corte("cruce_terminado", [], "forma") is None))
    prueba("A20 §2 y §3 · comun/atribucion.corte: I3 e I4 conservan su motivo con la misma lectura que clasifica_ensayo; una "
           "forma mala o un tope, Abort no atribuible; lo que no encaja, None", all(x for _, x in lados), lados)
    # A20 §2 en el bucle: la marca de la revisión (R2) → --cierra sin 14, la fila I3; el relanzamiento la repite una vez
    base_c = json.load(open(SECO + "/datos/condiciones_seco_sinteticas.json"))
    c02 = SECO + "/datos/condiciones_a19_C02.json"
    guion = SECO + "/datos/guion_relevo_falso.json"
    r, rel, sal, t = lanza_seco("a20_i3", c02, guion, lib, cal, acta_sha)
    c02c = [c for c in base_c["condiciones"] if c["id"] == "C02"][0]
    m3 = {"conjunto": "ronda3", "seco": True, "gemelo": False, "condicion": c02c, "politica": "C2", "orden": 2, "intento": 1,
          "etiqueta": "R3_C02_C2_000001", "fase": "tras_la_primera_decision", "t_marca": "2026-12-07 00:00:00 CET",
          "decisiones": [{"k": 1, "frontera": 0, "peticion_id": "R3_C02_C2_000001_f0", "accion": "Abort",
                          "relevo_estado": "respondida", "error_clase": "transporte_http_5xx"}]}
    lineas = open(sal + "/ensayos.jsonl").read().splitlines()
    open(sal + "/ensayos.jsonl", "w").write("\n".join(l for l in lineas if '"politica": "C2"' not in l) + "\n")
    escribe_json(sal + "/marcas/R3_C02_C2_000001.json", m3)
    for x in os.listdir(sal + "/marcas"):                         # la marca de la C2 de verdad, fuera: queda la de la revisión
        mm = json.load(open(sal + "/marcas/" + x))
        if mm["politica"] == "C2" and mm["etiqueta"] != "R3_C02_C2_000001":
            os.remove(sal + "/marcas/" + x)
    rr_ = subprocess.run([PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco",
                          "--relevo", rel, "--salidas", sal, "--condiciones", c02, "--liberacion", lib, "--calibracion", cal,
                          "--tope-relevo-s", "4", "--cierra"], capture_output=True, text=True, timeout=300)
    r2, rel, sal, t = lanza_seco("a20_i3", c02, guion, lib, cal, acta_sha)
    F = filas_de(sal)
    c2s = [(f["intento"], f["atribucion"].get("motivo"), f.get("marca_fase")) for f in F if f["politica"] == "C2"]
    prueba("A20 §2 (revisión 2, R2) · la marca de la revisión (tras decidir, con un transporte_http_5xx): --cierra no para (0) y "
           "le da su fila I3; el relanzamiento repite la pareja UNA vez",
           rr_.returncode == 0 and r2.returncode == 0 and c2s == [(1, "I3", "tras_la_primera_decision"), (2, None, None)],
           "rc %s/%s · %s · %s" % (rr_.returncode, r2.returncode, c2s, rr_.stdout[-200:]))
    # A20 §5: el seco exige su propia carpeta del relevo
    base_o = [PY, "-I", "-B", D + "/fase13c_g1sim.py", "--conjunto", "ronda3", "--acta-sha", acta_sha, "--seco", "--salidas",
              SECO + "/salidas_a20_sin_relevo", "--condiciones", c02, "--liberacion", lib, "--calibracion", cal]
    contrato = os.path.expanduser(F13.RELEVO_CONTRATO)
    existia = os.path.exists(os.path.dirname(contrato))
    ra = subprocess.run(base_o, capture_output=True, text=True, timeout=120)
    rb = subprocess.run(base_o + ["--relevo", contrato], capture_output=True, text=True, timeout=120)
    rc_g = subprocess.run(base_o + ["--relevo", contrato, "--gemelo"], capture_output=True, text=True, timeout=120)
    prueba("A20 §5 (revisión 2, hallazgo 1) · --seco sin --relevo se niega (2); con la carpeta del relevo de la prueba, también "
           "(con y sin --gemelo); y no crea nada",
           ra.returncode == 2 and "exige --relevo" in ra.stdout and rb.returncode == 2 and "no usa la carpeta del relevo de la prueba"
           in rb.stdout and rc_g.returncode == 2 and os.path.exists(os.path.dirname(contrato)) == existia
           and not os.path.exists(SECO + "/salidas_a20_sin_relevo/BUCLE.lock"),
           "rc %s/%s/%s · %s" % (ra.returncode, rb.returncode, rc_g.returncode, ra.stdout[-120:]))
    rok, _, _, _ = lanza_seco("a20_con_relevo", c02, guion, lib, cal, acta_sha)
    prueba("A20 §5 · y con su propia carpeta del relevo, el seco corre como siempre (0)", rok.returncode == 0, rok.stdout[-200:])
    # A20 §4: los cortados en el informe (no decide); y repite de UNA corrida
    conds = [dict(id="X%02d" % i, orden=["B1", "C2", "C3"]) for i in range(1, 25)]
    ens_, clas_ = [], []
    for i, c in enumerate(conds, 1):
        for pol in ("B1", "C2", "C3"):
            f_ = fila_sint(c["id"], pol, 1, "Cross" if (pol != "C3" or i <= 16) else "Abort")
            clas_.append(dict(condicion=c["id"], politica=pol, clase="éxito seguro" if (pol != "C3" or i <= 16) else "no cruza",
                              **({"dmin_toda_m": 0.02, "resultado_pila": "reached"} if (pol != "C3" or i <= 16) else {})))
            if (pol, i) in (("B1", 3), ("C2", 4)):
                f_["cortado_por_la_muerte_del_bucle"], f_["marca_fase"] = True, "cruce_terminado"
            ens_.append(f_)
    f_ = fila_sint("X20", "C3", 1, "Abort", motivo_codigo="excepcion_tras_decidir")
    f_["cortado_por_la_muerte_del_bucle"], f_["marca_fase"] = True, "tras_la_primera_decision"
    k_ = next(j for j, e in enumerate(ens_) if e["condicion"]["id"] == "X20" and e["politica"] == "C3")
    ens_[k_] = f_
    o = AN.analiza(ens_, clas_, conds, CAD, CAT)
    co = o.get("cortados_a20", {}).get("por_politica", {})
    prueba("A20 §4 · el informe cuenta los cortados por política y cómo se puntuó cada uno (no decide: C3 pasa igual)",
           co.get("B1") == {"ensayos_cortados": 1, "como": {"cruce_terminado → por su registro": 1}}
           and co.get("C2") == {"ensayos_cortados": 1, "como": {"cruce_terminado → por su registro": 1}}
           and co.get("C3") == {"ensayos_cortados": 1, "como": {"tras_la_primera_decision → Abort": 1}}
           and o["politicas"]["C3"]["pasa"] is True and o["politicas"]["C3"]["cortados_a20"] == co["C3"], co)
    sh_ = sha(sal + "/ensayos.jsonl")
    una = "repite.py · %s\n  x 1\ncomprobado: --relevo sí · --condiciones sí · ensayos %s\n0 diferencias\n" % (sal, sh_)
    mala = "repite.py · %s\n  x 1\ncomprobado: --relevo sí · --condiciones sí · ensayos %s\n2 DIFERENCIAS:\n  - a\n  - b\n" % (sal, sh_)
    lados = []
    for nombre_, texto_, pasa_ in (("una corrida buena", una, True), ("buena y después mala", una + mala, False),
                                   ("mala y después buena", mala + una, False), ("dos buenas", una + una, False),
                                   ("una mala", mala, False), ("buena con una línea de más al final", una + "otra cosa\n", False)):
        try:
            AN.repite_comprobado(texto_, sal + "/ensayos.jsonl")
            lados.append((nombre_, pasa_))
        except AN.Para:
            lados.append((nombre_, not pasa_))
    prueba("revisión 2, hallazgo 4 · analiza sólo acepta la salida de UNA corrida de repite.py que acabe en «0 diferencias»",
           all(x for _, x in lados), lados)
    # Ceguera (revisión 2, hallazgo 6): un rol de fuera de la v2, un código; las excepciones, sólo su tipo
    texto_rol = "a long free text role MODELTEXT " * 20
    roles_v2 = [r_["nombre"] for r_ in LIB["roles"]]
    d_fuera = {"rol": texto_rol, "participante": "navigation", "modo": "act", "objetivo": None, "motivo": "x"}
    m_, h_ = P3.enmascara_rol(d_fuera, LIB)
    d_v2 = dict(d_fuera, rol=roles_v2[0])
    lados = [("un rol de fuera → el código y la huella", m_["rol"] == P3.ROL_FUERA and h_ == hashlib.sha256(texto_rol.encode()).hexdigest()),
             ("un rol de la v2 → tal cual", P3.enmascara_rol(d_v2, LIB) == (d_v2, None)),
             ("rol null y C2 → tal cual", P3.enmascara_rol(dict(d_fuera, rol=None), LIB)[1] is None
              and P3.enmascara_rol({"accion": "Cross", "objetivo": None, "motivo": "x"}, LIB)
              == ({"accion": "Cross", "objetivo": None, "motivo": "x"}, None))]

    class RelevoTexto:
        tope_s = 4.0

        def pregunta(self, pet):
            return ({"id": pet["id"], "decision": dict(d_fuera), "llamada": {"estado": "OK"}, "error": None},
                    dict(peticion_id=pet["id"], estado="respondida", peticion_sha256="0" * 64, respuesta_sha256="1" * 64,
                         espera_s=0.1, tope_s=4.0, detalle=None))
    CMr = P3.Comun(COMUN)
    pol = P3.PoliticaC3Episodio(relevo=RelevoTexto(), condicion="Z03", etiqueta="Z03_C3", comun=CMr, liberacion=LIB,
                                calibracion=json.load(open(cal)), dominio=DOM)
    e_ = ctx_ = None
    pose_sin_guarda = None
    for c in base_c["condiciones"]:
        xyz_ = MARCO.de_puerta(c["d"], c["l"], c["th"])
        e_c = F13.PlantaNav(**planta(M_G1, lambda xyz_=xyz_: (*xyz_, 0.0, 0.0))).espera_instante()
        if pose_sin_guarda is None and not SU.guardas(e_c, CFG):
            pose_sin_guarda = xyz_
        if e_ is None and CMr.base(0, *P3.lecturas_canales(e_c), LIB, json.load(open(cal)))["candidatos"]:
            e_, ctx_ = e_c, SU.contexto(e_c, M_G1, CFG, RANGO)
    dd = pol.decide(e_, ctx_)
    volcado = json.dumps(dd, ensure_ascii=False, default=str)
    lados.append(("en la política: la decisión guardada lleva el código, la huella aparte, y nada del texto (ni en el motivo ni "
                  "en la frase de la puerta)", dd["decision"]["rol"] == P3.ROL_FUERA and dd.get("rol_fuera_sha256") == h_
                  and "MODELTEXT" not in volcado and dd["accion"] == "Abort"))

    class Explota:
        def puerta(self, *a_):
            raise KeyError("texto del modelo MODELTEXT")

        def base(self, *a_):
            return CMr.base(*a_)
    pol2 = P3.PoliticaC3Episodio(relevo=RelevoTexto(), condicion="Z03", etiqueta="Z03_C3b", comun=Explota(), liberacion=LIB,
                                 calibracion=json.load(open(cal)), dominio=DOM)
    dd2 = pol2.decide(e_, ctx_)
    lados.append(("error_puerta: sólo el tipo de la excepción", dd2.get("regla") == "error_puerta"
                  and dd2.get("fallo_politica") == "KeyError" and "MODELTEXT" not in json.dumps(dd2, ensure_ascii=False, default=str)))

    class PolExplota:
        nombre = "C3"

        def decide(self, e, ctx):
            raise ValueError("texto del modelo MODELTEXT")
    reg_x = SU.episodio(PolExplota(), F13.PlantaNav(**planta(M_G1, lambda: (*pose_sin_guarda, 0.0, 0.0))), M_G1, CFG, RANGO)
    lados.append(("fallo_politica en el supervisor: sólo el tipo", reg_x.get("fallo_politica") == "ValueError"
                  and "MODELTEXT" not in json.dumps(reg_x, ensure_ascii=False, default=str)))
    prueba("revisión 2, hallazgo 6 (ceguera, §1) · un rol de fuera de la v2 se guarda como código (con su huella aparte) y las "
           "excepciones de error_puerta y fallo_politica, sólo con su tipo: nada de ese texto en la decisión, el motivo ni la "
           "frase de la puerta", all(x for _, x in lados), lados)


def p16(acta_sha, lib, cal, sal_principal):
    di("\n== 16 · ENMIENDA A24 §3: una sola regla de actas para el bucle, repite.py y analiza_r3.py ==")
    _, _, cond, guion = datos_seco()
    mala = SECO + "/salidas_a24mal"
    shutil.copytree(sal_principal, mala)
    escribe_json(mala + "/cabecera_000001.json", {"acta": {"fichero": AR.NOMBRE, "sha256": "f" * 64}})
    n_antes = len(filas_de(mala))
    r, rel, sal, _ = lanza_seco("a24mal", cond, guion, lib, cal, acta_sha)
    prueba("el bucle, con una cabecera de otra acta que no es la declarada en la A24: PARA con código 15 antes de leer ni escribir "
           "ninguna fila (ni el cerrojo queda)", r.returncode == 15 and "A24 §3" in r.stdout and len(filas_de(mala)) == n_antes
           and not os.path.exists(mala + "/BUCLE.lock"), r.stdout.strip()[-240:])
    rc, txt = repite_sobre(lib, cal, SECO + "/relevo_principal", mala, cond)
    rc0, txt0 = repite_sobre(lib, cal, SECO + "/relevo_principal", sal_principal, cond)
    prueba("repite.py: la misma mezcla es una diferencia (A24 §3); en la carpeta de siempre (una sola acta), no",
           rc == 1 and "actas de las cabeceras (A24 §3)" in txt and "A24" not in txt0,
           [l[:160] for l in txt.splitlines() if "A24" in l][:2])
    base = [PY, "-I", "-B", RUNTIME + "/analiza_r3.py", "analiza", "--clasificacion", "x", "--sha-clasificacion", "0" * 64,
            "--condiciones", cond, "--repite", "x"]
    ra = subprocess.run(base + ["--ensayos", mala + "/ensayos.jsonl"], capture_output=True, text=True, timeout=120)
    rb = subprocess.run(base + ["--ensayos", sal_principal + "/ensayos.jsonl"], capture_output=True, text=True, timeout=120)
    prueba("analiza_r3.py: con la misma mezcla no se analiza (lo primero que mira); sin ella sigue hasta lo siguiente, la "
           "clasificación que no existe", ra.returncode == 2 and "actas de las cabeceras (A24 §3)" in ra.stdout
           and rb.returncode != 0 and "A24" not in rb.stdout + rb.stderr and "No such file" in rb.stderr,
           (ra.stdout.strip()[-200:], (rb.stdout + rb.stderr).strip()[-120:]))


def main():
    t0 = time.time()
    if os.path.isdir(SECO):
        assert os.path.realpath(SECO).startswith(os.path.realpath(P) + "/"), SECO
        shutil.rmtree(SECO)
    os.makedirs(SECO)
    acta = D + "/" + AR.NOMBRE
    acta_sha = sha(acta)
    di("PRUEBAS DEL RUNTIME DE LA RONDA 3 · %s" % time.strftime("%Y-%m-%d %H:%M:%S %Z"))
    di("guion %s (sha256 %s)" % (os.path.abspath(__file__), sha(os.path.abspath(__file__))))
    import numpy as np
    di("python %s %s · numpy %s · sin PIL: %s" % (PY, sys.version.split()[0], np.__version__, LECTOR.startswith("sin PIL")))
    di("despliegue %s · acta %s sha256 %s" % (D, AR.NOMBRE, acta_sha))
    di("comun/: el REAL, la copia de %s en %s (árbol %s, la del acta) · base.py %s… · puerta.py %s…" % (
        COMUN_ORIGEN, COMUN, AR.arbol(COMUN)["sha256"], sha(COMUN + "/base.py")[:16], sha(COMUN + "/puerta.py")[:16]))
    di("relevo_falso.py %s… · repite.py %s…" % (sha(RUNTIME + "/relevo_falso.py")[:16], sha(RUNTIME + "/repite.py")[:16]))
    E = p1()
    p2(E)
    p3()
    p4()
    p5()
    lib, cal, rel, sal = p6(acta_sha)
    p7(acta_sha, lib, cal)
    p7b(acta_sha, lib, cal)
    p7c(acta_sha, lib, cal)
    p8(acta_sha, lib, cal)
    p9(lib, cal, rel, sal)
    p10(acta_sha, lib, cal)
    p11()
    p12()
    p13(acta_sha, lib, cal)
    p14(acta_sha, lib, cal)
    p15(acta_sha, lib, cal)
    p16(acta_sha, lib, cal, sal)
    n_ok = sum(ok for _, ok in RES)
    di("\nRESUMEN: %d de %d pruebas pasan · %.0f s" % (n_ok, len(RES), time.time() - t0))
    for n, ok in RES:
        if not ok:
            di("  NO PASA: " + n)
    if n_ok == len(RES):                                             # el manifiesto, sólo con todo en verde
        ruta, texto = AR.manifiesto(D)
        di("\nMANIFIESTO de despliegue_r3/ (%s, sha256 %s):" % (ruta, sha(ruta)))
        for l in texto.splitlines():
            di("   " + l)
    else:
        di("\nsin MANIFIESTO: alguna prueba no pasa")
    open(P + "/RESULTADO.txt", "w", encoding="utf-8").write("\n".join(OUT) + "\n")
    return 0 if n_ok == len(RES) else 1


if __name__ == "__main__":
    sys.exit(main())
