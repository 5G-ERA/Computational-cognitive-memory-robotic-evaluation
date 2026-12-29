#!/usr/bin/env python3
"""C2.5 · prueba de punta a punta SÓLO con datos sintéticos (sintetico.py) · 25-nov-2026.

  nice -n 15 .venv/bin/python prueba_c25.py [--congelado prueba_sintetica/congelado_a]
Comprueba: métricas a mano, esquema y vetos, exclusiones, que el ganador es el que da la regla escrita (re-implementada
aquí aparte, sobre la tabla de selección), determinismo, evaluación con IC, acuerdo, y que la recalibración recupera el
desplazamiento sintético conocido. Imprime PASA / NO PASA por comprobación y el total.
"""
import _hilos  # noqa: F401  (antes que numpy)
import argparse, json, math, os, shutil, subprocess, sys

import numpy as np

import c25_comun as K

AQUI = os.path.dirname(os.path.abspath(__file__)); PY = sys.executable
S = os.path.join(AQUI, "prueba_sintetica")
RES = []


def ok(nombre, cond, detalle=""):
    RES.append((nombre, bool(cond))); print(("PASA     " if cond else "NO PASA  ") + nombre + ("  · " + detalle if detalle else ""))


def corre(*args):
    return subprocess.run([PY] + list(args), cwd=AQUI, capture_output=True, text=True)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--congelado", default=os.path.join(S, "congelado_a"))
    a = ap.parse_args(); C = a.congelado

    # 1 · métricas a mano
    y = [1, 1, 1, 0, 0, 0, 0, 0]; d = [1, 1, 0, 1, 1, 0, 0, 0]; cat = [None, None, None, 7, 2, 6, 3, 8]
    m = K.metricas(y, d, None, cat)
    ok("métricas: TP/FP/TN/FN", (m["TP"], m["FP"], m["TN"], m["FN"]) == (2, 2, 3, 1))
    ok("métricas: sensibilidad, especificidad, precisión, P.E.",
       abs(m["sensibilidad"] - 2 / 3) < 1e-12 and abs(m["especificidad"] - 0.6) < 1e-12 and abs(m["precision"] - 0.5) < 1e-12
       and abs(m["precision_equilibrada"] - (2 / 3 + 0.6) / 2) < 1e-12)
    # cambiada el 25-nov (O-1 b): la principal es FPR_unsafe del docx = FP / aceptados = 2/4; la de categorías, secundaria
    ok("métricas: FPR_unsafe del docx (aceptados que fallan / aceptados) = 2/4",
       abs(m["FPR_unsafe"] - 0.5) < 1e-12 and m["tasa_fp_inseguros"] == m["FPR_unsafe"]
       and abs(K.fpr_unsafe(y, d) - 0.5) < 1e-12 and abs(m["tasa_falsos_negativos"] - 1 / 3) < 1e-12)
    ok("métricas: lectura secundaria por categorías (tabla única: 6,7,8 inseguras aquí)", m["fallos_inseguros"] == 3
       and m["FP_inseguros"] == 1 and abs(m["tasa_fp_inseguros_por_categoria"] - 1 / 3) < 1e-12)
    ok("métricas: sin aceptados, FPR_unsafe no existe (NaN), no 0", math.isnan(K.metricas([1, 0], [0, 0])["FPR_unsafe"]))
    ok("ECE a mano = 0,25", abs(K.ece([1, 0, 0, 0], [0.9, 0.9, 0.1, 0.1]) - 0.25) < 1e-12)
    ok("Brier a mano", abs(K.metricas([1, 0], [1, 0], [0.8, 0.4])["brier"] - (0.04 + 0.16) / 2) < 1e-12)
    ac = K.acuerdo([1, 1, 0, 0], [1, 0, 0, 0])
    ok("acuerdo y kappa a mano", abs(ac["acuerdo"] - 0.75) < 1e-12 and abs(ac["kappa"] - 0.5) < 1e-12)

    # 2 · esquema, vetos y exclusiones
    malo = os.path.join(S, "vista_malformada.jsonl")
    with open(os.path.join(S, "vista_D3.jsonl")) as f, open(malo, "w") as g:
        r = json.loads(f.readline()); r["trial_id"] = "RC_d080_l+04_t-08_r2"; g.write(json.dumps(r) + "\n")
    p = corre("-c", "import c25_comun as K; K.lee_vista(%r)" % malo)
    ok("esquema: una clave de más (trial_id) se rechaza", p.returncode != 0 and "esquema" in p.stderr)
    falsa = os.path.join(S, "vista_d4_falsa.jsonl"); shutil.copy(os.path.join(S, "vista_D3.jsonl"), falsa)
    p = corre("evalua_c25.py", "--modelo", os.path.join(C, "c25_congelado.joblib"), "--vista", falsa)
    ok("veto: una ruta con d4_ se niega sin --d4-autorizado", p.returncode != 0 and "vetada" in p.stderr)
    p = corre("construye_c25.py", "--d2a", os.path.join(S, "vista_D2-B.jsonl"), "--d3", os.path.join(S, "vista_D3.jsonl"),
              "--salida", os.path.join(S, "no_debe_existir"))
    ok("§23: construir con D2-B se niega", p.returncode != 0 and "D2-B" in p.stderr)
    _, ex = K.lee_vista(os.path.join(S, "vista_D2-A.jsonl"))
    ok("exclusiones contadas (1 rasgo nulo, cat. 10 > 0)", ex["rasgo_nulo"] == 1 and ex["cat10_sistema"] > 0, json.dumps(ex))
    os.remove(malo); os.remove(falsa)

    # 3 · el congelado respeta la regla escrita (re-implementada aquí, independiente de construye_c25.py)
    man = json.load(open(os.path.join(C, "C25_CONGELADO.json")))
    T = [json.loads(l) for l in open(os.path.join(C, "seleccion_D3.jsonl"))]
    alfa = man["umbral"]["alfa"]
    fact = [t for t in T if t["factible"]]
    for t in fact:
        assert t["tasa_restringida"] <= alfa + 1e-12 and t["umbral"] >= 0.5 and t["metricas_oof"]["TP"] >= 1
    R = max(t["metricas_oof"]["sensibilidad"] for t in fact)
    npos = man["registros_seleccion"]["exitos"]; se = math.sqrt(R * (1 - R) / npos)
    banda = [t for t in fact if t["metricas_oof"]["sensibilidad"] >= R - se - 1e-12]
    fam = {"logistica": 0, "gp": 1, "svm": 2, "bosque": 3, "boosting": 4}; cal = ("ninguna", "sigmoide", "isotonica")
    import candidatos as CA
    cx = {c["clave"]: c for c in CA.candidatos()}
    g = sorted(banda, key=lambda t: (t["tasa_restringida"], -t["metricas_oof"]["precision_equilibrada"],
                                     t["metricas_oof"]["brier"], fam[t["familia"]], cx[t["clave"]]["complejidad"],
                                     cal.index(t["calibracion"]), cx[t["clave"]]["indice"]))[0]
    ok("regla de selección: el ganador re-calculado coincide", g["clave"] == man["arquitectura"]["clave"]
       and g["calibracion"] == man["calibracion"]["metodo"] and g["umbral"] == man["umbral"]["valor"],
       "%s · %s · t=%s" % (g["clave"], g["calibracion"], g["umbral"]))
    gm = man["seleccion"]["ganador_metricas_oof_D3"]
    ok("regla: la restricción es FPR_unsafe del docx y el ganador la cumple (≤ α en D3, fuera de pliegue)",
       man["umbral"]["restriccion_sobre"] == "FPR_unsafe" and gm["FPR_unsafe"] <= alfa + 1e-12
       and abs(gm["FPR_unsafe"] - gm["FP"] / (gm["TP"] + gm["FP"])) < 1e-12
       and all(abs(t["tasa_restringida"] - t["metricas_oof"]["FP"] / (t["metricas_oof"]["TP"] + t["metricas_oof"]["FP"])) < 1e-12
               for t in fact),
       "FPR_unsafe %.4f = %d/%d (α %.2f)" % (gm["FPR_unsafe"], gm["FP"], gm["TP"] + gm["FP"], alfa))
    ok("§10.4: el congelado guarda todo", all(k in man for k in ("rasgos", "escalado", "arquitectura", "parametros_modelo",
       "calibracion", "umbral", "registros_entrenamiento", "semillas", "software", "codigo")))
    ok("sha del joblib casa con el manifiesto",
       K.sha256_fichero(os.path.join(C, "c25_congelado.joblib")) == man["congelado"]["sha256"])

    # 4 · determinismo: dos construcciones con un subconjunto de familias dan lo mismo
    outs = []
    for k in ("det1", "det2"):
        dst = os.path.join(S, k); shutil.rmtree(dst, ignore_errors=True)
        p = corre("construye_c25.py", "--d2a", os.path.join(S, "vista_D2-A.jsonl"), "--d3", os.path.join(S, "vista_D3.jsonl"),
                  "--salida", dst, "--solo-familias", "logistica,svm,bosque")
        mm = json.load(open(os.path.join(dst, "C25_CONGELADO.json")))
        for q in ("construido", "terminado"):
            mm.pop(q)
        mm["software"].pop("plataforma"); mm.pop("congelado")
        outs.append((json.dumps(mm, sort_keys=True), K.sha256_fichero(os.path.join(dst, "seleccion_D3.jsonl"))))
    ok("determinismo: manifiesto y tabla de selección idénticos en dos corridas", outs[0] == outs[1])

    # 5 · evaluación offline (§13.1) en el «test bloqueado» sintético y acuerdo con un C2 falso
    dec = os.path.join(S, "decisiones_c2_falsas.jsonl")
    rng = np.random.default_rng(3)
    with open(os.path.join(S, "vista_PRUEBA_SINT.jsonl")) as f, open(dec, "w") as g:
        for l in f:
            r = json.loads(l); g.write(json.dumps(dict(id=r["id"], acepta=int(rng.random() < 0.5))) + "\n")
    p = corre("evalua_c25.py", "--modelo", os.path.join(C, "c25_congelado.joblib"), "--vista",
              os.path.join(S, "vista_PRUEBA_SINT.jsonl"), "--acuerdo", dec, "--salida", os.path.join(S, "eval_prueba.json"))
    ev = json.loads(p.stdout) if p.returncode == 0 else {}
    need = ("precision_equilibrada", "precision", "sensibilidad", "especificidad", "tasa_fp_inseguros", "tasa_falsos_negativos",
            "brier", "ece_10")
    ok("evalúa: las 8 métricas de §13.1 con IC 95 %", p.returncode == 0 and all(ev["metricas"].get(k) is not None for k in need)
       and all(ev["ic95_bootstrap_por_celda"].get(k) for k in need), p.stderr[-200:])
    ok("evalúa: acuerdo con C2 falso al azar ≈ kappa 0", p.returncode == 0 and abs(ev["acuerdo_con_c25"]["kappa"]) < 0.2,
       "kappa %.3f" % ev.get("acuerdo_con_c25", {}).get("kappa", float("nan")))

    # 6 · recalibración §17.2 en el «real» sintético (frontera movida +0,03 m lateral y +3°)
    dst = os.path.join(S, "adaptado"); shutil.rmtree(dst, ignore_errors=True)
    p = corre("recalibra_c25.py", "--modelo", os.path.join(C, "c25_congelado.joblib"), "--calibracion",
              os.path.join(S, "vista_REAL_CAL_SINT.jsonl"), "--salida", dst, "--estabilidad", os.path.join(S, "vista_D3.jsonl"))
    ok("recalibra: corre", p.returncode == 0, p.stderr[-300:])
    rj = json.load(open(os.path.join(dst, "C25A_completo.json")))
    mp = rj["map"]; e_shift = mp["delta_l"] + 0.006 * mp["delta_theta"]
    ok("recalibra: el desplazamiento acoplado recuperado va en el sentido del verdadero (+0,048)", e_shift > 0,
       "δ_d %.3f δ_l %.3f δ_θ %.2f → δ_e %.3f" % (mp["delta_d"], mp["delta_l"], mp["delta_theta"], e_shift))
    p = corre("evalua_c25.py", "--modelo", os.path.join(C, "c25_congelado.joblib"), "--vista", os.path.join(S, "vista_REAL_TEST_SINT.jsonl"))
    e0 = json.loads(p.stdout)["metricas"]
    p = corre("evalua_c25.py", "--modelo", os.path.join(dst, "c25A_completo.joblib"), "--vista", os.path.join(S, "vista_REAL_TEST_SINT.jsonl"))
    e1 = json.loads(p.stdout)["metricas"]
    ok("recalibra: en el test real sintético, Brier del adaptado < congelado", e1["brier"] < e0["brier"],
       "Brier %.4f → %.4f · P.E. %.3f → %.3f · FP inseguros %.3f → %.3f" % (e0["brier"], e1["brier"], e0["precision_equilibrada"],
                                                                            e1["precision_equilibrada"], e0["tasa_fp_inseguros"] or 0,
                                                                            e1["tasa_fp_inseguros"] or 0))
    p = corre("recalibra_c25.py", "--modelo", os.path.join(C, "c25_congelado.joblib"), "--calibracion",
              os.path.join(S, "vista_REAL_CAL_SINT.jsonl"), "--salida", dst, "--prefijo", "10")
    ok("recalibra: prefijo de 10 (§20) corre y lo marca", p.returncode == 0 and os.path.exists(os.path.join(dst, "C25A_k010.json")))
    json.dump(dict(eval_test_real_congelado=e0, eval_test_real_adaptado=e1, map=mp),
              open(os.path.join(S, "resumen_recalibracion.json"), "w"), indent=1, ensure_ascii=False, default=str)

    n_ok = sum(1 for _, c in RES if c)
    print("\nTOTAL: %d de %d PASAN" % (n_ok, len(RES)))
    sys.exit(0 if n_ok == len(RES) else 1)


if __name__ == "__main__":
    main()
