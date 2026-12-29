#!/usr/bin/env python3
"""Pruebas de escalera.py con datos SINTÉTICOS y sin modelo · 25-nov-2026.

  nice -n 15 /usr/bin/python3 prueba_escalera.py      → prueba_sintetica/<sello>/ y RESULTADO.json

C2.5: la lógica de la escalera con un «construye» falso (para forzar α no alcanzado) y dos construcciones de verdad
(logística sola) con los datos sintéticos de c25/. CCM: ccm.py de verdad con el clasificador sintético de ccm/ y la
covarianza de D2-A multiplicada (×1 sale en E0, ×6 en E1, ×9 en E2, ×400 en ninguno). C2/C3: corre_llm.py en seco
con las respuestas sintéticas de llm/pruebas/sintetico.py. Nada de la recogida; ninguna llamada a un modelo.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path

P = Path(__file__).resolve().parent
sys.path.insert(0, str(P))
import escalera as E  # noqa: E402

PY = "/usr/bin/python3"
RES = []


def ok(nombre, cond, detalle=""):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": str(detalle)[:300]})
    print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(detalle)[:200] if detalle else ""), flush=True)


def lanza(f, *a, **k):
    try:
        return f(*a, **k), None
    except (E.ErrorPrograma, SystemExit) as e:
        return None, e


# ------------------------------------------------------------------------------------------------ C2.5
def falso_construye(secuencia):
    """construye falso: devuelve, por escalón, alfa_no_alcanzado o un error, y escribe un congelado de mentira."""
    llamadas = []

    def corre(esc, d2a, d3, salida, solo):
        llamadas.append(esc)
        x = secuencia[esc]
        if isinstance(x, str):
            return {"rc": 1, "stderr": x, "stdout": "", "manifiesto": None}
        Path(salida).mkdir(parents=True)
        (Path(salida) / "c25_congelado.joblib").write_bytes(b"falso " + esc.encode())
        m = {"umbral": {"valor": 0.97, "regla": "SEL_C25_V1" + ("·E1" if esc == "E1" else ""), "alfa_no_alcanzado": x}}
        (Path(salida) / "C25_CONGELADO.json").write_text(json.dumps(m))
        return {"rc": 0, "stderr": "", "stdout": "", "manifiesto": m}
    return corre, llamadas


def prueba_c25(W):
    V = E.C25 / "prueba_sintetica"
    d2a, d3 = V / "vista_D2-A.jsonl", V / "vista_D3.jsonl"
    casos = [("E0 alcanza α → OK en E0, E1 no se corre", {"E0": False}, "OK", ["E0"]),
             ("E0 sin α, E1 con α → OK en E1", {"E0": True, "E1": False}, "OK", ["E0", "E1"]),
             ("E0 y E1 sin α → FALLIDA", {"E0": True, "E1": True}, "FALLIDA", ["E0", "E1"]),
             ("una sola clase → FALLIDA directa, E1 no se corre",
              {"E0": "D2-A o D3 con una sola clase: C2.5 no se puede construir"}, "FALLIDA", ["E0"])]
    for i, (nom, seq, ver, esperadas) in enumerate(casos):
        corre, llam = falso_construye(seq)
        r = E.escalera_c25(d2a, d3, W / ("c25_falso_%d" % i), corre=corre)
        ok("C2.5 · " + nom, r["veredicto"] == ver and llam == esperadas, (r["veredicto"], llam, r["motivo"]))
        if ver == "OK" and "E1" in esperadas:
            ok("C2.5 · el congelado de E0 queda marcado NO_VALIDO", (W / ("c25_falso_%d" % i) / "congelado_E0" / "NO_VALIDO.json").exists())
            ok("C2.5 · lo vigente es E1 y su sha casa", r["vigente"]["escalon"] == "E1" and
               r["vigente"]["sha256"] == E.sha(W / ("c25_falso_%d" % i) / "congelado_E1" / "c25_congelado.joblib"))
        if ver == "FALLIDA" and esperadas == ["E0", "E1"]:
            ok("C2.5 · fallida: E0 y E1 NO_VALIDO y sin vigente", r["vigente"] is None and all(
                (W / ("c25_falso_%d" % i) / ("congelado_%s" % e) / "NO_VALIDO.json").exists() for e in ("E0", "E1")))
    corre, llam = falso_construye({"E0": "Traceback (most recent call last): KeyError: 'x'"})
    r, e = lanza(E.escalera_c25, d2a, d3, W / "c25_falso_error", corre=corre)
    lib = json.loads((W / "c25_falso_error" / "ESCALERA_C25.json").read_text())
    ok("C2.5 · un error de programa no sube la escalera (ERROR, no FALLIDA)", e is not None and lib["veredicto"] == "ERROR"
       and llam == ["E0"])
    r, e = lanza(E.escalera_c25, d2a, d3, W / "c25_falso_0", corre=falso_construye({"E0": False})[0])
    ok("C2.5 · una escalera no se reanuda en la misma carpeta", e is not None)
    # de verdad, con el entorno de c25 (logística sola: segundos)
    t0 = time.time()
    r = E.escalera_c25(d2a, d3, W / "c25_real", solo_familias="logistica")
    m = json.loads((W / "c25_real" / "congelado_E0" / "C25_CONGELADO.json").read_text())
    ok("C2.5 real · E0 con construye_c25.py de verdad → OK y el sha vigente es el del joblib",
       r["veredicto"] == "OK" and r["vigente"]["sha256"] == m["congelado"]["sha256"], "%.0f s" % (time.time() - t0))
    r1 = E.corre_construye("E1", d2a, d3, W / "c25_real_E1_forzado", "logistica")
    ok("C2.5 real · E1 corre con la regla renombrada (SEL_C25_V1·E1)", r1["rc"] == 0 and
       r1["manifiesto"]["umbral"]["regla"].endswith("·E1"), (r1["rc"], r1["stderr"][-150:]))
    return W / "c25_real" / "ESCALERA_C25.json"


# ------------------------------------------------------------------------------------------------ CCM
def prueba_ccm(W, esc_c25_real):
    S = E.CCM / "prueba_sintetica"
    c25 = S / "sint_c25.json"
    lib_ok = W / "ccm_esc_c25_ok" / "ESCALERA_C25.json"
    E.escribe_json(lib_ok, {"condicion": "C2.5", "veredicto": "OK", "vigente": {"sha256": E.sha(c25)},
                            "nota": "SINTÉTICA: el C2.5 de juguete de ccm/ (clasificador_sintetico.py)"})
    lib_mal = W / "ccm_esc_c25_fallida" / "ESCALERA_C25.json"
    E.escribe_json(lib_mal, {"condicion": "C2.5", "veredicto": "FALLIDA", "vigente": None})
    llam = []
    r = E.escalera_ccm(lib_mal, c25, E.CCM / "contexto_fijo.json", W / "ccm_c25_fallida", [],
                       corre=lambda *a: llam.append(a))
    ok("CCM · con C2.5 fallido → NO_CONSTRUIBLE y ccm.py no se corre", r["veredicto"] == "NO_CONSTRUIBLE" and not llam)
    r, e = lanza(E.escalera_ccm, esc_c25_real, c25, E.CCM / "contexto_fijo.json", W / "ccm_otro_c25", [])
    ok("CCM · un C2.5 que no es el vigente de su escalera → error", e is not None)
    # Barrido independiente (ccm.py directo, sin la escalera): para cada factor de covarianza, el primer r de la hoja con
    # componente elegido. Así la prueba no depende de las reglas vigentes de ccm.py (O-1 a cambió τ a las 15:37).
    ctx0 = json.loads((E.CCM / "contexto_fijo.json").read_text())
    rs = [ctx0["chi2_3gl_095"] ** 0.5] + list(E.R_ESCALERA)

    def vista(f):
        v = W / ("ccm_cov_x%d" % f) / "sint_vista_D2-A.jsonl"
        if not v.exists():
            v.parent.mkdir(parents=True, exist_ok=True)
            with open(v, "w") as o:
                for l in open(S / "sint_vista_D2-A.jsonl"):
                    x = json.loads(l)
                    for k in ("cov_xx", "cov_yy", "cov_yawyaw"):
                        x[k] *= f
                    o.write(json.dumps(x) + "\n")
        return ["--c25", str(E.CCM / "clasificador_sintetico.py"), "--vista-d2a", str(v),
                "--vista-d3", str(S / "sint_vista_D3.jsonl"), "--geometria-analitica", str(S / "sint_geometria.json")]

    primero = {}
    for f in (1, 4, 6, 9, 12, 16, 25, 36, 64, 400):
        primero[f] = None
        for i, r in enumerate(rs):
            cx = W / ("ccm_cov_x%d" % f) / ("directo_r%d.json" % i)
            E.escribe_json(cx, dict(ctx0, chi2_3gl_095=r * r))
            res = E.corre_ccm(cx, W / ("ccm_cov_x%d" % f) / ("directo_ccm_r%d.json" % i),
                              ["--c25-congelado", str(c25)] + vista(f))
            if res["ccm"] and res["ccm"]["seleccion"]["elegido"] is not None:
                primero[f] = "E%d" % i
                break
    casos = []
    for esc_fin in ("E0", "E1", "E2", None):
        f = next((g for g in sorted(primero) if primero[g] == esc_fin), None)
        ok("CCM · el barrido encuentra un caso que acaba en %s" % (esc_fin or "FALLIDA"), f is not None, primero)
        if f is not None:
            casos.append((f, "OK" if esc_fin else "FALLIDA", esc_fin))
    for f, ver, esc_fin in casos:
        args = vista(f)
        t0 = time.time()
        r = E.escalera_ccm(lib_ok, c25, E.CCM / "contexto_fijo.json", W / ("ccm_cov_x%d" % f) / "escalera", args)
        pasos = [p["escalon"] for p in r["pasos"]]
        esperados = ["E0", "E1", "E2"][:(["E0", "E1", "E2"].index(esc_fin) + 1) if esc_fin else 3]
        ok("CCM · covarianza ×%d → %s %s, escalones %s" % (f, ver, esc_fin or "", esperados),
           r["veredicto"] == ver and pasos == esperados and (r["vigente"] or {}).get("escalon") == esc_fin,
           "%s %s · %.0f s" % (r["veredicto"], pasos, time.time() - t0))
        if esc_fin == "E2" or ver == "FALLIDA":
            rr = [round(p["r_sigma"], 3) for p in r["pasos"]]
            ok("CCM · r en orden 2,795 → 1,96 → 1, sin saltos (×%d)" % f, rr == [2.795, 1.96, 1.0], rr)
            c = json.loads((W / ("ccm_cov_x%d" % f) / "escalera" / "ccm_E2.json").read_text())
            cd = json.loads((W / ("ccm_cov_x%d" % f) / "directo_ccm_r2.json").read_text())
            ok("CCM · el mapa de E2 = el directo con r = 1 (misma selección y mismas reglas salvo R4)",
               abs(c["reglas"]["R4_margen"]["r_sigma"] - 1.0) < 1e-9 and c["seleccion"]["elegido"] == cd["seleccion"]["elegido"]
               and {k: v for k, v in c["reglas"].items() if k != "R4_margen"} == {k: v for k, v in cd["reglas"].items() if k != "R4_margen"})


# ------------------------------------------------------------------------------------------------ C2 y C3
def corre_llm(*args):
    r = subprocess.run([PY, str(E.LLM / "corre_llm.py")] + [str(a) for a in args], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def tanda(cond, prep, corr, respuestas, escalera2=None):
    if escalera2:
        r = subprocess.run([PY, str(P / "escalera.py"), "llm-tanda2", "--cond", cond, "--prep", str(prep), "--escalera",
                            str(escalera2), "--salida", str(corr), "--modo", "seco", "--respuestas", str(respuestas)],
                           capture_output=True, text=True)
        rc, err = r.returncode, r.stderr
    else:
        rc, _, err = corre_llm("llama", "--cond", cond, "--prep", prep, "--salida", corr, "--modo", "seco",
                               "--respuestas", respuestas)
    if rc == 0 and not E.fallos_transporte(corr):
        corre_llm("valida", "--cond", cond, "--prep", prep, "--corrida", corr)
        if not escalera2:
            corre_llm("consenso", "--cond", cond, "--prep", prep, "--corrida", corr)
    return rc, err


def prueba_llm(W):
    S = W / "llm_sint"
    subprocess.run([PY, str(E.LLM / "pruebas" / "sintetico.py"), str(S)], check=True, capture_output=True)
    rc, _, err = corre_llm("prepara-c2", "--vista", S / "vista_D2-A.jsonl", "--validacion", S / "vista_D3.jsonl",
                           "--salida", W / "prep_C2")
    ok("LLM · prepara-c2 sintético", rc == 0, err[-200:])
    rc, _, err = corre_llm("prepara-c3", "--ccm", S / "ccm_sintetico.json", "--salida", W / "prep_C3")
    ok("LLM · prepara-c3 sintético", rc == 0, err[-200:])
    # cuatro respuestas de cinco: la quinta «no llega» (transporte) en el modo seco
    faltan = S / "respuestas_C2" / "cuatro_de_cinco"
    faltan.mkdir()
    for k in range(1, 5):
        shutil.copy(S / "respuestas_C2" / "consenso" / ("llamada_%d.txt" % k), faltan)
    C = W / "corridas"
    for cond in ("C2", "C3"):
        prep = W / ("prep_" + cond)
        R = S / ("respuestas_" + cond)
        # E0 con consenso → OK, la tanda 2 se niega
        tanda(cond, prep, C / (cond + "_buena"), R / "consenso")
        r = E.escalera_llm(cond, prep, [C / (cond + "_buena")], None, W / ("esc_" + cond + "_buena"))
        ok("%s · E0 con 5 válidas → OK en E0" % cond, r["veredicto"] == "OK" and r["vigente"]["escalon"] == "E0", r["motivo"])
        rc, err = tanda(cond, prep, C / (cond + "_t2_no"), R / "consenso", W / ("esc_" + cond + "_buena") / ("ESCALERA_%s.json" % cond))
        ok("%s · la tanda 2 se niega si E0 salió" % cond, rc != 0 and "sólo se lanza en E1" in err, err.strip()[-120:])
        # E0 sin consenso → PENDIENTE_E1 → tanda 2 (semillas 6…10) → consenso 8 de 10
        tanda(cond, prep, C / (cond + "_tres"), R / "tres_validas")
        r = E.escalera_llm(cond, prep, [C / (cond + "_tres")], None, W / ("esc_" + cond))
        ok("%s · 3 válidas de 5 → PENDIENTE_E1" % cond, r["veredicto"] == "PENDIENTE_E1", r["motivo"])
        rc, err = tanda(cond, prep, C / (cond + "_t2"), R / "consenso", W / ("esc_" + cond) / ("ESCALERA_%s.json" % cond))
        info = json.loads((C / (cond + "_t2") / "corrida.json").read_text()) if rc == 0 else {}
        CL, _ = E._llm()
        ok("%s · la tanda 2 usa las semillas base+6…10" % cond,
           rc == 0 and info.get("semillas") == [CL.SEMILLA_LLAMADAS + 5 + k for k in range(1, 6)], err.strip()[-150:])
        r = E.escalera_llm(cond, prep, [C / (cond + "_tres")], [C / (cond + "_t2")], W / ("esc_" + cond))
        con = json.loads((W / ("esc_" + cond) / "conjunto_E1" / "consenso.json").read_text())
        ok("%s · E1: 8 válidas de 10, consenso con k = 8" % cond, con.get("k_min") == 8 and len(con.get("validas", [])) == 8
           and r["veredicto"] in ("OK", "FALLIDA"), (r["veredicto"], r["motivo"]))
        # recuento independiente: con 8 válidas y k = 8, se acepta lo que aceptan TODAS
        _, L = E._llm()
        objs = {}
        for c, off in ((C / (cond + "_tres"), 0), (C / (cond + "_t2"), 5)):
            v = json.loads((c / "validacion.json").read_text())
            for x in v["resultados"]:
                if x["codigo"] == "OK":
                    objs[x["k"] + off] = L.parsea((c / ("llamada_%d.txt" % x["k"])).read_text())[0]
        if cond == "C2":
            caja = json.loads((prep / "caja_probada.json").read_text())
            d3 = L.lee_jsonl(S / "vista_D3.jsonl")
            manual = sum(all(L.decide_c2(o, {v: x[v] for v in L.VARS_C2}, caja)["acepta"] for o in objs.values()) for x in d3)
            ok("C2 · E1: aceptados en D3 = recuento independiente (todas las 8)",
               con["estado"] == "OK" and con["rejillas"]["D3"]["aceptados_consenso"] == manual, manual)
        else:
            ccm = L.carga_ccm(S / "ccm_sintetico.json")
            reg = [L.celdas_c3(o, ccm["rejilla_obj"])[0] for o in objs.values()]
            manual = set.intersection(*[set(x) for x in reg])
            pol = json.loads((W / ("esc_" + cond) / "conjunto_E1" / "politica_consenso_C3.json").read_text()) \
                if con["estado"] == "OK" else {"region": []}
            ok("C3 · E1: la región de consenso cabe en la intersección de las 8 regiones",
               con["estado"] != "OK" or {tuple(c) for c in pol["region"]} <= manual, (con["estado"], len(manual)))
        ok("%s · el libro dice OK/FALLIDA según el consenso de las 10, sin mirar otra cosa" % cond,
           (r["veredicto"] == "OK") == E.con_consenso(cond, con)[0])
        # una tanda 2 que repite las semillas de la 1 (no son llamadas nuevas) → error
        rc, _, _ = corre_llm("llama", "--cond", cond, "--prep", prep, "--salida", C / (cond + "_t2_mismas"), "--modo", "seco",
                             "--respuestas", R / "consenso")
        corre_llm("valida", "--cond", cond, "--prep", prep, "--corrida", C / (cond + "_t2_mismas"))
        r, e = lanza(E.escalera_llm, cond, prep, [C / (cond + "_tres")], [C / (cond + "_t2_mismas")], W / ("esc_" + cond + "_mismas"))
        ok("%s · una tanda 2 con las semillas de la 1 se rechaza" % cond, e is not None and "semillas" in str(e), str(e)[-120:])
    # transporte (C2): 4 de 5 con texto → anulada → repetir, repetir, no ejecutada
    prep = W / "prep_C2"
    for i in range(3):
        tanda("C2", prep, C / ("C2_transp_%d" % i), faltan)
    r = E.escalera_llm("C2", prep, [C / "C2_transp_0"], None, W / "esc_transp_1")
    ok("transporte · una llamada sin texto anula la tanda → REPETIR (1 de 2), sin validar nada",
       r["veredicto"] == "REPETIR_TANDA_TRANSPORTE" and not (C / "C2_transp_0" / "validacion.json").exists(), r["motivo"])
    r = E.escalera_llm("C2", prep, [C / "C2_transp_0", C / "C2_transp_1"], None, W / "esc_transp_2")
    ok("transporte · segunda anulada → REPETIR (2 de 2)", r["veredicto"] == "REPETIR_TANDA_TRANSPORTE" and "2 de 2" in r["motivo"])
    r = E.escalera_llm("C2", prep, [C / "C2_transp_0", C / "C2_transp_1", C / "C2_transp_2"], None, W / "esc_transp_3")
    ok("transporte · tercera anulada → NO_EJECUTADA_TRANSPORTE (no FALLIDA)", r["veredicto"] == "NO_EJECUTADA_TRANSPORTE")
    r = E.escalera_llm("C2", prep, [C / "C2_transp_0", C / "C2_buena"], None, W / "esc_transp_luego_bien")
    ok("transporte · anulada y repetida bien → cuenta la repetición", r["veredicto"] == "OK")
    r, e = lanza(E.escalera_llm, "C2", prep, [C / "C2_buena", C / "C2_tres"], None, W / "esc_repite_valida")
    ok("transporte · una tanda sin fallo de transporte no se puede repetir", e is not None)
    # regla nueva: consenso que no acepta ninguna celda de la densa = sin consenso
    falso = {"estado": "OK", "rejillas": {"densa": {"aceptados_consenso": 0}, "D3": {"aceptados_consenso": 0}}}
    ok("regla nueva · C2 con 0 celdas densas aceptadas = sin consenso", E.con_consenso("C2", falso)[0] is False)
    r, e = lanza(E.con_consenso, "C2", {"estado": "OK", "otra_forma": 1})
    ok("formato desconocido de consenso.json → error, no veredicto", e is not None)


def main():
    sello = time.strftime("%Y%m%d_%H%M%S")
    W = P / "prueba_sintetica" / sello
    W.mkdir(parents=True)
    t0 = time.time()
    esc_real = prueba_c25(W)
    prueba_ccm(W, esc_real)
    prueba_llm(W)
    n = sum(r["pasa"] for r in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"hecho": E.hora(), "pasan": n, "total": len(RES), "segundos": round(time.time() - t0),
                                                 "escalera_py_sha256": E.sha(P / "escalera.py"), "pruebas": RES},
                                                indent=1, ensure_ascii=False))
    print("%d de %d pasan · %s · %.0f s" % (n, len(RES), W, time.time() - t0))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
