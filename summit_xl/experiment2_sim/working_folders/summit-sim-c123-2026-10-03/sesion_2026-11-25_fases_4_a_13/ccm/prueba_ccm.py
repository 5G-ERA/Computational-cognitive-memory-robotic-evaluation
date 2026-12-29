#!/usr/bin/env python3
"""Pruebas del CCM con datos SINTÉTICOS (semilla fija, mismo esquema que la vista de política) · 25-nov-2026.

Ningún dato de la recogida. Ningún modelo de lenguaje. Todo en el Mac:  nice -n 15 python3 prueba_ccm.py
Imprime TODAS las comprobaciones (PASA / NO PASA) y sale con 1 si alguna no pasa.
"""
import copy, hashlib, json, math, os, random, subprocess, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import ccm, geometria, clasificador_sintetico as CS  # noqa: E402

OUT = os.path.join(AQUI, "prueba_sintetica"); os.makedirs(OUT, exist_ok=True)
SEMILLA = 20261125
CTX = json.load(open(os.path.join(AQUI, "contexto_fijo.json")))
GEO = {"marco": {"ancho_libre": 0.725, "d_frente": 0.15, "d_atras": -0.10}}  # [H] juguete
RES = []


def comprueba(nombre, ok, detalle=""):
    RES.append((nombre, bool(ok))); print("%-8s %s  %s" % ("PASA" if ok else "NO PASA", nombre, detalle), flush=True)


CFG_PRINCIPAL = {
    "base": 0.05, "k": 5.0, "penal": {"c": 0.02, "factor": 0.1}, "umbral": 0.5, "calibracion_d3": None,
    "regiones": [
        {"nombre": "M", "centro": [0.85, 0.0, 0.0], "semi": [0.30, 0.08, 9.0], "acople": -60.0, "peso": 0.92},
        {"nombre": "B_fino_en_l", "centro": [0.92, 0.12, 12.0], "semi": [0.30, 0.008, 8.0], "acople": 0.0, "peso": 0.92}],
    "artefactos": [{"nombre": "A", "centro": [0.42, 0.17, 18.0], "semi": [0.02, 0.015, 1.5], "peso": 0.9}],
}
CFG_DOS_LOBULOS = {
    "base": 0.05, "k": 5.0, "penal": {"c": 0.02, "factor": 0.1}, "umbral": 0.5, "calibracion_d3": None,
    "regiones": [
        {"nombre": "L1", "centro": [0.95, -0.06, 4.0], "semi": [0.20, 0.07, 8.0], "acople": 0.0, "peso": 0.92},
        {"nombre": "L2", "centro": [0.72, 0.07, -4.0], "semi": [0.25, 0.045, 8.0], "acople": 0.0, "peso": 0.92}],
    "artefactos": [],
}


def genera_vistas(cfg, semilla, escala_cov=1.0):
    """Diseño de §7.1 (5 × 9 × 9, 2 repeticiones), celdas infactibles fuera, D2-A ≈ 41 % y D3 ≈ 21 % de las celdas."""
    rng = random.Random(semilla); marco = geometria.Marco(**GEO["marco"])
    celdas = [(d, l / 100.0, t) for d in (0.50, 0.65, 0.80, 0.95, 1.10) for l in range(-16, 17, 4) for t in range(-16, 17, 4)]
    vistas = {"D2-A": [], "D3": []}; n = 0
    for c in celdas:
        if min(marco.lados(*c)) <= 0.0:
            continue
        u = rng.random(); part = "D2-A" if u < 0.41 else ("D3" if u < 0.62 else None)
        for rep in range(2):
            n += 1
            d = c[0] + rng.gauss(0, 0.010); l = c[1] + rng.gauss(0, 0.006); t = c[2] + rng.gauss(0, 0.6)
            iz, de = marco.lados(d, l, t); s = rng.uniform(0.8, 1.2)
            p = CS.p_verdad(cfg, d, l, t, iz, de, False); exito = rng.random() < p
            fila = {"id": hashlib.sha256(("sint%d_%d" % (semilla, n)).encode()).hexdigest()[:16],
                    "est_d": round(d, 4), "est_l": round(l, 4), "est_theta": round(t, 3),
                    "cov_xx": escala_cov * (0.008 * s) ** 2, "cov_xy": 0.0, "cov_yy": escala_cov * (0.010 * s) ** 2,
                    "cov_yawyaw": escala_cov * (math.radians(0.5) * s) ** 2,
                    "left_clearance": iz, "right_clearance": de, "approach_velocity": 0.0, "angular_velocity": 0.0,
                    "success_label": exito, "failure_category": None if exito else rng.choice([2, 3, 7])}
            if part:
                vistas[part].append(fila)
    for k in vistas:
        vistas[k].sort(key=lambda r: r["id"])
    return vistas


class GeoMemoria:
    def __init__(self, rej):
        g = geometria.Marco(**GEO["marco"]); self.izq, self.der = [], []
        for f in range(rej.N):
            a, b = g.lados(*rej.pose(f)); self.izq.append(a); self.der.append(b)
        self.origen = "analitica-memoria"; self.sha = hashlib.sha256(json.dumps(GEO).encode()).hexdigest()

    def tabla(self, rej):
        return self.izq, self.der


def sin_fecha(o):
    o = copy.deepcopy(o); o.pop("fecha", None); return hashlib.sha256(json.dumps(o, sort_keys=True).encode()).hexdigest()


def busca(out, cerca):
    """Componente cuyo centroide está más cerca de `cerca` (d, l, θ), en pasos de diseño."""
    def dist(c):
        x = c["centroide"]; return ((x["d"] - cerca[0]) / 0.15) ** 2 + ((x["l"] - cerca[1]) / 0.04) ** 2 + ((x["theta"] - cerca[2]) / 4) ** 2
    return min(out["componentes"], key=dist) if out["componentes"] else None


def main():
    t0 = time.time(); esq = json.load(open(os.path.join(AQUI, "ccm_esquema.json")))
    rej = ccm.Rejilla(CTX["rejilla"])

    # ---- piezas sueltas
    # T1 transformada de distancia contra fuerza bruta (rejilla pequeña, escala anisótropa, exterior = característica)
    rp = ccm.Rejilla({"d": [0, 0.12, 0.02], "l": [0, 0.05, 0.01], "t": [0, 4, 1]}); rnd = random.Random(1)
    mask = [rnd.random() < 0.15 for _ in range(rp.N)]; esc = [0.013, 0.007, 0.6]
    D = ccm.distancia_a(rp, mask, esc); peor = 0.0
    for f in range(rp.N):
        i, j, k = rp.ijk(f); w = [rp.paso[a] / esc[a] for a in range(3)]
        b = min(min(i + 1, rp.n[0] - i) * w[0], min(j + 1, rp.n[1] - j) * w[1], min(k + 1, rp.n[2] - k) * w[2])
        for g in range(rp.N):
            if mask[g]:
                a2, b2, c2 = rp.ijk(g)
                b = min(b, math.sqrt(((i - a2) * w[0]) ** 2 + ((j - b2) * w[1]) ** 2 + ((k - c2) * w[2]) ** 2))
        peor = max(peor, abs(D[f] - b))
    comprueba("T1 distancia exacta = fuerza bruta (7×6×5, anisótropa)", peor < 1e-9, "error máx %.2e" % peor)
    # T2 Clopper-Pearson contra valores de tabla
    cp = [ccm.clopper_pearson(0, 10), ccm.clopper_pearson(10, 10), ccm.clopper_pearson(5, 10)]
    ref = [(0.0, 0.3085), (0.6915, 1.0), (0.1871, 0.8129)]
    comprueba("T2 Clopper-Pearson (0/10, 10/10, 5/10)", all(abs(a - x) < 5e-4 and abs(b - y) < 5e-4 for (a, b), (x, y) in zip(cp, ref)),
              str([(round(a, 4), round(b, 4)) for a, b in cp]))
    # T3 Jacobi: reconstrucción de una matriz girada
    import itertools
    A = [[4.0, 1.2, 0.3], [1.2, 2.0, -0.4], [0.3, -0.4, 1.0]]; E = ccm.jacobi3(A)
    Rm = [[sum(E[k][0] * E[k][1][i] * E[k][1][j] for k in range(3)) for j in range(3)] for i in range(3)]
    err = max(abs(Rm[i][j] - A[i][j]) for i, j in itertools.product(range(3), range(3)))
    comprueba("T3 autovectores 3×3 reconstruyen la matriz", err < 1e-9 and E[0][0] >= E[1][0] >= E[2][0], "error %.1e" % err)
    # T4 ECE
    e0, _ = ccm.ece_masa_igual([0.5] * 100, [1.0, 0.0] * 50); e1, _ = ccm.ece_masa_igual([0.9] * 100, [0.0] * 100)
    comprueba("T4 ECE: calibrado 0, descalibrado 0,9", abs(e0) < 1e-12 and abs(e1 - 0.9) < 1e-12, "%.3f %.3f" % (e0, e1))
    # T5 m_min de R2
    comprueba("T5 m_min = ⌈ln α / ln t*⌉ (t*=0,5 → 5; t*=0,7 → 9)",
              math.ceil(math.log(0.05) / math.log(0.5)) == 5 and math.ceil(math.log(0.05) / math.log(0.7)) == 9)

    # ---- CCM principal
    geo = GeoMemoria(rej); print("        (geometría de la rejilla: %.1f s)" % (time.time() - t0), flush=True)
    V = genera_vistas(CFG_PRINCIPAL, SEMILLA)
    clf = CS.Sintetico(CFG_PRINCIPAL, "sintetico-principal")
    t1 = time.time(); out = ccm.construye(clf, V["D2-A"], V["D3"], geo, CTX, sensibilidad=True)
    print("        (CCM principal: %.1f s; %d obs D2-A, %d D3)" % (time.time() - t1, len(V["D2-A"]), len(V["D3"])), flush=True)
    errs = ccm.valida(out, esq)
    comprueba("T6 la salida cumple ccm_esquema.json", not errs, "; ".join(errs[:3]))
    R1 = out["reglas"]["R1_alto_exito"]
    p3 = clf.prob(V["D3"]); y3 = [1.0 if r["success_label"] else 0.0 for r in V["D3"]]; e3, _ = ccm.ece_masa_igual(p3, y3)
    # T7 (cambiada el 25-nov, O-1 a): H usa el MISMO τ que la decisión de C2.5 (docx Step 11.1); la ECE se calcula igual
    comprueba("T7 τ = t* del C2.5 (H_τ del docx) y ECE(D3) calculada sobre D3 para R8",
              R1["regla"] == ccm.R1_TAU_C25 and R1["tau_alto_exito"] == 0.5 and abs(R1["ece_d3"] - e3) < 1e-12
              and R1["n_celdas_H"] == sum(1 for x in clf.prob([{"est_d": d, "est_l": l, "est_theta": t, "left_clearance": a, "right_clearance": b}
                                                                 | {k: v for k, v in out["condicion_referencia"].items()}
                                                                 for f in range(rej.N) for (d, l, t) in [rej.pose(f)]
                                                                 for a, b in [(geo.izq[f], geo.der[f])]]) if x >= 0.5),
              "t*=0,5 ECE=%.4f τ=%.4f |H|=%d" % (e3, R1["tau_alto_exito"], R1["n_celdas_H"]))
    oalt = ccm.construye(clf, V["D2-A"], V["D3"], geo, CTX, regla_r1=ccm.R1_TSTAR_MAS_ECE)
    Ra = oalt["reglas"]["R1_alto_exito"]
    comprueba("T7b alternativa declarada R1_TSTAR_MAS_ECE: τ_ae = t* + ECE(D3), H más pequeño",
              Ra["regla"] == ccm.R1_TSTAR_MAS_ECE and abs(Ra["tau_alto_exito"] - (0.5 + e3)) < 1e-12 and Ra["n_celdas_H"] <= R1["n_celdas_H"],
              "τ_ae=%.4f |H| %d (alternativa) vs %d (por defecto)" % (Ra["tau_alto_exito"], Ra["n_celdas_H"], R1["n_celdas_H"]))
    M = busca(out, (0.85, 0.0, 0.0)); B = busca(out, (0.92, 0.12, 12.0)); A_ = busca(out, (0.42, 0.17, 18.0))
    ids = sorted({M["id"], B["id"], A_["id"]})
    comprueba("T8 aparecen los tres componentes plantados (M, B, A) y son distintos", len(ids) == 3,
              "%d componentes 6-vec (%d 26-vec): %s" % (out["componentes_6vecindad"], out["componentes_26vecindad"],
                                                      [(c["id"], c["n_celdas"]) for c in out["componentes"]]))
    cM = M["centroide"]
    comprueba("T9 centroide de M ≈ (0,85, 0, 0)", abs(cM["d"] - 0.85) < 0.03 and abs(cM["l"]) < 0.01 and abs(cM["theta"]) < 1.0,
              "(%.3f, %.4f, %.2f)" % (cM["d"], cM["l"], cM["theta"]))
    ac = M["acoplamiento"]
    comprueba("T10 acoplamiento l-θ de M ≈ −60 °/m (plantado)", -75 < ac["pendiente_theta_sobre_l_grados_por_m"] < -45 and ac["corr_l_theta"] < -0.3,
              "pendiente %.1f °/m, corr %.2f" % (ac["pendiente_theta_sobre_l_grados_por_m"], ac["corr_l_theta"]))
    comprueba("T11 M elegible y elegido", M["elegible"] and out["seleccion"]["elegido"] == M["id"],
              "criterios %s" % {k: v["pasa"] for k, v in M["criterios"].items()})
    comprueba("T12 B (fino en l) NO elegible por margen", (not B["elegible"]) and not B["criterios"]["margen_suficiente"]["pasa"],
              "margen máx %.2fσ < r %.2fσ; soporte %s; artefacto %s" % (B["distancia_frontera_clasificador"]["max"],
                                                                      out["reglas"]["R4_margen"]["r_sigma"],
                                                                      B["criterios"]["soporte_adecuado"]["pasa"], B["criterios"]["no_artefacto"]["pasa"]))
    comprueba("T13 A (artefacto del clasificador) NO elegible: tamaño y soporte", (not A_["elegible"]) and not A_["criterios"]["no_artefacto"]["pasa"]
              and not A_["criterios"]["soporte_adecuado"]["pasa"], "n_celdas %d < %d; n_obs %d" % (A_["n_celdas"],
                                                                                             out["reglas"]["R5_artefacto"]["n_min_celdas"], A_["soporte"]["n_obs"]))
    cr = M["centro_robusto"]
    comprueba("T14 dentro_ccm: centro robusto dentro, pose lejana fuera",
              ccm.dentro_ccm(out, M["id"], cr["d"], cr["l"], cr["theta"], robusta=True) and not ccm.dentro_ccm(out, M["id"], 0.45, -0.19, 19.0))
    o = M["observaciones_cercanas"]
    comprueba("T15 observaciones cercanas: 5+5 ordenadas por distancia, fallo más cercano presente",
              len(o["exitos"]) == 5 and len(o["fracasos"]) == 5 and all(o["fracasos"][i]["dist_sigma"] <= o["fracasos"][i + 1]["dist_sigma"] for i in range(4))
              and o["fallo_mas_cercano_al_componente"] is not None)
    s = M["soporte"]
    comprueba("T16 soporte de M coherente (éxitos + fracasos = n; IC contiene la tasa)",
              s["exitos"] + s["fracasos"] == s["n_obs"] and s["ic95_clopper_pearson"][0] <= s["tasa_exito_obs"] <= s["ic95_clopper_pearson"][1],
              "n %d, tasa %.2f, IC %s" % (s["n_obs"], s["tasa_exito_obs"], [round(x, 3) for x in s["ic95_clopper_pearson"]]))
    # T26 R2b: toda celda robusta dentro de la envoltura de D2-A
    env = out["reglas"]["R2_soporte"]["envoltura_D2A"]; fuera = 0
    for c in out["componentes"]:
        for a, n in c["subregion_robusta"]["mascara_rle"]:
            for f in range(a, a + n):
                fuera += not all(env[e][0] <= x <= env[e][1] for e, x in zip(("d", "l", "t"), rej.pose(f)))
    comprueba("T26 subregión robusta dentro de la envoltura de D2-A (R2b)", fuera == 0, "celdas fuera %d; envoltura %s" % (fuera, env))
    # T17 determinismo
    out2 = ccm.construye(clf, V["D2-A"], V["D3"], geo, CTX, sensibilidad=True)
    comprueba("T17 dos corridas iguales (sin la fecha)", sin_fecha(out) == sin_fecha(out2), sin_fecha(out)[:16])
    # T18 el esquema rechaza una salida mutilada
    mal = copy.deepcopy(out); del mal["componentes"][0]["criterios"]["holgura"]; mal["seleccion"]["elegido"] = 3
    comprueba("T18 el validador rechaza una salida mutilada", len(ccm.valida(mal, esq)) >= 2)
    # T19 con calibración declarada por el C2.5 no se usa D3
    cfg2 = copy.deepcopy(CFG_PRINCIPAL); cfg2["calibracion_d3"] = {"ece": 0.1, "n": 999}
    o3 = ccm.construye(CS.Sintetico(cfg2, "x"), V["D2-A"], None, geo, CTX)
    o3b = ccm.construye(CS.Sintetico(cfg2, "x"), V["D2-A"], None, geo, CTX, regla_r1=ccm.R1_TSTAR_MAS_ECE)
    comprueba("T19 ECE declarada por el C2.5 → no se usa D3; τ = t* (por defecto) y t* + 0,1 (alternativa)",
              o3["reglas"]["R1_alto_exito"]["tau_alto_exito"] == 0.5 and o3["reglas"]["R1_alto_exito"]["ece_d3"] == 0.1
              and abs(o3b["reglas"]["R1_alto_exito"]["tau_alto_exito"] - 0.6) < 1e-12
              and o3["reglas"]["R1_alto_exito"]["calibracion_d3"]["origen"] == "declarado por el C2.5 congelado")
    # T20 sin ECE ni D3 → se niega
    try:
        ccm.construye(clf, V["D2-A"], None, geo, CTX); ok = False
    except SystemExit:
        ok = True
    comprueba("T20 sin ECE ni vista de D3 se niega (no inventa τ)", ok)
    # T21 localización muy incierta → ningún elegible y no relaja nada
    V9 = genera_vistas(CFG_PRINCIPAL, SEMILLA, escala_cov=400.0)
    o9 = ccm.construye(clf, V9["D2-A"], V9["D3"], geo, CTX)
    comprueba("T21 σ ×20 → ningún componente con margen; elegido null", o9["seleccion"]["elegido"] is None and not o9["seleccion"]["elegibles"],
              o9["seleccion"]["motivo"][:60])

    # ---- dos lóbulos: orden de §11.3
    V2 = genera_vistas(CFG_DOS_LOBULOS, SEMILLA + 1)
    o2 = ccm.construye(CS.Sintetico(CFG_DOS_LOBULOS, "dos"), V2["D2-A"], V2["D3"], geo, CTX)
    L1 = busca(o2, (0.95, -0.06, 4.0)); L2 = busca(o2, (0.72, 0.07, -4.0))
    comprueba("T22 dos lóbulos elegibles; manda el de más margen (L1)", L1["elegible"] and L2["elegible"] and o2["seleccion"]["orden"][:2] == [L1["id"], L2["id"]]
              and o2["seleccion"]["traza"][0]["criterio"] == "margen",
              "margen L1 %.2f L2 %.2f; orden %s; traza %s" % (L1["centro_robusto"]["margen_sigma"] if L1["centro_robusto"] else -1,
                                                             L2["centro_robusto"]["margen_sigma"] if L2["centro_robusto"] else -1,
                                                             o2["seleccion"]["orden"], o2["seleccion"]["traza"][:1]))

    # T25 empate de margen (dentro de la tolerancia R8) → decide la predicción
    cfg_e = copy.deepcopy(CFG_DOS_LOBULOS); cfg_e["regiones"][0]["semi"] = [0.20, 0.045, 8.0]; cfg_e["regiones"][0]["peso"] = 0.80
    Ve = genera_vistas(cfg_e, SEMILLA + 1)
    oe = ccm.construye(CS.Sintetico(cfg_e, "empate"), Ve["D2-A"], Ve["D3"], geo, CTX)
    E1 = busca(oe, (0.95, -0.06, 4.0)); E2 = busca(oe, (0.72, 0.07, -4.0))
    tr = oe["seleccion"]["traza"]
    comprueba("T25 margen empatado → decide la predicción (gana L2, más probable)",
              E1["elegible"] and E2["elegible"] and oe["seleccion"]["elegido"] == E2["id"] and tr and tr[0]["criterio"] == "prediccion",
              "margen %.2f/%.2f, p %.3f/%.3f, traza %s" % (E1["centro_robusto"]["margen_sigma"], E2["centro_robusto"]["margen_sigma"],
                                                        E1["prediccion"]["p_media_robusta"], E2["prediccion"]["p_media_robusta"], tr[:1]))

    # ---- vetos y contrato
    try:
        ccm.veta("/x/y/D4_reserva_sellada/v.jsonl"); ok1 = False
    except SystemExit:
        ok1 = True
    class SinUmbral:
        caracteristicas = ["est_d"]; prob = staticmethod(lambda f: [0.5] * len(f))
    p_mod = os.path.join(OUT, "c25_sin_umbral.py")
    open(p_mod, "w").write("class C:\n    caracteristicas=['est_d']\n    def prob(self, f): return [0.5]*len(f)\ndef carga(r): return C()\n")
    try:
        ccm.carga_c25(p_mod, p_mod); ok2 = False
    except SystemExit:
        ok2 = True
    comprueba("T23 se niega con ruta vetada y con un C2.5 sin umbral", ok1 and ok2)

    # ---- de punta a punta por la línea de órdenes (ficheros sintéticos)
    for k, filas in V.items():
        with open(os.path.join(OUT, "sint_vista_%s.jsonl" % k), "w") as f:
            for r in filas:
                f.write(json.dumps(r) + "\n")
    json.dump(CFG_PRINCIPAL, open(os.path.join(OUT, "sint_c25.json"), "w"), indent=1)
    json.dump(GEO, open(os.path.join(OUT, "sint_geometria.json"), "w"))
    cmd = ["nice", "-n", "15", sys.executable, os.path.join(AQUI, "ccm.py"), "--c25", os.path.join(AQUI, "clasificador_sintetico.py"),
           "--c25-congelado", os.path.join(OUT, "sint_c25.json"), "--vista-d2a", os.path.join(OUT, "sint_vista_D2-A.jsonl"),
           "--vista-d3", os.path.join(OUT, "sint_vista_D3.jsonl"), "--geometria-analitica", os.path.join(OUT, "sint_geometria.json"),
           "--contexto", os.path.join(AQUI, "contexto_fijo.json"), "--salida", os.path.join(OUT, "ccm_sintetico.json"), "--sensibilidad"]
    r = subprocess.run(cmd, capture_output=True, text=True)
    oc = json.load(open(os.path.join(OUT, "ccm_sintetico.json"))) if r.returncode == 0 else None
    comprueba("T24 línea de órdenes: sale 0, mismo CCM que en memoria (salvo fecha y procedencia)",
              r.returncode == 0 and oc is not None and
              sin_fecha({k: v for k, v in oc.items() if k != "procedencia"}) == sin_fecha({k: v for k, v in out.items() if k != "procedencia"}),
              (r.stdout.strip() or r.stderr.strip())[-200:])

    print("\n%d de %d comprobaciones pasan · %.0f s" % (sum(ok for _, ok in RES), len(RES), time.time() - t0))
    sys.exit(0 if all(ok for _, ok in RES) else 1)


if __name__ == "__main__":
    main()
