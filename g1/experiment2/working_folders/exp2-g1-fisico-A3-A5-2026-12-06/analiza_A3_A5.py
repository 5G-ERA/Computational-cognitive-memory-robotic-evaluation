#!/usr/bin/env python3
"""A3 (conflictos, Prop. 1(b)) y A5 (techo Q, Cor. 4) sobre los eventos etiquetados del G1 físico · 6-dic-2026.

Sigue PLAN_A3_A5.md (sha fdf8cd7e…, fijado antes de construir la tabla y de calcular nada); el guion se niega si el plan no
es ése. Lo que el plan no preveía y se añade DESPUÉS de construir la tabla va marcado «a posteriori» en la salida:
  · sensibilidad sólo A→B (en el marco aprobado, el bin lateral casi codifica el sentido de los B→A);
  · sensibilidad sin los eventos sin juicio humano del contacto (y = 1 por la letra del §2, sin nadie que lo mirara);
  · sensibilidad sólo con los eventos con todas las lecturas.

Uso:  PY -I -B analiza_A3_A5.py EVENTOS.jsonl [--salida X.json] [--plan PLAN_A3_A5.md]
"""
import argparse, hashlib, json, math, sys
import numpy as np

PLAN_SHA = "fdf8cd7efbc10f314981de5355c548504f0937621742ada3cd89ab793c4ee962"
SEMILLA = 3100230702
B = 10_000
NA = "na"


def sha(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


def bins_de(ev):
    """Los cortes de velocidad (terciles, sin mirar desenlaces) se fijan sobre los eventos de entrada y no se recalculan."""
    vs = np.array([e["lecturas"].get("v_lineal") for e in ev if e["lecturas"].get("v_lineal") is not None], float)
    cortes = tuple(np.quantile(vs, [1 / 3, 2 / 3])) if len(vs) >= 3 else None
    return cortes


def clase(e, z, cortes):
    L = e["lecturas"]
    v, th, lat = L.get("v_lineal"), L.get("theta_deg"), L.get("l_m")
    hmin = L.get("holgura_min_m")
    if hmin is None and L.get("holgura_izq_m") is not None and L.get("holgura_der_m") is not None:
        hmin = min(L["holgura_izq_m"], L["holgura_der_m"])
    vel = NA if (v is None or cortes is None) else (0 if v <= cortes[0] else (1 if v <= cortes[1] else 2))
    hol = NA if hmin is None else math.floor(hmin / 0.10)
    ang = NA if th is None else math.floor((th + 7.5) / 15.0)
    lat_b = NA if lat is None else math.floor((lat + 0.05) / 0.10)
    luz = e.get("luz") or NA
    c = (vel, hol)
    if z >= 2:
        c = c + (ang, lat_b)
    if z >= 3:
        c = c + (luz,)
    return c


def q_y_conflictos(clases, y, a):
    """Q̂ = (1/N) Σ_c max(n_c⁺, n_c − n_c⁺); C = Σ_c n_c⁺ · n_c⁻ (fallos no atribuibles); celdas con los dos desenlaces."""
    tab = {}
    for c, yi, ai in zip(clases, y, a):
        t = tab.setdefault(c, [0, 0, 0])
        t[0] += 1
        t[1] += yi
        t[2] += int(yi == 0 and ai == 0)
    n = len(y)
    q = sum(max(t[1], t[0] - t[1]) for t in tab.values()) / n
    conf = sum(t[1] * t[2] for t in tab.values())
    celdas = sum(1 for t in tab.values() if t[1] > 0 and t[2] > 0)
    tam = sorted(t[0] for t in tab.values())
    return q, conf, celdas, tam


def analiza(ev, ycampo, cortes, rng):
    ev = [e for e in ev if e.get(ycampo) is not None]
    # Atribuibles: fuera de todo (soundness: sólo fallos no atribuibles). Hoy ninguno.
    ev = [e for e in ev if not (e.get(ycampo) == 0 and e.get("atribuible") == 1)]
    y = np.array([int(e[ycampo]) for e in ev])
    a = np.array([int(e.get("atribuible") or 0) for e in ev])
    out = {"N": len(ev), "exitos": int(y.sum()),
           "por_luz": {l: {"N": int(sum(1 for e in ev if e.get("luz") == l)),
                           "exitos": int(sum(e[ycampo] for e in ev if e.get("luz") == l))}
                       for l in sorted({e.get("luz") for e in ev})}}
    if not ev:
        return out
    for z in (1, 2, 3):
        cl = [clase(e, z, cortes) for e in ev]
        q, conf, celdas, tam = q_y_conflictos(cl, y, a)
        idx = np.arange(len(ev)); qs = np.empty(B)
        for b in range(B):
            s = rng.integers(0, len(ev), len(ev))
            qs[b] = q_y_conflictos([cl[i] for i in s], y[s], a[s])[0]
        out["v%d" % z] = {"Q": round(q, 4), "IC95_bootstrap": [round(float(np.percentile(qs, 2.5)), 4),
                                                               round(float(np.percentile(qs, 97.5)), 4)],
                          "clases": len(tam), "clases_n_menor_5": sum(1 for t in tam if t < 5),
                          "eventos_en_clases_n_menor_5": sum(t for t in tam if t < 5),
                          "tam_mediana": float(np.median(tam)), "tam_max": max(tam),
                          "conflictos_C": int(conf), "celdas_en_conflicto": int(celdas)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("eventos"); ap.add_argument("--salida"); ap.add_argument("--plan", default=None)
    a = ap.parse_args()
    if a.plan:
        h = sha(a.plan)
        if h != PLAN_SHA:
            sys.exit("PARAR: el plan no es el fijado (%s)" % h[:16])
    ev = [json.loads(l) for l in open(a.eventos) if l.strip()]
    cortes = bins_de(ev)
    res = {"eventos_sha256": sha(a.eventos), "plan_sha256": PLAN_SHA, "semilla": SEMILLA, "bootstrap": B,
           "cortes_velocidad_terciles": None if cortes is None else [round(c, 4) for c in cortes],
           "sentidos": sorted({str(e.get("sentido")) for e in ev}),
           "luces": sorted({str(e.get("luz")) for e in ev})}
    rng = np.random.default_rng(SEMILLA)
    res["primaria"] = analiza(ev, "y_primaria", cortes, rng)
    res["sensibilidad_detector"] = analiza(ev, "y_sensibilidad", cortes, rng)
    ab = [e for e in ev if str(e.get("sentido", "")).replace(" ", "").upper() in ("A→B", "A->B", "AB", "A_B")]
    res["a_posteriori_solo_A_a_B"] = {"N_sentido_A_a_B": len(ab), **analiza(ab, "y_primaria", cortes, rng)}
    jh = [e for e in ev if e.get("juicio_humano_registrado") is True]
    res["a_posteriori_con_juicio_humano"] = analiza(jh, "y_primaria", cortes, rng)
    def completas(e):
        L = e["lecturas"]
        hm = L.get("holgura_min_m") is not None or (L.get("holgura_izq_m") is not None and L.get("holgura_der_m") is not None)
        return all(L.get(k) is not None for k in ("v_lineal", "theta_deg", "l_m")) and hm
    res["a_posteriori_lecturas_completas"] = analiza([e for e in ev if completas(e)], "y_primaria", cortes, rng)
    txt = json.dumps(res, ensure_ascii=False, indent=1)
    if a.salida:
        open(a.salida, "w").write(txt + "\n")
    print(txt)


if __name__ == "__main__":
    main()
