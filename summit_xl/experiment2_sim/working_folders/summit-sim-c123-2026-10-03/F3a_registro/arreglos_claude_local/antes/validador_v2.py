#!/usr/bin/env python3
"""Validador común de propuestas ⟨habilidad, parámetros⟩ (protocolo v5.4 §15). 2-oct-2026.

Es el mismo para C1, C2 y C3, comprueba y NUNCA repara. Devuelve los códigos de fallo del protocolo:
UNKNOWN_SKILL, INVALID_PARAMETER_SCHEMA, OUT_OF_RANGE_PARAMETER, CAPABILITY_INELIGIBLE, VERSION_MISMATCH,
UNPARSABLE_OUTPUT. La elegibilidad depende del modo (§11): en físico sólo AVAILABLE; en réplica o sombra
también PARTIALLY_AVAILABLE y REQUIRES_VALIDATION; UNAVAILABLE y OUT_OF_SCOPE, nunca.

  python3 validador.py --modo replay FRONTERAS.jsonl [...]     # valida la salida de C1 de cada frontera
"""
import argparse
import json
import os

import hashlib
from pathlib import Path

R_META_SHA256 = "0998fbab65175b466858e475bd8d21e2a004e6c5d3e2fb0d171f7381379e2908"  # P54 §14 l.395; PH-17 provisional, 3-oct.

def carga_r_meta(ruta=None):
    datos = Path(ruta or Path(__file__).with_name("r_meta_s14.json")).read_bytes()
    if hashlib.sha256(datos).hexdigest() != R_META_SHA256:
        raise ValueError("R_meta distinto del fichero congelado: P54 §14 l.395 / PH-17")
    return frozenset(json.loads(datos))

AQUI = os.path.dirname(os.path.abspath(__file__))
ELEGIBLES = {"physical": {"AVAILABLE"},
             "shadow": {"AVAILABLE", "PARTIALLY_AVAILABLE", "REQUIRES_VALIDATION"},
             "replay": {"AVAILABLE", "PARTIALLY_AVAILABLE", "REQUIRES_VALIDATION"}}


def carga_fichas(ruta=os.path.join(AQUI, "..", "base", "ccm", "capacidades_summit.yaml")):
    if str(ruta).endswith('.json'):
        with open(ruta) as f:
            return json.load(f)
    import yaml  # Opcional: sólo el lector YAML, nunca el núcleo de validación.
    with open(ruta) as f:
        return yaml.safe_load(f)


def valida(propuesta, fichas, modo="replay"):
    roles = carga_r_meta()
    codigos = []
    if not isinstance(propuesta, dict) or "skill" not in propuesta or "parameters" not in propuesta \
            or not isinstance(propuesta.get("parameters"), dict):
        return ["UNPARSABLE_OUTPUT"]
    hab = fichas["habilidades"].get(propuesta["skill"])
    if hab is None:
        return ["UNKNOWN_SKILL"]
    esquema = hab.get("parametros", {}) or {}
    if set(esquema) - set(propuesta["parameters"]):
        codigos.append("INVALID_PARAMETER_SCHEMA")
    for nombre, valor in propuesta["parameters"].items():
        if nombre not in esquema or not isinstance(valor, (int, float)) or isinstance(valor, bool):
            codigos.append("INVALID_PARAMETER_SCHEMA")
            continue
        if not (esquema[nombre]["min"] <= valor <= esquema[nombre]["max"]):
            codigos.append("OUT_OF_RANGE_PARAMETER")
    if hab.get("disponibilidad") not in ELEGIBLES[modo]:
        codigos.append("CAPABILITY_INELIGIBLE")
    rol = propuesta.get("meta_role")
    if rol is not None and (not isinstance(rol, str) or rol not in roles or rol not in hab.get("meta_roles", [])):
        codigos.append("CAPABILITY_INELIGIBLE")
    version = propuesta.get("capability_version")
    if version is not None and version != fichas.get("version"):
        codigos.append("VERSION_MISMATCH")
    return codigos


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modo", choices=sorted(ELEGIBLES), default="replay")
    ap.add_argument("--fichas", help="JSON sin PyYAML, o YAML si está instalado")
    ap.add_argument("fronteras", nargs="+")
    a = ap.parse_args()
    fichas = carga_fichas(a.fichas) if a.fichas else carga_fichas()
    total = 0
    for ruta in a.fronteras:
        for linea in open(ruta):
            r = json.loads(linea)
            codigos = valida(r["c1"], fichas, a.modo)
            total += 1
            print(f"{r['boundary_id']:60s} C1 {r['c1']['skill']:22s} {'VALIDA' if not codigos else ' '.join(codigos)}")
    print(f"{total} propuestas, modo {a.modo}")


if __name__ == "__main__":
    main()
