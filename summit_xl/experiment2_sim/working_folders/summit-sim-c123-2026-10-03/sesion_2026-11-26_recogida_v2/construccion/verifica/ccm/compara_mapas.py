"""Compara dos JSON del mapa (o contexto o libro) del constructor y del verificador. Lista todas las hojas distintas;
sólo imprime la ruta de la clave y si el valor es una ruta de disco o una hora."""
import json, sys, re
def hojas(x, p=""):
    if isinstance(x, dict):
        for k in sorted(x): yield from hojas(x[k], p + "/" + k)
    elif isinstance(x, list):
        for i, v in enumerate(x): yield from hojas(v, p + "[%d]" % i)
    else: yield p, x
a = dict(hojas(json.load(open(sys.argv[1])))); b = dict(hojas(json.load(open(sys.argv[2]))))
hora = re.compile(r"^\d{4}-\d\d-\d\d[ T]\d\d:\d\d")
dif = []
for k in sorted(set(a) | set(b)):
    va, vb = a.get(k, "<falta>"), b.get(k, "<falta>")
    if va == vb: continue
    s = str(va) + str(vb)
    tipo = "ruta" if "/Users/" in s else ("hora" if hora.match(str(va)) and hora.match(str(vb)) else "OTRO")
    if tipo == "ruta" and str(va).replace("/construccion/", "/construccion/verifica/") != str(vb) and "sha" not in k: tipo = "ruta*"
    dif.append((tipo, k))
print(json.dumps({"hojas": len(a), "iguales": len(a) - len(dif), "distintas": [d for d in dif]}, ensure_ascii=False))
