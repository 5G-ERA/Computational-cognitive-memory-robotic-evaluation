#!/usr/bin/env python3
"""Custodia opaca por frontera, §22 P54 l.591/593 y HIC l.559-567.

La estructura del Apéndice B se interpreta sólo mediante un fichero de mapeo
proporcionado por la release o PH-17 y congelado (valida_registro.py). Este módulo
no decide hojas comunes, NR, roles, dialecto ni forma de la propuesta.
Las etapas las declara quien procesa mediante Custodia.empieza, después del fsync.
El sobre JSONL y su cadena pertenecen a la maquinaria, no a C2/C3.

v1.1 (3-oct, revisión del Claude local, M-B): el terminal se escribe en el VOCABULARIO ÚNICO, definido en un solo
sitio (F3a_maquinaria/inventario.py): los diez del §22 (l.591) más NOT_REACHED, y NOT_REACHED lleva su causa en
el campo «cause» (lista cerrada de PH-15, que comprueba la reconciliación contra el inventario congelado). Así la
cadena se reconcilia con la MISMA función que el JSONL de terminales. PH-17 ya no trae forma prefijada: es un
bloque de metadatos libres, opaco, que no se usa para validar (vestigio retirado).
"""
import datetime
import hashlib
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "F3a_maquinaria"))
import inventario as _vocabulario  # noqa: E402  (vocabulario único de terminal: no se duplica aquí)

ESQUEMA = "registro_frontera 3-oct-2026 v1.1 custodia opaca; terminal con causa (vocabulario único)"
ESQUEMA_V1 = "registro_frontera 3-oct-2026 v1 custodia opaca"     # anterior: terminal sin «cause»; sólo se valida
CONDICIONES = ("C1", "C2", "C3")
MODOS = ("prueba", "real")
GENESIS = "0" * 64

# §22, txt l.591: los diez registros terminales; y el único añadido admitido, NOT_REACHED (PH-15).
TERMINALES_P22 = _vocabulario.CODIGOS_22
NOT_REACHED = _vocabulario.NOT_REACHED
EXTRAS_ADMITIDOS = (NOT_REACHED,)
# §15, txt l.412-422: códigos de fallo del validador común. validator_result es la lista (vacía = sin fallos).
CODIGOS_VALIDADOR = ("UNKNOWN_SKILL", "INVALID_PARAMETER_SCHEMA", "OUT_OF_RANGE_PARAMETER", "CAPABILITY_INELIGIBLE",
                     "VERSION_MISMATCH", "UNPARSABLE_OUTPUT")
# §20, txt l.559-565.
HIC = ("HIC_cognitive", "HIC_safety", "HIC_labelling", "HIC_verification")
# l.593 y l.425 («proposal -> validator -> authority -> safety -> controller execution»). Su resultado va en
# implementation.<etapa>_result (l.752-754).
ETAPAS = ("validator", "authority", "safety")

# Estos valores sólo proceden de puertas; ningún reparto NR se interpreta aquí. «PH-17» es un bloque de METADATOS
# LIBRES: se custodia tal cual en la cabecera y nada lo lee para validar (se retiró su forma prefijada por condición).
PARAMETROS_VACIOS = {
    "prueba": False,
    "PH-15": {"terminales_extra": None},
    "PH-17": {},
    "PH-21": {"max_reintentos": None},
}

class FaltaPuerta(RuntimeError):
    """Falta una puerta humana; no se suple con una decisión de maquinaria."""


def canonico(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False)


def sha256_texto(texto):
    return hashlib.sha256(texto.encode("utf-8")).hexdigest()


def hash_registro(registro):
    """SHA-256 del registro canónico sin la clave «hash»."""
    return sha256_texto(canonico({k: v for k, v in registro.items() if k != "hash"}))


def normaliza_parametros(parametros):
    """Funde un dict de parámetros de puertas sobre PARAMETROS_VACIOS y comprueba su forma. No pone valores."""
    p = json.loads(canonico(PARAMETROS_VACIOS))
    if parametros is None:
        return p
    if not isinstance(parametros, dict):
        raise ValueError("parámetros: debe ser un objeto")
    if set(parametros) - set(p):
        raise ValueError(f"parámetros: claves desconocidas {sorted(set(parametros) - set(p))}")
    if "prueba" in parametros:
        if not isinstance(parametros["prueba"], bool):
            raise ValueError("parámetros: «prueba» debe ser true o false")
        p["prueba"] = parametros["prueba"]
    if "PH-17" in parametros:                   # metadatos libres: cualquier objeto JSON, opaco
        if not isinstance(parametros["PH-17"], dict):
            raise ValueError("parámetros PH-17: metadatos libres, un objeto")
        p["PH-17"] = json.loads(canonico(parametros["PH-17"]))
    for puerta in ("PH-15", "PH-21"):
        dado = parametros.get(puerta, {})
        if not isinstance(dado, dict) or set(dado) - set(p[puerta]):
            raise ValueError(f"parámetros {puerta}: forma o claves desconocidas")
        for k, v in dado.items():
            if isinstance(p[puerta][k], dict):
                if not isinstance(v, dict):
                    raise ValueError(f"parámetros {puerta}.{k}: claves desconocidas")
                p[puerta][k].update(v)
            else:
                p[puerta][k] = v
    te = p["PH-15"]["terminales_extra"]
    if te is not None and not (isinstance(te, list) and all(isinstance(x, str) and x for x in te)):
        raise ValueError("PH-15.terminales_extra: lista de cadenas o null")
    if te and set(te) - set(EXTRAS_ADMITIDOS):
        raise ValueError(f"PH-15.terminales_extra: {sorted(set(te) - set(EXTRAS_ADMITIDOS))} fuera del vocabulario "
                         f"único (§22 l.591 + {list(EXTRAS_ADMITIDOS)})")
    mr = p["PH-21"]["max_reintentos"]
    if mr is not None and not (isinstance(mr, int) and not isinstance(mr, bool) and mr >= 0):
        raise ValueError("PH-21.max_reintentos: entero >= 0 o null")
    # PH-17 se conserva opaco (metadatos libres). Un reparto de hojas no se valida ni se aplica aquí.
    return p


def puertas_que_faltan(parametros, condicion=None, rutas_enumeradas=()):
    """Lo que falta para el modo real, con la puerta nombrada. Lista vacía = nada."""
    faltan = []
    if parametros["prueba"]:
        faltan.append("los parámetros son de PRUEBA («prueba»: true) y no valen en modo real")
    if parametros["PH-15"]["terminales_extra"] is None:
        faltan.append("PH-15: qué registros terminales se añaden a los diez del §22 (l.591), p. ej. NOT_REACHED "
                      "y abortos (plan B-V); [] si ninguno")
    if parametros["PH-21"]["max_reintentos"] is None:
        faltan.append("PH-21: política de reintentos congelada (§22 l.591; §23.1 l.630); 0 si ninguno")
    return faltan


def terminales_permitidos(parametros):
    return TERMINALES_P22 + tuple(parametros["PH-15"]["terminales_extra"] or ())


class Custodia:
    """La propuesta cruda ya escrita y sincronizada en disco. Sólo la crea Registro.guarda_propuesta."""

    def __init__(self, registro, boundary_id, intento, hash_registro_, proposal, sello_mono_ns):
        self._registro = registro
        self.boundary_id = boundary_id
        self.intento = intento
        self.hash = hash_registro_
        self.proposal = proposal
        self.sello_mono_ns = sello_mono_ns
        self.sellos = {}
        self.usada = False

    def empieza(self, etapa):
        """Sella el comienzo de una etapa (l.425), en orden y una sola vez."""
        if etapa not in ETAPAS:
            raise ValueError(f"etapa desconocida {etapa!r}; son {ETAPAS}")
        if self.usada:
            raise RuntimeError("la frontera de esta custodia ya está escrita")
        if etapa in self.sellos:
            raise RuntimeError(f"la etapa {etapa} ya empezó")
        previas = ETAPAS[:ETAPAS.index(etapa)]
        if any(e not in self.sellos for e in previas):
            raise RuntimeError(f"{etapa} antes que {[e for e in previas if e not in self.sellos]} (orden l.425)")
        self.sellos[etapa] = time.monotonic_ns()
        return self.sellos[etapa]


class Registro:
    """Escritor de la cadena de un episodio. Uso:

        reg = Registro(ruta, episodio_id=..., condicion="C1", release_condicion=..., release_versions={...},
                       modo="real", parametros=...)
        c = reg.guarda_propuesta(bid, cruda)          # antes de nada más
        c.empieza("validator"); ...                   # y authority, safety
        reg.guarda_frontera(c, registro_ccm)          # el Apéndice B que dé el adaptador
        reg.guarda_terminal(bid, "VALID_DECISION", physical_consequence=...)
        reg.cierra()
    """

    def __init__(self, ruta, *, episodio_id, condicion, release_condicion, release_versions, modo,
                 parametros=None):
        if modo not in MODOS:
            raise ValueError(f"modo {modo!r}; son {MODOS}")
        if condicion not in CONDICIONES:
            raise ValueError(f"condición {condicion!r}; son {CONDICIONES} (txt l.10-16)")
        for nombre, v in (("episodio_id", episodio_id), ("release_condicion", release_condicion)):
            if not (isinstance(v, str) and v):
                raise ValueError(f"{nombre}: cadena no vacía")
        if not (isinstance(release_versions, dict) and release_versions):
            raise ValueError("release_versions: dict no vacío (§22 l.593 «release versions»)")
        self.parametros = normaliza_parametros(parametros)
        if modo == "real":
            faltan = puertas_que_faltan(self.parametros)
            if faltan:
                raise FaltaPuerta("modo real sin decidir:\n  " + "\n  ".join(faltan))
        self.modo, self.condicion, self.release_condicion = modo, condicion, release_condicion
        self._n, self._ultimo = 0, GENESIS
        self._estado = {}           # boundary_id -> {"llm", "propuestas", "fronteras", "terminado"}
        self._f = open(ruta, "x", encoding="utf-8")    # «x»: una cadena no se reabre ni se sobrescribe
        self.ruta = ruta
        self._escribe("cabecera", {"esquema": ESQUEMA, "episodio_id": episodio_id, "condicion": condicion,
                                   "modo": modo, "release_condicion": release_condicion,
                                   "release_versions": release_versions, "parametros": self.parametros})

    # -- interno
    def _escribe(self, tipo, contenido):
        if self._f is None:
            raise RuntimeError("registro cerrado")
        reg = {"tipo": tipo, "secuencia": self._n, "sello_mono_ns": time.monotonic_ns(),
               "sello_pared": datetime.datetime.now(datetime.timezone.utc).isoformat(),
               "hash_previo": self._ultimo, "contenido": json.loads(canonico(contenido))}
        reg["hash"] = hash_registro(reg)
        self._f.write(canonico(reg) + "\n")
        self._f.flush()
        os.fsync(self._f.fileno())
        self._ultimo, self._n = reg["hash"], self._n + 1
        return reg

    def _de(self, boundary_id):
        if not (isinstance(boundary_id, str) and boundary_id):
            raise ValueError("boundary_id: cadena no vacía")
        e = self._estado.setdefault(boundary_id, {"llm": 0, "propuestas": [], "fronteras": [], "terminado": False})
        if e["terminado"]:
            raise RuntimeError(f"{boundary_id}: ya tiene registro terminal; nada va después (§22 l.591)")
        return e

    # -- registros
    def guarda_llm(self, boundary_id, request, response, api):
        """§22 l.593, «all LLM requests and responses»: crudas, opacas. response None si no llegó."""
        if self.condicion == "C1":
            raise ValueError("C1 no usa LLM (txt l.369-371)")
        if not isinstance(request, str) or not (response is None or isinstance(response, str)):
            raise ValueError("request es texto crudo; response, texto crudo o None")
        if not isinstance(api, dict):
            raise ValueError("api: dict (modelo, versión, decodificación…: PH-20/PH-21)")
        e = self._de(boundary_id)
        reg = self._escribe("llm", {"boundary_id": boundary_id, "request": request,
                                    "sha256_request": sha256_texto(request), "response": response,
                                    "sha256_response": None if response is None else sha256_texto(response),
                                    "api": api})
        e["llm"] += 1
        return reg["hash"]

    def guarda_propuesta(self, boundary_id, proposal):
        """§22 l.593: la propuesta cruda, antes de validarla. Devuelve la Custodia con la que se procesa."""
        if not isinstance(proposal, str):
            raise ValueError("la propuesta se guarda cruda, como texto")
        e = self._de(boundary_id)
        intento = len(e["propuestas"]) + 1
        mr = self.parametros["PH-21"]["max_reintentos"]
        if mr is not None and intento - 1 > mr:
            raise RuntimeError(f"{boundary_id}: intento {intento} supera la política de reintentos (PH-21: {mr})")
        if self.condicion in ("C2", "C3") and e["llm"] == 0:
            raise RuntimeError(f"{boundary_id}: propuesta de {self.condicion} sin petición al LLM registrada antes")
        reg = self._escribe("propuesta", {"boundary_id": boundary_id, "intento": intento, "proposal": proposal,
                                          "sha256_proposal": sha256_texto(proposal)})
        e["llm"] = 0
        # Sello de custodia: tomado DESPUÉS del fsync. Toda etapa se sella después de él.
        c = Custodia(self, boundary_id, intento, reg["hash"], proposal, time.monotonic_ns())
        e["propuestas"].append(c)
        return c

    def guarda_frontera(self, custodia, registro_ccm):
        """Contenido opaco ligado a la propuesta; sólo un mapeo externo puede interpretarlo."""
        if not isinstance(custodia, Custodia) or custodia._registro is not self:
            raise RuntimeError("frontera sin custodia de este registro: la propuesta cruda va antes (§22 l.593)")
        if custodia.usada:
            raise RuntimeError("esta custodia ya tiene su frontera")
        e = self._de(custodia.boundary_id)
        # Cualquier valor JSON de custodia. Su estructura sólo la conoce la release.
        reg = self._escribe("frontera", {"boundary_id": custodia.boundary_id, "intento": custodia.intento,
                                         "ref_propuesta": custodia.hash, "release_condicion": self.release_condicion,
                                         "sello_custodia_ns": custodia.sello_mono_ns,
                                         "sellos_etapas": dict(custodia.sellos), "registro_ccm": registro_ccm})
        custodia.usada = True
        e["fronteras"].append(reg["hash"])
        return reg["hash"]

    def guarda_terminal(self, boundary_id, terminal_record, physical_consequence=None, cause=None):
        """§22 l.591: un registro terminal por oportunidad programada; liga la última frontera, si la hay.
        cause: SÓLO con NOT_REACHED (causa de la lista cerrada de PH-15; la comprueba la reconciliación contra el
        inventario). En modo real, NOT_REACHED sin causa no se escribe; en prueba se escribe y la validación avisa."""
        if terminal_record not in terminales_permitidos(self.parametros):
            raise ValueError(f"{terminal_record!r} no está en el §22 (l.591) ni en PH-15")
        if cause is not None and not (isinstance(cause, str) and cause.strip()):
            raise ValueError("cause: cadena no vacía o None")
        if cause is not None and terminal_record != NOT_REACHED:
            raise ValueError(f"cause sólo acompaña a {NOT_REACHED} (vocabulario único)")
        if terminal_record == NOT_REACHED and cause is None and self.modo == "real":
            raise ValueError(f"{NOT_REACHED} sin causa en modo real (PH-15: lista cerrada)")
        e = self._de(boundary_id)
        if terminal_record == "VALID_DECISION" and not e["fronteras"]:
            raise RuntimeError(f"{boundary_id}: VALID_DECISION sin frontera registrada")
        reg = self._escribe("terminal", {"boundary_id": boundary_id, "terminal_record": terminal_record,
                                         "cause": cause,
                                         "ref_frontera": e["fronteras"][-1] if e["fronteras"] else None,
                                         "physical_consequence": physical_consequence})
        e["terminado"] = True
        return reg["hash"]

    def guarda_hic(self, categoria, descripcion, boundary_id=None):
        """§20 l.559-567. Un HIC_cognitive invalida la release (l.567); se registra igual."""
        if categoria not in HIC:
            raise ValueError(f"categoría {categoria!r}; son {HIC} (l.559-565)")
        if not (isinstance(descripcion, str) and descripcion):
            raise ValueError("descripción: cadena no vacía")
        if boundary_id is not None and not (isinstance(boundary_id, str) and boundary_id):
            raise ValueError("boundary_id: cadena no vacía o None")
        return self._escribe("hic", {"categoria": categoria, "descripcion": descripcion,
                                     "boundary_id": boundary_id})["hash"]

    def cierra(self):
        """Cierre explícito: sin él, valida_registro.py da el fichero por truncado."""
        h = self._escribe("cierre", {"n_registros": self._n})["hash"]
        self._f.close()
        self._f = None
        return h

    @property
    def ultimo_hash(self):
        return self._ultimo

    def __enter__(self):
        return self

    def __exit__(self, tipo, *_):
        if self._f is not None:
            if tipo is None:
                self.cierra()
            else:                       # con excepción no se escribe cierre: el fichero queda como truncado
                self._f.close()
                self._f = None
        return False


def custodia_y_procesa(registro, boundary_id, proposal, procesa):
    """Guarda la propuesta cruda y sólo después llama a procesa(custodia). Devuelve lo que devuelva procesa."""
    return procesa(registro.guarda_propuesta(boundary_id, proposal))


if __name__ == "__main__":
    print(canonico({"esquema": ESQUEMA, "terminales_p22": TERMINALES_P22,
                    "parametros_vacios": PARAMETROS_VACIOS}))
