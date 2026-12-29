#!/usr/bin/env python3
"""RONDA 13 (27-nov-2026; runtime_humo/RONDA13.md): el mundo de prueba y el ENSAYO GENERAL del §13.2 de punta a punta, para
prueba_ronda13.py (Mac) y para el humo de gpuedge. Todo FALSO e inventado (D4 …SINTETICA…, episodios sellados FALSOS), salvo
lo que se COPIA: el código del runtime, de c25/, comun/, llm_comun.py, d4/ (lector, config, empaquetador, conductor), el C2.5 v2
(joblib y C25_CONGELADO.json), el ESCALERA_C3.json de la C3 real (copia byte a byte) y la C2 SECA. Nada de modelos de lenguaje.

El ensayo general (REVISION_RONDA12 §4.3, m4.1), con el lector, el conductor, analiza_runtime e informe_fase8 DE VERDAD:
  acta de PRUEBA con D4 generado → congelado del runtime → «lector_d4 listas» (las listas, los lotes y el conjunto, del tar
  FALSO) → episodios sellados FALSOS de cada trabajo del conjunto en <banco>/rt_D4_sellado (como corre_rt.sh: el episodio con
  los dos sha y <trabajo>.sello, y guardados.txt como el bucle) → «lector_d4 congela» → «abre» (sintético) → evalua_131 →
  analiza_runtime --manifiesto (abre los sellados por rt/metricas.abre_d4) → informe_fase8 --evaluacion-131.
  Y lo que tiene que PARAR: analiza_runtime con OTRO manifiesto, y el informe con una procedencia de otro manifiesto o sin él.
F (las fuentes) = dict(RT, D4, C25, COMUN, LLM_COMUN, J_DIR, ESC, C2_SECA, VISTA (vista_politica.py de la recogida),
GUIONES_ETIQUETA=None, MAPAS_SRC=None)."""
import hashlib, json, os, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402

C25_131 = ("_hilos.py", "c25_comun.py", "c25_modelo.py", "candidatos.py", "rec_c25.py", "evalua_c25.py")
GUIONES = ("analiza_rc.py", "analiza_v3.py", "salud_rc.py", "vista_politica.py", "sella_rc.py", "huella_b1.py")
QUITA = ("SINC", "HOLGURA_ZONA", "MUNDO_B1", "RT_MEMO", "PY_RT", "RT", "RC_GUIONES", "PAD_CERRADO", "ACTA", "ACTA_SHA",
         "CONGELADO_SHA", "CERROJO_FD", "RT_LIMPIO", "RT_ENTORNO_MAL")
ENV = {k: v for k, v in os.environ.items() if k not in QUITA}; ENV["PYTHONDONTWRITEBYTECODE"] = "1"


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def corre(py, args, aislado=False):
    o = subprocess.run([py] + (["-I"] if aislado else []) + ["-B"] + list(args), capture_output=True, text=True, env=ENV)
    return o.returncode, o.stdout, o.stderr


def ult(s, n=300):
    s = (s or "").strip().splitlines()
    return (s[-1] if s else "")[:n]


def regs(r):
    return [json.loads(l) for l in open(r) if l.strip()] if os.path.exists(r) else []


def mundo(T, nombre, F, bancos=("rvg_1", "rvg_2")):
    """T/nombre: runtime (rt/*.py, plan_lazo, la configuración de verdad, analiza_runtime, salud_rt, politica_de_trabajo e
    informe_fase8 COPIADOS de F["RT"]), c25/ y comun/ del §13.1 copiados, el C2.5 v2, llm_comun.py, d4/ copiado, rv_guiones con
    analiza_v3 y salud_rc SINTÉTICOS (los de arbol_sintetico) y la copia del ESCALERA_C3 real."""
    td = os.path.join(T, nombre); os.makedirs(td); D = AS.arbol(td, bancos=bancos)
    for k, b in enumerate(bancos, 1):
        AS.escribe(os.path.join(td, b, "corre_rt.sh"), "#!/bin/bash\nK=%d; D=%d; COPIA=%s\n" % (k, 180 + k, b))
        AS.escribe(os.path.join(td, b, "cyclone_b%d.xml" % (180 + k)), "<cyclone/>\n")
    G = os.path.join(td, "rv_guiones")
    AS.escribe(os.path.join(G, "params", "MANIFIESTO.json"), "[]\n"); AS.escribe(os.path.join(G, "params", "A1.yaml"), "a: 1\n")
    AS.escribe(os.path.join(G, "analiza_v3.py"), AS.AV_STUB); AS.escribe(os.path.join(G, "salud_rc.py"), AS.SALUD_RC_STUB)
    shutil.copy(os.path.join(F["RT"], "config_runtime_p99_D2A.json"), os.path.join(D, "cfg.json"))
    AS.escribe(os.path.join(D, "rango.json"), json.dumps({"rango": {"d": [0.4, 1.2], "l": [-0.2, 0.2], "th": [-20.0, 20.0]}}))
    for x in ("plan_lazo.py", "analiza_runtime.py", "salud_rt.py", "politica_de_trabajo.py", "informe_fase8.py"):
        shutil.copy(os.path.join(F["RT"], x), os.path.join(D, x))
    for x in sorted(os.listdir(os.path.join(F["RT"], "rt"))):
        if x.endswith(".py"):
            shutil.copy(os.path.join(F["RT"], "rt", x), os.path.join(D, "rt", x))
    for x in C25_131:
        shutil.copy(os.path.join(F["C25"], x), os.path.join(td, "c25", x))
    shutil.copy(os.path.join(F["COMUN"], "categorias.py"), os.path.join(td, "comun", "categorias.py"))
    for x in ("c25_congelado.joblib", "C25_CONGELADO.json"):
        shutil.copyfile(os.path.join(F["J_DIR"], x), os.path.join(td, "c25", "congelado_E0", x))
    os.makedirs(os.path.join(td, "llm")); shutil.copy(F["LLM_COMUN"], os.path.join(td, "llm", "llm_comun.py"))
    os.makedirs(os.path.join(td, "d4")); os.makedirs(os.path.join(td, "actas")); os.makedirs(os.path.join(td, "fallidas"))
    for x in ("lector_d4.py", "config_d4.json", "evalua_131.py"):
        shutil.copy(os.path.join(F["D4"], x), os.path.join(td, "d4", x))
    shutil.copy(F.get("EMPAQUETA") or os.path.join(F["D4"], "empaqueta_d4.py"), os.path.join(td, "d4", "empaqueta_d4.py"))
    shutil.copyfile(F["ESC"], os.path.join(td, "fallidas", "ESCALERA_C3.json"))
    gv = os.path.join(T, json.load(open(os.path.join(F["D4"], "config_d4.json")))["guiones"])   # la carpeta de guiones de config_d4.json,
    if not os.path.isfile(os.path.join(gv, "vista_politica.py")):                                # relativa al lector del mundo (vista_politica)
        os.makedirs(gv, exist_ok=True); shutil.copy(F["VISTA"], os.path.join(gv, "vista_politica.py"))
    W = dict(td=td, D=D, G=G, bancos=[os.path.join(td, b) for b in bancos], GE=None, mj=None)
    if F.get("GUIONES_ETIQUETA") and F.get("MAPAS_SRC"):                  # la etiqueta del acta (sólo se congela: analizador sintético)
        GE = os.path.join(td, "guiones_etiqueta"); os.makedirs(GE)
        for x in GUIONES:
            shutil.copy(os.path.join(F["GUIONES_ETIQUETA"], x), os.path.join(GE, x))
        ME = os.path.join(td, "mapas_etiqueta")
        for m in ("mapa_fino/mapa_25mm_vano", "mapa_robot/rbk_2026_09_17_16_23_20"):
            os.makedirs(os.path.join(ME, os.path.dirname(m)), exist_ok=True)
            for e in (".yaml", ".png"):
                shutil.copyfile(os.path.join(F["MAPAS_SRC"], m + e), os.path.join(ME, m + e))
        mj = os.path.join(td, "MAPAS_ETIQUETA.json")
        mm = {"MUNDO_B1": os.path.join(ME, "mapa_fino", "mapa_25mm_vano.yaml"), "MAPA_NAV": os.path.join(ME, "mapa_robot", "rbk_2026_09_17_16_23_20.yaml")}
        json.dump({"gpuedge": mm, "a6000": mm}, open(mj, "w"))
        W.update(GE=GE, mj=mj)
    return W


def d4_falsa(W, nombre, n=8, excluye=(3,)):
    """D4 FALSA de n ensayos (n/2 celdas × 2) en gpuedge/rvg_1 y rvg_2, con sus sorteos en corridas/ (lo que lee «listas») y
    registros con la forma de analiza_rc para el analizador SINTÉTICO; `excluye`: los que el lector excluye (cat. 10)."""
    td = W["td"]; LD = DF._mod(os.path.join(td, "d4"), "lector_d4"); EM = DF._mod(os.path.join(td, "d4"), "empaqueta_d4")
    C = os.path.join(td, nombre); rr = []
    for k in range(1, n + 1):
        tid = "D4F_E13_%d" % k; celda = (k + 1) // 2; exito = (k % 2 == 0)
        so = dict(trial_id=tid, particion="D4", maquina="gpuedge", d=0.70, l=0.0, th=0.0, semilla_sim=k, latencia_s=0.0, k_v=1.0, k_w=1.0,
                  retardo_s=0.0, celda=celda, subconjunto="FALSO")
        c = os.path.join(C, "gpuedge", "rvg_%d" % (1 + k % 2), "corridas"); os.makedirs(c, exist_ok=True)
        open(os.path.join(c, tid + ".jsonl"), "a").write(json.dumps(dict(trial_id=tid, sorteo=so, estado="FALSO")) + "\n")
        r = dict(trial_id=tid, particion="D4", celda=celda, subconjunto="FALSO", maquina="gpuedge", excluido=k in excluye,
                 robot_estimated_position_values=dict(d=0.45 + 0.05 * k, l=-0.04 + 0.01 * k, t=-4.0 + k),
                 localisation_covariance=[0.0004 * k, 0.0, 0.0005, 0.001 * k], left_clearance=0.03 + 0.01 * k,
                 right_clearance=0.06 - 0.004 * k, approach_velocity=0.1, angular_velocity=0.0, success_label=exito and k not in excluye,
                 failure_category=10 if k in excluye else (None if exito else 6), nota="FALSO")
        if k in excluye:
            r["system_failure_flag"] = True
        rr.append(r)
    open(os.path.join(C, "gpuedge", "registros_completos.jsonl"), "w").write("".join(json.dumps(r) + "\n" for r in rr))
    s_arbol, txt = LD.sha_carpeta(C)[:2]; open(C + ".sha256-manifiesto", "w").write(txt)
    EM.empaqueta(C, len(rr)); tar = C + ".tar"
    return tar, sha(tar), s_arbol, len(rr)


def acta(W, F, tar, st, anc, n, nombre, py_rt, escritor=None):
    """Acta de PRUEBA con escribe_acta (B1 + C2.5 v2 + C3 fallida, D4 generado) y la C2 SECA añadida a mano (como las rondas
    9–12), y el congelado del runtime (arbol_sintetico.congelado_de_acta). escritor = el escribe_acta.py (por defecto F["RT"])."""
    td, D, G = W["td"], W["D"], W["G"]
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"); a = os.path.join(td, "actas", nombre)
    reg = os.path.join(td, "registro_prueba_d4_%s.jsonl" % nombre[:-5])
    args = [escritor or os.path.join(F["RT"], "escribe_acta.py"), "--salida", a, "--tipo", "prueba", "--es-prueba",
            "--nota", "acta de PRUEBA de la ronda 13 (D4 FALSA): NO vale para la fase 8", "--rt", D,
            "--runtime-config", os.path.join(D, "cfg.json"), "--rango", os.path.join(D, "rango.json"), "--rango-origen", "ensayo 13",
            "--guiones", G, "--holgura-zona", "cruce", "--py-rt", py_rt, "--rt-memo", os.path.join(D, "a.json"),
            "--politica", "B1", "--politica", "C2.5=" + j, "--c25-sha", sha(j), "--fallida", "C3=" + os.path.join(td, "fallidas", "ESCALERA_C3.json"),
            "--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar, "--d4-registro-prueba", reg, "--d4-ensayos", str(n)]
    for b in W["bancos"]:
        args += ["--banco", b]
    if W.get("GE"):
        args += ["--d4-etiqueta-guiones", W["GE"], "--d4-etiqueta-mapas", W["mj"], "--d4-etiqueta-python", "/usr/bin/python3"]
    rc, o, e = corre(py_rt, args)
    if rc:
        return None, None, reg, ult(e)
    c2 = os.path.join(td, "c2_seca", "politica_consenso_C2.json"); os.makedirs(os.path.dirname(c2), exist_ok=True)
    shutil.copyfile(F["C2_SECA"], c2)
    Aj = json.load(open(a)); Ad = os.path.dirname(a); rel = lambda p: os.path.relpath(p, Ad); lc = os.path.join(td, "llm", "llm_comun.py")
    Aj["politicas"]["C2"] = [rel(c2)]; Aj["ficheros"][rel(c2)] = sha(c2); Aj["ficheros"][rel(lc)] = sha(lc)
    Aj["llm_comun"] = dict(fichero=rel(lc), sha256=sha(lc)); Aj["muestra"]["d4"]["politicas"] = ["B1", "C2", "C2.5"]
    json.dump(Aj, open(a, "w"), indent=1, ensure_ascii=False); open(a, "a").write("\n"); s = sha(a)
    AS.congelado_de_acta(a, s)
    return a, s, reg, "escrita · revisados %s" % ("sí" if Aj.get("revisados") else "NO")


def congela(W, py, a, s, tar, st, salida, autoriza="PRUEBA ronda 13 (FALSO; no es Adrián)", lector=None):
    Aj = json.load(open(a)); ab = lambda r: os.path.normpath(os.path.join(os.path.dirname(a), r))
    return corre(py, [lector or os.path.join(W["td"], "d4", "lector_d4.py"), "congela", "--salida", salida, "--autoriza", autoriza,
                      "--d4", tar, "--sha-d4", st, "--b1", os.path.join(W["G"], "params", "A1.yaml"), "--runtime", os.path.join(W["D"], "cfg.json"),
                      "--evaluacion", os.path.join(W["D"], "rt", "metricas.py"), "--c2", ab(Aj["politicas"]["C2"][0]),
                      "--c25", ab(Aj["politicas"]["C2.5"][0]), "--acta", a, "--acta-sha", s, "--prueba"])


def abre(W, py, a, s, man, tar, st, reg, sal):
    rc, o, e = corre(py, [os.path.join(W["td"], "d4", "lector_d4.py"), "abre", "--acta", a, "--acta-sha", s, "--congelado", man, "--sha-d4", st,
                          "--motivo", "PRUEBA ronda 13 (FALSO)", "--prueba", "--d4", tar, "--registro", reg, "--salidas", sal, "--analizador", "sintetico"])
    apd = os.path.join(sal, "apertura_%03d" % json.loads(o.strip().splitlines()[-1])["n"]) if rc == 0 else None
    return rc, ("abierta" if rc == 0 else ult(e)), apd


def conductor(W, py, a, s, apd):
    return corre(py, [os.path.join(W["td"], "d4", "evalua_131.py"), "--acta", a, "--acta-sha", s, "--apertura", apd,
                      "--motivo", "PRUEBA ronda 13 (FALSO)", "--prueba"], aislado=True)


def listas(W, py, a, s):
    return corre(py, [os.path.join(W["td"], "d4", "lector_d4.py"), "listas", "--acta", a, "--acta-sha", s, "--prueba"])


def sella_episodios(W, a, s):
    """Episodios FALSOS de lazo cerrado para CADA trabajo del conjunto GENERADO (rt_D4_sellado/conjunto.json, que se lee aquí:
    es la muestra, no D4), como los dejarían corre_rt.sh y el bucle: <banco>/rt_D4_sellado/corridas/<trabajo>.jsonl (un
    episodio que aborta, con el sorteo de su lista, la política y sus artefactos congelados y los dos sha), <trabajo>.sello
    (rt/acta.sello), amcl.log con los «Setting pose» de la guarda y guardados.txt. Reparte los trabajos entre los bancos."""
    td, D = W["td"], W["D"]
    G = os.path.join(td, "rt_D4_sellado"); CJ = json.load(open(os.path.join(G, "conjunto.json")))
    cong = os.path.join(D, "congelado.json"); M = json.load(open(cong)); fich = M.get("ficheros") or {}
    arte = {p: {"artefacto_%d" % i: fich.get(r) for i, r in enumerate(rs)} for p, rs in (M.get("politicas") or {}).items()}
    cs = sha(cong); gu = {}
    for i, e in enumerate(sorted(CJ, key=lambda x: (x["lote"], x["linea"]))):
        B = W["bancos"][i % len(W["bancos"])]; dest = os.path.join(B, "rt_D4_sellado"); t = e["trabajo"]
        AS.episodio(dest, t, t, pol=e["politica"], artefactos=arte.get(e["politica"]) or {}, particion="D4")
        f = os.path.join(dest, "corridas", t + ".jsonl"); r = json.loads(open(f).read())
        # RONDA 21 (D3′): la celda sale de la LISTA del trabajo (la muestra generada, no D4), como la escribe planta_ros en el sorteo:
        # las cuatro políticas de un ensayo y las dos repeticiones de una celda llevan la misma, y plan_lazo reparte celdas enteras
        # entre máquinas. Se desplaza 1000 para que siga sin caer en ninguna celda de las listas del §8 (como el «1 + i % 4» de antes)
        lc = json.loads(open(os.path.join(G, "listas", e["lista"])).readline()).get("celda")
        r["sorteo"] = dict(trial_id=t, trial_id_d4=e["trial_id_lista"], particion="D4", celda=1000 + int(lc) if lc is not None else 1 + i % 4)
        r.update(congelado_sha256=cs, acta_sha256=s)
        open(f, "w").write(json.dumps(r) + "\n")
        open(os.path.join(dest, "corridas", t + ".sello"), "w").write("%s %s %s %s:%d %s\n" % (cs, s, e["trial_id"], e["lote"], e["linea"], e["lista"]))
        gu.setdefault(dest, []).append(t)
    for dest, ts in gu.items():
        open(os.path.join(dest, "guardados.txt"), "w").write("".join(t + "\n" for t in ts))
    return len(CJ), {os.path.basename(os.path.dirname(d)): len(ts) for d, ts in gu.items()}


def analiza(W, py, a, s, salida, man=None, extra=()):
    D = W["D"]
    return corre(py, [os.path.join(D, "analiza_runtime.py"), salida, "--congelado=%s" % os.path.join(D, "congelado.json"), "--acta=%s" % a,
                      "--acta-sha=%s" % s, "--es-prueba"] + (["--manifiesto=%s" % man] if man else []) + list(extra))


def informe(W, py, a, s, filas, e131=None, salida=None):
    D = W["D"]
    args = [os.path.join(D, "informe_fase8.py"), "--acta", a, "--acta-sha", s, "--congelado", os.path.join(D, "congelado.json"), "--es-prueba",
            "--n-boot", "50"]
    for f in filas:
        args += ["--filas", f]
    if e131:
        args += ["--evaluacion-131", e131]
    if salida:
        args += ["--salida", salida]
    return corre(py, args, aislado=True)


def forja_procedencia(F_, nuevo, man_sha):
    """Una COPIA de las filas y su procedencia con otro manifiesto (man_sha) o sin él (None): la forja que el informe tiene que
    parar (las filas de verdad no se tocan)."""
    shutil.copyfile(F_, nuevo); P = json.load(open(F_ + ".procedencia.json"))
    P.update(filas=os.path.abspath(nuevo), manifiesto_d4_sha256=man_sha, manifiesto_d4=None if man_sha is None else P.get("manifiesto_d4"))
    json.dump(P, open(nuevo + ".procedencia.json", "w"), indent=1)
    return nuevo


def ensayo_general(T, F, py, ok, nombre="e"):
    """El ensayo general entero; `ok(nombre, cond, detalle)` apunta cada paso. Devuelve el mundo y lo que hace falta después."""
    W = mundo(T, nombre, F); td = W["td"]
    tar, st, anc, n = d4_falsa(W, "D4_E13_SINTETICA")
    a, s, reg, d = acta(W, F, tar, st, anc, n, "acta_e13.json", py)
    ok("E.0 · acta de PRUEBA con D4 generado (D4 FALSA de %d) y el congelado del runtime" % n, bool(s), d)
    if not s:
        return None
    rc, o, e = listas(W, py, a, s)
    G = json.loads(o.strip().splitlines()[-1]) if rc == 0 and o.strip() else {}
    ok("E.1 · «lector_d4 listas» genera las listas, los lotes y el conjunto del tar FALSO (rc 0)", rc == 0 and G.get("trabajos") == 3 * n,
       "%s · %s" % (ult(e), {k: G.get(k) for k in ("ensayos", "trabajos", "lotes")}))
    nt, por = sella_episodios(W, a, s)
    ok("E.2 · episodios sellados FALSOS para los %d trabajos del conjunto (bancos %s)" % (nt, por), nt == 3 * n, por)
    Mf = os.path.join(td, "EVAL_E13.json"); rc, o, e = congela(W, py, a, s, tar, st, Mf)
    ok("E.3 · «lector_d4 congela» (el manifiesto de esta acta)", rc == 0, ult(e))
    sal = os.path.join(td, "sal_e", "resultados_D4_sellados_e13")
    rc, dd, apd = abre(W, py, a, s, Mf, tar, st, reg, sal); ok("E.4 · «abre» (sintético)", rc == 0, dd)
    if not apd:
        return None
    rc, o, e = conductor(W, py, a, s, apd)
    E = os.path.join(apd, "EVALUACION_131.json"); J = json.load(open(E)) if os.path.exists(E) else {}
    it = J.get("interprete") or {}
    ok("E.5 · evalua_131 con el PY_RT del acta: rc 0, y las librerías = las del C2.5 congelado (scipy incluido)",
       rc == 0 and (it.get("librerias_c25") or {}).get("librerias_iguales") is True and it.get("scipy"), ult(e) or {k: it.get(k) for k in ("numpy", "scipy", "sklearn", "joblib")})
    Fa = os.path.join(td, "filas_e13_otro.jsonl"); Mf2 = os.path.join(td, "EVAL_E13_OTRO.json")
    rc, o, e = congela(W, py, a, s, tar, st, Mf2, autoriza="PRUEBA ronda 13, OTRO manifiesto (FALSO)")
    rc, o, e = analiza(W, py, a, s, Fa, man=Mf2)
    ok("E.6 · analiza_runtime --manifiesto con OTRO manifiesto (de la misma acta) → PARA antes de abrir ningún sellado, sin filas",
       rc != 0 and "OTRO manifiesto" in (e + o) and not os.path.exists(Fa), ult(e))
    Fs = os.path.join(td, "filas_e13_sin.jsonl"); rc, o, e = analiza(W, py, a, s, Fs)
    ok("E.7 · analiza_runtime SIN --manifiesto → los sellados quedan sin abrir y PARA (0 filas: no hay salida que llevar al informe)",
       rc != 0 and "0 filas" in (e + o) and not os.path.exists(Fs), ult(e))
    Fm = os.path.join(td, "filas_e13.jsonl"); rc, o, e = analiza(W, py, a, s, Fm, man=Mf)
    P = json.load(open(Fm + ".procedencia.json")) if rc == 0 else {}
    ok("E.8 · analiza_runtime --manifiesto (el de esta acta) abre los %d sellados por rt/metricas.abre_d4: rc 0 y la procedencia lleva "
       "el sha del manifiesto" % (3 * n), rc == 0 and P.get("n_filas") == 3 * n and P.get("manifiesto_d4_sha256") == sha(Mf)
       and not P.get("sellados_sin_abrir"), ult(o) if rc == 0 else ult(e))
    acc = sum(len(regs(os.path.join(b, "rt_D4_sellado", "accesos_d4.jsonl"))) for b in W["bancos"])
    ok("E.9 · … y cada sellado se abrió por el lector (accesos_d4.jsonl: %d «abierta»)" % acc, acc == 3 * n, acc)
    out = dict(W=W, a=a, s=s, reg=reg, Mf=Mf, Mf2=Mf2, Fm=Fm, E=E, apd=apd, tar=tar, st=st)
    if rc != 0:
        return out
    js = os.path.join(td, "informe_e13.json")
    rc, o, e = informe(W, py, a, s, [Fm], E, js)
    I = json.load(open(js)) if rc == 0 else {}
    S = I.get("seccion_13_1") or {}
    ok("E.10 · informe_fase8 --evaluacion-131 de punta a punta: rc 0, el §13.1 con su denominador, el intérprete, las librerías y el "
       "manifiesto = el de la procedencia", rc == 0 and (S.get("denominador") or {}).get("suma") is True and I.get("manifiesto_d4_sha256") == sha(Mf)
       and (S.get("interprete") or {}).get("librerias_iguales") is True and "comparadas por valor" in o, ult(e) if rc else "")
    ok("E.11 · … el texto ya no dice «= PY_RT del acta (comprobado)» al lado de las versiones: lo comparado y lo apuntado van aparte",
       rc == 0 and "= PY_RT del acta (comprobado)" not in o and "ruta, binario y sha comprobados" in o and "Python del §13.1" in o,
       [l for l in o.splitlines() if "intérprete" in l or "librerías" in l or "Python del" in l])
    ok("E.12 · … y el código clave frente al FICHERO de revisados del acta", rc == 0 and "fichero de revisados del acta" in o
       and (I.get("revisados") or {}).get("sha256"), [l for l in o.splitlines() if "código clave" in l][:2])
    Fo = forja_procedencia(Fm, os.path.join(td, "filas_e13_forja_otro.jsonl"), sha(Mf2))
    rc, o, e = informe(W, py, a, s, [Fo], E)
    ok("E.13 · informe con una procedencia que dice OTRO manifiesto (forjada) → cruza_manifiesto PARA", rc != 0 and "no es el del §13.1" in e, ult(e))
    Fn = forja_procedencia(Fm, os.path.join(td, "filas_e13_forja_sin.jsonl"), None)
    rc, o, e = informe(W, py, a, s, [Fn], E)
    ok("E.14 · informe con una procedencia SIN manifiesto (forjada) → cruza_manifiesto PARA", rc != 0 and "no lo trae" in e, ult(e))
    rc, o, e = informe(W, py, a, s, [Fm], None)
    ok("E.15 · (control) el informe SIN --evaluacion-131 con la procedencia buena pasa y dice que falta el §13.1",
       rc == 0 and "falta --evaluacion-131" in o, ult(e))
    return out


FORJA = r'''import importlib.util, json, sys
d4, orden, kw = sys.argv[1], sys.argv[2], json.loads(sys.argv[3])
sp = importlib.util.spec_from_file_location("lector_d4", d4 + "/lector_d4.py"); LD = importlib.util.module_from_spec(sp); sp.loader.exec_module(LD)
LD.raiz_del_acta = lambda A, AC: None          # LA FORJA: el lector SIN la guarda de la raíz, sólo en este proceso
LD.sin_pyc()
if orden == "congela":
    print(json.dumps({"sha": LD.congela(**kw)}))
else:
    print(json.dumps({"n": LD.abre(**kw)["n"]}))
'''


def forja(py, d4dir, orden, **kw):
    """Un manifiesto o una apertura en la otra raíz, hechos por el lector SIN la guarda de la raíz (en un proceso aparte): lo que
    pasaría si alguien saltara esa puerta. Las puertas que se prueban después son las de verdad, sin tocar."""
    o = subprocess.run([py, "-B", "-c", FORJA, d4dir, orden, json.dumps(kw)], capture_output=True, text=True, env=ENV)
    return o.returncode, o.stdout, o.stderr


def filas_de(reg, res):
    return [x for x in regs(reg) if x.get("resultado") == res]


def ataque_raiz(T, F, PY, ok):
    """RONDA 13 (REVISION_RONDA12 §2.1): el ataque B0–B6 de la revisión 12 (la MISMA acta en otra raíz de la misma máquina) y el
    residual (OTRA acta en otra raíz). Lo usan prueba_ronda13.py (Mac) y el humo de gpuedge."""
    Wa = mundo(T, "a", F)
    tar, st, anc, n = d4_falsa(Wa, "D4_Z13_SINTETICA")
    ac, s, reg, d = acta(Wa, F, tar, st, anc, n, "acta_z13.json", PY)
    ok("Z.prep · acta de PRUEBA en la raíz a (D4 FALSA de %d)" % n, bool(s), d)
    Ma = os.path.join(Wa["td"], "EVAL_A.json"); rc, o, e = congela(Wa, PY, ac, s, tar, st, Ma)
    ok("Z.0 · (control) en SU raíz: congela pasa", rc == 0, ult(e))
    sal = os.path.join(Wa["td"], "sal_a", "resultados_D4_sellados_z13")
    rc, dd, apd = abre(Wa, PY, ac, s, Ma, tar, st, reg, sal)
    ok("Z.1 · (control) en SU raíz: abre pasa", rc == 0, dd)
    rc, o, e = conductor(Wa, PY, ac, s, apd) if apd else (1, "", "sin apertura")
    ok("Z.2 · (control) en SU raíz: el conductor evalúa (rc 0)", rc == 0, ult(e))
    # B0 · la copia de a en b, sin registro ni salidas (la misma acta, el mismo sha)
    tb = os.path.join(T, "b")
    shutil.copytree(Wa["td"], tb, symlinks=True, ignore=shutil.ignore_patterns("registro_prueba_d4_*", "sal_a", "EVAL_A.json"))
    actb = os.path.join(tb, "actas", "acta_z13.json"); regb = os.path.join(tb, os.path.basename(reg)); tarb = os.path.join(tb, os.path.basename(tar))
    Wb = dict(Wa, td=tb, D=os.path.join(tb, "rt_runtime"), G=os.path.join(tb, "rv_guiones"), bancos=[os.path.join(tb, os.path.basename(x)) for x in Wa["bancos"]])
    Ab = json.load(open(actb))
    ok("B0 · la copia de a en b: la MISMA acta (mismo sha), con RT absoluta de la raíz a y «rt» relativo (→ b)", sha(actb) == s
       and os.path.realpath(Ab["entorno"]["valores"]["RT"]) == os.path.realpath(Wa["D"]) and not os.path.isabs(Ab["rt"]), Ab["entorno"]["valores"]["RT"])
    Mb = os.path.join(tb, "EVAL_B.json"); rc, o, e = congela(Wb, PY, actb, s, tarb, st, Mb)
    ok("B1 · congela en b → PARA por la raíz del acta (RONDA 13, §2.1) y no escribe manifiesto", rc != 0 and "RONDA 13 (§2.1)" in e
       and not os.path.exists(Mb), ult(e))
    rc, o, e = listas(Wb, PY, actb, s)
    gb = os.path.join(tb, "rt_D4_sellado")
    ok("B1b · «listas» en b → PARA por la raíz del acta, sin extraer ni escribir listas (sólo una fila «denegada» en el registro de b)",
       rc != 0 and "RONDA 13 (§2.1)" in e and not (os.path.isdir(gb) and os.listdir(gb)) and [x.get("resultado") for x in regs(regb)] == ["denegada"],
       ult(e))
    # B2 · un manifiesto de b FORJADO (lector sin la guarda) y «abre» de verdad en b
    Aj = json.load(open(actb)); abb = lambda r: os.path.normpath(os.path.join(os.path.dirname(actb), r))
    kw = dict(salida=Mb, autoriza="FORJA ronda 13 (FALSO)", d4=tarb, sha_d4=st, b1=[os.path.join(Wb["G"], "params", "A1.yaml")],
              ficheros={"C2": [abb(Aj["politicas"]["C2"][0])], "C2.5": [abb(Aj["politicas"]["C2.5"][0])], "C3": None},
              fallida_ruta={"C2": None, "C2.5": None, "C3": None}, runtime=[os.path.join(Wb["D"], "cfg.json")],
              evaluacion=[os.path.join(Wb["D"], "rt", "metricas.py")], acta=actb, acta_sha=s, prueba=True)
    rc, o, e = forja(PY, os.path.join(tb, "d4"), "congela", **kw)
    ok("B2.prep · el manifiesto de b, FORJADO con el lector sin la guarda (en otro proceso)", rc == 0 and os.path.exists(Mb), ult(e))
    n0 = len(regs(regb)); salb = os.path.join(tb, "sal_b", "resultados_D4_sellados_z13")
    rc, dd, apdb = abre(Wb, PY, actb, s, Mb, tarb, st, regb, salb)
    ok("B2 · «abre» en b con ese manifiesto → PARA por la raíz del acta, sin «intento_autorizado» ni vista",
       rc != 0 and "RONDA 13 (§2.1)" in dd and [x.get("resultado") for x in regs(regb)][n0:] == ["denegada"] and not os.path.exists(salb), dd)
    # B3 · una apertura de b FORJADA y el conductor de verdad en b
    rc, o, e = forja(PY, os.path.join(tb, "d4"), "abre", congelado=Mb, sha_d4=st, motivo="FORJA ronda 13 (FALSO)", d4=tarb, registro=regb,
                     salidas=salb, analizador="sintetico", prueba=True, acta=actb, acta_sha=s)
    apdb = os.path.join(salb, "apertura_%03d" % json.loads(o.strip().splitlines()[-1])["n"]) if rc == 0 else None
    ok("B3.prep · la apertura de b, FORJADA con el lector sin la guarda (en otro proceso)", bool(apdb) and os.path.isdir(apdb), ult(e))
    if apdb:
        n0 = len(regs(regb)); rc, o, e = conductor(Wb, PY, actb, s, apdb)
        ok("B3 · el conductor en b sobre esa apertura → PARA por la raíz del acta, SIN «evaluacion_131_inicio» (0 filas nuevas) y sin salida",
           rc != 0 and "RONDA 13 (§2.1)" in e and len(regs(regb)) == n0 and not os.path.exists(os.path.join(apdb, "EVALUACION_131.json")), ult(e))
    # el lector y el conductor de a con el acta de b (la ruta a mano): tampoco
    rc, o, e = corre(PY, [os.path.join(Wa["td"], "d4", "lector_d4.py"), "listas", "--acta", actb, "--acta-sha", s, "--prueba"])
    ok("B4 · el lector de a con el acta copiada en b → PARA por la raíz del acta (su «rt» es b y su RT es a)", rc != 0 and "RONDA 13 (§2.1)" in e, ult(e))
    # lo que queda abierto: OTRA acta (otro sha) escrita en la raíz b, con su RT = b
    tc = os.path.join(T, "c"); shutil.copytree(Wa["td"], tc, symlinks=True, ignore=shutil.ignore_patterns("registro_prueba_d4_*", "sal_a", "EVAL_A.json", "actas", "c2_seca"))
    os.makedirs(os.path.join(tc, "actas")); Wc = dict(Wa, td=tc, D=os.path.join(tc, "rt_runtime"), G=os.path.join(tc, "rv_guiones"),
                                                     bancos=[os.path.join(tc, os.path.basename(x)) for x in Wa["bancos"]])
    tarc = os.path.join(tc, os.path.basename(tar))
    actc, sc, regc, d = acta(Wc, F, tarc, st, anc, n, "acta_z13.json", PY)
    Mc = os.path.join(tc, "EVAL_C.json"); rc1, o, e1 = congela(Wc, PY, actc, sc, tarc, st, Mc)
    salc = os.path.join(tc, "sal_c", "resultados_D4_sellados_z13"); rc2, dd2, apdc = abre(Wc, PY, actc, sc, Mc, tarc, st, regc, salc)
    rc3 = conductor(Wc, PY, actc, sc, apdc)[0] if apdc else None
    ok("B8 · RESIDUAL (medido, no se arregla aquí): OTRA acta (otro sha: %s… ≠ %s…) escrita en otra raíz de la misma máquina abre y "
       "evalúa OTRA VEZ la misma D4 FALSA (congela %s, abre %s, conductor %s): la guarda ata cada acta a su raíz, no la D4 a una "
       "sola evaluación por máquina" % (str(sc)[:12], s[:12], rc1, rc2, rc3), sc and sc != s and rc1 == 0 and rc2 == 0 and rc3 == 0, (e1[-200:], dd2))



def ataque_librerias(T, F, PY, ok):
    """RONDA 13 (REVISION_RONDA12 m2.1): un venv con el mismo binario y las librerías del de C2.5 por .pth como PY_RT del acta y,
    TRAS el acta, «otro numpy» en él (un .pth): el conductor PARA sin apuntar el inicio; sin el .pth, evalúa."""
    T = os.path.realpath(T)                     # macOS: /var → /private/var (sys.executable del venv sale con la ruta resuelta)
    W = mundo(T, "l", F)
    vv = os.path.join(T, "venv_r13"); r = subprocess.run([os.path.realpath(PY), "-m", "venv", "--without-pip", vv], capture_output=True, text=True)
    pyc = os.path.join(vv, "bin", "python")
    if r.returncode or not os.path.exists(pyc):
        ok("L.prep · venv propio", False, r.stderr[-300:])
    else:
        sp_c25 = subprocess.run([PY, "-I", "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True).stdout.strip()
        sp_c = subprocess.run([pyc, "-I", "-c", "import sysconfig; print(sysconfig.get_paths()['purelib'])"], capture_output=True, text=True).stdout.strip()
        open(os.path.join(sp_c, "a_venv_c25.pth"), "w").write(sp_c25 + "\n")
        tar, st, anc, n = d4_falsa(W, "D4_L13_SINTETICA")
        ac, s, reg, d = acta(W, F, tar, st, anc, n, "acta_l13.json", pyc)
        Ml = os.path.join(W["td"], "EVAL_L.json"); rc, o, e = congela(W, pyc, ac, s, tar, st, Ml)
        sal = os.path.join(W["td"], "sal_l", "resultados_D4_sellados_l13"); rc2, dd, apd = abre(W, pyc, ac, s, Ml, tar, st, reg, sal)
        ok("L.prep · venv propio (mismo binario, librerías del de C2.5 por .pth) como PY_RT del acta; congela y abre", bool(s) and rc == 0 and rc2 == 0,
           "%s · %s · %s" % (d, ult(e), dd))
        open(os.path.join(sp_c, "z_otro_numpy_FALSO.pth"), "w").write("import numpy; numpy.__version__ = '0.0.0-FALSO'\n")
        if apd:
            n0 = len(regs(reg)); rc, o, e = conductor(W, pyc, ac, s, apd)
            ok("L.0 · TRAS el acta, «otro numpy» en el mismo venv (.pth) → el conductor PARA por las librerías, sin «evaluacion_131_inicio» "
               "(0 filas nuevas) y sin salida", rc != 0 and "librerías del §13.1 no son las del C2.5" in e and "0.0.0-FALSO" in e
               and len(regs(reg)) == n0 and not os.path.exists(os.path.join(apd, "EVALUACION_131.json")), ult(e))
            os.remove(os.path.join(sp_c, "z_otro_numpy_FALSO.pth"))
            rc, o, e = conductor(W, pyc, ac, s, apd)
            ok("L.1 · (control) sin el .pth, el mismo conductor con el mismo acta evalúa (rc 0): la evaluación no se gastó en L.0",
               rc == 0, ult(e))
