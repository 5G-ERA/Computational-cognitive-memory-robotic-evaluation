#!/usr/bin/env python3
"""Condiciones iniciales retenidas del robot (D5 sin adaptar §15, D7 retenida §18) y orden de políticas · 25-nov-2026.

Regla (escrita antes de ver nada; los parámetros abiertos van marcados para Renxi):
  · Candidatas: las POSICIONES de las celdas de D4 «posición no vista» (plan/rc_final, sólo la lista de celdas: d, l, θ y
    factible; ningún desenlace). Así ninguna política se construyó sobre esas posiciones y quedan fuera, por construcción,
    de la calibración (que sale de D2-A/D2-B/D3). Se quitan además las del plan de calibración (si lo hay) y las que
    Natan vete por escrito (D-N2), cada una con su motivo.
  · N sale del análisis de potencia (potencia_pareada.py); si N > candidatas, se para y se dice (no se inventan posiciones).
  · Muestreo estratificado sembrado: se reparten N entre las 9 combinaciones grupo lateral × grupo de rumbo (§7 de
    PLAN_RECOGIDA_FINAL) lo más igual posible (resto por sorteo) y, dentro de cada combinación, al azar sin reemplazo.
  · D5 y D7 usan el MISMO conjunto (lo pide «each adapted policy versus its zero-shot version», pareado). Desviación
    posible para Renxi: conjuntos distintos.
  · Orden (§15, §18 «randomised policy order»): por condición, una de las k! permutaciones, en bloques barajados (cada
    permutación sale el mismo número de veces ±1, para que ninguna política vaya primera mucho más que otra); las condiciones
    en orden sembrado; las sesiones se llenan con condiciones COMPLETAS (las 3 políticas de una condición el mismo día),
    para que el efecto del día no se confunda con la política.

  condiciones_retenidas.py CELDAS_D4_NO_VISTA.jsonl --n N [--calibracion PLAN_CAL.json] [--veto VETO.json]
                           [--politicas C2-ZS,C2.5-ZS,C3-ZS] [--por-sesion 9] --semilla 20261129 --salida PLAN_RET.json
"""
import argparse, json, random, sys

GL = {-0.16: 0, -0.12: 0, -0.08: 0, -0.04: 1, 0.0: 1, 0.04: 1, 0.08: 2, 0.12: 2, 0.16: 2}
GT = {-16: 0, -12: 0, -8: 0, -4: 1, 0: 1, 4: 1, 8: 2, 12: 2, 16: 2}


def grupo(c):
    return (GL.get(round(c["l"], 2), 1 if abs(c["l"]) < 0.06 else (0 if c["l"] < 0 else 2)),
            GT.get(int(round(c["t"])), 1 if abs(c["t"]) < 6 else (0 if c["t"] < 0 else 2)))


def elige(cands, n, rng):
    por = {}
    for c in cands:
        por.setdefault(grupo(c), []).append(c)
    for v in por.values():
        v.sort(key=lambda c: (c["d"], c["l"], c["t"])); rng.shuffle(v)
    grupos = sorted(por)
    cuota = {g: 0 for g in grupos}; resto = n
    while resto > 0:
        abiertos = [g for g in grupos if cuota[g] < len(por[g])]
        if not abiertos:
            break
        base = min(cuota[g] for g in abiertos); turno = [g for g in abiertos if cuota[g] == base]
        rng.shuffle(turno)
        for g in turno:
            if resto == 0:
                break
            cuota[g] += 1; resto -= 1
    return [c for g in grupos for c in por[g][:cuota[g]]], cuota


def plan(cands, n, politicas, por_sesion, semilla, cal=None, veto=None):
    rng = random.Random(semilla)
    k = lambda c: (round(c["d"], 3), round(c["l"], 3), round(c["t"], 2))
    quitadas = []
    if cal:
        cs = {k(x) for x in cal.get("lista", [])}
        quitadas += [dict(c, motivo="en el plan de calibración") for c in cands if k(c) in cs]
    if veto:
        vs = {k(x): x.get("motivo", "veto de Natan") for x in veto}
        quitadas += [dict(c, motivo=vs[k(c)]) for c in cands if k(c) in vs]
    qk = {k(c) for c in quitadas}
    cands = [c for c in cands if c.get("factible", True) and k(c) not in qk]
    if n > len(cands):
        return dict(estado="PARA", motivo="N = %d pedido y sólo hay %d candidatas: decide Renxi (menos N o más posiciones)" % (n, len(cands)))
    sel, cuota = elige(cands, n, rng)
    rng.shuffle(sel)
    ensayos = []
    # orden equilibrado: las k! permutaciones, barajadas, en ciclo (cada una se usa ⌊N/k!⌋ o ⌊N/k!⌋+1 veces)
    import itertools, math
    perms = [list(x) for x in itertools.permutations(politicas)]
    seq = []
    while len(seq) < len(sel):
        bloque = [list(x) for x in perms]; rng.shuffle(bloque); seq += bloque
    for i, c in enumerate(sel):
        orden = seq[i]
        for j, p in enumerate(orden):
            ensayos.append(dict(condicion="R%03d" % i, d=c["d"], l=c["l"], t=c["t"], politica=p, orden_en_condicion=j))
    # sesiones con condiciones completas
    por_cond = len(politicas); cond_por_sesion = max(1, por_sesion // por_cond)
    for e in ensayos:
        e["sesion"] = int(e["condicion"][1:]) // cond_por_sesion + 1
    return dict(estado="OK", semilla=semilla, n=n, politicas=politicas, cuota_por_grupo={"%d,%d" % g: v for g, v in cuota.items()},
                quitadas=quitadas, sesiones=max(e["sesion"] for e in ensayos), ensayos=ensayos)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("celdas"); ap.add_argument("--n", type=int, required=True); ap.add_argument("--calibracion"); ap.add_argument("--veto")
    ap.add_argument("--politicas", default="C2-ZS,C2.5-ZS,C3-ZS"); ap.add_argument("--por-sesion", type=int, default=9)
    ap.add_argument("--semilla", type=int, default=20261129); ap.add_argument("--salida", required=True)
    a = ap.parse_args()
    cands = []
    for l in open(a.celdas):
        if l.strip():
            x = json.loads(l)
            # sólo la posición y si es factible: si el fichero trae cualquier campo de desenlace, se para
            if any(k in x for k in ("success_label", "failure_category", "exito", "etiqueta")):
                sys.exit("el fichero de celdas trae desenlaces: aquí sólo entran posiciones")
            cands.append(dict(d=x["d"], l=x["l"], t=x.get("t", x.get("th")), factible=x.get("factible", True)))
    p = plan(cands, a.n, a.politicas.split(","), a.por_sesion, a.semilla,
             json.load(open(a.calibracion)) if a.calibracion else None, json.load(open(a.veto)) if a.veto else None)
    json.dump(p, open(a.salida, "w"), indent=1, ensure_ascii=False)
    print(json.dumps({k: v for k, v in p.items() if k != "ensayos"}, ensure_ascii=False))


if __name__ == "__main__":
    main()
