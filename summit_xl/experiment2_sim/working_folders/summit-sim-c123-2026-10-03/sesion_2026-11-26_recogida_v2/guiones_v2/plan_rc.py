#!/usr/bin/env python3
"""Recogida principal con B1 (fase 2, §7) y su partición (fase 3, §8) · versión FINAL, 25-nov-2026.

Cambios respecto al borrador (plan_rc.py de guiones/, sha 9c9dc472…), por PLAN_RECOGIDA_FINAL.md:
  · partición estratificada por eje (REVISION_PLAN obligatorio 5): vecindarios de 1 longitudinal × 3 laterales × 3 rumbos;
    D3 y D4 «posicion_no_vista» llevan cada una UN bloque de cada combinación grupo lateral × grupo de rumbo, en
    longitudinales distintas; D2-B un bloque por longitudinal que cubre los 3 grupos laterales y los 3 de rumbo, con
    combinaciones distintas; D2-A conserva ≥ 2 bloques de cada combinación
  · sin rumbo del robot retenido entero (obligatorio 6.ii): θ = −4° vuelve a la partición por bloques
  · dos retenidos de molestias separados (obligatorio 6.i): sesgo de localización no visto y error de rumbo no visto;
    sin el subconjunto «en_distribucion» del borrador, que §8 no pide
  · umbral de «no visto» 5/6 del rango de §7.2 (obligatorio 7, opción más cercana al protocolo; desviación D-5)
  · semilla de partición nueva (20261127); las de ensayo y de orden, las mismas
  · modo «humo_par»: humo en paralelo sólo con celdas de D2-A (obligatorio 9)
  · --holguras: toma la holgura de salida de un celdas.jsonl ya calculado con huella_b1.Mundo (para correr sin el mundo)
  · CORRECCIÓN I160 (Renxi, 25-nov): 2 repeticiones por celda en vez de 4; todas las celdas (5 × 9 × 9) y la misma
    partición por celdas. Máquina: en 2/3 de las celdas (sorteo) una repetición en gpuedge y otra en la A6000, en el
    resto las dos en la A6000 (→ 1/3 de los ensayos en gpuedge, en proporción a 4 bancos frente a 8)
  · ya no escribe colas por banco: escribe LOTES (10 ensayos por banco: 40 en gpuedge, 80 en la A6000) que reparte
    bucle_rc.py entre los bancos que haya; humo_par → lotes HUMOP_<máquina>

  · RECOGIDA V2 (26-nov-2026, Renxi I165 «there is no laser error in the summit»): UN cambio, el láser. El sorteo del
    sesgo común de distancia se sigue CONSUMIENDO (mismo orden de sorteo: semilla_sim, latencia, k_v, k_w y el error de
    pose salen idénticos a los del 25-nov) pero el ensayo lleva sesgo_rango = 0.0 y no se aplica. Misma rejilla, mismas
    semillas, misma partición. Cada lista lleva además recogida = «v2_laser_real» (etiqueta, no cambia nada).
  · modo humo_centro (V2, humo previo): 20 ensayos desde el centro exacto (0,80, 0, 0°) = celda 202 (D2-A), semillas
    BASE_HUMO_V2 + n (n 0…19), región de sesgo interior, todos por la ruta de prueba (ruta_prueba/): 7 en gpuedge y 13 en
    la A6000. No entran en ningún dataset.

  python3 plan_rc.py recogida --dir DIR [--holguras CELDAS.jsonl]
  python3 plan_rc.py humo_par --dir DIR [--holguras CELDAS.jsonl]
  python3 plan_rc.py humo_centro --dir DIR [--holguras CELDAS.jsonl]

Nada se elige mirando datos: no existe ningún desenlace de la recogida cuando esto corre.
"""
import argparse, hashlib, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# §7.1 · rejilla tal cual la tabla
D_V = (0.50, 0.65, 0.80, 0.95, 1.10)
L_V = tuple(round(-0.16 + 0.04 * j, 2) for j in range(9))
TH_V = tuple(float(-16 + 4 * k) for k in range(9))
REPS = 2                      # I160 (era 4)
BASE = 2026112510000          # ensayo = BASE + 4·celda + rep, rep 0…1 (I160): subconjunto de las del borrador, ninguna corrida
BASE_HUMO_PAR = 2026112519100  # humo en paralelo (el humo del borrador usó 2026112519000 + n, n ≤ 9)
SEMILLA_PARTICION = 20261127   # nueva (la del borrador era 20261125)
SEMILLA_ORDEN = 20261126       # la misma del borrador: máquina por repetición y orden dentro de la máquina
SEMILLA_HUMO_PAR = 20261128
BASE_HUMO_V2 = 2026112640000  # humo previo de la v2: disjunta de la recogida (…510000–…511617), de los humos (…519000–
                              # …519111), de b1_v3/b1_v4/diagnóstico (…490000, …495000, …500000) y de CRITERIOS_V5 (…620000–
                              # …629919)
N_HUMO_V2 = 20; CELDA_CENTRO = 202                        # d 0,80, l 0, θ 0 (2·81 + 4·9 + 4)
RECOGIDA = "v2_laser_real"
# §7.2 · rangos
LOC = 0.03; HEAD = 2.0; INTERIOR = 5.0 / 6.0       # «visto» = |·| ≤ 5/6 del rango (D-5)
LAT = (0.0, 0.100); KV = (0.90, 1.10); RANGO = (0.01, 0.03)
B1_SHA = "49f9eac43769dde82addae1f85aae1651164ed53351d04120e9366020078c8a8"
B1_VERSION = "DOOR_B1_V4/A1@" + B1_SHA
MAQS = dict(gpuedge=4, a6000=8)       # bancos por máquina (techo; la guarda de ritmo puede bajarlos)
LOTE_POR_BANCO = 10                   # lote = 10 ensayos por banco y máquina (unidad de la guarda)
G_L = ((-0.16, -0.12, -0.08), (-0.04, 0.0, 0.04), (0.08, 0.12, 0.16))
G_T = ((-16.0, -12.0, -8.0), (-4.0, 0.0, 4.0), (8.0, 12.0, 16.0))
MIN_FACT_BLOQUE = 5                   # un bloque con menos celdas factibles sólo puede ir a D2-A
REGION = {"sesgo_loc_no_visto": "loc_exterior", "rumbo_no_visto": "rumbo_exterior"}   # el resto, «interior»


def celdas():
    out = []
    for i, d in enumerate(D_V):
        for j, l in enumerate(L_V):
            for k, th in enumerate(TH_V):
                out.append(dict(celda=i * 81 + j * 9 + k, d=d, l=l, th=th))
    return out


def region_de(ed, el, et):
    pos_in = abs(ed) <= INTERIOR * LOC and abs(el) <= INTERIOR * LOC
    rum_in = abs(et) <= INTERIOR * HEAD
    if pos_in and rum_in:
        return "interior"
    if rum_in:
        return "loc_exterior"
    if pos_in:
        return "rumbo_exterior"
    return "ambos_exterior"            # no lo pide ningún subconjunto: se rechaza siempre


def sorteo_rc(semilla, region):
    """Molestias de §7.2 que el banco implementa, con el sesgo sacado de la región pedida por muestreo por rechazo."""
    g = np.random.default_rng(semilla); n = 0
    while True:
        ed = float(g.uniform(-LOC, LOC)); el = float(g.uniform(-LOC, LOC)); et = float(g.uniform(-HEAD, HEAD)); n += 1
        if region_de(ed, el, et) == region:
            break
    lat = float(g.uniform(*LAT)); kv = float(g.uniform(*KV)); kw = float(g.uniform(*KV))
    g.choice((-1.0, 1.0)); g.uniform(*RANGO)   # V2 (Renxi I165): el robot no tiene sesgo de distancia. Se CONSUME el
    sr = 0.0                                   # sorteo para que semilla_sim no cambie, y no se aplica.
    sim = int(g.integers(0, 2**31 - 1))
    return dict(semilla=semilla, region_sesgo=region, intentos_sesgo=n, err_d=round(ed, 4), err_l=round(el, 4),
                err_th=round(et, 2), latencia_s=round(lat, 4), k_v=round(kv, 4), k_w=round(kw, 4),
                sesgo_rango=sr, retardo_s=0.0, semilla_sim=sim, recogida=RECOGIDA)


def tid(c, rep):
    return "RC_d%03d_l%+04d_t%+03d_r%d" % (round(c["d"] * 100), round(c["l"] * 100), round(c["th"]), rep + 1)


def grupo(v, G):
    return [i for i, g in enumerate(G) if v in g][0]


def particion(C, factible):
    """PLAN_RECOGIDA_FINAL.md §6. Devuelve {celda: (particion, subconjunto)} y la traza."""
    rng = np.random.default_rng(SEMILLA_PARTICION)
    bl = {}                                                         # (i_d, a, b) -> celdas
    for c in C:
        bl.setdefault((D_V.index(c["d"]), grupo(c["l"], G_L), grupo(c["th"], G_T)), []).append(c["celda"])
    nfac = {k: sum(factible[ce] for ce in v) for k, v in bl.items()}
    combos = [(a, b) for a in range(3) for b in range(3)]
    intentos = 0
    while True:
        intentos += 1
        asig = {}
        ok = True
        for (a, b) in combos:                                       # D3 y D4pos: una longitudinal distinta por combinación
            i3, i4 = [int(x) for x in rng.permutation(5)[:2]]
            asig[(i3, a, b)] = "D3"; asig[(i4, a, b)] = "D4"
        for i in range(5):                                          # D2-B: un bloque por longitudinal
            libres = [(a, b) for (a, b) in combos if (i, a, b) not in asig]
            if not libres:
                ok = False; break
            a, b = libres[int(rng.integers(len(libres)))]
            asig[(i, a, b)] = "D2-B"
        for i in range(5):
            for P in ("D3", "D4"):
                ks = [k for k, v in asig.items() if v == P and k[0] == i]
                if not 1 <= len(ks) <= 2 or len({k[1] for k in ks}) < len(ks) or len({k[2] for k in ks}) < len(ks):
                    ok = False
        b2 = [k for k, v in asig.items() if v == "D2-B"]
        if len({k[1] for k in b2}) < 3 or len({k[2] for k in b2}) < 3 or len({k[1:] for k in b2}) < len(b2):
            ok = False                                              # D2-B: los 3 grupos de cada eje, combinaciones distintas
        for (a, b) in combos:                                       # D2-A: ≥ 2 bloques (2 longitudinales) por combinación
            if sum(1 for i in range(5) if (i, a, b) not in asig) < 2:
                ok = False
        if any(nfac[k] < MIN_FACT_BLOQUE for k in asig):
            ok = False
        if ok:
            break
        if intentos > 2_000_000:
            raise SystemExit("partición: sin solución en 2e6 intentos")
    P = {}; bloques = []
    for k in sorted(bl):
        part = asig.get(k, "D2-A"); sub = "posicion_no_vista" if part == "D4" else "vecindario"
        for ce in bl[k]:
            P[ce] = (part, sub)
        bloques.append(dict(d=D_V[k[0]], laterales=list(G_L[k[1]]), rumbos=list(G_T[k[2]]), particion=part,
                            celdas=bl[k], factibles=nfac[k]))
    # D4 sueltas dentro de bloques de D2-A: una por bloque con ≥ 2 factibles, alternando los dos retenidos de molestias
    # (sin subconjunto «en_distribucion»: §8 no lo pide)
    a_bloques = [b for b in bloques if b["particion"] == "D2-A"]
    tipos = ("sesgo_loc_no_visto", "rumbo_no_visto"); n = {t: 0 for t in tipos}; q = 0
    for bi in rng.permutation(len(a_bloques)):
        fac = [ce for ce in a_bloques[int(bi)]["celdas"] if factible[ce]]
        if len(fac) < 2:
            continue
        ce = fac[int(rng.integers(len(fac)))]; t = tipos[q % 2]; P[ce] = ("D4", t); n[t] += 1; q += 1
    traza = dict(intentos_particion=intentos, d4_sueltas=n, bloques=bloques)
    return P, traza


def escribe_lista(D, nom, e):
    with open("%s/listas/%s.jsonl" % (D, nom), "w") as f:
        f.write(json.dumps(e) + "\n")


def holguras(C, ruta):
    if ruta:
        H = {json.loads(l)["celda"]: json.loads(l)["holgura_salida"] for l in open(ruta)}
        return {c["celda"]: float(H[c["celda"]]) for c in C}
    from huella_b1 import Mundo, de_puerta
    m = Mundo()
    return {c["celda"]: m.holgura(*de_puerta(c["d"], c["l"], c["th"])) for c in C}


def sha(txt):
    return hashlib.sha256(txt.encode()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modo", choices=("recogida", "humo_par", "humo_centro")); ap.add_argument("--dir", required=True)
    ap.add_argument("--holguras", default=None)
    a = ap.parse_args(); D = a.dir
    for s in ("listas", "lotes"):
        os.makedirs("%s/%s" % (D, s), exist_ok=True)
    C = celdas(); hs = holguras(C, a.holguras)
    factible = {k: v > 0.0 for k, v in hs.items()}
    P, traza = particion(C, factible)
    if a.modo == "humo_centro":
        c = [x for x in C if x["celda"] == CELDA_CENTRO][0]
        assert (c["d"], c["l"], c["th"]) == (0.80, 0.0, 0.0) and factible[CELDA_CENTRO], c
        assert P[CELDA_CENTRO] == ("D2-A", "vecindario"), P[CELDA_CENTRO]   # nunca D3 ni D4
        por = {mq: [] for mq in MAQS}
        for n in range(N_HUMO_V2):
            mq = "gpuedge" if n < 7 else "a6000"
            e = dict(trial_id="HUMO2_%02d" % n, fase="humo_v2", config="A1", d=c["d"], l=c["l"], th=c["th"], rep=1, celda=c["celda"],
                     particion="humo", subconjunto="humo", maquina=mq, holgura_salida=round(hs[c["celda"]], 4), B1_version=B1_VERSION,
                     **sorteo_rc(BASE_HUMO_V2 + n, "interior"))
            escribe_lista(D, e["trial_id"], e); por[mq].append("%s A1 %s.jsonl prueba_ruta" % (e["trial_id"], e["trial_id"]))
        for mq, L in por.items():
            open("%s/lotes/HUMO2_%s.txt" % (D, mq), "w").write("\n".join(L) + "\n")
        print(json.dumps(dict(humo_centro={k: len(v) for k, v in por.items()}, celda=CELDA_CENTRO, particion_celda=P[CELDA_CENTRO])))
        return
    if a.modo == "humo_par":
        # ≤ 1 ensayo por banco (4 en gpuedge, 8 en la A6000), SÓLO celdas factibles de D2-A/vecindario; 2 por la ruta
        # de prueba (desvío de la carpeta sellada)
        g = np.random.default_rng(SEMILLA_HUMO_PAR)
        cand = [c for c in C if P[c["celda"]] == ("D2-A", "vecindario") and factible[c["celda"]]]
        eleg = [cand[int(i)] for i in g.permutation(len(cand))[:12]]
        por = {mq: [] for mq in MAQS}
        for n, c in enumerate(eleg):
            mq = "gpuedge" if n < 4 else "a6000"; dest = "prueba_ruta" if n in (1, 6) else "abierto"
            e = dict(trial_id="HUMOP_%02d" % n, fase="humo_par", config="A1", d=c["d"], l=c["l"], th=c["th"], rep=1, celda=c["celda"],
                     particion="humo", subconjunto="humo", maquina=mq, holgura_salida=round(hs[c["celda"]], 4), B1_version=B1_VERSION,
                     **sorteo_rc(BASE_HUMO_PAR + n, "interior"))
            escribe_lista(D, e["trial_id"], e); por[mq].append("%s A1 %s.jsonl %s" % (e["trial_id"], e["trial_id"], dest))
        os.makedirs("%s/lotes" % D, exist_ok=True)
        for mq, L in por.items():
            open("%s/lotes/HUMOP_%s.txt" % (D, mq), "w").write("\n".join(L) + "\n")
        print(json.dumps(dict(humo_par={k: len(v) for k, v in por.items()}, celdas=[c["celda"] for c in eleg])))
        return
    rng = np.random.default_rng(SEMILLA_ORDEN); E = {mq: [] for mq in MAQS}; filas = []
    fac_ids = [c["celda"] for c in C if factible[c["celda"]]]
    perm = [fac_ids[int(i)] for i in rng.permutation(len(fac_ids))]
    mixtas = set(perm[:round(len(perm) * 2 / 3)])                   # I160: 2/3 de las celdas, una rep. en gpuedge
    for c in C:
        part, sub = P[c["celda"]]
        reg = REGION.get(sub, "interior")
        rep_g = int(rng.integers(REPS)) if c["celda"] in mixtas else -1
        filas.append(dict(c, grupo_lateral=grupo(c["l"], G_L), grupo_rumbo=grupo(c["th"], G_T), particion=part, subconjunto=sub,
                          factible=factible[c["celda"]], holgura_salida=round(hs[c["celda"]], 4), region_sesgo=reg,
                          rep_gpuedge=(rep_g + 1) if rep_g >= 0 else None))
        if not factible[c["celda"]]:
            continue
        for rep in range(REPS):
            mq = "gpuedge" if rep == rep_g else "a6000"
            e = dict(trial_id=tid(c, rep), fase="RC", config="A1", d=c["d"], l=c["l"], th=c["th"], rep=rep + 1, celda=c["celda"],
                     particion=part, subconjunto=sub, maquina=mq, holgura_salida=round(hs[c["celda"]], 4), B1_version=B1_VERSION,
                     **sorteo_rc(BASE + 4 * c["celda"] + rep, reg))
            E[mq].append(e)
    lotes = {}; os.makedirs("%s/lotes" % D, exist_ok=True)
    for mq, nb in MAQS.items():
        L = [E[mq][i] for i in rng.permutation(len(E[mq]))]; TAM = LOTE_POR_BANCO * nb
        for li in range(0, len(L), TAM):
            lo = L[li:li + TAM]; n = li // TAM + 1; lotes["RC_%s_L%02d" % (mq, n)] = len(lo); q = []
            for e in lo:
                escribe_lista(D, e["trial_id"], e)
                dest = "sellado" if e["particion"] == "D4" else "abierto"
                q.append("%s A1 %s.jsonl %s" % (e["trial_id"], e["trial_id"], dest))
            open("%s/lotes/RC_%s_L%02d.txt" % (D, mq, n), "w").write("\n".join(q) + "\n")
    with open("%s/celdas.jsonl" % D, "w") as f:
        for r in filas:
            f.write(json.dumps(r) + "\n")
    json.dump(dict(traza, lotes=lotes, reps=REPS, celdas_mixtas=len(mixtas),
                   semillas=dict(BASE=BASE, SEMILLA_PARTICION=SEMILLA_PARTICION, SEMILLA_ORDEN=SEMILLA_ORDEN),
                   umbral_no_visto=INTERIOR, holguras_de=a.holguras or "huella_b1.Mundo"),
              open("%s/particion_traza.json" % D, "w"), indent=1)
    res = {}
    for part in ("D2-A", "D2-B", "D3", "D4"):
        ids = sorted(r["celda"] for r in filas if r["particion"] == part and r["factible"])
        txt = "\n".join(str(i) for i in ids) + "\n"; open("%s/celdas_%s.txt" % (D, part), "w").write(txt)
        res[part] = dict(celdas=len(ids), ensayos=REPS * len(ids), sha256=sha(txt))
    for sub in ("posicion_no_vista", "sesgo_loc_no_visto", "rumbo_no_visto"):
        ids = sorted(r["celda"] for r in filas if r["subconjunto"] == sub and r["factible"])
        txt = "\n".join(str(i) for i in ids) + "\n"; open("%s/celdas_D4_%s.txt" % (D, sub), "w").write(txt)
        res["D4/" + sub] = dict(celdas=len(ids), ensayos=REPS * len(ids), sha256=sha(txt))
    # cobertura por eje (sólo recuentos de celdas factibles; ningún desenlace)
    cob = {}
    for part in ("D2-A", "D2-B", "D3", "D4"):
        F = [r for r in filas if r["particion"] == part and r["factible"]]
        cob[part] = dict(d={str(v): sum(r["d"] == v for r in F) for v in D_V},
                         lateral={"%+.2f" % v: sum(r["l"] == v for r in F) for v in L_V},
                         rumbo={"%+d" % v: sum(r["th"] == v for r in F) for v in TH_V},
                         grupo_lateral_x_rumbo={"%d%d" % (a, b): sum(r["grupo_lateral"] == a and r["grupo_rumbo"] == b for r in F)
                                                for a in range(3) for b in range(3)},
                         holgura_salida_bajo_1cm=sum(r["holgura_salida"] < 0.01 for r in F),
                         holgura_salida_bajo_2cm=sum(r["holgura_salida"] < 0.02 for r in F))
    for sub in ("posicion_no_vista", "sesgo_loc_no_visto", "rumbo_no_visto"):
        F = [r for r in filas if r["subconjunto"] == sub and r["factible"]]
        cob["D4/" + sub] = dict(d={str(v): sum(r["d"] == v for r in F) for v in D_V},
                                lateral={"%+.2f" % v: sum(r["l"] == v for r in F) for v in L_V},
                                rumbo={"%+d" % v: sum(r["th"] == v for r in F) for v in TH_V})
    json.dump(cob, open("%s/cobertura.json" % D, "w"), indent=1)
    print(json.dumps(dict(factibles=sum(factible.values()), infactibles=sum(not v for v in factible.values()),
                          intentos_particion=traza["intentos_particion"], d4_sueltas=traza["d4_sueltas"], particiones=res,
                          ensayos_por_maquina={k: len(v) for k, v in E.items()}, lotes=len(lotes)), indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
