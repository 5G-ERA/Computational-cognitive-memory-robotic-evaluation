#!/usr/bin/env python3
"""O-1 a · ¿usan C2.5, el CCM, la entrada de C3 y su validador EL MISMO H_τ? Sólo datos sintéticos · 25-nov-2026.

  cd ccm && nice -n 15 ../c25/.venv/bin/python3 ../arreglos/comprueba_mismo_H.py
(antes: prueba_ccm.py y prueba_integracion_c25.py, que dejan prueba_sintetica/ccm_c25_1.json con el congelado_a de c25)

Comprueba, celda a celda sobre la rejilla de §11.1:
  H1  el CCM declara R1_TAU_C25 y τ = umbral del C2.5 congelado (manifiesto y joblib);
  H2  H del CCM (unión de las máscaras de TODOS los componentes) = { celdas donde C2.5 decide cross }, con la decisión
      calculada aquí con C25Congelado.decide sobre los mismos rasgos (pose de la celda, holguras y covarianza de
      referencia que usó el CCM);
  H3  adapta_ccm da a C3 threshold = τ, classifier_decision_threshold = τ y el texto de la regla del docx;
  H4  llm_comun.carga_ccm sobre esa entrada: las celdas seleccionadas (las que valida_c3 admite) ⊆ H.
"""
import json, os, subprocess, sys, tempfile

AQUI = os.path.dirname(os.path.abspath(__file__)); BASE = os.path.dirname(AQUI)
sys.path[:0] = [os.path.join(BASE, "ccm"), os.path.join(BASE, "c25"), os.path.join(BASE, "llm")]
import _hilos  # noqa: F401,E402
import numpy as np  # noqa: E402
import ccm  # noqa: E402
import c25_comun as K  # noqa: E402
from c25_modelo import carga  # noqa: E402
import llm_comun as L  # noqa: E402

CCM1 = os.path.join(BASE, "ccm", "prueba_sintetica", "ccm_c25_1.json")
MAN = os.path.join(BASE, "c25", "prueba_sintetica", "congelado_a", "C25_CONGELADO.json")
GEO = os.path.join(BASE, "ccm", "prueba_sintetica", "sint_geometria.json")
res = []


def ok(n, c, d=""):
    res.append(bool(c)); print("%-8s %s  %s" % ("PASA" if c else "NO PASA", n, d), flush=True)


m = json.load(open(CCM1)); man = json.load(open(MAN))
obj = carga(os.path.join(os.path.dirname(MAN), "c25_congelado.joblib"))
R1 = m["reglas"]["R1_alto_exito"]
ok("H1 CCM con R1_TAU_C25 y τ = umbral de C2.5 (manifiesto y joblib)",
   R1["regla"] == ccm.R1_TAU_C25 and R1["tau_alto_exito"] == man["umbral"]["valor"] == obj.umbral,
   "τ %.4f · t* manifiesto %.4f · joblib %.4f" % (R1["tau_alto_exito"], man["umbral"]["valor"], obj.umbral))

rej = ccm.Rejilla(m["rejilla"]["spec"])
H = set()
for c in m["componentes"]:
    for a, n in c["mascara_rle"]:
        H.update(range(a, a + n))
geo = ccm.GeometriaAnalitica(GEO); izq, der = geo.tabla(rej)
ref = m["condicion_referencia"]
radio = 1.2
filas = []
for f in range(rej.N):
    d, l, t = rej.pose(f)
    filas.append(dict(est_d=d, est_l=l, est_theta=t, cov_xx=ref["cov_xx"], cov_yy=ref["cov_yy"], cov_yawyaw=ref["cov_yawyaw"],
                      left_clearance=radio if izq[f] is None else izq[f], right_clearance=radio if der[f] is None else der[f]))
dec = obj.decide(K.rasgos(filas))
cross = {f for f in range(rej.N) if dec[f] == 1}
ok("H2 H del CCM = celdas donde C2.5 decide cross (mismo τ, celda a celda)", H == cross,
   "|H| %d · |cross| %d · solo en H %d · solo en cross %d" % (len(H), len(cross), len(H - cross), len(cross - H)))

with tempfile.TemporaryDirectory() as td:
    sal = os.path.join(td, "entrada_ccm.json")
    p = subprocess.run([sys.executable, os.path.join(BASE, "llm", "adapta_ccm.py"), CCM1, sal], capture_output=True, text=True)
    e = json.load(open(sal)) if p.returncode == 0 else {}
    s = e.get("source", {})
    ok("H3 entrada de C3: threshold = τ de C2.5 y texto de la regla del docx",
       p.returncode == 0 and s.get("threshold") == obj.umbral == s.get("classifier_decision_threshold")
       and s.get("threshold_rule_id") == "R1_TAU_C25" and "own decision threshold" in s.get("threshold_rule", "")
       and "calibration error" not in s.get("threshold_rule", ""),
       (s.get("threshold_rule") or p.stderr)[-160:])
    if p.returncode == 0:
        C = L.carga_ccm(sal); rl = C["rejilla_obj"]
        def plano(c):
            st = rl.estado(c)
            return rej.mas_cercano(st["est_d"], st["est_l"], st["est_theta"])
        sel = {plano(c) for c in C["celdas_seleccionadas"]}
        ok("H4 celdas que valida_c3 admite ⊆ H del CCM", None not in sel and sel <= H,
           "%d celdas seleccionadas, %d fuera de H" % (len(sel), len(sel - H)))
print("\n%d de %d pasan" % (sum(res), len(res))); sys.exit(0 if all(res) else 1)
