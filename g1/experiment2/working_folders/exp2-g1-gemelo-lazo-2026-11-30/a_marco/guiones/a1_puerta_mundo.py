#!/usr/bin/env python3
"""A1 · La puerta en el mundo del gemelo (lab.world), en el marco APROBADO del G1 real · 30-nov-2026.

Sin ROS, sin red, sin modelo. Lee las <collision> de lab.world, el mapa de junio (summit/ref_map_g1.json) y la
calibración aprobada (marco_g1.marco("AB")). Para el marco propio del gemelo usa ../marco_gemelo.json (lo escribe A2).

Uso: /usr/bin/python3 -I a1_puerta_mundo.py      (después de a2_marco_gemelo.py)
"""
import hashlib, json, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA
import numpy as np

Rw_todo, CAJAS = GA.rects_mundo(); Rr_todo = GA.rects_ref()
MA = K.marco_real("AB"); F0 = (MA.ox, MA.oy, MA.psi)
MGJ = K.A + "/marco_gemelo.json"; sha_mg = hashlib.sha256(open(MGJ, "rb").read()).hexdigest()
Mg = K.MG.marco("AB", ruta=MGJ, sha=sha_mg); Fg = (Mg.ox, Mg.oy, Mg.psi)
Rw = GA.cerca(Rw_todo, F0[0], F0[1], 6.0); Rr = GA.cerca(Rr_todo, F0[0], F0[1], 6.0)
_, ncol, nplug = K.lee_cajas()
out = dict(hecho=K.ahora(), guion="a1_puerta_mundo.py", marco_aprobado_AB=dict(origen=[F0[0], F0[1]], eje_deg=F0[2]),
           marco_gemelo_propuesto_AB=dict(origen=[Fg[0], Fg[1]], eje_deg=Fg[2], sha256=sha_mg))
txt = []

# ---------------------------------------------------------------- 1. inventario de cajas [C/M]
idx = sorted(int(c["nombre"][3:]) for c in CAJAS)
faltan = [i for i in range(idx[0], idx[-1] + 1) if i not in set(idx)]
orden = [int(c["nombre"][3:]) for c in CAJAS]
corte = next((i for i in range(1, len(orden)) if orden[i] < orden[i - 1]), None)
reescritas = [] if corte is None else [CAJAS[i]["nombre"] for i in range(corte, len(CAJAS))]
out["cajas"] = dict(
    n_collision=ncol, n_leidas=len(CAJAS), n_plugin=nplug, giradas=sum(1 for c in CAJAS if c["yaw"] != 0.0),
    alto_m=sorted(set(c["sz"] for c in CAJAS)), fondo_y_m=sorted(set(round(c["sy"], 3) for c in CAJAS)),
    ancho_x_m=[min(c["sx"] for c in CAJAS), max(c["sx"] for c in CAJAS)],
    anchos_que_no_son_multiplo_de_0_1=sorted(set(round(c["sx"], 3) for c in CAJAS if abs(round(c["sx"] * 10) - c["sx"] * 10) > 1e-6)),
    extension=dict(x=[round(min(c["cx"] - c["sx"] / 2 for c in CAJAS), 3), round(max(c["cx"] + c["sx"] / 2 for c in CAJAS), 3)],
                   y=[round(min(c["cy"] - c["sy"] / 2 for c in CAJAS), 3), round(max(c["cy"] + c["sy"] / 2 for c in CAJAS), 3)]),
    indices=dict(de=idx[0], a=idx[-1], faltan=["c_w%d" % i for i in faltan]),
    reescritas_al_final_del_fichero=reescritas,
    lectura="[C] 522 cajas numeradas c_w0…c_w521; faltan 2 y otras 12 están escritas al final del fichero, fuera de orden: son las que tocó el recorte de la puerta")

# ---------------------------------------------------------------- 2. el «carvado r=0.5» [M]
dc = K.DOOR_C
dist_cajas = GA.dist_a_rects(Rw_todo, [dc[0]], [dc[1]])[0]
dcaja = sorted(((K.dist_punto_caja(dc[0], dc[1], c), c["nombre"]) for c in CAJAS))[:6]
P = Rr_todo[:, :2]
zona = (P[:, 0] >= -7.6) & (P[:, 0] <= 5.3) & (P[:, 1] >= -3.9) & (P[:, 1] <= 7.9)          # [C] comentario de lab.world
d_caja = GA.dist_a_rects(Rw_todo, P[:, 0], P[:, 1]); d_door = np.hypot(P[:, 0] - dc[0], P[:, 1] - dc[1])
sin = zona & (d_caja > 1e-6); lejos = zona & (d_caja >= 0.045)
lista = []
for i in np.nonzero(sin)[0][np.argsort(d_door[sin])]:
    da, la = MA.a_puerta(P[i, 0], P[i, 1], 0.0)[:2]; dg, lg = Mg.a_puerta(P[i, 0], P[i, 1], 0.0)[:2]
    lista.append(dict(punto=[float(P[i, 0]), float(P[i, 1])], a_DOOR_C=round(float(d_door[i]), 3), a_la_caja_mas_cercana=round(float(d_caja[i]), 3),
                      marco_aprobado_d_l=[round(da, 3), round(la, 3)], marco_gemelo_d_l=[round(dg, 3), round(lg, 3)]))
puntas = json.load(open(K.SAL + "/a2_casado.json"))["plano_por_las_puntas"]
out["carvado"] = dict(
    comentario_del_fichero="[C] lab.world:6-8 «puerta carvada r=0.5 en (-3.9,1.25)»",
    caja_mas_cercana_a_DOOR_C=dict(distancia_m=round(float(dist_cajas), 3), cuales=[dict(nombre=n, distancia_m=round(d, 3)) for d, n in dcaja]),
    mapa_de_junio=dict(puntos=int(len(P)), en_la_zona_del_mundo=int(zona.sum()),
                       a_menos_de_0_50_de_DOOR_C=int((d_door < 0.50).sum()), a_menos_de_0_60=int((d_door < 0.60).sum()), a_menos_de_0_80=int((d_door < 0.80).sum())),
    puntos_del_mapa_sin_caja=dict(en_la_zona=int(sin.sum()), a_0_045_m_o_mas_de_cualquier_caja=int(lejos.sum()),
                                  distancia_a_DOOR_C=[round(float(d_door[sin].min()), 3), round(float(d_door[sin].max()), 3)],
                                  fuera_de_esa_zona_todos_cubiertos=bool((d_door[sin] < 0.80).all()), lista=lista),
    cobertura_lejos_de_la_puerta="[M] de los %d puntos del mapa de junio dentro de la zona del mundo, todos menos %d caen dentro de alguna caja; esos %d están a %.2f-%.2f m de DOOR_C" % (
        int(zona.sum()), int(sin.sum()), int(sin.sum()), float(d_door[sin].min()), float(d_door[sin].max())),
    puntas_de_las_jambas=dict(mapa_junio=puntas["mapa_junio"], mundo=puntas["mundo"]),
    regla_exacta="NO LO SÉ: el programa que generó lab.world no está entre las fuentes copiadas. Lo medido: no queda ninguna caja a menos de %.2f m de DOOR_C; "
                 "faltan 2 cajas y 12 se recortaron; el recorte alcanza a puntos del mapa que están hasta a %.2f m del centro" % (float(dist_cajas), float(d_door[sin].max())))

# ---------------------------------------------------------------- 3. la puerta en el marco APROBADO y en el propio [M]
med = {}
for nombre, R, F in (("mundo_en_marco_aprobado", Rw, F0), ("mapa_junio_en_marco_aprobado", Rr, F0), ("mundo_en_marco_gemelo", Rw, Fg)):
    md = GA.medidas_puerta(R, F); md.pop("perfil"); med[nombre] = md


def cara(R, F, la, lb):
    lv = np.arange(la, lb + 1e-9, 0.01); dcr = GA.cara_hacia_A(R, F, lv, d_desde=0.70, d_hasta=-0.45); m = np.isfinite(dcr)
    A = np.c_[np.ones(m.sum()), lv[m]]; sol, *_ = np.linalg.lstsq(A, dcr[m], rcond=None)
    return dict(l=[la, lb], d_min=round(float(dcr[m].min()), 3), d_mediana=round(float(np.median(dcr[m])), 3), d_max=round(float(dcr[m].max()), 3),
                giro_de_la_cara_deg=round(math.degrees(math.atan(sol[1])), 2), n=int(m.sum()))


caras = dict(mundo=dict(derecha_junto_al_hueco=cara(Rw, F0, -0.75, -0.35), derecha_larga=cara(Rw, F0, -1.30, -0.40), izquierda=cara(Rw, F0, 0.40, 0.62)),
             mapa_junio=dict(derecha_junto_al_hueco=cara(Rr, F0, -0.75, -0.35), derecha_larga=cara(Rr, F0, -1.30, -0.40), izquierda=cara(Rr, F0, 0.40, 0.62)))
cas = json.load(open(K.SAL + "/a2_casado.json"))["casado"]
dif = GA.diferencia(Fg, F0)
out["puerta_en_el_marco_aprobado"] = dict(
    medidas=med, cara_que_mira_a_A=caras,
    DOOR_C_en_el_marco_aprobado=[round(v, 3) for v in MA.a_puerta(dc[0], dc[1], 0.0)[:2]],
    DOOR_C_en_el_marco_gemelo=[round(v, 3) for v in Mg.a_puerta(dc[0], dc[1], 0.0)[:2]],
    perpendicular_de_la_pared_respecto_a_154_5=dict(
        por_el_casado_con_el_mapa_del_Summit_deg=round(dif[2], 2),
        recorrido_del_casado_deg=cas["recorrido_entre_las_8_variantes"]["giro_deg"],
        por_la_cara_de_las_cajas_junto_al_hueco_deg=caras["mundo"]["derecha_junto_al_hueco"]["giro_de_la_cara_deg"],
        por_la_cara_de_las_cajas_tramo_largo_deg=caras["mundo"]["derecha_larga"]["giro_de_la_cara_deg"],
        por_la_cara_del_mapa_de_junio_junto_al_hueco_deg=caras["mapa_junio"]["derecha_junto_al_hueco"]["giro_de_la_cara_deg"],
        por_la_cara_del_mapa_de_junio_tramo_largo_deg=caras["mapa_junio"]["derecha_larga"]["giro_de_la_cara_deg"],
        por_las_puntas_de_las_jambas_mundo_deg=round(K.env(puntas["mundo"]["eje_perpendicular_deg"] - F0[2]), 1),
        por_las_puntas_de_las_jambas_mapa_junio_deg=round(K.env(puntas["mapa_junio"]["eje_perpendicular_deg"] - F0[2]), 1),
        aviso="la cara es una escalera de 0,10 m: ajustarle una recta en 0,4-0,9 m da entre -3 y +5°; el casado usa todas las paredes de la ventana"))

# ---------------------------------------------------------------- cajas junto a la puerta (texto)
txt.append("Cajas de lab.world a menos de 1,25 m de DOOR_C (-3,90; 1,25). x0 x1 y0 y1 en el mundo; esquinas en el marco aprobado y en el propio del gemelo.")
txt.append("nombre   x0      x1      y0     y1     | aprobado: d[min,max] l[min,max] | gemelo: d[min,max] l[min,max] | dist. a DOOR_C")
for c in sorted((c for c in CAJAS if K.dist_punto_caja(dc[0], dc[1], c) < 1.25), key=lambda c: (c["cy"], c["cx"])):
    x0, x1, y0, y1 = c["cx"] - c["sx"] / 2, c["cx"] + c["sx"] / 2, c["cy"] - c["sy"] / 2, c["cy"] + c["sy"] / 2
    Ea = [MA.a_puerta(x, y, 0)[:2] for x in (x0, x1) for y in (y0, y1)]; Eg = [Mg.a_puerta(x, y, 0)[:2] for x in (x0, x1) for y in (y0, y1)]
    txt.append("%-7s %+.3f %+.3f %+.3f %+.3f | d[%+.2f,%+.2f] l[%+.2f,%+.2f] | d[%+.2f,%+.2f] l[%+.2f,%+.2f] | %.3f%s" % (
        c["nombre"], x0, x1, y0, y1, min(e[0] for e in Ea), max(e[0] for e in Ea), min(e[1] for e in Ea), max(e[1] for e in Ea),
        min(e[0] for e in Eg), max(e[0] for e in Eg), min(e[1] for e in Eg), max(e[1] for e in Eg), K.dist_punto_caja(dc[0], dc[1], c),
        "  (reescrita)" if c["nombre"] in reescritas else ""))
open(K.SAL + "/a1_cajas_puerta.txt", "w", encoding="utf-8").write("\n".join(txt) + "\n")
K.guarda("a1_puerta_mundo.json", out)

c = out["cajas"]; cv = out["carvado"]; pa = out["puerta_en_el_marco_aprobado"]
print("cajas: %d collision, %d plugin, giradas %d; faltan %s; reescritas %d" % (c["n_collision"], c["n_plugin"], c["giradas"], c["indices"]["faltan"], len(reescritas)))
print("carvado: caja más cercana a DOOR_C %.3f m; puntos de junio a <0,50: %d; sin caja %d (≥0,045 m: %d) a %s m" % (
    cv["caja_mas_cercana_a_DOOR_C"]["distancia_m"], cv["mapa_de_junio"]["a_menos_de_0_50_de_DOOR_C"], cv["puntos_del_mapa_sin_caja"]["en_la_zona"],
    cv["puntos_del_mapa_sin_caja"]["a_0_045_m_o_mas_de_cualquier_caja"], cv["puntos_del_mapa_sin_caja"]["distancia_a_DOOR_C"]))
for k, v in med.items():
    print(k, "| <0,90:", v["estrechamiento_090"], "| <0,80:", v["estrechamiento_080"], "| paso:", v["paso"], "| frente:", v["pared_de_frente_izquierda_d"],
          "| material der:", v["grosor_material_derecha"], "izq:", v["grosor_material_izquierda"])
print("caras:", json.dumps(caras, ensure_ascii=False))
print("perpendicular:", json.dumps(pa["perpendicular_de_la_pared_respecto_a_154_5"], ensure_ascii=False))
print("DOOR_C aprobado", pa["DOOR_C_en_el_marco_aprobado"], "gemelo", pa["DOOR_C_en_el_marco_gemelo"])
