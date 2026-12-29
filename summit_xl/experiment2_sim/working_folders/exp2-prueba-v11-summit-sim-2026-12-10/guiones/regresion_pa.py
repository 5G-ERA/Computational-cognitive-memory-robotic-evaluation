#!/usr/bin/env python3
"""Regresión del evaluador evalua_pa.py con los 318 de AJUSTE (ya usados; no son la prueba). Sólo recuentos.
 (a) la lógica de zona y de permitido reproduce lo fijado el 7-dic: 16 en la zona, 0 fallos, 15 permitidos, 0 fuera;
 (b) evento() sobre los registros etiquetados originales de D2-A reproduce, campo a campo, los 318 eventos de eventos_S1.jsonl;
 (c) el camino entero (plan, bloques, primeros 50, regla, exclusiones, sin registro) con datos SINTÉTICOS hechos de esos
     registros repetidos, con 0, 3 y 4 fallos plantados, un excluido en la zona, uno sin estado y uno sin registro."""
import collections, hashlib, json, os, subprocess, sys
sys.dont_write_bytecode = True
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, AQUI)
import evalua_pa as EP
from evalua_pa import AD, B, C, S
AG = "/Users/adrianlendinezibanez/Documents/_agentes"
EV = AG + "/exp2-g1-ronda3-2026-12-03/eventos/eventos_S1.jsonl"
CR = AG + "/exp2-g1-fase11-calibracion-2026-12-01/fuentes/registros_D2-A.rc.jsonl"
b = open(EV, "rb").read(); assert hashlib.sha256(b).hexdigest().startswith("fd5bdfd3")
evs = [json.loads(l) for l in b.decode().splitlines()]
lib, cal = EP.carga(*EP.LIB), EP.carga(*EP.CAL)
z = [m["nombre"] for m in lib["meta_parametros"] if m.get("puesto_por") == "model"][0]
cond = cal["c"][z]["yes_si"]; prep = S.roles_de_preparacion(lib)
def en_zona(ev): return C.evalua_lect(cond, B.estado_plano(ev["lecturas"], ev["canales"])) is True
# (a)
zona = fz = perm = pf = 0
for ev in evs:
    en = en_zona(ev); k = AD.clase_retrospectiva(B.base_de_evento(ev, lib, cal), prep) == "permitido"; ok = ev["resultado"]["exito_seguro"] is True
    zona += en; fz += en and not ok; perm += k; pf += k and not en
ref = AD.estabilidad_s1(lib, cal, evs, 1, 16)
assert (zona, fz, perm, pf) == (16, 0, 15, 0) == (ref["zona"], ref["fallos_en_zona"], ref["n_permitidos"], ref["permitidos_fuera_de_zona"])
print("(a) PASA · zona %d, fallos en zona %d, permitidos %d, permitidos fuera %d" % (zona, fz, perm, pf))
# (b)
crudos = [json.loads(l) for l in open(CR)]
assert len(crudos) == 318 and all(EP.tiene_estado(r) and not r.get("excluido") for r in crudos)
def clave(ev): return json.dumps({k: ev[k] for k in ("lecturas", "canales", "resultado")}, sort_keys=True)
mios = collections.Counter(clave(EP.evento(r)) for r in crudos); suyos = collections.Counter(clave(e) for e in evs)
assert mios == suyos, "evento() no reproduce eventos_S1.jsonl: %d distintos" % sum((mios - suyos).values())
print("(b) PASA · evento() reproduce los 318 eventos campo a campo (lecturas, canales y resultado)")
# (c)
D = os.path.join(os.path.dirname(AQUI), "salida", "sintetico"); os.makedirs(D, exist_ok=True)
for caso, nf in (("sin_fallos", 0), ("tres_fallos", 3), ("cuatro_fallos", 4)):
    rows = []; n = 0; izona = []
    for rep in range(4):
        for r in crudos:
            q = dict(r); q["trial_id"] = "PA11_%04d" % n; q["fase"] = "PA11"
            if en_zona(EP.evento(r)): izona.append(len(rows))
            rows.append(q); n += 1
    total = 1320                                              # 11 bloques de 120; los 48 últimos «sin registro»
    for i in izona[:nf]: rows[i]["success_label"] = False; rows[i]["failure_category"] = 6
    rows[izona[5]]["excluido"] = True; rows[izona[5]]["failure_category"] = 10          # excluido en la zona, antes del último
    rows[3]["robot_estimated_position_values"] = None                                  # sin estado
    quita = rows[izona[2] + 1]["trial_id"]; rows = [r for r in rows if r["trial_id"] != quita]   # sin registro
    plan = {"bloques": [{"bloque": b + 1, "gpuedge": ["PA11_%04d" % i for i in range(120 * b, 120 * b + 40) if i < total],
                         "a6000": ["PA11_%04d" % i for i in range(120 * b + 40, 120 * b + 119) if i < total],
                         "infactibles": ["PA11_%04d" % (120 * b + 119)], "fuera_de_region": []} for b in range(40)]}
    rows = [r for r in rows if int(r["trial_id"][5:]) % 120 != 119]                    # las «infactibles» no se lanzan
    fp, f1, f2 = D + "/plan_%s.json" % caso, D + "/a_%s.rc.jsonl" % caso, D + "/b_%s.rc.jsonl" % caso
    json.dump(plan, open(fp, "w")); open(f1, "w").write("".join(json.dumps(r) + "\n" for r in rows[1::2])); open(f2, "w").write("".join(json.dumps(r) + "\n" for r in rows[0::2]))
    for modo in ("zona", "evalua"):
        p = subprocess.run([sys.executable, "-I", "-B", os.path.join(AQUI, "evalua_pa.py"), modo, "11", fp, "-", f1, f2], capture_output=True, text=True)
        assert p.returncode == 0, p.stderr.strip().splitlines()[-1]
        R = json.loads(p.stdout)
        if modo == "zona":
            assert "principal_primeros_en_la_zona" not in R and "descriptivo" not in R and "exitos" not in p.stdout, "el modo zona enseña desenlaces"
    P = R["principal_primeros_en_la_zona"]; Sn = R["sensibilidad_excluidos_en_la_zona_como_fallos"]
    print("(c) %s · lanzados %d, sin registro %d, sin estado %d, excluidos %d (en la zona %d), en la zona %d · n %d, fallos %d, cota %.4f, pasa %s · sensibilidad n %d, cota %.4f"
          % (caso, R["ensayos_lanzados"], R["sin_registro"], R["sin_estado"], R["excluidos_por_el_etiquetado"], R["excluidos_con_estado_en_la_zona"],
             R["eventos_en_la_zona"], P["n"], P["fallos"], P["cota_wilson_una_cola_95"], P["pasa"], Sn["n"], Sn["cota_wilson_una_cola_95"]))
    assert P["n"] == 50 and P["pasa"] == (nf <= 3) and Sn["excluidos_en_la_zona_antes_del_ultimo"] == 1
p = subprocess.run([sys.executable, "-I", "-B", os.path.join(AQUI, "evalua_pa.py"), "evalua", "3", fp, "-", f1, f2], capture_output=True, text=True)
assert p.returncode != 0; print("(c) con registros fuera de los bloques declarados se niega:", p.stderr.strip().splitlines()[-1][:90])
print("REGRESION PASA")
