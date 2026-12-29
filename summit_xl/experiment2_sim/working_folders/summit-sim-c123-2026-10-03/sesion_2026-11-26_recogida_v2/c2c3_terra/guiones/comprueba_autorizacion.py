#!/usr/bin/env python3
"""Comprueba un AUTORIZACION_<paso>.txt de C2/C3 con Terra en Bedrock ANTES de reservar presupuesto o llamar · 28-nov-2026.

corre_llm.py sólo mira que el fichero exista (lo mismo hace sonda_local.py). Con Bedrock cada llamada cuesta dinero y
con_bedrock.sh reserva el peor caso ANTES de lanzar, así que el lanzador (corre_terra.py) mira esto primero: si no pasa,
no se reserva nada, no se genera clave y no se crea ninguna carpeta. Lo que exige (nuestro; ver LISTO_TERRA.md):

  Sí de Adrián: «<sus palabras, literales>»     ← no vacío, no la plantilla PALABRAS_DE_ADRIAN; en real, tampoco la
                                                   marca del ensayo («PRUEBA EN SECO»)
  Hora: AAAA-MM-DD HH:MM:SS <zona>               ← sacada de `date`; no en el futuro (2 min de holgura) ni de hace más
                                                   de --ventana-h horas (2 por defecto): el sí es «en el momento»
  Clave: terra·<C2|C3>·<sonda|E0|E1|E0·rep1|E0·rep2|E1·rep1|E1·rep2>
                                                 ← el paso que se va a lanzar, y no otro (E0·rep1 = la repetición 1 de
                                                   E0 por transporte, hoja §1.T; 28-nov, ARREGLOS_TERRA.md, punto 1)
  Modelo: … openai.gpt-5.6-terra … config sha256 <el sha anclado de la orden>
                                                 ← el id del punto bedrock-mantle, entero y suelto: una línea con
                                                   «global.openai.gpt-5.6-terra» (el perfil global de bedrock-runtime, el
                                                   de la sonda rechazada de las 17:06) NO vale (28-nov, MANTLE_TERRA.md)

  comprueba_autorizacion.py --fichero F --cond C2 --paso E0 --sha-config H [--ensayo] [--ventana-h 2]
Sale 0 si pasa; 1 con el motivo si no. No imprime nada del fichero salvo lo que falla.
Que una autorización no se use dos veces lo mira corre_terra.py, que tiene el libro: busca en gasto.jsonl su sha256 y,
desde el 28-nov a las 17:3x, las dos huellas de `huellas()`, que no cambian con un byte cambiado fuera de las tres líneas
que cuentan (Sí, Hora, Clave), ni con espacios de más o de menos dentro de ellas.
Copia de antes de las repeticiones: comprueba_autorizacion.py.antes_20261128t; de antes del punto mantle y de las huellas:
comprueba_autorizacion.py.antes_20261128u.
"""
import argparse, datetime, hashlib, re, sys, unicodedata
from pathlib import Path

PLANTILLA = "PALABRAS_DE_ADRIAN"
MARCA_ENSAYO = "PRUEBA EN SECO"
MODELO_ID = "openai.gpt-5.6-terra"                       # el id del punto bedrock-mantle (28-nov, MANTLE_TERRA.md)
RX_MODELO = re.compile(r"(?<![\w.])" + re.escape(MODELO_ID) + r"(?![\w.-])")    # suelto: «global.openai…» no casa
PASOS = ("sonda", "E0", "E1", "E0·rep1", "E0·rep2", "E1·rep1", "E1·rep2")   # las repeticiones: 28-nov (ARREGLOS_TERRA.md)


def _sin_espacios(x):
    return re.sub(r"\s+", "", unicodedata.normalize("NFC", x))


def huellas(fichero):
    """→ (huella, sello) de una autorización, o (None, None) si no tiene una sola línea de cada una.
      huella = sha256 de las líneas «Sí de Adrián:» + «Hora:» + «Clave:», en ese orden y SIN espacios (ni saltos de línea);
      sello  = sha256 de «Hora:» + «Clave:», igual.
    corre_terra.py las apunta en el motivo de gasto.jsonl y las busca antes de reservar. La huella no cambia si se toca
    cualquier byte de las demás líneas (Paso, Modelo, Tope), ni con espacios, tabuladores o líneas en blanco de más; el
    sello tampoco cambia si se tocan las palabras del sí. Lo que ninguna de las dos ve: una copia con la HORA cambiada, que
    para el guion es otra autorización (quién dijo el sí, y cuándo, lo sostiene el agente que la escribe)."""
    try:
        lineas = Path(fichero).read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return None, None
    lineas = [unicodedata.normalize("NFC", x).strip() for x in lineas]
    partes = []
    for cab in ("Sí de Adrián:", "Hora:", "Clave:"):
        xs = [x for x in lineas if x.startswith(cab)]
        if len(xs) != 1:
            return None, None
        partes.append(_sin_espacios(xs[0]))
    h = lambda ps: hashlib.sha256("\n".join(ps).encode("utf-8")).hexdigest()
    return h(partes), h(partes[1:])


def comprueba(fichero, cond, paso, sha_config, ensayo=False, ventana_h=2.0, ahora=None):
    """→ (True, None) o (False, motivo)."""
    f = Path(fichero)
    if cond not in ("C2", "C3") or paso not in PASOS:
        return False, "cond/paso desconocidos: %r %r" % (cond, paso)
    if not f.is_file():
        return False, "no existe el fichero de autorización: %s" % f
    if f.stat().st_size > 4096:
        return False, "el fichero de autorización es demasiado grande para ser una autorización"
    try:
        lineas = f.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        return False, "el fichero de autorización no es UTF-8"
    si = [x for x in lineas if x.startswith("Sí de Adrián:")]
    if len(si) != 1:
        return False, "hace falta exactamente una línea «Sí de Adrián: «…»» (hay %d)" % len(si)
    m = re.fullmatch(r"Sí de Adrián: «(.*)»\s*", si[0])
    if not m:
        return False, "la línea del sí no tiene la forma «Sí de Adrián: «…»»"
    palabras = m.group(1).strip()
    if not palabras or not re.search(r"\w", palabras):
        return False, "PLANTILLA VACÍA: el sí de Adrián está vacío (se rellena en el momento con sus palabras literales)"
    if PLANTILLA in palabras or "<" in palabras and ">" in palabras and "palabras" in palabras.lower():
        return False, "PLANTILLA VACÍA: sigue la plantilla %s en lugar de las palabras de Adrián" % PLANTILLA
    if not ensayo and MARCA_ENSAYO.lower() in palabras.lower():
        return False, "la autorización es del ensayo en seco («%s»): en real no vale" % MARCA_ENSAYO
    hs = [x for x in lineas if x.startswith("Hora:")]
    if len(hs) != 1:
        return False, "hace falta exactamente una línea «Hora: …» (sacada de `date`)"
    mh = re.fullmatch(r"Hora: (\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})(?: \S+)?\s*", hs[0])
    if not mh:
        return False, "la hora no tiene la forma AAAA-MM-DD HH:MM:SS ZONA (la de `date`): %r" % hs[0][:60]
    hora = datetime.datetime.strptime(mh.group(1), "%Y-%m-%d %H:%M:%S")
    ahora = ahora or datetime.datetime.now()
    if hora - ahora > datetime.timedelta(minutes=2):
        return False, "la hora de la autorización está en el futuro (%s)" % mh.group(1)
    if ahora - hora > datetime.timedelta(hours=ventana_h):
        return False, ("la autorización es de hace más de %.1f h (%s): el sí es en el momento; hace falta uno nuevo"
                       % (ventana_h, mh.group(1)))
    clave = "Clave: terra·%s·%s" % (cond, paso)
    if clave not in [x.strip() for x in lineas]:
        return False, "la autorización no es de este paso: falta la línea «%s»" % clave
    mod = [x for x in lineas if x.startswith("Modelo:")]
    if len(mod) != 1 or not RX_MODELO.search(mod[0]) or ("config sha256 %s" % sha_config) not in mod[0]:
        return False, "la línea «Modelo:» no nombra %s con la config sha256 %s" % (MODELO_ID, sha_config)
    if len([x for x in lineas if x.startswith("Clave:")]) != 1 or None in huellas(f):
        return False, "hace falta exactamente una línea «Clave: …» (y una de sí y una de hora) para sacar la huella"
    return True, None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fichero", required=True); ap.add_argument("--cond", required=True)
    ap.add_argument("--paso", required=True, choices=PASOS); ap.add_argument("--sha-config", required=True)
    ap.add_argument("--ensayo", action="store_true"); ap.add_argument("--ventana-h", type=float, default=2.0)
    a = ap.parse_args()
    ok, motivo = comprueba(a.fichero, a.cond, a.paso, a.sha_config, a.ensayo, a.ventana_h)
    if not ok:
        print("autorización NO válida: %s" % motivo, file=sys.stderr)
        sys.exit(1)
    print("autorización válida para terra·%s·%s" % (a.cond, a.paso))


if __name__ == "__main__":
    main()
