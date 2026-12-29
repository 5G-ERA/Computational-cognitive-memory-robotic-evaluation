import json, hashlib, os, itertools, math, collections
F = os.path.expanduser("~/Documents/_agentes/exp2-g1-fase11-calibracion-2026-12-01/fuentes/registros_D2-A.rc.jsonl")
assert hashlib.sha256(open(F, "rb").read()).hexdigest().startswith("3929d1405d58")
def cola(n, k, p): return sum(math.comb(n, i) * p**i * (1-p)**(n-i) for i in range(k, n+1))
def cp(k, n, a=0.05):
    if k == 0: return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo+hi)/2
        if cola(n, k, m) < a: lo = m
        else: hi = m
    return lo
def wilson(k, n, z=1.6448536269514722):
    p = k/n; d = 1+z*z/n
    return max(0.0, (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)))/d)
for k, n, r in ((21, 22, 0.8019), (49, 50, 0.9086), (19, 19, 0.8541), (14, 14, 0.8074)): assert abs(cp(k, n) - r) < 6e-5
R = [json.loads(l) for l in open(F) if l.strip()]
assert len(R) == 318 and all(r["particion"] == "D2-A" and r["excluido"] is False for r in R)
T = 1e-9
s2 = lambda r: r["success_label_sin_holgura"] is True
CRIT = [("1 safe success as recorded", lambda r: r["success_label"] is True),
        ("2 success without the clearance condition", s2),
        ("3 reaches the goal", lambda r: r["llega_B"] is True),
        ("4 footprint passed the door", lambda r: r["huella_pasada"] is True),
        ("5 navigation reports success", lambda r: r["estado"] == "SUCCEEDED"),
        ("6 crit. 2 and clearance at crossing >= 5 mm", lambda r: s2(r) and r["holgura_cruce"] >= 0.005 - T),
        ("7 crit. 2 and clearance at crossing >= 10 mm", lambda r: s2(r) and r["holgura_cruce"] >= 0.010 - T),
        ("8 crit. 2 and clearance at crossing >= 20 mm", lambda r: s2(r) and r["holgura_cruce"] >= 0.020 - T),
        ("9 crit. 2 and clearance at crossing >= 30 mm", lambda r: s2(r) and r["holgura_cruce"] >= 0.030 - T),
        ("10 crit. 2 and smallest clearance of the run >= 10 mm", lambda r: s2(r) and r["minimum_clearance"] >= 0.010 - T),
        ("11 crit. 1 and crossing time <= 9 s", lambda r: r["success_label"] is True and r["crossing_time"] is not None and r["crossing_time"] <= 9.0 + T)]
tot = [sum(f(r) for r in R) for _, f in CRIT]; assert tot[:5] == [176, 180, 180, 181, 181], tot
EV = [{"d": r["robot_estimated_position_values"]["d"], "l": r["robot_estimated_position_values"]["l"], "t": abs(r["robot_estimated_position_values"]["t"]), "y": [bool(f(r)) for _, f in CRIT]} for r in R]
SIDE = [("both", lambda e: True), ("lateral >= 0", lambda e: e["l"] >= -T), ("lateral <= 0", lambda e: e["l"] <= T)]
LX = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.16, None]; TX = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, None]; DX = [None, 0.55, 0.60, 0.65, 0.70, 0.72, 0.74, 0.76, 0.78, 0.79]
H = ["criterion", "side", "|lateral| <= (m)", "|heading| <= (deg)", "distance >= (m)", "events", "successes", "rate", "CP 95% lower", "Wilson lower", "reaches 0.80", "reaches 0.85", "reaches 0.90", "reaches 0.95"]
ROWS = []
for (sn, sf), lx, tx, dx in itertools.product(SIDE, LX, TX, DX):
    sub = [e for e in EV if sf(e) and (lx is None or abs(e["l"]) <= lx + T) and (tx is None or e["t"] <= tx + T) and (dx is None or e["d"] >= dx - T)]
    n = len(sub); lab = [sn] + ["any" if v is None else v for v in (lx, tx, dx)]
    for j, (cn, _) in enumerate(CRIT):
        k = sum(e["y"][j] for e in sub)
        if n == 0: ROWS.append([cn] + lab + [0, 0, None, None, None, "", "", "", ""]); continue
        b = cp(k, n)
        ROWS.append([cn] + lab + [n, k, round(k/n, 4), round(b, 4), round(wilson(k, n), 4)] + ["yes" if b >= t else "no" for t in (0.80, 0.85, 0.90, 0.95)])
r0 = [r for r in ROWS if r[:5] == [CRIT[0][0], "both", "any", "any", "any"]][0]; assert r0[5] == 318 and r0[6] == 176
json.dump({"H": H, "ROWS": ROWS, "totals": dict(zip([c for c, _ in CRIT], tot))}, open("barrido_summit_etiquetado.json", "w"), ensure_ascii=False)
BEST = []
for cn, _ in CRIT:
    for j, th in enumerate((0.80, 0.85, 0.90, 0.95)):
        c = [r for r in ROWS if r[0] == cn and r[5] > 0 and r[10+j] == "yes"]
        BEST.append([cn, th] + (max(c, key=lambda r: (r[5], r[8]))[1:10] if c else ["none reaches it"] + [""]*8))
CATS = sorted({r["failure_category"] for r in R if r["failure_category"] is not None})
XT = [["safe (no code)" if c is None else c, sum(1 for r in g), sum(r["estado"] == "SUCCEEDED" for r in g), sum(r["llega_B"] is True for r in g), sum(r["huella_pasada"] is True for r in g), sum(r["holgura_cruce"] < 0.010 - T for r in g), sum(s2(r) for r in g)]
      for c in [None] + CATS for g in [[r for r in R if r["failure_category"] == c]]]
import openpyxl
from openpyxl.styles import Font
wb = openpyxl.Workbook(); w0 = wb.active; w0.title = "read first"
for i, t in enumerate(["Summit simulation, the 318 fitting crossings: 11 success criteria x 3,630 regions.",
 "Exploration on recorded data. No new run, no model call. The frozen release is not loaded; the test of 50 and the sealed events are not touched.",
 "No row is an admission: the same data were used to look for the rows. Definition: DEFINITION_summit_sim_labelling_sweep.md (written before the counts).",
 "Readings are compared as recorded, with no rounding (the first Summit sweep rounded to 3 decimals, so its counts can differ by one or two events).",
 "Sheets: 'criteria, all events' · 'largest region per criterion' · 'failure codes' (descriptive, codes not interpreted) · 'all rows'."], 1): w0.cell(i, 1, t)
def hoja(nombre, Hh, filas):
    w = wb.create_sheet(nombre); w.append(Hh)
    for c in w[1]: c.font = Font(bold=True)
    for r in filas: w.append(r)
    w.freeze_panes = "A2"; w.auto_filter.ref = w.dimensions
hoja("criteria, all events", H, [r for r in ROWS if r[1:5] == ["both", "any", "any", "any"]])
hoja("largest region per criterion", ["criterion", "theta"] + H[1:10], BEST)
hoja("failure codes", ["failure code", "events", "navigation reports success", "reaches the goal", "footprint passed the door", "clearance at crossing < 10 mm", "success without clearance condition"], XT)
hoja("all rows", H, ROWS)
wb.save("Summit_simulation_labelling_sweep_2026-12-11.xlsx")
print("rows", len(ROWS), "empty", sum(r[5] == 0 for r in ROWS))
for r in ROWS:
    if r[1:5] == ["both", "any", "any", "any"]: print("ALL ", r[0], f"{r[6]}/{r[5]}", r[8])
for cn, _ in CRIT:
    for s, lx, tx, dx in (("lateral >= 0", "any", "any", "any"), ("lateral >= 0", "any", "any", 0.79), ("lateral >= 0", 0.12, "any", 0.79), ("both", 0.05, 5, "any")):
        r = [x for x in ROWS if x[:5] == [cn, s, lx, tx, dx]][0]; print("  ", cn[:28].ljust(28), s, lx, tx, dx, "|", f"{r[6]}/{r[5]}", r[8])
for b in BEST: print("BEST", b[0][:30].ljust(30), b[1], b[2:9])
print("reach 0.80/0.85/0.90/0.95 by criterion:"); 
for cn, _ in CRIT: print("  ", cn[:40].ljust(40), [sum(r[0] == cn and r[5] > 0 and r[10+j] == "yes" for r in ROWS) for j in range(4)])
print("XT", XT)
