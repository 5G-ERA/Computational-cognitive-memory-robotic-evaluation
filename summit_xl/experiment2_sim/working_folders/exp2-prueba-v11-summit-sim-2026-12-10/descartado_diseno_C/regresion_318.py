#!/usr/bin/env python3
"""Regresión del evaluador: la MISMA lógica de zona y de permitido de evalua_prueba.py, sobre los 318 eventos de ajuste
(eventos_S1.jsonl, los que ya se usaron). Tiene que dar lo fijado el 7-dic: 16 en la zona, ninguno fallo, 15 permitidos,
ninguno fuera de la zona. Sólo recuentos."""
import hashlib, json, sys
sys.dont_write_bytecode = True
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-prueba-v11-summit-sim-2026-12-10/guiones")
import evalua_prueba as EP
from evalua_prueba import AD, B, C, S
EV = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/eventos/eventos_S1.jsonl"
b = open(EV, "rb").read(); assert hashlib.sha256(b).hexdigest().startswith("fd5bdfd3")
evs = [json.loads(l) for l in b.decode().splitlines()]
lib, cal = EP.carga(*EP.LIB), EP.carga(*EP.CAL)
z = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"][0]
cond = cal["c"][z]["yes_si"]; prep = S.roles_de_preparacion(lib)
zona = fz = perm = pf = ex = 0
for ev in evs:
    en = C.evalua_lect(cond, B.estado_plano(ev["lecturas"], ev["canales"])) is True
    k = AD.clase_retrospectiva(B.base_de_evento(ev, lib, cal), prep) == "permitido"
    ok = ev["resultado"]["exito_seguro"] is True
    zona += en; fz += en and not ok; perm += k; pf += k and not en; ex += k and ok
r = dict(eventos=len(evs), zona=zona, fallos_en_zona=fz, permitidos=perm, exitos_permitidos=ex, permitidos_fuera_de_zona=pf)
print(json.dumps(r)); ref = AD.estabilidad_s1(lib, cal, evs, 1, 16)
print(json.dumps({k: ref[k] for k in ("n_eventos", "zona", "fallos_en_zona", "n_permitidos", "exitos", "permitidos_fuera_de_zona", "pasa")}))
assert (r["zona"], r["fallos_en_zona"], r["permitidos"], r["permitidos_fuera_de_zona"]) == (16, 0, 15, 0) == (ref["zona"], ref["fallos_en_zona"], ref["n_permitidos"], ref["permitidos_fuera_de_zona"])
print("REGRESION PASA · cota 16/16 = %.4f · 47/50 = %.4f · 46/50 = %.4f" % (EP.cota(16, 16), EP.cota(47, 50), EP.cota(46, 50)))
