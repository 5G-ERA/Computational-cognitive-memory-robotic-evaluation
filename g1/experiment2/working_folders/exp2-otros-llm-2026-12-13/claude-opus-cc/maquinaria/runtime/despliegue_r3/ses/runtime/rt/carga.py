#!/usr/bin/env python3
"""Carga de las políticas congeladas para la interfaz común · 25-nov-2026.

  B1            → PoliticaB1
  C2.5          → c25_modelo.carga(<artefacto .joblib>) (objeto con probabilidad(X) y umbral) → PoliticaC25
  C2 / C3       → UN fichero politica_consenso_C2.json / politica_consenso_C3.json, el que escribe
                  `llm/corre_llm.py consenso` (las salidas válidas + la regla de llm_comun). Se carga con
                  llm_comun.ConsensoC2/ConsensoC3.desde_json —la misma clase que dio las decisiones sobre D3— y se
                  envuelve en PoliticaLLM. C3 comprueba la ida y vuelta: rehace las celdas desde sus salidas y exige
                  que sean las del fichero. Su (k, n) tiene que ser un escalón de la configuración del runtime
                  (E0 4 de 5 o E1 8 de 10, la escalera de llm_comun) y sus llamadas válidas estar en 1…n.
Todo fichero cargado se devuelve con su sha256, para el manifiesto de congelado que pide metricas.abre_d4.

RONDA 4 (26-nov-2026, REVISION_RONDA3 §2.2 y §2.3; runtime_humo/RONDA4.md):
  · se niega (sys.exit) con un artefacto o un rango marcado como falso o sintético (rt/falsas.py: ruta o contenido);
  · C2/C3: el sha del llm_comun.py desplegado se compara con el del congelado (llm_comun.sha256_politicas del
    congelado.json de la carpeta del runtime, si existe) y con el «llm_comun_sha256» de la política, si lo trae; si no
    casan, se niega. Sin congelado al lado (pruebas en el Mac) se dice en el informe: llm_comun_congelado = None.

RONDA 5 (26-nov-2026, REVISION_RONDA4 §1.1, §1.4, §3.2, §3.3; runtime_humo/RONDA5.md):
  · G-A: C2/C3 sólo se cargan si salen de una corrida REAL de corre_llm.py (rt/procedencia.corrida: corrida.json con modo
    «real» y autorización, validacion.json y llamada_<k>.txt al lado y casando), y con el llm_comun de esa corrida = el
    desplegado.
  · estricto=False (corrida de C2/C3 y manifiesto de C2.5 no exigidos) sólo lo pasan las baterías de prueba desde Python,
    sobre artefactos inventados en un temporal; planta_ros.py y prueba_carga.py no lo pasan nunca. El C2.5 retirado se niega igual.
  · G-D: el C2.5 del 25-nov (b849b6de…, recogida v1) se niega; con un congelado, el sha del joblib tiene que ser c25.sha256.
  · la marca de falso se mira sobre el FICHERO ENTERO del rango (rango_ruta), no sólo sobre rango["rango"];
  · congelado=RUTA: el congelado con el que se compara (por defecto RT/congelado.json, el de corre_rt.sh).

RONDA 15 (27-nov-2026, REVISION_RONDA14 G2; runtime_humo/RONDA15.md): con estricto, una corrida C2/C3 validada con OTRO llm_comun que
el desplegado sólo se carga si el acta lo DECLARA («llm_comun_validacion») con la pareja fijada por valor en
rt/procedencia.LLM_COMUN_EQUIVALENTES y la equivalencia del código de esa condición demostrada AHORA (rt/acta.llm_de_corrida →
rt/procedencia.llm_de_corrida). Sin estricto (baterías): si la POLÍTICA trae el campo «llm_comun_sha256» y no es el desplegado, se
niega; si NO lo trae (las C2/C3 de verdad no lo llevan: ConsensoC2/C3.a_json no lo escribe), no se mira con qué llm_comun se validó
ni su corrida (RONDA 16, REVISION_RONDA15 m3: dicho como es; es de antes de la ronda 15 y sólo lo usan las baterías desde Python;
planta_ros.py y prueba_carga.py llaman siempre con estricto).

RONDA 6 (26-nov-2026, REVISION_RONDA5 §4 y menor 1; runtime_humo/RONDA6_ACTA.md):
  · con estricto (siempre, salvo las baterías desde Python), acta=RUTA y acta_sha=SHA OBLIGATORIOS: el congelado tiene que
    ser el del runtime del acta y escrito con ella, los artefactos los del acta con su sha (lista blanca) y el rango también;
    C2/C3: la carpeta ENTERA de su corrida con el árbol del acta;
  · C2.5: features_version obligatoria (F_C25_V1; un C25Adaptado sin ella no carga con estricto) y el umbral del OBJETO
    (el que usa el runtime, self.m.umbral) = el del manifiesto = el del acta.
"""
import hashlib, json, os, sys
from . import politicas as PO
from . import falsas as FA
from . import procedencia as PR
from . import acta as AC

CONGELADO = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "congelado.json")

C25_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "c25"))


def sha(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


def llm_del_congelado(ruta=None):
    """llm_comun.sha256_politicas del congelado de la carpeta del runtime; None si no hay congelado."""
    ruta = ruta or CONGELADO
    if not os.path.isfile(ruta):
        return None
    return (json.load(open(ruta)).get("llm_comun") or {}).get("sha256_politicas") or "SIN_LLM_COMUN_EN_EL_CONGELADO"


def carga(tipo, rutas, cfg, rango, c25_dir=C25_DIR, rango_ruta=None, congelado=None, estricto=True, acta=None, acta_sha=None):
    usados = {}
    m = FA.en_dict(rango) if isinstance(rango, dict) else None
    if m:
        sys.exit("rango marcado como FALSO o sintético: %s (no se carga ninguna política)" % m)
    if rango_ruta:                                                    # RONDA 5: el fichero entero, no sólo rango["rango"]
        m = FA.marca(rango_ruta)
        if m:
            sys.exit("fichero del rango marcado como FALSO o sintético: %s (no se carga ninguna política)" % m)
    cong_ruta = congelado or CONGELADO
    for r in rutas:
        m = FA.marca(r)
        if m:
            sys.exit("%s: artefacto marcado como FALSO o sintético: %s" % (tipo, m))
    A = None
    if estricto:                                                      # RONDA 6: sólo lo que está en el acta
        try:
            A = AC.lee(acta, acta_sha)
        except AC.Rechazo as e:
            sys.exit("%s: %s (no se carga ninguna política sin el acta)" % (tipo, e))
        if not os.path.isfile(cong_ruta):
            sys.exit("%s: no existe el congelado %s" % (tipo, cong_ruta))
        if (json.load(open(cong_ruta)).get("acta") or {}).get("sha256") != A["_sha"]:
            sys.exit("%s: el congelado %s no se escribió con el acta %s" % (tipo, cong_ruta, A["_sha"][:16]))
        if os.path.realpath(os.path.join(AC.ab(A, A["rt"]), "congelado.json")) != os.path.realpath(cong_ruta):
            sys.exit("%s: el congelado %s no es el del runtime del acta (%s)" % (tipo, cong_ruta, A["rt"]))
        if sorted(os.path.realpath(r) for r in rutas) != sorted(os.path.realpath(AC.ab(A, r)) for r in (A.get("politicas") or {}).get(tipo, ["(no está)"])):
            sys.exit("%s: los artefactos %s no son los del acta %s" % (tipo, rutas, (A.get("politicas") or {}).get(tipo)))
        try:
            for r in rutas:
                AC.en_blanca(A, r, "artefacto de %s" % tipo)
            if rango_ruta:
                AC.en_blanca(A, rango_ruta, "rango")
        except AC.Rechazo as e:
            sys.exit("%s: %s" % (tipo, e))
    if tipo == "B1":
        return PO.PoliticaB1(), usados, []
    if tipo == "C2.5":
        sys.path.insert(0, c25_dir)
        import c25_modelo
        (r,) = rutas; usados[r] = sha(r)
        if usados[r] in PR.C25_RETIRADOS:                             # RONDA 5 (G-D): siempre
            sys.exit("C2.5: %s: %s" % (r, PR.C25_RETIRADOS[usados[r]]))
        pc = None
        if estricto:
            try:
                pc = PR.c25(r)
            except PR.Rechazo as e:
                sys.exit("C2.5: %s" % e)
        if pc is not None and os.path.isfile(cong_ruta):
            q = json.load(open(cong_ruta)).get("c25") or {}
            if q.get("sha256") != pc["sha256"]:
                sys.exit("C2.5: el joblib es %s y el congelado %s dice %s" % (pc["sha256"][:16], cong_ruta, str(q.get("sha256"))[:16]))
        m = c25_modelo.carga(r)
        fv = getattr(m, "features_version", None)
        if fv not in (None, "F_C25_V1") or (estricto and fv is None):     # RONDA 6: obligatoria con estricto
            sys.exit("C2.5: versión de rasgos %r (tiene que ser F_C25_V1, la de rasgos_c25)" % fv)
        if pc is not None:                                            # RONDA 6: el umbral del OBJETO = el del manifiesto
            if not isinstance(getattr(m, "umbral", None), (int, float)) or abs(float(m.umbral) - float(pc["umbral"])) > 1e-12:
                sys.exit("C2.5: el objeto trae umbral %r y el manifiesto %r: no se carga" % (getattr(m, "umbral", None), pc["umbral"]))
            if A is not None and ((A.get("c25") or {}).get("sha256") != usados[r] or (A.get("c25") or {}).get("umbral") != pc["umbral"]):
                sys.exit("C2.5: el joblib o su umbral no son los del acta")
        return PO.PoliticaC25(m), usados, []
    if tipo in ("C2", "C3"):
        if len(rutas) != 1:
            sys.exit("%s: se carga UN fichero politica_consenso_%s.json (no las salidas sueltas)" % (tipo, tipo))
        (r,) = rutas; usados[r] = sha(r)
        d = json.load(open(r))
        if d.get("cond") != tipo:
            sys.exit("%s: el fichero es de %s" % (r, d.get("cond")))
        LC = PO.llm_comun()
        esc = sorted(tuple(x) for x in cfg["consenso_k_de_n"])
        if esc != sorted(LC.ESCALONES_CONSENSO):
            sys.exit("%s: la escalera de consenso del runtime %s no es la de llm_comun %s" % (r, esc, list(LC.ESCALONES_CONSENSO)))
        if (d.get("k"), d.get("n")) not in esc:
            sys.exit("%s: k = %s de n = %s en la política, y el runtime sólo carga %s" % (r, d.get("k"), d.get("n"), esc))
        try:
            LC.comprueba_escalon(d)
        except ValueError as e:
            sys.exit("%s: %s" % (r, e))
        hay = sha(os.path.join(PO.LLM_DIR, "llm_comun.py")); cong = llm_del_congelado(cong_ruta)
        if cong is not None and cong != hay:
            sys.exit("%s: llm_comun.py desplegado %s ≠ el del congelado %s" % (r, hay, cong))
        if d.get("llm_comun_sha256") and d["llm_comun_sha256"] != hay:
            m = AC.llm_de_corrida(A, tipo, d["llm_comun_sha256"]) if A is not None else ["sin acta"]   # RONDA 15: sólo con estricto
            if m:
                sys.exit("%s: la política dice llm_comun %s y el desplegado es %s: %s" % (r, d["llm_comun_sha256"], hay, "; ".join(m)))
        corr = None
        if estricto:                                                  # RONDA 5 (G-A): corrida REAL al lado
            try:
                corr = PR.corrida(r)
            except PR.Rechazo as e:
                sys.exit("%s: %s" % (tipo, e))
            if corr["llm_comun_sha256"] != hay:                       # RONDA 15: la forma DECLARADA en el acta, y nada más
                m = AC.llm_de_corrida(A, tipo, corr["llm_comun_sha256"])
                if m or (A.get("llm_comun") or {}).get("sha256") != hay or \
                        os.path.realpath(AC.ab(A, (A.get("llm_comun") or {}).get("fichero"))) != os.path.realpath(os.path.join(PO.LLM_DIR, "llm_comun.py")):
                    sys.exit("%s: su corrida se validó con llm_comun %s y el desplegado es %s%s" % (
                        r, corr["llm_comun_sha256"][:16], hay, (": " + "; ".join(m)) if m else " (no es el llm_comun del acta)"))
            try:                                                      # RONDA 6 (G1): la carpeta ENTERA, la del acta
                AC.corrida_en_acta(A, tipo, r)
            except AC.Rechazo as e:
                sys.exit("%s: %s" % (tipo, e))
        C = LC.ConsensoC2.desde_json(d) if tipo == "C2" else LC.ConsensoC3.desde_json(d, verifica=True)
        informe = [dict(fichero=r, valida=True, semantica=d["esquema"], k=d["k"], n=d["n"], llamadas_validas=d.get("llamadas_validas"),
                        ida_y_vuelta=(tipo == "C3"), llm_comun_sha256=hay, llm_comun_congelado=cong,
                        llm_comun_de_la_politica=d.get("llm_comun_sha256"),
                        corrida=None if corr is None else [dict(modo=x["modo"], autorizacion_sha256=x["autorizacion_sha256"],
                                                                validas=x["validas"]) for x in corr["corridas"]],
                        corrida_exigida=bool(estricto), acta_sha256=None if A is None else A["_sha"])]
        return PO.PoliticaLLM(C, tipo), usados, informe
    raise ValueError(tipo)
