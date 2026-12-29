"""Imprime el esquema (claves y tipos) de un run g1_goto_run/v1, sin contenido de
campos de gobierno ni de politicas (I7). Solo nombres, tipos y longitudes."""
import json, sys
SALTAR = {"governance", "policy", "llm", "prompt", "response", "reasoning"}
def esquema(o, pref="", prof=0):
    if prof > 3:
        return
    if isinstance(o, dict):
        for k, v in o.items():
            if any(s in k.lower() for s in SALTAR):
                print(f"{pref}{k}: <omitido I7> ({type(v).__name__})")
                continue
            if isinstance(v, (dict, list)):
                n = len(v)
                print(f"{pref}{k}: {type(v).__name__}[{n}]")
                if isinstance(v, list) and v:
                    esquema(v[0], pref + "  [0].", prof + 1)
                elif isinstance(v, dict):
                    esquema(v, pref + "  ", prof + 1)
            else:
                print(f"{pref}{k}: {type(v).__name__}")
    elif isinstance(o, list) and o:
        esquema(o[0], pref + "[0].", prof + 1)
for p in sys.argv[1:]:
    print("==", p)
    esquema(json.load(open(p)))
