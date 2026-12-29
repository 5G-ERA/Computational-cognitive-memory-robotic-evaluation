#!/usr/bin/env python3
"""Comprueba un AUTORIZACION_<paso>.txt de C2/C3 con un modelo de Bedrock por mantle ANTES de reservar o llamar ·
28-nov-2026. Sale de c2c3_terra/guiones/comprueba_autorizacion.py (880f7da2…), con los arreglos de su última revisión.

corre_llm.py y la sonda sólo miran que el fichero exista. Aquí cada llamada cuesta dinero y con_bedrock.sh reserva el
peor caso ANTES de lanzar, así que el lanzador mira esto primero. Lo que exige (nuestro; ver LISTO_MANTLE.md):

  Sí de Adrián: «<sus palabras, literales>»   ← una sola línea; no vacía, no la plantilla PALABRAS_DE_ADRIAN; en real,
                                                 tampoco la marca del ensayo («PRUEBA EN SECO»)
  Hora: AAAA-MM-DD HH:MM:SS ZONA               ← una sola línea, EXACTAMENTE así: dígitos ASCII, un espacio entre fecha,
                                                 hora y zona, nada detrás. La fecha y la hora tienen que existir (una
                                                 hora imposible se rechaza sin romper nada), la ZONA tiene que ser la
                                                 de esta máquina a esa hora (la que escribe `date`), y el instante no
                                                 puede estar en el futuro ni ser de hace más de 2 h
  Clave: mantle·<alias>·<C2|C3>·<paso>         ← una sola línea: el alias, la condición y el paso que se van a lanzar
  Modelo: … <id del modelo> … config sha256 <sha de la configuración de la orden>
                                               ← una sola línea: el id suelto y el sha entero de ESA variante

EL SELLO DE UN SOLO USO (arreglo del 28-nov tras la revisión de c2c3_terra): es el sha256 del INSTANTE y de nada más:
los 19 caracteres «AAAA-MM-DD HH:MM:SS», sin la zona, sin la Clave y sin las palabras. Antes era el sha256 de las líneas
Hora + Clave, y una autorización ya gastada volvía a valer si se le editaba a mano la zona o la Clave. Ahora, cualquier
copia de una autorización gastada que conserve su instante —con otra zona, otra clave, otro paso, otras palabras, otro
modelo, con espacios o líneas de más— tiene el MISMO sello, y el lanzador la rechaza. Lo que el sello no ve: una copia
con el INSTANTE cambiado, que para el guion es otra autorización (quién dijo el sí, y cuándo, lo sostiene quien la
escribe).

  comprueba_autorizacion.py --fichero F --alias A --cond C2 --paso E0 --sha-config H [--ensayo] [--ventana-h 2]
Sale 0 si vale; 3 con el motivo si no (nunca con una traza); 2 si la orden está mal escrita. No imprime nada del
fichero salvo lo que falla.
"""
import argparse, datetime, re, sys, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402

PLANTILLA, MARCA_ENSAYO, PASOS = MC.PLANTILLA_SI, MC.MARCA_ENSAYO, MC.PASOS
MAX_BYTES = 4096
RX_SI = re.compile(r"Sí de Adrián: «(.*)»")
RX_HORA = re.compile(r"Hora: ([0-9]{4})-([0-9]{2})-([0-9]{2}) ([0-9]{2}):([0-9]{2}):([0-9]{2}) ([A-Za-z0-9+-]{1,8})")
FUTURO_S = 5.0                 # holgura por si el reloj da un paso atrás entre `date` y la comprobación
# Todo carácter de control salvo el salto de línea: las categorías Unicode Cc (U+0000–001F y U+007F–009F), Zl y Zp.
RX_CONTROL = re.compile("[\x00-\x09\x0b-\x1f\x7f-\x9f\u2028\u2029]")


def rx_modelo(modelo_id):
    """El id suelto: «global.<id>», «<id>-otro» o «<id>.x» no casan."""
    return re.compile(r"(?<![\w.:/-])" + re.escape(modelo_id) + r"(?![\w.:/-])")


def _epoca(a, m, d, hh, mm, ss, zona):
    """El instante en hora de esta máquina → segundos Unix, o None si esa fecha y hora no existen aquí con esa zona.
    (Prueba con y sin horario de verano: en la hora repetida de octubre la zona distingue las dos.)"""
    try:
        datetime.datetime(a, m, d, hh, mm, ss)
    except ValueError:
        return None
    for dst in (0, 1, -1):
        try:
            e = time.mktime((a, m, d, hh, mm, ss, 0, 0, dst))
            lt = time.localtime(e)
        except (OverflowError, ValueError, OSError):
            continue
        if tuple(lt[:6]) == (a, m, d, hh, mm, ss) and time.strftime("%Z", lt) == zona:
            return e
    return None


def analiza(datos):
    """Los bytes de una autorización → {"motivo": None | por qué no tiene forma de autorización, "palabras", "instante"
    («AAAA-MM-DD HH:MM:SS»), "zona", "epoca", "clave" (la línea entera), "modelo" (la línea entera), "sello"}.
    No mira la ventana de tiempo ni para qué paso es: eso es de comprueba_datos()."""
    r = {"motivo": None, "palabras": None, "instante": None, "zona": None, "epoca": None, "clave": None, "modelo": None,
         "sello": None}

    def mal(motivo):
        r["motivo"] = motivo
        return r
    if not isinstance(datos, (bytes, bytearray)):
        return mal("la autorización no son bytes")
    if len(datos) > MAX_BYTES:
        return mal("el fichero de autorización es demasiado grande para ser una autorización")
    try:
        txt = bytes(datos).decode("utf-8")
    except UnicodeDecodeError:
        return mal("el fichero de autorización no es UTF-8")
    mc = RX_CONTROL.search(txt)
    if mc:
        return mal("el fichero de autorización lleva caracteres de control (U+%04X): se escribe con "
                   "escribe_autorizacion.py" % ord(mc.group(0)))
    lineas = txt.split("\n")
    si = [x for x in lineas if x.startswith("Sí de Adrián:")]
    if len(si) != 1:
        return mal("hace falta exactamente una línea «Sí de Adrián: «…»» (hay %d)" % len(si))
    m = RX_SI.fullmatch(si[0])
    if not m:
        return mal("la línea del sí no tiene la forma «Sí de Adrián: «…»» (sin nada detrás)")
    palabras = m.group(1).strip()
    if not palabras or not re.search(r"\w", palabras):
        return mal("PLANTILLA VACÍA: el sí de Adrián está vacío (se rellena en el momento con sus palabras literales)")
    if PLANTILLA in palabras or ("<" in palabras and ">" in palabras and "palabras" in palabras.lower()):
        return mal("PLANTILLA VACÍA: sigue la plantilla %s en lugar de las palabras de Adrián" % PLANTILLA)
    r["palabras"] = palabras
    hs = [x for x in lineas if x.startswith("Hora:")]
    if len(hs) != 1:
        return mal("hace falta exactamente una línea «Hora: …» (sacada de `date`); hay %d" % len(hs))
    mh = RX_HORA.fullmatch(hs[0])
    if not mh:
        return mal("la hora no tiene la forma «Hora: AAAA-MM-DD HH:MM:SS ZONA» (dígitos ASCII, la de `date`, sin nada "
                   "detrás): %r" % hs[0][:60])
    a, mes, d, hh, mm, ss = (int(x) for x in mh.groups()[:6])
    zona = mh.group(7)
    epoca = _epoca(a, mes, d, hh, mm, ss, zona)
    if epoca is None:
        return mal("HORA IMPOSIBLE: %s no es una fecha y hora que exista en esta máquina con la zona «%s»"
                   % (hs[0][6:25], zona))
    r["instante"] = "%04d-%02d-%02d %02d:%02d:%02d" % (a, mes, d, hh, mm, ss)
    r["zona"], r["epoca"] = zona, epoca
    r["sello"] = MC.sello_de_instante(r["instante"])
    cl = [x for x in lineas if x.startswith("Clave:")]
    if len(cl) != 1:
        return mal("hace falta exactamente una línea «Clave: …» (hay %d)" % len(cl))
    r["clave"] = cl[0]
    mod = [x for x in lineas if x.startswith("Modelo:")]
    if len(mod) != 1:
        return mal("hace falta exactamente una línea «Modelo: …» (hay %d)" % len(mod))
    r["modelo"] = mod[0]
    return r


def comprueba_datos(datos, alias, modelo_id, cond, paso, sha_config, ensayo=False, ventana_h=MC.VENTANA_H, ahora=None):
    """→ (True, None) o (False, motivo). `ahora`: segundos Unix (por defecto, el reloj)."""
    return juzga(analiza(datos), alias, modelo_id, cond, paso, sha_config, ensayo, ventana_h, ahora)


def juzga(an, alias, modelo_id, cond, paso, sha_config, ensayo=False, ventana_h=MC.VENTANA_H, ahora=None):
    """Lo mismo que comprueba_datos(), sobre lo que ya devolvió analiza()."""
    if cond not in MC.CONDS or paso not in PASOS:
        return False, "cond/paso desconocidos: %r %r" % (cond, paso)
    if an["motivo"]:
        return False, an["motivo"]
    if not ensayo and MARCA_ENSAYO.lower() in an["palabras"].lower():
        return False, "la autorización es del ensayo en seco («%s»): en real no vale" % MARCA_ENSAYO
    ahora = time.time() if ahora is None else ahora
    if an["epoca"] - ahora > FUTURO_S:
        return False, "la hora de la autorización está en el futuro (%s)" % an["instante"]
    if ahora - an["epoca"] > ventana_h * 3600:
        return False, ("la autorización es de hace más de %.1f h (%s): el sí es en el momento; hace falta uno nuevo"
                       % (ventana_h, an["instante"]))
    esperada = "Clave: " + MC.clave(alias, cond, paso)
    if an["clave"] != esperada:
        return False, "la autorización no es de este paso: su línea de clave no es «%s»" % esperada
    if not rx_modelo(modelo_id).search(an["modelo"]) or ("config sha256 %s" % sha_config) not in an["modelo"]:
        return False, "la línea «Modelo:» no nombra %s con la config sha256 %s" % (modelo_id, sha_config)
    return True, None


def lee(fichero):
    """Los bytes del fichero (como mucho MAX_BYTES + 1) o (None, motivo)."""
    f = Path(fichero)
    try:
        if not f.is_file():
            return None, "no existe el fichero de autorización: %s" % f
        with open(f, "rb") as h:
            return h.read(MAX_BYTES + 1), None
    except OSError as e:
        return None, "no se lee el fichero de autorización: %s" % e


def comprueba(fichero, alias, modelo_id, cond, paso, sha_config, ensayo=False, ventana_h=MC.VENTANA_H, ahora=None):
    datos, motivo = lee(fichero)
    if datos is None:
        return False, motivo
    return comprueba_datos(datos, alias, modelo_id, cond, paso, sha_config, ensayo, ventana_h, ahora)


def sello(fichero):
    """→ (sello, instante) de una autorización, o (None, None) si no tiene forma de autorización."""
    datos, _ = lee(fichero)
    if datos is None:
        return None, None
    an = analiza(datos)
    return (None, None) if an["motivo"] else (an["sello"], an["instante"])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fichero", required=True); ap.add_argument("--alias", required=True)
    ap.add_argument("--cond", required=True, choices=MC.CONDS); ap.add_argument("--paso", required=True, choices=PASOS)
    ap.add_argument("--sha-config", required=True); ap.add_argument("--modelo", help="id del modelo (si no, el del alias)")
    ap.add_argument("--ensayo", action="store_true"); ap.add_argument("--ventana-h", type=float, default=MC.VENTANA_H)
    a = ap.parse_args()
    try:
        modelo = a.modelo or MC.MODELOS[a.alias]["id"]
        ok, motivo = comprueba(a.fichero, a.alias, modelo, a.cond, a.paso, a.sha_config, a.ensayo, a.ventana_h)
    except KeyError:
        ok, motivo = False, "alias desconocido (%r): pasa --modelo" % a.alias
    except Exception as e:                                   # nunca una traza: si no se puede comprobar, no vale
        ok, motivo = False, "no se pudo comprobar (%s: %s)" % (type(e).__name__, e)
    if not ok:
        print("autorización NO válida: %s" % motivo, file=sys.stderr)
        sys.exit(3)
    print("autorización válida para %s" % MC.clave(a.alias, a.cond, a.paso))


if __name__ == "__main__":
    main()
