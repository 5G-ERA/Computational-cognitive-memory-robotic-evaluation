#!/usr/bin/env python3
"""Pruebas de corre_llm.py y llm_comun.py con datos SINTÉTICOS y sin modelo · 25-nov-2026.
  /usr/bin/python3 prueba_llm.py            → crea pruebas/corrida_<fecha>/ y escribe RESULTADO.json
Ninguna prueba llama a un modelo: «seco» no abre red; «prueba» habla con servidor_falso.py en 127.0.0.1."""
import json, os, socket, subprocess, sys, time
from pathlib import Path

P = Path(__file__).resolve().parent
LLM = P.parent
sys.path.insert(0, str(LLM))
import llm_comun as L  # noqa: E402
import corre_llm as C  # noqa: E402

PY = sys.executable
RES = []


def ok(nombre, cond, detalle=""):
    RES.append({"prueba": nombre, "pasa": bool(cond), "detalle": detalle})
    print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(detalle) if detalle else ""))


def corre(*args, espera=0):
    r = subprocess.run([PY, str(LLM / "corre_llm.py")] + [str(a) for a in args], capture_output=True, text=True)
    return r.returncode, r.stdout, r.stderr


def regla_a(W, S, ccm):
    """Regla A de C3 (27-nov-2026 11:23, Adrián): la región se recorta al mapa; sin rechazo por expansión; las demás
    comprobaciones, sobre la región recortada. Todo con mapas y salidas SINTÉTICOS."""
    rej = ccm["rejilla_obj"]
    sel = ccm["celdas_seleccionadas"]
    mapas = {"K": ccm, "U": L.carga_ccm(S / "ccm_u.json")}
    ok("A · EXPANSION_NO_SOPORTADA ya no es un código de C3 (queda en CODIGOS_C3_RETIRADOS)",
       "EXPANSION_NO_SOPORTADA" not in {c for c, _ in L.CODIGOS_C3}
       and [c for c, _ in L.CODIGOS_C3_RETIRADOS] == ["EXPANSION_NO_SOPORTADA"])
    ok("A · la rejilla del mapa lleva sus celdas seleccionadas; una rejilla sin mapa, ninguna",
       rej.seleccionadas == frozenset(sel) and L.Rejilla().seleccionadas is None)
    D = S / "respuestas_C3" / "recortadas"
    esp = json.loads((D / "esperados.json").read_text())
    for nombre, e in sorted(esp.items()):
        m = mapas[e["mapa"]]
        texto = (D / ("%s.txt" % nombre)).read_text()
        v, _ = C.valida_uno("C3", texto, m)
        o = json.loads(texto)
        R0 = L.rasteriza(o["region"], m["rejilla_obj"])
        n_fuera = len(R0 - m["celdas_seleccionadas"])
        rec = "%d de %d" % (n_fuera, len(R0))
        if e["codigo"] == "OK":
            ok("A · %s (mapa %s): pasa recortada, «recorte: %s» = recuento independiente" % (nombre, e["mapa"], rec),
               v["codigo"] == "OK" and v["detalle"]["recorte"] == rec and n_fuera > 0
               and v["detalle"]["n_region"] == len(R0) - n_fuera, (v["codigo"], v["motivo"], v["detalle"]))
        else:
            ok("A · %s (mapa %s): recortada (%s) y rechazada por %s, con el recorte en el motivo" % (nombre, e["mapa"], rec,
                                                                                                  e["codigo"]),
               v["codigo"] == e["codigo"] and ("(recorte: %s)" % rec) in (v["motivo"] or "") and n_fuera > 0,
               (v["codigo"], v["motivo"]))
    f = {n: json.loads((D / ("%s.txt" % n)).read_text()) for n in ("caja_3pc", "caja_13pc")}
    pc = {}
    for n, o in f.items():
        R0 = L.rasteriza(o["region"], rej)
        pc[n] = 100.0 * len(R0 - sel) / len(R0)
    ok("A · las dos cajas se salen del componente oblicuo K1 un 3 % y un 13 %",
       2.5 <= pc["caja_3pc"] <= 3.5 and 12.5 <= pc["caja_13pc"] <= 13.5, {k: round(x, 2) for k, x in pc.items()})
    o = f["caja_13pc"]
    R0, Rb0, X0, Ab0 = (L.rasteriza(o[k], rej) for k in ("region", "robust_subregion", "crossing_switch", "abort_when"))
    Rm = R0 & sel
    ok("A · celdas_c3 con el mapa = (región ∩ seleccionadas, robusta ∩ R, (cruce ∩ R) − aborto, aborto sin recortar)",
       L.celdas_c3(o, rej) == (Rm, Rb0 & Rm, (X0 & Rm) - Ab0, Ab0) and L.celdas_c3(o, rej, sel) == L.celdas_c3(o, rej))
    ok("A · celdas_c3 sin mapa (rejilla sin seleccionadas) no recorta", L.celdas_c3(o, L.Rejilla())[0] == R0)
    cel = L.celdas_c3(o, rej)
    est = [rej.estado(c) for c in rej.celdas()]
    ok("A · decide_c3 en la celda = decide_c3 con las máscaras precalculadas, en las 68 921 celdas",
       all(L.decide_c3(o, s, rej) == L.decide_c3(o, s, rej, cel) for s in est))
    o2 = dict(o, crossing_switch={"const": True})
    fuera = min(R0 - sel)
    ok("A · una celda de la caja fuera del mapa, con crossing_switch cierto, no cruza (target); sin mapa cruzaría",
       L.decide_c3(o2, rej.estado(fuera), rej)["accion"] == "target"
       and L.decide_c3(o2, rej.estado(fuera), L.Rejilla())["accion"] == "cross")
    v, _ = C.valida_uno("C3", json.dumps(dict(o, region={"box": {"est_d": [0.40, 1.20], "est_l": [-0.2, 0.2],
                                                                   "est_theta": [-20, 20]}})), ccm)
    ok("A · la rejilla entera ya no es EXPANSION_NO_SOPORTADA: se recorta a K1 y la para lo que queda de K1 "
       "(d 0,46–0,48 no alcanzables → NO_ALCANZABLE)",
       v["codigo"] == "NO_ALCANZABLE" and "(recorte: %d de 68921)" % (68921 - len(sel)) in v["motivo"],
       (v["codigo"], v["motivo"]))
    # --- de punta a punta en seco: 5 cajas que se salen → valida → consenso → política con su recorte → ida y vuelta
    cs = W / "corridas" / "C3_recorte"
    corre("llama", "--cond", "C3", "--prep", W / "prep_C3", "--salida", cs, "--modo", "seco",
          "--respuestas", S / "respuestas_C3" / "recorte_consenso")
    rc, out, err = corre("valida", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", cs)
    imp = json.loads(out.strip().splitlines()[-1]) if rc == 0 else {}
    ok("A · valida (C3) imprime códigos, motivos y recorte: 5 válidas, las 5 recortadas",
       imp.get("validas") == [1, 2, 3, 4, 5] and len(imp.get("motivos", [])) == 5
       and all(r and not r.startswith("0 de") for r in imp.get("recorte", [])), (imp, err[-200:]))
    rc, out, err = corre("consenso", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", cs)
    con = json.loads((cs / "consenso.json").read_text()) if rc == 0 else {}
    ok("A · consenso de las 5 recortadas: OK, conexo y dentro de los seleccionados", con.get("estado") == "OK"
       and con["comprobaciones"]["conexa"] and con["comprobaciones"]["dentro_de_seleccionados"], (con.get("estado"), err[-200:]))
    if con.get("estado") == "OK":
        pol = json.loads((cs / "politica_consenso_C3.json").read_text())
        objs = C.validas_de("C3", W / "prep_C3", cs, ccm)
        R = [L.rasteriza(x["region"], rej) & sel for x in objs.values()]
        votos = {c for c in set().union(*R) if sum(c in r for r in R) >= 4}
        comp = next(set(cc) for cc in L.componentes(votos, rej) if rej.indice(pol["objetivo"]) in cc)
        ok("A · región de consenso = recuento independiente sobre las regiones recortadas",
           comp == {tuple(c) for c in pol["region"]} and votos - sel == set(), len(comp))
        ok("A · la política congelada lleva las celdas seleccionadas y su sha",
           {tuple(c) for c in pol.get("seleccionadas_mapa", [])} == set(sel)
           and pol.get("seleccionadas_mapa_sha256") == L.sha256_bytes(L.canon(sorted(sel)).encode()))
        P = L.ConsensoC3.desde_json(pol, verifica=True)
        ok("A · ida y vuelta: desde_json(verifica) rehace las mismas celdas con el recorte del fichero",
           P.rej.seleccionadas == frozenset(sel) and P.region == {tuple(c) for c in pol["region"]})
        pr = L.ConsensoC3(objs, rej, 4).a_json()
        ok("A · la política rehecha con la rejilla del mapa = la del fichero (lo que hace procedencia.recalcula)",
           json.dumps(pr, indent=1, ensure_ascii=False) == json.dumps(pol, indent=1, ensure_ascii=False))
        t = json.loads(json.dumps(pol)); t["seleccionadas_mapa"] = t["seleccionadas_mapa"][1:]
        try:
            L.ConsensoC3.desde_json(t); ok("A · seleccionadas_mapa tocadas (una celda menos) → no se carga", False)
        except ValueError:
            ok("A · seleccionadas_mapa tocadas (una celda menos) → no se carga", True)
        t = json.loads(json.dumps(pol)); del t["seleccionadas_mapa"]; del t["seleccionadas_mapa_sha256"]
        try:
            L.ConsensoC3.desde_json(t, verifica=True)
            ok("A · sin el recorte en el fichero, la ida y vuelta no casa → no se carga", False)
        except ValueError as e:
            ok("A · sin el recorte en el fichero, la ida y vuelta no casa → no se carga", "ida y vuelta" in str(e), str(e))
    # --- semilla base nueva sólo para C3 (LLM_SEMILLA_BASE_C3)
    env = dict(os.environ, **{C.ENV_SEMILLA_C3: "2026112790"})

    def corre_env(e, *args):
        r = subprocess.run([PY, str(LLM / "corre_llm.py")] + [str(a) for a in args], capture_output=True, text=True, env=e)
        return r.returncode, r.stdout, r.stderr
    rc, _, err = corre_env(env, "llama", "--cond", "C3", "--prep", W / "prep_C3", "--salida", W / "corridas" / "C3_semilla",
                           "--modo", "seco", "--respuestas", S / "respuestas_C3" / "recorte_consenso")
    info = json.loads((W / "corridas" / "C3_semilla" / "corrida.json").read_text()) if rc == 0 else {}
    ok("A · semilla: con LLM_SEMILLA_BASE_C3, C3 llama con base+1…5 y lo apunta en corrida.json",
       info.get("semillas") == [2026112790 + k for k in range(1, 6)]
       and (info.get("semilla_base_C3") or {}).get("valor") == 2026112790, (info.get("semillas"), err[-200:]))
    rc, _, err = corre_env(env, "llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corridas" / "C2_semilla",
                           "--modo", "seco", "--respuestas", S / "respuestas_C2" / "consenso")
    ok("A · semilla: con la variable, C2 se niega (C2 no cambia)", rc != 0 and C.ENV_SEMILLA_C3 in err
       and not (W / "corridas" / "C2_semilla").exists(), err[-200:])
    rc, _, err = corre_env(dict(os.environ, **{C.ENV_SEMILLA_C3: "2026112595"}), "llama", "--cond", "C3", "--prep",
                           W / "prep_C3", "--salida", W / "corridas" / "C3_solapa", "--modo", "seco", "--respuestas",
                           S / "respuestas_C3" / "recorte_consenso")
    ok("A · semilla: una base que se solapa con las 10 viejas se niega", rc != 0 and "solapa" in err, err[-200:])
    cp = json.loads((P_DIR / "config_prueba_local.json").read_text())
    fsin = W / "config_prueba_sin_base.json"; fsin.write_text(json.dumps(cp))
    fcon = W / "config_prueba_con_base.json"; fcon.write_text(json.dumps(dict(cp, _llm_semilla_base=2026112790)))
    rc, _, err = corre_env(env, "llama", "--cond", "C3", "--prep", W / "prep_C3", "--salida", W / "corridas" / "C3_p1",
                           "--modo", "prueba", "--config", fsin)
    ok("A · semilla: con la variable y una configuración sin _llm_semilla_base → se niega sin crear nada",
       rc != 0 and "_llm_semilla_base" in err and not (W / "corridas" / "C3_p1").exists(), err[-200:])
    e0 = {k: v for k, v in os.environ.items() if k != C.ENV_SEMILLA_C3}
    rc, _, err = corre_env(e0, "llama", "--cond", "C3", "--prep", W / "prep_C3", "--salida", W / "corridas" / "C3_p2",
                           "--modo", "prueba", "--config", fcon)
    ok("A · semilla: una configuración con _llm_semilla_base sin la variable → se niega sin crear nada",
       rc != 0 and C.ENV_SEMILLA_C3 in err and not (W / "corridas" / "C3_p2").exists(), err[-200:])


P_DIR = P


def main():
    sello = time.strftime("%Y%m%d_%H%M%S")
    W = P / ("corrida_" + sello)
    S = W / "sint"
    subprocess.run([PY, str(P / "sintetico.py"), str(S)], check=True, capture_output=True)
    os.environ[C.ENV_SINTETICAS] = str(S)     # SÓLO PRUEBAS (26-nov por la tarde): la entrada de C2 ya sólo se admite por
    #                                           su ruta exacta; esto añade las vistas sintéticas de S (ARREGLOS_MENORES.md)

    # --- C2: preparación con el conjunto completo
    rc, out, err = corre("prepara-c2", "--vista", S / "vista_D2-A.jsonl", "--validacion", S / "vista_D3.jsonl",
                         "--salida", W / "prep_C2")
    ok("prepara-c2 corre", rc == 0, err.strip()[-200:])
    j = json.loads(out.strip().splitlines()[-1]) if rc == 0 else {}
    ok("prepara-c2: 320 registros caben enteros", j.get("cabe_completo") and j.get("n_entrada") == 320, j.get("tokens_estimados"))
    us = (W / "prep_C2" / "usuario.txt").read_text()
    ok("C2: el usuario no nombra nada de C2.5 ni del mapa", not any(x in us.lower() for x in ("classifier", "concept map", "region map", "c2.5")))
    ok("C2: 321 líneas de CSV (cabecera + 320)", sum(1 for l in us.splitlines() if l.startswith("sint") or l.startswith("id,")) == 321)
    # O3 (REVISION_I161_I162): C2 no ve la categoría 4 «alignment timeout» (ni la 10); el resto de §5.2 sí
    lineas_cat = [l for l in us.splitlines() if l.startswith("- ") and l[2:3].isdigit()]
    num_cat = sorted(int(l[2:].split(":")[0]) for l in lineas_cat)
    ok("O3 · C2: sin la categoría 4 ni la 10; «alignment» no sale en lo que ve C2",
       num_cat == [1, 2, 3, 5, 6, 7, 8, 9] and "alignment" not in us.lower() and
       "alignment" not in (W / "prep_C2" / "sistema.txt").read_text().lower(), num_cat)
    # O5: sin velocidades en el diccionario, en la cabecera, en las filas ni en entrada.jsonl
    cab = next(l for l in us.splitlines() if l.startswith("id,"))
    ent = L.lee_jsonl(W / "prep_C2" / "entrada.jsonl")
    ok("O5 · C2: sin approach_velocity / angular_velocity (diccionario, cabecera, filas de 12 campos, entrada.jsonl)",
       cab == ",".join(C.COLUMNAS) and len(C.COLUMNAS) == 12 and not any(v in us for v in L.FUERA_DE_C2)
       and "odometry" not in us
       and all(len(l.split(",")) == 12 for l in us.splitlines() if l.startswith("sint"))
       and all(set(r) == set(C.CLAVES_ENTRADA_C2) for r in ent) and len(L.VARS_C2) == 9, cab)
    ok("O1 · C2: el prompt dice que tras la posición objetivo se decide en el instante de decisión",
       "the robot is put at the target position and the trial starts again from there; the next decision is taken at "
       "the decision instant" in (W / "prep_C2" / "sistema.txt").read_text() and C.INSTANTE_EN in us)
    rc, _, err = corre("prepara-c2", "--vista", S / "vista_D2-A.jsonl", "--validacion", S / "vista_D3.jsonl", "--salida", W / "prep_C2")
    ok("prepara-c2 no sobrescribe", rc != 0)
    rc, _, err = corre("prepara-c2", "--vista", S / "vista_D2-A.jsonl", "--validacion", S / "vista_D3.jsonl", "--salida", W / "prep_D4")
    ok("se niega con «d4» en la ruta", rc != 0 and "vetada" in err)

    # --- C2: muestreo de §9.2 forzado (contexto pequeño), determinista
    pubs = []
    for n in (1, 2):
        rc, out, err = corre("prepara-c2", "--vista", S / "vista_D2-A.jsonl", "--validacion", S / "vista_D3.jsonl",
                             "--salida", W / ("prep_C2_muestreo_%d" % n), "--contexto", 70000, "--salida-max", 65536)
        pubs.append(json.loads((W / ("prep_C2_muestreo_%d" % n) / "entrada_publicada.json").read_text()) if rc == 0 else {})
    p1 = pubs[0]
    ok("§9.2: con contexto pequeño se estratifica", p1.get("cabe_completo") is False and p1.get("semilla") == C.SEMILLA_MUESTREO,
       p1.get("estratos"))
    ok("§9.2: mismo resultado dos veces (ids y orden)", pubs[0].get("ids_en_orden") == pubs[1].get("ids_en_orden") and pubs[0].get("ids_en_orden"))
    ok("§9.2: ningún estrato pasa de su cuota", all(v["tomados"] <= v["cuota"] for v in (p1.get("estratos") or {}).values()))

    # --- C2: validador, una salida mala por cada código de §9.5
    ctx = C.contexto_c2(W / "prep_C2")
    for f in sorted((S / "respuestas_C2" / "malas").glob("*.txt")):
        v, _ = C.valida_uno("C2", f.read_text(), ctx)
        ok("C2 rechaza %s" % f.stem, v["codigo"] == f.stem, "%s: %s" % (v["codigo"], v["motivo"]))
    for f in sorted((S / "respuestas_C2" / "consenso").glob("*.txt")):
        v, _ = C.valida_uno("C2", f.read_text(), ctx)
        ok("C2 acepta %s" % f.name, v["codigo"] == "OK", v["via"] or v["motivo"])
    cods = {c for c, _ in L.CODIGOS_C2}
    ok("C2: cada código de rechazo tiene su prueba", cods <= {f.stem for f in (S / "respuestas_C2" / "malas").glob("*.txt")} | {"OK"})

    # --- C2: 5 llamadas en seco → valida → consenso → controles
    rc, out, err = corre("llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corridas" / "C2_seco",
                         "--modo", "seco", "--respuestas", S / "respuestas_C2" / "consenso")
    ok("C2 seco: 5 llamadas", rc == 0 and out.count('"estado": "OK"') == 5, err[-200:])
    rc, out, err = corre("llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corridas" / "C2_seco",
                         "--modo", "seco", "--respuestas", S / "respuestas_C2" / "consenso")
    ok("C2 seco: una corrida no se reanuda", rc != 0)
    corre("valida", "--cond", "C2", "--prep", W / "prep_C2", "--corrida", W / "corridas" / "C2_seco")
    t0 = time.time()
    rc, out, err = corre("consenso", "--cond", "C2", "--prep", W / "prep_C2", "--corrida", W / "corridas" / "C2_seco")
    con = json.loads((W / "corridas" / "C2_seco" / "consenso.json").read_text()) if rc == 0 else {}
    ok("C2 consenso OK con 5 válidas", con.get("estado") == "OK", "%.0f s" % (time.time() - t0))
    if con.get("estado") == "OK":
        g = con["rejillas"]
        ok("C2: rejilla densa = 41×41×41 estados", g["densa"]["estados"] == 68921)
        ok("C2: rejilla de validación = las 160 filas de D3", g["D3"]["estados"] == 160)
        # comprobación independiente del consenso en D3: recalcular a mano un estado
        objs = C.validas_de("C2", W / "prep_C2", W / "corridas" / "C2_seco", ctx)
        d3 = L.lee_jsonl(S / "vista_D3.jsonl")
        n_manual = 0
        for r in d3:
            s = {v: r[v] for v in L.VARS_C2}
            n_manual += sum(L.decide_c2(o, s, ctx["caja"])["acepta"] for o in objs.values()) >= 4
        ok("C2: consenso en D3 = recuento independiente", n_manual == g["D3"]["aceptados_consenso"], n_manual)
        ok("C2: consenso ⊆ lo que acepta la más permisiva", g["D3"]["aceptados_consenso"] <= max(g["D3"]["aceptados_por_llamada"].values()))
    rc, out, err = corre("controles", "--cond", "C2", "--prep", W / "prep_C2", "--corrida", W / "corridas" / "C2_seco")
    ctl = json.loads((W / "corridas" / "C2_seco" / "controles_22.json").read_text()) if rc == 0 else {}
    campos22 = ["provider_and_model_name", "model_version", "execution_date", "system_and_user_prompts",
                "temperature_and_sampling", "token_limits", "data_order", "number_of_calls", "output_schema",
                "validation_procedure", "invalid_output_handling", "consensus_procedure", "generated_policy_files"]
    ok("§22: los 13 campos en controles_22.json", all(k in ctl for k in campos22), [k for k in campos22 if k not in ctl])

    # --- C2: tres válidas de cinco → sin consenso
    corre("llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corridas" / "C2_tres", "--modo", "seco",
          "--respuestas", S / "respuestas_C2" / "tres_validas")
    corre("valida", "--cond", "C2", "--prep", W / "prep_C2", "--corrida", W / "corridas" / "C2_tres")
    corre("consenso", "--cond", "C2", "--prep", W / "prep_C2", "--corrida", W / "corridas" / "C2_tres")
    con = json.loads((W / "corridas" / "C2_tres" / "consenso.json").read_text())
    ok("C2: 3 válidas de 5 → SIN_CONSENSO", con.get("estado") == "SIN_CONSENSO", con.get("motivo"))

    # --- C3
    rc, out, err = corre("prepara-c3", "--ccm", S / "ccm_sintetico.json", "--salida", W / "prep_C3")
    ok("prepara-c3 corre", rc == 0, (out or err).strip()[-200:])
    us3 = (W / "prep_C3" / "usuario.txt").read_text()
    ok("C3: el usuario no lleva el componente no seleccionado K2", "Component K2" not in us3 and "Component K1" in us3)
    ok("C3: el usuario no lleva filas CSV de registros", "sintA0" not in us3)
    s3 = (W / "prep_C3" / "sistema.txt").read_text()
    ok("O1 · C3: recibe el mismo texto del instante que C2 y la misma frase tras la posición objetivo",
       C.INSTANTE_EN in us3 and "the robot is put at the target pose and the trial starts again from there; the next "
       "decision is taken at the decision instant" in s3 and "taken with the robot at the target" not in s3)
    ccm = L.carga_ccm(S / "ccm_sintetico.json")
    for f in sorted((S / "respuestas_C3" / "malas").glob("*.txt")):
        v, _ = C.valida_uno("C3", f.read_text(), ccm)
        ok("C3 rechaza %s" % f.stem, v["codigo"] == f.stem, "%s: %s" % (v["codigo"], v["motivo"]))
    for f in sorted((S / "respuestas_C3" / "consenso").glob("*.txt")):
        v, _ = C.valida_uno("C3", f.read_text(), ccm)
        ok("C3 acepta %s" % f.name, v["codigo"] == "OK", v["via"] or v["motivo"])
    cods3 = {c for c, _ in L.CODIGOS_C3}
    ok("C3: cada código de rechazo tiene su prueba", cods3 <= {f.stem for f in (S / "respuestas_C3" / "malas").glob("*.txt")})
    corre("llama", "--cond", "C3", "--prep", W / "prep_C3", "--salida", W / "corridas" / "C3_seco", "--modo", "seco",
          "--respuestas", S / "respuestas_C3" / "consenso")
    corre("valida", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", W / "corridas" / "C3_seco")
    rc, out, err = corre("consenso", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", W / "corridas" / "C3_seco")
    con = json.loads((W / "corridas" / "C3_seco" / "consenso.json").read_text()) if rc == 0 else {}
    ok("C3 consenso OK", con.get("estado") == "OK", err[-200:])
    if con.get("estado") == "OK":
        ok("C3 consenso: conexo, dentro de K1, alcanzable y con holgura", all(con["comprobaciones"].values()), con["comprobaciones"])
        pol = json.loads((W / "corridas" / "C3_seco" / "politica_consenso_C3.json").read_text())
        rej = ccm["rejilla_obj"]
        objs = C.validas_de("C3", W / "prep_C3", W / "corridas" / "C3_seco", ccm)
        R = [L.rasteriza(o["region"], rej) & ccm["celdas_seleccionadas"] for o in objs.values()]   # regla A: recortada
        manual = {c for c in set().union(*R) if sum(c in r for r in R) >= 4}
        ok("C3: región de consenso = recuento independiente de votos", manual == {tuple(c) for c in pol["region"]}, len(manual))
        ok("C3: el objetivo de consenso está en robusta ∩ cruce",
           tuple(rej.indice(pol["objetivo"])) in {tuple(c) for c in pol["robusta"]} & {tuple(c) for c in pol["acepta"]})
    rc, _, _ = corre("controles", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", W / "corridas" / "C3_seco")
    ok("C3 controles §22", rc == 0)
    corre("llama", "--cond", "C3", "--prep", W / "prep_C3", "--salida", W / "corridas" / "C3_tres", "--modo", "seco",
          "--respuestas", S / "respuestas_C3" / "tres_validas")
    corre("valida", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", W / "corridas" / "C3_tres")
    corre("consenso", "--cond", "C3", "--prep", W / "prep_C3", "--corrida", W / "corridas" / "C3_tres")
    con = json.loads((W / "corridas" / "C3_tres" / "consenso.json").read_text())
    ok("C3: 3 válidas de 5 → SIN_CONSENSO", con.get("estado") == "SIN_CONSENSO", con.get("motivo"))

    # --- I161/I162: la posición objetivo es optativa; la política sin ella es igual de válida (C2 y C3)
    for cond, prep in (("C2", W / "prep_C2"), ("C3", W / "prep_C3")):
        cs = W / "corridas" / (cond + "_sin_objetivo")
        corre("llama", "--cond", cond, "--prep", prep, "--salida", cs, "--modo", "seco",
              "--respuestas", S / ("respuestas_" + cond) / "sin_objetivo")
        corre("valida", "--cond", cond, "--prep", prep, "--corrida", cs)
        rc, _, err = corre("consenso", "--cond", cond, "--prep", prep, "--corrida", cs)
        val = json.loads((cs / "validacion.json").read_text())
        con = json.loads((cs / "consenso.json").read_text()) if rc == 0 else {}
        ok("%s sin posición objetivo: 5 de 5 válidas y consenso OK" % cond,
           val["validas"] == [1, 2, 3, 4, 5] and con.get("estado") == "OK", (val["validas"], con.get("estado"), err[-160:]))
        pol = json.loads((cs / ("politica_consenso_%s.json" % cond)).read_text()) if rc == 0 else {}
        if cond == "C3":
            ok("C3 sin posición objetivo: la política congelada no tiene objetivo y nunca pide posición",
               pol.get("objetivo", "x") is None and
               all(L.ConsensoC3.desde_json(pol).decide(s)["accion"] in ("cross", "abort")
                   for s in ({"est_d": 0.70, "est_l": 0.0, "est_theta": 0.0}, {"est_d": 0.66, "est_l": 0.15, "est_theta": 0.0},
                             {"est_d": 1.5, "est_l": 0.0, "est_theta": 0.0})))
        else:
            dec = [json.loads(x) for x in (cs / "decisiones_D3.jsonl").read_text().splitlines() if x.strip()]
            ok("C2 sin posición objetivo: en D3 sólo cross o abort, nunca target",
               bool(dec) and all(x["accion"] in ("cross", "abort") for x in dec),
               {a: sum(x["accion"] == a for x in dec) for a in ("cross", "abort", "target")})
    rc, _, err = corre("llama", "--cond", "C2", "--prep", W / "prep_C3", "--salida", W / "corridas" / "X", "--modo", "seco",
                       "--respuestas", S / "respuestas_C3" / "consenso")
    ok("llama se niega si la preparación es de la otra condición", rc != 0)

    regla_a(W, S, ccm)

    # --- proveedor por defecto: Amazon Bedrock (Adrián, 25-nov). El id del modelo es obligatorio y sin valor por defecto.
    #     Nada de esto abre red: config-bedrock sólo escribe un fichero y el arnés sólo comprueba la configuración.
    plant = LLM / "config" / "config_bedrock_PLANTILLA.json"
    r = subprocess.run([PY, str(C.ARNES), "comprueba-config", str(plant), "--modo", "real"], capture_output=True, text=True)
    ok("Bedrock: la plantilla sin modelo ni url → el arnés se niega con la puerta PH-20 pendiente",
       r.returncode == 3 and "modelo" in (r.stdout + r.stderr) and "url" in (r.stdout + r.stderr), (r.stdout + r.stderr).strip()[-160:])
    rc, _, err = corre("config-bedrock", "--region", "eu-west-2", "--salida", W / "cfg_sin_modelo.json")
    ok("Bedrock: config-bedrock sin --modelo → se niega", rc != 0 and not (W / "cfg_sin_modelo.json").exists(), err.strip()[-120:])
    rc, _, err = corre("config-bedrock", "--modelo", "anthropic.claude-x", "--region", "eu-west-2", "--salida", W / "cfg_claude.json")
    ok("Bedrock: un modelo claude|anthropic|codex → se niega (R15)", rc != 0 and "R15" in err, err.strip()[-120:])
    cfg = W / "config_bedrock_prueba.json"
    rc, out, err = corre("config-bedrock", "--modelo", "MODELO-DE-PRUEBA-NO-EXISTE", "--region", "eu-west-2", "--salida", cfg)
    r = subprocess.run([PY, str(C.ARNES), "comprueba-config", str(cfg), "--modo", "real"], capture_output=True, text=True)
    ok("Bedrock: con --modelo y --region, configuración completa para el arnés en modo real",
       rc == 0 and r.returncode == 0 and json.loads(cfg.read_text())["url"].startswith("https://bedrock-runtime.eu-west-2."),
       (err + r.stdout + r.stderr).strip()[-160:])
    cs = C.configs_por_llamada(cfg, W / "cfg_por_llamada")
    ok("Bedrock: sin semilla, las 5 configuraciones por llamada son la misma petición",
       all("seed" not in json.loads(f.read_text())["decodificacion"] for f in cs)
       and len({json.dumps({k: v for k, v in json.loads(f.read_text()).items() if k != "_llm_llamada"}, sort_keys=True) for f in cs}) == 1)
    # --- modo real: se niega sin autorización y sin ancla (no llega a abrir red)
    rc, _, err = corre("llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corridas" / "C2_real_sint",
                       "--modo", "real", "--config", cfg)
    ok("modo real con una preparación de vistas sintéticas: se niega antes de nada (26-nov por la tarde)",
       rc != 0 and "SINTÉTICAS" in err and not (W / "corridas" / "C2_real_sint").exists(), err.strip()[-120:])
    # la guarda de la autorización, sobre una copia SIN la marca sintética (sólo para llegar a ella)
    import shutil
    shutil.copytree(W / "prep_C2", W / "prep_C2_sin_marca")
    mm = json.loads((W / "prep_C2_sin_marca" / "manifiesto.json").read_text()); mm.pop("vistas_sinteticas", None)
    (W / "prep_C2_sin_marca" / "manifiesto.json").write_text(json.dumps(mm, indent=1))
    rc, _, err = corre("llama", "--cond", "C2", "--prep", W / "prep_C2_sin_marca", "--salida", W / "corridas" / "C2_real_sin_si",
                       "--modo", "real", "--config", cfg)
    ok("modo real sin --autorizacion: se niega", rc != 0 and "autorizacion" in err, err.strip()[-120:])

    # --- arnés de verdad, modo prueba, contra el servidor falso en 127.0.0.1
    s = socket.socket(); s.bind(("127.0.0.1", 0)); puerto = s.getsockname()[1]; s.close()
    pet = W / "peticiones_falso.jsonl"
    srv = subprocess.Popen([PY, str(P / "servidor_falso.py"), str(S / "respuestas_C2" / "consenso"), str(puerto), str(pet)])
    try:
        time.sleep(0.8)
        c = json.loads((P / "config_prueba_local.json").read_text())
        c["url"] = "http://127.0.0.1:%d/v1/chat/completions" % puerto
        fc = W / "config_prueba_local_puerto.json"
        fc.write_text(json.dumps(c, indent=1))
        rc, out, err = corre("llama", "--cond", "C2", "--prep", W / "prep_C2", "--salida", W / "corridas" / "C2_prueba",
                             "--modo", "prueba", "--config", fc)
        ok("modo prueba: 5 llamadas por el arnés", rc == 0 and out.count('"estado": "OK"') == 5, (out + err).strip()[-300:])
        cuerpos = [json.loads(l) for l in pet.read_text().splitlines()] if pet.exists() else []
        msgs = json.loads((W / "prep_C2" / "mensajes.json").read_text())
        ok("modo prueba: el servidor recibió 5 cuerpos con los mismos mensajes", len(cuerpos) == 5 and all(b["messages"] == msgs for b in cuerpos))
        ok("modo prueba: semillas distintas y ajustes iguales",
           [b.get("seed") for b in cuerpos] == [C.SEMILLA_LLAMADAS + k for k in range(1, 6)]
           and len({json.dumps({k: v for k, v in b.items() if k != "seed"}, sort_keys=True) for b in cuerpos}) == 1)
        ok("modo prueba: sin herramientas, sin stream, sin historial",
           all(not ({"tools", "stream", "conversation", "previous_response_id"} & set(b)) for b in cuerpos))
        r = subprocess.run([PY, str(C.ARNES), "verifica", str(W / "corridas" / "C2_prueba" / "transporte_C2.jsonl"), "--modo", "prueba"],
                           capture_output=True, text=True)
        ok("modo prueba: la cadena del registro del arnés verifica", r.returncode == 0, (r.stdout + r.stderr).strip()[-200:])
        corre("valida", "--cond", "C2", "--prep", W / "prep_C2", "--corrida", W / "corridas" / "C2_prueba")
        v = json.loads((W / "corridas" / "C2_prueba" / "validacion.json").read_text())
        ok("modo prueba: las 5 salidas validan", v["validas"] == [1, 2, 3, 4, 5])
    finally:
        srv.terminate(); srv.wait()
    n = sum(r["pasa"] for r in RES)
    (W / "RESULTADO.json").write_text(json.dumps({"hecho": C.ahora(), "pasan": n, "total": len(RES), "pruebas": RES},
                                                 indent=1, ensure_ascii=False))
    print("%d de %d pasan · %s" % (n, len(RES), W))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
