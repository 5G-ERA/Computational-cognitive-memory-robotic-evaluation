#!/usr/bin/python3
"""Escribe las DOS plantillas de sistema de la frontera del G1 REAL a partir de las de la frontera del G1 en el gemelo, con
UNA sustitución EXACTA y contada en cada una, y el diff. BORRADOR: la frase nueva la aprueban las personas.
La clase sigue siendo S3 y las plantillas de usuario NO cambian (se usan las del brazo, tal cual). No toca la maquinaria.
Las plantillas de frontera son idénticas en los dos brazos (mismo sha256): se parte de las del brazo Kimi y se comprueba.
    /usr/bin/python3 -I -B haz_plantillas_g1real.py     (falla si la sustitución no casa exactamente una vez)
"""
import difflib
import hashlib
import sys
from pathlib import Path

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
AG = Path("/Users/adrianlendinezibanez/Documents/_agentes")
BRAZOS = {"kimi": AG / "exp2-g1-ronda3-2026-12-03/maquinaria/plantillas",
          "claude-opus-cc": AG / "exp2-otros-llm-2026-12-13/claude-opus-cc/maquinaria/plantillas"}
SALIDA = AQUI / "plantillas_g1real"
ROBOT_GEMELO = "The robot is a Unitree G1 in a Gazebo twin of the laboratory (class S3)."
ROBOT_REAL = "The robot is a Unitree G1 in the laboratory (class S3)."          # BORRADOR: ninguna palabra nueva, sólo se quita «a Gazebo twin of»
CAMBIOS = {"c3_frontera_sistema.txt": ("c3_frontera_g1real_sistema.txt", [(ROBOT_GEMELO, ROBOT_REAL, 1)]),
           "c2_frontera_sistema.txt": ("c2_frontera_g1real_sistema.txt", [(ROBOT_GEMELO, ROBOT_REAL, 1)])}
SIN_CAMBIO = ("c3_frontera_usuario.txt", "c2_frontera_usuario.txt")


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    diff, filas = [], []
    for origen in SIN_CAMBIO:
        b = (BRAZOS["kimi"] / origen).read_bytes()
        if sha((BRAZOS["claude-opus-cc"] / origen).read_bytes()) != sha(b):
            sys.exit("PARA: %s no es igual en los dos brazos" % origen)
        for resto in ("Gazebo", "twin", "simulat"):
            if resto in b.decode("utf-8"):
                sys.exit("PARA: %s (que no se cambia) dice %r" % (origen, resto))
        filas.append((origen + " (del brazo, SIN cambio)", sha(b), origen, sha(b), 0))
    for origen, (destino, cambios) in CAMBIOS.items():
        b = (BRAZOS["kimi"] / origen).read_bytes()
        if sha((BRAZOS["claude-opus-cc"] / origen).read_bytes()) != sha(b):
            sys.exit("PARA: %s no es igual en los dos brazos" % origen)
        t = b.decode("utf-8")
        nuevo = t
        for viejo, puesto, veces in cambios:
            if nuevo.count(viejo) != veces:
                sys.exit("PARA: en %s, %r aparece %d veces y se esperaban %d" % (origen, viejo[:50], nuevo.count(viejo), veces))
            nuevo = nuevo.replace(viejo, puesto)
        for resto in ("Gazebo", "twin", "simulat"):
            if resto in nuevo:
                sys.exit("PARA: en %s queda %r tras el cambio" % (destino, resto))
        SALIDA.mkdir(exist_ok=True)
        f = SALIDA / destino
        if f.exists() and f.read_bytes() != nuevo.encode("utf-8"):
            sys.exit("PARA: %s ya existe y es distinto: no se pisa (bórralo a mano si es lo que quieres)" % f)
        f.write_bytes(nuevo.encode("utf-8"))
        filas.append((destino, sha(nuevo.encode("utf-8")), origen, sha(b), len(cambios)))
        diff += list(difflib.unified_diff(t.splitlines(), nuevo.splitlines(), "G1 en el gemelo · " + origen, "G1 real · " + destino,
                                          lineterm="", n=0))
        diff.append("")
    (AQUI / "DIFF_FRONTERA_GEMELO_REAL.diff").write_text("\n".join(diff) + "\n", encoding="utf-8")
    (AQUI / "SHA256_PLANTILLAS_G1REAL.txt").write_text(
        "".join("%s  %s   (de %s %s, %d cambios)\n" % (h, d, o, ho[:16], n) for d, h, o, ho, n in filas), encoding="utf-8")
    for d, h, o, ho, n in filas:
        print("%s  %s  ← %s (%d cambios)" % (h[:16], d, o, n))
    print("diff: %d líneas cambiadas" % sum(1 for l in diff if l[:1] in "+-" and l[:3] not in ("+++", "---")))


if __name__ == "__main__":
    main()
