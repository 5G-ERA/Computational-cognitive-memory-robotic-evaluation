#!/usr/bin/env python3
"""Batería de la RONDA 20 (28-nov-2026; runtime_humo/RONDA20.md) en el Mac y en gpuedge, sin ROS, sin red y sin modelos de lenguaje.
Todo inventado y en memoria (más el E16 de siempre, en un temporal que se borra). Lo nuevo:
  C20   · m1 de REVISION_RONDA19: rt/metricas.celda_8 (qué celda casa) y celdas_no_casan_8 (un subconjunto del §8 vacío, una celda
          None, de otro tipo, un texto que no es un entero, o fuera de los tres → un motivo, sin el valor);
  D20   · descriptivo_131 (el §13.1): en una EVALUACIÓN, PARA (ValueError) con cada uno de esos casos; con las 101 celdas de D4 bien,
          no para; en una prueba no para y lo deja en «celdas_no_casan»;
  I20   · informe_fase8: subconjuntos_132 (el §13.2) PARA en una evaluación con los mismos casos (una excluida sin episodio, sin
          celda, NO para: se cuenta aparte) y subconjuntos_131 PARA si la salida del conductor no trae «celdas_no_casan», lo trae
          con algo o trae un subconjunto con 0 celdas; texto_8 imprime la línea;
  K20   · el conductor pasa «evaluacion» y convierte el ValueError en Para (por el código fuente); RECETA_EVAL = el disco;
  PROC20 · el paso 9 con el suelo de 25 620 s (relleno de 120 s de corre_rt.sh), la lectura, su procedencia y el §3; el paso 0 con
          --hasta 12h --exclusivo y prolonga; m6 (relanzar con 4 bancos) y m2 (dos extracciones = una apertura, decisión 2);
  E20   · el E16 entero (acta de PRUEBA, D4 FALSA) sigue pasando, y su informe lleva «celdas_no_casan» en el §13.2 y el §13.1 (la
          D4 FALSA no cae en las listas) sin parar, porque es una prueba.
  python3 -B pruebas/prueba_ronda20.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import json, os, re, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import numpy as np            # noqa: E402
import mundo_r11 as MW         # noqa: E402
import ensayo16 as E16         # noqa: E402
RES = []
X = MW.rutas(R)
LLM = os.path.normpath(os.path.join(R, "..", "llm"))
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.join(LLM, "llm_comun.py"),
         LLM_COMUN_VIEJO=os.path.join(LLM, "llm_comun.py.antes_20261128r"), LLM_PRUEBAS=os.path.join(LLM, "pruebas"),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], ESC_C2=X["ESC_C2_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"),
         PROC=os.path.join(R, "PROCEDIMIENTO_ACTA.md"), REVISADOS=os.path.join(R, "revisados.json"), PY_ETIQUETA=None,
         DEC=os.path.join(R, "DECISIONES_LITERAL_ANCLA.md"))


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:700] if det and not cond else ""), flush=True)


from rt import metricas as ME   # noqa: E402
from rt import acta as AC       # noqa: E402
import importlib.util            # noqa: E402
sp = importlib.util.spec_from_file_location("informe_fase8_r20", os.path.join(R, "informe_fase8.py"))
IN = importlib.util.module_from_spec(sp); sp.loader.exec_module(IN); IN.ME = ME

TODAS = [c for S in ME.SUBCONJUNTOS_8 for c in S["celdas"]]          # las 101 de D4 (inventadas: sólo las celdas, públicas)
SES = {S["id"]: S["celdas"] for S in ME.SUBCONJUNTOS_8}

# ------------------------------------------------------------------------------------------------ C20
can = {repr(x): ME.celda_8(x) for x in (30, np.int64(30), "30", "0", 0)}
no = {repr(x): ME.celda_8(x) for x in (None, True, False, np.bool_(True), 30.0, np.float64(30.0), "30.0", "None", "1_2_3", -1, "-1",
                                       "030", " 30", "", [30])}
ok("C20.0 · celda_8: 30, int64(30), «30», «0» y 0 casan (texto canónico); None, bool, 30.0, «30.0», «None», «1_2_3», -1, «030», « 30», "
   "«» y una lista NO casan (None)",
   can == {"30": "30", repr(np.int64(30)): "30", "'30'": "30", "'0'": "0", "0": "0"} and all(v is None for v in no.values()), (can, no))
bien = [str(c) for c in TODAS for _ in (0, 1)]
ok("C20.1 · celdas_no_casan_8 con las 101 celdas de D4, dos ensayos cada una, en texto (como K.grupos) y en entero: nada",
   ME.celdas_no_casan_8(bien) == [] and ME.celdas_no_casan_8([int(c) for c in bien]) == [], ME.celdas_no_casan_8(bien))
sin_sesgo = [c for c in bien if int(c) not in SES["sesgo_localizacion_no_visto"]]
m_vac = ME.celdas_no_casan_8(sin_sesgo)
m_tip = ME.celdas_no_casan_8(bien + [30.0, None, "None", "1_2_3"])
m_fue = ME.celdas_no_casan_8(bien + ["5", 73])
ok("C20.2 · celdas_no_casan_8: sin las 11 de sesgo → «sesgo_localizacion_no_visto: vacío»; con 30.0, None, «None» y «1_2_3» → 4 filas, "
   "con sus tipos y SIN el valor; con 5 y 73 (fuera de las listas) → 2 filas fuera",
   m_vac == ["sesgo_localizacion_no_visto: vacío (0 celdas presentes de las 11 de su lista)"]
   and len(m_tip) == 1 and m_tip[0].startswith("4 filas con una celda que no casa") and "NoneType 1" in m_tip[0] and "float 1" in m_tip[0]
   and "str que no es un entero 2" in m_tip[0] and "30.0" not in m_tip[0] and "1_2_3" not in m_tip[0]
   and m_fue == ["2 filas con una celda que no está en ninguno de los tres subconjuntos (D4 son las 101 celdas de sus listas)"],
   (m_vac, m_tip, m_fue))
ok("C20.3 · todo vacío (ninguna fila) → los tres «vacío»; y celdas None (descriptivo sin celda) no rompe: lo dice",
   len(ME.celdas_no_casan_8([])) == 3 and all("vacío" in m for m in ME.celdas_no_casan_8(None)), ME.celdas_no_casan_8([]))


# ------------------------------------------------------------------------------------------------ D20
def desc(cel, evaluacion):
    n = len(cel); y = [i % 2 for i in range(n)]
    a = {"B1": [1] * n, "C2": [(i // 2) % 2 for i in range(n)], "C2.5": [(i + 1) % 2 for i in range(n)], "C3": [1 - (i % 3 == 0) for i in range(n)]}
    try:
        return ME.descriptivo_131(y, a, p_c25=[0.5] * n, cat=None, celda=np.array(cel), evaluacion=evaluacion), None
    except ValueError as e:
        return None, str(e)


D, e = desc(bien, True)
ok("D20.0 · descriptivo_131 en una EVALUACIÓN con las 101 celdas bien: no para; 80 / 11 / 10 celdas presentes, 160 / 22 / 20 ensayos; "
   "«celdas_no_casan» vacío",
   e is None and D["celdas_no_casan"] == [] and [(D["por_subconjunto"][i]["n_celdas_presentes"], D["por_subconjunto"][i]["n_ensayos"])
                                                for i in ("posicion_no_vista", "sesgo_localizacion_no_visto", "rumbo_no_visto")] == [(80, 160), (11, 22), (10, 20)],
   e or {k: (v["n_celdas_presentes"], v["n_ensayos"]) for k, v in D["por_subconjunto"].items()})
casos = {"vacío": sin_sesgo, "float": bien[:-1] + [30.0], "None": bien[:-1] + [None], "«None» (K.grupos de una celda None)": bien[:-1] + ["None"],
         "rejilla «1_2_3» (K.grupos sin «grupo»)": bien[:-1] + ["1_2_3"], "fuera (5)": bien + ["5"]}
para = {}
for k, c in casos.items():                                         # np.array de objetos, para que 30.0 y None lleguen tal cual
    n = len(c); y = [i % 2 for i in range(n)]; a = {"B1": [1] * n, "C2.5": [i % 2 for i in range(n)]}
    try:
        ME.descriptivo_131(y, a, p_c25=[0.5] * n, celda=np.array(c, dtype=object), evaluacion=True); para[k] = None
    except ValueError as ex:
        para[k] = str(ex)
ok("D20.1 · en una EVALUACIÓN, PARA (ValueError) con: un subconjunto vacío, una celda float, una None, «None», una de rejilla y una fuera "
   "de las listas; el motivo dice «EVALUACIÓN» y «m1»",
   all(v and "EVALUACIÓN" in v and "PARA" in v and "m1 de la revisión 19" in v for v in para.values())
   and "vacío" in para["vacío"] and "float 1" in para["float"] and "NoneType 1" in para["None"]
   and "str que no es un entero 1" in para["«None» (K.grupos de una celda None)"] and "ninguno de los tres" in para["fuera (5)"],
   {k: (v or "NO PARA")[:140] for k, v in para.items()})
Dp, ep = desc(sin_sesgo + ["None"], False)
ok("D20.2 · en una PRUEBA no para: sale con el subconjunto en 0 / 0 (sin métricas) y los dos motivos en «celdas_no_casan»",
   ep is None and Dp["por_subconjunto"]["sesgo_localizacion_no_visto"]["n_ensayos"] == 0
   and Dp["por_subconjunto"]["sesgo_localizacion_no_visto"]["offline"] is None and len(Dp["celdas_no_casan"]) == 2, ep or Dp["celdas_no_casan"])
cel19 = ["30", "30", "31", "31", "404", "404", "0", "0", "5", "6"]
D19, e19 = desc(cel19, False)
ok("D20.3 · lo de la S19.3 (una prueba con filas sueltas): igual que antes, 3 / 6, 0 / 0, 1 / 2, y ahora con sus motivos escritos",
   e19 is None and [(D19["por_subconjunto"][i]["n_celdas_presentes"], D19["por_subconjunto"][i]["n_ensayos"])
                    for i in ("posicion_no_vista", "sesgo_localizacion_no_visto", "rumbo_no_visto")] == [(3, 6), (0, 0), (1, 2)]
   and any("vacío" in m for m in D19["celdas_no_casan"]) and any("ninguno de los tres" in m for m in D19["celdas_no_casan"]),
   e19 or D19["celdas_no_casan"])


# ------------------------------------------------------------------------------------------------ I20
def filas_132(cel):
    F_ = []
    for p in ("B1", "C2", "C2.5", "C3"):
        for j, c in enumerate(cel):
            x = (j + len(p)) % 2
            f = dict(trial_id="t%03d" % j, politica=p, fallo_politica=0, exito_seguro=x, t_cruce=8.0 if x else None, holgura_min=0.03,
                     n_recolocaciones=0, n_replanificaciones=1, n_recuperaciones=0, n_oscilaciones=0, choque_o_parada=0, choque_al_colocar=0,
                     abortado=0 if x else 1, motivo_fin="Cross" if x else "Abort (política)", categoria=None, excluido=False, motivo_exclusion=None)
            if c != "SIN":
                f["celda"] = c
            F_.append(f)
    return F_


def s132(filas, evaluacion):
    try:
        return IN.subconjuntos_132(filas, [f for f in filas if not f.get("excluido")], 20, evaluacion=evaluacion), None
    except SystemExit as e:
        return None, str(e)


ints = [int(c) for c in bien]
X0, e0 = s132(filas_132(ints), True)
fx = filas_132(ints); fx.append(dict(trial_id="t999", politica="B1", excluido=True, categoria="sin_episodio", motivo_exclusion="sin episodio"))
X1, e1 = s132(fx, True)
ok("I20.0 · subconjuntos_132 en una EVALUACIÓN con las 101 celdas (enteros, como las pone analiza_runtime): no para, 80 / 11 / 10; una "
   "excluida sin episodio (sin «celda») tampoco para y se cuenta en «n_excluidas_sin_celda»",
   e0 is None and X0["celdas_no_casan"] == [] and [X0["por_subconjunto"][i]["n_celdas_presentes"] for i in
                                                   ("posicion_no_vista", "sesgo_localizacion_no_visto", "rumbo_no_visto")] == [80, 11, 10]
   and e1 is None and X1["n_excluidas_sin_celda"] == 1 and X1["celdas_no_casan"] == [], (e0, e1))
p132 = {"vacío": s132(filas_132([c for c in ints if c not in SES["rumbo_no_visto"]]), True)[1],
        "float": s132(filas_132(ints[:-1] + [30.0]), True)[1], "None": s132(filas_132(ints[:-1] + [None]), True)[1],
        "texto «30.0»": s132(filas_132(ints[:-1] + ["30.0"]), True)[1], "no excluida sin celda": s132(filas_132(ints[:-1] + ["SIN"]), True)[1],
        "fuera (73)": s132(filas_132(ints + [73]), True)[1]}
ok("I20.1 · subconjuntos_132 en una EVALUACIÓN PARA (sale el informe) con: un subconjunto vacío, una celda float, None, «30.0», una fila NO "
   "excluida sin celda y una fuera de las listas",
   all(v and v.startswith("informe_fase8 PARA") and "EVALUACIÓN" in v for v in p132.values()) and "rumbo_no_visto: vacío" in p132["vacío"]
   and "NoneType" in p132["no excluida sin celda"], {k: (v or "NO PARA")[:150] for k, v in p132.items()})
Xp, epp = s132(filas_132(ints[:-1] + [30.0]), False)
ok("I20.2 · el mismo §13.2 en una PRUEBA no para: lo deja en «celdas_no_casan»",
   epp is None and len(Xp["celdas_no_casan"]) == 1 and "float 4" in Xp["celdas_no_casan"][0], epp or Xp["celdas_no_casan"])   # 4 políticas
src = open(os.path.join(R, "informe_fase8.py"), encoding="utf-8").read()
ok("I20.3 · main() pasa el tipo del acta a cuenta (y cuenta a subconjuntos_132 con evaluacion = tipo «evaluacion»)",
   'R = cuenta(filas, pols, a.n_boot, tipo=A["tipo"])' in src and 'subconjuntos_132(filas, C, n_boot, evaluacion=tipo == "evaluacion")' in src)


def j131(por, nc="falta"):
    dec = ME.subconjuntos_8()
    X_ = dict(rotulo=dec["rotulo"], decision=dec["decision"], subconjuntos=dec["subconjuntos"], anchura_puerta=dec["anchura_puerta"],
              por_subconjunto={i: dict(n_celdas_presentes=k, n_ensayos=2 * k, lecturas={}) for i, k in por.items()})
    if nc != "falta":
        X_["celdas_no_casan"] = nc
    return dict(subconjuntos_8=X_, condiciones=[])


def s131(J, es_prueba):
    try:
        return IN.subconjuntos_131(J, es_prueba), None
    except SystemExit as e:
        return None, str(e)


lleno = {"posicion_no_vista": 80, "sesgo_localizacion_no_visto": 11, "rumbo_no_visto": 10}
r_ok, e_ok = s131(j131(lleno, []), False)
r_fa, e_fa = s131(j131(lleno), False)
r_al, e_al = s131(j131(lleno, ["1 filas con una celda que no casa (…)"]), False)
r_ce, e_ce = s131(j131(dict(lleno, rumbo_no_visto=0), []), False)
r_pr, e_pr = s131(j131(dict(lleno, rumbo_no_visto=0)), True)
ok("I20.4 · subconjuntos_131 (la salida del conductor) en una EVALUACIÓN: bien → pasa; sin «celdas_no_casan» (conductor anterior), con "
   "algo, o con un subconjunto con 0 celdas → PARA; en una PRUEBA, eso mismo no para",
   e_ok is None and r_ok["celdas_no_casan"] == [] and e_fa and "anterior a la ronda 20" in e_fa and e_al and "no casa" in e_al
   and e_ce and "rumbo_no_visto: vacío" in e_ce and e_pr is None, (e_ok, e_fa, e_al, e_ce, e_pr))
out = []
I = dict(resultado=dict(subconjuntos_8=X0), politicas=["B1", "C2", "C2.5", "C3"], seccion_13_1=dict(subconjuntos_8=r_ok, condiciones=[]))
IN.texto_8(I, out.append, lambda i: None)
t = "\n".join(out)
out2 = []
IN.texto_8(dict(resultado=dict(subconjuntos_8=Xp), politicas=["B1"], seccion_13_1=None), out2.append, lambda i: None)
t2 = "\n".join(out2)
ok("I20.5 · texto_8 imprime «celdas que no casan (§13.2)» y «(§13.1)»: «ninguna …» cuando todo casa, y el motivo en una prueba que no casa",
   "celdas que no casan (§13.2): ninguna" in t and "celdas que no casan (§13.1): ninguna" in t
   and "celdas que no casan (§13.2): 4 filas con una celda que no casa" in t2 and "(§13.1)" not in t2, (t[-500:], t2[-300:]))

# ------------------------------------------------------------------------------------------------ K20
s131src = open(os.path.join(F["D4"], "evalua_131.py"), encoding="utf-8").read()
ok("K20.0 · el conductor llama a descriptivo_131 con evaluacion = (tipo del acta «evaluacion»), convierte el ValueError en Para y copia "
   "«celdas_no_casan» a la salida",
   'evaluacion=A["tipo"] == "evaluacion") for lec in acp_por}' in s131src and "except ValueError as e:\n            raise Para(str(e))" in s131src
   and '"anchura_puerta", "celdas_no_casan")' in s131src)
rec = {"lector_d4.py": E16.sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": E16.sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": E16.sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": E16.sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K20.1 · RECETA_EVAL (RONDA 20) = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol; el conductor ya no es el de "
   "la ronda 19 (bbd58eb2…)",
   rec == AC.RECETA_EVAL and not AC.RECETA_EVAL["evalua_131.py"].startswith("bbd58eb2"),
   {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})

# ------------------------------------------------------------------------------------------------ PROC20
P = open(F["PROC"], encoding="utf-8").read()
p0 = P.split("## 0 · Tablón")[1].split("## 1 ·")[0]; p9 = P.split("9. **Los bucles")[1].split("## 5 ·")[0]   # RONDA 21: dos bucles (D3′)
ok("PROC20.0 · paso 0: «--hasta 12h --exclusivo --ambito phd» (ya no 8h) y cómo prolongar con «tablon.py prolonga N»",
   "--hasta 12h --exclusivo --ambito phd" in p0 and "--hasta 8h" not in P and "prolonga N --hasta" in p0, p0[:600])
# RONDA 21 (D3′): el suelo de 25 620 s era el de UNA máquina con 4 bancos (D3, sustituida): la cuenta de ahora es la de plan_lazo.duracion
# con las dos máquinas, en el paso 0, y el paso 9 la cita. Sólo cambia la condición.
ok("PROC20.1 · (RONDA 21) la duración con su procedencia en el código (corre_rt.sh PAD_CERRADO, plan_lazo.duracion, --esc), ya con D3′: "
   "suelo ≈ 2 h 31 min (la A6000) y el de gpuedge 2 h 23 min; ya no el de 25 620 s",
   all(x in p0 for x in ("PAD_CERRADO", "corre_rt.sh", "plan_lazo.duracion", "--esc", "2 h 31 min", "2 h 23 min")) and "PAD_CERRADO" in p9
   and "25 620 s" not in P and "RONDA19.md` §4" not in P, p0[:900])
ok("PROC20.2 · m6: tras un corte se relanza la MISMA orden con «--bancos 4» (nunca con menos); m2: el tar se extrae dos veces en el mismo "
   "registro (listas en el paso 9 y abre en el 11) y eso es «una apertura» según la decisión 2",
   "--bancos" in p9 and "4 en gpuedge, 8 en la A6000" in p9 and "nunca" in p9 and "con menos" in p9 and "dos veces" in p9 and "lector_d4.py listas" in p9 and "lector_d4.py abre" in p9
   and "[D 2]" in p9 and "una por registro" in p9, p9[-1200:])
orden9 = re.search(r"nice -n 15 \$PY -B \$RT/bucle_rt\.py[^\n]*", P)
ok("PROC20.3 · la orden del bucle no cambia (la que lee el argparse): --maquina gpuedge --bancos 4 --etiqueta F8 --lotes D4",
   orden9 and orden9.group(0).startswith("nice -n 15 $PY -B $RT/bucle_rt.py --maquina gpuedge --bancos 4 --etiqueta F8 --lotes D4 --acta $ACTA --acta-sha $SHA"),   # RONDA 21: con nohup
   orden9.group(0) if orden9 else None)

# ------------------------------------------------------------------------------------------------ E20
def e20_sobre(o, ok):
    """E20.1 sobre la salida del E16 (la usa también el humo de gpuedge, que corre allí el E16 con sus rutas)."""
    I = (o or {}).get("I") or {}; txt = (o or {}).get("o") or ""
    X2 = (I.get("resultado") or {}).get("subconjuntos_8") or {}; S1 = ((I.get("seccion_13_1") or {}).get("subconjuntos_8") or {})
    ok("E20.1 · ese informe es de PRUEBA y no para: la D4 FALSA no cae en las listas, y lo dice en «celdas_no_casan» del §13.2 y del §13.1 "
       "y en el texto",
       I.get("acta_tipo") == "prueba" and X2.get("celdas_no_casan") and S1.get("celdas_no_casan")
       and "celdas que no casan (§13.2):" in txt and "celdas que no casan (§13.1):" in txt,
       (I.get("acta_tipo"), X2.get("celdas_no_casan"), S1.get("celdas_no_casan")))
    return txt


if os.environ.get("R20_SIN_E16") != "1":           # en el humo de gpuedge, R20_SIN_E16=1: allí el E16 lo corre el humo
    with tempfile.TemporaryDirectory(prefix="r20e_") as T:
        sub = []
        o = E16.e2e_c3(os.path.realpath(T), F, sys.executable, lambda n, c, d="": sub.append((n.split(" ")[0], bool(c), str(d)[:300])))
        ok("E20.0 · el E16 entero (E16.0–E16.12, H16.4) pasa con el código de la ronda 20 (%d de %d)" % (sum(c for _, c, _ in sub), len(sub)),
           sub and all(c for _, c, _ in sub), [(n, d) for n, c, d in sub if not c])
        txt = e20_sobre(o, ok)
        if os.environ.get("R20_INFORME") and txt:
            open(os.environ["R20_INFORME"], "w").write(txt)
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
