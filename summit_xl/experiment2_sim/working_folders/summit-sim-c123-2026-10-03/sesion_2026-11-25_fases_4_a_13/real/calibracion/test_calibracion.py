#!/usr/bin/env python3
"""Pruebas de calibracion_b1.py con mundos SINTÉTICOS de semilla fija (nada de la recogida real) · 25-nov-2026.

Mundo de simulación sintético: rejilla de §7.1 (5 × 9 × 9), 2 repeticiones, p_sim = expit(g·(1 − q)) con
q = ((l − l0)/a_l)² + ((θ − θ0 + κ·l/0,04)/a_θ)² + ((d − d0)/a_d)²; fallos con categoría sorteada (más choques lejos).
Mundos «reales» sintéticos: el mismo con desplazamiento y contracción (transferencia), todo éxito, todo fallo.
Se corre la calibración entera con siguiente() hasta PARA, 200 veces por mundo, y se miran invariantes y recuentos."""
import json, math, os, random, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import calibracion_b1 as C

fallos = []


def check(n, ok, det=""):
    print("%-8s %s %s" % ("PASA" if ok else "NO PASA", n, det))
    if not ok:
        fallos.append(n)


def expit(x):
    return 1 / (1 + math.exp(-x))


def mundo(l0=0.0, t0=0.0, d0=0.80, al=0.10, at=10.0, ad=0.6, kappa=-1.0, g=4.0, todo=None):
    def p(d, l, t):
        if todo is not None:
            return todo
        q = ((l - l0) / al) ** 2 + ((t - t0 + kappa * l / 0.04) / at) ** 2 + ((d - d0) / ad) ** 2
        return expit(g * (1 - q))
    return p


def categoria(rng, d, l, t):
    lejos = abs(l) > 0.10 or abs(t) > 10
    return rng.choice([7, 8, 6] if lejos and rng.random() < 0.4 else [1, 2, 3, 5, 3, 2])


def registros_sim(p, semilla):
    rng = random.Random(semilla); out = []
    for d in (0.50, 0.65, 0.80, 0.95, 1.10):
        for il in range(9):
            for it in range(9):
                l = round(-0.16 + 0.04 * il, 2); t = -16 + 4 * it
                part = rng.choice(["D2-A", "D2-A", "D2-B", "D3"])
                for r in range(2):
                    ex = rng.random() < p(d, l, t)
                    out.append(dict(trial_id="SIN_%s_%s_%s_%d" % (d, l, t, r), particion=part,
                                    commanded_position_values=dict(d=d, l=l, th=t), success_label=ex,
                                    failure_category=None if ex else categoria(rng, d, l, t), excluido=rng.random() < 0.02))
    return out


def corre_calibracion(plan, p_real, rng):
    hechos = []
    for _ in range(60):
        s = C.siguiente(plan, hechos)
        if s["accion"] == "PARA":
            return hechos, s
        exc = rng.random() < 0.03
        ex = (rng.random() < p_real(s["d"], s["l"], s["t"])) and not exc
        hechos.append(dict(d=s["d"], l=s["l"], t=s["t"], exito=ex, excluido=exc, failure_category=None if ex else 3,
                           origen=s["origen"]))
    return hechos, dict(accion="NO PARÓ")


tmp = tempfile.mkdtemp(prefix="calib_sint_")
p_sim = mundo()
regs = registros_sim(p_sim, 7)
ruta = os.path.join(tmp, "regs_sinteticos.jsonl")
with open(ruta, "w") as f:
    for r in regs:
        f.write(json.dumps(r) + "\n")
plan = C.selecciona(C.lee_registros([ruta]), 20261128)
check("selección completa 4 + 8 + 3", plan["estado"] == "OK" and len(plan["lista"]) == 15, json.dumps(plan["recuento"]))
check("sin celdas repetidas", len({(x["d"], x["l"], x["t"]) for x in plan["lista"]}) == 15)
check("8 direcciones distintas", len({x.get("direccion") for x in plan["lista"] if x["clase"] == "transicion"}) == 8)
plan2 = C.selecciona(C.lee_registros([ruta]), 20261128)
check("determinista con la misma semilla", plan == plan2)
# los fallos seguros tienen sólo categorías seguras
cel = C.lee_registros([ruta])
check("fallos seguros sólo con categorías {1,2,3,5}",
      all(all(c in C.SEGURAS for c in cel[C.clave(x["d"], x["l"], x["t"])]["cats"]) for x in plan["lista"] if x["clase"] == "fallo_seguro"))
# veto de D4
ruta4 = os.path.join(tmp, "d4_algo.jsonl"); open(ruta4, "w").write(open(ruta).read())
try:
    C.lee_registros([ruta4]); check("veto de ruta D4", False)
except SystemExit:
    check("veto de ruta D4", True)
r4 = dict(regs[0]); r4["particion"] = "D4"; ruta5 = os.path.join(tmp, "otro.jsonl"); open(ruta5, "w").write(json.dumps(r4) + "\n")
try:
    C.lee_registros([ruta5]); check("veto de partición D4", False)
except SystemExit:
    check("veto de partición D4", True)

mundos = {
    "real = sim": mundo(),
    "real desplazado (+0,03 m, +3°) y contraído 0,8": mundo(l0=0.03, t0=3, al=0.08, at=8.0),
    "real desplazado fuerte (−0,06 m, −6°)": mundo(l0=-0.06, t0=-6),
    "real todo éxito": mundo(todo=1.0),
    "real todo fallo": mundo(todo=0.0),
}
resumen = {}
for nombre, pr in mundos.items():
    Ms = []; ok = 0; fuera = 0; envol = 0; nat = 0
    for i in range(200):
        rng = random.Random(1000 + i)
        hechos, s = corre_calibracion(plan, pr, rng)
        Ms.append(len(hechos)); ok += s.get("motivo") == "criterio cumplido"
        fuera += len(hechos) > C.M_MAX
        envol += sum(1 for h in hechos if not C.dentro((h["d"], h["l"], h["t"])))
        nat += sum(1 for h in hechos if h["origen"] != "lista inicial")
    Ms.sort()
    resumen[nombre] = dict(identificada=ok / 200, M_mediana=Ms[100], M_p90=Ms[180], M_max=Ms[-1], ampliaciones_medias=nat / 200)
    check("%s: nunca < 15 ni > M_max ni fuera de la envolvente" % nombre, fuera == 0 and envol == 0 and Ms[0] >= 15,
          "identificada %.0f %% · M mediana %d, p90 %d, máx %d · condiciones fuera de la lista inicial %.1f de media"
          % (100 * ok / 200, Ms[100], Ms[180], Ms[-1], nat / 200))
check("todo fallo / todo éxito: se para y se informa (no se inventa frontera)",
      resumen["real todo fallo"]["identificada"] == 0 and resumen["real todo éxito"]["identificada"] == 0)
json.dump(dict(plan_sintetico=plan, resumen=resumen), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "resultado_prueba_sintetica.json"), "w"), indent=1, ensure_ascii=False)
print("\n%d pruebas fallidas" % len(fallos)); sys.exit(1 if fallos else 0)
