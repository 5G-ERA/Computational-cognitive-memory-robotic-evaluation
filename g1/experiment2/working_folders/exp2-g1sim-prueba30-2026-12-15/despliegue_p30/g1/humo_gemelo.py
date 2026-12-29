#!/usr/bin/env python3
"""Utilidad de la PRUEBA DE HUMO del gemelo del G1 (PLAN_HUMO_GEMELO.md) · BORRADOR del 30-nov-2026.

ESTADO: las órdenes que hablan con el gemelo (lee, quieto, empuja, pon) NO SE HAN CORRIDO NUNCA. Sólo se ha probado en
seco, en el Mac, lo que no necesita gemelo: el paso de marco, el ángulo del cuaternión y `resumen` sobre un registro
inventado (pruebas/prueba_humo_en_seco.py). Se corre en la máquina del gemelo, y SÓLO con el sí de Adrián.

Habla con el simulador por el mismo sitio que la pila: rosbridge en ws://localhost:8765 (g1_sim_adapter.py:43). No toca
la pila, ni su repositorio, ni la imagen, ni el mundo. Para poner el robot usa lo que ya hay dentro del contenedor.

    humo_gemelo.py lee [--n 5]                         pose de /odom (x, y, z, yaw°) y velocidad, n lecturas
    humo_gemelo.py quieto                              manda orden cero y mira que el robot no se mueve
    humo_gemelo.py empuja --vx 0.10 --secs 2           manda un avance corto y luego cero: ¿sigue vivo el mando?
    humo_gemelo.py pon --x X --y Y --yaw GRADOS [--via gz|spawn]        pone el robot en esa pose del MUNDO
    humo_gemelo.py pon --puerta D L THETA --marco OX OY EJE [--via …]   lo mismo, dando la pose en el marco de la puerta
    humo_gemelo.py resumen (--dataset F | --ultimo DIR) --marco OX OY EJE [--puesto X Y YAW]
                                                       qué hizo la última travesía, en el marco de la puerta

El marco (origen y eje) se pasa SIEMPRE por la línea de órdenes: aquí no hay ningún número de la puerta escrito.
Las tolerancias de `pon` (--tol-m, --tol-deg) son de la comprobación del teletransporte, no del robot.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time

URL = os.environ.get("G1_SIM_URL", "ws://localhost:8765")
CONTENEDOR = os.environ.get("HUMO_CONTENEDOR", "g1sim")
MUNDO = "lab"                               # lab.world:3 («<world name="lab">»); `gz model --world-name` (revisión, P4a)
ENTIDAD = "g1"                              # lab.launch.py:49 («-entity g1»)
ROS = "source /opt/ros/humble/setup.bash && source /home/ubuntu/g1_ws/install/setup.bash"   # arranca_gemelo.sh:24


def _env(a):
    return (a + 180.0) % 360.0 - 180.0


def yaw_de(q):
    """Rumbo (grados) de un cuaternión {x, y, z, w}: la misma fórmula que g1_sim_adapter.py:525-526."""
    return math.degrees(math.atan2(2 * (q["w"] * q["z"] + q["x"] * q["y"]), 1 - 2 * (q["y"] * q["y"] + q["z"] * q["z"])))


def a_puerta(ox, oy, psi, x, y, yaw):
    """La misma cuenta que guiones/marco_g1.Marco.a_puerta (la igualdad se prueba en seco)."""
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
    dx, dy = x - ox, y - oy
    return -(dx * c + dy * s), -dx * s + dy * c, _env(yaw - psi)


def de_puerta(ox, oy, psi, d, l, th):
    c, s = math.cos(math.radians(psi)), math.sin(math.radians(psi))
    return ox - d * c - l * s, oy - d * s + l * c, _env(th + psi)


class Puente:
    """Cliente mínimo de rosbridge: lee /odom y publica /cmd_vel. Nada más.

    Un hilo lee el socket sin parar y se queda con el ÚLTIMO /odom, como el hilo _rx de la pila (g1_sim_adapter.py:108-126).
    Hasta el 30-nov leía «el siguiente mensaje de la cola», que podía ser de varios tics antes, y `quieto`, `empuja` y la
    deriva de `pon` medían mal (revisión en contra, revision_opus/REVISION_PLAN_HUMO.md, P4b)."""

    def __init__(self, url=URL):
        import threading
        import websocket                     # el mismo paquete que usa la pila (g1_sim_adapter.py:83)
        self.ws = websocket.create_connection(url, timeout=5)
        self._lock = threading.Lock()
        self._ult, self._n, self._vivo, self._fallo = None, 0, True, None
        self.ws.send(json.dumps({"op": "subscribe", "topic": "/odom", "type": "nav_msgs/Odometry", "throttle_rate": 100, "queue_length": 1}))
        self.ws.send(json.dumps({"op": "advertise", "topic": "/cmd_vel", "type": "geometry_msgs/Twist"}))
        self._hilo = threading.Thread(target=self._rx, daemon=True)
        self._hilo.start()

    def _rx(self):
        while self._vivo:
            try:
                m = json.loads(self.ws.recv())
            except Exception as e:           # noqa: BLE001
                if not self._vivo:
                    return
                if type(e).__name__ == "WebSocketTimeoutException":     # 5 s sin mensajes: se sigue esperando
                    continue
                self._fallo = "%s: %s" % (type(e).__name__, e)
                return
            if m.get("op") == "publish" and m.get("topic") == "/odom":
                p = m["msg"]["pose"]["pose"]; tw = m["msg"]["twist"]["twist"]
                o = dict(x=p["position"]["x"], y=p["position"]["y"], z=p["position"]["z"], yaw=yaw_de(p["orientation"]),
                         vx=tw["linear"]["x"], vy=tw["linear"]["y"], wz=tw["angular"]["z"], t=time.time())
                with self._lock:
                    self._ult, self._n = o, self._n + 1

    def odom(self, espera=5.0):
        """El último /odom llegado DESPUÉS de esta llamada: nunca uno de antes de la orden anterior."""
        with self._lock:
            n0 = self._n
        fin = time.time() + espera
        while time.time() < fin:
            with self._lock:
                if self._n > n0:
                    return dict(self._ult)
            if self._fallo:
                raise RuntimeError("se cortó rosbridge en %s: %s" % (URL, self._fallo))
            time.sleep(0.02)
        raise RuntimeError("no llega /odom por %s en %.0f s" % (URL, espera))

    def cmd(self, vx, vy, wz):
        self.ws.send(json.dumps({"op": "publish", "topic": "/cmd_vel",
                                 "msg": {"linear": {"x": vx, "y": vy, "z": 0.0}, "angular": {"x": 0.0, "y": 0.0, "z": wz}}}))

    def cero(self, veces=5):
        for _ in range(veces):
            self.cmd(0.0, 0.0, 0.0); time.sleep(0.1)

    def cierra(self):
        self._vivo = False
        try:
            self.ws.close()
        except Exception:                    # noqa: BLE001
            pass


def lecturas(p, n, cada=0.5):
    out = []
    for i in range(n):
        out.append(p.odom())
        if i < n - 1:
            time.sleep(cada)
    return out


def travesia_en_marcha():
    """¿Hay una travesía de la pila corriendo en esta máquina? (pgrep sin shell: el patrón no se casa consigo mismo)."""
    r = subprocess.run(["pgrep", "-f", "[g]1_sim_adapter.py"], capture_output=True, text=True)
    return [int(x) for x in r.stdout.split()]


def pose_gz():
    """La pose del modelo según el propio simulador (`gz model -p`: x y z giro cabeceo guiñada), o None si no se puede.
    Sirve para comparar con /odom: si coinciden, /odom es la pose del mundo. [H] sin probar."""
    try:
        r = subprocess.run(["docker", "exec", CONTENEDOR, "gz", "model", "--world-name=%s" % MUNDO, "--model-name=%s" % ENTIDAD, "-p"],
                           capture_output=True, text=True, timeout=20)
        v = [float(x) for x in r.stdout.split()]
        return [round(v[0], 4), round(v[1], 4), round(math.degrees(v[5]), 2)] if len(v) == 6 else None
    except Exception:                        # noqa: BLE001
        return None


def cmd_lee(a):
    p = Puente(); L = lecturas(p, a.n); p.cierra()
    for o in L:
        print("x %+.4f  y %+.4f  z %+.4f  yaw %+7.2f°   vx %+.3f vy %+.3f wz %+.3f" % (o["x"], o["y"], o["z"], o["yaw"], o["vx"], o["vy"], o["wz"]))
    print("recorrido entre la primera y la última lectura: %.4f m, %.2f°"
          % (math.hypot(L[-1]["x"] - L[0]["x"], L[-1]["y"] - L[0]["y"]), abs(_env(L[-1]["yaw"] - L[0]["yaw"]))))
    print("pose según el simulador (gz model -p): %s" % pose_gz())
    return 0


def cmd_quieto(a):
    vivos = travesia_en_marcha()
    if vivos and not a.aun_asi:
        print("hay una travesía de la pila en marcha (procesos nº %s): no se manda cero encima de ella (--aun-asi lo fuerza)" % vivos)
        return 3
    p = Puente(); p.cero(); o1 = p.odom(); time.sleep(a.secs); o2 = p.odom(); p.cierra()
    mov = math.hypot(o2["x"] - o1["x"], o2["y"] - o1["y"]); gir = abs(_env(o2["yaw"] - o1["yaw"]))
    print(json.dumps(dict(orden="cero", en_s=a.secs, movido_m=round(mov, 4), girado_deg=round(gir, 2),
                          pose=[round(o2["x"], 4), round(o2["y"], 4), round(o2["yaw"], 2)], quieto=bool(mov < 0.01 and gir < 1.0))))
    return 0 if (mov < 0.01 and gir < 1.0) else 2


def cmd_empuja(a):
    if travesia_en_marcha():
        print("hay una travesía de la pila en marcha: no se empuja"); return 3
    p = Puente(); o1 = p.odom(); t0 = time.time()
    while time.time() - t0 < a.secs:
        p.cmd(a.vx, 0.0, 0.0); time.sleep(0.1)
    p.cero(); time.sleep(1.0); o2 = p.odom(); time.sleep(2.0); o3 = p.odom(); p.cierra()
    r = math.radians(o1["yaw"])
    av = (o2["x"] - o1["x"]) * math.cos(r) + (o2["y"] - o1["y"]) * math.sin(r)
    sigue = math.hypot(o3["x"] - o2["x"], o3["y"] - o2["y"])
    print(json.dumps(dict(vx=a.vx, secs=a.secs, avanzado_m=round(av, 4), esperado_m=round(a.vx * a.secs, 4),
                          movido_despues_de_cero_m=round(sigue, 4), responde=bool(av > 0.25 * a.vx * a.secs), se_para=bool(sigue < 0.01))))
    return 0 if (av > 0.25 * a.vx * a.secs and sigue < 0.01) else 2


def cmd_pon(a):
    if a.puerta:
        if not a.marco:
            print("con --puerta hace falta --marco OX OY EJE"); return 3
        x, y, yaw = de_puerta(a.marco[0], a.marco[1], a.marco[2], *a.puerta)
    else:
        if a.x is None or a.y is None or a.yaw is None:
            print("faltan --x --y --yaw (o --puerta con --marco)"); return 3
        x, y, yaw = a.x, a.y, a.yaw
    vivos = travesia_en_marcha()
    if vivos:
        print("hay una travesía de la pila en marcha (procesos nº %s): no se mueve el robot" % vivos); return 3
    p = Puente(); p.cero(); antes = p.odom()
    z = antes["z"] if a.z is None else a.z
    if a.via == "gz":
        # nombres largos con «=»: así un valor negativo no se toma por otra opción. [H] nombres de `gz help model`, sin probar
        orden = ["docker", "exec", CONTENEDOR, "gz", "model", "--world-name=%s" % MUNDO, "--model-name=%s" % ENTIDAD,
                 "--pose-x=%.4f" % x, "--pose-y=%.4f" % y,
                 "--pose-z=%.4f" % z, "--pose-R=0", "--pose-P=0", "--pose-Y=%.5f" % math.radians(yaw)]
        pasos = [orden]
    else:                                    # borrar el robot y volver a ponerlo, como lo pone lab.launch.py:48-51
        pasos = [["docker", "exec", CONTENEDOR, "bash", "-c",
                  ROS + " && ros2 service call /delete_entity gazebo_msgs/srv/DeleteEntity \"{name: '%s'}\"" % ENTIDAD],
                 ["docker", "exec", CONTENEDOR, "bash", "-c",
                  ROS + " && ros2 run gazebo_ros spawn_entity.py -topic robot_description -entity %s -x %.4f -y %.4f -z 0.05 -Y %.5f -timeout 60"
                  % (ENTIDAD, x, y, math.radians(yaw))]]
    salida = []
    for o in pasos:
        try:
            r = subprocess.run(o, capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            salida.append(dict(orden=" ".join(o)[:200], rc=None,
                               dice="sin respuesta en 120 s: puede quedar un proceso dentro del contenedor hasta «docker stop g1sim»"))
            break
        salida.append(dict(orden=" ".join(o)[:200], rc=r.returncode, dice=(r.stdout + r.stderr).strip()[-300:]))
        if r.returncode != 0:
            break
    time.sleep(a.asienta)
    p.cierra(); p = Puente()                 # tras borrar y poner, el tema /odom lo publica un nodo nuevo
    p.cero(); L = lecturas(p, 3, 1.0); p.cierra()
    d = L[-1]
    err = math.hypot(d["x"] - x, d["y"] - y); errg = abs(_env(d["yaw"] - yaw))
    deriva = math.hypot(L[-1]["x"] - L[0]["x"], L[-1]["y"] - L[0]["y"])
    ok = all(s["rc"] == 0 for s in salida) and err <= a.tol_m and errg <= a.tol_deg and deriva < 0.01
    out = dict(via=a.via, pedida=[round(x, 4), round(y, 4), round(yaw, 2)], antes=[round(antes["x"], 4), round(antes["y"], 4), round(antes["yaw"], 2)],
               leida=[round(d["x"], 4), round(d["y"], 4), round(d["yaw"], 2)], z_antes=round(antes["z"], 4), z_despues=round(d["z"], 4),
               error_m=round(err, 4), error_deg=round(errg, 2), deriva_en_2_s_m=round(deriva, 4), tolerancia=[a.tol_m, a.tol_deg],
               pose_segun_el_simulador=pose_gz(), ok=bool(ok), pasos=salida)
    if a.marco:
        out["leida_en_el_marco"] = [round(v, 4) for v in a_puerta(a.marco[0], a.marco[1], a.marco[2], d["x"], d["y"], d["yaw"])]
    print(json.dumps(out, ensure_ascii=False))
    return 0 if ok else 2


def resumen(rec, marco, puesto=None, pila=None):
    """Lo que hizo una travesía (registro g1_goto_run/v1 de la pila, g1_goto.py:526-531), en el marco de la puerta."""
    ox, oy, psi = marco
    S = rec.get("samples") or []; E = rec.get("events") or []
    ap = lambda x, y, yaw: [round(v, 3) for v in a_puerta(ox, oy, psi, x, y, yaw)]      # noqa: E731
    out = dict(resultado=rec.get("result"), duracion_s=rec.get("duration_s"), choques_que_cuenta_la_pila=(rec.get("summary") or {}).get("collisions"),
               brazo=rec.get("arm"), entorno=rec.get("env"), muestras=len(S),
               variables={k: v for k, v in (rec.get("env_g1") or {}).items() if k.startswith(("G1_DOOR", "G1_SIM", "G1_VCAP", "G1_ENV"))})
    out["eventos"] = [dict(kind=e.get("kind"), t=e.get("t"), puerta=ap(e["x"], e["y"], e.get("yaw", 0.0))[:2]) for e in E]
    if S:
        s0, s1 = S[0], S[-1]
        out["primera_muestra"] = dict(t=s0["t"], mapa=[s0["x"], s0["y"], s0["yaw"]], puerta=ap(s0["x"], s0["y"], s0["yaw"]))
        out["ultima_muestra"] = dict(t=s1["t"], mapa=[s1["x"], s1["y"], s1["yaw"]], puerta=ap(s1["x"], s1["y"], s1["yaw"]))
        if puesto:
            out["primera_muestra"]["a_m_de_donde_se_puso"] = round(math.hypot(s0["x"] - puesto[0], s0["y"] - puesto[1]), 3)
        fases = []
        for s in S:
            f = str(s.get("phase"))
            if fases and fases[-1][0] == f:
                fases[-1][1] += 1
            else:
                fases.append([f, 1])
        out["fases_en_orden"] = ["%s×%d" % (f, n) for f, n in fases]
    eg = next((e for e in E if e.get("kind") == "door_engage"), None)
    fz = next((e for e in E if e.get("kind") == "door_frozen"), None)
    if eg:
        out["engancha"] = dict(t=eg["t"], mapa=[eg["x"], eg["y"]], sentido=eg.get("dir"))
    if fz:
        out["parada"] = dict(t=fz["t"], mapa=[fz["x"], fz["y"], fz.get("yaw")], puerta=ap(fz["x"], fz["y"], fz.get("yaw", 0.0)),
                             rumbo_respecto_a_su_eje=fz.get("he"), quieto_s=fz.get("quieto_s"), referencia=fz.get("ref"))
        antes = [s for s in S if s["t"] <= fz["t"]]
        out["parada"]["andado_hasta_la_parada_m"] = round(sum(math.hypot(b["x"] - a["x"], b["y"] - a["y"]) for a, b in zip(antes, antes[1:])), 3)
        if puesto:
            out["parada"]["a_m_de_donde_se_puso"] = round(math.hypot(fz["x"] - puesto[0], fz["y"] - puesto[1]), 3)
            out["parada"]["giro_respecto_a_como_se_puso_deg"] = round(_env((fz.get("yaw") or 0.0) - puesto[2]), 1)
    dc = next((e for e in E if e.get("kind") == "door_center"), None)
    if dc:
        out["centro_medido"] = dict(t=dc.get("t"), off=dc.get("off"), gap=dc.get("gap"))
    if pila and S:
        # Regla de la pregunta 3, ESCRITA ANTES DE CORRER (PLAN_HUMO_GEMELO.md §5). Punto previo que calcula la propia pila
        # (g1_goto.py:2691-2694): centro y eje de la pila, distancia de enganche y el `off` de su evento door_center.
        cx, cy, eje, engd = pila
        sgn = 1.0 if (eg or {}).get("dir", "AB") == "AB" else -1.0
        ux, uy = math.cos(math.radians(eje)), math.sin(math.radians(eje))
        off = float(dc["off"]) if (dc and dc.get("off") is not None) else 0.0
        px, py = cx - sgn * engd * ux - off * uy, cy - sgn * engd * uy + off * ux
        r = dict(punto_previo_de_la_pila=[round(px, 3), round(py, 3)], off_usado=round(off, 3), sin_door_center=dc is None,
                 regla="«va a su punto previo» si la parada queda a <= 0,25 m de su punto previo y a >= 0,25 m de la primera muestra; "
                       "«cruza desde donde se puso» si la parada queda a < 0,10 m de la primera muestra; si no, «indeterminada»")
        if fz:
            dp = math.hypot(fz["x"] - px, fz["y"] - py); d0 = math.hypot(fz["x"] - S[0]["x"], fz["y"] - S[0]["y"])
            r.update(parada_a_m_del_previo=round(dp, 3), parada_a_m_de_la_primera_muestra=round(d0, 3),
                     lectura=("va a su punto previo" if (dp <= 0.25 and d0 >= 0.25) else
                              "cruza desde donde se puso" if d0 < 0.10 else "indeterminada"))
        else:
            r["lectura"] = "sin parada (no hay door_frozen): no se puede aplicar"
        out["regla_q3"] = r
    clases = [e.get("kind") for e in E]
    out["door_crossed"] = "door_crossed" in clases
    out["door_crossed_geom"] = "door_crossed_geom" in clases
    out["choques"] = [dict(t=e.get("t"), src=e.get("src"), puerta=ap(e["x"], e["y"], 0.0)[:2]) for e in E if e.get("kind") == "collision"]
    return out


def cmd_resumen(a):
    f = a.dataset
    if not f:
        # la travesía se busca POR SU ETIQUETA (arm), no «la más nueva»: si una no dejó registro, no se toma el de otra
        if not a.arm:
            print("con --ultimo hace falta --arm ETIQUETA (la de la travesía)"); return 3
        c = sorted((x for x in os.listdir(a.ultimo) if x.startswith("2") and x.endswith((".json",)) and "_ours_" in x
                    and x.rsplit("_", 1)[-1] in ("A.json", "B.json")), reverse=True)[:30]
        for x in c:
            try:
                if json.load(open(os.path.join(a.ultimo, x))).get("arm") == a.arm:
                    f = os.path.join(a.ultimo, x)
                    break
            except Exception:                # noqa: BLE001
                continue
        if not f:
            print("no hay ninguna travesía con arm=%s entre las %d más nuevas de %s" % (a.arm, len(c), a.ultimo)); return 3
    rec = json.load(open(f))
    if a.arm and rec.get("arm") != a.arm:
        print("el registro %s es de arm=%s, no de %s" % (f, rec.get("arm"), a.arm)); return 3
    out = dict(fichero=os.path.basename(f), marco=a.marco, puesto=a.puesto)
    out.update(resumen(rec, a.marco, a.puesto, a.pila))
    print(json.dumps(out, indent=1, ensure_ascii=False))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="Utilidad de la prueba de humo del gemelo del G1")
    sub = ap.add_subparsers(dest="orden", required=True)
    s = sub.add_parser("lee"); s.add_argument("--n", type=int, default=5); s.set_defaults(f=cmd_lee)
    s = sub.add_parser("quieto"); s.add_argument("--secs", type=float, default=3.0)
    s.add_argument("--aun-asi", dest="aun_asi", action="store_true"); s.set_defaults(f=cmd_quieto)
    s = sub.add_parser("empuja"); s.add_argument("--vx", type=float, default=0.10); s.add_argument("--secs", type=float, default=2.0); s.set_defaults(f=cmd_empuja)
    s = sub.add_parser("pon")
    s.add_argument("--x", type=float); s.add_argument("--y", type=float); s.add_argument("--yaw", type=float); s.add_argument("--z", type=float)
    s.add_argument("--puerta", type=float, nargs=3, metavar=("D", "L", "THETA")); s.add_argument("--marco", type=float, nargs=3, metavar=("OX", "OY", "EJE"))
    s.add_argument("--via", choices=("gz", "spawn"), default="gz"); s.add_argument("--asienta", type=float, default=2.0)
    s.add_argument("--tol-m", dest="tol_m", type=float, default=0.02); s.add_argument("--tol-deg", dest="tol_deg", type=float, default=2.0)
    s.set_defaults(f=cmd_pon)
    s = sub.add_parser("resumen")
    g = s.add_mutually_exclusive_group(required=True); g.add_argument("--dataset"); g.add_argument("--ultimo")
    s.add_argument("--marco", type=float, nargs=3, required=True, metavar=("OX", "OY", "EJE"))
    s.add_argument("--puesto", type=float, nargs=3, metavar=("X", "Y", "YAW")); s.add_argument("--arm")
    s.add_argument("--pila", type=float, nargs=4, metavar=("CX", "CY", "EJE", "ENG_D"))
    s.set_defaults(f=cmd_resumen)
    a = ap.parse_args(argv)
    return a.f(a)


if __name__ == "__main__":
    sys.exit(main())
