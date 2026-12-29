#!/usr/bin/env python3
"""Batería de la RONDA 6 (26-nov-2026; runtime_humo/RONDA6_ACTA.md) en el Mac, sin ROS, sin red y sin modelos. Todo
inventado, en temporales propios que se borran al acabar. Prueba el ACTA DE EVALUACIÓN en lista blanca (rt/acta.py) y las
puertas que la exigen: escribe_acta.py, congela.py, politica_de_trabajo.py, entorno_acta.py, rt/carga.py, analiza_runtime.py
y bucle_rt.prepara_acta. Las C2 de prueba son corridas INVENTADAS con salidas escritas a mano (ninguna sale de un modelo),
con su preparación, su consenso.json y su política hecha con llm_comun.ConsensoC2, para que el recálculo sea de verdad.
  V · la vía buena: escribe_acta → congela → politica_de_trabajo (B1, C2.5, C2) con el entorno del acta.
  G1 · política de otra carpeta o carpeta tocada; corrida de otra preparación, sin config_base, con otro modelo.
  G2 · analiza_runtime: episodios de otro congelado, sin sello, de una política que no está.
  G3 · HOLGURA_ZONA (y SINC, PY_RT) del entorno: congela, politica_de_trabajo y entorno_acta se niegan.
  G4 · lotes y listas: «..», lista cambiada, lote que no está en el acta.
  N · menores: acta de evaluación con --prueba-senal; umbral del objeto ≠ manifiesto; features_version None; tipo
      evaluación sin el C2.5 v2; los guiones generados (env -i, cerrojo, sello) en su sitio.
  G5 (el cerrojo, flock) no se prueba aquí: macOS no trae flock. Va en gpuedge.
  python3 -B pruebas/prueba_ronda6.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
"""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
from rt import acta as AC, procedencia as PR, politicas as PO, carga as CA, config as CF   # noqa: E402
LC = PO.llm_comun()
LLM_REAL = os.path.join(PO.LLM_DIR, "llm_comun.py")
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:320] if det and not cond else ""), flush=True)


C2 = {"cross_when": {"box": {"est_d": [0.55, 0.80], "est_l": [-0.04, 0.04], "est_theta": [-4.0, 4.0]}}, "abort_when": {"const": False},
      "target_rules": [], "default_target": {"est_d": 0.65, "est_l": 0.0, "est_theta": 0.0},
      "relationships": [{"variables": ["est_l", "est_theta"], "description": "prueba de la ronda 6"}],
      "evidence": [{"claim": "prueba", "record_ids": []}], "limitations": ["prueba: no la dio ningún modelo"]}
CAJA = dict(est_d=[0.46, 0.80], est_l=[-0.18, 0.18], est_theta=[-17.0, 17.0])


def ej(r, o):
    AS.escribe(r, json.dumps(o, indent=1, ensure_ascii=False) + "\n"); return sha(r)


def prep_c2(P, mensajes="mensajes de prueba"):
    os.makedirs(P, exist_ok=True)
    m = ej(os.path.join(P, "mensajes.json"), [{"role": "user", "content": mensajes}]); c = ej(os.path.join(P, "caja_probada.json"), CAJA)
    ej(os.path.join(P, "manifiesto.json"), dict(cond="C2", ficheros={"mensajes.json": m, "caja_probada.json": c}))
    return P


def corrida_c2(C, prep, ancho=0.04, modelo_coincide=True, config=True):
    """Una corrida de C2 INVENTADA como las de corre_llm.py (llama, valida, consenso) con 5 salidas escritas a mano."""
    os.makedirs(C, exist_ok=True); res = []; objs = {}
    o = json.loads(json.dumps(C2)); o["cross_when"]["box"]["est_l"] = [-ancho, ancho]
    for k in range(1, 6):
        f = os.path.join(C, "llamada_%d.txt" % k); AS.escribe(f, json.dumps(o)); objs[k] = LC.parsea(open(f).read())[0]
        res.append(dict(k=k, codigo="OK", texto_sha256=sha(f)))
        ej(os.path.join(C, "llamada_%d.json" % k), dict(k=k, modelo_devuelto="modelo-de-prueba", modelo_coincide=modelo_coincide, texto_sha256=sha(f)))
    info = dict(cond="C2", modo="real", en_curso=False, n_llamadas=5, autorizacion=dict(ruta="/x/autorizacion.txt", sha256="a" * 64),
                prep_manifiesto_sha256=sha(os.path.join(prep, "manifiesto.json")), mensajes_sha256=sha(os.path.join(prep, "mensajes.json")))
    if config:
        info.update(config_base=dict(ruta="/x/config.json", sha256="c" * 64), configs_por_llamada={"cfg_%d.json" % k: "d" * 64 for k in range(1, 6)})
    ej(os.path.join(C, "corrida.json"), info)
    ej(os.path.join(C, "validacion.json"), dict(cond="C2", llm_comun_sha256=sha(LLM_REAL), resultados=res, validas=[1, 2, 3, 4, 5]))
    p = os.path.join(C, "politica_consenso_C2.json")
    s = ej(p, LC.ConsensoC2(objs, CAJA, LC.K_CONSENSO).a_json())
    ej(os.path.join(C, "consenso.json"), dict(estado="OK", politica="politica_consenso_C2.json", sha256=s, validas=[1, 2, 3, 4, 5]))
    return p


def arbol6(td):
    """El árbol de arbol_sintetico con lo que la ronda 6 mira además: corre_rt.sh montado (K=; D=; COPIA=) y su cyclone,
    params/, un lote con su lista, llm_comun.py (copia del de verdad) y las corridas y la preparación de C2."""
    D = AS.arbol(td)
    for k, b in ((1, "rvg_1"), (2, "rvg_2")):
        AS.escribe(os.path.join(td, b, "corre_rt.sh"), "#!/bin/bash\nK=%d; D=%d; COPIA=%s\n" % (k, 180 + k, b))
        AS.escribe(os.path.join(td, b, "cyclone_b%d.xml" % (180 + k)), "<cyclone/>\n")
    G = os.path.join(td, "rv_guiones")
    AS.escribe(os.path.join(G, "params", "MANIFIESTO.json"), "[]\n"); AS.escribe(os.path.join(G, "params", "A1.yaml"), "a: 1\n")
    AS.escribe(os.path.join(G, "listas", "L6_B1.jsonl"), json.dumps(dict(trial_id="X1", d=0.7, l=0.0, th=0.0)) + "\n")
    AS.escribe(os.path.join(G, "listas", "L6_C2.jsonl"), json.dumps(dict(trial_id="X2", d=0.7, l=0.0, th=0.0)) + "\n")
    AS.escribe(os.path.join(G, "lotes", "L6_gpuedge.txt"), "RT_B1__X1 A1 L6_B1.jsonl abierto\nRT_C2__X2 A1 L6_C2.jsonl abierto\n")
    os.makedirs(os.path.join(td, "llm"), exist_ok=True); shutil.copy(LLM_REAL, os.path.join(td, "llm", "llm_comun.py"))
    prep = prep_c2(os.path.join(td, "prep_C2")); pol = corrida_c2(os.path.join(td, "corr_C2"), prep)
    os.makedirs(os.path.join(td, "actas"), exist_ok=True)
    return D, G, prep, pol


def escribe_acta(td, extra=None, tipo="prueba", salida=None, env=None, pol=None, prep=None, lote="L6_gpuedge", quita=()):
    D = os.path.join(td, "rt_runtime"); j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    pol = pol or os.path.join(td, "corr_C2", "politica_consenso_C2.json"); prep = prep or os.path.join(td, "prep_C2")
    salida = salida or os.path.join(td, "actas", "acta.json")
    if os.path.exists(salida):
        os.remove(salida)
    a = ["--salida", salida, "--tipo", tipo, "--nota", "acta de la batería de la ronda 6", "--rt", D,
         "--runtime-config", os.path.join(D, "cfg.json"), "--rango", os.path.join(D, "rango.json"), "--rango-origen", "batería",
         "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"), "--guiones", os.path.join(td, "rv_guiones"),
         "--politica", "B1", "--politica", "C2.5=" + j, "--c25-sha", sha(j), "--politica", "C2=" + pol, "--prep", "C2=" + prep,
         "--mensajes-sha", "C2=" + sha(os.path.join(prep, "mensajes.json")), "--llm-comun-sha", sha(os.path.join(td, "llm", "llm_comun.py")),
         "--lote", lote, "--holgura-zona", "cruce", "--py-rt", sys.executable, "--rt-memo", os.path.join(D, "a.json")] + (extra or []) + \
        (["--es-prueba"] if tipo == "prueba" else [])   # RONDA 7
    for q in quita:
        i = a.index(q); del a[i:i + 2]
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "escribe_acta.py")] + a, capture_output=True, text=True, env=dict(ENV, **(env or {})))
    return o, salida, (sha(salida) if os.path.exists(salida) else None)


def congela(acta, s, env=None):
    return subprocess.run([sys.executable, "-B", os.path.join(R, "congela.py"), "--acta", acta, "--acta-sha", s], capture_output=True, text=True,
                          env=dict(ENV, **(env or {})))


def pt(td, acta, s, nombre="RT_B1__X1", banco="rvg_1", lista=None, env=None, n_extra=None):
    D = os.path.join(td, "rt_runtime")
    a = [nombre, os.path.join(D, "congelado.json"), os.path.join(td, banco), os.path.join(td, "rv_guiones"), acta, s] + ([lista, "abierto"] if lista else [])
    A = AC.lee(acta, s) if s and len(s) == 64 and os.path.isfile(acta) and sha(acta) == s else None
    e = dict(AC.entorno_para_hijos(A) if A else {}, **(env or {}))
    return subprocess.run([sys.executable, "-B", os.path.join(R, "politica_de_trabajo.py")] + (a if n_extra is None else a[:n_extra]),
                          capture_output=True, text=True, env=e)


# ---------------------------------------------------------------------------------------------------------------- V · vía buena
with tempfile.TemporaryDirectory(prefix="r6v_") as td:
    D, G, prep, pol = arbol6(td)
    o, acta, s = escribe_acta(td)
    A = AC.lee(acta, s) if s else None
    ok("V1 · escribe_acta (B1, C2.5, C2, lote L6) → escribe; recalcula la C2 desde sus llamadas (igual) y ata su carpeta entera",
       o.returncode == 0 and A and A["corridas"]["C2"]["recalculo"]["igual"] and A["arboles"] and "sha256 " + s in o.stdout
       and "ACTA DE PRUEBA" in o.stdout, o.stdout[-300:] + o.stderr)
    o2, _, _ = escribe_acta(td, salida=acta) if False else (subprocess.run([sys.executable, "-B", os.path.join(R, "escribe_acta.py"),
                                                                           "--salida", acta, "--tipo", "prueba", "--nota", "x", "--rt", D,
                                                                           "--runtime-config", "a", "--rango", "b", "--rango-origen", "c",
                                                                           "--banco", "d", "--guiones", "e", "--politica", "B1", "--lote", "L6",
                                                                           "--holgura-zona", "cruce", "--py-rt", sys.executable],
                                                                          capture_output=True, text=True, env=ENV), None, None)
    ok("V2 · escribe_acta no pisa un acta que ya existe", o2.returncode != 0 and "no se pisa" in o2.stderr, o2.stderr)
    o = congela(acta, s); M = json.load(open(os.path.join(D, "congelado.json"))) if o.returncode == 0 else {}
    ok("V3 · congela.py --acta --acta-sha → escribe RT/congelado.json con «acta» y la C2 rehecha igual",
       o.returncode == 0 and (M.get("acta") or {}).get("sha256") == s and "rehecha desde sus llamada_k.txt" in o.stdout and ": True" in o.stdout,
       o.stdout[-300:] + o.stderr)
    for nom in ("RT_B1__X1", "RT_C25__X", "RT_C2__X2"):
        r = pt(td, acta, s, nombre=nom); ok("V4 · politica_de_trabajo %s con el acta y su entorno → casa" % nom, r.returncode == 0 and "ACTA_TIPO=prueba" in r.stdout, r.stdout)
    r = pt(td, acta, s, lista=os.path.join(G, "listas", "L6_B1.jsonl")); ok("V5 · … y con la lista del trabajo (está en el acta) → casa", r.returncode == 0, r.stdout)
    r = pt(td, acta, s, n_extra=4); ok("V6 · la llamada vieja (sin acta) → no casa", r.returncode == 3 and "RONDA 6" in r.stdout, r.stdout)
    r = pt(td, acta, s[:16]); ok("V7 · --acta-sha corto → no casa", r.returncode == 3 and "64" in r.stdout, r.stdout)
    r = pt(td, acta, "e" * 64); ok("V8 · otro sha tecleado → no casa (no es el acta apuntada)", r.returncode == 3 and "no es el acta apuntada" in r.stdout, r.stdout)
    o = congela(acta, s); ok("V9 · congela no pisa el congelado", o.returncode != 0 and "no se pisa" in o.stderr, o.stderr)
    # entorno_acta.py (lo de corre_rt.sh)
    ea = lambda orden, env: subprocess.run(["/usr/bin/env", "-i"] + ["%s=%s" % kv for kv in env.items()] +
                                           [sys.executable, "-I", "-B", os.path.join(R, "entorno_acta.py"), orden, acta, s], capture_output=True, text=True)
    base = dict(PATH=os.environ["PATH"], HOME=os.environ["HOME"])
    o = ea("exporta", base); w = o.stdout.strip()
    ok("V10 · entorno_acta exporta → las variables del acta (SINC=1, HOLGURA_ZONA=cruce, PY_RT…) y ACTA/ACTA_SHA, entre comillas",
       o.returncode == 0 and "SINC=1" in w and "HOLGURA_ZONA=cruce" in w and ("ACTA_SHA=" + s) in w and "PY_RT=" in w
       and "PYTHONDONTWRITEBYTECODE=1" in w, o.stdout + o.stderr)
    limpio = dict(AC.entorno_para_hijos(A, ACTA=acta, ACTA_SHA=s, CONGELADO_SHA="0" * 64), RT_LIMPIO="1")
    o = ea("comprueba", limpio); ok("V11 · entorno_acta comprueba con EXACTAMENTE el entorno del acta → 0", o.returncode == 0, o.stdout)
# ---------------------------------------------------------------------------------------------------------------- G1
with tempfile.TemporaryDirectory(prefix="r6g1_") as td:
    D, G, prep, pol = arbol6(td)
    otra = corrida_c2(os.path.join(td, "corr_C2_otra"), prep, ancho=0.03)          # otra corrida, otra política, todo coherente
    o, acta, s = escribe_acta(td); o = congela(acta, s)
    ok("G1.0 · base: acta y congelado", o.returncode == 0, o.stdout[-200:] + o.stderr)
    orig = open(pol, "rb").read(); shutil.copy(otra, pol)                         # la política de OTRA carpeta, copiada encima
    r = pt(td, acta, s, nombre="RT_C2__X2")
    ok("G1.1 · politica_de_trabajo: la política de otra corrida copiada en la carpeta → no casa", r.returncode == 3, r.stdout)
    cj = os.path.join(D, "congelado.json"); os.rename(cj, cj + ".bueno")
    o = congela(acta, s)
    ok("G1.1b · congela.py con esa carpeta → se niega: la política y el árbol de la corrida no son los del acta",
       o.returncode != 0 and "no casa con el acta" in o.stderr and not os.path.exists(cj), o.stderr)
    o = subprocess.run([sys.executable, "-B", os.path.join(AQUI, "congela_sin_acta.py"), R, "--salida", cj, "--runtime-config", os.path.join(D, "cfg.json"),
                        "--rango", os.path.join(D, "rango.json"), "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"),
                        "--guiones", os.path.join(td, "rv_guiones"), "--politica", "B1", "--politica", "C2.5=" + os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"),
                        "--c25-sha", sha(os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")), "--politica", "C2=" + pol,
                        "--llm-comun-de-las-politicas", sha(LLM_REAL)], capture_output=True, text=True, env=dict(ENV, HOLGURA_ZONA="cruce"))
    Mh = json.load(open(cj)); Mh["acta"] = dict(ruta=os.path.relpath(acta, D), sha256=s, tipo="prueba"); json.dump(Mh, open(cj, "w"))
    r = pt(td, acta, s, nombre="RT_C2__X2")
    ok("G1.1c · un congelado HECHO A MANO con esa carpeta (sha coherentes con el disco, «acta» puesta) → no casa: no está en el acta",
       o.returncode == 0 and r.returncode == 3 and "el acta" in r.stdout, (o.stderr, r.stdout))
    os.remove(cj); os.rename(cj + ".bueno", cj)
    o, acta_b, s_b = escribe_acta(td, salida=os.path.join(td, "actas", "acta_b.json"))
    ok("G1.2 · escribe_acta con esa carpeta → se niega (consenso.json no dice esa política)", o.returncode != 0 and "consenso.json" in o.stderr, o.stderr)
    con = os.path.join(td, "corr_C2", "consenso.json"); c0 = open(con).read()
    json.dump(dict(json.loads(c0), sha256=sha(pol)), open(con, "w"))                # y si además se «arregla» consenso.json…
    o, _, _ = escribe_acta(td, salida=os.path.join(td, "actas", "acta_b.json"))
    ok("G1.3 · … y con consenso.json retocado para casar → se niega: rehecha desde sus llamada_k.txt no da esa política",
       o.returncode != 0 and "rehecha desde sus llamada_k.txt" in o.stderr, o.stderr)
    open(pol, "wb").write(orig); open(con, "w").write(c0)
    r = pt(td, acta, s, nombre="RT_C2__X2"); ok("G1.4 · devuelta la política → casa otra vez", r.returncode == 0, r.stdout)
    AS.escribe(os.path.join(td, "corr_C2", "nota.txt"), "x\n")
    r = pt(td, acta, s, nombre="RT_C2__X2"); ok("G1.5 · un fichero de más en la carpeta de la corrida → no casa (árbol)", r.returncode == 3 and "árbol" in r.stdout, r.stdout)
    os.remove(os.path.join(td, "corr_C2", "nota.txt"))
    p2 = prep_c2(os.path.join(td, "prep_C2_otra"), mensajes="otros mensajes")
    o, _, _ = escribe_acta(td, salida=os.path.join(td, "actas", "acta_c.json"), prep=p2)
    ok("G1.6 · escribe_acta con otra preparación (no la que dice corrida.json) → se niega", o.returncode != 0 and "preparación" in o.stderr, o.stderr)
    o, _, _ = escribe_acta(td, salida=os.path.join(td, "actas", "acta_c.json"), extra=["--mensajes-sha", "C2=" + "7" * 64])
    ok("G1.7 · --mensajes-sha que no es el de la preparación → se niega", o.returncode != 0 and "mensajes" in o.stderr, o.stderr)
    c3 = os.path.join(td, "corr_sin_config"); corrida_c2(c3, prep, config=False)
    o, _, _ = escribe_acta(td, salida=os.path.join(td, "actas", "acta_d.json"), pol=os.path.join(c3, "politica_consenso_C2.json"))
    ok("G1.8 · corrida sin config_base ni configs_por_llamada → se niega", o.returncode != 0 and "config_base" in o.stderr, o.stderr)
    c4 = os.path.join(td, "corr_otro_modelo"); corrida_c2(c4, prep, modelo_coincide=False)
    o, _, _ = escribe_acta(td, salida=os.path.join(td, "actas", "acta_d.json"), pol=os.path.join(c4, "politica_consenso_C2.json"))
    ok("G1.9 · una llamada válida con modelo_coincide false → se niega", o.returncode != 0 and "modelo_coincide" in o.stderr, o.stderr)
    A = AC.lee(acta, s)
    try:
        r = AC.recalcula_desde_acta(A, "C2"); ok("G1.10 · recalcula_desde_acta (lo que usan congela y prueba_carga) → igual", r["igual"], r)
    except AC.Rechazo as e:
        ok("G1.10 · recalcula_desde_acta → igual", False, e)
# ---------------------------------------------------------------------------------------------------------------- G2 · analiza
# RONDA 7: con el conjunto del acta y la línea de órdenes nueva (sin BANCO:TRABAJO); lo que se prueba es lo de la ronda 6.
with tempfile.TemporaryDirectory(prefix="r6g2_") as td:
    D = AS.mundo_analiza(td, R); cj = os.path.join(D, "congelado.json")
    Bk = os.path.join(td, "rvg_1", "rt")

    def caso(trabajos, sello_otra=(), tipo="prueba"):
        """acta con ESOS trabajos en el conjunto; los episodios sellados con ella (o con otra acta los de sello_otra)."""
        if os.path.isdir(Bk):
            shutil.rmtree(Bk)
        E = [AS.entrada(n, linea=i + 1) for i, n in enumerate(trabajos)]
        acta, s = AS.acta(td, tipo=tipo, conjunto=E)
        for e in E:
            AS.episodio(Bk, e["trabajo"], e["trial_id_lista"], pol=e["politica"])
            AS.sella(Bk, e["trabajo"], cj, "9" * 64 if e["trabajo"] in sello_otra else s, e)
        open(os.path.join(Bk, "guardados.txt"), "w").write("".join("%s L\n" % n for n in trabajos))
        return acta, s, E

    def ar(acta, s, extra=(), env=None, prueba=True):
        out = os.path.join(td, "salida.jsonl")
        for x in (out, out + ".procedencia.json"):
            if os.path.exists(x):
                os.remove(x)
        o = subprocess.run([sys.executable, "-B", os.path.join(R, "analiza_runtime.py"), out] + list(extra) + ["--congelado=" + cj, "--acta=" + acta, "--acta-sha=" + s]
                           + (["--es-prueba"] if prueba else []), capture_output=True, text=True, env=dict(ENV, **(env or {})))
        return o, os.path.exists(out)
    acta, s, E = caso(["RT_B1__A"]); o, esc = ar(acta, s); ok("G2.1 · un trabajo con el sello de ahora → etiqueta", o.returncode == 0 and esc, o.stderr)
    acta, s, E = caso(["RT_B1__A", "RT_B1__B"], sello_otra=("RT_B1__B",)); o, esc = ar(acta, s)
    ok("G2.2 · con uno sellado con otra acta → NO etiqueta y no escribe nada", o.returncode != 0 and not esc and "sello" in o.stderr, o.stderr)
    acta, s, E = caso(["RT_B1__C"]); os.remove(os.path.join(Bk, "corridas", "RT_B1__C.sello")); o, esc = ar(acta, s)
    ok("G2.3 · uno sin sello (como los del humo HR5) → NO etiqueta", o.returncode != 0 and "no tiene" in o.stderr, o.stderr)
    acta, s, E = caso(["RT_C2__D"]); o, esc = ar(acta, s)
    ok("G2.4 · un episodio de C2, que no está en el congelado (sólo B1 y C2.5) → NO etiqueta", o.returncode != 0 and "congelado trae" in o.stderr, o.stderr)
    acta, s, E = caso(["RT_B1__A"]); f = os.path.join(Bk, "corridas", "RT_B1__A.jsonl"); l = json.loads(open(f).read())
    open(f, "w").write(json.dumps(dict(l, congelado_sha256="8" * 64)) + "\n"); o, esc = ar(acta, s)
    ok("G2.5 · sello del trabajo bien pero un episodio dice otro congelado → NO etiqueta", o.returncode != 0 and "se corrió con el congelado" in o.stderr, o.stderr)
    acta, s, E = caso(["RT_B1__A"])
    o, esc = ar(acta, s, env={"HOLGURA_ZONA": "todo"}); ok("G3.a · analiza con HOLGURA_ZONA=todo en el entorno → NO etiqueta", o.returncode != 0 and "HOLGURA_ZONA" in o.stderr, o.stderr)
    o, esc = ar(acta, s, extra=["--admite-sin-guarda"]); ok("G2.6 · --admite-sin-guarda con acta de prueba → se admite", o.returncode == 0, o.stderr)
    acta2, s2, _ = caso(["RT_B1__A"], tipo="evaluacion")
    o, esc = ar(acta2, s2, extra=["--admite-sin-guarda"], prueba=False)
    ok("N1 · --admite-sin-guarda con un acta de evaluación → se niega (RONDA 8: o el acta de evaluación a mano no es la del diseño)", o.returncode != 0 and ("PRUEBA" in o.stderr or "exige el diseño" in o.stderr), o.stderr)
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "analiza_runtime.py"), os.path.join(td, "x.jsonl"), "--congelado=" + cj, "--es-prueba"],
                       capture_output=True, text=True, env=ENV)
    ok("G2.7 · analiza sin --acta → se niega", o.returncode != 0 and "--acta" in o.stderr, o.stderr)
# ---------------------------------------------------------------------------------------------------------------- G3 · entorno
with tempfile.TemporaryDirectory(prefix="r6g3_") as td:
    D, G, prep, pol = arbol6(td)
    o, acta, s = escribe_acta(td); A = AC.lee(acta, s)
    o = congela(acta, s, env={"HOLGURA_ZONA": "todo"})
    ok("G3.1 · HOLGURA_ZONA=todo congela.py --acta … → se niega y lo dice (no se congela desde el entorno)",
       o.returncode != 0 and "HOLGURA_ZONA='todo'" in o.stderr and not os.path.exists(os.path.join(D, "congelado.json")), o.stderr)
    o = congela(acta, s, env={"SINC": "0"}); ok("G3.2 · SINC=0 congela … → se niega", o.returncode != 0 and "SINC" in o.stderr, o.stderr)
    o = congela(acta, s); ok("G3.3 · sin nada en el entorno → congela, con HOLGURA_ZONA del acta (cruce)",
                             o.returncode == 0 and json.load(open(os.path.join(D, "congelado.json")))["entorno"]["HOLGURA_ZONA"] == "cruce", o.stdout + o.stderr)
    for k, v in (("HOLGURA_ZONA", "todo"), ("SINC", "0"), ("PY_RT", "/usr/bin/python3"), ("RC_GUIONES", G), ("PAD_CERRADO", "60")):
        r = pt(td, acta, s, env={k: v}); ok("G3.4 · politica_de_trabajo con %s=%s → no casa" % (k, v), r.returncode == 3 and k in r.stdout, r.stdout)
    r = subprocess.run([sys.executable, "-I", os.path.join(R, "entorno_acta.py"), "exporta", acta, s], capture_output=True, text=True,
                       env=dict(PATH=os.environ["PATH"], HOME=os.environ["HOME"], HOLGURA_ZONA="todo"))
    ok("G3.5 · entorno_acta exporta con HOLGURA_ZONA=todo en quien lanza → se niega (no se tapa con env -i)", r.returncode == 3 and "HOLGURA_ZONA" in r.stdout, r.stdout)
    limpio = dict(AC.entorno_para_hijos(A, ACTA=acta, ACTA_SHA=s, CONGELADO_SHA="0" * 64), RT_LIMPIO="1", PYTHONPATH="/x")
    r = subprocess.run(["/usr/bin/env", "-i"] + ["%s=%s" % kv for kv in limpio.items()] + [sys.executable, "-I", os.path.join(R, "entorno_acta.py"), "comprueba", acta, s],
                       capture_output=True, text=True)
    ok("G3.6 · entorno_acta comprueba con una variable de más (PYTHONPATH) → 3", r.returncode == 3 and "PYTHONPATH" in r.stdout, r.stdout)
# ---------------------------------------------------------------------------------------------------------------- G4 · muestra
with tempfile.TemporaryDirectory(prefix="r6g4_") as td:
    D, G, prep, pol = arbol6(td)
    AS.escribe(os.path.join(td, "fuera", "listas", "L6_B1.jsonl"), "{}\n")
    AS.escribe(os.path.join(G, "lotes", "L6M_gpuedge.txt"), "RT_B1__X1 A1 ../../fuera/listas/L6_B1.jsonl abierto\n")
    o, _, _ = escribe_acta(td, lote="L6M_gpuedge", salida=os.path.join(td, "actas", "acta_m.json"))
    ok("G4.1 · escribe_acta con un lote cuya lista sale de rv_guiones/listas/ («..») → se niega", o.returncode != 0 and ".." in o.stderr, o.stderr)
    o, acta, s = escribe_acta(td); o = congela(acta, s); A = AC.lee(acta, s)
    try:
        AC.lote_en_acta(A, G, "L6M_gpuedge"); r = "pasa"
    except AC.Rechazo as e:
        r = str(e)
    ok("G4.2 · un lote que no está en el acta → Rechazo (el bucle PARA)", "no está en el acta" in r, r)
    lf = os.path.join(G, "listas", "L6_B1.jsonl"); l0 = open(lf).read(); open(lf, "a").write("{}\n")
    try:
        AC.lote_en_acta(A, G, "L6_gpuedge"); r = "pasa"
    except AC.Rechazo as e:
        r = str(e)
    ok("G4.3 · una lista del lote cambiada tras el acta → Rechazo", "sha en disco" in r, r)
    r2 = pt(td, acta, s)
    ok("G4.4 · … y politica_de_trabajo tampoco casa (la lista está en la lista blanca)", r2.returncode == 3 and "L6_B1.jsonl" in r2.stdout, r2.stdout)
    open(lf, "w").write(l0)
    r = pt(td, acta, s, lista=os.path.join(td, "fuera", "listas", "L6_B1.jsonl"))
    ok("G4.5 · politica_de_trabajo con una LISTA de otro árbol → no casa", r.returncode == 3 and "lista" in r.stdout, r.stdout)
    AS.escribe(os.path.join(G, "listas", "nueva.jsonl"), "{}\n")
    r = pt(td, acta, s, lista=os.path.join(G, "listas", "nueva.jsonl"))
    ok("G4.6 · una lista dentro de rv_guiones/listas/ que no está en el acta → no casa", r.returncode == 3 and "no está en el acta" in r.stdout, r.stdout)
    AS.escribe(os.path.join(G, "lotes", "L6S_gpuedge.txt"), "RT_B1__S1 A1 D4_x.jsonl sellado\n")
    o, _, _ = escribe_acta(td, lote="L6S_gpuedge", salida=os.path.join(td, "actas", "acta_s.json"))
    ok("G4.7 · un lote con trabajos sellados sin --d4-tar-sha / --d4-ancla / --d4-receta → se niega", o.returncode != 0 and "d4" in o.stderr, o.stderr)
    o, a_s, s_s = escribe_acta(td, lote="L6S_gpuedge", salida=os.path.join(td, "actas", "acta_s.json"),
                               extra=["--d4-tar-sha", "1" * 64, "--d4-ancla", AC.D4_ANCLA, "--d4-receta", "receta de prueba"])
    A_s = AC.lee(a_s, s_s) if s_s else {}
    ok("G4.8 · con ellos (acta de prueba) → escribe; de la lista sellada no hay sha (no se abre)",
       o.returncode == 0 and (A_s.get("muestra") or {}).get("d4", {}).get("ancla_sha256") == AC.D4_ANCLA
       and not any("D4_x" in f for f in A_s.get("ficheros") or {}), o.stderr)
# ---------------------------------------------------------------------------------------------------------------- N · menores
with tempfile.TemporaryDirectory(prefix="r6n_") as td:
    D, G, prep, pol = arbol6(td)
    o, _, _ = escribe_acta(td, tipo="evaluacion", salida=os.path.join(td, "actas", "acta_e.json"))
    ok("N2 · acta de EVALUACIÓN con un C2.5 que no es el v2 → se niega (RONDA 8: antes la para la configuración por valor, V1)", o.returncode != 0 and ("v2" in o.stderr or "V1" in o.stderr), o.stderr)
    o, _, _ = escribe_acta(td, extra=["--py-rt", "python3"], salida=os.path.join(td, "actas", "acta_p.json"), quita=("--py-rt",))
    ok("N3 · --py-rt python3 → se niega (PY_RT obligatorio, sin caída)", o.returncode != 0 and "py-rt" in o.stderr, o.stderr)
    o, acta, s = escribe_acta(td); congela(acta, s); A = AC.lee(acta, s)
    fake = os.path.join(td, "c25_falso"); os.makedirs(fake)
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib"); cfg = CF.valores(json.load(open(os.path.join(R, "config_runtime_p99_D2A.json"))))
    cj = os.path.join(D, "congelado.json")
    for umbral, fv, que in ((0.5, "F_C25_V1", "umbral"), (0.72, None, "rasgos")):
        open(os.path.join(fake, "c25_modelo.py"), "w").write(
            "class O:\n    umbral = %r\n    features_version = %r\n\ndef carga(r):\n    return O()\n" % (umbral, fv))
        sys.modules.pop("c25_modelo", None)
        try:
            CA.carga("C2.5", [j], cfg, {"d": [0.5, 1.1]}, c25_dir=fake, congelado=cj, acta=acta, acta_sha=s); r = "carga"
        except SystemExit as e:
            r = str(e)
        ok("N4 · C2.5 con el objeto %s (umbral %r, rasgos %r) → carga se niega" % ("con otro umbral que el manifiesto" if que == "umbral" else "sin features_version", umbral, fv),
           r != "carga" and que in r, r)
    sys.modules.pop("c25_modelo", None)
    try:
        CA.carga("B1", [], cfg, {"d": [0.5, 1.1]}, congelado=cj); r = "carga"
    except SystemExit as e:
        r = str(e)
    ok("N5 · rt/carga estricto sin acta → se niega", "--acta" in r, r)
    try:
        CA.carga("B1", [], cfg, {"d": [0.5, 1.1]}, congelado=cj, acta=acta, acta_sha=s); r = "carga"
    except SystemExit as e:
        r = str(e)
    ok("N6 · rt/carga con el acta y su congelado → carga B1", r == "carga", r)
    sp = importlib.util.spec_from_file_location("bucle_rt", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)
    BR.raiz = lambda m: td
    ae = os.path.join(td, "actas", "acta_ev_minima.json"); json.dump(dict(esquema=AC.ESQUEMA, tipo="evaluacion"), open(ae, "w"))
    a = types.SimpleNamespace(maquina="gpuedge", etiqueta="R6N", bancos=1, lotes=["L6_gpuedge"], acta=ae, acta_sha=sha(ae), prueba_senal=["X"], prueba_lote_repetido=None)
    try:
        BR.prepara_acta(a); rc = 0
    except SystemExit as e:
        rc = e.code
    ok("N7 · bucle con un acta de EVALUACIÓN y --prueba-senal → exit 2 (RONDA 8: o 6, el acta de evaluación a mano no la lee ninguna puerta)", rc in (2, 6), rc)
    a = types.SimpleNamespace(maquina="gpuedge", etiqueta="R6N", bancos=1, lotes=["L6_gpuedge"], acta=acta, acta_sha=s, prueba_senal=None, prueba_lote_repetido=None, es_prueba=True)
    os.environ["HOLGURA_ZONA"] = "todo"
    try:
        BR.prepara_acta(a); rc = 0
    except SystemExit as e:
        rc = e.code
    os.environ.pop("HOLGURA_ZONA", None)
    log = open(os.path.join(td, "bucle_gpuedge_R6N.log")).read()
    ok("G3.7 · bucle con HOLGURA_ZONA=todo en su entorno → PARA 6 (lo dice el registro)", rc == 6 and "HOLGURA_ZONA" in log, log[-300:])
# ---------------------------------------------------------------------------------------------------------------- G5 · antes de cada lote
with tempfile.TemporaryDirectory(prefix="r6g5_") as tmp:
    sp = importlib.util.spec_from_file_location("bucle_rt", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)
    BR.raiz = lambda m: tmp
    for k in range(1, 3):
        os.makedirs(os.path.join(tmp, "rvg_%d" % k), exist_ok=True)
    P = os.path.join(tmp, "proc"); BR.PROC = P
    for pid, env, cmd in ((201, b"BANCO_ID=rvg_2\0", b"python3\0sim2d.py\0"), (202, b"BANCO_ID=rvg_1\0", b"/usr/bin/python3\0/opt/ros/humble/bin/_ros2_daemon\0")):
        os.makedirs(os.path.join(P, str(pid))); open(os.path.join(P, str(pid), "environ"), "wb").write(env); open(os.path.join(P, str(pid), "cmdline"), "wb").write(cmd)
    b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.a = types.SimpleNamespace(etiqueta="R6G5", bancos=2); b.G = os.path.join(tmp, "rv_guiones")
    logs = []; b.log = lambda **kw: logs.append(kw); b.lee_lote = lambda nom: [("RT_B1__X", "A1", "l.jsonl", "abierto")]
    b.corre = lambda *x: (_ for _ in ()).throw(AssertionError("no se tenía que lanzar nada"))
    try:
        b.lote("L2", 2); rc = 0
    except SystemExit as e:
        rc = e.code
    pa = [l for l in logs if l.get("evento") == "PARA"]
    ok("G5.1 · antes de un lote, un proceso vivo de un banco (no el ros2-daemon) → PARA 7 sin lanzar nada, y marca no matar",
       rc == 7 and pa and [v["pid"] for v in pa[0]["vivos"]] == [201] and getattr(b, "no_matar", False), (rc, logs))
    os.remove(os.path.join(P, "201", "cmdline")); os.remove(os.path.join(P, "201", "environ")); os.rmdir(os.path.join(P, "201"))
    b.no_matar = False; logs.clear(); b.corre = lambda tr, n, et: {}
    b.guarda = lambda asig, nom, i: (dict(sha_b1_mal=[], laser_v2_mal=[], congelado_mal=[], pasa=True, senales_ids=[]), {})
    b.marca_guardados = lambda nom, fin: None; b.curso = None
    try:
        b.lote("L2", 2); rc = 0
    except SystemExit as e:
        rc = e.code
    ok("G5.2 · con sólo el ros2-daemon de un banco vivo (queda entre ensayos) → el lote sigue", rc == 0, (rc, logs))
# ---------------------------------------------------------------------------------------------------------------- guiones generados
c = open(os.path.join(R, "corre_rt.sh")).read(); q = open(os.path.join(R, "cola_rt.sh")).read(); b = open(os.path.join(R, "bucle_rt.py")).read()
ok("S1 · corre_rt.sh: env -i y comprobación del entorno, cerrojo y sello ANTES de crear nada en el destino y de arrancar el banco; sin caída a python3",
   c.index("exec env -i") < c.index("entorno_acta.py comprueba") < c.index("flock -n 9") < c.index("mkdir -p $C") < c.index("bash $B/banco.sh arranca")
   and "PY_RT=python3" not in c and '"$ACTA" "$ACTA_SHA" $LISTA $DEST' in c and "--congelado-sha $CONGELADO_SHA" in c)
ok("S2 · cola_rt.sh: cerrojo al empezar, «ya hecho» sólo con el sello de ahora, sello_mal.txt y exit 0 al acabar",
   q.index("flock -n 9") < q.index("while read -r") and q.count('"$(cat $C/$NOMBRE.sello 2>/dev/null)" = "$SELLO"') == 2 and q.rstrip().endswith("exit 0"))
ok("S3 · bucle_rt.py: --acta obligatorio, prepara_acta antes de importar la guarda, cerrojo del banco a la cola, sello en la guarda",
   b.index("acta_ = prepara_acta(a)") < b.index("import salud_rt as _s") and "pass_fds=(fd,)" in b and 'sello="distinto o sin sello"' in b
   and 'ap.add_argument("--acta", required=True)' in b)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
