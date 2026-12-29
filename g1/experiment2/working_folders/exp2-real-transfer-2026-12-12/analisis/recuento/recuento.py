"""Independent recount of DEFINITION_stage12_physical_G1.md (Part C, stages 1-2, physical G1).

Written from the definition alone. Prints counts and bounds only: never an event row,
an id or a free-text field.

Run: nice -n 15 /usr/bin/python3 -B recuento.py
"""
import hashlib
import json
import math
import os
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP

DATA = os.path.expanduser(
    "~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl")
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "recuento.json")
SHA_PREFIX = "dbc42684"

# Candidate regions, in the order of the definition ("any" = None).
CLEARANCE = [None, "0.50", "0.55", "0.58", "0.60"]   # holgura_min_m >= c
LATERAL = [None, "0.10", "0.08", "0.05"]            # |l_m| <= x
HEADING = [None, "8", "5", "3"]                     # |theta_deg| <= t
DISTANCE = [None, "0.70", "0.75", "0.80"]           # d_m >= d
ALPHAS = (0.05, 0.0125)
THETAS = (0.85, 0.80)
FIELDS = {"clearance": ("holgura_min_m", 3), "lateral": ("l_m", 3),
          "heading": ("theta_deg", 1), "distance": ("d_m", 3)}


# ---------------------------------------------------------------- Clopper-Pearson
def upper_tail(s, n, p):
    """P(X >= s | n, p), X ~ Binomial(n, p)."""
    if s <= 0:
        return 1.0
    if p <= 0.0:
        return 0.0
    if p >= 1.0:
        return 1.0
    total = 0.0
    for k in range(s, n + 1):
        total += math.comb(n, k) * (p ** k) * ((1.0 - p) ** (n - k))
    return min(total, 1.0)


def cp_lower(s, n, a):
    """Exact one-sided Clopper-Pearson lower bound: p with P(X >= s | n, p) = a; 0 if s = 0."""
    if n == 0 or s == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if upper_tail(s, n, mid) < a:
            lo = mid
        else:
            hi = mid
        if hi - lo < 1e-15:
            break
    return 0.5 * (lo + hi)


# ---------------------------------------------------------------- rounding variants
def rounder(mode):
    """Return f(value, ndigits) -> comparable number, or None if the value is missing."""
    def f(v, nd):
        if v is None:
            return None
        if mode == "unrounded":
            return Decimal(v) if not isinstance(v, Decimal) else v
        if mode == "float_round":   # Python round() on the binary float
            return Decimal(repr(round(float(v), nd)))
        q = Decimal(1).scaleb(-nd)
        d = v if isinstance(v, Decimal) else Decimal(v)
        rule = ROUND_HALF_UP if mode == "half_up" else ROUND_HALF_EVEN
        return d.quantize(q, rounding=rule)   # on the literal written in the file
    return f


# ---------------------------------------------------------------- load
raw = open(DATA, "rb").read()
sha = hashlib.sha256(raw).hexdigest()
assert sha.startswith(SHA_PREFIX), "sha256 prefix mismatch"

events = []
bad_lines = 0
for line in raw.decode("utf-8").splitlines():
    if not line.strip():
        continue
    try:
        events.append(json.loads(line, parse_float=Decimal))
    except json.JSONDecodeError:
        bad_lines += 1

checks = {"lines_parsed": len(events), "lines_unparsed": bad_lines}
checks["luz_values"] = {}
checks["label_values"] = {}
for e in events:
    lz = e.get("luz")
    key = lz if lz in ("adequate", "inadequate") else ("null" if lz is None else "other")
    checks["luz_values"][key] = checks["luz_values"].get(key, 0) + 1
    y = e.get("y_sensibilidad")
    ky = "null" if y is None else (str(int(y)) if y in (0, 1) and not isinstance(y, bool) else "other")
    checks["label_values"][ky] = checks["label_values"].get(ky, 0) + 1
non_numeric = 0
missing_lecturas = 0
for e in events:
    lec = e.get("lecturas")
    if not isinstance(lec, dict):
        missing_lecturas += 1
        continue
    for name, _ in FIELDS.values():
        v = lec.get(name)
        if v is not None and (isinstance(v, bool) or not isinstance(v, (int, Decimal))):
            non_numeric += 1
checks["lecturas_not_object"] = missing_lecturas
checks["non_numeric_readings"] = non_numeric


def reading(e, key):
    lec = e.get("lecturas") or {}
    return lec.get(FIELDS[key][0])


def labelled(e):
    return e.get("y_sensibilidad") in (0, 1) and not isinstance(e.get("y_sensibilidad"), bool)


def safe(e):
    return e.get("y_sensibilidad") == 1


# ---------------------------------------------------------------- counting
def passes(e, cond, rnd):
    """cond = dict key -> threshold string or None."""
    for key, thr in cond.items():
        if thr is None:
            continue
        v = rnd(reading(e, key), FIELDS[key][1])
        if v is None:
            return False            # missing reading: out of any row that conditions on it
        t = Decimal(thr)
        if key in ("clearance", "distance"):
            if not v >= t:
                return False
        else:
            if not abs(v) <= t:
                return False
    return True


def count(pop, cond, rnd):
    sel = [e for e in pop if passes(e, cond, rnd)]
    return sum(1 for e in sel if safe(e)), len(sel)


def num(thr):
    if thr is None:
        return None
    d = Decimal(thr)
    return int(d) if d == d.to_integral_value() and "." not in thr else float(d)


def table(rnd):
    labelled_all = [e for e in events if labelled(e)]
    adequate = [e for e in labelled_all if e.get("luz") == "adequate"]
    control = {
        "all": list(count(labelled_all, {}, rnd)),
        "adequate": list(count(adequate, {}, rnd)),
        "clearance_058_all_light": list(count(labelled_all, {"clearance": "0.58"}, rnd)),
    }
    rows = []
    for c in CLEARANCE:
        for x in LATERAL:
            for t in HEADING:
                for d in DISTANCE:
                    cond = {"clearance": c, "lateral": x, "heading": t, "distance": d}
                    s, n = count(adequate, cond, rnd)
                    rows.append({"cond": cond, "n": n, "s": s})
    return control, rows, len(adequate)


PRIMARY = "float_round"
control, rows, n_adequate = table(rounder(PRIMARY))

out_rows = []
stable_flip_by_display_rounding = 0
for r in rows:
    s, n = r["s"], r["n"]
    l05 = cp_lower(s, n, 0.05)
    l0125 = cp_lower(s, n, 0.0125)
    row = {
        "clearance_ge": num(r["cond"]["clearance"]),
        "lateral_le": num(r["cond"]["lateral"]),
        "heading_le": num(r["cond"]["heading"]),
        "distance_ge": num(r["cond"]["distance"]),
        "n": n, "s": s,
        "L05": round(l05, 4), "L0125": round(l0125, 4),
        "stable_085": l05 >= 0.85, "stable_080": l05 >= 0.80,
    }
    for th, k in ((0.85, "stable_085"), (0.80, "stable_080")):
        if (round(l05, 4) >= th) != row[k]:
            stable_flip_by_display_rounding += 1
    row["_l05"] = l05
    out_rows.append(row)

tolerance = {}
SIGMA = 0.07
for h in ("0.05", "0.08", "0.10"):
    for k in ("1", "1.645", "2"):
        tolerance[f"h={h},k={k}"] = round(float(h) - float(k) * SIGMA, 6)

# ---------------------------------------------------------------- self-checks of the bound
bound_checks = {"s_eq_n_closed_form_maxdiff": 0.0, "tail_at_bound_maxdiff": 0.0}
for r in out_rows:
    s, n = r["s"], r["n"]
    if n and s == n:
        cf = 0.05 ** (1.0 / n)
        bound_checks["s_eq_n_closed_form_maxdiff"] = max(
            bound_checks["s_eq_n_closed_form_maxdiff"], abs(cf - r["_l05"]))
    if s > 0:
        bound_checks["tail_at_bound_maxdiff"] = max(
            bound_checks["tail_at_bound_maxdiff"], abs(upper_tail(s, n, r["_l05"]) - 0.05))

# ---------------------------------------------------------------- rounding sensitivity
variant_diff = {}
for mode in ("half_up", "half_even", "unrounded"):
    c2, r2, _ = table(rounder(mode))
    nd = sum(1 for a, b in zip(rows, r2) if (a["n"], a["s"]) != (b["n"], b["s"]))
    variant_diff[mode] = {"rows_differing": nd, "control_differs": c2 != control}

# ---------------------------------------------------------------- write
json_rows = [{k: v for k, v in r.items() if not k.startswith("_")} for r in out_rows]
with open(OUT, "w") as fh:
    json.dump({"control": control, "rows": json_rows, "tolerance": tolerance}, fh, indent=1)

# ---------------------------------------------------------------- report (counts only)
def label(r):
    f = lambda v: "any" if v is None else v
    return (f"clr>={f(r['clearance_ge'])} |lat|<={f(r['lateral_le'])} "
            f"|hdg|<={f(r['heading_le'])} dist>={f(r['distance_ge'])}")


print("sha256 prefix:", sha[:16])
print("checks:", json.dumps(checks))
print("adequate labelled events (row population):", n_adequate)
print("control:", json.dumps(control))
print("rows:", len(json_rows))
print("bound self-checks:", json.dumps(bound_checks))
print("stable flag changed by 4-decimal display rounding:", stable_flip_by_display_rounding)
print("rounding variants vs", PRIMARY, ":", json.dumps(variant_diff))
print("\nno-condition row and clearance-only rows:")
for r in out_rows:
    if r["lateral_le"] is None and r["heading_le"] is None and r["distance_ge"] is None:
        print(f"  {label(r)}  n={r['n']} s={r['s']} L05={r['L05']} L0125={r['L0125']} "
              f"st085={r['stable_085']} st080={r['stable_080']}")
for th, k in ((0.85, "stable_085"), (0.80, "stable_080")):
    st = [r for r in out_rows if r[k]]
    print(f"\nstable at {th}: {len(st)} rows")
    if st:
        mx = max(r["n"] for r in st)
        top = [r for r in st if r["n"] == mx]
        print(f"  most events among stable: n={mx}, {len(top)} row(s) tied")
        for r in sorted(top, key=lambda r: -r["_l05"]):
            print(f"   {label(r)}  n={r['n']} s={r['s']} L05={r['L05']} L0125={r['L0125']}")
ge20 = sorted([r for r in out_rows if r["n"] >= 20], key=lambda r: (-r["_l05"], -r["n"]))
print(f"\nrows with n>=20: {len(ge20)}; distinct (n,s) among them:",
      len({(r['n'], r['s']) for r in ge20}))
print("top 15 by L05:")
for r in ge20[:15]:
    print(f"   {label(r)}  n={r['n']} s={r['s']} L05={r['L05']} L0125={r['L0125']}")
print("\ntolerance:", json.dumps(tolerance))
print("rows with n=0:", sum(1 for r in out_rows if r["n"] == 0))

# ---------------------------------------------------------------- diagnostics (counts only)
adequate_pop = [e for e in events if labelled(e) and e.get("luz") == "adequate"]
print("\nreadings present in the adequate labelled set (of", len(adequate_pop), "):")
for key in FIELDS:
    print(f"  {key}: present {sum(1 for e in adequate_pop if reading(e, key) is not None)}")
print("single-condition rows (n, s) in the adequate labelled set:")
rnd = rounder(PRIMARY)
for key, grid in (("lateral", LATERAL), ("heading", HEADING), ("distance", DISTANCE)):
    for thr in grid[1:]:
        s, n = count(adequate_pop, {key: thr}, rnd)
        print(f"  {key} {thr}: n={n} s={s}")
print("pairs present together (lateral & heading & distance):",
      sum(1 for e in adequate_pop if all(reading(e, k) is not None
                                         for k in ("lateral", "heading", "distance"))))
