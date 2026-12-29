#!/usr/bin/env python3
"""Inventario CONGELADO de oportunidades programadas por episodio, y su reconciliación. 3-oct-2026.

Fuente: plan v1 B-V (l.76), D3 (l.145), §F3a «inventario.py» (l.362), T3.1 (l.376), §F4 (l.401), R18 (l.597), A5 (§11
l.707); protocolo v5.4 §22 (l.591: «Every scheduled boundary receives a terminal record»).

BLOQUEADO POR:
- PH-03 (Renxi): QUÉ es una oportunidad. 'por_fase' = una por fase de cruce del v5.4 (aproximacion, pre_cruce,
  parcial, cruzado: bolsa_a_fronteras.py:36, dentro de geometria.FASES, l.34); 'salida' = una por episodio, en la
  salida, antes de pedir el plan a Nav2 (SPEC §7.4). Sin PH-03 no hay definición: None, y no se congela nada en real.
- PH-15: el tratamiento de no alcanzadas, abortos y TIMEOUT; aquí, la lista CERRADA de causas admitidas de NOT_REACHED.
  Sin ella, en modo real no se congela. En modo «prueba» se admite cualquier causa no vacía, y el inventario lo dice.
Los valores llegan en un fichero de puertas; plantilla vigente: F3a_registro/puertas_inventario_v2.json.
La evaluación exige approved=true, origin y signature dentro del hash. En real, también el SHA-256 esperado
recibido aparte desde PH-23. Es una marca documental de aprobación, no una firma criptográfica verificada.

Qué hace:
- congela: para cada episodio, la lista de oportunidades con su identificador «<episodio>/<tipo>» (el boundary_id
  de bolsa_a_fronteras.py:137 cuando el episodio es «<sesión>/<episodio>»), y el SHA-256 del inventario entero.
- reconcilia: cada oportunidad tiene EXACTAMENTE un registro terminal (DECIDED, NOT_REACHED con causa, ABORTED,
  TIMEOUT o PROTOCOL_INVALID) que lleva el hash del inventario; un registro sin oportunidad, una oportunidad sin
  registro, un duplicado o un estado fuera de la lista son fallos. Si el registro trae además el código del §22
  (VALID_DECISION … PROTOCOL_INVALID), se comprueba que esté en la lista del protocolo.
No decide nada de ninguna condición ni del cruce: cuenta y cuadra.

  python3 inventario.py congela --episodios E.json --puertas P.json [--modo prueba --definicion por_fase] --salida I.json
  python3 inventario.py verifica I.json
  python3 inventario.py reconcilia I.json REGISTROS.jsonl [...] [--json INFORME.json]     # sale 0 si cuadra, 1 si no
"""
import argparse
import datetime
import hashlib
import json
import os
import sys
import re

VERSION = "inventario F3a 0.2 (3-oct-2026; aprobación y ancla)"
MODOS = ("real", "prueba")
FASES_V54 = ("aproximacion", "pre_cruce", "parcial", "cruzado")    # bolsa_a_fronteras.py:36
DEFINICIONES = {"por_fase": FASES_V54, "salida": ("salida",)}
ESTADOS_TERMINALES = ("DECIDED", "NOT_REACHED", "ABORTED", "TIMEOUT", "PROTOCOL_INVALID")   # plan l.362
CODIGOS_22 = ("VALID_DECISION", "REVIEW", "DEFER", "NO_USE", "SPECIFICATION_UNKNOWN", "NO_ELIGIBLE_REALISER",
              "INVALID_OUTPUT", "TIMEOUT", "MISSING_TELEMETRY", "PROTOCOL_INVALID")             # P54 l.591
# Campos que se leen de cada registro terminal (la junta con registro_frontera.py no está acordada: aquí, en un sitio).
C_OPORTUNIDAD, C_EPISODIO, C_ESTADO, C_CAUSA = "opportunity_id", "episode_id", "terminal_status", "cause"
C_HASH, C_CODIGO_22 = "inventory_sha256", "terminal_record_22"


class FaltaPuerta(RuntimeError):
    """Falta un valor que decide una persona. El mensaje nombra la puerta."""


class InventarioInvalido(RuntimeError):
    """El inventario está mal formado o no cuadra con su hash: no se reconcilia contra él."""


def _canonico(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8")


def huella(inv):
    """SHA-256 del inventario sin su propio campo de hash."""
    return hashlib.sha256(_canonico({k: v for k, v in inv.items() if k != "inventory_sha256"})).hexdigest()


def puertas_desde_fichero(ruta, modo):
    """{'definicion': …, 'causas_not_reached': …, 'origen', 'firma'} desde puertas_inventario.json."""
    with open(ruta) as fh:
        d = json.load(fh)
    if modo == "real" and (d.get("origen") in (None, "", "PRUEBA") or d.get("firma") in (None, "")):
        raise FaltaPuerta("puertas_inventario: sin origen ni firma de personas (PH-03, PH-15)")
    return {"definicion": (d.get("PH-03") or {}).get("definicion"),
            "causas_not_reached": (d.get("PH-15") or {}).get("causas_not_reached"),
            "origen": d.get("origen"), "firma": d.get("firma"), "aprobado": d.get("aprobado")}


def oportunidades_de(episodio_id, definicion):
    return [{"opportunity_id": f"{episodio_id}/{tipo}", "episode_id": episodio_id, "kind": tipo, "order": i}
            for i, tipo in enumerate(DEFINICIONES[definicion])]


def congela(episodios, definicion=None, causas_not_reached=None, modo="real", origen=None, firma=None,
            congelado_en=None, metadatos=None, aprobado=None):
    """Congela el inventario. episodios: lista de ids (str) o de dicts con 'episode_id' (el resto se guarda tal cual
    y entra en el hash). En real exige la definición (PH-03) y las causas (PH-15); en prueba exige la definición."""
    if modo not in MODOS:
        raise ValueError(f"modo {modo!r}: {MODOS}")
    if definicion is None:
        raise FaltaPuerta("sin definición de oportunidad: la fija PH-03 (Renxi): 'por_fase' (v5.4) o 'salida' (SPEC §7.4)")
    if definicion not in DEFINICIONES:
        raise ValueError(f"definición {definicion!r}: {sorted(DEFINICIONES)}")
    if modo == "real":
        if causas_not_reached is None:
            raise FaltaPuerta("sin lista de causas admitidas de NOT_REACHED: la fija PH-15")
        if origen in (None, "", "PRUEBA") or not firma:
            raise FaltaPuerta("inventario real sin origen ni firma de personas (PH-03, PH-15)")
    if causas_not_reached is not None:
        if not isinstance(causas_not_reached, list) or not causas_not_reached \
                or not all(isinstance(c, str) and c.strip() for c in causas_not_reached) \
                or len(set(causas_not_reached)) != len(causas_not_reached):
            raise ValueError("causas_not_reached: lista no vacía de cadenas distintas")
    eps, vistos = [], set()
    for e in episodios:
        meta = dict(e) if isinstance(e, dict) else {"episode_id": e}
        eid = meta.get("episode_id")
        if not isinstance(eid, str) or not eid.strip() or eid != eid.strip():
            raise ValueError(f"episode_id inválido: {eid!r}")
        if eid in vistos:
            raise ValueError(f"episodio repetido: {eid}")
        vistos.add(eid)
        meta["opportunities"] = oportunidades_de(eid, definicion)
        eps.append(meta)
    if not eps:
        raise ValueError("inventario sin episodios")
    ids = [o["opportunity_id"] for e in eps for o in e["opportunities"]]
    if len(set(ids)) != len(ids):
        raise ValueError("identificadores de oportunidad repetidos")
    inv = {"version": VERSION, "mode": modo, "test_values": modo == "prueba",
           "opportunity_definition": definicion, "definition_gate": "PH-03",
           "not_reached_causes": causas_not_reached, "causes_gate": "PH-15",
           "terminal_states": list(ESTADOS_TERMINALES), "codes_22": list(CODIGOS_22),
           "origin": origen, "signature": firma, "approved": aprobado,
           "frozen_at": congelado_en or datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat(),
           "metadata": metadatos or {}, "episodes": eps, "n_opportunities": len(ids)}
    inv["inventory_sha256"] = huella(inv)
    return inv


def verifica(inv):
    """Contrato único episodes[].opportunities; vacío o sin aprobación no es evaluable."""
    if not isinstance(inv, dict) or "inventory_sha256" not in inv:
        raise InventarioInvalido("formato único: episodes[].opportunities con inventory_sha256")
    if huella(inv) != inv["inventory_sha256"]:
        raise InventarioInvalido("el inventario no cuadra con su hash")
    if inv.get("approved") is not True or not inv.get("origin") or not inv.get("signature"):
        raise FaltaPuerta("PH-03/PH-15: inventario sin marca de aprobación, origen o firma")
    if inv.get("opportunity_definition") not in DEFINICIONES:
        raise InventarioInvalido("definición de oportunidad desconocida")
    eps = inv.get("episodes")
    if not isinstance(eps, list) or not eps:
        raise InventarioInvalido("inventario vacío: NO EVALUABLE")
    if inv.get("mode") not in MODOS or inv.get("test_values") is not (inv.get("mode") == "prueba"):
        raise InventarioInvalido("modo/marca de prueba incoherentes")
    if inv.get("mode") == "real" and inv.get("not_reached_causes") is None:
        raise FaltaPuerta("PH-15: faltan causas de oportunidades no alcanzadas")
    ids, episodios = [], set()
    for e in eps:
        if not isinstance(e, dict) or not isinstance(e.get("episode_id"), str) or not e["episode_id"].strip():
            raise InventarioInvalido("episodio mal formado")
        if e["episode_id"] in episodios:
            raise InventarioInvalido("episodio duplicado")
        episodios.add(e["episode_id"])
        if not isinstance(e.get("opportunities"), list) or not e["opportunities"]:
            raise InventarioInvalido("cero oportunidades: NO EVALUABLE")
        esperadas = oportunidades_de(e["episode_id"], inv["opportunity_definition"])
        if e["opportunities"] != esperadas:
            raise InventarioInvalido("oportunidades distintas de su definición")
        ids += [o["opportunity_id"] for o in esperadas]
    n = inv.get("n_opportunities")
    if not isinstance(n, int) or isinstance(n, bool) or n <= 0 or len(ids) != n or len(set(ids)) != len(ids):
        raise InventarioInvalido("recuento o unicidad de oportunidades")
    return True


def exige_ancla(inv, sha256_esperado):
    """El hash esperado procede del congelado EXTERNO PH-23, nunca del inventario leído."""
    if not isinstance(sha256_esperado, str) or not re.fullmatch('[0-9a-f]{64}', sha256_esperado):
        raise FaltaPuerta("PH-23: falta SHA-256 esperado anclado del inventario, pasado aparte")
    if sha256_esperado != inv['inventory_sha256']:
        raise InventarioInvalido("SHA-256 del inventario distinto del esperado anclado (PH-23)")
    if inv.get('mode') != 'real' or inv.get('test_values') is not False:
        raise FaltaPuerta("inventario de PRUEBA no evaluable en real")
    if inv.get('origin') == 'PRUEBA':
        raise FaltaPuerta("origen PRUEBA no evaluable en real")
    return True


def guarda(inv, ruta):
    """Escribe el inventario. Un inventario congelado no se sobrescribe con otro distinto."""
    verifica(inv)
    texto = json.dumps(inv, ensure_ascii=False, indent=1) + "\n"
    if os.path.exists(ruta):
        with open(ruta) as fh:
            previo = json.load(fh)
        if previo.get("inventory_sha256") != inv["inventory_sha256"]:
            raise InventarioInvalido(f"{ruta} ya tiene otro inventario congelado ({str(previo.get('inventory_sha256'))[:16]})")
        return ruta
    with open(ruta, "x") as fh:
        fh.write(texto)
    return ruta


def carga(ruta):
    with open(ruta) as fh:
        inv = json.load(fh)
    verifica(inv)
    return inv


def reconcilia(inv, registros, sha256_esperado=None):
    """Informe de reconciliación. pasa = True sólo si cada oportunidad tiene exactamente un registro terminal válido y
    no hay registros de más. Los registros inválidos no se descartan: cuentan como fallo."""
    verifica(inv)
    if inv.get("mode") == "real":
        exige_ancla(inv, sha256_esperado)
    causas = inv.get("not_reached_causes")
    por_id = {o["opportunity_id"]: o for e in inv["episodes"] for o in e["opportunities"]}
    vistos, fallos = {}, []
    por_estado = {s: 0 for s in ESTADOS_TERMINALES}

    def falla(tipo, oid, detalle=""):
        fallos.append({"tipo": tipo, "opportunity_id": oid, "detalle": detalle})

    for i, r in enumerate(registros):
        if not isinstance(r, dict) or not isinstance(r.get(C_OPORTUNIDAD), str):
            falla("REGISTRO_MAL_FORMADO", None, f"registro {i}")
            continue
        oid = r[C_OPORTUNIDAD]
        if r.get(C_HASH) != inv["inventory_sha256"]:
            falla("HASH_INVENTARIO_DISTINTO", oid, str(r.get(C_HASH))[:16])
        if oid not in por_id:
            falla("REGISTRO_SIN_OPORTUNIDAD", oid)
            continue
        if r.get(C_EPISODIO) != por_id[oid]["episode_id"]:
            falla("EPISODIO_NO_CUADRA", oid, f"{r.get(C_EPISODIO)!r} ≠ {por_id[oid]['episode_id']!r}")
        if oid in vistos:
            falla("REGISTRO_DUPLICADO", oid, f"registros {vistos[oid]} y {i}")
            continue
        vistos[oid] = i
        st = r.get(C_ESTADO)
        if st not in ESTADOS_TERMINALES:
            falla("ESTADO_DESCONOCIDO", oid, repr(st))
            continue
        por_estado[st] += 1
        if st == "NOT_REACHED":
            c = r.get(C_CAUSA)
            if not isinstance(c, str) or not c.strip():
                falla("NOT_REACHED_SIN_CAUSA", oid)
            elif causas is not None and c not in causas:
                falla("CAUSA_NO_ADMITIDA", oid, c)
        if C_CODIGO_22 in r and r[C_CODIGO_22] is not None and r[C_CODIGO_22] not in CODIGOS_22:
            falla("CODIGO_22_DESCONOCIDO", oid, repr(r[C_CODIGO_22]))
    for oid in por_id:
        if oid not in vistos:
            falla("OPORTUNIDAD_SIN_REGISTRO", oid)
    return {"version": VERSION, "inventory_sha256": inv["inventory_sha256"], "mode": inv.get("mode"),
            "test_values": inv.get("test_values"), "opportunity_definition": inv["opportunity_definition"],
            "n_opportunities": len(por_id), "n_records": len(registros), "n_with_record": len(vistos),
            "by_state": por_estado, "failures": fallos, "pasa": not fallos}


def lee_jsonl(rutas):
    regs = []
    for ruta in rutas:
        with open(ruta) as fh:
            for n, linea in enumerate(fh, 1):
                if not linea.strip():
                    continue
                try:
                    regs.append(json.loads(linea))
                except ValueError:
                    regs.append({"_ilegible": f"{ruta}:{n}"})
    return regs


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="orden", required=True)
    c = sub.add_parser("congela")
    c.add_argument("--episodios", required=True, help="JSON: lista de ids o de dicts con episode_id")
    c.add_argument("--puertas", help="puertas_inventario.json firmado (modo real)")
    c.add_argument("--modo", choices=MODOS, default="real")
    c.add_argument("--definicion", choices=sorted(DEFINICIONES), help="SÓLO en modo prueba (en real, de --puertas)")
    c.add_argument("--salida", required=True)
    v = sub.add_parser("verifica")
    v.add_argument("inventario")
    r = sub.add_parser("reconcilia")
    r.add_argument("inventario")
    r.add_argument("registros", nargs="+")
    r.add_argument("--json")
    r.add_argument("--sha256-inventario", help="digest externo PH-23; obligatorio en real")
    a = ap.parse_args()
    try:
        if a.orden == "congela":
            with open(a.episodios) as fh:
                eps = json.load(fh)
            if a.modo == "real":
                if a.definicion:
                    sys.exit("--definicion sólo en modo prueba: en real la definición viene firmada de PH-03")
                if not a.puertas:
                    raise FaltaPuerta("modo real sin --puertas: PH-03 y PH-15")
                p = puertas_desde_fichero(a.puertas, "real")
                inv = congela(eps, p["definicion"], p["causas_not_reached"], "real", p["origen"], p["firma"], aprobado=p["aprobado"])
            else:
                inv = congela(eps, a.definicion, None, "prueba", "PRUEBA", "PRUEBA", aprobado=True)
            guarda(inv, a.salida)
            print(f"{inv['n_opportunities']} oportunidades en {len(inv['episodes'])} episodios · {inv['inventory_sha256']}")
        elif a.orden == "verifica":
            inv = carga(a.inventario)
            print(f"OK {inv['inventory_sha256']} · {inv['n_opportunities']} oportunidades · {inv['opportunity_definition']}")
        else:
            inv = carga(a.inventario)
            inf = reconcilia(inv, lee_jsonl(a.registros), a.sha256_inventario)
            if a.json:
                with open(a.json, "w") as fh:
                    json.dump(inf, fh, ensure_ascii=False, indent=1)
            print(f"{'PASA' if inf['pasa'] else 'NO PASA'} · {inf['n_with_record']}/{inf['n_opportunities']} con registro"
                  f" · {inf['n_records']} registros · {len(inf['failures'])} fallos · {inf['by_state']}")
            for f in inf["failures"][:50]:
                print(f"  {f['tipo']:26s} {f['opportunity_id']} {f['detalle']}")
            sys.exit(0 if inf["pasa"] else 1)
    except FaltaPuerta as e:
        print(f"PUERTA PENDIENTE: {e}", file=sys.stderr)
        sys.exit(3)
    except InventarioInvalido as e:
        print(f"INVENTARIO INVÁLIDO: {e}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
