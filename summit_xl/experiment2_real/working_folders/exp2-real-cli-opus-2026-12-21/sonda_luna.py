#!/usr/bin/python3
"""LA SONDA del brazo «gpt-luna-codex» con la CONFIGURACIÓN SIN «image_generation» · 21-dic-2026.

Es la orden «sonda» del lanzador de tandas del brazo (maquinaria/tandas/lanza_tanda_c3.py, sin cambiar un byte) con el cambio en
memoria de config_luna.py (huella fijada aquí): la configuración de la CLI es la de config_luna/ de esta carpeta (la del 14-dic
más «--disable image_generation»). El relevo de Luna exige una sonda que pase, de ESTA configuración y de menos de 24 h
(mantle_r3.sonda_vigente): las del 14-dic y la del 21-dic a las 09:39, con la configuración 47c7a2fd2c39…, no valen.

Lo que hace la orden: una o dos llamadas de una palabra a gpt-6-luna («Reply with the single word: ok»), dentro del encierro, con
la autorización de un solo uso que lleva las palabras de Adrián; imprime SÓLO rc, estado, tokens, duración y si contestó
exactamente «ok». Escribe en el árbol del brazo (tandas/real/sonda_cli/ y tandas/real/libro_cli.jsonl), como la del 14-dic.
ES UNA LLAMADA AL MODELO: sólo con el sí de Adrián en ese momento. Si no pasa, NO se repite: se le dice a Adrián.
    /usr/bin/python3 -I -B sonda_luna.py sonda --config CONFIG --sha-config SHA --palabras-de FICHERO [--dos-turnos]
(lo normal es lanzarla con sonda_luna.sh, que pone la configuración y su huella)."""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
TANDAS = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria/tandas")
LANZA_SHA = "7f018a3d6b9da0862c24667b9ca2c48bc07183c7dadc6a189f4c7d987fd0e168"      # lanza_tanda_c3.py del árbol (14-dic)
CONFIG_LUNA_SHA = "7c7eb269e82476153ed8ee1b2463339f7215394dae88f9e7850169991137171b"  # config_luna.py


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] != ["sonda"] or "--modelo" in args or any(a.startswith("--modelo=") for a in args):
        sys.exit("sonda_luna.py: sólo la orden «sonda», sin --modelo")
    if _sha(TANDAS / "lanza_tanda_c3.py") != LANZA_SHA:
        sys.exit("sonda_luna.py: lanza_tanda_c3.py del árbol no es el fijado (%s…): no se sigue" % LANZA_SHA[:12])
    if _sha(AQUI / "config_luna.py") != CONFIG_LUNA_SHA:
        sys.exit("sonda_luna.py: config_luna.py no es el fijado (%s…): no se sigue" % CONFIG_LUNA_SHA[:12])
    sys.path.insert(0, str(TANDAS))
    import lanza_tanda_c3 as LT                     # noqa: E402  (importa mantle_r3 del árbol: LT.R)
    sys.path.insert(1, str(AQUI))
    import config_luna                              # noqa: E402
    config_luna.instala(LT.R)
    LT.main()
