#!/usr/bin/env python3
"""Planta del G1 SIMULADO (el gemelo) para rt.supervisor.episodio · 30-nov-2026; usada en las fases 10 a 13 y en la ronda 2;
ronda 3 (3-dic-2026): la caja declarada del mapa y comprueba_pose (M6).

No habla con ROS, ni con docker, ni con la pila, ni con la red: TODO lo que toca el gemelo se le pasa desde fuera como
funciones. Así el mismo código corre en el Mac contra un gemelo de mentira (pruebas/) y, cuando Adrián diga, contra el
gemelo de verdad. El supervisor del Summit (rt/supervisor.py) y la pila del G1 NO se cambian: esta clase le da al
supervisor sus cinco métodos.

    arranca_cruce()     no devuelve nada
    espera_instante()   → estado de decisión: las 9 variables de rt/politicas.VARS + approach_velocity y angular_velocity
    sigue_cruce()       → dict del cruce (queda en reg["cruce"]); «estado» dice cómo acabó
    cancela_y_para()    no devuelve nada
    coloca((d, l, θ))   → dict con «ok» y «motivo» (None | "choque" | "sistema") + lo que se apunta de la colocación
    comprueba_pose(repone) → RONDA 3 (M6): relee la pose tras la decisión y antes de ejecutarla; con repone, si se ha movido
                         más que tol_coloca de la pose de la decisión, la vuelve a poner ahí con `pon` y la relee

QUÉ SE LE PASA DESDE FUERA (ninguno tiene valor por defecto):
    marco          objeto con a_puerta(x, y, yaw) → (d, l, θ) y de_puerta(d, l, θ) → (x, y, yaw): guiones/marco_g1.Marco.
                   En el gemelo será el marco DEL GEMELO; en el robot, el aprobado. Sólo mapa y coordenadas (I187).
    mapa           objeto con lados_puerta(d, l, θ) → (holgura izquierda, holgura derecha) y con su caja DECLARADA en
                   mapa.huella = (fondo, ancho): rt/huella_g1.MapaHuella. RONDA 3 (3-dic, revisión del plan, grave 4): en el
                   bucle es la caja DEL G1 (0,30 × 0,44 m) sobre el mismo mapa de la oficina; un mapa sin caja declarada (un
                   rt/geometria.MapaNav a secas, que mide con la huella del Summit) no se acepta. Hasta la ronda 2 era la huella
                   DEL SUMMIT sobre el mapa de Nav2 DEL SUMMIT.
    incertidumbre  dict con cov_xx, cov_xy, cov_yy, cov_yawyaw, o función(pose_mapa) → ese dict. Esta clase NO inventa su
                   valor: lo que no le den va a None, y entonces la guarda del supervisor dice «no cruza».
    lee_pose()     → (x, y, yaw°) del robot en el mapa de la pila, o (x, y, yaw°, v m/s, w rad/s); None si no se puede leer.
    pon(x, y, yaw) pone el robot en esa pose del MAPA → dict(ok=bool, motivo=None | "choque" | "sistema", …).
    lanza(modo, espera_decision) → manejador de la travesía, con .vivo() → bool y .fin() → dict | None:
                       {"resultado": <result de la pila>, "eventos": [...], "colisiones": n, "duracion_s": s, "fichero": ruta}
                   modo: "rutina_entera" (lo que la pila hace hoy) | "solo_cruce" (NO existe hoy en la pila).
                   espera_decision: True = la pila va con G1_DOOR_DECIDE (parche_decision.diff) y espera en su parada.
    para(manejador)  corta la travesía como un Ctrl+C (la pila escribe su registro y manda STOP) y deja orden cero.
    tope_cruce_s   segundos que se espera, tras «Cross», a que la travesía acabe. Depende del cuerpo: no se fija aquí.
    tol_coloca     (metros, grados) que se admiten entre la pose pedida y la leída al poner el robot.

LAS TRES OPCIONES DE «QUÉ HACE DE B1 EN EL G1» (LAZO_GEMELO_G1.md, B3). Elegir es cosa de Renxi y Adrián; aquí van separadas:
    PlantaG1Gemelo        opción (i)   TERMINADA: se decide donde se PONE el robot, parado; «Cross» lanza la rutina de
                                       puerta ENTERA de la pila común desde ahí. No pide tocar la pila.
    PlantaG1SoloCruce     opción (ii)  AISLADA: igual, pero «Cross» pide a la pila SÓLO EL CRUCE desde donde está.
                                       La pila no tiene ese modo: la función `lanza` de verdad no puede cumplirlo hoy.
    PlantaG1ParadaPropia  opción (iii) AISLADA: se decide en la PARADA PROPIA de la rutina (door_frozen); «Cross» = la
                                       pila sigue. Pide el parche de la pila (parche_decision.diff) y un `canal`.
(En el borrador de las 09:30 se llamaban L1, L3 y L2, en ese orden.)

DIFERENCIA CON EL SUMMIT QUE HAY QUE SABER (opción i): el Summit decide en el instante de §7.3 (primera d estimada ≤ 0,80 m,
con B1 ya en marcha). Aquí se decide con el robot PARADO donde se le puso. Si se le pone con d ≤ 0,80 es el mismo estado
(«o el envío si ya lo está», supervisor.py:13); si se le pone más lejos, NO: aquí no hay tramo de aproximación.
"""
import json
import math
import os
import time

COV = ("cov_xx", "cov_xy", "cov_yy", "cov_yawyaw")
MODOS = ("rutina_entera", "solo_cruce")


def _env(a):
    return (a + 180.0) % 360.0 - 180.0


def clasifica_final(fin, fuera_de_tiempo=False, d_final=None):
    """Clasifica cómo acabó una travesía con las PALABRAS DE LA PILA, sin umbrales nuestros.

    fin: lo que da .fin() del manejador (o None). Devuelve (estado, clase, donde_acabo):
      estado       SUCCEEDED (la pila dijo «reached») | ABORTED | TIEMPO (la cortamos nosotros) | SIN_REGISTRO
      clase        llego_sin_choque_detectado | llego_con_choque_detectado | llego_sin_recuento | no_llego_tiempo |
                   no_llego | no_cruzo_por_decision | sin_registro
      donde_acabo  antes_del_plano | pasado_el_plano | None   (signo de la d de la pose final; sin umbral)
    «choque detectado» es el recuento de la pila (parón de odometría o IMU, g1_goto.py:2410-2421), no una verdad del
    simulador. Pasar de aquí a las categorías de §5.2 del protocolo NO se hace en este fichero: no está decidido."""
    donde = None if d_final is None else ("antes_del_plano" if d_final > 0 else "pasado_el_plano")
    res = (fin or {}).get("resultado")
    if fuera_de_tiempo:
        return "TIEMPO", "no_llego_tiempo", donde
    if res is None:
        return "SIN_REGISTRO", "sin_registro", donde
    if res == "reached":
        n = fin.get("colisiones")
        return "SUCCEEDED", ("llego_sin_recuento" if n is None else "llego_sin_choque_detectado" if n == 0
                             else "llego_con_choque_detectado"), donde
    if res == "aborted_door_decision":
        return "ABORTED", "no_cruzo_por_decision", donde
    return "ABORTED", "no_llego", donde


class CanalCarpeta:
    """El lado del SUPERVISOR del intercambio por ficheros con la pila (sólo opción iii, parche_decision.diff). Vale
    cuando el supervisor y la pila ven la MISMA carpeta. Si corren en máquinas distintas hace falta otro canal."""

    def __init__(self, carpeta):
        self.carpeta = carpeta

    def _ruta(self, n):
        return os.path.join(self.carpeta, n)

    def limpia(self):
        os.makedirs(self.carpeta, exist_ok=True)
        for n in ("estado.json", "decision.json", "acuse.json"):
            try:
                os.remove(self._ruta(n))
            except FileNotFoundError:
                pass

    def _lee(self, n):
        try:
            with open(self._ruta(n)) as fh:
                d = json.load(fh)
        except (OSError, ValueError):
            return None                     # no está todavía, o a medio escribir
        return d if isinstance(d, dict) else None

    def estado(self):
        return self._lee("estado.json")

    def acuse(self):
        return self._lee("acuse.json")

    def decide(self, ident, accion, motivo, t_pared):
        """decision.json de una vez (temporal + os.replace), con el id de la parada a la que contesta."""
        tmp = self._ruta(".decision.%d.tmp" % os.getpid())
        with open(tmp, "w") as fh:
            json.dump(dict(id=ident, accion=accion, motivo=motivo, t_pared=t_pared), fh)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, self._ruta("decision.json"))


class PlantaG1Gemelo:
    """Opción (i): se decide donde se PONE el robot, parado; «Cross» lanza la rutina de puerta ENTERA. Terminada."""
    opcion = "i"
    modo_cross = "rutina_entera"

    def __init__(self, *, marco, mapa, incertidumbre, lee_pose, pon, lanza, para, tope_cruce_s, tol_coloca,
                 origen_incertidumbre=None, espera_para_s=5.0, paso_s=0.05, reloj=time.time, duerme=time.sleep):
        if getattr(mapa, "huella", None) is None:                               # RONDA 3: la caja tiene que ir declarada
            raise ValueError("planta: el mapa no declara su caja (mapa.huella); usa rt/huella_g1.MapaHuella, no un MapaNav a secas")
        self.marco, self.mapa, self.incertidumbre = marco, mapa, incertidumbre
        self.lee_pose, self.pon, self.lanza, self.para = lee_pose, pon, lanza, para
        self.tope_cruce_s = float(tope_cruce_s)
        self.tol_coloca = (float(tol_coloca[0]), float(tol_coloca[1]))
        self.origen_incertidumbre = origen_incertidumbre                        # texto libre: de dónde sale lo que nos dan
        self.espera_para_s, self.paso_s = float(espera_para_s), float(paso_s)   # esperas de programa, no del cuerpo
        self.reloj, self.duerme = reloj, duerme
        self.pose = None            # (x, y, yaw) en el mapa: la última pose LEÍDA con el robot parado
        self.man = None             # travesía en marcha (manejador), o None
        self.t0 = self.t_envio = None
        self.decidido = False
        self.colocadas, self.previos, self.paradas, self.relecturas = [], [], [], []   # para el registro del ensayo

    # ------------------------------------------------------------------------------------------- leer la pose (común)
    def _lee(self):
        """(x, y, yaw, v, w) leído AHORA; v y w a None si quien lee no los da. RuntimeError si no se puede leer."""
        p = self.lee_pose()
        if p is None:
            raise RuntimeError("SIN_POSE")
        p = tuple(p)
        x, y, yaw = (float(v) for v in p[:3])
        v = float(p[3]) if len(p) > 3 and p[3] is not None else None
        w = float(p[4]) if len(p) > 4 and p[4] is not None else None
        return x, y, yaw, v, w

    # ------------------------------------------------------------------------------------------- estado de decisión (común)
    def _cov(self, pose):
        c = self.incertidumbre(pose) if callable(self.incertidumbre) else self.incertidumbre
        c = c or {}
        return {k: c.get(k) for k in COV}                    # lo que no den desde fuera va a None: aquí no se inventa

    def _estado(self, pose, v, w):
        d, l, th = self.marco.a_puerta(*pose)
        d, l, th = round(d, 4), round(l, 4), round(th, 2)    # como la recogida del Summit (planta_ros.py:68: 4, 4 y 2 decimales)
        lc, rc = self.mapa.lados_puerta(d, l, th)            # RONDA 3: la caja declarada del mapa (la del G1 en el bucle)
        e = dict(est_d=d, est_l=l, est_theta=th, left_clearance=lc, right_clearance=rc,
                 approach_velocity=round(float(v or 0.0), 4), angular_velocity=round(float(w or 0.0), 4))
        e.update(self._cov(pose))
        return e

    def _ocupada(self):
        return self.man is not None and self.man.vivo()

    def _lanza(self, modo, espera_decision):
        """Lanza la travesía. Si quien lanza no puede (p. ej. la pila no tiene ese modo), RuntimeError("SIN_LANZAR: …"),
        como los SIN_SERVIDOR / RECHAZADO de la planta del Summit (planta_ros.py:90, 96): lo recoge quien llama a episodio."""
        if self._ocupada():
            raise RuntimeError("TRAVESIA_EN_MARCHA")
        try:
            return self.lanza(modo, espera_decision)
        except Exception as ex:                                                  # noqa: BLE001
            raise RuntimeError("SIN_LANZAR: %s: %s" % (type(ex).__name__, str(ex)[:160]))

    # ------------------------------------------------------------------------------------------- poner el robot (común)
    def coloca(self, pose):
        """Pone el robot en la posición (d, l, θ) del marco de la puerta con la función `pon`, y LEE dónde quedó."""
        t_ini = self.reloj()
        d, l, th = (float(v) for v in pose)
        x, y, yaw = self.marco.de_puerta(d, l, th)
        out = dict(ok=False, motivo="sistema", pedida_puerta=[d, l, th], pedida_mapa=[round(x, 4), round(y, 4), round(yaw, 2)],
                   leida_mapa=None, ini_puerta=None, error_m=None, error_deg=None, t_pared_ini=round(t_ini, 3))
        if self._ocupada():
            out["detalle"] = "hay una travesía en marcha: no se coloca"
        else:
            try:
                r = dict(self.pon(x, y, yaw) or {})
            except Exception as ex:                                              # noqa: BLE001
                r = dict(ok=False, motivo="sistema", detalle="%s: %s" % (type(ex).__name__, str(ex)[:160]))
            out.update({k: v for k, v in r.items() if k not in ("ok", "motivo")})
            try:
                p = self._lee()
            except RuntimeError:
                p = None
            if p is not None:
                out["leida_mapa"] = [round(p[0], 4), round(p[1], 4), round(p[2], 2)]
                out["ini_puerta"] = [round(v, 4) for v in self.marco.a_puerta(*p[:3])]
                out["error_m"] = round(math.hypot(p[0] - x, p[1] - y), 4)
                out["error_deg"] = round(abs(_env(p[2] - yaw)), 2)
            if not r.get("ok"):
                out["motivo"] = r.get("motivo") or "sistema"                     # "choque" sólo si lo dice quien pone
            elif p is None:
                out["detalle"] = "no se pudo leer la pose después de poner el robot: no se da por colocado"
            elif out["error_m"] > self.tol_coloca[0] or out["error_deg"] > self.tol_coloca[1]:
                out["detalle"] = "el robot no quedó donde se pidió (tolerancia %.3f m, %.1f°)" % self.tol_coloca
            else:
                out.update(ok=True, motivo=None)
            self.pose = None if p is None else p[:3]                             # donde quedó de verdad (o no se sabe)
        out["t_coloca_s"] = round(self.reloj() - t_ini, 2)
        self.colocadas.append(out)
        return out

    prepara = coloca            # la posición de salida del ensayo se pone igual que una posición objetivo (I162)

    # ------------------------------------------------------------------------------------------- M6: la pose antes de ejecutar
    def _deriva(self, p):
        return (round(math.hypot(p[0] - self.pose[0], p[1] - self.pose[1]), 4), round(abs(_env(p[2] - self.pose[2])), 2))

    def comprueba_pose(self, repone):
        """RONDA 3, M6 (decisión 10 de la coordinación): tras la decisión y antes de ejecutarla, relee la pose y la compara con
        la de la decisión (self.pose, la que se leyó en espera_instante). Con repone (antes de un Cross, que sale de esta
        pose): si la deriva pasa de tol_coloca, vuelve a poner el robot en la pose de la decisión con `pon` y la relee; «ok»
        sólo si al final está dentro de tol_coloca. Sin repone (Target, Abort), sólo se apunta. Nada se supone: lo que no se
        puede leer o poner sale con ok False. → dict(ok, deriva_m, deriva_deg, repuesta, despues_m, despues_deg, detalle)."""
        out = dict(ok=False, repone=bool(repone), deriva_m=None, deriva_deg=None, repuesta=False, despues_m=None,
                   despues_deg=None, detalle=None, t_pared=round(self.reloj(), 3))
        self.relecturas.append(out)
        if self.pose is None:
            out["detalle"] = "no hay pose de la decisión con que comparar"
            return out
        try:
            p = self._lee()
        except RuntimeError:
            out["detalle"] = "no se pudo releer la pose"
            return out
        out["deriva_m"], out["deriva_deg"] = self._deriva(p)
        quieto = out["deriva_m"] <= self.tol_coloca[0] and out["deriva_deg"] <= self.tol_coloca[1]
        if quieto or not repone:
            out.update(ok=True, detalle="dentro de la tolerancia" if quieto else "se movió; esta acción no sale de esta pose")
            return out
        if self._ocupada():
            out["detalle"] = "hay una travesía en marcha: no se repone"
            return out
        try:
            r = dict(self.pon(*self.pose) or {})
        except Exception as ex:                                                  # noqa: BLE001
            r = dict(ok=False, detalle="%s: %s" % (type(ex).__name__, str(ex)[:160]))
        out["repuesta"] = True
        out["pon"] = {k: v for k, v in r.items() if k in ("ok", "motivo", "detalle")}
        try:
            q = self._lee()
        except RuntimeError:
            out["detalle"] = "repuesto, pero no se pudo releer la pose"
            return out
        out["despues_m"], out["despues_deg"] = self._deriva(q)
        if r.get("ok") and out["despues_m"] <= self.tol_coloca[0] and out["despues_deg"] <= self.tol_coloca[1]:
            out.update(ok=True, detalle="se movió más que la tolerancia: repuesto en la pose de la decisión")
        else:
            out["detalle"] = "se movió más que la tolerancia y no quedó repuesto"
        return out

    # ------------------------------------------------------------------------------------------- los otros cuatro métodos
    def arranca_cruce(self):
        """Opciones (i) y (ii): no se lanza nada todavía. La travesía sólo arranca si la política dice «Cross»."""
        if self._ocupada():
            raise RuntimeError("TRAVESIA_EN_MARCHA")
        self.man = None; self.t0 = self.reloj(); self.t_envio = None; self.decidido = False

    def espera_instante(self):
        """El estado de decisión: la pose que tiene el robot AHORA, parado (se lee, no se supone)."""
        x, y, yaw, v, w = self._lee()
        self.pose = (x, y, yaw)
        return self._estado(self.pose, v, w)

    def _espera_fin(self, t_ref):
        """Espera a que la travesía acabe. Si pasa el tope, la corta. Devuelve (fuera_de_tiempo, sigue_viva)."""
        fuera = False
        while self.man.vivo():
            if self.reloj() - t_ref > self.tope_cruce_s:
                fuera = True
                self.para(self.man)
                t = self.reloj()
                while self.man.vivo() and self.reloj() - t < self.espera_para_s:   # le deja escribir su registro
                    self.duerme(self.paso_s)
                break
            self.duerme(self.paso_s)
        return fuera, self.man.vivo()

    def _cierra_cruce(self, t_dec, fuera, viva, desde, mas=None):
        f = self.man.fin() if not viva else None
        try:
            p = self._lee()
        except RuntimeError:
            p = None
        fin_puerta = None if p is None else [round(v, 4) for v in self.marco.a_puerta(*p[:3])]
        est, clase, donde = clasifica_final(f, fuera, None if fin_puerta is None else fin_puerta[0])
        if viva:
            est, clase = "SIGUE_VIVA", "sin_registro"                            # no se pudo parar: hay que mirarlo a mano
        clases = [x.get("kind") for x in ((f or {}).get("eventos") or [])]
        out = dict(estado=est, clase_g1=clase, donde_acabo=donde, t_s=round(self.reloj() - self.t0, 2),
                   t_envio=None if self.t_envio is None else round(self.t_envio, 3), t0_pared=round(self.t0, 3),
                   t_decision=round(t_dec, 3), t_fin_pared=round(self.reloj(), 3), opcion=self.opcion, modo=self.modo_cross,
                   desde_mapa=None if desde is None else [round(desde[0], 4), round(desde[1], 4), round(desde[2], 2)],
                   desde_puerta=None if desde is None else [round(v, 4) for v in self.marco.a_puerta(*desde)],
                   fin_mapa=None if p is None else [round(p[0], 4), round(p[1], 4), round(p[2], 2)], fin_puerta=fin_puerta,
                   resultado_pila=(f or {}).get("resultado"), colisiones_pila=(f or {}).get("colisiones"),
                   cruzo_evento="door_crossed" in clases, cruzo_geom="door_crossed_geom" in clases,
                   parada_de_la_pila=next(({k: e.get(k) for k in ("t", "x", "y", "yaw")} for e in ((f or {}).get("eventos") or [])
                                           if e.get("kind") == "door_frozen"), None),
                   duracion_pila_s=(f or {}).get("duracion_s"), fichero=(f or {}).get("fichero"))
        out.update(mas or {})
        if not viva:
            self.man = None
            self.pose = None if p is None else p[:3]
        return out

    def sigue_cruce(self):
        """«Cross»: lanza la travesía desde donde está el robot y espera a que acabe."""
        t_dec = self.reloj(); self.decidido = True
        desde = self.pose
        self.man = self._lanza(self.modo_cross, False); self.t_envio = t_dec
        fuera, viva = self._espera_fin(t_dec)
        return self._cierra_cruce(t_dec, fuera, viva, desde)

    def cancela_y_para(self):
        """Opciones (i) y (ii): la política no cruza y no hay nada en marcha. Si lo hubiera, se corta."""
        if self.man is None:
            return
        if self.man.vivo():
            self.para(self.man)
        self._previo("cancelada", self.man.fin() or {})
        if not self.man.vivo():
            self.man = None

    def cierra(self):
        """Al acabar el ensayo, pase lo que pase: nada en marcha. Devuelve True si quedó limpio."""
        if self.man is not None and self.man.vivo():
            self.para(self.man)
            t = self.reloj()
            while self.man.vivo() and self.reloj() - t < self.espera_para_s:
                self.duerme(self.paso_s)
        limpio = self.man is None or not self.man.vivo()
        if limpio:
            self.man = None
        return limpio

    def _previo(self, que, f, **mas):
        self.previos.append(dict(que=que, resultado_pila=f.get("resultado"), colisiones_pila=f.get("colisiones"),
                                 duracion_pila_s=f.get("duracion_s"), fichero=f.get("fichero"), **mas))

    def resumen(self):
        """Lo que la planta apunta del ensayo, para escribirlo junto al episodio del supervisor."""
        return dict(opcion=self.opcion, modo_cross=self.modo_cross, marco=repr(self.marco),
                    origen_incertidumbre=self.origen_incertidumbre, tope_cruce_s=self.tope_cruce_s,
                    tol_coloca=list(self.tol_coloca), colocadas=self.colocadas, paradas=self.paradas, previos=self.previos,
                    relecturas=self.relecturas,
                    holguras=self.mapa.describe() if hasattr(self.mapa, "describe") else "caja %r" % (self.mapa.huella,),
                    huella_m=list(self.mapa.huella))


class PlantaG1SoloCruce(PlantaG1Gemelo):
    """Opción (ii), AISLADA: se decide donde se pone el robot; «Cross» pide SÓLO EL CRUCE desde ahí.

    La pila no tiene ese modo (el enganche empieza siempre en GOTO, g1_goto.py:2619). Esta clase sólo cambia el `modo` que
    pide a `lanza`; mientras la pila no lo tenga, la función `lanza` de verdad tiene que negarse (y el ensayo queda como
    fallo del sistema, no como resultado). Sirve para probar el lazo en seco y para tener escrita la interfaz."""
    opcion = "ii"
    modo_cross = "solo_cruce"


class PlantaG1ParadaPropia(PlantaG1Gemelo):
    """Opción (iii), AISLADA: se decide en la PARADA PROPIA de la rutina (door_frozen); «Cross» = la pila sigue.

    Pide la pila parcheada (parche_decision.diff, G1_DOOR_DECIDE) y un `canal` para hablar con ella. La rutina se lanza al
    empezar (arranca_cruce), lleva al robot a su punto previo y espera ahí la decisión.
        canal          objeto con limpia(), estado(), acuse() y decide(id, accion, motivo, t_pared): p. ej. CanalCarpeta
        tope_parada_s  segundos que se espera a que la rutina llegue a su parada. Depende del cuerpo: no se fija aquí.
    Si la rutina acaba sin llegar a pararse, NO se lanza una excepción: como en la planta del Summit (planta_ros.py:124), se
    devuelve el estado donde quedó el robot y, si la política dice «Cross», el cruce sale como SIN_PARADA."""
    opcion = "iii"
    modo_cross = "rutina_entera"

    def __init__(self, *, canal, tope_parada_s, espera_acuse_s=5.0, **kw):
        super().__init__(**kw)
        self.canal = canal
        self.tope_parada_s = float(tope_parada_s)
        self.espera_acuse_s = float(espera_acuse_s)
        self.pend = None            # estado.json de la parada que espera decisión
        self.sin_parada = None      # motivo, si la rutina acabó sin pararse

    def arranca_cruce(self):
        if self._ocupada():
            raise RuntimeError("TRAVESIA_EN_MARCHA")
        self.pend = None; self.sin_parada = None; self.decidido = False
        try:
            self.canal.limpia()
        except OSError as ex:
            raise RuntimeError("SIN_CANAL: %s: %s" % (type(ex).__name__, str(ex)[:160]))
        self.man = self._lanza("rutina_entera", True)
        self.t0 = self.t_envio = self.reloj()

    def espera_instante(self):
        while True:
            e = self.canal.estado()
            if e and e.get("pose") and e.get("id"):                              # la pila congeló y espera
                p = e["pose"]; self.pend = e
                self.pose = (float(p["x"]), float(p["y"]), float(p["yaw"]))      # la pose del tic congelado, la de la pila
                try:
                    q = self._lee()
                    dif = round(math.hypot(q[0] - self.pose[0], q[1] - self.pose[1]), 4)
                except RuntimeError:
                    dif = None
                self.paradas.append(dict(id=e.get("id"), pose_pila=[round(v, 4) for v in self.pose],
                                         puerta=[round(v, 4) for v in self.marco.a_puerta(*self.pose)],
                                         dif_con_la_pose_leida_m=dif, evento=e.get("evento")))
                ev = e.get("evento") or {}
                return self._estado(self.pose, ev.get("v") or 0.0, math.radians(ev.get("yr") or 0.0))
            if not self.man.vivo():
                self.sin_parada = "la rutina acabó sin llegar a su parada"
                break
            if self.reloj() - self.t0 > self.tope_parada_s:
                self.para(self.man)
                t = self.reloj()
                while self.man.vivo() and self.reloj() - t < self.espera_para_s:
                    self.duerme(self.paso_s)
                self.sin_parada = "%.0f s sin llegar a su parada: travesía cortada" % self.tope_parada_s
                break
            self.duerme(self.paso_s)
        x, y, yaw, v, w = self._lee()                                            # sin parada: el estado es donde quedó
        self.pose = (x, y, yaw)
        return self._estado(self.pose, v, w)

    def sigue_cruce(self):
        t_dec = self.reloj(); self.decidido = True
        desde = self.pose
        if self.sin_parada:
            viva = self.man is not None and self.man.vivo()
            out = self._cierra_cruce(t_dec, False, viva, desde, dict(acuse=self.canal.acuse()))
            if not viva:
                out.update(estado="SIN_PARADA", clase_g1="no_llego_a_su_parada", detalle=self.sin_parada)
            return out
        self.canal.decide(self.pend["id"], "cross", "politica: cruza", t_dec)
        fuera, viva = self._espera_fin(t_dec)
        ac = self.canal.acuse()
        obedecida = bool(ac and ac.get("id") == self.pend["id"] and ac.get("accion") == "cross")
        out = self._cierra_cruce(t_dec, fuera, viva, desde, dict(acuse=ac, decision_obedecida=obedecida))
        if not viva and not fuera and not obedecida:
            if ac and ac.get("id") == self.pend["id"]:
                # la pila dice que NO obedeció el «cross» (p. ej. se le acabó la espera antes de que llegara)
                out.update(estado="DECISION_NO_TOMADA", clase_g1="no_cruzo_por_decision", acuse_origen=ac.get("origen"))
            else:
                # la pila acabó sin decir qué hizo con la decisión (la cortaron en plena espera, o no pudo escribir)
                out.update(estado="SIN_ACUSE", clase_g1="sin_registro" if out["resultado_pila"] is None else "no_llego")
        return out

    def cancela_y_para(self):
        m = self.man
        if m is None:
            return
        if m.vivo() and self.pend is not None and not self.decidido:             # la pila espera → se le dice que no
            self.canal.decide(self.pend["id"], "abort", "politica: no cruza desde aqui", self.reloj())
            t = self.reloj()
            while m.vivo() and self.reloj() - t < self.espera_acuse_s:
                self.duerme(self.paso_s)
        if m.vivo():
            self.para(m)
            t = self.reloj()
            while m.vivo() and self.reloj() - t < self.espera_para_s:
                self.duerme(self.paso_s)
        self._previo("cancelada", m.fin() or {}, acuse=self.canal.acuse(), sin_parada=self.sin_parada)
        if not m.vivo():
            self.man = None
        self.pend = None

    def resumen(self):
        r = super().resumen()
        r.update(tope_parada_s=self.tope_parada_s)
        return r


PLANTAS = {"i": PlantaG1Gemelo, "ii": PlantaG1SoloCruce, "iii": PlantaG1ParadaPropia}


def planta(opcion, **kw):
    """La planta de la opción pedida. `opcion` no tiene valor por defecto: la eligen Renxi y Adrián."""
    if opcion not in PLANTAS:
        raise ValueError("opcion tiene que ser una de %s, no %r" % (sorted(PLANTAS), opcion))
    return PLANTAS[opcion](**kw)
