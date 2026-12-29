#!/usr/bin/python3
"""23-dic-2026 · junta en un solo JSON (datos_pagina.json) todo lo que enseña la pagina del analisis de la sesion real del Summit.
Solo agregados y covarianzas; ninguna pose pedida, ninguna respuesta de modelo. Fuentes (todas ya en esta carpeta):
  d2a_nube.json       calibracion congelada del Summit simulado (vista D2-A, 318 registros: raiz de la nube, rumbo, est_d)
  real_paradas.json   28 paradas reales con registro (17, 21, 22 y 23-dic): sx, sy, raiz, rumbo
  nav2_tramos.json    tramos de Nav2 de hoy (recuentos y distancias al objetivo; sin coordenadas)
  sim_banco.json      banco 2D de gpuedge (SIMULACION): travesias con el procedimiento real y prueba aislada de siembra
  carga_23dic.json    carga del robot durante las travesias de hoy
Uso: /usr/bin/python3 -I -B junta_datos.py"""
import json, math, os, statistics as st
A = os.path.dirname(os.path.abspath(__file__)) + "/"
J = lambda f: json.load(open(A + f))
cal, real, nav, sim, carga = J("d2a_nube.json"), J("real_paradas.json"), J("nav2_tramos.json"), J("sim_banco.json"), J("carga_23dic.json")
LIM = cal["lim"]; LIMG = real["limg"]
assert abs(LIM - 0.11154918217895692) < 1e-12 and abs(real["lim"] - LIM) < 1e-9


def res(v):
    v = sorted(v)
    return dict(n=len(v), min=v[0], med=st.median(v), max=v[-1], sobre=sum(x > LIM for x in v))


def pct(v, x):
    return 100.0 * sum(y <= x for y in v) / len(v)


N = {}
# ---------- calibracion ----------
sp, ed, sg = cal["sp"], cal["est_d"], cal["sy"]
quietos = [s for s, d in zip(sp, ed) if d < 0.75]; andan = [s for s, d in zip(sp, ed) if d >= 0.75]
assert not [d for d in ed if 0.70 <= d < 0.76], "hay registros entre 0,70 y 0,76: los dos grupos ya no estan separados"
BIN = 0.0025; B0 = 0.065


def hist(v):
    h = {}
    for x in v:
        k = int(math.floor((x - B0) / BIN + 1e-9)); h[k] = h.get(k, 0) + 1
    return [[round(B0 + k * BIN, 4), c] for k, c in sorted(h.items())]


N["cal"] = dict(todos=res(sp), quietos=res(quietos), andan=res(andan), hist_quietos=hist(quietos), hist_andan=hist(andan), bin=BIN,
                p99=sorted(sp)[int(math.ceil(0.99 * len(sp))) - 1], rumbo_max=max(sg), en_siembra=sum(x <= 0.0725 for x in sp))
# ---------- robot real ----------
DIA = {"1217": "17-dic", "1221": "21-dic", "1222": "22-dic", "1223": "23-dic"}
for f in real["filas"]:
    f["dia"] = DIA[f["dia"]]                      # KeyError si aparece un dia que no conozco
F = [f for f in real["filas"] if f["t"] != "T52"]
t52 = [f for f in real["filas"] if f["t"] == "T52"][0]
sinf = [f for f in F if f["dia"] != "23-dic"]; conf = [f for f in F if f["dia"] == "23-dic"]
N["real"] = dict(todas=res([f["r"] for f in F]), sin_filtro=res([f["r"] for f in sinf]), con_filtro=res([f["r"] for f in conf]),
                 sx_sin=st.median([f["sx"] for f in sinf]), sy_sin=st.median([f["sy"] for f in sinf]), sx_con=st.median([f["sx"] for f in conf]), sy_con=st.median([f["sy"] for f in conf]),
                 rumbo_max=max(f["g"] for f in F), cerca=sum(LIM - 0.010 <= f["r"] <= LIM for f in F), t52=t52, grupos=real["grupos"],
                 pct_med_sin=pct(sp, st.median([f["r"] for f in sinf])), pct_med_con=pct(sp, st.median([f["r"] for f in conf])), pct_min=pct(sp, min(f["r"] for f in F)),
                 filas=[dict(t=f["t"], dia=f["dia"], sx=f["sx"], sy=f["sy"], r=f["r"], g=f["g"], grupo=("sin" if f["dia"] != "23-dic" else "con")) for f in F])
# ---------- simulacion con el procedimiento real ----------
T = sim["travesias"]
for t in T:
    t["rota"] = bool(t["fin"]["r"] > 0.30 or t["fin"]["g"] > 15.0)          # nube rota: se lista aparte
    t["grupo"] = "sin" if t["tanda"] == "gua_hoy_dif" else "con"
V = [t for t in T if not t["rota"]]
N["sim"] = dict(todas=res([t["fin"]["r"] for t in V]), sin_filtro=res([t["fin"]["r"] for t in V if t["grupo"] == "sin"]), con_filtro=res([t["fin"]["r"] for t in V if t["grupo"] == "con"]),
                rotas=[dict(tanda=t["tanda"], i=t["i"], r=t["fin"]["r"], g=t["fin"]["g"]) for t in T if t["rota"]],
                rumbo_sobre=sum(t["fin"]["g"] > LIMG for t in V), n_tandas=len(set(t["tanda"] for t in T)))
err = [float(t["nav"]["err_m"]) for t in V if t["nav"].get("err_m")]; errg = [abs(float(t["nav"]["err_g"])) for t in V if t["nav"].get("err_g")]
N["sim"]["err"] = dict(n=len(err), min=min(err), med=st.median(err), max=max(err), g_med=st.median(errg), g_max=max(errg))
con_nav = [t for t in T if t["nav"].get("paso")]
N["sim"]["tramos"] = dict(n=len(con_nav), paso_abort=sum(t["nav"]["paso"] == "ABORTED" for t in con_nav), parada_ok=sum(t["nav"]["parada"] == "SUCCEEDED" for t in con_nav),
                          paso_m=[float(t["nav"]["paso_m"]) for t in con_nav if t["nav"]["paso"] == "ABORTED"])


def en(serie, x):                                # raiz de la nube a x metros de A (interpolada); None si la travesia no llega
    if x > serie[-1][0] + 1e-9: return None
    for a, b in zip(serie, serie[1:]):
        if a[0] <= x <= b[0]:
            return a[1] if b[0] == a[0] else a[1] + (b[1] - a[1]) * (x - a[0]) / (b[0] - a[0])
    return serie[0][1]


PASO = 0.25; crece = {}
for g in ("sin", "con"):
    G = [t for t in V if t["grupo"] == g]; filas = []; k = 0
    while True:
        x = round(k * PASO, 2); v = [y for y in (en(t["serie"], x) for t in G) if y is not None]
        if len(v) < max(2, len(G) / 2): break
        filas.append([x, len(v), min(v), st.median(v), max(v)]); k += 1
    crece[g] = filas
N["sim"]["crece"] = crece
N["sim"]["largo"] = dict(min=min(t["serie"][-1][0] for t in V), max=max(t["serie"][-1][0] for t in V))
saltos = []
for t in V:
    s = t["serie"]; fin = s[-1][0]
    saltos += [abs(b[1] - a[1]) for a, b in zip(s, s[1:]) if a[0] >= fin - 0.6]
N["sim"]["saltos"] = dict(n=len(saltos), med=st.median(saltos), max=max(saltos))
N["sim"]["trazas"] = [dict(tanda=t["tanda"], rotulo=t["rotulo"], i=t["i"], grupo=t["grupo"], fin=t["fin"], serie=[[p[0], p[1]] for p in t["serie"]]) for t in V]
# ---------- prueba aislada de siembra ----------
CASOS = [("R0_sin_moverse", "Sin moverse"), ("G10_giro_10_grados", "Giro de 10°"), ("G30_giro_30_grados", "Giro de 30°"), ("G90_giro_90_grados", "Giro de 90°"),
         ("A03_avance_0.30_m", "Avance de 0,30 m"), ("A10_avance_1.00_m", "Avance de 1,00 m")]
sie = {}
for nom, filas in sim["siembra"].items():
    L = []
    for cod, rot in CASOS:
        g = [f for f in filas if f["caso"] == cod]
        if not g: continue
        d = [float(f["despues_raiz"]) for f in g]
        L.append(dict(cod=cod, rot=rot, n=len(g), antes=st.median([float(f["antes_raiz"]) for f in g]), despues=d, min=min(d), med=st.median(d), max=max(d), sobre=sum(x > LIM for x in d),
                      sx=st.median([float(f["despues_sx"]) for f in g]), sy=st.median([float(f["despues_sy"]) for f in g]), g=st.median([float(f["despues_rumbo"]) for f in g]),
                      g_sobre=sum(float(f["despues_rumbo"]) > LIMG for f in g), act=st.median([int(f["actualizaciones"]) for f in g]), llego=sum(f["llego"] == "si" for f in g)))
    sie[nom] = L
N["siembra"] = sie
# ---------- Nav2 y carga de hoy ----------
N["nav"] = nav
DESDE_A = ["T52", "T54", "T55", "T56", "T58", "T59", "T61", "T63", "T64", "T65", "T66", "T67", "T68"]
ini = [carga[t][0] for t in DESDE_A]; mx = [carga[t][1] for t in DESDE_A]; rit = [nav["ritmo"][t] for t in DESDE_A]
N["carga"] = dict(n=len(DESDE_A), ini=dict(min=min(ini), med=st.median(ini), max=max(ini)), mx=dict(min=min(mx), med=st.median(mx), max=max(mx)),
                  sobre95=sum(x > 9.5 for x in mx), sobre8_ini=sum(x > 8.0 for x in ini), ritmo=dict(min=min(rit), med=st.median(rit), max=max(rit), suma=sum(rit)))
N["lim"] = LIM; N["limg"] = LIMG
json.dump(N, open(A + "datos_pagina.json", "w"), ensure_ascii=False, separators=(",", ":"))
r = lambda d: "n %d · %.3f / %.3f / %.3f · sobre el limite %d" % (d["n"], d["min"], d["med"], d["max"], d["sobre"])
print("limite %.4f m · %.2f grados" % (LIM, LIMG))
print("calibracion        ", r(N["cal"]["todos"]), "· p99", round(N["cal"]["p99"], 4), "· en el valor de la siembra", N["cal"]["en_siembra"])
print("  sin moverse      ", r(N["cal"]["quietos"])); print("  anduvieron       ", r(N["cal"]["andan"]))
print("real (sin T52)     ", r(N["real"]["todas"]), "· a menos de 0,010 por debajo:", N["real"]["cerca"])
print("  sin filtro       ", r(N["real"]["sin_filtro"]), "· percentil de su mediana en la calibracion %.1f" % N["real"]["pct_med_sin"])
print("  con filtro       ", r(N["real"]["con_filtro"]), "· percentil %.1f" % N["real"]["pct_med_con"])
print("sim proc. real     ", r(N["sim"]["todas"]), "· rotas aparte:", N["sim"]["rotas"], "· rumbo sobre el limite:", N["sim"]["rumbo_sobre"])
print("  sin filtro       ", r(N["sim"]["sin_filtro"])); print("  con filtro       ", r(N["sim"]["con_filtro"]))
print("  error verdadero  ", {k: round(v, 3) for k, v in N["sim"]["err"].items()}, "· tramos", {k: v for k, v in N["sim"]["tramos"].items() if k != "paso_m"},
      "· paso abortado a %.2f–%.2f m" % (min(N["sim"]["tramos"]["paso_m"]), max(N["sim"]["tramos"]["paso_m"])))
print("  largo            ", N["sim"]["largo"], "· saltos", {k: round(v, 4) for k, v in N["sim"]["saltos"].items()})
for g in ("sin", "con"):
    print("  crece (%s filtro):" % g, " · ".join("%.2f m: %.3f" % (f[0], f[3]) for f in N["sim"]["crece"][g] if abs(f[0] * 2 - round(f[0] * 2)) < 1e-9))
for nom, L in N["siembra"].items():
    print("siembra", nom)
    for c in L: print("   %-17s n %d · sembrada %.3f · despues %.3f / %.3f / %.3f · sobre %d · sx %.3f sy %.3f · rumbo %.1f (sobre %d) · act %s" % (
        c["rot"], c["n"], c["antes"], c["min"], c["med"], c["max"], c["sobre"], c["sx"], c["sy"], c["g"], c["g_sobre"], c["act"]))
print("carga", N["carga"])
