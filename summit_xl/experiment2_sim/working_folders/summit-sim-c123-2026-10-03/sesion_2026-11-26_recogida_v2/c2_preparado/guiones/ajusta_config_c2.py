#!/usr/bin/env python3
"""De la configuración que escribe `corre_llm.py config-bedrock` a la de C2 con gpt-oss-120b en Bedrock · 26-nov-2026.

Un solo cambio sobre la salida del programa (lo demás, igual): el nombre del campo del límite de salida.
  campo_limite_tokens: «max_tokens» → «max_completion_tokens». Motivo: la página de parámetros de los modelos de OpenAI en
  Bedrock (leída el 15-oct, F13_testigos/v4/llamada_k1c/evidencias_capacidades/K1c-CTL.md) nombra «max_completion_tokens»;
  la plantilla del 25-nov dejaba «max_tokens» como [H] sin comprobar.
El límite (16000) ya lo pone `config-bedrock --limite-tokens 16000`: la ficha del modelo dice «Max output tokens: 16K» (misma
evidencia). 16000 cabe en las dos lecturas de «16K» (16 000 y 16 384).
No llama a nada, no lee credenciales. Se niega a sobrescribir.

  ajusta_config_c2.py BASE.json SALIDA.json
"""
import hashlib, json, subprocess, sys
from pathlib import Path


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


base, out = Path(sys.argv[1]), Path(sys.argv[2])
if out.exists():
    sys.exit("%s ya existe: una configuración no se sobrescribe" % out)
c = json.loads(base.read_text(encoding="utf-8"))
if c.get("modelo") != "openai.gpt-oss-120b-1:0" or c.get("limite_tokens") != 16000 or c.get("campo_limite_tokens") != "max_tokens":
    sys.exit("la base no es la esperada (modelo, límite o campo)")
c["campo_limite_tokens"] = "max_completion_tokens"
cuando = subprocess.run(["date", "+%Y-%m-%d %H:%M:%S %Z"], capture_output=True, text=True).stdout.strip()
c["_ajustes_c2_v2"] = {
    "cuando": cuando, "base": {"ruta": str(base.resolve()), "sha256": sha(base)},
    "cambios": [
        {"campo": "limite_tokens", "plantilla": 32768, "ahora": 16000,
         "motivo": "ficha de Bedrock de openai.gpt-oss-120b-1:0: «Max output tokens: 16K» (lectura del 15-oct); 32768 era nuestro"},
        {"campo": "campo_limite_tokens", "plantilla": "max_tokens", "ahora": "max_completion_tokens",
         "motivo": "página de parámetros de OpenAI en Bedrock (lectura del 15-oct): «max_completion_tokens»"}],
    "sin_cambiar": "temperature 1.0 y top_p 1.0 (congeladas), sin semilla, sin nivel de razonamiento (el de Bedrock por defecto, "
                   "no declarado [H]), tiempo_espera_s 1800, reintentos 1 (sólo transporte), sin estados HTTP reintentables",
    "contexto_modelo": "128 000 tokens (ficha y página de parámetros, lectura del 15-oct) [H: no comprobado por llamada]",
    "evidencia": "F13_testigos/v4/llamada_k1c/evidencias_capacidades/K1c-CTL.md (sha 3a1f579e7de90c7e6675aa9e961fddef1f63f70d0bbbbe29b3871fdf1f86955a)"}
out.write_text(json.dumps(c, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps({"config": str(out), "sha256": sha(out)}))
