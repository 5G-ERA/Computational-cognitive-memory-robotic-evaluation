#!/usr/bin/env python3
"""A4 + A5 · Dónde se para el G1 simulado y qué holgura «como la calcula el Summit» tiene cada estado · 30-nov-2026 (2ª pasada).

Sin ROS, sin red, sin modelo. Sólo mapa y coordenadas: aquí no entra nada del cuerpo del G1. La única huella es la del
Summit (0,722 × 0,613 m), dentro de rt/geometria.MapaNav.lados (librería congelada, sólo importada).

  A4  las seis paradas del gemelo del 17-nov (registro_corte.json → "pose") en el marco propio del gemelo
      (../marco_gemelo.json) y, al lado, en el aprobado del robot real; los 21 estados reales, rehechos desde su pose.
  A5  MapaNav(rbk_2026_09_17_16_23_20).lados_puerta(d, l, θ) en los 21 estados reales (marco aprobado) y en las seis
      paradas (marco del gemelo). Para B→A se dan DOS lecturas, sin elegir:
        espejo  = lados_puerta(d, l, θ) con los números del marco B→A (la huella del Summit queda en el lado A de SU mapa)
        sitio   = la huella del Summit en el sitio físico donde estaba el G1: (−d − 0,10; −l; θ + 180°) en el marco A→B
Uso: /usr/bin/python3 -I a4_paradas.py
"""
import hashlib, json, os, statistics as st, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import numpy as np
sys.path.insert(0, K.RT)
from rt import geometria as G            # librería congelada: sólo se importa

MGJ = K.A + "/marco_gemelo.json"; SHA_MG = hashlib.sha256(open(MGJ, "rb").read()).hexdigest()
MR = {s: K.MG.marco(s) for s in ("AB", "BA")}                                    # aprobado (robot real)
MT = {s: K.MG.marco(s, ruta=MGJ, sha=SHA_MG) for s in ("AB", "BA")}              # propuesta (gemelo)
GROSOR_BA = 0.10                                                                # [C] convenio de calibracion_mapa_g1.json (B→A)
mapa = G.MapaNav(K.NAV)
R = K.RANGO


def dentro(d, l, th):
    return R["d"][0] <= d <= R["d"][1] and R["l"][0] <= l <= R["l"][1] and R["th"][0] <= th <= R["th"][1]


def fuera_por(d, l, th):
    out = []
    for nombre, v, (a, b) in (("d", d, R["d"]), ("l", l, R["l"]), ("θ", th, R["th"])):
        if v < a:
            out.append("%s %+.2f bajo" % (nombre, v - a))
        elif v > b:
            out.append("%s %+.2f sobre" % (nombre, v - b))
    return out


def holguras(sentido, d, l, th):
    """dict(espejo=(izq, der), sitio=(izq, der)). En A→B las dos lecturas son la misma."""
    e = mapa.lados_puerta(d, l, th)
    if sentido == "AB":
        return dict(espejo=e, sitio=e)
    return dict(espejo=e, sitio=mapa.lados_puerta(-d - GROSOR_BA, -l, K.env(th + 180.0)))


def r4(v):
    return None if v is None else round(float(v), 4)


out = dict(hecho=K.ahora(), guion="a4_paradas.py", marco_gemelo=dict(sha256=SHA_MG, AB=repr(MT["AB"]), BA=repr(MT["BA"])),
           marco_aprobado=dict(sha256=K.MG.CAL_SHA, AB=repr(MR["AB"]), BA=repr(MR["BA"])), rango=R,
           mapa_nav=dict(ruta=K.NAV, sha256=mapa.sha(), res=mapa.res, celdas=int(len(mapa.c))))

# ---------------------------------------------------------------- comprobación del convenio B→A [M]
peor = 0.0
for M in (MR, MT):
    for (x, y, yaw) in ((-4.382, 2.05, -51.9), (-3.174, 0.518, 129.4), (-4.2, 1.7, 10.0)):
        dA, lA, tA = M["AB"].a_puerta(x, y, yaw); dB, lB, tB = M["BA"].a_puerta(x, y, yaw)
        peor = max(peor, abs(dA - (-dB - GROSOR_BA)), abs(lA + lB), abs(K.env(tA - tB - 180.0)))
out["convenio_BA"] = dict(formula="d_AB = −d_BA − 0,10 ; l_AB = −l_BA ; θ_AB = θ_BA + 180°", peor_error=peor)
assert peor < 2e-3, peor                                     # los orígenes del json van redondeados al milímetro

# ---------------------------------------------------------------- A4: las seis paradas del gemelo
cajas, _, _ = K.lee_cajas()
PAR = []
for n in K.NOMBRES_CORTE:
    rc = json.load(open("%s/%s/registro_corte.json" % (K.CORTES, n))); mf = json.load(open("%s/%s/MANIFIESTO_CORTE.json" % (K.CORTES, n)))
    assert hashlib.sha256(open("%s/%s/registro_corte.json" % (K.CORTES, n), "rb").read()).hexdigest() == mf["hashes"]["registro_corte.json"], n
    p = rc["pose"]; ev = {e["kind"]: e for e in rc["eventos_hasta_el_corte"]}
    s = ev["door_engage"]["dir"]; assert s in ("AB", "BA")
    dt, lt, tt = MT[s].a_puerta(p["x"], p["y"], p["yaw"]); da, la, ta = MR[s].a_puerta(p["x"], p["y"], p["yaw"])
    v = rc["validez_percepcion"]; L = np.array(rc["laser"]["pts"], float)
    dl = np.array([K.caja_mas_cercana(a, b, cajas)[0] for a, b in L])
    h = holguras(s, dt, lt, tt); ha = holguras(s, da, la, ta)
    PAR.append(dict(nombre=n, sentido=s, destino=mf["fuente"]["destino"], parada_pedida_s=(ev.get("door_frozen") or {}).get("pedido_s", 0.0),
                    ref=(ev.get("door_frozen") or {}).get("ref"), velocidad_en_el_corte=p.get("spd"), fase=p.get("phase"),
                    pose=dict(x=p["x"], y=p["y"], yaw=p["yaw"]),
                    marco_gemelo=dict(d=r4(dt), l=r4(lt), th=round(tt, 2), dentro=dentro(dt, lt, tt), fuera_por=fuera_por(dt, lt, tt)),
                    marco_aprobado=dict(d=r4(da), l=r4(la), th=round(ta, 2), dentro=dentro(da, la, ta), fuera_por=fuera_por(da, la, ta)),
                    holgura_summit_marco_gemelo={k: [r4(x) for x in v2] for k, v2 in h.items()},
                    holgura_summit_si_se_usara_el_marco_aprobado={k: [r4(x) for x in v2] for k, v2 in ha.items()},
                    del_corte=dict(clearL_m=v.get("clearL_m"), clearR_m=v.get("clearR_m"), c0=v.get("c0"), loc_match=v.get("loc_match")),
                    door_center=dict(off=ev.get("door_center", {}).get("off"), gap=ev.get("door_center", {}).get("gap")),
                    al_centro_de_la_caja_mas_cercana_m=r4(K.caja_mas_cercana(p["x"], p["y"], cajas)[0]),
                    laser_del_corte=dict(n=int(len(L)), a_la_caja_mas_cercana_mediana_m=r4(np.median(dl)), p90=r4(np.percentile(dl, 90)),
                                         a_0_15_o_menos=int((dl <= 0.15).sum()))))
out["paradas_gemelo"] = PAR

# ---------------------------------------------------------------- los 21 estados reales, rehechos desde su pose [M]
E = K.lee_jsonl(K.ESTADOS); assert len(E) == 21
REAL = []; peor = dict(d=0.0, l=0.0, th=0.0)
for f in E:
    s = f["sentido"]; p = f["pose_mapa"]; d, l, th = MR[s].a_puerta(p["x"], p["y"], p["yaw"])
    peor["d"] = max(peor["d"], abs(d - f["est_d"])); peor["l"] = max(peor["l"], abs(l - f["est_l"])); peor["th"] = max(peor["th"], abs(K.env(th - f["est_theta"])))
    dg, lg, tg = MT[s].a_puerta(p["x"], p["y"], p["yaw"])
    h = holguras(s, f["est_d"], f["est_l"], f["est_theta"]); t = f["lo_que_trae_en_su_lugar"]
    REAL.append(dict(nombre=f["nombre"], dia=f.get("dia"), sentido=s, pose=p, est_d=f["est_d"], est_l=f["est_l"], est_theta=f["est_theta"],
                     dentro=dentro(f["est_d"], f["est_l"], f["est_theta"]), fuera_por=fuera_por(f["est_d"], f["est_l"], f["est_theta"]),
                     si_mandara_la_alineacion_de_junio=dict(d=r4(dg), l=r4(lg), th=round(tg, 2), dentro=dentro(dg, lg, tg)),
                     holgura_summit={k: [r4(x) for x in v2] for k, v2 in h.items()},
                     del_corte=dict(clearL_m=t.get("clearL_m"), clearR_m=t.get("clearR_m"))))
out["estados_reales"] = REAL
out["estados_reales_rehechos"] = dict(n=len(REAL), peor_diferencia_con_el_fichero=peor,
                                      nota="est_d, est_l, est_theta del fichero frente a marco_g1.a_puerta(pose_mapa); el fichero usa el origen con 4 decimales")


def resumen(F, clave=None):
    def tres(v):
        v = [x for x in v if x is not None]
        return None if not v else [round(min(v), 3), round(st.median(v), 3), round(max(v), 3)]
    g = (lambda f, k: f[clave][k]) if clave else (lambda f, k: f[{"d": "est_d", "l": "est_l", "th": "est_theta"}[k]])
    return dict(n=len(F), d=tres([g(f, "d") for f in F]), l=tres([g(f, "l") for f in F]), th=tres([g(f, "th") for f in F]),
                dentro=sum(1 for f in F if (f[clave]["dentro"] if clave else f["dentro"])))


def res_holg(F, campo, lectura):
    iz = [f[campo][lectura][0] for f in F]; de = [f[campo][lectura][1] for f in F]
    mn = [min(a, b) for a, b in zip(iz, de) if a is not None and b is not None]
    f3 = lambda v: [round(min(v), 3), round(st.median(v), 3), round(max(v), 3)] if v else None
    return dict(izquierda=f3([x for x in iz if x is not None]), derecha=f3([x for x in de if x is not None]), minimo=f3(mn),
                bajo_la_guarda_de_0_01=sum(1 for x in mn if x < 0.01), n=len(F), sin_dato=sum(1 for a, b in zip(iz, de) if a is None or b is None))


RES = {}
for s in ("AB", "BA"):
    Fr = [f for f in REAL if f["sentido"] == s]; Fg = [f for f in PAR if f["sentido"] == s]
    RES[s] = dict(real_marco_aprobado=resumen(Fr), real_si_mandara_junio=resumen(Fr, "si_mandara_la_alineacion_de_junio"),
                  gemelo_marco_gemelo=resumen(Fg, "marco_gemelo"), gemelo_marco_aprobado=resumen(Fg, "marco_aprobado"),
                  holgura_real={k: res_holg(Fr, "holgura_summit", k) for k in ("espejo", "sitio")},
                  holgura_gemelo={k: res_holg(Fg, "holgura_summit_marco_gemelo", k) for k in ("espejo", "sitio")},
                  holgura_gemelo_con_marco_aprobado={k: res_holg(Fg, "holgura_summit_si_se_usara_el_marco_aprobado", k) for k in ("espejo", "sitio")},
                  clear_del_corte_real=dict(L=[min(f["del_corte"]["clearL_m"] for f in Fr), max(f["del_corte"]["clearL_m"] for f in Fr)],
                                            R=[min(f["del_corte"]["clearR_m"] for f in Fr), max(f["del_corte"]["clearR_m"] for f in Fr)]),
                  clear_del_corte_gemelo=dict(L=[min(f["del_corte"]["clearL_m"] for f in Fg), max(f["del_corte"]["clearL_m"] for f in Fg)],
                                              R=[min(f["del_corte"]["clearR_m"] for f in Fg), max(f["del_corte"]["clearR_m"] for f in Fg)]))
out["resumen"] = RES
rel = json.load(open(K.RELLENOS)); out["rellenos_de_anoche"] = rel["holgura"]
K.guarda("a4_paradas.json", out)

# ---------------------------------------------------------------- texto
T = ["A4 · paradas del gemelo (17-nov) y estados reales · " + out["hecho"],
     "marco del gemelo %s (sha %s…) · aprobado %s" % (MT["AB"], SHA_MG[:12], MR["AB"]),
     "convenio B→A comprobado: %s (peor error %.1e)" % (out["convenio_BA"]["formula"], out["convenio_BA"]["peor_error"]), "",
     "%-13s %-2s %-22s | %-24s %-3s | %-24s %-3s | holgura Summit (gemelo) izq/der %s | clearL/R corte" % (
         "parada", "s", "pose x, y, yaw", "marco GEMELO d, l, θ", "den", "marco APROBADO d, l, θ", "den", "[B→A: espejo · sitio]")]
for f in PAR:
    g = f["marco_gemelo"]; a = f["marco_aprobado"]; h = f["holgura_summit_marco_gemelo"]
    hs = "%s/%s" % tuple(h["espejo"]) if f["sentido"] == "AB" else "%s/%s · %s/%s" % (tuple(h["espejo"]) + tuple(h["sitio"]))
    T.append("%-13s %-2s (%+.3f; %+.3f) %+6.1f° | %+.3f %+.3f %+6.1f° %-3s | %+.3f %+.3f %+6.1f° %-3s | %s | %s/%s" % (
        f["nombre"], f["sentido"], f["pose"]["x"], f["pose"]["y"], f["pose"]["yaw"], g["d"], g["l"], g["th"], "sí" if g["dentro"] else "no",
        a["d"], a["l"], a["th"], "sí" if a["dentro"] else "no", hs, f["del_corte"]["clearL_m"], f["del_corte"]["clearR_m"]))
T += ["", "%-13s %-2s %-22s | %-24s %-3s | si mandara junio d, l, θ   den | holgura Summit izq/der [B→A: espejo · sitio] | clearL/R corte" % (
    "estado real", "s", "pose x, y, yaw", "marco APROBADO d, l, θ", "den")]
for f in REAL:
    j = f["si_mandara_la_alineacion_de_junio"]; h = f["holgura_summit"]
    hs = "%s/%s" % tuple(h["espejo"]) if f["sentido"] == "AB" else "%s/%s · %s/%s" % (tuple(h["espejo"]) + tuple(h["sitio"]))
    T.append("%-13s %-2s (%+.3f; %+.3f) %+6.1f° | %+.3f %+.3f %+6.1f° %-3s | %+.3f %+.3f %+6.1f° %-3s | %s | %s/%s" % (
        f["nombre"], f["sentido"], f["pose"]["x"], f["pose"]["y"], f["pose"]["yaw"], f["est_d"], f["est_l"], f["est_theta"], "sí" if f["dentro"] else "no",
        j["d"], j["l"], j["th"], "sí" if j["dentro"] else "no", hs, f["del_corte"]["clearL_m"], f["del_corte"]["clearR_m"]))
T += ["", "RESUMEN (mín · mediana · máx)"]
for s in ("AB", "BA"):
    for k in ("real_marco_aprobado", "real_si_mandara_junio", "gemelo_marco_gemelo", "gemelo_marco_aprobado"):
        r = RES[s][k]; T.append("%s %-24s n=%2d d %s l %s θ %s dentro %d" % (s, k, r["n"], r["d"], r["l"], r["th"], r["dentro"]))
    for k in ("holgura_real", "holgura_gemelo", "holgura_gemelo_con_marco_aprobado"):
        for lec in ("espejo", "sitio"):
            if s == "AB" and lec == "sitio":
                continue
            r = RES[s][k][lec]; T.append("%s %-34s %-6s izq %s der %s mín %s · bajo 0,01: %d de %d · sin dato %d" % (
                s, k, lec if s == "BA" else "", r["izquierda"], r["derecha"], r["minimo"], r["bajo_la_guarda_de_0_01"], r["n"], r["sin_dato"]))
    T.append("%s clearL/clearR del corte: real L %s R %s · gemelo L %s R %s" % (s, RES[s]["clear_del_corte_real"]["L"], RES[s]["clear_del_corte_real"]["R"],
                                                                              RES[s]["clear_del_corte_gemelo"]["L"], RES[s]["clear_del_corte_gemelo"]["R"]))
T += ["", "rellenos de anoche (holgura baja/media/alta): %s" % rel["holgura"],
      "estados reales rehechos desde su pose: peor diferencia con el fichero %s" % peor,
      "láser de los cortes del gemelo frente a las cajas de lab.world (¿la pose está en el marco del mundo?): " + "; ".join(
          "%s mediana %.3f m, %d/%d a ≤0,15" % (f["nombre"], f["laser_del_corte"]["a_la_caja_mas_cercana_mediana_m"], f["laser_del_corte"]["a_0_15_o_menos"], f["laser_del_corte"]["n"]) for f in PAR)]
open(K.SAL + "/a4_paradas.txt", "w", encoding="utf-8").write("\n".join(T) + "\n")
print("\n".join(T))
