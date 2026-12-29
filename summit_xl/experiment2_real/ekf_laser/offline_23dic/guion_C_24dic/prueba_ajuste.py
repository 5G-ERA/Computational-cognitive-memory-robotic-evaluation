#!/usr/bin/env python3
"""prueba_ajuste.py · 24-dic-2026 · versión 2 · pruebas del NÚCLEO de ajuste_parada.py contra un MUNDO DE PEGA. Sin ROS, sin red, sin robot.

El mundo de pega copia lo que el banco 2D (sim2d_skid.py) supone de la base, que a su vez se ajustó a ojo a seis tramos
grabados del robot: gira una FRACCIÓN de lo ordenado (k_w), la odometría de ruedas integra lo ORDENADO (lazo abierto) y su
rumbo sigue al giro verdadero, la orden llega con retraso; y añade lo que aquí hace falta probar: zona muerta, base que
resbala al avanzar, sesgo y ruido de AMCL, la pose retenida de AMCL que llega tarde, obstáculos, atípicos, huecos del láser
y de la odometría, sensores mudos, AMCL que no contesta, nadie escuchando las órdenes y el guion que muere. El barrido se
hace de verdad (720 haces desde el láser) y pasa por la MISMA función del programa (pasillo), que además se prueba aparte.
Prueba la LÓGICA del programa por sus dos lados. NO prueba ROS, ni el robot, ni la navegación.

  python3 prueba_ajuste.py            corre todo y acaba con «N de N»
  AJUSTE=/ruta/a/otro.py python3 prueba_ajuste.py     la misma batería contra otra versión del programa
"""
import importlib.util, math, os, random, sys

ruta = os.environ.get('AJUSTE') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ajuste_parada.py')
spec = importlib.util.spec_from_file_location('ajuste_parada', ruta); A = importlib.util.module_from_spec(spec); spec.loader.exec_module(A)

EJE = math.radians(-89.0); GX, GY = 1.830, -3.418          # la parada del banco: marca vano_antes y eje del guion
HACES = 720
# La geometría del robot, A MANO y no tomada del programa (si el programa la cambia, la batería lo nota): media huella de
# B1 (b1_llegada_010_acuse1000.yaml: 0,361 x 0,3065) y posición del láser respecto al centro (cruza_vano_v2.py).
MORRO, COSTADO, LASER = 0.361, 0.3065, -0.01924


def desde(corto, lateral, torcido_deg):
    """Pose verdadera a `corto` m ANTES del punto a lo largo del eje, `lateral` m a su izquierda y torcida `torcido_deg`."""
    c, s = math.cos(EJE), math.sin(EJE)
    return GX - corto * c - lateral * (-s), GY - corto * s - lateral * c, EJE + math.radians(torcido_deg)


class MundoPega:
    def __init__(self, pose, kw=0.30, kv=1.0, zm_w=0.0, zm_v=0.0, lat=0.07, sesgo=(0.0, 0.0, 0.0), ruido=(0.0, 0.0), hz_scan=7.0,
                 huecos=0.0, semilla=1, nomotion_ok=True, amcl_contesta=True, obst=(), mudo_laser=None, mudo_odom=None,
                 muere_en=None, sin_odom=False, deriva=0.0, t_nomotion=0.15, oyentes=1, retenida_tarde=None, odom_xy=1.0, tau=0.0,
                 amcl_muere_tras=None, frente_rompe_en=None, tiembla=0.0, yaw_congelado=None, odom_yaw_k=1.0, amcl_ve=1.0,
                 sigmas=(0.07, 0.07), sigmas_tras=None, salto_amcl=None, intruso=None):
        self.T = 0.0; self.dt = 0.01; self.rnd = random.Random(semilla)
        self.x, self.y, self.yaw = pose
        self.p0 = (pose[0], pose[1]); self._helado = None; self.t_preguntas = []
        self.yaw_congelado = yaw_congelado        # (desde, hasta): el rumbo de la odometría se queda CLAVADO, con mensajes frescos
        self.odom_yaw_k = odom_yaw_k              # la odometría ve esta fracción de lo que la base gira de verdad
        self.amcl_ve = amcl_ve                    # AMCL ve esta fracción de lo que la base se desplaza desde el principio
        self.sigmas, self.sigmas_tras = sigmas, sigmas_tras       # nube que declara AMCL; (n, sx, sy): desde la petición n, otra
        self.salto_amcl = salto_amcl              # (n, grados): desde la petición n, AMCL cambia de opinión sobre el rumbo
        self.intruso = intruso                    # (desde, hasta, rad/s): OTRO mueve la base, se mande aquí lo que se mande
        self.kw, self.kv, self.zm_w, self.zm_v, self.lat, self.deriva = kw, kv, zm_w, zm_v, lat, deriva
        self.sesgo, self.ruido = sesgo, ruido
        self.ox, self.oy, self.ooff = 3.0, -2.0, math.radians(37.0)      # el marco de la odometría NO es el del mapa
        self.oyaw = self.yaw + self.ooff          # el rumbo que lleva la odometría (acumulado)
        self.cola = []; self.vc = self.wc = 0.0; self.log = []
        self.hz_scan, self.huecos = hz_scan, huecos; self.t_scan = 0.0; self._tb = 0.0; self._nb = 0; self._xs = []
        self.obst = list(obst)                    # (x, y, desde_s, hasta_s, n_puntos)
        self.mudo_laser = mudo_laser or (1e9, 1e9)          # (desde, hasta): sin barridos en ese tramo
        self.mudo_odom = mudo_odom or (1e9, 1e9)
        self.muere_en, self.sin_odom, self.odom_xy, self.tau = muere_en, sin_odom, odom_xy, tau
        self.vt = self.wt = 0.0                  # velocidad verdadera (con inercia si tau > 0)
        self.nomotion_ok, self.amcl_contesta, self.t_nomotion, self.n_oyentes = nomotion_ok, amcl_contesta, t_nomotion, oyentes
        self._amcl = None; self._pend = []; self._odom = None; self.t_odom = 0.0; self._n = 0
        self.ult = (self.x, self.y, self.yaw); self.n_nomotion = 0; self.v_real = self.w_real = 0.0; self.mov_al_preguntar = []
        self.amcl_muere_tras, self.frente_rompe_en, self.tiembla = amcl_muere_tras, frente_rompe_en, tiembla
        self.retenida_tarde = retenida_tarde      # (dx, dy, dyaw°): la pose retenida es VIEJA y llega después de pedir la nueva
        if retenida_tarde is None:
            self._pub_amcl()
        self._lee_odom(); self._barre()

    # --- la planta
    def _paso(self):
        self.T += self.dt
        while self.cola and self.cola[0][0] <= self.T + 1e-9:
            _, self.vc, self.wc = self.cola.pop(0)
        v, w = self.vc, self.wc
        wt = 0.0 if abs(w) < self.zm_w else self.kw * w
        vt = 0.0 if abs(v) < self.zm_v else self.kv * v
        if abs(v) > 0:
            wt += self.deriva                     # al avanzar, la base se va de lado un poco
        if self.tau > 0:                          # inercia: la velocidad verdadera sigue a la pedida con retardo
            self.wt += (wt - self.wt) * self.dt / self.tau; self.vt += (vt - self.vt) * self.dt / self.tau; wt, vt = self.wt, self.vt
        if self.intruso and self.intruso[0] <= self.T < self.intruso[1]:
            wt += self.intruso[2]
        self.v_real, self.w_real = vt, wt
        self.oyaw += self.odom_yaw_k * wt * self.dt
        self.yaw += wt * self.dt; self.x += vt * math.cos(self.yaw) * self.dt; self.y += vt * math.sin(self.yaw) * self.dt
        oy = self.yaw + self.ooff                 # lazo abierto: integra lo ORDENADO (odom_xy = 1); 0 = no se entera
        self.ox += self.odom_xy * v * math.cos(oy) * self.dt; self.oy += self.odom_xy * v * math.sin(oy) * self.dt
        if self.T - self.t_odom >= 0.02 - 1e-9:
            self._lee_odom()
        if self.T - self.t_scan >= 1.0 / self.hz_scan - 1e-9:
            self.t_scan = self.T
            if not (self.mudo_laser[0] <= self.T < self.mudo_laser[1]) and self.rnd.random() >= self.huecos:
                self._barre()
        if self._amcl is not None and (math.hypot(self.x - self.ult[0], self.y - self.ult[1]) >= 0.05 or abs(A.dif(self.yaw, self.ult[2])) >= 0.1):
            self._pub_amcl()                      # AMCL se renueva solo cada 0,05 m o 0,1 rad
        while self._pend and self._pend[0][0] <= self.T + 1e-9:
            _, que = self._pend.pop(0)
            if que == 'fresca':
                self._pub_amcl()
            else:                                 # la retenida vieja: otra pose, sellada hace 30 s
                dx, dy, dyaw = que; self._n += 1
                self._amcl = {'x': self.x + dx, 'y': self.y + dy, 'yaw': self.yaw + math.radians(dyaw), 't': self.T,
                              'sello': self.T - 30.0, 'n': self._n, 'sx': 0.07, 'sy': 0.07}

    def _lee_odom(self):
        self.t_odom = self.T
        if self.sin_odom or (self.mudo_odom[0] <= self.T < self.mudo_odom[1]):
            return
        self._tbs = -getattr(self, '_tbs', 1.0); tb = math.radians(self.tiembla) * self._tbs     # el rumbo salta ±tiembla grados en cada lectura
        y = self.oyaw
        if self.yaw_congelado and self.yaw_congelado[0] <= self.T < self.yaw_congelado[1]:
            self._helado = y if self._helado is None else self._helado; y = self._helado
        else:
            self._helado = None
        self._odom = {'x': self.ox, 'y': self.oy, 'yaw': y + tb, 't': self.T}

    def _pub_amcl(self):
        g = self.rnd.gauss
        self.ult = (self.x, self.y, self.yaw); self._n += 1
        px = self.p0[0] + self.amcl_ve * (self.x - self.p0[0]); py = self.p0[1] + self.amcl_ve * (self.y - self.p0[1])
        sx, sy = self.sigmas
        if self.sigmas_tras and self.n_nomotion >= self.sigmas_tras[0]:
            sx, sy = self.sigmas_tras[1], self.sigmas_tras[2]
        salto = math.radians(self.salto_amcl[1]) if self.salto_amcl and self.n_nomotion >= self.salto_amcl[0] else 0.0
        self._amcl = {'x': px + self.sesgo[0] + g(0, self.ruido[0]), 'y': py + self.sesgo[1] + g(0, self.ruido[0]),
                      'yaw': self.yaw + salto + math.radians(self.sesgo[2]) + g(0, math.radians(self.ruido[1])), 't': self.T,
                      'sello': self.T, 'n': self._n, 'sx': sx, 'sy': sy}

    def _barre(self):
        """Un barrido de 720 haces desde el láser (a LASER_X del centro), con lo que haya delante; el resto, infinito."""
        r = [float('inf')] * HACES; inc = 2 * math.pi / HACES; c, s = math.cos(self.yaw), math.sin(self.yaw)
        lx, ly = self.x + LASER * c, self.y + LASER * s
        for (px, py, t0, t1, n) in self.obst:
            if not (t0 <= self.T < t1):
                continue
            for k in range(n):                    # n retornos separados 2,5 cm, de lado a lado respecto al robot
                qx = px + (k - (n - 1) / 2.0) * 0.025 * (-s); qy = py + (k - (n - 1) / 2.0) * 0.025 * c
                xr = (qx - lx) * c + (qy - ly) * s; yr = -(qx - lx) * s + (qy - ly) * c
                i = int(round((math.atan2(yr, xr) + math.pi) / inc)) % HACES
                r[i] = min(r[i], math.hypot(xr, yr))
        self._xs = A.pasillo(r, -math.pi, inc, 0.05); self._tb = self.T; self._nb += 1

    # --- lo que ve el programa
    def t(self): return self.T
    def espera(self, dt):
        for _ in range(max(1, int(round(dt / self.dt)))):
            self._paso()
    def odom(self): return self._odom
    def amcl(self): return self._amcl
    def frente(self, alcance):
        if self.frente_rompe_en is not None and self.T >= self.frente_rompe_en:
            raise RuntimeError('fallo de pega')
        return A.n_frente(self._xs, alcance)
    def barridos(self): return self._nb
    def t_barrido(self): return self._tb
    def sello_barrido(self): return self._tb
    def oyentes(self): return self.n_oyentes
    def publica(self, v, w):
        self.log.append((self.T, v, w, self.T - self._tb, self.T - (self._odom['t'] if self._odom else -9)))
        self.cola.append((self.T + self.lat, v, w))
    def nomotion(self):
        self.n_nomotion += 1; self.mov_al_preguntar.append((abs(self.v_real), abs(self.w_real))); self.t_preguntas.append(self.T)
        if not self.nomotion_ok:
            self.espera(0.5); return False
        self.espera(0.02)
        if self.retenida_tarde is not None and self.n_nomotion == 1:
            self._pend.append((self.T + 0.05, self.retenida_tarde))
        if self.amcl_contesta and (self.amcl_muere_tras is None or self.n_nomotion <= self.amcl_muere_tras):
            self._pend.append((self.T + self.t_nomotion, 'fresca'))
        return True
    def vivo(self): return self.muere_en is None or self.T < self.muere_en

    # --- para las comprobaciones
    def falta(self):
        """(axial, lateral, rumbo°) VERDADEROS del punto respecto al robot: axial > 0 = corto."""
        a, l, r = A.errores({'x': self.x, 'y': self.y, 'yaw': self.yaw}, GX, GY, EJE)
        return a, l, math.degrees(r)


OK = 0; MAL = 0; CASO = ''


def comprueba(cond, texto):
    global OK, MAL
    if cond:
        OK += 1
    else:
        MAL += 1; print('  ✗ [%s] %s' % (CASO, texto))


def corre(nombre, pose, cfg=None, **k):
    """Corre el núcleo y comprueba lo que vale SIEMPRE: la base acaba parada; nunca se manda marcha atrás, más de 0,20 rad/s,
    más de 0,06 m/s ni un giro de más de 0,10 rad/s mientras avanza; y nunca se manda avanzar con un barrido de más de
    0,56 s o una odometría de más de 0,36 s, ni girar con una odometría de más de 0,36 s."""
    global CASO
    CASO = nombre
    m = MundoPega(pose, **k); cfg = cfg or A.Cfg(axial=True)
    rc, R = A.corre(m, cfg, GX, GY, EJE)
    m.espera(1.0)                                 # que lleguen las últimas órdenes
    ult = m.log[-5:]
    comprueba(len(ult) == 5 and all(x[1] == 0.0 and x[2] == 0.0 for x in ult), 'las cinco últimas órdenes no son de cero: %s' % ult)
    comprueba(m.vc == 0.0 and m.wc == 0.0, 'la base no acaba parada (v %.3f, w %.3f)' % (m.vc, m.wc))
    comprueba(all(x[1] >= 0.0 for x in m.log), 'hay una orden de marcha atrás')
    comprueba(all(abs(x[2]) <= 0.20 + 1e-9 for x in m.log), 'hay un giro por encima de 0,20 rad/s')
    comprueba(all(x[1] <= cfg.v + 1e-9 for x in m.log), 'hay un avance por encima de %.2f m/s' % cfg.v)
    comprueba(all(abs(x[2]) <= 0.10 + 1e-9 for x in m.log if x[1] > 0), 'gira a más de 0,10 rad/s mientras avanza')
    comprueba(all(x[3] <= 0.56 and x[4] <= 0.36 for x in m.log if x[1] > 0), 'manda avanzar a ciegas: %s'
              % [(round(x[0], 2), round(x[3], 2), round(x[4], 2)) for x in m.log if x[1] > 0 and (x[3] > 0.56 or x[4] > 0.36)][:3])
    comprueba(all(x[4] <= 0.36 for x in m.log if x[2] != 0.0), 'manda girar con la odometría vieja')
    comprueba(R.get('t_s') is not None and isinstance(A.linea(rc, R), str), 'el resumen no se puede escribir')
    comprueba(rc != 3 or not mueve(m), 'acaba con 3 («no se movió nada») y sí mandó moverse')
    comprueba(rc in (0, 1, 2, 3, 4), 'código de salida fuera de 0–4: %s' % rc)
    comprueba(sum(x[1] for x in m.log) * 0.05 <= 0.35 + 0.01, 'manda avanzar %.3f m en total (tope 0,35)' % (sum(x[1] for x in m.log) * 0.05))
    comprueba(all(g['mandado_deg'] <= (abs(g['de_deg']) + math.degrees(cfg.margen_giro)) / cfg.fraccion_min + 1.5 for g in R.get('giros', [])), 'un giro manda más que su presupuesto: %s'
              % [(g['de_deg'], g['mandado_deg']) for g in R.get('giros', [])])
    comprueba(all(v < 0.005 and w < 0.01 for v, w in m.mov_al_preguntar), 'pregunta a AMCL con la base aún en marcha: %s'
              % [(round(v, 3), round(w, 3)) for v, w in m.mov_al_preguntar])
    return rc, R, m


def vmax(m): return max([x[1] for x in m.log] + [0.0])
def wmax(m): return max([abs(x[2]) for x in m.log] + [0.0])
def mueve(m): return any(x[1] != 0.0 or x[2] != 0.0 for x in m.log)


# ---------------- la función del pasillo, sola ----------------
CASO = 'pasillo'
def haz(x, y, n=HACES):
    """Barrido de n haces con UN retorno: el punto (x, y) del marco de la base."""
    r = [float('inf')] * n; inc = 2 * math.pi / n
    xr, yr = x - LASER, y
    r[int(round((math.atan2(yr, xr) + math.pi) / inc)) % n] = math.hypot(xr, yr)
    return A.pasillo(r, -math.pi, inc, 0.05)
morro = MORRO
comprueba(A.n_frente([morro + 0.05, morro + 0.14, morro + 0.16, morro + 0.24], 0.15) == 2, 'n_frente no cuenta hasta 15 cm del morro')
comprueba(len(haz(morro + 0.10, 0.0)) == 1 and abs(haz(morro + 0.10, 0.0)[0] - (morro + 0.10)) < 0.004, 'un punto delante, en el eje, no sale donde está')
comprueba(len(haz(morro + 0.10, 0.31)) == 1 and len(haz(morro + 0.10, -0.31)) == 1, 'no ve la esquina del morro (0,31 m al lado)')
comprueba(len(haz(morro + 0.10, 0.34)) == 0 and len(haz(morro + 0.10, -0.34)) == 0, 'cuenta algo que queda fuera del ancho (0,34 m al lado)')
comprueba(len(haz(morro + 0.02, 0.0)) == 0, 'cuenta lo que está a menos de 3 cm del morro')
comprueba(len(haz(morro + 0.24, 0.0)) == 1 and len(haz(morro + 0.27, 0.0)) == 0, 'el alcance no es de 25 cm')
comprueba(len(haz(-(morro + 0.10), 0.0)) == 0 and len(haz(0.0, 0.25)) == 0, 'cuenta algo de detrás o del costado')
comprueba(A.pasillo([float('nan'), float('inf'), 0.0, 0.01, -1.0], 0.0, 0.01, 0.05) == [], 'cuenta NaN, infinito o por debajo del mínimo')
comprueba(A.pasillo([], 0.0, 0.01, 0.05) == [] and A.pasillo([0.5] * 5, 0.0, 0.0, 0.05) == [], 'un barrido vacío o sin paso de ángulo rompe')
def haz2(x, y, a0, inc, n):
    """Como haz(), con otro convenio de ángulos: de a0 en adelante con paso inc (puede ser negativo)."""
    r = [float('inf')] * n; xr, yr = x - LASER, y
    r[int(round(((math.atan2(yr, xr) - a0) % (2 * math.pi)) / abs(inc))) % n if inc > 0 else int(round(((a0 - math.atan2(yr, xr)) % (2 * math.pi)) / abs(inc))) % n] = math.hypot(xr, yr)
    return A.pasillo(r, a0, inc, 0.05)
for a0, inc, rot in ((0.0, 2 * math.pi / HACES, 'de 0 a 2π'), (math.pi, -2 * math.pi / HACES, 'al revés, de π a -π'), (-math.pi / 2, math.pi / 1000, 'medio barrido, de -90° a 90°')):
    n = HACES if 'medio' not in rot else 1000
    comprueba(len(haz2(morro + 0.10, 0.20, a0, inc, n)) == 1 and len(haz2(morro + 0.10, -0.20, a0, inc, n)) == 1, 'con el barrido %s no ve lo de delante' % rot)
    comprueba(len(haz2(morro + 0.10, 0.31, a0, inc, n)) == 1 and len(haz2(morro + 0.10, -0.31, a0, inc, n)) == 1, 'con el barrido %s no ve la esquina del morro' % rot)
    comprueba(len(haz2(morro + 0.10, 0.34, a0, inc, n)) == 0 and len(haz2(0.0, 0.25, a0, inc, n)) == 0, 'con el barrido %s cuenta lo de fuera' % rot)
import array
comprueba(len(A.pasillo(array.array('f', [0.5] * 5), -0.02, 0.01, 0.05)) == 5, 'no admite el vector de un mensaje de ROS (array de float)')
comprueba(len(A.pasillo([0.5] * 5, -0.02, 0.01, 0.05)) == 5, 'cinco haces de frente a 0,5 m no salen los cinco')

# ---------------- lo normal ----------------
rc, R, m = corre('típico: 0,20 m corto y 4° torcido', desde(0.20, 0.02, 4.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and R['estado'] == 'OK' and R['axial'] == 'OK', 'código %s · %s · axial %s' % (rc, R['estado'], R['axial']))
comprueba(abs(ax) <= 0.035, 'queda a %.3f m a lo largo del eje' % ax); comprueba(abs(ru) <= 1.6, 'queda torcido %.2f°' % ru)
comprueba(abs(la - 0.02) < 0.02, 'el lateral cambió: %.3f' % la)
comprueba(len(R['avances']) == 1 and R['avances'][0]['estado'] == 'LLEGO', 'avances: %s' % R['avances'])
comprueba(R['t_s'] < 15.0, 'tardó %.1f s' % R['t_s'])
comprueba(R['nomotion'] == 2 and m.n_nomotion == 2, 'actualizaciones de AMCL: %d (pedidas %d); esperaba 2' % (R['nomotion'], m.n_nomotion))
comprueba(abs(R['inicial']['axial_m'] - 0.20) < 0.005 and abs(R['inicial']['rumbo_deg'] + 4.0) < 0.1, 'el resumen inicial no cuadra: %s' % R['inicial'])
comprueba(abs(R['final']['axial_m']) <= 0.03 and abs(R['final']['rumbo_deg']) <= 1.5, 'el resumen final no cuadra: %s' % R['final'])
comprueba(not any(k in ('x', 'y') for k in list(R['inicial']) + list(R['final'])), 'el resumen lleva una posición')

rc, R, m = corre('sin --axial: sólo alinea', desde(0.20, 0.02, 4.0), cfg=A.Cfg(axial=False))
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'NO_PEDIDO', 'código %s · axial %s' % (rc, R['axial']))
comprueba(vmax(m) == 0.0 and abs(ax - 0.20) < 0.005, 'sin --axial avanzó (v máx %.3f, falta %.3f)' % (vmax(m), ax))
comprueba(abs(ru) <= 1.6 and R['nomotion'] == 1 and m.n_nomotion == 1, 'torcido %.2f° · actualizaciones %d' % (ru, m.n_nomotion))

rc, R, m = corre('ya está en su sitio y alineado', desde(0.01, 0.0, 0.5))
comprueba(rc == 0 and R['axial'] == 'OK' and not mueve(m) and m.n_nomotion == 1, 'código %s · axial %s · mandó algo: %s' % (rc, R['axial'], mueve(m)))

rc, R, m = corre('torcido al otro lado (-6°)', desde(0.15, -0.05, -6.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(ru) <= 1.6 and abs(ax) <= 0.035, 'código %s · rumbo %.2f° · axial %.3f' % (rc, ru, ax))

# ---------------- la base que cuesta mover ----------------
rc, R, m = corre('zona muerta de giro (no gira por debajo de 0,15 rad/s)', desde(0.20, 0.0, 3.0), zm_w=0.15)
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(ru) <= 1.6, 'código %s · rumbo %.2f°' % (rc, ru))
comprueba(R['giros'][0]['subidas'] >= 1 and wmax(m) <= 0.20 + 1e-9, 'subidas %s · w máx %.3f' % (R['giros'][0]['subidas'], wmax(m)))

rc, R, m = corre('sin zona muerta el mando no sube', desde(0.20, 0.0, 3.0))
comprueba(R['giros'][0]['subidas'] == 0, 'subió el mando sin hacer falta: %s' % R['giros'][0])

rc, R, m = corre('la base no gira nunca', desde(0.20, 0.0, 5.0), kw=0.0)
ax, la, ru = m.falta()
comprueba(rc == 1 and R['estado'] == 'NO_GIRA', 'código %s · %s' % (rc, R['estado']))
comprueba(vmax(m) == 0.0 and abs(ax - 0.20) < 0.005, 'avanzó sin estar alineado')
comprueba(3.5 < R['giros'][0]['t_s'] < 5.5, 'el giro duró %.1f s (esperaba dejarlo a los 4 s: 2 s de subir el mando y 2 s al tope)' % R['giros'][0]['t_s'])
comprueba(m.n_nomotion == 2 and abs(R['final']['rumbo_deg'] + 5.0) < 0.1, 'sin alinear no deja una pose fresca para el guion (%d peticiones, final %s)' % (m.n_nomotion, R['final']))

rc, R, m = corre('resbala al avanzar (avanza el 85 % de lo ordenado)', desde(0.25, 0.0, 0.0), kv=0.85)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OK' and abs(ax) <= 0.035, 'código %s · axial %s · falta %.3f' % (rc, R['axial'], ax))
comprueba(len(R['avances']) == 2 and m.n_nomotion == 3, 'avances: %d (esperaba 2: el segundo corrige el resbalón)' % len(R['avances']))
comprueba(len(R['avances']) == 2 and 0.015 < R['avances'][1]['pedido_m'] < 0.030, 'el repaso no apunta 1,5 cm más acá: %s' % R['avances'])

rc, R, m = corre('no avanza nada (zona muerta de avance): no insiste', desde(0.20, 0.0, 0.0), zm_v=0.10)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'NO_AVANZA' and len(R['avances']) == 1, 'código %s · axial %s · avances %d' % (rc, R['axial'], len(R['avances'])))
comprueba(abs(ax - 0.20) < 0.005 and abs(R['final']['axial_m'] - 0.20) < 0.01, 'falta %.3f · el resumen dice %s' % (ax, R['final']))

rc, R, m = corre('avanza la mitad de lo ordenado: se acaba lo que cabe mandar (0,35 m) y lo deja', desde(0.30, 0.0, 0.0), kv=0.5)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'TOPE_TOTAL' and len(R['avances']) == 2, 'código %s · axial %s · avances %d' % (rc, R['axial'], len(R['avances'])))
comprueba(0.11 < ax < 0.14, 'queda a %.3f m (esperaba unos 0,125: la mitad de 0,35 mandados)' % ax)

rc, R, m = corre('la odometría no se entera del avance: para al segundo', desde(0.30, 0.0, 0.0), odom_xy=0.0)
ax, la, ru = m.falta()
comprueba(R['axial'] == 'NO_AVANZA' and R['avances'][0]['estado'] == 'NO_AVANZA', 'axial %s · %s' % (R['axial'], R['avances']))
comprueba(0.30 - ax < 0.09, 'avanzó %.3f m con la odometría parada' % (0.30 - ax))

rc, R, m = corre('la odometría ve un tercio del avance y la base avanza entera: el tope de mando lo corta', desde(0.20, 0.0, 0.0), odom_xy=0.3)
ax, la, ru = m.falta()
comprueba(R['avances'][0]['estado'] == 'TIEMPO' and len(R['avances']) == 1 and R['axial'] == 'PASADO', 'axial %s · %s' % (R['axial'], R['avances']))
comprueba(0.20 - ax <= 1.25 * 0.20 + 0.05, 'avanzó %.3f m para 0,20 pedidos (tope 1,25 veces más 3 cm)' % (0.20 - ax))

rc, R, m = corre('odometría fiel y base lenta (la mitad): manda lo que cabe (0,35 m), mide y no insiste', desde(0.30, 0.0, 0.0), odom_xy=0.5, kv=0.5)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'TOPE_TOTAL' and 0.11 < ax < 0.14 and R['avances'][0]['estado'] == 'TIEMPO' and len(R['avances']) == 1, 'axial %s · falta %.3f · %s' % (R['axial'], ax, [a['estado'] for a in R['avances']]))
rc, R, m = corre('odometría fiel y base algo lenta (el 60 %): corta por tiempo, mide y sigue', desde(0.20, 0.0, 0.0), odom_xy=0.6, kv=0.6)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OK' and abs(ax) <= 0.035 and R['avances'][0]['estado'] == 'TIEMPO' and len(R['avances']) >= 2, 'axial %s · falta %.3f · %s' % (R['axial'], ax, [a['estado'] for a in R['avances']]))
rc, R, m = corre('odometría fiel y base casi entera (el 80 %): llega de una vez', desde(0.20, 0.0, 0.0), odom_xy=0.8, kv=0.8)
comprueba(rc == 0 and R['axial'] == 'OK' and abs(m.falta()[0]) <= 0.035 and len(R['avances']) == 1, 'axial %s · falta %.3f · %s' % (R['axial'], m.falta()[0], [a['estado'] for a in R['avances']]))

rc, R, m = corre('base con inercia y zona muerta que se pasa de largo al girar: vuelve a mirar y corrige', desde(0.0, 0.0, 4.0), cfg=A.Cfg(axial=False), zm_w=0.15, kw=1.0, tau=0.3)
comprueba(rc == 0 and abs(m.falta()[2]) <= 1.6, 'código %s · %s · rumbo %.2f°' % (rc, R['estado'], m.falta()[2]))

rc, R, m = corre('el rumbo de la odometría tiembla (±0,05°): nunca la ve parada, sigue igual y lo apunta', desde(0.20, 0.0, 4.0), tiembla=0.05)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OK' and abs(ru) <= 1.7 and abs(ax) <= 0.035 and R['sin_ver_parada'] >= 1 and R['t_s'] < 20.0, 'código %s · %s · rumbo %.2f° · sin ver parada %s · %.1f s' % (rc, R['estado'], ru, R['sin_ver_parada'], R['t_s']))
rc, R, m = corre('base normal: la ve parada siempre', desde(0.20, 0.0, 4.0))
comprueba(R['sin_ver_parada'] == 0, 'no vio parada una base que para en seco: %s' % R['sin_ver_parada'])

rc, R, m = corre('base con inercia al avanzar: AMCL se pregunta con la base ya parada', desde(0.25, 0.0, 3.0), tau=0.25)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OK' and abs(ax) <= 0.035 and abs(ru) <= 1.6, 'código %s · %s · axial %s · falta %.3f · rumbo %.2f°' % (rc, R['estado'], R['axial'], ax, ru))

rc, R, m = corre('la base se va de lado al avanzar', desde(0.30, 0.0, 0.0), deriva=0.03)
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(ru) <= 1.6 and abs(ax) <= 0.035, 'código %s · rumbo %.2f° · axial %.3f' % (rc, ru, ax))

rc, R, m = corre('la base se tuerce al avanzar (unos 7°): el giro de corrección no pasa de 0,10 y el rumbo se arregla al final', desde(0.30, 0.0, 0.0), deriva=0.055)
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(ru) <= 1.6 and len(R['giros']) == 2 and max(abs(x[2]) for x in m.log if x[1] > 0) > 0.099 and 4.0 < abs(R['giros'][1]['de_deg']) < 10.0,
          'código %s · %s · rumbo %.2f° · giros %s' % (rc, R['estado'], ru, [g['de_deg'] for g in R['giros']]))
rc, R, m = corre('la base se tuerce MUCHO al avanzar (unos 15°): no da ese giro junto a la puerta y lo dice', desde(0.30, 0.0, 0.0), deriva=0.08)
ax, la, ru = m.falta()
comprueba(rc == 1 and R['estado'] == 'RUMBO_SALTO' and len(R['giros']) == 1 and abs(ru) > 10.0 and abs(R['final']['rumbo_deg'] - ru) < 0.3 and max(abs(x[2]) for x in m.log if x[1] > 0) > 0.099,
          'código %s · %s · rumbo %.2f° · dice %s · giros %d' % (rc, R['estado'], ru, R['final'], len(R['giros'])))

rc, R, m = corre('avanza de más (115 %): se pasa un poco y no retrocede', desde(0.30, 0.0, 0.0), kv=1.15)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'PASADO' and -0.06 < ax < -0.03 and len(R['avances']) == 1, 'axial %s · falta %.3f' % (R['axial'], ax))

# ---------------- AMCL ----------------
rc, R, m = corre('AMCL con sesgo (3 cm, 1°): el lazo se cierra sobre AMCL', desde(0.20, 0.0, 3.0), sesgo=(0.02, -0.03, 1.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(R['final']['axial_m']) <= 0.03, 'código %s · AMCL dice %s' % (rc, R['final']))
comprueba(abs(ax) <= 0.07 and abs(ru) <= 2.7, 'la verdad queda a %.3f m y %.2f° (sesgo incluido)' % (ax, ru))

rc, R, m = corre('la pose retenida es VIEJA (8° y 10 cm de otra) y llega tarde: no se usa', desde(0.20, 0.0, 4.0), retenida_tarde=(0.07, 0.07, 8.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(ru) <= 1.6 and abs(ax) <= 0.035, 'se ancló a la pose vieja: verdad %.3f m y %.2f°' % (ax, ru))
comprueba(abs(R['inicial']['rumbo_deg'] + 4.0) < 0.1, 'el resumen inicial salió de la pose vieja: %s' % R['inicial'])

rc, R, m = corre('AMCL no contesta', desde(0.20, 0.0, 4.0), amcl_contesta=False)
comprueba(rc == 3 and R['estado'] == 'SIN_AMCL' and not mueve(m), 'código %s · %s · mandó algo: %s' % (rc, R['estado'], mueve(m)))
comprueba(m.n_nomotion == 2, 'peticiones a AMCL: %d (esperaba 2 intentos)' % m.n_nomotion)

rc, R, m = corre('AMCL sólo tiene la pose vieja y no contesta', desde(0.20, 0.0, 4.0), amcl_contesta=False, retenida_tarde=(0.07, 0.07, 8.0))
comprueba(rc == 3 and R['estado'] == 'SIN_AMCL' and not mueve(m), 'código %s · %s · mandó algo: %s' % (rc, R['estado'], mueve(m)))

rc, R, m = corre('el servicio de AMCL no está', desde(0.20, 0.0, 4.0), nomotion_ok=False)
comprueba(rc == 3 and R['estado'] == 'SIN_AMCL' and not mueve(m), 'código %s · %s' % (rc, R['estado']))

rc, R, m = corre('sin odometría desde el principio', desde(0.20, 0.0, 4.0), sin_odom=True)
comprueba(rc == 3 and R['estado'] == 'SIN_DATOS' and not mueve(m), 'código %s · %s' % (rc, R['estado']))

rc, R, m = corre('nadie escucha las órdenes', desde(0.20, 0.0, 4.0), oyentes=0)
comprueba(rc == 3 and R['estado'] == 'SIN_BASE' and not mueve(m) and m.n_nomotion == 0, 'código %s · %s' % (rc, R['estado']))

rc, R, m = corre('AMCL deja de contestar tras el avance', desde(0.20, 0.0, 3.0), amcl_muere_tras=1)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'SIN_AMCL' and len(R['avances']) == 1 and abs(ru) <= 1.6, 'código %s · %s · axial %s · avances %d' % (rc, R['estado'], R['axial'], len(R['avances'])))

# ---------------- lo que no se toca ----------------
rc, R, m = corre('pasado del punto (10 cm): no retrocede', desde(-0.10, 0.0, 2.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'PASADO' and vmax(m) == 0.0 and abs(ax + 0.10) < 0.005, 'código %s · axial %s · v máx %.3f' % (rc, R['axial'], vmax(m)))

rc, R, m = corre('demasiado lejos (0,45 m): no avanza', desde(0.45, 0.0, 2.0))
comprueba(rc == 0 and R['axial'] == 'LEJOS' and vmax(m) == 0.0, 'código %s · axial %s · v máx %.3f' % (rc, R['axial'], vmax(m)))

rc, R, m = corre('justo dentro del alcance (0,34 m): avanza', desde(0.34, 0.0, 0.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OK' and abs(ax) <= 0.035 and len(R['avances']) == 1, 'axial %s · falta %.3f · avances %d' % (R['axial'], ax, len(R['avances'])))
comprueba(all(a['pedido_m'] <= 0.35 + 1e-9 for a in R['avances']), 'un avance pasa de 0,35 m: %s' % R['avances'])

rc, R, m = corre('muy torcido (60°): no es una alineación', desde(0.20, 0.0, 60.0))
comprueba(rc == 1 and R['estado'] == 'MUY_TORCIDO' and not mueve(m), 'código %s · %s · mandó algo: %s' % (rc, R['estado'], mueve(m)))

rc, R, m = corre('torcido 20°: gira sin pasar de 0,20', desde(0.10, 0.0, 20.0))
ax, la, ru = m.falta()
comprueba(rc == 0 and abs(ru) <= 1.6 and wmax(m) <= 0.20 + 1e-9, 'código %s · rumbo %.2f° · w máx %.3f' % (rc, ru, wmax(m)))

# ---------------- la ley de giro es la de alinear() ----------------
rc, R, m = corre('8° sin «sobre»: primer mando 1,2 · error', desde(0.0, 0.0, 8.0), cfg=A.Cfg(axial=False))
w1 = [x[2] for x in m.log if x[2] != 0.0][0]
comprueba(abs(abs(w1) - 1.2 * math.radians(8.0)) < 0.002, 'primer mando %.3f (esperaba %.3f)' % (w1, 1.2 * math.radians(8.0)))
comprueba(w1 < 0, 'gira hacia el lado equivocado')
rc, R, m = corre('-8°: gira hacia el otro lado', desde(0.0, 0.0, -8.0), cfg=A.Cfg(axial=False))
comprueba([x[2] for x in m.log if x[2] != 0.0][0] > 0 and abs(m.falta()[2]) <= 1.6, 'gira hacia el lado equivocado')
rc, R, m = corre('8° con «sobre» 5,7°: primer mando al tope', desde(0.0, 0.0, 8.0), cfg=A.Cfg(axial=False, sobre=math.radians(5.7)))
w1 = [x[2] for x in m.log if x[2] != 0.0][0]
comprueba(abs(abs(w1) - 0.20) < 1e-9, 'primer mando %.3f (esperaba 0,200)' % w1)
rc, R, m = corre('2°: el mando no baja de 0,05', desde(0.0, 0.0, 2.0), cfg=A.Cfg(axial=False))
ws = [abs(x[2]) for x in m.log if x[2] != 0.0]
comprueba(ws and min(ws) >= 0.05 - 1e-9, 'hay un mando por debajo de 0,05: %s' % (min(ws) if ws else None))
rc, R, m = corre('1,4°: dentro de la tolerancia, no manda nada', desde(0.0, 0.0, 1.4), cfg=A.Cfg(axial=False))
comprueba(rc == 0 and not mueve(m) and R['giros'][0]['t_s'] == 0.0 and R['t_s'] < 1.2, 'dentro de 1,5° y aun así entra al lazo de giro (%.2f s)' % R['t_s'])
rc, R, m = corre('1,7°: fuera de la tolerancia, gira', desde(0.0, 0.0, 1.7), cfg=A.Cfg(axial=False))
comprueba(rc == 0 and mueve(m) and abs(m.falta()[2]) <= 1.5, 'no corrigió 1,7°')

# ---------------- obstáculos ----------------
def delante(pose, d_morro, lado=0.0):               # punto a d_morro m por delante del morro y `lado` m a la izquierda
    c, s = math.cos(pose[2]), math.sin(pose[2])
    return (pose[0] + (MORRO + d_morro) * c - lado * s, pose[1] + (MORRO + d_morro) * s + lado * c)
p = desde(0.20, 0.0, 0.0); q = delante(p, 0.15)
rc, R, m = corre('obstáculo delante antes de avanzar', p, obst=[(q[0], q[1], 0.0, 1e9, 8)])
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OBSTACULO' and vmax(m) == 0.0 and abs(ax - 0.20) < 0.005, 'código %s · axial %s · v máx %.3f' % (rc, R['axial'], vmax(m)))

q = delante(p, 0.45)
rc, R, m = corre('obstáculo lejos (45 cm del morro): no estorba', p, obst=[(q[0], q[1], 0.0, 1e9, 8)])
comprueba(rc == 0 and R['axial'] == 'OK', 'código %s · axial %s' % (rc, R['axial']))

p = desde(0.30, 0.0, 0.0); q = delante(p, 0.28)
rc, R, m = corre('obstáculo que aparece a mitad del avance', p, obst=[(q[0], q[1], 2.2, 1e9, 8)])
ax, la, ru = m.falta()
comprueba(R['axial'] == 'OBSTACULO' and 0.0 < 0.30 - ax < 0.20, 'axial %s · avanzó %.3f m' % (R['axial'], 0.30 - ax))
comprueba((0.28 - (0.30 - ax)) > 0.05, 'el morro acabó a %.3f m del obstáculo' % (0.28 - (0.30 - ax)))

p = desde(0.20, 0.0, 0.0); q = delante(p, 0.15)
rc, R, m = corre('atípico de UN barrido: no para', p, obst=[(q[0], q[1], 1.30, 1.42, 8)])
comprueba(rc == 0 and R['axial'] == 'OK', 'código %s · axial %s' % (rc, R['axial']))

rc, R, m = corre('4 retornos (menos de 5) no son obstáculo', p, obst=[(q[0], q[1], 0.0, 1e9, 4)])
comprueba(rc == 0 and R['axial'] == 'OK', 'código %s · axial %s' % (rc, R['axial']))

q = delante(p, 0.10, 0.45)
rc, R, m = corre('algo al lado, fuera del ancho del robot: no estorba', p, obst=[(q[0], q[1], 0.0, 1e9, 6)])
comprueba(rc == 0 and R['axial'] == 'OK', 'código %s · axial %s' % (rc, R['axial']))

q = delante(p, 0.10, 0.25)
rc, R, m = corre('algo delante de la esquina del morro: no avanza', p, obst=[(q[0], q[1], 0.0, 1e9, 6)])
comprueba(R['axial'] == 'OBSTACULO' and vmax(m) == 0.0, 'código %s · axial %s · v máx %.3f' % (rc, R['axial'], vmax(m)))

# ---------------- huecos, sensores mudos, guion muerto, tiempo ----------------
rc, R, m = corre('hueco del láser de 0,9 s a mitad del avance: espera y sigue', desde(0.30, 0.0, 0.0), mudo_laser=(2.0, 2.9))
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'OK' and abs(ax) <= 0.035, 'código %s · %s · axial %s · falta %.3f' % (rc, R['estado'], R['axial'], ax))
comprueba(sum(a['pausas'] for a in R['avances']) >= 1, 'no hizo pausa con el láser callado')
rc, R, m = corre('hueco de la odometría de 0,8 s a mitad del giro: espera y sigue', desde(0.0, 0.0, 20.0), cfg=A.Cfg(axial=False), mudo_odom=(1.5, 2.3))
comprueba(rc == 0 and abs(m.falta()[2]) <= 1.6 and R['giros'][0]['pausas'] >= 1, 'código %s · %s · rumbo %.2f° · pausas %s' % (rc, R['estado'], m.falta()[2], R['giros'][0]['pausas']))
rc, R, m = corre('láser mudo del todo a mitad del giro', desde(0.20, 0.0, 40.0), mudo_laser=(1.5, 1e9))
comprueba(rc == 2 and R['estado'] == 'LASER_MUDO', 'código %s · %s' % (rc, R['estado']))
comprueba(m.n_nomotion == 2 and abs(R['final']['rumbo_deg'] - m.falta()[2]) < 0.2, 'tras la parada de seguridad no deja una pose de AHORA para el guion (%d peticiones; dice %s y es %.2f)' % (m.n_nomotion, R['final'], m.falta()[2]))
rc, R, m = corre('láser mudo del todo a mitad del avance', desde(0.33, 0.0, 0.0), mudo_laser=(2.5, 1e9))
ax, la, ru = m.falta()
comprueba(rc == 2 and R['estado'] == 'LASER_MUDO' and 0.33 - ax < 0.15, 'código %s · %s · avanzó %.3f' % (rc, R['estado'], 0.33 - ax))
rc, R, m = corre('odometría muda del todo a mitad del giro', desde(0.20, 0.0, 12.0), mudo_odom=(1.5, 1e9))
comprueba(rc == 2 and R['estado'] == 'ODOM_MUDO', 'código %s · %s' % (rc, R['estado']))
rc, R, m = corre('muere el guion a mitad del avance', desde(0.33, 0.0, 0.0), muere_en=2.5)
ax, la, ru = m.falta()
comprueba(rc == 4 and R['estado'] == 'PADRE_O_SEÑAL' and 0.33 - ax < 0.15, 'código %s · %s · avanzó %.3f' % (rc, R['estado'], 0.33 - ax))
comprueba(m.n_nomotion == 1, 'tras el corte pide algo más a AMCL (%d peticiones; esperaba sólo la del principio)' % m.n_nomotion)
rc, R, m = corre('muere el guion antes de empezar', desde(0.33, 0.0, 5.0), muere_en=0.0)
comprueba(rc == 4 and R['estado'] == 'PADRE_O_SEÑAL' and not mueve(m), 'código %s · %s · mandó algo: %s' % (rc, R['estado'], mueve(m)))
rc, R, m = corre('muere el guion a mitad del giro', desde(0.0, 0.0, 20.0), cfg=A.Cfg(axial=False), muere_en=1.0)
comprueba(rc == 4 and R['estado'] == 'PADRE_O_SEÑAL' and mueve(m) and abs(m.falta()[2]) > 10.0, 'código %s · %s · rumbo %.1f°' % (rc, R['estado'], m.falta()[2]))
rc, R, m = corre('el servicio de AMCL no está: dos peticiones y no puede empezar', desde(0.20, 0.0, 4.0), nomotion_ok=False)
comprueba(rc == 3 and R['estado'] == 'SIN_AMCL' and m.n_nomotion == 2 and not mueve(m), 'código %s · %s · peticiones %d' % (rc, R['estado'], m.n_nomotion))
t_pide = m.t_preguntas[0]                      # cuándo hace la primera petición: el corte se pone a mitad de ella
rc, R, m = corre('corte mientras pide a AMCL y el servicio no está: sale con 4, no vuelve a pedir', desde(0.20, 0.0, 4.0), nomotion_ok=False, muere_en=t_pide + 0.2)
comprueba(rc == 4 and not mueve(m) and m.n_nomotion == 1, 'código %s · %s · peticiones %d' % (rc, R['estado'], m.n_nomotion))
rc, R, m = corre('tope total de tiempo', desde(0.33, 0.0, 10.0), cfg=A.Cfg(axial=True, tope=3.0), kw=0.05)
comprueba(rc == 1 and R['estado'] == 'TOPE', 'código %s · %s' % (rc, R['estado']))
rc, R, m = corre('un fallo cualquiera a mitad del avance: para y sale con 2', desde(0.30, 0.0, 0.0), frente_rompe_en=2.5)
comprueba(rc == 2 and R['estado'].startswith('ERROR RuntimeError') and 0.30 - m.falta()[0] < 0.15, 'código %s · %s' % (rc, R['estado']))
rc, R, m = corre('láser a 4 Hz con un 10 % de huecos: no lo toma por mudo', desde(0.25, 0.0, 4.0), hz_scan=4.0, huecos=0.10, semilla=7)
comprueba(rc == 0 and R['axial'] == 'OK', 'código %s · %s · axial %s' % (rc, R['estado'], R['axial']))

# ---------------- versión 2: lo que la revisión echó en falta ----------------
# el giro es continuo: sus dos frenos
rc, R, m = corre('rumbo de la odometría CLAVADO con mensajes frescos (8°, con «sobre»): lo deja a los 2 s', desde(0.0, 0.0, 8.0),
                 cfg=A.Cfg(axial=False, sobre=math.radians(5.7)), yaw_congelado=(0.0, 1e9))
girado = m.falta()[2] + 8.0
comprueba(rc == 1 and R['estado'] == 'NO_GIRA', 'código %s · %s' % (rc, R['estado']))
comprueba(2.0 < girado < 8.5, 'la base giró de verdad %.1f° con el rumbo clavado (esperaba unos 7°; sin freno serían unos 86°)' % girado)
comprueba(2.0 <= R['giros'][0]['t_s'] < 3.5 and m.n_nomotion == 2, 'el giro duró %.1f s · peticiones %d' % (R['giros'][0]['t_s'], m.n_nomotion))
rc, R, m = corre('rumbo CLAVADO, error pequeño (3°, sin «sobre»): lo corta el presupuesto o el freno', desde(0.0, 0.0, 3.0),
                 cfg=A.Cfg(axial=False), yaw_congelado=(0.0, 1e9))
girado = m.falta()[2] + 3.0
comprueba(rc == 1 and R['estado'] in ('NO_GIRA', 'PRESUPUESTO') and girado < 12.5, 'código %s · %s · giró de verdad %.1f°' % (rc, R['estado'], girado))
rc, R, m = corre('rumbo clavado sólo 0,6 s: sigue y alinea', desde(0.0, 0.0, 10.0), cfg=A.Cfg(axial=False), yaw_congelado=(1.0, 1.6))
comprueba(rc == 0 and abs(m.falta()[2]) <= 1.6, 'código %s · %s · rumbo %.2f°' % (rc, R['estado'], m.falta()[2]))
rc, R, m = corre('la odometría ve la décima parte de lo que gira la base: lo corta el presupuesto', desde(0.0, 0.0, 6.0),
                 cfg=A.Cfg(axial=False), odom_yaw_k=0.1)
girado = m.falta()[2] + 6.0
comprueba(rc == 1 and R['estado'] == 'PRESUPUESTO' and girado < 17.5 and R['giros'][0]['mandado_deg'] <= 56.5,
          'código %s · %s · giró de verdad %.1f° · mandó %s°' % (rc, R['estado'], girado, R['giros'][0]['mandado_deg']))
rc, R, m = corre('base lenta pero que gira (el 20 % de lo mandado, 12°): el presupuesto alcanza', desde(0.0, 0.0, 12.0), cfg=A.Cfg(axial=False), kw=0.20)
comprueba(rc == 0 and abs(m.falta()[2]) <= 1.6, 'código %s · %s · rumbo %.2f° · mandó %s°' % (rc, R['estado'], m.falta()[2], R['giros'][0]['mandado_deg']))
# con ese ruido (2° de una lectura a la siguiente) no hay garantía de nada: lo que se exige es que no se dé por alineado
# con el rumbo de verdad fuera de la tolerancia más el ruido, y lo de siempre (presupuesto de giro, base parada al acabar)
rc, R, m = corre('rumbo que salta ±1° en cada lectura: si lo da por bueno, el rumbo de verdad está dentro de 2,6°', desde(0.0, 0.0, 4.0), cfg=A.Cfg(axial=False), tiembla=1.0)
comprueba(rc in (0, 1) and (rc == 1 or abs(m.falta()[2]) <= 2.6), 'código %s · %s · rumbo de verdad %.2f°' % (rc, R['estado'], m.falta()[2]))

# el tope de 25 s de un giro: con el presupuesto casi siempre se llega antes; aquí se abre el presupuesto A PROPÓSITO
rc, R, m = corre('base que gira al 4 % de lo mandado (20°): lo corta el presupuesto', desde(0.0, 0.0, 20.0), cfg=A.Cfg(axial=False), kw=0.04)
comprueba(rc == 1 and R['estado'] == 'PRESUPUESTO' and R['giros'][0]['t_s'] < 16.0 and m.n_nomotion == 2, 'código %s · %s · %.1f s · peticiones %d' % (rc, R['estado'], R['giros'][0]['t_s'], m.n_nomotion))
rc, R, m = corre('base que gira al 4 % (20°), con el presupuesto abierto a propósito: lo corta el tope de 25 s', desde(0.0, 0.0, 20.0),
                 cfg=A.Cfg(axial=False, fraccion_min=0.01), kw=0.04)
comprueba(rc == 1 and R['estado'] == 'TIEMPO' and 24.0 < R['giros'][0]['t_s'] < 27.5 and m.n_nomotion == 2, 'código %s · %s · %.1f s · peticiones %d' % (rc, R['estado'], R['giros'][0]['t_s'], m.n_nomotion))

# otro mueve la base (un objetivo de Nav2 que sigue vivo): no se da por parada
rc, R, m = corre('OTRO gira la base desde antes de empezar: ni pregunta a AMCL ni manda nada', desde(0.0, 0.0, 4.0),
                 cfg=A.Cfg(axial=False), intruso=(0.0, 1e9, 0.03))
comprueba(rc == 1 and R['estado'] == 'NO_PARA' and R['sin_parar'] >= 1 and m.n_nomotion == 0 and not mueve(m) and R['t_s'] < 3.0,
          'código %s · %s · sin parar %s · peticiones %d · mandó algo %s · %.1f s' % (rc, R['estado'], R['sin_parar'], m.n_nomotion, mueve(m), R['t_s']))
rc, R, m = corre('OTRO gira la base desde la mitad del giro y ya no para: no lo da por alineado ni pregunta más a AMCL', desde(0.0, 0.0, 6.0),
                 cfg=A.Cfg(axial=False), intruso=(1.0, 1e9, -0.03))
comprueba(rc == 1 and R['estado'] == 'NO_PARA' and R['sin_parar'] >= 1 and m.n_nomotion == 1, 'código %s · %s · sin parar %s · peticiones %d' % (rc, R['estado'], R['sin_parar'], m.n_nomotion))
for signo in (1.0, -1.0):                      # despacio: tras la espera el rumbo aún está dentro de la tolerancia, pero la base NO ha parado
    rc, R, m = corre('OTRO empuja despacio la base y no para (%+.3f rad/s): no lo da por alineado' % (0.015 * signo), desde(0.0, 0.0, 6.0),
                     cfg=A.Cfg(axial=False), intruso=(1.0, 1e9, 0.015 * signo))
    comprueba(rc == 1 and R['estado'] == 'NO_PARA' and R['sin_parar'] >= 1 and m.n_nomotion == 1, 'código %s · %s · sin parar %s · peticiones %d' % (rc, R['estado'], R['sin_parar'], m.n_nomotion))
rc, R, m = corre('OTRO gira la base un rato a mitad del giro (de 1 a 4 s) y luego para: alinea', desde(0.0, 0.0, 6.0), cfg=A.Cfg(axial=False), intruso=(1.0, 4.0, -0.03))
comprueba(rc == 0 and abs(m.falta()[2]) <= 1.6 and m.n_nomotion == 1, 'código %s · %s · rumbo %.2f° · mandó %s°' % (rc, R['estado'], m.falta()[2], [g['mandado_deg'] for g in R['giros']]))
rc, R, m = corre('láser mudo a mitad del giro y OTRO girando la base: para y NO pregunta a AMCL en marcha', desde(0.20, 0.0, 40.0), mudo_laser=(1.5, 1e9), intruso=(1.0, 1e9, 0.04))
comprueba(rc == 2 and R['estado'] == 'LASER_MUDO' and m.n_nomotion == 1, 'código %s · %s · peticiones %d' % (rc, R['estado'], m.n_nomotion))
rc, R, m = corre('odometría muda del todo a mitad del giro: para y no pregunta a AMCL (no puede saber si está parada)', desde(0.20, 0.0, 12.0), mudo_odom=(1.5, 1e9))
comprueba(rc == 2 and R['estado'] == 'ODOM_MUDO' and m.n_nomotion == 1, 'código %s · %s · peticiones %d' % (rc, R['estado'], m.n_nomotion))
rc, R, m = corre('OTRO empieza a girar la base durante el avance: no pregunta a AMCL ni sigue', desde(0.30, 0.0, 0.0), intruso=(2.0, 1e9, 0.05))
comprueba(rc == 1 and R['estado'] == 'NO_PARA' and R['axial'] == 'NO_PARA' and len(R['avances']) == 1 and m.n_nomotion == 1,
          'código %s · %s · axial %s · avances %d · peticiones %d' % (rc, R['estado'], R['axial'], len(R['avances']), m.n_nomotion))

# el avance: tope total, nube ancha, salto de rumbo, empujar contra lo que el láser no ve
rc, R, m = corre('AMCL ve el 30 % de cada avance y la base avanza entera (falta 0,34 m): un avance y se acabó', desde(0.34, 0.0, 0.0), amcl_ve=0.3)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'TOPE_TOTAL' and len(R['avances']) == 1 and 0.34 - ax <= 0.36, 'axial %s · avances %d · avanzó de verdad %.3f m (sin tope serían unos 0,74)' % (R['axial'], len(R['avances']), 0.34 - ax))
rc, R, m = corre('AMCL ve el 30 % de cada avance (falta 0,20 m): lo mandado no pasa de 0,30 m', desde(0.20, 0.0, 0.0), amcl_ve=0.3)
ax, la, ru = m.falta()
comprueba(R['axial'] == 'TOPE_TOTAL' and 0.20 - ax <= 0.31, 'axial %s · avances %d · avanzó de verdad %.3f m (tope: los 0,20 del principio más 0,10)' % (R['axial'], len(R['avances']), 0.20 - ax))
rc, R, m = corre('AMCL ve el 40 % de cada avance (falta 0,15 m): tres avances y se acaba', desde(0.15, 0.0, 0.0), amcl_ve=0.4)
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'AGOTADO' and len(R['avances']) == 3 and 0.15 - ax <= 0.26, 'código %s · axial %s · avances %d · avanzó de verdad %.3f m' % (rc, R['axial'], len(R['avances']), 0.15 - ax))
rc, R, m = corre('AMCL declara la nube ancha (0,23 m): alinea y NO avanza', desde(0.20, 0.0, 4.0), sigmas=(0.16, 0.16))
ax, la, ru = m.falta()
comprueba(rc == 0 and R['axial'] == 'AMCL_INCIERTO' and vmax(m) == 0.0 and abs(ru) <= 1.6 and abs(ax - 0.20) < 0.005, 'código %s · axial %s · v máx %.3f · rumbo %.2f°' % (rc, R['axial'], vmax(m), ru))
rc, R, m = corre('nube de 0,18 m (por debajo de 0,20): avanza', desde(0.20, 0.0, 4.0), sigmas=(0.13, 0.13))
comprueba(rc == 0 and R['axial'] == 'OK' and abs(m.falta()[0]) <= 0.035, 'código %s · axial %s · falta %.3f' % (rc, R['axial'], m.falta()[0]))
rc, R, m = corre('AMCL no trae la nube: no avanza', desde(0.20, 0.0, 4.0), sigmas=(None, None))
comprueba(rc == 0 and R['axial'] == 'AMCL_INCIERTO' and vmax(m) == 0.0, 'código %s · axial %s · v máx %.3f' % (rc, R['axial'], vmax(m)))
rc, R, m = corre('la nube se ensancha tras el primer avance: no hay repaso', desde(0.25, 0.0, 0.0), kv=0.7, sigmas_tras=(2, 0.2, 0.2))
comprueba(rc == 0 and R['axial'] == 'AMCL_INCIERTO' and len(R['avances']) == 1, 'código %s · axial %s · avances %d' % (rc, R['axial'], len(R['avances'])))
rc, R, m = corre('AMCL cambia de opinión 15° tras el avance: NO gira junto a la puerta', desde(0.20, 0.0, 3.0), salto_amcl=(2, 15.0))
comprueba(rc == 1 and R['estado'] == 'RUMBO_SALTO' and len(R['giros']) == 1 and abs(m.falta()[2]) <= 1.6 and m.n_nomotion == 2,
          'código %s · %s · giros %d · rumbo de verdad %.2f° · peticiones %d' % (rc, R['estado'], len(R['giros']), m.falta()[2], m.n_nomotion))
rc, R, m = corre('AMCL corrige 6° tras el avance: ese giro sí lo da', desde(0.20, 0.0, 3.0), salto_amcl=(2, 6.0))
comprueba(rc == 0 and len(R['giros']) == 2, 'código %s · %s · giros %d' % (rc, R['estado'], len(R['giros'])))
rc, R, m = corre('empuja contra algo que el láser no ve (faltan 0,09 m): un intento y no insiste', desde(0.09, 0.0, 0.0), zm_v=0.10)
comprueba(rc == 0 and R['axial'] == 'NO_AVANZA' and len(R['avances']) == 1, 'código %s · axial %s · avances %d' % (rc, R['axial'], len(R['avances'])))

# ---------------- con ruido, muchas semillas ----------------
for modo in ('axial', 'solo'):
    peor_ax = peor_ru = 0.0; n_ok = 0; N = 40; t_max = 0.0; nomo = []; ts = []; rot = {}
    for k in range(N):
        r = random.Random(100 + k)
        p = desde(r.uniform(0.09, 0.30), r.uniform(-0.09, 0.09), r.uniform(-6.0, 6.0))
        rc, R, m = corre('ruido (%s) · semilla %d' % (modo, k), p, cfg=A.Cfg(axial=(modo == 'axial'), sobre=math.radians(5.7)),
                         kw=r.uniform(0.20, 0.36), kv=r.uniform(0.85, 1.0), ruido=(0.008, 0.3), hz_scan=7.0, huecos=0.05, semilla=k,
                         sesgo=(r.uniform(-0.02, 0.02), r.uniform(-0.02, 0.02), r.uniform(-0.5, 0.5)))
        ax, la, ru = m.falta(); peor_ru = max(peor_ru, abs(ru)); t_max = max(t_max, R['t_s']); nomo.append(R['nomotion']); ts.append(R['t_s'])
        if modo == 'axial':
            fa = R['final']['axial_m']; peor_ax = max(peor_ax, abs(ax)); n_ok += 1 if rc == 0 else 0
            rot[R['axial']] = rot.get(R['axial'], 0) + 1
            comprueba((R['axial'] == 'OK' and abs(fa) <= 0.03) or (R['axial'] == 'PASADO' and fa < -0.03) or (R['axial'] in ('AGOTADO', 'NO_AVANZA') and fa > 0.03),
                      'el rótulo %s no casa con lo último que dijo AMCL (%.3f m)' % (R['axial'], fa))
            comprueba(len(R['avances']) <= 3 and ax > -0.06, 'avances %d · verdad %.3f m (se pasó)' % (len(R['avances']), ax))
        else:
            n_ok += 1 if rc == 0 else 0
    CASO = 'ruido (%s) · %d semillas' % (modo, N)
    comprueba(n_ok == N, 'acaban alineados %d de %d' % (n_ok, N))
    comprueba(modo == 'solo' or rot.get('OK', 0) >= N - 4, 'sólo %d de %d acaban con el eje dentro de 3 cm según AMCL: %s' % (rot.get('OK', 0), N, rot))
    comprueba(peor_ru <= 3.0 and (modo == 'solo' or peor_ax <= 0.08), 'peor caso: %.3f m y %.2f° (verdad, con sesgo y ruido de AMCL)' % (peor_ax, peor_ru))
    ts.sort()
    print('   con ruido, %s (%d semillas; k_w 0,20–0,36; avance 85–100 %%; AMCL con sesgo hasta 2 cm y 0,5° y ruido de 8 mm y 0,3°): '
          'acaban alineados %d%s · peor verdad %s%.2f° · tiempo mediano %.1f s, máximo %.1f s (reloj del mundo de pega) · actualizaciones de AMCL: %d–%d'
          % ('alinear y avanzar' if modo == 'axial' else 'sólo alinear', N, n_ok, (' · eje según AMCL: %s' % rot) if modo == 'axial' else '',
             ('%.3f m y ' % peor_ax) if modo == 'axial' else '', peor_ru, ts[len(ts) // 2], t_max, min(nomo), max(nomo)))

print('== ajuste_parada.py con el mundo de pega: %d de %d comprobaciones bien' % (OK, OK + MAL))
sys.exit(0 if MAL == 0 else 1)
