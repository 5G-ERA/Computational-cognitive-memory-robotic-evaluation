#!/usr/bin/env python3
"""Ronda 3 · C3 y C2 preguntan al modelo en cada frontera, por el relevo (PLAN_RONDA3_v3.md §A; CONTRATO_INTERFACES.md §4–§8)
· 3-dic-2026.

PoliticaC3Episodio y PoliticaC2Episodio tienen decide(e, ctx), como las de hoy: el supervisor sólo pide eso. Se crea UNA de
cada por ensayo (lleva la condición y la etiqueta), y cuenta sus fronteras: la salida es la 0 y cada recolocación, la siguiente
(como mucho 2: max_recolocaciones de rt/config). En cada frontera:

  C3  1. lecturas y canales del estado, con los nombres del formato de eventos (§1);
      2. la base B_t con comun/base.py: calcula_base(frontera, lecturas, canales, lib, cal) (§4);
      3. SIN CANDIDATOS NO SE LLAMA AL MODELO (decisión de Adrián, 3-dic): la frontera acaba en Abort, registrado como
         «sin candidatos: δ = ⊥ sin llamada», porque no hay decisión que tomar;
      4. si hay candidatos, la petición al relevo (§7) y la espera, con el tope declarado del bucle;
      5. si hay decisión, la puerta con comun/puerta.py: puerta_con_detalle(decision, base, lib, cal, canales_en) (§5), con
         los canales del objetivo y de sus 26 vecinos recalculados aquí (canales_en, la caja del G1);
      6. la acción (§5): rol de prepararse → Target(objetivo); «crossing» → Cross; null, rechazada o sin decisión → Abort;
      7. la guarda común del objetivo, la misma que C2: primero el DOMINIO del objetivo (la región de comun/dominio_objetivo.json,
         G1 de la revisión del código, decisión 7: fuera, Abort «fuera_de_dominio»), y después «colocable» con la caja del G1.
  C2  pregunta SIEMPRE: relevo → acción de su decision_c2 (§6): Cross, Target(objetivo) o Abort, con la misma guarda común del
      objetivo (dominio y colocable). Sin base y sin puerta.

Lo que se registra (§8) va dentro de la propia decisión y el supervisor lo escribe en ensayos.jsonl: en C3 base, decision,
puerta ({veredicto, codigo}) y peticion_id; en C2 decision y peticion_id. Además: frontera, puerta_detalle (la frase de la
puerta), llamada, relevo (estado, espera, huellas de la petición y de la respuesta), regla (por qué esa acción) y colocable.
runtime/repite.py lo rehace con las mismas funciones (accion_c3, accion_c2, lecturas_canales, canales_en) y compara.

comun/ es el paquete de la maquinaria (maquinaria/comun, copiado en <despliegue>/comun y fijado en el acta). Ningún modelo:
aquí sólo se escriben y se leen ficheros en la carpeta del relevo.
"""
import hashlib
import importlib
import json
import math
import os
import re
import sys
import time

from . import politicas as PO

CROSS, TARGET, ABORT = PO.CROSS, PO.TARGET, PO.ABORT
LECTURAS = ("d", "l", "theta_deg", "laser_min_m")                       # §1, formato de eventos
CANALES = ("v_lineal", "v_angular", "holgura_izq_m", "holgura_der_m", "cov_xx", "cov_xy", "cov_yy", "cov_yawyaw")
DEL_ESTADO = dict(d="est_d", l="est_l", theta_deg="est_theta", laser_min_m=None,      # S3: sin láser al decidir (ENTRADAS B)
                  v_lineal="approach_velocity", v_angular="angular_velocity", holgura_izq_m="left_clearance",
                  holgura_der_m="right_clearance", cov_xx="cov_xx", cov_xy="cov_xy", cov_yy="cov_yy", cov_yawyaw="cov_yawyaw")
COV = ("cov_xx", "cov_xy", "cov_yy", "cov_yawyaw")
ROL_CRUCE = "crossing"                                                  # el rol de v1 (ENTRADAS A; contrato §2)
SIN_CANDIDATOS = "sin candidatos: δ = ⊥ sin llamada"                    # decisión de Adrián, 3-dic (por la coordinación)


# ------------------------------------------------------------------------------------------------ estado → formato del contrato
def lecturas_canales(e):
    """(lecturas, canales) del estado de la planta, con los nombres de los eventos. laser_min_m = None: S3 no tiene láser al
    decidir (eventos_S3 y ENTRADAS_PERSONAS B)."""
    lect = {k: (None if DEL_ESTADO[k] is None else e.get(DEL_ESTADO[k])) for k in LECTURAS}
    can = {k: e.get(DEL_ESTADO[k]) for k in CANALES}
    return lect, can


def canales_en(mapa, e_actual):
    """canales_en(pose) para la puerta (§5: «canales recalculados en el objetivo por el runtime»): pose = {"d", "l",
    "theta_deg"} → los canales del robot PARADO ahí: la pose redondeada como la planta (4, 4 y 2 decimales), las holguras
    de la caja del mapa (la del G1) en esa pose, velocidades 0 y la covarianza declarada del estado actual. Sin láser (S3)."""
    cov = {k: e_actual.get(k) for k in COV}

    def f(pose):
        d, l, th = round(float(pose["d"]), 4), round(float(pose["l"]), 4), round(float(pose["theta_deg"]), 2)
        lc, rc = mapa.lados_puerta(d, l, th)
        return dict({"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": lc, "holgura_der_m": rc}, **cov)
    return f


# ------------------------------------------------------------------------------------------------ decisión → acción
def roles_de_prepararse(lib):
    """§5: un rol de prepararse tiene completo_si y precede AL CRUCE, directa o transitivamente (la MISMA definición que
    comun/esquemas.roles_de_preparacion y esquemas.tipo_de_rol; coordinación, 3-dic por la noche). Antes bastaba con preceder
    a otro rol cualquiera: en una estructura sin salida al cruce, la puerta y el runtime podían diferir de lo retrospectivo."""
    sale = {}
    for x in lib.get("relaciones") or []:
        if x.get("tipo") == "precede":
            sale.setdefault(x.get("antes"), set()).add(x.get("despues"))

    def llega(r, vistos):
        for s in sale.get(r, ()):
            if s == ROL_CRUCE or (s not in vistos and llega(s, vistos | {s})):
                return True
        return False
    return {r["nombre"] for r in (lib.get("roles") or []) if r.get("completo_si") is not None and r["nombre"] != ROL_CRUCE
            and llega(r["nombre"], {r["nombre"]})}


def objetivo_de(obj):
    """(d, l, θ) si obj es {"d", "l", "theta_deg"} con tres números finitos; None si no."""
    if not isinstance(obj, dict) or set(obj) != {"d", "l", "theta_deg"}:
        return None
    v = [obj["d"], obj["l"], obj["theta_deg"]]
    if not all(isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x) for x in v):
        return None
    return tuple(float(x) for x in v)


def dentro_del_dominio(t, dominio):
    """(d, l, θ) dentro de la región {"d": [bajo, alto], "l": […], "theta_deg": […]}, bordes incluidos (= comun/dominio.dentro)."""
    return all(dominio[k][0] <= x <= dominio[k][1] for k, x in zip(("d", "l", "theta_deg"), t))


def _guarda_objetivo(accion, t, regla, mapa, cfg, dominio):
    """La guarda común del objetivo, la misma para C2 y C3: el DOMINIO del objetivo (decisión 7) y «colocable» con la caja del
    mapa (la del G1). Sin dominio no hay guarda: se niega (ValueError), para que nadie corra sin él."""
    if accion != TARGET:
        return accion, t, regla, None
    if not isinstance(dominio, dict):
        raise ValueError("la guarda del objetivo necesita el dominio (comun/dominio_objetivo.json)")
    if not dentro_del_dominio(t, dominio):
        return ABORT, t, "fuera_de_dominio", None
    col = PO.colocable(mapa, t, cfg)
    return (TARGET, t, regla, True) if col else (ABORT, t, "no_colocable", False)


def accion_c3(decision, puerta, prepararse, mapa, cfg, dominio):
    """(acción, objetivo, regla, colocable) de una decisión de C3 ya pasada por la puerta (§5)."""
    if decision is None:
        return ABORT, None, "sin_decision", None
    if not isinstance(puerta, dict) or puerta.get("veredicto") != "admitida":
        return ABORT, None, "rechazada", None
    if not isinstance(decision, dict):                  # la puerta la tendría que haber rechazado
        return ABORT, None, "forma_c3", None
    rol = decision.get("rol")
    if rol is None:
        return ABORT, None, "rol_null", None
    if rol == ROL_CRUCE:
        return CROSS, None, "crossing", None
    if rol in prepararse:
        t = objetivo_de(decision.get("objetivo"))
        if t is None:                                   # la puerta lo tendría que haber rechazado; aquí, por si acaso, no se mueve
            return ABORT, None, "prepararse_sin_objetivo", None
        return _guarda_objetivo(TARGET, t, "prepararse", mapa, cfg, dominio)
    return ABORT, None, "rol_sin_accion", None


def accion_c2(decision, mapa, cfg, dominio):
    """(acción, objetivo, regla, colocable) de una decision_c2 (§6). Una forma que no es la del contrato → Abort («forma»)."""
    if decision is None:
        return ABORT, None, "sin_decision", None
    if not isinstance(decision, dict):
        return ABORT, None, "forma", None
    a, obj = decision.get("accion"), decision.get("objetivo")
    if a == "Cross" and obj is None:
        return CROSS, None, "Cross", None
    if a == "Abort" and obj is None:
        return ABORT, None, "Abort", None
    if a == "Target":
        t = objetivo_de(obj)
        if t is None:
            return ABORT, None, "forma", None
        return _guarda_objetivo(TARGET, t, "Target", mapa, cfg, dominio)
    return ABORT, None, "forma", None


MOTIVOS = {
    "crossing": "C3: crossing, admitida por la puerta",
    "prepararse": "C3: rol de prepararse admitido por la puerta: posición objetivo",
    "rechazada": "C3: la puerta rechaza la decisión (%(codigo)s)",
    "rol_null": "C3: el modelo no elige rol",
    "rol_sin_accion": "C3: el rol «%(rol)s» no tiene acción en el runtime",
    "prepararse_sin_objetivo": "C3: rol de prepararse sin objetivo válido",
    "sin_candidatos": SIN_CANDIDATOS,
    "Cross": "C2: Cross", "Abort": "C2: Abort", "Target": "C2: posición objetivo",
    "forma": "C2: la decisión no tiene la forma del contrato (§6)",
    "forma_c3": "C3: la decisión no tiene la forma del contrato (§5)",
    "sin_decision": "%(pol)s: sin decisión del relevo (%(rel)s)",
    "no_colocable": "no safe accepted state can be reached (la posición objetivo no es colocable con la caja del G1)",
    "fuera_de_dominio": "la posición objetivo está fuera del dominio del objetivo (comun/dominio_objetivo.json): Abort",
    "error_base": "C3: fallo de la política al calcular la base (%(err)s)",
    "error_puerta": "C3: fallo de la política en la puerta (%(err)s)",
}


def motivo(regla, **kw):
    kw = dict(dict(codigo=None, rol=None, pol="?", rel="?", err=None), **kw)
    return (MOTIVOS.get(regla, regla) % kw)[:300]


# ------------------------------------------------------------------------------------------------ comun/ (el de la maquinaria)
def _canon_json(x):
    return json.loads(json.dumps(x, ensure_ascii=False, default=str))


class Comun:
    """comun/ como PAQUETE (su carpeta lleva __init__.py; maquinaria/comun/__init__.py: «con maquinaria/ en sys.path, from
    comun import base»): base.calcula_base(frontera, lecturas, canales, lib, cal) y
    puerta.puerta_con_detalle(decision, base, lib, cal, canales_en) → ({veredicto, codigo}, detalle). Un comun/ sin ellas
    falla al cargarlo, antes del primer ensayo."""

    def __init__(self, carpeta):
        self.carpeta = os.path.abspath(carpeta)
        falta = [n for n in ("__init__.py", "base.py", "puerta.py") if not os.path.isfile(os.path.join(self.carpeta, n))]
        if falta:
            raise ImportError("%s no es el paquete comun/: faltan %s" % (self.carpeta, falta))
        padre, paquete = os.path.split(self.carpeta)
        if padre not in sys.path:
            sys.path.insert(0, padre)
        self.B = importlib.import_module(paquete + ".base")
        self.P = importlib.import_module(paquete + ".puerta")
        self.DO = importlib.import_module(paquete + ".dominio")           # el dominio del objetivo (decisión 7)
        self.AT = importlib.import_module(paquete + ".atribucion")        # la regla escrita de atribución (decisión 1)
        self.E = importlib.import_module(paquete + ".entradas")           # MARGEN_PUERTA, TOL_COLOCA_G1, el preregistro
        for m, f in ((self.B, "calcula_base"), (self.P, "puerta_con_detalle"), (self.DO, "carga"),
                     (self.AT, "clasifica_ensayo")):
            if not callable(getattr(m, f, None)):
                raise ImportError("%s no tiene %s (contrato §4 y §5)" % (m.__name__, f))
        if os.path.realpath(os.path.dirname(self.B.__file__)) != os.path.realpath(self.carpeta):
            raise ImportError("se cargó %s y no el comun/ pedido (%s): ya había otro paquete %s" % (
                self.B.__file__, self.carpeta, paquete))

    def describe(self):
        return dict(carpeta=self.carpeta, base="%s.calcula_base" % self.B.__name__, puerta="%s.puerta_con_detalle" % self.P.__name__)

    def base(self, frontera, lecturas, canales, lib, cal):
        """La base del §4, tal cual sale de comun (valida la calibración con la liberación: con otra, Rechazo)."""
        return _canon_json(self.B.calcula_base(frontera, lecturas, canales, lib, cal))

    def puerta(self, decision, base, lib, cal, can_en):
        """({veredicto, codigo}, detalle) de comun/puerta.py (con el dominio de este comun/)."""
        v, detalle = self.P.puerta_con_detalle(decision, base, lib, cal, can_en, self.dominio()["region"])
        return _canon_json(v), detalle

    def dominio(self):
        """comun/dominio_objetivo.json de este comun/ (validado)."""
        return self.DO.carga()


# ------------------------------------------------------------------------------------------------ huellas de las entradas
def sha_fichero(ruta):
    with open(ruta, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def sha_canon(obj):
    """= comun/condiciones.huella: sha256 del JSON canónico (claves ordenadas, UTF-8, sin espacios)."""
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")).hexdigest()


def fallo_del_relevo(dec):
    """¿Esta decisión registrada se quedó sin respuesta útil del relevo? (tope, ilegible, id distinto, error, o no se pudo dejar
    la petición). Una frontera sin llamada (C3 sin candidatos) no es un fallo ni un acierto del relevo."""
    rv = dec.get("relevo")
    if not isinstance(rv, dict):
        return False
    return rv.get("estado") != "respondida" or bool(dec.get("error")) or (dec.get("llamada") or {}).get("estado") == "error"


def error_sin_texto(error):
    """A19 §5: de un error del relevo de clase «forma», sólo «forma: <código>[: <ruta del campo>]»; nada que haya escrito el
    modelo (ni el valor ni las claves de más). Los demás errores (transporte, finish…) no llevan texto del modelo. Siempre
    «<clase>: …», que es como lo lee comun/atribucion.clase_de_error."""
    if error is None:
        return None
    s = str(error)
    if s == "forma" or s.startswith("forma:"):
        m = re.match(r"forma: [a-z_]+(?:: decision_c[23](?:\.[a-z_]+)*(?=[:\s]|$))?", s)
        return m.group(0) if m else "forma: sin_codigo"
    if s == "razonamiento_sin_separar" or s.startswith("razonamiento_sin_separar:"):
        return "razonamiento_sin_separar: no se separa"
    return s[:200]


ROL_FUERA = "rol_fuera_de_la_v2"


def enmascara_rol(dec, lib):
    """A20 · revisión 6 (ceguera, §1): una decisión de C3 cuyo «rol» no es un rol de la v2 se guarda con el código ROL_FUERA en
    su lugar, y la huella del texto original aparte (rol_fuera_sha256), para que repite.py la case con la respuesta del relevo
    sin imprimirla. La puerta da el mismo veredicto (un rol de fuera no está entre los candidatos). → (decisión, huella | None)."""
    if not isinstance(dec, dict) or not isinstance(dec.get("rol"), str):
        return dec, None
    roles = {r.get("nombre") for r in (lib or {}).get("roles") or [] if isinstance(r, dict)}
    if ROL_FUERA in roles:
        raise ValueError("la v2 tiene un rol que se llama como el código de un rol de fuera (%s)" % ROL_FUERA)
    if dec["rol"] in roles:
        return dec, None
    return dict(dec, rol=ROL_FUERA), hashlib.sha256(dec["rol"].encode("utf-8")).hexdigest()


# ------------------------------------------------------------------------------------------------ las dos políticas
class _PoliticaEpisodio:
    nombre = None

    def __init__(self, *, relevo, condicion, etiqueta, dominio):
        self.relevo, self.condicion, self.etiqueta, self.dominio = relevo, condicion, etiqueta, dominio
        self.frontera = 0

    def _pregunta(self, frontera, lect, can, base):
        """Petición (§7) → (decision | None, llamada, error, info del relevo, id). Un error o el tope → decision None (§7)."""
        pet = dict(id="%s_f%d" % (self.etiqueta, frontera), politica=self.nombre, condicion=self.condicion, frontera=frontera,
                   estado={"lecturas": lect, "canales": can}, base=base, creada=time.strftime("%Y-%m-%d %H:%M:%S %Z"))
        try:
            r, info = self.relevo.pregunta(pet)
        except (OSError, RuntimeError, ValueError) as ex:              # no se pudo ni dejar la petición: fallo del relevo
            r, info = None, dict(peticion_id=pet["id"], peticion_sha256=None, respuesta_sha256=None, estado="error_peticion",
                                 espera_s=0.0, tope_s=self.relevo.tope_s, detalle="%s: %s" % (type(ex).__name__, str(ex)[:200]))
        dec = llamada = error = None
        if r is not None:
            dec, llamada, error = r.get("decision"), r.get("llamada"), error_sin_texto(r.get("error"))
            if error is not None or (llamada or {}).get("estado") == "error":
                dec = None                          # §7: un error del relevo es «sin decisión», aunque traiga algo
        return dec, llamada, error, info, pet["id"]

    @staticmethod
    def _rel(info, error):
        return "%s%s" % (info.get("estado"), "" if not error else ": %s" % str(error)[:120])


class PoliticaC3Episodio(_PoliticaEpisodio):
    """C3 por episodio: base (comun/base.py) → sin candidatos, Abort sin llamar; si no, relevo → puerta (comun/puerta.py) →
    acción."""
    nombre = "C3"

    def __init__(self, *, relevo, condicion, etiqueta, comun, liberacion, calibracion, dominio):
        super().__init__(relevo=relevo, condicion=condicion, etiqueta=etiqueta, dominio=dominio)
        self.comun, self.lib, self.cal = comun, liberacion, calibracion
        self.prepararse = roles_de_prepararse(liberacion)

    def decide(self, e, ctx):
        f = self.frontera
        self.frontera += 1
        lect, can = lecturas_canales(e)
        comunes = dict(frontera=f, peticion_id=None, base=None, decision=None, puerta=None, puerta_detalle=None, llamada=None,
                       relevo=None, error=None, colocable=None, rol_fuera_sha256=None)
        try:
            base = self.comun.base(f, lect, can, self.lib, self.cal)
        except Exception as ex:                                          # noqa: BLE001
            err = type(ex).__name__                                      # A20 · revisión 6: sólo el tipo
            return PO.Decision(ABORT, motivo("error_base", err=err), **dict(comunes, regla="error_base", fallo_politica=err))
        comunes["base"] = base
        if not base["candidatos"]:                                       # 3: no hay decisión que tomar → no se llama
            return PO.Decision(ABORT, motivo("sin_candidatos"), **dict(comunes, regla="sin_candidatos"))
        dec, llamada, error, info, pid = self._pregunta(f, lect, can, base)
        dec, rol_sha = enmascara_rol(dec, self.lib)                      # A20 · revisión 6: un rol de fuera, un código
        comunes.update(peticion_id=pid, decision=dec, llamada=llamada, relevo=info, error=error, rol_fuera_sha256=rol_sha)
        puerta = None
        if dec is not None:
            try:
                puerta, comunes["puerta_detalle"] = self.comun.puerta(dec, base, self.lib, self.cal, canales_en(ctx.mapa, e))
            except Exception as ex:                                      # noqa: BLE001
                err = type(ex).__name__                                  # A20 · revisión 6: sólo el tipo
                return PO.Decision(ABORT, motivo("error_puerta", err=err), **dict(comunes, regla="error_puerta", fallo_politica=err))
        comunes["puerta"] = puerta
        accion, t, regla, col = accion_c3(dec, puerta, self.prepararse, ctx.mapa, ctx.cfg, self.dominio)
        comunes["colocable"] = col
        m = motivo(regla, codigo=(puerta or {}).get("codigo"), rol=dec.get("rol") if isinstance(dec, dict) else None,
                   pol="C3", rel=self._rel(info, error))
        return PO.Decision(accion, m, objetivo=t, **dict(comunes, regla=regla))


class PoliticaC2Episodio(_PoliticaEpisodio):
    """C2 por episodio: pregunta siempre; relevo → acción. Sin base y sin puerta; la misma guarda común del objetivo."""
    nombre = "C2"

    def decide(self, e, ctx):
        f = self.frontera
        self.frontera += 1
        lect, can = lecturas_canales(e)
        dec, llamada, error, info, pid = self._pregunta(f, lect, can, None)
        accion, t, regla, col = accion_c2(dec, ctx.mapa, ctx.cfg, self.dominio)
        return PO.Decision(accion, motivo(regla, pol="C2", rel=self._rel(info, error)), objetivo=t, frontera=f, peticion_id=pid,
                           decision=dec, llamada=llamada, relevo=info, error=error, regla=regla, colocable=col)
