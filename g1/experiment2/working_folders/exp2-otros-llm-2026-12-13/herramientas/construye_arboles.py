#!/usr/bin/env python3
"""Copia el CÓDIGO de la maquinaria de la ronda 3 (exp2-g1-ronda3-2026-12-03/maquinaria) a <aquí>/<alias>/maquinaria, para
cada alias, sin ninguna salida de Kimi: ni tandas/real, tandas/congeladas, tandas/apartadas*, relevo/real, ni plantillas/muestras,
ni los seco/ y RESULTADO de las pruebas, ni la liberación v2, la calibración S3, el acta y el MANIFIESTO del despliegue de
Kimi. Lista explícita (no una copia recursiva con exclusiones): lo que no está aquí, no se copia. copy2 (modo y fecha).
Sólo lee para copiar; no abre nada para mostrarlo. Uso: construye_arboles.py ALIAS..."""
import os, shutil, sys
from pathlib import Path
ORIG = Path("/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-ronda3-2026-12-03/maquinaria")
AQUI = Path(__file__).resolve().parent.parent
FICHEROS = ["CONTRATO_INTERFACES.md",
            "relevo/mantle_r3.py", "relevo/relevo_mac.py", "relevo/AUTORIZACION_RELEVO_PLANTILLA.txt",
            "tandas/lanza_tanda_c3.py",
            "runtime/analiza_r3.py", "runtime/repite.py", "runtime/relevo_falso.py", "runtime/genera_condiciones_r3.py",
            "runtime/genera_rejilla_objetivo.py", "runtime/condiciones/condiciones_ronda3_lhs.json",
            "pruebas/relevo/ensayo_relevo.py", "pruebas/relevo/servidor_falso_relevo.py",
            "pruebas/runtime/prueba_runtime_r3.py", "pruebas/comun/prueba_comun.py"]
CARPETAS_PLANAS = {"comun": (".py", ".json"), "plantillas": (".py", ".txt", ".md")}      # sólo el primer nivel
DESPLIEGUE = "runtime/despliegue_r3"
FUERA_DESPLIEGUE = {"liberacion_v2.json", "calibracion_S3.json", "ACTA_R3.json", "MANIFIESTO.txt", "__pycache__", "salidas",
                    "relevo"}


def copia(src, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        sys.exit("ya existe %s" % dst)
    shutil.copy2(src, dst)


def main():
    for alias in sys.argv[1:]:
        M = AQUI / alias / "maquinaria"
        if M.exists():
            sys.exit("ya existe %s" % M)
        n = 0
        for rel in FICHEROS:
            copia(ORIG / rel, M / rel); n += 1
        for c, ext in CARPETAS_PLANAS.items():
            for p in sorted((ORIG / c).iterdir()):
                if p.is_file() and p.suffix in ext:
                    copia(p, M / c / p.name); n += 1
        for d, sub, fs in os.walk(ORIG / DESPLIEGUE):
            sub[:] = sorted(s for s in sub if s not in FUERA_DESPLIEGUE)
            for f in sorted(fs):
                if f in FUERA_DESPLIEGUE:
                    continue
                p = Path(d) / f
                copia(p, M / p.relative_to(ORIG)); n += 1
        print("%s: %d ficheros copiados a %s" % (alias, n, M))


if __name__ == "__main__":
    main()
