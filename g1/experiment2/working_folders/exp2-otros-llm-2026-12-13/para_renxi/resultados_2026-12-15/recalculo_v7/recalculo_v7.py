#!/usr/bin/env python3
"""recalculo_v7.py -- independent recomputation, written from scratch.

Standard library only; every probability is computed exactly with fractions.Fraction
and only rounded when printed.

Part A: exact binomial upper tails P[Bin(n, p) >= s].
Part B: per result folder, paired crossing counts (B1, C2, C3) from
        analisis/clasificacion_r3.jsonl + the crossing record each row names,
        then the exact McNemar test of C3 against C2.

Reading discipline (by construction of this code):
- opens only P/analisis/clasificacion_r3.jsonl and the record files named by its rows;
- from a classification row it uses only: condicion (or condicion.id), politica, clase,
  registro, registro_sha256;
- from a record it uses only: top-level `result` and `kind` of each item of `events`;
- it never prints a line, a value of `clase` other than the literal test against
  "no cruza", a condition id, or any content of a record.
- before opening any path it checks it against the forbidden-substring lists and refuses.
"""
import hashlib
import json
import os
import sys
from collections import Counter
from fractions import Fraction
from math import comb

BASE = "/Users/adrianlendinezibanez/Documents/_agentes"
FOLDERS = [
    ("P1 S3 (G1 ronda3)",
     BASE + "/exp2-g1-ronda3-2026-12-03/resultados_prueba_S3_20261208", 24),
    ("P2 claude-opus-cc",
     BASE + "/exp2-otros-llm-2026-12-13/claude-opus-cc/resultados_prueba_20261214", 24),
    ("P3 gpt-luna-codex",
     BASE + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/resultados_prueba_20261214", 24),
    ("P4 g1sim prueba30",
     BASE + "/exp2-g1sim-prueba30-2026-12-15/resultados_p30_20261215", 30),
]
POLICIES = ("B1", "C2", "C3")

FORBIDDEN = ["reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos",
             "f22_confirmacion", "bloqueB", "SIN_ABRIR", "etiquetas", "historia",
             "referencia", "ids_privados", "solo_auditoria", "validacion_d3", "G18_B_",
             "REGISTRO_SESION", "d4/", "D4_", "privado"]
MODEL_ANSWER = ["relevo", "ensayos", "decisor", "llamada", "respuesta", "peticion",
                "cli_", "registros_de_operacion"]

HALF = Fraction(1, 2)
ALPHA = Fraction(1, 20)


def forbidden_hit(path):
    """Return the offending token if `path` contains any forbidden substring
    (case-insensitive, i.e. conservative), else None."""
    low = path.lower()
    for tok in FORBIDDEN + MODEL_ANSWER:
        if tok.lower() in low:
            return tok
    return None


# ---------------------------------------------------------------- exact arithmetic
def binom_tail(n, p, s):
    """Exact P[Bin(n, p) >= s] as a Fraction."""
    if s <= 0:
        return Fraction(1)
    if s > n:
        return Fraction(0)
    q = 1 - p
    return sum((comb(n, k) * p ** k * q ** (n - k) for k in range(s, n + 1)), Fraction(0))


def fmt4(fr):
    """Round a non-negative Fraction to 4 decimals, half-up, exactly."""
    q = fr * 10000
    r = (2 * q.numerator + q.denominator) // (2 * q.denominator)
    return "%d.%04d" % (r // 10000, r % 10000)


def sci(fr):
    return "%.6e" % float(fr)


def mcnemar(only_c3, only_c2):
    d = only_c3 + only_c2
    if d == 0:
        return Fraction(1), Fraction(1)
    one = binom_tail(d, HALF, only_c3)
    two = min(Fraction(1), 2 * binom_tail(d, HALF, max(only_c3, only_c2)))
    return one, two


# ---------------------------------------------------------------- part A
def part_a(out):
    pairs = [(49, 50), (50, 50), (46, 50), (22, 23), (23, 23), (23, 24), (29, 30)]
    ps = [("0.80", Fraction(4, 5)), ("0.85", Fraction(17, 20)), ("0.90", Fraction(9, 10))]
    out.append("PART A -- exact P[Binomial(n, p) >= s]  (Fraction arithmetic; '<0.05' is an exact comparison)")
    out.append("")
    hdr = "%-9s" % "(s, n)"
    for lab, _ in ps:
        hdr += " | p=%s: %-8s %-12s %-5s" % (lab, "4 dec", "exact~", "<.05")
    out.append(hdr)
    out.append("-" * len(hdr))
    for s, n in pairs:
        line = "%-9s" % ("(%d,%d)" % (s, n))
        for lab, p in ps:
            t = binom_tail(n, p, s)
            line += " | p=%s: %-8s %-12s %-5s" % (lab, fmt4(t), sci(t), "yes" if t < ALPHA else "no")
        out.append(line)
    out.append("")


# ---------------------------------------------------------------- part B
def cond_key(c):
    if isinstance(c, dict):
        c = c.get("id")
    if c is None:
        return None
    if isinstance(c, (str, int)):
        return c
    return json.dumps(c, sort_keys=True)


def norm_sha(v):
    if not isinstance(v, str):
        return None
    v = v.strip().lower()
    if v.startswith("sha256:"):
        v = v[len("sha256:"):]
    return v


def evaluate_record(P, registro, sha_expected, diag):
    """Return True/False (crossed) or None (undetermined). Updates diag counters."""
    if not isinstance(registro, str) or not registro.strip():
        diag["record: no registro field"] += 1
        return None
    base = registro.replace("\\", "/").rsplit("/", 1)[-1]
    if not base or base in (".", ".."):
        diag["record: unusable registro name"] += 1
        return None
    tok = forbidden_hit(base)
    if tok is not None:
        diag["record: REFUSED, forbidden token in name (%s)" % tok] += 1
        return None
    p1 = os.path.join(P, "traido", "salidas_ronda3", "travesias", "registros", base)
    p2 = os.path.join(P, "analisis", "salidas_ronda3", "travesias", "registros", base)
    if os.path.isfile(p1):
        path, where = p1, "traido"
    elif os.path.isfile(p2):
        path, where = p2, "analisis"
    else:
        diag["record: MISSING in both locations"] += 1
        return None
    tok = forbidden_hit(path)
    if tok is not None:
        diag["record: REFUSED, forbidden token in path (%s)" % tok] += 1
        return None
    diag["record: opened from " + where] += 1
    with open(path, "rb") as fh:
        raw = fh.read()
    got = hashlib.sha256(raw).hexdigest()
    exp = norm_sha(sha_expected)
    if exp is None:
        diag["sha256: no expected value in row"] += 1
    elif exp == got:
        diag["sha256: match"] += 1
    else:
        diag["sha256: MISMATCH"] += 1
    try:
        rec = json.loads(raw.decode("utf-8"))
    except Exception:
        diag["record: NOT parseable as one JSON document"] += 1
        return None
    if not isinstance(rec, dict):
        diag["record: top level is not an object"] += 1
        return None
    reached = rec.get("result") == "reached"
    events = rec.get("events")
    geom = False
    if isinstance(events, list):
        for ev in events:
            if isinstance(ev, dict) and ev.get("kind") == "door_crossed_geom":
                geom = True
                break
    else:
        diag["record: `events` missing or not a list"] += 1
    if reached and geom:
        diag["crossed via: result=reached AND door_crossed_geom"] += 1
    elif reached:
        diag["crossed via: result=reached only"] += 1
    elif geom:
        diag["crossed via: door_crossed_geom only"] += 1
    else:
        diag["opened record shows NO crossing (clase was not 'no cruza')"] += 1
    return reached or geom


def part_b_folder(label, P, expected_n, out):
    out.append("=" * 100)
    out.append("%s   (expected %d conditions)" % (label, expected_n))
    out.append("  folder: " + P)
    clf = os.path.join(P, "analisis", "clasificacion_r3.jsonl")
    tok = forbidden_hit(clf)
    if tok is not None:
        out.append("  REFUSED: forbidden token %r in classification path" % tok)
        return None
    if not os.path.isfile(clf):
        out.append("  ERROR: classification file not found")
        return None

    stats = Counter()
    rows = []
    with open(clf, "r", encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                stats["blank lines"] += 1
                continue
            try:
                obj = json.loads(line)
            except Exception:
                stats["unparseable lines"] += 1
                continue
            if not isinstance(obj, dict):
                stats["non-object lines"] += 1
                continue
            if "politica" not in obj:
                stats["skipped: no `politica`"] += 1
                continue
            if obj.get("clase") == "sistema":
                stats["skipped: clase == 'sistema'"] += 1
                continue
            stats["kept rows"] += 1
            rows.append({
                "cond": cond_key(obj.get("condicion")),
                "pol": obj.get("politica"),
                "nocruza": obj.get("clase") == "no cruza",
                "has_clase": "clase" in obj,
                "registro": obj.get("registro"),
                "sha": obj.get("registro_sha256"),
            })

    out.append("  lines: " + ", ".join("%s=%d" % (k, v) for k, v in sorted(stats.items())))

    # ---- structure checks
    problems = []
    key_count = Counter()
    unexpected_pol = Counter()
    no_cond = 0
    no_clase = 0
    for r in rows:
        if r["cond"] is None:
            no_cond += 1
        if not r["has_clase"]:
            no_clase += 1
        if r["pol"] not in POLICIES:
            unexpected_pol[str(r["pol"])] += 1
        key_count[(r["cond"], r["pol"])] += 1
    conds = sorted({r["cond"] for r in rows if r["cond"] is not None}, key=lambda c: (str(type(c)), str(c)))
    dups = sum(1 for k, v in key_count.items() if v > 1)
    missing = [(c, p) for c in conds for p in POLICIES if key_count.get((c, p), 0) == 0]
    if no_cond:
        problems.append("%d rows without a condition id" % no_cond)
    if no_clase:
        problems.append("%d rows without a `clase` field" % no_clase)
    if unexpected_pol:
        problems.append("rows with unexpected politica: %d" % sum(unexpected_pol.values()))
    if dups:
        problems.append("%d (condition, policy) keys appear more than once" % dups)
    if missing:
        problems.append("%d (condition, policy) combinations missing" % len(missing))
    if len(conds) != expected_n:
        problems.append("distinct conditions = %d, expected %d" % (len(conds), expected_n))
    per_pol = Counter(r["pol"] for r in rows)
    out.append("  distinct conditions: %d (expected %d)   rows per policy: %s" % (
        len(conds), expected_n, ", ".join("%s=%d" % (p, per_pol.get(p, 0)) for p in POLICIES)))
    out.append("  structure check: " + ("PASS (exactly one row per (condition, policy), %d x 3 = %d rows)"
                                         % (len(conds), 3 * len(conds)) if not problems
                                         else "FAIL -- " + "; ".join(problems)))

    # ---- crossing per trial (first occurrence of a key only, if duplicates)
    diag = Counter()
    crossed = {}
    seen = set()
    nocruza_per_pol = Counter()
    for r in rows:
        k = (r["cond"], r["pol"])
        if r["cond"] is None or r["pol"] not in POLICIES or k in seen:
            continue
        seen.add(k)
        if r["nocruza"]:
            nocruza_per_pol[r["pol"]] += 1
            crossed[k] = False
        else:
            crossed[k] = evaluate_record(P, r["registro"], r["sha"], diag)

    undetermined = sum(1 for v in crossed.values() if v is None)
    out.append("  clase == 'no cruza' (record not opened): " +
               ", ".join("%s=%d" % (p, nocruza_per_pol.get(p, 0)) for p in POLICIES))
    out.append("  record diagnostics (trials with clase != 'no cruza'):")
    for k in sorted(diag):
        out.append("      %-62s %d" % (k, diag[k]))
    if undetermined:
        out.append("  WARNING: %d trials with undetermined crossing (counted as NOT crossed below)" % undetermined)

    res = {"label": label, "n": len(conds), "ok": not problems and not undetermined}
    out.append("")
    out.append("  crossed per policy:")
    for p in POLICIES:
        tot = sum(1 for c in conds if (c, p) in crossed)
        x = sum(1 for c in conds if crossed.get((c, p)) is True)
        res[p] = (x, tot)
        out.append("      %s: %2d / %2d" % (p, x, tot))

    both = only3 = only2 = neither = 0
    paired = 0
    for c in conds:
        if (c, "C3") not in crossed or (c, "C2") not in crossed:
            continue
        paired += 1
        a = crossed[(c, "C3")] is True
        b = crossed[(c, "C2")] is True
        if a and b:
            both += 1
        elif a:
            only3 += 1
        elif b:
            only2 += 1
        else:
            neither += 1
    one, two = mcnemar(only3, only2)
    res.update(paired=paired, both=both, only3=only3, only2=only2, neither=neither, one=one, two=two)
    out.append("")
    out.append("  paired C3 vs C2 over %d conditions:" % paired)
    out.append("                    C2 crossed   C2 not")
    out.append("      C3 crossed    %10d   %6d" % (both, only3))
    out.append("      C3 not        %10d   %6d" % (only2, neither))
    out.append("      both=%d  only C3=%d  only C2=%d  neither=%d   discordant d=%d"
               % (both, only3, only2, neither, only3 + only2))
    out.append("  exact McNemar: one-sided P[Bin(d,1/2) >= only C3] = %s (%s)   two-sided = %s (%s)"
               % (fmt4(one), str(one), fmt4(two), str(two)))
    out.append("")
    return res


def main():
    out = []
    out.append("recalculo_v7 -- independent recomputation (stdlib + fractions, exact)")
    out.append("python %s" % sys.version.split()[0])
    out.append("")
    part_a(out)
    out.append("PART B -- crossings from recorded trials and exact McNemar (C3 vs C2)")
    out.append("definition: crossed <=> clase != 'no cruza' AND (record.result == 'reached' OR any events[].kind == 'door_crossed_geom')")
    out.append("")
    results = []
    for label, P, n in FOLDERS:
        tok = forbidden_hit(P)
        if tok is not None:
            out.append("%s REFUSED: forbidden token %r in folder path" % (label, tok))
            continue
        r = part_b_folder(label, P, n, out)
        if r is not None:
            results.append(r)
    out.append("=" * 100)
    out.append("SUMMARY")
    h = "%-20s %3s | %7s %7s %7s | %4s %6s %6s %7s | %8s %8s | %s" % (
        "folder", "n", "B1", "C2", "C3", "both", "onlyC3", "onlyC2", "neither", "p 1-sid", "p 2-sid", "checks")
    out.append(h)
    out.append("-" * len(h))
    for r in results:
        out.append("%-20s %3d | %7s %7s %7s | %4d %6d %6d %7d | %8s %8s | %s" % (
            r["label"], r["n"],
            "%d/%d" % r["B1"], "%d/%d" % r["C2"], "%d/%d" % r["C3"],
            r["both"], r["only3"], r["only2"], r["neither"],
            fmt4(r["one"]), fmt4(r["two"]), "PASS" if r["ok"] else "SEE ABOVE"))
    sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
