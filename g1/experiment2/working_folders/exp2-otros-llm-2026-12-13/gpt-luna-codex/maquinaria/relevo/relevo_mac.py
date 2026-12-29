#!/usr/bin/env python3
"""Ronda 3 · el RELEVO del Mac: el que llama a Kimi K2.5 en cada frontera de C2 y de C3 (CONTRATO_INTERFACES.md §7;
PLAN_RONDA3_v3.md §A y §D) · 3-dic-2026.

QUÉ HACE. El bucle del gemelo (fase13c_g1sim.py, en gpuedge) deja cada petición en ~/exp2_g1_ronda3_prueba/relevo/
peticion_<id>.json y espera respuesta_<id>.json. Este proceso, en el Mac y DENTRO de con_bedrock.sh (la clave sólo en su
entorno: nunca en un fichero ni en gpuedge), recoge las peticiones por ssh con una conexión persistente (ControlMaster), y
por cada una:
  1. valida la FORMA de la petición (contrato §7: sus siete claves, el id igual al del nombre, la política, la frontera, el
     estado con las lecturas y los canales del formato de eventos; C2 sin base, C3 con base);
  2. en C3 con 0 candidatos NO llama (decisión de Adrián, 3-dic): responde con el error y sin llamada;
  3. monta el mensaje con plantillas/construye.py (mensaje_desde_peticion: C2 o C3 de frontera) desde las entradas fijadas
     por huella (eventos, ENTRADAS y v1 dentro de construye; la liberación v2 y la calibración de S3 por su sha). Antes,
     comprueba que el MONTAJE (construye.py, plantillas, comun/, eventos, ENTRADAS, v2 y calibración) es el de la
     autorización: si algo cambió durante la corrida, se para;
  3b. en C3, si la base de la petición no es la que da comun/base.py con la v2 y la calibración fijadas, NO llama: responde
     «base_no_casa» (L6 de la revisión del código; antes sólo lo apuntaba);
  3c. pasa el ESCÁNER por el mensaje (M-B): las reglas fijas, las de los nombres de la v2 y, en cuanto existe la salida de S1
     congelada (tandas/congeladas/salida_S1.json, por su huella; M1 de la recomprobación 3), las de su texto libre y de los
     números de c_S1. Las de la v2 y de S1 cuentan contra la plantilla del mensaje: lo que ya está en el texto fijo no para
     nada. Si no pasa, no llama: «relevo_parado» y se para (rc 15). Sin salida de S1 congelada, lo dice al arrancar y aplica
     lo demás;
  4. reserva el gasto de ESA llamada (mantle_r3.reserva_por_llamada, con los precios de tope.json y el límite de salida
     completo) y llama, por el arnés de verdad (una petición HTTP, sin reintentos). Si los tokens reales pasan de los
     reservados, reserva la diferencia en el libro (L7) y, si no cabe, se para tras dejar la respuesta;
  5. guarda el razonamiento aparte, SIN LEERLO (razonamiento/), y valida sólo la FORMA de la salida (decision_c2 o
     decision_c3, comun/esquemas.py). Las decisiones de frontera no citan eventos: no hay evidencia que traducir de ids cortos
     (construye.traduce_evidencia es de las salidas de S1 y S3);
  6. deja respuesta_<id>.json en la carpeta del relevo de forma ATÓMICA y SIN PISAR (temporal con punto y un enlace duro), con
     la forma del contrato: {"id", "decision", "llamada": {"estado", "modelo", "finish", "tokens_in", "tokens_out",
     "mensaje_sha"}, "error"}. Una copia queda en el Mac (respuestas/);
  7. lo apunta en registro.jsonl (sin el razonamiento ni el texto: huellas, modelo, finish, tokens y reserva).
Una petición repetida (el mismo id) no se vuelve a llamar: el id se apunta en llamadas_hechas.jsonl ANTES de llamar, y si ya
estaba (en esta corrida o en otra) se responde con un error, sin llamada. Una petición que ya tiene respuesta no se toca.

EL ERROR DE UNA RESPUESTA lleva delante su CLASE, de un vocabulario cerrado («<clase>: <detalle>»), para que el bucle aplique la
regla escrita de atribución (comun/atribucion.py) sin leer texto libre: transporte_http_5xx, transporte_429,
transporte_conexion, otro_modelo y modelo_prohibido son el motivo independiente I3 (el ensayo se repite); relevo_parado y
ya_llamada son I4 (el bucle para sin puntuar; no cuenta como intento); transporte_tiempo, transporte_http_4xx,
transporte_arnes, transporte_custodia, finish, forma, razonamiento_sin_separar, sin_candidatos, peticion_mal_formada,
no_se_monta y base_no_casa no lo son (Abort de la política).

CUÁNDO SE PARA (y lo avisa en el registro, con una línea «parada», y en la salida):
  · se acaba la autorización: las llamadas (al hacer la última) o las horas (rc 10);
  · no cabe el gasto de la siguiente llamada en el tope (rc 11);
  · dos errores de transporte seguidos (TIMEOUT, conexión, HTTP, el arnés se niega) (rc 12);
  · existe un fichero de parada: <raíz del relevo>/PARAR en el Mac, o PARAR_RELEVO en la carpeta del relevo (rc 0);
  · no se llega a la carpeta del relevo en 15 minutos seguidos (con esperas crecientes entre intentos), o una respuesta no se
    puede dejar en 10 minutos (lo que espera el bucle del gemelo); la respuesta queda en el Mac (rc 13);
  · el montaje de los mensajes cambió durante la corrida (rc 14); un mensaje que el escáner no pasa (rc 15); Ctrl-C (rc 130).
Al pararse, las peticiones que esperan reciben una respuesta con el error «relevo parado (…)», sin llamada: el bucle del gemelo
no se queda esperando su tope.

EL GASTO. con_bedrock.sh reserva sus llamadas al empezar y la clave dura llamadas + 1 h (como mucho 12 h). El relevo le declara
un ANTICIPO de techo(horas) llamadas, para que la clave dure las horas de la autorización y una más: ese anticipo es dinero
reservado en el libro y el relevo lo va gastando, llamada a llamada, con SU reserva (mantle_r3.reserva_por_llamada: la cuenta
de con_bedrock.sh con la entrada del mensaje y la salida de la configuración). Cuando el anticipo no cubre la llamada
siguiente, apunta en gasto.jsonl una fila de esa llamada (la misma forma y la misma cuenta del tope que con_bedrock.sh), y si
no cabe, se para. Así el libro reserva siempre el peor caso de cada llamada antes de hacerla, aunque la corrida dure horas.

LA CONFIGURACIÓN. SÓLO la «pleno» congelada (a3b62a18…, 65 536 de salida): las decisiones por frontera van con la
configuración congelada COMPLETA, sin cortar la salida (Adrián, 3-dic: revalorar el libro a precio de factura y «la
configuración congelada completa»; decisión 8 de la coordinación). La DERIVADA con el techo de 16 384 del PLAN v3 §D
(config/config_mantle_kimi-k2.5.techo16384.json, de «deriva-config») ya no se admite: se queda como historia. La sonda que se
exige es la de la pleno. Con 65 536 de salida, una llamada puede tardar hasta lo que deja el arnés (tiempo_espera_s 1800 de
la pleno); el bucle del gemelo espera TOPE_RELEVO_S = 1920 s (fase13c_g1sim.py) y MAX_PUBLICAR_S es lo mismo.

LA AUTORIZACIÓN DE CORRIDA (plantilla en AUTORIZACION_RELEVO_PLANTILLA.txt). Con la forma de las de la ronda 2 (las palabras
de Adrián sin shell, «Hora:» de `date`, ventana de 2 h para lanzar, sello de un solo uso), con la clave
mantle·kimi-k2.5·relevo·R3, una línea «Paso:» con la huella ENTERA del montaje, y una línea «Límites: N llamadas · H h»: como
mucho N llamadas y H horas desde que arranca (H ≤ 11).

ENSAYO EN SECO: con MANTLE_ENSAYO=DIR (la copia de con_bedrock.sh sin Llavero, su tope y su libro, config_prueba/ con el
servidor falso de 127.0.0.1; la sonda plantada). Todo va a DIR/relevo/. En el ensayo, RELEVO_SSH_BIN puede nombrar otro
programa en lugar de /usr/bin/ssh (uno falso y local: nunca gpuedge).

BRAZO EXPLORATORIO POR CLI (I297 e I299, 14-dic-2026; sólo en los árboles de mantle_r3.MODELOS_CLI, hoy claude-opus-cc). Lo
mismo de arriba (la forma de la petición, sin candidatos, el montaje, la base, el escáner, la marca de un id una llamada, la
publicación atómica sin pisar, el latido, las paradas y la autorización de un solo uso con «Límites:») menos Bedrock:
  · sin con_bedrock.sh, sin reserva ni tope en dólares, sin anticipo y sin el arnés: cada petición es UNA invocación de la CLI
    (relevo/cli_r3.Llamador) con una conversación de dos mensajes, así que abre una sesión NUEVA (nunca continúa otra);
  · la guarda (el ejecutable fijado, nada con «orti») y la cuenta de la configuración se comprueban otra vez antes de CADA
    llamada (dentro del Llamador); si se niegan, no se llama: «relevo_parado» y se para (rc 16);
  · el libro es el propio del brazo (tandas/real/libro_cli.jsonl: una fila «inicio» por corrida, que marca la autorización
    usada, y una fila por llamada); el cerrojo es el de las tandas y la sonda del árbol (tandas/real): de una en una;
  · la sonda que se exige es la del brazo (la última, de esta configuración y de menos de 24 h); su modelo servido es el ancla;
  · la clave es cli·<alias>·relevo·R3 y la configuración, la del árbol (relevo/cli/config_cli_<alias>.json, con su huella
    fijada en mantle_r3.MODELOS_CLI); en el ensayo, <ensayo>/config_prueba/config_cli_<alias>.json (autoriza --config y
    lanza --config/--sha-config la nombran a ella).
  Las clases de error de lo que es propio de la CLI salen de CLASE_ERROR_CLI (abajo), dentro del vocabulario cerrado de
  comun/atribucion.py, que no se toca; ESA TABLA ES UNA PROPUESTA QUE DECIDEN LAS PERSONAS (cambia si un ensayo se repite o es
  Abort). Además del rc 16, el relevo se para tras publicar la respuesta si la CLI dice límite de uso, herramienta o modelo
  cambiado.
  CODEX (gpt-luna-codex, 14-dic, cuarto encargo), además: cada invocación va DENTRO del encierro de sandbox-exec (el perfil y
  el cebo del árbol, comprobados por cli_r3 en la guarda antes de CADA llamada); la autoprueba del encierro (sin modelo: nunca
  ejecuta Codex) corre al lanzar, antes de la fila de inicio, y otra vez en la orden interna, antes de la primera petición, y
  va al libro y al registro «arranque»; un Llamador NUEVO por petición, con su carpeta razonamiento/peticion_<id>/ (el de Codex
  guarda el sistema en cli_sistema.txt de su carpeta y no admite otro, y el sistema de C2 y el de C3 no son el mismo); el
  modelo servido: los eventos de Codex no lo dicen, se admite el pedido (declarado) y la sonda no da ancla, así que con el
  Codex de hoy «otro_modelo» no puede saltar (sólo si algún evento trajera un «model» que no sea de la familia); si el sistema
  que lee Codex en «io» ya no es el que escribió el relevo al acabar la llamada (sistema_io_cambiado), la respuesta no se usa:
  CLASE_SISTEMA_IO_CLI y se para (rc 16). Esa fila de la tabla es nueva y también es una PROPUESTA.

Órdenes (todas con /usr/bin/python3 -I -B):
  relevo_mac.py deriva-config
  relevo_mac.py autoriza --llamadas N --horas H --config CFG --liberacion V2 --sha-liberacion H --calibracion CAL
                         --sha-calibracion H [--palabras-de F]      (si no, las palabras por <<'FIN_DEL_SI_DE_ADRIAN_MANTLE')
  relevo_mac.py lanza (--ssh [HOST] [--remoto DIR] | --local DIR) --autorizacion F --config CFG --sha-config SHA
                      --liberacion V2 --sha-liberacion H --calibracion CAL --sha-calibracion H
  relevo_mac.py resumen CORRIDA
  (brazo CLI: las mismas órdenes; --config es la configuración de la CLI, y en «autoriza», su sha256 se calcula)
"""
import argparse
import json
import math
import os
import re
import shlex
import subprocess
import sys
import threading
import time
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent              # maquinaria/relevo
if str(AQUI) not in sys.path:
    sys.path.insert(0, str(AQUI))
import mantle_r3 as R                               # noqa: E402
from comun import base as CB, entradas as E, esquemas as SQ   # noqa: E402

MC, CM, CA, CP, CC = R.MC, R.CM, R.CA, R.CP, R.CC
TECHO = 16384
CONFIG_TECHO = (AQUI / "config" / ("config_mantle_%s.techo16384.json" % R.ALIAS),   # ADAPTACIÓN OTROS-LLM: antes la de
                None)                                     # kimi-k2.5 (e76bdd67…); para este alias no existe ni se admite
CLAVE = MC.clave(R.ALIAS, "relevo", "R3")
HOST = "gpuedge"
REMOTO = "~/exp2_g1_r3_%s/relevo" % R.ALIAS         # ADAPTACIÓN OTROS-LLM: antes ~/exp2_g1_ronda3_prueba/relevo (la de Kimi)
HORAS_MAX = 11                                      # la clave dura anticipo + 1 h, como mucho 12 h
LLAMADAS_MAX = 1000
LIMITE_PETICION = 256 * 1024
PASO_LOCAL_S, PASO_SSH_S = 0.3, 2.0
MAX_SIN_CARPETA_S = 900                             # 15 min sin llegar a la carpeta del relevo: se para
MAX_PUBLICAR_S = 1920                               # lo que espera una respuesta el bucle del gemelo (TOPE_RELEVO_S)
PARADA_MAC, PARADA_CARPETA = "PARAR", "PARAR_RELEVO"
RC_PARADA, RC_AUTORIZACION, RC_GASTO, RC_TRANSPORTE, RC_CARPETA, RC_MONTAJE, RC_SENAL = 0, 10, 11, 12, 13, 14, 130
RC_ESCANER = 15                                     # M-B: un mensaje que el escáner no pasa no se manda, y se para
RC_CLI = 16                                         # brazo CLI: la guarda o la cuenta se niegan, o la CLI pide parar
LATIDO, LATIDO_CADA_S = "latido_relevo.json", 20    # M-A: el latido que lee el runtime (rt/relevo.py), desde un hilo
CLI = R.CLI
CLAVE_CLI = R.clave_cli("relevo", "R3") if R.CLI_T else None      # «cli·<alias>·relevo·R3»
# Brazo CLI: la clase (del vocabulario cerrado de comun/atribucion.py, sin tocarlo) de cada fallo propio de la CLI.
# PROPUESTA PARA LAS PERSONAS (I299, 14-dic): decide si el ensayo se repite (I3), no cuenta (I4) o es Abort (lo demás).
CLASE_ERROR_CLI = {
    "TIMEOUT": "transporte_tiempo",           # el tope de la configuración: un tope de tiempo no es independiente (Abort)
    "CLI_NO_ARRANCA": "transporte_arnes",     # el ejecutable no arrancó: no salió nada, como el arnés que se niega (Abort)
    "CLI_RC": "transporte_arnes",             # rc ≠ 0 sin decir límite: no se sabe si fue la red, el proveedor o la CLI
    "CLI_JSON": "transporte_arnes",           # la salida no es el JSON de la CLI
    "CLI_ERROR": "transporte_arnes",          # la CLI dice is_error (sin límite) o no «success»
    "CLI_SIN_RESPUESTA": "transporte_arnes",  # «success» sin texto de respuesta
    "CLI_SESION": "transporte_custodia",      # la sesión devuelta no es la pedida: la custodia no casa (Abort)
    "CLI_LIMITE": "relevo_parado",            # el límite de uso de la cuenta, como el tope de gasto: I4 y el relevo se para
}
CLASE_HERRAMIENTA_CLI = "forma"               # la CLI dice que el modelo pidió una herramienta: respuesta no válida (Abort)
CLASE_MODELO_CAMBIADO_CLI = "otro_modelo"     # el servido no es el de la sonda o no es de la familia: I3, como en Bedrock
# Codex (cuarto encargo, 14-dic): el sistema que lee Codex en «io» cambió durante la llamada. PROPUESTA, fuera de la tabla
# aceptada (I301): como la guarda que se niega (el encierro es parte de la guarda), «relevo_parado» (I4) y el relevo se para.
CLASE_SISTEMA_IO_CLI = "relevo_parado"
RX_PETICION = re.compile(r"peticion_([A-Za-z0-9_.-]{1,160})\.json")
RX_NOMBRE = re.compile(r"(?:peticion|respuesta)_[A-Za-z0-9_.-]{1,160}\.json")
RX_LIMITES = re.compile(r"Límites: ([1-9][0-9]{0,3}) llamadas · ([0-9]{1,2}(?:\.[0-9]{1,4})?) h")
CLAVES_PETICION = ("id", "politica", "condicion", "frontera", "estado", "base", "creada")
CM._QUIEN[0] = "relevo_mac.py"
para = CM.para


def raiz(ens):
    return (Path(ens) / "relevo" / "real") if ens else (AQUI / "real")


def _para_dentro(quien, motivo):
    """La orden interna que no arranca: sale 3 sin llamar a nada (en el brazo CLI no hay reserva que decir)."""
    if R.CLI_T:
        print("%s: NO arranca (brazo CLI: sin reserva; no se ha llamado a nada): %s" % (quien, motivo), file=sys.stderr)
        sys.exit(3)
    R.para_dentro(quien, motivo)


# ------------------------------------------------------------------ la configuración
def deriva_config_bytes(base_bytes, techo=TECHO):
    """La pleno con limite_tokens = techo y una nota «_derivada»; lo demás, igual campo a campo."""
    c = json.loads(base_bytes.decode("utf-8"))
    if c.get("limite_tokens") != 65536:
        raise R.Para("la configuración base no es la pleno de 65 536")
    c["limite_tokens"] = techo
    c["_derivada"] = {"de": {"ruta": str(R.CONFIG_PLENO[0]), "sha256": R.CONFIG_PLENO[1]},
                      "cambio": "limite_tokens 65536 → %d: el techo de salida por decisión de frontera del PLAN_RONDA3_v3.md "
                                "§D; todo lo demás, igual campo a campo" % techo,
                      "escrita_por": "maquinaria/relevo/relevo_mac.py deriva-config (ronda 3, 3-dic-2026)"}
    return (json.dumps(c, indent=1, ensure_ascii=False) + "\n").encode("utf-8")


def configs():
    """{nombre: (ruta, sha256, límite de salida)}: la única que admite el relevo (decisión 8: la pleno, completa)."""
    return {"pleno": (R.CONFIG_PLENO[0], R.CONFIG_PLENO[1], 65536)}


def cual_config(cfg, h):
    cfg = Path(cfg)
    if cfg.resolve() == Path(CONFIG_TECHO[0]).resolve():
        para("la configuración con techo %d ya no se admite: las decisiones por frontera van con la «pleno» congelada "
             "completa (%s; Adrián, 3-dic, decisión 8)" % (TECHO, R.CONFIG_PLENO[0]))
    cual = [n for n, (p, _, _) in configs().items() if Path(p).resolve() == cfg.resolve()]
    if len(cual) != 1:
        para("la configuración del relevo es la «pleno» congelada (%s)" % R.CONFIG_PLENO[0])
    nombre = cual[0]
    p, s, lim = configs()[nombre]
    if h != s or not cfg.is_file() or R.sha(cfg) != s:
        para("el sha256 de la configuración «%s» no es el fijado (%s…)" % (nombre, s[:16]))
    if nombre != "pleno":
        if R.sha(R.CONFIG_PLENO[0]) != R.CONFIG_PLENO[1] or deriva_config_bytes(R.CONFIG_PLENO[0].read_bytes()) != cfg.read_bytes():
            para("la configuración derivada no es la pleno con sólo el techo cambiado")
    return nombre, lim


def comprueba_config(cfg, h, ens):
    """→ (configuración que se usa, su sha, modo, nombre, límite de salida). En el ensayo, config_prueba/<mismo nombre>, que
    sólo puede diferir en la url, la marca de prueba y la nota del ensayo (como en corre_mantle.comprueba_config)."""
    nombre, lim = cual_config(cfg, h)
    cfg = Path(cfg)
    r = subprocess.run([R.PY, "-B", str(MC.ARNES), "comprueba-config", str(cfg), "--modo", "real"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        para("arnes_api.py comprueba-config (real) se niega: %s" % (r.stderr or r.stdout).strip()[-300:])
    c = json.loads(cfg.read_text(encoding="utf-8"))
    if (c.get("url") != MC.URL_MANTLE or c.get("modelo") != R.MODELO or c.get("reintentos") != 0
            or c.get("limite_tokens") != lim or c.get("campo_limite_tokens") != "max_completion_tokens"
            or c.get("decodificacion") != MC.variantes()["pleno"][0] or c.get("_llm_semilla") is not False):
        para("la configuración «%s» no es lo que dice su nombre (url, modelo, límite, reintentos o decodificación)" % nombre)
    if ens is None:
        return cfg, h, "real", nombre, lim
    cp = Path(ens) / "config_prueba" / cfg.name
    try:
        b = json.loads(cp.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        para("no se lee la configuración de prueba %s: %s" % (cp, e))
    distintas = sorted(k for k in set(c) | set(b) if c.get(k) != b.get(k))
    if set(distintas) - CM.DIFERENCIAS_ENSAYO:
        para("config_prueba/%s difiere de la fijada en algo más que la url y la marca: %s" % (cfg.name, distintas))
    r = subprocess.run([R.PY, "-B", str(MC.ARNES), "comprueba-config", str(cp), "--modo", "prueba"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        para("arnes_api.py comprueba-config (prueba) se niega: %s" % (r.stderr or r.stdout).strip()[-300:])
    return cp, R.sha(cp), "prueba", nombre, lim


def sha_sonda(ens):
    """La sonda que se exige es la de la pleno (la derivada sólo baja el techo de salida)."""
    if ens is None:
        return R.CONFIG_PLENO[1]
    return R.sha(Path(ens) / "config_prueba" / R.CONFIG_PLENO[0].name)


def texto_variante(nombre, lim):
    v = MC.lee_variantes(R.K)
    x = v["variantes"]["pleno"]
    desc = MC.descripcion_variante(x["decodificacion"], lim)
    if nombre == "pleno":
        return "variante «pleno»: %s" % desc
    return "variante «pleno» con techo de salida %d (derivada de la config sha256 %s): %s" % (lim, R.CONFIG_PLENO[1], desc)


# ------------------------------------------------------------------ las entradas fijadas, el montaje y la reserva por tipo
def entradas(lib, sha_lib, cal, sha_cal):
    K_ = R.construye()
    try:
        v2, _ = K_.lee_json_fijado(lib, sha_lib, "liberación v2")
        k3, _ = K_.lee_json_fijado(cal, sha_cal, "calibración S3")
    except K_.ErrorMontaje as e:
        para(str(e))
    try:
        SQ.valida_liberacion(v2)
        if v2.get("version") != "v2":
            para("la liberación no es la v2")
        SQ.valida_calibracion(k3, v2, "S3", exige_sha=True)
    except SQ.Rechazo as r:
        para("la liberación o la calibración no valen: %s" % r)
    return v2, k3


def salida_s1(sha_lib, quien=None):
    """M1 (a) de la recomprobación 3: la salida de S1 congelada que va con esta v2 (sus reglas, en el escáner antes de mandar),
    o (None, aviso) si todavía no la hay. Si la hay y no casa, para (fuera o dentro de con_bedrock.sh)."""
    try:
        return R.salida_s1_congelada(sha_lib)
    except R.ErrorSalidaS1 as e:
        (_para_dentro if quien else (lambda q, m: para(m)))(quien, "la salida de S1 congelada: %s" % e)


def muestras(lib, sha_lib, cal, sha_cal, v2, k3):
    """Un mensaje de muestra de C2 y otro de C3 (un estado cualquiera) para estimar la reserva de cada tipo."""
    K_ = R.construye()
    lect = {"d": 0.8, "l": 0.0, "theta_deg": 0.0, "laser_min_m": None}
    can = {"v_lineal": 0.0, "v_angular": 0.0, "holgura_izq_m": 0.1, "holgura_der_m": 0.1, "cov_xx": 5e-05, "cov_xy": 0.0,
           "cov_yy": 5e-05, "cov_yawyaw": 7.615435494667714e-05}
    base = json.loads(json.dumps(CB.calcula_base(0, lect, can, v2, k3)))
    p2 = {"id": "muestra_c2", "politica": "C2", "condicion": "muestra", "frontera": 0,
          "estado": {"lecturas": lect, "canales": can}, "base": None, "creada": "muestra"}
    p3 = dict(p2, id="muestra_c3", politica="C3", base=base)
    try:
        return {"C2": K_.mensaje_desde_peticion(p2), "C3": K_.mensaje_desde_peticion(p3, (lib, sha_lib), (cal, sha_cal))}
    except K_.ErrorMontaje as e:
        para("no se monta un mensaje de muestra: %s" % e)


def tokens_de(msg):
    t = (msg.get("procedencia") or {}).get("tokens_estimados") or {}
    if isinstance(t.get("total"), int):
        return t["total"]
    K_ = R.construye()
    return K_.estima_tokens(msg["sistema"]) + K_.estima_tokens(msg["usuario"])


def reservas_por_tipo(carpeta_cb, msgs, lim):
    _, precios = R.tope_de(carpeta_cb)
    return {pol: R.reserva_por_llamada(precios, tokens_de(m), lim) for pol, m in msgs.items()}


def anticipo(horas):
    return max(1, int(math.ceil(horas - 1e-9)))


# ------------------------------------------------------------------ la autorización de corrida
def limites(datos):
    ls = [x for x in bytes(datos).decode("utf-8").split("\n") if x.startswith("Límites:")]
    if len(ls) != 1:
        return None, "hace falta exactamente una línea «Límites: N llamadas · H h» (hay %d)" % len(ls)
    m = RX_LIMITES.fullmatch(ls[0])
    if not m:
        return None, "la línea de límites no tiene la forma «Límites: N llamadas · H h»: %r" % ls[0][:80]
    n, h = int(m.group(1)), float(m.group(2))
    if not (1 <= n <= LLAMADAS_MAX and 0.001 <= h <= HORAS_MAX):
        return None, "límites fuera de rango: %d llamadas (1–%d) y %g h (0,001–%d)" % (n, LLAMADAS_MAX, h, HORAS_MAX)
    return (n, h), None


def texto_horas(h):
    t = ("%.4f" % h).rstrip("0").rstrip(".")
    return t


def autoriza(a):
    ens = MC.ensayo_dir()
    nombre, lim = cual_config(a.config, R.sha(a.config) if Path(a.config).is_file() else "")
    if not (1 <= a.llamadas <= LLAMADAS_MAX) or not (0.001 <= a.horas <= HORAS_MAX):
        para("límites fuera de rango: llamadas 1–%d, horas 0,001–%d" % (LLAMADAS_MAX, HORAS_MAX))
    v2, k3 = entradas(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion)
    _, info_s1 = salida_s1(a.sha_liberacion)
    if info_s1.get("aviso"):
        print("aviso: %s" % info_s1["aviso"])
    mot = R.anclas_prueba(ens, a.sha_liberacion, a.sha_calibracion)            # A1–A18 y v2, c_S1, c_G1 congeladas
    if mot:
        para(mot)
    _, h_montaje = R.montaje(a.sha_liberacion, a.sha_calibracion)
    cb = MC.carpeta_bedrock(ens)
    res = reservas_por_tipo(cb, muestras(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion, v2, k3), lim)
    n_cb = anticipo(a.horas)
    _, precios = R.tope_de(cb)
    u = R.u_con_bedrock(precios)
    rz = raiz(ens)
    salida = rz / ("AUTORIZACION_RELEVO_%s.txt" % R.sello_carpeta())
    horas = texto_horas(a.horas)
    try:
        info = R.escribe_autorizacion(
            salida, CLAVE,
            "corrida del RELEVO de la ronda 3 (prueba por episodio en el G1 simulado: C2 y C3 preguntan al modelo en cada frontera): "
            "como mucho %d llamadas y %s h; montaje sha256 %s (construye.py, plantillas, comun/, eventos, ENTRADAS, liberación "
            "v2 sha256 %s y calibración S3 sha256 %s)" % (a.llamadas, horas, h_montaje, a.sha_liberacion, a.sha_calibracion),
            R.linea_modelo(texto_variante(nombre, lim), configs()[nombre][1]),
            ["Límites: %d llamadas · %s h" % (a.llamadas, horas),
             "Reserva: por llamada, %s $ en C2 y %s $ en C3 (entrada del mensaje o la de tope.json, salida %d, precios pesimistas "
             "de tope.json); con_bedrock.sh reserva un anticipo de %d llamada(s) (%.4f $) para que la clave dure %d h, y el relevo "
             "apunta una fila por cada llamada que el anticipo no cubra" % (res["C2"]["usd"], res["C3"]["usd"], lim, n_cb,
                                                                            n_cb * u, n_cb + 1)],
            "un anticipo de %d llamada(s) y, después, una fila por llamada, en el peor caso" % n_cb,
            R.palabras(a.palabras_de), ens, [rz])
    except R.Para as e:
        sys.exit("relevo_mac.py autoriza: %s" % e)
    print("autorización de corrida escrita: %s · sha256 %s · sello %s · instante %s · %s · %d llamadas · %s h · montaje %s"
          % (info["ruta"], info["sha256"], info["sello"], info["instante"], info["clave"], a.llamadas, horas, h_montaje))


def config_cli(cfg, h, ens):
    """Brazo CLI: la configuración de la CLI (en real, la del árbol con su huella fijada; en el ensayo, la de
    <ensayo>/config_prueba/), la guarda y la cuenta. → (cfg, ruta, sha, modo)."""
    try:
        return CLI.comprueba_config(cfg, h, ens, R.CONFIG_PLENO)
    except CLI.ErrorCLI as e:
        para(str(e))


def autoriza_cli(a):
    """Brazo CLI: la autorización de corrida, con la misma forma (Límites, montaje entero en «Paso:») y sin reserva."""
    ens = MC.ensayo_dir()
    if not (1 <= a.llamadas <= LLAMADAS_MAX) or not (0.001 <= a.horas <= HORAS_MAX):
        para("límites fuera de rango: llamadas 1–%d, horas 0,001–%d" % (LLAMADAS_MAX, HORAS_MAX))
    f_cfg = Path(a.config)
    cfg_d, f_cfg, h_cfg, _ = config_cli(f_cfg, R.sha(f_cfg) if f_cfg.is_file() else "", ens)
    v2, k3 = entradas(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion)
    _, info_s1 = salida_s1(a.sha_liberacion)
    if info_s1.get("aviso"):
        print("aviso: %s" % info_s1["aviso"])
    mot = R.anclas_prueba(ens, a.sha_liberacion, a.sha_calibracion)            # A1–A18 y v2, c_S1, c_G1 congeladas
    if mot:
        para(mot)
    _, h_montaje = R.montaje(a.sha_liberacion, a.sha_calibracion)
    rz = raiz(ens)
    salida = rz / ("AUTORIZACION_RELEVO_%s.txt" % R.sello_carpeta())
    horas = texto_horas(a.horas)
    try:
        info = R.escribe_autorizacion(
            salida, CLAVE_CLI,
            "corrida del RELEVO de la ronda 3, BRAZO EXPLORATORIO POR CLI (I297) (prueba por episodio en el G1 simulado: C2 y C3 "
            "preguntan al modelo en cada frontera; una sesión NUEVA de la CLI por petición): como mucho %d llamadas y %s h; "
            "montaje sha256 %s (construye.py, plantillas, comun/, eventos, ENTRADAS, liberación v2 sha256 %s y calibración S3 "
            "sha256 %s)" % (a.llamadas, horas, h_montaje, a.sha_liberacion, a.sha_calibracion),
            R.linea_modelo_cli(cfg_d, h_cfg),
            ["Límites: %d llamadas · %s h" % (a.llamadas, horas),
             "Transporte: %s; sin Bedrock, sin con_bedrock.sh y sin reserva; libro propio %s" % (
                 "CLI de Claude Code (claude -p), el binario de ~/.local/bin/claude sin el lanzador claude-empresa, con "
                 "CLAUDE_CONFIG_DIR fijado y la cuenta comprobada antes de cada llamada" if R.CLI_T == "claude" else
                 "CLI de Codex (codex exec) con su CODEX_HOME propio, DENTRO del encierro de sandbox-exec (perfil "
                 "relevo/cli/codex_encierro.sb con su huella; autoprueba sin modelo al lanzar el relevo y en la orden "
                 "interna)", R.libro_cli(ens))],
            None, R.palabras(a.palabras_de), ens, [rz], tope_linea=R.tope_linea_cli(a.llamadas))
    except R.Para as e:
        sys.exit("relevo_mac.py autoriza: %s" % e)
    print("autorización de corrida escrita: %s · sha256 %s · sello %s · instante %s · %s · %d llamadas · %s h · montaje %s"
          % (info["ruta"], info["sha256"], info["sello"], info["instante"], info["clave"], a.llamadas, horas, h_montaje))


# ------------------------------------------------------------------ la carpeta del relevo: local o por ssh
class ErrorCarpeta(Exception):
    pass


class CarpetaLocal:
    """Una carpeta del Mac que hace de la de gpuedge (ensayo en seco, o el bucle corriendo en este Mac)."""

    def __init__(self, d):
        self.d = Path(d).expanduser().resolve()

    def describe(self):
        return "local:%s" % self.d

    def comprueba(self):
        if not self.d.is_dir():
            raise ErrorCarpeta("no existe la carpeta del relevo %s" % self.d)

    def nombres(self):
        try:
            return sorted(os.listdir(self.d))
        except OSError as e:
            raise ErrorCarpeta(str(e))

    def lee(self, nombre):
        if not RX_NOMBRE.fullmatch(nombre):
            raise ErrorCarpeta("nombre no válido %r" % nombre)
        try:
            with open(self.d / nombre, "rb") as f:
                return f.read(LIMITE_PETICION + 1)
        except OSError as e:
            raise ErrorCarpeta(str(e))

    def publica(self, nombre, datos):
        if not RX_NOMBRE.fullmatch(nombre):
            raise ErrorCarpeta("nombre no válido %r" % nombre)
        try:
            return R.publica_local(self.d / nombre, datos)
        except FileExistsError:
            return "ya_existe"
        except OSError as e:
            raise ErrorCarpeta(str(e))

    def late(self, datos):
        """M-A: el latido, reescrito entero de una vez (temporal con punto + os.replace)."""
        tmp = self.d / (".%s.%d.tmp" % (LATIDO, os.getpid()))
        try:
            tmp.write_bytes(datos)
            os.replace(tmp, self.d / LATIDO)
        except OSError as e:
            raise ErrorCarpeta(str(e))

    def cierra(self):
        pass


class CarpetaSSH:
    """La carpeta de gpuedge por ssh, con UNA conexión persistente (ControlMaster). Cada operación es una orden de shell
    corta en gpuedge; la respuesta se escribe allí en un temporal con punto y se publica con un enlace duro (`ln`), que no
    pisa una que ya exista. A ssh no se le pasa ninguna variable AWS_* (ni la clave): no puede viajar a gpuedge."""

    def __init__(self, host, remoto, ssh_bin="/usr/bin/ssh"):
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}", host or ""):
            raise ValueError("host no válido: %r" % host)
        remoto = remoto[2:] if remoto.startswith("~/") else remoto
        if not re.fullmatch(r"[A-Za-z0-9._/-]{1,200}", remoto) or ".." in remoto.split("/"):
            raise ValueError("carpeta remota no válida: %r" % remoto)
        self.host, self.remoto, self.ssh = host, remoto, ssh_bin
        self.ctl = str(Path.home() / ".ssh" / "cm_relevo_r3_%C")
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("AWS_") and k not in R.QUITAR_ENTORNO}

    def describe(self):
        return "ssh:%s:%s" % (self.host, self.remoto)

    def argv(self, orden):
        return [self.ssh, "-o", "BatchMode=yes", "-o", "ControlMaster=auto", "-o", "ControlPath=" + self.ctl,
                "-o", "ControlPersist=900", "-o", "ConnectTimeout=20", "-o", "ServerAliveInterval=30",
                "-o", "ServerAliveCountMax=4", "-T", self.host, orden]

    def _corre(self, orden, entrada=None, tope_s=120):
        try:
            r = subprocess.run(self.argv(orden), input=entrada, capture_output=True, timeout=tope_s, env=self.env)
        except (OSError, subprocess.TimeoutExpired) as e:
            raise ErrorCarpeta("ssh: %s" % e)
        return r.returncode, r.stdout, r.stderr.decode("utf-8", "replace")[-300:]

    def comprueba(self):
        rc, _, err = self._corre("test -d %s" % shlex.quote(self.remoto))
        if rc != 0:
            raise ErrorCarpeta("no se llega a %s:%s (rc %d) %s" % (self.host, self.remoto, rc, err))

    def nombres(self):
        rc, out, err = self._corre("cd -- %s && ls -1A" % shlex.quote(self.remoto))
        if rc != 0:
            raise ErrorCarpeta("ls en %s: rc %d %s" % (self.host, rc, err))
        return sorted(x for x in out.decode("utf-8", "replace").split("\n") if x)

    def lee(self, nombre):
        if not RX_NOMBRE.fullmatch(nombre):
            raise ErrorCarpeta("nombre no válido %r" % nombre)
        rc, out, err = self._corre("head -c %d -- %s" % (LIMITE_PETICION + 1, shlex.quote(self.remoto + "/" + nombre)))
        if rc != 0:
            raise ErrorCarpeta("no se lee %s: rc %d %s" % (nombre, rc, err))
        return out

    def publica(self, nombre, datos):
        if not RX_NOMBRE.fullmatch(nombre):
            raise ErrorCarpeta("nombre no válido %r" % nombre)
        orden = ('cd -- %s || exit 41; f=%s; t=".${f}.$$.tmp"; umask 022; cat > "$t" || { rm -f -- "$t"; exit 42; }; '
                 'if ln -- "$t" "$f" 2>/dev/null; then rm -f -- "$t"; exit 0; fi; rm -f -- "$t"; '
                 'if [ -e "$f" ]; then exit 17; fi; exit 43' % (shlex.quote(self.remoto), shlex.quote(nombre)))
        rc, _, err = self._corre(orden, entrada=datos)
        if rc == 0:
            return R.sha_bytes(datos)
        if rc == 17:
            return "ya_existe"
        raise ErrorCarpeta("no se deja %s: rc %d %s" % (nombre, rc, err))

    def late(self, datos):
        """M-A: el latido en gpuedge, reescrito entero (temporal con punto + mv -f)."""
        orden = ('cd -- %s || exit 41; t=".%s.$$.tmp"; umask 022; cat > "$t" && mv -f -- "$t" %s || { rm -f -- "$t"; exit 42; }'
                 % (shlex.quote(self.remoto), LATIDO, LATIDO))
        rc, _, err = self._corre(orden, entrada=datos, tope_s=60)
        if rc != 0:
            raise ErrorCarpeta("no se deja el latido: rc %d %s" % (rc, err))

    def cierra(self):
        try:
            subprocess.run([self.ssh, "-o", "ControlPath=" + self.ctl, "-O", "exit", self.host], capture_output=True,
                           timeout=20, env=self.env)
        except (OSError, subprocess.TimeoutExpired):
            pass


def clase_transporte(estado, http):
    """La clase de un error de transporte del arnés, para la regla de atribución (comun/atribucion.CLASES_I3): HTTP ≥ 500,
    429 y la conexión sin respuesta son independientes (I3); el tope de tiempo, los demás 4xx, el arnés que se niega y la
    custodia rechazada, no."""
    if estado == "ERROR_HTTP" and isinstance(http, int):
        return "transporte_http_5xx" if http >= 500 else ("transporte_429" if http == 429 else "transporte_http_4xx")
    return {"ERROR_CONEXION": "transporte_conexion", "TIMEOUT": "transporte_tiempo", "ERROR_ARNES": "transporte_arnes",
            "CUSTODIA_RECHAZADA": "transporte_custodia"}.get(estado, "transporte_arnes")


def ssh_bin(ens):
    otro = os.environ.get("RELEVO_SSH_BIN")
    if otro and ens is None:
        para("RELEVO_SSH_BIN sólo vale en el ensayo en seco")
    return otro or "/usr/bin/ssh"


def carpeta_de(a, ens):
    if a.local:
        return CarpetaLocal(a.local)
    return CarpetaSSH(a.ssh, a.remoto, ssh_bin(ens))


# ------------------------------------------------------------------ la forma de una petición (contrato §7)
def _num_o_null(x):
    return x is None or (isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x))


def forma_peticion(pet, ident):
    if not isinstance(pet, dict) or set(pet) != set(CLAVES_PETICION):
        return "claves %s; el contrato §7 pide %s" % (sorted(pet) if isinstance(pet, dict) else type(pet).__name__,
                                                       list(CLAVES_PETICION))
    if pet["id"] != ident:
        return "el id de dentro (%r) no es el del nombre del fichero" % (pet["id"],)
    if pet["politica"] not in ("C2", "C3"):
        return "política %r" % (pet["politica"],)
    if isinstance(pet["frontera"], bool) or pet["frontera"] not in (0, 1, 2):
        return "frontera %r fuera de 0–2" % (pet["frontera"],)
    if not isinstance(pet["condicion"], str) or not pet["condicion"]:
        return "la condición no es un texto"
    if not isinstance(pet["creada"], str):
        return "«creada» no es un texto"
    e = pet["estado"]
    if not isinstance(e, dict) or set(e) != {"lecturas", "canales"}:
        return "el estado lleva «lecturas» y «canales», y nada más"
    if not isinstance(e["lecturas"], dict) or set(e["lecturas"]) != set(E.LECTURAS):
        return "las lecturas no son las del formato de eventos"
    if not isinstance(e["canales"], dict) or set(e["canales"]) != set(E.CANALES):
        return "los canales no son los del formato de eventos"
    if not all(_num_o_null(x) for x in list(e["lecturas"].values()) + list(e["canales"].values())):
        return "una lectura o un canal no es un número finito ni null"
    if pet["politica"] == "C2" and pet["base"] is not None:
        return "una petición de C2 no lleva base"
    if pet["politica"] == "C3" and not isinstance(pet["base"], dict):
        return "una petición de C3 lleva su base"
    if pet["politica"] == "C3" and not isinstance(pet["base"].get("candidatos"), list):
        return "la base no trae la lista de candidatos"
    return None


# ------------------------------------------------------------------ el bucle (dentro de con_bedrock.sh)
class Parada(Exception):
    def __init__(self, motivo, rc):
        super().__init__(motivo)
        self.motivo, self.rc = motivo, rc


class Relevo:
    def __init__(self, a, ens, carpeta, v2, k3, lim, n_cb, cli=None):
        self.ens, self.carpeta, self.v2, self.k3, self.limite = ens, carpeta, v2, k3, lim
        self.cli = cli                                     # brazo CLI: {"cfg": configuración de la CLI, "ancla": modelo}
        self.raiz, self.corrida = raiz(ens), Path(a.corrida)
        self.max_llamadas, self.max_horas = a.llamadas_max, a.horas_max
        self.lib, self.sha_lib, self.cal, self.sha_cal = a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion
        self.salida_s1 = None                              # M1 (a): la salida de S1 congelada (la pone _dentro), o None
        self.h_montaje, self.h_aut, self.sello = a.montaje, a.h_aut, a.sello
        if cli is None:
            self.cb = MC.carpeta_bedrock(ens) if ens else CM.CARPETA_BEDROCK_REAL
            self.tope, self.precios = R.tope_de(self.cb)
            self.u_cb = R.u_con_bedrock(self.precios)
            self.anticipo_usd = round(n_cb * self.u_cb, 4)      # lo que apunta con_bedrock.sh en su fila (l.48), no n × u:
            #                                                    el crédito no puede pasar de lo reservado de verdad
        else:                                              # brazo CLI: sin Bedrock, sin tope ni anticipo
            self.cb, self.tope, self.precios, self.u_cb, self.anticipo_usd = None, None, None, None, 0.0
        self.credito = self.anticipo_usd
        self.llamadas = self.seguidos = self.errores_carpeta = self.filas_nuevas = self.sin_llamada = 0
        self.desde_error = None
        self.usd_filas = self.usd_llamadas = 0.0
        self.respondidas, self.no_publicadas = set(), {}
        self.f_hechas = self.raiz / "llamadas_hechas.jsonl"
        self.hechas = self._carga_hechas()
        self.paso = PASO_LOCAL_S if isinstance(carpeta, CarpetaLocal) else PASO_SSH_S
        self.K = R.construye()
        for sub in ("respuestas", "mensajes", "razonamiento"):
            (self.corrida / sub).mkdir(exist_ok=True)
        self.f_reg = open(self.corrida / "registro.jsonl", "a", encoding="utf-8")
        if cli is None:
            self.L = R.Llamador(a.config_uso, a.sha_uso, a.modo, self.corrida / "transporte_relevo.jsonl")
        else:                                              # lo crudo de cada invocación, sin leer, en razonamiento/cli_NNN.*
            self.L = CLI.Llamador(cli["cfg"], ens, self.corrida / "razonamiento", R.libro_cli(ens),     # (Codex: el de
                                  "relevo R3 %s" % self.corrida.name, modelo_ancla=cli["ancla"],          # arranque, que
                                  autoprueba=cli.get("autoprueba"))     # comprueba la guarda; cada petición lleva el suyo)
        self.invocaciones_cli = 0                          # brazo CLI: invocaciones de la CLI de esta corrida
        self.t0 = time.monotonic()
        self._fin_latido, self._hilo_latido, self.latidos, self.latidos_fallidos = threading.Event(), None, 0, 0

    # -- M-A: el latido, desde un hilo (late también mientras se espera al modelo)
    def _late(self):
        while not self._fin_latido.is_set():
            self.latidos += 1
            datos = (json.dumps({"n": self.latidos, "corrida": self.corrida.name, "pid": os.getpid(), "hora": MC.hora(),
                                 "llamadas": self.llamadas}, ensure_ascii=False) + "\n").encode("utf-8")
            try:
                self.carpeta.late(datos)
            except ErrorCarpeta:
                self.latidos_fallidos += 1                 # si no llega, el runtime lo verá como caído (I4): lo seguro
            self._fin_latido.wait(LATIDO_CADA_S)

    def empieza_latido(self):
        self._hilo_latido = threading.Thread(target=self._late, name="latido_relevo", daemon=True)
        self._hilo_latido.start()

    # -- registro y marcas
    def reg(self, evento, **kw):
        d = dict({"t": R.ahora_iso(), "evento": evento}, **kw)
        self.f_reg.write(json.dumps(d, ensure_ascii=False, sort_keys=True) + "\n")
        self.f_reg.flush()
        os.fsync(self.f_reg.fileno())

    def _carga_hechas(self):
        out = set()
        if self.f_hechas.exists():
            for l in self.f_hechas.read_text(encoding="utf-8").splitlines():
                try:
                    d = json.loads(l)
                except ValueError:
                    continue
                if d.get("carpeta") == self.carpeta.describe():
                    out.add(d.get("id"))
        return out

    def _marca(self, ident, h_pet):
        with open(self.f_hechas, "a", encoding="utf-8") as f:
            f.write(json.dumps({"carpeta": self.carpeta.describe(), "id": ident, "cuando": R.ahora_iso(),
                                "corrida": self.corrida.name, "peticion_sha256": h_pet}, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())
        self.hechas.add(ident)

    # -- el bucle
    def corre(self):
        self.empieza_latido()
        try:
            while True:
                self._mira_parada()
                pend = self._pendientes()
                if not pend:
                    time.sleep(self.paso)
                    continue
                for ident in pend:
                    self._mira_parada()
                    self._atiende(ident)
        except Parada as p:
            return self._para(p)
        except KeyboardInterrupt:
            return self._para(Parada("Ctrl-C", RC_SENAL))

    def _mira_parada(self):
        if (self.raiz / PARADA_MAC).exists():
            raise Parada("fichero de parada %s" % (self.raiz / PARADA_MAC), RC_PARADA)
        if time.monotonic() - self.t0 >= self.max_horas * 3600:
            raise Parada("autorización agotada: %s h" % texto_horas(self.max_horas), RC_AUTORIZACION)

    def _falla_carpeta(self, que, e):
        """Un fallo al llegar a la carpeta del relevo: se apunta, se espera cada vez más (hasta 30 s) y, si dura 15 min, se
        para."""
        ahora = time.monotonic()
        if self.desde_error is None:
            self.desde_error = ahora
        self.errores_carpeta += 1
        self.reg("aviso", que="%s (%d seguidos, desde hace %.0f s): %s" % (que, self.errores_carpeta, ahora - self.desde_error,
                                                                          str(e)[:200]))
        if ahora - self.desde_error >= MAX_SIN_CARPETA_S:
            raise Parada("no se llega a la carpeta del relevo desde hace %.0f s (%d intentos)" % (ahora - self.desde_error,
                                                                                                  self.errores_carpeta),
                         RC_CARPETA)
        time.sleep(min(30.0, self.paso * (2 ** min(self.errores_carpeta, 5))))

    def _llega_carpeta(self):
        self.errores_carpeta, self.desde_error = 0, None

    def _lista(self):
        try:
            nombres = self.carpeta.nombres()
        except ErrorCarpeta as e:
            self._falla_carpeta("no se lista la carpeta del relevo", e)
            return None
        self._llega_carpeta()
        return nombres

    def _sin_respuesta(self, nombres):
        hay = set(nombres)
        return [m.group(1) for m in (RX_PETICION.fullmatch(n) for n in nombres)
                if m and ("respuesta_%s.json" % m.group(1)) not in hay]

    def _pendientes(self):
        nombres = self._lista()
        if nombres is None:
            return []
        if PARADA_CARPETA in nombres:
            raise Parada("fichero de parada %s en la carpeta del relevo" % PARADA_CARPETA, RC_PARADA)
        hay = set(nombres)
        out = []
        for n in nombres:
            m = RX_PETICION.fullmatch(n)
            if not m or m.group(1) in self.respondidas:
                continue
            if ("respuesta_%s.json" % m.group(1)) in hay:
                self.respondidas.add(m.group(1))
                self.reg("ya_respondida", id=m.group(1))
                continue
            out.append(m.group(1))
        return out

    def _mira_montaje(self):
        _, h = R.montaje(self.sha_lib, self.sha_cal)
        if h != self.h_montaje:
            raise Parada("el montaje de los mensajes cambió durante la corrida (%s… → %s…)" % (self.h_montaje[:12], h[:12]),
                         RC_MONTAJE)

    # -- una petición
    def _atiende(self, ident):
        self.respondidas.add(ident)
        try:
            b = self.carpeta.lee("peticion_%s.json" % ident)
        except ErrorCarpeta as e:
            self.respondidas.discard(ident)                          # se vuelve a intentar en la vuelta siguiente
            self._falla_carpeta("no se lee la petición %s" % ident, e)
            return
        self._llega_carpeta()
        h_pet = R.sha_bytes(b)
        self.reg("peticion", id=ident, sha256=h_pet, bytes=len(b))
        if ident in self.hechas:
            return self._sin_llamar(ident, None, "ya_llamada: esta petición ya se llamó en una corrida del relevo: no se "
                                                 "vuelve a llamar (un id, una llamada)")
        if len(b) > LIMITE_PETICION:
            return self._sin_llamar(ident, None, "peticion_mal_formada: pasa de %d bytes" % LIMITE_PETICION)
        try:
            pet = R.json_estricto(b)
        except (ValueError, UnicodeDecodeError) as e:
            return self._sin_llamar(ident, None, "peticion_mal_formada: no es JSON estricto (%s)" % str(e)[:120])
        mot = forma_peticion(pet, ident)
        if mot:
            return self._sin_llamar(ident, None, "peticion_mal_formada: %s" % mot)
        if pet["politica"] == "C3" and not pet["base"]["candidatos"]:
            return self._sin_llamar(ident, None, "sin_candidatos: no se llama al modelo (decisión de Adrián, 3-dic)")
        self._mira_montaje()
        try:
            msg = self.K.mensaje_desde_peticion(pet, (self.lib, self.sha_lib), (self.cal, self.sha_cal))
        except self.K.ErrorMontaje as e:
            return self._sin_llamar(ident, None, "no_se_monta: no se monta el mensaje: %s" % str(e)[:300])
        base_info = self._base(pet)
        if base_info is not None and base_info.get("coincide_con_comun") is not True:          # L6: antes sólo se apuntaba
            return self._sin_llamar(ident, msg["mensaje_sha"], "base_no_casa: la base de la petición no es la que da "
                                                               "comun/base.py con la v2 y la calibración fijadas: no se llama")
        fallos = R.escanea_mensaje(msg, self.v2, self.salida_s1, self.k3)              # M-B y M1: antes de mandar
        if fallos:
            self.reg("escaner", id=ident, mensaje_sha=msg["mensaje_sha"], fallos=fallos[:20])
            reglas = ", ".join(sorted({f[0] for f in fallos}))
            self._sin_llamar(ident, msg["mensaje_sha"], "relevo_parado: el escáner no pasa el mensaje (%s): no se manda; es "
                                                        "un fallo nuestro, no de la política" % reglas)
            raise Parada("el escáner no pasa el mensaje de %s (%s): no se manda" % (ident, reglas), RC_ESCANER)
        if self.cli is None:
            res = R.reserva_por_llamada(self.precios, tokens_de(msg), self.limite)
            cubierta = self._reserva(res, ident, pet)
        else:                                                         # brazo CLI: sin reserva
            res, cubierta = None, {}
        self._marca(ident, h_pet)
        self.llamadas += 1
        R.escribe_exclusivo(self.corrida / "mensajes" / ("%s.json" % ident),
                            (json.dumps(msg, ensure_ascii=False, indent=1) + "\n").encode("utf-8"))
        if self.cli is None:
            reg, sep = self.L.llama(self.K.mensajes_api(msg))
        else:                       # dos mensajes: una sesión NUEVA; la guarda (Codex: y el encierro), otra vez, en llama()
            try:
                reg, sep = self._llamador_cli(ident).llama(self.K.mensajes_api(msg))
            except CLI.ErrorCLI as e:
                self.llamadas -= 1                                    # no se invocó la CLI
                self.reg("guarda_cli", id=ident, motivo=str(e)[:300])
                self._sin_llamar(ident, msg["mensaje_sha"], "relevo_parado: la guarda del brazo CLI no deja llamar (la cuenta, "
                                                            "el ejecutable, el encierro o el directorio de trabajo): no se "
                                                            "llamó al modelo")
                raise Parada("la guarda del brazo CLI no deja llamar en %s: %s" % (ident, str(e)[:200]), RC_CLI)
            self.invocaciones_cli += 1
        g = self.L.guarda(self.corrida / "razonamiento", ident, sep, self.corrida / "respuestas" / ("%s.texto.txt" % ident))
        recorte = {}                    # A24 §1: si el motivo se recortó y cuántos caracteres traía; va al registro del relevo
        dec, err, est = (self._decision if self.cli is None else self._decision_cli)(pet, reg, sep, recorte)
        llamada = {"estado": est, "modelo": reg["modelo_devuelto"], "finish": reg["finish"], "tokens_in": reg["tokens_in"],
                   "tokens_out": reg["tokens_out"], "mensaje_sha": msg["mensaje_sha"]}
        self.reg("llamada", id=ident, n=self.llamadas, politica=pet["politica"], condicion=pet["condicion"],
                 frontera=pet["frontera"], mensaje_sha=msg["mensaje_sha"], reserva=None if res is None else dict(res, **cubierta),
                 estado=reg["estado"], estado_http=reg["estado_http"], error_arnes=reg["error_arnes"],
                 modelo_devuelto=reg["modelo_devuelto"], modelo_admitido=reg["modelo_admitido"], finish=reg["finish"],
                 tokens_in=reg["tokens_in"], tokens_out=reg["tokens_out"], tokens_razonamiento=reg["tokens_razonamiento"],
                 entrada_pasa_de_la_reservada=None if res is None else bool(reg["tokens_in"] and
                                                                            reg["tokens_in"] > res["entrada_reservada"]),
                 salida_pasa_de_la_reservada=None if res is None else bool(reg["tokens_out"] and
                                                                           reg["tokens_out"] > res["salida_reservada"]),
                 segundos=reg["segundos"], separacion=g, error=err,
                 motivo_recortado=recorte.get("motivo_recortado"), motivo_caracteres=recorte.get("motivo_caracteres"),
                 decision_huella=None if dec is None else CC.huella(dec), base=base_info,
                 cli=None if self.cli is None else {k: reg.get(k) for k in (
                     "rc", "invocacion", "sesion", "sesion_nueva", "modelo_pedido", "modelo_ancla", "modelo_cambiado",
                     "herramienta", "parar", "tokens_cache_creacion", "tokens_cache_lectura", "coste_estimado_usd")})
        self._publica(ident, {"id": ident, "decision": dec, "llamada": llamada, "error": err})
        if self.cli is None:
            extra = R.exceso_de_tokens(self.precios, res, reg["tokens_in"], reg["tokens_out"])      # L7
            if extra > 0:
                self._exceso(extra, ident, pet, reg)
            transporte = R.es_transporte(reg["estado"])
        else:                                     # brazo CLI: tras dejar la respuesta, lo que para (no se llama más)
            if reg["estado"] == "CLI_LIMITE":
                raise Parada("límite de uso de la cuenta de la CLI en %s (CLI_LIMITE): no se llama más" % ident, RC_CLI)
            if reg.get("parar"):
                raise Parada("la CLI pide parar en %s: %s" % (ident, reg["parar"]), RC_CLI)
            transporte = reg["estado"] in CLI.TRANSPORTE_CLI
        self.seguidos = self.seguidos + 1 if transporte else 0
        if self.seguidos >= 2:
            raise Parada("dos errores de transporte seguidos (el último, %s)" % reg["estado"], RC_TRANSPORTE)
        if self.llamadas >= self.max_llamadas:
            raise Parada("autorización agotada: %d de %d llamadas" % (self.llamadas, self.max_llamadas), RC_AUTORIZACION)

    def _base(self, pet):
        """Sólo se informa (no decide nada): ¿da comun/base.py la misma base con la v2 y la calibración fijadas?"""
        if pet["politica"] != "C3":
            return None
        try:
            b = json.loads(json.dumps(CB.calcula_base(pet["frontera"], pet["estado"]["lecturas"], pet["estado"]["canales"],
                                                      self.v2, self.k3)))
            return {"coincide_con_comun": CC.canon(b) == CC.canon(pet["base"]), "candidatos": len(pet["base"]["candidatos"])}
        except Exception as e:                                       # noqa: BLE001
            return {"coincide_con_comun": None, "error": "%s: %s" % (type(e).__name__, str(e)[:160])}

    def _decision(self, pet, reg, sep, recorte=None):
        """→ (decision | None, error | None, estado de la llamada). A24 §1: un motivo de más de 200 caracteres se recorta (en
        comun/esquemas, el mismo código que la puerta del bucle) y, si se llegó a leer el motivo, `recorte` dice si se recortó y
        cuántos caracteres traía."""
        if reg["estado"] == "OK":
            if not reg["modelo_admitido"]:
                return None, "otro_modelo: el modelo devuelto (%s) no es el configurado" % reg["modelo_devuelto"], "OK"
            if reg["finish"] != "stop":
                return None, "finish: %s (la salida no acabó: no se usa)" % reg["finish"], "OK"
            if sep["estado"] != "OK":
                return None, "razonamiento_sin_separar: no se separa", "OK"   # A19 §5: la clase, sin el motivo (y con «:»,
                #                                                                     que es como atribucion.clase_de_error la lee)
            valida = SQ.valida_texto_decision_c3 if pet["politica"] == "C3" else SQ.valida_texto_decision_c2
            try:
                return valida(sep["respuesta"], recorte), None, "OK"
            except SQ.Rechazo as r:
                ruta = R.ruta_del_campo(r.motivo)                      # A19 §5: el código y el campo, ningún texto del modelo
                return None, "forma: %s%s" % (r.codigo, (": " + ruta) if ruta else ""), "OK"
        if reg["estado"] == "MODELO_PROHIBIDO":
            return None, "modelo_prohibido: el modelo devuelto casa con claude|anthropic|codex", "error"
        return None, "%s: %s%s%s" % (clase_transporte(reg["estado"], reg["estado_http"]), reg["estado"],
                                     " HTTP %s" % reg["estado_http"] if reg["estado_http"] else "",
                                     " (%s)" % str(reg["error_arnes"])[:160] if reg["error_arnes"] else ""), "error"

    def _llamador_cli(self, ident):
        """Brazo CLI: con quién se llama en esta petición. Codex: un Llamador NUEVO, con su carpeta razonamiento/peticion_<id>/
        (el de Codex escribe el sistema en cli_sistema.txt de su carpeta y no admite otro, y el sistema de C2 y el de C3 no
        son el mismo; el id ya pasó RX_PETICION y «un id, una llamada»), con la autoprueba del encierro de la orden interna
        (el Llamador la contrasta con el perfil). Su constructor pasa la guarda y el encierro: si se niegan, ErrorCLI, como
        llama(). Claude: el de la corrida."""
        if R.CLI_T != "codex":
            return self.L
        return CLI.Llamador(self.cli["cfg"], self.ens, self.corrida / "razonamiento" / ("peticion_" + ident),
                            R.libro_cli(self.ens), "relevo R3 %s %s" % (self.corrida.name, ident),
                            modelo_ancla=self.cli["ancla"], autoprueba=self.cli.get("autoprueba"))

    def _decision_cli(self, pet, reg, sep, recorte=None):
        """Brazo CLI: lo propio de la CLI a su clase (CLASE_ERROR_CLI, CLASE_HERRAMIENTA_CLI, CLASE_MODELO_CAMBIADO_CLI;
        Codex, CLASE_SISTEMA_IO_CLI); con una respuesta OK y limpia, lo mismo que _decision (finish, separación, forma con
        comun/esquemas)."""
        if reg.get("sistema_io_intacto") is False:                    # Codex: la custodia del sistema no se sostiene
            est = "OK" if reg["estado"] == "OK" else "error"
            return None, ("%s: sistema_io_cambiado (el sistema que lee Codex en «io» ya no era el que escribió el relevo al "
                          "acabar la llamada; estado %s): la respuesta no se usa; el relevo se para"
                          % (CLASE_SISTEMA_IO_CLI, reg["estado"])), est
        if reg["estado"] == "OK":
            if reg.get("parar") == "herramienta" or reg.get("herramienta"):
                return None, ("%s: herramienta (la CLI dice que el modelo pidió una herramienta, y va sin ninguna): no se "
                              "usa" % CLASE_HERRAMIENTA_CLI), "OK"
            if not reg["modelo_admitido"] or reg.get("modelo_cambiado"):
                return None, ("%s: el modelo servido (%s) no es el de la sonda (%s) o no es de la familia de la configuración"
                              % (CLASE_MODELO_CAMBIADO_CLI, reg["modelo_devuelto"], reg.get("modelo_ancla"))), "OK"
            return self._decision(pet, reg, sep, recorte)
        clase = CLASE_ERROR_CLI.get(reg["estado"], "transporte_arnes")
        return None, "%s: %s (brazo CLI%s)%s" % (
            clase, reg["estado"], "" if reg.get("rc") is None else ", rc %s" % reg["rc"],
            ": sin respuesta del modelo; el relevo se para" if clase == "relevo_parado" else ""), "error"

    def _exceso(self, extra, ident, pet, reg):
        """L7: los tokens reales pasaron de los reservados. Se reserva la diferencia (del anticipo si llega; si no, una fila de
        complemento de 0 llamadas en el libro) y, si no cabe en el tope, se para (la respuesta ya está dejada)."""
        self.reg("exceso", id=ident, usd=extra, tokens_in=reg["tokens_in"], tokens_out=reg["tokens_out"])
        if self.credito + 1e-9 >= extra:
            self.credito -= extra
            self.usd_llamadas += extra
            return
        motivo = ("Mantle · %s (%s) · RELEVO de la ronda 3 · COMPLEMENTO de la llamada %d (%s, id %s): los tokens reales pasan "
                  "de los reservados · %s $ · autorización sha256 %s · sello %s · %s%s" % (
                      R.ALIAS, R.MODELO, self.llamadas, pet["politica"], ident, extra, self.h_aut, self.sello, MC.hora(),
                      " · ENSAYO EN SECO" if self.ens else ""))
        cabe, hecho, tope = R.apunta_fila(self.cb, extra, motivo, llamadas=0)
        if not cabe:
            raise Parada("no cabe el exceso de la llamada %s: reservado %.4f $ + %.4f $ > tope %.2f $" % (ident, hecho, extra,
                                                                                                          tope), RC_GASTO)
        self.filas_nuevas += 1
        self.usd_filas += extra
        self.usd_llamadas += extra

    def _reserva(self, res, ident, pet):
        """Con el anticipo, si llega para la cuenta EXACTA de la llamada; si no, una fila del libro con la cuenta hacia arriba."""
        usd = res["usd"]
        if self.credito + 1e-9 >= res["usd_exacto"]:
            self.credito -= res["usd_exacto"]
            self.usd_llamadas += res["usd_exacto"]
            return {"cubierta_por": "anticipo", "anticipo_restante_usd": round(self.credito, 6)}
        motivo = ("Mantle · %s (%s) · RELEVO de la ronda 3 · llamada %d (%s, frontera %s, id %s) · reserva por llamada %s $ · "
                  "autorización sha256 %s · sello %s · %s%s" % (R.ALIAS, R.MODELO, self.llamadas + 1, pet["politica"],
                                                                 pet["frontera"], ident, usd, self.h_aut, self.sello, MC.hora(),
                                                                 " · ENSAYO EN SECO" if self.ens else ""))
        cabe, hecho, tope = R.apunta_fila(self.cb, usd, motivo)
        if not cabe:
            raise Parada("no cabe el gasto: reservado %.4f $ + esta llamada %.4f $ > tope %.2f $" % (hecho, usd, tope), RC_GASTO)
        self.filas_nuevas += 1
        self.usd_filas += usd
        self.usd_llamadas += usd
        return {"cubierta_por": "fila_nueva", "reservado_antes_usd": round(hecho, 4), "tope_usd": tope}

    def _sin_llamar(self, ident, msg_sha, error):
        self.sin_llamada += 1
        self.reg("sin_llamada", id=ident, error=error)
        self._publica(ident, {"id": ident, "decision": None, "error": error,
                              "llamada": {"estado": "error", "modelo": None, "finish": None, "tokens_in": None,
                                          "tokens_out": None, "mensaje_sha": msg_sha}})

    def _publica(self, ident, resp):
        b = R.bytes_contrato(resp)
        local = self.corrida / "respuestas" / ("%s.json" % ident)
        if not local.exists():
            R.escribe_exclusivo(local, b)
        t0, intento = time.monotonic(), 0
        while time.monotonic() - t0 < MAX_PUBLICAR_S:
            intento += 1
            try:
                r = self.carpeta.publica("respuesta_%s.json" % ident, b)
            except ErrorCarpeta as e:
                self.reg("aviso", que="no se deja la respuesta de %s (intento %d): %s" % (ident, intento, str(e)[:200]))
                time.sleep(min(30.0, 2.0 * intento))
                continue
            self._llega_carpeta()
            self.no_publicadas.pop(ident, None)
            if r == "ya_existe":
                self.reg("aviso", que="ya había una respuesta para %s: no se pisa" % ident)
            self.reg("respuesta", id=ident, sha256=R.sha_bytes(b), con_decision=resp["decision"] is not None,
                     error=resp["error"])
            return
        self.no_publicadas[ident] = b
        raise Parada("no se pudo dejar la respuesta de %s en la carpeta del relevo (queda en %s)" % (ident, local), RC_CARPETA)

    def _para(self, p):
        self._fin_latido.set()                            # deja de latir: el runtime lo verá parado (o caído)
        for ident, b in list(self.no_publicadas.items()):
            try:
                self.carpeta.publica("respuesta_%s.json" % ident, b)
                self.no_publicadas.pop(ident, None)
            except ErrorCarpeta:
                pass
        contestadas = []
        try:
            nombres = self.carpeta.nombres()
        except ErrorCarpeta:
            nombres = []
        for ident in self._sin_respuesta(nombres):
            if ident in self.no_publicadas:
                continue
            try:
                self._sin_llamar(ident, None, "relevo_parado: relevo parado (%s): no se llamó al modelo" % p.motivo)
                contestadas.append(ident)
            except Parada:
                break
        resumen = {"motivo": p.motivo, "rc": p.rc, "llamadas": self.llamadas, "max_llamadas": self.max_llamadas,
                   "horas": round((time.monotonic() - self.t0) / 3600, 4), "max_horas": self.max_horas,
                   "respuestas_sin_llamada": self.sin_llamada, "contestadas_al_parar": contestadas,
                   "anticipo_usd": round(self.anticipo_usd, 4), "anticipo_restante_usd": round(self.credito, 4),
                   "filas_nuevas_del_libro": self.filas_nuevas, "usd_en_filas_nuevas": round(self.usd_filas, 4),
                   "usd_reservado_por_llamadas": round(self.usd_llamadas, 4), "sin_publicar": sorted(self.no_publicadas),
                   "latidos": self.latidos, "latidos_fallidos": self.latidos_fallidos}
        if self.cli is not None:                          # brazo CLI: no hay anticipo, libro de gasto ni reserva
            for k in ("anticipo_usd", "anticipo_restante_usd", "filas_nuevas_del_libro", "usd_en_filas_nuevas",
                      "usd_reservado_por_llamadas"):
                resumen[k] = None
            resumen["brazo_cli"] = {"transporte": R.CLI_T, "invocaciones": self.invocaciones_cli,
                                    "libro": str(R.libro_cli(self.ens))}
        self.reg("parada", **resumen)
        print("AVISO · relevo parado: %s · %d llamada(s) · %s" % (p.motivo, self.llamadas,
                                                                  json.dumps(resumen, ensure_ascii=False)), flush=True)
        self.carpeta.cierra()
        self.f_reg.close()
        return p.rc


def dentro(a):
    global para
    quien = "relevo_mac.py (_dentro, brazo CLI)" if R.CLI_T else "relevo_mac.py (dentro de con_bedrock.sh)"
    CM._QUIEN[0] = quien
    para = lambda m: _para_dentro(quien, m)                        # noqa: E731  (dentro ya hay reserva: no «NO se lanza»)
    ens = MC.ensayo_dir()
    if R.CLI_T:                    # brazo CLI: la última fila de inicio del libro propio es la de ESTA autorización
        mot = R.comprueba_dentro_cli(ens, a.h_aut, a.sello)
    else:
        cb = MC.carpeta_bedrock(ens) if ens else CM.CARPETA_BEDROCK_REAL
        mot = R.comprueba_dentro(cb, a.h_aut, a.sello, a.n_cb, ens)
    if mot:
        _para_dentro(quien, mot)
    datos, mot = CA.lee(a.autorizacion)
    if datos is None or R.sha_bytes(datos) != a.h_aut:
        _para_dentro(quien, "la autorización no es la que comprobó el lanzador")
    lim_aut, mot = limites(datos)
    if mot or lim_aut != (a.llamadas_max, a.horas_max):
        _para_dentro(quien, "los límites no son los de la autorización")
    if R.sha(a.config_uso) != a.sha_uso or a.modo != ("prueba" if ens else "real"):
        _para_dentro(quien, "la configuración o el modo no son los que comprobó el lanzador")
    cli = None
    if R.CLI_T:
        if a.config_uso != a.config or a.sha_uso != a.sha_config:
            _para_dentro(quien, "en el brazo CLI la configuración que se usa es la de la orden")
        try:
            cfg_d, _, _, modo2 = CLI.comprueba_config(a.config_uso, a.sha_uso, ens, R.CONFIG_PLENO)
            aut_enc = CLI.autoprueba_encierro(cfg_d, ens)        # Codex: el encierro otra vez, en la orden interna
        except CLI.ErrorCLI as e:
            _para_dentro(quien, str(e))
        if modo2 != a.modo:
            _para_dentro(quien, "el modo no es el que comprobó el lanzador")
        nombre, lim = "cli", cfg_d.get("limite_tokens")
        cli = {"cfg": cfg_d, "ancla": None if a.ancla in (None, "-") else a.ancla, "autoprueba": aut_enc}
    else:
        nombre, lim = cual_config(a.config, a.sha_config)
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens)):
        if mot:
            _para_dentro(quien, mot)
    v2, k3 = entradas(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion)
    s1, info_s1 = salida_s1(a.sha_liberacion, quien)
    if R.montaje(a.sha_liberacion, a.sha_calibracion)[1] != a.montaje:
        _para_dentro(quien, "el montaje no es el de la autorización")
    carpeta = carpeta_de(a, ens)
    try:
        carpeta.comprueba()
    except ErrorCarpeta as e:
        _para_dentro(quien, str(e))
    try:
        rel = Relevo(a, ens, carpeta, v2, k3, lim, a.n_cb, cli=cli)
    except CLI.ErrorCLI as e:                                         # el Llamador de la CLI no arranca (la guarda)
        _para_dentro(quien, "no arranca el Llamador de la CLI: %s" % e)
    rel.salida_s1 = s1
    ex = R.escaner().reglas_extra(v2=v2, salida_s1=s1)
    reglas = {t: {rid: sum(1 for r in ex.get(t, []) if r[0] == rid) for rid in ("v2_nombre", "s1_texto_libre", "s1_numero_cal")}
              for t in ("c2_frontera", "c3_frontera")}
    rel.reg("arranque", pid=os.getpid(), python=sys.version.split()[0], carpeta=carpeta.describe(),
            salida_s1=info_s1, reglas_del_escaner_que_salen_de_los_datos=reglas,
            autorizacion={"ruta": str(a.autorizacion), "sha256": a.h_aut, "sello": a.sello},
            limites={"llamadas": a.llamadas_max, "horas": a.horas_max},
            config={"nombre": nombre, "ruta": str(a.config), "sha256": a.sha_config, "uso": str(a.config_uso),
                    "sha256_uso": a.sha_uso, "modo": a.modo, "limite_salida": lim},
            montaje=dict(R.montaje(a.sha_liberacion, a.sha_calibracion)[0], huella=a.montaje),
            anticipo=None if cli else {"llamadas": a.n_cb, "usd": round(rel.anticipo_usd, 4)},
            tope_usd=rel.tope, ensayo_en_seco=ens is not None, horas_clave=os.environ.get("MANTLE_ENSAYO_HORAS_CLAVE"),
            brazo_cli=None if not cli else {
                "que": "EXPLORATORIO (I297, I299): sin Bedrock, sin con_bedrock.sh, sin reserva; una sesión nueva por petición",
                "transporte": R.CLI_T, "ejecutable": cli["cfg"]["ejecutable"], "modelo_pedido": cli["cfg"]["modelo"],
                "modelo_ancla_de_la_sonda": cli["ancla"], "libro": str(R.libro_cli(ens)),
                "directorio_trabajo": cli["cfg"]["directorio_trabajo"], "clases_de_error_cli": CLASE_ERROR_CLI,
                "herramienta": CLASE_HERRAMIENTA_CLI, "modelo_cambiado": CLASE_MODELO_CAMBIADO_CLI,
                "sistema_io_cambiado": CLASE_SISTEMA_IO_CLI if R.CLI_T == "codex" else None,
                "encierro": cli["cfg"].get("encierro"), "autoprueba_encierro": cli.get("autoprueba"),
                "llamador": ("uno nuevo por petición, en razonamiento/peticion_<id>/" if R.CLI_T == "codex" else
                             "el de la corrida, en razonamiento/")})
    print("relevo en marcha · %s · %d llamadas · %s h · config %s · corrida %s" % (
        carpeta.describe(), a.llamadas_max, texto_horas(a.horas_max), nombre, a.corrida), flush=True)
    sys.exit(rel.corre())


# ------------------------------------------------------------------ lanzar (fuera de con_bedrock.sh: comprobar y lanzar)
def lanza(a):
    ens = MC.ensayo_dir()
    ancla = R.ancla_modelo()                                                       # ADAPTACIÓN OTROS-LLM: antes ancla_kimi
    CM.comprueba_anclas(ancla, R.K, ens)
    candado = CM.cerrojo(ens if ens else MC.MANTLE)
    cb = MC.carpeta_bedrock(ens) if ens else CM.CARPETA_BEDROCK_REAL
    con_bedrock = cb / "con_bedrock.sh"
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno")
    cfg_uso, h_uso, modo, nombre, lim = comprueba_config(a.config, a.sha_config, ens)
    v2, k3 = entradas(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion)
    _, info_s1 = salida_s1(a.sha_liberacion)
    if info_s1.get("aviso"):
        print("aviso: %s" % info_s1["aviso"])
    _, h_montaje = R.montaje(a.sha_liberacion, a.sha_calibracion)
    rz = raiz(ens)
    aut = Path(a.autorizacion).resolve()
    if aut.parent != rz.resolve() or not aut.name.startswith("AUTORIZACION_RELEVO_"):
        para("la autorización de una corrida del relevo es %s/AUTORIZACION_RELEVO_<instante>.txt" % rz)
    datos, mot = CA.lee(aut)
    if datos is None:
        para("autorización: %s" % mot)
    mot = R.juzga_autorizacion(datos, CLAVE, a.sha_config, ["montaje sha256 %s" % h_montaje], ens)
    if mot:
        para("autorización: %s" % mot)
    lim_aut, mot = limites(datos)
    if mot:
        para("autorización: %s" % mot)
    n_max, h_max = lim_aut
    h_aut, se_aut, inst_aut = CM.no_usada(datos, cb)
    CM.comprueba_sonda_previa((ens / "real") if ens else (R.K / "real"), sha_sonda(ens), modo, "pleno")
    pasa_p, _, mot_p = R.precio_de_tope(cb / "tope.json", a.config)              # M1: tope.json manda en los precios
    if not pasa_p:
        para("precio: %s (tope.json manda; PARAR y decírselo a Adrián)" % "; ".join(mot_p))
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens),           # decisiones 16 y 7
                R.anclas_prueba(ens, a.sha_liberacion, a.sha_calibracion)):     # A1–A18 y v2, c_S1, c_G1 congeladas
        if mot:
            para(mot)
    if (rz / PARADA_MAC).exists():
        para("existe el fichero de parada %s: se borra a mano antes de lanzar" % (rz / PARADA_MAC))
    carpeta = carpeta_de(a, ens)
    try:
        carpeta.comprueba()
        if PARADA_CARPETA in carpeta.nombres():
            para("existe %s en la carpeta del relevo: se borra antes de lanzar" % PARADA_CARPETA)
    except ErrorCarpeta as e:
        para("la carpeta del relevo: %s" % e)
    res = reservas_por_tipo(cb, muestras(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion, v2, k3), lim)
    n_cb = anticipo(h_max)
    tope, precios = R.tope_de(cb)
    u = R.u_con_bedrock(precios)
    hecho, _ = R.reservado(cb)
    if hecho + n_cb * u > tope + 1e-9:
        para("no cabe ni el anticipo en el tope: reservado %.2f $ + %d × %.4f $ > %.2f $. Subir el tope lo aprueba Adrián"
             % (hecho, n_cb, u, tope))
    corrida = rz / "corridas" / R.sello_carpeta()
    corrida.mkdir(parents=True)
    motivo = ("Mantle · %s (%s) · RELEVO de la ronda 3 (prueba por episodio, G1 simulado) · anticipo de %d llamada(s) para que la "
              "clave dure %d h · como mucho %d llamadas y %s h · reserva por llamada C2 %s $, C3 %s $ (config %s, salida %d) · "
              "autorización sha256 %s · sello %s · instante %s · %s%s" % (
                  R.ALIAS, R.MODELO, n_cb, n_cb + 1, n_max, texto_horas(h_max), res["C2"]["usd"], res["C3"]["usd"], nombre, lim,
                  h_aut, se_aut, inst_aut, MC.hora(), " · ENSAYO EN SECO" if ens else ""))
    lugar = ["--local", str(Path(a.local).resolve())] if a.local else ["--ssh", a.ssh, "--remoto", a.remoto]
    dentro_cmd = [R.PY, "-I", "-B", str(Path(__file__).resolve()), "_dentro", "--corrida", str(corrida),
                  "--autorizacion", str(aut), "--h-aut", h_aut, "--sello", se_aut, "--n-cb", str(n_cb),
                  "--llamadas-max", str(n_max), "--horas-max", texto_horas(h_max), "--config", str(Path(a.config).resolve()),
                  "--sha-config", a.sha_config, "--config-uso", str(cfg_uso), "--sha-uso", h_uso, "--modo", modo,
                  "--liberacion", str(Path(a.liberacion).resolve()), "--sha-liberacion", a.sha_liberacion,
                  "--calibracion", str(Path(a.calibracion).resolve()), "--sha-calibracion", a.sha_calibracion,
                  "--montaje", h_montaje] + lugar
    todo = [str(con_bedrock), "--llamadas", str(n_cb), "--motivo", motivo, "/usr/bin/nice", "-n", "15"] + dentro_cmd
    cabecera = ("inicio %s · relevo · %s · %s · config %s · %d llamadas · %s h · anticipo %d × %.4f $ · reserva por llamada C2 "
                "%s $, C3 %s $ · llevamos %.2f de %.2f $ · corrida %s" % (
                    MC.hora(), carpeta.describe(), "ENSAYO (modo prueba, copia de con_bedrock)" if ens else "REAL (Bedrock)",
                    nombre, n_max, texto_horas(h_max), n_cb, u, res["C2"]["usd"], res["C3"]["usd"], hecho, tope, corrida))
    return candado, todo, corrida / "lanza.log", cabecera


def lanza_cli(a):
    """Brazo CLI (I299): las mismas comprobaciones que lanza() sin nada de Bedrock (ni ancla de mantle, ni tope, ni anticipo,
    ni con_bedrock.sh). El cerrojo es el de las tandas y la sonda del árbol (tandas/real). La autorización se marca usada con
    una fila «inicio» del libro propio, apuntada al final, tras todas las comprobaciones; la orden interna sólo corre si
    ésa es la última fila de inicio. → (cerrojo, orden interna, log, cabecera)."""
    ens = MC.ensayo_dir()
    candado = CM.cerrojo(R.raiz_tandas(ens) / "real")
    if os.environ.get("LLM_SEMILLA_BASE_C3"):
        para("LLM_SEMILLA_BASE_C3 está en el entorno")
    cfg_d, cfg_uso, h_uso, modo = config_cli(a.config, a.sha_config, ens)
    try:                                       # Codex: la autoprueba del encierro, sin modelo, antes de nada más
        aut_enc = CLI.autoprueba_encierro(cfg_d, ens)
    except CLI.ErrorCLI as e:
        para(str(e))
    entradas(a.liberacion, a.sha_liberacion, a.calibracion, a.sha_calibracion)
    _, info_s1 = salida_s1(a.sha_liberacion)
    if info_s1.get("aviso"):
        print("aviso: %s" % info_s1["aviso"])
    _, h_montaje = R.montaje(a.sha_liberacion, a.sha_calibracion)
    rz = raiz(ens)
    aut = Path(a.autorizacion).resolve()
    if aut.parent != rz.resolve() or not aut.name.startswith("AUTORIZACION_RELEVO_"):
        para("la autorización de una corrida del relevo es %s/AUTORIZACION_RELEVO_<instante>.txt" % rz)
    datos, mot = CA.lee(aut)
    if datos is None:
        para("autorización: %s" % mot)
    mot = R.juzga_autorizacion(datos, CLAVE_CLI, h_uso, ["montaje sha256 %s" % h_montaje], ens)
    if mot:
        para("autorización: %s" % mot)
    lim_aut, mot = limites(datos)
    if mot:
        para("autorización: %s" % mot)
    n_max, h_max = lim_aut
    for mot in (R.comprueba_preregistro(ens), R.comprueba_dominio(ens),           # decisiones 16 y 7
                R.anclas_prueba(ens, a.sha_liberacion, a.sha_calibracion)):     # A1–A18 y v2, c_S1, c_G1 congeladas
        if mot:
            para(mot)
    if (rz / PARADA_MAC).exists():
        para("existe el fichero de parada %s: se borra a mano antes de lanzar" % (rz / PARADA_MAC))
    carpeta = carpeta_de(a, ens)
    try:
        carpeta.comprueba()
        if PARADA_CARPETA in carpeta.nombres():
            para("existe %s en la carpeta del relevo: se borra antes de lanzar" % PARADA_CARPETA)
    except ErrorCarpeta as e:
        para("la carpeta del relevo: %s" % e)
    try:
        h_aut, se_aut, inst_aut = R.no_usada_cli(datos, ens)
        ancla = R.sonda_vigente(ens, h_uso, cfg_d)
    except R.Para as e:
        para(str(e))
    corrida = rz / "corridas" / R.sello_carpeta()
    corrida.mkdir(parents=True)
    CLI.apunta(R.libro_cli(ens), {"tipo": "inicio", "relevo": "R3", "autorizacion_sha256": h_aut, "sello": se_aut,
                                  "instante": inst_aut, "config_sha256": h_uso, "modelo_pedido": cfg_d["modelo"],
                                  "modelo_ancla": ancla, "montaje": h_montaje, "llamadas_como_mucho": n_max,
                                  "horas_como_mucho": h_max, "carpeta": carpeta.describe(), "corrida": corrida.name,
                                  "ensayo_en_seco": ens is not None, "autoprueba_encierro": aut_enc})
    lugar = ["--local", str(Path(a.local).resolve())] if a.local else ["--ssh", a.ssh, "--remoto", a.remoto]
    dentro_cmd = ["/usr/bin/nice", "-n", "15", R.PY, "-I", "-B", str(Path(__file__).resolve()), "_dentro",
                  "--corrida", str(corrida), "--autorizacion", str(aut), "--h-aut", h_aut, "--sello", se_aut, "--n-cb", "0",
                  "--llamadas-max", str(n_max), "--horas-max", texto_horas(h_max), "--config", str(cfg_uso),
                  "--sha-config", h_uso, "--config-uso", str(cfg_uso), "--sha-uso", h_uso, "--modo", modo,
                  "--liberacion", str(Path(a.liberacion).resolve()), "--sha-liberacion", a.sha_liberacion,
                  "--calibracion", str(Path(a.calibracion).resolve()), "--sha-calibracion", a.sha_calibracion,
                  "--montaje", h_montaje, "--ancla", ancla or "-"] + lugar
    cabecera = ("inicio %s · relevo · %s · %s · BRAZO CLI EXPLORATORIO (I297): %s, modelo pedido %s, ancla de la sonda %s · sin "
                "Bedrock ni reserva · una sesión nueva por petición%s · %d llamadas · %s h · corrida %s" % (
                    MC.hora(), carpeta.describe(), "ENSAYO (CLI falsa)" if ens else "REAL", cfg_d["ejecutable"],
                    cfg_d["modelo"], ancla or "(la CLI no lo dice)",
                    " · DENTRO del encierro (autoprueba: pasa)" if aut_enc else "", n_max, texto_horas(h_max), corrida))
    return candado, dentro_cmd, corrida / "lanza.log", cabecera


def corre_lanza(a):
    try:
        _candado, todo, log, cabecera = (lanza_cli if R.CLI_T else lanza)(a)   # noqa: F841 (el cerrojo se suelta al salir)
    except SystemExit:
        raise
    except R.Para as e:
        para(str(e))
    except Exception as e:                                         # noqa: BLE001  (nada reservado todavía)
        para("error inesperado antes de reservar (%s: %s)" % (type(e).__name__, str(e)[:300]))
    env = {k: v for k, v in os.environ.items() if k not in R.QUITAR_ENTORNO}
    with open(log, "a", encoding="utf-8") as L:
        def di(t):
            print(t, flush=True)
            L.write(t + "\n")
            L.flush()
        di(cabecera)
        p = subprocess.Popen(todo, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env=env)
        while True:
            try:
                for linea in p.stdout:
                    if "bearer" in linea.lower():
                        continue
                    di(linea.rstrip("\n"))
                break
            except KeyboardInterrupt:
                di("Ctrl-C: el relevo se para solo y contesta lo que esté esperando")
        rc = p.wait()
        di("fin %s rc=%d" % (MC.hora(), rc))
    sys.exit(rc)


# ------------------------------------------------------------------ resumen de una corrida (sin el razonamiento)
def resumen(corrida):
    filas = [json.loads(l) for l in (Path(corrida) / "registro.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    ll = [f for f in filas if f["evento"] == "llamada"]
    out = {"corrida": str(corrida), "llamadas": len(ll),
           "por_politica": {p: sum(1 for f in ll if f["politica"] == p) for p in ("C2", "C3")},
           "con_error": sum(1 for f in ll if f.get("error")), "sin_llamada": sum(1 for f in filas if f["evento"] == "sin_llamada"),
           "reservado_usd": round(sum((f.get("reserva") or {}).get("usd") or 0 for f in ll), 4),   # brazo CLI: sin reserva
           "tokens_in": sum(f.get("tokens_in") or 0 for f in ll), "tokens_out": sum(f.get("tokens_out") or 0 for f in ll),
           "finish": sorted({str(f.get("finish")) for f in ll}),
           "parada": next((f for f in filas if f["evento"] == "parada"), None)}
    print(json.dumps(out, ensure_ascii=False, indent=1))


# ------------------------------------------------------------------ línea de órdenes
def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    sub.add_parser("deriva-config")
    o = sub.add_parser("autoriza")
    o.add_argument("--llamadas", type=int, required=True)
    o.add_argument("--horas", type=float, required=True)
    for x in ("--config", "--liberacion", "--sha-liberacion", "--calibracion", "--sha-calibracion"):
        o.add_argument(x, required=True)
    o.add_argument("--palabras-de")
    for nombre in ("lanza", "_dentro"):
        o = sub.add_parser(nombre)
        g = o.add_mutually_exclusive_group(required=True)
        g.add_argument("--ssh", nargs="?", const=HOST)
        g.add_argument("--local")
        o.add_argument("--remoto", default=REMOTO)
        for x in ("--autorizacion", "--config", "--sha-config", "--liberacion", "--sha-liberacion", "--calibracion",
                  "--sha-calibracion"):
            o.add_argument(x, required=True)
        if nombre == "_dentro":
            for x in ("--corrida", "--h-aut", "--sello", "--config-uso", "--sha-uso", "--modo", "--montaje"):
                o.add_argument(x, required=True)
            o.add_argument("--n-cb", type=int, required=True)
            o.add_argument("--llamadas-max", type=int, required=True)
            o.add_argument("--horas-max", type=float, required=True)
            o.add_argument("--ancla")                       # brazo CLI: el modelo servido de la sonda («-» si no lo dice)
    o = sub.add_parser("resumen")
    o.add_argument("corrida")
    a = ap.parse_args()
    try:
        if a.orden == "deriva-config":
            ruta = CONFIG_TECHO[0]
            b = deriva_config_bytes(R.CONFIG_PLENO[0].read_bytes())
            if R.sha(R.CONFIG_PLENO[0]) != R.CONFIG_PLENO[1]:
                para("la configuración pleno no es la congelada")
            if ruta.exists():
                print("%s ya existe · %s · sha256 %s" % (ruta, "casa con la derivación" if ruta.read_bytes() == b
                                                         else "NO casa con la derivación", R.sha(ruta)))
                return
            h = R.escribe_exclusivo(ruta, b)
            os.chmod(ruta, 0o444)
            print("escrita %s · sha256 %s (fíjala en CONFIG_TECHO)" % (ruta, h))
        elif a.orden == "autoriza":
            (autoriza_cli if R.CLI_T else autoriza)(a)
        elif a.orden == "lanza":
            corre_lanza(a)
        elif a.orden == "_dentro":
            try:
                dentro(a)
            except R.Para as e:
                _para_dentro("relevo_mac.py (_dentro, brazo CLI)" if R.CLI_T else "relevo_mac.py (dentro de con_bedrock.sh)",
                             str(e))
        else:
            resumen(a.corrida)
    except R.Para as e:
        para(str(e))


if __name__ == "__main__":
    main()
