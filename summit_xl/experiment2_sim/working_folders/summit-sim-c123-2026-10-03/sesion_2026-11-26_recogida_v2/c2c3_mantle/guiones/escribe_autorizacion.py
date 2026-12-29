#!/usr/bin/env python3
"""Escribe <alias>/real/C?/AUTORIZACION_<paso>.txt con las palabras de Adrián SIN pasarlas por el shell · 28-nov-2026.
Sale de c2c3_terra/guiones/escribe_autorizacion.py (6a9f57c1…).

Las palabras llegan por la entrada estándar desde un heredoc ENTRECOMILLADO (el shell no toca nada entre las dos líneas
de FIN_DEL_SI_DE_ADRIAN_MANTLE), o desde un fichero escrito con la herramienta de escritura (--palabras-de F, sin
shell), y se copian tal cual a la línea «Sí de Adrián: «…»».

  escribe_autorizacion.py --alias kimi-k2.5 [--variante pleno] --cond C2 --paso sonda --salida …/real/C2/AUTORIZACION_sonda.txt <<'FIN_DEL_SI_DE_ADRIAN_MANTLE'
  …las palabras de Adrián, literales…
  FIN_DEL_SI_DE_ADRIAN_MANTLE
  escribe_autorizacion.py --alias … --cond C2 --paso E0 --salida … --palabras-de FICHERO

  · Varias líneas → una sola, unidas con « / » (y lo dice): la autorización lleva UNA línea de sí, y una línea nueva no
    puede colar otra «Clave:» u otra «Hora:». Los tabuladores y demás caracteres de control pasan a un espacio.
  · No juzga las palabras: eso lo hace comprueba_autorizacion.py al lanzar. La plantilla PALABRAS_DE_ADRIAN se escribe
    tal cual y luego se rechaza.
  · No pisa una autorización que ya exista (es un registro; para repetir la sonda se aparta antes con aparta_sonda.py).
  · La hora sale de `date`. Como el sello de un solo uso es el sha256 de ese instante, dos autorizaciones no pueden
    llevar el mismo segundo: si el instante ya está en el libro, en otra autorización de la carpeta o entre las gastadas
    del 28-nov, espera al segundo siguiente.
  · La línea «Modelo:» nombra el id del modelo, la variante y el sha256 de SU configuración (la que dice VARIANTES.json
    del alias, comprobada contra el fichero): una autorización vale para una variante y no para otra.
Imprime el sha256 del fichero, su sello y su instante (lo que el lanzador apunta en gasto.jsonl y busca antes de reservar).
"""
import argparse, json, sys, time, unicodedata
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mantle_comun as MC  # noqa: E402
import comprueba_autorizacion as CA  # noqa: E402

MAX_BYTES = 2000


def que(cond, paso):
    """(descripción del paso, llamadas que reserva)."""
    if paso == "sonda":
        return "sonda de C2 y C3 (1 llamada, sin datos del experimento)", 1
    if paso == "E0":
        return "E0 de %s (5 llamadas, mensajes sha256 %s)" % (cond, MC.PREPS[cond][1]), 5
    if paso == "E1":
        return "E1 de %s (5 llamadas nuevas, mismo prompt y misma configuración)" % cond, 5
    t, k = paso.split("·rep")
    return ("repetición %s de %s de %s por transporte (5 llamadas nuevas en carpeta nueva, mismo prompt y misma "
            "configuración; hoja §1.T)" % (k, t, cond)), 5


def palabras_en_una_linea(txt):
    """→ (palabras, nº de líneas). Cualquier salto de línea (también U+2028, VT, FF…) parte; el resto de caracteres de
    control pasa a un espacio."""
    lineas = []
    for x in txt.splitlines():
        x = "".join(" " if unicodedata.category(ch) in ("Cc", "Zl", "Zp") else ch for ch in x).strip()
        if x:
            lineas.append(x)
    return " / ".join(lineas), len(lineas)


def sellos_vistos(salida, ens):
    """Los sellos que ya existen: los de las filas del libro, los gastados del 28-nov y los de las demás autorizaciones
    de la carpeta real del alias (y, en real, de los demás alias). Sólo para no repetir un instante."""
    vistos = set(MC.SELLOS_GASTADOS)
    try:
        libro = " ".join(MC.filas_libro(MC.carpeta_bedrock(ens)))
    except (OSError, UnicodeDecodeError):
        libro = ""
    reales = [Path(salida).resolve().parent.parent]
    if not ens:
        reales += [d / "real" for d in MC.MANTLE.iterdir() if (d / "config" / "VARIANTES.json").is_file()]
    for r in reales:
        for cond in MC.CONDS:
            if (r / cond).is_dir():
                for f in (r / cond).glob("AUTORIZACION*.txt"):
                    s, _ = CA.sello(f)
                    if s:
                        vistos.add(s)
    return vistos, libro


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--alias", required=True)
    ap.add_argument("--variante", default="pleno")
    ap.add_argument("--cond", required=True, choices=MC.CONDS)
    ap.add_argument("--paso", required=True, choices=MC.PASOS)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--palabras-de", help="fichero con las palabras (escrito sin shell); si no, la entrada estándar")
    ap.add_argument("--dir-alias", help="la carpeta del alias (por defecto, c2c3_mantle/<alias>)")
    a = ap.parse_args()
    if a.paso == "sonda" and a.cond != "C2":
        sys.exit("la sonda es una sola, la de C2")
    try:
        ens = MC.ensayo_dir()
        d = Path(a.dir_alias) if a.dir_alias else MC.dir_alias(a.alias)
        v = MC.lee_variantes(d)
    except (ValueError, OSError, KeyError) as e:
        sys.exit("no se puede escribir la autorización: %s" % e)
    if a.variante not in v["variantes"]:
        sys.exit("variante desconocida: %r (las de %s: %s)" % (a.variante, a.alias, ", ".join(v["variantes"])))
    x = v["variantes"][a.variante]
    if a.palabras_de:
        crudo = Path(a.palabras_de).read_bytes()
    else:
        if sys.stdin.isatty():
            sys.exit("las palabras llegan por un heredoc entrecomillado (<<'%s') o --palabras-de" % MC.FIN_SI)
        crudo = sys.stdin.buffer.read()
    try:
        txt = crudo.decode("utf-8")
    except UnicodeDecodeError:
        sys.exit("las palabras no son UTF-8")
    palabras, n_lineas = palabras_en_una_linea(txt)
    if len(palabras.encode("utf-8")) > MAX_BYTES:
        sys.exit("las palabras pasan de %d bytes: no es un sí" % MAX_BYTES)
    descr, n = que(a.cond, a.paso)
    s = Path(a.salida)
    if s.exists():
        sys.exit("%s ya existe: una autorización no se pisa (para repetir la sonda, apártala antes con su carpeta: "
                 "aparta_sonda.py)" % s)
    tope = json.loads((MC.carpeta_bedrock(ens) / "tope.json").read_text())["tope_usd"]
    vistos, libro = sellos_vistos(s, ens)
    for _ in range(6):                                   # un instante nuevo: el sello es el sha256 del instante
        hora = MC.hora()
        sello = MC.sello_de_instante(hora[:19]) if len(hora) >= 19 else None
        if sello and sello not in vistos and sello not in libro:
            break
        time.sleep(1.05)
    else:
        sys.exit("no se consigue un instante que no esté ya usado: algo va mal con el reloj")
    cuerpo = ("Sí de Adrián: «%s»\nHora: %s\nClave: %s\nPaso: %s\n"
              "Modelo: %s en Amazon Bedrock por el punto bedrock-mantle (%s, %s; variante «%s»: %s) · config sha256 %s\n"
              "Tope: %s $ (bedrock_exp2_2026-11-27/tope.json); esta orden reserva %d llamada(s) en el peor caso\n"
              % (palabras, hora, MC.clave(a.alias, a.cond, a.paso), descr, v["nombre"], v["modelo"], MC.REGION,
                 a.variante, MC.descripcion_variante(x["decodificacion"], v["limite_tokens"]), x["sha256"],
                 ("%g" % tope), n))
    s.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(s, "x", encoding="utf-8") as f:            # «x»: si ya existe, no se pisa
            f.write(cuerpo)
    except FileExistsError:
        sys.exit("%s ya existe: una autorización no se pisa" % s)
    se, inst = CA.sello(s)
    print("autorización escrita: %s · sha256 %s · sello %s · instante %s · %s · variante %s%s" % (
        s, MC.sha(s), se, inst, MC.clave(a.alias, a.cond, a.paso), a.variante,
        " · el sí tenía %d líneas: unidas con « / »" % n_lineas if n_lineas > 1 else ""))


if __name__ == "__main__":
    main()
