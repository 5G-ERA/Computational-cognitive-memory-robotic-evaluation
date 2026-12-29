#!/usr/bin/env python3
"""Prueba de la v1.1 en el Summit simulado (diseño «igual que los 318», elegido por Adrián el 10-dic-2026) · listas de ensayo.

Corre en gpuedge, sin modelos. Cada ensayo se escribe con el MISMO formato y el MISMO sorteo de molestias que la recogida
del 26-nov: se importan de plan_rc.py, sin tocar, sorteo_rc (región «interior», como todo D2-A), escribe_lista y
B1_VERSION; la holgura de salida es la de huella_b1.Mundo, como allí, y una pose con holgura ≤ 0 no se corre (como una
celda infactible de la recogida). Lo nuevo: las poses (candidatas_dominio.jsonl: uniformes en el dominio de la recogida,
sorteadas sin saber dónde está la zona) y las semillas.

MISMA REGIÓN QUE LOS 318: sólo se lanza una candidata si la celda de la rejilla más cercana a ella (el valor de rejilla
más cercano en d, en l y en θ) es una celda de D2-A en la partición de la recogida (plan_rc.particion, recalculada aquí
con su misma semilla). Las demás (regiones de D2-B, D3 y D4) NO se lanzan: no se corre nada en las regiones apartadas.
Comprobación: todas las celdas de los 318 de ajuste (celdas_ajuste.json) son D2-A en la partición recalculada.

  semilla del ensayo = BASE_PA + n       (n = índice de la candidata)
  nombre             = PA11_<n>          (no lleva la pose)
  BLOQUE b (1…)      = candidatas 120·(b−1) … 120·b − 1: las 40 primeras a gpuedge, las 80 siguientes a la A6000
                       (la proporción de bancos, 4 y 8, como en la recogida). Lotes PA11_gpuedge_Lbb y PA11_a6000_Lbb.
  humo               = HUMOPA_gpuedge (4) y HUMOPA_a6000 (8): desde el centro (0,80, 0, 0°), con el MISMO formato (fase
                       «PA11»), semillas BASE_HUMO_PA + n. No entran en nada.

Escribe además plan_PA11.json: por bloque, los nombres lanzables de cada máquina y las candidatas infactibles.
Imprime sólo recuentos y huellas.
  python3 plan_pa.py CANDIDATAS.jsonl SHA256_ESPERADO CELDAS_AJUSTE.json
"""
import hashlib, json, os, sys

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import plan_rc as PR                                                        # noqa: E402
from plan_rc import sorteo_rc, escribe_lista, B1_VERSION                    # noqa: E402
from huella_b1 import Mundo, de_puerta                                      # noqa: E402

BASE_PA = 2026121060000
BASE_HUMO_PA = 2026121069000
BLOQUE, N_GPUEDGE = 120, 40
N_BLOQUES = 40
FASE = "PA11"


def entrada(nombre, d, l, th, hs, mq, semilla, particion):
    return dict(trial_id=nombre, fase=FASE, config="A1", d=d, l=l, th=th, rep=1, celda=None, particion=particion,
                subconjunto="prueba_v1.1", maquina=mq, holgura_salida=round(hs, 4), B1_version=B1_VERSION,
                **sorteo_rc(semilla, "interior"))


def main():
    ruta, esperado, ruta_aj = sys.argv[1], sys.argv[2], sys.argv[3]
    b = open(ruta, "rb").read()
    assert hashlib.sha256(b).hexdigest() == esperado, "candidatas no es el fichero declarado"
    cand = [json.loads(l) for l in b.decode().splitlines() if l.strip()]
    assert [c["n"] for c in cand] == list(range(len(cand))) and len(cand) == BLOQUE * N_BLOQUES
    bases = [v for k, v in vars(PR).items() if k.startswith("BASE") and isinstance(v, int)]
    assert len(bases) >= 3 and all(abs(BASE_PA - x) > 10 ** 6 and abs(BASE_HUMO_PA - x) > 10 ** 6 for x in bases), "semillas no disjuntas"
    assert not [f for f in os.listdir(os.path.join(AQUI, "listas")) if f.startswith("PA11_")], "ya hay listas PA11"
    CE = PR.celdas(); hsc = PR.holguras(CE, None); P, _ = PR.particion(CE, {k: v > 0.0 for k, v in hsc.items()})
    de = {(c["d"], c["l"], c["th"]): c["celda"] for c in CE}
    aj = [tuple(x) for x in json.load(open(ruta_aj))]
    assert all(P[de[x]][0] == "D2-A" and hsc[de[x]] > 0.0 for x in aj), "la partición recalculada no es la de la recogida"
    n_d2a = sum(1 for c in CE if P[c["celda"]][0] == "D2-A" and hsc[c["celda"]] > 0.0)

    def cerca(v, G):
        return min(G, key=lambda g: abs(g - v))
    m = Mundo(); plan = {"bloques": [], "base_semillas": BASE_PA, "candidatas_sha256": esperado}; h = hashlib.sha256(); nf = 0; nfuera = 0
    for i0 in range(0, len(cand), BLOQUE):
        bl = {"bloque": i0 // BLOQUE + 1, "gpuedge": [], "a6000": [], "infactibles": [], "fuera_de_region": []}
        for c in cand[i0:i0 + BLOQUE]:
            hs = m.holgura(*de_puerta(c["d"], c["l"], c["th"])); nom = "PA11_%04d" % c["n"]
            if P[de[(cerca(c["d"], PR.D_V), cerca(c["l"], PR.L_V), cerca(c["th"], PR.TH_V))]][0] != "D2-A":
                bl["fuera_de_region"].append(nom); nfuera += 1
                continue
            if not hs > 0.0:
                bl["infactibles"].append(nom); nf += 1
                continue
            mq = "gpuedge" if c["n"] - i0 < N_GPUEDGE else "a6000"
            e = entrada(nom, c["d"], c["l"], c["th"], hs, mq, BASE_PA + c["n"], FASE)
            escribe_lista(AQUI, nom, e); bl[mq].append(nom); h.update((json.dumps(e) + "\n").encode())
        for mq in ("gpuedge", "a6000"):
            open(os.path.join(AQUI, "lotes", "PA11_%s_L%02d.txt" % (mq, bl["bloque"])), "w").write(
                "".join("%s A1 %s.jsonl abierto\n" % (t, t) for t in bl[mq]))
        plan["bloques"].append(bl)
    hs0 = m.holgura(*de_puerta(0.80, 0.0, 0.0)); n = 0
    for mq, k in (() if os.path.exists(os.path.join(AQUI, "lotes", "HUMOPA_gpuedge.txt")) else (("gpuedge", 4), ("a6000", 8))):   # el humo ya corrió: no se reescribe
        q = []
        for _ in range(k):
            nom = "HUMOPA_%02d" % n
            escribe_lista(AQUI, nom, entrada(nom, 0.80, 0.0, 0.0, hs0, mq, BASE_HUMO_PA + n, "humo")); q.append("%s A1 %s.jsonl abierto\n" % (nom, nom)); n += 1
        open(os.path.join(AQUI, "lotes", "HUMOPA_%s.txt" % mq), "w").write("".join(q))
    plan["listas_sha256"] = h.hexdigest()
    json.dump(plan, open(os.path.join(AQUI, "plan_PA11.json"), "w"))
    print(json.dumps(dict(candidatas=len(cand), bloques=len(plan["bloques"]), infactibles=nf, fuera_de_la_region_de_los_318=nfuera,
                          celdas_de_ajuste_comprobadas=len(aj), celdas_D2A_factibles_en_la_particion=n_d2a,
                          lanzables_gpuedge=sum(len(x["gpuedge"]) for x in plan["bloques"]),
                          lanzables_a6000=sum(len(x["a6000"]) for x in plan["bloques"]),
                          bases_de_plan_rc_comprobadas=len(bases), listas_sha256=plan["listas_sha256"],
                          plan_sha256=hashlib.sha256(open(os.path.join(AQUI, "plan_PA11.json"), "rb").read()).hexdigest()), indent=1))


if __name__ == "__main__":
    main()
