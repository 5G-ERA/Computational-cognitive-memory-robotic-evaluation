#!/usr/bin/env python3
"""Batería de la RONDA 13 (27-nov-2026; runtime_humo/RONDA13.md) en el Mac, sin ROS, sin red y sin modelos de lenguaje. Todo
inventado, en temporales propios que se borran, salvo lo que sólo se COPIA (ensayo13.py). La D4 es FALSA (…SINTETICA….tar).
  Z · la RAÍZ DEL ACTA (REVISION_RONDA12 §2.1): el ataque B0–B6 de la revisión 12 (la MISMA acta en otra raíz de la misma
      máquina) PARA en congela, listas, abre y el conductor, cada puerta por separado (las que necesitan un manifiesto o una
      apertura en la otra raíz los FORJAN con el lector sin la guarda, en un proceso aparte); y lo que sigue abierto: OTRA acta
      escrita en la otra raíz (residual, medido).
  L · las LIBRERÍAS del §13.1 (m2.1): un venv con el mismo binario y las librerías del de C2.5 por .pth, y, tras el acta, «otro
      numpy» en él → el conductor PARA sin apuntar el inicio; el informe compara por valor (scipy incluido) y PARA con otras.
  R · los REVISADOS fuera de rt/acta.py (§4.4): el fichero de revisados fijado por su sha en el acta.
  V · el veto de la D4 sin la condición del padre (m5.1): las variantes caen; las rutas legítimas, no (sólo texto).
  M · m4.2: sin §13.1 no se mezclan procedencias con y sin manifiesto.
  E · el ENSAYO GENERAL del §13.2 de punta a punta (ensayo13.ensayo_general): listas → episodios sellados FALSOS → analiza_runtime
      --manifiesto → informe_fase8 --evaluacion-131, y PARA con manifiesto distinto o sin él.
  K · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol.
  python3 -B pruebas/prueba_ronda13.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import importlib.util, json, os, shutil, subprocess, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import arbol_sintetico as AS   # noqa: E402
import d4_falso as DF          # noqa: E402
import mundo_r11 as MW         # noqa: E402
import ensayo13 as E13         # noqa: E402
from rt import acta as AC      # noqa: E402
RES = []
sha = AS.sha
X = MW.rutas(R)
SES = os.environ.get("SESIONES_SUMMIT", os.path.normpath(os.path.join(R, "..", "..")))
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.normpath(os.path.join(R, "..", "llm", "llm_comun.py")),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"))
PY = sys.executable
REV9 = {"rt/acta.py": "433bff0cf77d2dec517e3b11293fbf027fcdcd33aa00e85a855980f2a5a0c206",       # los de REVISADOS_RONDA9 (ronda 12)
        "informe_fase8.py": "082af6421ef5ed9941a5976f8e5d46f1e640b774d6a7e7479649bf62a8b9c8bf",
        "d4/lector_d4.py": "c050a6a773d6903bb7eb2dd6209d41587e84852cc4b0ff26bfd899c99717bd9d"}


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:500] if det and not cond else ""), flush=True)



# ================================================================================================================ Z · la raíz del acta
with tempfile.TemporaryDirectory(prefix="r13z_") as T:
    E13.ataque_raiz(T, F, PY, ok)

# ================================================================================================================ L · las librerías
with tempfile.TemporaryDirectory(prefix="r13l_") as T:
    E13.ataque_librerias(T, F, PY, ok)
# ================================================================================================================ E · el ensayo general
with tempfile.TemporaryDirectory(prefix="r13e_") as T:
    out = E13.ensayo_general(T, F, PY, ok)
    if out:
        a, s, E = out["a"], out["s"], out["E"]
        A = AC.lee(a, s)
        # ------------------------------------------------------------ L (informe) · las librerías por valor, en el informe
        sp = importlib.util.spec_from_file_location("informe_fase8_r13", os.path.join(out["W"]["D"], "informe_fase8.py"))
        IF = importlib.util.module_from_spec(sp); sp.loader.exec_module(IF); IF.AC = AC
        J = json.load(open(E)) if os.path.exists(E) else {}

        def para_(f, *x):
            try:
                return ("pasa", f(*x))
            except SystemExit as ex:
                return ("PARA", str(ex))
        it = J.get("interprete") or {}
        r0 = para_(IF.interprete_131, A, J)
        ok("L.2 · interprete_131 con la salida buena → pasa, scipy apuntado, librerías iguales y Python comparado (%s vs %s)" % (
            (r0[1] or {}).get("python") if r0[0] == "pasa" else "?", ((r0[1] or {}).get("c25_software") or {}).get("python") if r0[0] == "pasa" else "?"),
           r0[0] == "pasa" and r0[1].get("scipy") and r0[1].get("librerias_iguales") is True and "python_igual" in r0[1], r0)
        for k in ("numpy", "scipy", "sklearn", "joblib"):
            J2 = json.loads(json.dumps(J)); J2["interprete"][k] = "0.0.0-FALSO"
            r1 = para_(IF.interprete_131, A, J2)
            ok("L.3 · interprete_131 con %s distinto del C2.5 congelado → PARA" % k, r1[0] == "PARA" and k in r1[1], r1)
        J3 = json.loads(json.dumps(J)); J3["interprete"].pop("scipy", None)
        r1 = para_(IF.interprete_131, A, J3)
        ok("L.4 · una salida sin scipy (de antes de la ronda 13) → PARA", r1[0] == "PARA" and "scipy" in r1[1], r1)
        J4 = json.loads(json.dumps(J)); J4["interprete"]["python"] = "0.0.0-FALSO"
        r1 = para_(IF.interprete_131, A, J4)
        ok("L.5 · Python distinto → NO para (se apunta: python_igual false; revisión 12, m2.1)", r1[0] == "pasa" and r1[1].get("python_igual") is False, r1)
        # ------------------------------------------------------------ M · m4.2
        cm = lambda ps, S: para_(IF.cruza_manifiesto, [dict(filas="f%d" % i, manifiesto_d4_sha256=p) for i, p in enumerate(ps)], S)[0]
        ok("M.0 · sin §13.1: una procedencia con manifiesto y otra sin él → PARA (m4.2)", cm(["a" * 64, None], None) == "PARA")
        ok("M.1 · sin §13.1: dos con el mismo → pasa; ninguna con manifiesto → pasa; dos distintos → PARA (como antes)",
           cm(["a" * 64, "a" * 64], None) == "pasa" and cm([None, None], None) == "pasa" and cm(["a" * 64, "b" * 64], None) == "PARA")
        # ------------------------------------------------------------ R · los revisados
        src = open(os.path.join(R, "rt", "acta.py")).read()
        ok("R.0 · rt/acta.py ya no lleva REVISADOS_RONDA9 ni ninguno de los sha revisados (no puede llevar el suyo)",
           "REVISADOS_RONDA9 =" not in src and not any(v in src for v in REV9.values()), [k for k, v in REV9.items() if v in src])
        # RONDA 18 (m3 de la revisión 17): R.1–R.3 y R.5 ya no piden que revisados.json sea el de la ronda 9, sino el QUE FIJA EL ACTA
        # (runtime/revisados.json, sea de la ronda que sea): esquema, los tres, y que el acta y codigo_clave casen con él. Así no se
        # ponen en rojo cuando una revisión escriba el revisados.json final. Sólo cambian las condiciones de prueba.
        RJ = json.load(open(os.path.join(R, "revisados.json")))
        RVJ = RJ.get("revisados") or {}
        ok("R.1 · (RONDA 18) runtime/revisados.json: esquema revisados/1 y en «revisados» los tres del código clave (y sólo ésos), con sha de 64",
           RJ.get("esquema") == AC.REVISADOS_ESQUEMA and sorted(RVJ) == sorted(AC.REVISADOS_CLAVES)
           and all(AC.HEX64.match(str(v)) for v in RVJ.values()) and not AC.comprueba_tambien_revisado(RJ), RVJ)
        info, m = AC.revisados(A)
        ok("R.2 · el acta (escribe_acta) fija el fichero por su sha y lo lleva en la lista blanca; rt/acta.revisados lo acepta (= el fichero)",
           not m and A.get("revisados", {}).get("sha256") == sha(os.path.join(R, "revisados.json")) and info.get("revisados") == RVJ
           and info.get("ronda") == str(RJ.get("ronda")), m or info)
        cc = AC.codigo_clave(A)
        ok("R.3 · (RONDA 18) codigo_clave compara con el fichero que fija el acta: el revisado de cada uno es el del fichero",
           len(cc) == len(AC.REVISADOS_CLAVES) and all(rv == RVJ[nom] for nom, _, _, rv in cc), cc)   # RONDA 19 (m3): cuatro
        A2 = dict(A, revisados=dict(A["revisados"], sha256="0" * 64))
        A3 = dict(A); A3.pop("revisados")
        ok("R.4 · un acta con otro sha del fichero, o sin «revisados» → rt/acta.revisados lo dice; comprueba_evaluacion lo exige",
           AC.revisados(A2)[1] and AC.revisados(A3)[1] and any(x.startswith("revisados:") for x in AC.comprueba_evaluacion(A3))
           and not any(x.startswith("revisados:") for x in AC.comprueba_evaluacion(A)), (AC.revisados(A2)[1], AC.revisados(A3)[1]))
        L = AC.lineas_codigo_clave(A)
        ron = str(RJ.get("ronda"))
        ok("R.5 · (RONDA 18) el resumen del acta imprime el fichero de revisados y, para cada uno de los tres, «= el revisado en la ronda "
           "<la del fichero>» si su sha es el del fichero y «≠ …» si no",
           "fichero de revisados" in L[0] and all(sum(nom in x and ((("= el revisado en la ronda %s" % ron) in x) == (s_ == rv))
                                                       and ("el revisado en la ronda %s" % ron) in x for x in L) == 1 for nom, _, s_, rv in cc), L)

# ================================================================================================================ V · el veto (m5.1)
LD = DF._mod(os.path.normpath(os.path.join(R, "..", "d4")), "lector_d4")
RZ, N4 = LD.RAIZ, LD.NOMBRE_D4
pos = [RZ / "rvg_9_copia" / N4 / "corridas" / "x.jsonl", RZ / "RVG_9" / N4 / "corridas" / "x.jsonl", RZ / "rvg_9" / N4.lower() / "corridas" / "x.jsonl",
       RZ / "rvg_9" / N4.upper() / "x.jsonl", "/otra_r13/%s/corridas/x.jsonl" % N4, RZ / "carpeta" / (N4 + "_no") / "x", RZ / "rva_12" / (N4 + ".tar"),
       RZ / "rvg_9" / N4 / "corridas" / "x.jsonl"]
neg = [RZ / "rvg_9" / "rt_D4_sellado" / "x.jsonl", RZ / "rvg_1" / "corridas" / "x.jsonl", RZ / "d4" / "resultados_D4_sellados" / "apertura_001" / "vista_D4.jsonl",
       RZ / "d4" / "registro_aperturas_D4.jsonl", RZ / "d4" / "lector_d4.py", RZ / "rt_D4_sellado.lock", RZ / "carpeta" / ("no_" + N4) / "x",
       RZ / "x" / "D4_R12_SINTETICA.tar", RZ / "x" / "D4_E13_SINTETICA.tar", RZ / "x" / "D4_RV12R_SINTETICA.tar", RZ / "d4" / "D4_otra" / "x"]
ok("V.0 · (m5.1) sin la condición del padre: las variantes son D4 de la recogida (rvg_9_copia, RVG_9, en minúsculas, en mayúsculas, "
   "/otra, una carpeta cualquiera, el tar en un banco) — sólo texto, no existen",
   all(not os.path.exists(str(p)) for p in pos) and all(LD.es_d4_recogida(p) for p in pos), [(str(p), LD.es_d4_recogida(p)) for p in pos])
ok("V.1 · … y las rutas legítimas que usan las baterías y el runtime, no (rt_D4_sellado, resultados_D4_sellados, el registro, el lector, "
   "los tar …SINTETICA…, un nombre que lo contiene sin empezar por él)", not any(LD.es_d4_recogida(p) for p in neg),
   [str(p) for p in neg if LD.es_d4_recogida(p)])
ok("V.2 · lo de siempre: el tar, su manifiesto y las D4 vetadas", all(LD.es_d4_recogida(q) for q in [LD.D4_TAR, LD.manifiesto_tar(LD.D4_TAR)] + list(LD.D4_VETADAS)))
from rt import metricas as ME   # noqa: E402
try:
    ME.abre_d4(str(pos[0]), "/no/existe/manifiesto.json", "/no/existe/acc.jsonl"); e = None
except SystemExit as ex:
    e = str(ex)
ok("V.3 · rt/metricas.abre_d4 con una variante (rvg_9_copia) → la rechaza el lector antes de mirar el manifiesto", e and "no lee la D4" in e
   and not os.path.exists("/no/existe/acc.jsonl"), e)

# ================================================================================================================ K · la receta
D4C = os.path.normpath(os.path.join(R, "..", "d4"))
rec = {"lector_d4.py": sha(os.path.join(D4C, "lector_d4.py")), "plan_lazo.py": sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": sha(os.path.join(D4C, "config_d4.json")), "evalua_131.py": sha(os.path.join(D4C, "evalua_131.py"))}
ok("K.0 · RECETA_EVAL (rt/acta.py) = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol", rec == AC.RECETA_EVAL,
   {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})

print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
