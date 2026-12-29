#!/usr/bin/env python3
"""A2 · El marco propio del gemelo, con la misma definición que el del Summit · 30-nov-2026.

Sin ROS, sin red, sin modelo. Sólo mapa y coordenadas (I187): aquí no entra nada del cuerpo del G1.

Qué hace:
  1. Mide en el mapa de Nav2 del Summit cómo queda su origen respecto al marco de su puerta (no se supone).
  2. Casa lab.world (cajas) y el mapa de junio (summit/ref_map_g1.json) con el mapa de Nav2 del Summit: busca el marco
     (origen, eje) del gemelo en el que las paredes del gemelo caen sobre las del Summit vistas desde SU marco. Es el
     mismo método con el que salió la calibración aprobada del robot real (allí con las celdas del láser del G1).
  3. Mira si la definición se puede aplicar «al pie de la letra» sobre las cajas (cara de entrada, centro del hueco,
     perpendicular a la pared) y da esas lecturas al lado, sin elegir.
  4. Escribe ../marco_gemelo.json con el mismo esquema que calibracion_mapa_g1.json (lo carga marco_g1.marco).

Uso: /usr/bin/python3 -I a2_marco_gemelo.py
"""
import hashlib, json, math, os, sys, time
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA
import numpy as np

T0 = time.time()
Rw_todo, CAJAS = GA.rects_mundo(); Rr_todo = GA.rects_ref(); Rs_todo, G, mp = GA.rects_nav()
Fs = GA.marco_summit(G)
MA = K.marco_real("AB"); F0 = (MA.ox, MA.oy, MA.psi)
Rw = GA.cerca(Rw_todo, F0[0], F0[1], 6.0); Rr = GA.cerca(Rr_todo, F0[0], F0[1], 6.0); Rs = GA.cerca(Rs_todo, Fs[0], Fs[1], 6.0)
out = dict(hecho=K.ahora(), guion="a2_marco_gemelo.py", marco_aprobado_AB=dict(origen=[F0[0], F0[1]], eje_deg=F0[2]),
           marco_summit=dict(origen=[Fs[0], Fs[1]], eje_deg=Fs[2], fuente="[C] rt/geometria.py:16 y 22-27"))


def mediana(v):
    v = np.asarray(v, float); v = v[np.isfinite(v)]
    return float(np.median(v)) if len(v) else None


def ajuste_cara(R, F, la, lb, d_desde=0.60, d_hasta=-0.45):
    lv = np.arange(la, lb + 1e-9, 0.01); dc = GA.cara_hacia_A(R, F, lv, d_desde=d_desde, d_hasta=d_hasta)
    m = np.isfinite(dc)
    if m.sum() < 5:
        return None
    A = np.c_[np.ones(m.sum()), lv[m]]; sol, *_ = np.linalg.lstsq(A, dc[m], rcond=None); res = dc[m] - A @ sol
    return dict(l=[la, lb], n=int(m.sum()), d_min=round(float(dc[m].min()), 3), d_mediana=round(float(np.median(dc[m])), 3),
                d_max=round(float(dc[m].max()), 3), pendiente=round(float(sol[1]), 4), giro_deg=round(math.degrees(math.atan(sol[1])), 2),
                rms=round(float(np.sqrt((res ** 2).mean())), 3))


def estrechamiento(R, F, lc=0.0, d0=0.60, d1=-0.45, paso=0.01, umbral=0.90):
    """Hueco: tramo de d con ancho libre < umbral alrededor de la puerta; y la sección más estrecha."""
    dv = np.round(np.arange(d0, d1 - 1e-9, -paso), 3); P = GA.perfil_libre(R, F, dv, lc=lc)
    est = [(d, a, b) for (d, a, b) in P if a is not None and np.isfinite(a) and np.isfinite(b) and (b - a) < umbral]
    if not est:
        return None
    mn = min(est, key=lambda t: t[2] - t[1])
    return dict(d_de=round(max(t[0] for t in est) + paso / 2, 3), d_a=round(min(t[0] for t in est) - paso / 2, 3),
                grosor=round(max(t[0] for t in est) - min(t[0] for t in est) + paso, 3),
                ancho_min=round(mn[2] - mn[1], 3), en_d=mn[0], l_der=round(mn[1], 3), l_izq=round(mn[2], 3),
                centro_l=round((mn[1] + mn[2]) / 2, 3), umbral_ancho=umbral, n_filas=len(est))


# ---------------------------------------------------------------- 1. el origen del Summit respecto a su puerta [M]
h = mp.res / 2.0
ds, ls = GA.a_puerta(Fs, Rs[:, 0], Rs[:, 1])
filas = sorted(set(np.round(ds[np.abs(ds) < 0.45], 4).tolist()), reverse=True)
tab = []
for r in filas:
    m = np.abs(ds - r) < 1e-6; L = ls[m]; L = L[np.abs(L) < 1.45]
    izq = L[L > 0]; der = L[L < 0]
    li = float(izq.min() - h) if len(izq) else None; ld = float(der.max() + h) if len(der) else None
    tab.append(dict(d_centro=float(r), d_borde_A=round(float(r + h), 4), d_borde_B=round(float(r - h), 4), l_der=None if ld is None else round(ld, 4),
                    l_izq=None if li is None else round(li, 4), ancho=None if (li is None or ld is None) else round(li - ld, 4),
                    centro=None if (li is None or ld is None) else round((li + ld) / 2, 4)))
est_s = [t for t in tab if t["ancho"] is not None and t["ancho"] < 0.90]
out["summit_origen_respecto_a_su_puerta"] = dict(
    fuente="[M] celdas ocupadas del mapa de Nav2 rbk_2026_09_17_16_23_20 (0,05 m) en su marco de la puerta; bordes de celda exactos",
    filas=tab,
    filas_del_marco=[t["d_centro"] for t in est_s],
    cara_de_entrada_d=max(t["d_borde_A"] for t in est_s), cara_de_salida_d=min(t["d_borde_B"] for t in est_s),
    grosor_m=round(max(t["d_borde_A"] for t in est_s) - min(t["d_borde_B"] for t in est_s), 4),
    ancho_del_hueco_m=[min(t["ancho"] for t in est_s), max(t["ancho"] for t in est_s)],
    centro_del_hueco_l=[min(t["centro"] for t in est_s), max(t["centro"] for t in est_s)],
    cara_pared_derecha_cerca=ajuste_cara(Rs, Fs, -0.75, -0.35), cara_pared_derecha_larga=ajuste_cara(Rs, Fs, -1.30, -0.40),
    cara_jamba_izquierda=ajuste_cara(Rs, Fs, 0.38, 0.62),
    definicion="el origen está 0,035 m por detrás del borde de la cara de entrada del marco (primera fila del estrechamiento viniendo del "
               "lado de entrada); de lado, a 0,00-0,08 m del centro del hueco; θ = 0 es la perpendicular a la pared de la puerta "
               "(la cara de esa pared se aparta 1,0° junto al hueco y 4,5° en el tramo largo)")
print("1. Summit: cara de entrada d = %+.3f, salida %+.3f, hueco %s m, centro l %s" % (
    out["summit_origen_respecto_a_su_puerta"]["cara_de_entrada_d"], out["summit_origen_respecto_a_su_puerta"]["cara_de_salida_d"],
    out["summit_origen_respecto_a_su_puerta"]["ancho_del_hueco_m"], out["summit_origen_respecto_a_su_puerta"]["centro_del_hueco_l"]), flush=True)

# ---------------------------------------------------------------- 2. casado con el mapa de Nav2 del Summit [M]
var = {}
for nombre, Rg in (("mundo", Rw), ("mapa_junio", Rr)):
    for W in (1.5, 2.0, 2.5, 3.0):
        cs = GA.Casado(Rg, Rs, Fs, F0, ventana=W)
        c_ap = cs.coste(F0); c, F = cs.afina(F0); dif = GA.diferencia(F, F0); p = cs.coste(F, True)
        v = dict(mapa=nombre, ventana_m=W, origen=[round(F[0], 4), round(F[1], 4)], eje_deg=round(F[2], 2), coste_m=round(float(c), 4),
                 coste_en_el_marco_aprobado_m=round(float(c_ap), 4), coste_gemelo_a_summit=round(float(p[0]), 4), coste_summit_a_gemelo=round(float(p[1]), 4),
                 puntos_gemelo=p[2], celdas_summit=p[3],
                 respecto_al_aprobado=dict(a_lo_largo_m=round(dif[0], 3), de_lado_m=round(dif[1], 3), giro_deg=round(dif[2], 2)))
        if W == 2.0:
            v["banda_del_10_por_ciento"] = cs.banda(F, c)
            if nombre == "mundo":
                # ¿hay un solo mínimo en los 360°? barrido grueso alrededor del marco aprobado
                barr = []
                for g in range(-180, 180, 5):
                    cb, Fb, _ = cs.busca(GA.mueve(F0, 0, 0, g), [0.0], np.arange(-1.0, 1.001, 0.1), np.arange(-1.0, 1.001, 0.1))
                    barr.append((round(float(cb), 4), K.env(F0[2] + g)))
                barr.sort()
                v["barrido_360"] = dict(paso_deg=5, traslacion="±1,0 m cada 0,1", mejores=[dict(coste=a, eje_deg=b) for a, b in barr[:4]],
                                        mediana_coste=float(np.median([a for a, _ in barr])))
        var["%s_%.1f" % (nombre, W)] = v
        print("2. casado %-10s ventana %.1f: (%.3f; %.3f) %.2f°  coste %.4f (aprobado %.4f)  dif %+.3f / %+.3f m / %+.2f°  [%.0fs]" % (
            nombre, W, F[0], F[1], F[2], c, c_ap, dif[0], dif[1], dif[2], time.time() - T0), flush=True)
out["casado"] = dict(metodo="media de las dos direcciones de la distancia al vecino más cercano, recortada a 0,30 m, entre las paredes del "
                            "gemelo (puntos cada 0,05 m dentro de las cajas, o los puntos del mapa de junio) y las celdas ocupadas del mapa de "
                            "Nav2 del Summit, dentro de una ventana alrededor del origen; búsqueda de grueso a fino (giro 1° → 0,05°, "
                            "traslación 0,05 → 0,005 m)", variantes=var)
C = var["mundo_2.0"]; Fg = (C["origen"][0], C["origen"][1], C["eje_deg"])
todas = list(var.values())
rec = dict(a_lo_largo_m=[min(v["respecto_al_aprobado"]["a_lo_largo_m"] for v in todas), max(v["respecto_al_aprobado"]["a_lo_largo_m"] for v in todas)],
           de_lado_m=[min(v["respecto_al_aprobado"]["de_lado_m"] for v in todas), max(v["respecto_al_aprobado"]["de_lado_m"] for v in todas)],
           giro_deg=[min(v["respecto_al_aprobado"]["giro_deg"] for v in todas), max(v["respecto_al_aprobado"]["giro_deg"] for v in todas)],
           eje_deg=[min(v["eje_deg"] for v in todas), max(v["eje_deg"] for v in todas)])
out["casado"]["recorrido_entre_las_8_variantes"] = rec

# ---------------------------------------------------------------- 3. la definición al pie de la letra, sobre las cajas [M]
lit = {}
for nombre, R, F in (("summit_nav2", Rs, Fs), ("mapa_junio", Rr, (var["mapa_junio_2.0"]["origen"][0], var["mapa_junio_2.0"]["origen"][1], var["mapa_junio_2.0"]["eje_deg"])),
                     ("mundo", Rw, Fg)):
    e = estrechamiento(R, F)
    lit[nombre] = dict(marco=dict(origen=[F[0], F[1]], eje_deg=F[2]), estrechamiento=e,
                       estrechamiento_otros_umbrales={"0.80": estrechamiento(R, F, umbral=0.80), "1.00": estrechamiento(R, F, umbral=1.00)},
                       cara_derecha_junto_al_hueco=ajuste_cara(R, F, -0.75, -0.35), cara_derecha_larga=ajuste_cara(R, F, -1.30, -0.40),
                       cara_izquierda=ajuste_cara(R, F, 0.38, 0.62))
ref_s = lit["summit_nav2"]; m = lit["mundo"]; j = lit["mapa_junio"]
# corrimientos del origen a lo largo que pediría cada lectura literal, respecto al casado (positivo = hacia A)
corr = dict(
    por_la_cara_derecha_mediana=round(m["cara_derecha_junto_al_hueco"]["d_mediana"] - ref_s["cara_derecha_junto_al_hueco"]["d_mediana"], 3),
    por_la_cara_derecha_primer_contacto=round(m["cara_derecha_junto_al_hueco"]["d_max"] - ref_s["cara_derecha_junto_al_hueco"]["d_max"], 3),
    por_la_cara_izquierda_mediana=round(m["cara_izquierda"]["d_mediana"] - ref_s["cara_izquierda"]["d_mediana"], 3),
    por_el_inicio_del_estrechamiento=round(m["estrechamiento"]["d_de"] - ref_s["estrechamiento"]["d_de"], 3),
    por_la_seccion_mas_estrecha=round(m["estrechamiento"]["en_d"] - ref_s["estrechamiento"]["en_d"], 3),
    por_el_final_del_estrechamiento=round(m["estrechamiento"]["d_a"] - ref_s["estrechamiento"]["d_a"], 3))
corr_j = dict(
    por_la_cara_derecha_mediana=round(j["cara_derecha_junto_al_hueco"]["d_mediana"] - ref_s["cara_derecha_junto_al_hueco"]["d_mediana"], 3),
    por_la_cara_izquierda_mediana=round(j["cara_izquierda"]["d_mediana"] - ref_s["cara_izquierda"]["d_mediana"], 3),
    por_el_inicio_del_estrechamiento=round(j["estrechamiento"]["d_de"] - ref_s["estrechamiento"]["d_de"], 3),
    por_la_seccion_mas_estrecha=round(j["estrechamiento"]["en_d"] - ref_s["estrechamiento"]["en_d"], 3),
    por_el_final_del_estrechamiento=round(j["estrechamiento"]["d_a"] - ref_s["estrechamiento"]["d_a"], 3))
lado = dict(mundo=round(m["estrechamiento"]["centro_l"] - ref_s["estrechamiento"]["centro_l"], 3),
            mapa_junio=round(j["estrechamiento"]["centro_l"] - ref_s["estrechamiento"]["centro_l"], 3))
out["al_pie_de_la_letra"] = dict(
    que="con el eje del casado, dónde quedan la cara de entrada, el estrechamiento y el centro del hueco en cada mapa, cada uno en SU marco",
    por_mapa=lit, corrimiento_a_lo_largo_que_pediria_cada_lectura_m=dict(sobre_las_cajas=corr, sobre_el_mapa_de_junio=corr_j),
    corrimiento_de_lado_por_el_centro_del_hueco_m=lado)
print("3. literal: corrimientos a lo largo (cajas) %s ; (mapa de junio) %s ; de lado %s" % (corr, corr_j, lado), flush=True)


# plano por las puntas de las dos jambas (lo más cercano entre el material de un lado y el del otro)
def puntas(R, F):
    d, l = GA.a_puerta(F, R[:, 0], R[:, 1])
    sel = (np.abs(d) < 0.55) & (np.abs(l) < 1.0)
    Rz = R[sel]; dz, lz = d[sel], l[sel]

    def borde(Q):
        P = []
        for cx, cy, hx, hy in Q:                                      # un punto del borde cada ~1 cm
            for u in np.linspace(-1, 1, max(2, int(math.ceil(2 * hx / 0.01)) + 1)):
                P += [(cx + u * hx, cy - hy), (cx + u * hx, cy + hy)]
            for u in np.linspace(-1, 1, max(2, int(math.ceil(2 * hy / 0.01)) + 1)):
                P += [(cx - hx, cy + u * hy), (cx + hx, cy + u * hy)]
        return np.array(P)
    Iz = borde(Rz[lz > 0.15]); De = borde(Rz[lz < -0.15])
    D = np.hypot(Iz[:, None, 0] - De[None, :, 0], Iz[:, None, 1] - De[None, :, 1])
    i, k = np.unravel_index(int(np.argmin(D)), D.shape)
    a, b = Iz[i], De[k]
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))          # de la punta izquierda a la derecha
    eje = K.env(ang + 90.0)                                           # perpendicular, apuntando de A a B
    if abs(K.env(eje - F[2])) > 90:
        eje = K.env(eje + 180.0)
    pm = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    return dict(punta_izquierda=[round(float(a[0]), 3), round(float(a[1]), 3)], punta_derecha=[round(float(b[0]), 3), round(float(b[1]), 3)],
                separacion_m=round(float(D[i, k]), 3), eje_perpendicular_deg=round(eje, 1), punto_medio=[round(float(pm[0]), 3), round(float(pm[1]), 3)])


out["plano_por_las_puntas"] = dict(
    que="el segmento más corto entre el material de la jamba izquierda y el de la derecha, y su perpendicular",
    summit_nav2=puntas(Rs, Fs), mapa_junio=puntas(Rr, lit["mapa_junio"]["marco"]["origen"] + [lit["mapa_junio"]["marco"]["eje_deg"]]),
    mundo=puntas(Rw, Fg))
for k_ in ("summit_nav2", "mapa_junio", "mundo"):
    q = out["plano_por_las_puntas"][k_]; Fk = Fs if k_ == "summit_nav2" else (lit[k_]["marco"]["origen"] + [lit[k_]["marco"]["eje_deg"]])
    q["eje_respecto_al_de_su_marco_deg"] = round(K.env(q["eje_perpendicular_deg"] - Fk[2]), 1)
    dd, ll = GA.a_puerta(Fk, q["punto_medio"][0], q["punto_medio"][1]); q["punto_medio_en_su_marco_d_l"] = [round(float(dd), 3), round(float(ll), 3)]
print("   puntas:", json.dumps(out["plano_por_las_puntas"], ensure_ascii=False), flush=True)

# ---------------------------------------------------------------- 4. marco_gemelo.json (esquema de calibracion_mapa_g1.json)
difc = GA.diferencia(Fg, F0)
cara_ap = ajuste_cara(Rw, F0, -0.75, -0.35)                          # la cara de las cajas vista desde el marco APROBADO
out["cara_de_las_cajas_en_el_marco_aprobado"] = cara_ap
Fba = GA.mueve(Fg, -0.10, 0.0, 0.0); Fba = (Fba[0], Fba[1], K.env(Fg[2] - 180.0))
F0ba_m = K.marco_real("BA"); F0ba = (F0ba_m.ox, F0ba_m.oy, F0ba_m.psi)
doc = dict(
    estado="PROPUESTA. No está aprobada: la aprueba Adrián. No se elige aquí entre las lecturas de «alternativas».",
    fecha=K.ahora(),
    alcance="Sólo mapa y coordenadas del GEMELO (lab.world), condición de Renxi I187. No fija dónde debe pararse el G1, ni holguras, ni umbrales, ni ventanas, ni tolerancias, ni huella.",
    marco_de_destino="el del Summit, rt/geometria.a_puerta: d = distancia antes de la puerta (m); l = lado, + a la izquierda mirando a la puerta (m); theta = rumbo, 0 mirando a la puerta, + girando a la izquierda (grados)",
    formula="d = -[(x-Ox)·cos(psi) + (y-Oy)·sin(psi)] ; l = -(x-Ox)·sin(psi) + (y-Oy)·cos(psi) ; theta = yaw - psi. (x, y, yaw) = pose del G1 en el mundo del gemelo (/odom del simulador, mismo marco que lab.world)",
    como_se_carga="marco_g1.marco('AB', ruta=<este fichero>, sha=<su sha256>)",
    sentidos=dict(
        AB=dict(origen_mapa_g1=[round(Fg[0], 3), round(Fg[1], 3)], eje_psi_deg=round(Fg[2], 2),
                signos="d + antes de la puerta; l + a la izquierda; theta + girando a la izquierda",
                es="el marco de la puerta del Summit puesto sobre las paredes de lab.world: mismo punto y mismo eje respecto a la puerta (cara de entrada del marco, perpendicular a la pared)",
                fuente="[M] casado de las cajas de lab.world con el mapa de Nav2 del Summit, ventana 2,0 m (guiones/a2_marco_gemelo.py). Mismo método que la calibración aprobada del robot real"),
        BA=dict(origen_mapa_g1=[round(Fba[0], 3), round(Fba[1], 3)], eje_psi_deg=round(Fba[2], 2), signos="los mismos, mirando a la puerta desde B",
                es="el origen A→B corrido 0,10 m a lo largo del eje y el eje dado la vuelta: el MISMO convenio que la calibración aprobada da a B→A",
                fuente="[H] convenio copiado de calibracion_mapa_g1.json (grosor 0,10 m). El Summit no cruzó en este sentido")),
    respecto_a_la_calibracion_aprobada_del_robot_real=dict(
        aprobada_AB=dict(origen=[F0[0], F0[1]], eje_deg=F0[2], sha256=K.MG.CAL_SHA),
        origen_gemelo_en_el_marco_aprobado=dict(a_lo_largo_m=round(difc[0], 3), de_lado_m=round(difc[1], 3)),
        giro_del_eje_deg=round(difc[2], 2),
        lectura="el origen del gemelo queda %.3f m antes (hacia el lado A) y %.3f m a la %s del origen aprobado; el eje, %.2f° girado a la %s" % (
            difc[0], abs(difc[1]), "izquierda" if difc[1] > 0 else "derecha", abs(difc[2]), "izquierda" if difc[2] > 0 else "derecha"),
        duda_aprobada="±0,10 m a lo largo, ±0,10 m de lado, ±4° (calibracion_mapa_g1.json)",
        BA_origen_gemelo_en_el_marco_aprobado_BA=dict(zip(("a_lo_largo_m", "de_lado_m", "giro_deg"), [round(v, 3) for v in GA.diferencia(Fba, F0ba)]))),
    duda=dict(
        del_casado=dict(banda_del_10_por_ciento=C["banda_del_10_por_ciento"], recorrido_entre_las_8_variantes=rec,
                        fuente="[M] cuánto se mueve cada componente sin que el coste suba un 10 %, y recorrido entre 2 mapas × 4 ventanas"),
        de_la_definicion="[M] las cajas de lab.world son escalones de 0,10 m y más gruesas que las paredes del mapa: la cara que mira a A no es un plano. Ver «alternativas»."),
    casado=dict(coste_m=C["coste_m"], coste_en_el_marco_aprobado_m=C["coste_en_el_marco_aprobado_m"], ventana_m=2.0,
                puntos_gemelo=C["puntos_gemelo"], celdas_summit=C["celdas_summit"], barrido_360=C.get("barrido_360"),
                variantes={k: dict(origen=v["origen"], eje_deg=v["eje_deg"], coste_m=v["coste_m"], respecto_al_aprobado=v["respecto_al_aprobado"]) for k, v in var.items()}),
    summit=dict(origen=[Fs[0], Fs[1]], cruza="hacia -y de su mapa (yaw -90°)", fuente="[C] rt/geometria.py:16 y 22-27",
                medido=out["summit_origen_respecto_a_su_puerta"]["definicion"],
                cara_de_entrada_d=out["summit_origen_respecto_a_su_puerta"]["cara_de_entrada_d"],
                centro_del_hueco_l=out["summit_origen_respecto_a_su_puerta"]["centro_del_hueco_l"]),
    alternativas=dict(
        nota="Lecturas posibles del marco del gemelo. Cada una da origen y eje en el mundo del gemelo y su diferencia con la calibración aprobada. No se elige.",
        L0_el_marco_aprobado_del_robot_real_sin_cambios=dict(
            origen=[F0[0], F0[1]], eje_deg=F0[2], respecto_al_aprobado=dict(a_lo_largo_m=0.0, de_lado_m=0.0, giro_deg=0.0),
            consecuencia="las paredes del gemelo no están donde ese marco dice: el coste del casado sube de %.3f a %.3f m; la cara de entrada de las cajas queda en d = %+.2f (mediana junto al hueco, a la derecha) en vez de +0,035" % (
                C["coste_m"], C["coste_en_el_marco_aprobado_m"], cara_ap["d_mediana"])),
        L1_casado_con_las_cajas=dict(origen=[round(Fg[0], 3), round(Fg[1], 3)], eje_deg=round(Fg[2], 2),
                                     respecto_al_aprobado=C["respecto_al_aprobado"], es_la_de_sentidos=True,
                                     consecuencia="las paredes del gemelo caen sobre las del Summit (coste %.3f m); la cara de las cajas a la derecha del hueco sobresale hacia A: d de %+.2f a %+.2f (mediana %+.2f) donde el mapa del Summit tiene +0,035" % (
                                         C["coste_m"], m["cara_derecha_junto_al_hueco"]["d_min"], m["cara_derecha_junto_al_hueco"]["d_max"], m["cara_derecha_junto_al_hueco"]["d_mediana"])),
        L2_casado_con_el_mapa_de_junio=dict(origen=var["mapa_junio_2.0"]["origen"], eje_deg=var["mapa_junio_2.0"]["eje_deg"],
                                            respecto_al_aprobado=var["mapa_junio_2.0"]["respecto_al_aprobado"],
                                            consecuencia="es el mapa que la pila carga como referencia y del que sale lab.world; difiere de L1 en %.3f m y %.2f°" % (
                                                math.hypot(var["mapa_junio_2.0"]["origen"][0] - Fg[0], var["mapa_junio_2.0"]["origen"][1] - Fg[1]), var["mapa_junio_2.0"]["eje_deg"] - Fg[2])),
        L3_cara_fisica_de_las_cajas=dict(
            que="mismo eje que L1; el origen se corre a lo largo hasta que la cara de entrada de las CAJAS quede en +0,035 como en el Summit",
            corrimiento_respecto_a_L1_m=corr,
            origen_si_se_usa_la_cara_derecha_mediana=[round(float(v), 3) for v in GA.mueve(Fg, corr["por_la_cara_derecha_mediana"], 0, 0)[:2]],
            origen_si_se_usa_el_primer_contacto=[round(float(v), 3) for v in GA.mueve(Fg, corr["por_la_cara_derecha_primer_contacto"], 0, 0)[:2]],
            eje_deg=round(Fg[2], 2),
            respecto_al_aprobado_a_lo_largo_m=[round(difc[0] + min(corr["por_la_cara_derecha_mediana"], corr["por_la_cara_izquierda_mediana"]), 3),
                                               round(difc[0] + corr["por_la_cara_derecha_primer_contacto"], 3)],
            consecuencia="no sale un número solo: la jamba derecha pide un corrimiento y la izquierda otro, porque la cara no es un plano"),
        L4_plano_por_las_puntas_de_las_jambas=dict(
            que="eje = perpendicular al segmento más corto entre las dos jambas de las cajas; origen = su punto medio",
            mundo=out["plano_por_las_puntas"]["mundo"], mapa_junio=out["plano_por_las_puntas"]["mapa_junio"], summit=out["plano_por_las_puntas"]["summit_nav2"],
            consecuencia="en lab.world el recorte de la jamba izquierda gira ese plano; en el mapa de junio y en el del Summit no")),
    depende_del_cuerpo_no_fijado=["dónde debe pararse el G1 y a qué distancia", "qué punto del cuerpo es su (x, y)", "holguras y huella del G1",
                                  "rangos, ventanas, umbrales y tolerancias de las políticas", "si B→A puede juzgarse con políticas hechas para A→B"],
    no_comprobado=["nada con el gemelo arrancado: todo sale de los ficheros copiados", "que el gemelo de gpuedge cargue hoy este mismo lab.world (sha256 en huellas_fuentes.txt)",
                   "que la pose que da el adaptador sea la del simulador sin desfase (se lee en el código, no se midió)",
                   "el sentido A→B del Summit: viene de la calibración aprobada"])
ruta = K.A + "/marco_gemelo.json"
json.dump(doc, open(ruta, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
sha = hashlib.sha256(open(ruta, "rb").read()).hexdigest()
# comprobación: lo carga la pieza marco_g1 y hace ida y vuelta
Mg = K.MG.marco("AB", ruta=ruta, sha=sha); Mb = K.MG.marco("BA", ruta=ruta, sha=sha)
peor = 0.0
for (x, y, yaw) in ((-3.149, 0.525, 141.6), (0.99, 0.57, -120.3), (-4.73, 3.04, 10.0)):
    for Mx in (Mg, Mb):
        d, l, th = Mx.a_puerta(x, y, yaw); x2, y2, yaw2 = Mx.de_puerta(d, l, th)
        peor = max(peor, abs(x - x2), abs(y - y2), abs(K.env(yaw - yaw2)))
out["marco_gemelo_json"] = dict(ruta=ruta, sha256=sha, lo_carga_marco_g1=True, ida_y_vuelta_peor=peor,
                                AB="gemelo AB: origen (%.3f; %.3f) m, eje %.2f°" % (Mg.ox, Mg.oy, Mg.psi),
                                BA="gemelo BA: origen (%.3f; %.3f) m, eje %.2f°" % (Mb.ox, Mb.oy, Mb.psi),
                                aviso="marco_g1.marco() rotula todo lo que carga como «G1 real»: es sólo la etiqueta de esa pieza")
out["segundos"] = round(time.time() - T0, 1)
K.guarda("a2_casado.json", out)
print("4. marco_gemelo.json sha256 %s · %r · %r · ida y vuelta %.1e · %.0f s" % (sha, Mg, Mb, peor, time.time() - T0))
print("   respecto al aprobado: a lo largo %+.3f m, de lado %+.3f m, giro %+.2f°" % difc)
