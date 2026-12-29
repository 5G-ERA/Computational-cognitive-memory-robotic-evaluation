#!/usr/bin/python3
"""El mensaje de frontera del G1 REAL (clase S3) · 18-dic-2026 · BORRADOR que aprueban las personas.

El mensaje es el de la frontera del G1 de la ronda 3, montado por plantillas/construye.py del brazo SIN tocar, con UN cambio:
la frase que dice dónde está el robot («in a Gazebo twin of the laboratory» → «in the laboratory») en las dos plantillas de
sistema. Se hace EN MEMORIA: K.PLANTILLAS["c3_frontera"] y ["c2_frontera"] pasan a apuntar a las plantillas de sistema de
mensaje/plantillas_g1real/ (comprobadas por su sha256) y a las de usuario del propio brazo. Los tipos de mensaje, la clase
(S3), la calibración (la c_S3 del brazo), el escáner y sus reglas NO cambian: el escáner del brazo monta sus mensajes de
referencia con el mismo construye, así que compara contra estas mismas plantillas.
"""
import hashlib
from pathlib import Path

AQUI = Path(__file__).resolve().parent
PL = AQUI / "mensaje" / "plantillas_g1real"
SISTEMA = {"c3_frontera": ("c3_frontera_g1real_sistema.txt", "d93d98b87d6a2929"),
           "c2_frontera": ("c2_frontera_g1real_sistema.txt", "d8241428b38893a6")}
FRASE = "The robot is a Unitree G1 in the laboratory (class S3)."


class ErrorG1Real(Exception):
    pass


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def huellas():
    """{fichero: sha256} de lo que decide el texto del G1 real que no es de la maquinaria (va al montaje del relevo)."""
    out = {"mensaje_g1real.py": sha(__file__)}
    for nombre, _ in SISTEMA.values():
        out["plantillas_g1real/" + nombre] = sha(PL / nombre)
    return out


def instala(K):
    """Cambia EN MEMORIA las dos plantillas de sistema de la frontera (el fichero del brazo no se toca). Falla cerrado."""
    for tipo, (nombre, h16) in SISTEMA.items():
        if not (PL / nombre).is_file() or sha(PL / nombre)[:16] != h16:
            raise ErrorG1Real("la plantilla %s no es la fijada (%s…)" % (nombre, h16))
        s, u = K.PLANTILLAS[tipo]
        if Path(s).is_absolute() and s != str(PL / nombre):
            raise ErrorG1Real("el tipo %s ya está cambiado por otras plantillas" % tipo)
        K.PLANTILLAS[tipo] = (str(PL / nombre), u)
    return K
