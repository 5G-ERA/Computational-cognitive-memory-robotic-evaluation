#!/usr/bin/env python3
"""Batería de la RONDA 5 (26-nov-2026; runtime_humo/RONDA5.md) en el Mac, sin ROS, sin red y sin modelos. Todo inventado,
en temporales propios que se borran al acabar (salvo J, que lee los C2.5 de verdad del Mac sin cambiarlos).
  H · G-A: la política C2/C3 tiene que salir de una corrida REAL de corre_llm.py (corrida.json modo real + autorización,
      validacion.json, llamada_k.txt); seca, de prueba, sin autorización, con llamadas o sha que no casan → congela,
      politica_de_trabajo y carga se niegan; E1 con tanda_1/ y tanda_2/; los ficheros de la corrida entran en «ficheros».
  I · G-B: SINC=0 (o cualquier cosa ≠ 1) → no casa; corre_rt.sh lo comprueba antes de arrancar; la guarda cuenta un
      sinc_ok None de un episodio que debía sincronizar.
  K · G-C: cerrojo por máquina y por banco (un segundo bucle → no pasa), procesos vivos de los bancos (/proc inventado),
      barre_huerfanos no aparta nada de un banco con procesos vivos, guardados.txt sin duplicados.
  J · G-D: --c25-sha obligatorio y contra el joblib y su manifiesto; b849b6de… se niega siempre; el congelado apunta umbral
      y registros_entrenamiento; politica_de_trabajo y carga lo vuelven a mirar. Con los C2.5 de verdad del Mac: el v2
      (2a7d854c…, 0,72) pasa; el retirado del 25-nov se niega.
  L · analiza_runtime: sólo con el código, los guiones, HOLGURA_ZONA y MUNDO_B1 del congelado; --admite-sin-guarda sólo
      con un congelado de prueba y con rastro; duplicados una vez.
  M · carga.py: la marca sobre el fichero entero del rango; la ruta del congelado por argumento.
  python3 -B pruebas/prueba_ronda5.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
RONDA 6 (26-nov-2026): las líneas de órdenes de politica_de_trabajo.py y congela.py exigen ya el ACTA; esta batería prueba la
capa de las rondas 3–5 con pruebas/pt_sin_acta.py y pruebas/congela_sin_acta.py (sin acta; su congelado no lo acepta
ninguna puerta). analiza_runtime (L) corre con un acta de prueba (arbol_sintetico.acta) y episodios sellados; H19 ahora
espera que carga se NIEGUE sin acta. Lo del acta en sí, en prueba_ronda6.py.
"""
import hashlib, importlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import arbol_sintetico as AS   # noqa: E402
sys.path.insert(0, R)
ENV = {k: v for k, v in os.environ.items() if k not in ("RT_MEMO", "MUNDO_B1", "HOLGURA_ZONA", "RC_GUIONES", "SINC")}
RES = []
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))   # copia en el scratchpad: SESIONES_SUMMIT=…
V2 = os.path.join(SES, "sesion_2026-11-26_recogida_v2", "construccion", "c25", "congelado_E0", "c25_congelado.joblib")
VIEJO_DIR = os.path.join(SES, "sesion_2026-11-25_fases_4_a_13", "c25")


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:300] if det and not cond else ""), flush=True)


sha = AS.sha


def pt(td, nombre="RT_C2__X", banco="rvg_1", env=None):
    D = os.path.join(td, "rt_runtime")
    return subprocess.run([sys.executable, "-B", os.path.join(AQUI, "pt_sin_acta.py"), R, nombre, os.path.join(D, "congelado.json"),
                           os.path.join(td, banco), os.path.join(td, "rv_guiones")], capture_output=True, text=True, env=dict(ENV, **(env or {})))


def congela(td, extra, env=None):
    D = os.path.join(td, "rt_runtime"); s = os.path.join(D, "congelado.json")
    if os.path.exists(s):
        os.remove(s)
    return subprocess.run([sys.executable, "-B", os.path.join(AQUI, "congela_sin_acta.py"), R, "--salida", s, "--runtime-config", os.path.join(D, "cfg.json"),
                           "--rango", os.path.join(D, "rango.json"), "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"),
                           "--guiones", os.path.join(td, "rv_guiones"), "--politica", "B1"] + extra, capture_output=True, text=True,
                          env=dict(ENV, **(env or {})))


def c25_args(td):
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    return ["--politica", "C2.5=" + j, "--c25-sha", sha(j)]


def arbol_llm(td):
    D = AS.arbol(td); AS.escribe(os.path.join(td, "llm", "llm_comun.py"), "# llm_comun de prueba\n")
    return D, sha(os.path.join(td, "llm", "llm_comun.py"))


# ---------------------------------------------------------------------------------------------------------------- H · G-A
with tempfile.TemporaryDirectory(prefix="r5h_") as td:
    D, LL = arbol_llm(td)
    C = os.path.join(td, "corr"); pc2 = AS.politica(C)
    base = ["--politica", "C2=" + pc2, "--llm-comun-de-las-politicas", LL]
    for modo, txt in (("seco", "modo 'seco'"), ("prueba", "modo 'prueba'")):
        AS.corrida(C, llm=LL, modo=modo); o = congela(td, base)
        ok("H1 · corrida en modo %s (como las de corre_llm.py --modo %s) → congela se niega" % (modo, modo), o.returncode != 0 and txt in o.stderr, o.stderr)
    AS.corrida(C, llm=LL, modo="real", autorizacion=False); o = congela(td, base)
    ok("H2 · modo real sin «autorizacion» → se niega", o.returncode != 0 and "autorizacion" in o.stderr, o.stderr)
    AS.corrida(C, llm=LL); info = json.load(open(os.path.join(C, "corrida.json"))); info["respuestas_sinteticas"] = "x"
    json.dump(info, open(os.path.join(C, "corrida.json"), "w")); o = congela(td, base)
    ok("H3 · modo real con «respuestas_sinteticas» (sólo las pone el modo seco) → se niega", o.returncode != 0 and "respuestas_sinteticas" in o.stderr, o.stderr)
    AS.corrida(C, llm=LL); o = congela(td, base)
    M = json.load(open(os.path.join(D, "congelado.json"))) if o.returncode == 0 else {}
    fi = set(M.get("ficheros", {}))
    quiere = {"../corr/corrida.json", "../corr/validacion.json"} | {"../corr/llamada_%d.txt" % k for k in range(1, 6)}
    ok("H4 · corrida real que casa → escribe; corrida.json, validacion.json y los 5 llamada_k.txt en «ficheros»; «corridas» apuntado",
       o.returncode == 0 and quiere <= fi and M["corridas"]["C2"]["corridas"][0]["modo"] == "real" and M["llm_comun"]["sin_validacion"] is None,
       o.stdout + o.stderr)
    ok("H4b · politica_de_trabajo casa con ese congelado", pt(td).returncode == 0, pt(td).stdout)
    f2 = os.path.join(C, "llamada_2.txt"); orig = open(f2).read(); open(f2, "a").write("x")
    o2 = pt(td); open(f2, "w").write(orig)
    ok("H5 · llamada_2.txt cambiada tras congelar → no casa", o2.returncode == 3 and "llamada_2.txt" in o2.stdout, o2.stdout)
    AS.corrida(C, llm=LL, modo="seco")                                # un congelado HECHO A MANO con la corrida seca
    M["ficheros"]["../corr/corrida.json"] = sha(os.path.join(C, "corrida.json")); json.dump(M, open(os.path.join(D, "congelado.json"), "w"))
    o2 = pt(td); ok("H6 · congelado a mano con una corrida seca (sha coherentes) → politica_de_trabajo no casa", o2.returncode == 3 and "seco" in o2.stdout, o2.stdout)
    AS.corrida(C, llm=LL)
    M2 = dict(M, llm_comun=dict(M["llm_comun"], sin_validacion="motivo")); M2["ficheros"]["../corr/corrida.json"] = sha(os.path.join(C, "corrida.json"))
    json.dump(M2, open(os.path.join(D, "congelado.json"), "w"))
    o2 = pt(td); ok("H7 · congelado con llm_comun.sin_validacion no nulo → no casa", o2.returncode == 3 and "sin-validacion" in o2.stdout, o2.stdout)
    AS.corrida(C, llm=LL, validas=(1, 2, 3, 4)); o = congela(td, base)
    ok("H8 · llamadas_validas de la política (5) ≠ las válidas de validacion.json (4) → se niega", o.returncode != 0 and "llamadas_validas" in o.stderr, o.stderr)
    AS.corrida(C, llm=LL); v = json.load(open(os.path.join(C, "validacion.json"))); v["resultados"][2]["texto_sha256"] = "9" * 64
    json.dump(v, open(os.path.join(C, "validacion.json"), "w")); o = congela(td, base)
    ok("H9 · texto_sha256 de validacion.json ≠ sha de llamada_3.txt → se niega", o.returncode != 0 and "llamada_3.txt" in o.stderr, o.stderr)
    AS.corrida(C, llm=LL); os.remove(os.path.join(C, "llamada_4.txt")); o = congela(td, base)
    ok("H10 · falta llamada_4.txt (válida) → se niega", o.returncode != 0 and "llamada_4.txt" in o.stderr, o.stderr)
    AS.corrida(C, llm=LL); info = json.load(open(os.path.join(C, "corrida.json"))); info["nota"] = "corrida FALSA"
    json.dump(info, open(os.path.join(C, "corrida.json"), "w")); o = congela(td, base)
    ok("H11 · corrida.json con la palabra FALSA → se niega", o.returncode != 0 and "FALSO" in o.stderr, o.stderr)
    AS.corrida(C, llm=LL)
    o = subprocess.run([sys.executable, "-B", os.path.join(AQUI, "congela_sin_acta.py"), R, "--salida", os.path.join(D, "x.json"), "--runtime-config", "a",
                        "--rango", "b", "--banco", "c", "--guiones", "d", "--politica", "B1", "--sin-validacion", "motivo"],
                       capture_output=True, text=True, env=ENV)
    ok("H12 · --sin-validacion ya no existe (argparse rc 2)", o.returncode == 2 and "sin-validacion" in o.stderr, o.stderr)
    # E1: dos tandas al lado
    E = os.path.join(td, "corrE1"); pe = AS.politica(E, validas=(1, 2, 3, 4, 6, 7, 8, 9, 10), n=10, k=8)
    AS.corrida(os.path.join(E, "tanda_1"), llm=LL, validas=(1, 2, 3, 4)); AS.corrida(os.path.join(E, "tanda_2"), llm=LL)
    o = congela(td, ["--politica", "C2=" + pe, "--llm-comun-de-las-politicas", LL])
    M = json.load(open(os.path.join(D, "congelado.json"))) if o.returncode == 0 else {}
    ok("H13 · E1 (n = 10) con tanda_1/ (4 válidas) y tanda_2/ (5, que son 6…10) reales → escribe, con las dos corridas",
       o.returncode == 0 and len(M["corridas"]["C2"]["corridas"]) == 2 and "../corrE1/tanda_2/llamada_5.txt" in M["ficheros"], o.stdout + o.stderr)
    AS.corrida(os.path.join(E, "tanda_2"), llm=LL, modo="seco"); o = congela(td, ["--politica", "C2=" + pe, "--llm-comun-de-las-politicas", LL])
    ok("H14 · E1 con la tanda 2 seca → se niega", o.returncode != 0 and "seco" in o.stderr, o.stderr)
    shutil.rmtree(os.path.join(E, "tanda_2")); o = congela(td, ["--politica", "C2=" + pe, "--llm-comun-de-las-politicas", LL])
    ok("H15 · E1 sin tanda_2/ → se niega", o.returncode != 0 and "tanda_2" in o.stderr, o.stderr)
    AS.corrida(os.path.join(E, "tanda_2"), llm="7" * 64); o = congela(td, ["--politica", "C2=" + pe, "--llm-comun-de-las-politicas", LL])
    ok("H16 · E1 con las dos tandas validadas con llm_comun distintos → se niega", o.returncode != 0 and "distintos" in o.stderr, o.stderr)
# H17–H19 · carga con una C2 que carga de verdad (llm_comun.ConsensoC2 sobre 5 salidas inventadas, como en prueba_ronda4 E)
from rt import carga as CA, config as CF, politicas as PO, procedencia as PR   # noqa: E402
LC = PO.llm_comun()
cfg = CF.valores(json.load(open(os.path.join(R, "config_runtime_p99_D2A.json")))); rango = {"d": [0.5, 1.1], "l": [-0.16, 0.16], "th": [-16, 16]}
c2 = {"cross_when": {"box": {"est_d": [0.55, 0.80], "est_l": [-0.04, 0.04], "est_theta": [-4.0, 4.0]}}, "abort_when": {"const": False},
      "target_rules": [], "default_target": {"est_d": 0.65, "est_l": 0.0, "est_theta": 0.0},
      "relationships": [{"variables": ["est_l", "est_theta"], "description": "prueba de carga de la ronda 5"}],
      "evidence": [{"claim": "prueba de carga", "record_ids": []}], "limitations": ["prueba: no la dio ningún modelo"]}
J = LC.ConsensoC2({str(i): json.loads(json.dumps(c2)) for i in range(1, 6)}, dict(est_d=[0.46, 0.80], est_l=[-0.18, 0.18], est_theta=[-17.0, 17.0])).a_json()
HAY = sha(os.path.join(PO.LLM_DIR, "llm_comun.py"))


def carga_c2(modo, **kw):
    with tempfile.TemporaryDirectory(prefix="r5c_") as td:
        f = os.path.join(td, "politica_consenso_C2.json"); json.dump(J, open(f, "w"))
        if modo:
            AS.corrida(td, llm=HAY, modo=modo)
        try:
            P, us, inf = CA.carga("C2", [f], cfg, rango, congelado=os.path.join(td, "no_hay.json"), **kw); return "carga", inf
        except SystemExit as e:
            return "se niega", str(e)


r, inf = carga_c2("seco"); ok("H17 · carga: C2 con su corrida seca al lado → se niega (RONDA 6: ya sin acta; la seca, en H1 y prueba_ronda6)", r == "se niega", inf)
r, inf = carga_c2(None); ok("H18 · carga: C2 sin corrida al lado → se niega (RONDA 6: ya sin acta)", r == "se niega", inf)
r, inf = carga_c2("real"); ok("H19 · carga: C2 con corrida real que casa pero SIN ACTA → se niega (RONDA 6: estricto exige el acta)",
                              r == "se niega" and "--acta" in inf, inf)
r, inf = carga_c2("seco", estricto=False); ok("H20 · carga con estricto=False (sólo pruebas) → carga, y lo dice (corrida_exigida false)",
                                              r == "carga" and inf[0]["corrida_exigida"] is False and inf[0]["corrida"] is None, inf)
# ---------------------------------------------------------------------------------------------------------------- I · G-B
with tempfile.TemporaryDirectory(prefix="r5i_") as td:
    D = AS.arbol(td); AS.congelado(td, AS.todos(td))
    for v, rc in ((None, 0), ("1", 0), ("0", 3), ("", 3), ("no", 3)):
        o = pt(td, nombre="RT_C25__X", env={} if v is None else {"SINC": v})
        ok("I1 · SINC=%r → %s" % (v, "casa" if rc == 0 else "no casa (rc 3)"), o.returncode == rc and (rc == 0 or "SINC" in o.stdout), o.stdout)
t = open(os.path.join(R, "corre_rt.sh")).read()
ok("I2 · corre_rt.sh: SINC ≠ 1 → «CONGELADO NO CASA» antes de politica_de_trabajo y de arrancar el banco",
   t.count('[ "$SINC" = 1 ] || {') == 1 and t.index('[ "$SINC" = 1 ] || {') < t.index("politica_de_trabajo.py") < t.index("bash $B/banco.sh arranca")
   and "CONGELADO NO CASA: SINC=" in t)
with tempfile.TemporaryDirectory(prefix="r5i_") as tmp:                 # bash de verdad: el trozo de corre_rt.sh hasta el SINC
    sh = os.path.join(tmp, "s.sh")
    open(sh, "w").write('SINC=${SINC:-1}\n{\n[ "$SINC" = 1 ] || { echo "CONGELADO NO CASA: SINC=$SINC y el runtime sólo corre con SINC=1: no se corre"; exit 3; }\n'
                        'echo ARRANCARIA\n} > %s/arr.txt 2>&1\n' % tmp)
    o0 = subprocess.run(["bash", sh], env=dict(ENV, SINC="0"), capture_output=True, text=True); a0 = open(os.path.join(tmp, "arr.txt")).read()
    o1 = subprocess.run(["bash", sh], env=ENV, capture_output=True, text=True); a1 = open(os.path.join(tmp, "arr.txt")).read()
    ok("I3 · el trozo de corre_rt.sh con SINC=0 sale con 3 y «CONGELADO NO CASA» en el arranque; sin SINC sigue",
       o0.returncode == 3 and "CONGELADO NO CASA" in a0 and "ARRANCARIA" not in a0 and o1.returncode == 0 and "ARRANCARIA" in a1, (a0, a1))
sp = importlib.util.spec_from_file_location("bucle_rt", os.path.join(R, "bucle_rt.py")); BR = importlib.util.module_from_spec(sp); sp.loader.exec_module(BR)


def guarda_con(ss):
    class SaludDada:
        @staticmethod
        def salud(C, L, nombre):
            return [dict(ss[nombre], trial_id=nombre)]
    BR.salud_rt = SaludDada
    with tempfile.TemporaryDirectory(prefix="r5g_") as tmp:
        BR.raiz = lambda m: tmp
        b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.forz_lote = set(); b.forz_sen = set()
        asig = {}
        for i, n in enumerate(ss):
            C = os.path.join(tmp, "rvg_1", "rt", "corridas"); os.makedirs(C, exist_ok=True)
            open(os.path.join(C, n + ".jsonl"), "w").write("{}\n"); asig[n] = (1, "abierto")
        return b.guarda(asig, "L", 1)[0]


bien = dict(senal_sistema=None, hz_ctl=20.0, sinc_ok=True, sinc_debia=True, cruza=True, n_setting_pose=2, n_setting_pose_esperado=2, laser_v2_ok=True)
r = guarda_con({"RT_B1__%02d" % i: dict(bien) for i in range(10)})
ok("I4 · guarda con 10 episodios sincronizados → pasa, 0 sincronías fallidas", r["pasa"] and r["sinc_fallida"] == 0, r)
ss = {"RT_B1__%02d" % i: dict(bien) for i in range(10)}; ss["RT_B1__03"].update(sinc_ok=None)
r = guarda_con(ss); ok("I5 · un sinc_ok None en un episodio que debía sincronizar (SINC=0) → cuenta como fallida, la guarda no pasa",
                       r["sinc_fallida"] == 1 and not r["pasa"], r)
ss["RT_B1__03"].update(sinc_debia=False)
r = guarda_con(ss); ok("I6 · None en un episodio que no pasó por el supervisor (sinc_debia falso) → no cuenta", r["sinc_fallida"] == 0 and r["pasa"], r)
# ---------------------------------------------------------------------------------------------------------------- K · G-C
with tempfile.TemporaryDirectory(prefix="r5k_") as tmp:
    BR.raiz = lambda m: tmp
    for k in range(1, 5):
        os.makedirs(os.path.join(tmp, "rvg_%d" % k), exist_ok=True)

    def nuevo(bancos=4, et="R5K"):
        b = BR.Bucle.__new__(BR.Bucle); b.m = "gpuedge"; b.a = types.SimpleNamespace(etiqueta=et, bancos=bancos)
        b.G = os.path.join(tmp, "rv_guiones"); logs = []; b.log = lambda **kw: logs.append(kw); b.logs = logs
        return b
    # el primer bucle, en OTRO proceso (como de verdad): toma los cerrojos y espera
    hijo = subprocess.Popen([sys.executable, "-B", "-c", (
        "import importlib.util,sys,time,types;sp=importlib.util.spec_from_file_location('b',%r);B=importlib.util.module_from_spec(sp);"
        "sp.loader.exec_module(B);B.raiz=lambda m:%r;b=B.Bucle.__new__(B.Bucle);b.m='gpuedge';"
        "b.a=types.SimpleNamespace(etiqueta='PRIMERO',bancos=4);r=b.toma_cerrojos();print(r['pasa'],flush=True);time.sleep(30)")
        % (os.path.join(R, "bucle_rt.py"), tmp)], stdout=subprocess.PIPE, text=True)
    primero = hijo.stdout.readline().strip()
    b2 = nuevo(); r2 = b2.toma_cerrojos()
    ok("K1 · un segundo bucle con el primero vivo → el cerrojo de la máquina está tomado (pasa false, dice quién)",
       primero == "True" and r2["pasa"] is False and r2["ocupado"].endswith("bucle_gpuedge.lock") and "PRIMERO" in r2["quien"], (primero, r2))
    hijo.kill(); hijo.wait()
    b3 = nuevo(); r3 = b3.toma_cerrojos()
    ok("K2 · muerto el primero (incluso con SIGKILL), el cerrojo se suelta solo y el siguiente lo toma", r3["pasa"] is True and len(r3["tomados"]) == 5, r3)
    b4 = nuevo(bancos=2); r4 = b4.toma_cerrojos()
    ok("K3 · otro bucle en el mismo proceso, con el anterior vivo → no pasa", r4["pasa"] is False, r4)
    for f in b3._cerrojos:
        f.close()
    # /proc inventado: un ensayo vivo de rvg_2, una cola huérfana de rvg_3, los map_server y algo de otro banco
    P = os.path.join(tmp, "proc"); BR.PROC = P
    for pid, env, cmd in ((101, b"BANCO_ID=rvg_2\0X=1\0", b"python3\0sim2d.py\0"), (102, b"X=1\0", b"bash\0/h/prep/rvg_3/cola_rt.sh\0J.txt\0"),
                          (943642, b"BANCO_ID=rvg_1\0", b"map_server\0"), (103, b"BANCO_ID=rvg_10\0", b"x\0"), (104, b"\0", b"bash\0/h/rvg_30/cola_rt.sh\0")):
        os.makedirs(os.path.join(P, str(pid))); open(os.path.join(P, str(pid), "environ"), "wb").write(env)
        open(os.path.join(P, str(pid), "cmdline"), "wb").write(cmd)
    os.makedirs(os.path.join(P, "self"))
    v = nuevo().vivos_de_bancos(range(1, 5))
    ok("K4 · procesos vivos: el ensayo de rvg_2 (BANCO_ID) y la cola huérfana de rvg_3 (línea de órdenes); no los map_server, ni rvg_10, ni rvg_30",
       sorted((x["pid"], tuple(x["bancos"])) for x in v) == [(101, ("rvg_2",)), (102, ("rvg_3",))], v)
    BR.PROC = os.path.join(tmp, "no_existe")
    ok("K5 · sin /proc no se puede mirar → cuenta como vivo (falla cerrado)", len(nuevo().vivos_de_bancos([1])) == 1)
    BR.PROC = P
    for k in (1, 2):
        C = os.path.join(tmp, "rvg_%d" % k, "rt", "corridas"); os.makedirs(C, exist_ok=True); open(os.path.join(C, "RT_B1__H%d.jsonl" % k), "w").write("{}\n")
    b = nuevo(); b.barre_huerfanos(); hu = [l for l in b.logs if l.get("evento") == "huerfanos"][0]
    ok("K6 · barre_huerfanos: el banco 2 tiene procesos vivos → NO se le aparta nada; el 1 sí",
       hu["apartados"].get("2") == "NO SE BARRE: procesos vivos del banco" and hu["apartados"].get("1/abierto") == ["RT_B1__H1"]
       and os.path.exists(os.path.join(tmp, "rvg_2", "rt", "corridas", "RT_B1__H2.jsonl"))
       and not os.path.exists(os.path.join(tmp, "rvg_1", "rt", "corridas", "RT_B1__H1.jsonl")), hu)
    # guardados.txt sin duplicados
    b = nuevo(); b.curso = None; fin = {"RT_B1__G%d" % i: (1, "abierto") for i in range(3)}
    b.marca_guardados("L", fin); b.marca_guardados("L", fin)
    g = [l for l in open(os.path.join(tmp, "rvg_1", "rt", "guardados.txt")) if l.strip()]
    ok("K7 · el mismo lote guardado dos veces → guardados.txt con 3 líneas, no 6 (ya_estaban = 3 la 2.ª vez)",
       len(g) == 3 and b.logs[-1]["ya_estaban"] == 3, (g, b.logs[-1]))
t = open(os.path.join(R, "bucle_rt.py")).read()
i_ce, i_vv, i_pv, i_try = t.index("ce = b.toma_cerrojos()"), t.index("vv = b.vivos_de_bancos("), t.index("pv = b.prueba_previa()"), t.index("    try:\n        signal.signal(signal.SIGINT")
ok("K8 · main: cerrojo y procesos vivos ANTES de la prueba previa y FUERA del try/finally (un PARA ahí no corre limpia ni barre)",
   i_ce < i_vv < i_pv < t.index("b.barre_huerfanos()") < i_try and t.count("sys.exit(7)") == 6)   # RONDA 21: +1 (D3′: un contenedor que no arranca)   # RONDA 6: +2 (antes de cada lote, cola que no arranca); RONDA 19: +1 (D3, corre: un ensayo sin banco único)
# ---------------------------------------------------------------------------------------------------------------- J · G-D
with tempfile.TemporaryDirectory(prefix="r5j_") as td:
    D = AS.arbol(td); j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    o = congela(td, ["--politica", "C2.5=" + j]); ok("J1 · C2.5 sin --c25-sha → se niega", o.returncode != 0 and "--c25-sha" in o.stderr, o.stderr)
    o = congela(td, ["--politica", "C2.5=" + j, "--c25-sha", sha(j)[:16]]); ok("J2 · --c25-sha corto (16) → se niega: hacen falta los 64", o.returncode != 0 and "64" in o.stderr, o.stderr)
    o = congela(td, ["--politica", "C2.5=" + j, "--c25-sha", "1" * 64]); ok("J3 · --c25-sha que no es el del joblib → se niega", o.returncode != 0 and "--c25-sha" in o.stderr, o.stderr)
    o = congela(td, ["--politica", "C2.5=" + j, "--c25-sha", "b849b6de0cf25be5a6daf73240235ef59effd0cb96e195b451ee4bbcdfce6703"])
    ok("J4 · --c25-sha b849b6de… (el del 25-nov) → se niega por su nombre", o.returncode != 0 and "recogida v1" in o.stderr, o.stderr)
    AS.c25(td, sha_manifiesto="2" * 64); o = congela(td, c25_args(td))
    ok("J5 · C25_CONGELADO.json con otro congelado.sha256 → se niega", o.returncode != 0 and "congelado.sha256" in o.stderr, o.stderr)
    AS.c25(td); os.remove(os.path.join(td, "c25", "congelado_E0", "C25_CONGELADO.json")); o = congela(td, c25_args(td))
    ok("J6 · sin C25_CONGELADO.json → se niega", o.returncode != 0 and "C25_CONGELADO.json" in o.stderr, o.stderr)
    AS.c25(td); o = congela(td, c25_args(td))
    M = json.load(open(os.path.join(D, "congelado.json"))) if o.returncode == 0 else {}
    ok("J7 · bien → escribe; imprime y apunta sha, umbral 0,72 y registros_entrenamiento (n 318); el manifiesto en «ficheros»",
       o.returncode == 0 and M["c25"]["umbral"] == 0.72 and M["c25"]["registros_entrenamiento"]["n"] == 318
       and "../c25/congelado_E0/C25_CONGELADO.json" in M["ficheros"] and "umbral 0.72" in o.stdout, o.stdout + o.stderr)
    ok("J8 · politica_de_trabajo casa", pt(td, nombre="RT_C25__X").returncode == 0)
    M2 = dict(M, c25=dict(M["c25"], umbral=0.85)); json.dump(M2, open(os.path.join(D, "congelado.json"), "w"))
    o = pt(td, nombre="RT_C25__X"); ok("J9 · congelado que dice otro umbral (0,85) → no casa", o.returncode == 3 and "umbral" in o.stdout, o.stdout)
    M2 = dict(M); M2.pop("c25"); json.dump(M2, open(os.path.join(D, "congelado.json"), "w"))
    o = pt(td, nombre="RT_C25__X"); ok("J10 · congelado sin «c25» (de antes de la ronda 5) → no casa", o.returncode == 3 and "c25-sha" in o.stdout, o.stdout)
    viejo = dict(PR.C25_RETIRADOS); PR.C25_RETIRADOS[sha(j)] = "retirado de prueba"
    try:
        PR.c25(j); r = "pasa"
    except PR.Rechazo as e:
        r = str(e)
    try:
        CA.carga("C2.5", [j], cfg, rango, estricto=False); r2 = "carga"
    except SystemExit as e:
        r2 = str(e)
    PR.C25_RETIRADOS.clear(); PR.C25_RETIRADOS.update(viejo)
    ok("J11 · un joblib cuyo sha está en C25_RETIRADOS → procedencia.c25 y carga (también con estricto=False) se niegan",
       "retirado de prueba" in r and "retirado de prueba" in r2, (r, r2))
p = PR.c25(V2) if os.path.isfile(V2) else None
ok("J12 · el C2.5 v2 de verdad (recogida v2, congelado_E0) pasa: sha 2a7d854c…f5fd, umbral 0,72",
   p and p["sha256"] == "2a7d854c970f293d284064cecdca606118cb6202efa2a7cac289cde8b289f5fd" and p["umbral"] == 0.72, p)
viejos = [os.path.join(VIEJO_DIR, d, "c25_congelado.joblib") for d in sorted(os.listdir(VIEJO_DIR)) if d.endswith("congelado_real")]
try:
    PR.c25(viejos[0]); r = "pasa"
except (PR.Rechazo, IndexError) as e:
    r = repr(e)
ok("J13 · el C2.5 del 25-nov de verdad (c25/…congelado_real, b849b6de…) se niega por su nombre", "recogida v1" in r, (viejos, r))
# ---------------------------------------------------------------------------------------------------------------- L · analiza_runtime
# RONDA 7: analiza_runtime ya no recibe BANCO:TRABAJO; el conjunto sale del acta (muestra.conjunto). Mismas comprobaciones de
# la ronda 5 (código, guiones, HOLGURA_ZONA y MUNDO_B1 del congelado; guardados; --admite-sin-guarda) con la línea nueva.
with tempfile.TemporaryDirectory(prefix="r5l_") as td:
    D = AS.mundo_analiza(td, R, nota="FALSO · congelado de prueba de la ronda 5")
    E = [AS.entrada(n, linea=i + 1) for i, n in enumerate(("RT_B1__A", "RT_B1__B"))]
    ACTA = AS.acta(td, conjunto=E)                                     # RONDA 6: analiza_runtime exige el acta
    Bk = os.path.join(td, "rvg_1", "rt")
    for e in E:
        AS.episodio(Bk, e["trabajo"], e["trial_id_lista"]); AS.sella(Bk, e["trabajo"], os.path.join(D, "congelado.json"), ACTA[1], e)
    open(os.path.join(Bk, "guardados.txt"), "w").write("RT_B1__A L\nRT_B1__A L\n")
    AUS = os.path.join(td, "ausencias.txt"); open(AUS, "w").write("RT_B1__B no pasó la guarda (prueba)\n")

    def ar(args, env=None, cong=os.path.join(D, "congelado.json"), acta=None):
        out = os.path.join(td, "salida.jsonl"); acta = acta or ACTA
        for x in (out, out + ".procedencia.json"):
            if os.path.exists(x):
                os.remove(x)
        o = subprocess.run([sys.executable, "-B", os.path.join(R, "analiza_runtime.py"), out] + args + ([] if cong is None else ["--congelado=" + cong])
                           + ["--acta=" + acta[0], "--acta-sha=" + acta[1]] + (["--es-prueba"] if acta is ACTA else [])
                           + (["--registro-bucle=" + AS.registro_bucle(td, acta[1])] if any(str(x).startswith("--ausencias=") for x in args) else []),   # RONDA 8
                           capture_output=True, text=True, env=dict(ENV, **(env or {})))
        pr = json.load(open(out + ".procedencia.json")) if os.path.exists(out + ".procedencia.json") else None
        fl = [json.loads(l) for l in open(out)] if os.path.exists(out) else None
        return o, pr, fl
    o, pr, fl = ar(["--ausencias=" + AUS])
    ok("L1 · con el congelado: analiza_v3 sale de los guiones congelados, HOLGURA_ZONA y MUNDO_B1 del congelado; procedencia escrita",
       o.returncode == 0 and pr and pr["importados"]["analiza_v3"]["fichero"] == os.path.realpath(os.path.join(td, "rv_guiones", "analiza_v3.py"))
       and pr["ZONA_de_analiza_v3"] == "cruce" and pr["MUNDO_B1"] == os.path.join(td, "rvg_1", "mapa_fino", "mapa_25mm_vano.yaml"), o.stderr + str(pr))
    ok("L2 · guardados.txt con RT_B1__A dos veces → queda apuntado, y cuenta una vez", fl is not None and len(fl) == 1 and pr["duplicados_en_guardados"], (fl, o.stderr))
    o, _, _ = ar([Bk + ":RT_B1__A", "--ausencias=" + AUS])
    ok("L3 · RONDA 7: BANCO:TRABAJO en la línea de órdenes → se niega (el conjunto sale del acta)", o.returncode != 0 and "RONDA 7" in o.stderr, o.stderr)
    o, _, _ = ar(["--ausencias=" + AUS], cong=None); ok("L4 · sin --congelado → se niega", o.returncode != 0 and "--congelado" in o.stderr, o.stderr)
    for k, v in (("HOLGURA_ZONA", "todo"), ("MUNDO_B1", os.path.join(td, "rvg_2", "mapa_fino", "mapa_25mm_vano.yaml")),
                 ("RC_GUIONES", os.path.join(td, "rvg_1"))):
        o, _, _ = ar(["--ausencias=" + AUS], env={k: v})
        ok("L5 · %s distinto del congelado en el entorno → no etiqueta" % k, o.returncode != 0 and k in o.stderr, o.stderr)
    o, _, _ = ar(["--ausencias=" + AUS], env={"MUNDO_B1": os.path.join(td, "rvg_1", "mapa_fino", "mapa_25mm_vano.yaml")})
    ok("L6 · MUNDO_B1 = el congelado → etiqueta", o.returncode == 0, o.stderr)
    p = os.path.join(td, "rv_guiones", "huella_b1.py"); orig = open(p).read(); open(p, "a").write("# cambio\n")
    o, _, _ = ar(["--ausencias=" + AUS]); open(p, "w").write(orig)
    ok("L7 · huella_b1.py cambiado tras congelar → no etiqueta", o.returncode != 0 and "huella_b1.py" in o.stderr, o.stderr)
    o, pr, fl = ar([]); ok("L8 · un trabajo del conjunto fuera de guardados.txt y sin motivo → se niega", o.returncode != 0 and "motivo" in o.stderr, o.stderr)
    o, pr, fl = ar(["--admite-sin-guarda"])
    ok("L9 · --admite-sin-guarda con un acta de PRUEBA → entra, con «sin_guarda»: true en la fila y en la procedencia, y aviso",
       o.returncode == 0 and [f for f in fl if f.get("sin_guarda")] and pr["sin_guarda"] == ["RT_B1__B"] and "SIN guarda" in o.stderr, (o.stderr, fl, pr))
    ACTA2 = AS.acta(td, tipo="evaluacion", conjunto=E)                 # RONDA 6: ahora lo decide el TIPO del acta
    o, pr, fl = ar(["--admite-sin-guarda"], acta=ACTA2)
    ok("L10 · --admite-sin-guarda con un acta que no es de prueba → se niega (RONDA 8: o el acta de evaluación a mano no es la del diseño)", o.returncode != 0 and ("PRUEBA" in o.stderr or "exige el diseño" in o.stderr), o.stderr)
# ---------------------------------------------------------------------------------------------------------------- M · carga.py
with tempfile.TemporaryDirectory(prefix="r5m_") as td:
    f = os.path.join(td, "rango.json"); json.dump({"rango": rango, "falsa": True}, open(f, "w"))
    try:
        CA.carga("B1", [], cfg, rango, rango_ruta=f); r = "carga"
    except SystemExit as e:
        r = str(e)
    ok("M1 · un rango con «falsa» de primer nivel (fuera de rango[\"rango\"]) → carga se niega mirando el fichero entero", "fichero del rango" in r, r)
    f = os.path.join(td, "rango_ok.json"); json.dump({"rango": rango}, open(f, "w"))
    try:
        CA.carga("B1", [], cfg, rango, rango_ruta=f, estricto=False); r = "carga"   # RONDA 6: con estricto exigiría el acta
    except SystemExit as e:
        r = str(e)
    ok("M2 · un rango limpio → carga", r == "carga", r)
    cg = os.path.join(td, "congelado.json"); json.dump({"llm_comun": {"sha256_politicas": "8" * 64}}, open(cg, "w"))
    fj = os.path.join(td, "politica_consenso_C2.json"); json.dump(J, open(fj, "w"))
    try:
        CA.carga("C2", [fj], cfg, rango, congelado=cg, estricto=False); r = "carga"
    except SystemExit as e:
        r = str(e)
    ok("M3 · carga(congelado=RUTA) compara con ESE congelado (otro sha de llm_comun → se niega)", "≠ el del congelado" in r, r)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
