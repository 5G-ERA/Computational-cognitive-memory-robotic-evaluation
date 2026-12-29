import json, hashlib, os, itertools, math, collections
R3 = os.path.expanduser("~/Documents/_agentes/exp2-g1-ronda3-2026-12-03")
AN = os.path.join(R3, "resultados_prueba_S3_20261208/analisis")
RES = os.path.join(AN, "salidas_ronda3/ensayos.jsonl"); CL = os.path.join(AN, "clasificacion_r3.jsonl"); S3 = os.path.join(R3, "eventos/eventos_S3.jsonl")
sha = lambda p: hashlib.sha256(open(p, "rb").read()).hexdigest()
assert sha(RES).startswith("a84e73c6") and sha(S3).startswith("42788c6d")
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
for k, n, r in ((21, 22, 0.8019), (49, 50, 0.9086), (19, 19, 0.8541), (14, 14, 0.8074)):
    assert abs(cp(k, n) - r) < 6e-5
cl = {}
for l in open(CL, encoding="utf-8"):
    x = json.loads(l)
    if "clase" in x: cl[(x["condicion"], x["politica"])] = x
F = [json.loads(l) for l in open(RES, encoding="utf-8") if l.strip()]
assert len(F) == 72
EV = []
for f in F:
    dec = f["episodio"]["decisiones"]
    if dec[-1]["accion"] != "Cross": continue
    e = dec[-1]["estado"]; c = cl[(f["condicion"]["id"], f["politica"])]
    EV.append({"src": "test", "pol": f["politica"], "prep": any(d["accion"] == "Target" for d in dec),
               "d": round(e["est_d"], 3), "l": round(abs(e["est_l"]), 3), "th": round(abs(e["est_theta"]), 1),
               "safe": c["clase"] == "éxito seguro", "dist": c.get("dmin_toda_m")})
n = collections.Counter(e["pol"] for e in EV); s = collections.Counter(e["pol"] for e in EV if e["safe"])
assert len(EV) == 69 and (n["B1"], n["C2"], n["C3"]) == (24, 23, 22) and (s["B1"], s["C2"], s["C3"]) == (4, 17, 21)
pr = [e for e in EV if e["prep"] and e["pol"] in ("C2", "C3")]; assert len(pr) == 37 and sum(e["safe"] for e in pr) == 36
cal = [json.loads(l) for l in open(S3) if l.strip()]
for c in cal:
    L = c["lecturas"]
    EV.append({"src": "cal", "pol": "cal", "prep": False, "d": round(L["d"], 3), "l": round(abs(L["l"]), 3), "th": round(abs(L["theta_deg"]), 1),
               "safe": c["resultado"]["exito_seguro"] is True, "dist": None})
assert sum(e["src"] == "cal" for e in EV) == 20 and sum(e["safe"] for e in EV if e["src"] == "cal") == 8
SETS = [("C3 crossings", lambda e: e["pol"] == "C3"), ("C2 crossings", lambda e: e["pol"] == "C2"),
        ("C2 and C3 after a preparing step", lambda e: e["pol"] in ("C2", "C3") and e["prep"]),
        ("all crossings of the test", lambda e: e["src"] == "test"), ("calibration events", lambda e: e["src"] == "cal"),
        ("test and calibration", lambda e: True)]
CRIT = [("safe success", None, lambda e: e["safe"])]
for mm in (20, 30, 40):
    CRIT.append((f"safe success, distance >= {mm} mm", True, lambda e, mm=mm: e["safe"] and e["dist"] >= mm/1000 - 1e-12))
CRIT.append(("distance > 0 mm", True, lambda e: e["dist"] > 0))
LX = [0, 0.01, 0.02, 0.05, 0.08, 0.10, 0.12, 0.16, None]; TX = [0, 2, 5, 8, 12, 16, None]; DX = [None, 0.60, 0.70, 0.75, 0.77, 0.78, 0.79, 0.80]
H = ["event set", "criterion", "|lateral| <= (m)", "|heading| <= (deg)", "distance >= (m)", "events", "safe", "rate", "CP 95% lower", "Wilson lower", "reaches 0.80", "reaches 0.85", "reaches 0.90", "reaches 0.95"]
ROWS = []
for (sn, sf), (cn, needs, cf) in itertools.product(SETS, CRIT):
    base = [e for e in EV if sf(e) and (not needs or e["dist"] is not None)]
    for lx, tx, dx in itertools.product(LX, TX, DX):
        sub = [e for e in base if (lx is None or e["l"] <= lx + 1e-9) and (tx is None or e["th"] <= tx + 1e-9) and (dx is None or e["d"] >= dx - 1e-9)]
        nn = len(sub); k = sum(1 for e in sub if cf(e))
        lab = ["any" if v is None else v for v in (lx, tx, dx)]
        if nn == 0: ROWS.append([sn, cn] + lab + [0, 0, None, None, None, "", "", "", ""]); continue
        b = cp(k, nn)
        ROWS.append([sn, cn] + lab + [nn, k, round(k/nn, 4), round(b, 4), round(wilson(k, nn), 4)] + ["yes" if b >= t else "no" for t in (0.80, 0.85, 0.90, 0.95)])
json.dump({"H": H, "ROWS": ROWS}, open("barrido_g1sim.json", "w"), ensure_ascii=False)
ancho = lambda r: (r[5], 99 if r[2] == "any" else r[2], 99 if r[3] == "any" else r[3], -(0 if r[4] == "any" else r[4]))
BEST = []
for sn, _ in SETS:
    for j, th in enumerate((0.80, 0.85, 0.90, 0.95)):
        c = [r for r in ROWS if r[0] == sn and r[1] == "safe success" and r[5] > 0 and r[10+j] == "yes"]
        BEST.append([sn, th] + (max(c, key=ancho)[2:10] if c else ["none reaches it"] + [""]*7))
import openpyxl
from openpyxl.styles import Font
wb = openpyxl.Workbook(); w0 = wb.active; w0.title = "read first"
for i, t in enumerate(["G1 simulation, recorded crossings: sweep of region size, success criterion and event set.",
 "Exploration on recorded data. No new run, no model call. No row is an admission: the same data were used to look for the rows.",
 "Definition: DEFINITION_g1_sim_region_sweep.md (written before the counts).",
 f"Sheet 'regions': {len(ROWS)} rows = 6 event sets x 5 criteria x 504 regions (9 lateral x 7 heading x 8 distance).",
 "Sheet 'largest region per theta': under 'safe success', the region with the most events that reaches each theta, for each event set.",
 "Events: 69 crossings of the test of 8 Dec (B1 24, C2 23, C3 22) and the 20 calibration events."], 1): w0.cell(i, 1, t)
def hoja(nombre, Hh, filas):
    w = wb.create_sheet(nombre); w.append(Hh)
    for c in w[1]: c.font = Font(bold=True)
    for r in filas: w.append(r)
    w.freeze_panes = "A2"; w.auto_filter.ref = w.dimensions
hoja("largest region per theta", ["event set", "theta"] + H[2:10], BEST); hoja("regions", H, ROWS)
wb.save("G1_simulation_region_sweep_2026-12-11.xlsx")
print("rows", len(ROWS), "non-empty", sum(r[5] > 0 for r in ROWS))
for b in BEST: print("BEST", b)
def q(sn, lx, tx, dx, cn="safe success"):
    r = [x for x in ROWS if x[:5] == [sn, cn, lx, tx, dx]][0]; print(f"  {sn[:32]:32s}| l<={lx} th<={tx} d>={dx} | {r[6]}/{r[5]} cota {r[8]}")
for sn in ("C2 and C3 after a preparing step", "test and calibration"):
    for reg in (("any","any","any"),(0.16,16,0.60),(0.10,8,0.70),(0.08,5,0.75),(0.05,2,0.77),(0.05,0,0.78),(0,0,0.78),(0.05,0,0.79),(0,0,0.79),(0,0,0.80)): q(sn,*reg)
for cn in ("safe success, distance >= 20 mm","safe success, distance >= 30 mm","safe success, distance >= 40 mm"):
    q("C2 and C3 after a preparing step","any","any","any",cn); q("C2 and C3 after a preparing step",0,0,0.79,cn)
