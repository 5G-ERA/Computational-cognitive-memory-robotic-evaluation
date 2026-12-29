#!/usr/bin/env python3
"""Prueba de la v1.1 en el Summit simulado · PASO 4 (Mac, sin modelos ni red): de los registros etiquetados al resultado.

Entrada: el .rc.jsonl que escribe analiza_rc.py (el MISMO guion que etiquetó la recogida de los 318: éxito seguro v3,
CRITERIOS_V3 §2, regla de cruce congelada con B1) sobre los ensayos PV11_<n>.
Cada registro se convierte en un evento con los MISMOS campos que eventos_ronda3.s1 (l.253–265 de eventos_ronda3.py):
lecturas d, l, theta_deg (pose de AMCL en el instante de clasificación) y laser_min_m (mínimo del último barrido anterior al
instante, entre range_min y range_max); canales v_lineal, v_angular, holguras y covarianza; resultado success_label.

  EN LA ZONA  = el evento cumple el «yes_si» del meta-parámetro que añadió la v1.1, con la calibración congelada de S1
                (la misma definición de admision.estabilidad_s1; se evalúa, no se abre).
  PERMITIDO   = además el cruce es candidato con la v1.1 entera (admision.clase_retrospectiva).

Modos:
  zona    sólo cuenta cuántos eventos caen en la zona. NO lee ni imprime ningún desenlace. Decide si hace falta otro lote.
  evalua  exige al menos N_PRUEBA (50) eventos en la zona y toma los 50 PRIMEROS por orden de n. Resultado principal:
          éxitos y fallos entre esos 50; PASA si los fallos son como mucho FALLOS_MAX (3), que es lo que deja la cota de
          Wilson a una cola al 95 % en 0,85 o más con n = 50. Lo demás es descriptivo.
  --humo  para los ensayos HUMOPV_<n> (desde el centro; no son la prueba): evalúa con los que haya.

Imprime sólo recuentos, tasas y huellas: ningún id, ninguna pose, ningún valor de la calibración.
Un ensayo lanzado que no deja registro, o que el etiquetado marca «excluido» (salida infactible o fallo de sistema, cat. 10:
las reglas de analiza_v3.py y de bucle_rc.py, las de la recogida), NO es un evento: se cuenta aparte y se informa. Como el
etiquetado sólo excluye por sistema entre los que no salieron bien, se da además la cota contando esos excluidos como fallos.

  python3 -I -B evalua_prueba.py zona|evalua [--humo] LANZADOS REGISTROS.rc.jsonl [SALIDA.json]
  LANZADOS = número de candidatas corridas (lotes enteros y en orden: 80, 120…); los registros tienen que ser PV11_000…
"""
import hashlib, json, os, sys
from statistics import NormalDist

sys.dont_write_bytecode = True
R3 = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria"
sys.path.insert(0, R3 + "/comun")
import admision as AD, atribucion as AT, base as B, condiciones as C, esquemas as S   # noqa: E402

LIB = (R3 + "/tandas/congeladas/liberacion_v2.json", "7f94d43390b5ea875b2fbbe19beed786a8cfa9b694b6c46f9118fbb0959f9fbf")
CAL = (R3 + "/tandas/congeladas/calibracion_S1.json", "6a2aa7883ce18feefc43a7216e12c4c56ab53ad819568686d4dd669f2db3b571")
B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
N_PRUEBA = 50            # Renxi, 10-dic-2026
FALLOS_MAX = 3           # con n = 50: 47/50 → cota 0,859 ≥ 0,85; 46/50 → 0,833 < 0,85
THETA = 0.85
Z1 = NormalDist().inv_cdf(0.95)


def cota(k, n):
    return AD.wilson(k, n, z=Z1)[0] if n else None


def carga(ruta, sha):
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == sha, "huella distinta de la congelada: %s" % os.path.basename(ruta)
    return json.loads(b)


def evento(r):
    """Copia de la construcción de eventos_ronda3.s1 (l.247–265), sin el emparejamiento con la vista."""
    e, c, b = r["robot_estimated_position_values"], r["localisation_covariance"], r["barrido_en_clasificacion"]
    validos = [x / 1000.0 for x in b["rangos_mm"] if x is not None and b["range_min"] <= x / 1000.0 <= b["range_max"]]
    assert b["t_llegada"] <= r["classification_timestamp"] + 1e-6, "barrido posterior al instante"
    return {"clase": "S1",
            "lecturas": {"d": e["d"], "l": e["l"], "theta_deg": e["t"], "laser_min_m": round(min(validos), 3)},
            "canales": {"v_lineal": r["approach_velocity"], "v_angular": r["angular_velocity"],
                        "holgura_izq_m": r["left_clearance"], "holgura_der_m": r["right_clearance"],
                        "cov_xx": c[0], "cov_xy": c[1], "cov_yy": c[2], "cov_yawyaw": c[3]},
            "resultado": {"exito_seguro": r["success_label"], "categoria": r["failure_category"], "atribuible": None}}


def bloque(evs):
    n = len(evs); s = sum(x["exito"] for x in evs)
    return {"n": n, "exitos": s, "fallos": n - s, "tasa": round(s / n, 4) if n else None,
            "cota_wilson_una_cola_95": round(cota(s, n), 4) if n else None}


def main():
    a = [x for x in sys.argv[1:] if x != "--humo"]; humo = "--humo" in sys.argv
    modo, lanzados, ruta = a[0], int(a[1]), a[2]; salida = a[3] if len(a) > 3 else None
    assert modo in ("zona", "evalua")
    pref = "HUMOPV_" if humo else "PV11_"
    lib, cal = carga(*LIB), carga(*CAL)
    anadidos = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"]
    assert len(anadidos) == 1
    cond = cal["c"][anadidos[0]]["yes_si"]; prep = S.roles_de_preparacion(lib)
    crudo = open(ruta, "rb").read()
    filas = [json.loads(l) for l in crudo.decode().splitlines() if l.strip()]
    assert all(r["trial_id"].startswith(pref) for r in filas), "hay registros que no son de %s" % pref
    ns = [int(r["trial_id"][len(pref):]) for r in filas]
    assert len(set(ns)) == len(ns), "ensayos repetidos"
    filas = [r for _, r in sorted(zip(ns, filas), key=lambda z: z[0])]; ns = sorted(ns)
    assert all(0 <= n < lanzados for n in ns), "hay registros de ensayos que no se declararon lanzados"
    assert humo or lanzados % 40 == 0, "se corren lotes enteros de 40"
    sin_registro = lanzados - len(ns)
    assert all(B1_SHA in (r.get("B1_version") or "") for r in filas), "algún registro no es de B1"
    assert all(r.get("sesgo_rango") in (0, 0.0) for r in filas), "algún registro trae sesgo de distancia"
    excl = [r for r in filas if r.get("excluido")]
    vivos = [r for r in filas if not r.get("excluido")]
    sin_estado = [r for r in vivos if not r.get("robot_estimated_position_values") or not r.get("barrido_en_clasificacion")]
    assert not sin_estado, "%d registros no excluidos sin estado en el instante de clasificación" % len(sin_estado)
    assert all(isinstance(r.get("success_label"), bool) for r in vivos), "algún registro no excluido sin etiqueta"
    assert all((r.get("laser_v2") or {}).get("ok") is True for r in vivos), "algún registro sin el láser de la recogida v2"
    E = []
    for r in vivos:
        ev = evento(r)
        assert not AT.evento_atribuible(ev)
        estado = B.estado_plano(ev["lecturas"], ev["canales"])
        z = C.evalua_lect(cond, estado)
        assert z is not None
        k = AD.clase_retrospectiva(B.base_de_evento(ev, lib, cal), prep)
        E.append({"zona": z is True, "permitido": k == "permitido", "exito": ev["resultado"]["exito_seguro"] is True,
                  "categoria": ev["resultado"]["categoria"], "en_marcha": abs(ev["canales"]["v_lineal"]) > 0})
    Z = [x for x in E if x["zona"]]
    res = {"que": "HUMO (no es la prueba)" if humo else "prueba de la v1.1 en el Summit simulado",
           "registros_sha256": hashlib.sha256(crudo).hexdigest(), "liberacion_sha": LIB[1], "calibracion_S1_sha": CAL[1],
           "ensayos_lanzados": lanzados, "sin_registro": sin_registro, "excluidos_por_el_etiquetado": len(excl), "eventos": len(E), "eventos_en_la_zona": len(Z),
           "bastan": len(Z) >= N_PRUEBA}
    if modo == "evalua":
        assert humo or len(Z) >= N_PRUEBA, "aún no hay %d eventos en la zona: falta otro lote" % N_PRUEBA
        P = Z if humo else Z[:N_PRUEBA]
        pr = bloque(P)
        if not humo:
            pr["regla"] = "pasa si los fallos son <= %d de %d (cota de Wilson a una cola al 95 %% >= %.2f)" % (FALLOS_MAX, N_PRUEBA, THETA)
            pr["pasa"] = pr["fallos"] <= FALLOS_MAX
            assert pr["pasa"] == (cota(pr["exitos"], pr["n"]) >= THETA), "la regla en enteros y la cota no coinciden"
        cats = {}
        for x in P:
            if not x["exito"]:
                cats[str(x["categoria"])] = cats.get(str(x["categoria"]), 0) + 1
        pr["fallos_por_categoria"] = cats
        pr["deciden_en_marcha"] = sum(x["en_marcha"] for x in P)
        res["principal_primeros_en_la_zona"] = pr
        if not humo:
            # sensibilidad: los ensayos sin registro o excluidos ANTERIORES al último de los 50, contados como fallos de la zona
            ultimo = [n for n, r in zip(ns, filas) if not r.get("excluido")][[i for i, x in enumerate(E) if x["zona"]][N_PRUEBA - 1]]
            fuera = sum(1 for n in range(ultimo) if n not in set(ns)) + sum(1 for n, r in zip(ns, filas) if r.get("excluido") and n < ultimo)
            res["sensibilidad_excluidos_como_fallos"] = {"excluidos_o_sin_registro_antes_del_ultimo": fuera, "n": N_PRUEBA + fuera,
                                                          "exitos": pr["exitos"],
                                                          "cota_wilson_una_cola_95": round(cota(pr["exitos"], N_PRUEBA + fuera), 4)}
        res["descriptivo"] = {
            "permitidos_entre_los_de_la_prueba": bloque([x for x in P if x["permitido"]]),
            "todos_los_eventos_en_la_zona_corridos": bloque(Z),
            "eventos_fuera_de_la_zona": bloque([x for x in E if not x["zona"]]),
            "permitidos_fuera_de_la_zona": sum(1 for x in E if x["permitido"] and not x["zona"])}
    txt = json.dumps(res, indent=1, ensure_ascii=False)
    if salida:
        with open(salida, "x") as f:
            f.write(txt + "\n")
        os.chmod(salida, 0o444)
    print(txt)


if __name__ == "__main__":
    main()
