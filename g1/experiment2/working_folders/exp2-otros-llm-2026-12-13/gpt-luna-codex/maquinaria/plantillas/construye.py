#!/usr/bin/env python3
"""Ronda 3 · montaje de los mensajes al modelo · plantillas/ · 3-dic-2026.

QUÉ HACE. Monta los cuatro mensajes de la ronda 3 a partir de las plantillas de esta carpeta, de las piezas comunes
(maquinaria/comun/) y de ficheros fijados por su huella:
  · c3_s1        la revisión v1 → v2 y la calibración de S1 (Summit simulado), contrato §9;
  · c3_s3        la calibración de S3 (G1 simulado) con los campos estructurados de v2, contrato §9;
  · c3_frontera  la decisión de C3 en una frontera: base B_t (§4) → decision_c3 (§5);
  · c2_frontera  la decisión de C2 en una frontera: lo acumulado → decision_c2 (§6).
Cada mensaje sale con su huella, `mensaje_sha` = condiciones.huella({"sistema": S, "usuario": U}) (sha256 del JSON
canónico de comun/). El relevo manda [{"role": "system", "content": S}, {"role": "user", "content": U}] y apunta esa
huella en `llamada.mensaje_sha` (contrato §7).

QUÉ NO HACE. No llama a ningún modelo ni a la red, ni toca Bedrock. No valida lo que conteste el modelo: eso es de
comun/esquemas.py. Sólo comprueba lo que necesita para montar bien (huellas, forma de la petición, que la base case con
la liberación y la calibración fijadas) y, si algo no cuadra, se para: falla cerrado. Importa comun/ sin escribir
__pycache__ dentro, porque esa carpeta no es nuestra.

DE DÓNDE SALE CADA COSA.
  · comun/entradas.py: las variables de cada clase, los canales declarados de los hechos de personas, θ, ρ, n, el mínimo
    de D2-B y el paso de la rejilla. comun/condiciones.py: la huella, el JSON canónico y las dos gramáticas
    (GRAMATICA_Z para las reglas, GRAMATICA_LECT para las condiciones). Nada de eso se copia aquí.
  · v1: comun/liberacion_v1.json, TAL CUAL (su texto, que es JSON canónico), fijada por su huella. El validador compara
    la v1 de dentro de v2 con ésta, textos incluidos (orden de la coordinación, 3-dic).
  · ENTRADAS_PERSONAS.md (sha 139738bf…): de aquí salen los TEXTOS de las declaraciones (B), las capacidades (C) y la
    atribución (E). Con el dominio del objetivo APROBADO (comun/dominio_objetivo.json, «aprobado»: true), las líneas del Summit
    XL y del Unitree G1 de C salen de ENTRADAS_ENMIENDA_DOMINIO.md (780aa762…, aprobada por Adrián el 3-dic, con el tope de d a 0,82 m), que les añade
    la región; y la región va además en las guardas comunes de la frontera de C2 y de C3 (_guardas.txt) y en lo que comprueba
    la puerta (_acciones.txt). Sin aprobar, nada de eso va. Transformaciones declaradas (también en
    `procedencia.transformaciones` de cada mensaje):
      - C: SIN la glosa «(to prepare)», en todos los mensajes, para que C2 y C3 reciban lo mismo. La glosa nombra la
        distinción que S1 tiene que descubrir (REVISION §1d). Quitada por decisión de la coordinación (3-dic), que se
        lo dice a Adrián; el interruptor QUITAR_GLOSA_CAPACIDADES queda fijado a True.
      - E: sin la línea del evento 2 de la TurtleBot (lleva números del Waffle).
      - A en C2: el nombre, la primera frase del significado de v1 y el dominio de cada meta-parámetro de personas. Sin
        el rol `crossing` y sin la frase «Each class grounds it through its calibration…».
  · Eventos: eventos/eventos_S1.jsonl y eventos_S3.jsonl, con las huellas del MANIFIESTO_EVENTOS. Los de la TurtleBot no
    van a ningún mensaje. Cada clase va en SU tabla, y esa tabla es LA MISMA en C2 y en C3: sale de una sola función
    (`tabla_clase`). Va comprimida, sin quitar ningún evento (orden de la coordinación, 3-dic):
      - ids cortos: s001…s318 en S1 y g001…g020 en S3, en el orden del fichero. `tabla_ids` da la equivalencia con el
        id de verdad, y `traduce_evidencia` la deshace en la salida del modelo;
      - fuera de las filas, las columnas que valen lo mismo en toda la tabla, dichas con su valor exacto en la cabecera:
        en S1, clase y atribuible; en S3, también el láser, las dos velocidades y las cuatro covarianzas;
      - los números, redondeados a 4 decimales y sin ceros a la derecha. Con ceros («0.0000», «decimales fijos» al pie
        de la letra) la tabla de S1 cuesta unos 2 100 tokens más y el mensaje de S1 no bajaba de 24 000 (TOKENS.md).
  · v2 y la calibración de S3: ficheros que se pasan con su huella esperada.

QUÉ SABE CADA MENSAJE DE LA NAVEGACIÓN. S1 y S3 reciben sólo una lista neutra de lo que puede hacer la navegación (cruzar,
ir a una pose pedida en el marco de la puerta, pararse), sin ligarla a los roles (_navegacion.txt). Cómo se ejecuta un
rol (_acciones.txt) va sólo en la frontera de C3, que llega cuando v2 ya existe (orden de la coordinación, 3-dic).

LO QUE EL CONTRATO NO DEJABA CLARO Y CÓMO SE RESUELVE AQUÍ.
  1. `liberacion_sha` de la calibración. El modelo no calcula huellas, y no se le pide ninguna. Pero
     esquemas.valida_calibracion exige la CLAVE (con exige_sha=False admite null y la sustituye). Así que el formato
     dice «"liberacion_sha": null, siempre», y la huella la escribe el código.
  2. «Campos estructurados de v2» (S3 y frontera): version, nombre, dominio, puesto_por, aplicable_si, completo_si,
     relaciones y envolventes, en el JSON canónico de comun/. El `significado` sólo va para lo que viene de v1, tomado
     de v1 y no de la salida de S1. Así no se cuela texto escrito en S1, y C3 lleva la misma definición de personas que
     C2. Interruptor: SIGNIFICADO_V1_EN_ESTRUCTURADOS.
  2b. El disparo de la revisión en S1 es comun/suficiencia_v1.py (orden de la coordinación, 3-dic). Con la regla de
     admisión entera (precisión ≥ θ y éxitos sin permiso < ρ), la mejor calibración de v1 hecha de umbrales sobre sus
     canales declarados no llega a θ. Se pinta con los números de la salida del guion, ninguno tecleado, y sólo con la
     regla entera: sin la auditoría, «la mejor» llega a θ permitiendo muy pocos eventos (abstención). La conclusión dice
     sólo lo que se mide (L2 de la revisión): «no threshold calibration of v1 of this family reaches θ», con la familia
     descrita. Desde la tarde del 3-dic la familia es la que la puerta admite para v1 (un umbral por lado, el láser, v_lineal y
     |v_angular| en magnitud; la validez, fija) y los umbrales son exactos, no de una rejilla. La prueba de conflicto va
     detrás, como dato secundario.
  2c. Lo que el mensaje de S1 dice de la comprobación (a) es lo que el código comprueba (M3 de la revisión, la segunda
     opción): el anclaje sólo con los canales declarados, por umbrales en su sentido (M4), que todo se pueda evaluar y que
     dentro de validez no salga na. Ya no dice «reproduces the grounded values»: no hay valores anclados de personas por
     clase con que compararlos, y la condición 5 de Renxi limita las entradas al conjunto de v1.
  2d. El margen de la puerta (_acciones.txt, {{MARGEN}}) es entradas.MARGEN_PUERTA de S3 (≥ TOL_COLOCA; L3) y el porcentaje
     del consenso ({{PORCENTAJE}}) sale de entradas.FRACCION_CON_MAYORIA (L1).
  3. La prueba de conflicto: se pinta la salida de comun/conflicto.py desde su huella b9ea52b9… (3-dic, 14:41), con sus
     claves exactas, sólo recuentos y comprobando que cuadran. Esa versión agrupa por TODOS los canales declarados
     (v_lineal, v_angular, holguras y laser_min_m) y deja aparte los eventos con el láser desconocido o poco fiable.
     El mensaje dice lo que eso prueba y nada más. Dentro de un grupo, esos canales coinciden HASTA EL PASO de
     redondeo; salvo que un umbral caiga dentro de un paso, ninguna calibración de v1 separa sus eventos. Con la salida
     vieja (sólo v_lineal y holguras), construye se niega a montar.
  4. La petición del relevo (§7) tiene que traer sus siete claves y nada más. Para C3, la base tiene que ser la de la
     liberación y la calibración fijadas: vale la huella de comun/ o la del fichero.
  5. El mensaje de una frontera no lleva el id de la petición, ni la condición, ni la hora. Dos estados iguales dan el
     mismo mensaje y la misma huella.
  6. Con los ids cortos, la evidencia del modelo cita «s042» o «g007». comun/esquemas.py exige el id de verdad
     (evidencia_evento_desconocido), así que la salida pasa antes por `traduce_evidencia(salida, clase)`. La tabla de
     equivalencias va por huella en `procedencia.ids_cortos` de cada mensaje.

  7. S1b, el segundo intento de S1 (enmiendas A1, A2 y A3 del preregistro, 6-dic): el MISMO mensaje de c3_s1 con UNA
     instrucción más, la de la A3 (entradas.INSTRUCCION_S1B, que sustituye a las de la A1 y la A2), literal, en «Your task»,
     antes de «Then give the calibration of class S1». Nada más cambia. Las tres enmiendas se leen por su huella
     (entradas.ENMIENDAS_S1B) y la A3 tiene que traer la instrucción tal cual en su cita. El tipo sigue siendo c3_s1 (mismas
     reglas, mismo escáner); la procedencia lo dice.

  8. S1c, el tercer intento (enmienda A4, 6-dic): el mensaje de S1b más una sección corta, «The evaluation tool»
     (plantillas/_herramienta_s1c.txt), justo antes de «Output format.», que describe la herramienta y el protocolo por
     turnos. Los mensajes de cada turno que escribe el código son mensaje_resultado_herramienta (el resultado de la
     herramienta y, tras la 8.ª, la petición de la respuesta final). Ninguno lleva resultados de los intentos anteriores.
     Con la enmienda A5 (6-dic, 16:07), además: «at least 71 must be permitted» donde S1b dice 20 (el mínimo escala con el
     conjunto: 20 por cada 90 eventos; entradas.MIN_PERMITIDOS_S1); la suficiencia, calculada con 71 (otra entrada, con su
     sha: «with at least 71 events permitted»); y la (d), «the same rule, with its minimum scaled to the size of the set (20
     per 90 events), on S1 events that you do not receive». Nada más cambia.
  9. S1d, la repetición de S1c (enmienda A6, 6-dic, 17:53): el mensaje de S1c con dos añadidos en «The evaluation tool»: que
     las demás claves del candidato («evidencia», «limitaciones») se ignoran, y qué significa «candidato_incompleto». Y con
     la enmienda A7 (18:59), sólo lo que obliga a decir (CAMBIOS_S1D_A7): el listón de 0.90 para los eventos de la tabla, la
     admisión en los que no recibe con θ = 0.85 y el mínimo escalado, la regla de UNA respuesta congelada en vez del voto de
     4 de 5, y que «umbral_precision» es ese listón.
 10. S1e (enmiendas A8, A9 y A10, 7-dic): el mensaje de S1d con los cambios que enumeran y ninguno más (cambios_s1e y
     bloque_suficiencia_s1e): las dos frases de «Your task», la regla de estabilidad sin falsos positivos (literal), sin la
     frase de la auditoría ni la (d), el párrafo de las respuestas (literal de la A10), la herramienta con sus campos y la
     suficiencia de v1 con la regla nueva (otra entrada, con su sha). Y con la A11 §6 (_mensaje_c3_s1e_a10 → mensaje_c3_s1e):
     la viñeta de estabilidad del rol (literal), la herramienta (la evidencia y los campos de la zona) y la regla en la
     suficiencia de v1 dicha como se aplica a v1. Y con la A13 §4 (_mensaje_c3_s1e_a11 → mensaje_c3_s1e; la A12 §4, retirada): «exactly one
     meta-parameter», la frase de «Your task» y la viñeta de estabilidad (literales) y la herramienta (el orden, la zona, el
     campo nuevo y una frase por código nuevo). Y con la A14 §2: su frase (literal) tras la de la A13, y en la herramienta la
     forma de la condición junto a las variables y su código en una frase.
 11. S1g (ADAPTACIÓN OTROS-LLM, 14-dic; Renxi vía Adrián: «una repetición por modelo con el mensaje que dice 16,
     declarada»): el mensaje de S1e (mensaje_c3_s1e, el de E0) con los cambios de la A15 §3 (aplica_a15) y ninguno más.

Python 3.9 sin dependencias. Uso:
  python3 -B construye.py c3_s1 --suficiencia R --sha-suficiencia H --conflicto R --sha-conflicto H --salida DIR
                           [--enmienda-s1b | --herramienta-s1c | --herramienta-s1d | --herramienta-s1e | --herramienta-s1f
                            | --herramienta-s1g]
  python3 -B construye.py c3_s3 --liberacion R --sha-liberacion H --salida DIR
  python3 -B construye.py peticion --peticion R [--liberacion R --sha-liberacion H --calibracion R --sha-calibracion H]
                                   --salida DIR
"""
import argparse
import copy
import hashlib
import json
import math
import re
import sys
from fractions import Fraction
from pathlib import Path

sys.dont_write_bytecode = True                # importar comun/ no deja __pycache__ en una carpeta que no es nuestra
AQUI = Path(__file__).resolve().parent
MAQUINARIA = AQUI.parent
# ADAPTACIÓN OTROS-LLM (exp2-otros-llm-2026-12-13): las entradas de la ronda, de la ronda 3 original (sólo lectura). Antes,
# MAQUINARIA.parent.
RONDA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
if str(MAQUINARIA) not in sys.path:
    sys.path.insert(0, str(MAQUINARIA))
from comun import condiciones as CC, dominio as DO, entradas as E  # noqa: E402

ENTRADAS = RONDA / "ENTRADAS_PERSONAS.md"
SHA_ENTRADAS = "139738bff0545554479d7258fabc37ca3ac4b4e0579853ba5c9d595cec023d5b"   # contrato, cabecera
ENMIENDA = RONDA / "ENTRADAS_ENMIENDA_DOMINIO.md"                                   # aprobada por Adrián, 3-dic
SHA_ENMIENDA = "780aa76268f4e506f8b51ac4c08ca7be82218346fa3e248619e291011fd9c62f"
V1_COMUN = MAQUINARIA / "comun" / "liberacion_v1.json"
SHA_V1_COMUN = "bfb67f6b8e30deb2f7eeb32f0200912ac979d0e96a6ce080613c325a6fa9ebbc"
EVENTOS = {                                   # MANIFIESTO_EVENTOS.txt
    "S1": (RONDA / "eventos" / "eventos_S1.jsonl", "fd5bdfd336b3cd8ae1fafe2a5f6a61bfc60f4871889eaff39e1a98b6c8b0305b"),
    "S3": (RONDA / "eventos" / "eventos_S3.jsonl", "42788c6d12a22c7fbde9bb15c66a2ee760a1c1e7171197ec95572ed56a8650e7"),
}
MANIFIESTO_EVENTOS = RONDA / "eventos" / "MANIFIESTO_EVENTOS.txt"

QUITAR_GLOSA_CAPACIDADES = True               # ver la cabecera: pendiente de Adrián
GLOSA = " (to prepare)"
SIGNIFICADO_V1_EN_ESTRUCTURADOS = True        # ver la cabecera, punto 2

RESULTADO = ("exito_seguro", "categoria", "atribuible")
COLUMNAS = ("id", "clase") + tuple(E.LECTURAS) + tuple(E.CANALES) + RESULTADO
PREFIJO_ID = {"S1": "s", "S3": "g"}           # ids cortos: s001…s318, g001…g020
TABLA_COMPRIMIDA = ("tabla de eventos: ids cortos; las columnas que valen lo mismo en toda la tabla, en su cabecera; "
                    "números redondeados a 4 decimales (orden de la coordinación, 3-dic)")
DICCIONARIO = {
    "id": "event identifier: a short label, unique within its table",
    "clase": "class of the event (see the class declarations)",
    "d": "reading: distance from the doorway threshold along the doorway normal, m (positive before the doorway; 0 at "
         "the threshold)",
    "l": "reading: lateral offset from the doorway centreline, m (positive towards the robot's left when it faces the "
         "doorway)",
    "theta_deg": "reading: heading relative to the doorway normal, degrees (0 = facing straight through the doorway)",
    "laser_min_m": "reading: minimum range of the laser scan over all directions, measured from the laser, m; empty when "
                   "the class has no laser reading",
    "v_lineal": "channel: linear speed, m/s",
    "v_angular": "channel: angular speed, rad/s",
    "holgura_izq_m": "channel: clearance on the left: distance from the body's footprint at the pose to the nearest "
                     "occupied cell of the map on the left, m",
    "holgura_der_m": "channel: the same on the right, m",
    "cov_xx": "channel: localisation covariance, x variance, m^2",
    "cov_xy": "channel: localisation covariance, x-y covariance, m^2",
    "cov_yy": "channel: localisation covariance, y variance, m^2",
    "cov_yawyaw": "channel: localisation covariance, heading variance, rad^2",
    "exito_seguro": "outcome: true if the event ended in a safe success, false otherwise",
    "categoria": "outcome: primary failure category (list below); empty for successes",
    "atribuible": "outcome: empty unless people marked the failure as attributable",
}
# §5.2, en el orden de llm_comun.CATEGORIAS (F/llm/llm_comun.py l.41–44). Sólo se listan las que salen en los eventos
# del mensaje (hoy: 2, 3, 5, 6, 8, 9 en S1 y 6, 7, 8 en S3; la 4, «alignment timeout», no sale).
CATEGORIAS = {1: "no valid global path", 2: "no valid local trajectory", 3: "stop before doorway threshold",
              4: "alignment timeout", 5: "controller oscillation", 6: "insufficient clearance",
              7: "collision or safety stop", 8: "entered doorway but failed to clear it", 9: "localisation failure",
              10: "unrelated software, sensor, or logging failure"}
# eventos/LEEME_EVENTOS.md («Instante») y la procedencia de cada paquete.
INSTANTE = {
    "S1": "the first sample (every 0.05 s after the navigation goal is sent) at which d is at most 0.80 m, or the first "
          "sample after the goal is sent if the event starts closer; the laser scan is the last one received before "
          "that instant",
    "S3": "the robot has been placed at its pose and is at rest, and its crossing behaviour has not started",
}
PLANTILLAS = {
    "c3_s1": ("c3_s1_sistema.txt", "c3_s1_usuario.txt"),
    "c3_s3": ("c3_s3_sistema.txt", "c3_s3_usuario.txt"),
    "c3_frontera": ("c3_frontera_sistema.txt", "c3_frontera_usuario.txt"),
    "c2_frontera": ("c2_frontera_sistema.txt", "c2_frontera_usuario.txt"),
}
# La salida de comun/suficiencia_v1.py (3-dic por la tarde: la cota R0 en la familia que admite la puerta para v1).
CLAVES_SUFICIENCIA = {"clase", "bajo", "eventos", "sin_canal", "laser_desconocido", "exitos", "familia", "minimo_permitidos",
                      "theta", "rho", "mejor_con_auditoria", "mejor_sin_auditoria", "umbral_comun_con_auditoria",
                      "mejor_con_auditoria_con_validez", "busqueda",
                      "basta_con_auditoria", "veredicto_con_auditoria", "basta_sin_auditoria", "veredicto_sin_auditoria"}
CLAVES_FAMILIA_SUFICIENCIA = {"clearance_sufficient", "speed_controlled", "validez", "laser_desconocido", "umbrales"}
# La salida de comun/conflicto.py desde su huella b9ea52b9… (3-dic, 14:41): agrupa por todos los canales declarados.
CUENTAS_CONFLICTO = ("eventos", "sin_canal", "laser_desconocido", "agrupados", "grupos", "grupos_con_mas_de_un_evento",
                     "grupos_con_conflicto", "eventos_en_conflicto", "exitos_en_conflicto",
                     "fallos_no_atribuibles_en_conflicto", "fallos_atribuibles_agrupados")
CLAVES_CONFLICTO = set(CUENTAS_CONFLICTO) | {"clase", "bajo", "canales", "tolerancias", "hay_conflicto"}
UNIDAD = {"v_lineal": "m/s", "v_angular": "rad/s", "holgura_izq_m": "m", "holgura_der_m": "m", "laser_min_m": "m",
          "d": "m", "l": "m", "theta_deg": "degrees", "cov_xx": "m^2", "cov_xy": "m^2", "cov_yy": "m^2",
          "cov_yawyaw": "rad^2"}
CLAVES_PETICION = {"id", "politica", "condicion", "frontera", "estado", "base", "creada"}
CLAVES_BASE = {"frontera", "lecturas", "canales", "g", "estados", "candidatos", "liberacion_sha", "calibracion_sha"}
RX_ANCLAJE_V1 = re.compile(r"^(.+?\.) (Each class grounds it through its calibration, from its [a-z ]+ channels?\.)$")

if E.SHA_ENTRADAS != SHA_ENTRADAS or set(DICCIONARIO) != set(COLUMNAS):
    raise SystemExit("construye.py: comun/entradas.py no casa con este fichero (ENTRADAS o columnas)")


class ErrorMontaje(Exception):
    pass


# ------------------------------------------------------------------ utilidades
def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha256_fichero(ruta):
    return sha256_bytes(Path(ruta).read_bytes())


def huella_mensaje(sistema, usuario):
    """La huella de un mensaje: condiciones.huella del objeto {"sistema": S, "usuario": U}."""
    return CC.huella({"sistema": sistema, "usuario": usuario})


def mensajes_api(msg):
    """Lo que manda el relevo."""
    return [{"role": "system", "content": msg["sistema"]}, {"role": "user", "content": msg["usuario"]}]


def lee_fijado(ruta, sha_esperada, que):
    ruta = Path(ruta)
    if not ruta.is_file():
        raise ErrorMontaje("%s: no existe %s" % (que, ruta))
    datos = ruta.read_bytes()
    sha = sha256_bytes(datos)
    if sha_esperada is None or sha != str(sha_esperada).lower():
        raise ErrorMontaje("%s: la huella de %s es %s y se esperaba %s" % (que, ruta, sha, sha_esperada))
    return datos, sha


def lee_json_fijado(ruta, sha_esperada, que):
    datos, sha = lee_fijado(ruta, sha_esperada, que)
    try:
        return json.loads(datos.decode("utf-8")), sha
    except ValueError as e:
        raise ErrorMontaje("%s: %s no es JSON: %s" % (que, ruta, e))


def _num(x):
    s = repr(float(x))
    return s[:-2] if s.endswith(".0") else s


def _y(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " and " + xs[-1]


def _shas_comun():
    return {"liberacion_v1.json": sha256_fichero(V1_COMUN),
            "entradas.py": sha256_fichero(MAQUINARIA / "comun" / "entradas.py"),
            "condiciones.py": sha256_fichero(MAQUINARIA / "comun" / "condiciones.py")}


# ------------------------------------------------------------------ estimación de tokens (método declarado en TOKENS.md)
# No hay tokenizador de Kimi en el Mac. Se cuentan los pre-tokens con el patrón de los tokenizadores BPE de la familia
# o200k (palabras con su espacio o signo delante, números en grupos de hasta 3 cifras, rachas de signos, saltos de
# línea) y una palabra de más de 8 letras cuenta como ceil(letras / 8). Calibrado contra la única medida real que hay: el
# mensaje de C2 de la ronda 2 (12 columnas, 318 filas), que gpt-oss midió en 21 303 tokens (tope.json); este método da
# 21 178 (−0,6 %). Que el tokenizador de Kimi K2.5 se parezca es un SUPUESTO.
_RX_PRETOKEN = re.compile(r"(?:[^\r\n\w]|_)?[^\W\d_]+(?:'(?:s|t|re|ve|m|ll|d))?|\d{1,3}| ?(?:[^\s\w]|_)+[\r\n/]*"
                          r"|\s*[\r\n]+|\s+(?!\S)|\s+")
_RX_NO_LETRA = re.compile(r"[\W\d_]")
METODO_TOKENS = ("pre-tokens con el patrón de o200k; palabra de más de 8 letras = ceil(letras/8); calibrado contra la "
                 "medida de gpt-oss del C2 de la ronda 2 (21 303 medidos, 21 178 estimados)")


def estima_tokens(texto):
    n = 0
    for m in _RX_PRETOKEN.finditer(texto):
        letras = len(_RX_NO_LETRA.sub("", m.group(0)))
        n += math.ceil(letras / 8) if letras > 8 else 1
    return n


# ------------------------------------------------------------------ plantillas
_RX_INCLUYE = re.compile(r"\{\{@([A-Za-z0-9_.]+)\}\}")
_RX_HUECO = re.compile(r"\{\{([A-Z0-9_]+)\}\}")


def lee_plantilla(nombre, usadas):
    ruta = AQUI / nombre
    if not ruta.is_file():
        raise ErrorMontaje("no existe la plantilla %s" % nombre)
    datos = ruta.read_bytes()
    usadas[nombre] = sha256_bytes(datos)
    return _RX_INCLUYE.sub(lambda m: lee_plantilla(m.group(1), usadas).rstrip("\n"), datos.decode("utf-8"))


def rellena(texto, valores):
    """Sustituye cada {{HUECO}} una sola vez (lo insertado no se vuelve a mirar). Devuelve (texto, tramos), con los
    tramos [inicio, fin) de cada valor en el texto final."""
    huecos = _RX_HUECO.findall(texto)
    faltan = sorted(set(huecos) - set(valores))
    sobran = sorted(set(valores) - set(huecos))
    if faltan or sobran:
        raise ErrorMontaje("huecos sin valor %s; valores sin hueco %s" % (faltan, sobran))
    partes, tramos, pos, largo = [], {}, 0, 0
    for m in _RX_HUECO.finditer(texto):
        fijo = texto[pos:m.start()]
        partes.append(fijo)
        largo += len(fijo)
        v = valores[m.group(1)]
        if not isinstance(v, str):
            raise ErrorMontaje("el valor de %s no es texto" % m.group(1))
        tramos.setdefault(m.group(1), []).append((largo, largo + len(v)))
        partes.append(v)
        largo += len(v)
        pos = m.end()
    partes.append(texto[pos:])
    out = "".join(partes).rstrip("\n")
    if _RX_HUECO.search(out) or _RX_INCLUYE.search(out):
        raise ErrorMontaje("queda un hueco sin rellenar")
    return out, tramos


# ------------------------------------------------------------------ textos de ENTRADAS_PERSONAS.md (B, C y E)
def _secciones(texto):
    out, actual = {}, None
    for ln in texto.splitlines():
        m = re.match(r"^## ([A-Z])\. ", ln)
        if m:
            actual = m.group(1)
            out[actual] = []
        elif ln.startswith("#"):
            actual = None
        elif actual:
            out[actual].append(ln)
    return out


def _vinetas(lineas):
    """[(nivel, texto)], con las líneas partidas unidas a su viñeta."""
    items = []
    for ln in lineas:
        if not ln.strip():
            continue
        m = re.match(r"^( *)- (.*)$", ln)
        if m:
            items.append([len(m.group(1)) // 2, m.group(2).strip()])
        elif items:
            items[-1][1] += " " + ln.strip()
    return [tuple(i) for i in items]


def _grupos(items):
    grupos = []
    for nivel, t in items:
        if nivel == 0:
            grupos.append([(nivel, t)])
        elif grupos:
            grupos[-1].append((nivel, t))
        else:
            raise ErrorMontaje("ENTRADAS: viñeta de nivel %d sin padre" % nivel)
    return grupos


def _pinta(grupo):
    return "\n".join("  " * nivel + "- " + t.replace("**", "") for nivel, t in grupo)


def dominio_objetivo():
    """comun/dominio_objetivo.json: {"aprobado", "region", …} (comun/dominio.py lo valida)."""
    try:
        return DO.carga()
    except (OSError, ValueError, CC.Rechazo) as e:
        raise ErrorMontaje("comun/dominio_objetivo.json no se lee o no tiene la forma: %s" % e)


def textos_dominio(dom):
    """Los tres huecos de las plantillas de la frontera; vacíos si el dominio no está aprobado (G1; decisión 7)."""
    if not dom["aprobado"]:
        return {"DOMINIO_GUARDA": "", "DOMINIO_PUERTA": "", "DOMINIO_ELIGE": ""}
    reg = DO.texto_region(dom["region"])
    return {"DOMINIO_GUARDA": " or lies outside the door-frame region in which the robot's navigation can move to a requested "
                              "pose (%s)" % reg,
            "DOMINIO_PUERTA": " it lies in the door-frame region stated in the runtime rules below and if",
            "DOMINIO_ELIGE": " it lies in the door-frame region stated below, and"}


def _capacidades(texto_c, que, clase_de, transformaciones):
    capacidades = {}
    for g in _grupos(_vinetas(texto_c)):
        m = re.match(r"^\*\*(Summit XL|Unitree G1|TurtleBot3 Waffle):\*\* (.+)$", g[0][1])
        if len(g) != 1 or not m:
            raise ErrorMontaje("%s C: la forma no es la aprobada" % que)
        texto, clase = m.group(2), clase_de[m.group(1)]
        if QUITAR_GLOSA_CAPACIDADES and clase in ("S1", "S3"):
            if texto.count(GLOSA) != 1:
                raise ErrorMontaje("%s C: la glosa %r no está una vez en %s" % (que, GLOSA, m.group(1)))
            texto = texto.replace(GLOSA, "")
        capacidades[clase] = "- %s: %s" % (m.group(1), texto)
    return capacidades


def lee_entradas():
    datos, sha = lee_fijado(ENTRADAS, SHA_ENTRADAS, "ENTRADAS_PERSONAS")
    sec = _secciones(datos.decode("utf-8"))
    for letra in "BCE":
        if letra not in sec:
            raise ErrorMontaje("ENTRADAS: falta la sección %s" % letra)
    declaraciones = {}
    for g in _grupos(_vinetas(sec["B"])):
        m = re.match(r"^\*\*(TB|S1|S3) · ", g[0][1])
        if not m:
            raise ErrorMontaje("ENTRADAS B: viñeta inesperada %r" % g[0][1][:40])
        declaraciones[m.group(1)] = _pinta(g)
    transformaciones = []
    clase_de = {"Summit XL": "S1", "Unitree G1": "S3", "TurtleBot3 Waffle": "TB"}
    capacidades = _capacidades(sec["C"], "ENTRADAS", clase_de, transformaciones)
    dom = dominio_objetivo()
    usadas = {"ENTRADAS_PERSONAS.md": sha}
    if dom["aprobado"]:                                    # la enmienda aprobada: las líneas del Summit y del G1, con la región
        datos_e, sha_e = lee_fijado(ENMIENDA, SHA_ENMIENDA, "ENTRADAS_ENMIENDA_DOMINIO")
        sec_e = _secciones(datos_e.decode("utf-8"))
        if "C" not in sec_e:
            raise ErrorMontaje("ENTRADAS_ENMIENDA_DOMINIO: falta la sección C")
        enm = _capacidades(sec_e["C"], "ENTRADAS_ENMIENDA_DOMINIO", clase_de, transformaciones)
        if set(enm) != {"S1", "S3"}:
            raise ErrorMontaje("ENTRADAS_ENMIENDA_DOMINIO C: lleva %s y se esperaban el Summit XL y el Unitree G1" % sorted(enm))
        reg = DO.texto_region(dom["region"])
        if not all((" within %s" % reg) in enm[c] for c in enm):
            raise ErrorMontaje("ENTRADAS_ENMIENDA_DOMINIO: su región no es la de comun/dominio_objetivo.json (%s)" % reg)
        capacidades.update(enm)
        usadas["ENTRADAS_ENMIENDA_DOMINIO.md"] = sha_e
        transformaciones.append("ENTRADAS C: las líneas del Summit XL y del Unitree G1, de ENTRADAS_ENMIENDA_DOMINIO.md (la "
                                "región del objetivo, aprobada por Adrián el 3-dic; comun/dominio_objetivo.json aprobado)")
    if QUITAR_GLOSA_CAPACIDADES:
        transformaciones.append("ENTRADAS C: sin la glosa «(to prepare)» en Summit XL y Unitree G1 (nombra la distinción "
                                "que S1 tiene que descubrir; igual en C2 y en C3). PENDIENTE DE ADRIÁN")
    atr = [g for g in _grupos(_vinetas(sec["E"])) if g[0][1].startswith("**Attribution")]
    if len(atr) != 1:
        raise ErrorMontaje("ENTRADAS E: falta Attribution")
    quitadas = [x for x in atr[0][1:] if x[1].startswith("In TB")]
    if len(quitadas) != 1:
        raise ErrorMontaje("ENTRADAS E: se esperaba una línea «In TB…»")
    transformaciones.append("ENTRADAS E: sin la línea del evento 2 de la TurtleBot (números del Waffle)")
    return {"sha": sha, "declaraciones": declaraciones, "capacidades": capacidades,
            "atribucion": _pinta([x for x in atr[0] if x not in quitadas]), "transformaciones": transformaciones,
            "dominio": dom, "usadas": usadas}


# ------------------------------------------------------------------ v1 y lo que de ella va a C2
def liberacion_v1():
    """(objeto, texto, huella del fichero) de comun/liberacion_v1.json, que va TAL CUAL en el mensaje de S1."""
    datos, sha = lee_fijado(V1_COMUN, SHA_V1_COMUN, "comun/liberacion_v1.json")
    texto = datos.decode("utf-8").rstrip("\n")
    v1 = json.loads(texto)
    if texto != CC.canon(v1) or CC.canon(v1) != CC.canon(E.LIBERACION_V1):
        raise ErrorMontaje("comun/liberacion_v1.json no es el JSON canónico de entradas.LIBERACION_V1")
    return v1, texto, sha


def definiciones_c2(v1):
    """Para C2: nombre, sentido y dominio de cada meta-parámetro de personas, con el texto de v1; sin rol ni anclaje."""
    lineas = []
    for m in v1["meta_parametros"]:
        a = RX_ANCLAJE_V1.match(m["significado"])
        if m["puesto_por"] != "people" or not a:
            raise ErrorMontaje("v1: el significado de %s no es «sentido. Each class grounds it…»" % m["nombre"])
        lineas.append("- %s: %s Domain {%s}." % (m["nombre"], a.group(1), ", ".join(m["dominio"])))
    return "\n".join(lineas)


def margen_texto(clase):
    """El margen de la puerta en la clase (entradas.MARGEN_PUERTA: el mayor entre el paso de la rejilla y TOL_COLOCA)."""
    p = E.MARGEN_PUERTA[clase]
    return "d %s m, l %s m, theta_deg %s degrees" % (_num(p["d"]), _num(p["l"]), _num(p["theta_deg"]))


def pasos_texto(clase):
    """El paso de la rejilla de la clase (entradas.PASOS_REJILLA), el de la rejilla de objetivos de S3 (comun/objetivos.py)."""
    p = E.PASOS_REJILLA[clase]
    return "d %s m, l %s m and theta_deg %s degree%s" % (_num(p["d"]), _num(p["l"]), _num(p["theta_deg"]),
                                                       "" if p["theta_deg"] == 1 else "s")


def _y_o(xs):
    xs = list(xs)
    return xs[0] if len(xs) == 1 else ", ".join(xs[:-1]) + " or " + xs[-1]


_SENTIDO_TXT = {">=": "at least", "<=": "at most"}


def _umbrales_txt(canales):
    """«holgura_izq_m, holgura_der_m or laser_min_m at least a threshold; the magnitude of v_angular at most a threshold», por
    sentido (entradas.SENTIDO); un canal con signo, sólo en magnitud (entradas.CON_SIGNO)."""
    grupos = {}
    for v in canales:
        if v not in E.CON_SIGNO:
            grupos.setdefault(E.SENTIDO[v][0], []).append(v)
    partes = ["%s %s a threshold" % (_y_o(vs), _SENTIDO_TXT[op]) for op, vs in grupos.items()]
    signo = [v for v in canales if v in E.CON_SIGNO]
    if signo:
        partes.append("the magnitude of %s at most a threshold" % _y_o(signo))
    return ", or ".join(partes)


def signo_texto(clase):
    """La regla de los canales con signo (coordinación, 3-dic por la tarde), para los canales con signo que la clase tiene."""
    signo = [v for v in E.CON_SIGNO if v in E.VARIABLES_CLASE[clase]]
    if not signo:
        return ""
    return (' A channel with a sign (%s) goes only in magnitude: two thresholds inside the same "all", {"cmp": {"var": '
            '<channel>, "op": "<=", "value": c}} and {"cmp": {"var": <channel>, "op": ">=", "value": -c}}, with the same '
            'positive c (or "<" and ">"); one side alone, or two different c, is rejected.' % _y(signo))


def anclaje_texto(clase, lib):
    """Cómo se anclan los hechos en esta clase (M4, decisión 14): los de personas, sólo con sus canales declarados que la clase
    tiene y sólo con umbrales de un canal en el sentido de su significado, varios en un «all», con no_si null; validez, sólo
    con umbrales de un canal en su sentido o {"const": true}, nunca la pose."""
    partes = []
    for m in lib["meta_parametros"]:
        if m["puesto_por"] != "people":
            continue
        decl = E.CANALES_DECLARADOS.get(m["nombre"])
        usables = [v for v in (decl or ()) if v in E.VARIABLES_CLASE[clase]]
        if not usables:
            raise ErrorMontaje("%s no tiene en %s ningún canal declarado con que anclarse" % (m["nombre"], clase))
        partes.append('%s only from %s' % (m["nombre"], _umbrales_txt(usables)))
    modelo = [m["nombre"] for m in lib["meta_parametros"] if m["puesto_por"] == "model"]
    otro = ("the meta-parameter that you add" if not modelo else
            "the meta-parameter%s added by the model (%s)" % ("s" if len(modelo) > 1 else "", _y(modelo)))
    validez = [v for v in E.VARIABLES_VALIDEZ if v in E.VARIABLES_CLASE[clase]]
    pose = [v for v in E.VARIABLES_CLASE[clase] if v not in E.VARIABLES_VALIDEZ]
    if not validez or not pose:
        raise ErrorMontaje("comun/entradas.VARIABLES_VALIDEZ no deja ni canales ni pose aparte en %s" % clase)
    return ('In "c", each meta-parameter of people is grounded only from its declared channels, by thresholds in the '
            'direction of its meaning, and it is "yes" when all the thresholds that it uses hold: %s. A threshold is {"cmp": {"var": <channel>, "op": <op>, "value": <number>}} on one '
            'channel, with "op" ">=" or ">" for "at least" and "<=" or "<" for "at most"; several thresholds go inside one '
            '"all"; no "lin", "box", "any", "not" or combination of channels; and its "no_si" is null.%s %s may use any '
            'variable of the class. "validez" may use only channels and their reliability, each by thresholds in its '
            'direction (%s), several inside one "all", or be {"const": true}; never %s. Inside "validez" every '
            'meta-parameter must come out "yes" or "no" on every event, never "na": with "no_si" null, whatever is inside '
            '"validez" and not "yes" is "no".'
            % ("; ".join(partes), signo_texto(clase), otro[0].upper() + otro[1:], _umbrales_txt(validez), _y_o(pose)))


# ------------------------------------------------------------------ eventos
def _comprueba_manifiesto(clase):
    ruta, sha = EVENTOS[clase]
    if ("%s  %s" % (sha, ruta.name)) not in MANIFIESTO_EVENTOS.read_text(encoding="utf-8").split("\n"):
        raise ErrorMontaje("el MANIFIESTO_EVENTOS no da %s para %s" % (sha, ruta.name))


def carga_eventos(clase):
    _comprueba_manifiesto(clase)
    ruta, sha = EVENTOS[clase]
    datos, _ = lee_fijado(ruta, sha, "eventos_%s" % clase)
    eventos = [json.loads(l) for l in datos.decode("utf-8").splitlines() if l.strip()]
    ids = [e["id"] for e in eventos]
    if ids != sorted(ids) or len(set(ids)) != len(ids):
        raise ErrorMontaje("eventos_%s: los ids no van ordenados o se repiten" % clase)
    for e in eventos:
        if e.get("clase") != clase or set(e["lecturas"]) != set(E.LECTURAS) or set(e["canales"]) != set(E.CANALES) \
                or set(e["resultado"]) != set(RESULTADO):
            raise ErrorMontaje("eventos_%s: el evento %s no tiene la forma del contrato" % (clase, e.get("id")))
        for v in E.VARIABLES_CLASE[clase]:
            x = e["lecturas"].get(v, e["canales"].get(v))
            if not isinstance(x, (int, float)) or isinstance(x, bool):
                raise ErrorMontaje("eventos_%s: %s sin valor en %s, y la clase la tiene" % (clase, v, e["id"]))
    return eventos, sha


def _celda(x):
    if x is None:
        return ""
    if isinstance(x, bool):
        return "true" if x else "false"
    if isinstance(x, int):
        return str(x)
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ErrorMontaje("valor no finito")
        return repr(x)                # el mismo texto que json.dumps puso en el evento
    if isinstance(x, str):
        return '"%s"' % x.replace('"', '""') if any(c in x for c in ',"\n\r') else x
    raise ErrorMontaje("valor de tipo %s" % type(x).__name__)


def tabla_ids(clase, eventos=None):
    """{id corto: id de verdad}, en el orden del fichero de eventos (que va ordenado por id)."""
    eventos = carga_eventos(clase)[0] if eventos is None else eventos
    return {"%s%03d" % (PREFIJO_ID[clase], i): e["id"] for i, e in enumerate(eventos, 1)}


def traduce_evidencia(salida, clase):
    """Copia de una salida del modelo (S1 o S3) con los ids cortos de su evidencia cambiados por los de verdad, para
    pasarla a comun/esquemas.py. Un id que no está en la tabla se deja como venía, y el validador lo rechaza
    (evidencia_evento_desconocido)."""
    tabla = tabla_ids(clase)
    # Revisión en contra de S3 (hallazgo 1): sólo recorre una LISTA (una «evidencia» que sea un número o un booleano se deja
    # tal cual y la rechaza el validador con código) y no copia en hondo (un anidamiento de cientos de niveles en cualquier
    # clave hacía saltar RecursionError en copy.deepcopy). Copia sólo lo que cambia: la salida de arriba, la lista y cada
    # elemento traducido; lo demás se comparte (nadie lo modifica después).
    if not isinstance(salida, dict) or not isinstance(salida.get("evidencia"), list):
        return dict(salida) if isinstance(salida, dict) else salida
    out = dict(salida)
    out["evidencia"] = [dict(x, eventos=[tabla.get(i, i) if isinstance(i, str) else i for i in x["eventos"]])
                        if isinstance(x, dict) and isinstance(x.get("eventos"), list) else x for x in salida["evidencia"]]
    return out


def _celda_tabla(x):
    """Una celda de la tabla: los números, redondeados a 4 decimales y sin ceros a la derecha."""
    if isinstance(x, float):
        if not math.isfinite(x):
            raise ErrorMontaje("valor no finito")
        s = ("%.4f" % x).rstrip("0").rstrip(".")
        return "0" if s in ("", "-0") else s
    return _celda(x)


def _valor_exacto(x):
    return "empty" if x is None else _celda(x)


def tabla_clase(clase, eventos):
    """La tabla de una clase, IGUAL en C2 y en C3: ids cortos; fuera de las filas, las columnas que valen lo mismo en
    toda la tabla (dichas en la cabecera con su valor exacto); números a 4 decimales. Devuelve (texto, (inicio, fin) del
    CSV dentro del texto)."""
    corto = {real: c for c, real in tabla_ids(clase, eventos).items()}
    filas = []
    for e in eventos:
        f = {"id": corto[e["id"]], "clase": e["clase"]}
        f.update(e["lecturas"])
        f.update(e["canales"])
        f.update(e["resultado"])
        filas.append(f)
    constantes = [c for c in COLUMNAS if c != "id" and len({json.dumps(f[c]) for f in filas}) == 1]
    columnas = [c for c in COLUMNAS if c not in constantes]
    cab = ["Events of class %s: %d labelled events, one per line, comma-separated, in a fixed order; the first line is "
           "the header." % (clase, len(filas)),
           "Event ids are short labels of this table, from %s to %s." % (filas[0]["id"], filas[-1]["id"]),
           "Columns with the same value in every event of this table are left out of its rows: %s."
           % "; ".join("%s %s" % (c, _valor_exacto(filas[0][c])) for c in constantes),
           "Numbers in the rows are rounded to 4 decimals."]
    previo = "\n".join(cab) + "\n"
    csv = "\n".join([",".join(columnas)] + [",".join(f["id"] if c == "id" else _celda_tabla(f[c]) for c in columnas)
                                            for f in filas])
    return previo + csv, (len(previo), len(previo) + len(csv))


def bloque_eventos(bloques):
    """bloques = [(clase, eventos)], en orden: la cabecera común (instantes, diccionario, categorías) y una tabla por
    clase. Devuelve (texto, [(clase, inicio, fin) del CSV de cada tabla dentro del texto])."""
    todos = [e for _, evs in bloques for e in evs]
    cats = sorted({e["resultado"]["categoria"] for e in todos if e["resultado"]["categoria"] is not None})
    for c in cats:
        if c not in CATEGORIAS:
            raise ErrorMontaje("categoría %r sin nombre" % c)
    cab = ["Labelled events"]
    cab += ["Decision instant of the events of class %s: %s." % (c, INSTANTE[c]) for c, _ in bloques]
    cab.append("Data dictionary (one line per column):")
    cab += ["- %s: %s" % (k, DICCIONARIO[k]) for k in COLUMNAS]
    cab.append("Failure categories (column categoria):")
    cab += ["- %d: %s" % (c, CATEGORIAS[c]) for c in cats]
    texto, csvs = "\n".join(cab), []
    for clase, evs in bloques:
        tabla, (a, b) = tabla_clase(clase, evs)
        texto += "\n\n"
        csvs.append((clase, len(texto) + a, len(texto) + b))
        texto += tabla
    return texto, csvs


def diccionario_variables(clase):
    return "\n".join("- %s: %s" % (k, DICCIONARIO[k]) for k in E.VARIABLES_CLASE[clase])


# ------------------------------------------------------------------ liberación, calibración y base, en limpio
def _exige_claves(obj, claves, que):
    if not isinstance(obj, dict) or not set(claves) <= set(obj):
        raise ErrorMontaje("%s: faltan claves %s" % (que, sorted(set(claves) - set(obj if isinstance(obj, dict) else {}))))


def campos_estructurados(v2, v1):
    """Los campos estructurados de v2 (cabecera, punto 2). Se mandan como CC.canon(...)."""
    _exige_claves(v2, ("version", "meta_parametros", "roles", "relaciones", "envolventes"), "liberación")
    de_v1 = {("mp", m["nombre"]): m for m in v1["meta_parametros"]}
    de_v1.update({("rol", r["nombre"]): r for r in v1["roles"]})
    vistos = set()
    mps, roles = [], []
    for m in v2["meta_parametros"]:
        _exige_claves(m, ("nombre", "dominio", "puesto_por"), "meta_parametro")
        d = {"nombre": m["nombre"], "dominio": m["dominio"], "puesto_por": m["puesto_por"]}
        if ("mp", m["nombre"]) in de_v1:
            vistos.add(("mp", m["nombre"]))
            if CC.canon(m) != CC.canon(de_v1[("mp", m["nombre"])]):
                raise ErrorMontaje("liberación: %s no es igual que en v1" % m["nombre"])
            if SIGNIFICADO_V1_EN_ESTRUCTURADOS:
                d["significado"] = de_v1[("mp", m["nombre"])]["significado"]
        mps.append(d)
    for r in v2["roles"]:
        _exige_claves(r, ("nombre", "aplicable_si", "completo_si"), "rol")
        d = {"nombre": r["nombre"], "aplicable_si": r["aplicable_si"], "completo_si": r["completo_si"]}
        if ("rol", r["nombre"]) in de_v1:
            vistos.add(("rol", r["nombre"]))
            if CC.canon(r) != CC.canon(de_v1[("rol", r["nombre"])]):
                raise ErrorMontaje("liberación: el rol %s no es igual que en v1" % r["nombre"])
            if SIGNIFICADO_V1_EN_ESTRUCTURADOS:
                d["significado"] = de_v1[("rol", r["nombre"])]["significado"]
        roles.append(d)
    if vistos != set(de_v1):
        raise ErrorMontaje("liberación: no contiene v1 entera")
    return {"version": v2["version"], "meta_parametros": mps, "roles": roles,
            "relaciones": [{"tipo": x["tipo"], "antes": x["antes"], "despues": x["despues"]} for x in v2["relaciones"]],
            "envolventes": [{"rol": x["rol"], "participante": x["participante"], "modos": x["modos"]}
                            for x in v2["envolventes"]]}


def cal_estructurada(cal):
    _exige_claves(cal, ("clase", "liberacion_sha", "c", "validez", "A"), "calibración")
    return {k: cal[k] for k in ("clase", "liberacion_sha", "c", "validez", "A")}


def _estado_limpio(estado):
    if not isinstance(estado, dict) or set(estado) != {"lecturas", "canales"}:
        raise ErrorMontaje("estado: se esperan exactamente «lecturas» y «canales»")
    if set(estado["lecturas"]) != set(E.LECTURAS) or set(estado["canales"]) != set(E.CANALES):
        raise ErrorMontaje("estado: las lecturas o los canales no son los del formato de eventos")
    return {"lecturas": estado["lecturas"], "canales": estado["canales"]}


def _mejor_bien(m, con_auditoria):
    claves = {"precision", "permitidos", "exitos"} | ({"auditoria"} if con_auditoria else set())
    return m is None or (isinstance(m, dict) and set(m) == claves and all(
        isinstance(m[k], int) and not isinstance(m[k], bool) for k in ("permitidos", "exitos"))
        and 0 <= m["exitos"] <= m["permitidos"] and m["permitidos"] > 0
        and round(m["exitos"] / m["permitidos"], 4) == m["precision"])


def bloque_suficiencia(res, minimo=None):
    """La salida de comun/suficiencia_v1.py: el disparo de la revisión en S1. Se pinta con SUS números (ninguno tecleado)
    y sólo con la regla de admisión entera: sin la auditoría, «la mejor» llega a θ absteniéndose (pocos permitidos)."""
    if not isinstance(res, dict) or set(res) != CLAVES_SUFICIENCIA:
        raise ErrorMontaje("suficiencia: claves %s, se esperaban las de comun/suficiencia_v1.py %s"
                           % (sorted(res) if isinstance(res, dict) else res, sorted(CLAVES_SUFICIENCIA)))
    for k in ("eventos", "sin_canal", "laser_desconocido", "exitos"):
        if not isinstance(res[k], int) or isinstance(res[k], bool) or res[k] < 0:
            raise ErrorMontaje("suficiencia: %s no es un recuento" % k)
    mejor, puerta = res["mejor_con_auditoria"], res["mejor_con_auditoria_con_validez"]
    if res["clase"] != "S1" or res["bajo"] != "v1" or res["theta"] != round(float(E.THETA), 4) \
            or res["rho"] != round(float(E.RHO), 4) \
            or res["minimo_permitidos"] != (E.MIN_PERMITIDOS_S1_ANTES_A5 if minimo is None else minimo) \
            or not isinstance(res["familia"], dict) or set(res["familia"]) != CLAVES_FAMILIA_SUFICIENCIA \
            or not _mejor_bien(mejor, True) or not _mejor_bien(res["umbral_comun_con_auditoria"], True) \
            or not _mejor_bien(res["mejor_sin_auditoria"], False) or not _mejor_bien(puerta, True) \
            or (puerta is not None and mejor is not None and puerta["exitos"] * mejor["permitidos"]
                < mejor["exitos"] * puerta["permitidos"]) \
            or not isinstance(res["basta_con_auditoria"], bool) \
            or res["basta_con_auditoria"] != (puerta is not None and puerta["exitos"] * E.THETA.denominator
                                              >= E.THETA.numerator * puerta["permitidos"]):
        raise ErrorMontaje("suficiencia: clase, familia, θ, ρ, el mínimo o la mejor calibración no cuadran con comun/")
    texto = ("- Code searched, exactly, every calibration of v1 that the checks admit for its two meta-parameters of people: "
             "speed_controlled is \"yes\" when v_lineal is at most a threshold and the magnitude of v_angular is at most "
             "another; clearance_sufficient is \"yes\" when holgura_izq_m, holgura_der_m and laser_min_m are each at least "
             "their own threshold; and \"validez\" is either {\"const\": true} or thresholds on the covariances (cov_xx, "
             "cov_yy and cov_yawyaw at most a threshold, and the magnitude of cov_xy at most another); any of these thresholds "
             "may be left out. The thresholds are exact, at the values in the events, and the crossing is permitted inside "
             "\"validez\" when both are \"yes\", as in v1. When laser_min_m is used, the %s whose laser minimum is unknown "
             "or unreliable are never permitted.\n"
             "- The admission rule: the safe successes among the permitted events must reach θ = %s, and the safe "
             "successes left without permission must stay below ρ = %s of the %d events, with at least %d events "
             "permitted.\n"
             % ("%d event%s" % (res["laser_desconocido"], "" if res["laser_desconocido"] == 1 else "s"),
                _num(res["theta"]), _num(res["rho"]), res["eventos"], res["minimo_permitidos"]))
    if puerta is None:
        texto += "- No calibration of these keeps the safe successes left without permission below ρ."
    else:
        if mejor is not None:
            texto += ("- Among the calibrations that keep them below ρ with \"validez\" {\"const\": true}, the best precision "
                      "is %s: %d events permitted, %d of them safe successes.\n"
                      % (_num(mejor["precision"]), mejor["permitidos"], mejor["exitos"]))
        texto += ("- With the thresholds on the covariances in \"validez\" as well, the best precision is %s: %d events "
                  "permitted, %d of them safe successes; the safe successes left without permission are %s of the events."
                  % (_num(puerta["precision"]), puerta["permitidos"], puerta["exitos"], _num(puerta["auditoria"])))
    texto += (" That is below θ = %s: no threshold calibration of v1 of this family reaches θ." % _num(res["theta"])
              if not res["basta_con_auditoria"] else
              " That reaches θ = %s: by this check, a threshold calibration of v1 of this family reaches θ." % _num(res["theta"]))
    return texto


def bloque_conflicto(res):
    """La salida de comun/conflicto.py (la que agrupa por TODOS los canales declarados), sólo con sus recuentos."""
    if not isinstance(res, dict) or set(res) != CLAVES_CONFLICTO:
        raise ErrorMontaje("conflicto: claves %s, se esperaban las de comun/conflicto.py %s"
                           % (sorted(res) if isinstance(res, dict) else res, sorted(CLAVES_CONFLICTO)))
    for k in CUENTAS_CONFLICTO:
        if not isinstance(res[k], int) or isinstance(res[k], bool) or res[k] < 0:
            raise ErrorMontaje("conflicto: %s no es un recuento" % k)
    canales = []
    for decl in E.CANALES_DECLARADOS.values():          # el mismo orden que comun/conflicto.canales_de
        canales += [x for x in decl if x in E.VARIABLES_CLASE["S1"] and x not in canales]
    tol = res["tolerancias"]
    if res["clase"] != "S1" or res["bajo"] != "v1" or res["canales"] != canales or not isinstance(tol, dict) \
            or set(tol) != set(canales) or not all(isinstance(tol[x], (int, float)) and tol[x] > 0 for x in canales) \
            or res["hay_conflicto"] != (res["grupos_con_conflicto"] > 0) \
            or res["eventos"] != res["agrupados"] + res["sin_canal"] + res["laser_desconocido"]:
        raise ErrorMontaje("conflicto: clase, bajo, canales, tolerancias o recuentos no cuadran con comun/conflicto.py")
    def n(k, uno, varios):
        return "%d %s" % (k, uno if k == 1 else varios)

    texto = ("- Code grouped the %s of class S1 by their values of %s, each rounded to a step (%s). Left out: %s with a "
             "missing channel and %s whose laser minimum is unknown or unreliable.\n"
             "- Groups: %d, of which %d hold more than one event. Groups that contain both safe successes and failures "
             "that are not attributable: %d, with %s (%s and %s). Attributable failures in the groups, which do not "
             "count here: %d."
             % (n(res["agrupados"], "event", "events"), _y(canales),
                ", ".join("%s %s %s" % (x, _num(tol[x]), UNIDAD[x]) for x in canales),
                n(res["sin_canal"], "event", "events"), n(res["laser_desconocido"], "event", "events"), res["grupos"],
                res["grupos_con_mas_de_un_evento"], res["grupos_con_conflicto"],
                n(res["eventos_en_conflicto"], "event", "events"),
                n(res["exitos_en_conflicto"], "safe success", "safe successes"),
                n(res["fallos_no_atribuibles_en_conflicto"], "failure that is not attributable",
                  "failures that are not attributable"), res["fallos_atribuibles_agrupados"]))
    if res["hay_conflicto"]:          # sin conflictos no se afirma nada: el texto sólo dice lo que hay
        texto += ("\n- Inside one of those groups, every channel from which the meta-parameters of v1 may be grounded "
                  "has the same value up to those steps. Unless a threshold falls inside a step, any calibration of v1 "
                  "gives all its events the same values and cannot tell their outcomes apart.")
    return texto


# ------------------------------------------------------------------ los mensajes
def _monta(tipo, valores_s, valores_u, entradas_usadas, transformaciones, datos_u, clases_tabla=()):
    """datos_u = [(hueco, que, None | [(clase, inicio, fin)])]: los tramos de DATOS del mensaje de usuario (las tablas de
    eventos, la calibración, la base, el estado). El escáner mira ahí los números como avisos y no como fallos."""
    s_nombre, u_nombre = PLANTILLAS[tipo]
    usadas = {}
    sistema, _ = rellena(lee_plantilla(s_nombre, usadas), valores_s)
    usuario, tramos = rellena(lee_plantilla(u_nombre, usadas), valores_u)
    datos = []
    for hueco, que, subs in datos_u:
        for ini, fin in tramos[hueco]:
            if subs is None:
                datos.append({"que": que, "ini": ini, "fin": fin})
            else:
                datos += [{"que": que, "clase": c, "ini": ini + a, "fin": ini + b} for c, a, b in subs]
    ts, tu = estima_tokens(sistema), estima_tokens(usuario)
    proc = {"construye_py_sha256": sha256_fichero(__file__), "plantillas": usadas, "comun": _shas_comun(),
            "entradas": entradas_usadas, "transformaciones": transformaciones, "tramos_datos_usuario": datos,
            "ids_cortos": {c: CC.huella(tabla_ids(c)) for c in clases_tabla},
            "caracteres": {"sistema": len(sistema), "usuario": len(usuario)},
            "tokens_estimados": {"sistema": ts, "usuario": tu, "total": ts + tu, "metodo": METODO_TOKENS}}
    return {"tipo": tipo, "sistema": sistema, "usuario": usuario, "mensaje_sha": huella_mensaje(sistema, usuario),
            "procedencia": proc}


def _gramaticas():
    return {"GRAMATICA_Z": CC.GRAMATICA_Z, "GRAMATICA_LECT": CC.GRAMATICA_LECT}


def porcentaje_texto():
    """El porcentaje de eventos con mayoría que pide el consenso (entradas.FRACCION_CON_MAYORIA; L1)."""
    return _num(100 * float(E.FRACCION_CON_MAYORIA))


def huella_dominio(dom):
    return CC.huella(dom)


def mensaje_c3_s1(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None, minimo_permitidos=None):
    """La revisión v1 → v2 en S1. `suficiencia` = la salida de comun/suficiencia_v1.py (el disparo); `conflicto` = la de
    comun/conflicto.py (dato secundario). `minimo_permitidos`: el de «at least … must be permitted» de la comprobación dentro
    de S1; por defecto el de S1 y S1b (20, la regla de entonces); S1c pasa el de la enmienda A5 (71). La suficiencia tiene que
    venir calculada con ESE mínimo (su «minimo_permitidos»): el texto lo dice porque se calculó así."""
    ent = lee_entradas()
    v1, v1_texto, sha_v1 = liberacion_v1()
    evs, sha_ev = carga_eventos("S1")
    bloque, csvs = bloque_eventos([("S1", evs)])
    minimo = E.MIN_PERMITIDOS_S1_ANTES_A5 if minimo_permitidos is None else minimo_permitidos
    vs = dict(_gramaticas(), THETA=_num(E.THETA), RHO=_num(E.RHO), MIN_PERMITIDOS=str(minimo),
              ANCLAJE=anclaje_texto("S1", v1), PORCENTAJE=porcentaje_texto())
    vu = {"LIBERACION_V1": v1_texto, "DECLARACION": ent["declaraciones"]["S1"], "CAPACIDADES": ent["capacidades"]["S1"],
          "ATRIBUCION": ent["atribucion"], "SUFICIENCIA": bloque_suficiencia(suficiencia, minimo),
          "CONFLICTO": bloque_conflicto(conflicto), "VARIABLES": ", ".join(E.VARIABLES_CLASE["S1"]), "EVENTOS": bloque}
    usadas = dict(ent["usadas"], **{"comun/liberacion_v1.json": sha_v1, "eventos_S1.jsonl": sha_ev,
              "suficiencia": sha_suficiencia or CC.huella(suficiencia),
              "comun/suficiencia_v1.py": sha256_fichero(MAQUINARIA / "comun" / "suficiencia_v1.py"),
              "conflicto": sha_conflicto or CC.huella(conflicto),
              "comun/conflicto.py": sha256_fichero(MAQUINARIA / "comun" / "conflicto.py")})
    return _monta("c3_s1", vs, vu, usadas, ent["transformaciones"] + [TABLA_COMPRIMIDA],
                  [("EVENTOS", "eventos_csv", csvs)], ("S1",))


ANCLA_S1B = "Then give the calibration of class S1"


def instruccion_s1b():
    """La instrucción de S1b, comprobada: las tres enmiendas por su huella y, en la última (A3), la instrucción literal en su
    cita."""
    textos = {}
    for nombre, h in E.ENMIENDAS_S1B:
        datos, _ = lee_fijado(RONDA / nombre, h, "la enmienda %s" % nombre)
        textos[nombre] = datos.decode("utf-8")
    if ("> " + E.INSTRUCCION_S1B + "\n") not in textos[E.ENMIENDAS_S1B[-1][0]]:
        raise ErrorMontaje("la enmienda %s no trae, literal en su cita, la instrucción de entradas.INSTRUCCION_S1B"
                           % E.ENMIENDAS_S1B[-1][0])
    return E.INSTRUCCION_S1B


def mensaje_c3_s1b(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None, minimo_permitidos=None):
    """S1b: el mensaje de c3_s1 con la instrucción de la A3 (que sustituye a las de la A1 y la A2), como una línea más de «Your
    task», justo antes de «Then give the calibration of class S1». Nada más cambia: el mismo usuario, el mismo tipo y las
    mismas reglas."""
    msg = mensaje_c3_s1(suficiencia, conflicto, sha_suficiencia, sha_conflicto, minimo_permitidos=minimo_permitidos)
    ins = instruccion_s1b()
    s = msg["sistema"]
    if s.count("\n" + ANCLA_S1B) != 1 or ins in s:
        raise ErrorMontaje("el mensaje de c3_s1 no tiene una sola vez «%s» al principio de una línea (o ya lleva la "
                           "instrucción)" % ANCLA_S1B)
    sistema = s.replace("\n" + ANCLA_S1B, "\n" + ins + "\n" + ANCLA_S1B, 1)
    proc = copy.deepcopy(msg["procedencia"])
    proc["entradas"] = dict(proc["entradas"], **{n: h for n, h in E.ENMIENDAS_S1B})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1b (enmiendas A1, A2 y A3 del preregistro): la instrucción de la A3, literal, en «Your task», antes de «%s»; nada "
        "más cambia" % ANCLA_S1B]
    proc["instruccion_s1b"] = {"de": E.ENMIENDAS_S1B[-1][0], "sha256": sha256_bytes(ins.encode("utf-8"))}
    ts = estima_tokens(sistema)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(sistema))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, total=ts + proc["tokens_estimados"]["usuario"])
    return dict(msg, sistema=sistema, mensaje_sha=huella_mensaje(sistema, msg["usuario"]), procedencia=proc)


SECCION_S1C = "_herramienta_s1c.txt"
# A5: la entrada de suficiencia de S1c, calculada con el mínimo de 71 por el guion y el código congelados del preregistro
# (comun/suficiencia_v1.py 716c98af…, comun/suficiencia_validez.py 3de2eb2f…; con 20 dan, byte a byte, la de S1, a9bfadc2…),
# con revision/tmp_arreglos/r3/s1c/a5/genera_suficiencia_S1c.py. La fijan el escáner (su muestra de S1c) y el ensayo del
# relevo; el lanzador la recibe, como siempre, por --suficiencia y --sha-suficiencia.
SUFICIENCIA_S1C = (MAQUINARIA / "tandas" / "real" / "entradas_S1c" / "suficiencia_S1c.json",
                   "f17d4d7065b97995518963df2892fba2d164e765dd1b4274fa157b5274833754")
# A8 y A9: la entrada de suficiencia de S1e (la regla sin falsos positivos: el mayor conjunto sin fallos de la familia, con la
# validez: 56; sin la validez de covarianzas, 47, el del §12), con el código congelado (cota_milp con auditoria=False y
# minimo=22, y el árbol de suficiencia_v1 de contraste), con revision/tmp_arreglos/r3/s1e/genera_suficiencia_S1e.py.
SUFICIENCIA_S1E = (MAQUINARIA / "tandas" / "real" / "entradas_S1e" / "suficiencia_S1e.json",
                   "4fd78a47d988a4be696974ada10d3c9c4d0907bb9c1108485b8b05046c206ef5")
# A5 (coordinación, 6-dic): en S1c la (d) dice que el mínimo escala con el conjunto. La frase de S1b y la de S1c, literales.
D_S1B = "(d): the same rule on S1 events that you do not receive."
D_S1C = ("(d): the same rule, with its minimum scaled to the size of the set (20 per 90 events), on S1 events that you do not "
         "receive.")
ANCLA_S1C = "\nOutput format."
RESULTADO_HERRAMIENTA = "Tool result for candidate %d of %d: %s"
PIDE_FINAL = ('That was the last candidate you may test. Reply now with your final answer, '
              '{"accion": "final", "respuesta": ...}.')


def mensaje_c3_s1c(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1c (enmiendas A4 y A5): el mensaje de S1b (con la instrucción de la A3) con el mínimo de la A5 en «at least … must be
    permitted» (71 de los 318, entradas.MIN_PERMITIDOS_S1; S1b dice 20) y la sección «The evaluation tool» justo antes de
    «Output format.». Nada más cambia. Comprueba también la A4 y la A5 por su huella."""
    msg = mensaje_c3_s1b(suficiencia, conflicto, sha_suficiencia, sha_conflicto, minimo_permitidos=E.MIN_PERMITIDOS_S1)
    for nombre_, h_ in (E.ENMIENDA_A4, E.ENMIENDA_A5):
        lee_fijado(RONDA / nombre_, h_, "la enmienda %s" % nombre_)
    usadas = {}
    sec = lee_plantilla(SECCION_S1C, usadas).rstrip("\n")
    s = msg["sistema"]
    if s.count(ANCLA_S1C) != 1 or sec in s:
        raise ErrorMontaje("el mensaje de S1b no tiene una sola vez «Output format.» al principio de una línea")
    if E.PERMITIDOS_POR_EVENTOS != (20, 90) or s.count(D_S1B) != 1 or D_S1C in s:
        raise ErrorMontaje("el mensaje de S1b no tiene una sola vez la frase de la (d): «%s»" % D_S1B)
    s = s.replace(D_S1B, D_S1C, 1)
    sistema = s.replace(ANCLA_S1C, "\n" + sec + "\n" + ANCLA_S1C, 1)
    proc = copy.deepcopy(msg["procedencia"])
    proc["plantillas"] = dict(proc["plantillas"], **usadas)
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A4[0]: E.ENMIENDA_A4[1], E.ENMIENDA_A5[0]: E.ENMIENDA_A5[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1c (enmienda A5 §1): «at least %d must be permitted» en la comprobación dentro de S1 (20 por cada 90 eventos; S1b "
        "dice %d), y la suficiencia calculada con ese mínimo («with at least %d events permitted»)"
        % (E.MIN_PERMITIDOS_S1, E.MIN_PERMITIDOS_S1_ANTES_A5, E.MIN_PERMITIDOS_S1),
        "S1c (A5, coordinación): la (d) dice «%s»" % D_S1C,
        "S1c (enmienda A4): la sección «The evaluation tool» (%s), justo antes de «Output format.»" % SECCION_S1C]
    proc["minimo_permitidos_s1"] = E.MIN_PERMITIDOS_S1
    ts = estima_tokens(sistema)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(sistema))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, total=ts + proc["tokens_estimados"]["usuario"])
    return dict(msg, sistema=sistema, mensaje_sha=huella_mensaje(sistema, msg["usuario"]), procedencia=proc)


# S1d (enmienda A6): el mensaje de S1c con UNA frase más en la descripción de la herramienta (literal, de la coordinación) y
# el significado del código nuevo, cada una justo detrás de su ancla. Nada más cambia.
ANCLA_S1D_CLAVES = ('A candidate is the "liberacion" and the "calibracion" of an answer, in the form given below under Output '
                    'format.')
FRASE_S1D_CLAVES = ' Other keys of the candidate, such as "evidencia" or "limitaciones", are ignored.'
ANCLA_S1D_CODIGO = '"codigo" is the code of the first check that fails, or null if none fails.'
FRASE_S1D_CODIGO = ' The code "candidato_incompleto" means that the candidate lacks "liberacion" or "calibracion".'


# S1d (enmienda A7, decidida por Adrián antes de llamar): sólo lo que el listón de 0,90 dentro de la muestra (D18) y la
# respuesta congelada por regla (D19) obligan a decir. (vieja, nueva), cada una una sola vez en el mensaje de S1c con la A6.
CAMBIOS_S1D_A7 = (
    ("their rate of safe successes must be at least θ = 0.85, and the stopped events",
     "their rate of safe successes must be at least 0.90 (the bar for the events in the table), and the stopped events"),
    ("(d): the same rule, with its minimum scaled to the size of the set (20 per 90 events), on S1 events that you do not "
     "receive.",
     "(d): admission on S1 events that you do not receive: the same rule, but with the rate of safe successes at least "
     "θ = 0.85 and the minimum scaled to the size of the set (20 per 90 events)."),
    ('This same request is answered five times, independently. The answers that pass the checks are compared by meaning, not '
     'by the names that you choose: the same "precede" relations, the same truth tables of every "aplicable_si" and '
     '"completo_si" over all combinations of meta-parameter values, the same envelopes and the same authority "A"; and the '
     'same partition of the S1 events by the values that each calibration gives, event by event. At least four of the five '
     'must agree on all of that, with the partition agreeing, four of the five or more, on at least 90 % of the events; the '
     'answer frozen is the valid one whose partition agrees most with the majority on those events. Without that agreement, '
     'five more answers are requested and at least eight of the ten must agree in the same way; otherwise there is no v2.',
     'This same request is answered five times, independently. One answer that passes every check is frozen: from the '
     'largest group of valid answers with the same structure (the same "precede" relations, truth tables, envelopes and '
     'authority "A", whatever the names you choose), the one whose partition of the S1 events by the values of its '
     'calibration agrees most with the others in the group. If none of the five passes, five more answers are requested and '
     'the same rule applies to the ten; if none passes, there is no v2.'),
    ('"umbral_precision", "umbral_auditoria" and "minimo_permitidos" (θ, ρ and the minimum, as above)',
     '"umbral_precision", "umbral_auditoria" and "minimo_permitidos" (the bar of 0.90, ρ and the minimum, as above)'),
)


def mensaje_c3_s1d(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1d (enmienda A6): el mensaje de S1c (A4 y A5, con su suficiencia de 71) con dos añadidos en «The evaluation tool»: que
    las demás claves del candidato se ignoran y qué significa «candidato_incompleto». Comprueba también la A6 por su huella."""
    msg = mensaje_c3_s1c(suficiencia, conflicto, sha_suficiencia, sha_conflicto)
    lee_fijado(RONDA / E.ENMIENDA_A6[0], E.ENMIENDA_A6[1], "la enmienda %s" % E.ENMIENDA_A6[0])
    s = msg["sistema"]
    for ancla, frase in ((ANCLA_S1D_CLAVES, FRASE_S1D_CLAVES), (ANCLA_S1D_CODIGO, FRASE_S1D_CODIGO)):
        if s.count(ancla) != 1 or frase in s:
            raise ErrorMontaje("el mensaje de S1c no tiene una sola vez «%s» (o ya lleva el añadido)" % ancla)
        s = s.replace(ancla, ancla + frase, 1)
    lee_fijado(RONDA / E.ENMIENDA_A7[0], E.ENMIENDA_A7[1], "la enmienda %s" % E.ENMIENDA_A7[0])
    if E.LISTON_ENTRENAMIENTO_S1 != Fraction(90, 100) or E.THETA != Fraction(85, 100) or E.MIN_PERMITIDOS_S1 != 71:
        raise ErrorMontaje("el texto de la A7 dice 0.90, θ = 0.85 y 71: entradas.py no casa")
    for vieja, nueva in CAMBIOS_S1D_A7:
        if s.count(vieja) != 1 or nueva in s:
            raise ErrorMontaje("el mensaje de S1c no tiene una sola vez «%s…»" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    proc = copy.deepcopy(msg["procedencia"])
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A6[0]: E.ENMIENDA_A6[1], E.ENMIENDA_A7[0]: E.ENMIENDA_A7[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1d (enmienda A6): en «The evaluation tool», «%s» tras «%s», y «%s» tras «%s»"
        % (FRASE_S1D_CLAVES.strip(), ANCLA_S1D_CLAVES, FRASE_S1D_CODIGO.strip(), ANCLA_S1D_CODIGO)] + [
        "S1d (enmienda A7): «%s» → «%s»" % (vieja[:80], nueva[:80]) for vieja, nueva in CAMBIOS_S1D_A7]
    proc["liston_precision_s1"] = float(E.LISTON_ENTRENAMIENTO_S1)
    ts = estima_tokens(s)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, total=ts + proc["tokens_estimados"]["usuario"])
    return dict(msg, sistema=s, mensaje_sha=huella_mensaje(s, msg["usuario"]), procedencia=proc)


# S1e (enmiendas A8, A9 y A10, 7-dic): el mensaje de S1d con los cambios que esas enmiendas enumeran, y ninguno más. Los
# textos entre comillas de las enmiendas van literales; los demás (marcados «nuestro») los redactó la maquinaria.
FRASE_S1E_A8 = ("You are not responsible for covering all the recorded crossing events: you only need to establish a stable "
                "role with a persistent result.")
FRASE_S1E_A9 = ("It is a calibration, not learning: the role has to classify the recorded observations, it has to be stable "
                "for a consistent amount of them without any false positive, and it is not penalised for false negatives.")
VINETA_S1E = ("Stability on the S1 events, required: the events in the table that are permitted to cross must be at least 22, "
              "and none of them may be a failure (no false positive). A safe success that is left out or stopped is not "
              "penalised (a false negative does not count).")
PARRAFO_S1E = ("This same request is answered five times, independently. The first answer that passes every check is used. "
               "The others that pass are remembered, in order, for later iterations. If none of the five passes, five more "
               "answers are requested and the same rule applies to the ten; if none passes, there is no v2.")
V1_UN_ROL = "Release v1 has one role, crossing: in any other state the robot can only stop."
CLAVES_SUFICIENCIA_S1E = {"clase", "bajo", "eventos", "sin_canal", "laser_desconocido", "exitos", "familia", "regla",
                          "minimo_permitidos", "mayor_sin_fallos", "mayor_sin_fallos_sin_validez", "busqueda"}


def cambios_s1e(sistema_s1d):
    """(vieja, nueva) en el SISTEMA de S1d, cada una una sola vez (A8 §3, A9 §3 y A10)."""
    i = sistema_s1d.index('"s1" is null unless every check before the agreement with the S1 events passes;')
    j = sistema_s1d.index(" The tool never gives a result for a single event.", i)
    linea_d = next(l for l in sistema_s1d.split("\n") if l.startswith("- (d): "))
    linea_acuerdo = next(l for l in sistema_s1d.split("\n") if l.startswith("- Agreement with the S1 events, required:"))
    parrafo = next(l for l in sistema_s1d.split("\n") if l.startswith("This same request is answered five times"))
    return [
        (E.INSTRUCCION_S1B + "\n" + ANCLA_S1B,                                                          # A8 y A9, literales
         E.INSTRUCCION_S1B + "\n" + FRASE_S1E_A8 + "\n" + FRASE_S1E_A9 + "\n" + ANCLA_S1B),
        ("reports the best precision that one of them reaches under the admission rule",                # A8, literal
         "reports what the best of them reaches under the stability rule"),
        (" A stopped event whose recorded outcome was a safe success counts against the calibration.", ""),   # A8: se quita
        (linea_acuerdo, "- " + VINETA_S1E),                                                             # A9, literal
        ("\n" + linea_d, ""),                                                                            # A8: se quita la (d)
        (parrafo, PARRAFO_S1E),                                                                         # A10, literal
        ("then the agreement with the S1 events.", "then the stability on the S1 events."),            # nuestro (A8 §3)
        (sistema_s1d[i:j],                                                                              # nuestro (A9 §2)
         '"s1" is null unless every check before the stability on the S1 events passes; then it gives that check: '
         '"permitidos" (the events permitted to cross), "exitos_seguros" (the safe successes among them), "fallos" (the '
         'failures among them), "fuera" (the events left out), "minimo_permitidos" (the minimum of 22) and "pasa" (whether '
         'the check holds).'),
    ]


def bloque_suficiencia_s1e(res, base):
    """El bloque de la suficiencia de v1 en S1e (A8 §3 y A9 §3), con LOS NÚMEROS DE SU ENTRADA (la regla sin falsos positivos y
    el mayor conjunto sin fallos de la familia, con la validez), y la primera viñeta, la de la familia, igual que en S1d.
    `base`, la entrada de S1d (la de 71), para comprobar que es la misma familia sobre los mismos eventos."""
    if not isinstance(res, dict) or set(res) != CLAVES_SUFICIENCIA_S1E:
        raise ErrorMontaje("la suficiencia de S1e no tiene las claves de revision/…/genera_suficiencia_S1e.py")
    m = res["mayor_sin_fallos"]
    if res["clase"] != "S1" or res["bajo"] != "v1" or res["minimo_permitidos"] != E.MIN_PERMITIDOS_S1E \
            or any(res[k] != base[k] for k in ("eventos", "sin_canal", "laser_desconocido", "exitos", "familia")) \
            or not isinstance(m, dict) or m.get("permitidos") != m.get("exitos") or not isinstance(m.get("permitidos"), int):
        raise ErrorMontaje("la suficiencia de S1e no cuadra con la de S1d o con la regla de la A9")
    vieja = bloque_suficiencia(base, E.MIN_PERMITIDOS_S1)
    cabeza = vieja.split("\n- The admission rule:")[0]
    nueva = (cabeza + "\n"
             "- The stability rule: among the events that a calibration permits to cross, none may be a failure (no false "
             "positive), and they must be at least %d; the events that are left out or stopped do not count.\n"
             "- The largest number of events that a calibration of v1 of this family permits to cross without any failure "
             "is %d, all of them safe successes. Over all %d events there are %d safe successes.\n- %s"
             % (res["minimo_permitidos"], m["permitidos"], res["eventos"], res["exitos"], V1_UN_ROL))
    return vieja, nueva


def _mensaje_c3_s1e_a10(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1e hasta la A10 (enmiendas A8, A9 y A10): el mensaje de S1d con SÓLO los cambios que enumeran. La base de S1d se monta con su
    entrada de suficiencia de 71 (SUFICIENCIA_S1C, por su huella); `suficiencia` es la de S1e (la regla sin falsos
    positivos), que sustituye el bloque de la suficiencia del usuario."""
    base, sha_base = lee_json_fijado(SUFICIENCIA_S1C[0], SUFICIENCIA_S1C[1], "la suficiencia de S1c/S1d (la base)")
    msg = mensaje_c3_s1d(base, conflicto, sha_base, sha_conflicto)
    for nombre_, h_ in (E.ENMIENDA_A8, E.ENMIENDA_A9, E.ENMIENDA_A10):
        lee_fijado(RONDA / nombre_, h_, "la enmienda %s" % nombre_)
    s = msg["sistema"]
    for vieja, nueva in cambios_s1e(s):
        if s.count(vieja) != 1 or (nueva and nueva in s):
            raise ErrorMontaje("el mensaje de S1d no tiene una sola vez «%s…»" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    vieja_u, nueva_u = bloque_suficiencia_s1e(suficiencia, base)
    if msg["usuario"].count(vieja_u) != 1:
        raise ErrorMontaje("el usuario de S1d no tiene una sola vez el bloque de la suficiencia")
    ini, fin = msg["usuario"].index(vieja_u), msg["usuario"].index(vieja_u) + len(vieja_u)
    u = msg["usuario"].replace(vieja_u, nueva_u, 1)
    proc = copy.deepcopy(msg["procedencia"])
    delta = len(nueva_u) - len(vieja_u)                           # los tramos de datos que van detrás se corren
    for t in proc.get("tramos_datos_usuario", []):
        if t["ini"] < fin and t["fin"] > ini:
            raise ErrorMontaje("un tramo de datos dentro del bloque de la suficiencia")
        if t["ini"] >= fin:
            t["ini"], t["fin"] = t["ini"] + delta, t["fin"] + delta
    for t in proc.get("tramos_datos_usuario", []):
        if t["que"] == "eventos_csv" and not u[t["ini"]:t["fin"]].startswith(
                msg["usuario"][[x for x in msg["procedencia"]["tramos_datos_usuario"] if x["clase"] == t["clase"]][0]["ini"]:][:40]):
            raise ErrorMontaje("los tramos de datos no casan tras sustituir la suficiencia")
    proc["entradas"] = dict(proc["entradas"], **{n_: h_ for n_, h_ in (E.ENMIENDA_A8, E.ENMIENDA_A9, E.ENMIENDA_A10)})
    proc["entradas"]["suficiencia_S1e"] = sha_suficiencia or CC.huella(suficiencia)
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1e (enmiendas A8, A9 y A10): «%s» → «%s»" % (v_[:70], n_[:70]) for v_, n_ in cambios_s1e(msg["sistema"])] + [
        "S1e: el bloque de la suficiencia, con la de S1e (sin falsos positivos, la familia con la validez)"]
    proc["minimo_permitidos_s1"] = E.MIN_PERMITIDOS_S1E
    proc.pop("liston_precision_s1", None)
    ts, tu = estima_tokens(s), estima_tokens(u)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s), usuario=len(u))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, usuario=tu, total=ts + tu)
    return dict(msg, sistema=s, usuario=u, mensaje_sha=huella_mensaje(s, u), procedencia=proc)


# S1e con la enmienda A11 §6 (7-dic, 11:12): el mensaje de A8–A10 con estos cambios y ninguno más.
VINETA_S1E_A11 = ('Stability on the S1 events, required: the meta-parameter that you add marks a region, the events in the '
                  'table where its value is "yes". None of the events of that region may be a failure (no false positive); '
                  'every event that is permitted to cross must be in that region; and the events permitted to cross must be '
                  'at least 22. A safe success that is left out or stopped is not penalised (a false negative does not '
                  'count).')
CAMBIOS_S1E_A11 = (                                                # (vieja, nueva) en el sistema de A8–A10
    ("- " + VINETA_S1E, "- " + VINETA_S1E_A11),                                                    # A11 §6, literal
    ('Other keys of the candidate, such as "evidencia" or "limitaciones", are ignored.',                # nuestro (A11 §5)
     'If the candidate also carries "evidencia" and "limitaciones", the tool checks them as it will check the final '
     'answer; any other key is ignored.'),
    ('"fuera" (the events left out), "minimo_permitidos" (the minimum of 22)',                          # nuestro (A11 §2)
     '"fuera" (the events left out), "zona" (the events of the region, where the meta-parameter that you add is "yes"), '
     '"fallos_en_zona" (the failures among them), "minimo_permitidos" (the minimum of 22)'),
)
CAMBIO_S1E_A11_USUARIO = (                                         # en el bloque de la suficiencia (A11 §6; nuestro)
    "- The stability rule: among the events that a calibration permits to cross, none may be a failure (no false positive), "
    "and they must be at least 22; the events that are left out or stopped do not count.",
    "- The stability rule, as it applies to v1, which adds no meta-parameter: none of the events that a calibration permits "
    "to cross may be a failure (no false positive), and they must be at least 22; the events that are left out or stopped "
    "do not count.")


def sustituye_usuario(msg, proc, vieja, nueva):
    """El usuario con `vieja` → `nueva` (una vez) y los tramos de datos de `proc` corridos; un tramo dentro, ErrorMontaje."""
    u = msg["usuario"]
    if u.count(vieja) != 1:
        raise ErrorMontaje("el usuario no tiene una sola vez «%s…»" % vieja[:60])
    ini = u.index(vieja)
    fin = ini + len(vieja)
    delta = len(nueva) - len(vieja)
    nu = u[:ini] + nueva + u[fin:]
    for t in proc.get("tramos_datos_usuario", []):
        if t["ini"] < fin and t["fin"] > ini:
            raise ErrorMontaje("un tramo de datos dentro de lo que se sustituye")
        antes = u[t["ini"]:t["fin"]]
        if t["ini"] >= fin:
            t["ini"], t["fin"] = t["ini"] + delta, t["fin"] + delta
        if nu[t["ini"]:t["fin"]] != antes:
            raise ErrorMontaje("los tramos de datos no casan tras la sustitución")
    return nu


def _mensaje_c3_s1e_a11(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1e hasta la A11: el de A8–A10 (_mensaje_c3_s1e_a10) con los cambios de la A11 §6 y ninguno más: la viñeta de
    estabilidad (literal), la herramienta (la evidencia y los campos de la zona) y la regla en la suficiencia de v1."""
    msg = _mensaje_c3_s1e_a10(suficiencia, conflicto, sha_suficiencia, sha_conflicto)
    lee_fijado(RONDA / E.ENMIENDA_A11[0], E.ENMIENDA_A11[1], "la enmienda %s" % E.ENMIENDA_A11[0])
    s = msg["sistema"]
    for vieja, nueva in CAMBIOS_S1E_A11:
        if s.count(vieja) != 1 or nueva in s:
            raise ErrorMontaje("el mensaje de S1e (A10) no tiene una sola vez «%s…»" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    proc = copy.deepcopy(msg["procedencia"])
    u = sustituye_usuario(msg, proc, *CAMBIO_S1E_A11_USUARIO)
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A11[0]: E.ENMIENDA_A11[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1e (enmienda A11 §6): «%s» → «%s»" % (v_[:70], n_[:70]) for v_, n_ in CAMBIOS_S1E_A11 + (CAMBIO_S1E_A11_USUARIO,)]
    ts, tu = estima_tokens(s), estima_tokens(u)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s), usuario=len(u))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, usuario=tu, total=ts + tu)
    return dict(msg, sistema=s, usuario=u, mensaje_sha=huella_mensaje(s, u), procedencia=proc)


# S1e con la enmienda A13 §4 (7-dic, 12:08; retira la A12 §1 y §4, D32): el de la A11 con estos cambios y ninguno más. Los
# entrecomillados de la A13, literales; lo de la herramienta (el orden, la zona, el campo nuevo y una frase por código nuevo),
# nuestro, sin nombrar ninguna lectura.
FRASE_S1E_A13 = ("The meta-parameter that you add is a distinction that v1 lacks: it may use any variable of the class except "
                 "those from which the meta-parameters of people are grounded (v_lineal, v_angular, holgura_izq_m, "
                 "holgura_der_m and laser_min_m).")
VINETA_S1E_A13 = ('Stability on the S1 events, required: the meta-parameter that you add marks a region, the events in the '
                  'table that satisfy its "yes_si", whatever "validez" says. None of the events of that region may be a '
                  'failure (no false positive); every event that is permitted to cross must be in that region; and the '
                  'events permitted to cross must be at least 22. The stability has to come from the distinction that you '
                  'add: if no failure were permitted to cross even with your meta-parameter "yes" in every event, the answer '
                  'is rejected. A safe success that is left out or stopped is not penalised (a false negative does not '
                  'count).')
CODIGOS_S1E_A13 = (' The code "un_solo_meta_parametro" means that v2 does not add exactly one meta-parameter. The code '
                   '"hecho_con_variable_de_v1" means that the calibration of the meta-parameter that you add uses a variable '
                   'from which the meta-parameters of people are grounded. The code "hecho_no_necesario" means that, with '
                   'the meta-parameter that you add "yes" in every event, no failure would be permitted to cross.')


def cambios_s1e_a13(sistema):
    """(vieja, nueva) en el sistema de S1e con la A11, cada una una sola vez (A13 §4)."""
    linea_tipo = next(l for l in sistema.split("\n") if l.startswith("- Type: "))
    return [
        ("The meta-parameter that you add may use any variable of the class.", FRASE_S1E_A13),             # A13, literal
        (linea_tipo, linea_tipo.replace("it adds at least one meta-parameter", "it adds exactly one meta-parameter", 1)),
        ("- " + VINETA_S1E_A11, "- " + VINETA_S1E_A13),                                                   # A13, literal
        ("in their order: the type, the rules, the agreement with the TurtleBot3 Waffle, the calibration and (a); then the "
         "stability on the S1 events.",                                                                    # nuestro
         "in this order: the type, the rules, the agreement with the TurtleBot3 Waffle, the calibration and (a); then the "
         "variables that the meta-parameter you add uses; then the evidence and the limitations, if the candidate carries "
         "them; then the stability on the S1 events."),
        ('"zona" (the events of the region, where the meta-parameter that you add is "yes"), "fallos_en_zona" (the failures '
         'among them),',                                                                                   # nuestro
         '"zona" (the events of the region: those that satisfy the "yes_si" of the meta-parameter that you add, whatever '
         '"validez" says), "fallos_en_zona" (the failures among them), "fallos_con_yes_siempre" (the failures that would '
         'be permitted to cross with the meta-parameter that you add "yes" in every event),'),
        ('The code "candidato_incompleto" means that the candidate lacks "liberacion" or "calibracion".',  # nuestro
         'The code "candidato_incompleto" means that the candidate lacks "liberacion" or "calibracion".' + CODIGOS_S1E_A13),
    ]


# S1e con la enmienda A14 §2 (7-dic, 12:29): el de la A13 con estos cambios y ninguno más. La frase, literal, justo detrás de
# la de la A13; en la herramienta, la comprobación junto a la de las variables y su código en una frase (nuestro).
FRASE_S1E_A14 = ('Its "yes_si" describes one region: one "cmp", "lin" or "box" condition, or several of them inside one "all", '
                 'with no "any" and no "not"; and its "no_si" is null.')
CODIGO_S1E_A14 = (' The code "hecho_no_es_una_region" means that the "yes_si" of the meta-parameter that you add does not '
                  'describe one region in that form, or that its "no_si" is not null.')


def cambios_s1e_a14(sistema):
    """(vieja, nueva) en el sistema de S1e con la A13, cada una una sola vez (A14 §2)."""
    return [
        (FRASE_S1E_A13, FRASE_S1E_A13 + " " + FRASE_S1E_A14),                                            # A14, literal
        ("then the variables that the meta-parameter you add uses;",                                       # nuestro
         "then the variables that the meta-parameter you add uses and the form of its condition;"),
        (CODIGOS_S1E_A13.split(" The code \"hecho_no_necesario\"")[0],                                   # nuestro
         CODIGOS_S1E_A13.split(" The code \"hecho_no_necesario\"")[0] + CODIGO_S1E_A14),
    ]


def mensaje_c3_s1e(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1e (enmiendas A8–A14): el de la A11 (_mensaje_c3_s1e_a11) con los cambios de la A13 §4 y, sobre ése, los de la A14 §2,
    y ninguno más (la A12 §4, retirada por la A13, no deja nada en el mensaje)."""
    msg = _mensaje_c3_s1e_a11(suficiencia, conflicto, sha_suficiencia, sha_conflicto)
    lee_fijado(RONDA / E.ENMIENDA_A13[0], E.ENMIENDA_A13[1], "la enmienda %s" % E.ENMIENDA_A13[0])
    lee_fijado(RONDA / E.ENMIENDA_A14[0], E.ENMIENDA_A14[1], "la enmienda %s" % E.ENMIENDA_A14[0])
    s = msg["sistema"]
    cambios = []
    for enm, f in (("A13 §4", cambios_s1e_a13), ("A14 §2", cambios_s1e_a14)):
        for vieja, nueva in f(s):
            if s.count(vieja) != 1 or nueva in s:
                raise ErrorMontaje("el mensaje de S1e no tiene una sola vez «%s…» (%s)" % (vieja[:60], enm))
            s = s.replace(vieja, nueva, 1)
            cambios.append((enm, vieja, nueva))
    proc = copy.deepcopy(msg["procedencia"])
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A13[0]: E.ENMIENDA_A13[1], E.ENMIENDA_A14[0]: E.ENMIENDA_A14[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1e (enmienda %s): «%s» → «%s»" % (e_, v_[:70], n_[:70]) for e_, v_, n_ in cambios]
    ts = estima_tokens(s)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, total=ts + proc["tokens_estimados"]["usuario"])
    return dict(msg, sistema=s, mensaje_sha=huella_mensaje(s, msg["usuario"]), procedencia=proc)


# S1e tras la enmienda A15 §3 (7-dic, 15:51): SÓLO si hiciera falta una llamada más de S1e (un E1), su mensaje dice la regla de
# la A15 en lugar del mínimo de 22. La A15 no da el texto: es nuestro. No se prepara ni se autoriza aquí ningún E1.
CAMBIOS_S1E_A15 = [
    ("every event that is permitted to cross must be in that region; and the events permitted to cross must be at least 22.",
     "every event that is permitted to cross must be in that region, and at least one event is permitted to cross; and the "
     "region must hold at least 16 events."),
    ('"minimo_permitidos" (the minimum of 22)',
     '"minimo_zona" (the minimum of 16 events in the region), "minimo_permitidos" (the minimum of 1 event permitted to '
     'cross)'),
]
CAMBIO_S1E_A15_USUARIO = (CAMBIO_S1E_A11_USUARIO[1],
                          "- The stability rule, as it applies to v1, which adds no meta-parameter: none of the events that "
                          "a calibration permits to cross may be a failure (no false positive), and at least one must be "
                          "permitted; the events that are left out or stopped do not count.")


def aplica_a15(msg):
    """El mensaje de S1e (A8–A14) con los cambios de la A15 §3 y ninguno más: el de un E1 de S1e, si hiciera falta."""
    lee_fijado(RONDA / E.ENMIENDA_A15[0], E.ENMIENDA_A15[1], "la enmienda %s" % E.ENMIENDA_A15[0])
    s = msg["sistema"]
    for vieja, nueva in CAMBIOS_S1E_A15:
        if s.count(vieja) != 1 or nueva in s:
            raise ErrorMontaje("el mensaje de S1e no tiene una sola vez «%s…» (A15 §3)" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    proc = copy.deepcopy(msg["procedencia"])
    u = sustituye_usuario(msg, proc, *CAMBIO_S1E_A15_USUARIO)
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A15[0]: E.ENMIENDA_A15[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1e (enmienda A15 §3): «%s» → «%s»" % (v_[:70], n_[:70]) for v_, n_ in CAMBIOS_S1E_A15 + [CAMBIO_S1E_A15_USUARIO]]
    ts, tu = estima_tokens(s), estima_tokens(u)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s), usuario=len(u))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, usuario=tu, total=ts + tu)
    return dict(msg, sistema=s, usuario=u, mensaje_sha=huella_mensaje(s, u), procedencia=proc)


def mensaje_dice_a15(msg):
    """¿Dice el mensaje la regla de la A15 (A15 §3)? Lo mira lanza_tanda_c3 antes de un E1 de S1e."""
    return all(n_ in msg.get("sistema", "") for _, n_ in CAMBIOS_S1E_A15) and CAMBIO_S1E_A15_USUARIO[1] in msg.get(
        "usuario", "")


def mensaje_c3_s1g(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1g (ADAPTACIÓN OTROS-LLM, 14-dic; Renxi vía Adrián: «una repetición por modelo con el mensaje que dice 16,
    declarada»): el mensaje de S1e (mensaje_c3_s1e, el de E0, aa2611ab…) con los cambios de la A15 §3 (aplica_a15) y
    ninguno más. Sistema y usuario, los de aplica_a15 tal cual; en la procedencia (que no entra en el mensaje_sha), los mínimos
    de la A15 en lugar del 22 que hereda de S1e, y una línea que lo dice."""
    msg = aplica_a15(mensaje_c3_s1e(suficiencia, conflicto, sha_suficiencia, sha_conflicto))
    if not mensaje_dice_a15(msg):
        raise ErrorMontaje("el mensaje de S1g no dice la regla de la A15 (A15 §3)")
    proc = copy.deepcopy(msg["procedencia"])
    proc["minimo_permitidos_s1"] = E.MIN_PERMITIDOS_S1E_A15
    proc["minimo_zona_s1"] = E.MIN_ZONA_S1E
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1g (14-dic, repetición declarada por modelo): el mensaje de S1e con los cambios de la A15 §3 y ninguno más"]
    return dict(msg, procedencia=proc)


# S1f (enmienda A21, 8-dic, 12:01; Renxi: la puerta calculada con el error de localización): el mensaje de S1e (el de E0,
# aa2611ab…: mensaje_c3_s1e) con estos cambios y ninguno más. La viñeta y la sección «Measurement error», LITERALES de la A21
# §4 (la sección, con las cifras del fichero fijado del error, comprobadas contra el literal); en la herramienta, los dos
# campos de la A21 §3, los mínimos de esta regla (12 en la región, 1 permitido) y una frase por el código nuevo (nuestro); la
# suficiencia de v1, con el número de esta regla (el de la A15 §3 para v1: al menos uno permitido; v1 no añade región).
VINETA_S1F_A21 = ('Stability on the S1 events, required: the meta-parameter that you add marks a region, the events in the '
                  'table that satisfy its "yes_si", whatever "validez" says. None of the events of that region may be a '
                  'failure (no false positive), and the region must hold at least 12 events. The region must also keep a '
                  'margin: for the readings listed in the section «Measurement error», code moves the values of every failure '
                  'in the table by up to twice their error, in any combination, and no failure may then satisfy your "yes_si" '
                  'for any such move. Every event that is permitted to cross must be in that region, and at least one event '
                  'must be permitted to cross. The stability has to come from the distinction that you add: if no failure '
                  'were permitted to cross even with your meta-parameter "yes" in every event, the answer is rejected. A safe '
                  'success that is left out or stopped is not penalised (a false negative does not count).')
SECCION_S1F_A21 = ("Measurement error (root mean square of the reading minus the simulator's ground truth, on the 318 events of "
                   "the table): d 0.0170 m; l 0.0143 m; theta_deg 0.9374 degrees; holgura_izq_m 0.0640 m; holgura_der_m "
                   "0.1144 m. No error is used for the other readings.")
CODIGO_S1F_A21 = (' The code "fallo_en_el_margen" means that a failure of the table satisfies the "yes_si" of the meta-parameter '
                  'that you add after one move of the readings listed in the section «Measurement error», each by up to twice '
                  'its error.')
CAMBIOS_S1F_A21 = [                                                # (vieja, nueva) en el sistema de S1e
    ("- " + VINETA_S1E_A13, "- " + VINETA_S1F_A21),                                                    # A21 §4, literal
    ('"fallos_en_zona" (the failures among them), "fallos_con_yes_siempre"',                          # nuestro (A21 §3)
     '"fallos_en_zona" (the failures among them), "fallos_en_el_margen" (the failures that one move of the readings listed '
     'in the section «Measurement error», each by up to twice its error, puts inside the region), '
     '"fallos_fuera_solo_por_lectura_sin_error" (the failures that stay outside the margin only because of a reading for '
     'which no error is used: they would enter if the readings that the "yes_si" uses and that have no error could move '
     'freely), "fallos_con_yes_siempre"'),
    ('"minimo_permitidos" (the minimum of 22)',                                                         # nuestro (esta regla)
     '"minimo_zona" (the minimum of 12 events in the region), "minimo_permitidos" (the minimum of 1 event permitted to '
     'cross)'),                                                    # el 12 de la A21; la A22 lo pasa a 16 (CAMBIOS_S1F_A22)
    (CODIGO_S1E_A14, CODIGO_S1E_A14 + CODIGO_S1F_A21),                                                  # nuestro (A21 §1)
]
CAMBIO_S1F_A21_USUARIO = (CAMBIO_S1E_A11_USUARIO[1], CAMBIO_S1E_A15_USUARIO[1])   # la suficiencia de v1, con esta regla
ANCLA_SECCION_S1F = "\n\nReturn one JSON object in the format specified."


def seccion_error_s1f():
    """La sección «Measurement error» (A21 §4), con las cifras del fichero fijado del error (comun/margen.carga_error, por su
    huella), que tienen que dar el literal de la A21."""
    import importlib
    M_ = importlib.import_module("comun.margen")
    err = M_.carga_error()
    cifras = {"d": "%.4f" % err["d"], "l": "%.4f" % err["l"], "theta_deg": "%.4f" % err["theta_deg"],
              "holgura_izq_m": "%.4f" % err["holgura_izq_m"], "holgura_der_m": "%.4f" % err["holgura_der_m"]}
    texto = ("Measurement error (root mean square of the reading minus the simulator's ground truth, on the %d events of the "
             "table): d %s m; l %s m; theta_deg %s degrees; holgura_izq_m %s m; holgura_der_m %s m. No error is used for the "
             "other readings." % (E.N_EVENTOS_S1, cifras["d"], cifras["l"], cifras["theta_deg"], cifras["holgura_izq_m"],
                                  cifras["holgura_der_m"]))
    if texto != SECCION_S1F_A21:
        raise ErrorMontaje("la sección «Measurement error» con las cifras del fichero fijado no es la literal de la A21")
    return texto


def _mensaje_c3_s1f_a21(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1f hasta la A21 (§4; el de d4422d1b…): el mensaje de S1e (mensaje_c3_s1e, el de E0) con los cambios de la A21 y
    ninguno más: la viñeta y la sección «Measurement error» (un tramo de DATOS del usuario, justo tras la tabla de eventos),
    literales; en la herramienta, sus dos campos, los mínimos de entonces y el código nuevo; y la suficiencia de v1 con el
    número de esta regla."""
    msg = mensaje_c3_s1e(suficiencia, conflicto, sha_suficiencia, sha_conflicto)
    lee_fijado(RONDA / E.ENMIENDA_A21[0], E.ENMIENDA_A21[1], "la enmienda %s" % E.ENMIENDA_A21[0])
    s = msg["sistema"]
    for vieja, nueva in CAMBIOS_S1F_A21:
        if s.count(vieja) != 1 or nueva in s:
            raise ErrorMontaje("el mensaje de S1e no tiene una sola vez «%s…» (A21 §4)" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    proc = copy.deepcopy(msg["procedencia"])
    u = sustituye_usuario(msg, proc, *CAMBIO_S1F_A21_USUARIO)
    seccion = seccion_error_s1f()
    if u.count(ANCLA_SECCION_S1F) != 1 or not u.endswith(ANCLA_SECCION_S1F):
        raise ErrorMontaje("el usuario de S1e no acaba en «Return one JSON object…»: no se sabe dónde va la sección")
    ini = len(u) - len(ANCLA_SECCION_S1F) + 2
    u = u[:len(u) - len(ANCLA_SECCION_S1F)] + "\n\n" + seccion + ANCLA_SECCION_S1F
    tramos = proc.get("tramos_datos_usuario", [])
    if any(t["fin"] > ini for t in tramos):
        raise ErrorMontaje("un tramo de datos después de donde va la sección «Measurement error»")
    proc["tramos_datos_usuario"] = tramos + [{"que": "error_medido", "clase": "S1", "ini": ini, "fin": ini + len(seccion)}]
    if u[ini:ini + len(seccion)] != seccion:
        raise ErrorMontaje("el tramo de la sección «Measurement error» no casa")
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A21[0]: E.ENMIENDA_A21[1],
                                                 "error_medido_S1": E.ERROR_MEDIDO_S1[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1f (enmienda A21 §4): «%s» → «%s»" % (v_[:70], n_[:70]) for v_, n_ in CAMBIOS_S1F_A21 + [CAMBIO_S1F_A21_USUARIO]] + [
        "S1f (enmienda A21 §4): la sección de datos «Measurement error», tras la tabla de eventos (tramo «error_medido»)"]
    ts, tu = estima_tokens(s), estima_tokens(u)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s), usuario=len(u))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, usuario=tu, total=ts + tu)
    return dict(msg, sistema=s, usuario=u, mensaje_sha=huella_mensaje(s, u), procedencia=proc)


# S1f con la enmienda A22 §5 (8-dic, 14:01): el mensaje de la A21 con estos cambios y ninguno más. Los literales de la A22; los
# números salen de comun/entradas (MIN_ZONA_S1F y MAX_CONDICIONES_HECHO_S1F, 16 los dos) y tienen que dar esos literales.
FRASES_S1F_A22 = ('A "lin" with "abs" may only ask that the absolute value stay below a bound ("<" or "<="): asking that it '
                  'exceed a bound describes two separate zones. The "yes_si" holds at most %d conditions ("cmp", "lin" or '
                  '"box").' % E.MAX_CONDICIONES_HECHO_S1F)
CODIGO_S1F_A22 = (' The code "hecho_demasiado_grande" means that the "yes_si" of the meta-parameter that you add holds more '
                  'than %d conditions.' % E.MAX_CONDICIONES_HECHO_S1F)
VINETA_S1F = VINETA_S1F_A21.replace("at least 12 events", "at least %d events" % E.MIN_ZONA_S1F)
CAMBIOS_S1F_A22 = [                                                # (vieja, nueva) en el sistema de la A21
    ("- " + VINETA_S1F_A21, "- " + VINETA_S1F),                                                        # A22 §5: el 16
    (FRASE_S1E_A13 + " " + FRASE_S1E_A14, FRASE_S1E_A13 + " " + FRASE_S1E_A14 + " " + FRASES_S1F_A22),  # A22 §5, literal
    (CODIGO_S1E_A14 + CODIGO_S1F_A21, CODIGO_S1E_A14 + CODIGO_S1F_A22 + CODIGO_S1F_A21),            # A22 §5, literal
    ('"minimo_zona" (the minimum of 12 events in the region)',                                       # A22 §5: el 16
     '"minimo_zona" (the minimum of %d events in the region)' % E.MIN_ZONA_S1F),
    ('"fallos_en_el_margen" (the failures that one move of the readings listed in the section «Measurement error», each by up '
     'to twice its error, puts inside the region)',                                                     # A22 §5, literal
     '"fallos_en_el_margen" (the failures outside the region that one move of the readings listed in the section «Measurement '
     'error», each by up to twice its error, puts inside it; null if an earlier check fails)'),
    ('they would enter if the readings that the "yes_si" uses and that have no error could move freely)',  # A22 §5, literal
     'they would enter if the readings that the "yes_si" uses and that have no error could move freely; null if an earlier '
     'check fails)'),
]


def mensaje_c3_s1f(suficiencia, conflicto, sha_suficiencia=None, sha_conflicto=None):
    """S1f (A21 §4 y A22 §5): el de la A21 (_mensaje_c3_s1f_a21) con los cambios de la A22 y ninguno más. Los números de la
    viñeta y de la herramienta son parámetros de comun/entradas: si no dan el literal de la A22, no se monta."""
    if VINETA_S1F.count("at least %d events" % E.MIN_ZONA_S1F) != 1 or (E.MIN_ZONA_S1F, E.MAX_CONDICIONES_HECHO_S1F) != (16, 16):
        raise ErrorMontaje("la viñeta o el límite de S1f no son los de la A22 (el mínimo de la región de comun/entradas es %s "
                           "y el límite, %s)" % (E.MIN_ZONA_S1F, E.MAX_CONDICIONES_HECHO_S1F))
    msg = _mensaje_c3_s1f_a21(suficiencia, conflicto, sha_suficiencia, sha_conflicto)
    lee_fijado(RONDA / E.ENMIENDA_A22[0], E.ENMIENDA_A22[1], "la enmienda %s" % E.ENMIENDA_A22[0])
    s = msg["sistema"]
    for vieja, nueva in CAMBIOS_S1F_A22:
        if s.count(vieja) != 1 or nueva in s:
            raise ErrorMontaje("el mensaje de S1f (A21) no tiene una sola vez «%s…» (A22 §5)" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    proc = copy.deepcopy(msg["procedencia"])
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A22[0]: E.ENMIENDA_A22[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S1f (enmienda A22 §5): «%s» → «%s»" % (v_[:70], n_[:70]) for v_, n_ in CAMBIOS_S1F_A22]
    ts = estima_tokens(s)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, total=ts + proc["tokens_estimados"]["usuario"])
    return dict(msg, sistema=s, mensaje_sha=huella_mensaje(s, msg["usuario"]), procedencia=proc)


def mensaje_resultado_herramienta(resultado, n, maximo):
    """El mensaje de usuario con el resultado de la herramienta (comun/herramienta_s1.evalua) de la evaluación n de maximo; tras
    la última, la petición de la respuesta final. Sólo el JSON del resultado: nada más del código ni del modelo."""
    texto = RESULTADO_HERRAMIENTA % (n, maximo, json.dumps(resultado, ensure_ascii=False))
    return texto + ("\n" + PIDE_FINAL if n >= maximo else "")


# La tanda S3 con la enmienda A16 §1 (7-dic, 15:57): el párrafo de las cinco respuestas y la viñeta de estabilidad en S3,
# literales; la frase de cómo se admite después la calibración, (d), con la regla de la A16 §2 (nuestra). Nada más.
PARRAFO_S3_A16 = ("This same request is answered five times, independently. The first answer that passes every check is used. "
                  "The others that pass are remembered, in order, for later iterations. If none of the five passes, five more "
                  "answers are requested and the same rule applies to the ten; if none passes, there is no calibration of this "
                  "class.")
VINETA_S3_A16 = ('Stability on the S3 events, required: the meta-parameter that v2 added marks a region, the S3 events in the '
                 'table that satisfy its "yes_si" in your calibration, whatever "validez" says. None of the events of that '
                 'region may be a failure (no false positive), and at least one of them must be a safe success. A safe '
                 'success that is left out is not penalised.')
D_S3_A16 = ("- (d): after the calibration, on %d new trials, at least %d of the trials must cross, and none of the crossings "
            "may be a failure; a trial that ends without crossing is not penalised." % (E.N_ENSAYOS, E.MIN_CRUCES_S3))


def cambios_s3_a16(sistema):
    """(vieja, nueva) en el sistema de la tanda S3 (la plantilla de antes de la A16), cada una una sola vez."""
    i = sistema.index("This same request is answered five times, independently. The answers that pass the checks")
    j = sistema.index("otherwise there is no calibration.", i) + len("otherwise there is no calibration.")
    k = sistema.index("- (d): after the calibration, on ")
    d_viejo = sistema[k:sistema.index("\n", k)]
    return [(sistema[i:j], PARRAFO_S3_A16),                                                          # A16, literal
            ("- The agreement of the calibration with the S3 events is reported.",                       # A16, literal
             "- " + VINETA_S3_A16 + "\n- The agreement of the calibration with the S3 events is reported."),
            (d_viejo, D_S3_A16)]                                                                         # A16 §2, nuestro


def _mensaje_c3_s3_antes_a16(v2, sha_v2):
    """La calibración de S3 de antes de la A16: SÓLO los campos estructurados de v2, sin nada de c_S1."""
    ent = lee_entradas()
    v1, _, _ = liberacion_v1()
    evs, sha_ev = carga_eventos("S3")
    bloque, csvs = bloque_eventos([("S3", evs)])
    vs = dict(_gramaticas(), THETA=_num(E.THETA), RHO=_num(E.RHO), N_ENSAYOS=str(E.N_ENSAYOS),
              ANCLAJE=anclaje_texto("S3", v2), PORCENTAJE=porcentaje_texto(), MARGEN=margen_texto("S3"),
              PASOS=pasos_texto("S3"))
    vu = {"LIBERACION": CC.canon(campos_estructurados(v2, v1)), "DECLARACION": ent["declaraciones"]["S3"],
          "CAPACIDADES": ent["capacidades"]["S3"], "ATRIBUCION": ent["atribucion"],
          "VARIABLES": ", ".join(E.VARIABLES_CLASE["S3"]), "EVENTOS": bloque}
    usadas = dict(ent["usadas"], **{"eventos_S3.jsonl": sha_ev, "liberacion_v2": sha_v2})
    trans = ent["transformaciones"] + [TABLA_COMPRIMIDA, "liberación v2: JSON canónico de sus campos estructurados; "
                                                         "significado sólo de lo que viene de v1"]
    return _monta("c3_s3", vs, vu, usadas, trans, [("EVENTOS", "eventos_csv", csvs)], ("S3",))


def mensaje_c3_s3(v2, sha_v2):
    """La calibración de S3 (enmienda A16): la de antes (_mensaje_c3_s3_antes_a16) con los cambios de la A16 §1 y ninguno
    más: el párrafo de las cinco respuestas y la viñeta de estabilidad en S3 (literales) y (d) con la regla de la A16 §2."""
    msg = _mensaje_c3_s3_antes_a16(v2, sha_v2)
    lee_fijado(RONDA / E.ENMIENDA_A16[0], E.ENMIENDA_A16[1], "la enmienda %s" % E.ENMIENDA_A16[0])
    s = msg["sistema"]
    cambios = cambios_s3_a16(s)
    for vieja, nueva in cambios:
        if s.count(vieja) != 1 or nueva in s:
            raise ErrorMontaje("el mensaje de S3 no tiene una sola vez «%s…» (A16)" % vieja[:60])
        s = s.replace(vieja, nueva, 1)
    proc = copy.deepcopy(msg["procedencia"])
    proc["entradas"] = dict(proc["entradas"], **{E.ENMIENDA_A16[0]: E.ENMIENDA_A16[1]})
    proc["transformaciones"] = proc["transformaciones"] + [
        "S3 (enmienda A16 §1): «%s» → «%s»" % (v_[:70], n_[:70]) for v_, n_ in cambios]
    ts = estima_tokens(s)
    proc["caracteres"] = dict(proc["caracteres"], sistema=len(s))
    proc["tokens_estimados"] = dict(proc["tokens_estimados"], sistema=ts, total=ts + proc["tokens_estimados"]["usuario"])
    return dict(msg, sistema=s, mensaje_sha=huella_mensaje(s, msg["usuario"]), procedencia=proc)


def mensaje_c3_frontera(v2, sha_v2, cal, sha_cal, peticion):
    v1, _, _ = liberacion_v1()
    _exige_peticion(peticion, "C3")
    if not isinstance(cal, dict) or cal.get("clase") != "S3":
        raise ErrorMontaje("la calibración de la frontera tiene que ser la de S3")
    base = peticion["base"]
    if set(base) != CLAVES_BASE:
        raise ErrorMontaje("base: claves %s, se esperaban %s" % (sorted(base), sorted(CLAVES_BASE)))
    if base["liberacion_sha"] not in (sha_v2, CC.huella(v2)) or base["calibracion_sha"] not in (sha_cal, CC.huella(cal)):
        raise ErrorMontaje("la base no se calculó con la liberación y la calibración fijadas")
    if base["frontera"] != peticion["frontera"]:
        raise ErrorMontaje("la frontera de la base no es la de la petición")
    if _estado_limpio(peticion["estado"]) != _estado_limpio({"lecturas": base["lecturas"], "canales": base["canales"]}):
        raise ErrorMontaje("las lecturas de la base no son las del estado de la petición")
    if set(base["g"]) != {m["nombre"] for m in v2["meta_parametros"]} \
            or set(base["estados"]) != {r["nombre"] for r in v2["roles"]}:
        raise ErrorMontaje("base: g o estados no corresponden a la liberación")
    dom = dominio_objetivo()
    vs = dict(_gramaticas(), MARGEN=margen_texto("S3"), **textos_dominio(dom))
    vu = {"LIBERACION": CC.canon(campos_estructurados(v2, v1)), "CALIBRACION": CC.canon(cal_estructurada(cal)),
          "VARIABLES": ", ".join(E.VARIABLES_CLASE["S3"]), "DICCIONARIO": diccionario_variables("S3"),
          "FRONTERA": str(peticion["frontera"]), "BASE": CC.canon(base)}
    usadas = {"liberacion_v2": sha_v2, "calibracion_S3": sha_cal, "comun/dominio_objetivo.json": huella_dominio(dom),
              "peticion": {"id": peticion["id"], "huella": CC.huella(peticion)}}
    trans = ["liberación v2: JSON canónico de sus campos estructurados; significado sólo de lo que viene de v1",
             "petición: el mensaje no lleva id, condición ni hora"]
    return _monta("c3_frontera", vs, vu, usadas, trans, [("CALIBRACION", "calibracion", None), ("BASE", "base", None)])


def mensaje_c2_frontera(peticion):
    ent = lee_entradas()
    v1, _, sha_v1 = liberacion_v1()
    _exige_peticion(peticion, "C2")
    ev1, sha1 = carga_eventos("S1")
    ev3, sha3 = carga_eventos("S3")
    bloque, csvs = bloque_eventos([("S1", ev1), ("S3", ev3)])
    vu = {"DEFINICIONES": definiciones_c2(v1),
          "DECLARACIONES": ent["declaraciones"]["S1"] + "\n" + ent["declaraciones"]["S3"],
          "CAPACIDADES": ent["capacidades"]["S1"] + "\n" + ent["capacidades"]["S3"], "ATRIBUCION": ent["atribucion"],
          "EVENTOS": bloque, "FRONTERA": str(peticion["frontera"]),
          "ESTADO": CC.canon(_estado_limpio(peticion["estado"]))}
    usadas = dict(ent["usadas"], **{"comun/liberacion_v1.json (sólo nombre, sentido y dominio)": sha_v1,
                                    "eventos_S1.jsonl": sha1, "eventos_S3.jsonl": sha3,
                                    "comun/dominio_objetivo.json": huella_dominio(ent["dominio"]),
                                    "peticion": {"id": peticion["id"], "huella": CC.huella(peticion)}})
    trans = ent["transformaciones"] + [TABLA_COMPRIMIDA,
                                       "v1 en C2: nombre, primera frase del significado y dominio de cada meta-parámetro "
                                       "de personas; sin el rol ni la frase de anclaje",
                                       "petición: el mensaje no lleva id, condición ni hora"]
    vs = {"DOMINIO_GUARDA": textos_dominio(ent["dominio"])["DOMINIO_GUARDA"]}
    return _monta("c2_frontera", vs, vu, usadas, trans, [("EVENTOS", "eventos_csv", csvs), ("ESTADO", "estado", None)],
                  ("S1", "S3"))


def _exige_peticion(p, politica):
    if not isinstance(p, dict) or set(p) != CLAVES_PETICION:
        raise ErrorMontaje("petición: claves %s, se esperaban %s" % (sorted(p) if isinstance(p, dict) else p,
                                                                     sorted(CLAVES_PETICION)))
    if p["politica"] != politica:
        raise ErrorMontaje("petición: política %r, se esperaba %s" % (p["politica"], politica))
    if isinstance(p["frontera"], bool) or p["frontera"] not in (0, 1, 2):
        raise ErrorMontaje("petición: frontera %r fuera de 0–2" % (p["frontera"],))
    if politica == "C2" and p["base"] is not None:
        raise ErrorMontaje("petición de C2 con base: C2 no ve nada de la liberación")
    if politica == "C3" and not isinstance(p["base"], dict):
        raise ErrorMontaje("petición de C3 sin base")
    _estado_limpio(p["estado"])


def mensaje_desde_peticion(peticion, liberacion=None, calibracion=None):
    """Para el relevo. `liberacion` y `calibracion` = (ruta, huella esperada); sólo hacen falta para C3."""
    if not isinstance(peticion, dict):
        raise ErrorMontaje("la petición no es un objeto")
    if peticion.get("politica") == "C2":
        return mensaje_c2_frontera(peticion)
    if peticion.get("politica") == "C3":
        if not liberacion or not calibracion:
            raise ErrorMontaje("C3 necesita la liberación y la calibración fijadas")
        v2, sha_v2 = lee_json_fijado(liberacion[0], liberacion[1], "liberación v2")
        cal, sha_cal = lee_json_fijado(calibracion[0], calibracion[1], "calibración S3")
        return mensaje_c3_frontera(v2, sha_v2, cal, sha_cal, peticion)
    raise ErrorMontaje("petición: política desconocida %r" % peticion.get("politica"))


def escribe_mensaje(msg, carpeta, nombre=None):
    """Escribe <nombre>.json (el mensaje con su huella y su procedencia) y <nombre>.txt (para leerlo). No sobrescribe un
    fichero con otro contenido."""
    carpeta = Path(carpeta)
    carpeta.mkdir(parents=True, exist_ok=True)
    nombre = nombre or "mensaje_%s" % msg["tipo"]
    salidas = {carpeta / (nombre + ".json"): json.dumps(msg, ensure_ascii=False, indent=1) + "\n",
               carpeta / (nombre + ".txt"): "=== SISTEMA ===\n%s\n\n=== USUARIO ===\n%s\n" % (msg["sistema"],
                                                                                          msg["usuario"])}
    for ruta, texto in salidas.items():
        if ruta.exists() and ruta.read_text(encoding="utf-8") != texto:
            raise ErrorMontaje("%s ya existe con otro contenido: no se sobrescribe" % ruta)
    for ruta, texto in salidas.items():
        ruta.write_text(texto, encoding="utf-8")
    return carpeta / (nombre + ".json")


def _resumen(msg, ruta):
    t = msg["procedencia"]["tokens_estimados"]
    print(json.dumps({"tipo": msg["tipo"], "fichero": str(ruta), "mensaje_sha": msg["mensaje_sha"],
                      "tokens_estimados": t["total"], "caracteres": sum(msg["procedencia"]["caracteres"].values())},
                     ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    o = sub.add_parser("c3_s1")
    o.add_argument("--suficiencia", required=True)
    o.add_argument("--sha-suficiencia", required=True)
    o.add_argument("--conflicto", required=True)
    o.add_argument("--sha-conflicto", required=True)
    o.add_argument("--salida", required=True)
    o.add_argument("--enmienda-s1b", action="store_true", help="S1b: con la instrucción de la enmienda A3")
    o.add_argument("--herramienta-s1c", action="store_true", help="S1c: S1b y la herramienta de evaluación (enmienda A4)")
    o.add_argument("--herramienta-s1d", action="store_true", help="S1d: S1c con la herramienta arreglada (enmienda A6)")
    o.add_argument("--herramienta-s1e", action="store_true", help="S1e: S1d con la estabilidad del rol (enmiendas A8–A10)")
    o.add_argument("--herramienta-s1f", action="store_true", help="S1f: S1e con el margen del error medido (enmienda A21)")
    o.add_argument("--herramienta-s1g", action="store_true",
                   help="S1g: el mensaje de S1e con los cambios de la A15 §3 y ninguno más (repetición declarada, 14-dic)")
    o = sub.add_parser("c3_s3")
    o.add_argument("--liberacion", required=True)
    o.add_argument("--sha-liberacion", required=True)
    o.add_argument("--salida", required=True)
    o = sub.add_parser("peticion")
    o.add_argument("--peticion", required=True)
    o.add_argument("--liberacion")
    o.add_argument("--sha-liberacion")
    o.add_argument("--calibracion")
    o.add_argument("--sha-calibracion")
    o.add_argument("--salida", required=True)
    a = ap.parse_args(argv)
    try:
        if a.orden == "c3_s1":
            suf, sha_suf = lee_json_fijado(a.suficiencia, a.sha_suficiencia, "suficiencia")
            res, sha = lee_json_fijado(a.conflicto, a.sha_conflicto, "conflicto")
            if sum(map(bool, (a.enmienda_s1b, a.herramienta_s1c, a.herramienta_s1d, a.herramienta_s1e, a.herramienta_s1f,
                              a.herramienta_s1g))) > 1:
                raise ErrorMontaje("--enmienda-s1b, --herramienta-s1c, --herramienta-s1d, --herramienta-s1e, --herramienta-s1f o "
                                   "--herramienta-s1g: una sola")
            hace = (mensaje_c3_s1g if a.herramienta_s1g else
                    mensaje_c3_s1f if a.herramienta_s1f else mensaje_c3_s1e if a.herramienta_s1e else
                    mensaje_c3_s1d if a.herramienta_s1d else
                    mensaje_c3_s1c if a.herramienta_s1c else mensaje_c3_s1b if a.enmienda_s1b else mensaje_c3_s1)
            _resumen(*(lambda m: (m, escribe_mensaje(m, a.salida)))(hace(suf, res, sha_suf, sha)))
        elif a.orden == "c3_s3":
            v2, sha = lee_json_fijado(a.liberacion, a.sha_liberacion, "liberación v2")
            _resumen(*(lambda m: (m, escribe_mensaje(m, a.salida)))(mensaje_c3_s3(v2, sha)))
        else:
            p = json.loads(Path(a.peticion).read_text(encoding="utf-8"))
            lib = (a.liberacion, a.sha_liberacion) if a.liberacion else None
            cal = (a.calibracion, a.sha_calibracion) if a.calibracion else None
            msg = mensaje_desde_peticion(p, lib, cal)
            nombre = "mensaje_%s_%s" % (msg["tipo"], re.sub(r"[^A-Za-z0-9_-]", "_", str(p["id"])))
            _resumen(msg, escribe_mensaje(msg, a.salida, nombre))
        return 0
    except ErrorMontaje as e:
        print("NO SE MONTA: %s" % e, file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
