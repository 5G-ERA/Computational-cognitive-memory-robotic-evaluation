#!/usr/bin/env python3
"""A5 · Los casos que se preguntan a las políticas, con su holgura «como la calcula el Summit» · 30-nov-2026 (2ª pasada).

Escribe salidas/a5_casos.jsonl: un renglón por caso = (grupo, nombre, sentido, lectura de la holgura) con est_d, est_l,
est_theta y left_clearance / right_clearance = rt.geometria.MapaNav(Nav2 del Summit).lados_puerta(...). Huella del
Summit; nada del G1. Lo lee a6_decide.py (también con el Python de C2.5, que no tiene PIL: por eso va a fichero).

Grupos:
  real_aprobado       los 21 estados reales en el marco APROBADO                      (lo que pide el encargo)
  gemelo_propio       las 6 paradas del gemelo en el marco propio del gemelo          (lo que pide el encargo)
  gemelo_en_aprobado  las 6 paradas del gemelo en el marco aprobado                   (informativo: el marco equivocado)
  real_si_junio       los 21 estados reales si en el robot mandara la alineación del mapa de junio (informativo: la otra
                      mitad de la discrepancia; marco = casado del mapa de junio, ventana 2,0 m, de a2_casado.json)
Lecturas de la holgura en B→A (en A→B son la misma y sólo va «sitio»):
  espejo  lados_puerta(d, l, θ) con los números del marco B→A: la huella queda en el lado A del mapa del Summit
  sitio   la huella del Summit donde estaba el G1: lados_puerta(−d − 0,10; −l; θ + 180°)
Uso: /usr/bin/python3 -I a5_casos.py
"""
import hashlib, json, os, sys
sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import comun_a as K
sys.path.insert(0, K.RT)
from rt import geometria as G

MGJ = K.A + "/marco_gemelo.json"; SHA_MG = hashlib.sha256(open(MGJ, "rb").read()).hexdigest()
GROSOR_BA = 0.10
cas = json.load(open(K.A + "/rehecho/salidas/a2_casado.json"))["casado"]["variantes"]["mapa_junio_2.0"]   # rehecho hoy [M]
Fj = (cas["origen"][0], cas["origen"][1], cas["eje_deg"])
import math
Fj_ba = (Fj[0] + GROSOR_BA * math.cos(math.radians(Fj[2])), Fj[1] + GROSOR_BA * math.sin(math.radians(Fj[2])), K.env(Fj[2] - 180.0))
MARCOS = {
    "aprobado": {s: K.MG.marco(s) for s in ("AB", "BA")},
    "gemelo": {s: K.MG.marco(s, ruta=MGJ, sha=SHA_MG) for s in ("AB", "BA")},
    "junio": {"AB": K.MG.Marco(Fj[0], Fj[1], Fj[2], "mapa de junio AB"), "BA": K.MG.Marco(Fj_ba[0], Fj_ba[1], Fj_ba[2], "mapa de junio BA")},
}
mapa = G.MapaNav(K.NAV)
R = K.RANGO


def dentro(d, l, th):
    return bool(R["d"][0] <= d <= R["d"][1] and R["l"][0] <= l <= R["l"][1] and R["th"][0] <= th <= R["th"][1])


def casos_de(grupo, marco, nombre, sentido, pose, extra):
    M = MARCOS[marco][sentido]; d, l, th = M.a_puerta(pose["x"], pose["y"], pose["yaw"])
    d, l, th = round(d, 4), round(l, 4), round(th, 2)
    lecturas = [("sitio", (d, l, th))] if sentido == "AB" else [("espejo", (d, l, th)), ("sitio", (round(-d - GROSOR_BA, 4), round(-l, 4), round(K.env(th + 180.0), 2)))]
    for lec, q in lecturas:
        lc, rc = mapa.lados_puerta(*q)
        yield dict(grupo=grupo, marco=marco, nombre=nombre, sentido=sentido, lectura=lec, pose=pose, est_d=d, est_l=l, est_theta=th,
                   dentro_rango=dentro(d, l, th), left_clearance=lc, right_clearance=rc, huella_summit_puesta_en=list(q), **extra)


C = []
E = K.lee_jsonl(K.ESTADOS); assert len(E) == 21
for f in E:
    ex = dict(clearL_m=f["lo_que_trae_en_su_lugar"]["clearL_m"], clearR_m=f["lo_que_trae_en_su_lugar"]["clearR_m"], dia=f.get("dia"))
    C += list(casos_de("real_aprobado", "aprobado", f["nombre"], f["sentido"], f["pose_mapa"], ex))
    C += list(casos_de("real_si_junio", "junio", f["nombre"], f["sentido"], f["pose_mapa"], ex))
for n in K.NOMBRES_CORTE:
    rc = json.load(open("%s/%s/registro_corte.json" % (K.CORTES, n))); p = rc["pose"]
    s = [e for e in rc["eventos_hasta_el_corte"] if e["kind"] == "door_engage"][0]["dir"]
    ex = dict(clearL_m=rc["validez_percepcion"]["clearL_m"], clearR_m=rc["validez_percepcion"]["clearR_m"], dia="17-nov")
    pose = dict(x=p["x"], y=p["y"], yaw=p["yaw"])
    C += list(casos_de("gemelo_propio", "gemelo", n, s, pose, ex))
    C += list(casos_de("gemelo_en_aprobado", "aprobado", n, s, pose, ex))
orden = {"real_aprobado": 0, "gemelo_propio": 1, "gemelo_en_aprobado": 2, "real_si_junio": 3}
C.sort(key=lambda c: (orden[c["grupo"]], c["sentido"], c["nombre"], c["lectura"]))
with open(K.SAL + "/a5_casos.jsonl", "w", encoding="utf-8") as fo:
    for c in C:
        fo.write(json.dumps(c, ensure_ascii=False) + "\n")
info = dict(hecho=K.ahora(), guion="a5_casos.py", casos=len(C), por_grupo={g: sum(1 for c in C if c["grupo"] == g) for g in orden},
            marcos={k: {s: repr(v[s]) for s in v} for k, v in MARCOS.items()}, marco_gemelo_sha256=SHA_MG, mapa_nav_sha256=mapa.sha(),
            huella="la del Summit (rt/geometria.HL, HW = %.4f, %.4f m: %.3f × %.3f m)" % (G.HL, G.HW, 2 * G.HL, 2 * G.HW))
K.guarda("a5_casos_info.json", info)
print(json.dumps(info, ensure_ascii=False, indent=1))
print("%-19s %-13s %-2s %-6s  d      l      θ     den | holgura izq / der | huella puesta en (d, l, θ)" % ("grupo", "nombre", "s", "lect."))
for c in C:
    print("%-19s %-13s %-2s %-6s %+.3f %+.3f %+6.1f %-3s | %s / %s | %s" % (c["grupo"], c["nombre"], c["sentido"], c["lectura"], c["est_d"], c["est_l"], c["est_theta"],
          "sí" if c["dentro_rango"] else "no", c["left_clearance"], c["right_clearance"], c["huella_summit_puesta_en"]))
