#!/usr/bin/env python3
"""Imprime, para el shell de corre_rt.sh, la política de un trabajo «RT_<política>__<trial_id>» y sus ficheros congelados.
congelado.json = {"politicas": {"C2": [rutas], "C2.5": [ruta], "C3": [rutas], "B1": []}, "runtime_config": ruta,
"rango": ruta, "ficheros": {ruta: sha256}}; si un sha no casa con el disco, no imprime nada útil y sale con error."""
import hashlib, json, os, shlex, sys

nombre, man = sys.argv[1], sys.argv[2]
pol = nombre.split("__")[0][3:].replace("C25", "C2.5")
M = json.load(open(man)); D = os.path.dirname(os.path.abspath(man))
ab = lambda r: r if os.path.isabs(r) else os.path.join(D, r)          # rutas relativas al manifiesto (valen en las dos máquinas)
malos = [r for r, s in M["ficheros"].items() if not os.path.exists(ab(r)) or hashlib.sha256(open(ab(r), "rb").read()).hexdigest() != s]
if malos or pol not in M["politicas"]:
    print("echo 'congelado.json no casa (%s) o política %s desconocida'; exit 3" % (malos, pol)); sys.exit(3)
print("POLITICA=%s; ARTEFACTOS=%s; RTCFG=%s; RANGO=%s" % (shlex.quote(pol), shlex.quote(" ".join(ab(r) for r in M["politicas"][pol])),
                                                         shlex.quote(ab(M["runtime_config"])), shlex.quote(ab(M["rango"]))))
