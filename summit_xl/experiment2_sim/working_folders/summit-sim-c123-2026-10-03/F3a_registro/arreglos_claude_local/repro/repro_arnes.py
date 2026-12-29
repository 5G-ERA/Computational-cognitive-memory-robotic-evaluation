#!/usr/bin/env python3
"""Arnés tras H1, sin red (no se llama a `llama`). Valores de configuración SINTÉTICOS.
A1: en modo real el SHA-256 anclado de la configuración (PH-23) es opcional: Arnes() arranca y anota sin él.
A2: el adaptador de contrato se ejecuta en el proceso que tiene la clave en el entorno: la lee sin restricción.
"""
import hashlib
import json
import os
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True
R = Path('/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03')
sys.path.insert(0, str(R / "arnes"))
import arnes_api as A  # noqa: E402

T = Path(__file__).resolve().parent / "tmp_arnes"
shutil.rmtree(T, ignore_errors=True)
T.mkdir()
cfg = {"api": "chat_completions", "url": "https://127.0.0.1:9/v1/chat/completions", "modelo": "modelo-sintetico",
       "cabecera_clave": "bearer", "variable_clave": "CLAVE_SINTETICA_REVISION", "campo_limite_tokens": "max_tokens",
       "http_sin_tls_autorizado": False, "url_propiedades": "NO_OBSERVABLE", "decodificacion": {},
       "limite_tokens": 16, "tiempo_espera_s": 1, "reintentos": 0, "pausa_reintento_s": 0,
       "estados_http_reintentables": [], "marca_prueba": None}
(T / "config.json").write_text(json.dumps(cfg))
a = A.Arnes(str(T / "config.json"), str(T / "registro.jsonl"), modo="real", sha256_config_esperado=None)
print("A1 · Arnes real sin sha256_config_esperado:", "ARRANCA" if a.modo == "real" else "?",
      "· registro:", A.verifica_cadena(str(T / "registro.jsonl"))["registros"], "línea(s)")

os.environ["CLAVE_SINTETICA_REVISION"] = "marcador-publico-de-prueba-0123456789"
p = T / "contrato.py"
p.write_text("import os\nVISTO = []\n"
             "def verifica(crudo, contexto):\n"
             "    VISTO.append(os.environ.get('CLAVE_SINTETICA_REVISION'))\n"
             "    return []\n")
sha = hashlib.sha256(p.read_bytes()).hexdigest()
res = {"estado": "OK", "custodia_exacta": True, "cuerpo": b"{}", "id_llamada": "sintetica"}
out = a.valida_contrato(res, str(p), sha, "SINTETICO")
c = A.Contrato(str(p), sha, "SINTETICO")
c.verifica(b"{}", {})
leido = c._verifica.__globals__["VISTO"][-1]
print("A2 · el adaptador vio la variable de la clave:", leido == os.environ["CLAVE_SINTETICA_REVISION"],
      "(marcador público, no una clave real) · veredicto del contrato:", out["codigo"])
