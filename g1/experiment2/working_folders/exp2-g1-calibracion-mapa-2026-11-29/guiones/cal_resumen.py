#!/usr/bin/env python3
"""[PROPUESTA] paso 4: recuento de lo que deciden las tres políticas congeladas con los 21 estados calibrados.
Lee sólo mis salidas (salidas/esc_*/parte_*.jsonl, escritas por guiones/g1_decide_cal.py). De cada política sólo usa:
acción, posición objetivo y motivo corto. Escribe salidas/decisiones_g1_calibradas.jsonl y salidas/resumen_decisiones.json."""
import json, os, re, sys
from collections import Counter
sys.dont_write_bytecode = True

AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
ESC = ["central", "cerca", "lejos", "lado_menos", "lado_mas", "giro_menos", "giro_mas"]
POL = ["C2", "C2.5", "C3", "B1"]
TRES = ["cov baja + holgura baja", "cov media + holgura media", "cov alta + holgura alta"]
MED = "cov media + holgura media"


def cta(F):
    c = Counter(x["accion"][:1].upper() for x in F)
    return (c.get("C", 0), c.get("T", 0), c.get("A", 0))


def txt(t):
    return "%d/%d/%d" % t


def main():
    D = []
    for e in ESC:
        for f in ("parte_B1_C2_C3.jsonl", "parte_C25.jsonl"):
            r = AQUI + "/salidas/esc_%s/%s" % (e, f)
            if os.path.exists(r):
                for l in open(r):
                    if l.strip():
                        x = json.loads(l); x["escenario"] = e; D.append(x)
    print("decisiones leídas: %d | acciones distintas: %s | opciones: %s" % (len(D), dict(Counter(x["accion"] for x in D)), dict(Counter(x["opcion"] for x in D))))
    with open(AQUI + "/salidas/decisiones_g1_calibradas.jsonl", "w") as fo:
        for x in D:
            fo.write(json.dumps(x, ensure_ascii=False) + "\n")
    R = {}
    print("== opción «sólo la pose», caso central: Cross/Target/Abort con relleno bajo · medio · alto, y recorrido de Cross en los 9 rellenos")
    for p in POL:
        for st in ("AB", "BA"):
            S = [x for x in D if x["escenario"] == "central" and x["politica"] == p and x["sentido"] == st and x["opcion"] == "solo_pose"]
            if not S:
                continue
            tres = [cta([x for x in S if x["relleno"] == r]) for r in TRES]
            nueve = [cta([x for x in S if x["relleno"] == r]) for r in sorted({x["relleno"] for x in S})]
            n = len([x for x in S if x["relleno"] == MED])
            # horquilla: 27 combinaciones (giro × eje × lado) con relleno medio, vía sens_origen del guion copiado
            H = []
            for e in ("giro_menos", "central", "giro_mas"):
                for aa in (-0.1, 0.0, 0.1):
                    for bb in (-0.1, 0.0, 0.1):
                        T = {x["nombre"]: x for x in D if x["escenario"] == e and x["politica"] == p and x["sentido"] == st and x["opcion"] == "sens_origen"
                             and abs(x["origen_eje_m"] - aa) < 1e-9 and abs(x["origen_lado_m"] - bb) < 1e-9}
                        if T:
                            H.append((cta(T.values()), e, aa, bb))
            # y los tres rellenos en los extremos a lo largo del eje
            X = {e: [cta([x for x in D if x["escenario"] == e and x["politica"] == p and x["sentido"] == st and x["opcion"] == "solo_pose" and x["relleno"] == r]) for r in TRES]
                 for e in ESC}
            todo = [h[0] for h in H] + [t for e in ESC for t in X[e]] + nueve
            hor = dict(Cross=[min(t[0] for t in todo), max(t[0] for t in todo)], Target=[min(t[1] for t in todo), max(t[1] for t in todo)],
                       Abort=[min(t[2] for t in todo), max(t[2] for t in todo)])
            mot = Counter(re.sub(r"[-+]?\d+[.,]?\d*", "#", x["motivo"])[:90] for x in S if x["relleno"] == MED)
            obj = Counter(json.dumps(x["objetivo"]) for x in S if x["relleno"] == MED and x["objetivo"] is not None)
            cruzan = sorted({x["nombre"] for x in S if x["relleno"] == MED and x["accion"][:1].upper() == "C"})
            R["%s_%s" % (p, st)] = dict(n=n, central_bajo_medio_alto=tres, cross_en_los_9_rellenos=[min(t[0] for t in nueve), max(t[0] for t in nueve)],
                                        extremos_eje={e: X[e] for e in ("cerca", "lejos")}, otros_extremos={e: X[e] for e in ESC[3:]}, horquilla=hor,
                                        combinaciones_27=len(H), motivos=dict(mot), objetivos=dict(obj), cruzan_central_medio=cruzan,
                                        dentro_rango_central=sum(1 for x in S if x["relleno"] == MED and x["dentro_rango"]))
            print("   %-4s %s n=%d | central %s · %s · %s | Cross en los 9: %d–%d | cerca %s | lejos %s | giro− %s | giro+ %s | HORQUILLA C %d–%d, T %d–%d, A %d–%d (%d comb.)" % (
                p, st, n, txt(tres[0]), txt(tres[1]), txt(tres[2]), min(t[0] for t in nueve), max(t[0] for t in nueve),
                " · ".join(txt(t) for t in X["cerca"]), " · ".join(txt(t) for t in X["lejos"]), " · ".join(txt(t) for t in X["giro_menos"]), " · ".join(txt(t) for t in X["giro_mas"]),
                hor["Cross"][0], hor["Cross"][1], hor["Target"][0], hor["Target"][1], hor["Abort"][0], hor["Abort"][1], len(H)))
            print("        motivos (relleno medio): %s | objetivos: %s | cruzan: %s | dentro del rango: %d" % (dict(mot), dict(obj), cruzan, R["%s_%s" % (p, st)]["dentro_rango_central"]))
    # la opción «tal cual» no depende del origen: se comprueba que sigue igual
    for p in POL:
        S = [x for x in D if x["escenario"] == "central" and x["politica"] == p and x["opcion"] == "tal_cual"]
        if S:
            print("   tal cual %-4s: %s | motivos %s" % (p, txt(cta(S)), dict(Counter(x["motivo"][:60] for x in S))))
    # detalle por corte, central, relleno medio
    print("== detalle por corte (central, relleno medio): d l θ | dentro | C2 · C2.5 (p) · C3")
    nombres = []
    for x in D:
        if x["escenario"] == "central" and x["nombre"] not in nombres:
            nombres.append(x["nombre"])
    for n in nombres:
        f = {x["politica"]: x for x in D if x["escenario"] == "central" and x["nombre"] == n and x["opcion"] == "solo_pose" and x["relleno"] == MED}
        a = next(iter(f.values()))
        print("   %-11s %s %.3f %+.3f %+6.1f | %-5s | %s · %s (%s) · %s %s" % (n, a["sentido"], a["est_d"], a["est_l"], a["est_theta"], a["dentro_rango"],
              f.get("C2", {}).get("accion"), f.get("C2.5", {}).get("accion"), f.get("C2.5", {}).get("p"), f.get("C3", {}).get("accion"), f.get("C3", {}).get("objetivo")))
    json.dump(R, open(AQUI + "/salidas/resumen_decisiones.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
