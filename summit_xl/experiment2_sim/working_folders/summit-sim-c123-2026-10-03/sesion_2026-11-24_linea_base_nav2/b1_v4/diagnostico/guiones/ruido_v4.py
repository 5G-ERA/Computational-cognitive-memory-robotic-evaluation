#!/usr/bin/env python3
"""Diagnóstico b1_v4 (25-nov-2026): ¿cae el MISMO ruido del láser en los ensayos de la misma semilla (SINC=1)?

Para cada barrido n después del envío, rehace el rango limpio con el trazado de rayos de sim2d.py (Mapa del mundo,
mismos rayos y paso) desde la pose de la VERDAD más cercana a la llegada del barrido, y saca ruido = rango − limpio.
Compara el ruido de cada ensayo con el del primero de la lista, rayo a rayo (correlación y fracción de rayos con
|diferencia| > 3 cm). Si SINC funciona, la correlación es ~1 en los primeros barridos y baja sólo cuando las poses se
separan (la geometría cambia); si el ruido fuera otro, la correlación sería ~0 desde el primero.

  python3 ruido_v4.py RUTA_SIM2D.py MUNDO.yaml N_BARRIDOS TRAZA1.npz/json [TRAZA2 ...]
"""
import importlib.util, json, math, sys
import numpy as np

spec = importlib.util.spec_from_file_location("sim2d", sys.argv[1]); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
Mp = S.Mapa(sys.argv[2]); NB = int(sys.argv[3])


def limpio(x, y, yaw):
    lx = x + S.LASER_X * math.cos(yaw); ly = y + S.LASER_X * math.sin(yaw)
    dirs = S.ANG_MIN + S.INC * np.arange(S.N_RAYOS) + yaw; cx, sy = np.cos(dirs), np.sin(dirs)
    r = np.full(S.N_RAYOS, np.inf); vivos = np.ones(S.N_RAYOS, bool)
    for k in range(1, int(S.R_MARCHA / S.FINO) + 1):
        rr = k * S.FINO
        ii = ((ly + rr * sy[vivos] - Mp.oy) / Mp.res).astype(int); jj = ((lx + rr * cx[vivos] - Mp.ox) / Mp.res).astype(int)
        hit = Mp.ocupado(ii, jj, Mp.pared); idx = np.flatnonzero(vivos)[hit]; r[idx] = rr; vivos[idx] = False
        if not vivos.any():
            break
    return r


def ruido(fz):
    z = np.load(fz); tr = json.load(open(fz[:-4] + ".json")); V = np.array([v[:4] for v in tr["verdad"]])
    out = []
    for n in range(min(NB, len(z["scan_t"]))):
        t = z["scan_t"][n]; k = int(np.clip(np.searchsorted(V[:, 0], t), 0, len(V) - 1))
        # el barrido se genera ANTES de llegar; la verdad publicada más cercana por detrás
        k = max(0, k - 1); x, y, yaw = V[k, 1], V[k, 2], math.radians(V[k, 3])
        rl = limpio(x, y, yaw); rm = z["scan_r"][n].astype(float)
        ok = np.isfinite(rl) & np.isfinite(rm); e = np.where(ok, rm - rl, np.nan); out.append(e)
    return out


ref = ruido(sys.argv[4]); print("referencia", sys.argv[4].split("/")[-1])
for f in sys.argv[5:]:
    R = ruido(f); fila = []
    for n in range(min(len(ref), len(R))):
        a, b = ref[n], R[n]; ok = np.isfinite(a) & np.isfinite(b)
        c = np.corrcoef(a[ok], b[ok])[0, 1] if ok.sum() > 10 else float("nan")
        fila.append("%d:%.2f/%.0f%%" % (n, c, 100 * np.mean(np.abs(a[ok] - b[ok]) > 0.03)))
    print(f.split("/")[-1][:-4], " ".join(fila))
