#!/usr/bin/env python3
"""RONDA 15 (27-nov-2026; runtime_humo/RONDA15.md) · lo de REVISION_RONDA14 G1–G4 y la C3 de la regla A, sobre mundos INVENTADOS.
Lo usan pruebas/prueba_ronda15.py (Mac) y el humo de gpuedge. Sin ROS, sin red, sin modelos de lenguaje: las «respuestas del
modelo» son las salidas inventadas de llm/pruebas/sintetico.py, y las corridas se escriben a mano con la forma de una real.

  EV · escribe_acta --tipo evaluacion DE PUNTA A PUNTA (G4) con: una corrida C2 inventada ENTERA (preparación, cinco llamadas, su
       validación, su consenso), comprobada por PR.corrida_v6 y validada con el llm_comun VIEJO (155d9fc0…, copia byte a byte); la
       C3 como política inventada validada con el llm_comun NUEVO (fcd36798…); la C3 fallida de la regla anterior como registro
       histórico (la copia byte a byte del ESCALERA real); los papeles de la regla A; las decisiones, las aclaraciones, el
       procedimiento y revisados.json. Después rt/acta.lee, congela.py y rt/carga.py ESTRICTO cargan C2 y C3.
       Para que un mundo inventado pueda ser «evaluación», su rt/acta.py lleva AL FINAL un bloque que vuelve a dar valor a las
       constantes que atan la evaluación al material real que no se copia (la vista D2-A, la configuración, los mensajes de las
       preparaciones, las políticas de las escaleras, los papeles de la regla A y, donde no casan, la etiqueta de D4). La lista
       sale impresa; EV.M comprueba que el rt/acta.py DE VERDAD rechaza esa misma acta por esos motivos y no por otros.
       NO se cambia lo que se prueba: LLM_COMUN_EQUIVALENTES, FALLIDAS_REVISADAS, RECETA_EVAL, C25_V2_SHA, DECISIONES y
       ACLARACIONES son las de verdad (los dos llm_comun, el ESCALERA y el C2.5 se copian byte a byte).
  N  · lo que tiene que PARAR: sin --llm-comun-validada; con otro fichero; C3 con el llm_comun viejo; --fallida C3 en una evaluación;
       sin --historica; el acta sin la validación declarada o con otra equivalencia; carga estricta con el llm_comun viejo cambiado.
  Q  · la equivalencia (rt/procedencia.equivalencia_llm) por sus dos lados: un byte en valida_c2, en DEFECTOS["consenso_k_de_n"] o una
       mutación de CODIGOS_C2 desde fuera → no idéntico; sólo DEFECTOS["c3_expansion"] cambiado → idéntico (otra equivalencia).
  DEC · las decisiones con el texto literal y las dos aclaraciones aparte; PROC · el procedimiento con todas las opciones obligatorias;
  L  · abre con el MISMO manifiesto PARA (A2) y retira desde otro lector PARA por la raíz (m1.2).
F = dict(RT, D4, C25, COMUN, LLM_COMUN (el nuevo), LLM_COMUN_VIEJO, LLM_PRUEBAS (llm/pruebas, por sintetico.py), J_DIR, ESC (ESCALERA
de la C3 de la regla anterior), VISTA, PROC (runtime/PROCEDIMIENTO_ACTA.md), REVISADOS, PY_ETIQUETA (None = un intérprete inventado),
GUIONES_ETIQUETA, MAPAS_SRC).

RONDA 24 (28-nov-2026; cambio de modelo externo y regla B de C2; runtime_humo/RONDA24.md) · EL ENSAYO SE DA LA VUELTA, porque la pareja
de llm_comun que existe hoy es la de C3 y no la de C2: el llm_comun DESPLEGADO es 91ef27af… (la regla B de C2) y el VIEJO es fcd36798…
(llm/llm_comun.py.antes_20261128r), con el que se validó la C3 de Kimi K2.5. Así que ahora la C2 inventada se valida con el NUEVO y la
C3 inventada con el VIEJO y se declara (--llm-comun-validada C3=…); N.3 es la C2 validada con el viejo (no hay pareja para C2); Q muta
valida_c3 y CODIGOS_C3; el histórico son DOS (la C3 fallida de gpt-oss y la C2 fallida de Kimi K2.5, copias byte a byte de los ESCALERA
reales: F["ESC"] y F["ESC_C2"]); y el mundo lleva además los seis papeles del modelo externo (inventados) y SU modelo y SU configuración
(los de las corridas inventadas), en el bloque de valores del mundo. Lo que se comprueba es lo mismo que antes, con C2 y C3 cambiadas."""
import hashlib, importlib.util, json, os, random, re, shutil, subprocess, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ensayo13 as E13   # noqa: E402

# RONDA 24 (los DATOS): el llm_comun de antes de la regla B (con el que se validó la C3) y el desplegado (la regla B de C2); y el nombre
# con que el viejo se guarda al lado del desplegado. Hasta la ronda 23 eran 155d9fc0… (viejo, la C2 de gpt-oss), fcd36798… (nuevo) y
# llm_comun.py.antes_20261127g.
V_VIEJO = "fcd367986ce196b5b501b5a9b253344f5e6c25d428163c7684e38eab2a90e9f8"
V_NUEVO = "91ef27af9a0d31e7d08a51be22b377ed69fc3ac12dd53cb86363c6ff4b23dcb6"
ANTES = "llm_comun.py.antes_20261128r"
MODELO_INVENTADO = "modelo-inventado-e15"
# el texto que pegó el encargo de la ronda 15 como literal del ancla del vault (el ancla no se abre aquí)
# RONDA 16 (sólo DATOS, no lógica): el texto de runtime/DECISIONES_LITERAL_ANCLA.md (sha 83398294…ec4f6), copiado del ancla por el
# agente principal: comillas angulares en la 2 y la 5 y `revisados.json` en la 3. pruebas/ensayo16.py DEC.0 lo compara con ESE fichero.
TEXTOS_LITERALES = {"2": "«una vez» = una por registro, y el registro no se borra ni se mueve",
                    "3": "`revisados.json` lo escribe el revisor y lo firma Adrián (sha al vault)",
                    "4": "se acepta Python 3.10 en gpuedge frente al 3.11 de C2.5",
                    "5": "un fallo de la política cuenta como «no cruza»",
                    "6": "una exclusión en una política quita el ensayo de todas (denominador común), con línea secundaria que la "
                         "cuenta como no éxito"}
ACLARACIONES_LITERALES = {"A1": "un fallo al CARGAR la política es fallo del sistema, no «no cruza»",
                          "A2": "una segunda apertura con el mismo manifiesto en el mismo registro PARA"}
sha = E13.sha
# RONDA 17: el sha que dio el encargo para runtime/DECISIONES_LITERAL_ANCLA.md (lo usa DEC.0; constante del ensayo, no de rt/acta)
# RONDA 19 (sólo el DATO): el fichero lleva ahora D1–D3 (el agente principal, 28-nov 09:32); su sha, el del encargo de la ronda 19
DEC_SHA_ENCARGO = "5d85a41f20d0d5256dfd349d57c26c80617d5eaf42839d5ef1f26b8f1d529c74"   # RONDA 24 (sólo el DATO): el fichero con la sección del modelo externo y la regla B, medido en la ronda 24 (antes c92927b7…48a3)


def _cinco_literales(ruta):
    """RONDA 17: las líneas no vacías entre «Texto, tal cual» y «Decisiones posteriores» del fichero literal."""
    L = open(ruta, encoding="utf-8").read().splitlines()
    i = next((k for k, l in enumerate(L) if l.startswith("Texto, tal cual")), None)
    j = next((k for k, l in enumerate(L) if l.startswith("Decisiones posteriores")), None)
    return None if i is None or j is None else [l for l in L[i + 1:j] if l.strip()]


def _mod(nombre, ruta):
    from importlib.machinery import SourceFileLoader            # también para un .py.antes_* (sin extensión .py)
    ld = SourceFileLoader(nombre, ruta); sp = importlib.util.spec_from_loader(nombre, ld); m = importlib.util.module_from_spec(sp)
    ld.exec_module(m)
    return m


def escribe(r, c):
    os.makedirs(os.path.dirname(r), exist_ok=True)
    open(r, "w", encoding="utf-8").write(c)
    return r


def escribe_json(r, x, indent=1):
    return escribe(r, json.dumps(x, indent=indent, ensure_ascii=False) + "\n")


# ------------------------------------------------------------------------------------------------ el mundo de la evaluación
def corrida_inventada(Cd, cond, prep, L, objs_txt, llm_sha, aut, k=4, n=5, ccm=None, caja=None):
    """Una corrida con la FORMA de una real de corre_llm.py (lo que comprueba PR.corrida_v6), con las salidas inventadas `objs_txt`
    ({k: texto}); la política se calcula con el llm_comun L (el módulo con que «se validó»). Nada viene de ningún modelo."""
    os.makedirs(Cd, exist_ok=True)
    mf, msg = os.path.join(prep, "manifiesto.json"), os.path.join(prep, "mensajes.json")
    cb = escribe_json(os.path.join(os.path.dirname(Cd), "config_base_%s.json" % cond), {"modelo": MODELO_INVENTADO, "nota": "inventada"})
    cpl = {}
    for i in range(1, n + 1):
        f = escribe_json(os.path.join(Cd, "config", "config_llamada_%d.json" % i), {"seed": 2026112700 + i, "nota": "inventada"})
        cpl[os.path.basename(f)] = sha(f)
    res = []
    for i, t in sorted(objs_txt.items()):
        f = escribe(os.path.join(Cd, "llamada_%d.txt" % i), t)
        res.append(dict(k=i, codigo="OK", texto_sha256=sha(f)))
        escribe_json(os.path.join(Cd, "llamada_%d.json" % i), dict(modelo_coincide=True, texto_sha256=sha(f), modelo_devuelto=MODELO_INVENTADO))
    escribe_json(os.path.join(Cd, "corrida.json"), dict(cond=cond, modo="real", en_curso=False, n_llamadas=n,
                                                        autorizacion=dict(ruta=aut, sha256=sha(aut)), prep_manifiesto_sha256=sha(mf),
                                                        mensajes_sha256=sha(msg), config_base=dict(ruta=cb, sha256=sha(cb)),
                                                        configs_por_llamada=cpl, nota="corrida inventada por el ensayo 15; ninguna llamada"))
    escribe_json(os.path.join(Cd, "validacion.json"), dict(cond=cond, validas=sorted(objs_txt), resultados=res, llm_comun_sha256=llm_sha))
    objs = {i: L.parsea(t)[0] for i, t in objs_txt.items()}
    pj = L.ConsensoC2(objs, caja, k, n).a_json() if cond == "C2" else L.ConsensoC3(objs, L.carga_ccm(ccm)["rejilla_obj"], k, n).a_json()
    pol = escribe(os.path.join(Cd, "politica_consenso_%s.json" % cond), json.dumps(pj, indent=1, ensure_ascii=False) + "\n")
    escribe_json(os.path.join(Cd, "consenso.json"), dict(estado="OK", sha256=sha(pol), politica=os.path.basename(pol)))
    return pol


def mundo_eval(T, F, nombre="e15"):
    """El mundo de E13.mundo y, encima: escribe_acta/congela/revisados/procedimiento en su runtime, los dos llm_comun, una vista D2-A
    y una configuración inventadas y coherentes, las dos corridas y sus preparaciones, el histórico de C3 y los papeles de la regla A.
    Devuelve W con lo que hace falta y el bloque de valores del mundo que se añade a SU rt/acta.py."""
    W = E13.mundo(T, nombre, F); td, D = W["td"], W["D"]
    for x in ("escribe_acta.py", "congela.py", "politica_de_trabajo.py"):
        shutil.copy(os.path.join(F["RT"], x), os.path.join(D, x))
    shutil.copyfile(F["REVISADOS"], os.path.join(D, "revisados.json")); shutil.copyfile(F["PROC"], os.path.join(D, "PROCEDIMIENTO_ACTA.md"))
    shutil.copyfile(F["LLM_COMUN_VIEJO"], os.path.join(td, "llm", ANTES))
    sys.path.insert(0, F["LLM_PRUEBAS"]); SL = _mod("sintetico_e15", os.path.join(F["LLM_PRUEBAS"], "sintetico.py"))
    Lv = _mod("llm_comun_viejo_e15", F["LLM_COMUN_VIEJO"]); Ln = _mod("llm_comun_nuevo_e15", F["LLM_COMUN"])
    rng = random.Random(20261127)
    # la vista D2-A inventada, y de ella el rango y la configuración (rangos_desde_vista, el mismo procedimiento)
    CF = _mod("config_e15", os.path.join(D, "rt", "config.py"))
    filas = []
    for i in range(40):
        filas.append(dict(id="e15A%03d" % i, est_d=round(rng.uniform(0.46, 0.80), 4), est_l=round(rng.uniform(-0.18, 0.18), 4),
                          est_theta=round(rng.uniform(-17, 17), 3), cov_xx=rng.uniform(1e-4, 2e-3), cov_xy=0.0, cov_yy=rng.uniform(1e-4, 2e-3),
                          cov_yawyaw=rng.uniform(1e-4, 3e-3), left_clearance=0.05, right_clearance=0.05, success_label=bool(i % 2), failure_category=None))
    vista = escribe(os.path.join(td, "vistas", "vista_D2-A.jsonl"), "".join(json.dumps(r) + "\n" for r in filas))
    rh = CF.rangos_desde_vista(filas, pct=99.0)
    escribe_json(os.path.join(D, "rango.json"), dict(rango=rh["rango"]))
    cfg = json.load(open(os.path.join(F["RT"], "config_runtime_p99_D2A.json"), encoding="utf-8"))
    cfg.update(sigma_pos_max=rh["sigma_pos_max"], sigma_yaw_max=rh["sigma_yaw_max"],
               guarda_incertidumbre_origen="ensayo 15: p99 de la vista inventada %s" % sha(vista))
    cfgf = escribe_json(os.path.join(D, "cfg.json"), cfg)
    ve = CF.valores(json.load(open(cfgf, encoding="utf-8")))
    sh_ef = hashlib.sha256(json.dumps(ve, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode()).hexdigest()
    # las autorizaciones inventadas, y las preparaciones
    aut = escribe(os.path.join(td, "autorizaciones", "AUTORIZACION_E15.txt"), "inventada por el ensayo 15: no es de Adrián\n")
    P2 = os.path.join(td, "preparacion", "prep_C2"); caja = {"est_d": [0.46, 0.80], "est_l": [-0.18, 0.18], "est_theta": [-17.0, 17.0]}
    escribe_json(os.path.join(P2, "mensajes.json"), [{"role": "user", "content": "mensajes inventados de C2 (ensayo 15)"}])
    escribe_json(os.path.join(P2, "caja_probada.json"), caja)
    escribe_json(os.path.join(P2, "manifiesto.json"), dict(cond="C2", ficheros={"mensajes.json": sha(os.path.join(P2, "mensajes.json")),
                                                                              "caja_probada.json": sha(os.path.join(P2, "caja_probada.json"))}))
    P3 = os.path.join(td, "preparacion", "prep_C3"); m = SL.ccm(random.Random(424242))
    m["source"] = {"c25_model_sha256": "inventado", "d2a_view_sha256": "inventado", "threshold": 0.5, "threshold_rule": "mapa inventado"}
    m["notes"] = ["mapa inventado del ensayo 15"]
    ccm = escribe(os.path.join(td, "preparacion", "ccm_e15.json"), json.dumps(m))
    escribe_json(os.path.join(P3, "mensajes.json"), [{"role": "user", "content": "mensajes inventados de C3 (ensayo 15)"}])
    escribe_json(os.path.join(P3, "manifiesto.json"), dict(cond="C3", ficheros={"mensajes.json": sha(os.path.join(P3, "mensajes.json"))},
                                                           ccm=dict(sha256=sha(ccm))))
    t2 = {k: json.dumps(SL.c2_buena(dl)) for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    t3 = {k: json.dumps(SL.c3_buena(dl)) for k, dl in enumerate((0.0, 0.004, -0.004, 0.008, 0.002), 1)}
    # RONDA 24: la C2 «se validó» con el NUEVO (el desplegado, la regla B) y la C3 con el VIEJO (el de antes de la regla B)
    pol2 = corrida_inventada(os.path.join(td, "c2c3", "C2", "C2_E0"), "C2", P2, Ln, t2, V_NUEVO, aut, caja=caja)
    pol3 = corrida_inventada(os.path.join(td, "c2c3", "C3", "C3_E0"), "C3", P3, Lv, t3, V_VIEJO, aut, ccm=ccm)
    # una corrida de C2 «validada con el viejo» (para N.3: no hay pareja para C2)
    pol2v = corrida_inventada(os.path.join(td, "c2c3", "C2v", "C2_E0"), "C2", P2, Lv, t2, V_VIEJO, aut, caja=caja)
    # el histórico de C3 (copia byte a byte del ESCALERA real de la regla anterior) y los papeles de la regla A, inventados
    hist = os.path.join(td, "historico", "ESCALERA_C3.json"); os.makedirs(os.path.dirname(hist)); shutil.copyfile(F["ESC"], hist)
    # RONDA 24: el histórico de C2 (copia byte a byte del ESCALERA real de la C2 de Kimi K2.5 FALLIDA con la regla de antes)
    hist2 = os.path.join(td, "historico_C2", "ESCALERA_C2.json"); os.makedirs(os.path.dirname(hist2)); shutil.copyfile(F["ESC_C2"], hist2)
    R3 = os.path.join(td, "regla_A")
    docs = [escribe(os.path.join(R3, "DESVIACION_RECORTE_C3.md"), "# desviación inventada del ensayo 15\n"),
            escribe(os.path.join(R3, "INFORME_C3_RECORTE.md"), "# informe inventado del ensayo 15\n"),
            escribe_json(os.path.join(R3, "ESCALERA_C3.json"), dict(condicion="C3", veredicto="OK", prueba_sintetica=False, motivo="inventada",
                                                                    vigente=dict(escalon="E0", politica="politica_consenso_C3.json", sha256=sha(pol3))))]
    # RONDA 24: los seis papeles del modelo externo y de la regla B, inventados; las dos escaleras nuevas señalan las políticas del mundo
    RM = os.path.join(td, "modelo_externo")
    docs_m = [escribe(os.path.join(RM, n_), "# papel inventado del ensayo 15 (%s)\n" % n_) for n_ in (
                  "DESVIACION_MANTLE.md", "INFORME_K25.md", "DESVIACION_REGLA_B.md", "AUTORIZACION_ADRIAN_2026-11-28_regla_B.md")]
    docs_m += [escribe_json(os.path.join(RM, c_, "ESCALERA_%s.json" % c_), dict(
                   condicion=c_, veredicto="OK", prueba_sintetica=False, motivo="inventada",
                   vigente=dict(escalon="E0", politica="politica_consenso_%s.json" % c_, sha256=sha(p_)))) for c_, p_ in (("C2", pol2), ("C3", pol3))]
    # el intérprete de la etiqueta (gpuedge: /usr/bin/python3 de verdad; Mac: uno inventado que contesta las versiones)
    pye = F.get("PY_ETIQUETA"); W["pye_inventado"] = not pye
    if not pye:
        pye = escribe(os.path.join(td, "py_etiqueta", "python3"), '#!/bin/sh\necho \'{"python": "3.10.12", "numpy": "1.21.5", "yaml": "5.4.1", "PIL": "9.0.1"}\'\n')
        os.chmod(pye, 0o755)
    if not W.get("mj"):                                               # los mapas de la etiqueta: los del banco 1 (los del mundo)
        mm = {"MUNDO_B1": os.path.join(W["bancos"][0], "mapa_fino", "mapa_25mm_vano.yaml"),
              "MAPA_NAV": os.path.join(W["bancos"][0], "mapa_robot", "rbk_2026_09_17_16_23_20.yaml")}
        W["mj"] = escribe_json(os.path.join(td, "MAPAS_ETIQUETA.json"), {"gpuedge": mm, "a6000": mm})
        W["mundo_b1"] = mm["MUNDO_B1"]
    else:
        W["mundo_b1"] = json.load(open(W["mj"]))["gpuedge"]["MUNDO_B1"]
    GE = W.get("GE") or os.path.join(td, "guiones_etiqueta")
    if not W.get("GE"):
        for n_ in E13.GUIONES:
            escribe(os.path.join(GE, n_), "# guion inventado %s\n" % n_)
    W.update(GE=GE, vista=vista, pol2=pol2, pol3=pol3, pol2v=pol2v, P2=P2, P3=P3, ccm=ccm, hist=hist, hist2=hist2, docs=docs,
             docs_m=docs_m, pye=pye, aut=aut)
    # el bloque de valores del mundo, al FINAL de su rt/acta.py
    mapas_mundo = {}
    MJ = json.load(open(W["mj"]))
    for k in ("MUNDO_B1", "MAPA_NAV"):
        y = MJ["gpuedge"][k]; im = None
        for l in open(y, encoding="utf-8", errors="replace"):
            if l.strip().startswith("image:"):
                v = l.split(":", 1)[1].strip().strip("'\""); im = v if os.path.isabs(v) else os.path.join(os.path.dirname(y), v)
        mapas_mundo[k] = dict(yaml_sha256=sha(y), imagen_sha256=sha(im))
    W["valores_mundo"] = dict(
        VISTA_D2A_SHA=sha(vista), CONFIG_EVAL_SHA=sha(cfgf), CONFIG_EVAL_EFECTIVA_SHA=sh_ef,
        PREP_V2_MENSAJES={"C2": sha(os.path.join(P2, "mensajes.json")), "C3": sha(os.path.join(P3, "mensajes.json"))},
        POLITICAS_LLM_EVAL={"C2": sha(pol2), "C3": sha(pol3)},
        DOCUMENTOS_C3_REGLA_A={os.path.basename(x): sha(x) for x in docs},
        DOCUMENTOS_MODELO_EVAL={os.path.basename(x): sha(x) for x in docs_m},          # RONDA 24: los papeles del modelo, los del mundo
        GUIONES_D4_EVAL={n_: sha(os.path.join(GE, n_)) for n_ in E13.GUIONES}, MAPAS_D4_EVAL=mapas_mundo,
        # RONDA 21 (D3′): los bancos del mundo son los suyos (dos), no los doce de verdad: uno «de gpuedge» y el otro «de la A6000»
        FASE8_MAQUINAS_EVAL=dict(gpuedge=dict(bancos=[os.path.basename(b) for b in W["bancos"][:1]], donde="anfitrion"),
                                 a6000=dict(bancos=[os.path.basename(b) for b in W["bancos"][1:]], donde="contenedor", cpus=2,
                                            imagen=dict(nombre="summit-banco:humble-20261014",
                                                        id="sha256:c9743d108f78d4b41d87de9c2cfd324097e5d3f5cf8511fe50776cd0fb499301"),
                                            montaje=dict(anfitrion="~/summit_banco_a6", contenedor="/home/ros/summit_sesiones"), usuario="1000:1000")))
    W["valores_mundo_cfg"] = dict(sigma_pos_max=rh["sigma_pos_max"], sigma_yaw_max=rh["sigma_yaw_max"])
    # RONDA 24: el modelo externo del mundo es el de SUS corridas inventadas (el modelo y la config_base que escribió corrida_inventada)
    W["valores_mundo_modelo"] = dict(modelo=MODELO_INVENTADO, config_base_sha256=sha(os.path.join(td, "c2c3", "C2", "config_base_C2.json")))
    return W


def marca_mundo(W):
    """Añade al FINAL del rt/acta.py del mundo el bloque con los valores del mundo (sólo los que difieren de los de verdad) y devuelve
    {nombre: (verdad, mundo)} de lo cambiado. El resto del fichero es el de verdad, byte a byte."""
    ra = os.path.join(W["D"], "rt", "acta.py"); src = open(ra, encoding="utf-8").read()
    # el valor de verdad de cada constante, sin importar el paquete: se evalúa su expresión (literales y dict(...))
    glob_ = {}
    import ast
    T = ast.parse(src)
    for st in T.body:
        if isinstance(st, ast.Assign) and len(st.targets) == 1 and isinstance(st.targets[0], ast.Name) and st.targets[0].id in \
                tuple(W["valores_mundo"]) + ("CONFIG_EVAL_VALORES", "INTERPRETE_D4_EVAL", "MODELO_EXTERNO_EVAL"):
            try:
                glob_[st.targets[0].id] = eval(compile(ast.Expression(st.value), ra, "eval"), {"__builtins__": {}, "dict": dict})
            except Exception:
                glob_[st.targets[0].id] = None
    cambia = {}; lin = ["", "", "# " + "=" * 100, "# ENSAYO 15 (pruebas/ensayo15.py): ESTE rt/acta.py NO ES EL DE VERDAD. Valores del mundo inventado, sólo los que",
                        "# no pueden ser los de verdad porque su material no se copia. Lo demás de arriba, byte a byte el de verdad."]
    for k, v in sorted(W["valores_mundo"].items()):
        if glob_.get(k) != v:
            cambia[k] = (glob_.get(k), v); lin.append("%s = %r" % (k, v))
    cv = dict(glob_.get("CONFIG_EVAL_VALORES") or {}); cv2 = dict(cv, **W["valores_mundo_cfg"])
    if cv2 != cv:
        cambia["CONFIG_EVAL_VALORES"] = ({k: cv.get(k) for k in W["valores_mundo_cfg"]}, W["valores_mundo_cfg"])
        lin.append("CONFIG_EVAL_VALORES = dict(CONFIG_EVAL_VALORES, **%r)" % W["valores_mundo_cfg"])
    me = dict(glob_.get("MODELO_EXTERNO_EVAL") or {}); me2 = dict(me, **(W.get("valores_mundo_modelo") or {}))   # RONDA 24
    if me and me2 != me:
        cambia["MODELO_EXTERNO_EVAL"] = ({k: me.get(k) for k in W["valores_mundo_modelo"]}, W["valores_mundo_modelo"])
        lin.append("MODELO_EXTERNO_EVAL = dict(MODELO_EXTERNO_EVAL, **%r)" % W["valores_mundo_modelo"])
    ip = glob_.get("INTERPRETE_D4_EVAL") or {}
    if W.get("pye_inventado") and ip.get("sha256") != sha(os.path.realpath(W["pye"])):
        cambia["INTERPRETE_D4_EVAL"] = (ip.get("sha256"), sha(os.path.realpath(W["pye"])))
        lin.append("INTERPRETE_D4_EVAL = dict(INTERPRETE_D4_EVAL, sha256=%r)" % sha(os.path.realpath(W["pye"])))
    open(ra, "a", encoding="utf-8").write("\n".join(lin) + "\n")
    # RONDA 19 (m4 de REVISION_RONDA18: en una evaluación, un código clave ≠ el revisado PARA). El rt/acta.py del mundo ya no es el de
    # verdad (el bloque de arriba), así que el revisados.json del mundo lo vuelve a firmar el «revisor del mundo» con el código del
    # mundo (los cuatro de rt/acta.REVISADOS_CLAVES); lo demás del fichero (esquema, ronda, tambien_revisado) se queda. Es fixture del
    # mundo inventado: no cambia lo que comprueba ningún ensayo.
    rv = os.path.join(W["D"], "revisados.json")
    if os.path.isfile(rv):
        J = json.load(open(rv, encoding="utf-8")); D = W["D"]
        rutas = {"rt/acta.py": os.path.join(D, "rt", "acta.py"), "informe_fase8.py": os.path.join(D, "informe_fase8.py"),
                 "d4/lector_d4.py": os.path.normpath(os.path.join(D, "..", "d4", "lector_d4.py")), "rt/metricas.py": os.path.join(D, "rt", "metricas.py")}
        J["revisados"] = {k: sha(r) for k, r in rutas.items() if k in (J.get("revisados") or {}) or k == "rt/metricas.py"}
        J["fuente"] = "%s · RONDA 19: refirmado por el revisor del MUNDO INVENTADO (ensayo15.marca_mundo)" % J.get("fuente")
        json.dump(J, open(rv, "w", encoding="utf-8"), indent=1, sort_keys=True)
    return cambia


def args_eval(W, F, salida, quita=(), cambia=None, mas=()):
    td, D = W["td"], W["D"]; cambia = cambia or {}
    j = os.path.join(td, "c25", "congelado_E0", "c25_congelado.joblib")
    A = [("--salida", salida), ("--tipo", "evaluacion"), ("--nota", "acta de un mundo INVENTADO (ensayo 15): no es la de verdad"),
         ("--rt", D), ("--runtime-config", os.path.join(D, "cfg.json")), ("--rango", os.path.join(D, "rango.json")),
         ("--rango-origen", "D2-A p99"), ("--vista-d2a", W["vista"]), ("--guiones", W["G"]), ("--holgura-zona", "cruce"),
         ("--py-rt", W["py"]), ("--rt-memo", os.path.join(D, "a.json")), ("--mundo-b1", W["mundo_b1"]),
         ("--politica", "B1"), ("--politica", "C2.5=" + j), ("--c25-sha", sha(j)),
         ("--politica", "C2=" + W["pol2"]), ("--prep", "C2=" + W["P2"]), ("--mensajes-sha", "C2=" + sha(os.path.join(W["P2"], "mensajes.json"))),
         ("--historica", "C2=" + W["hist2"]),                                                      # RONDA 24: la C2 fallida de Kimi K2.5
         ("--politica", "C3=" + W["pol3"]), ("--prep", "C3=" + W["P3"]), ("--ccm", "C3=" + W["ccm"]),
         ("--llm-comun-validada", "C3=" + os.path.join(td, "llm", ANTES)),                        # RONDA 24: la pareja es la de C3
         ("--mensajes-sha", "C3=" + sha(os.path.join(W["P3"], "mensajes.json"))), ("--historica", "C3=" + W["hist"]),
         ("--llm-comun-sha", sha(os.path.join(td, "llm", "llm_comun.py"))),
         ("--d4-generado", None), ("--d4-tar-sha", "d8086dfb4d0d6d6b1346828fc962220a89a551d739eec70bf23d013299f22c36"),
         ("--d4-ancla", "49bc51cb31a8fadd140d0e4afb5ba23e4203e830982790f7cc8c7a8de762c447"), ("--d4-ensayos", "202"),
         ("--d4-etiqueta-guiones", W["GE"]), ("--d4-etiqueta-mapas", W["mj"]), ("--d4-etiqueta-python", W["pye"]),
         ("--revisados", os.path.join(D, "revisados.json")), ("--procedimiento", os.path.join(D, "PROCEDIMIENTO_ACTA.md"))]
    A += [("--documento-c3", x) for x in W["docs"]]
    A += [("--documento-modelo", x) for x in W["docs_m"]]                                        # RONDA 24
    for b in W["bancos"]:
        A.append(("--banco", b))
    out = []
    for k, v in A:
        if k in quita or (k, v) in quita:
            continue
        v = cambia.get((k, v), cambia.get(k, v))
        out += [k] + ([] if v is None else [v])
    return out + list(mas)


def escribe_eval(W, F, nombre, **kw):
    a = os.path.join(W["td"], "actas", nombre)
    rc, o, e = E13.corre(W["py"], [os.path.join(W["D"], "escribe_acta.py")] + args_eval(W, F, a, **kw))
    m = re.search(r"escrita \S+ · sha256 ([0-9a-f]{64})", o)
    return rc, o, e, a, (m.group(1) if m else None)


def py_en(W, codigo, *args):
    """Un python aparte con el rt del MUNDO (el paquete rt de su runtime), sin escribir .pyc."""
    o = subprocess.run([W["py"], "-B", "-c", "import sys; sys.path.insert(0, %r)\n" % W["D"] + codigo] + list(args), capture_output=True,
                       text=True, env=E13.ENV)
    return o.returncode, o.stdout, o.stderr


def evaluacion(T, F, PY, ok):
    W = mundo_eval(T, F); W["py"] = PY; td, D = W["td"], W["D"]
    cambiados = marca_mundo(W)
    ok("EV.prep · mundo inventado: valores que cambian en SU rt/acta.py (sólo los de material que no se copia): %s" % sorted(cambiados),
       set(cambiados) <= {"VISTA_D2A_SHA", "CONFIG_EVAL_SHA", "CONFIG_EVAL_EFECTIVA_SHA", "CONFIG_EVAL_VALORES", "PREP_V2_MENSAJES",
                          "POLITICAS_LLM_EVAL", "DOCUMENTOS_C3_REGLA_A", "GUIONES_D4_EVAL", "MAPAS_D4_EVAL", "INTERPRETE_D4_EVAL",
                          "FASE8_MAQUINAS_EVAL",                         # RONDA 21: y los bancos del mundo (D3′)
                          "DOCUMENTOS_MODELO_EVAL", "MODELO_EXTERNO_EVAL"}, sorted(cambiados))   # RONDA 24: los papeles y el modelo del mundo
    rc, o, e, a, s = escribe_eval(W, F, "acta_e15.json")
    ok("EV.0 · escribe_acta --tipo evaluacion de punta a punta (RONDA 24: C3 inventada entera validada con el llm_comun VIEJO, C2 política "
       "con el NUEVO, la C3 y la C2 de la regla anterior como históricos, los papeles del modelo externo, D4 generado, etiqueta, revisados "
       "y procedimiento): rc 0 y el sha", rc == 0 and bool(s),
       E13.ult(e, 600))
    if not s:
        return None
    Aj = json.load(open(a, encoding="utf-8"))
    lv = (Aj.get("llm_comun_validacion") or {}).get("C3") or {}
    ok("EV.1 · el acta: las cuatro políticas, ninguna fallida, C3 y C2 como históricos con «sustituida» (RONDA 24: los dos), la C3 con su "
       "llm_comun VIEJO declarado (fichero, sha, equivalencia) y la C2 con el nuevo",
       sorted(Aj["politicas"]) == ["B1", "C2", "C2.5", "C3"] and not Aj.get("fallidas") and sorted(Aj.get("historicas") or {}) == ["C2", "C3"]
       and (Aj["historicas"]["C3"].get("sustituida") or {}).get("por") and (Aj["historicas"]["C2"].get("sustituida") or {}).get("por")
       and lv.get("sha256") == V_VIEJO and lv.get("equivalencia_sha256") and sorted(Aj.get("llm_comun_validacion") or {}) == ["C3"]
       and Aj["corridas"]["C3"]["llm_comun_sha256"] == V_VIEJO and Aj["corridas"]["C2"]["llm_comun_sha256"] == V_NUEVO
       and (Aj.get("llm_comun") or {}).get("sha256") == V_NUEVO and Aj["muestra"]["d4"]["politicas"] == ["B1", "C2", "C2.5", "C3"],
       {k: Aj.get(k) for k in ("fallidas", "llm_comun_validacion")})
    ok("EV.2 · la C3 rehecha desde sus llamadas con el llm_comun NUEVO da el MISMO sha que la escrita con el VIEJO (recalculo.igual)",
       (Aj["corridas"]["C3"].get("recalculo") or {}).get("igual") is True, Aj["corridas"]["C3"].get("recalculo"))
    rc2, o2, e2 = py_en(W, "from rt import acta as AC\nA = AC.lee(sys.argv[1], sys.argv[2])\nprint(len(AC.comprueba_evaluacion(A)))\n"
                           "print(AC.resumen(A))", a, s)
    ok("EV.3 · rt/acta.lee (la del mundo) acepta el acta y comprueba_evaluacion no dice nada", rc2 == 0 and o2.splitlines()[0] == "0", E13.ult(e2, 400))
    ok("EV.4 · el resumen imprime el histórico, los dos llm_comun, las aclaraciones aparte, el procedimiento con su sha y las decisiones",
       rc2 == 0 and "C3 · REGISTRO HISTÓRICO (regla anterior; NO es condición)" in o2 and "C2 · REGISTRO HISTÓRICO (regla anterior; NO es condición)" in o2
       and "C3 se validó con OTRO llm_comun: %s" % V_VIEJO in o2
       and "ACLARACIONES DEL AGENTE" in o2 and ("procedimiento: %s · sha %s" % (os.path.join(D, "PROCEDIMIENTO_ACTA.md"), sha(F["PROC"]))) in o2
       and "regla A de C3 · DESVIACION_RECORTE_C3.md" in o2, [l for l in o2.splitlines() if "HISTÓRICO" in l or "OTRO llm" in l or "procedimiento" in l])
    rc3, o3, e3 = E13.corre(PY, [os.path.join(D, "congela.py"), "--acta", a, "--acta-sha", s])
    M = json.load(open(os.path.join(D, "congelado.json"))) if rc3 == 0 else {}
    ok("EV.5 · congela.py con el acta: rc 0 y el congelado lleva la validación de C3 con el otro llm_comun (y ese fichero congelado)",
       rc3 == 0 and ((M.get("llm_comun") or {}).get("validadas") or {}).get("C3", {}).get("sha256") == V_VIEJO
       and any(r.endswith(ANTES) for r in M.get("ficheros") or {}), E13.ult(e3, 400))
    CARGA = ("from rt import carga as CA, config as CF\nimport json\nA = json.load(open(sys.argv[1]))\nimport os\nd = os.path.dirname(sys.argv[1])\n"
             "ab = lambda r: os.path.normpath(os.path.join(d, r))\ncfg = CF.valores(json.load(open(ab(A['runtime_config']))))\n"
             "rg = json.load(open(ab(A['rango'])))['rango']\n"
             "for c in sys.argv[3:]:\n"
             "    p, u, inf = CA.carga(c, [ab(A['politicas'][c][0])], cfg, rg, rango_ruta=ab(A['rango']), congelado=os.path.join(ab(A['rt']), 'congelado.json'),"
             " estricto=True, acta=sys.argv[1], acta_sha=sys.argv[2])\n"
             "    print(c, type(p).__name__, inf[0]['corrida_exigida'], inf[0]['llm_comun_sha256'][:16])\n")
    rc4, o4, e4 = py_en(W, CARGA, a, s, "C2", "C3")
    ok("EV.6 · rt/carga.py ESTRICTO carga la C3 (validada con el viejo: la forma declarada) y la C2 (con el nuevo)",
       rc4 == 0 and "C3 PoliticaLLM True %s" % V_NUEVO[:16] in o4 and "C2 PoliticaLLM True" in o4, (o4.strip(), E13.ult(e4, 300)))
    rc5, o5, e5 = py_en(W, "import politica_de_trabajo as PT, json, os\nM = json.load(open(sys.argv[1])); D = os.path.dirname(sys.argv[1])\n"
                           "PT.llm_comun(M, D); PT.procedencias(M, D); print('ok')", os.path.join(D, "congelado.json"))
    ok("EV.7 · politica_de_trabajo (llm_comun y procedencias, lo de cada trabajo) acepta el congelado con la validación declarada",
       rc5 == 0 and o5.strip() == "ok", E13.ult(e5, 300))
    # ---------------------------------------------------------------- EV.M · el rt/acta.py DE VERDAD rechaza esta acta, y por qué
    o6 = subprocess.run([PY, "-B", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); from rt import acta as AC\n"
                         "A = json.load(open(sys.argv[2])); A['_dir'] = sys.argv[3]; A['_ruta'] = sys.argv[2]; A['_sha'] = 'x'\n"
                         "print(json.dumps(AC.comprueba_evaluacion(A), ensure_ascii=False))", F["RT"], a, os.path.dirname(a)],
                        capture_output=True, text=True, env=E13.ENV)
    mot = json.loads(o6.stdout.strip().splitlines()[-1]) if o6.returncode == 0 and o6.stdout.strip() else ["(no corre) " + o6.stderr[-200:]]
    esperado = lambda x: any(t in x for t in ("configuración", "config_efectiva", "POLITICAS_LLM_EVAL", "regla A de C3", "etiqueta de D4",
                                              "fase 8 (D3′)",     # RONDA 21: los bancos del mundo no son los doce de verdad
                                              "modelo externo"))  # RONDA 24: ni su modelo, su configuración y sus papeles los de verdad
    ok("EV.M · el rt/acta.py DE VERDAD rechaza esta misma acta, y sólo por lo que el mundo cambió (configuración, políticas, papeles de "
       "la regla A, etiqueta): nada de los dos llm_comun, del histórico, de la receta ni de las decisiones",
       bool(mot) and all(esperado(x) for x in mot) and not any(t in x for x in mot for t in ("llm_comun", "históric", "receta", "decisiones", "aclaraciones")),
       mot[:6])
    # ---------------------------------------------------------------- N · lo que tiene que parar
    vj = os.path.join(td, "llm", ANTES)
    casos = [("N.1 · sin --llm-comun-validada → PARA (la C3 se validó con otro llm_comun)", dict(quita=("--llm-comun-validada",)), "hace falta --llm-comun-validada"),
             ("N.2 · --llm-comun-validada con OTRO fichero (el nuevo) → PARA", dict(cambia={("--llm-comun-validada", "C3=" + vj): "C3=" + os.path.join(td, "llm", "llm_comun.py")}),
              "no es el llm_comun con que se validó"),
             ("N.3 · la C2 validada con el llm_comun VIEJO, aunque se declare → PARA (RONDA 24: sólo hay pareja para C3)",
              dict(cambia={("--politica", "C2=" + W["pol2"]): "C2=" + W["pol2v"]}, mas=("--llm-comun-validada", "C2=" + vj)), "no hay pareja"),
             ("N.4 · --fallida C3 en una evaluación (la de la regla anterior) → PARA: está sustituida",
              dict(quita=(("--politica", "C3=" + W["pol3"]), ("--prep", "C3=" + W["P3"]), ("--ccm", "C3=" + W["ccm"]),
                          ("--mensajes-sha", "C3=" + sha(os.path.join(W["P3"], "mensajes.json"))), ("--historica", "C3=" + W["hist"]),
                          ("--llm-comun-validada", "C3=" + vj)) +   # RONDA 24: sin C3 como política, tampoco su validación declarada
                   tuple(("--documento-c3", x) for x in W["docs"]), mas=("--fallida", "C3=" + W["hist"])), "SUSTITUIDA"),
             ("N.5 · C3 como política sin --historica → PARA", dict(quita=(("--historica", "C3=" + W["hist"]),)), "hace falta --historica C3"),
             ("N.6 · C3 sin los papeles de la regla A → PARA", dict(quita=tuple(("--documento-c3", x) for x in W["docs"][:1])), "--documento-c3")]
    for i, (nom, kw, frase) in enumerate(casos):
        rcn, on, en, an, sn = escribe_eval(W, F, "acta_e15_n%d.json" % i, **kw)
        ok(nom, rcn != 0 and sn is None and frase in en and not os.path.exists(an), E13.ult(en, 300))
    # el acta con la validación quitada o con otra equivalencia: ninguna puerta la acepta
    for nom, f in (("N.7 · el acta sin «llm_comun_validacion» (sha tecleado el suyo) → lee() la rechaza", lambda J: J.pop("llm_comun_validacion")),
                   ("N.8 · el acta con otra equivalencia_sha256 → lee() la rechaza", lambda J: J["llm_comun_validacion"]["C3"].update(equivalencia_sha256="0" * 64))):
        J = json.load(open(a, encoding="utf-8")); f(J); am = os.path.join(td, "actas", "acta_e15_mod.json")
        json.dump(J, open(am, "w"), indent=1, ensure_ascii=False)
        rcm, om, em = py_en(W, "from rt import acta as AC\ntry:\n    AC.lee(sys.argv[1], sys.argv[2]); print('ACEPTADA')\nexcept AC.Rechazo as e:\n"
                               "    print('RECHAZO', e)", am, sha(am))
        ok(nom, rcm == 0 and om.startswith("RECHAZO") and "llm_comun" in om, om[:300]); os.remove(am)
    # carga estricta con el llm_comun viejo CAMBIADO después del acta (un comentario): se niega
    b0 = open(vj, "rb").read(); os.chmod(vj, 0o644); open(vj, "ab").write(b"# un byte de mas\n")
    rc9, o9, e9 = py_en(W, CARGA, a, s, "C3")
    open(vj, "wb").write(b0)
    ok("N.9 · rt/carga.py ESTRICTO con el llm_comun viejo cambiado tras el acta → se niega a cargar la C3", rc9 != 0 and "C3" in e9 and sha(vj) == V_VIEJO,
       E13.ult(e9, 300))
    return dict(W=W, a=a, s=s)


# ------------------------------------------------------------------------------------------------ Q · la equivalencia
def equivalencia(T, F, PY, ok):
    """Q · rt/procedencia.equivalencia_llm por sus dos lados, en un proceso con la pareja de PRUEBA (los sha del fichero tocado), sin
    tocar la de verdad."""
    os.makedirs(os.path.join(T, "q"), exist_ok=True)
    v = open(F["LLM_COMUN_VIEJO"], encoding="utf-8").read()
    def caso(nombre, mut):
        f = os.path.join(T, "q", nombre + ".py"); open(f, "w", encoding="utf-8").write(mut(v)); return f
    def uno(i, s_, a_, b_):
        assert s_.count(a_) >= 1, a_
        return s_.replace(a_, b_, 1)
    # RONDA 24: la pareja es la de C3, así que lo que se toca es el código de C3 (y, en Q.4, una entrada de DEFECTOS que C3 NO lee)
    f1 = caso("valida", lambda s_: uno(1, s_, "def valida_c3(obj, ccm):", "def valida_c3(obj, ccm):  # tocado"))
    f2 = caso("defectos", lambda s_: uno(2, s_, '"consenso_k_de_n": {"valor": [4, 5]', '"consenso_k_de_n": {"valor": [4, 5] '))
    f3 = caso("contamina", lambda s_: s_ + "\n\ndef _otra():\n    CODIGOS_C3.append(('X', 'y'))\n")
    f4 = caso("c2caja", lambda s_: uno(4, s_, '"c2_fuera_de_caja": {"valor": "', '"c2_fuera_de_caja": {"valor": "(otro texto) '))
    COD = ("import sys, json; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR\n"
           "out = {}\nfor f in sys.argv[3:]:\n"
           "    PR.LLM_COMUN_EQUIVALENTES['C3'] = dict(PR.LLM_COMUN_EQUIVALENTES['C3'], validada=PR.sha(f), equivalencia_sha256=None)\n"
           "    eq, m = PR.equivalencia_llm('C3', f, sys.argv[2]); out[f.rsplit('/', 1)[-1]] = m\n"
           "print(json.dumps(out, ensure_ascii=False))")
    o = subprocess.run([PY, "-B", "-c", COD, F["RT"], F["LLM_COMUN"], f1, f2, f3, f4, F["LLM_COMUN_VIEJO"]], capture_output=True, text=True, env=E13.ENV)
    R = json.loads(o.stdout.strip().splitlines()[-1]) if o.returncode == 0 else {}
    nb = lambda k: R.get(k) or []
    ok("Q.1 · un comentario en valida_c3 → «valida_c3 no es idéntico»", any("valida_c3 no es idéntico" in x for x in nb("valida.py")), nb("valida.py")[:2])
    ok("Q.2 · un espacio en DEFECTOS[\"consenso_k_de_n\"] (que C3 lee) → «DEFECTOS no es idéntico»",
       any("DEFECTOS no es idéntico" in x for x in nb("defectos.py")), nb("defectos.py")[:2])
    ok("Q.3 · una función FUERA de C3 que muta CODIGOS_C3 → lo dice (contamina)", any("CODIGOS_C3.append" in x for x in nb("contamina.py")), nb("contamina.py")[:2])
    ok("Q.4 · sólo DEFECTOS[\"c2_fuera_de_caja\"] cambiado (C3 no lo lee) → idéntico, con la equivalencia revisada ≠ (otra pareja)",
       nb("c2caja.py") and all("equivalencia sale" in x for x in nb("c2caja.py")), nb("c2caja.py"))
    o2 = subprocess.run([PY, "-B", "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); from rt import procedencia as PR\n"
                         "eq, m = PR.equivalencia_llm('C3', sys.argv[2], sys.argv[3]); print(json.dumps(dict(m=m, sha=eq.get('sha256'), n=eq.get('n'), "
                         "clave=eq.get('por_clave'), c2=PR.equivalencia_llm('C2', sys.argv[2], sys.argv[3])[1])))",
                         F["RT"], F["LLM_COMUN_VIEJO"], F["LLM_COMUN"]], capture_output=True, text=True, env=E13.ENV)
    Q = json.loads(o2.stdout.strip().splitlines()[-1]) if o2.returncode == 0 else {}
    ok("Q.5 · (control, RONDA 24) los dos llm_comun de verdad (fcd36798… y 91ef27af…): idénticos en C3, %s nombres (50), la equivalencia "
       "revisada, y DEFECTOS idéntico entero en los dos (nada por clave: la regla B sólo toca DICC_C2 y valida_c2); para C2 ya no hay pareja"
       % Q.get("n"),
       Q.get("m") == [] and Q.get("sha") and Q.get("n") == 50 and Q.get("clave") == {}
       and any("no hay pareja" in x for x in Q.get("c2") or []), Q)


# ------------------------------------------------------------------------------------------------ DEC, PROC y L
def decisiones_y_procedimiento(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    D = {d["id"]: d for d in AC.DECISIONES_EVAL}
    # RONDA 17 (decisión por defecto «d» que Adrián dejó en pie; m3 de REVISION_RONDA16): la condición ya no pide una frase de historia
    # en la «fuente» (se escribió en la ronda 16 sólo para que pasara esta prueba); compara con runtime/DECISIONES_LITERAL_ANCLA.md: su
    # sha es el que dio el encargo (DEC_SHA_ENCARGO, constante de este ensayo), rt/acta lo fija igual, el «texto» de las cinco es,
    # en orden, el de las cinco líneas del fichero, y la fuente de cada una nombra el fichero con su sha completo.
    fd = F.get("DEC") or os.path.join(F["RT"], "DECISIONES_LITERAL_ANCLA.md")
    cinco = _cinco_literales(fd) if os.path.isfile(fd) else None
    ok("DEC.0 · las cinco decisiones con el texto LITERAL de runtime/DECISIONES_LITERAL_ANCLA.md (sha 83398294…ec4f6, el del encargo), autor "
       "Adrián 2026-11-27 11:20, y la fuente nombra ese fichero con su sha", sorted(D) == sorted(TEXTOS_LITERALES)
       and all(D[i]["texto"] == t and D[i]["autor"] == "Adrián 2026-11-27 11:20" for i, t in TEXTOS_LITERALES.items())
       and os.path.isfile(fd) and sha(fd) == DEC_SHA_ENCARGO and AC.DECISIONES_LITERAL.get("sha256") == DEC_SHA_ENCARGO
       and cinco == [d["texto"] for d in AC.DECISIONES_EVAL]
       and all(DEC_SHA_ENCARGO in d["fuente"] and "DECISIONES_LITERAL_ANCLA.md" in d["fuente"] for d in D.values()),
       dict(fichero=fd, sha=sha(fd)[:16] if os.path.isfile(fd) else None, textos={i: D[i]["texto"] == t for i, t in TEXTOS_LITERALES.items()},
            cinco=None if cinco is None else [a == b for a, b in zip(cinco, [d["texto"] for d in AC.DECISIONES_EVAL])]))
    C = {d["id"]: d for d in AC.ACLARACIONES_EVAL}
    ok("DEC.1 · las dos aclaraciones del agente, aparte, con su autor «agente, por defecto, 27-nov» y diciendo que no son de Adrián",
       sorted(C) == ["A1", "A2"] and all(C[i]["texto"] == t and C[i]["autor"] == "agente, por defecto, 27-nov" and "NO es palabra de Adrián" in C[i]["fuente"]
                                         for i, t in ACLARACIONES_LITERALES.items()), C)
    P = open(F["PROC"], encoding="utf-8").read()
    bloques = re.findall(r"```bash\n(.*?)```", P, re.S)
    def bloque(prog):
        return next((b for b in bloques if prog in b), "")
    def obligatorias(fich, sub=None):
        src = open(fich, encoding="utf-8").read()
        if sub:
            i = src.index('add_parser("%s")' % sub); j = src.find("add_parser(", i + 10); src = src[i:j if j > 0 else None]
        return sorted(set(re.findall(r'add_argument\("(--[a-z0-9-]+)"[^)]*required=True', src)))
    ea = bloque("escribe_acta.py")
    ev_ = ("--vista-d2a", "--c25-sha", "--prep", "--mensajes-sha", "--llm-comun-sha", "--d4-generado", "--d4-tar-sha", "--d4-ancla",
           "--d4-ensayos", "--d4-etiqueta-guiones", "--d4-etiqueta-mapas", "--d4-etiqueta-python", "--revisados", "--procedimiento",
           "--historica", "--documento-c3", "--llm-comun-validada", "--ccm", "--documento-modelo")   # RONDA 24: y los papeles del modelo
    falta = [x for x in obligatorias(os.path.join(F["RT"], "escribe_acta.py")) + list(ev_) if x not in ea]
    ok("PROC.0 · el paso 5 lleva TODAS las opciones obligatorias de escribe_acta y las de una evaluación (C3, histórico, papeles, dos llm_comun)",
       ea and not falta and "$PY -B $RT/escribe_acta.py" in ea and "--fallida" not in ea, falta)
    lc, lab = bloque("lector_d4.py congela"), bloque("lector_d4.py abre")
    f2 = [x for x in obligatorias(os.path.join(F["D4"], "lector_d4.py"), "congela") if x not in lc] + [x for x in ("--c2", "--c25", "--c3") if x not in lc]
    f3 = [x for x in obligatorias(os.path.join(F["D4"], "lector_d4.py"), "abre") if x not in lab]
    ok("PROC.1 · los pasos 10 y 11 (lector congela y abre) llevan sus obligatorias (y --c2, --c25, --c3; ninguna --cX-fallida)",
       lc and lab and not f2 and not f3 and "-fallida" not in lc, (f2, f3))
    e131, an, inf = bloque("evalua_131.py"), bloque("analiza_runtime.py"), bloque("informe_fase8.py")
    f4 = [x for x in obligatorias(os.path.join(F["D4"], "evalua_131.py")) if x not in e131]
    f5 = [x for x in obligatorias(os.path.join(F["RT"], "informe_fase8.py")) if x not in inf]
    ok("PROC.2 · el conductor con el PY_RT y -I (no python3), el informe con el PY_RT y -I, analiza_runtime con su forma (--congelado=, "
       "--acta=, --acta-sha=, --manifiesto=) y las obligatorias de cada uno",
       "$PY -I -B $A/d4/evalua_131.py" in e131 and not f4 and "$PY -I -B $RT/informe_fase8.py" in inf and not f5
       and all(x in an for x in ("--congelado=", "--acta=", "--acta-sha=", "--manifiesto=")) and "python3 -I" not in e131, (f4, f5))
    ok("PROC.3 · dice cómo llega el tar de D4 (sólo el tar y su manifiesto, chmod u+w de la carpeta de destino y a-w después), el tablón "
       "antes y después, y qué se hace al final (sólo lectura, sha fuera, el registro no se toca)",
       "chmod u+w $V" in P and "chmod a-w $V/*.tar" in P and "tablon.py ocupa gpuedge" in P and "tablon.py suelta" in P
       and "## 7 · Al final" in P and "El registro no se toca después" in P, "")


def lector(T, F, PY, ok):
    """L · abre con el MISMO manifiesto PARA (A2) y retira desde un lector de OTRA raíz PARA por la raíz (m1.2), sobre el ensayo general."""
    out = E13.ensayo_general(T, F, PY, lambda *x: None, nombre="l15")
    if not out:
        ok("L.prep · el ensayo general de la ronda 13 llega al final", False); return
    W, a, s, Mf, reg = out["W"], out["a"], out["s"], out["Mf"], out["reg"]
    n0 = len(E13.regs(reg)); sal = os.path.join(W["td"], "sal_e", "resultados_D4_sellados_e13")
    rc, d, apd = E13.abre(W, PY, a, s, Mf, out["tar"], out["st"], reg, sal)
    R = E13.regs(reg)[n0:]
    ok("L.0 · (A2) una segunda apertura con el MISMO manifiesto en el mismo registro → PARA, sin «intento_autorizado» (sólo «denegada»)",
       rc != 0 and "ESTE manifiesto" in d and [x.get("resultado") for x in R] == ["denegada"], (d, [x.get("resultado") for x in R]))
    otro = os.path.join(T, "otro_lector", "d4"); os.makedirs(otro)
    for x in ("lector_d4.py", "config_d4.json"):
        shutil.copy(os.path.join(W["td"], "d4", x), os.path.join(otro, x))
    G = os.path.join(W["td"], "rt_D4_sellado")
    rc, o, e = E13.corre(PY, [os.path.join(otro, "lector_d4.py"), "retira", "--acta", a, "--acta-sha", s, "--autoriza", "PRUEBA ronda 15", "--prueba"])
    ok("L.1 · (m1.2) retira desde un lector de OTRA raíz → PARA por la raíz del acta y no aparta las listas", rc != 0 and "RONDA 13 (§2.1)" in e
       and os.path.isfile(os.path.join(G, "GENERADO.json")), E13.ult(e))
    rc, o, e = E13.corre(PY, [os.path.join(W["td"], "d4", "lector_d4.py"), "retira", "--acta", a, "--acta-sha", s, "--autoriza", "PRUEBA ronda 15", "--prueba"])
    ok("L.2 · (control) retira desde el lector de SU raíz → aparta las listas (rc 0)", rc == 0 and not os.path.exists(G), E13.ult(e))
    # el informe con un histórico y las aclaraciones (sobre su función texto, con el JSON del ensayo general)
    js = os.path.join(W["td"], "informe_e13.json")
    if os.path.isfile(js):
        I = json.load(open(js, encoding="utf-8"))
        IF = _mod("informe_fase8_r15", os.path.join(W["D"], "informe_fase8.py"))
        sys.path.insert(0, F["RT"]); from rt import acta as AC   # noqa: E402
        I["aclaraciones"] = AC.ACLARACIONES_EVAL; I["historicas"] = {"C3": dict(veredicto="FALLIDA", sha256="141ace07" * 8, motivo="m",
                                                                                 sustituida=AC.FALLIDAS_REVISADAS["C3"]["sustituida"], invalidas={})}
        t = IF.texto(I)
        ok("L.3 · el informe imprime las ACLARACIONES DEL AGENTE aparte, la de cargar la política junto a los fallos, y la C3 como REGISTRO HISTÓRICO",
           "ACLARACIONES DEL AGENTE" in t and "(A1, de la decisión 5)" in t and "aclaración A1" in t and "C3 · REGISTRO HISTÓRICO" in t,
           [l for l in t.splitlines() if "ACLARA" in l or "HISTÓRICO" in l or "A1" in l][:4])
