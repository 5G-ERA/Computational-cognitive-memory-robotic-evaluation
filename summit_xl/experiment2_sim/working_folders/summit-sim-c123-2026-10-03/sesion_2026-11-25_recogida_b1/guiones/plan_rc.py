#!/usr/bin/env python3
"""Recogida principal con B1 (fase 2, §7) y su partición (fase 3, §8) · 25-nov-2026.

Todo sale de constantes de este fichero y de dos semillas escritas aquí ANTES de correr nada. Nada se elige a mano
mirando datos: la rejilla es la de §7.1, la partición es un algoritmo sembrado (PLAN_RECOGIDA.md §6) y las molestias
se sortean por ensayo con su semilla (§7.2).

  python3 plan_rc.py recogida --dir rc_guiones      # rejilla, partición, sorteos, máquinas, lotes, colas
  python3 plan_rc.py humo     --dir rc_guiones      # ≤ 10 ensayos de humo (excluidos de todo dataset)

Necesita huella_b1.py (Mundo, de_puerta) para la comprobación de salida libre (holgura exacta ≤ 0 → infactible).
"""
import argparse, hashlib, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from huella_b1 import Mundo, de_puerta

# §7.1 · rejilla tal cual la tabla
D_V = (0.50, 0.65, 0.80, 0.95, 1.10)
L_V = tuple(round(-0.16 + 0.04 * j, 2) for j in range(9))
TH_V = tuple(float(-16 + 4 * k) for k in range(9))
REPS = 4
# semillas (disjuntas de todas las bases usadas en b1_v1…b1_v4: …460000, …470000, …480000, …490000, …495000,
# 2026112500000+k y 2026112505000+k con k ≤ 902)
BASE = 2026112510000          # ensayo = BASE + 4·celda + rep  (celda 0…404, rep 0…3) → hasta …11619
BASE_HUMO = 2026112519000
SEMILLA_PARTICION = 20261125
SEMILLA_ORDEN = 20261126
# §7.2 · rangos
LOC = 0.03; HEAD = 2.0; INTERIOR = 2.0 / 3.0       # sesgos: «vistos» = |·| ≤ 2/3 del rango; «no vistos» = el resto
LAT = (0.0, 0.100); KV = (0.90, 1.10); RANGO = (0.01, 0.03)
B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
B1_VERSION = "DOOR_B1_V4/A1@" + B1_SHA
MAQS = dict(gpuedge=4, a6000=8)       # bancos por máquina
LOTE = 60                             # ensayos por lote y máquina (unidad de la guarda)
G_L = ((-0.16, -0.12, -0.08), (-0.04, 0.0, 0.04), (0.08, 0.12, 0.16))


def celdas():
    out = []
    for i, d in enumerate(D_V):
        for j, l in enumerate(L_V):
            for k, th in enumerate(TH_V):
                out.append(dict(celda=i * 81 + j * 9 + k, d=d, l=l, th=th))
    return out


def interior(ed, el, et):
    return abs(ed) <= INTERIOR * LOC and abs(el) <= INTERIOR * LOC and abs(et) <= INTERIOR * HEAD


def sorteo_rc(semilla, region):
    """Molestias de §7.2 que el banco implementa. region: 'interior' (sesgos vistos) o 'exterior' (no vistos)."""
    g = np.random.default_rng(semilla); n = 0
    while True:
        ed = float(g.uniform(-LOC, LOC)); el = float(g.uniform(-LOC, LOC)); et = float(g.uniform(-HEAD, HEAD)); n += 1
        if interior(ed, el, et) == (region == "interior"):
            break
    lat = float(g.uniform(*LAT)); kv = float(g.uniform(*KV)); kw = float(g.uniform(*KV))
    sr = float(g.choice((-1.0, 1.0))) * float(g.uniform(*RANGO)); sim = int(g.integers(0, 2**31 - 1))
    return dict(semilla=semilla, region_sesgo=region, intentos_sesgo=n, err_d=round(ed, 4), err_l=round(el, 4),
                err_th=round(et, 2), latencia_s=round(lat, 4), k_v=round(kv, 4), k_w=round(kw, 4),
                sesgo_rango=round(sr, 4), retardo_s=0.0, semilla_sim=sim)


def tid(c, rep):
    return "RC_d%03d_l%+04d_t%+03d_r%d" % (round(c["d"] * 100), round(c["l"] * 100), round(c["th"]), rep + 1)


def particion(C, factible):
    """PLAN_RECOGIDA.md §6. Devuelve {celda: (particion, subconjunto)} y la traza del algoritmo."""
    rng = np.random.default_rng(SEMILLA_PARTICION); P = {}; traza = {}
    th_h = TH_V[int(rng.integers(len(TH_V)))]; traza["theta_retenida"] = th_h
    resto = [t for t in TH_V if t != th_h]; pares = [tuple(resto[i:i + 2]) for i in range(0, 8, 2)]
    for c in C:
        if c["th"] == th_h:
            P[c["celda"]] = ("D4", "orientacion_no_vista")
    bloques = []                                                    # vecindarios: d × 3 laterales × 2 rumbos
    for d in D_V:
        bd = []
        for gl in G_L:
            for pr in pares:
                bd.append([c["celda"] for c in C if c["d"] == d and c["l"] in gl and c["th"] in pr])
        orden = rng.permutation(len(bd))
        for pos, b in enumerate(orden):
            part = "D4" if pos < 1 else "D3" if pos < 3 else "D2-B" if pos < 4 else "D2-A"
            sub = "posicion_no_vista" if part == "D4" else "vecindario"
            for ce in bd[b]:
                P[ce] = (part, sub)
            bloques.append(dict(d=d, laterales=list(G_L[b // 4]), rumbos=list(pares[b % 4]), particion=part, celdas=bd[b]))
    # D4 sueltas dentro de bloques de D2-A: una por bloque, alternando sesgo no visto / dentro de distribución
    a_bloques = [b for b in bloques if b["particion"] == "D2-A"]
    tipo = "sesgo_no_visto"; n = {"sesgo_no_visto": 0, "en_distribucion": 0}
    for bi in rng.permutation(len(a_bloques)):
        fac = [ce for ce in a_bloques[bi]["celdas"] if factible[ce]]
        if len(fac) < 2:
            continue
        ce = fac[int(rng.integers(len(fac)))]; P[ce] = ("D4", tipo); n[tipo] += 1
        tipo = "en_distribucion" if tipo == "sesgo_no_visto" else "sesgo_no_visto"
    traza["d4_sueltas"] = n; traza["bloques"] = bloques
    return P, traza


def escribe_lista(D, nom, e):
    with open("%s/listas/%s.jsonl" % (D, nom), "w") as f:
        f.write(json.dumps(e) + "\n")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modo", choices=("recogida", "humo")); ap.add_argument("--dir", required=True)
    a = ap.parse_args(); D = a.dir
    for s in ("listas", "tandas"):
        os.makedirs("%s/%s" % (D, s), exist_ok=True)
    m = Mundo(); C = celdas()
    hs = {c["celda"]: m.holgura(*de_puerta(c["d"], c["l"], c["th"])) for c in C}
    factible = {k: v > 0.0 for k, v in hs.items()}
    if a.modo == "humo":
        # 10 ensayos: bordes de la rejilla, las dos regiones de sesgo y una ruta «sellada» de prueba (a humo/, no a D4)
        H = [(0, 0.50, 0.0, 0.0, "interior", "gpuedge", "abierto"), (1, 1.10, 0.16, -16.0, "interior", "gpuedge", "abierto"),
             (2, 0.80, 0.0, 0.0, "exterior", "gpuedge", "abierto"), (3, 0.65, -0.08, 8.0, "interior", "gpuedge", "prueba_ruta"),
             (4, 0.95, 0.04, 16.0, "exterior", "gpuedge", "abierto"),
             (5, 0.50, 0.0, 0.0, "interior", "a6000", "abierto"), (6, 1.10, -0.16, 16.0, "exterior", "a6000", "abierto"),
             (7, 0.80, 0.0, 0.0, "interior", "a6000", "abierto"), (8, 0.65, 0.08, -8.0, "exterior", "a6000", "prueba_ruta"),
             (9, 0.95, -0.04, -16.0, "interior", "a6000", "abierto")]
        por = {mq: [] for mq in MAQS}
        for n, d, l, th, reg, mq, dest in H:
            h = m.holgura(*de_puerta(d, l, th))
            e = dict(trial_id="HUMO_%02d" % n, fase="humo", config="A1", d=d, l=l, th=th, rep=1, celda=None, particion="humo",
                     subconjunto="humo", maquina=mq, holgura_salida=round(h, 4), B1_version=B1_VERSION, **sorteo_rc(BASE_HUMO + n, reg))
            escribe_lista(D, e["trial_id"], e); por[mq].append("%s A1 %s.jsonl %s" % (e["trial_id"], e["trial_id"], dest))
        for mq, L in por.items():
            open("%s/tandas/HUMO_%s_b1.txt" % (D, mq), "w").write("\n".join(L) + "\n")
        print("humo: %s" % {k: len(v) for k, v in por.items()})
        return
    P, traza = particion(C, factible)
    rng = np.random.default_rng(SEMILLA_ORDEN); E = {mq: [] for mq in MAQS}; filas = []
    for c in C:
        part, sub = P[c["celda"]]
        reg = "exterior" if sub == "sesgo_no_visto" else "interior"
        rep_g = int(rng.integers(REPS))                               # una repetición de cada celda a gpuedge, tres a la A6000
        filas.append(dict(c, particion=part, subconjunto=sub, factible=factible[c["celda"]], holgura_salida=round(hs[c["celda"]], 4),
                          region_sesgo=reg, rep_gpuedge=rep_g + 1))
        if not factible[c["celda"]]:
            continue
        for rep in range(REPS):
            mq = "gpuedge" if rep == rep_g else "a6000"
            e = dict(trial_id=tid(c, rep), fase="RC", config="A1", d=c["d"], l=c["l"], th=c["th"], rep=rep + 1, celda=c["celda"],
                     particion=part, subconjunto=sub, maquina=mq, holgura_salida=round(hs[c["celda"]], 4), B1_version=B1_VERSION,
                     **sorteo_rc(BASE + 4 * c["celda"] + rep, reg))
            E[mq].append(e)
    lotes = {}
    for mq, nb in MAQS.items():
        L = [E[mq][i] for i in rng.permutation(len(E[mq]))]
        for li in range(0, len(L), LOTE):
            lo = L[li:li + LOTE]; n = li // LOTE + 1; lotes["%s_L%02d" % (mq, n)] = len(lo)
            colas = [[] for _ in range(nb)]
            for q, e in enumerate(lo):
                escribe_lista(D, e["trial_id"], e)
                dest = "sellado" if e["particion"] == "D4" else "abierto"
                colas[q % nb].append("%s A1 %s.jsonl %s" % (e["trial_id"], e["trial_id"], dest))
            for b, q in enumerate(colas):
                if q:
                    open("%s/tandas/RC_%s_L%02d_b%d.txt" % (D, mq, n, b + 1), "w").write("\n".join(q) + "\n")
    with open("%s/celdas.jsonl" % D, "w") as f:
        for r in filas:
            f.write(json.dumps(r) + "\n")
    json.dump(dict(traza, lotes=lotes, semillas=dict(BASE=BASE, SEMILLA_PARTICION=SEMILLA_PARTICION, SEMILLA_ORDEN=SEMILLA_ORDEN)),
              open("%s/particion_traza.json" % D, "w"), indent=1)
    # listas de celdas por partición con su sha
    res = {}
    for part in ("D2-A", "D2-B", "D3", "D4"):
        ids = sorted(r["celda"] for r in filas if r["particion"] == part and r["factible"])
        txt = "\n".join(str(i) for i in ids) + "\n"; open("%s/celdas_%s.txt" % (D, part), "w").write(txt)
        res[part] = dict(celdas=len(ids), ensayos=4 * len(ids), sha256=hashlib.sha256(txt.encode()).hexdigest())
    subs = {}
    for r in filas:
        if r["factible"]:
            subs.setdefault("%s/%s" % (r["particion"], r["subconjunto"]), 0); subs["%s/%s" % (r["particion"], r["subconjunto"])] += 1
    print(json.dumps(dict(factibles=sum(factible.values()), infactibles=sum(not v for v in factible.values()),
                          theta_retenida=traza["theta_retenida"], particiones=res, subconjuntos=subs,
                          ensayos_por_maquina={k: len(v) for k, v in E.items()}, lotes=len(lotes)), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
