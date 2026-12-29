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
"""
import hashlib, json, os, sys
from . import politicas as PO

C25_DIR = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "c25"))


def sha(ruta):
    return hashlib.sha256(open(ruta, "rb").read()).hexdigest()


def carga(tipo, rutas, cfg, rango, c25_dir=C25_DIR):
    usados = {}
    if tipo == "B1":
        return PO.PoliticaB1(), usados, []
    if tipo == "C2.5":
        sys.path.insert(0, c25_dir)
        import c25_modelo
        (r,) = rutas; usados[r] = sha(r)
        m = c25_modelo.carga(r)
        if getattr(m, "features_version", None) not in (None, "F_C25_V1"):
            sys.exit("C2.5: versión de rasgos %r distinta de F_C25_V1 (la de rasgos_c25)" % m.features_version)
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
        C = LC.ConsensoC2.desde_json(d) if tipo == "C2" else LC.ConsensoC3.desde_json(d, verifica=True)
        informe = [dict(fichero=r, valida=True, semantica=d["esquema"], k=d["k"], n=d["n"], llamadas_validas=d.get("llamadas_validas"),
                        ida_y_vuelta=(tipo == "C3"), llm_comun_sha256=sha(os.path.join(PO.LLM_DIR, "llm_comun.py")))]
        return PO.PoliticaLLM(C, tipo), usados, informe
    raise ValueError(tipo)
