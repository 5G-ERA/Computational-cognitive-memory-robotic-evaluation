#!/usr/bin/env python3
"""Validador común de propuestas ⟨habilidad, parámetros⟩ (protocolo v5.4 §15). 2-oct-2026.

Es el mismo para C1, C2 y C3, comprueba y NUNCA repara. Devuelve los códigos de fallo del protocolo:
UNKNOWN_SKILL, INVALID_PARAMETER_SCHEMA, OUT_OF_RANGE_PARAMETER, CAPABILITY_INELIGIBLE, VERSION_MISMATCH,
UNPARSABLE_OUTPUT. La elegibilidad depende del modo (§11): en físico sólo AVAILABLE; en réplica o sombra
también PARTIALLY_AVAILABLE y REQUIRES_VALIDATION; UNAVAILABLE y OUT_OF_SCOPE, nunca.

  python3 validador.py --modo replay FRONTERAS.jsonl [...]     # valida la salida de C1 de cada frontera

V-A.1 (revisión del Claude local, 3-oct): el meta-rol ya no es opcional por omisión. Si la propuesta lo trae, se
comprueba contra R_meta (P54 §14 l.395) y contra la ficha; si NO lo trae, lo que vale lo dice una REGLA congelada
de PH-17 por condición (ReglaMetaRol, con su SHA-256 esperado aparte, PH-23). Sin regla: CAPABILITY_INELIGIBLE
(«capability is eligible and role compatible», l.416), porque no se puede establecer la compatibilidad de rol.
Reglas posibles: OBLIGATORIO (tiene que venir, de R_meta y compatible) y NO_REPRESENTADO (la condición no
representa meta-rol: ausente o el literal NOT_REPRESENTED_BY_CONDITION que emite C1, c1_waffle.py; P54 l.496 y
l.643: «C1 fields it cannot represent are marked N/R»). Qué regla tiene cada condición NO lo decide este código:
plantilla con todo a null en regla_meta_rol_plantilla.json. La forma del diccionario de entrada (skill,
parameters, meta_role, capability_version) sigue siendo la del validador de base: su ratificación es PH-17/PH-21.
"""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path

R_META_SHA256 = "0998fbab65175b466858e475bd8d21e2a004e6c5d3e2fb0d171f7381379e2908"  # P54 §14 l.395; PH-17 provisional, 3-oct.

REGLAS_META_ROL = ("OBLIGATORIO", "NO_REPRESENTADO")
NR_LITERAL = "NOT_REPRESENTED_BY_CONDITION"      # literal de base/ccm/c1_waffle.py (C1 congelada)
CONDICIONES = ("C1", "C2", "C3")


class ReglaMetaRolInvalida(ValueError):
    """La regla de meta-rol de PH-17 falta, no es la congelada o no vale para el modo pedido."""


class ReglaMetaRol:
    """Regla de PH-17 sobre el meta-rol de UNA condición, leída de un fichero congelado y anclado (PH-23).

    Fichero: {"condiciones": {"C1": regla|null, "C2": …, "C3": …}, "origen", "firma", "aprobado", …} con regla en
    REGLAS_META_ROL. En modo real exige aprobado=true y origen y firma que no sean PRUEBA; null = PH-17 no la fijó."""

    def __init__(self, ruta, sha256_esperado, condicion, *, modo="real"):
        if modo not in ("real", "prueba"):
            raise ValueError("modo: real o prueba")
        if not isinstance(sha256_esperado, str) or not re.fullmatch("[0-9a-f]{64}", sha256_esperado):
            raise ReglaMetaRolInvalida("PH-23: falta el SHA-256 esperado de la regla de meta-rol, pasado aparte")
        datos = Path(ruta).read_bytes()
        self.sha256 = hashlib.sha256(datos).hexdigest()
        if self.sha256 != sha256_esperado:
            raise ReglaMetaRolInvalida("regla de meta-rol distinta de la congelada (PH-23)")
        doc = json.loads(datos)
        if not isinstance(doc, dict) or not isinstance(doc.get("condiciones"), dict):
            raise ReglaMetaRolInvalida("regla de meta-rol mal formada: falta «condiciones»")
        if modo == "real" and (doc.get("aprobado") is not True or doc.get("origen") in (None, "", "PRUEBA")
                               or doc.get("firma") in (None, "", "PRUEBA")):
            raise ReglaMetaRolInvalida("PH-17: la regla de meta-rol no está aprobada por personas (origen y firma)")
        if condicion not in CONDICIONES:
            raise ValueError(f"condición {condicion!r}")
        regla = doc["condiciones"].get(condicion)
        if regla is None:
            raise ReglaMetaRolInvalida(f"PH-17: sin regla de meta-rol para {condicion}")
        if regla not in REGLAS_META_ROL:
            raise ReglaMetaRolInvalida(f"regla de meta-rol {regla!r}; son {REGLAS_META_ROL}")
        self.condicion, self.regla, self.modo = condicion, regla, modo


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


def valida(propuesta, fichas, modo="replay", regla_meta_rol=None):
    """Códigos de fallo del §15 (lista vacía = válida). regla_meta_rol: ReglaMetaRol de la condición, o None."""
    if regla_meta_rol is not None and not isinstance(regla_meta_rol, ReglaMetaRol):
        raise TypeError("regla_meta_rol: una ReglaMetaRol cargada del fichero congelado, o None")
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
    regla = regla_meta_rol.regla if regla_meta_rol is not None else None
    if regla == "NO_REPRESENTADO":
        if rol is not None and rol != NR_LITERAL:
            codigos.append("CAPABILITY_INELIGIBLE")          # la condición no representa meta-rol y trae uno
    elif rol is None or not isinstance(rol, str) or rol not in roles or rol not in (hab.get("meta_roles") or []):
        codigos.append("CAPABILITY_INELIGIBLE")              # ausente sin regla (V-A.1), ajeno o incompatible (H3)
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
