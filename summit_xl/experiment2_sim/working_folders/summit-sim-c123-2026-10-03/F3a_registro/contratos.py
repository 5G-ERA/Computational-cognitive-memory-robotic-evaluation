"""Ejecución AISLADA de un adaptador de release/PH-17, sin dialecto de salida. 3-oct-2026 (R-A).

El adaptador autocontenido exporta verifica(crudo, contexto) -> lista de motivos (str). Su lógica, mapeo y
parser pertenecen a la release (P54 l.795), no a esta herramienta. El digest esperado se recibe aparte (PH-23).

R-A (revisión del Claude local, 3-oct): el fichero de la release lo produce el generador (L1-L3), así que NO es
de confianza: el hash acredita que se ejecuta el fichero congelado, no que sea inofensivo. Por eso nunca se
ejecuta en el proceso que valida ni en el que tiene la clave:
- proceso hijo nuevo (sys.executable -I -B -c), con entorno VACÍO (no hereda nada: ni la variable de la clave
  ni PATH), directorio de trabajo temporal y vacío que se borra al acabar, y tiempo máximo (al vencer, se mata);
- recibe por stdin, en JSON, los bytes YA verificados del adaptador (no reabre el fichero), el crudo y el
  contexto; devuelve por stdout sólo {"motivos": [[...], ...]}. Lo que imprima el adaptador va a stderr y se
  descarta; una salida que no sea exactamente ese objeto es ContratoInvalido (NO EVALUABLE para quien llama);
- antes de ejecutar el adaptador, el arnés del hijo fija límites blandos Y duros (no se pueden volver a subir):
  CPU, ficheros de 0 bytes (no puede escribir ficheros regulares) y sin volcado de memoria;
- en macOS, además, sandbox-exec: sin red, sin escribir fuera del directorio temporal, sin leer el HOME, sin
  crear procesos y sin mandar señales a otros. Fuera de macOS no hay bloqueo de red ni de lectura del disco del
  mismo usuario: queda declarado en `aislamiento`, no se presume.
Los motivos del validador y del arnés viven en el proceso padre: el hijo sólo puede devolver los suyos. Un
adaptador malo puede, como mucho, dar un veredicto malo SOBRE SU PROPIA PARTE; eso lo cubre la procedencia de la
release (PH-17/PH-23), no esta pieza.
"""
import base64
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile

PLAZO_S = 20.0                       # tiempo máximo por llamada (lote entero); maquinaria, no puerta
MAX_SALIDA = 4 * 1024 * 1024         # bytes de stdout que se aceptan del hijo
SANDBOX_EXEC = "/usr/bin/sandbox-exec"

# Arnés del hijo. Se ejecuta con -I (aislado: sin PYTHON*, sin site de usuario, sin el directorio del script).
HIJO = r'''
import base64, hashlib, json, resource, sys
_OUT = sys.stdout
sys.stdout = sys.stderr                      # lo que imprima el adaptador no contamina la respuesta

def _sal(obj):
    _OUT.write(json.dumps(obj, ensure_ascii=True, allow_nan=False))
    _OUT.flush()

def _crudo(v):
    if v["tipo"] == "bytes":
        return base64.b64decode(v["b64"])
    return v["valor"]

def _principal():
    pet = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    fuente = base64.b64decode(pet["fuente_b64"])
    if hashlib.sha256(fuente).hexdigest() != pet["sha256"]:
        return {"error": "FUENTE_DISTINTA_DE_LA_VERIFICADA"}
    limites = {}
    for nombre, valor in (("RLIMIT_CPU", int(pet["cpu_s"])), ("RLIMIT_FSIZE", 0), ("RLIMIT_CORE", 0)):
        try:
            resource.setrlimit(getattr(resource, nombre), (valor, valor))
            limites[nombre] = valor
        except (ValueError, OSError, AttributeError) as e:
            limites[nombre] = "no aplicado: " + type(e).__name__
    espacio = {"__name__": "adaptador_release_congelada", "__file__": pet["etiqueta"]}
    exec(compile(fuente, pet["etiqueta"], "exec"), espacio)
    f = espacio.get("verifica")
    if not callable(f):
        return {"error": "NO_EXPORTA_VERIFICA"}
    if pet["accion"] == "sonda":
        return {"sonda": True, "limites": limites}
    salida = []
    for item in pet["items"]:
        m = f(_crudo(item["crudo"]), item["contexto"])
        if not isinstance(m, list) or not all(isinstance(x, str) for x in m):
            return {"error": "NO_DEVOLVIO_LISTA_DE_MOTIVOS"}
        salida.append(m)
    return {"motivos": salida, "limites": limites}

try:
    _r = _principal()
except BaseException as e:                   # todo fallo del adaptador acaba en NO EVALUABLE
    _r = {"error": type(e).__name__ + ": " + str(e)[:300]}
_sal(_r)
'''


class ContratoInvalido(ValueError):
    pass


def _home():
    try:
        return os.path.realpath(os.path.expanduser("~"))
    except Exception:
        return None


def _perfil(cwd):
    """Perfil de sandbox-exec (macOS). Lectura del HOME denegada salvo que el propio Python viva allí."""
    def q(p):
        return '"' + p.replace("\\", "\\\\").replace('"', '\\"') + '"'
    reglas = ["(version 1)", "(allow default)", "(deny network*)",
              "(deny file-write*)", "(allow file-write* (subpath %s) (literal \"/dev/null\"))" % q(cwd),
              "(deny process-fork)", "(deny signal)", "(allow signal (target self))"]
    home = _home()
    lee_home = "denegada (sandbox-exec)"
    prefijos = [os.path.realpath(p) for p in (sys.prefix, sys.base_prefix, os.path.dirname(sys.executable))]
    if not home or home == "/" or any(p == home or p.startswith(home + os.sep) for p in prefijos):
        lee_home = "NO bloqueada (el intérprete vive en el HOME)"
    else:
        reglas += ["(deny file-read* (subpath %s))" % q(home), "(allow file-read* (subpath %s))" % q(cwd)]
    return "".join(reglas), lee_home


def _codifica_crudo(crudo):
    if isinstance(crudo, (bytes, bytearray)):
        return {"tipo": "bytes", "b64": base64.b64encode(bytes(crudo)).decode("ascii")}
    try:
        json.dumps(crudo, allow_nan=False)
    except (TypeError, ValueError) as e:
        raise ContratoInvalido("el crudo no es JSON ni bytes: %s" % e)
    return {"tipo": "json", "valor": crudo}


class Contrato:
    """Adaptador congelado de la release: SHA-256 comprobado y ejecución siempre en un proceso hijo aislado."""

    def __init__(self, ruta, sha256_esperado, procedencia, *, plazo_s=PLAZO_S):
        if not isinstance(procedencia, str) or not procedencia.strip():
            raise ContratoInvalido('falta procedencia: release o resolución PH-17')
        if not isinstance(sha256_esperado, str) or not re.fullmatch('[0-9a-f]{64}', sha256_esperado):
            raise ContratoInvalido('PH-23: falta SHA-256 esperado del fichero congelado, pasado aparte')
        if isinstance(plazo_s, bool) or not isinstance(plazo_s, (int, float)) or not 0 < plazo_s <= 600:
            raise ContratoInvalido('plazo del adaptador: segundos en (0, 600]')
        with open(ruta, "rb") as fh:
            datos = fh.read()
        self.sha256 = hashlib.sha256(datos).hexdigest()
        if self.sha256 != sha256_esperado:
            raise ContratoInvalido('SHA-256 del contrato distinto del congelado (PH-23)')
        self.ruta, self.procedencia, self.plazo_s = os.path.realpath(ruta), procedencia, float(plazo_s)
        self._datos = datos                      # los bytes verificados; el fichero no se vuelve a abrir
        self._sandbox = platform.system() == "Darwin" and os.access(SANDBOX_EXEC, os.X_OK)
        self.aislamiento = {
            "proceso": "hijo (sys.executable -I -B)", "entorno": "vacío", "cwd": "temporal vacío",
            "plazo_s": self.plazo_s, "limites": "CPU, ficheros de 0 bytes y sin core (blando = duro)",
            "red": "denegada (sandbox-exec)" if self._sandbox else
                   "NO bloqueada (sin sandbox-exec); el entorno no lleva credenciales",
            "lectura_home": "denegada (sandbox-exec)" if self._sandbox else "NO bloqueada (sin sandbox-exec)",
            "escritura": "sólo el directorio temporal (sandbox-exec) y RLIMIT_FSIZE=0" if self._sandbox else
                         "RLIMIT_FSIZE=0: no escribe bytes, pero puede truncar o borrar ficheros del mismo usuario",
            "procesos_y_senales": "sin fork y sin señales a otros procesos (sandbox-exec)" if self._sandbox else
                                  "NO bloqueados (sin sandbox-exec)"}
        r = self._ejecuta({"accion": "sonda"})   # compila y comprueba que exporta verifica, ya aislado
        if not r.get("sonda"):
            raise ContratoInvalido('el adaptador no se pudo cargar aislado: ' + str(r.get("error")))
        self.aislamiento["limites_aplicados"] = r.get("limites")

    def _ejecuta(self, peticion):
        peticion = dict(peticion, fuente_b64=base64.b64encode(self._datos).decode("ascii"), sha256=self.sha256,
                        etiqueta=self.ruta, cpu_s=int(self.plazo_s) + 1)
        try:
            entrada = json.dumps(peticion, ensure_ascii=True, allow_nan=False).encode("ascii")
        except (TypeError, ValueError) as e:
            raise ContratoInvalido("contexto no serializable en JSON: %s" % e)
        cwd = os.path.realpath(tempfile.mkdtemp(prefix="adaptador_aislado_"))
        try:
            orden = [sys.executable, "-I", "-B", "-c", HIJO]
            if self._sandbox:
                perfil, lee_home = _perfil(cwd)
                self.aislamiento["lectura_home"] = lee_home
                orden = [SANDBOX_EXEC, "-p", perfil] + orden
            try:
                p = subprocess.run(orden, input=entrada, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   cwd=cwd, env={}, timeout=self.plazo_s, close_fds=True, start_new_session=True)
            except subprocess.TimeoutExpired:
                raise ContratoInvalido("el adaptador no respondió en %g s (se mató el proceso)" % self.plazo_s)
            except OSError as e:
                raise ContratoInvalido("no se pudo lanzar el proceso aislado: %s" % e)
        finally:
            shutil.rmtree(cwd, ignore_errors=True)
        if len(p.stdout) > MAX_SALIDA:
            raise ContratoInvalido("salida del adaptador demasiado grande")
        try:
            r = json.loads(p.stdout.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            raise ContratoInvalido("el proceso aislado no devolvió un único JSON (código %s)" % p.returncode)
        if not isinstance(r, dict):
            raise ContratoInvalido("respuesta del proceso aislado mal formada")
        if "error" in r:
            raise ContratoInvalido("el adaptador falló: " + str(r["error"])[:300])
        return r

    def verifica_lote(self, pares):
        """pares: [(crudo, contexto), ...] -> [[motivos], ...]. Un único proceso hijo para todo el lote."""
        items = [{"crudo": _codifica_crudo(c), "contexto": ctx} for c, ctx in pares]
        if not items:
            return []
        r = self._ejecuta({"accion": "verifica", "items": items})
        motivos = r.get("motivos")
        if not isinstance(motivos, list) or len(motivos) != len(items) or not all(
                isinstance(m, list) and all(isinstance(x, str) for x in m) for m in motivos):
            raise ContratoInvalido('el adaptador no devolvió una lista de motivos por elemento')
        return motivos

    def verifica(self, crudo, contexto):
        return self.verifica_lote([(crudo, contexto)])[0]
