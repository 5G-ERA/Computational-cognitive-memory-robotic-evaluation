#!/usr/bin/env python3
"""Calibración real compartida con B1 (§16) · selección inicial (§16.2) y ampliación por etapas (§16.3) · 25-nov-2026.

TODO lo que aquí se decide es una REGLA escrita antes de ver ningún resultado de B1 en simulación ni en el robot
(Renxi I159: no se eligen regiones ni poses a mano). Los números marcados «ilustrativo» son los del protocolo, usados
como valores por defecto declarados, para que los fije Renxi.

ENTRADA de la selección: los registros de la recogida principal con B1 (analiza_rc.py), SÓLO particiones D2-A, D2-B y
D3 (D4 nunca: se niega por ruta, por partición y por subconjunto). De cada registro se usa sólo:
commanded_position_values {d, l, th}, success_label, failure_category, excluido, factible. Nada de la vista de política.

1 · Celdas. Por celda (d, l, θ pedidos) se cuentan los ensayos válidos (no excluidos) y los éxitos: s = éxitos/válidos.
2 · Clases de celda (regla):
     éxito robusto   s = 1 y TODAS sus vecinas de cara en la rejilla (±1 paso en d, l o θ) con datos tienen s = 1
     transición      0 < s < 1; si hay menos de 8, se añaden las celdas puras que tienen una vecina de cara de otra clase
     fallo seguro    s = 0 y todas sus categorías en SEGURAS, de la tabla única comun/categorias.py (O-4, 25-nov):
                     {1 sin camino global, 2 sin trayectoria local, 3 parada antes del umbral, 4 timeout de alineación,
                     5 oscilación} (§16.2: «controller rejection, stopping, timeout, or safe trajectory failure, not
                     predicted collisions») [H, para Renxi]. Se dejan fuera 6 (holgura), 7 (choque), 8 (entró y no
                     salió: en la puerta, con holguras de mm), 9 (localización) y sin_categoria. La 4 entró al unificar
                     (antes {1, 2, 3, 5}); con B1 no se da, así que la selección no cambia.
3 · Centro c = media (en unidades de paso) de las celdas de éxito robusto; si no hay, de las celdas con s = 1.
    Unidades de paso de la rejilla de §7.1: d 0,15 m, l 0,04 m, θ 4°.
4 · Selección inicial 4 + 8 + 3 (ilustrativo §16.2), sin repetir celda:
     4 éxitos robustos: muestreo de punto más lejano empezando por la celda robusta más cercana a c;
     8 transiciones, una por dirección de frontera (§16.2 «Cover»): −d (cerca), +d (lejos), −l, +l, −θ, +θ, y dos
       acopladas lateral-rumbo, una de {(+l,+θ), (−l,−θ)} y otra de {(+l,−θ), (−l,+θ)}, con el signo sorteado con la
       semilla; en cada dirección v, la transición no elegida con mayor proyección v·(x − c); empates por sorteo;
     3 fallos seguros: entre los fallos seguros a ≤ 2 pasos (Chebyshev) de alguna celda con éxito, muestreo de punto
       más lejano empezando por el más cercano a esas celdas; si no llegan a 3, se amplía la distancia de 1 en 1.
   Orden de ejecución: permutación sembrada de las 15 (para que «las primeras diez» no sean de una sola clase).
5 · Ampliación (§16.3), tras los 10 primeros ensayos y después de cada ensayo:
     se miran SÓLO el equilibrio de desenlaces, la cobertura geográfica y las categorías;
     si los 10 primeros son todos éxito: los 5 restantes se sustituyen por pasos HACIA FUERA de las transiciones, en su
       dirección, con incrementos 0,02 m lateral · 2° rumbo · 0,05 m longitudinal (ilustrativos §16.3);
     si son todos fallo: pasos HACIA DENTRO (hacia c) de los mismos tamaños;
     si no, se sigue con la lista; al acabarla, mientras no se cumpla la parada: si faltan éxitos, un paso hacia dentro
       desde el fallo más cercano a c; si faltan fallos, un paso hacia fuera en la dirección con menos fallos;
     B1 no cambia.
   Parada (sólo con los 15 iniciales ya corridos, porque §20 usa los prefijos M = 3, 5, 10, 15): ≥ 5 éxitos seguros, ≥ 5 fallos válidos de posición (no excluidos, categorías 1–9) y fallos en ≥ 2 direcciones
   de frontera distintas (dirección = la de mayor proyección de x − c). Tope M_max = 30 (ilustrativo §16.3); si no se
   cumple, se para y se informa «la frontera real no se pudo identificar en la envolvente aprobada».
   Envolvente aprobada: la del barrido piloto del protocolo (ilustrativo §6.4): d ∈ [0,45, 1,20] m, l ∈ [−0,18, 0,18] m,
   θ ∈ [−18°, 18°]. Una condición fuera de la rejilla se marca «requiere aprobación de Natan» (D-N2).

  calibracion_b1.py selecciona REGISTROS.jsonl [...] --semilla 20261128 --salida PLAN_CAL.json
  calibracion_b1.py siguiente PLAN_CAL.json ENSAYOS_CAL.jsonl      → la siguiente condición, o PARA con el motivo
"""
import argparse, json, math, os, random, sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "comun"))
import categorias as CAT  # noqa: E402  tabla única (O-4)

PASO = {"d": 0.15, "l": 0.04, "t": 4.0}
INC = {"d": 0.05, "l": 0.02, "t": 2.0}              # ilustrativos §16.3
ENVOLVENTE = {"d": (0.45, 1.20), "l": (-0.18, 0.18), "t": (-18.0, 18.0)}   # ilustrativo §6.4
N_ROB, N_TRA, N_FAL = 4, 8, 3                     # ilustrativos §16.2
M_MAX = 30                                        # ilustrativo §16.3
MIN_EXITOS = MIN_FALLOS = 5                       # §16.3
SEGURAS = CAT.CAT_SEGURAS                         # {1, 2, 3, 4, 5} por defecto [H, para Renxi]
VETO_RUTA = ("reserva", "sellad", "d4_", "/d4", "held", "h_val", "h_conf")
PARTES = {"D2-A", "D2-B", "D3"}


def u(x):
    """(d, l, t) en unidades de paso."""
    return (x[0] / PASO["d"], x[1] / PASO["l"], x[2] / PASO["t"])


def clave(d, l, t):
    return (round(d, 3), round(l, 3), round(t, 2))


def lee_registros(rutas):
    celdas = {}
    for ruta in rutas:
        if any(v in ruta.lower() for v in VETO_RUTA):
            sys.exit("no se leen registros de D4 ni nada sellado: %s" % ruta)
        for linea in open(ruta):
            if not linea.strip():
                continue
            r = json.loads(linea)
            if r.get("particion") not in PARTES or "D4" in str(r.get("subconjunto") or ""):
                sys.exit("registro fuera de D2-A/D2-B/D3: %s" % r.get("trial_id"))
            c = r["commanded_position_values"]; k = clave(c["d"], c["l"], c["th"])
            e = celdas.setdefault(k, dict(validos=0, exitos=0, cats=[], factible=True))
            if r.get("failure_category") == "salida_infactible" or r.get("factible") is False:
                e["factible"] = False; continue
            if r.get("excluido"):
                continue
            e["validos"] += 1
            if r.get("success_label"):
                e["exitos"] += 1
            else:
                e["cats"].append(r.get("failure_category"))
    return {k: v for k, v in celdas.items() if v["factible"] and v["validos"] > 0}


def vecinas(k, celdas):
    d, l, t = k; out = []
    for dd, dl, dt in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
        v = clave(d + dd * PASO["d"], l + dl * PASO["l"], t + dt * PASO["t"])
        if v in celdas:
            out.append(v)
    return out


def clases(celdas):
    s = {k: v["exitos"] / v["validos"] for k, v in celdas.items()}
    rob = [k for k in celdas if s[k] == 1 and all(s[v] == 1 for v in vecinas(k, celdas))]
    mix = [k for k in celdas if 0 < s[k] < 1]
    borde = [k for k in celdas if s[k] in (0, 1) and any((s[v] == 1) != (s[k] == 1) or 0 < s[v] < 1 for v in vecinas(k, celdas))]
    seg = [k for k in celdas if s[k] == 0 and celdas[k]["cats"] and all(c in SEGURAS for c in celdas[k]["cats"])]
    return s, sorted(rob), sorted(mix), sorted(set(borde) - set(rob)), sorted(seg)


def centro(rob, s):
    base = rob or [k for k in s if s[k] == 1]
    if not base:
        return None
    U = [u(k) for k in base]
    return tuple(sum(x[i] for x in U) / len(U) for i in range(3))


def dist(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(u(a), u(b))))


def cheb(a, b):
    return max(abs(x - y) for x, y in zip(u(a), u(b)))


def fps(cands, primero, n, rng):
    """muestreo de punto más lejano, determinista con desempate sembrado."""
    if not cands:
        return []
    elegidos = [primero]
    while len(elegidos) < min(n, len(cands)):
        resto = [c for c in cands if c not in elegidos]
        m = max(min(dist(c, e) for e in elegidos) for c in resto)
        empate = sorted(c for c in resto if abs(min(dist(c, e) for e in elegidos) - m) < 1e-9)
        elegidos.append(rng.choice(empate))
    return elegidos


def direcciones(rng):
    r2 = 1 / math.sqrt(2)
    a = rng.choice([(0, r2, r2), (0, -r2, -r2)]); b = rng.choice([(0, r2, -r2), (0, -r2, r2)])
    return {"-d": (-1, 0, 0), "+d": (1, 0, 0), "-l": (0, -1, 0), "+l": (0, 1, 0), "-t": (0, 0, -1), "+t": (0, 0, 1),
            "acoplada_1": a, "acoplada_2": b}


def proy(v, x, c):
    ux = u(x); return sum(v[i] * (ux[i] - c[i]) for i in range(3))


def selecciona(celdas, semilla):
    rng = random.Random(semilla)
    s, rob, mix, borde, seg = clases(celdas)
    c = centro(rob, s)
    if c is None:
        return dict(estado="SIN_EXITOS", motivo="ninguna celda de B1 con s = 1 en D2-A/D2-B/D3: no hay estructura de éxito")
    dirs = direcciones(rng)
    # 4 robustos
    r0 = min(rob, key=lambda k: (math.dist(u(k), c), k)) if rob else None
    robustos = fps(rob, r0, N_ROB, rng) if r0 else []
    # 8 transiciones
    tran_pool = list(mix) if len(mix) >= N_TRA else list(mix) + [k for k in borde if k not in mix]
    trans = []; por_dir = {}
    for nombre, v in dirs.items():
        cand = [k for k in tran_pool if k not in trans and k not in robustos]
        if not cand:
            break
        m = max(proy(v, k, c) for k in cand)
        k = rng.choice(sorted(x for x in cand if abs(proy(v, x, c) - m) < 1e-9))
        trans.append(k); por_dir[nombre] = k
    # 3 fallos seguros cerca de la estructura de éxito
    con_exito = [k for k in s if s[k] > 0]
    fallos = []
    for radio in range(2, 20):
        cand = [k for k in seg if k not in trans and min(cheb(k, e) for e in con_exito) <= radio]
        if len(cand) >= N_FAL or radio == 19:
            if cand:
                f0 = min(cand, key=lambda k: (min(dist(k, e) for e in con_exito), k))
                fallos = fps(cand, f0, N_FAL, rng)
            break
    lista = [dict(d=k[0], l=k[1], t=k[2], clase="robusto") for k in robustos] + \
            [dict(d=k[0], l=k[1], t=k[2], clase="transicion", direccion=n) for n, k in por_dir.items()] + \
            [dict(d=k[0], l=k[1], t=k[2], clase="fallo_seguro") for k in fallos]
    rng.shuffle(lista)
    faltan = dict(robusto=N_ROB - len(robustos), transicion=N_TRA - len(trans), fallo_seguro=N_FAL - len(fallos))
    return dict(estado="OK" if not any(faltan.values()) else "INCOMPLETO", faltan=faltan, semilla=semilla,
                centro_pasos=c, direcciones=dirs, recuento=dict(celdas=len(celdas), robustas=len(rob), mixtas=len(mix),
                borde=len(borde), fallos_seguros=len(seg)), lista=lista)


def dentro(x):
    return all(ENVOLVENTE[e][0] - 1e-9 <= x[i] <= ENVOLVENTE[e][1] + 1e-9 for i, e in enumerate("dlt"))


def paso(x, v, signo):
    """un incremento §16.3 en la dirección v (componentes en unidades de paso de rejilla) hacia fuera (+1) o dentro (−1)."""
    nx = list(x)
    for i, e in enumerate("dlt"):
        if abs(v[i]) > 1e-9:
            nx[i] = round(x[i] + signo * math.copysign(INC[e], v[i]), 4)
    return tuple(nx)


def direccion_de(x, c, dirs):
    return max(dirs, key=lambda n: proy(dirs[n], x, c))


def siguiente(plan, hechos):
    """hechos: ensayos ya corridos [{d,l,t,exito,excluido,failure_category}] en orden. Devuelve dict(accion, ...)."""
    c = tuple(plan["centro_pasos"]); dirs = {k: tuple(v) for k, v in plan["direcciones"].items()}
    val = [h for h in hechos if not h.get("excluido")]
    ex = [h for h in val if h["exito"]]; fa = [h for h in val if not h["exito"]]
    dirs_fallo = {direccion_de((h["d"], h["l"], h["t"]), c, dirs) for h in fa}
    # la parada sólo se mira con el conjunto inicial completo (15): §20 necesita los prefijos M = 3, 5, 10, 15
    if len(hechos) >= len(plan["lista"]) and len(ex) >= MIN_EXITOS and len(fa) >= MIN_FALLOS and len(dirs_fallo) >= 2:
        return dict(accion="PARA", motivo="criterio cumplido", exitos=len(ex), fallos=len(fa), direcciones_con_fallo=sorted(dirs_fallo), ensayos=len(hechos))
    if len(hechos) >= M_MAX:
        return dict(accion="PARA", motivo="M_max alcanzado: la frontera real no se pudo identificar en la envolvente aprobada",
                    exitos=len(ex), fallos=len(fa), direcciones_con_fallo=sorted(dirs_fallo), ensayos=len(hechos))
    lista = [(x["d"], x["l"], x["t"], x.get("clase"), x.get("direccion")) for x in plan["lista"]]
    hechas = [(h["d"], h["l"], h["t"]) for h in hechos]
    n = len(hechos)
    # tras los 10 primeros: ¿todos iguales?
    modo = None
    if n >= 10:
        prim = [h for h in hechos[:10] if not h.get("excluido")]
        if prim and all(h["exito"] for h in prim):
            modo = "fuera"
        elif prim and not any(h["exito"] for h in prim):
            modo = "dentro"
    if modo is None:
        for x in lista:
            if (x[0], x[1], x[2]) not in hechas:
                return dict(accion="CORRE", d=x[0], l=x[1], t=x[2], origen="lista inicial", clase=x[3], direccion=x[4])
    # ampliación: pasos desde lo ya corrido
    trans = [x for x in lista if x[3] == "transicion"]
    def candidato(base, v, signo, k_max=40):
        y = (base[0], base[1], base[2])
        for _ in range(k_max):
            y = paso(y, v, signo)
            if not dentro(y):
                return None
            if y not in hechas:
                return y
        return None
    if modo == "dentro" or len(ex) < MIN_EXITOS:
        # hacia c desde el fallo más cercano a c que aún tenga sitio
        bases = sorted(fa or [dict(d=x[0], l=x[1], t=x[2]) for x in trans], key=lambda h: math.dist(u((h["d"], h["l"], h["t"])), c))
        for h in bases:
            x = (h["d"], h["l"], h["t"]); ux = u(x); v = tuple(c[i] - ux[i] for i in range(3))
            nv = math.sqrt(sum(a * a for a in v)) or 1.0; v = tuple(a / nv for a in v)
            # paso en las componentes dominantes (|v_i| ≥ 0,5 del máximo), con los incrementos de §16.3
            vm = max(abs(a) for a in v); v = tuple(a if abs(a) >= 0.5 * vm else 0.0 for a in v)
            y = candidato(x, v, +1, k_max=6)
            if y:
                return dict(accion="CORRE", d=y[0], l=y[1], t=y[2], origen="paso hacia dentro desde %s" % (x,),
                            requiere_aprobacion_natan=True)
    # hacia fuera en la dirección con menos fallos
    cuenta = {nm: sum(1 for h in fa if direccion_de((h["d"], h["l"], h["t"]), c, dirs) == nm) for nm in dirs}
    for nm in sorted(dirs, key=lambda k: (cuenta[k], k)):
        base = next((x for x in trans if x[4] == nm), None)
        if base is None:
            continue
        # el punto más exterior ya corrido en esa dirección, o la transición
        enesa = [(h["d"], h["l"], h["t"]) for h in hechos if direccion_de((h["d"], h["l"], h["t"]), c, dirs) == nm]
        x = max(enesa + [base[:3]], key=lambda y: proy(dirs[nm], y, c))
        y = candidato(x, dirs[nm], +1)
        if y:
            return dict(accion="CORRE", d=y[0], l=y[1], t=y[2], origen="paso hacia fuera, dirección %s" % nm,
                        requiere_aprobacion_natan=True)
    return dict(accion="PARA", motivo="no queda condición nueva dentro de la envolvente aprobada", exitos=len(ex), fallos=len(fa), ensayos=n)


def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="orden", required=True)
    a1 = sub.add_parser("selecciona"); a1.add_argument("registros", nargs="+"); a1.add_argument("--semilla", type=int, default=20261128); a1.add_argument("--salida", required=True)
    a2 = sub.add_parser("siguiente"); a2.add_argument("plan"); a2.add_argument("ensayos")
    a = ap.parse_args()
    if a.orden == "selecciona":
        p = selecciona(lee_registros(a.registros), a.semilla)
        json.dump(p, open(a.salida, "w"), indent=1, ensure_ascii=False); print(json.dumps({k: p[k] for k in p if k != "lista"}, ensure_ascii=False))
        for x in p.get("lista", []):
            print(x)
    else:
        plan = json.load(open(a.plan)); hechos = [json.loads(l) for l in open(a.ensayos) if l.strip()]
        print(json.dumps(siguiente(plan, hechos), ensure_ascii=False))


if __name__ == "__main__":
    main()
