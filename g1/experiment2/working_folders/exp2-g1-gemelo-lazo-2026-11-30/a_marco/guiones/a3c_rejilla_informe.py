#!/usr/bin/env python3
"""A3c · Rejilla del informe: la misma puerta en cuatro columnas (casilla de 0,10 m) · 30-nov-2026 (2ª pasada).
(a) Nav2 del Summit en su marco · (b) mapa de junio en su marco casado · (c) lab.world en el marco propio del gemelo ·
(d) lab.world en el marco APROBADO del robot real (para ver la discrepancia). Marcas: O origen del marco; g = las tres
paradas A→B del gemelo; D = «centro del vano» de la pila. Usa las funciones de geo_a (rehechas y revisadas hoy).
Uso: /usr/bin/python3 -I a3c_rejilla_informe.py"""
import hashlib, json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA
import numpy as np

Rw, _ = GA.rects_mundo(); Rr = GA.rects_ref(); Rs, G, mp = GA.rects_nav(); Fs = GA.marco_summit(G)
MA = K.marco_real("AB"); F0 = (MA.ox, MA.oy, MA.psi)
MGJ = K.A + "/marco_gemelo.json"; Mg = K.MG.marco("AB", ruta=MGJ, sha=hashlib.sha256(open(MGJ, "rb").read()).hexdigest()); Fg = (Mg.ox, Mg.oy, Mg.psi)
cas = json.load(open(K.A + "/rehecho/salidas/a2_casado.json"))["casado"]["variantes"]["mapa_junio_2.0"]; Fj = (cas["origen"][0], cas["origen"][1], cas["eje_deg"])
Rw = GA.cerca(Rw, F0[0], F0[1], 6.0); Rr = GA.cerca(Rr, F0[0], F0[1], 6.0); Rs = GA.cerca(Rs, Fs[0], Fs[1], 6.0)
P = []
for n in K.NOMBRES_CORTE:
    rc = json.load(open("%s/%s/registro_corte.json" % (K.CORTES, n)))
    if [e for e in rc["eventos_hasta_el_corte"] if e["kind"] == "door_engage"][0]["dir"] == "AB":
        P.append((rc["pose"]["x"], rc["pose"]["y"]))
dv = np.round(np.arange(-1.20, 0.6001, 0.10), 3); lv = np.round(np.arange(1.00, -1.0001, -0.10), 3)
COL = [("(a) Nav2 Summit", Rs, Fs, False), ("(b) junio, su marco", Rr, Fj, True), ("(c) lab.world, gemelo", Rw, Fg, True), ("(d) lab.world, APROBADO", Rw, F0, True)]
G4 = []
for tit, R, F, g1 in COL:
    occ = GA.rejilla_gruesa(R, F, dv, lv, sub=5); M = [["#" if o else "." for o in fila] for fila in occ]

    def marca(d, l, ch):
        i = int(np.argmin(np.abs(dv - d))); j = int(np.argmin(np.abs(lv - l)))
        if abs(dv[i] - d) <= 0.05 + 1e-9 and abs(lv[j] - l) <= 0.05 + 1e-9:
            M[i][j] = ch
    if g1:
        dd, ll = GA.a_puerta(F, K.DOOR_C[0], K.DOOR_C[1]); marca(float(dd), float(ll), "D")
        if tit[1] in "cd":
            for (x, y) in P:
                dd, ll = GA.a_puerta(F, x, y); marca(float(dd), float(ll), "g")
    marca(0.0, 0.0, "O")
    G4.append(M)
T = ["   d   " + "  ".join("%-23s" % c[0] for c in COL)]
for i, d in enumerate(dv):
    T.append("%+5.1f  " % d + "    ".join("".join(M[i]) for M in G4))
open(K.SAL + "/a3c_rejilla_informe.txt", "w", encoding="utf-8").write("\n".join(T) + "\n")
print("\n".join(T))
