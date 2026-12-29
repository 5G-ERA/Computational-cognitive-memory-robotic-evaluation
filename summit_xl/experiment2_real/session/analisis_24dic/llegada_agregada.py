#!/usr/bin/python3
"""Llegada a la parada, SÓLO AGREGADOS: de cada FICHA_Tnn.json lee real_menos_pedida (una diferencia) y el rótulo de
la fuente; NO imprime ninguna pose ni ningún valor por travesía de las que llevan posición pedida por un modelo."""
import json, sys, os, glob, statistics as st
W = sys.argv[1]
GRUPOS = {
    "primera parada del guion (bancos sin modelo y primeras paradas)": ["T43", "T46", "T52", "T54", "T55", "T59", "T61", "T63", "T66"],
    "recolocaciones que salieron de A el 23-dic": ["T56", "T64", "T65", "T67", "T68"],
    "recolocaciones que NO salieron de A (mi error)": ["T60", "T62"],
}
fichas = {}
for lote in sorted(glob.glob(W + "/lote_gpuedge*")):
    for f in glob.glob(lote + "/FICHA_T*.json"):
        fichas[os.path.basename(f)[6:-5]] = f
def res(v):
    return "min %+.2f · mediana %+.2f · max %+.2f" % (min(v), st.median(v), max(v)) if v else "sin dato"
for g, ts in GRUPOS.items():
    ax, la, ru, fu, falta = [], [], [], {}, 0
    for T in ts:
        f = fichas.get(T)
        if not f:
            falta += 1; continue
        d = json.load(open(f, encoding="utf-8"))
        r = d.get("real_menos_pedida") or {}
        if "axial_m" not in r:
            falta += 1; continue
        ax.append(r["axial_m"]); la.append(r.get("lateral_m", 0.0)); ru.append((r.get("rumbo_rad") or 0.0) * 57.2958)
        fte = ((d.get("pre_cruce_pedido") or {}).get("fuente") or "?").split("(")[0].strip()[:40]
        fu[fte] = fu.get(fte, 0) + 1
    print("== %s · n=%d (sin dato %d)" % (g, len(ax), falta))
    print("   a lo largo del eje (m): %s" % res(ax))
    print("   de lado (m):            %s" % res(la))
    print("   rumbo (grados):         %s" % res(ru))
    print("   de dónde sale «pedida»: %s" % ", ".join("%s ×%d" % kv for kv in fu.items()))
