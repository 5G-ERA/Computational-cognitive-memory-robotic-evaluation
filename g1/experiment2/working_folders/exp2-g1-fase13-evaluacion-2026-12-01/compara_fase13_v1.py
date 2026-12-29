#!/usr/bin/env python3
"""Fase 13 · lo que se da (DISENO_FASE13.md, 8), escrito ANTES de correr · 1-dic-2026.

Junta la clasificación de la fase 13 (C2-A y C2.5-A) con la de la fase 10 (B1 y las sin adaptar C2, C2.5 y C3, sobre las mismas 24
condiciones) y C3-A, que salió FALLIDA y cuenta como «no cruza» en las 24 (decisión 3 de Adrián). Da:
  · los recuentos por política (éxito seguro / cruza y falla / no cruza) y R = éxito seguro / 24;
  · la ganancia de la calibración por política, R_A − R_ZS;
  · las parejas por condición (las dos con éxito seguro · sólo la primera · sólo la segunda · ninguna): la principal, C3-A frente a
    C2.5-A; y C3-A frente a C2-A, C2.5-A frente a C2-A, cada adaptada frente a su sin adaptar y cada adaptada frente a B1;
  · lo mismo sin C14 ni C20 (sensibilidad declarada en la fase 11).
Sin prueba de significación con 24 condiciones.

    /usr/bin/python3 -I -B compara_fase13.py CLASIFICACION_FASE13.jsonl [SALIDA.json]
"""
import collections
import hashlib
import json
import sys
from pathlib import Path

F10 = (Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-fase10-sim-2026-11-30/resultados/formal/clasificacion.jsonl"),
       "b9e215c69b4be23e71f8464cfce7d00b473125cf6ef019db9e9008d4fdc79065")
SIN = ("C14", "C20")
ORDEN = ("B1", "C2", "C2.5", "C3", "C2-A", "C2.5-A", "C3-A")
PAREJAS = (("C3-A", "C2.5-A", "principal (§18)"), ("C3-A", "C2-A", "secundaria"), ("C2.5-A", "C2-A", "secundaria"),
           ("C2-A", "C2", "adaptada frente a sin adaptar"), ("C2.5-A", "C2.5", "adaptada frente a sin adaptar"),
           ("C3-A", "C3", "adaptada frente a sin adaptar"), ("C2-A", "B1", "frente a B1"), ("C2.5-A", "B1", "frente a B1"),
           ("C3-A", "B1", "frente a B1"))


def lee(ruta):
    return [json.loads(l) for l in open(ruta) if l.strip()]


def tabla(filas, conds):
    por = collections.defaultdict(dict)
    for f in filas:
        if f["condicion"] in conds:
            por[f["politica"]][f["condicion"]] = f["clase"]
    return por


def resumen(por, conds):
    out = {}
    for p in ORDEN:
        c = collections.Counter(por[p].get(k) for k in conds)
        out[p] = dict(exito_seguro=c["éxito seguro"], cruza_y_falla=c["cruza y falla"], no_cruza=c["no cruza"],
                      sistema=c["sistema"], sin_dato=c[None], R=round(c["éxito seguro"] / len(conds), 4))
    out["ganancia_calibracion"] = {a: round(out[a]["R"] - out[z]["R"], 4) for a, z in (("C2-A", "C2"), ("C2.5-A", "C2.5"), ("C3-A", "C3"))}
    par = {}
    for x, y, que in PAREJAS:
        t = collections.Counter((por[x].get(k) == "éxito seguro", por[y].get(k) == "éxito seguro") for k in conds)
        par["%s frente a %s" % (x, y)] = dict(que=que, las_dos=t[(True, True)], solo_primera=t[(True, False)],
                                              solo_segunda=t[(False, True)], ninguna=t[(False, False)])
    out["parejas"] = par
    return out


def main():
    f13 = lee(sys.argv[1])
    if hashlib.sha256(F10[0].read_bytes()).hexdigest() != F10[1]:
        sys.exit("la clasificación de la fase 10 no es la fijada")
    f10 = lee(F10[0])
    conds = sorted({f["condicion"] for f in f10})
    assert len(conds) == 24, conds
    assert sorted({f["condicion"] for f in f13}) == conds, "la fase 13 no tiene las mismas 24 condiciones"
    assert all(f["politica"] in ("C2-A", "C2.5-A") for f in f13)
    filas = [f for f in f10 if f["politica"] in ("B1", "C2", "C2.5", "C3")] + f13 + \
        [dict(condicion=k, politica="C3-A", clase="no cruza", nota="adaptación FALLIDA en la fase 12: cuenta como no cruza") for k in conds]
    todas = resumen(tabla(filas, set(conds)), conds)
    sin = [k for k in conds if k not in SIN]
    sens = resumen(tabla(filas, set(sin)), sin)
    out = dict(condiciones=len(conds), todas=todas, sin_C14_C20=sens, fuente_fase10_sha256=F10[1],
               fase13_sha256=hashlib.sha256(Path(sys.argv[1]).read_bytes()).hexdigest())
    print("%-7s %-13s %-14s %-9s %-7s %s" % ("", "éxito seguro", "cruza y falla", "no cruza", "sistema", "R"))
    for p in ORDEN:
        r = todas[p]
        print("%-7s %-13d %-14d %-9d %-7d %.3f" % (p, r["exito_seguro"], r["cruza_y_falla"], r["no_cruza"], r["sistema"], r["R"]))
    print("ganancia de la calibración (R_A − R_ZS):", todas["ganancia_calibracion"])
    for k, v in todas["parejas"].items():
        print("%-20s (%s): las dos %d · sólo la primera %d · sólo la segunda %d · ninguna %d" % (k, v["que"], v["las_dos"], v["solo_primera"],
                                                                                            v["solo_segunda"], v["ninguna"]))
    print("sin C14 ni C20:", {p: sens[p]["exito_seguro"] for p in ORDEN}, "de", len(sin))
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
