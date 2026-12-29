#!/usr/bin/env python3
"""Batería de la RONDA 23 (28-nov-2026; runtime_humo/RONDA23.md) en el Mac y en gpuedge, sin ROS, sin red, sin docker y sin modelos de
lenguaje. Todo inventado, en temporales que se borran. Lo nuevo es lo de REVISION_RONDA22 (G1 y los menores m-a, m-c, m-10):
  G23  · el bloque del paso 5 del procedimiento lleva los DOCE --banco (rvg_1…rvg_4 y rva_1…rva_8, los de rt/acta.FASE8_MAQUINAS_EVAL, en
         ese orden); escribe_acta pasa el acta por rt/acta.comprueba_cargada (lo que mira lee) ANTES de escribirla, escribe con «x», y si
         lee la rechaza después, la BORRA y PARA; lee llama a comprueba_cargada.
  P5   · el bloque del paso 5 SACADO DEL .md y ejecutado con bash (entrada /dev/null), con el bloque de variables del .md (sólo cambian A, V
         y PY, que apuntan al mundo), en un MUNDO DE EVALUACIÓN DE PRUEBA con la forma del procedimiento: $A con los doce bancos de verdad
         por su nombre, $RT, $V y $L. El rt/acta.py del mundo es el de verdad más el bloque de valores del material que no se copia
         (ensayo15.marca_mundo); FASE8_MAQUINAS_EVAL NO se toca (los doce de verdad).
           P5.0 · el bloque de la ronda 22 (sólo los cuatro rvg_K) → PARA y NO queda acta en $ACTA;
           P5.1 · el bloque TAL CUAL, al MISMO $ACTA → rc 0, el sha; rt/acta.lee del mundo la lee y tiene los doce bancos;
           P5.2 · con una lee que rechaza siempre (puesta en el rt/acta.py del mundo, firmado otra vez) → la escribe, la BORRA y PARA.
         En el Mac tres literales del bloque no pueden ser los de verdad: los sha de los mensajes de C2 y C3 (sus preparaciones no se copian)
         y el python de la etiqueta (/usr/bin/python3 del Mac no es el de gpuedge). Se sustituyen, uno a uno, y se dicen. En gpuedge, con
         R23_P5 = {"mensajes_C2": RUTA, "mensajes_C3": RUTA} (los dos mensajes.json de la recogida, copiados byte a byte al mundo) y el
         /usr/bin/python3 de verdad, el bloque va TAL CUAL: sin ninguna sustitución.
  MA   · m-a: todo «ssh $AX» de un bloque bash del procedimiento lleva -n; y por la entrada (bash -s) con un ssh de PRUEBA que, sin -n, se
         come la entrada como el de verdad: con los bloques 8b, 9b, 9c y 9d de ahora corren todas las líneas; quitándoles el -n (la forma de
         la ronda 22), no.
  MC   · m-c: el texto de lo que se toca en los rva_K = lo que escribe el banco (bucle_rt.ESCRIBE_BANCO y bucle.lock) más su código.
  PDP  · las decisiones de Adrián que el agente principal deja en pie por defecto, en el procedimiento, dichas como tales.
  DEC23 · m-10: el fichero literal c92927b7…48a3 = rt/acta.DECISIONES_LITERAL = rt/metricas.DECISIONES_LITERAL_SHA; el «texto» de D3′ es su
         viñeta nueva, letra por letra; su «fuente» cita la hora de la viñeta (11:28) y no la de la cabecera.
  K23  · RECETA_EVAL = el disco (no cambia en esta ronda).
  python3 -B pruebas/prueba_ronda23.py [RUNTIME]     (con el python de c25/.venv: numpy, scipy, sklearn y joblib)
"""
import copy, hashlib, json, os, random, re, shutil, stat, subprocess, sys, tempfile

R = os.path.abspath(sys.argv[1]) if len(sys.argv) > 1 else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI); sys.path.insert(0, R)
import mundo_r11 as MW         # noqa: E402
import ensayo13 as E13         # noqa: E402
import ensayo15 as E15         # noqa: E402
RES = []
X = MW.rutas(R)
LLM = os.path.normpath(os.path.join(R, "..", "llm"))
F = dict(RT=R, D4=os.path.normpath(os.path.join(R, "..", "d4")), C25=os.path.normpath(os.path.join(R, "..", "c25")),
         COMUN=os.path.normpath(os.path.join(R, "..", "comun")), LLM_COMUN=os.path.join(LLM, "llm_comun.py"),
         LLM_COMUN_VIEJO=os.path.join(LLM, "llm_comun.py.antes_20261128r"), LLM_PRUEBAS=os.path.join(LLM, "pruebas"),
         J_DIR=os.path.dirname(X["J_V2"]), ESC=X["ESC_REAL"], ESC_C2=X["ESC_C2_REAL"], C2_SECA=X["C2_SECA"], VISTA=os.path.join(X["GV2"], "vista_politica.py"),
         PROC=os.path.join(R, "PROCEDIMIENTO_ACTA.md"), REVISADOS=os.path.join(R, "revisados.json"), PY_ETIQUETA=None,
         DEC=os.path.join(R, "DECISIONES_LITERAL_ANCLA.md"))
F.update(json.loads(os.environ.get("R21_F") or "{}"))   # el humo de gpuedge da allí sus rutas; en el Mac, nada
P5R = json.loads(os.environ.get("R23_P5") or "{}")     # gpuedge: los dos mensajes.json de verdad, para el bloque TAL CUAL
DEC_SHA23 = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # RONDA 24 (sólo el DATO): el fichero con la sección del modelo externo y la regla B (el de la ronda 23 era c92927b7…48a3)
BANCOS12 = tuple(["rvg_%d" % k for k in range(1, 5)] + ["rva_%d" % k for k in range(1, 9)])


def ok(nombre, cond, det=""):
    RES.append(bool(cond)); print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(det)[:900] if det and not cond else ""), flush=True)


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


from rt import acta as AC       # noqa: E402
from rt import metricas as ME   # noqa: E402
PR_ = open(F["PROC"], encoding="utf-8").read()


def bloques_bash(t):
    """[(número de línea del «```bash», texto)] de los bloques bash del procedimiento."""
    L = t.splitlines(); out = []; i = 0
    while i < len(L):
        if L[i].strip() == "```bash":
            j = i + 1
            while j < len(L) and L[j].strip() != "```":
                j += 1
            out.append((i + 1, "\n".join(L[i + 1:j]) + "\n")); i = j
        i += 1
    return out


def bloque_con(t, marca):
    b = [x for _, x in bloques_bash(t) if marca in x]
    return b[0] if len(b) == 1 else None


def ejecutable(r, c):
    open(r, "w").write(c); os.chmod(r, 0o755); return r


# ------------------------------------------------------------------------------------------------ DEC23 (m-10)
L_ = open(F["DEC"], encoding="utf-8").read().splitlines()
vin = [l[2:].strip() for l in L_ if l.startswith("- D3′")]
P = {d["id"]: d for d in AC.POSTERIORES_EVAL}; d3 = P["D3′"]
ok("DEC23.0 · el fichero literal tiene el sha medido (RONDA 24: 5d85a41f…9c74); rt/acta y rt/metricas lo fijan igual; toda fuente "
   "lo nombra", sha(F["DEC"]) == DEC_SHA23 and AC.DECISIONES_LITERAL["sha256"] == DEC_SHA23 and ME.DECISIONES_LITERAL_SHA == DEC_SHA23
   and all(DEC_SHA23 in d["fuente"] for d in AC.DECISIONES_EVAL + AC.POSTERIORES_EVAL), (sha(F["DEC"]), AC.DECISIONES_LITERAL))
ok("DEC23.1 · el «texto» de D3′ es, letra por letra, su viñeta nueva (con «añadida aquí por el agente principal hacia las 11:28 CET, no a "
   "las 09:32 de la cabecera de esta sección»)", len(vin) == 1 and d3["texto"] == vin[0]
   and "añadida aquí por el agente principal hacia las 11:28 CET, no a las 09:32 de la cabecera de esta sección" in d3["texto"], (vin, d3["texto"]))
ok("DEC23.2 · la «fuente» de D3′ cita la viñeta («hacia las 11:28 CET, no a las 09:32 de la cabecera …») y ya no «11:25–11:28»; sigue "
   "diciendo que es de Adrián (11:25, «dale») y que NO es palabra de Renxi",
   "«hacia las 11:28 CET, no a las 09:32 de la cabecera de esta sección»" in d3["fuente"] and "11:25–11:28" not in d3["fuente"]
   and "11:25" in d3["fuente"] and "«dale»" in d3["fuente"] and "NO es palabra de Renxi" in d3["fuente"]
   and d3["autor"] == "Adrián 2026-11-28 11:25", d3["fuente"])
viejo = "2f037b800ea5cd508ce9d90e4f8542a1628b5dd7adc39dab30c49c47a3781a5a"
ok("DEC23.3 · el sha viejo entero (2f037b80…1a5a) ya no está en rt/acta.py ni en rt/metricas.py (sólo como historia, cortado)",
   viejo not in open(os.path.join(R, "rt", "acta.py"), encoding="utf-8").read()
   and viejo not in open(os.path.join(R, "rt", "metricas.py"), encoding="utf-8").read(), "")

# ------------------------------------------------------------------------------------------------ G23 (el código)
se = open(os.path.join(R, "escribe_acta.py"), encoding="utf-8").read(); sa = open(os.path.join(R, "rt", "acta.py"), encoding="utf-8").read()
i_pre, i_esc = se.find("AC.comprueba_cargada(A_, a.salida)"), se.find('json.dump(A, open(a.salida, "x")')
i_lee, i_rm = se.find("A2 = AC.lee(a.salida, s)"), se.find("os.remove(a.salida)\n        para(\"recién escrita, la puerta de lectura la rechaza")
ok("G23.0 · escribe_acta: comprueba_cargada sobre el acta rehecha desde su JSON ANTES de escribir; escribe con «x»; si lee la rechaza después, "
   "la BORRA y PARA (ya no queda un acta que no se lee)", 0 < i_pre < i_esc < i_lee < i_rm and 'json.dump(A, open(a.salida, "w")' not in se
   and "A_ = json.loads(json.dumps(A, ensure_ascii=False))" in se, (i_pre, i_esc, i_lee, i_rm))
ok("G23.1 · rt/acta.lee llama a comprueba_cargada (las mismas comprobaciones de siempre, fase 8 incluida, en una función)",
   "    comprueba_cargada(A, ruta)" in sa and "def comprueba_cargada(A, ruta):" in sa
   and sa.index("def comprueba_cargada(A, ruta):") < sa.index('("fase8_maquinas", comprueba_fase8_maquinas)'), "")
b5 = bloque_con(PR_, "escribe_acta.py --salida $ACTA --tipo evaluacion") or ""
bs = re.findall(r"--banco \$A/(\S+)", b5)
F8 = AC.FASE8_MAQUINAS_EVAL
ok("G23.2 · el bloque del paso 5 lleva los DOCE --banco, en el orden de FASE8_MAQUINAS_EVAL (rvg_1…rvg_4, rva_1…rva_8)",
   bs == F8["gpuedge"]["bancos"] + F8["a6000"]["bancos"] and len(bs) == 12, bs)
ok("G23.3 · el texto del paso 5 dice que si la orden PARA no queda nada escrito y que se relanza la misma orden con el mismo $ACTA",
   "**Si esta orden PARA, no queda nada escrito**" in PR_ and "la misma orden, con el mismo `$ACTA`" in PR_ and "rt/acta.comprueba_cargada" in PR_, "")

# ------------------------------------------------------------------------------------------------ MC (m-c) y PDP
ok("MC23.0 · (m-c) lo que se toca en los rva_K: su código (corre_rt.sh, cola_rt.sh) y rt/, rt_D4_sellado/, rt_prueba/, params/ y bucle.lock "
   "(= bucle_rt.ESCRIBE_BANCO + el cerrojo, montajes_banco); ya no la lista corta de la ronda 22",
   "`rt/`, `rt_D4_sellado/`, `rt_prueba/`, `params/` y `bucle.lock`, que el bucle crea en el anfitrión si no están" in PR_
   and "`bucle_rt.montajes_banco`" in PR_ and "(`rt_D4_sellado/`, `bucle.lock` y el código del banco)" not in PR_
   and "ESCRIBE_BANCO = (\"rt\", \"rt_D4_sellado\", \"rt_prueba\", \"params\")" in open(os.path.join(R, "bucle_rt.py"), encoding="utf-8").read(), "")
ok("PDP23.0 · el procedimiento marca las decisiones de Adrián que el agente principal deja en pie POR DEFECTO ([PDP]): LANG, celdas, mitad "
   "de bancos con 12 h, m1 dentro del testigo, m5–m9; dice que no son palabra de Adrián y que se para en el paso 6 si no las quiere",
   all(x in PR_ for x in ("**[PDP LANG]**", "**[PDP celdas]**", "**[PDP mitad]**", "**[PDP m1]**", "**[PDP m5–m9]**", "**No son palabra de Adrián.**",
                           "**no es palabra de Adrián**", "**se para en el\npaso 6**", "Que gpuedge deje `en_US.UTF-8` es **[PDP LANG]**")), "")

# ------------------------------------------------------------------------------------------------ MA (m-a)
sin_n = [(n, l) for n, b in bloques_bash(PR_) for l in b.splitlines() if re.search(r"\bssh\b", l) and "$AX" in l and not re.search(r"\bssh -n\b", l)]
ok("MA23.0 · (m-a) todo «ssh … $AX» de un bloque bash del procedimiento lleva -n (también la comprobación de AX)", not sin_n
   and "ssh -n -o BatchMode=yes -o StrictHostKeyChecking=yes $AX hostname" in PR_, sin_n)
T = tempfile.mkdtemp(prefix="r23_")
try:
    S = os.path.join(T, "stub"); os.makedirs(S); LOG = os.path.join(T, "llamadas.log")
    ejecutable(os.path.join(S, "ssh"), '#!/bin/sh\nn=0\nfor x in "$@"; do [ "$x" = "-n" ] && n=1; done\necho "ssh n=$n" >> "$R23_LOG"\n'
                                       '[ $n = 1 ] || cat > /dev/null\nexit 0\n')     # como el de verdad: sin -n, lee la entrada hasta el final
    for c in ("scp", "rsync", "nice"):
        ejecutable(os.path.join(S, c), '#!/bin/sh\necho "%s" >> "$R23_LOG"\nexit 0\n' % c)
    ejecutable(os.path.join(S, "sha256sum"), '#!/bin/sh\necho "sha256sum" >> "$R23_LOG"\nfor f in "$@"; do echo "%s  $f"; done\n' % ("0" * 64))
    pre = ("export PATH=%s:$PATH R23_LOG=%s\nA=%s/a; RT=$A/rt_runtime; PY=python3; AX=icra@192.0.2.1; PA=/usr/bin/python3.10; "
           "PV=venv_c25/bin/python; ACTA=$A/actas/acta_evaluacion.json; SHA=%s\n" % (S, LOG, T, "a" * 64))
    res_ma = {}
    for et, marca in (("8b", "despliega_a6000.py lista"), ("9b", "lector_d4.py exporta"), ("9c", "bucle_rt.py --maquina a6000"),
                      ("9d", "devuelve_a6000.py empaqueta")):
        b = bloque_con(PR_, marca) or ""
        b = b.replace("/tmp/despliegue_rutas.txt", os.path.join(T, "despliegue_rutas.txt"))   # sustitución declarada: no escribir en /tmp
        for forma, txt in (("ahora", b), ("ronda22", b.replace("ssh -n $AX", "ssh $AX"))):
            if os.path.exists(LOG):
                os.remove(LOG)
            o = subprocess.run(["bash", "-s"], input=pre + txt + 'echo FIN_DEL_BLOQUE >> "$R23_LOG"\n', capture_output=True, text=True, timeout=60)
            lg = open(LOG).read().splitlines() if os.path.exists(LOG) else []
            res_ma[(et, forma)] = dict(n_ssh=txt.count("ssh -n $AX") + txt.count("ssh $AX"), ssh_n1=lg.count("ssh n=1"), ssh_n0=lg.count("ssh n=0"),
                                       fin="FIN_DEL_BLOQUE" in lg, lineas=len(lg))
    ahora_bien = all(v["fin"] and v["ssh_n0"] == 0 and v["ssh_n1"] == v["n_ssh"] > 0 for (e, f), v in res_ma.items() if f == "ahora")
    r22_mal = all(not v["fin"] for (e, f), v in res_ma.items() if f == "ronda22")
    ok("MA23.1 · (m-a) por la entrada (bash -s), con un ssh de prueba que sin -n se come la entrada: los bloques 8b, 9b, 9c y 9d de ahora corren "
       "ENTEROS (cada ssh con -n, y la línea de después del bloque también); sin el -n (la forma de la ronda 22), el primer ssh se come lo que "
       "sigue en los cuatro", ahora_bien and r22_mal and len(res_ma) == 8, res_ma)
finally:
    shutil.rmtree(T, ignore_errors=True)


# ------------------------------------------------------------------------------------------------ P5 (el bloque del paso 5, ejecutado)
def mundo_paso5(T):
    """El mundo de evaluación con la forma del procedimiento. Devuelve W (para ensayo15.marca_mundo) y las rutas A, RT, V, L."""
    W = E13.mundo(T, "prep_20261124_ajuste", F, bancos=BANCOS12); A, RT = W["td"], W["D"]
    V = os.path.join(T, "sesion_2026-11-26_recogida_v2"); L = os.path.join(V, "c2c3_local")
    for x in ("escribe_acta.py", "congela.py", "politica_de_trabajo.py"):
        shutil.copy(os.path.join(F["RT"], x), os.path.join(RT, x))
    shutil.copyfile(F["REVISADOS"], os.path.join(RT, "revisados.json")); shutil.copyfile(F["PROC"], os.path.join(RT, "PROCEDIMIENTO_ACTA.md"))
    E15.escribe_json(os.path.join(RT, "memo_holguras_nav.json"), {"nota": "memo inventado del mundo de la ronda 23"})
    shutil.copyfile(F["LLM_COMUN_VIEJO"], os.path.join(A, "llm", E15.ANTES))     # RONDA 24: el de antes de la regla B (fcd36798…)
    sys.path.insert(0, F["LLM_PRUEBAS"]); SL = E15._mod("sintetico_r23", os.path.join(F["LLM_PRUEBAS"], "sintetico.py"))
    Lv = E15._mod("llm_comun_viejo_r23", F["LLM_COMUN_VIEJO"]); Ln = E15._mod("llm_comun_nuevo_r23", F["LLM_COMUN"])
    rng = random.Random(20261128)
    CF = E15._mod("config_r23", os.path.join(RT, "rt", "config.py"))
    filas = [dict(id="r23A%03d" % i, est_d=round(rng.uniform(0.46, 0.80), 4), est_l=round(rng.uniform(-0.18, 0.18), 4),
                  est_theta=round(rng.uniform(-17, 17), 3), cov_xx=rng.uniform(1e-4, 2e-3), cov_xy=0.0, cov_yy=rng.uniform(1e-4, 2e-3),
                  cov_yawyaw=rng.uniform(1e-4, 3e-3), left_clearance=0.05, right_clearance=0.05, success_label=bool(i % 2), failure_category=None)
             for i in range(40)]
    vista = E15.escribe(os.path.join(V, "vistas", "vista_D2-A.jsonl"), "".join(json.dumps(r) + "\n" for r in filas))
    rh = CF.rangos_desde_vista(filas, pct=99.0)
    E15.escribe_json(os.path.join(RT, "rango_D2A_p99.json"), dict(rango=rh["rango"]))
    cfg = json.load(open(os.path.join(F["RT"], "config_runtime_p99_D2A.json"), encoding="utf-8"))
    cfg.update(sigma_pos_max=rh["sigma_pos_max"], sigma_yaw_max=rh["sigma_yaw_max"],
               guarda_incertidumbre_origen="ronda 23: p99 de la vista inventada %s" % sha(vista))
    cfgf = E15.escribe_json(os.path.join(RT, "config_runtime_p99_D2A.json"), cfg)
    ve = CF.valores(json.load(open(cfgf, encoding="utf-8")))
    sh_ef = hashlib.sha256(json.dumps(ve, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    aut = E15.escribe(os.path.join(T, "autorizaciones", "AUTORIZACION_R23.txt"), "inventada por la ronda 23: no es de Adrián\n")
    P2 = os.path.join(V, "c2_preparado", "prep_C2_v2"); P3 = os.path.join(L, "recorte_C3", "prep_C3_recorte")
    caja = {"est_d": [0.46, 0.80], "est_l": [-0.18, 0.18], "est_theta": [-17.0, 17.0]}
    for P_, c, k in ((P2, "C2", "mensajes_C2"), (P3, "C3", "mensajes_C3")):
        os.makedirs(P_, exist_ok=True)
        if P5R.get(k):
            shutil.copyfile(P5R[k], os.path.join(P_, "mensajes.json"))                      # gpuedge: el de verdad, byte a byte (no se abre)
        else:
            E15.escribe_json(os.path.join(P_, "mensajes.json"), [{"role": "user", "content": "mensajes inventados de %s (ronda 23)" % c}])
    E15.escribe_json(os.path.join(P2, "caja_probada.json"), caja)
    E15.escribe_json(os.path.join(P2, "manifiesto.json"), dict(cond="C2", ficheros={"mensajes.json": sha(os.path.join(P2, "mensajes.json")),
                                                                                  "caja_probada.json": sha(os.path.join(P2, "caja_probada.json"))}))
    m = SL.ccm(random.Random(424242))
    m["source"] = {"c25_model_sha256": "inventado", "d2a_view_sha256": "inventado", "threshold": 0.5, "threshold_rule": "mapa inventado"}
    m["notes"] = ["mapa inventado de la ronda 23"]
    ccm = E15.escribe(os.path.join(V, "c3_preparado", "ccm_entrada_v2.json"), json.dumps(m))
    E15.escribe_json(os.path.join(P3, "manifiesto.json"), dict(cond="C3", ficheros={"mensajes.json": sha(os.path.join(P3, "mensajes.json"))},
                                                               ccm=dict(sha256=sha(ccm))))
    t2 = {k: json.dumps(SL.c2_buena(dl)) for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    t3 = {k: json.dumps(SL.c3_buena(dl)) for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    # RONDA 24: las corridas donde las busca hoy el bloque ($K = $V/c2c3_mantle/kimi-k2.5/real); la C2 «validada» con el llm_comun
    # desplegado (la regla B) y la C3 con el de antes; los dos históricos (la C3 de gpt-oss y la C2 de Kimi K2.5), copias byte a byte
    MT = os.path.join(V, "c2c3_mantle"); K = os.path.join(MT, "kimi-k2.5", "real")
    pol2 = E15.corrida_inventada(os.path.join(K, "C2", "corridas", "C2_E0"), "C2", P2, Ln, t2, E15.V_NUEVO, aut, caja=caja)
    pol3 = E15.corrida_inventada(os.path.join(K, "C3", "corridas", "C3_E0"), "C3", P3, Lv, t3, E15.V_VIEJO, aut, ccm=ccm)
    hist = os.path.join(L, "real", "C3", "escalera_C3_E1", "ESCALERA_C3.json"); os.makedirs(os.path.dirname(hist)); shutil.copyfile(F["ESC"], hist)
    hist2 = os.path.join(K, "C2", "escalera_C2_E1", "ESCALERA_C2.json"); os.makedirs(os.path.dirname(hist2)); shutil.copyfile(F["ESC_C2"], hist2)
    docs_m = [E15.escribe(os.path.join(MT, "DESVIACION_MANTLE.md"), "# papel inventado de la ronda 24\n"),
              E15.escribe(os.path.join(K, "INFORME_K25.md"), "# informe inventado de la ronda 24\n"),
              E15.escribe(os.path.join(MT, "regla_B", "DESVIACION_REGLA_B.md"), "# desviación inventada de la ronda 24\n"),
              E15.escribe(os.path.join(MT, "AUTORIZACION_ADRIAN_2026-11-28_regla_B.md"), "# autorización inventada: no es de Adrián\n"),
              E15.escribe_json(os.path.join(K, "C2", "escalera_C2_reglaB", "ESCALERA_C2.json"),
                               dict(condicion="C2", veredicto="OK", prueba_sintetica=False, motivo="inventada",
                                    vigente=dict(escalon="E0", politica="politica_consenso_C2.json", sha256=sha(pol2)))),
              E15.escribe_json(os.path.join(K, "C3", "escalera_C3", "ESCALERA_C3.json"),
                               dict(condicion="C3", veredicto="OK", prueba_sintetica=False, motivo="inventada",
                                    vigente=dict(escalon="E0", politica="politica_consenso_C3.json", sha256=sha(pol3))))]
    docs = [E15.escribe(os.path.join(L, "recorte_C3", "DESVIACION_RECORTE_C3.md"), "# desviación inventada de la ronda 23\n"),
            E15.escribe(os.path.join(L, "recorte_C3", "real", "INFORME_C3_RECORTE.md"), "# informe inventado de la ronda 23\n"),
            E15.escribe_json(os.path.join(L, "recorte_C3", "real", "C3", "escalera_C3", "ESCALERA_C3.json"),
                             dict(condicion="C3", veredicto="OK", prueba_sintetica=False, motivo="inventada",
                                  vigente=dict(escalon="E0", politica="politica_consenso_C3.json", sha256=sha(pol3))))]
    G = os.path.join(A, "rv_guiones")                                  # los seis guiones de la etiqueta, en rv_guiones (el bloque los toma de ahí)
    for n_ in E13.GUIONES:
        if not os.path.isfile(os.path.join(G, n_)):
            E15.escribe(os.path.join(G, n_), "# guion inventado %s (ronda 23)\n" % n_)
    pye = F.get("PY_ETIQUETA")
    W["pye_inventado"] = not pye
    if not pye:                                                        # Mac: un intérprete inventado que contesta las versiones
        os.makedirs(os.path.join(T, "py_etiqueta"))
        pye = ejecutable(os.path.join(T, "py_etiqueta", "python3"),
                         '#!/bin/sh\necho \'{"python": "3.10.12", "numpy": "1.21.5", "yaml": "5.4.1", "PIL": "9.0.1"}\'\n')
    W["pye"] = pye; W["py"] = sys.executable
    b1 = os.path.join(A, "rvg_1")
    mapas = {k: dict(yaml_sha256=sha(os.path.join(b1, y + ".yaml")), imagen_sha256=sha(os.path.join(b1, y + ".png")))
             for k, y in (("MUNDO_B1", "mapa_fino/mapa_25mm_vano"), ("MAPA_NAV", "mapa_robot/rbk_2026_09_17_16_23_20"))}
    W["valores_mundo"] = dict(VISTA_D2A_SHA=sha(vista), CONFIG_EVAL_SHA=sha(cfgf), CONFIG_EVAL_EFECTIVA_SHA=sh_ef,
                              PREP_V2_MENSAJES={"C2": sha(os.path.join(P2, "mensajes.json")), "C3": sha(os.path.join(P3, "mensajes.json"))},
                              POLITICAS_LLM_EVAL={"C2": sha(pol2), "C3": sha(pol3)},
                              DOCUMENTOS_C3_REGLA_A={os.path.basename(x): sha(x) for x in docs},
                              DOCUMENTOS_MODELO_EVAL={os.path.basename(x): sha(x) for x in docs_m},      # RONDA 24
                              GUIONES_D4_EVAL={n_: sha(os.path.join(G, n_)) for n_ in E13.GUIONES}, MAPAS_D4_EVAL=mapas)
    W["valores_mundo_cfg"] = dict(sigma_pos_max=rh["sigma_pos_max"], sigma_yaw_max=rh["sigma_yaw_max"])
    W["valores_mundo_modelo"] = dict(modelo=E15.MODELO_INVENTADO,                                           # RONDA 24: el de sus corridas
                                     config_base_sha256=sha(os.path.join(K, "C2", "corridas", "config_base_C2.json")))
    W.update(A=A, RT=RT, V=V, L=L, P2=P2, P3=P3)
    return W


def refirma(W):
    """El revisados.json del mundo, firmado otra vez con el rt/acta.py del mundo (como ensayo15.marca_mundo)."""
    rv = os.path.join(W["RT"], "revisados.json"); J = json.load(open(rv, encoding="utf-8"))
    J["revisados"]["rt/acta.py"] = sha(os.path.join(W["RT"], "rt", "acta.py")); json.dump(J, open(rv, "w", encoding="utf-8"), indent=1, sort_keys=True)


def corre_bloque(W, bloque, acta=None):
    """El bloque de variables del .md (A, V y PY al mundo; lo demás tal cual) y el bloque, con bash y la entrada en /dev/null."""
    vb = bloque_con(PR_, "ACTA=$A/actas/acta_evaluacion.json") or ""
    cam = {"A=$HOME/summit_sesiones/prep_20261124_ajuste": "A=%s" % W["A"], "PY=$A/venv_c25/bin/python": "PY=%s" % sys.executable,
           "V=$HOME/summit_sesiones/sesion_2026-11-26_recogida_v2": "V=%s" % W["V"]}
    for a, b in cam.items():
        assert vb.count(a) == 1, a
        vb = vb.replace(a, b, 1)
    txt = vb + ("ACTA=%s\n" % acta if acta else "") + bloque
    f = os.path.join(os.path.dirname(W["A"]), "paso5_%s.sh" % ("x" if acta else "a")); open(f, "w").write(txt)
    o = subprocess.run(["bash", f], stdin=subprocess.DEVNULL, capture_output=True, text=True, env=E13.ENV, cwd=W["A"], timeout=900)
    m = re.search(r"escrita \S+ · sha256 ([0-9a-f]{64})", o.stdout)
    return o.returncode, o.stdout, o.stderr, (m.group(1) if m else None)


T = tempfile.mkdtemp(prefix="r23p5_")
try:
    W = mundo_paso5(os.path.realpath(T))
    cambiados = E15.marca_mundo(W)
    ok("P5.prep · el mundo de evaluación de prueba: los doce bancos de verdad por su nombre; en SU rt/acta.py sólo cambian valores del material "
       "que no se copia, y NO FASE8_MAQUINAS_EVAL: %s" % sorted(cambiados),
       "FASE8_MAQUINAS_EVAL" not in cambiados and set(cambiados) <= {"VISTA_D2A_SHA", "CONFIG_EVAL_SHA", "CONFIG_EVAL_EFECTIVA_SHA",
                                                                       "CONFIG_EVAL_VALORES", "PREP_V2_MENSAJES", "POLITICAS_LLM_EVAL",
                                                                       "DOCUMENTOS_C3_REGLA_A", "GUIONES_D4_EVAL", "MAPAS_D4_EVAL", "INTERPRETE_D4_EVAL",
                                                                       "DOCUMENTOS_MODELO_EVAL", "MODELO_EXTERNO_EVAL"}   # RONDA 24
       and sorted(os.path.basename(b) for b in W["bancos"]) == sorted(BANCOS12), sorted(cambiados))
    b5w = bloque_con(open(os.path.join(W["RT"], "PROCEDIMIENTO_ACTA.md"), encoding="utf-8").read(), "escribe_acta.py --salida $ACTA --tipo evaluacion")
    subs = []                                                          # las sustituciones de literales, una a una (en gpuedge, ninguna)
    lit = {"mensajes_C2": ("--mensajes-sha C2=" + AC.PREP_V2_MENSAJES["C2"], "--mensajes-sha C2=" + sha(os.path.join(W["P2"], "mensajes.json"))),
           "mensajes_C3": ("--mensajes-sha C3=" + AC.PREP_V2_MENSAJES["C3"], "--mensajes-sha C3=" + sha(os.path.join(W["P3"], "mensajes.json"))),
           "python": ("--d4-etiqueta-python /usr/bin/python3", "--d4-etiqueta-python " + W["pye"])}
    b_ok = b5w
    for k, (a, b) in lit.items():
        if a != b:
            assert b_ok.count(a) == 1, k
            b_ok = b_ok.replace(a, b, 1); subs.append(k)
    tal_cual = not subs
    print("P5 · sustituciones de literales del bloque: %s" % (subs or "NINGUNA (el bloque, tal cual)"), flush=True)
    b22 = re.sub(r" --banco \$A/rva_\d", "", b_ok)
    ACTA = os.path.join(W["A"], "actas", "acta_evaluacion.json")
    rc0, o0, e0, s0 = corre_bloque(W, b22)
    ok("P5.0 · el bloque de la ronda 22 (sólo los cuatro rvg_K, %d --banco) → PARA antes de escribir (fase 8: no son los doce) y NO queda "
       "acta en $ACTA" % b22.count("--banco "),
       rc0 != 0 and s0 is None and not os.path.exists(ACTA) and "fase 8 (D3′)" in e0 and "no se escribe nada" in e0 and b22.count("--banco ") == 4,
       (rc0, E13.ult(e0, 700)))
    rc1, o1, e1, s1 = corre_bloque(W, b_ok)
    lee1 = E15.py_en(W, "import json; from rt import acta as AC; A = AC.lee(sys.argv[1], sys.argv[2]); "
                        "print(json.dumps(dict(tipo=A['tipo'], f8=AC.comprueba_fase8_maquinas(A), bancos=sorted(__import__('os').path.basename(b) for b in A['bancos']))))",
                     ACTA, s1 or "0" * 64)
    li = json.loads(lee1[1].strip().splitlines()[-1]) if lee1[0] == 0 and lee1[1].strip() else {}
    ok("P5.1 · el bloque del paso 5 %s, al MISMO $ACTA de P5.0 → rc 0 y el sha; rt/acta.lee del mundo la lee (evaluación, fase 8 sin motivos, "
       "los doce bancos)" % ("TAL CUAL" if tal_cual else "(con las sustituciones de arriba)"),
       rc1 == 0 and bool(s1) and os.path.isfile(ACTA) and sha(ACTA) == s1 and li.get("tipo") == "evaluacion" and li.get("f8") == []
       and li.get("bancos") == sorted(BANCOS12), (rc1, E13.ult(e1, 900), lee1[2][-500:]))
    # P5.2 · una lee que rechaza siempre (comprueba_cargada, la de antes de escribir, no se toca): la escribe, la BORRA y PARA
    ra = os.path.join(W["RT"], "rt", "acta.py")
    open(ra, "a", encoding="utf-8").write("\n\n# RONDA 23 · P5.2 (pruebas/prueba_ronda23.py): ESTE rt/acta.py NO ES EL DE VERDAD: lee rechaza siempre\n"
                                          "def lee(ruta, sha_tecleado):\n    raise Rechazo(\"P5.2: lee forzada a rechazar por la prueba de la ronda 23\")\n")
    refirma(W)
    ACTA2 = os.path.join(W["A"], "actas", "acta_p52.json")
    rc2, o2, e2, s2 = corre_bloque(W, b_ok, acta=ACTA2)
    ok("P5.2 · con una lee que rechaza DESPUÉS de escribir (la de antes, comprueba_cargada, pasa) → la BORRA y PARA; no queda acta",
       rc2 != 0 and s2 is None and not os.path.exists(ACTA2) and "se ha BORRADO" in e2 and "P5.2: lee forzada" in e2, (rc2, E13.ult(e2, 600)))
    quedan = sorted(os.listdir(os.path.join(W["A"], "actas")))
    ok("P5.3 · en actas/ del mundo sólo quedan MAPAS_ETIQUETA.json y el acta de P5.1", quedan == ["MAPAS_ETIQUETA.json", "acta_evaluacion.json"], quedan)
    if tal_cual:
        print("P5 · TAL CUAL: el bloque del .md ha corrido sin tocar una letra (gpuedge)", flush=True)
finally:
    shutil.rmtree(T, ignore_errors=True)
ok("P5.4 · el mundo de la prueba, borrado", not os.path.exists(T), T)

# ------------------------------------------------------------------------------------------------ K23
rec = {"lector_d4.py": sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": sha(os.path.join(R, "plan_lazo.py")),
       "config_d4.json": sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": sha(os.path.join(F["D4"], "evalua_131.py"))}
ok("K23.0 · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol (no cambia en la ronda 23)", rec == AC.RECETA_EVAL,
   {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
print(json.dumps(dict(pasan=sum(RES), de=len(RES))))
sys.exit(0 if all(RES) else 1)
