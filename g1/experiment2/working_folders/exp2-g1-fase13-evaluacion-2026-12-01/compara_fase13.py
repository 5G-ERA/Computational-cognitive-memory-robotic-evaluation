#!/usr/bin/env python3
"""Fase 13 · lo que se da (ADENDA_FASE13.md 4 y ADENDA_FASE13_2.md), escrito ANTES de correr · 1-dic-2026 · v3, tras la recomprobación.

Las cinco políticas se corren en la MISMA sesión: B1, C2, C2.5, C2-A y C2.5-A, sobre las 24 condiciones formales (decisión de Adrián,
1-dic: «Las cinco juntas»). Además:
  · C3: la de la fase 10 (30-nov), que no se repite;
  · C3-A: NO MEDIDA. Su adaptación salió FALLIDA y cuenta como «no cruza» en las 24 (regla de Adrián, 1-dic 13:25).
Da:
  1. por política: éxito seguro / cruza y falla / no cruza; los ensayos de sistema que se repitieron;
     R = éxito seguro / ensayos válidos (§19); FP = cruza y falla / (éxito seguro + cruza y falla), la tasa de falsos positivos
     inseguros de §19 (casos aceptados, es decir cruzados, que no acaban en éxito seguro);
  2. la ganancia de la calibración G = R_A − R_ZS con la sin adaptar de la MISMA sesión y, aparte, con la de la fase 10;
  3. las parejas por condición (§18): la principal, C3-A frente a C2.5-A, y las secundarias; las de cada política frente a B1,
     además, SEPARADAS por lo que decidió la política en la salida: «Cross» en la salida es la misma travesía que B1 (lo distinto es
     ruido); «Abort» y «Target» son efecto de la política;
  4. la DECISIÓN separada del DESENLACE: la decisión no tiene ruido (mismo estado, misma decisión); el desenlace de un cruce sí.
     Las decisiones se comparan con el objetivo EXACTO (4 decimales), no con la cadena de analiza (2 decimales);
  5. el RUIDO medido: (a) B1, C2 y C2.5 de hoy frente a las de la fase 10, condición a condición, con las condiciones donde decidieron
     distinto; (b) en cada sesión, los cruces desde la posición de salida (la travesía de B1 repetida; se comparan con el ÚNICO B1 de
     su condición, así que no son repeticiones independientes); (c) los cruces desde un mismo objetivo exacto;
  6. las medidas secundarias de §19 que dan los registros (el tiempo de cruce, también sólo de los éxitos seguros);
  7. lo mismo sin C14 ni C20 (la sensibilidad declarada en la fase 11).
Sin prueba de significación con 24 condiciones.

NO COMPARA (sale con error) si: falta o sobra una fila válida; la clasificación y los ensayos no van en el mismo orden; hay filas de
una prueba en seco o de otro conjunto; o una travesía marcada como cortada sin registro no cumple la regla (ADENDA_FASE13_2.md 1: duró
150 s o más desde la decisión, el simulador contestó al cerrarla y el ensayo siguiente no falló al poner el robot).

Regla de las cortadas (ADENDA_FASE13.md 7 y ADENDA_FASE13_2.md 1): el bucle marca cruce.cortada_sin_registro y no la repite; analiza
la da como «sistema» por no tener registro, y aquí cuenta como «cruza y falla», listada con su código y su duración.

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
CONJUNTO = "fase13v2"
CORRIDAS = ("B1", "C2", "C2.5", "C2-A", "C2.5-A")
ORDEN = ("B1", "C2", "C2.5", "C3", "C2-A", "C2.5-A", "C3-A")
REGLA = "C3-A"
DE_DONDE = dict({p: "hoy, misma sesión" for p in CORRIDAS}, **{"C3": "fase 10 (30-nov), no se repite",
                                                                "C3-A": "NO MEDIDA: adaptación fallida, «no cruza» por regla"})
SIN = ("C14", "C20")
SIN_REGISTRO = "sin registro copiado de la travesía"
NO_SE_PUSO = "no se pudo poner el robot"
TOPE_S = 150.0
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


def cadena(decisiones):
    """Las decisiones con el objetivo EXACTO (4 decimales): «Target(0.7500, 0.0000, 0.0000) → Cross»."""
    return " → ".join("%s%s" % (d.get("accion"), "" if not d.get("objetivo") else "(%s)" % ", ".join("%.4f" % v for v in d["objetivo"]))
                      for d in decisiones) or "(sin decisiones)"


def junta(clas, ens, conjunto=None):
    """Une cada fila de la clasificación con su ensayo (analiza escribe una fila por ensayo, en el mismo orden) y aplica la regla de
    las cortadas. Con `conjunto`, exige que todas las filas sean de ese conjunto y no de una prueba en seco."""
    if len(clas) != len(ens):
        raise Falta("la clasificación tiene %d filas y los ensayos %d" % (len(clas), len(ens)))
    out = []
    for i, (c, e) in enumerate(zip(clas, ens)):
        if (c["condicion"], c["politica"]) != (e["condicion"]["id"], e["politica"]):
            raise Falta("la clasificación y los ensayos no van en el mismo orden (%s %s frente a %s %s)" % (
                c["condicion"], c["politica"], e["condicion"]["id"], e["politica"]))
        if conjunto is not None and (e.get("seco") or e.get("conjunto") != conjunto):
            raise Falta("%s %s: fila de una prueba en seco o de otro conjunto (seco=%s, conjunto=%s)" % (
                c["condicion"], c["politica"], e.get("seco"), e.get("conjunto")))
        ep = e.get("episodio") or {}
        cr = ep.get("cruce") or {}
        dec = ep.get("decisiones") or []
        dur = None if cr.get("t_fin_pared") is None or cr.get("t_decision") is None else cr["t_fin_pared"] - cr["t_decision"]
        obj = None
        if dec and dec[-1].get("accion") == "Cross":
            t = [d for d in dec if d.get("objetivo")]
            obj = tuple(round(v, 4) for v in t[-1]["objetivo"]) if t else None
        c = dict(c, t_pared_s=e.get("t_pared_s"), motivo_episodio=ep.get("motivo_fin"), fallo_politica=ep.get("fallo_politica"),
                 rc_travesia=cr.get("rc_travesia"), dur_cruce_s=dur, cadena_exacta=cadena(dec),
                 primera=(dec[0].get("accion") if dec else None), objetivo_cruce=obj, _i=i)
        if cr.get("cortada_sin_registro"):
            if c["clase"] != "sistema" or c.get("nota") != SIN_REGISTRO:
                raise Falta("%s %s: el bucle la marcó como cortada sin registro y analiza dice «%s»" % (c["condicion"], c["politica"], c["clase"]))
            if dur is None or dur < TOPE_S or cr.get("fin_mapa") is None or cr.get("rc_travesia") not in (124, 137):
                raise Falta("%s %s: marcada como cortada sin registro sin cumplir la regla (duró %s s, código %s, simulador al cerrar %s)" % (
                    c["condicion"], c["politica"], None if dur is None else round(dur, 1), cr.get("rc_travesia"), cr.get("fin_mapa") is not None))
            sig = ens[i + 1] if i + 1 < len(ens) else None
            if sig is not None and str((sig.get("episodio") or {}).get("motivo_fin", "")).startswith(NO_SE_PUSO):
                raise Falta("%s %s: cortada sin registro seguida de un ensayo en el que no se pudo poner el robot: puede ser el simulador; "
                            "se decide a mano antes de comparar (ADENDA_FASE13_2.md 1)" % (c["condicion"], c["politica"]))
            c.update(clase="cruza y falla", cortada_sin_registro=True,
                     nota="cortada por el tope de 150 s sin registro: cuenta como cruza y falla (ADENDA_FASE13 7)")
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
                                                 t_pared_s=f.get("t_pared_s"), rc_travesia=f.get("rc_travesia"), dur_cruce_s=f.get("dur_cruce_s")))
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
        if p == REGLA:
            out[p] = dict(de_donde=DE_DONDE[p], medida=False, exito_seguro=0, cruza_y_falla=None, no_cruza=len(conds), validos=None,
                          R=0.0, aceptados=0, FP_inseguros=None, nota="no medida: «no cruza» en las %d por regla" % len(conds))
            continue
        n = collections.Counter(clase[(p, c)]["clase"] for c in conds)
        es, cf, nc = n["éxito seguro"], n["cruza y falla"], n["no cruza"]
        val = es + cf + nc
        out[p] = dict(de_donde=DE_DONDE[p], medida=True, exito_seguro=es, cruza_y_falla=cf, no_cruza=nc, validos=val,
                      R=(es / val) if val else None, aceptados=es + cf, FP_inseguros=(cf / (es + cf)) if (es + cf) else None)
    return out


def es_ok(clase, p, c):
    return clase[(p, c)]["clase"] == "éxito seguro"


def parejas(clase, conds):
    out = {}
    for x, y, que in PAREJAS:
        t = collections.Counter((es_ok(clase, x, c), es_ok(clase, y, c)) for c in conds)
        out["%s frente a %s" % (x, y)] = dict(que=que, por_regla=REGLA in (x, y), condiciones=len(conds), las_dos=t[(True, True)],
                                              solo_primera=t[(True, False)], solo_segunda=t[(False, True)], ninguna=t[(False, False)])
    return out


def frente_a_B1_por_decision(clase, conds):
    """MB: cada política medida frente a B1, separando por lo que decidió en la salida."""
    out = {}
    for p in ("C2-A", "C2.5-A", "C2", "C2.5"):
        g = collections.defaultdict(list)
        for c in conds:
            a = clase[(p, c)]["primera"]
            g["Cross en la salida" if a == "Cross" else ("Abort" if a == "Abort" else "Target")].append(c)
        r = {}
        for k in ("Cross en la salida", "Abort", "Target"):
            cs = g.get(k, [])
            t = collections.Counter((es_ok(clase, p, c), es_ok(clase, "B1", c)) for c in cs)
            r[k] = dict(condiciones=len(cs), las_dos=t[(True, True)], solo_politica=t[(True, False)], solo_B1=t[(False, True)],
                        ninguna=t[(False, False)], misma_clase=sum(clase[(p, c)]["clase"] == clase[("B1", c)]["clase"] for c in cs),
                        lista=cs)
        out["%s frente a B1" % p] = r
    return out


def decision_y_desenlace(clase, conds):
    out = {}
    for a, z in ADAPTADAS:
        misma = [c for c in conds if clase[(a, c)]["cadena_exacta"] == clase[(z, c)]["cadena_exacta"]]
        cruzan = [c for c in misma if clase[(a, c)]["clase"] != "no cruza"]
        otra = [c for c in conds if c not in misma]
        out["%s frente a %s" % (a, z)] = dict(
            misma_decision=len(misma), misma_decision_y_cruzan=len(cruzan),
            de_las_que_cruzan_misma_clase=sum(clase[(a, c)]["clase"] == clase[(z, c)]["clase"] for c in cruzan),
            otra_decision=len(otra),
            detalle_otra_decision=[dict(condicion=c, sin_adaptar=clase[(z, c)]["cadena_exacta"], adaptada=clase[(a, c)]["cadena_exacta"],
                                        clase_sin_adaptar=clase[(z, c)]["clase"], clase_adaptada=clase[(a, c)]["clase"]) for c in otra])
    return out


def ruido(hoy, f10, conds):
    a = {}
    for p in ("B1", "C2", "C2.5"):
        mis = [c for c in conds if f10[(p, c)]["cadena_exacta"] == hoy[(p, c)]["cadena_exacta"]]
        cruzan = [c for c in mis if hoy[(p, c)]["clase"] != "no cruza"]
        a[p] = dict(misma_decision=len(mis), misma_decision_y_cruzan=len(cruzan),
                    de_las_que_cruzan_misma_clase=sum(f10[(p, c)]["clase"] == hoy[(p, c)]["clase"] for c in cruzan),
                    cambios_de_clase=[dict(condicion=c, fase10=f10[(p, c)]["clase"], hoy=hoy[(p, c)]["clase"]) for c in cruzan
                                      if f10[(p, c)]["clase"] != hoy[(p, c)]["clase"]],
                    otra_decision=[dict(condicion=c, fase10=f10[(p, c)]["cadena_exacta"], hoy=hoy[(p, c)]["cadena_exacta"]) for c in conds
                                   if c not in mis])
    b = {}
    for nombre, tab, pols in (("hoy", hoy, ("C2", "C2.5", "C2-A", "C2.5-A")), ("fase 10", f10, ("C2", "C2.5", "C3"))):
        rep = [(c, p) for c in conds for p in pols if tab[(p, c)]["cadena_exacta"] == "Cross"]
        b[nombre] = dict(repeticiones=len(rep), condiciones_distintas=len({c for c, _ in rep}),
                         misma_clase_que_B1=sum(tab[(p, c)]["clase"] == tab[("B1", c)]["clase"] for c, p in rep),
                         nota="cada una se compara con el ÚNICO B1 de su condición: no son repeticiones independientes",
                         cambios=[dict(condicion=c, politica=p, B1=tab[("B1", c)]["clase"], otra=tab[(p, c)]["clase"]) for c, p in rep
                                  if tab[(p, c)]["clase"] != tab[("B1", c)]["clase"]])
    g = collections.defaultdict(collections.Counter)
    for tab, pols in ((hoy, CORRIDAS), (f10, ("C2", "C2.5", "C3"))):
        for c in conds:
            for p in pols:
                o = tab[(p, c)]["objetivo_cruce"]
                if o is not None:
                    g[str(list(o))][tab[(p, c)]["clase"]] += 1
    return dict(entre_sesiones=a, desde_la_salida_frente_a_B1=b,
                desde_un_mismo_objetivo_exacto={k: dict(v) for k, v in g.items() if sum(v.values()) >= 3})


def secundarias(clase, conds):
    """Las medidas secundarias de §19 que dan los registros. Las demás de §19 no se dan (ADENDA_FASE13.md 4.6)."""
    out = {}
    for p in ORDEN:
        if p == REGLA:
            out[p] = None
            continue
        filas = [clase[(p, c)] for c in conds]
        cr = [f for f in filas if f["clase"] in ("éxito seguro", "cruza y falla") and f.get("duracion_s") is not None]
        ok = [f["duracion_s"] for f in cr if f["clase"] == "éxito seguro"]
        hol = [1000 * f["dmin_toda_m"] for f in cr if f.get("dmin_toda_m") is not None]
        out[p] = dict(cruces_con_registro=len(cr),
                      tiempo_de_cruce_mediana_s=statistics.median([f["duracion_s"] for f in cr]) if cr else None,
                      tiempo_de_cruce_exitos_mediana_s=statistics.median(ok) if ok else None,
                      holgura_minima_mediana_mm=statistics.median(hol) if hol else None,
                      recolocaciones_media=sum((f.get("recolocaciones") or 0) for f in filas) / len(filas),
                      tasa_no_cruza=sum(f["clase"] == "no cruza" for f in filas) / len(filas))
    return out


def pinta(t):
    print("%-7s %-13s %-14s %-9s %-8s %-7s %-13s %s" % ("", "éxito seguro", "cruza y falla", "no cruza", "válidos", "R", "FP inseguros", "de dónde"))
    f = lambda x: "—" if x is None else "%.3f" % x
    for p in ORDEN:
        r = t[p]
        if p == REGLA:
            print("%-7s %-13s %-14s %-9s %-8s %-7s %-13s %s" % (p, "—", "—", "%d (regla)" % r["no_cruza"], "—", "—", "no definida", r["de_donde"]))
            continue
        print("%-7s %-13d %-14d %-9d %-8d %-7s %-13s %s" % (p, r["exito_seguro"], r["cruza_y_falla"], r["no_cruza"], r["validos"], f(r["R"]),
                                                           f(r["FP_inseguros"]), r["de_donde"]))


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
        f13 = junta(lee(sys.argv[1]), lee(sys.argv[2]), conjunto=CONJUNTO)
        v13, repetidas = validas(f13, CORRIDAS, set(conds))
    except Falta as e:
        sys.exit("NO SE COMPARA: %s" % e)
    clase = dict(v13)
    clase.update({("C3", c): v10[("C3", c)] for c in conds})
    todas = resumen(clase, conds)
    r10 = {p: sum(v10[(p, c)]["clase"] == "éxito seguro" for c in conds) / len(conds) for p in ("B1", "C2", "C2.5", "C3")}
    G = {a: dict(misma_sesion=todas[a]["R"] - todas[z]["R"], frente_a_la_fase10=todas[a]["R"] - r10[z]) for a, z in ADAPTADAS}
    G[REGLA] = dict(por_regla=True, nota="C3-A no se midió: 0 éxitos por regla frente a los %d de C3 en la fase 10" % round(r10["C3"] * 24))
    clase.update({(REGLA, c): dict(condicion=c, politica=REGLA, clase="no cruza", cadena_exacta="(no medida: regla)", primera=None)
                  for c in conds})
    sin = [c for c in conds if c not in SIN]
    cortadas = [dict(condicion=f["condicion"], politica=f["politica"], rc=f["rc_travesia"], duracion_s=round(f["dur_cruce_s"], 1))
                for f in f13 if f.get("cortada_sin_registro")]
    out = dict(condiciones=len(conds), todas=todas, ganancia_calibracion=G, parejas=parejas(clase, conds),
               frente_a_B1_por_decision=frente_a_B1_por_decision(clase, conds),
               decision_y_desenlace=decision_y_desenlace(clase, conds), ruido=ruido(v13, v10, conds),
               ensayos_de_sistema_repetidos=repetidas, cortadas_sin_registro=cortadas,
               fallos_de_politica=[dict(condicion=f["condicion"], politica=f["politica"], fallo=f["fallo_politica"]) for f in f13 if f.get("fallo_politica")],
               fuera_de_la_caja_union=[dict(condicion=f["condicion"], politica=f["politica"], d=f["d_ultima_decision"], clase=f["clase"])
                                       for f in f13 if f["politica"] == "C2-A" and (f.get("d_ultima_decision") or 0) > 0.80],
               secundarias=secundarias(clase, conds), R_fase10=r10,
               sin_C14_C20=dict(condiciones=len(sin), todas=resumen(clase, sin), parejas=parejas(clase, sin)),
               entradas=dict(clasificacion_f13=sha(sys.argv[1]), ensayos_f13=sha(sys.argv[2]), clasificacion_f10=F10_CLAS[1], ensayos_f10=F10_ENS[1]))
    print("FASE 13 · 24 condiciones · R = éxito seguro / válidos · FP = cruza y falla / cruzadas · una sola pasada por condición\n")
    pinta(todas)
    print("\nC3-A NO SE MIDIÓ: su adaptación salió fallida y cuenta como «no cruza» en las 24 (regla de Adrián). Todo lo que la")
    print("compara con otra política lo fija esa regla, no una medida.")
    print("\nGanancia de la calibración G = R_A − R_ZS:")
    for a, z in ADAPTADAS:
        print("  %-7s misma sesión %+.3f · frente a la fase 10 %+.3f (contexto)" % (a, G[a]["misma_sesion"], G[a]["frente_a_la_fase10"]))
    print("  %-7s %s" % (REGLA, G[REGLA]["nota"]))
    print("\nParejas por condición (éxito seguro; 24 de 24 válidas en las dos):")
    for k, v in out["parejas"].items():
        print("  %-20s %-30s las dos %2d · sólo la primera %2d · sólo la segunda %2d · ninguna %2d%s" % (
            k, "(%s)" % v["que"], v["las_dos"], v["solo_primera"], v["solo_segunda"], v["ninguna"],
            "   ← C3-A por regla: sólo cuenta los éxitos de la otra" if v["por_regla"] else ""))
    print("\nFrente a B1, separado por lo que decidió la política en la salida («Cross» en la salida = la travesía de B1: lo distinto es ruido):")
    for k, v in out["frente_a_B1_por_decision"].items():
        x, ab, tg = v["Cross en la salida"], v["Abort"], v["Target"]
        print("  %-14s Cross en la salida %2d (misma clase que B1 %2d) · Abort %2d (B1 éxito seguro en %2d) · Target %2d (las dos %d, sólo la "
              "política %d, sólo B1 %d, ninguna %d)" % (k, x["condiciones"], x["misma_clase"], ab["condiciones"], ab["solo_B1"] + ab["las_dos"],
                                                         tg["condiciones"], tg["las_dos"], tg["solo_politica"], tg["solo_B1"], tg["ninguna"]))
    print("\nDecisión frente a desenlace (objetivo exacto; la decisión no tiene ruido, el desenlace sí):")
    for k, v in out["decision_y_desenlace"].items():
        print("  %s: misma decisión en %d (de ellas cruzan %d, y repiten clase %d) · otra decisión en %d" % (
            k, v["misma_decision"], v["misma_decision_y_cruzan"], v["de_las_que_cruzan_misma_clase"], v["otra_decision"]))
        for d in v["detalle_otra_decision"]:
            print("      %s  %s (%s)  →  %s (%s)" % (d["condicion"], d["sin_adaptar"], d["clase_sin_adaptar"], d["adaptada"], d["clase_adaptada"]))
    rd = out["ruido"]
    print("\nRuido medido:")
    for p, v in rd["entre_sesiones"].items():
        print("  %-5s hoy frente a la fase 10: misma decisión en %d (cruzan %d, repiten clase %d) · otra decisión en: %s" % (
            p, v["misma_decision"], v["misma_decision_y_cruzan"], v["de_las_que_cruzan_misma_clase"],
            ", ".join(d["condicion"] for d in v["otra_decision"]) or "ninguna"))
    for s, v in rd["desde_la_salida_frente_a_B1"].items():
        print("  %-8s cruces desde la salida (la travesía de B1 repetida): %d en %d condiciones, misma clase que B1 en %d (con el único B1 de "
              "cada condición: no son independientes)" % (s, v["repeticiones"], v["condiciones_distintas"], v["misma_clase_que_B1"]))
    for k, v in rd["desde_un_mismo_objetivo_exacto"].items():
        print("  desde el objetivo %s (las dos sesiones): %s" % (k, v))
    print("\nMedidas secundarias (§19; de los cruces con registro): tiempo de cruce (todos / sólo éxitos) y holgura mínima en mediana, "
          "recolocaciones en media")
    for p, v in out["secundarias"].items():
        if v is None:
            print("  %-7s no medida (regla)" % p)
            continue
        f = lambda x, fm: "—" if x is None else fm % x
        print("  %-7s cruces %2d · tiempo %s / %s s · holgura %s mm · recolocaciones %.2f · no cruza %.3f" % (
            p, v["cruces_con_registro"], f(v["tiempo_de_cruce_mediana_s"], "%.0f"), f(v["tiempo_de_cruce_exitos_mediana_s"], "%.0f"),
            f(v["holgura_minima_mediana_mm"], "%.1f"), v["recolocaciones_media"], v["tasa_no_cruza"]))
    print("\nEnsayos de sistema repetidos:", {p: len(x) for p, x in repetidas.items()} or "ninguno",
          "· cortadas sin registro:", cortadas or "ninguna", "· fallos de política:", len(out["fallos_de_politica"]),
          "· C2-A fuera de su caja (d > 0,80):", len(out["fuera_de_la_caja_union"]))
    print("\nSin C14 ni C20 (%d condiciones):" % len(sin))
    pinta(out["sin_C14_C20"]["todas"])
    if len(sys.argv) > 3:
        Path(sys.argv[3]).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
