#!/usr/bin/python3
"""Lanzador del relevo del G1 REAL (clase S3) para el brazo «gpt-luna-codex» (GPT-6 Luna por la CLI de Codex, dentro de su
encierro, como el relevo del 14-15-dic). Todo está en relevo_g1real.py. BORRADOR: probado sólo contra la CLI falsa.
21-dic-2026: con la CONFIGURACIÓN DE LUNA SIN «image_generation» (exp2-real-cli-opus-2026-12-21/config_luna.py, con su huella
fijada aquí). La configuración de la CLI apunta, en memoria, a la del 14-dic más «--disable image_generation», porque Codex
0.165.0 añade ahora la herramienta image_gen al menú de exec y la sonda de las 09:39 no pasó el umbral (Adrián, 21-dic: «mira
tu lo q pasa con Luna»). El árbol del brazo no cambia; el montaje lleva «config_cli». La copia de antes:
versiones/relevo_g1real_luna.py_20261221_antes_config_luna."""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
CONFIG_LUNA = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-cli-opus-2026-12-21/config_luna.py")
CONFIG_LUNA_SHA = "7c7eb269e82476153ed8ee1b2463339f7215394dae88f9e7850169991137171b"
if not CONFIG_LUNA.is_file() or hashlib.sha256(CONFIG_LUNA.read_bytes()).hexdigest() != CONFIG_LUNA_SHA:
    sys.exit("relevo_g1real_luna: config_luna.py no está o no es el fijado (7c7eb269e824…): no se sigue")
sys.path.insert(1, str(CONFIG_LUNA.parent))
import relevo_g1real                                # noqa: E402
import config_luna                                  # noqa: E402

config_luna.envuelve(relevo_g1real)

if __name__ == "__main__":
    relevo_g1real.main("gpt-luna-codex")
