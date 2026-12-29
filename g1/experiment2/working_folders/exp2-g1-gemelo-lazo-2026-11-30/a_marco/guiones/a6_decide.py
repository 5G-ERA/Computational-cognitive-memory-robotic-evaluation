#!/usr/bin/env python3
"""A6 · Qué deciden las políticas CONGELADAS, sin modelo, en los casos de salidas/a5_casos.jsonl · 30-nov-2026 (2ª pasada).

COPIA ADAPTADA de exp2-g1-calibracion-mapa-2026-11-29/guiones/g1_decide_cal.py (ése no se toca). Lo que NO cambia:
  · el runtime se usa como librería, sin tocarlo: rt/carga.carga (estricto=False), rt/supervisor.guardas y contexto,
    politica.decide; el paso de decisión es el de supervisor.episodio, líneas 78–87 (función paso(), copiada tal cual);
  · los ficheros de C2, C3 y C2.5 se comprueban por su sha256 contra las constantes de rt/acta.py ANTES de cargarlos;
  · de cada política sólo sale: acción, posición objetivo y motivo corto (y, de C2.5, p y umbral). Nada de su contenido.
Lo que cambia:
  · no importa g1_cortes (sólo se usaba su BASE); las rutas salen de comun_a;
  · los casos se leen de salidas/a5_casos.jsonl (estados reales y paradas del gemelo, con la holgura de A5), o del
    fichero que diga --casos (a7_alternativas.py: las mismas paradas en las otras lecturas del marco);
  · la incertidumbre va en CINCO variantes: ausente (None) · baja · media · alta (rellenos.json de anoche) · ceros;
  · de cada posición objetivo se apunta además si rt.politicas.colocable la da por válida y su holgura en el mapa de Nav2.

  /usr/bin/python3 -I a6_decide.py --pol B1,C2,C3 --salida ../salidas/a6_parte_B1_C2_C3.jsonl
  <venv de C2.5>/bin/python -I a6_decide.py --pol C2.5 --salida ../salidas/a6_parte_C25.jsonl
"""
import argparse, hashlib, json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K

SES = K.SES
RT = K.RT
MV = K.BASE + "/sesion_2026-11-26_recogida_v2"
RANGO = MV + "/runtime_humo/ronda16/rango_propuesto/rango_D2A_p99.json"
NAV = K.NAV
sys.path.insert(0, RT)
from rt import carga as CA, config as CF, supervisor as S, politicas as PO, acta as AC, geometria as G   # noqa: E402

RUTAS = {"B1": [],
         "C2": [MV + "/c2c3_mantle/kimi-k2.5/real/C2/corridas/C2_E0/politica_consenso_C2.json"],
         "C3": [MV + "/c2c3_mantle/kimi-k2.5/real/C3/corridas/C3_E0/politica_consenso_C3.json"],
         "C2.5": [MV + "/construccion/c25/congelado_E0/c25_congelado.joblib"]}
SHA = {"C2": AC.POLITICAS_LLM_EVAL["C2"], "C3": AC.POLITICAS_LLM_EVAL["C3"], "C2.5": AC.C25_V2_SHA}
COV = ("cov_xx", "cov_xy", "cov_yy", "cov_yawyaw")


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def paso(pol, e, mapa, cfg, rango, con_guardas=True):
    """supervisor.episodio, líneas 78–87."""
    g = S.guardas(e, cfg) if con_guardas else None
    ctx = S.contexto(e, mapa, cfg, rango)
    try:
        dec = PO.Decision(PO.ABORT, g) if g else pol.decide(e, ctx)
    except Exception as ex:                                              # noqa: BLE001
        dec = PO.Decision(PO.ABORT, "fallo de la política (excepción en decide): %s: %s" % (type(ex).__name__, str(ex)[:120]))
    obj = dec.get("objetivo")
    return dict(guarda=g, accion=dec["accion"], motivo=dec["motivo"], objetivo=None if obj is None else [round(float(x), 4) for x in obj],
                p=None if dec.get("p") is None else round(float(dec["p"]), 6), dentro_rango=bool(ctx.dentro))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--pol", required=True); ap.add_argument("--salida", required=True)
    ap.add_argument("--casos", default=K.SAL + "/a5_casos.jsonl")
    a = ap.parse_args(); pols = a.pol.split(",")
    cfg = CF.valores(json.load(open(RT + "/config_runtime_p99_D2A.json")))
    assert sha(RANGO) == AC.RANGO_D2A_PROPUESTO["sha256"], "el rango no es el del acta"
    rango = json.load(open(RANGO))["rango"]
    assert sha(SES + "/llm/llm_comun.py") == AC.LLM_COMUN_EVAL, "llm_comun.py no es el del acta"
    C = K.lee_jsonl(a.casos)
    R = json.load(open(K.RELLENOS))
    VAR = [("ausente", None), ("baja", R["cov"]["baja"]), ("media", R["cov"]["media"]), ("alta", R["cov"]["alta"]), ("ceros", dict.fromkeys(COV, 0.0))]

    mapa, info = None, dict(hecho=K.ahora(), guion="a6_decide.py", python=sys.version.split()[0], politicas={}, cfg={k: cfg[k] for k in (
        "sigma_pos_max", "sigma_yaw_max", "holgura_min", "fuera_de_rango_no_cruza", "c25_busqueda", "max_recolocaciones")}, rango=rango,
        casos=len(C), fichero_de_casos=a.casos, variantes=[v[0] for v in VAR])
    if any(p in ("C2", "C3") for p in pols):
        mapa = G.MapaNav(NAV); info["mapa_nav"] = dict(sha256=mapa.sha(), memo_cargado=mapa.carga_memo(RT + "/memo_holguras_nav.json"))
    P = {}
    for p in pols:
        for r in RUTAS[p]:
            assert sha(r) == SHA[p], "%s: el fichero no es el fijado en rt/acta.py" % p
        try:
            pol, usados, _ = CA.carga(p, RUTAS[p], cfg, rango, rango_ruta=RANGO, estricto=False)
        except SystemExit as ex:
            raise RuntimeError("rt/carga se niega a cargar %s: %s" % (p, ex))
        P[p] = pol
        info["politicas"][p] = dict(clase=type(pol).__name__, sha256=[usados[r] for r in RUTAS[p]],
                                    umbral=(float(pol.m.umbral) if p == "C2.5" else None))

    def estado(c, cov):
        e = dict(est_d=c["est_d"], est_l=c["est_l"], est_theta=c["est_theta"], approach_velocity=0.0, angular_velocity=0.0)
        e.update({k: (None if cov is None else cov[k]) for k in COV})
        e["left_clearance"], e["right_clearance"] = c["left_clearance"], c["right_clearance"]
        return e

    n = 0
    with open(a.salida, "w") as fo:
        for c in C:
            for p in pols:
                for nv, cov in VAR:
                    r = paso(P[p], estado(c, cov), mapa, cfg, rango)
                    mas = {}
                    if r["objetivo"] is not None and mapa is not None:
                        lc, rc = mapa.lados_puerta(*r["objetivo"])
                        mas = dict(objetivo_colocable=bool(PO.colocable(mapa, tuple(r["objetivo"]), cfg)), objetivo_holgura=[lc, rc],
                                   objetivo_dentro_rango=bool(PO.dentro_rango(dict(est_d=r["objetivo"][0], est_l=r["objetivo"][1], est_theta=r["objetivo"][2]), rango)))
                    fo.write(json.dumps(dict(grupo=c["grupo"], marco=c["marco"], nombre=c["nombre"], sentido=c["sentido"], lectura=c["lectura"], politica=p,
                                             incertidumbre=nv, est_d=c["est_d"], est_l=c["est_l"], est_theta=c["est_theta"],
                                             left_clearance=c["left_clearance"], right_clearance=c["right_clearance"],
                                             umbral=info["politicas"][p]["umbral"], **r, **mas), ensure_ascii=False) + "\n"); n += 1
    info["decisiones_escritas"] = n
    json.dump(info, open(a.salida[:-6] + "_info.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
