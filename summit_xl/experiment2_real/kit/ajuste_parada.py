#!/usr/bin/env python3
"""ajuste_parada.py · 24-dic-2026 · versión 2 · CANDIDATO («guion C») · SIN APROBAR NI DESPLEGAR · NUNCA HA CORRIDO EN EL ROBOT.

Para qué. Pedido de Adrián del 24-dic: «el robot debe llegar bien a los objetivos de pose». Contado ese día en lo grabado:
en los 5 bancos sin modelo del robot la parada queda 0,15–0,25 m corta a lo largo del eje (pose de AMCL), y la alineación
del guion (alinear(): pulsos de 0,3 s con varios segundos de lectura de `ros2` entre pulso y pulso) lleva 46–57 s y acaba
casi siempre por tiempo. Esto es UN programa que, con Nav2 ya terminado y la base parada en la parada:

  1. pide a AMCL UNA actualización sin movimiento (la misma que ya pide el corte) y toma esa pose FRESCA como ancla;
  2. gira al rumbo pedido en LAZO CERRADO sobre el rumbo de la odometría, a 20 Hz, con la ley y los topes de alinear()
     (1,2 · error, entre 0,05 y 0,20 rad/s; tolerancia 1,5°; 25 s); si en 1 s de mando el rumbo no cambia 0,3°, sube el
     mando 0,05 rad/s, sin pasar nunca de 0,20. NO ES LO MISMO que alinear(): allí son pulsos y aquí el mando es
     CONTINUO, así que lleva dos frenos propios. Si manda el tope 2 s seguidos sin que el rumbo cambie 0,3°, lo deja
     (NO_GIRA). Y lo MANDADO girar en total no pasa de (error inicial + 5°) / 0,20 (PRESUPUESTO): con una base que gira
     entre el 20 y el 36 % de lo mandado (lo medido con pulsos), el giro real no pasa de 1,8 veces (error + 5°) aunque
     el rumbo de la odometría se quede clavado con mensajes frescos;
  3. sólo con --axial: mide con esa pose cuánto falta A LO LARGO del eje hasta el punto pedido y avanza recto esa distancia
     a 0,06 m/s (la velocidad del cruce por láser que ya corrió en el robot), manteniendo el rumbo; para, pide a AMCL otra
     pose fresca, y si aún falta repite (3 avances como mucho; los repasos apuntan 1,5 cm más acá del punto). NUNCA
     retrocede. Cada avance pide lo que AMCL dice que falta en ese momento, y lo MANDADO avanzar EN TOTAL (velocidad por
     tiempo de mando) no pasa del corto inicial más 10 cm ni de 35 cm. No avanza si AMCL declara su nube más ancha de
     0,20 m, ni insiste si AMCL no ve avanzar al robot. Si tras los avances el rumbo pide un giro de más de 10°, no lo da
     (RUMBO_SALTO: AMCL ha cambiado de opinión junto a la puerta);
  4. deja la base PARADA (cinco órdenes de cero) pase lo que pase, y escribe un resumen.

Seguridad del avance. Geometría y regla de cruza_vano_v2.py (lo que ya corrió en el robot): el barrido se toma en el marco
de la base con el láser 19 mm por detrás del centro; hay obstáculo si el pasillo de delante del morro tiene 5 retornos o
más en DOS barridos seguidos. Dos diferencias, las dos hacia lo prudente: el pasillo es el ancho ENTERO de la huella más
2 cm por lado (cruza_vano lo estrecha 3 cm porque tiene que pasar la puerta; aquí no se pasa) y se mira hasta donde va a
llegar el morro más 10 cm, con el tope de 25 cm. No se manda avanzar con un barrido de más de 0,5 s ni con una odometría de
más de 0,3 s: se manda cero y se espera (un hueco del láser no aborta). Para del todo si el láser lleva 3 s mudo (el
criterio del guion), la odometría 1,5 s o si la odometría no avanza. Lo viejo de un dato se mide por cuándo LLEGÓ (reloj
monótono de este proceso), no por su sello: en este robot el reloj del sistema salta al ponerlo en hora. Un dato viejo que
llegue tarde con apariencia de nuevo NO se detecta.
Antes de dar un giro por bueno y antes de preguntar a AMCL espera a que la base PARE (el rumbo de la odometría deja de
cambiar). Si al acabar esa espera el rumbo SIGUE cambiando (más de 0,3° en medio segundo), algo más la está moviendo: no
da el giro por bueno ni pregunta a AMCL (NO_PARA). Si este programa muere sin poder mandar el cero, queda el corte del
propio controlador de la base, que según su configuración (ficha del RBSummitController: cmd_vel 1,0 s) deja de obedecer
una orden vieja; y el guion manda su cero al volver. Eso último no se ha comprobado en el robot.

Qué NO hace: no manda objetivos a Nav2, no cruza la puerta, no toca parámetros, no decide nada del episodio. No conoce la
guarda de incertidumbre ni la mira (el 0,20 m de arriba es otra cosa: sólo decide si ESTE programa se fía de la posición
de AMCL para avanzar). No comprueba QUIÉN escucha las órdenes: le basta con que haya alguien. OJO, efecto lateral que se
dice y no se ajusta: alinear() no pedía a AMCL ninguna actualización sin movimiento antes del corte; esto pide 1 (sólo
alinear) o 1 más por avance (lo normal, 2), y otra más si acaba sin alinear. Eso y el movimiento añadido pueden cambiar la
nube de AMCL que se lee en el corte, hacia cualquier lado.

Salidas: 0 rumbo dentro de la tolerancia, con la base parada
         1 acabó sin alinear (tiempo, base que no gira, presupuesto de giro, demasiado torcido, salto de rumbo, base que
           no para: también si ya giraba sola antes de empezar, y entonces no se manda nada ni se pregunta a AMCL)
         2 parada de seguridad (un sensor mudo, un error interno) después de haber mandado algo
         3 no pudo empezar (sin ROS, sin datos, nadie escucha las órdenes o AMCL no contesta): NO se mandó nada que mueva
           y el guion vuelve a su alinear() de siempre
         4 CORTADO: llegó una señal (SIGTERM, SIGINT) o murió el guion que lo lanzó, se hubiera movido ya o no. Con 4 el
           guion NO sigue: manda su cero y acaba la travesía.
Tras 1 o 2 deja, si se ve la base parada y AMCL contesta, una pose de AHORA para que el guion decida con ella.

  python3 ajuste_parada.py --x X --y Y --eje GRADOS [--axial] [--sobre 5.7] [--tol-rumbo 1.5] [--cmd TOPIC] [--odom TOPIC]
                           [--padre PID] [--salida FICHERO.json]
El resumen (--salida y la línea que imprime) lleva errores respecto al punto pedido, tiempos y recuentos: NINGUNA posición.
"""
import argparse, json, math, os, signal, sys, time

VERSION = 'ajuste_parada 2026-12-24 v2'
MEDIO_ANCHO, MEDIO_LARGO, LASER_X = 0.3065, 0.361, -0.01924      # huella de B1 y posición del láser: cruza_vano_v2.py
PASILLO_N, FRENTE = 5, 0.25                                      # ídem: retornos que hacen obstáculo y alcance máximo
PASILLO_Y = MEDIO_ANCHO + 0.02                                   # huella entera más los 2 cm de margen del mapa de costes
PASILLO_X0 = MEDIO_LARGO + 0.03                                  # como cruza_vano: a menos de 3 cm del morro no cuenta
ABANICO = math.atan2(PASILLO_Y, PASILLO_X0 - LASER_X) + 0.02     # rad · visto desde el láser, fuera de ±esto no hay pasillo
CORTE = [False]                                                  # la levanta una señal; desde ahí vivo() dice que no


def _senal(*_):
    CORTE[0] = True


def dif(a, b):
    """a − b, en [−π, π)."""
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def pasillo(ranges, angle_min, angle_increment, range_min):
    """Del barrido, la coordenada x (marco de la base, m) de los retornos que caen en el pasillo de delante del morro:
    |y| < PASILLO_Y y x entre PASILLO_X0 y el alcance máximo. NaN, inf y lo que no pasa de range_min no cuentan."""
    xs = []; n = len(ranges)
    if n == 0 or not angle_increment:
        return xs
    lim = math.hypot(MEDIO_LARGO + FRENTE - LASER_X, PASILLO_Y) + 0.01          # nada del pasillo queda más lejos del láser
    tramos = []                                       # índices de los haces a menos de ABANICO del frente, dé el barrido
    for k in (-1, 0, 1):                              # los ángulos de -π a π, de 0 a 2π o al revés
        lo = (2 * math.pi * k - ABANICO - angle_min) / angle_increment
        hi = (2 * math.pi * k + ABANICO - angle_min) / angle_increment
        if lo > hi:
            lo, hi = hi, lo
        lo = max(0, int(math.ceil(lo))); hi = min(n - 1, int(math.floor(hi)))
        if lo <= hi:
            tramos.append((lo, hi))
    visto = -1
    for lo, hi in sorted(tramos):
        for i in range(max(lo, visto + 1), hi + 1):
            r = ranges[i]
            if range_min < r < lim:                   # NaN e inf no pasan la comparación
                th = angle_min + i * angle_increment
                y = r * math.sin(th)
                if -PASILLO_Y < y < PASILLO_Y:
                    x = r * math.cos(th) + LASER_X
                    if PASILLO_X0 < x < MEDIO_LARGO + FRENTE:
                        xs.append(x)
        visto = max(visto, hi)
    return xs


def n_frente(xs, alcance):
    """Cuántos retornos del pasillo quedan a menos de `alcance` m por delante del morro."""
    lim = MEDIO_LARGO + alcance
    return sum(1 for x in xs if x < lim)


class Cfg:
    def __init__(self, **k):
        self.tol_rumbo = math.radians(1.5)      # la que el guion pide hoy a alinear()
        self.w_min, self.w_max, self.k_w = 0.05, 0.20, 1.2       # los de alinear()
        self.sobre = None                       # rad · por encima de este error, giro a w_max (guion B: 5,7° con cruce por Nav2)
        self.t_giro = 25.0                      # s · tope de UN giro: el de alinear()
        self.t_atasco, self.giro_minimo, self.sube = 1.0, math.radians(0.3), 0.05
        self.t_no_gira = 2.0                    # s seguidos mandando el tope sin que el rumbo cambie giro_minimo → NO_GIRA
        self.margen_giro, self.fraccion_min = math.radians(5.0), 0.20        # presupuesto de giro MANDADO: (|error| + margen) / fracción
        self.asienta = 0.4                      # s con cero mandado, como poco, antes de dar por terminado un giro
        self.asienta_avance = 0.8               # ídem tras un avance: la odometría no ve frenar la traslación, sólo cabe esperar
        self.quieto_rumbo = math.radians(0.03)  # «parada» = el rumbo de la odometría cambia menos que esto en 0,1 s, dos veces
        self.t_quieto = 1.5                     # s · si en este tiempo no se la ve parada así, se mira en grueso (quieto())
        self.error_max = math.radians(45.0)     # más torcido que esto no se gira aquí: no es una alineación
        self.salto_max = math.radians(10.0)     # tras avanzar, un rumbo que pida más giro que esto no se corrige aquí
        self.axial = False
        self.v = 0.06                           # m/s · la del cruce por láser
        self.tol_axial = 0.03                   # m
        self.axial_max = 0.35                   # m · si falta más, no se avanza; y lo mandado en total tampoco pasa de esto
        self.margen_total = 0.10                # m · lo mandado avanzar en total no pasa del corto inicial más esto
        self.nube_max = 0.20                    # m · con la nube de AMCL (raíz de var x + var y) más ancha, no se avanza
        self.avances = 3
        self.progreso_min = 0.25                # si AMCL ve menos de esta fracción de lo mandado, no se insiste...
        self.d_progreso = 0.05                  # ...mirado en avances de 5 cm o más: en uno más corto manda el ruido de AMCL
        self.k_th, self.w_avance = 1.5, 0.10    # mantener el rumbo al avanzar: los «giros suaves» de cruza_vano
        self.margen_frente = 0.10               # m de pasillo libre más allá de donde llegará el morro
        self.odom_pausa, self.odom_mudo = 0.3, 1.5
        self.laser_pausa, self.laser_mudo = 0.5, 3.0             # 3,0 s es el scan_ok del guion
        self.t_amcl, self.tope = 2.5, 60.0
        for a, b in k.items():
            if not hasattr(self, a):
                raise AttributeError(a)
            setattr(self, a, b)


class Paro(Exception):
    """Parada de seguridad: la base se para y el programa acaba con 2 (con 3 si aún no se había mandado nada)."""


class Tope(Exception):
    """Se acabó el tiempo total: la base se para y el programa acaba con 1 (con 3 si aún no se había mandado nada)."""


class Corte(Exception):
    """Llegó una señal o murió el guion que lo lanzó: la base se para y el programa acaba con 4, se hubiera movido o no."""


def para(m):
    for _ in range(5):
        m.publica(0.0, 0.0); m.espera(0.05)


def quieto(m, cfg, R, t0, minimo=None):
    """Manda cero y espera a que la base PARE: el rumbo de la odometría deja de cambiar (dos lecturas nuevas seguidas, a
    0,1 s, con menos de cfg.quieto_rumbo de diferencia), `minimo` s como poco (cfg.asienta si no se dice) y cfg.t_quieto
    como mucho. De la traslación no se puede saber por la odometría (integra lo ordenado): para eso queda el tiempo mínimo.
    Si no se la vio parada así (un rumbo que tiembla no deja), se apunta y se mira en grueso, que aguanta el ruido:
    ¿ha cambiado el rumbo más de cfg.giro_minimo en el último medio segundo? Devuelve False SÓLO entonces: la base
    sigue girando después de mandarle cero, así que algo más la mueve."""
    minimo = cfg.asienta if minimo is None else minimo
    para(m)
    t1 = m.t(); o = m.odom(); ant, t_ant = o['yaw'], o['t']; bien = 0; hist = [(t1, ant)]
    while m.t() - t1 < max(cfg.t_quieto, minimo):
        m.espera(0.1); vigila(m, cfg, t0)
        o = m.odom()
        if o['t'] == t_ant:
            continue                             # sin lectura nueva no se puede decir que esté quieta
        bien = bien + 1 if abs(dif(o['yaw'], ant)) < cfg.quieto_rumbo else 0
        ant, t_ant = o['yaw'], o['t']; hist.append((m.t(), ant))
        if bien >= 2 and m.t() - t1 >= minimo - 0.25:           # los 0,25 s de para() ya han pasado
            return True
    R['sin_ver_parada'] += 1
    ahora = m.t(); viejas = [y for (t, y) in hist if ahora - t >= 0.5]
    if viejas and abs(dif(ant, viejas[-1])) >= cfg.giro_minimo:
        R['sin_parar'] += 1
        return False
    return True


def reposo(m, cfg):
    """Tras un corte en marcha (un sensor mudo, el tope, un error) vigila() ya no sirve: lo que cortó sigue ahí. Manda cero,
    espera cfg.asienta_avance y dice si se puede preguntar a AMCL: True si en el último medio segundo hubo dos lecturas
    nuevas de la odometría y el rumbo cambió menos de cfg.giro_minimo. Sin odometría nueva no se sabe: False."""
    para(m)
    t1 = m.t(); hist = []; t_ant = None
    while m.t() - t1 < cfg.asienta_avance:
        m.espera(0.1)
        if not m.vivo():
            raise Corte()
        o = m.odom()
        if o is not None and o['t'] != t_ant:
            t_ant = o['t']; hist.append((m.t(), o['yaw']))
    ahora = m.t(); ult = [y for (t, y) in hist if ahora - t <= 0.5]
    return len(ult) >= 2 and abs(dif(ult[-1], ult[0])) < cfg.giro_minimo


def vigila(m, cfg, t0, moviendo=True):
    """Lo que lo para TODO: murió el guion que lo lanzó o llegó una señal, un sensor mudo de verdad, o el tope total."""
    if not m.vivo():
        raise Corte()
    ahora = m.t()
    if moviendo:
        o = m.odom()
        if o is None or ahora - o['t'] > cfg.odom_mudo:
            raise Paro('ODOM_MUDO')
        if ahora - m.t_barrido() > cfg.laser_mudo:
            raise Paro('LASER_MUDO')
    if ahora - t0 > cfg.tope:
        raise Tope()


def a_ciegas(m, cfg, con_laser):
    """True si el último dato es demasiado viejo para seguir mandando: se manda cero y se espera, no se aborta."""
    ahora = m.t(); o = m.odom()
    return o is None or ahora - o['t'] > cfg.odom_pausa or (con_laser and ahora - m.t_barrido() > cfg.laser_pausa)


def amcl_fresca(m, cfg, R, t0, intentos=2):
    """Con la base PARADA: pide a AMCL una actualización sin movimiento y espera una pose NUEVA. None si no llega.
    Nueva = recibida después de pedirla Y sellada con un barrido de ese momento: la última pose de AMCL está
    retenida y puede llegar tarde, al descubrirse el tema; ésa no vale. Devuelve la pose con el rumbo de la odometría
    de ese instante ('oyaw'), que es el par con el que después se sabe el rumbo sin volver a preguntar."""
    tq = m.t()
    for _ in range(intentos):
        vigila(m, cfg, t0, moviendo=False)       # una señal durante la petición anterior: no se pide otra
        a0 = m.amcl(); n0 = a0['n'] if a0 else 0
        s0 = m.sello_barrido()
        R['nomotion_pedidas'] += 1
        if not m.nomotion():
            continue
        t1 = m.t()
        while m.t() - t1 < cfg.t_amcl:
            m.espera(0.05); vigila(m, cfg, t0, moviendo=False)
            a = m.amcl(); o = m.odom()
            if a and o and a['n'] > n0 and (not s0 or not a.get('sello') or a['sello'] >= s0 - 0.5):
                R['nomotion'] += 1; R['t_amcl_s'] = round(R['t_amcl_s'] + m.t() - tq, 2)
                a = dict(a); a['oyaw'] = o['yaw']
                return a
    R['t_amcl_s'] = round(R['t_amcl_s'] + m.t() - tq, 2)
    return None


def errores(a, gx, gy, geje):
    """(axial, lateral, rumbo) del punto pedido respecto a la pose: axial > 0 = el robot se quedó CORTO."""
    c, s = math.cos(geje), math.sin(geje)
    dx, dy = gx - a['x'], gy - a['y']
    return dx * c + dy * s, -dx * s + dy * c, dif(geje, a['yaw'])


def falta_rumbo(m, geje, a):
    """Error de rumbo AHORA: el de la última pose fresca más lo girado desde entonces según la odometría."""
    return dif(geje, a['yaw'] + dif(m.odom()['yaw'], a['oyaw']))


def nube(a):
    """Lo ancha que AMCL declara su nube (m): raíz de var x + var y. None si no la trae o no es un número."""
    sx, sy = a.get('sx'), a.get('sy')
    if sx is None or sy is None:
        return None
    n = math.hypot(sx, sy)
    return n if n == n else None


def gira(m, cfg, geje, a, R, t0):
    """Lazo cerrado sobre el rumbo de la odometría, anclado a la pose fresca `a`.
    Devuelve (estado, error en rad): 'OK' | 'TIEMPO' | 'MUY_TORCIDO' | 'NO_GIRA' | 'PRESUPUESTO' | 'NO_PARA'."""
    e = falta_rumbo(m, geje, a)
    g = {'de_deg': round(math.degrees(e), 2), 'a_deg': round(math.degrees(e), 2), 't_s': 0.0, 'w_max': 0.0, 'subidas': 0,
         'pausas': 0, 'repasos': 0, 'mandado_deg': 0.0, 'estado': None}
    R['giros'].append(g)
    if abs(e) > cfg.error_max:
        g['estado'] = 'MUY_TORCIDO'; return g['estado'], e
    if abs(e) <= cfg.tol_rumbo:
        g['estado'] = 'OK'; return g['estado'], e        # ya está: no se manda nada
    ti = m.t(); suelo = cfg.w_min; w = 0.0; t_v = ti; yaw_v = m.odom()['yaw']; en_pausa = False
    mandado = 0.0; presupuesto = (abs(e) + cfg.margen_giro) / cfg.fraccion_min; t_tope = 0.0

    def acaba(estado):                           # se deja sin alinear: cero, y si aun así sigue girando, eso es lo que se dice
        return estado if quieto(m, cfg, R, t0) else 'NO_PARA'

    while True:
        vigila(m, cfg, t0)
        ahora = m.t()
        if ahora - ti > cfg.t_giro:
            g['estado'] = acaba('TIEMPO'); e = falta_rumbo(m, geje, a); break
        if a_ciegas(m, cfg, False):                  # odometría con retraso: cero y a esperar (vigila corta si es de verdad)
            if not en_pausa:
                g['pausas'] += 1; en_pausa = True
            m.publica(0.0, 0.0); m.espera(0.05); t_v = m.t(); yaw_v = m.odom()['yaw']; continue
        en_pausa = False
        o = m.odom(); e = falta_rumbo(m, geje, a)
        if abs(e) <= cfg.tol_rumbo:
            parada = quieto(m, cfg, R, t0)       # parada de verdad antes de darlo por bueno: la base tiene inercia
            e = falta_rumbo(m, geje, a)
            if parada and abs(e) <= cfg.tol_rumbo:
                g['estado'] = 'OK'; break
            g['repasos'] += 1; t_v = m.t(); yaw_v = m.odom()['yaw']; continue
        if mandado >= presupuesto:               # freno 2: lo mandado girar en total
            g['estado'] = acaba('PRESUPUESTO'); e = falta_rumbo(m, geje, a); break
        if ahora - t_v >= cfg.t_atasco:          # ¿se mueve? si en la ventana el rumbo no cambió, sube el mando (hasta w_max)
            if abs(dif(o['yaw'], yaw_v)) < cfg.giro_minimo:
                t_tope = t_tope + (ahora - t_v) if w >= cfg.w_max - 1e-9 else 0.0
                if t_tope >= cfg.t_no_gira - 1e-6:       # freno 1: al tope y el rumbo sin cambiar
                    g['estado'] = acaba('NO_GIRA'); e = falta_rumbo(m, geje, a); break
                if suelo < cfg.w_max - 1e-9:
                    suelo = min(cfg.w_max, max(suelo, w) + cfg.sube); g['subidas'] += 1
            else:
                t_tope = 0.0
            t_v = ahora; yaw_v = o['yaw']
        w = min(cfg.w_max, max(suelo, abs(e) * cfg.k_w))
        if cfg.sobre is not None and abs(e) > cfg.sobre:
            w = cfg.w_max
        g['w_max'] = max(g['w_max'], w)
        t1 = m.t(); m.publica(0.0, math.copysign(w, e)); m.espera(0.05); mandado += w * (m.t() - t1)
    g['a_deg'] = round(math.degrees(e), 2); g['t_s'] = round(m.t() - ti, 2); g['mandado_deg'] = round(math.degrees(mandado), 1)
    return g['estado'], e


def avanza(m, cfg, d, geje, a, R, t0, limite):
    """Recto d metros por la odometría, a cfg.v, llevando el rumbo al pedido y sin MANDAR más de `limite` metros (velocidad
    por tiempo de mando). Devuelve (estado, metros mandados): 'LLEGO' | 'OBSTACULO' | 'NO_AVANZA' | 'TIEMPO' | 'NO_PARA'."""
    o0 = m.odom(); ti = m.t()
    av = {'pedido_m': round(d, 3), 'odom_m': 0.0, 'mandado_m': 0.0, 't_s': 0.0, 'pausas': 0, 'estado': None}
    R['avances'].append(av)
    # antes de moverse: dos barridos NUEVOS; si los dos traen el pasillo ocupado, no se avanza
    ns = m.barridos(); vistos = 0; ocupados = 0; previo = False; estado = None
    while vistos < 2:
        m.espera(0.05); vigila(m, cfg, t0)
        if m.barridos() != ns:
            ns = m.barridos(); vistos += 1
            oc = m.frente(min(FRENTE, d + cfg.margen_frente)) >= PASILLO_N
            ocupados += 1 if oc else 0; previo = oc
    if ocupados >= 2:
        estado = 'OBSTACULO'
    t_mando = 0.0; en_pausa = False
    while estado is None:
        vigila(m, cfg, t0)
        o = m.odom(); dist = math.hypot(o['x'] - o0['x'], o['y'] - o0['y'])
        if dist >= d - cfg.v * 0.05:
            estado = 'LLEGO'; break
        if t_mando > 1.25 * d / cfg.v + 0.5:          # tope en tiempo de MANDO: ni con la odometría parada se pasa de 1,25·d
            estado = 'TIEMPO'; break
        if cfg.v * t_mando >= limite:                 # y el tope de lo mandado EN TOTAL, que lleva corre()
            estado = 'TIEMPO'; break
        if t_mando >= 1.0 and dist < 0.2 * cfg.v * t_mando:
            estado = 'NO_AVANZA'; break               # se manda avanzar y la odometría no se entera: no se sigue
        if m.barridos() != ns:
            ns = m.barridos()
            oc = m.frente(min(FRENTE, (d - dist) + cfg.margen_frente)) >= PASILLO_N
            if oc and previo:
                estado = 'OBSTACULO'; break
            previo = oc
        if a_ciegas(m, cfg, True):                    # hueco del láser o de la odometría: cero y a esperar
            if not en_pausa:
                av['pausas'] += 1; en_pausa = True
            m.publica(0.0, 0.0); m.espera(0.05); continue
        en_pausa = False
        w = max(-cfg.w_avance, min(cfg.w_avance, cfg.k_th * falta_rumbo(m, geje, a)))
        t1 = m.t(); m.publica(cfg.v, w); m.espera(0.05); t_mando += m.t() - t1
    if not quieto(m, cfg, R, t0, cfg.asienta_avance):    # AMCL se pregunta con la base ya parada; si no para, no se pregunta
        estado = 'NO_PARA'
    av['estado'] = estado
    o = m.odom()
    av['odom_m'] = round(math.hypot(o['x'] - o0['x'], o['y'] - o0['y']), 3); av['t_s'] = round(m.t() - ti, 2)
    av['mandado_m'] = round(cfg.v * t_mando, 3)
    return estado, cfg.v * t_mando


def corre(m, cfg, gx, gy, geje):
    """Devuelve (código, resumen). La base queda parada siempre."""
    t0 = m.t()
    R = {'version': VERSION, 'estado': None, 'axial': None if cfg.axial else 'NO_PEDIDO', 'giros': [], 'avances': [],
         'nomotion': 0, 'nomotion_pedidas': 0, 'sin_ver_parada': 0, 'sin_parar': 0, 't_inicio_s': None, 't_amcl_s': 0.0,
         'inicial': None, 'final': None, 'nube_final_m': None, 't_s': None}
    E = {'movio': False, 'pide': False, 'brusco': False}     # ¿se mandó algo que mueva? · ¿pose de AHORA al salir?

    def apunta(clave, a):
        ax, lat, rum = errores(a, gx, gy, geje)
        R[clave] = {'axial_m': round(ax, 3), 'lateral_m': round(lat, 3), 'rumbo_deg': round(math.degrees(rum), 2)}
        n = nube(a)
        if n is not None:
            R['nube_final_m'] = round(n, 4)

    def rumbo_final(e):
        R['final']['rumbo_deg'] = round(math.degrees(e), 2)

    def cuerpo():
        para(m)
        t1 = m.t()
        while (m.odom() is None or m.t_barrido() == 0.0 or m.oyentes() < 1) and m.t() - t1 < 8.0:
            m.espera(0.1)
            if not m.vivo():
                raise Corte()
        if m.odom() is None or m.t_barrido() == 0.0:
            R['estado'] = 'SIN_DATOS'; return 3
        if m.oyentes() < 1:
            R['estado'] = 'SIN_BASE'; return 3           # nadie escucha las órdenes: mandar no serviría de nada
        t1 = m.t()
        while m.amcl() is None and m.t() - t1 < 2.0:     # la pose retenida de AMCL: mejor tenerla antes de pedir la nueva
            m.espera(0.1)
        R['t_inicio_s'] = round(m.t() - t0, 2)
        if not quieto(m, cfg, R, t0):                    # la base gira sin que aquí se haya mandado nada: algo más la mueve.
            R['estado'] = 'NO_PARA'; return 1            # Ni se pregunta a AMCL ni se manda nada: decide el guion
        a = amcl_fresca(m, cfg, R, t0)
        if a is None:
            R['estado'] = 'SIN_AMCL'; return 3
        apunta('inicial', a); apunta('final', a)
        E['movio'] = True                                # desde aquí puede haberse mandado algo que mueva
        est, e = gira(m, cfg, geje, a, R, t0); rumbo_final(e)
        if cfg.axial and est == 'OK':
            eax = errores(a, gx, gy, geje)[0]            # la del ancla; lo que el giro mueva el centro lo corrige el repaso
            motivo = None; n_av = 0
            resto = min(cfg.axial_max, eax + cfg.margen_total)          # lo que queda por MANDAR avanzar, en total
            while True:
                n = nube(a)
                if eax < -cfg.tol_axial:
                    motivo = 'PASADO'                    # nunca se retrocede
                elif eax <= cfg.tol_axial:
                    motivo = 'OK'
                elif eax > cfg.axial_max:
                    motivo = 'LEJOS'
                elif n_av >= cfg.avances:
                    motivo = 'AGOTADO'
                elif n is None or n > cfg.nube_max:
                    motivo = 'AMCL_INCIERTO'             # AMCL no sabe dónde está con esa anchura: no se avanza por su posición
                if motivo is not None:
                    break
                d = eax if n_av == 0 else eax - cfg.tol_axial / 2      # un repaso apunta más acá: lo pasado no se deshace
                d = min(d, resto)
                if d < cfg.tol_axial / 2:
                    motivo = 'TOPE_TOTAL'; break         # ya se mandó avanzar todo lo que cabía: algo no cuadra
                s, hecho = avanza(m, cfg, d, geje, a, R, t0, resto); n_av += 1; resto -= hecho
                if s == 'NO_PARA':
                    motivo = s; break                    # la base sigue girando: ni se pregunta a AMCL ni se sigue
                b = amcl_fresca(m, cfg, R, t0)           # robot parado: dónde ha quedado de verdad
                if b is None:
                    motivo = s if s not in ('LLEGO', 'TIEMPO') else 'SIN_AMCL'; break
                a = b; apunta('final', a)
                nuevo = errores(a, gx, gy, geje)[0]
                if s not in ('LLEGO', 'TIEMPO'):         # TIEMPO: se cortó por tiempo de mando; AMCL dice si hay que seguir
                    motivo = s; break
                if d >= cfg.d_progreso and eax - nuevo < cfg.progreso_min * d:
                    motivo = 'NO_AVANZA'; break          # la odometría dice que avanzó y AMCL que no: no se insiste
                eax = nuevo
            R['axial'] = motivo
            if motivo == 'NO_PARA':
                est = 'NO_PARA'
            else:
                e = falta_rumbo(m, geje, a); rumbo_final(e)
                if abs(e) > cfg.salto_max:               # AMCL ha cambiado de opinión sobre el rumbo: no se gira junto a la puerta
                    est = 'RUMBO_SALTO'
                elif abs(e) > cfg.tol_rumbo:             # el rumbo, lo último, con la última pose fresca
                    est, e = gira(m, cfg, geje, a, R, t0); rumbo_final(e)
        E['pide'] = est in ('TIEMPO', 'NO_GIRA', 'PRESUPUESTO')      # sin alinear: que el guion decida con una pose de AHORA
        R['estado'] = est
        return 0 if est == 'OK' else 1

    try:
        try:
            cod = cuerpo()
        except Corte:
            raise
        except Paro as p:
            R['estado'] = str(p); cod = 2 if E['movio'] else 3; E['pide'] = E['brusco'] = E['movio']
        except Tope:
            R['estado'] = 'TOPE'; cod = 1 if E['movio'] else 3; E['pide'] = E['brusco'] = E['movio']
        except Exception as ex:                  # nunca una excepción hacia fuera
            R['estado'] = 'ERROR %s: %s' % (type(ex).__name__, ex); cod = 2 if E['movio'] else 3; E['pide'] = E['brusco'] = E['movio']
        if E['pide']:
            try:
                para(m)
                if not E['brusco'] or reposo(m, cfg):    # se cortó en marcha: sólo se pregunta si se la ve parada
                    b = amcl_fresca(m, cfg, R, m.t(), 1) # con su propio plazo: el total ya puede estar gastado
                    if b is not None:
                        apunta('final', b)
            except Corte:
                raise
            except Exception:
                pass
        return cod, R
    except Corte:
        R['estado'] = 'PADRE_O_SEÑAL'; return 4, R
    finally:
        try:
            para(m)
        except Exception:
            pass
        R['t_s'] = round(m.t() - t0, 2)


def linea(rc, R):
    f = R.get('final') or {}; i = R.get('inicial') or {}
    pausas = sum(x.get('pausas', 0) for x in R.get('giros', []) + R.get('avances', []))
    extra = ''
    if R.get('sin_ver_parada'):
        extra += ' · sin ver la parada %d' % R['sin_ver_parada']
    if R.get('sin_parar'):
        extra += ' · SIN PARAR %d' % R['sin_parar']
    return ('ajuste: %s (código %d) · rumbo %s° → %s° · axial %s m → %s m (%s) · lateral %s m · giros %d · avances %d · '
            'pausas %d · actualizaciones de AMCL %d (%s s) · nube %s m · %s s%s'
            % (R.get('estado'), rc, i.get('rumbo_deg', '?'), f.get('rumbo_deg', '?'), i.get('axial_m', '?'), f.get('axial_m', '?'),
               R.get('axial'), f.get('lateral_m', '?'), len(R.get('giros', [])), len(R.get('avances', [])), pausas,
               R.get('nomotion', 0), R.get('t_amcl_s', '?'), R.get('nube_final_m', '?'), R.get('t_s', '?'), extra))


class MundoROS:
    """El mundo de verdad (robot o banco 2D): rclpy. Suscripciones y publicador como los de cruza_vano_v2.py y el ayudante."""

    def __init__(self, a):
        os.environ.setdefault('OPENBLAS_NUM_THREADS', '1'); os.environ.setdefault('OMP_NUM_THREADS', '1')
        import rclpy
        import rclpy.executors
        from rclpy.node import Node
        from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy, HistoryPolicy
        from geometry_msgs.msg import PoseWithCovarianceStamped, Twist
        from nav_msgs.msg import Odometry
        from sensor_msgs.msg import LaserScan
        from std_srvs.srv import Empty
        self.rclpy = rclpy; self.Twist = Twist; self.Empty = Empty
        # Sin los manejadores de señal de rclpy: con ellos, un SIGTERM o un Ctrl-C cierra el contexto ANTES de poder publicar
        # el cero. Aquí la señal sólo levanta una bandera, el lazo para la base y después se cierra.
        try:
            from rclpy.signals import SignalHandlerOptions
            rclpy.init(signal_handler_options=SignalHandlerOptions.NO)
        except (ImportError, TypeError):
            rclpy.init()
        self.n = Node('ajuste_parada')
        self.ex = rclpy.executors.SingleThreadedExecutor(); self.ex.add_node(self.n)
        self._odom = None; self._amcl = None; self._xs = []; self._tb = 0.0; self._nb = 0; self._sb = 0.0; self._rec = 0
        self.padre = a.padre; self._tp = 0.0; self._vivo = True
        retenida = QoSProfile(depth=10, history=HistoryPolicy.KEEP_LAST, reliability=ReliabilityPolicy.RELIABLE,
                              durability=DurabilityPolicy.TRANSIENT_LOCAL)
        be = QoSProfile(depth=5, reliability=ReliabilityPolicy.BEST_EFFORT)
        self.n.create_subscription(PoseWithCovarianceStamped, a.amcl, self._cb_amcl, retenida)
        self.n.create_subscription(Odometry, a.odom, self._cb_odom, 20)
        self.n.create_subscription(LaserScan, a.scan, self._cb_scan, be)
        self.pub = self.n.create_publisher(Twist, a.cmd, 10)
        self.cli = self.n.create_client(Empty, a.nomotion)

    @staticmethod
    def _sello(h):
        return h.stamp.sec + h.stamp.nanosec * 1e-9

    def _cb_amcl(self, m):
        self._rec += 1
        p = m.pose.pose.position; q = m.pose.pose.orientation; c = list(m.pose.covariance)
        r = lambda v: math.sqrt(v) if v >= 0 else float('nan')
        self._amcl = {'x': p.x, 'y': p.y, 'yaw': 2 * math.atan2(q.z, q.w), 't': time.monotonic(), 'sello': self._sello(m.header),
                      'n': (self._amcl['n'] if self._amcl else 0) + 1,
                      'sx': r(c[0]) if len(c) == 36 else None, 'sy': r(c[7]) if len(c) == 36 else None}

    def _cb_odom(self, m):
        self._rec += 1
        q = m.pose.pose.orientation
        self._odom = {'x': m.pose.pose.position.x, 'y': m.pose.pose.position.y, 'yaw': 2 * math.atan2(q.z, q.w), 't': time.monotonic()}

    def _cb_scan(self, m):
        self._rec += 1
        self._xs = pasillo(m.ranges, m.angle_min, m.angle_increment, m.range_min)
        self._tb = time.monotonic(); self._nb += 1; self._sb = self._sello(m.header)

    def t(self):
        return time.monotonic()                  # reloj monótono: un cambio de hora del sistema no lo mueve

    def espera(self, dt):
        fin = time.monotonic() + dt
        while True:
            falta = fin - time.monotonic()
            if falta <= 0:
                break
            self.ex.spin_once(timeout_sec=min(0.02, falta))
        for _ in range(60):              # y lo que quede en cola: tras un parón de este proceso, que un dato no parezca viejo
            n0 = self._rec
            self.ex.spin_once(timeout_sec=0.0)
            if self._rec == n0:
                break

    def odom(self):
        return self._odom

    def amcl(self):
        return self._amcl

    def frente(self, alcance):
        return n_frente(self._xs, alcance)

    def barridos(self):
        return self._nb

    def t_barrido(self):
        return self._tb

    def sello_barrido(self):
        return self._sb

    def oyentes(self):
        return self.pub.get_subscription_count()

    def publica(self, v, w):
        m = self.Twist(); m.linear.x = float(v); m.angular.z = float(w); self.pub.publish(m)

    def nomotion(self):
        """Pide la actualización sin movimiento SIN bloquear: mientras espera sigue girando el ejecutor (los datos no se
        hacen viejos) y mira si hay que cortar. False si el servicio no aparece en 2 s, no contesta en 3 s o hay corte."""
        t0 = time.monotonic()
        while not self.cli.service_is_ready():
            if time.monotonic() - t0 >= 2.0 or not self.vivo():
                return False
            self.espera(0.05)
        f = self.cli.call_async(self.Empty.Request()); t0 = time.monotonic()
        while not f.done():
            if time.monotonic() - t0 >= 3.0 or not self.vivo():
                return False
            self.ex.spin_once(timeout_sec=0.02)
        return True

    def vivo(self):
        if CORTE[0] or not self.rclpy.ok():
            return False
        ahora = time.monotonic()
        if self.padre and ahora - self._tp >= 0.5:
            self._tp = ahora
            try:
                os.kill(self.padre, 0)
            except ProcessLookupError:
                self._vivo = False
            except PermissionError:
                pass
        return self._vivo

    def cierra(self):
        try:
            self.ex.remove_node(self.n); self.n.destroy_node(); self.rclpy.shutdown()
        except Exception:
            pass


def main():
    for s in (signal.SIGTERM, signal.SIGINT):   # lo primero: desde aquí una señal sólo levanta la bandera
        signal.signal(s, _senal)
    ap = argparse.ArgumentParser()
    ap.add_argument('--x', type=float, required=True); ap.add_argument('--y', type=float, required=True)
    ap.add_argument('--eje', type=float, required=True, help='rumbo pedido, grados (mapa)')
    ap.add_argument('--axial', action='store_true'); ap.add_argument('--tol-rumbo', type=float, default=1.5)
    ap.add_argument('--sobre', type=float, default=None, help='grados: por encima de este error, giro al tope (guion B: 5.7)')
    ap.add_argument('--cmd', default='/robot/move_base/cmd_vel'); ap.add_argument('--odom', default='/robot/robotnik_base_control/odom')
    ap.add_argument('--scan', default='/robot/top_laser/scan'); ap.add_argument('--amcl', default='/robot/amcl_pose')
    ap.add_argument('--nomotion', default='/robot/request_nomotion_update')
    ap.add_argument('--padre', type=int, default=0); ap.add_argument('--salida', default=None)
    a = ap.parse_args()
    cfg = Cfg(axial=a.axial, tol_rumbo=math.radians(a.tol_rumbo), sobre=None if a.sobre is None else math.radians(a.sobre))
    R = {'version': VERSION, 'estado': 'SIN_ROS', 'axial': None, 'giros': [], 'avances': [], 'nomotion': 0}; rc = 3; m = None
    t_arranque = time.monotonic()
    try:
        m = MundoROS(a)
        for s in (signal.SIGTERM, signal.SIGINT):        # otra vez: un rclpy antiguo pone los suyos al arrancar
            signal.signal(s, _senal)
        rc, R = corre(m, cfg, a.x, a.y, math.radians(a.eje))
    except KeyboardInterrupt:                   # un rclpy antiguo que convierta la señal en esto
        CORTE[0] = True
    except Exception as e:                      # sólo puede venir de montar ROS (corre() no deja salir ninguna): nada se movió
        R['estado'] = 'ERROR %s: %s' % (type(e).__name__, e); rc = 3
    if CORTE[0] and rc != 4:                    # llegó una señal en cualquier momento, también al arrancar o al acabar: 4
        R['estado'] = 'PADRE_O_SEÑAL'; rc = 4
    if m is not None:
        try:
            para(m)
        except Exception:
            pass
    R['codigo'] = rc; R['t_proceso_s'] = round(time.monotonic() - t_arranque, 2)      # con el arranque de ROS
    if a.salida:                                # el resumen se escribe ANTES de cerrar ROS: si el cierre se cuelga, ya está
        try:
            tmp = a.salida + '.tmp'
            with open(tmp, 'w') as fh:
                json.dump(R, fh)
            os.replace(tmp, a.salida)
        except OSError:
            pass
    try:                                        # la línea para el registro del guion; si la salida está cerrada, el código manda
        print(linea(rc, R)); sys.stdout.flush()
    except Exception:
        pass
    if m is not None:
        try:                                    # si cerrar ROS se cuelga, a los 5 s se sale igual, con el mismo código
            signal.signal(signal.SIGALRM, lambda *_: os._exit(rc)); signal.alarm(5)
        except Exception:
            pass
        m.cierra()
    sys.exit(rc)


if __name__ == '__main__':
    main()
