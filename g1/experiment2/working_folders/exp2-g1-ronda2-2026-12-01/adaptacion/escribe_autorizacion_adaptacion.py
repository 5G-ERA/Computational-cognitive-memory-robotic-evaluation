#!/usr/bin/env python3
"""Escribe la autorización de UNA tanda de la adaptación (fase 12, G1 simulado) con las palabras de Adrián SIN pasarlas por el
shell · 1-dic-2026. Es escribe_autorizacion.py de c2c3_mantle/guiones (que no se toca) con otra clave y otro «Paso:».

  escribe_autorizacion_adaptacion.py --cond C2A|C3A --salida <fase12>/real/C2A/AUTORIZACION_E0.txt <<'FIN_DEL_SI_DE_ADRIAN_MANTLE'
  …las palabras de Adrián, literales…
  FIN_DEL_SI_DE_ADRIAN_MANTLE
  escribe_autorizacion_adaptacion.py --cond C2A --salida … --palabras-de FICHERO

  · La forma es la de la construcción, línea a línea: «Sí de Adrián: «…»», «Hora:» (de `date`), «Clave:
    mantle·kimi-k2.5·C2A·E0», «Paso:» (con la huella ENTERA de los mensajes de la preparación que se va a mandar),
    «Modelo:» (id, variante «pleno» y el sha256 de su configuración, de VARIANTES.json de kimi-k2.5) y «Tope:».
  · Varias líneas de sí → una, unidas con « / ». No juzga las palabras: eso lo hace el lanzador. No pisa una que exista.
  · El sello de un solo uso es el sha256 del instante: si ese segundo ya está en el libro, en una autorización de kimi-k2.5
    o de la adaptación, o entre las gastadas del 28-nov, espera al segundo siguiente.
"""
import argparse
import json
import sys
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
G = Path("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-26_recogida_v2/c2c3_mantle/guiones")
sys.path.insert(0, str(G))
sys.path.insert(0, str(AQUI))
sys.dont_write_bytecode = True
import mantle_comun as MC              # noqa: E402
import comprueba_autorizacion as CA    # noqa: E402
import escribe_autorizacion as EA      # noqa: E402  (palabras_en_una_linea, MAX_BYTES: las mismas reglas)
import lanza_adaptacion as LA          # noqa: E402  (las preparaciones fijadas y las condiciones)

ALIAS, VARIANTE, PASO, N = "kimi-k2.5", "pleno", "E0", 5


def sellos_vistos(ens):
    vistos = set(MC.SELLOS_GASTADOS)
    try:
        libro = " ".join(MC.filas_libro(MC.carpeta_bedrock(ens)))
    except (OSError, UnicodeDecodeError):
        libro = ""
    carpetas = [LA.raiz(ens) / "real" / c for c in LA.PREPS]
    if not ens:
        carpetas += [d / "real" / c for d in MC.MANTLE.iterdir() if (d / "config" / "VARIANTES.json").is_file() for c in MC.CONDS]
    for c in carpetas:
        if c.is_dir():
            for f in c.glob("AUTORIZACION*.txt"):
                s, _ = CA.sello(f)
                if s:
                    vistos.add(s)
    return vistos, libro


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cond", required=True, choices=tuple(LA.PREPS))
    ap.add_argument("--salida", required=True)
    ap.add_argument("--palabras-de")
    a = ap.parse_args()
    ens = MC.ensayo_dir()
    s = Path(a.salida)
    esperada = (LA.raiz(ens) / "real" / a.cond / "AUTORIZACION_E0.txt").resolve()
    if s.resolve() != esperada:
        sys.exit("la autorización de %s va a %s" % (a.cond, esperada))
    if s.exists():
        sys.exit("%s ya existe: una autorización no se pisa" % s)
    prep, h_men = LA.PREPS[a.cond]
    if ens is None and MC.sha(prep / "mensajes.json") != h_men:
        sys.exit("los mensajes de %s no son los fijados en el lanzador" % a.cond)
    v = MC.lee_variantes(LA.K)
    x = v["variantes"][VARIANTE]
    if a.palabras_de:
        crudo = Path(a.palabras_de).read_bytes()
    else:
        if sys.stdin.isatty():
            sys.exit("las palabras llegan por un heredoc entrecomillado (<<'%s') o --palabras-de" % MC.FIN_SI)
        crudo = sys.stdin.buffer.read()
    try:
        palabras, n_lineas = EA.palabras_en_una_linea(crudo.decode("utf-8"))
    except UnicodeDecodeError:
        sys.exit("las palabras no son UTF-8")
    if len(palabras.encode("utf-8")) > EA.MAX_BYTES:
        sys.exit("las palabras pasan de %d bytes: no es un sí" % EA.MAX_BYTES)
    descr = ("E0 de %s: adaptación de %s al G1 simulado, RONDA 2 · fase 12b (5 llamadas, mensajes sha256 %s)"
             % (a.cond, LA.COND_LLM[a.cond], h_men))
    tope = json.loads((MC.carpeta_bedrock(ens) / "tope.json").read_text())["tope_usd"]
    vistos, libro = sellos_vistos(ens)
    for _ in range(6):
        hora = MC.hora()
        sello = MC.sello_de_instante(hora[:19]) if len(hora) >= 19 else None
        if sello and sello not in vistos and sello not in libro:
            break
        time.sleep(1.05)
    else:
        sys.exit("no se consigue un instante que no esté ya usado")
    cuerpo = ("Sí de Adrián: «%s»\nHora: %s\nClave: %s\nPaso: %s\n"
              "Modelo: %s en Amazon Bedrock por el punto bedrock-mantle (%s, %s; variante «%s»: %s) · config sha256 %s\n"
              "Tope: %s $ (bedrock_exp2_2026-11-27/tope.json); esta orden reserva %d llamada(s) en el peor caso\n"
              % (palabras, hora, MC.clave(ALIAS, a.cond, PASO), descr, v["nombre"], v["modelo"], MC.REGION, VARIANTE,
                 MC.descripcion_variante(x["decodificacion"], v["limite_tokens"]), x["sha256"], ("%g" % tope), N))
    s.parent.mkdir(parents=True, exist_ok=True)
    with open(s, "x", encoding="utf-8") as f:
        f.write(cuerpo)
    se, inst = CA.sello(s)
    print("autorización escrita: %s · sha256 %s · sello %s · instante %s · %s%s" % (
        s, MC.sha(s), se, inst, MC.clave(ALIAS, a.cond, PASO),
        " · el sí tenía %d líneas: unidas con « / »" % n_lineas if n_lineas > 1 else ""))


if __name__ == "__main__":
    main()
