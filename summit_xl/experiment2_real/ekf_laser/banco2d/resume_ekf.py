#!/usr/bin/env python3
"""Resumen de corridas del banco ekf_1: por ensayo, estado de cada tramo, segundos y error final de map->base (TF,
lo que cree Nav2) frente a la VERDAD del simulador en el último tramo. python3 resume_ekf.py corridas/NOMBRE.jsonl ..."""
import json, math, sys
for f in sys.argv[1:]:
    filas = [json.loads(l) for l in open(f) if l.strip()]
    print("==", f.split("/")[-1], "·", len(filas), "ensayos")
    errs = []
    for e in filas:
        tr = e.get("tramos") or (e.get("b1") or {}).get("tramos") or []
        if not tr:
            for v in e.values():
                if isinstance(v, dict) and v.get("tramos"):
                    tr = v["tramos"]; break
        est = "/".join(str(t.get("estado")) for t in tr); ts = sum((t.get("t_s") or 0) for t in tr)
        u = tr[-1] if tr else {}
        fv, ft, ob = u.get("fin_verdad"), u.get("fin_tf"), u.get("objetivo")
        s = "%-14s %-22s %6.1f s" % (e.get("trial_id", "?"), est, ts)
        if fv and ft:
            er = math.hypot(fv[0] - ft[0], fv[1] - ft[1]); dy = (ft[2] - fv[2] + 180) % 360 - 180; errs.append(er)
            s += " · error de localización al acabar %.3f m %5.1f°" % (er, dy)
            if ob:
                s += " · verdad a %.3f m del punto pedido" % math.hypot(fv[0] - ob[0], fv[1] - ob[1])
        print("  ", s, "· k_v %.3f k_w %.3f" % (e.get("k_v", float("nan")), e.get("k_w", float("nan"))) if "k_v" in e else "")
    if errs:
        print("   error de localización: mediana %.3f m · máximo %.3f m" % (sorted(errs)[len(errs) // 2], max(errs)))
