#!/usr/bin/env python3
"""Aplica a los guiones de la prueba de humo los siete cambios que pidió la revisión en contra (Opus, 30-nov-2026,
revision_opus/REVISION_PLAN_HUMO.md, «Cambiar ANTES de correr»). Lo escribe y lo corre quien encarga, no el revisor.
Cada cambio comprueba que su texto de partida está una sola vez; si no, se para sin escribir nada.

    /usr/bin/python3 -I -B aplica_revision_1200.py
"""
import os
import sys

B = "/Users/adrianlendinezibanez/Documents/_agentes/exp2-g1-gemelo-lazo-2026-11-30/b_lazo"
HG, HT, PL = B + "/humo/humo_gemelo.py", B + "/humo/humo_travesia.sh", B + "/PLAN_HUMO_GEMELO.md"


def cambia(texto, pares, nombre):
    for viejo, nuevo in pares:
        n = texto.count(viejo)
        if n != 1:
            sys.exit("%s: el texto de partida aparece %d veces (debe ser 1): %r" % (nombre, n, viejo[:90]))
        texto = texto.replace(viejo, nuevo)
    return texto


# ------------------------------------------------------------------------------------------------ humo_gemelo.py
hg = open(HG, encoding="utf-8").read()
hg = cambia(hg, [
    # 1 · el último /odom, con un hilo que lee sin parar (revisión P4b)
    ('''class Puente:
    """Cliente mínimo de rosbridge: lee /odom y publica /cmd_vel. Nada más."""

    def __init__(self, url=URL):
        import websocket                     # el mismo paquete que usa la pila (g1_sim_adapter.py:83)
        self.ws = websocket.create_connection(url, timeout=5)
        self.ws.send(json.dumps({"op": "subscribe", "topic": "/odom", "type": "nav_msgs/Odometry", "throttle_rate": 100, "queue_length": 1}))
        self.ws.send(json.dumps({"op": "advertise", "topic": "/cmd_vel", "type": "geometry_msgs/Twist"}))

    def odom(self, espera=5.0):
        fin = time.time() + espera
        while time.time() < fin:
            m = json.loads(self.ws.recv())
            if m.get("op") == "publish" and m.get("topic") == "/odom":
                p = m["msg"]["pose"]["pose"]; tw = m["msg"]["twist"]["twist"]
                return dict(x=p["position"]["x"], y=p["position"]["y"], z=p["position"]["z"], yaw=yaw_de(p["orientation"]),
                            vx=tw["linear"]["x"], vy=tw["linear"]["y"], wz=tw["angular"]["z"], t=time.time())
        raise RuntimeError("no llega /odom por %s en %.0f s" % (URL, espera))
''',
     '''class Puente:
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
'''),
    ('''    def cierra(self):
        try:
            self.ws.close()''',
     '''    def cierra(self):
        self._vivo = False
        try:
            self.ws.close()'''),
    # 7 · el mundo se llama «lab» (lab.world:3), también al leer la pose
    ('''CONTENEDOR = os.environ.get("HUMO_CONTENEDOR", "g1sim")''',
     '''CONTENEDOR = os.environ.get("HUMO_CONTENEDOR", "g1sim")
MUNDO = "lab"                               # lab.world:3 («<world name="lab">»); `gz model --world-name` (revisión, P4a)'''),
    ('''        r = subprocess.run(["docker", "exec", CONTENEDOR, "gz", "model", "--model-name=%s" % ENTIDAD, "-p"],''',
     '''        r = subprocess.run(["docker", "exec", CONTENEDOR, "gz", "model", "--world-name=%s" % MUNDO, "--model-name=%s" % ENTIDAD, "-p"],'''),
    ('''        orden = ["docker", "exec", CONTENEDOR, "gz", "model", "--model-name=%s" % ENTIDAD, "--pose-x=%.4f" % x, "--pose-y=%.4f" % y,''',
     '''        orden = ["docker", "exec", CONTENEDOR, "gz", "model", "--world-name=%s" % MUNDO, "--model-name=%s" % ENTIDAD,
                 "--pose-x=%.4f" % x, "--pose-y=%.4f" % y,'''),
    # un `gz` que no contesta ya no tira el guion con una traza: se apunta y `ok` sale falso
    ('''    for o in pasos:
        r = subprocess.run(o, capture_output=True, text=True, timeout=120)
        salida.append(dict(orden=" ".join(o)[:200], rc=r.returncode, dice=(r.stdout + r.stderr).strip()[-300:]))
        if r.returncode != 0:
            break''',
     '''    for o in pasos:
        try:
            r = subprocess.run(o, capture_output=True, text=True, timeout=120)
        except subprocess.TimeoutExpired:
            salida.append(dict(orden=" ".join(o)[:200], rc=None,
                               dice="sin respuesta en 120 s: puede quedar un proceso dentro del contenedor hasta «docker stop g1sim»"))
            break
        salida.append(dict(orden=" ".join(o)[:200], rc=r.returncode, dice=(r.stdout + r.stderr).strip()[-300:]))
        if r.returncode != 0:
            break'''),
    # `quieto` no manda ceros encima de una travesía en marcha (revisión, P4d)
    ('''def cmd_quieto(a):
    p = Puente();''',
     '''def cmd_quieto(a):
    vivos = travesia_en_marcha()
    if vivos and not a.aun_asi:
        print("hay una travesía de la pila en marcha (procesos nº %s): no se manda cero encima de ella (--aun-asi lo fuerza)" % vivos)
        return 3
    p = Puente();'''),
    # 3 y 6 · resumen: la travesía por su etiqueta, y la regla de la pregunta 3 con el `off` de door_center
    ('''def resumen(rec, marco, puesto=None):''', '''def resumen(rec, marco, puesto=None, pila=None):'''),
    ('''    clases = [e.get("kind") for e in E]
    out["door_crossed"] = "door_crossed" in clases''',
     '''    dc = next((e for e in E if e.get("kind") == "door_center"), None)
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
    out["door_crossed"] = "door_crossed" in clases'''),
    ('''    f = a.dataset
    if not f:
        c = sorted(x for x in os.listdir(a.ultimo) if x.startswith("2") and x.endswith((".json",)) and "_ours_" in x
                   and x.rsplit("_", 1)[-1] in ("A.json", "B.json"))
        if not c:
            print("no hay travesías en %s" % a.ultimo); return 3
        f = os.path.join(a.ultimo, c[-1])
    rec = json.load(open(f))
    out = dict(fichero=os.path.basename(f), marco=a.marco, puesto=a.puesto)
    out.update(resumen(rec, a.marco, a.puesto))''',
     '''    f = a.dataset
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
    out.update(resumen(rec, a.marco, a.puesto, a.pila))'''),
    ('''    s = sub.add_parser("quieto"); s.add_argument("--secs", type=float, default=3.0); s.set_defaults(f=cmd_quieto)''',
     '''    s = sub.add_parser("quieto"); s.add_argument("--secs", type=float, default=3.0)
    s.add_argument("--aun-asi", dest="aun_asi", action="store_true"); s.set_defaults(f=cmd_quieto)'''),
    ('''    s.add_argument("--puesto", type=float, nargs=3, metavar=("X", "Y", "YAW")); s.set_defaults(f=cmd_resumen)''',
     '''    s.add_argument("--puesto", type=float, nargs=3, metavar=("X", "Y", "YAW")); s.add_argument("--arm")
    s.add_argument("--pila", type=float, nargs=4, metavar=("CX", "CY", "EJE", "ENG_D"))
    s.set_defaults(f=cmd_resumen)'''),
], "humo_gemelo.py")

# ------------------------------------------------------------------------------------------------ humo_travesia.sh
ht = open(HT, encoding="utf-8").read()
ht = cambia(ht, [
    ('''#   3. si se da HUMO_RUIDO=1,''',
     '''#   5. (30-nov, revisión en contra P2.1) se QUITA G1_PERC tras cargar la pila común: apuntaba al servidor de percepción de
#      la máquina (127.0.0.1:8008), que no es de esta prueba. En el gemelo no hay cámara y la vista ya va apagada
#      (G1_NOVIS=1, g1_sim_adapter.py:779); lo que cambia es que la pila no espera ~5 s al servidor al arrancar.
#   6. (30-nov, revisión en contra P4e) el registro se busca por su etiqueta (arm), no «el más nuevo».
#   3. si se da HUMO_RUIDO=1,'''),
    ('''  export G1_DOOR_HOLD_S=2.0 G1_DOOR_HOLD_REF=map
''',
     '''  export G1_DOOR_HOLD_S=2.0 G1_DOOR_HOLD_REF=map
  unset G1_PERC          # ver 5 arriba: que la pila no apunte al servidor de percepción de la máquina
'''),
    ('''f=$(ls -t dataset/2*_ours_B.json 2>/dev/null | head -1)''',
     '''f=$("$PY" - "$ET" <<'BUSCA'
import json, os, sys
et = sys.argv[1]
c = sorted((x for x in os.listdir("dataset") if x.startswith("2") and x.endswith(("_ours_A.json", "_ours_B.json"))), reverse=True)[:30]
for x in c:
    try:
        if json.load(open(os.path.join("dataset", x))).get("arm") == et:
            print(os.path.join("dataset", x))
            break
    except Exception:
        pass
BUSCA
)'''),
], "humo_travesia.sh")

# ------------------------------------------------------------------------------------------------ PLAN_HUMO_GEMELO.md
pl = open(PL, encoding="utf-8").read()
pl = cambia(pl, [
    ('''> (3) la ruta y la huella de `arranca_gemelo.sh`, comprobadas.
''',
     '''> (3) la ruta y la huella de `arranca_gemelo.sh`, comprobadas.
> **Y a las 12:0x, los siete cambios de la revisión en contra** (`../revision_opus/REVISION_PLAN_HUMO.md`, que BLOQUEABA): (4) `humo_gemelo.py`
> lee el ÚLTIMO /odom con un hilo (antes, el siguiente de la cola: `quieto`, `empuja` y la deriva de `pon` medían mal); (5) `humo_travesia.sh`
> quita `G1_PERC` para que la pila no apunte al servidor de percepción de la máquina (8008); (6) `resumen` busca la travesía por su
> etiqueta (`--arm`) y `pon && travesía && resumen` van encadenados; (7) `find "$DS"/` con barra (`dataset` es un enlace) y comprobaciones
> antes del §2; (8) tras arrancar, no se fía del «spawned»: espera a que conteste /odom y, si no, PARA sin relanzar; (9) la regla de la
> pregunta 3 escrita antes de correr y `resumen` saca el `off` de `door_center`; (10) `gz model --world-name=lab`.
'''),
    ('''MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
''',
     '''MARCO=(-3.438 0.894 152.95); DS=$HOME/Documents/g1_pila_parada/dataset
PILA=(-3.90 1.25 135.0 0.85)    # centro, eje y distancia de enganche de la propia pila (g1_goto.py:234-235, 337-338): sólo para la regla de la pregunta 3
'''),
    ('''  pgrep -af "[g]1_sim_adapter.py|[g]1_goto.py" || echo "ninguna travesía en marcha"; } | tee salidas/ESTADO_ANTES.txt
''',
     '''  pgrep -af "[g]1_sim_adapter.py|[g]1_goto.py" || echo "ninguna travesía en marcha"; } | tee salidas/ESTADO_ANTES.txt
{ echo "dataset -> $(readlink -f "$DS")"; test -w "$DS"/ && echo "dataset escribible" || echo "dataset NO ESCRIBIBLE: PARAR"
  ls -l ~/Documents/g1_pila_parada/goto.log                                   # si pasa de 25 MB la pila lo comprime y lo vacía
  ss -tln | grep -E ':(5900|6080|8765|7777) ' || echo "puertos 5900, 6080, 8765 y 7777 libres"; } | tee -a salidas/ESTADO_ANTES.txt
'''),
    ('''bash "$ARR" 2>&1 | tee salidas/arranque.txt      # tiene que acabar en «spawned: 1» y «== listo»
''',
     '''bash "$ARR" 2>&1 | tee salidas/arranque.txt      # tiene que acabar en «== listo»; el «spawned: 1» NO basta (puede salir de un registro viejo)
for i in $(seq 1 24); do h lee --n 1 >/dev/null 2>&1 && break; sleep 5; done   # hasta 2 min a que conteste /odom
h lee --n 1 | tee -a salidas/arranque.txt || echo "NO CONTESTA /odom: PARAR. NO relanzar el §2 (metería otro simulador): docker stop g1sim y mirar"
'''),
    ('''h lee --n 5                                            # se espera el punto A: (0,99; 0,57; −120,3°), quieto
h pon --puerta 0.65 0 0 --marco "${MARCO[@]}"          # vía «gz model»: mueve el modelo sin borrarlo
#   si responde ok=false: probar la otra vía (borrar y volver a poner, como hace el lanzador)
#   h pon --puerta 0.65 0 0 --marco "${MARCO[@]}" --via spawn
h quieto                                               # ¿se queda donde se le puso?
h empuja --vx 0.10 --secs 2                            # ¿sigue obedeciendo al mando? ¿se para al mandar cero?
h pon --x 0.99 --y 0.57 --yaw -120.3                   # ida y vuelta: al punto A…
h pon --puerta 0.65 0 0 --marco "${MARCO[@]}"          # …y otra vez junto a la puerta
''',
     '''h lee --n 5 | tee -a salidas/Q1.txt                                       # se espera el punto A: (0,99; 0,57; −120,3°), quieto
h pon --puerta 0.65 0 0 --marco "${MARCO[@]}" | tee -a salidas/Q1.txt     # vía «gz model»: mueve el modelo sin borrarlo
#   si responde ok=false: probar la otra vía (borrar y volver a poner, como hace el lanzador)
#   h pon --puerta 0.65 0 0 --marco "${MARCO[@]}" --via spawn | tee -a salidas/Q1.txt
h quieto | tee -a salidas/Q1.txt                                          # ¿se queda donde se le puso?
h empuja --vx 0.10 --secs 2 | tee -a salidas/Q1.txt                       # ¿sigue obedeciendo al mando? ¿se para al mandar cero?
h pon --x 0.99 --y 0.57 --yaw -120.3 | tee -a salidas/Q1.txt              # ida y vuelta: al punto A…
h pon --puerta 0.65 0 0 --marco "${MARCO[@]}" | tee -a salidas/Q1.txt     # …y otra vez junto a la puerta
'''),
    ('''  h resumen --ultimo "$DS" --marco "${MARCO[@]}" --puesto -2.8591 0.5984 152.95 > salidas/HUMO_Q2_$i.resumen.json''',
     '''  h resumen --ultimo "$DS" --arm HUMO_Q2_$i --marco "${MARCO[@]}" --pila "${PILA[@]}" --puesto -2.8591 0.5984 152.95 > salidas/HUMO_Q2_$i.resumen.json'''),
    ('''## 5. Pregunta 3: puesto ya junto a la puerta, ¿qué hace la rutina? (3 min)

```bash
h pon --puerta 0.78 0.10 -11.0 --marco "${MARCO[@]}" | tee -a salidas/Q3.txt && bash humo_travesia.sh HUMO_Q3_c3 150; h quieto
h resumen --ultimo "$DS" --marco "${MARCO[@]}" --puesto -2.789 0.450 141.9 > salidas/HUMO_Q3_c3.resumen.json
h pon --x -3.117 --y 0.733 --yaw 137.8 | tee -a salidas/Q3.txt && bash humo_travesia.sh HUMO_Q3_disco 150; h quieto
h resumen --ultimo "$DS" --marco "${MARCO[@]}" --puesto -3.117 0.733 137.8 > salidas/HUMO_Q3_disco.resumen.json
grep -h -A8 '"parada"' salidas/HUMO_Q3_*.resumen.json; grep -h '"fases_en_orden"' -A12 salidas/HUMO_Q3_c3.resumen.json
```''',
     '''## 5. Pregunta 3: puesto ya junto a la puerta, ¿qué hace la rutina? (3 min)

**Regla escrita ANTES de correr** (umbrales de esta prueba, no del robot ni de las políticas). Con el punto previo que calcula la propia
pila (su centro, su eje y su distancia de enganche, `PILA`, más el `off` de su evento `door_center`): «va a su punto previo» si la
parada (`door_frozen`) queda a ≤ 0,25 m de ese punto y a ≥ 0,25 m de la primera muestra de la travesía; «cruza desde donde se puso»
si la parada queda a < 0,10 m de la primera muestra; si no, «indeterminada». La saca `resumen` en `regla_q3`. El caso que decide es
`HUMO_Q3_c3` (queda a ≥ 0,50 m del punto previo de la pila con cualquier centro medido, revisión P3); `HUMO_Q3_disco` es un testigo
frágil (5,5 cm de margen): si anda unos centímetros, no contradice al código.

```bash
h pon --puerta 0.78 0.10 -11.0 --marco "${MARCO[@]}" | tee -a salidas/Q3.txt && { bash humo_travesia.sh HUMO_Q3_c3 150
  h resumen --ultimo "$DS" --arm HUMO_Q3_c3 --marco "${MARCO[@]}" --pila "${PILA[@]}" --puesto -2.789 0.450 141.9 > salidas/HUMO_Q3_c3.resumen.json; }; h quieto
h pon --x -3.117 --y 0.733 --yaw 137.8 | tee -a salidas/Q3.txt && { bash humo_travesia.sh HUMO_Q3_disco 150
  h resumen --ultimo "$DS" --arm HUMO_Q3_disco --marco "${MARCO[@]}" --pila "${PILA[@]}" --puesto -3.117 0.733 137.8 > salidas/HUMO_Q3_disco.resumen.json; }; h quieto
grep -h -A10 '"regla_q3"' salidas/HUMO_Q3_*.resumen.json; grep -h -A8 '"parada"' salidas/HUMO_Q3_*.resumen.json
```'''),
    ('''  engancha en el primer segundo, anda unos 0,35 m hacia su punto previo''',
     '''  engancha al empezar (el `t` del registro cuenta desde que arranca la pila), anda unos 0,35 m hacia su punto previo'''),
    ('''find "$DS" -maxdepth 1 -name''', '''find "$DS"/ -maxdepth 1 -name'''),
    ('''- **Si se corta la red:**''',
     '''- **Servidor de percepción de la máquina (8008, no es nuestro):** la travesía quita `G1_PERC`, así que la pila no lo llama (revisión, P2.1).
- **Dominio de ROS** [M, 30-nov 11:58]: en la máquina sólo hay dos `map_server` con ROS, en el dominio 39 con CycloneDDS; el contenedor va
  en el 0 por defecto. No se ven entre ellos.
- **Si se corta la red:**'''),
], "PLAN_HUMO_GEMELO.md")

for ruta, texto in ((HG, hg), (HT, ht), (PL, pl)):
    open(ruta, "w", encoding="utf-8").write(texto)
print("aplicados los cambios en humo_gemelo.py, humo_travesia.sh y PLAN_HUMO_GEMELO.md")
