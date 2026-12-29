#!/usr/bin/env python3
"""Escribe real/C?/AUTORIZACION_<paso>.txt con las palabras de Adrián SIN pasarlas por el shell · 28-nov-2026
(ARREGLOS_TERRA.md, punto 4).

Hasta hoy las órdenes 1, 3 y 9 metían las palabras dentro de las comillas dobles de un printf: un «$», una comilla doble o
un acento grave en lo que Adrián escribiera lo interpretaba el shell (y «$(…)» o «`…`» se EJECUTABA). Ahora las palabras
llegan por la entrada estándar desde un heredoc ENTRECOMILLADO (el shell no toca nada entre las dos líneas de
FIN_DEL_SI_DE_ADRIAN_TERRA), o desde un fichero escrito con la herramienta de escritura (--palabras-de F, sin shell), y se
copian tal cual a la línea «Sí de Adrián: «…»».

  escribe_autorizacion.py --cond C2 --paso sonda --salida real/C2/AUTORIZACION_sonda.txt <<'FIN_DEL_SI_DE_ADRIAN_TERRA'
  …las palabras de Adrián, literales…
  FIN_DEL_SI_DE_ADRIAN_TERRA
  escribe_autorizacion.py --cond C2 --paso E0 --salida … --palabras-de FICHERO

  · Varias líneas → una sola, unidas con « / » (y lo dice): la autorización lleva UNA línea de sí, y una línea nueva no
    puede colar otra «Clave:» u otra «Hora:».
  · No juzga las palabras: eso lo hace comprueba_autorizacion.py al lanzar. La plantilla PALABRAS_DE_ADRIAN se escribe tal
    cual y luego se rechaza.
  · No pisa una autorización que ya exista (una autorización es un registro; para repetir la sonda se renombra antes).
  · La hora sale de `date`. El resto de líneas (Clave, Paso, Modelo, Tope) son las de siempre.
  · 28-nov 17:3x (MANTLE_TERRA.md): la línea «Modelo:» nombra el punto bedrock-mantle y su id (openai.gpt-5.6-terra) con
    el sha de la configuración nueva, e imprime además la huella y el sello de la autorización (las que corre_terra.py
    apunta en gasto.jsonl y busca antes de reservar). Copia de antes: escribe_autorizacion.py.antes_20261128u.
"""
import argparse, hashlib, json, os, subprocess, sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import escribe_ordenes_terra as EO  # noqa: E402
import comprueba_autorizacion as CA  # noqa: E402

CARPETA_REAL = Path("/Users/adrianlendinezibanez/Documents/_agentes/bedrock_exp2_2026-11-27")
MAX_BYTES = 2000


def que(cond, paso):
    """(descripción del paso, llamadas que reserva)."""
    if paso == "sonda":
        return "sonda de C2 y C3 (1 llamada, sin datos del experimento)", 1
    if paso == "E0":
        return "E0 de %s (5 llamadas, mensajes sha256 %s)" % (cond, EO.CONDS[cond]["mensajes"]), 5
    if paso == "E1":
        return "E1 de %s (5 llamadas nuevas, mismo prompt y misma configuración)" % cond, 5
    t, k = paso.split("·rep")
    return ("repetición %s de %s de %s por transporte (5 llamadas nuevas en carpeta nueva, mismo prompt y misma "
            "configuración; hoja §1.T)" % (k, t, cond)), 5


def tope_usd():
    ens = os.environ.get("TERRA_ENSAYO")
    f = (Path(ens) / "con_bedrock_copia" / "tope.json") if ens else (CARPETA_REAL / "tope.json")
    return json.loads(f.read_text())["tope_usd"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cond", required=True, choices=("C2", "C3"))
    ap.add_argument("--paso", required=True, choices=CA.PASOS)
    ap.add_argument("--salida", required=True)
    ap.add_argument("--palabras-de", help="fichero con las palabras (escrito sin shell); si no, la entrada estándar")
    a = ap.parse_args()
    if a.paso == "sonda" and a.cond != "C2":
        sys.exit("la sonda es una sola, la de C2")
    if a.palabras_de:
        crudo = Path(a.palabras_de).read_bytes()
    else:
        if sys.stdin.isatty():
            sys.exit("las palabras llegan por un heredoc entrecomillado (<<'FIN_DEL_SI_DE_ADRIAN_TERRA') o --palabras-de")
        crudo = sys.stdin.buffer.read()
    try:
        txt = crudo.decode("utf-8")
    except UnicodeDecodeError:
        sys.exit("las palabras no son UTF-8")
    lineas = [x.strip() for x in txt.replace("\r\n", "\n").replace("\r", "\n").split("\n")]
    lineas = [x for x in lineas if x]
    palabras = " / ".join(lineas)
    if len(palabras.encode("utf-8")) > MAX_BYTES:
        sys.exit("las palabras pasan de %d bytes: no es un sí" % MAX_BYTES)
    descr, n = que(a.cond, a.paso)
    hora = subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()
    cuerpo = ("Sí de Adrián: «%s»\nHora: %s\nClave: terra·%s·%s\nPaso: %s\nModelo: %s · config sha256 %s\n"
              "Tope: %s $ (bedrock_exp2_2026-11-27/tope.json); esta orden reserva %d llamada(s) en el peor caso\n"
              % (palabras, hora, a.cond, a.paso, descr, EO.MODELO, EO.SHA_CONFIG, ("%g" % tope_usd()), n))
    s = Path(a.salida)
    s.parent.mkdir(parents=True, exist_ok=True)
    try:
        with open(s, "x", encoding="utf-8") as f:            # «x»: si ya existe, no se pisa
            f.write(cuerpo)
    except FileExistsError:
        sys.exit("%s ya existe: una autorización no se pisa (para repetir la sonda, renómbrala antes con su carpeta)" % s)
    hu, se = CA.huellas(s)
    print("autorización escrita: %s · sha256 %s · huella %s · sello %s · terra·%s·%s%s" % (
        s, hashlib.sha256(s.read_bytes()).hexdigest(), hu, se, a.cond, a.paso,
        " · el sí tenía %d líneas: unidas con « / »" % len(lineas) if len(lineas) > 1 else ""))


if __name__ == "__main__":
    main()
