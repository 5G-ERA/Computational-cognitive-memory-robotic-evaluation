#!/usr/bin/python3
"""EL CLIENTE DE OPUS, GUARDADO · 21-dic-2026 · cambio EN MEMORIA para el brazo «claude-opus-cc» (Summit XL real y G1 real).

Por qué. La configuración del brazo del 14-dic (relevo/cli/config_cli_claude-opus-cc.json del árbol, sha256 1bf326dac352…)
fija el cliente 2.1.346 (~/.local/share/claude/versions/2.1.346, sha256 65f4f3b6c732…), y la guarda de relevo/cli_r3.py exige
que ~/.local/bin/claude resuelva EXACTAMENTE a ese fichero. El 21-dic ese fichero ya no está en el disco (lo quitó el
actualizador del cliente: la carpeta cambió a las 09:11 y el enlace apunta a la 2.1.353). Con eso el relevo de Opus no
arranca, por diseño. Adrián, 21-dic: «1. ok arrelalo».

Qué hace, sin cambiar un byte del árbol del brazo (como los envoltorios relevo_s1.py y relevo_g1real.py):
  a. la configuración de la CLI   R.CONFIG_PLENO → config/config_cli_claude-opus-cc.json de ESTA carpeta (sha256 fijado aquí).
                                  Es la del 14-dic con sólo cuatro claves cambiadas, «que», «ejecutable», «ejecutable_real» y
                                  «ejecutable_sha256»; se comprueba al cargar, clave a clave, contra la del árbol.
  b. la guarda del ejecutable     cli_r3.EJECUTABLE_REAL["claude"] y cli_r3.CLAUDE_VERSIONES → la COPIA GUARDADA del cliente
                                  2.1.353 (cliente/claude-2.1.353/claude.app, copiada con ditto, fichero a fichero igual al
                                  origen, firma válida). El relevo invoca esa copia, con su huella; el actualizador ya no la
                                  puede cambiar ni quitar. El resto de la guarda sigue igual: no es un enlace, está bajo la
                                  carpeta fijada, la huella, CLAUDE_CONFIG_DIR exacto, la cuenta antes de cada llamada, «orti».
  c. el texto de la autorización  R.linea_modelo_cli dice «la copia guardada … del cliente 2.1.353» donde decía «el binario de
                                  ~/.local/bin/claude»; nada más de esa línea cambia.
  d. el montaje                   el que hubiera MÁS «cliente_cli»: este fichero, la configuración y el cliente, con huellas.
                                  Una autorización escrita sin este cambio no vale con él, ni al revés.

Lo que NO cambia: el modelo pedido («opus»), las banderas, el entorno, la carpeta de la cuenta, el tiempo de espera, el límite
de tokens, el umbral de la sonda, el libro y la sonda en el árbol del brazo (tandas/real), la tabla de fallos (I301).
La sonda de menos de 24 h que exige el relevo tiene que ser de ESTA configuración (sonda_opus.py): las del 14-dic no valen.

Se usa desde los lanzadores del brazo (relevo_s1_opus.py, relevo_g1real_opus.py: envuelve) y desde sonda_opus.py (instala).
No llama a nada al importarse.
"""
import hashlib
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
HOME = "/Users/adrianlendinezibanez"
VERSION = "2.1.353"
CLIENTE_DIR = AQUI / "cliente" / ("claude-%s" % VERSION)
EXE = CLIENTE_DIR / "claude.app" / "Contents" / "MacOS" / "claude"
EXE_SHA = "00af078207e1f2d8b642a2efc3e8eff42df40417a48e6f897eca89a8b4d45616"
ORIGEN = HOME + "/.local/share/claude/versions/bundles/2.1.353@aa46899d581d.bd9cf2e1/claude.app"
CONFIG = AQUI / "config" / "config_cli_claude-opus-cc.json"
CONFIG_SHA = "291fd1a043b7b7de74ea3f050632a5c958a6d66777d0f0f18a9a806091b37475"
VIEJA_SHA = "1bf326dac35261805af705762399da17700c6ec7d2e7f83e61816df4ab57947c"       # la del 14-dic (mantle_r3.MODELOS_CLI)
VIEJO_EJECUTABLE = HOME + "/.local/bin/claude"                                       # cli_r3.EJECUTABLE_REAL["claude"]
VIEJAS_VERSIONES = HOME + "/.local/share/claude/versions/"                           # cli_r3.CLAUDE_VERSIONES
CAMBIAN = ("que", "ejecutable", "ejecutable_real", "ejecutable_sha256")
TEXTO_VIEJO = "el binario de ~/.local/bin/claude invocado directamente"
TEXTO_NUEVO = ("la copia guardada el 21-dic del cliente %s (%s, sha256 %s…) invocada directamente"
               % (VERSION, EXE, EXE_SHA[:12]))


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def huellas():
    """Lo que entra en el montaje (y lo que imprimen las pruebas)."""
    return {"cliente_opus.py": _sha(__file__), "config_cli": [str(CONFIG), CONFIG_SHA],
            "cliente": [str(EXE), EXE_SHA, VERSION], "sustituye_a_config_cli_del_14dic": VIEJA_SHA}


def comprueba(R):
    """Todo lo que tiene que ser cierto ANTES de cambiar nada. → None o el motivo (sin tocar nada)."""
    CLI = getattr(R, "CLI", None)
    if getattr(R, "ALIAS", None) != "claude-opus-cc" or getattr(R, "CLI_T", None) != "claude" or CLI is None:
        return "sólo vale para el brazo claude-opus-cc por la CLI de Claude (es %r, %r)" % (
            getattr(R, "ALIAS", None), getattr(R, "CLI_T", None))
    vieja, h_vieja = R.CONFIG_PLENO
    if h_vieja != VIEJA_SHA or not Path(vieja).is_file() or _sha(vieja) != VIEJA_SHA:
        return "la configuración del árbol no es la del 14-dic (%s…)" % VIEJA_SHA[:12]
    if CLI.EJECUTABLE_REAL.get("claude") != VIEJO_EJECUTABLE or CLI.CLAUDE_VERSIONES != VIEJAS_VERSIONES:
        return "la guarda de cli_r3.py no es la del 14-dic (EJECUTABLE_REAL / CLAUDE_VERSIONES)"
    if not CONFIG.is_file() or _sha(CONFIG) != CONFIG_SHA:
        return "la configuración guardada %s no es la fijada (%s…)" % (CONFIG, CONFIG_SHA[:12])
    c_v = json.loads(Path(vieja).read_text(encoding="utf-8"))
    c_n = json.loads(CONFIG.read_text(encoding="utf-8"))
    if list(c_v) != list(c_n):
        return "la configuración guardada no tiene las mismas claves, en el mismo orden, que la del 14-dic"
    otras = [k for k in c_v if k not in CAMBIAN and c_v[k] != c_n[k]]
    if otras:
        return "la configuración guardada cambia más que %s: %s" % (list(CAMBIAN), otras)
    if c_n["ejecutable"] != str(EXE) or c_n["ejecutable_real"] != str(EXE) or c_n["ejecutable_sha256"] != EXE_SHA:
        return "la configuración guardada no apunta a la copia guardada del cliente con su huella"
    if EXE.is_symlink() or not EXE.is_file() or _sha(EXE) != EXE_SHA:
        return "la copia guardada del cliente (%s) no está o no es la fijada (%s…)" % (EXE, EXE_SHA[:12])
    if "orti" in str(EXE).lower() or "orti" in str(CONFIG).lower():
        return "una ruta contiene «orti»"
    try:
        n = R.linea_modelo_cli(c_n, CONFIG_SHA).count(TEXTO_VIEJO)
    except Exception as e:                                       # noqa: BLE001
        return "la línea del modelo del brazo no se puede escribir: %s" % e
    if n != 1:
        return "la línea del modelo del brazo no lleva una vez «%s» (%d)" % (TEXTO_VIEJO, n)
    return None


def instala(R):
    """R = mantle_r3 del brazo claude-opus-cc, ya importado. Hace a, b, c y d. Idempotente. → huellas() o SystemExit."""
    hecho = getattr(R, "_CLIENTE_OPUS", None)
    if hecho:
        return hecho
    mot = comprueba(R)
    if mot:
        raise SystemExit("cliente_opus: %s: no se sigue" % mot)
    CLI = R.CLI
    h = huellas()
    R.CONFIG_PLENO = (CONFIG, CONFIG_SHA)                                       # a
    CLI.EJECUTABLE_REAL["claude"] = str(EXE)                                    # b
    CLI.CLAUDE_VERSIONES = str(CLIENTE_DIR) + "/"
    linea_del_brazo = R.linea_modelo_cli

    def linea_modelo_cli(cfg, sha_cfg):                                         # c
        t = linea_del_brazo(cfg, sha_cfg)
        if cfg.get("transporte") == "claude":
            if t.count(TEXTO_VIEJO) != 1:
                raise R.Para("cliente_opus: la línea del modelo no es la esperada")
            t = t.replace(TEXTO_VIEJO, TEXTO_NUEVO)
        return t
    R.linea_modelo_cli = linea_modelo_cli
    montaje_de_antes = R.montaje

    def montaje(sha_lib, sha_cal):                                              # d
        m, _ = montaje_de_antes(sha_lib, sha_cal)
        m = dict(m)
        m["cliente_cli"] = dict(h)
        return m, R.huella(m)
    R.montaje = montaje
    R._CLIENTE_OPUS = h
    return h


def envuelve(modulo):
    """modulo = relevo_s1 o relevo_g1real (el envoltorio del robot). Su carga(brazo) pasa a hacer, al final, instala(R).
    Su main() llama a carga() por el nombre del módulo, así que también la usa. Idempotente."""
    if getattr(modulo, "_CLIENTE_OPUS_ENVUELTO", False):
        return
    carga_de_antes = modulo.carga

    def carga(brazo):
        if brazo != "claude-opus-cc":
            raise SystemExit("cliente_opus: sólo para el brazo claude-opus-cc (es %r)" % brazo)
        RM, R = carga_de_antes(brazo)
        instala(R)
        return RM, R
    modulo.carga = carga
    modulo._CLIENTE_OPUS_ENVUELTO = True
