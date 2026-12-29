#!/usr/bin/python3 -I
"""Constructor B · medidas en seco (30-nov-2026). Sin ROS, sin red, sin modelo, sin políticas.

Pone en el MARCO DE LA PUERTA calibrado (guiones/marco_g1.py, sentido A→B) lo que la pila del G1 lleva escrito en su
código y las seis paradas del gemelo del 17-nov. Sólo lee. Las constantes de la pila se copian aquí con su fichero:línea;
no se importa la pila.

    /usr/bin/python3 -I -B mide_marco.py > ../salidas/mide_marco.txt
"""
import sys
sys.dont_write_bytecode = True
import json, math, os, site
if site.getusersitepackages() not in sys.path:      # con -I no se carga el site del usuario, y numpy y PIL de este
    sys.path.append(site.getusersitepackages())      # intérprete viven ahí: se añade a mano, al final de la ruta

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
sys.path.insert(0, os.path.join(RAIZ, "guiones"))
import marco_g1                                                    # noqa: E402  (pieza aprobada; no se reescribe)

RT = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/runtime"
NAV = ("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/"
       "detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml")
CORTES = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-17/gemelo_parada/cortes"
sys.path.insert(0, RT)
from rt import geometria as G                                      # noqa: E402  (librería congelada, sólo lectura)

# --- constantes de la pila, leídas en fuentes_gpuedge/pila_parada/src/g1_goto.py (commit d880bab) -----------------------
DOOR_CX, DOOR_CY = -3.90, 1.25      # g1_goto.py:234-235
DOOR_AXIS = 135.0                   # g1_goto.py:337
DOOR_ENG_D = 0.85                   # g1_goto.py:338
DOOR_ENG_TOL = 0.22                 # g1_goto.py:339
DOOR_ALIGN_TOL = 8.0                # g1_goto.py:340
DOOR_EXIT_D = 0.75                  # g1_goto.py:405
A_WP, B_WP = (0.99, 0.57), (-4.73, 3.04)   # comentario de gemelo_g1_sim/lab.world:8 y lab.launch.py:47
RANGO = dict(d=[0.4765, 0.7999], l=[-0.1876, 0.1953], th=[-17.62, 17.26])   # calibracion_mapa_g1.json → rango_probado


def dentro(d, l, th):
    return RANGO["d"][0] <= d <= RANGO["d"][1] and RANGO["l"][0] <= l <= RANGO["l"][1] and RANGO["th"][0] <= th <= RANGO["th"][1]


def main():
    M = marco_g1.marco("AB")
    print("marco:", M)
    ux, uy = math.cos(math.radians(DOOR_AXIS)), math.sin(math.radians(DOOR_AXIS))
    exp = (DOOR_CX - DOOR_ENG_D * ux, DOOR_CY - DOOR_ENG_D * uy)            # g1_goto.py:2693-2694 con sgn=+1 y sesgo 0
    print("\n== lo que la pila lleva escrito, visto en el marco de la puerta (A→B) ==")
    for nombre, (x, y, yaw) in (("centro del vano de la pila (DOOR_C), rumbo de cruce de la pila", (DOOR_CX, DOOR_CY, DOOR_AXIS)),
                                ("punto previo nominal de la pila (0,85 m antes de DOOR_C), alineado a su eje", (exp[0], exp[1], DOOR_AXIS)),
                                ("fin del cruce de la pila (0,75 m pasado DOOR_C)", (DOOR_CX + DOOR_EXIT_D * ux, DOOR_CY + DOOR_EXIT_D * uy, DOOR_AXIS)),
                                ("punto A (donde aparece el robot en el gemelo), yaw -120,3°", (A_WP[0], A_WP[1], -120.3)),
                                ("punto B (destino), yaw de la pila", (B_WP[0], B_WP[1], DOOR_AXIS))):
        d, l, th = M.a_puerta(x, y, yaw)
        print("  %-78s mapa (%+.3f; %+.3f; %+.1f°) → d %+.3f m · l %+.3f m · θ %+.1f°" % (nombre, x, y, yaw, d, l, th))
    d0, l0, th0 = M.a_puerta(exp[0], exp[1], DOOR_AXIS)
    print("  punto previo nominal ¿dentro del rango probado del Summit? %s (rango d %s, l %s, θ %s)"
          % ("sí" if dentro(d0, l0, th0) else "NO", RANGO["d"], RANGO["l"], RANGO["th"]))
    print("  disco de llegada de la pila: radio %.2f m alrededor del punto previo; rumbo tolerado ±%.0f° alrededor de θ = %+.1f°"
          % (DOOR_ENG_TOL, DOOR_ALIGN_TOL, th0))
    print("  → d posible en la parada: de %+.3f a %+.3f m · θ posible: de %+.1f° a %+.1f°"
          % (d0 - DOOR_ENG_TOL, d0 + DOOR_ENG_TOL, th0 - DOOR_ALIGN_TOL, th0 + DOOR_ALIGN_TOL))
    # por dónde corta el eje de la pila el plano de la puerta calibrada (d = 0)
    dc, lc, _ = M.a_puerta(DOOR_CX, DOOR_CY, DOOR_AXIS)
    # Un paso adelante con rumbo θ cambia d en −cos θ y l en +sin θ. Hacia atrás desde DOOR_C: d = dc + s·cos θ, l = lc − s·sin θ.
    t = math.radians(th0)                                                    # rumbo de la pila en el marco
    s = (-dc) / math.cos(t)                                                  # metros hacia atrás desde DOOR_C hasta d = 0
    print("  el eje de la pila corta el plano d = 0 en l = %+.3f m, con %+.1f° respecto a la normal de la puerta calibrada"
          % (lc - s * math.sin(t), th0))

    print("\n== las seis paradas del GEMELO del 17-nov (registro_corte.json → pose), en el marco de la puerta ==")
    mapa = G.MapaNav(NAV)
    n_memo = mapa.carga_memo(os.path.join(RT, "memo_holguras_nav.json"))
    print("  mapa de Nav2 del Summit sha256 %s · memo cargado: %d poses" % (mapa.sha()[:16], n_memo))
    filas = []
    for nom in ("HOLD0_g01", "HOLD0_g02", "HOLD2cam_g03", "HOLD2cam_g04", "HOLD2map_g05", "HOLD2map_g06"):
        r = json.load(open(os.path.join(CORTES, nom, "registro_corte.json")))
        mf = json.load(open(os.path.join(CORTES, nom, "MANIFIESTO_CORTE.json")))
        p = r["pose"]; dest = mf["fuente"]["destino"]; sent = "AB" if dest == "B" else "BA"
        Ms = marco_g1.marco(sent)
        d, l, th = Ms.a_puerta(p["x"], p["y"], p["yaw"])
        de = math.hypot(p["x"] - (DOOR_CX - (1 if sent == "AB" else -1) * DOOR_ENG_D * ux),
                        p["y"] - (DOOR_CY - (1 if sent == "AB" else -1) * DOOR_ENG_D * uy))
        hol = mapa.lados_puerta(round(d, 4), round(l, 4), round(th, 2)) if sent == "AB" else (None, None)
        ev = (r.get("parada") or {}).get("evento") or {}
        filas.append(dict(nombre=nom, sentido=sent, pose_mapa=[p["x"], p["y"], p["yaw"]], est_d=round(d, 4), est_l=round(l, 4),
                          est_theta=round(th, 2), a_punto_previo_m=round(de, 3), dentro_rango=bool(sent == "AB" and dentro(d, l, th)),
                          holgura_izq_der_huella_summit=list(hol), congelado=bool(ev), fase=p.get("phase"),
                          resultado=mf["fuente"]["resultado_travesia"], c0=r["validez_percepcion"].get("c0")))
        print("  %-13s %s mapa (%+.3f; %+.3f; %+.1f°) → d %+.3f · l %+.3f · θ %+.1f° · a %.2f m del punto previo · %s · "
              "holguras Summit (izq, der) %s · congelado %s · %s"
              % (nom, sent, p["x"], p["y"], p["yaw"], d, l, th, de,
                 ("DENTRO del rango" if dentro(d, l, th) else "fuera del rango") if sent == "AB" else "sin pareja en el Summit",
                 hol, "sí" if ev else "no", mf["fuente"]["resultado_travesia"]))
    json.dump(dict(marco=repr(M), punto_previo_nominal=dict(mapa=[round(exp[0], 4), round(exp[1], 4), DOOR_AXIS],
                                                            est_d=round(d0, 4), est_l=round(l0, 4), est_theta=round(th0, 2),
                                                            dentro_rango=dentro(d0, l0, th0)),
                   door_c=dict(est_d=round(dc, 4), est_l=round(lc, 4)), rango=RANGO, paradas_gemelo_17nov=filas),
              open(os.path.join(os.path.dirname(AQUI), "salidas", "mide_marco.json"), "w"), indent=1, ensure_ascii=False)


if __name__ == "__main__":
    main()
