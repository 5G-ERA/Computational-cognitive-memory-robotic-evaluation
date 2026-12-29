#!/usr/bin/env python3
"""Plan de la evaluación en lazo cerrado (fase 8, §13.2) sobre las condiciones de D4 · 25-nov-2026.

Por cada ensayo de D4 (su lista de la recogida: misma pose pedida, mismas molestias, misma semilla) y cada política
(C2, C2.5, C3; B1 opcional con --con-b1), un trabajo «RT_<pol>__<trial_id>» con una copia de la lista. Mismo banco
(máquina) que el ensayo original, para que las comparaciones pareadas no mezclen máquinas. Orden dentro de la máquina:
permutación sembrada (SEMILLA_LAZO) que mezcla políticas, como pide §15 para el robot («randomise policy order»).
Lotes de 10 por banco (formato de bucle_rc.py: NOMBRE CAND LISTA DEST), destino «sellado» (los resultados no se miran
hasta que acabe todo y se abren con el manifiesto de congelado).
  python3 plan_lazo.py --listas DIR_LISTAS_D4 --ids IDS_D4.txt --dir SALIDA [--con-b1]
"""
import argparse, json, os
import numpy as np

SEMILLA_LAZO = 20261129
MAQS = dict(gpuedge=4, a6000=8)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--listas", required=True); ap.add_argument("--ids", required=True)
    ap.add_argument("--dir", required=True); ap.add_argument("--con-b1", action="store_true")
    a = ap.parse_args(); pols = (["B1"] if a.con_b1 else []) + ["C2", "C25", "C3"]
    ids = [l.strip() for l in open(a.ids) if l.strip()]
    os.makedirs(a.dir + "/listas", exist_ok=True); os.makedirs(a.dir + "/lotes", exist_ok=True)
    E = {m: [] for m in MAQS}
    for t in ids:
        e = json.loads(open(os.path.join(a.listas, t + ".jsonl")).readline())
        assert e["trial_id"] == t and e.get("particion") == "D4", t
        for p in pols:
            n = "RT_%s__%s" % (p, t)
            json.dump(dict(e, trial_id=n, trial_id_d4=t, politica=p.replace("C25", "C2.5")), open(os.path.join(a.dir, "listas", n + ".jsonl"), "w"))
            open(os.path.join(a.dir, "listas", n + ".jsonl"), "a").write("\n")
            E[e["maquina"]].append(n)
    rng = np.random.default_rng(SEMILLA_LAZO); res = {}
    for m, nb in MAQS.items():
        L = [E[m][i] for i in rng.permutation(len(E[m]))]; T = 10 * nb
        for k in range(0, len(L), T):
            nom = "RT_%s_L%02d" % (m, k // T + 1); res[nom] = len(L[k:k + T])
            open(os.path.join(a.dir, "lotes", nom + ".txt"), "w").write("".join("%s A1 %s.jsonl sellado\n" % (n, n) for n in L[k:k + T]))
    print(json.dumps(dict(politicas=pols, ensayos_d4=len(ids), trabajos={m: len(v) for m, v in E.items()}, lotes=res)))


if __name__ == "__main__":
    main()
