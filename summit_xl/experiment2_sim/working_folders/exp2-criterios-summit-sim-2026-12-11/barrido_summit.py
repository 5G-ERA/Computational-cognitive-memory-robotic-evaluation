import json, hashlib, os, itertools, math, collections
S1 = os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03/eventos/eventos_S1.jsonl")
assert hashlib.sha256(open(S1, "rb").read()).hexdigest().startswith("fd5bdfd3")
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
EV = []
for l in open(S1):
    if not l.strip(): continue
    e = json.loads(l); L = e["lecturas"]; C = e["canales"]
    EV.append({"d": round(L["d"], 3), "l": round(L["l"], 3), "th": round(abs(L["theta_deg"]), 1),
               "c": round(min(C["holgura_izq_m"], C["holgura_der_m"]), 3), "safe": e["resultado"]["exito_seguro"] is True, "cat": e["resultado"]["categoria"]})
assert len(EV) == 318 and sum(e["safe"] for e in EV) == 176
assert dict(collections.Counter(e["cat"] for e in EV if not e["safe"])) == {2: 4, 3: 119, 5: 3, 6: 6, 8: 7, 9: 3}
SIDE = [("both", lambda e: True), ("lateral >= 0", lambda e: e["l"] >= 0), ("lateral <= 0", lambda e: e["l"] <= 0)]
LX = [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.08, 0.10, 0.12, 0.16, None]; TX = [1, 2, 3, 4, 5, 6, 8, 10, 12, 16, None]
DX = [None, 0.55, 0.60, 0.65, 0.70, 0.72, 0.74, 0.76, 0.78, 0.79]; CX = [None, 0.10, 0.15, 0.20]
CATS = (2, 3, 5, 6, 8, 9)
H = ["side", "|lateral| <= (m)", "|heading| <= (deg)", "distance >= (m)", "min clearance >= (m)", "events", "safe", "rate", "CP 95% lower", "Wilson lower",
     "reaches 0.80", "reaches 0.85", "reaches 0.90", "reaches 0.95"] + [f"failures cat {c}" for c in CATS]
ROWS = []
for (sn, sf), lx, tx, dx, cx in itertools.product(SIDE, LX, TX, DX, CX):
    sub = [e for e in EV if sf(e) and (lx is None or abs(e["l"]) <= lx + 1e-9) and (tx is None or e["th"] <= tx + 1e-9) and (dx is None or e["d"] >= dx - 1e-9) and (cx is None or e["c"] >= cx - 1e-9)]
    n = len(sub); k = sum(e["safe"] for e in sub); lab = [sn] + ["any" if v is None else v for v in (lx, tx, dx, cx)]
    fc = collections.Counter(e["cat"] for e in sub if not e["safe"])
    if n == 0: ROWS.append(lab + [0, 0, None, None, None, "", "", "", ""] + [0]*6); continue
    b = cp(k, n)
    ROWS.append(lab + [n, k, round(k/n, 4), round(b, 4), round(wilson(k, n), 4)] + ["yes" if b >= t else "no" for t in (0.80, 0.85, 0.90, 0.95)] + [fc.get(c, 0) for c in CATS])
r0 = [r for r in ROWS if r[:5] == ["both", "any", "any", "any", "any"]][0]; assert r0[5] == 318 and r0[6] == 176
json.dump({"H": H, "ROWS": ROWS}, open("barrido_summit.json", "w"), ensure_ascii=False)
BEST = []
for nombre, filtro in (("side both, no clearance condition", lambda r: r[0] == "both" and r[4] == "any"), ("all rows", lambda r: True)):
    for j, th in enumerate((0.80, 0.85, 0.90, 0.95)):
        c = [r for r in ROWS if filtro(r) and r[5] > 0 and r[10+j] == "yes"]
        BEST.append([nombre, th] + (max(c, key=lambda r: (r[5], r[8]))[:10] if c else ["none reaches it"] + [""]*9))
import openpyxl
from openpyxl.styles import Font
wb = openpyxl.Workbook(); w0 = wb.active; w0.title = "read first"
for i, t in enumerate(["Summit simulation, the 318 fitting events (176 safe, 142 failed): sweep of the size of the region the robot crosses from.",
 "Exploration on recorded data. No new run, no model call. The frozen release is not loaded; the test of 50 and the sealed events are not touched.",
 "No row is an admission: the same data were used to look for the rows. Definition: DEFINITION_summit_sim_region_sweep.md (written before the counts).",
 f"Sheet 'regions': {len(ROWS)} rows = 3 sides x 11 lateral x 11 heading x 10 distance x 4 clearance.",
 "Sheet 'largest region per theta': the region with the most events that reaches each theta.",
 "Labelling: one criterion (safe success as recorded). Failures inside each region are listed by category code, not interpreted."], 1): w0.cell(i, 1, t)
def hoja(nombre, Hh, filas):
    w = wb.create_sheet(nombre); w.append(Hh)
    for c in w[1]: c.font = Font(bold=True)
    for r in filas: w.append(r)
    w.freeze_panes = "A2"; w.auto_filter.ref = w.dimensions
hoja("largest region per theta", ["searched in", "theta"] + H[:10], BEST); hoja("regions", H, ROWS)
wb.save("Summit_simulation_region_sweep_2026-12-11.xlsx")
print("rows", len(ROWS), "non-empty", sum(r[5] > 0 for r in ROWS), "reach 0.80/0.85/0.90/0.95 (n>0):", [sum(r[5] > 0 and r[10+j] == "yes" for r in ROWS) for j in range(4)])
for b in BEST: print("BEST", b)
def q(lx, tx, dx):
    r = [x for x in ROWS if x[:5] == ["both", lx, tx, dx, "any"]][0]; print(f"  l<={lx} th<={tx} d>={dx} | {r[6]}/{r[5]} cota {r[8]} fallos por cat {r[14:]}")
for reg in (("any","any","any"),(0.16,16,"any"),(0.12,12,"any"),(0.10,10,"any"),(0.08,8,"any"),(0.06,6,"any"),(0.05,5,"any"),(0.04,4,"any"),(0.03,3,"any"),(0.02,2,"any"),(0.01,1,"any"),(0.05,5,0.70),(0.04,4,0.70),(0.03,3,0.74),(0.04,"any","any"),("any",4,"any")): q(*reg)
