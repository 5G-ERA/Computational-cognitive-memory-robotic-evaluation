#!/usr/bin/env python3
"""Pruebas de C3-A sobre las celdas de consenso de C3 (arreglo O-2) con salidas SINTÉTICAS de la pieza llm/ · 25-nov-2026.
Sustituyen a las 8 de regiones elipsoidales de test_adaptacion.py §2 (mismas condiciones, otra representación)."""
import json, math, os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import adaptacion_c3 as C3A
import adaptacion as A
LC = C3A.LC
sys.path.insert(0, os.path.join(C3A._BASE, "llm", "pruebas"))
import sintetico as SL

fallos = []


def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det))
    if not ok:
        fallos.append(n)


def T(tr=(0.0, 0.0, 0.0), g=0.0, sl=1.0, sa=1.0, k=0.0, rob=None, **extra):
    t = {"translation": list(tr), "rotation_l_theta_deg": g, "linear_scale": sl, "angular_scale": sa,
         "coupling_deg_per_m": k, "robust_subregion": rob, "evidence": [], "limitations": []}
    t.update(extra)
    return t


rej = LC.Rejilla()
d_sim = LC.ConsensoC3({str(k): SL.c3_buena(x) for k, x in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}, rej).a_json()
P = LC.ConsensoC3.desde_json(json.loads(json.dumps(d_sim)))          # lo mismo que carga el runtime
UNSAFE = 7                                                            # choque o parada de seguridad: insegura en CAT_V1
assert UNSAFE in A.INSEGURAS
ok_centro = dict(d=0.70, l=0.0, t=0.0, exito=True)

# 0 · la identidad deja la C3 como estaba (misma representación, mismas decisiones)
a, m, Pr, _ = C3A.aplica_c3a(P, T(), [ok_centro])
check("C3-A: T identidad → las mismas celdas y el mismo objetivo que C3", a and Pr.mismas_celdas(P), str(m))
rng = random.Random(20261125)
estados = [{"est_d": rng.uniform(0.38, 1.22), "est_l": rng.uniform(-0.21, 0.21), "est_theta": rng.uniform(-21, 21)} for _ in range(2000)]
check("C3-A: identidad → misma decisión que C3 en 2000 estados", all(Pr.decide(s) == P.decide(s) for s in estados))
# 1 · mapa directo e inverso
F, Fi = C3A.mapa_directo(T((0.05, -0.03, 4.0), g=7.0, sl=0.8, sa=1.15, k=-30.0), C3A.centroide(P.region, rej))
err = max(abs(Fi(F(s))[v] - s[v]) for s in estados[:300] for v in LC.POSE)
check("C3-A: F⁻¹(F(x)) = x (traslación, giro, escalas y acople)", err < 1e-9, "error máx %.2e" % err)
# 2 · límites de §17.3
a, m, _, _ = C3A.aplica_c3a(P, T((0.0, 0.15, 0.0)), [ok_centro])
check("C3-A: traslación lateral 0,15 > 0,10, negada", (not a) and any("lateral" in x for x in m), str(m))
a, m, _, _ = C3A.aplica_c3a(P, T(sl=1.3), [ok_centro])
check("C3-A: escala 1,3 > 1,2, negada", (not a) and any("linear_scale" in x for x in m), str(m))
a, m, _, _ = C3A.aplica_c3a(P, T(g=12.0), [ok_centro])
check("C3-A: giro 12° > 10°, negado", (not a) and any("giro" in x for x in m), str(m))
# 3 · traslación + contracción: la parte nueva (l ≈ +0,045) tiene un éxito real → aceptada
cal_tr = [ok_centro, dict(d=0.70, l=0.045, t=0.0, exito=True), dict(d=0.8, l=-0.12, t=-12, exito=False, failure_category=3)]
a, m, Pr, inf = C3A.aplica_c3a(P, T((0.0, 0.02, 0.0), sl=0.9, sa=0.9), cal_tr)
check("C3-A: traslación y contracción dentro de límites, con éxito real en lo nuevo, aceptada", a and inf["n_expandidas"] > 0, "%s · %s" % (m, inf.get("n_expandidas")))
a, m, _, _ = C3A.aplica_c3a(P, T((0.0, 0.02, 0.0), sl=0.9, sa=0.9), [ok_centro])
check("C3-A: la misma sin éxito real en la parte nueva, negada (condición 1)", (not a) and any("condición 1" in x for x in m), str(m))
# 4 · expansión por escala 1,2
a, m, _, _ = C3A.aplica_c3a(P, T(sl=1.2, sa=1.2), [ok_centro])
check("C3-A: expansión sin éxito real en la parte nueva, negada", (not a) and any("condición 1" in x for x in m), str(m))
a, m, Pr, inf = C3A.aplica_c3a(P, T(sl=1.2, sa=1.2), [ok_centro, dict(d=0.86, l=0.0, t=0.0, exito=True)])
check("C3-A: expansión con un éxito real en la parte nueva, aceptada", a and inf["n_expandidas"] > 0, str(m))
a, m, _, _ = C3A.aplica_c3a(P, T(sl=1.2, sa=1.2), [ok_centro, dict(d=0.86, l=0.0, t=0.0, exito=True),
                                                     dict(d=0.70, l=0.0, t=0.0, exito=False, failure_category=UNSAFE)])
check("C3-A: fallo inseguro (choque) dentro de la región adaptada, negada", (not a) and any("condición 2" in x for x in m), str(m))
a, m, _, _ = C3A.aplica_c3a(P, T(sl=1.2, sa=1.2), [ok_centro, dict(d=0.86, l=0.0, t=0.0, exito=True),
                                                     dict(d=0.70, l=0.0, t=0.0, exito=False, failure_category=UNSAFE, excluido=True)])
check("C3-A: un registro excluido no cuenta", a, str(m))
# 5 · forma de la salida
a, m, _, _ = C3A.aplica_c3a(P, T(inflation_radius=0.3), [ok_centro])
check("C3-A: campo que toca B1, negado", (not a) and any("MODIFICA_B1" in x for x in m), str(m))
a, m, _, _ = C3A.aplica_c3a(P, {k: v for k, v in T().items() if k != "limitations"}, [ok_centro])
check("C3-A: falta una clave → ESQUEMA", (not a) and any("ESQUEMA" in x for x in m), str(m))
a, m, Pr, _ = C3A.aplica_c3a(P, json.dumps(T()), [ok_centro])
check("C3-A: acepta la salida como texto JSON (mismo parseo que C3)", a)
rob = {"all": [{"box": {"est_d": [0.66, 0.74], "est_theta": [-2, 2]}}, {"lin": {"terms": {"est_l": 1.0}, "abs": True, "op": "<=", "value": 0.01}}]}
a, m, Pr, _ = C3A.aplica_c3a(P, T(rob=rob), [ok_centro])
check("C3-A: robust_subregion sustituye a la robusta y el objetivo queda en ella", a and Pr.robusta == LC.rasteriza(rob, rej)
      and rej.indice(Pr.objetivo) in Pr.robusta & Pr.acepta, str(m))
a, m, _, _ = C3A.aplica_c3a(P, T(rob={"box": {"est_d": [0.40, 0.45]}}), [ok_centro])
check("C3-A: robust_subregion fuera de la región, negada", (not a) and any("robust_subregion" in x for x in m), str(m))
# 6 · cinco llamadas: el MISMO consenso que C3; formato de C3 (lo carga el runtime) e ida y vuelta
sal = {"1": T((0.0, 0.01, 0.0)), "2": T((0.0, 0.012, 0.5)), "3": T((0.0, 0.01, -0.5)), "4": T((0.0, 0.01, 0.0), sl=0.95),
       "5": T((0.0, 0.5, 0.0))}                                       # la 5.ª pasa el límite lateral: no vota
cal = [ok_centro, dict(d=0.70, l=0.04, t=0.0, exito=True), dict(d=0.70, l=0.04, t=-1.0, exito=True)]
Pc, inf, mot = C3A.consenso_c3a(P, sal, cal)
check("C3-A: 4 válidas de 5 → consenso (ConsensoC3.de_mascaras)", Pc is not None and [k for k, v in inf.items() if not v["valida"]] == ["5"], mot)
d_real = C3A.a_json(Pc, d_sim, sal)
P2 = LC.ConsensoC3.desde_json(json.loads(json.dumps(d_real)))
check("C3-A: el fichero tiene el formato de politica_consenso_C3.json y decide igual",
      d_real["esquema"] == d_sim["esquema"] and all(P2.decide(s) == Pc.decide(s) for s in estados))
check("C3-A: ida y vuelta (rehace la adaptación desde la C3 congelada y sus salidas)", C3A.verifica(d_real, d_sim, cal))
d_mal = json.loads(json.dumps(d_real)); d_mal["acepta"] = d_mal["acepta"][1:]
check("C3-A: fichero tocado → la ida y vuelta falla", not C3A.verifica(d_mal, d_sim, cal))
Pc3, _, mot = C3A.consenso_c3a(P, {"1": sal["1"], "2": sal["2"], "3": sal["5"], "4": sal["5"], "5": sal["3"]}, cal)
check("C3-A: 3 válidas de 5 → sin consenso", Pc3 is None and "3 salidas" in mot, mot)
# I161/I162 · C3 sin posición objetivo (la otra opción, mismo peso): C3-A la conserva sin objetivo y nunca pide posición
d_sin = LC.ConsensoC3({str(k): SL.c3_buena(x, sin_objetivo=True) for k, x in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}, rej).a_json()
Ps = LC.ConsensoC3.desde_json(json.loads(json.dumps(d_sin)))
a, m, Prs, _ = C3A.aplica_c3a(Ps, T(sl=0.8, sa=0.8), [ok_centro])
check("C3-A sin posición objetivo: la transformación válida deja la política sin objetivo y sólo cross/abort",
      a and Prs.objetivo is None and all(Prs.decide(s)["accion"] in ("cross", "abort") for s in estados), str(m))
Pcs, _, mot = C3A.consenso_c3a(Ps, {str(k): T(tr=(0.0, 0.0, 0.0)) for k in range(1, 6)}, [ok_centro])
check("C3-A sin posición objetivo: consenso de 5 identidades = la C3 congelada", Pcs is not None and Pcs.mismas_celdas(Ps), mot)
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
