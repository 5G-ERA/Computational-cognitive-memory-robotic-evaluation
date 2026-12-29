#!/usr/bin/env python3
"""Independent blind recount (2026-12-15). Standard library only.

Reads ONLY:
  P/analisis/clasificacion_r3.jsonl
  P/traido/salidas_ronda3/travesias/registros/<registro>
  P/traido/salidas_ronda3/ensayos.jsonl
From ensayos.jsonl it keeps ONLY: condicion["id"], politica, intento,
atribucion (sanitised), and per decision: accion, error, k, bool(llamada).
"""
import hashlib
import json
import math
import os
import sys

OUTDIR = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/recuento_abortos_2026-12-15"
ARMS = [
    ("Kimi", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208"),
    ("Opus", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214"),
    ("Luna", "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214"),
]
POLS = ["B1", "C2", "C3"]
FORBIDDEN_SUBSTR = ["reserva", "held", "h_val", "h_conf", "sellad", "conf-sim",
                    "etiquetas", "historia", "referencia", "privado", "d4", "D4",
                    "relevo", "peticion_", "respuesta_", "cli_", "congeladas"]
FORBIDDEN_KEYS = {"motivo", "decision", "llamada", "regla", "puerta_detalle", "objetivo",
                  "peticion_id", "base", "guarda", "frontera", "relevo", "estado",
                  "pose_antes_de_ejecutar", "rol_fuera_sha256"}

OUT = []
PROBLEMS = []


def say(s=""):
    OUT.append(s)


def problem(s):
    PROBLEMS.append(s)
    say("!! " + s)


def guard(path):
    for f in FORBIDDEN_SUBSTR:
        if f in path:
            raise PermissionError("path contains forbidden substring %r (not opened)" % f)


def sha_file(path):
    guard(path)
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def short(v, n=40):
    if v is None:
        return None
    if isinstance(v, bool):
        return v
    if isinstance(v, (int, float)):
        return v
    if isinstance(v, str):
        return v[:n]
    return "<%s>" % type(v).__name__


def safe_atrib(a):
    if a is None:
        return "None"
    if isinstance(a, bool) or isinstance(a, (int, float)):
        return repr(a)
    if isinstance(a, str):
        if len(a) <= 24 and " " not in a:
            return a
        return "<str len %d>" % len(a)
    if isinstance(a, dict):
        keys = [str(k)[:40] for k in a.keys()]
        ok = len(a) <= 12 and all(isinstance(k, str) and k not in FORBIDDEN_KEYS for k in a)
        if ok:
            for v in a.values():
                if isinstance(v, (bool, int, float)) or v is None:
                    continue
                if isinstance(v, str) and len(v) <= 24 and " " not in v:
                    continue
                ok = False
                break
        if ok:
            return json.dumps(a, sort_keys=True, ensure_ascii=False)
        return "keys=" + ",".join(sorted(keys))
    return "<%s>" % type(a).__name__


# ---------------- Clopper-Pearson one-sided lower bound ----------------
def binom_sf(x, n, p):
    """P(X >= x), X ~ Bin(n, p)."""
    if x <= 0:
        return 1.0
    return sum(math.comb(n, i) * (p ** i) * ((1.0 - p) ** (n - i)) for i in range(x, n + 1))


def cp_lower(x, n, alpha=0.05):
    if n == 0:
        return float("nan")
    if x == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2.0
        if binom_sf(x, n, mid) < alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2.0


# ---------------- loaders ----------------
def load_clasif(path):
    guard(path)
    rows = []
    n_header = 0
    n_sistema = {}
    clase_tally = {}
    with open(path, "r", encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln:
                continue
            d = json.loads(ln)
            if "politica" not in d:
                n_header += 1
                continue
            cond = d.get("condicion")
            if isinstance(cond, dict):
                cond = cond.get("id")
            pol = d.get("politica")
            clase = d.get("clase")
            clase_tally[(pol, clase)] = clase_tally.get((pol, clase), 0) + 1
            if clase == "sistema":
                n_sistema.setdefault(pol, []).append(cond)
                continue
            rows.append({"cond": cond, "pol": pol, "clase": clase,
                         "registro": d.get("registro"), "sha": d.get("registro_sha256")})
            del d
    return rows, n_header, n_sistema, clase_tally


def check_crossing(P, registro, expect_sha):
    """Returns (crossed, geom, reached, sha_ok, note)."""
    regdir = os.path.join(P, "traido", "salidas_ronda3", "travesias", "registros")
    if not isinstance(registro, str) or not registro:
        return None, None, None, None, "no registro field"
    note = ""
    path = os.path.join(regdir, registro)
    if not os.path.isfile(path):
        alt = os.path.join(regdir, os.path.basename(registro))
        if os.path.isfile(alt):
            path = alt
            note = "basename used"
        else:
            return None, None, None, None, "registro file not found"
    guard(path)
    with open(path, "rb") as fh:
        raw = fh.read()
    sha = hashlib.sha256(raw).hexdigest()
    sha_ok = (sha == expect_sha)
    d = json.loads(raw.decode("utf-8"))
    events = d.get("events") or []
    geom = any(isinstance(e, dict) and e.get("kind") == "door_crossed_geom" for e in events)
    reached = (d.get("result") == "reached")
    del d, raw, events
    return (geom or reached), geom, reached, sha_ok, note


def load_ensayos(path):
    guard(path)
    out = {}
    nlines = 0
    with open(path, "r", encoding="utf-8") as fh:
        for ln in fh:
            ln = ln.strip()
            if not ln:
                continue
            nlines += 1
            d = json.loads(ln)
            c = d.get("condicion")
            cid = c.get("id") if isinstance(c, dict) else c
            pol = d.get("politica")
            intento = d.get("intento")
            ep = d.get("episodio")
            decs = ep.get("decisiones") if isinstance(ep, dict) else None
            dl = []
            if isinstance(decs, list):
                for dec in decs:
                    if not isinstance(dec, dict):
                        dl.append({"accion": "<%s>" % type(dec).__name__, "error": None, "k": None, "llamada": None})
                        continue
                    ll = dec.get("llamada")
                    dl.append({"accion": short(dec.get("accion")),
                               "error": short(dec.get("error")),
                               "k": short(dec.get("k")),
                               "llamada": bool(ll)})
                    del ll
            atr = safe_atrib(d.get("atribucion")) if "atribucion" in d else "<absent>"
            del d, c, ep, decs
            out.setdefault((cid, pol), []).append({"intento": intento, "decs": dl, "atrib": atr,
                                                   "has_decs": isinstance(dl, list)})
    return out, nlines


def seq_of(decs):
    return ">".join(str(x["accion"]) for x in decs) if decs else "(empty)"


def target_before_abort(decs):
    acc = [x["accion"] for x in decs]
    if "Abort" not in acc:
        return None  # no Abort in sequence
    i = acc.index("Abort")
    return "Target" in acc[:i]


# ---------------- main ----------------
def main():
    assert abs(cp_lower(21, 22) - 0.8019) < 5e-4, cp_lower(21, 22)
    assert abs(cp_lower(23, 23) - 0.8779) < 5e-4, cp_lower(23, 23)
    say("CP sanity: 21/22 -> %.4f ; 23/23 -> %.4f" % (cp_lower(21, 22), cp_lower(23, 23)))

    data = {}   # arm -> {"rows": {(cid,pol): row}, "ens": {...}}
    for arm, P in ARMS:
        cpath = os.path.join(P, "analisis", "clasificacion_r3.jsonl")
        epath = os.path.join(P, "traido", "salidas_ronda3", "ensayos.jsonl")
        say("")
        say("=" * 70)
        say("ARM %s" % arm)
        say("  sha256 clasificacion_r3.jsonl: %s" % sha_file(cpath)[:12])
        say("  sha256 ensayos.jsonl:          %s" % sha_file(epath)[:12])
        rows, n_header, n_sistema, clase_tally = load_clasif(cpath)
        say("  header lines skipped (no politica): %d" % n_header)
        for p in sorted(n_sistema):
            say("  excluded clase=sistema rows, %s: %d %s" % (p, len(n_sistema[p]), sorted(n_sistema[p])))
        say("  clase tally (incl. sistema): " + "; ".join("%s/%s=%d" % (k[0], k[1], v) for k, v in sorted(clase_tally.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1])))))
        byp = {}
        for r in rows:
            byp.setdefault(r["pol"], []).append(r)
        for p in POLS:
            lst = byp.get(p, [])
            conds = [r["cond"] for r in lst]
            if len(lst) != 24 or len(set(conds)) != 24:
                problem("%s %s: ASSERTION FAILED: %d rows, %d distinct conditions" % (arm, p, len(lst), len(set(conds))))
            else:
                say("  assert %s: 24 rows, 24 distinct conditions OK" % p)
        extra = sorted(set(byp) - set(POLS), key=str)
        if extra:
            problem("%s: unexpected policies %s" % (arm, extra))
        rowmap = {}
        for r in rows:
            key = (r["cond"], r["pol"])
            if key in rowmap:
                problem("%s: duplicate scoring row %s" % (arm, key))
            rowmap[key] = r
        # crossing records
        n_sha_bad = 0
        for key in sorted(rowmap):
            r = rowmap[key]
            r["attempted"] = (r["clase"] != "no cruza")
            r["crossed"] = False
            r["geom"] = r["reached"] = None
            if r["attempted"]:
                try:
                    crossed, geom, reached, sha_ok, note = check_crossing(P, r["registro"], r["sha"])
                except PermissionError as e:
                    problem("%s %s: registro NOT OPENED: %s" % (arm, key, e))
                    crossed, geom, reached, sha_ok, note = None, None, None, None, "not opened"
                if note:
                    say("  note %s %s: %s" % (arm, key, note))
                if crossed is None:
                    problem("%s %s: crossing record unavailable (%s)" % (arm, key, note))
                    r["crossed"] = None
                else:
                    r["crossed"] = crossed
                    r["geom"], r["reached"] = geom, reached
                    if not sha_ok:
                        n_sha_bad += 1
                        problem("%s %s: registro sha256 MISMATCH" % (arm, key))
        say("  registro sha256 mismatches: %d" % n_sha_bad)
        ens, nlines = load_ensayos(epath)
        say("  ensayos.jsonl lines: %d ; distinct (cond,pol) pairs: %d" % (nlines, len(ens)))
        multi = sorted([(k, sorted([e["intento"] for e in v], key=str)) for k, v in ens.items() if len(v) > 1], key=lambda kv: (str(kv[0][1]), str(kv[0][0])))
        if multi:
            for k, ints in multi:
                say("  REPEATED ensayo pair %s/%s: intentos %s -> using max" % (k[1], k[0], ints))
        else:
            say("  repeated ensayo pairs: none")
        for key, r in rowmap.items():
            lst = ens.get(key)
            if not lst:
                problem("%s %s: no ensayo line" % (arm, key))
                r["ens"] = None
                continue
            try:
                best = max(lst, key=lambda e: (e["intento"] if isinstance(e["intento"], (int, float)) else -1))
            except Exception:
                best = lst[-1]
            r["ens"] = best
        not_scored = sorted([k for k in ens if k not in rowmap], key=lambda k: (str(k[1]), str(k[0])))
        if not_scored:
            say("  ensayo pairs with no scoring row (e.g. sistema-only): %s" % ["%s/%s" % (k[1], k[0]) for k in not_scored])
        data[arm] = rowmap

    # ---------------- per-arm reports ----------------
    arm_names = [a for a, _ in ARMS]
    summary = []
    for arm in arm_names:
        rowmap = data[arm]
        say("")
        say("=" * 70)
        say("ARM %s : RESULTS" % arm)
        # A
        say(" A. per policy (of 24): crossed / attempted / not-attempted   [geom-event n, reached n among attempted]")
        for p in POLS:
            rs = [r for (c, pp), r in rowmap.items() if pp == p]
            att = sum(1 for r in rs if r["attempted"])
            cr = sum(1 for r in rs if r["crossed"] is True)
            unk = sum(1 for r in rs if r["crossed"] is None)
            ng = sum(1 for r in rs if r["geom"] is True)
            nr = sum(1 for r in rs if r["reached"] is True)
            say("   %s: crossed=%d attempted=%d not_attempted=%d  [geom=%d reached=%d]%s" % (
                p, cr, att, len(rs) - att, ng, nr, ("  UNKNOWN=%d" % unk) if unk else ""))
        # B
        say(" B. C3 action sequences (multiset):")
        ms = {}
        for (c, p), r in rowmap.items():
            if p != "C3":
                continue
            s = seq_of(r["ens"]["decs"]) if r.get("ens") else "(no ensayo)"
            ms[s] = ms.get(s, 0) + 1
        for s, n in sorted(ms.items(), key=lambda kv: (-kv[1], kv[0])):
            say("   %3d  %s" % (n, s))
        # C, D, E
        say(" C/D. C3 trials that did NOT attempt a crossing:")
        succ = fail = left = undefined = 0
        cr_c3 = att_fail = 0
        for (c, p), r in sorted(rowmap.items()):
            if p != "C3":
                continue
            if r["attempted"]:
                if r["crossed"] is True:
                    succ += 1
                    cr_c3 += 1
                else:
                    fail += 1
                    att_fail += 1
                continue
            e = r.get("ens")
            decs = e["decs"] if e else []
            tba = target_before_abort(decs)
            say("   - %s  intento=%s  seq=%s" % (c, e["intento"] if e else None, seq_of(decs)))
            for x in decs:
                say("       k=%s accion=%s error=%s llamada_nonempty=%s" % (x["k"], x["accion"], x["error"], x["llamada"]))
            say("       Target before Abort: %s" % ("NO ABORT IN SEQUENCE" if tba is None else tba))
            say("       atribucion: %s" % (e["atrib"] if e else None))
            others = [(a2, p2) for a2 in arm_names for p2 in POLS if not (a2 == arm and p2 == "C3")]
            n_oth_cr = 0
            for a2, p2 in others:
                r2 = data[a2].get((c, p2))
                if r2 is not None and r2["crossed"] is True:
                    n_oth_cr += 1
            missing = sum(1 for a2, p2 in others if data[a2].get((c, p2)) is None)
            b1 = rowmap.get((c, "B1"))
            c2 = rowmap.get((c, "C2"))
            say("       D: other 8 runs crossed=%d/8%s ; same-arm B1 attempted=%s crossed=%s ; same-arm C2 attempted=%s crossed=%s" % (
                n_oth_cr, (" (missing %d)" % missing) if missing else "",
                b1["attempted"] if b1 else None, b1["crossed"] if b1 else None,
                c2["attempted"] if c2 else None, c2["crossed"] if c2 else None))
            if tba is True:
                left += 1
                verdict = "LEFT OUT"
            elif tba is None:
                undefined += 1
                verdict = "UNDEFINED (no Abort in sequence)"
            elif n_oth_cr >= 1:
                fail += 1
                verdict = "FAILURE"
            else:
                undefined += 1
                verdict = "NOT COVERED BY RULE (no Target, no other run crossed)"
            say("       E verdict: %s" % verdict)
        say(" E. C3 rule: successes(crossed)=%d failures=%d [attempted-not-crossed=%d, abort-failures=%d] left_out=%d not_covered=%d" % (
            succ, fail, att_fail, fail - att_fail, left, undefined))
        lb1 = cp_lower(succ, succ + fail)
        lb2 = cp_lower(succ + left, succ + left + fail)
        say("    CP lower 0.05: %d/%d -> %.4f ; left-out as successes: %d/%d -> %.4f" % (
            succ, succ + fail, lb1, succ + left, succ + left + fail, lb2))
        if undefined:
            lb3 = cp_lower(succ + undefined, succ + undefined + fail)
            lb4 = cp_lower(succ + undefined + left, succ + undefined + left + fail)
            say("    (variant: not-covered counted as successes: %d/%d -> %.4f ; plus left-out: %d/%d -> %.4f)" % (
                succ + undefined, succ + undefined + fail, lb3, succ + undefined + left, succ + undefined + left + fail, lb4))
        summary.append((arm, succ, fail, left, undefined, lb1, lb2))
        # F
        rs = [r for (c, pp), r in rowmap.items() if pp == "C2"]
        att = sum(1 for r in rs if r["attempted"])
        cr = sum(1 for r in rs if r["crossed"] is True)
        anc = sorted(c for (c, pp), r in rowmap.items() if pp == "C2" and r["attempted"] and r["crossed"] is not True)
        say(" F. C2: crossed=%d attempted=%d not_attempted=%d ; attempted-not-crossed: %s" % (cr, att, len(rs) - att, anc))

    say("")
    say("=" * 70)
    say("SUMMARY C3 (arm, successes, failures, left_out, not_covered, CP_lower, CP_lower_leftout_as_success)")
    for s in summary:
        say("  %s  %d  %d  %d  %d  %.4f  %.4f" % s)
    say("")
    say("PROBLEMS: %d" % len(PROBLEMS))
    for p in PROBLEMS:
        say("  " + p)
    me = os.path.abspath(__file__)
    say("script sha256: %s" % sha_file(me))
    text = "\n".join(OUT) + "\n"
    outp = os.path.join(OUTDIR, "salida_recuento.txt")
    with open(outp, "w", encoding="utf-8") as fh:
        fh.write(text)
    sys.stdout.write(text)


if __name__ == "__main__":
    main()
