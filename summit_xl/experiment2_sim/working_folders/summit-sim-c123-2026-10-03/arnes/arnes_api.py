#!/usr/bin/env python3
"""Arnés de API para el generador limpio y el LLM de confirmación (plan maestro v1, F9; §9 paso 8). 3-oct-2026.

PUERTAS. El código no espera a ninguna. Llamar a un modelo de verdad espera a PH-20 (canal, modelo, clave, propiedades
del canal) y a PH-21 (decodificación, límite de tokens, tiempo de espera, reintentos). Mientras
falte un valor, el arnés se niega y nombra la puerta. El modo `prueba` sólo habla con esta máquina (127.0.0.1) y exige
la marca de prueba en la configuración; el modo `real` rechaza esa marca.

Fuentes: plan v1 F9 (l.470-478), §9 paso 8 (l.662), L1-L3 (l.189-191), L10 (l.207), L12 (l.209-214: no se leen
credenciales), R2, R3 y R15 (l.581-594), A9 (l.711); protocolo v5.4 l.422 (UNPARSABLE_OUTPUT), l.553 (latencia, tokens,
reintentos), l.591 (una salida inválida no se reemplaza más allá de la política de reintentos congelada), l.772 y l.795
(ajustes de API y parser congelados con la release).

Qué hace:
- Envía lo que le dan —mensajes de chat o un cuerpo genérico, que llegan por fichero— con los ajustes de la
  configuración. No contiene ningún prompt, esquema de C2/C3 ni texto para el generador (L1), y no añade `system` ni
  ningún campo que no venga de la configuración.
- Registra CRUDO cada intento (petición, respuesta o error), el cierre de cada llamada y cada parseo, en JSONL
  encadenado por SHA-256: cada registro lleva el hash del anterior. `verifica` recorre la cadena; sin un ancla externa
  del último hash (PH-23) no puede ver un truncado al final ni una cadena reescrita entera.
- Las cabeceras de credenciales y cookies no se escriben (sólo cuántas se retiraron). La clave se lee del entorno, de la
  variable que NOMBRA la configuración; no se imprime. Si aparece en un cuerpo, se rechaza su custodia con
  FugaDeClave: no se sustituye contenido para fingir una respuesta cruda. Nunca se guarda la credencial.
- R15: se niega si cualquier texto de la configuración casa con claude|anthropic|codex. Si el modelo DEVUELTO casa, la
  llamada acaba en MODELO_PROHIBIDO, sin texto. El identificador devuelto se anota en cada respuesta.
- Reintentos SÓLO de transporte: tiempo agotado, fallo de conexión y estados HTTP de la lista congelada. Nunca
  repregunta por el contenido.
- Sin proxy (R3: conexión directa), sin seguir redirecciones (la clave no viaja a otro sitio), sin herramientas, sin
  streaming, n = 1. El tiempo de espera es un plazo TOTAL por intento (un servidor que gotea también agota).
- El transporte no valida la estructura C2/C3. Custodia el cuerpo HTTP exacto. La interpretación requiere un
  adaptador autocontenido de release/PH-17, con SHA-256 esperado del congelado PH-23; recibe los bytes íntegros.
  P54 l.795: esquema y parser pertenecen a la release C2. No se escribe ninguno aquí. El adaptador se ejecuta en
  un PROCESO APARTE, con entorno vacío (no ve la variable de la clave), directorio temporal y tiempo máximo
  (F3a_registro/contratos.py, R-A); lo que devuelve se anota con la clave como secreto (si la llevara, no se escribe).
- Modo real (R-B): sin el SHA-256 anclado de la configuración (--sha256-config, PH-23) el arnés no arranca, y
  `verifica` sin --ancla no da la cadena por buena (sale 3, NO EVALUABLE).
- El antiguo subconjunto JSON Schema y sus extracciones son exclusivamente herramientas de PRUEBA; la API
  parsea y la CLI se niegan en modo real. Sin contrato sólo se acredita transporte, nunca validez estructural.


  python3 arnes_api.py plantilla > config.json          # todos los campos a null, con su puerta
  python3 arnes_api.py comprueba-config config.json [--modo real|prueba]
  python3 arnes_api.py llama --config C (--mensajes M.json | --cuerpo B.json) --registro R.jsonl [--esquema E.json]
  python3 arnes_api.py canal --config C --registro R.jsonl
  python3 arnes_api.py verifica R.jsonl [--ancla HASH] [--modo real|prueba]     # real (defecto): --ancla obligatoria
  python3 arnes_api.py parsea --modo prueba --texto T.txt --esquema E.json --extraccion REGLA
Salida: 0 bien · 1 fallo de la llamada, del parseo o de la cadena · 2 configuración inválida o prohibida · 3 puerta
pendiente. `llama` y `canal` aceptan --modo (real por defecto) y --sha256-config (el hash anclado, PH-23).
"""
import argparse
import base64
import datetime
import fcntl
import hashlib
import json
import os
import platform
import re
import socket
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "F3a_registro"))
from contratos import Contrato

GENESIS = "0" * 64
PROHIBIDO = re.compile(r"claude|anthropic|codex", re.IGNORECASE)          # R15
AGENTE = "arnes_api/1 (3-oct-2026)"
LOCALES = {"127.0.0.1", "::1", "localhost"}
SUSTITUTO = "[CLAVE-RETIRADA]"
LARGO_MINIMO_CLAVE = 16
EXTRACCIONES = ("contenido_entero", "bloque_cercado_unico", "entre_llaves_extremas")
CABECERAS_CLAVE = ("bearer", "api-key", "x-api-key", "ninguna")
APIS = ("chat_completions", "generico")
NO_OBSERVABLE = ("instrucciones o system añadidos del lado del servidor",
                 "retención de peticiones y respuestas por el proveedor",
                 "cambios del modelo servido bajo el mismo identificador")   # plan F9, l.473 (A9)

# (campo, puerta, qué es). null en la configuración = la puerta aún no lo ha fijado.
CAMPOS = (
    ("api", "PH-20", "formato de la API: chat_completions o generico"),
    ("url", "PH-20", "URL completa del punto de llamada"),
    ("modelo", "PH-20", "identificador exacto del modelo y su versión"),
    ("cabecera_clave", "PH-20", "cómo viaja la clave: bearer, api-key, x-api-key o ninguna"),
    ("variable_clave", "PH-20", "NOMBRE de la variable de entorno con la clave; la provisiona Adrián"),
    ("campo_limite_tokens", "PH-20", "nombre del campo del límite de tokens en el cuerpo (depende del proveedor)"),
    ("http_sin_tls_autorizado", "PH-20", "true sólo si se autoriza http sin TLS hacia otra máquina"),
    ("url_propiedades", "PH-20", "URL de propiedades del servidor propio, o NO_OBSERVABLE si es un proveedor"),
    ("propiedades_esperadas", "PH-20", "ruta.con.puntos -> valor congelado; obligatorio si url_propiedades es URL"),
    ("generico", "PH-20", "sólo api=generico: ruta_texto, ruta_modelo, ruta_uso (listas o NO_DEVUELVE), campo_modelo"),
    ("decodificacion", "PH-21", "parámetros de decodificación tal cual van en el cuerpo (objeto; {} es un valor)"),
    ("limite_tokens", "PH-21", "límite de tokens de salida (entero)"),
    ("tiempo_espera_s", "PH-21", "plazo total de cada intento, en segundos"),
    ("reintentos", "PH-21", "reintentos de transporte (0 = un solo intento)"),
    ("pausa_reintento_s", "PH-21", "pausa entre intentos, en segundos"),
    ("estados_http_reintentables", "PH-21", "estados HTTP que se reintentan (lista; puede ir vacía)"),
    ("extraccion", "PRUEBA", "herramienta heredada sólo de prueba; ignorada en real, parser de release en PH-17/PH-23"),
)
NOMBRE_PUERTA = {"PH-20": "canal y modelos", "PH-21": "reglas de selección y configuración"}
CAMPOS_GENERICO = ("ruta_texto", "ruta_modelo", "ruta_uso", "campo_modelo")
# Claves que darían herramientas, web, memoria, estado o streaming (plan F9: «sin herramientas, memoria ni web»).
CLAVES_PROHIBIDAS = {"tools", "tool_choice", "functions", "function_call", "parallel_tool_calls", "web_search_options",
                     "plugins", "previous_response_id", "conversation", "conversation_id", "store", "memory",
                     "stream", "stream_options", "attachments", "file_ids", "file_search", "code_interpreter",
                     "retrieval", "mcp", "mcp_servers", "background"}
ROLES = {"system", "developer", "user", "assistant"}
_SENSIBLES = {"authorization", "proxy-authorization", "api-key", "x-api-key", "cookie", "set-cookie", "x-goog-api-key"}
_TROZOS_SENSIBLES = ("auth", "key", "token", "secret", "cookie", "session", "passw", "credential")


class ArnesError(Exception):
    salida = 1


class ConfigInvalida(ArnesError):
    salida = 2


class ModeloProhibido(ConfigInvalida):
    pass


class PeticionRechazada(ConfigInvalida):
    pass


class ClaveAusente(ConfigInvalida):
    pass


class EsquemaNoSoportado(ConfigInvalida):
    pass


class PuertaPendiente(ArnesError):
    salida = 3


class CadenaRota(ArnesError):
    pass


class FugaDeClave(ArnesError):
    pass


# ---------------------------------------------------------------- JSON estricto, hash canónico
class _NoEstricto(ValueError):
    pass


def _sin_duplicadas(pares):
    d = {}
    for k, v in pares:
        if k in d:
            raise _NoEstricto("clave duplicada")
        d[k] = v
    return d


def _sin_constantes(nombre):
    raise _NoEstricto("constante no JSON " + nombre)


def carga_json_estricta(texto):
    """json.loads sin claves duplicadas ni NaN/Infinity: lo ambiguo no se interpreta."""
    return json.loads(texto, object_pairs_hook=_sin_duplicadas, parse_constant=_sin_constantes)


def canon(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def hash_registro(reg):
    return hashlib.sha256(canon({k: v for k, v in reg.items() if k != "hash"})).hexdigest()


def sha256(datos):
    return hashlib.sha256(datos).hexdigest()


def _ahora():
    return datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="microseconds")


def _textos(obj):
    if isinstance(obj, str):
        yield obj
    elif isinstance(obj, dict):
        for k, v in obj.items():
            yield str(k)
            yield from _textos(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _textos(v)


def _claves(obj):
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield k
            yield from _claves(v)
    elif isinstance(obj, list):
        for v in obj:
            yield from _claves(v)


# ---------------------------------------------------------------- registro encadenado
def _ultima_linea(f):
    f.seek(0, 2)
    pos = f.tell()
    if pos == 0:
        return None
    datos = b""
    while pos > 0:
        paso = min(65536, pos)
        pos -= paso
        f.seek(pos)
        datos = f.read(paso) + datos
        i = datos.rfind(b"\n", 0, len(datos) - 1)
        if i >= 0:
            return datos[i + 1:]
    return datos


class Registro:
    """JSONL encadenado: cada línea es el JSON canónico (ASCII) de un registro con n, hash_anterior y hash."""

    def __init__(self, ruta):
        self.ruta = ruta
        self._cerrojo = threading.Lock()
        if os.path.exists(ruta) and os.path.getsize(ruta) > 0:
            r = verifica_cadena(ruta)
            if not r["integra"]:
                raise CadenaRota("el registro %s no pasa la verificación; no se le añade nada: %s"
                                 % (ruta, "; ".join(r["errores"][:3])))

    def anota(self, campos, secretos=()):
        if {"n", "hash", "hash_anterior"} & set(campos):
            raise ValueError("n, hash y hash_anterior los pone el registro")
        with self._cerrojo, open(self.ruta, "a+b") as f:
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
            ultima = _ultima_linea(f)
            if ultima is None:
                n, anterior = 0, GENESIS
            else:
                if not ultima.endswith(b"\n"):
                    raise CadenaRota("la última línea de %s está cortada" % self.ruta)
                prev = carga_json_estricta(ultima.decode("ascii"))
                if hash_registro(prev) != prev.get("hash"):
                    raise CadenaRota("la última línea de %s no corresponde a su hash" % self.ruta)
                n, anterior = prev["n"] + 1, prev["hash"]
            reg = dict(campos)
            reg["n"], reg["hash_anterior"] = n, anterior
            reg["hash"] = hash_registro(reg)
            linea = canon(reg) + b"\n"
            for s in secretos:                            # la clave tal cual y escapada como JSON
                if s and (s.encode("ascii") in linea or json.dumps(s)[1:-1].encode("ascii") in linea):
                    raise FugaDeClave("un registro llevaba la clave; no se escribe (fallo del arnés)")
            f.seek(0, 2)
            f.write(linea)
            f.flush()
            os.fsync(f.fileno())
        return reg


def verifica_cadena(ruta, ancla=None):
    """Integridad (hash propio, enlace, n consecutivo) y completitud (cada intento con respuesta o error, cada llamada
    con cierre). Sin `ancla` no detecta un truncado al final ni una cadena reescrita entera: para eso está PH-23."""
    errores, sin_respuesta, sin_cierre = [], [], []
    with open(ruta, "rb") as f:
        datos = f.read()
    if datos and not datos.endswith(b"\n"):
        errores.append("la última línea no acaba en salto de línea (escritura cortada)")
    lineas = datos.split(b"\n")
    if lineas and lineas[-1] == b"":
        lineas.pop()
    previo = GENESIS
    intentos, respondidos, llamadas, cerradas = [], set(), [], set()
    for i, linea in enumerate(lineas, 1):
        try:
            reg = carga_json_estricta(linea.decode("ascii"))
        except (UnicodeDecodeError, ValueError):
            errores.append("línea %d: no es JSON ASCII válido" % i)
            previo = None
            continue
        if not isinstance(reg, dict) or not all(k in reg for k in ("n", "hash", "hash_anterior", "tipo")):
            errores.append("línea %d: faltan n, hash, hash_anterior o tipo" % i)
            previo = None
            continue
        if hash_registro(reg) != reg["hash"]:
            errores.append("línea %d: el hash no corresponde al contenido (registro modificado)" % i)
        if previo is not None and reg["hash_anterior"] != previo:
            errores.append("línea %d: hash_anterior no enlaza con la línea anterior (borrado, insertado o reordenado)" % i)
        if reg["n"] != i - 1:
            errores.append("línea %d: n=%r, se esperaba %d" % (i, reg["n"], i - 1))
        previo = reg["hash"]
        clave = (reg.get("id_llamada"), reg.get("intento"))
        if reg["tipo"] == "peticion":
            intentos.append(clave)
            if reg.get("id_llamada") not in llamadas:
                llamadas.append(reg.get("id_llamada"))
        elif reg["tipo"] in ("respuesta", "error"):
            respondidos.add(clave)
        elif reg["tipo"] == "cierre":
            cerradas.add(reg.get("id_llamada"))
    for clave in intentos:
        if clave not in respondidos:
            sin_respuesta.append("%s#%s" % clave)
    for ll in llamadas:
        if ll not in cerradas:
            sin_cierre.append(ll)
    if ancla is not None and previo != ancla:
        errores.append("el último hash no coincide con el ancla externa (truncado al final o cadena reescrita)")
    integra = not errores
    completa = not sin_respuesta and not sin_cierre
    return {"ok": integra and completa, "integra": integra, "completa": completa, "registros": len(lineas),
            "ultimo_hash": previo, "errores": errores, "intentos_sin_respuesta": sin_respuesta,
            "llamadas_sin_cierre": sin_cierre}


# ---------------------------------------------------------------- configuración y puertas
def _es_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _es_url(v):
    if not isinstance(v, str):
        return False
    p = urllib.parse.urlsplit(v)
    return p.scheme in ("http", "https") and bool(p.hostname)


def _ruta_valida(v):
    return isinstance(v, list) and len(v) > 0 and all(isinstance(x, (str, int)) and not isinstance(x, bool) for x in v)


def _comprueba_tipo(campo, v, c):
    def mal(que):
        raise ConfigInvalida("configuración: «%s» %s" % (campo, que))
    if campo == "api" and v not in APIS:
        mal("debe ser uno de %s" % (APIS,))
    elif campo in ("url",) and not _es_url(v):
        mal("no es una URL http(s)")
    elif campo == "url_propiedades" and v != "NO_OBSERVABLE" and not _es_url(v):
        mal("debe ser una URL http(s) o NO_OBSERVABLE")
    elif campo in ("modelo", "campo_limite_tokens") and not (isinstance(v, str) and v.strip()):
        mal("debe ser un texto no vacío")
    elif campo == "cabecera_clave" and v not in CABECERAS_CLAVE:
        mal("debe ser uno de %s" % (CABECERAS_CLAVE,))
    elif campo == "variable_clave" and not (isinstance(v, str) and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", v)):
        mal("debe ser un nombre de variable de entorno")
    elif campo == "http_sin_tls_autorizado" and not isinstance(v, bool):
        mal("debe ser true o false")
    elif campo == "propiedades_esperadas" and not (isinstance(v, dict) and all(isinstance(k, str) for k in v)):
        mal("debe ser un objeto ruta.con.puntos -> valor")
    elif campo == "generico":
        if not isinstance(v, dict) or set(v) - set(CAMPOS_GENERICO):
            mal("debe ser un objeto con %s" % (CAMPOS_GENERICO,))
        for sub in ("ruta_texto", "ruta_modelo", "ruta_uso"):
            x = v.get(sub)
            if x is not None and not (_ruta_valida(x) or (sub != "ruta_texto" and x == "NO_DEVUELVE")):
                mal(".%s debe ser una lista de claves e índices%s" % (sub, "" if sub == "ruta_texto" else " o NO_DEVUELVE"))
        x = v.get("campo_modelo")
        if x is not None and not (isinstance(x, str) and x.strip()):
            mal(".campo_modelo debe ser un texto (o NO_LLEVA)")
    elif campo == "decodificacion":
        if not isinstance(v, dict):
            mal("debe ser un objeto")
        prohibidas = set(_claves(v)) & CLAVES_PROHIBIDAS
        if prohibidas:
            mal("lleva claves prohibidas (herramientas, web, memoria, estado o streaming): %s" % sorted(prohibidas))
        reservadas = {"model", "messages", c.get("campo_limite_tokens")} & set(v)
        if reservadas:
            mal("no puede fijar %s: lo fija otro campo" % sorted(x for x in reservadas if x))
        if "n" in v and v["n"] != 1:
            mal("n debe ser 1: varias respuestas por llamada permitirían escoger")
    elif campo == "limite_tokens" and not (isinstance(v, int) and not isinstance(v, bool) and v > 0):
        mal("debe ser un entero positivo")
    elif campo == "tiempo_espera_s" and not (_es_num(v) and v > 0):
        mal("debe ser un número positivo")
    elif campo == "reintentos" and not (isinstance(v, int) and not isinstance(v, bool) and v >= 0):
        mal("debe ser un entero >= 0")
    elif campo == "pausa_reintento_s" and not (_es_num(v) and v >= 0):
        mal("debe ser un número >= 0")
    elif campo == "estados_http_reintentables" and not (
            isinstance(v, list) and all(isinstance(x, int) and not isinstance(x, bool) and 100 <= x <= 599 for x in v)):
        mal("debe ser una lista de estados HTTP")
    elif campo == "extraccion" and v not in EXTRACCIONES:
        mal("debe ser uno de %s" % (EXTRACCIONES,))


def mensaje_pendientes(pendientes):
    lineas = ["Puerta pendiente: el arnés no corre sin estos valores (null en la configuración)."]
    for puerta in sorted(pendientes):
        lineas.append("  %s (%s): %s" % (puerta, NOMBRE_PUERTA.get(puerta, ""), ", ".join(pendientes[puerta])))
    return "\n".join(lineas)


def comprueba_config(c, modo="real"):
    """Devuelve {puerta: [campos pendientes]}. En modo real o prueba, si falta algo, lanza PuertaPendiente."""
    if modo not in ("real", "prueba", "inspeccion"):
        raise ValueError("modo: real, prueba o inspeccion")
    if not isinstance(c, dict):
        raise ConfigInvalida("la configuración debe ser un objeto JSON")
    for t in _textos(c):                                                       # R15, sobre TODO texto
        if PROHIBIDO.search(t):
            raise ModeloProhibido("R15: la configuración contiene «%s», que casa con claude|anthropic|codex" % t)
    conocidos = {campo for campo, _, _ in CAMPOS} | {"marca_prueba"}
    for k in c:
        if not k.startswith("_") and k not in conocidos:
            raise ConfigInvalida("configuración: campo desconocido «%s»" % k)
    pendientes = {}
    for campo, puerta, _ in CAMPOS:
        if campo == "extraccion" and (modo != "prueba" or c.get(campo) is None):
            continue  # Herramienta de prueba; no forma parte del transporte confirmatorio.
        if campo == "variable_clave" and c.get("cabecera_clave") == "ninguna":
            continue
        if campo == "propiedades_esperadas" and c.get("url_propiedades") in (None, "NO_OBSERVABLE"):
            continue
        if campo == "generico" and c.get("api") != "generico":
            continue
        v = c.get(campo)
        if v is None:
            pendientes.setdefault(puerta, []).append(campo)
            continue
        _comprueba_tipo(campo, v, c)
        if campo == "generico":
            for sub in CAMPOS_GENERICO:
                if v.get(sub) is None:
                    pendientes.setdefault(puerta, []).append("generico." + sub)
    marca = c.get("marca_prueba")
    if marca is not None and not (isinstance(marca, str) and marca.strip()):
        raise ConfigInvalida("configuración: marca_prueba debe ser null o un texto")
    urls = [u for u in (c.get("url"), c.get("url_propiedades")) if _es_url(u)]
    if modo == "real":
        if marca is not None:
            raise ConfigInvalida("modo real con una configuración marcada de prueba: «%s»" % marca)
        for u in urls:
            p = urllib.parse.urlsplit(u)
            if p.scheme == "http" and p.hostname not in LOCALES and c.get("http_sin_tls_autorizado") is not True:
                raise ConfigInvalida("http sin TLS hacia otra máquina: la clave viajaría en claro (PH-20 no lo autoriza)")
    elif modo == "prueba":
        if marca is None:
            raise ConfigInvalida("modo prueba sin marca_prueba: los valores de prueba se declaran como tales")
        for u in urls:
            if urllib.parse.urlsplit(u).hostname not in LOCALES:
                raise ConfigInvalida("el modo prueba sólo habla con esta máquina (127.0.0.1): %s" % u)
    if pendientes and modo != "inspeccion":
        raise PuertaPendiente(mensaje_pendientes(pendientes))
    return pendientes


def plantilla():
    p = {campo: None for campo, _, _ in CAMPOS}
    p["marca_prueba"] = None
    p["_puertas"] = {campo: "%s · %s" % (puerta, que) for campo, puerta, que in CAMPOS}
    p["_fuente"] = "arnes_api.py, 3-oct-2026; plan maestro v1, F9. null = la puerta no lo ha fijado."
    return p


# HERRAMIENTA EXCLUSIVA DE PRUEBA; no autoridad confirmatoria.
# ---------------------------------------------------------------- esquema (subconjunto de JSON Schema) y parser
_ANOTACIONES = {"$schema", "$id", "$comment", "title", "description", "examples", "default"}
_TIPOS = {"object", "array", "string", "number", "integer", "boolean", "null"}
_SOPORTADAS = {"type", "enum", "const", "properties", "required", "additionalProperties", "minProperties",
               "maxProperties", "items", "minItems", "maxItems", "uniqueItems", "minLength", "maxLength", "pattern",
               "minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum", "anyOf", "allOf", "oneOf", "not"}


def _comprueba_esquema(e, ruta="#"):
    def mal(que):
        raise EsquemaNoSoportado("esquema %s: %s" % (ruta, que))
    if isinstance(e, bool):
        return
    if not isinstance(e, dict):
        mal("un esquema es un objeto o un booleano")
    for k, v in e.items():
        if k in _ANOTACIONES:
            continue
        if k not in _SOPORTADAS:
            mal("palabra clave no soportada «%s» (no se ignora: se rechaza el esquema)" % k)
        if k == "type":
            ts = v if isinstance(v, list) else [v]
            if not ts or any(t not in _TIPOS for t in ts):
                mal("type inválido")
        elif k == "properties":
            if not isinstance(v, dict):
                mal("properties debe ser un objeto")
            for p, s in v.items():
                _comprueba_esquema(s, "%s/properties/%s" % (ruta, p))
        elif k in ("additionalProperties", "items", "not"):
            if k == "items" and isinstance(v, list):
                mal("items como lista no está soportado")
            _comprueba_esquema(v, "%s/%s" % (ruta, k))
        elif k in ("anyOf", "allOf", "oneOf"):
            if not isinstance(v, list) or not v:
                mal("%s debe ser una lista no vacía" % k)
            for i, s in enumerate(v):
                _comprueba_esquema(s, "%s/%s/%d" % (ruta, k, i))
        elif k == "required":
            if not isinstance(v, list) or not all(isinstance(x, str) for x in v) or len(set(v)) != len(v):
                mal("required debe ser una lista de nombres distintos")
        elif k == "enum":
            if not isinstance(v, list) or not v:
                mal("enum debe ser una lista no vacía")
        elif k == "pattern":
            if not isinstance(v, str):
                mal("pattern debe ser un texto")
            try:
                re.compile(v)
            except re.error:
                mal("pattern no compila")
        elif k in ("minimum", "maximum", "exclusiveMinimum", "exclusiveMaximum"):
            if not _es_num(v):
                mal("%s debe ser un número" % k)
        elif k in ("minProperties", "maxProperties", "minItems", "maxItems", "minLength", "maxLength"):
            if not (isinstance(v, int) and not isinstance(v, bool) and v >= 0):
                mal("%s debe ser un entero >= 0" % k)
        elif k == "uniqueItems" and not isinstance(v, bool):
            mal("uniqueItems debe ser booleano")


def _igual(a, b):
    """Igualdad JSON: true no es 1; 1 y 1.0 sí son iguales."""
    if isinstance(a, bool) or isinstance(b, bool):
        return isinstance(a, bool) and isinstance(b, bool) and a == b
    if _es_num(a) and _es_num(b):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_igual(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_igual(a[k], b[k]) for k in a)
    if a is None or b is None:
        return a is None and b is None
    return type(a) is type(b) and a == b


def _es_tipo(v, t):
    if t == "integer":
        return (isinstance(v, int) and not isinstance(v, bool)) or (isinstance(v, float) and v.is_integer())
    if t == "number":
        return _es_num(v)
    return isinstance(v, {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}[t])


def _valida(v, e, ruta, errores):
    if e is True:
        return
    if e is False:
        errores.append("%s: el esquema false no admite nada" % ruta)
        return
    if "type" in e:
        ts = e["type"] if isinstance(e["type"], list) else [e["type"]]
        if not any(_es_tipo(v, t) for t in ts):
            errores.append("%s: tipo distinto de %s" % (ruta, ts))
            return
    if "enum" in e and not any(_igual(v, x) for x in e["enum"]):
        errores.append("%s: fuera de enum" % ruta)
    if "const" in e and not _igual(v, e["const"]):
        errores.append("%s: distinto de const" % ruta)
    if isinstance(v, dict):
        for r in e.get("required", []):
            if r not in v:
                errores.append("%s: falta «%s»" % (ruta, r))
        props = e.get("properties", {})
        for k, x in v.items():
            if k in props:
                _valida(x, props[k], "%s/%s" % (ruta, k), errores)
            elif "additionalProperties" in e:
                _valida(x, e["additionalProperties"], "%s/%s" % (ruta, k), errores)
        if len(v) < e.get("minProperties", 0) or len(v) > e.get("maxProperties", len(v)):
            errores.append("%s: número de propiedades fuera de rango" % ruta)
    if isinstance(v, list):
        if "items" in e:
            for i, x in enumerate(v):
                _valida(x, e["items"], "%s/%d" % (ruta, i), errores)
        if len(v) < e.get("minItems", 0) or len(v) > e.get("maxItems", len(v)):
            errores.append("%s: número de elementos fuera de rango" % ruta)
        if e.get("uniqueItems") and any(_igual(v[i], v[j]) for i in range(len(v)) for j in range(i + 1, len(v))):
            errores.append("%s: elementos repetidos" % ruta)
    if isinstance(v, str):
        if len(v) < e.get("minLength", 0) or len(v) > e.get("maxLength", len(v)):
            errores.append("%s: longitud fuera de rango" % ruta)
        if "pattern" in e and not re.search(e["pattern"], v):
            errores.append("%s: no casa con pattern" % ruta)
    if _es_num(v):
        if "minimum" in e and v < e["minimum"] or "maximum" in e and v > e["maximum"] \
                or "exclusiveMinimum" in e and v <= e["exclusiveMinimum"] \
                or "exclusiveMaximum" in e and v >= e["exclusiveMaximum"]:
            errores.append("%s: valor fuera de rango" % ruta)
    for s in e.get("allOf", []):
        _valida(v, s, ruta, errores)
    if "anyOf" in e and not any(not _errores(v, s, ruta) for s in e["anyOf"]):
        errores.append("%s: no cumple ninguno de anyOf" % ruta)
    if "oneOf" in e and sum(1 for s in e["oneOf"] if not _errores(v, s, ruta)) != 1:
        errores.append("%s: no cumple exactamente uno de oneOf" % ruta)
    if "not" in e and not _errores(v, e["not"], ruta):
        errores.append("%s: cumple el esquema de not" % ruta)


def _errores(v, e, ruta="#"):
    errores = []
    _valida(v, e, ruta, errores)
    return errores


def carga_esquema(ruta, *, modo="prueba"):
    if modo != "prueba":
        raise PuertaPendiente("PH-17/PH-23: subconjunto JSON Schema sólo de PRUEBA; use contrato de release")
    """Herramienta de PRUEBA: subconjunto heredado, nunca contrato de una release confirmatoria."""
    with open(ruta, "rb") as f:
        datos = f.read()
    try:
        e = carga_json_estricta(datos.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise EsquemaNoSoportado("el esquema %s no es JSON estricto" % ruta)
    _comprueba_esquema(e)
    return e, sha256(datos)


_CERCA = re.compile(r"```([^\n`]*)\n(.*?)```", re.DOTALL)


def extrae_json(texto, extraccion):
    """Regla mecánica, sin reparar: (valor, None) o (None, motivo)."""
    if not isinstance(texto, str):
        return None, "sin_texto"
    if extraccion == "contenido_entero":
        fragmento = texto
    elif extraccion == "bloque_cercado_unico":
        bloques = _CERCA.findall(texto)
        if not bloques:
            return None, "sin_bloque"
        if len(bloques) > 1:
            return None, "varios_bloques"
        etiqueta, fragmento = bloques[0]
        if etiqueta.strip().lower() not in ("", "json"):
            return None, "bloque_no_json"
    elif extraccion == "entre_llaves_extremas":
        i, j = texto.find("{"), texto.rfind("}")
        if i < 0 or j < i:
            return None, "sin_llaves"
        fragmento = texto[i:j + 1]
    else:
        raise ConfigInvalida("extracción desconocida: %r" % (extraccion,))
    try:
        return carga_json_estricta(fragmento), None
    except _NoEstricto:
        return None, "json_no_estricto"
    except ValueError:
        return None, "json_invalido"


def parsea_texto(texto, esquema, extraccion, *, modo="prueba"):
    if modo != "prueba":
        raise PuertaPendiente("PH-17/PH-23: parser de subconjunto sólo de PRUEBA")
    """OK o UNPARSABLE_OUTPUT (protocolo l.422). Nunca repara ni reinterpreta (L10)."""
    valor, motivo = extrae_json(texto, extraccion)
    if motivo:
        return {"codigo": "UNPARSABLE_OUTPUT", "motivo": motivo, "valor": None, "errores": []}
    errores = _errores(valor, esquema)
    if errores:
        return {"codigo": "UNPARSABLE_OUTPUT", "motivo": "esquema", "valor": None, "errores": errores}
    return {"codigo": "OK", "motivo": None, "valor": valor, "errores": []}


# ---------------------------------------------------------------- transporte
class _SinRedireccion(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None                                   # 3xx queda como error HTTP; la clave no viaja a otro sitio


def _sensible(nombre):
    n = nombre.lower()
    if n.startswith("x-ratelimit-"):
        return False
    return n in _SENSIBLES or any(t in n for t in _TROZOS_SENSIBLES)


def _censura(texto, secretos):
    hubo = False
    for s in secretos:
        if s and s in texto:
            texto, hubo = texto.replace(s, SUSTITUTO), True
    return texto, hubo


def _censura_obj(obj, secretos):
    if isinstance(obj, str):
        return _censura(obj, secretos)
    if isinstance(obj, list):
        partes = [_censura_obj(x, secretos) for x in obj]
        return [x for x, _ in partes], any(h for _, h in partes)
    if isinstance(obj, dict):
        partes = {_censura(k, secretos)[0]: _censura_obj(v, secretos) for k, v in obj.items()}
        return {k: x for k, (x, _) in partes.items()}, any(h for _, h in partes.values()) or \
            any(_censura(k, secretos)[1] for k in obj)
    return obj, False


def _cabeceras_registro(pares, secretos):
    quedan, retiradas, hubo = [], 0, False
    for k, v in pares:
        if _sensible(k):
            retiradas += 1
            continue
        v, h = _censura(str(v), secretos)
        hubo = hubo or h
        quedan.append([k, v])
    return {"cabeceras": quedan, "cabeceras_retiradas": retiradas}, hubo


def _cuerpo_registro(datos, secretos):
    if datos is None:
        return {"cuerpo_texto": None, "cuerpo_sha256": None}, False
    huella, hubo = sha256(datos), False                           # huella de lo que viajó de verdad
    for s in secretos:
        if s and s.encode("ascii") in datos:
            raise FugaDeClave("cuerpo con credencial: no se custodia ni se reinterpreta")
    try:
        return {"cuerpo_texto": datos.decode("utf-8"), "cuerpo_sha256": huella}, hubo
    except UnicodeDecodeError:
        return {"cuerpo_b64": base64.b64encode(datos).decode("ascii"), "cuerpo_sha256": huella}, hubo


def _es_timeout(e):
    if isinstance(e, (socket.timeout, TimeoutError)):
        return True
    return isinstance(e, urllib.error.URLError) and isinstance(getattr(e, "reason", None), (socket.timeout, TimeoutError))


def _sigue(obj, ruta):
    for paso in ruta:
        if isinstance(obj, dict) and isinstance(paso, str) and paso in obj:
            obj = obj[paso]
        elif isinstance(obj, list) and isinstance(paso, int) and not isinstance(paso, bool) and -len(obj) <= paso < len(obj):
            obj = obj[paso]
        else:
            raise KeyError(paso)
    return obj


def _comprueba_mensajes(mensajes):
    if not isinstance(mensajes, list) or not mensajes:
        raise PeticionRechazada("los mensajes deben ser una lista no vacía")
    for i, m in enumerate(mensajes):
        if not isinstance(m, dict) or set(m) - {"role", "content", "name"}:
            raise PeticionRechazada("mensaje %d: sólo role, content y name (sin llamadas a herramientas)" % i)
        if m.get("role") not in ROLES:
            raise PeticionRechazada("mensaje %d: rol %r no admitido (sin herramientas)" % (i, m.get("role")))
        if not isinstance(m.get("content"), str):
            raise PeticionRechazada("mensaje %d: content debe ser texto (nada que el servidor vaya a buscar)" % i)


class Arnes:
    def __init__(self, ruta_config, ruta_registro, modo="real", sha256_config_esperado=None):
        if modo not in ("real", "prueba"):
            raise ValueError("modo: real o prueba")
        with open(ruta_config, "rb") as f:
            datos = f.read()
        self.config_sha256 = sha256(datos)
        if sha256_config_esperado is not None and sha256_config_esperado != self.config_sha256:
            raise ConfigInvalida("el SHA-256 de la configuración no es el anclado (PH-23)")
        try:
            c = carga_json_estricta(datos.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ConfigInvalida("la configuración %s no es JSON estricto" % ruta_config)
        comprueba_config(c, modo)
        if modo == "real" and not (isinstance(sha256_config_esperado, str)
                                   and re.fullmatch("[0-9a-f]{64}", sha256_config_esperado)):
            raise PuertaPendiente("PH-23: en modo real falta el SHA-256 anclado de la configuración "
                                  "(--sha256-config); sin él una configuración cambiada no se distingue (R-B)")
        self.c, self.modo = c, modo
        self._abridor = urllib.request.build_opener(urllib.request.ProxyHandler({}), _SinRedireccion())
        self.registro = Registro(ruta_registro)
        with open(os.path.abspath(__file__), "rb") as f:
            propio = sha256(f.read())
        self.registro.anota({"tipo": "apertura", "sello_utc": _ahora(), "modo": modo,
                             "config_ruta": os.path.abspath(ruta_config), "config_sha256": self.config_sha256,
                             "config_texto": datos.decode("utf-8"), "arnes_sha256": propio,
                             "python": platform.python_version(), "sistema": platform.system(), "pid": os.getpid(),
                             "proxy": "ninguno", "redirecciones": "no se siguen"})

    # -- clave y cabeceras
    def _clave(self):
        if self.c["cabecera_clave"] == "ninguna":
            return None
        nombre = self.c["variable_clave"]
        clave = os.environ.get(nombre)
        if not clave:
            raise ClaveAusente("la variable de entorno %s no está definida o está vacía (la provisiona Adrián)" % nombre)
        if len(clave) < LARGO_MINIMO_CLAVE or not all(33 <= ord(ch) < 127 for ch in clave):
            raise ClaveAusente("el valor de %s no parece una clave (corto o con caracteres no imprimibles); no se usa"
                               % nombre)
        return clave

    def _cabeceras(self, clave, con_cuerpo):
        cab = {"Accept": "application/json", "Accept-Encoding": "identity", "User-Agent": AGENTE}
        if con_cuerpo:
            cab["Content-Type"] = "application/json"
        modo = self.c["cabecera_clave"]
        if clave is not None:
            if modo == "bearer":
                cab["Authorization"] = "Bearer " + clave
            else:
                cab[modo] = clave
        return cab

    def _anota(self, campos, secretos):
        return self.registro.anota(campos, secretos)

    # -- un intento, con plazo total
    def _envia(self, metodo, url, datos, cabeceras, plazo):
        caja = {}

        def trabajo():
            try:
                req = urllib.request.Request(url, data=datos, headers=cabeceras, method=metodo)
                with self._abridor.open(req, timeout=plazo) as r:
                    caja["http"] = (r.status, list(r.headers.items()), r.read())
            except urllib.error.HTTPError as e:
                try:
                    cuerpo = e.read()
                except Exception:
                    cuerpo = b""
                caja["http"] = (e.code, list(e.headers.items()) if e.headers is not None else [], cuerpo)
            except BaseException as e:                     # se clasifica fuera; nada se pierde
                caja["exc"] = e

        hilo = threading.Thread(target=trabajo, daemon=True)
        t0 = time.monotonic()
        hilo.start()
        hilo.join(plazo)
        ms = int(round((time.monotonic() - t0) * 1000))
        if hilo.is_alive():                                # el hilo se abandona; su respuesta tardía no se usa
            return {"clase": "TIMEOUT", "detalle": "plazo total agotado", "latencia_ms": ms}
        if "http" in caja:
            estado, cab, cuerpo = caja["http"]
            return {"clase": "HTTP", "estado_http": estado, "cabeceras": cab, "cuerpo": cuerpo, "latencia_ms": ms}
        e = caja.get("exc")
        clase = "TIMEOUT" if _es_timeout(e) else "CONEXION"
        return {"clase": clase, "detalle": "%s: %s" % (type(e).__name__, e), "latencia_ms": ms}

    def _con_reintentos(self, metodo, url, datos, deriva):
        clave = self._clave()
        secretos = (clave,) if clave else ()
        cab = self._cabeceras(clave, datos is not None)
        c, id_ll = self.c, uuid.uuid4().hex
        total, ultimo, derivado, intento = c["reintentos"] + 1, None, None, 0
        custodia_exacta = True
        for intento in range(total):
            reg = {"tipo": "peticion", "id_llamada": id_ll, "intento": intento, "sello_utc": _ahora(),
                   "metodo": metodo, "url": _censura(url, secretos)[0], "credencial_enviada": clave is not None,
                   "tiempo_espera_ms": int(round(c["tiempo_espera_s"] * 1000))}
            parte, _ = _cabeceras_registro(cab.items(), secretos)
            reg.update(parte)
            parte, hubo = _cuerpo_registro(datos, secretos)
            reg.update(parte)
            reg["clave_censurada"] = hubo
            custodia_exacta = custodia_exacta and not hubo
            self._anota(reg, secretos)
            r = self._envia(metodo, url, datos, cab, c["tiempo_espera_s"])
            if r["clase"] == "HTTP":
                exito = 200 <= r["estado_http"] < 300
                reintentable = (not exito) and r["estado_http"] in c["estados_http_reintentables"]
                reg = {"tipo": "respuesta", "id_llamada": id_ll, "intento": intento, "sello_utc": _ahora(),
                       "estado_http": r["estado_http"], "latencia_ms": r["latencia_ms"], "reintentable": reintentable}
                parte, h1 = _cabeceras_registro(r["cabeceras"], secretos)
                reg.update(parte)
                try:
                    parte, h2 = _cuerpo_registro(r["cuerpo"], secretos)
                except FugaDeClave:
                    self._anota({"tipo": "error", "id_llamada": id_ll, "intento": intento,
                                 "sello_utc": _ahora(), "clase": "CUSTODIA_RECHAZADA",
                                 "detalle": "cuerpo con credencial; no almacenado", "reintentable": False}, secretos)
                    self._anota({"tipo": "cierre", "id_llamada": id_ll, "sello_utc": _ahora(),
                                 "estado": "CUSTODIA_RECHAZADA", "intentos": intento + 1}, secretos)
                    raise
                reg.update(parte)
                reg["clave_censurada"] = h1 or h2
                custodia_exacta = custodia_exacta and not h2
                self._anota(reg, secretos)
                reg = {"tipo": "metadatos_respuesta", "id_llamada": id_ll, "intento": intento,
                       "sello_utc": _ahora(), "clave_censurada": h1 or h2}
                derivado = deriva(r["cuerpo"]) if exito else None
                if derivado is not None:
                    derivado, h3 = _censura_obj(derivado, secretos)
                    reg["derivado"] = {k: v for k, v in derivado.items() if k != "texto"}
                    reg["clave_censurada"] = reg["clave_censurada"] or h3
                self._anota(reg, secretos)
            else:
                reintentable = True                       # tiempo agotado y conexión: siempre de transporte
                detalle, hubo = _censura(r["detalle"], secretos)
                self._anota({"tipo": "error", "id_llamada": id_ll, "intento": intento, "sello_utc": _ahora(),
                             "clase": r["clase"], "detalle": detalle, "latencia_ms": r["latencia_ms"],
                             "reintentable": reintentable, "clave_censurada": hubo}, secretos)
            ultimo = r
            if not reintentable or intento == total - 1:
                break
            time.sleep(c["pausa_reintento_s"])
        if ultimo["clase"] == "HTTP":
            if 200 <= ultimo["estado_http"] < 300:
                estado = "MODELO_PROHIBIDO" if derivado and derivado.get("modelo_prohibido") else "OK"
            else:
                estado = "ERROR_HTTP"
        else:
            estado = "TIMEOUT" if ultimo["clase"] == "TIMEOUT" else "ERROR_CONEXION"
        self._anota({"tipo": "cierre", "id_llamada": id_ll, "sello_utc": _ahora(), "estado": estado,
                     "intentos": intento + 1, "estado_http": ultimo.get("estado_http")}, secretos)
        texto = derivado.get("texto") if derivado is not None and estado == "OK" else None   # ya censurado
        cuerpo = ultimo.get("cuerpo")
        return {"id_llamada": id_ll, "estado": estado, "intentos": intento + 1, "estado_http": ultimo.get("estado_http"),
                "texto": texto if isinstance(texto, str) else None,
                "derivado": {k: v for k, v in (derivado or {}).items() if k != "texto"}, "cuerpo": cuerpo,
                "custodia_exacta": custodia_exacta}

    # -- derivados de la respuesta (lo crudo ya está en el registro)
    def _deriva(self, cuerpo):
        c = self.c
        d = {"modelo_configurado": c["modelo"], "modelo_devuelto": "NO_DEVUELTO", "texto": None,
             "motivo_sin_texto": None}
        try:
            sobre = carga_json_estricta(cuerpo.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            d["motivo_sin_texto"] = "sobre_no_json"
            return d
        if c["api"] == "chat_completions":
            if isinstance(sobre, dict):
                if isinstance(sobre.get("model"), str):
                    d["modelo_devuelto"] = sobre["model"]
                for k_d, k_s in (("uso", "usage"), ("creado", "created"), ("id_proveedor", "id"),
                                 ("huella_sistema", "system_fingerprint")):
                    d[k_d] = sobre.get(k_s)
                ch = sobre.get("choices")
                if not isinstance(ch, list) or len(ch) != 1 or not isinstance(ch[0], dict):
                    d["motivo_sin_texto"] = "choices_no_unica"
                else:
                    d["finish_reason"] = ch[0].get("finish_reason")
                    m = ch[0].get("message")
                    if not isinstance(m, dict):
                        d["motivo_sin_texto"] = "sin_message"
                    elif m.get("tool_calls") or m.get("function_call"):
                        d["motivo_sin_texto"] = "llamada_a_herramienta"
                    elif not isinstance(m.get("content"), str):
                        d["motivo_sin_texto"] = "content_no_texto"
                    else:
                        d["texto"] = m["content"]
            else:
                d["motivo_sin_texto"] = "sobre_no_objeto"
        else:
            g = c["generico"]
            for k_d, sub in (("modelo_devuelto", "ruta_modelo"), ("uso", "ruta_uso")):
                if g[sub] != "NO_DEVUELVE":
                    try:
                        d[k_d] = _sigue(sobre, g[sub])
                    except KeyError:
                        pass
            try:
                t = _sigue(sobre, g["ruta_texto"])
                if isinstance(t, str):
                    d["texto"] = t
                else:
                    d["motivo_sin_texto"] = "texto_no_es_texto"
            except KeyError:
                d["motivo_sin_texto"] = "ruta_texto_ausente"
        if d["texto"] is not None:
            d["texto_sha256"] = sha256(d["texto"].encode("utf-8"))
        dev = d["modelo_devuelto"]
        d["modelo_coincide"] = dev == c["modelo"]
        d["modelo_prohibido"] = isinstance(dev, str) and bool(PROHIBIDO.search(dev))
        return d

    # -- API pública
    def llama(self, mensajes=None, cuerpo=None):
        """Una llamada (con los reintentos de transporte congelados). Devuelve estado, texto y derivados."""
        c = self.c
        if c["api"] == "chat_completions":
            if cuerpo is not None:
                raise PeticionRechazada("api chat_completions: se pasan mensajes, no un cuerpo")
            _comprueba_mensajes(mensajes)
            final = {"model": c["modelo"], "messages": mensajes, c["campo_limite_tokens"]: c["limite_tokens"]}
            for k, v in c["decodificacion"].items():
                final[k] = v
        else:
            if mensajes is not None or not isinstance(cuerpo, dict):
                raise PeticionRechazada("api generico: se pasa un cuerpo (objeto JSON), no mensajes")
            prohibidas = set(_claves(cuerpo)) & CLAVES_PROHIBIDAS
            if prohibidas:
                raise PeticionRechazada("el cuerpo lleva claves prohibidas: %s" % sorted(prohibidas))
            final, anade = dict(cuerpo), {}
            if c["generico"]["campo_modelo"] != "NO_LLEVA":
                anade[c["generico"]["campo_modelo"]] = c["modelo"]
            anade[c["campo_limite_tokens"]] = c["limite_tokens"]
            for k, v in c["decodificacion"].items():
                if k in anade:
                    raise ConfigInvalida("decodificacion repite «%s»" % k)
                anade[k] = v
            for k, v in anade.items():
                if k in final:
                    raise PeticionRechazada("el cuerpo ya trae «%s», que fija la configuración" % k)
                final[k] = v
        datos = json.dumps(final, ensure_ascii=False).encode("utf-8")
        return self._con_reintentos("POST", c["url"], datos, self._deriva)

    def parsea(self, resultado, ruta_esquema):
        """Herramienta de PRUEBA sobre el texto de una llamada; sin autoridad confirmatoria."""
        if self.modo != "prueba":
            raise PuertaPendiente("PH-17/PH-23: parser de subconjunto sólo de PRUEBA; falta contrato de release")
        esquema, huella = carga_esquema(ruta_esquema)
        if resultado["estado"] != "OK":
            p = {"codigo": "NO_APLICA", "motivo": "transporte " + resultado["estado"], "valor": None, "errores": []}
        else:
            p = parsea_texto(resultado["texto"], esquema, self.c["extraccion"])
        self._anota({"tipo": "parseo", "id_llamada": resultado["id_llamada"], "sello_utc": _ahora(),
                     "codigo": p["codigo"], "motivo": p["motivo"], "errores": p["errores"][:50],
                     "esquema_ruta": os.path.abspath(ruta_esquema), "esquema_sha256": huella,
                     "extraccion": self.c["extraccion"],
                     "json_sha256": sha256(canon(p["valor"])) if p["codigo"] == "OK" else None}, ())
        return p

    def valida_contrato(self, resultado, ruta_contrato, sha256_esperado, procedencia):
        """Interpreta únicamente con el adaptador congelado; recibe respuesta HTTP cruda."""
        try:
            contrato = Contrato(ruta_contrato, sha256_esperado, procedencia)
        except (ValueError, OSError) as e:
            raise PuertaPendiente(str(e))
        if resultado.get('custodia_exacta') is not True:
            raise PuertaPendiente('custodia no exacta o no acreditada: no puede validarse un cuerpo censurado')
        if resultado['estado'] != 'OK':
            return {'codigo': 'NO_APLICA', 'errores': ['transporte ' + resultado['estado']]}
        try:
            errores = contrato.verifica(resultado['cuerpo'], {'id_llamada': resultado['id_llamada']})
        except ValueError as e:                       # ContratoInvalido: el proceso aislado no dio motivos válidos
            raise PuertaPendiente("PH-17/PH-23: adaptador no evaluable: %s" % e)
        p = {'codigo': 'UNPARSABLE_OUTPUT' if errores else 'OK', 'errores': errores}
        try:
            secretos = (self._clave(),)
        except ClaveAusente:
            secretos = ()
        self._anota({'tipo': 'contrato', 'id_llamada': resultado['id_llamada'],
                     'sello_utc': _ahora(), 'contrato_sha256': contrato.sha256,
                     'procedencia': contrato.procedencia, 'aislamiento': contrato.aislamiento, **p},
                    tuple(x for x in secretos if x))
        return p

    def verifica_canal(self):
        """A9: con servidor propio, compara su configuración efectiva con la congelada; con proveedor, declara."""
        u = self.c["url_propiedades"]
        if u == "NO_OBSERVABLE":
            self._anota({"tipo": "canal", "sello_utc": _ahora(), "observable": False,
                         "no_observable": list(NO_OBSERVABLE)}, ())
            return {"observable": False, "no_observable": list(NO_OBSERVABLE), "diferencias": None}
        res = self._con_reintentos("GET", u, None, lambda cuerpo: {})
        diferencias = []
        props = None
        if res["estado"] == "OK":
            try:
                props = carga_json_estricta(res["cuerpo"].decode("utf-8"))
            except (UnicodeDecodeError, ValueError):
                diferencias.append({"ruta": "*", "motivo": "propiedades no son JSON"})
        else:
            diferencias.append({"ruta": "*", "motivo": "sin propiedades: " + res["estado"]})
        if props is not None:
            for ruta, esperado in sorted(self.c["propiedades_esperadas"].items()):
                try:
                    visto = _sigue(props, ruta.split("."))
                    if not _igual(visto, esperado):
                        diferencias.append({"ruta": ruta, "esperado": esperado, "visto": visto})
                except KeyError:
                    diferencias.append({"ruta": ruta, "esperado": esperado, "motivo": "ausente"})
        self._anota({"tipo": "canal", "sello_utc": _ahora(), "observable": True, "id_llamada": res["id_llamada"],
                     "comparadas": len(self.c["propiedades_esperadas"]), "diferencias": diferencias}, ())
        return {"observable": True, "diferencias": diferencias, "id_llamada": res["id_llamada"]}


# ---------------------------------------------------------------- línea de órdenes
def _lee_json(ruta):
    with open(ruta, "rb") as f:
        return carga_json_estricta(f.read().decode("utf-8"))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Arnés de API (plan v1, F9). Sin prompts dentro.")
    sub = ap.add_subparsers(dest="orden", required=True)
    sub.add_parser("plantilla")
    p = sub.add_parser("comprueba-config")
    p.add_argument("config")
    p.add_argument("--modo", choices=("real", "prueba"), default="real")
    for nombre in ("llama", "canal"):
        p = sub.add_parser(nombre)
        p.add_argument("--config", required=True)
        p.add_argument("--registro", required=True)
        p.add_argument("--modo", choices=("real", "prueba"), default="real")
        p.add_argument("--sha256-config")
        if nombre == "llama":
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--mensajes")
            g.add_argument("--cuerpo")
            p.add_argument("--esquema", help="sólo PRUEBA")
            p.add_argument("--contrato")
            p.add_argument("--sha256-contrato")
            p.add_argument("--procedencia-contrato")
    p = sub.add_parser("verifica")
    p.add_argument("registro")
    p.add_argument("--ancla")
    p.add_argument("--modo", choices=("real", "prueba"), default="real")
    p = sub.add_parser("parsea")
    p.add_argument("--modo", choices=("real", "prueba"), default="real")
    p.add_argument("--texto", required=True)
    p.add_argument("--esquema", required=True)
    p.add_argument("--extraccion", required=True, choices=EXTRACCIONES)
    a = ap.parse_args(argv)
    try:
        if a.orden == "plantilla":
            print(json.dumps(plantilla(), ensure_ascii=False, indent=2))
            return 0
        if a.orden == "comprueba-config":
            comprueba_config(_lee_json(a.config), a.modo)
            print("configuración completa para el modo %s" % a.modo)
            return 0
        if a.orden == "verifica":
            if a.modo == "real" and not (isinstance(a.ancla, str) and re.fullmatch("[0-9a-f]{64}", a.ancla)):
                raise PuertaPendiente("NO EVALUABLE: en modo real hace falta --ancla, el último hash anclado fuera "
                                      "(PH-23); sin él una cadena reescrita entera pasaría (R-B)")
            r = verifica_cadena(a.registro, a.ancla)
            if a.ancla is None:
                r["aviso"] = "sin ancla (modo prueba): un truncado al final o una cadena reescrita entera no se ven"
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0 if r["ok"] else 1
        if a.orden == "parsea":
            esquema, _ = carga_esquema(a.esquema, modo=a.modo)
            with open(a.texto, encoding="utf-8") as f:
                p = parsea_texto(f.read(), esquema, a.extraccion)
            print(json.dumps({k: v for k, v in p.items() if k != "valor"}, ensure_ascii=False))
            return 0 if p["codigo"] == "OK" else 1
        if a.orden == 'llama' and a.esquema and a.modo != 'prueba':
            raise PuertaPendiente('parser de subconjunto sólo de PRUEBA; contrato de release PH-17/PH-23')
        if a.orden == 'llama' and a.contrato:
            try:
                Contrato(a.contrato, a.sha256_contrato, a.procedencia_contrato)
            except (OSError, ValueError) as e:
                raise PuertaPendiente(str(e))
        arnes = Arnes(a.config, a.registro, a.modo, a.sha256_config)
        if a.orden == "canal":
            r = arnes.verifica_canal()
            print(json.dumps(r, ensure_ascii=False, indent=2))
            return 0 if not r["diferencias"] else 1
        if a.mensajes:
            res = arnes.llama(mensajes=_lee_json(a.mensajes))
        else:
            res = arnes.llama(cuerpo=_lee_json(a.cuerpo))
        resumen = {k: res[k] for k in ("id_llamada", "estado", "intentos", "estado_http", "derivado", "custodia_exacta")}
        resumen['validacion_estructura'] = 'NO_EVALUADA' 
        salida = 0 if res["estado"] == "OK" else 1
        if a.contrato:
            p = arnes.valida_contrato(res, a.contrato, a.sha256_contrato, a.procedencia_contrato)
            resumen['contrato'] = p
            resumen['validacion_estructura'] = p['codigo']
            salida = salida or (0 if p['codigo'] == 'OK' else 1)
        if a.esquema:
            p = arnes.parsea(res, a.esquema)
            resumen["parseo"] = {k: v for k, v in p.items() if k != "valor"}
            salida = salida or (0 if p["codigo"] == "OK" else 1)
        print(json.dumps(resumen, ensure_ascii=False, indent=2))     # sin el texto: se lee del registro
        return salida
    except ArnesError as e:
        print("arnes_api: %s" % e, file=sys.stderr)
        return e.salida


if __name__ == "__main__":
    sys.exit(main())
