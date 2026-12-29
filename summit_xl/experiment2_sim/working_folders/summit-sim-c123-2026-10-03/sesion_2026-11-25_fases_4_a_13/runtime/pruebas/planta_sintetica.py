#!/usr/bin/env python3
"""Planta SINTÉTICA para probar el supervisor en el Mac (25-nov-2026; rehecha tras I161/I162). No es el banco ni pretende
parecerse a él: «verdad» = estimada + sesgo fijo, desenlace del cruce por una función de verdad INVENTADA (semilla fija).
Sirve para comprobar la lógica (qué decide, cuándo no cruza, qué cuenta), no para medir nada de la puerta.
Colocar = poner el robot en la pose (como el teletransporte del banco), con un error de colocación opcional; sin maniobras."""
import numpy as np


def exito_verdad(d, l, th):
    """Función de desenlace INVENTADA para las pruebas: éxito si el robot está centrado con acoplamiento lateral–rumbo."""
    return abs(l + 0.004 * th) < 0.05 and abs(th) < 10 and 0.55 <= d <= 0.85


class PlantaSintetica:
    def __init__(self, mapa, cfg, inicio, sesgo=(0.0, 0.0, 0.0), cov=(0.0004, 0.0, 0.0004, 0.0003), rng=None,
                 error_colocacion=0.0, deriva=None, choque_al_colocar=False, tele_falla=False, v_aprox=0.2):
        self.mapa, self.cfg = mapa, cfg; self.est = list(inicio); self.sesgo = sesgo; self.cov = cov
        self.rng = rng or np.random.default_rng(0); self.err = error_colocacion; self.deriva = deriva
        self.choque_al_colocar = choque_al_colocar; self.tele_falla = tele_falla
        self.v = 0.0; self.t = 0.0; self.v_aprox = v_aprox; self.log = []; self.en_cruce = False

    def reloj(self):
        return self.t

    def _estado(self, v=0.0):
        lc, rc = self.mapa.lados_puerta(*self.est)
        return dict(est_d=self.est[0], est_l=self.est[1], est_theta=self.est[2], cov_xx=self.cov[0], cov_xy=self.cov[1],
                    cov_yy=self.cov[2], cov_yawyaw=self.cov[3], left_clearance=lc, right_clearance=rc,
                    approach_velocity=v, angular_velocity=0.0)

    def arranca_cruce(self):
        self.en_cruce = True; self.log.append(("arranca_cruce", tuple(self.est)))

    def espera_instante(self):
        if self.est[0] > 0.80:                               # B1 se acerca por su cuenta hasta d = 0,80 (§7.3)
            self.t += (self.est[0] - 0.80) / self.v_aprox
            self.est[0] = 0.80 - 1e-4; self.v = self.v_aprox
        else:
            self.v = 0.0
        return self._estado(self.v)

    def estado(self):
        return self._estado(0.0)

    def cancela_y_para(self):
        if self.v > 0:                                       # frena: 0,2 m/s a 0,5 m/s² → 0,04 m
            self.est[0] -= self.v ** 2 / (2 * 0.5); self.t += self.v / 0.5
        self.v = 0.0; self.en_cruce = False; self.log.append(("para", tuple(self.est)))

    def coloca(self, pose):
        """Como el teletransporte del banco: el robot queda en la pose (± error de colocación) y parado."""
        if self.tele_falla:
            return dict(ok=False, motivo="sistema")
        if self.choque_al_colocar:
            return dict(ok=False, motivo="choque")
        fin = list(pose)
        if self.err:
            fin[0] += self.rng.normal(0, self.err); fin[1] += self.rng.normal(0, self.err); fin[2] += self.rng.normal(0, 10 * self.err)
        if self.deriva:
            fin = [fin[0] + self.deriva[0], fin[1] + self.deriva[1], fin[2] + self.deriva[2]]
        self.est = fin; self.v = 0.0; self.t += 5.0; self.log.append(("coloca", tuple(round(x, 4) for x in fin)))
        return dict(ok=True, motivo=None, pose=tuple(round(x, 4) for x in fin))

    def sigue_cruce(self):
        d, l, th = (self.est[0] + self.sesgo[0], self.est[1] + self.sesgo[1], self.est[2] + self.sesgo[2])
        ok = exito_verdad(d, l, th); self.t += 20.0; self.en_cruce = False
        return dict(estado="SUCCEEDED" if ok else "ABORTED", exito_sintetico=ok, desde=(round(d, 4), round(l, 4), round(th, 2)))
