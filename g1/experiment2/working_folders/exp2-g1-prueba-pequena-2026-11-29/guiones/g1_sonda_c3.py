#!/usr/bin/env python3
"""Sonda de la C3 congelada: ¿desde qué estados dice Cross? Se le pregunta estado a estado (sin abrir su contenido).
Sirve para medir aquí la ventana que el papel da leída (RUNTIME_LISTO.md, líneas 56–57) y, sobre todo, hasta qué d llega:
el punto natural del G1 está a d ≈ 0,98 m. Relleno medio (la C3 no cambia con el relleno). Escribe salidas/sonda_c3.json."""
import json, sys
sys.dont_write_bytecode = True
import g1_decide as D
from g1_decide import CA, CF, G, AC, RT, RANGO, NAV, SAL, RUTAS, SHA, sha, paso


def tramos(v, ok, paso_):
    out, ini, ant = [], None, None
    for x, k in zip(v, ok):
        if k and ini is None: ini = x
        if not k and ini is not None: out.append([round(ini, 4), round(ant, 4)]); ini = None
        ant = x
    if ini is not None: out.append([round(ini, 4), round(ant, 4)])
    return out


def main():
    cfg = CF.valores(json.load(open(RT + "/config_runtime_p99_D2A.json"))); rango = json.load(open(RANGO))["rango"]
    assert sha(RUTAS["C3"][0]) == SHA["C3"]
    mapa = G.MapaNav(NAV); mapa.carga_memo(RT + "/memo_holguras_nav.json")
    pol, _, _ = CA.carga("C3", RUTAS["C3"], cfg, rango, rango_ruta=RANGO, estricto=False)
    R = json.load(open(SAL + "/rellenos.json")); cov, h = R["cov"]["media"], R["holgura"]["media"]

    def acc(d, l, th):
        e = dict(est_d=d, est_l=l, est_theta=th, approach_velocity=0.0, angular_velocity=0.0, left_clearance=h, right_clearance=h)
        e.update({k: cov[k] for k in D.COV})
        return paso(pol, e, mapa, cfg, rango)["accion"]

    rng = lambda a, b, s: [round(a + i * s, 6) for i in range(int(round((b - a) / s)) + 1)]
    DV, LV, TV = rng(0.40, 1.20, 0.005), rng(-0.20, 0.30, 0.0025), rng(-20.0, 5.0, 0.25)
    out = dict(
        en_d=dict(l=0.10, theta=-11.0, cross=tramos(DV, [acc(d, 0.10, -11.0) == "Cross" for d in DV], 0.005),
                  acciones=dict((a, sum(1 for d in DV if acc(d, 0.10, -11.0) == a)) for a in ("Cross", "Target", "Abort"))),
        en_l=dict(d=0.78, theta=-11.0, cross=tramos(LV, [acc(0.78, l, -11.0) == "Cross" for l in LV], 0.0025)),
        en_theta=dict(d=0.78, l=0.10, cross=tramos(TV, [acc(0.78, 0.10, t) == "Cross" for t in TV], 0.25)),
        en_el_objetivo=acc(0.78, 0.10, -11.0))
    # cada corte del G1 con SU l y SU θ: ¿hay alguna d desde la que la C3 cruzaría?
    E = [json.loads(x) for x in open(SAL + "/estados_g1.jsonl") if x.strip()]
    out["cortes_con_alguna_d_que_cruza"] = {}
    for x in E:
        t = tramos(DV, [acc(d, x["est_l"], x["est_theta"]) == "Cross" for d in DV], 0.005)
        if t:
            out["cortes_con_alguna_d_que_cruza"][x["nombre"]] = dict(sentido=x["sentido"], est_d=x["est_d"], est_l=x["est_l"],
                                                                    est_theta=x["est_theta"], d_que_cruzan=t)
    json.dump(out, open(SAL + "/sonda_c3.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
