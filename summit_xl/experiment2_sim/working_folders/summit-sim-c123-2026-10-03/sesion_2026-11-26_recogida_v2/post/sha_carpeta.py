#!/usr/bin/env python3
"""Sha de una carpeta con la MISMA regla que sella_rc.py (sha256 de la lista «sha de cada fichero  ruta relativa»),
SIN escribir nada y SIN imprimir rutas ni contenido: sólo número de ficheros, bytes y el sha. Sirve para comprobar
que la copia al Mac de una carpeta cerrada es idéntica a la sellada en la máquina.
  python3 sha_carpeta.py CARPETA [CARPETA ...]
"""
import hashlib, json, os, sys
for d in sys.argv[1:]:
    d = os.path.abspath(d); L = []; nb = 0
    for raiz, dirs, fichs in os.walk(d):
        dirs.sort()
        for f in sorted(fichs):
            p = os.path.join(raiz, f); h = hashlib.sha256()
            with open(p, "rb") as x:
                for b in iter(lambda: x.read(1 << 20), b""):
                    h.update(b)
            nb += os.path.getsize(p); L.append("%s  %s" % (h.hexdigest(), os.path.relpath(p, d)))
    txt = "\n".join(L) + "\n"
    print(json.dumps(dict(n=len(L), bytes=nb, sha256=hashlib.sha256(txt.encode()).hexdigest())))
