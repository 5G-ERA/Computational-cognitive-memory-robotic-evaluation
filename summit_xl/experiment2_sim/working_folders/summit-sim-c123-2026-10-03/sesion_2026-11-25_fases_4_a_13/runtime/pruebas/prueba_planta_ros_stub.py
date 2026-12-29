#!/usr/bin/env python3
"""O2 (REVISION_I161_I162) · planta_ros.main() con una colocación fallida, en el Mac y SIN ROS · 25-nov-2026.

En el Mac no hay rclpy: se sustituyen rclpy, geometry_msgs, nav2_msgs y los guiones de la recogida (ensayo, ensayo_rc,
celda) por módulos falsos, y los tres trozos de B1 de PlantaROS (arranca_cruce, espera_instante, cancela_y_para) por
versiones sin ROS. Lo que corre DE VERDAD es: planta_ros.main() (el bucle de la cola, la escritura del ensayo y el
cálculo de t_s / t0_pared), PlantaROS.coloca() y rt/supervisor.episodio. La política es una de prueba que pide una
posición objetivo. Comprueba que, si la colocación falla (teletransporte que no llega o choque al colocar):
  · main() no se cae (antes: TypeError en t_s = time.time() - None),
  · el ensayo se escribe con t_s = None, runtime.resultado = Abort y el motivo de la colocación,
  · al relanzar, el ensayo ya está en `hechos` y la cola sigue (no se atasca en él).
Esto NO sustituye a la P2 del banco (RUNTIME_LISTO §7): no hay Nav2, ni AMCL, ni simulador.
  cd runtime && nice -n 15 /usr/bin/python3 -B pruebas/prueba_planta_ros_stub.py
RONDA 4 (26-nov-2026): con tf_pose en el ensayo falso (la copia con_tf_pose de runtime_humo/v2 pasa a ser ésta).
"""
import importlib.util, inspect, json, os, shutil, sys, tempfile, time, types

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R)
RES = []
TMP = []


def ok(nombre, cond, detalle=""):
    RES.append(dict(prueba=nombre, pasa=bool(cond), detalle=detalle))
    print(("PASA   " if cond else "NO PASA") + "  " + nombre + ("  · " + str(detalle) if detalle else ""), flush=True)


# ------------------------------------------------------------------ módulos falsos (sólo lo que planta_ros importa)
def falsos(pon_en_coloca):
    """pon_en_coloca: lista de (ok, choque) que devuelve pon() cada vez que la llama PlantaROS.coloca()."""
    m = {}
    m["rclpy"] = types.SimpleNamespace(init=lambda: None, shutdown=lambda: None,
                                       spin_once=lambda *a, **k: None, spin_until_future_complete=lambda *a, **k: None)
    m["geometry_msgs"] = types.ModuleType("geometry_msgs"); m["geometry_msgs.msg"] = types.SimpleNamespace(Twist=lambda: None)
    m["nav2_msgs"] = types.ModuleType("nav2_msgs"); m["nav2_msgs.action"] = types.SimpleNamespace(NavigateToPose=object)
    ensayo = types.ModuleType("ensayo"); ensayo.TOPE = 45.0; ensayo.O = (0.0, 0.0)
    ensayo.a_puerta = lambda x, y, yaw: (round(x, 4), round(y, 4), round(yaw, 2))
    m["ensayo"] = ensayo
    celda = types.ModuleType("celda"); celda.pose_msg = lambda *a: None; celda.B_XY = (0.0, -1.0); celda.B_YAW = 0.0
    m["celda"] = celda
    cola = list(pon_en_coloca)

    class EnsayoRCFalso:
        def __init__(self):
            self.verdad = (0.65, 0.12, 0.0); self.amcl = (0.65, 0.12, 0.0); self.cov = [4e-4, 0.0, 4e-4, 3e-4]
            self.odv = (0.0, 0.0); self.tv = []; self.tc = []; self.tp = []; self.n_pon = 0

        def tf_pose(self): return self.verdad          # RONDA 4: planta_ros (humo P2 en adelante) pide tf_pose al ensayo
        def gira(self, s): pass
        def limpia(self): pass
        def ajusta(self, e): return True
        def plan(self): return ("OK", 10, 1.0)

        def pon(self, e):
            """La colocación de la condición (desde main) sale bien; la de una posición objetivo (desde coloca) da lo
            que diga la cola del escenario."""
            if inspect.stack()[1].function != "coloca":
                return True, False
            return cola.pop(0) if cola else (True, False)

    ensayo_rc = types.ModuleType("ensayo_rc"); ensayo_rc.EnsayoRC = EnsayoRCFalso
    ensayo_rc.ensayo_v2 = types.SimpleNamespace(SINC=False)
    m["ensayo_rc"] = ensayo_rc
    return m


class PoliticaPideObjetivo:
    """Pide siempre la misma posición objetivo (de prueba)."""
    nombre = "PRUEBA"

    def __init__(self, PO):
        self.PO = PO

    def decide(self, e, ctx):
        return self.PO.Decision(self.PO.TARGET, "prueba: posición objetivo", objetivo=(0.70, 0.0, 0.0))


def corre_main(planta_ros, d, lista, salida):
    argv = ["planta_ros.py", "--lista", lista, "--salida", salida, "--trazas", os.path.join(d, "trazas"),
            "--b1", "SHA_PRUEBA", "--config", "A1", "--politica", "PRUEBA", "--runtime-config",
            os.path.join(R, "config_runtime_defecto.json"), "--rango", os.path.join(d, "rango.json"),
            "--mapa-nav", "NO_SE_ABRE.yaml"]
    # RONDA 6: planta_ros exige --acta, --acta-sha y --congelado-sha (el congelado del runtime con ESE sha); aquí uno de
    # mentira en el temporal (la carga es el doble de arriba, que no mira el acta)
    import hashlib
    cg = os.path.join(d, "congelado.json")
    if not os.path.exists(cg):
        open(cg, "w").write("{}\n")
    planta_ros.CA.CONGELADO = cg
    argv += ["--acta", os.path.join(d, "acta.json"), "--acta-sha", "0" * 64,
             "--congelado-sha", hashlib.sha256(open(cg, "rb").read()).hexdigest()]
    viejo = sys.argv; sys.argv = argv
    try:
        planta_ros.main(); return None
    except Exception as ex:                                  # lo que antes tiraba el proceso
        return "%s: %s" % (type(ex).__name__, ex)
    finally:
        sys.argv = viejo


def escenario(nombre, pon_en_coloca, ruta_planta=None):
    for k in ("planta_ros", "ensayo", "ensayo_rc", "celda"):
        sys.modules.pop(k, None)
    sys.modules.update(falsos(pon_en_coloca))
    if ruta_planta:
        spec = importlib.util.spec_from_file_location("planta_ros", ruta_planta)
        P = importlib.util.module_from_spec(spec); sys.modules["planta_ros"] = P; spec.loader.exec_module(P)
    else:
        import planta_ros as P
    from rt import politicas as PO

    def arranca_cruce(self):
        self.t_envio = time.time(); self.t0 = time.time(); self.clas = None; self.tf_tr = []
    P.PlantaROS.arranca_cruce = arranca_cruce
    P.PlantaROS.espera_instante = lambda self: dict(est_d=0.65, est_l=0.12, est_theta=0.0, cov_xx=4e-4, cov_xy=0.0,
                                                    cov_yy=4e-4, cov_yawyaw=3e-4, left_clearance=0.05,
                                                    right_clearance=0.05, approach_velocity=0.0, angular_velocity=0.0)
    P.PlantaROS.cancela_y_para = lambda self: None
    P.G.MapaNav = type("MapaFalso", (), {"__init__": lambda s, r: None, "carga_memo": lambda s, r: 0})
    P.CA.carga = lambda tipo, rutas, cfg, rango, **kw: (PoliticaPideObjetivo(PO), {}, [])   # RONDA 5: rango_ruta=
    d = tempfile.mkdtemp(prefix="planta_stub_", dir=os.path.join(R, "pruebas"))    # dentro de la sesión; se borra
    TMP.append(d)
    json.dump({"rango": dict(d=[0.47, 0.80], l=[-0.19, 0.19], th=[-18.0, 18.0])}, open(os.path.join(d, "rango.json"), "w"))
    lista, salida = os.path.join(d, "lista.jsonl"), os.path.join(d, "salida.jsonl")
    with open(lista, "w") as f:
        for i in (1, 2):
            f.write(json.dumps(dict(trial_id="STUB%d" % i, d=0.65, l=0.12, th=0.0, retardo_s=0.0)) + "\n")
    err = corre_main(P, d, lista, salida)
    filas = [json.loads(l) for l in open(salida)] if os.path.exists(salida) else []
    return err, filas, (P, d, lista, salida)


def main():
    t0 = time.time()
    for nombre, pon, motivo, sistema in (("teletransporte que no llega", [(False, False)] * 2, "posición objetivo no colocada", True),
                                         ("choque al colocar", [(True, True)] * 2, "choque al colocar", False)):
        err, filas, (P, d, lista, salida) = escenario(nombre, pon)
        ok("O2 · %s: main() no se cae" % nombre, err is None, err or "")
        f1 = filas[0] if filas else {}
        rt_ = f1.get("runtime") or {}
        ok("O2 · %s: los 2 ensayos se escriben, t_s = None y t0_pared = None" % nombre,
           len(filas) == 2 and all("t_s" in x and x["t_s"] is None and x.get("t0_pared") is None for x in filas),
           [(x["trial_id"], x.get("estado"), x.get("t_s")) for x in filas])
        ok("O2 · %s: runtime = Abort con el motivo de la colocación (sistema=%s)" % (nombre, sistema),
           rt_.get("resultado") == "Abort" and motivo in (rt_.get("motivo_fin") or "") and rt_.get("sistema") is sistema
           and rt_.get("n_recolocaciones") == 1, (rt_.get("resultado"), rt_.get("motivo_fin"), rt_.get("sistema")))
        err2 = corre_main(P, d, lista, salida)
        n2 = sum(1 for _ in open(salida))
        ok("O2 · %s: al relanzar, la cola no repite ni se atasca" % nombre, err2 is None and n2 == 2, (err2, n2))
    # control: la versión de antes (copia de las 17:00) SÍ se caía con el mismo escenario
    antes = os.path.join(R, "..", "arreglos", "antes_obligatorios_I161", "planta_ros_antes.py")
    if os.path.exists(antes):
        err, filas, _ = escenario("antes", [(False, False)] * 2, ruta_planta=antes)
        ok("control: la planta_ros.py de antes del arreglo se cae aquí (TypeError) y no escribe el ensayo",
           err is not None and "TypeError" in err and not filas, err)
    for d in TMP:
        shutil.rmtree(d, ignore_errors=True)
    n = sum(r["pasa"] for r in RES)
    print("\n%d de %d pasan · %.1f s" % (n, len(RES), time.time() - t0))
    sys.exit(0 if n == len(RES) else 1)


if __name__ == "__main__":
    main()
