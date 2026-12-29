#!/usr/bin/python3 -I
"""Constructor B · cuenta (SIN imprimir nombres) las entradas de UN nivel de las carpetas usadas como librería o como dato, y su
fecha más reciente, y las compara con el recuento que quien encarga hizo a las 09:03 (../salidas/recuento_antes.txt).
Es guiones/recuento.py con la salida dentro de b_lazo. Sirve para comprobar que hoy no se ha tocado nada fuera de b_lazo.

    /usr/bin/python3 -I -B recuento_b.py > ../salidas/recuento_despues_B.txt
"""
import sys
sys.dont_write_bytecode = True
import datetime, os
E = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03"
B = E + "/sesion_2026-11-25_fases_4_a_13"
P = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
C = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30"
D = [B + "/runtime", B + "/runtime/__pycache__", B + "/runtime/rt", B + "/runtime/rt/__pycache__", B + "/runtime/pruebas",
     B + "/llm", B + "/llm/__pycache__", B + "/c25", B + "/c25/__pycache__", B + "/comun", B + "/comun/__pycache__",
     P, P + "/guiones", P + "/guiones/__pycache__", P + "/salidas", C, C + "/guiones", C + "/guiones/__pycache__", C + "/salidas",
     C + "/salidas/esc_central", E + "/sesion_2026-11-17/gemelo_parada", E + "/sesion_2026-11-17/gemelo_parada/cortes",
     AQUI + "/fuentes_gpuedge", AQUI + "/fuentes_gpuedge/pila_parada/src", AQUI + "/fuentes_gpuedge/gemelo_g1_sim",
     AQUI + "/guiones", AQUI + "/salidas", AQUI + "/a_marco"]
antes = {}
for l in open(AQUI + "/salidas/recuento_antes.txt"):
    p = [x.strip() for x in l.split("|")]
    if len(p) == 3:
        antes[p[2]] = (p[0], p[1])
print(datetime.datetime.now().astimezone().strftime("%Y-%m-%d %H:%M:%S %Z"))
cambios = 0
for d in D:
    if not os.path.isdir(d):
        ahora = ("no existe", "-")
    else:
        L = os.listdir(d); t = max([os.stat(d).st_mtime] + [os.lstat(os.path.join(d, e)).st_mtime for e in L])
        ahora = ("%d entradas" % len(L), datetime.datetime.fromtimestamp(t).strftime("%Y-%m-%d %H:%M:%S"))
    a = antes.get(d)
    marca = "(no estaba en el recuento de las 09:03)" if a is None else ("IGUAL" if a == ahora else "CAMBIADO: antes %s | %s" % a)
    cambios += (a is not None and a != ahora)
    print("%s | %s | %s | %s" % (ahora[0], ahora[1], d, marca))
print("carpetas del recuento de las 09:03 que han cambiado: %d" % cambios)
