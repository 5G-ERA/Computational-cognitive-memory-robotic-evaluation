#!/usr/bin/env python3
"""Prueba de la versión del Summit de OTRO BRAZO (Opus por CLI, Luna por CLI; exploratorios) sobre los cruces simulados
del Summit grabados el 10-dic-2026. Mac, sin modelos, sin red, sin simulación.

Es evalua_pa.py (sha ad07c0bd…, la prueba de Kimi del 10-dic) con estos cambios, y ninguno más:
  1. la versión, la calibración de S1 y el código común son los del BRAZO (su árbol, sus huellas);
  2. la ZONA es la de admision.estabilidad_s1: el evento cumple el «yes_si» de TODOS los meta-parámetros que añadió el
     modelo (en Kimi era uno); si alguno queda sin resolver, el evento NO está en la zona y se cuenta aparte;
  3. se da además la cota exacta de Clopper–Pearson a una cola (nivel 0,05), que es la que pide Renxi; la regla en
     enteros es la misma: pasa si fallan como mucho 3 de 50 (47/50 → 0,852 ≥ 0,85; 46/50 → 0,826);
  4. los bloques grabados son 21 (no 40): --tope vale con los 21 y entonces pasa si la cota EXACTA es ≥ θ;
  5. el brazo «kimi-regresion» sólo admite el modo zona (no lee desenlaces): sirve para comprobar que este guion cuenta
     como el del 10-dic (764 eventos y 51 en la zona en los bloques 1–15). La prueba de Kimi no se reevalúa.

De los ensayos FUERA de la zona del brazo no se lee ni se imprime ningún desenlace. Imprime sólo recuentos, tasas y
huellas: ningún id, ninguna pose, ningún nombre ni valor de la versión o de la calibración.
  python3 -I -B evalua_pa_brazo.py zona|evalua [--tope] BRAZO BLOQUES PLAN.json SALIDA.json|- REGISTROS.rc.jsonl [...]
"""
import hashlib, json, os, sys
from math import comb
from statistics import NormalDist

sys.dont_write_bytecode = True
RAIZ = "/Users/adrianlendinezibanez/Documents/_agentes"
BRAZOS = {
    "claude-opus-cc": (RAIZ + "/exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
                       "55ac70498205bda5a4661c00d936cdff7bdd68147b21314b0ec97392875a11b4",
                       "8ec0eaaa57c00c148650e77a0282ed1efae5f107ba302656426e9a25d52afeb8"),
    "gpt-luna-codex": (RAIZ + "/exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria",
                       "9e4afcc555267a1220f0f160a2027b09b60f8cd7707be512304155e75f55959c",
                       "ebf2c9d7e1ef93b1692ca387a8fd96613b276fde22a6c79c67a80b5a0567969a"),
    "kimi-regresion": (RAIZ + "/exp2-g1-ronda3-2026-12-03/maquinaria",
                       "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf",
                       "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571"),
}
B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
N_PRUEBA = 50
FALLOS_MAX = 3
BLOQUES_PLAN = 40
BLOQUES_GRABADOS = 21
Z1 = NormalDist().inv_cdf(0.95)


def cp_inf(k, n, a=0.05):
    """Cota inferior exacta de Clopper–Pearson a una cola."""
    if n == 0:
        return None
    if k == 0:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(200):
        m = (lo + hi) / 2
        if sum(comb(n, i) * m ** i * (1 - m) ** (n - i) for i in range(k, n + 1)) < a:
            lo = m
        else:
            hi = m
    return lo


def carga(ruta, sha):
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == sha, "huella distinta de la congelada: %s" % os.path.basename(ruta)
    return json.loads(b)


def tiene_estado(r):
    e, c = r.get("robot_estimated_position_values"), r.get("localisation_covariance")
    return bool(e) and all(isinstance(e.get(k), (int, float)) for k in "dlt") and bool(c) and len(c) == 4


def evento(r):
    e, c, b = r["robot_estimated_position_values"], r["localisation_covariance"], r.get("barrido_en_clasificacion")
    validos = []
    if b:
        validos = [x / 1000.0 for x in b["rangos_mm"] if x is not None and b["range_min"] <= x / 1000.0 <= b["range_max"]]
        assert b["t_llegada"] <= r["classification_timestamp"] + 1e-6, "barrido posterior al instante"
    return {"clase": "S1",
            "lecturas": {"d": e["d"], "l": e["l"], "theta_deg": e["t"], "laser_min_m": round(min(validos), 3) if validos else None},
            "canales": {"v_lineal": r["approach_velocity"], "v_angular": r["angular_velocity"],
                        "holgura_izq_m": r["left_clearance"], "holgura_der_m": r["right_clearance"],
                        "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[2], "cov_yawyaw": c[3]},
            "resultado": {"exito_seguro": r.get("success_label"), "categoria": r.get("failure_category"), "atribuible": None}}


def main():
    banderas = {x for x in sys.argv[1:] if x.startswith("--")}; a = [x for x in sys.argv[1:] if not x.startswith("--")]
    assert banderas <= {"--tope"}
    tope = "--tope" in banderas
    modo, brazo, nb, ruta_plan, salida, rutas = a[0], a[1], int(a[2]), a[3], a[4], a[5:]
    assert modo in ("zona", "evalua") and rutas and brazo in BRAZOS
    assert not (brazo == "kimi-regresion" and modo != "zona"), "la prueba de Kimi no se reevalúa: sólo el modo zona"
    R3, LIB_SHA, CAL_SHA = BRAZOS[brazo]
    sys.path.insert(0, R3 + "/comun")
    import admision as AD, atribucion as AT, base as B, condiciones as C, entradas as E, esquemas as S   # noqa: E402
    THETA = float(E.THETA)
    assert THETA == 0.85
    assert cp_inf(N_PRUEBA - FALLOS_MAX, N_PRUEBA) >= THETA > cp_inf(N_PRUEBA - FALLOS_MAX - 1, N_PRUEBA)

    def wil(k, n):
        return AD.wilson(k, n, z=Z1)[0] if n else None

    def bloque(evs):
        n = len(evs); s = sum(x["exito"] for x in evs)
        return {"n": n, "exitos": s, "fallos": n - s, "tasa": round(s / n, 4) if n else None,
                "cota_exacta_clopper_pearson_una_cola_005": round(cp_inf(s, n), 4) if n else None,
                "cota_wilson_una_cola_95": round(wil(s, n), 4) if n else None}

    lib = carga(R3 + "/tandas/congeladas/liberacion_v2.json", LIB_SHA)
    cal = carga(R3 + "/tandas/congeladas/calibracion_S1.json", CAL_SHA)
    assert cal["clase"] == "S1" and cal["liberacion_sha"] == LIB_SHA
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    assert len(anadidos) >= 1
    conds = [cal["c"][z]["yes_si"] for z in anadidos]; prep = S.roles_de_preparacion(lib)
    crudos = [open(r, "rb").read() for r in rutas]
    filas = [json.loads(l) for c in crudos for l in c.decode().splitlines() if l.strip()]
    assert all(r["trial_id"].startswith("PA11_") for r in filas)
    por = {}
    for r in filas:
        n = int(r["trial_id"][5:]); assert n not in por, "ensayo repetido"; por[n] = r
    plan = json.load(open(ruta_plan)); assert 1 <= nb <= BLOQUES_GRABADOS and len(plan["bloques"]) == BLOQUES_PLAN
    assert not tope or nb == BLOQUES_GRABADOS, "--tope sólo con los 21 bloques grabados"
    bl = [x for x in plan["bloques"] if x["bloque"] <= nb]; assert [x["bloque"] for x in bl] == list(range(1, nb + 1))
    lanzados = sorted(int(t[5:]) for x in bl for t in x["gpuedge"] + x["a6000"])
    assert set(por) == set(lanzados) - {n for n in lanzados if n not in por} and set(por) <= set(lanzados), \
        "hay registros de ensayos que no son de los bloques 1…%d" % nb
    sin_registro = [n for n in lanzados if n not in por]
    assert all(B1_SHA in (r.get("B1_version") or "") for r in por.values()), "algún registro no es de B1"
    assert all(r.get("sesgo_rango") in (0, 0.0) for r in por.values()), "algún registro trae sesgo de distancia"
    assert all(r.get("fase") == "PA11" for r in por.values())
    cuenta = {"excluidos_por_el_etiquetado": 0, "excluidos_con_estado_en_la_zona": 0, "sin_estado": 0, "eventos": 0,
              "eventos_con_la_zona_sin_resolver": 0}
    E_, excl_zona = [], []
    for n in sorted(por):
        r = por[n]; ex = bool(r.get("excluido"))
        if ex:
            cuenta["excluidos_por_el_etiquetado"] += 1
        if not tiene_estado(r):
            cuenta["sin_estado"] += (not ex)
            continue
        ev = evento(r)
        estado = B.estado_plano(ev["lecturas"], ev["canales"])
        vals = [C.evalua_lect(c, estado) for c in conds]
        z = all(v is True for v in vals)
        if ex:
            if z:
                cuenta["excluidos_con_estado_en_la_zona"] += 1; excl_zona.append(n)
            continue
        assert isinstance(r.get("success_label"), bool), "registro no excluido sin etiqueta"
        assert (r.get("laser_v2") or {}).get("ok") is True, "registro sin el láser de la recogida v2"
        assert not AT.evento_atribuible(ev)
        cuenta["eventos"] += 1
        cuenta["eventos_con_la_zona_sin_resolver"] += any(v is None for v in vals)
        if not z:
            continue                      # FUERA DE LA ZONA DEL BRAZO: no se mira nada más de este ensayo
        E_.append({"n": n, "r": r, "ev": ev})
    res = {"que": "prueba de la versión del Summit del brazo %s sobre los cruces simulados grabados el 10-dic-2026 (EXPLORATORIO)" % brazo
                  if brazo != "kimi-regresion" else "REGRESIÓN del guion: recuento de zona de Kimi, sin desenlaces",
           "brazo": brazo, "registros_sha256": [hashlib.sha256(c).hexdigest() for c in crudos], "liberacion_sha": LIB_SHA,
           "calibracion_S1_sha": CAL_SHA, "meta_parametros_anadidos_por_el_modelo": len(anadidos), "bloques": nb,
           "ensayos_lanzados": len(lanzados), "sin_registro": len(sin_registro), **cuenta,
           "eventos_en_la_zona": len(E_), "bastan": len(E_) >= N_PRUEBA}
    if modo == "evalua":
        assert tope or len(E_) >= N_PRUEBA, "aún no hay %d eventos en la zona" % N_PRUEBA
        assert tope or nb == 1 or True
        Z = []
        for x in E_:
            ev = x["ev"]
            k = AD.clase_retrospectiva(B.base_de_evento(ev, lib, cal), prep)
            Z.append({"n": x["n"], "permitido": k == "permitido", "exito": ev["resultado"]["exito_seguro"] is True,
                      "categoria": ev["resultado"]["categoria"], "en_marcha": abs(ev["canales"]["v_lineal"]) > 0})
        P = Z if (tope and len(Z) < N_PRUEBA) else Z[:N_PRUEBA]
        pr = bloque(P)
        if len(P) == N_PRUEBA:
            pr["regla"] = "pasa si fallan <= %d de %d (cota exacta a una cola, nivel 0,05, >= %.2f; la de Wilson coincide)" % (FALLOS_MAX, N_PRUEBA, THETA)
            pr["pasa"] = pr["fallos"] <= FALLOS_MAX
            assert pr["pasa"] == (cp_inf(pr["exitos"], pr["n"]) >= THETA) == (wil(pr["exitos"], pr["n"]) >= THETA)
        else:
            pr["regla"] = "TOPE: 21 bloques grabados y menos de %d eventos en la zona; pasa si la cota exacta >= %.2f" % (N_PRUEBA, THETA)
            pr["pasa"] = bool(pr["n"]) and cp_inf(pr["exitos"], pr["n"]) >= THETA
        ultimo = P[-1]["n"] if P else -1
        ez = sum(1 for n in excl_zona if n < ultimo)
        res["sensibilidad_excluidos_en_la_zona_como_fallos"] = {
            "excluidos_en_la_zona_antes_del_ultimo": ez, "n": pr["n"] + ez, "exitos": pr["exitos"],
            "cota_exacta_clopper_pearson_una_cola_005": round(cp_inf(pr["exitos"], pr["n"] + ez), 4) if pr["n"] + ez else None,
            "sin_registro_o_sin_estado_antes_del_ultimo": sum(1 for n in sin_registro if n < ultimo)
            + sum(1 for n, r in por.items() if n < ultimo and not r.get("excluido") and not tiene_estado(r))}
        cats = {}
        for x in P:
            if not x["exito"]:
                cats[str(x["categoria"])] = cats.get(str(x["categoria"]), 0) + 1
        pr["fallos_por_categoria"] = cats
        pr["deciden_en_marcha"] = sum(x["en_marcha"] for x in P)
        res["principal_primeros_en_la_zona"] = pr
        res["descriptivo"] = {"permitidos_entre_los_de_la_prueba": bloque([x for x in P if x["permitido"]]),
                              "todos_los_eventos_en_la_zona_corridos": bloque(Z)}
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    if salida != "-":
        with open(salida, "x") as f:
            f.write(txt + "\n")
        os.chmod(salida, 0o444)
    print(txt)


if __name__ == "__main__":
    main()
