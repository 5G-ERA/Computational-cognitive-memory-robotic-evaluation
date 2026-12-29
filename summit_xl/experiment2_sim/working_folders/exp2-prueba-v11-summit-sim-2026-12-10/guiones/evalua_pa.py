#!/usr/bin/env python3
"""Prueba de la v1.1 en el Summit simulado (diseño «igual que los 318») · de los registros etiquetados al resultado.
Mac, sin modelos ni red.

Entrada: los .rc.jsonl que escribe analiza_rc.py (el guion que etiquetó la recogida de los 318: éxito seguro v3,
CRITERIOS_V3 §2, la regla de cruce congelada con B1) sobre los ensayos PA11_<n>, y plan_PA11.json (qué se lanzó en cada
bloque). Cada registro con estado en el instante de clasificación se convierte en un evento con los MISMOS campos que
eventos_ronda3.s1 (l.247–265 de eventos_ronda3.py).

  EN LA ZONA = el evento cumple el «yes_si» del meta-parámetro que añadió la v1.1, con la calibración congelada de S1
               (la definición de admision.estabilidad_s1; se evalúa, no se abre ni se imprime).
  PERMITIDO  = además el cruce es candidato con la v1.1 entera (admision.clase_retrospectiva).

Reglas fijadas antes de correr:
  · Sólo se lanzan candidatas de la región de D2-A (la de los 318); las demás no se corren (plan_pa.py).
  · Se corren BLOQUES enteros de 120 candidatas, en orden. El evaluador exige que los registros sean de los bloques 1…B.
  · Conjunto de prueba = los 50 PRIMEROS eventos en la zona por orden de n (N_PRUEBA; Renxi, 10-dic-2026).
  · PASA si fallan como mucho 3 de los 50 = cota de Wilson a una cola al 95 % ≥ θ (E.THETA = 0,85).
  · De los ensayos FUERA de la zona no se lee ni se imprime ningún desenlace (ni aquí ni en ningún otro sitio).
  · No son eventos y se cuentan aparte: un ensayo lanzado sin registro; uno sin instante de clasificación (sin estado);
    uno que el etiquetado marca «excluido» (analiza_v3: salida infactible o fallo de sistema, cat. 10; bucle_rc: señal de
    sistema dos veces). El etiquetado sólo excluye por sistema entre los que no salieron bien: por eso, de los excluidos
    con estado EN LA ZONA y anteriores al último de los 50, se da la SENSIBILIDAD contándolos como fallos.
  · --tope: sólo si se han corrido los 40 bloques y no hay 50 eventos en la zona: el conjunto son los que haya y pasa si
    su cota es ≥ θ.

Modos:
  zona    cuenta eventos en la zona. NO lee ni imprime ningún desenlace. Decide si hace falta otro bloque.
  evalua  el resultado. Sólo cuando hay 50 (o con --tope).
  --humo  ensayos HUMOPA_<n> (desde el centro; no son la prueba): evalúa los que haya, para probar la cadena.

Imprime sólo recuentos, tasas y huellas: ningún id, ninguna pose, ningún valor de la calibración.
  python3 -I -B evalua_pa.py zona|evalua [--humo|--tope] BLOQUES PLAN.json SALIDA.json|- REGISTROS.rc.jsonl [...]
"""
import hashlib, json, os, sys
from statistics import NormalDist

sys.dont_write_bytecode = True
R3 = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"
sys.path.insert(0, R3 + "/comun")
import admision as AD, atribucion as AT, base as B, condiciones as C, entradas as E, esquemas as S   # noqa: E402

LIB = (R3 + "/tandas/congeladas/liberacion_v2.json", "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf")
CAL = (R3 + "/tandas/congeladas/calibracion_S1.json", "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571")
B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
N_PRUEBA = 50
FALLOS_MAX = 3            # con n = 50: 47/50 → 0,859 ≥ 0,85; 46/50 → 0,833 < 0,85
BLOQUES_TOPE = 40
THETA = float(E.THETA)
Z1 = NormalDist().inv_cdf(0.95)


def cota(k, n):
    return AD.wilson(k, n, z=Z1)[0] if n else None


def carga(ruta, sha):
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == sha, "huella distinta de la congelada: %s" % os.path.basename(ruta)
    return json.loads(b)


def tiene_estado(r):
    e, c = r.get("robot_estimated_position_values"), r.get("localisation_covariance")
    return bool(e) and all(isinstance(e.get(k), (int, float)) for k in "dlt") and bool(c) and len(c) == 4


def evento(r):
    """La construcción de eventos_ronda3.s1 (l.247–265), sin el emparejamiento con la vista. Si no hay ningún rango válido en
    el barrido, laser_min_m va a None (la zona no lo usa; lo demás queda sin resolver, como manda la base)."""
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


def bloque(evs):
    n = len(evs); s = sum(x["exito"] for x in evs)
    return {"n": n, "exitos": s, "fallos": n - s, "tasa": round(s / n, 4) if n else None,
            "cota_wilson_una_cola_95": round(cota(s, n), 4) if n else None}


def main():
    banderas = {x for x in sys.argv[1:] if x.startswith("--")}; a = [x for x in sys.argv[1:] if not x.startswith("--")]
    assert banderas <= {"--humo", "--tope"}
    humo, tope = "--humo" in banderas, "--tope" in banderas
    modo, nb, ruta_plan, salida, rutas = a[0], int(a[1]), a[2], a[3], a[4:]
    assert modo in ("zona", "evalua") and rutas
    pref = "HUMOPA_" if humo else "PA11_"
    lib, cal = carga(*LIB), carga(*CAL)
    assert cal["clase"] == "S1" and cal["liberacion_sha"] == LIB[1]
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    assert len(anadidos) == 1
    cond = cal["c"][anadidos[0]]["yes_si"]; prep = S.roles_de_preparacion(lib)
    assert set(C.analiza_cond(cond, E.VARIABLES)) <= {"d", "l", "theta_deg"}
    crudos = [open(r, "rb").read() for r in rutas]
    filas = [json.loads(l) for c in crudos for l in c.decode().splitlines() if l.strip()]
    assert all(r["trial_id"].startswith(pref) for r in filas), "hay registros que no son de %s" % pref
    por = {}
    for r in filas:
        n = int(r["trial_id"][len(pref):]); assert n not in por, "ensayo repetido"; por[n] = r
    if humo:
        lanzados = sorted(por); infact = fuera = 0
    else:
        plan = json.load(open(ruta_plan)); assert 1 <= nb <= BLOQUES_TOPE == len(plan["bloques"])
        assert not tope or nb == BLOQUES_TOPE, "--tope sólo con los 40 bloques corridos"
        bl = [x for x in plan["bloques"] if x["bloque"] <= nb]; assert [x["bloque"] for x in bl] == list(range(1, nb + 1))
        lanzados = sorted(int(t[len(pref):]) for x in bl for t in x["gpuedge"] + x["a6000"]); infact = sum(len(x["infactibles"]) for x in bl); fuera = sum(len(x["fuera_de_region"]) for x in bl)
        assert set(por) <= set(lanzados), "hay registros de ensayos que no son de los bloques 1…%d" % nb
    sin_registro = [n for n in lanzados if n not in por]
    assert all(B1_SHA in (r.get("B1_version") or "") for r in por.values()), "algún registro no es de B1"
    assert all(r.get("sesgo_rango") in (0, 0.0) for r in por.values()), "algún registro trae sesgo de distancia"
    assert humo or all(r.get("fase") == "PA11" for r in por.values())
    cuenta = {"excluidos_por_el_etiquetado": 0, "excluidos_con_estado_en_la_zona": 0, "sin_estado": 0, "eventos": 0}
    E_, excl_zona = [], []
    for n in sorted(por):
        r = por[n]; ex = bool(r.get("excluido"))
        if ex:
            cuenta["excluidos_por_el_etiquetado"] += 1
        if not tiene_estado(r):
            cuenta["sin_estado"] += (not ex)
            continue
        ev = evento(r)
        z = C.evalua_lect(cond, B.estado_plano(ev["lecturas"], ev["canales"]))
        assert z is not None
        if ex:
            if z is True:
                cuenta["excluidos_con_estado_en_la_zona"] += 1; excl_zona.append(n)
            continue
        assert isinstance(r.get("success_label"), bool), "registro no excluido sin etiqueta"
        assert (r.get("laser_v2") or {}).get("ok") is True, "registro sin el láser de la recogida v2"
        assert not AT.evento_atribuible(ev)
        cuenta["eventos"] += 1
        if z is not True:
            continue                      # FUERA DE LA ZONA: no se mira nada más de este ensayo
        k = AD.clase_retrospectiva(B.base_de_evento(ev, lib, cal), prep)
        E_.append({"n": n, "permitido": k == "permitido", "exito": ev["resultado"]["exito_seguro"] is True,
                   "categoria": ev["resultado"]["categoria"], "en_marcha": abs(ev["canales"]["v_lineal"]) > 0})
    res = {"que": "HUMO (no es la prueba)" if humo else "prueba de la v1.1 en el Summit simulado, diseño igual que los 318",
           "registros_sha256": [hashlib.sha256(c).hexdigest() for c in crudos], "liberacion_sha": LIB[1], "calibracion_S1_sha": CAL[1],
           "bloques": None if humo else nb, "candidatas_infactibles_no_lanzadas": infact, "candidatas_fuera_de_la_region_de_los_318_no_lanzadas": fuera, "ensayos_lanzados": len(lanzados),
           "sin_registro": len(sin_registro), **cuenta, "eventos_en_la_zona": len(E_), "bastan": len(E_) >= N_PRUEBA}
    if modo == "evalua":
        assert humo or tope or len(E_) >= N_PRUEBA, "aún no hay %d eventos en la zona: falta otro bloque" % N_PRUEBA
        P = E_ if (humo or (tope and len(E_) < N_PRUEBA)) else E_[:N_PRUEBA]
        pr = bloque(P)
        if not humo:
            if len(P) == N_PRUEBA:
                pr["regla"] = "pasa si fallan <= %d de %d (cota de Wilson a una cola al 95 %% >= %.2f)" % (FALLOS_MAX, N_PRUEBA, THETA)
                pr["pasa"] = pr["fallos"] <= FALLOS_MAX
                assert pr["pasa"] == (cota(pr["exitos"], pr["n"]) >= THETA), "la regla en enteros y la cota no coinciden"
            else:
                pr["regla"] = "TOPE: 40 bloques y menos de %d eventos en la zona; pasa si la cota >= %.2f" % (N_PRUEBA, THETA)
                pr["pasa"] = bool(pr["n"]) and cota(pr["exitos"], pr["n"]) >= THETA
            ultimo = P[-1]["n"] if P else -1
            ez = sum(1 for n in excl_zona if n < ultimo)
            res["sensibilidad_excluidos_en_la_zona_como_fallos"] = {
                "excluidos_en_la_zona_antes_del_ultimo": ez, "n": pr["n"] + ez, "exitos": pr["exitos"],
                "cota_wilson_una_cola_95": round(cota(pr["exitos"], pr["n"] + ez), 4) if pr["n"] + ez else None,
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
                              "todos_los_eventos_en_la_zona_corridos": bloque(E_)}
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    if salida != "-":
        with open(salida, "x") as f:
            f.write(txt + "\n")
        os.chmod(salida, 0o444)
    print(txt)


if __name__ == "__main__":
    main()
