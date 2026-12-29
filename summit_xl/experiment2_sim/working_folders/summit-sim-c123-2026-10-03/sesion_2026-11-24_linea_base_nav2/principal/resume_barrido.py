#!/usr/bin/env python3
"""Hilo principal, 24-nov-2026. Resumen del barrido exploratorio de inflación del candidato E, juntando todas las copias
del banco (principal y par_*). Por celda: intentos; cruces según el arnés (centro >= 0,40 m pasado el plano al terminar y
sin choque); «pasa la puerta» según el borrador de Renxi, §5.1 (la huella entera 0,30 m pasada el umbral = centro >= 0,66 m
con una huella de 0,722 m de largo, sin choque antes de llegar ahí) y cuántos de ésos lo hacen en 30 s; choques antes de
pasar; paradas antes de pasar. La posición sale de la traza de la verdad del simulador que guarda celda.py."""
import glob, json, os, sys, collections
R = os.path.dirname(os.path.abspath(__file__)); PASA = 0.66
filas = collections.OrderedDict()
for f in sorted(glob.glob(R + "/principal/corridas/*.jsonl") + glob.glob(R + "/par_*/corridas/*.jsonl")):
    n = os.path.basename(f)[:-6]
    if n == "p1_E_centro_d08": n = "s_r025_f4"
    if not (n.startswith("s_") or n.startswith("v_")): continue
    for l in open(f):
        if l.strip(): filas.setdefault(n, []).append(json.loads(l))
def mira(d):
    tr = d.get("traza") or []
    yp = d["sp_fin"] + tr[-1][2] if tr else None            # plano: sp = y_plano - y (eje -90 grados), calibrado con el final
    t_pasa = None; choque_antes = False
    for p in tr:
        sp = yp - p[2]
        if sp >= PASA: t_pasa = p[0]; break
    pasa = t_pasa is not None
    if d["estado"] == "CHOQUE" and not pasa: choque_antes = True
    return pasa, t_pasa, choque_antes
print("%-11s %-5s %-4s %-9s %3s %6s %10s %8s %8s %8s  %s" % ("celda", "radio", "fact", "objetivo", "n", "arnés", "pasa(0,66)", "en 30 s", "choca", "se para", "tiempo de paso (s)"))
for n, ds in filas.items():
    m = [mira(d) for d in ds]; d0 = ds[0]
    ts = sorted(round(t, 0) for p, t, c in m if p)
    print("%-11s %-5s %-4s %-9s %3d %6d %10d %8d %8d %8d  %s" % (n, d0.get("inflacion"), d0.get("factor"), "B" if d0.get("objetivo") in (None, "B") else "detrás", len(ds),
          sum(bool(d.get("cruza")) for d in ds), sum(p for p, t, c in m), sum(1 for p, t, c in m if p and t <= 30), sum(c for p, t, c in m),
          sum(1 for (p, t, c), d in zip(m, ds) if not p and not c), " ".join("%d" % t for t in ts)))
print("celdas: %d · intentos: %d" % (len(filas), sum(len(v) for v in filas.values())))
