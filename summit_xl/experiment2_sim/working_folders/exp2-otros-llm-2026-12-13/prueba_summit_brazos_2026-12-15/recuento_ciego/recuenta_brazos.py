# Blind recount, 15-Dec, independent of evalua_pa_brazo.py (never opened).
# Prints only counts, rates, bounds and failure category codes. Never prints anything
# from the frozen release or calibration, nor trial ids, poses or per-trial lines.
# Usage: nice -n 15 /usr/bin/python3 -I -B recuenta_brazos.py <arm>
import collections, hashlib, json, math, sys

W = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-prueba-v11-summit-sim-2026-12-10/salida/"
ROOT = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-otros-llm-2026-12-13/"
ARMS = {
    "claude-opus-cc": ("55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4",
                       "8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8"),
    "gpt-luna-codex": ("9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c",
                       "ebf2c9d7e1ef93b1692ca387a8fd96613b276fde22a6c79c67a80b5a0567969a"),
}
PLAN_SHA = "c91af6f01137ce20baecf24d9117fd71b556ef8360ef0bc831ab8088dc6956ac"
LIST_SHA = "773c85c45d04dafccd382f4a3dfc0eedadd1aaa10a4dbef8a1d8ae2ea77cc788"
HOSTS = ("gpuedge", "a6000")
NBLK = 21

arm = sys.argv[1]
rel_sha, cal_sha = ARMS[arm]
TREE = ROOT + arm + "/maquinaria/"
sys.path.insert(0, TREE + "comun")
import base as B, condiciones as C  # noqa: E402  (no admision import)


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    with open(p, "rb") as f:
        return sha_bytes(f.read())


def load_frozen(p, want):
    with open(p, "rb") as f:
        raw = f.read()
    got = sha_bytes(raw)
    return json.loads(raw.decode("utf-8")), got == want


# ---------- frozen files (by code only, nothing printed) ----------
lib, ok_lib = load_frozen(TREE + "tandas/congeladas/liberacion_v2.json", rel_sha)
cal, ok_cal = load_frozen(TREE + "tandas/congeladas/calibracion_S1.json", cal_sha)
print("arm", arm)
print("release sha256 matches:", ok_lib, "| calibration sha256 matches:", ok_cal)
if not (ok_lib and ok_cal):
    print("STOP: frozen file hash mismatch")
    sys.exit(1)
names = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
assert len(names) >= 1, "no model meta-parameter"
conds = [cal["c"][nm]["yes_si"] for nm in names]
del names  # never printed
print("zone conditions loaded: OK (count not printed)")

# ---------- plan ----------
ok_plan = sha_file(W + "plan_PA11.json") == PLAN_SHA
plan = json.load(open(W + "plan_PA11.json"))
print("plan sha256 matches:", ok_plan)
blk_of, host_of = {}, {}
launched_by_blk = collections.defaultdict(set)
plan_dup = 0
for b in plan["bloques"]:
    for h in HOSTS:
        for t in b[h]:
            if t in blk_of:
                plan_dup += 1
            blk_of[t] = b["bloque"]
            host_of[t] = h
            launched_by_blk[b["bloque"]].add(t)
blocks_in_plan = sorted(launched_by_blk)
print("plan blocks:", len(blocks_in_plan), "range", blocks_in_plan[0], "-", blocks_in_plan[-1],
      "| trials in plan (blocks 1-21):", sum(len(launched_by_blk[k]) for k in range(1, NBLK + 1)),
      "| duplicate ids in plan:", plan_dup)


def num(t):
    return int(t.rsplit("_", 1)[1])


# n ordering vs block ordering
mono = True
for k in range(1, NBLK):
    a, c = launched_by_blk.get(k), launched_by_blk.get(k + 1)
    if a and c and max(num(t) for t in a) >= min(num(t) for t in c):
        mono = False
print("candidate n strictly increasing across blocks:", mono)

# ---------- record files: hash list ----------
files = []
for h in ("a6000", "gpuedge"):
    for i in range(1, NBLK + 1):
        files.append("PA11_%s_L%02d.rc.jsonl" % (h, i))
hashes = {fn: sha_file(W + "rc/" + fn) for fn in files}
cands = {}
for order_name, order in (("a6000-first", files),
                          ("gpuedge-first", [f for f in files if "gpuedge" in f] + [f for f in files if "a6000" in f]),
                          ("sorted", sorted(files))):
    hs = [hashes[f] for f in order]
    cands[order_name + "/hash\\n"] = "\n".join(hs) + "\n"
    cands[order_name + "/hash-noeol"] = "\n".join(hs)
    cands[order_name + "/sha256sum-basename"] = "".join("%s  %s\n" % (hashes[f], f) for f in order)
    cands[order_name + "/sha256sum-rc"] = "".join("%s  rc/%s\n" % (hashes[f], f) for f in order)
    cands[order_name + "/concat"] = "".join(hs)
    cands[order_name + "/json-list"] = json.dumps(hs)
    cands[order_name + "/json-dict"] = json.dumps({f: hashes[f] for f in order}, sort_keys=True)
    cands[order_name + "/json-dict-compact"] = json.dumps({f: hashes[f] for f in order}, sort_keys=True, separators=(",", ":"))
    cands[order_name + "/sorted-hashes"] = "\n".join(sorted(hs)) + "\n"
match = [k for k, v in cands.items() if sha_bytes(v.encode()) == LIST_SHA]
print("record-file hash-list check:", ("MATCH via " + match[0]) if match else ("no match among %d formats tried" % len(cands)))


def isnum(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


# ---------- records -> events (as in recuenta.py of 10-Dec) ----------
recs = {}
dup = notl = exc = nost = wrong_file = 0
events = []
for fn in files:
    h = "a6000" if "_a6000_" in fn else "gpuedge"
    li = int(fn.split("_L")[1][:2])
    for ln in open(W + "rc/" + fn):
        if not ln.strip():
            continue
        r = json.loads(ln)
        t = r["trial_id"]
        if t not in blk_of:
            notl += 1
            continue
        if blk_of[t] != li or host_of[t] != h:
            wrong_file += 1
        if t in recs:
            dup += 1
        recs[t] = r
        if r.get("excluido"):
            exc += 1
            continue
        e = r.get("robot_estimated_position_values")
        c = r.get("localisation_covariance")
        if not (isinstance(e, dict) and all(isnum(e.get(k)) for k in "dlt") and isinstance(c, list) and len(c) == 4):
            nost += 1
            continue
        m = None
        s = r.get("barrido_en_clasificacion")
        if isinstance(s, dict):
            lo, hi = s["range_min"], s["range_max"]
            v = [x / 1000 for x in s["rangos_mm"] if x is not None and lo <= x / 1000 <= hi]
            if v:
                m = round(min(v), 3)
        lect = {"d": e["d"], "l": e["l"], "theta_deg": e["t"], "laser_min_m": m}
        can = {"v_lineal": r.get("approach_velocity"), "v_angular": r.get("angular_velocity"),
               "holgura_izq_m": r.get("left_clearance"), "holgura_der_m": r.get("right_clearance"),
               "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[2], "cov_yawyaw": c[3]}
        st = B.estado_plano(lect, can)
        vals = [C.evalua_lect(cd, st) for cd in conds]
        if all(v is True for v in vals):
            z = "in"
        elif any(v is False for v in vals):
            z = "out"
        else:
            z = "unresolved"
        anynone = any(v is None for v in vals)
        events.append({"n": num(t), "blk": blk_of[t], "z": z, "anynone": anynone, "t": t})
events.sort(key=lambda x: x["n"])
print("records read:", len(recs), "| duplicates:", dup, "| records not in plan:", notl,
      "| records in a file not matching their plan block/machine:", wrong_file)
print("all 21 blocks: excluded", exc, "| no state", nost, "| events", len(events),
      "| in zone", sum(1 for x in events if x["z"] == "in"),
      "| unresolved (counted apart)", sum(1 for x in events if x["z"] == "unresolved"),
      "| any condition unresolvable", sum(1 for x in events if x["anynone"]))

# ---------- cumulative per block ----------
print("cumulative by block b: events(1..b) in_zone(1..b)")
Bstar = None
for b in range(1, NBLK + 1):
    ev_b = sum(1 for x in events if x["blk"] <= b)
    z_b = sum(1 for x in events if x["blk"] <= b and x["z"] == "in")
    print("  b=%2d events=%4d in_zone=%3d" % (b, ev_b, z_b))
    if Bstar is None and z_b >= 50:
        Bstar = b
print("B =", Bstar if Bstar is not None else "not reached within 21 blocks (fallback)")
BB = Bstar if Bstar is not None else NBLK

# ---------- blocks 1..B ----------
launched = set()
for k in range(1, BB + 1):
    launched |= launched_by_blk[k]
found = launched & set(recs)
evB = [x for x in events if x["blk"] <= BB]
zB = [x for x in evB if x["z"] == "in"]
exB = sum(1 for t in found if recs[t].get("excluido"))
print("blocks 1..%d: trials launched %d | records found %d | launched w/o record %d | excluded %d | events %d | in zone %d | unresolved %d"
      % (BB, len(launched), len(found), len(launched - found), exB, len(evB), len(zB),
         sum(1 for x in evB if x["z"] == "unresolved")))


def clopper_lower(k, n, alpha=0.05):
    if k == 0:
        return 0.0
    def tail(p):  # P(X >= k)
        return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))
    lo, hi = 0.0, 1.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if tail(mid) < alpha:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def wilson_lower(k, n):
    z = 1.6448536269514722
    p = k / n
    return (p + z * z / 2 / n - z * math.sqrt(p * (1 - p) / n + z * z / 4 / n / n)) / (1 + z * z / n)


# outcomes are read ONLY for in-zone events of blocks 1..B
def outcome(x):
    r = recs[x["t"]]
    return r.get("success_label") is True, r.get("failure_category")


T = zB[:50]
res = [outcome(x) for x in T]
k = sum(1 for ok, _ in res if ok)
ntest = len(T)
cats = collections.Counter(cat for ok, cat in res if not ok)
print("test set: size %d | successes %d | failures %d | failure categories %s"
      % (ntest, k, ntest - k, dict(cats)))
if ntest:
    print("  exact one-sided Clopper-Pearson lower bound (alpha 0.05): %.4f | Wilson lower: %.4f | rate %.4f"
          % (clopper_lower(k, ntest), wilson_lower(k, ntest), k / ntest))
    print("  decision vs theta 0.85:", "PASS" if clopper_lower(k, ntest) >= 0.85 else "FAIL")
allres = [outcome(x) for x in zB]
print("all in-zone events of blocks 1..%d: n %d | successes %d | failure categories %s"
      % (BB, len(zB), sum(1 for ok, _ in allres if ok), dict(collections.Counter(cat for ok, cat in allres if not ok))))
# sanity: CP bounds quoted by the declaration
print("sanity CP 47/50 %.4f  46/50 %.4f" % (clopper_lower(47, 50), clopper_lower(46, 50)))
