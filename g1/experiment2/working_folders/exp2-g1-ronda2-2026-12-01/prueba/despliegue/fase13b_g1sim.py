#!/usr/bin/env python3
"""RONDA 2, parte C (PRUEBA_RONDA2.md): la prueba NUEVA en el G1 SIMULADO, con 8 políticas (B1, C2, C2.5, C3, C2-A, C2.5-A, C2-A2 y
C2.5-A2) sobre las 24 condiciones de condiciones_ronda2.json · 2-dic-2026. Es fase13_g1sim.py v3 (sha256 98134c96…573c) con las políticas,
sus huellas, tipos y rangos de PRUEBA_RONDA2.md 1, las huellas de DISENO_RONDA2.md, CORRECCIONES_RONDA2.md y PRUEBA_RONDA2.md, el
conjunto «ronda2» y la etiqueta R2_…; todo lo demás, la v3. Corre en gpuedge en ~/exp2_g1_ronda2_prueba:
    $PY -I -B fase13b_g1sim.py --conjunto ronda2 [--seco]
v2, tras la revisión en contra (ADENDA_PRUEBA_R2.md 1): un tope total de 5 fallos del sistema, contando los de antes, que se mira al
arrancar y tras cada ensayo (código 5: se pregunta), y la huella de la adenda. La v1 es fase13b_g1sim_v1.py (694bb7f9…43ed).
Lo que sigue es el docstring de la v3 de la fase 13, sin tocar:

Evaluación final (fase 13 del protocolo del 24-nov) en el G1 SIMULADO: LAS CINCO JUNTAS · 1-dic-2026 · v2, tras la revisión.

v3, tras la recomprobación (ADENDA_FASE13_2.md 1: la regla de las cortadas, en origen). B1, C2 y C2.5 (las de la fase 10) y C2-A y
C2.5-A (congeladas en la fase 12), intercaladas en la MISMA sesión sobre las 24
condiciones formales, con el orden sorteado de condiciones_fase13v2.json (decisión de Adrián: «Las cinco juntas»). C3 no se repite y
C3-A no se corre: salió FALLIDA y cuenta como «no cruza». Es fase10_g1sim.py (sha256 97643b65…de34) con esas cinco políticas, el
rango de cada una y la comprobación de cada cruce de fase11_g1sim.py, ampliada como dice ADENDA_FASE13.md 6 y 7 (la huella de la
configuración de la pila; una travesía cortada a los 150 s sin registro no se repite). Mandan ADENDA_FASE13_2.md y ADENDA_FASE13.md
sobre DISENO_FASE13.md; los tres están fijados ANTES de correr y aquí sólo se ejecuta. Corre en gpuedge, con el Python del
entorno de la fase 8 (numpy, PIL, sklearn y joblib juntos), en una carpeta propia (~/exp2_g1_fase13). No cambia ni una línea del
supervisor congelado (rt/supervisor.episodio) ni de las políticas: las carga con rt/carga, comprobando antes su huella (la de rt/acta.py
para C2 y C2.5; la fijada aquí para C2-A y C2.5-A), y les pregunta. De cada política sólo sale a los ficheros lo que ya sacaba el
supervisor: acción, posición objetivo, motivo corto, y los votos por llamada de C2 y C2-A o la p de C2.5 y C2.5-A.

Lo que toca el simulador va por los dos guiones revisados (g1/humo_gemelo.py y g1/humo_travesia.sh), con el Python del sistema:
  · poner el robot: «humo_gemelo.py pon --via gz»; leer la pose: su clase Puente (último /odom);
  · cruzar: «HUMO_ENGAGE=0 humo_travesia.sh ETIQUETA 150» (la navegación del G1 con la rutina de puerta apagada, I188–I189);
  · qué pasó: «humo_gemelo.py resumen --arm ETIQUETA» (el registro de ESA travesía, no el más nuevo).
La distancia del cuerpo a las paredes (éxito seguro o no) se mide DESPUÉS, en el Mac, con dist_marco.py sobre los registros.

    PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
    $PY -I -B fase13_g1sim.py --conjunto fase13v2 [--seco]     # --seco: sin simulador, con un gemelo de juguete (prueba de fontanería)
Se puede relanzar: salta los ensayos que ya estén en salidas/<conjunto>/ensayos.jsonl.
"""
import argparse
import hashlib
import json
import math
import os
import signal
import subprocess
import sys
import time

sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__))
RT = os.path.join(AQUI, "ses", "runtime")
G1 = os.path.join(AQUI, "g1")
sys.path.insert(0, RT)
sys.path.insert(0, G1)
from rt import acta as AC, carga as CA, config as CF, geometria as G, politicas as PO, supervisor as SU   # noqa: E402
import marco_g1 as MG                                                                                    # noqa: E402
from planta_g1_gemelo import PlantaG1Gemelo                                                              # noqa: E402

POLITICAS = ("B1", "C2", "C2.5", "C3", "C2-A", "C2.5-A", "C2-A2", "C2.5-A2")          # PRUEBA_RONDA2.md 1 (C3-A y C3-A2: por regla)
POL = {"B1": [], "C2": [os.path.join(AQUI, "politicas", "politica_consenso_C2.json")],
       "C2.5": [os.path.join(AQUI, "politicas", "c25_congelado.joblib")],
       "C3": [os.path.join(AQUI, "politicas", "politica_consenso_C3.json")],
       "C2-A": [os.path.join(AQUI, "politicas", "politica_consenso_C2A.json")],
       "C2.5-A": [os.path.join(AQUI, "politicas", "c25A_completo.joblib")],
       "C2-A2": [os.path.join(AQUI, "politicas", "politica_consenso_C2A2.json")],
       "C2.5-A2": [os.path.join(AQUI, "politicas", "c25A2_completo.joblib")]}
SHA_POL = {"C2": AC.POLITICAS_LLM_EVAL["C2"], "C2.5": AC.C25_V2_SHA, "C3": AC.POLITICAS_LLM_EVAL["C3"],   # las de la fase 10, del acta
           "C2-A": "67cc5ed917bdcbc00397c99fc8c3b64db851c6e46d962fb2fe8d5edd5ab70244",
           "C2.5-A": "d5389851b00d5b794cec164cede314c8afb433a9c6c6b9ff25a0f0d085d4a4da",
           "C2-A2": "11cf29e7fd4533d8c003819b1ad70f8db0649ec5723569972ac56a5e380b0321",
           "C2.5-A2": "0af92febc326c050eac4e834a72663b8133e52fb2204599c4312a48ab5037cea"}
TIPO = {"B1": "B1", "C2": "C2", "C2.5": "C2.5", "C3": "C3", "C2-A": "C2", "C2.5-A": "C2.5", "C2-A2": "C2", "C2.5-A2": "C2.5"}
SHA_CODIGO = {os.path.join("ses", "c25", "rec_c25.py"): "e16897375e77c999c8980f1c6c1cbd38b74ad1d9b211d5c2c7f27a1c1617c6b6",
              os.path.join("ses", "c25", "c25_modelo.py"): "edcf506f8a2cd28e68dc8c3db0bbe25943abb5dca12ef68532b64af2266690db"}
RANGO_D2A = (os.path.join(AQUI, "rango", "rango_D2A_p99.json"), AC.RANGO_D2A_PROPUESTO["sha256"])      # el de la fase 10
RANGO_UNION = (os.path.join(AQUI, "rango", "rango_union.json"), "5b48885fd731d3bc8bd33c0c4d8b7092293b65143dd25c1a1a5e27a35e34bd86")
RANGO_DE = {"B1": RANGO_D2A, "C2": RANGO_D2A, "C2.5": RANGO_D2A, "C3": RANGO_D2A, "C2-A": RANGO_UNION, "C2.5-A": RANGO_UNION,
            "C2-A2": RANGO_UNION, "C2.5-A2": RANGO_UNION}   # PRUEBA_RONDA2.md 1
HUELLA_PILA = "e035316e7071"          # env_g1 sin G1_ARM de las 69 travesías de la fase 10 (ADENDA_FASE13.md 6)
NAV = os.path.join(AQUI, "mapa", "rbk_2026_09_17_16_23_20.yaml")
CFG = os.path.join(RT, "config_runtime_p99_D2A.json")
MEMO = os.path.join(RT, "memo_holguras_nav.json")
MARCO_JSON, MARCO_SHA = os.path.join(G1, "marco_gemelo.json"), "4f250811690040d4a1c82ed76e8d8f69cdaaaf2e40d557ea6ce22f99c2872e89"
DISENO_SHA = "cf47aa0711019bba6e8601f97fd0e1b5ffaef8f1dde3801148496d95c6f097be"        # DISENO_RONDA2.md
CORRECCIONES_SHA = "926fce2c8dc8c7fd929487a113441ffe299dcf4f5932009c09e40dcb65b02ecc"  # CORRECCIONES_RONDA2.md
PRUEBA_SHA = "b5c90af1147fee365e2078342e7a068d70d3c3ccecd31e1a6492b2e3ec162239"        # PRUEBA_RONDA2.md
ADENDA_SHA = "de336b6ab93184a79dd13ddf898c89570092ff339494ee432461574bccff7273"        # ADENDA_PRUEBA_R2.md
MAX_SISTEMA = 5                       # más de 5 fallos del sistema en total: se para y se pregunta (ADENDA_PRUEBA_R2.md 1)
COND_SHA = {"ronda2": "2aae165053af9efaeefd1b1db3bd455fe66ffb20c71c810eecce10cf1f85121a"}   # condiciones_ronda2_orden.json
COV = dict(cov_xx=0.00005, cov_xy=0.0, cov_yy=0.00005, cov_yawyaw=math.radians(0.5) ** 2)   # σpos 0,01 m y σθ 0,5° (Adrián, 30-nov)
PY_SIS = "/usr/bin/python3"
DS = os.path.expanduser("~/Documents/g1_pila_parada/dataset")
TOPE_TRAVESIA_S = 150                 # el corte de humo_travesia.sh (Ctrl+C); la planta espera algo más para que corte él primero
TOPE_PLANTA_S = 190


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def ultima_json(texto):
    for l in reversed(texto.strip().splitlines()):
        l = l.strip()
        if l.startswith("{"):
            return json.loads(l)
    raise ValueError("sin JSON en la salida")


class PlantaNav(PlantaG1Gemelo):
    """La opción (i) de la planta con el «Cross» que decidió Renxi: la navegación del G1 con la rutina de puerta apagada."""
    opcion = "i-sin-rutina"
    modo_cross = "navegacion_sin_rutina"


# ------------------------------------------------------------------------------------------------ funciones del simulador
class Simulador:
    def __init__(self, sal_trav, marco):
        self.sal_trav, self.marco = sal_trav, marco
        self.ultima = None                   # la travesía de ESTE ensayo (para su código de salida: ADENDA_FASE13.md 7)
        os.makedirs(sal_trav, exist_ok=True)

    def lee_pose(self):
        code = ("import sys, json; sys.path.insert(0, %r); import humo_gemelo as H\n"
                "p = H.Puente(); o = p.odom(); p.cierra(); print(json.dumps([o['x'], o['y'], o['yaw'], o['vx'], o['wz']]))" % G1)
        try:
            r = subprocess.run([PY_SIS, "-B", "-c", code], capture_output=True, text=True, timeout=40)
            if r.returncode != 0:
                return None
            x, y, yaw, vx, wz = json.loads(r.stdout.strip().splitlines()[-1])
            return (x, y, yaw, vx, wz)
        except Exception:                                    # noqa: BLE001
            return None

    def pon(self, x, y, yaw):
        try:
            r = subprocess.run(["nice", "-n", "10", PY_SIS, "-B", os.path.join(G1, "humo_gemelo.py"), "pon",
                                "--x=%.4f" % x, "--y=%.4f" % y, "--yaw=%.3f" % yaw, "--via", "gz"],
                               capture_output=True, text=True, timeout=200)
            j = ultima_json(r.stdout)
        except Exception as ex:                              # noqa: BLE001
            return dict(ok=False, motivo="sistema", detalle="%s: %s" % (type(ex).__name__, str(ex)[:160]))
        return dict(ok=bool(j.get("ok")), motivo=None if j.get("ok") else "sistema", pon=j)

    def lanza(self, etiqueta):
        self.ultima = None                   # un ensayo nuevo: nada de la travesía anterior

        def _lanza(modo, espera_decision):
            assert modo == PlantaNav.modo_cross and not espera_decision, (modo, espera_decision)
            self.ultima = Travesia(self, etiqueta)
            return self.ultima
        return _lanza

    @staticmethod
    def para(man):
        try:
            os.killpg(man.p.pid, signal.SIGINT)              # sólo al grupo que lanzamos nosotros (start_new_session)
        except ProcessLookupError:
            pass

    def registro(self, etiqueta, t_nombre):
        """El registro de ESTA travesía: sólo se abren los de la pila con hora en el nombre ≥ la de su arranque (nada viejo), y se
        coge el que lleve su etiqueta. Se copia a salidas/…/registros con su sha256."""
        import re, shutil
        cand = sorted(n for n in os.listdir(DS) if re.match(r"^\d{8}_\d{6}_ours_[AB]\.json$", n) and n[:15] >= t_nombre)
        for n in cand:
            try:
                if json.load(open(os.path.join(DS, n))).get("arm") == etiqueta:
                    dst = os.path.join(self.sal_trav, "registros"); os.makedirs(dst, exist_ok=True)
                    shutil.copy2(os.path.join(DS, n), os.path.join(dst, n))
                    return dict(nombre=n, copia=os.path.join(dst, n), sha256=sha(os.path.join(dst, n)), candidatos_abiertos=cand.index(n) + 1)
            except Exception:                                # noqa: BLE001
                continue
        return None

    def comprueba_env(self, etiqueta):
        """Lo que la travesía dejó apuntado de su entorno y de su rama: la rutina apagada y el commit del diseño."""
        out = dict(rutina_apagada=None, commit_d880bab=None)
        try:
            out["rutina_apagada"] = "G1_DOOR_ENGAGE=0" in open(os.path.join(self.sal_trav, etiqueta + ".env")).read().split()
            lin = [l for l in open(os.path.join(self.sal_trav, "RESUMEN.txt")) if (" " + etiqueta + " ") in l]
            out["commit_d880bab"] = bool(lin) and "d880bab" in lin[-1]
        except OSError:
            pass
        return out

    def quieto(self):
        subprocess.run([PY_SIS, "-B", os.path.join(G1, "humo_gemelo.py"), "quieto", "--aun-asi"], capture_output=True, text=True, timeout=60)

    def resumen(self, etiqueta, fichero):
        """None si no se pudo resumir (código, tiempo o salida); la copia del registro queda y la clasifica analiza."""
        try:
            r = subprocess.run([PY_SIS, "-B", os.path.join(G1, "humo_gemelo.py"), "resumen", "--dataset", fichero, "--arm", etiqueta,
                                "--marco", *("%.6f" % v for v in (self.marco.ox, self.marco.oy, self.marco.psi))],
                               capture_output=True, text=True, timeout=120)
            if r.returncode != 0:
                return None
            return json.loads(r.stdout)
        except Exception:                                    # noqa: BLE001
            return None


class Travesia:
    def __init__(self, sim, etiqueta):
        self.sim, self.etiqueta, self._fin = sim, etiqueta, None
        self.t_nombre = time.strftime("%Y%m%d_%H%M%S")          # los registros de la pila se llaman con la hora de la máquina
        env = {k: v for k, v in os.environ.items() if not k.startswith("G1_") and k not in ("HUMO_RUIDO", "HUMO_SEMILLA", "HUMO_PILA", "HUMO_PY")}
        env.update(HUMO_ENGAGE="0", HUMO_SAL=sim.sal_trav)       # entorno limpio: sólo lo que dice el diseño
        self.log = open(os.path.join(sim.sal_trav, etiqueta + ".lanzador.txt"), "w")
        self.p = subprocess.Popen(["nice", "-n", "10", "bash", os.path.join(G1, "humo_travesia.sh"), etiqueta, str(TOPE_TRAVESIA_S)],
                                  cwd=G1, env=env, stdout=self.log, stderr=subprocess.STDOUT, start_new_session=True)

    def vivo(self):
        return self.p.poll() is None

    def fin(self):
        if self.vivo():
            return None
        if self._fin is None:
            self.log.close()
            reg = self.sim.registro(self.etiqueta, self.t_nombre)       # por nombre y hora, NO «los 30 más nuevos»
            j = None if reg is None else self.sim.resumen(self.etiqueta, reg["copia"])
            self._fin = dict(rc_travesia=self.p.returncode, registro=reg, **self.sim.comprueba_env(self.etiqueta))
            if j is not None:
                self._fin.update(resultado=j.get("resultado"), colisiones=j.get("choques_que_cuenta_la_pila"), duracion_s=j.get("duracion_s"),
                                 fichero=reg["nombre"], eventos=[dict(kind=e.get("kind"), t=e.get("t")) for e in (j.get("eventos") or [])])
        return self._fin


# ------------------------------------------------------------------------------------------------ simulador de juguete (--seco)
class SimuladorDeJuguete:
    """Sin ROS ni red: el robot queda donde se pone y toda travesía «llega». Sólo prueba la fontanería del bucle."""

    def __init__(self, sal_trav, marco):
        self.sal_trav, self.marco, self.p = sal_trav, marco, (0.99, 0.57, -120.3)
        os.makedirs(sal_trav, exist_ok=True)

    def lee_pose(self):
        return (*self.p, 0.0, 0.0)

    def pon(self, x, y, yaw):
        self.p = (x, y, yaw)
        return dict(ok=True, motivo=None, pon=dict(juguete=True))

    def lanza(self, etiqueta):
        sim = self

        class _T:
            p = None

            def vivo(self):
                return False

            def fin(self):
                sim.p = (-4.73, 3.04, 135.0)
                return dict(resultado="reached", colisiones=0, duracion_s=1.0, fichero="(juguete) " + etiqueta, eventos=[])
        return lambda modo, espera_decision: _T()

    @staticmethod
    def para(man):
        pass

    def quieto(self):
        pass


# ------------------------------------------------------------------------------------------------ comprobación de cada cruce
def comprueba_cruce(sim, reg):
    """ADENDA_CALIBRACION.md 3, ADENDA_FASE13.md 6 y 7 y ADENDA_FASE13_2.md 1. Una travesía tiene que dejar su registro copiado, con la
    rutina de puerta apagada (env_g1.G1_DOOR_ENGAGE = 0), la pila d880bab y la configuración de la pila de la fase 10 (huella de env_g1
    sin G1_ARM); si no, el ensayo es un fallo del sistema, no cuenta y se repite al relanzar.
      · Si hay registro pero no se pudo resumir, se usa su copia (se apunta su nombre en cruce.fichero) y se comprueba igual.
      · EXCEPCIÓN: si no dejó registro, acabó con el código del tope (124 o 137 de humo_travesia.sh), duró 150 s o más desde la
        decisión y el simulador contestó al cerrarla, NO se repite: se marca cortada_sin_registro y cuenta como «cruza y falla»."""
    if reg.get("resultado") != "Cross":
        return reg
    fin = ((sim.ultima._fin if sim.ultima is not None else None) or {})
    rc = fin.get("rc_travesia")
    cr = dict(reg.get("cruce") or {}, rc_travesia=rc, registro_encontrado=fin.get("registro") is not None)
    dur = None if cr.get("t_fin_pared") is None or cr.get("t_decision") is None else cr["t_fin_pared"] - cr["t_decision"]
    cr["dur_cruce_s"] = None if dur is None else round(dur, 1)
    if not cr.get("fichero") and fin.get("registro"):
        cr.update(fichero=fin["registro"]["nombre"], resumen_fallido=True)
    f = cr.get("fichero")
    motivo = huella = None
    if cr.get("estado") == "SIGUE_VIVA":
        motivo = "la travesía seguía viva al cerrarla"
    elif not f:
        if rc in (124, 137) and dur is not None and dur >= TOPE_TRAVESIA_S and cr.get("fin_mapa") is not None:
            cr["cortada_sin_registro"] = True
            return dict(reg, cruce=cr, motivo_fin="cortada por el tope de 150 s sin registro (código %s, %.0f s): cuenta como cruza y falla "
                                                  "(ADENDA_FASE13.md 7)" % (rc, dur))
        motivo = "la travesía no dejó registro (código %s, %s s, simulador al cerrar: %s)" % (
            rc, cr["dur_cruce_s"], "sí" if cr.get("fin_mapa") is not None else "no")
    else:
        try:
            r = json.load(open(os.path.join(sim.sal_trav, "registros", f)))
            git = r.get("git") if isinstance(r.get("git"), dict) else {}
            env = {k: v for k, v in (r.get("env_g1") or {}).items() if k != "G1_ARM"}
            huella = hashlib.sha256(json.dumps(env, sort_keys=True).encode()).hexdigest()[:12]
            if r.get("arm") != (sim.ultima.etiqueta if sim.ultima is not None else None):
                motivo = "el registro no es de esta etiqueta"
            elif str(env.get("G1_DOOR_ENGAGE")) != "0":
                motivo = "la travesía no llevaba la rutina de puerta apagada"
            elif git.get("sha") != "d880bab":
                motivo = "la pila no era d880bab"
            elif huella != HUELLA_PILA:
                motivo = "la configuración de la pila no es la de la fase 10 (huella %s)" % huella
        except Exception as ex:                              # noqa: BLE001
            motivo = "registro ilegible (%s)" % type(ex).__name__
    cr["huella_pila"] = huella
    if motivo is None:
        return dict(reg, cruce=cr)
    return dict(reg, cruce=cr, resultado_supervisor=reg.get("resultado"), resultado="SISTEMA", sistema=True, motivo_fin=motivo + ": se repite")


# ------------------------------------------------------------------------------------------------ bucle
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conjunto", choices=("ronda2",), required=True)
    ap.add_argument("--seco", action="store_true")
    ap.add_argument("--solo", help="sólo estas condiciones, separadas por comas (p. ej. C01,C02)")
    a = ap.parse_args()
    cond_ruta = os.path.join(AQUI, "condiciones_%s.json" % a.conjunto)
    assert sha(os.path.join(AQUI, "DISENO_RONDA2.md")) == DISENO_SHA, "DISENO_RONDA2.md no es el fijado"
    assert sha(os.path.join(AQUI, "CORRECCIONES_RONDA2.md")) == CORRECCIONES_SHA, "CORRECCIONES_RONDA2.md no es la fijada"
    assert sha(os.path.join(AQUI, "PRUEBA_RONDA2.md")) == PRUEBA_SHA, "PRUEBA_RONDA2.md no es la fijada"
    assert sha(os.path.join(AQUI, "ADENDA_PRUEBA_R2.md")) == ADENDA_SHA, "ADENDA_PRUEBA_R2.md no es la fijada"
    assert sha(cond_ruta) == COND_SHA[a.conjunto], "las condiciones no son las fijadas"
    assert sha(MARCO_JSON) == MARCO_SHA, "el marco del simulador no es el aprobado"
    for r, h in (RANGO_D2A, RANGO_UNION):
        assert sha(r) == h, "%s no es el fijado" % r
    for r, h in SHA_CODIGO.items():
        assert sha(os.path.join(AQUI, r)) == h, "%s no es el fijado" % r
    assert sha(os.path.join(AQUI, "ses", "llm", "llm_comun.py")) == AC.LLM_COMUN_EVAL, "llm_comun.py no es el del acta"
    for p, rs in POL.items():
        for r in rs:
            assert sha(r) == SHA_POL[p], "%s: el fichero no es el fijado (PRUEBA_RONDA2.md 1)" % p
    cfg = CF.valores(json.load(open(CFG)))
    rango = {p: json.load(open(RANGO_DE[p][0]))["rango"] for p in POLITICAS}
    mapa = G.MapaNav(NAV)
    memo = mapa.carga_memo(MEMO)
    marco = MG.marco("AB", ruta=MARCO_JSON, sha=MARCO_SHA)
    P = {}
    for p in POLITICAS:
        P[p], usados, _ = CA.carga(TIPO[p], POL[p], cfg, rango[p], rango_ruta=RANGO_DE[p][0], estricto=False)

    sal = os.path.join(AQUI, "salidas", a.conjunto + ("_seco" if a.seco else ""))
    os.makedirs(sal, exist_ok=True)
    sim = (SimuladorDeJuguete if a.seco else Simulador)(os.path.join(sal, "travesias"), marco)
    filas_ruta = os.path.join(sal, "ensayos.jsonl")
    hechos = set(); sistema_total = 0
    if os.path.exists(filas_ruta):
        for l in open(filas_ruta):
            if l.strip():
                j = json.loads(l)
                if not (j.get("episodio") or {}).get("sistema"):    # un fallo del sistema se vuelve a intentar al relanzar
                    hechos.add((j["condicion"]["id"], j["politica"]))
                else:
                    sistema_total += 1                       # ADENDA_PRUEBA_R2.md 1: el tope cuenta también los de antes
    if sistema_total > MAX_SISTEMA:
        print("PARAR: ya hay %d fallos del sistema, más de %d en total: se pregunta (ADENDA_PRUEBA_R2.md 1)" % (sistema_total, MAX_SISTEMA))
        return 5
    C = json.load(open(cond_ruta))["condiciones"]
    if a.solo:
        C = [c for c in C if c["id"] in a.solo.split(",")]
    cabecera = dict(conjunto=a.conjunto, seco=a.seco, diseno=DISENO_SHA, correcciones=CORRECCIONES_SHA, prueba=PRUEBA_SHA, adenda=ADENDA_SHA,
                    sistema_previos=sistema_total,
                    condiciones=COND_SHA[a.conjunto],
                    rangos={p: os.path.basename(RANGO_DE[p][0]) for p in POLITICAS}, huella_pila=HUELLA_PILA, memo_holguras=memo, marco=repr(marco), cov=COV, cfg={k: cfg[k] for k in (
        "max_recolocaciones", "holgura_min", "sigma_pos_max", "sigma_yaw_max", "fuera_de_rango_no_cruza")},
        python=sys.version.split()[0], inicio=time.strftime("%F %T %Z"))
    json.dump(cabecera, open(os.path.join(sal, "cabecera_%s.json" % time.strftime("%H%M%S")), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(cabecera, ensure_ascii=False), flush=True)
    lanz = time.strftime("%H%M%S"); sistema_seguidos = 0
    for c in C:
        for k, p in enumerate(c["orden"]):
            if (c["id"], p) in hechos:
                continue
            etiqueta = "R2_%s_%s_%s" % (c["id"], p.replace(".", "").replace("-", ""), lanz)   # única por lanzamiento
            planta = PlantaNav(marco=marco, mapa=mapa, incertidumbre=COV, lee_pose=sim.lee_pose, pon=sim.pon,
                               lanza=sim.lanza(etiqueta), para=sim.para, tope_cruce_s=TOPE_PLANTA_S, tol_coloca=(0.02, 2.0),
                               origen_incertidumbre="capacidad medida del G1 real parado: σ 0,01 m y 0,5° (Adrián, 30-nov 16:08)")
            t0 = time.time()
            ini = {}
            try:
                ini = planta.prepara((c["d"], c["l"], c["th"]))
                if not ini.get("ok"):
                    reg = dict(resultado="SISTEMA", motivo_fin="no se pudo poner el robot en la condición", sistema=True)
                else:
                    try:
                        reg = SU.episodio(P[p], planta, mapa, cfg, rango[p])
                        if not a.seco:
                            reg = comprueba_cruce(sim, reg)
                    except Exception as ex:                  # noqa: BLE001  (un fallo nuestro no tira el bucle)
                        reg = dict(resultado="SISTEMA", motivo_fin="excepción en el bucle: %s: %s" % (type(ex).__name__, str(ex)[:200]),
                                   sistema=True)
            finally:
                limpio = planta.cierra()                     # pase lo que pase (también con Ctrl+C): nada en marcha
                sim.quieto()
            fila = dict(conjunto=a.conjunto, seco=a.seco, condicion=c, politica=p, orden=k, etiqueta=etiqueta,
                        inicio=ini, episodio=reg, planta=planta.resumen(), limpio=limpio, t_pared_s=round(time.time() - t0, 1),
                        hora=time.strftime("%F %T %Z"))
            with open(filas_ruta, "a") as fo:
                fo.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")
            print("%s %s %-6s → %s · %s · %.0f s" % (fila["hora"], c["id"], p, reg.get("resultado"), str(reg.get("motivo_fin"))[:70],
                                                     fila["t_pared_s"]), flush=True)
            if not limpio:
                print("PARAR: quedó una travesía viva que no se pudo cortar"); return 3
            sistema_seguidos = sistema_seguidos + 1 if reg.get("sistema") else 0
            sistema_total += 1 if reg.get("sistema") else 0
            if sistema_total > MAX_SISTEMA:
                print("PARAR: más de %d fallos del sistema en total: se pregunta (ADENDA_PRUEBA_R2.md 1)" % MAX_SISTEMA); return 5
            if sistema_seguidos >= 2:
                print("PARAR: dos fallos del sistema seguidos (%s)" % str(reg.get("motivo_fin"))[:120]); return 4
    print("FIN %s" % time.strftime("%F %T %Z"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
