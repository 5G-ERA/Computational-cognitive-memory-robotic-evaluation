#!/usr/bin/python3
"""23-dic-2026 · escribe web/index.html (pagina autocontenida del analisis de la sesion real del Summit) desde datos_pagina.json.
Los numeros del texto salen de los datos por codigo (marcas [[clave]]); si falta una clave, para.
Uso: /usr/bin/python3 -I -B genera_pagina.py   (antes: junta_datos.py)"""
import json, os, re, sys
A = os.path.dirname(os.path.abspath(__file__)) + "/"
N = json.load(open(A + "datos_pagina.json"))
LIM = N["lim"]


def c(x, n=3):
    return ("%.*f" % (n, x)).replace(".", ",")


K = {}
K["lim4"] = c(LIM, 4); K["limg"] = c(N["limg"], 2)
cal = N["cal"]
K.update(cal_n=cal["todos"]["n"], cal_q_n=cal["quietos"]["n"], cal_q_min=c(cal["quietos"]["min"]), cal_q_max=c(cal["quietos"]["max"]), cal_q_sobre=cal["quietos"]["sobre"],
         cal_a_n=cal["andan"]["n"], cal_a_min=c(cal["andan"]["min"]), cal_a_med=c(cal["andan"]["med"]), cal_a_max=c(cal["andan"]["max"]), cal_sobre=cal["todos"]["sobre"],
         cal_siembra=cal["en_siembra"])
r = N["real"]
K.update(real_n=r["todas"]["n"], real_min=c(r["todas"]["min"]), real_med=c(r["todas"]["med"]), real_max=c(r["todas"]["max"]), real_sobre=r["todas"]["sobre"], real_cerca=r["cerca"],
         real_sin_n=r["sin_filtro"]["n"], real_sin_min=c(r["sin_filtro"]["min"]), real_sin_med=c(r["sin_filtro"]["med"]), real_sin_max=c(r["sin_filtro"]["max"]), real_sin_sobre=r["sin_filtro"]["sobre"],
         real_con_n=r["con_filtro"]["n"], real_con_min=c(r["con_filtro"]["min"]), real_con_med=c(r["con_filtro"]["med"]), real_con_max=c(r["con_filtro"]["max"]), real_con_sobre=r["con_filtro"]["sobre"],
         pct_sin=c(r["pct_med_sin"], 0), pct_con=c(r["pct_med_con"], 0), real_rumbo_max=c(r["rumbo_max"], 1),
         sx_sin=c(r["sx_sin"]), sy_sin=c(r["sy_sin"]), sx_con=c(r["sx_con"]), sy_con=c(r["sy_con"]), t52_r=c(r["t52"]["r"]), t52_g=c(r["t52"]["g"], 1))
G = r["grupos"]["todas menos T52"]
K.update(cp_lo=c(100 * G["lo"], 0), cp_hi=c(100 * G["hi"], 0))
P = {f["t"]: f for f in r["filas"]}
for t in ("T54", "T55", "T56", "T58", "T59", "T61", "T63", "T64", "T65", "T66", "T67", "T68"):
    K["r_" + t] = c(P[t]["r"])
s = N["sim"]
K.update(sim_n=s["todas"]["n"], sim_min=c(s["todas"]["min"]), sim_med=c(s["todas"]["med"]), sim_max=c(s["todas"]["max"]), sim_sobre=s["todas"]["sobre"],
         sim_sin_n=s["sin_filtro"]["n"], sim_sin_min=c(s["sin_filtro"]["min"]), sim_sin_max=c(s["sin_filtro"]["max"]), sim_sin_sobre=s["sin_filtro"]["sobre"],
         sim_con_n=s["con_filtro"]["n"], sim_con_min=c(s["con_filtro"]["min"]), sim_con_max=c(s["con_filtro"]["max"]), sim_con_sobre=s["con_filtro"]["sobre"],
         sim_rotas=len(s["rotas"]), err_n=s["err"]["n"], err_min=c(s["err"]["min"]), err_med=c(s["err"]["med"]), err_max=c(s["err"]["max"]), errg_max=c(s["err"]["g_max"], 1),
         sim_tramos_n=s["tramos"]["n"], sim_paso_abort=s["tramos"]["paso_abort"], sim_parada_ok=s["tramos"]["parada_ok"],
         sim_paso_min=c(min(s["tramos"]["paso_m"]), 2), sim_paso_max=c(max(s["tramos"]["paso_m"]), 2),
         largo_min=c(s["largo"]["min"], 1), largo_max=c(s["largo"]["max"], 1), salto_med=c(1000 * s["saltos"]["med"], 1), salto_max=c(1000 * s["saltos"]["max"], 0), salto_n=s["saltos"]["n"])


def crece(g, x):
    for f in s["crece"][g]:
        if abs(f[0] - x) < 1e-9: return c(f[3])
    raise SystemExit("sin dato de crecimiento en %s a %s m" % (g, x))


for g in ("sin", "con"):
    for x, nom in ((0.0, "0"), (0.25, "025"), (0.5, "05"), (1.0, "1"), (2.0, "2"), (3.0, "3")):
        K["cr_%s_%s" % (g, nom)] = crece(g, x)
SA = {x["cod"][:3]: x for x in N["siembra"]["sie_cal_dif"]}; SB = {x["cod"][:3]: x for x in N["siembra"]["sie_rob_omni_a5_005"]}
for pre, S in (("a", SA), ("b", SB)):
    for cod in ("R0_", "G10", "G30", "G90", "A03", "A10"):
        x = S[cod]; k = pre + "_" + cod.strip("_")
        K[k + "_min"] = c(x["min"]); K[k + "_med"] = c(x["med"]); K[k + "_max"] = c(x["max"]); K[k + "_sobre"] = x["sobre"]; K[k + "_n"] = x["n"]; K[k + "_g"] = c(x["g"], 1)
        K[k + "_sx"] = c(x["sx"]); K[k + "_sy"] = c(x["sy"])
K["a_seed"] = c(SA["R0_"]["antes"]); K["b_seed"] = c(SB["R0_"]["antes"])
ca = N["carga"]
K.update(c_ini_min=c(ca["ini"]["min"], 1), c_ini_med=c(ca["ini"]["med"], 1), c_ini_max=c(ca["ini"]["max"], 1), c_mx_min=c(ca["mx"]["min"], 1), c_mx_med=c(ca["mx"]["med"], 1), c_mx_max=c(ca["mx"]["max"], 1),
         c_sobre95=ca["sobre95"], c_sobre8=ca["sobre8_ini"], rit_min=ca["ritmo"]["min"], rit_med=c(ca["ritmo"]["med"], 0), rit_max=ca["ritmo"]["max"])
nv = N["nav"]
K.update(nav_tramos=nv["tot"]["tramos"], nav_abort=nv["tot"]["abort"], nav_ok=nv["tot"]["ok"], nav_d_min=c(min(nv["dist_abort"]), 2), nav_d_max=c(max(nv["dist_abort"]), 2),
         nav_t_min=c(min(nv["dur_abort"]), 0), nav_t_max=c(max(nv["dur_abort"]), 0), nav_ok_min=c(min(nv["dur_ok"]), 0), nav_ok_max=c(max(nv["dur_ok"]), 0))
# filas de la tabla de simulaciones, por tanda
ROT = {"gua_hoy_dif": "Control (a) · esta noche · sin filtro, localizador del fichero B1 (diferencial, alphas 0,2)",
       "gua_act_omni_a5_005": "Control (b) · esta noche · con filtro, omni y alpha5 0,05 (como quedó el robot hoy)"}
tandas = {}
for t in s["trazas"]:
    tandas.setdefault(t["tanda"], []).append(t["fin"]["r"])
filas_sim = ""
tarde = [v for k, L in tandas.items() if k not in ROT for v in L]
if tarde:
    filas_sim += "<tr><td>Tandas de la tarde · con filtro, seis ajustes del ruido del localizador, dos travesías cada uno</td><td class='n'>%d</td><td class='n'>%s – %s</td><td class='n'>%d de %d</td></tr>" % (
        len(tarde), c(min(tarde)), c(max(tarde)), sum(v > LIM for v in tarde), len(tarde))
for k, rot in ROT.items():
    L = tandas.get(k, [])
    if L: filas_sim += "<tr><td>%s</td><td class='n'>%d</td><td class='n'>%s – %s</td><td class='n'>%d de %d</td></tr>" % (rot, len(L), c(min(L)), c(max(L)), sum(v > LIM for v in L), len(L))
K["filas_sim"] = filas_sim
K["tarde_n"] = len(tarde)

H = open(A + "plantilla.html", encoding="utf-8").read()
faltan = sorted(set(m for m in re.findall(r"\[\[(\w+)\]\]", H) if m not in K))
if faltan: raise SystemExit("faltan claves: %s" % faltan)
H = re.sub(r"\[\[(\w+)\]\]", lambda m: str(K[m.group(1)]), H)
H = H.replace("__DATOS__", json.dumps(N, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/"))
os.makedirs(A + "web", exist_ok=True)
open(A + "web/index.html", "w", encoding="utf-8").write(H)
print("nav: abortos a %s–%s s · llegadas %s–%s s · dist %s–%s" % (K["nav_t_min"], K["nav_t_max"], K["nav_ok_min"], K["nav_ok_max"], K["nav_d_min"], K["nav_d_max"]))
print("escrito web/index.html · %d bytes · %d claves usadas" % (len(H.encode()), len(set(re.findall(r"\[\[(\w+)\]\]", open(A + "plantilla.html", encoding="utf-8").read())))))
