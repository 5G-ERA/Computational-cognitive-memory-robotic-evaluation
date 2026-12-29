#!/usr/bin/env python3
"""Batería de la RONDA 11 (27-nov-2026; runtime_humo/RONDA11.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo
inventado, en temporales propios que se borran, salvo lo que sólo se COPIA: el ESCALERA_C3.json de la corrida REAL de C3 (para
declararla fallida, como la ronda 10), el C2.5 v2 congelado (recogida_v2/construccion/c25/congelado_E0, por su sha), el código de
c25/ y comun/, llm/llm_comun.py, la C2 SECA de llm/pruebas/corrida_20261126_165029 (respuestas sintéticas; su consenso es Python)
y vista_politica.py de la recogida (guiones_v2, por su sha). La D4 es FALSA (…SINTETICA….tar, hecha aquí, registros inventados).
  G1 · d4/evalua_131.py, el único conductor del §13.1: la vía buena de punta a punta; evalua_c25 --d4-autorizado a mano PARA;
       es_salida_autorizada sólo con el testigo; el modelo, el código y la apertura los fija el manifiesto; una evaluación por
       acta (repetir, otra apertura, otro registro: PARA); la salida lleva acta, apertura, manifiesto, modelo y prueba.
  G2 · la etiqueta sale del acta: --mapas/--python a mano PARAN; sin «etiquetado_d4» con el analizador real PARA; un guion, un
       mapa o el intérprete que no casan PARAN; huella_b1.py está en config_d4.json; vista_politica se ejecuta desde sus bytes.
  M1 · el veto por contenido (rt/acta.veta_contenido_d4 y lector_d4.veta_contenido): una copia de la vista PARA en el informe;
       una copia con un byte cambiado, por la forma; y lo que NO cubre (evalua_c25 sobre una copia: riesgo residual, medido).
  M2 · la sección §13.1 del informe: con la salida del conductor apuntada, sí; con una forjada o de otra acta, PARA; sin ella, lo dice.
  python3 -B pruebas/prueba_ronda11.py [RUNTIME]     (con un python que tenga numpy, sklearn y joblib: c25/.venv)
"""
import glob, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
from rt import acta as AC      # noqa: E402
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
RV2 = os.path.join(SES, "sesion_2026-11-26_recogida_v2")
ORIG = os.path.join(SES, "sesion_2026-11-25_fases_4_a_13")
ESC_REAL = os.path.join(RV2, "c2c3_local", "real", "C3", "escalera_C3_E1", "ESCALERA_C3.json")
J_V2 = os.path.join(RV2, "construccion", "c25", "congelado_E0", "c25_congelado.joblib")
GV2 = os.path.join(RV2, "guiones_v2")
C2_SECA = os.path.join(ORIG, "llm", "pruebas", "corrida_20261126_165029", "corridas", "C2_seco", "politica_consenso_C2.json")
D4C = os.path.normpath(os.path.join(R, "..", "d4"))
CFG_REAL = os.path.join(R, "config_runtime_p99_D2A.json")
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
C25_131 = ("_hilos.py", "c25_comun.py", "c25_modelo.py", "candidatos.py", "rec_c25.py", "evalua_c25.py")
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:500] if det and not cond else ""), flush=True)


for f, s in ((ESC_REAL, AC.FALLIDAS_REVISADAS["C3"]["sha256"]), (J_V2, AC.C25_V2_SHA)):
    if not os.path.isfile(f) or sha(f) != s:
        print("NO PASA  falta %s o no tiene su sha" % f); sys.exit(1)


def arbol11(T):
    """T/raiz: el árbol (runtime con rt/*.py de verdad, c25/ y comun/ de verdad, el C2.5 v2, llm_comun.py, d4/ con el lector, su
    config, el empaquetador y el conductor) y T/sesion_2026-11-26_recogida_v2/guiones_v2/vista_politica.py (el de la recogida):
    la carpeta de guiones que config_d4.json nombra, relativa al lector del árbol."""
    td = os.path.join(T, "raiz"); D = AS.arbol(td)
    for k, b in ((1, "rvg_1"), (2, "rvg_2")):
        AS.escribe(os.path.join(td, b, "corre_rt.sh"), "#!/bin/bash\nK=%d; D=%d; COPIA=%s\n" % (k, 180 + k, b))
        AS.escribe(os.path.join(td, b, "cyclone_b%d.xml" % (180 + k)), "<cyclone/>\n")
    G = os.path.join(td, "rv_guiones")
    AS.escribe(os.path.join(G, "params", "MANIFIESTO.json"), "[]\n"); AS.escribe(os.path.join(G, "params", "A1.yaml"), "a: 1\n")
    shutil.copy(CFG_REAL, os.path.join(D, "cfg.json")); shutil.copy(os.path.join(R, "plan_lazo.py"), os.path.join(D, "plan_lazo.py"))
    AS.escribe(os.path.join(D, "rango.json"), json.dumps({"rango": {"d": [0.4, 1.2], "l": [-0.2, 0.2], "th": [-20.0, 20.0]}}))
    for x in sorted(os.listdir(os.path.join(R, "rt"))):
        if x.endswith(".py"):
            shutil.copy(os.path.join(R, "rt", x), os.path.join(D, "rt", x))
    for x in C25_131:
        shutil.copy(os.path.join(ORIG, "c25", x), os.path.join(td, "c25", x))
    shutil.copy(os.path.join(ORIG, "comun", "categorias.py"), os.path.join(td, "comun", "categorias.py"))
    for x in ("c25_congelado.joblib", "C25_CONGELADO.json"):
        shutil.copyfile(os.path.join(os.path.dirname(J_V2), x), os.path.join(td, "c25", "congelado_E0", x))
    os.makedirs(os.path.join(td, "llm")); shutil.copy(os.path.join(ORIG, "llm", "llm_comun.py"), os.path.join(td, "llm", "llm_comun.py"))
    os.makedirs(os.path.join(td, "d4")); os.makedirs(os.path.join(td, "actas")); os.makedirs(os.path.join(td, "fallidas"))
    for x in ("lector_d4.py", "config_d4.json", "empaqueta_d4.py", "evalua_131.py"):
        shutil.copy(os.path.join(D4C, x), os.path.join(td, "d4", x))
    gv = os.path.join(T, "sesion_2026-11-26_recogida_v2", "guiones_v2"); os.makedirs(gv)
    shutil.copy(os.path.join(GV2, "vista_politica.py"), os.path.join(gv, "vista_politica.py"))
    shutil.copyfile(ESC_REAL, os.path.join(td, "fallidas", "ESCALERA_C3.json"))
    return td, D, G


def d4_falsa(td, n=8, nombre="D4_R11_SINTETICA"):
    """D4 FALSA de n ensayos (n/2 celdas × 2) con la forma de la de verdad (sorteos en corridas/) y los registros con la forma de
    analiza_rc (registros_completos.jsonl) para el analizador SINTÉTICO. Desenlaces inventados (la mitad éxitos)."""
    LD = DF._mod(os.path.join(td, "d4"), "lector_d4"); EM = DF._mod(os.path.join(td, "d4"), "empaqueta_d4")
    C = os.path.join(td, nombre); regs = []
    for k in range(1, n + 1):
        tid = "D4F_R11_%d" % k; celda = (k + 1) // 2; exito = (k % 2 == 0)
        s = dict(trial_id=tid, particion="D4", maquina="gpuedge", d=0.70, l=0.0, th=0.0, semilla_sim=k, latencia_s=0.0, k_v=1.0, k_w=1.0,
                 retardo_s=0.0, celda=celda, subconjunto="FALSO")
        c = os.path.join(C, "gpuedge", "rvg_%d" % (1 + k % 2), "corridas"); os.makedirs(c, exist_ok=True)
        open(os.path.join(c, tid + ".jsonl"), "a").write(json.dumps(dict(trial_id=tid, sorteo=s, estado="FALSO")) + "\n")
        regs.append(dict(trial_id=tid, particion="D4", celda=celda, subconjunto="FALSO", maquina="gpuedge", excluido=False,
                         robot_estimated_position_values=dict(d=0.45 + 0.05 * k, l=-0.04 + 0.01 * k, t=-4.0 + k),
                         localisation_covariance=[0.0004 * k, 0.0, 0.0005, 0.001 * k], left_clearance=0.03 + 0.01 * k,
                         right_clearance=0.06 - 0.004 * k, approach_velocity=0.1, angular_velocity=0.0,
                         success_label=exito, failure_category=None if exito else 6, nota="FALSO"))
    open(os.path.join(C, "gpuedge", "registros_completos.jsonl"), "w").write("".join(json.dumps(r) + "\n" for r in regs))
    s_arbol, txt = LD.sha_carpeta(C)[:2]
    open(C + ".sha256-manifiesto", "w").write(txt)
    r = EM.empaqueta(C, n)
    return C + ".tar", r["sha256_tar"], s_arbol, n


def acta11(td, D, G, tar, st, anc, n, nombre="acta_r11.json", extra=()):
    """Acta de PRUEBA con escribe_acta (B1 + C2.5 v2 + C3 fallida con la copia del ESCALERA real) y la C2 SECA añadida a mano
    (como las rondas 9 y 10), con su llm_comun.py; el congelado del runtime. Devuelve (acta, sha, registro de prueba)."""
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"); acta = os.path.join(td, "actas", nombre)
    reg = os.path.join(td, "registro_prueba_d4_%s.jsonl" % nombre[:-5])
    a = [sys.executable, "-B", os.path.join(R, "escribe_acta.py"), "--salida", acta, "--tipo", "prueba", "--es-prueba",
         "--nota", "acta de PRUEBA de la batería de la ronda 11 (D4 FALSA)", "--rt", D, "--runtime-config", os.path.join(D, "cfg.json"),
         "--rango", os.path.join(D, "rango.json"), "--rango-origen", "batería", "--banco", os.path.join(td, "rvg_1"), "--banco",
         os.path.join(td, "rvg_2"), "--guiones", G, "--holgura-zona", "cruce", "--py-rt", sys.executable, "--rt-memo", os.path.join(D, "a.json"),
         "--politica", "B1", "--politica", "C2.5=" + j, "--c25-sha", sha(j), "--fallida", "C3=" + os.path.join(td, "fallidas", "ESCALERA_C3.json"),
         "--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar, "--d4-registro-prueba", reg, "--d4-ensayos", str(n)] + list(extra)
    o = subprocess.run(a, capture_output=True, text=True, env=ENV)
    if o.returncode:
        return None, None, reg, o
    c2 = os.path.join(td, "c2_seca", "politica_consenso_C2.json"); os.makedirs(os.path.dirname(c2), exist_ok=True); shutil.copyfile(C2_SECA, c2)
    Aj = json.load(open(acta)); Ad = os.path.dirname(acta); rel = lambda p: os.path.relpath(p, Ad)
    lc = os.path.join(td, "llm", "llm_comun.py")
    Aj["politicas"]["C2"] = [rel(c2)]; Aj["ficheros"][rel(c2)] = sha(c2); Aj["ficheros"][rel(lc)] = sha(lc)
    Aj["llm_comun"] = dict(fichero=rel(lc), sha256=sha(lc)); Aj["muestra"]["d4"]["politicas"] = ["B1", "C2", "C2.5"]
    json.dump(Aj, open(acta, "w"), indent=1, ensure_ascii=False); open(acta, "a").write("\n"); s = sha(acta)
    AS.congelado_de_acta(acta, s)
    return acta, s, reg, o


def lector(td, orden, args, prueba=True):
    return subprocess.run([sys.executable, "-B", os.path.join(td, "d4", "lector_d4.py"), orden] + list(args) + (["--prueba"] if prueba else []),
                          capture_output=True, text=True, env=ENV)


def conductor(td, acta, s, apertura, prueba=True, aislado=True, extra=()):
    return subprocess.run([sys.executable] + (["-I"] if aislado else []) + ["-B", os.path.join(td, "d4", "evalua_131.py"), "--acta", acta,
                           "--acta-sha", s, "--apertura", apertura, "--motivo", "batería 11 (FALSO)"] + (["--prueba"] if prueba else []) + list(extra),
                          capture_output=True, text=True, env=ENV)


def evalua_c25(td, vista, modelo, aut="batería 11 (FALSO)"):
    c = os.path.join(td, "c25")
    return subprocess.run([sys.executable, "-B", os.path.join(c, "evalua_c25.py"), "--modelo", modelo, "--vista", vista]
                          + (["--d4-autorizado", aut] if aut else []), capture_output=True, text=True, env=ENV, cwd=c)


AYUDA = r'''
import json, sys, importlib.util, types, hashlib
d4dir, ops = sys.argv[1], json.loads(open(sys.argv[2]).read())
sp = importlib.util.spec_from_file_location("lector_d4", d4dir + "/lector_d4.py"); LD = importlib.util.module_from_spec(sp); sp.loader.exec_module(LD)
out = []
for op, kw in ops:
    try:
        if op == "es_salida":
            out.append(dict(ok=LD.es_salida_autorizada(kw)))
        elif op == "es_salida_forjado":                   # un módulo «conductor» FALSO con un secreto y una fila forjada
            m = types.ModuleType("d4_evalua_131"); m.__file__ = d4dir + "/evalua_131.py"; m._TOKEN_131 = "x" * 64
            m._SHA_131 = LD.sha(d4dir + "/evalua_131.py"); sys.modules["d4_evalua_131"] = m
            if kw.get("fila"):                             # la fila forjada, escrita a mano en el registro (no con registra)
                ap = json.load(open(kw["apertura"] + "/APERTURA.json"))
                open(ap["registro"], "a").write(json.dumps(dict(n=999, resultado="evaluacion_131_inicio", token_sha256=LD._sha_txt(m._TOKEN_131),
                    apertura=ap["n"], acta_sha256=ap["acta_sha256"], pid=kw["pid"] if kw.get("pid") else __import__("os").getpid(),
                    conductor_sha256=m._SHA_131, sha_congelado=ap["sha_congelado"], FORJADA=True)) + "\n")
            out.append(dict(ok=LD.es_salida_autorizada(kw["apertura"] + "/vista_D4.jsonl")))
        elif op == "abre":
            r = LD.abre(**kw); out.append(dict(ok=True, n=r["n"], filas=r["filas"], ap=r))
        elif op == "escribe":
            out.append(dict(ok=True, sha=LD.escribe_congelado(**kw)))
        elif op == "modulo_malo":
            LD.GUIONES_SHA256["vista_politica.py"] = "0" * 64; LD._modulo("vista_politica.py"); out.append(dict(ok=True))
        elif op == "veta":
            LD.veta_contenido(kw["ruta"], kw["registros"], kw.get("permitida")); out.append(dict(ok=True))
    except Exception as e:
        out.append(dict(ok=False, error="%s: %s" % (type(e).__name__, e)))
print(json.dumps(out, ensure_ascii=False, default=str))
'''


def ayuda(td, ops):
    h = os.path.join(td, "ayuda_r11.py"); open(h, "w").write(AYUDA)
    f = os.path.join(td, "ops_r11.json"); json.dump(ops, open(f, "w"))
    o = subprocess.run([sys.executable, "-B", h, os.path.join(td, "d4"), f], capture_output=True, text=True, env=ENV)
    try:
        return json.loads(o.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return [dict(ok=False, error="la ayuda no contestó: " + o.stderr[-400:])] * len(ops)


def registro(reg):
    return [json.loads(l) for l in open(reg) if l.strip()] if os.path.exists(reg) else []


# ================================================================================================================ G1 · el conductor
with tempfile.TemporaryDirectory(prefix="r11g_") as T:
    td, D, G = arbol11(T); tar, st, anc, n = d4_falsa(td)
    acta, s, reg, o = acta11(td, D, G, tar, st, anc, n)
    ok("G.prep · acta de PRUEBA B1 + C2 (seca) + C2.5 v2 + C3 fallida, D4 FALSA de %d ensayos" % n, s, (o.stderr if o else "")[-400:])
    A = AC.lee(acta, s); j = AC.ab(A, A["politicas"]["C2.5"][0]); c2 = AC.ab(A, A["politicas"]["C2"][0]); a1 = os.path.join(G, "params", "A1.yaml")
    ok("G.0 · la receta del acta lleva evalua_131.py con el sha del conductor del árbol",
       A["muestra"]["d4"]["receta_sha256"].get("evalua_131.py") == sha(os.path.join(td, "d4", "evalua_131.py")), A["muestra"]["d4"]["receta_sha256"])
    comun = ["--autoriza", "PRUEBA batería 11 (no es Adrián)", "--d4", tar, "--sha-d4", st, "--b1", a1, "--runtime", os.path.join(D, "cfg.json"),
             "--evaluacion", os.path.join(D, "rt", "metricas.py"), "--c2", c2, "--c25", j, "--acta", acta, "--acta-sha", s]
    man = os.path.join(td, "EVAL_r11.json")
    r = lector(td, "congela", ["--salida", man] + comun)
    M = json.load(open(man)) if r.returncode == 0 else {}
    ev = (M.get("evaluacion") or {}).get("ficheros") or {}
    cod = [os.path.realpath(os.path.join(td, "c25", x)) for x in C25_131] + [os.path.realpath(os.path.join(td, "comun", "categorias.py")),
                                                                            os.path.realpath(os.path.join(td, "llm", "llm_comun.py"))]
    ok("G.1 · congela: el manifiesto congela por su cuenta el conductor y TODO el código del §13.1 (c25/, comun/, rt/*.py, llm_comun.py)",
       r.returncode == 0 and os.path.realpath(os.path.join(td, "d4", "evalua_131.py")) in ev and all(c in ev for c in cod)
       and all(os.path.realpath(x) in ev for x in glob.glob(os.path.join(D, "rt", "*.py"))), r.stderr[-300:])
    # un manifiesto escrito a mano SIN el código del §13.1 (como el M1 de la revisión 10): abre lo para
    m_sin = os.path.join(td, "EVAL_sin_codigo.json")
    res = ayuda(td, [["escribe", dict(salida=m_sin, autoriza="PRUEBA a mano", d4=tar, sha_d4=st, condiciones={"B1": [a1], "C2": [c2], "C2.5": [j],
                       "C3": {"fallida": os.path.join(td, "fallidas", "ESCALERA_C3.json")}}, runtime=[os.path.join(D, "cfg.json"), acta,
                       os.path.join(D, "congelado.json")], evaluacion=[os.path.join(D, "rt", "metricas.py")])]])
    sal = os.path.join(td, "resultados_D4_sellados_r11")
    abre_kw = lambda m, **k: ["abre", dict(dict(congelado=m, sha_d4=st, motivo="batería 11", d4=tar, registro=reg, salidas=sal, analizador="sintetico",
                                                prueba=True, acta=acta, acta_sha=s), **k)]
    res = ayuda(td, [abre_kw(m_sin)])
    ok("G.2 · abre con un manifiesto a mano SIN el código del §13.1 → PARA, antes de autorizar", res[0]["ok"] is False and "§13.1" in res[0]["error"], res)
    res = ayuda(td, [abre_kw(man, registro=os.path.join(td, "otro_registro.jsonl"))])
    ok("G.3 · abre --prueba con un registro que no es el del acta de prueba → PARA (una evaluación por acta)", res[0]["ok"] is False and "registro" in res[0]["error"], res)
    res = ayuda(td, [abre_kw(man)])
    ap = (res[0].get("ap") or {}) if res[0].get("ok") else {}
    apd = os.path.join(sal, "apertura_%03d" % ap["n"]) if ap else None
    ok("G.4 · abre con el manifiesto de congela (D4 FALSA, analizador sintético, vista_politica de la recogida desde sus bytes) → %s filas" % ap.get("filas"),
       res[0].get("ok") and ap.get("filas") == n, res)
    ok("G.5 · APERTURA.json apunta el conductor, la vista, meta y los registros extraídos (M1)",
       ap and ap.get("conductor_131_sha256") == sha(os.path.join(td, "d4", "evalua_131.py")) and ap.get("registros_sha256") and ap.get("registros_todos_sha256")
       and ap.get("meta_sha256"), {k: ap.get(k) for k in ("conductor_131_sha256", "registros_sha256", "meta_sha256")})
    fila_ab = [x for x in registro(reg) if x.get("resultado") == "abierta"]
    ok("G.6 · la fila «abierta» del registro lleva los sha de la vista, meta y registros (lo que veta el contenido)",
       fila_ab and fila_ab[-1].get("meta_sha256") and fila_ab[-1].get("registros_todos_sha256") and fila_ab[-1].get("registros_sha256"), fila_ab[-1:])
    vista = os.path.join(apd, "vista_D4.jsonl")
    # --- ataques de la revisión 10 contra la vía
    r = evalua_c25(td, vista, j)
    ok("G.7 · (E0 de la revisión 10) evalua_c25 --d4-autorizado A MANO, con el modelo congelado → PARA (ya no es la vía)",
       r.returncode != 0 and "no es una vista de D4" in r.stderr, r.stderr[-200:] or r.stdout[-200:])
    otro = os.path.join(td, "otro", "c25_otro.joblib"); os.makedirs(os.path.dirname(otro))
    rr = subprocess.run([sys.executable, "-B", "-c", "import sys; sys.path.insert(0, %r); from c25_modelo import carga, guarda; m = carga(%r); m.umbral = 0.05; guarda(m, %r)"
                         % (os.path.join(td, "c25"), j, otro)], capture_output=True, text=True, env=ENV, cwd=os.path.join(td, "c25"))
    r = evalua_c25(td, vista, otro)
    ok("G.8 · (E1) … con OTRO modelo (el congelado con umbral 0,05) → PARA", rr.returncode == 0 and r.returncode != 0 and "no es una vista de D4" in r.stderr, (rr.stderr[-200:], r.stderr[-200:]))
    res = ayuda(td, [["es_salida", vista], ["es_salida_forjado", dict(apertura=apd)], ["es_salida_forjado", dict(apertura=apd, fila=True, pid=1)]])
    ok("G.9 · es_salida_autorizada fuera del conductor → no; con un módulo «conductor» FALSO y sin fila → no; con una fila forjada de otro pid → no",
       [x.get("ok") for x in res] == [False, False, False], res)
    res = ayuda(td, [["es_salida_forjado", dict(apertura=apd, fila=True, pid=None)]])
    AYP = [x for x in registro(reg) if x.get("resultado") == "evaluacion_131_inicio"]
    ok("G.9b · RIESGO RESIDUAL medido: un programa que FORJA a propósito el módulo y una fila con SU pid en el registro pasa el testigo "
       "(el testigo cierra la vía cómoda, no la falsificación deliberada). Se limpia la fila forjada", res[0].get("ok") is True, res)
    _lin = [x for x in registro(reg) if not x.get("FORJADA")]                 # primero se lee, luego se reescribe
    open(reg, "w").write("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in _lin))
    o = conductor(td, acta, s, apd, aislado=False)
    ok("G.10 · el conductor sin python -I → PARA", o.returncode != 0 and "python -I" in o.stderr, o.stderr[-200:])
    o = conductor(td, acta, s, apd, extra=["--modelo", otro])
    ok("G.11 · el conductor no tiene --modelo: el modelo es el del acta (argparse lo rechaza)", o.returncode != 0 and "--modelo" in o.stderr, o.stderr[-200:])
    o = conductor(td, acta, s, apd, prueba=False)
    ok("G.12 · el conductor sin --prueba sobre una apertura de prueba → PARA", o.returncode != 0 and "PRUEBA" in o.stderr, o.stderr[-200:])
    # cambios DESPUÉS de congelar: cada uno PARA, sin evaluar (y sin gastar la evaluación)
    def cambia_y_corre(ruta, nuevo):
        v = open(ruta, "rb").read(); open(ruta, "wb").write(nuevo(v))
        try:
            return conductor(td, acta, s, apd)
        finally:
            open(ruta, "wb").write(v)
    camb = []
    for nom, ruta in (("evalua_c25.py (B = 200, el E2)", os.path.join(td, "c25", "evalua_c25.py")), ("c25_comun.py", os.path.join(td, "c25", "c25_comun.py")),
                      ("candidatos.py", os.path.join(td, "c25", "candidatos.py")), ("comun/categorias.py", os.path.join(td, "comun", "categorias.py")),
                      ("rt/supervisor.py", os.path.join(D, "rt", "supervisor.py")), ("rt/metricas.py", os.path.join(D, "rt", "metricas.py")),
                      ("llm_comun.py", os.path.join(td, "llm", "llm_comun.py")), ("el joblib del C2.5", j)):
        o = cambia_y_corre(ruta, (lambda v: v.replace(b"B = 2000", b"B = 200")) if "B = 200" in nom else (lambda v: v + b"\n# cambiado tras congelar\n"))
        camb.append((nom, o.returncode, (o.stderr.strip().splitlines() or [""])[-1][:120]))
    ok("G.13 · el código del §13.1 o el modelo cambiados tras congelar (evalua_c25, c25_comun, candidatos, categorias, rt/supervisor, rt/metricas, "
       "llm_comun, el joblib) → el conductor PARA en todos", all(rc != 0 and "PARA" in e for _, rc, e in camb), camb)
    ok("G.14 · … y ninguno gastó la evaluación (ninguna «evaluacion_131_inicio» en el registro)",
       not any(x.get("resultado") == "evaluacion_131_inicio" for x in registro(reg)), [x.get("resultado") for x in registro(reg)][-5:])
    # la vía buena
    o = conductor(td, acta, s, apd)
    E = os.path.join(apd, "EVALUACION_131.json"); J = json.load(open(E)) if o.returncode == 0 and os.path.exists(E) else {}
    ok("G.15 · la vía buena: el conductor con el acta y la apertura → rc 0, EVALUACION_131.json escrito", o.returncode == 0 and J, o.stderr[-400:])
    ok("G.16 · la salida lleva el acta, la apertura, el manifiesto, el modelo (el C2.5 v2 del acta), el código, el intérprete y PRUEBA",
       J and J["acta"]["sha256"] == s and J["apertura"]["n"] == ap["n"] and J["manifiesto"]["sha256"] == sha(man) and J["modelo"]["sha256"] == AC.C25_V2_SHA
       and J["prueba"] is True and "PRUEBA" in J["aviso"] and J["codigo"] and J["interprete"]["aislado"] is True, {k: J.get(k) for k in ("acta", "modelo", "prueba")})
    L = (J.get("seccion_13_1") or {}).get("lecturas") or {}
    # RONDA 16 (L131): la lectura ya no está pendiente: «politica» principal, «runtime» secundaria; B1, referencia secundaria
    ok("G.17 · (M2, D-RT7) el §13.1 de B1, C2 y C2.5 con rt/metricas.offline, en las dos lecturas (política y runtime), con el acuerdo C2 ~ C2.5 y "
       "(RONDA 16) la lectura decidida: «politica» principal, «runtime» secundaria, B1 referencia secundaria",
       sorted(L) == ["politica", "runtime"] and all(set(J["condiciones"]) <= set(L[x]["offline"]) and "acuerdo_C2_C2.5" in L[x]["offline"] for x in L)
       and J["seccion_13_1"].get("principal") == "politica" and J["seccion_13_1"].get("secundaria") == "runtime"
       and J["seccion_13_1"].get("referencia_secundaria") == ["B1"] and "DECISIÓN PENDIENTE" not in J["seccion_13_1"]["decision"]
       and L["politica"]["acepta_n"]["B1"] == J["n_filas"], {k: L[k].get("acepta_n") for k in L})
    ok("G.18 · el C2.5 de la salida es el de evalua_c25.evalua (métricas e IC) y el acuerdo con la C2 del acta (no un fichero libre)",
       (J.get("c25") or {}).get("metricas", {}).get("n") == J.get("n_filas") and (J.get("c25") or {}).get("acuerdo_con_c2", {}).get("n") == J.get("n_filas"), J.get("c25"))
    rg = registro(reg); ini = [x for x in rg if x.get("resultado") == "evaluacion_131_inicio"]; fin = [x for x in rg if x.get("resultado") == "evaluada_131"]
    ok("G.19 · el registro apunta la evaluación: «evaluacion_131_inicio» (pid, sha del secreto, conductor, modelo, código) y «evaluada_131» con el sha de la salida",
       len(ini) == 1 and len(fin) == 1 and fin[0]["salida_sha256"] == sha(E) and ini[0].get("token_sha256") and ini[0].get("modelo_sha256") == AC.C25_V2_SHA
       and ini[0].get("codigo_sha256"), (ini, fin))
    ok("G.20 · la salida es de sólo lectura y la vista no ha cambiado", not (os.stat(E).st_mode & 0o222) and sha(vista) == ap["vista_sha256"])
    o = conductor(td, acta, s, apd)
    ok("G.21 · (E4) repetir la evaluación con la misma acta → PARA («una sola vez por acta y condición»)", o.returncode != 0 and "ya se evaluó" in o.stderr, o.stderr[-200:])
    res = ayuda(td, [abre_kw(man)])
    ap2 = os.path.join(sal, "apertura_%03d" % res[0]["n"]) if res[0].get("ok") else None
    o = conductor(td, acta, s, ap2) if ap2 else None
    # RONDA 15 (aclaración A2 del acta, REVISION_RONDA14 m1): la segunda apertura con el MISMO manifiesto en el mismo registro ya no se
    # permite: PARA en abre, y el conductor no llega a correr (antes: se abría y el conductor paraba por «ya se evaluó»)
    ok("G.22 · (RONDA 15, A2) otra apertura con el mismo manifiesto en el mismo registro → PARA en abre («ESTE manifiesto»), sin apertura nueva",
       not res[0].get("ok") and "ESTE manifiesto" in str(res[0].get("error")) and ap2 is None, (res, o.stderr[-200:] if o else None))
    r = evalua_c25(td, vista, j)
    ok("G.23 · y después de la vía buena, evalua_c25 --d4-autorizado a mano sigue PARANDO (el testigo está cerrado)", r.returncode != 0, r.stderr[-200:])
    # ------------------------------------------------------------ M1 · el veto por contenido
    cp = os.path.join(td, "copia", "v.jsonl"); os.makedirs(os.path.dirname(cp)); shutil.copyfile(vista, cp)
    cp2 = os.path.join(td, "copia", "v2.jsonl"); open(cp2, "w").write(open(vista).read().replace('"id"', '"id" ', 1))
    filas_cp2 = [json.loads(l) for l in open(cp2) if l.strip()]
    ok("M1.0 · rt/acta.veta_contenido_d4: la copia byte a byte de la vista → veto por su sha; con un byte cambiado → veto por la forma de sus filas; un fichero cualquiera → nada",
       AC.veta_contenido_d4(A, cp) and AC.veta_contenido_d4(A, cp2) is None and AC.veta_contenido_d4(A, cp2, filas_cp2)
       and AC.veta_contenido_d4(A, a1) is None, (AC.veta_contenido_d4(A, cp), AC.veta_contenido_d4(A, cp2, filas_cp2)))
    vac = os.path.join(td, "copia", "vacio.jsonl"); open(vac, "w").close()
    ok("M1.0b · un fichero VACÍO no se veta (el sha de una vista sin filas no veta nada)", AC.veta_contenido_d4(A, vac) is None, AC.veta_contenido_d4(A, vac))
    res = ayuda(td, [["veta", dict(ruta=cp, registros=[reg])], ["veta", dict(ruta=vista, registros=[reg], permitida=vista)], ["veta", dict(ruta=a1, registros=[reg])]])
    ok("M1.1 · lector_d4.veta_contenido: la copia → PARA; la vista en su sitio (la vía) → pasa; otro fichero → pasa",
       [x.get("ok") for x in res] == [False, True, True], res)
    r = evalua_c25(td, cp, j, aut=None)
    ok("M1.2 · RIESGO RESIDUAL (c25/ no se toca): evalua_c25 SIN --d4-autorizado sobre la copia renombrada sigue leyéndola (rc 0). Lo dice RONDA11.md",
       r.returncode == 0, r.stderr[-200:])
    # ------------------------------------------------------------ M2 · la sección §13.1 del informe (la función, sobre esta acta)
    sp = importlib.util.spec_from_file_location("informe_r11", os.path.join(R, "informe_fase8.py")); IN = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(IN); IN.AC = AC
    S131 = IN.seccion_131(A, E, True)
    ok("M2.0 · informe_fase8.seccion_131 acepta la salida del conductor apuntada en el registro (acta, modelo, lecturas)",
       S131["sha256"] == sha(E) and sorted(S131["lecturas"]) == ["politica", "runtime"] and S131["modelo"]["sha256"] == AC.C25_V2_SHA, S131.get("lecturas"))
    fj = os.path.join(td, "copia", "EVALUACION_131_forjada.json"); Jf = json.load(open(E)); Jf["c25"]["metricas"]["precision_equilibrada"] = 0.99
    json.dump(Jf, open(fj, "w"))
    try:
        IN.seccion_131(A, fj, True); e = None
    except SystemExit as x:
        e = str(x)
    ok("M2.1 · … con una salida forjada (otra métrica, no apuntada) → PARA", e and "evaluada_131" in e, e)
    try:
        IN.seccion_131(A, E, False); e = None
    except SystemExit as x:
        e = str(x)
    ok("M2.2 · … una salida de PRUEBA en un informe que no es de prueba → PARA", e is not None, e)
    I = dict(acta_sha256=s, acta_tipo="prueba", congelado_sha256="0" * 64, informe_sha256="0" * 64, metricas_sha256="0" * 64, acta_py_sha256="0" * 64,
             lista_blanca_n=0, conjunto_sha256="0" * 64, politicas=["B1"], maquinas=["gpuedge"], procedencias=[], fallidas={},
             resultado=dict(ensayos=1, comunes=1, excluidos_en_alguna=0, exclusiones={"B1": {}}, exclusiones_tras_colocar={"B1": {}}, fallos_politica={},
                            lazo={"B1": {}}, secundaria_exclusion_como_no_exito={"B1": dict(exitos=1, n=1, tasa=1.0, excluidos_como_no_exito=0)},
                            holm=dict(decision=None, m_diseno=6), pareadas={}), seccion_13_1=S131)
    tx = IN.texto(I); tx0 = IN.texto(dict(I, seccion_13_1=None))
    # RONDA 16 (L131): los rótulos de las dos lecturas y B1 como referencia secundaria; la línea del conductor sin «pendiente»
    ok("M2.3 · el texto del informe trae la sección §13.1 (C2.5, las dos lecturas de B1/C2/C2.5 rotuladas: «politica · PRINCIPAL» y «runtime · "
       "secundaria», B1 LÍNEA BASE SECUNDARIA —RONDA 17, m4—); sin ella dice que no está",
       "§13.1 (offline sobre D4) ·" in tx and "[runtime · secundaria] C2" in tx and "[politica · PRINCIPAL] B1" in tx and "LÍNEA BASE SECUNDARIA" in tx
       and "DECISIÓN PENDIENTE" not in tx.split("§13.1 (offline")[1] and "§13.1 (offline sobre D4): no está en este informe" in tx0, tx[-900:])

# ================================================================================================================ G2 · la etiqueta
with tempfile.TemporaryDirectory(prefix="r11e_") as T:
    td, D, G = arbol11(T); tar, st, anc, n = d4_falsa(td, n=2, nombre="D4_R11E_SINTETICA")
    acta, s, reg, o = acta11(td, D, G, tar, st, anc, n, "acta_e.json")
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"); a1 = os.path.join(G, "params", "A1.yaml")
    A = AC.lee(acta, s); c2 = AC.ab(A, A["politicas"]["C2"][0])
    comun = ["--autoriza", "PRUEBA batería 11", "--d4", tar, "--sha-d4", st, "--b1", a1, "--runtime", os.path.join(D, "cfg.json"),
             "--evaluacion", os.path.join(D, "rt", "metricas.py"), "--c2", c2, "--c25", j, "--acta", acta, "--acta-sha", s]
    man = os.path.join(td, "EVAL_e.json"); r = lector(td, "congela", ["--salida", man] + comun)
    ok("E.prep · acta y manifiesto de prueba sin etiqueta", r.returncode == 0, r.stderr[-300:])
    sal = os.path.join(td, "resultados_D4_sellados_e")
    base_abre = ["--acta", acta, "--acta-sha", s, "--congelado", man, "--sha-d4", st, "--motivo", "batería 11", "--d4", tar, "--registro", reg, "--salidas", sal]
    mj = os.path.join(td, "MAPAS.json"); json.dump({"gpuedge": {"MUNDO_B1": "x.yaml", "MAPA_NAV": "y.yaml"}}, open(mj, "w"))
    r = lector(td, "abre", base_abre + ["--mapas", mj])
    ok("E.0 · abre con --mapas a mano → PARA («salen del acta»)", r.returncode != 0 and "salen del acta" in r.stderr, r.stderr[-200:])
    r = lector(td, "abre", base_abre + ["--python", sys.executable])
    ok("E.1 · abre con --python a mano → PARA", r.returncode != 0 and "salen del acta" in r.stderr, r.stderr[-200:])
    r = lector(td, "abre", base_abre + ["--analizador", "real"])
    ok("E.2 · abre con el analizador REAL y un acta sin «etiquetado_d4» → PARA antes de autorizar", r.returncode != 0 and "etiquetado_d4" in r.stderr
       and not any(x.get("resultado") == "intento_autorizado" for x in registro(reg)), r.stderr[-200:])
    LD = DF._mod(os.path.join(td, "d4"), "lector_d4")
    ok("E.3 · config_d4.json: el sha COMPLETO de los seis guiones de la etiqueta, huella_b1.py incluido, y son los de rt/acta.GUIONES_D4_EVAL",
       sorted(LD.GUIONES_SHA256) == sorted(AC.GUIONES_ETIQUETA) and LD.GUIONES_SHA256 == AC.GUIONES_D4_EVAL
       and all(sha(os.path.join(GV2, x)) == AC.GUIONES_D4_EVAL[x] for x in AC.GUIONES_ETIQUETA), LD.GUIONES_SHA256)
    res = ayuda(td, [["modulo_malo", {}]])
    ok("E.4 · _modulo con un sha que no casa → PARA (vista_politica se ejecuta desde los bytes comprobados)", res[0]["ok"] is False and "cambió" in res[0]["error"], res)
    # un acta con la etiqueta: los guiones de la recogida (guiones_v2), mapas inventados y el intérprete de esta batería
    mp = os.path.join(td, "mapas_e"); os.makedirs(mp)
    for nm in ("mundo", "nav"):
        open(os.path.join(mp, nm + ".png"), "wb").write(b"png FALSO " + nm.encode()); open(os.path.join(mp, nm + ".yaml"), "w").write("image: %s.png\nresolution: 0.025\n" % nm)
    json.dump({"gpuedge": {"MUNDO_B1": os.path.join(mp, "mundo.yaml"), "MAPA_NAV": os.path.join(mp, "nav.yaml")}}, open(mj, "w"))
    os.remove(os.path.join(D, "congelado.json"))
    acta2, s2, reg2, o = acta11(td, D, G, tar, st, anc, n, "acta_e2.json", extra=["--d4-etiqueta-guiones", GV2, "--d4-etiqueta-mapas", mj,
                                                                                  "--d4-etiqueta-python", sys.executable])
    A2 = AC.lee(acta2, s2) if s2 else {}
    E2 = A2.get("etiquetado_d4") or {}
    bl = AC.blanca(A2) if A2 else {}
    ok("E.5 · escribe_acta --d4-etiqueta-*: el bloque en el acta y los seis guiones, los yaml y sus imágenes EN LA LISTA BLANCA (ampliación declarada)",
       s2 and sorted(E2.get("guiones_sha256") or {}) == sorted(AC.GUIONES_ETIQUETA) and all(os.path.join(GV2, x) in bl for x in AC.GUIONES_ETIQUETA)
       and all(os.path.join(mp, x) in bl for x in ("mundo.yaml", "mundo.png", "nav.yaml", "nav.png")) and E2.get("python", {}).get("sha256"),
       (o.stderr[-300:] if o else "", E2))
    ok("E.6 · rt/acta.comprueba_etiquetado: con este intérprete (sin yaml ni PIL) el bloque no vale para etiquetar", any("python" in x for x in AC.comprueba_etiquetado(A2)),
       AC.comprueba_etiquetado(A2))
    Aev = dict(A2, tipo="evaluacion")
    me = AC.comprueba_etiquetado(Aev)
    ok("E.7 · … y como evaluación, POR VALOR: los mapas no son MAPAS_D4_EVAL, faltan las dos máquinas, el intérprete no es INTERPRETE_D4_EVAL (los guiones sí casan)",
       any("MAPAS_D4_EVAL" in x for x in me) and any("máquinas" in x for x in me) and not any("GUIONES_D4_EVAL" in x for x in me), me)
    ok("E.8 · un acta de evaluación sin «etiquetado_d4» no la acepta rt/acta.comprueba_evaluacion", any("etiquetado_d4" in x for x in AC.comprueba_evaluacion(dict(A, tipo="evaluacion"))),
       [x for x in AC.comprueba_evaluacion(dict(A, tipo="evaluacion")) if "etiquet" in x])
    if s2:
        r = lector(td, "congela", ["--salida", os.path.join(td, "EVAL_e2.json"), "--autoriza", "PRUEBA", "--d4", tar, "--sha-d4", st, "--b1", a1,
                                   "--runtime", os.path.join(D, "cfg.json"), "--evaluacion", os.path.join(D, "rt", "metricas.py"), "--c2", c2, "--c25", j,
                                   "--acta", acta2, "--acta-sha", s2])
        M2 = json.load(open(os.path.join(td, "EVAL_e2.json"))) if r.returncode == 0 else {}
        ev2 = (M2.get("evaluacion") or {}).get("ficheros") or {}
        ok("E.9 · congela con un acta con etiqueta: el manifiesto congela los seis guiones (la ampliación que la revisión 10 no podía, E6) y los mapas",
           r.returncode == 0 and all(os.path.realpath(os.path.join(GV2, x)) in ev2 for x in AC.GUIONES_ETIQUETA)
           and os.path.realpath(os.path.join(mp, "nav.png")) in ev2, r.stderr[-300:])
        r = lector(td, "abre", ["--acta", acta2, "--acta-sha", s2, "--congelado", os.path.join(td, "EVAL_e2.json"), "--sha-d4", st, "--motivo", "batería 11",
                                "--d4", tar, "--registro", reg2, "--salidas", sal, "--analizador", "real"])
        ok("E.10 · abre con esa acta y el analizador real → PARA antes de autorizar: el intérprete no trae yaml ni PIL (en gpuedge, con el de la recogida, abre)",
           r.returncode != 0 and ("python" in r.stderr or "intérprete" in r.stderr) and not any(x.get("resultado") == "intento_autorizado" for x in registro(reg2)),
           r.stderr[-300:])
        open(os.path.join(mp, "nav.png"), "ab").write(b"cambiada")
        r = lector(td, "abre", ["--acta", acta2, "--acta-sha", s2, "--congelado", os.path.join(td, "EVAL_e2.json"), "--sha-d4", st, "--motivo", "batería 11",
                                "--d4", tar, "--registro", reg2, "--salidas", sal, "--analizador", "real"])
        ok("E.11 · una imagen de mapa cambiada después → PARA (el manifiesto no casa con el disco)", r.returncode != 0 and "nav.png" in r.stderr, r.stderr[-300:])

# ================================================================================================================ M1 · el informe (mundo de la ronda 10)
with tempfile.TemporaryDirectory(prefix="r11i_") as td:
    D = AS.mundo_informe(td, R)
    ids = ["T%d" % k for k in range(1, 4)]
    EJ = [AS.entrada("RT_%s__%s" % (p.replace("C2.5", "C25"), t), lote="L_gpuedge", maquina="gpuedge") for t in ids for p in ("B1", "C2.5")]
    acta, s = AS.acta(td, conjunto=EJ); cj = os.path.join(D, "congelado.json"); M = json.load(open(cj)); cs = sha(cj); A = AC.lee(acta, s)
    def fila(e):
        return dict(trial_id=e["trial_id_lista"], trabajo=e["trabajo"], politica=e["politica"], celda=int(e["trial_id_lista"][1:]), exito_seguro=1, t_cruce=5.0,
                    holgura_min=0.05, n_recolocaciones=0, n_replanificaciones=0, n_recuperaciones=0, n_oscilaciones=0, choque_o_parada=0, abortado=0,
                    motivo_fin="x", categoria=None, excluido=False, motivo_exclusion=None, fallo_politica=0)
    F = os.path.join(td, "fg.jsonl"); open(F, "w").write("".join(json.dumps(fila(e)) + "\n" for e in EJ))
    json.dump(dict(acta_sha256=s, congelado_sha256=cs, conjunto_sha256=AC.sha_conjunto(A), filas_sha256=sha(F), n_filas=len(EJ),
                   analiza_sha256=(M.get("ficheros") or {}).get("analiza_runtime.py"), faltan={}, sellados_sin_abrir=[], conjunto_maquina="gpuedge"),
              open(F + ".procedencia.json", "w"))
    inf = lambda: subprocess.run([sys.executable, "-I", "-B", os.path.join(D, "informe_fase8.py"), "--acta", acta, "--acta-sha", s, "--congelado", cj,
                                  "--es-prueba", "--n-boot", "50", "--filas", F], capture_output=True, text=True, env=ENV)
    o = inf()
    ok("M2.4 · el informe sin --evaluacion-131 corre y dice que el §13.1 no está en él", o.returncode == 0 and "§13.1 (offline sobre D4): no está en este informe" in o.stdout,
       o.stderr[-300:])
    rl = AC.registro_lector(A); os.makedirs(os.path.dirname(rl), exist_ok=True)
    open(rl, "w").write(json.dumps(dict(n=1, resultado="abierta", apertura=1, vista_sha256=sha(F), acta_sha256=s)) + "\n")
    o = inf()
    ok("M1.3 · (M1) unas --filas con el sha de una vista apuntada como «abierta» en el registro del lector de esta acta → el informe PARA",
       o.returncode != 0 and "RONDA 11, M1" in o.stderr, o.stderr[-300:])
    os.remove(rl)

print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
