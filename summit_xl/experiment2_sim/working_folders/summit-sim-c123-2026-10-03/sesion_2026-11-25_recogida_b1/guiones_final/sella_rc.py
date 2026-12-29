#!/usr/bin/env python3
"""Sella una carpeta en reposo (REVISION_PLAN obligatorio 3 y recomendado 6) · 25-nov-2026.

Calcula el sha de la carpeta SIN imprimir nada de su contenido: sha256 de la lista ordenada «sha256 de cada fichero +
ruta relativa», escribe esa lista en <carpeta>.sha256-manifiesto (fuera de la carpeta) y deja la carpeta sólo lectura
(chmod -R a-w). Imprime sólo: número de ficheros, bytes y el sha de la carpeta.

  python3 sella_rc.py CARPETA [--sin-chmod]
"""
import hashlib, json, os, stat, sys

d = os.path.abspath(sys.argv[1]); L = []; nb = 0
for raiz, dirs, fichs in os.walk(d):
    dirs.sort()
    for f in sorted(fichs):
        p = os.path.join(raiz, f); h = hashlib.sha256()
        with open(p, "rb") as x:
            for b in iter(lambda: x.read(1 << 20), b""):
                h.update(b)
        nb += os.path.getsize(p); L.append("%s  %s" % (h.hexdigest(), os.path.relpath(p, d)))
txt = "\n".join(L) + "\n"
open(d.rstrip("/") + ".sha256-manifiesto", "w").write(txt)
if "--sin-chmod" not in sys.argv:
    for raiz, dirs, fichs in os.walk(d, topdown=False):
        for f in fichs + dirs:
            p = os.path.join(raiz, f)
            if not os.path.islink(p):
                os.chmod(p, os.stat(p).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
    os.chmod(d, os.stat(d).st_mode & ~(stat.S_IWUSR | stat.S_IWGRP | stat.S_IWOTH))
print(json.dumps(dict(carpeta=os.path.basename(d), ficheros=len(L), bytes=nb, sha256=hashlib.sha256(txt.encode()).hexdigest())))
