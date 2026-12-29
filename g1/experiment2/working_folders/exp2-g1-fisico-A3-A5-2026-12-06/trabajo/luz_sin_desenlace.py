"""Lista los runs REALES del dataset local con SOLO lo que dice de la luz y del tipo de run.
No imprime result, collisions, eventos de cruce ni nada de desenlace (para fijar el mapeo de luz a ciegas).
No imprime campos de gobierno/politica (I7)."""
import json, glob, os, sys, re
raiz = sys.argv[1]
filas = []
for p in sorted(glob.glob(os.path.join(raiz, "2026*.json"))):
    b = os.path.basename(p)
    if b.endswith("_end.json") or not re.match(r"^\d{8}_\d{6}_", b):
        continue
    try:
        d = json.load(open(p))
    except Exception as e:
        filas.append((b, "ILEGIBLE", "", "", "", ""))
        continue
    if not isinstance(d, dict) or d.get("schema") != "g1_goto_run/v1":
        continue
    if d.get("sim_id") not in (None, "") or d.get("env") == "sim":
        continue
    env = d.get("env_g1") or {}
    arm = d.get("arm") or env.get("G1_ARM") or ""
    setup = env.get("G1_SETUP", "")
    s0 = (d.get("samples") or [{}])
    claves = set()
    for s in s0[:50]:
        claves.update(k for k in s.keys() if re.search(r"illum|luma|lux|bright|light|luz", k, re.I))
    top = [k for k in d.keys() if re.search(r"illum|luma|lux|bright|light|luz", k, re.I)]
    filas.append((b, d.get("label", ""), d.get("mode", ""), arm, setup, ",".join(sorted(claves)) + ("|" + ",".join(top) if top else "")))
for f in filas:
    print("\t".join(str(x) for x in f))
print("TOTAL reales:", len(filas))
