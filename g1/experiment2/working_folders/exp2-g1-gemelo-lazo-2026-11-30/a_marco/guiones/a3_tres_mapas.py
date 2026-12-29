#!/usr/bin/env python3
"""A3 · La misma puerta en tres mapas, vista en el marco de la puerta · 30-nov-2026.

  (a) mapa de Nav2 del Summit (septiembre), en SU marco de la puerta [rt/geometria: O y a_puerta]
  (b) summit/ref_map_g1.json (junio, en el mapa del G1), en el marco APROBADO del G1 real (marco_g1) y en su marco casado
  (c) lab.world (cajas), en el marco APROBADO y en el marco propio del gemelo (../marco_gemelo.json)

Las mismas medidas para los tres (geo_a.medidas_puerta) y una rejilla de caracteres por mapa.
Uso: /usr/bin/python3 -I a3_tres_mapas.py      (después de a2_marco_gemelo.py)
"""
import hashlib, json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
import geo_a as GA
import numpy as np

Rw, _ = GA.rects_mundo(); Rr = GA.rects_ref(); Rs, G, mp = GA.rects_nav()
Fs = GA.marco_summit(G)
MA = K.marco_real("AB"); F0 = (MA.ox, MA.oy, MA.psi)
MGJ = K.A + "/marco_gemelo.json"; sha_mg = hashlib.sha256(open(MGJ, "rb").read()).hexdigest()
Mg = K.MG.marco("AB", ruta=MGJ, sha=sha_mg); Fg = (Mg.ox, Mg.oy, Mg.psi)
cas = json.load(open(K.SAL + "/a2_casado.json"))["casado"]["variantes"]["mapa_junio_2.0"]
Fj = (cas["origen"][0], cas["origen"][1], cas["eje_deg"])
Rw = GA.cerca(Rw, F0[0], F0[1], 6.0); Rr = GA.cerca(Rr, F0[0], F0[1], 6.0); Rs = GA.cerca(Rs, Fs[0], Fs[1], 6.0)

CASOS = [("a_nav2_summit_en_su_marco", "(a) Nav2 del Summit (sept), en su marco", Rs, Fs),
         ("b_junio_en_marco_aprobado", "(b) mapa de junio, en el marco APROBADO del G1 real", Rr, F0),
         ("b_junio_en_su_marco_casado", "(b) mapa de junio, en su marco casado con el Summit", Rr, Fj),
         ("c_mundo_en_marco_aprobado", "(c) lab.world, en el marco APROBADO del G1 real", Rw, F0),
         ("c_mundo_en_marco_gemelo", "(c) lab.world, en el marco propio del gemelo (propuesta)", Rw, Fg)]
out = dict(hecho=K.ahora(), guion="a3_tres_mapas.py", marcos={k: dict(origen=[F[0], F[1]], eje_deg=F[2]) for k, _, _, F in CASOS}, medidas={})
dc = K.DOOR_C
lineas = ["Tres mapas de la misma puerta, en el marco de la puerta. Hecho: " + out["hecho"],
          "Arriba, más allá de la puerta (d < 0). Abajo, el lado de entrada (d > 0). Izquierda = l > 0. Casilla de 0,05 m.",
          "# pared · . libre · O origen del marco · D «centro del vano» de la pila (-3,90; 1,25), sólo en (b) y (c).", ""]
dv = np.round(np.arange(-1.30, 1.0001, 0.05), 3); lv = np.round(np.arange(1.20, -1.2001, -0.05), 3)
for clave, titulo, R, F in CASOS:
    md = GA.medidas_puerta(R, F); perfil = md.pop("perfil"); out["medidas"][clave] = md
    json.dump(perfil, open(K.SAL + "/a3_perfil_%s.json" % clave, "w"))
    occ = GA.rejilla_gruesa(R, F, dv, lv, sub=3)
    marcas = [(0.0, 0.0, "O")]
    if clave[0] != "a":
        dd, ll = GA.a_puerta(F, dc[0], dc[1]); marcas.append((float(dd), float(ll), "D"))
    lineas += ["== %s · origen (%.3f; %.3f), eje %.2f°" % (titulo, F[0], F[1], F[2])] + GA.dibuja(occ, dv, lv, marcas) + [""]
open(K.SAL + "/a3_rejillas.txt", "w", encoding="utf-8").write("\n".join(lineas) + "\n")

# rejilla compacta, los tres mapas lado a lado en SU marco (casilla de 0,10 m), para el informe
dv2 = np.round(np.arange(-1.20, 0.6001, 0.10), 3); lv2 = np.round(np.arange(1.00, -1.0001, -0.10), 3)
G3 = [GA.rejilla_gruesa(R, F, dv2, lv2, sub=5) for (R, F) in ((Rs, Fs), (Rr, Fj), (Rw, Fg))]
comp = ["   d    (a) Nav2 Summit          (b) mapa de junio        (c) lab.world"]
for i, d in enumerate(dv2):
    fila = []
    for g in G3:
        s = ["#" if o else "." for o in g[i]]
        if abs(d) < 0.05:
            s[int(np.argmin(np.abs(lv2)))] = "O"
        fila.append("".join(s))
    comp.append("%+5.1f   %s    %s    %s" % (d, fila[0], fila[1], fila[2]))
comp.append("        l de +1,0 (izquierda) a -1,0 (derecha), casilla 0,10 m; O = origen de cada marco; arriba = más allá de la puerta")
open(K.SAL + "/a3_rejilla_compacta.txt", "w", encoding="utf-8").write("\n".join(comp) + "\n")
out["rejilla_compacta"] = comp
K.guarda("a3_tres_mapas.json", out)

print("%-28s | hueco mín (en d) [l der, l izq] | marco <0,90: de..a (grosor) | <0,80 | paso: ancho med [mín,máx], fin, fondo desde fin de marco | frente | material der" % "mapa")
for clave, titulo, R, F in CASOS:
    m = out["medidas"][clave]; e = m["estrechamiento_090"]; e8 = m["estrechamiento_080"]; p = m["paso"]
    print("%-28s | %.3f (%+.2f) [%+.3f, %+.3f] | %+.3f..%+.3f (%.2f) | %s | %.3f [%.3f, %.3f], fin %+.3f, fondo %.3f | %s | %s" % (
        clave, e["ancho_min"], e["en_d"], e["l_der"], e["l_izq"], e["d_cara_entrada"], e["d_cara_salida"], e["grosor"],
        "—" if e8 is None else "%+.3f..%+.3f (%.2f)" % (e8["d_cara_entrada"], e8["d_cara_salida"], e8["grosor"]),
        p["ancho_mediana"], p["ancho_min"], p["ancho_max"], p["d_fin"], p["fondo_desde_el_final_del_marco"], m["pared_de_frente_izquierda_d"],
        m["grosor_material_derecha"]))
print("\n".join(comp))
