#!/usr/bin/env python3
"""Batería de la RONDA 10 (27-nov-2026; runtime_humo/RONDA10.md) en el Mac, sin ROS, sin red y sin modelos. Todo inventado, en
temporales propios que se borran al acabar, salvo lo que sólo se COPIA o se LEE para declararlo fallida y ver que PARA: el
ESCALERA_C3.json de la corrida REAL de C3, los ESCALERA de las tres pruebas en seco de c2c3_local (sólo ESCALERA_*.json) y los
ESCALERA de la batería de la escalera (escalera/prueba_sintetica). La D4 es FALSA (…SINTETICA….tar, hecha aquí).
  G1 · lector_d4.py congela / abre / es_salida_autorizada exigen el acta (rt/acta.lee + comprueba_manifiesto_d4) y una fallida
       sólo PROBADA (el sha de FALLIDAS_REVISADAS, prueba_sintetica false); nada de declarar fallida por ruta. La vía buena
       abre (con un analizador sintético) y su vista es una salida autorizada; los ESCALERA de las pruebas en seco, de la batería
       de la escalera y uno inventado PARAN.
  M1 · Holm con m explícito: las dos columnas (m del diseño = 6, m efectivo) y «DECISIÓN PENDIENTE» cuando no coinciden.
  M2 · analiza_runtime e informe comprueban la lista blanca ENTERA del acta (politica_de_trabajo.py incluido) antes de importar rt/.
  M3 · el reparto de motivos de invalidez de la C3 fallida, por recuento de códigos (cruzado con el ESCALERA).
  M4 · el sha de rt/acta.py, informe_fase8.py y d4/lector_d4.py frente a los revisados en la ronda 9 (resumen e informe).
  m1 · el informe con python -I (si no, PARA) y su intérprete en el JSON.   m2 · en modo prueba, un tar con el sha de la D4 de verdad, no.
  python3 -B pruebas/prueba_ronda10.py [RUNTIME]     (con un python que tenga numpy, p. ej. c25/.venv)
"""
import glob, hashlib, importlib.util, json, os, shutil, subprocess, sys, tempfile, types

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
from rt import acta as AC, metricas as ME   # noqa: E402
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
RV2 = os.path.join(SES, "sesion_2026-11-26_recogida_v2")
ESC_REAL = os.path.join(RV2, "c2c3_local", "real", "C3", "escalera_C3_E1", "ESCALERA_C3.json")
D4C = os.path.normpath(os.path.join(R, "..", "d4"))
ORIG = os.path.join(SES, "sesion_2026-11-25_fases_4_a_13")                 # el árbol del Mac (sólo para las copias .antes)
CFG_REAL = os.path.join(R, "config_runtime_p99_D2A.json")
ENV = {k: v for k, v in os.environ.items() if k not in AC.DE_EXPERIMENTO + AC.SIN_PONER_EXPERIMENTO}
RESERVA = ("reserva", "held", "h_val", "h_conf", "sellad", "conf-sim", "f18_casos", "f22_confirmacion", "bloqueb", "sin_abrir",
           "etiquetas", "historia", "referencia", "ids_privados", "solo_auditoria")
RES = []
sha = AS.sha


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:400] if det and not cond else ""), flush=True)


def sin_reserva(rutas):
    return sorted(r for r in rutas if not any(x in r.lower() for x in RESERVA))


def copia_escalera(td, nombre="ESCALERA_C3.json", cambia=None, origen=ESC_REAL):
    d = os.path.join(td, "fallidas"); os.makedirs(d, exist_ok=True); f = os.path.join(d, nombre)
    if cambia is None:
        shutil.copyfile(origen, f)
    else:
        J = json.load(open(origen)); json.dump(cambia(J), open(f, "w"), indent=1, ensure_ascii=False)
    return f


if not os.path.isfile(ESC_REAL) or sha(ESC_REAL) != AC.FALLIDAS_REVISADAS["C3"]["sha256"]:
    print("NO PASA  el ESCALERA_C3.json de la corrida real no está o no es el revisado: %s" % ESC_REAL); sys.exit(1)
# los ESCALERA que tienen que PARAR: los de las pruebas en seco (sólo ESCALERA_*.json de c2c3_local) y los de la batería de la escalera
SECO = sin_reserva(glob.glob(os.path.join(RV2, "c2c3_local", "prueba_seco_2026112*", "real", "C?", "escalera_C?*", "ESCALERA_C?.json")))
BAT_ESC = sin_reserva(glob.glob(os.path.join(ORIG, "escalera", "prueba_sintetica", "*", "*", "ESCALERA_*.json")))
OK_C2 = os.path.join(RV2, "c2c3_local", "real", "C2", "escalera_C2", "ESCALERA_C2.json")


def arbol10(td):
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
    for x in ("_hilos.py", "c25_comun.py", "c25_modelo.py", "candidatos.py", "rec_c25.py", "evalua_c25.py"):   # RONDA 11 (G1): el código
        shutil.copy(os.path.join(ORIG, "c25", x), os.path.join(td, "c25", x))              # del §13.1, que el manifiesto congela
    shutil.copy(os.path.join(ORIG, "comun", "categorias.py"), os.path.join(td, "comun", "categorias.py"))
    os.makedirs(os.path.join(td, "d4")); os.makedirs(os.path.join(td, "actas"), exist_ok=True)
    for x in ("lector_d4.py", "config_d4.json", "empaqueta_d4.py", "evalua_131.py"):   # RONDA 11: y el conductor del §13.1 (receta)
        shutil.copy(os.path.join(D4C, x), os.path.join(td, "d4", x))
    return D, G


def escribe_acta(td, salida, politicas=("B1", "C2.5"), extra=(), tipo="prueba", cfg=None):
    D = os.path.join(td, "rt_runtime"); j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    salida = os.path.join(td, "actas", salida)
    a = ["--salida", salida, "--tipo", tipo, "--nota", "acta de la batería de la ronda 10", "--rt", D,
         "--runtime-config", cfg or os.path.join(D, "cfg.json"), "--rango", os.path.join(D, "rango.json"), "--rango-origen", "batería",
         "--banco", os.path.join(td, "rvg_1"), "--banco", os.path.join(td, "rvg_2"), "--guiones", os.path.join(td, "rv_guiones"),
         "--holgura-zona", "cruce", "--py-rt", sys.executable, "--rt-memo", os.path.join(D, "a.json")]
    for p in politicas:
        a += ["--politica", "C2.5=" + j, "--c25-sha", sha(j)] if p == "C2.5" else ["--politica", p]
    if tipo == "prueba":
        a.append("--es-prueba")
    o = subprocess.run([sys.executable, "-B", os.path.join(R, "escribe_acta.py")] + a + list(extra), capture_output=True, text=True, env=ENV)
    return o, salida, (sha(salida) if os.path.exists(salida) else None)


def lector(d4dir, orden, args, prueba=True):
    return subprocess.run([sys.executable, "-B", os.path.join(d4dir, "lector_d4.py"), orden] + list(args) + (["--prueba"] if prueba else []),
                          capture_output=True, text=True, env=ENV)


def sorteo(k, maq="gpuedge"):
    return dict(trial_id="D4F_S%d" % k, particion="D4", maquina=maq, d=0.70 + 0.01 * k, l=0.0, th=0.0, semilla_sim=k, latencia_s=0.0,
                k_v=1.0, k_w=1.0, retardo_s=0.0, celda=k, subconjunto="FALSO")


def d4_con_registros(base, d4dir, n=3, nombre="D4_R10_SINTETICA"):
    """Una D4 FALSA con la forma de la de verdad (sorteos en corridas/) y, aparte, los registros con la forma de analiza_rc que
    lee el analizador SINTÉTICO del lector (registros_completos.jsonl): para que «abre» de prueba llegue hasta la vista."""
    LD = DF._mod(d4dir, "lector_d4"); EM = DF._mod(d4dir, "empaqueta_d4")
    C = os.path.join(base, nombre); regs = []
    for k in range(1, n + 1):
        s = sorteo(k); c = os.path.join(C, "gpuedge", "rvg_%d" % (1 + k % 2), "corridas"); os.makedirs(c, exist_ok=True)
        open(os.path.join(c, s["trial_id"] + ".jsonl"), "a").write(json.dumps(dict(trial_id=s["trial_id"], sorteo=s, estado="FALSO")) + "\n")
        regs.append(dict(trial_id=s["trial_id"], particion="D4", celda=k, subconjunto="FALSO", maquina="gpuedge", excluido=False,
                         success_label=1, nota="FALSO"))
    open(os.path.join(C, "gpuedge", "registros_completos.jsonl"), "w").write("".join(json.dumps(r) + "\n" for r in regs))
    s_arbol, txt = LD.sha_carpeta(C)[:2]
    open(C + ".sha256-manifiesto", "w").write(txt)
    r = EM.empaqueta(C, n)
    return C + ".tar", r["sha256_tar"], s_arbol, n


AYUDA = r'''
import hashlib, json, sys, types, importlib.util
d4dir, ops = sys.argv[1], json.loads(open(sys.argv[2]).read())
sp = importlib.util.spec_from_file_location("lector_d4", d4dir + "/lector_d4.py"); LD = importlib.util.module_from_spec(sp); sp.loader.exec_module(LD)
# SÓLO la batería: la vista de D4 con un módulo inventado (la vista_politica de la recogida no está en el temporal)
LD._modulo = lambda n: types.SimpleNamespace(fila=lambda r, sal: dict(id=hashlib.sha256((sal + r["trial_id"]).encode()).hexdigest()[:16], FALSO=1))
out = []
for op, kw in ops:
    try:
        if op == "abre":
            r = LD.abre(**kw); out.append(dict(ok=True, n=r["n"], filas=r["filas"]))
        elif op == "es_salida":
            out.append(dict(ok=LD.es_salida_autorizada(kw)))
        elif op == "con_acta":
            LD.comprueba_con_acta(**kw); out.append(dict(ok=True))
        elif op == "plano":
            LD.comprueba_congelado(kw); out.append(dict(ok=True))
        elif op == "escribe":
            out.append(dict(ok=True, sha=LD.escribe_congelado(**kw)))
    except Exception as e:
        out.append(dict(ok=False, error="%s: %s" % (type(e).__name__, e)))
print(json.dumps(out, ensure_ascii=False))
'''


def ayuda(td, d4dir, ops):
    h = os.path.join(td, "ayuda_r10.py"); open(h, "w").write(AYUDA)
    f = os.path.join(td, "ops_r10.json"); json.dump(ops, open(f, "w"))
    o = subprocess.run([sys.executable, "-B", h, d4dir, f], capture_output=True, text=True, env=ENV)
    try:
        return json.loads(o.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return [dict(ok=False, error="la ayuda no contestó: " + o.stderr[-300:])] * len(ops)


# ================================================================================================================ G1 · el lector
with tempfile.TemporaryDirectory(prefix="r10g_") as td:
    D, G = arbol10(td); buena = copia_escalera(td); d4d = os.path.join(td, "d4")
    tar, st, anc, n = d4_con_registros(td, d4d)
    reg = os.path.join(td, "registro_prueba_d4.jsonl")
    base = ["--d4-generado", "--d4-tar-sha", st, "--d4-ancla", anc, "--d4-tar-prueba", tar, "--d4-registro-prueba", reg, "--d4-ensayos", str(n)]
    o, acta, s = escribe_acta(td, "g_ok.json", extra=base + ["--fallida", "C3=" + buena])
    ok("G.prep · acta de prueba B1 + C2.5 + C3 fallida (copia del ESCALERA real) y D4 FALSA de %d ensayos" % n, s, o.stderr[-300:])
    ok("M4.2 · el resumen del acta imprime el sha completo de rt/acta.py, informe_fase8.py y d4/lector_d4.py frente a los revisados",
       "código clave" in o.stdout and "rt/acta.py" in o.stdout and "d4/lector_d4.py" in o.stdout and sha(os.path.join(d4d, "lector_d4.py")) in o.stdout
       # RONDA 18 (m3 de la revisión 17): frente al revisados.json QUE FIJA EL ACTA (el de escribe_acta, R; el de su ronda), no el de la ronda 9 a fuego
       and sum(o.stdout.count(x + " el revisado en la ronda %s" % json.load(open(os.path.join(R, "revisados.json"))).get("ronda")) for x in "=≠") == len(AC.REVISADOS_CLAVES),
       o.stdout[-600:])   # RONDA 19 (m3): cuatro
    ok("M3.2 · … y el reparto de motivos de invalidez de la C3 fallida (3 EXPANSION_NO_SOPORTADA, 1 ESQUEMA)",
       "no válidas: 4 de 10 (3 EXPANSION_NO_SOPORTADA, 1 ESQUEMA" in o.stdout and "casan con el ESCALERA" in o.stdout, o.stdout[-600:])
    o2, actb, sb = escribe_acta(td, "g_b.json", extra=base + ["--fallida", "C3=" + buena], politicas=("B1",))
    # C2 «construida» a mano (como la ronda 9 en X3): el manifiesto del lector trae las cuatro, y escribe_acta exigiría una corrida
    c2 = os.path.join(td, "c2_politica.json"); open(c2, "w").write('{"FALSO": "C2 de la batería 10"}\n')
    Aj = json.load(open(acta)); Aj["politicas"]["C2"] = [os.path.relpath(c2, os.path.dirname(acta))]
    Aj["ficheros"][os.path.relpath(c2, os.path.dirname(acta))] = sha(c2); Aj["muestra"]["d4"]["politicas"] = ["B1", "C2", "C2.5"]
    json.dump(Aj, open(acta, "w"), indent=1, ensure_ascii=False); open(acta, "a").write("\n"); s = sha(acta)
    cj = AS.congelado_de_acta(acta, s)
    A = AC.lee(acta, s); j = AC.ab(A, A["politicas"]["C2.5"][0]); a1 = os.path.join(G, "params", "A1.yaml")
    rtf, evf = os.path.join(D, "cfg.json"), os.path.join(D, "rt", "metricas.py")
    comun = ["--autoriza", "PRUEBA de la batería 10 (no es Adrián)", "--d4", tar, "--sha-d4", st, "--b1", a1, "--runtime", rtf, "--evaluacion", evf,
             "--c2", c2]
    man = os.path.join(td, "EVAL_r10.json")
    r = lector(d4d, "congela", ["--salida", man] + comun + ["--c25", j], prueba=True)
    ok("G.0 · congela SIN --acta → no (argparse)", r.returncode != 0 and "--acta" in r.stderr and not os.path.exists(man), r.stderr[-200:])
    r = lector(d4d, "congela", ["--salida", man, "--acta", acta, "--acta-sha", s] + comun + ["--c25", j], prueba=False)
    ok("G.1 · congela con un acta de PRUEBA sin --prueba → no", r.returncode != 0 and "prueba" in r.stderr and not os.path.exists(man), r.stderr[-200:])
    r = lector(d4d, "congela", ["--salida", man, "--acta", acta, "--acta-sha", s] + comun + ["--c25", j])
    Mm = json.load(open(man)) if r.returncode == 0 else {}
    ok("G.2 · congela con el acta: la fallida (C3) la toma DEL ACTA; el manifiesto congela el acta y el congelado y los apunta",
       r.returncode == 0 and Mm["condiciones"]["C3"]["estado"] == "fallida" and Mm["condiciones"]["C3"]["escalera"]["sha256"] == AC.FALLIDAS_REVISADAS["C3"]["sha256"]
       and Mm["acta"]["sha256"] == s and Mm["congelado_runtime"]["sha256"] == sha(cj), r.stderr[-300:])
    m2_ = os.path.join(td, "EVAL_r10_b.json")
    r = lector(d4d, "congela", ["--salida", m2_, "--acta", acta, "--acta-sha", s] + comun + ["--c25", j, "--c3-fallida", buena])
    ok("G.3 · … con --c3-fallida = una copia byte a byte del ESCALERA del acta (mismo sha) → vale", r.returncode == 0, r.stderr[-200:])
    r = lector(d4d, "congela", ["--salida", man, "--acta", acta, "--acta-sha", s] + comun + ["--c25", j])
    ok("G.4 · congela no pisa un manifiesto que ya existe", r.returncode != 0 and "no se pisa" in r.stderr, r.stderr[-200:])
    inv = copia_escalera(td, "inventado.json", lambda J: dict(J, motivo="inventado: dice FALLIDA y prueba_sintetica false"))
    casos = [("inventado", inv)] + [("seco " + os.path.relpath(x, RV2), x) for x in SECO] + [("batería " + os.path.relpath(x, ORIG), x) for x in BAT_ESC] \
        + [("C2 real (OK)", OK_C2)]
    ok("G.prep2 · ESCALERA en contra: %d de las pruebas en seco, %d de la batería de la escalera, uno inventado y el de C2 real (OK)" % (len(SECO), len(BAT_ESC)),
       len(SECO) >= 3 and len(BAT_ESC) >= 5, (SECO, BAT_ESC[:3]))
    malos_c3, malos_c25, malos_acta = [], [], []
    for i, (nom, f) in enumerate(casos):
        r = lector(d4d, "congela", ["--salida", os.path.join(td, "x_c3_%d.json" % i), "--acta", acta, "--acta-sha", s] + comun + ["--c25", j, "--c3-fallida", f])
        if r.returncode == 0 or os.path.exists(os.path.join(td, "x_c3_%d.json" % i)) or "no es el ESCALERA de la fallida del acta" not in r.stderr:
            malos_c3.append(nom)
        r = lector(d4d, "congela", ["--salida", os.path.join(td, "x_c25_%d.json" % i), "--acta", acta, "--acta-sha", s] + comun + ["--c25-fallida", f])
        if r.returncode == 0 or os.path.exists(os.path.join(td, "x_c25_%d.json" % i)) or "el acta la construye" not in r.stderr:
            malos_c25.append(nom)
        if "C25" in os.path.basename(f) or "ESCALERA_C3" in os.path.basename(f):
            c = "C2.5" if "C25" in os.path.basename(f) else "C3"
            oo, _, sx = escribe_acta(td, "x_acta_%d.json" % i, extra=base + ["--fallida", "%s=%s" % (c, f)], politicas=("B1",) if c == "C2.5" else ("B1", "C2.5"))
            if sx or "no está probada" not in oo.stderr:
                malos_acta.append(nom)
    ok("G.5 · congela --c3-fallida con cada uno de esos ESCALERA (en seco, batería, inventado, C2 OK) → PARAN todos, por el sha (no es el ESCALERA del acta)", not malos_c3, malos_c3)
    ok("G.6 · congela --c25-fallida con cada uno (C2.5 está construida en el acta) → PARAN todos, porque el acta la construye: una fallida no se declara por ruta", not malos_c25, malos_c25)
    ok("G.7 · escribe_acta --fallida con cada ESCALERA de C2.5 o C3 de esos → no se escribe ninguna acta («no está probada»)", not malos_acta, malos_acta)
    r = lector(d4d, "congela", ["--salida", os.path.join(td, "x_c3con.json"), "--acta", acta, "--acta-sha", s] + comun + ["--c25", j, "--c3", a1])
    ok("G.8 · congela con C3 CONGELADA (ficheros) y el acta la declara fallida → no", r.returncode != 0 and "FALLIDA" in r.stderr, r.stderr[-200:])
    r = lector(d4d, "congela", ["--salida", os.path.join(td, "x_otra.json"), "--acta", actb, "--acta-sha", sb] + comun)
    ok("G.9 · congela con OTRA acta (el congelado del runtime es de la primera) → no", r.returncode != 0 and "no es el del acta" in r.stderr, r.stderr[-200:])
    # manifiestos escritos A MANO con escribe_congelado (sin pasar por congela): abre tiene que pararlos
    c25f = [x for x in BAT_ESC if os.path.basename(x) == "ESCALERA_C25.json" and json.load(open(x)).get("veredicto") == "FALLIDA"]
    seco_c3 = [x for x in SECO if x.endswith(os.path.join("escalera_C3_E1", "ESCALERA_C3.json"))]
    sal = os.path.join(td, "resultados_D4_sellados_r10")
    def esc(salida, C3, C25=None, rt=(rtf,), con_acta=True):
        cond = {"B1": [a1], "C2": [c2], "C2.5": [j] if C25 is None else {"fallida": C25}, "C3": C3}
        return ["escribe", dict(salida=salida, autoriza="PRUEBA a mano", d4=tar, sha_d4=st, condiciones=cond, runtime=list(rt) + ([acta, cj] if con_acta else []),
                                evaluacion=[evf])]
    abre_kw = lambda m, **k: ["abre", dict(dict(congelado=m, sha_d4=st, motivo="batería 10", d4=tar, registro=reg, salidas=sal, analizador="sintetico",
                                                prueba=True, acta=acta, acta_sha=s), **k)]
    ME2 = os.path.join(td, "EVAL_E2a.json"); ME3 = os.path.join(td, "EVAL_seco.json"); ME4 = os.path.join(td, "EVAL_sint.json")
    sint = copia_escalera(td, "sint.json", lambda J: dict(J, prueba_sintetica=True))
    ops = [esc(ME2, {"fallida": seco_c3[0]} if seco_c3 else {"fallida": inv}, C25=c25f[0] if c25f else inv),
           esc(ME3, {"fallida": seco_c3[0]} if seco_c3 else {"fallida": inv}),
           esc(ME4, {"fallida": sint}),
           abre_kw(ME2), abre_kw(ME3), abre_kw(ME4), abre_kw(man, acta=None, acta_sha=None), abre_kw(man, acta=actb, acta_sha=sb)]
    res = ayuda(td, d4d, ops)
    ok("G.10 · (el ataque de la revisión 9, E2a) un manifiesto a mano con C2.5 «fallida» de la batería de la escalera y C3 de la prueba en seco → abre lo PARA (antes: intento_autorizado)",
       res[3]["ok"] is False and ("C2.5" in res[3]["error"] or "prueba_sintetica" in res[3]["error"]), res[3])
    ok("G.11 · … sólo C3 de la prueba en seco (dice FALLIDA y prueba_sintetica false) → abre lo PARA (otro veredicto que el del acta)",
       res[4]["ok"] is False and ("veredicto" in res[4]["error"] or "no es el de esta acta" in res[4]["error"]), res[4])
    ok("G.12 · … C3 con el ESCALERA real cambiado a prueba_sintetica true → PARA (prueba_sintetica)", res[5]["ok"] is False and "prueba_sintetica" in res[5]["error"], res[5])
    ok("G.13 · abre con el manifiesto bueno y SIN acta → PARA «hace falta el acta»", res[6]["ok"] is False and "hace falta el acta" in res[6]["error"], res[6])
    ok("G.14 · abre con el manifiesto bueno y OTRA acta → PARA", res[7]["ok"] is False, res[7])
    regl = [json.loads(l) for l in open(reg)] if os.path.exists(reg) else []
    ok("G.15 · ninguna de esas aperturas llegó a «intento_autorizado» (todas «denegada» en el registro de prueba, con el acta)",
       regl and not any(x.get("resultado") == "intento_autorizado" for x in regl) and all(x.get("resultado") == "denegada" for x in regl), [x.get("resultado") for x in regl])
    r = lector(d4d, "abre", ["--congelado", man, "--sha-d4", st, "--motivo", "x", "--d4", tar, "--registro", reg, "--salidas", sal, "--analizador", "sintetico"])
    ok("G.16 · la orden «abre» sin --acta → no (argparse)", r.returncode != 0 and "--acta" in r.stderr, r.stderr[-200:])
    # la vía buena, de punta a punta
    res = ayuda(td, d4d, [abre_kw(man)])
    ok("G.17 · abre con el manifiesto de congela y su acta → abre (D4 FALSA, analizador sintético)", res[0].get("ok") and res[0].get("filas") == n, res[0])
    regl = [json.loads(l) for l in open(reg)]
    ab_ = [x for x in regl if x.get("resultado") == "abierta"]
    vista = os.path.join(sal, "apertura_%03d" % ab_[-1]["apertura"], "vista_D4.jsonl") if ab_ else os.path.join(sal, "no")
    ok("G.18 · el registro apunta la apertura con el sha del acta; APERTURA.json lleva el acta y el congelado del runtime",
       ab_ and ab_[-1].get("acta_sha256") == s and json.load(open(os.path.join(os.path.dirname(vista), "APERTURA.json"))).get("congelado_runtime_sha256") == sha(cj), ab_[-1:])
    res = ayuda(td, d4d, [["es_salida", vista]])
    ok("G.19 · es_salida_autorizada de esa vista FUERA del conductor del §13.1 → NO (RONDA 11, G1: hasta la ronda 10 decía sí; la vía "
       "buena, con el testigo, la prueba prueba_ronda11.py)", res[0].get("ok") is False, res)
    vc = open(cj).read(); M_ = json.loads(vc); M_["nota"] = "cambiado tras abrir"; json.dump(M_, open(cj, "w"))
    res = ayuda(td, d4d, [["es_salida", vista]]); open(cj, "w").write(vc)
    ok("G.20 · … con el congelado del runtime cambiado después → no", res[0].get("ok") is False, res)
    ap2 = os.path.join(sal, "apertura_999"); shutil.copytree(os.path.dirname(vista), ap2)
    for x in os.listdir(ap2):
        os.chmod(os.path.join(ap2, x), 0o644)
    J = json.load(open(os.path.join(ap2, "APERTURA.json"))); J.pop("acta"); J.pop("acta_sha256"); json.dump(J, open(os.path.join(ap2, "APERTURA.json"), "w"))
    res = ayuda(td, d4d, [["es_salida", os.path.join(ap2, "vista_D4.jsonl")], ["es_salida", vista]])
    ok("G.21 · una apertura cuyo APERTURA.json no trae el acta (como las de antes de la ronda 10) → no es salida autorizada (RONDA 11: la buena "
       "tampoco fuera del conductor; con el testigo, prueba_ronda11.py)", res[0].get("ok") is False and res[1].get("ok") is False, res)
    res = ayuda(td, d4d, [["plano", ME3]])
    ok("G.22 · (control) la comprobación plana del lector sin acta sigue aceptando el de la prueba en seco: lo que lo para es el acta",
       res[0].get("ok") is True, res)
    # m2 · en modo prueba, un tar con el sha de la D4 de verdad, no (config_d4.json de un lector de prueba con el sha del tar FALSO)
    d4m = os.path.join(td, "d4m2"); os.makedirs(d4m); shutil.copy(os.path.join(d4d, "lector_d4.py"), d4m); shutil.copy(os.path.join(d4d, "empaqueta_d4.py"), d4m)
    Cf = json.load(open(os.path.join(d4d, "config_d4.json"))); Cf["sha256_tar_esperado"] = st; json.dump(Cf, open(os.path.join(d4m, "config_d4.json"), "w"))
    for x in os.listdir(td):
        if x.startswith("rt_D4_sell") and os.path.isdir(os.path.join(td, x)):
            for raiz_, dirs, fs in os.walk(os.path.join(td, x)):
                os.chmod(raiz_, 0o700)
            shutil.rmtree(os.path.join(td, x))
    r = lector(d4m, "listas", ["--acta", acta, "--acta-sha", s])
    ok("m2.0 · listas --prueba con un tar cuyo sha es el de la D4 «de verdad» (la config dice ése) → no", r.returncode != 0 and "VERDAD" in r.stderr, r.stderr[-200:])
    res = ayuda(td, d4m, [abre_kw(man)])
    ok("m2.1 · abre --prueba con ese tar → no", res[0].get("ok") is False and "VERDAD" in res[0].get("error", ""), res)
    r = lector(d4m, "congela", ["--salida", os.path.join(td, "x_m2.json"), "--acta", acta, "--acta-sha", s] + comun + ["--c25", j])
    ok("m2.2 · congela --prueba con ese tar → no", r.returncode != 0 and "VERDAD" in r.stderr, r.stderr[-200:])
    r = lector(d4d, "listas", ["--acta", acta, "--acta-sha", s])
    ok("L.0 · (control) listas --prueba con el lector de verdad y el tar FALSO: genera (la regla de una apertura deja: el manifiesto abierto congela esta acta)",
       r.returncode == 0, r.stderr[-300:])

# ================================================================================================================ M1/M3/M4/m1/M2 · el informe
with tempfile.TemporaryDirectory(prefix="r10i_") as td:
    D = AS.mundo_informe(td, R)
    ids = ["T%d" % k for k in range(1, 7)]
    EJ = [AS.entrada("RT_%s__%s" % (p.replace("C2.5", "C25"), t), lote="L_gpuedge", maquina="gpuedge") for t in ids for p in ("B1", "C2.5")]
    acta, s = AS.acta(td, conjunto=EJ)
    buena = copia_escalera(td); Aj = json.load(open(acta)); i0, _ = AC.veredicto_fallida("C3", buena)
    Aj["fallidas"] = {"C3": dict(escalera=os.path.relpath(buena, td), **i0)}; Aj["ficheros"][os.path.relpath(buena, td)] = sha(buena)
    json.dump(Aj, open(acta, "w"), indent=1, ensure_ascii=False); s = sha(acta)
    cj = os.path.join(D, "congelado.json"); M = json.load(open(cj)); M["acta"]["sha256"] = s; json.dump(M, open(cj, "w")); cs = sha(cj)
    A = AC.lee(acta, s)

    def fila(e, exito):
        return dict(trial_id=e["trial_id_lista"], trabajo=e["trabajo"], politica=e["politica"], celda=int(e["trial_id_lista"][1:]),
                    exito_seguro=exito, t_cruce=5.0, holgura_min=0.05, n_recolocaciones=0, n_replanificaciones=0, n_recuperaciones=0,
                    n_oscilaciones=0, choque_o_parada=0, abortado=1 - exito, motivo_fin="x", categoria=None, excluido=False,
                    motivo_exclusion=None, fallo_politica=0)
    g = [fila(e, 1 if e["politica"] == "B1" else 0) for e in EJ]
    F = os.path.join(td, "fg.jsonl"); open(F, "w").write("".join(json.dumps(x) + "\n" for x in g))
    json.dump(dict(acta_sha256=s, congelado_sha256=cs, conjunto_sha256=AC.sha_conjunto(A), filas_sha256=sha(F), n_filas=len(g),
                   analiza_sha256=(M.get("ficheros") or {}).get("analiza_runtime.py"), faltan={}, sellados_sin_abrir=[], conjunto_maquina="gpuedge"),
              open(F + ".procedencia.json", "w"))

    def inf(aislado=True, salida=None):
        return subprocess.run([sys.executable] + (["-I"] if aislado else []) + ["-B", os.path.join(D, "informe_fase8.py"), "--acta", acta, "--acta-sha", s,
                               "--congelado", cj, "--es-prueba", "--n-boot", "50", "--filas", F] + (["--salida", salida] if salida else []),
                              capture_output=True, text=True, env=ENV)
    js = os.path.join(td, "inf.json")
    o = inf(salida=js); I = json.load(open(js)) if o.returncode == 0 else {}
    # RONDA 16 (I174, Renxi 27-nov 12:54): la familia de Holm son las 3 principales (m = 3); las de B1, secundarias, fuera. Sustituye a
    # las dos columnas de la ronda 10 (m del diseño 6 / m efectivo), que ya no existen.
    # RONDA 18 (§21 del protocolo del 24-nov; corrección del agente, PENDIENTE de Renxi): la familia son las 6 secundarias por
    # parejas (m = 6), sin primaria en la simulación. Cambian sólo las condiciones esperadas de M1.0–M1.4.
    FAM = ["C2 vs B1", "C2.5 vs B1", "C3 vs B1", "C2.5 vs C2", "C3 vs C2.5", "C3 vs C2"]
    ok("M1.0 · (RONDA 18) la vía buena (C3 fallida, C2.5 no cruza en 6 de 6; acta de PRUEBA): rc 0, «familia de Holm: m = 6» de secundarias, "
       "las 5 no hechas (entran con p = 1) y sin «DECISIÓN PENDIENTE» de Holm",
       o.returncode == 0 and "familia de Holm: m = 6, las 6 comparaciones SECUNDARIAS por parejas" in o.stdout
       and ("no hechas: %s (entran en la familia con p = 1" % ", ".join(k for k in FAM if k != "C2.5 vs B1")) in o.stdout and "qué m vale" not in o.stdout,
       o.stdout[-900:] + o.stderr[-300:])
    ok("M1.1 · (RONDA 18) … la única pareada hecha (C2.5 vs B1, p 0,03125) está EN la familia: p de Holm (m = 6) mín(1, 6·p) = 0,1875",
       "secundarias (en la familia de Holm, m = 6)" in o.stdout
       and any("C2.5 vs B1" in l and "p 0.03125 · p Holm (m = 6) 0.1875" in l for l in o.stdout.splitlines()),
       [l for l in o.stdout.splitlines() if "vs" in l])
    H = (I.get("resultado") or {}).get("holm") or {}
    ok("M1.2 · (RONDA 18) … y en el JSON: m 6, hecha sólo C2.5 vs B1, las otras 5 no hechas, sin primaria, sin decisión pendiente",
       H.get("m") == 6 and H.get("hechas") == ["C2.5 vs B1"] and H.get("no_hechas") == [k for k in FAM if k != "C2.5 vs B1"]
       and H.get("primaria") is None and H.get("decision") == ME.DECISION_D1, H)   # RONDA 19: «decision» = D1 (decidida, no pendiente)
    ok("M3.0 · el informe imprime el reparto de motivos de invalidez de la C3 fallida por recuento de códigos, cruzado con el ESCALERA, y la pregunta abierta",
       "C3: no válidas 4 de 10: 3 EXPANSION_NO_SOPORTADA, 1 ESQUEMA (llamadas [1, 2, 9, 10]" in o.stdout and "casan con el ESCALERA" in o.stdout
       and "PREGUNTA ABIERTA" in o.stdout, [l for l in o.stdout.splitlines() if "válidas" in l])
    ok("M4.0 · el informe imprime el sha completo de rt/acta.py, informe_fase8.py y d4/lector_d4.py y si es el revisado en la ronda 9",
       ("código clave %-17s %s" % ("rt/acta.py", sha(os.path.join(D, "rt", "acta.py")))) in o.stdout
       and ("código clave %-17s %s" % ("informe_fase8.py", sha(os.path.join(D, "informe_fase8.py")))) in o.stdout
       and "código clave d4/lector_d4.py" in o.stdout and len(I.get("codigo_clave") or []) == len(AC.REVISADOS_CLAVES), [l for l in o.stdout.splitlines() if "código clave" in l])
    it = I.get("interprete") or {}
    ok("m1.0 · el JSON apunta el intérprete (ruta, versión, numpy) y que corrió aislado (-I)", it.get("aislado") is True and it.get("numpy") and it.get("ejecutable") == sys.executable, it)
    o = inf(aislado=False)
    ok("m1.1 · el informe sin python -I → PARA", o.returncode != 0 and "python -I" in o.stderr, o.stderr[-200:])
    # M2 · la lista blanca entera, antes de importar rt/
    aj = os.path.join(D, "a.json"); va = open(aj).read(); open(aj, "w").write('{"cambiado": 1}')
    o = inf(); open(aj, "w").write(va)
    ok("M2.0 · informe: un fichero de la lista blanca que NO es código (a.json) cambiado → PARA antes de importar rt/",
       o.returncode != 0 and "lista blanca del acta no casa" in o.stderr and "a.json" in o.stderr, o.stderr[-300:])
    pt = os.path.join(D, "politica_de_trabajo.py"); vp = open(pt).read(); open(pt, "a").write("# E4: cambiado tras el acta\n")
    o = inf(); open(pt, "w").write(vp)
    ok("M2.1 · informe: politica_de_trabajo.py cambiado (el E4 de la revisión 9) → PARA", o.returncode != 0 and "politica_de_trabajo.py" in o.stderr, o.stderr[-300:])
    o = inf()
    ok("M2.2 · (control) devuelto todo → rc 0", o.returncode == 0, o.stderr[-300:])
    # analiza_runtime: la misma comprobación (desde el runtime R, contra la lista blanca del acta del mundo)
    def ana():
        return subprocess.run([sys.executable, "-B", os.path.join(R, "analiza_runtime.py"), os.path.join(td, "salida_an.jsonl"), "--congelado=" + cj,
                               "--acta=" + acta, "--acta-sha=" + s, "--es-prueba"], capture_output=True, text=True, env=ENV)
    open(pt, "a").write("# E4\n"); o = ana(); open(pt, "w").write(vp)
    ok("M2.3 · analiza: politica_de_trabajo.py del ACTA cambiado → PARA (lista blanca, antes de importar rt/)",
       o.returncode != 0 and "lista blanca del acta no casa" in o.stderr and "politica_de_trabajo.py" in o.stderr, o.stderr[-300:])
    pr = os.path.join(R, "politica_de_trabajo.py"); vr = open(pr).read(); open(pr, "a").write("# E4 en el que corre\n")
    try:
        o = ana()
    finally:
        open(pr, "w").write(vr)
    ok("M2.4 · analiza: el politica_de_trabajo.py QUE CORRE (al lado de analiza_runtime.py) distinto del de la lista blanca → PARA",
       o.returncode != 0 and "politica_de_trabajo.py: sha" in o.stderr and "lista blanca" in o.stderr, o.stderr[-300:])
    open(aj, "w").write('{"x": 2}'); o = ana(); open(aj, "w").write(va)
    ok("M2.5 · analiza: a.json (lista blanca, no código) cambiado → PARA", o.returncode != 0 and "a.json" in o.stderr, o.stderr[-300:])
    o = ana()
    ok("M2.6 · (control) analiza con todo devuelto pasa la lista blanca (se para después, por otra cosa del mundo sintético, o etiqueta)",
       "lista blanca del acta no casa" not in o.stderr, o.stderr[-300:])
    src = open(os.path.join(R, "analiza_runtime.py")).read()
    top = [l for l in src.splitlines() if l.startswith("from rt import") or l.startswith("import politica_de_trabajo")]
    ok("M2.7 · analiza_runtime.py ya no importa rt/ ni politica_de_trabajo al cargarse; main llama a ata_al_acta ANTES de importa_rt",
       not top and src.index("ata_al_acta(acta, acta_sha, propios())") < src.index("    importa_rt()\n    proc = prepara("), top)
    # M3 · el cruce con el ESCALERA
    mal = copia_escalera(td, "mal.json", lambda J: dict(J, pasos=[dict(p, validas=[1, 2, 3, 4, 5, 6]) if p.get("escalon") == "E1" else p for p in J["pasos"]]))
    Af = dict(_dir=td, fallidas={"C3": dict(escalera=os.path.relpath(mal, td), sha256=sha(mal))})
    iv = AC.invalidas_de_fallida(Af, "C3")
    ok("M3.1 · si las no válidas del ESCALERA no son las fijadas → «casa» falso (el informe lo dice: NO CASAN)", iv.get("casa") is False and iv.get("invalidas") == [7, 8, 9, 10], iv)
    ok("M3.3 · sin códigos fijados (C2.5) → nada", AC.invalidas_de_fallida(dict(_dir=td, fallidas={"C2.5": dict(escalera="x", sha256="0")}), "C2.5") == {})
    # M1 · RONDA 16 (I174): informe_fase8.familia_holm sobre lo que da metricas.pareadas (sustituye a holm_dos_columnas de la ronda 10)
    sp = importlib.util.spec_from_file_location("informe_r10", os.path.join(D, "informe_fase8.py")); IN = importlib.util.module_from_spec(sp)
    sp.loader.exec_module(IN); IN.ME = ME
    ex3 = {"B1": [1] * 5 + [0] * 5, "C2": [0] * 10, "C2.5": [1] * 5 + [0] * 5}            # C2.5 vs C2: 5 discordantes → p 0,0625
    f3 = [dict(politica=p, trial_id="u%d" % i, exito_seguro=v, excluido=False) for p, xs in ex3.items() for i, v in enumerate(xs)]
    PA3 = ME.pareadas(f3, _prueba=True); H3 = IN.familia_holm(PA3)
    e3 = ME.holm(dict({k: 1.0 for k in FAM}, **{k: PA3[k]["p"] for k in PA3}))
    ok("M1.3 · (RONDA 18) sin C3: m = 6, hechas las tres sin C3, las tres de C3 no hechas (p = 1), p de Holm = ME.holm de las seis",
       H3["m"] == 6 and H3["hechas"] == ["C2 vs B1", "C2.5 vs B1", "C2.5 vs C2"] and H3["no_hechas"] == ["C3 vs B1", "C3 vs C2.5", "C3 vs C2"]
       and all(abs(H3["p_holm"][k] - e3[k]) < 1e-12 for k in H3["hechas"]) and H3["familia"] == FAM and H3["decision"] == ME.DECISION_D1, H3)   # RONDA 19
    ex4 = dict(ex3, C3=[1] * 9 + [0])
    f4 = [dict(politica=p, trial_id="u%d" % i, exito_seguro=v, excluido=False) for p, xs in ex4.items() for i, v in enumerate(xs)]
    PA4 = ME.pareadas(f4, _prueba=True); H4 = IN.familia_holm(PA4)
    ok("M1.4 · (RONDA 18) con C3: las 6 hechas, una sola familia (m = 6), sin decisión pendiente, p de Holm = ME.holm de las seis",
       H4["decision"] == ME.DECISION_D1 and not H4["no_hechas"] and H4["m"] == 6 and all(abs(H4["p_holm"][k] - v) < 1e-12 for k, v in
                                                                                ME.holm({k: PA4[k]["p"] for k in H4["familia"]}).items()), H4)
    # M4 · con los ficheros revisados en la ronda 9 (las copias .antes_20261127b del árbol del Mac), «= el revisado»
    ant = {"rt/acta.py": os.path.join(ORIG, "runtime", "rt", "acta.py.antes_20261127b"), "informe_fase8.py": os.path.join(ORIG, "runtime", "informe_fase8.py.antes_20261127b"),
           "d4/lector_d4.py": os.path.join(ORIG, "d4", "lector_d4.py.antes_20261127b")}
    if all(os.path.isfile(x) for x in ant.values()):
        W = os.path.join(td, "viejo"); os.makedirs(os.path.join(W, "rtv", "rt")); os.makedirs(os.path.join(W, "d4"))
        shutil.copy(ant["rt/acta.py"], os.path.join(W, "rtv", "rt", "acta.py")); shutil.copy(ant["informe_fase8.py"], os.path.join(W, "rtv", "informe_fase8.py"))
        shutil.copy(ant["d4/lector_d4.py"], os.path.join(W, "d4", "lector_d4.py"))
        # RONDA 19 (m3): rt/metricas.py entra en los revisados; la ronda 9 no lo revisó, así que el mundo lleva el de AHORA y el fichero de
        # la prueba su sha (para que los cuatro casen); la condición de los tres de la ronda 9 no cambia
        ant["rt/metricas.py"] = os.path.join(R, "rt", "metricas.py"); shutil.copy(ant["rt/metricas.py"], os.path.join(W, "rtv", "rt", "metricas.py"))
        # RONDA 13: los revisados salen del FICHERO de revisados que fija el acta (rt/acta.revisados), no de una constante de
        # rt/acta.py: el acta de mano lleva «revisados» {fichero, sha256} y el fichero en su lista blanca (como escribe_acta)
        # RONDA 18 (m3 de la revisión 17): el fichero de revisados lo escribe AQUÍ la prueba con los sha de los ficheros de la ronda 9
        # (las copias .antes_20261127b), y el acta de mano lo fija: así no depende de que runtime/revisados.json siga siendo el de la ronda 9
        rvj = os.path.join(td, "revisados_r9.json")
        json.dump(dict(esquema=AC.REVISADOS_ESQUEMA, ronda="9", fuente="prueba (RONDA 18)", revisados={k: sha(v) for k, v in ant.items()}),
                  open(rvj, "w"), sort_keys=True)
        shutil.copyfile(rvj, os.path.join(W, "revisados.json")); shutil.copyfile(rvj, os.path.join(td, "revisados.json"))
        rvA = lambda d, rt: dict(_dir=d, rt=rt, revisados=dict(fichero="revisados.json", sha256=sha(rvj)), ficheros={"revisados.json": sha(rvj)})
        cc = AC.codigo_clave(rvA(W, "rtv"))
        ok("M4.1 · con los tres ficheros que revisó la ronda 9 → los tres «= el revisado»; con los de ahora, «≠» (los cambió la ronda 10)",
           all(s_ == rv for _, _, s_, rv in cc) and not any(s_ == rv for _, _, s_, rv in AC.codigo_clave(rvA(td, "rt_runtime"))[:2]), cc)
    else:
        ok("M4.1 · (sin las copias .antes_20261127b no se prueba)", False, ant)

print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
