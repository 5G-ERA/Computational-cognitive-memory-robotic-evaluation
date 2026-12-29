#!/usr/bin/python3 -I
"""PRUEBA EN SECO del lazo del G1 simulado (30-nov-2026, segunda pasada). Sin ROS, sin red, sin docker, sin modelo.

Qué corre DE VERDAD:   rt.supervisor.episodio (la librería congelada del Summit, importada sin escribir nada en ella),
                       rt.politicas.PoliticaB1 y rt.politicas.colocable, rt.geometria.MapaNav (mapa de Nav2 del Summit),
                       guiones/marco_g1.py con el marco PROPUESTO del gemelo, planta_g1_gemelo.py (lo que se prueba)
                       y los renglones del parche sacados del fichero parcheado.
Qué es DE MENTIRA:     el gemelo y la pila (pruebas/gemelo_de_mentira.py: un robot de juguete sin paredes) y las políticas
                       (siempre Cross = la B1 de verdad, que no tiene fichero; siempre Abort; Target una vez y luego Cross;
                       Target siempre). Ninguna política congelada se carga ni se pregunta.
No mide nada del G1. Mide que las piezas se entienden y enseña, con las reglas leídas en el código, desde dónde cruzaría.

    /usr/bin/python3 -I -B prueba_lazo_en_seco.py > ../salidas/prueba_lazo_en_seco.txt
"""
import sys
sys.dont_write_bytecode = True
import site
if site.getusersitepackages() not in sys.path:      # con -I no se carga el site del usuario; numpy y PIL viven ahí
    sys.path.append(site.getusersitepackages())
import hashlib, json, math, os, shutil

AQUI = os.path.dirname(os.path.abspath(__file__))
B = os.path.dirname(AQUI)
RAIZ = os.path.dirname(B)
RT = "/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-25_fases_4_a_13/runtime"
NAV = ("/Users/adrianlendinezibanez/Documents/_agentes/summit-sim-c123-2026-10-03/sesion_2026-11-24_linea_base_nav2/"
       "detras_puerta/banco/mapas/rbk_2026_09_17_16_23_20.yaml")
CAL = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-calibracion-mapa-2026-11-29"
MG = os.path.join(RAIZ, "a_marco", "marco_gemelo.json")
MG_SHA = "4f250811690040d4a1c82ed76e8d8f69cdaaaf2e40d557ea6ce22f99c2872e89"
PARCHEADO = os.path.join(B, "borrador", "g1_goto.py")
CANALES = os.path.join(B, "salidas", "prueba_canal")

sys.path.insert(0, os.path.join(RAIZ, "guiones"))
sys.path.insert(0, B)
sys.path.insert(0, AQUI)
sys.path.insert(0, RT)
import marco_g1                                                    # noqa: E402
import planta_g1_gemelo as PL                                      # noqa: E402
import gemelo_de_mentira as GM                                     # noqa: E402
from rt import supervisor as S, politicas as PO, geometria as G, config as CF   # noqa: E402

# --- valores DE LA PRUEBA (no son del G1 ni se proponen para él) ---------------------------------------------------------
INICIO = (0.65, 0.0, 0.0)          # pose de salida de juguete: centrada y a mitad del rango probado. NO es la «nominal» del protocolo
OBJETIVO = (0.78, 0.10, -11.0)     # la posición previa de la C3 que da el encargo (marco del gemelo)
TOPE_CRUCE, TOPE_PARADA = 120.0, 60.0      # segundos de mentira
TOL = (0.02, 2.0)                  # tolerancia de colocación de la prueba (m, grados)
FALLOS = []


def sha(r):
    return hashlib.sha256(open(r, "rb").read()).hexdigest()


class SiempreAbort:
    nombre = "mentira:siempre_abort"

    def decide(self, e, ctx):
        return PO.Decision(PO.ABORT, "de mentira: no cruza")


class TargetYLuegoCross:
    """Pide la posición objetivo `veces` veces y luego dice Cross (veces = None: la pide siempre)."""

    def __init__(self, objetivo, veces):
        self.objetivo, self.veces, self.n = tuple(objetivo), veces, 0
        self.nombre = "mentira:target_siempre" if veces is None else "mentira:target_%d_y_cross" % veces

    def decide(self, e, ctx):
        if self.veces is None or self.n < self.veces:
            self.n += 1
            return PO.Decision(PO.TARGET, "de mentira: ponte ahí", objetivo=self.objetivo)
        return PO.Decision(PO.CROSS, "de mentira: cruza")


class Envuelta:
    """Una política de mentira que antes de contestar hace algo en el gemelo (para probar esperas largas o cortes)."""

    def __init__(self, base, antes, nombre):
        self.base, self.antes, self.nombre = base, antes, nombre

    def decide(self, e, ctx):
        self.antes()
        return self.base.decide(e, ctx)


def comprueba(nombre, que, cond):
    print("      %s %s" % ("PASA   " if cond else "NO PASA", que))
    if not cond:
        FALLOS.append("%s: %s" % (nombre, que))


def puerta(M, p):
    return "(d %+.3f; l %+.3f; θ %+.1f°)" % M.a_puerta(p[0], p[1], p[2])


def corre(nombre, opcion, politica, M, mapa, cfg, rango, incert, origen_inc, gem_kw=None, canal_dir=None, inicio=INICIO):
    carpeta = os.path.join(CANALES, nombre)
    shutil.rmtree(carpeta, ignore_errors=True)
    kwg = dict(gem_kw or {})
    carpeta_pila = kwg.pop("carpeta_pila", carpeta)
    gem = GM.GemeloDeMentira(carpeta_pila, PARCHEADO, **kwg)
    kw = dict(marco=M, mapa=mapa, incertidumbre=incert, origen_incertidumbre=origen_inc, lee_pose=gem.lee_pose, pon=gem.pon,
              lanza=gem.lanza, para=gem.para, tope_cruce_s=TOPE_CRUCE, tol_coloca=TOL, reloj=gem.reloj, duerme=gem.duerme)
    if opcion == "iii":
        kw.update(canal=PL.CanalCarpeta(canal_dir or carpeta), tope_parada_s=TOPE_PARADA)
    pl = PL.planta(opcion, **kw)
    print("\n--- %s · opción (%s) · política «%s»" % (nombre, opcion, politica.nombre))
    r0 = pl.prepara(inicio)
    print("    salida puesta en %s del marco → mundo %s · colocada: %s" % (inicio, r0["pedida_mapa"], "sí" if r0["ok"] else "NO (%s)" % r0.get("detalle", r0["motivo"])))
    reg = exc = None
    if r0["ok"]:
        try:
            reg = S.episodio(politica, pl, mapa, cfg, rango, reloj=gem.reloj)
        except RuntimeError as ex:
            exc = str(ex)
    limpio = pl.cierra()
    if exc:
        print("    EXCEPCIÓN de la planta (la recoge quien llama a episodio, como en planta_ros.py:256): %s" % exc)
    if reg:
        for d in reg["decisiones"]:
            e = d["estado"]
            print("    decisión %d (t=%.1f s): estado (d %.4f; l %+.4f; θ %+.2f°) holguras Summit (%s; %s) · dentro del rango probado: %s%s → %s%s · %s"
                  % (d["k"], d["t"], e["est_d"], e["est_l"], e["est_theta"], e["left_clearance"], e["right_clearance"],
                     "sí" if d["dentro_rango"] else "no", " · GUARDA: %s" % d["guarda"] if d["guarda"] else "", d["accion"],
                     "" if d.get("objetivo") is None else " %s" % (tuple(d["objetivo"]),), d["motivo"]))
        print("    resultado del episodio: %s · %s · recolocaciones %d%s" % (reg["resultado"], reg["motivo_fin"], reg["n_recolocaciones"],
                                                                           " · SISTEMA" if reg.get("sistema") else ""))
        c = reg.get("cruce")
        if c:
            print("    cruce: estado %s · clase %s · la pila dijo «%s» · choques que cuenta la pila %s · door_crossed %s · door_crossed_geom %s · %.1f s"
                  % (c["estado"], c["clase_g1"], c["resultado_pila"], c["colisiones_pila"], c["cruzo_evento"], c["cruzo_geom"], c["t_s"]))
            print("           se dijo «Cross» en %s; el robot acabó en %s (%s)" % (c["desde_puerta"], c["fin_puerta"], c["donde_acabo"]))
    for (t, que, x, y, yaw) in gem.traza:
        if que.startswith(("puesto", "congelado", "empieza a cruzar", "lanza", "fin")):
            print("      gemelo de mentira t=%5.1f  %-22s %s" % (t, que, puerta(M, (x, y, yaw))))
    print("    travesías lanzadas: %d · al acabar, ¿nada en marcha?: %s" % (gem.n, "sí" if limpio else "NO"))
    comprueba(nombre, "al acabar no queda ninguna travesía en marcha", limpio and (gem.tr is None or gem.tr.acabada))
    return reg, pl, gem, exc


def empieza_a_cruzar(gem):
    return [(x, y, yaw) for (t, que, x, y, yaw) in gem.traza if que == "empieza a cruzar"]


def main():
    print("PRUEBA EN SECO DEL LAZO · gemelo y políticas DE MENTIRA · supervisor, mapa, marco y planta de verdad")
    M = marco_g1.marco("AB", ruta=MG, sha=MG_SHA)
    mapa = G.MapaNav(NAV)
    cfg = CF.valores(json.load(open(RT + "/config_runtime_p99_D2A.json")))
    rango = json.load(open(CAL + "/calibracion_mapa_g1.json"))["rango_probado"]
    R = json.load(open(CAL + "/salidas/esc_central/rellenos.json"))
    cov = {k: R["cov"]["media"][k] for k in PL.COV}
    origen = "RELLENO declarado el 29-nov (rellenos.json → cov → media = 0,5 × el límite aprobado del Summit). No es una medida del G1"
    print("marco que se le pasa a la planta: %r  (PROPUESTO, sin aprobar; sha256 %s…)" % (M, MG_SHA[:12]))
    print("mapa de holguras: %s (sha256 %s…) · huella del Summit" % (os.path.basename(NAV), mapa.sha()[:12]))
    print("supervisor: %s (sha256 %s…) · configuración: σpos ≤ %.4f m, σθ ≤ %.2f°, holgura ≥ %.2f m, recolocaciones ≤ %d"
          % (os.path.basename(S.__file__), sha(S.__file__)[:12], cfg["sigma_pos_max"], cfg["sigma_yaw_max"], cfg["holgura_min"], cfg["max_recolocaciones"]))
    print("incertidumbre que se le pasa: %s" % origen)
    print("rango probado: %s" % rango)
    print("posición objetivo de las políticas de mentira: %s · ¿posición válida para el runtime (rt.politicas.colocable)? %s"
          % (OBJETIVO, "sí" if PO.colocable(mapa, OBJETIVO, cfg) else "no"))
    gm = GM.GemeloDeMentira(os.path.join(CANALES, "_sonda"), PARCHEADO)
    print("renglones del parche que se ejecutan (de %s, sha256 %s…): funciones %s · espera de decisión %s · al congelar %s"
          % (os.path.relpath(PARCHEADO, B), sha(PARCHEADO)[:12], [(n, a, b) for n, a, b in gm.P["_renglones"]["funciones"]],
             gm.P["_renglones"]["espera"], gm.P["_renglones"]["al_congelar"]))
    args = (M, mapa, cfg, rango, cov, origen)
    exp = (GM.DOOR_C[0] - GM.ENG_D * math.cos(math.radians(GM.AXIS)), GM.DOOR_C[1] - GM.ENG_D * math.sin(math.radians(GM.AXIS)))
    obj_m = M.de_puerta(*OBJETIVO); ini_m = M.de_puerta(*INICIO)
    tabla = []

    print("\n================ A. LAS CUATRO POLÍTICAS DE MENTIRA EN LAS TRES OPCIONES ================")
    for op in ("i", "ii", "iii"):
        # ---- siempre Cross (la B1 de verdad: rt.politicas.PoliticaB1)
        n = "%s_cross" % op
        reg, pl, gem, exc = corre(n, op, PO.PoliticaB1(), *args)
        ec = empieza_a_cruzar(gem)
        comprueba(n, "el episodio acaba en Cross y la pila dice «reached»", bool(reg) and reg["resultado"] == "Cross" and reg["cruce"]["estado"] == "SUCCEEDED")
        comprueba(n, "sin recolocaciones y con una sola travesía", bool(reg) and reg["n_recolocaciones"] == 0 and gem.n == 1)
        if ec:
            d_ini = math.hypot(ec[0][0] - ini_m[0], ec[0][1] - ini_m[1]); d_exp = math.hypot(ec[0][0] - exp[0], ec[0][1] - exp[1])
            tabla.append((op, "siempre Cross", INICIO, M.a_puerta(*ec[0]), d_ini, d_exp))
            if op == "ii":
                comprueba(n, "(ii) empieza a cruzar DONDE se le puso (a %.3f m)" % d_ini, d_ini < 1e-6)
            else:
                comprueba(n, "(%s) NO empieza a cruzar donde se le puso (a %.3f m) sino en el disco de la pila (a %.3f m de su punto previo)"
                          % (op, d_ini, d_exp), d_ini > 0.05 and d_exp <= GM.ENG_TOL + 1e-6)
        if op == "iii" and reg:
            e1 = reg["decisiones"][0]["estado"]
            comprueba(n, "(iii) el estado de decisión es el de la PARADA de la pila, no el de la salida", abs(e1["est_d"] - INICIO[0]) > 0.05)
            comprueba(n, "(iii) la pila acusa que obedeció el «cross»", reg["cruce"].get("decision_obedecida") is True)
        # ---- siempre Abort
        n = "%s_abort" % op
        reg, pl, gem, exc = corre(n, op, SiempreAbort(), *args)
        comprueba(n, "el episodio acaba en Abort", bool(reg) and reg["resultado"] == "Abort" and "cruce" not in reg)
        if op == "iii":
            comprueba(n, "(iii) la pila acabó con «aborted_door_decision» y lo acusa por fichero",
                      gem.tr.res["resultado"] == "aborted_door_decision" and pl.previos[-1]["acuse"]["origen"] == "fichero")
            comprueba(n, "(iii) el robot no pasó el plano de la puerta", M.a_puerta(gem.x, gem.y, gem.yaw)[0] > 0)
        else:
            comprueba(n, "(%s) no se lanzó ninguna travesía y el robot no se movió" % op,
                      gem.n == 0 and math.hypot(gem.x - ini_m[0], gem.y - ini_m[1]) < 1e-9)
        # ---- Target una vez y luego Cross
        n = "%s_target1" % op
        reg, pl, gem, exc = corre(n, op, TargetYLuegoCross(OBJETIVO, 1), *args)
        ec = empieza_a_cruzar(gem)
        comprueba(n, "dos decisiones (Target, Cross), una recolocación, acaba en Cross y llega",
                  bool(reg) and [d["accion"] for d in reg["decisiones"]] == ["Target", "Cross"] and reg["n_recolocaciones"] == 1
                  and reg["resultado"] == "Cross" and reg["cruce"]["estado"] == "SUCCEEDED")
        if reg and len(reg["decisiones"]) == 2:
            e1, e2 = reg["decisiones"][0]["estado"], reg["decisiones"][1]["estado"]
            dif = math.hypot(e2["est_d"] - OBJETIVO[0], e2["est_l"] - OBJETIVO[1])
            mov = math.hypot(e2["est_d"] - e1["est_d"], e2["est_l"] - e1["est_l"])
            if op == "iii":
                print("    (iii) segunda decisión: a %.3f m de la posición pedida y a %.3f m (%.1f° de rumbo) del estado de la primera"
                      % (dif, mov, abs(e2["est_theta"] - e1["est_theta"])))
                comprueba(n, "(iii) tras el Target, el estado de la decisión siguiente NO es la posición pedida (queda a %.3f m)" % dif, dif > 0.05)
            else:
                comprueba(n, "(%s) tras el Target, el estado de la decisión siguiente ES la posición pedida (a %.4f m)" % (op, dif), dif < 1e-3)
        if ec:
            d_obj = math.hypot(ec[-1][0] - obj_m[0], ec[-1][1] - obj_m[1]); d_exp = math.hypot(ec[-1][0] - exp[0], ec[-1][1] - exp[1])
            tabla.append((op, "Target y luego Cross", OBJETIVO, M.a_puerta(*ec[-1]), d_obj, d_exp))
            if op == "ii":
                comprueba(n, "(ii) empieza a cruzar en la posición pedida (a %.3f m)" % d_obj, d_obj < 1e-6)
            else:
                comprueba(n, "(%s) empieza a cruzar a %.3f m de la posición pedida, dentro del disco de la pila (a %.3f m de su punto previo)"
                          % (op, d_obj, d_exp), d_obj > 0.05 and d_exp <= GM.ENG_TOL + 1e-6)
        # ---- Target siempre
        n = "%s_target_siempre" % op
        reg, pl, gem, exc = corre(n, op, TargetYLuegoCross(OBJETIVO, None), *args)
        comprueba(n, "tres decisiones Target, dos recolocaciones y Abort por el máximo de recolocaciones",
                  bool(reg) and [d["accion"] for d in reg["decisiones"]] == ["Target"] * 3 and reg["n_recolocaciones"] == 2
                  and reg["resultado"] == "Abort" and reg["motivo_fin"] == "maximum number of re-staging attempts reached")
        comprueba(n, "travesías lanzadas: %d (se esperaban %d)" % (gem.n, 3 if op == "iii" else 0), gem.n == (3 if op == "iii" else 0))

    print("\n================ B. LO QUE PUEDE SALIR MAL ================")
    # el fallo tiene que darse al poner el OBJETIVO, no la salida: se arma después de preparar
    for nom, falla, err, espera_sis, espera_motivo in (
            ("F1_poner_falla_sistema", "sistema", (0, 0, 0), True, "posición objetivo no colocada (fallo del sistema)"),
            ("F2_poner_choca", "choque", (0, 0, 0), False, "no safe accepted state can be reached (choque al colocar)"),
            ("F3_poner_queda_a_10_cm", None, (0.10, 0.0, 0.0), True, "posición objetivo no colocada (fallo del sistema)")):
        gem = GM.GemeloDeMentira(os.path.join(CANALES, nom), PARCHEADO)
        pl = PL.planta("i", marco=M, mapa=mapa, incertidumbre=cov, origen_incertidumbre=origen, lee_pose=gem.lee_pose, pon=gem.pon,
                       lanza=gem.lanza, para=gem.para, tope_cruce_s=TOPE_CRUCE, tol_coloca=TOL, reloj=gem.reloj, duerme=gem.duerme)
        print("\n--- %s · opción (i) · Target una vez" % nom)
        pl.prepara(INICIO)
        gem.pon_falla, gem.pon_error = falla, err                                # a partir de aquí, poner el robot sale mal
        reg = S.episodio(TargetYLuegoCross(OBJETIVO, 1), pl, mapa, cfg, rango, reloj=gem.reloj)
        c = reg["colocaciones"][-1]
        print("    colocación: ok %s · motivo %s · error %s m · %s" % (c["ok"], c["motivo"], c["error_m"], c.get("detalle", "")))
        print("    resultado: %s · %s · sistema %s" % (reg["resultado"], reg["motivo_fin"], reg["sistema"]))
        comprueba(nom, "Abort con «%s» y sistema = %s" % (espera_motivo, espera_sis),
                  reg["resultado"] == "Abort" and reg["motivo_fin"] == espera_motivo and reg["sistema"] is espera_sis and gem.n == 0)

    n = "F4_cruce_atascado"
    reg, pl, gem, exc = corre(n, "i", PO.PoliticaB1(), *args, gem_kw=dict(cruce="atasco"))
    comprueba(n, "la planta corta la travesía al pasar el tope: TIEMPO, la pila deja «aborted», el robot antes del plano",
              bool(reg) and reg["cruce"]["estado"] == "TIEMPO" and reg["cruce"]["resultado_pila"] == "aborted"
              and reg["cruce"]["donde_acabo"] == "antes_del_plano")

    n = "F4b_cruce_con_choque_contado"
    reg, pl, gem, exc = corre(n, "i", PO.PoliticaB1(), *args, gem_kw=dict(cruce="choca"))
    comprueba(n, "llega pero la pila cuenta un choque: clase «llego_con_choque_detectado»",
              bool(reg) and reg["cruce"]["estado"] == "SUCCEEDED" and reg["cruce"]["clase_g1"] == "llego_con_choque_detectado")

    n = "F5_sin_incertidumbre"
    reg, pl, gem, exc = corre(n, "i", PO.PoliticaB1(), M, mapa, cfg, rango, None, "no se le pasa ninguna")
    comprueba(n, "sin incertidumbre NADIE cruza, tampoco B1: Abort por la guarda",
              bool(reg) and reg["resultado"] == "Abort" and reg["motivo_fin"] == "localisation uncertainty unavailable" and gem.n == 0)

    n = "F6_no_se_lee_la_pose"
    reg, pl, gem, exc = corre(n, "i", PO.PoliticaB1(), *args, gem_kw=dict(lee_falla=True))
    comprueba(n, "si no se puede leer la pose, la salida no se da por colocada y no se corre el episodio", reg is None and gem.n == 0)

    n = "F7_ii_la_pila_no_tiene_solo_cruce"
    reg, pl, gem, exc = corre(n, "ii", PO.PoliticaB1(), *args, gem_kw=dict(con_solo_cruce=False))
    comprueba(n, "(ii) con la pila de HOY: quien lanza se niega y sale SIN_LANZAR, no un resultado", exc is not None and exc.startswith("SIN_LANZAR") and gem.n == 0)

    n = "F8_iii_la_rutina_no_llega_a_pararse"
    reg, pl, gem, exc = corre(n, "iii", PO.PoliticaB1(), *args, gem_kw=dict(parada="no"))
    comprueba(n, "(iii) el parche acaba la travesía («rutina») y el cruce sale SIN_PARADA: no cruza sin decisión",
              bool(reg) and reg["cruce"]["estado"] == "SIN_PARADA" and reg["cruce"]["resultado_pila"] == "aborted_door_decision"
              and (reg["cruce"]["acuse"] or {}).get("origen") == "rutina" and reg["cruce"]["donde_acabo"] == "antes_del_plano")

    n = "F9_iii_decision_tardia"
    box = {}
    pol = Envuelta(PO.PoliticaB1(), lambda: box["gem"].duerme(25.0), "mentira:cross_que_tarda_25_s")
    carpeta = os.path.join(CANALES, n); shutil.rmtree(carpeta, ignore_errors=True)
    gem = GM.GemeloDeMentira(carpeta, PARCHEADO); box["gem"] = gem
    pl = PL.planta("iii", marco=M, mapa=mapa, incertidumbre=cov, origen_incertidumbre=origen, lee_pose=gem.lee_pose, pon=gem.pon,
                   lanza=gem.lanza, para=gem.para, tope_cruce_s=TOPE_CRUCE, tol_coloca=TOL, reloj=gem.reloj, duerme=gem.duerme,
                   canal=PL.CanalCarpeta(carpeta), tope_parada_s=TOPE_PARADA)
    print("\n--- %s · opción (iii) · la política tarda 25 s y la pila sólo espera 20" % n)
    pl.prepara(INICIO); reg = S.episodio(pol, pl, mapa, cfg, rango, reloj=gem.reloj); pl.cierra()
    c = reg["cruce"]
    print("    cruce: estado %s · la pila dijo «%s» · acuse %s" % (c["estado"], c["resultado_pila"], {k: c["acuse"].get(k) for k in ("accion", "origen", "espera_s")}))
    comprueba(n, "la pila se cansa de esperar («tiempo»), NO cruza, y la planta lo dice: DECISION_NO_TOMADA",
              c["estado"] == "DECISION_NO_TOMADA" and c["acuse"]["origen"] == "tiempo" and c["resultado_pila"] == "aborted_door_decision"
              and c["donde_acabo"] == "antes_del_plano")

    n = "F10_iii_travesia_cortada_en_plena_espera"
    box = {}
    pol = Envuelta(PO.PoliticaB1(), lambda: box["gem"].para(box["gem"].tr), "mentira:cortan_la_pila_mientras_espera")
    carpeta = os.path.join(CANALES, n); shutil.rmtree(carpeta, ignore_errors=True)
    gem = GM.GemeloDeMentira(carpeta, PARCHEADO); box["gem"] = gem
    pl = PL.planta("iii", marco=M, mapa=mapa, incertidumbre=cov, origen_incertidumbre=origen, lee_pose=gem.lee_pose, pon=gem.pon,
                   lanza=gem.lanza, para=gem.para, tope_cruce_s=TOPE_CRUCE, tol_coloca=TOL, reloj=gem.reloj, duerme=gem.duerme,
                   canal=PL.CanalCarpeta(carpeta), tope_parada_s=TOPE_PARADA)
    print("\n--- %s · opción (iii) · a la pila le llega un Ctrl+C mientras espera la decisión" % n)
    pl.prepara(INICIO); reg = S.episodio(pol, pl, mapa, cfg, rango, reloj=gem.reloj); pl.cierra()
    c = reg["cruce"]
    print("    cruce: estado %s · la pila dijo «%s» · acuse %s · quedan en la carpeta: %s" % (c["estado"], c["resultado_pila"], c["acuse"], sorted(os.listdir(carpeta))))
    comprueba(n, "la pila deja «aborted», no hay acuse, queda un estado.json viejo y la planta lo dice: SIN_ACUSE",
              c["estado"] == "SIN_ACUSE" and c["acuse"] is None and c["resultado_pila"] == "aborted" and "estado.json" in os.listdir(carpeta))
    # el siguiente ensayo con la misma carpeta no puede leer ese estado viejo
    gem.traza.clear()
    reg2 = S.episodio(PO.PoliticaB1(), pl, mapa, cfg, rango, reloj=gem.reloj); pl.cierra()
    comprueba(n, "el ensayo siguiente en la MISMA carpeta no usa el estado viejo: nueva parada, nuevo id, cruza",
              reg2["cruce"]["estado"] == "SUCCEEDED" and len(pl.paradas) == 2 and pl.paradas[0]["id"] != pl.paradas[1]["id"])

    n = "F11_iii_la_pila_no_puede_escribir_su_carpeta"
    estorbo = os.path.join(CANALES, n + "_estorbo"); shutil.rmtree(estorbo, ignore_errors=True)
    if os.path.exists(estorbo):
        os.remove(estorbo)
    os.makedirs(CANALES, exist_ok=True); open(estorbo, "w").write("esto es un fichero, no una carpeta\n")
    reg, pl, gem, exc = corre(n, "iii", PO.PoliticaB1(), *args, gem_kw=dict(carpeta_pila=os.path.join(estorbo, "decide")))
    comprueba(n, "(iii) si la pila no puede crear su carpeta, acaba la travesía («escritura») y no cruza: SIN_PARADA",
              bool(reg) and reg["cruce"]["estado"] == "SIN_PARADA" and reg["cruce"]["resultado_pila"] == "aborted_door_decision"
              and reg["cruce"]["donde_acabo"] == "antes_del_plano" and reg["cruce"]["acuse"] is None)
    ev = [e for e in gem.tr.res["eventos"] if e["kind"] == "door_decision"]
    comprueba(n, "y lo deja escrito en su registro: evento door_decision con origen «escritura»", bool(ev) and ev[-1]["origen"] == "escritura")

    print("\n--- F12 · las funciones del parche con ficheros raros (se llaman directamente)")
    carpeta = os.path.join(CANALES, "F12"); shutil.rmtree(carpeta, ignore_errors=True); os.makedirs(carpeta)
    gem = GM.GemeloDeMentira(carpeta, PARCHEADO); lee = gem.P["_decide_lee"]
    comprueba("F12", "sin decision.json → todavía nada", lee("id1") is None)
    open(os.path.join(carpeta, "decision.json"), "w").write('{"id": "id1", "accion": "cro')
    comprueba("F12", "decision.json a medio escribir → todavía nada (se mira en el tic siguiente)", lee("id1") is None)
    open(os.path.join(carpeta, "decision.json"), "w").write('{"id": "otra_parada", "accion": "cross"}')
    comprueba("F12", "decisión de OTRA parada (otro id) → no se obedece", lee("id1") is None)
    open(os.path.join(carpeta, "decision.json"), "w").write('{"id": "id1", "accion": "adelante"}')
    comprueba("F12", "acción que no se entiende → se toma como abort", (lee("id1") or ("",))[0] == "abort")
    open(os.path.join(carpeta, "decision.json"), "w").write('["cross"]')
    comprueba("F12", "un JSON que no es un objeto → todavía nada", lee("id1") is None)
    open(os.path.join(carpeta, "decision.json"), "w").write('{"accion": "cross"}')
    comprueba("F12", "OJO: una decisión SIN id se obedece (escrita a mano vale para cualquier parada)", (lee("id1") or ("",))[0] == "cross")
    # una decisión sin id dejada ANTES de la parada: el trozo «al congelar» la borra
    reg, pl, gem, exc = None, None, None, None
    carpeta = os.path.join(CANALES, "F12b"); shutil.rmtree(carpeta, ignore_errors=True); os.makedirs(carpeta)
    gem = GM.GemeloDeMentira(carpeta, PARCHEADO)
    gem.pon(*M.de_puerta(*INICIO)); tr = gem.lanza("rutina_entera", True)
    open(os.path.join(carpeta, "decision.json"), "w").write('{"accion": "cross"}')          # vieja, sin id, antes de congelar
    gem.duerme(15.0)
    est = json.load(open(os.path.join(carpeta, "estado.json"))) if os.path.exists(os.path.join(carpeta, "estado.json")) else None
    comprueba("F12", "una decisión sin id dejada ANTES de la parada se borra al congelar: la pila espera (no cruza con ella)",
              est is not None and tr.vivo() and not os.path.exists(os.path.join(carpeta, "decision.json")) and gem.T["eng"].get("dec") == "espera")
    gem.duerme(21.0)
    comprueba("F12", "y sin decisión nueva en 20 s acaba sin cruzar («tiempo»)", (not tr.vivo()) and tr.res["resultado"] == "aborted_door_decision")
    print("    estado.json que escribe el parche (claves): %s" % sorted(est.keys()))

    print("\n================ C. DESDE DÓNDE EMPIEZA A CRUZAR (gemelo de mentira; marco propuesto del gemelo) ================")
    print("  punto previo nominal de la pila en ese marco: (d %+.3f; l %+.3f; θ %+.2f°); su disco de llegada mide %.2f m"
          % (*M.a_puerta(exp[0], exp[1], GM.AXIS), GM.ENG_TOL))
    print("  %-5s %-22s %-24s %-34s %-22s %s" % ("opción", "política", "el robot se puso en", "empezó a cruzar en", "a … m de donde se puso", "a … m del previo de la pila"))
    for op, pol, donde, ec, d1, d2 in tabla:
        print("  (%-3s) %-22s %-24s (d %+.3f; l %+.3f; θ %+6.1f°)   %-22.3f %.3f" % (op, pol, donde, ec[0], ec[1], ec[2], d1, d2))
    print("\nRESULTADO DE LA PRUEBA EN SECO: %s" % ("TODO PASA" if not FALLOS else "NO PASA (%d): %s" % (len(FALLOS), FALLOS)))
    json.dump(dict(fallos=FALLOS, tabla=[dict(opcion=a, politica=b, se_puso_en=list(c), empieza_a_cruzar=[round(v, 4) for v in d],
                                              a_m_de_donde_se_puso=round(e, 4), a_m_del_previo_de_la_pila=round(f, 4))
                                         for a, b, c, d, e, f in tabla]),
              open(os.path.join(B, "salidas", "prueba_lazo_en_seco.json"), "w"), indent=1, ensure_ascii=False)
    return 1 if FALLOS else 0


if __name__ == "__main__":
    sys.exit(main())
