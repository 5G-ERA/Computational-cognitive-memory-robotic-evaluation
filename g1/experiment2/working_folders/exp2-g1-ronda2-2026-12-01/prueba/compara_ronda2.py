#!/usr/bin/env python3
"""Ronda 2, parte C · lo que se da (DISENO_RONDA2.md 11, CORRECCIONES_RONDA2.md M7, PRUEBA_RONDA2.md y ADENDA_PRUEBA_R2.md), escrito
ANTES de correr · 2-dic-2026 · v2, tras la revisión en contra (revision/REVISION_RONDA2_C.md). La v1 es compara_ronda2_v1.py (sha256
1730b409…85a9). Las dos son compara_fase13.py v3 (sha256 66c64fe2…426e) llevado a la prueba nueva:
  · las políticas corridas en la MISMA sesión, sobre las 24 condiciones nuevas: B1, las sin adaptar C2, C2.5 y C3, las adaptadas con
    10 registros C2-A y C2.5-A (fase 12) y las adaptadas con 20, C2-A2 y C2.5-A2 (las que de verdad se corran: --corridas);
  · NO MEDIDAS, «no cruza» por regla: C3-A y C3-A2 (sin acuerdo) y cualquier adaptada que salga FALLIDA (--por-regla);
  · sin la comparación con la fase 10 entre sesiones: las condiciones son otras.
Da, en las 24 condiciones, en las 19 limpias por la euclídea y en las 14 limpias por Chebyshev (CORRECCIONES_RONDA2.md M1c y M7):
  1. por política: éxito seguro / cruza y falla / no cruza, R = éxito seguro / válidos y FP = cruza y falla / cruzadas;
  2. G = R_A − R_ZS en la misma sesión, también en condiciones (no se compara con la G de la fase 13: otras condiciones);
  3. las parejas de §18 (la principal, C3-A2 frente a C2.5-A2, por regla), cada una frente a B1 separada por lo que decidió, y la
     decisión separada del desenlace (objetivo exacto);
y en las 24:
  4. 10 frente a 20 registros (C2-A frente a C2-A2 y C2.5-A frente a C2.5-A2), también sin C18, C23 y C24 (sólo tienen cerca posiciones
     nuevas) y sin C06, C10, C18, C23 y C24 (todas las que tienen una posición nueva a menos de 1 paso, Chebyshev). En C2 entra además una
     tirada nueva de Kimi; C3 no tiene versión de 10 (salió FALLIDA);
  5. el ruido dentro de la sesión: cruces desde la salida frente a B1 (con el ÚNICO B1 de cada condición), el acuerdo entre esos cruces
     sin B1, y cruces desde un mismo objetivo exacto;
  6. la caja, medida: las decisiones fuera del rango de su política (campo dentro_rango del bucle) y, en las cuatro adaptadas, las
     decisiones y los objetivos pedidos con d > 0,80, con la d máxima vista (para que un 0 no salga por construcción);
  7. las secundarias de §19 que dan los registros.
Sin prueba de significación: con el ruido medido, diferencias de 1 a 3 condiciones no se distinguen (DISENO_RONDA2.md 11).
Sale con error, y no compara nada, si:
  · --corridas y --por-regla no son, juntas y sin repetir, las 10 políticas de la ronda 2;
  · las condiciones no son las 24 de condiciones_ronda2.json (su huella, sus id y sus posiciones) o los subconjuntos no tienen 19 y 14;
  · falta o sobra una fila válida, hay filas en seco o de otro conjunto, o una cortada sin registro no cumple la regla;
  · a una decisión de una fila válida le falta dentro_rango o la d de su estado.
La categoría 3 frente a 8 (con 0,184 y con 0,140 m) la da categorias_prueba.py, que lee los registros.

    /usr/bin/python3 -I -B compara_ronda2.py CLASIFICACION.jsonl ENSAYOS.jsonl --corridas B1,C2,... --por-regla C3-A,C3-A2 [--salida X.json]
"""
import argparse
import collections
import hashlib
import json
import statistics
import sys
from pathlib import Path

CONJUNTO = "ronda2"
ORDEN_BASE = ("B1", "C2", "C2.5", "C3", "C2-A", "C2.5-A", "C2-A2", "C2.5-A2", "C3-A", "C3-A2")
ZS = {"C2-A": "C2", "C2.5-A": "C2.5", "C3-A": "C3", "C2-A2": "C2", "C2.5-A2": "C2.5", "C3-A2": "C3"}
COND_RUTA = Path(__file__).resolve().parent / "condiciones_ronda2.json"
COND_SHA = "6dcd9146c77fa48f9a442440e03f1bb78182f719b465bab0021b9af73f3d2dce"
SIN_EUC = ("C01", "C06", "C09", "C10", "C17")                                         # euclídea < 1 paso (M1c)
SIN_CHEB = ("C01", "C03", "C06", "C07", "C09", "C10", "C17", "C18", "C23", "C24")       # Chebyshev < 1 paso
SIN_NUEVAS = ("C18", "C23", "C24")                                                      # sólo tienen cerca posiciones nuevas (M7)
SIN_NUEVAS_TODAS = ("C06", "C10", "C18", "C23", "C24")                                  # alguna posición nueva a < 1 paso (L3)
UNION = ("C2-A", "C2.5-A", "C2-A2", "C2.5-A2")                                          # las adaptadas: su caja es el rango unión
CAJA_D = 0.80
SIN_REGISTRO = "sin registro copiado de la travesía"
NO_SE_PUSO = "no se pudo poner el robot"
TOPE_S = 150.0
CLASES = ("éxito seguro", "cruza y falla", "no cruza")
RUIDO_FRASE = "una pasada por política y condición: con el ruido medido, diferencias de 1 a 3 condiciones no se distinguen"
PAREJAS = (("C3-A2", "C2.5-A2", "principal (§18)"), ("C3-A2", "C2-A2", "secundaria"), ("C2.5-A2", "C2-A2", "secundaria"),
           ("C2-A2", "C2", "adaptada (20) frente a sin adaptar"), ("C2.5-A2", "C2.5", "adaptada (20) frente a sin adaptar"),
           ("C3-A2", "C3", "adaptada (20) frente a sin adaptar"),
           ("C2-A", "C2", "adaptada (10) frente a sin adaptar"), ("C2.5-A", "C2.5", "adaptada (10) frente a sin adaptar"),
           ("C2-A2", "C2-A", "20 frente a 10 registros"), ("C2.5-A2", "C2.5-A", "20 frente a 10 registros"),
           ("C2-A2", "B1", "frente a B1"), ("C2.5-A2", "B1", "frente a B1"), ("C3-A2", "B1", "frente a B1"),
           ("C2", "B1", "frente a B1"), ("C2.5", "B1", "frente a B1"), ("C3", "B1", "frente a B1"))
DECISION = (("C2-A", "C2"), ("C2.5-A", "C2.5"), ("C2-A2", "C2"), ("C2.5-A2", "C2.5"), ("C2-A2", "C2-A"), ("C2.5-A2", "C2.5-A"),
            ("C2.5-A2", "C2-A2"))


class Falta(Exception):
    pass


def lee(ruta):
    return [json.loads(l) for l in open(ruta) if l.strip()]


def sha(ruta):
    return hashlib.sha256(Path(ruta).read_bytes()).hexdigest()


def cadena(decisiones):
    return " → ".join("%s%s" % (d.get("accion"), "" if not d.get("objetivo") else "(%s)" % ", ".join("%.4f" % v for v in d["objetivo"]))
                      for d in decisiones) or "(sin decisiones)"


def junta(clas, ens):
    if len(clas) != len(ens):
        raise Falta("la clasificación tiene %d filas y los ensayos %d" % (len(clas), len(ens)))
    out = []
    for i, (c, e) in enumerate(zip(clas, ens)):
        if (c["condicion"], c["politica"]) != (e["condicion"]["id"], e["politica"]):
            raise Falta("la clasificación y los ensayos no van en el mismo orden (%s %s frente a %s %s)" % (
                c["condicion"], c["politica"], e["condicion"]["id"], e["politica"]))
        if e.get("seco") or e.get("conjunto") != CONJUNTO:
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
                 primera=(dec[0].get("accion") if dec else None), objetivo_cruce=obj,
                 pos=(e["condicion"].get("d"), e["condicion"].get("l"), e["condicion"].get("th")), decisiones_brutas=dec)
        if cr.get("cortada_sin_registro"):
            if c["clase"] != "sistema" or c.get("nota") != SIN_REGISTRO:
                raise Falta("%s %s: el bucle la marcó como cortada sin registro y analiza dice «%s»" % (c["condicion"], c["politica"], c["clase"]))
            if dur is None or dur < TOPE_S or cr.get("fin_mapa") is None or cr.get("rc_travesia") not in (124, 137):
                raise Falta("%s %s: marcada como cortada sin registro sin cumplir la regla" % (c["condicion"], c["politica"]))
            sig = ens[i + 1] if i + 1 < len(ens) else None
            if sig is not None and str((sig.get("episodio") or {}).get("motivo_fin", "")).startswith(NO_SE_PUSO):
                raise Falta("%s %s: cortada sin registro seguida de un ensayo en el que no se pudo poner el robot: se decide a mano" % (
                    c["condicion"], c["politica"]))
            c.update(clase="cruza y falla", cortada_sin_registro=True,
                     nota="cortada por el tope de 150 s sin registro: cuenta como cruza y falla (ADENDA_FASE13 7)")
        if c["clase"] != "sistema":
            for d in dec:                            # la caja se mide con estos dos campos: sin ellos no se compara (M4)
                if "dentro_rango" not in d or (d.get("estado") or {}).get("est_d") is None:
                    raise Falta("%s %s: a una decisión le falta dentro_rango o la d de su estado: la caja no se podría medir" % (
                        c["condicion"], c["politica"]))
        out.append(c)
    return out


def condiciones_fijadas():
    if sha(COND_RUTA) != COND_SHA:
        raise Falta("%s no es el fijado" % COND_RUTA)
    C = json.load(open(COND_RUTA))["condiciones"]
    return {c["id"]: (c["d"], c["l"], c["th"]) for c in C}


def validas(filas, politicas, fijadas):
    v, repetidas, malas = {}, collections.defaultdict(list), []
    for f in filas:
        if f["politica"] not in politicas:
            raise Falta("política inesperada: %s" % f["politica"])
        if f["condicion"] not in fijadas:
            raise Falta("condición que no está en condiciones_ronda2.json: %s" % f["condicion"])
        if tuple(f["pos"]) != tuple(fijadas[f["condicion"]]):
            raise Falta("%s %s: la posición del ensayo %s no es la de condiciones_ronda2.json %s" % (
                f["condicion"], f["politica"], f["pos"], fijadas[f["condicion"]]))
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
    malas += ["falta %s %s" % (p, c) for p in politicas for c in sorted(fijadas) if (p, c) not in v]
    if malas:
        raise Falta("; ".join(malas))
    return v, dict(repetidas)


def resumen(clase, conds, orden, regla):
    out = {}
    for p in orden:
        if p in regla:
            out[p] = dict(medida=False, exito_seguro=0, cruza_y_falla=None, no_cruza=len(conds), validos=None, R=0.0, aceptados=0,
                          FP_inseguros=None, nota="no medida: «no cruza» en las %d por regla" % len(conds))
            continue
        n = collections.Counter(clase[(p, c)]["clase"] for c in conds)
        es, cf, nc = n["éxito seguro"], n["cruza y falla"], n["no cruza"]
        val = es + cf + nc
        out[p] = dict(medida=True, exito_seguro=es, cruza_y_falla=cf, no_cruza=nc, validos=val, R=(es / val) if val else None,
                      aceptados=es + cf, FP_inseguros=(cf / (es + cf)) if (es + cf) else None)
    return out


def ganancia(t, orden, regla, corridas):
    out = {}
    for p in orden:
        if p not in ZS or ZS[p] not in corridas:
            continue
        z = ZS[p]
        if p in regla:
            out[p] = dict(frente_a=z, por_regla=True, G=-t[z]["R"], en_condiciones=-t[z]["exito_seguro"],
                          nota="no medida: por regla G = −R(%s)" % z)
        else:
            out[p] = dict(frente_a=z, por_regla=False, G=t[p]["R"] - t[z]["R"], en_condiciones=t[p]["exito_seguro"] - t[z]["exito_seguro"])
    return out


def ok(clase, p, c):
    return clase[(p, c)]["clase"] == "éxito seguro"


def parejas(clase, conds, orden, regla):
    out = {}
    for x, y, que in PAREJAS:
        if x not in orden or y not in orden:
            continue
        t = collections.Counter((ok(clase, x, c), ok(clase, y, c)) for c in conds)
        out["%s frente a %s" % (x, y)] = dict(que=que, por_regla=bool({x, y} & set(regla)), condiciones=len(conds), las_dos=t[(True, True)],
                                              solo_primera=t[(True, False)], solo_segunda=t[(False, True)], ninguna=t[(False, False)])
    return out


def frente_a_B1(clase, conds, corridas):
    out = {}
    for p in [q for q in corridas if q != "B1"]:
        g = collections.defaultdict(list)
        for c in conds:
            a = clase[(p, c)]["primera"]
            g["Cross en la salida" if a == "Cross" else ("Abort" if a == "Abort" else "Target")].append(c)
        r = {}
        for k in ("Cross en la salida", "Abort", "Target"):
            cs = g.get(k, [])
            t = collections.Counter((ok(clase, p, c), ok(clase, "B1", c)) for c in cs)
            r[k] = dict(condiciones=len(cs), las_dos=t[(True, True)], solo_politica=t[(True, False)], solo_B1=t[(False, True)],
                        ninguna=t[(False, False)], misma_clase=sum(clase[(p, c)]["clase"] == clase[("B1", c)]["clase"] for c in cs),
                        lista=cs)
        out["%s frente a B1" % p] = r
    return out


def decision_y_desenlace(clase, conds, corridas):
    out = {}
    for a, z in DECISION:
        if a not in corridas or z not in corridas:
            continue
        misma = [c for c in conds if clase[(a, c)]["cadena_exacta"] == clase[(z, c)]["cadena_exacta"]]
        cruzan = [c for c in misma if clase[(a, c)]["clase"] != "no cruza"]
        otra = [c for c in conds if c not in misma]
        out["%s frente a %s" % (a, z)] = dict(
            misma_decision=len(misma), misma_decision_y_cruzan=len(cruzan),
            de_las_que_cruzan_misma_clase=sum(clase[(a, c)]["clase"] == clase[(z, c)]["clase"] for c in cruzan),
            otra_decision=len(otra),
            detalle_otra_decision=[dict(condicion=c, primera=clase[(z, c)]["cadena_exacta"], segunda=clase[(a, c)]["cadena_exacta"],
                                        clase_primera=clase[(z, c)]["clase"], clase_segunda=clase[(a, c)]["clase"]) for c in otra])
    return out


def ruido(clase, conds, corridas):
    pols = [p for p in corridas if p != "B1"]
    rep = [(c, p) for c in conds for p in pols if clase[(p, c)]["cadena_exacta"] == "Cross"]
    b = dict(repeticiones=len(rep), condiciones_distintas=len({c for c, _ in rep}),
             misma_clase_que_B1=sum(clase[(p, c)]["clase"] == clase[("B1", c)]["clase"] for c, p in rep),
             nota="cada una se compara con el ÚNICO B1 de su condición: no son repeticiones independientes")
    por_cond = collections.defaultdict(list)                 # L4: el acuerdo entre esos cruces, sin B1
    for c, p in rep:
        por_cond[c].append(clase[(p, c)]["clase"])
    varias = {c: v for c, v in por_cond.items() if len(v) >= 2}
    pares = [(v[i], v[j]) for v in varias.values() for i in range(len(v)) for j in range(i + 1, len(v))]
    sin_b1 = dict(condiciones_con_2_o_mas=len(varias), condiciones_todas_misma_clase=sum(len(set(v)) == 1 for v in varias.values()),
                  parejas=len(pares), parejas_misma_clase=sum(x == y for x, y in pares),
                  detalle={c: dict(collections.Counter(v)) for c, v in sorted(varias.items())})
    g = collections.defaultdict(collections.Counter)
    for c in conds:
        for p in corridas:
            o = clase[(p, c)]["objetivo_cruce"]
            if o is not None:
                g[str(list(o))][clase[(p, c)]["clase"]] += 1
    return dict(desde_la_salida_frente_a_B1=b, desde_la_salida_entre_si_sin_B1=sin_b1,
                desde_un_mismo_objetivo_exacto={k: dict(v) for k, v in g.items() if sum(v.values()) >= 3})


def caja(clase, conds, corridas):
    fuera, ultima, objetivos, dmax, n = [], [], [], {}, collections.Counter()
    for p in corridas:
        for c in conds:
            f = clase[(p, c)]
            dec = f["decisiones_brutas"]
            for d in dec:
                n[p] += 1
                if d["dentro_rango"] is False:
                    fuera.append(dict(condicion=c, politica=p, k=d.get("k"), accion=d.get("accion"), clase=f["clase"]))
            if p in UNION and dec:
                ds = [d["estado"]["est_d"] for d in dec]
                dmax[p] = max(dmax.get(p, float("-inf")), max(ds))
                if ds[-1] > CAJA_D:
                    ultima.append(dict(condicion=c, politica=p, d=round(ds[-1], 4), clase=f["clase"]))
                for d in dec:
                    o = d.get("objetivo")
                    if o and o[0] > CAJA_D:
                        objetivos.append(dict(condicion=c, politica=p, k=d.get("k"), objetivo_d=round(o[0], 4), clase=f["clase"]))
    return dict(decisiones_miradas=dict(n), fuera_del_rango_de_su_politica=fuera,
                adaptadas_ultima_decision_con_d_mayor_que_0_80=ultima, adaptadas_objetivos_con_d_mayor_que_0_80=objetivos,
                adaptadas_d_maxima_de_una_decision={p: round(x, 4) for p, x in dmax.items()})


def secundarias(clase, conds, corridas):
    out = {}
    for p in corridas:
        filas = [clase[(p, c)] for c in conds]
        cr = [f for f in filas if f["clase"] in ("éxito seguro", "cruza y falla") and f.get("duracion_s") is not None]
        okk = [f["duracion_s"] for f in cr if f["clase"] == "éxito seguro"]
        hol = [1000 * f["dmin_toda_m"] for f in cr if f.get("dmin_toda_m") is not None]
        out[p] = dict(cruces_con_registro=len(cr), tiempo_de_cruce_mediana_s=statistics.median([f["duracion_s"] for f in cr]) if cr else None,
                      tiempo_de_cruce_exitos_mediana_s=statistics.median(okk) if okk else None,
                      holgura_minima_mediana_mm=statistics.median(hol) if hol else None,
                      recolocaciones_media=sum((f.get("recolocaciones") or 0) for f in filas) / len(filas),
                      tasa_no_cruza=sum(f["clase"] == "no cruza" for f in filas) / len(filas))
    return out


def pinta(t, orden, regla):
    f = lambda x: "—" if x is None else "%.3f" % x
    print("%-8s %-13s %-14s %-11s %-8s %-7s %s" % ("", "éxito seguro", "cruza y falla", "no cruza", "válidos", "R", "FP inseguros"))
    for p in orden:
        r = t[p]
        if p in regla:
            print("%-8s %-13s %-14s %-11s %-8s %-7s %s   NO MEDIDA (regla)" % (p, "—", "—", "%d (regla)" % r["no_cruza"], "—", "—", "no definida"))
            continue
        print("%-8s %-13d %-14d %-11d %-8d %-7s %s" % (p, r["exito_seguro"], r["cruza_y_falla"], r["no_cruza"], r["validos"], f(r["R"]), f(r["FP_inseguros"])))


def pinta_parejas(pj):
    for k, x in pj.items():
        nota = ""
        if x["por_regla"]:
            nota = "   ← por regla: la no medida cuenta «no cruza» en todas; la pareja sólo cuenta los éxitos de la otra"
        print("  %-22s %-36s las dos %2d · sólo la primera %2d · sólo la segunda %2d · ninguna %2d%s" % (
            k, "(%s)" % x["que"], x["las_dos"], x["solo_primera"], x["solo_segunda"], x["ninguna"], nota))


def pinta_b1(fb):
    for k, x in fb.items():
        s, ab, tg = x["Cross en la salida"], x["Abort"], x["Target"]
        print("  %-16s Cross en la salida %2d (misma clase que B1 %2d) · Abort %2d (B1 éxito seguro en %2d) · Target %2d (las dos %d, sólo la "
              "política %d, sólo B1 %d, ninguna %d)" % (k, s["condiciones"], s["misma_clase"], ab["condiciones"], ab["solo_B1"] + ab["las_dos"],
                                                         tg["condiciones"], tg["las_dos"], tg["solo_politica"], tg["solo_B1"], tg["ninguna"]))


def pinta_decision(dd, detalle):
    for k, x in dd.items():
        print("  %-20s misma decisión en %2d (cruzan %2d, repiten clase %2d) · otra decisión en %2d" % (
            k, x["misma_decision"], x["misma_decision_y_cruzan"], x["de_las_que_cruzan_misma_clase"], x["otra_decision"]))
        if detalle:
            for d in x["detalle_otra_decision"]:
                print("      %s: %s [%s] → %s [%s]" % (d["condicion"], d["primera"], d["clase_primera"], d["segunda"], d["clase_segunda"]))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("clasificacion"); ap.add_argument("ensayos")
    ap.add_argument("--corridas", required=True); ap.add_argument("--por-regla", required=True); ap.add_argument("--salida")
    a = ap.parse_args()
    corridas = tuple(x for x in a.corridas.split(",") if x)
    regla = tuple(x for x in a.por_regla.split(",") if x)
    todas = corridas + regla
    if len(set(todas)) != len(todas) or set(todas) != set(ORDEN_BASE) or "B1" not in corridas:
        sys.exit("NO SE COMPARA: --corridas y --por-regla tienen que ser, juntas y sin repetir, las 10 políticas de la ronda 2 (%s); "
                 "llegan %s y %s" % (", ".join(ORDEN_BASE), list(corridas), list(regla)))
    orden = tuple(p for p in ORDEN_BASE if p in corridas or p in regla)
    try:
        fijadas = condiciones_fijadas()
        if len(fijadas) != 24:
            raise Falta("condiciones_ronda2.json tiene %d condiciones, no 24" % len(fijadas))
        f = junta(lee(a.clasificacion), lee(a.ensayos))
        v, repetidas = validas(f, corridas, fijadas)
        conds = sorted(fijadas)
        conjuntos = {"24": conds, "19 (euclídea)": [c for c in conds if c not in SIN_EUC],
                     "14 (Chebyshev)": [c for c in conds if c not in SIN_CHEB]}
        if [len(x) for x in conjuntos.values()] != [24, 19, 14]:
            raise Falta("los subconjuntos no tienen 24, 19 y 14 condiciones: %s" % [len(x) for x in conjuntos.values()])
    except Falta as e:
        sys.exit("NO SE COMPARA: %s" % e)
    clase = dict(v)
    clase.update({(p, c): dict(condicion=c, politica=p, clase="no cruza", cadena_exacta="(no medida: regla)", primera=None, objetivo_cruce=None,
                               decisiones_brutas=[]) for p in regla for c in conds})
    por_conjunto = {}
    for k, cs in conjuntos.items():
        t = resumen(clase, cs, orden, regla)
        por_conjunto[k] = dict(condiciones=cs, tabla=t, ganancia_calibracion=ganancia(t, orden, regla, corridas),
                               parejas=parejas(clase, cs, orden, regla), frente_a_B1_por_decision=frente_a_B1(clase, cs, corridas),
                               decision_y_desenlace=decision_y_desenlace(clase, cs, corridas))
    sin3 = [c for c in conds if c not in SIN_NUEVAS]
    sin5 = [c for c in conds if c not in SIN_NUEVAS_TODAS]
    diez_veinte = {k: {n: x for n, x in parejas(clase, cs, orden, regla).items() if "20 frente a 10" in x["que"]}
                   for k, cs in (("24", conds), ("21 sin C18, C23 ni C24", sin3), ("19 sin C06, C10, C18, C23 ni C24", sin5))}
    out = dict(conjunto=CONJUNTO, corridas=corridas, por_regla=regla, por_conjunto=por_conjunto, diez_frente_a_veinte=diez_veinte,
               ruido=ruido(clase, conds, corridas), caja=caja(clase, conds, corridas), secundarias=secundarias(clase, conds, corridas),
               ensayos_de_sistema_repetidos=repetidas,
               cortadas_sin_registro=[dict(condicion=x["condicion"], politica=x["politica"], rc=x["rc_travesia"], duracion_s=round(x["dur_cruce_s"], 1))
                                      for x in f if x.get("cortada_sin_registro")],
               fallos_de_politica=[dict(condicion=x["condicion"], politica=x["politica"], fallo=x["fallo_politica"]) for x in f if x.get("fallo_politica")],
               nota_significacion=RUIDO_FRASE,
               entradas=dict(clasificacion=sha(a.clasificacion), ensayos=sha(a.ensayos), condiciones=COND_SHA))
    print("RONDA 2 · prueba nueva · 24 condiciones · %s · R = éxito seguro / válidos\n" % RUIDO_FRASE)
    print("NO MEDIDAS (regla de Adrián: una adaptación fallida cuenta como «no cruza»): %s. Lo que las compara lo fija la regla." % ", ".join(regla))
    print("C3 no tiene versión de 10 registros que se pueda comparar con una de 20: C3-A (fase 12) también salió FALLIDA.\n")
    for k, x in por_conjunto.items():
        print("════ %s condiciones ════" % k)
        pinta(x["tabla"], orden, regla)
        print("\n G = R_A − R_ZS (misma sesión; NO comparable con la G de la fase 13, otras condiciones), y en condiciones:")
        for p, g in x["ganancia_calibracion"].items():
            print("  %-8s frente a %-5s %+.3f (%+d de %d condiciones)%s" % (p, g["frente_a"], g["G"], g["en_condiciones"], len(x["condiciones"]),
                                                                    "   ← por regla: −R(%s), no medida" % g["frente_a"] if g["por_regla"] else ""))
        print("  (%s)" % RUIDO_FRASE)
        print("\n Parejas por condición (éxito seguro):")
        pinta_parejas(x["parejas"])
        print("\n Frente a B1, separado por lo que decidió la política en la salida («Cross» en la salida = la travesía de B1: lo distinto es ruido):")
        pinta_b1(x["frente_a_B1_por_decision"])
        print("\n Decisión frente a desenlace (objetivo exacto)%s:" % (", con el detalle de «otra decisión»" if k == "24" else ""))
        pinta_decision(x["decision_y_desenlace"], k == "24")
        print()
    print("10 frente a 20 registros (en C2 entra además una tirada nueva de 5 respuestas de Kimi; C3 no tiene versión de 10):")
    for k, x in diez_veinte.items():
        for n, y in x.items():
            print("  %-34s %-22s las dos %2d · sólo 20 %2d · sólo 10 %2d · ninguna %2d" % (k, n, y["las_dos"], y["solo_primera"], y["solo_segunda"], y["ninguna"]))
    rd = out["ruido"]
    print("\nRuido dentro de la sesión: cruces desde la salida (la travesía de B1 repetida) %d en %d condiciones, misma clase que B1 en %d "
          "(con el único B1 de cada condición: no son independientes)" % (rd["desde_la_salida_frente_a_B1"]["repeticiones"],
                                                                         rd["desde_la_salida_frente_a_B1"]["condiciones_distintas"],
                                                                         rd["desde_la_salida_frente_a_B1"]["misma_clase_que_B1"]))
    sb = rd["desde_la_salida_entre_si_sin_B1"]
    print("  entre sí, sin B1: %d condiciones con 2 o más cruces desde la salida, todas de la misma clase en %d; parejas %d, de la misma "
          "clase %d" % (sb["condiciones_con_2_o_mas"], sb["condiciones_todas_misma_clase"], sb["parejas"], sb["parejas_misma_clase"]))
    for k, x in rd["desde_un_mismo_objetivo_exacto"].items():
        print("  desde el objetivo %s: %s" % (k, x))
    cj = out["caja"]
    print("\nLa caja (medida en las decisiones: %s):" % cj["decisiones_miradas"])
    print("  decisiones fuera del rango de su política (dentro_rango falso): %d %s" % (
        len(cj["fuera_del_rango_de_su_politica"]), cj["fuera_del_rango_de_su_politica"] or ""))
    print("  adaptadas, última decisión con d > 0,80: %d %s · objetivos pedidos con d > 0,80: %d %s" % (
        len(cj["adaptadas_ultima_decision_con_d_mayor_que_0_80"]), cj["adaptadas_ultima_decision_con_d_mayor_que_0_80"] or "",
        len(cj["adaptadas_objetivos_con_d_mayor_que_0_80"]), cj["adaptadas_objetivos_con_d_mayor_que_0_80"] or ""))
    print("  d máxima de una decisión en las adaptadas: %s" % cj["adaptadas_d_maxima_de_una_decision"])
    print("\nSecundarias (§19; de los cruces con registro): tiempo de cruce (todos / éxitos) y holgura mínima en mediana; recolocaciones")
    for p, x in out["secundarias"].items():
        g = lambda y, fm: "—" if y is None else fm % y
        print("  %-8s cruces %2d · tiempo %s / %s s · holgura %s mm · recolocaciones %.2f · no cruza %.3f" % (
            p, x["cruces_con_registro"], g(x["tiempo_de_cruce_mediana_s"], "%.0f"), g(x["tiempo_de_cruce_exitos_mediana_s"], "%.0f"),
            g(x["holgura_minima_mediana_mm"], "%.1f"), x["recolocaciones_media"], x["tasa_no_cruza"]))
    print("\nEnsayos de sistema repetidos:", {p: len(x) for p, x in repetidas.items()} or "ninguno", "· cortadas sin registro:",
          out["cortadas_sin_registro"] or "ninguna", "· fallos de política:", out["fallos_de_politica"] or "ninguno")
    if a.salida:
        Path(a.salida).write_text(json.dumps(out, indent=1, ensure_ascii=False, default=str) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
