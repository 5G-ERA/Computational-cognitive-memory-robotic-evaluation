#!/usr/bin/env python3
"""Pregunta a las políticas CONGELADAS qué deciden en los 21 estados del G1 (salidas/estados_g1.jsonl). Sin ROS, sin modelo.

El código del runtime se usa como librería, sin tocarlo: rt/carga.carga (estricto=False: sin acta, que es de la fase 8),
rt/supervisor.guardas y rt/supervisor.contexto, y politica.decide. El paso de decisión es el de supervisor.episodio,
líneas 78–87: guarda → si hay guarda, Abort con ese motivo; si no, politica.decide; una excepción de la política = Abort.
Los ficheros de C2, C3 y C2.5 se comprueban por su sha256 contra las constantes de rt/acta.py ANTES de cargarlos.
De cada política sólo sale: acción, posición objetivo y motivo corto (y, de C2.5, p y umbral). Nada de su contenido.

  g1_decide.py --pol B1,C2,C3 --salida PARTE.jsonl      (python con PIL, para el mapa de Nav2)
  g1_decide.py --pol C2.5     --salida PARTE.jsonl      (python del venv de C2.5)
"""
import argparse, hashlib, json, os, sys
sys.dont_write_bytecode = True
import g1_cortes as GC

SES = GC.BASE + "/sesion_2026-11-25_fases_4_a_13"
RT = SES + "/runtime"
MV = GC.BASE + "/sesion_2026-11-26_recogida_v2"
SAL = os.environ["CAL_ESC"]          # [calibración 29-nov] ÚNICO cambio: de qué carpeta lee estados_g1.jsonl, rellenos.json y marco_puerta.json
RANGO = MV + "/runtime_humo/ronda16/rango_propuesto/rango_D2A_p99.json"
NAV = GC.BASE + "/sesion_2026-11-24_linea_base_nav2/detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml"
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
    a = ap.parse_args(); pols = a.pol.split(",")
    cfg = CF.valores(json.load(open(RT + "/config_runtime_p99_D2A.json")))
    assert sha(RANGO) == AC.RANGO_D2A_PROPUESTO["sha256"], "el rango no es el del acta"
    rango = json.load(open(RANGO))["rango"]
    assert sha(SES + "/llm/llm_comun.py") == AC.LLM_COMUN_EVAL, "llm_comun.py no es el del acta"
    E = [json.loads(l) for l in open(SAL + "/estados_g1.jsonl") if l.strip()]
    R = json.load(open(SAL + "/rellenos.json")); M = json.load(open(SAL + "/marco_puerta.json"))
    assert len(E) == 21

    mapa, info = None, dict(python=sys.version.split()[0], politicas={}, cfg={k: cfg[k] for k in (
        "sigma_pos_max", "sigma_yaw_max", "holgura_min", "fuera_de_rango_no_cruza", "c25_busqueda", "max_recolocaciones")}, rango=rango)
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

    def estado(x, cov, holg, d=None, l=None):
        e = dict(est_d=x["est_d"] if d is None else d, est_l=x["est_l"] if l is None else l, est_theta=x["est_theta"],
                 approach_velocity=0.0, angular_velocity=0.0)
        e.update({k: (None if cov is None else cov[k]) for k in COV})
        e["left_clearance"], e["right_clearance"] = (None, None) if holg is None else holg
        return e

    med = M["origen_punto_medio"]
    DESPL = [(aa, bb) for aa in (-0.20, -0.10, 0.0, 0.10, 0.20) for bb in (-0.10, 0.0, 0.10)] + [(med["menos_circulo_eje_m"], med["menos_circulo_lado_m"])]
    n = 0
    with open(a.salida, "w") as fo:
        def apunta(x, p, opcion, relleno, e, con_guardas=True, **mas):
            nonlocal n
            r = paso(P[p], e, mapa, cfg, rango, con_guardas)
            fo.write(json.dumps(dict(nombre=x["nombre"], sentido=x["sentido"], politica=p, opcion=opcion, relleno=relleno,
                                     est_d=round(e["est_d"], 4), est_l=round(e["est_l"], 4), est_theta=e["est_theta"],
                                     umbral=info["politicas"][p]["umbral"], **r, **mas), ensure_ascii=False) + "\n"); n += 1
        for x in E:
            t = x["lo_que_trae_en_su_lugar"]
            for p in pols:
                # (3) tal cual: lo que el G1 no da, a None
                apunta(x, p, "tal_cual", "None", estado(x, None, None))
                # informativas: sin la guarda; y si sólo faltara la holgura
                apunta(x, p, "inf_sin_guardas_con_None", "None", estado(x, None, None), con_guardas=False)
                apunta(x, p, "inf_falta_solo_la_holgura", "cov media", estado(x, R["cov"]["media"], None))
                # (4) sólo la pose: 3 × 3 rellenos declarados
                for nc in ("baja", "media", "alta"):
                    for nh in ("baja", "media", "alta"):
                        apunta(x, p, "solo_pose", "cov %s + holgura %s" % (nc, nh), estado(x, R["cov"][nc], (R["holgura"][nh],) * 2))
                # informativa: lo que el corte trae con otro significado (pose_cov a ceros, clearL_m / clearR_m de la pila)
                apunta(x, p, "inf_campos_del_corte", "cov = 0 (pose_cov) + clearL_m/clearR_m",
                       estado(x, dict.fromkeys(COV, 0.0), (t["clearL_m"], t["clearR_m"])))
                # sensibilidad al punto de la puerta: el origen se mueve aa m a lo largo del eje A→B y bb m a su izquierda
                for (aa, bb) in DESPL:
                    sg = 1.0 if x["sentido"] == "AB" else -1.0
                    apunta(x, p, "sens_origen", "cov media + holgura media",
                           estado(x, R["cov"]["media"], (R["holgura"]["media"],) * 2, d=x["est_d"] + sg * aa, l=x["est_l"] - sg * bb),
                           origen_eje_m=round(aa, 4), origen_lado_m=round(bb, 4))
    info["decisiones_escritas"] = n
    json.dump(info, open(a.salida[:-6] + "_info.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(info, ensure_ascii=False))


if __name__ == "__main__":
    main()
