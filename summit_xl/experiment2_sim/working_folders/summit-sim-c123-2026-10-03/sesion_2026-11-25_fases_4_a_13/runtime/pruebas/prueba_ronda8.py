#!/usr/bin/env python3
"""Batería de la RONDA 8 (26/27-nov-2026; runtime_humo/RONDA8.md) en el Mac, sin ROS, sin red y sin modelos. Todo inventado,
en temporales propios que se borran al acabar, salvo la configuración del runtime (la de verdad, copiada) y la vista D2-A
de verdad (sólo la lee escribe_acta, por su sha, para rehacer su p99; nada se imprime de ella). La D4 es FALSA
(pruebas/d4_falso.py): nunca se toca la de verdad.
  V1 · la configuración de la evaluación por valor (fichero, campos uno a uno y valores efectivos, también rt/config.DEFECTO)
       y HOLGURA_ZONA = cruce; el resumen imprime todos los campos; un acta de evaluación escrita a mano no la lee nadie.
  V2 · el diseño: comprueba_diseno (producto completo, emparejado); escribe_acta --tipo evaluacion sin una política; --exige-diseno.
  D4 · lector_d4.py listas con un tar FALSO: las listas salen sólo de los «sorteos» (sin desenlace), los lotes y el conjunto;
       rt/acta.conjunto_generado (registro, sha de todo, diseño); lo que el lector niega; escribe_acta --d4-generado;
       entorno_acta trabajo → SELLO y LISTA_RUTA de las generadas.
  V3 · informe_fase8: la vía buena (dos máquinas, mismo denominador, pareadas) y lo que le hace PARAR; metricas.lazo y
       pareadas sólo desde ahí, y se niegan ante un (política, trial_id) repetido.
  M  · menores: fallo de la política → Abort «fallo_politica» (no sistema); salida_infactible con su categoría; --ausencias
       cruzado con el registro del bucle; la repetición con señal pasa la guarda de ritmo y sincronía; analiza pasa por el
       lector antes de abrir un sellado; plan_lazo con B1 siempre.
  python3 -B pruebas/prueba_ronda8.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
"""
import importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
from rt import acta as AC, metricas as ME, config as CF, supervisor as SU, politicas as PO   # noqa: E402
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
VISTA = os.path.join(SES, "sesion_2026-11-26_recogida_v2", "vistas", "vista_D2-A.jsonl")
D4C = os.path.normpath(os.path.join(R, "..", "d4"))                  # el código del lector (sin ningún tar)
CFG_REAL = os.path.join(R, "config_runtime_p99_D2A.json")
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:400] if det and not cond else ""), flush=True)


def arbol8(td, lotes=None):
    D = AS.arbol(td)
    for k, b in ((1, "rvg_1"), (2, "rvg_2")):
        AS.escribe(os.path.join(td, b, "corre_rt.sh"), "#!/bin/bash\nK=%d; D=%d; COPIA=%s\n" % (k, 180 + k, b))
        AS.escribe(os.path.join(td, b, "cyclone_b%d.xml" % (180 + k)), "<cyclone/>\n")
    G = os.path.join(td, "rv_guiones")
    AS.escribe(os.path.join(G, "params", "MANIFIESTO.json"), "[]\n"); AS.escribe(os.path.join(G, "params", "A1.yaml"), "a: 1\n")
    for n, ls in (lotes or {}).items():
        for tr, lista, dest, cont in ls:
            if cont is not None:
                AS.escribe(os.path.join(G, "listas", lista), cont)
        AS.escribe(os.path.join(G, "lotes", n + ".txt"), "".join("%s A1 %s %s\n" % (tr, lista, dest) for tr, lista, dest, _ in ls))
    shutil.copy(CFG_REAL, os.path.join(D, "cfg_real.json"))
    shutil.copy(os.path.join(R, "plan_lazo.py"), os.path.join(D, "plan_lazo.py"))      # la receta, al lado del runtime
    for x in sorted(os.listdir(os.path.join(R, "rt"))):              # RONDA 9 (X2): el lector valida el acta con rt/acta.py del
        if x.endswith(".py"):                                         # runtime del acta: el de verdad, copiado (entra en su lista blanca)
            shutil.copy(os.path.join(R, "rt", x), os.path.join(D, "rt", x))
    os.makedirs(os.path.join(td, "d4")); os.makedirs(os.path.join(td, "actas"), exist_ok=True)
    for x in ("lector_d4.py", "config_d4.json", "empaqueta_d4.py", "evalua_131.py"):   # RONDA 11: y el conductor del §13.1 (receta)
        shutil.copy(os.path.join(D4C, x), os.path.join(td, "d4", x))
    return D, G


def lista(tid, **kw):
    return json.dumps(dict(dict(trial_id=tid, d=0.7, l=0.0, th=0.0), **kw)) + "\n"


def escribe_acta(td, tipo="prueba", salida="acta.json", lotes=(), politicas=("B1", "C2.5"), extra=(), cfg=None, hz="cruce", es_prueba=None):
    D = os.path.join(td, "rt_runtime"); j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    salida = os.path.join(td, "actas", salida)
    if os.path.exists(salida):
        os.remove(salida)
    a = ["--salida", salida, "--tipo", tipo, "--nota", "acta de la batería de la ronda 8", "--rt", D,
         "--runtime-config", cfg or os.path.join(D, "cfg.json"), "--rango", os.path.join(D, "rango.json"), "--rango-origen", "batería",
         "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"), "--guiones", os.path.join(td, "rv_guiones"),
         "--holgura-zona", hz, "--py-rt", sys.executable, "--rt-memo", os.path.join(D, "a.json")]
    for p in politicas:
        a += ["--politica", "C2.5=" + j, "--c25-sha", sha(j)] if p == "C2.5" else (["--politica", p + "=" + os.path.join(td, "no_hay_" + p + ".json")] if p in ("C2", "C3") else ["--politica", p])
    for n in lotes:
        a += ["--lote", n]
    if es_prueba if es_prueba is not None else tipo == "prueba":
        a.append("--es-prueba")
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "escribe_acta.py")] + a + list(extra), capture_output=True, text=True, env=ENV)
    return o, salida, (sha(salida) if os.path.exists(salida) else None)


def lector(td, acta, s, prueba=True, congela=True):
    if congela:                                                       # RONDA 9 (X1): el lector exige el congelado del acta
        AS.congelado_de_acta(acta, s)
    return subprocess.run([sys.executable, "-B", os.path.join(td, "d4", "lector_d4.py"), "listas", "--acta", acta, "--acta-sha", s]
                          + (["--prueba"] if prueba else []), capture_output=True, text=True, env=ENV)


def sorteo(k, maq="gpuedge"):
    return dict(trial_id="D4F_S%d" % k, particion="D4", maquina=maq, d=0.70 + 0.01 * k, l=0.0, th=0.0, semilla_sim=k, latencia_s=0.0,
                k_v=1.0, k_w=1.0, retardo_s=0.0, celda=k, subconjunto="FALSO")


EV_D4 = ["--d4-generado", "--d4-tar-sha", AC.D4_TAR, "--d4-ancla", AC.D4_ANCLA, "--d4-ensayos", str(AC.D4_ENSAYOS)]
CUATRO = ("B1", "C2", "C2.5", "C3")
# ---------------------------------------------------------------------------------------------------------------- V1
with tempfile.TemporaryDirectory(prefix="r8v1_") as td:
    D, G = arbol8(td, {"R8_gpuedge_L01": [("RT_B1__S1", "R8_S1.jsonl", "abierto", lista("S1")), ("RT_C25__S1", "R8_S1c.jsonl", "abierto", lista("S1"))]})
    ok("V1.0 · la configuración real (0d9af2a1…) es la revisada: fichero, campos y valores efectivos",
       AC.comprueba_config_eval(CFG_REAL) == [] and sha(CFG_REAL) == AC.CONFIG_EVAL_SHA, AC.comprueba_config_eval(CFG_REAL))
    ret = os.path.join(D, "cfg_retocada.json")
    json.dump(dict(json.load(open(CFG_REAL)), holgura_min=0.0, max_recolocaciones=0, fuera_de_rango_no_cruza=False, c25_busqueda=True),
              open(ret, "w"), indent=1, ensure_ascii=False)
    m = AC.comprueba_config_eval(ret)
    ok("V1.1 · la real con holgura_min 0, max_recolocaciones 0, fuera_de_rango_no_cruza false, c25_busqueda true → no es la revisada, "
       "y dice los cuatro campos", m and all(x in " ".join(m) for x in ("holgura_min", "max_recolocaciones", "fuera_de_rango_no_cruza", "c25_busqueda")), m)
    old = CF.DEFECTO["busqueda_paso_d"]["v"]; CF.DEFECTO["busqueda_paso_d"]["v"] = 0.30
    m = AC.comprueba_config_eval(CFG_REAL); CF.DEFECTO["busqueda_paso_d"]["v"] = old
    ok("V1.2 · el MISMO fichero con rt/config.DEFECTO retocado (busqueda_paso_d) → no es la revisada (valores efectivos)",
       m and "busqueda_paso_d" in " ".join(m) and "efectivos" in " ".join(m), m)
    for nombre, kw, que in (("V1.3 · escribe_acta --tipo evaluacion con la configuración retocada → rc ≠ 0", dict(cfg=ret), "no es la revisada"),
                            ("V1.4 · … con --holgura-zona todo → rc ≠ 0", dict(cfg=os.path.join(D, "cfg_real.json"), hz="todo"), "cruce"),
                            ("V1.5 · … con la configuración de las baterías (sintética) → rc ≠ 0", dict(), "no es la revisada")):
        o, sal, s = escribe_acta(td, tipo="evaluacion", politicas=CUATRO, extra=EV_D4, salida="ev.json", **kw)
        ok(nombre, o.returncode != 0 and s is None and que in o.stderr and "V1" in o.stderr, o.stderr[-300:])
    o, sal, s = escribe_acta(td, tipo="evaluacion", politicas=CUATRO, extra=EV_D4, salida="ev.json", cfg=os.path.join(D, "cfg_real.json"))
    ok("V1.6 · … con la real, cruce, las cuatro políticas y D4 generado: pasa V1/V2/D4 y se para DESPUÉS (sin --vista-d2a)",
       o.returncode != 0 and s is None and "--vista-d2a" in o.stderr, o.stderr[-300:])
    if os.path.isfile(VISTA) and sha(VISTA) == AC.VISTA_D2A_SHA:
        o, sal, s = escribe_acta(td, tipo="evaluacion", politicas=CUATRO, extra=EV_D4 + ["--vista-d2a", VISTA], salida="ev.json", cfg=os.path.join(D, "cfg_real.json"))
        ok("V1.7 · … y con la vista D2-A de verdad: pasa también el rango… no: el rango de las baterías no es el de D2-A → rc ≠ 0",
           o.returncode != 0 and s is None and "D2-A" in o.stderr and "rango" in o.stderr, o.stderr[-300:])
        rh = CF.rangos_desde_vista([json.loads(l) for l in open(VISTA) if l.strip()], 99.0)
        json.dump(dict(rango=rh["rango"]), open(os.path.join(D, "rango.json"), "w"))
        o, sal, s = escribe_acta(td, tipo="evaluacion", politicas=CUATRO, extra=EV_D4 + ["--vista-d2a", VISTA], salida="ev.json", cfg=os.path.join(D, "cfg_real.json"))
        ok("V1.8 · … con el rango rehecho de D2-A: pasa también eso y se para después, en las políticas de la batería (no hay C2/C3 reales)",
           o.returncode != 0 and s is None and not any(x in o.stderr for x in ("V1", "V2", "D2-A", "--vista-d2a")), o.stderr[-300:])
    else:
        ok("V1.7 · la vista D2-A de verdad está (para V1.7–V1.8)", False, VISTA)
    o, ap, s = escribe_acta(td, lotes=["R8_gpuedge_L01"], cfg=os.path.join(D, "cfg_real.json"))
    out = o.stdout; Ap = AC.lee(ap, s) if s else {}
    ve = AC.config_efectiva(CFG_REAL)
    ok("V1.9 · el resumen del acta imprime TODOS los campos de la configuración efectiva, con «= fijado», y HOLGURA_ZONA",
       s and all(("        %s: " % k) in out for k in ve) and "= fijado" in out and "HOLGURA_ZONA=cruce" in out and "ES la revisada" in out
       and Ap.get("config_efectiva_sha256") == AC.CONFIG_EVAL_EFECTIVA_SHA, o.stderr[-300:] + out[-600:])
    Ah = json.load(open(ap)); Ah.update(tipo="evaluacion"); fh = os.path.join(td, "actas", "ev_a_mano.json"); json.dump(Ah, open(fh, "w"))
    try:
        AC.lee(fh, sha(fh)); ok("V1.10 · un acta de EVALUACIÓN escrita a mano (con lotes, sin D4 generado) → ninguna puerta la lee", False)
    except AC.Rechazo as e:
        ok("V1.10 · un acta de EVALUACIÓN escrita a mano (con lotes, sin D4 generado) → ninguna puerta la lee", "exige el diseño" in str(e), e)
# ---------------------------------------------------------------------------------------------------------------- V2
E = lambda t, p, l="L_gpuedge": AS.entrada("RT_%s__%s" % (p.replace("C2.5", "C25"), t), lote=l)
C4 = {e["trabajo"]: e for e in [E(t, p) for t in ("T1", "T2") for p in CUATRO]}
ok("V2.0 · comprueba_diseno: 2 ensayos × 4 políticas → completo", AC.comprueba_diseno(C4, CUATRO, 2) == [], AC.comprueba_diseno(C4, CUATRO, 2))
c = dict(C4); c.pop("RT_B1__T2")
ok("V2.1 · falta B1 en un ensayo → desemparejado", any("B1" in x and "faltan" in x for x in AC.comprueba_diseno(c, CUATRO)), AC.comprueba_diseno(c, CUATRO))
c = {k: v for k, v in C4.items() if v["politica"] != "C3"}
ok("V2.2 · sin C3 → falta la política", any("C3" in x for x in AC.comprueba_diseno(c, CUATRO)), AC.comprueba_diseno(c, CUATRO))
ok("V2.3 · 2 ensayos y el diseño dice 202 → no casa", any("202" in x for x in AC.comprueba_diseno(C4, CUATRO, 202)))
c = dict(C4); x = dict(C4["RT_B1__T1"], trabajo="RT_B1__T1b"); c["RT_B1__T1b"] = x
ok("V2.4 · un ensayo dos veces en una política → repetido", any("repetidos" in y for y in AC.comprueba_diseno(c, CUATRO)), AC.comprueba_diseno(c, CUATRO))
with tempfile.TemporaryDirectory(prefix="r8v2_") as td:
    D, G = arbol8(td, {"R8_gpuedge_L01": [("RT_B1__S1", "R8_S1.jsonl", "abierto", lista("S1")), ("RT_C25__S1", "R8_S1c.jsonl", "abierto", lista("S1")),
                                          ("RT_B1__S2", "R8_S2.jsonl", "abierto", lista("S2"))]})
    o, _, s = escribe_acta(td, tipo="evaluacion", politicas=("B1", "C2.5", "C2"), extra=EV_D4, salida="ev.json", cfg=os.path.join(D, "cfg_real.json"))
    ok("V2.5 · escribe_acta --tipo evaluacion sin C3 → rc ≠ 0 (las cuatro)", o.returncode != 0 and s is None and "V2" in o.stderr and "cuatro" in o.stderr, o.stderr[-300:])
    o, _, s = escribe_acta(td, tipo="evaluacion", politicas=("C2", "C2.5", "C3"), extra=EV_D4, salida="ev.json", cfg=os.path.join(D, "cfg_real.json"))
    ok("V2.6 · … sin B1 (I169: hay que correrlo otra vez) → rc ≠ 0", o.returncode != 0 and s is None and "B1" in o.stderr, o.stderr[-300:])
    o, _, s = escribe_acta(td, tipo="evaluacion", politicas=CUATRO, lotes=["R8_gpuedge_L01"], salida="ev.json", cfg=os.path.join(D, "cfg_real.json"),
                           extra=EV_D4[1:])
    ok("V2.7 · … con --lote (listas sueltas) → rc ≠ 0", o.returncode != 0 and s is None and "--lote" in o.stderr, o.stderr[-300:])
    o, _, s = escribe_acta(td, lotes=["R8_gpuedge_L01"], extra=["--exige-diseno"])
    ok("V2.8 · prueba con --exige-diseno: S2 sin C2.5 → rc ≠ 0", o.returncode != 0 and s is None and "S2" in o.stderr, o.stderr[-300:])
    o, a2, s = escribe_acta(td, lotes=["R8_gpuedge_L01"])
    ok("V2.9 · sin --exige-diseno se escribe, y el resumen dice «diseño … INCOMPLETO»", s and "INCOMPLETO" in o.stdout, o.stderr[-300:])
# ---------------------------------------------------------------------------------------------------------------- D4 · listas generadas
with tempfile.TemporaryDirectory(prefix="r8d4_") as td:
    D, G = arbol8(td)
    S_ = [("gpuedge", "rvg_1", sorteo(1)), ("gpuedge", "rvg_2", sorteo(2)), ("a6000", "rva_1", sorteo(3, "a6000"))]
    tar, st, anc, n = DF.construye(td, os.path.join(td, "d4"), S_)
    tar_m, st_m, anc_m, _ = DF.construye(os.path.join(td, "otro"), os.path.join(td, "d4"), S_[:2], nombre="D4_MIENTE_SINTETICA", ensayos=3) \
        if os.makedirs(os.path.join(td, "otro")) is None else (None,) * 4
    reg = os.path.join(td, "registro_prueba_d4.jsonl")
    base = ["--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar, "--d4-registro-prueba", reg]
    o, acta, s = escribe_acta(td, extra=base + ["--d4-ensayos", "3"])
    A = AC.lee(acta, s) if s else {}
    d4 = (A.get("muestra") or {}).get("d4") or {}
    ok("D4.0 · escribe_acta --tipo prueba --d4-generado: sin conjunto ni lotes; d4 = tar, ancla, ensayos 3, políticas, receta y «generado»",
       s and A["muestra"]["conjunto"] is None and A["muestra"]["lotes"] == {} and d4.get("ensayos_esperados") == 3 and d4.get("politicas") == ["B1", "C2.5"]
       and all(d4["receta_sha256"].values()) and d4.get("generado") == "../rt_D4_sellado" and "LO GENERA EL BUCLE" in o.stdout, o.stderr[-400:])
    try:
        AC.conjunto(A); ok("D4.1 · antes de generar, el conjunto no existe → Rechazo", False)
    except AC.Rechazo as e:
        ok("D4.1 · antes de generar, el conjunto no existe → Rechazo", "no están generadas" in str(e), e)
    # actas para las negativas (se escriben ANTES de generar: escribe_acta no deja un rt_D4_sellado con algo)
    o, acta_n, s_n = escribe_acta(td, salida="acta_n.json", extra=base + ["--d4-ensayos", "4"])
    reg_m = os.path.join(td, "registro_prueba_d4_m.jsonl")           # RONDA 9: su extracción fallida es una apertura (otra acta)
    o, acta_m, s_m = escribe_acta(td, salida="acta_m.json", extra=["--d4-generado", "--d4-tar-sha", st_m, "--d4-ancla", anc_m, "--d4-tar-prueba", tar_m,
                                                                    "--d4-registro-prueba", reg_m, "--d4-ensayos", "3"])
    o, acta_t, s_t = escribe_acta(td, salida="acta_t.json", extra=["--d4-generado", "--d4-tar-sha", "1" * 64, "--d4-ancla", anc, "--d4-tar-prueba", tar,
                                                                    "--d4-registro-prueba", reg, "--d4-ensayos", "3"])
    r = lector(td, acta_n, s_n); ok("D4.2 · el acta dice 4 ensayos y el tar 3 → el lector se niega", r.returncode != 0 and "ensayos" in r.stderr, r.stderr[-200:])
    r = lector(td, acta_t, s_t); ok("D4.3 · el acta dice otro sha del tar → el lector se niega", r.returncode != 0 and "sha" in r.stderr, r.stderr[-200:])
    r = lector(td, acta_m, s_m)
    ok("D4.4 · un tar cuyo manifiesto dice 3 y trae 2 episodios → se niega, y no deja nada a medias en rt_D4_sellado",
       r.returncode != 0 and "ensayos" in r.stderr and not os.path.exists(os.path.join(td, "rt_D4_sellado")), r.stderr[-200:])
    r = lector(td, acta, s, prueba=False); ok("D4.5 · un acta de prueba sin --prueba → se niega", r.returncode != 0 and "prueba" in r.stderr, r.stderr[-200:])
    pl = os.path.join(D, "plan_lazo.py"); orig = open(pl).read(); open(pl, "a").write("# retocado\n")
    r = lector(td, acta, s); open(pl, "w").write(orig)
    ok("D4.6 · plan_lazo.py retocado tras el acta → la receta no casa → se niega", r.returncode != 0 and "receta" in r.stderr, r.stderr[-200:])
    r = lector(td, acta, s)
    J = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
    GEN = os.path.join(td, "rt_D4_sellado")
    ok("D4.7 · lector_d4.py listas --prueba: 3 ensayos × 2 políticas = 6 trabajos, (RONDA 21, D3′) un lote de cada máquina; sólo recuentos y sha en la salida",
       r.returncode == 0 and J.get("trabajos") == 6 and J.get("ensayos") == 3 and J.get("lotes") == {"gpuedge": 1, "a6000": 1}   # RONDA 21 (D3′): celdas a las dos
       and "D4F_S" not in r.stdout, r.stdout[-300:] + r.stderr[-300:])
    Ls = sorted(os.listdir(os.path.join(GEN, "listas"))) if os.path.isdir(os.path.join(GEN, "listas")) else []
    li = [json.loads(open(os.path.join(GEN, "listas", x)).read()) for x in Ls]
    ok("D4.8 · cada lista = el sorteo del episodio + trial_id del trabajo, trial_id_d4 y política; NADA del desenlace",
       len(li) == 6 and all("success_label" not in x and "estado" not in x and "nota" not in x and x["particion"] == "D4" for x in li)
       and {x["trial_id_d4"] for x in li} == {"D4F_S1", "D4F_S2", "D4F_S3"} and {x["politica"] for x in li} == {"B1", "C2.5"}, li[:1])
    AC._GEN.clear(); C = AC.conjunto(A) if r.returncode == 0 else {}
    ok("D4.9 · rt/acta.conjunto: el generado, comprobado; diseño completo; sellado; (RONDA 21, D3′) «maquina_fase8» = la de su lote y la lista conserva la máquina de la recogida",
       len(C) == 6 and all(e["destino"] == "sellado" for e in C.values()) and {e.get("maquina") for e in C.values()} == {"gpuedge", "a6000"}   # RONDA 21 (D3′)
       and [x.get("maquina") for x in li if x["trial_id_d4"] == "D4F_S3"] == ["a6000", "a6000"]
       and all(x.get("maquina_fase8") == C["RT_%s__%s" % (x["politica"].replace("C2.5", "C25"), x["trial_id_d4"])]["maquina"] for x in li)
       and AC.comprueba_diseno(C, ["B1", "C2.5"], 3) == [], list(C)[:3])
    lot = AC.lotes_de(A) if C else {}
    ok("D4.10 · lote_en_acta acepta un lote generado de su máquina (RONDA 21, D3′: un lote de gpuedge y uno de la A6000, 6 líneas entre los dos)",
       C and len(AC.lote_en_acta(A, G, "RT_gpuedge_L01", maquina="gpuedge")) + len(AC.lote_en_acta(A, G, "RT_a6000_L01", maquina="a6000")) == 6
       and set(lot) == {"RT_gpuedge_L01", "RT_a6000_L01"}, lot)   # RONDA 21 (D3′)
    try:
        AC.lote_en_acta(A, G, "RT_gpuedge_L01", maquina="a6000"); ok("D4.10b · … el de gpuedge pedido como de la a6000 → Rechazo", False)
    except AC.Rechazo:
        ok("D4.10b · … el de gpuedge pedido como de la a6000 → Rechazo", True)
    e1 = C.get("RT_C25__D4F_S1", {})
    rr = subprocess.run([sys.executable, "-I", "-B", os.path.join(R, "entorno_acta.py"), "trabajo", acta, s, "c" * 64, os.path.join(td, "rvg_1"),
                         "RT_C25__D4F_S1", e1.get("lista", "x"), "sellado"], capture_output=True, text=True, env=ENV)
    ok("D4.11 · entorno_acta trabajo con el NOMBRE de la lista generada → SELLO y LISTA_RUTA en rt_D4_sellado/listas",
       rr.returncode == 0 and ("LISTA_RUTA=" + os.path.join(GEN, "listas", e1.get("lista", "x"))) in rr.stdout, rr.stdout + rr.stderr)
    rr = subprocess.run([sys.executable, "-I", "-B", os.path.join(R, "entorno_acta.py"), "trabajo", acta, s, "c" * 64, os.path.join(td, "rvg_1"),
                         "RT_C25__D4F_S1", os.path.join(G, "listas", e1.get("lista", "x")), "sellado"], capture_output=True, text=True, env=ENV)
    ok("D4.12 · … con la misma lista pero en rv_guiones/listas → no casa (rc 3)", rr.returncode == 3, rr.stdout)
    rg = json.loads(open(reg).readlines()[-1]) if os.path.exists(reg) else {}
    ok("D4.13 · el registro del lector apunta los intentos (los 3 denegados de D4.2, D4.3 y D4.6; el fallo de D4.4, en el suyo: RONDA 9) y el bueno como «listas_generadas» con el sha de GENERADO.json",
       rg.get("resultado") == "listas_generadas" and rg.get("generado_sha256") == sha(os.path.join(GEN, "GENERADO.json"))
       and sum(1 for l in open(reg) if '"denegada"' in l) == 3 and sum(1 for l in open(reg_m) if '"fallo_tras_autorizar"' in l) == 1, rg)
    r = lector(td, acta, s); ok("D4.14 · otra vez el lector con las listas ya generadas → no las pisa", r.returncode != 0 and "no se pisa" in r.stderr, r.stderr[-200:])

    def tampa(nombre, f, hace, que):
        os.chmod(f, 0o644); viejo = open(f).read(); hace(f); AC._GEN.clear()
        try:
            AC.conjunto(A); ok(nombre, False)
        except AC.Rechazo as e:
            ok(nombre, que in str(e), e)
        open(f, "w").write(viejo); os.chmod(f, 0o444); AC._GEN.clear()
    tampa("D4.15 · una lista generada tocada → Rechazo", os.path.join(GEN, "listas", Ls[0]), lambda f: open(f, "a").write("\n"), "lista")
    tampa("D4.16 · conjunto.json tocado → Rechazo", os.path.join(GEN, "conjunto.json"), lambda f: open(f, "a").write(" "), "conjunto.json")
    tampa("D4.17 · un lote generado tocado → Rechazo", os.path.join(GEN, "lotes", "RT_gpuedge_L01.txt"), lambda f: open(f, "a").write("#\n"), "lote")
    viejo = open(reg).read(); open(reg, "w").write("".join(l for l in viejo.splitlines(True) if "listas_generadas" not in l)); AC._GEN.clear()
    try:
        AC.conjunto(A); ok("D4.18 · GENERADO.json sin su línea «listas_generadas» en el registro del lector → Rechazo", False)
    except AC.Rechazo as e:
        ok("D4.18 · GENERADO.json sin su línea «listas_generadas» en el registro del lector → Rechazo", "registro" in str(e), e)
    open(reg, "w").write(viejo); AC._GEN.clear()
    try:
        AC.conjunto(AC.lee(acta_n, s_n)); ok("D4.19 · otra acta (4 ensayos) sobre el GENERADO.json de ésta → Rechazo", False)
    except AC.Rechazo as e:
        ok("D4.19 · otra acta (4 ensayos) sobre el GENERADO.json de ésta → Rechazo", "acta_sha256" in str(e) or "ensayos" in str(e), e)
    o, _, s_x = escribe_acta(td, salida="acta_x.json", extra=base + ["--d4-ensayos", "3"])
    ok("D4.20 · escribe_acta con rt_D4_sellado ya generado (de otra acta) → no se escribe", s_x is None and "no se pisan" in o.stderr, o.stderr[-200:])
    o, _, s_x = escribe_acta(td, salida="acta_y.json", extra=["--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-ensayos", "3"])
    ok("D4.21 · --d4-generado en una prueba sin tar …SINTETICA… ni registro propios → no se escribe", s_x is None and "SINTETICA" in o.stderr, o.stderr[-200:])
# ---------------------------------------------------------------------------------------------------------------- V3 · informe_fase8
with tempfile.TemporaryDirectory(prefix="r8v3_") as td:
    D = AS.mundo_informe(td, R)                                       # RONDA 9 (V4): el informe, en el runtime del acta y en su congelado
    ids = ("T1", "T2", "T3")
    EJ = [AS.entrada("RT_%s__%s" % (p.replace("C2.5", "C25"), t), lote="L_%s" % m, maquina=m) for m, ts in (("gpuedge", ids[:2]), ("a6000", ids[2:]))
          for t in ts for p in ("B1", "C2.5")]
    acta, s = AS.acta(td, conjunto=EJ); A = AC.lee(acta, s); cj = os.path.join(D, "congelado.json"); cs = sha(cj)

    def fila(e, exito=1, excl=False, cat=None, motivo=None):
        return dict(trial_id=e["trial_id_lista"], trabajo=e["trabajo"], politica=e["politica"], celda=int(e["trial_id_lista"][1:]),
                    exito_seguro=exito, t_cruce=5.0, holgura_min=0.05, n_recolocaciones=0, n_replanificaciones=0, n_recuperaciones=0,
                    n_oscilaciones=0, choque_o_parada=0, abortado=1 - exito, motivo_fin="x", categoria=cat, excluido=excl,
                    motivo_exclusion=motivo, fallo_politica=0)

    def escribe_filas(nombre, filas, maq, **P):
        f = os.path.join(td, nombre)
        open(f, "w").write("".join(json.dumps(x) + "\n" for x in filas))
        pr = dict(acta_sha256=s, congelado_sha256=cs, conjunto_sha256=AC.sha_conjunto(A), filas_sha256=sha(f), n_filas=len(filas),
                  analiza_sha256=(json.load(open(cj)).get("ficheros") or {}).get("analiza_runtime.py"), faltan={}, sellados_sin_abrir=[],
                  conjunto_maquina=maq)
        pr.update(P); json.dump(pr, open(f + ".procedencia.json", "w"))
        return f

    def inf(*fs, extra=()):
        return subprocess.run([sys.executable, "-I", "-B", os.path.join(D, "informe_fase8.py"), "--acta", acta, "--acta-sha", s, "--congelado", cj,   # RONDA 10: -I
                               "--es-prueba", "--n-boot", "50"] + [x for f in fs for x in ("--filas", f)] + list(extra), capture_output=True, text=True, env=ENV)
    by = {e["trabajo"]: e for e in EJ}
    g = [fila(by[t]) for t in by if by[t]["maquina"] == "gpuedge"]
    a6 = [fila(by[t], exito=0 if by[t]["politica"] == "B1" else 1) for t in by if by[t]["maquina"] == "a6000"]
    Fg = escribe_filas("fg.jsonl", g, "gpuedge"); Fa = escribe_filas("fa.jsonl", a6, "a6000")
    o = inf(Fg, Fa)
    ok("V3.0 · la vía buena: dos máquinas juntadas por el acta → rc 0, conjunto entero, 3 ensayos comunes, mismo n por política, pareadas n 3",
       o.returncode == 0 and "conjunto entero: SÍ" in o.stdout and "ensayos comunes 3 de 3" in o.stdout and o.stdout.count("n 3 ·") >= 2
       and "C2.5 vs B1" in o.stdout, o.stdout[-600:] + o.stderr[-300:])
    o = inf(Fg); ok("V3.1 · sólo las filas de gpuedge → PARA «máquinas del acta sin filas»", o.returncode != 0 and "sin filas" in o.stderr, o.stderr[-200:])
    o = inf(Fg, Fg); ok("V3.2 · el mismo fichero dos veces → PARA", o.returncode != 0 and "dos veces" in o.stderr, o.stderr[-200:])
    Fg2 = escribe_filas("fg2.jsonl", g, "gpuedge"); o = inf(Fg, Fg2, Fa)
    ok("V3.3 · dos procedencias de la misma máquina → PARA", o.returncode != 0 and "misma máquina" in o.stderr, o.stderr[-200:])
    Fd = escribe_filas("fd.jsonl", g + [g[0]], "gpuedge"); o = inf(Fd, Fa)
    ok("V3.4 · una fila duplicada → PARA", o.returncode != 0 and "duplicadas" in o.stderr, o.stderr[-200:])
    Ff = escribe_filas("ff.jsonl", g[1:], "gpuedge"); o = inf(Ff, Fa)
    ok("V3.5 · falta un ensayo (una fila) → PARA (y la política sin su par)", o.returncode != 0 and ("faltan" in o.stderr or "sin su par" in o.stderr), o.stderr[-200:])
    Fp = escribe_filas("fp.jsonl", g, "gpuedge", faltan={"RT_B1__T1": "a mano"}); o = inf(Fp, Fa)
    ok("V3.6 · una procedencia con trabajos que faltan (con motivo) → PARA", o.returncode != 0 and "faltan" in o.stderr, o.stderr[-200:])
    open(Fg, "a").write(""); x = open(Fg).read(); open(Fg, "w").write(x.replace('"exito_seguro": 1', '"exito_seguro": 0', 1)); o = inf(Fg, Fa)
    ok("V3.7 · filas cambiadas tras analiza (sha ≠ procedencia) → PARA", o.returncode != 0 and "filas" in o.stderr, o.stderr[-200:])
    open(Fg, "w").write(x)
    Fo = escribe_filas("fo.jsonl", g, "gpuedge", acta_sha256="9" * 64); o = inf(Fo, Fa)
    ok("V3.8 · una procedencia de otra acta → PARA", o.returncode != 0 and "acta" in o.stderr, o.stderr[-200:])
    ex = [dict(f, excluido=True, categoria=10, motivo_exclusion="registro: algo") if (f["politica"], f["trial_id"]) == ("C2.5", "T2") else f for f in g]
    Fx = escribe_filas("fx.jsonl", ex, "gpuedge"); o = inf(Fx, Fa)
    ok("V3.9 · T2 excluido en C2.5 (cat. 10) → fuera del denominador de TODAS: 2 comunes, B1 y C2.5 con n 2, pareadas n 2",
       o.returncode == 0 and "ensayos comunes 2 de 3" in o.stdout and o.stdout.count("n 2 ·") >= 3, o.stdout[-700:] + o.stderr[-200:])
    ex = [dict(f, excluido=True, categoria=10, motivo_exclusion="AMCL lejos tras colocar") if (f["politica"], f["trial_id"]) == ("B1", "T1") else f for f in g]
    Fx = escribe_filas("fx2.jsonl", ex, "gpuedge"); o = inf(Fx, Fa)
    ok("V3.10 · una exclusión «tras colocar» en B1 (no recoloca) → PARA", o.returncode != 0 and "tras colocar" in o.stderr, o.stderr[-200:])
    o = inf(Fg, Fa, extra=["--salida", os.path.join(td, "informe.json")])
    I = json.load(open(os.path.join(td, "informe.json"))) if o.returncode == 0 else {}
    ok("V3.11 · --salida: el informe en JSON con los sha de cada procedencia y de las filas, y las exclusiones por política",
       I.get("acta_sha256") == s and len(I.get("procedencias") or []) == 2 and set((I.get("resultado") or {}).get("exclusiones", {})) == {"B1", "C2.5"}, o.stderr[-200:])
    F = [fila(by[t]) for t in by]
    try:
        ME.lazo(F, n_boot=10); ok("V3.12 · metricas.lazo llamado desde una batería sin _prueba → se niega", False)
    except RuntimeError as e:
        ok("V3.12 · metricas.lazo llamado desde una batería sin _prueba → se niega", "informe_fase8" in str(e), e)
    try:
        ME.lazo(F + [F[0]], n_boot=10, _prueba=True); ok("V3.13 · metricas.lazo con un (política, trial_id) repetido → se niega", False)
    except ValueError as e:
        ok("V3.13 · metricas.lazo con un (política, trial_id) repetido → se niega", "repetidos" in str(e), e)
    try:
        ME.pareadas(F + [dict(F[0], exito_seguro=0)], _prueba=True); ok("V3.14 · metricas.pareadas con un repetido → se niega (antes: la última fila)", False)
    except ValueError as e:
        ok("V3.14 · metricas.pareadas con un repetido → se niega (antes: la última fila)", "repetidos" in str(e), e)
    otro = os.path.join(td, "fuera.py"); open(otro, "w").write("import sys; sys.path.insert(0, %r)\nfrom rt import metricas as ME\nME.lazo([], _prueba=True)\n" % R)
    o = subprocess.run([sys.executable, "-B", otro], capture_output=True, text=True, env=ENV)
    ok("V3.15 · metricas.lazo desde un programa que no es informe_fase8 ni una batería (aunque pase _prueba) → se niega",
       o.returncode != 0 and "informe_fase8" in o.stderr, o.stderr[-200:])
# ---------------------------------------------------------------------------------------------------------------- M · menores
class _Mapa:
    def lados_puerta(self, *a):
        return (0.05, 0.05)


class _Falla:
    nombre = "C2"

    def decide(self, e, ctx):
        raise ValueError("la política de prueba revienta a propósito")


from planta_sintetica import PlantaSintetica   # noqa: E402
cfg = CF.valores(json.load(open(CFG_REAL))); rango = dict(d=[0.4, 1.2], l=[-0.2, 0.2], th=[-20.0, 20.0])
pl = PlantaSintetica(_Mapa(), cfg, (0.70, 0.0, 0.0))
try:
    ep = SU.episodio(_Falla(), pl, _Mapa(), cfg, rango, reloj=pl.reloj)
except Exception as ex:                                                # noqa: BLE001
    ep = dict(error=repr(ex))
ok("M1 · una excepción en decide → el supervisor no se cae: Abort con «fallo_politica» y su motivo (no sistema)",
   ep.get("resultado") == "Abort" and "ValueError" in (ep.get("fallo_politica") or "") and ep.get("sistema") is False
   and "fallo de la política" in (ep.get("motivo_fin") or ""), ep)
f = ME.fila_lazo(dict(ep, trial_id="T1", celda=1), None, cat10=dict(excluido=False)) if "resultado" in ep else {}
ok("M2 · su fila: categoría «fallo_politica», abortado, NO excluido (cuenta como no cruzar de esa política)",
   f.get("categoria") == "fallo_politica" and f.get("abortado") == 1 and f.get("excluido") is False and f.get("fallo_politica") == 1, f)
ep2 = dict(politica="B1", resultado="Cross", n_recolocaciones=0, motivo_fin="x", trial_id="T2", celda=2, colocaciones=[])
f2 = ME.fila_lazo(ep2, dict(failure_category="salida_infactible", success_label=0), cat10=dict(excluido=False))
f3 = dict(f, trial_id="T3", politica="B1"); f4 = dict(f2, trial_id="T4", categoria=10, motivo_exclusion="registro: x")
L = ME.lazo([f, f2, f3, f4], n_boot=10, _prueba=True)
ok("M3 · salida_infactible: excluida con su categoría; lazo la cuenta aparte de la cat. 10 (excluidos_infactible / excluidos_sistema)",
   f2["excluido"] and f2["categoria"] == "salida_infactible" and L["B1"]["excluidos_infactible"] == 1 and L["B1"]["excluidos_sistema"] == 1
   and L["C2"]["fallos_politica"] == 1, (f2, L.get("B1")))
sp = importlib.util.spec_from_file_location("analiza_runtime_r8", os.path.join(R, "analiza_runtime.py")); AN = importlib.util.module_from_spec(sp)
sp.loader.exec_module(AN)
CJ = {"RT_B1__A": dict(lote="RT_gpuedge_L01"), "RT_B1__B": dict(lote="RT_gpuedge_L02"), "RT_B1__C": dict(lote="RT_gpuedge_L03"),
      "RT_B1__D": dict(lote="RT_gpuedge_L04")}
with tempfile.TemporaryDirectory(prefix="r8m_") as td:
    lg = AS.registro_bucle(td, "a" * 64, [dict(evento="lanza", lote="RT_gpuedge_L01"), dict(evento="guardados", lote="RT_gpuedge_L01"),
                                          dict(evento="lanza", lote="RT_gpuedge_L02"), dict(evento="PARA", motivo="x", lote="RT_gpuedge_L02"),
                                          dict(evento="lanza", lote="RT_gpuedge_L04")])

    def cz(aus, sha_=("a" * 64)):
        try:
            return AN.cruza_ausencias(aus, CJ, [lg], sha_)
        except SystemExit as e:
            return "PARA: %s" % e
    r1 = cz({"RT_B1__B": "m", "RT_B1__C": "m"})
    ok("M4 · --ausencias cruzado con el registro del bucle: lote con PARA → vale; lote que no aparece → «no corrido»",
       isinstance(r1, dict) and "PARA" in r1["RT_B1__B"] and "no corrido" in r1["RT_B1__C"], r1)
    r2 = cz({"RT_B1__A": "m"}); ok("M5 · … un ausente cuyo lote se guardó → PARA", str(r2).startswith("PARA") and "guardó" in str(r2), r2)
    r3 = cz({"RT_B1__D": "m"}); ok("M6 · … un ausente cuyo lote se lanzó y el registro no explica → PARA", str(r3).startswith("PARA") and "no explica" in str(r3), r3)
    r4 = cz({"RT_B1__C": "m"}, sha_="b" * 64); ok("M7 · … un registro de OTRA acta → PARA", str(r4).startswith("PARA") and "ningún registro" in str(r4), r4)
src = open(os.path.join(R, "analiza_runtime.py")).read()
ok("M8 · analiza: un sellado se lee con metricas.abre_d4 (el lector) y sólo un abierto con open(); un D4 en un abierto PARA",
   src.index("crudo = ME.abre_d4(fj") < src.index("crudo = [json.loads(l) for l in open(fj)") and "episodios de D4 en un destino abierto" in src)
sp = importlib.util.spec_from_file_location("bucle_rt_r8", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)
b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.a = types.SimpleNamespace(esc=0); LOG = []
b.log = lambda **kw: LOG.append(kw); b.vivos_de_bancos = lambda ks: []; b.lee_lote = lambda nom: [("RT_B1__X", "A1", "x.jsonl", "abierto"), ("RT_B1__Y", "A1", "y.jsonl", "abierto")]
b.ya_guardados = lambda nom, ts: {}; b.mueve = lambda *a: None; b.marca_guardados = lambda *a: LOG.append(dict(evento="guardados"))
b.corre = lambda ts, n, et: {t[0]: (1, t[3]) for t in ts}; b.curso = None
G1 = dict(pasa=True, senales_ids=["RT_B1__X"], sha_b1_mal=[], laser_v2_mal=[], congelado_mal=[], ok_ritmo=True, ok_sinc=True)
G2 = dict(pasa=False, senales_ids=["RT_B1__X"], sha_b1_mal=[], laser_v2_mal=[], congelado_mal=[], ok_ritmo=False, ok_sinc=True, hz_mediana=12.0, sinc_fallida=0)
seq = [G1, G2]; b.guarda = lambda asig, lote, intento: (seq.pop(0), {t: dict(senal_sistema="señal de prueba") for t in asig})
try:
    b.lote("RT_gpuedge_L01", 2); rc = None
except SystemExit as e:
    rc = e.code
ok("M9 · la repetición de los ensayos con señal con el ritmo por debajo → PARA 4, nada se guarda ni va a excluidos_sistema.txt",
   rc == 4 and any(x.get("evento") == "PARA" and "repetición" in x.get("motivo", "") for x in LOG) and not any(x.get("evento") in ("guardados", "excluidos_sistema") for x in LOG), (rc, LOG[-2:]))
LOG.clear(); G3 = dict(G2, pasa=False, ok_ritmo=True, ok_sinc=True, ok_senal=False); seq = [dict(G1, senales_ids=["RT_B1__X", "RT_B1__Y"]), dict(G3, senales_ids=["RT_B1__X", "RT_B1__Y"])]
with tempfile.TemporaryDirectory(prefix="r8b_") as td:
    BR.raiz = lambda m: td; os.makedirs(os.path.join(td, "rvg_1", "rt"))
    try:
        b.lote("RT_gpuedge_L01", 2); rc = 0
    except SystemExit as e:
        rc = e.code
    ex_ = open(os.path.join(td, "rvg_1", "rt", "excluidos_sistema.txt")).read() if os.path.exists(os.path.join(td, "rvg_1", "rt", "excluidos_sistema.txt")) else ""
ok("M10 · … dos ensayos que vuelven a dar señal en la repetición (ritmo y sincronía bien, «pasa» falso por ≥ 2 señales) → se EXCLUYEN (cat. 10), no PARA",
   rc == 0 and "RT_B1__X" in ex_ and "RT_B1__Y" in ex_ and any(x.get("evento") == "guardados" for x in LOG), (rc, ex_, LOG[-3:]))
gen = open(os.path.join(R, "bucle_rt.py")).read()
ok("M11 · el bucle generado lleva la generación de las listas de D4 con el lector, «--lotes D4» y los lotes de donde diga el acta",
   "def genera_listas_d4(" in gen and '"listas", "--acta"' in gen and 'if a.lotes == ["D4"]' in gen and "AC.fichero_lote(self.acta" in gen)
cola = open(os.path.join(R, "cola_rt.sh")).read()
ok("M12 · la cola usa LISTA_RUTA (la da el acta) y no arma $G/listas/$LISTA", "$LISTA_RUTA $DEST" in cola and "$G/listas/$LISTA" not in cola)
txt = open(os.path.join(R, "RUNTIME_LISTO.md")).read()
ok("M13 · RUNTIME_LISTO §8: B1 ya no es opcional (las cuatro políticas sobre cada ensayo: 808)", "opcional, D-RT8" not in txt and "808" in txt)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
