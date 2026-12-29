#!/usr/bin/python3
"""LA SONDA del brazo «claude-opus-cc» con el CLIENTE GUARDADO · 21-dic-2026.

Es la orden «sonda» del lanzador de tandas del brazo (maquinaria/tandas/lanza_tanda_c3.py, sin cambiar un byte) con el cambio en
memoria de cliente_opus.py (huella fijada aquí): la configuración de la CLI es la de config/ de esta carpeta y la guarda invoca la
copia guardada del cliente 2.1.353. El relevo de Opus exige una sonda que pase, de ESTA configuración y de menos de 24 h
(mantle_r3.sonda_vigente): las del 14-dic, con la configuración 1bf326dac352…, no valen.

Lo que hace la orden: una o dos llamadas de una palabra a Opus («Reply with the single word: ok»), con la autorización de un solo
uso que lleva las palabras de Adrián; imprime SÓLO rc, estado, modelo servido, tokens, duración y si contestó exactamente «ok».
Escribe en el árbol del brazo (tandas/real/sonda_cli/ y tandas/real/libro_cli.jsonl), como la del 14-dic.
ES UNA LLAMADA AL MODELO: sólo con el sí de Adrián en ese momento. Si no pasa, NO se repite: se le dice a Adrián.
    /usr/bin/python3 -I -B sonda_opus.py sonda --config CONFIG --sha-config SHA --palabras-de FICHERO [--dos-turnos]
(lo normal es lanzarla con sonda_opus.sh, que pone la configuración y su huella)."""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
TANDAS = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria/tandas")
LANZA_SHA = "92930030f99f2a0ba87a229bdd9320b7779386cd4f86e39bfcb2e65ac35dba97"      # lanza_tanda_c3.py del árbol (14-dic)
CLIENTE_SHA = "e5c71cfe605c183eaf5cf62d5f8e6e38582769b2a42b88f68e6e117dfaf680e2"    # cliente_opus.py


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] != ["sonda"] or "--modelo" in args or any(a.startswith("--modelo=") for a in args):
        sys.exit("sonda_opus.py: sólo la orden «sonda», sin --modelo")
    if _sha(TANDAS / "lanza_tanda_c3.py") != LANZA_SHA:
        sys.exit("sonda_opus.py: lanza_tanda_c3.py del árbol no es el fijado (%s…): no se sigue" % LANZA_SHA[:12])
    if _sha(AQUI / "cliente_opus.py") != CLIENTE_SHA:
        sys.exit("sonda_opus.py: cliente_opus.py no es el fijado (%s…): no se sigue" % CLIENTE_SHA[:12])
    sys.path.insert(0, str(TANDAS))
    import lanza_tanda_c3 as LT                     # noqa: E402  (importa mantle_r3 del árbol: LT.R)
    sys.path.insert(1, str(AQUI))
    import cliente_opus                             # noqa: E402
    cliente_opus.instala(LT.R)
    LT.main()
