#!/usr/bin/env python3
"""GEMELO DE MENTIRA (30-nov-2026, segunda pasada): hace de pila + simulador en Python puro, para probar el lazo EN SECO.

NO es el gemelo ni la pila y NO mide nada del G1. Es un robot de juguete, SIN PAREDES, que se mueve con las reglas de la
rutina de puerta LEÍDAS en g1_goto.py (cada una con su renglón) y simplificadas. Sirve para ver que la planta y el
supervisor se entienden con la pila, y para enseñar qué le pasa a la pose en cada opción.

Lo que SÍ es texto de verdad: del fichero parcheado (borrador/g1_goto.py) se sacan, leyéndolo con `ast` y SIN importar ni
ejecutar la pila, (1) las cuatro funciones _decide_* y (2) los dos trozos que el parche mete en el bucle de la travesía
(la espera de decisión y lo que se hace al congelar). Aquí se ejecutan ESOS renglones, con objetos de juguete alrededor
(registro, log, reloj). Lo demás del bucle de la pila no se ejecuta: es imitación.

Va a un solo hilo y con reloj propio: el tiempo sólo corre cuando alguien llama a duerme(). Así da siempre lo mismo.
"""
import ast
import contextlib
import io
import json
import math
import os
import textwrap
import time as _time

# --- reglas de la pila que se imitan (fuentes_gpuedge/pila_parada/src/g1_goto.py, commit d880bab) -----------------------
DOOR_C = (-3.90, 1.25)       # :234-235   centro del vano de la pila
AXIS = 135.0                 # :337       rumbo de cruce A→B
ENG_D = 0.85                 # :338       el punto previo queda a esto de DOOR_C
ENG_TOL = 0.22               # :339       «he llegado al punto previo»
ALIGN_TOL = 8.0              # :340       «estoy alineado» (dos tics seguidos, :2827)
REALIGN = 14.0               # :404       deriva de rumbo en el cruce que obliga a corregir
YAW_HARD, YAW_LAT = 25.0, 0.12   # :167-168  con G1_DOOR_YAW2=1 (pila común): si va centrado, gira sin parar
EXIT_D = 0.75                # :405       pasado esto de DOOR_C, cruzado
MIN_GOAL = 1.3               # :223       a menos de esto del destino la rutina no se aplica (:2608)
R_DISPARO = 1.8              # :2618      la rutina empieza a menos de esto de DOOR_C
CTR_TOL, CTR_HOLD, CTR_S = 0.07, 0.15, 0.35   # config/pila_comun_g1.env:24 y :21; g1_goto.py:131
HOLD_MAX = 25.0              # :354       segundos como mucho entre alinear y congelar
V_AV, V_LAT, W_GIRO = 0.18, 0.24, 40.0   # g1_sim_adapter.py:53-56: 1,0·(0,28−0,10) m/s · 1,0·(0,34−0,10) m/s · 2,0·(0,45−0,10) rad/s
TIC = 0.3                    # g1_sim_adapter.py:247 (0,2 s de interfaz) + g1_goto.py:3595 (0,1 s de espera)
B_WP = (-4.73, 3.04)         # destino B (comentario de gemelo_g1_sim/lab.world:8)
NAV_REACH = 0.35             # :96        llegada


def _env(a):
    return (a + 180.0) % 360.0 - 180.0


def _empieza_por_door_decide(test):
    if isinstance(test, ast.Name) and test.id == "DOOR_DECIDE":
        return True
    return (isinstance(test, ast.BoolOp) and isinstance(test.op, ast.And) and isinstance(test.values[0], ast.Name)
            and test.values[0].id == "DOOR_DECIDE")


class _Reloj:
    """Hace de módulo `time` para los renglones del parche: la hora es la del gemelo de mentira y sleep no espera."""

    def __init__(self, g):
        self.g = g

    def time(self):
        return self.g.t

    def sleep(self, s):
        pass

    def strftime(self, fmt):
        return _time.strftime(fmt)


def trozos_del_parche(ruta_parcheado, carpeta, decide_max, reloj):
    """Compila, del TEXTO del fichero parcheado, las cuatro _decide_* y los dos trozos del bucle. No se importa la pila."""
    txt = open(ruta_parcheado, encoding="utf-8").read()
    lin = txt.splitlines(keepends=True)
    A = ast.parse(txt)
    funs = [n for n in A.body if isinstance(n, ast.FunctionDef) and n.name.startswith("_decide_")]
    nav = next(n for n in A.body if isinstance(n, ast.FunctionDef) and n.name == "navigate_to")
    ifs = sorted((n for n in ast.walk(nav) if isinstance(n, ast.If) and _empieza_por_door_decide(n.test)), key=lambda n: n.lineno)
    if len(funs) != 4 or len(ifs) != 2:
        raise RuntimeError("el fichero parcheado no trae las cuatro _decide_* y los dos trozos del bucle (%d, %d)" % (len(funs), len(ifs)))

    def texto(n):
        return textwrap.dedent("".join(lin[n.lineno - 1:n.end_lineno]))

    src = "\n\n".join(texto(f) for f in funs)
    src += ("\n\ndef _bloque_c(eng, now, t0, x, y, lg, rd, cdp, g, trail, ncol, minc0, diag_summary, _path_len, cmd, ph,"
            " dhist, stk_hist, rt_col_ts, best_d_t, esc_done):\n" + textwrap.indent(texto(ifs[0]), "    ") + "\n    return (cmd, ph)\n")
    src += ("\n\ndef _bloque_d(eng, now, t0, x, y, yaw, sgn, label, wx, wy, ncol, hh, rd):\n"
            + textwrap.indent(texto(ifs[1]), "    ") + "\n    return None\n")
    ns = dict(os=os, json=json, time=reloj, DOOR_DECIDE=carpeta, DOOR_DECIDE_MAX=float(decide_max), RUN_ENV="mentira")
    exec(compile(src, ruta_parcheado + "::trozos_del_parche", "exec"), ns)
    ns["_renglones"] = dict(funciones=[(f.name, f.lineno, f.end_lineno) for f in funs],
                            espera=(ifs[0].lineno, ifs[0].end_lineno), al_congelar=(ifs[1].lineno, ifs[1].end_lineno))
    return ns


class _Registro:
    """Hace de RunRecorder (g1_goto.py:513): eventos y resultado, nada más."""

    def __init__(self, nombre):
        self.fname = nombre + ".json"
        self.rec = {"events": []}
        self.result = None
        self.summary = None

    def event(self, kind, t, x, y, extra=None):
        e = {"kind": kind, "t": round(t, 2), "x": round(x, 3), "y": round(y, 3)}
        if extra:
            e.update(extra)
        self.rec["events"].append(e)

    def finish(self, result, summary):
        self.result, self.summary = result, dict(summary or {})


class _Log(list):
    def write(self, s):
        self.append(s)

    def flush(self):
        pass


class _Cdp:
    def __init__(self):
        self.stops = 0

    def eval(self, js):
        self.stops += (js == "STOP")


class _G:
    STOP_JS = "STOP"


class Travesia:
    def __init__(self):
        self.acabada = False
        self.res = None

    def vivo(self):
        return not self.acabada

    def fin(self):
        return self.res


class GemeloDeMentira:
    def __init__(self, carpeta, ruta_parcheado, pose=(0.99, 0.57, -120.3), hold_s=2.0, decide_max=20.0, parada="ok",
                 cruce="llega", pon_falla=None, pon_error=(0.0, 0.0, 0.0), lee_falla=False, con_solo_cruce=True):
        self.carpeta, self.decide_max, self.hold_s = carpeta, float(decide_max), float(hold_s)
        self.t = 0.0                       # reloj de mentira (s)
        self.P = trozos_del_parche(ruta_parcheado, carpeta, self.decide_max, _Reloj(self))
        self.x, self.y, self.yaw = pose
        self.v = self.w = 0.0
        self.parada, self.cruce, self.pon_falla, self.pon_error = parada, cruce, pon_falla, pon_error
        self.lee_falla, self.con_solo_cruce = lee_falla, con_solo_cruce
        self.tr = None; self.T = None; self.n = 0
        self.traza = []                    # (t, qué, x, y, yaw): dónde se decidió y desde dónde se cruzó
        self.ux, self.uy = math.cos(math.radians(AXIS)), math.sin(math.radians(AXIS))

    # ------------------------------------------------------------------------------------------ reloj
    def reloj(self):
        return self.t

    def duerme(self, s):
        """El tiempo corre aquí: cada TIC segundos de mentira la «pila» da un paso (si hay travesía en marcha)."""
        fin = self.t + s
        while self.tr is not None and not self.tr.acabada and self._prox <= fin + 1e-9:
            self.t = max(self.t, self._prox)
            self._tic()
            self._prox += TIC
        self.t = max(self.t, fin)

    # ------------------------------------------------------------------------------------------ lo que se le pasa a la planta
    def lee_pose(self):
        if self.lee_falla:
            return None
        return (self.x, self.y, self.yaw, self.v, self.w)

    def pon(self, x, y, yaw):
        if self.tr is not None and not self.tr.acabada:
            return dict(ok=False, motivo="sistema", detalle="travesía en marcha")
        self.t += 1.0
        if self.pon_falla:
            return dict(ok=False, motivo=self.pon_falla)
        self.x, self.y, self.yaw = x + self.pon_error[0], y + self.pon_error[1], _env(yaw + self.pon_error[2])
        self.v = self.w = 0.0
        self.traza.append((round(self.t, 1), "puesto", self.x, self.y, self.yaw))
        return dict(ok=True, motivo=None)

    def lanza(self, modo, espera_decision):
        if modo == "solo_cruce" and not self.con_solo_cruce:
            raise NotImplementedError("la pila no tiene el modo «sólo cruce» (g1_goto.py:2619: el enganche empieza en GOTO)")
        self.n += 1
        self.tr = Travesia(); self._prox = self.t + TIC
        nombre = "%04d_ours_B_mentira" % self.n
        self.T = dict(modo=modo, decide=bool(espera_decision), t0=self.t, ncol=0, rd=_Registro(nombre), lg=_Log(), cdp=_Cdp(),
                      eng={"state": None, "ok": 0, "wt": 0, "cool": 0.0, "ts": 0.0},      # g1_goto.py:1969
                      lado=None, geom_t=-9.0)
        self.traza.append((round(self.t, 1), "lanza:" + modo + ("+decide" if espera_decision else ""), self.x, self.y, self.yaw))
        return self.tr

    def para(self, tr):
        """Como un Ctrl+C a la pila (g1_goto.py:3599-3603): escribe «aborted» y manda STOP."""
        if tr is not None and tr is self.tr and not tr.acabada:
            self.T["rd"].finish("aborted", {"collisions": self.T["ncol"]})
            self._acaba()

    # ------------------------------------------------------------------------------------------ la «pila» de juguete
    def _acaba(self):
        T = self.T; rd = T["rd"]
        self.v = self.w = 0.0
        self.tr.res = dict(resultado=rd.result, eventos=list(rd.rec["events"]), colisiones=(rd.summary or {}).get("collisions"),
                           duracion_s=round(self.t - T["t0"], 2), fichero=rd.fname, resumen=rd.summary)
        self.tr.acabada = True
        self.traza.append((round(self.t, 1), "fin:%s" % rd.result, self.x, self.y, self.yaw))

    def _avanza(self, v, lat=0.0):
        r = math.radians(self.yaw)
        self.x += (v * math.cos(r) - lat * math.sin(r)) * TIC
        self.y += (v * math.sin(r) + lat * math.cos(r)) * TIC
        self.v = v

    def _gira(self, hacia):
        paso = min(abs(hacia), W_GIRO * TIC)
        self.yaw = _env(self.yaw + math.copysign(paso, hacia))
        self.w = math.radians(math.copysign(paso, hacia) / TIC)

    def _tic(self):
        T = self.T; eng = T["eng"]; rd = T["rd"]; now = self.t; t0 = T["t0"]
        x, y, yaw = self.x, self.y, self.yaw
        self.v = self.w = 0.0
        d_goal = math.hypot(B_WP[0] - x, B_WP[1] - y)
        if d_goal < NAV_REACH:                                                          # :2124  llegada
            rd.finish("reached", {"collisions": T["ncol"]})
            return self._acaba()
        cmd = None; ph = ""
        # --- TEXTO DEL PARCHE: la espera de decisión (va antes de escape, recuperación, desatasco y plan) ---------------
        if T["decide"]:
            sal = io.StringIO()
            with contextlib.redirect_stdout(sal):                                       # lo que el parche imprime va al log
                r = self.P["_bloque_c"](eng, now, t0, x, y, T["lg"], rd, T["cdp"], _G, [], T["ncol"], 9.9, dict, lambda tr: 0.0,
                                        cmd, ph, [], [], [], now, False)
            if sal.getvalue().strip():
                T["lg"].write("[pantalla] " + sal.getvalue().strip() + "\n")
            if r is False:                                                              # el parche dio la travesía por acabada
                return self._acaba()
            cmd, ph = r
        if cmd is None:
            srob = (x - DOOR_C[0]) * self.ux + (y - DOOR_C[1]) * self.uy                # :2616  lado del robot
            sgoal = (B_WP[0] - DOOR_C[0]) * self.ux + (B_WP[1] - DOOR_C[1]) * self.uy   # :2615  lado del destino
            ddc = math.hypot(x - DOOR_C[0], y - DOOR_C[1])
            he = _env(AXIS - yaw)                                                       # :2696
            hecho = False
            if d_goal > MIN_GOAL and now >= eng["cool"]:                                # :2608
                if eng["state"] is None and ddc < R_DISPARO and sgoal * srob < 0:       # :2618  empieza la rutina de puerta
                    eng.update(state="GOTO", ok=0, wt=0, ts=now, c0n=T["ncol"], fz=None, h0=None, hq=None)
                    rd.event("door_engage", now - t0, x, y, {"dir": "AB"})
                    if T["modo"] == "solo_cruce":                                       # MODO INVENTADO: la pila no lo tiene
                        eng.update(state="CROSS", fz=now)
                        self.traza.append((round(now, 1), "empieza a cruzar", x, y, yaw))
                if eng["state"]:
                    hecho = True
                    self._enganche(eng, rd, now, t0, srob, he)
            if not hecho:                                                               # control normal de juguete: hacia B
                be = _env(math.degrees(math.atan2(B_WP[1] - y, B_WP[0] - x)) - yaw)
                if abs(be) > 20:
                    self._gira(be)
                elif self.cruce != "atasco" or eng.get("fz") is None:
                    self._avanza(V_AV)
        # cruce geométrico (:3336-3346): cambio de lado del plano del vano a menos de 1,4 m, sólo registro
        if math.hypot(self.x - DOOR_C[0], self.y - DOOR_C[1]) < 1.4:
            lado = 1 if ((self.x - DOOR_C[0]) * self.ux + (self.y - DOOR_C[1]) * self.uy) > 0 else -1
            if T["lado"] is not None and lado != T["lado"] and now - T["geom_t"] > 5.0:
                T["geom_t"] = now
                rd.event("door_crossed_geom", now - t0, self.x, self.y, None)
                if self.cruce == "choca":
                    T["ncol"] += 1; rd.event("collision", now - t0, self.x, self.y, {"src": "odom"})
            T["lado"] = lado
        else:
            T["lado"] = None

    def _enganche(self, eng, rd, now, t0, srob, he):
        T = self.T; x, y, yaw = self.x, self.y, self.yaw
        if eng["state"] == "FROZEN":                                                    # :2730-2731  el tic congelado ya quedó grabado
            eng.update(state="CROSS", ts=now)
            self.traza.append((round(now, 1), "empieza a cruzar", x, y, yaw))
        if eng["state"] == "GOTO":                                                      # :2777-2823
            exp = (DOOR_C[0] - ENG_D * self.ux, DOOR_C[1] - ENG_D * self.uy)            # :2693-2694 sin sesgo de centro medido
            if math.hypot(exp[0] - x, exp[1] - y) <= ENG_TOL:
                eng.update(state="ALIGN", ok=0, ts=now)
            else:
                be = _env(math.degrees(math.atan2(exp[1] - y, exp[0] - x)) - yaw)
                if abs(be) > 25:
                    self._gira(be)                                                      # ENG-T: gira en el sitio
                else:
                    self._avanza(V_AV)                                                  # ENG-F: avanza; nunca marcha atrás
        elif eng["state"] == "ALIGN":                                                   # :2824-2847
            if abs(he) <= ALIGN_TOL:
                eng["ok"] += 1
                if eng["ok"] >= 2:
                    if self.hold_s > 0 and not eng.get("fz"):
                        eng.update(state="HOLD", ts=now, h0=eng.get("h0") or now, hq=None)
                    else:
                        eng.update(state="CROSS", ts=now)
            elif now - eng["ts"] > 12.0:
                eng.update(state=None, cool=now + 8.0)                                  # no consigue alinear
            else:
                eng["ok"] = 0; self._gira(he)
        elif eng["state"] == "HOLD":                                                    # :2848-2925
            if now - eng["h0"] > HOLD_MAX:
                eng.update(state=None, cool=now + 8.0, h0=None)                         # :2857-2858  no consigue quedarse quieto
            elif self.parada == "no":
                eng["hq"] = None                                                        # se mueve: el contador de quieto no arranca
            else:
                if eng.get("hq") is None:
                    eng["hq"] = now
                if now - eng["hq"] >= self.hold_s:
                    rd.event("door_frozen", now - t0, x, y, {"yaw": round(yaw, 1), "he": round(he, 1), "he_mapa": round(he, 1),
                                                             "quieto_s": round(now - eng["hq"], 2), "v": 0.0, "yr": 0.0,
                                                             "espera_s": round(now - eng["h0"], 1), "ref": "map", "pedido_s": self.hold_s})
                    self.traza.append((round(now, 1), "congelado", x, y, yaw))
                    # --- TEXTO DEL PARCHE: lo que se hace al congelar (escribe estado.json). Sin G1_DOOR_DECIDE no entra ---
                    if T["decide"]:
                        self.P["_bloque_d"](eng, now, t0, x, y, yaw, 1.0, "B", B_WP[0], B_WP[1], T["ncol"], {}, rd)
                    eng.update(state="FROZEN", fz=now, h0=None)                         # :2923
        elif eng["state"] == "CROSS":                                                   # :2950-3030
            if self.cruce == "atasco":
                return                                                                  # empuja sin avanzar: no acaba solo
            lat = -(x - DOOR_C[0]) * self.uy + (y - DOOR_C[1]) * self.ux                # + = a la izquierda del eje de la pila
            if srob > EXIT_D:
                eng.update(state=None); rd.event("door_crossed", now - t0, x, y, None)  # :2951-2954
            elif abs(he) > REALIGN:                                                     # :2960
                if abs(lat) < YAW_LAT and abs(he) <= YAW_HARD:
                    self._gira(he); self._avanza(V_AV)                                  # ENG-RG: gira sin parar (G1_DOOR_YAW2=1)
                else:
                    eng.update(state="ALIGN", ok=0, ts=now)                             # re-alinea; luego cruza sin otra parada
            elif abs(lat) > CTR_TOL and abs(srob) > CTR_S:                              # :2997  descentrado → de lado, hacia el eje
                self._avanza(0.0 if abs(lat) > CTR_HOLD else V_AV, lat=math.copysign(V_LAT, -lat))   # ENG-C / ENG-CG
            else:
                self._avanza(V_AV)                                                      # ENG-GO
