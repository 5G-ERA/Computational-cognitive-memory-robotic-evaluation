#!/usr/bin/env python3
"""Escribe EXCLUIDOS.md: cada intento del G1 fisico que no entra en eventos_G1_fisico.jsonl, con su motivo.
No lee desenlaces para decidir nada: el motivo de cada run listado aqui es de luz, de tipo de run o de acceso.
Uso: /usr/bin/python3 -I -B construye_excluidos.py EVENTOS.jsonl SALIDA.md"""
import glob, json, os, re, subprocess, sys
from collections import Counter

DOC = "/Users/adrianlendinezibanez/Documents"
REPO = DOC + "/Computational-cognitive-memory-robotic-evaluation"
incluidos = {json.loads(l)["run"] for l in open(sys.argv[1]) if json.loads(l)["run"]}

def lee(p):
    try:
        return json.load(open(p))
    except Exception:
        return None

def es_real(d):
    return isinstance(d, dict) and d.get("schema") == "g1_goto_run/v1" and d.get("sim_id") in (None, "") and d.get("env") != "sim"

filas, sim = [], Counter()
for p in sorted(glob.glob(REPO + "/dataset/2026*.json")):
    b = os.path.basename(p)
    if b.endswith("_end.json") or not re.match(r"^\d{8}_\d{6}_", b):
        continue
    d = lee(p)
    if d is None:
        filas.append((b, "main", "?", "?", "fichero ilegible (JSON roto); ademas, sesion sin luz registrada"))
        continue
    if not isinstance(d, dict) or d.get("schema") != "g1_goto_run/v1":
        continue
    if not es_real(d):
        sim[b[:8]] += 1
        continue
    if b in incluidos:
        continue
    arm = d.get("arm") or (d.get("env_g1") or {}).get("G1_ARM") or "-"
    fecha = b[:8]
    if fecha < "20260820":
        mot = ("sin luz registrada en el momento: el run no guarda illum_b ni etiqueta de luz, y ninguna bitacora o documento "
               "accesible de esa sesion la declara")
        if fecha in ("20260708", "20260724", "20260814"):
            mot += "; la ficha de la sesion es clasificacion: restringida y no se uso"
    elif b == "20260820_152541_ours_B.json":
        mot = "sin luz registrada: la nota del operador es la linea de plantilla «tu observación aquí» y el brazo SHAKE no dice luz"
    elif b in ("20260820_161324_ours_B.json", "20260820_161700_ours_A.json"):
        mot = "sin luz registrada para esta pierna: su nota no la dice y la sesion no hizo declaracion de sesion (brazo SHAKE/GATE)"
    elif b == "20260820_162001_ours_B.json":
        mot = "sin luz registrada y sin nota del operador: no esta en la bitacora (salio de A, aborto tras 4,2 m)"
    else:
        mot = "REVISAR: run real no incluido sin motivo asignado"
    filas.append((b, "main", d.get("label"), arm, mot))

RAMA = "origin/ensayo/door-gate-isaac"
r13 = subprocess.run(["git", "-C", REPO, "ls-tree", "-r", "--name-only", "origin/r1-session-2026-08-13"],
                     capture_output=True, text=True, check=True).stdout.split()
for f in sorted(x for x in r13 if re.match(r"^dataset/20260813_\d{6}_(ours|native)_[A-C]\.json$", x)):
    d = json.loads(subprocess.run(["git", "-C", REPO, "show", "origin/r1-session-2026-08-13:" + f],
                                  capture_output=True, text=True, check=True).stdout)
    if not es_real(d):
        sim["20260813 (rama)"] += 1
        continue
    filas.append((os.path.basename(f), "rama r1-session-2026-08-13", d.get("label"), d.get("arm") or "-",
                  "sin luz registrada en el momento: brazos SHAKEDOWN/REBASELINE, sin illum_b, sin bitacora de luz"))
r27 = subprocess.run(["git", "-C", REPO, "ls-tree", "-r", "--name-only", RAMA], capture_output=True, text=True, check=True).stdout.split()
for f in sorted(x for x in r27 if re.match(r"^dataset/2026082[6-9]_\d{6}_(ours|native)_[A-C]\.json$", x)):
    b = os.path.basename(f)
    if b in incluidos:
        continue
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs_rama_27ago", b)))
    if not es_real(d):
        sim[b[:8] + " (rama)"] += 1
        continue
    mot = ("no es un intento: arranco en A con destino A y no se movio (path 0,0 m, 0,21 s)" if b == "20260827_162120_ours_A.json"
           else "REVISAR")
    filas.append((b, "rama ensayo/door-gate-isaac", d.get("label"), d.get("arm") or "-", mot))

with open(sys.argv[2], "w") as o:
    o.write("# Intentos del G1 físico que no entran · tabla del Experimento 2 (A3/A5)\n\n")
    o.write("Cada intento que no está en `eventos_G1_fisico.jsonl`, con su motivo. Los motivos de los runs de la primera tabla son de luz, "
            "de tipo de run o de acceso; ninguno sale de mirar el desenlace. Generado por `trabajo/construye_excluidos.py`; "
            "la segunda parte está escrita a mano desde las notas, las bitácoras y las fichas que cita.\n\n")
    o.write("## 1. Runs reales en disco (copia local del repositorio de evaluación y sus ramas), uno por uno\n\n")
    o.write("| run | origen | destino | brazo | motivo |\n|---|---|---|---|---|\n")
    for b, orig, lab, arm, mot in filas:
        o.write("| `%s` | %s | %s | %s | %s |\n" % (b, orig, lab, arm, mot))
    o.write("\nTotal de runs reales listados aquí: %d.\n\n" % len(filas))
    o.write("## 2. Runs del gemelo (simulados), por fecha\n\nNo son intentos del G1 físico (§1 del plan: «simulated runs»). "
            "Se cuentan, no se listan.\n\n| fecha | runs del gemelo |\n|---|---|\n")
    for k, v in sorted(sim.items()):
        o.write("| %s | %d |\n" % (k, v))
    o.write("\n")
print("filas", len(filas), "| gemelo", sum(sim.values()))
