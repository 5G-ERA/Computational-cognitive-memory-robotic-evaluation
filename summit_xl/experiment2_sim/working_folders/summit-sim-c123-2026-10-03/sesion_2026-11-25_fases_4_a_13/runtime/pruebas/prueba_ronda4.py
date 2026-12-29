#!/usr/bin/env python3
"""Batería de la RONDA 4 (26-nov-2026; runtime_humo/RONDA4.md) en el Mac, sin ROS, sin red y sin modelos. Todo sintético,
en temporales propios que se borran al acabar.
  A · G1: el congelado cubre lo montado en los bancos, ensayo*/celda/sim2d y lo que importan, los mapas, salud_rc/analiza_v3/
      huella_b1 y el mundo de la guarda; subcarpetas de rt/; banco y guiones del congelado; llamada vieja sin banco.
  B · entorno: RT_MEMO, MUNDO_B1, HOLGURA_ZONA, RC_GUIONES; nombre sin RT_.
  C · G2: artefacto o rango marcado como falso o sintético (ruta, clave, palabra, \\u00c9) → congela y politica_de_trabajo
      se niegan; minúsculas y «false» de JSON no cuentan.
  D · G3: --llm-comun-de-las-politicas obligatorio, contra el desplegado, validacion.json y llm_comun_sha256 de la política;
      un congelado con otro sha → no casa.
  E · rt/carga.py con el llm_comun.py de verdad y una C2 de PRUEBA escrita aquí (5 salidas inventadas por
      llm_comun.ConsensoC2, como en el humo 3): carga; marcada falsa → se niega; con otro llm_comun_sha256 → se niega;
      con un congelado al lado que dice otro sha → se niega.
  F · G4 en bucle_rt.py con colas falsas: guardados.txt, barre_huerfanos, aparta_cortado y un lote cortado y relanzado.
  G · prueba_previa: un TimeoutExpired es PARA registrado (rc 124), no una caída. ESPERA_COLA.
  python3 -B pruebas/prueba_ronda4.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
RONDA 5 (26-nov): adaptada a lo que la ronda 5 exige (RONDA5.md): el C2.5 del árbol es un joblib inventado con su
C25_CONGELADO.json y congela lleva --c25-sha (A1 = 36); las C2 de D llevan una corrida INVENTADA en modo real al lado (sin
--sin-validacion, que ya no existe); E carga con estricto=False (corrida no exigida, artefacto inventado); F mira los
procesos vivos en un /proc vacío. Lo nuevo de la ronda 5 está en prueba_ronda5.py.
"""
import hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import arbol_sintetico as AS   # noqa: E402
ENV = {k: v for k, v in os.environ.items() if k not in ("RT_MEMO", "MUNDO_B1", "HOLGURA_ZONA", "RC_GUIONES", "SINC")}
RES = []


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:260] if det and not cond else ""), flush=True)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def pt(td, nombre="RT_C25__X", banco="rvg_1", guiones="rv_guiones", env=None, n_args=4):
    D = os.path.join(td, "rt_runtime"); a = [nombre, os.path.join(D, "congelado.json"), os.path.join(td, banco), os.path.join(td, guiones)]
    return subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "pt_sin_acta.py"), R] + a[:n_args], capture_output=True,
                          text=True, env=dict(ENV, **(env or {})))


def congela(td, extra, env=None):
    D = os.path.join(td, "rt_runtime"); s = os.path.join(D, "congelado.json")
    if os.path.exists(s):
        os.remove(s)
    return subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "congela_sin_acta.py"), R, "--salida", s, "--runtime-config", os.path.join(D, "cfg.json"),
                           "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"), "--guiones", os.path.join(td, "rv_guiones"),
                           "--politica", "B1"] + extra, capture_output=True, text=True, env=dict(ENV, **(env or {})))


def c25(td):
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    return ["--politica", "C2.5=" + j, "--c25-sha", sha(j)]


# ---------------------------------------------------------------------------------------------------------------- A · G1
with tempfile.TemporaryDirectory(prefix="r4a_") as td:
    D = AS.arbol(td); T = AS.todos(td)
    M = AS.congelado(td, T)
    ok("A0 · todo en su sitio → casa (rc 0)", pt(td).returncode == 0, pt(td).stdout + pt(td).stderr)
    import importlib
    sys.path.insert(0, R); PT = importlib.import_module("politica_de_trabajo")
    ex = sorted(os.path.relpath(r, D) for r in PT.exigidos(M, D))
    ok("A1 · exigidos = lo que se espera a mano (36: 7 del runtime, el joblib de C2.5 y su manifiesto, 12 por banco, 3 de rv_guiones)",
       ex == sorted(T) and len(ex) == 36,
       sorted(set(ex) ^ set(T)))
    for f in ("../rvg_2/ensayo.py", "../rvg_1/corre_rt.sh", "../rvg_2/cola_rt.sh", "../rvg_1/banco.sh", "../rvg_1/ensayo_v2.py",
              "../rvg_2/celda.py", "../rvg_1/sim2d.py", "../rvg_1/mapa_fino/mapa_25mm_vano.png", "../rvg_2/mapa_robot/rbk_2026_09_17_16_23_20.yaml",
              "../rv_guiones/salud_rc.py", "../rv_guiones/analiza_v3.py", "../rv_guiones/huella_b1.py"):
        p = os.path.normpath(os.path.join(D, f)); orig = open(p, "rb").read()
        open(p, "ab").write(b"\n# cambio\n"); o = pt(td); open(p, "wb").write(orig)
        ok("A2 · %s cambiado tras congelar → no casa (rc 3)" % f, o.returncode == 3 and "sha distinto" in o.stdout, o.stdout)
    p = os.path.join(td, "rvg_1", "otro.py"); open(p, "a").write("# cambio\n")
    ok("A3 · un .py del banco que nadie importa (otro.py) no cuenta", pt(td).returncode == 0)
    open(os.path.join(td, "rvg_1", "ensayo_rc.py"), "a").write("import otro\n"); M = AS.congelado(td, T)
    o = pt(td); ok("A4 · si ensayo_rc.py pasa a importar otro.py, otro.py tiene que estar congelado", o.returncode == 3 and "otro.py" in o.stdout, o.stdout)
    open(os.path.join(td, "rvg_1", "ensayo_rc.py"), "w").write(AS.PY_BANCO["ensayo_rc.py"]); M = AS.congelado(td, T)
    os.makedirs(os.path.join(D, "rt", "sub")); open(os.path.join(D, "rt", "sub", "x.py"), "w").write("#\n")
    o = pt(td); ok("A5 · un .py nuevo en una subcarpeta de rt/ → no casa (antes rc 0, R4c)", o.returncode == 3 and "rt/sub/x.py" in o.stdout, o.stdout)
    shutil.rmtree(os.path.join(D, "rt", "sub")); os.makedirs(os.path.join(D, "rt", "__pycache__")); open(os.path.join(D, "rt", "__pycache__", "m.pyc"), "w").write("x")
    ok("A6 · __pycache__ no cuenta", pt(td).returncode == 0)
    shutil.copytree(os.path.join(td, "rvg_1"), os.path.join(td, "rvg_3"))
    o = pt(td, banco="rvg_3"); ok("A7 · un banco que no está en el congelado → no casa", o.returncode == 3 and "no es de los congelados" in o.stdout, o.stdout)
    shutil.copytree(os.path.join(td, "rv_guiones"), os.path.join(td, "rv_otros"))
    o = pt(td, guiones="rv_otros"); ok("A8 · otros guiones → no casa", o.returncode == 3 and "no son los congelados" in o.stdout, o.stdout)
    o = pt(td, n_args=2); ok("A9 · llamada de un corre_rt.sh viejo (sin banco ni guiones) → no casa", o.returncode == 3 and "corre_rt.sh viejo" in o.stdout, o.stdout)
    M2 = dict(M); [M2.pop(k) for k in ("bancos", "guiones", "mundo_b1")]
    json.dump(M2, open(os.path.join(D, "congelado.json"), "w"))
    o = pt(td); ok("A10 · congelado de la ronda 3 (sin bancos, guiones ni mundo_b1) → no casa", o.returncode == 3 and "antes de la ronda 4" in o.stdout, o.stdout)
    AS.congelado(td, T)
    # ------------------------------------------------------------------------------------------------------------ B
    o = pt(td, env={"RT_MEMO": os.path.join(td, "rvg_1", "otro.py")})
    ok("B1 · RT_MEMO fuera de lo congelado → no casa", o.returncode == 3 and "RT_MEMO" in o.stdout, o.stdout)
    ok("B2 · RT_MEMO a un fichero congelado → casa", pt(td, env={"RT_MEMO": os.path.join(D, "cfg.json")}).returncode == 0)
    o = pt(td, env={"MUNDO_B1": os.path.join(td, "rvg_2", "mapa_fino", "mapa_25mm_vano.yaml")})
    ok("B3 · MUNDO_B1 de otro banco → no casa", o.returncode == 3 and "MUNDO_B1" in o.stdout, o.stdout)
    ok("B4 · MUNDO_B1 = el congelado → casa", pt(td, env={"MUNDO_B1": os.path.join(td, "rvg_1", "mapa_fino", "mapa_25mm_vano.yaml")}).returncode == 0)
    o = pt(td, env={"HOLGURA_ZONA": "todo"}); ok("B5 · HOLGURA_ZONA distinta de la congelada → no casa", o.returncode == 3 and "HOLGURA_ZONA" in o.stdout, o.stdout)
    o = pt(td, env={"RC_GUIONES": os.path.join(td, "rvg_2")}); ok("B6 · RC_GUIONES que no es el banco → no casa", o.returncode == 3 and "RC_GUIONES" in o.stdout, o.stdout)
    for nom in ("ZZ_B1__X", "RT_B1X", "B1__X"):
        o = pt(td, nombre=nom); ok("B7 · nombre %s (sin RT_…__) → no casa (antes ZZ_B1__X salía como B1)" % nom, o.returncode == 3 and "RT_<política>" in o.stdout, o.stdout)
    # ------------------------------------------------------------------------------------------------------------ C · G2
    os.remove(os.path.join(D, "congelado.json"))
    base = ["--rango", os.path.join(D, "rango.json")]
    o = congela(td, base + c25(td))
    ok("C0 · congela con artefacto y rango limpios → escribe", o.returncode == 0 and pt(td).returncode == 0, o.stdout + o.stderr)
    casos = {"FALSA_c25.json": "{}", "dir_falso/a.json": "{}", "rt_humo9/a.json": "{}", "clave.json": '{"falsa": true}',
             "clave2.json": '{"sintetico": 1}', "palabra.json": '{"nota": "política FALSA del humo"}',
             "unicode.json": '{"nota": "rango SINT\\u00c9TICO"}', "plural.json": '{"x": ["FALSAS"]}'}
    for nom, c in casos.items():
        AS.escribe(os.path.join(D, "arts", nom), c)
        o = congela(td, base + ["--politica", "C2.5=" + os.path.join(D, "arts", nom)])
        ok("C1 · congela se niega con %s" % nom, o.returncode != 0 and "FALSO" in o.stderr, o.stdout + o.stderr)
    for nom, c in (("limpio_minusc.json", '{"rango": {}, "nota": "esto es falsa alarma, no sintético", "v": false}'),):
        AS.escribe(os.path.join(D, "arts", nom), c)                  # RONDA 5: como rango (el C2.5 tiene que ser un joblib)
        o = congela(td, ["--rango", os.path.join(D, "arts", nom)] + c25(td))
        ok("C2 · minúsculas y «false» de JSON no cuentan (%s)" % nom, o.returncode == 0, o.stdout + o.stderr)
    AS.escribe(os.path.join(D, "rango_s.json"), '{"rango": {}, "nota": "rango SINTÉTICO = el de la rejilla"}')
    o = congela(td, ["--rango", os.path.join(D, "rango_s.json")] + c25(td))
    ok("C3 · congela se niega con un rango que dice SINTÉTICO (como rango_sintetico.json del humo)", o.returncode != 0 and "rango" in o.stderr, o.stderr)
    shutil.rmtree(os.path.join(D, "arts")); os.remove(os.path.join(D, "rango_s.json"))
    AS.escribe(os.path.join(td, "FALSAS", "a.json"), "{}")
    M = AS.congelado(td, T + ["../FALSAS/a.json"], politicas={"C2.5": ["../FALSAS/a.json"], "B1": []})
    o = pt(td); ok("C4 · un congelado escrito a mano con un artefacto FALSO, con su sha → politica_de_trabajo no casa", o.returncode == 3 and "FALSO" in o.stdout, o.stdout)
    os.symlink(os.path.join(td, "FALSAS", "a.json"), os.path.join(D, "limpio.json"))
    M = AS.congelado(td, T + ["limpio.json"], politicas={"C2.5": ["limpio.json"], "B1": []})
    o = pt(td); ok("C5 · un enlace con nombre limpio a un artefacto FALSO → no casa (realpath)", o.returncode == 3 and "FALSO" in o.stdout, o.stdout)
    os.remove(os.path.join(D, "limpio.json"))
# ---------------------------------------------------------------------------------------------------------------- D · G3
with tempfile.TemporaryDirectory(prefix="r4d_") as td:
    D = AS.arbol(td); AS.escribe(os.path.join(td, "llm", "llm_comun.py"), "# llm_comun de prueba\n")
    LL = sha(os.path.join(td, "llm", "llm_comun.py"))
    pc2 = AS.politica(os.path.join(td, "corr"))
    b = ["--rango", os.path.join(D, "rango.json"), "--politica", "C2=" + pc2]
    o = congela(td, b); ok("D1 · C2 sin --llm-comun-de-las-politicas → se niega", o.returncode != 0 and "falta --llm-comun" in o.stderr, o.stderr)
    o = congela(td, b + ["--llm-comun-de-las-politicas", "0" * 64]); ok("D2 · con un sha que no es el desplegado → se niega", o.returncode != 0 and "no es el que escribió" in o.stderr, o.stderr)
    o = congela(td, b + ["--llm-comun-de-las-politicas", LL]); ok("D3 · sin corrida (corrida.json, validacion.json) al lado → se niega (ya no hay --sin-validacion)", o.returncode != 0 and "corrida.json" in o.stderr, o.stderr)
    AS.corrida(os.path.join(td, "corr"), llm="1" * 64)
    o = congela(td, b + ["--llm-comun-de-las-politicas", LL]); ok("D4 · validacion.json con otro sha → se niega", o.returncode != 0 and "corrida de C2 dice llm_comun" in o.stderr, o.stderr)
    AS.corrida(os.path.join(td, "corr"), llm=LL)
    o = congela(td, b + ["--llm-comun-de-las-politicas", LL]); o2 = pt(td, nombre="RT_C2__X")
    M = json.load(open(os.path.join(D, "congelado.json"))) if o.returncode == 0 else {}
    ok("D5 · todo casa → escribe, apunta llm_comun y politica_de_trabajo casa", o.returncode == 0 and o2.returncode == 0
       and M.get("llm_comun", {}).get("sha256_politicas") == LL, o.stdout + o.stderr + o2.stdout)
    M["llm_comun"]["sha256_politicas"] = "2" * 64; json.dump(M, open(os.path.join(D, "congelado.json"), "w"))
    o = pt(td, nombre="RT_C2__X"); ok("D6 · congelado con otro sha de las políticas (ficheros coherentes) → no casa", o.returncode == 3 and "llm_comun.py desplegado" in o.stdout, o.stdout)
    del M["llm_comun"]; json.dump(M, open(os.path.join(D, "congelado.json"), "w"))
    o = pt(td, nombre="RT_C2__X"); ok("D7 · congelado con C2 y sin llm_comun → no casa", o.returncode == 3 and "sha256_politicas" in o.stdout, o.stdout)
    o = congela(td, b + ["--llm-comun-de-las-politicas", LL]); open(os.path.join(td, "llm", "llm_comun.py"), "a").write("# otra versión\n")
    o = pt(td, nombre="RT_C2__X"); ok("D8 · llm_comun.py desplegado cambiado tras congelar → no casa", o.returncode == 3, o.stdout)
    open(os.path.join(td, "llm", "llm_comun.py"), "w").write("# llm_comun de prueba\n")
    d = json.load(open(pc2)); d["llm_comun_sha256"] = "3" * 64; json.dump(d, open(pc2, "w"))
    o = congela(td, b + ["--llm-comun-de-las-politicas", LL]); ok("D9 · la política trae otro llm_comun_sha256 → congela se niega", o.returncode != 0 and "dice llm_comun" in o.stderr, o.stderr)
# ---------------------------------------------------------------------------------------------------------------- E · carga
sys.path.insert(0, R)
from rt import carga as CA, config as CF, politicas as PO   # noqa: E402
LC = PO.llm_comun()
cfg = CF.valores(json.load(open(os.path.join(R, "config_runtime_p99_D2A.json")))); rango = {"d": [0.5, 1.1], "l": [-0.16, 0.16], "th": [-16, 16]}
c2 = {"cross_when": {"box": {"est_d": [0.55, 0.80], "est_l": [-0.04, 0.04], "est_theta": [-4.0, 4.0]}}, "abort_when": {"const": False},
      "target_rules": [], "default_target": {"est_d": 0.65, "est_l": 0.0, "est_theta": 0.0},
      "relationships": [{"variables": ["est_l", "est_theta"], "description": "prueba de carga de la ronda 4"}],
      "evidence": [{"claim": "prueba de carga", "record_ids": []}], "limitations": ["prueba: no la dio ningún modelo"]}
caja = dict(est_d=[0.46, 0.80], est_l=[-0.18, 0.18], est_theta=[-17.0, 17.0])
J = LC.ConsensoC2({str(i): json.loads(json.dumps(c2)) for i in range(1, 6)}, caja).a_json()
hay = sha(os.path.join(PO.LLM_DIR, "llm_comun.py"))


def carga_c2(d, cong=None):
    with tempfile.TemporaryDirectory(prefix="r4e_") as td:
        f = os.path.join(td, "politica_consenso_C2.json"); json.dump(d, open(f, "w"))
        old = CA.CONGELADO
        if cong is not None:
            CA.CONGELADO = os.path.join(td, "congelado.json"); json.dump(cong, open(CA.CONGELADO, "w"))
        try:
            P, us, inf = CA.carga("C2", [f], cfg, rango, estricto=False); return "carga", inf   # RONDA 5: corrida en prueba_ronda5
        except SystemExit as e:
            return "se niega", str(e)
        finally:
            CA.CONGELADO = old


ok("E0 · sin congelado al lado (el del Mac no existe) la carga lo dice: llm_comun_congelado = None", not os.path.exists(CA.CONGELADO))
r, inf = carga_c2(J); ok("E1 · C2 de prueba sin marca → carga; informe con el sha del desplegado", r == "carga" and inf[0]["llm_comun_sha256"] == hay and inf[0]["llm_comun_congelado"] is None, inf)
r, inf = carga_c2(dict(J, falsa=True)); ok("E2 · la misma con «falsa»: true → se niega", r == "se niega" and "FALSO" in inf, inf)
r, inf = carga_c2(dict(J, nota="política FALSA")); ok("E3 · la misma con la palabra FALSA → se niega", r == "se niega", inf)
r, inf = carga_c2(dict(J, llm_comun_sha256="4" * 64)); ok("E4 · con otro llm_comun_sha256 → se niega", r == "se niega" and "la política dice llm_comun" in inf, inf)
r, inf = carga_c2(dict(J, llm_comun_sha256=hay)); ok("E5 · con el llm_comun_sha256 del desplegado → carga", r == "carga", inf)
r, inf = carga_c2(J, cong={"llm_comun": {"sha256_politicas": "5" * 64}}); ok("E6 · congelado al lado con otro sha → se niega", r == "se niega" and "≠ el del congelado" in inf, inf)
r, inf = carga_c2(J, cong={"llm_comun": {"sha256_politicas": hay}}); ok("E7 · congelado al lado con el sha del desplegado → carga", r == "carga" and inf[0]["llm_comun_congelado"] == hay, inf)
r, inf = carga_c2(J, cong={"politicas": {}}); ok("E8 · congelado al lado sin llm_comun → se niega", r == "se niega", inf)
try:
    CA.carga("B1", [], cfg, dict(rango, falsa=True)); r = "carga"
except SystemExit as e:
    r = str(e)
ok("E9 · un rango (dict) marcado → carga se niega con cualquier política", "rango marcado" in r, r)
# ---------------------------------------------------------------------------------------------------------------- F · G4
sp = importlib.util.spec_from_file_location("bucle_rt", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)


class SaludFalsa:
    @staticmethod
    def salud(C, L, nombre):
        return [dict(trial_id=nombre, senal_sistema=None, hz_ctl=20.0, sinc_ok=True, cruza=True, n_setting_pose=2,
                     n_setting_pose_esperado=2, laser_v2_ok=True)]


def bucle(tmp, dest="abierto", corta_tras=None, logs=None):
    BR.raiz = lambda m: tmp; BR.salud_rt = SaludFalsa
    trabajos = [("RT_B1__X%02d" % i, "A1", "l.jsonl", dest) for i in range(12)]
    os.makedirs(os.path.join(tmp, "rv_guiones", "colas"), exist_ok=True)
    for k in range(1, 5):
        os.makedirs(os.path.join(tmp, "rvg_%d" % k), exist_ok=True)
    b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.G = os.path.join(tmp, "rv_guiones"); b.forz_lote = set(); b.forz_sen = set()
    b.contenedores = set(); b.procs = []; b.curso = None; b.a = types.SimpleNamespace(etiqueta="R4P", bancos=4)
    BR.PROC = os.path.join(tmp, "proc_vacio"); os.makedirs(BR.PROC, exist_ok=True)   # RONDA 5: ningún proceso vivo
    logs = [] if logs is None else logs; b.log = lambda **kw: logs.append(kw)
    b.lee_lote = lambda nom: trabajos
    corre0 = BR.Bucle.corre

    def corre(tr, n, et):           # el corre de verdad hasta el asig; los «ensayos», a mano (cola_rt.sh: ya hecho = .jsonl)
        asig = {}
        for i, t in enumerate(tr):
            k = 1 + i % n; C = os.path.join(BR.destino(BR.banco("gpuedge", k), t[3]), "corridas"); os.makedirs(C, exist_ok=True)
            asig[t[0]] = (k, t[3]); b.curso[1].add((t[0], k, t[3])) if b.curso is not None else None
            if corta_tras is not None and i == corta_tras:
                raise SystemExit(143)
            if not os.path.exists(os.path.join(C, t[0] + ".jsonl")):
                open(os.path.join(C, t[0] + ".arranque.txt"), "w").write("arranque normal\n")
                open(os.path.join(C, t[0] + ".jsonl"), "w").write('{"trial_id": "%s"}\n' % t[0])
        return asig
    b.corre = corre
    assert corre0
    try:
        b.barre_huerfanos(); b.lote("L", 4); rc = 0
    except SystemExit as e:
        rc = e.code
    finally:
        b.para_colas = lambda: dict(grupos_SIGTERM=[], grupos_SIGKILL=[], espera_s=0.0, grupos_vivos=[])
        BR.subprocess.run = lambda cmd, **kw: types.SimpleNamespace(stdout="", returncode=1)
        b.limpia(); BR.subprocess.run = subprocess.run
    return rc, logs


def corridas(tmp, dest="abierto"):
    out = {}
    for k in range(1, 5):
        C = os.path.join(BR.destino(BR.banco("gpuedge", k), dest), "corridas")
        out[k] = sorted(f for f in os.listdir(C) if f.endswith(".jsonl")) if os.path.isdir(C) else []
    return out


def guardados(tmp, dest="abierto"):
    out = set()
    for k in range(1, 5):
        g = os.path.join(BR.destino(BR.banco("gpuedge", k), dest), "guardados.txt")
        out |= {l.split()[0] for l in open(g)} if os.path.exists(g) else set()
    return out


with tempfile.TemporaryDirectory(prefix="r4f_") as tmp:
    rc, logs = bucle(tmp)
    ok("F1 · lote entero: los 12 trabajos en guardados.txt, nada apartado", rc == 0 and len(guardados(tmp)) == 12 and
       not any(l.get("evento") == "limpieza" and l.get("cortado") for l in logs), [l.get("evento") for l in logs])
    C = os.path.join(tmp, "rvg_2", "rt", "corridas"); open(os.path.join(C, "RT_B1__RESTO.jsonl"), "w").write("{}\n")
    rc, logs = bucle(tmp)
    hu = [l for l in logs if l.get("evento") == "huerfanos"]
    ok("F2 · un .jsonl sin guarda (resto) se aparta al empezar, sin abrirlo; los guardados se quedan",
       hu and hu[0]["apartados"] == {"2/abierto": ["RT_B1__RESTO"]} and sum(len(v) for v in corridas(tmp).values()) == 12
       and os.path.exists(os.path.join(tmp, "rvg_2", "rt", "sustituidos", hu[0]["a"].split("/")[1], "corridas", "RT_B1__RESTO.jsonl")), hu)
with tempfile.TemporaryDirectory(prefix="r4f_") as tmp:
    rc, logs = bucle(tmp, corta_tras=7)
    lim = [l for l in logs if l.get("evento") == "limpieza"][-1]
    ok("F3 · lote cortado (7 de 12 escritos): limpia aparta los 7 a sustituidos/L_cortado_*, corridas/ vacío, nada en guardados",
       rc == 143 and lim["cortado"] and lim["cortado"]["apartados_por_destino"] == {"abierto": 7} and
       sum(len(v) for v in corridas(tmp).values()) == 0 and not guardados(tmp), lim)
    rc, logs = bucle(tmp)
    ok("F4 · el mismo lote relanzado: se rehace entero y los 12 pasan la guarda (guardados.txt)",
       rc == 0 and len(guardados(tmp)) == 12 and sum(len(v) for v in corridas(tmp).values()) == 12, [l.get("evento") for l in logs])
with tempfile.TemporaryDirectory(prefix="r4f_") as tmp:
    rc, logs = bucle(tmp, corta_tras=5)
    shutil.rmtree(os.path.join(tmp, "rvg_1", "rt", "sustituidos"))          # como un kill -9: lo cortado se deja en corridas/
    for k in range(1, 3):
        C = os.path.join(tmp, "rvg_%d" % k, "rt", "corridas"); open(os.path.join(C, "RT_B1__X0%d.jsonl" % (k - 1)), "w").write("{}\n")
    rc, logs = bucle(tmp)
    hu = [l for l in logs if l.get("evento") == "huerfanos"][0]
    ok("F5 · restos de un bucle muerto sin limpia: se apartan al empezar y el lote se rehace y pasa la guarda",
       rc == 0 and hu["apartados"] and len(guardados(tmp)) == 12, hu)
with tempfile.TemporaryDirectory(prefix="r4f_") as tmp:
    rc, logs = bucle(tmp, dest="prueba_ruta", corta_tras=6)
    lim = [l for l in logs if l.get("evento") == "limpieza"][-1]
    txt = json.dumps(logs, ensure_ascii=False)
    ok("F6 · destino cerrado (prueba_ruta): lo cortado se aparta dentro de rt_prueba/ y el registro abierto no lleva nombres",
       lim["cortado"]["apartados_por_destino"] == {"prueba_ruta": 6} and "RT_B1__X0" not in txt
       and os.path.isdir(os.path.join(tmp, "rvg_1", "rt_prueba", "sustituidos")), txt[:200])
    for k in (1, 2):
        open(os.path.join(tmp, "rvg_%d" % k, "rt_prueba", "corridas", "RT_B1__Y.jsonl"), "w").write("{}\n")
    rc, logs = bucle(tmp, dest="prueba_ruta")
    hu = [l for l in logs if l.get("evento") == "huerfanos"][0]
    ok("F7 · huérfanos de un cerrado: al registro abierto sólo el número", hu["apartados"] == {"1/prueba_ruta": 1, "2/prueba_ruta": 1}
       and len(guardados(tmp, "prueba_ruta")) == 12, hu)
# ---------------------------------------------------------------------------------------------------------------- G
with tempfile.TemporaryDirectory(prefix="r4g_") as tmp:
    BR.raiz = lambda m: tmp
    os.makedirs(os.path.join(tmp, "rv_guiones", "lotes")); open(os.path.join(tmp, "rv_guiones", "lotes", "L.txt"), "w").write("RT_B1__X A1 l.jsonl abierto\n")
    b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.G = os.path.join(tmp, "rv_guiones"); b.a = types.SimpleNamespace(lotes=["L"], bancos=2)
    # RONDA 6: RT y PY_RT salen del acta (aquí uno de mentira: sólo para llegar a la prueba previa)
    b.acta = dict(A=dict(_ruta=os.path.join(tmp, "acta.json"), _sha="0" * 64,
                         entorno=dict(valores=dict(RT=os.path.join(tmp, "rt_runtime"), PY_RT=sys.executable))), env={})

    def lenta(cmd, **kw):
        raise subprocess.TimeoutExpired(cmd, kw.get("timeout"))
    BR.subprocess.run = lenta
    try:
        pv = b.prueba_previa(); cae = None
    except Exception as e:                                           # noqa: BLE001
        pv = {}; cae = repr(e)
    BR.subprocess.run = subprocess.run
    ok("G1 · prueba_previa con un TimeoutExpired: no se cae, pasa = false, rc 124 y el motivo", cae is None and pv.get("pasa") is False
       and pv.get("rc_carga") == 124 and "TimeoutExpired" in (pv.get("error_carga") or ""), cae or pv)
    ok("G2 · prueba_previa comprueba con cada banco (2 bancos → 2 claves RT_B1@rvg_K) y que el bucle corre desde el congelado",
       sorted(k for k in pv.get("congelado_no_casa", {}) if k.startswith("RT_B1@")) == ["RT_B1@rvg_1", "RT_B1@rvg_2"]
       and "bucle_rt.py" in pv.get("congelado_no_casa", {}), pv.get("congelado_no_casa"))
ok("G3 · ESPERA_COLA = PAD_CERRADO + 30 = 150 s por defecto", BR.ESPERA_COLA == 150.0, BR.ESPERA_COLA)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
