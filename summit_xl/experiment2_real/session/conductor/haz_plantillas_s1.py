#!/usr/bin/python3
"""Escribe las CUATRO plantillas de frontera de la clase S1 (Summit XL) a partir de las de la frontera de S3 (G1), con
sustituciones EXACTAS y contadas, y el diff «frontera S3 ↔ frontera S1». No toca la maquinaria: sólo lee sus plantillas.
Las plantillas de frontera son idénticas en los dos brazos (mismo sha256): se parte de las del brazo Kimi y se comprueba.
    /usr/bin/python3 -B -E haz_plantillas_s1.py            (falla si una sustitución no casa exactamente las veces dichas)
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
SALIDA = AQUI / "plantillas_s1"

ROBOT_S3 = "The robot is a Unitree G1 in a Gazebo twin of the laboratory (class S3)."
ROBOT_S1 = "The robot is a Summit XL in the laboratory (class S1)."
# fichero de S3 → (fichero de S1, [(texto de S3, texto de S1, veces)])
CAMBIOS = {
    "c3_frontera_sistema.txt": ("c3_frontera_s1_sistema.txt", [
        (ROBOT_S3, ROBOT_S1, 1),
        ("its localisation covariance is the declared one, and its clearances are recomputed at that pose;",
         "its localisation covariance is that of the current state, its clearances are recomputed at that pose, and "
         "laser_min_m has no value there;", 1)]),
    "c3_frontera_usuario.txt": ("c3_frontera_s1_usuario.txt", [
        ("Calibration of class S3 in force", "Calibration of class S1 in force", 1),
        ("Variables of class S3:", "Variables of class S1:", 1)]),
    "c2_frontera_sistema.txt": ("c2_frontera_s1_sistema.txt", [
        (ROBOT_S3, ROBOT_S1, 1),
        ("the labelled events of class S1 and of class S3, in one table; the distinctions that people defined; what people "
         "declared about each class and about the capabilities of each body;",
         "the labelled events of class S1, in one table; the distinctions that people defined; what people declared about "
         "the class and about the capabilities of its body;", 1)]),
    "c2_frontera_usuario.txt": ("c2_frontera_s1_usuario.txt", [
        ("Capabilities of each body, as declared by people:", "Capabilities of the body, as declared by people:", 1),
        ("(class S3, decision point", "(class S1, decision point", 1)]),
}


def sha(b):
    return hashlib.sha256(b).hexdigest()


def main():
    diff, filas = [], []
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
        for resto in ("S3", "G1", "Gazebo", "twin", "Unitree"):
            if resto in nuevo:
                sys.exit("PARA: en %s queda %r tras los cambios" % (destino, resto))
        SALIDA.mkdir(exist_ok=True)
        f = SALIDA / destino
        if f.exists() and f.read_bytes() != nuevo.encode("utf-8"):
            sys.exit("PARA: %s ya existe y es distinto: no se pisa (bórralo a mano si es lo que quieres)" % f)
        f.write_bytes(nuevo.encode("utf-8"))
        filas.append((destino, sha(nuevo.encode("utf-8")), origen, sha(b), len(cambios)))
        diff += list(difflib.unified_diff(t.splitlines(), nuevo.splitlines(), "S3 (G1) · " + origen, "S1 (Summit) · " + destino,
                                          lineterm="", n=0))
        diff.append("")
    (AQUI / "DIFF_FRONTERA_S3_S1.diff").write_text("\n".join(diff) + "\n", encoding="utf-8")
    (SALIDA / "SHA256_PLANTILLAS_S1.txt").write_text(
        "".join("%s  %s   (de %s %s, %d cambios)\n" % (h, d, o, ho[:16], n) for d, h, o, ho, n in filas), encoding="utf-8")
    for d, h, o, ho, n in filas:
        print("%s  %s  ← %s (%d cambios)" % (h[:16], d, o, n))
    print("diff: %d líneas cambiadas" % sum(1 for l in diff if l[:1] in "+-" and l[:3] not in ("+++", "---")))


if __name__ == "__main__":
    main()
