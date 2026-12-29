# Réplica de la sección 11 de runtime/pruebas/prueba_runtime.py (guarda de D4 de metricas.abre_d4) con el lector nuevo,
# sin correr el resto de esa batería (escribe su resultado y la memoria del mapa).
import json, os, sys, tempfile
R = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/runtime"
sys.path.insert(0, R)
from rt import metricas as ME
res = []
with tempfile.TemporaryDirectory() as td:
    LD = ME._lector_d4()
    pols = []
    for c in ("b1", "c2", "c25", "c3", "rt"):
        p = os.path.join(td, c + ".json"); open(p, "w").write('{"%s": 1}' % c); pols.append(p)
    d4 = os.path.join(td, "falso.jsonl"); open(d4, "w").write('{"x": 1}\n')
    man = os.path.join(td, "man.json"); acc = os.path.join(td, "acc.jsonl")
    congela = lambda: LD.escribe_congelado(man, "PRUEBA sintética", td, "0" * 64,
                                           {"B1": [pols[0]], "C2": [pols[1]], "C2.5": [pols[2]], "C3": [pols[3]]},
                                           [pols[4]], [os.path.join(R, "rt", "metricas.py")])
    congela(); open(pols[1], "w").write('{"c2": 2}')
    try:
        ME.abre_d4(d4, man, acc); res.append(False)
    except SystemExit:
        res.append(True)
    congela()
    X = ME.abre_d4(d4, man, acc)
    res.append(X == [{"x": 1}] and [json.loads(l)["resultado"] for l in open(acc)] == ["denegada", "abierta"])
    try:
        ME.abre_d4(str(LD.D4_TAR), man, acc); res.append(False)
    except SystemExit as e:
        res.append("no lee la D4" in str(e))
print(res)
