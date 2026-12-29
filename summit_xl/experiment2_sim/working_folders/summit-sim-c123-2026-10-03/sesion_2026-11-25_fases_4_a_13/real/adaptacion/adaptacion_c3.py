#!/usr/bin/env python3
"""C3-A (§17.3) con la MISMA representación de región que C3 · arreglo O-2 · 25-nov-2026.

La región C3 congelada es la de `llm/corre_llm.py consenso`: las celdas de consenso de llm_comun.ConsensoC3
(politica_consenso_C3.json) sobre la rejilla del mapa (§11.1): región, robusta, cruce, aborto y objetivo. Hasta el 25-nov
este fichero suponía elipsoides [H suyo] que nadie producía (REVISION O-2). Ahora C3-A transforma esas celdas y devuelve
otra política ConsensoC3 sobre la MISMA rejilla, que el runtime ejecuta con la MISMA PoliticaLLM: la decisión de C3-A es
la de C3 con otras celdas, sin ninguna regla nueva.

Transformación T (una salida del LLM; claves en inglés, como el resto de lo que lee el modelo):
  {"translation": [Δd_m, Δl_m, Δθ_deg], "rotation_l_theta_deg": g, "linear_scale": sl, "angular_scale": sa,
   "coupling_deg_per_m": κ, "robust_subregion": <condición de C3 sobre est_d, est_l, est_theta, o null>,
   "evidence": [{"claim": "...", "record_refs": ["..."]}], "limitations": ["..."]}
Mapa directo F, alrededor del centroide c de la región simulada (media de los centros de sus celdas), en este orden:
  u = x − c;  acople: u_θ ← u_θ + κ·u_l;  giro de ángulo g en el plano (u_l / 0,04 m, u_θ / 4°) (pasos de §7.1);
  escala: u_d ← sl·u_d, u_l ← sl·u_l, u_θ ← sa·u_θ;  x' = c + u + Δ.
Celdas adaptadas (se recorre la rejilla y se mira hacia atrás): una celda q es de X_real si la celda más cercana a
F⁻¹(centro de q) es de X_sim, para X = región, robusta, cruce y aborto. Posición objetivo (I161/I162: es una POSICIÓN,
optativa; si la C3 congelada no tiene, la adaptada tampoco): F(objetivo_sim), llevada a la celda más cercana y, si no es
robusta ∩ cruce adaptadas, a la más cercana de ellas (distancia en pasos de rejilla; la regla de C3).
robust_subregion (si no es null) se rasteriza y SUSTITUYE a la robusta transformada; tiene que caer dentro de la región
adaptada y tocar el cruce adaptado.

Se niega (motivos) si: la salida no es el objeto de arriba (claves de más o de menos, tipos), nombra B1, órdenes de motor
o márgenes (llm_comun.escanea_claves); pasa los límites ilustrativos de §17.3 (adaptacion.LIM; el giro con el de rumbo,
±10°, como antes; κ sin límite en el protocolo [H, para Renxi]); la región adaptada queda vacía o deja de ser conexa (6
vecinos, como C3); hay posición objetivo y robusta ∩ cruce queda vacía; o hay EXPANSIÓN (celdas de la región adaptada fuera de la simulada) y
(1) ningún éxito real de calibración cae en la parte expandida, o (3) alguna celda expandida no pasa la holgura física
(adaptacion.holgura_por_defecto, la envolvente de §6.4); y siempre si (2) un fallo inseguro real (adaptacion.INSEGURAS)
cae en la región adaptada. Un registro real se lleva a su celda como cualquier pose (fuera de la rejilla: en ninguna).

Cinco llamadas (PROMPTS_ADAPTACION.md, por defecto): consenso_c3a() aplica cada T válida y combina las cinco políticas
adaptadas con llm_comun.ConsensoC3.de_mascaras: el MISMO consenso que C3.
Python puro (sólo llm_comun) salvo la holgura por defecto, que viene de adaptacion.py (numpy).
"""
import hashlib, json, math, os, sys

_BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # sesion_2026-11-25_fases_4_a_13
if os.path.join(_BASE, "llm") not in sys.path:
    sys.path.insert(0, os.path.join(_BASE, "llm"))
import llm_comun as LC  # noqa: E402

POSE = LC.POSE
CLAVES_T = {"translation", "rotation_l_theta_deg", "linear_scale", "angular_scale", "coupling_deg_per_m",
            "robust_subregion", "evidence", "limitations"}
PASO_GIRO = {"est_l": 0.04, "est_theta": 4.0}                 # pasos de §7.1 para medir el giro (como antes)


def _ad():
    import adaptacion as AD                                    # perezoso: adaptacion.py importa este módulo al final
    return AD


def centroide(celdas, rej):
    E = [rej.estado(c) for c in celdas]
    return {v: sum(e[v] for e in E) / len(E) for v in POSE}


def mapa_directo(T, c):
    dd, dl, dt = T["translation"]; g = math.radians(T["rotation_l_theta_deg"])
    sl, sa, k = T["linear_scale"], T["angular_scale"], T["coupling_deg_per_m"]
    co, si = math.cos(g), math.sin(g)

    def F(x):
        ud, ul, ut = x["est_d"] - c["est_d"], x["est_l"] - c["est_l"], x["est_theta"] - c["est_theta"]
        ut = ut + k * ul
        a, b = ul / PASO_GIRO["est_l"], ut / PASO_GIRO["est_theta"]
        ul, ut = (co * a - si * b) * PASO_GIRO["est_l"], (si * a + co * b) * PASO_GIRO["est_theta"]
        ud, ul, ut = sl * ud, sl * ul, sa * ut
        return {"est_d": c["est_d"] + ud + dd, "est_l": c["est_l"] + ul + dl, "est_theta": c["est_theta"] + ut + dt}

    def Finv(x):
        ud, ul, ut = x["est_d"] - c["est_d"] - dd, x["est_l"] - c["est_l"] - dl, x["est_theta"] - c["est_theta"] - dt
        ud, ul, ut = ud / sl, ul / sl, ut / sa
        a, b = ul / PASO_GIRO["est_l"], ut / PASO_GIRO["est_theta"]
        ul, ut = (co * a + si * b) * PASO_GIRO["est_l"], (-si * a + co * b) * PASO_GIRO["est_theta"]
        ut = ut - k * ul
        return {"est_d": c["est_d"] + ud, "est_l": c["est_l"] + ul, "est_theta": c["est_theta"] + ut}
    return F, Finv


def lee_t(T):
    """Forma de la salida (como valida_c3: primero claves que nombran B1/motor/margen, luego el esquema)."""
    if isinstance(T, str):
        T = LC.parsea(T)[0]
    permitidas = CLAVES_T | {"claim", "record_refs", "all", "any", "not", "const", "cmp", "lin", "box", "var", "op",
                             "value", "terms", "abs"} | set(POSE)
    LC.escanea_claves(T, permitidas)
    if not isinstance(T, dict) or set(T) != CLAVES_T:
        raise LC.Rechazo("ESQUEMA", "claves %s; se esperan %s" % (sorted(T) if isinstance(T, dict) else T, sorted(CLAVES_T)))
    tr = T["translation"]
    if not (isinstance(tr, list) and len(tr) == 3 and all(LC.es_num(x) for x in tr)):
        raise LC.Rechazo("ESQUEMA", "translation: [Δd_m, Δl_m, Δθ_deg]")
    for k in ("rotation_l_theta_deg", "linear_scale", "angular_scale", "coupling_deg_per_m"):
        if not LC.es_num(T[k]):
            raise LC.Rechazo("ESQUEMA", "%s: número" % k)
    if T["linear_scale"] <= 0 or T["angular_scale"] <= 0:
        raise LC.Rechazo("ESQUEMA", "escala no positiva")
    if T["robust_subregion"] is not None:
        LC.analiza_cond(T["robust_subregion"], LC.VARS_C3, "robust_subregion")
    if not isinstance(T["evidence"], list) or not isinstance(T["limitations"], list):
        raise LC.Rechazo("ESQUEMA", "evidence y limitations: listas")
    return T


def limites(T):
    L = _ad().LIM; m = []
    tr = T["translation"]
    if abs(tr[0]) > L["dd"] + 1e-12: m.append("traslación longitudinal %.3f > ±%.2f" % (tr[0], L["dd"]))
    if abs(tr[1]) > L["dl"] + 1e-12: m.append("traslación lateral %.3f > ±%.2f" % (tr[1], L["dl"]))
    if abs(tr[2]) > L["dt"] + 1e-12: m.append("corrección de rumbo %.2f > ±%.0f°" % (tr[2], L["dt"]))
    if abs(T["rotation_l_theta_deg"]) > L["dt"] + 1e-12: m.append("giro %.2f > ±%.0f°" % (T["rotation_l_theta_deg"], L["dt"]))
    for k, lim in (("linear_scale", L["esc_lin"]), ("angular_scale", L["esc_ang"])):
        if not lim[0] - 1e-12 <= T[k] <= lim[1] + 1e-12: m.append("%s %.2f fuera de %s" % (k, T[k], lim))
    return m


def transforma_c3(P_sim, T):
    """P_sim: llm_comun.ConsensoC3. Devuelve las máscaras adaptadas (R, Rb, A, Ab) y el objetivo adaptado (sin elegir
    celda todavía: eso lo hace el consenso o aplica_c3a)."""
    rej = P_sim.rej
    c = centroide(P_sim.region, rej)
    F, Finv = mapa_directo(T, c)
    R, Rb, A, Ab = set(), set(), set(), set()
    for q in rej.celdas():
        p = rej.indice(Finv(rej.estado(q)))
        if p is None:
            continue
        if p in P_sim.region: R.add(q)
        if p in P_sim.robusta: Rb.add(q)
        if p in P_sim.acepta: A.add(q)
        if p in P_sim.aborta: Ab.add(q)
    if T["robust_subregion"] is not None:
        Rb = LC.rasteriza(T["robust_subregion"], rej)
    t = None if P_sim.objetivo is None else F(P_sim.objetivo)          # I161/I162: sin posición objetivo, sigue sin ella
    return (R, Rb & R if T["robust_subregion"] is None else Rb, A, Ab), t, c


def aplica_c3a(P_sim, T, calibracion):
    """Una salida T de C3-A sobre la C3 congelada. Devuelve (acepta, motivos, P_real o None, info)."""
    motivos = []
    try:
        T = lee_t(T)
    except LC.Rechazo as e:
        return False, ["%s: %s" % (e.codigo, e.motivo)], None, {}
    motivos += limites(T)
    if motivos:
        return False, motivos, None, {}
    rej = P_sim.rej
    (R, Rb, A, Ab), t, c = transforma_c3(P_sim, T)
    info = dict(centroide=c, n_region=len(R), n_robusta=len(Rb), n_acepta=len(A), n_aborta=len(Ab), objetivo_mapeado=t)
    if not R:
        return False, ["la región adaptada no tiene ninguna celda"], None, info
    if len(LC.componentes(R, rej)) != 1:
        motivos.append("la región adaptada no es conexa (6 vecinos, como C3)")
    if T["robust_subregion"] is not None and not (Rb and Rb <= R):
        motivos.append("robust_subregion vacía o fuera de la región adaptada")
    A = A & R
    ok = Rb & A
    if t is not None and not ok:
        motivos.append("hay posición objetivo y la robusta y el cruce adaptados no se tocan")
    cal = [h for h in calibracion if not h.get("excluido")]
    celda = lambda h: rej.indice({"est_d": h["d"], "est_l": h["l"], "est_theta": h["t"]})
    E = R - P_sim.region
    info["n_expandidas"] = len(E)
    if E:
        if not any(h["exito"] and celda(h) in E for h in cal):
            motivos.append("expansión sin ningún éxito real de calibración en la parte expandida (§17.3, condición 1)")
        X = [[rej.estado(q)[v] for v in POSE] for q in sorted(E)]
        if not bool(_ad().holgura_por_defecto(X).all()):
            motivos.append("la parte expandida sale de la holgura física aprobada (§17.3, condición 3)")
    if any((not h["exito"]) and h.get("failure_category") in _ad().INSEGURAS and celda(h) in R for h in cal):
        motivos.append("un fallo inseguro real queda dentro de la región adaptada (§17.3, condición 2)")
    if motivos:
        return False, motivos, None, info
    obj = None
    if t is not None:
        tc = rej.indice(t)
        if tc not in ok:
            esc = {v: rej.spec[v][2] for v in POSE}
            tc = min(ok, key=lambda q: (sum(((rej.estado(q)[v] - t[v]) / esc[v]) ** 2 for v in POSE), q))
        obj = rej.estado(tc)
    P = LC.ConsensoC3.de_celdas(rej, R, Rb, A, Ab, obj, P_sim.k, objetivo_mediano=t,
                                nota="C3-A: transformación de la C3 congelada", n=getattr(P_sim, "n", None))
    return True, [], P, info


def valida_c3a(P_sim, T, calibracion):
    """Compatibilidad con la firma antigua (acepta, motivos, región): la región es ahora una ConsensoC3."""
    a, m, P, _ = aplica_c3a(P_sim, T, calibracion)
    return a, m, P


def consenso_c3a(P_sim, salidas, calibracion, k=LC.K_CONSENSO):
    """Cinco salidas de C3-A → las válidas → el MISMO consenso que C3 (ConsensoC3.de_mascaras). Devuelve (P o None,
    informe por salida, motivo)."""
    masc, objs, inf = {}, {}, {}
    for i, T in salidas.items():
        a, m, P, _ = aplica_c3a(P_sim, T, calibracion)
        inf[str(i)] = {"valida": a, "motivos": m}
        if a:
            masc[str(i)] = (P.region, P.robusta, P.acepta, P.aborta)
            objs[str(i)] = P.objetivo
    try:
        return LC.ConsensoC3.de_mascaras(masc, objs, P_sim.rej, k), inf, None
    except LC.SinConsenso as e:
        return None, inf, str(e)


def a_json(P_real, P_sim_json, salidas):
    """Fichero de la C3-A congelada: mismo formato que politica_consenso_C3.json (lo carga rt/carga.py) + de dónde sale."""
    d = P_real.a_json()
    d["adaptacion"] = {"de_sha256": hashlib.sha256(LC.canon(P_sim_json).encode()).hexdigest(), "salidas": salidas,
                       "metodo": "adaptacion_c3.consenso_c3a (O-2, 25-nov)"}
    return d


def verifica(d_real, d_sim, calibracion, k=LC.K_CONSENSO):
    """Ida y vuelta de C3-A: rehace la política desde la C3 congelada y las salidas que lleva, y compara las celdas."""
    if d_real["adaptacion"]["de_sha256"] != hashlib.sha256(LC.canon(d_sim).encode()).hexdigest():
        return False
    P, _, _ = consenso_c3a(LC.ConsensoC3.desde_json(d_sim), d_real["adaptacion"]["salidas"], calibracion, k)
    return P is not None and P.mismas_celdas(LC.ConsensoC3.desde_json(d_real, verifica=False))
