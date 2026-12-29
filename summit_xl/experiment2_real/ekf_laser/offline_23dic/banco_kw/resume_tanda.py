#!/usr/bin/env python3
# resume_tanda.py · 23-dic-2026 · resume por celda las líneas FILA de una tanda del banco 2D (modelo; no mide el robot).
#   python3 resume_tanda.py tanda_sk1.log [tanda_sk2.log ...]
import re, sys, collections
d = collections.OrderedDict()
for p in sys.argv[1:]:
    for l in open(p, errors="replace"):
        if not l.startswith("FILA"): continue
        m = re.match(r"FILA (\S+) (\d) kit=\S+ rc=(\d+) t=(\d+)s", l)
        if not m: continue
        r = d.setdefault(m.group(1), dict(n=0, ok=0, t=0, pa=0, va=0, dl=0, ch=0, loc=[], ang=[], sa=0, ali=[], fin=[]))
        r["n"] += 1; r["t"] += int(m.group(4)); r["ok"] += "DECISION_NO_CRUZA" in l
        q = re.search(r"s · ([A-Z_]+)", l); r["fin"].append(q.group(1) if q else "?")
        r["pa"] += bool(re.search(r"paso: ABORTED", l)); r["va"] += bool(re.search(r"vano_antes: ABORTED", l))
        q = re.search(r"dados por llegados: (\d)", l); r["dl"] += int(q.group(1)) if q else 0
        r["ch"] += "choque True" in l
        q = re.search(r"loc ([0-9.]+) m (-?[0-9.]+)", l)
        if q: r["loc"].append(float(q.group(1))); r["ang"].append(abs(float(q.group(2))))
        q = re.search(r"sin_alinear (\d)", l); r["sa"] += int(q.group(1)) if q else 0
        q = re.search(r"error (-?[0-9.]+)", l)
        if q: r["ali"].append(q.group(1))
for c, r in d.items():
    L, A = r["loc"] or [float("nan")], r["ang"] or [float("nan")]
    otros = sorted(set(f for f in r["fin"] if f != "DECISION_NO_CRUZA"))
    print("%-13s llegan a la decisión %d/%d · %3.0f s de media · punto de paso abortado %d · parada abortada %d · dados por llegados %d · choques %d · "
          "error de AMCL al acabar %.3f m de media (máx %.3f) y %.1f° (máx %.1f) · sin alinear %d · alineación por la rama nueva %d%s%s" % (
          c, r["ok"], r["n"], r["t"] / r["n"], r["pa"], r["va"], r["dl"], r["ch"], sum(L) / len(L), max(L), sum(A) / len(A), max(A), r["sa"],
          len(r["ali"]), (" (" + " ".join(r["ali"]) + "°)") if r["ali"] else "", (" · otros finales: " + ", ".join(otros)) if otros else ""))
