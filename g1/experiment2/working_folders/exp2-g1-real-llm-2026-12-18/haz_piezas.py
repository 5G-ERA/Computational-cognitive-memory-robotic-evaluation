#!/usr/bin/python3
"""Escribe PIEZAS_SHA256.txt: las piezas CONGELADAS que el conductor del G1 real importa (sin tocar) y los ficheros nuevos de
esta carpeta. De las liberaciones y calibraciones congeladas sólo la huella (no se abren).   /usr/bin/python3 -I -B haz_piezas.py"""
import hashlib
import time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
AG = AQUI.parent
BR = {"kimi": AG / "exp2-g1-ronda3-2026-12-03/maquinaria", "claude-opus-cc": AG / "exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria",
      "gpt-luna-codex": AG / "exp2-otros-llm-2026-12-13/gpt-luna-codex/maquinaria"}
CONG = ["runtime/despliegue_r3/fase13c_g1sim.py", "runtime/despliegue_r3/ses/runtime/rt/supervisor.py",
        "runtime/despliegue_r3/ses/runtime/rt/politicas_r3.py", "runtime/despliegue_r3/ses/runtime/rt/politicas.py",
        "runtime/despliegue_r3/ses/runtime/rt/relevo.py", "runtime/despliegue_r3/ses/runtime/rt/config.py",
        "runtime/despliegue_r3/ses/runtime/rt/huella_g1.py", "runtime/despliegue_r3/ses/runtime/rt/geometria.py",
        "runtime/despliegue_r3/g1/planta_g1_gemelo.py", "runtime/despliegue_r3/g1/marco_g1.py", "comun/atribucion.py",
        "comun/entradas.py", "comun/base.py", "plantillas/construye.py", "plantillas/comprueba_mensajes.py",
        "plantillas/c3_frontera_sistema.txt", "plantillas/c3_frontera_usuario.txt", "plantillas/c2_frontera_sistema.txt",
        "plantillas/c2_frontera_usuario.txt", "relevo/relevo_mac.py", "relevo/mantle_r3.py", "relevo/cli_r3.py",
        "relevo/cli/config_cli_claude-opus-cc.json", "relevo/cli/config_cli_gpt-luna-codex.json",
        "tandas/congeladas/liberacion_v2.json", "tandas/congeladas/calibracion_S3.json"]
OTRAS = [AG / "exp2-g1-calibracion-mapa-2026-11-29/calibracion_mapa_g1.json",
         AG / "exp2-g1-gemelo-lazo-2026-11-30/b_lazo/parche_decision.diff"]
FUERA = ("corrida_", "__pycache__", "PIEZAS_SHA256.txt", "/relevo_real/", "/tmp/", "/versiones/", "/resultados_")   # tmp/: guiones de edición de un solo uso


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


L = ["PIEZAS · G1 real con modelo en línea · %s" % time.strftime("%Y-%m-%d %H:%M:%S %Z"), "",
     "A. CONGELADAS, importadas por ruta y sin tocar (sha256 · 12 primeras cifras · ruta bajo maquinaria/ de cada brazo)",
     "%-14s %-14s %-14s %s" % ("kimi", "claude-opus-cc", "gpt-luna-codex", "pieza")]
for c in CONG:
    h = [sha(BR[b] / c) if (BR[b] / c).is_file() else "(no está)" for b in BR]
    L.append("%-14s %-14s %-14s %s%s" % (h[0][:12], h[1][:12], h[2][:12], c, "" if len(set(h)) == 1 else "   ← distinta por brazo"))
L += ["", "B. Otras piezas ajenas a esta carpeta que se usan sin tocar"]
L += ["%s  %s" % (sha(p)[:12], str(p).replace(str(AG), "_agentes")) for p in OTRAS]
L += ["", "C. NUEVO, todo en esta carpeta (sha256 entero)"]
for p in sorted(AQUI.rglob("*")):
    s = str(p)
    if p.is_file() and not any(x in s for x in FUERA):
        L.append("%s  %s" % (sha(p), p.relative_to(AQUI)))
L += ["", "D. Copias de ANTES de la revisión en contra del 18-dic (versiones/; sha256 entero)"]
L += ["%s  %s" % (sha(q), q.relative_to(AQUI)) for q in sorted((AQUI / "versiones").glob("*")) if q.is_file()]
(AQUI / "PIEZAS_SHA256.txt").write_text("\n".join(L) + "\n", encoding="utf-8")
iC, iD = L.index("C. NUEVO, todo en esta carpeta (sha256 entero)"), L.index("D. Copias de ANTES de la revisión en contra del 18-dic (versiones/; sha256 entero)")
print("\n".join(L[:36])); print("… %d ficheros nuevos · %d copias de antes" % (iD - iC - 2, len(L) - iD - 1))
