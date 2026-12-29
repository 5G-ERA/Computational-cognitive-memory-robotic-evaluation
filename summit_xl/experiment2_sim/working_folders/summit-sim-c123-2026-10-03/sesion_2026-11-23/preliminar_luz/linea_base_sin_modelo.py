#!/usr/bin/env python3
"""Linea base SIN modelo (23-nov-2026): ¿lleva la luz señal sobre cruzar / no cruzar con la regla de Renxi del 23-nov?
Umbral elegido SOLO en calibracion y aplicado una vez en prueba. No es C2.5 ni C3."""
import json
R = json.load(open("registros_preliminar_luz.json"))["registros"]
def punt(pos, cruzo): return (1 if pos else 0.5) if cruzo else (0 if pos else 1)
def media(regs, regla): return sum(punt(regla(r), r["referencia"]["cruzo"]) for r in regs) / len(regs)
cal = [r for r in R if r["particion"] == "calibracion"]; pru = [r for r in R if r["particion"] == "prueba"]
siempre = lambda r: True
res = {"siempre_positiva": {"calibracion": round(media(cal, siempre), 4), "prueba": round(media(pru, siempre), 4)}}
for campo in ("illum_b", "carpet_pct"):
    vals = sorted({r["observaciones"][campo] for r in cal if r["observaciones"][campo] is not None})
    mejor = max(vals, key=lambda u: (media(cal, lambda r, u=u: (r["observaciones"][campo] or 0) >= u), -u))
    regla = lambda r, u=mejor: (r["observaciones"][campo] or 0) >= u
    res["umbral_" + campo] = {"umbral": mejor, "calibracion": round(media(cal, regla), 4), "prueba": round(media(pru, regla), 4),
        "prueba_negativos_acertados": sum(1 for r in pru if not r["referencia"]["cruzo"] and not regla(r)),
        "prueba_negativos": sum(1 for r in pru if not r["referencia"]["cruzo"]),
        "prueba_cruces_frenados": sum(1 for r in pru if r["referencia"]["cruzo"] and not regla(r))}
res["n"] = {"calibracion": len(cal), "prueba": len(pru)}
json.dump(res, open("linea_base_sin_modelo.json", "w"), indent=1); print(json.dumps(res, indent=1))
print("\nno cruzaron, por particion (luz, suelo, sentido, meta2, result):")
for r in R:
    if not r["referencia"]["cruzo"]:
        o = r["observaciones"]; print(" ", r["particion"][:3], r["id"], o["illum_b"], o["carpet_pct"], r["sentido"], r["config"]["meta2"], r["referencia"]["result"])
