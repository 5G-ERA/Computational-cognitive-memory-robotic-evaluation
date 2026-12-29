#!/usr/bin/env python3
"""Adaptador: el C2.5 congelado de la pieza c25/ con la interfaz que espera ccm.py · 25-nov-2026.

  carga(RUTA/C25_CONGELADO.json) → objeto con .caracteristicas, .prob(filas), .umbral, .calibracion_d3, .sha256, .avisos

[C] escrito contra c25/c25_modelo.py (C25Congelado.probabilidad) y c25/c25_comun.py (rasgos(), F_C25_V1) tal como
estaban a las 15:04 del 25-nov. Necesita numpy/sklearn/joblib: se corre con c25/.venv/bin/python3 (ccm.py es sólo
biblioteca estándar y corre con ese mismo intérprete).

ECE que se pasa a la regla R1: la FUERA DE PLIEGUE en D3 del ganador (seleccion.ganador_metricas_oof_D3.ece_10), no la de
«d3_tras_congelar_en_muestra»: el calibrador final se reajusta con todo D3, así que la ECE en muestra es optimista.
"""
import hashlib, json, math, os, sys

C25_DIR = os.environ.get("C25_DIR") or os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "c25")
CAMPOS = ("est_d", "est_l", "est_theta", "cov_xx", "cov_yy", "cov_yawyaw", "left_clearance", "right_clearance")
RADIO = 1.2  # analiza_rc.Celdas.lados: None = nada ocupado a ≤ 1,2 m de ese lado


class C25ParaCCM:
    caracteristicas = list(CAMPOS)

    def __init__(self, manifiesto, obj, sha):
        self.m, self.obj, self.sha256 = manifiesto, obj, sha
        self.umbral = float(obj.umbral)
        if abs(self.umbral - float(manifiesto["umbral"]["valor"])) > 1e-12:
            sys.exit("umbral del joblib ≠ umbral del manifiesto")
        oof = (manifiesto.get("seleccion") or {}).get("ganador_metricas_oof_D3") or {}
        self.calibracion_d3 = ({"ece": float(oof["ece_10"]), "n": oof.get("n"), "brier": oof.get("brier"),
                                "origen": "C25_CONGELADO.json · seleccion.ganador_metricas_oof_D3.ece_10 (fuera de pliegue, 10 cajas)"}
                               if oof.get("ece_10") is not None else None)
        if manifiesto["umbral"].get("alfa_no_alcanzado"):
            print("AVISO: el C2.5 congelado lleva alfa_no_alcanzado: true — decírselo a Renxi antes de usar el CCM", file=sys.stderr)
        self.avisos = {"holgura_nula_sustituida_por_radio": 0, "alfa_no_alcanzado": bool(manifiesto["umbral"].get("alfa_no_alcanzado"))}

    def prob(self, filas):
        import c25_comun
        F = []
        for r in filas:
            r = dict(r)
            for c in ("left_clearance", "right_clearance"):
                if r.get(c) is None:
                    r[c] = RADIO; self.avisos["holgura_nula_sustituida_por_radio"] += 1
            F.append(r)
        p = self.obj.probabilidad(c25_comun.rasgos(F))
        return [float(x) for x in p]


def carga(ruta):
    sys.path.insert(0, C25_DIR)
    import c25_modelo
    man = json.load(open(ruta))
    if man.get("rasgos", {}).get("version") != "F_C25_V1":
        sys.exit("versión de rasgos de C2.5 desconocida para este adaptador: %r" % man.get("rasgos", {}).get("version"))
    jl = os.path.join(os.path.dirname(os.path.abspath(ruta)), man["congelado"]["fichero"])
    sha = hashlib.sha256(open(jl, "rb").read()).hexdigest()
    if sha != man["congelado"]["sha256"]:
        sys.exit("el joblib no casa con el sha del manifiesto: %s ≠ %s" % (sha, man["congelado"]["sha256"]))
    return C25ParaCCM(man, c25_modelo.carga(jl), sha)
