#!/usr/bin/python3 -B
"""Independent recount C (brief BRIEF_RECOUNT_C.md).

Prints nothing from A, B or E. Writes counts, booleans, hashes and the few
values the brief explicitly allows into recuento_c.json.
"""
import hashlib
import json
import os
import sys
from collections import Counter, defaultdict
from decimal import Decimal, ROUND_FLOOR

import numpy as np

A_PATH = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/tandas/congeladas/liberacion_v2.json"
B_PATH = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-real-transfer-2026-12-12/parte0/release_v2.0_DRAFT2.json"
E_PATH = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl"
OUT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = os.path.join(OUT_DIR, "recuento_c.json")

LISTS = ["meta_parametros", "roles", "relaciones", "envolventes"]


def canon(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def read_bytes(p):
    with open(p, "rb") as fh:
        return fh.read()


# ---------------------------------------------------------------- check 1
def strings_in(x):
    """All string keys and string scalar values anywhere inside x."""
    out = set()
    if isinstance(x, dict):
        for k, v in x.items():
            out.add(k)
            out |= strings_in(v)
    elif isinstance(x, list):
        for v in x:
            out |= strings_in(v)
    elif isinstance(x, str):
        out.add(x)
    return out


def as_search_strings(values):
    """Strings to look for: strings as-is, other scalars by canonical JSON."""
    out = set()
    for v in values:
        if v is None:
            continue
        out.add(v if isinstance(v, str) else canon(v))
    return out


def in_domain(value, dominio):
    """Value inside dominio. dominio list -> membership by canonical JSON.
    A list value is inside if every element is."""
    if isinstance(dominio, dict):
        dom = set(canon(k) for k in dominio.keys())
    elif isinstance(dominio, list):
        dom = set(canon(d) for d in dominio)
    else:
        return None
    if isinstance(value, list):
        return len(value) > 0 and all(canon(v) in dom for v in value)
    return canon(value) in dom


def check1(A, B, a_bytes, b_bytes):
    r = {}
    r["sha256_A"] = sha256_bytes(a_bytes)
    r["sha256_B"] = sha256_bytes(b_bytes)
    r["A_is_object"] = isinstance(A, dict)
    r["B_is_object"] = isinstance(B, dict)
    keysA = sorted(A.keys())
    keysB = sorted(B.keys())
    r["top_level_keys_B"] = keysB
    r["keys_B_not_in_A"] = sorted(set(keysB) - set(keysA))
    r["keys_A_not_in_B"] = sorted(set(keysA) - set(keysB))
    r["version_equal_A_B"] = canon(A.get("version")) == canon(B.get("version"))

    lists = {}
    for name in LISTS:
        la = A.get(name)
        lb = B.get(name)
        d = {"A_is_list": isinstance(la, list), "B_is_list": isinstance(lb, list)}
        if isinstance(la, list) and isinstance(lb, list):
            ca = [canon(x) for x in la]
            cb = [canon(x) for x in lb]
            sa, sb = set(ca), set(cb)
            kept = sum(1 for c in ca if c in sb)
            added = sum(1 for c in cb if c not in sa)
            d.update({
                "n_A": len(la), "n_B": len(lb),
                "kept_A_in_B": kept,
                "kept_str": f"kept {kept} of {len(la)}",
                "added_B_not_in_A": added,
                "duplicates_within_A": len(ca) - len(sa),
                "duplicates_within_B": len(cb) - len(sb),
            })
        lists[name] = d
    r["lists"] = lists

    # added meta_parametros
    mpA = A.get("meta_parametros") or []
    mpB = B.get("meta_parametros") or []
    setA = set(canon(x) for x in mpA)
    nombresA = set(x.get("nombre") for x in mpA if isinstance(x, dict))
    added_items = [x for x in mpB if canon(x) not in setA]
    blob_rre = {k: canon(B.get(k)) for k in ("roles", "relaciones", "envolventes")}
    tokens_rre = {k: strings_in(B.get(k)) for k in ("roles", "relaciones", "envolventes")}
    added_rep = []
    for it in added_items:
        e = {"is_object": isinstance(it, dict)}
        if isinstance(it, dict):
            nombre = it.get("nombre")
            dom = it.get("dominio")
            e["nombre"] = nombre
            e["puesto_por"] = it.get("puesto_por")
            e["dominio_type"] = type(dom).__name__
            if isinstance(dom, list):
                e["dominio_distinct_values"] = len(set(canon(v) for v in dom))
                e["dominio_len"] = len(dom)
            elif isinstance(dom, dict):
                e["dominio_distinct_values"] = len(dom)
                e["dominio_note"] = "dominio is an object; counted its keys"
            else:
                e["dominio_distinct_values"] = None
            e["nombre_also_in_A_meta_parametros"] = nombre in nombresA
            e["item_keys"] = sorted(it.keys())
            if isinstance(nombre, str):
                e["nombre_in_canonical_roles_relaciones_envolventes_substring"] = any(
                    nombre in blob_rre[k] for k in blob_rre)
                e["nombre_substring_by_list"] = {k: nombre in blob_rre[k] for k in blob_rre}
                e["nombre_as_exact_string_token_by_list"] = {
                    k: nombre in tokens_rre[k] for k in tokens_rre}
        added_rep.append(e)
    r["added_meta_parametros"] = {"count": len(added_items), "items": added_rep}

    # envelopes
    def env_map(L):
        m = {}
        dup = 0
        bad = 0
        for it in (L or []):
            if not isinstance(it, dict):
                bad += 1
                continue
            key = canon([it.get("rol"), it.get("participante")])
            modos = it.get("modos")
            if isinstance(modos, list):
                val = canon(sorted(modos, key=canon))
            else:
                val = canon(modos)
            if key in m:
                dup += 1
            m[key] = val
        return m, dup, bad

    mA, dupA, badA = env_map(A.get("envolventes"))
    mB, dupB, badB = env_map(B.get("envolventes"))
    diff = sum(1 for k in mA if k in mB and mA[k] != mB[k])
    missing = sum(1 for k in mA if k not in mB)
    r["envelopes"] = {
        "keys_A": len(mA), "keys_B": len(mB),
        "A_keys_modos_different_in_B": diff,
        "A_keys_missing_in_B": missing,
        "A_keys_different_or_missing_in_B": diff + missing,
        "B_keys_not_in_A": sum(1 for k in mB if k not in mA),
        "duplicate_keys_A": dupA, "duplicate_keys_B": dupB,
        "non_object_items_A": badA, "non_object_items_B": badB,
    }

    # rules: the key(s) B has that A lacks
    mp_by_nombre = {}
    for it in mpB:
        if isinstance(it, dict) and "nombre" in it:
            mp_by_nombre[it["nombre"]] = it
    role_names = set()
    for it in (B.get("roles") or []):
        if isinstance(it, dict):
            role_names.add(it.get("nombre"))
        else:
            role_names.add(it)
    participantes = set()
    modos_all = set()
    for it in (B.get("envolventes") or []):
        if isinstance(it, dict):
            participantes.add(it.get("participante"))
            for m in (it.get("modos") or []):
                modos_all.add(m if isinstance(m, str) else canon(m))
    s_roles = as_search_strings(role_names)
    s_part = as_search_strings(participantes)
    s_modes = as_search_strings(modos_all)

    rules_rep = {}
    for key in r["keys_B_not_in_A"]:
        val = B.get(key)
        kr = {"type": type(val).__name__}
        if isinstance(val, list):
            kr["n_rules"] = len(val)
            items = []
            for i, rule in enumerate(val):
                e = {"index": i, "is_object": isinstance(rule, dict)}
                if isinstance(rule, dict):
                    e["keys"] = sorted(rule.keys())
                    ex = rule.get("exige")
                    e["exige_type"] = type(ex).__name__
                    if isinstance(ex, dict):
                        e["exige_n_entries"] = len(ex)
                        checks = []
                        for nm, v in ex.items():
                            named = nm in mp_by_nombre
                            inside = None
                            if named:
                                inside = in_domain(v, mp_by_nombre[nm].get("dominio"))
                            checks.append({"names_meta_parametro": named,
                                           "value_in_dominio": inside,
                                           "value_is_list": isinstance(v, list)})
                        e["exige_entries"] = checks
                        e["exige_all_valid"] = (len(ex) > 0 and all(
                            c["names_meta_parametro"] and c["value_in_dominio"] is True
                            for c in checks))
                    else:
                        e["exige_all_valid"] = None
                    e["has_si_no"] = "si_no" in rule
                    e["si_no"] = rule.get("si_no")
                    cr = canon(rule)
                    toks = strings_in(rule)
                    e["contains_role_nombre_substring"] = any(s in cr for s in s_roles if s)
                    e["contains_envelope_participante_substring"] = any(s in cr for s in s_part if s)
                    e["contains_envelope_mode_substring"] = any(s in cr for s in s_modes if s)
                    e["contains_any_substring"] = (e["contains_role_nombre_substring"]
                                                   or e["contains_envelope_participante_substring"]
                                                   or e["contains_envelope_mode_substring"])
                    e["contains_role_nombre_token"] = bool(toks & s_roles)
                    e["contains_envelope_participante_token"] = bool(toks & s_part)
                    e["contains_envelope_mode_token"] = bool(toks & s_modes)
                    e["contains_any_token"] = (e["contains_role_nombre_token"]
                                               or e["contains_envelope_participante_token"]
                                               or e["contains_envelope_mode_token"])
                items.append(e)
            kr["rules"] = items
        rules_rep[key] = kr
    r["rules_in_keys_B_not_in_A"] = rules_rep
    r["n_role_nombres_B"] = len(s_roles)
    r["n_envelope_participantes_B"] = len(s_part)
    r["n_envelope_modes_B"] = len(s_modes)
    return r


# ---------------------------------------------------------------- check 2
def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def clearance_class(h):
    q = Decimal(repr(float(h))) / Decimal("0.10")
    return int(q.to_integral_value(rounding=ROUND_FLOOR))


def check2(e_bytes):
    events = []
    bad_lines = 0
    for line in e_bytes.decode("utf-8").splitlines():
        if not line.strip():
            continue
        try:
            events.append(json.loads(line))
        except Exception:
            bad_lines += 1
    r = {"sha256_E": sha256_bytes(e_bytes), "n_events": len(events),
         "unparseable_lines": bad_lines}

    diag = Counter()
    vs = []
    for ev in events:
        lec = ev.get("lecturas")
        if not isinstance(lec, dict):
            diag["lecturas_missing_or_not_object"] += 1
            lec = {}
        v = lec.get("v_lineal")
        if v is None:
            diag["v_lineal_null"] += 1
        elif is_num(v):
            vs.append(float(v))
        else:
            diag["v_lineal_non_numeric"] += 1
    r["n_with_v_lineal"] = len(vs)
    q1, q2 = (np.quantile(np.array(vs), 1 / 3), np.quantile(np.array(vs), 2 / 3)) if vs else (None, None)
    r["cut_points_sha256_of_repr"] = sha256_bytes(repr((float(q1), float(q2))).encode()) if vs else None

    cells_of = []
    for ev in events:
        lec = ev.get("lecturas") if isinstance(ev.get("lecturas"), dict) else {}
        v = lec.get("v_lineal")
        if is_num(v):
            v = float(v)
            sc = 0 if v <= q1 else (1 if v <= q2 else 2)
        else:
            sc = "na"
        h = lec.get("holgura_min_m")
        if h is None:
            hi, hd = lec.get("holgura_izq_m"), lec.get("holgura_der_m")
            if hi is not None and hd is not None:
                h = min(hi, hd)
                diag["h_from_min_izq_der"] += 1
        if h is None:
            cc = "na"
            diag["h_null"] += 1
        elif is_num(h):
            cc = clearance_class(h)
        else:
            cc = "na"
            diag["h_non_numeric"] += 1
        cells_of.append((sc, cc))
    r["diagnostics"] = dict(diag)

    luz_counts = Counter()
    for ev in events:
        l = ev.get("luz")
        luz_counts["null" if l is None else str(l)] += 1
    r["luz_counts"] = dict(sorted(luz_counts.items()))

    unexpected = Counter()
    for ev in events:
        for lab in ("y_primaria", "y_sensibilidad"):
            y = ev.get(lab)
            if y is not None and y not in (0, 1):
                unexpected[lab] += 1
        a = ev.get("atribuible")
        if a is not None and a not in (0, 1):
            unexpected["atribuible"] += 1
    r["unexpected_values"] = dict(unexpected)

    def vc(field):
        c = Counter()
        for ev in events:
            if field not in ev:
                c["key_missing"] += 1
            else:
                v = ev.get(field)
                c["null" if v is None else str(int(v)) if v in (0, 1) else "other"] += 1
        return dict(sorted(c.items()))
    r["value_counts"] = {f: vc(f) for f in ("atribuible", "y_primaria", "y_sensibilidad")}
    r["value_counts"]["lecturas_key_missing"] = sum(1 for ev in events if "lecturas" not in ev)
    r["value_counts"]["cell_speed_na_and_clearance_na"] = sum(
        1 for c in cells_of if c[0] == "na" and c[1] == "na")

    sets = {
        "all": lambda ev: True,
        "luz_adequate": lambda ev: ev.get("luz") == "adequate",
        "luz_inadequate": lambda ev: ev.get("luz") == "inadequate",
    }
    out = {}
    for lab in ("y_primaria", "y_sensibilidad"):
        out[lab] = {}
        for sname, pred in sets.items():
            in_set = 0
            dropped_null = 0
            dropped_attr = 0
            cell_s = defaultdict(int)
            cell_f = defaultdict(int)
            cell_n = defaultdict(int)
            for ev, cell in zip(events, cells_of):
                if not pred(ev):
                    continue
                in_set += 1
                y = ev.get(lab)
                if y is None:
                    dropped_null += 1
                    continue
                atr = ev.get("atribuible")
                if y == 0 and atr == 1:
                    dropped_attr += 1
                    continue
                cell_n[cell] += 1
                if y == 1:
                    cell_s[cell] += 1
                elif y == 0 and atr != 1:
                    cell_f[cell] += 1
            n_kept = sum(cell_n.values())
            pairs = sum(cell_s[c] * cell_f[c] for c in cell_n)
            conf = [c for c in cell_n if cell_s[c] > 0 and cell_f[c] > 0]
            out[lab][sname] = {
                "events_in_set_before_drop": in_set,
                "dropped_y_null": dropped_null,
                "dropped_y0_atribuible1": dropped_attr,
                "events": n_kept,
                "safe_successes": sum(cell_s.values()),
                "failures_counted": sum(cell_f.values()),
                "cells": len(cell_n),
                "cells_fewer_than_5_events": sum(1 for c in cell_n if cell_n[c] < 5),
                "conflicting_pairs": pairs,
                "conflicting_cells": len(conf),
                "events_in_conflicting_cells": sum(cell_n[c] for c in conf),
            }
    r["by_label"] = out
    return r


def main():
    a_bytes = read_bytes(A_PATH)
    b_bytes = read_bytes(B_PATH)
    e_bytes = read_bytes(E_PATH)
    A = json.loads(a_bytes.decode("utf-8"))
    B = json.loads(b_bytes.decode("utf-8"))
    res = {
        "brief": "BRIEF_RECOUNT_C.md",
        "script": os.path.basename(__file__),
        "check1_B_inherits_A": check1(A, B, a_bytes, b_bytes),
        "check2_conflicting_pairs_by_lighting": check2(e_bytes),
    }
    with open(OUT_PATH, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=2, sort_keys=False)
        fh.write("\n")
    sys.stdout.write("written\n")


if __name__ == "__main__":
    main()
