#!/usr/bin/env python3
"""A3b · La discrepancia entre la calibración aprobada y la alineación de junio, por una vía PROPIA · 30-nov-2026 (2ª pasada).

Sin ROS, sin red, sin modelo. Sólo mapa y coordenadas. No dice cuál de las dos está bien en el robot: no se sabe.

  1. Registro propio, con otro criterio que el casado heredado (a2): emparejado punto a punto recortado + ajuste rígido por
     mínimos cuadrados (Kabsch), repetido hasta que no se mueve. Mapa de junio y cajas de lab.world contra el mapa de Nav2
     del Summit. Varias ventanas, varios recortes y arranques movidos a propósito.
  2. Lectura directa, sin registro: dónde queda la cara de la pared de la puerta que mira a A, en el marco aprobado.
  3. La transformación de junio (summit/g1_summit_transform.json): con cuántos puntos se hizo y qué escala lleva.
  4. La medida con cinta: qué distancia predice cada alineación del eje vertical del robot a la cara que mira a A.
Uso: /usr/bin/python3 -I a3b_discrepancia.py
"""
import json, math, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA
import numpy as np

Rw_todo, CAJAS = GA.rects_mundo(); Rr_todo = GA.rects_ref(); Rs_todo, G, mp = GA.rects_nav()
Fs = GA.marco_summit(G)
MA = K.marco_real("AB"); F0 = (MA.ox, MA.oy, MA.psi)
out = dict(hecho=K.ahora(), guion="a3b_discrepancia.py", marco_aprobado=dict(origen=[F0[0], F0[1]], eje_deg=F0[2]))


# ------------------------------------------------------------------ coordenadas (u, v) = (adelante por el eje, izquierda)
def uv(F, X, Y):
    d, l = GA.a_puerta(F, X, Y)
    return np.c_[-np.asarray(d), np.asarray(l)]


def marco_de(Rm, t):
    """Marco (ox, oy, psi) tal que uv(F, p) = Rm @ p + t para todo p (Rm rotación propia)."""
    psi = math.degrees(math.atan2(Rm[0, 1], Rm[0, 0]))           # Rm = R(−psi) = [[c, s], [−s, c]]: Rm[0, 1] = sin(psi)
    ox = -(Rm[0, 0] * t[0] + Rm[1, 0] * t[1]); oy = -(Rm[0, 1] * t[0] + Rm[1, 1] * t[1])      # o = −Rmᵀ t
    return (float(ox), float(oy), psi)


def vecino(A, B):
    """Para cada punto de A, índice y distancia del más cercano de B (fuerza bruta por trozos)."""
    idx = np.zeros(len(A), int); dist = np.zeros(len(A))
    for i in range(0, len(A), 1000):
        D = np.hypot(A[i:i + 1000, None, 0] - B[None, :, 0], A[i:i + 1000, None, 1] - B[None, :, 1])
        idx[i:i + 1000] = D.argmin(1); dist[i:i + 1000] = D.min(1)
    return idx, dist


def registro(Pg, Qs, F_ini, ventana=2.0, recorte=0.15, vueltas=80):
    """Pg: puntos del mapa del G1/gemelo (x, y). Qs: puntos del Summit en (u, v) de SU marco de la puerta.
    Devuelve (F, rms de los pares, nº de pares, vueltas)."""
    F = F_ini
    Qw = Qs[np.hypot(Qs[:, 0], Qs[:, 1]) < ventana + 0.5]
    for k in range(vueltas):
        U = uv(F, Pg[:, 0], Pg[:, 1]); m = np.hypot(U[:, 0], U[:, 1]) < ventana
        i1, d1 = vecino(U[m], Qw); ok1 = d1 < recorte
        A1 = Pg[m][ok1]; B1 = Qw[i1[ok1]]
        Qv = Qw[np.hypot(Qw[:, 0], Qw[:, 1]) < ventana]
        i2, d2 = vecino(Qv, U); ok2 = d2 < recorte
        A2 = Pg[i2[ok2]]; B2 = Qv[ok2]
        A = np.r_[A1, A2]; B = np.r_[B1, B2]
        if len(A) < 30:
            return F, None, len(A), k
        ca, cb = A.mean(0), B.mean(0); Ac, Bc = A - ca, B - cb
        # ajuste rígido en 2D en forma cerrada (sin producto de matrices): ángulo que lleva Ac sobre Bc
        ang = math.atan2(float((Ac[:, 0] * Bc[:, 1] - Ac[:, 1] * Bc[:, 0]).sum()), float((Ac[:, 0] * Bc[:, 0] + Ac[:, 1] * Bc[:, 1]).sum()))
        cg, sg = math.cos(ang), math.sin(ang)
        Rm = np.array([[cg, -sg], [sg, cg]]); t = np.array([cb[0] - (cg * ca[0] - sg * ca[1]), cb[1] - (sg * ca[0] + cg * ca[1])])
        Fn = marco_de(Rm, t)
        mov = math.hypot(Fn[0] - F[0], Fn[1] - F[1]) + abs(K.env(Fn[2] - F[2])) * 0.01
        F = Fn
        if mov < 1e-5:
            break
    res = np.hypot(*(uv(F, A[:, 0], A[:, 1]) - B).T)
    return F, float(np.sqrt((res ** 2).mean())), int(len(A)), k + 1


Qs = uv(Fs, Rs_todo[:, 0], Rs_todo[:, 1]); Qs = Qs[np.hypot(Qs[:, 0], Qs[:, 1]) < 5.0]
PUNTOS = {"mapa_junio": Rr_todo[:, :2][np.hypot(Rr_todo[:, 0] - F0[0], Rr_todo[:, 1] - F0[1]) < 6.0],
          "mundo": GA.puntos_de(GA.cerca(Rw_todo, F0[0], F0[1], 6.0), 0.05)}
REG = {}
for nombre, Pg in PUNTOS.items():
    filas = []
    for W in (1.5, 2.0, 2.5, 3.0):
        for rec in (0.10, 0.15, 0.25):
            F, rms, n, k = registro(Pg, Qs, F0, ventana=W, recorte=rec)
            dif = GA.diferencia(F, F0)
            filas.append(dict(ventana_m=W, recorte_m=rec, origen=[round(F[0], 4), round(F[1], 4)], eje_deg=round(F[2], 2), rms_m=None if rms is None else round(rms, 4), pares=n, vueltas=k,
                              respecto_al_aprobado=dict(a_lo_largo_m=round(dif[0], 3), de_lado_m=round(dif[1], 3), giro_deg=round(dif[2], 2))))
    # arranques movidos: ¿vuelve al mismo sitio?
    arr = []
    for (a, b, g) in ((0.15, 0.0, 0.0), (-0.15, 0.0, 0.0), (0.0, 0.15, 0.0), (0.0, -0.15, 0.0), (0.0, 0.0, 5.0), (0.0, 0.0, -5.0), (0.2, -0.1, -4.0), (0.3, 0.1, 6.0)):
        F, rms, n, k = registro(Pg, Qs, GA.mueve(F0, a, b, g), ventana=2.0, recorte=0.15)
        dif = GA.diferencia(F, F0); arr.append(dict(arranque=[a, b, g], a_lo_largo_m=round(dif[0], 3), de_lado_m=round(dif[1], 3), giro_deg=round(dif[2], 2), rms_m=None if rms is None else round(rms, 4), pares=n))
    cl = lambda k_: [min(f["respecto_al_aprobado"][k_] for f in filas), max(f["respecto_al_aprobado"][k_] for f in filas)]
    REG[nombre] = dict(variantes=filas, recorrido=dict(a_lo_largo_m=cl("a_lo_largo_m"), de_lado_m=cl("de_lado_m"), giro_deg=cl("giro_deg")),
                       central=[f for f in filas if f["ventana_m"] == 2.0 and f["recorte_m"] == 0.15][0], arranques_movidos=arr)
    print("1. registro propio %-10s: a lo largo %s m · de lado %s m · giro %s° (12 variantes); central %s" % (
        nombre, cl("a_lo_largo_m"), cl("de_lado_m"), cl("giro_deg"), REG[nombre]["central"]), flush=True)
    print("   arranques movidos:", [(q["a_lo_largo_m"], q["de_lado_m"], q["giro_deg"]) for q in arr], flush=True)
out["registro_propio"] = dict(metodo="pares de vecino más cercano en los dos sentidos, recortados a `recorte` m, dentro de una ventana; ajuste rígido por mínimos cuadrados; se repite hasta que no se mueve. Arranca en el marco aprobado", por_mapa=REG)

# ------------------------------------------------------------------ 2. lectura directa de la cara que mira a A
Rw = GA.cerca(Rw_todo, F0[0], F0[1], 6.0); Rr = GA.cerca(Rr_todo, F0[0], F0[1], 6.0); Rs = GA.cerca(Rs_todo, Fs[0], Fs[1], 6.0)


def cara(R, F, la, lb):
    lv = np.arange(la, lb + 1e-9, 0.01); dc = GA.cara_hacia_A(R, F, lv, d_desde=0.75, d_hasta=-0.45); m = np.isfinite(dc)
    if m.sum() < 5:
        return None
    return dict(l=[la, lb], n=int(m.sum()), d_min=round(float(dc[m].min()), 3), d_mediana=round(float(np.median(dc[m])), 3), d_media=round(float(dc[m].mean()), 3), d_max=round(float(dc[m].max()), 3))


TR = (("derecha_junto_al_hueco", -0.75, -0.35), ("derecha_larga", -1.30, -0.40), ("izquierda", 0.40, 0.62))
CAR = {"summit_en_su_marco": {n: cara(Rs, Fs, a, b) for n, a, b in TR}, "junio_en_aprobado": {n: cara(Rr, F0, a, b) for n, a, b in TR},
       "mundo_en_aprobado": {n: cara(Rw, F0, a, b) for n, a, b in TR}}
dif_cara = {k: {n: (None if CAR[k][n] is None or CAR["summit_en_su_marco"][n] is None else round(CAR[k][n]["d_mediana"] - CAR["summit_en_su_marco"][n]["d_mediana"], 3)) for n, _, _ in TR}
            for k in ("junio_en_aprobado", "mundo_en_aprobado")}
out["cara_que_mira_a_A"] = dict(por_mapa=CAR, corrimiento_hacia_A_respecto_al_Summit_m=dif_cara,
                                nota="la cara es una escalera de celdas de 0,05 m (cajas de 0,10 m en lab.world): mediana por tramo de l")
print("2. cara que mira a A (mediana de d): Summit %s · junio en aprobado %s · mundo en aprobado %s" % (
    {n: CAR["summit_en_su_marco"][n]["d_mediana"] for n, _, _ in TR}, {n: CAR["junio_en_aprobado"][n]["d_mediana"] for n, _, _ in TR},
    {n: CAR["mundo_en_aprobado"][n]["d_mediana"] for n, _, _ in TR}))
print("   corrimiento hacia A por la cara:", dif_cara)

# ------------------------------------------------------------------ 3. la transformación de junio [C + M]
tr = json.load(open(K.FUE + "/pila_parada/summit/g1_summit_transform.json"))
ca = tr["correspondences"]; g = [ca["A"]["g1"], ca["B"]["g1"]]; s = [ca["A"]["summit"], ca["B"]["summit"]]
dg = math.hypot(g[0][0] - g[1][0], g[0][1] - g[1][1]); ds = math.hypot(s[0][0] - s[1][0], s[0][1] - s[1][1])
door = K.DOOR_C
out["transformacion_de_junio"] = dict(
    fuente="[C] summit/g1_summit_transform.json y la cabecera de summit/ref_map_g1.json («summit occupancy -> g1 via A/B transform»)",
    puntos_de_apoyo=2, escala_summit_a_g1=tr["summit_to_g1"]["scale"], giro_deg=tr["summit_to_g1"]["rot_deg"],
    distancia_entre_los_dos_apoyos=dict(en_el_mapa_del_g1_m=round(dg, 3), en_el_mapa_del_summit_m=round(ds, 3), diferencia_m=round(ds - dg, 3)),
    de_la_puerta_a_cada_apoyo_m=[round(math.hypot(door[0] - p[0], door[1] - p[1]), 2) for p in g],
    lectura="[M] con dos puntos sale una semejanza (giro, desplazamiento y escala), sin sobrante para comprobarla: la escala 0,9911 dice que la "
            "distancia entre los dos apoyos no es la misma en los dos mapas (%.3f m de diferencia en %.2f m)" % (ds - dg, ds))
print("3. transformación de junio: 2 apoyos, escala %.4f; distancia entre apoyos %.3f (G1) y %.3f (Summit): %.3f m" % (tr["summit_to_g1"]["scale"], dg, ds, ds - dg))

# ------------------------------------------------------------------ 4. la cinta
cas = json.load(open(K.A + "/rehecho/salidas/a2_casado.json"))["casado"]["variantes"]
Fj_cas = (cas["mapa_junio_2.0"]["origen"][0], cas["mapa_junio_2.0"]["origen"][1], cas["mapa_junio_2.0"]["eje_deg"])
c = REG["mapa_junio"]["central"]; Fj_reg = (c["origen"][0], c["origen"][1], c["eje_deg"])
CARA_SUMMIT = json.load(open(K.A + "/rehecho/salidas/a2_casado.json"))["summit_origen_respecto_a_su_puerta"]["cara_de_entrada_d"]   # +0,035: borde exacto de celda [M, a2 rehecho]
assert abs(CARA_SUMMIT - CAR["summit_en_su_marco"]["derecha_junto_al_hueco"]["d_mediana"]) < 0.004     # la lectura por muestreo de aquí da lo mismo (paso 5 mm)


def cinta(F, x, y):
    d, l = GA.a_puerta(F, x, y)
    return float(d) - CARA_SUMMIT, float(d), float(l)


def cinta_directa_junio(x, y):
    """Sin registro: distancia del punto a la cara del mapa de junio, medida en la perpendicular del marco aprobado; la cara
    = mediana de la cara de junio en el tramo de pared más cercano de lado (derecha junto al hueco / izquierda)."""
    d, l = GA.a_puerta(F0, x, y)
    return {n: round(float(d) - CAR["junio_en_aprobado"][n]["d_mediana"], 3) for n in ("derecha_junto_al_hueco", "izquierda")}


def predice(x, y):
    a = cinta(F0, x, y); j1 = cinta(Fj_cas, x, y); j2 = cinta(Fj_reg, x, y); jd = cinta_directa_junio(x, y)
    duda = json.load(open(K.MG.CAL))["sentidos"]["AB"] if False else None
    return dict(punto=[x, y], aprobada=dict(d=round(a[1], 3), l=round(a[2], 3), cinta_m=round(a[0], 3)),
                junio_por_el_casado_heredado=dict(d=round(j1[1], 3), l=round(j1[2], 3), cinta_m=round(j1[0], 3)),
                junio_por_mi_registro=dict(d=round(j2[1], 3), l=round(j2[2], 3), cinta_m=round(j2[0], 3)),
                junio_leyendo_su_cara_sin_registro=jd,
                diferencia_m=[round(a[0] - max(j1[0], j2[0], *jd.values()), 3), round(a[0] - min(j1[0], j2[0], *jd.values()), 3)])


pre = (K.DOOR_C[0] - K.DOOR_ENG_D * math.cos(math.radians(K.DOOR_AXIS)), K.DOOR_C[1] - K.DOOR_ENG_D * math.sin(math.radians(K.DOOR_AXIS)))
EJ = {"punto_previo_nominal_de_la_pila": predice(round(pre[0], 3), round(pre[1], 3)),
      "parada_real_mediana_AB (-3.185; 0.533)": predice(-3.185, 0.533), "un_metro_antes_en_el_eje": predice(*[round(float(v), 3) for v in GA.de_puerta(F0, 1.0, 0.0)])}
out["cinta"] = dict(
    que_se_mide="con el G1 quieto: su pose (x, y) y, con cinta, la distancia horizontal de su eje vertical al PLANO de la cara de la pared de la puerta que mira al lado A, en perpendicular a la pared (frente al hueco, el plano se prolonga con una regla apoyada en las dos jambas)",
    cara_del_Summit_d=CARA_SUMMIT,
    formula=dict(
        aprobada="cinta = d_A − %.3f ; d_A = −[(x − (%.3f))·cos(%.1f°) + (y − %.3f)·sin(%.1f°)]" % (CARA_SUMMIT, F0[0], F0[2], F0[1], F0[2]),
        junio="cinta = d_J − %.3f ; d_J = −[(x − (%.3f))·cos(%.2f°) + (y − %.3f)·sin(%.2f°)]   (marco del mapa de junio, casado heredado y rehecho)" % (CARA_SUMMIT, Fj_cas[0], Fj_cas[2], Fj_cas[1], Fj_cas[2]),
        diferencia="aprobada − junio = lo que el origen de junio queda hacia A (%.3f m) más %.3f m por cada metro de l (giro de %.2f°)" % (
            GA.diferencia(Fj_cas, F0)[0], math.tan(math.radians(abs(GA.diferencia(Fj_cas, F0)[2]))), GA.diferencia(Fj_cas, F0)[2])),
    ejemplos=EJ, punto_previo_nominal=[round(pre[0], 3), round(pre[1], 3)])
# los puntos de la pila en cada marco [C constantes de g1_goto.py; M la cuenta]
import hashlib
MGJ = K.A + "/marco_gemelo.json"; Mg = K.MG.marco("AB", ruta=MGJ, sha=hashlib.sha256(open(MGJ, "rb").read()).hexdigest()); Fg = (Mg.ox, Mg.oy, Mg.psi)
pre_ba = (K.DOOR_C[0] + K.DOOR_ENG_D * math.cos(math.radians(K.DOOR_AXIS)), K.DOOR_C[1] + K.DOOR_ENG_D * math.sin(math.radians(K.DOOR_AXIS)))
PIL = {}
for nm, F in (("aprobado", F0), ("gemelo", Fg)):
    f = lambda p: [round(float(q), 3) for q in GA.a_puerta(F, p[0], p[1])]
    PIL[nm] = dict(DOOR_C_d_l=f(K.DOOR_C), punto_previo_AB_d_l=f(pre), punto_previo_BA_en_el_marco_AB_d_l=f(pre_ba), eje_de_la_pila_respecto_al_del_marco_deg=round(K.env(K.DOOR_AXIS - F[2]), 2))
out["puntos_de_la_pila"] = dict(fuente="[C] g1_goto.py:234-235 (DOOR_C), 337 (eje 135°), 338 (0,85 m)", punto_previo_AB=[round(pre[0], 3), round(pre[1], 3)],
                                punto_previo_BA=[round(pre_ba[0], 3), round(pre_ba[1], 3)], en_cada_marco=PIL)
print("   puntos de la pila:", json.dumps(PIL, ensure_ascii=False))
for k, v in EJ.items():
    print("4. cinta en %s %s: aprobada %.3f m · junio %.3f (casado) / %.3f (mi registro) / directa %s · diferencia %s" % (
        k, v["punto"], v["aprobada"]["cinta_m"], v["junio_por_el_casado_heredado"]["cinta_m"], v["junio_por_mi_registro"]["cinta_m"], v["junio_leyendo_su_cara_sin_registro"], v["diferencia_m"]))
K.guarda("a3b_discrepancia.json", out)
