#!/usr/bin/env python3
"""Confirmación B1 v4 (25-nov-2026): listas y colas. Copia de b1_v3/confirmacion/guiones/plan_v3c.py (sha 2387b5b4…5147)
con las semillas y las tandas de b1_v4/CRITERIOS_V4.md §3. Ruido §6.3 de plan_b1.sorteo y NEUTRO, sin tocar.
Único campo nuevo en cada ensayo: «puesto» (1–5, su sitio dentro del trabajo), que el arnés guarda en «sorteo» y no
manda a Nav2 (ensayo.py sólo lee d, l, th, err_*, latencia_s, k_v, k_w, retardo_s y semilla_sim).

Semillas: semilla = 2026112500000 + k.
  centro      C4c  k = 0 … 59, (0,80 m, 0, 0°), ruido §6.3. k par → gpuedge, impar → a6000. Trabajos de 5 de A1,
                   barajados entre --bancos-g bancos en gpuedge (4) y --bancos-a en la A6000 (8).
  estabilidad C4s  k = 900, 901, 902 con §6.3 a NEUTRO; por máquina un banco (b1) con 6 trabajos de 5 en serie, en el
                   orden 900, 901, 902, 900, 901, 902.
  repetición  C4r  los k que se pidan (cat. 10 de C4c), un trabajo por ensayo, en la máquina de su k.

  python3 plan_v4c.py centro --dir v2_guiones
  python3 plan_v4c.py estab  --dir v2_guiones
  python3 plan_v4c.py repite --dir v2_guiones --ks 12,7
"""
import argparse, json, os, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan_b1 import sorteo

BASE = 2026112500000
NEUTRO = dict(err_d=0.0, err_l=0.0, err_th=0.0, latencia_s=0.0, k_v=1.0, k_w=1.0, retardo_s=0.0)
MAQS = ("gpuedge", "a6000")
ORDEN_ESTAB = (900, 901, 902, 900, 901, 902)
C = "A1"


def maq_de(k):
    return "gpuedge" if k % 2 == 0 else "a6000"


def escribe(d, nom, E):
    with open("%s/listas/%s.jsonl" % (d, nom), "w") as f:
        for p, e in enumerate(E):
            e = dict(e, puesto=p + 1)
            f.write(json.dumps(e) + "\n")


def reparte(d, tanda, maq, trabajos, nb):
    colas = [[] for _ in range(nb)]; carga = [0] * nb
    for t in trabajos:
        i = int(np.argmin(carga)); colas[i].append(t); carga[i] += t[3]
    for i, q in enumerate(colas):
        if not q:
            continue
        with open("%s/tandas/%s_%s_b%d.txt" % (d, tanda, maq, i + 1), "w") as f:
            for nom, c, lista, _ in q:
                f.write("%s %s %s\n" % (nom, c, lista))
    return carga


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("modo", choices=("centro", "estab", "repite"))
    ap.add_argument("--dir", required=True); ap.add_argument("--bancos-g", type=int, default=4)
    ap.add_argument("--bancos-a", type=int, default=8); ap.add_argument("--trozo", type=int, default=5)
    ap.add_argument("--ks", default=""); ap.add_argument("--maestra", type=int, default=20261250)
    a = ap.parse_args(); D = a.dir
    os.makedirs(D + "/listas", exist_ok=True); os.makedirs(D + "/tandas", exist_ok=True)
    rng = np.random.default_rng(a.maestra)
    nb = dict(gpuedge=a.bancos_g, a6000=a.bancos_a)
    if a.modo == "centro":
        T = "C4c"
        for maq in MAQS:
            trabajos = []
            E = [dict(trial_id="%s_%s_k%04d" % (T, C, k), fase=T, config=C, d=0.80, l=0.0, th=0.0, rep=k, **sorteo(BASE + k))
                 for k in range(60) if maq_de(k) == maq]
            E = [E[i] for i in rng.permutation(len(E))]
            for j in range(0, len(E), a.trozo):
                nom = "%s_%s_%s%02d" % (T, C, maq[0], j // a.trozo + 1); escribe(D, nom, E[j:j + a.trozo])
                trabajos.append((nom, C, nom + ".jsonl", len(E[j:j + a.trozo])))
            trabajos = [trabajos[i] for i in rng.permutation(len(trabajos))]
            print("%s · %s: %d trabajos, %d ensayos, bancos %s" % (T, maq, len(trabajos), sum(t[3] for t in trabajos),
                                                                 reparte(D, T, maq, trabajos, nb[maq])))
    elif a.modo == "estab":
        T = "C4s"
        for maq in MAQS:
            m = maq[0]; trabajos = []
            for j, k in enumerate(ORDEN_ESTAB):
                nom = "%s_%s_%s%02d" % (T, C, m, j + 1)
                E = [dict(trial_id="%s_%s_%s_s%d_j%d_p%d" % (T, C, m, k, j + 1, p + 1), fase=T, config=C, d=0.80, l=0.0, th=0.0,
                          rep=k, **dict(sorteo(BASE + k), **NEUTRO)) for p in range(5)]
                escribe(D, nom, E); trabajos.append((nom, C, nom + ".jsonl", 5))
            with open("%s/tandas/%s_%s_b1.txt" % (D, T, maq), "w") as f:
                for nom, c, lista, _ in trabajos:
                    f.write("%s %s %s\n" % (nom, c, lista))
            print("%s · %s: %s en el banco 1, en serie" % (T, maq, [t[0] for t in trabajos]))
    else:
        T = "C4r"; por = {m: [] for m in MAQS}
        for x in a.ks.split(","):
            k = int(x)
            e = dict(trial_id="%s_%s_k%04d" % (T, C, k), fase=T, config=C, d=0.80, l=0.0, th=0.0, rep=k, **sorteo(BASE + k))
            nom = "%s_%s_%s%04d" % (T, C, maq_de(k)[0], k); escribe(D, nom, [e]); por[maq_de(k)].append((nom, C, nom + ".jsonl", 1))
        for maq in MAQS:
            if por[maq]:
                print("%s · %s: %s" % (T, maq, reparte(D, T, maq, por[maq], min(nb[maq], len(por[maq])))))


if __name__ == "__main__":
    main()
