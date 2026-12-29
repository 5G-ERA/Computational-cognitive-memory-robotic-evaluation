#!/usr/bin/python3
"""LA CONFIGURACIÓN DE LUNA SIN «image_generation» · 21-dic-2026 · cambio EN MEMORIA para el brazo «gpt-luna-codex» (Summit XL
real y G1 real).

Por qué. La sonda del brazo del 21-dic a las 09:39 (con el sí de Adrián) no pasó: 5226 tokens de entrada frente al umbral de
5000 (4587 el 14-dic, con la misma configuración 47c7a2fd2c39… y el mismo perfil del encierro). La captura local SIN MODELO
(captura_cli/captura.py contra 127.0.0.1; luna_captura/ de esta carpeta) midió la causa: los mensajes de Codex son idénticos
byte a byte a los del 14-dic, y lo único que cambia es que Codex 0.165.0 mete ahora la herramienta «image_gen» en la
descripción de «exec» (la función «image_generation», stable, encendida): +2550 caracteres. Con la bandera
«--disable image_generation» el menú de herramientas (functions, clock, collaboration) vuelve a ser IGUAL byte a byte al del
14-dic. Adrián, 21-dic: «mira tu lo q pasa con Luna».

Qué hace, sin cambiar un byte del árbol del brazo (como cliente_opus.py para Opus):
  a. la configuración de la CLI   R.CONFIG_PLENO → config_luna/config_cli_gpt-luna-codex.json de ESTA carpeta (sha256 fijado
                                  aquí). Es la del 14-dic con sólo tres claves cambiadas: «banderas» (las mismas MÁS
                                  «--disable image_generation» al final), «que» y «umbral_nota» (dicen por qué). Se comprueba
                                  al cargar, clave a clave, contra la del árbol.
  b. el montaje                   el que hubiera MÁS «config_cli»: este fichero y la configuración, con huellas. Una
                                  autorización escrita sin este cambio no vale con él, ni al revés.
La línea del modelo de la autorización no se toca: ya lleva la huella de la configuración en uso, que es la nueva.

Lo que NO cambia: el modelo pedido (gpt-6-luna), el ejecutable (/opt/homebrew/bin/codex, sin fijar, como el 14-dic), el
CODEX_HOME, el encierro (perfil y cebo con sus huellas), la carpeta de trabajo, la de entrada/salida, el tiempo de espera, el
límite de tokens, el UMBRAL DE LA SONDA (5000), el libro y la sonda en el árbol del brazo (tandas/real), la tabla de fallos
(I301) y la fila de I303. La sonda de menos de 24 h que exige el relevo tiene que ser de ESTA configuración (sonda_luna.py):
la del 21-dic a las 09:39 (que no pasó) y las del 14-dic son de la configuración 47c7a2fd2c39… y no valen.

Se usa desde los lanzadores del brazo (relevo_s1_luna.py, relevo_g1real_luna.py: envuelve) y desde sonda_luna.py (instala).
No llama a nada al importarse.
"""
import hashlib
import json
from pathlib import Path

AQUI = Path(__file__).resolve().parent
CONFIG = AQUI / "config_luna" / "config_cli_gpt-luna-codex.json"
CONFIG_SHA = "e39013f42ea308bb08412f2357bec5466f8eb964b42b9fef56d5f184fb5d2f56"
VIEJA_SHA = "47c7a2fd2c395e14678ece4a5640785b070dece79b49b7c49fd9eb846d75c9ce"       # la del 14-dic (mantle_r3.MODELOS_CLI)
CAMBIAN = ("que", "banderas", "umbral_nota")
BANDERA_NUEVA = ["--disable", "image_generation"]


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def huellas():
    """Lo que entra en el montaje (y lo que imprimen las pruebas)."""
    return {"config_luna.py": _sha(__file__), "config_cli": [str(CONFIG), CONFIG_SHA],
            "bandera_nueva": " ".join(BANDERA_NUEVA), "sustituye_a_config_cli_del_14dic": VIEJA_SHA}


def comprueba(R):
    """Todo lo que tiene que ser cierto ANTES de cambiar nada. → None o el motivo (sin tocar nada)."""
    if getattr(R, "ALIAS", None) != "gpt-luna-codex" or getattr(R, "CLI_T", None) != "codex" or getattr(R, "CLI", None) is None:
        return "sólo vale para el brazo gpt-luna-codex por la CLI de Codex (es %r, %r)" % (
            getattr(R, "ALIAS", None), getattr(R, "CLI_T", None))
    vieja, h_vieja = R.CONFIG_PLENO
    if h_vieja != VIEJA_SHA or not Path(vieja).is_file() or _sha(vieja) != VIEJA_SHA:
        return "la configuración del árbol no es la del 14-dic (%s…)" % VIEJA_SHA[:12]
    if not CONFIG.is_file() or _sha(CONFIG) != CONFIG_SHA:
        return "la configuración guardada %s no es la fijada (%s…)" % (CONFIG, CONFIG_SHA[:12])
    c_v = json.loads(Path(vieja).read_text(encoding="utf-8"))
    c_n = json.loads(CONFIG.read_text(encoding="utf-8"))
    if list(c_v) != list(c_n):
        return "la configuración guardada no tiene las mismas claves, en el mismo orden, que la del 14-dic"
    otras = [k for k in c_v if k not in CAMBIAN and c_v[k] != c_n[k]]
    if otras:
        return "la configuración guardada cambia más que %s: %s" % (list(CAMBIAN), otras)
    if c_n["banderas"] != list(c_v["banderas"]) + BANDERA_NUEVA:
        return "las banderas de la configuración guardada no son las del 14-dic más %s" % " ".join(BANDERA_NUEVA)
    if c_n["umbral_sonda_tokens_entrada"] != c_v["umbral_sonda_tokens_entrada"]:
        return "el umbral de la sonda cambió"
    if "orti" in str(CONFIG).lower():
        return "una ruta contiene «orti»"
    return None


def instala(R):
    """R = mantle_r3 del brazo gpt-luna-codex, ya importado. Hace a y b. Idempotente. → huellas() o SystemExit."""
    hecho = getattr(R, "_CONFIG_LUNA", None)
    if hecho:
        return hecho
    mot = comprueba(R)
    if mot:
        raise SystemExit("config_luna: %s: no se sigue" % mot)
    h = huellas()
    R.CONFIG_PLENO = (CONFIG, CONFIG_SHA)                                       # a
    montaje_de_antes = R.montaje

    def montaje(sha_lib, sha_cal):                                              # b
        m, _ = montaje_de_antes(sha_lib, sha_cal)
        m = dict(m)
        m["config_cli"] = dict(h)
        return m, R.huella(m)
    R.montaje = montaje
    R._CONFIG_LUNA = h
    return h


def envuelve(modulo):
    """modulo = relevo_s1 o relevo_g1real (el envoltorio del robot). Su carga(brazo) pasa a hacer, al final, instala(R).
    Su main() llama a carga() por el nombre del módulo, así que también la usa. Idempotente."""
    if getattr(modulo, "_CONFIG_LUNA_ENVUELTO", False):
        return
    carga_de_antes = modulo.carga

    def carga(brazo):
        if brazo != "gpt-luna-codex":
            raise SystemExit("config_luna: sólo para el brazo gpt-luna-codex (es %r)" % brazo)
        RM, R = carga_de_antes(brazo)
        instala(R)
        return RM, R
    modulo.carga = carga
    modulo._CONFIG_LUNA_ENVUELTO = True
