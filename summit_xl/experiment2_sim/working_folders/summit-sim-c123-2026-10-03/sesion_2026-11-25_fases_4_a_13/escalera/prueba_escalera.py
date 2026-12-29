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


# ------------------------------------------------------------------------------------------------ arreglos del 26-nov
def _puerto_libre():
    import socket
    s = socket.socket(); s.bind(("127.0.0.1", 0)); p = s.getsockname()[1]; s.close()
    return p


def _tanda_prueba(cond, prep, corr, respuestas, cfg, puerto, escalera2=None):
    """Una tanda por el arnés de verdad en modo prueba contra servidor_falso.py en 127.0.0.1 (sin modelo, sin red)."""
    pet = Path(str(corr) + "_peticiones.jsonl")
    srv = subprocess.Popen([PY, str(E.LLM / "pruebas" / "servidor_falso.py"), str(respuestas), str(puerto), str(pet)])
    try:
        time.sleep(0.8)
        if escalera2:
            r = subprocess.run([PY, str(P / "escalera.py"), "llm-tanda2", "--cond", cond, "--prep", str(prep), "--escalera",
                                str(escalera2), "--salida", str(corr), "--modo", "prueba", "--config", str(cfg)],
                               capture_output=True, text=True)
            rc, err = r.returncode, r.stderr
        else:
            rc, _, err = corre_llm("llama", "--cond", cond, "--prep", prep, "--salida", corr, "--modo", "prueba", "--config", cfg)
    finally:
        srv.terminate(); srv.wait()
    if rc == 0 and not E.fallos_transporte(corr):
        corre_llm("valida", "--cond", cond, "--prep", prep, "--corrida", corr)
        if not escalera2:
            corre_llm("consenso", "--cond", cond, "--prep", prep, "--corrida", corr)
    cuerpos = [json.loads(l) for l in pet.read_text().splitlines()] if pet.exists() else []
    return rc, err, cuerpos


def prueba_sin_semilla(W):
    """Arreglo 1 (26-nov): con un proveedor sin semilla (Bedrock: «_llm_semilla»: false), la fusión de E1 acepta las 10
    respuestas, lo declara en el libro y en consenso.json, y la regla sigue siendo 8 de 10."""
    S = W / "llm_sint"
    C = W / "corridas_sin_semilla"
    puerto = _puerto_libre()
    c = json.loads((E.LLM / "pruebas" / "config_prueba_local.json").read_text())
    c["url"] = "http://127.0.0.1:%d/v1/chat/completions" % puerto
    c["_llm_semilla"] = False                      # como la plantilla de Bedrock
    cfg = W / "config_prueba_sin_semilla.json"
    cfg.write_text(json.dumps(c, indent=1))
    for cond in ("C2", "C3"):
        prep = W / ("prep_" + cond)
        R = S / ("respuestas_" + cond)
        rc, err, b1 = _tanda_prueba(cond, prep, C / (cond + "_t1"), R / "tres_validas", cfg, puerto)
        i1 = json.loads((C / (cond + "_t1") / "corrida.json").read_text()) if rc == 0 else {}
        ok("sin semilla · %s · tanda 1 por el arnés (modo prueba, 127.0.0.1): 5 peticiones sin «seed»" % cond,
           rc == 0 and len(b1) == 5 and all("seed" not in b for b in b1) and i1.get("semillas") == [None] * 5,
           err.strip()[-150:])
        r = E.escalera_llm(cond, prep, [C / (cond + "_t1")], None, W / ("esc_sin_semilla_" + cond))
        ok("sin semilla · %s · 3 válidas de 5 → PENDIENTE_E1" % cond, r["veredicto"] == "PENDIENTE_E1", r["motivo"])
        lib = W / ("esc_sin_semilla_" + cond) / ("ESCALERA_%s.json" % cond)
        rc, err, b2 = _tanda_prueba(cond, prep, C / (cond + "_t2"), R / "consenso", cfg, puerto, escalera2=lib)
        ok("sin semilla · %s · tanda 2 (llm-tanda2) sin «seed» y con los mismos mensajes" % cond,
           rc == 0 and len(b2) == 5 and all("seed" not in b for b in b2) and all(b["messages"] == b1[0]["messages"] for b in b2),
           err.strip()[-150:])
        r, e = lanza(E.escalera_llm, cond, prep, [C / (cond + "_t1")], [C / (cond + "_t2")], W / ("esc_sin_semilla_" + cond))
        con = json.loads((W / ("esc_sin_semilla_" + cond) / "conjunto_E1" / "consenso.json").read_text()) if e is None else {}
        libro = json.loads(lib.read_text())
        ok("sin semilla · %s · E1 se fusiona (antes: error «semillas de la tanda 1»): 8 válidas de 10, k = 8, n = 10" % cond,
           e is None and con.get("k_min") == 8 and con.get("n") == 10 and len(con.get("validas", [])) == 8
           and r["veredicto"] in ("OK", "FALLIDA"), str(e)[-150:] if e else (r["veredicto"], r["motivo"]))
        ok("sin semilla · %s · se declara en el libro y en consenso.json" % cond,
           e is None and libro.get("semillas", {}).get("modo") == "sin semilla"
           and (con.get("semillas") or {}).get("modo") == "sin semilla"
           and libro["pasos"][-1].get("semillas") == "sin semilla", libro.get("semillas"))
        ok("sin semilla · %s · el veredicto sale del consenso de las 10, sin otra regla" % cond,
           e is None and (r["veredicto"] == "OK") == E.con_consenso(cond, con)[0])
        # la misma corrida como tanda 1 y tanda 2 → no son 5 llamadas nuevas
        r, e = lanza(E.escalera_llm, cond, prep, [C / (cond + "_t1")], [C / (cond + "_t1")], W / ("esc_sin_semilla_misma_" + cond))
        ok("sin semilla · %s · la tanda 1 repetida como tanda 2 se rechaza" % cond,
           e is not None and "NUEVAS" in str(e), str(e)[-150:])
    # mezcla: tanda 1 sin semilla (prueba) y tanda 2 con semilla (seco) → error
    r, e = lanza(E.escalera_llm, "C2", W / "prep_C2", [C / "C2_t1"], [W / "corridas" / "C2_t2"], W / "esc_sin_semilla_mezcla")
    ok("sin semilla · una tanda sin semilla y otra con semilla se rechaza", e is not None and "semilla" in str(e), str(e)[-150:])


def prueba_vistas_v2(W):
    """Arreglo 2 (26-nov): «/vistas/» sigue vetado salvo los ficheros exactos de la v2 para su uso (C2: sólo D2-A).
    Sólo se pasan rutas: nada abre ni lee las vistas (resolve + is_file)."""
    V = E.VISTAS_V2
    d2a, d2b, d3 = V / "vista_D2-A.jsonl", V / "vista_D2-B.jsonl", V / "vista_D3.jsonl"
    CL, _ = E._llm()

    def pasa(f, *a, **k):
        try:
            f(*a, **k)
            return True
        except (SystemExit, E.ErrorPrograma):
            return False
    ok("vistas · escalera admite D2-A de la v2 como entrada de C2", pasa(E.veta, d2a, uso="C2"))
    ok("vistas · escalera NO admite D3 ni D2-B como entrada de C2",
       not pasa(E.veta, d3, uso="C2") and not pasa(E.veta, d2b, uso="C2"))
    ok("vistas · escalera sin uso declarado sigue vetando la vista D2-A de la v2", not pasa(E.veta, d2a))
    ok("vistas · escalera C2.5 admite D2-A y D3 de la v2 cada una en su sitio, no cruzadas",
       pasa(E.veta, d2a, uso="c25_d2a") and pasa(E.veta, d3, uso="c25_d3")
       and not pasa(E.veta, d3, uso="c25_d2a") and not pasa(E.veta, d2b, uso="c25_d3"))
    ok("vistas · escalera ccm: --vista-d2a/--vista-d3 de la v2 pasan; una vista en otro argumento, no",
       pasa(E.veta_args_ccm, ["--vista-d2a", str(d2a), "--vista-d3", str(d3)])
       and not pasa(E.veta_args_ccm, ["--vista-d2a", str(d3)]) and not pasa(E.veta_args_ccm, ["--holguras", str(d2a)]))
    otra = W / "otra_recogida" / "vistas" / "vista_D2-A.jsonl"          # sintética: el mismo nombre en otra carpeta
    otra.parent.mkdir(parents=True)
    otra.write_text('{"id": "x"}\n')
    falsas = ["/x/sesion_2026-11-25_recogida_b1/vistas/vista_D2-A.jsonl",
              "/x/sesion_2026-11-26_recogida_v2/D4_x/vistas/vista_D2-A.jsonl", str(otra)]
    ok("vistas · escalera veta el mismo nombre en otra carpeta /vistas/ (25-nov, D4, otra)",
       not any(pasa(E.veta, f, uso="C2") for f in falsas))
    ok("vistas · corre_llm admite D2-A como entrada y D3 sólo como validación",
       pasa(CL.veta, d2a, uso="entrada_C2") and pasa(CL.veta, d3, uso="validacion_C2")
       and not pasa(CL.veta, d3, uso="entrada_C2") and not pasa(CL.veta, d2a, uso="validacion_C2")
       and not pasa(CL.veta, d2b, uso="entrada_C2") and not pasa(CL.veta, d2b, uso="validacion_C2"))
    ok("vistas · corre_llm veta ahora cualquier otra /vistas/ (antes no vetaba ninguna)",
       not any(pasa(CL.veta, f, uso="entrada_C2") for f in falsas) and not pasa(CL.veta, d2a))
    cwd = os.getcwd()
    try:
        os.chdir(str(V.parent))
        rel = not pasa(CL.veta, "vistas/vista_D2-B.jsonl") and not pasa(CL.veta, "vistas/vista_D2-B.jsonl", uso="entrada_C2")
    finally:
        os.chdir(cwd)
    ok("vistas · corre_llm: una ruta relativa a /vistas/ tampoco se cuela", rel)
    rc, _, err = corre_llm("prepara-c2", "--vista", otra, "--validacion", W / "llm_sint" / "vista_D3.jsonl", "--salida",
                           W / "prep_C2_vista_ajena")
    ok("vistas · prepara-c2 con una vista_D2-A de otra carpeta /vistas/ se niega sin escribir nada",
       rc != 0 and "vetada" in err and not (W / "prep_C2_vista_ajena").exists(), err.strip()[-150:])
    # escalera llm C2: la vista D2-A del manifiesto tiene que ser admitida y la misma que se preparó
    mal = W / "prep_C2_manifiesto_ajeno"
    shutil.copytree(W / "prep_C2", mal)
    m = json.loads((mal / "manifiesto.json").read_text())
    m["vista_D2A"]["ruta"] = str(otra)
    (mal / "manifiesto.json").write_text(json.dumps(m, indent=1))
    r, e = lanza(E.escalera_llm, "C2", mal, [W / "corridas" / "C2_buena"], None, W / "esc_manifiesto_ajeno")
    ok("vistas · escalera llm C2 se niega si la entrada del manifiesto es una vista no admitida", e is not None, str(e)[-150:])


def prueba_arreglos_menores(W):
    """Arreglos del 26-nov por la tarde (sesion_2026-11-26_recogida_v2/c2_preparado/ARREGLOS_MENORES.md). Sólo rutas
    sintéticas o el nombre exacto de la vista de la v2 (resolve + is_file, nada la abre)."""
    CL, _ = E._llm()
    V = E.VISTAS_V2
    d2a = V / "vista_D2-A.jsonl"

    def pasa(f, *a, **k):
        try:
            f(*a, **k)
            return True
        except (SystemExit, E.ErrorPrograma):
            return False
    # --- 1 · la entrada de C2 sólo por su ruta resuelta exacta; los vetos también sobre la ruta resuelta
    plano = W / "plano"; plano.mkdir()
    for n in ("vista_D2-A.jsonl", "vista_D3.jsonl"):
        (plano / n).write_text("")                                   # copias planas, vacías (como en la revisión)
    ok("menores 1 · una copia plana «plano/vista_D2-A.jsonl» ya NO pasa como entrada de C2 (corre_llm ni escalera)",
       not pasa(CL.veta, plano / "vista_D2-A.jsonl", uso="entrada_C2") and not pasa(E.veta, plano / "vista_D2-A.jsonl", uso="C2"))
    ok("menores 1 · una copia plana «plano/vista_D3.jsonl» ya NO pasa como validación",
       not pasa(CL.veta, plano / "vista_D3.jsonl", uso="validacion_C2"))
    rc, _, err = corre_llm("prepara-c2", "--vista", plano / "vista_D2-A.jsonl", "--validacion", plano / "vista_D3.jsonl",
                           "--salida", W / "prep_C2_plano")
    ok("menores 1 · prepara-c2 con la copia plana se niega sin escribir nada",
       rc != 0 and "vetada" in err and not (W / "prep_C2_plano").exists(), err.strip()[-150:])
    ok("menores 1 · la D2-A exacta de la v2 sigue pasando (corre_llm y escalera)",
       pasa(CL.veta, d2a, uso="entrada_C2") and pasa(E.veta, d2a, uso="C2"))
    enl = W / "enlace_neutro"; enl.mkdir()
    (enl / "a_v2.jsonl").symlink_to(d2a)                             # enlace a la ruta exacta: resuelta, es ella
    ok("menores 1 · un enlace de nombre neutro A la D2-A exacta pasa (la ruta resuelta es la admitida)",
       pasa(CL.veta, enl / "a_v2.jsonl", uso="entrada_C2") and pasa(E.veta, enl / "a_v2.jsonl", uso="C2"))
    humo = W / "x_humo"; humo.mkdir(); (humo / "f.jsonl").write_text("")
    (enl / "neutro.jsonl").symlink_to(humo / "f.jsonl")              # sintético: el veto está sólo en el destino
    ok("menores 1 · corre_llm.veta mira los vetos en la ruta RESUELTA: un enlace neutro hacia «humo» se veta",
       not pasa(CL.veta, enl / "neutro.jsonl") and not pasa(E.veta, enl / "neutro.jsonl"))
    (enl / "vista_D2-A.jsonl").symlink_to(humo / "f.jsonl")
    ok("menores 1 · un enlace llamado vista_D2-A.jsonl hacia otra cosa no pasa como entrada de C2",
       not pasa(CL.veta, enl / "vista_D2-A.jsonl", uso="entrada_C2") and not pasa(E.veta, enl / "vista_D2-A.jsonl", uso="C2"))
    # las vistas sintéticas (C2_VISTAS_SINTETICAS): sólo en pruebas, apuntadas, y modo real se niega
    man = json.loads((W / "prep_C2" / "manifiesto.json").read_text())
    ok("menores 1 · una preparación con vistas sintéticas lo apunta en el manifiesto",
       man.get("vistas_sinteticas") == str((W / "llm_sint").resolve()), man.get("vistas_sinteticas"))
    rc, _, err = corre_llm("llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corr_real_sint", "--modo", "real")
    ok("menores 1 · llama --modo real se niega con una preparación de vistas sintéticas, sin crear la corrida (sin red)",
       rc != 0 and "SINTÉTICAS" in err and not (W / "corr_real_sint").exists(), err.strip()[-150:])
    viejo = os.environ.pop(CL.ENV_SINTETICAS)
    try:
        ok("menores 1 · sin la variable, la vista sintética ya no pasa (ni en corre_llm ni en la escalera)",
           not pasa(CL.veta, W / "llm_sint" / "vista_D2-A.jsonl", uso="entrada_C2")
           and not pasa(E.veta, W / "llm_sint" / "vista_D2-A.jsonl", uso="C2"))
        os.environ[CL.ENV_SINTETICAS] = str(plano)
        ok("menores 1 · la variable no acepta una carpeta que no se llama «…sint…»",
           not pasa(CL.veta, plano / "vista_D2-A.jsonl", uso="entrada_C2"))
        os.environ[CL.ENV_SINTETICAS] = str(W / "otra_recogida_sint")
        ok("menores 1 · ni una carpeta con «recogida» en la ruta", not pasa(CL.vistas_admitidas, "entrada_C2"))
    finally:
        os.environ[CL.ENV_SINTETICAS] = viejo
    # --- 2 · un libro anterior no se pisa (la orden 13 reescribía el PENDIENTE_E1 de la orden 8)
    for cond in ("C2", "C3"):
        d = W / ("esc_" + cond)
        nuevo = json.loads((d / ("ESCALERA_%s.json" % cond)).read_text())
        previo = d / ("ESCALERA_%s_previo_1.json" % cond)
        pv = json.loads(previo.read_text()) if previo.exists() else {}
        ok("menores 2 · %s · la fusión E1 en la misma --salida conserva el PENDIENTE_E1 de E0 como _previo_1, con su sha" % cond,
           pv.get("veredicto") == "PENDIENTE_E1" and nuevo.get("veredicto") in ("OK", "FALLIDA")
           and nuevo.get("libro_previo", {}).get("sha256") == E.sha(previo), (pv.get("veredicto"), nuevo.get("veredicto")))
    d = W / "esc_transp_libro"
    E.escalera_llm("C2", W / "prep_C2", [W / "corridas" / "C2_transp_0"], None, d)
    E.escalera_llm("C2", W / "prep_C2", [W / "corridas" / "C2_transp_0", W / "corridas" / "C2_transp_1"], None, d)
    E.escalera_llm("C2", W / "prep_C2", [W / "corridas" / "C2_transp_0", W / "corridas" / "C2_transp_1"], None, d)
    ok("menores 2 · tres libros en la misma carpeta → _previo_1, _previo_2 y el vigente, ninguno pisado",
       sorted(x.name for x in d.glob("ESCALERA_C2*.json")) == ["ESCALERA_C2.json", "ESCALERA_C2_previo_1.json",
                                                               "ESCALERA_C2_previo_2.json"])
    # --- 3 · sin semilla: una llamada ERROR_ARNES sin id_llamada (regla de la tarde QUITADA el 26-nov 21:55: para)
    C = W / "corridas_sin_semilla"
    prep = W / "prep_C2"
    c1, c2 = C / "C2_t1", C / "C2_t2"

    def variante(nombre, cambia):
        dst = C / nombre
        shutil.copytree(c2, dst)
        cambia(dst)
        corre_llm("valida", "--cond", "C2", "--prep", prep, "--corrida", dst)
        return dst

    def error_arnes(dst, k=5):
        reg = json.loads((dst / ("llamada_%d.json" % k)).read_text())
        reg.update(estado="ERROR_ARNES", id_llamada=None, texto_sha256=None, finish_reason=None,
                   error="RuntimeError: sintético (el arnés se negó)")
        (dst / ("llamada_%d.json" % k)).write_text(json.dumps(reg, indent=1))
        (dst / ("llamada_%d.txt" % k)).unlink()
    # Cambio del 26-nov 21:55 (decisión de Adrián, c2c3_local/LISTO_LOCAL.md): se QUITA la regla de la tarde; una
    # ERROR_ARNES sin id_llamada vuelve a ser un fallo de la comprobación de «5 llamadas nuevas» (ErrorPrograma que para).
    ce = variante("C2_t2_error_arnes", error_arnes)
    malas, sem = E._misma_preparacion(c1, ce)
    ok("26nov-j · ERROR_ARNES sin id_llamada en la tanda 2: vuelve a fallar la comprobación de «5 llamadas nuevas»",
       bool(malas) and "sin_id_no_validas" not in sem, (malas, sem))

    def error_arnes_con_texto(dst, k=5):     # §1.T no la anula (hay texto): llega a la fusión, que tiene que PARAR
        reg = json.loads((dst / ("llamada_%d.json" % k)).read_text())
        reg.update(estado="ERROR_ARNES", id_llamada=None)
        (dst / ("llamada_%d.json" % k)).write_text(json.dumps(reg, indent=1))
    cet = variante("C2_t2_error_arnes_con_texto", error_arnes_con_texto)
    _, err = lanza(E.escalera_llm, "C2", prep, [c1], [cet], W / "esc_error_arnes_para")
    ok("26nov-j · y si llega a la fusión, la escalera PARA con ErrorPrograma (no la cuenta como no válida en el 8 de 10)",
       isinstance(err, E.ErrorPrograma) and "tanda 2 distinta" in str(err), err)
    r = E.escalera_llm("C2", prep, [c1], [ce], W / "esc_error_arnes")
    ok("menores 3 · la regla §1.T NO cambia: `escalera llm` sigue anulando esa tanda por transporte (sin texto, no OK)",
       r["veredicto"] == "REPETIR_TANDA_TRANSPORTE" and r.get("tanda") == 2, r["motivo"])

    def sin_id_con_texto(dst):
        reg = json.loads((dst / "llamada_4.json").read_text()); reg["id_llamada"] = None
        (dst / "llamada_4.json").write_text(json.dumps(reg, indent=1))
    malas, _ = E._misma_preparacion(c1, variante("C2_t2_sin_id_con_texto", sin_id_con_texto))
    ok("menores 3 · una llamada sin id PERO con texto sigue siendo un error (no se sabe si es nueva)", bool(malas), malas)

    def id_repetido(dst):
        a = json.loads((dst / "llamada_1.json").read_text())
        b = json.loads((dst / "llamada_2.json").read_text()); b["id_llamada"] = a["id_llamada"]
        (dst / "llamada_2.json").write_text(json.dumps(b, indent=1))
    malas, _ = E._misma_preparacion(c1, variante("C2_t2_id_repetido", id_repetido))
    ok("menores 3 · un id repetido dentro de la tanda 2 sigue siendo un error", bool(malas), malas)


def main():
    sello = time.strftime("%Y%m%d_%H%M%S")
    W = P / "prueba_sintetica" / sello
    W.mkdir(parents=True)
    t0 = time.time()
    _CL, _ = E._llm()
    os.environ[_CL.ENV_SINTETICAS] = str(W / "llm_sint")      # SÓLO PRUEBAS: las vistas sintéticas de prueba_llm
    esc_real = prueba_c25(W)
    prueba_ccm(W, esc_real)
    prueba_llm(W)
    prueba_sin_semilla(W)          # arreglo 1 del 26-nov
    prueba_vistas_v2(W)            # arreglo 2 del 26-nov
    prueba_arreglos_menores(W)     # arreglos menores del 26-nov por la tarde
    n = sum(r["pasa"] for r in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"hecho": E.hora(), "pasan": n, "total": len(RES), "segundos": round(time.time() - t0),
                                                 "escalera_py_sha256": E.sha(P / "escalera.py"), "pruebas": RES},
                                                indent=1, ensure_ascii=False))
    print("%d de %d pasan · %s · %.0f s" % (n, len(RES), W, time.time() - t0))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
