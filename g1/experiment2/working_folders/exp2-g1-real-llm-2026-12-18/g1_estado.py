#!/usr/bin/env python3
"""Lo que el conductor del G1 real lee de los ficheros de la pila · 18-dic-2026 · NUEVO (no es una pieza congelada).

No es tolerante: lo que no trae lo que tiene que traer, falla con un código (ErrorG1.codigo) y no se rellena con nada.
  · estado.json    lo que la pila parcheada (pila/parche_g1_real_llm.diff, esquema g1_door_decide/v2) deja escrito al quedar
                   CONGELADA y esperando: la pose del tic congelado, el evento door_frozen y la muestra de ese tic;
  · latido.json    la pose de AHORA mientras espera (para la relectura antes de ejecutar, M6);
  · acuse.json     lo que la pila hizo con la decisión;
  · el run         <fecha>_ours_B.json (g1_goto_run/v1): el tic congelado se localiza con la MISMA regla que el lector de la
                   puerta del 17-dic (gate/puerta_g1_brazo.corte_congelado: última muestra con t <= t del primer door_frozen).
Ni red, ni ssh, ni modelos. No lee campos de gobierno ni de política.
"""
import hashlib
import json
import math
import os

ESQUEMA = "g1_door_decide/v2"
COMMIT = "d880bab"
# variables G1_* que cambian de un episodio a otro y no son «la configuración de la pila» (como G1_ARM en fase13c_g1sim)
FUERA_DE_LA_HUELLA = ("G1_ARM", "G1_DOOR_DECIDE", "G1_DOOR_DECIDE_MAX", "G1_DOOR_DECIDE_LATIDO", "G1_DOOR_TARGET",
                      "G1_DOOR_TARGET_TOL")
CAMPOS_MUESTRA = ("t", "x", "y", "yaw", "spd", "phase")           # lo mínimo que tiene que traer la muestra congelada


class ErrorG1(Exception):
    def __init__(self, codigo, detalle=""):
        super().__init__("%s%s" % (codigo, (": " + detalle) if detalle else ""))
        self.codigo = codigo


def sha(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def _json(ruta, codigo):
    try:
        with open(ruta, "rb") as f:
            b = f.read()
        d = json.loads(b)
    except (OSError, ValueError):
        raise ErrorG1(codigo, "no se puede leer")
    if not isinstance(d, dict):
        raise ErrorG1(codigo, "no es un objeto")
    return d, hashlib.sha256(b).hexdigest()


def _num(*v):
    return all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v)


# ------------------------------------------------------------------------------------------------ el tic congelado de un run
def muestra_congelada(run):
    """(evento door_frozen, muestra del tic congelado) con la regla del lector de la puerta del 17-dic. Sin evento o sin
    muestra: ErrorG1("sin_tic_congelado"). No hay segundo intento con otro corte (el lector de la puerta sí lo tenía)."""
    fr = [e for e in run.get("events") or [] if e.get("kind") == "door_frozen"]
    if not fr:
        raise ErrorG1("sin_tic_congelado", "el run no trae ningún door_frozen")
    t = fr[0].get("t")
    prev = [s for s in run.get("samples") or [] if s.get("t") is not None and t is not None and s["t"] <= t + 1e-9]
    if not prev:
        raise ErrorG1("sin_tic_congelado", "no hay muestra en el tic congelado")
    return fr[0], prev[-1]


def lecturas_puerta(muestra, marco):
    """Las lecturas TAL COMO las da el lector de la puerta del 17-dic (redondeo 3, 3 y 1; spd; clearL_m y clearR_m de la
    muestra). Sólo para apuntarlas al lado del estado del bucle y poder casarlas con gate_log.jsonl."""
    L = {"d_m": None, "l_m": None, "theta_deg": None, "v_lineal": muestra.get("spd"),
         "holgura_izq_m": muestra.get("clearL_m"), "holgura_der_m": muestra.get("clearR_m")}
    if _num(muestra.get("x"), muestra.get("y"), muestra.get("yaw")):
        d, l, th = marco.a_puerta(muestra["x"], muestra["y"], muestra["yaw"])
        th = 180.0 if round(th, 1) == -180.0 else th
        L.update(d_m=round(d, 3), l_m=round(l, 3), theta_deg=round(th, 1))
    return L


# ------------------------------------------------------------------------------------------------ estado.json, latido, acuse
def lee_estado_json(ruta, etiqueta, objetivo=None):
    """estado.json de UNA parada. etiqueta: la G1_ARM de esa travesía. objetivo: (x, y, yaw) pedido, o None si la parada es
    la propia de la rutina. → dict(id, pose (x, y, yaw), evento, muestra, sha256, max_s, run, t_pared)."""
    d, h = _json(ruta, "estado_ilegible")
    if d.get("esquema") != ESQUEMA:
        raise ErrorG1("estado_otro_esquema")
    if d.get("arm") != etiqueta:
        raise ErrorG1("estado_otra_etiqueta")
    p, ev, m = d.get("pose"), d.get("evento"), d.get("muestra")
    if not (isinstance(d.get("id"), str) and d["id"]):
        raise ErrorG1("estado_sin_id")
    if not (isinstance(p, dict) and _num(p.get("x"), p.get("y"), p.get("yaw"))):
        raise ErrorG1("estado_sin_pose")
    if not (isinstance(ev, dict) and ev.get("kind") == "door_frozen" and _num(ev.get("t"))):
        raise ErrorG1("sin_tic_congelado", "estado.json no trae el door_frozen")
    if not (isinstance(m, dict) and all(k in m for k in CAMPOS_MUESTRA) and _num(m["t"], m["x"], m["y"], m["yaw"])):
        raise ErrorG1("estado_sin_muestra")
    if m["t"] > ev["t"] + 1e-9:
        raise ErrorG1("estado_muestra_posterior")
    if math.hypot(m["x"] - p["x"], m["y"] - p["y"]) > 0.0011 or abs(env(m["yaw"] - p["yaw"])) > 0.11:   # = el redondeo de la muestra
        raise ErrorG1("estado_muestra_no_es_la_del_tic", "la muestra no está en la pose del tic congelado")
    ob = d.get("objetivo")
    if objetivo is None:
        if ob is not None:
            raise ErrorG1("estado_con_objetivo_no_pedido")
    else:
        if not (isinstance(ob, list) and len(ob) == 3 and _num(*ob) and max(abs(a - b) for a, b in zip(ob, objetivo)) <= 1e-6):
            raise ErrorG1("estado_otro_objetivo")
    return dict(id=d["id"], pose=(float(p["x"]), float(p["y"]), float(p["yaw"])), evento=ev, muestra=m, sha256=h,
                max_s=d.get("max_s"), run=d.get("run"), t_pared=d.get("t_pared"), objetivo=ob, pose_cov_pila=d.get("pose_cov"))


def lee_latido(ruta, ident):
    """latido.json de la parada `ident` → dict(pose, espera_s, max_s, t_pared, sha256)."""
    d, h = _json(ruta, "latido_ilegible")
    if d.get("id") != ident:
        raise ErrorG1("latido_otra_parada")
    p = d.get("pose")
    if not (isinstance(p, dict) and _num(p.get("x"), p.get("y"), p.get("yaw")) and _num(d.get("espera_s"), d.get("max_s"))):
        raise ErrorG1("latido_sin_pose")
    return dict(pose=(float(p["x"]), float(p["y"]), float(p["yaw"])), espera_s=d["espera_s"], max_s=d["max_s"],
                t_pared=d.get("t_pared"), sha256=h)


def lee_acuse(ruta):
    """acuse.json, o None si no está (la pila no llegó a escribirlo). Sólo id, acción, origen y espera: el motivo no."""
    if not os.path.isfile(ruta):
        return None
    d, h = _json(ruta, "acuse_ilegible")
    return dict(id=d.get("id"), accion=d.get("accion"), origen=d.get("origen"), espera_s=d.get("espera_s"), sha256=h)


def juicio_cruce(carpeta, etiqueta, huella_declarada, runner_sha, viva, fuera):
    """El juicio del registro de la travesía a la que se le dijo «cross», hecho con los FICHEROS de su carpeta (run.json y
    fin.json, los que escribió la pila y su envoltorio) y con dos cosas que sólo dice la persona: si sigue viva y si se cortó
    por tiempo. → código de la lista cerrada (comun/atribucion.CODIGOS_REGISTRO) | None. Lo usan el conductor y repite_g1.py:
    hay UNA sola cuenta."""
    if viva:
        return "travesia_viva"
    run = os.path.join(carpeta, "run.json")
    if fuera:
        try:
            fin_de_run(run)
        except ErrorG1:
            return "cortada_sin_registro"
    if not os.path.isfile(run):
        return "sin_registro"
    c, _ = juzga_run(run, etiqueta, huella_declarada)
    if c is None and runner_sha is not None:             # ¿consta que corrió el fichero parcheado aprobado? (fin.json del envoltorio)
        try:
            with open(os.path.join(carpeta, "fin.json"), encoding="utf-8") as f:
                d = json.load(f)
            rs = d.get("runner_sha256") if isinstance(d, dict) else None
        except (OSError, ValueError):
            rs = None
        if rs != runner_sha:
            c = "config_pila_distinta"
    return c


def cruce_ejecutado(carpeta, parada_id, cruza_lanzada):
    """¿Se EJECUTÓ el cruce que decidió la política? NO puntúa: sólo lo dice, con un código. Sale de lo que contestó la persona
    («cruza» lanzada o no) y de acuse.json, lo que la PILA dice que hizo con la decisión.
    → dict(ejecutado: True | False | None (no consta), codigo, acuse_origen)
       cruza_no_lanzada     la persona no lanzó «cruza» (o el guion del robot dijo «Nothing sent»)
       decision_no_tomada   la pila contestó que NO cruzó (se le acabó la espera, la cortaron, otra decisión…): acuse_origen
       sin_acuse            no hay acuse.json: no consta qué hizo la pila con la decisión
       acuse_ilegible · acuse_de_otra_parada"""
    try:
        ac = lee_acuse(os.path.join(carpeta, "acuse.json"))
    except ErrorG1:
        ac = False
    origen = ac.get("origen") if isinstance(ac, dict) and ac.get("id") == parada_id else None
    if cruza_lanzada != "si":
        return dict(ejecutado=False, codigo="cruza_no_lanzada", acuse_origen=origen)
    if ac is False:
        return dict(ejecutado=None, codigo="acuse_ilegible", acuse_origen=None)
    if ac is None:
        return dict(ejecutado=None, codigo="sin_acuse", acuse_origen=None)
    if ac.get("id") != parada_id:
        return dict(ejecutado=None, codigo="acuse_de_otra_parada", acuse_origen=None)
    if ac.get("accion") == "cross":
        return dict(ejecutado=True, codigo=None, acuse_origen=origen)
    return dict(ejecutado=False, codigo="decision_no_tomada", acuse_origen=origen)


def identidad_relevo(carpeta_relevo, corridas, montaje):
    """¿El relevo que está EN MARCHA sobre esta carpeta es el del montaje declarado? Se mira antes de la primera petición, sin
    abrir peticiones ni respuestas: el latido de la carpeta (qué corrida y qué proceso) y la PRIMERA línea del registro de esa
    corrida (el arranque del relevo, con la huella de su montaje). → (dict(corrida, pid) | None, motivo | None)."""
    try:
        with open(os.path.join(carpeta_relevo, "latido_relevo.json"), encoding="utf-8") as f:
            lat = json.load(f)
        corrida, pid = lat["corrida"], lat["pid"]
        if not (isinstance(corrida, str) and corrida and os.path.basename(corrida) == corrida and isinstance(pid, int)):
            raise ValueError
    except (OSError, ValueError, KeyError, TypeError):
        return None, "no hay latido del relevo en la carpeta (o no dice su corrida y su proceso): el relevo no está en marcha"
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return None, "el proceso del relevo que dejó el latido ya no vive"
    except PermissionError:
        pass
    try:
        with open(os.path.join(corridas, corrida, "registro.jsonl"), encoding="utf-8") as f:
            arr = json.loads(f.readline())
        if arr.get("evento") != "arranque":
            raise ValueError
        huella, pid_arr = (arr.get("montaje") or {}).get("huella"), arr.get("pid")
    except (OSError, ValueError, AttributeError):
        return None, "no se lee el arranque de la corrida del relevo que late en la carpeta"
    if pid_arr != pid:
        return None, "el latido de la carpeta no es del proceso que arrancó esa corrida del relevo"
    if huella != montaje:
        return None, "el relevo en marcha tiene OTRO montaje que el declarado"
    return dict(corrida=corrida, pid=pid), None


# ------------------------------------------------------------------------------------------------ el run de una travesía
def huella_pila(env_g1):
    """Como fase13c_g1sim.juzga_registro: sha256 (12) del env_g1 del run sin lo que cambia de un episodio a otro."""
    e = {k: v for k, v in (env_g1 or {}).items() if k not in FUERA_DE_LA_HUELLA}
    return hashlib.sha256(json.dumps(e, sort_keys=True).encode()).hexdigest()[:12]


def lee_run(ruta):
    d, h = _json(ruta, "registro_ilegible")
    return d, h


def juzga_run(ruta, etiqueta, huella_declarada):
    """Integridad del registro de UNA travesía, con los códigos de la lista cerrada de comun/atribucion.py (I2):
    registro_ilegible · registro_otra_etiqueta · pila_no_d880bab · config_pila_distinta. → (codigo | None, huella | None).
    «rutina_encendida» NO se usa: en el robot real la rutina de puerta va encendida a propósito (en el gemelo iba apagada)."""
    try:
        d, _ = lee_run(ruta)
    except ErrorG1:
        return "registro_ilegible", None
    hp = huella_pila(d.get("env_g1"))
    git = d.get("git") if isinstance(d.get("git"), dict) else {}
    if d.get("arm") != etiqueta:
        return "registro_otra_etiqueta", hp
    if git.get("sha") != COMMIT:
        return "pila_no_d880bab", hp
    if huella_declarada is not None and hp != huella_declarada:
        return "config_pila_distinta", hp
    return None, hp


def fin_de_run(ruta):
    """Lo que la planta congelada espera de `.fin()` de una travesía: resultado, colisiones, duración, fichero y eventos (con
    su pose). Además la pose final (última muestra). Sólo palabras y recuentos de la pila."""
    d, h = lee_run(ruta)
    S = d.get("samples") or []
    ult = S[-1] if S else {}
    kinds = [e.get("kind") for e in d.get("events") or []]
    return dict(resultado=d.get("result"), colisiones=(d.get("summary") or {}).get("collisions"), duracion_s=d.get("duration_s"),
                fichero=os.path.basename(ruta), sha256=h, arm=d.get("arm"),
                eventos=[{k: e.get(k) for k in ("kind", "t", "x", "y", "yaw")} for e in d.get("events") or []],
                pose_final=(ult.get("x"), ult.get("y"), ult.get("yaw")) if _num(ult.get("x"), ult.get("y"), ult.get("yaw")) else None,
                door_crossed=kinds.count("door_crossed"), door_crossed_geom=kinds.count("door_crossed_geom"),
                door_frozen=kinds.count("door_frozen"), door_decision=kinds.count("door_decision"), muestras=len(S),
                commit=(d.get("git") or {}).get("sha") if isinstance(d.get("git"), dict) else None,
                huella_pila=huella_pila(d.get("env_g1")), schema=d.get("schema"), entorno=d.get("env"))
