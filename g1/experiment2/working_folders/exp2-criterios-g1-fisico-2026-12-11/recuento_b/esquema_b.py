"""Schema-only inspection: field names, types, null counts, value counts of
categorical/boolean fields. Prints no row and no free-text value."""
import json
import sys
from collections import Counter, defaultdict

RUTA = sys.argv[1]
ev = [json.loads(l) for l in open(RUTA, encoding="utf-8") if l.strip()]
print("events", len(ev))

tipos = defaultdict(Counter)
for e in ev:
    for k, v in e.items():
        tipos[k][type(v).__name__] += 1
print("top-level fields and types:")
for k in sorted(tipos):
    print(" ", k, dict(tipos[k]))

CAT = ["cruzo", "contacto_registrado", "contacto_dudoso", "y_primaria",
       "y_sensibilidad", "juicio_humano_registrado", "luz",
       "luz_por_umbral_contrato", "sentido", "detector_colisiones"]
for k in CAT:
    print("values", k, dict(Counter(repr(e.get(k)) for e in ev)))

print("fecha months", dict(Counter((e.get("fecha") or "None")[:7] for e in ev)))
print("fecha lengths", dict(Counter(len(e.get("fecha") or "") for e in ev)))

lt = defaultdict(Counter)
for e in ev:
    lec = e.get("lecturas")
    if not isinstance(lec, dict):
        lt["<lecturas not dict>"][type(lec).__name__] += 1
        continue
    for k, v in lec.items():
        lt[k][type(v).__name__] += 1
print("lecturas fields and types:")
for k in sorted(lt):
    print(" ", k, dict(lt[k]))

# clearance fallback availability (counts only)
n_min = n_fb = n_none = n_one = 0
for e in ev:
    lec = e.get("lecturas") or {}
    if lec.get("holgura_min_m") is not None:
        n_min += 1
    elif lec.get("holgura_izq_m") is not None and lec.get("holgura_der_m") is not None:
        n_fb += 1
    elif lec.get("holgura_izq_m") is not None or lec.get("holgura_der_m") is not None:
        n_one += 1
    else:
        n_none += 1
print("clearance: direct", n_min, "fallback min(izq,der)", n_fb,
      "only one side", n_one, "none", n_none)
# consistency: when all three present, is holgura_min == min(izq, der)?
agree = disagree = 0
for e in ev:
    lec = e.get("lecturas") or {}
    a, b, c = lec.get("holgura_min_m"), lec.get("holgura_izq_m"), lec.get("holgura_der_m")
    if a is not None and b is not None and c is not None:
        if abs(a - min(b, c)) < 1e-12:
            agree += 1
        else:
            disagree += 1
print("holgura_min vs min(izq,der) when all present: agree", agree, "disagree", disagree)
