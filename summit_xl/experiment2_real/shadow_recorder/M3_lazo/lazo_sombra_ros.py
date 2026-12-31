#!/usr/bin/env python3
"""M3 · ejecutor del lazo de C2/C3 EN SOMBRA, para el host del Summit XL real (4-nov-2026). DESCRIPTIVO · SOMBRA.

Encargo: F34_summit_real_C3/ENCARGO_sombra.md (por qué: HOJA_preparacion_C3_summit_real.md §2-§3). Es lazo_llm_ros.py
(el ejecutor del lote en vivo del 2-nov), sin editarlo, ejecutado como él ejecuta el corredor anclado: ERX.main con
globales propias, sin copiar el bucle. El detector ve el corte real, el registrador v3 congela la evidencia, el DKP
proyecta, C2/C3 deciden por decisor_llm, el validador v3 y la regla de meta-rol C2C3 dicen si es ejecutable, y la
decisión SE REGISTRA Y NO SE EJECUTA. El ejecutor en sombra no publica nunca una orden de movimiento ni manda ni cancela
objetivos de Nav2. La travesía la lleva otro (en el robot, summit_ab_robusto.sh; en el humo, un guion del banco).

Sustituciones (todas en este fichero; ningún fichero anclado se toca):
  1. Realizadores → registro de la llamada. realiza() no crea contexto, cliente de acción ni publicador: apunta en
     actuaciones.jsonl la llamada que habría hecho (habilidad, parámetros, clase de realizador, instante) y devuelve
     {'estado': 'SOMBRA_NO_EJECUTADO'}. Lo que el núcleo (lazo.EjecutorLazo.paso) hace con ese desenlace: protective_stop
     → PARADA_PROTECTORA (su vía terminal propia); sin vincular, no actúa o fatal → igual que en el lazo; cualquier otra
     habilidad cae en `else: self.continuacion(...)` (lazo.py, final de paso()), que abriría OTRA frontera. El núcleo no
     tiene vía terminal limpia «tras ejecutar sin realizador»: EjecutorSombra.continuacion cierra el episodio con la
     causa nueva SOMBRA_DECISION_REGISTRADA (código 0), admitida sólo por EjecutorSombra.aborta. Un corte y una
     decisión por episodio: en el robot el lazo no para al robot, así que una segunda frontera no sería la del banco.
  2. Línea base y parada sin tocar Nav2. linea_base() no manda NavigateToPose: conserva el apretón de manos con la
     seguridad (asigna nav2) y apunta 'SOMBRA_sin_objetivo'. para_en_frontera() es la del corredor (no hay objetivo
     propio que cancelar: cancelar_objetivo() con objetivo None vuelve True sin llamar a nada; libera; ≥3 s) con el
     reinicio común sustituido por ReinicioSombra (no hay ciclo de vida ni costmaps: el 22-sep el cleanup en caliente
     mató a controller_server del robot). finaliza() no crea el ProtectiveStop final: el anclado manda CancelGoal con id
     cero (= TODOS los objetivos) a navigate_to_pose y backup y cancelaría el objetivo del robusto. Devuelve estado None
     (el núcleo sólo pone código 5 si el estado no es None ni COMPLETADO: ejecutor_exploracion.Ejecutor.finalizar).
  3. Canal privado a un tema muerto: el nodo de seguridad lo lanza el orquestador con canal_privado.plan(…, 'sombra') →
     salida /seguridad/salida_sombra/cmd_vel, que en el robot nadie lee; sus entradas quedan sin publicador. El apretón
     de manos (/seguridad/asigna|libera|cancela|latido|eventos) se conserva.
  4. (No previsto en el encargo; lo decide el código) La consulta al planificador del registrador v3
     (extras_v3_ros.ConsultaPlanificador) es un CLIENTE DE ACCIÓN de /robot/compute_path_to_pose que manda un objetivo
     al planner_server en cada parada: en el robot competiría con el bt_navigator del robusto (el planner_server acepta
     el objetivo nuevo y aparta el que tenía). Se sustituye por ConsultaSombra, que no crea cliente y devuelve
     'SOMBRA_SIN_CONSULTA' (H5.consulta_planificador queda unresolved con ese motivo). La proyección congelada
     (F19_ensayo_3/evidencia.proyeccion) no lee H5.consulta_planificador: la entrada de C2/C3 no cambia.
Puerta: la bandera "sombra": true en CONFIG, la condición C2/C3, el canal 'sombra' con la base de marcador (la base
no se lanza), sin pose restaurada. En el nodo del ejecutor, una guarda (Guarda) deniega crear publicadores que no sean
los String del apretón de manos, clientes de servicio (salvo request_nomotion_update, que el __init__ anclado crea y
aquí queda muerto) y clientes de acción; y al arrancar y al finalizar se hace inventario del nodo: cualquier
publicador de Twist/TwistStamped/SpeedLimit, cliente de acción o cliente de servicio → PUERTA ABIERTA (al arrancar) o
ERROR_INTERNO (al finalizar). Falla cerrado.
Disparo: con el robot quieto AMCL no publica y la captura (best effort) no ve la última pose, así que la espera de
telemetría del bucle anclado (PH-12 espera_datos_s, 8 s) caería. PuertosSombra.__init__ espera (como mucho
sombra_disparo.espera_max_s) a que la odometría diga que el robot se mueve; la escribe en SOMBRA_ARMADA.json y en
actuaciones.jsonl. Después, el bucle anclado tal cual.
Modo real: las mismas puertas que lazo_llm_ros (E4, ancla v3, cobertura E1 ∪ E4 de todo módulo cargado); este fichero
no está en ningún manifiesto, así que en real NO ARRANCA (PUERTA ABIERTA). Se prueba en modo prueba.
Corte (v0.2, 10-nov; Renxi: «Pre-crossing position after calibration should be very stable»): con
sombra_disparo.corte = "alineado" la regla común de comienzo NO abre frontera (las fases se anotan como atravesadas).
El único corte se toma cuando quien lleva la travesía escribe sombra_disparo.marca (un JSON con "pared_s" posterior al
armado: en el robot, summit_ab_robusto.sh al terminar de alinearse con el eje, con el robot parado): es una frontera de
continuación del núcleo (evidencia de AHORA, congela()), tipo 'continuacion:alineado'. Cuando la parada de frontera ha
terminado se escribe <marca>.acuse y la travesía puede seguir. Sin "corte" (o "regla_comun") todo es como en la v0.1.
Traza: con "sombra_traza": true escribe TRAZA_SOMBRA.json (junto a CONFIG.json): todo fichero abierto para leer bajo
R con su SHA-256 y lo leído fuera de R que no es del sistema. De ahí sale lo que se copia al robot.
"""
import json
import os
import re
import signal
import sys
import time
import types
from pathlib import Path
from types import FunctionType

sys.dont_write_bytecode = True
AQUI = Path(__file__).resolve().parent
R = AQUI.parent
_LEIDOS = set()


def _gancho(evento, args):
    """Traza de lecturas (antes de importar nada de R, para ver también lo que se lee al importar)."""
    if evento != 'open' or not args:
        return
    ruta = args[0]
    modo = args[1] if len(args) > 1 else None
    flags = args[2] if len(args) > 2 else 0
    if not isinstance(ruta, (str, bytes, os.PathLike)):
        return
    if isinstance(modo, str) and any(c in modo for c in 'wax+'):
        return
    if modo is None and isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT):
        return
    try:
        _LEIDOS.add(os.path.abspath(os.fsdecode(ruta)))
    except Exception:                                   # noqa: BLE001  la traza nunca tumba el proceso
        pass


sys.addaudithook(_gancho)
sys.path.insert(0, str(AQUI))
import lazo_llm_ros as LLR        # noqa: E402  pone las rutas, carga el corredor anclado, el lazo y el decisor
L, EX, ERX, V3, CA, LR = LLR.L, LLR.EX, LLR.ERX, LLR.V3, LLR.CA, LLR.LR
V3R, X3, D3 = LLR.V3R, LLR.X3, LLR.D3

VERSION = 'lazo_sombra_ros 0.3 (10-nov-2026; el enclavamiento propio no cierra la sombra antes del corte alineado; sombra en el Summit XL real; corte «alineado» por marca)'
CAUSA_SOMBRA = 'SOMBRA_DECISION_REGISTRADA'
ESTADO_SOMBRA = 'SOMBRA_NO_EJECUTADO'
INSTANCIA = 'sombra'
SALIDA_PRIVADA = '/seguridad/salida_%s/cmd_vel' % INSTANCIA
BASE_MARCADOR = ['sombra-sin-base']             # canal_privado.plan exige una base; en sombra no se lanza ninguna
CONDICIONES = ('C2', 'C3')
TEMA_STATUS_NAV2 = '/robot/navigate_to_pose/_action/status'
PUBLICADORES_ADMITIDOS = re.compile(r'^/seguridad/(asigna|libera|cancela|rearma|latido|retiene|libera_retencion)$')
TIPOS_MOVIMIENTO = ('geometry_msgs/msg/Twist', 'geometry_msgs/msg/TwistStamped', 'nav2_msgs/msg/SpeedLimit')
SUSTITUIBLES = ('/robot/request_nomotion_update',)     # el __init__ anclado lo crea; aquí queda muerto
DISPARO = {'modo': 'movimiento', 'espera_max_s': 900.0, 'v_min_mps': 0.05, 'w_min_rps': 0.10, 'muestras': 3,
           'frescura_s': 2.0}
PREFIJOS_SISTEMA = ('/usr/', '/opt/ros/', '/lib/', '/lib64/', '/etc/', '/proc/', '/sys/', '/dev/', '/bin/', '/sbin/')


def _tipo(cls):
    """'std_msgs/msg/String' de la clase de mensaje de rclpy."""
    try:
        return '%s/msg/%s' % (cls.__module__.split('.')[0], cls.__name__)
    except AttributeError:
        return repr(cls)


def _pub_admitido(tema, tipo):
    if tema == '/parameter_events' and tipo == 'rcl_interfaces/msg/ParameterEvent':
        return True                                     # lo crea rclpy al construir el nodo
    return tipo == 'std_msgs/msg/String' and bool(PUBLICADORES_ADMITIDOS.match(str(tema)))


class ClienteMuerto:
    """Cliente de servicio que nunca está disponible (congela() lo pregunta con wait_for_service y no llama)."""

    def __init__(self, nombre):
        self.srv_name = nombre

    def wait_for_service(self, timeout_sec=None):
        return False

    def service_is_ready(self):
        return False

    def call_async(self, req):
        raise EX.PuertaAbierta('sombra: llamada a %s' % self.srv_name)


class Guarda:
    """Instalada en el nodo del ejecutor ANTES de construir los puertos: lo que no sea el apretón de manos con la
    seguridad no se crea. Denegar es una PuertaAbierta (el ejecutor no arranca); SUSTITUIBLES devuelve un cliente muerto
    y lo apunta. Cubre también lo que se crease después (p. ej. Contexto.retiene_movimiento crea publicadores de Twist)."""

    def __init__(self, nodo):
        from rclpy.action import ActionClient
        self.ActionClient = ActionClient
        self.sustituidos, self.denegados = [], []
        self._pub, self._cli, self._w = nodo.create_publisher, nodo.create_client, nodo.add_waitable
        nodo.create_publisher = self.create_publisher
        nodo.create_client = self.create_client
        nodo.add_waitable = self.add_waitable

    def create_publisher(self, tipo, tema, *a, **kw):
        if not _pub_admitido(tema, _tipo(tipo)):
            self.denegados.append({'publicador': tema, 'tipo': _tipo(tipo)})
            raise EX.PuertaAbierta('sombra: publicador denegado %s (%s)' % (tema, _tipo(tipo)))
        return self._pub(tipo, tema, *a, **kw)

    def create_client(self, tipo, nombre, *a, **kw):
        if nombre in SUSTITUIBLES:
            self.sustituidos.append({'cliente': nombre, 'tipo': _tipo(tipo).replace('/msg/', '/srv/')})
            return ClienteMuerto(nombre)
        self.denegados.append({'cliente': nombre})
        raise EX.PuertaAbierta('sombra: cliente de servicio denegado %s' % nombre)

    def add_waitable(self, w):
        if isinstance(w, self.ActionClient):
            self.denegados.append({'cliente_accion': type(w).__name__})
            raise EX.PuertaAbierta('sombra: cliente de acción denegado')
        return self._w(w)


def inventario(nodo):
    """Lo que el nodo tiene de verdad (objetos de rclpy) y lo que el grafo dice de él."""
    from rclpy.action import ActionClient
    pubs = [{'tema': p.topic_name, 'tipo': _tipo(p.msg_type)} for p in nodo.publishers]
    clis = [{'servicio': getattr(c, 'srv_name', repr(c))} for c in nodo.clients]
    acc = [type(w).__name__ for w in nodo.waitables if isinstance(w, ActionClient)]
    prohibidos = ([dict(p, motivo='publicador') for p in pubs if not _pub_admitido(p['tema'], p['tipo'])]
                  + [dict(c, motivo='cliente_servicio') for c in clis] + [{'accion': a, 'motivo': 'cliente_accion'} for a in acc])
    grafo = {}
    try:
        gp = nodo.get_publisher_names_and_types_by_node(nodo.get_name(), nodo.get_namespace())
        gc = nodo.get_client_names_and_types_by_node(nodo.get_name(), nodo.get_namespace())
        grafo = {'publicadores': [[t, list(ty)] for t, ty in gp], 'clientes': [[t, list(ty)] for t, ty in gc]}
        prohibidos += [{'grafo_publicador': t, 'tipos': list(ty), 'motivo': 'grafo'} for t, ty in gp
                       if any(x in TIPOS_MOVIMIENTO for x in ty)]
        prohibidos += [{'grafo_cliente': t, 'motivo': 'grafo'} for t, ty in gc]
    except Exception as exc:                            # noqa: BLE001  el grafo puede ir con retraso; manda lo local
        grafo = {'error': repr(exc)}
    return {'publicadores': pubs, 'clientes': clis, 'clientes_accion': acc, 'grafo': grafo, 'prohibidos': prohibidos}


class ReinicioSombra:
    """Sustituye a reinicio_comun.Reinicio en el __init__ de los puertos: no crea clientes de ciclo de vida ni de
    costmaps ni el publicador de /robot/speed_limit, y ejecuta() sólo apunta."""

    def __init__(self, nodo, gira, espacio='/robot'):
        self.espacio = espacio

    def ejecuta(self):
        t = time.monotonic_ns()
        return {'inicio_ns': t, 'fin_ns': t, 'sombra': 'REINICIO_COMUN_APAGADO', 'reiniciados': [],
                'motivo': 'sombra: no se toca el Nav2 del robot (22-sep: el cleanup en caliente mató a controller_server)'}


class ConsultaSombra:
    """Sustituye a extras_v3_ros.ConsultaPlanificador: sin cliente de acción de /robot/compute_path_to_pose."""

    def __init__(self, nodo=None, accion=None, reloj=time.monotonic):
        self.reloj, self.t0, self.cliente = reloj, None, None

    def lanza(self, meta, marco='robot_map'):
        self.t0 = self.reloj()

    def recoge(self, presupuesto=None, gira=None):
        return {'encontrado': None, 'n': None, 'longitud_m': None, 'coste_max': None, 'duracion_s': 0.0,
                'motivo': 'SOMBRA_SIN_CONSULTA'}


def _init_sin_reinicio():
    """PuertosExploracion.__init__ (anclado) con la global Reinicio → ReinicioSombra: mismo __code__ y mismo
    __class__ de super()."""
    f = ERX.PuertosExploracion.__init__
    g = dict(f.__globals__)
    g['Reinicio'] = ReinicioSombra
    return FunctionType(f.__code__, g, '__init__', f.__defaults__, f.__closure__)


class PuertosExploracionSombra(ERX.PuertosExploracion):
    __init__ = _init_sin_reinicio()


_X = types.SimpleNamespace(**{k: v for k, v in vars(X3).items() if not k.startswith('__')})
_X.ConsultaPlanificador = ConsultaSombra
D3.carga_validez()
PuertosV3Sombra = V3R.clase_v3(types.SimpleNamespace(PuertosExploracion=PuertosExploracionSombra,
                                                     suscribe_evidencia=ERX.suscribe_evidencia),
                               _X, D3, D3.lee_mapa_robot(str(LLR.M1C.mundo_banco()[1])),
                               apunta_version=V3R.VERSION + ' · ' + VERSION)


class PuertosSombra(PuertosV3Sombra, LR.PuertosLazo):
    """Los puertos de lazo_llm_ros.PuertosLazoLLM (registrador v3 + espera sin vincular) sin su realiza(), que en sombra
    no existe. No se hereda de LLR.PuertosLazoLLM porque su __init__ construiría el Reinicio real y el cliente de acción
    de la consulta al planificador; aquí se compone con las mismas piezas y esas dos sustituidas."""

    def __init__(self, nodo, preparado, rclpy, rz):
        cfg = preparado['cfg']
        if cfg.get('sombra') is not True:
            raise EX.PuertaAbierta('sombra: falta la bandera "sombra": true en CONFIG')
        self.guarda = Guarda(nodo)
        super().__init__(nodo, preparado, rclpy, rz)
        if not isinstance(self.reinicio, ReinicioSombra) or not isinstance(self.plan_v3, ConsultaSombra):
            raise EX.PuertaAbierta('sombra: el reinicio común o la consulta al planificador no están sustituidos')
        inv = inventario(nodo)
        self.apunta({'sombra': {'version': VERSION, 'inventario_inicial': inv, 'sustituidos': self.guarda.sustituidos,
                                'denegados': self.guarda.denegados, 'salida_privada': self.canal['salida_privada']}})
        if inv['prohibidos']:
            raise EX.PuertaAbierta('sombra: el nodo tiene %s' % inv['prohibidos'][:4])
        self.disparo = self._espera_disparo(cfg.get('sombra_disparo'))
        self.fin_mono = time.monotonic() + preparado['ep']['tope_episodio_s']    # el tope cuenta desde el disparo

    # --- arranque ----------------------------------------------------------------------------------------------
    def _espera_disparo(self, d):
        d = dict(DISPARO, **(d or {}))
        nota = {'modo': d['modo'], 'espera_max_s': d['espera_max_s'], 'armada_pared_s': time.time()}
        if d['modo'] == 'inmediato':
            nota['disparo'] = 'INMEDIATO'
            self.apunta({'sombra_disparo': nota})
            return nota
        if d['modo'] != 'movimiento':
            raise EX.PuertaAbierta('sombra: sombra_disparo.modo movimiento o inmediato')
        armada = Path(self.p['ep']['salida_dir']).parent / 'SOMBRA_ARMADA.json'
        armada.write_text(json.dumps(dict(nota, version=VERSION, umbral=d), ensure_ascii=False, indent=1))
        self.apunta({'sombra_armada': nota})
        interrumpido = []
        previos = {s: signal.getsignal(s) for s in (signal.SIGINT, signal.SIGTERM)}

        def senal(s, f):
            interrumpido.append(s)
            if callable(previos.get(s)):
                previos[s](s, f)                         # el manejador del bucle anclado también se entera
        for s in previos:
            signal.signal(s, senal)
        try:
            fin = time.monotonic() + float(d['espera_max_s'])
            while time.monotonic() < fin:
                self.gira()
                if interrumpido:
                    raise EX.ProtocoloInvalido('sombra: interrumpido antes del disparo')
                m = self.odo_v3.muestras[-int(d['muestras']):]
                if (len(m) >= int(d['muestras']) and 0 <= time.time() - m[-1][0] <= float(d['frescura_s'])
                        and all(abs(vx) >= d['v_min_mps'] or abs(wz) >= d['w_min_rps'] for _, vx, wz in m)):
                    nota.update(disparo='MOVIMIENTO', disparo_pared_s=time.time(), muestras=[list(x) for x in m])
                    self.apunta({'sombra_disparo': nota})
                    return nota
        finally:
            for s, h in previos.items():
                signal.signal(s, h)
        nota['disparo'] = 'AGOTADO'
        self.apunta({'sombra_disparo': nota})
        raise EX.ProtocoloInvalido('sombra: el robot no se movió en %s s' % d['espera_max_s'])

    # --- sustituciones -------------------------------------------------------------------------------------------
    def nuevo_contexto(self):
        raise EX.PuertaAbierta('sombra: ningún contexto de realizador')

    def _custodia_objetivo(self, *a, **kw):
        raise EX.PuertaAbierta('sombra: ningún objetivo de Nav2')

    def _continua_nav2(self, *a, **kw):
        raise EX.PuertaAbierta('sombra: ninguna continuación de Nav2')

    def _sincrona(self, *a, **kw):
        raise EX.PuertaAbierta('sombra: ningún realizador síncrono')

    def cancelar_objetivo(self, definitivo=False):
        if self.objetivo is not None:
            raise EX.PuertaAbierta('sombra: hay un objetivo propio que no debería existir')
        return True

    def linea_base(self, meta):
        """Sin NavigateToPose (lo lleva el robusto). Apretón de manos con la seguridad como el corredor."""
        try:
            servidor = len(self.nodo.get_publishers_info_by_topic(TEMA_STATUS_NAV2))
        except Exception:                               # noqa: BLE001
            servidor = None
        self.control('asigna', 'nav2')
        if not self.seguridad()['permitido']:
            raise EX.ProtocoloInvalido('seguridad no disponible antes de línea base (sombra)')
        self.apunta({'linea_base': 'SOMBRA_sin_objetivo', 'meta': meta, 'publicadores_status_nav2': servidor,
                     'mono_ns': time.monotonic_ns(), 'pared_s': time.time()})

    def para_en_frontera(self):
        if self.objetivo is not None or self.ctxs:
            return {'error': 'SOMBRA: objetivo o contexto propio inesperado'}
        return super().para_en_frontera()

    def realiza(self, habilidad, parametros, meta, bid):
        self.boundary_id = bid
        if self.enclavada:                               # lo mismo que el corredor: no es una ejecución
            return {'estado': 'NO_EJECUTADO', 'motivo': 'SEGURIDAD'}
        if habilidad == 'constrained_traversal':
            clase, via = 'ConstrainedTraversal', 'continuacion_nav2 (ejecutor_exploracion_ros._continua_nav2)'
        elif habilidad == 'protective_stop':
            clase, via = 'retencion PH-13', 'PuertosLazoLLM.realiza: detener + ProtectiveStop en finaliza()'
        else:
            c = self.rz.REALIZADORES.get(habilidad)
            clase = getattr(c, '__name__', None)
            via = 'sincrona acotada al tope (ejecutor_exploracion_ros._sincrona)' if c else 'NO_ELIGIBLE_REALISER'
        try:
            errores = [] if habilidad == 'protective_stop' else self.rz.valida_parametros(habilidad, parametros, self.fichas)
        except Exception as exc:                         # noqa: BLE001
            errores = ['ERROR:' + repr(exc)[:120]]
        llamada = {'boundary_id': bid, 'habilidad': habilidad, 'parametros': parametros, 'meta': meta,
                   'clase_realizador': clase, 'via': via, 'errores_parametros': errores,
                   'mono_ns': time.monotonic_ns(), 'pared_s': time.time()}
        self.apunta({'sombra_actuacion': llamada})
        r = {'estado': ESTADO_SOMBRA, 'realizador': habilidad, 'motivo': 'SOMBRA', 'clase_realizador': clase}
        try:                                             # la misma retroalimentación enlazada que PuertosV3.realiza
            self.apunta({'retroalimentacion_v3': D3.retroalimentacion(bid, r)})
        except Exception as exc:                         # noqa: BLE001
            self.apunta({'registrador_v3_error': repr(exc), 'en': 'retroalimentacion'})
        return r

    def detener(self, causa):
        """Sin objetivos ni contextos propios: sólo el apretón de manos (cancela, si hay fuente asignada)."""
        try:
            if self.fuente is not None:
                self.control('cancela')
        except EX.ProtocoloInvalido:
            self.fallo = 'PROTOCOL_INVALID'
        self.apunta({'detener_sombra': {'causa': causa, 'objetivo_propio': self.objetivo is not None,
                                        'contextos': len(self.ctxs), 'mono_ns': time.monotonic_ns()}})

    def finaliza(self):
        self.detener('FIN_EPISODIO')
        inv = inventario(self.nodo)
        r = {'estado': None, 'estado_sombra': ESTADO_SOMBRA, 'realizador': 'protective_stop_final',
             'motivo': 'SOMBRA: sin ProtectiveStop (mandaría CancelGoal de todos los objetivos a las acciones de Nav2)',
             'inventario_final': inv, 'guarda': {'sustituidos': self.guarda.sustituidos, 'denegados': self.guarda.denegados},
             'limpieza_pendiente': False}
        if inv['prohibidos'] or self.guarda.denegados:
            r['estado'] = 'ERROR_INTERNO'
        self.apunta({'protective_stop_final': r})
        return r


class EjecutorSombra(LLR.EjecutorLazoLLM):
    """El ejecutor del lote en vivo (A-LLM-1 incluido) con UNA vía terminal más: tras la primera decisión, lo que en el
    lazo sería una frontera de continuación cierra el episodio con SOMBRA_DECISION_REGISTRADA (código 0).
    Con sombra_disparo.corte = "alineado" (v0.2) el corte no lo abre la regla común sino la marca de quien alinea."""

    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        d = self.p['cfg'].get('sombra_disparo') or {}
        self.corte = d.get('corte', 'regla_comun')
        self.marca, self.acusado, self.marca_leida = None, False, None
        if self.corte not in ('regla_comun', 'alineado'):
            raise EX.PuertaAbierta('sombra: sombra_disparo.corte regla_comun o alineado')
        if self.corte == 'alineado':
            if not isinstance(d.get('marca'), str) or not os.path.isabs(d['marca']):
                raise EX.PuertaAbierta('sombra: corte alineado exige sombra_disparo.marca con ruta absoluta')
            self.marca = Path(d['marca'])
            self.armado_pared_s = time.time()
            parada = self.io.para_en_frontera

            def parada_con_acuse():
                r = parada()
                self._acusa('PARADA_DE_FRONTERA_HECHA' if not r.get('error') else 'PARADA_CON_ERROR')
                return r
            self.io.para_en_frontera = parada_con_acuse
        self.reg.apunta('sombra_corte', {'corte': self.corte, 'marca': str(self.marca) if self.marca else None,
                                         'version': VERSION})

    def _acusa(self, estado):
        """<marca>.acuse: la travesía puede seguir. Es una señal, no evidencia; un fallo al escribirla no tumba nada."""
        if self.acusado or self.marca is None:
            return
        self.acusado = True
        try:
            Path(str(self.marca) + '.acuse').write_text(json.dumps(
                {'estado': estado, 'pared_s': time.time(), 'episode_id': self.ep['id'], 'marca': self.marca_leida}))
        except OSError as exc:
            self.reg.apunta('sombra_acuse_error', {'error': repr(exc)})

    def _lee_marca(self):
        try:
            m = json.loads(self.marca.read_text())
        except (OSError, ValueError):
            return None                                   # no está, o a medio escribir: se vuelve a mirar
        t = m.get('pared_s') if isinstance(m, dict) else None
        if isinstance(t, bool) or not isinstance(t, (int, float)) or t <= self.armado_pared_s:
            return None                                   # una marca de antes del armado es de otra travesía
        return m

    def detectar(self, evidencia):
        if self.corte != 'alineado':
            return super().detectar(evidencia)
        nav, self.navegando = self.navegando, False       # la regla común anota la fase y no abre (rama «sin navegar»)
        try:
            return super().detectar(evidencia)
        finally:
            self.navegando = nav

    def paso(self):
        if self.corte == 'alineado' and not (self.cerrado or self.causa or self.fronteras or self.cola):
            m = self._lee_marca()
            if m is not None:
                self.marca_leida = m
                self.reg.apunta('sombra_corte_alineado', {'marca': m, 'leida_pared_s': time.time(),
                                                          'fases_atravesadas': sorted(self.vistas)})
                self.navegando = False
                EX.Ejecutor.continuacion(self, 'alineado')     # la del núcleo: congela() ahora y encola
                if self.causa:                                 # sin pose AMCL: no hay corte; que la travesía no espere
                    self._acusa('SIN_CORTE_' + str(self.causa))
        return super().paso()

    def aborta(self, causa, codigo=0):
        # 10-nov-2026 (T02 en el robot real): el nodo de seguridad PROPIO de la sombra se enclavó por SCAN_CADUCADO
        # (escaneo de 0,511 s contra T_cad_s = 0,5 s) y cerró la sombra 1,8 s después del disparo, antes del corte.
        # La sombra no manda nada, así que su enclavamiento no protege a nadie: con el corte «alineado» y sin frontera
        # todavía, se apunta UNA vez como observación (es un indicador de validez de la percepción) y se sigue esperando
        # la marca. El umbral no se toca. Con la regla común, o ya con frontera, todo queda como estaba.
        if (causa == 'PARADA_SEGURIDAD' and self.corte == 'alineado' and not self.fronteras
                and not self.cerrado and self.causa is None and getattr(self.io, 'enclavada', None)):
            if not getattr(self, '_enclavamiento_apuntado', False):
                self._enclavamiento_apuntado = True
                self.reg.apunta('sombra_enclavamiento_observado',
                                {'causa': self.io.enclavada, 'pared_s': time.time(),
                                 'ultimo_evento': getattr(self.io, 'ultima_evento', None),
                                 'nota': 'la sombra sigue hasta el corte alineado; no manda nada'})
            return
        if causa != CAUSA_SOMBRA:
            return super().aborta(causa, codigo)
        if self.causa is None:
            self.causa = causa
            self.io.detener(causa)
        self.codigo = max(self.codigo, codigo)

    def continuacion(self, motivo):
        if self.cerrado or self.causa:
            return
        self.reg.apunta('sombra_fin', {'tras': motivo, 'fronteras': len(self.fronteras), 'version': VERSION})
        self.aborta(CAUSA_SOMBRA)

    def finalizar(self, causa=None):
        ya = self.cerrado
        res = super().finalizar(causa)
        if not ya:
            res.update(sombra=True, version_sombra=VERSION, estado_sombra=ESTADO_SOMBRA,
                       disparo=getattr(self.io, 'disparo', None))
            EX.escribe_json(self.dir / 'resumen.json', res)
        return res


def fabrica(p, io):
    cond = p['ep']['condicion']
    return EjecutorSombra(p, io, LLR.decisor_de(cond, p['cfg']), LLR.validador_de(cond, p))


def exige_sombra(cfg, ep):
    """Lo que la sombra exige antes de nada (falla cerrado)."""
    if cfg.get('sombra') is not True:
        raise EX.PuertaAbierta('sombra: falta la bandera "sombra": true')
    if ep.get('condicion') not in CONDICIONES:
        raise EX.PuertaAbierta('sombra: sólo C2 o C3')
    canal = cfg.get('canal_privado') or {}
    if canal.get('salida_privada') != SALIDA_PRIVADA:
        raise EX.PuertaAbierta('sombra: la salida privada tiene que ser %s' % SALIDA_PRIVADA)
    base = canal.get('base') or []
    if '--ros-args' not in base or base[:base.index('--ros-args')] != BASE_MARCADOR:
        raise EX.PuertaAbierta('sombra: la base del plan tiene que ser el marcador %s (no se lanza ninguna)' % BASE_MARCADOR)
    if cfg.get('pose_restaurada'):
        raise EX.PuertaAbierta('sombra: sin restauración (la pose la da AMCL del robot)')
    if not isinstance(cfg.get('decisor_llm'), dict):
        raise EX.PuertaAbierta('sombra: falta decisor_llm')


def nucleo():
    """ERX.main con las globales de la sombra. El código es el anclado: mismo __code__."""
    g = dict(ERX.main.__globals__)
    g['EX'] = types.SimpleNamespace(prepara=L.prepara, Ejecutor=fabrica, PuertaAbierta=EX.PuertaAbierta,
                                    ProtocoloInvalido=EX.ProtocoloInvalido,
                                    VERSION=L.VERSION + ' · ' + LLR.VERSION + ' · ' + VERSION, FASES=EX.FASES)
    g['PuertosExploracion'] = PuertosSombra
    g['__doc__'] = __doc__
    return FunctionType(ERX.main.__code__, g, 'main_lazo_sombra', ERX.main.__defaults__, ERX.main.__closure__)


def escribe_traza(destino):
    raiz = R.resolve()
    vistos = set(_LEIDOS) | {os.path.abspath(m.__file__) for m in list(sys.modules.values())
                             if isinstance(getattr(m, '__file__', None), str)}
    bajo_r, fuera = {}, []
    for p in sorted(vistos):
        try:
            rp = Path(p).resolve()
        except OSError:
            continue
        if not rp.is_file():
            continue
        try:
            rel = str(rp.relative_to(raiz))
        except ValueError:
            if not p.startswith(PREFIJOS_SISTEMA) and '/site-packages/' not in p and '/dist-packages/' not in p:
                fuera.append(p)
            continue
        if not CA.excluida(rel):
            bajo_r[rel] = CA._sha(rp)
    Path(destino).write_text(json.dumps({'version': VERSION, 'R': str(raiz), 'bajo_R': bajo_r, 'fuera_de_R': fuera},
                                        ensure_ascii=False, indent=1))
    return len(bajo_r), len(fuera)


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    man = None
    try:
        ruta_ep = Path(args[args.index('--episodio') + 1])
        ep = json.loads(ruta_ep.read_text())
        cfg = json.loads(Path(args[args.index('--config') + 1]).read_text())
        exige_sombra(cfg, ep)
        LLR.exige_ancla_e4(cfg, ep)
        try:                                              # PH-23: el registrador v3 anclado en E1 fuera de maquinaria
            V3R.exige_ancla_v3(cfg.get('modo'), ep.get('particion'))
        except V3R.PuertaAbierta as exc:
            raise EX.PuertaAbierta(str(exc))
        if cfg.get('modo') == 'real':
            man = LR.exige_cobertura(LLR.MANIFIESTOS)       # este fichero no está anclado: aquí se para en real
        p = L.prepara(ep, cfg)
        LLR.decisor_de(p['ep']['condicion'], cfg)
        LLR.validador_de(p['ep']['condicion'], p)
    except EX.PuertaAbierta as exc:
        print('PUERTA ABIERTA: ' + str(exc), file=sys.stderr)
        return 3
    except EX.ProtocoloInvalido as exc:
        print('PROTOCOL_INVALID: ' + str(exc), file=sys.stderr)
        return 4
    except (ValueError, IndexError, OSError) as exc:
        print('PROTOCOL_INVALID: episodio o configuración ilegibles: ' + repr(exc), file=sys.stderr)
        return 4
    vigia = CA.Vigia() if man is not None else None
    try:
        rc = nucleo()(args)
    finally:
        if cfg.get('sombra_traza'):
            try:
                escribe_traza(Path(ep['salida_dir']).parent / 'TRAZA_SOMBRA.json')
            except Exception as exc:                      # noqa: BLE001
                print('traza: ' + repr(exc), file=sys.stderr)
    if vigia is not None:
        usados = dict(CA.cargados(), **vigia.leidos())
        vigia.para()
        falta = CA.comprueba(usados, man)
        (Path(ep['salida_dir']).parent / 'ANCLA_COBERTURA.json').write_text(json.dumps(
            {'version': VERSION, 'manifiestos': [str(m) for m in LLR.MANIFIESTOS], 'usados': len(usados), **falta},
            ensure_ascii=False, indent=1))
        if falta['fuera'] or falta['distintos']:
            rc = max(rc or 0, 4)
    return rc


if __name__ == '__main__':
    sys.exit(main())
