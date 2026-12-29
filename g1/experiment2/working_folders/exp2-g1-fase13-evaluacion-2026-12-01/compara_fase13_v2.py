#!/usr/bin/env python3
"""Fase 13 · lo que se da (ADENDA_FASE13.md 4), escrito ANTES de correr · 1-dic-2026 · v2, tras la revisión en contra.

Las cinco políticas se corren en la MISMA sesión: B1, C2, C2.5, C2-A y C2.5-A, sobre las 24 condiciones formales (decisión de Adrián,
1-dic: «Las cinco juntas»). Además:
  · C3: la de la fase 10 (30-nov), que no se repite;
  · C3-A: NO MEDIDA. Su adaptación salió FALLIDA y cuenta como «no cruza» en las 24 (regla de Adrián, 1-dic 13:25).
Da:
  1. por política: éxito seguro / cruza y falla / no cruza; los ensayos de sistema que se repitieron;
     R = éxito seguro / ensayos válidos (§19); FP = cruza y falla / (éxito seguro + cruza y falla), la tasa de falsos positivos
     inseguros de §19 (casos aceptados, es decir cruzados, que no acaban en éxito seguro);
  2. la ganancia de la calibración G = R_A − R_ZS con la sin adaptar de la MISMA sesión y, aparte, con la de la fase 10;
  3. las parejas por condición (§18): la principal, C3-A frente a C2.5-A, y las secundarias;
  4. la DECISIÓN separada del DESENLACE: la decisión no tiene ruido (mismo estado, misma decisión); el desenlace de un cruce sí;
  5. el RUIDO medido: (a) B1, C2 y C2.5 de hoy frente a las de la fase 10, condición a condición; (b) en cada sesión, los cruces
     desde la posición de salida, que son la travesía de B1 repetida; (c) los cruces desde una misma posición objetivo;
  6. lo mismo sin C14 ni C20 (la sensibilidad declarada en la fase 11).
Sin prueba de significación con 24 condiciones. Sale con error, y no compara nada, si falta o sobra una fila válida.

Regla de la adenda (7): una travesía cortada por el tope de 150 s que no dejó registro la marca el bucle (cruce.cortada_sin_registro)
y no se repite; analiza la da como «sistema» por no tener registro, y aquí cuenta como «cruza y falla».

    /usr/bin/python3 -I -B compara_fase13.py CLASIFICACION_F13.jsonl ENSAYOS_F13.jsonl [SALIDA.json]
"""
import collections
import hashlib
import json
import statistics
import sys
from pathlib import Path

F10 = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-fase10-sim-2026-11-30/resultados/formal")
F10_CLAS = (F10 / "clasificacion.jsonl", "b9e215c69b4be23e71f8464cfce7d00b473125cf6ef019db9e9008d4fdc79065")
F10_ENS = (F10 / "ensayos.jsonl", "cda518a7101b80e65e2ad5c13572557560abea5d650013f86a4ac226bbb918f7")
CORRIDAS = ("B1", "C2", "C2.5", "C2-A", "C2.5-A")
ORDEN = ("B1", "C2", "C2.5", "C3", "C2-A", "C2.5-A", "C3-A")
REGLA = "C3-A"
DE_DONDE = dict({p: "hoy, misma sesión" for p in CORRIDAS}, **{"C3": "fase 10 (30-nov), no se repite",
                                                                "C3-A": "NO MEDIDA: adaptación fallida, «no cruza» por regla"})
SIN = ("C14", "C20")
SIN_REGISTRO = "sin registro copiado de la travesía"
CLASES = ("éxito seguro", "cruza y falla", "no cruza")
PAREJAS = (("C3-A", "C2.5-A", "principal (§18)"), ("C3-A", "C2-A", "secundaria"), ("C2.5-A", "C2-A", "secundaria"),
           ("C2-A", "C2", "adaptada frente a sin adaptar"), ("C2.5-A", "C2.5", "adaptada frente a sin adaptar"),
           ("C3-A", "C3", "adaptada frente a sin adaptar"), ("C2-A", "B1", "frente a B1"), ("C2.5-A", "B1", "frente a B1"),
           ("C3-A", "B1", "frente a B1"), ("C2", "B1", "frente a B1"), ("C2.5", "B1", "frente a B1"))
ADAPTADAS = (("C2-A", "C2"), ("C2.5-A", "C2.5"))


class Falta(Exception):
    pass


def lee(ruta):
    return [json.loads(l) for l in open(ruta) if l.strip()]


def sha(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def junta(clas, ens):
    """Une cada fila de la clasificación con su ensayo (analiza escribe una fila por ensayo, en el mismo orden) y aplica la regla 7."""
    if len(clas) != len(ens):
        raise Falta("la clasificación tiene %d filas y los ensayos %d" % (len(clas), len(ens)))
    out = []
    for c, e in zip(clas, ens):
        if (c["condicion"], c["politica"]) != (e["condicion"]["id"], e["politica"]):
            raise Falta("la clasificación y los ensayos no van en el mismo orden (%s %s frente a %s %s)" % (
                c["condicion"], c["politica"], e["condicion"]["id"], e["politica"]))
        ep = e.get("episodio") or {}
        cr = ep.get("cruce") or {}
        c = dict(c, t_pared_s=e.get("t_pared_s"), motivo_episodio=ep.get("motivo_fin"), fallo_politica=ep.get("fallo_politica"),
                 rc_travesia=cr.get("rc_travesia"))
        if cr.get("cortada_sin_registro"):
            if c["clase"] != "sistema" or c.get("nota") != SIN_REGISTRO:
                raise Falta("%s %s: el bucle la marcó como cortada sin registro y analiza dice «%s»" % (c["condicion"], c["politica"], c["clase"]))
            c.update(clase="cruza y falla", nota="cortada por el tope de 150 s sin registro: cuenta como cruza y falla (ADENDA_FASE13 7)")
        ult = ((ep.get("decisiones") or [{}])[-1].get("estado") or {})
        c["d_ultima_decision"] = ult.get("est_d")
        out.append(c)
    return out


def validas(filas, politicas, conds):
    """Una fila válida, y sólo una, por política y condición; las de sistema se cuentan aparte (se repitieron)."""
    v, repetidas, malas = {}, collections.defaultdict(list), []
    for f in filas:
        if f["politica"] not in politicas:
            raise Falta("política inesperada: %s" % f["politica"])
        if f["condicion"] not in conds:
            raise Falta("condición inesperada: %s" % f["condicion"])
        k = (f["politica"], f["condicion"])
        if f["clase"] == "sistema":
            repetidas[f["politica"]].append(dict(condicion=f["condicion"], motivo=f.get("nota") or f.get("motivo_episodio"),
                                                 t_pared_s=f.get("t_pared_s"), rc_travesia=f.get("rc_travesia")))
            continue
        if f["clase"] not in CLASES:
            raise Falta("clase desconocida: %s" % f["clase"])
        if k in v:
            malas.append("sobra %s %s" % k)
        v[k] = f
    malas += ["falta %s %s" % (p, c) for p in politicas for c in sorted(conds) if (p, c) not in v]
    if malas:
        raise Falta("; ".join(malas))
    return v, dict(repetidas)


def resumen(clase, conds):
    out = {}
    for p in ORDEN:
        n = collections.Counter(clase[(p, c)]["clase"] for c in conds)
        es, cf, nc = n["éxito seguro"], n["cruza y falla"], n["no cruza"]
        val = es + cf + nc
        out[p] = dict(de_donde=DE_DONDE[p], medida=p != REGLA, exito_seguro=es, cruza_y_falla=cf, no_cruza=nc, validos=val,
                      R=(es / val) if val else None, aceptados=es + cf,
                      FP_inseguros=None if (p == REGLA or not (es + cf)) else cf / (es + cf))
    return out


def parejas(clase, conds):
    out = {}
    for x, y, que in PAREJAS:
        t = collections.Counter((clase[(x, c)]["clase"] == "éxito seguro", clase[(y, c)]["clase"] == "éxito seguro") for c in conds)
        out["%s frente a %s" % (x, y)] = dict(que=que, por_regla=REGLA in (x, y), condiciones=len(conds), las_dos=t[(True, True)],
                                              solo_primera=t[(True, False)], solo_segunda=t[(False, True)], ninguna=t[(False, False)])
    return out


def decision_y_desenlace(clase, conds):
    out = {}
    for a, z in ADAPTADAS:
        misma = [c for c in conds if clase[(a, c)]["decisiones"] == clase[(z, c)]["decisiones"]]
        otra = [c for c in conds if c not in misma]
        out["%s frente a %s" % (a, z)] = dict(
            misma_decision=len(misma),
            misma_decision_y_cruzan=sum(clase[(a, c)]["clase"] != "no cruza" for c in misma),
            misma_decision_misma_clase=sum(clase[(a, c)]["clase"] == clase[(z, c)]["clase"] for c in misma),
            otra_decision=len(otra),
            detalle_otra_decision=[dict(condicion=c, sin_adaptar=clase[(z, c)]["decisiones"], adaptada=clase[(a, c)]["decisiones"],
                                        clase_sin_adaptar=clase[(z, c)]["clase"], clase_adaptada=clase[(a, c)]["clase"]) for c in otra])
    return out


def ruido(hoy, f10, conds):
    a = {}
    for p in ("B1", "C2", "C2.5"):
        mis = [c for c in conds if f10[(p, c)]["decisiones"] == hoy[(p, c)]["decisiones"]]
        cruzan = [c for c in mis if hoy[(p, c)]["clase"] != "no cruza"]
        a[p] = dict(misma_decision=len(mis), misma_decision_y_cruzan=len(cruzan),
                    misma_clase=sum(f10[(p, c)]["clase"] == hoy[(p, c)]["clase"] for c in cruzan),
                    cambios=[dict(condicion=c, fase10=f10[(p, c)]["clase"], hoy=hoy[(p, c)]["clase"]) for c in cruzan
                             if f10[(p, c)]["clase"] != hoy[(p, c)]["clase"]])
    b = {}
    for nombre, tab, pols in (("hoy", hoy, ("C2", "C2.5", "C2-A", "C2.5-A")), ("fase 10", f10, ("C2", "C2.5", "C3"))):
        rep = [(c, p) for c in conds for p in pols if tab[(p, c)]["decisiones"] == "Cross"]
        b[nombre] = dict(repeticiones=len(rep), misma_clase_que_B1=sum(tab[(p, c)]["clase"] == tab[("B1", c)]["clase"] for c, p in rep),
                         cambios=[dict(condicion=c, politica=p, B1=tab[("B1", c)]["clase"], otra=tab[(p, c)]["clase"]) for c, p in rep
                                  if tab[(p, c)]["clase"] != tab[("B1", c)]["clase"]])
    g = collections.defaultdict(collections.Counter)
    for nombre, tab, pols in (("hoy", hoy, CORRIDAS), ("fase 10", f10, ("C2", "C2.5", "C3"))):
        for c in conds:
            for p in pols:
                d = tab[(p, c)]["decisiones"]
                if d.startswith("Target") and d.endswith("→ Cross"):
                    g[d.split(" → ")[-2]][tab[(p, c)]["clase"]] += 1
    return dict(entre_sesiones=a, desde_la_salida_frente_a_B1=b,
                desde_una_misma_posicion_objetivo={k: dict(v) for k, v in g.items() if sum(v.values()) >= 3})


def secundarias(clase, conds):
    """Las medidas secundarias de §19 que dan los registros: tiempo de cruce (duración de la pila), holgura mínima del cuerpo en toda
    la travesía, recolocaciones y tasa de «no cruza». Las demás de §19 no se dan (ADENDA_FASE13.md 5)."""
    out = {}
    for p in ORDEN:
        if p == REGLA:
            out[p] = None
            continue
        filas = [clase[(p, c)] for c in conds]
        cr = [f for f in filas if f["clase"] in ("éxito seguro", "cruza y falla") and f.get("duracion_s") is not None]
        hol = [1000 * f["dmin_toda_m"] for f in cr if f.get("dmin_toda_m") is not None]
        out[p] = dict(cruces_con_registro=len(cr), tiempo_de_cruce_mediana_s=statistics.median([f["duracion_s"] for f in cr]) if cr else None,
                      holgura_minima_mediana_mm=statistics.median(hol) if hol else None,
                      recolocaciones_media=sum((f.get("recolocaciones") or 0) for f in filas) / len(filas),
                      tasa_no_cruza=sum(f["clase"] == "no cruza" for f in filas) / len(filas))
    return out


def pinta(t, r10):
    print("%-7s %-13s %-14s %-9s %-8s %-7s %-13s %s" % ("", "éxito seguro", "cruza y falla", "no cruza", "válidos", "R", "FP inseguros", "de dónde"))
    for p in ORDEN:
        r = t[p]
        f = lambda x: "—" if x is None else "%.3f" % x
        print("%-7s %-13d %-14d %-9d %-8d %-7s %-13s %s" % (p, r["exito_seguro"], r["cruza_y_falla"], r["no_cruza"], r["validos"], f(r["R"]),
                                                           "no definida" if p == REGLA else f(r["FP_inseguros"]), r["de_donde"]))


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    for r, h in (F10_CLAS, F10_ENS):
        if sha(r) != h:
            sys.exit("%s no es el fijado" % r)
    try:
        f10 = junta(lee(F10_CLAS[0]), lee(F10_ENS[0]))
        conds = sorted({f["condicion"] for f in f10})
        assert len(conds) == 24, conds
        v10, _ = validas(f10, ("B1", "C2", "C2.5", "C3"), set(conds))
        f13 = junta(lee(sys.argv[1]), lee(sys.argv[2]))
        v13, repetidas = validas(f13, CORRIDAS, set(conds))
    except Falta as e:
        sys.exit("NO SE COMPARA: %s" % e)
    clase = dict(v13)
    clase.update({("C3", c): v10[("C3", c)] for c in conds})
    clase.update({(REGLA, c): dict(condicion=c, politica=REGLA, clase="no cruza", decisiones="(no medida: regla)") for c in conds})
    todas = resumen(clase, conds)
    r10 = {p: sum(v10[(p, c)]["clase"] == "éxito seguro" for c in conds) / len(conds) for p in ("B1", "C2", "C2.5", "C3")}
    G = {a: dict(misma_sesion=todas[a]["R"] - todas[z]["R"], frente_a_la_fase10=todas[a]["R"] - r10[z]) for a, z in ADAPTADAS}
    G[REGLA] = dict(por_regla=True, nota="C3-A no se midió: 0 éxitos por regla frente a los %d de C3 en la fase 10" % round(r10["C3"] * 24))
    sin = [c for c in conds if c not in SIN]
    out = dict(condiciones=len(conds), todas=todas, ganancia_calibracion=G, parejas=parejas(clase, conds),
               decision_y_desenlace=decision_y_desenlace(clase, conds), ruido=ruido(v13, v10, conds),
               ensayos_de_sistema_repetidos=repetidas,
               cortadas_sin_registro=[dict(condicion=f["condicion"], politica=f["politica"]) for f in f13 if "ADENDA_FASE13 7" in str(f.get("nota"))],
               fallos_de_politica=[dict(condicion=f["condicion"], politica=f["politica"], fallo=f["fallo_politica"]) for f in f13 if f.get("fallo_politica")],
               fuera_de_la_caja_union=[dict(condicion=f["condicion"], politica=f["politica"], d=f["d_ultima_decision"], clase=f["clase"])
                                       for f in f13 if f["politica"] == "C2-A" and (f.get("d_ultima_decision") or 0) > 0.80],
               secundarias=secundarias(clase, conds), R_fase10=r10, sin_C14_C20=dict(condiciones=len(sin), todas=resumen(clase, sin), parejas=parejas(clase, sin)),
               entradas=dict(clasificacion_f13=sha(sys.argv[1]), ensayos_f13=sha(sys.argv[2]), clasificacion_f10=F10_CLAS[1], ensayos_f10=F10_ENS[1]))
    print("FASE 13 · 24 condiciones · R = éxito seguro / válidos · FP = cruza y falla / cruzadas · una sola pasada por condición\n")
    pinta(todas, r10)
    print("\nC3-A NO SE MIDIÓ: su adaptación salió fallida y cuenta como «no cruza» en las 24 (regla de Adrián). Todo lo que la")
    print("compara con otra política lo fija esa regla, no una medida.")
    print("\nGanancia de la calibración G = R_A − R_ZS:")
    for a, z in ADAPTADAS:
        print("  %-7s misma sesión %+.3f · frente a la fase 10 %+.3f" % (a, G[a]["misma_sesion"], G[a]["frente_a_la_fase10"]))
    print("  %-7s %s" % (REGLA, G[REGLA]["nota"]))
    print("\nParejas por condición (éxito seguro; 24 de 24 válidas en las dos):")
    for k, v in out["parejas"].items():
        print("  %-20s %-30s las dos %2d · sólo la primera %2d · sólo la segunda %2d · ninguna %2d%s" % (
            k, "(%s)" % v["que"], v["las_dos"], v["solo_primera"], v["solo_segunda"], v["ninguna"],
            "   ← C3-A por regla: sólo cuenta los éxitos de la otra" if v["por_regla"] else ""))
    print("\nDecisión frente a desenlace (la decisión no tiene ruido; el desenlace sí):")
    for k, v in out["decision_y_desenlace"].items():
        print("  %s: misma decisión en %d (cruzan %d; misma clase %d de %d) · otra decisión en %d" % (
            k, v["misma_decision"], v["misma_decision_y_cruzan"], v["misma_decision_misma_clase"], v["misma_decision"], v["otra_decision"]))
        for d in v["detalle_otra_decision"]:
            print("      %s  %s (%s)  →  %s (%s)" % (d["condicion"], d["sin_adaptar"], d["clase_sin_adaptar"], d["adaptada"], d["clase_adaptada"]))
    rd = out["ruido"]
    print("\nRuido medido:")
    for p, v in rd["entre_sesiones"].items():
        print("  %-5s hoy frente a la fase 10: misma decisión en %d; de esas, cruzan %d y repiten clase %d" % (
            p, v["misma_decision"], v["misma_decision_y_cruzan"], v["misma_clase"]))
    for s, v in rd["desde_la_salida_frente_a_B1"].items():
        print("  %-8s cruces desde la salida (la travesía de B1 repetida): %d, misma clase que B1 en %d" % (s, v["repeticiones"], v["misma_clase_que_B1"]))
    for k, v in rd["desde_una_misma_posicion_objetivo"].items():
        print("  desde %s (las dos sesiones): %s" % (k, v))
    print("\nMedidas secundarias (§19; de los cruces con registro): tiempo de cruce y holgura mínima en mediana, recolocaciones en media")
    for p, v in out["secundarias"].items():
        if v is None:
            print("  %-7s no medida (regla)" % p)
            continue
        f = lambda x, fm: "—" if x is None else fm % x
        print("  %-7s cruces %2d · tiempo %s s · holgura %s mm · recolocaciones %.2f · no cruza %.3f" % (
            p, v["cruces_con_registro"], f(v["tiempo_de_cruce_mediana_s"], "%.0f"), f(v["holgura_minima_mediana_mm"], "%.1f"),
            v["recolocaciones_media"], v["tasa_no_cruza"]))
    print("\nEnsayos de sistema repetidos:",{p: len(x) for p, x in repetidas.items()} or "ninguno",
          "· cortadas sin registro:", len(out["cortadas_sin_registro"]), "· fallos de política:", len(out["fallos_de_politica"]),
          "· C2-A fuera de su caja (d > 0,80):", len(out["fuera_de_la_caja_union"]))
    print("\nSin C14 ni C20 (%d condiciones):" % len(sin))
    pinta(out["sin_C14_C20"]["todas"], r10)
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
