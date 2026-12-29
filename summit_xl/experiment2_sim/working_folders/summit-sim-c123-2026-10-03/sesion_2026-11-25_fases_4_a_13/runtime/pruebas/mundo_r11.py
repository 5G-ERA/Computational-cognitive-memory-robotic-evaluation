#!/usr/bin/env python3
"""RONDA 11 (27-nov-2026): el mundo de prueba de prueba_ronda11.py, para otras baterías (d4/prueba_lector_d4.py): un árbol con el
runtime, c25/ y comun/ de verdad (copiados), el C2.5 v2, llm_comun.py, d4/ con el lector, su config, el empaquetador y el conductor,
y vista_politica.py de la recogida; una D4 FALSA; y un acta de PRUEBA (B1 + C2 seca + C2.5 v2 + C3 fallida) para un tar dado.
Todo inventado salvo lo que se COPIA (ver prueba_ronda11.py). Nada de modelos de lenguaje.
  import mundo_r11 as MW; td, D, G = MW.arbol11(T, R); acta, s, reg, o = MW.acta11(td, D, G, R, tar, st, ancla, n)"""
import json, os, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
sha = AS.sha
C25_131 = ("_hilos.py", "c25_comun.py", "c25_modelo.py", "candidatos.py", "rec_c25.py", "evalua_c25.py")


def rutas(R):
    SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
    RV2 = os.path.join(SES, "sesion_2026-11-26_recogida_v2"); ORIG = os.path.join(SES, "sesion_2026-11-25_fases_4_a_13")
    return dict(ESC_REAL=os.path.join(RV2, "c2c3_local", "real", "C3", "escalera_C3_E1", "ESCALERA_C3.json"),
                # RONDA 24: el ESCALERA real de la C2 de Kimi K2.5 FALLIDA con la regla de antes (se copia byte a byte; no se abre)
                ESC_C2_REAL=os.path.join(RV2, "c2c3_mantle", "kimi-k2.5", "real", "C2", "escalera_C2_E1", "ESCALERA_C2.json"),
                J_V2=os.path.join(RV2, "construccion", "c25", "congelado_E0", "c25_congelado.joblib"), GV2=os.path.join(RV2, "guiones_v2"),
                C2_SECA=os.path.join(ORIG, "llm", "pruebas", "corrida_20261126_165029", "corridas", "C2_seco", "politica_consenso_C2.json"),
                D4C=os.path.normpath(os.path.join(R, "..", "d4")), CFG_REAL=os.path.join(R, "config_runtime_p99_D2A.json"), ORIG=ORIG)


def arbol11(T, R):
    X = rutas(R); CFG_REAL, ORIG, J_V2, D4C, GV2, ESC_REAL = X['CFG_REAL'], X['ORIG'], X['J_V2'], X['D4C'], X['GV2'], X['ESC_REAL']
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


def acta11(td, D, G, R, tar, st, anc, n, nombre="acta_r11.json", extra=(), env=None):
    C2_SECA = rutas(R)["C2_SECA"]; ENV = env or dict(os.environ)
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
