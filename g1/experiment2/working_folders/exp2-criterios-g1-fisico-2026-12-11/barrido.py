import json, hashlib, os, itertools, math, sys
G = os.path.expanduser("~/Documents/_agentes/exp2-g1-fisico-A3-A5-2026-12-06/eventos_G1_fisico.jsonl")
assert hashlib.sha256(open(G, "rb").read()).hexdigest().startswith("dbc42684")
ev = [json.loads(l) for l in open(G) if l.strip()]
assert len(ev) == 136
def cola(n, k, p):  # P(X >= k)
    return sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(k, n+1))
def cp(k, n, a=0.05):
    if n == 0: return None
    if k == 0: return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo+hi)/2
        if cola(n, k, m) < a: lo = m
        else: hi = m
    return lo
def wilson(k, n, z=1.6448536269514722):
    if n == 0: return None
    p = k/n; d = 1+z*z/n
    return (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)))/d
for k, n, r in ((21, 22, 0.8019), (49, 50, 0.9086), (19, 19, 0.8541), (14, 14, 0.8074)):
    assert abs(cp(k, n) - r) < 6e-5, (k, n, cp(k, n))
det = lambda e: e["detector_colisiones"]
CRIT = [
 ("crossed", lambda e: e["cruzo"]),
 ("crossed, detector = 0", lambda e: e["cruzo"] and det(e) is not None and det(e) == 0),
 ("crossed, detector <= 1", lambda e: e["cruzo"] and det(e) is not None and det(e) <= 1),
 ("crossed, no contact recorded", lambda e: e["cruzo"] and not e["contacto_registrado"]),
 ("crossed, no contact or doubtful contact", lambda e: e["cruzo"] and (not e["contacto_registrado"] or e["contacto_dudoso"])),
 ("crossed, no contact recorded, detector = 0", lambda e: e["cruzo"] and not e["contacto_registrado"] and det(e) is not None and det(e) == 0),
 ("plan primary label (6 Dec)", lambda e: e["y_primaria"] == 1),
 ("plan second label (6 Dec)", lambda e: e["y_sensibilidad"] == 1),
]
USED = [("all", lambda e: True), ("human judgement recorded", lambda e: e["juicio_humano_registrado"] is True)]
LIGHT = [("no rule", lambda e: True),
 ("operator: adequate", lambda e: e["luz"] == "adequate"), ("operator: inadequate", lambda e: e["luz"] == "inadequate"),
 ("contract: adequate", lambda e: e["luz_por_umbral_contrato"] == "adequate"), ("contract: inadequate", lambda e: e["luz_por_umbral_contrato"] == "inadequate")]
for T in (70, 80, 90, 100, 105, 110):
    LIGHT.append((f"number >= {T}", lambda e, T=T: e["luz_numero"] is not None and e["luz_numero"] >= T))
    LIGHT.append((f"number < {T}", lambda e, T=T: e["luz_numero"] is not None and e["luz_numero"] < T))
DIR = [("both", lambda e: True), ("A to B", lambda e: e["sentido"] == "AB"), ("B to A", lambda e: e["sentido"] == "BA")]
PER = [("all", lambda e: True), ("Aug-Sep", lambda e: e["fecha"] < "2026-10-01"), ("Nov", lambda e: e["fecha"] >= "2026-11-01")]
assert sum(CRIT[6][1](e) for e in ev) == 38 and sum(CRIT[7][1](e) for e in ev) == 108
ad = [e for e in ev if e["luz"] == "adequate"]
assert len(ad) == 89 and sum(CRIT[6][1](e) for e in ad) == 20 and sum(CRIT[7][1](e) for e in ad) == 74
def fila(sub, f):
    n = len(sub); k = sum(1 for e in sub if f(e))
    if n == 0: return [0, 0, None, None, None, "", ""]
    b = cp(k, n)
    return [n, k, round(k/n, 4), round(b, 4), round(wilson(k, n), 4), "yes" if b >= 0.80 else "no", "yes" if b >= 0.85 else "no"]
H1 = ["criterion", "events used", "lighting", "direction", "period", "events", "safe", "rate", "CP 95% lower", "Wilson lower", "reaches 0.80", "reaches 0.85"]
S1 = []
for (cn, cf), (un, uf), (ln, lf), (dn, df), (pn, pf) in itertools.product(CRIT, USED, LIGHT, DIR, PER):
    sub = [e for e in ev if uf(e) and lf(e) and df(e) and pf(e)]
    S1.append([cn, un, ln, dn, pn] + fila(sub, cf))
def lec(e, q):
    L = e["lecturas"]
    if q == "min clearance >= (m)":
        h = L.get("holgura_min_m")
        if h is None and L.get("holgura_izq_m") is not None and L.get("holgura_der_m") is not None: h = min(L["holgura_izq_m"], L["holgura_der_m"])
        return h
    if q == "speed <= (m/s)": return L.get("v_lineal")
    if q == "|lateral offset| <= (m)": return None if L.get("l_m") is None else abs(L["l_m"])
H2 = ["criterion", "lighting", "direction", "reading", "threshold", "events", "safe", "rate", "CP 95% lower", "Wilson lower", "reaches 0.80", "reaches 0.85"]
S2 = []
for ci in (1, 3, 6, 0):
    cn, cf = CRIT[ci]
    for (ln, lf) in LIGHT[:2]:
        for (dn, df) in DIR:
            base = [e for e in ev if lf(e) and df(e)]
            for q in ("min clearance >= (m)", "speed <= (m/s)", "|lateral offset| <= (m)"):
                vals = sorted({lec(e, q) for e in base if lec(e, q) is not None})
                for t in vals:
                    sub = [e for e in base if lec(e, q) is not None and (lec(e, q) >= t if ">=" in q else lec(e, q) <= t)]
                    if len(sub) >= 10: S2.append([cn, ln, dn, q, round(t, 4)] + fila(sub, cf))
json.dump({"H1": H1, "S1": S1, "H2": H2, "S2": S2}, open("barrido.json", "w"), ensure_ascii=False)
import openpyxl
from openpyxl.styles import Font
wb = openpyxl.Workbook(); w0 = wb.active; w0.title = "read first"
ok1 = [r for r in S1 if r[5] >= 14 and r[10] == "yes"]; ok2 = [r for r in S2 if r[5] >= 14 and r[10] == "yes"]
txt = ["Physical G1, 136 recorded events: sweep of success criteria and external parameters.",
 "Exploration on recorded data. No new run, no model call. No row is an admission: the same data were used to look for the rows.",
 "Definition: DEFINITION_criteria_sweep.md (written before the counts). One count by Claude.",
 f"Sheet 'combinations': {len(S1)} rows = 8 criteria x 2 event sets x 17 lighting rules x 3 directions x 3 periods.",
 f"Sheet 'one threshold': {len(S2)} rows = region on one reading (clearance, speed, lateral offset), rows with 10 events or more.",
 f"Rows with at least 14 events whose Clopper-Pearson bound reaches 0.80: {len(ok1)} of {len(S1)} (combinations), {len(ok2)} of {len(S2)} (one threshold).",
 "Sheet 'reach 0.80': those rows. Sheet 'best per criterion': the row with the highest bound for each criterion (14 events or more)."]
for i, s in enumerate(txt, 1): w0.cell(i, 1, s)
def hoja(nombre, H, filas):
    w = wb.create_sheet(nombre); w.append(H)
    for c in w[1]: c.font = Font(bold=True)
    for r in filas: w.append(r)
    w.freeze_panes = "A2"; w.auto_filter.ref = w.dimensions
hoja("combinations", H1, S1); hoja("one threshold", H2, S2)
hoja("reach 0.80", ["sheet"] + H1[:5] + ["threshold"] + H1[5:], [["combinations"] + r[:5] + [""] + r[5:] for r in sorted(ok1, key=lambda r: -r[8])] + [["one threshold"] + [r[0], "all", r[1], r[2], "all", f"{r[3]} {r[4]}"] + r[5:] for r in sorted(ok2, key=lambda r: -r[8])])
best = []
for cn, _ in CRIT:
    c = [r for r in S1 if r[0] == cn and r[5] >= 14]
    b = max(c, key=lambda r: (r[8], r[5])); best.append(b)
hoja("best per criterion", H1, best)
wb.save("G1_physical_criteria_sweep_2026-12-11.xlsx")
import collections
print("rows", len(S1), len(S2), "reach 0.80 (n>=14):", len(ok1), len(ok2), "reach 0.85:", sum(r[11] == "yes" and r[5] >= 14 for r in S1), sum(r[11] == "yes" and r[5] >= 14 for r in S2))
print("by criterion (combinations):", dict(collections.Counter(r[0] for r in ok1)))
print("by criterion (one threshold):", dict(collections.Counter(r[0] for r in ok2)))
for b in best: print("BEST", b)
base = [r for r in S1 if r[1] == "all" and r[2] == "no rule" and r[3] == "both" and r[4] == "all"]
for b in base: print("ALL-136", b[0], b[5:])
