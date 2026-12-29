#!/usr/bin/env python3
"""Lista, SIN cargar la imagen ni conectarse al robot, qué controladores de Nav2 lleva la imagen Docker de navegación
del robot (registry.robotnik.ws/production/nav2:humble-0.1.2-rc01) dentro de la copia de disco del 2-sep-2026.
Sólo mira NOMBRES de fichero y el listado de paquetes (var/lib/dpkg/status: nombre y versión). Una pasada por el tar."""
import json, re, sys, tarfile
TAR = sys.argv[1]; IMG = "nav2:humble-0.1.2-rc01"
PAT = re.compile(r"(libdwb_|dwb_critics|pure_pursuit|mppi|teb_local|rotation_shim|libnav2_.*controller|share/nav2_bt_navigator/behavior_trees/|nav2_bringup/params)", re.I)
with tarfile.open(TAR, "r") as t:
    man = json.load(t.extractfile("manifest.json"))
capas = [e["Layers"] for e in man if any(IMG in (r or "") for r in (e.get("RepoTags") or []))][0]
print("imagen", IMG, "·", len(capas), "capas")
vistos = set(); paquetes = {}
with tarfile.open(TAR, "r|") as t:
    for m in t:
        if m.name not in capas:
            continue
        f = t.extractfile(m)
        try:
            with tarfile.open(fileobj=f, mode="r|*") as c:
                for x in c:
                    if PAT.search(x.name) and x.name not in vistos:
                        vistos.add(x.name)
                    if x.name.endswith("var/lib/dpkg/status") and x.isfile():
                        txt = c.extractfile(x).read().decode("utf-8", "replace"); paquetes = {}
                        for blo in txt.split("\n\n"):
                            mm = re.search(r"^Package: (\S+)", blo, re.M); vv = re.search(r"^Version: (\S+)", blo, re.M); ss = re.search(r"^Status: (.*)", blo, re.M)
                            if mm and re.search(r"nav2|dwb|teb|navigation2|pursuit|mppi|costmap", mm.group(1)):
                                paquetes[mm.group(1)] = (vv.group(1) if vv else "?", ss.group(1) if ss else "?")
        except Exception as e:
            print("capa", m.name, "no legible:", e)
print("\n== paquetes dpkg de la imagen (última capa que trae var/lib/dpkg/status) que casan con nav2|dwb|teb|pursuit|mppi|costmap:")
for k in sorted(paquetes): print("  ", k, *paquetes[k])
print("\n== ficheros que casan (bibliotecas de controladores, árboles de comportamiento, parámetros de ejemplo):")
for n in sorted(vistos): print("  ", n)
