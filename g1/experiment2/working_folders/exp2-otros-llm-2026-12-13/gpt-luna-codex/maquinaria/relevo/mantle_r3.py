#!/usr/bin/env python3
"""Ronda 3 · lo común del lanzador de las tandas de C3 (tandas/lanza_tanda_c3.py) y del relevo (relevo/relevo_mac.py) ·
3-dic-2026.

Este módulo NO llama a ningún modelo ni a la red por sí solo. La única llamada es `Llamador.llama`, y sólo la usan esas dos
órdenes DENTRO de con_bedrock.sh, después de `comprueba_dentro`.

QUÉ REÚNE, SIN TOCARLO. Las piezas de mantle de la ronda 2, en c2c3_mantle/guiones, con las huellas que fija el lanzador de
kimi-k2.5 (b89dd5b1…; las comprueba corre_mantle.comprueba_anclas):
  · mantle_comun (MC): rutas, sello de un solo uso, ventana de 2 h, «modelo devuelto» estricto;
  · corre_mantle (CM): anclas, cerrojo (una orden de mantle a la vez), configuración, «no usada» en el libro, sonda previa;
  · comprueba_autorizacion (CA) y escribe_autorizacion (EA): la forma de una autorización y las palabras sin shell;
  · presupuesto_mantle (PT) y compara_precio (CP): la cuenta de con_bedrock.sh y el precio pesimista;
  · el arnés (arnes_api.py) y la separación del razonamiento de corre_llm.py (separa_razonamiento), cargados por su ruta.

LO QUE AÑADE LA RONDA 3.
  · reserva_por_llamada: la cuenta de con_bedrock.sh (entrada × $/M + salida × $/M, con los precios pesimistas de tope.json)
    con dos cambios, declarados:
      - la ENTRADA es la mayor entre la de tope.json (24 000) y la que estima construye.py para ESE mensaje más un 10 %
        (plantillas/TOKENS.md: no hay tokenizador de Kimi; el método está calibrado contra una medida de gpt-oss);
      - la SALIDA es el techo de la configuración que se usa (65 536 en la «pleno»; 16 384 en la derivada del relevo).
    Se redondea hacia arriba, a la diezmilésima de dólar;
  · apunta_fila: una fila de gasto.jsonl con la forma de las de con_bedrock.sh, si cabe en el tope (la usa el relevo);
  · comprueba_dentro: que la orden corre DENTRO de con_bedrock.sh: la clave en el entorno, ~/.aws anulado, y la última
    fila del libro es la reserva de ESTA autorización (su sha256 y su sello);
  · juzga_autorizacion y escribe_autorizacion: las reglas y la forma de las autorizaciones de la ronda 2, con otra clave;
  · Llamador: una llamada por el arnés, el razonamiento aparte SIN LEERLO (lo separa corre_llm.separa_razonamiento y aquí
    sólo se escribe a su fichero) y un registro con el modelo devuelto, el finish y los tokens;
  · montaje: la huella de todo lo que decide un mensaje del relevo (construye.py, plantillas, comun/, eventos, ENTRADAS y su
    enmienda del dominio, v2 y calibración de S3) y, desde la revisión del código (L6), también relevo_mac.py y este fichero.

LO QUE AÑADE LA REVISIÓN DEL CÓDIGO (3-dic-2026, ARREGLOS_REVISION_CODIGO.md):
  · precio_de_tope (M1, decisión 9): TOPE.JSON MANDA EN LOS PRECIOS. Sus precios pesimistas (hoy 0,60 y 3,00 $ por millón,
    los de factura, con la entrada en caché contada como cobrada) son los de la reserva por llamada, con el límite de salida
    COMPLETO de la configuración. Ya no se compara con la fuente de Terra (compara_precio.compara, que sigue en el ANCLA sin
    tocar, pero no se llama): eso paraba todo desde la revaloración de las 15:38;
  · eventos("TB") es eventos_TB_v2.jsonl (592b62b7…), fijado por su huella en comun/entradas.EVENTOS;
  · comprueba_preregistro (decisión 16) y comprueba_dominio (decisión 7): en real, sin el preregistro congelado o sin el
    dominio aprobado, no se lanza nada;
  · exceso_de_tokens (L7): lo que cuesta de más una llamada cuyos tokens reales pasan de los reservados, a los precios de
    tope.json, para reservarlo después (y parar si no cabe).
"""
import datetime
import hashlib
import importlib.util
import json
import math
import os
import re
import sys
import time
from pathlib import Path

sys.dont_write_bytecode = True                      # importar comun/ y plantillas/ no deja __pycache__ en carpetas ajenas
AQUI = Path(__file__).resolve().parent              # maquinaria/relevo
MAQ = AQUI.parent                                   # maquinaria
# ADAPTACIÓN OTROS-LLM (exp2-otros-llm-2026-12-13): las ENTRADAS de la ronda (eventos, enmiendas, preregistro, ENTRADAS*) son
# las de la ronda 3 original, en sólo lectura; las SALIDAS van al árbol de este alias (MAQ = <alias>/maquinaria).
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
PLANT = MAQ / "plantillas"
COMUN = MAQ / "comun"
V2 = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2")
G = V2 / "c2c3_mantle" / "guiones"
# ADAPTACIÓN OTROS-LLM: el alias es el nombre de la carpeta del árbol (<raíz>/<alias>/maquinaria); no hay otro sitio que lo diga.
# Por alias: (id del modelo, sha256 del lanzador c2c3_mantle/<alias>/lanza_<alias>.py tal como lo escribiría HOY
# prepara_modelo.py --modelo <id> en su sitio, sha256 de su configuración «pleno»).
MODELOS_R3 = {
    "deepseek-v3.2": ("deepseek.v3.2", "76ca3951f4477cbd83ff1f43dbc5274a7ece74836d1442120c22ec663dd947a6",
                      "59104c1c2873940e7d1b65c996c6677312d332fa6daf6e53cea8784ff2b86e9c"),
    "qwen3-235b": ("qwen.qwen3-235b-a22b-2507", "918972c6a56ad4600e5a166ddb4b26b7fba6a8373bee34c7da32667f752b4d90",
                   "36f67c332593487102f5712c2a1cb929c8a546dfeefc43f2705f9ca600f7fa4e"),
}
# BRAZO EXPLORATORIO POR CLI (I297, 14-dic-2026): dos alias más, sin Bedrock. Por alias: (el modelo que se pide a la CLI,
# sha256 de su configuración relevo/cli/config_cli_<alias>.json). El transporte está en relevo/cli_r3.py.
MODELOS_CLI = {
    "claude-opus-cc": ("opus", "1bf326dac35261805af705762399da17700c6ec7d2e7f83e61816df4ab57947c"),
    "gpt-luna-codex": ("gpt-6-luna", "47c7a2fd2c395e14678ece4a5640785b070dece79b49b7c49fd9eb846d75c9ce"),   # 14-dic: encierro
}
if str(AQUI) not in sys.path:
    sys.path.insert(0, str(AQUI))
import cli_r3 as CLI                   # noqa: E402
CLI_T = CLI.transporte_de(MAQ.parent.name) if MAQ.parent.name in MODELOS_CLI else None     # "claude" | "codex" | None
if MAQ.parent.name not in MODELOS_R3 and not CLI_T:
    raise SystemExit("mantle_r3: este árbol (%s) no es de ningún alias de MODELOS_R3 %s ni de MODELOS_CLI %s"
                     % (MAQ.parent, sorted(MODELOS_R3), sorted(MODELOS_CLI)))
K = (MAQ / "relevo" / "cli") if CLI_T else V2 / "c2c3_mantle" / MAQ.parent.name
RONDA2_ADAPTACION = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda2-2026-12-01/adaptacion")
for _p in (str(PLANT), str(MAQ), str(G)):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import mantle_comun as MC              # noqa: E402
import corre_mantle as CM              # noqa: E402
import comprueba_autorizacion as CA    # noqa: E402
import escribe_autorizacion as EA      # noqa: E402
import presupuesto_mantle as PT        # noqa: E402
import compara_precio as CP            # noqa: E402
from comun import condiciones as CC    # noqa: E402

PY = MC.PY
ALIAS = MAQ.parent.name                             # ADAPTACIÓN OTROS-LLM: antes "kimi-k2.5"
MODELO = (MODELOS_CLI if CLI_T else MODELOS_R3)[ALIAS][0]
# ADAPTACIÓN OTROS-LLM, SÓLO EN EL ENSAYO EN SECO (como ESCANER_EXTRA_ENSAYO): EXP2_LANZADOR_ENSAYO=<carpeta llamada como el
# alias> con una copia byte a byte del lanzador esperado y de config/. En real no vale: el lanzador es el de c2c3_mantle/<alias>.
if CLI_T and os.environ.get("EXP2_LANZADOR_ENSAYO"):
    raise SystemExit("EXP2_LANZADOR_ENSAYO es de los brazos de mantle; el brazo CLI (%s) no tiene lanzador de mantle" % ALIAS)
if os.environ.get("EXP2_LANZADOR_ENSAYO"):
    if not MC.ensayo_dir():
        raise SystemExit("EXP2_LANZADOR_ENSAYO sólo vale en el ensayo en seco (MANTLE_ENSAYO)")
    K = Path(os.environ["EXP2_LANZADOR_ENSAYO"]).resolve()
    if K.name != ALIAS:
        raise SystemExit("EXP2_LANZADOR_ENSAYO (%s) no es la carpeta del alias %s" % (K, ALIAS))
if CLI_T:                                           # brazo CLI: sin lanzador de mantle; la configuración es la del árbol
    LANZADOR_MODELO = None
    CONFIG_PLENO = (K / ("config_cli_%s.json" % ALIAS), MODELOS_CLI[ALIAS][1])
else:
    LANZADOR_MODELO = (K / ("lanza_%s.py" % ALIAS), MODELOS_R3[ALIAS][1])
    CONFIG_PLENO = (K / "config" / ("config_mantle_%s.json" % ALIAS), MODELOS_R3[ALIAS][2])
from comun import dominio as CD, entradas as CE    # noqa: E402
EVENTOS_TB = (RONDA / "eventos" / CE.EVENTOS["TB"][0], CE.EVENTOS["TB"][1])          # eventos_TB_v2.jsonl
ENMIENDA = (RONDA / "ENTRADAS_ENMIENDA_DOMINIO.md", "780aa76268f4e506f8b51ac4c08ca7be82218346fa3e248619e291011fd9c62f")
PREREGISTRO = RONDA / CE.PREREGISTRO_NOMBRE
MANIFIESTO_EVENTOS = RONDA / "eventos" / "MANIFIESTO_EVENTOS.txt"
MARGEN_ENTRADA_PCT = 10                             # TOKENS.md: cada estimación, con un 10 % de margen
TRANSPORTE = ("TIMEOUT", "ERROR_CONEXION", "ERROR_HTTP", "ERROR_ARNES", "CUSTODIA_RECHAZADA")   # errores de transporte
FIN_SI = MC.FIN_SI                                  # el delimitador del heredoc entrecomillado de las palabras
QUITAR_ENTORNO = ("AWS_BEARER_TOKEN_BEDROCK", "LLM_SEMILLA_BASE_C3")


class Para(Exception):
    """Algo no se cumple: quien llama decide cómo pararse (sin traza)."""


def para_dentro(quien, motivo):
    """Una orden interna (ya dentro de con_bedrock.sh, con su reserva hecha) que no arranca: sale 3 sin llamar a nada."""
    print("%s: NO arranca (la reserva de con_bedrock.sh ya está apuntada; no se ha llamado a nada): %s" % (quien, motivo),
          file=sys.stderr)
    sys.exit(3)


# ------------------------------------------------------------------ huellas, horas y ficheros
def sha(p):
    return MC.sha(p)


def sha_bytes(b):
    return MC.sha_bytes(b)


def huella(obj):
    return CC.huella(obj)


def ahora_iso():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def sello_carpeta():
    """Un nombre de carpeta o de fichero que no se repite (hasta el microsegundo)."""
    return datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")


def escribe_json(ruta, obj):
    """Un JSON de estado nuestro (se puede reescribir): temporal + os.replace."""
    ruta = Path(ruta)
    tmp = ruta.parent / (".%s.%d.tmp" % (ruta.name, os.getpid()))
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(json.dumps(obj, indent=1, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, ruta)
    return sha(ruta)


def escribe_exclusivo(ruta, datos):
    """Un fichero que no existía (si existe, FileExistsError): no se pisa nada."""
    ruta = Path(ruta)
    ruta.parent.mkdir(parents=True, exist_ok=True)
    with open(ruta, "xb") as f:
        f.write(datos)
        f.flush()
        os.fsync(f.fileno())
    return sha_bytes(datos)


def bytes_contrato(obj):
    """Los bytes de una respuesta del relevo: la misma forma que rt/relevo.escribe_entero del runtime."""
    return (json.dumps(obj, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8")


def publica_local(ruta, datos):
    """Deja `datos` en `ruta` de una vez y SIN PISAR: temporal con punto en la misma carpeta, fsync y un enlace duro
    (os.link falla si `ruta` ya existe). Quien lee no ve nunca un fichero a medias. FileExistsError si ya estaba."""
    ruta = Path(ruta)
    tmp = ruta.parent / (".%s.%d.tmp" % (ruta.name, os.getpid()))
    with open(tmp, "wb") as f:
        f.write(datos)
        f.flush()
        os.fsync(f.fileno())
    try:
        os.link(tmp, ruta)
    finally:
        os.unlink(tmp)
    return sha_bytes(datos)


def json_estricto(datos):
    """JSON estricto (sin claves repetidas, sin NaN ni Infinity), de bytes UTF-8."""
    def sin_dup(pares):
        d = {}
        for k, v in pares:
            if k in d:
                raise ValueError("clave repetida %r" % k)
            d[k] = v
        return d

    def sin_constantes(c):
        raise ValueError("constante %s" % c)
    return json.loads(datos.decode("utf-8"), object_pairs_hook=sin_dup, parse_constant=sin_constantes)


def carga_modulo(nombre, ruta, sha_esperada=None):
    ruta = Path(ruta)
    if sha_esperada is not None and sha(ruta) != sha_esperada:
        raise Para("%s no es el fijado (sha256 %s…)" % (ruta, sha_esperada[:12]))
    spec = importlib.util.spec_from_file_location(nombre, str(ruta))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def ancla_modelo():
    """El ANCLA del lanzador del alias (las configuraciones, los guiones y el código que se ensayaron), por su sha.
    ADAPTACIÓN OTROS-LLM: antes ancla_kimi(), con el lanzador de kimi-k2.5."""
    if CLI_T:
        CM.para("el brazo CLI (%s) no tiene ancla de mantle: va por lanza_tanda_c3.py sonda/llama con su configuración" % ALIAS)
    p, h = LANZADOR_MODELO
    if not p.is_file() or sha(p) != h:
        CM.para("el lanzador de %s (%s) no es el fijado (%s…): hay que prepararlo otra vez con prepara_modelo.py --modelo %s "
                "en su sitio, y lo decide Adrián" % (ALIAS, p, h[:12], MODELO))
    return carga_modulo("lanza_%s_ancla_r3" % ALIAS.replace("-", "_").replace(".", "_"), p).ANCLA


ancla_kimi = ancla_modelo                           # ADAPTACIÓN OTROS-LLM: el nombre de antes, para pruebas/relevo/ensayo_relevo.py


_CONSTRUYE = []


def construye():
    """plantillas/construye.py, importado una vez (sus funciones no cambian de nombre: orden de la coordinación)."""
    if not _CONSTRUYE:
        import construye as modulo          # noqa: E402  (plantillas/ en sys.path)
        _CONSTRUYE.append(modulo)
    return _CONSTRUYE[0]


def eventos(clase):
    """Los eventos de una clase, fijados por huella: S1 y S3 por construye.carga_eventos (MANIFIESTO_EVENTOS y sha); TB igual,
    con su línea del MANIFIESTO."""
    K_ = construye()
    if clase in ("S1", "S3"):
        return K_.carga_eventos(clase)[0]
    if clase != "TB":
        raise ValueError(clase)
    ruta, h = EVENTOS_TB              # eventos_TB_v2.jsonl: no está en MANIFIESTO_EVENTOS (carpeta de sólo lectura); su huella,
    datos, _ = K_.lee_fijado(ruta, h, "eventos_TB")      # en comun/entradas.EVENTOS (coordinación, 3-dic 15:51)
    return [json.loads(l) for l in datos.decode("utf-8").splitlines() if l.strip()]


# ------------------------------------------------------------------ tope, libro y reserva por llamada
def tope_de(carpeta_cb):
    t = json.loads((Path(carpeta_cb) / "tope.json").read_text(encoding="utf-8"))
    return t["tope_usd"], t["precios_pesimistas"]


def reservado(carpeta_cb):
    """(lo reservado en gasto.jsonl, filas): la misma suma que con_bedrock.sh."""
    _, filas, hecho = PT.lee(carpeta_cb)
    return hecho, len(filas)


def u_con_bedrock(precios):
    """Lo que reserva con_bedrock.sh por cada llamada que se le declara (la entrada y la salida máximas de tope.json)."""
    return PT.por_llamada(precios)


def techo4(x):
    """Hacia arriba, a la diezmilésima (la reserva nunca se queda por debajo de la cuenta)."""
    return math.ceil(round(x * 10000, 6)) / 10000.0


def precio_de_tope(tope, config):
    """M1 (decisión 9): TOPE.JSON MANDA EN LOS PRECIOS. → (pasa, info, motivos). Pasa si tope.json trae precios pesimistas de
    entrada y de salida y tokens máximos válidos, y si su salida máxima por llamada cubre el límite COMPLETO de la
    configuración. No se compara con ninguna otra fuente. La entrada en caché se cuenta como cobrada: la reserva cobra toda la
    entrada al precio de entrada, sin descuento."""
    motivos, info = [], {"tope": {"ruta": str(tope)}, "config": {"ruta": str(config)},
                         "regla": "tope.json manda en los precios; la entrada en caché se cuenta como cobrada"}
    try:
        t = json.loads(Path(tope).read_text(encoding="utf-8"))
        p = t["precios_pesimistas"]
        pe, ps = p["usd_por_millon_entrada"], p["usd_por_millon_salida"]
        te, ts = p["tokens_entrada_max_por_llamada"], p["tokens_salida_max_por_llamada"]
        info["tope"].update(sha256=sha(tope), usd_por_millon_entrada=pe, usd_por_millon_salida=ps, tokens_entrada_max=te,
                            tokens_salida_max=ts, tope_usd=t.get("tope_usd"))
    except (OSError, ValueError, KeyError, TypeError) as e:
        return False, info, ["tope.json no se lee o no trae precios_pesimistas completos: %s" % e]

    def bien(x):
        return isinstance(x, (int, float)) and not isinstance(x, bool) and x > 0
    if not all(bien(x) for x in (pe, ps, te, ts)) or not bien(t.get("tope_usd")):
        motivos.append("tope.json: precios, tokens máximos o tope no válidos: %r" % [pe, ps, te, ts, t.get("tope_usd")])
    try:
        lim = json.loads(Path(config).read_text(encoding="utf-8"))["limite_tokens"]
        info["config"].update(sha256=sha(config), limite_tokens=lim)
        if bien(ts) and ts < lim:
            motivos.append("tope.json reserva %d tokens de salida por llamada y la configuración pide hasta %d" % (ts, lim))
    except (OSError, ValueError, KeyError) as e:
        motivos.append("la configuración no se lee: %s" % e)
    if not motivos:
        info["reserva_por_llamada_usd"] = round((te * pe + ts * ps) / 1e6, 6)
    return not motivos, info, motivos


def exceso_de_tokens(precios, reserva, tokens_in, tokens_out):
    """L7: lo que cuesta de más una llamada cuyos tokens reales pasan de los reservados (entrada o salida), a los precios de
    tope.json, hacia arriba a la diezmilésima. 0.0 si no pasa."""
    ein = max(0, int(tokens_in or 0) - int(reserva["entrada_reservada"]))
    eout = max(0, int(tokens_out or 0) - int(reserva["salida_reservada"]))
    if not ein and not eout:
        return 0.0
    return techo4((ein * precios["usd_por_millon_entrada"] + eout * precios["usd_por_millon_salida"]) / 1e6)


def comprueba_preregistro(ens):
    """Decisión 16. En el ensayo en seco no se exige (→ None). En real: el preregistro (R3/PREREGISTRO_RONDA3.md) existe, está
    en sólo lectura y su sha256 es comun/entradas.PREREGISTRO_SHA; con PREREGISTRO_SHA = None (no congelado), no. → None o el
    motivo."""
    if ens:
        return None
    return motivo_preregistro(PREREGISTRO, CE.PREREGISTRO_SHA)


def motivo_preregistro(ruta, sha_esperado):
    ruta = Path(ruta)
    if sha_esperado is None:
        return "el preregistro no está congelado (comun/entradas.PREREGISTRO_SHA es None): no se corre de verdad"
    if not ruta.is_file():
        return "no existe el preregistro %s" % ruta
    if os.access(ruta, os.W_OK) or (ruta.stat().st_mode & 0o222):
        return "el preregistro %s no está en sólo lectura" % ruta
    if sha(ruta) != sha_esperado:
        return "el preregistro %s no tiene el sha256 fijado (%s…)" % (ruta, str(sha_esperado)[:16])
    return None


def motivo_anclado(ruta, sha_esperado, que):
    """Un fichero anclado (las enmiendas de S1b): existe, en sólo lectura y con su sha256. → None o el motivo."""
    ruta = Path(ruta)
    if not ruta.is_file():
        return "no existe %s (%s)" % (que, ruta)
    if os.access(ruta, os.W_OK) or (ruta.stat().st_mode & 0o222):
        return "%s (%s) no está en sólo lectura" % (que, ruta)
    if sha(ruta) != sha_esperado:
        return "%s (%s) no tiene el sha256 fijado (%s…)" % (que, ruta, str(sha_esperado)[:16])
    return None


def comprueba_enmiendas_s1b(ens, raiz=None):
    """S1b (enmiendas A1, A2 y A3 del preregistro, 6-dic): en real, las TRES en sólo lectura y con su sha256
    (comun/entradas.ENMIENDAS_S1B). En el ensayo en seco no se exige (→ None). → None o el motivo."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_S1B, raiz)


def comprueba_enmiendas_s1c(ens, raiz=None):
    """S1c (enmiendas A4, la herramienta de evaluación, y A5, el mínimo de 71 y los límites): en real, las CINCO enmiendas
    (A1–A5) en sólo lectura y con su sha256 (comun/entradas.ENMIENDAS_S1C), además del preregistro v1. En el ensayo en seco
    no se exige. → None o el motivo."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_S1C, raiz)


def comprueba_enmiendas_s1d(ens, raiz=None):
    """S1d (enmiendas A6, la repetición de S1c con la herramienta arreglada, y A7, el listón de 0,90 y una respuesta
    congelada): en real, las SIETE enmiendas (A1–A7) en sólo lectura y con su sha256 (comun/entradas.ENMIENDAS_S1D), además
    del preregistro v1. En el ensayo en seco no se exige."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_S1D, raiz)


def comprueba_enmiendas_s1e(ens, raiz=None):
    """S1e (enmiendas A8–A15: la estabilidad de la distinción añadida, nueva, necesaria y en UNA región de al menos 16 eventos,
    la primera que pasa, un error del modelo nunca para la tanda) y su revalidación (A15 §2): en real, las QUINCE enmiendas
    (A1–A15) en sólo lectura y con su sha256
    (comun/entradas.ENMIENDAS_S1E), además del preregistro."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_S1E, raiz)


def comprueba_error_medido(ens, raiz=None):
    """A21 §2: en real, el fichero del error medido (comun/entradas.ERROR_MEDIDO_S1), en sólo lectura y con su huella. Con
    `raiz` (una copia, como para las enmiendas), el de esa carpeta, por su nombre (revisión del código de S1f, L3)."""
    if ens:
        return None
    rel, h = CE.ERROR_MEDIDO_S1
    return motivo_anclado(Path(raiz) / Path(rel).name if raiz else MAQ / rel, h, "el error medido (A21 §2)")


def comprueba_enmiendas_s1f(ens, raiz=None):
    """S1f (A21: la estabilidad con el margen de 2 errores medidos y la zona de 12): en real, las VEINTIUNA enmiendas (A1–A21)
    en sólo lectura y con su sha256 (comun/entradas.ENMIENDAS_S1F), además del preregistro, y el fichero del error medido."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_VIGENTES, raiz) or comprueba_error_medido(ens, raiz)


def comprueba_enmiendas_s3b(ens, raiz=None):
    """La tanda «S3b» (A21 §5: la de S3 de después de S1f, con la regla de la A16 sin cambios): en real, A1–A21
    (comun/entradas.ENMIENDAS_S3B), además del preregistro."""
    return comprueba_enmiendas_vigentes(ens, raiz)


def comprueba_enmiendas_s3(ens, raiz=None):
    """La tanda S3 (A16: la primera que pasa, la zona de c_G1 sin fallos y con un éxito seguro, la admisión por 16 cruces sin
    fallo; A17: el tope de 110 $; A18: declaraciones): en real, las DIECIOCHO enmiendas (A1–A18) en sólo lectura y con su sha256
    (comun/entradas.ENMIENDAS_S3), además del preregistro."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_S3, raiz)


def comprueba_enmiendas_vigentes(ens, raiz=None):
    """Lo que se lance desde ahora (revisión del código de S1f, L2): en real, TODAS las enmiendas vigentes
    (comun/entradas.ENMIENDAS_VIGENTES, una sola lista), en sólo lectura y con su sha256, además del preregistro."""
    return comprueba_enmiendas(ens, CE.ENMIENDAS_VIGENTES, raiz)


def comprueba_enmiendas_prueba(ens, raiz=None):
    """La prueba por episodio (A19 y A20): en real, las VEINTE enmiendas (A1–A20) en sólo lectura y con su sha256
    (comun/entradas.ENMIENDAS_PRUEBA), además del preregistro. Desde la revisión del código de S1f (L2): todas las
    vigentes (A1–A24 desde la A24 §5), la misma lista que S1f y «S3b»."""
    return comprueba_enmiendas_vigentes(ens, raiz)


def ruta_del_campo(motivo):
    """A19 §5: de un motivo de rechazo de una decisión, SÓLO la ruta del campo («decision_c2.objetivo.d»), nunca el valor ni
    el texto que escribió el modelo ni los nombres de sus claves de más. "" si el motivo no empieza por una ruta."""
    m = re.match(r"(decision_c[23](?:\.[a-z_]+)*)(?=[:\s]|$)", str(motivo or ""))
    return m.group(1) if m else ""


def comprueba_congeladas_s1(ens, sha_lib):
    """A16 (anclas de S3): en real, la v2 y la calibración de S1 CONGELADAS por su huella: CONGELADA_S1.json con su
    salida_S1.json (salida_s1_congelada), liberacion_v2.json y calibracion_S1.json en la carpeta de las congeladas con la
    huella del acta, y la v2 que se pasa (sha_lib) es ésa. En el ensayo, sólo si hay congelada (como antes). → None o el
    motivo."""
    try:
        sal, info = salida_s1_congelada(sha_lib)
    except ErrorSalidaS1 as e:
        return "la salida de S1 congelada: %s" % e
    if sal is None:
        return None if ens else "A16: la tanda S3 va sobre la v2 y la calibración de S1 CONGELADAS, y no hay congelada"
    d = congeladas_dir()
    acta = json.loads((d / CONGELADA_S1).read_text(encoding="utf-8"))
    for n in ("liberacion_v2.json", "calibracion_S1.json"):
        if not (d / n).is_file() or sha(d / n) != (acta.get("ficheros") or {}).get(n):
            return "A16: %s no es el congelado (su huella no es la de %s)" % (n, CONGELADA_S1)
    if not ens:                    # en real, además, las huellas fijadas en comun/entradas (revisión en contra de S3, hallazgo 5)
        fijadas = {"liberacion_v2.json": CE.V2_CONGELADA_SHA, "calibracion_S1.json": CE.C_S1_CONGELADA_SHA}
        if any(h is None for h in fijadas.values()):
            return ("las huellas de la v2 y la c_S1 no están fijadas en comun/entradas (A23 §2: van las congeladas de S1e, "
                    "7f94d433… y 6a2aa788…): no se sigue")
        for n, h in fijadas.items():
            if sha(d / n) != h:
                return "%s no es el congelado fijado en comun/entradas (%s…)" % (n, h[:12])
        if sha_lib is not None and sha_lib != CE.V2_CONGELADA_SHA:
            return "la v2 de la tanda S3 no es la congelada fijada en comun/entradas (%s…)" % CE.V2_CONGELADA_SHA[:12]
    return None


def comprueba_enmiendas(ens, enmiendas, raiz=None):
    if ens:
        return None
    for nombre, h in enmiendas:
        m = motivo_anclado(Path(raiz or RONDA) / nombre, h, "la enmienda %s" % nombre)
        if m:
            return m
    return None


def comprueba_dominio(ens):
    """Decisión 7. En real, el dominio del objetivo tiene que estar aprobado (comun/dominio_objetivo.json); en el ensayo no
    se exige. → None o el motivo."""
    if ens:
        return None
    try:
        d = CD.carga()
    except (OSError, ValueError, CC.Rechazo) as e:
        return "comun/dominio_objetivo.json no se lee: %s" % e
    return None if d["aprobado"] else "el dominio del objetivo no está aprobado (comun/dominio_objetivo.json): no se corre de verdad"


def reserva_por_llamada(precios, tokens_estimados, limite_salida):
    te0 = int(precios["tokens_entrada_max_por_llamada"])
    est = int(tokens_estimados)
    con_margen = -(-est * (100 + MARGEN_ENTRADA_PCT) // 100)
    te = max(te0, con_margen)
    ts = int(limite_salida)
    exacto = (te * precios["usd_por_millon_entrada"] + ts * precios["usd_por_millon_salida"]) / 1e6
    return {"tokens_estimados": est, "entrada_con_margen": con_margen, "entrada_de_tope_json": te0,
            "entrada_reservada": te, "salida_reservada": ts, "usd": techo4(exacto), "usd_exacto": round(exacto, 6),
            "cuenta": "%d × %g + %d × %g $/M" % (te, precios["usd_por_millon_entrada"], ts, precios["usd_por_millon_salida"])}


def apunta_fila(carpeta_cb, usd, motivo, llamadas=1):
    """Una fila de gasto.jsonl con la forma de las de con_bedrock.sh («cuando», «llamadas», «reserva_usd», «motivo»), sólo si
    lo ya reservado + usd cabe en el tope. → (cabe, reservado antes, tope). `llamadas` 0 para un complemento de reserva."""
    tope, _ = tope_de(carpeta_cb)
    hecho, _ = reservado(carpeta_cb)
    if hecho + usd > tope + 1e-9:
        return False, hecho, tope
    fila = {"cuando": ahora_iso(), "llamadas": llamadas, "reserva_usd": usd, "motivo": motivo}
    with open(Path(carpeta_cb) / "gasto.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(fila, ensure_ascii=False) + "\n")
        f.flush()
        os.fsync(f.fileno())
    return True, hecho, tope


def comprueba_dentro(carpeta_cb, h_aut, sello, llamadas, ens):
    """¿Corre esta orden DENTRO de con_bedrock.sh, con la reserva de SU autorización? → None, o el motivo."""
    tok = os.environ.get("AWS_BEARER_TOKEN_BEDROCK") or ""
    if not tok:
        return "no corre dentro de con_bedrock.sh: no hay clave en el entorno"
    if ens is None and "ENSAYO" in tok:
        return "la clave del entorno es la falsa del ensayo en seco: en real no vale"
    for v in ("AWS_CONFIG_FILE", "AWS_SHARED_CREDENTIALS_FILE"):
        if os.environ.get(v) != "/dev/null":
            return "no corre dentro de con_bedrock.sh: %s no es /dev/null" % v
    try:
        filas = MC.filas_libro(carpeta_cb)
    except (OSError, UnicodeDecodeError) as e:
        return "gasto.jsonl no se lee: %s" % e
    con = [i for i, x in enumerate(filas) if h_aut in x]
    if len(con) != 1 or con[0] != len(filas) - 1:
        return ("la reserva de esta orden no es la última fila de gasto.jsonl (filas con su autorización: %d de %d)"
                % (len(con), len(filas)))
    try:
        d = json.loads(filas[-1])
    except ValueError:
        return "la última fila de gasto.jsonl no es JSON"
    if d.get("llamadas") != llamadas or sello not in str(d.get("motivo")):
        return "la última fila de gasto.jsonl no reserva %d llamada(s) con el sello de esta autorización" % llamadas
    return None


# ------------------------------------------------------------------ autorizaciones
def juzga_autorizacion(datos, clave, sha_config, en_paso, ens, ahora=None):
    """Las reglas de comprueba_autorizacion.juzga (forma, sin la marca del ensayo en real, ni futura ni de hace más de 2 h,
    su clave, el modelo y el sha de la configuración) con la clave de aquí, y que la línea «Paso:» lleve cada texto de
    `en_paso` (huellas enteras). → None, o el motivo."""
    an = CA.analiza(datos)
    if an["motivo"]:
        return an["motivo"]
    if not ens and MC.MARCA_ENSAYO.lower() in an["palabras"].lower():
        return "la autorización es del ensayo en seco («%s»): en real no vale" % MC.MARCA_ENSAYO
    ahora = time.time() if ahora is None else ahora
    if an["epoca"] - ahora > CA.FUTURO_S:
        return "la hora de la autorización está en el futuro (%s)" % an["instante"]
    if ahora - an["epoca"] > MC.VENTANA_H * 3600:
        return "la autorización es de hace más de %.1f h (%s): hace falta un sí nuevo" % (MC.VENTANA_H, an["instante"])
    if an["clave"] != "Clave: " + clave:
        return "la autorización no es de este paso: su línea de clave no es «Clave: %s»" % clave
    if not CA.rx_modelo(MODELO).search(an["modelo"]) or ("config sha256 %s" % sha_config) not in an["modelo"]:
        return "la línea «Modelo:» no nombra %s con la config sha256 %s" % (MODELO, sha_config)
    pasos = [x for x in bytes(datos).decode("utf-8").split("\n") if x.startswith("Paso:")]
    if len(pasos) != 1:
        return "hace falta exactamente una línea «Paso:» (hay %d)" % len(pasos)
    for t in en_paso:
        if t not in pasos[0]:
            return "la línea «Paso:» no lleva «%s»" % t
    return None


def sellos_vistos(ens, carpetas):
    """Los sellos que ya existen (las gastadas del 28-nov, el libro y las autorizaciones de esas carpetas; en real, también
    las de los alias de mantle y las de la ronda 2): sólo para no repetir un instante."""
    vistos = set(MC.SELLOS_GASTADOS)
    if CLI_T:                                   # brazo CLI: su libro propio y las autorizaciones del árbol (o del ensayo);
        libro = " ".join(json.dumps(f, ensure_ascii=False) for f in CLI.filas(libro_cli(ens)))   # ni gasto.jsonl ni mantle
        for c in [Path(c) for c in carpetas] + [carpeta_sondas(ens), raiz_tandas(ens) / "real"]:   # todas las del árbol:
            if c.is_dir():                                     # las de las tandas y las de las sondas comparten instantes
                for f in list(c.glob("AUTORIZACION*.txt")) + list(c.glob("*/AUTORIZACION*.txt")):
                    s, _ = CA.sello(f)
                    if s:
                        vistos.add(s)
        return vistos, libro
    try:
        libro = " ".join(MC.filas_libro(MC.carpeta_bedrock(ens)))
    except (OSError, UnicodeDecodeError):
        libro = ""
    dirs = [Path(c) for c in carpetas]
    if not ens:
        dirs += [d / "real" / c for d in MC.MANTLE.iterdir() if (d / "config" / "VARIANTES.json").is_file()
                 for c in MC.CONDS]
        dirs += [RONDA2_ADAPTACION / "real" / c for c in ("C2A", "C3A")]
    for c in dirs:
        if c.is_dir():
            for f in c.glob("AUTORIZACION*.txt"):
                s, _ = CA.sello(f)
                if s:
                    vistos.add(s)
    return vistos, libro


def palabras(palabras_de):
    """Las palabras de Adrián: de un fichero (escrito sin shell) o de un heredoc entrecomillado por la entrada estándar."""
    if palabras_de:
        return Path(palabras_de).read_bytes()
    if sys.stdin.isatty():
        raise Para("las palabras llegan por un heredoc entrecomillado (<<'%s') o con --palabras-de" % FIN_SI)
    return sys.stdin.buffer.read()


def linea_modelo(variante_txt, sha_cfg):
    v = MC.lee_variantes(K)
    return "%s en Amazon Bedrock por el punto bedrock-mantle (%s, %s; %s) · config sha256 %s" % (
        v["nombre"], v["modelo"], MC.REGION, variante_txt, sha_cfg)


def escribe_autorizacion(salida, clave, paso, modelo_linea, lineas_extra, reserva_txt, crudo, ens, carpetas, tope_linea=None):
    """Escribe una autorización con la forma de las de la ronda 2, línea a línea: «Sí de Adrián: «…»», «Hora:» (de `date`),
    «Clave:», «Paso:», «Modelo:», las líneas de `lineas_extra` y «Tope:». Varias líneas de sí → una, con « / ». No juzga las
    palabras. No pisa. El instante es nuevo: si ese segundo ya está usado, espera al siguiente. Brazo CLI: `tope_linea` es
    el texto de la línea «Tope:» (sin Bedrock ni reserva) y no se lee tope.json."""
    salida = Path(salida)
    if salida.exists():
        raise Para("%s ya existe: una autorización no se pisa" % salida)
    try:
        texto, n_lineas = EA.palabras_en_una_linea(crudo.decode("utf-8"))
    except UnicodeDecodeError:
        raise Para("las palabras no son UTF-8")
    if len(texto.encode("utf-8")) > EA.MAX_BYTES:
        raise Para("las palabras pasan de %d bytes: no es un sí" % EA.MAX_BYTES)
    for l in lineas_extra:
        if l.split(":", 1)[0] in ("Sí de Adrián", "Hora", "Clave", "Paso", "Modelo", "Tope") or "\n" in l:
            raise Para("línea extra no admitida: %r" % l[:40])
    if tope_linea is None and CLI_T:
        raise Para("el brazo CLI escribe su línea «Tope:» (sin Bedrock ni reserva)")
    if tope_linea is not None and "\n" in tope_linea:
        raise Para("la línea «Tope:» no lleva saltos de línea")
    tope = tope_de(MC.carpeta_bedrock(ens))[0] if tope_linea is None else None
    vistos, libro = sellos_vistos(ens, carpetas)
    for _ in range(6):
        h = MC.hora()
        se = MC.sello_de_instante(h[:19]) if len(h) >= 19 else None
        if se and se not in vistos and se not in libro:
            break
        time.sleep(1.05)
    else:
        raise Para("no se consigue un instante que no esté ya usado")
    if tope_linea is None:
        cuerpo = ("Sí de Adrián: «%s»\nHora: %s\nClave: %s\nPaso: %s\nModelo: %s\n%s"
                  "Tope: %s $ (bedrock_exp2_2026-11-27/tope.json); esta orden reserva %s\n"
                  % (texto, h, clave, paso, modelo_linea, "".join(l + "\n" for l in lineas_extra), "%g" % tope, reserva_txt))
    else:
        cuerpo = ("Sí de Adrián: «%s»\nHora: %s\nClave: %s\nPaso: %s\nModelo: %s\n%sTope: %s\n"
                  % (texto, h, clave, paso, modelo_linea, "".join(l + "\n" for l in lineas_extra), tope_linea))
    salida.parent.mkdir(parents=True, exist_ok=True)
    with open(salida, "x", encoding="utf-8") as f:
        f.write(cuerpo)
    se, inst = CA.sello(salida)
    return {"ruta": str(salida), "sha256": sha(salida), "sello": se, "instante": inst, "clave": clave,
            "lineas_del_si": n_lineas}


# ------------------------------------------------------------------ BRAZO EXPLORATORIO POR CLI (I297, 14-dic-2026)
VENTANA_SONDA_H = 24                                # la sonda que vale para llamar: la última, de hace menos de 24 h


def raiz_tandas(ens):
    return (Path(ens) / "tandas") if ens else MAQ / "tandas"


def libro_cli(ens):
    """El libro propio del brazo CLI: una fila por sonda, por inicio de tanda y por llamada (tokens, duración, modelo
    servido). En real, tandas/real/libro_cli.jsonl del árbol; en el ensayo, el de su carpeta. NUNCA gasto.jsonl."""
    return raiz_tandas(ens) / "real" / "libro_cli.jsonl"


def carpeta_sondas(ens):
    return raiz_tandas(ens) / "real" / "sonda_cli"


def clave_cli(cond, paso):
    return "cli·%s·%s·%s" % (ALIAS, cond, paso)


def linea_modelo_cli(cfg, sha_cfg):
    if cfg["transporte"] == "claude":
        b = list(cfg.get("banderas") or [])
        esfuerzo = b[b.index("--effort") + 1] if "--effort" in b[:-1] else "sin --effort"
        txt = ("Claude Opus por la CLI de Claude Code (claude -p --model %s --effort %s: el binario de ~/.local/bin/claude "
               "invocado directamente, sin el lanzador claude-empresa, con CLAUDE_CONFIG_DIR %s; el modelo servido lo dice "
               "la sonda y se apunta en cada llamada)" % (cfg["modelo"], esfuerzo,
                                                          (cfg.get("entorno") or {}).get("CLAUDE_CONFIG_DIR")))
    else:
        enc = cfg.get("encierro") or {}
        txt = ("GPT por la CLI de Codex (codex exec -m %s, model_reasoning_effort xhigh, CODEX_HOME %s; el modelo servido no "
               "lo dice la CLI), lanzada DENTRO del encierro de %s con el perfil %s (sha256 %s): Codex no puede leer ni "
               "escribir fuera de su CODEX_HOME, de su carpeta de trabajo vacía (%s, sólo lectura) y de la de entrada/salida "
               "(%s), ni lanzar otras órdenes, ni conectar con nada local" % (
                   cfg["modelo"], (cfg.get("entorno") or {}).get("CODEX_HOME"), enc.get("sandbox_exec"),
                   Path(str(enc.get("perfil"))).name, str(enc.get("perfil_sha256"))[:16] + "…", cfg.get("directorio_trabajo"),
                   enc.get("io")))
    return "%s · brazo EXPLORATORIO (I297), sin Bedrock · config sha256 %s" % (txt, sha_cfg)


def tope_linea_cli(n):
    return ("sin Bedrock ni reserva (brazo exploratorio por CLI, I297): no hay tope en dólares; lo limita la cuota de la "
            "cuenta; esta orden hace como mucho %d llamada(s)" % n)


def no_usada_cli(datos, ens):
    """Que la autorización no se haya usado ya en el libro del brazo CLI (ni su sha256 ni su sello). → (sha, sello,
    instante) o Para."""
    h = sha_bytes(bytes(datos))
    an = CA.analiza(datos)
    if an["motivo"]:
        raise Para("autorización: %s" % an["motivo"])
    for f in CLI.filas(libro_cli(ens)):
        if f.get("autorizacion_sha256") == h or (an["sello"] and f.get("sello") == an["sello"]):
            raise Para("esta autorización ya se usó (libro_cli.jsonl, fila de %s): hace falta un sí nuevo" % f.get("cuando"))
    return h, an["sello"], an["instante"]


def comprueba_dentro_cli(ens, h_aut, sello):
    """La orden interna del brazo CLI sólo corre si la ÚLTIMA fila de inicio del libro propio es la de SU autorización (la
    apuntó el lanzador tras todas las comprobaciones, con el cerrojo puesto). → None o el motivo."""
    ini = [f for f in CLI.filas(libro_cli(ens)) if f.get("tipo") == "inicio"]
    if not ini or ini[-1].get("autorizacion_sha256") != h_aut or ini[-1].get("sello") != sello:
        return "la última fila de inicio de libro_cli.jsonl no es la de esta autorización"
    if sum(1 for f in ini if f.get("autorizacion_sha256") == h_aut) != 1:
        return "la autorización aparece en más de una fila de inicio"
    return None


def sonda_vigente(ens, h_cfg, cfg):
    """La última sonda del brazo CLI: tiene que pasar, con ESTA configuración (su sha256), con el modelo de la configuración
    (no uno pedido a mano con --modelo) y ser de hace menos de VENTANA_SONDA_H. → el modelo servido que dijo (el ancla:
    si cambia a mitad de la tanda, se para) o "" si la CLI no lo dice (Codex). Si no, Para."""
    d = carpeta_sondas(ens)
    hechas = sorted(p for p in d.glob("*/sonda.json")) if d.is_dir() else []
    if not hechas:
        raise Para("no hay sonda del brazo CLI (lanza_tanda_c3.py sonda): primero una sonda que pase")
    try:
        s = json.loads(hechas[-1].read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        raise Para("la última sonda no se lee: %s" % e)
    v = s.get("veredicto") or {}
    if not v.get("pasa"):
        raise Para("la última sonda (%s) no pasa: no se llama" % hechas[-1].parent.name)
    if s.get("config_sha256") != h_cfg or v.get("modelo_pedido") != cfg["modelo"]:
        raise Para("la última sonda no es de esta configuración (sha256 o modelo): hace falta una sonda con ella")
    if time.time() - float(s.get("epoca") or 0) > VENTANA_SONDA_H * 3600:
        raise Para("la última sonda es de hace más de %d h: hace falta otra" % VENTANA_SONDA_H)
    return v.get("modelo_servido") or ""


# ------------------------------------------------------------------ M1 (a) de la recomprobación 3: la salida de S1 congelada
SALIDA_S1, CONGELADA_S1 = "salida_S1.json", "CONGELADA_S1.json"
CLAVES_SALIDA_S1 = {"liberacion", "calibracion", "evidencia", "limitaciones"}


class ErrorSalidaS1(Exception):
    pass


def congeladas_dir():
    """tandas/congeladas (en el ensayo en seco, la de su carpeta): donde la tanda S1 congela su salida."""
    ens = MC.ensayo_dir()
    return (Path(ens) / "tandas" if ens else MAQ / "tandas") / "congeladas"


def salida_s1_congelada(sha_lib=None):
    """La salida de S1 congelada por la tanda S1 (salida_S1.json, con su huella en CONGELADA_S1.json), si existe: de ella
    salen las reglas del texto libre de S1 y de los números de c_S1 que el escáner aplica a S3 y a las fronteras.
    → (salida | None, info). Sin congelar todavía: (None, {"aviso": …}) y se aplica lo demás. Si existe y no casa (su
    huella, la de su liberación y su calibración con las congeladas, o, con sha_lib, que su liberación sea ESA v2), lanza
    ErrorSalidaS1: falla cerrado."""
    d = congeladas_dir()
    f = d / CONGELADA_S1
    if not f.exists():
        return None, {"salida_S1": None, "aviso": "todavía no hay salida de S1 congelada (%s): no se aplican las reglas de su "
                                                  "texto libre ni de los números de c_S1; se aplica lo demás" % d}
    try:
        acta = json.loads(f.read_text(encoding="utf-8"))
        fich = acta.get("ficheros") or {}
    except (OSError, ValueError, AttributeError) as e:
        raise ErrorSalidaS1("%s no se lee: %s" % (f, e))
    if SALIDA_S1 not in fich:
        raise ErrorSalidaS1("%s no lleva %s (congelada antes de la recomprobación 3): sin ella no se pueden aplicar las "
                            "reglas de la salida de S1" % (f, SALIDA_S1))
    try:
        b = (d / SALIDA_S1).read_bytes()
        sal = json.loads(b.decode("utf-8"))
    except (OSError, ValueError) as e:
        raise ErrorSalidaS1("%s no se lee: %s" % (d / SALIDA_S1, e))
    h = sha_bytes(b)
    if h != fich[SALIDA_S1] or CC.huella(sal) != h:
        raise ErrorSalidaS1("%s no tiene la huella de %s" % (SALIDA_S1, CONGELADA_S1))
    if not isinstance(sal, dict) or set(sal) != CLAVES_SALIDA_S1:
        raise ErrorSalidaS1("%s no tiene las claves %s" % (SALIDA_S1, sorted(CLAVES_SALIDA_S1)))
    if CC.huella(sal["liberacion"]) != fich.get("liberacion_v2.json") or \
            CC.huella(sal["calibracion"]) != fich.get("calibracion_S1.json"):
        raise ErrorSalidaS1("la liberación o la calibración de %s no son las congeladas" % SALIDA_S1)
    if sha_lib is not None and fich.get("liberacion_v2.json") != sha_lib:
        raise ErrorSalidaS1("la salida de S1 congelada es de otra v2 (%s…, no %s…)" % (str(fich.get("liberacion_v2.json"))[:12],
                                                                                    str(sha_lib)[:12]))
    return sal, {"salida_S1": {"ruta": str(d / SALIDA_S1), "sha256": h}, "congelada": {"ruta": str(f), "sha256": sha(f)}}


def comprueba_congelada_s3(ens, sha_cal):
    """La prueba por episodio (A16 y A18): en real, la c_G1 es la congelada por la tanda S3 (calibracion_S3.json con la huella
    de CONGELADA_S3.json) y la fijada en comun/entradas (C_G1_CONGELADA_SHA), y la que se pasa (sha_cal) es ésa. En el ensayo
    no se exige. → None o el motivo."""
    if ens:
        return None
    d = congeladas_dir()
    f = d / "CONGELADA_S3.json"
    if not f.exists():
        return "no hay calibración de S3 congelada (%s)" % f
    h = (json.loads(f.read_text(encoding="utf-8")).get("ficheros") or {}).get("calibracion_S3.json")
    if not (d / "calibracion_S3.json").is_file() or sha(d / "calibracion_S3.json") != h:
        return "calibracion_S3.json no es la congelada (su huella no es la de CONGELADA_S3.json)"
    if CE.C_G1_CONGELADA_SHA is None:
        return ("la huella de la c_G1 no está fijada en comun/entradas (A23 §2: va la congelada de S3, 44daa6ad…): no se "
                "sigue")
    if h != CE.C_G1_CONGELADA_SHA:
        return "la c_G1 congelada no es la fijada en comun/entradas (%s…)" % CE.C_G1_CONGELADA_SHA[:12]
    if sha_cal != h:
        return "la calibración de la prueba no es la c_G1 congelada (%s…)" % h[:12]
    return None


def anclas_prueba(ens, sha_lib, sha_cal):
    """Las anclas de la prueba por episodio en el relevo (al autorizar y al lanzar): el preregistro y las enmiendas vigentes
    (A1–A24), y la v2, la c_S1 y la c_G1 congeladas por su huella (las tres fijadas en comun/entradas; A23 §2: las de S1e y
    S3). En el ensayo, sólo lo que se exige en el ensayo."""
    return (comprueba_preregistro(ens) or comprueba_enmiendas_prueba(ens) or comprueba_congeladas_s1(ens, sha_lib)
            or comprueba_congelada_s3(ens, sha_cal))


def huella_salida_s1(sha_lib):
    """Para el montaje: la huella de la salida de S1 congelada, None si no la hay, o el error (el montaje no casará)."""
    try:
        _, info = salida_s1_congelada(sha_lib)
    except ErrorSalidaS1 as e:
        return {"error": str(e)[:200]}
    return (info.get("salida_S1") or {}).get("sha256")


# ------------------------------------------------------------------ montaje de los mensajes del relevo
def montaje(sha_lib, sha_cal):
    """Todo lo que decide un mensaje de frontera, por huella (también la salida de S1 congelada, de la que salen reglas del
    escáner: M1 de la recomprobación 3). → (detalle, huella del detalle)."""
    K_ = construye()
    m = {"construye.py": sha(PLANT / "construye.py"),
         "plantillas": {p.name: sha(p) for p in sorted(PLANT.glob("*.txt"))},
         "comun": {p.name: sha(p) for p in sorted(COMUN.iterdir()) if p.is_file() and p.suffix in (".py", ".json")},
         "eventos": {c: K_.EVENTOS[c][1] for c in sorted(K_.EVENTOS)},
         "ENTRADAS_PERSONAS.md": K_.SHA_ENTRADAS,
         "ENTRADAS_ENMIENDA_DOMINIO.md": sha(ENMIENDA[0]) if ENMIENDA[0].is_file() else None,
         "relevo": {n: sha(AQUI / n) for n in ("relevo_mac.py", "mantle_r3.py")},        # L6
         "escaner": sha(PLANT / "comprueba_mensajes.py"),                                # M-B: corre antes de mandar
         "liberacion_v2": sha_lib, "calibracion_S3": sha_cal,
         "salida_S1": huella_salida_s1(sha_lib)}                                         # M1 (a): sus reglas, en el escáner
    return m, huella(m)


# ------------------------------------------------------------------ M-B: el escáner antes de mandar
_ESCANER = []


def escaner():
    """plantillas/comprueba_mensajes.py, cargado una vez (pone plantillas/ y maquinaria/ en sys.path, como construye)."""
    if not _ESCANER:
        construye()
        _ESCANER.append(carga_modulo("comprueba_mensajes_r3", PLANT / "comprueba_mensajes.py"))
    return _ESCANER[0]


def escanea_herramienta(texto, n, maximo):
    """S1c (A4 §2: «the scanner checks every message, the tool's results included»): el escáner sobre UN mensaje de resultado
    de la herramienta antes de mandarlo (comprueba_mensajes.escanea_herramienta). → lista de fallos; vacía si pasa."""
    return escaner().escanea_herramienta(texto, n, maximo)


_PLANTILLAS = {}


def plantillas(v2=None, cal=None):
    """Las plantillas del escáner (comprueba_mensajes.plantillas_de), una vez por v2 y calibración."""
    clave = (None if v2 is None else CC.huella(v2), None if cal is None else CC.huella(cal))
    if clave not in _PLANTILLAS:
        _PLANTILLAS[clave] = escaner().plantillas_de(v2, cal)
    return _PLANTILLAS[clave]


def escanea_mensaje(msg, v2=None, salida_s1=None, cal=None):
    """M-B de la recomprobación (coordinación, 3-dic por la noche): el escáner sobre UN mensaje, justo antes de mandarlo
    (comprueba_mensajes.escanea_con_estructura). → la lista de fallos [(regla, parte, lo encontrado, por qué)]; vacía si pasa.
    Con las reglas fijas, las de los nombres de v2 y, desde la recomprobación 3 (M1 a), las de la salida de S1 congelada (su
    texto libre y los números de c_S1) cuando se le da; las de la v2 y de S1 cuentan contra la plantilla del mensaje (M1 b),
    así que una palabra que ya está en el texto fijo no para la prueba."""
    E_ = escaner()
    extras = E_.reglas_extra(v2=v2, salida_s1=salida_s1)
    extra = os.environ.get("ESCANER_EXTRA_ENSAYO")      # SÓLO en el ensayo en seco: una regla de más, para probar que se para
    if extra:
        if not MC.ensayo_dir():
            raise SystemExit("ESCANER_EXTRA_ENSAYO sólo vale en el ensayo en seco")
        extras.setdefault(msg["tipo"], []).append(("ensayo_extra", extra, None, "todo", "regla de prueba del ensayo en seco"))
    fallos, _ = E_.escanea_con_estructura(msg, extras, plantillas(v2, cal))
    return [(f[0], f[1], str(f[2])[:80], f[4]) for f in fallos]


# ------------------------------------------------------------------ una llamada
def _entero(x):
    return x if isinstance(x, int) and not isinstance(x, bool) else None


class Llamador:
    """Una llamada por el arnés de verdad (arnes_api.py, el del ANCLA), con la configuración anclada. El razonamiento se
    separa con corre_llm.separa_razonamiento (el mismo de la ronda 2) y se escribe aparte sin leerlo."""

    def __init__(self, config_uso, sha_uso, modo, registro_transporte):
        self.arnes_mod = carga_modulo("arnes_api_r3", MC.ARNES)
        self.cl = carga_modulo("corre_llm_r3", MC.CORRE_LLM)
        self.cfg = json.loads(Path(config_uso).read_text(encoding="utf-8"))
        self.arnes = self.arnes_mod.Arnes(str(config_uso), str(registro_transporte), modo=modo,
                                          sha256_config_esperado=sha_uso)

    def llama(self, mensajes):
        """→ (registro sin texto, separación). La separación lleva la respuesta y el razonamiento; quien llama los escribe
        con `guarda` y no lee el razonamiento."""
        t0 = time.time()
        try:
            r = self.arnes.llama(mensajes=mensajes)
        except Exception as e:                                       # noqa: BLE001  (el arnés se niega: nada salió)
            r = {"estado": "ERROR_ARNES", "texto": None, "cuerpo": None, "derivado": {}, "intentos": 0,
                 "estado_http": None, "id_llamada": None, "error": "%s: %s" % (type(e).__name__, str(e)[:300])}
        seg = round(time.time() - t0, 2)
        if r.get("estado") == "OK":
            sep = self.cl.separa_razonamiento(r.get("texto"), r.get("cuerpo"))
        else:
            sep = {"respuesta": None, "razonamiento": [], "estado": "NO_APLICA", "forma": None, "motivo": None}
        d = r.get("derivado") or {}
        uso = d.get("uso") if isinstance(d.get("uso"), dict) else {}
        det = uso.get("completion_tokens_details") if isinstance(uso.get("completion_tokens_details"), dict) else {}
        admitido, regla = MC.modelo_aceptado(self.cfg, d.get("modelo_devuelto"))
        devuelto = d.get("modelo_devuelto")
        reg = {"estado": r.get("estado"), "id_llamada": r.get("id_llamada"), "intentos": r.get("intentos"),
               "estado_http": r.get("estado_http"), "error_arnes": r.get("error"), "segundos": seg,
               "modelo_devuelto": None if devuelto in (None, "NO_DEVUELTO") else devuelto, "modelo_admitido": admitido,
               "regla_modelo": regla, "finish": d.get("finish_reason"), "tokens_in": _entero(uso.get("prompt_tokens")),
               "tokens_out": _entero(uso.get("completion_tokens")), "tokens_razonamiento": _entero(det.get("reasoning_tokens")),
               "motivo_sin_texto": d.get("motivo_sin_texto")}
        return reg, sep

    def guarda(self, carpeta_razonamiento, prefijo, sep, ruta_respuesta):
        """Escribe la respuesta final (si la hay) en `ruta_respuesta` y el razonamiento ÍNTEGRO, aparte, en
        carpeta_razonamiento/<prefijo>.<fuente>.txt, sin leerlo ni mirarlo. → registro (huellas y tamaños, sin texto)."""
        raz = []
        for fuente, t in sep["razonamiento"]:
            b = t.encode("utf-8")
            f = Path(carpeta_razonamiento) / ("%s.%s.txt" % (prefijo, fuente))
            raz.append({"fuente": fuente, "fichero": str(f.relative_to(Path(carpeta_razonamiento).parent)),
                        "sha256": escribe_exclusivo(f, b), "caracteres": len(t)})
        out = {"version": self.cl.VERSION_SEPARACION, "estado": sep["estado"], "forma": sep["forma"],
               "motivo": sep["motivo"], "razonamiento": raz, "respuesta_sha256": None}
        if sep["respuesta"] is not None:
            out["respuesta_sha256"] = escribe_exclusivo(ruta_respuesta, sep["respuesta"].encode("utf-8"))
        return out


def es_transporte(estado):
    return estado in TRANSPORTE
