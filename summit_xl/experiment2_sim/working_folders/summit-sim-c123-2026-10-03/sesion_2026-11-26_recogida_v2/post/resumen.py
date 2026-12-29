#!/usr/bin/env python3
"""Recuentos de los abiertos de la recogida v2 (D2-A, D2-B, D3). NUNCA D4: se niega con «reserva»/«sellad» en la ruta
o con un registro de partición D4.
  python3 resumen.py DIR_REGISTROS SALIDA_TOTALES.json SALIDA_POR_EJE.json
Lee DIR_REGISTROS/registros_<P>.rc.jsonl. Imprime y escribe sólo TOTALES por partición (ensayos, excluidos, éxitos,
categorías) y las comprobaciones del láser. Los desgloses por eje (d, lateral, rumbo) van SÓLO a SALIDA_POR_EJE.json
(solo_auditoria/), sin imprimirse.
"""
import collections, json, os, re, sys
VETO = ("reserva", "sellad")
D, OT, OE = sys.argv[1:4]
if any(v in x.lower() for x in (D, OT) for v in VETO):
    sys.exit("no sobre nada sellado")
RX = re.compile(r"RC_d(\d+)_l([+-]\d+)_t([+-]\d+)_r(\d)")
tot = {}; eje = {}
for P in ("D2-A", "D2-B", "D3"):
    R = [json.loads(l) for l in open(os.path.join(D, "registros_%s.rc.jsonl" % P))]
    assert all(r.get("particion") == P for r in R), P
    val = [r for r in R if not r.get("excluido")]
    cat = collections.Counter(str(r.get("failure_category")) for r in val if not r.get("success_label"))
    lv = [r.get("laser_v2") or {} for r in R]
    tot[P] = dict(ensayos=len(R), celdas=len({r.get("celda") for r in R}), excluidos=len(R) - len(val), validos=len(val),
                  exitos=sum(1 for r in val if r.get("success_label") is True),
                  fallos=sum(1 for r in val if r.get("success_label") is not True),
                  choques=sum(1 for r in val if r.get("choque")),
                  categorias_fallo=dict(sorted(cat.items())),
                  exitos_sin_holgura=sum(1 for r in val if r.get("success_label_sin_holgura") is True),
                  sesgo_rango_distinto_de_0=sum(1 for r in R if r.get("sesgo_rango") not in (0, 0.0)),
                  laser_v2_ok=sum(1 for x in lv if x.get("ok") is True),
                  laser_v2_no_ok=sum(1 for x in lv if x.get("ok") is not True),
                  sim2d_sha=sorted({str(x.get("sim2d_sha"))[:16] for x in lv}),
                  maquinas=dict(collections.Counter(r.get("maquina") for r in R)))
    e = {"d": collections.defaultdict(lambda: [0, 0]), "l": collections.defaultdict(lambda: [0, 0]),
         "t": collections.defaultdict(lambda: [0, 0])}
    for r in val:
        m = RX.match(r["trial_id"]); k = dict(d=m.group(1), l=m.group(2), t=m.group(3))
        for a in "dlt":
            e[a][k[a]][0] += 1; e[a][k[a]][1] += bool(r.get("success_label"))
    eje[P] = {a: {k: dict(validos=v[0], exitos=v[1]) for k, v in sorted(e[a].items())} for a in "dlt"}
json.dump(tot, open(OT, "w"), indent=1, ensure_ascii=False)
json.dump(eje, open(OE, "w"), indent=1, ensure_ascii=False)
print(json.dumps(tot, ensure_ascii=False, indent=1))
