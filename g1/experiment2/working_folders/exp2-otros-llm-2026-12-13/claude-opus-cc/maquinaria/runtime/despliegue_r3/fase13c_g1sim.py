#!/usr/bin/env python3
"""RONDA 3 (PLAN_RONDA3_v3.md §A; CONTRATO_INTERFACES.md §4–§8): la prueba por episodio en el G1 SIMULADO con B1, C2 y C3, en la
que C2 y C3 preguntan al modelo en cada frontera a través del relevo · 3-dic-2026.

Es fase13b_g1sim.py v2 (ronda 2, sha256 ab8cd13a…f587) con estos cambios y ninguno más:
  (a) el estado del G1 (holguras izquierda y derecha), la guarda común y «colocable» miden con la caja del G1 (0,30 × 0,44 m)
      sobre el mismo mapa de la oficina, iguales para B1, C2 y C3: UNA rt/huella_g1.MapaHuella para la planta y el supervisor.
      La memoria de holguras de la ronda 2 (memo_holguras_nav.json, con la huella del Summit) ya no se carga;
  (b) C2 y C3 son rt/politicas_r3.PoliticaC2Episodio y PoliticaC3Episodio, una por ensayo: escriben la petición en la carpeta
      del relevo, esperan la respuesta como mucho TOPE_RELEVO_S (1920 s desde el 3-dic, (j); si se acaba, Abort, registrado) y traducen la decisión a
      Cross / Target / Abort. C3 calcula antes la base (comun/base.py) y comprueba la decisión (comun/puerta.py); con 0
      candidatos NO llama al modelo (Abort, «sin candidatos: δ = ⊥ sin llamada»; decisión de Adrián). C2 llama siempre. Fuera
      C2.5 y las políticas congeladas;
  (c) las fronteras: la salida y cada recolocación, hasta 2 (max_recolocaciones = 2 de rt/config, como hoy): de 1 a 3 decisiones
      por ensayo. Un conjunto de condiciones nuevo, «ronda3» (condiciones_ronda3.json: HUECO, otra semilla, lo pone Adrián; la
      misma forma que condiciones_ronda2.json, con «orden» = B1, C2 y C3 barajadas). La carpeta del relevo del contrato
      (RELEVO_CONTRATO). El tope total de fallos del sistema y la regla de las cortadas, como hoy. Dos paradas nuevas, porque el
      relevo es nuevo: dos fallos seguidos del relevo (tope o error) paran (código 6), y con peticiones sin respuesta de antes en
      la carpeta del relevo no se arranca (código 7);
  (d) el acta de la ronda 3 (ACTA_R3.json, de acta_r3.py): el código fijado por fichero y por árbol, comprobado al arrancar con el
      sha tecleado (--acta-sha). Con algún hueco (condiciones, liberación, calibración o comun/) sólo corre en seco (código 8).

TRAS LA REVISIÓN DEL CÓDIGO (3-dic-2026; decisiones de la coordinación, ARREGLOS_REVISION_CODIGO.md):
  (e) la REGLA ESCRITA DE ATRIBUCIÓN (comun/atribucion.py; condición 4 de Renxi): cada parada se registra en el momento con un
      código cerrado (motivo_codigo) y sólo es ATRIBUIBLE (sistema = True: fuera de toda tasa y se repite) si es de la lista
      cerrada: I1, no se pudo poner el robot en la condición antes de la primera decisión; I2, integridad del montaje (pila
      d880bab, configuración de la fase 10, registro de esta etiqueta, rutina de puerta apagada); I3, transporte de la llamada
      del relevo (HTTP ≥ 500, 429, conexión sin respuesta u otro modelo devuelto). Lo demás puntúa por lo que pasó: cruce
      fallido si se había empezado a cruzar (sin registro, viva al cerrarla, registro ilegible, cortada, excepción tras decidir),
      Abort si no (colocación fallida tras decidir, pose sin comprobar, tope o error del modelo). Un atribuible se REPITE UNA vez,
      en seguida, en la misma condición; si vuelve a serlo, la pareja condición-política queda «sin dato» y no se repite más.
      Las paradas por fallos del sistema (atribuibles) seguidos o en total y por fallos seguidos del relevo, siguen;
  (f) M6: tras cada decisión y antes de ejecutarla, la pose se relee (rt/supervisor.relee, planta.comprueba_pose);
  (g) el DOMINIO DEL OBJETIVO (comun/dominio_objetivo.json; decisión 7): la guarda común de C2 y C3 y la puerta de C3. En real,
      sin el dominio aprobado no se corre (código 10);
  (h) el ANCLA DEL PREREGISTRO (decisión 16): en real, <despliegue>/PREREGISTRO_RONDA3.md tiene que existir, estar en sólo
      lectura y tener el sha256 de comun/entradas.PREREGISTRO_SHA (congelado el 6-dic: e4db30b2…; si no casa, código 11). En
      seco no se exige;
  (i) al arrancar, TOL_COLOCA tiene que ser comun/entradas.TOL_COLOCA_G1 y el margen de la puerta no menor (L3; código 2);
  (j) TOPE_RELEVO_S = 1920 s (decisión 8): cabe una respuesta de 65 536 tokens (ver la constante);
  (k) M-A de la recomprobación (3-dic por la noche): el LATIDO del relevo (rt/relevo.LATIDO, cada 20 s desde un hilo del relevo
      del Mac): sin cambio en LATIDO_MAX_S = 300 s mientras se espera, el relevo está CAÍDO (I4), distinto de un modelo lento (que
      sigue latiendo y llega al tope: no atribuible). En cuanto un ensayo es I4 (relevo_parado, ya_llamada o caído), el bucle PARA
      (código 12) sin puntuarlo; se repite al relanzar. Las paradas del relevo no cuentan en MAX_SISTEMA;
  (l) I1 también es una recolocación fallida a la pose de la decisión antes de actuar (M6, «pose_sin_comprobar»);
  (m) recomprobación 3 (6-dic): un I4 no cuenta como intento (T5; comun/atribucion.gobierna lo salta), así que se repite sin
      gastar la repetición de I1–I3; cada cruce apunta la huella de la copia de su registro (cruce.registro_sha256), para que
      el análisis recalcule dmin con dist_marco.py sobre ese mismo fichero (M2); el relevo cuenta el tiempo con time.monotonic.

EL ROBOT ESPERA PARADO mientras el modelo piensa: entre colocarlo y decidir no corre ningún tope del bucle, sólo el del relevo
(TOPE_RELEVO_S, declarado). El de la travesía (150 s) y el de la planta (190 s) cuentan desde la decisión (Planta.sigue_cruce), y
la regla de las cortadas mide desde ella (cruce.t_decision). El t_s de la planta sí incluye la espera: sólo se apunta.
Las desviaciones que se declaran (la guarda de incertidumbre y el rango apuntado siguen con el p99 de D2-A) están en LEEME.md.

Lo que toca el simulador y la comprobación de cada cruce son los de fase13b v2, sin tocar (humo_gemelo.py pon / Puente; HUMO_ENGAGE=0
humo_travesia.sh ETIQUETA 150; humo_gemelo.py resumen --arm ETIQUETA). Corre en gpuedge en ~/exp2_g1_ronda3_prueba, con el
despliegue entero copiado ahí junto con comun/, liberacion_v2.json, calibracion_S3.json y condiciones_ronda3.json, y el acta
reescrita con ellos (acta_r3.py escribe --rehaz):
    PY=~/summit_sesiones/prep_20261124_ajuste/venv_c25/bin/python
    $PY -I -B fase13c_g1sim.py --conjunto ronda3 --acta-sha SHA
En seco (sin simulador: el gemelo de juguete; con relevo_falso.py respondiendo en la carpeta que se le dé):
    $PY -I -B fase13c_g1sim.py --conjunto ronda3 --acta-sha SHA --seco --relevo DIR --salidas DIR --condiciones F \\
        --liberacion F --calibracion F --comun DIR [--tope-relevo-s S]
El ENSAYO CON EL GEMELO DE VERDAD (7-dic, antes de la prueba; --seco --gemelo): como en seco (entradas sintéticas, la carpeta del
relevo y las salidas que se den), pero con el simulador de verdad y la comprobación de cada cruce. Se niega si la carpeta del
relevo o la de salidas son las de la prueba, si falta alguna entrada, o si alguna condición cae a menos de un paso de la rejilla
(0,02 m, 0,02 m, 2°) de alguna de las condiciones de la prueba (las del acta): la primera vez que la c_G1 real decida algo es la
prueba. Las entradas de verdad del acta (v2, c_G1, condiciones) sólo se comprueban por su huella al arrancar.
ENMIENDA A19 (7-dic, 23:10): UN ENSAYO CORTADO NUNCA SE REPITE EN SILENCIO.
  · Antes de la primera decisión de cada ensayo se escribe una MARCA duradera (fsync) en <salidas>/marcas/<etiqueta>.json, que
    se pone al día al llegar la primera decisión y al empezar el cruce. La marca se queda (no se borra con la fila).
  · Al relanzar (o con --cierra, que sólo hace esto y sale), un ensayo con marca y SIN fila recibe primero su fila, por el §5:
    cortado antes de que llegara la primera decisión → I1 (excepcion_antes_de_decidir: atribuible, se repite una vez); cortado
    después → no atribuible (excepcion_tras_decidir): cruce fallido si el cruce había empezado, y si no, Abort. Una marca que no
    encaje en esas tres ramas PARA (código 14) y se pregunta: no se decide aquí.
  · Una ÚLTIMA línea de ensayos.jsonl a medias se aparta (ensayos_linea_a_medias_<hora>.txt) y se informa; no se lee. Una línea
    rota que no sea la última PARA (código 14).
  · ENMIENDA A20 (7-dic, 23:52), que afina la A19 §1: la marca gana la fase «cruce_terminado», escrita con el nombre y la huella
    del registro de la travesía ANTES de comprobar el cruce; un cortado en esa fase recibe una fila NORMAL, juzgada por su
    registro como cualquier otro cruce (sin registro, ilegible, con otra huella o con la travesía viva: cruce fallido). Un
    cortado tras decidir al que I3 o I4 ya habían parado conserva ese motivo. La regla, una sola: comun/atribucion.corte. El
    código 14 queda para lo que no encaja en ninguna rama, y dice cómo se sale. Un ensayo en seco exige --relevo, y nunca la
    carpeta del relevo de la prueba (A20 §5).
  · Las peticiones del relevo que ninguna fila nombra se informan al arrancar (y las señala runtime/repite.py --relevo).
  · UN SOLO BUCLE A LA VEZ: el cerrojo <salidas>/BUCLE.lock (O_EXCL, con el PID). Si existe, se para (código 13) y se dice cómo
    se quita si el proceso ya no vive. Un SIGTERM (o un SIGHUP) se trata como un Ctrl+C: la limpieza de cada ensayo y del cerrojo se hace.
Se puede relanzar: salta los ensayos que ya estén en <salidas>/ensayos.jsonl (un fallo del sistema se repite; un Abort por el
relevo no, porque es un resultado: contrato §7).
ENMIENDA A24 (8-dic, 17:35): al arrancar (también con --cierra), las cabeceras de <salidas> tienen que tener TODAS el acta de
este arranque, salvo la única mezcla declarada (comun/entradas.A24_PREVIA y su regla, entradas.mezcla_de_actas, la misma que
usan repite.py y analiza_r3.py): la cabecera de C01 con el acta 046c36c5… y sus 3 filas, que se quedan como están; la prueba
sigue desde C02. Otra mezcla PARA (código 15) antes de leer ni escribir ninguna fila.
"""
import argparse
import hashlib
import importlib.util
import json
import math
import os
import re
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
from rt import carga as CA, config as CF, falsas as FA, huella_g1 as HG, politicas_r3 as P3, relevo as RV, supervisor as SU  # noqa: E402
import marco_g1 as MG                                                                                    # noqa: E402
from planta_g1_gemelo import PlantaG1Gemelo                                                              # noqa: E402


def _modulo(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


AR = _modulo("acta_r3", os.path.join(AQUI, "acta_r3.py"))

POLITICAS = ("B1", "C2", "C3")                                     # PLAN_RONDA3_v2 §3.9 y v3 §A; sin C2.5 ni congeladas
RANGO_D2A = (os.path.join(AQUI, "rango", "rango_D2A_p99.json"),   # el de B1, C2 y C3 en la ronda 2; en la ronda 3 ninguna política
             "6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51")   # lo usa: sólo se apunta (dentro_rango)
HUELLA_PILA = "e035316e7071"          # env_g1 sin G1_ARM de las 69 travesías de la fase 10 (ADENDA_FASE13.md 6)
NAV = os.path.join(AQUI, "mapa", "rbk_2026_09_17_16_23_20.yaml")
CFG = os.path.join(RT, "config_runtime_p99_D2A.json")
MARCO_JSON, MARCO_SHA = os.path.join(G1, "marco_gemelo.json"), "4f250811690040d4a1c82ed76e8d8f69cdaaaf2e40d557ea6ce22f99c2872e89"
MAX_SISTEMA = 5                       # más de 5 fallos del sistema en total: se para y se pregunta (ADENDA_PRUEBA_R2.md 1, como hoy)
MAX_RELEVO_SEGUIDOS = 2               # NUEVO: dos llamadas seguidas sin respuesta útil del relevo (tope o error): se para y se pregunta
TOPE_RELEVO_S = 1920.0                # contrato §7: lo más que se espera una respuesta; si se acaba, Abort registrado (no atribuible).
                                      # 1920 s (decisión 8: la configuración COMPLETA, 65 536 de salida). Medido en los registros de
                                      # transporte de las tandas de Kimi K2.5 de la ronda 2 y antes (41 llamadas OK, sólo tokens y
                                      # latencias: revision/tokens_a_precio_factura.txt): la salida más lenta, 61,3 tokens/s (mediana
                                      # 89,8): 65 536 tokens son ~1069 s en el peor caso medido. Pero el arnés corta la llamada a los
                                      # tiempo_espera_s = 1800 s de la «pleno» (TIMEOUT, no atribuible), así que el bucle espera eso
                                      # más 120 s para el relevo (lectura y publicación por ssh, cada 2 s, y el montaje): 1920 s.
                                      # Antes, 600 s (decisión de Adrián del 3-dic con el techo de 16 384).
PASO_RELEVO_S = 0.5                   # cada cuánto se mira si ha llegado la respuesta
LATIDO_MAX_S = 300.0                  # M-A: sin cambio en el latido del relevo en este tiempo, el relevo está CAÍDO (I4). El
                                      # relevo late cada 20 s (rt/relevo.LATIDO_CADA_S) desde un hilo, también esperando al
                                      # modelo; 300 s deja pasar una red lenta un rato sin confundirla con una caída
RELEVO_CONTRATO = os.path.join(AQUI, "relevo")      # ADAPTACIÓN OTROS-LLM: la del despliegue (en gpuedge, ~/exp2_g1_r3_<alias>/relevo);
                                                    # antes ~/exp2_g1_ronda3_prueba/relevo, la de Kimi (CONTRATO_INTERFACES.md §7)
COV = dict(cov_xx=0.00005, cov_xy=0.0, cov_yy=0.00005, cov_yawyaw=math.radians(0.5) ** 2)   # σpos 0,01 m y σθ 0,5° (Adrián, 30-nov)
PY_SIS = "/usr/bin/python3"
DS = os.path.expanduser("~/Documents/g1_pila_parada/dataset")
TOPE_TRAVESIA_S = 150                 # el corte de humo_travesia.sh (Ctrl+C); la planta espera algo más para que corte él primero
TOPE_PLANTA_S = 190
TOL_COLOCA = (0.02, 2.0)              # = comun/entradas.TOL_COLOCA_G1 (lo comprueba el arranque, con el margen de la puerta)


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

    def registro_de_la_ultima(self):
        """A20 §1: el registro que copió la última travesía (nombre y sha256 de la copia en registros/) y si seguía viva."""
        t = self.ultima
        if t is None:
            return dict(registro=None, viva=None)
        fin = t._fin or {}
        reg = fin.get("registro") or None
        return dict(registro=None if reg is None else dict(nombre=reg.get("nombre"), sha256=reg.get("sha256")), viva=t.vivo())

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
        sim.ultimo_registro = None

        class _T:
            p = None

            def vivo(self):
                return False

            def fin(self):
                sim.p = (-4.73, 3.04, 135.0)
                if sim.ultimo_registro is None:              # A20 §1: un registro de juguete, para que el cierre lo lea
                    d = os.path.join(sim.sal_trav, "registros")
                    os.makedirs(d, exist_ok=True)
                    n = "juguete_%s.json" % etiqueta
                    with open(os.path.join(d, n), "w") as f:
                        json.dump({"arm": etiqueta, "juguete": True, "resultado": "reached"}, f)
                    sim.ultimo_registro = dict(nombre=n, sha256=sha(os.path.join(d, n)))
                return dict(resultado="reached", colisiones=0, duracion_s=1.0, fichero="(juguete) " + etiqueta, eventos=[])
        return lambda modo, espera_decision: _T()

    def registro_de_la_ultima(self):
        return dict(registro=getattr(self, "ultimo_registro", None), viva=False)

    @staticmethod
    def para(man):
        pass

    def quieto(self):
        pass


# ------------------------------------------------------------------------------------------------ comprobación de cada cruce
def juzga_registro(ruta, etiqueta):
    """Las comprobaciones de integridad del registro de UNA travesía (las de comprueba_cruce, y las mismas para un cruce
    terminado y cortado, A20 §1). → (codigo | None, motivo | None, huella de la configuración de la pila | None)."""
    codigo = motivo = huella = None
    try:
        r = json.load(open(ruta))
        git = r.get("git") if isinstance(r.get("git"), dict) else {}
        env = {k: v for k, v in (r.get("env_g1") or {}).items() if k != "G1_ARM"}
        huella = hashlib.sha256(json.dumps(env, sort_keys=True).encode()).hexdigest()[:12]
        if r.get("arm") != etiqueta:
            codigo, motivo = "registro_otra_etiqueta", "el registro no es de esta etiqueta"
        elif str(env.get("G1_DOOR_ENGAGE")) != "0":
            codigo, motivo = "rutina_encendida", "la travesía no llevaba la rutina de puerta apagada"
        elif git.get("sha") != "d880bab":
            codigo, motivo = "pila_no_d880bab", "la pila no era d880bab"
        elif huella != HUELLA_PILA:
            codigo, motivo = "config_pila_distinta", "la configuración de la pila no es la de la fase 10 (huella %s)" % huella
    except Exception as ex:                                  # noqa: BLE001
        codigo, motivo = "registro_ilegible", "registro ilegible (%s)" % type(ex).__name__
    return codigo, motivo, huella


def comprueba_cruce(sim, reg):
    """ADENDA_CALIBRACION.md 3, ADENDA_FASE13.md 6 y 7 y ADENDA_FASE13_2.md 1. Una travesía tiene que dejar su registro copiado, con la
    rutina de puerta apagada (env_g1.G1_DOOR_ENGAGE = 0), la pila d880bab y la configuración de la pila de la fase 10 (huella de env_g1
    sin G1_ARM); si no, el ensayo es un fallo del sistema, no cuenta y se repite al relanzar.
      · Si hay registro pero no se pudo resumir, se usa su copia (se apunta su nombre en cruce.fichero) y se comprueba igual.
      · EXCEPCIÓN: si no dejó registro, acabó con el código del tope (124 o 137 de humo_travesia.sh), duró 150 s o más desde la
        decisión y el simulador contestó al cerrarla, NO se repite: se marca cortada_sin_registro y cuenta como «cruza y falla».
    RONDA 3 (regla escrita de atribución): cada motivo se registra con su código (motivo_codigo) y lo juzga atribuye(): los de
    integridad (registro de otra etiqueta, rutina encendida, pila que no es d880bab, configuración de la pila distinta) son I2,
    atribuibles; sin registro, viva al cerrarla, registro ilegible y cortada NO son independientes: cuentan como cruza y falla."""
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
    if f and (fin.get("registro") or {}).get("nombre") == f:      # M2 de la recomprobación 3: la huella de la copia del registro,
        cr["registro_sha256"] = fin["registro"].get("sha256")     # para que el análisis recalcule dmin con dist_marco.py sobre ÉSA
    codigo = motivo = huella = None
    if cr.get("estado") == "SIGUE_VIVA":
        codigo, motivo = "travesia_viva", "la travesía seguía viva al cerrarla"
    elif not f:
        if rc in (124, 137) and dur is not None and dur >= TOPE_TRAVESIA_S and cr.get("fin_mapa") is not None:
            cr["cortada_sin_registro"] = True
            return dict(reg, cruce=cr, motivo_codigo="cortada_sin_registro",
                        motivo_fin="cortada por el tope de 150 s sin registro (código %s, %.0f s): cuenta como cruza y falla "
                                   "(ADENDA_FASE13.md 7)" % (rc, dur))
        codigo, motivo = "sin_registro", "la travesía no dejó registro (código %s, %s s, simulador al cerrar: %s)" % (
            rc, cr["dur_cruce_s"], "sí" if cr.get("fin_mapa") is not None else "no")
    else:
        codigo, motivo, huella = juzga_registro(os.path.join(sim.sal_trav, "registros", f),
                                                sim.ultima.etiqueta if sim.ultima is not None else None)
    cr["huella_pila"] = huella
    if codigo is None:
        return dict(reg, cruce=cr)
    return dict(reg, cruce=cr, motivo_codigo=codigo, motivo_fin=motivo)


def atribuye(reg, AT):
    """La regla escrita de atribución (comun/atribucion.clasifica_ensayo) sobre el episodio: atribuible → resultado SISTEMA y
    sistema True (fuera de toda tasa; se repite una vez); no independiente → puntúa por lo que pasó (cruce fallido o Abort)."""
    a = AT.clasifica_ensayo(reg)
    reg = dict(reg, atribucion=a)
    if a["atribuible"]:
        reg.update(sistema=True, resultado_supervisor=reg.get("resultado"), resultado="SISTEMA",
                   motivo_fin="%s · atribuible (%s): se repite una vez" % (reg.get("motivo_fin"), a["motivo"]))
    else:
        reg["sistema"] = False
        if a["puntua"] == "abort" and reg.get("resultado") != "Abort":
            reg.update(resultado_supervisor=reg.get("resultado"), resultado="Abort")
        elif a["puntua"] == "cruce_fallido":
            reg.update(resultado="Cross")
    return reg


def ensayo(pol, planta, mapa, cfg, rango, sim, seco, AT, pose, marca=None):
    """UN ensayo: poner el robot en la condición, el episodio, la comprobación del cruce (de verdad) y la regla escrita de
    atribución (e). → (lo de poner el robot, el episodio ya juzgado). Cada parada lleva su motivo, registrado en el momento:
    no se pudo poner (I1); una excepción antes de la primera decisión (I1); una excepción después (no independiente: cruce
    fallido si había empezado a cruzar, Abort si no); lo de comprueba_cruce; y lo que registró el episodio."""
    try:
        ini = planta.prepara(pose)
    except Exception as ex:                                  # noqa: BLE001  (poner el robot falló: antes de decidir)
        ini = dict(ok=False, motivo="sistema", detalle="%s: %s" % (type(ex).__name__, str(ex)[:160]))
    if not ini.get("ok"):
        reg = dict(resultado="SISTEMA", decisiones=[], motivo_codigo="no_se_pudo_poner",
                   motivo_fin="no se pudo poner el robot en la condición")
    else:
        try:
            reg = SU.episodio(pol, planta, mapa, cfg, rango, marca=marca)
        except SU.ErrorEpisodio as ex:                       # un fallo nuestro no tira el bucle; la regla mira cuándo fue
            parcial = ex.reg
            antes = not parcial.get("decisiones")
            reg = dict(parcial, resultado="Cross" if parcial.get("cruce_iniciado") else ("SISTEMA" if antes else "Abort"),
                       motivo_codigo="excepcion_antes_de_decidir" if antes else "excepcion_tras_decidir",
                       motivo_fin="excepción en el episodio (fase %s): %s" % (parcial.get("fase"), ex))
        if marca is not None and reg.get("resultado") == "Cross" and reg.get("cruce_iniciado") and not reg.get("motivo_codigo"):
            marca.terminado(reg.get("cruce"), sim.registro_de_la_ultima())       # A20 §1: antes de comprobar el cruce
        if not seco and reg.get("resultado") == "Cross" and not reg.get("motivo_codigo"):
            try:
                reg = comprueba_cruce(sim, reg)
            except Exception as ex:                          # noqa: BLE001
                reg = dict(reg, motivo_codigo="excepcion_tras_decidir",
                           motivo_fin="excepción al comprobar el cruce: %s: %s" % (type(ex).__name__, str(ex)[:160]))
    return ini, atribuye(reg, AT)


def motivo_preregistro(ruta, sha_esperado):
    """Decisión 16 (la misma regla que relevo/mantle_r3.motivo_preregistro): None si el preregistro existe, está en sólo lectura
    y tiene el sha256 fijado; si no, el motivo. sha_esperado None = no congelado."""
    if sha_esperado is None:
        return "el preregistro no está congelado (comun/entradas.PREREGISTRO_SHA es None): no se corre de verdad"
    if not os.path.isfile(ruta):
        return "no existe el preregistro %s" % ruta
    if os.stat(ruta).st_mode & 0o222:
        return "el preregistro %s no está en sólo lectura" % ruta
    if sha(ruta) != sha_esperado:
        return "el preregistro %s no tiene el sha256 fijado (%s…)" % (ruta, str(sha_esperado)[:16])
    return None



# ------------------------------------------------------------------------------------------------ A19 §1 y §3: marcas, filas y cerrojo
def escribe_duradero(ruta, texto):
    """El fichero entero, de forma atómica y DURADERA: temporal, fsync, rename y fsync de la carpeta."""
    d = os.path.dirname(ruta)
    tmp = os.path.join(d, ".%s.%d.tmp" % (os.path.basename(ruta), os.getpid()))
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(texto)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)
    fd = os.open(d, os.O_RDONLY)
    try:
        os.fsync(fd)
    finally:
        os.close(fd)


def anade_fila(ruta, fila):
    """Una fila más en ensayos.jsonl, con fsync (A19 §1)."""
    with open(ruta, "a", encoding="utf-8") as fo:
        fo.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")
        fo.flush()
        os.fsync(fo.fileno())


RX_CLASE_ERROR = re.compile(r"^([a-z0-9_]+)(?::|$)")         # la clase de un error del relevo (= atribucion.RX_CLASE)


class Marca:
    """A19 §1: la marca duradera de UN ensayo, antes de su primera decisión. Fases: «antes_de_decidir» →
    «tras_la_primera_decision» (al llegar la primera) → «cruce_iniciado» (al empezar el cruce). Sólo códigos e ids: de cada
    decisión, su número, su frontera, su petición y su acción; nada de lo que escribió el modelo."""
    FASES = ("antes_de_decidir", "tras_la_primera_decision", "cruce_iniciado", "cruce_terminado")

    def __init__(self, sal, fila_base):
        os.makedirs(os.path.join(sal, "marcas"), exist_ok=True)
        self.ruta = os.path.join(sal, "marcas", fila_base["etiqueta"] + ".json")
        if os.path.exists(self.ruta):
            raise Parar("ya hay una marca %s: una marca no se pisa (A19 §1). Para salir: relanza (la etiqueta lleva la hora del "
                        "lanzamiento y la del relanzamiento será otra); si se repite, se pregunta" % self.ruta, 14)
        self.d = dict(fila_base, fase="antes_de_decidir", decisiones=[], t_marca=time.strftime("%F %T %Z"))
        self._escribe()

    def _escribe(self):
        escribe_duradero(self.ruta, json.dumps(self.d, ensure_ascii=False, default=str))

    def decision(self, d):
        rv = d.get("relevo") if isinstance(d.get("relevo"), dict) else {}
        m = RX_CLASE_ERROR.match(str(d.get("error") or ""))
        self.d["decisiones"].append(dict({k: d.get(k) for k in ("k", "frontera", "peticion_id", "accion")},
                                         relevo_estado=rv.get("estado"), error_clase=m.group(1) if m else None))
        if self.d["fase"] == "antes_de_decidir":
            self.d["fase"] = "tras_la_primera_decision"
        self._escribe()

    def cruce(self):
        self.d["fase"] = "cruce_iniciado"
        self._escribe()

    def terminado(self, cruce, info):
        """A20 §1: el cruce terminó; con el nombre y la huella de su registro (o None) y el estado con que lo dejó la planta."""
        cr = cruce if isinstance(cruce, dict) else {}
        self.d.update(fase="cruce_terminado", registro=(info or {}).get("registro"), travesia_viva=(info or {}).get("viva"),
                      cruce_estado=cr.get("estado"))
        self._escribe()


class Parar(Exception):
    def __init__(self, motivo, codigo):
        super().__init__(motivo)
        self.codigo = codigo


def lee_filas(ruta):
    """ensayos.jsonl → filas. A19 §1: una ÚLTIMA línea a medias se aparta (ensayos_linea_a_medias_<hora>.txt, tal cual) y el
    fichero se reescribe sin ella, de forma duradera; se informa y no se lee. Una línea rota que no es la última: Parar (14).
    → (filas, aviso | None)."""
    if not os.path.exists(ruta):
        return [], None
    crudo = open(ruta, encoding="utf-8", errors="replace").read()
    lineas = crudo.split("\n")
    filas, aviso = [], None
    llenas = [i for i, l in enumerate(lineas) if l.strip()]
    for i in llenas:
        try:
            filas.append(json.loads(lineas[i]))
        except ValueError:
            if i != llenas[-1]:
                raise Parar("la línea %d de %s está rota y no es la última: no encaja en ninguna rama (A19 §1, A20). Para salir, "
                            "lo decide la coordinación: copia esa línea a un fichero aparte, quítala de ensayos.jsonl y relanza; "
                            "su ensayo, si tiene marca, recibe entonces la fila de su marca" % (i + 1, ruta), 14)
            aparte = os.path.join(os.path.dirname(ruta), "ensayos_linea_a_medias_%s.txt" % time.strftime("%Y%m%d_%H%M%S"))
            escribe_duradero(aparte, lineas[i])
            escribe_duradero(ruta, "".join(json.dumps(f, ensure_ascii=False, default=str) + "\n" for f in filas))
            aviso = ("la última línea de ensayos.jsonl estaba a medias (%d caracteres): se aparta en %s, no se lee (A19 §1)"
                     % (len(lineas[i]), aparte))
    return filas, aviso


def fila_de_marca(m, AT, sal):
    """A19 §1 y A20: la fila de un ensayo con marca y sin fila, por la regla escrita (comun/atribucion.corte). En
    «cruce_terminado», su registro se juzga como el de cualquier cruce (juzga_registro), salvo en seco con el simulador de
    juguete, donde ningún cruce se comprueba: allí sólo que esté y case con su huella. → fila | Parar(14)."""
    fase = m.get("fase")
    for k in ("etiqueta", "condicion", "politica", "orden", "intento", "conjunto", "seco", "gemelo"):
        if k not in m:
            raise Parar("la marca %s no lleva «%s»: no encaja en ninguna rama. Para salir, lo decide la coordinación: completa "
                        "la marca a mano (de la etiqueta salen la condición, la política y el intento) y relanza"
                        % (m.get("etiqueta"), k), 14)
    juicio, cruce = None, None
    if fase == "cruce_terminado":
        info = m.get("registro") or {}
        ruta = os.path.join(sal, "travesias", "registros", os.path.basename(str(info.get("nombre") or "")))
        if m.get("travesia_viva") or m.get("cruce_estado") == "SIGUE_VIVA":
            juicio = "travesia_viva"
        elif not info.get("nombre") or not os.path.isfile(ruta):
            juicio = "sin_registro"
        elif sha(ruta) != info.get("sha256"):
            juicio = "registro_ilegible"                  # no casa con la huella que apuntó la marca: no se lee
        elif not (m["seco"] and not m["gemelo"]):
            juicio = juzga_registro(ruta, m["etiqueta"])[0]
        cruce = dict(fichero=info.get("nombre"), registro_sha256=info.get("sha256"), estado=m.get("cruce_estado"),
                     reconstruido_de_la_marca=True)
    regla = AT.corte(fase, m.get("decisiones") or [], juicio)
    if regla is None:
        raise Parar("la marca %s tiene la fase %r, que no encaja en ninguna rama (A19 §1, A20). Para salir, lo decide la "
                    "coordinación: escribe en la marca una de las fases %s y relanza" % (m.get("etiqueta"), fase,
                                                                                        ", ".join(AT.FASES_CORTE)), 14)
    reg = dict(politica=m.get("politica"), decisiones=[], n_recolocaciones=None, colocaciones=[], sistema=False,
               fase="cortado", cortado_por_la_muerte_del_bucle=True, marca_fase=fase, **regla)
    if cruce is not None:
        reg["cruce"] = cruce
    reg["motivo_fin"] = "el bucle murió (marca en «%s»): %s" % (fase, "fila por su registro (A20 §1)" if fase == "cruce_terminado"
                                                               else "fila por la A19 §1 y la A20")
    reg = atribuye(reg, AT)
    return dict(conjunto=m["conjunto"], seco=m["seco"], gemelo=m["gemelo"], condicion=m["condicion"], politica=m["politica"],
                orden=m["orden"], intento=m["intento"], etiqueta=m["etiqueta"], inicio=None, episodio=reg,
                atribucion=reg["atribucion"], planta=None, limpio=None, t_pared_s=None, hora=time.strftime("%F %T %Z"),
                cortado_por_la_muerte_del_bucle=True, decisiones_de_la_marca=m.get("decisiones") or [], marca_fase=fase)


def cierra_cortados(sal, filas_ruta, AT):
    """A19 §1, al relanzar: la última línea a medias, aparte; y cada marca sin fila, su fila (en el orden de las marcas). →
    (filas, avisos)."""
    filas, aviso = lee_filas(filas_ruta)
    avisos = [aviso] if aviso else []
    hechas = {f.get("etiqueta") for f in filas}
    d = os.path.join(sal, "marcas")
    marcas = []
    if os.path.isdir(d):
        for n in sorted(os.listdir(d)):
            if n.endswith(".json") and not n.startswith("."):
                try:
                    marcas.append(json.load(open(os.path.join(d, n), encoding="utf-8")))
                except ValueError:
                    raise Parar("la marca %s no se lee: no encaja en ninguna rama (A19 §1, A20). Para salir, lo decide la "
                                "coordinación: rehaz la marca a mano con su fase y relanza" % n, 14)
    for m in sorted(marcas, key=lambda x: x.get("t_marca") or ""):
        if m.get("etiqueta") in hechas:
            continue
        fila = fila_de_marca(m, AT, sal)
        anade_fila(filas_ruta, fila)
        filas.append(fila)
        hechas.add(fila["etiqueta"])
        avisos.append("ensayo cortado sin fila: %s · %s · %s: se puntúa por la A19 §1 y la A20 (%s; %s)" % (
            m["etiqueta"], m["condicion"].get("id"), m["politica"], m.get("fase"),
            ("%s, atribuible: %s" % (fila["atribucion"].get("motivo"), "se repite una vez" if fila["atribucion"].get("motivo") != "I4"
                                     else "no cuenta como intento")) if fila["atribucion"].get("atribuible")
            else "%s, %s" % (fila["episodio"].get("resultado"), fila["atribucion"].get("puntua"))))
    return filas, avisos


def peticiones_sin_fila(relevo_dir, filas):
    """A19 §1: los ids de las peticiones del relevo que ninguna fila nombra (ni en sus decisiones ni en las de su marca)."""
    if not os.path.isdir(relevo_dir):
        return []
    nombradas = {d.get("peticion_id") for f in filas for d in ((f.get("episodio") or {}).get("decisiones") or [])
                 + (f.get("decisiones_de_la_marca") or [])}
    return sorted(n[len(RV.PREFIJO_PETICION):-5] for n in os.listdir(relevo_dir)
                  if n.startswith(RV.PREFIJO_PETICION) and n.endswith(".json") and n[len(RV.PREFIJO_PETICION):-5] not in nombradas)


def toma_cerrojo(sal):
    """A19 §3: UN SOLO BUCLE A LA VEZ sobre estas salidas. → ruta del cerrojo | Parar(13)."""
    ruta = os.path.join(sal, "BUCLE.lock")
    try:
        fd = os.open(ruta, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
    except FileExistsError:
        try:
            info = json.load(open(ruta, encoding="utf-8"))
        except (OSError, ValueError):
            info = {}
        pid = info.get("pid")
        vivo = False
        if isinstance(pid, int):
            try:
                os.kill(pid, 0)
                vivo = True
            except ProcessLookupError:
                vivo = False
            except PermissionError:
                vivo = True
        if vivo:
            raise Parar("otro bucle (PID %s, desde %s) corre sobre %s: no se lanzan dos a la vez (A19 §3). Si ese PID no es un "
                        "fase13c_g1sim.py («ps -p %s -o args»: un PID reutilizado), el cerrojo es viejo: quítalo con «rm %s» y "
                        "relanza" % (pid, info.get("desde"), sal, pid, ruta), 13)
        raise Parar("hay un cerrojo VIEJO en %s (PID %s, desde %s; ese proceso ya no vive). Si no hay ningún bucle corriendo "
                    "(compruébalo con «ps -p %s» y «ps aux | grep fase13c»), quítalo a mano con «rm %s» y relanza (A19 §3)"
                    % (ruta, pid, info.get("desde"), pid, ruta), 13)
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        f.write(json.dumps({"pid": os.getpid(), "desde": time.strftime("%F %T %Z"), "host": os.uname().nodename}))
        f.flush()
        os.fsync(f.fileno())
    return ruta


def _sigterm(signum, frame):
    raise KeyboardInterrupt("SIGTERM")             # A19 §3: como un Ctrl+C, para que la limpieza (finally) se haga


# ------------------------------------------------------------------------------------------------ ronda 3: comun/ y condiciones
def humo_comun(CM, mapa, c, L, K):
    """Antes del primer ensayo: una base y una puerta (con rol null) en la pose de la primera condición, sin relevo. Sólo
    comprueba que comun/ casa con el runtime; si no, se para aquí y no a mitad de la prueba."""
    lc, rc = mapa.lados_puerta(c["d"], c["l"], c["th"])
    e = dict(est_d=c["d"], est_l=c["l"], est_theta=c["th"], left_clearance=lc, right_clearance=rc, approach_velocity=0.0,
             angular_velocity=0.0, **COV)
    lect, can = P3.lecturas_canales(e)
    b = CM.base(0, lect, can, L, K)
    p, det = CM.puerta(dict(rol=None, participante=None, modo=None, objetivo=None, motivo="humo del runtime"), b, L, K,
                       P3.canales_en(mapa, e))
    if p != {"veredicto": "admitida", "codigo": None}:
        raise ValueError("la puerta no admite una decisión con rol null sobre su propia base: %s (%s)" % (p, det))
    return dict(comun=CM.describe(), condicion=c["id"], candidatos=len(b["candidatos"]), puerta_rol_null=p,
                huellas_en_la_base=[b["liberacion_sha"], b["calibracion_sha"]])


def lee_condiciones(ruta):
    C = json.load(open(ruta))["condiciones"]
    mal = [c.get("id") for c in C if not (isinstance(c.get("id"), str) and all(isinstance(c.get(k), (int, float)) for k in ("d", "l", "th"))
                                          and sorted(c.get("orden") or []) == sorted(POLITICAS))]
    ids = [c.get("id") for c in C]
    if mal or len(set(ids)) != len(ids):
        raise ValueError("condiciones mal formadas (id, d, l, th y orden = %s una vez cada una): %s" % (list(POLITICAS), mal or "ids repetidos"))
    return C


# ------------------------------------------------------------------------------------------------ bucle
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--conjunto", choices=("ronda3",), required=True)
    ap.add_argument("--acta-sha", required=True, help="sha256 de ACTA_R3.json, tecleado (el del MANIFIESTO)")
    ap.add_argument("--seco", action="store_true")
    ap.add_argument("--solo", help="sólo estas condiciones, separadas por comas (p. ej. C01,C02)")
    for x in ("--relevo", "--salidas", "--condiciones", "--liberacion", "--calibracion", "--comun"):
        ap.add_argument(x, help="sólo con --seco: en una corrida de verdad sale del acta o del contrato")
    ap.add_argument("--tope-relevo-s", type=float, help="sólo con --seco (de verdad, TOPE_RELEVO_S)")
    ap.add_argument("--latido-max-s", type=float, help="sólo con --seco (de verdad, LATIDO_MAX_S)")
    ap.add_argument("--gemelo", action="store_true", help="sólo con --seco: el ENSAYO con el gemelo de verdad (ver arriba)")
    ap.add_argument("--cierra", action="store_true", help="A19 §1: sólo la puesta al día de las salidas (la línea a medias, "
                    "las marcas sin fila) y las peticiones sin fila; no corre ningún ensayo")
    a = ap.parse_args()
    if a.gemelo:
        falta_g = [x for x in ("relevo", "salidas", "condiciones", "liberacion", "calibracion") if getattr(a, x) is None]
        if not a.seco or falta_g:
            print("PARAR: --gemelo sólo con --seco y con --relevo, --salidas, --condiciones, --liberacion y --calibracion "
                  "(faltan: %s)" % ", ".join(falta_g)); return 2
        if os.path.realpath(os.path.expanduser(a.relevo)) == os.path.realpath(os.path.expanduser(RELEVO_CONTRATO)) or \
                os.path.realpath(a.salidas).startswith(os.path.realpath(os.path.join(AQUI, "salidas"))):
            print("PARAR: --gemelo no usa la carpeta del relevo ni las salidas de la prueba"); return 2
    if a.seco and not a.relevo:
        print("PARAR: --seco exige --relevo, una carpeta del relevo propia (A20 §5): sin ella se usaría la de la prueba"); return 2
    if a.seco and os.path.realpath(os.path.expanduser(a.relevo)) == os.path.realpath(os.path.expanduser(RELEVO_CONTRATO)):
        print("PARAR: --seco no usa la carpeta del relevo de la prueba (%s) (A20 §5)" % RELEVO_CONTRATO); return 2
    solo_seco = [x for x in ("relevo", "salidas", "condiciones", "liberacion", "calibracion", "comun", "tope_relevo_s",
                             "latido_max_s")
                 if getattr(a, x) is not None]
    if solo_seco and not a.seco:
        print("PARAR: %s sólo con --seco; de verdad, todo sale del acta y del contrato" % ", ".join(solo_seco)); return 2
    try:
        A, huecos = AR.comprueba(AQUI, os.path.join(AQUI, AR.NOMBRE), a.acta_sha)            # (d)
    except AR.Rechazo as ex:
        print("PARAR: %s" % ex); return 2
    if huecos and not a.seco:
        print("PARAR: el acta tiene huecos (%s): sin rellenarlos y reescribir el acta sólo se corre en seco" % ", ".join(huecos)); return 8

    def entrada(k, arg):
        return os.path.abspath(arg) if (a.seco and arg) else os.path.join(AQUI, A["entradas"][k]["fichero"])
    cond_ruta, lib_ruta, cal_ruta = entrada("condiciones", a.condiciones), entrada("liberacion", a.liberacion), entrada("calibracion", a.calibracion)
    comun_dir = os.path.abspath(a.comun) if (a.seco and a.comun) else os.path.join(AQUI, A["comun"]["carpeta"])
    falta = [r for r in (cond_ruta, lib_ruta, cal_ruta) if not os.path.isfile(r)] + ([] if os.path.isdir(comun_dir) else [comun_dir])
    if falta:
        print("PARAR: no existen %s" % ", ".join(falta)); return 2
    marcas = {k: FA.marca(r) for k, r in (("condiciones", cond_ruta), ("liberacion", lib_ruta), ("calibracion", cal_ruta))}
    if any(marcas.values()) and not a.seco:
        print("PARAR: entradas marcadas como falsas o sintéticas: %s" % {k: m for k, m in marcas.items() if m}); return 2
    assert sha(MARCO_JSON) == MARCO_SHA, "el marco del simulador no es el aprobado"
    assert sha(RANGO_D2A[0]) == RANGO_D2A[1], "el rango no es el de la ronda 2"
    cfg = CF.valores(json.load(open(CFG)))
    if cfg["max_recolocaciones"] != 2:
        print("PARAR: max_recolocaciones = %s; el plan dice 2 (de 1 a 3 fronteras)" % cfg["max_recolocaciones"]); return 2
    rango = json.load(open(RANGO_D2A[0]))["rango"]
    nav, lector = HG.mapa_oficina(NAV)                                                         # (a)
    if HG.sha_celdas(nav) != A["mapa_celdas"]["sha256"] or tuple(A["mapa_celdas"]["huella_g1_m"]) != HG.HUELLA_G1:
        print("PARAR: las celdas del mapa leídas con %s no son las del acta (o la caja del G1 no es la del acta)" % lector); return 2
    mapa = HG.MapaHuella(nav, HG.HUELLA_G1, "G1")              # la MISMA para la planta (estado y guarda) y el supervisor (colocable)
    marco = MG.marco("AB", ruta=MARCO_JSON, sha=MARCO_SHA)
    B1, _, _ = CA.carga("B1", [], cfg, rango, rango_ruta=RANGO_D2A[0], estricto=False)
    L, K = json.load(open(lib_ruta)), json.load(open(cal_ruta))                               # (b)
    L_sha, K_sha = sha(lib_ruta), sha(cal_ruta)
    if K.get("clase") != "S3" or K.get("liberacion_sha") != P3.sha_canon(L):              # la huella de comun: JSON canónico
        print("PARAR: la calibración no es de S3 o no es de esta liberación (liberacion_sha %s; la liberación es %s)" % (
            K.get("liberacion_sha"), P3.sha_canon(L))); return 2
    try:
        C = lee_condiciones(cond_ruta)
        if a.gemelo:                                         # ninguna condición del ensayo cerca de las de la prueba
            prueba_c = lee_condiciones(os.path.join(AQUI, A["entradas"]["condiciones"]["fichero"]))
            cerca = [(c["id"], q["id"]) for c in C for q in prueba_c
                     if abs(c["d"] - q["d"]) < 0.02 and abs(c["l"] - q["l"]) < 0.02 and abs(c["th"] - q["th"]) < 2.0]
            if cerca or os.path.realpath(cond_ruta) == os.path.realpath(os.path.join(AQUI, A["entradas"]["condiciones"]["fichero"])):
                print("PARAR: --gemelo con condiciones de la prueba o cerca de ellas: %s" % cerca[:3]); return 2
        if a.solo:
            C = [c for c in C if c["id"] in a.solo.split(",")]
        CM = P3.Comun(comun_dir)
        humo = humo_comun(CM, mapa, C[0], L, K)
        DOM = CM.dominio()                                                                  # (g)
    except Exception as ex:                                  # noqa: BLE001
        print("PARAR: comun/ o las condiciones no casan con el runtime: %s: %s" % (type(ex).__name__, str(ex)[:300])); return 9
    margen = CM.E.MARGEN_PUERTA["S3"]                                                        # (i)
    if tuple(TOL_COLOCA) != tuple(CM.E.TOL_COLOCA_G1) or margen["d"] < TOL_COLOCA[0] or margen["l"] < TOL_COLOCA[0] \
            or margen["theta_deg"] < TOL_COLOCA[1]:
        print("PARAR: TOL_COLOCA %s no es la de comun/ (%s) o el margen de la puerta (%s) es menor" % (
            TOL_COLOCA, CM.E.TOL_COLOCA_G1, margen)); return 2
    prereg = motivo_preregistro(os.path.join(AQUI, CM.E.PREREGISTRO_NOMBRE), CM.E.PREREGISTRO_SHA)   # (h)
    if not a.seco:
        if not DOM["aprobado"]:
            print("PARAR: el dominio del objetivo no está aprobado (comun/dominio_objetivo.json): no se corre de verdad"); return 10
        if prereg:
            print("PARAR: %s" % prereg); return 11
    relevo_dir = os.path.abspath(a.relevo) if (a.seco and a.relevo) else os.path.expanduser(RELEVO_CONTRATO)
    tope_relevo = a.tope_relevo_s if (a.seco and a.tope_relevo_s) else TOPE_RELEVO_S
    latido_max = a.latido_max_s if (a.seco and a.latido_max_s) else LATIDO_MAX_S
    R = RV.Relevo(relevo_dir, tope_relevo, PASO_RELEVO_S, latido_max_s=latido_max)
    hu = RV.huerfanas(relevo_dir)
    if hu and a.seco:
        print("AVISO (seco): %d peticiones sin respuesta en %s (%s…): muévelas fuera antes de lanzar, o el relevo las contestará"
              % (len(hu), relevo_dir, ", ".join(hu[:3])))
    # (de verdad, la parada por las peticiones sin respuesta va DESPUÉS de puntuar los cortados y de informar de las peticiones
    #  sin fila (A19 §1), para que quede dicho qué ensayo las dejó antes de apartarlas; con --cierra no se para)

    sal = os.path.abspath(a.salidas) if (a.seco and a.salidas) else os.path.join(AQUI, "salidas", a.conjunto + ("_seco" if a.seco else ""))
    os.makedirs(sal, exist_ok=True)
    try:
        cerrojo = toma_cerrojo(sal)                                                     # A19 §3
    except Parar as ex:
        print("PARAR: %s" % ex); return ex.codigo
    signal.signal(signal.SIGTERM, _sigterm)
    signal.signal(signal.SIGHUP, _sigterm)                                          # un corte de ssh, igual
    try:
        return _bucle(a, A, huecos, sal, cond_ruta, lib_ruta, cal_ruta, comun_dir, marcas, cfg, rango, nav, lector, mapa, marco,
                      B1, L, K, L_sha, K_sha, C, CM, humo, DOM, margen, prereg, relevo_dir, tope_relevo, latido_max, R, hu)
    finally:
        try:
            os.remove(cerrojo)
        except OSError:
            pass


def _bucle(a, A, huecos, sal, cond_ruta, lib_ruta, cal_ruta, comun_dir, marcas, cfg, rango, nav, lector, mapa, marco, B1, L, K,
           L_sha, K_sha, C, CM, humo, DOM, margen, prereg, relevo_dir, tope_relevo, latido_max, R, hu):
    sim = (SimuladorDeJuguete if (a.seco and not a.gemelo) else Simulador)(os.path.join(sal, "travesias"), marco)
    filas_ruta = os.path.join(sal, "ensayos.jsonl")
    intentos = {}; sistema_total = 0                         # (e): las filas de cada pareja condición-política, en orden
    mezcla = CM.E.mezcla_de_actas(sal, a.acta_sha)                                    # A24 §3 y §5: antes de nada
    if mezcla:
        print("PARAR: %s" % mezcla); return 15
    try:
        previas, avisos = cierra_cortados(sal, filas_ruta, CM.AT)                     # A19 §1: antes de nada
    except Parar as ex:
        print("PARAR: %s" % ex); return ex.codigo
    for x in avisos:
        print("AVISO (A19 §1): %s" % x, flush=True)
    sin_fila = peticiones_sin_fila(relevo_dir, previas)
    if sin_fila:
        print("AVISO (A19 §1): %d petición(es) del relevo que ninguna fila nombra (llamadas sin ensayo que las cuente): %s"
              % (len(sin_fila), ", ".join(sin_fila[:10])), flush=True)
    if a.cierra:
        print(json.dumps({"cierra": True, "filas": len(previas), "avisos": avisos, "peticiones_sin_fila": sin_fila,
                          "peticiones_sin_respuesta": hu}, ensure_ascii=False))
        return 0
    if hu and not a.seco:
        print("PARAR: %d peticiones sin respuesta en %s (%s…): muévelas fuera antes de lanzar, o el relevo las contestará "
              "(las que ninguna fila nombra quedan dichas arriba)" % (len(hu), relevo_dir, ", ".join(hu[:3])))
        return 7
    for j in previas:
        if "atribucion" not in j:                           # una fila de antes de la regla: se juzga con la regla
            j["atribucion"] = CM.AT.clasifica_ensayo(j.get("episodio") or {})
        intentos.setdefault((j["condicion"]["id"], j["politica"]), []).append(j)
        sistema_total += 1 if (j["atribucion"].get("atribuible")
                               and j["atribucion"].get("motivo") != "I4") else 0   # el tope cuenta también los de antes
        #                                                                      (sin las paradas del relevo: I4 para el bucle)
    if sistema_total > MAX_SISTEMA:
        print("PARAR: ya hay %d fallos del sistema, más de %d en total: se pregunta (ADENDA_PRUEBA_R2.md 1)" % (sistema_total, MAX_SISTEMA))
        return 5
    cabecera = dict(conjunto=a.conjunto, seco=a.seco, gemelo=a.gemelo, ronda=3, acta=dict(fichero=AR.NOMBRE, sha256=a.acta_sha, huecos=huecos),
                    sistema_previos=sistema_total, politicas=list(POLITICAS),
                    condiciones=dict(ruta=cond_ruta, sha256=sha(cond_ruta), n=len(C), solo=a.solo, marca_falsa=marcas["condiciones"]),
                    liberacion=dict(ruta=lib_ruta, sha256=L_sha, huella_canonica=P3.sha_canon(L), marca_falsa=marcas["liberacion"]),
                    calibracion=dict(ruta=cal_ruta, sha256=K_sha, huella_canonica=P3.sha_canon(K), marca_falsa=marcas["calibracion"]),
                    comun=dict(humo, arbol=AR.arbol(comun_dir)),
                    dominio=dict(aprobado=DOM["aprobado"], region=DOM["region"], fuente=DOM["fuente"]),
                    preregistro=dict(fichero=CM.E.PREREGISTRO_NOMBRE, sha_fijado=CM.E.PREREGISTRO_SHA, motivo=prereg),
                    tol_coloca=list(TOL_COLOCA), margen_puerta=margen,
                    atribucion=dict(regla_sha256=hashlib.sha256(CM.AT.REGLA.encode("utf-8")).hexdigest(),
                                    independientes=CM.AT.INDEPENDIENTES),
                    relevo=dict(carpeta=relevo_dir, tope_s=tope_relevo, paso_s=PASO_RELEVO_S, latido_max_s=latido_max,
                                huerfanas_al_arrancar=len(hu),
                                max_seguidos=MAX_RELEVO_SEGUIDOS),
                    huella=dict(cuerpo="G1", fondo_ancho_m=list(HG.HUELLA_G1), mapa=mapa.describe(), lector_mapa=lector,
                                sha_celdas=HG.sha_celdas(nav), memoria_de_disco=None),
                    rango=os.path.basename(RANGO_D2A[0]), huella_pila=HUELLA_PILA, marco=repr(marco), cov=COV, cfg={k: cfg[k] for k in (
                        "max_recolocaciones", "holgura_min", "sigma_pos_max", "sigma_yaw_max", "fuera_de_rango_no_cruza")},
                    python=sys.version.split()[0], inicio=time.strftime("%F %T %Z"))
    json.dump(cabecera, open(os.path.join(sal, "cabecera_%s.json" % time.strftime("%H%M%S")), "w"), indent=1, ensure_ascii=False, default=str)
    print(json.dumps(cabecera, ensure_ascii=False, default=str), flush=True)
    lanz = time.strftime("%H%M%S"); sistema_seguidos = 0; relevo_seguidos = 0
    for c in C:
        for k, p in enumerate(c["orden"]):
            while True:                                      # (e): el primer intento y, si fue atribuible, UNA repetición
                #                                              (un I4 no cuenta como intento: gobierna lo salta, T5)
                previos = intentos.setdefault((c["id"], p), [])
                _, estado = CM.AT.gobierna(previos)
                if estado in ("primero", "repeticion", "sin_dato"):
                    break
                n_intento = len(previos) + 1
                etiqueta = "R3_%s_%s_%s%s" % (c["id"], p.replace(".", "").replace("-", ""), lanz,
                                              "" if n_intento == 1 else "_r%d" % n_intento)       # única por lanzamiento e intento
                if p == "B1":
                    pol = B1
                elif p == "C2":
                    pol = P3.PoliticaC2Episodio(relevo=R, condicion=c["id"], etiqueta=etiqueta, dominio=DOM["region"])
                else:
                    pol = P3.PoliticaC3Episodio(relevo=R, condicion=c["id"], etiqueta=etiqueta, comun=CM, liberacion=L,
                                                calibracion=K, dominio=DOM["region"])
                planta = PlantaNav(marco=marco, mapa=mapa, incertidumbre=COV, lee_pose=sim.lee_pose, pon=sim.pon,
                                   lanza=sim.lanza(etiqueta), para=sim.para, tope_cruce_s=TOPE_PLANTA_S, tol_coloca=TOL_COLOCA,
                                   origen_incertidumbre="capacidad medida del G1 real parado: σ 0,01 m y 0,5° (Adrián, 30-nov 16:08)")
                t0 = time.time()
                try:
                    marca = Marca(sal, dict(conjunto=a.conjunto, seco=a.seco, gemelo=a.gemelo, condicion=c, politica=p, orden=k,
                                            intento=n_intento, etiqueta=etiqueta))            # A19 §1: antes de decidir
                except Parar as ex:
                    planta.cierra(); sim.quieto()
                    print("PARAR: %s" % ex); return ex.codigo
                try:
                    ini, reg = ensayo(pol, planta, mapa, cfg, rango, sim, a.seco and not a.gemelo, CM.AT, (c["d"], c["l"], c["th"]),
                                      marca)
                finally:
                    limpio = planta.cierra()                 # pase lo que pase (también con Ctrl+C): nada en marcha
                    sim.quieto()
                fila = dict(conjunto=a.conjunto, seco=a.seco, gemelo=a.gemelo, condicion=c, politica=p, orden=k, intento=n_intento,
                            etiqueta=etiqueta, inicio=ini, episodio=reg, atribucion=reg["atribucion"], planta=planta.resumen(),
                            limpio=limpio, t_pared_s=round(time.time() - t0, 1), hora=time.strftime("%F %T %Z"))
                anade_fila(filas_ruta, fila)                                                  # A19 §1: con fsync
                previos.append(fila)
                print("%s %s %-6s → %s · %s · %.0f s" % (fila["hora"], c["id"], p, reg.get("resultado"),
                                                         str(reg.get("motivo_fin"))[:70], fila["t_pared_s"]), flush=True)
                if not limpio:
                    print("PARAR: quedó una travesía viva que no se pudo cortar"); return 3
                if (reg.get("atribucion") or {}).get("motivo") == "I4":          # M-A: el relevo se paró o se cayó
                    print("PARAR: el relevo se paró o se cayó (I4: %s). Este ensayo no puntúa y se repite al relanzar, con el "
                          "relevo en marcha y una autorización nueva si hace falta" % reg["atribucion"].get("codigo")); return 12
                sistema_seguidos = sistema_seguidos + 1 if reg.get("sistema") else 0
                sistema_total += 1 if reg.get("sistema") else 0
                if sistema_total > MAX_SISTEMA:
                    print("PARAR: más de %d fallos del sistema (atribuibles) en total: se pregunta (ADENDA_PRUEBA_R2.md 1)"
                          % MAX_SISTEMA); return 5
                if sistema_seguidos >= 2:
                    print("PARAR: dos fallos del sistema (atribuibles) seguidos (%s)" % str(reg.get("motivo_fin"))[:120]); return 4
                for d in reg.get("decisiones") or []:
                    if isinstance(d.get("relevo"), dict):
                        relevo_seguidos = relevo_seguidos + 1 if P3.fallo_del_relevo(d) else 0
                if relevo_seguidos >= MAX_RELEVO_SEGUIDOS:
                    print("PARAR: %d llamadas seguidas sin respuesta útil del relevo (tope o error): se pregunta. Los ensayos ya "
                          "escritos quedan como están (contrato §7 y la regla de atribución)" % relevo_seguidos); return 6
    print("FIN %s" % time.strftime("%F %T %Z"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
