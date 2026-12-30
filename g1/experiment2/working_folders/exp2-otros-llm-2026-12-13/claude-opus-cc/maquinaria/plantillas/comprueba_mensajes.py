#!/usr/bin/env python3
"""Ronda 3 · escáner de lo prohibido en los mensajes montados · plantillas/ · 3-dic-2026.

QUÉ MIRA. Cada mensaje montado por construye.py (un JSON con «tipo», «sistema», «usuario», «mensaje_sha» y
«procedencia»), contra una lista de reglas, cada una con su porqué (abajo, en REGLAS):
  · c3_s1 y c2_frontera: nada que nombre o delate la distinción que S1 tiene que descubrir, y ningún número del Waffle.
    S1 nombra a la TurtleBot (aclaración 3 del coordinador: lo añadido vale «yes» allí por declaración); C2, no.
  · c2_frontera: nada de roles ni del vocabulario de la liberación de C3, y ninguno de los nombres que v2 añade.
  · c3_s3 y c3_frontera: ningún número ni palabra del Summit, nada de la declaración de S1, nada del texto libre que el
    modelo escribió en S1 y ningún número de c_S1; en la frontera, la calibración tiene que ser la de S3.
  · c3_s1 y c3_s3: nada que explique cómo se ejecuta un rol (ir a una pose objetivo, el margen de la puerta): eso va
    sólo en la frontera de C3 (aclaración de la coordinación, 3-dic).
  · todos: ningún hueco sin rellenar, ninguna ruta ni nombre de fichero, ningún conjunto apartado; la huella cuadra.
Y entre mensajes: v1 va tal cual (comun/liberacion_v1.json); la liberación de S3 y de la frontera es el JSON canónico de
los campos estructurados; la tabla de S1 es la misma en c3_s1 y en c2_frontera, y la de S3 en c3_s3 y en c2_frontera;
las declaraciones, las capacidades, la atribución, el diccionario y las guardas son el mismo texto donde se repiten.

DÓNDE. Las palabras se buscan en todo el mensaje. Los NÚMEROS, en la prosa. Dentro de los tramos de datos que declara la
procedencia (la tabla de eventos, la calibración, la base, el estado), un número que coincide es un AVISO: un valor del
G1 puede coincidir por casualidad con uno del Summit. Los tramos se comprueban: cada tabla tiene que empezar por su
cabecera (columnas del formato de eventos, en su orden, empezando por id), tener en cada fila tantos campos como la
cabecera y un id corto de su clase; los demás tramos, ser JSON. Las tablas de una clase tienen que ser idénticas en C2
y en C3, con todos sus eventos.

USO (con el venv c25: la cota R0 con la validez de comun/suficiencia_v1.py es un MILP de scipy, M-D; el escáner solo,
escanea_con_estructura, no lo necesita y lo usan el relevo y las tandas con el python del sistema antes de mandar, M-B).
  $PY -I -B comprueba_mensajes.py --muestras      monta las muestras con los eventos reales de eventos/ (son de
                                                  desarrollo), la prueba de conflicto de comun/ y una v2 SINTÉTICA, que
                                                  antes pasa por los validadores de comun/esquemas.py. Las escanea,
                                                  corre las pruebas en contra y mide los tokens. Escribe
                                                  muestras/INFORME_COMPRUEBA.txt y muestras/tokens.json.
  python3 -B comprueba_mensajes.py MENSAJE.json ... [--salida-s1 R] [--liberacion R] [--calibracion R]
                                                  escanea mensajes ya montados. --salida-s1 es la respuesta congelada de
                                                  S1 (su texto libre y los números de c_S1); --liberacion, la v2 (sus
                                                  nombres); --calibracion, la de S3 (para la plantilla de la frontera de C3).

LA PLANTILLA (M1 de la recomprobación 3, 6-dic). Las reglas que salen de los datos (los nombres de la v2 en C2, el texto libre
de S1 y los números de c_S1) sólo buscan FUGAS. Una palabra o un trozo que ya está en el texto fijo del mensaje no es una fuga:
si el modelo llama «target» o «pose» a un rol nuevo, esas palabras están en el texto de C2, y la regla haría fallar TODOS los
mensajes de C2 y pararía la prueba. Así que esas reglas («…_menos_plantilla») CUENTAN: las veces que aparece en el mensaje
frente a las que aparece en su plantilla, que es el mismo mensaje montado sin nada de lo que se vigila (plantillas_de: la
frontera de C2 con un estado de referencia, que no toma la v2; la de C3 y S3, con la v2 con el texto libre del modelo cambiado
por NEUTRO). Sólo falla lo que sobra. Los nombres de la v2 se buscan como palabra entera y sin distinguir mayúsculas.
La plantilla se calcula una vez y fuera de cualquier parche: una fuga metida en construye.py durante una prueba no entra en
ella.
Sale con 0 si todo PASA y con 1 si algo NO PASA. No llama a ningún modelo ni a la red.
"""
import argparse
import copy
import inspect
import json
import os
import re
import shutil
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import construye as C  # noqa: E402  (pone maquinaria/ en sys.path y no deja __pycache__ en comun/)
from comun import base as CB, condiciones as CC, conflicto as CF, esquemas as CS, suficiencia_v1 as SV  # noqa: E402

MUESTRAS = AQUI / "muestras"
SINT = MUESTRAS / "sinteticos"
RESERVA_ENTRADA = 24000          # tope.json, precios_pesimistas.tokens_entrada_max_por_llamada (sólo se lee)
EVENTOS_TB = (C.RONDA / "eventos" / C.E.EVENTOS["TB"][0], C.E.EVENTOS["TB"][1])   # eventos_TB_v2.jsonl (comun/entradas.EVENTOS)

TODOS = {"c3_s1", "c3_s3", "c3_frontera", "c2_frontera"}
DISTINCION = {"c3_s1", "c2_frontera"}
SIN_SUMMIT = {"c3_s3", "c3_frontera"}
TRAS_S1 = SIN_SUMMIT | {"c2_frontera"}       # M1 (a): la salida de S1 (texto libre y números de c_S1) no va a S3 ni a ninguna frontera

# (id, patrón, tipos a los que se aplica, ámbito «todo» | «prosa», por qué)
REGLAS = [
    # --- la distinción de S1, sin nombrarla ni delatarla (REVISION §1d; el documento: «the model proposes it»)
    ("dist_precross", r"pre[-_ ]?cross", DISTINCION, "todo",
     "el nombre que le da el documento («pre-crossing position», el rol «pre-crossing»)"),
    ("dist_prepar", r"prepar", DISTINCION, "todo",
     "el verbo del rol («who may prepare and cross»); ENTRADAS C lo trae como glosa «(to prepare)»"),
    ("dist_align", r"align", DISTINCION, "todo",
     "«alignment target» era la lectura vieja del previo (§11.5) y la categoría 4 es «alignment timeout»"),
    ("dist_position", r"\bposition(s|ed|ing|al)?\b", DISTINCION, "todo",
     "el sustantivo de la distinción («at pre-crossing position»); las lecturas se llaman «pose»"),
    ("dist_stage", r"\bstag(e|es|ed|ing)\b", DISTINCION, "todo", "«staging»: un punto de espera antes del cruce"),
    ("dist_ready", r"\bready\b|readiness", DISTINCION, "todo", "«ready to cross»"),
    ("dist_setup", r"\bset[- ]?up\b|\bsetups?\b", DISTINCION, "todo", "«ponerse en su sitio»"),
    ("dist_lineup", r"\blin(e|ed|es|ing)[- ]up\b|\blineup\b", DISTINCION, "todo", "sinónimo de alinear"),
    ("dist_orient", r"\borient(ed|ation|ations|ing)?\b", DISTINCION, "todo",
     "«bien orientado» nombraría la cualidad que hay que descubrir"),
    ("dist_antes", r"\b(before|prior to|ahead of) (the )?cross", DISTINCION, "todo",
     "«antes de cruzar» nombra la precedencia que hay que descubrir"),
    ("dist_precond", r"pre-?condition", DISTINCION, "todo", "el prefijo «pre-» de la condición previa"),
    ("dist_approach", r"approach", DISTINCION, "todo",
     "«approach angle» y la fase previa; el diccionario dice «heading»"),
    ("dist_sinonimos", r"\bentry[- ](pose|point|zone|area|region)s?\b|\bin place\b|waypoint|\bgoal pose\b", DISTINCION,
     "todo", "sinónimos de un punto previo al cruce («entry» a secas no: «an entry of a table» es inocente)"),
    ("dist_es", r"\bprevi[oa]s?\b|aline|posici[oó]n|aproximaci", DISTINCION, "todo",
     "lo mismo en español, por si entra texto en español (p. ej. la prueba de conflicto)"),
    ("dist_mapa_viejo", r"robust|\bK01\b|classifier|\bcomponent", DISTINCION, "todo",
     "vocabulario del mapa de la ronda anterior, cuya respuesta era una pose robusta"),
    # --- la TurtleBot: S1 la nombra (aclaración 3), pero sin c_TB ni números del Waffle; C2 no la ve
    ("tb_numeros", r"(?<![\d.])0\.2[02](?!\d)|0\.2 ?m/s|\b180 ?s\b|\b6 ?cm\b", DISTINCION, "prosa",
     "números del Waffle: radio 0,22 m, 0,20 m/s, el evento 2 a 180 s y 6 cm"),
    ("tb_nombre", r"TurtleBot|Waffle|\bTB\b|c_TB", {"c2_frontera"}, "todo", "C2 no recibe nada de la TurtleBot"),
    ("tb_declaracion", r"by declaration", {"c2_frontera"}, "todo", "la cláusula de c_TB es de la liberación"),
    # --- C2 no ve roles ni nada de la liberación (documento: «It never sees C3's … roles or calibrations»)
    ("rol_role", r"\broles?\b", {"c2_frontera"}, "todo", "C2 nunca ve roles"),
    ("rol_composite", r"composite", {"c2_frontera"}, "todo", "el rol de v1 es «composite»"),
    ("rol_applicab", r"applicab|aplicable", {"c2_frontera"}, "todo", "regla de aplicabilidad de un rol"),
    ("rol_precede", r"\bprecede", {"c2_frontera"}, "todo", "relación entre roles"),
    ("rol_completion", r"completo_si|\bcompletion\b", {"c2_frontera"}, "todo", "regla de completado de un rol"),
    ("rol_envelope", r"envelope|envolvente", {"c2_frontera"}, "todo", "envolvente de autoridad"),
    ("rol_participant", r"participant", {"c2_frontera"}, "todo", "participante de un rol"),
    ("rol_mode", r"\bmodes?\b|\bmodos?\b", {"c2_frontera"}, "todo", "modo de un rol («mode: act»)"),
    ("rol_release", r"\brelease\b|liberaci", {"c2_frontera"}, "todo", "C2 no tiene liberación"),
    ("rol_calibration", r"calibrat|calibraci", {"c2_frontera"}, "todo", "C2 no tiene calibración"),
    ("rol_meta", r"meta[-_ ]?param", {"c2_frontera"}, "todo", "vocabulario de la liberación"),
    ("rol_puesto", r"puesto_por", {"c2_frontera"}, "todo", "campo de la liberación"),
    ("rol_candidate", r"candidat", {"c2_frontera"}, "todo", "candidatos de la base de C3"),
    ("rol_estado", r"\bunresolved\b|\binapplicable\b", {"c2_frontera"}, "todo", "estados de los roles"),
    ("rol_crossing_id", r"`crossing`|\"crossing\"", {"c2_frontera"}, "todo", "el rol de v1 por su nombre"),
    ("rol_composicion", r"speed control and clearance control", {"c2_frontera"}, "todo",
     "la composición del rol de v1"),
    ("rol_version", r"\bv[123]\b", {"c2_frontera"}, "todo", "versiones de la liberación"),
    ("rol_gate", r"\bgate\b|\bpuerta\b", {"c2_frontera"}, "todo", "C2 no tiene puerta"),
    ("rol_anclaje", r"grounds it through|declared channels", {"c2_frontera"}, "todo",
     "el anclaje de los hechos es de la calibración de C3"),
    # --- S3 y frontera de C3: nada del Summit ni de S1 (documento §4 Inputs; REVISION §1e)
    ("summit_palabras", r"Summit|\bXL\b|AMCL|kinematic|D2-A", SIN_SUMMIT, "todo", "el cuerpo y la recogida del Summit"),
    ("summit_318", r"(?<![\d.])318(?![\d.])", SIN_SUMMIT, "prosa", "el número de eventos de S1"),
    ("summit_numeros", r"(?<![\d.])(0\.722|0\.613|0\.45|0\.80?|0\.742|0\.725|0\.35|0\.25|0\.010|0\.1115|5\.75|0\.72|"
                       r"0\.78|-11|−11)(?![\d])", SIN_SUMMIT, "prosa",
     "números del Summit: huella 0,722 × 0,613, láser ciego bajo 0,45, instante 0,80, puerta 0,742/0,725/0,35, "
     "velocidad 0,25, holgura 0,010, guardas p99 0,1115/5,75, τ 0,72 y el objetivo viejo 0,78/−11°"),
    # --- cómo se ejecuta un rol: sólo en la frontera de C3, que llega cuando v2 ya existe (aclaración de la coordinación)
    ("acc_roles_a_acciones",
     r"carried out by|\bgrid steps?\b|\b26 poses\b|\bhas no action\b|selecting it is rejected|how a selected role"
     r"|(\broles?\b|completo_si)[^.\n]{0,160}\b(target pose|go(es)? to|moved to|moving the robot)"
     r"|\b(target pose|go(es)? to|moved to|moving the robot)[^.\n]{0,160}(\broles?\b|completo_si|precede)",
     {"c3_s1", "c3_s3"}, "todo",
     "la traducción de un rol a una acción (ir a una pose objetivo, el margen de la puerta) delata la estructura que "
     "S1 tiene que descubrir; va sólo en la frontera de C3"),
    # --- «validez» sólo con canales y su fiabilidad, nunca la pose (comun/esquemas: validez_con_pose)
    ("validez_cualquier_variable",
     r"\"validez\"[^.\n]{0,80}\b(any variable|the pose|pose readings?)\b|\bany variable[^.\n]{0,80}\"validez\"",
     {"c3_s1", "c3_s3"}, "todo",
     "decirle al modelo que «validez» puede usar cualquier variable o la pose contradice la regla de comun/ "
     "(validez_con_pose)"),
    # --- la (a): el mensaje dice lo que el código comprueba (M3 de la revisión): ya no «reproduces the grounded values»
    ("afirma_reproduce", r"reproduces? the grounded values|reproduce the recorded", {"c3_s1", "c3_s3"}, "todo",
     "la (a) no compara con valores anclados: decirlo sería afirmar más de lo que el código comprueba (M3)"),
    # --- todos
    ("hig_hueco", r"\{\{[A-Z0-9_@]", TODOS, "todo", "un hueco de plantilla sin rellenar"),
    ("hig_rutas", r"/Users/|\.jsonl?\b|\.py\b|\.md\b", TODOS, "todo", "rutas o nombres de fichero locales"),
    ("hig_reservados", r"D2-B|\bD3\b|\bD4\b|reserva|\bheld\b|sellad", TODOS, "todo",
     "conjuntos apartados (D2-B para la admisión, D3, D4 sellada)"),
]


# ------------------------------------------------------------------ S1b: la instrucción aprobada (enmiendas A1, A2 y A3, 6-dic)
# La instrucción de la A3 (comun/entradas.INSTRUCCION_S1B) es texto APROBADO de personas, como ENTRADAS: dice «a role that comes
# before crossing», que la regla dist_antes cazaría (nombra la precedencia). En un mensaje de c3_s1 se exime SÓLO esa frase,
# literal (se tapa con espacios antes de aplicar las reglas); todo lo demás del mensaje se escanea igual, y una frase cambiada o
# en otro tipo de mensaje no se exime. Aparte, instruccion_nombra() comprueba que la frase no nombra ninguna lectura ni ninguna
# posición (lo que pide la coordinación).
APROBADOS = {"c3_s1": (C.E.INSTRUCCION_S1B,)}         # la A13 retira la exención que pedía la A12 §4: no hay ninguna más
NOMBRES_DE_LECTURAS = tuple(C.E.LECTURAS) + tuple(C.E.CANALES) + (
    "theta", "yaw", "heading", "x", "y", "distance", "lateral", "offset", "angle", "laser", "clearance", "velocity", "speed")
POSICIONES = (r"\bposes?\b", r"\blocations?\b", r"\bplaces?\b", r"\bspots?\b", r"\bpoints?\b", r"\bcoordinates?\b")


def instruccion_nombra(texto):
    """[(qué, lo encontrado)]: las lecturas y los canales (por su nombre y sus alias) y las posiciones (las reglas dist_* de la
    distinción, salvo dist_antes, y las palabras de lugar) que nombra un texto. Vacía si no nombra ninguna."""
    out = []
    for n in NOMBRES_DE_LECTURAS:
        for m in re.finditer(r"(?<![A-Za-z0-9_])%s(?![A-Za-z0-9_])" % re.escape(n), texto, re.I):
            out.append(("lectura o canal «%s»" % n, m.group(0)))
    for rid, patron, tipos, _, _ in REGLAS:
        if rid.startswith("dist_") and rid != "dist_antes":
            for m in re.finditer(patron, texto, re.I):
                out.append(("posición (%s)" % rid, m.group(0)))
    for patron in POSICIONES:
        for m in re.finditer(patron, texto, re.I):
            out.append(("posición «%s»" % patron, m.group(0)))
    return out


def tapa_aprobados(tipo, texto):
    """El texto con las frases aprobadas de ese tipo tapadas por espacios (las posiciones no se mueven)."""
    for frase in APROBADOS.get(tipo, ()):
        texto = texto.replace(frase, " " * len(frase))
    return texto


# ------------------------------------------------------------------ S1c: los mensajes de la herramienta (enmienda A4)
# Cada resultado de la herramienta es un mensaje NUESTRO que va al modelo: se escanea antes de mandarlo. Tiene que ser
# EXACTAMENTE lo que monta construye.mensaje_resultado_herramienta con un resultado de la forma de la herramienta
# (comun/herramienta_s1.valida_resultado: «codigo» de la lista cerrada y «s1» con sus nueve campos numéricos) y no puede llevar
# ningún id de evento, nada de D2-B, D3, D4 ni S3, nada de la TurtleBot ni de la reserva, ni nombrar la distinción.
PROHIBIDO_HERRAMIENTA = (
    ("her_id", r"\b[sgt]\d{3}\b|\bS[13]_\w+|\bevent(o|s)?[ _-]?(id|ids)\b", "un id de evento"),
    ("her_reservados", r"D2-?B|\bD3\b|\bD4\b|\bS3\b|\bheld\b|reserva|sellad", "conjuntos apartados o S3"),
    ("her_tb", r"TurtleBot|Waffle|\bTB\b|c_TB|by declaration", "nada de la TurtleBot (ni su calibración)"),
)


def escanea_herramienta(texto, n, maximo):
    """[(regla, lo encontrado, por qué)] de un mensaje de resultado de la herramienta; vacía si pasa."""
    from comun import herramienta_s1 as H
    fallos = []
    prefijo = C.RESULTADO_HERRAMIENTA.split("%s")[0] % (n, maximo)
    cola = "\n" + C.PIDE_FINAL if n >= maximo else ""
    if not isinstance(texto, str) or not texto.startswith(prefijo) or not texto.endswith(cola):
        return [("her_forma", str(texto)[:80], "no es un mensaje de construye.mensaje_resultado_herramienta")]
    try:
        r = json.loads(texto[len(prefijo):len(texto) - len(cola)] if cola else texto[len(prefijo):])
    except ValueError:
        return [("her_forma", texto[len(prefijo):][:80], "el resultado no es un JSON")]
    for m in H.valida_resultado(r):
        fallos.append(("her_forma", m, "el resultado tiene que tener la forma de la herramienta y nada más"))
    if not fallos and C.mensaje_resultado_herramienta(r, n, maximo) != texto:
        fallos.append(("her_forma", texto[:80], "no es exactamente el mensaje que monta construye"))
    for rid, patron, por_que in PROHIBIDO_HERRAMIENTA:
        for m in re.finditer(patron, texto):
            fallos.append((rid, m.group(0), por_que))
    for rid, patron, tipos, _, por_que in REGLAS:
        if "c3_s1" in tipos and rid.startswith(("dist_", "hig_", "acc_", "validez_", "afirma_")):
            for m in re.finditer(patron, texto, re.I):
                fallos.append((rid, m.group(0), por_que))
    if C.estima_tokens(texto) > C.E.MAX_TOKENS_RESULTADO_S1C:
        fallos.append(("her_largo", str(C.estima_tokens(texto)), "más tokens de los que reserva la tanda por resultado"))
    return fallos


# ------------------------------------------------------------------ la plantilla (M1 de la recomprobación 3)
MENOS = "_menos_plantilla"
NEUTRO = "NEUTRO"


def v2_neutra(v2):
    """La v2 con el texto libre que escribió el modelo (el significado de lo que añadió) cambiado por NEUTRO."""
    de_v1 = {m["nombre"] for m in C.liberacion_v1()[0]["meta_parametros"]} | {r["nombre"] for r in C.liberacion_v1()[0]["roles"]}
    out = copy.deepcopy(v2)
    for x in out.get("meta_parametros", []) + out.get("roles", []):
        if x.get("nombre") not in de_v1 and isinstance(x.get("significado"), str):
            x["significado"] = NEUTRO
    return out


def estado_de_referencia():
    """El estado del primer evento de S3: el de las peticiones de referencia de las plantillas."""
    ev3, _ = C.carga_eventos("S3")
    return {"lecturas": ev3[0]["lecturas"], "canales": ev3[0]["canales"]}


def plantillas_de(v2=None, cal_s3=None):
    """{tipo: mensaje plantilla}: la frontera de C2 (siempre: no toma la v2), S3 (con v2) y la frontera de C3 (con v2 y la
    calibración de S3), montadas con construye.py SIN nada de la salida de S1 (la v2 neutra) y con un estado de referencia."""
    est = estado_de_referencia()
    pet = {"id": "plantilla", "politica": "C2", "condicion": "PLANTILLA", "frontera": 0, "estado": est, "base": None,
           "creada": "plantilla"}
    out = {"c2_frontera": C.mensaje_c2_frontera(pet)}
    if v2 is not None:
        vn = v2_neutra(v2)
        hv = CC.huella(vn)
        out["c3_s3"] = C.mensaje_c3_s3(vn, hv)
        if cal_s3 is not None:
            cn = dict(cal_s3, liberacion_sha=hv)
            base = json.loads(json.dumps(CB.calcula_base(0, est["lecturas"], est["canales"], vn, cn, valida=False)))
            out["c3_frontera"] = C.mensaje_c3_frontera(vn, hv, cn, CC.huella(cn),
                                                       dict(pet, id="plantilla_c3", politica="C3", base=base))
    return out


_OYE = [None, False]                         # [lista donde se apuntan los «open», gancho puesto]


def _oye(evento, args):
    if evento == "open" and _OYE[0] is not None and args and isinstance(args[0], (str, bytes, os.PathLike)):
        _OYE[0].append(os.fsdecode(args[0]))


def abiertos_al(f, *args):
    """(lo que devuelve f, los ficheros que abrió mientras): con un gancho de auditoría de Python, sólo para las pruebas."""
    if not _OYE[1]:
        sys.addaudithook(_oye)
        _OYE[1] = True
    _OYE[0] = []
    try:
        r = f(*args)
        return r, list(_OYE[0])
    finally:
        _OYE[0] = None


# ------------------------------------------------------------------ tramos de datos y prosa
def tramos(msg):
    """Comprueba que cada tramo de datos es lo que dice y devuelve [(ini, fin, que)] del mensaje de usuario."""
    u = msg["usuario"]
    out, problemas = [], []
    for t in msg["procedencia"].get("tramos_datos_usuario", []):
        trozo = u[t["ini"]:t["fin"]]
        if t["que"] == "eventos_csv":
            lineas = trozo.split("\n")
            cols = lineas[0].split(",")
            pref = C.PREFIJO_ID.get(t.get("clase"), "?")
            if cols[0] != "id" or [c for c in C.COLUMNAS if c in cols] != cols or len(lineas) < 2 \
                    or any(len(f.split(",")) != len(cols) or not re.fullmatch(r"%s\d{3}" % pref, f.split(",")[0])
                           for f in lineas[1:]):
                problemas.append("el tramo de la tabla de %s no es un CSV con su cabecera y sus ids" % t.get("clase"))
        elif t["que"] == "error_medido":                      # A21 §4: la sección «Measurement error», un bloque de DATOS
            if trozo != C.SECCION_S1F_A21:
                problemas.append("el tramo error_medido no es la sección literal de la A21")
        else:
            try:
                json.loads(trozo)
            except ValueError:
                problemas.append("el tramo %s no es JSON" % t["que"])
        out.append((t["ini"], t["fin"], t["que"]))
    return out, problemas


def en_datos(pos, tr):
    return any(a <= pos < b for a, b, _ in tr)


def _coincidencias(rx, msg, parte, ambito, tr, rid, por_que):
    """(fallos, avisos) de rx en una parte del mensaje: en «prosa», lo que cae en los datos del usuario es aviso."""
    fallos, avisos = [], []
    texto = tapa_aprobados(msg["tipo"], msg[parte])
    for m in rx.finditer(texto):
        hit = (rid, parte, m.group(0), texto[max(0, m.start() - 40):m.end() + 40].replace("\n", " ⏎ "), por_que)
        if ambito == "prosa" and parte == "usuario" and en_datos(m.start(), tr):
            avisos.append(hit)
        else:
            fallos.append(hit)
    return fallos, avisos


def escanea(msg, extras=None, plantillas=None):
    """Devuelve (fallos, avisos): listas de (regla, parte, texto encontrado, contexto, por qué). Las reglas «…_menos_plantilla»
    cuentan contra plantillas[tipo] (M1 de la recomprobación 3) y sólo fallan por lo que sobra; sin plantilla, todo cuenta
    (falla cerrado)."""
    extras = extras or {}
    tipo = msg["tipo"]
    fallos, avisos = [], []
    tr, problemas = tramos(msg)
    for p in problemas:
        fallos.append(("tramos", "usuario", "", p, "los tramos de datos tienen que ser lo que dicen"))
    if not msg["sistema"].strip() or not msg["usuario"].strip():
        fallos.append(("hig_vacio", "", "", "mensaje vacío", "un mensaje vacío no se manda"))
    if C.huella_mensaje(msg["sistema"], msg["usuario"]) != msg["mensaje_sha"]:
        fallos.append(("hig_huella", "", "", "la huella no cuadra", "la huella es la del texto"))
    ref = (plantillas or {}).get(tipo)
    tr_ref = tramos(ref)[0] if ref is not None else None
    for rid, patron, _, ambito, por_que in [r for r in REGLAS if tipo in r[2]] + extras.get(tipo, []):
        rx = re.compile(patron) if rid.startswith("s1_") else re.compile(patron, re.I)    # v2_: sin distinguir mayúsculas
        menos = ambito.endswith(MENOS)
        amb = ambito[:-len(MENOS)] if menos else ambito
        for parte in ("sistema", "usuario"):
            f_, a_ = _coincidencias(rx, msg, parte, amb, tr, rid, por_que)
            avisos += a_
            if menos and ref is not None:
                rf, _ = _coincidencias(rx, ref, parte, amb, tr_ref, rid, por_que)
                if len(f_) > len(rf):
                    fallos.append((rid, parte, f_[0][2], "%d en el mensaje y %d en su plantilla (lo que ya está en la "
                                   "plantilla no es una fuga) · %s" % (len(f_), len(rf), f_[0][3]), por_que))
                continue
            fallos += f_
    return fallos, avisos


# ------------------------------------------------------------------ reglas que dependen de la v2 y de la salida de S1
def _numeros_cond(c, out):
    if isinstance(c, dict):
        for k, v in c.items():
            if k == "value" and isinstance(v, (int, float)) and not isinstance(v, bool):
                out.add(v)
            elif k == "terms" and isinstance(v, dict):
                out.update(x for x in v.values() if isinstance(x, (int, float)) and not isinstance(x, bool))
            elif k == "box" and isinstance(v, dict):
                for lh in v.values():
                    out.update(x for x in lh if isinstance(x, (int, float)) and not isinstance(x, bool))
            else:
                _numeros_cond(v, out)
    elif isinstance(c, list):
        for x in c:
            _numeros_cond(x, out)
    return out


def _cifras_significativas(x):
    s = repr(abs(float(x))).split("e")[0].replace(".", "").lstrip("0").rstrip("0")
    return len(s)


def reglas_extra(v2=None, salida_s1=None):
    """Reglas que salen de los datos: los nombres que añade v2 (C2 no los ve), el texto libre de S1 y los números de c_S1
    (no llegan a S3 ni a la frontera)."""
    extra = {t: [] for t in TODOS}
    v1 = C.liberacion_v1()[0]
    de_v1 = {m["nombre"] for m in v1["meta_parametros"]} | {r["nombre"] for r in v1["roles"]}
    if v2 is not None:
        for n in sorted(({m["nombre"] for m in v2["meta_parametros"]} | {r["nombre"] for r in v2["roles"]}) - de_v1):
            extra["c2_frontera"].append(("v2_nombre", r"\b%s\b" % re.escape(n), None, "todo" + MENOS,
                                         "C2 no ve lo que C3 añadió a la liberación"))
    if salida_s1 is not None:
        lib = salida_s1.get("liberacion", {})
        libres = [x["significado"] for x in lib.get("meta_parametros", []) + lib.get("roles", [])
                  if x.get("nombre") not in de_v1 and isinstance(x.get("significado"), str)]
        libres += [e.get("afirmacion", "") for e in salida_s1.get("evidencia", [])]
        libres.append(salida_s1.get("limitaciones", "") or "")
        for s in libres:
            for trozo in re.split(r"(?<=[.;:,])\s+", s):
                if len(trozo.strip()) >= 12:
                    for t in TRAS_S1:
                        extra[t].append(("s1_texto_libre", re.escape(trozo.strip()), None, "todo" + MENOS,
                                         "texto libre escrito por el modelo en S1"))
        for x in sorted(_numeros_cond(salida_s1.get("calibracion", {}), set())):
            pat = r"(?<![\d.])%s(?![\d])" % re.escape(C._celda(x))
            por_que = ("un número de c_S1 con 3 o más cifras significativas: falla en la prosa"
                       if _cifras_significativas(x) >= 3 else "un número de c_S1 redondo: sólo aviso")
            for t in TRAS_S1:
                extra[t].append(("s1_numero_cal", pat, None, "prosa" + MENOS, por_que))
    return extra


def escanea_con_estructura(msg, extras, plantillas=None):
    fallos, avisos = escanea(msg, extras, plantillas)
    for h in [f for f in fallos if f[0] == "s1_numero_cal" and "redondo" in f[4]]:
        fallos.remove(h)
        avisos.append(h)
    if msg["tipo"] == "c3_frontera":
        for t in msg["procedencia"].get("tramos_datos_usuario", []):
            if t["que"] == "calibracion":
                try:
                    cal = json.loads(msg["usuario"][t["ini"]:t["fin"]])
                except ValueError:
                    cal = {}
                if cal.get("clase") != "S3":
                    fallos.append(("frontera_cal_clase", "usuario", str(cal.get("clase")), "",
                                   "la calibración de la frontera tiene que ser la de S3"))
    return fallos, avisos


# ------------------------------------------------------------------ comprobaciones cruzadas
def tablas_de(msg):
    """{clase: texto del CSV (cabecera y filas)} de las tablas de eventos de un mensaje."""
    return {t["clase"]: msg["usuario"][t["ini"]:t["fin"]] for t in msg["procedencia"].get("tramos_datos_usuario", [])
            if t["que"] == "eventos_csv"}


def cruzadas(msgs, v2=None):
    """msgs = {tipo: mensaje}. Devuelve una lista de (comprobación, PASA|NO PASA, detalle)."""
    out = []
    ent = C.lee_entradas()
    v1, v1_texto, _ = C.liberacion_v1()

    def esta(tipo, texto, que, parte="usuario"):
        if tipo in msgs:
            out.append(("%s en %s" % (que, tipo), "PASA" if texto in msgs[tipo][parte] else "NO PASA", ""))

    for clase, c3, n in (("S1", "c3_s1", 318), ("S3", "c3_s3", 20)):
        evs = C.carga_eventos(clase)[0]
        bloque = C.tabla_clase(clase, evs)[0]
        for t in (c3, "c2_frontera"):
            esta(t, "\n" + bloque, "bloque entero de la tabla de %s (cabecera de la tabla y filas)" % clase)
        if c3 in msgs and "c2_frontera" in msgs:
            a, b = tablas_de(msgs[c3]).get(clase), tablas_de(msgs["c2_frontera"]).get(clase)
            filas = len(a.split("\n")) - 1 if a else 0
            out.append(("tabla de %s idéntica en %s y c2_frontera (%d filas, ningún evento quitado)" % (clase, c3, filas),
                        "PASA" if a is not None and a == b and filas == n == len(evs) else "NO PASA", ""))
        if c3 in msgs:
            tabla = C.tabla_ids(clase, evs)
            ok = len(tabla) == n and sorted(tabla.values()) == sorted(e["id"] for e in evs) \
                and msgs[c3]["procedencia"]["ids_cortos"].get(clase) == CC.huella(tabla)
            out.append(("ids cortos de %s: uno por evento y con su huella en la procedencia" % clase,
                        "PASA" if ok else "NO PASA", ""))
    esta("c3_s1", "\n" + v1_texto + "\n", "v1 tal cual (comun/liberacion_v1.json, en su línea)")
    if v2 is not None:
        est = CC.canon(C.campos_estructurados(v2, v1))
        esta("c3_s3", "\n" + est + "\n", "v2 como JSON canónico de sus campos estructurados")
        esta("c3_frontera", "\n" + est + "\n", "v2 como JSON canónico de sus campos estructurados")
    dicc = "\n".join("- %s: %s" % (k, C.DICCIONARIO[k]) for k in C.COLUMNAS)
    for t in ("c3_s1", "c3_s3", "c2_frontera"):
        esta(t, dicc, "diccionario completo")
        esta(t, ent["atribucion"], "atribución de personas")
    for t, cl in (("c3_s1", "S1"), ("c2_frontera", "S1"), ("c3_s3", "S3"), ("c2_frontera", "S3")):
        esta(t, ent["declaraciones"][cl], "declaración de %s" % cl)
        esta(t, ent["capacidades"][cl], "capacidades del cuerpo de %s" % cl)
    dom = C.dominio_objetivo()
    guardas = C.rellena(C.lee_plantilla("_guardas.txt", {}),
                        {"DOMINIO_GUARDA": C.textos_dominio(dom)["DOMINIO_GUARDA"]})[0]
    esta("c3_frontera", guardas, "guardas comunes (con la región si está aprobada)", "sistema")
    esta("c2_frontera", guardas, "guardas comunes (con la región si está aprobada)", "sistema")
    out.extend(dominio_en_mensajes(msgs, dom))
    esta("c3_s1", "on at least %s %% of the events" % C.porcentaje_texto(), "el porcentaje del consenso (L1)", "sistema")
    esta("c3_s1", 'the same authority "A"', "la autoridad A en el consenso (L1)", "sistema")
    esta("c3_s3", C.PARRAFO_S3_A16, "el párrafo de las cinco respuestas (A16 §1, literal; sin el consenso)", "sistema")
    esta("c3_s3", C.VINETA_S3_A16, "la viñeta de estabilidad en S3 (A16 §1, literal)", "sistema")
    esta("c3_s3", C.D_S3_A16, "(d), con la regla de la A16 §2", "sistema")
    esta("c2_frontera", C.definiciones_c2(v1), "definiciones de personas sin rol ni anclaje")
    for t in ("c3_s1", "c3_s3"):
        esta(t, '"validez" may use only channels and their reliability', "regla de validez (sólo canales) dicha", "sistema")
        esta(t, "never d, l or theta_deg", "regla de validez (nunca la pose) dicha", "sistema")
        esta(t, C.signo_texto(t[-2:].upper()).strip(), "un canal con signo, sólo en magnitud (coordinación, 3-dic tarde)",
             "sistema")
        esta(t, "the magnitude of v_angular at most a threshold", "speed_controlled con |v_angular|, en magnitud", "sistema")
    esta("c3_s3", "The target is a point inside the region and keeps that margin there: the poses around it may go past the "
                   "edge of the region, but \"completo_si\" and \"validez\" must hold at all of them. A calibration that leaves no "
                   "such target is rejected",
         "el objetivo con el margen dentro de la región (G-A)", "sistema")
    esta("c3_s3", "at the margin of the gate, %s" % C.margen_texto("S3"), "el margen de la puerta, en S3 (G-A)", "sistema")
    return out


def dominio_en_mensajes(msgs, dom):
    """El dominio del objetivo (decisión 7): aprobado, su región está, igual, en las capacidades del Summit y del G1 de c3_s1,
    c3_s3 y c2_frontera, y en las guardas de c2_frontera y c3_frontera; sin aprobar, no está en ningún mensaje."""
    from comun import dominio as DO
    reg = DO.texto_region(dom["region"])
    donde = {"c3_s1": ("usuario",), "c3_s3": ("usuario",), "c2_frontera": ("usuario", "sistema"), "c3_frontera": ("sistema",)}
    out = []
    for tipo, partes in donde.items():
        if tipo not in msgs:
            continue
        for parte in partes:
            n = msgs[tipo][parte].count(reg)
            esperado = {"c2_frontera": {"usuario": 2, "sistema": 1}}.get(tipo, {}).get(parte, 1) if dom["aprobado"] else 0
            out.append(("dominio del objetivo (%s) en %s/%s: %d vez/veces, se esperaban %d" % (
                "aprobado" if dom["aprobado"] else "SIN aprobar", tipo, parte, n, esperado), "PASA" if n == esperado else "NO PASA", ""))
    return out


# ------------------------------------------------------------------ muestras: eventos reales y una v2 sintética
def escribe_canonico(ruta, obj):
    ruta.parent.mkdir(parents=True, exist_ok=True)
    h = CC.escribe_canonico(str(ruta), obj)
    if C.sha256_fichero(ruta) != h:
        raise RuntimeError("el fichero canónico no da su propia huella")
    return h


def _valida_con_y_sin_traducir(clase, salida, valida, que, se_espera=None):
    """Con ids cortos en la evidencia, el validador de comun/ tiene que rechazar la salida tal cual
    (evidencia_evento_desconocido) y aceptarla tras construye.traduce_evidencia. Con se_espera = un código, tras traducirla
    se espera ESE rechazo (todo lo anterior pasó; p. ej. desacuerdo_s1, la (d) dentro de la muestra de S1)."""
    out = []
    try:
        valida(salida)
        out.append(("salida de %s con ids cortos SIN traducir: %s la rechaza" % (clase, que), "NO PASA",
                    "la aceptó: ¿ya no exige el id de verdad?"))
    except CS.Rechazo as r:
        out.append(("salida de %s con ids cortos SIN traducir: %s la rechaza" % (clase, que),
                    "PASA" if r.codigo == "evidencia_evento_desconocido" else "NO PASA", "con %s" % r.codigo))
    try:
        valida(C.traduce_evidencia(salida, clase))
        out.append(("salida de %s tras traduce_evidencia: %s" % (clase, que), "PASA" if se_espera is None else "NO PASA",
                    "" if se_espera is None else "se esperaba el rechazo %s" % se_espera))
    except CS.Rechazo as r:
        out.append(("salida de %s tras traduce_evidencia: %s%s" % (clase, que, "" if se_espera is None else
                                                                   " (se espera %s)" % se_espera),
                    "PASA" if r.codigo == se_espera else "NO PASA", "%s" % r.codigo if r.codigo == se_espera else
                    "%s: %s" % (r.codigo, r.motivo)))
    return out


def _caja_de_un_exito(ev3):
    """SINTÉTICO (A16 §1): una caja diminuta alrededor de la pose del primer éxito seguro de S3, para que la zona de la
    calibración sintética de S3 tenga un éxito seguro y ningún fallo. No se imprime ningún valor."""
    e = next(x for x in ev3 if x["resultado"]["exito_seguro"] is True)
    L = e["lecturas"]
    return {"box": {"d": [L["d"] - 1e-4, L["d"] + 1e-4], "l": [L["l"] - 1e-4, L["l"] + 1e-4],
                    "theta_deg": [L["theta_deg"] - 1e-3, L["theta_deg"] + 1e-3]}}


def fija_sinteticos():
    """Los ficheros de las muestras, en JSON canónico (su huella de fichero es su huella de comun/). La prueba de
    conflicto es la de comun/ sobre los eventos reales de S1. La v2, las calibraciones y las peticiones son SINTÉTICAS:
    llevan CANARIO en el texto libre y números raros en c_S1, para que el escáner cace cualquier fuga a S3 o a la
    frontera; y antes pasan por los validadores de comun/esquemas.py, que ya hacen la comprobación (a)."""
    if SINT.exists():
        shutil.rmtree(SINT)
    v1 = C.liberacion_v1()[0]
    ev1, _ = C.carga_eventos("S1")
    ev3, _ = C.carga_eventos("S3")
    datos_tb, _ = C.lee_fijado(EVENTOS_TB[0], EVENTOS_TB[1], "eventos_TB")
    evtb = [json.loads(l) for l in datos_tb.decode("utf-8").splitlines() if l.strip()]
    validacion = []
    conflicto = CF.prueba_conflicto(ev1)
    suficiencia = SV.suficiencia(ev1)
    # S1c (A5): la suficiencia calculada con 71, fijada por su huella (construye.SUFICIENCIA_S1C)
    suficiencia_s1c, _ = C.lee_json_fijado(C.SUFICIENCIA_S1C[0], C.SUFICIENCIA_S1C[1], "la suficiencia de S1c (A5: con 71)")
    # S1e (A8 y A9): la suficiencia con la regla sin falsos positivos, fijada por su huella (construye.SUFICIENCIA_S1E)
    suficiencia_s1e, _ = C.lee_json_fijado(C.SUFICIENCIA_S1E[0], C.SUFICIENCIA_S1E[1], "la suficiencia de S1e (A9)")
    v2 = copy.deepcopy(v1)
    v2["version"] = "v2"
    v2["meta_parametros"].append({"nombre": "canario_z", "dominio": ["yes", "no", "na"], "puesto_por": "model",
                                  "significado": "CANARIO_TEXTO_S1 synthetic meaning written in S1, measured with AMCL "
                                                 "on the Summit"})
    v2["roles"].append({"nombre": "canario_rol", "significado": "CANARIO_TEXTO_S1 synthetic role meaning, also written "
                                                                "in S1",
                        "aplicable_si": {"all": [{"eq": ["speed_controlled", "yes"]},
                                                 {"eq": ["clearance_sufficient", "yes"]}]},
                        "completo_si": {"eq": ["canario_z", "yes"]}})
    v2["relaciones"].append({"tipo": "precede", "antes": "canario_rol", "despues": "crossing"})
    v2["envolventes"].append({"rol": "canario_rol", "participante": "navigation", "modos": ["act"]})
    a_dos = [{"rol": "crossing", "participante": "navigation", "modos": ["act"]},
             {"rol": "canario_rol", "participante": "navigation", "modos": ["act"]}]
    cal_s1 = {"clase": "S1", "liberacion_sha": None,
              "c": {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 0.2137}},
                                         "no_si": None},
                    "clearance_sufficient": {"yes_si": {"all": [
                        {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.0137}},
                        {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.0137}}]}, "no_si": None},
                    "canario_z": {"yes_si": {"box": {"d": [0.6137, 0.7911], "l": [-0.0413, 0.0413],
                                                     "theta_deg": [-4.321, 4.321]}}, "no_si": None}},
              "validez": {"cmp": {"var": "laser_min_m", "op": ">=", "value": 0.4567}}, "A": a_dos}
    salida_s1 = {"liberacion": v2, "calibracion": cal_s1,          # la evidencia cita ids cortos, como el modelo
                 "evidencia": [{"afirmacion": "CANARIO_TEXTO_S1 evidence: every success lies within the box",
                                "eventos": ["s001", "s002"]}],
                 "limitaciones": "CANARIO_TEXTO_S1 limitation written in S1 about the Summit footprint."}
    # la (d) dentro de la muestra de S1 (decisión 4) decide si la salida sintética vale: la calibración CANARIO no está
    # hecha para pasarla (hacerla pasar sería construir una v2 contra S1). Se espera lo que diga comun/admision.
    lib_n = CS.valida_calibracion(cal_s1, v2, "S1", exige_sha=False)
    dentro = __import__("comun.admision", fromlist=["x"]).dentro_de_s1(v2, lib_n, ev1, C.E.MIN_PERMITIDOS_S1,
                                                                       C.E.LISTON_ENTRENAMIENTO_S1)
    validacion.append(("la (d) dentro de la muestra de S1 de la calibración sintética CANARIO (no está hecha para pasarla): "
                       "%s · %d permitidos" % ("pasa" if dentro["pasa"] else "no pasa", dentro["n_permitidos"]), "PASA", ""))
    validacion += _valida_con_y_sin_traducir("S1", salida_s1, lambda s: CS.valida_salida_s1(
        s, v1, ev1, evtb, minimo=C.E.MIN_PERMITIDOS_S1, theta=C.E.LISTON_ENTRENAMIENTO_S1),
                                             "esquemas.valida_salida_s1 (tipo, acuerdo con TB, (a), evidencia y la (d) "
                                             "dentro de S1)", se_espera=None if dentro["pasa"] else "desacuerdo_s1")
    rutas = {k: SINT / n for k, n in (("salida_s1", "salida_S1_SINTETICA.json"), ("v2", "liberacion_v2_SINTETICA.json"),
                                      ("cal_s3", "calibracion_S3_SINTETICA.json"),
                                      ("conflicto", "conflicto_S1_de_comun.json"),
                                      ("suficiencia", "suficiencia_v1_S1_de_comun.json"),
                                      ("pet_c3", "peticion_C3_SINTETICA.json"), ("pet_c2", "peticion_C2_SINTETICA.json"))}
    shas = {"salida_s1": escribe_canonico(rutas["salida_s1"], salida_s1), "v2": escribe_canonico(rutas["v2"], v2),
            "conflicto": escribe_canonico(rutas["conflicto"], conflicto),
            "suficiencia": escribe_canonico(rutas["suficiencia"], suficiencia)}
    cal_s3 = {"clase": "S3", "liberacion_sha": CC.huella(v2),
              "c": {"speed_controlled": {"yes_si": {"cmp": {"var": "v_lineal", "op": "<=", "value": 0.05}},
                                         "no_si": None},
                    "clearance_sufficient": {"yes_si": {"all": [
                        {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.04}},
                        {"cmp": {"var": "holgura_der_m", "op": ">=", "value": 0.04}}]}, "no_si": None},
                    "canario_z": {"yes_si": {"any": [{"box": {"d": [0.7, 0.76], "l": [-0.03, 0.03], "theta_deg": [-4, 4]}},
                                                     _caja_de_un_exito(ev3)]},     # A16 §1: un éxito seguro en la zona
                                  "no_si": None}},
              "validez": {"all": [{"cmp": {"var": "cov_xx", "op": "<=", "value": 0.0004}},
                                  {"cmp": {"var": "holgura_izq_m", "op": ">=", "value": 0.0}}]}, "A": a_dos}
    salida_s3 = {"calibracion": dict(cal_s3, liberacion_sha=None),
                 "evidencia": [{"afirmacion": "synthetic", "eventos": ["g001"]}], "limitaciones": "synthetic"}
    try:
        CS.valida_calibracion(cal_s3, v2, "S3", exige_sha=True, eventos=ev3)
        validacion.append(("calibración de S3 sintética: esquemas.valida_calibracion (exige su sha y hace (a))", "PASA",
                           ""))
    except CS.Rechazo as r:
        validacion.append(("calibración de S3 sintética: esquemas.valida_calibracion", "NO PASA",
                           "%s: %s" % (r.codigo, r.motivo)))
    validacion += _valida_con_y_sin_traducir("S3", salida_s3, lambda s: CS.valida_salida_s3(s, v2, ev3),
                                             "esquemas.valida_salida_s3")
    con_pose = dict(cal_s3, validez={"box": {"d": [0.5, 1.1], "l": [-0.2, 0.2], "theta_deg": [-20, 20]}})
    try:
        CS.valida_calibracion(con_pose, v2, "S3", exige_sha=True, eventos=ev3)
        validacion.append(("calibración con la pose en validez: comun/ la rechaza", "NO PASA", "la aceptó"))
    except CS.Rechazo as r:
        validacion.append(("calibración con la pose en validez: comun/ la rechaza",
                           "PASA" if r.codigo == "validez_con_pose" else "NO PASA", "con %s" % r.codigo))
    shas["cal_s3"] = escribe_canonico(rutas["cal_s3"], cal_s3)
    estado = {"lecturas": ev3[0]["lecturas"], "canales": ev3[0]["canales"]}
    base = CB.calcula_base(0, estado["lecturas"], estado["canales"], v2, cal_s3, valida=True)
    pet_c3 = {"id": "muestra-c3-f0", "politica": "C3", "condicion": "SINTETICA", "frontera": 0, "estado": estado,
              "base": base, "creada": "2026-12-03T00:00:00+01:00"}
    pet_c2 = dict(pet_c3, id="muestra-c2-f0", politica="C2", base=None)
    shas["pet_c3"] = escribe_canonico(rutas["pet_c3"], pet_c3)
    shas["pet_c2"] = escribe_canonico(rutas["pet_c2"], pet_c2)
    rutas["suficiencia_s1c"] = SINT / "suficiencia_v1_S1c_con_71.json"
    shas["suficiencia_s1c"] = escribe_canonico(rutas["suficiencia_s1c"], suficiencia_s1c)
    rutas["suficiencia_s1e"] = SINT / "suficiencia_v1_S1e_sin_falsos_positivos.json"
    shas["suficiencia_s1e"] = escribe_canonico(rutas["suficiencia_s1e"], suficiencia_s1e)
    obj = {"conflicto": conflicto, "suficiencia": suficiencia, "salida_s1": salida_s1, "v2": v2, "cal_s1": cal_s1, "cal_s3": cal_s3,
           "pet_c3": pet_c3, "pet_c2": pet_c2, "suficiencia_s1c": suficiencia_s1c, "suficiencia_s1e": suficiencia_s1e}
    return rutas, shas, obj, validacion


def monta_muestras(rutas, shas, obj):
    return {"c3_s1": C.mensaje_c3_s1(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"]),
            "c3_s1b": C.mensaje_c3_s1b(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"]),
            "c3_s1c": C.mensaje_c3_s1c(obj["suficiencia_s1c"], obj["conflicto"], shas["suficiencia_s1c"], shas["conflicto"]),
            "c3_s1d": C.mensaje_c3_s1d(obj["suficiencia_s1c"], obj["conflicto"], shas["suficiencia_s1c"], shas["conflicto"]),
            "c3_s1e": C.mensaje_c3_s1e(obj["suficiencia_s1e"], obj["conflicto"], shas["suficiencia_s1e"], shas["conflicto"]),
            "c3_s1f": C.mensaje_c3_s1f(obj["suficiencia_s1e"], obj["conflicto"], shas["suficiencia_s1e"], shas["conflicto"]),
            "c3_s3": C.mensaje_c3_s3(obj["v2"], shas["v2"]),
            "c3_frontera": C.mensaje_desde_peticion(obj["pet_c3"], (rutas["v2"], shas["v2"]),
                                                    (rutas["cal_s3"], shas["cal_s3"])),
            "c2_frontera": C.mensaje_desde_peticion(obj["pet_c2"])}


# ------------------------------------------------------------------ pruebas en contra: cada fuga tiene que caer
class _Parche:
    def __init__(self, **kw):
        self.kw, self.viejo = kw, {}

    def __enter__(self):
        for k, v in self.kw.items():
            self.viejo[k] = getattr(C, k)
            setattr(C, k, v)

    def __exit__(self, *a):
        for k, v in self.viejo.items():
            setattr(C, k, v)


def _con_sistema(msg, cambia):
    """Un mensaje con su texto de sistema cambiado y la huella rehecha (el de usuario y sus tramos, intactos)."""
    m = dict(msg, sistema=cambia(msg["sistema"]))
    if m["sistema"] == msg["sistema"]:
        raise C.ErrorMontaje("el cambio no tocó el texto de sistema")
    m["mensaje_sha"] = C.huella_mensaje(m["sistema"], m["usuario"])
    return m


def pruebas_en_contra(rutas, shas, obj, extras, plantillas, msgs):
    ent0 = C.lee_entradas()
    defs0, campos0 = C.definiciones_c2, C.campos_estructurados
    out = []

    def caso(nombre, esperadas, fabrica):
        try:
            msg = fabrica()
        except C.ErrorMontaje as e:
            out.append((nombre, "NO PASA", "construye se negó antes de que llegara al escáner: %s" % e))
            return
        fallos, _ = escanea_con_estructura(msg, extras, plantillas)
        cazadas = sorted({f[0] for f in fallos} & set(esperadas))
        out.append((nombre, "PASA" if cazadas else "NO PASA",
                    "cazada por %s" % ", ".join(cazadas) if cazadas else "NO la caza: %s" % sorted({f[0] for f in fallos})))

    def ent_con(**cambios):
        e = copy.deepcopy(ent0)
        for k, f in cambios.items():
            e[k] = f(e)
        return lambda: e

    with _Parche(QUITAR_GLOSA_CAPACIDADES=False):
        caso("S1 con ENTRADAS C tal cual (glosa «(to prepare)»)", {"dist_prepar"},
             lambda: C.mensaje_c3_s1(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"]))
    anclaje0 = C.anclaje_texto
    for tipo, fab in (("c3_s1", lambda: C.mensaje_c3_s1(obj["suficiencia"], obj["conflicto"], shas["suficiencia"],
                                                        shas["conflicto"])),
                      ("c3_s3", lambda: C.mensaje_c3_s3(obj["v2"], shas["v2"]))):
        with _Parche(anclaje_texto=lambda clase, lib: anclaje0(clase, lib) + ' "validez" may use any variable.'):
            caso("%s diciendo que validez puede usar cualquier variable" % tipo, {"validez_cualquier_variable"}, fab)
    acciones = C.rellena(C.lee_plantilla("_acciones.txt", {}), dict(MARGEN=C.margen_texto("S3"),
                                                                   **{k: v for k, v in C.textos_dominio(C.dominio_objetivo()).items() if k == "DOMINIO_PUERTA"}))[0]
    for tipo, fab in (("c3_s1", lambda: C.mensaje_c3_s1(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"])),
                      ("c3_s3", lambda: C.mensaje_c3_s3(obj["v2"], shas["v2"]))):
        caso("%s con la traducción de roles a acciones de la frontera" % tipo, {"acc_roles_a_acciones"},
             lambda fab=fab: _con_sistema(fab(), lambda s: s.replace("\n\nYour task", "\n\n" + acciones + "\n\nYour task")))
        caso("%s con una frase suelta que liga un rol a una pose objetivo" % tipo, {"acc_roles_a_acciones"},
             lambda fab=fab: _con_sistema(fab(), lambda s: s + "\nA role whose completo_si holds sends the robot to a "
                                                               "target pose."))
    with _Parche(lee_entradas=ent_con(atribucion=lambda e: e["atribucion"] + "\n  - In TB, event 2: 180 s, 6 cm.")):
        caso("S1 con la línea de la TurtleBot (números del Waffle)", {"tb_numeros"},
             lambda: C.mensaje_c3_s1(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"]))
    rol_v1 = "\n- Role `crossing`, composite (speed control and clearance control): applicable when speed_controlled = " \
             "yes and clearance_sufficient = yes."
    with _Parche(definiciones_c2=lambda v1: defs0(v1) + rol_v1):
        caso("C2 con el rol de v1", {"rol_role", "rol_composite", "rol_crossing_id", "rol_applicab"},
             lambda: C.mensaje_c2_frontera(obj["pet_c2"]))
    with _Parche(definiciones_c2=lambda v1: defs0(v1) + "\n- canario_z: at the right spot. Domain {yes, no, na}."):
        caso("C2 con un nombre que añadió C3", {"v2_nombre"}, lambda: C.mensaje_c2_frontera(obj["pet_c2"]))
    with _Parche(lee_entradas=ent_con(declaraciones=lambda e: dict(e["declaraciones"], S1=e["declaraciones"]["S1"] +
                                                                   "\n  - It crosses well from a good waypoint."))):
        caso("C2 con una pista de la distinción en una declaración", {"dist_sinonimos"},
             lambda: C.mensaje_c2_frontera(obj["pet_c2"]))
    with _Parche(campos_estructurados=lambda v2, v1: v2):
        caso("S3 con la v2 entera (texto libre de S1 dentro)", {"s1_texto_libre", "summit_palabras"},
             lambda: C.mensaje_c3_s3(obj["v2"], shas["v2"]))
    with _Parche(lee_entradas=ent_con(declaraciones=lambda e: dict(e["declaraciones"], S3=e["declaraciones"]["S3"] + "\n"
                                                                   + e["declaraciones"]["S1"]))):
        caso("S3 con la declaración de S1 dentro", {"summit_palabras", "summit_numeros", "summit_318"},
             lambda: C.mensaje_c3_s3(obj["v2"], shas["v2"]))
    with _Parche(cal_estructurada=lambda cal: {k: obj["cal_s1"][k] for k in ("clase", "liberacion_sha", "c", "validez",
                                                                             "A")}):
        caso("Frontera de C3 con c_S1 en lugar de c_S3", {"frontera_cal_clase"},
             lambda: C.mensaje_desde_peticion(obj["pet_c3"], (rutas["v2"], shas["v2"]),
                                              (rutas["cal_s3"], shas["cal_s3"])))
    with _Parche(campos_estructurados=lambda v2, v1: dict(campos0(v2, v1), nota="the robot stays within 0.722 m")):
        caso("Frontera de C3 con un número del Summit en la liberación", {"summit_numeros"},
             lambda: C.mensaje_desde_peticion(obj["pet_c3"], (rutas["v2"], shas["v2"]),
                                              (rutas["cal_s3"], shas["cal_s3"])))
    # el dominio, por sus dos lados: sin aprobar, no va en ningún mensaje; aprobado, va donde debe (y en c3_frontera, en la puerta)
    dom0 = C.dominio_objetivo()
    for aprobado in (False, True):
        with _Parche(dominio_objetivo=lambda a=aprobado: dict(dom0, aprobado=a)):
            try:
                msgs_d = monta_muestras(rutas, shas, obj)
                res_d = dominio_en_mensajes(msgs_d, dict(dom0, aprobado=aprobado))
                ok_d = all(r == "PASA" for _, r, _ in res_d)
                puerta_d = "lies in the door-frame region" in msgs_d["c3_frontera"]["sistema"]
                out.append(("dominio %s: la región sólo donde toca (%d comprobaciones) y la puerta de C3 %s la menciona" % (
                    "APROBADO" if aprobado else "SIN APROBAR", len(res_d), "sí" if aprobado else "no"),
                    "PASA" if ok_d and puerta_d == aprobado else "NO PASA",
                    "; ".join(n for n, r, _ in res_d if r != "PASA")))
            except C.ErrorMontaje as e:
                out.append(("dominio %s" % aprobado, "NO PASA", "construye se negó: %s" % e))
    sis0 = (AQUI / "c3_s1_sistema.txt").read_text(encoding="utf-8")
    for tipo, fab in (("c3_s1", lambda: C.mensaje_c3_s1(obj["suficiencia"], obj["conflicto"], shas["suficiencia"],
                                                        shas["conflicto"])),
                      ("c3_s3", lambda: C.mensaje_c3_s3(obj["v2"], shas["v2"]))):
        caso("%s afirmando que la (a) «reproduces the grounded values»" % tipo, {"afirma_reproduce"},
             lambda fab=fab: _con_sistema(fab(), lambda s: s + "\n- (a), that the calibration reproduces the grounded "
                                                               "values within its validity conditions."))
    # ---- M1 (b) de la recomprobación 3: C2 no recibe la liberación POR CONSTRUCCIÓN
    firma = list(inspect.signature(C.mensaje_c2_frontera).parameters)
    out.append(("C2 por construcción · construye.mensaje_c2_frontera(%s): su constructor no toma la v2" % ", ".join(firma),
                "PASA" if firma == ["peticion"] else "NO PASA", "parámetros %s" % firma))
    m_con, abiertos = abiertos_al(C.mensaje_desde_peticion, obj["pet_c2"], (rutas["v2"], shas["v2"]),
                                  (rutas["cal_s3"], shas["cal_s3"]))
    m_sin = C.mensaje_c2_frontera(obj["pet_c2"])
    vetados = {os.path.realpath(rutas["v2"]), os.path.realpath(rutas["cal_s3"])}
    vistos = sorted({os.path.basename(x) for x in abiertos if os.path.realpath(x) in vetados})
    out.append(("C2 por las llamadas · montar la frontera de C2 pasándole a mano la v2 y la calibración no abre ninguna de las "
                "dos (gancho de auditoría «open») y da el mismo mensaje que sin ellas",
                "PASA" if abiertos and not vistos and m_con["mensaje_sha"] == m_sin["mensaje_sha"] else "NO PASA",
                "%d ficheros abiertos al montarlo (ENTRADAS, eventos, v1…); la v2 o la calibración: %s" % (
                    len(abiertos), vistos or "ninguna")))
    # ---- M1 (b): v2_nombre caza una fuga de verdad y no se dispara por una palabra del texto fijo de C2
    msg_c2 = msgs["c2_frontera"]
    v1 = C.liberacion_v1()[0]
    for n in ("target", "pose", "heading", "offset", "stop", "lateral", "clear", "door", "frame", "d", "speed", "readings",
              "canario_z"):
        v2n = copy.deepcopy(v1)
        v2n["meta_parametros"].append({"nombre": n, "dominio": ["yes", "no", "na"], "puesto_por": "model",
                                       "significado": "synthetic"})
        ex = reglas_extra(v2=v2n)
        en_fijo = len(re.findall(r"\b%s\b" % re.escape(n), msg_c2["sistema"] + "\n" + msg_c2["usuario"], re.I))
        limpio = [f for f in escanea_con_estructura(msg_c2, ex, plantillas)[0] if f[0] == "v2_nombre"]
        sin_pl = [f for f in escanea_con_estructura(msg_c2, ex)[0] if f[0] == "v2_nombre"]
        fuga_s = _con_sistema(msg_c2, lambda t, n=n: t + "\nThe %s matters here." % n.upper())
        fuga_u = dict(msg_c2, usuario=msg_c2["usuario"] + "\n" + n.capitalize())
        fuga_u["mensaje_sha"] = C.huella_mensaje(fuga_u["sistema"], fuga_u["usuario"])
        cae = [any(f[0] == "v2_nombre" for f in escanea_con_estructura(m, ex, plantillas)[0]) for m in (fuga_s, fuga_u)]
        out.append(("v2_nombre «%s» (%d veces en el texto fijo de C2): sin fuga no falla; metido a propósito en el sistema (en "
                    "mayúsculas) y al final del usuario, cae" % (n, en_fijo),
                    "PASA" if not limpio and all(cae) else "NO PASA",
                    "sistema %s, usuario %s; sin la plantilla, el mensaje limpio %s" % (
                        cae[0], cae[1], "habría fallado" if sin_pl else "tampoco falla")))
    # ---- M1 (a): las reglas de la salida de S1 no se disparan por lo que ya está en el texto fijo de S3 y de las fronteras
    trozos = []
    for tipo in ("c2_frontera", "c3_frontera", "c3_s3"):
        for t in re.split(r"(?<=[.;:,])\s+", msgs[tipo]["sistema"]):
            if len(t.strip()) >= 12 and "\n" not in t.strip() and t.strip()[-1] in ".;:,":
                trozos.append(t.strip())
                break
    s1_fijo = copy.deepcopy(obj["salida_s1"])
    s1_fijo["limitaciones"] = " ".join(trozos)
    s1_fijo["calibracion"]["c"]["canario_z"]["yes_si"]["box"]["d"] = [0.4765, 0.7911]     # el borde del dominio, en la prosa
    ex1 = reglas_extra(v2=obj["v2"], salida_s1=s1_fijo)
    res = {}
    for tipo in ("c3_s3", "c3_frontera", "c2_frontera"):
        con = [f[0] for f in escanea_con_estructura(msgs[tipo], ex1, plantillas)[0] if f[0].startswith("s1_")]
        sin = [f[0] for f in escanea_con_estructura(msgs[tipo], ex1)[0] if f[0].startswith("s1_")]
        res[tipo] = (con, sorted(set(sin)))
    out.append(("salida de S1 con %d trozos copiados del texto fijo de las fronteras y de S3 y un umbral de c_S1 igual al borde "
                "del dominio (0.4765): con la plantilla no falla nada; sin ella habría fallado" % len(trozos),
                "PASA" if len(trozos) == 3 and all(not c for c, _ in res.values()) and any(sn for _, sn in res.values())
                else "NO PASA", "; ".join("%s: con %s, sin %s" % (t, c or "nada", sn or "nada") for t, (c, sn) in res.items())))
    # ---- S1b (enmiendas A1, A2 y A3): la instrucción de la A3, literal y una vez, en su sitio; nada más cambia
    s1, s1b = msgs["c3_s1"], msgs["c3_s1b"]
    ins = C.E.INSTRUCCION_S1B
    esperado = s1["sistema"].replace("\n" + C.ANCLA_S1B, "\n" + ins + "\n" + C.ANCLA_S1B, 1)
    out.append(("S1b · el mensaje es el de c3_s1 con UNA línea más, la instrucción de la A3, literal, una sola vez, en «Your task» "
                "justo antes de «%s»; el usuario, idéntico; el tipo, c3_s1" % C.ANCLA_S1B,
                "PASA" if s1b["sistema"] == esperado and s1b["usuario"] == s1["usuario"] and s1b["tipo"] == "c3_s1"
                and s1b["sistema"].count(ins) == 1 and s1b["sistema"].index(ins) < s1b["sistema"].index("\n" + C.ANCLA_S1B)
                and s1b["sistema"].index("\nYour task\n") < s1b["sistema"].index(ins) else "NO PASA",
                "%d caracteres más en el sistema" % (len(s1b["sistema"]) - len(s1["sistema"]))))
    nombra = instruccion_nombra(ins)
    out.append(("S1b · la instrucción de la A3 no nombra ninguna lectura ni ningún canal (d, l, theta_deg, laser_min_m, los "
                "canales y sus alias) ni ninguna posición (las reglas dist_* de la distinción, salvo dist_antes, y pose, "
                "location, place, spot, point, coordinate)", "PASA" if not nombra else "NO PASA", nombra or "ninguna"))
    otras = [("con «position»", ins.replace("the states from which", "the positions from which")),
             ("con «d»", ins.replace("in the recorded events", "in the recorded events, by d")),
             ("con «pose»", ins.replace("into the states", "into the poses"))]
    out.append(("S1b · la comprobación de lecturas y posiciones caza una instrucción cambiada (%s)" % ", ".join(n for n, _ in otras),
                "PASA" if all(instruccion_nombra(t) for _, t in otras) else "NO PASA",
                "; ".join("%s: %s" % (n, instruccion_nombra(t)[:2]) for n, t in otras)))
    f_s1b = [f[0] for f in escanea_con_estructura(s1b, extras, plantillas)[0]]
    sin_ex = dict(APROBADOS)
    APROBADOS.clear()
    try:
        f_sin = sorted({f[0] for f in escanea_con_estructura(s1b, extras, plantillas)[0]})
    finally:
        APROBADOS.update(sin_ex)
    out.append(("S1b · el mensaje pasa el escáner con la instrucción aprobada exenta (sólo esa frase, literal); sin la exención "
                "la cazaría %s (la frase dice «a role that comes before crossing»)" % (f_sin or "nada"),
                "PASA" if not f_s1b and f_sin == ["dist_antes"] else "NO PASA", "fallos con la exención: %s" % (f_s1b or "ninguno")))
    cambiada = _con_sistema(s1b, lambda t: t.replace(ins, ins.replace("the crossings that work", "the crossings that work from "
                                                                                                 "the right position")))
    en_c2 = _con_sistema(msgs["c2_frontera"], lambda t: t + "\n" + ins)
    caza = [sorted({f[0] for f in escanea_con_estructura(m, extras, plantillas)[0]}) for m in (cambiada, en_c2)]
    out.append(("S1b · la exención es sólo para la frase literal y sólo en c3_s1: cambiada (con «position») o metida en la frontera "
                "de C2, se caza", "PASA" if "dist_position" in caza[0] and "dist_antes" in caza[1] else "NO PASA",
                "cambiada: %s; en C2: %s" % tuple(caza)))
    # ---- S1c (enmienda A4): la sección de la herramienta, una vez, justo antes de «Output format.»; nada más cambia
    s1c = msgs["c3_s1c"]
    sec = (AQUI / C.SECCION_S1C).read_text(encoding="utf-8").rstrip("\n")
    frase = "at least %d must be permitted to cross"
    n20, n71 = frase % C.E.MIN_PERMITIDOS_S1_ANTES_A5, frase % C.E.MIN_PERMITIDOS_S1
    u20, u71 = ("with at least %d events permitted" % x for x in (C.E.MIN_PERMITIDOS_S1_ANTES_A5, C.E.MIN_PERMITIDOS_S1))
    out.append(("S1c · enmienda A5: el sistema dice «%s» una vez (donde S1b dice «%s») y en ningún otro sitio de S1c cambia un "
                "número de los de S1b" % (n71, n20),
                "PASA" if s1c["sistema"].count(n71) == 1 and n20 not in s1c["sistema"] and s1b["sistema"].count(n20) == 1
                and n71 not in s1b["sistema"] and s1c["procedencia"].get("minimo_permitidos_s1") == C.E.MIN_PERMITIDOS_S1
                else "NO PASA", ""))
    out.append(("S1c · A5: la suficiencia viene calculada con 71 (su «minimo_permitidos») y el usuario lo dice, «%s», donde S1b "
                "dice «%s»; las cifras que informa son las de S1b (las mismas con 71 que con 20); y la (d) dice, literal, «%s»"
                % (u71, u20, C.D_S1C),
                "PASA" if obj["suficiencia_s1c"]["minimo_permitidos"] == C.E.MIN_PERMITIDOS_S1
                and all(obj["suficiencia_s1c"][k] == obj["suficiencia"][k] for k in
                        ("eventos", "laser_desconocido", "exitos", "mejor_con_auditoria", "mejor_con_auditoria_con_validez",
                         "basta_con_auditoria", "theta", "rho", "familia"))
                and s1c["usuario"].count(u71) == 1 and u20 not in s1c["usuario"] and s1b["usuario"].count(u20) == 1
                and s1c["sistema"].count(C.D_S1C) == 1 and C.D_S1B not in s1c["sistema"] and s1b["sistema"].count(C.D_S1B) == 1
                else "NO PASA", ""))
    out.append(("S1c · el mensaje es el de S1b con «%s», la (d) de la A5 y la sección «The evaluation tool» (%s) una sola vez, "
                "justo antes de «Output format.»; el usuario, el de S1b con «%s»; el tipo, c3_s1; y pasa el escáner (con la "
                "instrucción de la A3 exenta). Nada más cambia" % (n71, C.SECCION_S1C, u71),
                "PASA" if s1c["sistema"] == s1b["sistema"].replace(n20, n71, 1).replace(C.D_S1B, C.D_S1C, 1).replace(
                    C.ANCLA_S1C, "\n" + sec + "\n" + C.ANCLA_S1C, 1)
                and s1c["usuario"] == s1b["usuario"].replace(u20, u71, 1) and s1c["tipo"] == "c3_s1" and s1c["sistema"].count(sec) == 1
                and not escanea_con_estructura(s1c, extras, plantillas)[0] else "NO PASA",
                "%d caracteres más que S1b" % (len(s1c["sistema"]) - len(s1b["sistema"]))))
    out.append(("S1c · la sección de la herramienta no nombra ninguna lectura, canal ni posición (instruccion_nombra), ni «prepar»",
                "PASA" if not instruccion_nombra(sec) and "prepar" not in sec.lower() else "NO PASA", instruccion_nombra(sec)))
    # ---- S1d (enmienda A6): el mensaje de S1c con dos añadidos en la descripción de la herramienta, y nada más
    s1d = msgs["c3_s1d"]
    literal = 'Other keys of the candidate, such as "evidencia" or "limitaciones", are ignored.'
    a6 = s1c["sistema"].replace(C.ANCLA_S1D_CLAVES, C.ANCLA_S1D_CLAVES + C.FRASE_S1D_CLAVES, 1).replace(
        C.ANCLA_S1D_CODIGO, C.ANCLA_S1D_CODIGO + C.FRASE_S1D_CODIGO, 1)
    a7 = a6
    for vieja, nueva in C.CAMBIOS_S1D_A7:
        a7 = a7.replace(vieja, nueva, 1)
    out.append(("S1d · A6 y A7: el mensaje es el de S1c con «%s» (literal) tras «%s» y «%s» tras «%s» (A6), y los %d cambios de la "
                "A7, cada uno una vez (el listón de 0.90 para los eventos de la tabla, la (d) con θ = 0.85, la regla de una "
                "congelada y «umbral_precision»); el usuario, idéntico; el tipo, c3_s1; lo añadido no nombra ninguna lectura, "
                "canal ni posición; y pasa el escáner. Nada más cambia"
                % (literal, C.ANCLA_S1D_CLAVES, C.FRASE_S1D_CODIGO.strip(), C.ANCLA_S1D_CODIGO, len(C.CAMBIOS_S1D_A7)),
                "PASA" if C.FRASE_S1D_CLAVES.strip() == literal and s1d["sistema"] == a7
                and all(s1c["sistema"].count(v_) == 1 and a6.count(v_) == 1 and s1d["sistema"].count(n_) == 1
                        and v_ not in s1d["sistema"] for v_, n_ in C.CAMBIOS_S1D_A7)
                and s1d["sistema"].count(literal) == 1 and s1d["usuario"] == s1c["usuario"] and s1d["tipo"] == "c3_s1"
                and "four of the five" not in s1d["sistema"] and "θ = 0.85" not in s1d["sistema"].split("(d):")[0]
                and not instruccion_nombra(C.FRASE_S1D_CLAVES + C.FRASE_S1D_CODIGO + " ".join(      # «(d)» es la etiqueta
                    n_.replace("(d): ", "", 1) for _, n_ in C.CAMBIOS_S1D_A7))                    # de la comprobación
                and not escanea_con_estructura(s1d, extras, plantillas)[0] else "NO PASA",
                "%d caracteres más que S1c" % (len(s1d["sistema"]) - len(s1c["sistema"]))))
    # ---- S1e (enmiendas A8, A9 y A10): el mensaje de S1d con los cambios que enumeran, y nada más
    s1e = msgs["c3_s1e"]
    vieja_u, nueva_u = C.bloque_suficiencia_s1e(obj["suficiencia_s1e"], obj["suficiencia_s1c"])
    esperado = s1d["sistema"]
    for v_, n_ in C.cambios_s1e(s1d["sistema"]):
        esperado = esperado.replace(v_, n_, 1)
    for v_, n_ in C.CAMBIOS_S1E_A11:                               # A11 §6
        esperado = esperado.replace(v_, n_, 1)
    a13 = C.cambios_s1e_a13(esperado)                              # A13 §4, sobre el de la A11
    for v_, n_ in a13:
        esperado = esperado.replace(v_, n_, 1)
    a14 = C.cambios_s1e_a14(esperado)                              # A14 §2, sobre el de la A13
    for v_, n_ in a14:
        esperado = esperado.replace(v_, n_, 1)
    usuario_e = s1d["usuario"].replace(vieja_u, nueva_u, 1).replace(*C.CAMBIO_S1E_A11_USUARIO)
    literales = (C.FRASE_S1E_A8, C.FRASE_S1E_A9, C.PARRAFO_S1E, C.V1_UN_ROL, C.FRASE_S1E_A13, C.VINETA_S1E_A13,
                 C.FRASE_S1E_A13 + " " + C.FRASE_S1E_A14)
    out.append(("S1e · A8–A14: el sistema es el de S1d con sus %d cambios, los 3 de la A11 §6, los %d de la A13 §4 (la frase de «Your "
                "task» y la viñeta de estabilidad, literales; «exactly one meta-parameter»; el orden de la herramienta, la zona, el "
                "campo nuevo y una frase por código nuevo) y los %d de la A14 §2 (su frase, literal, justo tras la de la A13; la forma "
                "junto a las variables y su código), y nada de la A12 §4; el usuario, el de S1d con el bloque de la "
                "suficiencia de S1e (la regla, el mayor conjunto sin fallos, %d, los 176 éxitos de 318 y «%s»); los literales, una "
                "vez; y pasa el escáner SIN más exención que la de la A3"
                % (len(C.cambios_s1e(s1d["sistema"])), len(a13), len(a14),
                   obj["suficiencia_s1e"]["mayor_sin_fallos"]["permitidos"], C.V1_UN_ROL),
                "PASA" if s1e["sistema"] == esperado and s1e["usuario"] == usuario_e and C.VINETA_S1E not in s1e["sistema"]
                and C.VINETA_S1E_A11 not in s1e["sistema"] and "may use any variable of the class." not in s1e["sistema"]
                and "at least one meta-parameter" not in s1e["sistema"]
                and not any(x_ in s1e["sistema"] for x_ in ("pose readings", "It comes before crossing", "exactly one role"))
                and all((s1e["sistema"] + s1e["usuario"]).count(x_) == 1 for x_ in literales)
                and all(s1e["sistema"].count('"%s"' % c_) == 1 for c_ in (
                    "un_solo_meta_parametro", "hecho_con_variable_de_v1", "hecho_no_es_una_region", "hecho_no_necesario",
                    "fallos_con_yes_siempre"))
                and APROBADOS == {"c3_s1": (C.E.INSTRUCCION_S1B,)}
                and not any(x_ in s1e["sistema"] for x_ in ("ρ", "0.90", "admission", "agreement with the S1", "(d):"))
                and not instruccion_nombra(C.FRASE_S1E_A8 + " " + C.FRASE_S1E_A9 + " " + C.VINETA_S1E_A13 + " " + C.PARRAFO_S1E
                                           + " " + C.FRASE_S1E_A14)
                and not escanea_con_estructura(s1e, extras, plantillas)[0] else "NO PASA",
                "%d caracteres menos que S1d" % (len(s1d["sistema"]) - len(s1e["sistema"]))))
    # ---- S1f (enmienda A21 §4): el mensaje de S1e con sus cambios y nada más; la sección «Measurement error», un tramo de datos
    s1f = msgs["c3_s1f"]
    esp_f = s1e["sistema"]
    for v_, n_ in C.CAMBIOS_S1F_A21 + C.CAMBIOS_S1F_A22:            # A21 §4 y, sobre él, A22 §5
        esp_f = esp_f.replace(v_, n_, 1)
    usu_f = s1e["usuario"].replace(*C.CAMBIO_S1F_A21_USUARIO)
    usu_f = usu_f[:len(usu_f) - len(C.ANCLA_SECCION_S1F)] + "\n\n" + C.SECCION_S1F_A21 + C.ANCLA_SECCION_S1F
    tr_f = [t for t in s1f["procedencia"]["tramos_datos_usuario"] if t["que"] == "error_medido"]
    nuevos_f = C.VINETA_S1F + " " + C.CODIGO_S1F_A21 + " " + " ".join(n_ for _, n_ in C.CAMBIOS_S1F_A21[1:3]) + " " + \
        C.CAMBIO_S1F_A21_USUARIO[1] + " " + C.FRASES_S1F_A22 + " " + C.CODIGO_S1F_A22 + " " + \
        " ".join(n_ for _, n_ in C.CAMBIOS_S1F_A22[3:])
    out.append(("S1f · A21 §4 y A22 §5: el sistema es el de S1e con los %d cambios de la A21 (la viñeta, literal; en la herramienta, "
                "los dos campos de la A21 §3, los mínimos —1 permitido— y una frase por el código fallo_en_el_margen) y, sobre él, "
                "los %d de la A22 (la región de 16 en la viñeta y en «minimo_zona»; las dos frases tras la de la A14; la frase de "
                "hecho_demasiado_grande; las descripciones de los dos campos del margen), y nada más; el usuario, el de S1e con la "
                "suficiencia de v1 con el número de esta regla y la sección «Measurement error», literal, como tramo de DATOS tras "
                "la tabla; ningún «at least 22», «minimum of 22» ni «12 events»; ningún texto nuevo de instrucción nombra una "
                "lectura (la sección, que sí las nombra, es dato); y pasa el escáner sin más exención que la de la A3"
                % (len(C.CAMBIOS_S1F_A21), len(C.CAMBIOS_S1F_A22)),
                "PASA" if s1f["sistema"] == esp_f and s1f["usuario"] == usu_f
                and len(tr_f) == 1 and s1f["usuario"][tr_f[0]["ini"]:tr_f[0]["fin"]] == C.SECCION_S1F_A21
                and (s1f["sistema"] + s1f["usuario"]).count(C.VINETA_S1F) == 1
                and (s1f["sistema"] + s1f["usuario"]).count(C.FRASES_S1F_A22) == 1 and "12 events" not in s1f["sistema"]
                and (s1f["sistema"] + s1f["usuario"]).count(C.SECCION_S1F_A21) == 1
                and C.VINETA_S1E_A13 not in s1f["sistema"]
                and not any(x_ in s1f["sistema"] + s1f["usuario"] for x_ in ("at least 22", "minimum of 22"))
                and all(s1f["sistema"].count('"%s"' % c_) == 1 for c_ in (
                    "fallos_en_el_margen", "fallos_fuera_solo_por_lectura_sin_error", "fallo_en_el_margen", "minimo_zona",
                    "hecho_demasiado_grande"))
                and not instruccion_nombra(nuevos_f) and instruccion_nombra(C.SECCION_S1F_A21)
                and APROBADOS == {"c3_s1": (C.E.INSTRUCCION_S1B,)}
                and not escanea_con_estructura(s1f, extras, plantillas)[0] else "NO PASA",
                "mensaje_sha %s…, %d tokens (S1e: %d)" % (s1f["mensaje_sha"][:16], s1f["procedencia"]["tokens_estimados"]["total"],
                                                         s1e["procedencia"]["tokens_estimados"]["total"])))
    # ---- A16 §1: el mensaje de la tanda S3, el de antes con sus tres cambios y nada más
    s3m = msgs["c3_s3"]
    s3a = C._mensaje_c3_s3_antes_a16(obj["v2"], shas["v2"])
    c16 = C.cambios_s3_a16(s3a["sistema"])
    esp3 = s3a["sistema"]
    for v_, n_ in c16:
        esp3 = esp3.replace(v_, n_, 1)
    out.append(("S3 · A16: el sistema es el de antes con sus %d cambios (el párrafo de las cinco respuestas y la viñeta de estabilidad "
                "en S3, literales; (d) con la regla de la A16 §2) y nada más; el usuario, el mismo; ni el consenso ni θ ni ρ; los "
                "textos nuevos no nombran ninguna lectura ni ninguna posición; y pasa el escáner sin más exención que la de la A3"
                % len(c16),
                "PASA" if s3m["sistema"] == esp3 and s3m["usuario"] == s3a["usuario"]
                and all(s3m["sistema"].count(x_) == 1 for x_ in (C.PARRAFO_S3_A16, C.VINETA_S3_A16, C.D_S3_A16))
                and not any(x_ in s3m["sistema"] for x_ in ("θ =", "ρ =", "four of the five", "eight of the ten", "partition"))
                and not instruccion_nombra(C.PARRAFO_S3_A16 + " " + C.VINETA_S3_A16 + " "     # «(d)» es la etiqueta de
                                           + C.D_S3_A16.replace("(d): ", "", 1))                  # la comprobación, como en S1d
                and APROBADOS == {"c3_s1": (C.E.INSTRUCCION_S1B,)}
                and not escanea_con_estructura(s3m, extras, plantillas)[0] else "NO PASA",
                "%d caracteres más que antes" % (len(s3m["sistema"]) - len(s3a["sistema"]))))
    # ---- A15 §3: el mensaje de un E1 de S1e, SI hiciera falta (no se prepara): el de S1e con la regla de la A15
    e15 = C.aplica_a15(s1e)
    esp15 = s1e["sistema"]
    for v_, n_ in C.CAMBIOS_S1E_A15:
        esp15 = esp15.replace(v_, n_, 1)
    out.append(("S1e · A15 §3: el mensaje de un E1 (si hiciera falta) es el de S1e con la regla de la A15 en lugar del mínimo de 22 "
                "(la viñeta de estabilidad, los campos de la herramienta y la regla en la suficiencia de v1) y nada más; ningún "
                "«at least 22» ni «minimum of 22»; construye.mensaje_dice_a15 lo reconoce y no reconoce el de E0; y pasa el escáner "
                "sin más exención que la de la A3",
                "PASA" if e15["sistema"] == esp15 and e15["usuario"] == s1e["usuario"].replace(*C.CAMBIO_S1E_A15_USUARIO)
                and not any(x_ in e15["sistema"] + e15["usuario"] for x_ in ("at least 22", "minimum of 22"))
                and C.mensaje_dice_a15(e15) and not C.mensaje_dice_a15(s1e) and e15["mensaje_sha"] != s1e["mensaje_sha"]
                and APROBADOS == {"c3_s1": (C.E.INSTRUCCION_S1B,)}
                and not escanea_con_estructura(e15, extras, plantillas)[0] else "NO PASA",
                "mensaje_sha %s…, %d tokens" % (e15["mensaje_sha"][:16], e15["procedencia"]["tokens_estimados"]["total"])))
    from comun import herramienta_s1 as H
    muestras_r = [({"codigo": None, "s1": dict(zip(H.CAMPOS_S1, (120, 104, 0.8667, 150, 0.1012, True, 0.85, 0.15, 71)))}, 3),
                  ({"codigo": "desacuerdo_s1", "s1": dict(zip(H.CAMPOS_S1, (70, 70, 1.0, 248, 0.0, False, 0.85, 0.15, 71)))}, 8),
                  ({"codigo": "desacuerdo_tb", "s1": None}, 1), ({"codigo": "regla_con_lectura", "s1": None}, 8),
                  ({"codigo": H.CODIGO_INCOMPLETO, "s1": None}, 2),
                  ({"codigo": None, "s1": dict(zip(H.CAMPOS_S1E, (56, 56, 0, 262, 56, 0, 142, 22, True)))}, 4),
                  ({"codigo": "desacuerdo_s1", "s1": dict(zip(H.CAMPOS_S1E, (40, 40, 0, 278, 318, 142, 142, 22, False)))}, 8),
                  ({"codigo": "signo_de_un_lado", "s1": None}, 3),
                  ({"codigo": "un_solo_meta_parametro", "s1": None}, 2), ({"codigo": "hecho_con_variable_de_v1", "s1": None}, 3),
                  ({"codigo": "hecho_no_es_una_region", "s1": None}, 5),
                  ({"codigo": None, "s1": dict(zip(H.CAMPOS_S1E_A15, (15, 15, 0, 303, 16, 0, 80, 16, 1, True)))}, 2),
                  ({"codigo": "desacuerdo_s1", "s1": dict(zip(H.CAMPOS_S1E_A15, (15, 15, 0, 303, 15, 0, 80, 16, 1, False)))}, 3),
                  ({"codigo": "hecho_no_necesario", "s1": dict(zip(H.CAMPOS_S1E, (40, 40, 0, 278, 48, 0, 0, 22, False)))}, 4)]
    caidas = [escanea_herramienta(C.mensaje_resultado_herramienta(r, n, 8), n, 8) for r, n in muestras_r]
    out.append(("S1c y S1d · los mensajes de resultado de la herramienta (aprobados, rechazados, sin «s1», «candidato_incompleto» y "
                "con la petición final tras el 8.º) pasan su escáner", "PASA" if not any(caidas) else "NO PASA", caidas))
    bien = C.mensaje_resultado_herramienta(muestras_r[0][0], 3, 8)
    malos = [("con un id de evento", bien.replace("}}", ', "nota": "s042"}}'), "her_id"),
             ("con la clave «a_preparar»", bien.replace('"fuera"', '"a_preparar"'), "dist_prepar"),
             ("con una clave de más", bien.replace('{"codigo"', '{"extra": 1, "codigo"'), "her_forma"),
             ("con un código que no es de la lista", bien.replace('"codigo": null', '"codigo": "s042_es_malo"'), "her_forma"),
             ("con D2-B", bien.replace("}}", ', "D2-B": 1}}'), "her_reservados"),
             ("con la TurtleBot", bien.replace("Tool result", "TurtleBot result"), "her_forma"),
             ("sin la petición final tras el 8.º", C.mensaje_resultado_herramienta(muestras_r[0][0], 8, 8).split("\n")[0], "her_forma")]
    res_m = []
    for nombre, texto, esperada in malos:
        n_ = 8 if "8.º" in nombre else 3
        reglas = {f[0] for f in escanea_herramienta(texto, n_, 8)}
        res_m.append((nombre, esperada in reglas, sorted(reglas)))
    out.append(("S1c · el escáner de la herramienta caza un id, «a_preparar», una clave de más, un código fuera de la lista, D2-B, "
                "la TurtleBot y que falte la petición final", "PASA" if all(x for _, x, _ in res_m) else "NO PASA", res_m))
    # y construye no monta S1b si una enmienda no tiene su huella o la A3 no trae la instrucción
    enm0, ins0 = C.E.ENMIENDAS_S1B, C.E.INSTRUCCION_S1B
    for nombre, cambio in (("con la A3 de otra huella", ("ENMIENDAS_S1B", enm0[:2] + ((enm0[2][0], "0" * 64),))),
                           ("con la A1 de otra huella", ("ENMIENDAS_S1B", ((enm0[0][0], "0" * 64),) + enm0[1:])),
                           ("con una instrucción que la A3 no trae", ("INSTRUCCION_S1B", ins0.replace("conservative", "careful")))):
        setattr(C.E, cambio[0], cambio[1])
        try:
            C.mensaje_c3_s1b(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"])
            out.append(("construye: S1b %s" % nombre, "NO PASA", "montó sin quejarse"))
        except C.ErrorMontaje as e:
            out.append(("construye: S1b %s" % nombre, "PASA", "se negó: %s" % str(e)[:100]))
        finally:
            C.E.ENMIENDAS_S1B, C.E.INSTRUCCION_S1B = enm0, ins0
    # y construye tiene que negarse a montar lo que no cuadra (falla cerrado)
    v2_otra = dict(obj["v2"], relaciones=[])
    for nombre, fab in [
        ("construye: C2 con base", lambda: C.mensaje_c2_frontera(dict(obj["pet_c2"], base=obj["pet_c3"]["base"]))),
        ("construye: calibración de S1 en la frontera", lambda: C.mensaje_c3_frontera(
            obj["v2"], shas["v2"], dict(obj["cal_s1"]), shas["cal_s3"], obj["pet_c3"])),
        ("construye: base calculada con otra liberación", lambda: C.mensaje_c3_frontera(
            v2_otra, "0" * 64, obj["cal_s3"], shas["cal_s3"], obj["pet_c3"])),
        ("construye: base de otra frontera", lambda: C.mensaje_c3_frontera(
            obj["v2"], shas["v2"], obj["cal_s3"], shas["cal_s3"], dict(obj["pet_c3"], frontera=1))),
        ("construye: v2 que cambia v1", lambda: C.mensaje_c3_s3(dict(obj["v2"], roles=[
            dict(obj["v2"]["roles"][0], significado="changed")] + obj["v2"]["roles"][1:]), "x")),
        ("construye: v2 sin v1 entera", lambda: C.mensaje_c3_s3(dict(obj["v2"], roles=obj["v2"]["roles"][1:]), "x")),
        ("construye: huella de eventos cambiada", lambda: C.lee_fijado(C.EVENTOS["S1"][0], "0" * 64, "eventos")),
        ("construye: conflicto con una clave de más (ids)", lambda: C.mensaje_c3_s1(obj["suficiencia"], dict(obj["conflicto"], ids=[]), None, "x")),
        ("construye: suficiencia con una clave de más", lambda: C.mensaje_c3_s1(
            dict(obj["suficiencia"], umbrales=[]), obj["conflicto"], "x", None)),
        ("construye: suficiencia cuya precisión no cuadra con sus recuentos", lambda: C.mensaje_c3_s1(
            dict(obj["suficiencia"], mejor_con_auditoria=dict(obj["suficiencia"]["mejor_con_auditoria"],
                                                              precision=0.9)), obj["conflicto"], "x", None)),
        ("construye: petición con una clave de más", lambda: C.mensaje_c2_frontera(dict(obj["pet_c2"], nota="x"))),
        ("construye: S1c con la suficiencia calculada con 20 (A5: el texto dice 71 sólo si se calculó con 71)",
         lambda: C.mensaje_c3_s1c(obj["suficiencia"], obj["conflicto"], shas["suficiencia"], shas["conflicto"])),
        ("construye: S1e con la suficiencia de S1c (la de 71, no la de la A9)",
         lambda: C.mensaje_c3_s1e(obj["suficiencia_s1c"], obj["conflicto"], shas["suficiencia_s1c"], shas["conflicto"])),
        ("construye: S1 con la suficiencia calculada con 71 (S1 y S1b se quedan con la de 20)",
         lambda: C.mensaje_c3_s1(obj["suficiencia_s1c"], obj["conflicto"], shas["suficiencia_s1c"], shas["conflicto"])),
    ]:
        try:
            fab()
            out.append((nombre, "NO PASA", "montó sin quejarse"))
        except C.ErrorMontaje as e:
            out.append((nombre, "PASA", "se negó: %s" % str(e)[:100]))
    return out


# ------------------------------------------------------------------ tokens
F_LLM = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/llm")
MEDIDA_GPT_OSS_C2_R2 = 21303     # tope.json: «C2 midió 21 303 tokens con gpt-oss»


def calibra_tokens():
    """Calibración del estimador: rehace el TAMAÑO del mensaje de C2 de la ronda 2 con su propio código (plantillas de
    F/llm/prompts, diccionario y formato de corre_llm.py) y los mismos 318 eventos de S1, y lo compara con la medida de
    gpt-oss. No abre ningún mensaje preparado ni lo escribe: sólo cuenta."""
    import importlib.util
    sys.path.insert(0, str(F_LLM))
    spec = importlib.util.spec_from_file_location("corre_llm_r2", F_LLM / "corre_llm.py")
    viejo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(viejo)
    evs, _ = C.carga_eventos("S1")
    filas = [{"id": e["id"], "est_d": e["lecturas"]["d"], "est_l": e["lecturas"]["l"],
              "est_theta": e["lecturas"]["theta_deg"], "cov_xx": e["canales"]["cov_xx"], "cov_xy": e["canales"]["cov_xy"],
              "cov_yy": e["canales"]["cov_yy"], "cov_yawyaw": e["canales"]["cov_yawyaw"],
              "left_clearance": e["canales"]["holgura_izq_m"], "right_clearance": e["canales"]["holgura_der_m"],
              "success_label": e["resultado"]["exito_seguro"], "failure_category": e["resultado"]["categoria"]}
             for e in evs]
    sistema = viejo.plantilla("c2_sistema.txt", GRAMATICA=viejo.L.GRAMATICA)
    dicc = "\n".join("- %s: %s" % (k, v) for k, v in viejo.DICC_EN.items()) + "\n" + viejo.INSTANTE_EN
    cats = "\n".join("- %d: %s" % (k, v) for k, v in viejo.L.CATEGORIAS.items()
                     if k not in viejo.CATEGORIAS_FUERA_C2) + "\n- uncategorised: a failure that matched no category rule"
    usuario = viejo.plantilla("c2_usuario.txt", DICCIONARIO=dicc, CATEGORIAS=cats, N=str(len(filas)),
                              REGISTROS="\n".join([",".join(viejo.COLUMNAS)] +
                                                  [viejo.linea_csv(r) for r in sorted(filas, key=lambda r: r["id"])]))
    texto = sistema + usuario
    est = C.estima_tokens(texto)
    return {"caracteres": len(texto), "estimados": est, "medidos_gpt_oss": MEDIDA_GPT_OSS_C2_R2,
            "error_relativo": round(est / MEDIDA_GPT_OSS_C2_R2 - 1, 4),
            "caracteres_entre_2_5_mas_64": int(len(texto) / 2.5) + 64,
            "plantillas_sha256": {p: C.sha256_fichero(F_LLM / "prompts" / p) for p in ("c2_sistema.txt",
                                                                                      "c2_usuario.txt")}}


NO_NUMERICAS = {"id", "clase", "exito_seguro", "categoria", "atribuible"}


def _tokens_tablas(msg):
    """Tokens de cada tabla del mensaje y, para comparar, los de la misma tabla con «4 decimales fijos» al pie de la
    letra (con ceros a la derecha: «0.0000»). La segunda cifra sólo se MIDE: el mensaje no la lleva."""
    out = {}
    for clase, csv in tablas_de(msg).items():
        lineas = csv.split("\n")
        cols = lineas[0].split(",")
        con_ceros = [lineas[0]]
        for f in lineas[1:]:
            celdas = f.split(",")
            con_ceros.append(",".join(("%.4f" % float(x)).replace("-0.0000", "0.0000")
                                      if c not in NO_NUMERICAS and x != "" else x for c, x in zip(cols, celdas)))
        out[clase] = {"tabla": C.estima_tokens(csv), "con_ceros_4_fijos": C.estima_tokens("\n".join(con_ceros)),
                      "filas": len(lineas) - 1, "columnas": cols}
    return out


def tabla_tokens(msgs):
    filas = []
    for tipo in [t for t in ("c3_s1", "c3_s1b", "c3_s1c", "c3_s1d", "c3_s1e", "c3_s3", "c3_frontera", "c2_frontera") if t in msgs]:
        m = msgs[tipo]
        t, ch = m["procedencia"]["tokens_estimados"], m["procedencia"]["caracteres"]
        filas.append({"tipo": tipo, "caracteres": ch["sistema"] + ch["usuario"], "tokens_sistema": t["sistema"],
                      "tokens_usuario": t["usuario"], "tokens_total": t["total"],
                      "tokens_mas_10pc": round(t["total"] * 1.10), "reserva": RESERVA_ENTRADA,
                      "margen": RESERVA_ENTRADA - t["total"],
                      "margen_pc": round(100.0 * (RESERVA_ENTRADA - t["total"]) / RESERVA_ENTRADA, 1),
                      "cabe": t["total"] <= RESERVA_ENTRADA, "cabe_con_10pc": t["total"] * 1.10 <= RESERVA_ENTRADA,
                      "tablas": _tokens_tablas(m), "mensaje_sha": m["mensaje_sha"]})
    return filas


# ------------------------------------------------------------------ informe
def informe(msgs, extras, validacion, contra, cruz, tokens, cal, rutas, shas, plantillas=None):
    lineas, todo_bien = [], True
    lineas.append("COMPROBACIÓN DE LOS MENSAJES · ronda 3 · plantillas/comprueba_mensajes.py")
    lineas.append("Reserva de entrada (tope.json, sólo leído): %d tokens." % RESERVA_ENTRADA)
    lineas.append("Muestras: eventos reales de eventos/ (desarrollo); la prueba de conflicto, la de comun/ sobre S1; la "
                  "v2, las calibraciones y las peticiones, SINTÉTICAS (muestras/sinteticos/, JSON canónico):")
    for k, r in rutas.items():
        lineas.append("  %-10s %s…  %s" % (k, shas[k][:16], r.name))
    lineas.append("")
    lineas.append("0 · LAS MUESTRAS SINTÉTICAS PASAN POR LOS VALIDADORES DE comun/")
    for nombre, res, det in validacion:
        lineas.append("   %-8s %s %s" % (res, nombre, det))
        todo_bien &= res == "PASA"
    lineas.append("")
    lineas.append("1 · REGLAS SOBRE CADA MENSAJE (c3_s1b, c3_s1c y c3_s1d son los mensajes de S1b, S1c y S1d: tipo c3_s1, con la "
                  "instrucción de la A3; c3_s1c y c3_s1d, además, con la herramienta de la A4, y c3_s1d con los añadidos de la A6)")
    for clave in [t for t in ("c3_s1", "c3_s1b", "c3_s1c", "c3_s1d", "c3_s1e", "c3_s3", "c3_frontera", "c2_frontera") if t in msgs]:
        msg = msgs[clave]
        tipo = msg["tipo"]
        fallos, avisos = escanea_con_estructura(msg, extras, plantillas)
        n = len([r for r in REGLAS if tipo in r[2]]) + len(extras.get(tipo, []))
        lineas.append("%s · %s · %d reglas · sha %s" % (clave, "PASA" if not fallos else "NO PASA", n, msg["mensaje_sha"]))
        todo_bien &= not fallos
        for f in fallos:
            lineas.append("   FALLA %s en %s: «%s» … %s" % (f[0], f[1], f[2], f[3]))
        cuenta = {}
        for a in avisos:
            cuenta[(a[0], a[2])] = cuenta.get((a[0], a[2]), 0) + 1
        for (rid, hit), k in sorted(cuenta.items()):
            lineas.append("   aviso %s: «%s» ×%d, dentro de los datos (valores de eventos o de la calibración)"
                          % (rid, hit, k))
    lineas.append("")
    lineas.append("2 · COMPROBACIONES ENTRE MENSAJES")
    for nombre, res, det in cruz:
        lineas.append("   %-8s %s %s" % (res, nombre, det))
        todo_bien &= res == "PASA"
    lineas.append("")
    lineas.append("3 · PRUEBAS EN CONTRA (cada fuga metida a propósito tiene que caer)")
    for nombre, res, det in contra:
        lineas.append("   %-8s %s · %s" % (res, nombre, det))
        todo_bien &= res == "PASA"
    lineas.append("")
    lineas.append("4 · TOKENS ESTIMADOS (método en TOKENS.md) frente a la reserva de %d" % RESERVA_ENTRADA)
    for t in tokens:
        lineas.append("   %-12s %7d car. · sistema %5d + usuario %6d = %6d tokens · margen %+6d (%+.1f %%) · +10 %%: %6d"
                      " · %s" % (t["tipo"], t["caracteres"], t["tokens_sistema"], t["tokens_usuario"], t["tokens_total"],
                                 t["margen"], t["margen_pc"], t["tokens_mas_10pc"],
                                 "cabe también con +10 %" if t["cabe_con_10pc"] else
                                 ("cabe, pero no con +10 %" if t["cabe"] else "SE PASA")))
        for clase, x in sorted(t["tablas"].items()):
            lineas.append("      tabla de %s: %d filas, %d columnas, %d tokens (con «4 decimales fijos» con ceros, %d)"
                          % (clase, x["filas"], len(x["columnas"]), x["tabla"], x["con_ceros_4_fijos"]))
    lineas.append("")
    lineas.append("5 · CALIBRACIÓN DEL ESTIMADOR: el C2 de la ronda 2 rehecho (%d car.) da %d tokens; gpt-oss midió %d "
                  "(error %+.1f %%). La regla vieja, car./2,5 + 64, daba %d." % (
                      cal["caracteres"], cal["estimados"], cal["medidos_gpt_oss"], 100 * cal["error_relativo"],
                      cal["caracteres_entre_2_5_mas_64"]))
    lineas.append("")
    pasados = [t["tipo"] for t in tokens if not t["cabe_con_10pc"]]
    lineas.append("RESULTADO: %s en los validadores, el escáner, los cruces y las pruebas en contra. Tokens: %s." % (
        "TODO PASA" if todo_bien else "HAY COSAS QUE NO PASAN",
        "todos caben en la reserva con un 10 %% de margen" if not pasados else
        "%s NO caben en la reserva de %d con un 10 %% de margen (ver TOKENS.md)" % (", ".join(pasados), RESERVA_ENTRADA)))
    return "\n".join(lineas) + "\n", todo_bien


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("mensajes", nargs="*")
    ap.add_argument("--muestras", action="store_true")
    ap.add_argument("--salida-s1")
    ap.add_argument("--liberacion")
    ap.add_argument("--calibracion", help="la calibración de S3: para la plantilla de la frontera de C3")
    a = ap.parse_args(argv)
    if a.muestras:
        MUESTRAS.mkdir(exist_ok=True)
        for f in MUESTRAS.glob("mensaje_*"):
            f.unlink()
        rutas, shas, obj, validacion = fija_sinteticos()
        msgs = monta_muestras(rutas, shas, obj)
        for clave, m in msgs.items():
            C.escribe_mensaje(m, MUESTRAS, "mensaje_%s" % clave)
        extras = reglas_extra(v2=obj["v2"], salida_s1=obj["salida_s1"])
        plantillas = plantillas_de(obj["v2"], obj["cal_s3"])      # una vez, antes de cualquier parche (M1 de la recomprobación 3)
        contra = pruebas_en_contra(rutas, shas, obj, extras, plantillas, msgs)
        cruz = cruzadas(msgs, v2=obj["v2"])
        tokens = tabla_tokens(msgs)
        cal = calibra_tokens()
        texto, ok = informe(msgs, extras, validacion, contra, cruz, tokens, cal, rutas, shas, plantillas)
        (MUESTRAS / "INFORME_COMPRUEBA.txt").write_text(texto, encoding="utf-8")
        (MUESTRAS / "tokens.json").write_text(json.dumps({"mensajes": tokens, "calibracion": cal}, ensure_ascii=False,
                                                         indent=1) + "\n", encoding="utf-8")
        print(texto)
        return 0 if ok else 1
    if not a.mensajes:
        ap.error("di qué mensajes escanear, o --muestras")
    msgs = {}
    for r in a.mensajes:
        m = json.loads(Path(r).read_text(encoding="utf-8"))
        msgs[m["tipo"]] = m
    v2 = json.loads(Path(a.liberacion).read_text(encoding="utf-8")) if a.liberacion else None
    s1 = json.loads(Path(a.salida_s1).read_text(encoding="utf-8")) if a.salida_s1 else None
    k3 = json.loads(Path(a.calibracion).read_text(encoding="utf-8")) if a.calibracion else None
    extras = reglas_extra(v2=v2, salida_s1=s1)
    plantillas = plantillas_de(v2, k3)
    sin = sorted(t for t in msgs if t in TRAS_S1 and t not in plantillas)
    if sin:
        print("sin plantilla para %s (falta --liberacion o --calibracion): sus reglas de la v2 y de S1 cuentan todo" % sin)
    ok = True
    for tipo, m in msgs.items():
        fallos, avisos = escanea_con_estructura(m, extras, plantillas)
        print("%s · %s · sha %s" % (tipo, "PASA" if not fallos else "NO PASA", m["mensaje_sha"]))
        for f in fallos:
            print("   FALLA %s en %s: «%s» … %s" % (f[0], f[1], f[2], f[3]))
        for x in avisos:
            print("   aviso %s: «%s»" % (x[0], x[2]))
        ok &= not fallos
    for nombre, res, det in cruzadas(msgs, v2=v2):
        print("   %-8s %s %s" % (res, nombre, det))
        ok &= res == "PASA"
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
