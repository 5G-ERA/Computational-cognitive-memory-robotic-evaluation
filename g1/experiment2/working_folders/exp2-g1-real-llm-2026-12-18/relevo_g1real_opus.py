#!/usr/bin/python3
"""Lanzador del relevo de G1 REAL (clase S3) para el brazo «claude-opus-cc». Todo está en relevo_g1real.py.
21-dic-2026: con el CLIENTE DE OPUS GUARDADO (exp2-real-cli-opus-2026-12-21/cliente_opus.py, con su huella fijada aquí). La
configuración de la CLI y la guarda del ejecutable apuntan, en memoria, a la copia guardada del cliente 2.1.353, porque el
2.1.346 que fijó el brazo el 14-dic ya no está en el disco (Adrián, 21-dic: «1. ok arrelalo»). El árbol del brazo no cambia;
el montaje lleva «cliente_cli». La copia de antes: versiones/relevo_g1real_opus.py_20261221_antes_cliente_opus."""
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
CLIENTE = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-cli-opus-2026-12-21/cliente_opus.py")
CLIENTE_SHA = "e5c71cfe605c183eaf5cf62d5f8e6e38582769b2a42b88f68e6e117dfaf680e2"
if not CLIENTE.is_file() or hashlib.sha256(CLIENTE.read_bytes()).hexdigest() != CLIENTE_SHA:
    sys.exit("relevo_g1real_opus: cliente_opus.py no está o no es el fijado (e5c71cfe605c…): no se sigue")
sys.path.insert(1, str(CLIENTE.parent))
import relevo_g1real                                # noqa: E402
import cliente_opus                                 # noqa: E402

cliente_opus.envuelve(relevo_g1real)

if __name__ == "__main__":
    relevo_g1real.main("claude-opus-cc")
