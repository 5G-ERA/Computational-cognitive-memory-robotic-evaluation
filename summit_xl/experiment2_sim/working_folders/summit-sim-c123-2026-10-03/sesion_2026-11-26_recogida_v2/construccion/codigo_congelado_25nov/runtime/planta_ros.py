#!/usr/bin/env python3
"""Planta ROS de la interfaz común: el banco 2D con B1 + el supervisor de rt/ (fase 7 y 8, §12–§13) · 25-nov-2026,
rehecha tras I161/I162 (sin alineación ni maniobras).

NO SE HA EJECUTADO NUNCA. Sólo compila en el Mac (py_compile). Lo que falta probar en el banco: RUNTIME_LISTO.md §7.

Hereda ensayo_rc.EnsayoRC SIN cambiar nada de lo que la recogida manda a Nav2 (ajuste de molestias, teletransporte, pose
inicial de AMCL, limpieza de costmaps, sincronía del ruido, NavigateToPose a B con el árbol de B1). Añade:
  · arranca_cruce / espera_instante / sigue_cruce: navega_b1 partido en tres para poder decidir en el instante de §7.3
  · cancela_y_para: si la política no cruza (o pide otra posición), se cancela el objetivo de B1 y se para
  · coloca(pose): pone el robot en una posición objetivo EXACTAMENTE como la recogida pone una condición (ensayo.pon:
    teletransporte a la pose pedida + pose inicial de AMCL con el mismo error sembrado de la condición; limpieza de
    costmaps; el retardo de la condición). Cómo llega el robot ahí no es parte del método (I161/I162). Tras colocar, el
    tramo siguiente empieza de cero, como un ensayo de la recogida desde esa posición.
  · registra la verdad del simulador (/sim/holgura, /sim/choque) de los tramos de B1 cancelados antes de decidir SÓLO
    como no-entrada (análisis)

Salida por ensayo: una línea JSON con las claves de ensayo.py (para que analiza_v3.analiza funcione SIN tocar sobre el
tramo de cruce: t_envio/t0_pared son los del ÚLTIMO tramo, el que cruza) + «runtime» (el episodio del supervisor) +
«previo_verdad» (choque y holgura mínima de verdad en los tramos de B1 cancelados).

  SINC=1 python3 planta_ros.py --lista L.jsonl --salida S.jsonl --trazas DIR --b1 SHA --config A1 \
      --politica C2.5 --artefactos c25.joblib --runtime-config cfg.json --rango rango.json --mapa-nav MAPA.yaml
"""
import argparse, json, math, os, sys, time

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
sys.path.insert(0, os.environ.get("RC_GUIONES", os.path.join(AQUI, "..", "rc_guiones")))

import rclpy
from geometry_msgs.msg import Twist
from nav2_msgs.action import NavigateToPose

import ensayo, ensayo_rc                                   # noqa: E402  (ensayo_rc deja ensayo.Ensayo = EnsayoRC)
from celda import pose_msg, B_XY, B_YAW                    # noqa: E402
from rt import geometria as G, supervisor as S, carga as CA, config as CF   # noqa: E402

TOPE = ensayo.TOPE           # 45 s por objetivo de cruce, como en la recogida


class PlantaROS(ensayo_rc.EnsayoRC):
    def __init__(self, mapa, cfg):
        super().__init__()
        self.mapa, self.cfg = mapa, cfg
        self.gh = self.res = None; self.tf_tr = []; self.clas = None; self.t0 = self.t_envio = None
        self.sorteo = None; self.pre_choque = False; self.pre_holg = float("inf")

    # ------------------------------------------------------------------ estado (información del robot)
    def _estado(self, v=None, w=None):
        tp = self.tf_pose()
        if tp is None:
            return None
        d, l, t = ensayo.a_puerta(*tp)                      # redondeo igual que la recogida (4, 4, 2 decimales)
        lc, rc = self.mapa.lados_puerta(d, l, t)
        c = self.cov or [None] * 4
        return dict(est_d=d, est_l=l, est_theta=t, cov_xx=c[0], cov_xy=c[1], cov_yy=c[2], cov_yawyaw=c[3],
                    left_clearance=lc, right_clearance=rc,
                    approach_velocity=round(self.odv[0] if v is None else v, 4), angular_velocity=round(self.odv[1] if w is None else w, 4))

    def estado(self):
        for _ in range(20):
            e = self._estado()
            if e:
                return e
            self.gira(0.05)
        return None

    # ------------------------------------------------------------------ cruce de B1 (navega_b1 en tres trozos)
    def arranca_cruce(self):
        if self.t0 is None:                                  # primera vez en el ensayo: como navega_b1 de ensayo_v2
            self.ll_scan = []; self.ll_cmdnav = []
            self.sinc = self.sincroniza() if ensayo_rc.ensayo_v2.SINC else dict(ok=None, motivo="SINC=0")
            self.recup = 0; self.choque = False; self.tv = []; self.tc = []; self.tp = []; self.tf_tr = []; self.grab = True
        if not self.cli_nav.wait_for_server(timeout_sec=10):
            raise RuntimeError("SIN_SERVIDOR")
        g = NavigateToPose.Goal(); g.pose = pose_msg(B_XY[0], B_XY[1], B_YAW, self.get_clock().now().to_msg())
        self.recup = 0; self.t_envio = time.time()
        f = self.cli_nav.send_goal_async(g, feedback_callback=self.fb); rclpy.spin_until_future_complete(self, f, timeout_sec=15)
        self.gh = f.result()
        if self.gh is None or not self.gh.accepted:
            raise RuntimeError("RECHAZADO")
        self.res = self.gh.get_result_async(); self.t0 = time.time(); self.tm = 0.0

    def _muestra(self):
        t = time.time() - self.t0
        if t - self.tm >= 0.05:
            self.tm = t; tp = self.tf_pose()
            if tp:
                self.tf_tr.append([round(time.time(), 3), round(tp[0], 4), round(tp[1], 4), round(tp[2], 2)])
                return tp
        return None

    def _vigila_verdad(self):
        """VERDAD del simulador en el tramo antes de decidir: sólo para el análisis, nunca para decidir."""
        if self.choque:
            self.seg_choque = True
        if not math.isnan(self.holg):
            self.seg_holg = min(self.seg_holg, self.holg)

    def espera_instante(self):
        self.seg_choque = False; self.seg_holg = float("inf")
        while True:
            rclpy.spin_once(self, timeout_sec=0.02); tp = self._muestra(); self._vigila_verdad()
            if tp and tp[1] - ensayo.O[1] <= 0.80:
                self.clas = dict(t_pared=round(time.time(), 3), t_rel=round(time.time() - self.t0, 2), estimada=list(ensayo.a_puerta(*tp)),
                                 verdad=list(ensayo.a_puerta(*self.verdad)) if self.verdad else None, cov_amcl=self.cov,
                                 v_odom=round(self.odv[0], 4), w_odom=round(self.odv[1], 4))
                return self._estado(self.odv[0], self.odv[1])
            if self.res.done() or self.choque or time.time() - self.t0 > TOPE:
                return self._estado()

    def sigue_cruce(self):
        while True:
            rclpy.spin_once(self, timeout_sec=0.02); self._muestra(); t = time.time() - self.t0
            if self.choque:
                self.gh.cancel_goal_async(); est = "CHOQUE"; break
            if self.res.done():
                est = {4: "SUCCEEDED", 5: "CANCELED", 6: "ABORTED"}.get(self.res.result().status, str(self.res.result().status)); break
            if t > TOPE:
                self.gh.cancel_goal_async(); est = "TIEMPO"; break
        d = dict(estado=est, t_s=round(time.time() - self.t0, 2))
        for _ in range(5):
            self.cmd.publish(Twist()); self.gira(0.1)
        self.gira(1.5); self.grab = False
        d.update(t_envio=round(self.t_envio, 3), t0_pared=round(self.t0, 3), t_fin_pared=round(time.time(), 3),
                 recuperaciones=self.recup, clasificacion=self.clas, fin_verdad=[round(v, 4) for v in self.verdad], sinc=self.sinc,
                 host=os.uname().nodename)
        c = self.clas; d["barrido_en_clasificacion"] = self.barrido_antes(c["t_pared"]) if c else None
        d["_trazas"] = dict(verdad=self.tv, tf=self.tf_tr, cmd=self.tc, planes=self.tp, llegadas=dict(scan=self.ll_scan, cmd_nav=self.ll_cmdnav))
        return d

    # ------------------------------------------------------------------ no cruzar: cancelar y parar (sin retroceso)
    def cancela_y_para(self):
        if self.gh is not None and self.res is not None and not self.res.done():
            f = self.gh.cancel_goal_async(); rclpy.spin_until_future_complete(self, f, timeout_sec=3)
        for _ in range(5):
            self.cmd.publish(Twist()); self.gira(0.1)
        self.gira(0.5)
        self.pre_choque = self.pre_choque or getattr(self, "seg_choque", False)   # el tramo cancelado queda como «previo»
        self.pre_holg = min(self.pre_holg, getattr(self, "seg_holg", float("inf")))

    # ------------------------------------------------------------------ poner el robot en una posición (I161/I162)
    def coloca(self, pose):
        """Pone el robot en `pose` (d, l, θ) como ensayo.pon pone una condición de la recogida: la pose pedida es la
        posición objetivo, el error de AMCL y las molestias son los de la condición (sorteo del ensayo). Sin maniobras."""
        e = dict(self.sorteo, d=float(pose[0]), l=float(pose[1]), th=float(pose[2]))
        self.grab = False
        ok, ch = self.pon(e); self.limpia(); self.gira(e.get("retardo_s", 0.0))
        self.t0 = None; self.clas = None                    # el tramo siguiente empieza de cero (como un ensayo nuevo)
        r = dict(ok=bool(ok and not ch), motivo=None if (ok and not ch) else ("choque" if ch else "sistema"),
                 ini_verdad=list(ensayo.a_puerta(*self.verdad)) if self.verdad else None,
                 ini_amcl=list(ensayo.a_puerta(*self.amcl)) if self.amcl else None, ini_cov=self.cov)
        return r


def main():
    ap = argparse.ArgumentParser()
    for k in ("lista", "salida", "trazas", "b1", "config", "politica", "runtime-config", "rango", "mapa-nav"):
        ap.add_argument("--" + k, required=True)
    ap.add_argument("--artefactos", nargs="*", default=[])
    a = ap.parse_args(); os.makedirs(a.trazas, exist_ok=True)
    cfg = CF.valores(json.load(open(a.runtime_config))); rango = json.load(open(a.rango))["rango"]
    mapa = G.MapaNav(a.mapa_nav)
    memo = os.environ.get("RT_MEMO", os.path.join(AQUI, "memo_holguras_nav.json"))
    print("memo de holguras: %d poses (0 = mapa distinto o sin fichero)" % mapa.carga_memo(memo), flush=True)
    pol, usados, informe = CA.carga(a.politica, a.artefactos, cfg, rango)
    hechos = {json.loads(l)["trial_id"] for l in open(a.salida)} if os.path.exists(a.salida) else set()
    rclpy.init(); c = PlantaROS(mapa, cfg); c.gira(2.0)
    with open(a.salida, "a") as f:
        for e in (json.loads(l) for l in open(a.lista)):
            if e["trial_id"] in hechos:
                continue
            r = dict(trial_id=e["trial_id"], B1_version=a.b1, config=a.config, sorteo=e, hora=time.strftime("%H:%M:%S"),
                     politica=a.politica, artefactos=usados, informe_validacion=informe)
            c.t0 = None; c.clas = None; c.sorteo = e; c.pre_choque = False; c.pre_holg = float("inf")
            if not c.ajusta(e):
                r.update(estado="SIN_AJUSTE")
            else:
                ok, ch = c.pon(e); c.limpia()
                r.update(tele_ok=ok, choque_salida=ch, ini_verdad=list(ensayo.a_puerta(*c.verdad)) if c.verdad else None,
                         ini_amcl=list(ensayo.a_puerta(*c.amcl)) if c.amcl else None, ini_cov=c.cov)
                if not ok or ch:
                    r.update(estado="SALIDA_INFACTIBLE" if ch else "SIN_TELE")
                else:
                    st, n, largo = c.plan(); r.update(plan=st, plan_puntos=n, plan_largo=round(largo, 3)); c.gira(e["retardo_s"])
                    try:
                        ep = S.episodio(pol, c, mapa, cfg, rango)
                    except RuntimeError as ex:
                        r.update(estado=str(ex)); ep = None
                    if ep is not None:
                        cr = ep.pop("cruce", None)
                        if cr:
                            tr = cr.pop("_trazas", None); r.update(cr)
                            json.dump(tr, open(os.path.join(a.trazas, e["trial_id"] + ".json"), "w"))
                        else:
                            c.grab = False
                            # O2 (REVISION_I161_I162): tras una colocación fallida coloca() deja t0 = None (B1 no
                            # vuelve a arrancar); t_s se protege igual que t0_pared para que el ensayo se escriba
                            r.update(estado="ABORTADO_POR_POLITICA", t_s=None if c.t0 is None else round(time.time() - c.t0, 2),
                                     t_envio=c.t_envio and round(c.t_envio, 3),
                                     t0_pared=c.t0 and round(c.t0, 3), t_fin_pared=round(time.time(), 3), clasificacion=c.clas,
                                     fin_verdad=[round(v, 4) for v in c.verdad] if c.verdad else None)
                            json.dump(dict(verdad=c.tv, tf=c.tf_tr, cmd=c.tc, planes=c.tp), open(os.path.join(a.trazas, e["trial_id"] + ".json"), "w"))
                        r["runtime"] = ep
                        r["previo_verdad"] = dict(choque=c.pre_choque, holgura_min=None if math.isinf(c.pre_holg) else round(c.pre_holg, 4))
            f.write(json.dumps(r, ensure_ascii=False, default=str) + "\n"); f.flush()
            print("%s %s %s · %s · %s" % (r["hora"], a.politica, e["trial_id"], r.get("estado"), (r.get("runtime") or {}).get("motivo_fin")), flush=True)
    rclpy.shutdown()


if __name__ == "__main__":
    main()
