"""Structure only: key names, types, counts. Never values of the frozen files, never event rows."""
import json, sys, collections
sys.path.insert(0, "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria/comun")
import entradas as E

B = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03"
ev = [json.loads(l) for l in open(B + "/eventos/" + E.EVENTOS["S1"][0], encoding="utf-8") if l.strip()]
print("S1 events:", len(ev))


def esquema(objs, pref=""):
    keys = collections.Counter()
    tipos = collections.defaultdict(collections.Counter)
    for o in objs:
        if isinstance(o, dict):
            for k, v in o.items():
                keys[k] += 1
                tipos[k][type(v).__name__] += 1
    for k in sorted(keys):
        print("  %s%s: n=%d types=%s" % (pref, k, keys[k], dict(tipos[k])))
    return keys


k = esquema(ev)
for sub in ("resultado", "lecturas", "canales", "procedencia"):
    if sub in k:
        print(" sub", sub)
        esquema([e.get(sub) for e in ev], sub + ".")

lib = json.load(open(B + "/maquinaria/tandas/congeladas/liberacion_v2.json", encoding="utf-8"))
cal = json.load(open(B + "/maquinaria/tandas/congeladas/calibracion_S1.json", encoding="utf-8"))
print("lib top keys:", sorted(lib))
print("lib meta_parametros:", len(lib["meta_parametros"]), "keys", sorted({kk for m in lib["meta_parametros"] for kk in m}))
print("  puesto_por counts:", collections.Counter(m["puesto_por"] for m in lib["meta_parametros"]))
print("  v1 names present (bool):", all(any(m["nombre"] == v["nombre"] for m in lib["meta_parametros"]) for v in E.LIBERACION_V1["meta_parametros"]))
print("lib roles:", len(lib["roles"]), "keys", sorted({kk for r in lib["roles"] for kk in r}))
print("  crossing role present:", any(r["nombre"] == E.ROL_CRUCE for r in lib["roles"]))
print("  roles with completo_si not None:", sum(r.get("completo_si") is not None for r in lib["roles"]))
print("lib relaciones:", len(lib["relaciones"]), "keys", sorted({kk for r in lib["relaciones"] for kk in r}) if lib["relaciones"] and isinstance(lib["relaciones"][0], dict) else type(lib["relaciones"][0]).__name__ if lib["relaciones"] else None)
print("cal top keys:", sorted(cal))
print("cal clase == S1:", cal.get("clase") == "S1")
print("cal c entries:", len(cal["c"]), "each keys", sorted({kk for v in cal["c"].values() for kk in v}))
print("cal A entries:", len(cal["A"]), "keys", sorted({kk for a in cal["A"] for kk in a}))
print("  A has crossing:", any(a["rol"] == E.ROL_CRUCE for a in cal["A"]))
