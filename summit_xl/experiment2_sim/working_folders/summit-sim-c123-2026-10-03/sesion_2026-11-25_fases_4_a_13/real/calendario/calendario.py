#!/usr/bin/env python3
"""Cuenta de travesías y sesiones de robot para las fases 9–13 · 25-nov-2026 (rehecha tras I161/I162). Aritmética con
tiempos de los registros.

I161/I162: no hay alineación ni maniobras. Una travesía de política es una travesía de B1 (Natan coloca el robot a mano en
la condición, se mide con cinta, la política decide, B1 cruza o no) y, si la política pide otra posición, Natan coloca el
robot a mano en ella, se mide y se vuelve a decidir (una «recolocación»).

Tiempos [R = leído en un registro de sesión, H = supuesto]:
  batería útil por sesión 90 min [R: PLAN_24NOV, INFORME real (e): sesión del 23-nov de 81 min, 19:02–20:23]
  preparar (prepara, reloj, pose inicial, foto de parámetros) 8–10 min [R: PLAN_24NOV; 24-nov 15:38→15:47]
  aplicar B1 y comprobar (si no se deja puesto entre sesiones) 10 min y revertir 10 min [R: 24-nov 16:05 aplica, 16:29 revierte]
  travesía de B1, colocada a mano y con vuelta: 5–9 min [R: 23-nov «entre travesías 5–9 min»; 24-nov T2–T4 16:17, 16:21, 16:22]
  + medida con cinta antes y después 1–2 min [H: H2 de la matriz, sin probar]
  recolocación a mano en una posición objetivo + medida: 5–9 min [R: colocación a mano 4–7 min, T2–T4 del 24-nov; H: cinta 1–2]
  recolocaciones por travesía de política, r: C2.5 0 (su búsqueda está desactivada); C2 y C3 entre 0 y 1 de media [H: no hay
    ninguna medida; el máximo por travesía es 2 (runtime/rt/config.py max_recolocaciones)]
  nulas (fallo ajeno, se repiten): 2 de 9 el 23-nov [R] → +20 %
"""
import json, math

BAT, PREP = 90, 9
AJUSTE = 0            # 0 si B1 se deja puesto en el robot entre sesiones; 20 si se aplica y revierte cada sesión
T_B1 = (6, 11)        # min por travesía de B1 con cinta (mejor, peor)
T_REC = (5, 9)        # min por recolocación a mano con cinta
R_LLM = (0.0, 1.0)    # recolocaciones medias por travesía de C2 y de C3 (mejor, peor) [H]
NULAS = 1.2


def t_politica(caso):
    """Minutos medios por travesía de política, mezclando C2, C2.5 y C3 a partes iguales (C2.5 sin recolocaciones)."""
    r = R_LLM[caso] * 2 / 3
    return T_B1[caso] + r * T_REC[caso]


def por_sesion(t, ajuste=AJUSTE):
    return max(1, int((BAT - PREP - ajuste) // t))


def sesiones(n, t):
    return math.ceil(n * NULAS / por_sesion(t))


def fila(N, cal=(15, 30), brazo_b1=False):
    pol = 6 * N
    s0 = 1   # puesta en marcha: 5 (+3) travesías + montaje de la cinta
    s_cal = (sesiones(cal[0], T_B1[0]), sesiones(cal[1], T_B1[1]))
    s_pol = (sesiones(pol, t_politica(0)), sesiones(pol, t_politica(1)))
    s_b1 = (sesiones(N, T_B1[0]), sesiones(N, T_B1[1])) if brazo_b1 else (0, 0)
    return dict(N=N, brazo_B1=brazo_b1, travesias=(5 + cal[0] + pol + (N if brazo_b1 else 0), 8 + cal[1] + pol + (N if brazo_b1 else 0)),
                sesiones=(s0 + s_cal[0] + s_pol[0] + s_b1[0], s0 + s_cal[1] + s_pol[1] + s_b1[1]),
                detalle=dict(puesta=1, calibracion=s_cal, sin_adaptar_mas_retenida=s_pol, brazo_b1=s_b1),
                min_por_travesia_politica=(round(t_politica(0), 1), round(t_politica(1), 1)))


if __name__ == "__main__":
    print("min por travesía de política (mezcla C2/C2.5/C3): %.1f–%.1f · travesías por sesión: B1 %d–%d · política %d–%d" % (
        t_politica(0), t_politica(1), por_sesion(T_B1[1]), por_sesion(T_B1[0]), por_sesion(t_politica(1)), por_sesion(t_politica(0))))
    out = [fila(N, brazo_b1=b) for N in (6, 10, 20, 30, 40) for b in (False, True)]
    for f in out:
        print("N=%-3d B1 como 4.º brazo=%-5s travesías %3d–%3d · sesiones %2d–%2d  (puesta 1, calibración %d–%d, ZS+A %d–%d)" % (
            f["N"], f["brazo_B1"], *f["travesias"], *f["sesiones"], *f["detalle"]["calibracion"], *f["detalle"]["sin_adaptar_mas_retenida"]))
    json.dump(out, open(__file__.replace(".py", ".json"), "w"), indent=1)
