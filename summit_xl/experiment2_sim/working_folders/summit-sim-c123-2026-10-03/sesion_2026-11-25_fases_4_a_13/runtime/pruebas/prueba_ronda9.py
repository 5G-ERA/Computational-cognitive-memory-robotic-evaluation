#!/usr/bin/env python3
"""Batería de la RONDA 9 (27-nov-2026; runtime_humo/RONDA9.md) en el Mac, sin ROS, sin red y sin modelos. Todo inventado, en
temporales propios que se borran al acabar, salvo: la configuración del runtime (la de verdad, copiada) y el ESCALERA_C3.json
de la corrida REAL de C3 (sólo se COPIA, byte a byte, para declararla fallida; de c2c3_local no se lee nada más). La D4 es
FALSA (pruebas/d4_falso.py).
  V4 · informe_fase8 atado al código congelado: su sha y el de rt/*.py contra el congelado, el congelado en su carpeta, su
       carpeta = el RT del acta; copiado, renombrado o con un rt/ de más → PARA; la n de cada política = los comunes; el
       guardián de metricas por la ruta resuelta.
  F  · la condición FALLIDA sólo probada: el veredicto revisado (copia byte a byte) sí; uno forjado, uno «OK», uno
       sintético, de otra condición o de B1, no; escribe_acta --fallida; comprueba_evaluacion (las cuatro = construidas +
       fallidas); el diseño sin la fallida; el informe la imprime «fallida, no construida» sin tasa y PARA con una fila suya.
  X3 · comprueba_manifiesto_d4: el manifiesto del lector tiene que ser el del acta.
  X1/X2 · lector_d4.py listas: acta validada con rt/acta.lee del runtime del acta, congelado exigido, cerrojo propio y la
       regla de una apertura (otra acta, una extracción fallida, abre); retira con autorización. prepara_acta del bucle:
       congelado antes de nada y la generación, pendiente (se hace en main, dentro del cerrojo).
  R  · la receta de D4 por valor (RECETA_EVAL = el disco).
  S  · el informe imprime las dos decisiones pendientes y la línea SECUNDARIA.
  python3 -B pruebas/prueba_ronda9.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
"""
import fcntl, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
from rt import acta as AC, metricas as ME   # noqa: E402
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
ESC_REAL = os.path.join(SES, "sesion_2026-11-26_recogida_v2", "c2c3_local", "real", "C3", "escalera_C3_E1", "ESCALERA_C3.json")
D4C = os.path.normpath(os.path.join(R, "..", "d4"))
CFG_REAL = os.path.join(R, "config_runtime_p99_D2A.json")
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:400] if det and not cond else ""), flush=True)


def copia_escalera(td, nombre="ESCALERA_C3.json", cambia=None):
    """Una copia del ESCALERA real (byte a byte) o, con `cambia`, una FORJADA a partir de él (dict → dict)."""
    d = os.path.join(td, "fallidas"); os.makedirs(d, exist_ok=True); f = os.path.join(d, nombre)
    if cambia is None:
        shutil.copyfile(ESC_REAL, f)
    else:
        J = json.load(open(ESC_REAL)); json.dump(cambia(J), open(f, "w"), indent=1, ensure_ascii=False)
    return f


if not os.path.isfile(ESC_REAL) or sha(ESC_REAL) != AC.FALLIDAS_REVISADAS["C3"]["sha256"]:
    print("NO PASA  el ESCALERA_C3.json de la corrida real no está o no es el revisado: %s" % ESC_REAL); sys.exit(1)

# ---------------------------------------------------------------------------------------------------------------- R · receta
rec = {"lector_d4.py": sha(os.path.join(D4C, "lector_d4.py")), "plan_lazo.py": sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": sha(os.path.join(D4C, "config_d4.json")), "evalua_131.py": sha(os.path.join(D4C, "evalua_131.py"))}   # RONDA 11
ok("R.0 · RECETA_EVAL (rt/acta.py, por valor) = el lector, plan_lazo.py, config_d4.json y (RONDA 11) evalua_131.py de este árbol", rec == AC.RECETA_EVAL,
   {k: (v[:16], AC.RECETA_EVAL.get(k, "")[:16]) for k, v in rec.items()})
Aev = dict(tipo="evaluacion", _dir="/x", rt="rt_runtime", politicas={"B1": [], "C2": ["a"], "C2.5": ["b"]}, fallidas=None,
           muestra=dict(conjunto=None, lotes={}, d4=dict(tar_sha256=AC.D4_TAR, ancla_sha256=AC.D4_ANCLA, ensayos_esperados=202,
                                                         politicas=["B1", "C2", "C2.5"], generado="../rt_D4_sellado",
                                                         receta_sha256=dict(AC.RECETA_EVAL, **{"plan_lazo.py": "0" * 64}))))
m = AC.comprueba_evaluacion(Aev)
ok("R.1 · una evaluación con otra receta de D4 → no es la revisada (RECETA_EVAL)", any("RECETA_EVAL" in x for x in m), m)
# ---------------------------------------------------------------------------------------------------------------- F · fallida
with tempfile.TemporaryDirectory(prefix="r9f_") as td:
    buena = copia_escalera(td)
    info, m = AC.veredicto_fallida("C3", buena)
    ok("F.0 · la copia byte a byte del ESCALERA real de C3 → probada (FALLIDA, su motivo, la corrida real)",
       not m and info["veredicto"] == "FALLIDA" and info["motivo"] == AC.FALLIDAS_REVISADAS["C3"]["motivo"] and info["corrida_real"], m)
    for nom, cambia, que in (("F.1 · una FORJADA (dice FALLIDA, otro motivo) → no es el fichero de la corrida real", lambda J: dict(J, motivo="otro"), "corrida real"),
                             ("F.2 · una que dice veredicto OK → no", lambda J: dict(J, veredicto="OK"), "veredicto"),
                             ("F.3 · una de prueba sintética (prueba_sintetica true) → no", lambda J: dict(J, prueba_sintetica=True), "prueba_sintetica"),
                             ("F.4 · una de otra condición (C2) → no", lambda J: dict(J, condicion="C2"), "es de")):
        f = copia_escalera(td, nom[:3] + ".json", cambia)
        info, m = AC.veredicto_fallida("C3", f)
        ok(nom, m and any(que in x for x in m), m)
    ok("F.5 · el ESCALERA de C3 declarado como fallida de C2 → no", AC.veredicto_fallida("C2", buena)[1])
    ok("F.6 · B1 fallida → no (se corre siempre)", AC.veredicto_fallida("B1", buena)[1])
    ok("F.7 · un ESCALERA que no existe → no", AC.veredicto_fallida("C3", os.path.join(td, "no.json"))[1])
    # comprueba_evaluacion: las cuatro = construidas + fallidas probadas
    base = dict(Aev, _dir=td, muestra=dict(Aev["muestra"], d4=dict(Aev["muestra"]["d4"], receta_sha256=dict(AC.RECETA_EVAL))))
    i0, _ = AC.veredicto_fallida("C3", buena)
    F_ok = {"C3": dict(escalera=os.path.relpath(buena, td), **i0)}
    pol = lambda m: [x for x in m if "políticas" in x or "fallidas" in x or "B1" in x or "D4: el diseño" in x]
    ok("F.8 · evaluación con B1, C2, C2.5 y C3 FALLIDA probada → ni las políticas ni la fallida ni el diseño generado fallan",
       not pol(AC.comprueba_evaluacion(dict(base, fallidas=F_ok))), pol(AC.comprueba_evaluacion(dict(base, fallidas=F_ok))))
    ok("F.9 · … sin la fallida (C3 sencillamente ausente) → no vale (rc ≠ 0 en todas las puertas)",
       any("políticas" in x for x in AC.comprueba_evaluacion(dict(base, fallidas=None))), AC.comprueba_evaluacion(dict(base, fallidas=None)))
    forj = copia_escalera(td, "forjada.json", lambda J: dict(J, motivo="forjado"))
    i1, _ = AC.veredicto_fallida("C3", forj)
    ok("F.10 · … con la fallida forjada (y el acta apuntando su sha) → no", any("fallidas sin probar" in x for x in AC.comprueba_evaluacion(
        dict(base, fallidas={"C3": dict(escalera=os.path.relpath(forj, td), **i1)}))))
    ok("F.11 · … con el sha del acta distinto del de disco → no", any("fallidas sin probar" in x for x in AC.comprueba_evaluacion(
        dict(base, fallidas={"C3": dict(F_ok["C3"], sha256="0" * 64)}))))
    ok("F.12 · … con C3 a la vez construida y fallida → no", any("a la vez" in x for x in AC.comprueba_evaluacion(
        dict(base, politicas=dict(base["politicas"], C3=["c"]), fallidas=F_ok))))
    m13 = AC.comprueba_evaluacion(dict(base, fallidas=F_ok, muestra=dict(base["muestra"], d4=dict(base["muestra"]["d4"], politicas=list(AC.POLITICAS_EVAL)))))
    ok("F.13 · … con el diseño generado con C3 dentro (y C3 fallida) → no", any("D4: el diseño" in x for x in m13), m13)
    ok("F.14 · politicas_del_diseno de una evaluación con C3 fallida = B1, C2, C2.5", AC.politicas_del_diseno(dict(base, fallidas=F_ok)) == ["B1", "C2", "C2.5"])
    Bf = dict(base, politicas={"C2": ["a"], "C2.5": ["b"], "C3": ["c"]}, fallidas=None)
    ok("F.15 · B1 ausente → no", any("B1" in x for x in AC.comprueba_evaluacion(Bf)))

# ---------------------------------------------------------------------------------------------------------------- escribe_acta --fallida
def arbol9(td):
    D = AS.arbol(td)
    for k, b in ((1, "rvg_1"), (2, "rvg_2")):
        AS.escribe(os.path.join(td, b, "corre_rt.sh"), "#!/bin/bash\nK=%d; D=%d; COPIA=%s\n" % (k, 180 + k, b))
        AS.escribe(os.path.join(td, b, "cyclone_b%d.xml" % (180 + k)), "<cyclone/>\n")
    G = os.path.join(td, "rv_guiones")
    AS.escribe(os.path.join(G, "params", "MANIFIESTO.json"), "[]\n"); AS.escribe(os.path.join(G, "params", "A1.yaml"), "a: 1\n")
    shutil.copy(CFG_REAL, os.path.join(D, "cfg_real.json")); shutil.copy(os.path.join(R, "plan_lazo.py"), os.path.join(D, "plan_lazo.py"))
    for x in sorted(os.listdir(os.path.join(R, "rt"))):
        if x.endswith(".py"):
            shutil.copy(os.path.join(R, "rt", x), os.path.join(D, "rt", x))
    os.makedirs(os.path.join(td, "d4")); os.makedirs(os.path.join(td, "actas"), exist_ok=True)
    for x in ("lector_d4.py", "config_d4.json", "empaqueta_d4.py", "evalua_131.py"):   # RONDA 11: y el conductor del §13.1 (receta)
        shutil.copy(os.path.join(D4C, x), os.path.join(td, "d4", x))
    return D, G


def escribe_acta(td, salida, politicas=("B1", "C2.5"), extra=(), tipo="prueba", cfg=None):
    D = os.path.join(td, "rt_runtime"); j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    salida = os.path.join(td, "actas", salida)
    a = ["--salida", salida, "--tipo", tipo, "--nota", "acta de la batería de la ronda 9", "--rt", D,
         "--runtime-config", cfg or os.path.join(D, "cfg.json"), "--rango", os.path.join(D, "rango.json"), "--rango-origen", "batería",
         "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"), "--guiones", os.path.join(td, "rv_guiones"),
         "--holgura-zona", "cruce", "--py-rt", sys.executable, "--rt-memo", os.path.join(D, "a.json")]
    for p in politicas:
        a += ["--politica", "C2.5=" + j, "--c25-sha", sha(j)] if p == "C2.5" else (["--politica", p + "=" + os.path.join(td, "no_hay_" + p + ".json")] if p in ("C2", "C3") else ["--politica", p])
    if tipo == "prueba":
        a.append("--es-prueba")
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "escribe_acta.py")] + a + list(extra), capture_output=True, text=True, env=ENV)
    return o, salida, (sha(salida) if os.path.exists(salida) else None)


def lector(td, acta, s, orden="listas", extra=(), prueba=True):
    return subprocess.run([sys.executable, "-B", os.path.join(td, "d4", "lector_d4.py"), orden, "--acta", acta, "--acta-sha", s]
                          + list(extra) + (["--prueba"] if prueba else []), capture_output=True, text=True, env=ENV)


def sorteo(k, maq="gpuedge"):
    return dict(trial_id="D4F_S%d" % k, particion="D4", maquina=maq, d=0.70 + 0.01 * k, l=0.0, th=0.0, semilla_sim=k, latencia_s=0.0,
                k_v=1.0, k_w=1.0, retardo_s=0.0, celda=k, subconjunto="FALSO")


with tempfile.TemporaryDirectory(prefix="r9e_") as td:
    D, G = arbol9(td); buena = copia_escalera(td)
    o, acta, s = escribe_acta(td, "f_ok.json", extra=["--fallida", "C3=" + buena, "--d4-generado"])
    ok("E.0 · (control) escribe_acta de prueba --d4-generado sin tar de prueba → no (lo de siempre)", s is None and "SINTETICA" in o.stderr, o.stderr[-200:])
    S_ = [("gpuedge", "rvg_1", sorteo(1)), ("gpuedge", "rvg_2", sorteo(2))]
    tar, st, anc, n = DF.construye(td, os.path.join(td, "d4"), S_)
    reg = os.path.join(td, "registro_prueba_d4.jsonl")
    base = ["--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar, "--d4-registro-prueba", reg, "--d4-ensayos", "2"]
    o, acta, s = escribe_acta(td, "f_ok.json", extra=base + ["--fallida", "C3=" + buena])
    A = AC.lee(acta, s) if s else {}
    ok("E.1 · escribe_acta (prueba) B1 + C2.5 + --fallida C3=<copia del ESCALERA real> → escrita; «fallidas» con sha, veredicto, motivo y la corrida real; "
       "el ESCALERA en la lista blanca; el resumen la imprime FALLIDA, NO CONSTRUIDA",
       s and A["fallidas"]["C3"]["sha256"] == AC.FALLIDAS_REVISADAS["C3"]["sha256"] and A["fallidas"]["C3"]["veredicto"] == "FALLIDA"
       and any(r.endswith("ESCALERA_C3.json") for r in A["ficheros"]) and "C3: FALLIDA, NO CONSTRUIDA" in o.stdout
       and A["muestra"]["d4"]["politicas"] == ["B1", "C2.5"], o.stderr[-300:])
    for nom, cambia in (("E.2 · … con un ESCALERA forjado → no se escribe", lambda J: dict(J, motivo="forjado")),
                        ("E.3 · … con uno que dice OK → no se escribe", lambda J: dict(J, veredicto="OK")),
                        ("E.4 · … con uno de prueba sintética → no se escribe", lambda J: dict(J, prueba_sintetica=True))):
        f = copia_escalera(td, nom[:3] + ".json", cambia)
        o, _, s2 = escribe_acta(td, nom[:3] + "_acta.json", extra=base + ["--fallida", "C3=" + f])
        ok(nom, s2 is None and "no está probada" in o.stderr, o.stderr[-200:])
    o, _, s2 = escribe_acta(td, "e5.json", politicas=("B1", "C2.5", "C3"), extra=base + ["--fallida", "C3=" + buena])
    ok("E.5 · C3 en --politica y en --fallida → no se escribe", s2 is None and "o se construye o es fallida" in o.stderr, o.stderr[-200:])
    o, _, s2 = escribe_acta(td, "e6.json", politicas=("C2.5",), extra=base + ["--fallida", "B1=" + buena])
    ok("E.6 · --fallida B1 → no se escribe", s2 is None and "no está probada" in o.stderr, o.stderr[-200:])
    EV = ["--d4-generado", "--d4-tar-sha", AC.D4_TAR, "--d4-ancla", AC.D4_ANCLA, "--d4-ensayos", str(AC.D4_ENSAYOS)]
    o, _, s2 = escribe_acta(td, "ev1.json", tipo="evaluacion", politicas=("B1", "C2", "C2.5"), extra=EV, cfg=os.path.join(D, "cfg_real.json"))
    ok("E.7 · evaluación con B1, C2, C2.5 y SIN --fallida → rc ≠ 0 (V2: una política ausente sin su veredicto)", s2 is None and "V2" in o.stderr and "FALLIDA" in o.stderr, o.stderr[-300:])
    o, _, s2 = escribe_acta(td, "ev2.json", tipo="evaluacion", politicas=("B1", "C2", "C2.5"), extra=EV + ["--fallida", "C3=" + buena], cfg=os.path.join(D, "cfg_real.json"))
    ok("E.8 · … con --fallida C3 probada → pasa V1/V2/D4 y se para DESPUÉS (sin --vista-d2a)", s2 is None and "--vista-d2a" in o.stderr and "V2" not in o.stderr, o.stderr[-300:])
    f = copia_escalera(td, "e9.json", lambda J: dict(J, motivo="forjado"))
    o, _, s2 = escribe_acta(td, "ev3.json", tipo="evaluacion", politicas=("B1", "C2", "C2.5"), extra=EV + ["--fallida", "C3=" + f], cfg=os.path.join(D, "cfg_real.json"))
    ok("E.9 · … con --fallida C3 forjada → rc ≠ 0", s2 is None and "no está probada" in o.stderr, o.stderr[-300:])
    # AC.lee: el ESCALERA cambiado en disco después del acta → ninguna puerta la lee
    os.chmod(buena, 0o644); viejo = open(buena, "rb").read(); open(buena, "ab").write(b" ")
    try:
        AC.lee(acta, s); ok("E.10 · el ESCALERA de la fallida cambiado tras el acta → AC.lee la rechaza (todas las puertas)", False)
    except AC.Rechazo as e:
        ok("E.10 · el ESCALERA de la fallida cambiado tras el acta → AC.lee la rechaza (todas las puertas)", "sin probarla" in str(e), e)
    open(buena, "wb").write(viejo)
    # ------------------------------------------------------------------------------------------------ X1/X2 · el lector
    o, actb, sb = escribe_acta(td, "f_b.json", extra=base + ["--fallida", "C3=" + buena], politicas=("B1",))   # otra acta (sólo B1)
    GEN = os.path.join(td, "rt_D4_sellado")
    r = lector(td, acta, s)
    ok("L.1 · lector listas SIN congelado → se niega (X1) y no deja nada", r.returncode != 0 and "congelado" in r.stderr and not os.path.exists(GEN), r.stderr[-200:])
    forj = os.path.join(td, "actas", "forjada.json")
    json.dump(dict(esquema="no_es_un_acta/0", tipo="prueba", rt="../rt_runtime", muestra=dict(d4=dict(json.load(open(acta))["muestra"]["d4"]))),
              open(forj, "w"))
    r = lector(td, forj, sha(forj))
    ok("L.0 · lector listas con un «acta» forjada (otro esquema, sin lista blanca) → se niega (X2) y no deja nada",
       r.returncode != 0 and ("lista blanca" in r.stderr or "rt/acta.lee" in r.stderr) and not os.path.exists(GEN), r.stderr[-200:])
    AS.congelado_de_acta(acta, s)
    am = os.path.join(D, "rt", "acta.py"); va = open(am).read(); open(am, "a").write("# retocado\n")
    r = lector(td, acta, s); open(am, "w").write(va)
    ok("L.2 · rt/acta.py del runtime del acta retocado → el lector no lo usa (no es el de la lista blanca)", r.returncode != 0 and "lista blanca" in r.stderr and not os.path.exists(GEN), r.stderr[-200:])
    AS.congelado_de_acta(actb, sb)
    r = lector(td, acta, s)
    ok("L.3 · con el congelado de OTRA acta → se niega", r.returncode != 0 and "no es el del acta" in r.stderr and not os.path.exists(GEN), r.stderr[-200:])
    AS.congelado_de_acta(acta, s)
    lk = open(GEN + ".lock", "a+"); fcntl.flock(lk.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    r = lector(td, acta, s); lk.close()
    ok("L.4 · el cerrojo del lector tomado por otro → se niega", r.returncode != 0 and "otro lector" in r.stderr and not os.path.exists(GEN), r.stderr[-200:])
    r = lector(td, acta, s); J = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
    ok("L.5 · con su congelado: genera (2 ensayos × 2 políticas construidas: la fallida no tiene trabajos)",
       r.returncode == 0 and J.get("trabajos") == 4, r.stdout[-200:] + r.stderr[-300:])
    AC._GEN.clear(); C = AC.conjunto(A) if r.returncode == 0 else {}
    ok("L.6 · el conjunto generado no tiene ningún trabajo de C3", C and not any(e["politica"] == "C3" for e in C.values()), list(C)[:4])
    AS.congelado_de_acta(actb, sb)
    r = lector(td, actb, sb)
    ok("L.7 · otra acta con las listas de la primera generadas → se niega por la regla de UNA apertura (antes que «no se pisa»)",
       r.returncode != 0 and "OTRA acta" in r.stderr, r.stderr[-200:])
    r = lector(td, acta, s, orden="retira", extra=["--autoriza", "  "])
    ok("L.8 · retira sin autorización → se niega y no aparta nada", r.returncode != 0 and "autoriza" in r.stderr and os.path.isdir(GEN), r.stderr[-200:])
    r = lector(td, actb, sb, orden="retira", extra=["--autoriza", "PRUEBA de la batería"])
    ok("L.9 · retira con OTRA acta → se niega (las listas no son suyas)", r.returncode != 0 and "no de ésta" in r.stderr and os.path.isdir(GEN), r.stderr[-200:])
    r = lector(td, acta, s, orden="retira", extra=["--autoriza", "PRUEBA de la batería (Adrián no; FALSO)"])
    ok("L.10 · retira con autorización → aparta (no borra) rt_D4_sellado a rt_D4_sellado.retirado_<n> y lo apunta",
       r.returncode == 0 and not os.path.exists(GEN) and any(x.startswith("rt_D4_sellado.retirado_") for x in os.listdir(td))
       and any(json.loads(l).get("resultado") == "listas_retiradas" for l in open(reg)), r.stderr[-200:])
    r = lector(td, actb, sb); J = json.loads(r.stdout.strip().splitlines()[-1]) if r.returncode == 0 else {}
    ok("L.11 · después de retirarlas con autorización, la otra acta sí genera (2 trabajos: sólo B1)", r.returncode == 0 and J.get("trabajos") == 2, r.stderr[-300:])
    # una extracción FALLIDA de otra acta también cuenta (registro propio)
    reg2 = os.path.join(td, "registro_prueba_2.jsonl")
    tar_m, st_m, anc_m, _ = DF.construye(os.path.join(td, "otro"), os.path.join(td, "d4"), S_[:1], nombre="D4_MIENTE_SINTETICA", ensayos=2) \
        if os.makedirs(os.path.join(td, "otro")) is None else (None,) * 4
    for x in os.listdir(td):                                          # lo generado de la batería, fuera (para escribir actas nuevas)
        if x.startswith("rt_D4_sellado") and os.path.isdir(os.path.join(td, x)):
            for raiz_, dirs, fs in os.walk(os.path.join(td, x)):
                os.chmod(raiz_, 0o700)
            shutil.rmtree(os.path.join(td, x))
    o, actm, sm = escribe_acta(td, "f_m.json", extra=["--d4-generado", "--d4-tar-sha", st_m, "--d4-ancla", anc_m, "--d4-tar-prueba", tar_m,
                                                      "--d4-registro-prueba", reg2, "--d4-ensayos", "2"])
    o, actn, sn = escribe_acta(td, "f_n.json", extra=["--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar,
                                                      "--d4-registro-prueba", reg2, "--d4-ensayos", "2"])
    AS.congelado_de_acta(actm, sm); r = lector(td, actm, sm)
    ok("L.12 · (preparación) un tar que miente: la extracción de esa acta falla tras autorizar", r.returncode != 0 and "ensayos" in r.stderr, r.stderr[-200:])
    AS.congelado_de_acta(actn, sn); r = lector(td, actn, sn)
    ok("L.13 · otra acta, con el mismo registro → se niega: la extracción fallida también fue una apertura",
       r.returncode != 0 and "OTRA acta" in r.stderr, r.stderr[-200:])
    # abre: una extracción de listas cuenta para la regla de una apertura
    LDm = importlib.util.spec_from_file_location("lector_d4_bat9", os.path.join(td, "d4", "lector_d4.py")); LD = importlib.util.module_from_spec(LDm)
    LDm.loader.exec_module(LD)
    x1 = os.path.join(td, "art.txt"); open(x1, "w").write("artefacto inventado\n")
    man_sin = os.path.join(td, "EVAL_sin_acta.json"); man_con = os.path.join(td, "EVAL_con_acta.json")
    LD.escribe_congelado(man_sin, "PRUEBA bat 9", tar_m, st_m, {"B1": [x1], "C2": [x1], "C2.5": [x1], "C3": {"fallida": buena}}, [x1], [x1])
    LD.escribe_congelado(man_con, "PRUEBA bat 9", tar_m, st_m, {"B1": [x1], "C2": [x1], "C2.5": [x1], "C3": {"fallida": buena}}, [x1, actm], [x1])
    sal = os.path.join(td, "resultados_D4_sellados_bat9")
    try:
        LD.abre(man_sin, st_m, "batería 9", d4=tar_m, registro=reg2, salidas=sal, analizador="sintetico", prueba=True); e = None
    except LD.Denegada as e_:
        e = e_
    ok("L.14 · abre con un manifiesto que NO congela el acta cuyas listas se extrajeron → se niega (otra apertura)", e is not None and "listas" in str(e), e)
    try:
        LD.abre(man_con, st_m, "batería 9", d4=tar_m, registro=reg2, salidas=sal, analizador="sintetico", prueba=True); e = None
    except LD.Denegada as e_:
        e = e_
    except Exception as e_:
        e = e_
    ok("L.15 · … con uno que SÍ la congela → pasa esa regla (sigue y se para por otra cosa del tar falso, o abre)",
       e is None or "listas" not in str(e), e)

# ---------------------------------------------------------------------------------------------------------------- B · prepara_acta del bucle
with tempfile.TemporaryDirectory(prefix="r9b_") as td:
    D, G = arbol9(td)
    S_ = [("gpuedge", "rvg_1", sorteo(1)), ("gpuedge", "rvg_2", sorteo(2))]
    tar, st, anc, n = DF.construye(td, os.path.join(td, "d4"), S_)
    reg = os.path.join(td, "registro_prueba_d4.jsonl")
    o, acta, s = escribe_acta(td, "b.json", extra=["--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar,
                                                   "--d4-registro-prueba", reg, "--d4-ensayos", "2"])
    sp = importlib.util.spec_from_file_location("bucle_rt_r9", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)
    BR.raiz = lambda m: td
    # RONDA 21 (D3′): la A6000 ya no se salta las guardas de raíz, ni genera (importa el paquete): esta prueba es de lo que pasa ANTES de
    # generar, que es de gpuedge, así que va con --maquina gpuedge y el bucle «corriendo» desde el runtime del mundo (sólo cambia eso)
    BR.__file__ = os.path.join(D, "bucle_rt.py")
    a = types.SimpleNamespace(maquina="gpuedge", etiqueta="R9B", bancos=1, lotes=["D4"], acta=acta, acta_sha=s, prueba_senal=None,
                              prueba_lote_repetido=None, es_prueba=True)
    try:
        BR.prepara_acta(a); rc = 0
    except SystemExit as e_:
        rc = e_.code
    log = open(os.path.join(td, "bucle_gpuedge_R9B.log")).read() if os.path.exists(os.path.join(td, "bucle_gpuedge_R9B.log")) else ""
    ok("B.0 · prepara_acta con un acta de D4 generado y SIN congelado → PARA 6 por el congelado, sin llamar al lector (no hay rt_D4_sellado ni intento en su registro)",
       rc == 6 and "congelado" in log and not os.path.exists(os.path.join(td, "rt_D4_sellado")) and not os.path.exists(reg), (rc, log[-200:]))
    AS.congelado_de_acta(acta, s)
    try:
        r0 = BR.prepara_acta(a); rc = 0
    except SystemExit as e_:
        rc = e_.code; r0 = {}
    ok("B.1 · con el congelado: prepara_acta NO genera (lo deja «pendiente» para main, dentro del cerrojo)",
       rc == 0 and (r0.get("generado") or {}).get("pendiente") and not os.path.exists(os.path.join(td, "rt_D4_sellado")) and not os.path.exists(reg), (rc, r0.get("generado")))
    M = json.load(open(os.path.join(D, "congelado.json"))); M["runtime_config"] = "rango.json"; json.dump(M, open(os.path.join(D, "congelado.json"), "w"))
    try:
        BR.prepara_acta(a); rc = 0
    except SystemExit as e_:
        rc = e_.code
    log = open(os.path.join(td, "bucle_gpuedge_R9B.log")).read()
    ok("B.2 · un congelado con el acta bien pero otra configuración → PARA 6 (se comprueba entero, no sólo el sha del acta)",
       rc == 6 and "no es el del acta" in log.splitlines()[-1], log.splitlines()[-1][-200:])
    ok("B.3 · aviso_generado: sin listas generadas, nada", BR.aviso_generado(AC.lee(acta, s)) == "")
    gen = open(os.path.join(R, "bucle_rt.py")).read()
    pa = gen[gen.index("def prepara_acta("):gen.index("def _para(")]; mn = gen[gen.index("def main("):]
    ok("B.4 · el bucle generado: prepara_acta no llama al lector; main lo llama DESPUÉS de toma_cerrojos y de vivos_de_bancos, tras la prueba de carga y ANTES de la prueba previa",
       "genera_listas_d4(" not in pa and mn.index("ce = b.toma_cerrojos()") < mn.index("vv = b.vivos_de_bancos(") < mn.index("b.prueba_carga_sola()")
       < mn.index("genera_listas_d4(") < mn.index("pv = b.prueba_previa()"))
    AS.congelado_de_acta(acta, s)
    r = lector(td, acta, s)
    A_ = AC.lee(acta, s); av = BR.aviso_generado(A_) if r.returncode == 0 else ""
    ok("B.5 · aviso_generado con las listas generadas: dice que siguen valiendo para esta acta y da la orden exacta (retira, el acta, su sha, --autoriza, --prueba)",
       "retira --acta %s --acta-sha %s --autoriza" % (A_["_ruta"], s) in av and "--prueba" in av and "NO se borra" in av, av[-300:] + r.stderr[-200:])
    av2 = BR.aviso_generado(dict(A_, _sha="0" * 64)) if r.returncode == 0 else ""
    ok("B.6 · … y con OTRA acta sobre esas listas: dice que son de otra acta (su sha) y no que «siguen valiendo»",
       "OTRA acta" in av2 and s[:16] in av2 and "siguen" not in av2 and "YA ESTÁN GENERADAS para esta acta" not in av2, av2[-300:])

# ---------------------------------------------------------------------------------------------------------------- V4 · informe
with tempfile.TemporaryDirectory(prefix="r9v4_") as td:
    D = AS.mundo_informe(td, R)
    ids = ("T1", "T2", "T3")
    EJ = [AS.entrada("RT_%s__%s" % (p.replace("C2.5", "C25"), t), lote="L_gpuedge", maquina="gpuedge") for t in ids for p in ("B1", "C2.5")]
    acta, s = AS.acta(td, conjunto=EJ)
    # la C3 FALLIDA, con su veredicto (copia byte a byte del real), en el acta y en su lista blanca
    buena = copia_escalera(td); Aj = json.load(open(acta)); i0, _ = AC.veredicto_fallida("C3", buena)
    Aj["fallidas"] = {"C3": dict(escalera=os.path.relpath(buena, td), **i0)}; Aj["ficheros"][os.path.relpath(buena, td)] = sha(buena)
    json.dump(Aj, open(acta, "w"), indent=1, ensure_ascii=False); s = sha(acta)
    cj = os.path.join(D, "congelado.json"); M = json.load(open(cj)); M["acta"]["sha256"] = s; json.dump(M, open(cj, "w")); cs = sha(cj)
    A = AC.lee(acta, s)

    def fila(e, exito=1, excl=False, cat=None, motivo=None):
        return dict(trial_id=e["trial_id_lista"], trabajo=e["trabajo"], politica=e["politica"], celda=int(e["trial_id_lista"][1:]),
                    exito_seguro=exito, t_cruce=5.0, holgura_min=0.05, n_recolocaciones=0, n_replanificaciones=0, n_recuperaciones=0,
                    n_oscilaciones=0, choque_o_parada=0, abortado=1 - exito, motivo_fin="x", categoria=cat, excluido=excl,
                    motivo_exclusion=motivo, fallo_politica=0)

    def escribe_filas(nombre, filas):
        f = os.path.join(td, nombre)
        open(f, "w").write("".join(json.dumps(x) + "\n" for x in filas))
        json.dump(dict(acta_sha256=s, congelado_sha256=cs, conjunto_sha256=AC.sha_conjunto(A), filas_sha256=sha(f), n_filas=len(filas),
                       analiza_sha256=(json.load(open(cj)).get("ficheros") or {}).get("analiza_runtime.py"), faltan={}, sellados_sin_abrir=[],
                       conjunto_maquina="gpuedge"), open(f + ".procedencia.json", "w"))
        return f

    def inf(f, prog=None, cong=None):
        return subprocess.run([sys.executable, "-I", "-B", prog or os.path.join(D, "informe_fase8.py"), "--acta", acta, "--acta-sha", s,   # RONDA 10: -I
                               "--congelado", cong or cj, "--es-prueba", "--n-boot", "50", "--filas", f], capture_output=True, text=True, env=ENV)
    by = {e["trabajo"]: e for e in EJ}
    g = [fila(by[t]) for t in by]
    Fg = escribe_filas("fg.jsonl", g)
    o = inf(Fg)
    ok("V4.0 · la vía buena (informe del runtime del acta, código del congelado): rc 0, imprime el sha de rt/metricas.py y «n = 3 en cada política»",
       o.returncode == 0 and "rt/metricas.py %s" % sha(os.path.join(D, "rt", "metricas.py"))[:16] in o.stdout and "n = 3 en cada política" in o.stdout,
       o.stdout[-500:] + o.stderr[-300:])
    ok("F.16 · el informe imprime C3 «fallida, no construida: <motivo de la escalera>» sin tasa, y ninguna pareada con C3",
       ("C3: fallida, no construida: %s" % AC.FALLIDAS_REVISADAS["C3"]["motivo"]) in o.stdout and "C3    n" not in o.stdout
       # RONDA 16 (I174): «C3 vs …» sale ahora en la familia de Holm (no hechas, p = 1); lo que no puede haber es una PAREADA con C3
       and not any(("C3 vs" in l or "vs C3" in l) and "dif. éxito" in l for l in o.stdout.splitlines())
       and "C3 FALLIDA, no construida" in o.stdout, o.stdout[-800:])
    # RONDA 16 (I174): Holm ya está decidido (m = 3): quedan las dos pendientes de esta acta sin decisiones (X6 y menor 4)
    # RONDA 18 (§21 del protocolo del 24-nov): la familia son las 6 secundarias (m = 6); sólo cambia la condición esperada
    ok("S.0 · imprime las dos decisiones pendientes (X6 y menor 4) y la línea SECUNDARIA de cada política; Holm, decidido (RONDA 18: m = 6)",
       o.stdout.count("DECISIÓN PENDIENTE") == 2 and o.stdout.count("SECUNDARIA 3/3") == 2 and "familia de Holm: m = 6" in o.stdout, o.stdout[-800:])
    ex = [dict(f, excluido=True, categoria=10, motivo_exclusion="registro: algo") if (f["politica"], f["trial_id"]) == ("C2.5", "T2") else f for f in g]
    o = inf(escribe_filas("fx.jsonl", ex))
    ok("S.1 · T2 excluido en C2.5 → comunes 2 de 3; SECUNDARIA de C2.5 2/3 (la exclusión cuenta como no éxito) y la de B1 3/3",
       o.returncode == 0 and "ensayos comunes 2 de 3" in o.stdout and "C2.5  SECUNDARIA 2/3" in o.stdout and "B1    SECUNDARIA 3/3" in o.stdout, o.stdout[-800:])
    c3 = dict(fila(by["RT_B1__T1"]), politica="C3", trabajo="RT_C3__T1")
    o = inf(escribe_filas("fc3.jsonl", g + [c3]))
    ok("F.17 · una fila de C3 (la fallida) → PARA", o.returncode != 0 and "FALLIDA" in o.stderr, o.stderr[-200:])
    todos = [dict(f, excluido=True, categoria=10, motivo_exclusion="registro: algo") if f["politica"] == "B1" else f for f in g]
    o = inf(escribe_filas("fz.jsonl", todos))
    ok("V4.9 · ningún ensayo común → PARA (no hay tasas con el mismo denominador)", o.returncode != 0 and "ningún ensayo común" in o.stderr, o.stderr[-200:])
    # el código cambiado después de congelar
    mt = os.path.join(D, "rt", "metricas.py"); vm = open(mt).read(); open(mt, "a").write("# X4: cambiado tras congelar\n")
    o = inf(Fg); open(mt, "w").write(vm)
    ok("V4.1 · rt/metricas.py cambiado tras congelar (X4) → PARA «el código no es el congelado»", o.returncode != 0 and "no es el congelado" in o.stderr and "rt/metricas.py" in o.stderr, o.stderr[-200:])
    it = os.path.join(D, "informe_fase8.py"); vi = open(it).read(); open(it, "a").write("# cambiado\n")
    o = inf(Fg); open(it, "w").write(vi)
    ok("V4.2 · informe_fase8.py cambiado tras congelar → PARA", o.returncode != 0 and "informe_fase8.py" in o.stderr and "no es el congelado" in o.stderr, o.stderr[-200:])
    nx = os.path.join(D, "rt", "zz_nuevo.py"); open(nx, "w").write("# de más\n")
    o = inf(Fg); os.remove(nx)
    ok("V4.3 · un rt/*.py de más que el congelado no trae → PARA", o.returncode != 0 and "zz_nuevo" in o.stderr, o.stderr[-200:])
    ot = os.path.join(td, "otro_sitio"); os.makedirs(ot); shutil.copy(it, ot); shutil.copytree(os.path.join(D, "rt"), os.path.join(ot, "rt"))
    o = inf(Fg, prog=os.path.join(ot, "informe_fase8.py"))
    ok("V4.4 · el informe copiado (con su rt/) fuera del runtime del acta (X5) → PARA", o.returncode != 0 and "nunca una copia" in o.stderr, o.stderr[-200:])
    shutil.copy(cj, ot)
    o = inf(Fg, prog=os.path.join(ot, "informe_fase8.py"), cong=os.path.join(ot, "congelado.json"))
    ok("V4.5 · … y con una copia del congelado al lado (todo igual byte a byte) → PARA: su carpeta no es el RT del acta",
       o.returncode != 0 and "RT=" in o.stderr, o.stderr[-200:])
    shutil.copy(it, os.path.join(D, "informe_otro.py"))
    o = inf(Fg, prog=os.path.join(D, "informe_otro.py")); os.remove(os.path.join(D, "informe_otro.py"))
    ok("V4.6 · el informe con otro nombre, en la carpeta del runtime → PARA", o.returncode != 0 and "informe_fase8.py" in o.stderr, o.stderr[-200:])
    # el guardián de metricas: por la ruta resuelta
    fz = os.path.join(td, "falso", "informe_fase8.py"); os.makedirs(os.path.dirname(fz))
    open(fz, "w").write("import sys; sys.path.insert(0, %r)\nfrom rt import metricas as ME\nME.lazo([])\n" % D)
    o = subprocess.run([sys.executable, "-B", fz], capture_output=True, text=True, env=ENV)
    ok("V4.7 · un programa que se llama informe_fase8.py pero NO es el del runtime → metricas.lazo se niega (ruta resuelta, no el nombre)",
       o.returncode != 0 and "sólo se llama desde informe_fase8.py" in o.stderr, o.stderr[-200:])
    # la n distinta de los comunes (lazo devuelve otra n): PARA
    sp = importlib.util.spec_from_file_location("informe_r9", os.path.join(D, "informe_fase8.py")); IN = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(IN)
    IN.ME = types.SimpleNamespace(lazo=lambda C, n_boot: {"B1": {"n": 3}, "C2.5": {"n": 2}}, pareadas=lambda C: {})
    try:
        IN.cuenta(g, ["B1", "C2.5"], 10); rc = 0; msg = ""
    except SystemExit as e_:
        rc = 1; msg = str(e_)
    ok("V4.8 · metricas.lazo devuelve una n distinta de los ensayos comunes → PARA «no es el mismo denominador»", rc and "mismo denominador" in msg, msg)

# ---------------------------------------------------------------------------------------------------------------- X3 · manifiesto del lector
with tempfile.TemporaryDirectory(prefix="r9x3_") as td:
    D = AS.mundo_informe(td, R)
    acta, s = AS.acta(td, conjunto=[])
    buena = copia_escalera(td); Aj = json.load(open(acta)); i0, _ = AC.veredicto_fallida("C3", buena)
    Aj["fallidas"] = {"C3": dict(escalera=os.path.relpath(buena, td), **i0)}; Aj["ficheros"][os.path.relpath(buena, td)] = sha(buena)
    os.makedirs(os.path.join(td, "rv_guiones", "params"), exist_ok=True); a1 = os.path.join(td, "rv_guiones", "params", "A1.yaml"); open(a1, "w").write("a: 1\n")
    Aj["ficheros"][os.path.relpath(a1, td)] = sha(a1)
    c2 = os.path.join(td, "c2_politica.json"); open(c2, "w").write("{}\n"); Aj["ficheros"][os.path.relpath(c2, td)] = sha(c2)
    Aj["politicas"]["C2"] = [os.path.relpath(c2, td)]                # las tres construidas (B1, C2, C2.5) y C3 fallida
    Aj["muestra"]["d4"] = dict(tar_sha256="a" * 64, receta_sha256={"lector_d4.py": "b" * 64, "config_d4.json": "c" * 64})
    json.dump(Aj, open(acta, "w"), indent=1, ensure_ascii=False); s = sha(acta)
    A = AC.lee(acta, s); cj = os.path.join(D, "congelado.json"); cs = sha(cj)
    bl = AC.blanca(A); c25 = [AC.ab(A, r) for r in A["politicas"]["C2.5"]]
    lec = os.path.join(td, "d4", "lector_d4.py"); os.makedirs(os.path.dirname(lec), exist_ok=True)
    Mb = dict(d4=dict(sha256_tar="a" * 64),
              condiciones={"B1": dict(estado="congelada", ficheros={a1: sha(a1)}), "C2.5": dict(estado="congelada", ficheros={r: bl[r] for r in c25}),
                           "C2": dict(estado="fallida", escalera=dict(ruta=buena, sha256=sha(buena))), "C3": dict(estado="fallida", escalera=dict(ruta=buena, sha256=sha(buena)))},
              runtime=dict(ficheros={A["_ruta"]: s, cj: cs}), evaluacion=dict(ficheros={lec: "b" * 64}))
    m = AC.comprueba_manifiesto_d4(A, Mb, cj, cs)
    ok("X3.0 · un manifiesto que trae C2 FALLIDA y el acta la tiene construida → no es el del acta", any("C2 está construida" in x for x in m), m)
    Mb["condiciones"]["C2"] = dict(estado="congelada", ficheros={c2: sha(c2)})
    ok("X3.1 · el manifiesto DEL ACTA (B1 = su A1.yaml, C2.5 = su joblib, C3 fallida con el mismo veredicto, el acta y el congelado dentro) → vale",
       AC.comprueba_manifiesto_d4(A, Mb, cj, cs) == [], AC.comprueba_manifiesto_d4(A, Mb, cj, cs))
    for nom, cambia, que in (
            ("X3.2 · C3 congelada (con un fichero) en vez de fallida → no", lambda M: M["condiciones"].update(C3=dict(estado="congelada", ficheros={a1: sha(a1)})), "C3"),
            ("X3.3 · C3 fallida con OTRO veredicto → no", lambda M: M["condiciones"]["C3"]["escalera"].update(sha256="0" * 64), "otro veredicto"),
            ("X3.4 · B1 con otro fichero (el rango) → no", lambda M: M["condiciones"].update(B1=dict(estado="congelada", ficheros={AC.ab(A, A["rango"]): bl[AC.ab(A, A["rango"])]})), "B1"),
            ("X3.5 · sin el acta → no", lambda M: M["runtime"]["ficheros"].pop(A["_ruta"]), "no congela esta acta"),
            ("X3.6 · sin el congelado → no", lambda M: M["runtime"]["ficheros"].pop(cj), "no congela el congelado"),
            ("X3.7 · otro tar → no", lambda M: M["d4"].update(sha256_tar="9" * 64), "tar"),
            ("X3.8 · un fichero ajeno a la lista blanca → no", lambda M: M["evaluacion"]["ficheros"].update({os.path.join(td, "ajeno.json"): "e" * 64}), "lista blanca")):
        Mx = json.loads(json.dumps(Mb)); cambia(Mx); m = AC.comprueba_manifiesto_d4(A, Mx, cj, cs)
        ok(nom, any(que in x for x in m), m)
    src = open(os.path.join(R, "analiza_runtime.py")).read()
    ok("X3.9 · analiza_runtime comprueba el manifiesto contra el acta ANTES de abrir ningún sellado",
       src.index("AC.comprueba_manifiesto_d4(A, Mf,") < src.index("crudo = ME.abre_d4(fj"))
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
