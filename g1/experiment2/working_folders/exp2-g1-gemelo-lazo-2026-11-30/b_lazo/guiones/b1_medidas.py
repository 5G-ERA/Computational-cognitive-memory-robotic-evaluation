#!/usr/bin/python3 -I
"""Constructor B (segunda pasada, 30-nov-2026) · medidas EN SECO sobre el código y los registros abiertos del 17-nov.

Sin ROS, sin red, sin modelo, sin políticas. No importa ni ejecuta la pila: lee su TEXTO y saca de él las constantes de la
puerta (con el número de renglón), para no copiarlas a mano. Con ellas y con el marco de la puerta (guiones/marco_g1.py)
contesta, con geometría, a qué haría la rutina de puerta si el robot empieza ya junto a la puerta.

    /usr/bin/python3 -I -B b1_medidas.py > ../salidas/b1_medidas.txt

No mide nada del G1: es geometría sobre lo que el código dice. Lo que el gemelo haga de verdad se ve en el gemelo.
"""
import sys
sys.dont_write_bytecode = True
import hashlib, json, math, os, re

AQUI = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(AQUI)
RAIZ = os.path.dirname(B)
sys.path.insert(0, os.path.join(RAIZ, "guiones"))
import marco_g1                                                    # noqa: E402  (pieza de quien encarga; no se toca)

PILA = os.path.join(RAIZ, "fuentes_gpuedge", "pila_parada", "src", "g1_goto.py")
ENVF = os.path.join(RAIZ, "fuentes_gpuedge", "pila_parada", "config", "pila_comun_g1.env")
MUNDO = os.path.join(RAIZ, "fuentes_gpuedge", "gemelo_g1_sim", "lab.world")
MG = os.path.join(RAIZ, "a_marco", "marco_gemelo.json")
MG_SHA = "4f250811690040d4a1c82ed76e8d8f69cdaaaf2e40d557ea6ce22f99c2872e89"      # el que da el encargo
CAL = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29/calibracion_mapa_g1.json"
G17 = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-17/gemelo_parada"
C3_PREVIA = (0.78, 0.10, -11.0)          # la da el encargo: «la posición previa de la C3», en el marco del gemelo


def _env(a):
    return (a + 180.0) % 360.0 - 180.0


def constantes():
    """Saca del TEXTO de g1_goto.py las constantes de la rutina de puerta, con su renglón."""
    L = open(PILA, encoding="utf-8").read().splitlines()
    pat = {
        "DOOR_CX": r'^DOOR_CX = float\(os\.environ\.get\("G1_DOOR_X", "([-\d.]+)"\)\)',
        "DOOR_CY": r'^DOOR_CY = float\(os\.environ\.get\("G1_DOOR_Y", "([-\d.]+)"\)\)',
        "DOOR_AXIS": r'^DOOR_AXIS = float\(os\.environ\.get\("G1_DOOR_AXIS", "([-\d.]+)"\)\)',
        "DOOR_ENG_D": r'^DOOR_ENG_D = float\(os\.environ\.get\("G1_DOOR_ENG_D", "([-\d.]+)"\)\)',
        "DOOR_ENG_TOL": r'^DOOR_ENG_TOL = ([-\d.]+)',
        "DOOR_ALIGN_TOL": r'^DOOR_ALIGN_TOL = ([-\d.]+)',
        "DOOR_REALIGN": r'^DOOR_REALIGN = ([-\d.]+)',
        "DOOR_EXIT_D": r'^DOOR_EXIT_D = ([-\d.]+)',
        "DOOR_MIN_GOAL": r'^DOOR_MIN_GOAL = ([-\d.]+)',
        "NAV_REACH": r'^NAV_REACH = ([-\d.]+)',
        "DOOR_CTR_TOL(defecto)": r'^DOOR_CTR_TOL = float\(os\.environ\.get\("G1_DOOR_CTR_TOL", "([-\d.]+)"\)\)',
        "DOOR_CTR_S": r'^DOOR_CTR_S = float\(os\.environ\.get\("G1_DOOR_CTR_S", "([-\d.]+)"\)\)',
        "DOOR_CTR_HOLD(defecto)": r'^DOOR_CTR_HOLD = float\(os\.environ\.get\("G1_DOOR_CTR_HOLD", "([-\d.]+)"\)\)',
        "DOOR_YAW_HARD": r'^DOOR_YAW_HARD = float\(os\.environ\.get\("G1_DOOR_YAW_HARD", "([-\d.]+)"\)\)',
        "DOOR_YAW_LAT": r'^DOOR_YAW_LAT = float\(os\.environ\.get\("G1_DOOR_YAW_LAT", "([-\d.]+)"\)\)',
        "DOOR_CENTER_MAX": r'^DOOR_CENTER_MAX = float\(os\.environ\.get\("G1_DOOR_CENTER_MAX", "([-\d.]+)"\)\)',
        "DOOR_HOLD_MAX": r'^DOOR_HOLD_MAX = float\(os\.environ\.get\("G1_DOOR_HOLD_MAX", "([-\d.]+)"\)\)',
        "DOORGUARD_R": r'^DOORGUARD_R = float\(os\.environ\.get\("G1_DOORGUARD_R", "([-\d.]+)"\)\)',
    }
    out = {}
    for k, p in pat.items():
        hit = [(i + 1, re.match(p, l)) for i, l in enumerate(L) if re.match(p, l)]
        if len(hit) != 1:
            raise SystemExit("constante %s: %d apariciones (tiene que ser 1)" % (k, len(hit)))
        out[k] = (float(hit[0][1].group(1)), hit[0][0])
    # el radio de disparo va escrito dentro de la condición, no como constante
    hit = [(i + 1, l) for i, l in enumerate(L) if 'if eng["state"] is None and ddc <' in l]
    assert len(hit) == 1, hit
    out["R_DISPARO"] = (float(re.search(r"ddc < ([\d.]+)", hit[0][1]).group(1)), hit[0][0])
    return out, L


def pila_comun():
    env = {}
    for i, l in enumerate(open(ENVF, encoding="utf-8")):
        l = l.split("#")[0].strip()
        if "=" in l:
            k, v = l.split("=", 1); env[k.strip()] = (v.strip(), i + 1)
    return env


def waypoints_mundo():
    """A y B del comentario de cabecera de lab.world (los waypoints reales no están en las fuentes copiadas)."""
    for i, l in enumerate(open(MUNDO, encoding="utf-8")):
        m = re.search(r"A\(([-\d.]+),([-\d.]+)\) B\(([-\d.]+),([-\d.]+)\)", l)
        if m:
            v = [float(x) for x in m.groups()]
            return (v[0], v[1]), (v[2], v[3]), i + 1
    raise SystemExit("lab.world no trae los waypoints en su cabecera")


def regla_goto(x, y, yaw, exp, tol, paso=0.005, giro=12.0):
    """La regla del estado GOTO tal como está escrita (g1_goto.py:2805-2813), en pasos pequeños y SIN paredes: si el punto
    previo queda a más de 25° del rumbo, gira en el sitio hacia él; si no, avanza recto por el rumbo que lleva (la orden
    es (0, 0.28, 0, 0): no corrige el rumbo mientras avanza). Para al entrar en el disco. Geometría, no el robot."""
    andado = girado = 0.0
    for _ in range(20000):
        if math.hypot(exp[0] - x, exp[1] - y) <= tol:
            break
        be = _env(math.degrees(math.atan2(exp[1] - y, exp[0] - x)) - yaw)
        if abs(be) > 25:
            g = math.copysign(min(giro, abs(be)), be); yaw = _env(yaw + g); girado += abs(g)
        else:
            x += paso * math.cos(math.radians(yaw)); y += paso * math.sin(math.radians(yaw)); andado += paso
    return x, y, yaw, andado, girado


def main():
    K, L = constantes()
    print("== 1. Constantes de la rutina de puerta, sacadas del TEXTO de g1_goto.py (sha256 %s) ==" %
          hashlib.sha256(open(PILA, "rb").read()).hexdigest()[:16])
    for k, (v, n) in K.items():
        print("  %-24s %8.3f   g1_goto.py:%d" % (k, v, n))
    env = pila_comun()
    print("  pila común (config/pila_comun_g1.env), lo que cambia de esos valores por defecto:")
    for k in ("G1_DOOR_ENGAGE", "G1_DOOR_CTR2", "G1_DOOR_CTR_HOLD", "G1_DOOR_YAW2", "G1_DOOR_EXIT_CTR", "G1_DOOR_CTR_TOL", "G1_DOOR_VIS",
              "G1_ESCAPE", "G1_RETREAT", "G1_AGGR_AFTER", "G1_GLOBALMAP", "G1_META2", "G1_METASM"):
        print("    %-18s = %-12s pila_comun_g1.env:%d" % (k, env[k][0], env[k][1]))
    CX, CY, AX = K["DOOR_CX"][0], K["DOOR_CY"][0], K["DOOR_AXIS"][0]
    ENG_D, TOL, ATOL, EXIT_D = K["DOOR_ENG_D"][0], K["DOOR_ENG_TOL"][0], K["DOOR_ALIGN_TOL"][0], K["DOOR_EXIT_D"][0]
    R_DISP, MIN_GOAL = K["R_DISPARO"][0], K["DOOR_MIN_GOAL"][0]
    CTR = float(env["G1_DOOR_CTR_TOL"][0])
    ux, uy = math.cos(math.radians(AX)), math.sin(math.radians(AX))
    exp = (CX - ENG_D * ux, CY - ENG_D * uy)                               # g1_goto.py:2693-2694 con sgn = +1 y sesgo 0
    A_WP, B_WP, n_wp = waypoints_mundo()

    marcos = [("gemelo (PROPUESTO, sin aprobar)", marco_g1.marco("AB", ruta=MG, sha=MG_SHA)),
              ("robot real (aprobado, provisional)", marco_g1.marco("AB"))]
    rango = json.load(open(CAL))["rango_probado"]
    print("\n== 2. Lo que la pila lleva escrito, visto en el marco de la puerta ==")
    print("  destino B del gemelo: (%.2f; %.2f)  lab.world:%d (comentario) · punto A: (%.2f; %.2f)" % (B_WP[0], B_WP[1], n_wp, A_WP[0], A_WP[1]))
    for nom, M in marcos:
        print("  --- marco %s: %r" % (nom, M))
        for que, (x, y, yaw) in (("centro del vano de la pila (DOOR_C) y su eje", (CX, CY, AX)),
                                 ("punto previo NOMINAL de la pila (sin sesgo de centro medido)", (exp[0], exp[1], AX)),
                                 ("fin del cruce de la pila (%.2f m pasado DOOR_C)" % EXIT_D, (CX + EXIT_D * ux, CY + EXIT_D * uy, AX)),
                                 ("destino B", (B_WP[0], B_WP[1], AX))):
            d, l, th = M.a_puerta(x, y, yaw)
            print("    %-62s mapa (%+.3f; %+.3f; %+.1f°) → d %+.3f · l %+.3f · θ %+.2f°" % (que, x, y, yaw, d, l, th))
        d0, l0, th0 = M.a_puerta(exp[0], exp[1], AX)
        t = math.radians(th0)
        s0 = d0 / math.cos(t)                                              # metros andados sobre el eje de la pila hasta d = 0
        print("    el eje de la pila corta el plano de la puerta (d = 0) en l = %+.3f m, con %+.2f° respecto a la normal de este marco"
              % (l0 + s0 * math.sin(t), th0))
        print("    rumbo que la rutina da por alineado (eje ± %.0f°): θ de %+.2f° a %+.2f°   · rango probado de θ: %s"
              % (ATOL, th0 - ATOL, th0 + ATOL, rango["th"]))
        # ¿qué parte del rango probado (d, l) cae dentro del disco de llegada de la pila?
        n = dentro = 0; dmin = 9.0; pmin = None
        nd, nl = 66, 78
        for i in range(nd + 1):
            for j in range(nl + 1):
                d = rango["d"][0] + (rango["d"][1] - rango["d"][0]) * i / nd
                l = rango["l"][0] + (rango["l"][1] - rango["l"][0]) * j / nl
                x, y, _ = M.de_puerta(d, l, 0.0)
                de = math.hypot(x - exp[0], y - exp[1]); n += 1
                dentro += de <= TOL
                if de < dmin:
                    dmin, pmin = de, (d, l)
        print("    rango probado (d %s, l %s), rejilla de %d puntos: dentro del disco de llegada (%.2f m) %d (%.1f %%); "
              "el más cercano al punto previo está a %.3f m, en (d %.3f; l %.3f)"
              % (rango["d"], rango["l"], n, TOL, dentro, 100.0 * dentro / n, dmin, pmin[0], pmin[1]))
        # y con el sesgo de centro medido en sus dos topes (±DOOR_CENTER_MAX) y con el visto el 17-nov
        for b in (-K["DOOR_CENTER_MAX"][0], -0.035, +K["DOOR_CENTER_MAX"][0]):
            e2 = (CX - ENG_D * ux - b * uy, CY - ENG_D * uy + b * ux)
            dd, ll, _ = M.a_puerta(e2[0], e2[1], AX)
            k = sum(1 for i in range(nd + 1) for j in range(nl + 1)
                    if math.hypot(M.de_puerta(rango["d"][0] + (rango["d"][1] - rango["d"][0]) * i / nd,
                                              rango["l"][0] + (rango["l"][1] - rango["l"][0]) * j / nl, 0.0)[0] - e2[0],
                                  M.de_puerta(rango["d"][0] + (rango["d"][1] - rango["d"][0]) * i / nd,
                                              rango["l"][0] + (rango["l"][1] - rango["l"][0]) * j / nl, 0.0)[1] - e2[1]) <= TOL)
            print("      con sesgo de centro medido %+.3f m: punto previo en d %+.3f · l %+.3f → %d puntos del rango dentro del disco (%.1f %%)"
                  % (b, dd, ll, k, 100.0 * k / n))
        # todas las posiciones del rango probado ¿disparan la rutina?
        dmax = max(math.hypot(M.de_puerta(d, l, 0.0)[0] - CX, M.de_puerta(d, l, 0.0)[1] - CY)
                   for d in rango["d"] for l in rango["l"])
        print("    esquina del rango probado más lejana de DOOR_C: %.3f m (la rutina se dispara a menos de %.1f m)" % (dmax, R_DISP))

    print("\n== 3. La posición previa de la C3 que da el encargo, %s en el marco del gemelo ==" % (C3_PREVIA,))
    M = marcos[0][1]
    x, y, yaw = M.de_puerta(*C3_PREVIA)
    print("  en el mundo del gemelo: (%.3f; %.3f; %.1f°)   [el encargo dice (−2,789; 0,450; 141,9°)]" % (x, y, yaw))
    ddc = math.hypot(x - CX, y - CY); srob = (x - CX) * ux + (y - CY) * uy; sgoal = (B_WP[0] - CX) * ux + (B_WP[1] - CY) * uy
    dgoal = math.hypot(B_WP[0] - x, B_WP[1] - y)
    print("  distancia a DOOR_C %.3f m (< %.1f) · lado del robot %+.3f · lado del destino %+.3f (signos contrarios = se dispara) · "
          "distancia al destino %.3f m (> %.1f)" % (ddc, R_DISP, srob, sgoal, dgoal, MIN_GOAL))
    de = math.hypot(exp[0] - x, exp[1] - y)
    be = _env(math.degrees(math.atan2(exp[1] - y, exp[0] - x)) - yaw)
    print("  distancia al punto previo nominal de la pila: %.3f m (tolerancia %.2f) → %s" %
          (de, TOL, "ya está: pasa a alinear" if de <= TOL else "tiene que IR: estado GOTO"))
    print("  rumbo hacia el punto previo respecto al del robot: %+.1f° → %s" %
          (be, "gira primero en el sitio (más de 25°)" if abs(be) > 25 else "avanza recto hacia él (menos de 25°)"))
    lx, ly, lyaw, andado, girado = regla_goto(x, y, yaw, exp, TOL)
    print("  aplicando la regla de GOTO (g1_goto.py:2809-2813: gira en el sitio si el punto queda a más de 25°; si no, avanza por SU "
          "rumbo, sin corregirlo): anda %.3f m, gira %.0f° y entra en el disco en (%.3f; %.3f; %.1f°) = marco del gemelo "
          "(d %+.3f; l %+.3f; θ %+.1f°)" % (andado, girado, lx, ly, lyaw, *M.a_puerta(lx, ly, lyaw)))
    print("  de la posición pedida a donde entra en el disco: %.3f m" % math.hypot(lx - x, ly - y))
    yaw = lyaw
    he = _env(AX - yaw)
    print("  rumbo respecto al eje de la pila al llegar: %+.1f° (tolerancia ±%.0f°) → %s"
          % (he, ATOL, "alineado sin girar" if abs(he) <= ATOL else "gira hasta su eje"))
    print("  en el marco del gemelo, el robot empezaría a cruzar con θ entre %+.1f° y %+.1f° (la C3 pidió %+.1f°)"
          % (_env(AX - ATOL - M.psi), _env(AX + ATOL - M.psi), C3_PREVIA[2]))

    print("\n== 4. ¿Qué haría el estado GOTO desde las esquinas y el centro del rango probado? (marco del gemelo, θ = 0) ==")
    for d in (rango["d"][0], 0.65, rango["d"][1]):
        for l in (rango["l"][0], 0.0, rango["l"][1]):
            x, y, yaw = M.de_puerta(d, l, 0.0)
            de = math.hypot(exp[0] - x, exp[1] - y)
            be = _env(math.degrees(math.atan2(exp[1] - y, exp[0] - x)) - yaw)
            fx, fy, fyaw, andado, girado = regla_goto(x, y, yaw, exp, TOL)
            fd, fl, fth = M.a_puerta(fx, fy, fyaw)
            print("  (d %.4f; l %+.4f; θ 0) → al punto previo %.3f m · rumbo hacia él %+6.1f° → %-26s anda %.2f m y gira %3.0f° → entra en el "
                  "disco en (d %+.3f; l %+.3f; θ %+5.1f°), a %.2f m de donde se puso; luego se alinea a θ %+.1f° ± %.0f°"
                  % (d, l, de, be, "gira en el sitio y avanza;" if abs(be) > 25 else "avanza;", andado, girado, fd, fl, fth,
                     math.hypot(fx - x, fy - y), _env(AX - M.psi), ATOL))

    print("\n== 5. Sentido A→B: ¿llega la rutina a dar el cruce por hecho? ==")
    # sobre el eje de la pila, a qué distancia pasado DOOR_C deja de cumplirse d_goal > DOOR_MIN_GOAL
    s = 0.0
    while s < 2.0:
        px, py = CX + s * ux, CY + s * uy
        if math.hypot(B_WP[0] - px, B_WP[1] - py) <= MIN_GOAL:
            break
        s += 0.001
    print("  B está a %.3f m de DOOR_C. Andando por el eje de la pila, la condición «destino a más de %.1f m» (g1_goto.py:2608) deja de "
          "cumplirse a %.3f m pasado DOOR_C; la rutina da el cruce por hecho a %.2f m (g1_goto.py:2951) → %s"
          % (math.hypot(B_WP[0] - CX, B_WP[1] - CY), MIN_GOAL, s, EXIT_D,
             "por el eje, la rutina se corta ANTES de escribir door_crossed" if s < EXIT_D else "escribe door_crossed"))
    for lat in (-CTR, 0.0, +CTR):                                            # descentrado admitido en el cruce (pila común)
        px, py = CX + EXIT_D * ux - lat * uy, CY + EXIT_D * uy + lat * ux
        dg = math.hypot(B_WP[0] - px, B_WP[1] - py)
        print("    a %.2f m pasado DOOR_C y %+.2f m de lado (+ = izquierda): destino a %.3f m → %s"
              % (EXIT_D, lat, dg, "escribe door_crossed" if dg > MIN_GOAL else "NO lo escribe"))
    print("  → en A→B que salga o no door_crossed depende de centímetros. El 17-nov no salió en ninguna de las tres (RESUMEN.txt: "
          "«DOOR-ENG CROSSED» sólo en las tres hacia A).")

    print("\n== 6. Las seis travesías del gemelo del 17-nov (registros abiertos) ==")
    # duración de pared de cada travesía, de RESUMEN.txt
    dur = {}; act = None
    for l in open(os.path.join(G17, "RESUMEN.txt"), encoding="utf-8"):
        m = re.match(r"=== (\d\d):(\d\d):(\d\d) (\S+) -> (\S) vcap=(\S+) hold=(\S+) ref=(\S+)", l)
        if m:
            act = m.group(4); dur[act] = dict(ini=int(m.group(1)) * 3600 + int(m.group(2)) * 60 + int(m.group(3)), destino=m.group(5),
                                             vcap=m.group(6), hold=m.group(7), ref=m.group(8))
        m = re.match(r"\s+rc=(\d+) (\d\d):(\d\d):(\d\d)", l)
        if m and act:
            dur[act].update(rc=int(m.group(1)), fin=int(m.group(2)) * 3600 + int(m.group(3)) * 60 + int(m.group(4)))
    for nom in ("HOLD0_g01", "HOLD0_g02", "HOLD2cam_g03", "HOLD2cam_g04", "HOLD2map_g05", "HOLD2map_g06"):
        r = json.load(open(os.path.join(G17, "cortes", nom, "registro_corte.json")))
        mf = json.load(open(os.path.join(G17, "cortes", nom, "MANIFIESTO_CORTE.json")))
        p = r["pose"]; dest = mf["fuente"]["destino"]; sent = "AB" if dest == "B" else "BA"
        Ms = marco_g1.marco(sent, ruta=MG, sha=MG_SHA)
        d, l, th = Ms.a_puerta(p["x"], p["y"], p["yaw"])
        ev = {e["kind"]: e for e in r.get("eventos_hasta_el_corte") or []}
        eg = ev.get("door_engage"); fz = ev.get("door_frozen")
        sg = 1.0 if sent == "AB" else -1.0
        de = math.hypot(p["x"] - (CX - sg * ENG_D * ux), p["y"] - (CY - sg * ENG_D * uy))
        q = dur[nom]
        print("  %-13s %s rc=%s · %3d s de pared · resultado %s · engancha t=%s s en (%s; %s) · corte t=%.1f s%s · "
              "pose del corte (%.3f; %.3f; %.1f°) → marco del gemelo d %+.3f · l %+.3f · θ %+.1f° · a %.2f m del punto previo nominal"
              % (nom, sent, q.get("rc"), q["fin"] - q["ini"], mf["fuente"]["resultado_travesia"],
                 eg and eg["t"], eg and eg["x"], eg and eg["y"], r["t_freeze"], " (door_frozen)" if fz else " (sin parada)",
                 p["x"], p["y"], p["yaw"], d, l, th, de))
    print("  (el corte de las dos travesías sin parada es el tic «alineado», con el robot en marcha)")


if __name__ == "__main__":
    main()
