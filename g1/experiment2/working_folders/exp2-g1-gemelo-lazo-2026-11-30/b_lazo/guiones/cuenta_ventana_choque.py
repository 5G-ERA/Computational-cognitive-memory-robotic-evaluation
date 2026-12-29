#!/usr/bin/python3 -I
"""Constructor B · cuenta EN SECO (30-nov-2026): ¿caben en el gemelo las muestras que pide el detector de parón de la pila?

La pila cuenta un choque «por odometría» si tiene al menos 8 muestras de avance dentro de los últimos 2,0 s, la más vieja de
hace 0,9 s o más, y el robot se ha movido menos de 5 cm (g1_goto.py:2403-2413). Hay una muestra por tic. En el gemelo el
tic dura lo que tarde la interfaz fingida, max(0,02; gauss(0,20; 0,035)) s (g1_sim_adapter.py:247-248, 736-737), más 0,1 s de
espera fija (g1_goto.py:3595), más el tiempo de cálculo (que aquí NO se cuenta: el resultado es un techo).
Es una cuenta sobre lo que dice el código. No es una medida del gemelo.

    /usr/bin/python3 -I -B cuenta_ventana_choque.py > ../salidas/cuenta_ventana_choque.txt
"""
import random

print("muestras de avance que caben en 2,0 s según lo que dure el tic (hacen falta 8):")
for per in (0.10, 0.25, 0.28, 0.30, 0.32):
    print("  tic %.2f s → %d" % (per, int(2.0 / per + 1e-9) + 1))
for semilla in (1, 2, 3):
    random.seed(semilla); t = [0.0]
    for _ in range(200000):
        t.append(t[-1] + max(0.02, random.gauss(0.20, 0.035)) + 0.1)
    n = len(t) - 7; ok = sum(1 for i in range(7, len(t)) if t[i] - t[i - 7] <= 2.0)
    print("retardo por defecto del gemelo (0,20 ± 0,035 s) + 0,1 s, semilla %d: ventanas con 8 muestras en 2,0 s: %.1f %% de %d"
          % (semilla, 100.0 * ok / n, n))
print("→ con el tic de ~0,3 s del gemelo, la pila sólo puede contar un parón en una de cada siete ventanas, como mucho.")
