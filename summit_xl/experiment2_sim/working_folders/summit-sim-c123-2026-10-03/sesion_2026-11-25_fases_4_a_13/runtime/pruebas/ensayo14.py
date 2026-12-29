#!/usr/bin/env python3
"""RONDA 14 (27-nov-2026; runtime_humo/RONDA14.md) · las DECISIONES de Adrián del 27-nov-2026 a las 11:20, comprobadas sobre un
mundo FALSO (ensayo13: D4 …SINTETICA…, episodios inventados). Lo usan pruebas/prueba_ronda14.py (Mac) y el humo de gpuedge.
Sin ROS, sin red, sin modelos de lenguaje. Sólo imprime recuentos, sha y sí/no.

  D · el bloque «decisiones» del acta: fijado por valor (rt/acta.DECISIONES_EVAL), escrito por escribe_acta, exigido en una
      evaluación, rechazado si se cambia (también en una prueba), impreso por el resumen y por el informe.
  C · que el código casa con cada decisión: (2) una evaluación por registro (el conductor otra vez con el mismo registro PARA;
      otra acta en la misma raíz no se puede escribir); (3) el sha COMPLETO de revisados.json en el informe y en el resumen;
      (4) Python se apunta y no para; (5) el fallo de la política cuenta como no cruza; (6) X6, denominador común y SECUNDARIA.
"""
import importlib.util, json, os, re, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ensayo13 as E13   # noqa: E402

# los textos tal como los copió el encargo de la ronda 14 (del ancla del vault, que no se abre aquí)
TEXTOS = {"2": "«una vez» = una evaluación por registro, y el registro no se borra ni se mueve",
          "3": "revisados.json lo escribe el revisor y lo firma Adrián (su sha va al vault)",
          "4": "se acepta Python 3.10 en gpuedge frente al 3.11 de C2.5 (se apunta, no para)",
          "5": "un fallo de la política cuenta como «no cruza»",
          "6": "X6: una exclusión en una política quita el ensayo de todas (denominador común), con una línea SECUNDARIA que la "
               "cuenta como no éxito"}
AUTOR = "Adrián 2026-11-27 11:20"


def _rt(RT):
    if RT not in sys.path:
        sys.path.insert(0, RT)
    from rt import acta as AC, metricas as ME   # noqa: E402
    for m in (AC, ME):
        if os.path.dirname(os.path.realpath(m.__file__)) != os.path.realpath(os.path.join(RT, "rt")):
            raise RuntimeError("rt cargado de %s y no de %s" % (m.__file__, RT))
    return AC, ME


def decisiones(T, F, PY, ok):
    """Todo lo de la ronda 14 sobre un mundo propio en T. `ok(nombre, cond, detalle)`."""
    RT = F["RT"]; AC, ME = _rt(RT)
    D = AC.DECISIONES_EVAL
    ok("D.0 · rt/acta.DECISIONES_EVAL: las cinco (2–6), fecha 2026-11-27 11:20, autor «%s», con el texto del encargo" % AUTOR,
       [d["id"] for d in D] == ["2", "3", "4", "5", "6"] and all(d["autor"] == AUTOR and d["fecha"] == "2026-11-27 11:20"
                                                                 and d["texto"] == TEXTOS[d["id"]] and d.get("en_el_codigo") for d in D),
       [(d["id"], d["texto"] == TEXTOS.get(d["id"])) for d in D])
    out = E13.ensayo_general(T, F, PY, ok, nombre="d")
    if not out:
        ok("D.1 · el ensayo general no llegó al final: sin él no se comprueba lo demás", False)
        return
    a, s, W, E, reg = out["a"], out["s"], out["W"], out["E"], out["reg"]
    A = AC.lee(a, s)
    ok("D.1 · escribe_acta mete «decisiones» en el acta, iguales por valor a DECISIONES_EVAL; comprueba_decisiones las acepta",
       A.get("decisiones") == D and not AC.comprueba_decisiones(A), AC.comprueba_decisiones(A))
    sin = dict(A); sin.pop("decisiones")
    otra = json.loads(json.dumps({k: v for k, v in A.items() if not k.startswith("_")})); otra["decisiones"][4]["texto"] = "X6: OTRA COSA"
    otra.update({k: v for k, v in A.items() if k.startswith("_")})
    falta = dict(A, decisiones=A["decisiones"][:4])
    ok("D.2 · comprueba_evaluacion exige el bloque: sin él, con un texto cambiado o con una de menos → «decisiones: …»; con el bueno, no",
       all(any(x.startswith("decisiones:") for x in AC.comprueba_evaluacion(B)) for B in (sin, otra, falta))
       and not any(x.startswith("decisiones:") for x in AC.comprueba_evaluacion(A)),
       [[x for x in AC.comprueba_evaluacion(B) if x.startswith("decisiones:")] for B in (sin, otra, falta)])
    Aj = json.load(open(a, encoding="utf-8")); Aj["decisiones"][0]["texto"] = "«una vez» = una por máquina"
    am = os.path.join(os.path.dirname(a), "acta_r14_decision_cambiada.json")
    json.dump(Aj, open(am, "w"), indent=1, ensure_ascii=False)
    try:
        AC.lee(am, E13.sha(am)); r = "aceptada"
    except AC.Rechazo as e:
        r = str(e)
    os.remove(am)
    ok("D.3 · lee() de un acta de PRUEBA con una decisión cambiada → Rechazo (también fuera de una evaluación)",
       r != "aceptada" and "decisiones" in r, r[:300])
    res = AC.resumen(A)
    rv = (A.get("revisados") or {}).get("sha256") or ""
    ok("D.4 · el resumen del acta imprime las cinco decisiones y el sha COMPLETO de revisados.json (m3.1)",
       "DECISIONES fijadas en el acta por valor" in res and all("(%s) 2026-11-27 11:20 · %s" % (i, AUTOR) in res for i in TEXTOS)
       and len(rv) == 64 and rv in res, [l for l in res.splitlines() if "DECISIONES" in l or "revisados" in l][:3])
    # ------------------------------------------------------------ el informe, otra vez sobre la misma procedencia y el mismo §13.1
    js = os.path.join(W["td"], "informe_r14.json")
    rc, o, e = E13.informe(W, PY, a, s, [out["Fm"]], E, js)
    I = json.load(open(js)) if rc == 0 and os.path.exists(js) else {}
    ok("D.5 · informe_fase8 (rc 0) imprime las cinco decisiones con su fecha, autor y texto, y las lleva en su JSON por valor",
       rc == 0 and "DECISIONES fijadas en el acta por valor" in o and all(("(%s) 2026-11-27 11:20 · %s" % (i, AUTOR)) in o and t in o
                                                                         for i, t in TEXTOS.items())
       and I.get("decisiones") == D, E13.ult(e) if rc else [l for l in o.splitlines() if l.strip().startswith("(")][:5])
    ok("C.3 · (decisión 3, m3.1) el informe imprime el sha COMPLETO de revisados.json, y = el del acta y el del fichero en disco",
       rc == 0 and len(rv) == 64 and ("sha %s;" % rv) in o and (I.get("revisados") or {}).get("sha256") == rv
       and E13.sha(AC.ab(A, A["revisados"]["fichero"])) == rv, [l for l in o.splitlines() if "revisados" in l][:2])
    S = I.get("seccion_13_1") or {}; ip = S.get("interprete") or {}
    ok("C.4 · (decisión 4) Python del §13.1 %s · C2.5 %s · %s: se apunta y no para; si es distinto, cita la decisión 4" % (
        ip.get("python"), (ip.get("c25_software") or {}).get("python"), "igual" if ip.get("python_igual") else "DISTINTO"),
       rc == 0 and ip.get("librerias_iguales") is True and (("· igual" in o) if ip.get("python_igual") else
                                                           ("DISTINTO: se apunta y no para (decisión 4 del acta, %s)" % AUTOR) in o),
       [l for l in o.splitlines() if "Python del" in l])
    ok("C.6a · (decisión 6) X6 sale DECIDIDA (decisión 6) y la SECUNDARIA la cita; el fallo de la política (5), DECIDIDO; Holm, sin tocar",
       rc == 0 and ("X6; DECIDIDA: decisión 6 del acta, %s" % AUTOR) in o and ("DECIDIDO: decisión 5 del acta, %s" % AUTOR) in o
       and "la pide la decisión 6 del acta" in o and "familia de Holm" in o, [l for l in o.splitlines() if "X6" in l or "menor 4" in l])
    # ------------------------------------------------------------ (2) una evaluación por registro
    ini = lambda: sum(1 for x in E13.regs(reg) if x.get("resultado") == "evaluacion_131_inicio")
    n0 = ini()
    rc2, o2, e2 = E13.conductor(W, PY, a, s, out["apd"])
    ok("C.2a · (decisión 2) el conductor OTRA VEZ con la misma acta y el mismo registro → PARA «ya se evaluó», 0 filas nuevas de inicio",
       rc2 != 0 and "ya se evaluó" in e2 and ini() == n0 == 1, "%s · inicio %d → %d" % (E13.ult(e2), n0, ini()))
    d4 = (A.get("muestra") or {}).get("d4") or {}
    a2, s2, _, d2 = E13.acta(W, F, out["tar"], out["st"], d4.get("ancla_sha256"), d4.get("ensayos_esperados"), "acta_r14_otra.json", PY)
    ok("C.2b · (decisión 2) OTRA acta en la MISMA raíz (con su registro) → escribe_acta no la escribe: las listas generadas ya son de otra acta",
       a2 is None and "ya tiene listas generadas" in str(d2), d2)
    ok("C.2c · (decisión 2) el informe imprime el registro de la apertura y «el registro no se borra ni se mueve»",
       rc == 0 and ("registro del lector de la apertura: %s" % os.path.realpath(reg)) in o
       and ("decisión 2 del acta, %s: el registro no se borra ni se mueve" % AUTOR) in o,
       [l for l in o.splitlines() if "registro del lector" in l])
    # ------------------------------------------------------------ (5) y (6) sobre la función, con filas inventadas
    ep = dict(trial_id="T9", celda=9, politica="C2_x", resultado="Abort", motivo_fin="fallo de la política (excepción en decide): X",
              n_recolocaciones=0, colocaciones=[], fallo_politica="ValueError: X")
    f5 = ME.fila_lazo(ep, None, cat10=dict(excluido=False))
    ok("C.5 · (decisión 5) rt/metricas.fila_lazo con un fallo de la política: abortado, éxito 0, NO excluido, categoría fallo_politica",
       f5["abortado"] == 1 and f5["exito_seguro"] == 0 and f5["excluido"] is False and f5["categoria"] == "fallo_politica"
       and f5["fallo_politica"] == 1, {k: f5[k] for k in ("abortado", "exito_seguro", "excluido", "categoria", "fallo_politica")})
    sp = importlib.util.spec_from_file_location("informe_fase8_r14", os.path.join(RT, "informe_fase8.py"))
    IF = importlib.util.module_from_spec(sp); sp.loader.exec_module(IF); IF.AC, IF.ME = AC, ME

    def fila(t, p, exito=1, excl=False, fpol=0):
        return dict(trial_id=t, trabajo="RT_%s__%s" % (p, t), politica=p, celda=int(t[1:]), exito_seguro=exito, t_cruce=5.0, holgura_min=0.05,
                    n_recolocaciones=0, n_replanificaciones=0, n_recuperaciones=0, n_oscilaciones=0, choque_o_parada=0, abortado=1 - exito,
                    motivo_fin="x", categoria=10 if excl else ("fallo_politica" if fpol else None), excluido=excl,
                    motivo_exclusion="registro: algo" if excl else None, fallo_politica=fpol)
    pols = ["B1", "C2", "C2.5"]
    filas = [fila(t, p) for t in ("T1", "T2", "T3") for p in pols if (t, p) not in (("T2", "C2.5"), ("T3", "C2"))]
    filas += [fila("T2", "C2.5", excl=True), fila("T3", "C2", exito=0, fpol=1)]
    R6 = IF.cuenta(filas, pols, 50)
    sec = R6["secundaria_exclusion_como_no_exito"]
    ok("C.6b · (decisión 6) X6 sobre la función: T2 excluido en C2.5 sale de TODAS (comunes 2 de 3, n = 2 en cada política); "
       "SECUNDARIA: C2.5 2/3 con 1 exclusión como no éxito, B1 3/3",
       R6["comunes"] == 2 and R6["ensayos"] == 3 and all(R6["lazo"][p]["n"] == 2 for p in pols)
       and (sec["C2.5"]["exitos"], sec["C2.5"]["n"], sec["C2.5"]["excluidos_como_no_exito"]) == (2, 3, 1)
       and (sec["B1"]["exitos"], sec["B1"]["n"]) == (3, 3), (R6["comunes"], {p: R6["lazo"][p]["n"] for p in pols}, sec))
    ok("C.5b · (decisión 5) … y el fallo de C2 en T3 cuenta en n como no cruzar: C2 éxito 1/2 en los comunes, fallos_politica 1, SECUNDARIA C2 2/3 sin exclusiones",
       R6["fallos_politica"]["C2"] == 1 and R6["lazo"]["C2"]["exito_seguro"]["media"] == 0.5
       and (sec["C2"]["exitos"], sec["C2"]["n"], sec["C2"]["excluidos_como_no_exito"]) == (2, 3, 0),
       (R6["fallos_politica"], R6["lazo"]["C2"]["exito_seguro"], sec["C2"]))
    # ------------------------------------------------------------ menores de la revisión 13
    LD = E13.DF._mod(F["D4"], "lector_d4")
    doc = LD.raiz_del_acta.__doc__ or ""
    ok("m1.1 · el docstring de lector_d4.raiz_del_acta dice «una por registro» y ya no «una por máquina con lo que ya está en el acta»",
       "UNA APERTURA Y UNA EVALUACIÓN POR REGISTRO" in doc and "una por máquina con lo que ya está" not in re.sub(r"\s+", " ", doc), doc[:200])
    src = open(os.path.join(RT, "rt", "acta.py"), encoding="utf-8").read()
    ok("m6 · el comentario de MAPAS_D4_EVAL ya no dice que la a6000 no se ha medido, y dice cuándo se midió rva_1",
       "(rva_1) NO se ha medido" not in src and "rva_1 medido el 27-nov-2026" in src)
    rec = {"lector_d4.py": E13.sha(os.path.join(F["D4"], "lector_d4.py")), "plan_lazo.py": E13.sha(os.path.join(RT, "plan_lazo.py")),
           "config_d4.json": E13.sha(os.path.join(F["D4"], "config_d4.json")), "evalua_131.py": E13.sha(os.path.join(F["D4"], "evalua_131.py"))}
    ok("K.0 · RECETA_EVAL = el lector, plan_lazo.py, config_d4.json y evalua_131.py de este árbol", rec == AC.RECETA_EVAL,
       {k: (v[:16], str(AC.RECETA_EVAL.get(k))[:16]) for k, v in rec.items()})
