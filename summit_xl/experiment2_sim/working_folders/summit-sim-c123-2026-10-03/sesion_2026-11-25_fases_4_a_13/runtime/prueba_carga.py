#!/usr/bin/env python3
"""Prueba previa de carga de las políticas del congelado · RONDA 3, 26-nov-2026 (REVISION_FINALES §2.1 y §3.1).

La lanza bucle_rt.py ANTES del primer lote, con el mismo python que corre_rt.sh da a planta_ros.py ($PY_RT, el venv de
C2.5). Para cada política de congelado["politicas"]:
  1. politica_de_trabajo.comprueba (el mismo control que corre_rt.sh antes de arrancar el banco);
  2. rt/carga.carga con la configuración y el rango congelados, como planta_ros.main (B1 con la guarda de incertidumbre
     según guarda_incertidumbre_aplica_a_B1, igual que planta_ros);
  3. UNA decisión (guardas comunes del supervisor + politica.decide) en un estado SINTÉTICO fijo: d 0,70 m, l 0, θ 0°,
     covarianza pequeña y 5 cm de holgura a cada lado, con un mapa falso que da esas holguras en cualquier pose (sólo para
     que C2/C3 puedan contestar Target). No es una medida: dice que la política carga y contesta.
No abre ROS, ni datos, ni red, ni llama a ningún modelo. Una línea JSON por política; sale con 0 si todas cargan y deciden
y con 6 si alguna no.

RONDA 4 (26-nov-2026, REVISION_RONDA3 §2.2, §2.3 y §3.4; runtime_humo/RONDA4.md):
  · cada línea dice el ORIGEN de cada artefacto (ruta tal cual y resuelta) y su sha256, y si está marcado como falso o
    sintético (politica_de_trabajo y rt/carga lo rechazan: carga = false);
  · con C2/C3: el sha de llm_comun.py desplegado, el del congelado (llm_comun.sha256_politicas) y si casan;
  · versiones: las del python que corre (numpy, scipy, sklearn, joblib) contra el «software» de C25_CONGELADO.json (el
    manifiesto junto al .joblib de C2.5). Una librería distinta → 6 (PARA). El Python distinto en la versión menor (3.10
    en gpuedge, 3.11 en el manifiesto) se apunta como «aviso» y no para: con el C2.5 congelado se midió |Δp| = 0 en
    estados lejos y cerca del umbral (RONDA3.md §1.1, RONDA4.md).


RONDA 5 (26-nov-2026, REVISION_RONDA4 §1.1, §1.4; runtime_humo/RONDA5.md): politica_de_trabajo exige la corrida REAL de
C2/C3 y el C2.5 elegido (rt/procedencia.py), y rt/carga.carga lo vuelve a mirar al cargar, con ESTE congelado
(congelado=…) y el fichero entero del rango (rango_ruta=…). Cada línea dice además, de C2/C3, el modo y la autorización
de su corrida y, de C2.5, su sha, su umbral y los registros con que se entrenó.

RONDA 6 (26-nov-2026, REVISION_RONDA5 §4; runtime_humo/RONDA6_ACTA.md): con el ACTA. politica_de_trabajo.comprueba_acta y
rt/carga.carga(acta=…, acta_sha=…) sólo aceptan lo que está en el acta con su sha; y cada C2/C3 se REHACE aquí desde los
llamada_k.txt de su corrida con la preparación del acta (llm_comun, sin modelo y sin red): si no da el sha de la política,
carga = false. Cada línea dice el sha del acta y del congelado.

  $PY_RT prueba_carga.py RT/congelado.json --acta ACTA --acta-sha SHA
"""
import hashlib, json, os, platform, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import politica_de_trabajo as PT                                     # noqa: E402
from rt import falsas as FA                                           # noqa: E402
from rt import carga as CA, config as CF, supervisor as S             # noqa: E402
from rt import acta as AC                                             # noqa: E402  (RONDA 6)

ESTADO = dict(est_d=0.70, est_l=0.0, est_theta=0.0, cov_xx=0.0004, cov_xy=0.0, cov_yy=0.0004, cov_yawyaw=0.0003,
              left_clearance=0.05, right_clearance=0.05, approach_velocity=0.0, angular_velocity=0.0)


class MapaFalso:
    def lados_puerta(self, d, l, t):
        return 0.05, 0.05


LIBS = ("numpy", "scipy", "sklearn", "joblib")


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def origenes(pol, man):
    """Origen y sha de cada artefacto de la política, leídos del congelado (antes de comprobar nada)."""
    M = json.load(open(man)); D = os.path.dirname(os.path.abspath(man))
    out = []
    for r in M.get("politicas", {}).get(pol, []):
        ar = r if os.path.isabs(r) else os.path.join(D, r)
        out.append(dict(ruta=r, real=os.path.realpath(ar), sha256=sha(ar) if os.path.isfile(ar) else None,
                        marcada_falsa=FA.marca(ar)))
    return out


def versiones(man):
    """Las versiones de este python contra el software del manifiesto de C2.5 (si el congelado trae C2.5)."""
    ver = dict(python=platform.python_version())
    for lib in LIBS:
        try:
            ver[lib] = __import__(lib).__version__
        except ImportError as e:
            ver[lib] = "NO (%s)" % e
    M = json.load(open(man)); D = os.path.dirname(os.path.abspath(man))
    arts = M.get("politicas", {}).get("C2.5") or []
    if not arts:
        return dict(versiones=ver, manifiesto_c25=None, distintas=[], aviso=None)
    ar = arts[0] if os.path.isabs(arts[0]) else os.path.join(D, arts[0])
    mf = os.path.join(os.path.dirname(ar), "C25_CONGELADO.json")
    if not os.path.isfile(mf):
        return dict(versiones=ver, manifiesto_c25=mf, distintas=["no existe %s" % mf], aviso=None)
    sw = json.load(open(mf)).get("software") or {}
    dist = ["%s: aquí %s, congelado %s" % (lib, ver[lib], sw.get(lib)) for lib in LIBS if str(ver[lib]) != str(sw.get(lib))]
    py = sw.get("python", "")
    aviso = None
    if py.split(".")[:2] != ver["python"].split(".")[:2]:
        aviso = "Python %s aquí y %s en el congelado de C2.5 (anotado; |Δp| medido en RONDA3/RONDA4)" % (ver["python"], py)
    return dict(versiones=ver, manifiesto_c25=mf, software_congelado=sw, distintas=dist, aviso=aviso)


def una(pol, man, acta, acta_sha):
    A = AC.lee(acta, acta_sha)
    d = PT.comprueba_acta("RT_%s__PRUEBA_PREVIA" % pol.replace("C2.5", "C25"), man, AC.ab(A, A["bancos"][0]), AC.ab(A, A["guiones"]),
                          acta, acta_sha)
    cfg = CF.valores(json.load(open(d["RTCFG"]))); rango = json.load(open(d["RANGO"]))["rango"]
    if pol == "B1" and not cfg.get("guarda_incertidumbre_aplica_a_B1", True):
        cfg = dict(cfg, sigma_pos_max=float("inf"), sigma_yaw_max=float("inf"))
    arts = d["ARTEFACTOS"].split() if d["ARTEFACTOS"] else []
    P, usados, informe = CA.carga(pol, arts, cfg, rango, rango_ruta=d["RANGO"], congelado=man, acta=acta, acta_sha=acta_sha)
    rec = None
    if pol in ("C2", "C3"):                                           # RONDA 6 (G1): la política sale de SUS llamadas
        rec = AC.recalcula_desde_acta(A, pol)
        if not rec["igual"]:
            raise RuntimeError("%s rehecha desde sus llamada_k.txt da %s y la política es %s" % (pol, rec["sha256"][:16], rec["politica_sha256"][:16]))
    g = S.guardas(ESTADO, cfg); ctx = S.contexto(ESTADO, MapaFalso(), cfg, rango)
    dec = {"accion": "Abort", "motivo": g} if g else P.decide(ESTADO, ctx)
    r = dict(politica=pol, carga=True, clase=type(P).__name__, usados=usados, informe=informe, guarda=g,
             decision=dec["accion"], motivo=dec["motivo"], objetivo=dec.get("objetivo"), recalculo=rec,
             acta_sha256=A["_sha"], acta_tipo=A["tipo"], congelado_sha256=PT.sha(man))
    M = json.load(open(man))
    if pol == "C2.5":
        r["c25"] = {k: (M.get("c25") or {}).get(k) for k in ("sha256", "umbral", "regla_umbral", "registros_entrenamiento")}
    if pol in ("C2", "C3"):
        r["corrida"] = informe[0].get("corrida")
        r["llm_comun"] = dict(desplegado=informe[0]["llm_comun_sha256"], congelado=informe[0]["llm_comun_congelado"],
                              casan=informe[0]["llm_comun_sha256"] == informe[0]["llm_comun_congelado"])
    return r


def main():
    if len(sys.argv) != 6 or sys.argv[2] != "--acta" or sys.argv[4] != "--acta-sha":
        print(json.dumps(dict(politica=None, carga=False, error="uso: prueba_carga.py CONGELADO --acta ACTA --acta-sha SHA (RONDA 6)"),
                         ensure_ascii=False)); sys.exit(6)
    man, acta, acta_sha = sys.argv[1], sys.argv[3], sys.argv[5]
    try:
        pols = sorted(json.load(open(man))["politicas"])
    except Exception as e:                                           # noqa: BLE001
        print(json.dumps(dict(politica=None, carga=False, error="congelado ilegible: %s" % e), ensure_ascii=False)); sys.exit(6)
    v = versiones(man)
    print(json.dumps(dict(python=sys.executable, **v), ensure_ascii=False), flush=True)
    malas = 1 if v["distintas"] else 0
    for p in pols:
        try:
            org = origenes(p, man)
        except Exception as e:                                       # noqa: BLE001
            org = "no se pudo leer (%s)" % e
        try:
            r = una(p, man, acta, acta_sha)
        except BaseException as e:                                   # noqa: BLE001  (carga usa sys.exit en sus negativas)
            r = dict(politica=p, carga=False, error="%s: %s" % (type(e).__name__, e)); malas += 1
        r["origen"] = org
        print(json.dumps(r, ensure_ascii=False, default=str), flush=True)
    sys.exit(6 if malas else 0)


if __name__ == "__main__":
    main()
