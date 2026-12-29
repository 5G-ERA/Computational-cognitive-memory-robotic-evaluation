#!/usr/bin/env python3
"""Batería de la RONDA 7 (26-nov-2026; runtime_humo/RONDA7.md) en el Mac, sin ROS, sin red y sin modelos. Todo inventado, en
temporales propios que se borran al acabar, salvo la vista D2-A de verdad (sólo se lee para rehacer su p99, como hace
escribe_acta.py; no se imprime nada de ella) y la configuración del runtime.
  R2 · escribe_acta: el CONJUNTO (muestra.conjunto); trabajo, trial_id o lista repetidos (en un lote o entre lotes), lista con
       otro trial_id o con dos líneas, lote sin máquina → se niega; politica_de_trabajo y entorno_acta.py trabajo.
  R1 · bucle_rt: «ya hecho» por trial_id GLOBAL (ya_guardados), en dos bancos, con otro sello; marca_guardados; el lote de
       otra máquina.
  R3 · analiza_runtime: el conjunto del acta; faltan (con y sin motivo), ajenos, en dos bancos, sello viejo, trial_id de
       otra lista; cat. 10: excluido marcado, excluido sin marcar, apuntado sin señal, señal forzada de prueba.
  C  · rt/cat10 y metricas.fila_lazo: una sola regla; salud_rt nuevo = salud_rt de la ronda 6 sobre episodios inventados;
       choque al colocar (I169).
  R4 · escribe_acta --tipo evaluacion: vista D2-A por sha, rango y límites rehechos, I169, listas sueltas, D4 (tar, lector);
       el resumen impreso (sha y contenido del rango y de la configuración, código, listas); --es-prueba.
  M  · menores: falsas.marca en .jsonl; bucle con --es-prueba / --prueba-senal-doble; excluidos_sistema.txt con motivo;
       los guiones generados.
  python3 -B pruebas/prueba_ronda7.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
"""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
from rt import acta as AC, cat10 as C10, metricas as ME, falsas as FA, config as CF   # noqa: E402
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
VISTA = os.path.join(SES, "sesion_2026-11-26_recogida_v2", "vistas", "vista_D2-A.jsonl")
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:360] if det and not cond else ""), flush=True)


def arbol7(td, lotes):
    """El árbol de arbol_sintetico con corre_rt.sh montado y su cyclone, params/, la configuración de verdad (copia) y los
    lotes y listas dados: lotes = {NOMBRE: [(trabajo, lista, dest, contenido de la lista o None)]}."""
    D = AS.arbol(td)
    for k, b in ((1, "rvg_1"), (2, "rvg_2")):
        AS.escribe(os.path.join(td, b, "corre_rt.sh"), "#!/bin/bash\nK=%d; D=%d; COPIA=%s\n" % (k, 180 + k, b))
        AS.escribe(os.path.join(td, b, "cyclone_b%d.xml" % (180 + k)), "<cyclone/>\n")
    G = os.path.join(td, "rv_guiones")
    AS.escribe(os.path.join(G, "params", "MANIFIESTO.json"), "[]\n"); AS.escribe(os.path.join(G, "params", "A1.yaml"), "a: 1\n")
    for n, ls in lotes.items():
        for tr, lista, dest, cont in ls:
            if cont is not None:
                AS.escribe(os.path.join(G, "listas", lista), cont)
        AS.escribe(os.path.join(G, "lotes", n + ".txt"), "".join("%s A1 %s %s\n" % (tr, lista, dest) for tr, lista, dest, _ in ls))
    os.makedirs(os.path.join(td, "actas"), exist_ok=True)
    return D, G


def lista(tid, **kw):
    return json.dumps(dict(dict(trial_id=tid, d=0.7, l=0.0, th=0.0), **kw)) + "\n"


def escribe_acta(td, lotes, tipo="prueba", salida="acta.json", extra=(), cfg=None, rango=None, politicas=("B1", "C2.5"), es_prueba=None):
    D = os.path.join(td, "rt_runtime"); j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    salida = os.path.join(td, "actas", salida)
    if os.path.exists(salida):
        os.remove(salida)
    a = ["--salida", salida, "--tipo", tipo, "--nota", "acta de la batería de la ronda 7", "--rt", D,
         "--runtime-config", cfg or os.path.join(D, "cfg.json"), "--rango", rango or os.path.join(D, "rango.json"), "--rango-origen", "batería",
         "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"), "--guiones", os.path.join(td, "rv_guiones"),
         "--holgura-zona", "cruce", "--py-rt", sys.executable, "--rt-memo", os.path.join(D, "a.json")]
    for p in politicas:
        a += ["--politica", "C2.5=" + j, "--c25-sha", sha(j)] if p == "C2.5" else ["--politica", p]
    for n in lotes:
        a += ["--lote", n]
    if es_prueba if es_prueba is not None else tipo == "prueba":
        a.append("--es-prueba")
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "escribe_acta.py")] + a + list(extra), capture_output=True, text=True, env=ENV)
    return o, salida, (sha(salida) if os.path.exists(salida) else None)


def bucle_mod(raiz):
    sp = importlib.util.spec_from_file_location("bucle_rt", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(BR); BR.raiz = lambda m: raiz
    return BR


L1 = {"RV7_gpuedge_L01": [("RT_B1__S1", "RV7_S1.jsonl", "abierto", lista("S1")), ("RT_C25__S2", "RV7_S2.jsonl", "abierto", lista("S2")),
                          ("RT_B1__S3", "RV7_S3.jsonl", "abierto", lista("RT_B1__S3", trial_id_d4="S3", politica="B1"))]}
# ---------------------------------------------------------------------------------------------------------------- R2 · el conjunto
with tempfile.TemporaryDirectory(prefix="r7r2_") as td:
    L = dict(L1, RV7_gpuedge_L02=[("RT_B1__S4", "RV7_S4.jsonl", "abierto", lista("S4"))])
    D, G = arbol7(td, L)
    o, acta, s = escribe_acta(td, L)
    A = AC.lee(acta, s) if s else {}
    C = (A.get("muestra") or {}).get("conjunto") or []
    e1 = next((e for e in C if e["trabajo"] == "RT_B1__S3"), {})
    ok("R2.0 · escribe_acta (2 lotes, 4 trabajos) → muestra.conjunto con trial_id, lista, línea, política, destino y máquina",
       o.returncode == 0 and len(C) == 4 and e1.get("linea") == 3 and e1.get("lote") == "RV7_gpuedge_L01" and e1.get("trial_id_lista") == "S3"
       and e1.get("maquina") == "gpuedge" and e1.get("lista_sha256") == sha(os.path.join(G, "listas", "RV7_S3.jsonl"))
       and A["muestra"]["lotes"]["RV7_gpuedge_L02"]["maquina"] == "gpuedge", o.stdout[-300:] + o.stderr)
    ok("R2.0b · el sello de un trabajo = «congelado acta trial_id lote:línea lista»",
       A and AC.sello(A, "c" * 64, "RT_B1__S3") == "%s %s RT_B1__S3 RV7_gpuedge_L01:3 RV7_S3.jsonl" % ("c" * 64, s), A and AC.sello(A, "c" * 64, "RT_B1__S3"))
    for nombre, lotes, que in (
            ("R2.1 · el MISMO trabajo en dos lotes (otra lista) → se niega", {"RV7_gpuedge_L01": L1["RV7_gpuedge_L01"],
             "RV7_gpuedge_L03": [("RT_B1__S1", "RV7_S5.jsonl", "abierto", lista("S1"))]}, "una vez"),
            ("R2.2 · el mismo trabajo dos veces en un lote → se niega", {"RV7_gpuedge_L04": [("RT_B1__S1", "RV7_S1.jsonl", "abierto", None),
             ("RT_B1__S1", "RV7_S6.jsonl", "abierto", lista("S1"))]}, "una vez"),
            ("R2.3 · la misma lista para dos trabajos → se niega", {"RV7_gpuedge_L05": [("RT_B1__S1", "RV7_S1.jsonl", "abierto", None),
             ("RT_C25__S1", "RV7_S1.jsonl", "abierto", None)]}, "cada ensayo tiene su lista"),
            ("R2.4 · una lista cuyo trial_id no es el del nombre → se niega", {"RV7_gpuedge_L06": [("RT_B1__S9", "RV7_S7.jsonl", "abierto", lista("S8"))]}, "trial_id"),
            ("R2.5 · una lista con dos líneas → se niega", {"RV7_gpuedge_L07": [("RT_B1__S8", "RV7_S8.jsonl", "abierto", lista("S8") * 2)]}, "2 líneas"),
            ("R2.6 · un lote sin la máquina en el nombre → se niega", {"RV7_L08": [("RT_B1__S9", "RV7_S9.jsonl", "abierto", lista("S9"))]}, "máquina"),
            ("R2.7 · lista de otra política que el trabajo → se niega", {"RV7_gpuedge_L09": [("RT_B1__SA", "RV7_SA.jsonl", "abierto", lista("RT_B1__SA", trial_id_d4="SA", politica="C2.5"))]}, "política")):
        for n, ls in lotes.items():
            for tr, li, de, co in ls:
                if co is not None:
                    AS.escribe(os.path.join(G, "listas", li), co)
            AS.escribe(os.path.join(G, "lotes", n + ".txt"), "".join("%s A1 %s %s\n" % (tr, li, de) for tr, li, de, _ in ls))
        o2, a2, s2 = escribe_acta(td, lotes, salida="acta_mal.json")
        ok(nombre, o2.returncode != 0 and s2 is None and que in o2.stderr, o2.stderr[-300:])
    # politica_de_trabajo y entorno_acta.py trabajo
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "congela.py"), "--acta", acta, "--acta-sha", s], capture_output=True, text=True, env=ENV)
    cs = sha(os.path.join(D, "congelado.json")) if o.returncode == 0 else "0" * 64
    env = dict(AC.entorno_para_hijos(A))
    pt = lambda nom, li: subprocess.run([sys.executable, "-B", os.path.join(R, "politica_de_trabajo.py"), nom, os.path.join(D, "congelado.json"),
                                         os.path.join(td, "rvg_1"), G, acta, s, os.path.join(G, "listas", li), "abierto"], capture_output=True, text=True, env=env)
    r = pt("RT_B1__S1", "RV7_S1.jsonl"); ok("R2.8 · politica_de_trabajo con SU lista → casa", o.returncode == 0 and r.returncode == 0, o.stderr + r.stdout)
    r = pt("RT_B1__S1", "RV7_S4.jsonl"); ok("R2.9 · politica_de_trabajo con la lista de OTRO trabajo del acta → no casa", r.returncode == 3 and "conjunto" in r.stdout, r.stdout)
    ea = lambda b, nom, li, dest="abierto": subprocess.run([sys.executable, "-I", "-B", os.path.join(R, "entorno_acta.py"), "trabajo", acta, s, cs,
                                                           os.path.join(td, b), nom, os.path.join(G, "listas", li), dest], capture_output=True, text=True)
    r = ea("rvg_1", "RT_B1__S3", "RV7_S3.jsonl")
    ok("R2.10 · entorno_acta trabajo → SELLO del acta (RONDA 8: y LISTA_RUTA)", r.returncode == 0 and r.stdout.strip().startswith("SELLO=" + "'%s'; LISTA_RUTA=" % AC.sello(A, cs, "RT_B1__S3")), r.stdout + r.stderr)
    r = ea("rvg_1", "RT_B1__S3", "RV7_S1.jsonl"); ok("R2.11 · entorno_acta trabajo con otra lista → 3", r.returncode == 3, r.stdout)
    r = ea("rvg_1", "RT_B1__ZZ", "RV7_S1.jsonl"); ok("R2.12 · entorno_acta trabajo de fuera del conjunto → 3", r.returncode == 3 and "conjunto" in r.stdout, r.stdout)
    AS.escribe(os.path.join(td, "rvg_2", "rt", "guardados.txt"), "RT_B1__S3 RV7_gpuedge_L01\n")
    r = ea("rvg_1", "RT_B1__S3", "RV7_S3.jsonl"); ok("R2.13 · guardado en OTRO banco (rvg_2) → 4", r.returncode == 4 and "rvg_2" in r.stdout, r.stdout)
    r = ea("rvg_2", "RT_B1__S3", "RV7_S3.jsonl"); ok("R2.14 · … y en su propio banco no cuenta como otro → 0", r.returncode == 0, r.stdout)
    os.remove(os.path.join(td, "rvg_2", "rt", "guardados.txt")); AS.escribe(os.path.join(td, "rvg_2", "rt", "corridas", "RT_B1__S3.jsonl"), "{}\n")
    r = ea("rvg_1", "RT_B1__S3", "RV7_S3.jsonl"); ok("R2.15 · su .jsonl sin guardar en otro banco → 4", r.returncode == 4 and ".jsonl" in r.stdout, r.stdout)
# ---------------------------------------------------------------------------------------------------------------- R1 · el bucle
with tempfile.TemporaryDirectory(prefix="r7r1_") as td:
    D, G = arbol7(td, L1)
    o, acta, s = escribe_acta(td, L1); A = AC.lee(acta, s)
    BR = bucle_mod(td)
    for k in (3, 4):
        os.makedirs(os.path.join(td, "rvg_%d" % k), exist_ok=True)
    b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.a = types.SimpleNamespace(etiqueta="R7R1", bancos=2, esc=0); b.G = G
    logs = []; b.log = lambda **kw: logs.append(kw); b.acta = dict(A=A, cong_sha="c" * 64, env={}); b.curso = None
    b.vivos_de_bancos = lambda ks: []
    def guarda_en(k, tr, sello=None, jsonl=True):
        R0 = os.path.join(td, "rvg_%d" % k, "rt"); os.makedirs(os.path.join(R0, "corridas"), exist_ok=True)
        open(os.path.join(R0, "guardados.txt"), "a").write("%s RV7_gpuedge_L01\n" % tr)
        if jsonl:
            open(os.path.join(R0, "corridas", tr + ".jsonl"), "w").write("{}\n")
        open(os.path.join(R0, "corridas", tr + ".sello"), "w").write((sello or AC.sello(A, "c" * 64, tr)) + "\n")
    guarda_en(3, "RT_B1__S1")                                         # corrido antes en rvg_3 (p. ej. con --bancos 4)
    tr = b.lee_lote("RV7_gpuedge_L01"); h = b.ya_guardados("RV7_gpuedge_L01", tr)
    ok("R1.1 · ya_guardados: un trabajo guardado en rvg_3 cuenta como hecho aunque ahora corran 2 bancos", h == {"RT_B1__S1": (3, "abierto")}, h)
    repartidos = []
    b.corre = lambda trs, n, et: (repartidos.extend(t[0] for t in trs), {t[0]: (1, t[3]) for t in trs})[1]
    b.guarda = lambda asig, nom, i: (dict(sha_b1_mal=[], laser_v2_mal=[], congelado_mal=[], sello_mal=[], repetido_mal=[], pasa=True, senales_ids=[]), {})
    marcados = {}; b.marca_guardados = lambda nom, fin: marcados.update(fin)
    try:
        b.lote("RV7_gpuedge_L01", 2); rc = 0
    except SystemExit as e:
        rc = e.code
    ok("R1.2 · el lote relanzado con 2 bancos no reparte ni corre el que ya está en rvg_3; lo apunta («ya_guardados»)",
       rc == 0 and sorted(repartidos) == ["RT_B1__S3", "RT_C25__S2"] and any(l.get("evento") == "ya_guardados" for l in logs), (rc, repartidos, logs[-2:]))
    guarda_en(1, "RT_B1__S1"); logs.clear()
    try:
        b.ya_guardados("RV7_gpuedge_L01", tr); rc = 0
    except SystemExit as e:
        rc = e.code
    ok("R1.3 · el mismo trabajo en guardados.txt de dos bancos → PARA 6 (motivo propio)", rc == 6 and logs and "OTRO BANCO" in logs[-1]["motivo"], (rc, logs))
    shutil.rmtree(os.path.join(td, "rvg_1", "rt")); shutil.rmtree(os.path.join(td, "rvg_3", "rt"))
    guarda_en(3, "RT_B1__S1", sello="c" * 64 + " " + s); logs.clear()
    try:
        b.ya_guardados("RV7_gpuedge_L01", tr); rc = 0
    except SystemExit as e:
        rc = e.code
    ok("R1.4 · guardado con el sello de la ronda 6 (sin trial_id, lote ni lista) → PARA 6 por SELLO", rc == 6 and "SELLO" in logs[-1]["motivo"], (rc, logs))
    shutil.rmtree(os.path.join(td, "rvg_3", "rt")); guarda_en(2, "RT_B1__S1")
    b2 = BR.Bucle.__new__(BR.Bucle); b2.m = "gpuedge"; b2.log = b.log; b2.curso = None; logs.clear()
    try:
        BR.Bucle.marca_guardados(b2, "RV7_gpuedge_L01", {"RT_B1__S1": (1, "abierto")}); rc = 0
    except SystemExit as e:
        rc = e.code
    ok("R1.5 · marca_guardados se niega a apuntar en rvg_1 un trabajo ya guardado en rvg_2 → PARA 6", rc == 6 and "OTRO BANCO" in logs[-1]["motivo"], (rc, logs))
    a = types.SimpleNamespace(maquina="a6000", etiqueta="R7R1", bancos=1, lotes=["RV7_gpuedge_L01"], acta=acta, acta_sha=s, prueba_senal=None,
                              prueba_lote_repetido=None, es_prueba=True)
    AS.congelado_de_acta(acta, s)          # RONDA 9 (X1): prepara_acta mira el congelado (entero) antes que los lotes
    try:
        BR.prepara_acta(a); rc = 0
    except SystemExit as e:
        rc = e.code
    log = open(os.path.join(td, "bucle_a6000_R7R1.log")).read() if os.path.exists(os.path.join(td, "bucle_a6000_R7R1.log")) else ""
    # RONDA 21 (D3′): en la A6000 prepara_acta para ANTES (RT del acta, bancos rva_K, imagen por su ID, paquete importado); la regla del
    # lote de otra máquina sigue en resuelve_lotes y la prueba directamente prueba_ronda21 (L21.*). Sólo cambia la condición.
    ok("R1.6 · un lote de gpuedge lanzado en la A6000 → PARA 6 (el acta asigna cada lote a una máquina; RONDA 21: o antes, por lo de la A6000)",
       rc == 6 and ("máquina" in log or "corre desde" in log), (rc, log[-300:]))
# ---------------------------------------------------------------------------------------------------------------- R3 · analiza
with tempfile.TemporaryDirectory(prefix="r7r3_") as td:
    D = AS.mundo_analiza(td, R); cj = os.path.join(D, "congelado.json")
    noms = ["RT_B1__S%d" % k for k in range(1, 5)] + ["RT_C25__S%d" % k for k in range(5, 9)]
    E = [AS.entrada(n, lote="RV7_gpuedge_L01", linea=i + 1) for i, n in enumerate(noms)]
    acta, s = AS.acta(td, conjunto=E); A = AC.lee(acta, s)
    B = {k: os.path.join(td, "rvg_%d" % k, "rt") for k in (1, 2)}
    JS = sha(os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"))
    ART = lambda p: {"c25_congelado.joblib": JS} if p == "C2.5" else {}

    def monta(saltar=(), extra_banco=None):
        for k in B:
            if os.path.isdir(B[k]):
                shutil.rmtree(B[k])
            os.makedirs(B[k])
        for i, e in enumerate(E):
            if e["trabajo"] in saltar:
                continue
            k = 1 + i % 2
            AS.episodio(B[k], e["trabajo"], e["trial_id_lista"], pol=e["politica"], artefactos=ART(e["politica"])); AS.sella(B[k], e["trabajo"], cj, s, e)
            open(os.path.join(B[k], "guardados.txt"), "a").write("%s RV7_gpuedge_L01\n" % e["trabajo"])

    def ar(*extra, prueba=True, acta_=None):
        out = os.path.join(td, "salida.jsonl")
        for x in (out, out + ".procedencia.json"):
            if os.path.exists(x):
                os.remove(x)
        a_, s_ = acta_ or (acta, s)
        o = subprocess.run([sys.executable, "-B", os.path.join(R, "analiza_runtime.py"), out, "--congelado=" + cj, "--acta=" + a_, "--acta-sha=" + s_]
                           + (["--es-prueba"] if prueba else []) + list(extra) + (["--registro-bucle=" + AS.registro_bucle(td, s_)] if any(str(x).startswith("--ausencias=") for x in extra) else []), capture_output=True, text=True, env=ENV)   # RONDA 8
        fl = [json.loads(l) for l in open(out)] if os.path.exists(out) else None
        pr = json.load(open(out + ".procedencia.json")) if os.path.exists(out + ".procedencia.json") else None
        return o, fl, pr
    monta(); o, fl, pr = ar()
    ok("R3.1 · el conjunto entero (8 en 2 bancos) → 8 filas, cada trial_id una vez; procedencia con el conjunto",
       o.returncode == 0 and fl and len(fl) == 8 and len({(f["politica"], f["trial_id"]) for f in fl}) == 8 and pr["conjunto_acta"] == 8
       and pr["etiquetados"] == 8 and not pr["conjunto_parcial"], o.stderr + o.stdout)
    o, fl, pr = ar(prueba=False); ok("R3.2 · un acta de PRUEBA sin --es-prueba → se niega", o.returncode != 0 and "--es-prueba" in o.stderr, o.stderr)
    monta(saltar=("RT_B1__S2", "RT_C25__S6", "RT_C25__S7")); o, fl, pr = ar()
    ok("R3.3 · faltan 3 sin motivo escrito → PARA y no escribe nada", o.returncode != 0 and fl is None and "3 trabajos" in o.stderr, o.stderr)
    au = os.path.join(td, "aus.txt"); open(au, "w").write("RT_B1__S2 sustituido y no repetido (prueba)\nRT_C25__S6 x\nRT_C25__S7 y\n")
    o, fl, pr = ar("--ausencias=" + au)
    ok("R3.4 · … con los 3 en --ausencias → 5 filas y los 3 con su motivo en la procedencia",
       o.returncode == 0 and len(fl) == 5 and sorted(pr["faltan"]) == ["RT_B1__S2", "RT_C25__S6", "RT_C25__S7"] and pr["ausencias"]["sha256"] == sha(au), o.stderr)
    monta(); o, fl, pr = ar("--ausencias=" + au)
    ok("R3.5 · --ausencias con un trabajo que SÍ está guardado → PARA", o.returncode != 0 and "--ausencias" in o.stderr, o.stderr)
    monta(); AS.episodio(B[2], "RT_B1__S3", "S3"); AS.sella(B[2], "RT_B1__S3", cj, s, E[2]); open(os.path.join(B[2], "guardados.txt"), "a").write("RT_B1__S3 RV7_gpuedge_L01\n")
    o, fl, pr = ar(); ok("R3.6 · el mismo trabajo guardado en dos bancos → PARA", o.returncode != 0 and "2 bancos" in o.stderr, o.stderr)
    monta(); AS.episodio(B[2], "RT_B1__X9", "X9"); open(os.path.join(B[2], "guardados.txt"), "a").write("RT_B1__X9 OTRO\n")
    o, fl, pr = ar(); ok("R3.7 · un trabajo guardado que no está en el conjunto → PARA", o.returncode != 0 and "no son del conjunto" in o.stderr, o.stderr)
    monta(); f = os.path.join(B[1], "corridas", "RT_B1__S1.sello"); open(f, "w").write("%s %s\n" % (sha(cj), s))
    o, fl, pr = ar(); ok("R3.8 · un sello de la ronda 6 («congelado acta») → PARA", o.returncode != 0 and "sello" in o.stderr, o.stderr)
    monta(); f = os.path.join(B[1], "corridas", "RT_B1__S1.jsonl"); l = json.loads(open(f).read())
    open(f, "w").write(json.dumps(dict(l, trial_id="S9", sorteo=dict(l["sorteo"], trial_id="S9"))) + "\n"); o, fl, pr = ar()
    ok("R3.9 · un episodio con el trial_id de OTRA lista → PARA", o.returncode != 0 and "trial_id" in o.stderr, o.stderr)
    # cat. 10
    monta(); AS.episodio(B[1], "RT_B1__S1", "S1", nav=["[ERROR] [nav2]: bt_navigator process has died"]); AS.sella(B[1], "RT_B1__S1", cj, s, E[0])
    o, fl, pr = ar(); ok("R3.10 · la regla de cat. 10 da señal y el trabajo NO está en excluidos_sistema.txt → PARA (excluido sin marcar)",
                         o.returncode != 0 and "excluido sin marcar" in o.stderr, o.stderr)
    open(os.path.join(B[1], "excluidos_sistema.txt"), "w").write("RT_B1__S1\tregistro: bt_navigator process has died\n")
    o, fl, pr = ar(); f1 = next((f for f in fl or [] if f["trial_id"] == "S1"), {})
    ok("R3.11 · … y apuntado en excluidos_sistema.txt (como lo escribe el bucle) → 8 filas, la suya excluida, cat. 10, con su motivo",
       o.returncode == 0 and len(fl) == 8 and f1.get("excluido") is True and f1.get("categoria") == 10 and "process has died" in (f1.get("motivo_exclusion") or "")
       and pr["excluidos_cat10"] == {"RT_B1__S1": "registro: bt_navigator process has died"}, (o.stderr, f1))
    ok("R3.11b · metricas.lazo: el excluido fuera del denominador de B1 (n 3, excluidos 1)",
       fl and (lambda Lz: Lz["B1"]["n"] == 3 and Lz["B1"]["excluidos_sistema"] == 1)(ME.lazo(fl, n_boot=20, _prueba=True)), fl and ME.lazo(fl, n_boot=20, _prueba=True).get("B1"))
    monta(); open(os.path.join(B[2], "excluidos_sistema.txt"), "w").write("RT_C25__S6\tregistro: x\n")
    o, fl, pr = ar(); ok("R3.12 · apuntado en excluidos_sistema.txt y la regla no da señal sobre lo guardado → PARA", o.returncode != 0 and "no casa" in o.stderr, o.stderr)
    open(os.path.join(B[2], "excluidos_sistema.txt"), "w").write("RT_C25__S6\tPRUEBA (forzada) doble\n")
    o, fl, pr = ar(); f6 = next((f for f in fl or [] if f["trial_id"] == "S6"), {})
    ok("R3.13 · … con la señal FORZADA de prueba (bucle --prueba-senal-doble), acta de prueba y --es-prueba → excluida con ese motivo",
       o.returncode == 0 and f6.get("excluido") is True and "forzada" in (f6.get("motivo_exclusion") or ""), (o.stderr, f6))
    monta(); AS.episodio(B[1], "RT_B1__S1", "S1", n_sp=3); AS.sella(B[1], "RT_B1__S1", cj, s, E[0])
    o, fl, pr = ar(); ok("R3.14 · «Setting pose» = 3 sin recolocaciones (señal de la guarda) y sin apuntar → PARA", o.returncode != 0 and "Setting pose" in o.stderr, o.stderr)
    # parcial por máquina y sellados sin abrir
    E2 = E + [AS.entrada("RT_B1__D1", lote="RV7_gpuedge_L02", linea=1, destino="sellado"), AS.entrada("RT_B1__Z1", lote="RV7_a6000_L01", linea=1, maquina="a6000")]
    acta2, s2 = AS.acta(td, conjunto=E2)
    for e in E:
        AS.sella(B[1 + E.index(e) % 2], e["trabajo"], cj, s2, e) if os.path.exists(os.path.join(B[1 + E.index(e) % 2], "corridas", e["trabajo"] + ".jsonl")) else None
    monta()
    for i, e in enumerate(E):
        AS.sella(B[1 + i % 2], e["trabajo"], cj, s2, e)
    o, fl, pr = ar(acta_=(acta2, s2), prueba=True)
    ok("R3.15 · conjunto con un trabajo de la A6000, sin --maquina → PARA (falta sin motivo)", o.returncode != 0 and "RT_B1__Z1" in o.stderr, o.stderr)
    o, fl, pr = ar("--maquina=gpuedge", acta_=(acta2, s2))
    ok("R3.16 · --maquina=gpuedge → 8 filas, conjunto parcial dicho, el sellado sin abrir (sin --manifiesto)",
       o.returncode == 0 and len(fl) == 8 and pr["conjunto_parcial"] and pr["sellados_sin_abrir"] == ["RT_B1__D1"] and pr["conjunto_acta"] == 10, o.stderr)
# ---------------------------------------------------------------------------------------------------------------- C · una sola regla
ep = dict(resultado="Abort", politica="C2", n_recolocaciones=1, motivo_fin="no safe accepted state can be reached (choque al colocar)",
          colocaciones=[dict(ok=False, motivo="choque", choque_tele=True)], trial_id="X", celda=1)
try:
    ME.fila_lazo(ep, None); r = "hace la fila"
except ValueError as e:
    r = str(e)
ok("C1 · fila_lazo sin la decisión de cat. 10 → se niega (una sola regla de exclusión)", "cat. 10" in r, r)
f = ME.fila_lazo(ep, None, cat10=C10.sin_senal())
ok("C2 · I169: un choque al colocar en la posición objetivo de C2 cuenta como choque (choque_o_parada 1, choque_al_colocar 1)",
   f["choque_o_parada"] == 1 and f["choque_al_colocar"] == 1 and f["abortado"] == 1 and f["exito_seguro"] == 0, f)
f = ME.fila_lazo(dict(ep, colocaciones=[dict(ok=True, motivo=None)]), dict(success_label=True, choque=False, crossing_time=12.3, failure_category=None),
                 cat10=C10.sin_senal())
ok("C3 · sin choque al colocar y Cross con éxito: choque_o_parada 0 y t_cruce = el de analiza_v3 (el del último tramo)",
   f["choque_o_parada"] == 0 and f["t_cruce"] == 12.3, f)
for nombre, args, espera in (("sin señal, no apuntado → no excluido", ([None], False), False), ("señal y apuntado → excluido", (["x"], True, "x"), True)):
    ok("C4 · cat10.decide: " + nombre, C10.decide("T", *args)["excluido"] is espera)
for nombre, kw in (("señal sin apuntar", dict(senales=["x"], apuntado=False)), ("apuntado sin señal", dict(senales=[None], apuntado=True, motivo_apuntado="x")),
                   ("forzada sin --es-prueba", dict(senales=[None], apuntado=True, motivo_apuntado="PRUEBA (forzada) doble")),
                   ("analiza_v3 dice cat. 10 y la regla no", dict(senales=[None], apuntado=False, av_cat10=True)),
                   ("runtime.sistema y la regla no", dict(senales=[None], apuntado=False, sistema=True))):
    try:
        C10.decide("T", **kw); r = "pasa"
    except C10.NoCasa as e:
        r = str(e)
    ok("C5 · cat10.decide: %s → NoCasa" % nombre, r != "pasa", r)
# salud_rt nuevo = salud_rt de la ronda 6 (sobre episodios inventados con señales de cada clase)
with tempfile.TemporaryDirectory(prefix="r7c_") as td:
    G = os.path.join(td, "g"); AS.escribe(os.path.join(G, "analiza_v3.py"), AS.AV_STUB); AS.escribe(os.path.join(G, "salud_rc.py"), AS.SALUD_RC_STUB)
    AS.escribe(os.path.join(G, "huella_b1.py"), "class Mundo: pass\n")
    viejo = os.path.join(R, "salud_rt.py.antes_20261126i")
    hay_viejo = os.path.isfile(viejo)
    if not hay_viejo:
        viejo = os.path.join(SES, "sesion_2026-11-25_fases_4_a_13", "runtime", "salud_rt.py.antes_20261126i")
        hay_viejo = os.path.isfile(viejo)
    sys.path.insert(0, G)
    import importlib.machinery
    car = lambda p, n: (lambda sp: (lambda m: (sp.loader.exec_module(m), m)[1])(importlib.util.module_from_spec(sp)))(
        importlib.util.spec_from_loader(n, importlib.machinery.SourceFileLoader(n, p)))
    SN = car(os.path.join(R, "salud_rt.py"), "salud_rt_nuevo"); SV = car(viejo, "salud_rt_viejo") if hay_viejo else None
    Bk = os.path.join(td, "b"); casos = []
    rtb = lambda **kw: dict(dict(politica="C2", decisiones=[], n_recolocaciones=0, colocaciones=[], resultado="Abort", motivo_fin="x", sistema=False), **kw)
    for n, kw in (("T_bien", {}), ("T_reg", dict(nav=["[ERROR] [nav2]: Segmentation fault"])), ("T_sp", dict(n_sp=3)),
                  ("T_rec", dict(n_sp=3, runtime=rtb(n_recolocaciones=1, colocaciones=[dict(ok=True, ini_err_amcl=0.01)]))),
                  ("T_amcl", dict(runtime=rtb(n_recolocaciones=1, colocaciones=[dict(ok=True, ini_err_amcl=0.3)]), n_sp=3)),
                  ("T_sis", dict(runtime=rtb(n_recolocaciones=1, sistema=True, colocaciones=[dict(ok=False, motivo="sistema")]), n_sp=3)),
                  ("T_tele", dict(estado="SIN_TELE")), ("T_inf", dict(estado="SALIDA_INFACTIBLE"))):
        AS.episodio(Bk, n, n, **kw); casos.append(n)
    a = [SN.salud(os.path.join(Bk, "corridas"), os.path.join(Bk, "log"), n)[0] for n in casos]
    b = [SV.salud(os.path.join(Bk, "corridas"), os.path.join(Bk, "log"), n)[0] for n in casos] if SV else None
    ok("C6 · salud_rt (regla en rt/cat10) da lo MISMO que el salud_rt de la ronda 6 en 8 episodios (sin señal, registro, «Setting pose», "
       "recolocación, AMCL tras colocar, sistema, SIN_TELE, infactible)", SV is not None and a == b, (hay_viejo, [(x.get("senal_sistema"), y.get("senal_sistema")) for x, y in zip(a, b or [])]))
    ok("C7 · … y las señales son las esperadas", [x.get("senal_sistema") is not None for x in a] == [False, True, True, False, True, True, True, False],
       [x.get("senal_sistema") for x in a])
# ---------------------------------------------------------------------------------------------------------------- R4 · evaluación
with tempfile.TemporaryDirectory(prefix="r7r4_") as td:
    LS = {"RV7_gpuedge_LS": [("RT_B1__D1", "D4_x.jsonl", "sellado", None)]}
    D, G = arbol7(td, dict(L1, **LS))
    cfg_bien = os.path.join(D, "cfg_p99.json"); shutil.copy(os.path.join(R, "config_runtime_p99_D2A.json"), cfg_bien)
    cfg_viejo = os.path.join(D, "cfg_p99_viejo.json")
    v6 = os.path.join(R, "config_runtime_p99_D2A.json.antes_20261126i")
    v6 = v6 if os.path.isfile(v6) else os.path.join(SES, "sesion_2026-11-25_fases_4_a_13", "runtime", "config_runtime_p99_D2A.json.antes_20261126i")
    shutil.copy(v6, cfg_viejo)
    hay_vista = os.path.isfile(VISTA) and sha(VISTA) == AC.VISTA_D2A_SHA
    rh = CF.rangos_desde_vista([json.loads(l) for l in open(VISTA) if l.strip()], 99.0) if hay_vista else None
    rango_bien = os.path.join(D, "rango_d2a.json"); json.dump(dict(rango=rh["rango"] if rh else {}), open(rango_bien, "w"))
    rango_humo = os.path.join(D, "rango_humo.json"); json.dump({"rango": {"d": [0.5, 1.1], "l": [-0.16, 0.16], "th": [-16.0, 16.0]}}, open(rango_humo, "w"))
    vista_mala = os.path.join(td, "vista_otra.jsonl"); shutil.copy(VISTA, vista_mala) if hay_vista else None
    if hay_vista:
        open(vista_mala, "a").write("\n")
    ev = lambda lotes, **kw: escribe_acta(td, lotes, tipo="evaluacion", politicas=("B1",), salida="acta_ev.json", **kw)
    ok("R4.0 · la vista D2-A de verdad está y tiene su sha (3ad4e5cb…)", hay_vista, VISTA)
    o, _, s_ = ev(L1, cfg=cfg_bien, rango=rango_bien); ok("R4.1 · evaluación sin --vista-d2a → se niega (RONDA 8: antes la para el diseño, V2)", s_ is None and ("--vista-d2a" in o.stderr or "V2" in o.stderr), o.stderr)
    o, _, s_ = ev(L1, cfg=cfg_bien, rango=rango_bien, extra=["--vista-d2a", vista_mala])
    ok("R4.2 · evaluación con una vista que no es la de D2-A (otro sha) → se niega", s_ is None and ("sha" in o.stderr or "V2" in o.stderr), o.stderr)
    o, _, s_ = ev(L1, cfg=cfg_bien, rango=rango_humo, extra=["--vista-d2a", VISTA])
    ok("R4.3 · evaluación con el rango SINTÉTICO del humo (sin marca) → se niega: no es el de D2-A", s_ is None and (("D2-A" in o.stderr and "rango" in o.stderr) or "V2" in o.stderr), o.stderr)
    o, _, s_ = ev(L1, cfg=cfg_viejo, rango=rango_bien, extra=["--vista-d2a", VISTA])
    ok("R4.4 · evaluación con la configuración de antes (guarda_incertidumbre_aplica_a_B1 false) → se niega (I169)", s_ is None and ("I169" in o.stderr or "V1" in o.stderr), o.stderr)
    o, _, s_ = ev(L1, cfg=cfg_bien, rango=rango_bien, extra=["--vista-d2a", VISTA])
    ok("R4.5 · evaluación con rango y configuración de D2-A pero listas abiertas (sueltas) → se niega", s_ is None and ("listas sueltas" in o.stderr or "V2" in o.stderr), o.stderr)
    o, _, s_ = ev(LS, cfg=cfg_bien, rango=rango_bien, extra=["--vista-d2a", VISTA, "--d4-tar-sha", "1" * 64, "--d4-ancla", AC.D4_ANCLA, "--d4-receta", "r"])
    ok("R4.6 · evaluación con trabajos sellados y un tar de D4 que no es el de config_d4.json → se niega", s_ is None and ("config_d4.json" in o.stderr or "V2" in o.stderr), o.stderr)
    o, _, s_ = ev(LS, cfg=cfg_bien, rango=rango_bien, extra=["--vista-d2a", VISTA, "--d4-tar-sha", AC.D4_TAR, "--d4-ancla", AC.D4_ANCLA, "--d4-receta", "r"])
    ok("R4.7 · … con el tar y el ancla buenos → se niega igual: las listas selladas tendrían que salir del bucle con el lector (no hecho)",
       s_ is None and ("lector" in o.stderr or "V2" in o.stderr), o.stderr)
    o, _, s_ = ev(L1, cfg=cfg_bien, rango=rango_bien, es_prueba=True, extra=["--vista-d2a", VISTA])
    ok("R4.8 · evaluación con --es-prueba → se niega", s_ is None and "--es-prueba" in o.stderr, o.stderr)
    o, _, s_ = escribe_acta(td, L1, es_prueba=False, salida="acta_p.json"); ok("R4.9 · tipo prueba sin --es-prueba → se niega", s_ is None and "--es-prueba" in o.stderr, o.stderr)
    o, ap, s_ = escribe_acta(td, L1, salida="acta_p.json", cfg=cfg_bien, rango=rango_bien, extra=["--vista-d2a", VISTA])
    A = AC.lee(ap, s_) if s_ else {}
    out = o.stdout
    ok("R4.10 · acta de prueba con la vista: rango_d2a rehecho y comprobado (casa con el rango y la configuración)",
       s_ and A["rango_d2a"]["comprobado"] is True and A["rango_d2a"]["vista_sha256"] == AC.VISTA_D2A_SHA and A["rango_d2a"]["n"] == 318, o.stderr + str(A.get("rango_d2a")))
    ok("R4.11 · el resumen impreso lleva el sha COMPLETO del rango y de la configuración, σpos y σθ, el rango, el rehecho desde D2-A, "
       "un sha por árbol de código y las listas de cada lote",
       s_ and ("rango sha256 %s" % sha(rango_bien)) in out and ("configuración sha256 %s" % sha(cfg_bien)) in out and "σpos máx 0.11154918217895692" in out
       and "guarda_incertidumbre_aplica_a_B1 True" in out and AC.VISTA_D2A_SHA in out and "rt_runtime" in out and "rvg_1" in out
       and "listas: RV7_S1.jsonl RV7_S2.jsonl RV7_S3.jsonl" in out and "trial_id del primero RT_B1__S1 y del último RT_B1__S3" in out, out[-1500:])
    cod = A.get("codigo") or {}
    ok("R4.12 · «codigo»: un sha por árbol (rt_runtime, rv_guiones, cada banco, c25, comun) sacado de la lista blanca",
       {"rt_runtime", "rv_guiones", "rvg_1", "rvg_2", "c25", "comun"} <= set(cod) and all(AC.HEX64.match(v["sha256"]) for v in cod.values())
       and cod == AC.codigo(A), cod)
    o, ap2, s2 = escribe_acta(td, L1, salida="acta_p2.json", cfg=cfg_bien, rango=rango_humo, extra=["--vista-d2a", VISTA])
    A2 = AC.lee(ap2, s2) if s2 else {}
    ok("R4.13 · acta de PRUEBA con el rango del humo y la vista → se escribe, pero dice «comprobado: False» y por qué",
       s2 and A2["rango_d2a"]["comprobado"] is False and A2["rango_d2a"]["no_casa"], A2.get("rango_d2a"))
# ---------------------------------------------------------------------------------------------------------------- M · menores
with tempfile.TemporaryDirectory(prefix="r7m_") as td:
    f = os.path.join(td, "l.jsonl"); open(f, "w").write(lista("S1", politica_humo="B1", tanda_humo="r7"))
    g = os.path.join(td, "m.jsonl"); open(g, "w").write(lista("S1"))
    h = os.path.join(td, "n.jsonl"); open(h, "w").write(lista("S1", nota="lista FALSA"))
    ok("M1 · falsas.marca lee los .jsonl: una lista del humo (politica_humo) y una con la palabra FALSA → marcadas; una limpia → no",
       FA.marca(f) and FA.marca(h) and FA.marca(g) is None, (FA.marca(f), FA.marca(h), FA.marca(g)))
with tempfile.TemporaryDirectory(prefix="r7m2_") as td:
    D, G = arbol7(td, L1)
    o, acta, s = escribe_acta(td, L1); A = AC.lee(acta, s); BR = bucle_mod(td)
    for kw, espera, que in ((dict(es_prueba=False), 2, "--es-prueba"), (dict(es_prueba=True, prueba_senal_doble=["RT_B1__S1"]), None, None)):
        a = types.SimpleNamespace(maquina="gpuedge", etiqueta="R7M", bancos=2, lotes=["RV7_gpuedge_L01"], acta=acta, acta_sha=s, prueba_senal=None,
                                  prueba_lote_repetido=None, **kw)
        try:
            BR.prepara_acta(a); rc = 0
        except SystemExit as e:
            rc = e.code
        log = open(os.path.join(td, "bucle_gpuedge_R7M.log")).read() if os.path.exists(os.path.join(td, "bucle_gpuedge_R7M.log")) else ""
        if espera == 2:
            ok("M2 · el bucle con un acta de prueba SIN --es-prueba → exit 2", rc == 2 and que in log, (rc, log[-200:]))
        else:
            ok("M3 · … con --es-prueba (y --prueba-senal-doble) pasa el tipo y sigue (aquí PARA 6 más adelante: el RT del acta no es el del bucle)",
               rc == 6 and "--es-prueba" not in log.splitlines()[-1], (rc, log[-200:]))
    # excluidos_sistema.txt con motivo, con --prueba-senal-doble (guarda de verdad, salud inventada)
    b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.a = types.SimpleNamespace(etiqueta="R7M", bancos=2, esc=0); b.G = G
    logs = []; b.log = lambda **kw: logs.append(kw); b.acta = dict(A=A, cong_sha="c" * 64, env={}); b.curso = None
    b.forz_lote = set(); b.forz_sen = set(); b.forz_doble = {"RT_B1__S1": 2}; b.vivos_de_bancos = lambda ks: []
    b.salud = lambda nombre, k, dest: dict(trial_id=nombre, senal_sistema=None, hz_ctl=20.0, sinc_ok=True, cruza=False, laser_v2_ok=True)
    b.corre = lambda trs, n, et: {t[0]: (1 + i % 2, t[3]) for i, t in enumerate(trs)}
    b.mueve = lambda *x: None; marcados = {}; b.marca_guardados = lambda nom, fin: marcados.update(fin)
    for k in (1, 2):
        os.makedirs(os.path.join(td, "rvg_%d" % k, "rt"), exist_ok=True)
    try:
        b.lote("RV7_gpuedge_L01", 2); rc = 0
    except SystemExit as e:
        rc = e.code
    ex = C10.lee_excluidos(os.path.join(td, "rvg_1", "rt", "excluidos_sistema.txt"))
    ok("M4 · --prueba-senal-doble: señal en el lote y en la repetición → el bucle escribe excluidos_sistema.txt «TRABAJO<tab>motivo»",
       rc == 0 and ex == {"RT_B1__S1": "PRUEBA (forzada) doble"} and "RT_B1__S1" in marcados
       and any(l.get("evento") == "excluidos_sistema" for l in logs), (rc, ex, [l.get("evento") for l in logs]))
    ex_old = os.path.join(td, "x.txt"); open(ex_old, "w").write("RT_B1__S9\n")
    ok("M5 · lee_excluidos entiende también el formato de la ronda 6 (sólo el trabajo)", C10.lee_excluidos(ex_old) == {"RT_B1__S9": None})
# ---------------------------------------------------------------------------------------------------------------- guiones generados
c = open(os.path.join(R, "corre_rt.sh")).read(); q = open(os.path.join(R, "cola_rt.sh")).read(); b = open(os.path.join(R, "bucle_rt.py")).read()
ok("S1 · corre_rt.sh: entorno_acta.py trabajo (conjunto, otro banco) y el sello del acta antes de crear nada y de arrancar el banco",
   c.index("entorno_acta.py trabajo") < c.index("mkdir -p $C $LOGDIR") < c.index('echo "$SELLO" > $C/$NOMBRE.sello') < c.index("bash $B/banco.sh arranca")
   and "YA GUARDADO EN OTRO BANCO" in c)
ok("S2 · cola_rt.sh: entorno_acta.py trabajo por trabajo, repetido.txt y sello_mal.txt, «ya hecho» con el sello del acta",
   q.count('entorno_acta.py trabajo "$ACTA"') == 2 and q.count("repetido.txt") == 2 and q.count('= "$SELLO" ]') == 2 and q.rstrip().endswith("exit 0"))
ok("S3 · bucle_rt.py: ya_guardados antes de repartir, motivos propios, --es-prueba, el acta en «empieza», excluidos con motivo",
   b.index("hechos = self.ya_guardados(nom, trabajos)") < b.index("asig = self.corre(trabajos, n, et)") and "MOTIVO_SELLO" in b and "MOTIVO_REPETIDO" in b
   and "acta_sha256=acta_[\"A\"][\"_sha\"]" in b and '"%s\\t%s\\n" % (t,' in b)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
