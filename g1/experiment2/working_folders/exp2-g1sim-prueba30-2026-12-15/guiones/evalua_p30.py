#!/usr/bin/env python3
"""Evaluator of the fresh simulated-G1 test of 30 starts (declared 15 Dec 2026). Standard library only. No model text is read.

Reads ONLY: the official classification file (condicion, politica, clase, registro, registro_sha256), each crossing record
(kinds of its events and its result) and, from the trials file, per decision: accion, error (first 40 characters) and whether a
model call exists (a boolean). It never reads or prints the model's answers, reasons, targets or poses.

Rule (declared before the run):
  crossed      = the trial attempted a crossing (clase != "no cruza") and its crossing record has an event of kind
                 "door_crossed_geom" or result "reached"                              (the definition of 13 Dec)
  possible     = the baseline B1 crossed from the same start in this run
  For the policy under test (C3):
    success     = crossed
    failure     = attempted and did not cross; or did not cross and the start was possible
    not counted = did not attempt, and the start was not possible (B1 did not cross). Reported apart.
    If B1 has no scoring row for a start, a C3 trial that did not attempt counts as a failure.
  Rows of clase "sistema" (setup or transport faults under the frozen attribution rule) are excluded; a start with no scoring
  C3 row is "no data" and is reported.
  PASS when the exact one-sided Clopper-Pearson lower bound at level 0.05 on (successes, successes + failures) is >= 0.85.

    python3 -I -B evalua_p30.py CLASIFICACION.jsonl CARPETA_REGISTROS ENSAYOS.jsonl N_SALIDAS SALIDA.json|-
"""
import collections, hashlib, json, math, sys

THETA, NIVEL = 0.85, 0.05


def cola(n, k, p):
    return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k, n + 1))


def cota(k, n, a=NIVEL):
    if n == 0 or k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        m = (lo + hi) / 2
        if cola(n, k, m) < a:
            lo = m
        else:
            hi = m
    return lo


def sha(r):
    with open(r, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def main(a):
    cla, reg, ens, n_sal, salida = a[0], a[1].rstrip("/") + "/", a[2], int(a[3]), a[4]
    assert abs(cota(21, 22) - 0.8019) < 5e-5 and abs(cota(23, 23) - 0.8779) < 5e-5 and abs(cota(29, 30) - 0.8514) < 5e-5
    filas = [json.loads(l) for l in open(cla, encoding="utf-8") if l.strip()]
    filas = [f for f in filas if "politica" in f]
    sistema = sorted((f["condicion"], f["politica"]) for f in filas if f["clase"] == "sistema")
    punt = collections.defaultdict(list)
    for f in filas:
        if f["clase"] != "sistema":
            punt[(f["condicion"], f["politica"])].append(f)
    repetidas = sorted(k for k, v in punt.items() if len(v) > 1)
    assert not repetidas, ("more than one scoring row", repetidas)
    conds = sorted({f["condicion"] for f in filas})
    assert len(conds) == n_sal, (len(conds), n_sal)

    def cruzo(f):
        if f["clase"] == "no cruza":
            return False
        b = open(reg + f["registro"], "rb").read()
        assert hashlib.sha256(b).hexdigest() == f["registro_sha256"], ("record hash", f["condicion"], f["politica"])
        g = json.loads(b)
        return any(x.get("kind") == "door_crossed_geom" for x in (g.get("events") or [])) or g.get("result") == "reached"

    est = {}                                           # (cond, pol) -> "crossed" | "attempted, not crossed" | "no attempt"
    for k, v in punt.items():
        f = v[0]
        est[k] = "no attempt" if f["clase"] == "no cruza" else ("crossed" if cruzo(f) else "attempted, not crossed")

    dec = {}                                           # (cond, pol) -> decisions of the trial that scores (highest intento)
    for l in open(ens, encoding="utf-8"):
        if not l.strip():
            continue
        e = json.loads(l)
        k = (e["condicion"]["id"], e["politica"])
        if k not in dec or (e.get("intento") or 0) >= dec[k][0]:
            dec[k] = (e.get("intento") or 0, [dict(accion=d.get("accion"), error=(str(d.get("error"))[:40] if d.get("error") else None),
                                                     llamada=bool(d.get("llamada"))) for d in (e["episodio"].get("decisiones") or [])])

    def cuenta(pol):
        s = f = 0
        fuera, fallos, sin_dato = [], [], []
        for c in conds:
            e = est.get((c, pol))
            if e is None:
                sin_dato.append(c)
                continue
            if e == "crossed":
                s += 1
                continue
            b1 = est.get((c, "B1"))
            ds = dec.get((c, pol), (0, []))[1]
            det = dict(start=c, trial=e, baseline=b1 or "no data", actions=">".join(str(d["accion"]) for d in ds),
                       errors=[d["error"] for d in ds], model_called=[d["llamada"] for d in ds],
                       target_before_abort=any(d["accion"] == "Target" for d in ds))
            if e == "attempted, not crossed" or b1 == "crossed" or b1 is None:
                f += 1
                fallos.append(det)
            else:
                fuera.append(det)
        n = s + f
        return dict(successes=s, failures=f, counted=n, not_counted=len(fuera), no_data=sin_dato,
                    bound_005=round(cota(s, n, 0.05), 4), bound_0025=round(cota(s, n, 0.025), 4), bound_00125=round(cota(s, n, 0.0125), 4),
                    passes_085=bool(n and cota(s, n, 0.05) >= THETA), failure_detail=fallos, not_counted_detail=fuera)

    out = {"rule": "fresh simulated-G1 test, declared 15 Dec 2026: crossed or not; abort rule of 15 Dec; exact Clopper-Pearson, 0.05; theta 0.85",
           "inputs": {"classification_sha256": sha(cla), "trials_sha256": sha(ens)}, "starts": n_sal,
           "system_rows_excluded": sistema, "per_policy": {}}
    for pol in ("B1", "C2", "C3"):
        t = [est.get((c, pol)) for c in conds]
        k = t.count("crossed")
        na = t.count("no attempt")
        at = len([x for x in t if x in ("crossed", "attempted, not crossed")])
        out["per_policy"][pol] = {"crossed": k, "attempted": at, "no_attempt": na, "no_data": t.count(None),
                                  "attempts_only_bound_005": round(cota(k, at, 0.05), 4),
                                  "action_sequences": dict(collections.Counter(">".join(str(d["accion"]) for d in dec.get((c, pol), (0, []))[1])
                                                                               for c in conds)) if pol != "B1" else None}
    out["C3_test"] = cuenta("C3")
    out["C2_same_count"] = cuenta("C2")
    par = collections.Counter((est.get((c, "C3")) == "crossed", est.get((c, "C2")) == "crossed") for c in conds)
    out["C3_against_C2_by_start"] = {"both crossed": par[(True, True)], "only C3": par[(True, False)], "only C2": par[(False, True)],
                                     "neither": par[(False, False)]}
    L = cota(out["C3_test"]["successes"], out["C3_test"]["counted"], 0.05)
    out["twin_for_the_physical_G1"] = {"bound": round(L, 4), "minus_gap_005": round(L - 0.05, 4), "minus_gap_010": round(L - 0.10, 4),
                                       "note": "the gap for the G1 is not declared; both are shown"}
    out["DECISION"] = "PASS" if out["C3_test"]["passes_085"] else "DOES NOT PASS"
    txt = json.dumps(out, indent=1, ensure_ascii=False)
    if salida != "-":
        with open(salida, "x", encoding="utf-8") as f:
            f.write(txt + "\n")
    brief = dict(out)
    print(json.dumps({k: brief[k] for k in ("starts", "system_rows_excluded", "per_policy", "C3_against_C2_by_start", "twin_for_the_physical_G1", "DECISION")}, ensure_ascii=False))
    print(json.dumps({k: v for k, v in out["C3_test"].items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
