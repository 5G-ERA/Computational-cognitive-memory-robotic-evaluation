#!/usr/bin/env python3
"""RONDA 17 (27-nov-2026; runtime_humo/RONDA17.md) · lo de REVISION_RONDA16 (m1, m2, m4, m8) y los cuatro valores por defecto que
Adrián dejó en pie (a–d), sobre código y mundos INVENTADOS. Lo usan pruebas/prueba_ronda17.py (Mac) y el humo de gpuedge. Sin ROS, sin
red, sin modelos de lenguaje.

  PD17  · rt/acta.POR_DEFECTO_EVAL: los cuatro (PDa comillas de la decisión 3, PDb C3 en el §13.1, PDc el rango 6134b7f6…5a51 n 318,
          PDd la fuente sin la frase de historia), con su autor (agente; Adrián los dejó en pie) y diciendo que NO son palabra de Adrián;
          comprueba_por_defecto por valor; una evaluación sin el bloque para; la fuente de las decisiones ya sin «pegó el encargo».
  DEC17 · (d) DEC.0 de ensayo15 compara con runtime/DECISIONES_LITERAL_ANCLA.md y NO se ha debilitado: con el fichero bueno pasa;
          con una copia del fichero con UN carácter cambiado en una decisión, NO pasa (antes no miraba el fichero).
  M17   · m1 «por despliegue» dicho como lectura del agente (metricas, informe, acta); m2 la razón completa en rt/procedencia;
          m4 B1 «LÍNEA BASE SECUNDARIA» en el informe y en el conductor; m8 informe_fase8.familia_incompleta para en una evaluación.
  E17   · sobre la salida del E16 (acta de PRUEBA con C3 construida, D4 FALSA): el acta lleva «por_defecto», el resumen y el informe
          imprimen «VALORES POR DEFECTO DEL AGENTE PRINCIPAL», el informe dice B1 «LÍNEA BASE SECUNDARIA» y «lectura del agente».
F = la de ensayo16 (con DEC).
RONDA 18 (runtime_humo/RONDA18.md; G1 de la revisión 17 y la corrección de Holm del agente principal): cambian las CONDICIONES de
PD17.2 (PDb cita el §13 y el §13.1 del protocolo del 24-nov, literal, y ya no «C2, C2.5 and C3 will be evaluated offline»), M17.1 y
E17.2 (la lectura del agente sobre «por despliegue», con el texto nuevo del informe) y el rótulo de M17.4. No cambia lo que hace el
ensayo."""
import copy, json, os, shutil, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import ensayo13 as E13   # noqa: E402
import ensayo15 as E15   # noqa: E402

sha = E13.sha
RANGO_SHA = "6134b7f63af66f456ea46b4c4af6b356e43087669d787f78fe0529689eb25a51"   # el que dio el encargo de la ronda 17


def _lee(r):
    return open(r, encoding="utf-8").read()


# ------------------------------------------------------------------------------------------------ PD17
def por_defecto(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC   # noqa: E402
    P = {d["id"]: d for d in AC.POR_DEFECTO_EVAL}
    ok("PD17.0 · los cuatro valores por defecto, en orden PDa–PDd, de la decisión 3, la L131, el rango y la fuente",
       list(P) == ["PDa", "PDb", "PDc", "PDd"] and [P[k]["de"] for k in P] == ["3", "L131", "rango", "fuente"], list(P))
    ok("PD17.1 · cada uno con su autor (el agente principal; «Adrián lo dejó en pie (no lo contestó en contra)») y la fuente diciendo "
       "que NO es palabra de Adrián", all(d["autor"].startswith("agente principal") and "no lo contestó en contra" in d["autor"]
                                           and "NO es palabra de Adrián" in d["fuente"] for d in P.values()), "")
    ok("PD17.2 · PDa: la 3 con las comillas de código (y la decisión 3 las trae); PDb: C3 en el §13.1 con la cita del §13 y del §13.1 del "
       "protocolo del 24-nov (RONDA 18, G1 de la revisión 17); PDc: el "
       "rango 6134b7f6…5a51 y n 318 (y RANGO_D2A_PROPUESTO igual); PDd: DEC.0 contra el fichero",
       "`revisados.json`" in P["PDa"]["texto"] and next(d for d in AC.DECISIONES_EVAL if d["id"] == "3")["texto"].startswith("`revisados.json`")
       and "«Evaluate B1, C2, C2.5, and C3 on D4.»" in P["PDb"]["texto"] and "«C2 and C3 agreement with C2.5»" in P["PDb"]["texto"]
       and "§13.1" in P["PDb"]["texto"] and "24-nov" in P["PDb"]["texto"] and "evaluated offline" not in P["PDb"]["texto"]
       and RANGO_SHA in P["PDc"]["texto"] and "n 318" in P["PDc"]["texto"]
       and AC.RANGO_D2A_PROPUESTO == dict(sha256=RANGO_SHA, n=318, procedimiento=AC.RANGO_D2A_PROPUESTO.get("procedimiento"))
       and "DECISIONES_LITERAL_ANCLA.md" in P["PDd"]["texto"], "")
    A = dict(por_defecto=copy.deepcopy(AC.POR_DEFECTO_EVAL))
    B = copy.deepcopy(A); B["por_defecto"][2]["texto"] = B["por_defecto"][2]["texto"].replace("318", "319")
    C = copy.deepcopy(A); C["por_defecto"] = C["por_defecto"][:3]
    ok("PD17.3 · comprueba_por_defecto: iguales → nada; n 319 en PDc → lo dice (PDc); falta uno → lo dice; sin el bloque → lo dice",
       AC.comprueba_por_defecto(A) == [] and "PDc" in " ".join(AC.comprueba_por_defecto(B)) and AC.comprueba_por_defecto(C)
       and AC.comprueba_por_defecto({}), (AC.comprueba_por_defecto(B), AC.comprueba_por_defecto(C)))
    fuentes = [d["fuente"] for d in AC.DECISIONES_EVAL]
    ok("PD17.4 · (d, m3) la fuente de las cinco decisiones ya no lleva la frase escrita para DEC.0 («pegó el encargo», «Hasta la ronda 15»)",
       all("pegó el encargo" not in f and "Hasta la ronda 15" not in f for f in fuentes), fuentes[0][-120:])
    ok("PD17.5 · una evaluación sin «por_defecto» no pasa comprueba_evaluacion (lo nombra)",
       any("por defecto" in m for m in AC.comprueba_evaluacion(dict(tipo="evaluacion"))) if _evaluacion_no_revienta(AC) else False, "")
    lin = AC.lineas_por_defecto(A)
    ok("PD17.6 · el resumen del acta los imprime aparte: «VALORES POR DEFECTO DEL AGENTE PRINCIPAL que Adrián dejó en pie … NO son "
       "palabra de Adrián», con los cuatro", lin and "VALORES POR DEFECTO DEL AGENTE PRINCIPAL" in lin[0] and "NO son palabra de Adrián" in lin[0]
       and all(("(%s," % k) in " ".join(lin) for k in P), lin[:2])
    return AC


def _evaluacion_no_revienta(AC):
    try:
        AC.comprueba_evaluacion(dict(tipo="evaluacion"))
        return True
    except Exception:
        return False


# ------------------------------------------------------------------------------------------------ DEC17 (d)
def dec0_no_debilitada(F, ok):
    """Corre DEC.0 de ensayo15 dos veces: con el fichero literal bueno y con una copia con un carácter cambiado en la decisión 4."""
    def corre(F2):
        res = {}
        E15.decisiones_y_procedimiento(F2, lambda n, c, d="": res.setdefault(n.split(" ")[0], bool(c)))
        return res.get("DEC.0")
    bueno = corre(F)
    with tempfile.TemporaryDirectory(prefix="r17d_") as T:
        t = _lee(F["DEC"]); malo = os.path.join(T, "DECISIONES_LITERAL_ANCLA.md")
        assert "Python 3.10" in t
        open(malo, "w", encoding="utf-8").write(t.replace("Python 3.10", "Python 3.11", 1))
        cambiado = corre(dict(F, DEC=malo))
        falta = corre(dict(F, DEC=os.path.join(T, "no_existe.md")))
    ok("DEC17.0 · DEC.0 de ensayo15 pasa con runtime/DECISIONES_LITERAL_ANCLA.md", bueno is True, bueno)
    ok("DEC17.1 · … y NO pasa con una copia del fichero con un carácter cambiado (3.10 → 3.11), ni sin el fichero: compara con él, no "
       "con una frase de la fuente", cambiado is False and falta is False, (cambiado, falta))


# ------------------------------------------------------------------------------------------------ M17
def textos(F, ok):
    sys.path.insert(0, F["RT"])
    from rt import acta as AC, metricas as ME   # noqa: E402
    FH = ME.familia_holm({})
    i174 = next(d for d in AC.POSTERIORES_EVAL if d["id"] == "I174")
    inf = _lee(os.path.join(F["RT"], "informe_fase8.py"))
    ok("M17.1 · (m1) «por despliegue» ya no se atribuye a la I174: la fuente de familia_holm no lo dice, lo lleva aparte como "
       "«lectura_del_agente», y el informe y el acta dicen que es lectura del agente",
       "por despliegue" not in FH["fuente"] and "no lo dice la I174" in FH.get("lectura_del_agente", "")
       and "lectura del agente, no lo dice " in inf and "la I174 ni el §21" in inf and "lectura del agente y no lo dice la I174" in i174["en_el_codigo"]
       and "por despliegue" not in i174["texto"], FH)
    pr = _lee(os.path.join(F["RT"], "rt", "procedencia.py"))
    ok("M17.2 · (m2) el comentario de LLM_COMUN_EQUIVALENTES da la razón entera (las cinco cosas, con H3/H4/H8 nombradas y las salidas "
       "de la revisión 16), y sigue diciendo que la pareja la sostiene el sha",
       all(x in pr for x in ("LA PAREJA LA SOSTIENE EL SHA FIJADO", "rv16_fuera_del_cierre.out", "rv16_alias.out", "H3 X[…][…] =",
                             "H4 un alias que muta", "H8 __ior__", "ninguna «:=»", "sólo de cosas inmutables",
                             "no ve un alias dentro de un «or»")), "")
    ev = _lee(os.path.join(F["D4"], "evalua_131.py"))
    ok("M17.3 · (m4) B1 es «LÍNEA BASE SECUNDARIA» en el informe y «línea base secundaria» en la decisión del conductor; «referencia "
       "secundaria» ya no se imprime",
       "B1: LÍNEA BASE SECUNDARIA" in inf and "B1: REFERENCIA SECUNDARIA" not in inf
       and "va como línea base secundaria\")" in ev and "va como referencia secundaria\")" not in ev
       and "LÍNEA BASE SECUNDARIA" in next(d for d in AC.POSTERIORES_EVAL if d["id"] == "L131")["en_el_codigo"], "")
    IF = E15._mod("informe_fase8_r17", os.path.join(F["RT"], "informe_fase8.py"))
    H3 = dict(no_hechas=[]); H1 = dict(no_hechas=["C3 vs C2.5", "C3 vs C2"])
    ok("M17.4 · (m8; RONDA 18: la familia son las 6) familia_incompleta: evaluación con alguna de la familia no hecha → motivo (las nombra); evaluación con todas → None; "
       "prueba con no hechas → None (como antes)",
       IF.familia_incompleta("evaluacion", H1) and "C3 vs C2.5" in IF.familia_incompleta("evaluacion", H1)
       and IF.familia_incompleta("evaluacion", H3) is None and IF.familia_incompleta("prueba", H1) is None, "")
    ok("M17.5 · (m8) main() llama a familia_incompleta tras cuenta() y PARA con su motivo antes de imprimir nada",
       "mf = familia_incompleta(A[\"tipo\"], R[\"holm\"])" in inf and inf.index("mf = familia_incompleta(") < inf.index("print(texto(I))"), "")


# ------------------------------------------------------------------------------------------------ E17 (sobre la salida del E16)
def sobre_e16(out, ok):
    I = (out or {}).get("I") or {}; o = (out or {}).get("o") or ""
    W, a = (out or {}).get("W"), (out or {}).get("a")
    A = json.load(open(a, encoding="utf-8")) if a and os.path.isfile(a) else {}
    ok("E17.0 · el acta de PRUEBA del E16 lleva «por_defecto» (los cuatro, por valor)",
       [d.get("id") for d in A.get("por_defecto") or []] == ["PDa", "PDb", "PDc", "PDd"], list(A)[:40])
    ok("E17.1 · el informe del E16 lleva los cuatro en su JSON y los imprime aparte («VALORES POR DEFECTO DEL AGENTE PRINCIPAL … NO son "
       "palabra de Adrián»)", [d.get("id") for d in I.get("por_defecto") or []] == ["PDa", "PDb", "PDc", "PDd"]
       and "VALORES POR DEFECTO DEL AGENTE PRINCIPAL" in o and "NO son palabra de Adrián" in o, [l for l in o.splitlines() if "DEFECTO" in l][:3])
    ok("E17.2 · … B1 «LÍNEA BASE SECUNDARIA» (ninguna «REFERENCIA SECUNDARIA») y Holm «por despliegue … lectura del agente, no lo dice la I174 ni el §21»",
       "LÍNEA BASE SECUNDARIA" in o and "REFERENCIA SECUNDARIA" not in o
       and "una familia por despliegue y por cada cálculo del §13.2 (éste es el de la simulación): lectura del agente, no lo dice la I174 ni el §21" in o,
       [l for l in o.splitlines() if "B1" in l or "Holm" in l][:6])
