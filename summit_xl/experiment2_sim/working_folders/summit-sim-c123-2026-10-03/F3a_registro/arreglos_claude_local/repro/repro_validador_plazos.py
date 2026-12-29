#!/usr/bin/env python3
"""V1: validador_v2 — omitir meta_role elude la comprobación de R_meta que H3 cerró para una etiqueta ajena.
P1: Contexto.plazo — en modo REAL, un plazo ausente del fichero de puertas firmado se toma de config_realizadores.json
    (sin origen ni firma). Estímulos sintéticos."""
import json
import sys
from pathlib import Path

sys.dont_write_bytecode = True
R = Path('/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03')
sys.path.insert(0, str(R / "F3a_registro"))
import validador_v2 as v2  # noqa: E402

fichas = {"version": "sint", "habilidades": {"h": {"disponibilidad": "AVAILABLE", "meta_roles": [],
                                                     "parametros": {"x": {"min": 0, "max": 1}}}}}
for rol in ("progress", "rol_ajeno", None):
    p = {"skill": "h", "parameters": {"x": 0.5}}
    if rol is not None:
        p["meta_role"] = rol
    print(f"V1 · meta_roles compatibles = [] · meta_role={rol!r:12s} → {v2.valida(p, fichas, 'physical') or 'VÁLIDA'}")

sys.path.insert(0, str(R / "correcciones_astra"))
sys.argv = [sys.argv[0]]
import prueba_h5_h8 as H  # noqa: E402
RZ = H.R
m, ctx = H.contexto()
d = dict(ctx.puertas.d)
for k in ("espera_datos_s", "sin_vano_s"):
    d.pop(k, None)
d.update({"origen": "PH-12/PH-13", "firma": "firma-sintetica"})
ctx.puertas = RZ.Puertas(d, "real")             # puertas «firmadas», sin t_cad_s
ctx.config["plazos_guiado"] = json.loads(json.dumps(ctx.config["plazos_guiado"]))
ctx.config["plazos_guiado"]["espera_datos_s"]["valor"] = 99.0   # cualquiera que edite el JSON de configuración
for k in ("t_cad_s", "espera_datos_s", "sin_vano_s"):
    try:
        print(f"P1 · modo real · plazo({k!r}) = {ctx.plazo(k)}  (fuente: config_realizadores.json, sin firma)")
    except Exception as e:
        print(f"P1 · modo real · plazo({k!r}) → {type(e).__name__}: {e}")
