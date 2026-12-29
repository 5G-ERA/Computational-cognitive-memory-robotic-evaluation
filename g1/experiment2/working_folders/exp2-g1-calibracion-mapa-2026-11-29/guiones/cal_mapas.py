#!/usr/bin/env python3
"""[PROPUESTA] Calibración de mapa y coordenadas del G1 · paso 1: MEDIR los dos mapas · 29-nov-2026.
Sólo lectura fuera de mi carpeta. No abre políticas ni corridas. Usa como librería, sin tocar: rt/geometria.py y
guiones/g1_cortes.py (prueba de esta tarde).
  A. Summit: su mapa de Nav2 alrededor del origen rt/geometria.O. ¿Dónde cae el origen respecto a las jambas?
  B. G1: lo que dice la pila (DOOR_CX/CY/AXIS, leídos en g1_goto.py) frente a las celdas del láser de los 21 cortes.
Uso: cal_mapas.py [A] [B]. Escribe salidas/medida_summit.json y salidas/medida_g1.json."""
import hashlib, json, math, os, statistics, sys
from collections import Counter
sys.dont_write_bytecode = True
import numpy as np

AQUI = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
PRU = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-prueba-pequena-2026-11-29"
sys.path.insert(0, PRU + "/guiones")
import g1_cortes as GC                      # noqa: E402  (lista fija de los 21 cortes abiertos)
RT = GC.BASE + "/sesion_2026-11-25_fases_4_a_13/runtime"
sys.path.insert(0, RT)
from rt import geometria as G               # noqa: E402

# [C] g1_goto.py (rama ccm/pila-comun, sha256 61a7b43a…): líneas 234, 235 y 337
DOOR_CX, DOOR_CY, DOOR_AXIS = -3.90, 1.25, 135.0
OC = 0.2                                     # [M] más abajo: paso de la rejilla de los puntos del láser
U = np.array([math.cos(math.radians(DOOR_AXIS)), math.sin(math.radians(DOOR_AXIS))])     # A→B
N = np.array([-U[1], U[0]])                  # izquierda del eje A→B (como _lt de g1_goto.py:2513)
DC = np.array([DOOR_CX, DOOR_CY])


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


def env(a):
    return (a + 180.0) % 360.0 - 180.0


def mmm(v, f="%.3f"):
    return (f + " · " + f + " · " + f) % (min(v), statistics.median(v), max(v))


# ------------------------------------------------------------------------------------------------ A. Summit
def summit():
    from PIL import Image
    ymio = AQUI + "/mapa_summit/rbk_2026_09_17_16_23_20.yaml"
    yloc = GC.BASE + "/sesion_2026-11-24_linea_base_nav2/detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml"
    y = G._yaml_simple(ymio)
    f = dict(yaml_gpuedge=ymio, png_gpuedge=os.path.join(os.path.dirname(ymio), y["image"]),
             yaml_runtime=yloc, png_runtime=os.path.join(os.path.dirname(yloc), y["image"]))
    S = {k: sha(v) for k, v in f.items()}
    print("== A. Summit · mapa de Nav2")
    print("   mismo yaml en gpuedge y en el runtime: %s | misma imagen: %s" % (S["yaml_gpuedge"] == S["yaml_runtime"], S["png_gpuedge"] == S["png_runtime"]))
    img = np.array(Image.open(f["png_gpuedge"]).convert("L"), dtype=np.float32)
    p = np.flipud((255.0 - img) / 255.0)
    occ = p > y.get("occupied_thresh", 0.65); lib = p < y.get("free_thresh", 0.25)
    res = float(y["resolution"]); ox, oy = y["origin"][:2]; H, W = occ.shape
    xc = ox + (np.arange(W) + 0.5) * res; yc = oy + (np.arange(H) + 0.5) * res
    mp = G.MapaNav(ymio); assert len(mp.c) == int(occ.sum())
    O = G.O
    print("   imagen %d × %d celdas de %.3f m; origen del mapa (%.2f, %.2f); niveles de gris %s; ocupadas %d, libres %d" % (
        W, H, res, ox, oy, sorted({int(v) for v in img.flatten()}), int(occ.sum()), int(lib.sum())))
    print("   origen del marco de la puerta, rt/geometria.O = (%.4f, %.4f). d = y − O_y; l = x − O_x; θ = yaw + 90°" % O)
    print("   → el Summit mira a la puerta con yaw = −90°: cruza hacia −y de SU mapa. Bordes de celda más cercanos a O: x %.3f / %.3f, y %.3f / %.3f" % (
        ox + math.floor((O[0] - ox) / res) * res, ox + math.ceil((O[0] - ox) / res) * res,
        oy + math.floor((O[1] - oy) / res) * res, oy + math.ceil((O[1] - oy) / res) * res))
    R = 2.3
    I = [i for i in range(H) if abs(yc[i] - O[1]) <= R]; J = [j for j in range(W) if abs(xc[j] - O[0]) <= R][::-1]
    print("   dibujo: el Summit entra por ABAJO y cruza hacia ARRIBA. Izquierda del robot = izquierda de la página. # ocupada, . libre, hueco = sin ver")
    cab = ""
    for j in J:
        l = xc[j] - O[0]
        cab += "|" if abs(l) < res / 2 else ("5" if abs(abs(l) - 0.5) < res / 2 else ("1" if abs(abs(l) - 1.0) < res / 2 else ("2" if abs(abs(l) - 2.0) < res / 2 else " ")))
    print("   l (m):   " + cab)
    for i in I:
        d = yc[i] - O[1]
        fila = "".join("#" if occ[i, j] else ("." if lib[i, j] else " ") for j in J)
        print("   d=%+.3f %s" % (d, fila))
    # jambas: celdas ocupadas cerca del origen
    L2, D2 = np.meshgrid(xc - O[0], yc - O[1])
    m = occ & (np.abs(L2) <= 0.9) & (np.abs(D2) <= 0.7)
    cel = sorted((round(float(l), 4), round(float(d), 4)) for l, d in zip(L2[m], D2[m]))
    print("   celdas ocupadas con |l| ≤ 0,9 y |d| ≤ 0,7 (centros): %d" % len(cel))
    porcol = {}
    for l, d in cel:
        porcol.setdefault(l, []).append(d)
    for l in sorted(porcol, reverse=True):
        print("      l=%+.4f  d de centro: %s" % (l, " ".join("%+.3f" % d for d in sorted(porcol[l], reverse=True))))
    # perfil del hueco: ancho libre (no ocupado) alrededor de l = 0, fila a fila
    jo = int(np.argmin(np.abs(xc - O[0])))
    print("   ancho no ocupado alrededor de l = 0, fila a fila (bordes de celda):")
    perfil = []
    for i in I:
        d = yc[i] - O[1]
        if abs(d) > 1.0:
            continue
        if occ[i, jo]:
            perfil.append((round(float(d), 3), None, None)); continue
        a = jo
        while a + 1 < W and not occ[i, a + 1]:
            a += 1
        b = jo
        while b - 1 >= 0 and not occ[i, b - 1]:
            b -= 1
        li, ld = xc[a] + res / 2 - O[0], xc[b] - res / 2 - O[0]
        perfil.append((round(float(d), 3), round(float(li), 4), round(float(ld), 4)))
    for d, li, ld in perfil:
        if li is not None and li - ld < 1.6:
            print("      d=%+.3f  de l=%+.4f a l=%+.4f  ancho %.3f  centro %+.4f" % (d, ld, li, li - ld, (li + ld) / 2))
    json.dump(dict(sha256=S, res=res, origen_mapa=[ox, oy], O=list(O), celdas_cerca=cel, perfil=perfil),
              open(AQUI + "/salidas/medida_summit.json", "w"), indent=1, ensure_ascii=False)


# ------------------------------------------------------------------------------------------------ B. G1
def clear_dir(x, y, yaw_deg, off_deg, obs_pts, maxd=2.5, cone=25.0):
    """Copia de g1_goto.py:1567–1579 [C], devolviendo además qué celda da la distancia."""
    best = maxd; aim = yaw_deg + off_deg; cual = None
    for (ox_, oy_) in obs_pts:
        dx = ox_ - x; dy = oy_ - y; d = math.hypot(dx, dy)
        if d < 0.05 or d >= best:
            continue
        ang = abs((math.degrees(math.atan2(dy, dx)) - aim + 180) % 360 - 180)
        if ang < cone:
            best = d; cual = (ox_, oy_)
    return best, cual


def sw(x, y):
    q = np.array([x, y]) - DC
    return float(q @ U), float(q @ N)


def g1():
    C = GC.lee()
    print("== B. G1 · la pila dice DOOR_C = (%.2f, %.2f), eje A→B %.1f°. s = a lo largo del eje (positivo hacia B); w = de lado (positivo a la izquierda yendo A→B)" % (DOOR_CX, DOOR_CY, DOOR_AXIS))
    r0 = C[0]["reg"]
    print("   forma del registro: reg %s | laser %s | validez %s | pose %s | fuente %s" % (
        sorted(r0), sorted(k for k in r0["laser"] if k != "pts"), sorted(r0["validez_percepcion"]), sorted(r0["pose"]), sorted(C[0]["man"]["fuente"])))
    print("   clases de evento en los 21:", dict(Counter(e["kind"] for c in C for e in c["reg"]["eventos_hasta_el_corte"])))
    peor = 0.0; acc = {"AB": Counter(), "BA": Counter()}; filas = []
    for c in C:
        r, man = c["reg"], c["man"]; st = "AB" if man["fuente"]["destino"] == "B" else "BA"; sg = 1.0 if st == "AB" else -1.0
        ev = r["eventos_hasta_el_corte"]; p = r["pose"]; v = r["validez_percepcion"]; las = r["laser"]
        pts = [(float(a), float(b)) for a, b in las["pts"]]
        peor = max(peor, max(max(abs(a / OC - round(a / OC)), abs(b / OC - round(b / OC))) for a, b in pts))
        cel = sorted({(int(round(a / OC)), int(round(b / OC))) for a, b in pts})
        for k in cel:
            acc[st][k] += 1
        eng = [e for e in ev if e["kind"] == "door_engage"]; cen = [e for e in ev if e["kind"] == "door_center"]
        s_r, w_r = sw(p["x"], p["y"]); head = DOOR_AXIS if sg > 0 else env(DOOR_AXIS - 180.0)
        c0m, cual = clear_dir(p["x"], p["y"], p["yaw"], 0, pts)
        cLm, cualL = clear_dir(p["x"], p["y"], p["yaw"], +60, pts); cRm, cualR = clear_dir(p["x"], p["y"], p["yaw"], -60, pts)
        # centro medido, como g1_goto.py:2500–2527 pero con las celdas de la foto (la pila usa sólo las del mapa estático o fijadas)
        Lc, Rc = [], []
        for (i, j) in cel:
            s, w = sw(i * OC, j * OC)
            if abs(s) > 0.60:
                continue
            if 0.15 <= w <= 1.2: Lc.append((w, s))
            elif -1.2 <= w <= -0.15: Rc.append((w, s))
        mL = min(Lc) if Lc else None; mR = max(Rc) if Rc else None
        filas.append(dict(nombre=c["nombre"], dia=c["dia"], sentido=st, x=p["x"], y=p["y"], yaw=p["yaw"], s_r=s_r, w_r=w_r, d_pila=-sg * s_r, l_pila=sg * w_r,
                          theta=env(p["yaw"] - head), c0=v.get("c0"), c0_hard=v.get("c0_hard"), c0_mio=round(c0m, 3),
                          c0_celda_sw=None if cual is None else [round(z, 3) for z in sw(*cual)],
                          clearL=v.get("clearL_m"), clearR=v.get("clearR_m"), clearL_mio=round(cLm, 3), clearR_mio=round(cRm, 3),
                          clearL_celda_sw=None if cualL is None else [round(z, 3) for z in sw(*cualL)],
                          clearR_celda_sw=None if cualR is None else [round(z, 3) for z in sw(*cualR)],
                          door_center=[(e.get("off"), e.get("gap")) for e in cen],
                          minL=None if mL is None else [round(mL[0], 3), round(mL[1], 3)], maxR=None if mR is None else [round(mR[0], 3), round(mR[1], 3)],
                          engage=[(e["x"], e["y"], e["dir"], round(math.hypot(e["x"] - DOOR_CX, e["y"] - DOOR_CY), 3)) for e in eng],
                          laser_t=las.get("t"), pose_t=p.get("t"), n_celdas=len(cel), celdas=cel,
                          laser_pose=[las.get("x"), las.get("y"), las.get("yaw")]))
    print("   rejilla: los puntos del láser son múltiplos de %.1f m (desvío máximo %.4f de celda) → son CENTROS de celda (g1_goto.py:1321 usa round)" % (OC, peor))
    print("   door_engage: distancia del primer evento a DOOR_C: %s m (la pila lo emite al entrar en 1,8 m, g1_goto.py:2488)" % mmm([f["engage"][0][3] for f in filas]))
    print("   corte        st    s_r    w_r   d_pila l_pila  θ     | c0 reg/mío  celda(s,w)      | L reg/mío  R reg/mío | door_center(off,gap) | foto: minL(w,s) maxR(w,s) hueco centro")
    for f in filas:
        hue = "%.2f %+.2f" % (f["minL"][0] - f["maxR"][0], (f["minL"][0] + f["maxR"][0]) / 2) if f["minL"] and f["maxR"] else "-"
        print("   %-11s %s %+6.3f %+6.3f %6.3f %+6.3f %+6.1f | %.2f/%.2f %-15s | %.2f/%.2f %.2f/%.2f | %-20s | %s %s %s" % (
            f["nombre"], f["sentido"], f["s_r"], f["w_r"], f["d_pila"], f["l_pila"], f["theta"], f["c0"], f["c0_mio"], f["c0_celda_sw"],
            f["clearL"], f["clearL_mio"], f["clearR"], f["clearR_mio"], f["door_center"], f["minL"], f["maxR"], hue))
    for st in ("AB", "BA"):
        F = [f for f in filas if f["sentido"] == st]
        print("   %s n=%d: d respecto a DOOR_C %s | l %s | θ %s" % (st, len(F), mmm([f["d_pila"] for f in F]), mmm([f["l_pila"] for f in F]), mmm([f["theta"] for f in F], "%.1f")))
    # dibujo en la rejilla girada: k = j − i (a lo largo), m = i + j (de lado). Sólo existen celdas con k y m de la misma paridad.
    def s_de(k): return (OC * k - (DOOR_CX * -1 + DOOR_CY) * 1.0 - 0.0) / math.sqrt(2) if False else ((OC * k) - (DOOR_CY - DOOR_CX)) / math.sqrt(2)
    def w_de(m): return -((OC * m) - (DOOR_CX + DOOR_CY)) / math.sqrt(2)
    for st in ("AB", "BA"):
        nn = sum(1 for f in filas if f["sentido"] == st)
        print("   --- celdas vistas en los %d cortes %s (dígito = nº de cortes; a=10, b=11). Cruce A→B hacia ARRIBA; izquierda (w+) a la izquierda. R = dónde se paran los robots" % (nn, st))
        ks = list(range(38, 12, -1)); ms = list(range(-26, 1))
        print("        w:    " + "".join(("%+.1f" % w_de(m))[0:1] if False else ("|" if abs(w_de(m)) < 0.08 else ("5" if abs(abs(w_de(m)) - 0.5) < 0.08 else ("1" if abs(abs(w_de(m)) - 1.0) < 0.08 else " "))) for m in ms))
        rob = Counter()
        for f in filas:
            if f["sentido"] == st:
                i, j = int(round(f["x"] / OC)), int(round(f["y"] / OC)); rob[(j - i, i + j)] += 1
        for k in ks:
            fila = ""
            for m in ms:
                if (k - m) % 2:
                    fila += " "; continue
                i, j = (m - k) // 2, (m + k) // 2; nv = acc[st].get((i, j), 0)
                ch = "." if nv == 0 else "0123456789ab"[min(nv, 11)]
                if nv == 0 and rob.get((k, m)):
                    ch = "R"
                fila += ch
            print("   s=%+.2f  %s" % (s_de(k), fila))
    json.dump(dict(DOOR_C=[DOOR_CX, DOOR_CY], DOOR_AXIS=DOOR_AXIS, OC=OC, cortes=filas,
                   acumulado={st: [[i, j, nv] for (i, j), nv in sorted(acc[st].items())] for st in acc}),
              open(AQUI + "/salidas/medida_g1.json", "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    que = sys.argv[1:] or ["A", "B"]
    if "A" in que: summit()
    if "B" in que: g1()
