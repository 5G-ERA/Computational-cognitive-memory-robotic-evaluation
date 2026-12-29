#!/usr/bin/env python3
"""Confirmación B1 v3 (24-nov-2026): listas y colas. Copia de la idea de confirmacion_A1/guiones/plan_c1.py y de
verifica/guiones/plan_rev.py (NEUTRO), con las semillas nuevas de b1_v3/CRITERIOS_V3.md §3. Ruido §6.3 de
plan_b1.sorteo, sin tocar.

Semillas: semilla = 2026112490000 + k.
  centro      C3c  k = 0 … 59, (0,80 m, 0, 0°), las mismas k para cada candidato. k par → gpuedge, impar → a6000.
                   Trabajos de 5 ensayos de un candidato, barajados entre --bancos bancos por máquina.
  estabilidad C3s  k = 100, §6.3 a NEUTRO; por máquina un banco (b1) con 4 trabajos de 5 en serie: v1, v1, A1, A1.
  piloto      C3p  rejilla D_P × L_P × TH_P de plan_b1, 3 por pose, k = 500 + 3·p + rep; salidas con holgura ≤ 0 en el
                   mundo fuera (necesita el mundo: correr en gpuedge). Sólo el candidato --cand.
  repetición  C3r  las k y candidatos que se pidan (cat. 10), un trabajo por ensayo, en la máquina de su k.

  python3 plan_v3c.py centro --dir v2_guiones --cands v1,A1 [--bancos 8] [--tanda C3c]
  python3 plan_v3c.py estab  --dir v2_guiones --cands v1,A1
  python3 plan_v3c.py piloto --dir v2_guiones --cand A1 [--bancos 8]
  python3 plan_v3c.py repite --dir v2_guiones --pares v1:12,A1:7
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo, D_P, L_P, TH_P

BASE = 2026112490000
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)
MAQS = ("gpuedge", "a6000")


def maq_de(k):
    return "gpuedge" if k % 2 == 0 else "a6000"


def escribe(d, nom, E):
    with open("%s/listas/%s.jsonl" % (d, nom), "w") as f:
        for e in E:
            f.write(json.dumps(e) + "\n")


def reparte(d, tanda, maq, trabajos, nb):
    colas = [[] for _ in range(nb)]; carga = [0] * nb
    for t in trabajos:
        i = int(np.argmin(carga)); colas[i].append(t); carga[i] += t[3]
    for i, q in enumerate(colas):
        with open("%s/tandas/%s_%s_b%d.txt" % (d, tanda, maq, i + 1), "w") as f:
            for nom, c, lista, _ in q:
                f.write("%s %s %s\n" % (nom, c, lista))
    return carga


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modo", choices=("centro", "estab", "piloto", "repite"))
    ap.add_argument("--dir", required=True); ap.add_argument("--cands", default="v1,A1"); ap.add_argument("--cand")
    ap.add_argument("--bancos", type=int, default=8); ap.add_argument("--trozo", type=int, default=5)
    ap.add_argument("--tanda"); ap.add_argument("--pares", default=""); ap.add_argument("--maestra", type=int, default=20261190)
    a = ap.parse_args(); D = a.dir
    os.makedirs(D + "/listas", exist_ok=True); os.makedirs(D + "/tandas", exist_ok=True)
    rng = np.random.default_rng(a.maestra)
    if a.modo == "centro":
        T = a.tanda or "C3c"; cands = a.cands.split(",")
        for maq in MAQS:
            trabajos = []
            for c in cands:
                E = [dict(trial_id="%s_%s_k%04d" % (T, c, k), fase=T, config=c, d=0.80, l=0.0, th=0.0, rep=k, **sorteo(BASE + k))
                     for k in range(60) if maq_de(k) == maq]
                E = [E[i] for i in rng.permutation(len(E))]
                for j in range(0, len(E), a.trozo):
                    nom = "%s_%s_%s%02d" % (T, c, maq[0], j // a.trozo + 1); escribe(D, nom, E[j:j + a.trozo])
                    trabajos.append((nom, c, nom + ".jsonl", len(E[j:j + a.trozo])))
            trabajos = [trabajos[i] for i in rng.permutation(len(trabajos))]
            print("%s · %s: %d trabajos, %d ensayos, bancos %s" % (T, maq, len(trabajos), sum(t[3] for t in trabajos),
                                                                 reparte(D, T, maq, trabajos, a.bancos)))
    elif a.modo == "estab":
        T = "C3s"; cands = a.cands.split(",")
        for maq in MAQS:
            m = maq[0]; trabajos = []
            for c in cands:
                E = [dict(trial_id="%s_%s_%s_r%02d" % (T, c, m, r + 1), fase=T, config=c, d=0.80, l=0.0, th=0.0, rep=100,
                          **dict(sorteo(BASE + 100), **NEUTRO)) for r in range(10)]
                for j in (0, 5):
                    nom = "%s_%s_%s%02d" % (T, c, m, j // 5 + 1); escribe(D, nom, E[j:j + 5]); trabajos.append((nom, c, nom + ".jsonl", 5))
            with open("%s/tandas/%s_%s_b1.txt" % (D, T, maq), "w") as f:
                for nom, c, lista, _ in trabajos:
                    f.write("%s %s %s\n" % (nom, c, lista))
            print("%s · %s: %s en el banco 1, en serie" % (T, maq, [t[0] for t in trabajos]))
    elif a.modo == "piloto":
        from huella_b1 import Mundo, de_puerta
        T = "C3p"; c = a.cand; mu = Mundo(os.environ.get("MUNDO_B1") or None); E = []; infact = []; p = 0
        for d in D_P:
            for l in L_P:
                for th in TH_P:
                    h = mu.holgura(*de_puerta(d, l, th))
                    for rep in range(3):
                        k = 500 + 3 * p + rep
                        e = dict(trial_id="%s_%s_k%04d_d%03d_l%+04d_t%+03d_%d" % (T, c, k, round(d * 100), round(l * 100), round(th), rep + 1),
                                 fase=T, config=c, d=d, l=l, th=th, rep=k, holgura_salida=round(h, 4), **sorteo(BASE + k))
                        (infact if h <= 0.0 else E).append(e)
                    p += 1
        escribe(D, "%s_%s_infactibles" % (T, c), infact)
        for maq in MAQS:
            sel = [e for e in E if maq_de(e["rep"]) == maq]; sel = [sel[i] for i in rng.permutation(len(sel))]; trabajos = []
            for j in range(0, len(sel), a.trozo):
                nom = "%s_%s_%s%02d" % (T, c, maq[0], j // a.trozo + 1); escribe(D, nom, sel[j:j + a.trozo])
                trabajos.append((nom, c, nom + ".jsonl", len(sel[j:j + a.trozo])))
            trabajos = [trabajos[i] for i in rng.permutation(len(trabajos))]
            print("%s · %s: %d trabajos, %d ensayos, bancos %s" % (T, maq, len(trabajos), len(sel), reparte(D, T, maq, trabajos, a.bancos)))
        print("infactibles: %d ensayos (%d poses)" % (len(infact), len(infact) // 3))
    else:
        T = a.tanda or "C3r"; por = {m: [] for m in MAQS}
        for x in a.pares.split(","):
            c, k = x.split(":"); k = int(k)
            e = dict(trial_id="%s_%s_k%04d" % (T, c, k), fase=T, config=c, d=0.80, l=0.0, th=0.0, rep=k, **sorteo(BASE + k))
            nom = "%s_%s_%s%04d" % (T, c, maq_de(k)[0], k); escribe(D, nom, [e]); por[maq_de(k)].append((nom, c, nom + ".jsonl", 1))
        for maq in MAQS:
            if por[maq]:
                print("%s · %s: %s" % (T, maq, reparte(D, T, maq, por[maq], min(a.bancos, len(por[maq])))))


if __name__ == "__main__":
    main()
