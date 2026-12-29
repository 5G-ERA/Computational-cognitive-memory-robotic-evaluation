#!/usr/bin/env python3
"""RONDA 2 (DISENO_RONDA2.md, parte A, y CORRECCIONES_RONDA2.md): los 10 cruces NUEVOS de B1 (K11–K20) en el G1 SIMULADO · v2, 1-dic-2026.
Corre en gpuedge en ~/exp2_g1_ronda2_cal:  $PY -I -B fase11b_g1sim.py --conjunto calibracion_r2 [--seco]. Es fase11_g1sim.py
(sha256 4f95ba77…1dce) con las huellas nuevas (el diseño de la ronda 2 y condiciones_calibracion_r2.json) y las comprobaciones de
cada cruce de la fase 13 v3: la huella de la pila (e035316e7071), el registro de esa etiqueta, la copia del registro si no se pudo
resumir, el resumen que no tumba el ensayo y la travesía viva. SIN la regla de las cortadas: una travesía de calibración sin registro
es un fallo del sistema y se repite. Lo que sigue es el docstring de la fase 11, sin tocar:

Calibración compartida con B1 (fase 11 del protocolo del 24-nov, §16) en el G1 SIMULADO · 1-dic-2026.

Es fase10_g1sim.py (sha256 97643b65…de34) con SÓLO B1: ninguna política C2, C2.5 ni C3 se carga ni se despliega (§16.1, «No C2,
C2.5, or C3 policy active»). El diseño está fijado ANTES de correr en DISENO_RONDA2.md y CORRECCIONES_RONDA2.md; aquí sólo se ejecuta. Corre en gpuedge, con el Python del
entorno de la fase 8 (numpy, PIL, sklearn y joblib juntos), en una carpeta propia (~/exp2_g1_ronda2_cal). No cambia ni una línea del
supervisor congelado (rt/supervisor.episodio) ni de las políticas: las carga con rt/carga, comprobando su huella contra rt/acta.py,
y les pregunta. De cada política sólo sale a los ficheros lo que ya sacaba el supervisor: acción, posición objetivo y motivo corto.

Lo que toca el simulador va por los dos guiones revisados (g1/humo_gemelo.py y g1/humo_travesia.sh), con el Python del sistema:
  · poner el robot: «humo_gemelo.py pon --via gz»; leer la pose: su clase Puente (último /odom);
  · cruzar: «HUMO_ENGAGE=0 humo_travesia.sh ETIQUETA 150» (la navegación del G1 con la rutina de puerta apagada, I188–I189);
  · qué pasó: «humo_gemelo.py resumen --arm ETIQUETA» (el registro de ESA travesía, no el más nuevo).
La distancia del cuerpo a las paredes (éxito seguro o no) se mide DESPUÉS, en el Mac, con dist_marco.py sobre los registros.

    PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
    $PY -I -B fase11b_g1sim.py --conjunto calibracion_r2 [--seco]     # --seco: sin simulador, con un gemelo de juguete (prueba de fontanería)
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

POL = {"B1": []}                      # sólo B1: en la calibración no hay ninguna política activa (§16.1)
RANGO = os.path.join(AQUI, "rango", "rango_D2A_p99.json")
NAV = os.path.join(AQUI, "mapa", "rbk_2026_09_17_16_23_20.yaml")
CFG = os.path.join(RT, "config_runtime_p99_D2A.json")
MEMO = os.path.join(RT, "memo_holguras_nav.json")
MARCO_JSON, MARCO_SHA = os.path.join(G1, "marco_gemelo.json"), "4f250811690040d4a1c82ed76e8d8f69cdaaaf2e40d557ea6ce22f99c2872e89"
DISENO_SHA = "cf47aa0711019bba6e8601f97fd0e1b5ffaef8f1dde3801148496d95c6f097be"   # DISENO_RONDA2.md
CORRECCIONES_SHA = "926fce2c8dc8c7fd929487a113441ffe299dcf4f5932009c09e40dcb65b02ecc"   # CORRECCIONES_RONDA2.md
MAX_SISTEMA = 5                       # más de 5 fallos del sistema en total: se para y se pregunta (L3)
COND_SHA = {"calibracion_r2": "cb5e4a1a4ab6f18c191bd97ba2622cf3cf3e3f7958f93231dbfb154f0c76abd3"}
HUELLA_PILA = "e035316e7071"          # env_g1 sin G1_ARM de las 69 travesías de la fase 10 y las 10 de la fase 11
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
        self.ultima = None                   # la travesía de ESTE ensayo (fase 13 v3)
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
        """None si no se pudo resumir (código, tiempo o salida); la copia del registro queda (fase 13 v3)."""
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
    """La de la fase 13 v3 SIN la regla de las cortadas (DISENO_RONDA2.md 2). Una travesía de calibración tiene que dejar su registro
    copiado, de su etiqueta, con la rutina de puerta apagada (env_g1.G1_DOOR_ENGAGE = 0), la pila d880bab y la configuración de la pila
    de la fase 10 (huella de env_g1 sin G1_ARM); si no, el ensayo es un fallo del sistema, no cuenta y se repite al relanzar. Si hay
    registro pero no se pudo resumir, se usa su copia (su nombre va en cruce.fichero) y se comprueba igual."""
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
    ap.add_argument("--conjunto", choices=("calibracion_r2",), required=True)
    ap.add_argument("--seco", action="store_true")
    ap.add_argument("--solo", help="sólo estas condiciones, separadas por comas (p. ej. C01,C02)")
    a = ap.parse_args()
    cond_ruta = os.path.join(AQUI, "condiciones_%s.json" % a.conjunto)
    assert sha(os.path.join(AQUI, "DISENO_RONDA2.md")) == DISENO_SHA, "DISENO_RONDA2.md no es el fijado"
    assert sha(os.path.join(AQUI, "CORRECCIONES_RONDA2.md")) == CORRECCIONES_SHA, "CORRECCIONES_RONDA2.md no es la fijada"
    assert sha(cond_ruta) == COND_SHA[a.conjunto], "las condiciones no son las fijadas"
    assert sha(MARCO_JSON) == MARCO_SHA, "el marco del simulador no es el aprobado"
    assert sha(RANGO) == AC.RANGO_D2A_PROPUESTO["sha256"], "el rango no es el del acta"
    for nada in ("politicas", os.path.join("ses", "c25"), os.path.join("ses", "llm")):     # ni políticas ni su código
        assert not os.path.exists(os.path.join(AQUI, nada)), "en la calibración no se despliega %s" % nada
    cfg = CF.valores(json.load(open(CFG)))
    rango = json.load(open(RANGO))["rango"]
    mapa = G.MapaNav(NAV)
    memo = mapa.carga_memo(MEMO)
    marco = MG.marco("AB", ruta=MARCO_JSON, sha=MARCO_SHA)
    P = {}
    for p in ("B1",):
        P[p], usados, _ = CA.carga(p, POL[p], cfg, rango, rango_ruta=RANGO, estricto=False)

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
                    sistema_total += 1
    C = json.load(open(cond_ruta))["condiciones"]
    if a.solo:
        C = [c for c in C if c["id"] in a.solo.split(",")]
    cabecera = dict(conjunto=a.conjunto, seco=a.seco, diseno=DISENO_SHA, correcciones=CORRECCIONES_SHA, condiciones=COND_SHA[a.conjunto],
                    huella_pila=HUELLA_PILA, sistema_previos=sistema_total, memo_holguras=memo, marco=repr(marco), cov=COV, cfg={k: cfg[k] for k in (
        "max_recolocaciones", "holgura_min", "sigma_pos_max", "sigma_yaw_max", "fuera_de_rango_no_cruza")},
        python=sys.version.split()[0], inicio=time.strftime("%F %T %Z"))
    json.dump(cabecera, open(os.path.join(sal, "cabecera_%s.json" % time.strftime("%H%M%S")), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(cabecera, ensure_ascii=False), flush=True)
    lanz = time.strftime("%H%M%S"); sistema_seguidos = 0
    for c in C:
        for k, p in enumerate(c["orden"]):
            if (c["id"], p) in hechos:
                continue
            assert p == "B1", "la calibración sólo corre B1"
            etiqueta = "F11B_%s_%s_%s" % (c["id"], p.replace(".", ""), lanz)   # única por lanzamiento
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
                        reg = SU.episodio(P[p], planta, mapa, cfg, rango)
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
            print("%s %s %-4s → %s · %s · %.0f s" % (fila["hora"], c["id"], p, reg.get("resultado"), str(reg.get("motivo_fin"))[:70],
                                                     fila["t_pared_s"]), flush=True)
            if not limpio:
                print("PARAR: quedó una travesía viva que no se pudo cortar"); return 3
            sistema_seguidos = sistema_seguidos + 1 if reg.get("sistema") else 0
            sistema_total += 1 if reg.get("sistema") else 0
            if sistema_total > MAX_SISTEMA:
                print("PARAR: más de %d fallos del sistema en total: se pregunta (CORRECCIONES_RONDA2.md L3)" % MAX_SISTEMA); return 5
            if sistema_seguidos >= 2:
                print("PARAR: dos fallos del sistema seguidos (%s)" % str(reg.get("motivo_fin"))[:120]); return 4
    print("FIN %s" % time.strftime("%F %T %Z"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
