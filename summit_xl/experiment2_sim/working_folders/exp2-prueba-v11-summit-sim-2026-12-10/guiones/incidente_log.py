import json, sys
for l in open(sys.argv[1], errors="replace"):
    try: e = json.loads(l)
    except Exception: continue
    if any(x in str(e.get("lote", "")) for x in ("L06", "L07", "L08", "L25")) or e.get("evento") in ("PARA", "fin", "limpieza"):
        print(e.get("hora", "")[11:19], e.get("evento"), str(e.get("lote", ""))[-3:], {k: e[k] for k in ("intento", "bancos", "ensayos", "pasa", "senales", "sinc_fallida", "hz_min_banco") if k in e}, ("kill " + str(len(e.get("kill_INT", [])))) if e.get("evento") == "limpieza" else "")
