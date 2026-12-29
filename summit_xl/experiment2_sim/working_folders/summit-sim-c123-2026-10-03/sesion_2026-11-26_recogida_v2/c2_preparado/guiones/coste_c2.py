#!/usr/bin/env python3
"""Coste en el PEOR caso de la sonda, E0 y E1 de C2 con openai.gpt-oss-120b-1:0 en us-east-1 · 26-nov-2026.

Precios: PRECIOS_BEDROCK_OPENAI_2026-10-15.json (bajo demanda estándar, «USE1-gpt-oss-120b-input-tokens» y
«…-output-tokens»). Entrada = techo de tokens_C2_v2.json (bytes + 4096); salida = el límite de la configuración entero.
No llama a nada.   coste_c2.py PRECIOS.json TOKENS.json CONFIG.json SONDA.json SALIDA.json
"""
import json, sys
from pathlib import Path

precios, tokens, config, sonda, salida = (Path(x) for x in sys.argv[1:6])
P = json.loads(precios.read_text())


def precio(usagetype):
    m = [e for e in P if e["atributos"].get("usagetype") == usagetype]
    if len(m) != 1:
        sys.exit("precio de %s: %d entradas" % (usagetype, len(m)))
    return m[0]["precios"][0]


pe, ps = precio("USE1-gpt-oss-120b-input-tokens"), precio("USE1-gpt-oss-120b-output-tokens")
usd_e = float(pe["descripcion"].split("$")[1].split()[0]) / 1000
usd_s = float(ps["descripcion"].split("$")[1].split()[0]) / 1000
T = json.loads(tokens.read_text())
C = json.loads(config.read_text())
salida_max = C["limite_tokens"]
ent_c2 = T["techo_entrada_tokens"]
ent_sonda = len(sonda.read_bytes()) + T["margen_plantilla"]


def llamada(ent):
    return ent * usd_e + salida_max * usd_s


c_sonda, c_c2 = llamada(ent_sonda), llamada(ent_c2)
intentos = C["reintentos"] + 1
res = {
    "precios": {"entrada_usd_por_token": usd_e, "salida_usd_por_token": usd_s, "fuente": str(precios),
                "literal_entrada": pe["descripcion"], "literal_salida": ps["descripcion"]},
    "tokens": {"sonda_entrada_techo": ent_sonda, "c2_entrada_techo": ent_c2, "c2_entrada_suelo": T["total"]["suelo_trozos_o200k"],
               "salida_max": salida_max},
    "por_llamada_usd": {"sonda": round(c_sonda, 5), "c2": round(c_c2, 5)},
    "peor_caso_usd": {"sonda_1": round(c_sonda, 4), "E0_5": round(5 * c_c2, 4), "E1_5": round(5 * c_c2, 4),
                      "total_sonda_E0_E1": round(c_sonda + 10 * c_c2, 4)},
    "techo_absoluto_usd": {
        "supuesto": "cada llamada con %d intentos de transporte cobrados enteros [H] y cada tanda repetida 2 veces por "
                    "transporte (escalera §1.T: 3 tandas como mucho por escalón)" % intentos,
        "total": round(intentos * (c_sonda + 3 * 10 * c_c2), 4)},
    "nota": "salida al tope (16000 tokens) en cada llamada y entrada = bytes + 4096: no puede costar más salvo cambio de "
            "precio o de configuración. Sin recargos: no se manda service_tier (bajo demanda estándar)."}
salida.write_text(json.dumps(res, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
print(json.dumps(res["peor_caso_usd"]), json.dumps(res["techo_absoluto_usd"]["total"]))
